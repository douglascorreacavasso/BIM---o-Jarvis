import unittest,tempfile
from pathlib import Path
from proactivity_sidecar import should_run
class SidecarTest(unittest.TestCase):
    def test_stop_stale_completed(self):
        with tempfile.TemporaryDirectory() as p:
            stage=Path(p)
            s={'enabled':True,'updated':1000,'state':'running'}
            self.assertTrue(should_run(stage,s,1000))
            self.assertFalse(should_run(stage,s,1096))
            s['enabled']=False;self.assertFalse(should_run(stage,s,1000));s['enabled']=True
            s['state']='completed';s['duplicate_images']={'phase':'completed'};self.assertFalse(should_run(stage,s,1000))
            s['state']='running';(stage/'proactivity-stop.flag').write_text('stop');self.assertFalse(should_run(stage,s,1000))
if __name__=='__main__':unittest.main()
