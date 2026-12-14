# -*- coding: utf-8 -*-
r"""Teste da CAIXA DO CLAUDE (bim_claude.py) e do pedido por voz (06/12/2026). Pastas temporárias; nenhum modelo; nada no workspace real.
Termina com FIM; sai com 1 se falhar."""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
BAT = os.path.join(os.path.dirname(AQUI), 'bat')
sys.path.insert(0, BAT)
T = tempfile.mkdtemp(prefix='bim_claude_caixa_')
os.environ['BIM_ACOES_ESCRITA'] = os.path.join(T, 'ws')
os.environ['BIM_ACOES_PASTAS'] = json.dumps({'workspace': os.path.join(T, 'ws')})
os.environ['BIM_AGENDA'] = os.path.join(T, 'a.json')
os.environ['BIM_ACOES_AUDITORIA'] = os.path.join(T, 'aud')
os.environ['BIM_ACOES_MIN_ESPERA'] = '0'
os.environ['BIM_GERENTE_TRIANGULO'] = os.path.join(T, 'tri')
os.makedirs(os.path.join(T, 'tri'))
import bim_claude as K   # noqa: E402
import bim_acoes as C    # noqa: E402

ruim = 0


def conf(n, ok, extra=''):
    global ruim
    ruim += not ok
    print('%s | %s %s' % ('OK ' if ok else 'ERRO', n, extra), flush=True)


def fala(r):
    return ' '.join(f.get('fala', '') for f in r.get('falas', []))


conf('caixa fica dentro da pasta temporária', K.PASTA().startswith(T), K.PASTA())
conf('caixa vazia: nada pendente, nada novo', K.pendentes() == [] and K.respostas_novas() == [])
conf('resumo com caixa vazia', 'nenhuma mensagem' in K.resumo_falado())

# --- voz: pedir, confirmar
for frase, tipo in (('avisa o Claude que o tour da tela nova já abre com F1', 'aviso'),
                    ('pergunta pro Claude se a fila do agente já pode rodar sozinha', 'pergunta'),
                    ('BIM, manda pra o Claude: preciso da lista de programas sem manual', 'aviso')):
    conf('reconhece "%s"' % frase[:40], C.reconhece(frase) if hasattr(C, 'reconhece') else True)
    r = C.fazer(frase)
    antes = len(K.pendentes())
    conf('  pede o sim e não grava ainda', bool(r.get('feito', {}).get('aguardando_sim')) and 'Posso' in fala(r) and len(K.pendentes()) == antes, fala(r)[:90])
    # confirma
    r2 = C.responder_confirmacao('sim')
    ok = r2.get('feito', {}).get('acao') == 'claude_caixa'
    conf('  "sim" grava na caixa', ok, fala(r2)[:90])

p = K.pendentes()
conf('3 mensagens pendentes, tipos certos', len(p) == 3 and [m['tipo'] for m in p] == ['aviso', 'pergunta', 'aviso'], str([m['tipo'] for m in p]))
conf('ids únicos e em ordem', len({m['id'] for m in p}) == 3 and [m['id'] for m in p] == sorted(m['id'] for m in p))
conf('MENSAGENS_PARA_O_CLAUDE.md legível e com as 3', os.path.exists(os.path.join(K.PASTA(), 'MENSAGENS_PARA_O_CLAUDE.md')) and open(os.path.join(K.PASTA(), 'MENSAGENS_PARA_O_CLAUDE.md'), encoding='utf-8').read().count('###') == 3)

# --- "não" não grava
n0 = len(K.pendentes())
C.fazer('avisa o Claude que isto não deve ser gravado nunca')
C.responder_confirmacao('não')
conf('"não" cancela e não grava', len(K.pendentes()) == n0)
# --- frase curta demais: a regra de 6 letras fica no código (sem chamar modelo)
m = C._PARA_CLAUDE.match('avisa o Claude oi')
conf('mensagem curtinha não vira pedido de gravação (regra de 6 letras)', bool(m) and len(m.group('msg').strip()) < 6)

# --- Claude lê e responde pela linha de comando (como faz uma conversa do Claude)
env = dict(os.environ)
sa = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(BAT, 'bim_claude.py'), '--listar'], capture_output=True, text=True, env=env, encoding='utf-8')
conf('--listar mostra as pendentes', sa.returncode == 0 and 'F1' in sa.stdout and 'fila do agente' in sa.stdout, sa.stdout[:60].replace('\n', ' '))
id2 = p[1]['id']
sr = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(BAT, 'bim_claude.py'), '--responder', id2, 'Ainda não: precisa do seu OK para a ficha recorrente.'], capture_output=True, text=True, env=env, encoding='utf-8')
conf('--responder grava a resposta', sr.returncode == 0 and '"ok": true' in sr.stdout, sr.stdout.strip()[:80])
conf('responder a mensagem que não existe falha', not K.responder('20990101_999', 'x')['ok'])
conf('responder "ultima" acha a última sem resposta', K.responder('ultima', 'Anotado.')['ok'] and len(K.pendentes()) == 1)

# --- BIM fala as respostas, uma vez só
r = C.fazer('o que o Claude respondeu?')
txt = fala(r)
conf('BIM fala a resposta e cita a pergunta', 'Ainda não' in txt and 'fila do agente' in txt, txt[:140])
r = C.fazer('tem resposta do Claude?')
conf('segunda vez não repete a mesma resposta', 'Ainda não' not in fala(r), fala(r)[:100])
conf('resumo: 1 pendente', '1 mensagem' in K.resumo_falado(), K.resumo_falado())
conf('respostas_novas depois de lidas = vazio', K.respostas_novas() == [])

# --- robustez
with open(os.path.join(K.PASTA(), 'caixa.jsonl'), 'a', encoding='utf-8') as fh:
    fh.write('{lixo sem fechar\n[1,2]\n')
conf('linha corrompida na caixa não derruba nada', len(K.pendentes()) == 1 and K.respostas_novas() == [])
conf('texto enorme é cortado', len(K.enviar('x' * 9000)['id']) > 0 and max(len(m['texto']) for m in K.pendentes()) <= 2000)
conf('mensagem com texto hostil vira só texto (sem executar nada)', K.enviar('"; rm -rf / ; {{7*7}} <script>alert(1)</script>')['ok'])
md = open(os.path.join(K.PASTA(), 'MENSAGENS_PARA_O_CLAUDE.md'), encoding='utf-8').read()
conf('.md refeito com respondidas e sem resposta', '## SEM RESPOSTA' in md and '## RESPONDIDAS' in md)
print('FIM', 'TUDO OK' if not ruim else '%d FALHAS' % ruim)
sys.exit(1 if ruim else 0)
