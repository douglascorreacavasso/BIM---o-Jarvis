"""Run with original R4 host first on PYTHONPATH, optional R1 module only for imports."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,time,hashlib
import bim_ccs_chat_host as host
from test_bim_workspace_r6 import checks,check,router_qa,progress_qa,install_fake_tk,entrypoint_qa,new_chat
from bim_ccs_workspace import ProjectCatalog,TranscriptStore,WorkspaceRouter,ROOT_PROJECT
from bim_ccs_threads import ConversationRouter,ThreadJournal

with TemporaryDirectory(prefix="bim-r6-r4-fallback-") as td:
    p=Path(td).resolve()
    for name in ("router","entry","companion"):(p/name).mkdir()
    router_qa(p/"router");progress_qa()
    install_fake_tk();entrypoint_qa(p/"entry")
    sha=hashlib.sha256(Path(host.__file__).read_bytes()).hexdigest()
    check("host R4 local exato sem hook R1",sha=="8ffe2015ffd19002e0e080d1d13e770da004f6bd0a4dff9810d53091da9983ed")
    chat=new_chat(p/"companion");chat.source.stage=p/"companion"
    status={"schema":"bim-companion/1","updated":time.time(),"job_registry":[
      {"id":"alpha-development","title":"Alpha Companion","phase":"working","detail":"em avaliação"},
      {"id":"beta-development","title":"Beta Companion","phase":"held","detail":"aguarda prova"}]}
    f=chat.source.stage/"companion-status.json";f.write_text(json.dumps(status))
    store=TranscriptStore(p/"unused.sqlite3")
    router=ConversationRouter(chat,ThreadJournal(p/"meta.json"))
    catalogue=ProjectCatalog(chat,router,store)
    projects=catalogue.refresh()
    check("dois projetos de desenvolvimento vindos do companion",set(projects)=={ROOT_PROJECT,"alpha-development","beta-development"})
    check("nenhuma admissão inferida de companion",all(projects[k].origin=="bim-companion" for k in ("alpha-development","beta-development")))
    ws=WorkspaceRouter(router,catalogue);check("status consulta fonte observada","em avaliação" in ws.turn(("alpha-development","alpha-development"),"status")["message"])
    check("sem arquivo de histórico por mera leitura",not store.path.exists())
    # Explicit fixture typed registration links same task id; do not duplicate by display title.
    catalogue.provider=lambda:[{"project_id":"rip-alpha","label":"Alpha Companion","receipt_id":"receipt-alpha",
        "registered_in_rip":True,"receipt_verified":True,"state":"pending_review","tasks":[{"id":"alpha-development","label":"Revisão Alpha","state":"pending_review","detail":"registro fixture"}]}]
    matched=catalogue.refresh()
    check("dedup pelo id de tarefa preserva projeto anterior", "alpha-development" in catalogue.current and "rip-alpha" not in matched and "ID nativo rip-alpha" in catalogue.current["alpha-development"].tasks[0].evidence and len(matched)==3)
    status["updated"]-=300;f.write_text(json.dumps(status));catalogue.provider=None
    catalogue.refresh()
    check("companion stale não autoriza tarefa",ws.turn(("beta-development","beta-development"),"status")["intent"]=="blocked")
print(json.dumps({"schema":"bim-r6-r4-fallback-qa/1","checks":len(checks),"passed":checks,
                  "host_sha256":sha,"actual_host_r4":True,"tk_display":False,"production_writes":0},ensure_ascii=False))
