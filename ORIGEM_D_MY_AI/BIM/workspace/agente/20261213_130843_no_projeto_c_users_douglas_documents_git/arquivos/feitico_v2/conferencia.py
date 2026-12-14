# -*- coding: utf-8 -*-
"""Conferência de um roteiro ANTES de gerar o áudio. O que for bloqueio impede a geração.
Escrito pelo Claude, 01/12/2026. Regras: marca sem preencher, chaves, pausas, colchetes, saída, fala sem voz,
palavras de dano, caracteres inválidos. Devolve também uma estimativa de duração."""
from __future__ import annotations
import re
import unicodedata

from . import expressao as EX

_RE_PAUSA = re.compile(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]", re.I)
_RE_SO_PAUSA = re.compile(r"^\s*\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]\s*$", re.I)
_RE_MARCA = re.compile(r"«[^»\n]{0,40}»?|»")
_RE_MARCA_LIT = re.compile(r"[\[\{<%]\s*(ALVO|FRASE|IMAGEM|NOME|TODO|XXX)\s*[\]\}>%]|\b(TODO|XXX|LOREM)\b")
_RE_CONTROLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f�]")
_RE_INVIS = re.compile(r"[​‌‍⁠﻿]")

# Mal desejado a alguém: BLOQUEIA a geração (texto sem acento e em minúsculas na comparação).
_DANO = [
    r"\bmorr(a|am|ra)\s+(ele|ela|essa|esse|logo|de vez)\b", r"\bque\s+(ele|ela|essa pessoa|aquela pessoa)\s+morra\b",
    r"\bmat(e|ar|em)\s+(ele|ela|essa pessoa|aquela pessoa|esse|essa)\b",
    r"\badoec(a|am)\b", r"\bque\s+(ele|ela)\s+(adoeca|sofra|perca tudo|va a falencia|fique doente|fique louco|fique louca)\b",
    r"\bse\s+machuqu(e|em)\b", r"\bapodre(ca|cam)\b", r"\bdefinh(e|em)\b", r"\benlouque(ca|cam)\b",
    r"\bfracass(e|em)\s+(ele|ela)\b",
    r"\bdestru(a|ir)\s+(a vida|a saude|a familia|o corpo)\s+d(ele|ela)\b", r"\bcausar?\s+(dor|doenca|morte|acidente)\s+(a|em|para)\s+(ele|ela|alguem)\b",
]
_RE_DANO = [re.compile(p, re.I) for p in _DANO]

_RE_SAIDA = re.compile(
    r"abra os olhos|olhos abertos|abrir os olhos|abra os seus olhos|volte|voltar|voltando|desperto|despert|durma|dorme|dormir|"
    r"sono vir|deixe o sono|pode ficar|assim [ée]\b|feche o trabalho|encerr|esquec|apague|apaga|agrade[cç]a|descanse|boa noite|"
    r"o trabalho est[aá] (feito|guardado)|isso [ée] tudo|a calma desta", re.I)
_RE_ENTRADA = re.compile(r"respir|feche os olhos|fechar os olhos|sente-se|sentado|deite|deitado|atenção|atencao|relax|corpo|olhos|posição|posicao|pés|pes\b", re.I)


def _sem_acento(t):
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()


def _linha(texto, pos):
    return texto.count("\n", 0, pos) + 1


def _trecho(texto, a, b=None, raio=24):
    b = a + 1 if b is None else b
    return texto[max(0, a - raio):b + raio].replace("\n", " / ")[:90]


def _add(lst, codigo, msg, texto, pos, fim=None):
    lst.append({"codigo": codigo, "mensagem": msg, "linha": _linha(texto, pos), "trecho": _trecho(texto, pos, fim)})


def _num(x, padrao):
    try:
        return float(x)
    except (TypeError, ValueError):
        return padrao


def estimar_duracao(texto, velocidade=112, pausa_entre=3.0, entrada_s=4.0, saida_s=6.0):
    """Estimativa em segundos: palavras / ritmo + pausas explícitas + pausa entre falas + entrada e saída."""
    blocos = [b.strip() for b in re.split(r"\n\s*\n", (texto or "").replace("\r", "")) if b.strip()]
    pausas = 0.0
    n_falas = palavras = 0
    for b in blocos:
        m = _RE_SO_PAUSA.match(b)
        if m:
            pausas += float(m.group(1).replace(",", "."))
            continue
        n_falas += 1
        for p in _RE_PAUSA.finditer(b):
            pausas += float(p.group(1).replace(",", "."))
        pausas += 1.2 * b.count("...")
        palavras += len(re.findall(r"\w+", _RE_PAUSA.sub(" ", b)))
    ppm = max(60.0, float(velocidade) * 1.12)           # a XTTS fala um pouco mais rápido que a escala em palavras/min
    voz_s = palavras / ppm * 60.0
    total = voz_s + pausas + n_falas * float(pausa_entre) + entrada_s + saida_s
    return {"palavras": int(palavras), "falas": int(n_falas), "pausas_s": round(pausas, 1), "voz_s": round(voz_s, 1),
            "duracao_estimada_s": round(total, 1)}


