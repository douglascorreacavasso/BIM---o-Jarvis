"""R13 approved novel need: one narrow synthetic numeric formula research, not auto install."""
import pathlib,argparse,json,time,psutil,sqlite3
from runtime import canonical,sha
from manager_hub import require
from mesa_runtime import Mesa
from server import App
def run(a):
    root=pathlib.Path(a.stage);proof=json.loads((root/"proof-private.json").read_bytes());require(all(proof["aggregate"]["checks"].values()),"Routine study gate")
    out=root/"novel";require(not out.exists(),"No duplicate novel experiment");out.mkdir()
    path=root/"B"/"principal.sqlite";db=sqlite3.connect(path);scope=db.execute("SELECT template_sha FROM scope").fetchone()[0];db.close()
    m=Mesa(path,"principal",scope,resume=True)
    t={"id":"r13-new-numeric-relationship","routine":"new_formula","input":{"samples":[[i,13.5*i-19] for i in range(18)],"fresh":[[i+.25,13.5*(i+.25)-19] for i in range(10)]},"depends":[],"authorized":True}
    try:
        need=m.run(t);require(need["state"]=="abstain" and need["factory_calls"]==0 and need["need_id"]==t["id"],"Recognized novel need")
        row=m.db.execute("SELECT request_sha,status FROM needs WHERE id=?",(t["id"],)).fetchone();require(row==(sha(canonical(t)),"candidate_review_required"),"Need provenance")
    finally:m.close()
    task={"schema":"bim.cognitive.task/1","origin":"synthetic_fixture","task_id":"r13-new-numeric-relationship","goal":"synthetic_review","steps":[{"id":"formula","kind":"numeric_formula","payload":{"samples":t["input"]["samples"]},"depends_on":[]},{"id":"meta","kind":"meta_review","payload":{"fresh":t["input"]["fresh"]},"depends_on":["formula"]}]}
    (out/"request.json").write_text(canonical({"need":need,"factory_task":task}),encoding="utf8")
    p=psutil.Process();p.cpu_affinity(p.cpu_affinity()[:1])
    app=App(out/"profile",measure=lambda:{"ts":time.time(),"ram_available_mb":psutil.virtual_memory().available//1048576,"vram_free_mb":None},manager_native_path=pathlib.Path(a.native),discussion_enabled=True,cognitive_aux_root=pathlib.Path(a.aux));app.web()
    try:
        q=app.queue.status();d=app.discussion.history();start=time.perf_counter()
        res=app.cognitive.run(task,True);r=res["receipt"];cs={x["specialist"]:x["status"] for x in r["contributions"]}
        feedback=None
        if cs.get("numeric_formula")==cs.get("meta_review")=="candidate":feedback=app.cognitive.feedback(task["task_id"]+"-review",task["task_id"],"formula","meta",True)
        require(res["api_events"]==["queued","running","completed"] and not r["external_actions"] and not r["promoted"] and r["model_tokens"]==0,"Native scope")
        record={"need_sha":need["receipt_sha"],"native_receipt_sha":r["receipt_sha"],"status":"quarantine_not_installed","factory_calls":res["new_native_invocations"],"feedback":feedback}
        con=sqlite3.connect(path)
        try:
            with con:
                con.execute("CREATE TABLE IF NOT EXISTS research(id TEXT PRIMARY KEY,receipt TEXT)")
                con.execute("INSERT INTO research VALUES(?,?)",(t["id"],canonical(record)))
                con.execute("UPDATE needs SET status='quarantine_not_installed' WHERE id=? AND status='candidate_review_required'",(t["id"],))
        finally:con.close()
        checks={"actual_need":True,"native_receipt":True,"queue_unchanged":q==app.queue.status(),"debate_unchanged":d==app.discussion.history(),"not_installed":True,"ledger":app.s.check_chain(),"zero_model":r["model_tokens"]==0}
        report={"checks":checks,"record":record,"receipt":res,"factory_statuses":cs,"wall_s":time.perf_counter()-start,"scope":"Novel synthetic need only; candidate quarantine"}
        (out/"proof.json").write_text(canonical(report),encoding="utf8");print(json.dumps({"checks":checks,"statuses":cs,"calls":res["new_native_invocations"],"wall_s":report["wall_s"],"feedback":feedback is not None}))
    finally:app.close()
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("stage","native","aux"):p.add_argument("--"+k,required=True)
 run(p.parse_args())
