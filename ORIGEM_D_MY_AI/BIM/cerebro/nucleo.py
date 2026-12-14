# -*- coding: utf-8 -*-
"""
nucleo.py  —  Conversor CEREBRO (JSON)  <->  LOGICA (texto legivel)

Ideia central
-------------
O arquivo `cerebro_lab.json` e' um GRAFO: uma lista de NEURONIOS (nodes) e uma
lista de SINAPSES (edges), mais varias secoes de CONFIG no topo. Em JSON minificado
isso e' ilegivel. Aqui a gente "decompila" esse grafo para um formato de texto que
parece codigo/config (um NEURONIO por linha, uma SINAPSE por linha), da' pra abrir,
ler, dar grep, editar a mao, e depois "recompilar" de volta pra JSON SEM PERDER NADA.

Formato .logica (uma entidade por linha)
----------------------------------------
    NEURONIO @ord=0 id="AM_0" camada="amigdala" threshold=180 acumulador=0 ...
    SINAPSE  @ord=12 id="e_1" from="SELF_CORE" to="n_1" peso=1 hebb_count=324 ...

Regras:
  * A 1a palavra e' a TAG (NEURONIO / SINAPSE).
  * Depois vem pares  chave=valor  separados por espaco.
  * O VALOR e' sempre JSON valido (string entre aspas, numero cru, true/false/null,
    array/objeto compacto). Por isso espacos dentro de "foto imagem" nao quebram nada.
  * Os nomes de chave sao EXATOS aos do JSON (inclusive o "_" da frente). Nao mexo
    nos nomes porque o cerebro tem pares tipo `ativacoes` e `_ativacoes` que colidiriam.
  * `@ord` e' um marcador SO da ferramenta (guarda a posicao original) pra garantir
    round-trip identico. Ele nao existe no cerebro e some' na recompilacao.

Garantia de losslessness: `verificar()` recompila e compara objeto-a-objeto com o
original. Se qualquer valor divergir, ele acusa.
"""

import json
import os
import glob

TAG_NO = "NEURONIO"
TAG_SINAPSE = "SINAPSE"
ORD = "@ord"

_dec = json.JSONDecoder()


# --------------------------------------------------------------------------- #
#  Serializacao de UMA entidade (dict) <-> UMA linha de texto
# --------------------------------------------------------------------------- #
def _valor_para_texto(v):
    # compacto, sem espacos superfluos, unicode preservado
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def _ordem_chaves(obj, preferidas):
    """Chaves 'preferidas' primeiro (na ordem dada), o resto em ordem alfabetica.
    Puramente cosmetico — nao afeta losslessness."""
    presentes = set(obj.keys())
    cabeca = [k for k in preferidas if k in presentes]
    resto = sorted(k for k in presentes if k not in cabeca)
    return cabeca + resto


_PREF_NO = ["id", "camada", "text", "tipo", "threshold", "acumulador", "mass",
            "_disparos", "_plasticidade", "_decay_regime", "_valor_info",
            "_tipo_cognitivo", "_consolidado", "_eh_parasita"]
_PREF_SINAPSE = ["id", "from", "to", "peso", "hebb_count", "tipo", "_valencia",
                 "_dormindo", "ordem"]


def entidade_para_linha(tag, obj, ordinal):
    partes = [tag, f"{ORD}={ordinal}"]
    pref = _PREF_NO if tag == TAG_NO else _PREF_SINAPSE
    for k in _ordem_chaves(obj, pref):
        partes.append(f"{k}={_valor_para_texto(obj[k])}")
    return " ".join(partes)


def linha_para_entidade(linha):
    """Retorna (tag, ordinal, obj). `obj` NAO contem @ord."""
    linha = linha.rstrip("\n")
    esp = linha.find(" ")
    tag = linha[:esp]
    i = esp + 1
    n = len(linha)
    ordinal = None
    obj = {}
    while i < n:
        # pula espacos
        while i < n and linha[i] == " ":
            i += 1
        if i >= n:
            break
        eq = linha.find("=", i)
        chave = linha[i:eq]
        # valor comeca em eq+1; usa raw_decode que para exatamente no fim do valor
        valor, fim = _dec.raw_decode(linha, eq + 1)
        i = fim
        if chave == ORD:
            ordinal = valor
        else:
            obj[chave] = valor
    return tag, ordinal, obj


