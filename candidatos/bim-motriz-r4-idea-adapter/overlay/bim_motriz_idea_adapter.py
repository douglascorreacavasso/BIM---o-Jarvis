"""BIM metadata-only MOTRIZ R4 objective adapter (no code execution/admission)."""
import hashlib,json,math,re,time,urllib.request,urllib.error
from pathlib import Path
from bim_objective_plan import decide
HEX=re.compile(r"[a-f0-9]{64}\Z")
OID=re.compile(r"[a-z][a-z0-9-]{2,79}\Z")
PREFIX="/api/supermotor/processor/"
ROUTES={"status","propor-ideia-estrutural","recibo-ideia-estrutural","planejar-ideia-estrutural"}
STATES=("descoberto","selecionado","melhorado","testado","aprovado","registrado","publicado")
FINAL_IDEA={"awaiting_semantic_contract","proposal_for_review","abstained_no_exact_native_proposal"}
def hexok(x):return isinstance(x,str) and HEX.fullmatch(x) is not None
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate metadata key")
        out[k]=v
    return out
def doc(path,maxbytes=16_000_000):
    p=Path(path)
    if not p.exists():return None
    if p.resolve()!=p or p.is_symlink() or not p.is_file() or getattr(p.lstat(),"st_file_attributes",0)&0x400 or not 0<p.stat().st_size<=maxbytes:raise ValueError("metadata file invalid")
    with p.open("r",encoding="utf-8-sig") as f:return json.load(f,object_pairs_hook=unique_pairs)
def checked(obj,schema,fields):
    if not isinstance(obj,dict) or set(obj)!=set(fields)|{"schema","sha256"} or obj["schema"]!=schema or not hexok(obj["sha256"]) or digest({k:v for k,v in obj.items() if k!="sha256"})!=obj["sha256"]:raise ValueError("authorization digest or schema invalid")
    return obj
def grants(stage,now=time.time):
    p=Path(stage)/"motriz-idea-objectives.json"
    d=doc(p,256000)
    if d is None:return {}
    checked(d,"bim-motriz-idea-objectives/1",("objectives",))
    if not isinstance(d["objectives"],list) or len(d["objectives"])>100:raise ValueError("objective count")
    result={}
    for g in d["objectives"]:
        checked(g,"bim-motriz-idea-grant/1",("objective_id","candidate_id","native_receipt_sha256","confirmed","scope","purpose","contract_complete","issued_at","expires_at"))
        i=g["objective_id"]
        if not isinstance(i,str) or not OID.fullmatch(i) or i in result or not all(hexok(g[k]) for k in ("candidate_id","native_receipt_sha256")) or g["confirmed"] is not True or g["scope"]!="metadata-only" or g["purpose"]!="structural-idea-review" or type(g["contract_complete"]) is not bool:raise ValueError("objective grant invalid")
        if not all(type(g[k]) in (int,float) and math.isfinite(g[k]) for k in ("issued_at","expires_at")) or not 0<g["expires_at"]-g["issued_at"]<=86400 or not g["issued_at"]-5<=now()<=g["expires_at"]:continue
        result[i]=g
    return result
