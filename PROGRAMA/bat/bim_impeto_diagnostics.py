"""Restricted proactive BIM-D29 host for the two diagnostic receipt sources.

Native triangle uses existing files.stat (D21 Windows). Host projection is
separate; it does not claim Executor/EXEGESE understand JSON/SQL. A proposed
typed bim.diagnosis.status capability will require coordinated contract changes.
No shell, upload, scan, source files, delete or motor registration.
"""
from contextlib import closing
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
import time

NAMES={"M":"motriz-proactivity.json","D":"duplicate-diagnosis.json"}
SCHEMAS={"M":"bim-motriz-proactivity/1","D":"bim-duplicate-diagnosis/1"}
MAX_SIZE=65536
TTL=370
HEX=re.compile(r"[0-9a-f]{32,64}\Z")
PHASES={"M":{"waiting_contract","waiting_campaign_decision","waiting_index_review","waiting_evidence","waiting_resources","waiting_native_review","observing_native"},
        "D":{"waiting_validation","waiting_resources","waiting_evidence","waiting_source","held","error","diagnosing"}}
SOURCE="bim-proactive-diagnostic"; KIND="receipt-ready"

def num(v):return type(v) in (int,float) and math.isfinite(v)
def atomic(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=True,indent=2),encoding="utf-8")
    os.replace(tmp,path)
def positive(v):return type(v) is int and v>=0
def normal_file(st):
    return (not getattr(st,"st_file_attributes",0)&0x400 and
            not getattr(st,"st_file_attributes",0)&0x1000)
def read_projection(stage,job,now=None):
    """Fixed basename only, explicit stage from local trusted host; no raw return."""
    now=time.time() if now is None else now
    if job not in NAMES:raise PermissionError("unknown diagnostic objective")
    root=Path(stage).resolve(strict=True)
    p=root/NAMES[job]
    if p.is_symlink() or not normal_file(p.lstat()):raise PermissionError("reparse/offline source")
    with p.open("rb") as f:
        before=os.fstat(f.fileno())
        if not normal_file(before) or not 0<before.st_size<=MAX_SIZE:raise ValueError("receipt size")
        obj=json.loads(f.read(MAX_SIZE+1))
        after=os.fstat(f.fileno())
    if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError("receipt changed while read")
    if not isinstance(obj,dict) or obj.get("schema")!=SCHEMAS[job]:raise ValueError("invalid receipt schema")
    if not num(obj.get("updated")) or not -5<=now-obj["updated"]<=TTL:raise ValueError("stale receipt")
    if not positive(obj.get("supervisor_pid")) or not num(obj.get("source_updated")):raise ValueError("wrong source binding")
    if obj["source_updated"]>obj["updated"]+5 or obj["updated"]-obj["source_updated"]>95:raise ValueError("source stale")
    if job=="M":
        state=obj.get("state"); token=obj.get("check_id")
        if (obj.get("dispatch_authorized") is not False or obj.get("publication_authorized") is not False
                or obj.get("native_actions")!=0 or obj.get("verified_contracts")!=0):
            raise PermissionError("M receipt is not read-only observation")
        fields={k:obj.get(k) for k in ("indexed_candidates","shape_compatible","pending_review","audited_pending","campaign_remaining")}
        if any(v is not None and not positive(v) for v in fields.values()):raise ValueError("bad numeric fields")
    else:
        state=obj.get("phase"); token=obj.get("nonce")
        if (any(obj.get(k)!=0 for k in ("source_changes","files_opened","removed","hashes")) or
                obj.get("recursive") is not False or obj.get("mode")!="metadata_only_diagnosis"):
            raise PermissionError("D receipt is not read-only metadata")
        fields={"requires_review":obj.get("requires_review"),"guard_passed":obj.get("guard_passed")}
        if any(type(v) is not bool for v in fields.values()):raise ValueError("bad status flags")
    if state not in PHASES[job] or not isinstance(token,str) or not HEX.fullmatch(token):
        raise ValueError("invalid state/check id")
    # Only safe finite state and allowlisted counters; no free text, paths,
    # raw file content, candidate metadata or user data returned.
    return {"job":job,"state":state,"observation_id":token,"updated":obj["updated"],
            "supervisor_pid":obj["supervisor_pid"],"bytes":before.st_size,"fields":fields}