# --------------------------------------------------------------------------- #
#  Carregar / salvar o JSON grande
# --------------------------------------------------------------------------- #
def carregar_cerebro(caminho):
    with open(caminho, "r", encoding="utf-8") as f:
        return json.load(f)


def salvar_cerebro(cerebro, caminho, indentado=False):
    with open(caminho, "w", encoding="utf-8") as f:
        if indentado:
            json.dump(cerebro, f, ensure_ascii=False, indent=1)
        else:
            json.dump(cerebro, f, ensure_ascii=False, separators=(",", ":"))


# --------------------------------------------------------------------------- #
#  DECOMPILAR:  cerebro.json -> pasta com .logica + config + manifesto
# --------------------------------------------------------------------------- #
ARESTAS_POR_ARQUIVO = 40000


def decompilar(caminho_json, pasta_saida):
    cerebro = carregar_cerebro(caminho_json)
    os.makedirs(pasta_saida, exist_ok=True)
    pasta_nos = os.path.join(pasta_saida, "nos")
    pasta_sin = os.path.join(pasta_saida, "sinapses")
    pasta_cfg = os.path.join(pasta_saida, "config")
    for p in (pasta_nos, pasta_sin, pasta_cfg):
        os.makedirs(p, exist_ok=True)

    manifesto = {"origem": os.path.basename(caminho_json),
                 "secoes_ordem": list(cerebro.keys()),
                 "arestas_por_arquivo": ARESTAS_POR_ARQUIVO,
                 "n_nos": 0, "n_arestas": 0, "camadas": {}, "secoes_config": []}

    # --- NEURONIOS agrupados por camada (mas @ord preserva a ordem global) ---
    nos = cerebro.get("nodes", [])
    manifesto["n_nos"] = len(nos)
    por_camada = {}
    for idx, no in enumerate(nos):
        cam = no.get("camada", "SEM_CAMADA")
        por_camada.setdefault(cam, []).append((idx, no))
    for cam in sorted(por_camada):
        nome_arq = _safe(cam) + ".logica"
        manifesto["camadas"][cam] = nome_arq
        with open(os.path.join(pasta_nos, nome_arq), "w", encoding="utf-8") as f:
            f.write(f"# CAMADA: {cam}  ({len(por_camada[cam])} neuronios)\n")
            f.write("# formato: NEURONIO @ord=<pos original> chave=valor ...\n\n")
            for idx, no in por_camada[cam]:
                f.write(entidade_para_linha(TAG_NO, no, idx) + "\n")

    # --- SINAPSES em blocos ---
    arestas = cerebro.get("edges", [])
    manifesto["n_arestas"] = len(arestas)
    parte = 0
    for base in range(0, len(arestas), ARESTAS_POR_ARQUIVO):
        bloco = arestas[base:base + ARESTAS_POR_ARQUIVO]
        nome_arq = f"parte_{parte:03d}.logica"
        with open(os.path.join(pasta_sin, nome_arq), "w", encoding="utf-8") as f:
            f.write(f"# SINAPSES {base}..{base+len(bloco)-1}\n")
            f.write("# formato: SINAPSE @ord=<pos original> from=.. to=.. peso=.. ...\n\n")
            for j, ar in enumerate(bloco):
                f.write(entidade_para_linha(TAG_SINAPSE, ar, base + j) + "\n")
        parte += 1

    # --- CONFIG (tudo que nao e' nodes/edges) como JSON legivel ---
    for chave, valor in cerebro.items():
        if chave in ("nodes", "edges"):
            continue
        nome_arq = _safe(chave) + ".json"
        manifesto["secoes_config"].append({"chave": chave, "arquivo": nome_arq})
        with open(os.path.join(pasta_cfg, nome_arq), "w", encoding="utf-8") as f:
            json.dump(valor, f, ensure_ascii=False, indent=2)

    with open(os.path.join(pasta_saida, "_MANIFESTO.json"), "w", encoding="utf-8") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)

    _escrever_indice(pasta_saida, manifesto)
    return manifesto


def _safe(nome):
    return "".join(c if (c.isalnum() or c in "_-") else "_" for c in str(nome))


