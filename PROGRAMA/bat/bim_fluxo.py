"""Eventos operacionais observáveis, isolados por requisição."""
from contextlib import contextmanager
from contextvars import ContextVar
from time import monotonic
from threading import Lock

_ATUAL = ContextVar("bim_fluxo", default=None)
_ETAPAS = ("pedido", "plano", "execucao")


@contextmanager
def rastrear(enviar):
    estado = {"enviar": enviar, "inicio": monotonic(), "indice": -1}
    token = _ATUAL.set(estado)
    try:
        yield
    finally:
        _ATUAL.reset(token)


def emitir(etapa, detalhe):
    estado = _ATUAL.get()
    if estado is None:
        return
    indice = estado["indice"] + 1
    if indice >= len(_ETAPAS) or _ETAPAS[indice] != etapa:
        return
    estado["indice"] = indice
    estado["enviar"]({"tipo": "etapa", "etapa": etapa,
                      "detalhe": str(detalhe),
                      "ms": round((monotonic() - estado["inicio"]) * 1000)})


class ConversaOcupada(Exception):
    """Há outro pedido em processamento; não se deve repetir automaticamente."""


_TRAVA_CONVERSA = Lock()


@contextmanager
def sessao_exclusiva():
    if not _TRAVA_CONVERSA.acquire(blocking=False):
        raise ConversaOcupada("Outra conversa está em execução. Aguarde a resposta antes de enviar novo pedido.")
    try:
        yield
    finally:
        _TRAVA_CONVERSA.release()
