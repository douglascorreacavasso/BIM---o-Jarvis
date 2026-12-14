# -*- coding: utf-8 -*-
"""Fala das instruções e dos trechos com as vozes do HIPNO·LAB (Claude, 02/12/2026).

O botão "Ouvir" pede uma fala. A primeira resposta sai na hora com a voz do Windows que o HIPNO·LAB
já usa (Maria para a feminina, Daniel para a masculina). Em seguida, uma fila de fundo refaz a mesma fala
com a voz neural do HIPNO·LAB (Nova feminina, Aaron masculino) SÓ quando a trava de processo pesado
estiver livre (regra do revezamento da vaga pesada). Quando a neural fica pronta, ela passa a ser a usada.
Tudo fica guardado em cache_fala/ (o mesmo texto não é sintetizado duas vezes).
"""
from __future__ import annotations
import hashlib
import os
import re
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
try:
    from . import repeticao as REP
except ImportError:            # rodando solto
    import repeticao as REP
PASTA = os.environ.get("FEITICO_CACHE_FALA") or os.path.join(AQUI, "cache_fala")
GENEROS = {
    "feminina": {"neural": "xtts_nova", "reserva": "feminina", "nome": "Nova (feminina, HIPNO·LAB)", "nome_reserva": "Maria (feminina, HIPNO·LAB)"},
    "masculina": {"neural": "xtts_aaron", "reserva": "masculina_hipnose", "nome": "Aaron (masculina, HIPNO·LAB)", "nome_reserva": "Daniel (masculina, HIPNO·LAB)"},
}
VELOCIDADE = 112
_LK = threading.Lock()
PEDIDOS: dict[str, dict] = {}
_PEND_NEURAL: dict[str, tuple] = {}       # id -> (texto, genero)
_TTS = None


def ligar(tts_mod):
    """mantido por compatibilidade: a voz vem da peça comum VOZ_PRONTA (clipes prontos); o TTS do Windows não é mais usado."""
    global _TTS
    _TTS = tts_mod


def spec(g: str) -> dict:
    """'feminina'/'masculina' ou o id de qualquer voz do HIPNO·LAB (para a lista de vozes ouvir cada uma)."""
    if g in GENEROS:
        return GENEROS[g]
    P = (_TTS.PERFIS if _TTS else {}).get(g)
    if not P:
        return GENEROS["feminina"]
    rot = P.get("rotulo", g)
    res = g if P.get("motor") != "xtts" else ("feminina" if P.get("genero") == "female" else "masculina_hipnose")
    return {"neural": g if P.get("motor") == "xtts" else None, "reserva": res, "nome": rot, "nome_reserva": rot if res == g else rot + " (reserva do Windows até a placa ficar livre)"}