# --------------------------------------------------------------------------- #
#  RECOMPILAR:  pasta .logica -> cerebro.json
# --------------------------------------------------------------------------- #
def recompilar(pasta_entrada, caminho_json_saida, indentado=False):
    with open(os.path.join(pasta_entrada, "_MANIFESTO.json"), "r", encoding="utf-8") as f:
        manifesto = json.load(f)

    # nos
    nos_por_ord = {}
    for arq in glob.glob(os.path.join(pasta_entrada, "nos", "*.logica")):
        _ler_logica(arq, nos_por_ord)
    nos = [nos_por_ord[i] for i in range(manifesto["n_nos"])]

    # arestas
    ar_por_ord = {}
    for arq in glob.glob(os.path.join(pasta_entrada, "sinapses", "*.logica")):
        _ler_logica(arq, ar_por_ord)
    arestas = [ar_por_ord[i] for i in range(manifesto["n_arestas"])]

    # config
    cfg = {}
    for sec in manifesto["secoes_config"]:
        with open(os.path.join(pasta_entrada, "config", sec["arquivo"]), "r", encoding="utf-8") as f:
            cfg[sec["chave"]] = json.load(f)

    # remonta na ordem original das secoes
    cerebro = {}
    for chave in manifesto["secoes_ordem"]:
        if chave == "nodes":
            cerebro["nodes"] = nos
        elif chave == "edges":
            cerebro["edges"] = arestas
        else:
            cerebro[chave] = cfg[chave]

    salvar_cerebro(cerebro, caminho_json_saida, indentado=indentado)
    return {"n_nos": len(nos), "n_arestas": len(arestas)}


def _ler_logica(arq, destino_por_ord):
    with open(arq, "r", encoding="utf-8") as f:
        for linha in f:
            if not linha.strip() or linha.lstrip().startswith("#"):
                continue
            _tag, ordinal, obj = linha_para_entidade(linha)
            destino_por_ord[int(ordinal)] = obj


# --------------------------------------------------------------------------- #
#  VERIFICAR round-trip (losslessness)
# --------------------------------------------------------------------------- #
def verificar(caminho_json, pasta_tmp):
    original = carregar_cerebro(caminho_json)
    decompilar(caminho_json, pasta_tmp)
    saida = os.path.join(pasta_tmp, "_recompilado.json")
    recompilar(pasta_tmp, saida)
    recompilado = carregar_cerebro(saida)
    dif = _primeira_diferenca(original, recompilado)
    return dif  # None == identico


def _primeira_diferenca(a, b, caminho="raiz"):
    if type(a) != type(b):
        # int vs float com mesmo valor conta como igual
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a == b:
            return None
        return f"{caminho}: tipo {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, dict):
        if a.keys() != b.keys():
            so_a = set(a) - set(b)
            so_b = set(b) - set(a)
            return f"{caminho}: chaves diferentes (so no original: {so_a}; so no recompilado: {so_b})"
        for k in a:
            d = _primeira_diferenca(a[k], b[k], f"{caminho}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{caminho}: tamanho lista {len(a)} != {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = _primeira_diferenca(x, y, f"{caminho}[{i}]")
            if d:
                return d
        return None
    if a != b:
        return f"{caminho}: {a!r} != {b!r}"
    return None


# --------------------------------------------------------------------------- #
#  Indice legivel
# --------------------------------------------------------------------------- #
def _escrever_indice(pasta_saida, manifesto):
    linhas = []
    linhas.append(f"# INDICE — {manifesto['origem']} decompilado\n")
    linhas.append(f"- Neuronios: **{manifesto['n_nos']}**  |  Sinapses: **{manifesto['n_arestas']}**\n")
    linhas.append("## Neuronios por camada (`nos/`)")
    for cam in sorted(manifesto["camadas"]):
        linhas.append(f"- `nos/{manifesto['camadas'][cam]}` — camada **{cam}**")
    linhas.append("\n## Sinapses (`sinapses/`)")
    linhas.append(f"- {manifesto['n_arestas']} sinapses em blocos de {manifesto['arestas_por_arquivo']} (`parte_XXX.logica`)")
    linhas.append("\n## Config (`config/`)")
    for sec in manifesto["secoes_config"]:
        linhas.append(f"- `config/{sec['arquivo']}` — secao `{sec['chave']}`")
    linhas.append("\n## Como usar")
    linhas.append("```bash")
    linhas.append("# procurar um neuronio:      grep 'id=\"BR_33\"' nos/*.logica")
    linhas.append("# ver sinapses de um no:     grep 'from=\"SELF_CORE\"' sinapses/*.logica")
    linhas.append("# recompilar depois de editar: python cerebro.py recompilar <pasta> saida.json")
    linhas.append("```")
    with open(os.path.join(pasta_saida, "00_INDICE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
