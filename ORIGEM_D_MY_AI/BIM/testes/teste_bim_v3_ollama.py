# -*- coding: utf-8 -*-
"""Teste do BIM V3 com os modelos locais (Ollama). Escrito por Claude em 15/11/2026.

É PESADO (usa a placa de vídeo): roda pelo executor sem Claude, com a trava FORJA\\TRAVA_PROCESSO_PESADO.json
(ficha FILA\\bim_v3_teste_ollama.json). Não grava no grafo real do BIM.

O que confere:
1. o Ollama sobe (se não estava ligado, este teste liga e depois desliga só o que ele ligou);
2. conversa: llama3.1:8b responde em português, com tempo medido;
3. especialista: qwen2.5:latest responde um pedido de planilha;
4. visão: qwen2.5vl:7b lê o texto de uma imagem gerada aqui (prova de que "ver a tela" funciona);
5. descarrega os modelos da placa de vídeo no fim (keep_alive=0).
Saída: C:\\Users\\Douglas\\Downloads\\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\\15NOV_bim\\TESTE_OLLAMA_BIM.md
"""
import base64
import io
import json
import os
import subprocess
import time
import urllib.request

OLLAMA = 'http://127.0.0.1:11434'
EXE = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Ollama', 'ollama.exe')
SAIDA = r'C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\15NOV_bim\TESTE_OLLAMA_BIM.md'


def pedir(rota, obj=None, timeout=600):
    dados = json.dumps(obj).encode() if obj is not None else None
    q = urllib.request.Request(OLLAMA + rota, data=dados, headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(q, timeout=timeout).read())


def no_ar():
    try:
        pedir('/api/tags', timeout=5)
        return True
    except Exception:
        return False


def conversar(modelo, texto, imagem_b64=None):
    msg = {'role': 'user', 'content': texto}
    if imagem_b64:
        msg['images'] = [imagem_b64]
    t0 = time.time()
    r = pedir('/api/chat', {'model': modelo, 'stream': False, 'messages': [
        {'role': 'system', 'content': 'Você é o BIM, assistente local do Douglas. Responda sempre em português do Brasil, curto.'}, msg]})
    return r.get('message', {}).get('content', '').strip(), time.time() - t0


def imagem_teste():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (640, 200), (10, 16, 60))
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 46)
    except Exception:
        f = ImageFont.load_default()
    d.text((30, 70), 'BIM V3 ONLINE 488', fill=(230, 240, 255), font=f)
    b = io.BytesIO(); im.save(b, 'PNG')
    return base64.b64encode(b.getvalue()).decode()


def main():
    linhas = ['# Teste do BIM V3 com o Ollama', '', 'Rodado em ' + time.strftime('%d/%m/%Y %H:%M') + ' pelo executor sem Claude.', '']
    meu = None
    if not no_ar():
        meu = subprocess.Popen([EXE, 'serve'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        for _ in range(40):
            time.sleep(1.5)
            if no_ar():
                break
    linhas.append('- Ollama: ' + ('já estava ligado' if meu is None else 'liguei para o teste (pid %d)' % meu.pid) +
                  (', respondeu' if no_ar() else ', NÃO respondeu'))
    instalados = [m['name'] for m in pedir('/api/tags').get('models', [])] if no_ar() else []
    casos = [('conversa', 'llama3.1:8b', 'Em uma frase: quem é você?', None, None),
             ('especialista Excel', 'qwen2.5:latest', 'Diga em 3 passos como fazer uma planilha de gastos mensais no Excel.', None, None),
             ('visão (ver a tela)', 'qwen2.5vl:7b', 'Qual é o texto escrito nesta imagem? Responda só o texto.', imagem_teste(), '488')]
    passou = 0
    for nome, modelo, texto, img, esperado in casos:
        if modelo not in instalados:
            linhas.append(f'- {nome}: FALHOU, modelo {modelo} não está instalado')
            continue
        try:
            resp, seg = conversar(modelo, texto, img)
            ok = bool(resp) and (esperado is None or esperado in resp)
            passou += ok
            linhas.append(f'- {nome} ({modelo}): {"PASSOU" if ok else "FALHOU"} em {seg:.1f} s. Resposta: {resp[:300]!r}')
        except Exception as e:
            linhas.append(f'- {nome} ({modelo}): FALHOU com erro {e}')
        try:
            pedir('/api/generate', {'model': modelo, 'keep_alive': 0}, timeout=60)   # libera a placa de vídeo
        except Exception:
            pass
    if meu is not None:
        meu.terminate()
        linhas.append('- Desliguei o Ollama que o teste tinha ligado.')
    linhas += ['', f'Resultado: {passou} de {len(casos)} passaram.']
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, 'w', encoding='utf-8') as f:
        f.write('\n'.join(linhas) + '\n')
    print('\n'.join(linhas))
    print('FIM')


if __name__ == '__main__':
    main()
