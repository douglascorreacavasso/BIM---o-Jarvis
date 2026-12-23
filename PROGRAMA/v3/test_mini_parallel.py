"""New synthetic source integrity jobs prove actual child overlap; no earlier jobs rerun."""
import pathlib,os,time,json,base64,hashlib
from runtime import Store,canonical,sha,Refused
from mini_pool import MiniPool
stage=pathlib.Path(os.environ["BIM_MINI_STAGE"]);native=pathlib.Path(os.environ["BIM_MANAGER_NATIVE"]);assert not stage.exists()
def item(seed):
    chunks=[]
    for k in range(12):
        chunks.append([hashlib.sha256(f"synthetic:{seed}:{k}:{i}".encode()).hexdigest() for i in range(120)])
    raw=canonical({"chunks":chunks}).encode()
    metrics=[{"id":"chunk_"+str(k),"label":"Synthetic chunk digest "+str(k),"kind":"digest","path":["chunks",k],"denominator_path":None} for k in range(12)]
    b=canonical({"schema":"bim.mini.input.v1","title":"New synthetic integrity report "+str(seed),"document":{"sha256":sha(raw),"bytes_b64":base64.b64encode(raw).decode()},"metrics":metrics,"pairs":[]}).encode()
    return {"operation":"metric_report","input_sha256":sha(b),"input_b64":base64.b64encode(b).decode(),"priority":80,"depends_on":[]},[sha(canonical(x)) for x in chunks]
a,ha=item(71);b,hb=item(72);assert a["input_sha256"]!=b["input_sha256"]
pool=MiniPool(Store(stage),native,lambda:{"ts":time.time(),"ram_available_mb":9000})
try:
    pool.add([a,b],True);pool.control("start",True);start=time.perf_counter()
    for _ in range(800):
        s=pool.status()
        if s["mode"]=="complete":break
        time.sleep(.02)
    assert s["mode"]=="complete" and len(s["items"])==2 and all(x["state"]=="verified" for x in s["items"]),s
    runs=[x["run"] for x in s["items"]];assert [[m["value"] for m in x["result"]["metrics"]] for x in runs]==[ha,hb]
    overlap=max(0,min(x["process_end_ts"] for x in runs)-max(x["process_start_ts"] for x in runs))
    assert len({x["pid"] for x in runs})==2 and len({x["slot"] for x in runs})==2
    assert any(x["kind"]=="launch_cohort" for x in s["trace"])
    proof={"status":s,"process_overlap_s":overlap,"max_concurrency_observed":2 if overlap>0 else 1,"outputs_exact":True,"elapsed_s":time.perf_counter()-start,"scope":"new synthetic chunk integrity jobs, no preceding project job replay, no work padding"}
    path=stage/"concurrency-proof.json";path.write_text(canonical(proof),encoding="utf8")
    print("CONCURRENCY",overlap,"sha",sha(path.read_bytes()),"process",[(r["pid"],r["elapsed_s"],r["rss_sample_peak_bytes"]) for r in runs],flush=True)
    assert overlap>0,"Actual child process overlap still unproven"
finally:pool.close()
