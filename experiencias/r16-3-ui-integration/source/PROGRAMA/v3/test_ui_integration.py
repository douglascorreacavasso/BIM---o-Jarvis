"""R16.3 HTTP and real Chromium UI validation against synthetic SQLite evidence contract.
Actual App, handlers, runtime, migration, triage and frontend; Memory fixture only.
No manager, no inference, no external service or dispatch.
"""
import copy,json,pathlib,tempfile,sqlite3,urllib.request,urllib.error,hashlib,contextlib
from runtime import canonical,sha,Refused
from server import App
from triage_r162 import Triage as Legacy
from triage_r163 import Triage as Candidate,OBJECTIVE
from triage_r163_original import Triage as Unfixed
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent
class FixtureMemory:
    def __init__(self,path,client="fixture-r163-ui"):
        self.path=path;self.client=client
        with self.db() as c:c.execute("CREATE TABLE IF NOT EXISTS r16_evidence(client TEXT,project TEXT,event TEXT,receipt TEXT,state TEXT)")
    @contextlib.contextmanager
    def db(self):
        c=sqlite3.connect(self.path)
        try:
            with c:yield c
        finally:c.close()
    def evidence(self,t,state="verified",field="evidence",client=None):
        e=t[field]
        with self.db() as c:c.execute("INSERT INTO r16_evidence VALUES(?,?,?,?,?)",(client or self.client,t["project"],e["event"],e["receipt"],state))
class Broker:
    def inventory(self):return []
def rec(id,tag):return {"event":f"evt-{id}-{tag}","receipt":sha(id+tag)}
def t(id,p=50,seconds=20,**kw):
    return dict(id=id,revision=1,project="fixture-ui-project",objective_key=id,title="Synthetic "+id,action="test_synthetic",risk="low",data_scope="synthetic",
    authorization={"state":"granted_local","grant_ref":sha("grant"+id),"scope":"test_synthetic"},priority=p,priority_ref=sha("priority"+id) if p else None,status="pending",depends_on=[],
    limits={"cpu":1,"ram_mb":128,"seconds":seconds,"gpu":False,"network":False},evidence=rec(id,"source"),completion=None)|kw
def budget(seconds=60,n=3):return dict(cpu=1,ram_mb=1024,seconds=seconds,max_proposals=n)
def propose(r="fixture-ui-0001",b=None,confirmed=True):return dict(action="prioritize",request=r,objective=OBJECTIVE,budget=b or budget(),confirmed=confirmed)
def register(ts,confirmed=True):return dict(action="register",tasks=ts,confirmed=confirmed)
gates=[]
def check(name,ok):
    assert ok,name;gates.append(name)
def no_actions(r):return all(r[k] is False for k in ("dispatch_executed","commands_executed","external_actions","training")) and r["model_calls"]==0 and r["weights_changed"] is False
def ids(r):return [p["id"] for p in r["proposals"]]
def request(base,path,body=None,origin=True,ui=True):
    hdr={}
    if body is not None:
        hdr["Content-Type"]="application/json";hdr["Origin"]=base if origin else "http://untrusted.invalid";hdr["X-BIM-UI"]="1" if ui else "0"
    req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=hdr)
    try:
        with urllib.request.urlopen(req,timeout=10) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as r:return r.code,json.load(r)
def create(stage):
    return App(stage,broker=Broker(),measure=lambda:{"ram_available_mb":8192,"vram_free_mb":4096,"ts":0})
