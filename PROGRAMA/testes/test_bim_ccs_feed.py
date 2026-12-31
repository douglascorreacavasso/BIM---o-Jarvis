import json,tempfile,time,unittest
from pathlib import Path
import sys
adapter=Path(__file__).resolve().parents[1]/'bat'
if adapter.is_dir():sys.path.insert(0,str(adapter))
from bim_ccs_feed import Feed, valid_cycles
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.now=time.time();self.history=self.p/"feed.json"
        self.s={"schema":"bim-motriz-supervisor/1","updated":self.now,"pid":42,
            "mining":{"worker_state":"inventory_in_progress","directory_progress":[["complete",12],["pending",2],["protected_hold",1]]},
            "motriz":{"completed_count":1,"queue_counts":{"publicado":4},"campaign":{"remaining":0}},"notices":[]}
        self.status();self.f=Feed(self.p,self.history,now=lambda:self.now)
    def tearDown(self):self.tmp.cleanup()
    def status(self):(self.p/"status.json").write_text(json.dumps(self.s))
    def cycle(self,at,decision,state="waiting_contract",tri=None,phase="waiting_validation"):
        x={"schema":"bim-proactivity-cycle/1","at":at,"m_decision_id":decision,"m_state":state,"d_phase":phase,"native_actions":0,"source_changes":0}
        if tri is not None:x["triangle_jobs"]=tri
        with (self.p/"proactivity-cycle.jsonl").open("a") as f:f.write(json.dumps(x)+"\n")
    def test_baseline(self):
        self.cycle(self.now-10,"same",tri={"M":"metadata_verified"})
        self.assertEqual(self.f.reconcile(),[]);self.assertEqual(self.f.latest(),[])
    def test_closed_replay_dedup(self):
        self.f.reconcile()
        self.cycle(self.now+1,"new",tri={"M":"metadata_verified","D":"metadata_verified"})
        self.cycle(self.now+2,"new",tri={"M":"metadata_verified","D":"metadata_verified"})
        f=Feed(self.p,self.history,now=lambda:self.now+3)
        events=f.reconcile();self.assertGreaterEqual(len(events),3);self.assertEqual(f.reconcile(),[])
        self.assertEqual(sum("confirmaram metadados" in x["message"] for x in events),2)
    def test_mining_and_native(self):
        self.f.reconcile()
        self.s["mining"]["directory_progress"][1][1]=0
        self.s["motriz"]["completed_count"]=2
        self.s["notices"]=[{"job":"motriz-auditado","state":"completed","id":"receipt","at":self.now+1}]
        self.status()
        events=self.f.reconcile();self.assertEqual(len(events),2)
        self.assertTrue(any("ciclo completo ainda" in x["message"] for x in events))
        self.assertEqual(self.f.reconcile(),[])
    def test_publications(self):
        self.f.reconcile();self.s["motriz"]["queue_counts"]["publicado"]+=1;self.status()
        self.assertEqual(len(self.f.reconcile()),1);self.assertEqual(self.f.reconcile(),[])
    def test_not_false_d(self):
        self.f.reconcile();self.cycle(self.now+1,"new",tri={"D":"metadata_verified"})
        events=self.f.reconcile();self.assertTrue(any("não a conclusão" in e["message"] for e in events))
        self.assertFalse(any("objetivo concluído" in e["message"] for e in events))
    def test_malformed_nested_status_no_crash_no_false_events(self):
        self.f.reconcile();self.s["mining"]="invalid";self.s["motriz"]=[1,2];self.s["notices"]=42
        self.status();self.assertEqual(self.f.reconcile(),[])
        self.s["motriz"]={"queue_counts":{"publicado":True},"completed_count":False,"campaign":[]}
        self.s["mining"]={"directory_progress":[["complete",12],["pending",False],["protected_hold",1]]}
        self.status();self.assertEqual(self.f.reconcile(),[])
    def test_future_journal_does_not_poison_cursor(self):
        self.f.reconcile();self.cycle(self.now+10**6,"future")
        self.cycle(self.now+1,"valid")
        events=Feed(self.p,self.history,now=lambda:self.now+2).reconcile()
        self.assertEqual(sum("diagnóstico atualizado" in e["message"] for e in events),1)
        self.assertEqual(json.loads(self.history.read_text())["cursor"],self.now+1)
    def test_same_timestamp_late_append_replayed_once(self):
        self.f.reconcile();self.cycle(self.now+1,"first",tri={"M":"metadata_verified"},phase="waiting_resources")
        f=Feed(self.p,self.history,now=lambda:self.now+2)
        self.assertTrue(f.reconcile());self.cycle(self.now+1,"second",tri={"D":"metadata_verified"})
        events=f.reconcile();self.assertTrue(any(e["kind"]=="D" and "confirmaram metadados" in e["message"] for e in events))
        self.assertEqual(f.reconcile(),[])
    def test_partial_journal_waits_for_newline(self):
        self.f.reconcile();row={"schema":"bim-proactivity-cycle/1","at":self.now+1,"m_decision_id":"new","m_state":"waiting_contract","native_actions":0,"source_changes":0}
        p=self.p/"proactivity-cycle.jsonl";p.write_text(json.dumps(row))
        self.assertEqual(self.f.reconcile(),[])
        with p.open("a") as f:f.write("\n")
        self.assertTrue(self.f.reconcile())
    def test_bool_zero_not_a_verified_receipt(self):
        self.f.reconcile();row={"schema":"bim-proactivity-cycle/1","at":self.now+1,"native_actions":False,"source_changes":0,"triangle_jobs":{"D":"metadata_verified"}}
        (self.p/"proactivity-cycle.jsonl").write_text(json.dumps(row)+"\n")
        self.assertEqual(self.f.reconcile(),[])
    def test_conflicting_directory_counts_and_missing_protected(self):
        self.f.reconcile();self.s["mining"]["directory_progress"]=[["complete",12],["pending",2],["pending",0]]
        self.status();self.assertEqual(self.f.reconcile(),[])
    def test_bad_notice_time_never_emits_and_can_be_repaired(self):
        self.f.reconcile();self.s["notices"]=[{"job":"motriz-auditado","state":"completed","id":"receipt","at":self.now+100000}]
        self.status();self.assertEqual(self.f.reconcile(),[])
        self.s["notices"][0]["at"]=self.now+1;self.status()
        self.assertEqual(len(self.f.reconcile()),1);self.assertEqual(self.f.reconcile(),[])
    def test_invalid_cursor_recovers_without_claiming_backlog(self):
        self.f.reconcile();d=json.loads(self.history.read_text());d["cursor"]="broken";self.history.write_text(json.dumps(d))
        self.cycle(self.now+1,"valid")
        self.assertEqual(self.f.reconcile(),[])
        self.cycle(self.now+2,"later");self.assertTrue(self.f.reconcile())
    def test_legacy_checkpoint_remains_readable(self):
        self.f.reconcile();d=json.loads(self.history.read_text());d.pop("cursor_seen");self.history.write_text(json.dumps(d))
        self.cycle(self.now+1,"next");self.assertTrue(self.f.reconcile());self.assertEqual(self.f.reconcile(),[])
    def test_native_feed_tick_calls_real_reconcile_without_ui(self):
        # Exercise the callback the native chat window uses; no physical display.
        from bim_ccs_chat_native import Window
        self.f.reconcile();self.cycle(self.now+1,"later")
        class Root:
            def after(self,ms,fn):self.next_ms=ms
        class Probe:
            feed_tick=Window.feed_tick
            def __init__(self,feed):self.root=Root();self.feed=feed;self.lines=[]
            def add(self,who,msg):self.lines.append((who,msg))
        window=Probe(self.f)
        Window.feed_tick(window)
        self.assertGreater(len(window.lines),0)
        self.assertEqual(window.root.next_ms,15000)
        old=len(window.lines);Window.feed_tick(window);self.assertEqual(len(window.lines),old)
if __name__=="__main__":unittest.main()
