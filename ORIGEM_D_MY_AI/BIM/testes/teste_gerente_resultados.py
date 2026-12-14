# -*- coding: utf-8 -*-
r"""Teste (02/12/2026): o BIM lê DESENVOLVIDOS\*\RESULTADO.json do Triângulo e fala o resultado com números. Pastas temporárias; JSON hostil nunca derruba.
Termina com FIM; sai com código 1 se algo falhar."""
import datetime as dt
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
T = tempfile.mkdtemp(prefix='bim_ger_res_')
os.environ['BIM_GERENTE_TRIANGULO'] = T
import bim_gerente as G  # noqa: E402

ruim = 0


def conf(nome, ok):
    global ruim
    ruim += not ok
    print('%s | %s' % ('OK ' if ok else 'ERRO', nome), flush=True)


raiz = os.path.join(T, 'DESENVOLVIDOS')
os.makedirs(raiz)


def grava(pasta, conteudo, cru=False):
    os.makedirs(os.path.join(raiz, pasta))
    with open(os.path.join(raiz, pasta, 'RESULTADO.json'), 'w', encoding='utf-8') as fh:
        fh.write(conteudo if cru else json.dumps(conteudo, ensure_ascii=False))


agora = dt.datetime.now()
grava('20261202_0100_hem_respiracoes', {'situacao': 'proposta_pronta', 'nome': 'hem_respiracoes', 'programa_real': 'HEM', 'fim': agora.strftime('%Y-%m-%d %H:%M:%S'), 'segundos': 900,
                                        'pendencias': ['7 integrar no programa real'], 'tarefas': [{'funcao': 'hem_respiracoes', 'aprovado': True}], 'vigia': {'casos': 400, 'falhas': 0}, 'integracao': '28/28'})
grava('20261201_0100_velho', {'situacao': 'incompleto', 'nome': 'velho', 'fim': (agora - dt.timedelta(days=5)).strftime('%Y-%m-%d %H:%M:%S')})
grava('20261201_0200_lixo', '{isso nao e json', cru=True)
grava('20261201_0300_lista', '[1, 2, 3]', cru=True)
grava('20261201_0400_estranho', {'situacao': None, 'nome': 5, 'tarefas': 'texto', 'vigia': [1], 'pendencias': 7, 'integracao': {'a': 1}, 'fim': 'ontem'})
grava('20261201_0500_travou', {'situacao': 'travou', 'nome': 'x_y', 'fim': agora.strftime('%Y-%m-%d %H:%M:%S'), 'tarefas': [{'aprovado': False}, {'aprovado': True}], 'vigia': {'casos': 10, 'falhas': 3}})
r = G.resultados_do_triangulo(agora - dt.timedelta(hours=24), 10)
nomes = [x['nome'] for x in r]
conf('só os de 24 h e legíveis entram (sem o velho, o lixo e a lista)', 'hem_respiracoes' in nomes and 'velho' not in nomes and 'x y' not in nomes and 'x_y' in nomes)
x = [i for i in r if i['nome'] == 'hem_respiracoes'][0]
f = G._frase_resultado(x)
conf('frase com números: 1 de 1 tarefas, 400 casos, 0 falhas, ligação 28/28, 1 pendência', all(t in f for t in ('1 de 1 tarefas aprovadas', '400 casos', '0 falhas', '28/28', '1 pendência', 'ficou pronto como proposta')))
y = [i for i in r if i['nome'] == 'x_y'][0]
conf('travou fala "travou" e conta 1 de 2', 'travou' in G._frase_resultado(y) and '1 de 2' in G._frase_resultado(y))
conf('JSON estranho não derruba e vira frase', all(isinstance(G._frase_resultado(i), str) for i in G.resultados_do_triangulo(None, 20)))
conf('pasta que não existe: lista vazia', (os.environ.__setitem__('BIM_GERENTE_TRIANGULO', os.path.join(T, 'nao_existe')) or G.resultados_do_triangulo(None)) == [])
print('PROBLEMAS: %d' % ruim)
print('FIM')
sys.exit(1 if ruim else 0)
