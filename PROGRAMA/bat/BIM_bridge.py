"""
BIM_bridge.py — ponte de arquivos locais do BIM.

Dá ao BIM acesso REAL ao disco do Douglas: lê o arquivo ou a pasta que ele
apontar e devolve o conteúdo pro navegador, que injeta no modelo como contexto.
Assim o BIM analisa os dados de verdade — sem inventar (alucinação de arquivo).

- Roda 100% local, só escuta em 127.0.0.1 (nada exposto pra internet).
- Sem dependências: usa só a biblioteca padrão do Python.
- CORS: só responde pra origem do próprio site do BIM (localhost:8470),
  pra que nenhum outro site aberto no navegador consiga ler seus arquivos.

Uso:  python BIM_bridge.py --port 8471
Endpoints:
  GET /api/ping
  GET /api/fs/list?path=C:\\...            -> lista uma pasta (1 nível)
  GET /api/fs/collect?path=C:\\...&max=250 -> lê arquivo OU pasta (recursivo),
                                              devolve o conteúdo de texto
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import numpy as np

# ---- RAG / memória viva ----
OLLAMA_URL = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bim_memory.db")
CHUNK_CHARS = 900          # tamanho de cada pedaço de documento
CHUNK_OVERLAP = 150        # sobreposição entre pedaços (mantém contexto)
MAX_CHUNKS_INGEST = 500    # teto de pedaços por ingestão de pasta
_db_lock = threading.Lock()

# ---- cérebro (LAB ARCH NEURAL) — cópia ISOLADA dentro do BIM ----
_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../bim-v2-console
CEREBRO_DIR = os.path.join(_RAIZ, "cerebro")
CEREBRO_JSON = os.path.join(CEREBRO_DIR, "cerebro_bim.json")
_cerebro = None            # singleton carregado sob demanda
_cerebro_lock = threading.Lock()
_cerebro_aprendeu = 0      # conta aprendizados desde o último save (auto-save)
AUTOSAVE_A_CADA = 15

# origens do site do BIM que podem ler arquivos (mais seguro que "*")
ORIGENS_OK = {
    "http://localhost:8470", "http://127.0.0.1:8470",
}
if os.environ.get("BIM_PORTA_SITE"):   # programa BIM numa porta própria (testes ou porta 8470 ocupada)
    ORIGENS_OK |= {"http://localhost:" + os.environ["BIM_PORTA_SITE"], "http://127.0.0.1:" + os.environ["BIM_PORTA_SITE"]}

# extensões que tratamos como texto legível
EXT_TEXTO = {
    ".txt", ".md", ".markdown", ".rst", ".log", ".csv", ".tsv", ".json",
    ".xml", ".yaml", ".yml", ".ini", ".toml", ".cfg", ".conf", ".env",
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".htm",
    ".css", ".scss", ".sass", ".less", ".sql", ".sh", ".bat", ".ps1",
    ".c", ".h", ".cpp", ".hpp", ".cs", ".java", ".go", ".rs", ".rb", ".php",
    ".lua", ".r", ".kt", ".swift", ".dart", ".vue", ".svelte", ".gd",
    ".obj", ".stl", ".ply", ".gcode", ".scad", ".svg", ".gitignore", ".bat",
}
# pastas que nunca vale a pena varrer
PULAR_PASTAS = {
    ".git", "node_modules", "dist", "build", "out", ".next", ".cache",
    "__pycache__", ".venv", "venv", "env", ".idea", ".vscode", "coverage",
    "vendor", ".gradle", "bin", "obj", "target",
}

# formatos "ricos" (binários) que sabemos extrair texto — precisam de lib/ferramenta
EXT_RICO = {".pdf", ".docx", ".xlsx", ".xlsm", ".zip", ".rar", ".7z", ".rtf"}
# imagens: lidas por OCR via modelo de visão (qwen2.5vl etc.)
EXT_IMG = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}
OCR_MODELOS = ["qwen2.5vl:7b", "llama3.2-vision:11b", "minicpm-v:8b", "llava:7b", "llava"]
MAX_OCR_PAGINAS = 6        # teto de páginas por PDF escaneado (OCR é lento)

MAX_BYTES_ARQUIVO = 200_000       # por arquivo (texto extraído)
MAX_BYTES_TOTAL = 900_000         # soma de tudo numa coleta
MAX_ARQUIVOS_PADRAO = 250


def eh_texto_simples(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    if ext in EXT_TEXTO:
        return True
    if ext == "":  # arquivos tipo "Dockerfile", "Makefile"
        base = os.path.basename(caminho).lower()
        if base in {"dockerfile", "makefile", "readme", "license"}:
            return True
    return False


def eh_lergivel(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    return eh_texto_simples(caminho) or ext in EXT_RICO or ext in EXT_IMG


def _ler_texto_bruto(caminho, limite):
    with open(caminho, "rb") as f:
        bruto = f.read(limite + 1)
    truncado = len(bruto) > limite
    bruto = bruto[:limite]
    if bruto.count(b"\x00") > 8:  # muito byte nulo = binário
        return None, False
    return bruto.decode("utf-8", errors="replace"), truncado


def _modelo_visao():
    """Descobre um modelo de visão instalado no Ollama (pra OCR)."""
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=10) as r:
            nomes = [m["name"] for m in json.loads(r.read()).get("models", [])]
        for pref in OCR_MODELOS:
            if pref in nomes:
                return pref
        for n in nomes:
            if any(k in n.lower() for k in ("vl", "vision", "llava", "minicpm-v", "moondream")):
                return n
    except Exception:
        pass
    return None


def _ocr_b64(b64, modelo):
    """Transcreve o texto de uma imagem (base64 PNG) via modelo de visão."""
    corpo = json.dumps({
        "model": modelo, "stream": False,
        "prompt": ("Transcreva TODO o texto visível nesta imagem, exatamente como aparece — "
                   "preserve números, datas, valores e a ordem. Se for recibo/documento, mantenha as linhas. "
                   "Responda apenas o texto transcrito, sem comentar."),
        "images": [b64],
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL + "/api/generate", data=corpo,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read()).get("response", "").strip()


def _ocr_pdf(caminho, limite):
    """PDF escaneado (sem texto): renderiza cada página e faz OCR pela visão."""
    import fitz, base64
    modelo = _modelo_visao()
    if not modelo:
        return None, False
    partes, tot = [], 0
    with fitz.open(caminho) as doc:
        total_pag = doc.page_count
        n = min(total_pag, MAX_OCR_PAGINAS)
        for i in range(n):
            pix = doc[i].get_pixmap(dpi=150)
            b64 = base64.b64encode(pix.tobytes("png")).decode()
            t = _ocr_b64(b64, modelo)
            if t:
                partes.append("[página %d — OCR por %s]\n%s" % (i + 1, modelo, t))
                tot += len(t)
            if tot > limite:
                break
    txt = "\n\n".join(partes)
    return (txt[:limite] or None), (total_pag > MAX_OCR_PAGINAS or tot > limite)


def _ocr_imagem(caminho, limite):
    import base64
    modelo = _modelo_visao()
    if not modelo:
        return None, False
    with open(caminho, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    t = _ocr_b64(b64, modelo)
    if t:
        t = "[OCR por %s]\n%s" % (modelo, t)
    return (t[:limite] if t else None), False


def _ler_pdf(caminho, limite, permitir_ocr=True):
    import fitz  # PyMuPDF
    partes, tot = [], 0
    with fitz.open(caminho) as doc:
        for i, pg in enumerate(doc):
            t = pg.get_text()
            if t.strip():
                partes.append("[página %d]\n%s" % (i + 1, t))
                tot += len(t)
            if tot > limite:
                break
    if tot < 15 and permitir_ocr:   # sem camada de texto = escaneado -> OCR
        return _ocr_pdf(caminho, limite)
    txt = "\n\n".join(partes)
    return (txt[:limite] or None), tot > limite


def _ler_docx(caminho, limite):
    import docx
    d = docx.Document(caminho)
    linhas = [p.text for p in d.paragraphs if p.text.strip()]
    for tb in d.tables:
        for row in tb.rows:
            linhas.append(" | ".join(c.text for c in row.cells))
    txt = "\n".join(linhas)
    return (txt[:limite] or None), len(txt) > limite


def _ler_xlsx(caminho, limite):
    import openpyxl
    partes, tot = [], 0
    wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    try:
        for ws in wb.worksheets:
            partes.append("=== planilha: %s ===" % ws.title)
            for row in ws.iter_rows(values_only=True):
                linha = ",".join("" if v is None else str(v) for v in row)
                partes.append(linha)
                tot += len(linha)
                if tot > limite:
                    break
            if tot > limite:
                break
    finally:
        wb.close()
    txt = "\n".join(partes)
    return (txt[:limite] or None), tot > limite


def _ler_zip(caminho, limite):
    import zipfile
    out, tot = [], 0
    with zipfile.ZipFile(caminho) as z:
        nomes = z.namelist()
        out.append("[zip com %d itens: %s%s]" % (
            len(nomes), ", ".join(nomes[:40]), "..." if len(nomes) > 40 else ""))
        for nome in nomes:
            if tot > limite:
                break
            if os.path.splitext(nome)[1].lower() not in EXT_TEXTO:
                continue
            try:
                dados = z.read(nome)
                if dados.count(b"\x00") > 8:
                    continue
                t = dados.decode("utf-8", errors="replace")
                out.append("\n===== %s =====\n%s" % (nome, t))
                tot += len(t)
            except Exception:
                continue
    txt = "\n".join(out)
    return (txt[:limite] or None), tot > limite


def _7z_exe():
    for p in (r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"):
        if os.path.exists(p):
            return p
    import shutil as _sh
    return _sh.which("7z") or _sh.which("7za")


def _ler_comprimido(caminho, limite):
    """RAR/7z: extrai pra pasta temporária via 7-Zip (se instalado) e lê o texto de dentro."""
    exe = _7z_exe()
    if not exe:
        return None, False, "precisa do 7-Zip instalado pra abrir RAR/7z — ou extraia e me aponte a pasta"
    import subprocess, tempfile, shutil as _sh
    tmp = tempfile.mkdtemp(prefix="bim_unz_")
    try:
        r = subprocess.run([exe, "x", "-y", "-o" + tmp, caminho],
                           capture_output=True, timeout=120)
        if r.returncode != 0:
            return None, False, "falha ao extrair"
        d = coletar(tmp, 200)  # reusa a coleta na pasta extraída
        if not d.get("ok") or not d.get("files"):
            return None, False, "extraído, mas sem texto legível dentro"
        partes, tot = [], 0
        for f in d["files"]:
            partes.append("\n===== %s =====\n%s" % (f["rel"], f["content"]))
            tot += len(f["content"])
            if tot > limite:
                break
        return "\n".join(partes)[:limite], tot > limite, None
    except Exception as e:
        return None, False, "erro: " + str(e)
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


def extrair(caminho, limite=MAX_BYTES_ARQUIVO, permitir_ocr=True):
    """Extrai texto de qualquer tipo suportado. Retorna (texto|None, truncado)."""
    ext = os.path.splitext(caminho)[1].lower()
    try:
        if ext in EXT_IMG:
            return _ocr_imagem(caminho, limite) if permitir_ocr else (None, False)
        if ext == ".pdf":
            return _ler_pdf(caminho, limite, permitir_ocr)
        if ext == ".docx":
            return _ler_docx(caminho, limite)
        if ext in (".xlsx", ".xlsm"):
            return _ler_xlsx(caminho, limite)
        if ext == ".zip":
            return _ler_zip(caminho, limite)
        if ext in (".rar", ".7z"):
            txt, trunc, _erro = _ler_comprimido(caminho, limite)
            return txt, trunc
        if ext == ".rtf":
            t, trunc = _ler_texto_bruto(caminho, limite)
            if t:  # tira comandos RTF básicos
                import re as _re
                t = _re.sub(r"\\[a-z]+-?\d* ?", " ", t)
                t = _re.sub(r"[{}]", "", t)
            return t, trunc
    except Exception:
        return None, False
    if eh_texto_simples(caminho):
        return _ler_texto_bruto(caminho, limite)
    return None, False


# compat: nome antigo usado em outros pontos
def eh_texto(caminho):
    return eh_lergivel(caminho)


def ler_texto(caminho, limite=MAX_BYTES_ARQUIVO):
    return extrair(caminho, limite)


def coletar(path, max_arquivos):
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return {"ok": False, "erro": "caminho não existe: " + path}

    if os.path.isfile(path):
        ext = os.path.splitext(path)[1].lower()
        if not eh_lergivel(path):
            return {"ok": False, "erro": "tipo não suportado (" + (ext or "sem extensão")
                    + "): " + os.path.basename(path)}
        texto, trunc = extrair(path)
        if texto is None:
            if ext == ".pdf":
                dica = "PDF escaneado e não consegui o OCR — falta um modelo de visão (ex.: ollama pull qwen2.5vl:7b) ou o Ollama está fora"
            elif ext in EXT_IMG:
                dica = "não consegui o OCR da imagem — falta um modelo de visão (ollama pull qwen2.5vl:7b) ou o Ollama está fora"
            elif ext in (".rar", ".7z"):
                dica = "RAR/7z precisa do 7-Zip instalado — ou extraia e me aponte a pasta"
            elif ext in (".docx", ".xlsx", ".xlsm"):
                dica = "não consegui extrair o texto — o arquivo pode estar protegido/corrompido"
            else:
                dica = "arquivo binário — não é texto legível"
            return {"ok": False, "erro": os.path.basename(path) + ": " + dica}
        return {
            "ok": True, "kind": "file", "root": path,
            "name": os.path.basename(path),
            "files": [{"rel": os.path.basename(path), "content": texto, "truncado": trunc}],
            "resumo": {"arquivos_lidos": 1, "truncado": trunc},
        }

    # é pasta: varre recursivo
    arquivos, total_bytes, pulados, atingiu_limite = [], 0, 0, False
    for raiz, dirs, nomes in os.walk(path):
        dirs[:] = [d for d in dirs if d not in PULAR_PASTAS]
        for nome in sorted(nomes):
            if len(arquivos) >= max_arquivos or total_bytes >= MAX_BYTES_TOTAL:
                atingiu_limite = True
                break
            full = os.path.join(raiz, nome)
            ext_f = os.path.splitext(full)[1].lower()
            # numa pasta NÃO fazemos OCR em massa (lento). Imagens são puladas;
            # PDFs escaneados entram sem texto e são pulados. OCR só em arquivo apontado sozinho.
            if ext_f in EXT_IMG or not eh_lergivel(full):
                pulados += 1
                continue
            try:
                texto, trunc = extrair(full, permitir_ocr=False)
            except Exception:
                pulados += 1
                continue
            if texto is None:
                pulados += 1
                continue
            rel = os.path.relpath(full, path)
            arquivos.append({"rel": rel, "content": texto, "truncado": trunc})
            total_bytes += len(texto)
        if atingiu_limite:
            break

    return {
        "ok": True, "kind": "dir", "root": path,
        "name": os.path.basename(path.rstrip("\\/")) or path,
        "files": arquivos,
        "resumo": {
            "arquivos_lidos": len(arquivos),
            "arquivos_pulados_binarios": pulados,
            "bytes_totais": total_bytes,
            "atingiu_limite": atingiu_limite,
        },
    }


AGENTES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agentes")


def listar_agentes():
    """Lê os system prompts REAIS dos agentes no disco (agentes/<id>/system_prompt*.md)."""
    out = []
    if os.path.isdir(AGENTES_DIR):
        for nome in sorted(os.listdir(AGENTES_DIR)):
            d = os.path.join(AGENTES_DIR, nome)
            if not os.path.isdir(d):
                continue
            sp = None
            for f in sorted(os.listdir(d)):
                if f.lower().startswith("system_prompt") and f.endswith(".md"):
                    sp = os.path.join(d, f)
                    break
            system = ""
            if sp:
                try:
                    with open(sp, encoding="utf-8") as fh:
                        system = fh.read()
                except Exception:
                    system = ""
            docs = os.path.join(d, "documentos")
            out.append({"id": nome, "system": system[:9000],
                        "temDocs": os.path.isdir(docs), "docsPath": docs if os.path.isdir(docs) else None})
    return {"ok": True, "agentes": out}


def listar(path):
    path = os.path.abspath(path)
    if not os.path.isdir(path):
        return {"ok": False, "erro": "não é uma pasta: " + path}
    itens = []
    for nome in sorted(os.listdir(path)):
        full = os.path.join(path, nome)
        try:
            eh_dir = os.path.isdir(full)
            tam = 0 if eh_dir else os.path.getsize(full)
        except Exception:
            continue
        itens.append({"nome": nome, "tipo": "pasta" if eh_dir else "arquivo", "bytes": tam})
    return {"ok": True, "root": path, "itens": itens}


# ==================== MEMÓRIA VIVA (RAG) ====================

def _db():
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "CREATE TABLE IF NOT EXISTS mem ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " texto TEXT NOT NULL, fonte TEXT, tipo TEXT, ts REAL,"
        " hash TEXT UNIQUE, vec BLOB, projeto TEXT DEFAULT 'geral')"
    )
    # migração: bancos antigos não têm a coluna projeto
    cols = [c[1] for c in con.execute("PRAGMA table_info(mem)").fetchall()]
    if "projeto" not in cols:
        con.execute("ALTER TABLE mem ADD COLUMN projeto TEXT DEFAULT 'geral'")
    return con


def _slug(nome):
    import re as _re
    s = _re.sub(r"[^\w\s-]", "", (nome or "").lower(), flags=_re.UNICODE).strip()
    s = _re.sub(r"[\s_]+", "-", s)
    return s or "geral"


def _embed(texto):
    """Gera o vetor de um texto via Ollama. Devolve np.float32 (768) ou None."""
    corpo = json.dumps({"model": EMBED_MODEL, "prompt": texto}).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL + "/api/embeddings", data=corpo,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read().decode("utf-8"))
    v = d.get("embedding")
    if not v:
        return None
    return np.asarray(v, dtype=np.float32)


def _chunk(texto):
    texto = texto.strip()
    if len(texto) <= CHUNK_CHARS:
        return [texto] if texto else []
    pedacos, i = [], 0
    while i < len(texto):
        pedacos.append(texto[i:i + CHUNK_CHARS])
        i += CHUNK_CHARS - CHUNK_OVERLAP
    return pedacos


def mem_add(texto, fonte="nota", tipo="fact", projeto="geral"):
    """Adiciona um texto à memória (com dedup por hash). Retorna nº adicionado."""
    texto = (texto or "").strip()
    if not texto:
        return 0
    projeto = _slug(projeto) if projeto else "geral"
    h = hashlib.sha1((projeto + "|" + fonte + "|" + texto).encode("utf-8")).hexdigest()
    vec = _embed(texto)
    if vec is None:
        return 0
    with _db_lock, _db() as con:
        try:
            con.execute(
                "INSERT INTO mem (texto, fonte, tipo, ts, hash, vec, projeto) VALUES (?,?,?,?,?,?,?)",
                (texto, fonte, tipo, time.time(), h, vec.tobytes(), projeto))
            return 1
        except sqlite3.IntegrityError:
            return 0  # já existe (mesmo texto+fonte+projeto)


def mem_ingest_path(path, projeto=None):
    """Lê um arquivo/pasta (reusa coletar), quebra em pedaços e memoriza sob um projeto."""
    dados = coletar(path, 400)
    if not dados.get("ok"):
        return {"ok": False, "erro": dados.get("erro", "falha ao ler")}
    proj = _slug(projeto) if projeto else _slug(dados["name"])  # projeto = nome da pasta se não vier explícito
    add = 0
    for f in dados["files"]:
        for pedaco in _chunk(f["content"]):
            if add >= MAX_CHUNKS_INGEST:
                break
            add += mem_add(pedaco, fonte=dados["name"] + "/" + f["rel"], tipo="doc", projeto=proj)
    return {"ok": True, "memorizados": add, "de": dados["name"], "arquivos": len(dados["files"]), "projeto": proj}


def mem_search(query, k=5, limiar=0.35, projeto=None):
    """Busca semântica. Se `projeto` vier, limita ao projeto + escopo 'geral' (fatos pessoais)."""
    query = (query or "").strip()
    if not query:
        return []
    qv = _embed(query)
    if qv is None:
        return []
    qn = qv / (np.linalg.norm(qv) + 1e-8)
    with _db_lock, _db() as con:
        if projeto and _slug(projeto) != "geral":
            linhas = con.execute(
                "SELECT texto, fonte, tipo, vec, projeto FROM mem WHERE projeto=? OR projeto='geral'",
                (_slug(projeto),)).fetchall()
        else:
            # busca GERAL: exclui as bases de conhecimento dos agentes (só via escopo explícito agente-*)
            linhas = con.execute(
                "SELECT texto, fonte, tipo, vec, projeto FROM mem WHERE projeto NOT LIKE 'agente-%'").fetchall()
    if not linhas:
        return []
    mat = np.frombuffer(b"".join(l[3] for l in linhas), dtype=np.float32).reshape(len(linhas), -1)
    norm = mat / (np.linalg.norm(mat, axis=1, keepdims=True) + 1e-8)
    sims = norm @ qn
    idx = np.argsort(-sims)[:k]
    out = []
    for i in idx:
        s = float(sims[i])
        if s < limiar:
            continue
        out.append({"texto": linhas[i][0], "fonte": linhas[i][1], "tipo": linhas[i][2],
                    "projeto": linhas[i][4], "score": round(s, 3)})
    return out


def mem_stats():
    with _db_lock, _db() as con:
        total = con.execute("SELECT COUNT(*) FROM mem").fetchone()[0]
        fontes = con.execute("SELECT COUNT(DISTINCT fonte) FROM mem").fetchone()[0]
        por_tipo = dict(con.execute("SELECT tipo, COUNT(*) FROM mem GROUP BY tipo").fetchall())
        por_projeto = dict(con.execute("SELECT projeto, COUNT(*) FROM mem GROUP BY projeto").fetchall())
    return {"ok": True, "total": total, "fontes": fontes, "por_tipo": por_tipo, "por_projeto": por_projeto}


def ingerir_agentes():
    """Indexa a pasta documentos/ de cada agente no escopo 'agente-<id>' (pula quem já foi)."""
    agentes = listar_agentes()["agentes"]
    with _db_lock, _db() as con:
        ja = dict(con.execute("SELECT projeto, COUNT(*) FROM mem GROUP BY projeto").fetchall())
    out = []
    for a in agentes:
        if not a.get("docsPath"):
            continue
        scope = _slug("agente-" + a["id"])
        if ja.get(scope, 0) > 0:
            out.append({"agente": a["id"], "status": "ja", "itens": ja[scope]})
            continue
        r = mem_ingest_path(a["docsPath"], scope)
        out.append({"agente": a["id"], "memorizados": r.get("memorizados", 0)})
    return {"ok": True, "resultado": out}


def mem_projetos():
    with _db_lock, _db() as con:
        linhas = con.execute(
            "SELECT projeto, COUNT(*) FROM mem GROUP BY projeto ORDER BY COUNT(*) DESC").fetchall()
    return {"ok": True, "projetos": [{"projeto": p, "itens": n} for p, n in linhas]}


def mem_forget(fonte=None, projeto=None):
    with _db_lock, _db() as con:
        if projeto:
            n = con.execute("DELETE FROM mem WHERE projeto=?", (_slug(projeto),)).rowcount
        elif fonte:
            n = con.execute("DELETE FROM mem WHERE fonte=?", (fonte,)).rowcount
        else:
            n = con.execute("DELETE FROM mem").rowcount
    return {"ok": True, "apagados": n}


# ==================== CÉREBRO (LAB ARCH NEURAL) ====================
# BIM conversa e ENSINA uma CÓPIA do cérebro do Douglas — o grafo aprende por baixo.
CEREBRO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cerebro")
CEREBRO_JSON = os.path.join(CEREBRO_DIR, "cerebro_bim.json")
_cerebro = None
_cerebro_lock = threading.Lock()
_cerebro_mudou = 0  # aprendizados desde o último save (auto-salva a cada 12)


# (o cérebro agora é servido pelo motor v12/Node — ver seção "CÉREBRO (ARCH NEURAL v12)" abaixo)


# ==================== SELF (identidade evolutiva + reflexão) ====================
SELF_PATH = os.path.join(CEREBRO_DIR, "bim_self.json")
_SELF_PADRAO = {
    "nome": "BIM",
    "personalidade": ("Assistente local do Douglas: direto, caloroso e sem enrolação. Curioso, honesto "
                      "(diz quando não sabe), parceiro de verdade — fala como quem constrói junto, não como manual."),
    "estilo": "PT-BR, objetivo, com um toque de personalidade; evita repetir saudação; entrega o que foi pedido.",
    "sobre_douglas": [],   # o que aprendeu sobre o Douglas e como ajudá-lo melhor
    "insights": [],        # heurísticas de como ser um assistente melhor (crescem por reflexão)
    "versao_self": 0,
    "atualizado": 0,
}


def self_ler():
    import copy
    try:
        if os.path.exists(SELF_PATH):
            with open(SELF_PATH, encoding="utf-8") as f:
                d = json.load(f)
            for k, v in _SELF_PADRAO.items():
                if k not in d:
                    d[k] = copy.deepcopy(v)
            return d
    except Exception:
        pass
    return copy.deepcopy(_SELF_PADRAO)   # deep copy: nunca muta o padrão em memória


def self_salvar(novo):
    atual = self_ler()
    for k in ("nome", "personalidade", "estilo"):
        if novo.get(k):
            atual[k] = novo[k]
    for lista in ("sobre_douglas", "insights"):
        add = novo.get(lista) or []
        if add:
            existentes = atual.get(lista, [])
            for item in add:
                item = (item or "").strip()
                if item and item not in existentes:
                    existentes.append(item)
            # mantém as mais recentes (teto) pra memória não inchar
            atual[lista] = existentes[-40:]
    atual["versao_self"] = atual.get("versao_self", 0) + 1
    atual["atualizado"] = time.time()
    os.makedirs(CEREBRO_DIR, exist_ok=True)
    with open(SELF_PATH, "w", encoding="utf-8") as f:
        json.dump(atual, f, ensure_ascii=False, indent=2)
    return {"ok": True, "versao_self": atual["versao_self"],
            "insights": len(atual["insights"]), "sobre_douglas": len(atual["sobre_douglas"])}


# ==================== EXECUÇÃO (agente: escreve → roda → corrige) ====================
WORKSPACE = os.path.join(_RAIZ, "workspace")   # tudo que o agente cria/roda fica AQUI
# comandos obviamente perigosos ficam bloqueados mesmo dentro do workspace
_BLOQUEIO = re.compile(
    r"rm\s+-rf|rmdir\s+/s|\bdel\s+/|format\s|mkfs|shutdown|reboot|:\(\)\s*\{|>\s*/dev/sd|"
    r"reg\s+delete|schtasks|net\s+user|diskpart|takeown|icacls\s+.*/grant",
    re.I)


def _dentro_workspace(caminho):
    os.makedirs(WORKSPACE, exist_ok=True)
    full = os.path.abspath(os.path.join(WORKSPACE, caminho)) if not os.path.isabs(caminho) else os.path.abspath(caminho)
    wr = os.path.abspath(WORKSPACE)
    if os.path.commonpath([full, wr]) != wr:
        return None
    return full


def exec_write(caminho, conteudo):
    full = _dentro_workspace(caminho or "")
    if not full:
        return {"ok": False, "erro": "fora do workspace — só posso escrever dentro de /workspace"}
    try:
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as f:
            f.write(conteudo or "")
        return {"ok": True, "escrito": os.path.relpath(full, WORKSPACE), "bytes": len(conteudo or "")}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


def exec_run(cmd, timeout=120):
    import subprocess
    os.makedirs(WORKSPACE, exist_ok=True)
    if not cmd or not cmd.strip():
        return {"ok": False, "erro": "comando vazio"}
    if _BLOQUEIO.search(cmd):
        return {"ok": False, "erro": "comando bloqueado por segurança (destrutivo): " + cmd}
    try:
        p = subprocess.run(cmd, shell=True, cwd=WORKSPACE, capture_output=True,
                           text=True, timeout=timeout, encoding="utf-8", errors="replace")
        saida = (p.stdout or "")[-8000:]
        erro = (p.stderr or "")[-8000:]
        return {"ok": True, "codigo": p.returncode, "stdout": saida, "stderr": erro}
    except subprocess.TimeoutExpired:
        return {"ok": False, "erro": "tempo esgotado (" + str(timeout) + "s) — o comando travou ou é longo demais"}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


def exec_ls():
    os.makedirs(WORKSPACE, exist_ok=True)
    itens = []
    for raiz, dirs, nomes in os.walk(WORKSPACE):
        for n in nomes:
            full = os.path.join(raiz, n)
            try:
                itens.append({"arq": os.path.relpath(full, WORKSPACE), "bytes": os.path.getsize(full)})
            except Exception:
                pass
        if len(itens) > 500:
            break
    return {"ok": True, "workspace": WORKSPACE, "arquivos": itens}


# ==================== CÉREBRO (ARCH NEURAL v12 — motor Node servindo o FINAL) ====================
# O cérebro FINAL (v12, 491MB) usa o motor v12 (Node). A ponte roda esse motor como
# serviço ao lado (porta 8479) e conversa com ele — cópia isolada em cerebro/cerebro_v12.json.
V12_URL = "http://127.0.0.1:8479"
V12_JS = os.path.join(CEREBRO_DIR, "motor_v12.js")
_v12_iniciado = False


def _v12_no_ar():
    try:
        urllib.request.urlopen(V12_URL + "/status", timeout=6)   # pulso autônomo pode deixá-lo ocupado
        return True
    except Exception:
        return False


def _garantir_v12():
    global _v12_iniciado
    if _v12_no_ar():
        return True
    if not os.path.exists(V12_JS):
        return False
    with _cerebro_lock:
        if _v12_no_ar():
            return True
        import subprocess
        try:
            # --max-old-space-size=8192: 8GB de heap (cérebro de 2M arestas é pesado na RAM)
            proc = subprocess.Popen(["node", "--max-old-space-size=8192", V12_JS], cwd=CEREBRO_DIR,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _v12_iniciado = True
        except Exception:
            return False
        V12_PAGINACAO["proc"] = proc   # o programa BIM salva e fecha este motor ao sair
        _v12_paginar(proc.pid)   # BIM V3.1: teto de RAM (leitura com paginação), nunca os 8 GB inteiros
        espera = int(os.environ.get("BIM_CEREBRO_ESPERA_S", "240"))   # com teto, carregar demora mais
        for _ in range(espera):
            if _v12_no_ar():
                return True
            time.sleep(1)
    return _v12_no_ar()


# ---- BIM V3.1 (16/11/2026, pedido do doug: "para qualquer projeto use leitura com paginação") ----
# Usa a paginação já feita no projeto: FORJA\FABRICA_REGRAS_V1\DESTILACAO_PAGINADA_V1\paginacao.py (limitar = teto
# rígido de RAM residente com SetProcessWorkingSetSizeEx). O cérebro antigo continua o MESMO; acima do teto o Windows
# guarda as páginas frias no disco e traz de volta quando a conta precisa (fica mais lento, não ocupa a RAM toda).
PAGINACAO_DIR = r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\FABRICA_REGRAS_V1\DESTILACAO_PAGINADA_V1"
V12_PAGINACAO = {"teto_gb": None, "aplicado": False, "erro": ""}


def _v12_teto_gb():
    """Teto: BIM_CEREBRO_TETO_GB se definido; senão a regra da extração paginada (RAM livre - 3 GB), entre 1 e 2 GB."""
    if os.environ.get("BIM_CEREBRO_TETO_GB"):
        try:
            v = float(os.environ["BIM_CEREBRO_TETO_GB"])
            if v == v and 0.5 <= v <= 8:                # número de verdade, entre 0,5 e 8 GB
                return round(v, 2)
        except ValueError:
            pass
    try:
        import psutil
        livre = psutil.virtual_memory().available / 2 ** 30
    except Exception:
        livre = 4.0
    return round(max(1.0, min(2.0, livre - 3.0)), 2)


def _v12_paginar(pid):
    try:
        if PAGINACAO_DIR not in sys.path:
            sys.path.insert(0, PAGINACAO_DIR)
        import paginacao
        teto = _v12_teto_gb()
        ok = paginacao.limitar(pid, teto)
        V12_PAGINACAO.update({"teto_gb": teto, "aplicado": bool(ok), "erro": "" if ok else "o Windows recusou o teto"})
    except Exception as e:
        V12_PAGINACAO.update({"aplicado": False, "erro": str(e)})


def _v12_post(rota, obj, timeout=60):
    corpo = json.dumps(obj).encode("utf-8")
    req = urllib.request.Request(V12_URL + rota, data=corpo,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def brain_say(texto):
    if not texto or not texto.strip():
        return {"ok": False, "erro": "texto vazio"}
    if not _garantir_v12():
        return {"ok": False, "erro": "motor do cérebro (v12/Node) não está no ar"}
    try:
        d = _v12_post("/enviar", {"texto": texto.strip()})
        return {"ok": True, "fala": d.get("fala") or "",
                "aprendeu": bool(d.get("aprendeuErro")), "boca": bool(d.get("bocaAtiva"))}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


def brain_teach(pergunta, resposta):
    if not pergunta or not resposta:
        return {"ok": False, "erro": "faltou pergunta ou resposta"}
    if not _garantir_v12():
        return {"ok": False, "erro": "motor v12 offline"}
    try:
        _v12_post("/enviar", {"texto": pergunta.strip()})
        d = _v12_post("/enviar", {"texto": "na verdade " + resposta.strip()[:400]})
        return {"ok": True, "aprendeu": bool(d.get("aprendeuErro"))}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


def brain_save():
    if not _v12_no_ar():
        return {"ok": True, "salvou": False}
    try:
        _v12_post("/salvar", {}, timeout=180)
        return {"ok": True, "salvou": True}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


def brain_stats():
    existe = os.path.exists(os.path.join(CEREBRO_DIR, "cerebro_v12.json"))
    if not _v12_no_ar():
        return {"ok": True, "carregado": False, "motor": "v12", "existe": existe, "paginacao": {k: v for k, v in V12_PAGINACAO.items() if k != "proc"}}
    try:
        with urllib.request.urlopen(V12_URL + "/status", timeout=5) as r:
            d = json.loads(r.read().decode("utf-8"))
        return {"ok": True, "carregado": True, "motor": "v12", "nos": d.get("nos"), "arestas": d.get("arestas"),
                "paginacao": {k: v for k, v in V12_PAGINACAO.items() if k != "proc"}}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


# ==================== GRAFO DE APRENDIZADO (BIM V3, 15/11/2026) ====================
_BIM_GEP_MOD = None
_BIM_CONVERSA_MOD = None


def _bim_conversa():
    global _BIM_CONVERSA_MOD
    if _BIM_CONVERSA_MOD is None:
        aqui = os.path.dirname(os.path.abspath(__file__))
        if aqui not in sys.path:
            sys.path.insert(0, aqui)
        import bim_conversa
        _BIM_CONVERSA_MOD = bim_conversa
    return _BIM_CONVERSA_MOD


AO_SAIR = []   # o programa BIM (app\bim_programa.py) põe aqui como fechar a janela e os servidores
UI_COMANDOS = []  # entrada local para testes/atalhos; a tela consome pelo mesmo fluxo de conversa
UI_COMANDOS_TRAVA = threading.Lock()
_BIM_CONSELHO_MOD = None


def _bim_conselho():
    """Conselho de agentes (bim_conselho.py, 17/11): o círculo só começa a rodar quando a tela pede o estado pela 1ª vez."""
    global _BIM_CONSELHO_MOD
    if _BIM_CONSELHO_MOD is None:
        aqui = os.path.dirname(os.path.abspath(__file__))
        if aqui not in sys.path:
            sys.path.insert(0, aqui)
        import bim_conselho
        _BIM_CONSELHO_MOD = bim_conselho
    return _BIM_CONSELHO_MOD


def _ouvir_com_conselho(b):
    """A conversa tem prioridade: o círculo pausa enquanto o BIM ouve e pensa; depois discute o que o doug disse."""
    cons = _BIM_CONSELHO_MOD
    if cons:
        cons.conversa_comecou()
    try:
        r = _bim_conversa().ouvir_e_pensar(b.get("wav_b64", ""), b.get("historico") or [], b.get("projeto", ""), b.get("tour_ativo") is True,
                                           texto_direto=(str(b.get("texto"))[:2000] if isinstance(b.get("texto"), str) and b.get("texto").strip() else None))
    finally:
        if cons:
            cons.conversa_terminou()
    # 07/12: comando (mudar a tela, conta, pesquisa, pergunta sobre a tela) não vira assunto do conselho; só conversa e tarefa viram
    _hid = (r.get("habilidade") or {}).get("id") if isinstance(r, dict) and isinstance(r.get("habilidade"), dict) else None
    if cons and isinstance(r, dict) and r.get("texto_interno") and _hid not in ("tela", "minha_tela", "conta", "capacidades", "pesquisa_web", "modo"):
        cons.tema(str(r.get("texto_interno"))[:300], tarefa=bool(r.get("habilidade")))   # tarefa -> plano revisado (Elefante-Peixinho)
    return r


def _bim_gep():
    """Carrega o bim_gep.py (mesma pasta) só quando usado: se o E: ou o contrato faltarem, o resto da ponte segue."""
    global _BIM_GEP_MOD
    if _BIM_GEP_MOD is None:
        aqui = os.path.dirname(os.path.abspath(__file__))
        if aqui not in sys.path:
            sys.path.insert(0, aqui)
        import bim_gep
        _BIM_GEP_MOD = bim_gep
    return _BIM_GEP_MOD


# ==================== HTTP ====================

class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        origem = self.headers.get("Origin", "")
        if origem in ORIGENS_OK:
            self.send_header("Access-Control-Allow-Origin", origem)
        elif origem == "":
            self.send_header("Access-Control-Allow-Origin", "*")  # curl/local
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    # ---- BIM V3.2 (16/11/2026): proteção da ponte (achado da bancada de atacantes) ----
    # Antes, qualquer página aberta no navegador conseguia mandar pedidos para a ponte (ela não olhava de onde vinham).
    # Agora só passa pedido: (1) endereçado a 127.0.0.1/localhost nesta porta; (2) sem Origin ou com Origin da tela do BIM;
    # (3) POST só com corpo JSON (Content-Type application/json), de até 4 MB.
    CORPO_MAX = 4 * 1024 * 1024
    # conexão que continua aberta entre pedidos (a tela pede várias coisas seguidas; sem isso o Windows esgota as portas
    # temporárias com muitos pedidos rápidos — estresse G10, 16/11). Toda resposta já leva Content-Length.
    protocol_version = "HTTP/1.1"

    def _recusar(self, metodo):
        porta = str(self.server.server_address[1])
        host = (self.headers.get("Host") or "").strip().lower()
        if host not in ("127.0.0.1:" + porta, "localhost:" + porta):
            return 403, "endereço não aceito"
        origem = self.headers.get("Origin")
        if origem is not None and origem not in ORIGENS_OK:
            return 403, "origem não aceita"
        if metodo == "POST":
            tipo = (self.headers.get("Content-Type") or "").lower()
            if not tipo.startswith("application/json"):
                return 415, "a ponte só aceita JSON"
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return 400, "tamanho inválido"
            if n > self.CORPO_MAX:
                return 413, "pedido grande demais"
        return None

    def _json(self, obj, code=200):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _fluxo_conversa(self, b):
        """NDJSON: preserva a rota JSON anterior e nunca repete o pedido."""
        _bim_conversa()  # inicializa o caminho de importação antes dos headers
        import bim_fluxo
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        conectado = True

        def enviar(evento):
            nonlocal conectado
            if not conectado:
                return
            try:
                self.wfile.write((json.dumps(evento, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
                self.wfile.flush()
            except OSError:
                conectado = False  # não reexecuta nem interrompe uma ação já iniciada

        with bim_fluxo.rastrear(enviar):
            bim_fluxo.emitir("pedido", "Pedido aceito pela ponte local.")
            try:
                resultado = _ouvir_com_conselho(b)
            except Exception:
                resultado = {"ok": False, "erro": "Falha interna no processamento do pedido."}
            bim_fluxo.finalizar(resultado)

    def _arquivo(self, caminho, tipo):
        """Manda um arquivo do banco de mídias (com pedaço/Range, para o vídeo tocar e pular sem baixar tudo)."""
        tam = os.path.getsize(caminho)
        ini, fim, cod = 0, tam - 1, 200
        rg = self.headers.get("Range") or ""
        m = re.match(r"bytes=(\d*)-(\d*)", rg)
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                ini = int(m.group(1)); fim = int(m.group(2)) if m.group(2) else tam - 1
            else:
                ini = max(0, tam - int(m.group(2)))
            fim = min(fim, tam - 1); cod = 206
        n = max(0, fim - ini + 1)
        self.send_response(cod)
        self._cors()
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(n))
        self.send_header("Cache-Control", "max-age=3600")
        if cod == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (ini, fim, tam))
        self.end_headers()
        with open(caminho, "rb") as f:
            f.seek(ini)
            falta = n
            while falta > 0:
                bloco = f.read(min(falta, 256 * 1024))
                if not bloco:
                    break
                try:
                    self.wfile.write(bloco)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                falta -= len(bloco)

    def _corpo_json(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0:
                return {}
            self.connection.settimeout(30)          # corpo prometido e não enviado não prende o fio para sempre
            b = json.loads(self.rfile.read(n).decode("utf-8"))
            return b if isinstance(b, dict) else None
        except Exception:
            return None

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        u = urlparse(self.path)
        rec = self._recusar("POST")
        if rec:
            try:                                     # lê e descarta o corpo recusado (em pedaços de 1 MB, até 128 MB) para não
                n = int(self.headers.get("Content-Length") or 0)   # derrubar a conexão de quem mandou (estresse G3, 16/11)
                if n > 128 * 1024 * 1024:
                    self.close_connection = True
                else:
                    self.connection.settimeout(15)
                    while n > 0:
                        lido = self.rfile.read(min(n, 1024 * 1024))
                        if not lido:
                            break
                        n -= len(lido)
            except Exception:
                self.close_connection = True
            return self._json({"ok": False, "erro": rec[1]}, rec[0])
        b = self._corpo_json()
        if b is None:
            return self._json({"ok": False, "erro": "corpo precisa ser um objeto JSON"}, 400)
        try:
            if u.path == "/api/mem/add":
                n = mem_add(b.get("texto", ""), b.get("fonte", "nota"), b.get("tipo", "fact"), b.get("projeto", "geral"))
                return self._json({"ok": True, "adicionados": n})
            if u.path == "/api/mem/ingest_path":
                return self._json(mem_ingest_path(b.get("path", ""), b.get("projeto")))
            if u.path == "/api/mem/search":
                res = mem_search(b.get("query", ""), int(b.get("k", 5)), float(b.get("limiar", 0.35)), b.get("projeto"))
                return self._json({"ok": True, "resultados": res})
            if u.path == "/api/mem/forget":
                return self._json(mem_forget(b.get("fonte"), b.get("projeto")))
            if u.path == "/api/agents/ingest_all":
                return self._json(ingerir_agentes())
            if u.path == "/api/brain/say":
                return self._json(brain_say(b.get("texto", "")))
            if u.path == "/api/brain/teach":
                return self._json(brain_teach(b.get("pergunta", ""), b.get("resposta", "")))
            if u.path == "/api/brain/save":
                return self._json(brain_save())
            if u.path == "/api/exec/write":
                return self._json(exec_write(b.get("path", ""), b.get("content", "")))
            if u.path == "/api/exec/run":
                return self._json(exec_run(b.get("cmd", ""), int(b.get("timeout", 120))))
            if u.path == "/api/self/save":
                return self._json(self_salvar(b or {}))
            if u.path == "/api/provedores/configurar":
                _bim_conversa()
                import bim_provedores
                return self._json(bim_provedores.configurar(
                    b.get("provedor", ""), b.get("modelo", ""), b.get("chave", ""),
                    bool(b.get("remover_chave")), b.get("ativar") is not False))
            if u.path == "/api/provedores/testar":
                _bim_conversa()
                import bim_provedores
                return self._json(bim_provedores.testar(b.get("provedor"), b.get("modelo")))
            if u.path == "/api/equipe/planejar":
                _bim_conversa()
                import bim_equipe
                return self._json(bim_equipe.consultar(b.get("objetivo", ""), b.get("contexto", "")))
            # ---- BIM V3: grafo de aprendizado (contrato GEP V1, E:\NERAEL_GEP\bim.gep.sqlite) ----
            if u.path == "/api/gep/turno":
                return self._json(_bim_gep().turno(b.get("texto", ""), b.get("rota", "conversa"), b.get("modelo", ""),
                                                   b.get("especialista", ""), b.get("ferramentas") or [],
                                                   b.get("projeto", ""), b.get("resposta", "")))
            if u.path == "/api/gep/inicio":          # V3.2: o episódio nasce no começo do pedido
                return self._json(_bim_gep().turno_inicio(b.get("texto", ""), b.get("rota", "conversa"), b.get("modelo", ""),
                                                          b.get("especialista", ""), b.get("ferramentas") or [],
                                                          b.get("projeto", "")))
            if u.path == "/api/gep/resposta":        # a resposta do modelo vira só arquivo-alvo ligado ao episódio
                return self._json(_bim_gep().turno_resposta(b.get("ep"), b.get("resposta", ""), b.get("modelo", "")))
            if u.path == "/api/gep/feedback":
                return self._json(_bim_gep().feedback(b.get("ep"), b.get("nota"), b.get("texto", "")))
            if u.path == "/api/gep/feedback_texto":
                return self._json(_bim_gep().feedback_por_texto(b.get("texto", ""), b.get("ep")))
            if u.path == "/api/gep/grafo":
                return self._json(_bim_gep().grafo(b.get("limite", 220), b.get("incluir") or []))
            if u.path == "/api/gep/sugerir":
                return self._json(_bim_gep().sugerir(b.get("texto", "")))
            # ---- BIM V3.3: conversa só por voz (bim_conversa.py: ouvido, maestro, voz e imagens) ----
            if u.path in ("/api/conversa/ouvir", "/api/conversa/texto/fluxo", "/api/conversa/texto"):
                _bim_conversa()  # resolve o módulo também nas chamadas de voz e JSON
                import bim_fluxo
                if u.path != "/api/conversa/ouvir" or b.get("texto") is not None:
                    try:
                        b["texto"] = bim_fluxo.normalizar_pedido_texto(b.get("texto"))
                    except ValueError as e:
                        return self._json({"ok": False, "erro": str(e)}, 400)
                try:
                    with bim_fluxo.sessao_exclusiva():
                        if u.path == "/api/conversa/texto/fluxo":
                            return self._fluxo_conversa(b)
                        return self._json(_ouvir_com_conselho(b))
                except bim_fluxo.ConversaOcupada as e:
                    return self._json({"ok": False, "erro": str(e)}, 409)
            if u.path == "/api/ui/comando":
                _bim_conversa()
                import bim_fluxo
                try:
                    texto = bim_fluxo.normalizar_pedido_texto(b.get("texto"))
                except ValueError as e:
                    return self._json({"ok": False, "erro": str(e)}, 400)
                with UI_COMANDOS_TRAVA:
                    UI_COMANDOS.append(texto)
                return self._json({"ok": True, "na_fila": len(UI_COMANDOS)})
            if u.path == "/api/midias/buscar":       # 02/12: banco de mídias com tags (bim_midias.py)
                _bim_conversa()
                import bim_midias
                return self._json({"ok": True, "midias": bim_midias.buscar(b.get("termos") or b.get("texto") or "", int(b.get("k") or 8))})
            if u.path == "/api/conselho/ligar":
                return self._json(_bim_conselho().ligar(b.get("ligado") is not False))
            if u.path == "/api/conselho/tema":
                t = b.get("tema")
                return self._json(_bim_conselho().tema(t if isinstance(t, str) else ""))
            if u.path == "/api/conselho/avisos":
                return self._json(_bim_conselho().pegar_avisos())
            if u.path == "/api/agenda/vencidos":      # 26/11: lembretes cuja hora chegou; cada um sai uma vez só (bim_agenda.py)
                _bim_conversa()
                import bim_agenda
                return self._json({"ok": True, "vencidos": bim_agenda.vencidos(limite=3)})
            if u.path == "/api/claude/respostas":     # 06/12: respostas novas do Claude na caixa (bim_claude.py); cada uma sai uma vez só
                _bim_conversa()
                import bim_claude
                import bim_acoes
                novas = bim_claude.respostas_novas(marcar=True, limite=3)
                return self._json({"ok": True, "falas": [bim_acoes._fala(bim_claude.frase_da_resposta(r), "CLAUDE") for r in novas]})
            if u.path == "/api/gerente/aviso":       # 28/11: o gerente do desenvolvimento fala sozinho de tempos em tempos (bim_gerente.py)
                _bim_conversa()
                import bim_gerente
                return self._json(bim_gerente.aviso_periodico())
            if u.path == "/api/conversa/falar":
                return self._json(_bim_conversa().falar(b.get("texto", ""), b.get("tom", "calmo"), b.get("voz")))
            if u.path == "/api/conversa/imagem":
                return self._json(_bim_conversa().imagem(b.get("prompt", ""), b.get("n", 1)))
            if u.path == "/api/programa/sair":     # botão "sair" da tela do programa BIM (bim_programa.py)
                if not AO_SAIR:
                    return self._json({"ok": False, "erro": "a ponte não está dentro do programa BIM"})
                threading.Thread(target=lambda: [f() for f in list(AO_SAIR)], daemon=True).start()
                return self._json({"ok": True})
            if u.path == "/api/brain/say":
                return self._json(brain_say(b.get("texto", "")))
            if u.path == "/api/brain/teach":
                return self._json(brain_teach(b.get("pergunta", ""), b.get("resposta", "")))
            if u.path == "/api/brain/save":
                return self._json(brain_save())
            return self._json({"ok": False, "erro": "rota POST desconhecida"}, 404)
        except Exception as e:
            return self._json({"ok": False, "erro": "falha interna: " + str(e)}, 500)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        rec = self._recusar("GET")
        if rec:
            return self._json({"ok": False, "erro": rec[1]}, rec[0])
        try:
            if u.path == "/api/ping":
                return self._json({"ok": True, "bridge": "BIM", "versao": 3, "rag": True, "gep": True})
            if u.path == "/api/ui/comando":
                with UI_COMANDOS_TRAVA:
                    texto = UI_COMANDOS.pop(0) if UI_COMANDOS else None
                return self._json({"ok": True, "texto": texto})
            if u.path == "/api/mem/stats":
                return self._json(mem_stats())
            if u.path == "/api/mem/projetos":
                return self._json(mem_projetos())
            if u.path == "/api/agents":
                return self._json(listar_agentes())
            if u.path == "/api/brain/stats":
                return self._json(brain_stats())
            if u.path == "/api/exec/ls":
                return self._json(exec_ls())
            if u.path == "/api/self":
                return self._json({"ok": True, "self": self_ler()})
            if u.path == "/api/conversa/saude":
                return self._json(_bim_conversa().saude())
            if u.path == "/api/provedores":
                _bim_conversa()
                import bim_provedores
                return self._json(bim_provedores.status())
            if u.path == "/api/conversas/previa":
                _bim_conversa()
                import bim_conversas
                try:
                    inicio = int(q.get("inicio", ["0"])[0])
                except ValueError:
                    return self._json({"ok": False, "erro": "Posição inválida."}, 400)
                r = bim_conversas.previa(q.get("id", [""])[0], inicio, q.get("versao", [""])[0])
                return self._json(r, 200 if r.get("ok") else 404)
            if u.path == "/api/conversas/arvore":
                _bim_conversa()
                import bim_conversas
                return self._json(bim_conversas.arvore())
            if u.path == "/api/agenda/pendentes":
                _bim_conversa()
                import bim_agenda
                return self._json({"ok": True, "pendentes": bim_agenda.pendentes(20)})
            if u.path == "/api/gerente/estado":
                _bim_conversa()
                import bim_gerente
                r = bim_gerente.resumo_desenvolvimento()
                return self._json({"ok": True, "feito_em": r.get("feito_em"), "agora": r.get("agora"),
                                   "trava": r.get("trava"), "rodando": r.get("rodando", []),
                                   "terminou": r.get("terminou", []), "travou": r.get("travou", []),
                                   "esperando": r.get("esperando", 0), "precisa_do_doug": r.get("precisa_do_doug", []),
                                   "pedidos_novos": r.get("pedidos_novos_na_fila", []),
                                   "sem_ficha": r.get("sem_ficha", 0)})
            if u.path == "/api/tela/ajustes":      # 18/11: ajustes que o doug pediu por voz (bim_tela.py)
                _bim_conversa()
                import bim_tela
                return self._json(bim_tela.estado())
            if u.path == "/api/conselho/estado":
                c = _bim_conselho()
                if os.environ.get("BIM_CONSELHO", "1") != "0":
                    c.iniciar()
                return self._json(c.estado())
            if u.path == "/api/gep/stats":
                return self._json(_bim_gep().stats())
            if u.path.startswith("/midia/"):          # 02/12: arquivo de uma mídia do banco (só ids do banco, nunca caminho de fora)
                _bim_conversa()
                import bim_midias
                partes = u.path.split("/")
                if len(partes) != 4 or partes[3] not in ("imagem", "video"):
                    return self._json({"ok": False, "erro": "use /midia/<id>/imagem ou /midia/<id>/video"}, 400)
                arq = bim_midias.arquivo(partes[2], partes[3])
                if not arq:
                    return self._json({"ok": False, "erro": "mídia não encontrada"}, 404)
                return self._arquivo(arq, "image/jpeg" if partes[3] == "imagem" else "video/mp4")
            if u.path == "/api/midias/stats":
                _bim_conversa()
                import bim_midias
                return self._json(bim_midias.stats())
            if u.path == "/api/gep/grafo":
                return self._json(_bim_gep().grafo(int((q.get("limite") or [220])[0])))
            if u.path == "/api/fs/list":
                p = (q.get("path") or [""])[0]
                if not p:
                    return self._json({"ok": False, "erro": "falta ?path="}, 400)
                return self._json(listar(p))
            if u.path == "/api/fs/collect":
                p = (q.get("path") or [""])[0]
                if not p:
                    return self._json({"ok": False, "erro": "falta ?path="}, 400)
                try:
                    maxa = int((q.get("max") or [MAX_ARQUIVOS_PADRAO])[0])
                except ValueError:
                    maxa = MAX_ARQUIVOS_PADRAO
                return self._json(coletar(p, max(1, min(maxa, 1000))))
            return self._json({"ok": False, "erro": "rota desconhecida"}, 404)
        except Exception as e:  # nunca derruba o servidor
            return self._json({"ok": False, "erro": "falha interna: " + str(e)}, 500)

    def log_message(self, *a):  # silencioso
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8471)
    args = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"BIM bridge no ar em http://127.0.0.1:{args.port}  (Ctrl+C para parar)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBIM bridge encerrada.")


if __name__ == "__main__":
    main()
