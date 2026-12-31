"""BIM chat event feed: read existing supervisor and durable proactivity receipts.
Reconcile on open, dedup transitions, persistent baseline; no new scheduler.
Only fixed, sanitized local event messages. Never infer objective completion.
"""
import json,math,os,time,hashlib
from pathlib import Path
from bim_ccs_chat_host import read_local,fresh,positive

SCHEMA="bim-chat-event-feed/1"
LIMIT=1024*1024
def timestamp(value):
    return type(value) in (int,float) and 0<=value<=10**11 and math.isfinite(value)

def valid_time(value,now):
    return timestamp(value) and value<=now+5

def bounded_text(value):
    return isinstance(value,str) and 0<len(value)<128

def safe_dict(value):
    return value if isinstance(value,dict) else {}

def count(value):
    return value if positive(value) else None

def token(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def safe_counts(s):
    m=safe_dict(s.get("mining"));t=safe_dict(s.get("motriz"))
    rows=m.get("directory_progress")
    rows=rows if isinstance(rows,list) else []
    dirs={}
    conflicts=set()
    for row in rows:
        if (isinstance(row,list) and len(row)==2 and
            row[0] in ("complete","pending","protected_hold") and positive(row[1])):
            k,v=row
            if k in dirs and dirs[k]!=v:conflicts.add(k)
            dirs[k]=v
    for k in conflicts:dirs.pop(k,None)
    q=safe_dict(t.get("queue_counts"))
    state=m.get("worker_state")
    return {"pending":dirs.get("pending"),"protected":dirs.get("protected_hold"),"done":dirs.get("complete"),
            "mining_state": state if bounded_text(state) else None,"m_completed":count(t.get("completed_count")),
            "published":count(q.get("publicado")),"campaign_remaining":count(safe_dict(t.get("campaign")).get("remaining"))}

def valid_cycles(path,now):
    """Read bounded, complete records only; future/corrupt rows cannot advance the cursor."""
    try:
        st=path.stat()
        if path.is_symlink() or not path.is_file() or getattr(st,"st_file_attributes",0)&0x400:return []
        size=st.st_size
        with path.open("rb") as f:
            if size>LIMIT:
                f.seek(size-LIMIT-1)
                if f.read(1)!=b"\n":f.readline(LIMIT)
            raw=f.read(LIMIT)
    except OSError:return []
    out=[]
    # A writer may still be appending a partial final record.
    if raw and not raw.endswith(b"\n"):raw=raw.rsplit(b"\n",1)[0] if b"\n" in raw else b""
    for line in raw.splitlines()[-2000:]:
        try:x=json.loads(line)
        except (ValueError,UnicodeError):continue
        if (not isinstance(x,dict) or x.get("schema")!="bim-proactivity-cycle/1" or
            not valid_time(x.get("at"),now) or
            any(type(x.get(k)) is not int or x[k]!=0 for k in ("source_changes","native_actions"))):
            continue
        decision=x.get("m_decision_id"); mstate=x.get("m_state");phase=x.get("d_phase")
        tri=safe_dict(x.get("triangle_jobs"))
        # Keep only typed, bounded projection; raw journal payload does not enter history.
        out.append({"at":x["at"],"m_decision_id":decision if bounded_text(decision) else None,
            "m_state":mstate if bounded_text(mstate) else None,"d_phase":phase if bounded_text(phase) else None,
            "triangle_jobs":{k:v for k,v in tri.items() if k in ("M","D") and
              v in ("metadata_verified","waiting_reobserve","waiting_reconciliation","waiting_resources_or_source")}})
    return sorted(out,key=lambda x:x["at"])

class Feed:
    def __init__(self,stage,path,now=time.time):self.stage=Path(stage);self.path=Path(path);self.now=now
    def load(self):
        try:d=read_local(self.path,LIMIT)
        except OSError:d=None
        if (not isinstance(d,dict) or d.get("schema")!=SCHEMA or not isinstance(d.get("events"),list)
            or not isinstance(d.get("seen"),list) or not timestamp(d.get("cursor")) or d["cursor"]>self.now()+5
            or not isinstance(d.get("counts"),dict)):return None
        d["events"]=[e for e in d["events"][-60:] if isinstance(e,dict) and bounded_text(e.get("id")) and
            e.get("kind") in ("E","M","D") and valid_time(e.get("at"),self.now()) and
            isinstance(e.get("message"),str) and 0<len(e["message"])<=1000]
        d["seen"]=[k for k in d["seen"][-400:] if isinstance(k,str) and len(k)<140]
        d["triangle"]=safe_dict(d.get("triangle"))
        return d
    def save(self,d):
        self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_suffix(".tmp")
        d["seen"]=d["seen"][-400:];d["events"]=d["events"][-60:]
        tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
        os.replace(tmp,self.path)
    def reconcile(self):
        now=self.now()
        try:s=read_local(self.stage/"status.json")
        except OSError:s=None
        d=self.load()
        cycles=valid_cycles(self.stage/"proactivity-cycle.jsonl",now)
        valid=isinstance(s,dict) and valid_time(s.get("updated"),now) and fresh(s,now) and s.get("schema")=="bim-motriz-supervisor/1"
        notices=s.get("notices",[]) if valid else []
        notices=notices if isinstance(notices,list) else []
        counts=safe_counts(s) if valid else {}
        current_notice_ids=[n["id"] for n in notices if isinstance(n,dict) and bounded_text(n.get("id"))
                            and valid_time(n.get("at"),now) and n.get("job")=="motriz-auditado" and n.get("state")=="completed"]
        if d is None:
            # Baseline current state, no retroactive flood on first installation.
            last=cycles[-1] if cycles else {}
            d={"schema":SCHEMA,"baseline":now,"cursor":last.get("at",now),"counts":counts,
               "m_decision":last.get("m_decision_id"),"m_state":last.get("m_state"),"d_phase":last.get("d_phase"),
               "triangle":last.get("triangle_jobs",{}),"seen":["notice:"+x for x in current_notice_ids],"events":[],
               "cursor_seen":[token(x) for x in cycles if x["at"]==last.get("at")][-2000:] }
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
            if positive(old_pending) and old_pending>0 and positive(pending) and pending==0 and positive(counts.get("done")) and positive(counts.get("protected")):
                emit(["E-inventory",s.get("pid"),counts.get("done")],
                     f'Etapa da mineração E: inventário observado sem pastas pendentes. {counts.get("protected") or 0} pastas protegidas preservadas. Extração e revisão podem continuar.',
                     "E",now)
            if old.get("mining_state")!="extraction_pass_terminal" and counts.get("mining_state")=="extraction_pass_terminal":
                emit(["E-extraction",s.get("pid")],"Etapa de extração observada chegou ao fim da passagem. Itens protegidos, retidos ou não suportados não são conclusão integral.","E",now)
            added_notice=False
            for n in notices:
                if not isinstance(n,dict) or n.get("job")!="motriz-auditado" or n.get("state")!="completed" or not bounded_text(n.get("id")) or not valid_time(n.get("at"),now):continue
                key="notice:"+n["id"]
                if key in d["seen"]:continue
                d["seen"].append(key);added_notice=True
                emit(["M-native",n["id"]],"MOTRIZ: uma rodada nativa terminou com recibo. O ciclo completo ainda depende das pendências e das validações.","M",n["at"])
            oc=old.get("m_completed");nc=counts.get("m_completed")
            if not added_notice and positive(oc) and positive(nc) and nc>oc:
                emit(["M-native-count",s.get("pid"),nc],f"MOTRIZ: contador de rodadas concluídas avançou em {nc-oc}. Não significa todos os motores concluídos.","M",now)
            a=old.get("published");b=counts.get("published")
            if positive(a) and positive(b) and b>a:
                emit(["M-pub",s.get("pid"),b],f"MOTRIZ: {b-a} registros adicionais aparecem publicados na fila nativa. Validação integral do objetivo permanece separada.","M",now)
            d["counts"]=counts
        # Existing scheduled sidecar journal can be reconciled while chat was closed.
        for x in cycles:
            at=x["at"];cursor=d["cursor"];row_id=token(x)
            # R2 checkpoints lacked tie digests: conservatively skip rows at that old cursor.
            same_time=d.get("cursor_seen")
            if at<cursor or (at==cursor and (not isinstance(same_time,list) or row_id in same_time)):continue
            if at!=cursor:d["cursor_seen"]=[]
            d["cursor_seen"]=(d.get("cursor_seen",[])+[row_id])[-2000:]
            decision=x.get("m_decision_id");mstate=x.get("m_state")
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
                d["triangle"]={**previous,**{k:v for k,v in tr.items() if k in ("M","D") and v in ("metadata_verified","waiting_reobserve","waiting_reconciliation","waiting_resources_or_source")}}
            d["cursor"]=at
        self.save(d)
        return new
    def latest(self,limit=8):
        d=self.load();events=d.get("events",[]) if d else []
        return events[-limit:]
