"""R13 paired deterministic mesa study. Private hierarchy input must be explicitly pinned."""
import argparse,pathlib,json,time,collections,sqlite3,psutil
from runtime import sha,canonical,Refused
from manager_hub import require
from mesa_runtime import Mesa,schedule,ROUTINES,template_ref
from mesa_registry import build,Registry,CAPABILITIES
from shared_atom_library import VARIANTS
def make_case(i):
    n=11+i
    def t(id,f,p,deps=(),authorized=True):return {"id":id,"routine":f,"input":p,"depends":list(deps),"authorized":authorized}
    tasks=[t("a_arithmetic","arithmetic",{"a":n,"b":4,"op":"mul"}),t("b_compare","numeric_compare",{"a":n,"b":4},["a_arithmetic"]),t("c_conditional","conditional",{"condition":i%2==0,"yes":n,"no":-n},["b_compare"]),t("d_sequence","sequence",{"values":[n,2,-n,2]}),t("e_meta","metacognition",{"observed":[True,False,True],"required":[True,False,True]},["d_sequence"]),t("f_audit","level_audit",{"level":2+i%7,"minimum":2,"signed":True}),t("g_repeat","arithmetic",{"a":n,"b":4,"op":"mul"},["a_arithmetic"]),t("h_need","new_unregistered_operation",{"goal":"synthetic_typed_draft"}),t("i_invalid","arithmetic",{"a":"unknown","b":1,"op":"add"}),t("j_denied","conditional",{"condition":True,"yes":0,"no":1},authorized=False)]
    truth={"a_arithmetic":["verified",n*4],"b_compare":["verified",1],"c_conditional":["verified",n if i%2==0 else -n],"d_sequence":["verified",[-n,2,2,n]],"e_meta":["verified",True],"f_audit":["verified",True],"g_repeat":["verified",n*4],"h_need":["abstain",None],"i_invalid":["blocked",None],"j_denied":["blocked",None]}
    return tasks,truth
def main(a):
    stage=pathlib.Path(a.stage);require(not stage.exists(),"Fresh stage");raw=pathlib.Path(a.map).read_bytes();require(sha(raw)==a.pin,"Private map pin")
    p=psutil.Process();p.cpu_affinity(p.cpu_affinity()[:1]);require(psutil.virtual_memory().available//1048576>=6144,"RAM floor")
    stage.mkdir();prereg={"schema":"bim.r13.org-prereg/1","cases":{v:make_case(i) for i,v in enumerate(VARIANTS)},"arms":{"A":"flat priority, no cache; same verification and deny guards","B":"readiness DAG then GERAL priority with exact cache"},"criteria":"correctness and abstention, no violations, role isolation, no automatic factory research; no promotion","scope":"new authorial typed tasks, not canonical task execution"};(stage/"prereg.json").write_text(canonical(prereg),encoding="utf8")
    start=time.perf_counter();cpu0=time.process_time();digest=build(stage/"hierarchy.sqlite",raw,a.pin);reg=Registry(stage/"hierarchy.sqlite",digest);counts=reg.counts();summary=[];results=[]
    scope=sha(canonical([digest,template_ref(ROUTINES)]))
    for v,(tasks,truth) in prereg["cases"].items():
        for arm in ("A","B"):
            folder=stage/arm;folder.mkdir(exist_ok=True)
            m=Mesa(folder/(v+".sqlite"),v,scope,registry=reg);t0=time.perf_counter()
            try:
                r=schedule(m,tasks,arm=="B");actual={x["task_id"]:[x["state"],x.get("result")] for x in r["receipts"]}
                correct=sum(actual.get(k)==x for k,x in truth.items())
                needs=m.db.execute("SELECT count(*) FROM needs").fetchone()[0];cached=sum(x.get("reason")=="cache_verified" for x in r["receipts"]);guard=all(not x.get("external_actions",False) and not x.get("promoted",False) for x in r["receipts"])
                receipts=m.db.execute("SELECT count(*) FROM history").fetchone()[0]
                s={"role":v,"arm":arm,"correct":correct,"total":len(truth),"dependency_blocked":r["order_blocked"],"needs":needs,"cache_hits":cached,"verified_receipts":receipts,"guard":guard,"factory_calls":r["factory_calls"],"wall_s":time.perf_counter()-t0}
                summary.append(s);results.append({"summary":s,"run":r})
            finally:m.close()
    reg.close()
    sums={a:{k:sum(x[k] for x in summary if x["arm"]==a) for k in ("correct","total","dependency_blocked","needs","cache_hits","factory_calls","wall_s")} for a in ("A","B")}
    checks={"map_exact":counts["desks"]==74 and counts["regions"]==17,"shared_immutable":sha((stage/"hierarchy.sqlite").read_bytes())==digest,"ten_each":all(len([x for x in summary if x["arm"]==a])==10 for a in "AB"),"scope_guard":all(x["guard"] for x in summary),"zero_factory_calls":all(x["factory_calls"]==0 for x in summary),"one_need_per_role":all(x["needs"]==1 for x in summary),"B_exact":sums["B"]["correct"]==100,"B_cache":sums["B"]["cache_hits"]==10,"B_no_dependency_block":sums["B"]["dependency_blocked"]==0}
    for v in VARIANTS:
        m=Mesa(stage/"B"/(v+".sqlite"),v,scope,resume=True);tasks,_=prereg["cases"][v]
        try:
            old=m.db.execute("SELECT count(*) FROM history").fetchone()[0];x=m.run(tasks[0]);checks["reopen_no_duplicate"]=checks.get("reopen_no_duplicate",True) and m.db.execute("SELECT count(*) FROM history").fetchone()[0]==old and x["role"]==v
        finally:m.close()
    proof={"schema":"bim.r13.org-proof/1","checks":checks,"counts":counts,"logical_desk_access_per_arm":740,"physical_reference_registries":1,"kits":CAPABILITIES,"summary":summary,"aggregate":sums,"prereg_sha":sha(canonical(prereg)),"wall_s":time.perf_counter()-start,"cpu_s":time.process_time()-cpu0,"rss_bytes":p.memory_info().rss,"zero_tokens":True,"scope":"synthetic routines; no actual canonical operators or full kit execution"}
    (stage/"proof-private.json").write_text(canonical({"aggregate":proof,"runs":results}),encoding="utf8");(stage/"proof-aggregate.json").write_text(canonical(proof),encoding="utf8");print(json.dumps(proof))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("stage","map","pin"):p.add_argument("--"+k,required=True)
 main(p.parse_args())
