"""Segredos locais do BIM.

As chaves nunca ficam no projeto. No Windows, são cifradas com DPAPI para o
usuário atual e gravadas na pasta local BIM. Variáveis de ambiente têm
prioridade e permitem usar o BIM sem criar arquivo algum.
"""
from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path


PASTA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "BIM"
ARQUIVO = PASTA / "segredos_provedores.json"
AMBIENTE = {
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _blob(dados: bytes):
    buf = ctypes.create_string_buffer(dados)
    return DATA_BLOB(len(dados), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte))), buf


def _proteger(texto: str) -> str:
    if os.name != "nt":
        raise RuntimeError("armazenamento protegido disponível somente no Windows; use variável de ambiente")
    entrada, _ = _blob(texto.encode("utf-8"))
    saida = DATA_BLOB()
    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(entrada), "BIM", None, None, None, 0, ctypes.byref(saida)
    ):
        raise ctypes.WinError()
    try:
        return base64.b64encode(ctypes.string_at(saida.pbData, saida.cbData)).decode("ascii")
    finally:
        ctypes.windll.kernel32.LocalFree(saida.pbData)


def _desproteger(valor: str) -> str:
    entrada, _ = _blob(base64.b64decode(valor))
    saida = DATA_BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(entrada), None, None, None, None, 0, ctypes.byref(saida)
    ):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(saida.pbData, saida.cbData).decode("utf-8")
    finally:
        ctypes.windll.kernel32.LocalFree(saida.pbData)


def _ler() -> dict:
    try:
        dado = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        return dado if isinstance(dado, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(dado: dict) -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    temporario = ARQUIVO.with_suffix(".tmp")
    temporario.write_text(json.dumps(dado, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporario, ARQUIVO)


def obter(provedor: str) -> str:
    provedor = str(provedor or "").lower()
    env = AMBIENTE.get(provedor)
    if env and os.environ.get(env):
        return os.environ[env].strip()
    valor = _ler().get(provedor)
    if not valor:
        return ""
    try:
        return _desproteger(valor)
    except Exception:
        return ""


def salvar(provedor: str, chave: str) -> None:
    provedor = str(provedor or "").lower()
    if provedor not in AMBIENTE:
        raise ValueError("provedor não aceito")
    if not isinstance(chave, str) or len(chave.strip()) < 8:
        raise ValueError("chave inválida")
    dado = _ler()
    dado[provedor] = _proteger(chave.strip())
    _gravar(dado)


def remover(provedor: str) -> None:
    dado = _ler()
    dado.pop(str(provedor or "").lower(), None)
    _gravar(dado)


def configurado(provedor: str) -> bool:
    return bool(obter(provedor))
