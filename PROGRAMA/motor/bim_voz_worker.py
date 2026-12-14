# -*- coding: utf-8 -*-
"""bim_voz_worker.py — o OUVIDO e a VOZ do BIM (Claude, 16/11/2026, pedido do doug: conversa só por voz, como no 488).

Roda no Python que tem torch + TTS + faster-whisper (a venv do Orfeu: E:\\ORFEU_TRABALHO\\ORFEU\\venv), como servidor
local só em 127.0.0.1. Carrega os modelos UMA vez e fica pronto (é isso que deixa a conversa rápida):
- ouvir: faster-whisper (na placa de vídeo se houver; senão no processador, int8), português, com o tempo de cada palavra;
- falar: XTTS v2 (o mesmo do HIPNO·LAB, pasta E:\\MODELOS_AI\\coqui\\...\\xtts_v2), com o mesmo corte de frases do
  HIPNO·LAB (importado de lá, não copiado) para não ler "ponto" em voz alta; devolve o WAV e o tempo de cada palavra
  (proporcional às sílabas dentro de cada pedaço falado), para a tela formar a palavra gigante na hora certa.
Rotas: GET /saude ; POST /ouvir {"wav_b64"} ; POST /falar {"texto","voz","velocidade","temperatura"}
Não grava nada em disco além de um arquivo temporário por fala (apagado em seguida).
"""
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTA = int(os.environ.get('BIM_VOZ_PORTA', '8472'))
PASTA_XTTS = os.environ.get('BIM_XTTS', r'E:\MODELOS_AI\coqui\tts\tts_models--multilingual--multi-dataset--xtts_v2')
WHISPER = os.environ.get('BIM_WHISPER', 'medium')
HIPNO_APP = r'E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\ORIGEM_D_MY_AI\AutoHipnose\AutoHipnose\app'
TRAVA = threading.Lock()        # um modelo de cada vez na placa

_tts = None
_asr = None
_info = {'carregado_em': None, 'dispositivo': None, 'erro': None, 'sintese': None}


def _pedacos(texto):
    """O corte de frases do HIPNO·LAB (fonte única); se a pasta dele sumir, corta por pontuação simples."""
    try:
        if HIPNO_APP not in sys.path:
            sys.path.insert(0, HIPNO_APP)
        import xtts_worker
        return xtts_worker.pedacos(texto)
    except Exception:
        return [(t.strip(), 0.45) for t in re.split(r'(?<=[.!?])\s+', texto) if t.strip()]


def carregar():
    global _tts, _asr
    import torch
    disp = 'cuda' if torch.cuda.is_available() else 'cpu'
    _info['dispositivo'] = disp
    t0 = time.time()
    if _asr is None:
        from faster_whisper import WhisperModel
        _asr = WhisperModel(WHISPER, device=disp, compute_type='float16' if disp == 'cuda' else 'int8',
                            cpu_threads=4)
    if _tts is None and os.path.isfile(os.path.join(PASTA_XTTS, 'config.json')):
        os.environ.setdefault('TTS_HOME', os.path.dirname(os.path.dirname(PASTA_XTTS)))
        from TTS.api import TTS
        _tts = TTS(model_path=PASTA_XTTS, config_path=os.path.join(PASTA_XTTS, 'config.json')).to(disp)
        _info['sintese'] = 'XTTS local'
    elif _tts is None:
        # O modelo XTTS pode ter sido movido. A voz do Windows mantém o BIM
        # falando de forma totalmente local, sem fingir que a síntese existe.
        _info['sintese'] = 'Windows local (XTTS não encontrado)'
    _info['carregado_em'] = round(time.time() - t0, 1)


