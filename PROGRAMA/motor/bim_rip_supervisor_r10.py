"""R10 isolated native RIP observation lane. No subprocess, model, or dispatch."""
from pathlib import Path
import hashlib, json, math, os, time, uuid

OBJECTIVES = frozenset(("PLAYER", "ROBOFICINA", "MegaVisi", "OctoPrint", "RoboDK"))
CAPABILITY = "mesa3d.independent_usb.completed_job"

def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf8")

def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def is_hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)

def verified_external(receipt, target):
    require(isinstance(receipt, dict), "external receipt invalid")
    require(receipt.get("schema") == "rip.external-evidence-reconciliation/10"
            and receipt.get("result") == "capability_observed_verified"
            and receipt.get("objectiveComplete") is False
            and receipt.get("executionConfirmed") is False
            and receipt.get("authorityCreated") is False
            and type(receipt.get("productionDispatches")) is int
            and receipt["productionDispatches"] == 0, "receipt exceeds observation scope")
    s = receipt["scope"]
    require(s["projectId"] == target["projectId"] and s["nativeRevision"] == target["revision"]
            and s["capability"] == CAPABILITY and s["studyId"] == target["studyId"]
            and s["studySha"] == target["studySha"], "receipt scope or revision mismatch")
    p = receipt["proof"]
    require(is_hash(p["terminalSha"]) and is_hash(p["jobSha"])
            and type(p["total"]) is int and p["total"] > 0 and p["confirmed"] == p["total"]
            and p["thermalTargetsZero"] is True and isinstance(p["installedHashes"], list)
            and bool(p["installedHashes"]) and all(is_hash(h) for h in p["installedHashes"]),
            "external proof incomplete")
    require(receipt["scopeDigest"] == digest(s)
            and receipt["reconciliationId"] == digest([s,p])
            and receipt["resultSha"] == digest({k:v for k,v in receipt.items() if k not in ("resultSha","reconciliationId")}), "receipt digest mismatch")
    return {"id": CAPABILITY, "state": "verified_partial_no_replay", "receiptId": receipt["reconciliationId"],
            "receiptSha":receipt["resultSha"], "commands":p["total"], "objectiveComplete":False}

def plan(observation, prior=None):
    require(observation.get("schema") == "rip.native-supervision-observation/10"
            and observation.get("verifiedNativeObservation") is True
            and observation.get("sourceChanges") == 0 and observation.get("dispatches") == 0
            and observation.get("authorityCreated") is False
            and observation.get("globalComplete") is False and set(observation["objectives"]) == OBJECTIVES,
            "observation rejected")
    jobs = {}
    previous = (prior or {}).get("objectives", {})
    for name, row in observation["objectives"].items():
        require(row.get("authority") == "none_currently_verified" and row.get("globalComplete") is False,
                "unverified authority or completion")
        state = row.get("state")
        require(state in ("blocked_native_authority","reconcile_only","security_hold","draft_objective_review","awaiting_specific_goal"), "unrecognized state")
        require(isinstance(row["projectId"], str) and (row["revision"] is None or type(row["revision"]) is int and row["revision"] >= 0), "identity invalid")
        if name == "MegaVisi":
            require(row.get("legacyApproval") is False and state == "security_hold", "legacy hold must remain")
        if row.get("busy") is True:
            state = "reconcile_only"
        fingerprint = digest(row)
        old = previous.get(name, {})
        same = old.get("fingerprint") == fingerprint
        count = old.get("sameCycles", 0) if same else 0
        require(type(count) is int and 0 <= count <= 3, "checkpoint counter invalid")
        planned = {"projectId":row["projectId"],"revision":row["revision"],"fingerprint":fingerprint,
                   "state":state,"sameCycles":min(3,count+1),"newEvidence":not same,
                   "objectiveComplete":False,"dispatches":0}
        if name == "OctoPrint" and row.get("externalEvidence") is not None:
            planned["verifiedCapability"] = verified_external(row["externalEvidence"], row)
            planned["next"] = "review_remaining_parity_and_register_explicit_native_goal"
        jobs[name] = planned
    return {"schema":"bim.rip-supervisor/10","state":"observed_native_blockers","objectives":jobs,
            "globalComplete":False,"productionDispatches":0,"sourceChanges":0}

def _read(path):
    require(path.is_file() and not path.is_symlink() and path.resolve() == path and path.stat().st_size < 4_000_000,
            "noncanonical checkpoint")
    return json.loads(path.read_text(encoding="utf8"))

def _once(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def _atomic(path, data):
    tmp = path.with_name(".tmp-" + uuid.uuid4().hex)
    _once(tmp, data)
    os.replace(tmp, path)

def tick(*, stage, status, observer, now=time.time):
    """Called by a reviewed host. stage is a dedicated ledger, never an application profile."""
    stage = Path(stage).absolute()
    require(stage.is_dir() and not stage.is_symlink() and stage.resolve() == stage,
            "dedicated canonical observation stage required")
    require(not (stage/"stop.flag").exists(), "paused")
    require(status.get("schema") == "bim-motriz-supervisor/1" and status.get("enabled") is True
            and type(status.get("updated")) in (int,float) and math.isfinite(status["updated"])
            and -5 <= now()-status["updated"] <= 95, "stale or disabled supervisor")
    r=status.get("resources",{})
    require(r.get("cpu_pct",100)<55 and r.get("ram_gib",0)>=6.5 and r.get("e_free_gib",0)>=30,
            "resource guard")
    require(callable(observer), "native observer unavailable")
    lock = stage/"r10.lock"
    fd = os.open(lock, os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    try:
        checkpoint=stage/"checkpoint.json"
        prior=_read(checkpoint) if checkpoint.exists() else None
        journal=stage/"journal"
        journal.mkdir(exist_ok=True)
        require(journal.resolve()==journal and not journal.is_symlink(), "journal redirected")
        if prior:
            require(prior.get("schema")=="bim.rip-supervisor/10" and prior.get("productionDispatches")==0,
                    "prior checkpoint invalid")
            seq=prior["seq"];require(type(seq) is int and 1<=seq<=10_000,"journal size")
            prevhash=None
            for i in range(1,seq+1):
                event=_read(journal/("%06d.json"%i))
                require(event.get("seq")==i and event.get("previousCheckpointSha")==prevhash and event.get("productionDispatches")==0,
                        "journal chain invalid")
                prevhash=digest(event)
            require(prevhash==digest(prior),"checkpoint diverges")
        observation=observer()
        next_state=plan(observation,prior)
        next_state["observationSha"]=digest(observation)
        next_state["seq"]=(prior or {}).get("seq",0)+1
        next_state["previousCheckpointSha"]=digest(prior) if prior else None
        event=journal/("%06d.json"%next_state["seq"])
        raw=canonical(next_state)
        if event.exists():
            require(event.read_bytes()==raw,"uncertain journal; no replay")
        else:
            _once(event,raw)
        _atomic(checkpoint,raw)
        return next_state
    finally:
        os.close(fd)
        lock.unlink()
