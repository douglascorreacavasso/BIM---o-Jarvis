"""R19: native BIM R17 queue and Memory through actual Edge UI; public candidate proof only."""
import argparse,base64,hashlib,json,pathlib,subprocess,sys,tempfile,time,urllib.request,urllib.error,platform,gc
from playwright.sync_api import sync_playwright,expect
PINS={"runtime.py":"edaa2f87c5e4d9e4fdf06670821939f84738c802c3985f4fd2b41240c7fc5fa2","migration.py":"24a9b3788b4135cfb06dff627c31612f6a192e30302d23de972195764babdb0a","manifest.json":"5956686065256db70e0bee415dd23343a1ad3f4350c7c34a0851500560c80123","manager_hub.py":"687422144053b595b376d2faa883625aeb6a6f5e0e1c9b5a38bd834738a46f44","manager_allocation.py":"43db10189715566102294930173ed45b589124351505f0b4b282d25c64bb6519","live_queue.py":"1467ff89796f6ae6231ca0b66c62a23e91e4c0ba2b294b3d44efec6c4b52da37","discussion.py":"17b1278544e810b93dcf5305b4551a59418436354885b944a6989f2aa5d6c4c0","discussion_facts.py":"42c36bd22aee843b074da66fe65b1201deb6fc02bde203e6af1c0e02798f8b71","discussion_relations.py":"d1be7f7c41a2f5bc2a69a13daa2be15733646bd4f59e3dba0de61bf5b29a2c30","experience_r16.py":"04bcce6542a09e8282fb12f8a831c3005a72543275c02d1048d4f4552ef53b93","experience_retrieval.py":"82c079d0bb7495a294a7bbd176725ef4b1eeac11542b53cbd032ecd6e6901df2","planner_r16.py":"21e9548466a53e2b7e4c6a4c89ba2c95120abf1f81f5e16fd8244a55460b9d7e","technical_qa.py":"4c92b6a78e9deac4c21be2b4955688f1726b70d30a02bf33992e85da522606b2","triage_r162.py":"c0e007057f566cfd16b01d5823bec8ecfb7cf6a7542385f094b512af66b71058","index.html":"7357b3ec693258a4c54a2d3fa1f1cb9b38feab1941f8137ab8144a39dd6d2570","v3.css":"03dece7d3911b44580fbf0f18cb145cc8763ddbbb31b55618649c9e1671e1736","server.py":"443c952a7aebd82b2b2c6b6396d4e77ed612e31fbf71403eba5b9b1d80f4f5c1","triage_r163.py":"232292d3c15ed8d51d6d9c9b3f8e23c8915fcb6f000b447b9adedde738f42f84","v3.js":"596902801fb27b22bc819c14808a70330cff210b0821232e70d2e873692cbab3"}
PATHS={"runtime.py":"PROGRAMA/v3/runtime.py","migration.py":"PROGRAMA/v3/migration.py","manifest.json":"PROGRAMA/v3/manifest.json","manager_hub.py":"experiencias/r19-native-edge/source-overlay/manager_hub.py","manager_allocation.py":"PROGRAMA/v3/manager_allocation.py","live_queue.py":"PROGRAMA/v3/live_queue.py","discussion.py":"PROGRAMA/v3/discussion.py","discussion_facts.py":"experiencias/r19-native-edge/source-overlay/discussion_facts.py","discussion_relations.py":"PROGRAMA/v3/discussion_relations.py","experience_r16.py":"experiencias/r19-native-edge/source-overlay/experience_r16.py","experience_retrieval.py":"PROGRAMA/v3/experience_retrieval.py","planner_r16.py":"experiencias/r19-native-edge/source-overlay/planner_r16.py","technical_qa.py":"PROGRAMA/v3/technical_qa.py","triage_r162.py":"experiencias/r16-2-typed-triage/source/PROGRAMA/v3/triage_r162.py","index.html":"PROGRAMA/v3/index.html","v3.css":"PROGRAMA/v3/v3.css","server.py":"experiencias/r16-3-ui-integration/source/PROGRAMA/v3/server.py","triage_r163.py":"experiencias/r17-native-memory-negative-retry/triage_r163.py","v3.js":"experiencias/r16-3-ui-integration/source/PROGRAMA/v3/v3.js"}
ASSETS={"orbital.css":"055aeaa5dbf8d4eb406607867d3642b1e416461465d46df8a79dca8b92afa05d","index.html":"2e5faf2d80d66d3d21e60a660bc8899553ec017969beef6fc06fb56db144cdf3","orbital_webgl.js":"c7f1a30ee3f8f030f459af9c83eac27418ed18634db58dc64c9eca825b28d5f8"}
NATIVE_SHA="01396197a7c1b28fc6eee438e351801aa7aadb8b46b5c62ad596559dca567c60"
H=lambda b:hashlib.sha256(b).hexdigest()
def exact(repo,path):
    return subprocess.check_output(["git","-C",str(repo),"show","HEAD:"+path])
