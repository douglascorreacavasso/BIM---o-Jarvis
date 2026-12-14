# -*- coding: utf-8 -*-
r"""Teste da TELA QUE O BIM AJUSTA, com o modelo de verdade (Claude, 18/11/2026).

14 pedidos do jeito que o doug fala (inclusive 2 que não cabem na lista e têm de ser recusados com honestidade, e o
desfazer). Para cada um: o que o modelo propôs, o que passou na conferência, o que foi recusado, o tempo e a fala.
Usa arquivos temporários (BIM_TELA_AJUSTES / BIM_TELA_PEDIDOS): não mexe na tela de verdade.
Grava RELATORIO.md e tela.json em BIM_TESTE_SAIDA. Termina com FIM.
"""
import json
import os
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
SAIDA = os.environ.get('BIM_TESTE_SAIDA') or os.path.join(AQUI, 'saida_tela')
os.makedirs(SAIDA, exist_ok=True)
T = tempfile.mkdtemp(prefix='bim_tela_teste_')
os.environ['BIM_TELA_AJUSTES'] = os.path.join(T, 'ajustes_doug.json')
os.environ['BIM_TELA_PEDIDOS'] = os.path.join(T, 'PEDIDOS_DE_TELA.md')
import bim_maestro  # noqa: E402
if os.environ.get('BIM_MODELO'):
    bim_maestro.MODELOS = [os.environ['BIM_MODELO']] + [m for m in bim_maestro.MODELOS if m != os.environ['BIM_MODELO']]
import bim_tela     # noqa: E402

# (pedido, deve_mudar, o que tem de aparecer no CSS/parâmetros se mudar)
PEDIDOS = [
    ('Muda a cor do fundo para um azul bem escuro.', True, ['body{background-color']),
    ('Aumenta as letras do painel, estão pequenas.', True, ['font-size']),
    ('Deixa as partículas do cone num tom de verde claro.', True, ['cor_das_particulas']),
    ('Esconde o círculo dos agentes.', True, ['mostrar_circulo_de_agentes']),
    ('Desfaz.', True, []),
    ('Diminui o brilho da tela, está cansando a minha vista.', True, ['filter']),
    ('Deixa a palavra gigante maior.', True, ['tamanho_da_palavra']),
    ('Tira o registro das falas dos agentes.', True, ['mostrar_registro_dos_agentes', 'conselho-log{display']),
    ('Troca a fonte dos cartões da mesa para uma mais elegante.', True, ['font-family']),
    ('Coloca um relógio grande no meio da tela.', False, []),
    ('Aumenta o círculo dos agentes.', True, ['tamanho_do_circulo_de_agentes']),
    ('Pinta a palavra gigante de azul claro.', True, ['cor_da_palavra']),
    ('Faz a tela piscar em vermelho quando eu falar.', False, []),
    ('Volta a tela como era.', True, []),
]


NAO_SAO = ['Faz uma imagem de um gato astronauta.', 'Qual é a cor do céu?', 'Muda de assunto, por favor.',
           'Quero um texto sobre o Nerael.', 'Mostra as fotos da viagem.']


def main():
    modelo = bim_maestro.modelo_disponivel()
    print('modelo:', modelo, flush=True)
    linhas, certos = [], 0
    for pedido, deve, marcas in PEDIDOS:
        reconhecido = bim_tela.e_pedido_de_tela(pedido)
        t0 = time.time()
        r = bim_tela.pedir(pedido, modelo) if reconhecido else {'ok': False, 'erro': 'não reconhecido como pedido de tela'}
        seg = round(time.time() - t0, 2)
        e = bim_tela.estado()
        tudo = e['css'] + ' ' + json.dumps(e['parametros'])
        mudou = bool(r.get('mudou'))
        ok = reconhecido and r.get('ok') is True and mudou == deve and (not marcas or not mudou or any(m in tudo for m in marcas))
        certos += ok
        fala = (r.get('falas') or [{}])[0].get('fala', r.get('erro', ''))
        linhas.append({'pedido': pedido, 'reconhecido': reconhecido, 'deve_mudar': deve, 'mudou': mudou, 'ok': bool(ok), 'segundos': seg,
                       'fala': fala, 'recusados': r.get('recusados'), 'css': e['css'], 'parametros': e['parametros']})
        print('%s | %s | mudou=%s | %.1f s | %s' % ('OK ' if ok else 'ERRO', pedido, mudou, seg, fala), flush=True)
    falsos = [t for t in NAO_SAO if bim_tela.e_pedido_de_tela(t)]
    print('frases comuns tomadas por pedido de tela:', falsos, flush=True)
    certos_extra = len(NAO_SAO) - len(falsos)
    anotados = open(os.environ['BIM_TELA_PEDIDOS'], encoding='utf-8').read() if os.path.exists(os.environ['BIM_TELA_PEDIDOS']) else ''
    resumo = {'modelo': modelo, 'certos': certos, 'total': len(PEDIDOS), 'linhas': linhas, 'pedidos_anotados': anotados,
              'frases_comuns_certas': certos_extra, 'frases_comuns_total': len(NAO_SAO), 'falsos_pedidos': falsos}
    with open(os.path.join(SAIDA, 'tela.json'), 'w', encoding='utf-8') as fh:
        json.dump(resumo, fh, ensure_ascii=False, indent=1)
    L = ['# Tela que o BIM ajusta sozinho: teste com o modelo de verdade', '',
         'Gerado por `testes\\teste_tela.py` em %s. Modelo: **%s**. Acertos: **%d de %d**.' % (time.strftime('%d/%m/%Y %H:%M'), modelo, certos, len(PEDIDOS)), '',
         '| Pedido | Devia mudar | Mudou | Certo | Segundos | O que o BIM disse |', '| --- | --- | --- | --- | --- | --- |']
    for x in linhas:
        L.append('| %s | %s | %s | %s | %s | %s |' % (x['pedido'], 'sim' if x['deve_mudar'] else 'não', 'sim' if x['mudou'] else 'não',
                                                      'sim' if x['ok'] else '**NÃO**', x['segundos'], str(x['fala']).replace('|', '/')))
    L += ['', 'Frases comuns que NÃO são pedido de tela: %d de %d reconhecidas certo%s.' % (certos_extra, len(NAO_SAO),
          '' if not falsos else ' (erradas: ' + '; '.join(falsos) + ')'),
          '', '## Pedidos que ele anotou por não conseguir', '', anotados or '(nenhum)']
    with open(os.path.join(SAIDA, 'RELATORIO.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print('ACERTOS: %d de %d' % (certos, len(PEDIDOS)))
    print('FIM')


if __name__ == '__main__':
    main()
