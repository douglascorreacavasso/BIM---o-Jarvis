"""BIM: interface local e fluxo de trabalho real, sem execução de comandos."""
import json
from threading import Lock
import urllib.request
import urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
OLLAMA = "http://127.0.0.1:11434"
PORT = 8765
ORIGIN = f"http://127.0.0.1:{PORT}"
MAX_REQUEST = 65536
INFERENCE = Lock()

class ClientDisconnected(Exception):
    """The browser disconnected while receiving an event."""

def ollama(path, payload=None, timeout=180):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(OLLAMA + path, data=data, headers={"Content-Type": "application/json"})
    # Não encaminha pedidos locais a proxies configurados no ambiente.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout) as res:
        return json.load(res)

def model_names(response):
    """Accept Ollama's name/model aliases without filtering model families."""
    if not isinstance(response, dict) or not isinstance(response.get("models"), list):
        raise ValueError("Lista de modelos inválida.")
    names = set()
    for item in response["models"]:
        if isinstance(item, dict):
            name = item.get("name") or item.get("model")
            if isinstance(name, str) and name.strip():
                names.add(name)
    return sorted(names)

def models():
    return model_names(ollama("/api/tags", timeout=8))

def run_flow(prompt, model, emit, request=None):
    """Uma transição por etapa; falhas terminam a execução e não simulam sucesso."""
    request = request if request is not None else ollama
    stage = "pedido"
    try:
        emit(stage, "Pedido recebido.", model=model if isinstance(model, str) else None)
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 16000:
            raise ValueError("Digite um pedido de até 16.000 caracteres.")
        if not isinstance(model, str) or not model:
            raise ValueError("Escolha um modelo local.")
        stage = "plano"
        emit(stage, "Verificando o modelo instalado; depois será enviada uma consulta.",
             model=model)
        available = model_names(request("/api/tags", timeout=8))
        if model not in available:
            raise ValueError("Modelo não instalado. Atualize a lista de modelos.")
        stage = "execucao"
        emit(stage, "Modelo confirmado. Consultando " + model + ".", model=model)
        result = request("/api/chat", {"model": model, "messages": [
            {"role": "user", "content": prompt.strip()}], "stream": False})
        if not isinstance(result, dict) or result.get("error"):
            raise ValueError("O Ollama retornou um erro na consulta.")
        answer = result.get("message", {}).get("content")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("O modelo não retornou texto.")
        stage = "resposta"
        emit(stage, answer, model=model)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        emit("erro", str(exc), failed_stage=stage, model=model if isinstance(model, str) else None)

class Handler(BaseHTTPRequestHandler):
    def permitted(self):
        return self.headers.get("Host") == f"127.0.0.1:{PORT}" and self.headers.get("Origin", ORIGIN) == ORIGIN

    def send_bytes(self, code, content, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def reply(self, code, value):
        self.send_bytes(code, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if not self.permitted():
            return self.reply(403, {"error": "Acesso exclusivamente local."})
        if self.path == "/":
            return self.send_bytes(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/status":
            return self.reply(200, {"busy": INFERENCE.locked()})
        if self.path == "/api/models":
            try:
                return self.reply(200, {"models": models()})
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return self.reply(503, {"error": "Ollama indisponível. Inicie o Ollama e atualize."})
        return self.reply(404, {"error": "Rota inexistente."})

    def do_POST(self):
        if not self.permitted() or self.headers.get("Origin") != ORIGIN:
            return self.reply(403, {"error": "Origem inválida."})
        if self.path != "/api/ask":
            return self.reply(404, {"error": "Rota inexistente."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Envie JSON."})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= MAX_REQUEST:
                return self.reply(413, {"error": "Pedido inválido ou muito grande."})
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("Objeto esperado.")
        except (ValueError, UnicodeError):
            return self.reply(400, {"error": "JSON inválido."})
        if not INFERENCE.acquire(blocking=False):
            return self.reply(429, {"error": "Outra consulta ainda está em execução no Ollama. Tente novamente ao terminar."})
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            def emit(stage, message, **extra):
                line = json.dumps({"stage": stage, "message": message, **extra}, ensure_ascii=False)
                try:
                    self.wfile.write((line + "\n").encode("utf-8"))
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError) as exc:
                    raise ClientDisconnected() from exc
            try:
                run_flow(data.get("prompt"), data.get("model"), emit)
            except ClientDisconnected:
                pass
        finally:
            INFERENCE.release()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as http:
        print("BIM local:", ORIGIN, flush=True)
        http.serve_forever()
