# -*- coding: utf-8 -*-
r"""Teste do CONSELHO de agentes do BIM com o modelo de verdade (Claude, 17/11/2026).

Roda o círculo de 6 agentes por 4 voltas (24 falas) no modelo local (BIM_MODELO, padrão gemma4:latest), no meio troca o
tema como se o doug tivesse falado, e mede: segundos por fala, tamanho das falas, repetição entre falas seguidas
(palavras em comum), quantas vezes o Juiz pediu para avisar o doug, e se o resumo do Juiz virou o tema da volta seguinte.
Grava em BIM_TESTE_SAIDA: RELATORIO.md (com o círculo inteiro, para o doug ler) e conselho.json. Termina com FIM.
O registro vai para uma pasta temporária (BIM_CONSELHO_PASTA), não para o E:\NERAEL_GEP.
"""
import json
import os
import re
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
SAIDA = os.environ.get('BIM_TESTE_SAIDA') or os.path.join(AQUI, 'saida_conselho')
os.makedirs(SAIDA, exist_ok=True)
os.environ.setdefault('BIM_CONSELHO_PASTA', tempfile.mkdtemp(prefix='bim_conselho_teste_'))
import bim_maestro   # noqa: E402
if os.environ.get('BIM_MODELO'):
    bim_maestro.MODELOS = [os.environ['BIM_MODELO']] + [m for m in bim_maestro.MODELOS if m != os.environ['BIM_MODELO']]
import bim_conselho  # noqa: E402

TEMA1 = 'o Douglas quer terminar o Nerael, a inteligência dele, mas não sabe por onde começar hoje'
TEMA2 = 'o Douglas disse: estou cansado, quero algo que me dê energia para trabalhar à noite'


def palavras(t):
    return set(w for w in re.findall(r'[a-zà-ÿ]{4,}', t.lower()))


def main():
    print('modelo:', bim_maestro.modelo_disponivel(), flush=True)
    bim_conselho.tema(TEMA1)
    evs, temas, virou, t0 = [], [], [], time.time()
    for i in range(24):
        if i == 12:
            bim_conselho.conversa_comecou()
            assert bim_conselho.passo() is None, 'o círculo devia pausar durante a conversa'
            bim_conselho.conversa_terminou()
            bim_conselho.tema(TEMA2)
            bim_conselho._estado['passo'] = 0          # depois da fala do doug o círculo recomeça pelo Socrático
        temas.append(bim_conselho._estado['tema'])
        ev = None
        for _ in range(2):
            ev = bim_conselho.passo()
            if ev:
                break
        if not ev:
            print('falha no passo', i, bim_conselho._estado['erro'], flush=True)
            continue
        evs.append(ev)
        if ev['agente'] == 'juiz':
            virou.append(bim_conselho._estado['tema'] == ev['texto'][:300])
        print('[%s] %.1f s: %s' % (ev['nome'], ev['segundos'], ev['texto']), flush=True)
    seg = [e['segundos'] for e in evs]
    rep = []
    for a, b in zip(evs, evs[1:]):
        pa, pb = palavras(a['texto']), palavras(b['texto'])
        if pa and pb:
            rep.append(len(pa & pb) / len(pa | pb))
    juizes = [e for e in evs if e['agente'] == 'juiz']
    avisos = bim_conselho.pegar_avisos()['avisos']
    resumo = {'modelo': evs[0]['modelo'] if evs else None, 'falas': len(evs), 'esperadas': 24,
              'segundos_total': round(time.time() - t0, 1),
              'segundos_por_fala': {'media': round(sum(seg) / max(1, len(seg)), 2), 'max': max(seg or [0]), 'min': min(seg or [0])},
              'palavras_por_fala': round(sum(len(e['texto'].split()) for e in evs) / max(1, len(evs)), 1),
              'repeticao_media_entre_falas': round(sum(rep) / max(1, len(rep)), 3),
              'voltas_completas': len(juizes), 'avisos_do_juiz': len(avisos),
              'tema_virou_resumo_do_juiz': bool(virou) and all(virou),
              'ordem_circular_ok': all(e['agente'] == bim_conselho.AGENTES[k % 6]['id'] for k, e in enumerate(evs[:12])),
              'eventos': evs, 'avisos': avisos}
    with open(os.path.join(SAIDA, 'conselho.json'), 'w', encoding='utf-8') as fh:
        json.dump(resumo, fh, ensure_ascii=False, indent=1)
    L = ['# Conselho de agentes do BIM: teste com o modelo de verdade', '',
         'Gerado por `testes\\teste_conselho.py` em %s. Modelo: **%s**.' % (time.strftime('%d/%m/%Y %H:%M'), resumo['modelo']), '',
         '| Medida | Valor |', '| --- | --- |',
         '| Falas | %d de 24 |' % resumo['falas'],
         '| Segundos por fala (média / máx.) | %s / %s |' % (resumo['segundos_por_fala']['media'], resumo['segundos_por_fala']['max']),
         '| Palavras por fala | %s |' % resumo['palavras_por_fala'],
         '| Repetição entre falas seguidas (0 = nada em comum) | %s |' % resumo['repeticao_media_entre_falas'],
         '| Voltas completas (Juiz falou) | %d |' % resumo['voltas_completas'],
         '| Avisos do Juiz para o doug | %d |' % resumo['avisos_do_juiz'],
         '| Ordem circular certa | %s |' % ('sim' if resumo['ordem_circular_ok'] else 'NÃO'), '',
         '## O círculo inteiro', '']
    volta = None
    for e in evs:
        if e['volta'] != volta:
            volta = e['volta']
            L += ['', '**Volta %d**' % volta, '']
        L.append('- **%s** (%.1f s): %s' % (e['nome'], e['segundos'], e['texto']))
    with open(os.path.join(SAIDA, 'RELATORIO.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print(json.dumps({k: v for k, v in resumo.items() if k not in ('eventos', 'avisos')}, ensure_ascii=False))
    print('FIM')


if __name__ == '__main__':
    main()
