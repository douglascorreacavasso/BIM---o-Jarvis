"""BIM proposes exact source-review requests, never grants, never edits RIP, never execs a package."""
import hashlib,json,os,re,time,stat,uuid
from pathlib import Path
POLICY_SHA=None  # operator-supplied trusted policy pin; no public production identity
HEX=re.compile(r"[a-f0-9]{64}\Z")
ID=re.compile(r"local-[a-f0-9]{64}\Z")
def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(x):return json.dumps(x,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def digest(x):return sha(encoded(x))
def read(f,maxn=2_000_000):
    f=Path(f);s=f.lstat()
    if f.is_symlink() or f.resolve()!=f or not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or getattr(s,"st_file_attributes",0)&0x400 or not 0<s.st_size<=maxn:raise ValueError("noncanonical file")
    b=f.read_bytes();t=f.lstat()
    if len(b)!=s.st_size or (s.st_ino,s.st_mtime_ns,s.st_size)!=(t.st_ino,t.st_mtime_ns,t.st_size):raise ValueError("concurrent file")
    return b
def safe_dir(f):
    f=Path(f);s=f.lstat()
    if f.is_symlink() or f.resolve()!=f or not f.is_dir() or getattr(s,"st_file_attributes",0)&0x400:raise ValueError("noncanonical root")
    return f
def read_json(f,maxn=2_000_000):
    return json.loads(read(f,maxn))
def safe_rel(x):
    if not isinstance(x,str) or len(x)>220 or not all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,89}",p) and not p.endswith(".") and not re.match(r"^(dados|saida|data|outputs?|credentials?|secrets?|weights?|profiles?|photos?|private|restricted|id_rsa|con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)",p,re.I) for p in x.split("/")):raise ValueError("path scope")
    return x
def path(root,rel,missing=False):
    cur=root
    for i,x in enumerate(safe_rel(rel).split("/")):
        cur=cur/x
        try:s=cur.lstat()
        except FileNotFoundError:
            if missing:return None
            raise
        if cur.resolve()!=cur or cur.is_symlink() or getattr(s,"st_file_attributes",0)&0x400:raise ValueError("redirected path")
    return cur
def base_digest(root,a):
    safe_dir(root)
    replace=[];adds=[];deps=[]
    for x in a["files"]:
        if x["action"]=="add":
            if path(root,x["path"],True) is not None:raise ValueError("addition not absent")
            adds.append(x["path"])
        elif x["action"]=="replace":
            b=read(path(root,x["path"]),16*1024*1024)
            if sha(b)!=x["before_sha256"]:raise ValueError("base preimage")
            replace.append({"path":x["path"],"sha256":sha(b),"bytes":len(b)})
        else:raise ValueError("action")
    for n,h in a["dependencies"].items():
        b=read(path(root,n),16*1024*1024)
        if sha(b)!=h:raise ValueError("base dep")
        deps.append({"path":n,"sha256":h,"bytes":len(b)})
    for n in a["absentDirectories"]:
        if path(root,n,True) is not None:raise ValueError("dir not absent")
    return digest({"replacements":replace,"adds":adds,"dependencies":deps,"absentDirectories":a["absentDirectories"]})
def native_root(history,id,registration):
    rows=json.loads(history)
    matches=[x for x in rows if x.get("op") in ("Projeto aberto","Projeto reaberto") and isinstance(x.get("root"),str) and "local-"+sha(os.path.abspath(x["root"]).lower().encode())==id and digest(x)==registration]
    if len(matches)<1:raise ValueError("registration not verified")
    return safe_dir(Path(matches[0]["root"]))
def current_request(rip,id,row):
    f=rip/"project-dialogue-v1"/(sha(id.encode())+".json")
    b=read(f)
    if sha(b)!=row.get("dialogueSha"):raise ValueError("dialogue drift")
    q=json.loads(b)
    s=q.get("pending");o=[o for o in q.get("objectives",[]) if isinstance(s,dict) and o.get("requestId")==s.get("requestId")]
    if q.get("schema")!="rip.project-dialogue/1" or q.get("projectId")!=id or not isinstance(s,dict) or s.get("route")!="improve" or s.get("phase")!="prepared" or q.get("selectedId")!=s.get("requestId") or any(s.get(k) for k in ("handoffId","planToken","opNonce","nativeRoot")) or len(o)!=1 or o[0].get("archived") or o[0].get("lastReceipt") or o[0].get("receiptHistory"):raise ValueError("request not fresh prepared")
    return s,sha(b)