def native_row(root,sid):
    d=doc(Path(root)/"ledger.json")
    if not isinstance(d,dict) or set(d)!={"schema","events"} or d["schema"]!=1 or not isinstance(d["events"],list) or len(d["events"])>100000:raise ValueError("native ledger invalid")
    prev="0"*64;rows={}
    for e in d["events"]:
        if not isinstance(e,dict) or set(e)!={"id","state","evidence","prev","event_sha256"} or e["prev"]!=prev or not hexok(e["id"]) or digest({k:v for k,v in e.items() if k!="event_sha256"})!=e["event_sha256"]:raise ValueError("native ledger chain invalid")
        i=e["id"];st=e["state"];ev=e["evidence"];old=rows.get(i)
        if not isinstance(ev,dict):raise ValueError("native evidence invalid")
        if st=="descoberto":
            if old:raise ValueError("duplicate candidate")
            rows[i]={"state":st,"metadata":ev,"last_evidence":ev}
        elif st=="hold":
            if not old or old["state"]=="hold":raise ValueError("invalid hold")
            rows[i]=dict(old,state=st,last_evidence=ev,resume_state=old["state"])
        elif st in STATES:
            if not old:raise ValueError("invalid transition")
            if old["state"]=="hold":
                if st!=old.get("resume_state") or ev.get("resume_confirmed") is not True:raise ValueError("invalid resume")
            elif STATES.index(st)!=STATES.index(old["state"])+1:
                receipt=ev.get("review_receipt")
                if not (old["state"]=="selecionado" and st=="testado" and old["metadata"].get("kind")=="contract" and ev.get("review_only") is True and ev.get("factory_verified") is True and ev.get("fixture_only") is True and isinstance(receipt,dict) and digest(receipt)==ev.get("receipt_sha256") and receipt.get("candidate_id")==i and all(receipt.get(k) is False for k in ("registered","activated","published")) and type(ev.get("checks")) is int and type(ev.get("passed_checks")) is int and 0<ev["checks"]==ev["passed_checks"]<=100):raise ValueError("invalid contract test transition")
            rows[i]=dict(old,state=st,last_evidence=ev)
        else:raise ValueError("unknown native state")
        prev=e["event_sha256"]
    return prev,rows.get(sid)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
class Native:
    def __init__(self,base="http://127.0.0.1:8765"):
        if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}",base):raise ValueError("native origin only")
        self.base=base;self.op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self,route,body=None,token=None):
        if route not in ROUTES or (route=="status")!=(body is None):raise ValueError("route denied")
        hdr={"Content-Type":"application/json"}
        if body is not None:
            if not isinstance(token,str) or not 1<=len(token)<=256 or any(ord(x)<32 for x in token):raise ValueError("csrf unavailable")
            hdr.update({"Origin":self.base,"X-CAIN-CSRF":token})
        q=urllib.request.Request(self.base+PREFIX+route,data=json.dumps(body).encode() if body is not None else None,headers=hdr)
        with self.op.open(q,timeout=45 if body else 5) as f:
            raw=f.read(262145)
            if len(raw)>262144:raise ValueError("native response too large")
            return json.loads(raw,object_pairs_hook=unique_pairs)
def verified_ticket(x,g,host):
    if not isinstance(x,dict) or x.get("state")!="idea_review_required" or x.get("queue_unchanged") is not True or not all(x.get(k) is False for k in ("registered","activated","published")) or not all(hexok(x.get(k)) for k in ("receipt_sha256","idea_event_sha256")):raise ValueError("native receipt invalid")
    t=x.get("ticket")
    if not isinstance(t,dict) or t.get("schema")!="motriz-structural-idea/1" or t.get("state")!="idea_review_required" or digest(t)!=x["receipt_sha256"] or t.get("candidate_id")!=g["candidate_id"] or t.get("native_receipt_sha256")!=g["native_receipt_sha256"] or t.get("idea_id")!=digest(["motriz-structural-idea/1",g["candidate_id"],g["native_receipt_sha256"]]) or t.get("host_authorization_sha256")!=host or not hexok(t.get("source_queue_head")) or not all(t.get(k) is False for k in ("code_read","code_executed","motor_created","registered","activated","published","campaign_authorized")):raise ValueError("ticket identity/safety invalid")
    s=t.get("source",{})
    if s.get("origin")!="proprio" or s.get("authorized_metadata") is not True or s.get("rights_for_execution_verified") is not False:raise ValueError("receipt source invalid")
    return {"receipt_sha256":x["receipt_sha256"],"idea_id":t["idea_id"],"event_sha256":x["idea_event_sha256"]}
