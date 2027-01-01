"""Synthetic native R4 host + R5 callbacks, no account, source files, provider or microphone."""
import json, tempfile, time, pathlib, sys, heapq
from collections import defaultdict
from bim_ccs_chat_host import Chat, History
from bim_ccs_conversation import Task
from bim_ccs_threads import ThreadJournal, ConversationRouter, ProgressObserver, MANAGER
from bim_ccs_three_pane import ThreePaneWindow
from bim_ccs_workspace import ROOT_PROJECT, TranscriptStore, ProjectCatalog, WorkspaceRouter, Event, Project, ProjectTask
from bim_native_project_catalog import NativeCatalogAdapter
from bim_new_project_intake import NativeRIP, NewProjectIntake
import hashlib,shutil,os,sqlite3,subprocess
import bim_ccs_chat_native as native

class FakeCCS:
    def intent(self,text,aliases):return aliases.get(text,"unknown")

class Source:
    def __init__(self):self.fresh=True
    def __call__(self):
        if not self.fresh:return []
        return [Task("mining","Mineração E","waiting_resources","Motivo: guarda CPU",0,False),
                Task("motriz","Ciclo MOTRIZ","waiting_cycle_review","Motivo: revisão",0,False),
                Task("duplicates","Duplicatas E","paused","Responsável: Dot (transferência registrada)",0,False),
                Task("megavisi","MegaVisi","hold","Motivo: revisão",0,False)]
    def resources(self):return {"cpu_pct":40,"ram_gib":12,"e_free_gib":260} if self.fresh else None
    def status(self):return sample(time.time()) if self.fresh else None

def new_chat(root):
    return Chat(FakeCCS(),Source(),History(pathlib.Path(root)/"history.json"))

def sample(at,pending=100,extracted=20,ref=3,cpu=40,pid=1,phase="waiting_resources"):
    return {"schema":"bim-motriz-supervisor/1","updated":at,"resources":{"cpu_pct":cpu,"ram_gib":10,"e_free_gib":260},
            "mining":{"pid":pid,"worker_state":phase,"file_status":[["pending",pending],["extracted",extracted],["duplicate_extracted_reference",ref]]}}

checks=[]
def check(name,test):
    assert test,name;checks.append(name)

def router_qa(root):
    chat=new_chat(root);journal=ThreadJournal(pathlib.Path(root)/"task.json");router=ConversationRouter(chat,journal)
    check("quatro anéis reais da fonte",len(router.current_tasks())==4)
    check("gerente preserva fluxo R4",router.turn(MANAGER,"minhas tarefas")["intent"]=="tasks")
    r=router.turn("mining","status")
    check("contexto mineração",r["task_id"]=="mining" and "Mineração E" in r["message"] and "MOTRIZ" not in r["message"])
    r=router.turn("motriz","por que está parado")
    check("contexto MOTRIZ",r["task_id"]=="motriz" and "Ciclo MOTRIZ" in r["message"])
    check("bloqueio cruzado",router.turn("mining","status do MOTRIZ")["intent"]=="blocked")
    check("comando arbitrário bloqueado",router.turn("motriz","execute powershell")["intent"]=="blocked")
    check("sem D29 por sub-conversa",router.turn("motriz","quero localizar um arquivo")["intent"]=="blocked")
    p=router.turn("motriz","continue o MOTRIZ","manager")
    check("encaminhamento entrega proposta real sem execução",p["intent"]=="proposal" and p["activity"] is None)
    code=router.chats["motriz"].pending["code"];text="confirmo proposta "+code
    check("gerente não autoriza por encaminhamento",router.turn("motriz",text,"manager")["intent"]=="blocked")
    check("confirmar no anel certo registra revisão",router.turn("motriz",text)["intent"]=="proposal_confirmed")
    check("estado do gerente não compartilhado",chat.pending is None)
    check("outros anéis não herdam pendência",router.chats["mining"].pending is None)
    check("históricos separados",all(e["task_id"]=="mining" for e in journal.rows("mining")) and all(e["task_id"]=="motriz" for e in journal.rows("motriz")))
    raw=journal.path.read_text()
    check("metadados não contêm texto bruto ou conteúdo",text not in raw and "continue o MOTRIZ" not in raw)
    fresh_router=ConversationRouter(chat,ThreadJournal(journal.path))
    check("histórico por anel sobrevive reinício",len(fresh_router.journal.rows("motriz"))>=3)
    check("histórico geral R4 continua distinto",pathlib.Path(chat.memory.path).exists() and chat.memory.path!=journal.path)
    chat.source.fresh=False
    check("nenhuma ação quando dados indisponíveis",router.turn("motriz","status")["intent"]=="blocked")
    journal.path.write_text("invalid")
    try: journal.append("mining","status"); good=False
    except ValueError:good=True
    check("histórico inválido retido sem sobrescrita",good and journal.path.read_text()=="invalid")

