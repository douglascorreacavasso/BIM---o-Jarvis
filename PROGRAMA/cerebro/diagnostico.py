# -*- coding: utf-8 -*-
"""
diagnostico.py — analisa o cerebro e aponta ONDE esta' o problema.

Nao roda o motor. Le a estrutura (nos + sinapses + config) e mede as coisas que,
pelo funcionamento do motor_logico.js, fazem a fala sair embaralhada:

  1. Integridade   — ids duplicados, sinapses penduradas (from/to inexistente),
                     NaN/Infinity, threshold<=0, nos orfaos.
  2. Pesos         — explosao de peso (co-disparo/pre-sono gigantes) que faz
                     "tudo disparar" e vira gibberish.
  3. Camadas       — inchaco (uma camada dominando o cerebro).
  4. Area de fala  — saude dos hubs que MONTAM a frase (emissor/broca/lexico/
                     gramatica). Se isso esta' fraco/quebrado, a fala nao converge.
"""

import math
from collections import Counter, defaultdict

from nucleo import carregar_cerebro


def _finito(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def diagnosticar(caminho_json):
    c = carregar_cerebro(caminho_json)
    nos = c.get("nodes", [])
    arestas = c.get("edges", [])
    rel = {}

    ids = [n.get("id") for n in nos]
    id_set = set(ids)
    conta_id = Counter(ids)

    # ---------- 1. INTEGRIDADE ----------
    dup_nos = {k: v for k, v in conta_id.items() if v > 1}
    dup_arestas = {k: v for k, v in Counter(e.get("id") for e in arestas).items() if v > 1}

    penduradas_from = [e for e in arestas if e.get("from") not in id_set]
    penduradas_to = [e for e in arestas if e.get("to") not in id_set]

    thr_ruim = [n["id"] for n in nos
                if not _finito(n.get("threshold")) or n.get("threshold", 0) <= 0]
    acum_ruim = [n["id"] for n in nos if not _finito(n.get("acumulador"))]
    peso_ruim = [e.get("id") for e in arestas if not _finito(e.get("peso"))]

    grau_out = Counter()
    grau_in = Counter()
    for e in arestas:
        grau_out[e.get("from")] += 1
        grau_in[e.get("to")] += 1
    orfaos = [n["id"] for n in nos
              if grau_out[n["id"]] == 0 and grau_in[n["id"]] == 0]

    rel["integridade"] = {
        "nos_com_id_duplicado": len(dup_nos),
        "exemplos_id_duplicado": dict(list(dup_nos.items())[:8]),
        "arestas_com_id_duplicado": len(dup_arestas),
        "sinapses_from_inexistente": len(penduradas_from),
        "sinapses_to_inexistente": len(penduradas_to),
        "exemplos_penduradas": [
            {"id": e.get("id"), "from": e.get("from"), "to": e.get("to")}
            for e in (penduradas_from + penduradas_to)[:8]],
        "threshold_invalido": len(thr_ruim),
        "acumulador_invalido": len(acum_ruim),
        "peso_invalido": len(peso_ruim),
        "nos_orfaos": len(orfaos),
        "exemplos_orfaos": orfaos[:12],
    }

    # ---------- 2. PESOS ----------
    pesos = [e.get("peso") for e in arestas if _finito(e.get("peso"))]
    presono = [abs(e["_peso_pre_sono2"]) for e in arestas
               if _finito(e.get("_peso_pre_sono2"))]
    codisp = [abs(e["_co_disparo"]) for e in arestas
              if _finito(e.get("_co_disparo"))]
    hebb = [e.get("hebb_count") for e in arestas if _finito(e.get("hebb_count"))]

    rel["pesos"] = {
        "peso": _resumo(pesos),
        "hebb_count": _resumo(hebb),
        "_peso_pre_sono2_abs": _resumo(presono),
        "_co_disparo_abs": _resumo(codisp),
        "arestas_pre_sono_gigante_>1e6": sum(1 for v in presono if v > 1e6),
        "arestas_co_disparo_gigante_>1e4": sum(1 for v in codisp if v > 1e4),
    }

    # ---------- 3. CAMADAS ----------
    por_camada = Counter(n.get("camada") for n in nos)
    total = len(nos) or 1
    dominantes = [(cam, n, round(100 * n / total, 1))
                  for cam, n in por_camada.most_common(12)]
    energia_camada = defaultdict(float)
    for n in nos:
        a = n.get("acumulador")
        if _finito(a):
            energia_camada[n.get("camada")] += a
    rel["camadas"] = {
        "total_camadas": len(por_camada),
        "dominantes_por_qtd_%": dominantes,
        "camada_mais_inchada": dominantes[0] if dominantes else None,
    }

    # ---------- 4. AREA DE FALA ----------
    hubs = c.get("_area_fala_hubs")
    nmap = {n["id"]: n for n in nos}
    fala = {"tem_config_area_fala": bool(hubs)}
    if hubs:
        fala["config"] = hubs
        alvo_ids = []
        for k, v in hubs.items():
            if isinstance(v, str):
                alvo_ids.append((k, v))
            elif isinstance(v, list):
                for x in v:
                    if isinstance(x, str):
                        alvo_ids.append((k, x))
        detalhe = []
        for papel, nid in alvo_ids:
            n = nmap.get(nid)
            detalhe.append({
                "papel": papel, "id": nid, "existe": n is not None,
                "threshold": n.get("threshold") if n else None,
                "acumulador": n.get("acumulador") if n else None,
                "grau_entrada": grau_in.get(nid, 0),
                "grau_saida": grau_out.get(nid, 0),
                "disparos": n.get("_disparos") if n else None,
            })
        fala["hubs_detalhe"] = detalhe
        fala["hubs_inexistentes"] = [d["id"] for d in detalhe if not d["existe"]]

    # saude do vocabulario / gramatica (camadas que a fala precisa)
    for cam in ("lexico", "gramatica", "broca", "conceito"):
        membros = [n for n in nos if n.get("camada") == cam]
        vivos = [n for n in membros
                 if grau_in.get(n["id"], 0) + grau_out.get(n["id"], 0) > 0]
        com_texto = [n for n in membros if (n.get("text") or "").strip()]
        fala[f"camada_{cam}"] = {
            "neuronios": len(membros),
            "conectados": len(vivos),
            "com_texto": len(com_texto),
        }
    rel["area_de_fala"] = fala

    return rel


def _resumo(vals):
    if not vals:
        return {"n": 0}
    vals = sorted(vals)
    n = len(vals)
    def pct(p):
        return vals[min(n - 1, int(p * n))]
    return {
        "n": n,
        "min": round(vals[0], 4),
        "p50": round(pct(0.50), 4),
        "p95": round(pct(0.95), 4),
        "p99": round(pct(0.99), 4),
        "max": round(vals[-1], 4),
        "media": round(sum(vals) / n, 4),
    }


def imprimir(rel):
    import json as _j
    print(_j.dumps(rel, ensure_ascii=False, indent=2))
