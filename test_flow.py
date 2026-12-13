import unittest
from server import run_flow, model_names

class FlowTests(unittest.TestCase):
    def run_case(self, prompt="Olá", model="local:latest", fail=None):
        events, calls = [], []
        def request(path, payload=None, timeout=180):
            calls.append((path, payload))
            if path == fail:
                raise OSError("Ollama indisponível")
            return {"models": [{"name": "local:latest"}, {"name": "other:latest"}]} if path == "/api/tags" else {"message": {"content": "Resposta"}}
        run_flow(prompt, model, lambda s, m, **extra: events.append((s, m, extra)), request)
        return events, calls

    def test_success(self):
        events, calls = self.run_case()
        self.assertEqual([e[0] for e in events], ["pedido", "plano", "execucao", "resposta"])
        self.assertEqual(calls[1][1]["model"], "local:latest")

    def test_model_switch(self):
        events, calls = self.run_case(model="other:latest")
        self.assertEqual(calls[1][1]["model"], "other:latest")
        self.assertEqual(events[-1][0], "resposta")

    def test_missing_model(self):
        events, calls = self.run_case(model="not-installed")
        self.assertEqual([e[0] for e in events], ["pedido", "plano", "erro"])
        self.assertEqual(len(calls), 1)

    def test_failure(self):
        for route, stage in [("/api/tags", "plano"), ("/api/chat", "execucao")]:
            events, _ = self.run_case(fail=route)
            self.assertEqual(events[-1][0], "erro")
            self.assertEqual(events[-1][2]["failed_stage"], stage)
            self.assertNotIn("resposta", [e[0] for e in events])

    def test_model_aliases_and_uncensored_names(self):
        self.assertEqual(model_names({"models": [
            {"model": "dolphin:latest"}, {"name": "local:latest"},
            {"name": "local:latest"}, {"name": ""}, None
        ]}), ["dolphin:latest", "local:latest"])
        with self.assertRaises(ValueError):
            model_names({"error": "bad response"})

    def test_model_metadata_and_failure(self):
        events, _ = self.run_case()
        self.assertTrue(all(e[2]["model"] == "local:latest" for e in events))
        events, _ = self.run_case(fail="/api/chat")
        self.assertEqual(events[-1][2]["model"], "local:latest")
        self.assertEqual(events[-1][2]["failed_stage"], "execucao")

    def test_empty_or_error_response(self):
        for result in ({}, {"error": "failed"}, {"message": {"content": " "}}):
            events = []
            def request(path, payload=None, timeout=180):
                return {"models": [{"model": "dolphin:latest"}]} if path == "/api/tags" else result
            run_flow("Olá", "dolphin:latest", lambda s, m, **extra: events.append(s), request)
            self.assertEqual(events, ["pedido", "plano", "execucao", "erro"])

    def test_ollama_connection_reset(self):
        events = []
        def request(path, payload=None, timeout=180):
            if path == "/api/tags":
                return {"models": [{"name": "local:latest"}]}
            raise ConnectionResetError("Ollama disconnected")
        run_flow("Olá", "local:latest", lambda s, m, **extra: events.append((s, extra)), request)
        self.assertEqual([s for s, _ in events], ["pedido", "plano", "execucao", "erro"])
        self.assertEqual(events[-1][1]["failed_stage"], "execucao")

    def test_invalid_prompt(self):
        events, calls = self.run_case(prompt=" ")
        self.assertEqual([e[0] for e in events], ["pedido", "erro"])
        self.assertEqual(calls, [])

if __name__ == "__main__":
    unittest.main()
