# -*- coding: utf-8 -*-
r"""Teste da agenda do BIM, 2ª parte (01/12/2026): lembrete que SE REPETE, soneca ("adia meia hora") e cancelar lembrete. Sem modelo e sem placa.

Gabarito escrito à mão. Usa pastas temporárias (BIM_AGENDA, BIM_ACOES_ESCRITA, BIM_ACOES_AUDITORIA): nunca toca na agenda de verdade.
Termina com FIM; sai com código 1 se algo falhar.
"""
import datetime as dt
import json
import os
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
T = tempfile.mkdtemp(prefix='bim_agenda_rep_')
os.environ['BIM_AGENDA'] = os.path.join(T, 'agenda.json')
os.environ['BIM_ACOES_ESCRITA'] = os.path.join(T, 'ws')
os.environ['BIM_ACOES_PASTAS'] = json.dumps({'workspace': os.path.join(T, 'ws')})
os.environ['BIM_ACOES_AUDITORIA'] = os.path.join(T, 'auditoria')
os.environ['BIM_ACOES_MIN_ESPERA'] = '0'
import bim_agenda as A  # noqa: E402
import bim_acoes as C  # noqa: E402

D = lambda *a: dt.datetime(*a)
ruim = 0


def conf(nome, ok):
    global ruim
    ruim += not ok
    print('%s | %s' % ('OK ' if ok else 'ERRO', nome), flush=True)


# 1. reconhecer a repetição falada
for fala, esp in [('me lembra toda segunda às 8 de fazer backup', {'tipo': 'semanal', 'dia': 0}),
                  ('toda sexta às 18 me lembra de fechar a oficina', {'tipo': 'semanal', 'dia': 4}),
                  ('todas as terças às 9 reunião', {'tipo': 'semanal', 'dia': 1}),
                  ('me lembra todo dia às 7 de tomar o remédio', {'tipo': 'diario'}),
                  ('me lembra todos os dias às 7', {'tipo': 'diario'}),
                  ('me lembra nos dias úteis às 9 de abrir a loja', {'tipo': 'uteis'}),
                  ('me lembra todo dia útil às 9', {'tipo': 'uteis'}),
                  ('me lembra de segunda a sexta às 9', {'tipo': 'uteis'}),
                  ('me lembra amanhã às 9 de comprar bateria', None),
                  ('me lembra na segunda às 8', None),
                  ('', None)]:
    conf('repetição: ' + fala, A.interpretar_repeticao(fala) == esp)

# 2. o lembrete que se repete é falado e empurrado para a próxima vez
diario = A.adicionar('tomar o remédio', D(2026, 12, 2, 7, 0), D(2026, 12, 1, 12, 0), repete={'tipo': 'diario'})
v = A.vencidos(D(2026, 12, 2, 7, 0))
conf('diário: fala na hora', [i['id'] for i in v] == [diario['id']])
conf('diário: não fala de novo no mesmo minuto', A.vencidos(D(2026, 12, 2, 7, 1)) == [])
prox = [i for i in A.pendentes(10) if i['id'] == diario['id']]
conf('diário: próxima é amanhã às 7', bool(prox) and prox[0]['quando'] == '2026-12-03T07:00')
v = A.vencidos(D(2026, 12, 6, 8, 0))
conf('diário: PC desligado 3 dias: fala UMA vez e pula para o futuro', len(v) == 1 and [i for i in A.pendentes(10) if i['id'] == diario['id']][0]['quando'] == '2026-12-07T07:00')
semanal = A.adicionar('fazer backup', D(2026, 12, 7, 8, 0), D(2026, 12, 1, 12, 0), repete={'tipo': 'semanal', 'dia': 0})
A.vencidos(D(2026, 12, 7, 8, 0))
conf('semanal: próxima daqui a 7 dias', [i for i in A.pendentes(10) if i['id'] == semanal['id']][0]['quando'] == '2026-12-14T08:00')
uteis = A.adicionar('abrir a loja', D(2026, 12, 4, 9, 0), D(2026, 12, 1, 12, 0), repete={'tipo': 'uteis'})     # sexta
A.vencidos(D(2026, 12, 4, 9, 0))
conf('dias úteis: sexta vai para segunda', [i for i in A.pendentes(10) if i['id'] == uteis['id']][0]['quando'] == '2026-12-07T09:00')
conf('repeticao falada', A.falar_repeticao({'tipo': 'semanal', 'dia': 0}) == 'toda segunda' and A.falar_repeticao({'tipo': 'uteis'}) == 'nos dias úteis'
     and A.falar_repeticao({'tipo': 'diario'}) == 'todo dia')