def ouvir(wav_bytes):
    import numpy as np
    import soundfile as sf
    y, sr = sf.read(io.BytesIO(wav_bytes), dtype='float32')
    if y.ndim > 1:
        y = y.mean(1)
    if sr != 16000:                       # reamostra simples (a janela já manda 16 kHz)
        x = np.linspace(0, len(y), int(len(y) * 16000 / sr), endpoint=False)
        y = np.interp(x, np.arange(len(y)), y).astype('float32')
    t0 = time.time()
    with TRAVA:
        segs, info = _asr.transcribe(y, language='pt', word_timestamps=True, vad_filter=True, beam_size=1,
                                    vad_parameters={'threshold': 0.35, 'min_speech_duration_ms': 120, 'min_silence_duration_ms': 300})
        segs = list(segs)
        if not segs and len(y) < 16000 * 2.5:
            # fala curta ("Não entendi", 0,75 s): o detector de voz cortava tudo. A janela do BIM já só manda trecho com
            # som, então aqui ouve sem o detector, com 5 tentativas de feixe (mais certeiro em fala curta).
            segs = list(_asr.transcribe(y, language='pt', word_timestamps=True, vad_filter=False, beam_size=5,
                                        no_speech_threshold=0.8)[0])
            segs = [s for s in segs if getattr(s, 'no_speech_prob', 0) < 0.8 and s.text.strip()]
    palavras = [{'p': w.word.strip(), 'ini': round(w.start, 2), 'fim': round(w.end, 2), 'prob': round(w.probability, 3)}
                for s in segs for w in (s.words or [])]
    return {'ok': True, 'texto': ' '.join(s.text.strip() for s in segs).strip(), 'palavras': palavras,
            'duracao_audio': round(len(y) / 16000, 2), 'segundos': round(time.time() - t0, 2)}


def _silabas(p):
    return max(1, len(re.findall(r'[aeiouáéíóúâêôãõày]+', p.lower())))


# 02/12 (doug): nenhuma voz pronta do XTTS foi aprovada. A voz do BIM é a que o ORFEU clonou do vídeo de referência (488):
# perfil do Orfeu em vozes_clonadas\<nome>\referencia.wav (motor\clonar_voz_jarvis_orfeu.py). voz = "orfeu:<nome>".
ORFEU_CLONES = os.environ.get('BIM_ORFEU_CLONES', r'E:\PROJETOS\ORFEU\ORIGEM_E\ORFEU_TRABALHO\ORFEU\vozes_clonadas')
VOZ_PADRAO = os.environ.get('BIM_VOZ_NOME', 'orfeu:jarvis_488')


def _referencia_orfeu(voz):
    if not str(voz or '').startswith('orfeu:'):
        return None
    nome = re.sub(r'[^A-Za-z0-9_\-]', '', str(voz)[6:])
    ref = os.path.join(ORFEU_CLONES, nome, 'referencia.wav')
    if not os.path.isfile(ref):
        raise RuntimeError('o Orfeu ainda não tem a voz clonada "%s" (%s)' % (nome, ref))
    return ref


