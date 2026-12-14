# -*- coding: utf-8 -*-
r"""bim_agente.py — o BIM EXECUTA UMA TAREFA ATÉ O FIM SOZINHO, como o Claude, com os modelos locais (Claude, 06/12/2026).

Pedido do doug (02/12) e do coordenador (06/12): "as 4 ferramentas por baixo" para o BIM conseguir fazer uma tarefa inteira sem o Claude, mantendo o contexto.

AS 4 FERRAMENTAS (o modelo escolhe UMA por passo, em JSON; o CÓDIGO confere e executa):
  1. explorar   listar pasta / procurar texto / ler um trecho de arquivo (só leitura, só nas raízes permitidas, nunca segredos)
  2. escrever   criar ou editar arquivo SÓ dentro da pasta da tarefa (com cópia antes); para mudar um programa REAL do doug entrega uma PROPOSTA (diff), nunca aplica
  3. executar   rodar um .py ou .js da pasta da tarefa (limite de tempo, revisão por palavras, sem apagar/rede/sistema) e ver a saída
  4. memoria    plano em passos, fatos aprendidos, lições (guardadas em disco: a tarefa continua depois de queda, e as lições valem para as próximas tarefas)
  + duas saídas: concluir (só aceita depois de um teste que passou depois da última mudança) e pedir_ajuda (vai para o PARA_O_CLAUDE com o ponto exato).

CONTEXTO: o histórico inteiro fica em disco (log.jsonl); o modelo vê o objetivo, o plano, os fatos, um RESUMO dos passos antigos (feito pelo próprio modelo; se falhar, um resumo
por código) e os últimos passos. Cada passo é gravado: `continuar` retoma do ponto onde parou.
REGRAS DO DOUG: cada escrita e execução passa por bim_gerente.conferir() (as 10 regras). Nada de rede, nada de apagar, Mega só leitura, cérebro do Nerael nunca.
LIMITES HONESTOS: validar = os testes que a própria tarefa escreveu e rodou (não o Nerael); programa real só recebe proposta; modelo pequeno erra: por isso há teto de passos, de tempo e detecção de repetição.
Uso: python bim_agente.py --tarefa "texto" [--nome x] | --continuar ID | --listar
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
import bim_acoes     # noqa: E402
import bim_gerente   # noqa: E402
import bim_maestro   # noqa: E402
import bim_provedores  # noqa: E402

BIM = os.path.dirname(AQUI)
RAIZ = os.path.abspath(os.environ.get('BIM_AGENTE_PASTA') or os.path.join(BIM, 'workspace', 'agente'))
MAX_PASSOS = int(os.environ.get('BIM_AGENTE_MAX_PASSOS') or 40)
TEMPO_MAX_S = float(os.environ.get('BIM_AGENTE_TEMPO_S') or 1800)
TEMPO_EXEC_S = float(os.environ.get('BIM_AGENTE_EXEC_S') or 60)
EXT_OK = ('.py', '.js', '.html', '.css', '.md', '.txt', '.json', '.csv')
MAX_ESCRITA = 60000
_LEITURA_PADRAO = [BIM, r'E:\PROJETOS', r'C:\Users\Douglas\Documents\GitHub',
                   r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA',
                   r'C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso',
                   r'C:\Users\Douglas\Downloads\Feedbacks']
FERRAMENTAS = ['explorar', 'escrever', 'executar', 'memoria', 'concluir', 'pedir_ajuda']
_SEGREDO = re.compile(r'(\.env\b|\.key$|\.pem$|id_rsa|secret|senha|password|passwd|token|cookie|credential|\.kdbx|\.ngb$|login data)', re.I)
_JS_PERIGO = re.compile(r'child_process|require\(\s*[\'"](?:https?|net|dgram|tls|dns|cluster|worker_threads)[\'"]|\bfetch\s*\(|XMLHttpRequest|\bunlink|\brmdir|\brmSync|fs\.rm\b|process\.(?:exit|kill)|\beval\s*\(|new Function', re.I)


def _leitura_raizes(tarefa_dir=None):
    try:
        r = json.loads(os.environ['BIM_AGENTE_LEITURA']) if os.environ.get('BIM_AGENTE_LEITURA') else list(_LEITURA_PADRAO)
    except ValueError:
        r = list(_LEITURA_PADRAO)
    return [os.path.abspath(x) for x in r] + ([os.path.abspath(tarefa_dir)] if tarefa_dir else [])


def _dentro(caminho, raiz):
    try:
        c, r = os.path.normcase(os.path.realpath(caminho)), os.path.normcase(os.path.realpath(raiz))
        return c == r or c.startswith(r.rstrip('\\/') + os.sep)
    except (TypeError, ValueError, OSError):
        return False


def _corta(t, n):
    t = str(t)
    return t if len(t) <= n else t[:n // 2] + '\n[...cortado...]\n' + t[-n // 2:]


class Tarefa:
    r"""Uma tarefa em disco: RAIZ\<id>\ (tarefa.json, log.jsonl, arquivos\, propostas\, RESULTADO.json). Tudo que o agente faz acontece aqui."""

    def __init__(self, pasta):
        self.pasta = os.path.abspath(pasta)
        self.arquivos = os.path.join(self.pasta, 'arquivos')
        self.propostas = os.path.join(self.pasta, 'propostas')
        self.est_arq = os.path.join(self.pasta, 'tarefa.json')
        self.log_arq = os.path.join(self.pasta, 'log.jsonl')
        self.est = None

    @classmethod
    def nova(cls, objetivo, nome=None, base=None):
        nome = re.sub(r'[^a-z0-9]+', '_', (nome or objetivo or 'tarefa').lower())[:40].strip('_') or 'tarefa'
        prefixo, k = time.strftime('%Y%m%d_%H%M%S_') + nome, 1
        tid = prefixo
        while os.path.exists(os.path.join(RAIZ, tid)):       # duas tarefas no mesmo segundo com o mesmo nome nunca dividem a pasta
            k += 1
            tid = '%s_%d' % (prefixo, k)
        t = cls(os.path.join(RAIZ, tid))
        os.makedirs(t.arquivos, exist_ok=True)
        os.makedirs(t.propostas, exist_ok=True)
        t.est = {'id': tid, 'objetivo': str(objetivo)[:2000], 'status': 'andando', 'passo': 0, 'criado': time.strftime('%Y-%m-%d %H:%M:%S'), 'plano': [], 'feito': [],
                 'fatos': [], 'resumo_antigo': '', 'janela': [], 'ultimo_teste_ok': None, 'ultima_mudanca': 0, 'executados': [], 'escritos': [], 'propostas': [],
                 'erros_seguidos': 0, 'segundos': 0.0}
        if base and base.get('pasta') and base.get('arquivos'):   # 07/12: EDITAR/CONTINUAR um programa real = trabalhar numa CÓPIA dentro da tarefa
            t.est['base'] = _copiar_base(t, base)
        t.salvar()
        return t

    @classmethod
    def abrir(cls, tid):
        t = cls(os.path.join(RAIZ, tid))
        with open(t.est_arq, 'r', encoding='utf-8') as fh:
            t.est = json.load(fh)
        return t

    def salvar(self):
        os.makedirs(self.pasta, exist_ok=True)
        tmp = self.est_arq + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(self.est, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, self.est_arq)

    def log(self, **dados):
        dados['quando'] = time.strftime('%Y-%m-%dT%H:%M:%S')
        try:
            with open(self.log_arq, 'a', encoding='utf-8') as fh:
                fh.write(json.dumps(dados, ensure_ascii=False) + '\n')
        except OSError:
            pass


# ------------------------------------------------------------------------------------------------------------- as 4 ferramentas
def _resolver_leitura(t, caminho):
    """caminho relativo = dentro de arquivos\\ da tarefa; absoluto = precisa estar numa raiz permitida e não ser segredo. -> (ok, caminho|erro)"""
    c = str(caminho or '').strip().strip('"')
    if not c:
        return False, 'falta o caminho'
    if _SEGREDO.search(c):
        return False, 'recusado: parece segredo ou credencial'
    abs_ = os.path.abspath(c if os.path.isabs(c) else os.path.join(t.arquivos, c))
    if not any(_dentro(abs_, r) for r in _leitura_raizes(t.pasta)):
        return False, 'fora das pastas que o BIM pode ler'
    if _SEGREDO.search(os.path.basename(abs_)):
        return False, 'recusado: parece segredo ou credencial'
    return True, abs_


def ferramenta_explorar(t, a):
    acao = str(a.get('acao') or 'ler').lower()
    ok, cam = _resolver_leitura(t, a.get('caminho') or '.')
    if not ok:
        if a.get('caminho') in (None, '', '.'):
            cam = t.arquivos
        else:
            return {'ok': False, 'erro': cam}
    if acao == 'listar':
        if not os.path.isdir(cam):
            return {'ok': False, 'erro': 'não é uma pasta'}
        itens = []
        try:
            with os.scandir(cam) as it:
                for e in sorted(it, key=lambda e: (not e.is_dir(), e.name.lower())):
                    if _SEGREDO.search(e.name):
                        continue
                    itens.append(('[pasta] ' if e.is_dir() else '') + e.name)
                    if len(itens) >= 80:
                        break
        except OSError as e:
            return {'ok': False, 'erro': str(e)[:120]}
        return {'ok': True, 'itens': itens, 'cortado': len(itens) >= 80}
    if acao == 'procurar':
        alvo = str(a.get('texto') or '').strip()
        if len(alvo) < 2 or not os.path.isdir(cam):
            return {'ok': False, 'erro': 'procurar precisa de "texto" (2+ letras) e de uma pasta em "caminho"'}
        achados, vistos = [], 0
        for raiz, dirs, arqs in os.walk(cam):
            dirs[:] = [d for d in dirs if d not in ('node_modules', '__pycache__', '.git', 'venv', '.venv') and not d.startswith('$') and raiz.count(os.sep) - cam.count(os.sep) < 4]
            for n in arqs:
                if not n.lower().endswith(EXT_OK + ('.py', '.docx')) or _SEGREDO.search(n):
                    continue
                vistos += 1
                if vistos > 600:
                    break
                p = os.path.join(raiz, n)
                try:
                    if os.path.getsize(p) > 600000:
                        continue
                    with open(p, 'r', encoding='utf-8', errors='replace') as fh:
                        for k, linha in enumerate(fh, 1):
                            if alvo.lower() in linha.lower():
                                achados.append('%s:%d: %s' % (os.path.relpath(p, cam), k, linha.strip()[:140]))
                                break
                except OSError:
                    continue
                if len(achados) >= 30:
                    break
            if len(achados) >= 30 or vistos > 600:
                break
        return {'ok': True, 'achados': achados, 'arquivos_vistos': vistos}
    # ler
    if not os.path.isfile(cam):
        return {'ok': False, 'erro': 'arquivo não existe (use acao=listar para ver a pasta)'}
    try:
        ini = max(1, int(a.get('inicio') or 1))
        n = max(1, min(200, int(a.get('linhas') or 80)))
    except (TypeError, ValueError):
        ini, n = 1, 80
    try:
        if os.path.getsize(cam) > 2000000:
            return {'ok': False, 'erro': 'arquivo grande demais (use procurar)'}
        with open(cam, 'rb') as fh:
            cru = fh.read()
        if cru.count(b'\x00') > 8:
            return {'ok': False, 'erro': 'arquivo binário'}
        linhas = cru.decode('utf-8', errors='replace').splitlines()
    except OSError as e:
        return {'ok': False, 'erro': str(e)[:120]}
    trecho = linhas[ini - 1:ini - 1 + n]
    return {'ok': True, 'linhas_total': len(linhas), 'de': ini, 'texto': _corta('\n'.join('%d| %s' % (ini + k, l) for k, l in enumerate(trecho)), 6000)}


def _destino_escrita(t, caminho):
    bruto = str(caminho or '').strip()
    c = bruto.replace('\\', '/').strip('/')
    if not c or bruto[:1] in ('/', '\\') or c.startswith('~') or re.match(r'^[A-Za-z]:', c) or '..' in c.split('/'):
        return None
    if not c.lower().endswith(EXT_OK):
        return None
    d = os.path.abspath(os.path.join(t.arquivos, c))
    return d if _dentro(d, t.arquivos) else None


def ferramenta_escrever(t, a):
    dest = _destino_escrita(t, a.get('caminho'))
    if not dest:
        return {'ok': False, 'erro': 'caminho inválido: use um caminho RELATIVO (sem .. e sem letra de disco) terminando em ' + ' '.join(EXT_OK)}
    modo = str(a.get('modo') or 'criar').lower()
    existe = os.path.exists(dest)
    if modo == 'trocar_trecho':
        if not existe:
            return {'ok': False, 'erro': 'o arquivo não existe'}
        with open(dest, 'r', encoding='utf-8', errors='replace') as fh:
            antigo = fh.read()
        velho, novo = str(a.get('antigo') or ''), str(a.get('novo') if a.get('novo') is not None else '')
        if not velho or antigo.count(velho) != 1:
            return {'ok': False, 'erro': '"antigo" precisa aparecer EXATAMENTE uma vez no arquivo (apareceu %d vez(es))' % antigo.count(velho)}
        conteudo = antigo.replace(velho, novo, 1)
    elif modo == 'acrescentar':
        base = ''
        if existe:
            with open(dest, 'r', encoding='utf-8', errors='replace') as fh:
                base = fh.read()
        conteudo = base + str(a.get('conteudo') or '')
    else:
        if existe and modo == 'criar':
            return {'ok': False, 'erro': 'o arquivo já existe: use modo "substituir", "acrescentar" ou "trocar_trecho"'}
        conteudo = str(a.get('conteudo') or '')
    if len(conteudo) > MAX_ESCRITA:
        return {'ok': False, 'erro': 'arquivo grande demais (máximo %d caracteres)' % MAX_ESCRITA}
    bk = None
    if existe:
        n = 1
        while os.path.exists('%s.bak%d' % (dest, n)):
            n += 1
        bk = '%s.bak%d' % (dest, n)
        shutil.copy2(dest, bk)
    c = bim_gerente.conferir({'tipo': 'escrever' if existe else 'criar', 'caminho': dest, 'conteudo': conteudo[:2000], 'backup': bk, 'ordem_permanente': True})
    if not c.get('ok'):
        return {'ok': False, 'erro': 'recusado pela regra %s: %s' % (c.get('regra'), c.get('texto_regra'))}
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(conteudo)
    rel = os.path.relpath(dest, t.arquivos).replace('\\', '/')
    if rel not in t.est['escritos']:
        t.est['escritos'].append(rel)
    t.est['ultima_mudanca'] = t.est['passo']
    t.est['ultimo_teste_ok'] = None if rel.lower().endswith(('.py', '.js')) else t.est['ultimo_teste_ok']
    out = {'ok': True, 'arquivo': rel, 'caracteres': len(conteudo), 'copia_antes': os.path.basename(bk) if bk else None}
    alvo = str(a.get('alvo_real') or '').strip()
    if alvo:                                                      # PROPOSTA para um programa real: diff, nunca aplica
        ok, real = _resolver_leitura(t, alvo)
        if ok and os.path.isfile(real) and not _dentro(real, t.pasta):
            with open(real, 'r', encoding='utf-8', errors='replace') as fh:
                orig = fh.read().splitlines(keepends=True)
            diff = ''.join(difflib.unified_diff(orig, conteudo.splitlines(keepends=True), fromfile=real, tofile='proposta/' + rel))
            os.makedirs(t.propostas, exist_ok=True)
            pd = os.path.join(t.propostas, re.sub(r'[^A-Za-z0-9_.-]+', '_', rel) + '.diff')
            with open(pd, 'w', encoding='utf-8') as fh:
                fh.write(diff or '(sem diferença)')
            t.est['propostas'].append({'real': real, 'diff': pd})
            out['proposta'] = os.path.basename(pd)
            out['aviso'] = 'o programa real NÃO foi mexido: só a proposta (diff) foi gravada'
        else:
            out['aviso'] = 'alvo_real ignorado (não achei o arquivo real ou está fora das pastas permitidas)'
    return out


def ferramenta_executar(t, a):
    arq = str(a.get('arquivo') or '').strip()
    dest = _destino_escrita(t, arq)
    if not dest or not os.path.isfile(dest) or not dest.lower().endswith(('.py', '.js')):
        return {'ok': False, 'erro': 'só rodo um arquivo .py ou .js que já está na pasta da tarefa (caminho relativo)'}
    args = [str(x)[:80] for x in (a.get('argumentos') or [])[:5]] if isinstance(a.get('argumentos'), list) else []
    if any(re.search(r'[;&|<>`$]', x) for x in args):
        return {'ok': False, 'erro': 'argumentos com símbolos de shell não são aceitos'}
    if dest.lower().endswith('.py'):
        seguro, motivo = bim_acoes.revisar_script(dest)
        cmd = [sys.executable, '-E', '-s', '-X', 'utf8', dest] + args        # -E -s (não -I): o teste precisa importar o código da própria pasta da tarefa
    else:
        try:
            with open(dest, 'r', encoding='utf-8', errors='replace') as fh:
                src = fh.read()
        except OSError:
            src = ''
        m = _JS_PERIGO.search(src)
        seguro, motivo = (m is None), ('usa ' + m.group(0)) if m else ''
        no = shutil.which('node')
        if not no:
            return {'ok': False, 'erro': 'node não está instalado neste computador'}
        cmd = [no, dest] + args
    if not seguro:
        return {'ok': False, 'erro': 'não rodo esse arquivo: ' + motivo, 'regra': 'revisão por palavras (apagar, rede, sistema)'}
    c = bim_gerente.conferir({'tipo': 'rodar', 'caminho': dest, 'comando': ' '.join(cmd), 'ordem_permanente': True})
    if not c.get('ok'):
        return {'ok': False, 'erro': 'recusado pela regra %s: %s' % (c.get('regra'), c.get('texto_regra'))}
    env = {k: v for k, v in os.environ.items() if k.upper() in ('PATH', 'SYSTEMROOT', 'TEMP', 'TMP', 'COMSPEC', 'PATHEXT', 'WINDIR')}
    env['PYTHONIOENCODING'] = 'utf-8'
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=t.arquivos, env=env, capture_output=True, timeout=TEMPO_EXEC_S, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        t.est['executados'].append({'arquivo': arq, 'codigo': None, 'passo': t.est['passo'], 'estourou': True})
        return {'ok': False, 'erro': 'passou de %d segundos e foi parado' % int(TEMPO_EXEC_S)}
    saida = r.stdout.decode('utf-8', 'replace')
    erro = r.stderr.decode('utf-8', 'replace')
    ok = r.returncode == 0
    t.est['executados'].append({'arquivo': arq, 'codigo': r.returncode, 'passo': t.est['passo']})
    if ok and t.est['passo'] >= t.est['ultima_mudanca']:
        t.est['ultimo_teste_ok'] = t.est['passo']
    return {'ok': ok, 'codigo': r.returncode, 'segundos': round(time.time() - t0, 1), 'saida': _corta(saida, 2500), 'erros': _corta(erro, 1800)}


def ferramenta_memoria(t, a):
    acao = str(a.get('acao') or '').lower()
    texto = re.sub(r'\s+', ' ', str(a.get('texto') or '')).strip()
    if acao == 'plano':
        itens = a.get('itens') if isinstance(a.get('itens'), list) else [x for x in re.split(r'\s*[;\n]\s*', texto) if x]
        t.est['plano'] = [str(x)[:160] for x in itens[:12]]
        t.est['feito'] = []
        return {'ok': True, 'plano': t.est['plano']}
    if acao == 'marcar_feito':
        try:
            k = int(a.get('indice'))
        except (TypeError, ValueError):
            k = None
        if k is None and isinstance(a.get('itens'), list):
            # Modelos locais às vezes devolvem a descrição do passo em vez do
            # número. Aceita esse formato e localiza o item mais parecido.
            candidatos = []
            for item in a['itens']:
                try:
                    candidatos.append(int(item))
                    continue
                except (TypeError, ValueError):
                    pass
                palavras = set(re.findall(r'[a-zà-ÿ0-9]{4,}', str(item).lower()))
                notas = [(len(palavras & set(re.findall(r'[a-zà-ÿ0-9]{4,}', passo.lower()))), i + 1)
                         for i, passo in enumerate(t.est['plano'])]
                if notas and max(notas)[0] > 0:
                    candidatos.append(max(notas)[1])
            candidatos = [i for i in candidatos if 1 <= i <= len(t.est['plano'])]
            if candidatos:
                for i in candidatos:
                    if i not in t.est['feito']:
                        t.est['feito'].append(i)
                return {'ok': True, 'feito': sorted(t.est['feito'])}
        if k is None:
            return {'ok': False, 'erro': 'indice do passo do plano (1, 2, 3...) ou itens descritivos'}
        if 1 <= k <= len(t.est['plano']) and k not in t.est['feito']:
            t.est['feito'].append(k)
            return {'ok': True, 'feito': sorted(t.est['feito'])}
        return {'ok': False, 'erro': 'índice fora do plano'}
    if acao == 'anotar':
        if not texto:
            return {'ok': False, 'erro': 'falta o texto'}
        t.est['fatos'] = (t.est['fatos'] + [texto[:300]])[-30:]
        if a.get('licao') is True:                              # lição que vale para as próximas tarefas
            _licao(texto[:300])
        return {'ok': True, 'fatos': len(t.est['fatos'])}
    if acao == 'lembrar':
        pal = [w for w in re.findall(r'[a-zà-ÿ0-9]{4,}', texto.lower())]
        base = t.est['fatos'] + _licoes()
        pont = sorted(((sum(1 for w in pal if w in f.lower()), f) for f in base), reverse=True)
        return {'ok': True, 'resultados': [f for p, f in pont if p > 0][:6] or base[-3:]}
    return {'ok': False, 'erro': 'acao da memória: plano, marcar_feito, anotar ou lembrar'}


def _arq_licoes():
    return os.path.join(RAIZ, '_licoes.json')


def _licoes():
    try:
        with open(_arq_licoes(), 'r', encoding='utf-8') as fh:
            d = json.load(fh)
        return [str(x) for x in d][-40:] if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _licao(txt):
    os.makedirs(RAIZ, exist_ok=True)
    l = _licoes()
    if txt not in l:
        l.append(txt)
    with open(_arq_licoes(), 'w', encoding='utf-8') as fh:
        json.dump(l[-40:], fh, ensure_ascii=False, indent=1)


FERRAMENTAS_FN = {'explorar': ferramenta_explorar, 'escrever': ferramenta_escrever, 'executar': ferramenta_executar, 'memoria': ferramenta_memoria}


# ------------------------------------------------------------------------------------------------------------- 07/12: editar e continuar programas reais
# Pedido do doug (07/12): "ele pode editar um desses programas da nossa lista? pode continuar desenvolvendo o que eu estava fazendo?"
# Como: a tarefa recebe uma CÓPIA dos arquivos de texto do programa (mesmos caminhos relativos). O agente muda a cópia e roda os testes.
# Ao concluir, cada arquivo mudado vira uma PROPOSTA (diff) sozinho. O programa real só muda com o "sim" do doug (aplicar), com cópia
# de segurança no E:\BACKUPS_CLAUDE e "desfaz" que devolve como era.
_PULAR_PASTAS = ('node_modules', '__pycache__', '.git', 'venv', '.venv', '_backups', '_backup', 'backups', 'backup', 'material_base', 'telas_v2', 'saida', 'saidas',
                 'dados', 'data', 'modelos', 'models', 'dist', 'build', 'github_astral_celular', 'prints', 'videos', 'img', 'imagens', 'assets', 'audio', 'fontes')
_PULAR_ARQ = re.compile(r'(\.antes_|\.bak\d*$|\.min\.(js|css)$|_backup|\.orig$)', re.I)
BASE_MAX_ARQ, BASE_MAX_BYTES, BASE_MAX_UM = 45, 420000, 60000


def pasta_de_codigo(pasta_projeto):
    """E:\\PROJETOS\\<programa> tem o desenho e as pastas de versões; o código fica em PROGRAMA_V*, PROGRAMA ou na própria pasta."""
    try:
        nomes = os.listdir(pasta_projeto)
    except OSError:
        return None
    vers = sorted([n for n in nomes if re.match(r'^PROGRAMA_V\d+$', n, re.I) and os.path.isdir(os.path.join(pasta_projeto, n))],
                  key=lambda n: int(re.sub(r'\D', '', n) or 0), reverse=True)
    for n in vers + [n for n in nomes if n.upper() == 'PROGRAMA']:
        p = os.path.join(pasta_projeto, n)
        if os.path.isdir(p):
            return os.path.realpath(p)
    return pasta_projeto


def escolher_base(pasta_codigo, pedido='', programa=''):
    """os arquivos de texto do código (sem backups, dados, modelos), os que têm a ver com o pedido primeiro. -> base para Tarefa.nova"""
    pal = [w for w in re.findall(r'[a-zà-ÿ0-9]{4,}', str(pedido).lower()) if w not in ('programa', 'para', 'onde', 'embaixo', 'caixa', 'acrescenta', 'nossa', 'lista')]
    achados = []
    for raiz, dirs, arqs in os.walk(pasta_codigo):
        dirs[:] = [d for d in dirs if d.lower() not in _PULAR_PASTAS and not d.startswith(('.', '_', '$')) and raiz.count(os.sep) - pasta_codigo.count(os.sep) < 4]
        for n in arqs:
            if not n.lower().endswith(EXT_OK) or _PULAR_ARQ.search(n) or _SEGREDO.search(n) or n.lower().endswith(('.csv', '.txt')):
                continue
            p = os.path.join(raiz, n)
            try:
                tam = os.path.getsize(p)
            except OSError:
                continue
            if tam > BASE_MAX_UM or tam == 0:
                continue
            rel = os.path.relpath(p, pasta_codigo).replace('\\', '/')
            nota = sum(3 for w in pal if w in rel.lower())
            if nota == 0 and pal and tam < 40000:
                try:
                    with open(p, 'r', encoding='utf-8', errors='replace') as fh:
                        txt = fh.read().lower()
                    nota = sum(1 for w in pal if w in txt)
                except OSError:
                    pass
            if rel.lower().endswith(('index.html', 'main.py', 'app.js')):
                nota += 2
            achados.append((nota, tam, rel))
    achados.sort(key=lambda x: (-x[0], x[1]))
    escolhidos, total = [], 0
    for nota, tam, rel in achados:
        if len(escolhidos) >= BASE_MAX_ARQ or total + tam > BASE_MAX_BYTES:
            continue
        escolhidos.append(rel)
        total += tam
    testes = [r for r in escolhidos if re.search(r'(^|/)(testes?|tests?)/|(^|/)(t_|test_|teste_)', r, re.I) and r.lower().endswith(('.py', '.js'))]
    return {'programa': programa or os.path.basename(pasta_codigo), 'pasta': pasta_codigo, 'arquivos': sorted(escolhidos), 'testes': testes,
            'fora': max(0, len(achados) - len(escolhidos))}


def _copiar_base(t, base):
    feitos = []
    for rel in base['arquivos']:
        real = os.path.join(base['pasta'], rel)
        dest = os.path.abspath(os.path.join(t.arquivos, rel))
        if not _dentro(dest, t.arquivos) or not os.path.isfile(real):
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(real, dest)
        feitos.append(rel)
    return {'programa': base.get('programa'), 'pasta': base['pasta'], 'arquivos': feitos, 'testes': [x for x in base.get('testes', []) if x in feitos], 'fora': base.get('fora', 0)}


def _ler_bytes(p):
    try:
        with open(p, 'rb') as fh:
            return fh.read()
    except OSError:
        return None


def _propostas_da_base(t):
    """compara a cópia com o programa real: cada arquivo mudado ou novo vira um diff em propostas\\ (refeito a cada chamada)."""
    e, b = t.est, t.est.get('base')
    if not b:
        return []
    saida = []
    for raiz, dirs, arqs in os.walk(t.arquivos):
        for n in arqs:
            if _PULAR_ARQ.search(n):
                continue
            p = os.path.join(raiz, n)
            rel = os.path.relpath(p, t.arquivos).replace('\\', '/')
            real = os.path.join(b['pasta'], rel)
            novo, velho = _ler_bytes(p), _ler_bytes(real)
            if novo is None or novo == velho:
                continue
            if velho is None and rel not in e['escritos']:
                continue
            txt_novo = novo.decode('utf-8', 'replace').splitlines(keepends=True)
            txt_velho = (velho or b'').decode('utf-8', 'replace').splitlines(keepends=True)
            diff = ''.join(difflib.unified_diff(txt_velho, txt_novo, fromfile=('programa real/' if velho is not None else '(arquivo novo)/') + rel, tofile='proposta/' + rel))
            pd = os.path.join(t.propostas, re.sub(r'[^A-Za-z0-9_.-]+', '_', rel) + '.diff')
            os.makedirs(t.propostas, exist_ok=True)
            with open(pd, 'w', encoding='utf-8') as fh:
                fh.write(diff or '(sem diferença de texto)')
            mais = sum(1 for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++'))
            menos = sum(1 for l in diff.splitlines() if l.startswith('-') and not l.startswith('---'))
            saida.append({'rel': rel, 'real': real, 'diff': pd, 'novo': velho is None, 'linhas_mais': mais, 'linhas_menos': menos})
    e['propostas_base'] = saida
    reais = {x['real'] for x in e['propostas']}
    e['propostas'] += [{'real': x['real'], 'diff': x['diff']} for x in saida if x['real'] not in reais]
    return saida


def _pasta_backups():
    return os.environ.get('BIM_AGENTE_BACKUPS') or r'E:\BACKUPS_CLAUDE\BIM_agente_aplicado'


def aplicar(tid):
    """o "sim" do doug: a proposta entra no programa real. Antes, a cópia de cada arquivo real vai para o E:. -> {'ok', 'arquivos', 'backup'}"""
    t = Tarefa.abrir(tid)
    if not t.est.get('base'):
        return {'ok': False, 'erro': 'essa tarefa não mexe num programa real'}
    props = _propostas_da_base(t)
    if not props:
        return {'ok': False, 'erro': 'não há mudança para aplicar'}
    bk = os.path.join(_pasta_backups(), tid)
    feitos = []
    for x in props:
        c = bim_gerente.conferir({'tipo': 'escrever', 'caminho': x['real'], 'backup': bk, 'ordem_permanente': True})
        if not c.get('ok'):
            return {'ok': False, 'erro': 'recusado pela regra %s: %s' % (c.get('regra'), c.get('texto_regra')), 'arquivos': feitos}
    for x in props:
        dest_bk = os.path.join(bk, x['rel'])
        os.makedirs(os.path.dirname(dest_bk), exist_ok=True)
        if not x['novo']:
            shutil.copy2(x['real'], dest_bk)
        os.makedirs(os.path.dirname(x['real']), exist_ok=True)
        shutil.copy2(os.path.join(t.arquivos, x['rel']), x['real'])
        feitos.append({'rel': x['rel'], 'real': x['real'], 'novo': x['novo']})
    with open(os.path.join(bk, '_aplicado.json'), 'w', encoding='utf-8') as fh:
        json.dump({'tarefa': tid, 'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'arquivos': feitos}, fh, ensure_ascii=False, indent=1)
    t.est['aplicado'] = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'backup': bk, 'arquivos': feitos}
    t.salvar()
    t.log(evento='aplicado', arquivos=[f['rel'] for f in feitos], backup=bk)
    return {'ok': True, 'arquivos': feitos, 'backup': bk, 'programa': t.est['base']['programa']}


def desfazer(tid):
    """devolve o programa real como era antes do aplicar (arquivo novo é tirado e guardado no backup)."""
    t = Tarefa.abrir(tid)
    ap = t.est.get('aplicado')
    if not ap:
        return {'ok': False, 'erro': 'essa tarefa não foi aplicada'}
    for f in ap['arquivos']:
        guardado = os.path.join(ap['backup'], f['rel'])
        if f['novo']:
            if os.path.exists(f['real']):
                os.makedirs(os.path.join(ap['backup'], '_tirados'), exist_ok=True)
                shutil.move(f['real'], os.path.join(ap['backup'], '_tirados', os.path.basename(f['real'])))
        elif os.path.exists(guardado):
            shutil.copy2(guardado, f['real'])
    t.est['desfeito'] = time.strftime('%Y-%m-%d %H:%M:%S')
    t.est.pop('aplicado', None)
    t.salvar()
    t.log(evento='desfeito')
    return {'ok': True, 'arquivos': ap['arquivos'], 'programa': t.est['base']['programa']}


def ultima_com_proposta(aplicada=False):
    for x in listar():
        try:
            t = Tarefa.abrir(x['id'])
        except (OSError, ValueError):
            continue
        if t.est.get('base') and t.est['status'] == 'concluida' and bool(t.est.get('aplicado')) == aplicada and (aplicada or t.est.get('propostas_base')):
            return t
    return None


# ------------------------------------------------------------------------------------------------------------- 07/12: rodar já, acompanhar e avisar
def _arq_trava():
    return os.path.join(RAIZ, '_rodando.json')


def _vivo(pid):
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except ImportError:
        r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % int(pid), '/NH'], capture_output=True, text=True)
        return str(pid) in r.stdout
    except (TypeError, ValueError):
        return False


def rodando():
    try:
        with open(_arq_trava(), 'r', encoding='utf-8') as fh:
            d = json.load(fh)
        return d if _vivo(d.get('pid')) else None
    except (OSError, ValueError):
        return None


def placa_livre(modelo=None):
    """a placa aguenta o agente agora? sim se o modelo do agente já está carregado, ou se há memória livre para ele."""
    modelo = modelo or os.environ.get('BIM_AGENTE_MODELO') or bim_maestro.modelo_disponivel()
    try:
        with urllib.request.urlopen(bim_maestro.OLLAMA + '/api/ps', timeout=4) as r:
            carregados = [m.get('name') for m in json.loads(r.read().decode()).get('models', [])]
        if modelo in carregados:
            return True, 'o modelo já está na placa'
    except Exception:
        return False, 'o Ollama não respondeu'
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=8)
        livre = int(r.stdout.strip().splitlines()[0])
    except Exception:
        return True, 'sem leitura da placa (segue)'
    precisa = int(os.environ.get('BIM_AGENTE_VRAM_MB') or 6000)
    return (livre >= precisa), '%d MB livres na placa' % livre


def rodar_agora():
    """põe a fila para andar AGORA num processo à parte (o BIM continua conversando). Se a placa está ocupada, a fila espera o executor."""
    if not fila_pendentes():
        return {'ok': False, 'motivo': 'fila vazia'}
    if rodando():
        return {'ok': True, 'ja_rodando': True}
    livre, porque = placa_livre()
    if not livre:
        return {'ok': False, 'motivo': 'placa ocupada (%s): a tarefa espera o executor' % porque}
    flags = 0x00000008 | 0x08000000 if os.name == 'nt' else 0          # DETACHED_PROCESS | CREATE_NO_WINDOW
    log = open(os.path.join(RAIZ, '_rodando.log'), 'a', encoding='utf-8')
    p = subprocess.Popen([sys.executable, '-X', 'utf8', os.path.abspath(__file__), '--fila'], cwd=AQUI, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                         creationflags=flags, close_fds=True)
    return {'ok': True, 'pid': p.pid}


_FERR_FALA = {'explorar': 'lendo', 'escrever': 'escrevendo', 'executar': 'testando', 'memoria': 'planejando', 'erro': 'corrigindo o formato'}


def estado_ao_vivo():
    """para a tela: tarefas andando (passo, o que está fazendo, arquivo), a fila e as últimas terminadas."""
    vivas, feitas = [], []
    for x in listar()[:12]:
        try:
            t = Tarefa.abrir(x['id'])
        except (OSError, ValueError):
            continue
        e = t.est
        ult = e['janela'][-1] if e['janela'] else {}
        arq = (ult.get('argumentos') or {}).get('caminho') or (ult.get('argumentos') or {}).get('arquivo') or ''
        item = {'id': e['id'], 'objetivo': e['objetivo'][:140], 'status': e['status'], 'passo': e['passo'], 'max': MAX_PASSOS, 'segundos': round(e.get('segundos', 0)),
                'fazendo': _FERR_FALA.get(ult.get('ferramenta'), ult.get('ferramenta') or 'começando'), 'arquivo': str(arq)[-60:],
                'programa': (e.get('base') or {}).get('programa'), 'testes_ok': sum(1 for k in e['executados'] if k.get('codigo') == 0),
                'testes': len(e['executados']), 'previa': previa(t), 'aplicado': bool(e.get('aplicado'))}
        (vivas if e['status'] == 'andando' else feitas).append(item)
    return {'ok': True, 'andando': vivas[:3], 'terminadas': feitas[:5], 'fila': len(fila_pendentes()), 'rodando': bool(rodando())}


def previa(t):
    """o .html principal que a tarefa criou ou mudou (para a tela mostrar o programa funcionando)."""
    cands = [x for x in t.est['escritos'] if x.lower().endswith('.html')]
    for x in (t.est.get('propostas_base') or []):
        if x['rel'].lower().endswith('.html') and x['rel'] not in cands:
            cands.append(x['rel'])
    if not cands and t.est.get('base'):
        cands = [x for x in t.est['base']['arquivos'] if x.lower().endswith('index.html')]
    cands.sort(key=lambda r: (not r.lower().endswith('index.html'), r.count('/'), len(r)))
    return cands[0] if cands else None


def _quando_criada(e):
    try:
        return time.mktime(time.strptime(e.get('criado', ''), '%Y-%m-%d %H:%M:%S'))
    except (ValueError, TypeError):
        return 0


def _arq_anunciados():
    return os.path.join(RAIZ, '_anunciados.json')


def avisos_novos(marcar=True):
    """tarefas que terminaram (ou travaram) e o doug ainda não ouviu. -> lista de {'fala', 'tom', 'tarefa', 'previa'}"""
    try:
        with open(_arq_anunciados(), 'r', encoding='utf-8') as fh:
            vistos = set(json.load(fh))
    except (OSError, ValueError):
        vistos = set()
    out = []
    for x in listar()[:10]:
        if x['id'] in vistos or x['status'] == 'andando':
            continue
        try:
            t = Tarefa.abrir(x['id'])
        except (OSError, ValueError):
            continue
        e = t.est
        if time.time() - _quando_criada(e) > 86400:              # tarefas antigas (de antes deste aviso existir) não viram aviso
            vistos.add(x['id'])
            continue
        nome = re.sub(r'^\d{8}_\d{6}_', '', e['id']).replace('_', ' ')[:50]
        if e['status'] == 'concluida':
            res = {}
            try:
                with open(os.path.join(t.pasta, 'RESULTADO.json'), 'r', encoding='utf-8') as fh:
                    res = json.load(fh)
            except (OSError, ValueError):
                pass
            ok_t = (res.get('testes') or {}).get('passaram', 0)
            fala = 'Terminei a tarefa %s em %d passos. %s' % (nome, e['passo'], (res.get('resumo') or '').strip()[:260])
            fala += ' Testes que passaram: %d.' % ok_t
            if e.get('propostas_base'):
                fala += ' No programa %s mudei %d arquivo%s, por enquanto só na cópia. Diga "aplica a mudança" para eu pôr no programa de verdade, com cópia de segurança.' % (
                    e['base']['programa'], len(e['propostas_base']), '' if len(e['propostas_base']) == 1 else 's')
            elif previa(t):
                fala += ' O programa está pronto na tela.'
            out.append({'fala': re.sub(r'\s+', ' ', fala).strip(), 'tom': 'feliz', 'tarefa': e['id'], 'previa': previa(t)})
        else:
            ult = next((j for j in reversed(e['janela']) if not j.get('ok', True)), {})
            out.append({'fala': 'A tarefa %s parou no passo %d sem terminar (%s). Último erro: %s' % (
                nome, e['passo'], {'travada': 'travou e foi para o Claude', 'limite': 'chegou no limite'}.get(e['status'], e['status']),
                str((ult.get('resultado') or {}).get('erro') or '?')[:160]), 'tom': 'grave', 'tarefa': e['id'], 'previa': previa(t)})
        vistos.add(x['id'])
    if marcar and out:
        os.makedirs(RAIZ, exist_ok=True)
        with open(_arq_anunciados(), 'w', encoding='utf-8') as fh:
            json.dump(sorted(vistos)[-200:], fh)
    return out


# ------------------------------------------------------------------------------------------------------------- o laço
SISTEMA = ('Você é o BIM trabalhando sozinho numa TAREFA para o Douglas, em português. A cada passo escolha UMA ferramenta e responda SÓ com JSON '
           '{"pensamento": "1 frase", "ferramenta": "...", "argumentos": {...}}.\n'
           'Ferramentas:\n'
           '- explorar {acao: listar|procurar|ler, caminho, texto (só em procurar), inicio, linhas}: ler pastas e arquivos dos programas (só leitura).\n'
           '- escrever {caminho (RELATIVO, ex.: hem.py), modo: criar|substituir|acrescentar|trocar_trecho, conteudo | antigo+novo, alvo_real (opcional: arquivo real que a proposta mudaria)}: '
           'escreve SÓ na pasta da tarefa. Programa real do Douglas nunca é alterado: vira PROPOSTA (diff).\n'
           '- executar {arquivo (.py ou .js da tarefa), argumentos: []}: roda e mostra a saída (use para TESTAR).\n'
           '- memoria {acao: plano|marcar_feito|anotar|lembrar, itens|indice|texto, licao: true}: plano em passos, fatos, lições para as próximas tarefas.\n'
           '- concluir {resumo, entregas: [arquivos]}: só depois de rodar um teste que passou (código 0) DEPOIS da última mudança.\n'
           '- pedir_ajuda {motivo, ponto_exato}: se travar de verdade (o Claude vai olhar).\n'
           'Método: 1) faça um plano curto (memoria/plano); 2) escreva o teste primeiro ou junto; 3) rode; 4) leia o erro e corrija UMA coisa por vez; 5) conclua. '
           'Nunca invente resultado: só vale o que a ferramenta devolveu. Um arquivo de teste deve sair com código diferente de 0 quando falhar (use assert ou sys.exit(1)).')
_ESQUEMA = {'type': 'object', 'properties': {'pensamento': {'type': 'string'}, 'ferramenta': {'type': 'string', 'enum': FERRAMENTAS}, 'argumentos': {'type': 'object'}},
            'required': ['ferramenta', 'argumentos']}


def _chamar_modelo(modelo, mensagens, num_predict=700, formato=True, timeout=300):
    st = bim_provedores.status()
    ativo = st.get('ativo', 'ollama')
    return bim_provedores.conversar(
        mensagens, provedor=ativo, modelo=modelo if ativo == 'ollama' else None,
        num_predict=num_predict, formato=_ESQUEMA if formato else None, timeout=timeout)


def _resumo_por_codigo(passos):
    return ' | '.join('%s%s' % (p.get('ferramenta'), '' if p.get('ok', True) else ' (falhou)') for p in passos[-20:])


class Agente:
    def __init__(self, tarefa, modelo=None, chamar=None, max_passos=None, tempo_max_s=None):
        self.t = tarefa
        prov = bim_provedores.status()
        externo = next((p for p in prov.get('provedores', []) if p.get('ativo') and not p.get('local')), None)
        self.modelo = modelo or os.environ.get('BIM_AGENTE_MODELO') or (externo or {}).get('modelo') or bim_maestro.modelo_disponivel()
        self.chamar = chamar or (lambda msgs, **kw: _chamar_modelo(self.modelo, msgs, **kw))      # testes trocam por um roteiro
        self.max_passos = max_passos or MAX_PASSOS
        self.tempo_max_s = tempo_max_s or TEMPO_MAX_S

    # --- contexto
    def _mensagens(self):
        e = self.t.est
        ctx = ['TAREFA: ' + e['objetivo']]
        if e.get('base'):
            b = e['base']
            ctx.append('CÓPIA DO PROGRAMA "%s" já está na pasta da tarefa (caminhos RELATIVOS, iguais aos do programa real): %s. '
                       'Para mudar: leia o trecho com explorar(acao=ler, caminho relativo) e troque com escrever(modo=trocar_trecho). '
                       'O programa real só muda quando o Douglas aprovar: eu monto a proposta sozinho ao concluir.%s'
                       % (b['programa'], ', '.join(b['arquivos'][:30]), (' Testes do próprio programa: ' + ', '.join(b['testes'][:6]) + '.') if b.get('testes') else ''))
        if e['plano']:
            ctx.append('PLANO: ' + ' | '.join('%d%s %s' % (i + 1, '✓' if (i + 1) in e['feito'] else '', p) for i, p in enumerate(e['plano'])))
        if e['fatos']:
            ctx.append('FATOS: ' + ' | '.join(e['fatos'][-10:]))
        lic = _licoes()
        if lic:
            ctx.append('LIÇÕES DE TAREFAS ANTERIORES: ' + ' | '.join(lic[-5:]))
        if e['escritos']:
            ctx.append('ARQUIVOS DA TAREFA: ' + ', '.join(e['escritos'][-12:]))
        if e['resumo_antigo']:
            ctx.append('RESUMO DOS PASSOS ANTIGOS: ' + e['resumo_antigo'])
        ctx.append('PASSO %d de no máximo %d. Último teste que passou: %s.' % (e['passo'] + 1, self.max_passos, e['ultimo_teste_ok'] if e['ultimo_teste_ok'] is not None else 'nenhum desde a última mudança'))
        msgs = [{'role': 'system', 'content': SISTEMA}, {'role': 'user', 'content': '\n'.join(ctx)}]
        for p in e['janela'][-6:]:
            msgs.append({'role': 'assistant', 'content': json.dumps({'pensamento': p.get('pensamento', ''), 'ferramenta': p['ferramenta'], 'argumentos': p['argumentos']}, ensure_ascii=False)[:1500]})
            msgs.append({'role': 'user', 'content': 'RESULTADO: ' + _corta(json.dumps(p['resultado'], ensure_ascii=False), 2200)})
        return msgs

    def _comprimir(self):
        e = self.t.est
        if len(e['janela']) <= 10:
            return
        velhos, e['janela'] = e['janela'][:-6], e['janela'][-6:]
        texto = '\n'.join('%s %s -> %s' % (p['ferramenta'], json.dumps(p['argumentos'], ensure_ascii=False)[:160], _corta(json.dumps(p['resultado'], ensure_ascii=False), 220)) for p in velhos)
        try:
            r = self.chamar([{'role': 'system', 'content': 'Resuma em até 8 linhas, em português, o que já foi feito, o que foi descoberto e o que ainda falta. Só fatos.'},
                             {'role': 'user', 'content': (e['resumo_antigo'] + '\n' + texto)[-5000:]}], num_predict=300, formato=False)
            resumo = re.sub(r'\s+', ' ', str(r)).strip()[:1200]
        except Exception:
            resumo = ''
        e['resumo_antigo'] = (resumo or (e['resumo_antigo'] + ' || ' + _resumo_por_codigo(velhos)))[-1500:]
        self.t.log(evento='contexto_comprimido', passos_velhos=len(velhos))

    # --- um passo
    def _decidir(self):
        try:
            bruto = self.chamar(self._mensagens())
        except Exception as ex:
            return None, 'o modelo não respondeu: %s' % str(ex)[:120]
        try:
            d = json.loads(bruto) if isinstance(bruto, str) else bruto
        except ValueError:
            m = re.search(r'\{.*\}', str(bruto), re.S)
            try:
                d = json.loads(m.group(0)) if m else None
            except ValueError:
                d = None
        if not isinstance(d, dict) or d.get('ferramenta') not in FERRAMENTAS or not isinstance(d.get('argumentos', {}), dict):
            return None, 'resposta fora do formato (precisa de ferramenta e argumentos)'
        d.setdefault('argumentos', {})
        return d, None

    def _ajuda(self, motivo, ponto):
        e = self.t.est
        e['status'] = 'travada'
        caso = {'id': 'agente_' + e['id'][-40:], 'pedido': e['objetivo'][:200], 'pasta': self.t.pasta, 'etapa': 'passo %d' % e['passo'], 'onde_travou': str(ponto or motivo)[:400],
                'ultimo_erro': str(motivo)[:300], 'programa': e['objetivo'][:80]}
        try:
            r = bim_gerente.mandar_para_o_claude(caso, sim=True)
        except Exception as ex:
            r = {'ok': False, 'erro': str(ex)[:100]}
        self.t.log(evento='pediu_ajuda', motivo=motivo, ponto=ponto, para_o_claude=r.get('ok'))
        return {'status': 'travada', 'motivo': motivo, 'para_o_claude': bool(r.get('ok'))}

    def passo(self):
        e = self.t.est
        d, erro = self._decidir()
        e['passo'] += 1
        if d is None:
            e['erros_seguidos'] += 1
            e['janela'].append({'ferramenta': 'erro', 'argumentos': {}, 'resultado': {'ok': False, 'erro': erro}, 'ok': False})
            self.t.log(passo=e['passo'], erro=erro)
            if e['erros_seguidos'] >= 4:
                return self._ajuda('4 respostas seguidas do modelo fora do formato ou sem resposta', erro)
            return None
        f, args = d['ferramenta'], d['argumentos']
        # repetição: a mesma chamada 3 vezes seguidas
        assinatura = f + json.dumps(args, sort_keys=True, ensure_ascii=False)
        rep = sum(1 for p in e['janela'][-4:] if p['ferramenta'] + json.dumps(p['argumentos'], sort_keys=True, ensure_ascii=False) == assinatura)
        if rep >= 3:
            return self._ajuda('o modelo repetiu a mesma chamada várias vezes (%s)' % f, 'repetição em %s' % f)
        if f == 'concluir':
            if self.t.est['escritos'] and any(x.lower().endswith(('.py', '.js')) for x in self.t.est['escritos']) and e['ultimo_teste_ok'] is None:
                res = {'ok': False, 'erro': 'ainda não posso concluir: nenhum teste passou (código 0) depois da última mudança nos arquivos. Rode o teste.'}
            else:
                c = self._concluir(args)
                if c.get('status'):
                    return c
                res = {'ok': False, 'erro': 'ainda não posso concluir: ' + str(c.get('erro'))}
        elif f == 'pedir_ajuda':
            return self._ajuda(args.get('motivo') or 'pedido do modelo', args.get('ponto_exato'))
        else:
            try:
                res = FERRAMENTAS_FN[f](self.t, args)
            except Exception as ex:
                res = {'ok': False, 'erro': 'erro interno da ferramenta: %s' % str(ex)[:150]}
        e['erros_seguidos'] = 0 if res.get('ok') else e['erros_seguidos']
        e['janela'].append({'ferramenta': f, 'argumentos': args, 'resultado': res, 'ok': bool(res.get('ok')), 'pensamento': str(d.get('pensamento') or '')[:200]})
        self.t.log(passo=e['passo'], ferramenta=f, argumentos=args, resultado=res)
        self._comprimir()
        return None

    def _concluir(self, args):
        e = self.t.est
        if e.get('base'):
            ainda_igual = not _propostas_da_base(self.t)
            if ainda_igual:                                    # editar um programa e não mudar nada não é concluir
                return {'status': None, 'erro': 'nada mudou na cópia do programa ainda'}
        e['status'] = 'concluida'
        res = {'situacao': 'proposta_pronta' if e['propostas'] else 'concluida', 'nome': e['id'], 'objetivo': e['objetivo'], 'resumo': str(args.get('resumo') or '')[:800],
               'passos': e['passo'], 'segundos': round(e['segundos'], 1), 'arquivos': e['escritos'], 'propostas': e['propostas'],
               'testes': {'rodados': len(e['executados']), 'passaram': sum(1 for x in e['executados'] if x.get('codigo') == 0), 'ultimo_passou_no_passo': e['ultimo_teste_ok']},
               'modelo': self.modelo, 'aviso': 'validação = os testes que a própria tarefa escreveu e rodou; programa real só recebeu proposta (diff)'}
        with open(os.path.join(self.t.pasta, 'RESULTADO.json'), 'w', encoding='utf-8') as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        self.t.log(evento='concluida', resumo=res['resumo'])
        return {'status': 'concluida', 'resultado': res}

    def rodar(self):
        e = self.t.est
        inicio = time.time() - e.get('segundos', 0)
        saida = None
        while e['status'] == 'andando':
            if e['passo'] >= self.max_passos:
                saida = self._ajuda('limite de %d passos sem terminar' % self.max_passos, 'passo %d' % e['passo'])
                e['status'] = 'limite'
                break
            e['segundos'] = time.time() - inicio
            if e['segundos'] > self.tempo_max_s:
                saida = self._ajuda('limite de tempo (%d s)' % int(self.tempo_max_s), 'passo %d' % e['passo'])
                e['status'] = 'limite'
                break
            saida = self.passo()
            e['segundos'] = time.time() - inicio
            self.t.salvar()
            if saida:
                break
        e['segundos'] = time.time() - inicio
        self.t.salvar()
        return saida or {'status': e['status']}


def listar():
    out = []
    try:
        for n in sorted(os.listdir(RAIZ), reverse=True):
            try:
                with open(os.path.join(RAIZ, n, 'tarefa.json'), 'r', encoding='utf-8') as fh:
                    d = json.load(fh)
                out.append({'id': d['id'], 'status': d['status'], 'passo': d['passo'], 'objetivo': d['objetivo'][:80]})
            except (OSError, ValueError, KeyError):
                continue
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------------------- fila de tarefas (executor)
# O BIM não roda o agente por conta própria na placa: a tarefa entra na FILA e a ficha bim_agente_fila do executor (vaga pesada, um trabalho por vez)
# chama `bim_agente.py --fila` quando a placa está livre. Assim o agente respeita a trava pesada e continua sem o Claude.
def _pasta_fila():
    return os.path.join(RAIZ, '_FILA')


def enfileirar(objetivo, nome=None, origem='', base=None):
    """Põe uma tarefa na fila. Recusa pedido que bate de frente com uma regra do doug. -> {'ok', 'arquivo'} ou {'ok': False, 'regra'...}"""
    objetivo = re.sub(r'\s+', ' ', str(objetivo or '')).strip()
    if len(objetivo) < 15:
        return {'ok': False, 'erro': 'descreva a tarefa com mais detalhe (pelo menos uma frase)'}
    c = bim_gerente.pedido_proibido(objetivo)
    if c:
        return {'ok': False, 'regra': c.get('regra'), 'texto_regra': c.get('texto_regra'), 'erro': 'pedido contra uma regra do doug'}
    os.makedirs(_pasta_fila(), exist_ok=True)
    nome_arq = re.sub(r'[^a-z0-9]+', '_', (nome or objetivo).lower())[:40].strip('_') or 'tarefa'
    arq, k = os.path.join(_pasta_fila(), time.strftime('%Y%m%d_%H%M%S_') + nome_arq + '.json'), 1
    while os.path.exists(arq):
        k += 1
        arq = os.path.join(_pasta_fila(), '%s%s_%d.json' % (time.strftime('%Y%m%d_%H%M%S_'), nome_arq, k))
    with open(arq, 'w', encoding='utf-8') as fh:
        json.dump({'objetivo': objetivo[:2000], 'nome': nome_arq, 'origem': str(origem)[:80], 'criado': time.strftime('%Y-%m-%d %H:%M:%S'), 'base': base}, fh, ensure_ascii=False, indent=1)
    return {'ok': True, 'arquivo': arq}


def fila_pendentes():
    try:
        return sorted(os.path.join(_pasta_fila(), n) for n in os.listdir(_pasta_fila()) if n.endswith('.json') and not n.startswith('_'))
    except OSError:
        return []


def processar_fila(max_tarefas=3, tempo_total_s=3600, chamar_fabrica=None):
    """Faz as tarefas da fila, uma por vez (no máximo `max_tarefas` e `tempo_total_s`, para soltar a vaga pesada). Move cada pedido para _FILA\\feitos com o resultado."""
    feitos = os.path.join(_pasta_fila(), 'feitos')
    os.makedirs(feitos, exist_ok=True)
    t0, saidas = time.time(), []
    for arq0 in fila_pendentes()[:max_tarefas]:
        if time.time() - t0 > tempo_total_s:
            break
        arq = arq0 + '.pegando'
        try:
            os.replace(arq0, arq)                      # 07/12: reserva (o executor e o "rodar agora" do BIM nunca fazem a mesma tarefa)
        except OSError:
            continue
        try:
            with open(arq, 'r', encoding='utf-8') as fh:
                pedido = json.load(fh)
        except (OSError, ValueError):
            shutil.move(arq, os.path.join(feitos, os.path.basename(arq) + '.ilegivel'))
            continue
        t = Tarefa.nova(pedido.get('objetivo', ''), pedido.get('nome'), base=pedido.get('base'))
        ag = Agente(t, chamar=chamar_fabrica(t) if chamar_fabrica else None)
        try:
            r = ag.rodar()
        except Exception as e:
            r = {'status': 'erro', 'motivo': repr(e)[:200]}
        pedido.update(status=r.get('status'), tarefa=t.est['id'], pasta=t.pasta, passos=t.est['passo'], terminou=time.strftime('%Y-%m-%d %H:%M:%S'))
        with open(os.path.join(feitos, os.path.basename(arq0)), 'w', encoding='utf-8') as fh:
            json.dump(pedido, fh, ensure_ascii=False, indent=1)
        try:
            os.remove(arq)
        except OSError:
            pass
        saidas.append({'tarefa': t.est['id'], 'status': r.get('status')})
    return saidas


def resumo_falado():
    """Para o BIM falar: quantas na fila, o que terminou e o que travou (últimas 6 tarefas)."""
    fila = len(fila_pendentes())
    ts = listar()[:6]
    partes = []
    if fila:
        partes.append('%d tarefa%s na fila esperando a placa' % (fila, '' if fila == 1 else 's'))
    for x in ts[:3]:
        partes.append('ID %s: %s em %d passos' % (x['id'], {'concluida': 'concluída', 'travada': 'travou e foi para o Claude', 'limite': 'parou no limite', 'andando': 'em andamento'}.get(x['status'], x['status']), x['passo']))
    return ('; '.join(partes) + '.') if partes else 'Não há tarefas do agente: nem na fila nem feitas.'


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--tarefa')
    ap.add_argument('--nome')
    ap.add_argument('--continuar')
    ap.add_argument('--listar', action='store_true')
    ap.add_argument('--fila', action='store_true', help='faz as tarefas da fila (é o que a ficha bim_agente_fila do executor chama)')
    ap.add_argument('--fila-vazia', action='store_true', help='sai com 0 se não há tarefa na fila (usado pelo executor)')
    a = ap.parse_args(argv)
    if a.fila_vazia:
        return 0 if not fila_pendentes() else 1
    if a.fila:
        if rodando():
            print('outro processo já está fazendo a fila')
            print('FIM DA FILA DO AGENTE')
            return 0
        os.makedirs(RAIZ, exist_ok=True)
        with open(_arq_trava(), 'w', encoding='utf-8') as fh:
            json.dump({'pid': os.getpid(), 'desde': time.strftime('%Y-%m-%d %H:%M:%S')}, fh)
        try:
            r = processar_fila()
        finally:
            try:
                os.remove(_arq_trava())
            except OSError:
                pass
        print(json.dumps(r, ensure_ascii=False))
        print('FIM DA FILA DO AGENTE')
        return 0
    if a.listar:
        for x in listar():
            print('%s | %s | passo %d | %s' % (x['id'], x['status'], x['passo'], x['objetivo']))
        print('FIM')
        return 0
    if a.continuar:
        t = Tarefa.abrir(a.continuar)
        if t.est['status'] in ('travada', 'limite'):
            t.est['status'] = 'andando'
            t.est['passo'] = max(0, t.est['passo'] - 1) if t.est['passo'] >= MAX_PASSOS else t.est['passo']
            t.est['erros_seguidos'] = 0
            # Se a tarefa travou apenas porque uma ferramenta antiga recusou
            # o formato, repete essa ferramenta com o contrato atual antes de
            # pedir nova decisão ao modelo. Assim "continuar" realmente retoma.
            ult = t.est['janela'][-1] if t.est.get('janela') else {}
            if ult.get('ferramenta') == 'memoria' and not ult.get('ok'):
                res = ferramenta_memoria(t, ult.get('argumentos') or {})
                if res.get('ok'):
                    t.est['janela'].append({'ferramenta': 'memoria', 'argumentos': ult.get('argumentos') or {},
                                            'resultado': res, 'ok': True, 'pensamento': 'formato recuperado ao continuar'})
    elif a.tarefa:
        c = bim_gerente.pedido_proibido(a.tarefa)
        if c:
            print('RECUSADO pela regra %s: %s' % (c.get('regra'), c.get('texto_regra')))
            print('FIM')
            return 2
        t = Tarefa.nova(a.tarefa, a.nome)
    else:
        ap.print_help()
        return 1
    ag = Agente(t)
    print('tarefa', t.est['id'], '| modelo', ag.modelo, flush=True)
    r = ag.rodar()
    print(json.dumps(r, ensure_ascii=False)[:1500])
    print('pasta:', t.pasta)
    print('FIM')
    return 0 if r.get('status') == 'concluida' else 3


if __name__ == '__main__':
    sys.exit(main())
