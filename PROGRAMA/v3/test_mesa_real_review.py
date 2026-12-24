import unittest,json,copy
from runtime import canonical,Refused
from mesa_real_review import summarize
def fixture():
 r={"accepted":0,"total":2,"acceptance":0.0,"abstention":1.0,"mae_norm":None,"coverage":None,"within_tolerance":None}
 buckets={str(i):{a:dict(r) for a in "ABC"} for i in range(16)}
 d={"schema":"mrcf.synthetic.cloud-r4b/v1","case_counts":{"dev":32,"holdout":32},"pair_counts":{"new_this_run":32,"reused_at_start":0},"old_reexecution_count":0,"gate":{"checks":{str(i):i<7 for i in range(11)},"passed":False,"stable_same_subset_mae_gain":None},"development":copy.deepcopy(buckets),"holdout":copy.deepcopy(buckets)}
 t={"new_cases":64,"readback_cases":64,"checkpoint_pairs":32,"applied":{"added":64},"dedupe":{"added":0,"duplicates":64},"rollback":{"restored":True}}
 return d,t
def run(d,t):return summarize(canonical(d).encode(),canonical(t).encode())
class ReviewTest(unittest.TestCase):
 def test_valid(self):
  d,t=fixture();f=run(d,t);self.assertEqual(f["gate_passed_count"],7);self.assertEqual(f["total"],64);self.assertEqual(f["folds"]["holdout"]["C"],[0,32])
 def test_contradictions(self):
  for mutate in (lambda d,t:d["gate"].update(passed=True),lambda d,t:d["holdout"]["0"]["C"].update(mae_norm=0.0),lambda d,t:d["pair_counts"].update(new_this_run=33),lambda d,t:t["dedupe"].update(added=1),lambda d,t:d["case_counts"].update(dev=True),lambda d,t:d["holdout"]["0"]["C"].update(acceptance=.5)):
   d,t=fixture();mutate(d,t)
   with self.assertRaises(Refused):run(d,t)
if __name__=="__main__":unittest.main()