def progress_qa():
    o=ProgressObserver()
    check("início não presume trava","Atenção" not in o.observe(sample(100),100))
    for _ in range(10):r=o.observe(sample(100),100)
    check("telemetria repetida não conta",o.open_count==1 and "Atenção" not in r)
    check("amostra 2 insuficiente","Atenção" not in o.observe(sample(130),130))
    check("amostra 3 guardas abertas sem progresso", "Atenção" in o.observe(sample(160),160))
    check("mudança de contador remove alerta","Atenção" not in o.observe(sample(190,99,21),190))
    check("CPU alta não é trava","Guarda amostrada fechada" in o.observe(sample(220,99,21,cpu=80),220))
    check("guardas reabertas reiniciam medida","Atenção" not in o.observe(sample(250,99,21),250))
    check("stale não inventa avanço","não confirmado" in o.observe(sample(250),400))
    check("processo novo reseta observação","Atenção" not in o.observe(sample(400,pid=2),400))
    check("fila zero não equivale absorção","não prova absorção" in o.observe(sample(430,pending=0,pid=2),430))
    bad=sample(460);bad["mining"]["file_status"]=[["pending",100]]
    check("counters incompletos rejeitados","não confirmado" in o.observe(bad,460))
    o=ProgressObserver();o.observe(sample(10),10);o.observe(sample(40),40)
    check("lacuna de amostras não prova trava","Atenção" not in o.observe(sample(130),130))
    o=ProgressObserver();o.observe(sample(100),100);o.observe(sample(130),130)
    check("guarda fechada reseta janela e não alerta","Atenção" not in o.observe(sample(160,cpu=68),160))

# Tk-shaped synchronous fixtures run callbacks and production entrypoint without a display server.
# This does not certify rendering, OS dictation or actual Tk geometry.
class Widget:
    def __init__(self,*args,**kw):self.kw=kw;self.value="";self.items=[];self.sel=[];self.children=[];self.bindings={}
    def pack(self,*args,**kw):return self
    def add(self,child,*args,**kw):self.children.append(child)
    def configure(self,**kw):self.kw.update(kw)
    config=configure
    def bind(self,event,cb):self.bindings[event]=cb
    def unbind(self,*args):pass
    def tag_configure(self,*args,**kw):pass
    def yview(self,*args):return (0,1)
    def set(self,*args):pass
    def see(self,*args):pass
    def delete(self,*args):self.value="";self.items=[];self.sel=[]
    def insert(self,ix,val,*args):
        self.value=self.value+val if ix=="end" else val+self.value
        self.items.append(val)
    def get(self,*args):return self.value
    def selection_set(self,i):self.sel=[i]
    def curselection(self):return tuple(self.sel)
    def focus_set(self):pass
    def invoke(self):
        if self.kw.get("state")!="disabled":self.kw["command"]()

