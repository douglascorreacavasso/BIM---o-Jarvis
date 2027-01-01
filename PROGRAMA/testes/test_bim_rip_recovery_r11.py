import copy,json,tempfile,unittest,sys,subprocess,os,time
from pathlib import Path
BASE=Path(__file__).resolve().parent
MOTOR=BASE.parent/"motor"
sys.path.insert(0,str(MOTOR))
from bim_rip_recovery_r11 import *
REC=json.loads((BASE/"fixtures"/"r10-external-receipt-synthetic.json").read_text(encoding="utf8"))
CHILD_ENV={**os.environ,"PYTHONPATH":str(MOTOR)}
def fixture():
    states={"PLAYER":"blocked_native_authority","ROBOFICINA":"blocked_native_authority","MegaVisi":"security_hold","OctoPrint":"draft_objective_review","RoboDK":"awaiting_specific_goal"}
    jobs={n:{"projectId":"synthetic-"+n,"revision":None if n in ("OctoPrint","RoboDK") else 1,"authority":"none_currently_verified","globalComplete":False,"state":v} for n,v in states.items()}
    jobs["MegaVisi"]["legacyApproval"]=False
    jobs["OctoPrint"].update(studyId=REC["scope"]["studyId"],studySha=REC["scope"]["studySha"],externalEvidence=copy.deepcopy(REC))
    return {"schema":"rip.native-supervision-observation/10","verifiedNativeObservation":True,"sourceChanges":0,"dispatches":0,"authorityCreated":False,"globalComplete":False,"objectives":jobs}
