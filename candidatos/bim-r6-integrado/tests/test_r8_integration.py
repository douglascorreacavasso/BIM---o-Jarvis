"""Existing R4 manager, watcher and ActivitySource with synthetic evidence; no live process."""
import sys,os,time,tempfile,json,types,unittest
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(D/"ccs-chat-r4"),os.environ["BIM_R4_FIXTURE"],str(Path(__file__).parent)]
from test_r8_clean_plan import rec,ADM
from bim_project_manager import ProjectManager
from bim_ccs_chat_host import ActivitySource
from bim_rip_clean_plan import plan
import project_manager_watch as watcher
import bim_project_manager, bim_ccs_chat_host
JOB="megavisi-development"
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v),encoding="utf8")
class SourceContext:
    def __init__(self,*a,**kw):pass
    current=rec("not_attested")
    job={"id":JOB,"label":"MegaVisi","phase":"held"}
    def jobs(self):return [self.job]
    def match(self,raw):return self.job
    def admission(self,j):return ADM
    def native_clean_review(self,j):return self.current
    def independent_source_association(self,j):raise AssertionError("legacy observer must not be used")
    def independent_fixture_contract(self,j):raise AssertionError("legacy fixture must not be dispatched")
class M:
    calls=[]
    def __init__(self,*args):pass
    def decide(self,context):self.calls.append(context);return {"action":"wait_for_evidence"},None
class TestIntegration(unittest.TestCase):
    def test_actual_manager_route(self):
        with tempfile.TemporaryDirectory() as td:
            ctx=SourceContext();m=ProjectManager(ctx,M(),Path(td)/"history.json")
            r=m.turn("continue MegaVisi");self.assertEqual(r["clean_review"]["next_action"],"request_native_base_attestation");self.assertIn("HOLD",r["message"]);self.assertFalse((Path(td)/"project-manager-decisions.json").exists())
            ctx.current=rec("base_attested_review_only");r=m.turn("status MegaVisi");self.assertEqual(r["clean_review"]["next_action"],"prepare_native_objective");self.assertFalse(r["clean_review"]["objective_complete"])
            ctx.current=rec("clean_objective_prepared");r=m.turn("continue MegaVisi");self.assertEqual(r["clean_review"]["next_action"],"request_native_candidate_admission");self.assertNotIn("request_native_base_attestation",json.dumps(r));self.assertTrue(r["clean_review"]["facts"]["legacy_hold"])
    def test_actual_watcher_with_changed_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            local=Path(td);stage=local/"BIM"/"supervisao-motriz-v1";stage.mkdir(parents=True)
            package=local/"Programs"/"BIM"/"PROGRAMA"/"ccs-chat-r4";package.mkdir(parents=True)
            v=package.parent/"v3";v.mkdir()
            h=local/"history.json"
            fake=types.SimpleNamespace(command=lambda stage,python:[python,"-B",str(package/"bim_ccs_chat_native.py"),"--history",str(h)])
            save(stage/"status.json",{"schema":"bim-motriz-supervisor/1","updated":time.time(),"pid":123})
            with patch.dict(os.environ,{"LOCALAPPDATA":str(local)}),patch.dict(sys.modules,{"companion_chat":fake}),patch.object(bim_project_manager,"ProjectContext",SourceContext),patch.object(bim_project_manager,"ManagerModel",M):
                SourceContext.current=rec("not_attested");r=watcher.run(stage);self.assertEqual(r["jobs"][JOB]["clean_review"]["next_action"],"request_native_base_attestation");self.assertEqual(r["supervisor_pid"],123)
                r2=watcher.run(stage);self.assertFalse(r2["jobs"][JOB]["clean_review"]["notice"])
                SourceContext.current=rec("base_attested_review_only");r3=watcher.run(stage);self.assertTrue(r3["jobs"][JOB]["clean_review"]["notice"]);self.assertEqual(r3["jobs"][JOB]["clean_review"]["next_action"],"prepare_native_objective")
                SourceContext.current=rec("clean_objective_prepared");prepared=watcher.run(stage);self.assertEqual(prepared["jobs"][JOB]["clean_review"]["next_action"],"request_native_candidate_admission");self.assertFalse(prepared["jobs"][JOB]["clean_review"]["invoke_manager"]);
                SourceContext.current=rec("candidate_review_only");r4=watcher.run(stage);r5=watcher.run(stage);r6=watcher.run(stage);self.assertTrue(r6["jobs"][JOB]["clean_review"]["manager_reviewed"]);self.assertEqual(r6["jobs"][JOB]["clean_review"]["next_action"],"request_native_acceptance_provider")
                before=len(M.calls);r7=watcher.run(stage);self.assertEqual(len(M.calls),before);self.assertFalse(r7["jobs"][JOB]["objective_complete"])
                self.assertFalse(h.exists());self.assertTrue((stage/"project-manager-watch.json").exists())
            SourceContext.current=rec("not_attested")
    def test_actual_activity_projection_preserves_mining_motriz_and_hold(self):
        with tempfile.TemporaryDirectory() as td:
            stage=Path(td);now=time.time();pid=123
            save(stage/"status.json",{"schema":"bim-motriz-supervisor/1","updated":now,"pid":pid,"mining":{"phase":"running","directory_progress":[["pending",450]]},"motriz":{"phase":"completed","audited_pending":0}})
            save(stage/"megavisi-development.json",{"schema":"bim-megavisi-development/1","updated":now,"supervisor_pid":pid,"phase":"held","security_detection_confirmed":True})
            v=rec("not_attested");p=plan(JOB,ADM,v)
            save(stage/"project-manager-watch.json",{"schema":"bim-project-manager-watch/1","updated":now,"supervisor_pid":pid,"jobs":{JOB:{"clean_evidence":v,"clean_review":p}}})
            tasks={t.id:t for t in ActivitySource(stage,now=lambda:now)()}
            self.assertEqual(set(tasks),{"mining","motriz","duplicates","megavisi"});self.assertEqual(tasks["mining"].state,"running");self.assertEqual(tasks["motriz"].state,"waiting_cycle_review");self.assertEqual(tasks["megavisi"].state,"hold");self.assertIn("Fonte independente",tasks["megavisi"].detail);self.assertIn("atestação",tasks["megavisi"].detail)
            w=json.loads((stage/"project-manager-watch.json").read_text());w["supervisor_pid"]=999;save(stage/"project-manager-watch.json",w);tasks={t.id:t for t in ActivitySource(stage,now=lambda:now)()};self.assertNotIn("Fonte independente",tasks["megavisi"].detail);self.assertEqual(tasks["megavisi"].state,"hold")
    def test_launcher_pins_exact(self):
        import ast,hashlib
        c=D/"ccs-chat-r4";v=ast.literal_eval(next(l for l in (D/"v3"/"companion_chat.py").read_text().splitlines() if l.startswith("PINS = "))[7:])
        for n in ("bim_project_manager.py","bim_ccs_chat_host.py","project_manager_watch.py","bim_rip_clean_plan.py","bim_rip_clean_observer.cjs"):self.assertEqual(v[n],hashlib.sha256((c/n).read_bytes()).hexdigest())
if __name__=="__main__":unittest.main(verbosity=2)