def guarded(stage,projection,now=None):
    now=time.time() if now is None else now
    path=Path(stage)/"status.json"
    if path.is_symlink() or not normal_file(path.lstat()) or path.stat().st_size>MAX_SIZE:
        return False
    try:
        with path.open("rb") as f:s=json.loads(f.read(MAX_SIZE+1))
        r=s["resources"]
        return (s["schema"]=="bim-motriz-supervisor/1" and s["enabled"] is True
                and s["pid"]==projection["supervisor_pid"]
                and num(s["updated"]) and -5<=now-s["updated"]<=95
                and projection["updated"]<=now+5
                and all(num(r.get(k)) for k in ("cpu_pct","ram_gib","e_free_gib"))
                and 0<=r["cpu_pct"]<55 and r["ram_gib"]>=6.5 and r["e_free_gib"]>=30)
    except (KeyError,TypeError,ValueError,OSError):return False

def mission(job,projection,auth_ref):
    """Immutable mission derived only from trusted local per-objective grant."""
    if job not in NAMES or not isinstance(auth_ref,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",auth_ref):
        raise PermissionError("explicit scoped authorization required")
    return {"schema_version":"1.0.0","mission_id":"bim-diagnostic-"+job.lower()+"-"+projection["observation_id"][:24],
            "scope":{"receptor_id":"bim","project_id":"bim-supervisor-readonly",
                     "scope_ref":"fixed-"+job.lower()+"-receipt","authorization_ref":auth_ref},
            "objective":"Provar metadados do recibo de diagnostico "+job+" sem ler conteudo da fonte.",
            "criteria":[{"predicate_id":"files.stat.size_is","arguments":{"path":NAMES[job],"bytes":projection["bytes"]}}],
            "allowed_capabilities":["files.stat"],"allowed_effects":["read_only"],
            "budget":{"max_tasks":1,"max_attempts_per_task":1,"max_duration_seconds":30,"max_concurrency":1},
            "resume_policy":"manual","created_at":datetime.fromtimestamp(projection["updated"],timezone.utc).isoformat()}

def proposal(stage,job,auth_ref=None,now=None):
    """No admission until trusted host grants this exact scope; no chat echo."""
    pr=read_projection(stage,job,now)
    if auth_ref is None:
        return {"state":"waiting_authorization","job":job,
                "requested_capability":"files.stat","proposed_future_capability":"bim.diagnosis.status",
                "scope":"fixed local diagnostic receipt only","dispatch":False}
    return mission(job,pr,auth_ref)

def run_mission(stage,job,work,peer_root,*,authorization_ref=None,approved=False):
    """Existing native approval gates retained; one receipt -> one agenda event.
    Local authorization is supplied by trusted operator, never receipt/text.
    Only own isolated journals; no production database edits.
    """
    if approved is not True or authorization_ref is None:
        return proposal(stage,job)
    root=Path(stage).resolve(strict=True); work=Path(work).resolve(strict=True)
    pr=read_projection(root,job)
    if not guarded(root,pr):
        return {"state":"waiting_resources_or_source","job":job,"dispatch":False}
    m=mission(job,pr,authorization_ref)
    binding=hashlib.sha256(json.dumps([str(root),m],sort_keys=True).encode()).hexdigest()
    run=work/m["mission_id"]
    if run.exists():
        done=run/"result.json"
        if done.is_file():
            out=json.loads(done.read_text(encoding="utf-8"))
            if out.get("authorization_binding")!=binding:raise PermissionError("mission binding changed")
            return {**out,"deduplicated":True}
        return {"state":"waiting_reconciliation","job":job,"dispatch":False}
    run.mkdir()
    peer_root=Path(peer_root).resolve(strict=True)
    sys.path.insert(0,str(peer_root/"IMPETO/programa"))
    from impeto.core import Impeto
    from impeto.ipc import LocalWorker
    from impeto.portfolio import Portfolio
    from impeto.events import EventSupervisor
    from impeto.local_service import LocalEventService
    from impeto.proof import verified_observation
    from impeto.protocolo import canonical
    sys.path.insert(0,str(peer_root/"EXECUTOR-UNIVERSAL/programa"))
    from executor_universal.windows_native import NativeWindows
    native=NativeWindows()
    h,info=native.open_root(str(root))
    try:identity=list(info.identity)
    finally:native.close(h)
    (run/"e.json").write_text(canonical({"mission":m,"db":str(run/"e.db"),"root":str(root),
        "windows_candidate":{"approved":True,"root_identity":identity}}),encoding="utf-8")
    e=LocalWorker("executor",peer_root/"EXECUTOR-UNIVERSAL/programa",run/"e.json",m)
    if set(e.catalog())!={"files.stat"}:raise RuntimeError("unexpected native catalog")
    (run/"x.json").write_text(canonical({"mission":m,"db":str(run/"x.db"),"catalog":e.catalog()}),encoding="utf-8")
    x=LocalWorker("exegese",peer_root/"EXEGESE/programa",run/"x.json",m)
    trace={"translations":0,"native_receipts":0}
    def services(mission_):
        if mission_!=m:raise PermissionError("mission mismatch")
        def translate(g,tid,*deps):
            trace["translations"]+=1
            return x.translate(g,tid,*deps)
        def execute(command):
            if (command["capability"]!="files.stat" or command["inputs"]!={"path":NAMES[job]}):
                raise PermissionError("out of fixed receipt scope")
            rr,ev=e.execute(command)
            if not verified_observation(command,rr,ev):raise RuntimeError("invalid native receipt")
            trace["native_receipts"]+=1
            return rr,ev
        return translate,execute,e.lookup
    def factory():
        i=Impeto(run/"i.db"); p=Portfolio(run/"p.db",i)
        return EventSupervisor(p),services,lambda:(p.close(),i.close())
    b,_,close=factory()
    try:
        b.port.register("p",[m],approved=True,policy={"max_steps":1,"weights":[1]})
        b.arm("diagnostic","p",{"mode":"signal","source":SOURCE,"event_type":KIND,
                 "max_events":1,"tick_limit":3,"quantum":1,"chunk_ticks":1},approved=True)
        service=LocalEventService(run/"service.db","d")
        service.configure(b,"diagnostic",approved=True,interval_ms=20,max_polls=8)
        event="obs-"+pr["observation_id"]
        if not b.signal("diagnostic",event,source=SOURCE,event_type=KIND):raise RuntimeError("event not admitted")
        if b.signal("diagnostic",event,source=SOURCE,event_type=KIND):raise RuntimeError("event replay admitted")
        service.start(factory,approved=True);sr=service.join(35)
        report=b.report("diagnostic")
        if sr["state"]!="finished":
            if sr["state"]=="running":service.stop(approved=True);service.join(5)
            return {"state":"waiting_reconciliation","job":job,"dispatch":True}
        tasks=report["portfolio"]["missions"][0]["report"]["tasks"]
        valid=report["portfolio"]["status"]=="completed" and len(tasks)==1 and tasks[0]["receipt"] and trace=={"translations":1,"native_receipts":1}
        try:source_same=read_projection(root,job)==pr
        except (ValueError,OSError,PermissionError):source_same=False
        out={"state":"metadata_verified" if valid and source_same else "waiting_reobserve",
             "job":job,"objective_complete":False,"native_triangle_metadata":bool(valid),
             "source_projection_current":source_same,"native_receipt":tasks[0]["receipt"]["receipt_id"] if valid else None,
             "check_id":pr["observation_id"],"authorization_binding":binding,"deduplicated":False,**trace,
             "source_projection":pr if source_same else None}
        atomic(run/"result.json",out)
        return out
    finally:close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",type=Path,required=True); p.add_argument("--job",choices=("M","D"),required=True)
    p.add_argument("--work",type=Path,required=True);p.add_argument("--peer-root",type=Path,required=True)
    p.add_argument("--authorization-ref");p.add_argument("--approve-scoped-stat",action="store_true")
    a=p.parse_args()
    print(json.dumps(run_mission(a.stage,a.job,a.work,a.peer_root,authorization_ref=a.authorization_ref,
                    approved=a.approve_scoped_stat),ensure_ascii=True,indent=2))
