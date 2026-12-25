"""Explicit manager event inbox. No model calls, directory scanning, shell or automatic actions."""
import json,base64,hashlib,threading,time,re,sqlite3,importlib.util,sys,urllib.request,urllib.error,pathlib,uuid
from runtime import Store,Refused,canonical,sha
NATIVE_SHA="01396197a7c1b28fc6eee438e351801aa7aadb8b46b5c62ad596559dca567c60"
OP="bim.manager.verify-event.v2"
ID=re.compile(r"^[a-z0-9][a-z0-9._:-]{1,79}$")
KEY=re.compile(r"^[A-Za-z0-9_:-]{1,80}$")
HEX=re.compile(r"^[0-9a-f]{64}$")
KINDS={"boolean_checks","json_counts","manager_receipt","technical_qa","mesa_public_aggregate"}
MAX_EVIDENCE=262144
def require(v,msg):
    if not v:raise Refused(msg)
def pointer(obj,path):
    require(isinstance(path,list) and 1<=len(path)<=8 and all(isinstance(k,str) and KEY.fullmatch(k) for k in path),"Invalid field path")
    for key in path:
        require(type(obj) is dict and key in obj,"Evidence field missing")
        obj=obj[key]
    require(type(obj) in (int,bool,str) and (not isinstance(obj,str) or len(obj)<=160),"Unsupported evidence value")
    return obj
def normalize(e):
    fields={"schema","project_id","event_id","sequence","previous_event","kind","proof_sha256","claims","relations","operator_context"}
    require(type(e) is dict and set(e)==fields and e["schema"]=="bim.manager.event.v2","Invalid event envelope")
    for k in ("project_id","event_id"):require(isinstance(e[k],str) and ID.fullmatch(e[k]),"Invalid project/event identifier")
    require(type(e["sequence"]) is int and 1<=e["sequence"]<=10000,"Invalid sequence")
    require(e["previous_event"] is None or isinstance(e["previous_event"],str) and ID.fullmatch(e["previous_event"]),"Invalid previous event")
    require(e["kind"] in KINDS and isinstance(e["proof_sha256"],str) and HEX.fullmatch(e["proof_sha256"]),"Invalid proof type/hash")
    require(isinstance(e["operator_context"],str) and 1<=len(e["operator_context"])<=500 and not any(ord(c)<32 for c in e["operator_context"]),"Invalid operator context")
    claims=e["claims"];relations=e["relations"]
    require(type(claims) is dict and 1<=len(claims)<=32 and all(isinstance(k,str) and KEY.fullmatch(k) for k in claims),"Invalid claims")
    for k,v in claims.items():
        require(type(v) is dict and set(v)=={"path","expected"} and type(v["expected"]) in (int,bool,str),"Invalid claim")
        require(not isinstance(v["expected"],str) or len(v["expected"])<=160,"Claim too long")
        require(isinstance(v["path"],list) and 1<=len(v["path"])<=8 and all(isinstance(x,str) and KEY.fullmatch(x) for x in v["path"]),"Invalid claim path")
    require(type(relations) is list and len(relations)<=12,"Invalid relations")
    for r in relations:
        require(type(r) is dict and set(r)=={"sum","equals"} and isinstance(r["sum"],list) and 2<=len(r["sum"])<=5 and all(isinstance(x,str) and x in claims for x in r["sum"]) and isinstance(r["equals"],str) and r["equals"] in claims,"Invalid numeric relation")
    return e
