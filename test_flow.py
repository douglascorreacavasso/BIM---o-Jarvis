import unittest
from server import run_flow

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

    def test_invalid_prompt(self):
        events, calls = self.run_case(prompt=" ")
        self.assertEqual([e[0] for e in events], ["pedido", "erro"])
        self.assertEqual(calls, [])

if __name__ == "__main__":
    unittest.main()
