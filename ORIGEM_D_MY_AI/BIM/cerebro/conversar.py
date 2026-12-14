# -*- coding: utf-8 -*-
"""
conversar.py — conversar com o cérebro em Python e ENSINAR por correção.

O motor só calcula; o aprendizado fica nos NÓS e ARESTAS. Aqui você fala, o cérebro
responde, e quando você corrige (ex.: "na verdade é...", "está errado, ..."), ele
aprende: pune o caminho do turno anterior e reforça o novo — e mostra o que mudou
DENTRO do cérebro. No fim, /salvar grava o aprendizado de volta no JSON.

Uso:
    python conversar.py [caminho_cerebro.json]

Comandos dentro da conversa:
    /salvar [arquivo.json]   grava o cérebro aprendido (default: cerebro_aprendido.json)
    /sair                    encerra
Qualquer outra linha é falada ao cérebro. Frases de correção disparam o aprendizado:
    errado | na verdade | corrige | corrija | deveria | está errado | ajust | nao e assim
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

from motor import Cerebro, orr


def _sums(c):
    vp = sum(n.get("_valencia_pos") or 0 for n in c.nodes)
    vn = sum(n.get("_valencia_neg") or 0 for n in c.nodes)
    return vp, vn, len(c.edges)


def main():
    caminho = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "cerebro_lab.json")
    c = Cerebro(caminho)
    print("Cérebro pronto. Fale com ele. (/salvar para gravar o aprendizado, /sair para sair)\n")

    while True:
        try:
            linha = input("você> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not linha:
            continue
        if linha == "/sair":
            break
        if linha.startswith("/salvar"):
            partes = linha.split(maxsplit=1)
            destino = partes[1].strip() if len(partes) > 1 else os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "..", "cerebro_aprendido.json")
            c.salvar(destino)
            print(f"[cérebro salvo em {destino} — com o que aprendeu]\n")
            continue

        vp0, vn0, e0 = _sums(c)
        r = c.turno(linha, retornar_aprendizado=True)
        print(f"cérebro> {r['fala']}")
        apr = r.get("aprendeu")
        if apr:
            vp1, vn1, e1 = _sums(c)
            print(f"   [APRENDEU no cérebro] puniu {len(apr['puniu'])} arestas do caminho errado, "
                  f"reforçou {len(apr['reforcou'])}, criou {len(apr['criou'])} sinapse(s) nova(s)")
            print(f"   valência+ {vp0}→{vp1}  valência- {vn0}→{vn1}  arestas {e0}→{e1}")
        print()


if __name__ == "__main__":
    main()
