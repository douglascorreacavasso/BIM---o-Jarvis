"""Optional exact-source integration QA; no clones, hardware or production input.
Run with D28_PINNED_ROOT pointing to individual reviewed blobs from exact heads.
"""
import copy, hashlib, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/"motor"))
from bim_rip_triad_r12 import review, expected_record, review_contract, select_review, reconcile_review, ARTIFACT, digest
from test_bim_rip_supervisor_r10 import fixture
from test_bim_rip_triad_r12 import staged_grant
from bim_rip_recovery_r11 import run_tick
PINNED=os.environ.get("D28_PINNED_ROOT")
if not PINNED:
    raise unittest.SkipTest("Optional D28 exact-source fixture not provided")
P=Path(PINNED).absolute()
PEERS={"-MPETO":"impeto","EXEGESE":"exegese","EXECUTOR-UNIVERSAL":"executor_universal"}
# Published D28 PR2 exact source blobs used by this integration, pinned independently
# of local files, no runtime peer may be replaced by an unverified alternate.
PIN_FILES={
    "-MPETO":{"programa/impeto/core.py":"9521d024a4a30a14cfde62a2d87329cd1243a19e",
              "programa/impeto/discovery.py":"41338b53f5c6b47e5249128050c4e3166ee015a3"},
    "EXEGESE":{"programa/exegese/core.py":"39c5de49d9da92a96405f710e03cf3ae00f1ec1a"},
    "EXECUTOR-UNIVERSAL":{"programa/executor_universal/core.py":"f991a12634bee71e67043f6e91b8984b9655d6b9",
                          "programa/executor_universal/text_metrics.py":"88b5ecbde49d3bd44d3e0351e85b1465e1b35db2",
                          "programa/executor_universal/static_grants.py":"94134c4175b17d8c639bd272f96b9991787074e7"}
}
SHARED={"__init__.py":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
        "protocolo.py":"e5283ad212f90ad0f1298e85355999b9a272b2a8",
        "proof.py":"e8c94a4227bdf40d48596466a057f4595d2ac365",
        "goal_logic.py":"11154ac9215654654c5f0e110f3ffc742a1c8023"}
SCHEMAS={"mission.schema.json":"4b1c260e0a66537cf9189d0f62b63840ffc563e3",
         "command.schema.json":"b6278422cfc5a412b4c66f58ddce0476d5878c97",
         "result.schema.json":"e205dcef6096ac68bad815027200f92a92fdc589",
         "wire.schema.json":"03a504e6c04bc17aacfe5ac1dbe52b3e74e86f8f",
         "MANIFEST-D28.json":"250079cd5e3f51ef73f033a193e3a91b10afcce1"}
def blob(raw):return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def verify_pins():
    for repo,mod in PEERS.items():
        root=P/repo
        files={**PIN_FILES[repo], **{f"programa/{mod}/{p}":s for p,s in SHARED.items()},
               **{f"contratos/{p}":s for p,s in SCHEMAS.items()},
               "VERSION":"c50b76684fbf8ed9f9f7eefb483eca8493646721"}
        for rel,expected in files.items():
            path=root/rel
            if path.resolve()!=path or blob(path.read_bytes())!=expected:
                raise ValueError("Unpinned D28 fixture: "+repo+"/"+rel)
        manifest=json.loads((root/"contratos/MANIFEST-D28.json").read_text())
        for kind,sha in manifest["sha256"].items():
            if hashlib.sha256((root/"contratos"/kind).read_bytes()).hexdigest()!=sha:
                raise ValueError("D28 manifest drift")
        for kind,rel in (("shared_proof_sha256", "proof.py"),("shared_goal_logic_sha256","goal_logic.py")):
            if hashlib.sha256((root/"programa"/mod/rel).read_bytes()).hexdigest()!=manifest[kind]:
                raise ValueError("D28 shared source drift")
verify_pins()  # before importing any exact-source fixture peer
for repo,module in PEERS.items():
    sys.path.insert(0,str(P/repo/"programa"))
from impeto.core import Impeto, plan, command_matches, verified
from exegese.core import Interpreter
from executor_universal.core import Executor
from impeto.protocolo import validate
from impeto.proof import verified_observation


