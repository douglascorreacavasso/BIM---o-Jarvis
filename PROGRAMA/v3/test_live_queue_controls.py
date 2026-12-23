"""Additional synthetic queue controls, no project or model."""
import os,pathlib,time
from runtime import Store,canonical,sha,Refused
from manager_hub import ManagerHub
from live_queue import LiveQueue,ProfileLock
import base64
stage=pathlib.Path(os.environ["BIM_QUEUE_STAGE"]);native=pathlib.Path(os.environ["BIM_MANAGER_NATIVE"]);s=Store(stage);lock=ProfileLock(s.root)
def refused(f):
    try:f();return False
    except Refused:return True
assert refused(lambda:ProfileLock(s.root))
h=ManagerHub(s,native);ram=0;stale=False
def telemetry():return {"ts":time.time()-100 if stale else time.time(),"ram_available_mb":ram}
q=LiveQueue(h,telemetry)
def item(id,p):
    b=canonical({"x":1}).encode();return dict(event={"schema":"bim.manager.event.v2","project_id":id+"-project","event_id":id,"sequence":1,"previous_event":None,"kind":"json_counts","proof_sha256":sha(b),"claims":{"x":{"path":["x"],"expected":1}},"relations":[],"operator_context":"Synthetic controls test"},proof_b64=base64.b64encode(b).decode(),priority=p,depends_on=[])
def wait(condition):
    for _ in range(500):
        z=q.status()
        if condition(z):return z
        time.sleep(.02)
    raise AssertionError(q.status())
try:
    q.add([item("c1",50),item("c2",30)],True);q.control("start",True)
    z=wait(lambda z:z["mode"]=="paused");assert not any(t["kind"]=="dispatch" for t in z["trace"])
    q.control("reprioritize",True,"c2",99);assert refused(lambda:q.control("reprioritize",True,"c1",101))
    assert refused(lambda:q.control("resume",False))
    stale=True;ram=8192;q.control("resume",True);z=wait(lambda z:z["mode"]=="paused");assert not any(t["kind"]=="dispatch" for t in z["trace"])
    stale=False;q.control("resume",True);wait(lambda z:any(t["kind"]=="dispatch" for t in z["trace"]));q.control("pause",True)
    z=wait(lambda z:all(t["state"]!="running" for t in z["items"]));assert z["mode"]=="paused" and z["starts"]==1 and any(t["state"]=="pending" for t in z["items"])
    assert refused(lambda:q.control("reprioritize",True,"c2",1))
    q.control("resume",True);z=wait(lambda z:z["mode"]=="complete")
    assert [t["id"] for t in z["trace"] if t["kind"]=="dispatch"]==["c2","c1"]
    assert z["starts"]==1 and all(t["state"]=="verified" for t in z["items"])
    assert z["raw_proofs_pending"]==0 and s.check_chain()
    print("PASS 11 controls: exclusive profile, RAM floor, stale telemetry, reprioritize pending, reject invalid, consent, pause boundary, reject terminal reprio, resume order, one start/no lost, evidence cleanup")
finally:q.close();h.close();lock.close()
