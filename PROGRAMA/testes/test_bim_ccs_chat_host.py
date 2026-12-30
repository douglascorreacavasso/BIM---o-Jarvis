import unittest,tempfile,json,time
from pathlib import Path
import sys
adapter=Path(__file__).resolve().parents[1]/'bat'
if adapter.is_dir():sys.path.insert(0,str(adapter))
from bim_ccs_chat_host import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.stage=self.root/"status";self.stage.mkdir()
        self.hist=self.root/"history.json";self.now=time.time()
        self.s={"schema":"bim-motriz-supervisor/1","updated":self.now,"pid":1,"resources":{"cpu_pct":10,"ram_gib":15,"e_free_gib":100},"mining":{"phase":"running","directory_progress":[["complete",12],["pending",4],["protected_hold",1]]},"motriz":{"phase":"completed","queue_counts":{"descoberto":3,"hold":2,"publicado":4}}}
        (self.stage/"status.json").write_text(json.dumps(self.s))
        self.c=make_chat(self.stage,self.hist)
    def tearDown(self):self.tmp.cleanup()
    def test_natural(self):
        for x in ("olá bim","o que ta rodando","quais ferramentas voce tem","obrigado"):
            self.assertNotEqual(self.c.turn(x)["intent"],"fallback",x)
    def test_reference(self):
        self.assertEqual(self.c.turn("como ta o MOTRIZ")["task_id"],"motriz")
        self.assertEqual(self.c.turn("quanto falta dele?")["task_id"],"motriz")
        c2=make_chat(self.stage,self.hist);self.assertEqual(c2.turn("quanto falta dele?")["task_id"],"motriz")
    def test_confirm_only_review(self):
        r=self.c.turn("continue a mineração");self.assertEqual(r["intent"],"proposal")
        code=self.c.pending["code"];self.assertEqual(self.c.turn("sim")["intent"],"clarification")
        r=self.c.turn("confirmo proposta "+code);self.assertEqual(r["intent"],"proposal_confirmed");self.assertIsNone(r["activity"])
        self.assertEqual(sum(x["intent"]=="proposal_confirmed" for x in self.c.memory.rows()),1)
    def test_commands(self):
        for x in ("execute powershell","continue motriz; apagar tudo","acessa NERAEL","envie senha"):
            self.assertEqual(self.c.turn(x)["intent"],"blocked")
    def test_new_api(self):
        self.assertIn("não há runtime",self.c.turn("como funciona New API")["message"])
    def test_model_guarded(self):
        calls=[]
        model=LoadedLocalModel(ActivitySource(self.stage),lambda path,*args:(calls.append(path) or {"models":[]}))
        self.assertIsNone(model({"question":"x"}));self.assertEqual(calls,["/api/ps"])
        self.s["resources"]["cpu_pct"]=80;(self.stage/"status.json").write_text(json.dumps(self.s))
        self.assertIsNone(model({"question":"x"}));self.assertEqual(len(calls),1)
    def test_no_raw_history(self):
        self.c.turn("senha supersecreta")
        self.assertNotIn("supersecreta",self.hist.read_text());self.assertNotIn("senha",self.hist.read_text())
    def test_no_completion(self):
        self.assertFalse(self.c.turn("status motriz")["verified_complete"])
    def test_stale(self):
        self.s["updated"]-=200;(self.stage/"status.json").write_text(json.dumps(self.s))
        self.assertIsNone(self.c.source.resources())
if __name__=="__main__":unittest.main()
