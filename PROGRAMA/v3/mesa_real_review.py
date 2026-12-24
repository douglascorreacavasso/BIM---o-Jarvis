"""R14 read-only MRCF aggregate review; no source execution or experiment rerun."""
import argparse,pathlib,json,zipfile,hashlib,time,psutil
from runtime import canonical,sha,Refused
from manager_hub import require
from server import App
from mesa_runtime import Mesa,schedule,ROUTINES,template_ref
from mesa_registry import Registry
def git_blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def nonneg(x):return type(x) is int and 0<=x<=1000000
def summarize(raw,transfer):
 d=json.loads(raw);t=json.loads(transfer)
 require(d.get("schema")=="mrcf.synthetic.cloud-r4b/v1","Aggregate schema")
 counts=d["case_counts"];pairs=d["pair_counts"];g=d["gate"];checks=g["checks"]
 require(set(counts)=={"dev","holdout"} and all(nonneg(x) for x in counts.values()) and counts["holdout"]>0,"Case counts")
 require(set(pairs)=={"new_this_run","reused_at_start"} and all(nonneg(x) for x in pairs.values()) and nonneg(d["old_reexecution_count"]),"Pair counts")
 require(type(checks) is dict and len(checks)==11 and all(type(x) is bool for x in checks.values()) and type(g["passed"]) is bool and g["passed"]==all(checks.values()),"Gate consistency")
 folds={}
 for split in ("development","holdout"):
    buckets=d[split];require(type(buckets) is dict and len(buckets)==16,"Precision group cardinality")
    arm_counts={arm:[0,0] for arm in "ABC"}
    for name,bucket in buckets.items():
        for arm in "ABC":
            r=bucket[arm];a,n=r["accepted"],r["total"];require(nonneg(a) and nonneg(n) and 0<=a<=n and n>0,"Acceptance count")
            require(type(r["acceptance"]) in (int,float) and abs(r["acceptance"]-a/n)<1e-8 and type(r["abstention"]) in (int,float) and abs(r["abstention"]-(1-a/n))<1e-8,"Ratio consistency")
            if a==0:require(r["mae_norm"] is None and r["coverage"] is None and r["within_tolerance"] is None,"Undefined accepted-only metric fabricated")
            arm_counts[arm][0]+=a;arm_counts[arm][1]+=n
    expected=counts["dev" if split=="development" else "holdout"]
    require(all(n==expected for a,n in arm_counts.values()),"Precision totals mismatch");folds[split]=arm_counts
 total=counts["dev"]+counts["holdout"]
 require(2*(pairs["new_this_run"]+pairs["reused_at_start"])==total,"Pairs vs precision cases")
 require(t["new_cases"]==t["readback_cases"]==total and t["checkpoint_pairs"]==pairs["new_this_run"]+pairs["reused_at_start"],"Transfer count mismatch")
 require(t["applied"]["added"]==total and t["dedupe"]["added"]==0 and t["dedupe"]["duplicates"]==total and t["rollback"]["restored"] is True,"Transfer proof consistency")
 return {"dev":counts["dev"],"holdout":counts["holdout"],"total":total,"pairs_new":pairs["new_this_run"],"pairs_reused":pairs["reused_at_start"],"old_reexecution":d["old_reexecution_count"],"gate_passed_count":sum(checks.values()),"gate_total":len(checks),"gate_passed":g["passed"],"folds":folds,"stable_same_subset_mae_gain":g["stable_same_subset_mae_gain"],"transfer_readback":t["readback_cases"],"transfer_dedupe_added":t["dedupe"]["added"]}
def task(id,routine,p,deps=()):
 return {"id":id,"routine":routine,"input":p,"depends":list(deps),"authorized":True}
def make_tasks(f):
 return [task("cases","arithmetic",{"a":f["dev"],"b":f["holdout"],"op":"add"}),task("pair_precision","arithmetic",{"a":f["pairs_new"]+f["pairs_reused"],"b":2,"op":"mul"}),task("case_transfer_compare","numeric_compare",{"a":f["total"],"b":f["transfer_readback"]},["cases"]),task("gate_fail_count","arithmetic",{"a":f["gate_total"],"b":f["gate_passed_count"],"op":"sub"}),task("gate_compare","numeric_compare",{"a":f["gate_passed_count"],"b":f["gate_total"]},["gate_fail_count"]),task("gate_decision","conditional",{"condition":f["gate_passed"],"yes":1,"no":0},["gate_compare","case_transfer_compare","pair_precision"]),task("c_acceptance_compare","numeric_compare",{"a":f["folds"]["holdout"]["C"][0],"b":0}),task("missing_metric","verify_unavailable_stable_mae",{"status":"missing_evidence","metric":"stable_same_subset_mae_gain"},["c_acceptance_compare"])]
