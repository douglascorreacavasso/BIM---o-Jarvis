# -*- coding: utf-8 -*-
"""Gera os roteiros .md do Feitiço Guiado a partir das técnicas descritas em
livros_base.py, esotericos.py e popular.py (escrito por Claude, 15/11/2026).

Cada técnica tem um núcleo (texto próprio, não copiado dos livros) e várias
intenções. Roteiro = entrada (relaxamento) + núcleo com a intenção + saída.

Uso:  python -X utf8 roteiros_fonte\\gerar.py
Só apaga/regrava os arquivos que ele mesmo gerou (lista em gerados.txt).
Também escreve tabela_fontes.md (a tabela que vai no LEIA-ME).
"""
import os, re, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(AQUI)
ROT = os.path.join(PROG, "roteiros")
sys.path.insert(0, AQUI)

from livros_base import TECNICAS as T_BASE      # noqa: E402
from esotericos import TECNICAS as T_ESO        # noqa: E402
from popular import TECNICAS as T_POP           # noqa: E402
from prosperidade import TECNICAS as T_PROS     # noqa: E402  (06/12/2026: rituais de prosperidade)
from cipriano import TECNICAS as T_CIP          # noqa: E402  (07/12/2026: livro de São Cipriano)
from dunwich import TECNICAS as T_DUN          # noqa: E402  (07/12/2026: A Magia das Velas)
from simpatias import TECNICAS as T_SIM        # noqa: E402  (07/12/2026: compilação de simpatias do D:)
from simpatias2 import TECNICAS as T_SIM2      # noqa: E402  (07/12/2026: 2º lote das simpatias do D:)
from santola import TECNICAS as T_SAN          # noqa: E402  (07/12/2026: O Livro Mestre de Feitiços e Magias)
from hoodoo import TECNICAS as T_HOO           # noqa: E402  (07/12/2026: Livro de Magia Hoodoo Voodoo)
from hoodoo_brasil import TECNICAS as T_HBR    # noqa: E402  (07/12/2026: Hoodoo Brasil)
from eddie import TECNICAS as T_EDD            # noqa: E402  (07/12/2026: Feitiços e Encantos)
from apostila import TECNICAS as T_APO         # noqa: E402  (07/12/2026: Apostila Magias e Encantos)
from bruxaria_livros import TECNICAS as T_BRX  # noqa: E402  (07/12/2026: Livro das Sombras, Bíblia da Feitiçaria, Oberon, Cunningham)

PRIMEIRO_NUMERO = 9
PRIMEIRO_PROSPERIDADE = 323   # 317–322 são roteiros feitos à mão (não entram em gerados.txt); os de prosperidade começam depois