def verified_plan(x,g,ticket,descriptor):
    if not isinstance(x,dict) or x.get("queue_unchanged") is not True:raise ValueError("plan status invalid")
    p=x.get("plan")
    if not isinstance(p,dict) or p.get("schema")!="motriz-structural-idea-plan/1" or p.get("candidate_id")!=g["candidate_id"] or p.get("idea_id")!=ticket["idea_id"] or p.get("ticket_sha256")!=ticket["receipt_sha256"] or p.get("status") not in FINAL_IDEA or p.get("descriptor_sha256")!=descriptor or not hexok(p.get("plan_sha256")) or digest({k:v for k,v in p.items() if k!="plan_sha256"})!=p["plan_sha256"] or not all(p.get(k) is False for k in ("motor_created","code_read","code_executed","registered","activated","published","factory_execution_claimed")):raise ValueError("plan proof invalid")
    if p["status"]=="proposal_for_review":
        if not isinstance(p.get("proposal"),dict) or p["proposal"].get("buildable") is not False or not hexok((p.get("cain_receipt") or {}).get("receipt")) or not isinstance(p.get("factory_review_requests"),list) or {q.get("factory") for q in p["factory_review_requests"]}!={"Regras","Formulas","Receitas","Metacognicao"} or len(p["factory_review_requests"])!=4 or any(q.get("state")!="requested_not_executed" for q in p["factory_review_requests"]):raise ValueError("proposal lacks verified metadata")
    elif p.get("proposal") is not None or (p["status"]=="awaiting_semantic_contract" and p.get("cain_receipt") is not None):raise ValueError("invalid abstention")
    return {"state":p["status"],"plan_sha256":p["plan_sha256"],"descriptor_sha256":descriptor,"catalog_sha256":p.get("catalog_sha256")}