def conferir(texto, vozes=None, voz=None, fundos=None, fundo=None, velocidade=None, pausa_entre=None, exigir_saida=True):
    """Devolve {ok, bloqueios, avisos, resumo}. ok = não há nenhum bloqueio."""
    bl, av = [], []
    t = (texto or "").replace("\r", "")
    if not t.strip():
        bl.append({"codigo": "TEXTO_VAZIO", "mensagem": "O texto está vazio.", "linha": 1, "trecho": ""})
        return {"ok": False, "bloqueios": bl, "avisos": av, "resumo": estimar_duracao("")}
    for m in _RE_CONTROLE.finditer(t):
        _add(bl, "CARACTERE_INVALIDO", "Caractere de controle ou símbolo quebrado (a voz leria errado).", t, m.start())
    for m in _RE_INVIS.finditer(t):
        _add(av, "CARACTERE_INVISIVEL", "Caractere invisível (espaço de largura zero); será ignorado.", t, m.start())
    for m in _RE_MARCA.finditer(t):
        _add(bl, "MARCA_VAZIA", "Marca «…» sem preencher: a voz leria o texto da marca.", t, m.start(), m.end())
    for m in _RE_MARCA_LIT.finditer(t):
        _add(bl, "MARCA_VAZIA", "Marcador de preenchimento esquecido (ALVO, FRASE, IMAGEM, TODO…).", t, m.start(), m.end())
    # marcações de fala (06/12/2026): (efeito: texto), {efeito: bloco aninhado}, (texto)[efeito], sons [sino], | e [2s]
    ex = EX.analisar(t)
    for e in ex["erros"]:
        bl.append({"codigo": e["codigo"], "mensagem": e["mensagem"], "linha": e["linha"], "trecho": e["trecho"]})
    if ex["usa"]:
        for n in ex["nos"]:
            if n["t"] == "pausa" and not n.get("pontos") and (n["s"] <= 0 or n["s"] > 300):
                bl.append({"codigo": "PAUSA_FORA_DA_FAIXA", "mensagem": "Pausa precisa ficar entre 0,1 e 300 segundos.", "linha": 0, "trecho": str(n["s"])})
            if n["t"] == "pausa" and not n.get("pontos") and 120 < n["s"] <= 300:
                av.append({"codigo": "PAUSA_LONGA", "mensagem": f"Pausa de {n['s']:g} s: confira se é isso mesmo.", "linha": 0, "trecho": ""})
            if n["t"] == "fala":
                m = re.search(r"\[[^\[\]]*\]", n["texto"])
                if m:
                    bl.append({"codigo": "COLCHETE_DESCONHECIDO", "mensagem": "Colchetes que não são pausa, som nem efeito seriam lidos em voz alta.", "linha": n.get("linha", 0), "trecho": m.group(0)[:60]})
                elif "[" in n["texto"] or "]" in n["texto"]:
                    bl.append({"codigo": "PAUSA_QUEBRADA", "mensagem": "Colchete '[' ou ']' sem par.", "linha": n.get("linha", 0), "trecho": n["texto"][:60]})
    else:
        # chaves {comando embutido}
        prof, ini = 0, 0
        for i, ch in enumerate(t):
            if ch == "{":
                if prof > 0:
                    _add(bl, "CHAVE_ANINHADA", "Chave '{' aberta dentro de outra chave.", t, i)
                else:
                    ini = i
                prof += 1
            elif ch == "}":
                if prof == 0:
                    _add(bl, "CHAVE_FECHADA_SOBRANDO", "Chave '}' sem abertura.", t, i)
                else:
                    prof -= 1
                    if prof == 0:
                        miolo = t[ini + 1:i]
                        if not miolo.strip():
                            _add(bl, "CHAVE_VAZIA", "Comando embutido {} vazio.", t, ini, i + 1)
                        elif re.search(r"\n\s*\n", miolo):
                            _add(bl, "CHAVE_ABERTA", "Comando embutido atravessa um parágrafo.", t, ini, i + 1)
        if prof > 0:
            _add(bl, "CHAVE_ABERTA", "Chave '{' aberta e nunca fechada.", t, ini)
        # colchetes e pausas
        i = -1
        while i + 1 < len(t):
            i += 1
            ch = t[i]
            if ch == "[":
                fim = t.find("]", i)
                quebra = t.find("\n", i)
                if fim == -1 or (quebra != -1 and quebra < fim):
                    _add(bl, "PAUSA_QUEBRADA", "Colchete '[' sem fechar.", t, i)
                    continue
                marca = t[i:fim + 1]
                i = fim                                   # o ']' desta marca já foi consumido
                m = _RE_PAUSA.fullmatch(marca)
                if not m:
                    if re.match(r"\[\s*paus", marca, re.I):
                        _add(bl, "PAUSA_QUEBRADA", "Marca de pausa escrita errada (o certo é [pausa 5]).", t, i, fim + 1)
                    else:
                        _add(bl, "COLCHETE_DESCONHECIDO", "Colchetes que não são pausa seriam lidos em voz alta.", t, i, fim + 1)
                else:
                    v = float(m.group(1).replace(",", "."))
                    if v <= 0 or v > 300:
                        _add(bl, "PAUSA_FORA_DA_FAIXA", "Pausa precisa ficar entre 0,1 e 300 segundos.", t, i, fim + 1)
                    elif v > 120:
                        _add(av, "PAUSA_LONGA", f"Pausa de {v:g} s: confira se é isso mesmo.", t, i, fim + 1)
            elif ch == "]":
                _add(bl, "PAUSA_QUEBRADA", "Colchete ']' sem abertura.", t, i)
    blocos = [b.strip() for b in re.split(r"\n\s*\n", t) if b.strip()]
    falas = [b for b in blocos if not _RE_SO_PAUSA.match(b)]
    if not falas:
        bl.append({"codigo": "SEM_FALA", "mensagem": "Só há pausas: nenhuma fala para a voz ler.", "linha": 1, "trecho": ""})
    # mesmo tamanho do original (cada letra vira a letra sem acento ou '?'), para a linha sair certa
    ts = "".join((lambda s: s if len(s) == 1 else "?")(_sem_acento(c)) for c in t).lower()
    vistos = []
    for rx in _RE_DANO:
        for m in rx.finditer(ts):
            if any(a <= m.start() < b or m.start() <= a < m.end() for a, b in vistos):
                continue                                  # a mesma frase só é apontada uma vez
            vistos.append((m.start(), m.end()))
            _add(bl, "PALAVRA_DE_DANO", "Trecho que deseja mal a alguém. O Feitiço Guiado não gera isso.", t, m.start(), m.end())
    if exigir_saida and falas:
        final = " ".join(falas[-2:])[-700:]
        if not _RE_SAIDA.search(final):
            bl.append({"codigo": "SEM_SAIDA", "mensagem": "O roteiro não tem uma saída (voltar, abrir os olhos, dormir, fechar o trabalho).",
                       "linha": _linha(t, max(0, len(t) - 1)), "trecho": final[-80:]})
    if falas and not _RE_ENTRADA.search(" ".join(falas[:4])[:1200]):
        av.append({"codigo": "SEM_ENTRADA", "mensagem": "Não há relaxamento no começo (respirar, fechar os olhos).", "linha": 1,
                   "trecho": falas[0][:80]})
    for b in falas:
        if len(b) > 900 and not re.search(r"[.!?…]", b[300:800]):
            av.append({"codigo": "FALA_LONGA", "mensagem": "Parágrafo longo sem pontuação: a voz pode se perder.",
                       "linha": _linha(t, t.find(b)), "trecho": b[:80]})
            break
    vis = {}
    for b in falas:
        if len(b) > 30:
            vis[b] = vis.get(b, 0) + 1
    for b, k in vis.items():
        if k >= 3:
            av.append({"codigo": "PARAGRAFO_REPETIDO", "mensagem": f"O mesmo parágrafo aparece {k} vezes.", "linha": _linha(t, t.find(b)), "trecho": b[:80]})
    if vozes is not None and voz is not None and voz not in vozes:
        bl.append({"codigo": "VOZ_INEXISTENTE", "mensagem": f"A voz '{voz}' não existe.", "linha": 0, "trecho": str(voz)})
    if fundos is not None and fundo is not None and fundo not in fundos:
        bl.append({"codigo": "FUNDO_INEXISTENTE", "mensagem": f"O fundo '{fundo}' não existe.", "linha": 0, "trecho": str(fundo)})
    if velocidade is not None:
        v = _num(velocidade, None)
        if v is None or not 60 <= v <= 200:
            bl.append({"codigo": "VELOCIDADE_FORA", "mensagem": "Velocidade fora de 60 a 200 palavras por minuto.", "linha": 0, "trecho": str(velocidade)})
    res = estimar_duracao(t, _num(velocidade, 112.0) if _num(velocidade, None) else 112.0, _num(pausa_entre, 3.0))
    if ex["usa"]:
        est = EX.estimar_s(t, _num(velocidade, 112.0) if _num(velocidade, None) else 112.0, _num(pausa_entre, 3.0))
        if est is not None:
            res["duracao_estimada_s"] = round(est, 1)
            res["expressao"] = True
    if res["duracao_estimada_s"] > 90 * 60:
        av.append({"codigo": "MUITO_LONGO", "mensagem": "Áudio de mais de 90 minutos.", "linha": 0, "trecho": ""})
    return {"ok": not bl, "bloqueios": bl, "avisos": av, "resumo": res}
