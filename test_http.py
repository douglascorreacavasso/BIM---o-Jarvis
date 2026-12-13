import http.client
import json
import threading
import unittest
from unittest.mock import patch
import server

class HttpTests(unittest.TestCase):
    def setUp(self):
        self.http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.port = self.http.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        self.patches = [patch.object(server, "PORT", self.port), patch.object(server, "ORIGIN", self.origin),
                        patch.object(server, "ollama", self.mock_ollama)]
        for p in self.patches:
            p.start()
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join()
        for p in reversed(self.patches):
            p.stop()

    def mock_ollama(self, path, payload=None, timeout=180):
        if path == "/api/tags":
            return {"models": [{"name": "local:latest"}, {"model": "dolphin:latest"}]}
        return {"message": {"content": "Modelo: " + payload["model"]}}

    def request(self, method, path, data=None, origin=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Origin": origin or self.origin, "Content-Type": "application/json"}
        try:
            conn.request(method, path, body=None if data is None else json.dumps(data), headers=headers)
            res = conn.getresponse()
            return res.status, res.read().decode()
        finally:
            conn.close()

    def test_real_http_sequence(self):
        code, data = self.request("GET", "/api/models")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(data)["models"], ["dolphin:latest", "local:latest"])
        for model in ("local:latest", "dolphin:latest"):
            code, data = self.request("POST", "/api/ask", {"model": model, "prompt": "Teste"})
            events = [json.loads(line) for line in data.splitlines()]
            self.assertEqual(code, 200)
            self.assertEqual([e["stage"] for e in events], ["pedido", "plano", "execucao", "resposta"])
            self.assertTrue(all(e["model"] == model for e in events))
            self.assertEqual(events[-1]["message"], "Modelo: " + model)

    def test_external_origin(self):
        self.assertEqual(self.request("POST", "/api/ask", {}, "https://example.com")[0], 403)

    def test_status(self):
        self.assertEqual(json.loads(self.request("GET", "/api/status")[1]), {"busy": False})
        with server.INFERENCE:
            self.assertEqual(json.loads(self.request("GET", "/api/status")[1]), {"busy": True})
        self.assertEqual(self.request("GET", "/api/status", origin="https://example.com")[0], 403)

    def test_busy(self):
        with server.INFERENCE:
            self.assertEqual(self.request("POST", "/api/ask", {"model": "local:latest", "prompt": "Teste"})[0], 429)
        self.assertEqual(self.request("POST", "/api/ask", {"model": "local:latest", "prompt": "Teste"})[0], 200)

if __name__ == "__main__":
    unittest.main()
