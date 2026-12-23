import pathlib,os,json,time
from playwright.sync_api import sync_playwright,expect
from server import App,SOURCE
from runtime import sha,canonical
R=pathlib.Path(os.environ["BIM_UI_PROOF"]).resolve();R.mkdir(exist_ok=True);stage=R/"ui-data";assert not stage.exists()
# Synthetic inventory, no real user model names or tasks, no inference execution.
class FixtureBroker:
    def inventory(self):return [{"name":"gemma3:4b","size":3300000000},{"name":"llama3.1:8b","size":4900000000},{"name":"gemma4:latest","size":9600000000}]
    def chat(self,*a,**k):raise AssertionError("Generation disabled in UI test")
def measure():return {"ts":time.time(),"ram_available_mb":9000,"vram_free_mb":10000}
catalog=R/"fixture-catalog.json";catalog.write_text(json.dumps([{"id":"fixture","name":"Programa autoral de teste","source":"fixture"}]),encoding="utf8")
a=App(stage,catalog,inference=False,broker=FixtureBroker(),measure=measure)
url=a.web();checks=[];blocked=[];errors=[]
def ck(n,v):assert v,n;checks.append(n)
try:
    ck("startup voice screen and camera disabled by manifest",not any(a.get_state()["controls"][k] for k in ("startup","mic","tts","camera","screen")))
    ck("V2 installed baseline pin",sha((SOURCE/"index.html").read_bytes())=="2e5faf2d80d66d3d21e60a660bc8899553ec017969beef6fc06fb56db144cdf3")
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",headless=True,args=["--disable-background-networking","--no-first-run","--renderer-process-limit=2","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        ctx=browser.new_context(viewport={"width":1440,"height":1000},reduced_motion="reduce")
        def guard(route):
            if route.request.url.startswith(url+"/"):route.continue_()
            else:blocked.append(route.request.url);route.abort()
        ctx.route("**/*",guard)
        baseline=ctx.new_page();baseline.goto(url+"/baseline");baseline.wait_for_timeout(900);baseline.screenshot(path=R/"01-v2-orbital-safe-render.png",animations="disabled");baseline.close()
        page=ctx.new_page();page.on("pageerror",lambda e:errors.append(str(e)));resp=page.goto(url);assert resp and "microphone=()" in resp.headers.get("permissions-policy","")
        expect(page.locator("#ollamaHealth")).to_contain_text("3 modelos")
        ck("actual V3 UI preserves orbital layout",page.locator(".topo").count()==1 and page.locator(".lateral.esquerda").count()==1 and page.locator(".lateral.direita").count()==1 and page.locator("#orbe").count()==1)
        ck("voice and microphone disabled",page.locator("#microfone").is_disabled() and page.locator("#modoVoz").is_disabled())
        page.screenshot(path=R/"02-v3-orbital.png",animations="disabled")
        page.locator("#orbToggle").click();expect(page.locator("#orbToggle")).to_contain_text("ativada");page.wait_for_timeout(500)
        page.screenshot(path=R/"03-v3-orb-original.png",animations="disabled");ck("original shader loaded explicitly",page.evaluate("typeof window.BIMOrb==='object' && window.BIMOrb.webgl===true"))
        for width,height in [(1366,768),(1440,1000),(1920,1080)]:
            page.set_viewport_size({"width":width,"height":height});page.wait_for_timeout(250)
            boxes=page.evaluate("(()=>{const b=id=>document.getElementById(id).getBoundingClientRect().toJSON();return {orb:b('orbePalco'),hint:document.querySelector('.saudacao').getBoundingClientRect().toJSON(),state:b('fluxoReal'),input:b('formulario')}})()")
            ck(f"layout {width}x{height}: ring and title not overlapping, form visible",boxes["orb"]["top"]>=boxes["state"]["bottom"] and boxes["orb"]["bottom"]<=boxes["hint"]["top"] and boxes["input"]["bottom"]<=height and boxes["orb"]["width"]<=350)
            page.screenshot(path=R/f"orb-{width}x{height}.png",animations="disabled")
        page.set_viewport_size({"width":1440,"height":1000})
        page.locator("[data-painel=conselho]").click();ck("nine visible graph roles",page.locator("#graphs .role").count()==9);page.screenshot(path=R/"04-v3-council.png",animations="disabled")
        page.locator("[data-nav=projetos]").click();expect(page.locator("#activeView")).to_contain_text("Programa autoral de teste");ck("catalog only unvalidated",page.locator("#activeView").inner_text().endswith("not-validated"))
        page.locator("#openModel").click();page.locator("#modelSelect").select_option("gemma4:latest");expect(page.locator("#leasePrepare")).to_be_disabled();expect(page.locator("#modelBudget")).to_contain_text("Bloqueado");ck("heavy model blocked on daily budget UI",True);page.locator("#modelSelect").select_option("llama3.1:8b")
        page.locator("#leasePrepare").click();expect(page.locator("#leaseStatus")).to_contain_text("Aguardando")
        page.locator("#leaseConfirm").click();expect(page.locator("#leaseStatus")).to_contain_text("Confirmação")
        page.locator("#leaseAccept").check();page.locator("#leaseConfirm").click();expect(page.locator("#leaseStatus")).to_contain_text("Ticket ativo")
        page.screenshot(path=R/"05-v3-lease.png",animations="disabled");page.locator("#leaseReturn").click();expect(page.locator("#leaseStatus")).to_contain_text("padrão restaurado");ck("UI lease prepare deny confirm return",True)
        page.locator("#modalProvedores button[value=cancel]").click()
        page.locator("[data-nav=ferramentas]").click();expect(page.locator("#activeView")).to_contain_text("Paginação de pesos do modelo");expect(page.locator("#activeView")).to_contain_text("3621 MiB");expect(page.locator("#activeView button")).to_be_disabled();page.screenshot(path=R/"09-weight-pager-blocked.png",animations="disabled");ck("RIP R2 contract visible, backend disabled, baseline distinguished",True)
        page.locator("[data-nav=artefatos]").click();page.locator("#proposalPrepare").click();expect(page.locator("#proposalConsent")).to_be_visible()
        page.locator("#proposalApply").click();expect(page.locator("#activeView pre")).to_contain_text("Approval required");page.locator("#proposalConsent").check();page.locator("#proposalApply").click();expect(page.locator("#activeView pre")).to_contain_text("applied")
        page.locator("#proposalConsent").check();page.locator("#proposalRollback").click();expect(page.locator("#activeView pre")).to_contain_text("restored");ck("UI reversible proposal",a.proposal.file.read_bytes()==a.proposal.BEFORE);page.screenshot(path=R/"06-v3-rollback.png",animations="disabled")
        page.locator("[data-nav=conversa]").click();page.locator("#entrada").fill("Teste textual local, sem inferência");page.locator("#enviar").click();expect(page.locator("#mensagens")).to_contain_text("Inferência física ainda não homologada");ck("actual UI prevents unvalidated inference",True)
        page.locator("#miniMode").click();expect(page.locator("#miniLauncher")).to_be_visible();ck("mini-orb closed with no panel",page.locator("#miniPanel").is_hidden() and page.locator("#app").is_hidden());page.screenshot(path=R/"07-mini-orb-closed.png",animations="disabled")
        page.locator("#miniLauncher").click();expect(page.locator("#miniPanel")).to_be_visible();page.screenshot(path=R/"08-mini-orb-expanded.png",animations="disabled");page.locator("#miniInput").fill("Texto de teste");page.locator("#miniForm button").click();expect(page.locator("#miniResult")).to_contain_text("Inferência física ainda não homologada")
        page.locator("#miniClose").click();expect(page.locator("#miniPanel")).to_be_hidden();page.locator("#miniLauncher").click();page.locator("#miniRestore").click();expect(page.locator("#app")).to_be_visible();ck("mini-orb text, collapse, restore",True)
        page.locator("[data-painel=contexto]").click();page.locator("#compact").click();expect(page.locator("#compactResult")).to_contain_text("archive_sha");ck("UI compact operation",True)
        # Untrusted direct API call has no origin or consent.
        request=ctx.request.post(url+"/api/lease",data={"action":"prepare","model":"llama3.1:8b"});ck("HTTP no origin denied",request.status==403)
        ck("no browser errors",not errors);ck("no external accepted",all("kaspersky-labs.com" in x for x in blocked))
        ck("audit chain after UI",a.s.check_chain())
        browser.close()
    proof={"passed":len(checks),"checks":checks,"browser_errors":len(errors),"external_blocked":len(blocked),"external_allowed":0,"scope":"Edge headless synthetic inventory and resource counters; no microphone, camera, screen or inference; V2 baseline original markup/CSS/shader, legacy scripts excluded","screenshots":{f.name:sha(f.read_bytes()) for f in R.glob("*.png")}}
    (R/"ui-proof.json").write_text(canonical(proof),encoding="utf8");print("PASS",len(checks),proof["external_blocked"])
finally:a.close()