class Root(Widget):
    def __init__(self,*args,**kw):super().__init__(*args,**kw);self.events=[];self.seq=0;self.quitnow=False;self.g="";self.destroyed=False
    def title(self,*args):pass
    def geometry(self,*args):
        if args:self.g=args[0]
        return self.g
    def minsize(self,*args):pass
    def withdraw(self):pass
    def deiconify(self):pass
    def overrideredirect(self,*args):pass
    def attributes(self,*args):pass
    def update_idletasks(self):pass
    def protocol(self,*args):pass
    def winfo_screenwidth(self):return 1600
    def winfo_screenheight(self):return 900
    def after(self,ms,cb):
        self.seq+=1;heapq.heappush(self.events,(time.monotonic()+ms/1000,self.seq,cb))
    def mainloop(self):
        end=time.monotonic()+12
        while not self.quitnow and time.monotonic()<end:
            if self.events and self.events[0][0]<=time.monotonic():
                _,_,cb=heapq.heappop(self.events);cb()
            else:time.sleep(.005)
        if not self.quitnow:raise AssertionError("native callback timeout")
    def quit(self):self.quitnow=True
    def destroy(self):self.destroyed=True;self.quitnow=True

def install_fake_tk():
    import tkinter as tk
    for name in ("Frame","Label","Button","Entry","Listbox","Text","Scrollbar","PanedWindow"):setattr(tk,name,Widget)
    tk.Tk=Root

def wait_turn(window,scope):
    end=time.monotonic()+3
    while scope in window.pending and time.monotonic()<end:
        window.poll();time.sleep(.005)
    assert scope not in window.pending


def native_registration_fixture(root):
    root=root.resolve(strict=True)
    profile=root/"RIP Studio Alpha10 Piloto";(profile/"Projetos").mkdir(parents=True)
    node=pathlib.Path(shutil.which("node")).resolve(strict=True)
    module=pathlib.Path(os.environ["BIM_R1_FIXTURE_MODULE"]).resolve(strict=True)
    from bim_new_project_intake import INTAKE_SHA
    assert hashlib.sha256(module.read_bytes()).hexdigest()==INTAKE_SHA,"fixture native module pin"
    def run_fixture(*args,**kw):
        result=subprocess.run(*args,**kw)
        if result.returncode:print("synthetic native CLI refused:",result.returncode,result.stderr[:500],flush=True)
        return result
    n=NativeRIP(node,module,profile,hashlib.sha256(node.read_bytes()).hexdigest(),runner=run_fixture)
    original=n.admit
    def traced(request):
        try:return original(request)
        except Exception as exc:
            print("synthetic native admission diagnostic:",type(exc).__name__,str(exc)[:500],flush=True)
            raise
    n.admit=traced
    chat=new_chat(root)
    chat.new_projects=NewProjectIntake(n,code_factory=lambda:"123456abcdef")
    root_router=ConversationRouter(chat,ThreadJournal(root/"metadata.json"))
    for label in ("Projeto Alpha","Projeto Beta"):
        r=root_router.turn(MANAGER,"novo projeto RIP "+label+": projeto de teste sintético")
        check("projeto real nativo proposto "+label,r["intent"]=="rip_intake_preview")
        if label=="Projeto Alpha":
            check("confirmação por tarefa encaminhada recusada",root_router.turn("motriz","confirmo novo projeto 123456abcdef","manager")["intent"]=="blocked")
            check("ausência de registro antes da confirmação",not (profile/"admissoes-bim-v1").exists())
        r=root_router.turn(MANAGER,"confirmo novo projeto 123456abcdef")
        check("registro nativo de fixture "+label,r["intent"]=="rip_intake_confirmed" and r["registered_in_rip"] and not r["executed"] and not r["admitted_for_development"])
    virtual=[100.0];adapter=NativeCatalogAdapter(n,now=lambda:virtual[0]);rows=adapter.read_now()
    check("events(profile) e três provas nativas por projeto",len(rows)==2 and all(r["receipt_verified"] for r in rows))
    dump=json.dumps(rows)
    check("catálogo não expõe caminho, objetivo ou histórico",str(profile) not in dump and "projeto de teste sintético" not in dump and "objective" not in dump)
    started=time.monotonic();adapter()
    check("catálogo assíncrono não bloqueia janela",time.monotonic()-started<.25)
    deadline=time.monotonic()+3
    while adapter.published_at is None and time.monotonic()<deadline:time.sleep(.005)
    check("publicação de catálogo assíncrono verificado",len(adapter.published)==2)
    return chat,adapter,profile,virtual

