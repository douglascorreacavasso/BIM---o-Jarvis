"""R15 readback only: actual candidate queue UI capture with no dispatch."""
import argparse,pathlib,json,psutil,time
from runtime import canonical,sha
from server import App
from manager_hub import require
from playwright.sync_api import sync_playwright,expect
def run(a):
 stage=pathlib.Path(a.stage)
 app=App(stage/"profile",measure=lambda:{"ts":time.time(),"ram_available_mb":psutil.virtual_memory().available//1048576,"vram_free_mb":None},manager_native_path=pathlib.Path(a.native),discussion_enabled=True);url=app.web()
 errors=[];blocked=[]
 try:
    q=app.queue.status();m=app.manager.status();require(q["mode"]=="complete" and q["starts"]==1 and m["tickets"]==2 and app.manager.bridge_jobs==0,"Readback gate")
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=a.edge,headless=True,args=["--disable-gpu","--disable-background-networking","--no-first-run","--renderer-process-limit=2"]);ctx=b.new_context(viewport={"width":1440,"height":900})
        def guard(r):
            if r.request.url.startswith(url+"/"):r.continue_()
            else:blocked.append(r.request.url);r.abort()
        ctx.route("**/*",guard);page=ctx.new_page();page.on("pageerror",lambda e:errors.append(str(e)));page.goto(url);page.locator("#managerNav").click();expect(page.locator("#queueRows")).to_contain_text("mrcf-r5-review");expect(page.locator("#queueRows")).to_contain_text("r15-synthetic-contradiction");page.locator("#liveQueue").scroll_into_view_if_needed();page.screenshot(path=stage/"r15-queue-viewport.png",animations="disabled");b.close()
    result={"queue_exact":q==app.queue.status(),"events_exact":m["events"]==app.manager.status()["events"],"zero_dispatch":app.manager.bridge_jobs==0,"page_errors":len(errors),"external_requests_blocked":len(blocked),"ledger":app.s.check_chain()}
    (stage/"ui-readback.json").write_text(canonical(result),encoding="utf8");print(json.dumps(result));require(result["queue_exact"] and result["events_exact"] and result["zero_dispatch"] and not errors and result["ledger"],"UI readback")
 finally:app.close()
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("stage","native","edge"):p.add_argument("--"+k,required=True)
 run(p.parse_args())
