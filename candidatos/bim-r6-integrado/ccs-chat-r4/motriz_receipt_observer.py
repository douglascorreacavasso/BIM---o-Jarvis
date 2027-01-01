"""Read-only causal diagnosis for the BIM MOTRIZ queue.

A native candidate receipt is not an authorization, registration, publication or
proof that this particular BIM reservation was the origin of a POST. Never clear
an inflight reservation on absent, older or merely matching native evidence.
"""
from pathlib import Path
import hashlib, json, math, os, re, stat, time

HEX = re.compile(r"[a-f0-9]{64}\Z")
ID = re.compile(r"[a-z0-9-]{8,96}\Z")
PIN = "8b268019e0e6e0ed2d50b5734aff05fe00b0cb679f4d52cb5bef505f05493202"
def finite(x): return type(x) in (int,float) and math.isfinite(x)
def hash_obj(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def _reject(x): raise ValueError("nonfinite JSON")
def _safe(p):
    s=p.lstat()
    return not p.is_symlink() and not getattr(s,"st_file_attributes",0)&0x400
def bounded(root,parts,bound=524288):
    """Read only predetermined descendants; reject reparse/symlink roots and leaves."""
    try:
        root=Path(root)
        if not root.is_absolute() or not root.is_dir() or not _safe(root): return None
        p=root
        for part in parts:
            if not isinstance(part,str) or not part or part in (".","..") or "/" in part or "\\" in part:return None
            p=p/part
            if not _safe(p):return None
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or not 0<s.st_size<=bound:return None
        with p.open("rb") as f: raw=f.read(bound+1)
        if len(raw)>bound:return None
        out=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=_pairs,parse_constant=_reject)
        return out if isinstance(out,dict) else None
    except (OSError,ValueError,TypeError,UnicodeError):return None
def envelope(x,key):
    if not isinstance(x,dict) or type(x.get("schema")) is not int or x["schema"]!=1 or not isinstance(x.get(key),dict):return None
    try:
        return x[key] if isinstance(x.get("sha256"),str) and HEX.fullmatch(x["sha256"]) and hash_obj(x[key])==x["sha256"] else None
    except (TypeError,ValueError):return None
def campaign_reason(s,c,p,u,now):
    """Cross-check native campaign/processor/used seeds against fresh supervisor."""
    c,p,u=envelope(c,"data"),envelope(p,"status"),envelope(u,"data")
    if not all(isinstance(x,dict) for x in (c,p,u)):return "unverified"
    w=s.get("motriz"); w=w if isinstance(w,dict) else {}
    cs=w.get("campaign"); cs=cs if isinstance(cs,dict) else {}
    seeds,consumed=c.get("seeds"),c.get("consumed")
    mx,used=c.get("max_batches"),c.get("used_batches")
    if not (isinstance(seeds,list) and isinstance(consumed,list) and len(seeds)<=1000 and
       all(type(i) is int and 0<=i<=2**31-1 for i in seeds+consumed) and
       len(seeds)==len(set(seeds)) and len(consumed)==len(set(consumed)) and
       type(mx) is int and type(used) is int and 0<=used<=mx==len(seeds) and
       used==len(consumed) and consumed==seeds[:used] and
       all(str(seed) in u for seed in consumed) and
       c.get("enabled") is True and cs.get("enabled") is True and
       c.get("mode")==cs.get("mode")==p.get("mode")=="series-r24" and
       finite(c.get("deadline")) and c["deadline"]==cs.get("deadline") and
       cs.get("remaining")==mx-used and cs.get("status")=="expired" and now>=c["deadline"] and
       cs.get("pending") is False and c.get("status")=="held" and used>0 and
       p.get("state")=="completed" and p.get("lease") is None and p.get("current") is None and
       p.get("seed")==consumed[-1]):
        return "unverified"
    events=c.get("events")
    if not isinstance(events,list) or len(events)>2000:return "unverified"
    tail=events[-2:]
    if (len(tail)!=2 or not all(isinstance(e,dict) for e in tail) or tail[0].get("event")!="reserved"
        or tail[0].get("seed")!=consumed[-1] or tail[1].get("event")!="result"
        or tail[1].get("ok") is not False or tail[1].get("reason")!="sem novo motor aprovado"
        or not finite(tail[0].get("at")) or not finite(tail[1].get("at")) or not tail[0]["at"]<=tail[1]["at"]<=now):
        return "unverified"
    rows=p.get("completed")
    if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict):return "unverified"
    r=rows[0].get("result")
    if not isinstance(r,dict):return "unverified"
    reports=r.get("full_reports")
    if not (type(r.get("generated")) is int and type(r.get("approved_fixture")) is int and
            0<r["approved_fixture"]<=r["generated"]<=1000 and isinstance(reports,list) and
            len(reports)==r["generated"] and all(isinstance(x,dict) and x.get("state")=="held_semantic_variant" for x in reports)
            and r.get("activated") is False and r.get("publication")=="external_verification_required"):
        return "unverified"
    return "held_semantic_variant_expired"

