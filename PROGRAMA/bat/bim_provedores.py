"""Camada única de modelos do BIM: local primeiro, nuvens opcionais."""
from __future__ import annotations

import json
import os
import tempfile
import time
from threading import RLock
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

import bim_segredos
from ollama_guard import generation_slot


PASTA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "BIM"
CONFIG = PASTA / "provedores_config.json"
_CONFIG_LOCK = RLock()
_OLLAMA_ENV = os.environ.get("OLLAMA_HOST", "").strip().rstrip("/")
if _OLLAMA_ENV in ("", "0.0.0.0", "127.0.0.1", "localhost"):
    OLLAMA = "http://127.0.0.1:11434"
elif "://" not in _OLLAMA_ENV:
    OLLAMA = "http://" + _OLLAMA_ENV
else:
    OLLAMA = _OLLAMA_ENV
PREFERENCIAS_OLLAMA = ["gemma4:latest", "qwen2.5:latest", "llama3.1:8b", "gemma3:4b"]
PADROES = {
    "ollama": "",
    "openai": "gpt-6.3-astra",
    "gemini": "gemini-2.5-flash",
    "anthropic": "claude-sonnet-4-5",
}


def _config() -> dict:
    base = {"ativo": "ollama", "modelos": dict(PADROES)}
    try:
        lido = json.loads(CONFIG.read_text(encoding="utf-8"))
        if isinstance(lido, dict):
            ativo = lido.get("ativo")
            if isinstance(ativo, str) and ativo in PADROES:
                base["ativo"] = ativo
            if isinstance(lido.get("modelos"), dict):
                base["modelos"].update({k: v.strip() for k, v in lido["modelos"].items() if k in PADROES and isinstance(v, str)})
    except (OSError, ValueError):
        pass
    return base


def _salvar_config(c: dict) -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    # Cada gravação tem seu próprio arquivo temporário, no mesmo volume.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=CONFIG.parent,
                                         prefix=CONFIG.name + ".", suffix=".tmp", delete=False) as f:
            tmp = Path(f.name)
            json.dump(c, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, CONFIG)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def _nomes_modelos(dado: dict) -> list[str]:
    if not isinstance(dado, dict) or not isinstance(dado.get("models"), list):
        return []
    nomes = []
    for item in dado.get("models", []):
        if not isinstance(item, dict):
            continue
        nome = item.get("name") or item.get("model")
        if isinstance(nome, str) and nome.strip() and nome not in nomes:
            nomes.append(nome)
    return nomes


def _ollama_modelos() -> list[str]:
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
            return _nomes_modelos(json.loads(r.read()))
    except Exception:
        return []


def escolher_modelo_local(locais, configurado="", legado="", forçado="", preferencias=None):
    """A mesma prioridade para o painel e para o Maestro; sem filtrar nomes."""
    for nome in [forçado, configurado, legado, *(preferencias if preferencias is not None else PREFERENCIAS_OLLAMA)]:
        if nome and nome in locais:
            return nome
    return locais[0] if locais else ""


def _modelo_ollama_preferido(locais: list[str], configurado=None) -> str:
    if configurado is None:
        configurado = _config()["modelos"].get("ollama", "")
    try:
        dado = json.loads((Path(__file__).with_name("bim_config.json")).read_text(encoding="utf-8"))
        legado = dado.get("modelo", "") if isinstance(dado, dict) else ""
    except (OSError, ValueError):
        legado = ""
    return escolher_modelo_local(locais, configurado, legado, os.environ.get("BIM_MODELO", ""))


