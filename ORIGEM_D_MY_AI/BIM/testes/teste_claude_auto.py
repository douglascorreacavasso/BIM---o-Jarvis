# -*- coding: utf-8 -*-
"""Teste da RESPOSTA IMEDIATA da caixa do Claude (06/12): provedores falsos, em pasta temporária. Não gasta cota nem toca no workspace real."""
import os, sys, tempfile, json, time
tmp = tempfile.mkdtemp(prefix='caixa_auto_')
os.environ['BIM_CLAUDE_CAIXA'] = tmp
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bat'))
import bim_claude as C
ok = bad = 0
def t(nome, cond, extra=''):
    global ok, bad
    if cond: ok += 1
    else: bad += 1
    print(('OK   ' if cond else 'FALHA'), nome, extra)

# 1 desligado por padrão
m = C.enviar('qual a previsão de entrega do manual?', 'pergunta')
t('sem provedores.json nada dispara', C.auto_em_segundo_plano(m['id']) is False)
t('auto_responder desligado explica', C.auto_responder(m['id'])['ok'] is False)
# 2 ligado com provedor falso que falha e outro que acerta
cfg = {'auto': True, 'ordem': ['falho', 'bom'], 'max_por_hora': 2, 'pausa_falha_min': 15}
open(os.path.join(tmp, 'provedores.json'), 'w', encoding='utf-8').write(json.dumps(cfg))
def falho(p): raise RuntimeError('401 login vencido')
def bom(p): return 'Resposta de teste: ' + p[:30], 'Falso (automático)'
C._PROVEDORES['falho'] = falho; C._PROVEDORES['bom'] = bom
r = C.auto_responder(m['id'])
t('cai no 2º provedor quando o 1º falha', r.get('ok') and r.get('quem') == 'Falso (automático)', str(r))
t('mensagem fica respondida', m['id'] not in [x['id'] for x in C.pendentes()])
nv = C.respostas_novas(marcar=False)
t('resposta aparece como nova com o nome de quem respondeu', nv and nv[0]['quem'] == 'Falso (automático)')
t('1º provedor em pausa depois da falha', 'falho' in C._FALHAS)
# 3 em thread
m2 = C.enviar('avisa que o teste da thread passou', 'aviso')
t('dispara em segundo plano', C.auto_em_segundo_plano(m2['id']) is True)
for _ in range(50):
    if m2['id'] not in [x['id'] for x in C.pendentes()]: break
    time.sleep(0.1)
t('thread respondeu', m2['id'] not in [x['id'] for x in C.pendentes()])
# 4 limite por hora (já 2 respostas)
m3 = C.enviar('terceira mensagem do teste', 'aviso')
r3 = C.auto_responder(m3['id'])
t('limite por hora respeitado', not r3['ok'] and 'limite' in r3['motivo'], str(r3))
t('limite não derruba: continua pendente', m3['id'] in [x['id'] for x in C.pendentes()])
# 5 todos falham -> pendente + registro
C._AUTO_HORAS[:] = []; C._FALHAS.clear()
cfg['ordem'] = ['falho']; open(os.path.join(tmp, 'provedores.json'), 'w', encoding='utf-8').write(json.dumps(cfg))
r4 = C.auto_responder(m3['id'])
t('todos falham: ok=False sem exceção', r4['ok'] is False and '401' in r4['motivo'], str(r4))
t('registrou auto_falha', any(e.get('t') == 'auto_falha' for e in C._ler()))
t('segue pendente para uma conversa ler', m3['id'] in [x['id'] for x in C.pendentes()])
# 6 provedores reais sem chave falham limpo
C._FALHAS.clear()
cfg['ordem'] = ['gemini', 'openai']; open(os.path.join(tmp, 'provedores.json'), 'w', encoding='utf-8').write(json.dumps(cfg))
for k in ('GEMINI_API_KEY', 'GOOGLE_API_KEY', 'OPENAI_API_KEY'): os.environ.pop(k, None)
r5 = C.auto_responder(m3['id'])
t('gemini/openai sem chave: falha limpa, nada enviado', r5['ok'] is False and 'GEMINI_API_KEY' in r5['motivo'] and 'OPENAI_API_KEY' in r5['motivo'], str(r5))
print('\n%d ok, %d falhas' % (ok, bad))
sys.exit(1 if bad else 0)
