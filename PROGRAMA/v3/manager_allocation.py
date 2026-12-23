"""Bounded 50/50 QA allocation ledger, actual evidence or blocked; no autonomous agent simulation."""
import json,time,hashlib,re
from runtime import Refused,canonical,sha
from manager_hub import ID,HEX
ROLES={f"g{i}" for i in range(1,10)}
def need(x,m):
    if not x:raise Refused(m)
class QAAllocation:
    def __init__(self,store):
        self.s=store
        with self.s.db() as d:
            d.execute("CREATE TABLE IF NOT EXISTS qa_batches(id TEXT PRIMARY KEY,created REAL NOT NULL,plan_sha TEXT NOT NULL)")
            d.execute("CREATE TABLE IF NOT EXISTS qa_tasks(id TEXT PRIMARY KEY,batch TEXT NOT NULL,project TEXT NOT NULL,owner TEXT NOT NULL,role_hint TEXT NOT NULL,capability TEXT NOT NULL,objective TEXT NOT NULL,state TEXT NOT NULL,started REAL,finished REAL,result TEXT)")
            d.execute("CREATE TABLE IF NOT EXISTS qa_feedback(id TEXT PRIMARY KEY,task TEXT NOT NULL,reviewer TEXT NOT NULL,verdict TEXT NOT NULL,feedback TEXT NOT NULL,ts REAL NOT NULL)")
            d.execute("CREATE TRIGGER IF NOT EXISTS qa_feedback_no_update BEFORE UPDATE ON qa_feedback BEGIN SELECT RAISE(ABORT,'append-only feedback'); END")
            d.execute("CREATE TRIGGER IF NOT EXISTS qa_feedback_no_delete BEFORE DELETE ON qa_feedback BEGIN SELECT RAISE(ABORT,'append-only feedback'); END")
    def allocate(self,plan,confirmed):
        need(confirmed is True and type(plan) is dict and set(plan)=={"schema","batch_id","tasks"} and plan["schema"]=="bim.qa.allocation.v1" and isinstance(plan["batch_id"],str) and ID.fullmatch(plan["batch_id"]),"Allocation not explicit/valid")
        tasks=plan["tasks"];need(type(tasks) is list and len(tasks)==4,"Exactly four eligible tasks for this pilot")
        seen=set()
        for t in tasks:
            need(type(t) is dict and set(t)=={"id","project","owner","role_hint","capability","objective"} and all(isinstance(t[k],str) for k in t),"Invalid task")
            need(ID.fullmatch(t["id"]) and ID.fullmatch(t["project"]) and t["id"] not in seen and t["role_hint"] in ROLES and 10<=len(t["objective"])<=400,"Invalid task fields");seen.add(t["id"])
            need((t["owner"]=="bim" and t["capability"]=="new-api.technical-qa") or (t["owner"]=="root" and t["capability"]=="independent-qa"),"Capability not validated/routed")
        need(sum(t["owner"]=="bim" for t in tasks)==2 and sum(t["owner"]=="root" for t in tasks)==2,"Pilot split must be 2+2")
        h=sha(canonical(plan))
        with self.s.db() as d:
            row=d.execute("SELECT plan_sha FROM qa_batches WHERE id=?",(plan["batch_id"],)).fetchone()
            if row:need(row[0]==h,"Conflicting allocation batch");return {"idempotent":True,"batch_id":plan["batch_id"]}
            need(d.execute("SELECT COUNT(*) FROM qa_tasks WHERE state IN ('allocated','running') AND owner='bim'").fetchone()[0]==0,"Previous BIM queue unresolved")
            d.execute("INSERT INTO qa_batches VALUES(?,?,?)",(plan["batch_id"],time.time(),h))
            for t in tasks:d.execute("INSERT INTO qa_tasks VALUES(?,?,?,?,?,?,?,?,?,?,?)",(t["id"],plan["batch_id"],t["project"],t["owner"],t["role_hint"],t["capability"],t["objective"],"allocated",None,None,None))
        self.s.audit(plan["batch_id"],"qa_allocated",{"bim":2,"root":2,"role_hints_only":True})
        return {"batch_id":plan["batch_id"],"idempotent":False}
    def start_bim(self,id):
        with self.s.db() as d:
            need(d.execute("SELECT COUNT(*) FROM qa_tasks WHERE owner='bim' AND state='running'").fetchone()[0]<2,"BIM queue limit")
            need(d.execute("UPDATE qa_tasks SET state='running',started=? WHERE id=? AND owner='bim' AND state='allocated'",(time.time(),id)).rowcount==1,"BIM task not allocated")
        self.s.audit(id,"qa_bim_started",{"model":False})
    def finish_bim(self,id,event_id):
        with self.s.db() as d:
            t=d.execute("SELECT project,state FROM qa_tasks WHERE id=? AND owner='bim'",(id,)).fetchone();need(t and t[1]=="running","Task not running")
            e=d.execute("SELECT project,state,result,ticket_id FROM manager_events WHERE id=?",(event_id,)).fetchone()
            need(e and e[0]==t[0] and e[1] in ("verified","verified_failed") and e[2] and e[3],"Verified evidence for same project required")
            result=json.loads(e[2]);tech=result.get("technical_qa")
            need(type(tech) is dict and type(tech.get("passed")) is int and type(tech.get("total")) is int and 0<=tech["passed"]<=tech["total"] and tech["total"]>0 and not result.get("imported_prior_ticket") and result.get("api_events")==["queued","running","completed"],"Actual technical QA ticket required")
            need(not d.execute("SELECT 1 FROM qa_tasks WHERE result IS NOT NULL AND json_extract(result,'$.event_id')=?",(event_id,)).fetchone(),"Evidence already attributed to task")
            rec={"event_id":event_id,"ticket_id":e[3],"receipt_sha":result["receipt_sha"],"technical_checks":tech["total"],"technical_passed":tech["passed"],"outcome":"pass" if e[1]=="verified" else "fail","bridge_wall_s":result["bridge_wall_s"],"execution_owner":"bim_new_api","review_pending":True,"model_executed":False}
            d.execute("UPDATE qa_tasks SET state=?,finished=?,result=? WHERE id=?",("verified_awaiting_review" if rec["outcome"]=="pass" else "failed_awaiting_review",time.time(),canonical(rec),id))
        self.s.audit(id,"qa_bim_verified",{"ticket_id":rec["ticket_id"],"checks":rec["technical_checks"]});return rec
    def block_bim(self,id,reason):
        need(isinstance(reason,str) and 1<=len(reason)<=300,"Invalid blocker")
        with self.s.db() as d:
            need(d.execute("UPDATE qa_tasks SET state='blocked',finished=?,result=? WHERE id=? AND owner='bim' AND state IN ('allocated','running')",(time.time(),canonical({"execution_owner":"bim","blocked":True,"reason":reason}),id)).rowcount==1,"BIM task not pending")
        self.s.audit(id,"qa_bim_blocked",{"reason":reason})
    def record_root(self,id,raw,proof_sha,confirmed):
        need(confirmed is True and type(raw) is bytes and len(raw)<=32768 and sha(raw)==proof_sha,"Root proof confirmation/hash required")
        obj=json.loads(raw);need(type(obj) is dict and set(obj)=={"schema","task_id","reported_by","outcome","checks","evidence_hashes","scope","limits","reported_duration_s","duration_scope"} and obj["schema"]=="bim.qa.root-result.v1" and obj["task_id"]==id and obj["reported_by"]=="root" and obj["outcome"] in ("pass","fail","blocked"),"Invalid root receipt")
        need(type(obj["checks"]) is list and 1<=len(obj["checks"])<=20 and all(type(x) is dict and set(x)=={"check","passed"} and isinstance(x["check"],str) and type(x["passed"]) is bool for x in obj["checks"]),"Root checks absent")
        need(type(obj["evidence_hashes"]) is dict and obj["evidence_hashes"] and all(isinstance(v,str) and HEX.fullmatch(v) for v in obj["evidence_hashes"].values()),"Root evidence hashes absent")
        need(obj["outcome"]!="pass" or all(x["passed"] for x in obj["checks"]),"Root PASS inconsistent")
        need(type(obj["reported_duration_s"]) in (int,float) and obj["reported_duration_s"]>=0 and all(isinstance(obj[k],str) and len(obj[k])<=600 for k in ("scope","limits","duration_scope")),"Root scope/time invalid")
        rec={"root_report_sha":proof_sha,"root_report":obj,"execution_owner":"root_reported","model_executed":False,"duration_not_manager_wall":True}
        with self.s.db() as d:
            need(d.execute("UPDATE qa_tasks SET state=?,finished=?,result=? WHERE id=? AND owner='root' AND state='allocated'",("verified_root_report" if obj["outcome"]=="pass" else "root_"+obj["outcome"],time.time(),canonical(rec),id)).rowcount==1,"Root task not allocated or already recorded")
        self.s.audit(id,"qa_root_result",{"outcome":obj["outcome"],"root_report_sha":proof_sha});return rec
    def feedback(self,id,reviewer,verdict,text,confirmed):
        need(confirmed is True and reviewer=="root" and verdict in ("approved_scope","rejected","blocked") and isinstance(text,str) and 10<=len(text)<=600,"Explicit independent root feedback required")
        fid=sha(canonical([id,reviewer,verdict,text]))
        with self.s.db() as d:
            t=d.execute("SELECT state,result,role_hint FROM qa_tasks WHERE id=?",(id,)).fetchone();need(t and t[1] and t[0] not in ("allocated","running"),"Task evidence absent")
            if d.execute("SELECT 1 FROM qa_feedback WHERE id=?",(fid,)).fetchone():return {"idempotent":True,"feedback_id":fid}
            d.execute("INSERT INTO qa_feedback VALUES(?,?,?,?,?,?)",(fid,id,reviewer,verdict,text,time.time()))
            d.execute("INSERT OR IGNORE INTO nodes VALUES(?,?,?,?)",("qa-feedback:"+fid,"lesson",canonical({"task":id,"role_hint":t[2],"verdict":verdict,"text":text,"meaning":"feedback record only; no neural weight change"}),"root_verified_review"))
            d.execute("UPDATE qa_tasks SET state=? WHERE id=?",("reviewed_"+verdict,id))
        self.s.audit(id,"qa_feedback_recorded",{"feedback_id":fid,"verdict":verdict,"weights_changed":False});return {"feedback_id":fid,"idempotent":False}
    def status(self):
        with self.s.db() as d:
            rows=d.execute("SELECT * FROM qa_tasks ORDER BY batch,id").fetchall();tasks=[{"id":r[0],"batch":r[1],"project":r[2],"owner":r[3],"role_hint":r[4],"capability":r[5],"objective":r[6],"state":r[7],"elapsed_s":r[9]-r[8] if r[8] is not None and r[9] is not None else None,"result":json.loads(r[10]) if r[10] else None} for r in rows]
            feedback=[{"id":r[0],"task":r[1],"reviewer":r[2],"verdict":r[3],"feedback":r[4]} for r in d.execute("SELECT * FROM qa_feedback ORDER BY ts")]
        count={owner:{"allocated":sum(x["owner"]==owner for x in tasks),"with_evidence":sum(x["owner"]==owner and x["result"] is not None and x["result"].get("execution_owner") in ("bim_new_api","root_reported") and not x["result"].get("blocked",False) and x["result"].get("root_report",{}).get("outcome")!="blocked" for x in tasks),"reviewed":sum(x["owner"]==owner and x["state"].startswith("reviewed_") for x in tasks)} for owner in ("bim","root")}
        return {"counts":count,"tasks":tasks,"feedback":feedback,"role_hints_only":True,"autonomous_agents_executed":0,"neural_weights_changed":False}
