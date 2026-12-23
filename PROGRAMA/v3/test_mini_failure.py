"""R8 synthetic corrupted artifact fail-closed; no real project replay."""
import pathlib,os,time,base64
from runtime import Store,canonical,sha
from mini_pool import MiniPool
stage=pathlib.Path(os.environ["BIM_MINI_STAGE"]);native=pathlib.Path(os.environ["BIM_MANAGER_NATIVE"]);assert not stage.exists()
def make(name,deps=[]):
    source=canonical({"x":3}).encode();raw=canonical({"schema":"bim.mini.input.v1","title":name,"document":{"sha256":sha(source),"bytes_b64":base64.b64encode(source).decode()},"metrics":[{"id":"x","label":"synthetic count","kind":"count","path":["x"],"denominator_path":None}],"pairs":[]}).encode()
    return {"operation":"metric_report","input_sha256":sha(raw),"input_b64":base64.b64encode(raw).decode(),"priority":80,"depends_on":deps}
a=make("Corrupted synthetic fixture");aid=sha(canonical({"operation":a["operation"],"input_sha256":a["input_sha256"]}));b=make("Dependent fixture",[aid]);calls=0;release=False
def measure():
    global calls
    calls+=1
    return {"ts":time.time(),"ram_available_mb":9000 if release or calls==1 else 3000}
pool=MiniPool(Store(stage),native,measure)
def wait(predicate):
    for _ in range(600):
        s=pool.status()
        if predicate(s):return s
        time.sleep(.02)
    raise AssertionError(pool.status())
try:
    pool.add([a,b],True);pool.control("start",True);s=wait(lambda s:s["mode"]=="paused");assert s["items"][0]["state"]=="run_pending"
    artifact=stage/"mini-artifacts"/aid/"mini.pyz";before=sha(artifact.read_bytes())
    with artifact.open("ab") as f:f.write(b"synthetic-corruption")
    assert sha(artifact.read_bytes())!=before
    release=True;pool.control("resume",True);s=wait(lambda s:s["mode"]=="complete");assert all(x["state"]=="blocked" and x["run"] is None for x in s["items"]);assert not (artifact.parent/"result.json").exists()
    assert not any(t["kind"]=="dispatch" and t["id"]==s["items"][1]["id"] for t in s["trace"])
    pool.add([make("Independent new fixture")],True);pool.control("start",True);s=wait(lambda s:s["mode"]=="complete")
    assert s["items"][-1]["state"]=="verified" and s["items"][-1]["run"]["exit_code"]==0 and s["runtime_llm_tokens"]==0
    assert pool.s.check_chain();print("PASS 6: corruption blocked, no output, dependent blocked without dispatch, independent later verified, no model, audit chain")
finally:pool.close()