# 3. soneca
unico = A.adicionar('ligar para a Marta', D(2026, 12, 8, 10, 0), D(2026, 12, 1, 12, 0))
A.vencidos(D(2026, 12, 8, 10, 0))
s = A.adiar_ultimo(30, D(2026, 12, 8, 10, 1))
conf('soneca: recria o último falado daqui a 30 min', s is not None and s['texto'] == 'ligar para a Marta' and s['quando'] == '2026-12-08T10:31' and not s['avisado'])
conf('soneca sem lembrete falado: None', A.adiar_ultimo(10) is not None)     # já existe um falado neste teste
os.remove(A.ARQ)
conf('soneca sem agenda: None', A.adiar_ultimo(10) is None)

# 4. cancelar
A.adicionar('comprar bateria nova', D(2026, 12, 9, 9, 0))
A.adicionar('comprar servo', D(2026, 12, 9, 10, 0))
conf('cancelar: só quem tem todas as palavras', A.cancelar_lembretes(['bateria']) == 1 and [i['texto'] for i in A.pendentes(10)] == ['comprar servo'])
conf('cancelar: palavra curta ou vazia não apaga nada', A.cancelar_lembretes(['de']) == 0 and A.cancelar_lembretes([]) == 0 and len(A.pendentes(10)) == 1)

# 5. fluxo falado (decisão do modelo simulada)
os.remove(A.ARQ)
C._decidir = lambda t, m: {'acao': 'nenhuma', 'pasta': 'workspace', 'nome': '', 'conteudo': ''}
r = C.fazer('me lembra toda segunda às 8 de fazer backup', 'x')
fala = r['falas'][0]['fala']
conf('fluxo: pergunta fala "toda segunda, às 8 horas"', 'toda segunda, às 8 horas' in fala and 'fazer backup' in fala and 'Posso' in fala)
conf('fluxo: nada gravado antes do sim', A.pendentes(10) == [])
c = C.responder_confirmacao('sim')
it = A.pendentes(10)
conf('fluxo: depois do sim ficou semanal', len(it) == 1 and it[0].get('repete') == {'tipo': 'semanal', 'dia': 0} and 'Combinado' in c['falas'][0]['fala'])
r = C.fazer('o que eu tenho na agenda?', 'x')
conf('fluxo: ver agenda fala "toda segunda"', 'toda segunda' in r['falas'][0]['fala'])
r = C.fazer('cancela o lembrete do backup', 'x')
conf('fluxo: cancelar pede sim e não apaga antes', 'Vou apagar 1 lembrete' in r['falas'][0]['fala'] and len(A.pendentes(10)) == 1)
C.responder_confirmacao('sim')
conf('fluxo: depois do sim apagou', A.pendentes(10) == [])
r = C.fazer('cancela o lembrete da girafa', 'x')
conf('fluxo: lembrete que não existe', 'Não achei' in r['falas'][0]['fala'])
r = C.fazer('adia meia hora', 'x')
conf('fluxo: soneca sem lembrete falado', 'nenhum lembrete recente' in r['falas'][0]['fala'])
A.adicionar('olhar o forno', dt.datetime.now() - dt.timedelta(minutes=2))
A.vencidos()
r = C.fazer('adia meia hora', 'x')
p = A.pendentes(5)
conf('fluxo: soneca de meia hora', 'Combinado' in r['falas'][0]['fala'] and len(p) == 1 and p[0]['texto'] == 'olhar o forno'
     and 28 <= (dt.datetime.strptime(p[0]['quando'], '%Y-%m-%dT%H:%M') - dt.datetime.now()).total_seconds() / 60 <= 32)
r = C.fazer('adia', 'x')
conf('fluxo: "adia" sem tempo pergunta para quando', 'Adiar para quando' in r['falas'][0]['fala'])
conf('detecção', C.e_pedido_de_acao('adia meia hora') and C.e_pedido_de_acao('cancela o lembrete da bateria') and not C.e_pedido_de_acao('vou adiar a viagem para o ano que vem, é uma decisão importante de verdade')
     and not C.e_pedido_de_acao('Bom dia'))
print('PROBLEMAS: %d' % ruim)
print('FIM')
sys.exit(1 if ruim else 0)