def run():
    with tempfile.TemporaryDirectory(prefix="bim-r163-fixture-") as tmp:
        d=pathlib.Path(tmp)
        mem=FixtureMemory(d/"evidence.sqlite")
        long=t("a-long",60,60);short1=t("b-short",60,30,title="<img src=x onerror=alert(1)>");short2=t("c-short",60,30)
        failed=t("parent-failed",0,1,status="completed",completion=rec("parent-failed","completion"))
        child=t("child-blocked",99,10,depends_on=[failed["id"]])
        diag=t("diag-negative",40,20,evidence=failed["completion"])
        okparent=t("parent-ok",0,1,status="completed",completion=rec("parent-ok","completion"))
        okchild=t("child-ok",5,20,depends_on=[okparent["id"]])
        denied=t("denied",100,1,authorization={"state":"denied","scope":None,"grant_ref":None})
        private=t("private",100,1,data_scope="private_unapproved")
        tasks=[long,short1,short2,failed,child,diag,okparent,okchild,denied,private]
        for x in tasks:mem.evidence(x,"verified_failed" if x is diag else "verified")
        mem.evidence(failed,"verified_failed","completion");mem.evidence(okparent,"verified","completion")
        # Current input is synthetic; original published R16.3 never exercised prioritize().
        u=Unfixed(mem);u.register(tasks,True)
        try:u.prioritize("unfixed-proof",OBJECTIVE,budget(),True)
        except AttributeError as e:check("published_R163_actual_prioritize_failure","verified" in str(e))
        else:raise AssertionError("Expected published bug")
        app=create(d/"stage")
        try:
            url=app.web()
            check("disabled_status",request(url,"/api/r163")[0]==403)
            check("disabled_post",request(url,"/api/r163",propose())[0]==409)
            check("default_state_flags",request(url,"/api/state")[1]["r163_enabled"] is False)
            app.r162=Legacy(mem);app.r163=Candidate(mem)
            check("enabled_state_flags",request(url,"/api/state")[1]["r163_enabled"] is True)
            check("origin_refusal",request(url,"/api/r163",register(tasks),origin=False)[0]==403)
            check("missing_ui_header",request(url,"/api/r163",register(tasks),ui=False)[0]==403)
            check("confirm_required",request(url,"/api/r163",register(tasks,False))[0]==409)
            check("unrecognized_action",request(url,"/api/r163",{"action":"dispatch"})[0]==409)
            check("extra_field",request(url,"/api/r163",propose()|{"execute":True})[0]==409)
            check("budget_bounds",request(url,"/api/r163",propose(b=budget(301)))[0]==409)
            foreign=t("foreign",100,1);mem.evidence(foreign,client="foreign-client")
            check("foreign_receipt_refused",request(url,"/api/r163",register([foreign]))[0]==409)
            check("prior_registry_separate",request(url,"/api/r162")[1]["tasks"]==0)
            # R16.2 remains operational through original endpoint. It accepts a failed
            # dependency (legacy defect), whereas new candidate must exclude it.
            code,l=request(url,"/api/r162",register(tasks));check("legacy_register",code==200 and l["registered"]==len(tasks))
            code,l=request(url,"/api/r162",propose());check("legacy_prioritize",code==200 and "child-blocked" in ids(l) and no_actions(l))
            # Actual UI registration using a fixture JSON file (no JS mocks).
            workload=d/"tasks.json";workload.write_text(json.dumps(tasks))
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,args=["--no-sandbox"])
                page=browser.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(url+"/");page.wait_for_function("document.querySelector('#ollamaHealth').textContent.includes('0 modelos')")
                page.locator('[data-nav="ferramentas"]').click()
                page.wait_for_selector("#r163Panel")
                check("real_ui_panel",page.locator("#r163Panel h3").inner_text().startswith("BIM R16.3"))
                check("real_ui_disabled_consent",page.locator("#r163Register").is_disabled() and page.locator("#r163Prioritize").is_disabled())
                page.locator("#r163File").set_input_files(str(workload))
                page.locator("#r163Consent").check()
                with page.expect_response(lambda r:r.url.endswith("/api/r163") and r.request.method=="POST") as ev:page.locator("#r163Register").click()
                resp=ev.value;check("real_ui_register",resp.status==200 and resp.json()["registered"]==0)
                # Previous exact original fixture already registered tasks in the same isolated ledger;
                # test fresh new revision via UI in addition to idempotent registration.
                new=t("ui-fresh",1,60);mem.evidence(new);workload.write_text(json.dumps([new]))
                page.locator("#r163File").set_input_files(str(workload))
                with page.expect_response(lambda r:r.url.endswith("/api/r163") and r.request.method=="POST") as ev:page.locator("#r163Register").click()
                check("real_ui_new_register",ev.value.status==200 and ev.value.json()["registered"]==1)
                page.locator("#r163Request").fill("fixture-ui-0002")
                with page.expect_response(lambda r:r.url.endswith("/api/r163") and r.request.method=="POST") as ev:page.locator("#r163Prioritize").click()
                result=ev.value.json()
                check("ui_request_real_http",ev.value.status==200)
                page.wait_for_function("document.querySelector('#r163Result').textContent.includes('priority-preserving')")
                check("optimal_batch_ui",ids(result)==["b-short","c-short"] and no_actions(result))
                check("failed_dependency_excluded",any(r["id"]=="child-blocked" and any(x.startswith("dependency_not_completed:") for x in r["reasons"]) for r in result["excluded"]))
                check("negative_diagnostic_eligible",any(r["id"]=="diag-negative" and r["reasons"]==["not_in_optimal_priority_batch"] for r in result["excluded"]))
                check("success_dependency_eligible",any(r["id"]=="child-ok" and r["reasons"]==["not_in_optimal_priority_batch"] for r in result["excluded"]))
                check("denied_private_excluded",all(any(r["id"]==i for r in result["excluded"]) for i in ("denied","private")))
                check("safe_text_not_html",page.locator("#r163Result img").count()==0 and "<img src=x onerror=alert(1)>" in page.locator("#r163Result").inner_text())
                check("no_ui_errors",errors==[])
                browser.close()
            code,r=request(url,"/api/r163",propose("fixture-ui-0002"));check("idempotent_snapshot_replay",code==200 and r["idempotent"] and ids(r)==ids(result))
            check("conflicting_budget_replay",request(url,"/api/r163",propose("fixture-ui-0002",budget(59)))[0]==409)
            check("register_conflicting_revision",request(url,"/api/r163",register([short1|{"title":"changed"}]))[0]==409)
            # New conflicting evidence changes the snapshot, cannot silently reuse decision.
            mem.evidence(okparent,"verified_failed","completion")
            check("evidence_snapshot_conflict",request(url,"/api/r163",propose("fixture-ui-0002"))[0]==409)
            code,r=request(url,"/api/r163",propose("fixture-ui-0003"));check("conflict_excludes_dependency",code==200 and any(x["id"]=="child-ok" and any(y.startswith("dependency_not_completed:") for y in x["reasons"]) for x in r["excluded"]))
            check("same_ledger_status",request(url,"/api/r163")[1]["decisions"]==2)
            check("legacy_ledger_isolated",request(url,"/api/r162")[1]["decisions"]==1)
            with app.r163.db() as c:
                try:c.execute("DELETE FROM decisions")
                except sqlite3.DatabaseError:check("immutable_decisions",True)
                else:raise AssertionError("DELETE accepted")
            check("native_audit_chain",app.s.check_chain())
        finally:app.close()
        app2=create(d/"stage")
        try:
            app2.r163=Candidate(mem);url2=app2.web()
            code,r=request(url2,"/api/r163",propose("fixture-ui-0003"))
            check("restart_durable_replay",code==200 and r["idempotent"] and ids(r)==["b-short","c-short"])
            other=FixtureMemory(d/"evidence.sqlite","foreign-client");app2.r163=Candidate(other)
            check("client_registry_isolation",request(url2,"/api/r163")[1]["tasks"]==0)
        finally:app2.close()
    return {"tests":len(gates),"passed":len(gates),"gates":gates,"network":"loopback_only","browser":"Chromium headless","memory":"synthetic exact r16_evidence SQL contract; actual Memory constructor not tested","dispatch":False,"model_calls":0,"stable_modified":False}
if __name__=="__main__":print(json.dumps(run(),indent=2))

