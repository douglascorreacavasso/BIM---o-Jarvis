import unittest
from motriz_cycle import QUEUE_STATES, project_cycle
def fixture(source="running",native="completed",discovered=92,held=13,published=18,**other):
    q=dict.fromkeys(QUEUE_STATES,0)
    q.update(descoberto=discovered,hold=held,publicado=published,**other)
    return {"phase":source},{"phase":native,"queue_counts":q,"queue_total":sum(q.values()),
                            "campaign":{"status":"completed","remaining":0}}
class CycleTests(unittest.TestCase):
    def test_live_exact_counts(self):
        d=project_cycle(*fixture())
        self.assertEqual(d["unresolved"],105)
        self.assertEqual(d["pending_review"],105)
        self.assertEqual(d["phase"],"waiting_cycle_review")
        self.assertEqual(d["native_phase"],"completed")
        self.assertIn("authorize_new_bounded_campaign_for_eligible_work",d["next_required"])
        self.assertFalse(d["cycle_complete"])
    def test_source_open_after_queue_drained(self):
        d=project_cycle(*fixture(discovered=0,held=0))
        self.assertEqual(d["phase"],"waiting_mining")
    def test_proof_required_even_when_empty(self):
        d=project_cycle(*fixture(source="completed",discovered=0,held=0))
        self.assertEqual(d["phase"],"waiting_cycle_evidence")
        self.assertFalse(d["cycle_complete"])
    def test_possible_execution_preserves_status(self):
        for phase in ("running","held","error","waiting_resources","paused","paused_recovery",
                      "waiting_ui_authorization","request_sent"):
            d=project_cycle(*fixture(native=phase))
            self.assertEqual(d["phase"],phase)
            self.assertFalse(d["dispatch_authorized"])
            self.assertFalse(d["publication_authorized"])
    def test_integrity(self):
        for mut in (lambda t:t["queue_counts"].pop("hold"),
                    lambda t:t["queue_counts"].update(publicado=True),
                    lambda t:t.update(queue_total=5),
                    lambda t:t["queue_counts"].update(fake=0)):
            m,t=fixture();mut(t)
            d=project_cycle(m,t)
            self.assertIsNone(d["unresolved"])
            self.assertEqual(d["phase"],"waiting_cycle_evidence")
    def test_hold_never_completed(self):
        d=project_cycle(*fixture(source="completed",discovered=0))
        self.assertEqual(d["phase"],"waiting_cycle_review")
    def test_pending_stage_separation(self):
        d=project_cycle(*fixture(discovered=0,held=0,selecionado=1,melhorado=2,testado=3,aprovado=4,registrado=5))
        self.assertEqual((d["pending_review"],d["pending_validation"],d["pending_registration"],d["pending_publication"]),(0,6,4,5))
        self.assertIn("request_publication_review_and_verify_remote_commit",d["next_required"])
    def test_malformed(self):
        for m,t in [(None,None),({},{"phase":[]}),({"phase":{}},{"phase":"completed"})]:
            self.assertFalse(project_cycle(m,t)["cycle_complete"])
    def test_no_fake_evidence(self):
        m,t=fixture(source="completed",discovered=0,held=0)
        t.update(cycle_complete=True,automatic_publication=True,dispatch_authorized=True)
        self.assertFalse(project_cycle(m,t)["cycle_complete"])
        self.assertFalse(project_cycle(m,t)["publication_authorized"])
if __name__=="__main__": unittest.main(verbosity=2)
