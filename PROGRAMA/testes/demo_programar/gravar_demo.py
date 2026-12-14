# -*- coding: utf-8 -*-
r"""Grava a TELA ÚNICA do BIM (conversa orbital) em vídeo, com a voz do BIM por cima, enquanto um roteiro de pedidos é escrito
como o doug escreveria (Claude, 07/12/2026).

Pedido do doug (07/12): provar, com vídeo e testes antes e depois, se o BIM desenvolve um programa do zero, edita um programa da
lista e continua um programa de onde ele parou, e mostrar a tela nos dois modos (conversa estilo Claude e resumido).

Uso: python gravar_demo.py <pasta_saida> <roteiro.json>
     roteiro.json = {"modo": "conversa"|"resumido"|null, "falas": ["texto", ...], "espera_max": 600}
     Uma fala que começa com "@esperar:N" só espera N segundos com a tela parada (para mostrar a esfera e o progresso).
Ponte e site de teste: ver testes\teste_tela_unica_real.py (porta 8480 / 8481).
Saída: video.webm (só imagem), voz_XX.wav (cada fala do BIM, com o instante), demo.mp4 (imagem + voz), transcricao.json, prints."""
import base64
import json
import os
import shutil
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

URL = os.environ.get('BIM_URL_TESTE', 'http://127.0.0.1:8480/conversa_orbital/index.html')
PONTE = 'http://127.0.0.1:8481'
FFMPEG = shutil.which('ffmpeg') or r'C:\Users\Douglas\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe'
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-gl=angle', '--autoplay-policy=no-user-gesture-required']


def main(saida, roteiro_arq):
    os.makedirs(saida, exist_ok=True)
    rot = json.load(open(roteiro_arq, encoding='utf-8'))
    espera_max = rot.get('espera_max', 600)
    transcricao, falas_voz, t0 = [], [], [None]

    def ao_responder(resp):
        if '/api/conversa/falar' in resp.url and t0[0] is not None:
            try:
                d = resp.json()
            except Exception:
                return
            if d.get('ok') and d.get('wav_b64'):
                arq = os.path.join(saida, 'voz_%02d.wav' % len(falas_voz))
                open(arq, 'wb').write(base64.b64decode(d['wav_b64']))
                falas_voz.append({'arquivo': arq, 'inicio_s': round(time.time() - t0[0], 2)})

    with sync_playwright() as p:
        nav = p.chromium.launch(args=ARGS)
        ctx = nav.new_context(viewport={'width': 1440, 'height': 860}, record_video_dir=saida, record_video_size={'width': 1440, 'height': 860})
        pg = ctx.new_page()
        erros = []
        pg.on('pageerror', lambda e: erros.append(str(e)))
        pg.on('response', ao_responder)
        pg.request.post(PONTE + '/api/conselho/ligar', data=json.dumps({'ligado': False}), headers={'Content-Type': 'application/json'})
        t0[0] = time.time()
        pg.goto(URL)
        pg.wait_for_timeout(3000)

        def ocupado():
            try:
                return pg.evaluate('window.BIMVivo && window.BIMVivo.ocupado()')
            except Exception:
                return False

        def parado(limite):
            fim, ult, desde = time.time() + limite, -1, time.time()
            while time.time() < fim:
                n = pg.locator('.mensagem').count()
                if n != ult or ocupado():
                    ult, desde = n, time.time()
                elif time.time() - desde > 2:
                    return
                pg.wait_for_timeout(300)

        if rot.get('modo'):
            tem = pg.evaluate('!!(window.BIMModo)')
            transcricao.append({'quando_s': round(time.time() - t0[0], 1), 'passo': 'trocar modo para ' + rot['modo'], 'modo_existe': tem})
            if tem:
                pg.evaluate('m => window.BIMModo.trocar(m)', rot['modo'])
                pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(saida, 'p00_inicio.png'))

        for i, fala in enumerate(rot['falas'], 1):
            if fala.startswith('@esperar:'):
                pg.wait_for_timeout(int(float(fala.split(':', 1)[1]) * 1000))
                pg.screenshot(path=os.path.join(saida, 'p%02d_espera.png' % i))
                continue
            parado(espera_max)
            n0 = pg.locator('.mensagem').count()
            ini = time.time()
            pg.fill('#entrada', fala)
            pg.wait_for_timeout(700)
            pg.press('#entrada', 'Enter')
            pg.wait_for_timeout(800)
            parado(espera_max)
            resp = pg.evaluate('n => [...document.querySelectorAll(".mensagem")].slice(n).filter(m=>m.classList.contains("bim")).map(m=>m.textContent)', n0)
            resumo = pg.evaluate('(() => { const e=document.getElementById("resumoFala"); return e ? e.textContent : null })()')
            transcricao.append({'quando_s': round(ini - t0[0], 1), 'doug': fala, 'bim': resp, 'resumo_na_tela': resumo, 'segundos': round(time.time() - ini, 1)})
            print('[%d] %s\n    -> %s' % (i, fala, ' | '.join(resp)[:400]), flush=True)
            pg.screenshot(path=os.path.join(saida, 'p%02d.png' % i))
        pg.wait_for_timeout(2500)
        dur = time.time() - t0[0]
        video = pg.video.path()
        ctx.close()
        nav.close()

    vid = os.path.join(saida, 'video.webm')
    if os.path.exists(vid):
        os.remove(vid)
    os.replace(video, vid)
    json.dump({'erros_js': erros, 'duracao_s': round(dur, 1), 'falas_com_voz': falas_voz, 'passos': transcricao}, open(os.path.join(saida, 'transcricao.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # imagem + voz: cada fala entra no instante em que a tela recebeu o áudio
    mp4 = os.path.join(saida, 'demo.mp4')
    cmd = [FFMPEG, '-y', '-loglevel', 'error', '-i', vid]
    for f in falas_voz:
        cmd += ['-i', f['arquivo']]
    if falas_voz:
        filt = ''.join('[%d:a]adelay=%d:all=1[a%d];' % (k + 1, int(f['inicio_s'] * 1000), k) for k, f in enumerate(falas_voz))
        filt += ''.join('[a%d]' % k for k in range(len(falas_voz))) + 'amix=inputs=%d:normalize=0[voz]' % len(falas_voz)
        cmd += ['-filter_complex', filt, '-map', '0:v', '-map', '[voz]', '-c:a', 'aac']
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '28', '-preset', 'veryfast', mp4]
    subprocess.run(cmd, check=False)
    print('VIDEO', mp4, 'falas com voz:', len(falas_voz), 'erros js:', erros[:2])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
