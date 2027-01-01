"""R11 autonomous observation/recovery scheduler; no dispatcher, grants or app writes."""
from pathlib import Path
import copy, hashlib, json, math, os, time, uuid, sys
if os.name=="nt": import msvcrt
else: import fcntl
from bim_rip_supervisor_r10 import plan as r10_plan, verified_external

NAMES=("PLAYER","ROBOFICINA","MegaVisi","OctoPrint","RoboDK")
def canon(v): return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def digest(v): return hashlib.sha256(canon(v)).hexdigest()
def guard(v,m):
    if not v: raise ValueError(m)
def finite(t): return type(t) in (float,int) and math.isfinite(t)
def safe_file(p):
    st=p.lstat()
    guard(p.is_file() and not p.is_symlink() and p.resolve()==p and not getattr(st,"st_file_attributes",0)&1024 and st.st_size<4_000_000,"unsafe ledger")
def read(p):
    safe_file(p)
    return json.loads(p.read_bytes())
def write_once(p,v):
    with p.open("xb") as f: f.write(canon(v));f.flush();os.fsync(f.fileno())
def atomic(p,v):
    t=p.with_name(".tmp-"+uuid.uuid4().hex);write_once(t,v);os.replace(t,p)
def seed():
    return {"schema":"bim.rip-recovery/11","seq":0,"prev":None,"time":0,"nextDue":0,"observerFailures":0,"objectives":{},"productionDispatches":0,"authorityCreated":False,"globalComplete":False,"decision":"initial"}
def valid_state(x):
    guard(x.get("schema")=="bim.rip-recovery/11" and x.get("productionDispatches")==0 and x.get("authorityCreated") is False and x.get("globalComplete") is False and type(x.get("seq")) is int and 0<=x["seq"]<=20000 and finite(x.get("time")) and finite(x.get("nextDue")),"checkpoint scope invalid")
    guard(set(x["objectives"])<=set(NAMES),"unknown objective")
    for r in x["objectives"].values():
        guard(r["objectiveComplete"] is False and r["dispatches"]==0,"objective authority invalid")
    return x
def load(stage):
    cp=stage/"checkpoint.json";j=stage/"journal"
    guard(j.resolve()==j and not j.is_symlink(),"journal redirected")
    old=seed();heads={0:digest(old)}
    entries=sorted(j.glob("*.json"))
    guard(len(entries)<=20000,"journal exhausted; archive reviewed history")
    for i,f in enumerate(entries,1):
        guard(f.name==f"{i:06d}.json","journal gap")
        e=valid_state(read(f))
        guard(e["seq"]==i and e["prev"]==digest(old) and e["time"]>=old["time"],"journal chain wrong")
        old=e;heads[i]=digest(e)
    if cp.exists():
        c=valid_state(read(cp));guard(heads.get(c["seq"])==digest(c),"checkpoint divergent")
    recovered=not cp.exists() or read(cp)!=old
    return old,recovered
def commit(stage,old,new,crash=False):
    new["seq"]=old["seq"]+1;new["prev"]=digest(old);valid_state(new)
    write_once(stage/"journal"/f"{new['seq']:06d}.json",new)
    if crash: raise RuntimeError("simulated crash after durable journal")
    atomic(stage/"checkpoint.json",new)
    return new
def event(old,now): 
    x=copy.deepcopy(old);x["time"]=now;return x
def due_policy(state,attempt):
    if state=="reconcile_only": return min(300,15*2**min(attempt-1,5))
    if state in ("draft_objective_review","blocked_native_authority"): return min(900,60*2**min(attempt-1,4))
    return 900
def normalize(observation):
    # Existing R10 validation remains mandatory. External proof failure is isolated; it cannot retain a stale positive.
    obs=copy.deepcopy(observation);invalid=False
    row=obs.get("objectives",{}).get("OctoPrint",{})
    if row.get("externalEvidence") is not None:
        try: verified_external(row["externalEvidence"],row)
        except (ValueError,KeyError,TypeError,IndexError):
            row.pop("externalEvidence",None);invalid=True
    p=r10_plan(obs)
    if invalid: p["objectives"]["OctoPrint"]["evidenceRejected"]=True
    return p
