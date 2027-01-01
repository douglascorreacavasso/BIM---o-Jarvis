"""Candidate protocol. No process termination, signals, filesystem mutation or CLI.

Only the native control host can issue requests; production host must authenticate
approval and bind exact worker/scope, lock and DB. Test fixtures do not authorize live use.
"""
from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3

HEX=re.compile(r"[a-f0-9]{64}")
BOUNDARIES={"directory_committed","file_committed","before_product","before_resource_sleep","after_resource_sleep","before_start"}
ACTIVE={"pause_requested","checkpoint_committed"}
class Refused(ValueError): pass

def sha(s): return hashlib.sha256(json.dumps(s,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def digest(v): return type(v) is str and HEX.fullmatch(v) is not None
def require_hash(v):
    if not digest(v):raise Refused("invalid native identity")
    return v

@dataclass(frozen=True)
class Worker:
    scope_sha:str
    binary_sha:str
    instance_sha:str   # host nonce bound to PID + creation time; not PID alone
    def __post_init__(self):
        for s in (self.scope_sha,self.binary_sha,self.instance_sha):require_hash(s)

def initialize(c):
    if c.in_transaction:raise Refused("no initialization inside current file transaction")
    c.execute("""CREATE TABLE IF NOT EXISTS cooperative_pause_v1(
        scope_sha TEXT PRIMARY KEY, worker_sha TEXT NOT NULL, instance_sha TEXT NOT NULL,
        request_sha TEXT NOT NULL, approval_sha TEXT NOT NULL, state TEXT NOT NULL,
        boundary TEXT, checkpoint_sha TEXT, resume_approval_sha TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS cooperative_pause_seen_v1(
       request_sha TEXT PRIMARY KEY, scope_sha TEXT NOT NULL, worker_sha TEXT NOT NULL,
       instance_sha TEXT NOT NULL, approval_sha TEXT NOT NULL)""")
    c.commit()

def row(c,scope):
    return c.execute("""SELECT worker_sha,instance_sha,request_sha,approval_sha,state,
          boundary,checkpoint_sha,resume_approval_sha FROM cooperative_pause_v1
          WHERE scope_sha=?""",(scope,)).fetchone()

def native_authority(verify,action,worker,request_sha,checkpoint_sha=None):
    """Injection point for trusted *native* host. Never pass renderer-supplied verification."""
    p=verify(action,worker,request_sha,checkpoint_sha)
    if not isinstance(p,dict) or p.get("scopeBound") is not True or p.get("explicitApproval") is not True or not digest(p.get("approvalSha")):
        raise Refused("native control approval absent")
    if action=="resume" and (p.get("workerAbsent") is not True or p.get("leaseHeld") is not True or p.get("reconciliationApproved") is not True):
        raise Refused("resume requires verified quiescence and reconciliation")
    return p["approvalSha"]

def request_pause(c,worker,request_sha,verify):
    """Durable, native-approved one-shot request; do not touch source or product files."""
    require_hash(request_sha)
    approval=native_authority(verify,"pause",worker,request_sha)
    if c.in_transaction:raise Refused("transaction active")
    c.execute("BEGIN IMMEDIATE")
    try:
        old=row(c,worker.scope_sha)
        if old and old[2]==request_sha:
            if old[0:2]!=(worker.binary_sha,worker.instance_sha) or old[3]!=approval:raise Refused("request replay mismatch")
            c.commit();return old[4]
        if old and old[4] in ACTIVE:raise Refused("another request pending; preserve it")
        if c.execute("SELECT 1 FROM cooperative_pause_seen_v1 WHERE request_sha=?",(request_sha,)).fetchone():
            raise Refused("retired request replay")
        c.execute("INSERT INTO cooperative_pause_seen_v1 VALUES(?,?,?,?,?)",
                  (request_sha,worker.scope_sha,worker.binary_sha,worker.instance_sha,approval))
        # Revalidate explicit native approval right before durable commit.
        if native_authority(verify,"pause",worker,request_sha)!=approval:raise Refused("authority changed")
        c.execute("""INSERT INTO cooperative_pause_v1 VALUES(?,?,?,?,?,'pause_requested',NULL,NULL,NULL)
                        ON CONFLICT(scope_sha) DO UPDATE SET worker_sha=excluded.worker_sha,
                        instance_sha=excluded.instance_sha,request_sha=excluded.request_sha,
                        approval_sha=excluded.approval_sha,state='pause_requested',
                        boundary=NULL,checkpoint_sha=NULL,resume_approval_sha=NULL""",
                  (worker.scope_sha,worker.binary_sha,worker.instance_sha,request_sha,approval))
        c.commit();return "pause_requested"
    except BaseException:c.rollback();raise

def boundary(c,worker,where,checkpoint_state_sha,verify_request):
    """Called by worker with its exact native lease still held and no active transaction.

    Returns receipt dict if work must stop cooperatively. Caller MUST close SQLite
    and release worker lock through ordinary finally/return. Never reports worker gone.
    A pre-product boundary leaves prepared work pending, no append/no update.
    No boundary between product append and its SQLite commit.
    """
    require_hash(checkpoint_state_sha)
    if where not in BOUNDARIES or c.in_transaction:raise Refused("unsafe boundary")
    c.execute("BEGIN IMMEDIATE")
    try:
        old=row(c,worker.scope_sha)
        if not old or old[4]=="resumed":
            c.commit();return None
        if old[0:2]!=(worker.binary_sha,worker.instance_sha):raise Refused("pause belongs to another instance; halt/review")
        if old[4] not in ACTIVE:raise Refused("unrecognized pause state")
        if verify_request(worker,old[2],old[3]) is not True:raise Refused("native request authority not verified")
        if old[4]=="checkpoint_committed":
            receipt=old[6];where=old[5]
        else:
            receipt=sha({"schema":"bim.worker-pause/1","scope":worker.scope_sha,"worker":worker.binary_sha,
                         "instance":worker.instance_sha,"request":old[2],"approval":old[3],
                         "safeBoundary":where,"committedState":checkpoint_state_sha})
            c.execute("""UPDATE cooperative_pause_v1 SET state='checkpoint_committed',boundary=?,checkpoint_sha=?
                         WHERE scope_sha=? AND state='pause_requested'""",(where,receipt,worker.scope_sha))
        c.commit()
        return {"state":"checkpoint_committed","requestSha":old[2],"receiptSha":receipt,
                "boundary":where,"workerAbsent":False,"resumeAuthorized":False}
    except BaseException:c.rollback();raise

def launch_decision(c,scope_sha):
    """Supervisor calls BEFORE ANY launch/relaunch decision. Missing schema is HOLD,
    never a false released request. No known pause is not blanket launch authorization.
    """
    require_hash(scope_sha)
    try:r=row(c,scope_sha)
    except sqlite3.Error:return {"allow":False,"reason":"pause_protocol_unavailable"}
    if not r:return {"allow":True,"reason":"no_record_check_existing_guards"}
    if r[4]!="resumed":return {"allow":False,"reason":r[4],"requestSha":r[2],"receiptSha":r[6]}
    return {"allow":True,"reason":"resume_authorized_check_existing_guards"}

def resume(c,worker,request_sha,receipt_sha,verify):
    require_hash(request_sha);require_hash(receipt_sha)
    if c.in_transaction:raise Refused("transaction active")
    approval=native_authority(verify,"resume",worker,request_sha,receipt_sha)
    c.execute("BEGIN IMMEDIATE")
    try:
        old=row(c,worker.scope_sha)
        if not old or old[0:3]!=(worker.binary_sha,worker.instance_sha,request_sha) or old[6]!=receipt_sha:
            raise Refused("wrong paused instance/request/receipt")
        if old[4]=="resumed":
            if old[7]!=approval:raise Refused("different resume authority")
            c.commit();return "resumed"
        if old[4]!="checkpoint_committed":raise Refused("checkpoint not committed")
        if native_authority(verify,"resume",worker,request_sha,receipt_sha)!=approval:
            raise Refused("resume verification changed")
        c.execute("UPDATE cooperative_pause_v1 SET state='resumed',resume_approval_sha=? WHERE scope_sha=?",
                  (approval,worker.scope_sha))
        c.commit();return "resumed"
    except BaseException:c.rollback();raise
