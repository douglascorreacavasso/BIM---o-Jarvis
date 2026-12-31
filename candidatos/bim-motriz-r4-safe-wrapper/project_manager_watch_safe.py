"""BIM project manager stall watcher. Only real registered project jobs; read-only observation
and local cognitive re-evaluation, no artifact execution or source writes.
"""
import hashlib,json,os,sys,time
from pathlib import Path
def fingerprint(context,job):
    evidence=context.admission(job)
    stable={k:v for k,v in evidence.items() if k not in ("receipt_id",)}
    return hashlib.sha256(json.dumps([job["id"],job["phase"],stable],sort_keys=True,ensure_ascii=True).encode()).hexdigest()
def next_state(previous,key,last_action,decision_id):
    if not isinstance(previous,dict):previous={}
    cycles=previous.get("same_cycles",0)
    if previous.get("key")!=key or type(cycles) is not int or not 0<=cycles<=3:
        return {"key":key,"same_cycles":1,"state":"watching","last_decision":decision_id,"new_evidence":True}
    n=min(3,cycles+1)
    if previous.get("new_evidence") is True:
        return {"key":key,"same_cycles":n,"state":"replan_due" if n>=3 else "watching","last_decision":decision_id,"new_evidence":True}
    if last_action=="request_native_capability" and previous.get("last_decision")==decision_id:
        return {"key":key,"same_cycles":n,"state":"awaiting_native_capability","last_decision":decision_id}
    if previous.get("state") in ("replanned","awaiting_native_capability","manager_waiting") and previous.get("last_decision")==decision_id:
        return dict(previous,same_cycles=n)
    return {"key":key,"same_cycles":n,"state":"replan_due" if n>=3 else "watching","last_decision":decision_id}
def motriz_ideas_tick(stage,ctx,read,atomic):
    # Fixed host-operator grant registry; separate journal from legacy projects.
    stage=Path(stage)
    if not (stage/"motriz-idea-objectives.json").is_file() or not hasattr(ctx,"motriz_idea_observation"):return {"state":"authorization_required","objectives":{}}
    target=stage/"motriz-ideas-watch.json"
    if target.resolve()!=target or target.is_symlink() or target.with_suffix(".tmp").exists() or target.with_suffix(".tmp").is_symlink():return {"state":"journal_guarded","objectives":{}}
    try:
        prev=read(target,262144)
        if not isinstance(prev,dict):prev={}
        result=ctx.motriz_idea_observation(prev,dispatch=True)
        if not isinstance(result,dict):return {"state":"native_unverified_reconcile","objectives":{}}
        atomic(target,result)
        return result
    except (OSError,ValueError,TypeError,AttributeError,KeyError,RuntimeError):
        # Do not let a bounded metadata objective interrupt legacy R6 monitoring.
        return {"state":"native_unverified_reconcile","objectives":{}}
def run(stage):
    local=Path(os.environ["LOCALAPPDATA"]); stage=Path(stage).resolve()
    if stage!=(local/"BIM"/"supervisao-motriz-v1").resolve() or (stage/"proactivity-stop.flag").exists():return {"state":"guarded"}
    v=local/"Programs"/"BIM"/"PROGRAMA"/"v3"
    sys.path.insert(0,str(v))
    from companion_chat import command
    c=command(stage,python=sys.executable)
    package=Path(c[2]).parent
    if package.name not in ("ccs-chat-r3","ccs-chat-r4"):return {"state":"manager_unavailable"}
    sys.path.insert(0,str(package))
    from bim_project_manager import ProjectContext,read,atomic,ProjectManager,ManagerModel
    from bim_ccs_chat_host import ActivitySource
    history=Path(c[c.index("--history")+1]); ctx=ProjectContext(stage)
    motriz_ideas_tick(stage,ctx,read,atomic)
    watch=stage/"project-manager-watch.json"; old=read(watch,262144)
    if not isinstance(old,dict):old={}
    decision_file=history.with_name("project-manager-decisions.json")
    decisions=read(decision_file,262144)
    if not isinstance(decisions,dict):decisions={}
    events=decisions.get("events",[])
    jobs={}; oldjobs=old.get("jobs",{})
    if not isinstance(oldjobs,dict):oldjobs={}
    if not isinstance(events,list):events=[]
    events=[x for x in events if isinstance(x,dict)]
    try:registered_jobs=ctx.jobs()
    except (TypeError,ValueError,AttributeError,KeyError):return {"state":"waiting_evidence","source_changes":0}
    if not isinstance(registered_jobs,list):return {"state":"waiting_evidence","source_changes":0}
    for job in registered_jobs:
        if job["phase"] in ("completed","cancelled"):continue
        key=fingerprint(ctx,job)
        prev=oldjobs.get(job["id"],{})
        if not isinstance(prev,dict):prev={}
        recent=next((x for x in reversed(events) if x.get("job_id")==job["id"]),{})
        steps=recent.get("steps",[])
        if not isinstance(steps,list):steps=[]
        steps=[x for x in steps if isinstance(x,dict)]
        last=steps[-1].get("action") if steps else None
        decision=recent.get("receipt_id")
        # Seed watcher from real chat decision only when there is no existing baseline.
        if not prev and last=="request_native_capability":
            n={"key":key,"same_cycles":1,"state":"awaiting_native_capability","last_decision":decision}
        else:n=next_state(prev,key,last,decision)
        if n["state"]=="replan_due":
            import msvcrt
            with history.with_suffix(".lock").open("a+b") as lock:
                if lock.tell()==0:lock.write(b"0");lock.flush()
                lock.seek(0)
                try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                except OSError:n["state"]="chat_busy"
                else:
                    try:
                        manager=ProjectManager(ctx,ManagerModel(ActivitySource(stage)),history)
                        reply=manager.turn("BIM, o projeto "+job["label"]+" repetiu a mesma situacao em tres ciclos. Qual outra abordagem pode verificar?")
                        n.pop("new_evidence",None)
                        n["state"]="replanned" if reply and reply.get("intent")=="project_manager" else "manager_waiting"
                        updated=read(decision_file,262144)
                        seq=updated.get("events",[]) if isinstance(updated,dict) else []
                        last_ev=[x for x in seq if isinstance(x,dict)][-1:] if isinstance(seq,list) else [] 
                        if last_ev:
                            n["last_decision"]=last_ev[0].get("receipt_id")
                            if any(s.get("action")=="request_native_capability" for s in last_ev[0].get("steps",[])):n["state"]="awaiting_native_capability"
                    finally:
                        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
        jobs[job["id"]]=n
    out={"schema":"bim-project-manager-watch/1","updated":time.time(),"jobs":jobs,"source_changes":0}
    atomic(watch,out);return out
