import unittest
import hashlib
from dataclasses import replace
from motriz_workflow import *
def H(x):return hashlib.sha256(x.encode()).hexdigest()
class Lab:
    def __init__(self):self.w=new_work("fixture",H("source"));self.n=0
    def data(self,claims,**kw):
        self.n+=1
        return dict(source_sha=self.w.source_sha,project=self.w.project,step=self.w.step,
                    previous=self.w.last_receipt,receipt=H(str(self.n)),claims=claims,**kw)
    def put(self,claims):
        self.w=advance(self.w,self.data(claims),lambda w,r:True);return self.w
    def intake(self):return self.put(dict(mining_receipt_sha=H("mine"),authorized_scope=True,source_preserved=True))
    def qualify(self,disposition="motor_novel",rights="verified_authorized"):
        return self.put(dict(provenance_sha=H("prov"),rights=rights,disposition=disposition))
    def dedup(self,disposition="motor_novel",existing=None):
        return self.put(dict(signature_sha=H("semantic"),native_catalog_sha=H("catalog"),comparison=disposition,
                        semantic_proof_sha=H("proof-dedup"),existing_motor_id=existing))
    def contract(self):
        return self.put(dict(contract_sha=H("contract"),signature_sha=H("semantic"),safe_export_sha=H("safe")))
    def prove(self):
        return self.put(dict(contract_sha=H("contract"),proof_sha=H("proof"),passed=True,
                             native_factory=True,independent_oracle=True,no_regression=True))
    def register(self,motor="fixture-motor"):
        return self.put(dict(contract_sha=H("contract"),proof_sha=H("proof"),native_receipt_sha=H("register"),
                        motor_id=motor,activation=False))
    def pubclaims(self):
        return dict(motor_id=self.w.motor_id,registry_proof_sha=H("proof"),registry_receipt_sha=H("register"),
                    payload_sha=H("payload"),approval_sha=H("approval"),remote_commit="f"*40,remote_readback_sha=H("payload"))
    def publish(self):return self.put(self.pubclaims())
    def handoff(self,factory,disposition="absorbed_verified"):
        return self.put(dict(factory=factory,disposition=disposition,receipt_sha=H("factory-"+factory)))
    def until_registry(self):
        self.intake();self.qualify();self.dedup();self.contract();self.prove();self.register()
class TestWorkflow(unittest.TestCase):
    def test_novelty_full_chain(self):
        x=Lab();x.until_registry();x.publish()
        for f in FACTORIES:
            self.assertFalse(proposal(x.w)["terminal_item"]);x.handoff(f)
        self.assertTrue(proposal(x.w)["terminal_item"])
        self.assertFalse(proposal(x.w)["dispatch_authorized"])
        self.assertFalse(proposal(x.w)["publication_authorized"])
    def test_non_motor_does_not_create(self):
        x=Lab();x.intake();x.qualify("non_motor")
        self.assertEqual(x.w.step,"factory_handoffs")
        self.assertIsNone(x.w.motor_id)
        for f in FACTORIES:x.handoff(f,"not_applicable_reviewed")
        self.assertEqual(x.w.step,"closed")
    def test_hold_requires_new_verified_review(self):
        x=Lab();x.intake();x.qualify("source_hold","unresolved")
        self.assertEqual(x.w.step,"qualify");self.assertFalse(proposal(x.w)["terminal_item"])
        x.qualify();self.assertEqual(x.w.step,"dedup")
    def test_duplicate_reuse_not_registered(self):
        x=Lab();x.intake();x.qualify("motor_reuse");x.dedup("motor_reuse","existing")
        self.assertEqual(x.w.step,"factory_handoffs")
        self.assertEqual(x.w.motor_id,"existing");self.assertIsNone(x.w.registration_sha)
    def test_upgrade_must_preserve_id(self):
        x=Lab();x.intake();x.qualify("motor_upgrade");x.dedup("motor_upgrade","existing")
        x.contract();x.prove()
        with self.assertRaises(Refused):x.register("duplicate")
        x.register("existing")
    def test_cross_source_and_replay(self):
        x=Lab();d=x.data(dict(mining_receipt_sha=H("mine"),authorized_scope=True,source_preserved=True))
        for key,value in [("source_sha",H("other")),("project","other"),("step","registry"),("previous",H("bad"))]:
            with self.assertRaises(Refused):advance(x.w,dict(d,**{key:value}),lambda w,r:True)
        x.w=advance(x.w,d,lambda w,r:True)
        with self.assertRaises(Refused):
            advance(x.w,d,lambda w,r:True)
        d2=x.data(dict(provenance_sha=H("prov"),rights="verified_authorized",disposition="motor_novel"))
        d2["receipt"]=d["receipt"]
        with self.assertRaises(Refused):advance(x.w,d2,lambda w,r:True)
    def test_external_verifier_mandatory(self):
        x=Lab();d=x.data(dict(mining_receipt_sha=H("mine"),authorized_scope=True,source_preserved=True))
        for v in (None,lambda w,r:False,lambda w,r:1):
            with self.assertRaises(Refused):advance(x.w,d,v)
    def test_no_motor_from_metadata(self):
        x=Lab();x.intake()
        with self.assertRaises(Refused):x.qualify("motor_novel","unresolved")
        with self.assertRaises(Refused):x.register()
    def test_failed_proof_not_registerable(self):
        x=Lab();x.intake();x.qualify();x.dedup();x.contract()
        with self.assertRaises(Refused):x.put(dict(contract_sha=H("contract"),proof_sha=H("proof"),
            passed=True,native_factory=True,independent_oracle=False,no_regression=True))
        self.assertEqual(x.w.step,"factory_proof")
    def test_publication_gates(self):
        x=Lab();x.until_registry()
        for k,v in [("approval_sha",None),("remote_readback_sha",H("wrong")),("registry_receipt_sha",H("wrong")),
                    ("remote_commit","invalid"),("motor_id","other")]:
            with self.assertRaises(Refused):x.put(dict(x.pubclaims(),**{k:v}))
        self.assertEqual(x.w.step,"remote_publication")
    def test_factory_no_fake_completion(self):
        x=Lab();x.until_registry();x.publish();x.handoff("regras")
        with self.assertRaises(Refused):x.handoff("regras")
        with self.assertRaises(Refused):x.handoff("unknown")
        self.assertEqual(len(proposal(x.w)["required_factory_handoffs"]),3)
if __name__=="__main__": unittest.main(verbosity=2)
