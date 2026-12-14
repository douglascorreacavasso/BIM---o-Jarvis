# -*- coding: utf-8 -*-
"""Estresse do BIM: 200 cenários diferentes forçando o que pode quebrar (Claude, 16/11/2026, padrão do doug).

Cada cenário tem gabarito (o que é aceitável) e é medido. Tudo em pasta TEMPORÁRIA; o grafo real
E:\\NERAEL_GEP\\bim.gep.sqlite nunca é tocado; portas de teste livres (nunca 8470/8471/8479). Um processo de cada vez
(o programa BIM de teste sobe e desce sozinho), RAM medida no fim de cada grupo.

Grupos (20 cenários cada, 10 grupos = 200):
 G1 volume de pedidos no grafo (100 a 20.000 turnos)       G6 longas sequências de "tá errado"/"perfeito"
 G2 muitos fios ao mesmo tempo na ponte (20 a 200)          G7 nomes de arquivo perigosos nas respostas
 G3 corpos enormes e lixo na ponte (1 KB a 20 MB)           G8 grafo grande para a tela (até 60 mil nós)
 G4 disco: E: faltando, arquivo só leitura, arquivo travado G9 outra página tentando usar a ponte (sem CORS)
 G5 abrir e fechar o programa BIM (portas, órfãos)          G10 misto: tudo junto com o relógio correndo
Uso: python -X utf8 estresse_200.py [--saida <json>]   Termina com FIM.
"""
import argparse
import json
import math
import os
import random
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
BAT = os.path.join(RAIZ, 'bat')
PY = sys.executable
TEMP = tempfile.mkdtemp(prefix='bim_estresse_')
os.environ['BIM_GEP'] = os.path.join(TEMP, 'e.gep.sqlite')
os.environ['BIM_GEP_RESPOSTAS'] = os.path.join(TEMP, 'respostas')
sys.path.insert(0, BAT)
import bim_gep  # noqa: E402
import BIM_bridge  # noqa: E402
import psutil  # noqa: E402

assert 'NERAEL_GEP' not in bim_gep.CAMINHO_PADRAO
CEN = []


def cenario(grupo, nome, ok, medida=None):
    CEN.append({'grupo': grupo, 'nome': nome, 'ok': bool(ok), 'medida': medida})
    print(('ok    ' if ok else 'FALHOU') + f' {grupo} {nome} {json.dumps(medida, ensure_ascii=False)[:160] if medida is not None else ""}', flush=True)


def grafo_novo(nome):
    bim_gep.fechar()
    bim_gep.CAMINHO_PADRAO = os.path.join(TEMP, nome + '.gep.sqlite')
    bim_gep._ultimo_ep = None


def livre(par=False):
    for _ in range(200):
        s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close()
        if p in (8470, 8471, 8479) or (par and p + 1 in (8470, 8471, 8479)):
            continue
        if par:
            try:
                s2 = socket.socket(); s2.bind(('127.0.0.1', p + 1)); s2.close()
            except OSError:
                continue
        return p
    raise OSError('sem porta')


PORTA = None