def success(old,obs,now):
    p=normalize(obs);next_state=event(old,now);next_state["observerFailures"]=0
    prior=old["objectives"];jobs={}
    for name in NAMES:
        cur=p["objectives"][name];before=prior.get(name,{})
        fp=digest({k:v for k,v in cur.items() if k not in ("sameCycles","newEvidence")})
        same=fp==before.get("fingerprint")
        # No transient re-dispatch: busy/uncertain only reconciles with fresh observation.
        attempt=min(8,before.get("attempt",0)+1) if same and now>=before.get("nextDue",0) else (before.get("attempt",1) if same else 1)
        interval=due_policy(cur["state"],attempt)
        deadline=before["nextDue"] if same and now<before.get("nextDue",0) else now+interval
        job={"projectId":cur["projectId"],"revision":cur["revision"],"state":cur["state"],"fingerprint":fp,"attempt":attempt,"nextDue":deadline,"objectiveComplete":False,"dispatches":0,"evidenceFresh":True,"changed":not same}
        if "verifiedCapability" in cur:
            job["verifiedCapability"]=cur["verifiedCapability"]
            job["receiptAction"]="same_receipt_no_replay" if before.get("verifiedCapability")==cur["verifiedCapability"] else "observed_new_partial"
        elif "verifiedCapability" in before or cur.get("evidenceRejected"):
            job["receiptAction"]="evidence_missing_or_rejected_no_replay"
        jobs[name]=job
    next_state["objectives"]=jobs;next_state["nextDue"]=min(z["nextDue"] for z in jobs.values());next_state["decision"]="no_eligible_authorized_action_wait_for_observation";return next_state
def fail(old,now):
    x=event(old,now);n=min(8,old["observerFailures"]+1)
    x["observerFailures"]=n;x["nextDue"]=now+min(900,15*2**(n-1));x["decision"]="observer_retry_only"
    for r in x["objectives"].values(): r["evidenceFresh"]=False
    return x
def run_tick(stage,observer,now,*,enabled=True,resources_ok=True,crash=False):
    stage=Path(stage).absolute();guard(stage.is_dir() and stage.resolve()==stage and not stage.is_symlink() and stage.name.startswith("r11-ledger-"),"dedicated stage only")
    if not enabled or not resources_ok or (stage/"stop.flag").exists(): return {"decision":"paused_no_action","productionDispatches":0}
    guard(finite(now) and now>=0,"invalid clock")
    lockpath=stage/"scheduler.lock"
    with lockpath.open("a+b") as lk:
        if lk.tell()==0: lk.write(b"R");lk.flush()
        lk.seek(0)
        if os.name=="nt": msvcrt.locking(lk.fileno(),msvcrt.LK_NBLCK,1)
        else: fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            j=stage/"journal";j.mkdir(exist_ok=True);old,recovered=load(stage)
            guard(now>=old["time"],"clock moved backwards")
            if recovered: atomic(stage/"checkpoint.json",old)
            if now<old["nextDue"]: return old
            try: n=success(old,observer(),now)
            except (ValueError,KeyError,TypeError,TimeoutError,OSError,IndexError): n=fail(old,now)
            return commit(stage,old,n,crash)
        finally:
            if os.name=="nt":lk.seek(0);msvcrt.locking(lk.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(lk.fileno(),fcntl.LOCK_UN)
def bounded_loop(stage,observer,now,sleep,*,enabled=lambda:True,resources_ok=lambda:True,max_ticks=20):
    """Only for reviewed isolated host. Stops at budget/pause; nextDue persists across invocation."""
    guard(type(max_ticks) is int and 1<=max_ticks<=100,"invalid run budget")
    last=None
    for _ in range(max_ticks):
        t=now();last=run_tick(stage,observer,t,enabled=enabled(),resources_ok=resources_ok())
        if last["decision"]=="paused_no_action":break
        delay=max(1,min(900,last["nextDue"]-t));sleep(delay)
    return last
