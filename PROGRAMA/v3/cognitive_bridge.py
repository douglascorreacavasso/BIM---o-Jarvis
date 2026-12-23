"""R10 opt-in bridge to pinned four-factory cognitive sidecar. Synthetic only; no NERAEL import."""
import pathlib,json,sqlite3,uuid,time,threading,importlib.util,sys,urllib.request,math,re
from runtime import canonical,sha,Refused
from manager_hub import require,NATIVE_SHA
CODE_PINS={"cognitive_port.py":"3bf11be2ab0e031c63e84825077565f88a7383b9ab7eaf2ee56333f3e3349e4d","factory_worker.py":"1b57bfe8dbafb82985dc6dd52adce40e8ae3a784b4d1475006f8d89d643ab648","source-pins.json":"8a84348fafc11632f1dc5a2dc3b3ed12a70df71228fc7a37e35fe52b390f0c3c"}
OP="bim.cognitive.synthetic-review.v1"
SYMBOL=re.compile(r"[a-z][a-z0-9_]{0,31}\Z")
def numeric(rows,lo,hi):
    return type(rows) is list and lo<=len(rows)<=hi and all(type(r) is list and len(r)==2 and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=1e6 for x in r) for r in rows) and len({r[0] for r in rows})==len(rows)
def validate_payloads(task):
    """Preflight the whole bounded synthetic vocabulary before any native invocation."""
    for s in task["steps"]:
        p=s["payload"];kind=s["kind"]
        if kind=="rule_check":
            require(set(p)=={"observations"} and type(p["observations"]) is dict and set(p["observations"])=={"sample_ready","limit_ok","error"} and all(x is None or type(x) is bool for x in p["observations"].values()),"Synthetic boolean rule only")
        elif kind=="numeric_formula":require(set(p)=={"samples"} and numeric(p["samples"],12,64),"Synthetic numeric rows only")
        elif kind=="meta_review":require(set(p)=={"fresh"} and numeric(p["fresh"],6,32),"Synthetic held-out numeric rows only")
        elif kind=="procedure_review":
            require(set(p)=={"fixture"} and type(p["fixture"]) is dict,"Recipe fixture only");f=p["fixture"]
            require(set(f)=={"schema","origem","fatos","treino","validacao","atual","objetivo"} and f["schema"]=="receitas.aprendiz.observado/1" and f["origem"]=="artificial","Artificial recipe only")
            facts=f["fatos"];require(type(facts) is list and 2<=len(facts)<=12 and all(type(x) is str and SYMBOL.fullmatch(x) for x in facts) and len(set(facts))==len(facts),"Boolean fact symbols only")
            def state(x):return type(x) is dict and set(x)==set(facts) and all(type(v) is bool for v in x.values())
            require(state(f["atual"]) and type(f["objetivo"]) is list and 1<=len(f["objetivo"])<=len(facts) and all(type(x) is str and x in facts for x in f["objetivo"]),"Synthetic goal only")
            seen=set()
            for key in ("treino","validacao"):
                rows=f[key];require(type(rows) is list and 1<=len(rows)<=256,"Recipe observation bounds")
                for r in rows:
                    require(type(r) is dict and set(r)=={"id","acao","antes","sucesso","depois"} and all(type(r[k]) is str and SYMBOL.fullmatch(r[k]) for k in ("id","acao")) and r["id"] not in seen and state(r["antes"]) and type(r["sucesso"]) is bool and (state(r["depois"]) if r["sucesso"] else r["depois"] is None),"Invalid symbolic observation")
                    seen.add(r["id"])
        else:raise Refused("Specialist not allowed")
