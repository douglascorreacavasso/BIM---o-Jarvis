"""Actual candidate evidence audit; no prior computations re-run, no external dispatch."""
import argparse,base64,hashlib,json,pathlib,tempfile,sys,time,urllib.request,urllib.error,zipfile
H=lambda b:hashlib.sha256(b).hexdigest()
ARCHIVE_SHA="7218de4479917d013638779eb29a4a07e3b50c2dbb9b745cfdc9089c04642d44"
PINS=["01396197a7c1b28fc6eee438e351801aa7aadb8b46b5c62ad596559dca567c60","443c952a7aebd82b2b2c6b6396d4e77ed612e31fbf71403eba5b9b1d80f4f5c1","232292d3c15ed8d51d6d9c9b3f8e23c8915fcb6f000b447b9adedde738f42f84"]
def run(archive,pins):
    assert H(pathlib.Path(archive).read_bytes())==ARCHIVE_SHA
    rows=json.loads(pathlib.Path(pins).read_text())
    docs=[]
    for d in rows:
        b=base64.b64decode(d["b64"]);assert H(b)==d["sha256"]
        assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==d["blob"]
        docs.append(b)
    assert [H(b) for b in docs[-3:]]==PINS
    cks=[]
    def ck(label,v):
        assert v,label;cks.append(label)
    # Input checks on exact public GitHub content; native checks distinguish outcome and advertised scope.
    with tempfile.TemporaryDirectory(prefix="bim-r18-evidence-") as tmp:
        root=pathlib.Path(tmp);src=root/"src";src.mkdir()
        names=["runtime.py","migration.py","manifest.json","manager_hub.py","manager_allocation.py","live_queue.py","discussion.py","discussion_facts.py","discussion_relations.py","experience_r16.py","experience_retrieval.py","planner_r16.py","technical_qa.py","triage_r162.py","index.html","v3.css"]
        with zipfile.ZipFile(archive) as z:
            for n in names:(src/n).write_bytes(z.read("source/PROGRAMA/v3/"+n))
        for n,b in zip(["native_api.py","server.py","triage_r163.py"],docs[-3:]):(src/n).write_bytes(b)
        sys.path.insert(0,str(src))
        from runtime import canonical,sha
        from server import App
        from triage_r163 import OBJECTIVE
        from experience_r16 import Memory
        from manager_hub import ManagerHub
        def eq(i,p,v,d="source"):return {"id":i,"kind":"json_eq","doc":d,"path":p,"expected":v}
        def count(i,p,v):return {"id":i,"kind":"list_count","doc":"source","path":p,"expected":v}
        def contains(i,t,d="source"):return {"id":i,"kind":"text_contains","doc":d,"text":t}
        def doc(n,did="source"):
            r=rows[n];b=docs[n];j=r["path"].endswith(".json")
            return {"id":did,"kind":"json" if j else "git_text","sha256":H(b),"git_blob":None if j else r["blob"],"bytes_b64":base64.b64encode(b).decode()}
        def event(project,eid,seq,prev,indices,checks,expected):
            raw=canonical({"schema":"bim.technical-qa.bundle.v1","documents":[doc(n,"source" if i==0 else "scope") for i,n in enumerate(indices)],"checks":checks}).encode()
            e={"schema":"bim.manager.event.v2","project_id":project,"event_id":eid,"sequence":seq,"previous_event":prev,"kind":"technical_qa","proof_sha256":sha(raw),"claims":{"total":{"path":["derived","checks_total"],"expected":len(checks)},"pass_count":{"path":["derived","checks_passed"],"expected":expected}},"relations":[],"operator_context":"R18 independent read-only comparison of exact GitHub candidate evidence; no original computation, promotion, or training."}
            return {"event":e,"proof_b64":base64.b64encode(raw).decode(),"priority":0,"depends_on":[]}
        projects=[
          ("player-arm","player-r7",1,None,[0],[eq("native_pass",["passed"],20),eq("native_total",["total"],20),count("listed_checks",["checks"],20),eq("boot_absent",["booted"],False),eq("adb_absent",["adb_called"],False),eq("commercial_absent",["commercial_apps"],0)],6),
          ("player-arm","player-r8",2,"player-r7",[1],[eq("isa_pass",["passed"],11),count("listed_checks",["checks"],11),eq("boot_absent",["android_booted"],False),eq("apk_absent",["apk_installed"],False),eq("kvm_absent",["kvm_exists"],False)],5),
          ("player-arm","player-r9",3,"player-r8",[2],[contains("planning_only","Candidata de planejamento, não homologação Android"),contains("no_boot","**sem boot**"),contains("blocked_host","cloud sem /dev/vhost-vsock e /dev/kvm"),contains("unit_count","**10/10**")],4),
          ("player-dungeon","qa46-contract",1,None,[3],[eq("contract_only",["result"],"PASS_SYNTHETIC_ONLY"),eq("matrix",["matrix_subcases_passed"],48),eq("methods",["test_methods_passed"],13),eq("native_source_absent",["native_source_recovered"],False),eq("native_integration_absent",["native_integration_verified"],False)],5),
          ("cain-studio","cain-r9",1,None,[4],[eq("pairs",["worldPairs"],12),eq("calls",["nativeCalls"],1182),eq("selected_c",["arms","C","selected"],1),eq("selected_j",["arms","J","selected"],1),eq("actual_gate_requirement",["gate"],True),eq("functional_not_run",["functional","executed"],False)],5),
          ("prisma","prisma-r9",1,None,[8,5],[eq("r9_pass",["passed"],15),eq("r9_total",["total"],15),eq("recovered_no_encode",["checks","R9_valid_stage_atomically_recovered","result","invocations","encode"],0),eq("recovered_no_probe",["checks","R9_valid_stage_atomically_recovered","result","invocations","probe"],0),eq("not_approved",["checks","recovered_is_not_implicitly_approved","result","ok"],False),contains("linux_only","Linux/local filesystem somente",d="scope")],6),
          ("ccs-nodered","nodered-r4",1,None,[6],[contains("http","22 grupos HTTP Studio"),contains("dom","10 verificações DOM fixture"),contains("runtime","22 verificações de runtime"),contains("mock","13 GETs mock"),contains("no_production","não é homologação gráfica, produção")],5),
          ("motriz","motriz-contract",1,None,[7],[contains("valid","429/429 contratos existentes"),contains("invalid","25/25 retornam diagnóstico"),contains("eco","ECO 0.1.0 nativo: 6/6"),contains("sources_missing","continuam bloqueados por fonte original ausente")],4)]
        items=[event(*p) for p in projects]
        class Broker:
            def inventory(self):return []
        def measure():
            avail=int(next(l for l in pathlib.Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")).split()[1])//1024
            return {"ram_available_mb":avail,"vram_free_mb":None,"ts":time.time()}
        def openapp():return App(root/"profile",broker=Broker(),measure=measure,manager_native_path=src/"native_api.py",discussion_enabled=True,r16_memory_path=root/"memory"/"experience-r16.sqlite",r16_client="r18-published-candidate-audit",r163_triage=True)
        def http(base,path,body=None):
            h={} if body is None else {"Content-Type":"application/json","Origin":base,"X-BIM-UI":"1"}
            q=urllib.request.Request(base+path,data=None if body is None else canonical(body).encode(),headers=h)
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q,timeout=10) as r:return r.status,json.load(r)
            except urllib.error.HTTPError as r:return r.code,json.load(r)
        def expect(base,path,body=None,code=200):
            st,res=http(base,path,body);assert st==code,(st,path,res);return res
        def ctl(action,**kw):return {"action":action,"confirmed":True,**kw}
        def queue(base,items):
            expect(base,"/api/manager/queue",ctl("add",items=items))
            expect(base,"/api/manager/queue",ctl("start"))
            deadline=time.monotonic()+55
            while time.monotonic()<deadline:
                q=expect(base,"/api/manager/queue")
                if q["mode"]=="complete":return q
                if q["mode"]=="paused":raise AssertionError(("queue paused",q))
                time.sleep(.15)
            raise AssertionError("queue timeout")
        def ref(e):return {"event":e["id"],"receipt":e["receipt"]["receipt_sha"]}
        def task(i,project,eid,title,status="pending",action="inspect_receipt",auth=True,completion=None):
            # Operator-authorized scope only; no assigned user priority, no commands.
            return {"id":i,"revision":1,"project":project,"objective_key":i,"title":title,"action":action,"risk":"low","data_scope":"owner_authorized_metadata","authorization":{"state":"granted_local" if auth else "pending_review","grant_ref":sha("R18 operator read-only comparison:"+i) if auth else None,"scope":action if auth else None},"priority":0,"priority_ref":None,"status":status,"depends_on":[],"limits":{"cpu":1,"ram_mb":128,"seconds":15,"gpu":False,"network":False},"evidence":ref(by[eid]),"completion":completion}
        app=openapp()
        try:
            url=app.web();ck("native App/Memory/ManagerHub",isinstance(app.r16,Memory) and isinstance(app.manager,ManagerHub))
            ck("fresh profile",expect(url,"/api/r16")["evidence"]==0)
            q=queue(url,items);status=expect(url,"/api/manager/status");by={x["id"]:x for x in status["events"]}
            ck("8 exact source receipts in native queue",len(by)==8 and len(q["items"])==8 and q["raw_proofs_pending"]==0)
            ck("7 scope receipts, 1 failed creative criterion",sum(x["state"]=="verified" for x in by.values())==7 and by["cain-r9"]["state"]=="verified_failed")
            ck("native read-only lifecycle",app.manager.bridge_jobs==8 and all(x["receipt"]["api_events"]==["queued","running","completed"] and x["receipt"]["read_only"] and not x["receipt"]["commands_executed"] and not x["receipt"]["model_executed"] for x in by.values()))
            ck("all actual checks compared",sum(x["receipt"]["technical_qa"]["total"] for x in by.values())==41 and sum(x["receipt"]["technical_qa"]["passed"] for x in by.values())==40)
            ms=expect(url,"/api/r16");ck("Memory records exact scopes",ms["evidence"]==8 and ms["states"]=={"verified":7,"verified_failed":1})
            ck("no duplicate records",app.r16.sync_manager(app.s)==0)
            tasks=[
              task("cain-gate-review","cain-studio","cain-r9","Conferir razão estática para impedir promoção criativa"),
              task("player-arm-plan-review","player-arm","player-r9","Conferir bloqueio da prova Android no host cloud"),
              task("prisma-cache-review","prisma","prisma-r9","Conferir recuperação sem aprovação automática"),
              task("ccs-runtime-review","ccs-nodered","nodered-r4","Conferir limitação de runtime mock versus produção"),
              task("motriz-source-review","motriz","motriz-contract","Conferir lacunas de fontes e compatibilidade documentadas"),
              task("qa46-unity-pending","player-dungeon","qa46-contract","Aguardar recuperação do candidato local e homologação Unity","blocked",auth=False),
              task("player-android-boot-pending","player-arm","player-r9","Aguardar host compatível e prova de boot real","blocked",auth=False)]
            # IDs deliberately reflect review tasks rather than fictional project work. No external actions proposed.
            ck("register actual review backlog",expect(url,"/api/r163",ctl("register",tasks=tasks))["registered"]==7)
            req=ctl("prioritize",request="r18-local-review-batch",objective=OBJECTIVE,budget={"cpu":1,"ram_mb":512,"seconds":45,"max_proposals":3})
            tr=expect(url,"/api/r163",req);chosen=[x["id"] for x in tr["proposals"]]
            ck("real queue selects only three scoped reviews",chosen==["cain-gate-review","ccs-runtime-review","motriz-source-review"])
            ck("blocked device tasks not proposed",all(x["id"] not in chosen for x in tasks if x["status"]=="blocked"))
            ck("no dispatch from proposals",app.manager.bridge_jobs==8 and not any(tr[k] for k in ("dispatch_executed","commands_executed","external_actions","training","weights_changed")) and tr["model_calls"]==0)
            ck("snapshot replay",expect(url,"/api/r163",req)["idempotent"])
            # Actually perform selected independent metadata reviews, with new questions not prior tests.
            review_items=[
            event("cain-studio","cain-r9-review",2,"cain-r9",[4],[eq("support",["qualifiedDistinct"],3),eq("reserve_c",["arms","C","abstentions"],23),eq("reserve_j",["arms","J","abstentions"],23),eq("gate_failed",["gate"],False),eq("functional_count",["functional","count"],0)],5),
            event("ccs-nodered","nodered-r4-review",2,"nodered-r4",[6],[contains("inactive","JSON importável inativo"),contains("only_loopback","13 GETs mock 127.0.0.1"),contains("not_remote","instalação, deploy remoto"),contains("no_climex","Candidato somente, sem alteração Climex/produção/main")],4),
            event("motriz","motriz-contract-review",2,"motriz-contract",[7],[contains("negative_baseline","14 lançavam exceções, 5 eram aceitos incorretamente e 6 eram diagnosticados"),contains("source_not_recreated","Não se reconstruíram seus contratos"),contains("no_training","sem treino")],3)]
            q2=queue(url,review_items);st2=expect(url,"/api/manager/status");by2={x["id"]:x for x in st2["events"]}
            ck("3 authorized local comparisons actually executed",len(by2)==11 and app.manager.bridge_jobs==11 and all(by2[x["event"]["event_id"]]["state"]=="verified" for x in review_items))
            ck("new reviews 12/12",sum(by2[x["event"]["event_id"]]["receipt"]["technical_qa"]["passed"] for x in review_items)==12)
            ck("CAIN negative source remains negative",by2["cain-r9"]["state"]=="verified_failed" and by2["cain-r9-review"]["state"]=="verified")
            ck("native source chain",app.s.check_chain())
            # Record completion of reviews only, never native project tasks.
            comp=[]
            for t,review in zip(chosen,review_items):
                p=next(x for x in tasks if x["id"]==t);comp.append({**p,"revision":2,"status":"completed","completion":ref(by2[review["event"]["event_id"]])})
            ck("reviews completed as evidence comparisons",expect(url,"/api/r163",ctl("register",tasks=comp))["registered"]==3)
            req2=ctl("prioritize",request="r18-next-local-review-batch",objective=OBJECTIVE,budget={"cpu":1,"ram_mb":512,"seconds":45,"max_proposals":3})
            tr2=expect(url,"/api/r163",req2);next_ids=[x["id"] for x in tr2["proposals"]]
            ck("remaining reviews distinct; completed not reselected",next_ids==["player-arm-plan-review","prisma-cache-review"])
            ck("no new dispatch from second triage",app.manager.bridge_jobs==11)
            final=expect(url,"/api/r16");ck("memory retained 10 positive metadata checks and failed CAIN source",final["evidence"]==11 and final["states"]=={"verified":10,"verified_failed":1} and final["model_calls"]==0 and not final["weights_changed"])
            audit=[{"id":x["id"],"state":x["state"],"proof_sha":x["proof_sha"],"receipt_sha":x["receipt"]["receipt_sha"],"checks":x["receipt"]["technical_qa"]["rows"]} for x in by2.values()]
        finally:app.close()
        app2=openapp()
        try:
            url2=app2.web();ck("restart persists Memory without reprocessing",expect(url2,"/api/r16")==final and app2.manager.bridge_jobs==0)
            ck("restart preserves second triage replay",expect(url2,"/api/r163",req2)["idempotent"] and app2.s.check_chain())
        finally:app2.close()
    return {"schema":"bim.r18.actual-published-receipts/1","passed":len(cks),"total":len(cks),"checks":cks,"source_receipts":8,"new_local_reviews":3,"source_checks_passed":40,"source_checks_total":41,"review_checks_passed":12,"review_checks_total":12,"memory_states":final["states"],"first_proposals":chosen,"second_proposals":next_ids,"audit":audit,"source_pins":[{k:v for k,v in d.items() if k!="b64"} for d in rows],"model_calls":0,"weights_changed":False,"project_commands":0,"scope":"actual published candidate metadata, native read-only comparator and local HTTP; source project tests not repeated; no native project homologation, no private DB, no autonomous external execution"}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--pins",required=True);a=p.parse_args();print(json.dumps(run(a.archive,a.pins),ensure_ascii=False,indent=2))
