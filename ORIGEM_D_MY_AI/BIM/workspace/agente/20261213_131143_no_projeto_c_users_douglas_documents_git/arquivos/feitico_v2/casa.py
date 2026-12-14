# -*- coding: utf-8 -*-
"""Modo "outra pessoa e casa": consentimento obrigatório, pessoa só como alias (pessoa_1), percurso cômodo a cômodo com aviso de vela
e exportação do áudio sem metadados do PC. Texto próprio do Claude (01/12/2026). Nome real nunca é gravado."""
from __future__ import annotations
import json
import os
import re
import subprocess
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(os.path.dirname(AQUI), "dados")
ARQ = os.path.join(PASTA, "consentimentos.jsonl")

MODOS = {
    "para_ela_ouvir": "Para ela ouvir: a pessoa vai ouvir o áudio, sabe e concordou.",
    "por_ela_a_distancia": "Por ela, à distância: uma prática simbólica sua, em favor dela, que sabe e concordou.",
    "casa": "Casa: percurso cômodo a cômodo, só com você ou com quem mora e concordou.",
}
# o que NUNCA é gerado, com ou sem consentimento
PROIBIDO = re.compile(r"\b(amarrar|dominar|obrigar|for[cç]ar|submeter|enfeiti[cç]ar|prender)\s+(a |o |à |ao )?(ele|ela|pessoa|marido|esposa|namorad[oa]|homem|mulher|ex)\b|"
                      r"\b(fazer|deixar)\b.{0,15}\b(ele|ela)\b.{0,15}\b(voltar|me amar|ficar comigo)\b", re.I)

COMODOS = {
    "sala": "Entre na sala. Passe devagar o olhar pelo ambiente. Imagine uma luz morna ocupando cada canto, e diga por dentro: {Aqui há paz.}",
    "cozinha": "Vá até a cozinha. Sinta o cheiro de comida, de água, de casa. Imagine a luz passando pelos armários e pela pia, deixando tudo leve e limpo.",
    "quarto": "Entre no quarto. Respire fundo. Imagine a luz suave sobre a cama, e o ar ficando calmo, bom para descansar.",
    "banheiro": "No banheiro, imagine a água levando embora o cansaço e a tensão do dia, e a luz deixando o lugar limpo e claro.",
    "entrada": "Na porta de entrada, pare um instante. Imagine uma luz firme e amiga em volta do batente, protegendo a casa de dentro para fora.",
    "quintal": "No quintal ou na varanda, olhe para o céu. Respire o ar de fora e imagine a luz espalhando calma por todo o terreno.",
}
AVISO_FOGO = "Se você usa vela ou defumador, acenda só com atenção, em local seguro, longe de cortina e papel, e NUNCA deixe aceso sem ninguém por perto. Apague antes de sair do cômodo."


def registrar(modo, alias, consentiu, arq=None):
    """Grava o consentimento. Sem consentimento marcado, recusa. O alias nunca pode parecer um nome real: só pessoa_N."""
    if modo not in MODOS:
        raise ValueError("modo inexistente")
    if modo != "casa" and not consentiu:
        raise PermissionError("sem o consentimento da pessoa não gero este áudio")
    if modo != "casa" and not re.fullmatch(r"pessoa_[0-9]{1,3}", alias or ""):
        raise ValueError("use um apelido neutro do tipo pessoa_1 (o nome real não é guardado)")
    arq = arq or ARQ
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    r = {"modo": modo, "alias": alias if modo != "casa" else None, "consentiu": True if modo != "casa" else None, "quando": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return r


def checar_texto(texto):
    """True se o texto tem pedido de dominar/obrigar alguém (bloqueia sempre)."""
    return bool(PROIBIDO.search(texto or ""))


def montar_percurso(comodos, intencao=""):
    """Texto de um percurso pela casa. Cada cômodo termina em pausa; o primeiro bloco traz o aviso de vela/defumador."""
    ok = [c for c in comodos if c in COMODOS]
    if not ok:
        raise ValueError("escolha pelo menos um cômodo")
    int_ = (intencao or "").strip()
    if checar_texto(int_):
        raise PermissionError("a intenção pede para dominar ou obrigar alguém; o Feitiço Guiado não gera isso")
    blocos = ["Antes de começar, um aviso de segurança. " + AVISO_FOGO, "[pausa 10]",
              "Fique de pé na porta de casa, e respire fundo três vezes.", "[pausa 6]"]
    if int_:
        blocos += ["A intenção deste percurso é esta, dita por dentro: " + int_.rstrip(".") + ".", "[pausa 6]"]
    for c in ok:
        blocos += [COMODOS[c], "[pausa 20]"]
    blocos += ["Volte à porta de entrada. Agradeça a casa. Respire fundo, mexa o corpo e volte a atenção para o lugar onde você está.",
               "Abra os olhos quando quiser, e confira se tudo o que foi aceso está apagado."]
    return "\n\n".join(blocos)


def exportar_sem_metadados(origem, destino, ffmpeg):
    """Copia o áudio sem tags (título, comentário, caminho do PC) e sem recodificar."""
    r = subprocess.run([ffmpeg, "-y", "-v", "error", "-i", origem, "-map_metadata", "-1", "-fflags", "+bitexact", "-c:a", "copy", destino],
                       capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode != 0 or not os.path.exists(destino):
        raise RuntimeError("não consegui exportar: " + r.stderr.decode("utf-8", "ignore")[:200])
    return destino
