"""Synthetic tests for the technical QA and allocation ledger. No real projects, model or private evidence."""
import pathlib,os,json,base64
from runtime import Store,Refused,canonical,sha
from manager_hub import ManagerHub
from technical_qa import check_bundle
stage=pathlib.Path(os.environ["BIM_R4_TEST_STAGE"]);assert not stage.exists()
hub=ManagerHub(Store(stage),pathlib.Path(os.environ["BIM_MANAGER_NATIVE"]));a=hub.allocation;checks=[]
def ck(n,v):assert v,n;checks.append(n)
def refused(n,fn):
    try:fn();raise AssertionError(n)
    except Refused:checks.append(n)
def bundle(expected):
    raw=canonical({"checks":[1,2,3],"raw_private_fixture":"DO_NOT_PERSIST"}).encode()
    b={"schema":"bim.technical-qa.bundle.v1","documents":[{"id":"own","kind":"json","sha256":sha(raw),"git_blob":None,"bytes_b64":base64.b64encode(raw).decode()}],"checks":[{"id":"arithmetic","kind":"multiply_divide","factors":["2","5"],"divisor":"1","decimals":0,"expected":str(expected)},{"id":"count","kind":"list_count","doc":"own","path":["checks"],"expected":3}]}
    return canonical(b).encode()
def env(p,id,raw):
    return {"schema":"bim.manager.event.v2","project_id":p,"event_id":id,"sequence":1,"previous_event":None,"kind":"technical_qa","proof_sha256":sha(raw),"claims":{"qa_total":{"path":["derived","checks_total"],"expected":2},"qa_passed":{"path":["derived","checks_passed"],"expected":2}},"relations":[],"operator_context":"Synthetic QA only."}
plan={"schema":"bim.qa.allocation.v1","batch_id":"synthetic-batch","tasks":[{"id":i,"project":i,"owner":owner,"role_hint":"g7","capability":"new-api.technical-qa" if owner=="bim" else "independent-qa","objective":"Synthetic independent QA task."} for i,owner in (("bim-one","bim"),("bim-two","bim"),("root-one","root"),("root-two","root"))]}
try:
    refused("confirmation required",lambda:a.allocate(plan,False))
    bad={"schema":plan["schema"],"batch_id":"bad-batch","tasks":[{**t,"owner":"bim","capability":"new-api.technical-qa"} for t in plan["tasks"]]}
    refused("allocation not 2+2",lambda:a.allocate(bad,True))
    ck("allocation no execution counts",a.allocate(plan,True)["idempotent"] is False and a.status()["counts"]["bim"]["with_evidence"]==0)
    ck("allocation replay",a.allocate(plan,True)["idempotent"])
    good=bundle(10);ck("pure arithmetic validation",check_bundle(good)["derived"]["checks_passed"]==2)
    a.start_bim("bim-one");e=env("bim-one","event-one",good);r=hub.ingest(e,good,True);rec=a.finish_bim("bim-one","event-one")
    ck("native technical pass",r["state"]=="verified" and rec["outcome"]=="pass" and rec["technical_passed"]==2)
    refused("no duplicate finish",lambda:a.finish_bim("bim-one","event-one"))
    bad=bundle(11);a.start_bim("bim-two");e2=env("bim-two","event-two",bad);r2=hub.ingest(e2,bad,True);rec2=a.finish_bim("bim-two","event-two")
    ck("native failure is persisted, not false approval",r2["state"]=="verified_failed" and rec2["outcome"]=="fail" and rec2["technical_passed"]==1 and r2["result"]["verification_passed"] is False)
    dupe=hub.ingest(e2,bad,True);ck("failed proof revalidation no job",dupe["idempotent"] and dupe["revalidated"] and hub.bridge_jobs==2)
    root={"schema":"bim.qa.root-result.v1","task_id":"root-one","reported_by":"root","outcome":"pass","checks":[{"check":"Synthetic root fixture only","passed":True}],"evidence_hashes":{"fixture":"a"*64},"scope":"Synthetic testing","limits":"Not actual approval","reported_duration_s":0.1,"duration_scope":"Synthetic supplied"}
    raw=canonical(root).encode()
    refused("root hash refused",lambda:a.record_root("root-one",raw,"0"*64,True))
    ck("root receipt separate",a.record_root("root-one",raw,sha(raw),True)["execution_owner"]=="root_reported")
    refused("duplicate root result",lambda:a.record_root("root-one",raw,sha(raw),True))
    f=a.feedback("bim-two","root","rejected","Synthetic failing arithmetic recorded, not promoted.",True)
    ck("feedback idempotent",not f["idempotent"] and a.feedback("bim-two","root","rejected","Synthetic failing arithmetic recorded, not promoted.",True)["idempotent"])
    st=a.status();ck("allocated not confused with evidence",st["counts"]["bim"]["with_evidence"]==2 and st["counts"]["root"]["allocated"]==2 and st["counts"]["root"]["with_evidence"]==1)
    ck("no agents or neural weights fabricated",st["role_hints_only"] and st["autonomous_agents_executed"]==0 and not st["neural_weights_changed"])
    with hub.s.db() as d:ck("lesson persisted but no model",d.execute("SELECT COUNT(*) FROM nodes WHERE kind='lesson' AND provenance='root_verified_review'").fetchone()[0]==1)
    ck("raw source not persisted","DO_NOT_PERSIST" not in canonical(hub.status()))
    ck("ledger chain",hub.s.check_chain())
finally:hub.close()
hub2=ManagerHub(Store(stage),pathlib.Path(os.environ["BIM_MANAGER_NATIVE"]))
try:
    s=hub2.status();ck("restore failed and passed receipts without replay",len(s["events"])==2 and s["new_bridge_jobs_this_session"]==0 and any(x["state"]=="verified_failed" for x in s["events"]))
    ck("feedback retained",len(s["allocation"]["feedback"])==1)
    print("PASS",len(checks),checks)
finally:hub2.close()
