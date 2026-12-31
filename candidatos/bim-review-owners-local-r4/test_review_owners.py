
import hashlib,json,os,sys,time,tempfile,unittest,tkinter
from pathlib import Path
from bim_ccs_chat_host import ActivitySource,Chat,History,make_chat,task_state_label,task_report
from bim_ccs_chat_native import Window,format_reply
from unittest.mock import Mock
NOW=1798756000.0
class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="bim-review-qa-")
        self.stage=Path(self.tmp.name)
        self.status={"schema":"bim-motriz-supervisor/1","pid":42,"updated":NOW,"mining":{"phase":"running","directory_progress":[["complete",10],["pending",2]]},"motriz":{"phase":"completed","audited_pending":0,"queue_counts":{"descoberto":164,"hold":13},"campaign":{"status":"expired","remaining":2}},"resources":{"cpu_pct":5,"ram_gib":20,"e_free_gib":100}}
        self.dup={"schema":"bim-duplicate-diagnosis/1","updated":NOW,"supervisor_pid":42,"phase":"waiting_validation","transferred":True,"action":"handoff_to_dot","next_step":"transferred_to_dot","requires_review":True,"recursive":False,**dict.fromkeys(("source_changes","files_opened","removed","hashes"),0)}
        self.mega={"schema":"bim-megavisi-development/1","updated":NOW,"supervisor_pid":42,"phase":"held","security_detection_confirmed":True,"artifact_state":"missing","phase2_dispatch":False}
        self.strategy={"schema":"bim-motriz-native-strategy/1","state":"awaiting_reconciliation","inflight":{"id":"req1","action":"build"}}
        self.put("status.json",self.status);self.put("duplicate-diagnosis.json",self.dup);self.put("megavisi-development.json",self.mega);self.put("motriz-native-strategy.json",self.strategy)
        self.put("companion-status.json",{"schema":"bim-companion/1","updated":NOW,"job_registry":[{"id":"megavisi-development","title":"MegaVisi","phase":"held"}]})
        self.src=ActivitySource(self.stage,now=lambda:NOW)
        self.ccs=Mock();self.ccs.intent.side_effect=lambda q,a:a.get(q,"unknown")
        self.chat=Chat(self.ccs,self.src,History(self.stage/"history.json"))
        self.chat.project_manager=Mock()
        self.chat.project_manager.turn.side_effect=AssertionError("review must not contact manager")
    def tearDown(self):self.tmp.cleanup()
    def put(self,name,j):(self.stage/name).write_text(json.dumps(j),encoding="utf8")
    def get(self):return {t.id:t for t in self.src()}
    def test_owner_reason_next(self):
        t=self.get();self.assertEqual(list(t),["mining","motriz","duplicates","megavisi"])
        for z in t.values():
            for field in ("Responsável:","Motivo:","Próximo passo:"):self.assertIn(field,z.detail)
            self.assertFalse(z.verified_complete)
    def test_motriz_expired_and_no_receipt(self):
        t=self.get()["motriz"];self.assertIn("2 rodada(s)",t.detail);self.assertIn("não tem recibo final",t.detail);self.assertIn("não tem pendências elegíveis",t.detail);self.assertIn("BIM / MOTRIZ",t.detail)
        self.assertEqual(task_state_label(t),"aguardando conciliação técnica")
    def test_no_false_pending_receipt(self):
        self.strategy["state"]="completed";self.put("motriz-native-strategy.json",self.strategy)
        t=self.get()["motriz"];self.assertNotIn("Conciliar o recibo pendente",t.detail);self.assertNotIn("não tem recibo final",t.detail)
    def test_duplicate_handoff(self):
        t=self.get()["duplicates"];self.assertEqual(t.state,"paused");self.assertIn("transferida ao Dot",task_state_label(t));self.assertIn("BIM não faz busca, hash ou exclusão",t.detail)
    def test_duplicate_mismatch_pid(self):
        self.dup["supervisor_pid"]=17;self.put("duplicate-diagnosis.json",self.dup)
        t=self.get()["duplicates"];self.assertEqual(t.state,"unknown");self.assertNotIn("Dot",t.detail)
    def test_duplicate_false_transfer(self):
        self.dup["transferred"]=False;self.dup["phase"]="transferred";self.put("duplicate-diagnosis.json",self.dup)
        self.assertEqual(self.get()["duplicates"].state,"waiting")
    def test_duplicate_nonzero(self):
        self.dup["removed"]=1;self.put("duplicate-diagnosis.json",self.dup)
        self.assertEqual(self.get()["duplicates"].state,"unknown")
    def test_mega_guard(self):
        t=self.get()["megavisi"];self.assertIn("Kaspersky",t.detail);self.assertIn("Não restaurar, permitir ou reexecutar",t.detail);self.assertIn("Fase 2 não enviada",t.detail)
        self.assertIn("RIP",task_state_label(t))
    def test_mega_stale(self):
        self.mega["updated"]=NOW-371;self.put("megavisi-development.json",self.mega)
        t=self.get()["megavisi"];self.assertEqual(t.state,"unknown");self.assertNotIn("Kaspersky",t.detail)
    def test_no_false_active_mining(self):
        self.status["mining"]["phase"]="waiting_resources";self.put("status.json",self.status)
        self.assertIn("Aguardando os recursos",self.get()["mining"].detail)
    def test_review_general(self):
        r=self.chat.turn("revisão de quem?")
        self.assertEqual(r["intent"],"review_status");self.assertIsNone(r["activity"])
        self.assertEqual(r["message"].count("# "),4);self.chat.project_manager.turn.assert_not_called()
    def test_review_named(self):
        r=self.chat.turn("Por que MegaVisi está retido para revisão?")
        self.assertEqual(r["task_id"],"megavisi");self.assertIn("RIP",r["message"]);self.assertNotIn("# Ciclo MOTRIZ",r["message"]);self.chat.project_manager.turn.assert_not_called()
    def test_review_numbered(self):
        r=self.chat.turn("Tarefa dois e tarefa três, revisão de quem?")
        self.assertEqual(r["message"].count("# "),2);self.assertIn("# Ciclo MOTRIZ",r["message"]);self.assertIn("# Duplicatas E",r["message"])
    def test_review_pronoun(self):
        self.chat.last_task="motriz";r=self.chat.turn("por que está parado?")
        self.assertEqual(r["task_id"],"motriz")
    def test_unsafe_not_intercepted(self):
        self.assertIsNone(self.chat._review_query("por que não executar powershell?"))
        self.assertIsNone(self.chat._review_query("por que não retomar MOTRIZ?"))
        self.assertIsNone(self.chat._review_query("por que o gelo derrete?"))
    def test_missing_status(self):
        self.status["updated"]=NOW-96;self.put("status.json",self.status)
        r=self.chat.turn("revisão de quem?")
        self.assertIn("Não há registros recentes",r["message"]);self.assertNotIn("RIP",r["message"])
    def test_structured_task_list(self):
        self.chat.project_manager=None;r=self.chat.turn("minhas tarefas")
        self.assertEqual(r["intent"],"tasks");self.assertIn("Responsável: Dot",r["message"])
        rows=format_reply("tasks",r["message"]);self.assertIn(("section","Duplicatas E"),rows);self.assertTrue(any(a=="bullet" and "Responsável: Dot" in b for a,b in rows))
    def test_real_native_ui_submit(self):
        # Hidden Tk, same entry point/composer/worker/poll/render, isolated synthetic receipt records.
        self.chat.project_manager=Mock()
        self.chat.project_manager.turn.side_effect=AssertionError("unexpected manager call")
        root=tkinter.Tk();root.withdraw();window=Window(root,self.chat,True)
        try:
            window.quick("revisão de quem?")
            deadline=time.monotonic()+5
            while window.busy and time.monotonic()<deadline:
                root.update();time.sleep(.025)
            self.assertFalse(window.busy);self.assertEqual(window.last["intent"],"review_status")
            message=window.log.get("1.0","end");self.assertIn("Responsáveis e próximos passos",message);self.assertIn("transferida ao Dot",message)
            self.assertIn("Kaspersky",message);self.chat.project_manager.turn.assert_not_called()
        finally:root.destroy()
if __name__=="__main__":unittest.main(verbosity=2)

