import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
import bim_agenda
import bim_claude

class AvisosTests(unittest.TestCase):
    def test_agenda_lotes(self):
        itens = [{"id": i, "texto": str(i), "quando": f"2026-12-14T08:0{i}"} for i in reversed(range(7))]
        agora = dt.datetime(2026,12,14,12)
        with patch.object(bim_agenda, "_ler", return_value=itens), patch.object(bim_agenda, "_gravar"):
            self.assertEqual([i["id"] for i in bim_agenda.vencidos(agora, marcar=False, limite=3)], [0,1,2])
            self.assertFalse(any(i.get("avisado") for i in itens))
            lotes = [[i["id"] for i in bim_agenda.vencidos(agora, limite=3)] for _ in range(4)]
            self.assertEqual(lotes, [[0,1,2],[3,4,5],[6],[]])

    def test_respostas_lotes(self):
        lidas = set()
        msgs = {"m": {"texto": "pergunta"}}
        resps = {"m": [{"n": i, "texto": str(i)} for i in range(7)]}
        def marcar(e):
            lidas.add((e["id"], e["n"]))
        with patch.object(bim_claude, "estado", side_effect=lambda: (msgs,resps,lidas)), patch.object(bim_claude,"_acrescentar",side_effect=marcar), patch.object(bim_claude,"_escrever_md"):
            self.assertEqual(len(bim_claude.respostas_novas(marcar=False, limite=3)),3)
            self.assertFalse(lidas)
            lotes = [[r["n"] for r in bim_claude.respostas_novas(limite=3)] for _ in range(4)]
            self.assertEqual(lotes, [[0,1,2],[3,4,5],[6],[]])

if __name__ == "__main__":
    unittest.main()
