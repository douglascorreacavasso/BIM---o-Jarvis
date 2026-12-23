"""Synthetic regression using real pinned local New API, no private data/model."""
import os,pathlib,time,json,base64,sys
from runtime import Store,canonical,sha,Refused
from manager_hub import ManagerHub
from live_queue import LiveQueue
stage=pathlib.Path(os.environ["BIM_QUEUE_STAGE"]);native=pathlib.Path(os.environ["BIM_MANAGER_NATIVE"])
phase=sys.argv[1];checks=[]
def ck(n,v):assert v,n;checks.append(n)
def wait(q,p):
    deadline=time.time()+15
    while time.time()<deadline:
        s=q.status()
        if p(s):return s
        time.sleep(.02)
    raise AssertionError(q.status())
def item(id,p=10,deps=(),bad=False):
    raw=canonical({"test":1}).encode();e={"schema":"bim.manager.event.v2","project_id":id+"-project","event_id":id,"sequence":1,"previous_event":None,"kind":"json_counts","proof_sha256":sha(raw),"claims":{"test":{"path":["test"],"expected":2 if bad else 1}},"relations":[],"operator_context":"Synthetic queue test; not real project."}
    return {"event":e,"proof_b64":base64.b64encode(raw).decode(),"priority":p,"depends_on":list(deps)}
def rejected(f):
    try:f();return False
    except (Refused,ValueError,TypeError):return True
def ram():return {"ts":time.time(),"ram_available_mb":9000}
h=ManagerHub(Store(stage),native)
q=LiveQueue(h,ram,auto_resume=phase=="resume")
try:
    if phase=="initial":
        ck("requires consent",rejected(lambda:q.add([item("a1")],False)))
        ck("reject cycle",rejected(lambda:q.add([item("a1",deps=["a2"]),item("a2",deps=["a1"])],True)))
        ck("reject unknown dependency",rejected(lambda:q.add([item("a1",deps=["missing"])],True)))
        q.add([item("a1",100),item("a2",30,["a1"]),item("a3",20,bad=True),item("a4",10,["a3"]),item("a5",5),item("a6",1)],True)
        ck("duplicates idempotent",len(q.add([item("a1",100)],True)["items"])==6)
        ck("conflicting duplicate refused",rejected(lambda:q.add([item("a1",101)],True)))
        q.control("cancel",True,"a6")
        q.control("start",True)
        wait(q,lambda s:any(t["kind"]=="dispatch" for t in s["trace"]))
        q.add([item("a7",95,["a1"])],True)
        wait(q,lambda s:any(x["id"]=="a1" and x["state"]=="verified" for x in s["items"]))
        ck("one start",q.status()["starts"]==1)
        # Break at a worker boundary, then run phase 2 as a NEW Python process.
        q.close();s=q.status()
        ck("pending checkpoint retained",any(x["state"]=="pending" for x in s["items"]))
        ck("native completed before stop",any(x["id"]=="a1" and x["ticket"] for x in s["items"]))
    else:
        s=wait(q,lambda s:s["mode"]=="complete")
        order=[t["id"] for t in s["trace"] if t["kind"]=="dispatch"]
        ck("restart continues without start",s["starts"]==1 and len([t for t in s["trace"] if t["kind"]=="restart"])==1)
        ck("priority adendum before low priority",order.index("a7")<order.index("a2"))
        ck("no duplicate dispatch",len(order)==len(set(order)))
        states={x["id"]:x["state"] for x in s["items"]}
        ck("failed dependency blocked",states["a3"]=="blocked" and states["a4"]=="blocked")
        ck("independent continues",states["a5"]=="verified")
        ck("cancelled not dispatched",states["a6"]=="cancelled" and "a6" not in order)
        ck("no raw proof left",s["raw_proofs_pending"]==0)
        ck("three verified receipts recovered",len([x for x in s["items"] if x["state"]=="verified"])==4)
        ck("no model, one worker",s["model_calls"]==0 and s["workers"]==1)
        ck("ledger valid",h.s.check_chain())
        print("order",order)
    print("PASS",phase,len(checks),checks)
finally:q.close();h.close()
