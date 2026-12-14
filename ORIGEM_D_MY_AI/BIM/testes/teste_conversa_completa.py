# -*- coding: utf-8 -*-
r"""Teste COMPLETO da conversa do BIM com os modelos de verdade (Claude, 16/11/2026), como usuário falando:
a VOZ DO HOMEM do vídeo 488 (os trechos em que ele fala) entra como se fosse o doug no microfone. Para cada fala dele:
ouvir (faster-whisper) -> pensar (Ollama) -> falar cada frase (XTTS) -> criar imagens (SD-Turbo). Mede tudo.

PESADO (placa de vídeo): roda pelo executor sem Claude com a trava. Grafo em pasta temporária (o real não é tocado).
Saída: C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\15NOV_bim\teste_conversa\ (RELATORIO.md,
falas em WAV, imagens em JPG, medidas.json) para o Claude e o doug ouvirem e verem. Também grava 1 frase do Jarvis em
3 vozes masculinas do XTTS para escolher a voz do BIM.
"""
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

BIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.environ.get('BIM_TESTE_SAIDA', r'C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\15NOV_bim\teste_conversa')
VIDEO = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\VIDEOS_FACEBOOK_CSS\videos\4695582720665208_3.5K_reactions_1.1K_shares_Woney_Cleo_on_Reels.mp4'
PY_VOZ = r'E:\PROJETOS\ORFEU\ORIGEM_E\ORFEU_TRABALHO\ORFEU\venv\Scripts\python.exe'
PY_IMG = r'E:\PROJETOS\ORFEU\ORIGEM_E\ORFEU_TRABALHO\ORFEU\motores\ACE-Step-1.5\.venv\Scripts\python.exe'
# trechos em que o HOMEM fala no 488 (início, fim em segundos), tirados de roteiro_488.json
HOMEM = [(3.3, 4.4), (9.7, 10.2), (18.7, 20.6), (25.5, 27.1), (44.4, 46.6), (51.1, 52.6), (65.4, 68.2), (79.4, 81.8), (97.5, 98.8)]
TEMP = tempfile.mkdtemp(prefix='bim_conversa_')
os.environ['BIM_GEP'] = os.path.join(TEMP, 't.gep.sqlite')
os.environ['BIM_GEP_RESPOSTAS'] = os.path.join(TEMP, 'resp')
sys.path.insert(0, os.path.join(BIM, 'bat'))


def livre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def get(url, t=5):
    try:
        return json.loads(urllib.request.urlopen(url, timeout=t).read().decode())
    except Exception as e:
        return {'ok': False, 'erro': str(e)[:100]}


def post(url, obj, t=600):
    q = urllib.request.Request(url, data=json.dumps(obj).encode(), headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(q, timeout=t).read().decode())


def trecho_wav(ini, fim):
    p = os.path.join(TEMP, 'trecho.wav')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(ini), '-to', str(fim + 0.25), '-i', VIDEO, '-ac', '1', '-ar', '16000', p], check=True)
    return base64.b64encode(open(p, 'rb').read()).decode()


