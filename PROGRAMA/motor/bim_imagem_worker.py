# -*- coding: utf-8 -*-
"""bim_imagem_worker.py — o BIM CRIA imagens do assunto da conversa (Claude, 16/11/2026, pedido do doug: no 488 o
sistema escolhe e mostra imagens ligadas às ideias, sem ninguém pedir).

Roda no Python que tem diffusers + torch CUDA (a venv do motor ACE-Step do Orfeu:
E:\\ORFEU_TRABALHO\\ORFEU\\motores\\ACE-Step-1.5\\.venv), servidor só em 127.0.0.1.
Modelo: SD-Turbo que já está no PC (E:\\MODELOS_AI\\sd-turbo), 1 passo, 512x512, em meia precisão: ~0,3 s por imagem
numa RTX 3060 com a placa livre. Carrega uma vez.
Rotas: GET /saude ; POST /imagem {"prompt", "n", "semente"} -> {"imagens_b64": [...], "segundos"}
"""
import base64
import io
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTA = int(os.environ.get('BIM_IMAGEM_PORTA', '8473'))
MODELO = os.environ.get('BIM_SD', r'E:\MODELOS_AI\sd-turbo')
TRAVA = threading.Lock()
_pipe = None
_info = {'carregado_em': None, 'erro': None}

ESTILO = ', photo, cinematic, dramatic light, high detail'
NEGATIVO = 'text, watermark, logo, letters, blurry, deformed'


def carregar():
    global _pipe
    import torch
    from diffusers import AutoPipelineForText2Image
    t0 = time.time()
    _pipe = AutoPipelineForText2Image.from_pretrained(MODELO, torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                                                      variant='fp16',   # a pasta do PC tem só os pesos fp16 (model.fp16.safetensors)
                                                      local_files_only=True)
    _pipe.to('cuda' if torch.cuda.is_available() else 'cpu')
    _pipe.set_progress_bar_config(disable=True)
    _info['carregado_em'] = round(time.time() - t0, 1)


def imagem(prompt, n=1, semente=None):
    import torch
    t0 = time.time()
    g = torch.Generator(device=_pipe.device).manual_seed(int(semente)) if semente is not None else None
    with TRAVA:
        ims = _pipe(prompt=[prompt + ESTILO] * max(1, min(int(n), 6)), num_inference_steps=1, guidance_scale=0.0,
                    width=512, height=512, generator=g).images
    out = []
    for im in ims:
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=88)
        out.append(base64.b64encode(b.getvalue()).decode())
    return {'ok': True, 'imagens_b64': out, 'segundos': round(time.time() - t0, 2), 'prompt': prompt}


class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        c = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(c)))
        self.end_headers()
        self.wfile.write(c)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == '/saude':
            return self._json({'ok': _pipe is not None, **_info})
        self._json({'ok': False}, 404)

    def do_POST(self):
        if (self.headers.get('Host') or '').split(':')[0] not in ('127.0.0.1', 'localhost') or self.headers.get('Origin'):
            return self._json({'ok': False, 'erro': 'só a ponte do BIM cria imagens'}, 403)
        try:
            n = int(self.headers.get('Content-Length') or 0)
            b = json.loads(self.rfile.read(min(n, 100000)).decode('utf-8') or '{}')
            if self.path == '/imagem':
                return self._json(imagem(str(b.get('prompt', ''))[:400], b.get('n', 1), b.get('semente')))
            self._json({'ok': False, 'erro': 'rota desconhecida'}, 404)
        except Exception as e:
            self._json({'ok': False, 'erro': str(e)[:300]}, 500)


def main():
    try:
        carregar()
    except Exception as e:
        _info['erro'] = str(e)[:300]
    srv = ThreadingHTTPServer(('127.0.0.1', PORTA), H)
    print('BIM imagem pronta na porta %d (carregou em %s s) %s' % (PORTA, _info['carregado_em'], _info['erro'] or ''), flush=True)
    srv.serve_forever()


if __name__ == '__main__':
    main()