def falar(texto, voz=VOZ_PADRAO, velocidade=1.0, temperatura=0.65):
    import numpy as np
    if _tts is None:
        return _falar_windows(texto, velocidade)
    ref = _referencia_orfeu(voz)
    import soundfile as sf
    t0 = time.time()
    blocos, tempos, sr, pos = [], [], 24000, 0.0
    tmp = os.path.join(tempfile.gettempdir(), 'bim_voz_%d.wav' % os.getpid())
    with TRAVA:
        for tx, sil in _pedacos(texto):
            if tx:
                voz_kw = {'speaker_wav': ref} if ref else {'speaker': voz}
                _tts.tts_to_file(text=tx, language='pt', file_path=tmp, speed=float(velocidade),
                                 temperature=float(temperatura), repetition_penalty=5.0, top_p=0.85, **voz_kw)
                y, sr = sf.read(tmp)
                y = y if y.ndim == 1 else y.mean(1)
                letras = len([c for c in tx if c.isalnum()])
                lim = int((0.16 * letras / max(0.5, velocidade) + 1.0) * sr)
                if len(y) > lim:
                    y = y[:lim]
                dur = len(y) / sr
                ps = tx.split()
                tot = sum(_silabas(p) for p in ps) or 1
                acum = 0
                for p in ps:                                   # tempo de cada palavra proporcional às sílabas
                    ini = pos + dur * acum / tot
                    acum += _silabas(p)
                    tempos.append({'p': p, 'ini': round(ini, 2), 'fim': round(pos + dur * acum / tot, 2)})
                blocos.append(y)
                pos += dur
            if sil > 0:
                blocos.append(np.zeros(int(sil * sr)))
                pos += sil
    try:
        os.remove(tmp)
    except OSError:
        pass
    z = np.concatenate(blocos) if blocos else np.zeros(sr // 2)
    b = io.BytesIO()
    sf.write(b, np.clip(z, -1, 1), sr, format='WAV', subtype='PCM_16')
    return {'ok': True, 'wav_b64': base64.b64encode(b.getvalue()).decode(), 'palavras': tempos,
            'duracao': round(len(z) / sr, 2), 'segundos': round(time.time() - t0, 2), 'voz': voz}


def _falar_windows(texto, velocidade=1.0):
    """Síntese local de contingência usando a voz instalada no próprio Windows."""
    t0 = time.time()
    destino = os.path.join(tempfile.gettempdir(), 'bim_windows_%d.wav' % os.getpid())
    taxa = max(-4, min(4, int(round((float(velocidade) - 1.0) * 5))))
    ps = ("Add-Type -AssemblyName System.Speech; "
          "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "$s.Rate=%d; $s.SetOutputToWaveFile($env:BIM_TTS_OUT); "
          "$s.Speak($env:BIM_TTS_TEXT); $s.Dispose()") % taxa
    ambiente = os.environ.copy()
    ambiente['BIM_TTS_OUT'] = destino
    ambiente['BIM_TTS_TEXT'] = str(texto)
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command', ps], env=ambiente,
                       capture_output=True, timeout=120)
    if p.returncode or not os.path.isfile(destino):
        raise RuntimeError((p.stderr or b'voz do Windows falhou').decode('utf-8', 'replace')[:300])
    with open(destino, 'rb') as f:
        wav = f.read()
    try:
        os.remove(destino)
    except OSError:
        pass
    palavras = [{'p': p, 'ini': 0, 'fim': 0} for p in str(texto).split()]
    return {'ok': True, 'wav_b64': base64.b64encode(wav).decode(), 'palavras': palavras,
            'segundos': round(time.time() - t0, 2), 'voz': 'Windows local'}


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
            return self._json({'ok': _asr is not None and (_tts is not None or os.name == 'nt'), **_info})
        self._json({'ok': False}, 404)

    def do_POST(self):
        if (self.headers.get('Host') or '').split(':')[0] not in ('127.0.0.1', 'localhost') or self.headers.get('Origin'):
            return self._json({'ok': False, 'erro': 'só a ponte do BIM fala com a voz'}, 403)
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if n > 30 * 1024 * 1024:
                return self._json({'ok': False, 'erro': 'grande demais'}, 413)
            b = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
            if self.path == '/ouvir':
                return self._json(ouvir(base64.b64decode(b['wav_b64'])))
            if self.path == '/falar':
                return self._json(falar(str(b.get('texto', ''))[:2000], b.get('voz') or VOZ_PADRAO,
                                        float(b.get('velocidade', 1.0)), float(b.get('temperatura', 0.65))))
            self._json({'ok': False, 'erro': 'rota desconhecida'}, 404)
        except Exception as e:
            self._json({'ok': False, 'erro': str(e)[:300]}, 500)


def main():
    try:
        carregar()
    except Exception as e:
        _info['erro'] = str(e)[:300]
    srv = ThreadingHTTPServer(('127.0.0.1', PORTA), H)
    print('BIM voz pronta na porta %d (%s, carregou em %s s)' % (PORTA, _info['dispositivo'], _info['carregado_em']), flush=True)
    srv.serve_forever()


if __name__ == '__main__':
    main()
