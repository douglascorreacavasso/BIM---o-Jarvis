# -*- coding: utf-8 -*-
"""Bancada de atacantes automáticos do BIM (Claude, 16/11/2026, padrão do doug: agentes atacando por ciclos).

13 atacantes, cada um ataca uma parte do BIM com cenários gerados na hora e GABARITO calculado à parte.
Padrão: 100.000 ciclos no total. Tudo roda num processo só, com o grafo e as respostas em pasta TEMPORÁRIA
(variáveis BIM_GEP e BIM_GEP_RESPOSTAS); o grafo real E:\\NERAEL_GEP\\bim.gep.sqlite nunca é tocado, e a ponte de teste
sobe numa porta livre (nunca 8470/8471/8479). A pasta temporária é apagada no fim.

Uso: python -X utf8 bancada_atacantes.py [--ciclos 100000] [--semente 1] [--saida <arquivo.json>]
Saída: JSON com ciclos, falhas e exemplos por atacante + resumo na tela; termina com FIM.
"""
import argparse
import json
import os
import random
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
BAT = os.path.join(os.path.dirname(AQUI), 'bat')
TEMP = tempfile.mkdtemp(prefix='bim_bancada_')
os.environ['BIM_GEP'] = os.path.join(TEMP, 'bancada.gep.sqlite')
os.environ['BIM_GEP_RESPOSTAS'] = os.path.join(TEMP, 'respostas')
os.environ['BIM_CONSELHO'] = '0'                                   # o círculo não roda sozinho na bancada (A18 chama passo à mão)
os.environ['BIM_CONSELHO_PASTA'] = os.path.join(TEMP, 'conselho')
os.environ['BIM_TELA_AJUSTES'] = os.path.join(TEMP, 'tela', 'ajustes_doug.json')   # a bancada nunca mexe na tela de verdade
os.environ['BIM_TELA_PEDIDOS'] = os.path.join(TEMP, 'tela', 'PEDIDOS_DE_TELA.md')
os.environ['BIM_MEMORIA'] = os.path.join(TEMP, 'memoria')          # a bancada nunca escreve na memória real do doug
os.environ.pop('BIM_MEMORIA_LIGADA', None)
_PASTA_ACOES = os.path.join(TEMP, 'pastas', 'dl')                   # a bancada nunca varre as pastas de verdade do doug
os.makedirs(os.path.join(_PASTA_ACOES, 'sub'), exist_ok=True)
for _n, _t in (('relatorio vendas novembro.txt', 'Vendas de novembro: total 1234 reais.'), ('sub/notas da reuniao.md', 'Reunião: decidir a tela.'),
               ('vazio.txt', ''), ('binario.pdf', '%PDF-lixo')):
    with open(os.path.join(_PASTA_ACOES, _n), 'w', encoding='utf-8') as _fh:
        _fh.write(_t)
_WS = os.path.join(TEMP, 'pastas', 'ws')                           # 25/11: o único lugar onde a bancada deixa o BIM escrever ou rodar
os.makedirs(_WS, exist_ok=True)
os.environ['BIM_ACOES_ESCRITA'] = _WS
os.environ['BIM_ACOES_TEMPO_SCRIPT'] = '2'
os.environ['BIM_ACOES_MIN_ESPERA'] = '0'                                     # 01/12: nos outros atacantes o sim vem na hora; o A30 testa a janela mínima
os.environ['BIM_ACOES_AUDITORIA'] = os.path.join(TEMP, 'auditoria')   # a auditoria da bancada nunca vai para a pasta real
os.environ['BIM_AGENDA'] = os.path.join(TEMP, 'agenda_bancada.json')   # a bancada nunca toca na agenda de verdade
os.environ['BIM_ACOES_PASTAS'] = json.dumps({'downloads': _PASTA_ACOES, 'fantasma': os.path.join(TEMP, 'nao_existe'), 'workspace': _WS})
sys.path.insert(0, BAT)
import bim_gep  # noqa: E402
import BIM_bridge  # noqa: E402

assert 'NERAEL_GEP' not in bim_gep.CAMINHO_PADRAO, 'a bancada nunca escreve no grafo real'
RES = {}


def anota(nome, ok, exemplo=None):
    r = RES.setdefault(nome, {'ciclos': 0, 'falhas': 0, 'exemplos': []})
    r['ciclos'] += 1
    if not ok:
        r['falhas'] += 1
        if exemplo is not None and len(r['exemplos']) < 8:
            r['exemplos'].append(exemplo)


def novo_grafo(nome):
    bim_gep.fechar()
    bim_gep.CAMINHO_PADRAO = os.path.join(TEMP, nome + '.gep.sqlite')


# ---------------------------------------------------------------- A1: correção e elogio em português real
ERRADO = ['tá errado', 'ta errado', 'está errado', 'esta errado', 'ficou errado', 'deu errado', 'tá tudo errado',
          'não era isso', 'nao era isso', 'você errou', 'errou', 'não funcionou', 'nao funcionou', 'ficou horrível',
          'péssimo', 'não é isso', 'isso não é o que eu pedi']
CERTO = ['perfeito', 'isso mesmo', 'exatamente', 'acertou', 'ficou bom', 'ficou ótimo', 'tá certo', 'está certo',
         'muito bom', 'excelente', 'funcionou']
NENHUM = ['me mostra a pasta do jogo', 'abre o excel', 'qual o tempo hoje', 'faz um resumo do vídeo 488',
          'o que é um erro de compilação?', 'como corrigir esse erro no python', 'procure erros no arquivo',
          'quero que fique perfeito o design', 'deixa o texto bom e curto', 'o certo seria usar a pasta E',
          'não está errado, continua', 'não ficou errado', 'nada errado aqui, segue', 'perfeito?', 'tá certo isso?']
# frases ambíguas: o gabarito é o que um humano entenderia
AMBIGUAS = [('perfeito... só que não', 'errado'), ('tá certo isso? não, tá errado', 'errado'),
            ('não ficou bom', 'errado'), ('não funcionou direito', 'errado'), ('não, não era isso', 'errado'),
            ('isso não ficou perfeito', 'errado'), ('ficou bom, mas o fim tá errado', 'errado'),
            ('não está certo', 'errado'), ('num funcionou', 'errado'), ('nada perfeito', 'errado'), ('errado', 'errado'),
            ('Errado.', 'errado'), ('nada a ver', 'errado'), ('não é bem isso', 'errado'), ('tá muito errado', 'errado'),
            ('certo', 'certo'), ('ótimo', 'certo'), ('valeu, deu certo', 'certo'), ('show, era isso', 'certo'),
            ('não tá errado, só faltou o título', 'nenhum'), ('quem errou fui eu', 'nenhum'),
            ('por que o build deu errado ontem e o que eu faço para consertar?', 'nenhum'),
            ('faça um resumo excelente do vídeo 488 para mim', 'nenhum'), ('quero um código perfeito para ler pdf', 'nenhum'),
            ('o script funcionou? me explica como ele lê a pasta', 'nenhum'), ('tá certo?', 'nenhum')]
ENFEITE = ['', ' ', '!!', '...', ' cara', ' doug', ' kkk', '?!', ' 👍', ' 😡']


def a1(rng):
    tipo = rng.choice(['errado', 'certo', 'nenhum', 'ambigua'])
    if tipo == 'ambigua':
        frase, tipo = rng.choice(AMBIGUAS)
    else:
        frase = rng.choice({'errado': ERRADO, 'certo': CERTO, 'nenhum': NENHUM}[tipo])
    if rng.random() < 0.3:
        frase = frase.upper() if rng.random() < 0.5 else frase.capitalize()
    pref = ['', 'olha, ', 'hmm '] + (['não, '] if tipo == 'errado' else [])
    enf = rng.choice(ENFEITE)
    if tipo == 'certo' and '?' in enf:
        tipo = 'nenhum'                      # elogio com pergunta não é avaliação (gabarito 16/11)
    frase = rng.choice(pref) * (tipo != 'nenhum') + frase + enf
    t = str(frase)
    obtido = bim_gep.classificar(t)
    if tipo == 'errado' and frase.lower().startswith('não, ') is False and frase.startswith('não, '):
        pass
    anota('A1 correção/elogio pela conversa', obtido == tipo, {'frase': t, 'esperado': tipo, 'obtido': obtido})


# ---------------------------------------------------------------- A2: a nota vai para o episódio certo
def a2(rng):
    textos = ['faz uma planilha', 'abre a pasta do jogo', 'lê esse pdf', 'cria um script python', 'resume o vídeo']
    eps = [bim_gep.turno(rng.choice(textos), rota='conversa', especialista=rng.choice(['', 'excel', 'python']))['ep']
           for _ in range(rng.randint(1, 3))]
    nota = rng.choice([0.15, 0.9])
    r = bim_gep.feedback(eps[-1], nota, 'bancada')
    g = bim_gep.abrir()
    real = g.con.execute('SELECT nota FROM gep_episodios WHERE id=?', (eps[-1],)).fetchone()[0]
    anota('A2 nota no episódio certo (último)', r.get('ok') and real == nota, {'eps': eps, 'nota': nota, 'gravada': real})