def verified_result(e,raw):
    require(type(raw) is bytes and 1<=len(raw)<=MAX_EVIDENCE and sha(raw)==e["proof_sha256"],"Evidence SHA or size mismatch")
    try:obj=json.loads(raw)
    except (UnicodeDecodeError,ValueError) as x:raise Refused("Evidence JSON invalid") from x
    require(type(obj) is dict,"Evidence must be a JSON object")
    derived={};prior=None;technical=None;mesa=None
    if e["kind"]=="boolean_checks":
        flags={k:v for k,v in obj.items() if type(v) is bool}
        require(1<=len(flags)<=200 and set(obj)==set(flags)|{"errors","blocked"} and type(obj.get("errors")) is int and type(obj.get("blocked")) is int,"Boolean evidence contract invalid")
        derived={"checks_total":len(flags),"checks_passed":sum(flags.values()),"errors":obj["errors"],"blocked":obj["blocked"]}
        source={"derived":derived}
    elif e["kind"]=="technical_qa":
        from technical_qa import check_bundle
        t=check_bundle(raw);source={"derived":t["derived"]};technical={"total":t["derived"]["checks_total"],"passed":t["derived"]["checks_passed"],"rows":t["rows"],"documents":t["documents"]}
    elif e["kind"]=="mesa_public_aggregate":
        from mesa_queue_review import review
        mesa=review(raw);source={"derived":mesa["derived"]}
    elif e["kind"]=="manager_receipt":
        st=obj.get("status");t=st.get("ticket") if isinstance(st,dict) else None
        require(type(t) is dict and t.get("status")=="completed" and isinstance(t.get("job_id"),str) and ID.fullmatch(t["job_id"]),"Completed prior ticket absent")
        result=t.get("result");require(type(result) is dict and isinstance(result.get("receipt_sha"),str) and HEX.fullmatch(result["receipt_sha"]),"Prior receipt invalid")
        require(sha(canonical({k:v for k,v in result.items() if k!="receipt_sha"}))==result["receipt_sha"],"Prior receipt digest invalid")
        require(st.get("project_complete") is False and result.get("complete") is False and result.get("read_only") is True,"Prior manager scope not safe")
        prior={"job_id":t["job_id"],"receipt_sha":result["receipt_sha"],"model_attempts":st.get("model_attempts"),"no_reapply":True}
        require(type(prior["model_attempts"]) is int and 0<=prior["model_attempts"]<=1,"Invalid model attempt record")
        source=obj
    else:source=obj
    facts={};claim_failures=[]
    for name,c in e["claims"].items():
        value=pointer(source,c["path"]);ok=type(value) is type(c["expected"]) and value==c["expected"]
        if not ok and technical is not None:claim_failures.append(name);continue
        require(ok,"Claim mismatch: "+name);facts[name]=value
    for r in e["relations"]:
        if not all(x in facts for x in [*r["sum"],r["equals"]]) and technical is not None:claim_failures.append("numeric relation missing");continue
        values=[facts[x] for x in r["sum"]];target=facts[r["equals"]]
        ok=type(target) is int and all(type(x) is int for x in values) and sum(values)==target
        if not ok and technical is not None:claim_failures.append("numeric relation mismatch");continue
        require(ok,"Numeric relation mismatch")
    result={"facts":facts,"prior":prior,"evidence_sha":e["proof_sha256"],"read_only":True,"model_executed":False,"commands_executed":False}
    if technical is not None:
        result["technical_qa"]=technical
        if technical["passed"]!=technical["total"] or claim_failures:result["verification_passed"]=False;result["claim_failures"]=claim_failures
    if mesa is not None:
        result["mesa_review"]=mesa
        if not mesa["verification_passed"]:result["verification_passed"]=False
    return result