def grant_wait(rip,scope,pd):
    default={"state":"awaiting_review_grant","reason":"no_matching_native_review_grant","receiptVerified":False}
    try:
        g=read_json(rip/"source-patch-review-grants-v1.json")
        if g.get("schema")!="rip.source-patch-review-grant-ledger/1":return default
        events=[]
        for item in g["events"]:
            e=item["event"]
            if item["digest"]!=digest(e):raise ValueError("grant audit integrity")
            if e.get("scope")==scope and e.get("proposalDigest")==pd:events.append(e)
        if not events:return default
        e=events[-1];state=e.get("state")
        if state=="claimed":return {"state":"claimed_review_uncertain_hold","reason":"claim_without_committed_receipt_no_replay","receiptVerified":False}
        if state=="authorized" and e["expiresAt"]>=time.time()*1000:return {"state":"waiting_native_review_receipt","reason":"grant_audit_present_session_liveness_not_verified","receiptVerified":False}
        return {"state":"awaiting_review_grant","reason":"native_grant_"+str(state) if state not in ("authorized","claimed") else "native_grant_expired","receiptVerified":False}
    except FileNotFoundError:return default
def observe_receipt(rip,scope,pd,root,a):
    rfile=rip/"source-patch-review-v1.json";gfile=rip/"source-patch-review-grants-v1.json"
    try: rb=read(rfile);r=json.loads(rb)
    except FileNotFoundError:return grant_wait(rip,scope,pd)
    if r.get("schema")!="rip.source-patch-review-ledger/1" or not isinstance(r.get("receipts"),list) or len(r["receipts"])>256:raise ValueError("receipt ledger")
    candidates=[]
    for rc in r["receipts"]:
        v=rc.get("record",{})
        if v.get("projectId")==scope["projectId"] and v.get("requestId")==scope["requestId"]:candidates.append((rc,v))
    if not candidates:return grant_wait(rip,scope,pd)
    if len(candidates)!=1:raise ValueError("duplicate review receipt")
    rc,v=candidates[0]
    if rc.get("receiptId")!="source-patch-"+digest(v) or v.get("schema")!="rip.source-patch-review-receipt/1" or any(v.get(k)!=scope[k] for k in ("projectId","requestId","objectiveSha","dialogueSha","policySha","archiveSha","manifestSha")) or v.get("reviewOnly") is not True or any(v.get(k) is not False for k in ("executionConfirmed","objectiveComplete","productionPromotion")) or rc.get("dialogueSha")!=v.get("dialogueSha") or rc.get("authorityDigest")!=v.get("authorityDigest") or v.get("baseDigest")!=base_digest(root,a):raise ValueError("receipt stale/integrity")
    grant=v.get("grantId")
    if grant:
        gb=read(gfile);g=json.loads(gb)
        if g.get("schema")!="rip.source-patch-review-grant-ledger/1" or not isinstance(g.get("events"),list) or len(g["events"])>512:raise ValueError("grant ledger")
        events=[]
        for item in g["events"]:
            e=item["event"]
            if item["digest"]!=digest(e):raise ValueError("grant digest")
            if e.get("grantId")==grant:events.append(e)
        states=[e.get("state") for e in events]
        if states not in (["authorized","claimed"],["authorized","claimed","consumed"],["authorized","claimed","reconciled_consumed"]):raise ValueError("grant lifecycle")
        if any(e.get("scope")!=scope or e.get("proposalDigest")!=pd or e.get("schema")!="rip.source-patch-review-grant/1" or e.get("reviewOnly") is not True or any(e.get(k) is not False for k in ("executionConfirmed","objectiveComplete","productionPromotion")) or e.get("issuedAt")!=events[0]["issuedAt"] or e.get("expiresAt")!=events[0]["expiresAt"] or type(e.get("at")) is not int or not 0<=e["at"]<=9007199254740991 for e in events) or v.get("proposalDigest")!=pd or any(e.get("receiptId") is not None for e in events[:2]) or any(type(x) is not int or not 0<=x<=9007199254740991 for x in (events[0]["issuedAt"],events[0]["expiresAt"],rc["at"])) or not events[0]["issuedAt"]<=events[0]["at"]<=events[1]["at"]<=rc["at"]<=events[0]["expiresAt"] or events[0]["expiresAt"]-events[0]["issuedAt"]!=900000:raise ValueError("grant not consumed exactly")
        if len(events)==2:
            if read(gfile)!=gb or read(rfile)!=rb:raise ValueError("ledger changed")
            return {"state":"native_review_reconciliation_pending","reason":"committed_receipt_without_terminal_no_replay","receiptVerified":False}
        terminal=events[-1]
        if terminal.get("receiptId")!=rc["receiptId"] or terminal["at"]<rc["at"]:raise ValueError("terminal receipt")
        if terminal["state"]=="consumed" and terminal["at"]>events[0]["expiresAt"]:raise ValueError("expired grant")
        if terminal["state"]=="reconciled_consumed" and (terminal.get("priorReceiptAt")!=rc["at"] or terminal.get("claimedEventDigest")!=digest(events[1]) or terminal.get("receiptEntryDigest")!=digest(rc)):raise ValueError("reconciliation evidence")
        if read(gfile)!=gb:raise ValueError("grant ledger changed")
    elif v.get("proposalDigest"):raise ValueError("orphan proposal")
    if read(rfile)!=rb:raise ValueError("receipt ledger changed")
    return {"state":"native_review_receipt_verified","receiptVerified":True,"receiptId":rc["receiptId"],"baseDigest":v["baseDigest"],"scopeDigest":pd,"reviewOnly":True,"executionConfirmed":False,"objectiveComplete":False,"productionPromotion":False,"criteriaAccepted":0,"archiveBytesRecheckedByBIM":False}
