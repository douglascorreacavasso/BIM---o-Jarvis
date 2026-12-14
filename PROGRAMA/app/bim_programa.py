# -*- coding: utf-8 -*-
"""bim_programa.py — abre o BIM como PROGRAMA do Windows, em tela cheia (BIM V3.2, Claude, 16/11/2026).

Pedido do doug (16/11): "o BIM antigo era um site; tem que virar um programa", aberto em tela inteira como uma
execução do Windows, no formato do vídeo 488.

Como funciona:
- um processo só (pythonw, sem janela preta): o servidor da tela (porta 8470) e a ponte (porta 8471, com o grafo
  GEP, a memória e a leitura de arquivos) rodam aqui dentro, em fios;
- a janela é o motor de desenho do próprio Windows (Edge/WebView2) em MODO APLICATIVO e TELA CHEIA: sem barra de
  endereço, sem abas, com perfil próprio (%LOCALAPPDATA%\\BIM\\perfil_janela). Nada de navegador aberto;
  (o pywebview do HIPNO·LAB não está no Python do projeto; instalar exige o seu aval, então uso o modo aplicativo,
  que é o mesmo motor de desenho)
- fechar a janela (Alt+F4 ou o botão ⏻ da tela) desliga os servidores e encerra o processo;
- abrir de novo com o BIM já aberto só traz a janela, não sobe outro servidor;
- o Ollama é ligado se estiver parado (e fica ligado: outros programas do doug também usam).
Uso: pythonw.exe bim_programa.py   (atalho "BIM" na Área de Trabalho)
Variáveis: BIM_SEM_JANELA=1 (só servidores, para testes), BIM_PORTA_SITE / BIM_PORTA_PONTE.
"""
import os as _os_mem
_os_mem.environ.setdefault('BIM_MEMORIA_LIGADA', '1')   # 18/11: só o programa de verdade lembra entre dias (bim_memoria.py)
import functools
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DADOS = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'BIM')
os.makedirs(DADOS, exist_ok=True)
if sys.stdout is None or os.path.basename(sys.executable).lower() == 'pythonw.exe':   # sem console: registro em arquivo
    _reg = os.path.join(DADOS, 'registro.txt')
    if os.path.exists(_reg) and os.path.getsize(_reg) > 512 * 1024:
        os.replace(_reg, _reg + '.antigo')
    sys.stdout = sys.stderr = open(_reg, 'a', encoding='utf-8', buffering=1)
sys.path.insert(0, os.path.join(RAIZ, 'bat'))

PORTA_SITE = int(os.environ.get('BIM_PORTA_SITE', '8470'))     # a ponte só aceita a tela vinda desta porta
PORTA_PONTE = int(os.environ.get('BIM_PORTA_PONTE', '8471'))
PERFIL = os.path.join(DADOS, 'perfil_janela')
# 02/12 (validação do doug): a tela passa a ser o CÍRCULO do grafo real + órbita de mídias do banco + texto na frente
# Conversa orbital é a experiência principal desde 04/12/2026. As telas anteriores continuam acessíveis:
# BIM_PAGINA=tela_circulo/index.html (grafo circular) ou BIM_PAGINA=tela488/index.html (réplica histórica do CIS).
PAGINA = os.environ.get('BIM_PAGINA', 'conversa_orbital/index.html')
OLLAMA_APP = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Ollama', 'ollama app.exe')
PY_VOZ = os.environ.get('BIM_PY_VOZ', r'E:\PROJETOS\ORFEU\ORIGEM_E\ORFEU_TRABALHO\ORFEU\venv\Scripts\python.exe')
WORKER_VOZ = os.path.join(RAIZ, 'motor', 'bim_voz_worker.py')


def log(msg):
    print(time.strftime('%d/%m %H:%M:%S ') + msg, flush=True)


