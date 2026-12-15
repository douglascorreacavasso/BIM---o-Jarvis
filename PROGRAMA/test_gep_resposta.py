"""Testa o registro da resposta com SQLite temporário e contrato simulado."""
import hashlib
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
with patch.dict(sys.modules, {"gep": SimpleNamespace(GEP=object)}):
    import bim_gep as g


class RegistroResposta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.con = sqlite3.connect(":memory:")
        self.addCleanup(self.con.close)
        self.con.execute("CREATE TABLE gep_episodios (id TEXT PRIMARY KEY, saida_arquivo TEXT, saida_sha TEXT)")
        self.con.execute("INSERT INTO gep_episodios VALUES ('ep1', NULL, NULL)")
        self.con.commit()
        self.grafo = SimpleNamespace(con=self.con, lote=lambda: self.con, no_arquivo=Mock())
        self.pasta = Path(self.tmp.name)
        for p in (patch.object(g, "abrir", return_value=self.grafo), patch.object(g, "PASTA_RESPOSTAS", str(self.pasta)), patch.object(g, "_gep", None)):
            p.start()
            self.addCleanup(p.stop)

    def test_episodio_inexistente_nao_cria_arquivo(self):
        self.assertFalse(g.turno_resposta("ausente", "Resposta")["ok"])
        self.assertEqual(list(self.pasta.rglob("*.txt")), [])
        self.grafo.no_arquivo.assert_not_called()

    def test_resposta_vazia_nao_cria_arquivo(self):
        self.assertFalse(g.turno_resposta("ep1", "  ")["ok"])
        self.assertEqual(list(self.pasta.rglob("*.txt")), [])

    def test_falha_de_gravacao_nao_e_sucesso(self):
        with patch.object(g, "_salvar_resposta", return_value=None):
            r = g.turno_resposta("ep1", "Resposta")
        self.assertFalse(r["ok"])
        self.assertIn("gravar", r["erro"])
        self.grafo.no_arquivo.assert_not_called()

    def test_arquivo_e_sha_correspondem(self):
        r = g.turno_resposta("ep1", "Resposta útil", "ollama · teste")
        self.assertTrue(r["ok"])
        arq = Path(r["resposta_arquivo"])
        self.assertEqual(arq.read_text(encoding="utf-8"), "Resposta útil")
        saida, sha = self.con.execute("SELECT saida_arquivo, saida_sha FROM gep_episodios WHERE id='ep1'").fetchone()
        self.assertEqual(saida, str(arq))
        self.assertEqual(sha, hashlib.sha256(arq.read_bytes()).hexdigest())
        self.grafo.no_arquivo.assert_called_once()

    def test_retentativa_reutiliza_arquivo(self):
        self.grafo.no_arquivo.side_effect = [sqlite3.OperationalError("database is locked"), None]
        with patch.object(g.time, "sleep"), patch.object(g, "_salvar_resposta", wraps=g._salvar_resposta) as salvar:
            r = g.turno_resposta("ep1", "Resposta")
        self.assertTrue(r["ok"])
        salvar.assert_called_once()
        self.assertEqual(len(list(self.pasta.rglob("*.txt"))), 1)
        self.assertEqual(self.grafo.no_arquivo.call_count, 2)

    def test_falha_do_banco_preserva_arquivo_sem_confirmar(self):
        self.grafo.no_arquivo.side_effect = sqlite3.DatabaseError("falha")
        r = g.turno_resposta("ep1", "Resposta")
        self.assertFalse(r["ok"])
        self.assertTrue(r["arquivo_preservado"])
        self.assertEqual(len(list(self.pasta.rglob("*.txt"))), 1)
        self.assertIsNone(self.con.execute("SELECT saida_arquivo FROM gep_episodios").fetchone()[0])

    def test_turno_informa_falha_parcial(self):
        with patch.object(g, "turno_inicio", return_value={"ok":True,"ep":"ep1"}), patch.object(g, "turno_resposta", return_value={"ok":False,"erro":"disco"}):
            r = g.turno("Pedido", resposta="Resposta")
        self.assertTrue(r["ok"])  # início confirmado; resposta não confirmada
        self.assertFalse(r["resposta_registrada"])
        self.assertEqual(r["erro_resposta"], "disco")


if __name__ == "__main__":
    unittest.main()
