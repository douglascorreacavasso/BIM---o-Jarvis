# -*- coding: utf-8 -*-
r"""Teste dos MODOS do BIM (Claude, 26/11/2026; decisão do doug: gemma4 na fala, 27B só no modo profundo).

1. palavras de comando (código, sem modelo);
2. fala curta no modo NORMAL pelo caminho de verdade (ouvir_e_pensar com o ouvido simulado) -> tem que usar gemma4; mede os segundos;
3. "modo profundo" -> o BIM troca e diz como sair; a fala seguinte tem que CHAMAR o 27B. Com a placa ocupada pela trava
   pesada, a chamada ao 27B é interceptada antes de chegar ao Ollama (só confirma que foi chamado; nada vai para a placa);
4. "sair do modo profundo" -> volta para gemma4.
Não grava no grafo GEP nem na memória (funções trocadas por versões vazias só neste teste).
Uso: python testes\teste_modos_26nov.py [--cpu]   (--cpu: gemma4 só no processador, sem tocar a placa)
"""
import json
import os
import sys
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'bat'))
import bim_maestro  # noqa: E402
import bim_conversa  # noqa: E402
import bim_gep  # noqa: E402

CPU = '--cpu' in sys.argv
GEMMA = 'gemma4:latest'
GRANDE = 'mridiot918/qwen3.6-27b-uncensored:latest'
falhas = []


def ok(cond, txt):
    print(('  OK   ' if cond else '  FALHA ') + txt)
    if not cond:
        falhas.append(txt)


# sem grafo e sem memória neste teste
bim_gep.turno_inicio = lambda *a, **k: {'ok': False, 'ep': None, 'nos': []}
bim_gep.turno_resposta = lambda *a, **k: None
# ouvido simulado: o "áudio" já é o texto
_post_orig = bim_conversa._post
bim_conversa._post = lambda url, obj, timeout=180: ({'ok': True, 'texto': obj['wav_b64'], 'duracao_audio': 1.5, 'segundos': 0.0}
                                                    if url.endswith('/ouvir') else _post_orig(url, obj, timeout))

# interceptar o que vai para o Ollama /api/chat: registra o modelo; o 27B NÃO passa (placa ocupada); gemma4 passa (com --cpu: num_gpu=0)
chamados = []
_urlopen = urllib.request.urlopen


class _Barrado(Exception):
    pass


def urlopen_espiao(req, *a, **k):
    url = req.full_url if hasattr(req, 'full_url') else str(req)
    if url.endswith('/api/chat') and getattr(req, 'data', None):
        corpo = json.loads(req.data.decode('utf-8'))
        chamados.append(corpo.get('model'))
        if corpo.get('model') == GRANDE:
            raise _Barrado('27B chamado (interceptado no teste: placa ocupada pela trava pesada)')
        if CPU:
            corpo.setdefault('options', {})['num_gpu'] = 0
            req = urllib.request.Request(url, data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
    return _urlopen(req, *a, **k)


bim_maestro.urllib.request.urlopen = urlopen_espiao

print('1) palavras de comando')
casos = {'modo profundo': 'entrar', 'entra no modo profundo': 'entrar', 'BIM, pensa fundo nisso': 'entrar',
         'vai pro modo profundo': 'entrar', 'sair do modo profundo': 'sair', 'sai do modo profundo': 'sair',
         'desliga o modo profundo': 'sair', 'modo normal': 'sair', 'volta ao normal': 'sair',
         'em que modo você está?': 'qual', 'de que modo eu faço um bolo?': None, 'bom dia, BIM': None,
         'me lembra de comprar pão amanhã': None, 'o oceano é profundo': None}
for t, esperado in casos.items():
    ok(bim_maestro.comando_de_modo(t) == esperado, '%-36s -> %s' % (repr(t), bim_maestro.comando_de_modo(t)))

print('2) modo NORMAL: fala curta' + (' (gemma4 só no processador: placa ocupada)' if CPU else ''))
ok(bim_maestro.modo() == 'normal', 'o BIM abre no modo normal')
chamados.clear()
t0 = time.time()
r = bim_conversa.ouvir_e_pensar('Bom dia, BIM. Tudo bem com você?')
seg = round(time.time() - t0, 1)
ok(chamados[:1] == [GEMMA], 'modelo chamado na conversa normal: %s' % chamados)
ok(bool(r.get('falas')), 'respondeu: %s' % ' | '.join(f['fala'] for f in r.get('falas', []))[:200])
print('     segundos (fala curta, modo normal): %s  medidas=%s' % (seg, r.get('medidas')))
ok((r.get('modo') or {}).get('modo') == 'normal', 'tela recebe o modo: %s' % (r.get('modo') or {}).get('rotulo'))

print('3) entrar no MODO PROFUNDO pela voz')
r = bim_conversa.ouvir_e_pensar('modo profundo')
ok(bim_maestro.modo() == 'profundo', 'modo agora: ' + bim_maestro.modo())
ok(any('sair do modo profundo' in f['fala'] for f in r.get('falas', [])), 'o BIM diz como sair: %s' % ' | '.join(f['fala'] for f in r.get('falas', [])))
ok((r.get('modo') or {}).get('modo') == 'profundo', 'tela recebe: %s' % (r.get('modo') or {}).get('rotulo'))
chamados.clear()
r = bim_conversa.ouvir_e_pensar('Por que o céu é azul?')
ok(chamados[:1] == [GRANDE], 'modelo chamado no modo profundo: %s' % chamados)
print('     (resposta não esperada de propósito: %s)' % (r.get('erro') or '')[:120])

print('4) SAIR do modo profundo')
r = bim_conversa.ouvir_e_pensar('sair do modo profundo')
ok(bim_maestro.modo() == 'normal', 'modo agora: ' + bim_maestro.modo())
ok(bim_maestro.modelo_da_conversa() == GEMMA, 'conversa volta para: %s' % bim_maestro.modelo_da_conversa())
ok(bim_maestro.modelo_disponivel() == GEMMA, 'ações/tela/conselho usam: %s' % bim_maestro.modelo_disponivel())

# devolve a placa/memória: descarrega o gemma4 do teste
try:
    q = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=json.dumps({'model': GEMMA, 'keep_alive': 0}).encode(),
                               headers={'Content-Type': 'application/json'})
    _urlopen(q, timeout=30).read()
except Exception:
    pass
print('\nRESULTADO: %s' % ('TUDO OK' if not falhas else '%d falha(s): %s' % (len(falhas), falhas)))