def ponte():
    global PORTA
    from http.server import ThreadingHTTPServer
    PORTA = livre()
    srv = ThreadingHTTPServer(('127.0.0.1', PORTA), BIM_bridge.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


_CON = threading.local()


def http(metodo, rota, corpo=None, cab=None, cru=None, porta=None, timeout=60):
    """Como a tela do BIM faz: uma conexão aberta por fio, reaproveitada entre pedidos (16/11: a versão que abria uma
    conexão nova por pedido esgotava as portas temporárias do Windows no grupo G10 — erro do teste, não da ponte)."""
    import http.client
    dados = cru if cru is not None else (json.dumps(corpo).encode() if corpo is not None else None)
    h = {'Content-Type': 'application/json'}
    h.update(cab or {})
    p = porta or PORTA
    for tentativa in (1, 2):
        con = getattr(_CON, 'c%d' % p, None)
        if con is None:
            con = http.client.HTTPConnection('127.0.0.1', p, timeout=timeout)
            setattr(_CON, 'c%d' % p, con)
        try:
            con.timeout = timeout
            con.request(metodo, rota, body=dados, headers=h)
            r = con.getresponse()
            corpo_r = r.read()
            if r.getheader('Connection', '').lower() == 'close' or r.version == 10:
                con.close(); setattr(_CON, 'c%d' % p, None)
            return r.status, dict(r.getheaders()), corpo_r
        except (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError, BrokenPipeError, http.client.CannotSendRequest,
                http.client.ResponseNotReady):
            con.close(); setattr(_CON, 'c%d' % p, None)
            if tentativa == 2:
                raise


def vivo():
    try:
        return http('GET', '/api/ping', timeout=10)[0] == 200
    except Exception:
        return False


# ------------------------------------------------------------------ G1 volume
def g1(rng):
    for i, n in enumerate([100, 200, 300, 500, 800, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000,
                           12000, 14000, 17000, 20000]):
        grafo_novo(f'g1_{i}')
        t0 = time.time()
        for k in range(n):
            ep = bim_gep.turno(f'pedido {k % 97} sobre {rng.choice(["planilha", "jogo", "vídeo", "foto", "nerael"])} item{k % 400}',
                               rota=rng.choice(['conversa', 'especialista']), especialista=rng.choice(['', 'excel', 'python']),
                               ferramentas=['conversa'], resposta='' if k % 10 else 'resposta %d' % k).get('ep')
            if k % 7 == 0:
                bim_gep.feedback(ep, rng.choice([0.15, 0.9]), 'x')
        dt = time.time() - t0
        st = bim_gep.stats()
        t1 = time.time(); g = bim_gep.grafo(220); dg = time.time() - t1
        tam = os.path.getsize(bim_gep.CAMINHO_PADRAO) / 2 ** 20
        cenario('G1', f'{n} pedidos', st['episodios'] == n and dg < 1.0 and dt / n < 0.05,
                {'ms_por_pedido': round(1000 * dt / n, 2), 'grafo_s': round(dg, 3), 'MB': round(tam, 1), 'nos': st['nos']})


# ------------------------------------------------------------------ G2 concorrência
def g2(rng):
    grafo_novo('g2')
    for n in range(20, 220, 10):
        erros = []

        def trab(i):
            try:
                r = [lambda: http('POST', '/api/gep/turno', {'texto': f'fio {i} pedido', 'resposta': 'r'}),
                     lambda: http('POST', '/api/gep/feedback_texto', {'texto': rng.choice(['tá errado', 'perfeito', 'oi'])}),
                     lambda: http('GET', '/api/gep/grafo?limite=220'),
                     lambda: http('GET', '/api/gep/stats'),
                     lambda: http('POST', '/api/gep/sugerir', {'texto': 'planilha'})][i % 5]()
                if r[0] != 200:
                    erros.append(r[0])
            except Exception as e:
                erros.append(repr(e)[:80])
        t0 = time.time()
        fios = [threading.Thread(target=trab, args=(i,)) for i in range(n)]
        [f.start() for f in fios]; [f.join() for f in fios]
        cenario('G2', f'{n} fios juntos', not erros and vivo(), {'s': round(time.time() - t0, 2), 'erros': erros[:3]})


# ------------------------------------------------------------------ G3 corpos enormes e lixo
def g3(rng):
    tamanhos = [1 << 10, 64 << 10, 1 << 20, 5 << 20, 20 << 20]
    rotas = ['/api/gep/turno', '/api/gep/feedback_texto', '/api/gep/sugerir', '/api/gep/feedback']
    i = 0
    for t in tamanhos:
        for r in rotas:
            corpo = json.dumps({'texto': 'á' * (t // 2), 'resposta': 'b' * (t // 4), 'nota': 0.5}).encode()
            proc = psutil.Process()
            m0 = proc.memory_info().rss
            try:
                st, _, resp = http('POST', r, cru=corpo, timeout=120)
            except Exception as e:
                st, resp = 'exc', repr(e)[:60].encode()
            m1 = proc.memory_info().rss
            cenario('G3', f'{r} com {t >> 10} KB', vivo() and st != 'exc' and (st < 500),
                    {'status': st, 'RAM_MB_a_mais': round((m1 - m0) / 2 ** 20, 1)})
            i += 1


# ------------------------------------------------------------------ G4 disco
def g4(rng):
    casos = []
    for i in range(20):
        casos.append(['sem_disco', 'so_leitura', 'travado', 'pasta_respostas_e_arquivo'][i % 4])
    for i, c in enumerate(casos):
        bim_gep.fechar()
        if c == 'sem_disco':
            bim_gep.CAMINHO_PADRAO = r'Z:\NAO_EXISTE\x%d.gep.sqlite' % i
            try:
                r = bim_gep.turno('pedido sem disco')
                ok = r.get('ok') is False
            except Exception as e:
                ok, r = False, repr(e)[:100]
            bim_gep._gep = None
            cenario('G4', f'{i} disco faltando (Z:)', ok, str(r)[:120])
        elif c == 'so_leitura':
            cam = os.path.join(TEMP, 'ro_%d.gep.sqlite' % i)
            bim_gep.CAMINHO_PADRAO = cam; bim_gep.turno('cria'); bim_gep.fechar()
            os.chmod(cam, 0o444)
            try:
                r = bim_gep.turno('pedido em arquivo só leitura')
                ok = r.get('ok') is False
            except Exception as e:
                ok, r = False, repr(e)[:100]
            bim_gep._gep = None
            os.chmod(cam, 0o666)
            cenario('G4', f'{i} grafo só leitura', ok, str(r)[:120])
        elif c == 'travado':
            cam = os.path.join(TEMP, 'tr_%d.gep.sqlite' % i)
            bim_gep.CAMINHO_PADRAO = cam; bim_gep.turno('cria'); bim_gep.fechar()
            outro = sqlite3.connect(cam, timeout=0.1); outro.execute('BEGIN EXCLUSIVE')
            t0 = time.time()
            try:
                r = bim_gep.turno('pedido com grafo travado por outro')
                ok = r.get('ok') is False and time.time() - t0 < 30
            except Exception as e:
                ok, r = False, repr(e)[:100]
            outro.rollback(); outro.close(); bim_gep.fechar()
            cenario('G4', f'{i} grafo travado por outro programa', ok, {'s': round(time.time() - t0, 1), 'r': str(r)[:100]})
        else:
            bim_gep.CAMINHO_PADRAO = os.path.join(TEMP, 'rp_%d.gep.sqlite' % i)
            antigo = bim_gep.PASTA_RESPOSTAS
            bim_gep.PASTA_RESPOSTAS = os.path.join(TEMP, 'arquivo_no_lugar_da_pasta_%d' % i)
            open(bim_gep.PASTA_RESPOSTAS, 'w').close()
            try:
                r = bim_gep.turno('pedido com a pasta de respostas quebrada', resposta='resposta')
                ok = r.get('ok') is not None
            except Exception as e:
                ok, r = False, repr(e)[:100]
            bim_gep.PASTA_RESPOSTAS = antigo
            cenario('G4', f'{i} pasta de respostas inválida', ok, str(r)[:120])
    grafo_novo('g4_fim')


# ------------------------------------------------------------------ G5 abrir e fechar o programa
def g5(rng):
    prog = os.path.join(RAIZ, 'app', 'bim_programa.py')
    for i in range(20):
        tela = livre(par=True)
        env = dict(os.environ, BIM_SEM_JANELA='1', BIM_PORTA_SITE=str(tela), BIM_PORTA_PONTE=str(tela + 1),
                   BIM_GEP=os.path.join(TEMP, 'g5_%d.gep.sqlite' % i))
        t0 = time.time()
        p = subprocess.Popen([PY, '-X', 'utf8', prog], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subiu = False
        for _ in range(60):
            try:
                if http('GET', '/api/ping', porta=tela + 1, timeout=2)[0] == 200:
                    subiu = True; break
            except Exception:
                time.sleep(0.25)
        t_subir = time.time() - t0
        tela_ok = subiu and http('GET', '/bim_hud.html', porta=tela, cru=None)[0] == 200
        if i % 4 == 3 and subiu:      # segunda cópia com o BIM aberto: não pode subir outro servidor
            env2 = dict(env); env2.pop('BIM_PORTA_SITE')
            p2 = subprocess.run([PY, '-X', 'utf8', prog], env=env2, timeout=60, capture_output=True)
            tela_ok = tela_ok and p2.returncode == 0
        if subiu:
            http('POST', '/api/programa/sair', {}, porta=tela + 1)
        try:
            p.wait(30); fechou = True
        except subprocess.TimeoutExpired:
            p.kill(); fechou = False
        cenario('G5', f'{i} abrir e fechar o programa', subiu and tela_ok and fechou,
                {'subir_s': round(t_subir, 2), 'fechou': fechou})


# ------------------------------------------------------------------ G6 sequências de correção
def g6(rng):
    for i in range(20):
        grafo_novo(f'g6_{i}')
        n = 50 * (i + 1)
        for k in range(n):
            ep = bim_gep.turno('faz a planilha do mês ' + str(k % 5), rota='especialista', especialista=rng.choice(['excel', 'word'])).get('ep')
            for _ in range(rng.choice([1, 1, 2, 3])):           # avaliar de novo o mesmo pedido (mudar de ideia) também
                bim_gep.feedback(ep, rng.choice([0.0, 0.15, 0.5, 0.9, 1.0]), 'nota')
        c = bim_gep.abrir().con
        ruins = c.execute('SELECT COUNT(*) FROM gep_arestas WHERE peso < 0 OR peso != peso OR energia != energia OR abs(peso) > 1e6').fetchone()[0]
        arestas = c.execute('SELECT COUNT(*) FROM gep_arestas').fetchone()[0]
        cenario('G6', f'{n} notas seguidas', ruins == 0 and arestas > 0, {'arestas': arestas, 'pesos_ruins': ruins})


# ------------------------------------------------------------------ G7 nomes perigosos
def g7(rng):
    nomes = ['CON', 'AUX', 'NUL', 'PRN', 'COM1', 'LPT1', '..', '...', '../../x', 'C:\\x', 'a:b', '*?<>|', '🙂🙂',
             ' ', 'x' * 300, 'ção', '\u202e reverso', 'con.txt', 'nome com espaço', '\t']
    grafo_novo('g7')
    for n in nomes:
        try:
            r = bim_gep.turno(n + ' pedido', resposta='conteúdo de ' + n)
            a = r.get('resposta_arquivo') or ''
            dentro = os.path.abspath(a).startswith(os.path.abspath(bim_gep.PASTA_RESPOSTAS)) and os.path.isfile(a)
            ok = r['ok'] and dentro and 'conteúdo' in open(a, encoding='utf-8').read()
        except Exception as e:
            ok, a = False, repr(e)[:100]
        cenario('G7', f'resposta com nome {n[:20]!r}', ok, a[-60:] if isinstance(a, str) else a)


# ------------------------------------------------------------------ G8 grafo grande
def g8(rng):
    grafo_novo('g8')
    g = bim_gep.abrir()
    feitos = 0
    for alvo in range(3000, 63000, 3000):
        with g.lote():
            for k in range(feitos, alvo):
                a = g.no('p_x%d' % k, 'x%d' % k, tipo='palavra', camada='pedidos')
                b = g.no('p_y%d' % (k % 500), 'y%d' % (k % 500), tipo='palavra', camada='pedidos')
                g.aresta(a, b, 'coativacao', 0.1)
        feitos = alvo
        t0 = time.time(); r = bim_gep.grafo(220); d220 = time.time() - t0
        t0 = time.time(); bim_gep.grafo(1000); d1000 = time.time() - t0
        cenario('G8', f'grafo com {alvo} nós', d220 < 0.5 and len(r['nos']) <= 220, {'s_220': round(d220, 3), 's_1000': round(d1000, 3)})


# ------------------------------------------------------------------ G9 outra página tentando usar a ponte
def g9(rng):
    grafo_novo('g9')
    tentativas = []
    for origem in ['http://evil.com', 'http://localhost:9999', 'null', 'http://127.0.0.1.nip.io:8470']:
        for tipo in ['text/plain', 'application/x-www-form-urlencoded', 'multipart/form-data; boundary=x', 'application/json', '']:
            tentativas.append((origem, tipo))
    for origem, tipo in tentativas[:20]:
        antes = bim_gep.stats()['episodios']
        cab = {'Origin': origem, 'Content-Type': tipo} if tipo else {'Origin': origem}
        st, _, r = http('POST', '/api/gep/turno', cru=json.dumps({'texto': 'ataque de outra página'}).encode(), cab=cab)
        depois = bim_gep.stats()['episodios']
        cenario('G9', f'POST {tipo or "sem tipo"} vindo de {origem}', depois == antes, {'status': st, 'gravou': depois - antes})


# ------------------------------------------------------------------ G10 misto
def g10(rng):
    grafo_novo('g10')
    for i in range(20):
        parar = time.time() + 3
        erros = []

        def bate(tipo):
            while time.time() < parar:
                try:
                    if tipo == 0:
                        st = http('POST', '/api/gep/turno', {'texto': 'misto ' + str(rng.random()), 'resposta': 'r' * rng.randint(0, 5000)})[0]
                    elif tipo == 1:
                        st = http('POST', '/api/gep/feedback_texto', {'texto': rng.choice(['tá errado', 'perfeito', 'não está errado'])})[0]
                    elif tipo == 2:
                        st = http('GET', '/api/gep/grafo?limite=%d' % rng.choice([50, 220, 999]))[0]
                    else:
                        st = http('POST', '/api/gep/turno', cru=os.urandom(rng.randint(1, 3000)))[0]
                    if st >= 500:
                        erros.append(st)
                except Exception as e:
                    erros.append(repr(e)[:60])
        fios = [threading.Thread(target=bate, args=(k % 4,)) for k in range(4 + i)]
        [f.start() for f in fios]; [f.join() for f in fios]
        cenario('G10', f'misto com {4 + i} fios por 3 s', not erros and vivo(), {'erros': erros[:3]})


GRUPOS = [g1, g2, g3, g4, g5, g6, g7, g8, g9, g10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--saida', default='')
    ap.add_argument('--grupos', default='')
    a = ap.parse_args()
    rng = random.Random(7)
    srv = ponte()
    t0 = time.time()
    try:
        for g in GRUPOS:
            if a.grupos and g.__name__ not in a.grupos.split(','):
                continue
            try:
                g(rng)
            except Exception as e:
                cenario(g.__name__.upper(), 'grupo caiu', False, repr(e)[:200])
            print(f'-- {g.__name__} RAM deste processo: {psutil.Process().memory_info().rss / 2 ** 20:.0f} MB', flush=True)
    finally:
        srv.shutdown()
        bim_gep.fechar()
        shutil.rmtree(TEMP, ignore_errors=True)
    falhas = [c for c in CEN if not c['ok']]
    res = {'cenarios': len(CEN), 'falhas': len(falhas), 'segundos': round(time.time() - t0, 1),
           'lista': CEN, 'temporario_apagado': not os.path.exists(TEMP)}
    if a.saida:
        with open(a.saida, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    print(f'CENÁRIOS: {len(CEN)}  FALHAS: {len(falhas)}')
    print('FIM')


if __name__ == '__main__':
    main()
