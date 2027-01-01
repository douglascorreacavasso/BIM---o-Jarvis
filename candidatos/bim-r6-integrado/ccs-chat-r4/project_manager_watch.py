"""BIM project manager stall watcher. Only real registered project jobs; read-only observation
and local cognitive re-evaluation, no artifact execution or source writes.
"""
import hashlib,json,os,sys,time
from pathlib import Path
def fingerprint(context,job):
    evidence=context.admission(job)
    stable={k:v for k,v in evidence.items() if k not in ("receipt_id",)}
    association=context.independent_source_association(job)
    stable["independent_source_association"]=association
    return hashlib.sha256(json.dumps([job["id"],job["phase"],stable],sort_keys=True,ensure_ascii=True).encode()).hexdigest()
def next_state(previous,key,last_action,decision_id):
    if previous.get("key")!=key:
        return {"key":key,"same_cycles":1,"state":"watching","last_decision":decision_id,"new_evidence":True}
    n=min(3,int(previous.get("same_cycles",0))+1)
    if previous.get("new_evidence"):
        return {"key":key,"same_cycles":n,"state":"replan_due" if n>=3 else "watching","last_decision":decision_id,"new_evidence":True}
    if last_action=="request_native_capability" and previous.get("last_decision")==decision_id:
        return {"key":key,"same_cycles":n,"state":"awaiting_native_capability","last_decision":decision_id}
    if previous.get("state") in ("replanned","awaiting_native_capability","manager_waiting") and previous.get("last_decision")==decision_id:
        return dict(previous,same_cycles=n)
    return {"key":key,"same_cycles":n,"state":"replan_due" if n>=3 else "watching","last_decision":decision_id}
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
    from bim_fixture_policy import decide_fixture
    from bim_rip_clean_plan import uses_clean_lane, advance as advance_clean
    history=Path(c[c.index("--history")+1]); ctx=ProjectContext(stage)
    watch=stage/"project-manager-watch.json"; old=read(watch,262144) or {}
    decision_file=history.with_name("project-manager-decisions.json")
    decisions=read(decision_file,262144) or {}; events=decisions.get("events",[])
    jobs={}; oldjobs=old.get("jobs",{})
    for job in ctx.jobs():
        if job["phase"]=="cancelled":continue
        # Re-read installed native capability every observation, even if RIP UI is closed.
        # Native R3 read-only evidence supersedes stale historical source records, never the HOLD.
        admission=ctx.admission(job);clean=ctx.native_clean_review(job)
        prev=oldjobs.get(job["id"],{})
        if uses_clean_lane(admission,clean,prev.get("clean_review")):
            advisory=ManagerModel(ActivitySource(stage)).decide
            plan=advance_clean(job["id"],admission,clean,prev.get("clean_review"),manager=advisory)
            jobs[job["id"]]={"key":plan["fingerprint"],"same_cycles":plan["same_cycles"],"state":plan["state"],
                "clean_evidence":clean,"clean_review":plan,"legacy_hold":plan["facts"]["legacy_hold"],
                "objective_complete":False,"source_changes":0}
            # No legacy fixture execution or mutating manager calls in the independent native R3 lane.
            continue
        key=fingerprint(ctx,job)
        admission=ctx.admission(job);association=ctx.independent_source_association(job)
        prev=oldjobs.get(job["id"],{})
        plan=ctx.objective_plan(job,admission,association,prev.get("objective_plan"))
        contract=ctx.independent_fixture_contract(association)
        fixture=decide_fixture(job["id"],association,contract[0] if contract else None,events,prev.get("fixture"))
        # Reserve checkpoint BEFORE dispatch, under the same native chat lock. A crash is uncertain,
        # not permission to replay. No arbitrary model action, command, path or fixture is accepted.
        if fixture["dispatch"]:
            import msvcrt
            with history.with_suffix(".lock").open("a+b") as lock:
                if lock.tell()==0:lock.write(b"0");lock.flush()
                lock.seek(0)
                try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                except OSError:fixture={"state":"chat_busy","dispatch":False}
                else:
                    try:
                        latest=read(decision_file,262144) or {};live_events=latest.get("events",[])
                        check=decide_fixture(job["id"],association,contract[0],live_events,prev.get("fixture"))
                        if check["dispatch"]:
                            reserved={"state":"dispatch_reserved","grant_key":check["grant_key"],"dispatch":False}
                            saved_jobs={**oldjobs,**jobs};saved_jobs[job["id"]]={**prev,"fixture":reserved}
                            atomic(watch,{"schema":"bim-project-manager-watch/1","updated":time.time(),"jobs":saved_jobs,"source_changes":0})
                            result=ctx.run_independent_fixture(job)
                            event={"schema":"bim-project-manager-decision/1","receipt_id":__import__("uuid").uuid4().hex,"at":time.time(),"job_id":job["id"],"job_label":job["label"],"fixture_grant_id":check["grant"]["grant_id"],"fixture_result":result,"steps":[{"action":"run_independent_synthetic_fixture","result":result}],"objective_complete":False,"admitted_for_development":False,"source_changes":0}
                            atomic(decision_file,{"schema":"bim-project-manager-history/1","events":[*live_events[-49:],event]})
                            events=[*live_events[-49:],event]
                            fixture=decide_fixture(job["id"],association,contract[0],events,reserved)
                        else:fixture=check
                    finally:
                        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
        plan=ctx.objective_plan(job,admission,association,prev.get("objective_plan"),fixture_state=fixture.get("state"))
        recent=next((x for x in reversed(events) if x.get("job_id")==job["id"]),{})
        steps=recent.get("steps",[])
        last=steps[-1].get("action") if steps else None
        decision=recent.get("receipt_id")
        # Seed watcher from real chat decision only when there is no existing baseline.
        if not prev and last=="request_native_capability":
            n={"key":key,"same_cycles":1,"state":"awaiting_native_capability","last_decision":decision}
        else:n=next_state(prev,key,last,decision)
        if plan.get("invoke_manager") and n["state"] not in ("replanned","awaiting_native_capability","manager_waiting"):n["state"]="replan_due"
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
                        updated=read(decision_file,262144) or {}; last_ev=updated.get("events",[])[-1:] 
                        if last_ev:
                            n["last_decision"]=last_ev[0].get("receipt_id")
                            if any(s.get("action")=="request_native_capability" for s in last_ev[0].get("steps",[])):n["state"]="awaiting_native_capability"
                    finally:
                        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
        n["objective_plan"]=plan
        n["fixture"]=fixture
        jobs[job["id"]]=n
    sup=ActivitySource(stage).status() or {}
    out={"schema":"bim-project-manager-watch/1","updated":time.time(),"jobs":jobs,"source_changes":0,"supervisor_pid":sup.get("pid")}
    atomic(watch,out);return out
