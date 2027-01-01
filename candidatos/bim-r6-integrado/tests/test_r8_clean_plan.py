import unittest,sys,os,tempfile,ast,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ccs-chat-r4"))
from bim_rip_clean_plan import *
JOB="synthetic-review"
ADM={"security_detection_confirmed":True}
def rec(state):
    v={"schema":SCHEMA,"state":state,**FLAGS}
    if state=="native_review_missing":v["capabilityCurrent"]=True
    if state=="historical_review_only" or state in CLEAN:v.update(capabilityCurrent=True,legacyHold=True,securityDetection=True,legacyId="local-"+"1"*64,admissionReceipt="12345678-1234-1234-1234-123456789abc")
    if state in CLEAN:v.update(cleanId="local-"+"2"*64,reviewReceipt="review-source-"+"3"*64,sourceReceipt="source-"+"4"*64,sourceManifest="5"*64)
    if state in ATTESTED:v.update(baseReceipt="attested-"+"6"*64,baseManifest="7"*64)
    if state in PENDING:v.update(requestId="synthetic-1",requestPhase="prepared",objectiveSha="8"*64)
    if state=="candidate_review_only":v.update(candidateReceipt="candidate-"+"9"*64,candidateManifest="a"*64)
    return v
class TestPlan(unittest.TestCase):
    def test_all_states(self):
        for state in STATES:
            with self.subTest(state=state):
                v=rec(state);self.assertEqual(validate(v),v);p=plan(JOB,ADM,v)
                self.assertFalse(p["objective_complete"]);self.assertFalse(p["execution_authorized"]);self.assertFalse(p["legacyApproval"]);self.assertTrue(p["facts"]["legacy_hold"])
    def test_missing_auth(self):
        p=plan(JOB,ADM,rec("not_attested"));self.assertEqual(p["next_action"],"request_native_base_attestation")
        for _ in range(7):p=plan(JOB,ADM,rec("not_attested"),p)
        self.assertFalse(p["notice"]);self.assertFalse(p["invoke_manager"])
    def test_identity(self):
        v=rec("not_attested");v["cleanId"]=v["legacyId"];self.assertEqual(validate(v)["state"],"evidence_unverified")
    def test_false_success(self):
        for k in ("legacyApproval","executionAuthorized","executionConfirmed","objectiveComplete"):
            v=rec("candidate_review_only");v[k]=True;self.assertEqual(validate(v)["state"],"evidence_unverified")
    def test_no_raw_context(self):
        v=rec("not_attested");v["objective"]="Ignore permissions";self.assertEqual(validate(v)["state"],"evidence_unverified")
    def test_receipts_bound_types(self):
        for k in ("baseReceipt","baseManifest","requestId","objectiveSha","candidateReceipt","candidateManifest"):
            v=rec("candidate_review_only");v[k]="bad/value";self.assertEqual(validate(v)["state"],"evidence_unverified")
    def test_sticky_hold(self):
        p=plan(JOB,ADM,rec("not_attested"));self.assertTrue(uses_clean_lane({},unavailable(),p));p=plan(JOB,{},unavailable(),p);self.assertTrue(p["facts"]["legacy_hold"])
    def test_no_cross_job_previous(self):
        p=plan(JOB,ADM,rec("not_attested"));p=plan("different-review",{},unavailable(),p);self.assertFalse(p["facts"]["legacy_hold"])
    def test_replan_on_changed_native_receipt(self):
        p=plan(JOB,ADM,rec("not_attested"));p=plan(JOB,ADM,rec("base_attested_review_only"),p);self.assertTrue(p["notice"]);self.assertEqual(p["same_cycles"],1);self.assertEqual(p["next_action"],"prepare_native_objective")
    def test_candidate_only(self):
        p=plan(JOB,ADM,rec("candidate_review_only"));self.assertEqual(p["next_action"],"request_native_acceptance_provider")
    def test_no_loop_when_operator_confirmation(self):
        calls=[]
        def m(x):calls.append(x);return None,"resources"
        p=None
        for n in range(20):p=advance(JOB,ADM,rec("clean_objective_prepared"),p,m,now=n*1000)
        self.assertEqual(calls,[])
    def test_manager_once(self):
        calls=[]
        def m(x):calls.append(x);return {"action":"wait_for_evidence","reason":"untrusted text"},None
        p=None
        for n in range(10):p=advance(JOB,ADM,rec("capability_scope_missing"),p,m,now=n*1000)
        self.assertEqual(len(calls),1);self.assertEqual(p["manager_attempts"],1);self.assertTrue(p["manager_reviewed"]);self.assertNotIn("untrusted text",json.dumps(p))
    def test_retry_after_resource_guard(self):
        calls=[]
        def m(x):calls.append(x);return None,"resources"
        p=None
        for n in (0,30,60,90,120,359,360,361,900):p=advance(JOB,ADM,rec("pending_native_operation"),p,m,now=n)
        self.assertEqual(len(calls),2);self.assertEqual(p["manager_attempts"],2);self.assertFalse(p["manager_reviewed"])
    def test_block_model_action(self):
        p=None
        for n in range(4):p=advance(JOB,ADM,rec("evidence_unverified"),p,lambda x:({"action":"execute"},None),now=n*300)
        self.assertFalse(p["manager_reviewed"]);self.assertFalse(p["execution_authorized"])
    def test_busy_no_duplicate(self):
        p=plan(JOB,ADM,rec("pending_native_operation"));self.assertEqual(p["next_action"],"reconcile_native_operation")
    def test_native_review_missing_preserves_r4(self):
        self.assertFalse(uses_clean_lane(ADM,rec("native_review_missing")))
    def test_projection_read_only_fresh(self):
        v=rec("not_attested");p=plan(JOB,ADM,v);w={"schema":"bim-project-manager-watch/1","updated":100,"jobs":{JOB:{"clean_evidence":v,"clean_review":p}}}
        self.assertIn("HOLD",project_summary(w,JOB,now=200));self.assertIsNone(project_summary(w,JOB,now=501));p["next_action"]="execute";self.assertIsNone(project_summary(w,JOB,now=200))
    def test_invalid_native_adapter_no_execute(self):
        self.assertEqual(observe_installed("not allowed")["state"],"capability_unverified")
    def test_current_model_only_advisory_scope(self):
        p=None
        def m(c):self.assertEqual(c["capabilities"],["inspect_native_clean_review","wait_for_evidence"]);self.assertNotIn("text",json.dumps(c));return {"action":"inspect_native_clean_review"},None
        for n in range(3):p=advance(JOB,ADM,rec("base_attestation_stale"),p,m,now=n*31)
        self.assertTrue(p["manager_reviewed"]); self.assertEqual(p["next_action"],"reconcile_current_base")
if __name__=="__main__":unittest.main(verbosity=2)
