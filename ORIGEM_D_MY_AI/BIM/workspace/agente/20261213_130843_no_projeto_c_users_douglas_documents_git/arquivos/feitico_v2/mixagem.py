# -*- coding: utf-8 -*-
"""Mixagem do Feitiço Guiado V2: ducking do fundo, fade, normalização em LUFS e limite de pico real.
Especificação própria (6 dB, ataque 80 ms, soltura 600 ms, ajustáveis); sem dependência de terceiros.
Escrito pelo Claude, 01/12/2026."""
from __future__ import annotations
import math
import numpy as np
from . import loudness as LD

ALVO_LUFS = -16.0
TETO_DBTP = -1.0


def _mono(x):
    return x if x.ndim == 1 else x.mean(axis=1)


def atividade_voz(voz, sr, quadro_ms=20, manter_ms=300):
    """Quadros (de quadro_ms) em que a voz fala. Devolve (ativo bool[q], quadro em amostras)."""
    q = max(1, int(sr * quadro_ms / 1000))
    m = _mono(np.asarray(voz, np.float32))
    nq = len(m) // q
    if nq == 0:
        return np.zeros(0, bool), q
    env = np.sqrt((m[:nq * q].reshape(nq, q).astype(np.float64) ** 2).mean(axis=1))
    env_db = 20 * np.log10(env + 1e-12)
    ref = np.percentile(env_db, 95)
    ativo = (env_db > max(ref - 30.0, -60.0))
    k = max(1, int(manter_ms / quadro_ms))               # segura a queda: pausa curta dentro da frase não "bombeia"
    if k > 1 and ativo.any():
        idx = np.flatnonzero(ativo)
        marca = np.zeros(nq + k, int)
        np.add.at(marca, idx, 1); np.add.at(marca, np.minimum(idx + k, nq + k - 1), -1)
        ativo = np.cumsum(marca)[:nq] > 0
    return ativo, q


def curva_ducking_db(voz, sr, db=6.0, ataque_ms=80.0, soltura_ms=600.0, quadro_ms=20):
    """Ganho do fundo em dB (<= 0) por amostra. Ataque e soltura = tempo para chegar a 95% do caminho."""
    ativo, q = atividade_voz(voz, sr, quadro_ms)
    n = len(voz)
    if len(ativo) == 0:
        return np.zeros(n, np.float32), 0.0
    ta, tr = ataque_ms / 3.0, soltura_ms / 3.0                  # constante de tempo: 95% em 3 tau
    ca, cr = math.exp(-quadro_ms / ta), math.exp(-quadro_ms / tr)
    g = np.zeros(len(ativo)); atual = 0.0
    alvo = np.where(ativo, -float(db), 0.0)
    for i, a in enumerate(alvo):
        c = ca if a < atual else cr
        atual = a + (atual - a) * c
        g[i] = atual
    t_q = (np.arange(len(g)) + 0.5) * q
    curva = np.interp(np.arange(n), t_q, g).astype(np.float32)
    return curva, float(ativo.mean())


def aplicar_ducking(voz, fundo, sr, db=6.0, ataque_ms=80.0, soltura_ms=600.0):
    """Devolve (fundo com ducking, curva em dB)."""
    if fundo is None:
        return None, None
    n = min(len(voz), len(fundo))
    curva, _ = curva_ducking_db(voz[:n], sr, db, ataque_ms, soltura_ms)
    ganho = (10.0 ** (curva / 20.0)).astype(np.float32)
    f = fundo[:n] * (ganho[:, None] if fundo.ndim == 2 else ganho)
    return f.astype(np.float32), curva


def fade(x, sr, entrada_s=0.0, saida_s=0.0):
    x = x.copy()
    n = len(x)
    if entrada_s > 0:
        m = min(n, int(entrada_s * sr))
        r = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, m))).astype(np.float32)
        x[:m] *= r[:, None] if x.ndim == 2 else r
    if saida_s > 0:
        m = min(n, int(saida_s * sr))
        r = (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, m))).astype(np.float32)
        x[n - m:] *= r[:, None] if x.ndim == 2 else r
    return x