def _ollama_pensa(modelo: str) -> bool:
    try:
        req = urllib.request.Request(OLLAMA + "/api/show", json.dumps({"model": modelo}).encode("utf-8"),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return "thinking" in (json.loads(r.read()).get("capabilities") or [])
    except Exception:
        return False


def status() -> dict:
    c = _config()
    locais = _ollama_modelos()
    modelo_local = _modelo_ollama_preferido(locais, c["modelos"].get("ollama"))
    itens = []
    for nome in PADROES:
        itens.append({
            "id": nome,
            "nome": {"ollama": "Ollama local", "openai": "OpenAI", "gemini": "Google Gemini", "anthropic": "Anthropic Claude"}[nome],
            "configurado": bool(locais) if nome == "ollama" else bim_segredos.configurado(nome),
            "modelo": (modelo_local if nome == "ollama" else c["modelos"].get(nome)),
            "modelo_salvo": c["modelos"].get(nome),
            "local": nome == "ollama",
            "ativo": c["ativo"] == nome,
        })
    return {"ok": True, "ativo": c["ativo"], "provedores": itens, "modelos_locais": locais,
            "aviso": "Serviços externos podem cobrar por uso; o Ollama local permanece gratuito e padrão."}


def configurar(provedor: str, modelo: str = "", chave: str = "", remover_chave: bool = False, ativar: bool = True) -> dict:
    provedor = str(provedor or "").lower()
    if provedor not in PADROES:
        raise ValueError("provedor não aceito")
    if not isinstance(modelo, str):
        raise ValueError("nome de modelo inválido")
    modelo = modelo.strip()
    if provedor == "ollama" and modelo and modelo not in _ollama_modelos():
        raise ValueError("modelo não encontrado no Ollama; confira a lista instalada")
    if remover_chave and ativar and provedor != "ollama":
        raise ValueError("não é possível remover a chave e ativar o mesmo provedor")
    with _CONFIG_LOCK:
        if remover_chave and provedor != "ollama":
            bim_segredos.remover(provedor)
        elif chave and provedor != "ollama":
            bim_segredos.salvar(provedor, chave)
        c = _config()
        if modelo.strip():
            c["modelos"][provedor] = modelo.strip()
        if ativar:
            if provedor != "ollama" and not bim_segredos.configurado(provedor):
                raise ValueError("adicione a chave antes de ativar este provedor")
            c["ativo"] = provedor
        _salvar_config(c)
    return status()


def _pedido(url: str, corpo: dict, cabecalhos: dict, timeout: int) -> dict:
    req = urllib.request.Request(url, json.dumps(corpo).encode("utf-8"), {"Content-Type": "application/json", **cabecalhos})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detalhe = json.loads(e.read().decode("utf-8")).get("error", {})
            detalhe = detalhe.get("message") if isinstance(detalhe, dict) else str(detalhe)
        except Exception:
            detalhe = "erro HTTP"
        raise RuntimeError("provedor recusou o pedido (%s): %s" % (e.code, str(detalhe)[:240]))


def conversar(mensagens: list[dict], provedor: str | None = None, modelo: str | None = None,
              timeout: int = 240, formato: dict | None = None, num_predict: int = 900) -> str:
    c = _config()
    provedor = (provedor or c["ativo"]).lower()
    modelo = modelo or (_modelo_ollama_preferido(_ollama_modelos(), c["modelos"].get("ollama")) if provedor == "ollama" else c["modelos"].get(provedor) or PADROES.get(provedor, ""))
    if provedor == "ollama":
        if not modelo:
            raise RuntimeError("nenhum modelo local disponível no Ollama")
        corpo = {"model": modelo, "messages": mensagens, "stream": False, "keep_alive": "2m",
                 "options": {"num_predict": num_predict}}
        if _ollama_pensa(modelo):
            corpo["think"] = False
        if formato:
            corpo["format"] = formato
        inicio=time.monotonic()
        with generation_slot(min(30,timeout)):
            restante=timeout-(time.monotonic()-inicio)
            if restante<=0: raise TimeoutError("Prazo de geração esgotado na fila")
            dado = _pedido(OLLAMA + "/api/chat", corpo, {}, restante)
        if isinstance(dado,dict) and (dado.get("done") is False or dado.get("done_reason")=="length"):
            raise RuntimeError("Ollama retornou resposta truncada")
        mensagem = dado.get("message") if isinstance(dado, dict) else None
        conteudo = mensagem.get("content") if isinstance(mensagem, dict) else None
        if not isinstance(conteudo, str):
            raise RuntimeError("Ollama retornou uma resposta sem conteúdo textual válido")
        return conteudo
    chave = bim_segredos.obter(provedor)
    if not chave:
        raise RuntimeError("chave de %s não configurada" % provedor)
    if provedor == "openai":
        instrucoes = "\n\n".join(m["content"] for m in mensagens if m.get("role") == "system")
        entrada = [{"role": m.get("role", "user"), "content": m.get("content", "")} for m in mensagens if m.get("role") != "system"]
        corpo = {"model": modelo, "input": entrada, "max_output_tokens": num_predict}
        if instrucoes:
            corpo["instructions"] = instrucoes
        dado = _pedido("https://api.openai.com/v1/responses", corpo, {"Authorization": "Bearer " + chave}, timeout)
        textos = [c2.get("text", "") for o in dado.get("output", []) for c2 in o.get("content", []) if c2.get("type") == "output_text"]
        return "\n".join(textos)
    if provedor == "gemini":
        conteudos = []
        sistema = []
        for m in mensagens:
            if m.get("role") == "system":
                sistema.append(m.get("content", "")); continue
            conteudos.append({"role": "model" if m.get("role") == "assistant" else "user", "parts": [{"text": m.get("content", "")}]})
        corpo = {"contents": conteudos, "generationConfig": {"maxOutputTokens": num_predict}}
        if sistema:
            corpo["systemInstruction"] = {"parts": [{"text": "\n".join(sistema)}]}
        url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s" % (urllib.parse.quote(modelo, safe=""), urllib.parse.quote(chave, safe=""))
        dado = _pedido(url, corpo, {}, timeout)
        return "\n".join(p.get("text", "") for x in dado.get("candidates", []) for p in x.get("content", {}).get("parts", []))
    if provedor == "anthropic":
        sistema = "\n\n".join(m["content"] for m in mensagens if m.get("role") == "system")
        msgs = [{"role": m.get("role", "user"), "content": m.get("content", "")} for m in mensagens if m.get("role") != "system"]
        corpo = {"model": modelo, "messages": msgs, "max_tokens": num_predict}
        if sistema:
            corpo["system"] = sistema
        dado = _pedido("https://api.anthropic.com/v1/messages", corpo,
                       {"x-api-key": chave, "anthropic-version": "2023-06-01"}, timeout)
        return "\n".join(x.get("text", "") for x in dado.get("content", []) if x.get("type") == "text")
    raise ValueError("provedor não aceito")


def testar(provedor: str | None = None, modelo: str | None = None) -> dict:
    c = _config()
    provedor = (provedor or c["ativo"]).lower()
    if provedor not in PADROES:
        raise ValueError("provedor não aceito")
    if provedor == "ollama":
        locais = _ollama_modelos()
        modelo = modelo or _modelo_ollama_preferido(locais, c["modelos"].get("ollama"))
        if not modelo or modelo not in locais:
            raise RuntimeError("modelo local não disponível; atualize a lista do Ollama")
    else:
        modelo = modelo or c["modelos"].get(provedor) or PADROES[provedor]
    resposta = conversar([{"role": "user", "content": "Responda somente: BIM OK"}], provedor=provedor, modelo=modelo, num_predict=16, timeout=45)
    return {"ok": bool(resposta.strip()), "resposta": resposta.strip()[:80], "provedor": provedor, "modelo": modelo}