def limpar(texto: str) -> str:
    """tira as marcas do roteiro para a voz não ler colchetes nem chaves."""
    t = REP.expandir(texto or "", " ... ")           # «Diga três vezes: X» vira X dito três vezes (o guia FAZ, não lê a instrução)
    t = re.sub(r"\[\s*pausa[^\]]*\]", " ", t, flags=re.I)
    t = t.replace("{", "").replace("}", "").replace("«", "").replace("»", "")
    t = re.sub(r"[#*_`>|]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def chave(texto: str, genero: str, lento: bool = False) -> str:
    return hashlib.sha1((genero + "|" + ("L|" if lento else "") + limpar(texto) + "|t2").encode("utf-8")).hexdigest()[:16]


# ---- tratamento da voz (06/12/2026, doug: "extremamente robotizada, não foi nem um pouco tratada")
# Cadeia suave do efeitos_voz (FFmpeg): calor nos graves, menos aspereza, compressão leve, um pouco de sala (reverb curto).
# Depois volume nivelado (−19 LUFS, mais baixo que o áudio final porque o guia fala perto do ouvido) com teto de pico.
TRATAMENTO = {"corpo": 2.5, "presenca": -1.2, "lp": 9500, "comp": 35, "reverb": 14}


def tratar_wav(caminho: str) -> bool:
    try:
        import numpy as np
        from . import efeitos_voz as FX, loudness as LD
        x = FX._wav_ler(caminho)
        if x is None or len(x) < 2000:
            return False
        y = FX.aplicar(x, dict(TRATAMENTO))
        try:
            lu = LD.lufs_integrado(y, FX.SR)
            if lu > -70:
                y = y * np.float32(10 ** ((-19.0 - lu) / 20.0))
        except Exception:
            pass
        pico = float(np.max(np.abs(y))) or 1.0
        if pico > 0.89:
            y = y * np.float32(0.89 / pico)
        FX._wav_escrever(y.astype(np.float32), caminho)
        return True
    except Exception as e:
        print("[fala] tratamento não aplicado:", str(e)[:120])
        return False


# ------------------------------------------------------------------------------------------------------------------
# 06/12/2026 (URGENTE, doug: "a voz atual está um lixo, troque por uma das vozes que a gente já extraiu"):
# a voz do Windows (Maria/Daniel) NÃO é mais usada em lugar nenhum do Feitiço. A voz agora é a da peça comum VOZ_PRONTA
# (E:\PROJETOS\_COMUM\VOZ_PRONTA): clipes feitos antes com a voz validada das rodadas 3 e 4 do HIPNO·LAB, no processo ajustado da rodada 4.
# Se o clipe ainda não existe, o texto entra na fila de geração e a tela mostra "voz em preparo". Nada soa com voz robótica.
import sys as _sys
_sys.path.insert(0, r"E:\PROJETOS\_COMUM\VOZ_PRONTA")
import voz_pronta as VP  # noqa: E402

_ARQ: dict = {}


def _voz_nome(genero: str) -> str:
    return (VP.config().get(genero if genero in ("feminina", "masculina") else "feminina") or {}).get("voz", "voz ajustada")


def estado(fid: str) -> dict:
    with _LK:
        p = dict(PEDIDOS.get(fid) or {})
    if not p:
        return {"id": fid, "estado": "desconhecida"}
    if p.get("estado") != "pronta" and p.get("_t"):
        arq = VP.caminho(p["_t"], p["genero"])
        if arq:
            with _LK:
                _ARQ[fid] = arq
                PEDIDOS[fid].update(estado="pronta", neural=True)
            p.update(estado="pronta", neural=True)
        else:
            p["na_fila"] = len(VP.pendentes())
    p.pop("_t", None)
    return p


def arquivo(fid: str):
    return _ARQ.get(fid)


def pedir(texto: str, genero: str = "feminina", lento: bool = False, so_neural: bool = False, prioridade: int = 5) -> dict:
    if genero not in ("feminina", "masculina"):
        genero = "feminina"
    t = limpar(texto)
    if not t:
        raise ValueError("não há texto para falar")
    if len(t) > 4000:
        t = t[:4000]
    fid = chave(t, genero, lento)
    arq = VP.caminho(t, genero)
    with _LK:
        if arq:
            _ARQ[fid] = arq
            PEDIDOS[fid] = {"id": fid, "genero": genero, "lento": lento, "estado": "pronta", "neural": True, "voz": _voz_nome(genero), "erro": None, "_t": t}
        else:
            VP.pedir(t, genero, prioridade)
            PEDIDOS[fid] = {"id": fid, "genero": genero, "lento": lento, "estado": "preparando", "neural": False, "voz": _voz_nome(genero) + " (voz em preparo)", "erro": None, "_t": t}
    return estado(fid)


def trava_livre() -> bool:
    try:
        import json
        d = json.load(open(r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\TRAVA_PROCESSO_PESADO.json", encoding="utf-8"))
        return not d.get("dono")
    except (OSError, ValueError):
        return True


def pendentes_neurais() -> int:
    return len(VP.pendentes())


def aquecer(falas, genero="feminina", prioridade=5):
    """põe na fila de geração da voz pronta os trechos que o guia vai falar."""
    n = 0
    for f in falas:
        try:
            VP.pedir(limpar(f["texto"]), genero, prioridade)
            n += 1
        except Exception:
            pass
    return n