def main():
    os.makedirs(SAIDA, exist_ok=True)
    pv, pi = str(livre()), str(livre())
    os.environ['BIM_VOZ_PORTA'], os.environ['BIM_IMAGEM_PORTA'] = pv, pi
    linhas, medidas = ['# Teste completo da conversa do BIM (voz do homem do 488 como entrada)', '',
                       'Rodado em ' + time.strftime('%d/%m/%Y %H:%M') + '.', ''], []
    env = dict(os.environ, BIM_VOZ_PORTA=pv, BIM_IMAGEM_PORTA=pi)
    t0 = time.time()
    wv = subprocess.Popen([PY_VOZ, '-X', 'utf8', os.path.join(BIM, 'motor', 'bim_voz_worker.py')], env=env)
    wi = subprocess.Popen([PY_IMG, '-X', 'utf8', os.path.join(BIM, 'motor', 'bim_imagem_worker.py')], env=env)
    try:
        for _ in range(300):
            sv, si = get('http://127.0.0.1:%s/saude' % pv), get('http://127.0.0.1:%s/saude' % pi)
            if sv.get('ok') and si.get('ok'):
                break
            if wv.poll() is not None or wi.poll() is not None:
                break
            time.sleep(2)
        linhas.append('- Ligar os motores: %.0f s. Voz/ouvido: %s. Imagens: %s.' % (time.time() - t0, json.dumps(sv, ensure_ascii=False), json.dumps(si, ensure_ascii=False)))
        import BIM_bridge
        from http.server import ThreadingHTTPServer
        porta = livre()
        srv = ThreadingHTTPServer(('127.0.0.1', porta), BIM_bridge.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        P = 'http://127.0.0.1:%d' % porta
        # escolha da voz: a mesma frase do Jarvis em 3 vozes masculinas
        for voz in ('Damien Black', 'Viktor Menelaos', 'Craig Gutsy'):
            try:
                v = post(P + '/api/conversa/falar', {'texto': 'Imagine que o senhor governa um país e precisa esconder algo terrível da população.', 'tom': 'grave', 'voz': voz})
                if v.get('ok'):
                    open(os.path.join(SAIDA, 'voz_%s.wav' % voz.replace(' ', '_')), 'wb').write(base64.b64decode(v['wav_b64']))
                linhas.append('- Voz %s: %s s para %s s de fala %s' % (voz, v.get('segundos'), v.get('duracao'), v.get('erro') or ''))
            except Exception as e:
                linhas.append('- Voz %s: ERRO %s' % (voz, e))
        hist = []
        linhas += ['', '## Conversa', '']
        for k, (a, b) in enumerate(HOMEM):
            t1 = time.time()
            r = post(P + '/api/conversa/ouvir', {'wav_b64': trecho_wav(a, b), 'historico': hist})
            m = {'trecho': k, 'ouvido': r.get('ouvido'), 'pensar': r.get('medidas'), 'erro': r.get('erro'), 'vazio': r.get('vazio')}
            linhas.append('**Homem (%d):** ouvido como "%s" (%s)' % (k, r.get('texto_interno'), json.dumps(r.get('ouvido'), ensure_ascii=False)))
            linhas.append('  palavra gigante do homem: %s; pensar: %s' % (r.get('palavra_do_usuario'), json.dumps(r.get('medidas'), ensure_ascii=False)))
            if r.get('texto_interno'):
                hist.append({'quem': 'doug', 'fala': r['texto_interno']})
            for i, f in enumerate(r.get('falas') or []):
                v = post(P + '/api/conversa/falar', {'texto': f['fala'], 'tom': f['tom']})
                if v.get('ok'):
                    open(os.path.join(SAIDA, 'fala_%02d_%02d.wav' % (k, i)), 'wb').write(base64.b64decode(v['wav_b64']))
                imgs = []
                for j, pr in enumerate(f.get('imagens', [])[:2]):
                    im = post(P + '/api/conversa/imagem', {'prompt': pr})
                    if im.get('ok'):
                        nome = 'img_%02d_%02d_%d.jpg' % (k, i, j)
                        open(os.path.join(SAIDA, nome), 'wb').write(base64.b64decode(im['imagens_b64'][0]))
                        imgs.append('%s (%s s)' % (nome, im.get('segundos')))
                linhas.append('  - BIM: "%s" | palavra %s | tom %s | voz %s s para %s s | imagens: %s | cartão: %s'
                              % (f['fala'], f['palavra'], f['tom'], v.get('segundos'), v.get('duracao'), ', '.join(imgs) or 'nenhuma',
                                 json.dumps(f.get('cartao'), ensure_ascii=False)))
                hist.append({'quem': 'bim', 'fala': f['fala']})
            m['segundos_total'] = round(time.time() - t1, 1)
            medidas.append(m)
            linhas.append('  tempo total deste turno (ouvir+pensar+todas as falas+imagens): %.1f s' % m['segundos_total'])
            linhas.append('')
        srv.shutdown()
    finally:
        for w in (wv, wi):
            if w.poll() is None:
                w.terminate()
        for w in (wv, wi):
            try:
                w.wait(30)
            except Exception:
                w.kill()
        try:
            import bim_gep
            bim_gep.fechar()
        except Exception:
            pass
        try:
            post('http://127.0.0.1:11434/api/generate', {'model': os.environ.get('BIM_MODELO') or 'qwen2.5:latest', 'keep_alive': 0}, 30)
        except Exception:
            pass
        shutil.rmtree(TEMP, ignore_errors=True)
    json.dump(medidas, open(os.path.join(SAIDA, 'medidas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(SAIDA, 'RELATORIO.md'), 'w', encoding='utf-8').write('\n'.join(linhas) + '\n')
    print('\n'.join(linhas))
    print('FIM')


if __name__ == '__main__':
    main()