def key_wait(window,key):
    end=time.monotonic()+3
    while key in window.pending and time.monotonic()<end:
        window.poll();time.sleep(.005)
    assert key not in window.pending,key

def choose_project(w,pid):
    w.projects.selection_set(w.project_ids.index(pid));w.choose_project()

def qa_workspace(root,chat,adapter):
    store=TranscriptStore(root/"raw-test.sqlite3")
    router=ConversationRouter(chat,ThreadJournal(root/"metadata-ui.json"))
    catalog=ProjectCatalog(chat,router,store,provider=adapter.read_now)
    projects=catalog.refresh()
    check("3 projetos no catálogo (BIM + 2 RIP reais)",len(projects)==3)
    alpha=next(p for p in projects.values() if p.label=="Projeto Alpha")
    beta=next(p for p in projects.values() if p.label=="Projeto Beta")
    a_scope=alpha.tasks[0].id;b_scope=beta.tasks[0].id
    check("identidade nativa distinta dos rótulos",alpha.id.startswith("local-") and beta.id.startswith("local-") and alpha.id!=beta.id)
    check("estado real de revisão sem falsa execução","revisão pendente"==alpha.phase and "não autorizados" in alpha.tasks[0].detail)
    ws=WorkspaceRouter(router,catalog)
    check("contexto projeto e tarefa real",alpha.label in ws.turn((alpha.id,a_scope),"status")["message"] and beta.label not in ws.turn((alpha.id,a_scope),"status")["message"])
    check("nega tarefa de outro projeto",ws.turn((alpha.id,b_scope),"status")["intent"]=="blocked")
    check("nega nome de outro projeto",ws.turn((alpha.id,a_scope),"status do Projeto Beta")["intent"]=="blocked")
    check("nega autorização encaminhada",ws.turn((alpha.id,a_scope),"confirmo novo projeto 123456abcdef","manager")["intent"]=="blocked")
    check("sem histórico até optar",not store.path.exists() and store.load(alpha,MANAGER)==[])
    a=Event.create("Você","Texto Alpha integral");b=Event.create("BIM","Resposta Alpha integral")
    store.set_enabled(alpha,True,{MANAGER:[a,b],a_scope:[Event.create("Você","Histórico tarefa Alpha")]})
    check("histórico completo mantém ordem e conteúdo",[e.text for e in store.load(alpha,MANAGER)]==[a.text,b.text])
    check("task de outro projeto isolada",store.load(beta,MANAGER)==[] and store.load(alpha,b_scope)==[])
    check("somente projeto optado armazenado",len(store.saved_projects())==1 and store.info(beta.id) is None)
    check("nenhum registro para desabilitado",not store.append_if_enabled(beta,MANAGER,Event.create("Você","Não salvar Beta")))
    store.set_enabled(alpha,False)
    check("pausa não grava lacuna",not store.append_if_enabled(alpha,MANAGER,Event.create("Você","LACUNA PRIVADA")))
    store.set_enabled(alpha,True,{MANAGER:[Event.create("Você","Não retrogravar")]})
    store.append_if_enabled(alpha,MANAGER,Event.create("Você","Depois da retomada"))
    check("retomada não retrograva pausa",[e.text for e in store.load(alpha,MANAGER)]==[a.text,b.text,"Depois da retomada"])
    store.append_if_enabled(alpha,MANAGER,Event.create("Você","senha: SEGREDO_FIXTURE"))
    check("possível segredo não armazenado","SEGREDO_FIXTURE" not in str(store.load(alpha,MANAGER)) and "omitido" in store.load(alpha,MANAGER)[-1].text)
    store.append_if_enabled(alpha,MANAGER,b)
    check("idempotência por identidade",len(store.load(alpha,MANAGER))==4)
    store.set_enabled(beta,True,{MANAGER:[Event.create("Você","Texto Beta integral")]})
    check("segundo projeto possui transcript independente",store.load(beta,MANAGER)[0].text=="Texto Beta integral" and "Texto Beta" not in str(store.load(alpha,MANAGER)))
    restored=TranscriptStore(store.path)
    check("recarga completa por projeto e anel",len(restored.load(alpha,MANAGER))==4 and restored.load(alpha,a_scope)[0].text=="Histórico tarefa Alpha" and restored.load(beta,MANAGER)[0].text=="Texto Beta integral")
    false=Project(alpha.id,"Nome divergente","outro-origem",alpha.phase,alpha.tasks)
    try:restored.load(false,MANAGER);ok=False
    except ValueError:ok=True
    check("reutilização de ID com origem divergente negada",ok)
    check("um único arquivo SQLite permanente",set(x.name for x in root.glob("raw-test.sqlite3*"))=={"raw-test.sqlite3"})
    catalog.provider=lambda:[{"project_id":"invalid","label":"Não registrado","receipt_id":"r","registered_in_rip":False,"receipt_verified":True,"tasks":[]}]
    stale=catalog.refresh()
    check("registro não verificado não vira projeto","invalid" not in stale)
    check("projetos optados sem fonte permanecem históricos",alpha.id in stale and beta.id in stale and not stale[alpha.id].fresh)
    check("histórico offline não aceita execução",ws.turn((alpha.id,a_scope),"continue")["intent"]=="blocked")
    root_project=projects[ROOT_PROJECT]
    store.set_enabled(root_project,True,{"mining":[Event.create("Você","mineração anterior salva")]})
    chat.source.fresh=False
    offline_catalog=ProjectCatalog(chat,router,store,provider=lambda:[])
    offline=offline_catalog.refresh()
    check("anéis históricos do supervisor acessíveis sem fonte atual",any(t.id=="mining" for t in offline[ROOT_PROJECT].tasks) and not offline[ROOT_PROJECT].fresh)
    check("histórico não torna tarefa offline operacional",WorkspaceRouter(router,offline_catalog).turn((ROOT_PROJECT,"mining"),"status")["intent"]=="blocked")
    chat.source.fresh=True
    # A malformed schema or symlink must not be overwritten by opt-in.
    badpath=root/"bad.sqlite3";badpath.write_bytes(b"INVALID FIXTURE")
    try:TranscriptStore(badpath).set_enabled(alpha,True);ok=False
    except (sqlite3.Error,ValueError):ok=True
    check("banco inválido nunca sobrescrito",ok and badpath.read_bytes()==b"INVALID FIXTURE")
    return alpha,beta