class QA(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.stage=Path(self.tmp.name).resolve()/"r11-ledger-test";self.stage.mkdir();self.obs=fixture();self.calls=0
    def tearDown(self):self.tmp.cleanup()
    def observer(self):self.calls+=1;return copy.deepcopy(self.obs)
    def tick(self,t,**kw):return run_tick(self.stage,self.observer,t,**kw)
    def test_01_all_five(self):
        x=self.tick(100);self.assertEqual(set(x["objectives"]),set(NAMES));self.assertEqual(x["productionDispatches"],0)
    def test_02_no_early_repoll(self):
        x=self.tick(100);self.assertEqual(self.tick(159),x);self.assertEqual(self.calls,1)
    def test_03_backoff(self):
        x=self.tick(100);y=self.tick(160);self.assertEqual(y["objectives"]["PLAYER"]["attempt"],2);self.assertEqual(y["nextDue"],280)
    def test_04_revision_resets(self):
        self.tick(100);self.obs["objectives"]["PLAYER"]["revision"]=2;x=self.tick(160);self.assertEqual(x["objectives"]["PLAYER"]["attempt"],1);self.assertTrue(x["objectives"]["PLAYER"]["changed"])
    def test_05_replay_free(self):
        self.tick(100);x=self.tick(160);self.assertEqual(x["objectives"]["OctoPrint"]["receiptAction"],"same_receipt_no_replay")
    def test_06_reject_mutation(self):
        self.obs["objectives"]["OctoPrint"]["externalEvidence"]["proof"]["total"]=99;x=self.tick(100);k=x["objectives"]["OctoPrint"];self.assertNotIn("verifiedCapability",k);self.assertEqual(k["receiptAction"],"evidence_missing_or_rejected_no_replay")
    def test_07_receipt_disappears(self):
        self.tick(100);self.obs["objectives"]["OctoPrint"].pop("externalEvidence");x=self.tick(160);self.assertNotIn("verifiedCapability",x["objectives"]["OctoPrint"])
    def test_08_reappears(self):
        self.obs["objectives"]["OctoPrint"].pop("externalEvidence");self.tick(100);self.obs=fixture();x=self.tick(160);self.assertEqual(x["objectives"]["OctoPrint"]["receiptAction"],"observed_new_partial")
    def test_09_scope_mismatch(self):
        self.obs["objectives"]["OctoPrint"]["studyId"]="unrelated";self.assertNotIn("verifiedCapability",self.tick(100)["objectives"]["OctoPrint"])
    def test_10_hold_preserved(self):
        x=self.tick(100);self.assertEqual(x["objectives"]["MegaVisi"]["state"],"security_hold")
    def test_11_no_robodk_invention(self):
        x=self.tick(100);self.assertEqual(x["objectives"]["RoboDK"]["state"],"awaiting_specific_goal");self.assertFalse(x["globalComplete"])
    def test_12_busy_no_replay(self):
        self.obs["objectives"]["PLAYER"]["busy"]=True;x=self.tick(100);self.assertEqual(x["objectives"]["PLAYER"]["state"],"reconcile_only");self.assertEqual(x["nextDue"],115)
    def test_13_timeout_backoff_recover(self):
        def lost():raise TimeoutError()
        x=run_tick(self.stage,lost,100);self.assertEqual(x["nextDue"],115);x=run_tick(self.stage,lost,115);self.assertEqual(x["nextDue"],145);x=self.tick(145);self.assertEqual(x["observerFailures"],0)
    def test_14_failure_stales_proof(self):
        self.tick(100)
        def lost():raise TimeoutError()
        x=run_tick(self.stage,lost,160);self.assertFalse(x["objectives"]["OctoPrint"]["evidenceFresh"])
    def test_15_pause(self):
        self.assertEqual(self.tick(100,enabled=False)["decision"],"paused_no_action");self.assertEqual(self.calls,0)
    def test_16_resource_guard(self):
        self.assertEqual(self.tick(100,resources_ok=False)["decision"],"paused_no_action")
    def test_17_stop_flag(self):
        (self.stage/"stop.flag").touch();self.assertEqual(self.tick(100)["decision"],"paused_no_action");self.assertEqual(self.calls,0)
    def test_18_crash_recovery(self):
        self.tick(100)
        with self.assertRaises(RuntimeError):self.tick(160,crash=True)
        self.assertEqual(read(self.stage/"checkpoint.json")["seq"],1);x=self.tick(161);self.assertEqual(x["seq"],2);self.assertEqual(self.calls,2)
    def test_19_tamper_refused(self):
        self.tick(100);p=self.stage/"journal"/"000001.json";x=read(p);x["productionDispatches"]=1;p.write_text(json.dumps(x));self.assertRaises(ValueError,self.tick,160)
    def test_20_checkpoint_divergence(self):
        self.tick(100);p=self.stage/"checkpoint.json";x=read(p);x["nextDue"]=9999;p.write_text(json.dumps(x));self.assertRaises(ValueError,self.tick,160)
    def test_21_clock_backwards(self):
        self.tick(100);self.assertRaises(ValueError,self.tick,99)
    def test_22_budget(self):
        clk=[100];x=bounded_loop(self.stage,self.observer,lambda:clk[0],lambda s:clk.__setitem__(0,clk[0]+s),max_ticks=4);self.assertEqual(x["seq"],4);self.assertEqual(self.calls,4)
    def test_23_pause_loop(self):
        x=bounded_loop(self.stage,self.observer,lambda:100,lambda s:None,enabled=lambda:False);self.assertEqual(x["decision"],"paused_no_action")
    def test_24_no_unsafe_scope(self):
        self.obs["authorityCreated"]=True;x=self.tick(100);self.assertEqual(x["decision"],"observer_retry_only");self.assertEqual(x["productionDispatches"],0)
    def test_25_broken_legacy_hold(self):
        self.obs["objectives"]["MegaVisi"]["legacyApproval"]=True;x=self.tick(100);self.assertEqual(x["decision"],"observer_retry_only")
    def test_26_backoff_bounded(self):
        def lost():raise TimeoutError()
        t=100
        for _ in range(12):x=run_tick(self.stage,lost,t);self.assertLessEqual(x["nextDue"]-t,900);t=x["nextDue"]
    def test_27_lock_contention(self):
        code='from pathlib import Path;import sys;from bim_rip_recovery_r11 import *;p=Path(sys.argv[1]);f=(p/"scheduler.lock").open("a+b");f.write(b"Q");f.flush();f.seek(0);'+('msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);' if os.name=="nt" else 'fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);')+'print("locked",flush=True);time.sleep(4)'
        p=subprocess.Popen([sys.executable,"-B","-c",code,str(self.stage)],cwd=BASE,env=CHILD_ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            self.assertEqual(p.stdout.readline().strip(),"locked")
            with self.assertRaises(OSError):self.tick(100)
        finally:p.terminate();p.communicate(timeout=5)
    def test_28_real_process_crash_durable(self):
        code='from pathlib import Path;import sys,os;from bim_rip_recovery_r11 import *;from test_bim_rip_recovery_r11 import fixture;\ntry:run_tick(Path(sys.argv[1]),fixture,100,crash=True)\nexcept RuntimeError:os._exit(73)'
        p=subprocess.run([sys.executable,"-B","-c",code,str(self.stage)],cwd=BASE,env=CHILD_ENV,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        self.assertEqual(p.returncode,73);x=self.tick(101);self.assertEqual(x["seq"],1);self.assertEqual(self.calls,0)
if __name__=="__main__":unittest.main()