ENTRADAS = [
    """Sente-se num lugar onde ninguém vai te interromper. Coluna reta, ombros soltos.

Feche os olhos devagar...

Respire fundo pelo nariz [pausa 2] e solte pela boca, bem devagar.

Mais uma vez. Puxe o ar [pausa 2] e deixe ir.

[pausa 4]

Solte a testa. Solte o maxilar. Deixe a língua descansar.

Os ombros descem. As mãos ficam pesadas sobre as pernas.

[pausa 6]""",
    """Deite ou sente, do jeito que o seu corpo pedir. Feche os olhos.

Comece apenas notando a respiração. Você não precisa mudar nada. Só perceba o ar entrando... e saindo.

[pausa 6]

Agora conte comigo, por dentro. Puxe o ar em quatro tempos... um, dois, três, quatro.

Segure... um, dois.

Solte em seis tempos... um, dois, três, quatro, cinco, seis.

[pausa 8]

Mais algumas vezes, no seu ritmo. A cada saída do ar, o corpo fica um pouco mais pesado.

[pausa 12]""",
    """Feche os olhos e leve a atenção para os seus pés.

Sinta o peso deles. O contato com o chão.

Agora suba a atenção para as pernas... e deixe que relaxem.

O quadril... a barriga... o peito. Cada parte que você toca com a atenção se solta um pouco.

[pausa 5]

As costas... os braços... as mãos. O pescoço... o rosto... o alto da cabeça.

O corpo inteiro está pesado e quieto.

[pausa 8]""",
    """Antes de começar, deixe o dia lá fora. Imagine que você coloca tudo o que te preocupa dentro de uma caixa, fecha a tampa e deixa a caixa do lado de fora da porta.

Ela vai estar lá quando você voltar. Agora não é com ela.

[pausa 4]

Feche os olhos. Respire fundo... e solte.

Sinta o lugar onde você está. Os sons ao redor. A temperatura do ar na pele.

[pausa 5]

Cada som que chegar vai te levar ainda mais para dentro.

[pausa 6]""",
    """Feche os olhos.

Imagine que você está no alto de uma escada de dez degraus, uma escada larga, de pedra clara, iluminada por uma luz suave.

A cada degrau que eu contar, você desce, e fica mais calmo.

Dez... nove... oito.

Sete... seis... cinco.

Quatro... três... dois...

Um.

[pausa 4]

Você chegou embaixo. Aqui é silencioso e seguro.

[pausa 6]""",
    """Feche os olhos e faça três respirações longas.

Na primeira, solte o corpo.

[pausa 5]

Na segunda, solte os pensamentos.

[pausa 5]

Na terceira, solte qualquer pressa.

[pausa 5]

Agora você está aqui. Só aqui. Não há nenhum outro lugar onde precisar estar.

[pausa 6]""",
    """Feche os olhos e imagine uma luz morna, cor de mel, pousando no alto da sua cabeça.

Ela começa a escorrer devagar. Pela testa... pelos olhos... pelo rosto.

Desce pelo pescoço e pelos ombros, como água morna.

Escorre pelos braços até a ponta dos dedos. Desce pelo peito, pela barriga, pelas costas.

Pelas pernas... até os pés.

[pausa 5]

Por onde a luz passa, a tensão vai embora.

[pausa 8]""",
]

SAIDAS = [
    """[pausa 8]

Agora vamos voltar. Traga com você tudo o que foi feito aqui.

Respire fundo... mexa os dedos das mãos e dos pés.

Quando estiver pronto, abra os olhos.""",
    """[pausa 6]

O trabalho está feito. Ele continua agindo, mesmo quando você não pensa nele.

Eu vou contar de um a cinco. No cinco, você abre os olhos, desperto e bem.

Um... dois... três... quatro...

Cinco. Olhos abertos.""",
    """[pausa 6]

Agradeça por este momento. Agradeça a você, que separou esse tempo.

Respire fundo uma última vez... espreguice o corpo se quiser... e volte devagar.""",
    """[pausa 8]

Sinta de novo o peso do corpo. O chão. Os sons ao redor.

Feche o trabalho com uma frase só sua, dita por dentro: {Assim é.}

[pausa 3]

Abra os olhos quando quiser.""",
    """[pausa 6]

Deixe a imagem se apagar devagar, como uma vela que você assopra com carinho.

Você não precisa ficar pensando nisso. Esquecer também faz parte.

Respire fundo, mexa o corpo e abra os olhos.""",
]

SAIDA_SONO = [
    """[pausa 10]

Agora você não precisa voltar. Pode ficar aqui.

Deixe a minha voz ir ficando distante... cada vez mais distante...

O seu corpo sabe dormir. Deixe que ele faça isso.

[pausa 20]

Dorme... tranquilo...""",
    """[pausa 10]

Não há mais nada a fazer hoje. Tudo pode esperar até amanhã.

Afunde no travesseiro... cada respiração mais lenta... mais funda...

[pausa 20]

E deixe o sono vir.""",
]

FUNDO_CAT = {
    "Sono e descanso": "delta", "Rituais lunares": "templo", "Proteção": "templo", "Banimento": "templo",
    "Limpeza energética": "ruido_rosa", "Conexão espiritual": "templo", "Manifestação": "theta",
    "Prosperidade": "theta", "Abertura de caminhos": "theta", "Amor-próprio": "ruido_rosa",
    "Workflow": "alfa_iso", "Gestão": "alfa_iso", "Institucional": "alfa_iso", "Possibilidade": "theta",
    "Ataques": "templo", "Amarrar": "templo", "Desamarrar": "theta",
}

CAMPOS = ("ALVO", "FRASE", "IMAGEM")


def slug(t):
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "_", t).strip("_").lower()[:48]


