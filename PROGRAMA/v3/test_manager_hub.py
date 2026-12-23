"""Synthetic regression only; native API pin is configured explicitly. No real project or model."""
import json,pathlib,os
from runtime import Store,Refused,canonical,sha
from manager_hub import ManagerHub,normalize,verified_result
stage=pathlib.Path(os.environ["BIM_MANAGER_TEST_STAGE"]);assert not stage.exists()
native=pathlib.Path(os.environ["BIM_MANAGER_NATIVE"])
s=Store(stage);h=ManagerHub(s,native);checks=[]
def ck(n,v):assert v,n;checks.append(n)
def refused(n,fn):
    try:fn();raise AssertionError(n)
    except Refused:checks.append(n)
def make(event="synthetic-event",project="synthetic",seq=1,previous=None,raw=None):
    if raw is None:raw=canonical({"after":{"accepted":2,"rejected":1,"attempted":3},"unused":"RAW_FIXTURE_SHOULD_NOT_PERSIST"}).encode()
    return {"schema":"bim.manager.event.v2","project_id":project,"event_id":event,"sequence":seq,"previous_event":previous,"kind":"json_counts","proof_sha256":sha(raw),"claims":{"accepted":{"path":["after","accepted"],"expected":2},"rejected":{"path":["after","rejected"],"expected":1},"attempted":{"path":["after","attempted"],"expected":3}},"relations":[{"sum":["accepted","rejected"],"equals":"attempted"}],"operator_context":"Synthetic regression, not a real project."},raw
try:
    e,raw=make()
    ck("pure verification facts",verified_result(normalize(e),raw)["facts"]["accepted"]==2)
    refused("unconfirmed",lambda:h.ingest(e,raw,False))
    refused("hash mismatch",lambda:h.ingest(e,b"{}",True))
    refused("unknown action field",lambda:normalize({**e,"command":"not executed"}))
    bad={**e,"claims":{**e["claims"],"accepted":{"path":["../secret"],"expected":2}}}
    refused("invalid pointer",lambda:normalize(bad))
    r=h.ingest(e,raw,True);ck("actual generic read-only job",r["new_dispatch"] and r["result"]["api_events"]==["queued","running","completed"] and not r["result"]["commands_executed"])
    ck("checkpoint transaction committed",s.get_checkpoint("manager:synthetic")["event_id"]=="synthetic-event")
    dup=h.ingest(e,raw,True);ck("same event dedup + exact revalidation",dup["idempotent"] and dup["revalidated"] and h.bridge_jobs==1)
    ck("same proof alternate ID dedup",h.ingest({**e,"event_id":"alias","sequence":2,"previous_event":"synthetic-event"},raw,True)["duplicate_of"]=="synthetic-event" and h.bridge_jobs==1)
    refused("same event conflicting context",lambda:h.ingest({**e,"operator_context":"Changed"},raw,True))
    ck("raw evidence not in durable summary","RAW_FIXTURE_SHOULD_NOT_PERSIST" not in canonical(h.status()) and b"RAW_FIXTURE_SHOULD_NOT_PERSIST" not in (stage/"global.sqlite").read_bytes())
    # Simulate interruption AFTER durable queue state, BEFORE a trusted result; do not run a real second job.
    pending,praw=make(event="pending-fixture",project="pending-synthetic")
    fingerprint=sha(canonical(pending));semantic=sha(canonical({k:pending[k] for k in ("project_id","kind","proof_sha256")}))
    with s.db() as d:d.execute("INSERT INTO manager_events VALUES(?,?,?,?,?,?,?,?,?,?)",(pending["event_id"],pending["project_id"],1,fingerprint,semantic,pending["proof_sha256"],"dispatching",canonical(pending),None,"synthetic-unresolved-ticket"))
finally:h.close()
h2=ManagerHub(Store(stage),native)
try:
    st=h2.status();ck("pending recovery no automatic dispatch",h2.bridge_jobs==0 and next(x for x in st["events"] if x["id"]=="pending-fixture")["state"]=="awaiting_authorized_revalidation")
    r=h2.ingest(pending,praw,True);ck("pending exact reattachment no automatic replay",r["idempotent"] and not r["new_dispatch"] and h2.bridge_jobs==0)
    ck("completed event survives",next(x for x in st["events"] if x["id"]=="synthetic-event")["state"]=="verified")
    ck("no background or model",not st["continuous_monitoring"] and st["model_calls"]==0)
    ck("audit chain valid",h2.s.check_chain())
    print("PASS",len(checks),checks)
finally:h2.close()