class CognitiveBridge:
    def __init__(self,store,aux_root,native_module,measure):
        self.s=store;self.measure=measure;self.root=pathlib.Path(aux_root).resolve();self.lock=threading.RLock();self.pending={};self.bridge_calls=0;self.verify_code()
        spec=importlib.util.spec_from_file_location("bim_cognitive_pinned_port",self.root/"cognitive_port.py");self.mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=self.mod;spec.loader.exec_module(self.mod)
        self.mod.verify_pins()
        with self.s.db() as d:
            d.execute("CREATE TABLE IF NOT EXISTS cognitive_bridge_meta(id INTEGER PRIMARY KEY CHECK(id=1),folder TEXT,root_sha TEXT)")
            d.execute("CREATE TABLE IF NOT EXISTS cognitive_bridge_jobs(id TEXT PRIMARY KEY,digest TEXT,state TEXT,ticket TEXT,receipt TEXT)")
            r=d.execute("SELECT folder,root_sha FROM cognitive_bridge_meta").fetchone();root_sha=sha(str(self.root))
            if r:require(r[1]==root_sha,"Sidecar root changed");folder=self.root/r[0];resume=True
            else:
                folder=self.root/("qa-"+uuid.uuid4().hex[:10]);resume=False
                d.execute("INSERT INTO cognitive_bridge_meta VALUES(1,?,?)",(folder.name,root_sha))
            pending=d.execute("SELECT id FROM cognitive_bridge_jobs WHERE state IN ('queued','dispatching')").fetchall()
            d.execute("UPDATE cognitive_bridge_jobs SET state='blocked_uncertain' WHERE state IN ('queued','dispatching')")
        self.port=self.mod.CognitivePort(folder,resume=resume)
        for (tid,) in pending:self.s.audit(tid,"cognitive_bridge_interrupted",{"replay":False,"reason":"uncertain stage"})
        p=pathlib.Path(native_module).resolve();require(p.is_file() and sha(p.read_bytes())==NATIVE_SHA,"Native API pin invalid")
        ns=importlib.util.spec_from_file_location("bim_cognitive_bridge_api",p);n=importlib.util.module_from_spec(ns);sys.modules[ns.name]=n;ns.loader.exec_module(n)
        def run(inp,ctx):
            task=self.pending.get(inp["id"]);require(task is not None and sha(canonical(task))==inp["digest"] and not ctx.cancel.is_set(),"Cognitive task not staged")
            self.verify_code();self.mod.verify_pins()
            return self.port.run(task)
        op=n.Operation(OP,"Synthetic four-factory bounded candidate review",n.object_schema({"id":{"type":"string"},"digest":{"type":"string"}}),run,True,"isolated synthetic sidecar only; no external action")
        self.api=n.LocalServer(0,operations=[op],scope=[OP]);self.thread=threading.Thread(target=self.api.serve_forever,daemon=True);self.thread.start()
    def verify_code(self):
        for filename,h in CODE_PINS.items():
            p=self.root/filename;require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h,"Sidecar source pin mismatch: "+filename)
    def req(self,path,data=None):
        r=urllib.request.Request("http://127.0.0.1:"+str(self.api.server_port)+path,data=canonical(data).encode() if data is not None else None,headers={"Content-Type":"application/json","Authorization":"Bearer "+self.api.token})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=5) as response:return json.loads(response.read(262144))
    def verify_receipt(self,r,digest):
        require(type(r) is dict and r.get("task_sha")==digest and r.get("schema")=="bim.cognitive.receipt/1" and r.get("receipt_sha")==sha(canonical({k:v for k,v in r.items() if k!="receipt_sha"})) and r.get("model_tokens")==0 and r.get("external_actions") is False and r.get("promoted") is False,"Invalid sidecar receipt")
        contributions=r.get("contributions")
        require(type(contributions) is list and 1<=len(contributions)<=4 and type(r.get("native_invocations")) is int and 0<=r["native_invocations"]<=len(contributions),"Contribution bounds")
        require(all(type(c) is dict and c.get("status") in ("candidate","blocked","abstain","error","skipped_dependency") for c in contributions),"Contribution status invalid")
        require(r.get("state")==("candidate_review_only" if all(c["status"]=="candidate" for c in contributions) else "partial_or_abstain"),"Partial receipt cannot claim full candidate")
        for c in contributions:
            require(c["proof_sha"]==sha(canonical({k:v for k,v in c.items() if k!="proof_sha"})) and c["model_tokens"]==0 and c["external_actions"] is False and c["promoted"] is False,"Contribution pin/scope invalid")
    def run(self,task,confirmed):
        require(confirmed is True,"Explicit synthetic review consent required")
        self.mod.validate(task);validate_payloads(task);tid=task["task_id"];digest=sha(canonical(task))
        with self.lock:
            with self.s.db() as d:
                old=d.execute("SELECT digest,state,ticket,receipt FROM cognitive_bridge_jobs WHERE id=?",(tid,)).fetchone()
                if old:
                    require(old[0]==digest,"Cognitive task ID conflict")
                    if old[3]:
                        saved=json.loads(old[3]);self.verify_receipt(saved,digest);return {"idempotent":True,"ticket_id":old[2],"receipt":saved,"new_native_invocations":0,"task_actions":0}
                    raise Refused("Interrupted/uncertain cognitive task; no replay")
                require(d.execute("SELECT COUNT(*) FROM cognitive_bridge_jobs").fetchone()[0]<24,"Cognitive task limit")
            m=self.measure();require(type(m.get("ram_available_mb")) is int and m["ram_available_mb"]>=6144 and type(m.get("ts")) in (int,float) and abs(time.time()-m["ts"])<=10,"RAM floor/stale telemetry")
            self.verify_code();self.mod.verify_pins()
            with self.s.db() as d:d.execute("INSERT INTO cognitive_bridge_jobs VALUES(?,?,'queued',NULL,NULL)",(tid,digest))
            self.s.audit(tid,"cognitive_bridge_queued",{"task_sha":digest,"synthetic_only":True,"resource_ram_mib":m["ram_available_mb"]})
            self.pending[tid]=task;ticket=None
            try:
                q=self.req("/api/jobs",{"operation":OP,"input":{"id":tid,"digest":digest}});ticket=q["id"];self.bridge_calls+=1
                with self.s.db() as d:d.execute("UPDATE cognitive_bridge_jobs SET state='dispatching',ticket=? WHERE id=?",(ticket,tid))
                deadline=time.monotonic()+85
                while time.monotonic()<deadline:
                    j=self.req("/api/jobs/"+ticket)
                    if j["status"] not in ("queued","running"):break
                    time.sleep(.05)
                require(j["status"]=="completed","Cognitive native stage failed/timeout")
                out=j["result"];r=out["receipt"];self.verify_receipt(r,digest)
                ev=[x["event"] for x in self.req("/api/events")["events"] if x.get("job_id")==ticket];require(ev==["queued","running","completed"],"Native lifecycle missing")
                require(out["replayed"] is False,"Unexpected sidecar replay")
                with self.s.db() as d:d.execute("UPDATE cognitive_bridge_jobs SET state='receipt_persisted',receipt=? WHERE id=?",(canonical(r),tid))
                self.s.audit(tid,"cognitive_bridge_receipt",{"ticket":ticket,"receipt_sha":r["receipt_sha"],"native_invocations":out["native_invocations_this_call"],"promoted":False,"api_events":ev,"model_tokens":0})
                self.s.put_checkpoint("cognitive:"+tid,{"state":r["state"],"next":"human review","receipt_sha":r["receipt_sha"]})
                return {"idempotent":False,"ticket_id":ticket,"receipt":r,"new_native_invocations":out["native_invocations_this_call"],"api_events":ev,"task_actions":0}
            except Exception as e:
                with self.s.db() as d:d.execute("UPDATE cognitive_bridge_jobs SET state='blocked_uncertain' WHERE id=? AND receipt IS NULL",(tid,))
                self.s.audit(tid,"cognitive_bridge_blocked",{"error_type":type(e).__name__,"replay":False});raise Refused("Cognitive task blocked; no automatic replay") from e
            finally:self.pending.pop(tid,None)
    def feedback(self,event,tid,formula,meta,confirmed):
        require(confirmed is True,"Explicit feedback consent required")
        with self.lock:
            self.verify_code()
            with self.s.db() as d:r=d.execute("SELECT state FROM cognitive_bridge_jobs WHERE id=?",(tid,)).fetchone()
            require(r and r[0]=="receipt_persisted","Verified native sidecar receipt required")
            out=self.port.feedback(event,tid,formula,meta)
            if not out["replayed"]:self.s.audit(tid,"cognitive_feedback_quarantine",{"event_id":event,"formula_step":formula,"meta_step":meta,"outcome":out["outcome"],"promoted":False,"weights_changed":False})
            return {**out,"weights_changed":False,"task_actions":0}
    def status(self):
        with self.lock,self.s.db() as d:
            rows=[{"id":x[0],"digest":x[1],"state":x[2],"ticket":x[3],"receipt":json.loads(x[4]) if x[4] else None} for x in d.execute("SELECT * FROM cognitive_bridge_jobs ORDER BY id")]
            feedback=[{"id":x[0],"task_id":x[1],"source_step":x[2],"proof_step":x[3],"proof_sha":x[4],"outcome":x[5]} for x in self.port.db.execute("SELECT id,task_id,source_step,proof_step,proof_sha,outcome FROM feedback ORDER BY id")]
        return {"tasks":rows,"feedback":feedback,"bridge_calls_this_session":self.bridge_calls,"model_tokens":0,"external_actions":False,"promoted":False,"scope":"synthetic fixture only; NERAEL design inspiration, not restored brain"}
    def close(self):
        self.api.shutdown();self.api.server_close();self.thread.join(3);self.port.close()