def limitar(x, sr, teto_db=-1.5, antecipa_ms=3.0, soltura_ms=80.0):
    """Limitador de pico por blocos de 1 ms com antecipação; nunca sobe o ganho além do permitido."""
    x = np.asarray(x, np.float32)
    teto = 10.0 ** (teto_db / 20.0)
    b = max(1, int(sr / 1000))
    n = len(x); nb = -(-n // b)
    pico = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
    pad = np.zeros(nb * b, np.float32); pad[:n] = pico
    pb = pad.reshape(nb, b).max(axis=1)
    gr = np.minimum(1.0, teto / np.maximum(pb, 1e-9))
    k = max(1, int(antecipa_ms))
    if (gr < 1.0).any():
        w = 2 * k + 1
        gp = np.pad(gr, (k, k), constant_values=1.0)
        from numpy.lib.stride_tricks import sliding_window_view as sw
        gm = sw(gp, w).min(axis=1)
    else:
        return x, 0.0, None
    cr = math.exp(-1.0 / max(1.0, soltura_ms))
    g = np.empty(nb); atual = 1.0
    for i, v in enumerate(gm):
        atual = v if v < atual else v + (atual - v) * cr
        g[i] = atual
    # interpolação entre centros de bloco; cada valor <= o do vizinho => nunca excede o teto
    gi = np.interp(np.arange(n), (np.arange(nb) + 0.5) * b, g).astype(np.float32)
    y = x * (gi[:, None] if x.ndim == 2 else gi)
    return y, float(-20 * math.log10(max(g.min(), 1e-6))), gi


def mixar(voz, fundo, sr, alvo_lufs=ALVO_LUFS, teto_dbtp=TETO_DBTP, ducking_db=6.0, ataque_ms=80.0,
          soltura_ms=600.0, fade_entrada_s=2.0, fade_saida_s=5.0, com_pistas=False):
    """voz e fundo (estéreo float32). Devolve (mix, medidas); com com_pistas=True devolve (mix, medidas, voz_final, fundo_final)
    com voz_final + fundo_final == mix (o mesmo ganho, limitador e fade em cada pista)."""
    voz = np.asarray(voz, np.float32)
    med = {"sr": sr, "duracao_s": round(len(voz) / sr, 2), "ducking_db_pedido": ducking_db if fundo is not None else 0.0}
    f2, curva = aplicar_ducking(voz, fundo, sr, ducking_db, ataque_ms, soltura_ms)
    f_pista = None
    if f2 is not None:
        f2 = fade(f2, sr, entrada_s=fade_entrada_s)
        mix = voz.copy(); mix[:len(f2)] += f2
        f_pista = np.zeros_like(voz); f_pista[:len(f2)] = f2
        ativo, q = atividade_voz(voz, sr)
        if ativo.any():
            idx = np.flatnonzero(ativo)
            # ducking medido: queda do fundo nos quadros de voz, só onde a voz já falava há > 400 ms
            seguro = [i for i in idx if i >= 20 and ativo[i - 20:i + 1].all()]
            if seguro:
                med["ducking_db_medido"] = round(float(-np.mean(curva[(np.array(seguro) * q + q // 2).clip(0, len(curva) - 1)])), 2)
    else:
        mix = voz.copy()
    mix = fade(mix, sr, saida_s=fade_saida_s)
    v_pista = fade(voz, sr, saida_s=fade_saida_s)
    f_pista = fade(f_pista, sr, saida_s=fade_saida_s) if f_pista is not None else np.zeros_like(voz)
    lu = LD.lufs_integrado(mix, sr)
    if not math.isfinite(lu):
        med.update(erro="áudio sem sinal")
        return (mix, med, v_pista, f_pista) if com_pistas else (mix, med)
    # ganho até o alvo; o limitador (pico de amostra) e a conferência do pico REAL refazem até caber nos dois limites
    ganho_db, teto_amostra, melhor = alvo_lufs - lu, teto_dbtp - 0.5, None
    for _ in range(6):
        y, red, gi = limitar(mix * np.float32(10 ** (ganho_db / 20.0)), sr, teto_db=teto_amostra)
        tp = LD.pico_real_db(y)
        if tp > teto_dbtp:
            teto_amostra -= (tp - teto_dbtp) + 0.1
            continue
        melhor = (y, red, ganho_db, gi)
        l2 = LD.lufs_integrado(y, sr)
        if abs(l2 - alvo_lufs) <= 0.15:
            break
        ganho_db += alvo_lufs - l2                               # o limitador tirou volume: devolve
    if melhor is None:
        melhor = (y, red, ganho_db, gi)
    mix, red, ganho_db, gi_final = melhor
    med["ganho_db"] = round(ganho_db, 2)
    med["limitador_max_db"] = round(red, 2)
    tp = LD.pico_real_db(mix)
    escala_final = 1.0
    if tp > teto_dbtp:                                           # segurança final: reduz tudo em vez de estourar
        escala_final = 10 ** ((teto_dbtp - tp) / 20.0)
        mix = mix * np.float32(escala_final); tp = teto_dbtp
    med["lufs"] = round(LD.lufs_integrado(mix, sr), 2)
    med["pico_dbtp"] = round(LD.pico_real_db(mix), 2)
    med["pico_amostra"] = round(float(np.abs(mix).max()), 4)
    med["lufs_dentro_de_1"] = abs(med["lufs"] - alvo_lufs) <= 1.0
    med["pico_ok"] = med["pico_dbtp"] <= teto_dbtp + 0.05
    mono = np.abs(_mono(mix))
    q = int(sr * 0.1); nq = len(mono) // q
    if nq:
        e = 20 * np.log10(np.sqrt((mono[:nq * q].reshape(nq, q).astype(np.float64) ** 2).mean(axis=1)) + 1e-12)
        sil = e < (np.percentile(e, 95) - 45)
        runs, cur = [], 0
        for s in sil:
            if s:
                cur += 1
            else:
                if cur >= 30: runs.append(cur / 10.0)
                cur = 0
        if cur >= 30: runs.append(cur / 10.0)
        med["silencios_longos_s"] = runs
    if com_pistas:
        g = np.float32(10 ** (ganho_db / 20.0) * escala_final)
        k = (gi_final[:, None] if gi_final is not None else 1.0)
        return mix.astype(np.float32), med, (v_pista * g * k).astype(np.float32), (f_pista * g * k).astype(np.float32)
    return mix.astype(np.float32), med
