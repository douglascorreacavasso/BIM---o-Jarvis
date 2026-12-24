import unittest,copy
from runtime import canonical,Refused
from mesa_queue_review import review,REGIMES
from manager_hub import verified_result
from mesa_queue_study import item
def fixture():
 def arm(a):return {"accepted":a,"n":10,"acceptance":a/10,"abstention":1-a/10,"coverage":.5 if a else None,"mae_norm":.8 if a else None,"radius_norm":1.0 if a else None,"useful":.2 if a else 0}
 groups={r:{"A":arm(10),"B":arm(10),"C":arm(0),"common_AC":0,"common_A_mae":None,"common_C_mae":None,"gain":None} for r in REGIMES}
 for r in ("null","surprise"):groups[r].update({"C":arm(10),"common_AC":10,"common_A_mae":1.0,"common_C_mae":.8,"gain":.2})
 return {"schema":"mrcf-r5-synthetic/1","gate":{"checks":{str(i):True for i in range(12)},"passed":True},"counts":{"calibration":16,"holdout":100,"train":8},"holdout":groups,"checkpoints":{"fresh":10,"reused":0},"no_prior_reexecution":True,"runtime_llm_calls":0}
def raw(d):return canonical(d).encode()
class QueueReviewTests(unittest.TestCase):
 def test_positive(self):
  b=raw(fixture());r=review(b);self.assertTrue(r["verification_passed"]);self.assertEqual(len(r["trace"]),7);self.assertFalse(r["promoted"]);self.assertFalse(r["external_actions"])
  e=item("fixture-positive","fixture-project",b,{"valid":True},50,"Synthetic")["event"];self.assertTrue(verified_result(e,b)["mesa_review"]["verification_passed"])
 def test_negative(self):
  for edit in (lambda d:d["gate"].update(passed=False),lambda d:d["holdout"]["null"]["C"].update(accepted=11),lambda d:d["holdout"]["missing"]["C"].update(mae_norm=0),lambda d:d["holdout"]["null"].update(gain=.3),lambda d:d["counts"].update(holdout=99),lambda d:d.update(no_prior_reexecution=False),lambda d:d["holdout"]["surprise"]["C"].update(coverage=.63)):
   d=fixture();edit(d);b=raw(d);r=review(b);self.assertFalse(r["verification_passed"]);self.assertFalse(r["promoted"]);self.assertEqual(r["trace"],[])
   e=item("fixture-negative","fixture-project",b,{"valid":False},50,"Synthetic contradiction")["event"];self.assertFalse(verified_result(e,b)["verification_passed"])
if __name__=="__main__":unittest.main()
