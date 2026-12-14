"""Regressões sem Ollama, GPU, rede ou memória real."""
import json
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
import bim_maestro as m


class MaestroRobustez(unittest.TestCase):
    def executar(self, *respostas):
        provedor = SimpleNamespace(
            status=lambda: {"ativo": "externo", "provedores": [
                {"ativo": True, "local": False, "modelo": "teste"}]},
            conversar=Mock(side_effect=respostas))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "placa", return_value=[]):
            resultado = m.pensar("Pergunta", [None, {"quem": "invalido", "fala": "ignorar"},
                                           {"quem": "doug", "fala": "Histórico"}])
        return resultado, provedor.conversar

    def test_campos_malformados_nao_destroem_fala(self):
        r, chamada = self.executar(json.dumps({"falas": [
            {"fala": "Resposta útil.", "imagens": 42, "cartao": {"titulo": []}},
            {"fala": {"invalido": True}}]}))
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["falas"]), 1)
        self.assertEqual(r["falas"][0]["imagens"], [])
        self.assertEqual(r["falas"][0]["cartao"]["titulo"], "")
        self.assertEqual(chamada.call_count, 1)

    def test_vazio_e_recuperacao(self):
        r, chamada = self.executar(None, '{"falas":[]}', "Resposta recuperada.")
        self.assertTrue(r["ok"])
        self.assertEqual(r["falas"][0]["fala"], "Resposta recuperada.")
        self.assertEqual(chamada.call_count, 3)

    def test_json_quebrado_nao_vira_fala(self):
        r, chamada = self.executar('{"campo":', "Resposta simples.")
        self.assertTrue(r["ok"])
        self.assertEqual(r["falas"][0]["fala"], "Resposta simples.")
        self.assertEqual(chamada.call_count, 2)

    def test_metricas_invalidas(self):
        for valor in (None, "123", True, -1, float("nan"), float("inf"), 10 ** 400):
            d = m._medidas_modelo({"eval_count": valor, "eval_duration": 100}, "ollama", "teste", time.monotonic())
            self.assertIsNone(d["tokens_saida"])
            self.assertIsNone(d["tokens_por_s"])
        d = m._medidas_modelo({"eval_count": 20, "eval_duration": 2_000_000_000}, "ollama", "teste", time.monotonic())
        self.assertEqual(d["tokens_por_s"], 10)
        self.assertIsNone(d["carregar_s"])

    def test_contexto_solicitado_nao_inventado(self):
        local = m._medidas_modelo({}, "ollama", "teste", time.monotonic())
        externo = m._medidas_modelo({}, "externo", "teste", time.monotonic())
        self.assertEqual(local["contexto_solicitado"], m.CONTEXTO_OLLAMA)
        self.assertIsNone(externo["contexto_solicitado"])
        self.assertIsNone(local["tokens_entrada"])

    def test_conteudo_ollama(self):
        for valor in (None, [], {"message": []}, {"message": {"content": 42}}):
            self.assertEqual(m._conteudo_ollama(valor), "")
        self.assertEqual(m._conteudo_ollama({"message": {"content": " OK "}}), "OK")


if __name__ == "__main__":
    unittest.main()