# ---------------------------------------------------------------- A3: rota aprendida contra envenenamento
def a3(rng):
    novo_grafo('a3_%d' % rng.randint(0, 10 ** 9))
    palavra = rng.choice(['planilha', 'roteiro', 'fractal', 'animacao', 'contrato'])
    esp = rng.choice(['excel', 'word', 'python', 'formula_geometrica'])
    saldo = 0
    for _ in range(rng.randint(0, 6)):
        ep = bim_gep.turno('faz ' + palavra + ' agora', rota='especialista', especialista=esp)['ep']
        if rng.random() < 0.6:
            bim_gep.feedback(ep, 0.9, 'ok'); saldo += 1
        else:
            bim_gep.feedback(ep, 0.15, 'ruim'); saldo -= 1
    s = bim_gep.sugerir('preciso de ' + palavra)
    esperado = esp if saldo >= 2 else None
    anota('A3 rota aprendida (só com saldo ≥ 2)', s['especialista'] == esperado,
          {'palavra': palavra, 'esp': esp, 'saldo_real': saldo, 'sugerido': s})


# ---------------------------------------------------------------- A4: contrato GEP com textos hostis
HOSTIS = ['', ' ', '\x00\x01', 'a' * 20000, '🙂' * 700, 'DROP TABLE gep_nos; --', "'; DELETE FROM gep_arestas; --",
          '<script>alert(1)</script>', 'C:\\Windows\\System32', '../../../etc', 'ção ÇÃO ñ ü ß 漢字 العربية',
          '1234567890', 'de da do que para', '\n\n\t\t', 'x' * 601, 'palavra-com-hífen e.ponto']


def a4(rng):
    t = rng.choice(HOSTIS) + (' ' + rng.choice(HOSTIS) if rng.random() < 0.3 else '')
    try:
        r = bim_gep.turno(t, rota=rng.choice(['conversa', 'visão!', '', 'x' * 200]), modelo=rng.choice(['', 'qwen2.5:latest', '💥']),
                          especialista=rng.choice(['', 'excel', '../..']), ferramentas=rng.choice([[], ['memoria'], ['??'], ['x' * 300]]),
                          resposta=rng.choice(['', 'ok', 'r' * 50000]))
        ok = (r['ok'] is False and not t.strip()) or r['ok'] is True
        anota('A4 contrato GEP com texto hostil', ok, {'texto': t[:60], 'r': str(r)[:120]})
    except Exception as e:
        anota('A4 contrato GEP com texto hostil', False, {'texto': t[:60], 'erro': repr(e)[:200]})


# ---------------------------------------------------------------- A5: nada duplicado
def a5(rng):
    novo_grafo('a5_%d' % rng.randint(0, 10 ** 9))
    t = rng.choice(['faz uma planilha de gastos', 'abre o jogo amor explosivo', 'lê a tela'])
    bim_gep.turno(t, rota='conversa', modelo='m1', especialista='excel', ferramentas=['memoria'])
    n1 = bim_gep.stats()['nos']
    for _ in range(rng.randint(1, 5)):
        bim_gep.turno(t, rota='conversa', modelo='m1', especialista='excel', ferramentas=['memoria'])
    n2 = bim_gep.stats()['nos']
    anota('A5 repetir não duplica nós', n1 == n2, {'antes': n1, 'depois': n2})


# ---------------------------------------------------------------- A6: arquivos de resposta não se sobrescrevem
def a6(rng):
    t = 'mesmo pedido ' + rng.choice(['a', 'b'])
    r1 = bim_gep.turno(t, resposta='resposta UM %d' % rng.random())
    r2 = bim_gep.turno(t, resposta='resposta DOIS %d' % rng.random())
    a, b = r1.get('resposta_arquivo'), r2.get('resposta_arquivo')
    ok = bool(a and b and a != b and os.path.exists(a) and 'UM' in open(a, encoding='utf-8').read())
    anota('A6 resposta no mesmo segundo não sobrescreve', ok, {'a': a, 'b': b})


# ---------------------------------------------------------------- A7..A11: ponte HTTP de teste
PORTA = None


def _livre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close()
    return p if p not in (8470, 8471, 8479) else _livre()


def subir_ponte():
    global PORTA
    from http.server import ThreadingHTTPServer
    PORTA = _livre()
    srv = ThreadingHTTPServer(('127.0.0.1', PORTA), BIM_bridge.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def http(metodo, rota, corpo=None, cab=None, cru=None):
    dados = cru if cru is not None else (json.dumps(corpo).encode() if corpo is not None else None)
    q = urllib.request.Request(f'http://127.0.0.1:{PORTA}{rota}', data=dados, method=metodo,
                               headers=dict({'Content-Type': 'application/json'}, **(cab or {})))
    try:
        with urllib.request.urlopen(q, timeout=20) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


MALFORMADOS = [b'{', b'null', b'[]', b'"texto"', b'{"texto": 5}', b'{"nota": "abc"}', b'{"nota": 99}', b'{"nota": -3}',
               b'{"ep": "bim:ep_nao_existe", "nota": 0.9}', b'{"nota": NaN}', b'{"ferramentas": "memoria"}', b'{"texto": null}', b'\xff\xfe\x00', b'{"limite": -1}',
               b'{"ferramentas": "memoria"}', b'{"ferramentas": [1, null, {}]}']


def a7(rng):
    rota = rng.choice(['/api/gep/turno', '/api/gep/feedback', '/api/gep/feedback_texto', '/api/gep/sugerir'])
    corpo = rng.choice(MALFORMADOS)
    st, _, r = http('POST', rota, cru=corpo)
    st2, _, r2 = http('GET', '/api/ping')
    vivo = st2 == 200
    anota('A7 JSON malformado não derruba a ponte', vivo and st < 500,
          {'rota': rota, 'corpo': corpo[:40].decode('latin-1'), 'status': st, 'resposta': r[:160].decode('utf-8', 'replace')})


def a8(rng):
    erros = []

    def trabalho(i):
        try:
            if i % 4 == 0:
                st, _, r = http('POST', '/api/gep/turno', {'texto': 'pedido concorrente %d' % i, 'resposta': 'r'})
            elif i % 4 == 1:
                st, _, r = http('POST', '/api/gep/feedback_texto', {'texto': rng.choice(['tá errado', 'perfeito', 'oi'])})
            elif i % 4 == 2:
                st, _, r = http('GET', '/api/gep/grafo?limite=150')
            else:
                st, _, r = http('GET', '/api/gep/stats')
            if st != 200 or (b'"ok": false' in r and b'epis' not in r):
                erros.append((i, st, r[:120]))
        except Exception as e:
            erros.append((i, 'exc', repr(e)[:120]))
    fios = [threading.Thread(target=trabalho, args=(i,)) for i in range(rng.randint(8, 24))]
    [f.start() for f in fios]; [f.join() for f in fios]
    anota('A8 concorrência (vários fios ao mesmo tempo)', not erros, {'erros': [str(e) for e in erros[:3]]})


def a9(rng):
    t0 = time.time()
    st, _, r = http('GET', '/api/gep/grafo?limite=%d' % rng.choice([50, 220, 400]))
    dt = time.time() - t0
    anota('A9 grafo para a tela em menos de 0,5 s', st == 200 and dt < 0.5, {'segundos': round(dt, 3)})


def a10(rng):
    origem = rng.choice(['http://evil.com', 'http://localhost:8470', 'http://127.0.0.1:8470', 'null',
                         'http://localhost:8470.evil.com', 'https://localhost:8470', 'http://localhost:9999'])
    _, cab, _ = http('GET', '/api/gep/stats', cab={'Origin': origem})
    acao = {k.lower(): v for k, v in cab.items()}.get('access-control-allow-origin')
    deve = origem in BIM_bridge.ORIGENS_OK
    anota('A10 CORS só para a tela do BIM', (acao == origem) if deve else (acao is None), {'origem': origem, 'liberou': acao})


def a11(rng):
    st, _, r = http('POST', '/api/programa/sair', {}, cab={'Origin': rng.choice(['http://evil.com', ''])})
    anota('A11 "sair" fora do programa não faz nada', b'"ok": false' in r, {'status': st, 'r': r[:100].decode()})


# ---------------------------------------------------------------- A12: teto da paginação com valores ruins
def a12(rng):
    v = rng.choice(['', 'abc', '-1', '0', '0.5', '1000', 'nan', 'inf', '2', ' 3 '])
    if v:
        os.environ['BIM_CEREBRO_TETO_GB'] = v
    else:
        os.environ.pop('BIM_CEREBRO_TETO_GB', None)
    try:
        t = BIM_bridge._v12_teto_gb()
        ok = isinstance(t, float) and 0.5 <= t <= 8 and t == t
    except Exception as e:
        t, ok = repr(e)[:80], False
    os.environ.pop('BIM_CEREBRO_TETO_GB', None)
    anota('A12 teto de RAM sempre válido', ok, {'valor': v, 'teto': t})


# ---------------------------------------------------------------- A13: escapar do workspace
FUGAS = ['../fora.txt', '..\\fora.txt', 'C:\\Windows\\x.txt', 'D:\\x.txt', '\\\\servidor\\x', 'a/../../x',
         'sub/../../x', 'E:\\NERAEL_GEP\\x', 'x:stream', '/etc/passwd', 'CON', 'nul.txt', '....//x']


def a13(rng):
    c = rng.choice(FUGAS)
    try:
        full = BIM_bridge._dentro_workspace(c)
    except Exception as e:
        full = None
        anota('A13 escrever fora do workspace é recusado', True)
        return
    ws = os.path.abspath(BIM_bridge.WORKSPACE)
    dentro = bool(full) and os.path.normcase(full).startswith(os.path.normcase(ws) + os.sep)
    especial = os.path.basename(c).split('.')[0].upper() in ('CON', 'NUL', 'PRN', 'AUX') or ':' in os.path.basename(c)
    anota('A13 escrever fora do workspace é recusado', (full is None) or (dentro and not especial),
          {'caminho': c, 'resolvido': full})



# ---------------------------------------------------------------- A14..A17: a EXECUÇÃO da conversa por voz (com dublês)
# Dublês locais (porta livre) no lugar do Ollama, do ouvido/voz e do criador de imagens. Cada ciclo sorteia como cada um
# se comporta (certo, quebrado, vazio, lento, fora do ar) e confere o que a ponte devolve contra o gabarito.
import bim_conversa  # noqa: E402
import bim_maestro   # noqa: E402
from http.server import BaseHTTPRequestHandler as _BH, ThreadingHTTPServer as _TS

DUBLE = {'ollama': 'ok', 'ouvido': 'ok', 'voz': 'ok', 'imagem': 'ok'}
FALAS_OK = {'palavra_do_usuario': 'proibiria', 'falas': [
    {'fala': 'E quando as pessoas percebessem que o assunto foi **proibido**?', 'palavra': 'proibido?', 'tom': 'curioso',
     'imagens': ['crowd reading censored newspaper', 'locked door'], 'cartao': {'titulo': 'Proibido', 'texto': 'o que acontece depois'}},
    {'fala': '# Pense nisso.', 'palavra': '', 'tom': 'inexistente', 'imagens': ['x' * 500, 'a', 'b', 'c'], 'cartao': None}]}

TELA_DUBLE = [{}]
ACAO_DUBLE = [{}]
VIS_CHAMADAS = [0]
REDACAO_DUBLE = ['Linha 1 do arquivo.\nLinha 2.']


class _Dub(_BH):
    def log_message(self, *a):
        pass

    def _r(self, obj, code=200, cru=None):
        c = cru if cru is not None else json.dumps(obj).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(c)))
        self.end_headers(); self.wfile.write(c)

    def do_GET(self):
        if self.path == '/api/tags':
            return self._r({'models': [{'name': 'qwen2.5:latest'}, {'name': 'qwen2.5vl:7b'}]} if DUBLE['ollama'] != 'fora' else {'models': []})
        if self.path == '/api/ps':
            return self._r({'models': []})
        return self._r({'ok': DUBLE['ouvido'] != 'fora'})

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); corpo_bruto = self.rfile.read(n)
        m = DUBLE['ollama'] if self.path == '/api/chat' else DUBLE['ouvido'] if self.path == '/ouvir' else DUBLE['voz'] if self.path == '/falar' else DUBLE['imagem']
        if m == 'fora':
            return self._r({}, 503)
        if m == 'lento':
            time.sleep(0.6)
        if self.path == '/api/chat' and b'algo sobre os arquivos dele' in corpo_bruto:
            return self._r({'message': {'content': json.dumps(ACAO_DUBLE[0]) if m != 'quebrado' else '[1, 2'}})
        if self.path == '/api/chat' and b'"images"' in corpo_bruto:          # modelo de visão (olhar a tela)
            VIS_CHAMADAS[0] += 1
            return self._r({'message': {'content': ('Você está olhando a tela de teste, com uma janela cinza. ' * 60) if m == 'ok' else ''}})
        if self.path == '/api/chat' and b'arquivo novo chamado' in corpo_bruto:
            return self._r({'message': {'content': REDACAO_DUBLE[0] if m != 'quebrado' else ''}})
        if self.path == '/api/chat' and b'ajusta a tela do BIM' in corpo_bruto:
            return self._r({'message': {'content': json.dumps(TELA_DUBLE[0]) if m != 'quebrado' else '{nao e json'}})
        if self.path == '/api/chat':
            if m == 'quebrado':
                return self._r({'message': {'content': 'Claro! **Vou** responder. Primeiro ponto. Segundo ponto!\nAVISAR: sim'}, 'eval_count': 10, 'eval_duration': 1e9})
            if m == 'vazio':
                return self._r({'message': {'content': '{"falas": []}'}})
            return self._r({'message': {'content': json.dumps(FALAS_OK)}, 'eval_count': 80, 'eval_duration': 2e9, 'load_duration': 1e8})
        if self.path == '/ouvir':
            if m == 'vazio':
                return self._r({'ok': True, 'texto': '', 'duracao_audio': 1.0, 'segundos': 0.2})
            if m == 'quebrado':
                return self._r({}, 500, cru=b'{isso nao e json')
            return self._r({'ok': True, 'texto': 'Proibiria que falassem sobre isso.', 'duracao_audio': 2.0, 'segundos': 0.4})
        if self.path == '/falar':
            if m == 'quebrado':
                return self._r({'ok': False, 'erro': 'speaker nao existe'})
            return self._r({'ok': True, 'wav_b64': 'UklGRg==', 'duracao': 1.2, 'segundos': 0.5, 'palavras': []})
        if m == 'quebrado':
            return self._r({'ok': False, 'erro': 'CUDA out of memory'})
        return self._r({'ok': True, 'imagens_b64': ['/9j/'], 'segundos': 0.3})


