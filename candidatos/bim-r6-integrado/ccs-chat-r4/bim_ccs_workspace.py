"""Project/task identities, opt-in local history and scoped routing for BIM R6.

No source-directory scan, old raw histories, hidden logging, inferred admission,
or use of saved raw conversation text as model/CCS context.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os, re, sqlite3, time, uuid, threading, math
from datetime import datetime
from bim_ccs_chat_host import read_local, fresh, task_state_label
from bim_ccs_conversation import normalize, UNSAFE
from bim_ccs_threads import MANAGER

ROOT_PROJECT="bim-supervisor"
ID_RE=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
MAX_DB=64*1024*1024
SECRET_RX=re.compile(r"(?:\b(?:senha|password|secret|api[_ -]?key|access[_ -]?token|token|cookie|credencial)\b\s*[:=]\s*\S+|\b(?:sk-[a-zA-Z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9_]{12,})\b|https?://[^/\s:@]+:[^/\s@]+@)",re.I)
PHASE_PT={"pending_review":"revisão pendente","needs_source_revision":"aguarda revisão da fonte",
    "criteria_required":"aguarda critérios","provider_unavailable":"provedor indisponível",
    "ready":"pronto para avaliação","unknown":"sem confirmação"}
def phase_pt(value):
    value=clean(value,48) or "unknown"
    return PHASE_PT.get(value,value)

def ident(value):return isinstance(value,str) and ID_RE.fullmatch(value) is not None
def clean_label(value):return " ".join(clean(value,240).split())[:120]

def clean(value, limit=120):
    if not isinstance(value,str):return ""
    return "".join(c for c in value if c in "\n\t" or ord(c)>=32).strip()[:limit]

@dataclass(frozen=True)
class ProjectTask:
    id:str
    label:str
    phase:str
    detail:str
    evidence:str="observed"
@dataclass(frozen=True)
class Project:
    id:str
    label:str
    origin:str
    phase:str
    tasks:tuple
    fresh:bool=True
@dataclass(frozen=True)
class Event:
    id:str
    at:float
    who:str
    text:str
    intent:str|None
    link:str|None=None
    @classmethod
    def create(cls,who,text,intent=None,link=None):
        return cls(uuid.uuid4().hex,time.time(),who,text,intent,link)

def valid_event(e):
    return (isinstance(e,Event) and re.fullmatch(r"[a-f0-9]{32}",e.id) and type(e.at) in (float,int)
       and math.isfinite(e.at) and 0<=e.at<=4102444800 and isinstance(e.who,str) and 0<len(e.who)<=120
       and isinstance(e.text,str) and len(e.text)<=100000 and (e.intent is None or isinstance(e.intent,str) and len(e.intent)<=80)
       and (e.link is None or isinstance(e.link,str) and re.fullmatch(r"[a-f0-9]{32}",e.link)))

class TranscriptStore:
    """One database; no creation until explicit opt-in. Historical messages are
    never provided to the model. Paused intervals are not silently backfilled.
    """
    VERSION=1
    def __init__(self,path):
        self.path=Path(path);self.lock=threading.RLock()
    def _exists(self):
        if self.path.is_symlink():raise ValueError("histórico simbólico não autorizado")
        if not self.path.exists():return False
        st=self.path.stat()
        if not self.path.is_file() or getattr(st,"st_file_attributes",0)&0x400:
            raise ValueError("histórico inválido")
        return True
    def _open(self,write=False,create=False):
        exists=self._exists()
        if not exists and not create:return None
        if create and not exists:
            # Existing R4 data directory only; no additional project folders.
            if not self.path.parent.is_dir() or self.path.parent.is_symlink():
                raise ValueError("diretório de histórico R4 não disponível")
            with self.path.open("xb"):pass
            if os.name!="nt":self.path.chmod(0o600)
            conn=sqlite3.connect(str(self.path),timeout=2)
            try:
                conn.executescript("""
                    PRAGMA journal_mode=DELETE;
                    PRAGMA foreign_keys=ON;
                    CREATE TABLE IF NOT EXISTS meta(version INTEGER NOT NULL CHECK(version=1));
                    CREATE TABLE IF NOT EXISTS project(id TEXT PRIMARY KEY,label TEXT NOT NULL,origin TEXT NOT NULL,
                      enabled INTEGER NOT NULL CHECK(enabled IN(0,1)),updated REAL NOT NULL);
                    CREATE TABLE IF NOT EXISTS scope(project TEXT NOT NULL,id TEXT NOT NULL,label TEXT NOT NULL,
                      PRIMARY KEY(project,id),FOREIGN KEY(project) REFERENCES project(id));
                    CREATE TABLE IF NOT EXISTS event(seq INTEGER PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,
                      project TEXT NOT NULL,scope TEXT NOT NULL,at REAL NOT NULL,who TEXT NOT NULL,
                      text TEXT NOT NULL,intent TEXT,link TEXT,
                      FOREIGN KEY(project,scope) REFERENCES scope(project,id));
                    CREATE INDEX IF NOT EXISTS chronology ON event(project,scope,seq);
                    INSERT INTO meta(version) SELECT 1 WHERE NOT EXISTS(SELECT 1 FROM meta);
                """)
            except Exception:
                conn.close()
                raise
        else:
            # Open a resolved file URI; ro mode cannot create DB or repair corruption.
            mode="rw" if write else "ro"
            conn=sqlite3.connect(self.path.resolve().as_uri()+"?mode="+mode,uri=True,timeout=2)
        try:
            conn.execute("PRAGMA trusted_schema=OFF")
            conn.execute("PRAGMA foreign_keys=ON")
            if not write:conn.execute("PRAGMA query_only=ON")
            names=conn.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_autoindex_%'").fetchall()
            expected={("table","meta"),("table","project"),("table","scope"),("table","event"),("index","chronology")}
            if set(names)!=expected:raise ValueError("estrutura de histórico divergente")
            columns={"meta":["version"],"project":["id","label","origin","enabled","updated"],"scope":["project","id","label"],
                     "event":["seq","event_id","project","scope","at","who","text","intent","link"]}
            for name,expected_columns in columns.items():
                if [r[1] for r in conn.execute(f"PRAGMA table_info({name})")]!=expected_columns:
                    raise ValueError("colunas de histórico divergentes")
            if conn.execute("SELECT version FROM meta").fetchall()!=[(self.VERSION,)] :
                raise ValueError("versão de histórico incompatível")
            return conn
        except Exception:
            conn.close();raise
    @staticmethod
    def _project_valid(project):
        return (isinstance(project,Project) and ident(project.id) and ident(project.origin)
         and isinstance(project.label,str) and 0<len(project.label)<=120
         and len(project.tasks)<=100 and len({t.id for t in project.tasks})==len(project.tasks)
         and all(isinstance(t,ProjectTask) and ident(t.id) and t.id!=MANAGER and 0<len(t.label)<=120 for t in project.tasks))
    def info(self,pid):
        if not ident(pid):raise ValueError("id")
        with self.lock:
            conn=self._open()
            if not conn:return None
            try:
                row=conn.execute("SELECT enabled,origin FROM project WHERE id=?",(pid,)).fetchone()
                return {"enabled":bool(row[0]),"origin":row[1]} if row else None
            finally:conn.close()
    def saved_projects(self):
        """Only project/scope names explicitly persisted, never another transcript."""
        with self.lock:
            conn=self._open()
            if not conn:return []
            try:
                out=[]
                for pid,label,origin in conn.execute("SELECT id,label,origin FROM project ORDER BY updated DESC"):
                    if not (ident(pid) and ident(origin) and clean_label(label)==label):continue
                    tasks=tuple(ProjectTask(tid,tl,"unknown","Fonte atual indisponível; histórico local.","saved")
                        for tid,tl in conn.execute("SELECT id,label FROM scope WHERE project=? AND id<>?",(pid,MANAGER))
                        if ident(tid) and clean_label(tl)==tl)
                    out.append(Project(pid,label,origin,"unknown",tasks,False))
                return out
            finally:conn.close()
    @staticmethod
    def _add(conn,pid,scope,event):
        if not valid_event(event):raise ValueError("mensagem inválida ou excede limite local")
        body="[Conteúdo sensível omitido do histórico local]" if SECRET_RX.search(event.text) else event.text
        expected=(pid,scope,event.at,event.who,body,event.intent,event.link)
        prior=conn.execute("SELECT project,scope,at,who,text,intent,link FROM event WHERE event_id=?",(event.id,)).fetchone()
        if prior:
            if prior!=expected:raise ValueError("identidade de mensagem divergente")
            return
        conn.execute("INSERT INTO event(event_id,project,scope,at,who,text,intent,link) VALUES(?,?,?,?,?,?,?,?)",
                     (event.id,*expected))
        if conn.execute("PRAGMA page_count").fetchone()[0]*conn.execute("PRAGMA page_size").fetchone()[0]>MAX_DB:
            raise ValueError("limite do histórico local; preservado sem excluir mensagens")
    def set_enabled(self,project,enabled,session=None):
        if not self._project_valid(project) or type(enabled)!=bool:raise ValueError("projeto inválido")
        if enabled and not project.fresh:raise ValueError("fonte atual indisponível para habilitar histórico")
        with self.lock:
            conn=self._open(write=True,create=enabled)
            if not conn:return
            try:
                with conn:
                    prior=conn.execute("SELECT origin,enabled FROM project WHERE id=?",(project.id,)).fetchone()
                    if prior and prior[0]!=project.origin:raise ValueError("origem do projeto divergiu")
                    if not enabled and not prior:return
                    conn.execute("INSERT INTO project VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET label=excluded.label,enabled=excluded.enabled,updated=excluded.updated",
                                 (project.id,project.label,project.origin,int(enabled),time.time()))
                    for scope,label in [(MANAGER,"Gerente")]+[(t.id,t.label) for t in project.tasks]:
                        conn.execute("INSERT INTO scope VALUES(?,?,?) ON CONFLICT(project,id) DO UPDATE SET label=excluded.label",(project.id,scope,label))
                    # First explicit enable may save this visible session. Resuming never backfills a paused interval.
                    if enabled and prior is None and session:
                        allowed={MANAGER,*(t.id for t in project.tasks)}
                        for scope,events in session.items():
                            if scope not in allowed:raise ValueError("mensagem de outro escopo")
                            for event in events:self._add(conn,project.id,scope,event)
            finally:conn.close()
    def append_if_enabled(self,project,scope,event):
        if not self._project_valid(project) or not ident(scope):raise ValueError("escopo inválido")
        with self.lock:
            conn=self._open(write=True)
            if not conn:return False
            try:
                with conn:
                    row=conn.execute("SELECT origin,enabled FROM project WHERE id=?",(project.id,)).fetchone()
                    if not row or not row[1]:return False
                    if row[0]!=project.origin:raise ValueError("origem do projeto divergiu")
                    if scope!=MANAGER and scope not in {t.id for t in project.tasks}:
                        # A delayed response may use an already verified stored scope.
                        existing=conn.execute("SELECT 1 FROM scope WHERE project=? AND id=?",(project.id,scope)).fetchone()
                        if not existing:raise ValueError("escopo não registrado")
                    label=next((t.label for t in project.tasks if t.id==scope),"Gerente" if scope==MANAGER else None)
                    if label:
                        conn.execute("INSERT OR IGNORE INTO scope VALUES(?,?,?)",(project.id,scope,label))
                    self._add(conn,project.id,scope,event)
                    return True
            finally:conn.close()
    def load(self,project,scope):
        """Only the selected, bound project/task; no bulk read of raw transcripts."""
        if not self._project_valid(project) or not ident(scope):raise ValueError("escopo inválido")
        with self.lock:
            conn=self._open()
            if not conn:return []
            try:
                row=conn.execute("SELECT origin FROM project WHERE id=?",(project.id,)).fetchone()
                if not row:return []
                if row[0]!=project.origin:raise ValueError("origem do projeto divergiu")
                rows=[Event(*x) for x in conn.execute("SELECT event_id,at,who,text,intent,link FROM event WHERE project=? AND scope=? ORDER BY seq",(project.id,scope))]
                if not all(valid_event(r) for r in rows):raise ValueError("mensagem de histórico inválida")
                return rows
            finally:conn.close()

def companion_projects(manager,now=time.time):
    """One fixed, recent, real companion job registry; no receipt or admission inferred."""
    stage=getattr(manager.source,"stage",None)
    if not stage:return []
    record=read_local(Path(stage)/"companion-status.json")
    if not fresh(record,now(),100) or record.get("schema")!="bim-companion/1":return []
    out=[]
    rows=record.get("job_registry")
    if not isinstance(rows,list):return out
    for j in rows[:100]:
        if not isinstance(j,dict):continue
        jid=j.get("id");title=clean_label(j.get("title"));phase=phase_pt(j.get("phase"))
        if not ident(jid) or not jid.endswith("-development") or not title:continue
        task=ProjectTask(jid,title,phase,clean(j.get("detail"),1800),"BIM companion")
        out.append(Project(jid,title,"bim-companion",phase,(task,),True))
    return out

def typed_projects(rows):
    """Adapter for the reviewed native RIP/BIM public listing. Only verified
    registration receipts, no executable paths or contents.
    """
    out=[]
    if not isinstance(rows,(list,tuple)):return out
    for item in rows[:128]:
        if not isinstance(item,dict) or item.get("registered_in_rip") is not True or item.get("receipt_verified") is not True:continue
        pid=item.get("project_id");label=clean_label(item.get("label"));receipt=item.get("receipt_id")
        if not ident(pid) or pid==ROOT_PROJECT or not label or not ident(receipt):continue
        tasks=[]
        raw_tasks=item.get("tasks")
        if not isinstance(raw_tasks,(list,tuple)):continue
        for t in raw_tasks[:100]:
            if not isinstance(t,dict) or not ident(t.get("id")) or t["id"]==MANAGER or not clean_label(t.get("label")):continue
            tasks.append(ProjectTask(t["id"],clean_label(t["label"]),phase_pt(t.get("state")),
                clean(t.get("detail"),1800),"Recibo RIP "+receipt))
        if not tasks or len({t.id for t in tasks})!=len(tasks):continue
        out.append(Project(pid,label,"rip-native",phase_pt(item.get("state")),tuple(tasks),True))
    return out

NATIVE_PHASES={
 "registered_no_objective":"cadastro nativo, sem pedido aberto","no_open_native_objective":"sem pedido nativo aberto",
 "objectives_not_selected":"pedido existente não selecionado","prepared":"pedido preparado",
 "handoff_awaiting_native_ack":"aguarda confirmação nativa","native_planning":"planejamento registrado",
 "native_clarification_required":"aguarda esclarecimento","native_planned":"plano nativo registrado",
 "native_executing":"fase de execução registrada, sem prova de execução","native_execution_uncertain":"execução incerta, não repetir",
 "native_verification_ready":"aguarda verificação","native_verifying":"verificação registrada",
 "native_verification_uncertain":"verificação incerta, não repetir"
}
NATIVE_ACTIONS={
 "reconcile_native_receipt_no_replay":"Conciliar recibo nativo sem repetir o pedido.",
 "resolve_native_clarification":"Responder esclarecimento no fluxo nativo.",
 "select_existing_native_request_requires_authority":"Selecionar pedido existente somente com autorização nativa.",
 "request_native_planning_authority":"Obter autorização nativa específica de planejamento.",
 "review_native_plan_and_specific_authority":"Revisar plano e autorização específica.",
 "inspect_native_contract_and_proofs":"Consultar contrato e provas nativas existentes.",
 "read_native_candidate_comparison_and_independent_pending_proofs":"Consultar comparação e provas independentes pendentes do candidato.",
 "reconcile_native_identity_read_only":"Conciliar identidade/recibos em leitura.",
 "clarification_or_provider_missing":"Esclarecer contrato ou capacidade nativa ausente."
}
NATIVE_ROUTES={"improve":"Melhoria","adjust":"Ajuste","study":"Estudo","clone":"Clonagem","create":"Criação","review":"Revisão","diagnose":"Diagnóstico","inspect":"Inspeção"}
NATIVE_ID=re.compile(r"local-[a-f0-9]{64}\Z")
NATIVE_HASH=re.compile(r"[a-f0-9]{64}\Z")
def _valid_native_time(x,now):
    try:return x is None or (type(x) in (float,int) and math.isfinite(x) and 0<=x<=now+5 and x<=4102444800)
    except (OverflowError,ValueError):return False
def _native_time(x):
    return "não comprovada" if x is None else datetime.fromtimestamp(x).strftime("%d/%m/%Y %H:%M:%S")
def _native_id(x):
    return ident(x) and not SECRET_RX.search(x)
def typed_managed_projects(rows,now=time.time):
    """Only consume already revalidated R11 ProjectContext read-only projection.
    No renderer intent, text from objectives, filesystem paths, native dispatch or authority.
    """
    out=[];seen=set();conflict=set()
    if not isinstance(rows,(tuple,list)) or len(rows)>128:return out
    t=now()
    for r in rows:
        try:
            if not isinstance(r,dict) or r.get("managedReadOnly") is not True or r.get("authority")!="none_currently_verified" or r.get("executionConfirmed") is not False or r.get("objectiveComplete") is not False or r.get("receiptPending") is not True:continue
            pid=r.get("nativeProjectId");jid=r.get("id")
            if not isinstance(pid,str) or not NATIVE_ID.fullmatch(pid) or jid!="rip-"+pid[6:38]+"-development":continue
            if pid in seen:conflict.add(pid);continue
            seen.add(pid)
            label=r.get("label")
            if not isinstance(label,str) or not re.fullmatch(r"[\w -]{1,64}",label) or SECRET_RX.search(label):continue
            observed=r.get("observedAt")
            if observed is None or not _valid_native_time(observed,t) or t-observed>400:continue
            reg=r.get("registrationDigest");dialogue=r.get("nativeDialogueSha")
            if not isinstance(reg,str) or not NATIVE_HASH.fullmatch(reg) or (dialogue is not None and (not isinstance(dialogue,str) or not NATIVE_HASH.fullmatch(dialogue))):continue
            ids=r.get("requestIds");native_tasks=r.get("nativeTasks");total=r.get("nativeReceiptCount");phase=r.get("phase");next0=r.get("nativeNext")
            if not isinstance(ids,list) or len(ids)>100 or not all(_native_id(x) and x!=MANAGER for x in ids) or len(set(ids))!=len(ids) or not isinstance(native_tasks,list) or len(native_tasks)!=len(ids) or type(total) is not int or not 0<=total<=100000 or phase not in NATIVE_PHASES or next0 not in NATIVE_ACTIONS:continue
            if r.get("legacyProjectId") is not None or r.get("companionJobId") is not None or r.get("verifiedAliases",[])!=[]:continue # This contract has no verified alias proof.
            detail0="Registro nativo verificado (SHA do evento): "+reg
            observed_line="Última observação nativa: "+_native_time(observed)
            if ids and dialogue is None:continue
            tasks=[];counts=0
            for task in native_tasks:
                if not isinstance(task,dict) or task.get("id") not in ids or task.get("authority")!="none_currently_verified" or task.get("executed") is not False or task.get("objectiveComplete") is not False:raise ValueError("native task")
                tid=task["id"];p=task.get("phase");route=task.get("route");receipts=task.get("receiptCount");last=task.get("lastEvidenceAt");attempt=task.get("lastAttemptAt");next1=task.get("nextAction")
                if p not in NATIVE_PHASES or not isinstance(route,str) or not re.fullmatch(r"[a-z_]{1,40}",route) or type(receipts) is not int or not 0<=receipts<=100000 or not _valid_native_time(last,t) or not _valid_native_time(attempt,t) or next1 not in NATIVE_ACTIONS:raise ValueError("native evidence")
                receipt_id=task.get("lastReceiptId");receipt_state=task.get("lastReceiptState")
                if receipt_id is not None and not _native_id(receipt_id):raise ValueError("receipt")
                if receipt_state is not None and (not isinstance(receipt_state,str) or not re.fullmatch(r"[a-z_]{1,64}",receipt_state)):raise ValueError("receipt state")
                if receipts==0 and (receipt_id is not None or last is not None or attempt is not None):raise ValueError("receipt absence")
                counts+=receipts
                route_label=NATIVE_ROUTES.get(route,"Pedido nativo")
                receipt="Recibos registrados: "+str(receipts)+(f" · último ID {receipt_id}" if receipt_id else " · ID de aceite final não comprovado")+(f" · estado {receipt_state}" if receipt_state else "")
                detail="; ".join(["Ação nativa registrada: "+route_label+" · "+NATIVE_PHASES[p],
                    "Pendência: "+NATIVE_ACTIONS[next1],receipt,"Última evidência nativa: "+_native_time(last),"Última tentativa nativa: "+_native_time(attempt),observed_line,
                    "Próximo passo do pedido: "+NATIVE_ACTIONS[next1],"Pendência observada do projeto: "+NATIVE_ACTIONS[next0],"Execução e conclusão não comprovadas; sem autorização criada nesta conversa.","Pedido nativo ID: "+tid,detail0])
                tasks.append(ProjectTask(tid,route_label+" · "+tid[:10],NATIVE_PHASES[p],detail,("Recibo RIP "+receipt_id if receipt_id else "Registro nativo · "+reg[:12])))
            if [x.id for x in tasks]!=ids or counts!=total:continue
            if not tasks:
                if total!=0:continue
                detail="; ".join(["Ação nativa registrada: cadastro do projeto (não é execução)", "Pendência: nenhum pedido nativo aberto comprovado",
                    detail0,"Última tentativa nativa: não comprovada",observed_line,"Próximo passo: "+NATIVE_ACTIONS[next0],"Sem recibo de execução, autorização ou conclusão."])
                tasks=[ProjectTask("registration-observation", "Registro do projeto",NATIVE_PHASES[phase],detail,"Registro nativo · "+reg[:12])]
            out.append(Project(pid,label,"rip-native",NATIVE_PHASES[phase],tuple(tasks),True))
        except (ValueError,TypeError,KeyError,OverflowError,OSError):continue
    return [x for x in out if x.id not in conflict]

class ProjectCatalog:
    def __init__(self,manager,root_router,store,provider=None,managed_provider=None):
        self.manager=manager;self.root_router=root_router;self.store=store;self.provider=provider;self.managed_provider=managed_provider
        self.last={};self.current={}
    def refresh(self):
        raw=self.root_router.current_tasks()
        root_tasks=tuple(ProjectTask(k,t.label,task_state_label(t),t.detail,"supervisor R4") for k,t in raw.items())
        root=Project(ROOT_PROJECT,"BIM · Supervisão","bim-r4","observado" if raw else "unknown",root_tasks,bool(raw))
        records=[root]+companion_projects(self.manager)
        try:saved=self.store.saved_projects()
        except (OSError,ValueError,sqlite3.Error):saved=[]
        aliases=set();native_aliases={}
        if self.provider:
            try:
                native=typed_projects(self.provider())
                previous={p.id:p for p in saved}
                previous.update(self.last)
                # Binding is only through the native receipt's exact request/task ID.
                # Preserve the project identity already in use, rather than showing
                # a second active row or moving conversations by similar labels.
                companions={p.id:p for p in (*saved,*self.last.values(),*records) if p.origin=="bim-companion"}
                hits={p.id:[t.id for t in p.tasks if t.id in companions] for p in native}
                multiplicity={}
                for values in hits.values():
                    for k in values:multiplicity[k]=multiplicity.get(k,0)+1
                merged=[]
                for p in native:
                    match=hits[p.id]
                    if len(match)>1 or any(multiplicity[k]>1 for k in match):
                        continue  # native linkage ambiguous; hold instead of merging
                    if len(match)==1:
                        cid=match[0];comp=companions[cid]
                        aliases.add(cid)
                        if p.id in previous and cid not in previous:
                            merged.append(p);continue
                        aliases.add(p.id)
                        tasks=tuple(ProjectTask(t.id,t.label,t.phase,t.detail,t.evidence+" · ID nativo "+p.id) for t in p.tasks)
                        native_aliases[p.id]=(cid,comp.origin)
                        merged.append(Project(cid,p.label,comp.origin,p.phase,tasks,True))
                    else:merged.append(p)
                records=[p for p in records if p.id not in aliases]+merged
            except (OSError,ValueError,TypeError,RuntimeError):pass
        # R11 authoritative registration/cursor projection supersedes an intake-only snapshot
        # solely by exact native project ID. Preserve all distinct legacy/clean or other IDs.
        if self.managed_provider:
            try:
                managed=typed_managed_projects(self.managed_provider())
                preferred=[];covered=set()
                for item in managed:
                    if item.id in native_aliases:
                        cid,origin=native_aliases[item.id];covered.add((cid,origin))
                        tasks=tuple(ProjectTask(t.id,t.label,t.phase,t.detail,t.evidence+" · ID nativo "+item.id) for t in item.tasks)
                        preferred.append(Project(cid,item.label,origin,item.phase,tasks,True))
                    else:covered.add((item.id,"rip-native"));preferred.append(item)
                records=[p for p in records if (p.id,p.origin) not in covered]+preferred
            except (OSError,ValueError,TypeError,RuntimeError):pass
        result={}
        conflicts=set()
        for p in records:
            # Duplicate IDs from different origins are held, not merged by display label.
            if p.id in result and p!=result[p.id]:conflicts.add(p.id)
            else:result[p.id]=p
        for k in conflicts:result.pop(k,None)
        self.current=result.copy()
        for p in saved:
            if p.id in result and result[p.id].origin!=p.origin:
                result[p.id]=p;self.current.pop(p.id,None)
            elif p.id not in result:result[p.id]=p
            else:
                live=result[p.id];known={t.id for t in live.tasks}
                result[p.id]=Project(live.id,live.label,live.origin,live.phase,
                    live.tasks+tuple(t for t in p.tasks if t.id not in known),live.fresh)
        # Session-only project identities lost from source remain visible but read-only.
        for pid,p in self.last.items():
            if pid not in result and pid not in aliases:
                result[pid]=Project(pid,p.label,p.origin,"unknown",tuple(ProjectTask(x.id,x.label,"unknown","Fonte atual indisponível.",x.evidence) for x in p.tasks),False)
        self.last=result
        return result

class WorkspaceRouter:
    def __init__(self,root_router,catalog):self.root=root_router;self.catalog=catalog
    @staticmethod
    def reply(intent,message):return {"intent":intent,"message":message,"source":"BIM · projeto","activity":None}
    def turn(self,key,text,origin="user"):
        pid,scope=key
        project=self.catalog.current.get(pid)
        if pid==ROOT_PROJECT and scope==MANAGER and pid in self.catalog.current:
            return self.root.turn(scope,text,origin)
        if not project or not project.fresh:return self.reply("blocked","Fonte atual do projeto indisponível; somente histórico local.")
        if scope!=MANAGER and scope not in {t.id for t in project.tasks}:
            return self.reply("blocked","Tarefa não pertence a este projeto.")
        if not isinstance(text,str) or not text.strip() or len(text)>500:return self.reply("blocked","Escreva uma solicitação curta.")
        if pid==ROOT_PROJECT:return self.root.turn(scope,text,origin)
        n=normalize(text)
        # Other project names are never routed as if they belong to selected project.
        own=normalize(project.label)
        cross=re.sub(r"\b"+re.escape(own)+r"\b"," ",n) if own else n
        for other in self.catalog.current.values():
            if other.id!=pid:
                label=normalize(other.label)
                if label and re.search(r"\b"+re.escape(label)+r"\b",cross):
                    return self.reply("blocked","Selecione o projeto correspondente no painel esquerdo.")
        if UNSAFE.search(n) or re.search(r"\b(?:confirm\w*|autoriz\w*|liber\w*)\b",n):
            return self.reply("blocked","A conversa não cria autorização. Use a operação nativa explicitamente autorizada.")
        if scope==MANAGER and origin!="user":return self.reply("blocked","O encaminhamento não aciona automaticamente o gerente.")
        rows=project.tasks if scope==MANAGER else tuple(t for t in project.tasks if t.id==scope)
        if re.search(r"\b(?:historico|conversas anteriores|mensagens anteriores)\b",n):
            return self.reply("history","O histórico desta conversa está no painel. O armazenamento integral é local e opcional por projeto; não misturo mensagens de outros escopos.")
        if re.search(r"\b(?:status|progresso|como|andamento|situacao|aguarda\w*|parad\w*|falta|estado|tarefas|atividades|recibo|dificuldade\w*|bloqueio\w*|penden\w*|resultado\w*|revisao|por que|proximo passo)\b",n):
            if rows and all(t.detail.startswith("Ação nativa registrada:") for t in rows):
                parts=["# "+project.label,"- Estado: "+project.phase]
                for task in rows:
                    parts.append("## "+task.label)
                    fields=task.detail.split("; ")
                    # Full registration digest remains in task details; chat stays readable.
                    parts.extend("- "+f for f in fields if not f.startswith("Registro nativo verificado (SHA do evento):"))
                    parts.append("- Comprovante: "+task.evidence)
                parts.append("Nenhuma execução inferida.")
                return self.reply("status","\n".join(parts))
            return self.reply("status",project.label+" · "+project.phase+"\n"+"\n".join(f"{t.label}: {t.phase}. {t.detail} ({t.evidence})" for t in rows)+"\nNenhuma execução inferida.")
        if re.search(r"\b(?:continue|continuar|retome|retomar|avalie|avaliar|melhore|melhorar|ajust\w*|crie|inicie|corrij\w*)\b",n):
            return self.reply("proposal","Pedido consultivo recebido no escopo "+project.label+". Para executar, é necessário um contrato nativo verificável e autorizado. Nenhum disparo foi realizado.")
        return self.reply("clarification","Esta é a conversa de "+project.label+". Posso consultar o estado e encaminhar um pedido para avaliação; uma operação real exige capacidade nativa.")
