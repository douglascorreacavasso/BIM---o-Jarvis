import json,tempfile,time,unittest
from pathlib import Path
from duplicate_proactivity import diagnose,projection,SCHEMA
class Test(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.r=Path(self.t.name);self.now=1000
        self.s={'schema':'bim-motriz-supervisor/1','updated':1000,'resources':{'cpu_pct':10,'ram_gib':8,'e_free_gib':80}}
    def tearDown(self):self.t.cleanup()
    def call(self):return diagnose(self.r,self.r/'old',self.s,now=self.now)
    def test_classification(self):
        for n in ('Fotos pessoais','BAGUNCA','NERAEL','Robos'):(self.r/n).mkdir()
        (self.r/'Fotos pessoais'/'private.jpg').write_bytes(b'opaque')
        result=self.call();self.assertEqual(result['candidates'],['Fotos pessoais']);self.assertEqual(result['hashes'],0);self.assertEqual(result['files_opened'],0);self.assertFalse(result['recursive']);self.assertEqual(result['old_source_exists'],False)
        self.assertIn('BAGUNCA',result['mixed_holds'])
        self.assertNotIn('NERAEL',json.dumps(result))
    def test_guard(self):
        self.s['resources']['cpu_pct']=60;result=self.call();self.assertEqual(result['phase'],'waiting_resources');self.assertEqual(result['directories'],[])
    def test_stale(self):
        self.s['updated']=900;self.assertEqual(self.call()['phase'],'waiting_resources')
    def test_projection_no_green(self):
        r=self.call();self.assertEqual(projection(r,1000)[0],'waiting_validation')
        r['phase']='completed';self.assertIsNone(projection(r,1000))
    def test_projection_stale(self):self.assertIsNone(projection(self.call(),3000))
    def test_projection_tampered(self):
        r=self.call();r['removed']=1;self.assertIsNone(projection(r,1000))
    def test_discover_no_content(self):
        from duplicate_proactivity import discover
        mixed=self.r/'Mix';mixed.mkdir(); (mixed/'Fotos').mkdir();(mixed/'Fotos'/'x.jpg').write_bytes(b'opaque');(mixed/'NERAEL').mkdir();(mixed/'NERAEL'/'z.jpg').write_bytes(b'opaque')
        result=discover(self.r,['Mix']); self.assertEqual(result['candidate_folders'][0]['image_count'],1); self.assertEqual(result['files_opened'],0); self.assertEqual(result['removed'],0); self.assertEqual(result['blocked'],1)
    def test_no_arbitrary_path(self):
        with self.assertRaises(ValueError):diagnose(self.r,self.r/'nested'/'old',self.s,now=self.now)
if __name__=='__main__':unittest.main()
