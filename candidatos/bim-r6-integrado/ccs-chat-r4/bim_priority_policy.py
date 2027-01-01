"""Advisory priority overlay. Consumes already revalidated R11 jobs; never acts."""
from pathlib import Path
import json, hashlib, re, os, tempfile
from copy import deepcopy
ROLES=('PLAYER','ROBOFICINA','BIM')
HEX=re.compile(r'[0-9a-f]{64}\Z')
NATIVE=re.compile(r'local-[0-9a-f]{64}\Z')
SCHEMA='bim.advisory-priority/1'
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def policy(bindings):
    """Bindings provided by explicit authorized registry reconciliation, NOT name heuristics."""
    if not isinstance(bindings,dict) or set(bindings)!=set(ROLES):raise ValueError('roles')
    seen=set()
    for role,v in bindings.items():
        if v is None:continue
        if not isinstance(v,dict) or set(v)!={'nativeProjectId','registrationDigest'} or not NATIVE.fullmatch(str(v['nativeProjectId'])) or not HEX.fullmatch(str(v['registrationDigest'])) or v['nativeProjectId'] in seen:raise ValueError('binding')
        seen.add(v['nativeProjectId'])
    return {'schema':SCHEMA,'bindings':deepcopy(bindings),'priorityOrder':list(ROLES)}

def plan(config,jobs,verify_learning=None):
    """verify_learning(role, verified_job) is an injected independent reader, not an authority.
    It must return a CURRENT native acceptance result or None; review/plan/registration receipts
    alone are ineligible. Output only offers metadata to downstream review, not ingestion."""
    if config!=policy(config['bindings']):raise ValueError('policy changed')
    if not isinstance(jobs,list):raise ValueError('jobs')
    bindings=config['bindings'];tier={};missing=[]
    identities={}
    for j in jobs:
        if not isinstance(j,dict) or not isinstance(j.get('id'),str):raise ValueError('job')
        if j['id'] in identities:raise ValueError('duplicate job')
        identities[j['id']]=j
    for role in ROLES:
        binding=bindings[role]
        match=[j for j in jobs if binding and j.get('managedReadOnly') is True and j.get('authority')=='none_currently_verified' and j.get('objectiveComplete') is False and j.get('executionConfirmed') is False and j.get('nativeProjectId')==binding['nativeProjectId'] and j.get('registrationDigest')==binding['registrationDigest']]
        if len(match)==1:tier[match[0]['id']]=role
        else:missing.append({'role':role,'reason':'identity_not_currently_verified'})
    # Stable priority ordering; nonpriority jobs retain existing order. No filtering.
    rows=sorted(deepcopy(jobs),key=lambda j:ROLES.index(tier[j['id']]) if j['id'] in tier else len(ROLES))
    offers=[];seen=set()
    if verify_learning:
        for j in rows:
            role=tier.get(j['id'])
            if not role:continue
            e=verify_learning(role,j)
            # Positive proof only; old or unrelated revisions cannot pass by matching label.
            if not isinstance(e,dict) or set(e)!={'schema','projectId','registrationDigest','receiptSha','revisionSha','proofSha','verifiedCurrent','acceptanceVerified','exportAuthorized','reviewOnly'}:continue
            if e['schema']!='bim.independent-learning-evidence/1' or e['projectId']!=j['nativeProjectId'] or e['registrationDigest']!=j['registrationDigest'] or any(e[k] is not True for k in ('verifiedCurrent','acceptanceVerified','exportAuthorized')) or e['reviewOnly'] is not False or not all(HEX.fullmatch(str(e[k])) for k in ('receiptSha','revisionSha','proofSha')):continue
            key=digest({'projectId':e['projectId'],'receiptSha':e['receiptSha'],'revisionSha':e['revisionSha'],'proofSha':e['proofSha']})
            if key in seen:continue
            seen.add(key);offers.append({'id':key,'role':role,'projectId':e['projectId'],'receiptSha':e['receiptSha'],'revisionSha':e['revisionSha'],'proofSha':e['proofSha'],'next':'offer_metadata_for_MOTRIZ_and_related_learning_review','ingested':False,'dispatches':0})
    return {'schema':'bim.advisory-priority-view/1','rows':rows,'priorityRoles':tier,'missingPriority':missing,'learningOffers':offers,'sourceChanges':0,'dispatches':0,'grantsCreated':0,'objectiveCompletionClaimed':False}

def save_policy(path,config):
    """Explicit config persistence at caller-owned path, never native tasks/receipt state."""
    p=Path(path)
    if p.name!='priority-policy-v1.json' or p.parent.resolve()!=p.parent.absolute() or p.is_symlink() or not p.parent.is_dir():raise ValueError('policy path')
    if config!=policy(config['bindings']):raise ValueError('policy')
    new=json.dumps(config,sort_keys=True,indent=2).encode()+b'\n'
    # Idempotent, serialized CAS; no parallel writer or leftover temp.
    lock=p.with_suffix('.lock')
    handle=lock.open('xb')
    try:
        if p.exists() and p.read_bytes()==new:return False
        with tempfile.NamedTemporaryFile(dir=p.parent,prefix='.priority-',delete=False) as f:
            t=Path(f.name)
            try:f.write(new);f.flush();os.fsync(f.fileno())
            except BaseException:
                f.close();t.unlink(missing_ok=True);raise
        try:os.replace(t,p)
        finally:t.unlink(missing_ok=True)
    finally:
        handle.close();lock.unlink()
    return True

def load_policy(path):
    p=Path(path)
    if p.name!='priority-policy-v1.json' or p.is_symlink() or p.parent.resolve()!=p.parent.absolute() or not p.is_file() or p.stat().st_size>16384:raise ValueError('policy file')
    c=json.loads(p.read_bytes())
    if c!=policy(c['bindings']):raise ValueError('policy changed')
    return c