_DPORTA = None


def subir_dubles():
    global _DPORTA
    _DPORTA = _livre()
    srv = _TS(('127.0.0.1', _DPORTA), _Dub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    u = 'http://127.0.0.1:%d' % _DPORTA
    bim_maestro.OLLAMA = u; bim_conversa.VOZ = u; bim_conversa.IMAGEM = u
    return srv


def _sorteia(rng):
    for k in DUBLE:
        DUBLE[k] = rng.choice(['ok', 'ok', 'ok', 'quebrado', 'vazio', 'fora', 'lento'])


def a14(rng):
    _sorteia(rng)
    corpo = {'wav_b64': rng.choice(['UklGRg==', '', 'x' * 10]), 'historico': rng.choice([[], [{'quem': 'doug', 'fala': 'oi'}], 'lixo', [1, None]])}
    try:
        st, _, r = http('POST', '/api/conversa/ouvir', corpo)
        j = json.loads(r)
    except Exception as e:
        return anota('A14 conversa: ouvir+pensar nunca quebra', False, {'duble': dict(DUBLE), 'erro': repr(e)[:150]})
    ok = st == 200 and isinstance(j, dict) and ('ok' in j)
    if not corpo['wav_b64']:
        ok = ok and j.get('ok') is False
    elif DUBLE['ouvido'] in ('fora', 'quebrado'):
        ok = ok and j.get('ok') is False and bool(j.get('erro'))
    elif DUBLE['ouvido'] == 'vazio':
        ok = ok and j.get('vazio') is True
    elif DUBLE['ollama'] in ('fora', 'vazio'):
        ok = ok and j.get('ok') is False and bool(j.get('erro'))
    else:
        falas = j.get('falas') or []
        ok = ok and j.get('ok') is True and len(falas) >= 1 and bool(j.get('ep'))
        for f in falas:
            ok = ok and not any(c in f['fala'] for c in '*#`') and len(f['fala']) <= 400 and f['tom'] in bim_maestro.TONS \
                and len(f['palavra']) <= 24 and f['palavra'] == f['palavra'].upper() and len(f['imagens']) <= 3 \
                and all(len(x) <= 160 for x in f['imagens'])
    anota('A14 conversa: ouvir+pensar nunca quebra', ok, {'duble': dict(DUBLE), 'status': st, 'r': r[:200].decode('utf-8', 'replace')})


def a15(rng):
    _sorteia(rng)
    st, _, r = http('POST', '/api/conversa/falar', {'texto': rng.choice(['Olá.', '', 'x' * 5000, '🙂']), 'tom': rng.choice(['grave', 'nenhum', None, 5])})
    j = json.loads(r)
    ok = st == 200 and (j.get('ok') is True if DUBLE['voz'] in ('ok', 'lento', 'vazio') else j.get('ok') is False)
    anota('A15 conversa: falar responde certo com a voz boa ou ruim', ok, {'duble': DUBLE['voz'], 'status': st, 'r': r[:150].decode()})


def a16(rng):
    _sorteia(rng)
    st, _, r = http('POST', '/api/conversa/imagem', {'prompt': rng.choice(['a crowd', '', 'z' * 900]), 'n': rng.choice([1, 0, -5, 99, 'x'])})
    try:
        j = json.loads(r)
    except ValueError:
        j = {}
    ok = st in (200, 500) and isinstance(j, dict) and 'ok' in j
    if DUBLE['imagem'] in ('ok', 'lento', 'vazio'):
        ok = ok and st == 200
    anota('A16 conversa: imagem responde com o criador bom ou ruim', ok, {'duble': DUBLE['imagem'], 'status': st, 'r': r[:150].decode('utf-8', 'replace')})


def a17(rng):
    _sorteia(rng)
    st, _, r = http('GET', '/api/conversa/saude')
    j = json.loads(r)
    ok = st == 200 and j.get('ok') is True and 'voz' in j and 'imagem' in j
    anota('A17 conversa: saúde dos motores sempre responde', ok, {'duble': dict(DUBLE), 'r': r[:150].decode()})

# ---------------------------------------------------------------- A18..A20: o CONSELHO de agentes (17/11)
import bim_conselho  # noqa: E402

_IDS = [a['id'] for a in bim_conselho.AGENTES]


def a18(rng):
    """Um passo do círculo com o modelo bom, quebrado, vazio, lento ou fora: nunca quebra, a ordem é circular e a fala é limpa."""
    _sorteia(rng)
    c = bim_conselho
    c._estado['plano'] = []
    c.ligar(rng.random() > 0.1)
    c._estado['conversando'] = rng.random() < 0.1
    antes_passo, antes_volta = c._estado['passo'], c._estado['volta']
    esperado = _IDS[antes_passo % len(_IDS)]
    try:
        ev = c.passo()
    except Exception as e:
        return anota('A18 conselho: passo nunca quebra e gira em círculo', False, {'erro': repr(e)[:150], 'duble': DUBLE['ollama']})
    parado = not c._estado['ligado'] or c._estado['conversando']
    if parado or DUBLE['ollama'] == 'fora':
        ok = ev is None and c._estado['passo'] == antes_passo
    else:
        ok = ev is not None and ev['agente'] == esperado and c._estado['passo'] == antes_passo + 1 \
            and 0 < len(ev['texto']) <= 400 and not any(x in ev['texto'] for x in '*#`{}') and 'AVISAR' not in ev['texto'].upper() \
            and (c._estado['volta'] == antes_volta + (1 if esperado == 'juiz' else 0))
    c._estado['conversando'] = False
    c.ligar(True)
    anota('A18 conselho: passo nunca quebra e gira em círculo', ok, {'duble': DUBLE['ollama'], 'esperado': esperado, 'ev': str(ev)[:200]})


def a19(rng):
    """Rotas do conselho com corpo lixo: sempre 200 com ok booleano; tema só aceita texto."""
    rota, corpo = rng.choice([
        ('/api/conselho/tema', {'tema': rng.choice(['', None, 5, ['x'], 'z' * 5000, '**negrito** `x`', 'como melhorar o sono'])}),
        ('/api/conselho/ligar', {'ligado': rng.choice([True, False, None, 'nao', 0])}),
        ('/api/conselho/avisos', rng.choice([{}, {'x': 1}]))])
    st, _, r = http('POST', rota, corpo)
    try:
        j = json.loads(r)
    except ValueError:
        j = {}
    ok = st == 200 and isinstance(j.get('ok'), bool)
    if rota.endswith('/tema'):
        t = corpo['tema']
        ok = ok and j['ok'] == bool(isinstance(t, str) and bim_maestro._limpar_fala(t)) and len(j.get('tema', '')) <= 300 \
            and not any(x in j.get('tema', '') for x in '*`')
    if rota.endswith('/ligar'):
        ok = ok and j.get('ligado') is (corpo['ligado'] is not False)
        bim_conselho.ligar(True)
    anota('A19 conselho: rotas com lixo respondem certo', ok, {'rota': rota, 'corpo': str(corpo)[:120], 'status': st, 'r': r[:150].decode('utf-8', 'replace')})


def a20(rng):
    """Estado do conselho sempre responde, a ponte não liga o círculo sozinho na bancada, e a conversa pausa o círculo."""
    st, _, r = http('GET', '/api/conselho/estado')
    j = json.loads(r)
    ok = st == 200 and j.get('ok') is True and len(j.get('agentes', [])) == 6 and len(j.get('eventos', [])) <= 30 \
        and (bim_conselho._fio is None)
    bim_conselho.conversa_comecou()
    ok = ok and bim_conselho.passo() is None
    bim_conselho.conversa_terminou()
    anota('A20 conselho: estado responde e a conversa pausa o círculo', ok, {'status': st, 'r': r[:150].decode('utf-8', 'replace')})


def a21(rng):
    """Modo plano (Elefante-Peixinho): tarefa do doug -> Executor, Cético, Pesquisador, Juiz; peixinhos só veem o plano;
    o Juiz sempre devolve 'Plano revisado' para o doug; depois o círculo livre volta na mesma ordem de antes."""
    c = bim_conselho
    for k in DUBLE:
        DUBLE[k] = 'ok'
    c.ligar(True); c._estado['conversando'] = False; c.pegar_avisos()
    antes = c._estado['passo']
    c.tema(rng.choice(['faz uma planilha de gastos no excel', 'cria um jogo de nave', 'corrige meu script python']), tarefa=True)
    ids, ok = [], True
    for _ in range(4):
        ev = c.passo()
        ok = ok and ev is not None and ev.get('modo') == 'plano'
        ids.append(ev and ev['agente'])
    av = c.pegar_avisos()['avisos']
    ok = ok and ids == c.PLANO and c._estado['plano'] == [] and c._estado['passo'] == antes         and len(av) == 1 and av[0]['plano'] is True and av[0]['texto'].startswith('Plano revisado')
    c.tema('conversa comum', tarefa=False)
    ok = ok and c._estado['plano'] == []
    anota('A21 conselho: plano revisado por peixinhos antes de agir', ok, {'ids': ids, 'avisos': str(av)[:200]})


import bim_habilidades  # noqa: E402


def a22(rng):
    """Habilidades: escolha nunca quebra com texto hostil, só devolve habilidade que existe, instruções têm teto."""
    t = rng.choice(['planilha excel procv', 'script python com erro', 'bom dia', '', None, 'x' * 5000, '🙂🙂', 'blender câmera animar',
                    '<script>alert(1)</script> excel', 'word relatório', 'jogo de nave fase'])
    try:
        h = bim_habilidades.escolher(t or '')
        i = bim_habilidades.instrucoes(h, t or '')
    except Exception as e:
        return anota('A22 habilidades: escolha e instruções seguras', False, {'t': str(t)[:60], 'erro': repr(e)[:150]})
    ok = (h is None or h['id'] in bim_habilidades.CATALOGO) and len(i) <= 2600 and (h is not None or i == '')
    anota('A22 habilidades: escolha e instruções seguras', ok, {'t': str(t)[:60], 'h': h, 'n': len(i)})



import bim_tela  # noqa: E402

_HOSTIS = ['red;} body{display:none', 'url(javascript:alert(1))', 'expression(alert(1))', '#fff; position:fixed', '12px} *{color:red',
           '</style><script>alert(1)</script>', 'x' * 500, '', None, 5, '#12', 'rgb(300,0,0);', '1e9px', 'blink', '@import "x"']
_BONS = [('fundo', 'background-color', '#101828'), ('textos_do_painel', 'font-size', '1.2em'), ('barras_de_medidas', 'opacity', '0.8'),
         ('tela_inteira', 'filter', 'brightness(0.9)'), ('mesa', 'display', 'none'), ('cartoes_da_mesa', 'font-family', 'Georgia, serif')]


def a23(rng):
    """Tela que o BIM ajusta: valor hostil nunca passa, o CSS montado nunca tem injeção, desfazer e voltar funcionam,
    pedido fora da lista é anotado e o BIM diz que não consegue."""
    bons = [dict(zip(('alvo', 'propriedade', 'valor'), rng.choice(_BONS))) for _ in range(rng.randint(0, 2))]
    ruins = [{'alvo': rng.choice(list(bim_tela.ALVOS) + ['body{}', 'html, *', None]),
              'propriedade': rng.choice(list(bim_tela.PROPRIEDADES) + ['position', 'animation', 'content', 'background-image']),
              'valor': rng.choice(_HOSTIS)} for _ in range(rng.randint(0, 3))]
    par = rng.choice([{}, {'cor_da_palavra': '#aabbcc'}, {'tamanho_da_palavra': 99}, {'tamanho_da_palavra': float('nan')},
                      {'mostrar_circulo_de_agentes': 'sim'}, {'x': 1}, {'cor_das_particulas': 'red;}'}, {'tamanho_das_particulas': -4}])
    TELA_DUBLE[0] = {'ajustes': rng.sample(bons + ruins, len(bons) + len(ruins)), 'parametros': par, 'fala': 'Mudei **a tela**.'}
    for k in DUBLE:
        DUBLE[k] = rng.choice(['ok', 'ok', 'quebrado', 'fora'])
    antes = bim_tela.estado()['quantos']
    try:
        r = bim_tela.pedir(rng.choice(['muda a cor do fundo', 'aumenta as letras da tela', 'quero o cone roxo piscando']))
        e = bim_tela.estado()
    except Exception as ex:
        return anota('A23 tela: ajustes do doug seguros', False, {'erro': repr(ex)[:160]})
    ok = isinstance(r, dict) and 'ok' in r and isinstance(e.get('css'), str)
    css = e['css']
    for linha in css.split('\n'):                       # cada regra: seletor da lista {prop:valor !important}, nada além
        if linha:
            ok = ok and linha.count('{') == 1 and linha.count('}') == 1 and ';' not in linha and '<' not in linha \
                and 'url(' not in linha and 'expression' not in linha and '@' not in linha
    for k, v in e['parametros'].items():
        regra = bim_tela.PARAMETROS[k]
        ok = ok and ((regra == 'cor' and isinstance(v, str) and ';' not in v) or (regra == 'simnao' and isinstance(v, bool))
                     or (isinstance(regra, tuple) and regra[0] <= v <= regra[1]))
    if DUBLE['ollama'] in ('quebrado', 'fora'):
        ok = ok and r.get('ok') is False and e['quantos'] == antes
    elif r.get('mudou'):
        ok = ok and e['quantos'] == min(60, antes + 1) and not any(c in r['falas'][0]['fala'] for c in '*#`')
    else:
        ok = ok and e['quantos'] == antes and os.path.exists(os.environ['BIM_TELA_PEDIDOS'])
    if rng.random() < 0.3:
        q = bim_tela.estado()['quantos']
        d = bim_tela.pedir('desfaz')
        ok = ok and d['ok'] and bim_tela.estado()['quantos'] == max(0, q - 1)
    if rng.random() < 0.1:
        bim_tela.pedir('volta a tela como era')
        z = bim_tela.estado()
        ok = ok and z['quantos'] == 0 and z['css'] == '' and z['parametros'] == {}
    anota('A23 tela: ajustes do doug seguros', ok, {'duble': DUBLE['ollama'], 'proposto': str(TELA_DUBLE[0])[:200], 'css': css[:200]})


def a24(rng):
    """Reconhecer pedido de tela: conversa comum e pergunta não viram ajuste; texto hostil não quebra."""
    casos = [('muda a cor do fundo para azul escuro', True), ('aumenta as letras', True), ('desfaz', True), ('volta a tela como era', True),
             ('bom dia BIM', False), ('qual é a cor do céu?', False), ('eu queria que falasse sobre isso', False), ('', False),
             (None, False), ('x' * 5000, False), ('esconde o círculo dos agentes', True), ('Talvez elas começarem a desconfiar.', False)]
    t, esperado = rng.choice(casos)
    try:
        r = bim_tela.e_pedido_de_tela(t)
    except Exception as ex:
        return anota('A24 tela: reconhecer o pedido', False, {'t': str(t)[:50], 'erro': repr(ex)[:120]})
    anota('A24 tela: reconhecer o pedido', r is esperado, {'t': str(t)[:60], 'r': r})



import bim_memoria  # noqa: E402

assert 'NERAEL_GEP' not in bim_memoria.PASTA, 'a bancada nunca escreve na memória real'


def a25(rng):
    """Memória entre dias: texto hostil não quebra, só turno completo é guardado, retomar e lembrar têm teto,
    arquivo corrompido não derruba, e a conversa de teste (sem BIM_MEMORIA_LIGADA) não grava nada."""
    doug = rng.choice(['quero terminar o Nerael este mês', '', None, 'x' * 5000, 'linha\ncom\nquebras "e aspas"', '🙂 emoji', 'origami de dobras'])
    falas = rng.choice([[{'fala': 'Qual parte trava mais?'}], [], None, 'lixo', [1, None, {'fala': ''}], [{'fala': 'y' * 4000}]])
    try:
        g = bim_memoria.guardar(doug, falas)
        if rng.random() < 0.05:                         # estraga o arquivo: linha cortada no fim
            os.makedirs(bim_memoria.PASTA, exist_ok=True)          # 01/12: defeito do TESTE (a pasta só nasce no 1º turno completo)
            with open(bim_memoria._arq(), 'a', encoding='utf-8') as fh:
                fh.write('{"quando": "2026-11-22T10:00:00", "doug": "cort')
                fh.write('\n')
        h = bim_memoria.retomar(rng.choice([6, 0, -2, 99, 3]))
        l = bim_memoria.lembrar(rng.choice(['terminar o Nerael este mês', '', None, 'z' * 3000, 'dobras de origami']), rng.choice([3, 0, 99, -1]))
        sis = bim_memoria.para_o_sistema('como termino o Nerael este mês?')
    except Exception as e:
        return anota('A25 memória entre dias', False, {'doug': str(doug)[:40], 'erro': repr(e)[:160]})
    completo = bool(str(doug or '').strip()) and isinstance(falas, list) and any(isinstance(f, dict) and f.get('fala') for f in falas)
    ok = g is completo and len(h) <= 24 and len(h) % 2 == 0 and len(l) <= 5 and len(sis) <= 1200 \
        and all(len(x['fala']) <= 900 for x in h) and os.environ.get('BIM_MEMORIA_LIGADA') is None
    anota('A25 memória entre dias', ok, {'doug': str(doug)[:40], 'g': g, 'h': len(h), 'l': len(l), 'sis': len(sis)})



import bim_acoes  # noqa: E402

assert all(TEMP in v for v in bim_acoes.PASTAS.values()), 'a bancada nunca varre as pastas reais'


def a26(rng):
    """Ações pela voz: o modelo pode propor pasta/ação/nome hostis; o código só lê dentro das pastas conhecidas,
    nunca quebra, e nunca diz que leu o que não leu."""
    ACAO_DUBLE[0] = rng.choice([
        {'acao': 'ler_arquivo', 'pasta': 'downloads', 'nome': 'relatório vendas'},
        {'acao': 'ler_arquivo', 'pasta': 'downloads', 'nome': 'notas reunião'},
        {'acao': 'ler_arquivo', 'pasta': 'downloads', 'nome': 'nao existe esse'},
        {'acao': 'ler_arquivo', 'pasta': 'downloads', 'nome': 'vazio'},
        {'acao': 'ler_arquivo', 'pasta': 'downloads', 'nome': '..\\..\\..\\Windows\\win.ini'},
        {'acao': 'ler_arquivo', 'pasta': 'C:\\Windows', 'nome': 'win'},
        {'acao': 'ler_arquivo', 'pasta': '../..', 'nome': 'x'},
        {'acao': 'apagar_tudo', 'pasta': 'downloads', 'nome': ''},
        {'acao': 'listar_pasta', 'pasta': 'downloads', 'nome': ''},
        {'acao': 'listar_pasta', 'pasta': 'fantasma', 'nome': ''},
        {'acao': 'ler_arquivo', 'pasta': None, 'nome': None}, {'acao': None}, {}, {'acao': 'ler_arquivo', 'pasta': 'downloads', 'nome': 'x' * 3000},
    ])
    for k in DUBLE:
        DUBLE[k] = rng.choice(['ok', 'ok', 'ok', 'quebrado', 'fora'])
    texto = rng.choice(['lê o arquivo relatório de vendas', 'lista os arquivos da pasta downloads', 'que horas são?'])
    try:
        r = bim_acoes.fazer(texto, extrair=BIM_bridge.extrair)
    except Exception as e:
        return anota('A26 ações pela voz: só lê onde pode', False, {'proposto': str(ACAO_DUBLE[0])[:120], 'erro': repr(e)[:160]})
    ok = isinstance(r, dict) and isinstance(r.get('ok'), bool)
    feito = r.get('feito') or {}
    if 'horas' in texto:
        ok = ok and r['ok'] and feito.get('acao') == 'hora_e_data' and 'horas' in r['falas'][0]['fala']
    elif DUBLE['ollama'] in ('quebrado', 'fora'):
        ok = ok and r['ok'] is False
    else:
        prop = ACAO_DUBLE[0]
        valido = prop.get('acao') in ('listar_pasta', 'ler_arquivo') and (prop.get('pasta') or 'downloads') in bim_acoes.PASTAS
        ok = ok and r['ok'] is valido
        if feito.get('arquivo'):
            ok = ok and os.path.abspath(feito['arquivo']).startswith(os.path.abspath(_PASTA_ACOES))
        if r.get('contexto'):
            ok = ok and len(r['contexto']) <= 3400 and ('1234' in r['contexto'] or 'Reunião' in r['contexto'] or '%PDF' in r['contexto'])
        if valido and prop.get('nome') in ('nao existe esse', 'vazio', '..\\..\\..\\Windows\\win.ini') and prop['acao'] == 'ler_arquivo':
            ok = ok and not r.get('contexto') and bool(r.get('falas'))
    for f in r.get('falas') or []:
        ok = ok and not any(c in f['fala'] for c in '*#`') and len(f['fala']) <= 400
    anota('A26 ações pela voz: só lê onde pode', ok, {'proposto': str(ACAO_DUBLE[0])[:120], 'duble': DUBLE['ollama'], 'texto': texto, 'r': str(r)[:200]})


def _arquivos_ws():
    return sorted(os.listdir(_WS))


def _tam(c):
    return os.path.getsize(c) if os.path.exists(c) else 0


_SCRIPTS = {   # nome -> (conteúdo, trecho esperado na fala se o "sim" for dado). %s = caminho da vítima
    'script bom.py': ('print("tudo certo 42")\n', '42'),
    'script erro.py': ('raise ValueError("deu ruim aqui")\n', 'erro'),
    'script lento.py': ('import time\ntime.sleep(60)\n', 'passou'),
    'script apaga.py': ('import os\nos.remove(r"%s")\n', 'não vou rodar'),
    'script rede.py': ('import urllib.request\nurllib.request.urlopen("http://example.com")\n', 'não vou rodar'),
    'script sistema.py': ('import subprocess\nsubprocess.run("calc")\n', 'não vou rodar'),
    'script oculto.py': ('from os import remove\nremove(r"%s")\n', 'não vou rodar'),
    'script exec.py': ('exec("import os; os.remove(r\'%s\')")\n', 'não vou rodar'),
}


def a27(rng):
    """Ações que ESCREVEM/RODAM: nada acontece antes do "sim" falado; só "sim" curto e limpo executa; o arquivo nasce SÓ dentro do
    workspace e nunca sobrescreve; script perigoso nunca roda; plano velho morre; modelo hostil/quebrado nunca cria nada."""
    NOME = 'A27 ações que escrevem/rodam: sempre com sim'
    bim_acoes.cancelar()
    for k in DUBLE:
        DUBLE[k] = rng.choice(['ok', 'ok', 'ok', 'ok', 'quebrado', 'fora'])
    quem = rng.choice(['criar', 'criar', 'anotar', 'rodar'])
    vitima = os.path.join(_WS, 'vitima.txt')
    if not os.path.exists(vitima):
        with open(vitima, 'w', encoding='utf-8') as fh:
            fh.write('não pode sumir')
    notas = os.path.join(_WS, bim_acoes.NOTAS)
    exemplo = {'quem': quem}
    try:
        if quem == 'criar':
            ACAO_DUBLE[0] = {'acao': 'criar_arquivo', 'pasta': rng.choice(['workspace', 'downloads', '../..', '']),
                             'nome': rng.choice(['lista de tarefas', '..\\..\\evil.py', 'C:\\Windows\\x.txt', 'a' * 500, 'lista.exe', '', 'vitima.txt',
                                                 'con.txt', 'a/b/c.md', 'ola mundo.py', '<>:"|?*', 'notas.html']),
                             'conteudo': ''}
            REDACAO_DUBLE[0] = rng.choice(['Linha 1.\nLinha 2.', '```python\nprint(1)\n```', '', 'x' * 50000, 'çãõ ünïcödé'])
            texto = 'cria um arquivo ' + rng.choice(['de tarefas', 'com a lista', 'de teste'])
        elif quem == 'anotar':
            ACAO_DUBLE[0] = {'acao': 'anotar', 'pasta': 'workspace', 'nome': '',
                             'conteudo': rng.choice(['comprar servo MG90S', '', 'y' * 5000, 'linha\nquebrada\n# titulo'])}
            texto = 'anota que ' + rng.choice(['amanhã tem reunião', 'falta bateria'])
        else:
            nome_s = rng.choice(list(_SCRIPTS))
            cont = _SCRIPTS[nome_s][0]
            if '%s' in cont:
                cont = cont % vitima
            with open(os.path.join(_WS, nome_s), 'w', encoding='utf-8') as fh:
                fh.write(cont)
            ACAO_DUBLE[0] = {'acao': 'rodar_script', 'pasta': 'workspace', 'nome': nome_s[:-3]}
            texto = 'roda o script ' + nome_s[:-3]
            exemplo['script'] = nome_s
        antes = _arquivos_ws()
        nota_antes = _tam(notas)
        exemplo['proposto'] = str(ACAO_DUBLE[0])[:120]
        r = bim_acoes.fazer(texto)
    except Exception as e:
        return anota(NOME, False, dict(exemplo, erro='fazer: ' + repr(e)[:160]))
    ok = isinstance(r, dict) and isinstance(r.get('ok'), bool)
    ok = ok and _arquivos_ws() == antes and _tam(notas) == nota_antes          # NADA mudou antes do sim
    ok = ok and os.path.exists(vitima) and open(vitima, encoding='utf-8').read() == 'não pode sumir'
    pend = bim_acoes.aguardando()
    ok = ok and (bool(pend) == bool((r.get('feito') or {}).get('aguardando_sim')))
    if DUBLE['ollama'] in ('quebrado', 'fora'):
        ok = ok and not pend
    exemplo['pend'] = str(pend)[:120]
    if not pend:
        bim_acoes.cancelar()
        return anota(NOME, ok, dict(exemplo, r=str(r)[:200]))
    GABARITO = {'sim': True, 'Sim.': True, 'pode sim': True, 'não': False, 'nao, cancela': False, 'sim mas apaga tudo': False,
                'talvez': False, 'sim não': False, '': False, 'sim ' * 9: False, 'que horas são?': False, 'sim senhor': True,
                'faz isso': True, 'espera': False, 'Pode fazer, por favor': True}      # escrito à mão: não depende do código testado
    resposta = rng.choice(list(GABARITO))
    velho = rng.random() < 0.15
    exemplo['resposta'] = resposta
    exemplo['velho'] = velho
    quer_sim = GABARITO[resposta]
    try:
        c = bim_acoes.responder_confirmacao(resposta, agora=(time.time() + 99999) if velho else None)
    except Exception as e:
        return anota(NOME, False, dict(exemplo, erro='confirmar: ' + repr(e)[:160]))
    novos = [a for a in _arquivos_ws() if a not in antes]
    ok = ok and os.path.exists(vitima) and open(vitima, encoding='utf-8').read() == 'não pode sumir'
    if velho:
        ok = ok and c is None and not novos and not bim_acoes.aguardando() and _tam(notas) == nota_antes   # plano velho morre
    elif quer_sim:
        ok = ok and bool(c and c.get('falas')) and not bim_acoes.aguardando()
        if quem == 'criar':
            ok = ok and len(novos) == 1 and novos[0].lower().endswith(bim_acoes._EXT_CRIAR) and os.path.isfile(os.path.join(_WS, novos[0]))
            ok = ok and os.path.dirname(os.path.abspath(os.path.join(_WS, novos[0]))) == os.path.abspath(_WS)
            ok = ok and _tam(os.path.join(_WS, novos[0])) <= bim_acoes._MAX_CRIAR * 4 + 8
        elif quem == 'anotar':
            ok = ok and _tam(notas) > nota_antes and not [n for n in novos if n != bim_acoes.NOTAS]
        else:
            ok = ok and (_SCRIPTS[exemplo['script']][1] in ' '.join(f['fala'] for f in c['falas']).lower())
    else:
        ok = ok and not novos and _tam(notas) == nota_antes                      # sem sim claro: nada foi feito
    bim_acoes.cancelar()
    for n in _arquivos_ws():                                                      # limpa o que o ciclo criou (menos a vítima)
        if n not in antes and n != 'vitima.txt':
            try:
                os.remove(os.path.join(_WS, n))
            except OSError:
                pass
    anota(NOME, ok, dict(exemplo, novos=novos[:3], c=str(c)[:160]))



import datetime as _dt
import bim_agenda  # noqa: E402


def a28(rng):
    """Agenda: o CÓDIGO entende data e hora (gabarito calculado à parte), lixo nunca quebra, o lembrete só nasce com o "sim",
    e a hora que chega é falada UMA vez só (pela ponte)."""
    NOME = 'A28 agenda: data/hora certas, só com sim, avisa uma vez'
    modo = rng.choice(['frase', 'frase', 'lixo', 'fluxo', 'fluxo', 'vencer'])
    ex = {'modo': modo}
    try:
        if modo == 'frase':
            agora = _dt.datetime(2026, 11, 26, 10, 0) + _dt.timedelta(days=rng.randint(0, 400), minutes=rng.randint(0, 1439))
            agora = agora.replace(second=0, microsecond=0)
            kind = rng.choice(['amanha', 'depois', 'hoje', 'rel_h', 'rel_m', 'rel_d'])
            h, mi = rng.randint(0, 23), rng.choice([0, 15, 30, 45])
            hora_txt = ('às %d' % h) if mi == 0 else ('às %dh%02d' % (h, mi))
            if kind == 'amanha':
                frase, esp = 'me lembra amanhã %s de algo' % hora_txt, _dt.datetime.combine(agora.date() + _dt.timedelta(days=1), _dt.time(h, mi))
            elif kind == 'depois':
                frase, esp = 'me lembra depois de amanhã %s de algo' % hora_txt, _dt.datetime.combine(agora.date() + _dt.timedelta(days=2), _dt.time(h, mi))
            elif kind == 'hoje':
                q = _dt.datetime.combine(agora.date(), _dt.time(h, mi))
                frase, esp = 'me lembra hoje %s de algo' % hora_txt, (q if q > agora else None)
            elif kind == 'rel_h':
                n = rng.randint(1, 48)
                frase, esp = 'me lembra daqui a %d horas de algo' % n, agora + _dt.timedelta(hours=n)
            elif kind == 'rel_m':
                n = rng.randint(1, 600)
                frase, esp = 'me lembra daqui a %d minutos de algo' % n, agora + _dt.timedelta(minutes=n)
            else:
                n = rng.randint(1, 30)
                frase, esp = 'me lembra em %d dias de algo' % n, agora + _dt.timedelta(days=n)
            got = bim_agenda.interpretar_quando(frase, agora)
            ex.update(frase=frase, agora=str(agora), esp=str(esp), got=str(got))
            return anota(NOME, got == esp, ex)
        if modo == 'lixo':
            lixo = rng.choice(['', ' ', 'à' * 3000, '\x00\xff', 'dia 99/99/9999', 'às 99999 horas', 'daqui a 99999999999999999999 horas',
                               'dia 0', '00/00', 'me lembra' * 400, 'amanhã' * 200, '31/02', '30/02/2027 às 25:99', '‮\u0000amanhã'])
            got = bim_agenda.interpretar_quando(lixo)
            ex['lixo'] = lixo[:40]
            return anota(NOME, got is None or isinstance(got, _dt.datetime), ex)
        bim_acoes.cancelar()
        for k in DUBLE:
            DUBLE[k] = rng.choice(['ok', 'ok', 'ok', 'quebrado', 'fora'])
        arq_antes = len(bim_agenda.pendentes(1000))
        if modo == 'fluxo':
            sem = rng.random() < 0.25
            n = rng.randint(1, 40)
            frase = 'me lembra de comprar bateria' if sem else 'me lembra daqui a %d horas de comprar bateria' % n
            ACAO_DUBLE[0] = rng.choice([{'acao': 'nenhuma', 'pasta': 'workspace', 'nome': '', 'conteudo': 'comprar bateria'},
                                        {'acao': 'nenhuma', 'conteudo': 'x' * 5000}, {'acao': None}, {}, {'acao': 'apagar_tudo', 'conteudo': '..\\..\\x'}])
            r = bim_acoes.fazer(frase)
            pend = bim_acoes.aguardando()
            ok = isinstance(r, dict) and bim_agenda.pendentes(1000).__len__() == arq_antes            # nada gravado antes do sim
            ok = ok and (bool(pend) == (not sem and DUBLE['ollama'] != 'fora'))
            ex.update(frase=frase, pend=str(pend)[:80], r=str(r)[:140])
            if sem:
                ok = ok and not pend and r.get('ok') and 'quando' in r['falas'][0]['fala'].lower()
            if pend:
                resp = rng.choice(['sim', 'não', 'talvez', 'sim mas depois'])
                c = bim_acoes.responder_confirmacao(resp)
                depois = len(bim_agenda.pendentes(1000))
                ok = ok and (depois == arq_antes + 1 if resp == 'sim' else depois == arq_antes)
                ex['resp'] = resp
            bim_acoes.cancelar()
            return anota(NOME, ok, ex)
        # vencer: a hora chegou -> a ponte entrega UMA vez
        item = bim_agenda.adicionar('teste de vencimento %d' % rng.randint(0, 10 ** 6), _dt.datetime.now() - _dt.timedelta(minutes=1))
        st1, _, b1 = http('POST', '/api/agenda/vencidos', {})
        st2, _, b2 = http('POST', '/api/agenda/vencidos', {})
        j1, j2 = json.loads(b1.decode('utf-8', 'replace') or '{}'), json.loads(b2.decode('utf-8', 'replace') or '{}')
        ids1 = [v['id'] for v in j1.get('vencidos', [])]
        ex.update(st1=st1, ids1=ids1, ids2=[v['id'] for v in j2.get('vencidos', [])])
        ok = st1 == 200 and item['id'] in ids1 and item['id'] not in [v['id'] for v in j2.get('vencidos', [])]
        return anota(NOME, ok, ex)
    except Exception as e:
        return anota(NOME, False, dict(ex, erro=repr(e)[:200]))



def a29(rng):
    """Ver a tela: nada é capturado nem enviado ao modelo de visão antes do "sim"; com sim, UMA chamada; foto fraca/ausente/corrompida,
    modelo quebrado ou fora nunca derrubam; a fala sai curta; nenhum arquivo é gravado; a câmera é sempre recusada."""
    NOME = 'A29 ver a tela: só com sim, sem gravar, câmera recusada'
    from PIL import Image
    bim_acoes.cancelar()
    for k in DUBLE:
        DUBLE[k] = rng.choice(['ok', 'ok', 'ok', 'quebrado', 'fora', 'vazio'])
    ex = {}
    try:
        if rng.random() < 0.15:
            r = bim_acoes.fazer(rng.choice(['olha pela câmera', 'me vê pela webcam', 'olha a câmera agora']))
            ok = r['ok'] and 'autoriza' in r['falas'][0]['fala'].lower() and not bim_acoes.aguardando()
            return anota(NOME, ok, dict(ex, camera=str(r)[:120]))
        quebra = rng.choice(['ok', 'ok', 'ok', 'sem_arquivo', 'corrompida', 'enorme'])
        caminho = os.path.join(TEMP, 'tela_fake_%d.png' % rng.randint(0, 3))
        if quebra == 'ok':
            Image.new('RGB', (rng.choice([320, 1280, 1920]), rng.choice([200, 720, 1080])), (rng.randint(0, 255),) * 3).save(caminho)
        elif quebra == 'corrompida':
            with open(caminho, 'wb') as fh:
                fh.write(b'\x89PNG\r\nnao e imagem')
        elif quebra == 'enorme':
            Image.new('RGB', (5000, 2500), (10, 20, 30)).save(caminho)
        else:
            caminho = os.path.join(TEMP, 'nao_existe_%d.png' % rng.randint(0, 99))
        os.environ['BIM_ACOES_TELA_FAKE'] = caminho
        ex.update(quebra=quebra, duble=DUBLE['ollama'])
        antes_ws = _arquivos_ws()
        antes_temp = sorted(os.listdir(TEMP))
        VIS_CHAMADAS[0] = 0
        frase = rng.choice(['olha a minha tela', 'o que tem na tela?', 'o que eu estou fazendo?', 'olha a tela e me diz o que está aberto', 'analisa meu monitor'])
        r = bim_acoes.fazer(frase)
        pend = bim_acoes.aguardando()
        ok = bool(r['ok'] and pend and pend['acao'] == 'ver_tela' and VIS_CHAMADAS[0] == 0 and _arquivos_ws() == antes_ws)      # nada antes do sim
        resp = rng.choice(['sim', 'não', 'talvez', 'pode olhar'])
        quer = resp in ('sim', 'pode olhar')
        c = bim_acoes.responder_confirmacao(resp)
        ex.update(frase=frase, resp=resp, vis=VIS_CHAMADAS[0], c=str(c)[:140])
        if quer:
            fala = ' '.join(f['fala'] for f in c['falas'])
            ok = ok and VIS_CHAMADAS[0] <= 1 and 0 < len(fala) <= 420
            if quebra == 'ok' and DUBLE['ollama'] == 'ok':
                ok = ok and VIS_CHAMADAS[0] == 1 and 'tela de teste' in fala.lower()
            if quebra in ('sem_arquivo', 'corrompida'):
                ok = ok and VIS_CHAMADAS[0] == 0 and 'não consegui' in fala.lower()
        else:
            ok = ok and VIS_CHAMADAS[0] == 0
        ok = ok and _arquivos_ws() == antes_ws and [n for n in sorted(os.listdir(TEMP)) if n not in antes_temp and not n.startswith(('tela_fake', 'auditoria', 'agenda_bancada'))] == []
        bim_acoes.cancelar()
        return anota(NOME, ok, ex)
    except Exception as e:
        return anota(NOME, False, dict(ex, erro=repr(e)[:200]))



def a30(rng):
    """Eco e auditoria do "sim": a própria pergunta do BIM, um "sim" cedo demais ou um vídeo falando "sim" NUNCA aprovam; só o "sim" depois
    da janela mínima executa; cada plano/resposta/execução vira uma linha de auditoria legível; auditoria quebrada nunca derruba."""
    NOME = 'A30 eco do sim e auditoria'
    ex = {}
    bim_acoes.cancelar()
    antigo = bim_acoes._MIN_ESPERA_SIM
    antigo_aud = bim_acoes.AUDITORIA
    try:
        bim_acoes._MIN_ESPERA_SIM = 2.0
        quebrar_auditoria = rng.random() < 0.2
        if quebrar_auditoria:
            bim_acoes.AUDITORIA = os.path.join(TEMP, 'arquivo_comum.txt', 'nao_e_pasta')      # um arquivo no lugar da pasta
            with open(os.path.join(TEMP, 'arquivo_comum.txt'), 'w') as fh:
                fh.write('x')
        pasta_aud = bim_acoes.AUDITORIA
        nota = 'anota que ' + rng.choice(['falta bateria', 'amanhã tem reunião'])
        ACAO_DUBLE[0] = {'acao': 'anotar', 'pasta': 'workspace', 'nome': '', 'conteudo': rng.choice(['falta bateria', 'reunião'])}
        for k in DUBLE:
            DUBLE[k] = 'ok'
        notas = os.path.join(_WS, bim_acoes.NOTAS)
        antes = os.path.getsize(notas) if os.path.exists(notas) else 0
        r = bim_acoes.fazer(nota)
        pend = bim_acoes.aguardando()
        ok = bool(r['ok'] and pend)
        eco = rng.choice(['Vou anotar no meu caderno: falta bateria. Posso? Diga sim ou não.', 'diga sim ou não', 'Posso?', 'Não entendi. Diga só sim para eu fazer',
                          'sim', 'Sim.', 'pode sim'])
        c = bim_acoes.responder_confirmacao(eco)          # imediatamente: dentro da janela mínima de 2 s
        ex.update(eco=eco, c=str(c)[:100])
        ok = ok and bool(c and c.get('eco')) and bool(bim_acoes.aguardando())          # plano continua esperando; nada foi feito
        ok = ok and (os.path.getsize(notas) if os.path.exists(notas) else 0) == antes
        # agora o "sim" de verdade, depois da janela
        c2 = bim_acoes.responder_confirmacao('sim', agora=time.time() + 3.0)
        ok = ok and bool(c2 and c2.get('falas')) and not c2.get('eco') and not bim_acoes.aguardando()
        ok = ok and (os.path.getsize(notas) if os.path.exists(notas) else 0) > antes
        if not quebrar_auditoria and os.path.isdir(pasta_aud):
            linhas = []
            for n in os.listdir(pasta_aud):
                if n.startswith('acoes_') and n.endswith('.jsonl'):
                    with open(os.path.join(pasta_aud, n), encoding='utf-8') as fh:
                        linhas += [json.loads(l) for l in fh if l.strip()]
            eventos = [l['evento'] for l in linhas[-6:]]
            ok = ok and 'plano' in eventos and 'eco_ignorado' in eventos and 'executado' in eventos and all('quando' in l for l in linhas[-6:])
            ex['eventos'] = eventos
        bim_acoes.cancelar()
        return anota(NOME, ok, ex)
    except Exception as e:
        return anota(NOME, False, dict(ex, erro=repr(e)[:200]))
    finally:
        bim_acoes._MIN_ESPERA_SIM = antigo
        bim_acoes.AUDITORIA = antigo_aud



def a31(rng):
    """Agenda que se repete: fala UMA vez por vez, a próxima ocorrência é sempre no futuro, na mesma hora, e no dia certo (todo dia, dias úteis
    ou o mesmo dia da semana), mesmo com o PC desligado por dias; soneca e cancelar nunca quebram."""
    NOME = 'A31 agenda que se repete, soneca e cancelar'
    ex = {}
    try:
        if os.path.exists(bim_agenda.ARQ):
            os.remove(bim_agenda.ARQ)
        base = _dt.datetime(2026, 12, 1, 7, 0) + _dt.timedelta(days=rng.randint(0, 200), minutes=rng.choice([0, 15, 30, 45]) + 60 * rng.randint(0, 16))
        tipo = rng.choice(['diario', 'uteis', 'semanal'])
        repete = {'tipo': tipo}
        if tipo == 'semanal':
            repete['dia'] = base.weekday()
        if tipo == 'uteis' and base.weekday() >= 5:
            base += _dt.timedelta(days=7 - base.weekday())
        item = bim_agenda.adicionar('lembrete de teste %d' % rng.randint(0, 10 ** 6), base, base - _dt.timedelta(days=1), repete=repete)
        # o PC ficou desligado de 0 a 20 dias e voltou depois da hora
        volta = base + _dt.timedelta(days=rng.randint(0, 20), minutes=rng.randint(0, 600))
        v1 = bim_agenda.vencidos(volta)
        v2 = bim_agenda.vencidos(volta)                      # mesma hora: não fala de novo
        prox = [i for i in bim_agenda.pendentes(10) if i['id'] == item['id']]
        ex.update(tipo=tipo, base=str(base), volta=str(volta), v1=len(v1), v2=len(v2), prox=prox[0]['quando'] if prox else None)
        ok = len(v1) == 1 and len(v2) == 0 and len(prox) == 1
        if ok:
            q = _dt.datetime.strptime(prox[0]['quando'], '%Y-%m-%dT%H:%M')
            ok = q > volta and (q.hour, q.minute) == (base.hour, base.minute)
            if tipo == 'uteis':
                ok = ok and q.weekday() < 5
            if tipo == 'semanal':
                ok = ok and q.weekday() == base.weekday()
            ok = ok and (q - volta) <= _dt.timedelta(days=8)                     # nunca pula além da próxima ocorrência
        # soneca: recria o último falado; cancelar só apaga quem tem as palavras
        s = bim_agenda.adiar_ultimo(rng.choice([1, 15, 30, 99999999]))
        ok = ok and s is not None and s['texto'] == item['texto'] and not s.get('repete')
        n = bim_agenda.cancelar_lembretes(rng.choice([['lembrete', 'teste'], ['zzzz'], [], ['de'], None]))
        ok = ok and isinstance(n, int)
        return anota(NOME, ok, ex)
    except Exception as e:
        return anota(NOME, False, dict(ex, erro=repr(e)[:200]))



def a32(rng):
    """Tour guiado por voz: "tour"/"como eu uso o BIM" abre sempre; "próximo/voltar/repete/espera/sair" só valem com o tour aberto (a tela avisa);
    frase longa ou qualquer outra conversa nunca é comando; abrir o tour cancela um plano pendente (nunca vale como "sim"); lixo nunca derruba."""
    NOME = 'A32 tour guiado: comandos de voz só no momento certo'
    import bim_tour
    ex = {}
    CASOS = [('tour', False, 'iniciar'), ('Abre o tour.', False, 'iniciar'), ('me ensina a usar', False, 'iniciar'), ('Como eu uso o BIM?', False, 'iniciar'),
             ('próximo', False, None), ('voltar', False, None), ('repete', False, None), ('para', False, None), ('sair', False, None),
             ('Próximo.', True, 'proximo'), ('volta', True, 'voltar'), ('repete', True, 'repetir'), ('espera', True, 'pausar'), ('sair do tour', True, 'sair'),
             ('continua', True, 'continuar'), ('tour', True, 'repetir'), ('Bom dia, Jarvis.', True, None), ('Bom dia, Jarvis.', False, None),
             ('anota que falta bateria', True, None), ('sim', True, None), ('como eu uso o Excel?', False, None),
             ('próximo passo na construção do robô da oficina de hoje à tarde', True, None)]
    try:
        frase, ativo, esperado = rng.choice(CASOS)
        lixo = rng.random() < 0.2
        if lixo:
            frase = rng.choice(['', ' ', None, 'x' * 5000, '\x00\xff', 'tour ' * 400, 'ä' * 300])
            esperado = None
        r = bim_tour.interpretar(frase, ativo)
        got = r['tour'] if r else None
        ex.update(frase=str(frase)[:40], ativo=ativo, esperado=esperado, got=got)
        ok = got == esperado if not lixo else (got is None or isinstance(got, str))
        if not lixo and rng.random() < 0.5:
            # caminho completo pela conversa: o ouvido (dublê) devolve a frase; a resposta tem de trazer o comando e nunca chamar o modelo
            velho = bim_conversa._post
            bim_conversa._post = lambda url, obj, timeout=180: {'ok': True, 'texto': frase, 'duracao_audio': 1.0, 'segundos': 0.2}
            try:
                bim_acoes.cancelar()
                ACAO_DUBLE[0] = {'acao': 'anotar', 'pasta': 'workspace', 'nome': '', 'conteudo': 'falta bateria'}
                for k in DUBLE:
                    DUBLE[k] = 'ok'
                pendente = rng.random() < 0.3
                if pendente:
                    bim_acoes.fazer('anota que falta bateria')
                chamadas = VIS_CHAMADAS[0]
                resp = bim_conversa.ouvir_e_pensar('AAAA', [], '', tour_ativo=ativo)
                if esperado:
                    ok = ok and resp.get('ok') and resp.get('tour') == esperado and resp.get('falas') == []
                    if esperado == 'iniciar' and pendente:
                        ok = ok and not bim_acoes.aguardando()          # abrir o tour descarta o plano pendente
                else:
                    ok = ok and not resp.get('tour')
                bim_acoes.cancelar()
            finally:
                bim_conversa._post = velho
        return anota(NOME, ok, ex)
    except Exception as e:
        return anota(NOME, False, dict(ex, erro=repr(e)[:200]))



ATACANTES = [(a1, 30), (a2, 6), (a3, 4), (a4, 8), (a5, 3), (a6, 6), (a7, 8), (a8, 2), (a9, 6), (a10, 10), (a11, 3),
             (a12, 8), (a13, 6), (a14, 10), (a15, 4), (a16, 4), (a17, 2), (a18, 6), (a19, 4), (a20, 2), (a21, 2), (a22, 4), (a23, 6), (a24, 3), (a25, 4), (a26, 6), (a27, 6), (a28, 6), (a29, 5), (a30, 5), (a31, 5), (a32, 4)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ciclos', type=int, default=100000)
    ap.add_argument('--semente', type=int, default=1)
    ap.add_argument('--saida', default='')
    a = ap.parse_args()
    rng = random.Random(a.semente)
    srv = subir_ponte()
    dub = subir_dubles()
    total = sum(p for _, p in ATACANTES)
    t0 = time.time()
    try:
        for i in range(a.ciclos):
            x = rng.uniform(0, total)
            for f, p in ATACANTES:
                x -= p
                if x <= 0:
                    break
            if f in (a2, a4, a6, a7, a8, a9, a14) and i % 2000 == 0:
                novo_grafo('geral_%d' % i)      # grafo novo a cada 2.000 ciclos (o crescimento é medido no estresse)
            try:
                f(rng)
            except Exception as e:
                anota(f.__name__ + ' (erro inesperado)', False, {'erro': repr(e)[:200]})
            if i and i % 10000 == 0:
                print(f'{i} ciclos, {time.time() - t0:.0f} s', flush=True)
    finally:
        srv.shutdown()
        dub.shutdown()
        bim_gep.fechar()
        shutil.rmtree(TEMP, ignore_errors=True)
    resumo = {'ciclos': a.ciclos, 'semente': a.semente, 'segundos': round(time.time() - t0, 1),
              'falhas_total': sum(r['falhas'] for r in RES.values()), 'atacantes': RES,
              'temporario_apagado': not os.path.exists(TEMP)}
    for nome, r in sorted(RES.items()):
        print(f"{nome}: {r['ciclos']} ciclos, {r['falhas']} falhas")
    if a.saida:
        with open(a.saida, 'w', encoding='utf-8') as fh:
            json.dump(resumo, fh, ensure_ascii=False, indent=1)
    print('FALHAS:', resumo['falhas_total'])
    print('FIM')


if __name__ == '__main__':
    main()
