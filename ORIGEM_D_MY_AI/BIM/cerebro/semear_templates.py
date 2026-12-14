# -*- coding: utf-8 -*-
"""
semear_templates.py — planta NÓS-TEMPLATE no cérebro (a frase vira DADO, não código).

O motor tem um mecanismo GENÉRICO (aplicar_templates_do_cerebro) que lê estes nós e
monta a fala. Aqui a gente só adiciona os nós ao grafo — nenhuma frase mora no motor.
Cada template é um nó comum, com campos:
    _template_gatilho : padrão de entrada com {slots}
    _template_saida   : frase de saída com {slots}   ({rel:a,b} = vizinho comum no grafo)
    _template_saida_vazio (opcional): quando o slot computado não resolve

Uso:
    python semear_templates.py ../cerebro_lab.json ../cerebro_com_templates.json

Depois:
    python motor.py "o que o cachorro e o gato tem em comum" ../cerebro_com_templates.json
"""

import json
import sys

# Estes são DADOS (poderiam vir de um arquivo, de você digitando, ou o próprio cérebro
# criando com o tempo). O motor não conhece nenhuma dessas frases.
TEMPLATES = [
    {
        "id": "TMPL_comum",
        "text": "[TEMPLATE] o que {a} e {b} tem em comum",
        "camada": "gramatica",
        "_template_gatilho": "o que {a} e {b} tem em comum",
        # {rel_plural:a,b} = vizinho comum PLURALIZADO pelas regras do cérebro (CONFIG_MORFOLOGIA)
        "_template_saida": "o que {a} e {b} têm em comum é que os dois são {rel_plural:a,b}",
        "_template_saida_vazio": "não sei ainda o que {a} e {b} têm em comum",
    },
    {
        # frase PROPOSITALMENTE distinta -> prova que a fala veio do DADO, não do código herdado
        "id": "TMPL_relacao",
        "text": "[TEMPLATE] {a} tem a ver com {b}",
        "camada": "gramatica",
        "_template_gatilho": "{a} tem a ver com {b}",
        "_template_saida": "sim: {a} e {b} se ligam por {rel:a,b} — foi isso que aprendi no meu grafo",
        "_template_saida_vazio": "ainda não achei ligação entre {a} e {b} no meu grafo",
    },
    {
        "id": "TMPL_oque_e",
        "text": "[TEMPLATE] o que e {a}",
        "camada": "gramatica",
        "_template_gatilho": "o que e {a}",
        "_template_saida": "{a} é {viz1:a}",
        "_template_saida_vazio": "ainda não sei direito o que é {a}",
    },
]

# [CONFIG_MORFOLOGIA] — as regras de plural/conjugação que ANTES estavam hardcoded no motor.
# Agora são DADO no cérebro: o motor só aplica. Cada regra é [padrao_regex, substituicao];
# aplicadas em ordem, a primeira que casar vale. \\1 = grupo capturado.
CONFIG_MORFOLOGIA = {
    "id": "[CONFIG_MORFOLOGIA]",
    "text": "[CONFIG_MORFOLOGIA]",
    "camada": "config",
    "_plural_excecoes": {"metal": "metais", "mao": "mãos", "pao": "pães"},
    "_plural_regras": [
        ["ão$", "ões"], ["al$", "ais"], ["el$", "éis"], ["ol$", "óis"],
        ["m$", "ns"], ["([rz])$", "\\1es"], ["([aeiou])$", "\\1s"], ["$", "s"],
    ],
    "_conj3pl_excecoes": {"e": "são", "tem": "têm", "vai": "vão", "faz": "fazem",
                          "ve": "veem", "poe": "põem", "da": "dão", "esta": "estão", "vem": "vêm"},
    "_conj3pl_regras": [
        ["ar$", "am"], ["(er|ir)$", "em"], ["a$", "am"], ["e$", "em"],
    ],
}

_CAMPOS_BASE = {
    "acumulador": 0, "threshold": 5, "mass": 20, "_disparos": 0,
    "_valencia_pos": 0, "_valencia_neg": 0, "_homeostase": 0.05,
    "_grau_entrada": 1, "_contraste": 2, "_saturacao": 300,
    "_profundidade": "superficial", "_regime": "leve", "_freq_banda": 3.0,
    "_plasticidade": 0.05, "_decay_regime": 0.99, "_tipo_cognitivo": "estrutura",
    "_criado_por": "semear_templates",
}


def semear(caminho_entrada, caminho_saida):
    with open(caminho_entrada, "r", encoding="utf-8") as f:
        cerebro = json.load(f)
    ids = {n["id"] for n in cerebro["nodes"]}
    add = 0
    a_plantar = [dict(_CAMPOS_BASE, **t) for t in TEMPLATES]
    a_plantar.append(dict(_CAMPOS_BASE, **CONFIG_MORFOLOGIA))  # regras de morfologia = dado
    for no in a_plantar:
        if no["id"] in ids:
            cerebro["nodes"] = [no if n["id"] == no["id"] else n for n in cerebro["nodes"]]
        else:
            cerebro["nodes"].append(no)
            add += 1
    with open(caminho_saida, "w", encoding="utf-8") as f:
        json.dump(cerebro, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(TEMPLATES)} template(s) + 1 config de morfologia semeados ({add} novo(s)) -> {caminho_saida}")
    print("O motor não ganhou nenhuma frase nem regra; tudo está nos nós do cérebro.")


if __name__ == "__main__":
    ent = sys.argv[1] if len(sys.argv) > 1 else "../cerebro_lab.json"
    sai = sys.argv[2] if len(sys.argv) > 2 else "../cerebro_com_templates.json"
    semear(ent, sai)