class RealPeers(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="r12-d28-synthetic-");self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.source=self.root/"fixture";self.source.mkdir()
        self.payload=b'{"artifact":"synthetic only"}\n'
        (self.source/ARTIFACT).write_bytes(self.payload)
        self.obs=fixture()
        self.grant=staged_grant(self.obs,expected_sha=hashlib.sha256(self.payload).hexdigest())
        self.c=review_contract(self.obs,"PLAYER",self.grant,now=120,verify_grant=lambda x:x==self.grant)
        self.m=self.c["mission"]
        self.i=Impeto(self.root/"impeto.sqlite")
        self.x=Interpreter(self.root/"exegese.sqlite")
        self.e=Executor(self.root/"executor.sqlite", self.source, self.m, strict_static=True)
        self.addCleanup(self.i.close);self.addCleanup(self.x.close);self.addCleanup(self.e.close)
    def trusted(self,m,proof):
        if m != self.m:return False
        task=plan(m)[0]
        return command_matches(m,task,proof["command"]) and verified(proof["command"],proof["receipt"],proof["evidence"],task)
    def run_once(self):
        return self.i.run(self.m,self.x.translate,self.e.execute,lookup=self.e.lookup)
    def reconcile(self,p,**kw):
        args={"now":120,"verify_grant":lambda x:x==self.grant,"verify_native":self.trusted,**kw}
        return reconcile_review(self.obs,"PLAYER",self.grant,self.c,p,**args)
    def test_actual_d28_mission_and_no_replay(self):
        validate("mission",self.m);r=self.run_once();self.assertEqual(r["status"],"completed")
        proof=self.i.content_evidence(self.m,"task-001")
        self.assertTrue(verified_observation(proof["command"],proof["receipt"],proof["evidence"]))
        out=self.reconcile(proof);self.assertEqual(out["state"],"staged_evidence_verified")
        self.assertFalse(out["objectiveComplete"])
        count=self.e.db.execute("SELECT count(*) FROM receipts").fetchone()[0]
        self.assertEqual(count,1);self.assertEqual(self.run_once(),r)
        self.assertEqual(self.e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],count)
        self.assertEqual((self.source/ARTIFACT).read_bytes(),self.payload)
    def test_proactive_next_review_after_verified_receipt(self):
        self.run_once()
        proof=self.i.content_evidence(self.m,"task-001")
        another=staged_grant(self.obs,"ROBOFICINA")
        next_contract=select_review(self.obs,{"PLAYER":self.grant,"ROBOFICINA":another},
                                    now=120, verify_grant=lambda g:g in (self.grant,another),
                                    lookup_prior=lambda c:proof if c["contractSha"]==self.c["contractSha"] else None,
                                    verify_native=self.trusted)
        self.assertEqual(next_contract["binding"]["projectId"],self.obs["objectives"]["ROBOFICINA"]["projectId"])
        self.assertEqual(self.e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],1)
    def test_actual_d28_changed_file_does_not_pass(self):
        (self.source/ARTIFACT).write_bytes(b"changed fixture")
        self.assertEqual(self.run_once()["status"],"closed_incomplete")
        with self.assertRaises(PermissionError):self.i.content_evidence(self.m,"task-001")
    def test_tampered_and_stale_receipts_hold(self):
        self.run_once();proof=self.i.content_evidence(self.m,"task-001")
        for scope in ("command","receipt","evidence"):
            with self.subTest(scope=scope):
                bad=copy.deepcopy(proof)
                if scope=="command":bad[scope]["effect_class"]="external_effect"
                elif scope=="receipt":bad[scope]["status"]="uncertain"
                else:bad[scope]["sha256"]="0"*64
                self.assertEqual(self.reconcile(bad)["state"],"hold_no_replay")
        self.assertEqual(self.reconcile(proof,verify_native=lambda *_:False)["state"],"hold_no_replay")
        self.obs["objectives"]["PLAYER"]["revision"]+=1
        self.assertEqual(self.reconcile(proof)["state"],"hold_no_replay")
    def test_d28_declines_other_file_and_effect(self):
        self.run_once();c=self.i.content_evidence(self.m,"task-001")["command"]
        for mutate in (lambda x:x["inputs"].update(path="private.txt"),
                       lambda x:x.update(effect_class="sandbox_write")):
            a=copy.deepcopy(c);mutate(a)
            with self.assertRaises(PermissionError):self.e.execute(a)
    def test_peer_manifest_and_blobs(self):
        # Ensure all used package files/contract blobs are exact.
        for repo,mod in PEERS.items():
            for path,expected in {**PIN_FILES[repo],**{f"programa/{mod}/{p}":s for p,s in SHARED.items()},
                                  **{f"contratos/{p}":s for p,s in SCHEMAS.items()}}.items():
                with self.subTest(repo=repo,path=path):
                    self.assertEqual(blob((P/repo/path).read_bytes()),expected)

