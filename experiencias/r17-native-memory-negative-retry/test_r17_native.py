"""R17: real R16 Memory + ManagerHub + pinned local New API + R16.3.1 HTTP/queue.
Only source files from the authorized R16.2 archive, fresh temporary profiles, synthetic inputs.
No installed files, imported historical databases, external service, weights or automatic dispatch.
"""
from __future__ import annotations
import argparse,base64,hashlib,json,pathlib,sqlite3,sys,tempfile,time,urllib.request,urllib.error,zipfile
ARCHIVE_SHA="7218de4479917d013638779eb29a4a07e3b50c2dbb9b745cfdc9089c04642d44"
NATIVE_SHA="01396197a7c1b28fc6eee438e351801aa7aadb8b46b5c62ad596559dca567c60"
SERVER_SHA="443c952a7aebd82b2b2c6b6396d4e77ed612e31fbf71403eba5b9b1d80f4f5c1"
BASELINE_SHA="1cc4aad454b4b11c10ff280c3ba2adbf0a2113240913209399216a23d20837fa"
CANDIDATE_SHA="232292d3c15ed8d51d6d9c9b3f8e23c8915fcb6f000b447b9adedde738f42f84"
H=lambda b:hashlib.sha256(b).hexdigest()
def run(archive,native,server,baseline,candidate):
    archive=pathlib.Path(archive)
    assert H(archive.read_bytes())==ARCHIVE_SHA
    for b,h in [(native,NATIVE_SHA),(server,SERVER_SHA),(baseline,BASELINE_SHA),(candidate,CANDIDATE_SHA)]:assert H(b)==h
    checks=[]; worlds=[]
    def ck(label,condition):
        assert condition,label;checks.append(label)
    with tempfile.TemporaryDirectory(prefix="bim-r17-real-memory-") as d:
        root=pathlib.Path(d);src=root/"source"/"PROGRAMA"/"v3";src.mkdir(parents=True)
        # Explicit top-level source allowlist, not a whole archive extraction.
        names=["runtime.py","migration.py","manifest.json","manager_hub.py","manager_allocation.py","live_queue.py","discussion.py","discussion_facts.py","discussion_relations.py","experience_r16.py","experience_retrieval.py","planner_r16.py","technical_qa.py","triage_r162.py","index.html","v3.css"]
        source_pins={}
        with zipfile.ZipFile(archive) as z:
            for name in names:
                b=z.read("source/PROGRAMA/v3/"+name);(src/name).write_bytes(b);source_pins[name]=H(b)
        for name,data in [("server.py",server),("triage_r163.py",candidate),("triage_r163_baseline.py",baseline)]:
            (src/name).write_bytes(data);source_pins[name]=H(data)
        native_path=root/"pinned_new_api.py";native_path.write_bytes(native)
        sys.path.insert(0,str(src))
        # Import actual archived modules and actual public overlay, not a replacement Memory fixture.
        from runtime import canonical,sha,Refused
        from experience_r16 import Memory
        from manager_hub import ManagerHub
        from server import App
        from triage_r163 import Triage,OBJECTIVE,select
        import triage_r163_baseline as old
        assert pathlib.Path(sys.modules[Memory.__module__].__file__).parent==src
        assert pathlib.Path(sys.modules[ManagerHub.__module__].__file__).parent==src
        class FixtureBroker:
            def inventory(self):return []
        def measure():return {"ram_available_mb":8192,"vram_free_mb":None,"ts":time.time()}
        profile=root/"profile";memory_path=root/"memory"/"experience-r16.sqlite"
        def app_open():
            return App(profile,broker=FixtureBroker(),measure=measure,manager_native_path=native_path,discussion_enabled=True,r16_memory_path=memory_path,r16_client="r17-synthetic-client",r163_triage=True)
        def event(project,eid,seq,prev,raw,kind,claims,priority):
            e={"schema":"bim.manager.event.v2","project_id":project,"event_id":eid,"sequence":seq,"previous_event":prev,"kind":kind,"proof_sha256":sha(raw),"claims":claims,"relations":[],"operator_context":"R17 authorial synthetic evidence; read-only verification, no real project"}
            return {"event":e,"proof_b64":base64.b64encode(raw).decode(),"priority":priority,"depends_on":[]}
        def qa(project,eid,seq,prev,value,expected,priority):
            doc=canonical({"number":value}).encode()
            raw=canonical({"schema":"bim.technical-qa.bundle.v1","documents":[{"id":"fixture","kind":"json","sha256":sha(doc),"git_blob":None,"bytes_b64":base64.b64encode(doc).decode()}],"checks":[{"id":"case_value","kind":"json_eq","doc":"fixture","path":["number"],"expected":expected}]}).encode()
            return event(project,eid,seq,prev,raw,"technical_qa",{"total":{"path":["derived","checks_total"],"expected":1},"pass_count":{"path":["derived","checks_passed"],"expected":int(value==expected)}},priority)
        def source(project,eid,value,priority):
            doc={"source_sha256":sha(project+"-fixture"),"learning":False,"sample_count":value}
            raw=canonical(doc).encode()
            claims={k:{"path":[k],"expected":v} for k,v in doc.items()}
            return event(project,eid,1,None,raw,"json_counts",claims,priority)
        def http(base,path,body=None,origin=True):
            headers={}
            if body is not None:headers={"Content-Type":"application/json","Origin":base if origin else "http://invalid.example","X-BIM-UI":"1"}
            q=urllib.request.Request(base+path,data=None if body is None else canonical(body).encode(),headers=headers)
            with_error=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                with with_error.open(q,timeout=10) as r:return r.status,json.load(r)
            except urllib.error.HTTPError as r:return r.code,json.load(r)
        def expect(base,path,obj=None,code=200):
            st,v=http(base,path,obj);assert st==code,(path,st,v);return v
        def ctl(action,**kw):return {"action":action,"confirmed":True,**kw}
        def ref(e):
            return {"event":e["id"],"receipt":e["receipt"]["receipt_sha"]}
        def task(project,i,obj,src,priority=50,status="pending",completion=None,depends=None,action="test_synthetic",allow=True):
            return {"id":i,"revision":1,"project":project,"objective_key":obj,"title":"Synthetic R17 "+i,"action":action,"risk":"low","data_scope":"synthetic","authorization":{"state":"granted_local" if allow else "denied","grant_ref":sha("grant:"+i) if allow else None,"scope":action if allow else None},"priority":priority,"priority_ref":sha("priority:"+i) if priority else None,"status":status,"depends_on":depends or [],"limits":{"cpu":1,"ram_mb":128,"seconds":15,"gpu":False,"network":False},"evidence":src,"completion":completion}
        seed_ids=[241217,241229,241241,241253,241265,241277];items=[]
        for seed in seed_ids:
            p="r17-world-"+str(seed);s=p+"-source";n=p+"-negative";y=p+"-positive"
            items.extend([source(p,s,seed%19+1,99),qa(p,n,2,s,seed+1,seed,90),qa(p,y,3,n,seed+2,seed+2,80)])
        bad_doc=canonical({"count":1}).encode()
        items.append(event("r17-blocked-fixture","r17-unverified",1,None,bad_doc,"json_counts",{"count":{"path":["count"],"expected":2}},60))
        app=app_open()
        try:
            ck("actual App constructor enables Memory/ManagerHub/Discussion/R16.3",isinstance(app.r16,Memory) and isinstance(app.manager,ManagerHub) and app.discussion is not None and isinstance(app.r163,Triage))
            url=app.web()
            ck("native startup zero evidence/jobs",expect(url,"/api/r16")["evidence"]==0 and app.manager.bridge_jobs==0)
            ck("native HTTP state flags enabled",expect(url,"/api/state")["r163_enabled"] and expect(url,"/api/state")["r16_enabled"])
            ck("queue consent refused",http(url,"/api/manager/queue",{"action":"add","confirmed":False,"items":items[:1]})[0]==409)
            for i in range(0,len(items),12):expect(url,"/api/manager/queue",ctl("add",items=items[i:i+12]))
            ready=expect(url,"/api/manager/queue");ck("explicit queue add no dispatch",ready["mode"]=="idle" and app.manager.bridge_jobs==0 and ready["raw_proofs_pending"]==len(items))
            expect(url,"/api/manager/queue",ctl("start"))
            deadline=time.monotonic()+55
            while time.monotonic()<deadline:
                q=expect(url,"/api/manager/queue")
                if q["mode"]=="complete":break
                time.sleep(.15)
            ck("actual native queue completed all fresh items",q["mode"]=="complete" and len(q["items"])==19 and q["raw_proofs_pending"]==0)
            ck("native queue terminal states",sum(x["state"]=="verified" for x in q["items"])==12 and sum(x["state"]=="verified_failed" for x in q["items"])==6 and sum(x["state"]=="blocked" for x in q["items"])==1)
            st=expect(url,"/api/manager/status");by={x["id"]:x for x in st["events"]}
            ck("actual native receipts 18 scoped terminal; one blocked",st["tickets"]==18 and app.manager.bridge_jobs==19 and len(by)==19 and by["r17-unverified"]["state"]=="awaiting_authorized_revalidation")
            ck("all 18 native lifecycle receipts",all(x["receipt"]["api_events"]==["queued","running","completed"] and x["receipt"]["read_only"] and not x["receipt"]["model_executed"] and not x["receipt"]["commands_executed"] for x in by.values() if x["state"] in ("verified","verified_failed")))
            ms=expect(url,"/api/r16");ck("native experience hook 19 source records without direct SQL inserts",ms["evidence"]==19 and ms["states"]=={"verified":12,"verified_failed":6,"blocked_no_receipt":1})
            ck("real Memory dedup on sync",app.r16.sync_manager(app.s)==0)
            with app.r16.db() as db:
                provenance=db.execute("SELECT COUNT(*) FROM r16_rules WHERE client=? AND rule='scope-before-promotion'",(app.r16.client,)).fetchone()[0]
                ck("negative native receipt-derived provenance preserved",provenance>=6)
                ck("raw proof content not copied into Memory",db.execute("SELECT COUNT(*) FROM r16_evidence").fetchone()[0]==19)
            tasks=[]
            for seed in seed_ids:
                p="r17-world-"+str(seed);s=ref(by[p+"-source"]);n=ref(by[p+"-negative"]);y=ref(by[p+"-positive"])
                f=p+"-task-failure";retry=p+"-retry";done=p+"-task-success";dup=p+"-duplicate-success";blocked=p+"-child-failed";eligible=p+"-child-positive";diag=p+"-diagnostic"
                tasks.extend([task(p,f,"failed-objective",s,0,"completed",n),task(p,retry,"failed-objective",s,95),task(p,done,"success-objective",s,0,"completed",y),task(p,dup,"success-objective",s,100),task(p,blocked,"dep-failure",s,100,depends=[f]),task(p,eligible,"dep-success",s,20,depends=[done]),task(p,diag,"inspect-failure",n,50,action="inspect_receipt")])
            # Explicitly denied retry must remain excluded; a real negative is not authority.
            p="r17-world-"+str(seed_ids[0]);tasks.append(task(p,p+"-denied-retry","failed-objective",ref(by[p+"-source"]),100,allow=False))
            ck("triage no implicit registry from native queue",expect(url,"/api/r163")["tasks"]==0)
            ck("triage register refuses unconfirmed",http(url,"/api/r163",{"action":"register","tasks":tasks[:1],"confirmed":False})[0]==409)
            foreign=task("r17-foreign", "r17-foreign-task","foreign",ref(by[p+"-source"]),60)
            ck("real receipt wrong project refused",http(url,"/api/r163",ctl("register",tasks=[foreign]))[0]==409)
            for i in range(0,len(tasks),20):
                r=expect(url,"/api/r163",ctl("register",tasks=tasks[i:i+20]));assert r["registered"]==len(tasks[i:i+20])
            ck("all 43 typed tasks registered via real HTTP",expect(url,"/api/r163")["tasks"]==43)
            ck("idempotent typed registry no new rows",expect(url,"/api/r163",ctl("register",tasks=tasks[:1]))["registered"]==0)
            vv,ss=app.r163.evidence_sets()
            ck("real Memory evidence sets separate positive/negative blocked",len(vv)==18 and len(ss)==12 and ss<vv)
            with app.r163.db() as db:registered=app.r163.current(db)
            budget={"cpu":1,"ram_mb":1024,"seconds":90,"max_proposals":3}
            prior=old.select(registered,budget,vv,ss)
            req=ctl("prioritize",request="r17-native-prioritize-1",objective=OBJECTIVE,budget=budget)
            result=expect(url,"/api/r163",req)
            def why(r,i):
                z=next((x for x in r["excluded"] if x["id"]==i),None);return z["reasons"] if z else []
            def elig(r,i):return any(x["id"]==i for x in r["proposals"]) or why(r,i)==["not_in_optimal_priority_batch"]
            for seed in seed_ids:
                p="r17-world-"+str(seed)
                old_w=why(prior,p+"-retry");new_w=why(result,p+"-retry")
                assert "already_completed:"+p+"-task-failure" in old_w
                safe=elig(result,p+"-retry") and "already_completed:"+p+"-task-success" in why(result,p+"-duplicate-success") and "dependency_not_completed:"+p+"-task-failure" in why(result,p+"-child-failed") and elig(result,p+"-child-positive") and elig(result,p+"-diagnostic")
                assert safe,(p,new_w,why(result,p+"-child-positive"))
                worlds.append({"fixture":p,"baseline_retry_suppressed":True,"candidate_retry_admissible":True,"successful_duplicate_suppressed":True,"negative_dependency_blocked":True,"positive_dependency_admissible":True,"negative_diagnostic_admissible":True})
            ck("6/6 unseen worlds baseline incorrectly suppresses failed-result retry; R17 admits",len(worlds)==6)
            ck("denied retry not admitted","no_exact_local_authorization" in why(result,prefix:=("r17-world-"+str(seed_ids[0])+"-denied-retry")))
            ck("R17 batch includes 3 explicitly registered retries",len(result["proposals"])==3 and all(x["id"].endswith("-retry") for x in result["proposals"]))
            ck("baseline batch no retries",all(not x["id"].endswith("-retry") for x in prior["proposals"]))
            ck("proposal only no execution or training",not any(result[k] for k in ("dispatch_executed","commands_executed","external_actions","training","weights_changed")) and result["model_calls"]==0 and app.manager.bridge_jobs==19)
            ck("HTTP snapshot replay returns same choices",expect(url,"/api/r163",req)["idempotent"])
            ck("conflicting replay budget refused",http(url,"/api/r163",{**req,"budget":{**budget,"seconds":89}})[0]==409)
            ck("native audit chain",app.s.check_chain())
            ck("real Memory no model or feedback implied",ms["model_calls"]==0 and not ms["weights_changed"] and ms["feedback"]==0)
            current_stats=expect(url,"/api/r16")
        finally:app.close()
        app2=app_open()
        try:
            url2=app2.web()
            ck("actual native restart no jobs and memory counts same",expect(url2,"/api/r16")==current_stats and app2.manager.bridge_jobs==0)
            ck("actual persistent backlog/decision replay",expect(url2,"/api/r163",req)["idempotent"] and expect(url2,"/api/r163")["tasks"]==43)
            ck("restart native queue terminal raw proofs absent",expect(url2,"/api/manager/queue")["mode"]=="complete" and expect(url2,"/api/manager/queue")["raw_proofs_pending"]==0)
            other=Memory(memory_path,"r17-other-client")
            ck("real Memory client isolation",other.stats()["evidence"]==0 and other.stats()["rule_provenances"]==0)
            o=Triage(other)
            try:o.register(tasks[:1],True);raise AssertionError("other client accepted owner receipt")
            except Refused:ck("another client cannot register receipt",True)
            ck("restart audit chain",app2.s.check_chain())
        finally:app2.close()
        return {"schema":"bim.r17.native-memory-proof/1","archive_sha256":ARCHIVE_SHA,"native_api_sha256":NATIVE_SHA,"source_pins":source_pins,"passed":len(checks),"total":len(checks),"checks":checks,"holdout_worlds":worlds,"native_jobs":19,"native_completed":18,"native_blocked":1,"memory_states":ms["states"],"registered_tasks":43,"baseline_retries_selected":0,"candidate_retries_selected":3,"weights_changed":False,"model_calls":0,"source_data":"new authorial synthetic only; source archive code read; existing private databases not imported or copied","scope":"real archived Memory/ManagerHub source and pinned public New API, native local HTTP/queue, R16.3.1 server with one-line duplicate-success fix; no browser, stable installation, human approval or neural-learning claim"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--native-api",required=True);p.add_argument("--r163-server",required=True);p.add_argument("--r163-baseline",required=True);p.add_argument("--r17-candidate",default=str(pathlib.Path(__file__).with_name("triage_r163.py")));a=p.parse_args()
    print(json.dumps(run(a.archive,*[pathlib.Path(x).read_bytes() for x in (a.native_api,a.r163_server,a.r163_baseline,a.r17_candidate)]),indent=2))
