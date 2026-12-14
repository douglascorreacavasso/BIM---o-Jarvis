import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
import bim_fluxo as f

class FluxoTests(unittest.TestCase):
    def test_ordem_e_isolamento(self):
        a, b = [], []
        with f.rastrear(a.append):
            f.emitir("pedido", "recebido")
            f.emitir("pedido", "duplicado")
            f.emitir("execucao", "fora de ordem")
            with f.rastrear(b.append):
                f.emitir("pedido", "outro")
            f.emitir("plano", "preparado")
            f.emitir("execucao", "chamado")
        f.emitir("pedido", "fora da requisicao")
        self.assertEqual([e["etapa"] for e in a], ["pedido", "plano", "execucao"])
        self.assertEqual([e["etapa"] for e in b], ["pedido"])
        self.assertEqual([e["ms"] for e in a], sorted(e["ms"] for e in a))

    def test_exclusao_e_recuperacao(self):
        with f.sessao_exclusiva():
            with self.assertRaises(f.ConversaOcupada):
                with f.sessao_exclusiva():
                    self.fail("sessão concorrente entrou")
        with self.assertRaisesRegex(RuntimeError, "falha"):
            with f.sessao_exclusiva():
                raise RuntimeError("falha")
        with f.sessao_exclusiva():
            pass

    def test_threads_exclusivas(self):
        from threading import Thread, Event
        entrou, liberar = Event(), Event()
        def primeiro():
            with f.sessao_exclusiva():
                entrou.set()
                liberar.wait(5)
        t = Thread(target=primeiro)
        t.start()
        try:
            self.assertTrue(entrou.wait(5))
            with self.assertRaises(f.ConversaOcupada):
                with f.sessao_exclusiva():
                    self.fail("dois pedidos simultâneos")
        finally:
            liberar.set()
            t.join(5)
        self.assertFalse(t.is_alive())
        with f.sessao_exclusiva():
            pass

    def test_final_unico_e_rota_curta(self):
        eventos = []
        with f.rastrear(eventos.append):
            f.emitir("pedido", "recebido")
            f.finalizar({"ok": True})
            f.emitir("plano", "tarde")
            f.finalizar({"ok": False})
        self.assertEqual(len(eventos), 2)
        self.assertEqual(eventos[-1]["etapas"], ["pedido"])
        self.assertEqual(eventos[-1]["tipo"], "resultado")

    def test_limite_texto(self):
        for t in ("a", "a"*1500, "🌀"*1500, "  texto  "):
            self.assertIsNone(f.validar_pedido_texto(t))
        for t in (None, "", "   ", 42, "a"*1501, "🌀"*1501):
            self.assertIsNotNone(f.validar_pedido_texto(t))

    def test_resultado_transportavel(self):
        import json
        for invalido in (None, [], {}, {"ok": 1}, {"ok": "sim"}, {"ok": True, "x": float("nan")}, {"ok": True, "x": object()}, {"ok": True, "x": "\ud800"}):
            eventos = []
            with f.rastrear(eventos.append):
                f.emitir("pedido", "recebido")
                f.finalizar(invalido)
                f.finalizar({"ok": True})
            self.assertEqual(len(eventos), 2)
            self.assertIs(eventos[-1]["resultado"]["ok"], False)
            self.assertEqual(eventos[-1]["etapas"], ["pedido"])
            json.dumps(eventos[-1], ensure_ascii=False, allow_nan=False).encode("utf-8")
        valido = {"ok": True, "falas": [{"fala": "Olá 🌀"}]}
        self.assertEqual(f.normalizar_resultado(valido), valido)

    def test_normalizacao_preserva_pedido_validado(self):
        for texto in ("a", "🌀"*1500, "primeira\n segunda"):
            bruto = " "*4000 + texto + "\t\n"*2000
            self.assertEqual(f.normalizar_pedido_texto(bruto), texto)
            self.assertIsNone(f.validar_pedido_texto(bruto))
        for invalido in (None, [], 42, "", "   ", "x"*1501, "🌀"*1501):
            with self.assertRaises(ValueError):
                f.normalizar_pedido_texto(invalido)

if __name__ == "__main__":
    unittest.main()
