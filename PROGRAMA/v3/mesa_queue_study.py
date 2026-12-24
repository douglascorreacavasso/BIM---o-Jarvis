"""R15 one finite persistent queue: one fresh public source + approved synthetic negative."""
import argparse,pathlib,json,base64,time,psutil
from runtime import canonical,sha
from manager_hub import require
from server import App
from mesa_real_review import git_blob
def item(id,project,raw,claims,priority,context):
 e={"schema":"bim.manager.event.v2","project_id":project,"event_id":id,"sequence":1,"previous_event":None,"kind":"mesa_public_aggregate","proof_sha256":sha(raw),"claims":{k:{"path":["derived",k],"expected":v} for k,v in claims.items()},"relations":[],"operator_context":context}
 return {"event":e,"proof_b64":base64.b64encode(raw).decode(),"priority":priority,"depends_on":[]}
def main(a):
 stage=pathlib.Path(a.stage);require(not stage.exists(),"New candidate queue")
 raw=pathlib.Path(a.summary).read_bytes();require(git_blob(raw)==a.git_blob and sha(raw)==a.sha,"Public source pin")
 p=psutil.Process();p.cpu_affinity(p.cpu_affinity()[:1])
 def measure():return {"ts":time.time(),"ram_available_mb":psutil.virtual_memory().available//1048576,"vram_free_mb":None}
 require(measure()["ram_available_mb"]>=6144,"RAM floor");stage.mkdir()
 positive=item("mrcf-r5-review","mrcf-r5-public",raw,{"valid":True,"holdout":1000,"gates_passed":12,"gate":True,"stable_accepted":90,"stable_covered":77,"surprise_covered":0},70,"Pinned public R5 synthetic summary; no production promotion")
 negative_raw=canonical({"schema":"mrcf-r5-synthetic/1","gate":{"checks":{str(i):False for i in range(12)},"passed":True}}).encode()
 negative=item("r15-synthetic-contradiction","r15-synthetic",negative_raw,{"valid":False},95,"Approved authorial synthetic contradiction; reject without production action")
 (stage/"prereg.json").write_text(canonical({"positive_sha":sha(raw),"negative_sha":sha(negative_raw),"commit":a.commit,"scope":"one start; add negative while running if observed; no replay; no model"}),encoding="utf8")
 app=App(stage/"profile",measure=measure,manager_native_path=pathlib.Path(a.native),discussion_enabled=True);app.web()
 t0=time.perf_counter()
 try:
    before=app.discussion.history();app.queue.add([positive],True);app.queue.control("start",True)
    seen=False;added=False;deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        s=app.queue.status();state=s["items"][0]["state"]
        if state=="running":
            seen=True;app.queue.add([negative],True);added=True;break
        if state in ("verified","verified_failed","blocked"):
            if s["mode"]=="running":app.queue.add([negative],True);added=True
            break
        time.sleep(.01)
    require(added,"Missed one-start window; don't silently restart")
    app.queue.add([negative],True) # idempotent exact duplicate, never adds another item.
    while time.monotonic()<deadline:
        s=app.queue.status()
        if s["mode"]=="complete":break
        time.sleep(.05)
    manager=app.manager.status();ev={e["id"]:e for e in manager["events"]};good=ev["mrcf-r5-review"];bad=ev["r15-synthetic-contradiction"];rr=good["receipt"]["mesa_review"];br=bad["receipt"]["mesa_review"]
    trace=s["trace"];add=next(x for x in trace if x["id"]=="r15-synthetic-contradiction" and x["kind"]=="added");disp=next(x for x in trace if x["id"]=="mrcf-r5-review" and x["kind"]=="dispatch");end=next(x for x in trace if x["id"]=="mrcf-r5-review" and x["kind"]=="terminal")
    checks={"one_start":s["starts"]==1,"two_tasks":len(s["items"])==2,"queue_drained":s["mode"]=="complete" and s["raw_proofs_pending"]==0,"actual_source_verified":good["state"]=="verified" and rr["verification_passed"],"malformed_rejected":bad["state"]=="verified_failed" and not br["verification_passed"],"two_native_tickets":manager["tickets"]==2 and app.manager.bridge_jobs==2,"native_lifecycle":all(x["receipt"]["api_events"]==["queued","running","completed"] for x in (good,bad)),"seven_typed_receipts":len(rr["trace"])==7,"no_production":not rr["promoted"] and not br["promoted"] and not rr["external_actions"] and rr["model_calls"]==0,"chat_unchanged":before==app.discussion.history(),"ledger":app.s.check_chain(),"exact_duplicate_not_added":sum(x["kind"]=="added" for x in trace)==2}
    actual_overlap=disp["ts"]<=add["ts"]<=end["ts"]
    proof={"schema":"bim.r15.queue-review-proof/1","checks":checks,"queue":s,"manager":manager,"observed_running":seen,"added_midflight":actual_overlap,"start_to_finish_s":time.perf_counter()-t0,"source_commit":a.commit,"source_git_blob":a.git_blob,"source_sha":a.sha,"scope":"fresh public aggregate plus authorial synthetic malformed negative; no calculation rerun"}
    (stage/"proof-private.json").write_text(canonical(proof),encoding="utf8");require(all(checks.values()),"Queue proof gate")
 finally:app.close()
 # Reopen completed persistent stage. No ingest call, no tasks executed.
 app=App(stage/"profile",measure=measure,manager_native_path=pathlib.Path(a.native),discussion_enabled=True);app.web()
 try:
    current=app.queue.status();now=app.manager.status()
    restart={"starts_unchanged":current["starts"]==1,"queue_exact":current==s,"receipts_exact":now["events"]==manager["events"],"zero_dispatch":app.manager.bridge_jobs==0,"zero_raw_pending":current["raw_proofs_pending"]==0,"ledger":app.s.check_chain()}
    require(all(restart.values()),"Restart readback gate")
    final={"checks":checks,"restart":restart,"added_midflight":actual_overlap,"observed_running":seen,"queue_trace":[{"kind":x["kind"],"id":x["id"],"ts":x["ts"]} for x in trace],"start_to_finish_s":proof["start_to_finish_s"],"facts":rr["details"],"decision":rr["decision"],"negative":br["decision"],"routine_count":len(rr["trace"]),"model_calls":0,"factory_calls":0,"native_tickets":2}
    (stage/"proof-aggregate.json").write_text(canonical(final),encoding="utf8");print(json.dumps(final))
 finally:app.close()
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("stage","summary","git-blob","sha","native","commit"):p.add_argument("--"+k,required=True)
 main(p.parse_args())