def preencher(texto, it):
    for c in CAMPOS:
        texto = texto.replace("«" + c + "»", it.get(c.lower(), ""))
    if "«" in texto:
        raise ValueError("marca sem preencher: " + texto[texto.index("«"):][:30])
    return texto


def montar(tec, it, n):
    cat = it["categoria"]
    entrada = ENTRADAS[(n * 5 + len(tec["id"])) % len(ENTRADAS)]
    nucleo = preencher(tec["nucleo"].strip(), it)
    if it.get("extra"):
        nucleo += "\n\n" + it["extra"].strip()
    saida = (SAIDA_SONO[n % 2] if cat == "Sono e descanso" else
             it.get("saida") or tec.get("saida") or SAIDAS[(n * 3 + 1) % len(SAIDAS)])
    fundo = it.get("fundo") or tec.get("fundo") or FUNDO_CAT.get(cat, "theta")
    vel = 106 if cat == "Sono e descanso" else (116 if cat in ("Workflow", "Gestão", "Institucional") else 112)
    cab = (f"titulo: {it['titulo']}\ncategoria: {cat}\nvoz: xtts_ana\nfundo: {fundo}\n"
           f"velocidade: {vel}\npausa_entre: 3\n"
           f"tecnica: {tec['tecnica']}\nfonte: {tec['fonte']}\n---\n")
    corpo = entrada.strip() + "\n\n" + nucleo + "\n\n" + saida.strip() + "\n"
    return cab + corpo


def main():
    lista = os.path.join(AQUI, "gerados.txt")
    if os.path.exists(lista):
        for nome in open(lista, encoding="utf-8").read().split():
            p = os.path.join(ROT, nome)
            if os.path.exists(p):
                os.remove(p)
    nomes, linhas, n = [], [], PRIMEIRO_NUMERO
    titulos = set()
    for grupo, tecs in (("Livro-base", T_BASE), ("Esotérico", T_ESO), ("Magia popular", T_POP), ("Prosperidade", T_PROS), ("São Cipriano", T_CIP), ("Magia das Velas", T_DUN), ("Simpatias", T_SIM), ("Simpatias 2", T_SIM2), ("Livro Mestre", T_SAN), ("Hoodoo", T_HOO), ("Hoodoo Brasil", T_HBR), ("Feitiços e Encantos", T_EDD), ("Apostila Magias e Encantos", T_APO), ("Bruxaria moderna", T_BRX)):
        if grupo == "Prosperidade":
            n = max(n, PRIMEIRO_PROSPERIDADE)
        for tec in tecs:
            for it in tec["intencoes"]:
                if it["titulo"] in titulos:
                    raise ValueError("título repetido: " + it["titulo"])
                titulos.add(it["titulo"])
                nome = f"{n:03d}_{slug(it['titulo'])}.md"
                with open(os.path.join(ROT, nome), "w", encoding="utf-8", newline="\n") as f:
                    f.write(montar(tec, it, n))
                nomes.append(nome)
                linhas.append(f"| {n:03d} | {it['titulo']} | {it['categoria']} | {tec['tecnica']} | {tec['fonte']} |")
                n += 1
    with open(lista, "w", encoding="utf-8") as f:
        f.write("\n".join(nomes) + "\n")
    with open(os.path.join(AQUI, "tabela_fontes.md"), "w", encoding="utf-8") as f:
        f.write("| Nº | Roteiro | Categoria | Técnica | Fonte |\n|---|---|---|---|---|\n" + "\n".join(linhas) + "\n")
    print(f"{len(nomes)} roteiros gerados ({nomes[0]} a {nomes[-1]})")
    # 01/12/2026: depois de gerar, aplica as 20 entradas, as saídas e a mistura de vozes do HIPNO·LAB (feitico_v2),
    # senão cada nova geração voltaria às 7 entradas repetidas e a uma voz só.
    try:
        sys.path.insert(0, PROG)
        from feitico_v2 import aberturas as _AB
        n_alt = _AB.aplicar(_AB.planejar(ROT), os.path.join(PROG, "feitico_v2", "_backup_antes_aplicar_regerar"))
        print(f"feitico_v2: {n_alt} roteiros com entradas, saídas e vozes variadas")
    except Exception as e:                       # nunca impede a geração dos roteiros
        print("feitico_v2 não aplicado:", e)


if __name__ == "__main__":
    main()
