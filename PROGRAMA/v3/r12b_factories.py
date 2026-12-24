"""R12b fresh role-scoped synthetic four-factory calls, no canonical IDs or model."""
import pathlib,sys,time,json,itertools,sqlite3,argparse
import psutil
from runtime import canonical,sha
from manager_hub import require
from server import App
from shared_atom_library import VARIANTS
def new_recipe(i):
    facts=[f"marked_{i}",f"checked_{i}",f"ready_{i}",f"flag_{i}"];moves=[f"mark_{i}",f"check_{i}",f"ready_{i}"]
    train=[];valid=[]
    for j,move in enumerate(moves):
        good=[];bad=[]
        for bits in itertools.product((False,True),repeat=4):
            before=dict(zip(facts,bits));after=before.copy();ok=all(bits[k] for k in range(j)) and not any(bits[k] for k in range(j,3))
            if ok:after[facts[j]]=True
            (good if ok else bad).append((before,after if ok else None))
        for group in (good,bad):
            for k,(before,after) in enumerate(group):
                dest=valid if k%3==0 else train;dest.append({"id":("v" if dest is valid else "t")+str(len(dest)),"acao":move,"antes":before,"sucesso":after is not None,"depois":after})
    return {"fixture":{"schema":"receitas.aprendiz.observado/1","origem":"artificial","fatos":facts,"treino":train,"validacao":valid,"atual":dict.fromkeys(facts,False),"objetivo":[facts[2]]}}
def task(i,role):
    slope=2+i;offset=31+3*i
    values=[(True,True,False),(True,False,False),(False,True,False),(True,True,True),(None,True,False),(True,None,False),(True,True,None),(False,False,False),(False,True,True),(None,False,True)][i]
    def step(id,kind,payload,depends=()):return {"id":id,"kind":kind,"payload":payload,"depends_on":list(depends)}
    return {"schema":"bim.cognitive.task/1","origin":"synthetic_fixture","task_id":"r12b-"+role,"goal":"synthetic_review","steps":[step("formula","numeric_formula",{"samples":[[j,slope*j+offset] for j in range(24)]}),step("meta","meta_review",{"fresh":[[j+.5,slope*(j+.5)+offset] for j in range(16)]},["formula"]),step("recipe","procedure_review",new_recipe(i)),step("rule","rule_check",{"observations":dict(zip(("sample_ready","limit_ok","error"),values))})]}
def run(a):
    root=pathlib.Path(a.stage);require(root.is_dir(),"Completed scale stage")
    out=root/"factory-r12b";require(not out.exists(),"No re-run");out.mkdir()
    tasks=[task(i,v) for i,v in enumerate(VARIANTS)];require(len({sha(canonical(t)) for t in tasks})==10,"Distinct task payloads")
    (out/"prereg.json").write_text(canonical({"tasks":tasks,"scope":"synthetic only","gate":"pilot 4 calls; no promotion, no replay; budget 24 bridge jobs"}),encoding="utf8")
    proc=psutil.Process();proc.cpu_affinity(proc.cpu_affinity()[:2]);assert len(proc.cpu_affinity())<=2
    def measure():return {"ts":time.time(),"ram_available_mb":psutil.virtual_memory().available//1048576,"vram_free_mb":None}
    app=App(out/"profile",measure=measure,manager_native_path=pathlib.Path(a.native),discussion_enabled=True,cognitive_aux_root=pathlib.Path(a.aux));results=[];start=time.perf_counter();app.web()
    try:
        queue=app.queue.status();debate=app.discussion.history();library_sha=sha((root/"shared.sqlite").read_bytes())
        for v,t in zip(VARIANTS,tasks):
            began=time.perf_counter();result=app.cognitive.run(t,True);r=result["receipt"]
            require(result["api_events"]==["queued","running","completed"] and result["new_native_invocations"]==r["native_invocations"] and not r["promoted"] and not r["external_actions"] and r["model_tokens"]==0,"Native receipt safety")
            require(all(c["cpu_affinity_verified"] and c["environment_sentinel_absent"] for c in r["contributions"] if c["native"] is not None),"Native isolation")
            cs={c["specialist"]:c["status"] for c in r["contributions"]}
            if v=="g1":require(r["native_invocations"]==4,"Pilot not four native calls; stop")
            feedback=None
            if cs.get("numeric_formula")==cs.get("meta_review")=="candidate":
                feedback=app.cognitive.feedback(t["task_id"]+"-review",t["task_id"],"formula","meta",True);require(not feedback["promoted"] and not feedback["weights_changed"],"Feedback quarantine")
            db=sqlite3.connect(root/("delta-"+v+".sqlite"))
            try:
                before=db.execute("SELECT * FROM weights ORDER BY version").fetchall();record={"schema":"bim.r12b.factory-experience/1","variant":v,"ticket":result["ticket_id"],"task_sha":r["task_sha"],"receipt_sha":r["receipt_sha"],"status":cs,"quarantine":feedback,"used_for_training":False}
                with db:db.execute("INSERT INTO experience VALUES(?,?)",(sha(canonical(record)),canonical(record)))
                require(before==db.execute("SELECT * FROM weights ORDER BY version").fetchall(),"Weights changed")
            finally:db.close()
            results.append({"variant":v,"result":result,"feedback":feedback,"wall_s":time.perf_counter()-began})
            (out/"results-private.json").write_text(canonical(results),encoding="utf8")
            print(v,r["native_invocations"],cs,flush=True)
        checks={"ten_roles":len(results)==10,"one_ticket_each":app.cognitive.bridge_calls==10,"queue_unchanged":queue==app.queue.status(),"debate_unchanged":debate==app.discussion.history(),"shared_immutable":library_sha==sha((root/"shared.sqlite").read_bytes()),"ledger":app.s.check_chain()}
        aggregate={"schema":"bim.r12b.factory-proof/1","checks":checks,"native_invocations":sum(x["result"]["new_native_invocations"] for x in results),"potential":40,"roles":[{"variant":x["variant"],"native_invocations":x["result"]["new_native_invocations"],"statuses":{c["specialist"]:c["status"] for c in x["result"]["receipt"]["contributions"]},"feedback":x["feedback"] is not None,"wall_s":x["wall_s"]} for x in results],"wall_s":time.perf_counter()-start,"model_tokens":0,"external_actions":False,"promoted":False,"concurrency":"native bridge serial; role episodes in R12 separate"}
        (out/"proof-aggregate.json").write_text(canonical(aggregate),encoding="utf8")
        print(json.dumps(aggregate),flush=True)
    finally:app.close()
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--stage",required=True);p.add_argument("--native",required=True);p.add_argument("--aux",required=True);run(p.parse_args())