class ManagerHub:
    def __init__(self,store,native_module):
        self.s=store;self.lock=threading.RLock();self.pending={};self.bridge_jobs=0;self.cognitive=None;self.experience_hook=None
        from manager_allocation import QAAllocation
        self.allocation=QAAllocation(store)
        p=pathlib.Path(native_module).resolve();require(p.is_file() and sha(p.read_bytes())==NATIVE_SHA,"Native API module not pinned/approved")
        spec=importlib.util.spec_from_file_location("bim_manager_pinned_api",p);mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
        with self.s.db() as d:
            d.execute("CREATE TABLE IF NOT EXISTS manager_projects(id TEXT PRIMARY KEY, seq INTEGER NOT NULL, last_event TEXT NOT NULL, facts TEXT NOT NULL, context TEXT NOT NULL)")
            d.execute("CREATE TABLE IF NOT EXISTS manager_events(id TEXT PRIMARY KEY, project TEXT NOT NULL, seq INTEGER NOT NULL, fingerprint TEXT NOT NULL UNIQUE, semantic TEXT NOT NULL UNIQUE, proof_sha TEXT NOT NULL, state TEXT NOT NULL, envelope TEXT NOT NULL, result TEXT, ticket_id TEXT)")
            d.execute("CREATE TABLE IF NOT EXISTS manager_tickets(id TEXT PRIMARY KEY, event_id TEXT NOT NULL, receipt_sha TEXT NOT NULL, state TEXT NOT NULL)")
            recovered=d.execute("SELECT id FROM manager_events WHERE state IN ('queued','dispatching')").fetchall()
            d.execute("UPDATE manager_events SET state='awaiting_authorized_revalidation' WHERE state IN ('queued','dispatching')")
        for (eid,) in recovered:self.s.audit(eid,"manager_recovered_pending",{"replay":False})
        marker=self.s.root/"manager-hub-meta.json"
        if not marker.exists():marker.write_text(canonical({"schema":"bim.manager.hub.v2","id":uuid.uuid4().hex}),encoding="utf8")
        def run(inp,ctx):
            pair=self.pending.get(inp["event_id"]);require(pair is not None,"Event not staged")
            e,raw=pair;require(inp["proof_sha256"]==e["proof_sha256"] and not ctx.cancel.is_set(),"Scope mismatch")
            result=verified_result(e,raw);result["receipt_sha"]=sha(canonical(result));return result
        op=mod.Operation(OP,"Explicit read-only evidence verification",mod.object_schema({"event_id":{"type":"string"},"proof_sha256":{"type":"string"}}),run,False,"no model, commands, external request or file access")
        self.api=mod.LocalServer(0,operations=[op],scope=[OP]);self.api_thread=threading.Thread(target=self.api.serve_forever,daemon=True);self.api_thread.start()
        self.base="http://127.0.0.1:"+str(self.api.server_port)
    def req(self,path,data=None):
        h={"Content-Type":"application/json","Authorization":"Bearer "+self.api.token}
        r=urllib.request.Request(self.base+path,data=None if data is None else canonical(data).encode(),headers=h)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=5) as response:return json.loads(response.read(262144))
    def ingest(self,envelope,raw,confirmed):
        require(confirmed is True,"Explicit local evidence approval required")
        e=normalize(envelope);require(type(raw) is bytes and 1<=len(raw)<=MAX_EVIDENCE and sha(raw)==e["proof_sha256"],"Evidence SHA or size mismatch")
        fp=sha(canonical(e));semantic=sha(canonical({k:e[k] for k in ("project_id","kind","proof_sha256")}))
        eid=e["event_id"]
        with self.lock:
            with self.s.db() as d:
                prior=d.execute("SELECT fingerprint,state,result,ticket_id FROM manager_events WHERE id=?",(eid,)).fetchone()
                if prior:
                    require(prior[0]==fp,"Conflicting replay identifier")
                    saved=json.loads(prior[2]) if prior[2] else None
                    revalidated=False
                    if prior[1] in ("verified","verified_failed"):
                        checked=verified_result(e,raw)
                        require(saved is not None and saved["facts"]==checked["facts"] and saved.get("prior")==checked.get("prior") and saved.get("mesa_review")==checked.get("mesa_review"),"Stored claim projection differs on revalidation")
                        revalidated=True
                    return {"idempotent":True,"event_id":eid,"state":prior[1],"result":saved,"ticket_id":prior[3],"new_dispatch":False,"revalidated":revalidated}
                duplicate=d.execute("SELECT id,state,ticket_id FROM manager_events WHERE semantic=?",(semantic,)).fetchone()
                if duplicate:return {"idempotent":True,"duplicate_of":duplicate[0],"state":duplicate[1],"ticket_id":duplicate[2],"new_dispatch":False}
                require(d.execute("SELECT COUNT(*) FROM manager_events").fetchone()[0]<1000,"Event ledger limit")
                project=d.execute("SELECT seq,last_event,facts FROM manager_projects WHERE id=?",(e["project_id"],)).fetchone()
                require((project is None and e["sequence"]==1 and e["previous_event"] is None) or (project is not None and e["sequence"]==project[0]+1 and e["previous_event"]==project[1]),"Stale/out-of-order event")
                require(not d.execute("SELECT 1 FROM manager_events WHERE project=? AND state IN ('queued','dispatching','awaiting_authorized_revalidation')",(e["project_id"],)).fetchone(),"Previous event requires manual revalidation; no replay")
                d.execute("INSERT INTO manager_events VALUES(?,?,?,?,?,?,?,?,?,?)",(eid,e["project_id"],e["sequence"],fp,semantic,e["proof_sha256"],"queued",canonical(e),None,None))
            self.s.audit(eid,"manager_event_queued",{"proof_sha":e["proof_sha256"],"kind":e["kind"]})
            job_id=None;events=[];start=time.perf_counter();committed=False
            checkpoint_id="manager:"+e["project_id"] if len(e["project_id"])<=72 else "manager:"+sha(e["project_id"])
            try:
                # Imported *completed* prior manager receipt is validated, not dispatched again.
                if e["kind"]=="manager_receipt":
                    result=verified_result(e,raw);job_id=result["prior"]["job_id"];result["receipt_sha"]=result["prior"]["receipt_sha"];result["imported_prior_ticket"]=True
                else:
                    self.pending[eid]=(e,raw)
                    q=self.req("/api/jobs",{"operation":OP,"input":{"event_id":eid,"proof_sha256":e["proof_sha256"]}});job_id=q["id"];self.bridge_jobs+=1
                    with self.s.db() as d:d.execute("UPDATE manager_events SET state='dispatching',ticket_id=? WHERE id=?",(job_id,eid))
                    for _ in range(120):
                        j=self.req("/api/jobs/"+job_id);status=j["status"]
                        if status not in ("queued","running"):break
                        time.sleep(.05)
                    require(j["status"]=="completed","Read-only job rejected or incomplete")
                    result=j["result"];require(result["receipt_sha"]==sha(canonical({k:v for k,v in result.items() if k!="receipt_sha"})),"Native receipt invalid")
                    events=[x["event"] for x in self.req("/api/events")["events"] if x.get("job_id")==job_id]
                    require(all(x in events for x in ("queued","running","completed")),"Native lifecycle incomplete")
                result["api_events"]=events;result["bridge_wall_s"]=time.perf_counter()-start
                with self.s.db() as d:
                    require(not d.execute("SELECT 1 FROM manager_tickets WHERE id=?",(job_id,)).fetchone(),"Ticket already registered; no reapply")
                    d.execute("INSERT INTO manager_tickets VALUES(?,?,?,?)",(job_id,eid,result["receipt_sha"],"imported" if e["kind"]=="manager_receipt" else "completed"))
                    current=json.loads(project[2]) if project else {};current.update(result["facts"])
                    d.execute("INSERT INTO manager_projects VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET seq=excluded.seq,last_event=excluded.last_event,facts=excluded.facts,context=excluded.context",(e["project_id"],e["sequence"],eid,canonical(current),e["operator_context"]))
                    state="verified_failed" if result.get("verification_passed") is False else "verified"
                    d.execute("UPDATE manager_events SET state=?,result=?,ticket_id=? WHERE id=?",(state,canonical(result),job_id,eid))
                    checkpoint={"state":state,"next":"await explicit authorized evidence","event_id":eid,"sequence":e["sequence"]}
                    d.execute("INSERT OR REPLACE INTO checkpoints VALUES(?,?,?)",(checkpoint_id,canonical(checkpoint),time.time()))
                committed=True
                self.s.audit(eid,"manager_event_verified",{"ticket_id":job_id,"receipt_sha":result["receipt_sha"],"dispatch":e["kind"]!="manager_receipt","model_executed":False})
                self.s.audit(checkpoint_id,"checkpoint",{"state":state,"next":"await explicit authorized evidence"})
                if self.experience_hook:
                    try:self.experience_hook()
                    except Exception as ex:self.s.audit(eid,"r16_memory_sync_blocked",{"type":type(ex).__name__,"receipt_committed":True})
                return {"idempotent":False,"event_id":eid,"state":state,"result":result,"ticket_id":job_id,"new_dispatch":e["kind"]!="manager_receipt"}
            except Exception as exc:
                if committed:raise Refused("Receipt and checkpoint committed; review audit append, do not replay") from exc
                with self.s.db() as d:d.execute("UPDATE manager_events SET state='awaiting_authorized_revalidation',ticket_id=? WHERE id=?",(job_id,eid))
                self.s.audit(eid,"manager_event_blocked",{"error_type":type(exc).__name__,"replay":False})
                if self.experience_hook:
                    try:self.experience_hook()
                    except Exception as ex:self.s.audit(eid,"r16_memory_sync_blocked",{"type":type(ex).__name__,"receipt_committed":False})
                raise Refused("Evidence verification blocked; no automatic replay") from exc
            finally:self.pending.pop(eid,None)
    def status(self):
        with self.s.db() as d:
            projects=[{"id":r[0],"sequence":r[1],"last_event":r[2],"facts":json.loads(r[3]),"operator_context":r[4]} for r in d.execute("SELECT * FROM manager_projects ORDER BY id")]
            rows=d.execute("SELECT id,project,seq,proof_sha,state,ticket_id,result FROM manager_events ORDER BY project,seq").fetchall()
            events=[{"id":r[0],"project":r[1],"sequence":r[2],"proof_sha":r[3],"state":r[4],"ticket_id":r[5],"receipt":json.loads(r[6]) if r[6] else None} for r in rows]
            tickets=d.execute("SELECT COUNT(*) FROM manager_tickets").fetchone()[0]
        return {"projects":projects,"events":events,"tickets":tickets,"new_bridge_jobs_this_session":self.bridge_jobs,"model_calls":0,"continuous_monitoring":False,"context_is_operator_reported":True,"allocation":self.allocation.status()}
    def ingest_body(self,obj):
        require(type(obj) is dict and set(obj)=={"event","proof_b64","confirmed"} and isinstance(obj["proof_b64"],str) and len(obj["proof_b64"])<=350000,"Invalid event transport")
        try:raw=base64.b64decode(obj["proof_b64"],validate=True)
        except (ValueError,TypeError) as e:raise Refused("Invalid proof encoding") from e
        return self.ingest(obj["event"],raw,obj["confirmed"])
    def open_cognitive(self,aux_root,native_module,measure):
        require(self.cognitive is None,"Cognitive sidecar already open")
        from cognitive_bridge import CognitiveBridge
        self.cognitive=CognitiveBridge(self.s,aux_root,native_module,measure);return self.cognitive
    def close(self):
        if self.cognitive:self.cognitive.close()
        self.api.shutdown();self.api.server_close();self.api_thread.join(3)