def run(a):
 stage=pathlib.Path(a.stage);require(not stage.exists(),"New review stage")
 bundle=pathlib.Path(a.bundle).read_bytes();require(sha(bundle)==a.bundle_sha,"Pinned transferred bundle")
 with zipfile.ZipFile(a.bundle) as z:
    info=z.getinfo("summary.json");require(info.file_size<=262144,"Aggregate bounded");raw=z.read("summary.json");manifest=json.loads(z.read("manifest.json"))
 require(sha(raw)==a.summary_sha and git_blob(raw)==a.summary_blob and manifest["files"]["summary.json"]["sha256"]==a.summary_sha,"Aggregate source/manifest pin")
 transfer=pathlib.Path(a.transfer).read_bytes();require(git_blob(transfer)==a.transfer_blob,"Transfer source pin")
 f=summarize(raw,transfer);require(manifest["case_count"]==f["total"] and json.loads(transfer)["bundle_sha256"]==a.bundle_sha,"Bundle provenance")
 require(psutil.virtual_memory().available//1048576>=6144,"Resource floor");p=psutil.Process();p.cpu_affinity(p.cpu_affinity()[:1])
 stage.mkdir();start=time.perf_counter();reg=Registry(a.registry,a.registry_sha);scope=sha(canonical([a.registry_sha,template_ref(ROUTINES)]))
 m=Mesa(stage/"principal.sqlite","principal",scope,registry=reg)
 app=App(stage/"profile",manager_native_path=pathlib.Path(a.native),discussion_enabled=True);app.web()
 try:
    q=app.queue.status();debate=app.discussion.history()
    e={"schema":"bim.manager.event.v2","project_id":"mrcf-r4b-review","event_id":"mrcf-r4b-aggregate-review","sequence":1,"previous_event":None,"kind":"json_counts","proof_sha256":a.summary_sha,"claims":{k:{"path":path,"expected":val} for k,path,val in [("dev",["case_counts","dev"],f["dev"]),("holdout",["case_counts","holdout"],f["holdout"]),("pairs_new",["pair_counts","new_this_run"],f["pairs_new"]),("pairs_reused",["pair_counts","reused_at_start"],f["pairs_reused"]),("gate",["gate","passed"],f["gate_passed"]),("old_reexecution",["old_reexecution_count"],f["old_reexecution"])]},"relations":[],"operator_context":"Pinned public aggregate only; no external publication, no MRCF calculation rerun"}
    receipt=app.manager.ingest(e,raw,True);require(receipt["new_dispatch"] and receipt["state"]=="verified" and receipt["result"]["api_events"]==["queued","running","completed"],"Native verification lifecycle")
    tasks=make_tasks(f);require(f["stable_same_subset_mae_gain"] is None,"Missing metric scope")
    r=schedule(m,tasks,True);res={x["task_id"]:x for x in r["receipts"]}
    expected={"cases":f["total"],"pair_precision":f["total"],"case_transfer_compare":0,"gate_fail_count":f["gate_total"]-f["gate_passed_count"],"gate_compare":-1 if not f["gate_passed"] else 0,"gate_decision":int(f["gate_passed"]),"c_acceptance_compare":0}
    checks={"native_ticket":True,"routine_outputs":all(res[k]["state"]=="verified" and res[k]["result"]==v for k,v in expected.items()),"missing_abstain":res["missing_metric"]["state"]=="abstain" and res["missing_metric"]["factory_calls"]==0,"reject_gate":res["gate_decision"]["result"]==0,"no_factory_calls":r["factory_calls"]==0,"no_reexecution":f["old_reexecution"]==0,"queue_unchanged":q==app.queue.status(),"debate_unchanged":debate==app.discussion.history(),"audit_chain":app.s.check_chain()}
    dup=app.manager.ingest(e,raw,True);checks["no_duplicate"]=dup["idempotent"] and not dup["new_dispatch"] and app.manager.bridge_jobs==1
    report={"schema":"bim.r14.mrcf-review/1","source":{"commit":a.commit,"summary_sha":a.summary_sha,"summary_git_blob":a.summary_blob,"transfer_git_blob":a.transfer_blob,"read_only":True},"facts":f,"checks":checks,"verdict":"reject_no_promotion" if checks["reject_gate"] else "review_not_promote","scope":"aggregate verification only; no MRCF calculation rerun; no MAE/coverage invented","native":receipt,"mesa":r,"model_tokens":0,"factory_calls":0,"wall_s":time.perf_counter()-start}
    (stage/"proof.json").write_text(canonical(report),encoding="utf8");print(json.dumps({k:report[k] for k in ("facts","checks","verdict","wall_s")}))
    require(all(checks.values()),"Review gate")
 finally:app.close();m.close();reg.close()
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("stage","bundle","bundle-sha","summary-sha","summary-blob","transfer","transfer-blob","registry","registry-sha","native","commit"):p.add_argument("--"+k,required=True)
 run(p.parse_args())
