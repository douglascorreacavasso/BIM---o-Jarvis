"""Leitura limitada de relatórios sem dependências ou dados pessoais reais."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
with patch.dict(sys.modules, {"bim_gerente": SimpleNamespace()}):
    import bim_conversas as c

class PreviaTests(unittest.TestCase):
    def test_leitura_indexada_e_limite(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            pasta = raiz / "conversas"
            pasta.mkdir()
            arq = pasta / "a.md"
            arq.write_bytes(b"x" * (c.LIMITE_PREVIA + 10))
            with patch.object(c, "PASTA_CONVERSAS", return_value=d), patch.object(c, "indice", return_value=[{"titulo":"Teste", "arquivo":str(arq)}]):
                ident = c._arquivo_indexado(arq)[1]
                r = c.previa(ident)
                self.assertTrue(r["ok"])
                self.assertTrue(r["parcial"])
                self.assertEqual(len(r["texto"]), c.LIMITE_PREVIA)
                self.assertFalse(c.previa("../a.md")["ok"])
                self.assertFalse(c.previa("0"*64)["ok"])
                arq.unlink()
                self.assertFalse(c.previa(ident)["ok"])

    def test_fora_da_raiz_e_nao_indexado(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            pasta = raiz / "conversas"
            pasta.mkdir()
            arq = pasta / "nao_indexado.md"
            arq.write_text("texto", encoding="utf-8")
            with patch.object(c, "PASTA_CONVERSAS", return_value=d), patch.object(c, "indice", return_value=[]):
                self.assertIsNone(c._arquivo_indexado(raiz / "fora.md"))
                self.assertIsNone(c._arquivo_indexado(pasta / "arquivo.txt"))
                self.assertFalse(c.previa(c._arquivo_indexado(arq)[1])["ok"])

if __name__ == "__main__":
    unittest.main()
