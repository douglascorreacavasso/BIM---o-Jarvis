# -*- coding: utf-8 -*-
"""Feitiço Guiado - tela (servidor local) - escrito por Claude, 15/11/2026.
Abre em http://127.0.0.1:8777 . Só escuta neste PC. Um áudio é gerado de cada vez (fila)."""
import json, os, queue, sys, threading, time, traceback, webbrowser, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import motor as M  # noqa: E402

PORTA = int(os.environ.get("FEITICO_PORTA", "8777"))
FILA = queue.Queue()
TRAB = {}            # id -> {titulo, estado, msg, inicio, fim, item, erro}
_LK = threading.Lock()


def _trabalhador():
    while True:
        tid, ped = FILA.get()
        with _LK:
            TRAB[tid].update(estado="gerando", msg="começando", inicio=time.strftime("%H:%M:%S"))
        try:
            item = M.gerar_audio(ped, log=lambda m, *_: TRAB[tid].update(msg=str(m)))
            with _LK:
                TRAB[tid].update(estado="pronto", msg="pronto", item=item, fim=time.strftime("%H:%M:%S"))
        except Exception as e:
            traceback.print_exc()
            with _LK:
                TRAB[tid].update(estado="erro", msg=str(e), fim=time.strftime("%H:%M:%S"))
        FILA.task_done()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _arquivo(self, caminho, tipo=None):
        if not os.path.isfile(caminho):
            return self._json({"erro": "não achei"}, 404)
        tam = os.path.getsize(caminho)
        tipo = tipo or mimetypes.guess_type(caminho)[0] or "application/octet-stream"
        ini, fim = 0, tam - 1
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            ini = int(a) if a else 0
            fim = int(b) if b else tam - 1
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fim - ini + 1))
        self.end_headers()
        with open(caminho, "rb") as f:
            f.seek(ini)
            resto = fim - ini + 1
            while resto > 0:
                bloco = f.read(min(65536, resto))
                if not bloco:
                    break
                try:
                    self.wfile.write(bloco)
                except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                    return
                resto -= len(bloco)

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/", "/index.html"):
            return self._arquivo(os.path.join(AQUI, "web", "index.html"), "text/html; charset=utf-8")
        if p == "/api/estado":
            with _LK:
                trab = sorted(TRAB.values(), key=lambda t: t["n"], reverse=True)[:30]
            return self._json({"biblioteca": M.ler_catalogo(), "categorias": M.categorias(), "vozes": M.vozes(),
                               "fundos": M.FUNDOS, "trabalhos": trab, "motor_voz": M.TTS.descricao_motor()})
        if p.startswith("/audio/"):
            nome = os.path.basename(unquote(p[7:]))
            return self._arquivo(os.path.join(M.AUDIOS, nome))
        return self._json({"erro": "caminho desconhecido"}, 404)

    def do_POST(self):
        p = urlparse(self.path).path
        n = int(self.headers.get("Content-Length") or 0)
        try:
            dados = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except ValueError:
            return self._json({"erro": "JSON inválido"}, 400)
        if p == "/api/criar":
            if not (dados.get("texto") or "").strip():
                return self._json({"erro": "escreva o texto guiado"}, 400)
            with _LK:
                tid = f"t{len(TRAB) + 1}"
                TRAB[tid] = {"id": tid, "n": len(TRAB) + 1, "titulo": dados.get("titulo") or "Sem título",
                             "estado": "na fila", "msg": f"{FILA.qsize()} antes deste"}
            FILA.put((tid, dados))
            return self._json({"ok": True, "id": tid})
        if p == "/api/editar":   # muda título/categoria sem regerar o áudio
            with M._TRAVA_CAT:
                cat = M.ler_catalogo()
                for c in cat:
                    if c["id"] == dados.get("id"):
                        for k in ("titulo", "categoria"):
                            if (dados.get(k) or "").strip():
                                c[k] = dados[k].strip()
                M.gravar_catalogo(cat)
            return self._json({"ok": True})
        if p == "/api/remover":  # tira da biblioteca; o arquivo vai para biblioteca/removidos (não apaga)
            with M._TRAVA_CAT:
                cat = M.ler_catalogo()
                fica, sai = [c for c in cat if c["id"] != dados.get("id")], [c for c in cat if c["id"] == dados.get("id")]
                if sai:
                    dest = os.path.join(M.BIB, "removidos"); os.makedirs(dest, exist_ok=True)
                    src = os.path.join(M.AUDIOS, sai[0]["arquivo"])
                    if os.path.exists(src):
                        os.replace(src, os.path.join(dest, sai[0]["arquivo"]))
                    with open(os.path.join(dest, sai[0]["id"] + ".json"), "w", encoding="utf-8") as f:
                        json.dump(sai[0], f, ensure_ascii=False, indent=1)
                M.gravar_catalogo(fica)
            return self._json({"ok": True})
        return self._json({"erro": "caminho desconhecido"}, 404)


def main():
    os.makedirs(M.AUDIOS, exist_ok=True)
    threading.Thread(target=_trabalhador, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", PORTA), H)
    url = f"http://127.0.0.1:{PORTA}"
    print("Feitiço Guiado aberto em", url)
    if "--sem-navegador" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
