"""BIM chat event feed: read existing supervisor and durable proactivity receipts.
Reconcile on open, dedup transitions, persistent baseline; no new scheduler.
Only fixed, sanitized local event messages. Never infer objective completion.
"""
import json,math,os,time,hashlib
from pathlib import Path
from bim_ccs_chat_host import read_local,fresh,positive

SCHEMA="bim-chat-event-feed/1"
LIMIT=1024*1024
def token(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def safe_counts(s):
    m=s.get("mining") or {};t=s.get("motriz") or {}
    rows=m.get("directory_progress") or []
    dirs={r[0]:r[1] for r in rows if isinstance(r,list) and len(r)==2 and r[0] in ("complete","pending","protected_hold") and positive(r[1])}
    q=t.get("queue_counts") or {}
    return {"pending":dirs.get("pending"),"protected":dirs.get("protected_hold"),"done":dirs.get("complete"),
            "mining_state":m.get("worker_state"),"m_completed":t.get("completed_count"),
            "published":q.get("publicado"),"campaign_remaining":(t.get("campaign") or {}).get("remaining")}
def valid_cycles(path):
    """Read bounded tail of existing journal; no arbitrary file access."""
    try:
        if path.is_symlink() or getattr(path.stat(),"st_file_attributes",0)&0x400:return []
        size=path.stat().st_size
        with path.open("rb") as f:
            if size>LIMIT:
                f.seek(size-LIMIT); f.readline()
            raw=f.read(LIMIT)
    except OSError:return []
    out=[]
    for line in raw.splitlines()[-2000:]:
        try:x=json.loads(line)
        except (ValueError,UnicodeError):continue
        if (isinstance(x,dict) and x.get("schema")=="bim-proactivity-cycle/1" and
            type(x.get("at")) in (int,float) and math.isfinite(x["at"]) and x.get("source_changes")==0 and x.get("native_actions")==0):
            out.append(x)
    return sorted(out,key=lambda x:x["at"])

class Feed:
    def __init__(self,stage,path,now=time.time):self.stage=Path(stage);self.path=Path(path);self.now=now
    def load(self):
        try:d=read_local(self.path,LIMIT)
        except OSError:d=None
        if not isinstance(d,dict) or d.get("schema")!=SCHEMA or not isinstance(d.get("events"),list) or not isinstance(d.get("seen"),list):return None
        return d
    def save(self,d):
        self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_suffix(".tmp")
        d["seen"]=d["seen"][-400:];d["events"]=d["events"][-60:]
        tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
        os.replace(tmp,self.path)
    def reconcile(self):
        now=self.now();s=read_local(self.stage/"status.json");d=self.load()
        cycles=valid_cycles(self.stage/"proactivity-cycle.jsonl")
        valid=fresh(s,now) and s.get("schema")=="bim-motriz-supervisor/1"
        notices=s.get("notices",[]) if valid else []
        counts=safe_counts(s) if valid else {}
        current_notice_ids=[n.get("id") for n in notices if isinstance(n,dict) and isinstance(n.get("id"),str) and len(n["id"])<128]
        if d is None:
            # Baseline current state, no retroactive flood on first installation.
            last=cycles[-1] if cycles else {}
            d={"schema":SCHEMA,"baseline":now,"cursor":last.get("at",now),"counts":counts,
               "m_decision":last.get("m_decision_id"),"m_state":last.get("m_state"),"d_phase":last.get("d_phase"),
               "triangle":last.get("triangle_jobs",{}),"seen":["notice:"+x for x in current_notice_ids],"events":[]}
            self.save(d);return []
        new=[]
        def emit(key,msg,kind,at):
            eid=token(key)
            if eid in d["seen"]:return
            e={"id":eid,"at":at,"kind":kind,"message":msg}
            d["events"].append(e);d["seen"].append(eid);new.append(e)
        old=d.get("counts",{})
        if valid:
            old_pending=old.get("pending");pending=counts.get("pending")
            if positive(old_pending) and old_pending>0 and pending==0:
                emit(["E-inventory",s.get("pid"),counts.get("done")],
                     f'Etapa da mineração E: inventário observado sem pastas pendentes. {counts.get("protected") or 0} pastas protegidas preservadas. Extração e revisão podem continuar.',
                     "E",now)
            if old.get("mining_state")!="extraction_pass_terminal" and counts.get("mining_state")=="extraction_pass_terminal":
                emit(["E-extraction",s.get("pid")],"Etapa de extração observada chegou ao fim da passagem. Itens protegidos, retidos ou não suportados não são conclusão integral.","E",now)
            added_notice=False
            for n in notices:
                if not isinstance(n,dict) or n.get("job")!="motriz-auditado" or n.get("state")!="completed" or not isinstance(n.get("id"),str) or len(n["id"])>=128:continue
                key="notice:"+n["id"]
                if key in d["seen"]:continue
                d["seen"].append(key);added_notice=True
                emit(["M-native",n["id"]],"MOTRIZ: uma rodada nativa terminou com recibo. O ciclo completo ainda depende das pendências e das validações.","M",n.get("at") if type(n.get("at")) in (float,int) else now)
            oc=old.get("m_completed");nc=counts.get("m_completed")
            if not added_notice and positive(oc) and positive(nc) and nc>oc:
                emit(["M-native-count",s.get("pid"),nc],f"MOTRIZ: contador de rodadas concluídas avançou em {nc-oc}. Não significa todos os motores concluídos.","M",now)
            a=old.get("published");b=counts.get("published")
            if positive(a) and positive(b) and b>a:
                emit(["M-pub",s.get("pid"),b],f"MOTRIZ: {b-a} registros adicionais aparecem publicados na fila nativa. Validação integral do objetivo permanece separada.","M",now)
            d["counts"]=counts
        # Existing scheduled sidecar journal can be reconciled while chat was closed.
        for x in cycles:
            if x["at"]<=d.get("cursor",0):continue
            at=x["at"];decision=x.get("m_decision_id");mstate=x.get("m_state")
            if isinstance(decision,str) and decision!=d.get("m_decision"):
                if mstate=="waiting_contract":
                    emit(["M-decision",decision],"MOTRIZ: diagnóstico atualizado. Declarações precisam de contrato, origem e validação antes de outra rodada.","M",at)
                elif mstate=="waiting_index_review":
                    emit(["M-decision",decision],"MOTRIZ: leitura do índice indisponível; o próximo ciclo irá reavaliar sem disparar tarefas.","M",at)
                elif d.get("m_state")=="waiting_index_review" and mstate!="waiting_index_review":
                    emit(["M-recovered",decision],"MOTRIZ: o diagnóstico voltou a ler o índice após falha. Ainda não há conclusão geral.","M",at)
                d["m_decision"]=decision
            d["m_state"]=mstate
            dp=x.get("d_phase")
            if isinstance(dp,str) and dp!=d.get("d_phase"):
                if dp=="waiting_validation":
                    emit(["D-state",dp,at],"Duplicatas E: diagnóstico por metadados realizado; aguarda validação do escopo. Nenhuma imagem excluída.","D",at)
                elif dp=="waiting_resources":
                    emit(["D-state",dp,at],"Duplicatas E: aguardando recursos disponíveis para continuar o diagnóstico.","D",at)
                d["d_phase"]=dp
            tr=x.get("triangle_jobs")
            if isinstance(tr,dict):
                previous=d.get("triangle") or {}
                for job in ("M","D"):
                    if tr.get(job)=="metadata_verified" and previous.get(job)!="metadata_verified":
                        emit(["triangle",job,at],("MOTRIZ" if job=="M" else "Duplicatas E")+": ÍMPETO, EXEGESE e Executor confirmaram metadados do recibo de diagnóstico. Isso comprova a etapa, não a conclusão do objetivo.",job,at)
                d["triangle"]={k:v for k,v in tr.items() if k in ("M","D") and v in ("metadata_verified","waiting_reobserve","waiting_reconciliation","waiting_resources_or_source")}
            d["cursor"]=at
        self.save(d)
        return new
    def latest(self,limit=8):
        d=self.load();events=d.get("events",[]) if d else []
        return events[-limit:]
