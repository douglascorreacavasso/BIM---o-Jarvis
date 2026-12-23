"""R8 bounded mini zipapp pool, two pinned local New API slots, no arbitrary code."""
import base64,json,pathlib,time,threading,importlib.util,sys,urllib.request,subprocess,os,re
from runtime import sha,canonical,Refused
from manager_hub import NATIVE_SHA,require,HEX
from mini_artifact import build_bytes,validate_input,OPS
BUILD="bim.mini.build.v1";RUN="bim.mini.run.v1"
TERMINAL={"verified","blocked","cancelled"}
class MiniPool:
    def __init__(self,store,native_module,measure,auto_resume=False):
        self.s=store;self.measure=measure;self.root=store.root/"mini-artifacts";self.root.mkdir(exist_ok=True);require(not self.root.is_symlink(),"Unsafe mini root")
        self.lock=threading.RLock();self.stop=threading.Event();self.wake=threading.Event();self.slots=[];self.workers=[];self.api_threads=[];self.launch_gates={}
        p=pathlib.Path(native_module).resolve();require(p.is_file() and sha(p.read_bytes())==NATIVE_SHA,"Native API pin mismatch")
        spec=importlib.util.spec_from_file_location("bim_mini_pinned_api",p);mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
        with self.s.db() as d:
            d.execute("PRAGMA secure_delete=ON")
            d.execute("CREATE TABLE IF NOT EXISTS mini_batch(id INTEGER PRIMARY KEY CHECK(id=1),mode TEXT,starts INTEGER)")
            d.execute("INSERT OR IGNORE INTO mini_batch VALUES(1,'idle',0)")
            d.execute("CREATE TABLE IF NOT EXISTS mini_jobs(id TEXT PRIMARY KEY,operation TEXT,input_sha TEXT,input BLOB,priority INTEGER,ordinal INTEGER,depends TEXT,state TEXT,build_receipt TEXT,run_receipt TEXT,reason TEXT)")
            d.execute("CREATE TABLE IF NOT EXISTS mini_trace(seq INTEGER PRIMARY KEY AUTOINCREMENT,ts REAL,kind TEXT,id TEXT,detail TEXT)")
            d.execute("CREATE TRIGGER IF NOT EXISTS mini_trace_no_update BEFORE UPDATE ON mini_trace BEGIN SELECT RAISE(ABORT,'append-only mini trace'); END")
            d.execute("CREATE TRIGGER IF NOT EXISTS mini_trace_no_delete BEFORE DELETE ON mini_trace BEGIN SELECT RAISE(ABORT,'append-only mini trace'); END")
            for (jid,) in d.execute("SELECT id FROM mini_jobs WHERE state IN ('building','running')").fetchall():
                self.finish(d,jid,"blocked","Interrupted native stage; no automatic replay")
            mode=d.execute("SELECT mode FROM mini_batch").fetchone()[0]
            if mode=="running":
                d.execute("UPDATE mini_batch SET mode=?",("running" if auto_resume else "paused",));self.trace(d,"restart",None,{"auto_resume":auto_resume})
        for i in range(2):
            def build(inp,ctx,slot=i):return self.build(inp["job_id"],ctx,slot)
            def run(inp,ctx,slot=i):return self.execute(inp["job_id"],ctx,slot)
            ops=[mod.Operation(BUILD,"Build deterministic authorized mini zipapp",mod.object_schema({"job_id":{"type":"string"}}),build,True,"candidate artifact workspace only"),mod.Operation(RUN,"Execute pinned mini zipapp and verify output",mod.object_schema({"job_id":{"type":"string"}}),run,True,"candidate artifact workspace only")]
            api=mod.LocalServer(0,operations=ops,scope=[BUILD,RUN]);t=threading.Thread(target=api.serve_forever,daemon=True);t.start()
            self.slots.append(api);self.api_threads.append(t)
        for i in range(2):
            t=threading.Thread(target=self.worker,args=(i,),daemon=True);t.start();self.workers.append(t)
    def trace(self,d,kind,jid,detail={}):d.execute("INSERT INTO mini_trace(ts,kind,id,detail) VALUES(?,?,?,?)",(time.time(),kind,jid,canonical(detail)))
    def finish(self,d,jid,state,reason):
        d.execute("PRAGMA secure_delete=ON");d.execute("UPDATE mini_jobs SET state=?,reason=?,input=NULL WHERE id=?",(state,reason,jid));self.trace(d,"terminal",jid,{"state":state,"reason":reason})
    def add(self,items,confirmed):
        require(confirmed is True and type(items) is list and 1<=len(items)<=8,"Confirm 1-8 authorized mini jobs")
        ready=[]
        for x in items:
            require(type(x) is dict and set(x)=={"operation","input_b64","input_sha256","priority","depends_on"} and x["operation"] in OPS and type(x["priority"]) is int and 0<=x["priority"]<=100,"Mini job schema")
            require(type(x["input_b64"]) is str and len(x["input_b64"])<=240000 and type(x["input_sha256"]) is str and HEX.fullmatch(x["input_sha256"]),"Input hash schema")
            raw=base64.b64decode(x["input_b64"],validate=True);require(sha(raw)==x["input_sha256"],"Input hash mismatch")
            validate_input(x["operation"],raw);jid=sha(canonical({"operation":x["operation"],"input_sha256":sha(raw)}))
            deps=x["depends_on"];require(type(deps) is list and len(deps)<=8 and all(type(y) is str and HEX.fullmatch(y) for y in deps) and len(set(deps))==len(deps),"Invalid dependencies")
            ready.append((jid,x["operation"],sha(raw),raw,x["priority"],deps))
        with self.lock,self.s.db() as d:
            d.execute("BEGIN IMMEDIATE");known={x[0]:json.loads(x[1]) for x in d.execute("SELECT id,depends FROM mini_jobs")};new=[]
            for jid,op,h,raw,pri,deps in ready:
                if jid in known:require(known[jid]==deps,"Conflicting duplicate dependencies");continue
                known[jid]=deps;new.append((jid,op,h,raw,pri,deps))
            require(len(known)<=24 and sum(len(x[3]) for x in new)<=1000000,"Mini queue limit")
            visited=set()
            def visit(k,seen):
                require(k in known and k not in seen,"Missing dependency or cycle")
                if k in visited:return
                for dep in known[k]:visit(dep,seen|{k})
                visited.add(k)
            for k in known:visit(k,set())
            n=d.execute("SELECT COALESCE(MAX(ordinal),0) FROM mini_jobs").fetchone()[0]
            if new:d.execute("UPDATE mini_batch SET mode='idle' WHERE mode='complete'")
            for jid,op,h,raw,pri,deps in new:
                n+=1;d.execute("INSERT INTO mini_jobs VALUES(?,?,?,?,?,?,?,'queued',NULL,NULL,'')",(jid,op,h,raw,pri,n,canonical(deps)));self.trace(d,"added",jid,{"operation":op,"input_sha256":h,"consent":True})
        self.wake.set();return self.status()
    def control(self,action,confirmed,jid=None,priority=None):
        require(confirmed is True,"Confirmation required")
        with self.lock,self.s.db() as d:
            mode=d.execute("SELECT mode FROM mini_batch").fetchone()[0]
            if action=="start":
                require(mode=="idle" and d.execute("SELECT 1 FROM mini_jobs WHERE state IN ('queued','run_pending')").fetchone(),"Empty or active queue");d.execute("UPDATE mini_batch SET mode='running',starts=starts+1")
            elif action=="pause":require(mode=="running","Not running");d.execute("UPDATE mini_batch SET mode='paused'")
            elif action=="resume":require(mode=="paused","Not paused");d.execute("UPDATE mini_batch SET mode='running'")
            elif action=="reprioritize":
                require(type(priority) is int and 0<=priority<=100 and d.execute("SELECT 1 FROM mini_jobs WHERE id=? AND state IN ('queued','run_pending')",(jid,)).fetchone(),"Only pending stages reorder");d.execute("UPDATE mini_jobs SET priority=? WHERE id=?",(priority,jid))
            elif action=="cancel":
                require(d.execute("SELECT 1 FROM mini_jobs WHERE id=? AND state IN ('queued','run_pending')",(jid,)).fetchone(),"Only pending stages cancel");self.finish(d,jid,"cancelled","Operator cancelled at stage boundary")
            else:raise Refused("Unknown control")
            self.trace(d,action,jid,{"priority":priority})
        self.wake.set();return self.status()
    def row(self,jid,state):
        require(type(jid) is str and HEX.fullmatch(jid),"Invalid artifact identity")
        with self.s.db() as d:r=d.execute("SELECT operation,input,input_sha,build_receipt,state FROM mini_jobs WHERE id=?",(jid,)).fetchone()
        require(r and r[4]==state and type(r[1]) is bytes and sha(r[1])==r[2],"Stage or digest mismatch")
        return r
    def folder(self,jid):
        require(HEX.fullmatch(jid),"Invalid artifact path")
        p=self.root/jid;require(p.resolve().parent==self.root.resolve(),"Unsafe artifact folder");return p
    def build(self,jid,ctx,slot):
        op,raw,h,_,_=self.row(jid,"building");require(not ctx.cancel.is_set(),"Cancelled")
        data,manifest=build_bytes(op,raw);folder=self.folder(jid);folder.mkdir(exist_ok=False)
        path=folder/"mini.pyz"
        with path.open("xb") as f:f.write(data)
        require(path.read_bytes()==data,"Artifact verify failed")
        r={"stage":"build","id":jid,"slot":slot,"archive_sha256":sha(data),"manifest_sha256":sha(canonical(manifest)),"input_sha256":h,"bytes":len(data),"artifact":"mini.pyz","runtime":"Python zipapp, not native exe","model_calls":0}
        r["receipt_sha"]=sha(canonical(r));return r
    def execute(self,jid,ctx,slot):
        op,raw,h,build_receipt,_=self.row(jid,"running");require(not ctx.cancel.is_set(),"Cancelled")
        folder=self.folder(jid);archive=folder/"mini.pyz";out=folder/"result.json";expected,manifest=build_bytes(op,raw)
        build=json.loads(build_receipt);require(archive.is_file() and not archive.is_symlink() and archive.read_bytes()==expected and sha(expected)==build["archive_sha256"] and not out.exists(),"Artifact changed or prior output exists")
        want=canonical(validate_input(op,raw)).encode()
        # Command and paths are generated only by the trusted candidate, never by input/model.
        import psutil
        ram_before=psutil.virtual_memory().available//1048576
        # Ready peer workers rendezvous immediately before launch; no synthetic delay or work padding.
        with self.lock:gate=self.launch_gates.get(jid)
        if gate is not None:
            try:gate.wait(timeout=2)
            except threading.BrokenBarrierError:pass
            finally:
                with self.lock:self.launch_gates.pop(jid,None)
        start=time.time();wall=time.perf_counter()
        env={k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP") if k in os.environ}
        child=subprocess.Popen([sys.executable,"-I","-B",str(archive)],cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,shell=False,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        rss=[];sample_stop=threading.Event()
        def sample():
            while not sample_stop.is_set():
                try:rss.append(psutil.Process(child.pid).memory_info().rss)
                except (psutil.Error,OSError):break
                sample_stop.wait(.01)
        monitor=threading.Thread(target=sample,daemon=True);monitor.start()
        try:stdout,stderr=child.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            child.kill();child.communicate();raise Refused("Mini child timeout")
        finally:sample_stop.set();monitor.join(1)
        end=time.time();elapsed=time.perf_counter()-wall
        require(child.returncode==0 and len(stdout)<=2048 and len(stderr)<=2048 and not ctx.cancel.is_set(),"Mini child failed")
        r=json.loads(stdout);require(out.is_file() and not out.is_symlink() and out.stat().st_size<=65536 and out.read_bytes()==want and r=={"output_sha256":sha(want),"input_sha256":h} and archive.read_bytes()==expected,"Independent output verification failed")
        proof={"stage":"run","id":jid,"slot":slot,"archive_sha256":sha(expected),"output_sha256":sha(want),"input_sha256":h,"output_bytes":len(want),"output":"result.json","pid":child.pid,"process_start_ts":start,"process_end_ts":end,"elapsed_s":elapsed,"ram_before_mib":ram_before,"ram_after_mib":psutil.virtual_memory().available//1048576,"rss_sample_peak_bytes":max(rss) if rss else None,"exit_code":child.returncode,"result":json.loads(want),"model_calls":0,"runtime_llm_tokens":0,"verified":True}
        proof["receipt_sha"]=sha(canonical(proof));return proof
    def req(self,slot,path,body=None):
        api=self.slots[slot];url="http://127.0.0.1:"+str(api.server_port)+path
        r=urllib.request.Request(url,data=canonical(body).encode() if body is not None else None,headers={"Content-Type":"application/json","Authorization":"Bearer "+api.token})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=5) as response:return json.loads(response.read(262144))
    def dispatch(self,slot,operation,jid):
        q=self.req(slot,"/api/jobs",{"operation":operation,"input":{"job_id":jid}});ticket=q["id"]
        for _ in range(800):
            j=self.req(slot,"/api/jobs/"+ticket)
            if j["status"] not in ("queued","running"):break
            time.sleep(.025)
        require(j["status"]=="completed","Native stage incomplete/rejected")
        result=j["result"];require(result["receipt_sha"]==sha(canonical({k:v for k,v in result.items() if k!="receipt_sha"})),"Invalid native receipt")
        ev=[x["event"] for x in self.req(slot,"/api/events")["events"] if x.get("job_id")==ticket]
        require(ev==["queued","running","completed"],"Native lifecycle incomplete")
        return {**result,"ticket_id":ticket,"api_events":ev}
    def worker(self,slot):
        while not self.stop.is_set():
            try:self.step(slot)
            except Exception:
                with self.lock,self.s.db() as d:d.execute("UPDATE mini_batch SET mode='paused'");self.trace(d,"worker_paused",None,{"slot":slot})
            self.wake.wait(.05);self.wake.clear()
    def step(self,slot):
        with self.lock,self.s.db() as d:
            if d.execute("SELECT mode FROM mini_batch").fetchone()[0]!="running":return
            states=dict(d.execute("SELECT id,state FROM mini_jobs"))
            if states and all(x in TERMINAL for x in states.values()):d.execute("UPDATE mini_batch SET mode='complete'");self.trace(d,"complete",None);return
            selected=None
            for jid,state,deps in d.execute("SELECT id,state,depends FROM mini_jobs WHERE state IN ('queued','run_pending') ORDER BY priority DESC,CASE state WHEN 'queued' THEN 0 ELSE 1 END,ordinal"):
                deps=json.loads(deps)
                if any(states[x] in TERMINAL-{"verified"} for x in deps):self.finish(d,jid,"blocked","Dependency failed");continue
                if all(states[x]=="verified" for x in deps):selected=(jid,state);break
            if not selected:return
            m=self.measure()
            if type(m.get("ram_available_mb")) is not int or m["ram_available_mb"]<6144 or type(m.get("ts")) not in (int,float) or abs(time.time()-m["ts"])>10:
                d.execute("UPDATE mini_batch SET mode='paused'");self.trace(d,"resource_paused",None,{"slot":slot});return
            jid,state=selected
            if state=="run_pending" and jid not in self.launch_gates:
                priority=d.execute("SELECT priority FROM mini_jobs WHERE id=?",(jid,)).fetchone()[0]
                if d.execute("SELECT 1 FROM mini_jobs WHERE state='building' AND priority>=?",(priority,)).fetchone() and not any(v=="running" for v in states.values()):return
                for peer,dp in d.execute("SELECT id,depends FROM mini_jobs WHERE state='run_pending' AND id<>? AND priority=? ORDER BY ordinal",(jid,priority)):
                    if peer not in self.launch_gates and all(states[x]=="verified" for x in json.loads(dp)):
                        gate=threading.Barrier(2);self.launch_gates[jid]=gate;self.launch_gates[peer]=gate
                        self.trace(d,"launch_cohort",jid,{"peer":peer,"max_slots":2});break
            operation=BUILD if state=="queued" else RUN;active="building" if state=="queued" else "running"
            d.execute("UPDATE mini_jobs SET state=? WHERE id=?",(active,jid));self.trace(d,"dispatch",jid,{"slot":slot,"stage":active})
        try:
            receipt=self.dispatch(slot,operation,jid)
            self.s.audit(jid,"mini_native_stage",{"stage":receipt["stage"],"ticket":receipt["ticket_id"],"receipt_sha":receipt["receipt_sha"],"slot":slot})
            with self.lock,self.s.db() as d:
                if operation==BUILD:
                    d.execute("UPDATE mini_jobs SET state='run_pending',build_receipt=? WHERE id=?",(canonical(receipt),jid));self.trace(d,"checkpoint",jid,{"stage":"built","receipt_sha":receipt["receipt_sha"]})
                else:
                    d.execute("UPDATE mini_jobs SET run_receipt=? WHERE id=?",(canonical(receipt),jid));self.finish(d,jid,"verified","Output independently verified")
        except Exception:
            with self.lock,self.s.db() as d:self.finish(d,jid,"blocked","Native stage failed or uncertain; no automatic replay")
        self.wake.set()
    def status(self):
        with self.lock,self.s.db() as d:
            mode,starts=d.execute("SELECT mode,starts FROM mini_batch").fetchone()
            items=[]
            for row in d.execute("SELECT id,operation,input_sha,priority,ordinal,depends,state,build_receipt,run_receipt,reason FROM mini_jobs ORDER BY ordinal"):
                x=dict(zip(("id","operation","input_sha256","priority","ordinal","depends","state","build","run","reason"),row))
                for k in ("depends","build","run"):x[k]=json.loads(x[k]) if x[k] else None
                items.append(x)
            trace=[{"seq":r[0],"ts":r[1],"kind":r[2],"id":r[3],"detail":json.loads(r[4])} for r in d.execute("SELECT * FROM mini_trace ORDER BY seq")]
        return {"mode":mode,"starts":starts,"items":items,"trace":trace,"worker_slots":2,"model_calls":0,"runtime_llm_tokens":0,"artifact_scope":"candidate private stage only","native_exe":False}
    def close(self):
        self.stop.set();self.wake.set()
        for t in self.workers:t.join(25);require(not t.is_alive(),"Mini worker still draining")
        for api,t in zip(self.slots,self.api_threads):api.shutdown();api.server_close();t.join(3)
