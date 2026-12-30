import unittest,tempfile,time
from pathlib import Path
from triangle_cycle import decision_key,grant_ok,allowed
class TriangleCycleTest(unittest.TestCase):
    def test_missing_grant(self):
        self.assertFalse(grant_ok({},Path('.')))
    def test_dedup(self):
        d={'phase':'waiting_validation','metadata_discovery':{'candidate_folders':[{'path':'candidate','image_count':10}],'total_directories_seen':1}}
        first=decision_key('D',d);d['metadata_discovery']['total_directories_seen']=2;self.assertEqual(first,decision_key('D',d));d['metadata_discovery']['candidate_folders'][0]['image_count']=11;self.assertNotEqual(first,decision_key('D',d))
    def test_revoke(self):
        with tempfile.TemporaryDirectory() as p:
            s={'enabled':True,'updated':time.time(),'resources':{'cpu_pct':1,'ram_gib':8,'e_free_gib':80}};p=Path(p)
            self.assertTrue(allowed(p,s));(p/'proactivity-stop.flag').write_text('stop');self.assertFalse(allowed(p,s))
if __name__=='__main__':unittest.main()
