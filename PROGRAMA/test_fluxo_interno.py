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

if __name__ == "__main__":
    unittest.main()
