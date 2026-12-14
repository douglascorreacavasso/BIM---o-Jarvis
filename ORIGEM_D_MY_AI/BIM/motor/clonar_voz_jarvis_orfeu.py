# -*- coding: utf-8 -*-
"""clonar_voz_jarvis_orfeu.py — o ORFEU faz o mimetismo da voz do vídeo de referência (488) para o BIM.

Escrito pelo Claude em 02/12/2026 (pedido do doug: "mandar pro Orfeu o vídeo pra ele fazer o mimetismo da voz";
nenhuma das vozes prontas do XTTS foi aprovada). Infraestrutura minha; a clonagem é a do próprio Orfeu
(motor_voz.gerar_clonado, XTTS v2 com voz de referência).

Passos:
 1. corta do vídeo 488 SÓ as falas do Jarvis (tempos da transcrição roteiro_488.json; as falas do homem ficam fora);
 2. separa a voz da música de fundo com o Demucs que está na venv do Orfeu (duas faixas: voz / resto);
 3. junta os trechos limpos numa referência (vozes_clonadas\\jarvis_488\\referencia.wav) = o perfil de voz do Orfeu;
 4. o Orfeu gera as amostras com gerar_clonado (frases novas, nunca as do vídeo).
Rodar com o Python da venv do Orfeu:  E:\\PROJETOS\\ORFEU\\TRABALHO\\ORFEU\\venv\\Scripts\\python.exe clonar_voz_jarvis_orfeu.py
"""
import json
import os
import shutil
import subprocess
import sys
import time

ORFEU = r'E:\PROJETOS\ORFEU\ORIGEM_E\ORFEU_TRABALHO\ORFEU'
VIDEO = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\VIDEOS_FACEBOOK_CSS\videos\4695582720665208_3.5K_reactions_1.1K_shares_Woney_Cleo_on_Reels.mp4'
PERFIL = os.path.join(ORFEU, 'vozes_clonadas', 'jarvis_488')
REF = os.path.join(PERFIL, 'referencia.wav')
# falas do Jarvis no vídeo 488 (início, fim em segundos; transcrição faster-whisper de 16/11, jarvis_telas\roteiro_488.txt)
JARVIS = [(5.4, 8.7), (11.0, 15.9), (16.6, 17.7), (21.1, 24.0), (27.1, 31.1), (31.4, 32.6), (32.9, 35.3), (36.3, 37.4),
          (38.2, 42.0), (47.3, 50.2), (53.4, 54.3), (60.2, 64.3), (68.8, 71.1), (72.8, 76.2), (76.9, 78.9),
          (82.5, 83.1), (83.4, 85.9), (88.6, 89.3), (93.4, 96.9), (99.7, 100.6)]
AMOSTRAS = [
    'Bom dia, senhor. Eu organizei o que aconteceu enquanto o senhor dormia.',
    'Entendi a sua resposta. Então vamos olhar por outro lado: o que mudaria se ninguém acreditasse em nada?',
    'Não é bem assim, senhor. Repare no detalhe que ficou de fora.',
]


def ff():
    return shutil.which('ffmpeg') or 'ffmpeg'


def rodar(cmd, **kw):
    print('>', ' '.join(str(c) for c in cmd)[:240], flush=True)
    return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)


def main():
    os.makedirs(PERFIL, exist_ok=True)
    trab = os.path.join(PERFIL, '_trabalho')
    os.makedirs(trab, exist_ok=True)
    t0 = time.time()
    # 1. áudio inteiro do vídeo (44,1 kHz estéreo para o Demucs)
    inteiro = os.path.join(trab, 'video488_audio.wav')
    rodar([ff(), '-y', '-v', 'error', '-i', VIDEO, '-vn', '-ac', '2', '-ar', '44100', inteiro])
    # 2. separação da voz (Demucs da venv do Orfeu)
    sep = os.path.join(trab, 'sep')
    rodar([sys.executable, '-m', 'demucs', '--two-stems', 'vocals', '-n', 'htdemucs', '-o', sep, inteiro])
    voz = os.path.join(sep, 'htdemucs', 'video488_audio', 'vocals.wav')
    if not os.path.exists(voz):
        raise SystemExit('Demucs não gerou a faixa de voz: ' + voz)
    # 3. só as falas do Jarvis, com 0,08 s de folga, juntas com 0,25 s de silêncio
    partes = []
    for i, (a, b) in enumerate(JARVIS):
        p = os.path.join(trab, 'j%02d.wav' % i)
        rodar([ff(), '-y', '-v', 'error', '-ss', '%.2f' % max(0, a - 0.08), '-to', '%.2f' % (b + 0.08), '-i', voz,
               '-ac', '1', '-ar', '24000', '-af', 'loudnorm=I=-20:TP=-2', p])
        partes.append(p)
    lista = os.path.join(trab, 'lista.txt')
    sil = os.path.join(trab, 'sil.wav')
    rodar([ff(), '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', '0.25', sil])
    with open(lista, 'w', encoding='utf-8') as f:
        for p in partes:
            f.write("file '%s'\nfile '%s'\n" % (p.replace('\\', '/'), sil.replace('\\', '/')))
    rodar([ff(), '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lista, '-c', 'pcm_s16le', REF])
    dur = sum(b - a for a, b in JARVIS)
    # 4. o Orfeu fala com a voz clonada
    os.environ.setdefault('TTS_HOME', r'E:\MODELOS_AI\coqui')
    sys.path.insert(0, ORFEU)
    import motor_voz
    saidas = []
    for i, tx in enumerate(AMOSTRAS):
        dest = os.path.join(PERFIL, 'amostra_%d.wav' % (i + 1))
        t1 = time.time()
        motor_voz.gerar_clonado(tx, dest, REF, idioma='pt')
        saidas.append({'texto': tx, 'arquivo': dest, 'segundos': round(time.time() - t1, 1)})
    info = {'quando': time.strftime('%Y-%m-%d %H:%M'), 'video': VIDEO, 'falas_do_jarvis': len(JARVIS),
            'segundos_de_referencia': round(dur, 1), 'referencia': REF, 'separacao': 'demucs htdemucs (voz)',
            'motor': 'Orfeu motor_voz.gerar_clonado (XTTS v2 + speaker_wav)', 'amostras': saidas,
            'tempo_total_s': round(time.time() - t0, 1)}
    with open(os.path.join(PERFIL, 'perfil.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