class RealRIP(unittest.TestCase):
    def test_real_r10_adoption_then_bim_projection(self):
        # Actual R10 JS service writes only in a synthetic temporary profile.
        o=fixture();target=o["objectives"]["OctoPrint"];e=target["externalEvidence"]
        expected_key, expected=expected_record(e,target)
        module=P/"RIP-STUDIO-Planejamento-da-arquitetura-unificada/src/integracoes/external-capability-r10.cjs"
        self.assertEqual(blob(module.read_bytes()),"ee0536468d81e1474080bd1397f837a8521ec6fb")
        js="""const fs=require('node:fs');const path=require('node:path');
const [module,profile]=process.argv.slice(1);const R=require(module), receipt=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{let confirmation=0;const svc=R.createCapabilityService({profile,observer:()=>receipt});
const initial=svc.preview(receipt.scope.projectId);
const adopted=await svc.adopt({projectId:receipt.scope.projectId,previewId:initial.previewId},async()=>{confirmation++;return true});
const repeated=await svc.adopt({projectId:receipt.scope.projectId,previewId:initial.previewId},async()=>{confirmation++;return true});
const ledger=JSON.parse(fs.readFileSync(path.join(profile,'external-capabilities-rip-v1.json'),'utf8'));
console.log(JSON.stringify({initial,adopted,repeated,confirmation,records:ledger.records}));})().catch(e=>{console.error(e);process.exit(1)});
"""
        with tempfile.TemporaryDirectory(prefix="r12-rip-synthetic-") as profile:
            raw=subprocess.run(["node","-e",js,str(module),profile],input=json.dumps(e),text=True,capture_output=True,check=True,timeout=15)
        native=json.loads(raw.stdout)
        self.assertFalse(native["initial"]["capabilityComplete"]);self.assertTrue(native["adopted"]["capabilityComplete"])
        self.assertEqual(native["repeated"]["state"],"same_receipt_no_replay");self.assertEqual(native["confirmation"],1)
        self.assertEqual(native["records"],{expected_key:expected})
        target.pop("externalEvidence")
        with tempfile.TemporaryDirectory(prefix="r11-r12-synthetic-") as parent:
            stage=Path(parent).resolve()/"r11-ledger-qa";stage.mkdir()
            original=run_tick(stage,lambda:o,100)
            self.assertEqual(original["objectives"]["OctoPrint"]["state"],"draft_objective_review")
            old=(stage/"checkpoint.json").read_bytes()
            one=review(o,read_external=lambda _:e,read_registered=lambda k,_:native["records"].get(k))
            self.assertEqual((stage/"checkpoint.json").read_bytes(),old)
            self.assertEqual(one["objectives"]["OctoPrint"]["nativeState"],"draft_objective_review")
            self.assertEqual(one["objectives"]["OctoPrint"]["state"],"capability_adopted_verified")
        self.assertEqual(one["objectives"]["OctoPrint"]["capabilityReview"],"registered_capability_verified_no_replay")
        two=review(o,read_external=lambda _:e,read_registered=lambda k,_:native["records"].get(k),prior=one)
        self.assertEqual(two["lesson"]["event"],"same_receipt_no_replay")
        self.assertFalse(two["globalComplete"])

if __name__=="__main__":unittest.main(verbosity=2)
