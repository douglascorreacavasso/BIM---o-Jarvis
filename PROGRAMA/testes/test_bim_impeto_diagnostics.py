import tempfile,json,time,unittest,os
from pathlib import Path
import sys
adapter=Path(__file__).resolve().parents[1]/'bat'
if adapter.is_dir():sys.path.insert(0,str(adapter))
from bim_impeto_diagnostics import *
PEER=Path(os.environ.get("D29_PEER","."))
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name); self.source=self.root/"stage";self.source.mkdir()
        self.work=self.root/"work";self.work.mkdir()
        t=time.time()
        self.m={"schema":SCHEMAS["M"],"updated":t,"source_updated":t,"supervisor_pid":120,
        "state":"waiting_contract","check_id":"a"*64,"native_actions":0,"verified_contracts":0,
        "dispatch_authorized":False,"publication_authorized":False,"indexed_candidates":3,
        "shape_compatible":0,"pending_review":6,"audited_pending":0,"campaign_remaining":0}
        self.d={"schema":SCHEMAS["D"],"updated":t,"source_updated":t,"supervisor_pid":120,
        "phase":"waiting_validation","nonce":"b"*32,"source_changes":0,"files_opened":0,"removed":0,
        "hashes":0,"recursive":False,"mode":"metadata_only_diagnosis","requires_review":True,
        "guard_passed":True,"detail":"Private path should not leak","candidates":["secret"]}
        for job,obj in [("M",self.m),("D",self.d)]:atomic(self.source/NAMES[job],obj)
        self.status={"schema":"bim-motriz-supervisor/1","updated":t,"pid":120,"enabled":True,"resources":{"cpu_pct":3,"ram_gib":8,"e_free_gib":40}}
        atomic(self.source/"status.json",self.status)
    def tearDown(self):self.tmp.cleanup()
    def test_projection_no_private(self):
        d=read_projection(self.source,"D");self.assertNotIn("detail",d);self.assertNotIn("candidates",d)
    def test_no_permission(self):
        out=run_mission(self.source,"M",self.work,PEER)
        self.assertEqual(out["state"],"waiting_authorization");self.assertEqual(list(self.work.iterdir()),[])
    def test_stale(self):
        with self.assertRaises(ValueError):read_projection(self.source,"M",now=time.time()+TTL+1)
    def test_wrong_path(self):
        with self.assertRaises(PermissionError):read_projection(self.source,"../outside")
    def test_d_modified(self):
        self.d["removed"]=1;atomic(self.source/NAMES["D"],self.d)
        with self.assertRaises(PermissionError):read_projection(self.source,"D")
    def test_guard(self):
        self.status["resources"]["cpu_pct"]=90;atomic(self.source/"status.json",self.status)
        out=run_mission(self.source,"M",self.work,PEER,authorization_ref="fixture-grant",approved=True)
        self.assertEqual(out["state"],"waiting_resources_or_source");self.assertEqual(list(self.work.iterdir()),[])
    @unittest.skipUnless(os.name=="nt" and "D29_PEER" in os.environ,"Native Windows peers explicitly provisioned")
    def test_triangle(self):
        for job in ("M","D"):
            with self.subTest(job=job):
                out=run_mission(self.source,job,self.work,PEER,authorization_ref="fixture-grant-"+job,approved=True)
                self.assertEqual(out["state"],"metadata_verified");self.assertFalse(out["objective_complete"])
                self.assertEqual(out["translations"],1);self.assertEqual(out["native_receipts"],1)
                repeat=run_mission(self.source,job,self.work,PEER,authorization_ref="fixture-grant-"+job,approved=True)
                self.assertTrue(repeat["deduplicated"])
                with self.assertRaises(PermissionError):run_mission(self.source,job,self.work,PEER,authorization_ref="other",approved=True)
if __name__=="__main__":unittest.main()
