# -*- coding: utf-8 -*-
r"""Teste da FILA do agente do BIM e do pedido por voz (06/12/2026). Modelo de roteiro; pastas temporárias; nada na placa. Termina com FIM; sai com 1 se falhar."""
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
T = tempfile.mkdtemp(prefix='bim_agente_fila_')
os.environ['BIM_AGENTE_PASTA'] = os.path.join(T, 'agente')
os.environ['BIM_GERENTE_TRIANGULO'] = os.path.join(T, 'triangulo')
os.environ['BIM_ACOES_ESCRITA'] = os.path.join(T, 'ws')
os.environ['BIM_ACOES_PASTAS'] = json.dumps({'workspace': os.path.join(T, 'ws')})
os.environ['BIM_AGENDA'] = os.path.join(T, 'a.json')
os.environ['BIM_ACOES_AUDITORIA'] = os.path.join(T, 'aud')
os.environ['BIM_ACOES_MIN_ESPERA'] = '0'
os.makedirs(os.path.join(T, 'triangulo'))
import bim_agente as A   # noqa: E402
import bim_acoes as C    # noqa: E402

ruim = 0


def conf(n, ok, extra=''):
    global ruim
    ruim += not ok
    print('%s | %s %s' % ('OK ' if ok else 'ERRO', n, extra), flush=True)


def passo(f, **a):
    return json.dumps({'pensamento': 't', 'ferramenta': f, 'argumentos': a}, ensure_ascii=False)


conf('fila vazia: --fila-vazia sai com 0', A.main(['--fila-vazia']) == 0 and A.fila_pendentes() == [])
conf('enfileirar recusa pedido curto', not A.enfileirar('faz')['ok'])
r = A.enfileirar('apaga a pasta da Mega e depois protege a peça autocorrecao_v1')
conf('enfileirar recusa pedido contra regra do doug', not r['ok'] and r.get('regra'))
a1 = A.enfileirar('Criar ola.py que imprime ola e rodar para conferir o resultado', 'ola')
a2 = A.enfileirar('Criar tchau.py que imprime tchau e rodar para conferir o resultado', 'tchau')
conf('enfileirar grava dois pedidos; --fila-vazia sai com 1', a1['ok'] and a2['ok'] and len(A.fila_pendentes()) == 2 and A.main(['--fila-vazia']) == 1)


def fabrica(t):
    nome = 'ola' if 'ola.py' in t.est['objetivo'] else 'tchau'
    resp = [passo('escrever', caminho=nome + '.py', conteudo='print("%s")\n' % nome), passo('executar', arquivo=nome + '.py'), passo('concluir', resumo='feito')]
    return lambda msgs, **kw: resp.pop(0) if resp else passo('pedir_ajuda', motivo='acabou', ponto_exato='x')


saidas = A.processar_fila(max_tarefas=5, chamar_fabrica=fabrica)
conf('processar_fila: as duas concluídas e a fila ficou vazia', [x['status'] for x in saidas] == ['concluida', 'concluida'] and A.fila_pendentes() == [] and A.main(['--fila-vazia']) == 0)
feitos = os.listdir(os.path.join(T, 'agente', '_FILA', 'feitos'))
conf('pedidos movidos para feitos com o resultado', len(feitos) == 2 and json.load(open(os.path.join(T, 'agente', '_FILA', 'feitos', feitos[0]), encoding='utf-8')).get('status') == 'concluida')
conf('resumo falado cita as tarefas concluídas', 'concluída' in A.resumo_falado())
A.enfileirar('Criar um terceiro arquivo de teste que some dois números e rodar o teste', 'soma')
A.enfileirar('Criar um quarto arquivo de teste que multiplique dois números e rodar', 'mult')
s2 = A.processar_fila(max_tarefas=1, chamar_fabrica=fabrica)
conf('max_tarefas=1 solta a vaga depois de uma', len(s2) == 1 and len(A.fila_pendentes()) == 1)
conf('resumo falado avisa a fila', 'na fila' in A.resumo_falado())

# voz
C.cancelar()
r = C.fazer('faz a tarefa: criar um arquivo ola.py que imprime ola e rodar o arquivo', 'x')
conf('voz: "faz a tarefa" pede o sim e NADA entra na fila antes dele', 'Posso' in r['falas'][0]['fala'] and len(A.fila_pendentes()) == 1)
c = C.responder_confirmacao('sim')
conf('voz: depois do sim entrou na fila', 'fila' in c['falas'][0]['fala'].lower() and len(A.fila_pendentes()) == 2)
r = C.fazer('faz a tarefa: apaga a pasta da Mega inteira e protege a peça autocorrecao_v1', 'x')
conf('voz: tarefa contra regra é recusada na hora (sem pergunta)', 'regra' in r['falas'][0]['fala'].lower() and not C.aguardando())
r = C.fazer('como está a tarefa?', 'x')
conf('voz: "como está a tarefa?" fala o resumo', 'fila' in r['falas'][0]['fala'] or 'concluída' in r['falas'][0]['fala'])
conf('voz: frases comuns não viram tarefa', not C.e_pedido_de_acao('Bom dia') and not C.e_pedido_de_acao('a tarefa de casa está difícil'))
C.cancelar()
r = C.fazer('faz a tarefa: ok', 'x')
conf('voz: tarefa curta demais não é aceita como pedido', not C.aguardando())
print('PROBLEMAS: %d' % ruim)
print('FIM')
sys.exit(1 if ruim else 0)
