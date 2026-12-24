"""R15 deterministic typed aggregate review inside existing native ManagerHub queue."""
import json,math
from runtime import canonical,sha,Refused
from manager_hub import require
from mesa_runtime import eval_routine,verify,ROUTINES
REGIMES={"null","level","variance","trend","ood_high","ood_negative","missing","constant","unstable","surprise"}
def whole(x):return type(x) is int and 0<=x<=1000000
def num(x):return type(x) in (int,float) and math.isfinite(x)
def ratio(x,y):return num(x) and abs(x-y)<1e-8
def inspect_aggregate(raw):
 d=json.loads(raw);require(type(d) is dict and d.get("schema")=="mrcf-r5-synthetic/1","Unsupported aggregate schema")
 g=d["gate"];checks=g["checks"];require(len(checks)==12 and all(type(x) is bool for x in checks.values()) and type(g["passed"]) is bool and g["passed"]==all(checks.values()),"Contradictory gate")
 counts=d["counts"];require(set(counts)=={"calibration","holdout","train"} and all(whole(x) for x in counts.values()),"Counts")
 require(set(d["holdout"])==REGIMES,"Regime coverage")
 families=d["checkpoints"];require(set(families)=={"fresh","reused"} and all(whole(x) for x in families.values()),"Checkpoint counts")
 totals={arm:0 for arm in "ABC"}
 for regime,group in d["holdout"].items():
    for arm in "ABC":
        r=group[arm];a,n=r["accepted"],r["n"]
        require(whole(a) and whole(n) and 0<=a<=n and n>0 and n==families["fresh"]+families["reused"],"Accepted count")
        require(ratio(r["acceptance"],a/n) and ratio(r["abstention"],1-a/n),"Acceptance contradiction")
        if not a:require(r["coverage"] is None and r["mae_norm"] is None and r["radius_norm"] is None,"Fabricated undefined metric")
        else:require(num(r["coverage"]) and 0<=r["coverage"]<=1 and num(r["mae_norm"]) and r["mae_norm"]>=0,"Accepted-only metric")
        require(num(r["useful"]) and 0<=r["useful"]<=1,"Utility bounds")
        totals[arm]+=n
    common=group["common_AC"];require(whole(common) and common<=min(group["A"]["accepted"],group["C"]["accepted"]),"Common support")
    if common==0:require(all(group[k] is None for k in ("common_A_mae","common_C_mae","gain")),"Fabricated common support")
    else:
        aa,cc,gain=[group[k] for k in ("common_A_mae","common_C_mae","gain")]
        require(num(aa) and aa>0 and num(cc) and cc>=0 and ratio(gain,(aa-cc)/aa),"Same-support gain contradiction")
 require(all(n==counts["holdout"] for n in totals.values()),"Holdout total mismatch")
 require(type(d["no_prior_reexecution"]) is bool and d["no_prior_reexecution"] and type(d["runtime_llm_calls"]) is int and d["runtime_llm_calls"]==0,"Source rerun/model boundary")
 stable=d["holdout"]["null"];surprise=d["holdout"]["surprise"];c=stable["C"];s=surprise["C"]
 require(c["accepted"]>0 and s["accepted"]>0,"No supported stable/surprise review")
 covered=round(c["coverage"]*c["accepted"]);surprise_covered=round(s["coverage"]*s["accepted"])
 require(ratio(c["coverage"],covered/c["accepted"]) and ratio(s["coverage"],surprise_covered/s["accepted"]),"Coverage numerator inconsistent")
 return {"valid":True,"holdout":counts["holdout"],"families":families["fresh"],"reused":families["reused"],"gates_passed":sum(checks.values()),"gates_total":len(checks),"gate":g["passed"],"stable_n":c["n"],"stable_accepted":c["accepted"],"stable_covered":covered,"stable_common":stable["common_AC"],"stable_A_mae":stable["common_A_mae"],"stable_C_mae":stable["common_C_mae"],"gain":stable["gain"],"useful_A":round(stable["A"]["useful"]*c["n"]),"useful_C":round(c["useful"]*c["n"]),"surprise_accepted":s["accepted"],"surprise_covered":surprise_covered,"no_prior_reexecution":True}
def review(raw):
 try:f=inspect_aggregate(raw)
 except (Refused,ValueError,TypeError,KeyError,ZeroDivisionError,OverflowError):return {"derived":{"valid":False},"verification_passed":False,"decision":"blocked_invalid_evidence","trace":[],"factory_calls":0,"model_calls":0,"external_actions":False,"promoted":False}
 # R13 typed routines, deterministic DAG and independent verification. Roles are labels, not separate model calls.
 specs=[("cases","g5","arithmetic",{"a":f["families"]+f["reused"],"b":len(REGIMES),"op":"mul"},[]),
 ("compare_cases","g7","numeric_compare",{"a":(f["families"]+f["reused"])*len(REGIMES),"b":f["holdout"]},["cases"]),
 ("gate_fail_count","g5","arithmetic",{"a":f["gates_total"],"b":f["gates_passed"],"op":"sub"},[]),
 ("gate_compare","g7","numeric_compare",{"a":f["gates_passed"],"b":f["gates_total"]},["gate_fail_count"]),
 ("stable_missing","g5","arithmetic",{"a":f["stable_n"],"b":f["stable_accepted"],"op":"sub"},[]),
 ("surprise_miss","g7","arithmetic",{"a":f["surprise_accepted"],"b":f["surprise_covered"],"op":"sub"},[]),
 ("decision","principal","conditional",{"condition":False,"yes":1,"no":0},["compare_cases","gate_compare","stable_missing","surprise_miss"])]
 pending={x[0]:x for x in specs};seen={};trace=[]
 while pending:
    ready=[x for x in specs if x[0] in pending and all(k in seen for k in x[4])]
    require(ready,"Review dependency deadlock")
    for id,role,routine,inp,deps in ready:
        val=eval_routine(routine,inp);require(verify(routine,inp,val),"Typed routine oracle mismatch")
        rec={"id":id,"role":role,"family":ROUTINES[routine],"routine":routine,"input":inp,"result":val,"dependencies":deps,"input_sha":sha(canonical(inp)),"dependency_receipts":[seen[k] for k in deps],"external_actions":False}
        rec["receipt_sha"]=sha(canonical(rec));trace.append(rec);seen[id]=rec["receipt_sha"];pending.pop(id)
 derived={k:v for k,v in f.items() if type(v) in (bool,int,str)}
 return {"derived":derived,"details":f,"verification_passed":True,"decision":"synthetic_gate_pass_only_no_production_promotion" if f["gate"] else "reject_no_promotion","evidence_need":"real_sensor_validation_and_surprise_coverage_missing","trace":trace,"factory_calls":0,"model_calls":0,"external_actions":False,"promoted":False}
