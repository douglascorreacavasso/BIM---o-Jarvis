# -*- coding: utf-8 -*-
"""Feitiço Guiado: ligação com as MESAS do Laboratório Esotérico (sigilos, estudo de ponto riscado e gráficos de radiestesia). Claude, 06/12/2026.
As mesas ficam no Laboratório (E:\\PROJETOS\\LABORATORIO ESOTERICO): é lá que moram o motor, as fontes e os testes. O Feitiço só LÊ o catálogo pronto
(acordado com a coordenação: leitura, mostrar no Praticar e atalho para abrir as mesas). Não escreve nada no Laboratório, não importa o código dele
e só chama quatro ações de leitura da porta local dele (127.0.0.1:47875). Se o Laboratório estiver fechado, o Feitiço continua funcionando.
O anexo guarda só o DESENHO (svg), o nome e a referência: a frase de um sigilo nunca é guardada aqui."""
from __future__ import annotations
import json
import os
import re
import socket
import subprocess
import threading
import time
import urllib.request

LAB_PORTA = int(os.environ.get("LAB_PORTA", "47875"))
LAB_PASTA = r"E:\PROJETOS\LABORATORIO ESOTERICO\PROGRAMA_V1"
LAB_PY = r"E:\PROJETOS\_COMUM\_NUCLEO_ROBOS\.venv\Scripts\pythonw.exe"
ACOES_LEITURA = ("sig_catalogo", "sig_galeria", "pen_catalogo", "pen_grafico")   # só leitura; nada de salvar, arquivar ou treinar
TIPOS = ("sigilo", "grafico")
_CACHE: dict = {}
_LK = threading.Lock()


class LabFechado(Exception):
    pass


def aberto(tempo: float = 0.4) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", LAB_PORTA), timeout=tempo):
            return True
    except OSError:
        return False


def _lab(acao: str, dados: dict | None = None, tempo: float = 20.0) -> dict:
    if acao not in ACOES_LEITURA:
        raise ValueError("ação do Laboratório não permitida aqui")
    corpo = json.dumps({"acao": acao, "perfil": "visitante", "dados": dados or {}}).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{LAB_PORTA}/api/lab", data=corpo, headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=tempo).read().decode("utf-8"))
    except OSError as e:
        raise LabFechado(str(e)) from e


def _cache(chave: str, ttl: float, fn):
    with _LK:
        v = _CACHE.get(chave)
        if v and time.time() - v[0] < ttl:
            return v[1]
    r = fn()
    with _LK:
        _CACHE[chave] = (time.time(), r)
    return r


def sigilos() -> dict:
    """16 finalidades prontas; cada uma com 4 desenhos (letras, roda, quadrado planetário, estudo de ponto riscado) e os avisos do Laboratório"""
    def f():
        g = _lab("sig_galeria")["itens"]
        c = _lab("sig_catalogo")
        return {"itens": [{"id": i["id"], "nome": i["nome"], "desenhos": i["desenhos"]} for i in g],
                "metodos": {k: {"nome": v["nome"], "resumo": v["resumo"]} for k, v in c["metodos"].items()},
                "aviso_sigilo": c.get("aviso_sigilo", ""), "aviso_ponto": c.get("aviso_ponto", "")}
    return _cache("sigilos", 120, f)


def graficos() -> dict:
    def f():
        c = _lab("pen_catalogo")
        return {"graficos": [{"id": g["id"], "nome": g["nome"], "grupo": g["grupo"], "forma": g["forma"], "posicoes": len(g["rotulos"]),
                              "para_que": g.get("para_que", ""), "como_usar": g.get("como_usar", ""), "confianca": g.get("confianca", "")} for g in c["graficos"]],
                "grupos": c.get("grupos"), "aviso": c.get("aviso", "")}
    return _cache("graficos", 120, f)


def _svg_ok(svg: str) -> str:
    if not isinstance(svg, str) or not svg.lstrip().startswith("<svg") or len(svg) > 200_000:
        raise ValueError("o desenho do Laboratório veio num formato inesperado")
    if re.search(r"<script|<foreignObject|\son\w+\s*=|javascript:", svg, re.I):
        raise ValueError("o desenho do Laboratório tem conteúdo não permitido")
    return svg


def grafico_svg(gid: str, claro: bool = False, largura: int = 420) -> str:
    r = _lab("pen_grafico", {"id": str(gid)[:40], "claro": bool(claro), "largura": int(largura)})
    return _svg_ok(r["svg"])


def montar_anexo(d: dict) -> dict:
    """{tipo:'sigilo', ref:'calma', metodo:'letras'}  ou  {tipo:'grafico', ref:'sim_nao'} -> anexo completo, com o desenho"""
    tipo = d.get("tipo")
    if tipo not in TIPOS:
        raise ValueError("tipo de anexo desconhecido")
    ref = str(d.get("ref") or "")[:40]
    if tipo == "grafico":
        g = next((x for x in graficos()["graficos"] if x["id"] == ref), None)
        if not g:
            raise ValueError("gráfico não encontrado no Laboratório")
        return {"tipo": tipo, "ref": ref, "metodo": None, "nome": g["nome"], "svg": grafico_svg(ref), "origem": "laboratorio", "criado": time.strftime("%Y-%m-%dT%H:%M:%S")}
    metodo = str(d.get("metodo") or "letras")
    s = sigilos()
    it = next((x for x in s["itens"] if x["id"] == ref), None)
    if not it or metodo not in it["desenhos"]:
        raise ValueError("sigilo não encontrado no Laboratório")
    nome = f'{it["nome"]} · {s["metodos"].get(metodo, {}).get("nome", metodo)}'
    return {"tipo": tipo, "ref": ref, "metodo": metodo, "nome": nome, "svg": _svg_ok(it["desenhos"][metodo]), "origem": "laboratorio", "criado": time.strftime("%Y-%m-%dT%H:%M:%S")}


def abrir_mesas() -> dict:
    """abre o Laboratório Esotérico como o LAB.bat faz (se já estiver aberto, ele só mostra a janela)"""
    if not (os.path.exists(LAB_PY) and os.path.exists(os.path.join(LAB_PASTA, "main.py"))):
        return {"erro": "não achei o Laboratório Esotérico em " + LAB_PASTA}
    subprocess.Popen([LAB_PY, os.path.join(LAB_PASTA, "main.py")], cwd=LAB_PASTA, creationflags=0x00000008)   # DETACHED_PROCESS
    return {"ok": True, "ja_aberto": aberto()}


# ------------------------------------------------------------------------------------------------ anexos dos áudios
def _arq(pasta: str) -> str:
    return os.path.join(pasta, "anexos.json")


def _ler(pasta: str) -> dict:
    try:
        with open(_arq(pasta), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def ler(pasta: str, item: str) -> dict | None:
    return _ler(pasta).get(str(item))


def todos(pasta: str) -> dict:
    return {k: {x: v[x] for x in ("tipo", "ref", "metodo", "nome")} for k, v in _ler(pasta).items()}


def anexar(pasta: str, item: str, d: dict) -> dict:
    a = montar_anexo(d)
    with _LK:
        dados = _ler(pasta)
        dados[str(item)] = a
        os.makedirs(pasta, exist_ok=True)
        tmp = _arq(pasta) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False)
        os.replace(tmp, _arq(pasta))
    return a


def remover(pasta: str, item: str) -> bool:
    with _LK:
        dados = _ler(pasta)
        if str(item) not in dados:
            return False
        dados.pop(str(item))
        tmp = _arq(pasta) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False)
        os.replace(tmp, _arq(pasta))
    return True
