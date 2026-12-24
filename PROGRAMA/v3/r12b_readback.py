"""Reopen R12b without invoking factories; verify all saved receipts and UI."""
import argparse,pathlib,sqlite3,json,psutil,time
from runtime import canonical,sha
from manager_hub import require
from server import App
from playwright.sync_api import sync_playwright,expect
def run(a):
    root=pathlib.Path(a.stage);out=root/"factory-r12b";scale=json.loads((root/"proof-private.json").read_bytes());saved=json.loads((out/"results-private.json").read_bytes())
    app=App(out/"profile",measure=lambda:{"ts":time.time(),"ram_available_mb":psutil.virtual_memory().available//1048576,"vram_free_mb":None},manager_native_path=pathlib.Path(a.native),discussion_enabled=True,cognitive_aux_root=pathlib.Path(a.aux));url=app.web()
    checks={};err=[];blocked=[]
    try:
        status=app.cognitive.status()
        checks["ten_receipts"]=len(status["tasks"])==len(saved)==10
        checks["exact_receipts"]=all(next(t["receipt"] for t in status["tasks"] if t["id"]==x["result"]["receipt"]["task_id"])==x["result"]["receipt"] for x in saved)
        checks["ten_feedback"]=len(status["feedback"])==10
        checks["zero_calls"]=app.cognitive.bridge_calls==0
        checks["ledger"]=app.s.check_chain()
        checks["weight_digests_unchanged"]=True;checks["all_delta_feedback"]=True
        for x in scale["variant_results"]:
            c=sqlite3.connect("file:"+str(root/("delta-"+x["variant"]+".sqlite")).replace("\\","/")+"?mode=ro",uri=True)
            try:
                checks["weight_digests_unchanged"] &= c.execute("SELECT digest FROM weights WHERE version='candidate-frozen'").fetchone()[0]==x["weights_sha"]
                checks["all_delta_feedback"] &= c.execute("SELECT count(*) FROM experience").fetchone()[0]==10 and c.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            finally:c.close()
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=a.edge,headless=True,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=2","--no-first-run"]);ctx=b.new_context(viewport={"width":1440,"height":900})
            def guard(r):
                if r.request.url.startswith(url+"/"):r.continue_()
                else:blocked.append(r.request.url);r.abort()
            ctx.route("**/*",guard);page=ctx.new_page();page.on("pageerror",lambda e:err.append(str(e)));page.goto(url);page.locator("#managerNav").click();expect(page.locator("#cognitiveRows")).to_contain_text("r12b-principal")
            page.locator("#cognitivePanel").scroll_into_view_if_needed();page.screenshot(path=out/"r12b-viewport.png",animations="disabled")
            b.close()
        checks["no_browser_error"]=not err
        checks["still_zero_calls"]=app.cognitive.bridge_calls==0
        checks["no_external_action"]=all("kaspersky-labs.com" in x for x in blocked)
        result={"checks":checks,"actual_calls_on_reopen":0,"receipts":10,"feedback":10,"source_sha":sha((out/"proof-aggregate.json").read_bytes()),"blocked_requests":len(blocked)}
        (out/"readback-viewport.json").write_text(canonical(result),encoding="utf8");print(json.dumps(result))
        require(all(checks.values()),"Readback gate")
    finally:app.close()
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for key in ("stage","native","aux","edge"):p.add_argument("--"+key,required=True)
 run(p.parse_args())
