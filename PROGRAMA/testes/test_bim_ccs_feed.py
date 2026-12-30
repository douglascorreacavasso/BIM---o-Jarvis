import json,tempfile,time,unittest
from pathlib import Path
import sys
adapter=Path(__file__).resolve().parents[1]/'bat'
if adapter.is_dir():sys.path.insert(0,str(adapter))
from bim_ccs_feed import Feed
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
if __name__=="__main__":unittest.main()