def cycle(g,root,client,previous=None,*,dispatch=False,now=time.time):
    """One native objective cycle, explicit local grant, no raw candidate source reads."""
    previous=previous or {}
    sid=g["candidate_id"];rid=g["native_receipt_sha256"]
    def out(state,**kw):
        return {"schema":"bim-motriz-idea-cycle/1","objective_id":g["objective_id"],"candidate_id":sid,"grant_sha256":g["sha256"],"state":state,"objective_complete":False,"registered":False,"activated":False,"published":False,"execution_authorized":False,"source_changes":0,**kw}
    try:
        checked(g,"bim-motriz-idea-grant/1",("objective_id","candidate_id","native_receipt_sha256","confirmed","scope","purpose","contract_complete","issued_at","expires_at"))
        if g.get("scope")!="metadata-only" or g.get("purpose")!="structural-idea-review" or g.get("confirmed") is not True or type(g.get("contract_complete")) is not bool or not OID.fullmatch(g["objective_id"]) or not hexok(sid) or not hexok(rid) or not all(type(g[k]) in (int,float) and math.isfinite(g[k]) for k in ("issued_at","expires_at")) or not 0<g["expires_at"]-g["issued_at"]<=86400 or not g["issued_at"]-5<=now()<=g["expires_at"]:return out("authorization_required")
        head,row=native_row(root,sid)
        if not row:return out("source_evidence_missing")
        m=row["metadata"];state=row["state"]
        if m.get("kind")!="contract" or m.get("sha256")!=sid or m.get("receipt_sha256")!=rid or m.get("origin")!="proprio" or m.get("authorized") is not True or m.get("protected") is not False:return out("security_hold")
        if state=="hold":return out("hold",native_state=state)
        if state in ("testado","aprovado","registrado","publicado"):return out("testado" if state=="testado" else "native_state_requires_separate_review",native_state=state)
        if g["contract_complete"]:return out("contract_complete_r3_review_separate",native_state=state)
        if state not in ("descoberto","selecionado"):return out("native_state_requires_separate_review",native_state=state)
        st=client.request("status")
        cap=st.get("nonexecutable_ideas") or {}
        available=cap.get("schema")=="motriz-structural-idea/1" and cap.get("enabled") is True
        plan=decide(objective_id=g["objective_id"],candidate_id=sid,source_manifest=rid,review_registered=True,source_verified=True,contract_complete=False,objective_kind="motriz_motor_contract",motriz_idea_available=available,motriz_idea_authorized=True,previous=previous.get("objective_plan"))
        if not available:return out("capability_missing",objective_plan=plan,reason="awaiting_native_r4_upgrade_or_host_registry")
        if st.get("queue",{}).get("head")!=head:return out("stale_head",objective_plan=plan)
        if st.get("processor",{}).get("state") not in ("idle","completed","paused_recovery","held") or st.get("processor",{}).get("current"):return out("native_busy",objective_plan=plan)
        if st.get("processor",{}).get("state")=="held":return out("native_hold",objective_plan=plan)
        reg=doc(Path(root)/"idea-authorization.json",256000)
        if reg is None:return out("authorization_required",objective_plan=plan)
        checked(reg,"motriz-idea-authorization/1",("confirmed","scope","pins","descriptors"))
        if reg["confirmed"] is not True or reg["scope"]!="metadata-only" or reg["pins"].get(sid)!=rid:return out("authorization_required",objective_plan=plan)
        host=digest(["motriz-idea-host-authorization/1",sid,rid,"metadata-only"])
        descriptor= digest(reg["descriptors"][sid]) if sid in reg["descriptors"] else None
        tok=st.get("token")
        x=client.request("recibo-ideia-estrutural",{"confirmed":True,"candidate_id":sid},tok)
        if x=={"state":"pending"}:
            if not dispatch:return out("idea_ready",objective_plan=plan)
            # CAS is native; errors reconcile receipt on future cycle before reattempt.
            x=client.request("propor-ideia-estrutural",{"confirmed":True,"candidate_id":sid,"native_receipt_sha256":rid,"expected_head":head},tok)
        ticket=verified_ticket(x,g,host)
        # A prior verified plan is a durable receipt: do not re-run CAIN on repeated polls.
        # Descriptor change can be evaluated later only with current authorized host evidence.
        if (previous.get("grant_sha256")==g["sha256"] and previous.get("receipt_sha256")==ticket["receipt_sha256"] and previous.get("descriptor_sha256")==descriptor and previous.get("state") in FINAL_IDEA and hexok(previous.get("plan_sha256"))):
            semantic=decide(objective_id=g["objective_id"],candidate_id=sid,source_manifest=rid,review_registered=True,source_verified=True,contract_complete=False,objective_kind="motriz_motor_contract",motriz_idea_available=True,motriz_idea_authorized=True,motriz_idea_state=previous["state"],previous=previous.get("objective_plan"))
            return out(previous["state"],**ticket,plan_sha256=previous["plan_sha256"],descriptor_sha256=descriptor,catalog_sha256=previous.get("catalog_sha256"),objective_plan=semantic,plan_historical=True)
        if not dispatch:return out("idea_review_required",**ticket,objective_plan=plan)
        x=client.request("planejar-ideia-estrutural",{"confirmed":True,"candidate_id":sid,"receipt_sha256":ticket["receipt_sha256"]},tok)
        pr=verified_plan(x,g,ticket,descriptor)
        semantic=decide(objective_id=g["objective_id"],candidate_id=sid,source_manifest=rid,review_registered=True,source_verified=True,contract_complete=False,objective_kind="motriz_motor_contract",motriz_idea_available=True,motriz_idea_authorized=True,motriz_idea_state=pr["state"],previous=previous.get("objective_plan"))
        return out(pr.pop("state"),**ticket,**pr,objective_plan=semantic)
    except urllib.error.HTTPError as e:
        return out("native_rejected_reconcile" if e.code in (403,409) else "native_unavailable",http_status=e.code)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError):
        return out("unverified_reconcile")
def watch(stage,root,client,previous=None,*,dispatch=False,now=time.time):
    try: valid=grants(stage,now)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return {"state":"authorization_invalid","objectives":{}}
    old=(previous or {}).get("objectives",{}); result={}
    # One dispatch per watcher tick; recover other receipts on next tick.
    used=False
    for i,g in valid.items():
        active=dispatch and not used
        result[i]=cycle(g,root,client,old.get(i),dispatch=active,now=now)
        if active and not result[i].get("plan_historical") and result[i]["state"] in ("awaiting_semantic_contract","proposal_for_review","abstained_no_exact_native_proposal","native_rejected_reconcile","unverified_reconcile"):used=True
    return {"state":"watching" if valid else "authorization_required","objectives":result,"source_changes":0}
