# -*- coding: utf-8 -*-
"""Teste leve da memória em camadas do BIM. Usa somente pasta temporária."""
import importlib
import json
import os
import sys
import tempfile

BIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix='bim_contexto_')
os.environ['BIM_MEMORIA'] = TMP
sys.path.insert(0, os.path.join(BIM, 'bat'))
import bim_memoria
importlib.reload(bim_memoria)

falhas = []


def conf(nome, valor):
    print(('OK   ' if valor else 'ERRO ') + '| ' + nome)
    if not valor:
        falhas.append(nome)


conf('guarda turno integral com projeto', bim_memoria.guardar(
    'No projeto Orfeu, preserve a melodia original.', [{'fala': 'Vou preservar a melodia.'}], 'Orfeu'))
pagina = bim_memoria.salvar_pagina('Decisões do Orfeu',
                                   'Preservar melodia e trocar somente a voz na primeira versão.', 'Orfeu', 'decisao')
conf('cria página persistente de contexto', pagina and os.path.exists(pagina))
ctx = bim_memoria.para_o_sistema('Qual foi a decisão sobre melodia e voz?', 'Orfeu')
conf('recupera página do projeto', 'PÁGINAS DE CONTEXTO' in ctx and 'Preservar melodia' in ctx)
conf('inclui estado de retomada', 'ESTADO DE CONTEXTO' in ctx and 'Orfeu' in ctx)
estado = json.load(open(bim_memoria.ESTADO_CONTEXTO, encoding='utf-8'))
conf('estado aponta histórico integral', estado.get('arquivo_integral', '').endswith('.jsonl'))
conf('histórico recente continua compatível com maestro', len(bim_memoria.retomar(1)) == 2)
print('RESULTADO: %d de 6' % (6 - len(falhas)))
sys.exit(1 if falhas else 0)
