import unittest,time,tempfile
from pathlib import Path
from megavisi_task import approved_request,phase2_allowed,resource_ok,projection,SCHEMA,JOB,inventory
class VTest(unittest.TestCase):
    def test_order(self):
        q=approved_request();self.assertEqual(q['stage'],1);self.assertFalse(q['phase2']['dispatch']);self.assertFalse(phase2_allowed({'report':True}));self.assertTrue(q['safety']['no_delete'])
    def test_guard(self):
        s={'schema':'bim-motriz-supervisor/1','enabled':True,'updated':1000,'resources':{'cpu_pct':15,'ram_gib':8,'e_free_gib':50}}
        self.assertTrue(resource_ok(s,1000));s['resources']['cpu_pct']=55;self.assertFalse(resource_ok(s,1000));self.assertFalse(resource_ok(s,1100))
    def test_metadata_no_content(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'program.exe').write_bytes(b'not read');self.assertEqual(inventory(p),[{'path':'program.exe','size':8}])
    def test_no_green(self):
        r={'schema':SCHEMA,'id':JOB,'supervisor_pid':1,'updated':1000,'objective_complete':False,'stage_complete':False,'source_changes':0,'phase':'waiting_rip_capability','detail':'gate'}
        self.assertEqual(projection(r,{'pid':1},1000)[0],'waiting_rip_capability')
        r['objective_complete']=True;self.assertIsNone(projection(r,{'pid':1},1000))
if __name__=='__main__':unittest.main()

