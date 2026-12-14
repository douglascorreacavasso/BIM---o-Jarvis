"""Regressão da seleção do modelo na edição desktop original."""
import sys
import json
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

    def test_configuracao_concorrente_preserva_campos(self):
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory() as d:
            pasta = Path(d)
            with patch.object(p, "PASTA", pasta), patch.object(p, "CONFIG", pasta/"config.json"), patch.object(p, "_ollama_modelos", return_value=["local:latest"]), patch.object(p.bim_segredos, "configurado", return_value=False):
                for i in range(20):
                    with ThreadPoolExecutor(max_workers=2) as ex:
                        a = ex.submit(p.configurar, "ollama", "local:latest", ativar=False)
                        b = ex.submit(p.configurar, "openai", "modelo-" + str(i), ativar=False)
                        a.result()
                        b.result()
                    c = p._config()
                    self.assertEqual(c["modelos"]["ollama"], "local:latest")
                    self.assertEqual(c["modelos"]["openai"], "modelo-" + str(i))
                    self.assertEqual(c["ativo"], "ollama")
                    self.assertEqual(list(pasta.glob("*.tmp")), [])

    def test_falha_na_gravacao_preserva_config_anterior(self):
        with tempfile.TemporaryDirectory() as d:
            pasta = Path(d)
            with patch.object(p, "PASTA", pasta), patch.object(p, "CONFIG", pasta/"config.json"):
                original = p._config()
                p._salvar_config(original)
                with patch.object(p.os, "replace", side_effect=OSError("falha simulada")):
                    with self.assertRaises(OSError):
                        p._salvar_config({"ativo":"openai"})
                self.assertEqual(p._config(), original)
                self.assertEqual(list(pasta.glob("*.tmp")), [])

    def test_config_corrompida_recupera_padrao(self):
        with tempfile.TemporaryDirectory() as d:
            arq = Path(d) / "config.json"
            with patch.object(p, "CONFIG", arq):
                arq.write_text(json.dumps({"ativo": [], "modelos": {"ollama": 123}}), encoding="utf-8")
                self.assertEqual(p._config()["ativo"], "ollama")
                self.assertEqual(p._config()["modelos"]["ollama"], "")

    def test_maestro_mesmo_endereco(self):
        import bim_maestro
        self.assertEqual(bim_maestro.OLLAMA, p.OLLAMA)

    def test_remover_e_ativar_rejeitado_sem_mutacao(self):
        with patch.object(p.bim_segredos, "remover") as remover:
            with self.assertRaises(ValueError):
                p.configurar("openai", remover_chave=True, ativar=True)
            remover.assert_not_called()

if __name__ == "__main__":
    unittest.main()