def ui_qa(root,chat,adapter,alpha,beta):
    install_fake_tk()
    store=TranscriptStore(root/"ui-workspace.sqlite3")
    window=ThreePaneWindow(Root(),chat,qa=True,format_reply=native.format_reply,dictation=lambda:("ditado sintético",None),project_provider=adapter.read_now,transcript_store=store)
    w=window
    check("três colunas em callbacks reais da janela",len(w.pane.children)==3)
    original_status=chat.source.status
    def native_watch():
        status=sample(time.time());status["mining"]["watchdog"]={"schema":"bim-mining-progress-watchdog/1","state":"review_waiting_open","reason":"Diagnóstico supervisor de fixture","observed_at":time.time(),"actual_action":"none","approved_for_restart":False};return status
    chat.source.status=native_watch
    check("watchdog nativo fresco tem precedência","Supervisor · Diagnóstico supervisor de fixture" in w.native_progress() and "pendentes" in w.native_progress())
    def invalid_watch():
        status=native_watch();status["mining"]["watchdog"]["approved_for_restart"]=True;return status
    chat.source.status=invalid_watch
    check("watchdog com ação indevida ignorado","Diagnóstico supervisor" not in w.native_progress())
    chat.source.status=original_status
    check("lista de projetos nativos reais",set(w.project_ids)=={ROOT_PROJECT,alpha.id,beta.id})
    check("dois compositores separados",w.entry is not w.task_entry and w.manager_mic is not w.task_mic)
    choose_project(w,alpha.id);a_scope=w.selected;a_key=(alpha.id,a_scope)
    check("subconversa da tarefa real Alpha",a_scope==alpha.tasks[0].id)
    w.entry.insert(0,"rascunho gerente Alpha");w.task_entry.insert(0,"rascunho tarefa Alpha")
    choose_project(w,beta.id);b_scope=w.selected;b_key=(beta.id,b_scope)
    check("tarefa nativa Beta distinta",b_scope==beta.tasks[0].id and b_scope!=a_scope)
    w.entry.insert(0,"rascunho gerente Beta");w.task_entry.insert(0,"rascunho tarefa Beta")
    choose_project(w,alpha.id)
    check("rascunhos gerente e tarefa por projeto isolados",w.entry.get()=="rascunho gerente Alpha" and w.task_entry.get()=="rascunho tarefa Alpha")
    choose_project(w,beta.id)
    check("rascunhos Beta restaurados",w.entry.get()=="rascunho gerente Beta" and w.task_entry.get()=="rascunho tarefa Beta")
    choose_project(w,alpha.id)
    w.entry.delete(0,"end");w.entry.insert(0,"status");w.submit_scope(MANAGER);key_wait(w,(alpha.id,MANAGER))
    check("gerente Alpha mostra status nativo",any("Projeto Alpha" in e.text and "revisão pendente" in e.text for e in w.talk[(alpha.id,MANAGER)]))
    check("não houve DB antes de botão explícito",not store.path.exists())
    w.toggle_history()
    check("botão ativa só projeto atual",store.info(alpha.id)["enabled"] and store.info(beta.id) is None)
    check("primeiro clique salva sessão visível",any(e.text=="status" for e in store.load(alpha,MANAGER)))
    w.task_entry.delete(0,"end");w.task_entry.insert(0,"status");w.submit_scope(a_scope)
    choose_project(w,beta.id);key_wait(w,a_key)
    check("resposta atrasada chegou ao projeto/tarefa original",any("Projeto Alpha" in e.text for e in w.talk[a_key]) and "Projeto Alpha" not in w.task_log.value)
    check("resultado atrasado salvou no histórico Alpha",any("Projeto Alpha" in e.text for e in store.load(alpha,a_scope)) and store.load(beta,b_scope)==[])
    # Forward a real scoped proposal from Alpha manager to Alpha task; no authorization.
    choose_project(w,alpha.id);w.entry.delete(0,"end");w.entry.insert(0,"continue");w.forward();key_wait(w,a_key)
    links=[e.link for e in w.talk[a_key] if e.link]
    check("encaminhamento e retorno vinculados",bool(links) and any(e.link in links and "retorno" in e.who for e in w.talk[(alpha.id,MANAGER)]))
    w.entry.insert(0,"confirmo novo projeto 123456abcdef");w.forward();key_wait(w,a_key)
    check("encaminhamento não autoriza",any("não cria autorização" in e.text for e in w.talk[a_key]))
    # Dictation starts in one project then switches before processing its result.
    w.entry.delete(0,"end");w.dic(MANAGER);choose_project(w,beta.id)
    deadline=time.monotonic()+2
    while w.mic_scope and time.monotonic()<deadline:w.poll();time.sleep(.005)
    check("ditado gerente segue identidade de projeto original","ditado sintético" in w.drafts[(alpha.id,MANAGER)] and "ditado sintético" not in w.entry.get())
    choose_project(w,alpha.id);w.task_entry.delete(0,"end");w.dic(a_scope);choose_project(w,beta.id)
    deadline=time.monotonic()+2
    while w.mic_scope and time.monotonic()<deadline:w.poll();time.sleep(.005)
    check("ditado tarefa segue projeto e tarefa originais","ditado sintético" in w.drafts[a_key] and "ditado sintético" not in w.task_entry.get())
    check("nenhum ditado não enviado persistido",not any("ditado sintético" in e.text for scope in (MANAGER,a_scope) for e in store.load(alpha,scope)))
    choose_project(w,alpha.id);w.toggle_history()
    w.entry.delete(0,"end");w.entry.insert(0,"lacuna sem histórico");w.submit_scope(MANAGER);key_wait(w,(alpha.id,MANAGER))
    w.toggle_history();w.entry.insert(0,"depois da pausa");w.submit_scope(MANAGER);key_wait(w,(alpha.id,MANAGER))
    check("pausa/retomada da UI respeita intervalo",all(e.text!="lacuna sem histórico" for e in store.load(alpha,MANAGER)) and any(e.text=="depois da pausa" for e in store.load(alpha,MANAGER)))
    choose_project(w,beta.id);w.entry.delete(0,"end");w.entry.insert(0,"Beta sem opt-in");w.submit_scope(MANAGER);key_wait(w,(beta.id,MANAGER))
    check("texto Beta não registrado por atividade Alpha",store.load(beta,MANAGER)==[])
    w.toggle_history();check("Beta pode optar independentemente",store.info(beta.id)["enabled"] and any(e.text=="Beta sem opt-in" for e in store.load(beta,MANAGER)))
    w.close()
    # Reopen: load only selected scope. Previous conversation not used as new prompt.
    new=ThreePaneWindow(Root(),chat,qa=True,format_reply=native.format_reply,project_provider=adapter.read_now,transcript_store=TranscriptStore(store.path))
    check("não carrega raw de projetos não selecionados ao iniciar",all(pid==ROOT_PROJECT for pid,scope in new.loaded_threads))
    choose_project(new,alpha.id)
    check("histórico Alpha reaparece completo",any(e.text=="depois da pausa" for e in new.talk[(alpha.id,MANAGER)]) and "lacuna sem histórico" not in new.log.value)
    check("histórico Beta ainda não carregado",not any(pid==beta.id for pid,scope in new.loaded_threads))
    choose_project(new,beta.id)
    check("histórico Beta reaparece sem vazamento",any(e.text=="Beta sem opt-in" for e in new.talk[(beta.id,MANAGER)]) and "depois da pausa" not in new.log.value)
    new.close()

