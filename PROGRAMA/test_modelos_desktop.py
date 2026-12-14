"""Regressão da seleção do modelo na edição desktop original."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
import bim_provedores as p

class ModelosDesktopTests(unittest.TestCase):
    def test_aliases_sem_filtro(self):
        self.assertEqual(p._nomes_modelos({"models":[{"name":"gemma4:latest"},{"model":"dolphin:latest"},{"name":"gemma4:latest"},None,{}]}), ["gemma4:latest","dolphin:latest"])
        for invalid in (None, [], {}, {"models":None}, {"models":"bad"}):
            self.assertEqual(p._nomes_modelos(invalid), [])

    def test_troca_sem_reiniciar(self):
        with tempfile.TemporaryDirectory() as d:
            pasta=Path(d)
            with patch.object(p,"PASTA",pasta), patch.object(p,"CONFIG",pasta/"config.json"), patch.object(p,"_ollama_modelos",return_value=["gemma4:latest","dolphin:latest"]), patch.object(p.bim_segredos,"configurado",return_value=False):
                p.configurar("ollama","gemma4:latest")
                self.assertEqual(p._config()["modelos"]["ollama"],"gemma4:latest")
                p.configurar("ollama","dolphin:latest")
                self.assertEqual(p._config()["modelos"]["ollama"],"dolphin:latest")
                with self.assertRaises(ValueError):
                    p.configurar("ollama","inexistente:latest")
                self.assertEqual(p._config()["modelos"]["ollama"],"dolphin:latest")

    def test_prioridade_e_fallback(self):
        nomes = ["dolphin:latest", "gemma4:latest"]
        self.assertEqual(p.escolher_modelo_local(nomes), "gemma4:latest")
        self.assertEqual(p.escolher_modelo_local(nomes, "dolphin:latest"), "dolphin:latest")
        self.assertEqual(p.escolher_modelo_local(nomes, "ausente"), "gemma4:latest")
        self.assertEqual(p.escolher_modelo_local(nomes, "gemma4:latest", forçado="dolphin:latest"), "dolphin:latest")
        self.assertEqual(p.escolher_modelo_local([]), "")

if __name__ == "__main__":
    unittest.main()