def reservation_reason(strategy,grant,native,now):
    """Legacy reservations have no native action id: absent receipts never imply no POST."""
    if not isinstance(strategy,dict) or strategy.get("schema")!="bim-motriz-native-strategy/1" or strategy.get("state")!="awaiting_reconciliation":return "not_observed",False
    inflight=strategy.get("inflight")
    if not isinstance(inflight,dict) or not isinstance(inflight.get("id"),str) or not re.fullmatch(r"[a-f0-9]{32}",inflight["id"]) or not isinstance(inflight.get("action"),str):return "unverified",False
    action=inflight["action"]
    expired=(isinstance(grant,dict) and grant.get("schema")=="bim-motriz-strategy-grant/1" and
             grant.get("session")==strategy.get("session") and finite(grant.get("expires")) and now>=grant["expires"])
    # The writer sets this only after reservation and second guard refuse BEFORE the native call.
    if inflight.get("dispatch_stage")=="guard_refused_before_post" and finite(inflight.get("reserved_at")) and finite(inflight.get("guard_refused_at")) and inflight["reserved_at"]<=inflight["guard_refused_at"]<=now:
        return "guard_refused_before_post",expired
    if not action.startswith("build_") or not ID.fullmatch(action[6:]):return "unresolved_other_action",expired
    if not isinstance(native,dict) or type(native.get("requests")) is not int or not isinstance(native.get("history"),list) or not isinstance(native.get("proposals"),dict) or len(native["history"])>10000:
        return "unverified",expired
    pid=action[6:]; history=native["history"]
    if not all(isinstance(r,dict) and isinstance(r.get("proposal_id"),str) and ID.fullmatch(r["proposal_id"]) for r in history):return "unverified",expired
    matches=[r for r in history if r["proposal_id"]==pid]
    if matches:
        # A matching proposal is not a decision/nonce-bound receipt; never resolve automatically.
        if len(matches)==1 and isinstance(matches[0].get("receipt"),str) and HEX.fullmatch(matches[0]["receipt"]):return "matching_history_not_bound",expired
        return "unverified",expired
    return ("no_matching_history_active" if pid in native["proposals"] else "no_matching_history_not_active"),expired

def diagnose(stage,root,status,now=None):
    """No HTTP, subprocess, writes, replay, grants, or source execution."""
    now=time.time() if now is None else now
    status=status if isinstance(status,dict) else {}
    result={"campaign":"unverified","reservation":"unverified","strategy_grant_expired":False,
            "dispatch":False,"publication":False,"activation":False,"source_changes":0}
    if (status.get("schema")!="bim-motriz-supervisor/1" or not finite(status.get("updated"))
        or not -5<=now-status["updated"]<=95):return result
    w=status.get("motriz")
    if not isinstance(w,dict) or w.get("exe_sha256")!=PIN:return result
    root=Path(root)
    cap=bounded(root,("dados","fila_experiencias","runtime-capability.json"),65536)
    if not cap or cap.get("schema")!="motriz-supermotor-processor/1" or cap.get("candidate")!="r2" or cap.get("pid")!=w.get("pid") or cap.get("host")!="127.0.0.1" or cap.get("port")!=8765 or cap.get("processor_available") is not True:return result
    def q(name): return bounded(root,("dados","fila_experiencias",name))
    c,p,u=q("bim-campaign.json"),q("processor.json"),q("used-seeds.json")
    strategy=bounded(stage,("motriz-native-strategy.json",))
    grant=bounded(stage,("motriz-native-strategy-grant.json",))
    native=bounded(root,("dados","cain_criativo","state.json"))
    # Refuse a snapshot that changed during the read.
    if (c,p,u,strategy,grant,native)!=(q("bim-campaign.json"),q("processor.json"),q("used-seeds.json"),
        bounded(stage,("motriz-native-strategy.json",)),bounded(stage,("motriz-native-strategy-grant.json",)),
        bounded(root,("dados","cain_criativo","state.json"))):return result
    result["campaign"]=campaign_reason(status,c,p,u,now)
    result["reservation"],result["strategy_grant_expired"]=reservation_reason(strategy,grant,native,now)
    return result