def cycle(stage,rip,native,observed,policy_sha=POLICY_SHA):
    """One BIM-owned proposal projection; no RIP writes. Test-only policy_sha injected by harness."""
    stage=safe_dir(Path(stage));rip=safe_dir(Path(rip));native=safe_dir(Path(native))
    status=read_json(stage/"status.json",200_000)
    if status.get("schema")!="bim-motriz-supervisor/1" or status.get("enabled") is not True or not -5<=time.time()-status["updated"]<=95 or (stage/"proactivity-stop.flag").exists():return {"state":"guarded","dispatches":0,"proposals":[]}
    pb=read(native/"rip-source-patch-policies.json")
    if not isinstance(policy_sha,str) or not HEX.fullmatch(policy_sha) or sha(pb)!=policy_sha:raise ValueError("policy pin missing or mismatched")
    policies=json.loads(pb)
    if policies.get("schema")!="rip.source-patch-policies/1":raise ValueError("policy schema")
    if observed.get("schema")!="rip.native-supervision-observation/11" or observed.get("verifiedNativeObservation") is not True or observed.get("dispatches")!=0 or observed.get("authorityCreated") is not False:raise ValueError("observation")
    hfile=rip/"oficina.json";history=read(hfile);proposals=[];states=[];dialogues=[]
    for a in policies["policies"]:
        id=a["projectId"]
        try:
            if not ID.fullmatch(id) or a.get("schema")!="rip.source-patch-policy/1":raise ValueError("policy")
            rows=[v for v in observed["objectives"].values() if v.get("id")==id and v.get("registered") is True and v.get("authority")=="none_currently_verified"]
            if len(rows)!=1:continue
            row=rows[0];s,dh=current_request(rip,id,row);root=native_root(history,id,row["registration"]["eventSha"])
            if root.name.lower()!=a["rootName"].lower():raise ValueError("identity")
            scope={"kind":"source_patch_review_only","projectId":id,"requestId":s["requestId"],"objectiveSha":sha(s["text"].encode()),"dialogueSha":dh,"policySha":digest(a),"archiveSha":a["packageSha"],"manifestSha":a["manifestSha"]}
            pd=digest(scope);proposals.append({"scope":scope,"proposalDigest":pd});dialogues.append((id,dh))
            try: x=observe_receipt(rip,scope,pd,root,a)
            except (OSError,ValueError,KeyError,TypeError):x={"state":"receipt_unverified_replan","reason":"native_receipt_grant_or_base_stale","receiptVerified":False}
            states.append({"projectId":id,"requestId":s["requestId"],**x,"dispatches":0,"objectiveComplete":False,"executionConfirmed":False})
        except (OSError,ValueError,KeyError,TypeError):states.append({"projectId":id,"state":"awaiting_fresh_native_objective","reason":"missing_or_stale_prepared_selection","receiptVerified":False,"dispatches":0,"objectiveComplete":False})
    if read(hfile)!=history or read(native/"rip-source-patch-policies.json")!=pb or any(sha(read(rip/"project-dialogue-v1"/(sha(id.encode())+".json")))!=dh for id,dh in dialogues):raise ValueError("concurrent observation")
    # One deterministic proposal file, no copies by repeated tick. Never includes ZIP path, project data, grant or execution request.
    f=stage/"source-patch-proposals-v1.json";new=encoded({"schema":"bim.rip-source-patch-proposals/1","proposals":proposals})
    try: old=read(f)
    except FileNotFoundError:old=None
    if old!=new:
        lock=stage/"source-patch-proposals-v1.json.lock";tmp=stage/("source-patch-proposals-"+uuid.uuid4().hex+".tmp")
        lk=lock.open("xb")
        try:
                try:current=read(f)
                except FileNotFoundError:current=None
                if current!=old:raise ValueError("CAS")
                with tmp.open("xb") as x:x.write(new);x.flush();os.fsync(x.fileno())
                os.replace(tmp,f)
        finally:
            lk.close()
            if tmp.exists():tmp.unlink()
            lock.unlink()
    return {"schema":"bim.rip-source-patch-bridge/1","state":"observed_review_proposals","proposals":states,"dispatches":0,"grantsCreated":0,"sourceChanges":0,"objectiveComplete":False}