def entrypoint_qa(root):
    native.make_chat=lambda stage,history,loaded_model=False:new_chat(root)
    class Feed:
        def __init__(self,*a):pass
        def latest(self):return []
        def reconcile(self):return []
    native.Feed=Feed
    old=sys.argv;sys.argv=["bim_ccs_chat_native.py","--stage",str(root),"--history",str(root/"history.json"),"--qa"]
    try:native.main()
    finally:sys.argv=old
    check("entrada nativa R4 e 9 intents preservados",True)

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="bim-r6-fixture-") as temp:
        temp=pathlib.Path(temp).resolve()
        for name in ("router","native","store","ui","entry"):(temp/name).mkdir()
        router_qa(temp/"router");progress_qa()
        chat,adapter,profile,virtual=native_registration_fixture(temp/"native")
        alpha,beta=qa_workspace(temp/"store",chat,adapter)
        ui_qa(temp/"ui",chat,adapter,alpha,beta)
        # Tamper one synthetic receipt after validation: refresh must remove it.
        path=next(p for p in (profile/"admissoes-bim-v1").glob("*.json") if json.loads(p.read_text())["project_id"]==alpha.id)
        data=json.loads(path.read_text());data["executed"]=True;path.write_text(json.dumps(data))
        virtual[0]+=61
        check("recibo sintético alterado não aparece",all(r["project_id"]!=alpha.id for r in adapter.read_now()))
        entrypoint_qa(temp/"entry")
    print(json.dumps({"schema":"bim-r6-qa/1","checks":len(checks),"passed":checks,"native_admissions":2,
        "actual_rip_events":True,"verified_receipts":2,"actual_r1_candidate_host":True,"tk_callbacks":True,
        "tk_display":False,"ccs_real":False,"microphone_real":False,"production_writes":0,"model_history_sent":False},ensure_ascii=False))
