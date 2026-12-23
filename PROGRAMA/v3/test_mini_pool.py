"""R8 synthetic two-process restart boundary, real fixed zipapp, native API; no model."""
import sys,os,pathlib,json,base64,time
from runtime import Store,canonical,sha,Refused
from mini_pool import MiniPool
from mini_artifact import build_bytes,validate_input
stage=pathlib.Path(os.environ["BIM_MINI_STAGE"]);native=pathlib.Path(os.environ["BIM_MANAGER_NATIVE"]);phase=sys.argv[1];checks=[]
def ck(n,v):assert v,n;checks.append(n)
def refused(f):
    try:f();return False
    except (Refused,ValueError,TypeError):return True
def make(op,title,dep=[]):
    source=canonical({"a":12,"b":16,"n":20,"items":[1,2,3],"train":False}).encode()
    metrics=[{"id":"x","label":"A","kind":"percent","path":["a"],"denominator_path":["n"]},{"id":"y","label":"B","kind":"percent","path":["b"],"denominator_path":["n"]}]
    obj={"schema":"bim.mini.input.v1","title":title,"document":{"sha256":sha(source),"bytes_b64":base64.b64encode(source).decode()},"metrics":metrics,"pairs":[["x","y"]] if op=="comparison_report" else []}
    raw=canonical(obj).encode();return {"operation":op,"input_sha256":sha(raw),"input_b64":base64.b64encode(raw).decode(),"priority":50,"depends_on":dep}
first=make("metric_report","Synthetic report");fid=sha(canonical({"operation":first["operation"],"input_sha256":first["input_sha256"]}));second=make("comparison_report","Synthetic comparison",[fid])
calls=0
def measure():
    global calls
    calls+=1
    return {"ts":time.time(),"ram_available_mb":9000 if phase=="resume" or calls==1 else 3000}
pool=MiniPool(Store(stage),native,measure,auto_resume=phase=="resume")
def wait(pred):
    for _ in range(500):
        s=pool.status()
        if pred(s):return s
        time.sleep(.025)
    raise AssertionError(pool.status())
try:
    if phase=="initial":
        raw=base64.b64decode(first["input_b64"]);a,m=build_bytes(first["operation"],raw);b,_=build_bytes(first["operation"],raw);ck("deterministic artifact bytes",a==b)
        ck("missing consent",refused(lambda:pool.add([first],False)))
        ck("unknown executable",refused(lambda:pool.add([{**first,"operation":"arbitrary"}],True)))
        ck("hash mismatch",refused(lambda:pool.add([{**first,"input_sha256":"0"*64}],True)))
        ck("missing dependency",refused(lambda:pool.add([{**first,"depends_on":["a"*64]}],True)))
        pool.add([first,second],True);ck("duplicate dedupe",len(pool.add([first],True)["items"])==2)
        pool.control("start",True);s=wait(lambda s:s["mode"]=="paused");ck("RAM floor paused before run",s["items"][0]["state"]=="run_pending" and s["items"][1]["state"]=="queued")
        ck("build native receipt and no run",s["items"][0]["build"]["api_events"]==["queued","running","completed"] and not s["items"][0]["run"])
        print("PASS initial",len(checks),checks)
    else:
        pre=pool.status();ck("checkpoint survived separate process",pre["items"][0]["state"]=="run_pending" and pre["items"][0]["build"] and pre["mode"]=="paused")
        prior=pre["items"][0]["build"]["ticket_id"];pool.control("resume",True);s=wait(lambda s:s["mode"]=="complete")
        ck("two actual subprocess reports",all(x["state"]=="verified" and x["run"]["exit_code"]==0 and x["run"]["verified"] for x in s["items"]))
        ck("no repeat build",s["items"][0]["build"]["ticket_id"]==prior and sum(t["kind"]=="dispatch" and t["detail"]["stage"]=="building" and t["id"]==fid for t in s["trace"])==1)
        ck("native lifecycle four stages",all(x[k]["api_events"]==["queued","running","completed"] for x in s["items"] for k in ("build","run")))
        ck("exact outputs",s["items"][1]["run"]["result"]["comparisons"][0]["difference_pp"]=="-20")
        ck("artifact bytes maintained",all(sha((stage/"mini-artifacts"/x["id"]/"mini.pyz").read_bytes())==x["build"]["archive_sha256"] and sha((stage/"mini-artifacts"/x["id"]/"result.json").read_bytes())==x["run"]["output_sha256"] for x in s["items"]))
        ck("one start and no model",s["starts"]==1 and s["runtime_llm_tokens"]==0 and s["model_calls"]==0)
        ck("ledger valid",pool.s.check_chain())
        print("PASS resume",len(checks),checks)
finally:pool.close()
