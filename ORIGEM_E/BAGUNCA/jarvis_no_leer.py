# -*- coding: utf-8 -*-
"""O Leer V1 na bateria JARVIS 106 (Claude, 10/11/2026). Régua e perguntas NÃO foram escritas para esta peça: é a prova de fora.
Usa a mesma função de conferência da bateria do Nerael (FORJA/MAPA_RECONEXAO/rodar_bateria.py: conferir).
Item com imagem ou com artefato (arquivo gerado) conta como reprovado: o Leer ainda não tem essas regiões.
Banco de prova separado, apagado no fim. Saída: resultado_jarvis_no_leer.json."""
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MR = Path(r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\MAPA_RECONEXAO')
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(MR))
import leer as LE  # noqa: E402
import rodar_bateria as RBN  # noqa: E402

BANCO = AQUI / '_prova_jarvis_LEER.db'


def limpar():
    for suf in ('', '-wal', '-shm'):
        p = Path(str(BANCO) + suf)
        if p.exists():
            p.unlink()


def main():
    bat = json.loads((MR / 'jarvis20_ampliado.json').read_text(encoding='utf-8'))
    limpar()
    L = LE.Leer(BANCO, conversa='jarvis')
    out, t0 = [], time.time()
    for m in bat['mensagens']:
        if m.get('imagem') or m.get('artefato'):
            out.append({'id': m['id'], 'grupo': m.get('grupo', m.get('dim')), 'texto': m['texto'], 'resposta': '(não rodado: pede imagem ou arquivo gerado)',
                        'ok': False, 'motivo': 'sem região de percepção/artefato', 'ms': 0, 'skill': None})
            continue
        r = L.turno(m['texto'])
        ok = RBN.conferir(m, r, {})
        out.append({'id': m['id'], 'grupo': m.get('grupo', m.get('dim')), 'texto': m['texto'], 'resposta': r[:400], 'ok': ok, 'ms': L.ultimo['ms'], 'skill': L.ultimo['skill']})
    L.mem.con.close()
    limpar()
    grupos = {}
    for x in out:
        a, b = grupos.get(x['grupo'], (0, 0))
        grupos[x['grupo']] = (a + int(x['ok']), b + 1)
    n = sum(x['ok'] for x in out)
    rodados = [x for x in out if x['skill']]
    print(f'JARVIS no Leer: {n}/{len(out)} ({len(out) - len(rodados)} não rodados por pedirem imagem ou arquivo)')
    print('por grupo:', {k: f'{a}/{b}' for k, (a, b) in grupos.items()})
    print('mais lento:', max((x['ms'] for x in rodados), default=0), 'ms; tempo total', round(time.time() - t0, 1), 's')
    print('quem respondeu:', {s: sum(1 for x in rodados if x['skill'] == s) for s in sorted({x['skill'] for x in rodados})})
    print('acertos:', [x['id'] for x in out if x['ok']])
    (AQUI / 'resultado_jarvis_no_leer.json').write_text(json.dumps({'versao': LE.VERSAO, 'bateria': bat.get('versao'), 'ok': n, 'total': len(out),
                                                                 'por_grupo': {k: f'{a}/{b}' for k, (a, b) in grupos.items()}, 'itens': out}, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