def run(repo,native,out):
    out.mkdir(parents=True,exist_ok=True)
    checks=[]; requests=[]; responses=[]; failed_requests=[]; errors=[]; outside=[]; evidence={}
    def ck(label,ok):
        assert ok,label
        checks.append(label);print("PASS",label,flush=True)
    with tempfile.TemporaryDirectory(prefix="bim-r19-") as tmp:
        root=pathlib.Path(tmp);src=root/"source"/"PROGRAMA"/"v3";src.mkdir(parents=True)
        for name,pin in PINS.items():
            data=exact(repo,PATHS[name]);assert H(data)==pin,(name,H(data),pin)
            (src/name).write_bytes(data)
        orbital=src.parent/"conversa_orbital";orbital.mkdir()
        for name,pin in ASSETS.items():
            data=exact(repo,"PROGRAMA/conversa_orbital/"+name);assert H(data)==pin,(name,H(data),pin)
            (orbital/name).write_bytes(data)
        native_bytes=exact(native,"programa/candidato/server.py")
        assert H(native_bytes)==NATIVE_SHA,H(native_bytes)
        native_path=root/"pinned_new_api.py";native_path.write_bytes(native_bytes)
        ck("source SHA256 pins and native New API exact",len(PINS)==19)
        ck("three original orbital assets pinned byte-for-byte",len(ASSETS)==3)
        sys.path.insert(0,str(src))
        from runtime import canonical,sha,telemetry
        from experience_r16 import Memory
        from manager_hub import ManagerHub
        from server import App
        from triage_r163 import Triage
        class InventoryFixture:
            def inventory(self):return []
        profile=root/"profile";memory_path=root/"memory"/"experience-r16.sqlite"
        def app_open():
            return App(profile,broker=InventoryFixture(),measure=telemetry,manager_native_path=native_path,discussion_enabled=True,r16_memory_path=memory_path,r16_client="r19-edge-client",r163_triage=True)
        def http(base,path,obj=None,code=200):
            headers={} if obj is None else {"Content-Type":"application/json","Origin":base,"X-BIM-UI":"1"}
            q=urllib.request.Request(base+path,data=None if obj is None else canonical(obj).encode(),headers=headers)
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                with opener.open(q,timeout=10) as r:status,value=r.status,json.load(r)
            except urllib.error.HTTPError as r:status,value=r.code,json.load(r)
            assert status==code,(path,status,value)
            return value
        project="r19-new-gui-world"
        def event(eid,seq,prev,raw,kind,claims,priority):
            e={"schema":"bim.manager.event.v2","project_id":project,"event_id":eid,"sequence":seq,"previous_event":prev,"kind":kind,"proof_sha256":sha(raw),"claims":claims,"relations":[],"operator_context":"R19 new authorial synthetic GUI evidence; read-only"}
            return {"event":e,"proof_b64":base64.b64encode(raw).decode(),"priority":priority,"depends_on":[]}
        doc={"source_sha256":sha("r19-source-017"),"learning":False,"sample_count":17}
        src_id="r19-source";negative_id="r19-negative";positive_id="r19-positive"
        source=event(src_id,1,None,canonical(doc).encode(),"json_counts",{k:{"path":[k],"expected":v} for k,v in doc.items()},99)
        def qa(eid,seq,prev,value,expected,priority):
            b=canonical({"number":value}).encode()
            raw=canonical({"schema":"bim.technical-qa.bundle.v1","documents":[{"id":"fixture","kind":"json","sha256":sha(b),"git_blob":None,"bytes_b64":base64.b64encode(b).decode()}],"checks":[{"id":"new_gui_value","kind":"json_eq","doc":"fixture","path":["number"],"expected":expected}]}).encode()
            return event(eid,seq,prev,raw,"technical_qa",{"total":{"path":["derived","checks_total"],"expected":1},"pass_count":{"path":["derived","checks_passed"],"expected":int(value==expected)}},priority)
        items=[source,qa(negative_id,2,src_id,73,71,90),qa(positive_id,3,negative_id,89,89,80)]
        def ref(e):return {"event":e["id"],"receipt":e["receipt"]["receipt_sha"]}
        def task(i,obj,src,priority=50,status="pending",completion=None,depends=None,action="test_synthetic",allow=True,title=None):
            return {"id":i,"revision":1,"project":project,"objective_key":obj,"title":title or "R19 browser fixture "+i,"action":action,"risk":"low","data_scope":"synthetic","authorization":{"state":"granted_local" if allow else "denied","grant_ref":sha("grant:"+i) if allow else None,"scope":action if allow else None},"priority":priority,"priority_ref":sha("priority:"+i) if priority else None,"status":status,"depends_on":depends or [],"limits":{"cpu":1,"ram_mb":128,"seconds":15,"gpu":False,"network":False},"evidence":src,"completion":completion}
        def why(r,i):
            z=next((x for x in r["excluded"] if x["id"]==i),None)
            return z["reasons"] if z else []
        def no_effects(r):
            return not any(r[k] for k in ("dispatch_executed","commands_executed","external_actions","training","weights_changed")) and r["model_calls"]==0
        def attach_page(browser,base):
            context=browser.new_context(viewport={"width":1366,"height":900},service_workers="block")
            def protect(route):
                if route.request.url.startswith(base+"/"):route.continue_()
                else:outside.append(route.request.url);route.abort()
            context.route("**/*",protect)
            page=context.new_page()
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:requests.append({"method":r.method,"path":r.url.split(base,1)[-1] if r.url.startswith(base+"/") else "outside"}))
            page.on("response",lambda r:responses.append({"path":r.url.split(base,1)[-1] if r.url.startswith(base+"/") else "outside","status":r.status}))
            page.on("requestfailed",lambda r:failed_requests.append(r.url.split(base,1)[-1] if r.url.startswith(base+"/") else "outside"))
            page.goto(base+"/");expect(page.locator("#ollamaHealth")).to_contain_text("0 modelos")
            ck("original orbital CSS loaded and computed grid/dark background: "+("initial" if len([x for x in responses if x["path"]=="/"])==1 else "restart"),any(x["path"]=="/orbital.css" and x["status"]==200 for x in responses) and page.locator("#app").evaluate("(e)=>getComputedStyle(e).display")=="grid" and page.locator("body").evaluate("(e)=>getComputedStyle(e).backgroundColor")=="rgb(17, 23, 31)")
            return context,page
        def nav(page,name):
            page.locator('[data-nav="'+name+'"]').click()
            expect(page.locator("#r163Panel")).to_be_visible()
            expect(page.locator("#r163Status")).to_contain_text('"tasks"')
        def send(page,button,expected):
            with page.expect_response(lambda r:r.url.endswith("/api/r163") and r.request.method=="POST") as ev:
                page.locator("#"+button).click()
            resp=ev.value;assert resp.status==expected,(resp.status,resp.text())
            payload=resp.json()
            if expected==200:
                expect(page.locator("#r163Result")).to_contain_text('"'+("registered" if button=="r163Register" else "proposals")+'"')
                # Compare entire actual result text, not a stubbed DOM or just captured HTTP.
                page.wait_for_function("(v)=>{try{return JSON.stringify(JSON.parse(document.querySelector('#r163Result').textContent))===JSON.stringify(v)}catch(e){return false}}",arg=payload)
            else:expect(page.locator("#r163Result")).to_contain_text(payload["error"])
            return payload
        app=app_open()
        try:
            ck("actual Memory Hub and Triage constructor",isinstance(app.r16,Memory) and isinstance(app.manager,ManagerHub) and isinstance(app.r163,Triage) and app.discussion is not None)
            base=app.web()
            measured=telemetry();evidence["ram_available_mb_at_seed"]=measured["ram_available_mb"]
            ck("actual RAM meets native floor without override",measured["ram_available_mb"]>=6144)
            # Separate explicit local setup; only this read-only stream generates the fixture receipts.
            http(base,"/api/manager/queue",{"action":"add","confirmed":True,"items":items})
            ck("receipt setup not dispatched before explicit start",app.manager.bridge_jobs==0)
            http(base,"/api/manager/queue",{"action":"start","confirmed":True})
            deadline=time.monotonic()+65
            while time.monotonic()<deadline:
                q=http(base,"/api/manager/queue")
                if q["mode"]=="complete":break
                time.sleep(.15)
            ck("native synthetic receipt setup completed",q["mode"]=="complete" and len(q["items"])==3 and app.manager.bridge_jobs==3 and q["raw_proofs_pending"]==0)
            by={x["id"]:x for x in http(base,"/api/manager/status")["events"]};s=ref(by[src_id]);n=ref(by[negative_id]);p=ref(by[positive_id])
            ck("native Memory negative is not success",http(base,"/api/r16")["states"]=={"verified":2,"verified_failed":1} and all(not x["receipt"]["model_executed"] and not x["receipt"]["commands_executed"] and x["receipt"]["read_only"] for x in by.values()))
            tasks=[task("failed","failed-objective",s,0,"completed",n),task("retry","failed-objective",s,95,title="<img src=x onerror=alert(1)>"),task("successful","successful-objective",s,0,"completed",p),task("duplicate-success","successful-objective",s,100),task("failed-dependent","blocked-dep",s,100,depends=["failed"]),task("positive-dependent","positive-dep",s,20,depends=["successful"]),task("inspect-negative","inspect-negative",n,40,action="inspect_receipt"),task("denied-retry","failed-objective",s,100,allow=False)]
            ck("native registry initially empty",http(base,"/api/r163")["tasks"]==0)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(channel="msedge",headless=True)
                evidence["browser_version"]=browser.version
                context,page=attach_page(browser,base)
                nav(page,"ferramentas")
                ck("tools native panel visible and consent default off",page.locator("#r163Register").is_disabled() and page.locator("#r163Prioritize").is_disabled() and not page.locator("#r163Consent").is_checked() and "somente proposta" in page.locator("#r163Panel h3").inner_text())
                page.locator("#r163File").set_input_files({"name":"r19-synthetic.json","mimeType":"application/json","buffer":json.dumps(tasks).encode()})
                ck("file attach alone cannot authorize",page.locator("#r163Register").is_disabled() and not [x for x in requests if x["method"]=="POST"])
                page.locator("#r163Consent").check()
                page.locator("#r163Request").fill("r19-gui-one")
                page.locator("#r163-max_proposals").fill("1")
                r=send(page,"r163Register",200)
                ck("browser registered all newly typed tasks",r["registered"]==len(tasks) and http(base,"/api/r163")["tasks"]==len(tasks))
                r=send(page,"r163Prioritize",200)
                ck("R17 retry selected explicitly after failed receipt",len(r["proposals"])==1 and r["proposals"][0]["id"]=="retry")
                ck("negative dependency and already-successful duplicate blocked", "dependency_not_completed:failed" in why(r,"failed-dependent") and "already_completed:successful" in why(r,"duplicate-success"))
                ck("negative diagnostic and positive dependency remain eligible",why(r,"inspect-negative")==["not_in_optimal_priority_batch"] and why(r,"positive-dependent")==["not_in_optimal_priority_batch"])
                ck("denied retry excluded","no_exact_local_authorization" in why(r,"denied-retry"))
                ck("proposal only and no extra native jobs",no_effects(r) and app.manager.bridge_jobs==3 and http(base,"/api/manager/queue")["mode"]=="complete")
                ck("untrusted title rendered as text",page.locator("#r163Result img").count()==0 and "<img src=x onerror=alert(1)>" in page.locator("#r163Result").inner_text())
                page.screenshot(path=str(out/"01-tools-result.png"),full_page=True)
                retry=send(page,"r163Prioritize",200)
                ck("browser exact replay idempotent",retry["idempotent"] and retry["proposals"]==r["proposals"] and app.manager.bridge_jobs==3)
                page.locator("#r163-seconds").fill("59")
                conflict=send(page,"r163Prioritize",409)
                ck("browser conflicting budget displays refusal",bool(conflict["error"]) and app.manager.bridge_jobs==3)
                page.locator("#r163Consent").uncheck()
                ck("revocation disables both actions",page.locator("#r163Register").is_disabled() and page.locator("#r163Prioritize").is_disabled())
                nav(page,"manager")
                ck("same native panel in manager after navigation defaults to no consent",page.locator("#r163Register").is_disabled() and page.locator("#r163Prioritize").is_disabled() and not page.locator("#r163Consent").is_checked())
                page.locator("#r163Request").fill("r19-gui-one");page.locator("#r163-max_proposals").fill("1");page.locator("#r163Consent").check()
                mgr=send(page,"r163Prioritize",200)
                ck("manager panel sees same persisted decision",mgr["idempotent"] and mgr["proposals"]==r["proposals"])
                page.screenshot(path=str(out/"02-manager-result.png"),full_page=True)
                ck("no browser dispatch endpoint or external request",all(x["path"]=="/api/r163" for x in requests if x["method"]=="POST") and not outside and app.manager.bridge_jobs==3)
                context.close()
                ck("native auditable chain and no weight update",app.s.check_chain() and not http(base,"/api/r16")["weights_changed"] and http(base,"/api/r16")["model_calls"]==0)
                before=http(base,"/api/r16")
                app.close();app=None;gc.collect()
                app2=app_open()
                try:
                    base2=app2.web()
                    ctx,page=attach_page(browser,base2);nav(page,"ferramentas")
                    page.locator("#r163Request").fill("r19-gui-one");page.locator("#r163-max_proposals").fill("1");page.locator("#r163Consent").check()
                    after=send(page,"r163Prioritize",200)
                    ck("actual browser replay persists after native App restart",after["idempotent"] and after["proposals"]==r["proposals"] and app2.manager.bridge_jobs==0 and http(base2,"/api/r16")==before)
                    ck("no external/browser error after restart",not outside and not errors and not failed_requests and all(x["path"]=="/api/r163" for x in requests if x["method"]=="POST") and app2.s.check_chain())
                    ck("all browser assets and HTTP responses succeeded except one explicit conflict",sum(x["status"]==409 and x["path"]=="/api/r163" for x in responses)==1 and all(x["status"]==200 or (x["status"]==409 and x["path"]=="/api/r163") for x in responses))
                    page.screenshot(path=str(out/"03-restarted-result.png"),full_page=True)
                    ctx.close()
                finally:app2.close()
                browser.close()
            evidence.update({"native_receipts":3,"memory_states":before["states"],"selected":[x["id"] for x in r["proposals"]],"initial_bridge_jobs":3,"restart_bridge_jobs":0,"external_requests":outside,"page_errors":errors,"browser_requests":requests,"browser_responses":responses,"failed_requests":failed_requests,"browser_posts":sum(x["method"]=="POST" for x in requests)})
        finally:
            if app is not None:app.close()
            gc.collect()
    result={"schema":"bim.r19.native-edge-proof/1","platform":platform.platform(),"python":platform.python_version(),"source_pins":PINS,"original_orbital_pins":ASSETS,"native_api_sha256":NATIVE_SHA,"checks":checks,"passed":len(checks),"total":len(checks),**evidence,"dispatch":False,"model_calls":0,"weights_changed":False,"scope":"actual R17 native App/Memory/ManagerHub + R16.3.1 browser panel; 3 authorial synthetic seed receipts executed under explicit local setup; no project work, outside dispatch or installation"}
    (out/"proof-r19.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",required=True,type=pathlib.Path);p.add_argument("--native",required=True,type=pathlib.Path);p.add_argument("--out",required=True,type=pathlib.Path);a=p.parse_args()
    run(a.repo,a.native,a.out)
