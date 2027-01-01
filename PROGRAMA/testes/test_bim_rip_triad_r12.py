import copy, json, unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"motor"))
from bim_rip_triad_r12 import review, expected_record, review_contract, select_review, reconcile_review, PROVIDER, ARTIFACT, digest
from test_bim_rip_supervisor_r10 import fixture
from bim_rip_recovery_r11 import normalize

def staged_grant(o, name="PLAYER", expected_sha=None):
    x=o["objectives"][name]
    return {"schema":"bim.rip-staging-review-grant/1","grantId":"fixture-grant-1",
            "projectId":x["projectId"],"revision":x["revision"],"providerId":PROVIDER,
            "purpose":"verify_staged_evidence_sha","stageOnly":True,
            "allowedCapabilities":["files.sha256"],"allowedEffects":["read_only"],
            "expectedSha":expected_sha or digest("synthetic artifact"),"issuedAt":100,"expiresAt":200}

class R12(unittest.TestCase):
    def setUp(self):
        self.obs=fixture(); self.target=self.obs["objectives"]["OctoPrint"]
        self.receipt=self.target["externalEvidence"]; self.key,self.record=expected_record(self.receipt,self.target)
    def reader(self,key,scope):
        self.assertEqual(key,self.key);self.assertEqual(scope,self.record["scope"])
        return copy.deepcopy(self.record)
    def test_baseline_draft_vs_registered(self):
        baseline=normalize(self.obs)
        new=review(self.obs,read_registered=self.reader)
        self.assertEqual(baseline["objectives"]["OctoPrint"]["state"],"draft_objective_review")
        self.assertTrue(new["objectives"]["OctoPrint"]["verifiedCapability"]["capabilityComplete"])
        self.assertEqual(new["objectives"]["OctoPrint"]["state"],"capability_adopted_verified")
        self.assertEqual(new["objectives"]["OctoPrint"]["nativeState"],"draft_objective_review")
        self.assertEqual(new["lesson"]["event"],"new_verified_learning_candidate")
        for name in self.obs["objectives"]:
            if name!="OctoPrint":self.assertEqual(new["objectives"][name],baseline["objectives"][name])
        for k in ("objectiveComplete","executionConfirmed","authorityCreated","globalComplete"):self.assertIs(new[k],False)
        self.assertEqual(new["productionDispatches"],0)
    def test_missing_observer_receipt_fills_from_native(self):
        self.target.pop("externalEvidence")
        v=review(self.obs,read_external=lambda _target:self.receipt,read_registered=self.reader)
        self.assertEqual(v["objectives"]["OctoPrint"]["capabilityReview"],"registered_capability_verified_no_replay")
    def test_no_registry_no_claim(self):
        r=review(self.obs)
        self.assertEqual(r["objectives"]["OctoPrint"]["capabilityReview"],"observed_only_registry_unavailable")
        self.assertIsNone(r["lesson"])
    def test_native_confirmation_missing_no_claim(self):
        r=review(self.obs,read_registered=lambda *_:None)
        self.assertEqual(r["objectives"]["OctoPrint"]["capabilityReview"],"observed_only_native_confirmation_required")
        self.assertIsNone(r["lesson"])
    def test_repeat_receipt_no_replay(self):
        one=review(self.obs,read_registered=self.reader)
        two=review(self.obs,read_registered=self.reader,prior=one)
        self.assertEqual(two["lesson"]["event"],"same_receipt_no_replay")
        self.assertEqual(one["lesson"]["lessonId"],two["lesson"]["lessonId"])
        self.assertEqual(two["productionDispatches"],0)
    def test_registry_scope_or_flags_tampered(self):
        for k,v in [("receiptId","false"),("scopeDigest","0"*64),("resultSha","0"*64),
                    ("objectiveComplete",True),("authorityCreated",True),("productionDispatches",False)]:
            with self.subTest(k=k):
                bad={**self.record,k:v}
                r=review(self.obs,read_registered=lambda *_:bad)
                self.assertEqual(r["objectives"]["OctoPrint"]["capabilityReview"],"hold_evidence_or_registry_diverged")
                self.assertNotIn("verifiedCapability",r["objectives"]["OctoPrint"])
                self.assertIsNone(r["lesson"])
    def test_revision_drift(self):
        self.target["revision"]=2
        r=review(self.obs,read_registered=self.reader)
        self.assertEqual(r["objectives"]["OctoPrint"]["capabilityReview"],"hold_evidence_or_registry_diverged")
    def test_failed_registry_clears_previous_positive(self):
        one=review(self.obs,read_registered=self.reader)
        def unavailable(*_):raise OSError("fixture busy")
        two=review(self.obs,read_registered=unavailable,prior=one)
        self.assertNotIn("verifiedCapability",two["objectives"]["OctoPrint"])
        self.assertIsNone(two["lesson"])
    def test_fresh_receipt_missing_clears_positive(self):
        one=review(self.obs,read_registered=self.reader)
        two=review(self.obs,read_external=lambda _:None,read_registered=self.reader,prior=one)
        self.assertNotIn("verifiedCapability",two["objectives"]["OctoPrint"])
        self.assertEqual(two["objectives"]["OctoPrint"]["capabilityReview"],"no_independent_evidence")
    def test_external_disagreement(self):
        bad=copy.deepcopy(self.receipt);bad["proof"]["total"]=99
        r=review(self.obs,read_external=lambda _:bad,read_registered=self.reader)
        self.assertEqual(r["objectives"]["OctoPrint"]["capabilityReview"],"hold_evidence_or_registry_diverged")
    def test_global_and_hold_guards(self):
        for k,v in [("authorityCreated",True),("globalComplete",True),("dispatches",1)]:
            o=copy.deepcopy(self.obs);o[k]=v
            with self.assertRaises(ValueError):review(o)
        o=copy.deepcopy(self.obs);o["objectives"]["MegaVisi"]["legacyApproval"]=True
        with self.assertRaises(ValueError):review(o)
    def test_data_not_mutated(self):
        before=copy.deepcopy(self.obs)
        review(self.obs,read_registered=self.reader)
        self.assertEqual(before,self.obs)
    def test_no_grant_no_contract(self):
        self.assertIsNone(select_review(self.obs,{},now=120,verify_grant=lambda _:True))
        with self.assertRaises(ValueError):review_contract(self.obs,"PLAYER",{},now=120,verify_grant=lambda _:True)
    def test_independent_grant_verifier_required(self):
        g=staged_grant(self.obs)
        for verifier in [None,lambda _:False,lambda _:1]:
            with self.assertRaises(ValueError):review_contract(self.obs,"PLAYER",g,now=120,verify_grant=verifier)
    def test_grant_exact_scope_and_budget(self):
        g=staged_grant(self.obs)
        a=review_contract(self.obs,"PLAYER",g,now=120,verify_grant=lambda x:x==g)
        b=review_contract(self.obs,"PLAYER",g,now=150,verify_grant=lambda x:x==g)
        self.assertEqual(a,b)
        m=a["mission"];self.assertEqual(m["allowed_capabilities"],["files.sha256"])
        self.assertEqual(m["allowed_effects"],["read_only"])
        self.assertEqual(m["criteria"],[{"predicate_id":"files.sha256.equals","arguments":{"path":ARTIFACT,"sha256":g["expectedSha"]}}])
        self.assertEqual(m["budget"],{"max_tasks":1,"max_attempts_per_task":1,"max_duration_seconds":30,"max_concurrency":1})
        self.assertFalse(a["authorityCreated"])
    def test_wrong_grant_and_unsafe_shape(self):
        g=staged_grant(self.obs)
        for k,v in [("projectId","wrong"),("revision",2),("revision",True),("stageOnly",False),
                    ("providerId","shell"),("allowedCapabilities",["files.sha256","shell.run"]),
                    ("allowedEffects",["external_effect"]),("expectedSha","broken"),("expiresAt",120)]:
            with self.subTest(k=k):
                with self.assertRaises(ValueError):review_contract(self.obs,"PLAYER",{**g,k:v},now=120,verify_grant=lambda _:True)
        with self.assertRaises(ValueError):review_contract(self.obs,"PLAYER",{**g,"path":"../private"},now=120,verify_grant=lambda _:True)
    def test_busy_and_adopted_or_held_never_dispatch(self):
        g=staged_grant(self.obs)
        self.obs["objectives"]["PLAYER"]["busy"]=True
        self.assertIsNone(select_review(self.obs,{"PLAYER":g},now=120,verify_grant=lambda _:True))
        for name in ("OctoPrint","MegaVisi","RoboDK"):
            with self.assertRaises(ValueError):review_contract(self.obs,name,staged_grant(self.obs,name),now=120,verify_grant=lambda _:True)
    def test_one_deterministic_review(self):
        grants={n:staged_grant(self.obs,n) for n in ["ROBOFICINA","PLAYER"]}
        c=select_review(self.obs,grants,now=120,verify_grant=lambda _:True)
        self.assertEqual(c["binding"]["projectId"],self.obs["objectives"]["PLAYER"]["projectId"])
    def test_observed_confirmation_boolean_rejected(self):
        bad=copy.deepcopy(self.receipt);bad["proof"]["total"]=1;bad["proof"]["confirmed"]=True
        basis={k:v for k,v in bad.items() if k not in ("reconciliationId","resultSha")}
        bad["reconciliationId"]=digest([bad["scope"],bad["proof"]]);bad["resultSha"]=digest(basis)
        self.target["externalEvidence"]=bad
        r=review(self.obs,read_registered=lambda *_:None)
        self.assertEqual(r["objectives"]["OctoPrint"]["capabilityReview"],"hold_evidence_or_registry_diverged")
    def test_existing_or_uncertain_review_skips_to_other(self):
        grants={n:staged_grant(self.obs,n) for n in ["ROBOFICINA","PLAYER"]}
        selected=select_review(self.obs,grants,now=120,verify_grant=lambda _:True,
                               lookup_prior=lambda c:{} if c["binding"]["projectId"]==self.obs["objectives"]["PLAYER"]["projectId"] else None,
                               verify_native=lambda *_:False)
        self.assertEqual(selected["binding"]["projectId"],self.obs["objectives"]["ROBOFICINA"]["projectId"])
        self.assertIsNone(select_review(self.obs,grants,now=120,verify_grant=lambda _:True,
                                        lookup_prior=lambda _: {},verify_native=lambda *_:False))
    def test_unrelated_bad_external_does_not_grant_or_prevent_review(self):
        self.target["externalEvidence"]["proof"]["total"]=13
        g=staged_grant(self.obs)
        self.assertIsNone(select_review(self.obs,{},now=120,verify_grant=lambda _:True))
        c=review_contract(self.obs,"PLAYER",g,now=120,verify_grant=lambda x:x==g)
        self.assertEqual(c["mission"]["allowed_effects"],["read_only"])
        self.assertFalse(c["authorityCreated"])
    def test_no_native_proof_no_completion(self):
        g=staged_grant(self.obs);c=review_contract(self.obs,"PLAYER",g,now=120,verify_grant=lambda _:True)
        out=reconcile_review(self.obs,"PLAYER",g,c,{},now=120,verify_grant=lambda _:True,verify_native=lambda *_:True)
        self.assertEqual(out["state"],"hold_no_replay")
        self.assertFalse(out["objectiveComplete"])

if __name__=="__main__": unittest.main(verbosity=2)
