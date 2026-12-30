import unittest,tempfile,pathlib,threading,json
from supervisor_motriz import Supervisor
from motriz_cycle import QUEUE_STATES
class Integration(unittest.TestCase):
    def fixture(self):
        s=object.__new__(Supervisor)
        s.guard=threading.RLock();s.url=None;s.clock=lambda:100
        q=dict.fromkeys(QUEUE_STATES,0)
        q.update(descoberto=92,hold=13,publicado=18)
        s.state={"enabled":True,"state":"running","mining":{"phase":"running"},
                 "motriz":{"phase":"completed","campaign":{"status":"completed","remaining":0},
                           "queue_counts":q,"queue_total":123},"notices":[]}
        return s
    def test_public_keeps_native_phase_and_cycle_separate(self):
        s=self.fixture()
        d=s.public()
        self.assertEqual(d["motriz"]["phase"],"completed")
        self.assertEqual(d["motriz_cycle"]["phase"],"waiting_cycle_review")
        self.assertEqual(d["motriz_cycle"]["unresolved"],105)
        self.assertFalse(d["motriz_cycle"]["cycle_complete"])
        self.assertFalse(d["motriz_cycle"]["dispatch_authorized"])
        self.assertEqual(s.state["motriz"]["phase"],"completed")
    def test_mining_tick_observes_counts_without_launch(self):
        s=self.fixture()
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)
            status=p/"status.json"
            data={"state":"processing","pid":123,"source":str(p),
                  "source_changes":0,"training_claim":False,
                  "by_category":[["extracted",1,5,1000],["protected_hold",8,99,900]],
                  "directory_progress":[["complete",3]],"file_status":[["extracted",5,1000]]}
            status.write_text(json.dumps(data),encoding="utf8")
            s.recipe={"status":status,"python":p/"python.exe","worker":p/"worker.py","origin":p}
            s.match_pid=lambda *a:True
            s.launch=lambda *a:self.fail("Launch called during observation")
            m=s.mining_tick(True)
            self.assertEqual(m["phase"],"running")
            self.assertEqual(m["intake"]["extracted_rows"],5)
            self.assertEqual(m["intake"]["state"],"explicit_insight_producer_missing")
            self.assertEqual(m["intake"]["inbox_records"],0)
if __name__=="__main__":unittest.main(verbosity=2)
