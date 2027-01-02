import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import bim_fixture_qa_intent as Q
class Test(unittest.TestCase):
 def setUp(self):
  self.v={"state":"native_review_receipt_verified","receiptVerified":True,"reviewOnly":True,"executionConfirmed":False,"objectiveComplete":False,"productionPromotion":False,"criteriaAccepted":0,"dispatches":0,"projectId":"local-"+"a"*64,"requestId":"synthetic-request","receiptId":"source-patch-"+"b"*64,"baseDigest":"c"*64,"scopeDigest":"d"*64}
 def test_two_compiled_providers(self):
  for key in Q.PROVIDERS:
   r=Q.intent(self.v,key);self.assertEqual(r["sourceDigest"],Q.PROVIDERS[key][1]);self.assertFalse(r["executionConfirmed"]);self.assertFalse(r["production"]);self.assertNotIn("grant",r)
 def test_unverified_and_production_flags_refused(self):
  for changes in ({"state":"native_review_reconciliation_pending"},{"receiptVerified":False},{"objectiveComplete":True},{"criteriaAccepted":1},{"dispatches":1},{"scopeDigest":"bad"},{"reviewOnly":False}):
   with self.assertRaises(ValueError):Q.intent({**self.v,**changes},next(iter(Q.PROVIDERS)))
  with self.assertRaises(ValueError):Q.intent(self.v,"shell")
if __name__=="__main__":unittest.main(verbosity=2)
