import unittest,tempfile
from pathlib import Path
from megavisi_replan import artifact_state,decision,source_provenance,sha,SOURCES
class ReplanTest(unittest.TestCase):
 def test_missing_distinct(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'MegaVisi.exe';self.assertEqual(artifact_state(p),'missing');p.write_text('fixture');self.assertEqual(artifact_state(p),'present_untrusted_no_execute')
 def test_provenance(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);expected={};remote=[]
   for n in SOURCES:
    (p/n).write_text('fixture');h=sha(p/n);expected[n]=h;remote.append({'name':n,'sha256':h,'exact_text':True})
   state=source_provenance(p,{'source_hashes':expected},remote);self.assertTrue(all(x['matches_reviewed_github'] for x in state))
   self.assertEqual(decision('missing',state,{'providers':[{'name':'Kaspersky'}]}),'review_kaspersky_report_read_only')
   self.assertEqual(decision('missing',state,{'logs':[{'matches':[{'id':1}]}]}),'review_matching_security_event')
   self.assertEqual(decision('present_untrusted_no_execute',state,{}),'review_artifact_metadata_no_execution')
   (p/SOURCES[0]).write_text('changed');self.assertEqual(decision('missing',source_provenance(p,{'source_hashes':expected},remote),{}),'review_source_provenance')
if __name__=='__main__':unittest.main()

