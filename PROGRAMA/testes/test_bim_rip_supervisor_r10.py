import copy,json,tempfile,time,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"motor"))
import bim_rip_supervisor_r10 as m

def fixture():
    rows={}
    for name in m.OBJECTIVES:
        rows[name]={"projectId":"synthetic-"+name,"revision":1,"authority":"none_currently_verified",
                    "globalComplete":False,"state":"blocked_native_authority","busy":False}
    rows["MegaVisi"].update(state="security_hold",legacyApproval=False)
    rows["RoboDK"]["state"]="awaiting_specific_goal"
    o=rows["OctoPrint"];o.update(state="draft_objective_review",revision=None,studyId="synthetic-study",studySha=m.digest("fixture study"))
    scope={"projectId":o["projectId"],"studyId":o["studyId"],"studySha":o["studySha"],"nativeRevision":None,"capability":m.CAPABILITY}
    proof={"terminalSha":m.digest("fake terminal"),"jobSha":m.digest("fixture job"),"confirmed":12,"total":12,"thermalTargetsZero":True,"installedHashes":[m.digest("fixture installed")]}
    basis={"schema":"rip.external-evidence-reconciliation/10","scope":scope,"scopeDigest":m.digest(scope),"proof":proof,
          "result":"capability_observed_verified","objectiveComplete":False,"executionConfirmed":False,"productionDispatches":0,"authorityCreated":False}
    o["externalEvidence"]={**basis,"reconciliationId":m.digest([scope,proof]),"resultSha":m.digest(basis)}
    return {"schema":"rip.native-supervision-observation/10","verifiedNativeObservation":True,"objectives":rows,"sourceChanges":0,"dispatches":0,"authorityCreated":False,"globalComplete":False}

class R10(unittest.TestCase):
    def test_shared_wire_vector(self):
        x=fixture();v=json.loads((Path(__file__).parent/'fixtures'/'r10-external-receipt-synthetic.json').read_text(encoding='utf8'))
        self.assertEqual(v,x['objectives']['OctoPrint']['externalEvidence'])
        self.assertEqual(m.verified_external(v,x['objectives']['OctoPrint'])['commands'],12)
    def test_partial_evidence_not_global_completion(self):
        p=m.plan(fixture())
        self.assertEqual(p["objectives"]["OctoPrint"]["verifiedCapability"]["commands"],12)
        self.assertFalse(p["globalComplete"])
        self.assertEqual(p["productionDispatches"],0)
        self.assertEqual(p["objectives"]["MegaVisi"]["state"],"security_hold")
    def test_change_replan_no_dispatch(self):
        x=fixture();p=m.plan(x);q=m.plan(x,p)
        self.assertFalse(q["objectives"]["PLAYER"]["newEvidence"])
        x["objectives"]["PLAYER"]["revision"]+=1
        self.assertTrue(m.plan(x,q)["objectives"]["PLAYER"]["newEvidence"])
        x["objectives"]["PLAYER"]["busy"]=True
        self.assertEqual(m.plan(x,q)["objectives"]["PLAYER"]["state"],"reconcile_only")
    def test_scope_and_evidence_negative(self):
        for field,value in [("globalComplete",True),("sourceChanges",1),("dispatches",1),("authorityCreated",True)]:
            x=fixture();x[field]=value
            with self.assertRaises(ValueError):m.plan(x)
        x=fixture();x["objectives"]["OctoPrint"]["revision"]=2
        with self.assertRaises(ValueError):m.plan(x)
        x=fixture();x["objectives"]["OctoPrint"]["externalEvidence"]["proof"]["thermalTargetsZero"]=False
        with self.assertRaises(ValueError):m.plan(x)
        x=fixture();x["objectives"]["MegaVisi"]["legacyApproval"]=True
        with self.assertRaises(ValueError):m.plan(x)
    def test_native_tick_chain_and_concurrent_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Path(tmp).resolve();status={"schema":"bim-motriz-supervisor/1","enabled":True,"updated":1000,"resources":{"cpu_pct":10,"ram_gib":16,"e_free_gib":100}}
            calls=[]
            def observer():calls.append(1);return fixture()
            a=m.tick(stage=s,status=status,observer=observer,now=lambda:1000)
            b=m.tick(stage=s,status=status,observer=observer,now=lambda:1000)
            self.assertEqual(b["seq"],2);self.assertEqual(b["previousCheckpointSha"],m.digest(a))
            self.assertEqual(len(calls),2);self.assertEqual(b["productionDispatches"],0)
            self.assertEqual(list((s/"journal").glob("*.json")).__len__(),2)
            (s/"r10.lock").write_text("other worker")
            with self.assertRaises(FileExistsError):m.tick(stage=s,status=status,observer=observer,now=lambda:1000)
            (s/"r10.lock").unlink();(s/"journal"/"000001.json").write_text("{}")
            with self.assertRaises(ValueError):m.tick(stage=s,status=status,observer=observer,now=lambda:1000)
            self.assertEqual(len(calls),2)
    def test_resource_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Path(tmp).resolve();status={"schema":"bim-motriz-supervisor/1","enabled":True,"updated":1000,"resources":{"cpu_pct":80,"ram_gib":16,"e_free_gib":100}}
            with self.assertRaises(ValueError):m.tick(stage=s,status=status,observer=fixture,now=lambda:1000)
            self.assertEqual(list(s.iterdir()),[])
if __name__=="__main__":unittest.main()
