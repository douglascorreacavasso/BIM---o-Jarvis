"""Candidate-only relocation logic. No scanner, filesystem traversal or process control."""
from dataclasses import asdict, dataclass
from collections import Counter, defaultdict
from pathlib import PurePosixPath
import hashlib
import json
import re
import sqlite3

PROTECTED = re.compile(r"(^|[._ -])(nerael|arch[ _-]*neural|private|credentials?|secrets?|passwords?|tokens?|sessions?|cookies?|\.git|\.ssh|\.env|node_modules|__pycache__|hardware|weapons?|missile|attack)([._ -]|$)",re.I)
HEX = re.compile(r"[a-f0-9]{64}")
CHECKPOINTS = {"inventory_checkpoint", "processing_checkpoint", "extraction_pass_terminal"}
class Refused(ValueError): pass

@dataclass(frozen=True)
class Record:
    path: str
    size: int
    mtime: int
    sha: str | None
    state: str = "observed"
    protected: bool = False

def normalized(path):
    if not isinstance(path,str) or not path or "\\" in path or ":" in path or "\x00" in path:
        raise Refused("relative canonical path required")
    parts=path.split("/")
    if any(not p or p in (".","..") or p.endswith((".", " ")) for p in parts): raise Refused("invalid path")
    return str(PurePosixPath(path))

def isprotected(path):
    # Host must also apply the installed policy; this is a conservative second gate.
    return any(PROTECTED.search(p) or p.startswith(".") or "nerael" in p.casefold() or
               "arch-neural" in p.casefold() or "arch_neural" in p.casefold()
               for p in path.split("/"))
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def key(r):
    if type(r.size) is not int or type(r.mtime) is not int or r.size<0 or r.mtime<0: raise Refused("invalid metadata")
    if not isinstance(r.sha,str) or HEX.fullmatch(r.sha) is None: return None
    return (r.sha,r.size,r.mtime)
def index(records):
    out={}
    for r in records:
        p=normalized(r.path); identity=p.casefold()
        if identity in out:raise Refused("case-insensitive collision in snapshot")
        if r.protected or isprotected(p):continue
        key(r);out[identity]=r
    return out

def build_plan(old,current):
    """Pure dry-run from *trusted local* metadata manifests. No raw bytes read here."""
    o,n=index(old),index(current)
    bykeyold=defaultdict(list);bykeynew=defaultdict(list)
    for ident,row in o.items():
        if ident not in n and key(row):bykeyold[key(row)].append(row)
    for ident,row in n.items():
        if ident not in o and key(row):bykeynew[key(row)].append(row)
    actions=[]
    all_old_keys=Counter(key(r) for r in o.values() if key(r))
    all_new_keys=Counter(key(r) for r in n.values() if key(r))
    for ident,row in sorted(o.items()):
        same=n.get(ident)
        k=key(row)
        reason="";dest=None
        if same:
            if k and k==key(same) and row.path==same.path:kind="unchanged"
            elif (row.state=="pending" and not k and row.path==same.path and
                  (row.size,row.mtime)==(same.size,same.mtime)):
                # Worker still has to read/hash this original queue item. No claimed identity.
                kind="unchanged";reason="pending_same_path_metadata_only"
            else:kind="hold";reason="same_path_changed_case_or_identity"
        elif not k:
            kind="hold";reason="old_sha_unknown"
        elif all_old_keys[k] != 1 or all_new_keys[k] > 1:
            kind="hold";reason="duplicate_identity_ambiguous"
        elif len(bykeyold[k])==1 and len(bykeynew[k])==1:
            kind="relocate";dest=bykeynew[k][0].path
        else:
            kind="hold";reason="missing_or_metadata_mismatch"
        actions.append(dict(old=row.path,new=dest,kind=kind,reason=reason,preimage=asdict(row)))
    used={a["new"] for a in actions if a["kind"]=="relocate"}
    new=[r.path for ident,r in sorted(n.items()) if ident not in o and r.path not in used]
    body={"schema":"bim.path-reconcile/1","oldSnapshotSha":digest([asdict(r) for r in sorted(o.values(),key=lambda x:x.path)]),
          "currentSnapshotSha":digest([asdict(r) for r in sorted(n.values(),key=lambda x:x.path)]),
          "actions":actions,"newReviewOnly":new,"protectedOmitted":len(old)+len(current)-len(o)-len(n),
          "sourceWrites":False,"productWrites":False,"executionConfirmed":False}
    return dict(body,planSha=digest(body))

def apply(connection, old, current, approved_plan_sha, lease, native_verify):
    """Only for native coordinator. 'lease' must hold actual worker exclusivity;
    native_verify is trusted IPC/host callback, not data supplied by renderer.
    It must verify live worker absent, lock owned, checkpoint receipt, manifest proof,
    explicit scope/plan approval, source root and DB binding, both initially/rechecked.
    No standalone production CLI; adapter to installed worker is not included.
    """
    if connection.in_transaction:raise Refused("existing transaction")
    with lease:
        plan=build_plan(old,current)
        if approved_plan_sha!=plan["planSha"]:raise Refused("changed/unapproved plan")
        def gate():
            proof=native_verify(plan["planSha"],plan["currentSnapshotSha"])
            flags=("workerAbsent","lockHeld","manifestVerified","dbBound","scopeConfirmed")
            if not isinstance(proof,dict) or any(proof.get(k) is not True for k in flags) or proof.get("checkpoint") not in CHECKPOINTS or not HEX.fullmatch(str(proof.get("receiptSha",""))):
                raise Refused("native checkpoint/authority missing")
            return proof["receiptSha"]
        receipt=gate()
        connection.execute("BEGIN IMMEDIATE")
        try:
            connection.execute("""CREATE TABLE IF NOT EXISTS path_reconciliation(
              plan_sha TEXT, old_path TEXT, new_path TEXT, kind TEXT, reason TEXT,
              original_state TEXT, old_record_json TEXT, native_receipt_sha TEXT,
              PRIMARY KEY(plan_sha,old_path))""")
            # Validate every affected preimage and destination before any change.
            for action in plan["actions"]:
                if action["kind"]=="unchanged":continue
                p=action["preimage"];a=action["old"]
                row=connection.execute("select size,mtime,sha,state from files where path=?",(a,)).fetchone()
                if row!=(p["size"],p["mtime"],p["sha"],p["state"]):raise Refused("stale database preimage")
                if action["new"] and connection.execute("select 1 from files where path=? collate nocase",(action["new"],)).fetchone():
                    raise Refused("destination occupied")
            for action in plan["actions"]:
                if action["kind"]=="unchanged":continue
                p=action["preimage"];a=action["old"];b=action["new"]
                connection.execute("INSERT INTO path_reconciliation VALUES(?,?,?,?,?,?,?,?)",
                    (plan["planSha"],a,b,action["kind"],action["reason"],p["state"],json.dumps(p,sort_keys=True),receipt))
                if action["kind"]=="relocate":
                    connection.execute("UPDATE files SET path=? WHERE path=?",(b,a))
                elif p["state"]=="pending":
                    connection.execute("UPDATE files SET state='relocation_review_hold' WHERE path=?",(a,))
            if gate()!=receipt:raise Refused("authority changed")
            connection.commit()
        except BaseException:
            connection.rollback();raise
    return {"state":"path_reconcile_committed","planSha":plan["planSha"],"nativeReceiptSha":receipt,
            "relocated":sum(a["kind"]=="relocate" for a in plan["actions"]),"held":sum(a["kind"]=="hold" for a in plan["actions"]),
            "newPendingReview":len(plan["newReviewOnly"]),"productsWritten":0,"filesDeleted":0}