def _get(url, timeout=1.5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def bim_ja_aberto():
    try:
        return _get(f'http://127.0.0.1:{PORTA_PONTE}/api/ping').get('bridge') == 'BIM'
    except Exception:
        return False


def ollama_no_ar():
    try:
        _get('http://127.0.0.1:11434/api/tags', timeout=2)
        return True
    except Exception:
        return False


def garantir_ollama():
    if ollama_no_ar() or not os.path.exists(OLLAMA_APP):
        return
    log('ligando o Ollama')
    subprocess.Popen([OLLAMA_APP], creationflags=0x08000000)


def _servico_responde(url):
    try:
        _get(url, timeout=2)
        return True
    except Exception:
        return False


def ligar_voz():
    """Liga a voz junto com o BIM e devolve apenas o processo criado por esta execução."""
    if _servico_responde('http://127.0.0.1:8472/saude'):
        log('motor de voz já estava ligado')
        return None
    if not (os.path.isfile(PY_VOZ) and os.path.isfile(WORKER_VOZ)):
        log('motor de voz não encontrado: ' + PY_VOZ)
        return None
    log('ligando o motor de voz; o primeiro carregamento pode demorar')
    return subprocess.Popen([PY_VOZ, WORKER_VOZ], cwd=RAIZ, creationflags=0x08000000)


class _Site(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')    # tela sempre na versão nova
        super().end_headers()


def edge():
    for v in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'):
        p = os.path.join(os.environ.get(v, ''), r'Microsoft\Edge\Application\msedge.exe')
        if os.path.exists(p):
            return p
    return None


def processos_da_janela():
    """Processos do Edge que usam o perfil próprio do BIM (só esses são do BIM)."""
    try:
        import psutil
    except Exception:
        return []
    alvo = PERFIL.lower()
    out = []
    for p in psutil.process_iter(['name']):          # lê a linha de comando só dos msedge (bem mais rápido)
        try:
            if (p.info['name'] or '').lower() == 'msedge.exe' and alvo in ' '.join(p.cmdline() or []).lower():
                out.append(p)
        except Exception:
            continue
    return out


PY_JANELA = os.environ.get('BIM_PY_JANELA',
                           r'E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\ORIGEM_D_MY_AI\AutoHipnose\AutoHipnose\.venv\Scripts\pythonw.exe')


def abrir_janela(url):
    """Janela nativa (pywebview, como o HIPNO·LAB). Se a venv com pywebview não existir, cai no Edge em modo aplicativo."""
    if os.path.exists(PY_JANELA) and not os.environ.get('BIM_JANELA_ARGS_EXTRA'):
        return subprocess.Popen([PY_JANELA, os.path.join(AQUI, 'bim_janela.py'), url])
    exe = edge()
    if not exe:
        log('Edge não encontrado; abrindo no navegador padrão')
        import webbrowser
        webbrowser.open(url)
        return None
    args = [exe, f'--app={url}', f'--user-data-dir={PERFIL}', '--start-fullscreen', '--no-first-run',
            '--no-default-browser-check', '--disable-features=Translate', '--autoplay-policy=no-user-gesture-required']
    args += [x for x in os.environ.get('BIM_JANELA_ARGS_EXTRA', '').split(';') if x]   # testes: --headless=new
    return subprocess.Popen(args)


def fechar_janela():
    for p in processos_da_janela():     # fecha só as janelas do perfil do BIM, nunca o Edge do doug
        try:
            p.terminate()
        except Exception:
            pass


def esperar_janela(proc):
    """Espera o doug fechar a janela. (No modo Edge, ele às vezes entrega a janela a outro processo do mesmo perfil.)"""
    if proc is not None:
        proc.wait()
    time.sleep(2)
    while processos_da_janela():
        time.sleep(1.5)


JANELA = {'proc': None}


def _par_livre():
    """Tela e ponte em portas vizinhas (ponte = tela + 1). Tenta 8470/8471 e, se ocupadas, 8490/8491, 8492/8493..."""
    import socket
    for tela in [PORTA_SITE] + list(range(8490, 8530, 2)):
        socks = []
        try:
            for porta in (tela, tela + 1):
                sk = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sk.bind(('127.0.0.1', porta))
                socks.append(sk)
            return tela
        except OSError:
            continue
        finally:
            for sk in socks:
                sk.close()
    raise OSError('nenhuma porta livre para o BIM entre 8470 e 8530')


def main():
    global PORTA_SITE, PORTA_PONTE
    sem_janela = bool(os.environ.get('BIM_SEM_JANELA'))
    if bim_ja_aberto():
        log('BIM já aberto: só trago a janela')
        if not sem_janela:
            abrir_janela(f'http://localhost:{PORTA_SITE}/{PAGINA}')
        return
    PORTA_SITE = _par_livre()
    PORTA_PONTE = PORTA_SITE + 1
    os.environ['BIM_PORTA_SITE'] = str(PORTA_SITE)    # a ponte aceita a tela vinda desta porta
    url = f'http://localhost:{PORTA_SITE}/{PAGINA}'
    import BIM_bridge
    site = ThreadingHTTPServer(('127.0.0.1', PORTA_SITE), functools.partial(_Site, directory=RAIZ))
    ponte = ThreadingHTTPServer(('127.0.0.1', PORTA_PONTE), BIM_bridge.Handler)
    for srv in (site, ponte):
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    log(f'BIM no ar: tela {url}, ponte {PORTA_PONTE}')
    threading.Thread(target=garantir_ollama, daemon=True).start()
    trabalhadores = []
    voz_proc = ligar_voz()
    if voz_proc is not None:
        trabalhadores.append(voz_proc)
    fim = threading.Event()

    def sair():
        log('sair pedido pela tela')
        fim.set()                      # a janela é fechada no desligamento, logo abaixo
    BIM_bridge.AO_SAIR.append(sair)
    try:
        if sem_janela:
            fim.wait()
        else:
            proc = abrir_janela(url)
            JANELA['proc'] = proc
            t = threading.Thread(target=esperar_janela, args=(proc,), daemon=True)
            t.start()
            while t.is_alive() and not fim.is_set():
                t.join(1)
    except KeyboardInterrupt:
        fim.set()
    finally:
        log('desligando')
        if fim.is_set():
            fechar_janela()
            p_ = JANELA.get('proc')
            if p_ is not None and p_.poll() is None:
                p_.terminate()                 # janela nativa: fecha o processo dela
        for srv in (site, ponte):
            srv.shutdown()
        proc_cerebro = BIM_bridge.V12_PAGINACAO.get('proc')
        if proc_cerebro is not None and proc_cerebro.poll() is None:   # cérebro antigo que ESTE programa ligou
            try:
                BIM_bridge.brain_save()
            except Exception:
                pass
            proc_cerebro.terminate()
        try:
            if BIM_bridge._BIM_GEP_MOD is not None:
                BIM_bridge._BIM_GEP_MOD.fechar()
        except Exception:
            pass
        for trabalhador in trabalhadores:
            if trabalhador.poll() is None:
                trabalhador.terminate()


if __name__ == '__main__':
    main()
    os._exit(0)
