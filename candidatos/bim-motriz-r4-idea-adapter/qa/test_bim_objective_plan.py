import unittest
from bim_objective_plan import Evidence,decide
H='a'*64; C='clean'; O='work-development'
def p(kind,digest,**kw):return Evidence(kind,O,C,digest,H,True,True,**kw)
BASE=dict(objective_id=O,candidate_id=C,source_manifest=H,review_registered=True,source_verified=True,contract_complete=True)
TEST=p('independent_test','b'*64,independent=True);FUNC=p('functional_acceptance','c'*64,functional=True,final=True);PUB=p('publication','d'*64,final=True)
def d(**kw):return decide(**(BASE|kw))
class PlanTests(unittest.TestCase):
 def test_round_is_not_objective(self):self.assertFalse(d(proofs=[p('round','b'*64)])['objective_complete'])
 def test_partial_test_is_not_objective(self):self.assertFalse(d(proofs=[TEST])['objective_complete'])
 def test_functional_not_final(self):self.assertFalse(d(proofs=[TEST,p('functional_acceptance','c'*64,functional=True)])['objective_complete'])
 def test_full_verified(self):self.assertTrue(d(proofs=[TEST,FUNC])['objective_complete'])
 def test_scope_wrong(self):self.assertFalse(d(proofs=[TEST,FUNC],candidate_id='other')['objective_complete'])
 def test_publication_missing(self):self.assertFalse(d(proofs=[TEST,FUNC],publication_required=True)['objective_complete'])
 def test_publication_proven(self):self.assertTrue(d(proofs=[TEST,FUNC,PUB],publication_required=True)['objective_complete'])
 def test_reused_receipt(self):self.assertFalse(d(proofs=[TEST,p('functional_acceptance','b'*64,functional=True,final=True)])['objective_complete'])
 def test_no_raw_claim(self):self.assertFalse(d(proofs=[{'kind':'independent_test','verified_by_native_adapter':True},FUNC])['objective_complete'])
 def test_hold_separate(self):
  x=d(proofs=[TEST,FUNC],legacy_hold=True);self.assertTrue(x['objective_complete']);self.assertFalse(x['legacyApproval'])
 def test_hold_protects(self):self.assertEqual(d(proofs=[TEST,FUNC],source_is_hold=True)['state'],'security_hold')
 def test_review_native_authorized_legacy_hold(self):
  x=d(review_registered=False,review_available=True,review_authorized=True,source_is_hold=True);self.assertEqual(x['next_action'],'admit_project_review');self.assertFalse(x['execution_authorized'])
 def test_review_needs_auth(self):self.assertEqual(d(review_registered=False,review_available=True)['state'],'authorization_required')
 def test_missing_contract_idea_proposal(self):self.assertEqual(d(contract_complete=False,objective_kind='motriz_motor_contract')['next_action'],'prepare_nonexecutable_idea_proposal')
 def test_idea_capability_authorized(self):self.assertEqual(d(contract_complete=False,objective_kind='motriz_motor_contract',motriz_idea_available=True,motriz_idea_authorized=True)['next_action'],'submit_nonexecutable_idea')
 def test_idea_without_auth(self):self.assertEqual(d(contract_complete=False,objective_kind='motriz_motor_contract',motriz_idea_available=True)['next_action'],'prepare_nonexecutable_idea_proposal')
 def test_clean_program_not_motor_idea(self):
  x=d(objective_kind='independent_source_validation');self.assertEqual(x['next_action'],'request_native_functional_proof_capability');self.assertNotIn('motriz_nonexecutable_idea',x['missing_adapters'])
 def test_generic_contract_not_motor_idea(self):self.assertEqual(d(contract_complete=False)['next_action'],'request_native_objective_contract')
 def test_work_authorization(self):self.assertEqual(d(work_available=True)['next_action'],'request_work_authorization')
 def test_work_ready_but_not_exec(self):
  x=d(work_available=True,work_authorized=True);self.assertEqual(x['next_action'],'dispatch_authorized_native_work');self.assertFalse(x['execution_authorized'])
 def test_work_active_wait_receipt(self):self.assertEqual(d(work_active=True)['next_action'],'reconcile_native_progress')
 def test_stagnation_replans(self):
  x=d();y=d(previous=x);z=d(previous=y);self.assertTrue(z['invoke_manager']);self.assertFalse(z['objective_complete'])
 def test_new_evidence_resets(self):
  x=d();y=d(previous=x,proofs=[TEST]);self.assertEqual(y['same_cycles'],1)
 def test_no_manager_to_bypass_hitl(self):
  x=d(work_available=True);y=d(work_available=True,previous=x);z=d(work_available=True,previous=y);self.assertFalse(z['invoke_manager'])
if __name__=='__main__':unittest.main(verbosity=2)
