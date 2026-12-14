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
    if estado is None or estado.get("finalizado"):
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

def finalizar(resultado):
    """Final único com as etapas realmente emitidas, inclusive em rotas curtas."""
    estado = _ATUAL.get()
    if estado is None or estado.get("finalizado"):
        return
    estado["finalizado"] = True
    estado["enviar"]({"tipo": "resultado", "resultado": resultado,
                      "etapas": list(_ETAPAS[:estado["indice"] + 1]),
                      "ms": round((monotonic() - estado["inicio"]) * 1000)})


LIMITE_PEDIDO_TEXTO = 1500


def validar_pedido_texto(texto):
    if not isinstance(texto, str) or not texto.strip():
        return "falta o texto"
    if len(texto.strip()) > LIMITE_PEDIDO_TEXTO:
        return "pedido excede 1500 caracteres; divida o texto para evitar cortes"
    return None
