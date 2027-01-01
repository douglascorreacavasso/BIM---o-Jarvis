"""BIM CCS conversation host: local, scoped, consultative, no arbitrary execution."""
from pathlib import Path
import json,math,os,re,time,threading,uuid,urllib.request
from bim_ccs_conversation import (Conversation,Task,BIMMetadata,CCSMotor,normalize,
    load_lab_alias_pack,UNSAFE,STATUS_QUERY,TASK_ALIASES,STATE_PT,TOOLS)

from bim_project_manager import ProjectContext, ManagerModel, ProjectManager
from bim_rip_clean_plan import project_summary as clean_project_summary
from bim_new_project_intake import NewProjectIntake, NativeRIP
from motriz_receipt_observer import diagnose as diagnose_motriz
HERE=Path(__file__).resolve().parent
NODE_SHA="247e9693d316da9857e44990e5e11709f596f18112251b8026ec6eed80bdf38a"
MOTOR_SHA="103e2775b4f34f53722f526e61cd827f05de46fbe1875a5ec95859232a9fa4aa"
LAB_SHA="14c67d429c3b0b861985adf9acad718a8426fe47fd05fb529f726e09d3d4a7e5"
EXTRA_ALIASES={
 "salve":"greeting","ola bim":"greeting","oi bim":"greeting","boa noite bim":"greeting",
 "tudo joia":"greeting","tudo certo por ai":"greeting","bom te ver":"greeting",
 "valeu pela ajuda":"thanks","muito obrigado bim":"thanks","agradecido":"thanks",
 "ate amanha":"farewell","ate breve":"farewell","nos vemos depois":"farewell",
 "show de bola":"ack","combinado":"ack","ta certo":"ack","tendi":"ack","beleza bim":"ack",
 "quais sao suas tarefas":"tasks","o que voce esta fazendo agora":"tasks","no que voce trabalha":"tasks",
 "o que ta rodando":"tasks","quais atividades estao ativas":"tasks","resumo das atividades":"tasks",
 "me mostre os trabalhos":"tasks","me mostre as atividades":"tasks","qual e sua fila":"tasks",
 "quais ferramentas voce tem":"tools","quais programas voce gerencia":"tools","quais sao seus recursos":"tools",
 "quais recursos voce tem":"tools","me mostre as ferramentas":"tools","o que voce sabe fazer":"help",
 "me ajude":"help","como posso pedir uma tarefa":"help","qual sua funcao":"help",
 "o que aconteceu antes":"history","tarefas anteriores":"history","o que ja foi concluido":"history",
 "me diga o que terminou":"history","como esta o computador":"computer",
 "como verifico o pc":"computer","dados do computador":"computer","estado do computador":"computer"}
GUIDES={
 "ram":"RAM é a memória usada pelos programas. No Windows, abra o Gerenciador de Tarefas, Desempenho > Memória.",
 "cpu":"CPU é o processador. O Gerenciador de Tarefas mostra utilização e processos. Esta conversa só consulta a telemetria do BIM.",
 "disco":"No Explorador, Este Computador mostra a capacidade e o espaço livre. Eu posso ler o espaço E observado pelo supervisor.",
 "arquivos":"Use o Explorador para consultar arquivos. Para uma operação no BIM, descreva a pasta e o objetivo; uma proposta não concede acesso.",
 "processos":"O Gerenciador de Tarefas lista os processos. Não encerro processos por conversa. Posso mostrar a supervisão atual.",
 "gpu":"GPU acelera tarefas compatíveis. Não inicio treinamento, não altero drivers e não afirmo uso de GPU sem medição.",
 "github":"GitHub guarda versões de código. O BIM não publica automaticamente sem comprovantes, autorização e controle de licença.",
 "new api":"New API é um projeto de engenharia de API, mas não há runtime/adaptador homologado disponível neste perfil. Não posso acioná-lo.",
 "xa":"Não há adaptador XA/New API homologado neste perfil.",
 "executor":"Executor Universal executa capacidades tipadas com escopo e recibo, não comandos arbitrários.",
 "impeto":"ÍMPETO organiza continuidade e replanejamento; uma ação precisa de missão e autorização específicas.",
 "exegese":"EXEGESE traduz uma intenção validada em capacidade tipada, sem conceder autorização.",
 "cain":"CAIN propõe alternativas criativas; propostas não são execução.",
 "ccs":"CCS reconhece intenções usuais sem depender de modelo. Se não reconhecer, o BIM pede contexto ou usa apenas modelo local disponível.",
 "motriz":"MOTRIZ cataloga e valida motores; rodada nativa concluída não significa objetivo geral concluído."}
TASK_ALIASES["megavisi"]=["megavisi","mega visi"]
TASK_NAMES={"megavisi":"MegaVisi","mining":"Mineração E","motriz":"Ciclo MOTRIZ","duplicates":"Duplicatas E"}
VALID_STATES={"running","inventory_in_progress","extracting","processing","active","completed","failed","cancelled",
 "waiting_resources","waiting_cycle_review","waiting","hold","paused","not_admitted","unknown"}
def read_local(p,bound=65536):
    if p.is_symlink() or not p.is_file() or p.stat().st_size>bound or getattr(p.stat(),"st_file_attributes",0)&0x400:
        return None
    try:
        raw=p.read_bytes()
        if len(raw)>bound:return None
        return json.loads(raw)
    except (OSError,ValueError,TypeError):return None
def fresh(s,now,ttl=95):
    return isinstance(s,dict) and type(s.get("updated")) in (int,float) and math.isfinite(s["updated"]) and -5<=now-s["updated"]<=ttl
def watchdog_observation(mining,now):
    """Read a fresh diagnostic only; never grant a restart or action."""
    w=mining.get("watchdog") if isinstance(mining,dict) else None
    if not isinstance(w,dict) or w.get("schema")!="bim-mining-progress-watchdog/1" or w.get("actual_action")!="none" or w.get("approved_for_restart") is not False:return None
    at=w.get("observed_at");reason=w.get("reason")
    if type(at) not in (float,int) or not math.isfinite(at) or not -5<=now-at<=95 or not isinstance(reason,str) or not 0<len(reason)<=600:return None
    return w
def worker_guard_projection(status,now):
    """Strict display only: keep causal worker receipt, later worker sample and supervisor sample distinct."""
    if not isinstance(status,dict) or not fresh(status,now):return None
    m=status.get('mining')
    if not isinstance(m,dict):return None
    r=m.get('worker_guard');limits={'cpu':55.,'ram_gib':6.5,'e_free_gib':30.}
    def num(x):
        try:return type(x) in (int,float) and math.isfinite(x) and abs(x)<=10**12
        except (OverflowError,ValueError):return False
    def sample(x):
        return isinstance(x,dict) and set(x)==set(limits) and all(num(v) for v in x.values()) and 0<=x['cpu']<=100 and x['ram_gib']>=0 and x['e_free_gib']>=0
    def delta(x):
        return isinstance(x,dict) and set(x)=={'pending','extracted','duplicate_extracted_reference'} and all(type(v) is int and abs(v)<=10**10 for v in x.values())
    if not isinstance(r,dict) or r.get('schema')!='bim.worker-guard-telemetry/1' or r.get('affects_launch') is not False or r.get('can_conclude_resume') is not False:return None
    if type(r.get('pid')) is not int or r['pid']<=0 or r['pid']!=m.get('pid') or r.get('state')!=m.get('worker_state'):return None
    t=r.get('worker_reported_at')
    if not num(t) or not -5<=now-t<=100 or r.get('fresh') is not True:return None
    if r.get('limits')!=limits or type(r.get('causal_wait_verified')) is not bool:return None
    trigger=r.get('guard_trigger');later=r.get('later_observation')
    if trigger is not None and not sample(trigger) or later is not None and not sample(later):return None
    reasons=[]
    if trigger:
        if trigger['cpu']>limits['cpu']:reasons.append('cpu_high')
        if trigger['ram_gib']<limits['ram_gib']:reasons.append('ram_low')
        if trigger['e_free_gib']<limits['e_free_gib']:reasons.append('disk_low')
    if r.get('causal_reasons')!=reasons:return None
    causal=r['causal_wait_verified']
    if causal and (r['state']!='waiting_resources' or not reasons or r.get('recheck_estimate_at')!=t+30):return None
    if not causal and r.get('recheck_estimate_at') is not None:return None
    msg=[]
    if causal:
        cause=[]
        if 'cpu_high' in reasons:cause.append(f"CPU {trigger['cpu']:.1f}% > 55%")
        if 'ram_low' in reasons:cause.append(f"RAM {trigger['ram_gib']:.2f} GiB < 6,50 GiB")
        if 'disk_low' in reasons:cause.append(f"E livre {trigger['e_free_gib']:.2f} GiB < 30 GiB")
        msg.append("Gatilho do trabalhador: "+", ".join(cause)+f" (recibo há {max(0,int(now-t))} s)")
        remain=int(max(0,r['recheck_estimate_at']-now))
        msg.append(f"Rechecagem estimada: em {remain} s" if remain else "Prazo estimado vencido: aguardar novo recibo")
    elif r['state']=='waiting_resources':msg.append("Espera relatada, gatilho causal não comprovado")
    else:msg.append("Recibo recente do trabalhador, sem gatilho de espera confirmado")
    if later:msg.append(f"Amostra posterior do trabalhador: CPU {later['cpu']:.1f}%, RAM {later['ram_gib']:.2f} GiB, E livre {later['e_free_gib']:.2f} GiB")
    sp=status.get('resources')
    if isinstance(sp,dict) and sample({'cpu':sp.get('cpu_pct'),'ram_gib':sp.get('ram_gib'),'e_free_gib':sp.get('e_free_gib')}):
        msg.append(f"Amostra independente do supervisor: CPU {sp['cpu_pct']:.1f}%, RAM {sp['ram_gib']:.2f} GiB, E livre {sp['e_free_gib']:.2f} GiB")
    d=r.get('delta_since_previous_receipt')
    if delta(d) and num(r.get('process_generation')) and r['process_generation']>0:
        msg.append(f"Delta entre recibos do mesmo processo: pendentes {d['pending']:+d}, extrações {d['extracted']:+d}, referências {d['duplicate_extracted_reference']:+d}")
    msg.append("CPU mais baixa não comprova retomada. Nenhum comando de execução.")
    return msg

def positive(x):
    return type(x) is int and 0<=x<=10**10
def task_detail(owner,reason,next_step,*extra):
    return "; ".join(x for x in (f"Responsável: {owner.replace(chr(59), chr(44))}",f"Motivo: {reason.replace(';', ',')}",f"Próximo passo: {next_step.replace(';', ',')}",*(v for v in extra if v)) if x)
def task_state_label(t):
    if t.id=="duplicates" and t.state=="paused" and t.detail.startswith("Responsável: Dot (transferência registrada)"):
        return "transferida ao Dot · BIM pausado"
    if t.id=="motriz" and t.state=="waiting_cycle_review":
        return "aguardando conciliação técnica"
    if t.id=="megavisi" and t.state=="hold" and "Kaspersky registrou" in t.detail:
        return "retida para revisão de segurança do RIP"
    return STATE_PT.get(t.state,t.state)
def task_report(tasks,descriptions=None):
    if not tasks:return "Não há registros recentes e verificados para responder. Nenhuma ação iniciada."
    blocks=[]
    for t in tasks:
        rows=[f"# {t.label}",f"- Estado: {task_state_label(t)}"]
        if descriptions and t.id in descriptions:rows.append(f"- Atividade: {descriptions[t.id]}")
        rows.extend("- "+x for x in t.detail.split("; ") if x)
        blocks.extend(rows)
    return "\n".join(blocks)
class ActivitySource:
    def __init__(self,stage,now=time.time,motriz_root=None):
        self.stage=Path(stage);self.now=now
        self.motriz_root=Path(motriz_root) if motriz_root is not None else (Path(os.environ["LOCALAPPDATA"])/"Programs"/"MOTRIZ" if os.environ.get("LOCALAPPDATA") else None)
    def status(self):
        s=read_local(self.stage/"status.json")
        if not fresh(s,self.now()) or s.get("schema")!="bim-motriz-supervisor/1":return None
        return s
    def __call__(self):
        s=self.status()
        if not s:return []
        now=self.now(); age=now-s["updated"]
        m=s.get("mining") or {};w=s.get("motriz") or {}
        if not isinstance(m,dict) or not isinstance(w,dict) or not isinstance(m.get("directory_progress"),list):return []
        counts={row[0]:row[1] for row in m.get("directory_progress",[]) if isinstance(row,(list,tuple)) and len(row)>=2 and row[0] in ("complete","pending","protected_hold") and positive(row[1])}
        q=w.get("queue_counts") or {}
        if not isinstance(q,dict):q={}
        vals=[f"{q[k]} {label}" for k,label in (("descoberto","descobertos"),("hold","retidos"),("publicado","publicados")) if positive(q.get(k))]
        watchdog=watchdog_observation(m,now)
        raw_mining=m.get("phase","unknown")
        mining="hold" if raw_mining=="held" and watchdog is not None else (raw_mining if raw_mining in VALID_STATES else "unknown")
        motriz=w.get("phase","unknown"); motriz=motriz if motriz in VALID_STATES else "unknown"
        if motriz=="completed":motriz="waiting_cycle_review"
        mining_info="; ".join(f'{v} {k}' for k,v in [("pastas completas",counts.get("complete")),("pendentes",counts.get("pending")),("protegidas",counts.get("protected_hold"))] if v is not None)
        mining_reason=("Aguardando os recursos necessários para o minerador continuar." if mining=="waiting_resources" else
            "O supervisor observa o minerador existente." if mining in ("running","active","inventory_in_progress","extracting","processing") else "Estado atual observado pelo supervisor; conclusão integral não comprovada.")
        if watchdog:
            mining_reason=watchdog["reason"]
        guard_lines=worker_guard_projection(s,now)
        if not guard_lines and raw_mining=="waiting_resources":
            guard_lines=["A causa do recibo não está disponível ou atualizada. CPU atual não comprova retomada."]
        result=[Task("mining",TASK_NAMES["mining"],mining,task_detail("BIM / minerador E",mining_reason,
            "Acompanhar o processo existente e seus limites de recursos, sem criar outro minerador.",mining_info,*(guard_lines or [])),age,False)]
        campaign=w.get("campaign") if isinstance(w.get("campaign"),dict) else {}
        mp=read_local(self.stage/"motriz-proactivity.json")
        mp_ok=(fresh(mp,now,370) and mp.get("schema")=="bim-motriz-proactivity/1" and mp.get("supervisor_pid")==s.get("pid")
            and mp.get("native_actions")==0 and mp.get("dispatch_authorized") is False and mp.get("publication_authorized") is False)
        remaining=campaign.get("remaining")
        reasons=[]; extra=list(vals)
        if campaign.get("status")=="expired":
            reasons.append("A campanha nativa expirou"+(f", com {remaining} rodada(s) restante(s)." if positive(remaining) else "."))
        if w.get("audited_pending")==0 and motriz=="waiting_cycle_review":
            reasons.append("O processador nativo auditado não tem pendências elegíveis.")
        # A durable, unresolved strategy record is historical evidence, not execution evidence.
        strategy=read_local(self.stage/"motriz-native-strategy.json")
        inflight=strategy.get("inflight") if isinstance(strategy,dict) else None
        receipt_pending=(isinstance(strategy,dict) and strategy.get("schema")=="bim-motriz-native-strategy/1" and
            strategy.get("state")=="awaiting_reconciliation" and isinstance(inflight,dict) and
            isinstance(inflight.get("id"),str) and bool(inflight["id"]) and isinstance(inflight.get("action"),str) and bool(inflight["action"]))
        if receipt_pending:
            reasons.append("O registro da estratégia anterior ainda não tem recibo final. Não repetir a ação.")
        evidence=diagnose_motriz(self.stage,self.motriz_root,s,now) if self.motriz_root else {}
        if evidence.get("campaign")=="held_semantic_variant_expired":
            reasons.append("A última rodada passou pelas fixtures, mas ficou retida como variante semântica: nenhum motor novo foi aprovado. A campanha não será renovada automaticamente.")
        reservation=evidence.get("reservation")
        if receipt_pending and reservation in ("no_matching_history_active","no_matching_history_not_active"):
            reasons.append("Histórico nativo sem recibo correspondente à reserva; isso não prova que o POST nunca ocorreu. A reserva permanece retida.")
            if reservation=="no_matching_history_not_active":
                reasons.append("A proposta também não consta do lote ativo atual.")
        elif receipt_pending and reservation=="matching_history_not_bound":
            reasons.append("Existe um recibo de proposta no histórico, mas não está vinculado à identidade da reserva BIM. Não repetir.")
        elif receipt_pending and reservation=="guard_refused_before_post":
            reasons.append("O registro futuro comprova recusa na guarda anterior ao POST; a reserva ainda exige revisão, sem repetição automática.")
        if receipt_pending and evidence.get("strategy_grant_expired") is True:
            reasons.append("A autorização temporária da estratégia também expirou, separadamente da campanha.")
        if mp_ok:
            if positive(mp.get("indexed_candidates")):extra.append(f'{mp["indexed_candidates"]} declarações indexadas')
            if positive(mp.get("shape_compatible")):extra.append(f'{mp["shape_compatible"]} formas compatíveis')
            if positive(mp.get("pending_review")):extra.append(f'{mp["pending_review"]} aguardam avaliação')
            ns=mp.get("native_contract_counts")
            if isinstance(ns,dict) and positive(ns.get("descoberto")) and isinstance(mp.get("native_ledger_head"),str) and re.fullmatch(r"[a-f0-9]{64}",mp["native_ledger_head"]):
                extra.append(f'{ns["descoberto"]} descobertos no resumo do ledger nativo (não somar à fila geral)')
        result.append(Task("motriz",TASK_NAMES["motriz"],motriz,task_detail("BIM / MOTRIZ — revisão técnica",
            " ".join(reasons) or ("Rodada observada, objetivo final ainda não comprovado." if motriz=="waiting_cycle_review" else "Estado observado no supervisor."),
            ("Conciliar o recibo pendente e verificar os contratos pelo fluxo nativo." if receipt_pending else "Revisar os contratos admitidos pelo fluxo nativo.")+" Se não houver capacidade, registrar a pendência. Sem novo despacho ou publicação por esta consulta.",
            *extra),age,False))
        d=read_local(self.stage/"duplicate-diagnosis.json")
        if (fresh(d,now,370) and d.get("schema")=="bim-duplicate-diagnosis/1" and d.get("supervisor_pid")==s.get("pid")
            and all(type(d.get(k)) is int and d[k]==0 for k in ("source_changes","files_opened","removed","hashes")) and d.get("recursive") is False):
            transferred=((d.get("phase")=="transferred" and d.get("transferred") is not False) or (d.get("transferred") is True and d.get("action")=="handoff_to_dot" and d.get("next_step")=="transferred_to_dot"))
            phase="paused" if transferred else "waiting" if d.get("requires_review") is True else "unknown"
            detail=(task_detail("Dot (transferência registrada)","A atividade foi transferida; o BIM não faz busca, hash ou exclusão.",
                "Dot revisa o escopo e as cópias antes de qualquer exclusão. O BIM permanece pausado nesta frente.")
                if transferred else task_detail("BIM / revisão de escopo","Somente diagnóstico por metadados; nenhuma exclusão.",
                    "Validar o escopo e a autorização antes de qualquer ação sobre arquivos."))
            result.append(Task("duplicates",TASK_NAMES["duplicates"],phase,detail,age,False))
        else:result.append(Task("duplicates",TASK_NAMES["duplicates"],"unknown",task_detail("não confirmado",
            "Diagnóstico recente não comprovado.","Consultar novamente o diagnóstico. Nenhuma exclusão pelo BIM."),age,False))
        # The supervisor-bound project record, not the visible title nor a model, decides security status.
        mega=read_local(self.stage/"megavisi-development.json")
        mega_ok=(fresh(mega,now,370) and mega.get("schema")=="bim-megavisi-development/1" and mega.get("supervisor_pid")==s.get("pid"))
        if mega_ok:
            phase="hold" if mega.get("phase")=="held" else "waiting_cycle_review"
            if mega.get("security_detection_confirmed") is True:
                reason="O Kaspersky registrou uma detecção no executável candidato. O artefato não está liberado."
                if mega.get("artifact_state")=="missing":reason+=" O artefato está ausente."
                step="RIP revisa o código e a proveniência. Não restaurar, permitir ou reexecutar o candidato."
                if mega.get("phase2_dispatch") is False:step+=" Fase 2 não enviada."
            else:
                reason="O desenvolvimento ainda aguarda evidência e aceite técnico; conclusão não comprovada."
                step="RIP verifica a próxima etapa com recibo e BIM acompanha; sem liberação automática."
            clean=clean_project_summary(read_local(self.stage/"project-manager-watch.json",262144),"megavisi-development",now,s.get("pid"))
            if clean:
                # Existing ring still reports the legacy hold, plus independently verified next step.
                reason+=" "+clean
                step="Acompanhar a identidade limpa pelo recibo nativo; legado permanece bloqueado."
            result.append(Task("megavisi",TASK_NAMES["megavisi"],phase,task_detail("RIP — revisão de código e segurança; BIM acompanha",reason,step),age,False))
        else:
            for j in ProjectContext(self.stage,now=self.now).jobs():
                if j["id"]=="megavisi-development":
                    clean=clean_project_summary(read_local(self.stage/"project-manager-watch.json",262144),j["id"],now,s.get("pid"))
                    result.append(Task("megavisi",j["label"],"hold" if clean and clean.startswith("Legado: HOLD") else "unknown",
                      task_detail("registro legado indisponível; evidência RIP independente" if clean else "não confirmado",
                        clean or "Registro específico de desenvolvimento desatualizado ou indisponível.","Consultar fonte recente; não liberar nem executar o candidato."),age,False))
        return result
    def resources(self):
        s=self.status();r=s.get("resources",{}) if s else {}
        if not all(type(r.get(k)) in (float,int) and math.isfinite(r[k]) for k in ("cpu_pct","ram_gib","e_free_gib")):return None
        return {k:r[k] for k in ("cpu_pct","ram_gib","e_free_gib")}
class History:
    """Bounded intent/activity memory only; no raw messages or corpus."""
    def __init__(self,path):self.path=Path(path);self.lock=threading.RLock()
    def rows(self):
        h=read_local(self.path,65536)
        if not isinstance(h,dict) or h.get("schema")!="bim-ccs-memory/1" or not isinstance(h.get("events"),list):return []
        return [x for x in h["events"][-100:] if isinstance(x,dict) and x.get("task_id") in (None,*TASK_NAMES) and isinstance(x.get("intent"),str) and len(x["intent"])<40 and type(x.get("at")) in (float,int)]
    def append(self,intent,task_id,proposal_state=None):
        if not isinstance(intent,str) or len(intent)>39 or task_id not in (None,*TASK_NAMES):return
        with self.lock:
            rows=self.rows();rows.append({"at":time.time(),"intent":intent,"task_id":task_id,"proposal_state":proposal_state})
            self.path.parent.mkdir(parents=True,exist_ok=True)
            temp=self.path.with_suffix(".tmp")
            temp.write_text(json.dumps({"schema":"bim-ccs-memory/1","events":rows[-100:]},ensure_ascii=True),encoding="utf-8")
            os.replace(temp,self.path)
class LoadedLocalModel:
    """Only a running local endpoint and already loaded known model. No model pulls/start."""
    def __init__(self,source,request=None):self.source=source;self.request=request or self.http
    def http(self,path,data=None):
        if path not in ("/api/ps","/api/generate"):return None
        req=urllib.request.Request("http://127.0.0.1:11434"+path,data=json.dumps(data).encode() if data else None,
             headers={"Content-Type":"application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=12 if data else 2) as r:
            return json.loads(r.read(65536))
    def __call__(self,ctx):
        r=self.source.resources()
        if not r or r["cpu_pct"]>=55 or r["ram_gib"]<10.5 or r["e_free_gib"]<30:return None
        ps=self.request("/api/ps")
        models=[m["name"] for m in ps.get("models",[]) if isinstance(m,dict) and m.get("name") in ("phi3:latest","gemma3:4b","qwen2.5:latest")]
        if not models:return None
        # Cooperative generation slot; if unavailable abstain, never compete.
        from ollama_guard import generation_slot
        with generation_slot(timeout=.1):
            result=self.request("/api/generate",{"model":models[0],"prompt":"Responda em português, apenas sugestão consultiva, sem comandos, ações ou alegar execução. Contexto limitado: "+json.dumps(ctx,ensure_ascii=False),"stream":False,"options":{"num_predict":120,"temperature":0.2}})
        answer=result.get("response")
        return answer if isinstance(answer,str) and 0<len(answer)<1200 else None

class Chat(Conversation):
    """CCS lexical routes first; explicit proposals never create a false activity."""
    def __init__(self,ccs,source,memory,model=None,lab_aliases=None,manager=None):
        super().__init__(ccs,source,manager,model,lab_aliases)
        self.source=source;self.memory=memory;self.aliases.update(EXTRA_ALIASES)
        self.pending=None; self.project_manager=None; self.new_projects=None
        for entry in reversed(memory.rows()):
            if entry.get("task_id") in TASK_NAMES:self.last_task=entry["task_id"];break
    def _task_reply(self,t):
        return self._reply("status",task_report([t]),task_id=t.id,verified_complete=t.verified_complete)
    def _review_query(self,raw):
        if not isinstance(raw,str) or not raw.strip() or len(raw)>500 or any(ord(c)<32 for c in raw):return None
        n=normalize(raw)
        if not n or raw.lstrip().startswith(("#","/","!","{","[")) or re.search(r"[;&|<>\x60]",raw) or UNSAFE.search(n):return None
        # Require informational wording; a request to execute/review is never routed here.
        ask=(re.search(r"\b(?:revisao de quem|quem (?:deve |precisa |vai )?(?:revisar|revisa)|quem e (?:o |a )?responsavel|a cargo de quem|depende de quem|quem resolve|quem cuida)\b",n)
            or re.match(r"^(?:por que|porque|qual (?:o )?motivo|o que falta|o que bloqueia|qual (?:o )?proximo passo)\b",n))
        if not ask or n in ("por que essas atividades","por que essas tarefas"):return None
        if re.search(r"\b(?:inicie|iniciar|retome|retomar|crie|criar|autorize|autorizar|libere|liberar|continue|continuar|faca|execute|executar|despache|despachar)\b",n):return None
        hits=[k for k,aliases in TASK_ALIASES.items() if k in TASK_NAMES and any(re.search(r"\b"+re.escape(a)+r"\b",n) for a in aliases)]
        numbers={"1":"mining","um":"mining","2":"motriz","dois":"motriz","3":"duplicates","tres":"duplicates","4":"megavisi","quatro":"megavisi"}
        for match in re.finditer(r"\b(?:tarefa|atividade) (1|2|3|4|um|dois|tres|quatro)\b",n):
            k=numbers[match.group(1)]
            if k not in hits:hits.append(k)
        contextual=bool(re.search(r"\b(?:essa tarefa|esta tarefa|essa atividade|dela|dele|ela|ele)\b",n)) and self.last_task is not None
        if not hits and not contextual and not re.search(r"\b(?:revisao|revisar|revisa|responsavel|quem resolve|quem cuida|a cargo de quem|depende de quem|aguardando|parado|parou|retid[oa]|bloquead[oa]|tarefa|atividade|projeto|proximo passo)\b",n):return None
        tasks=self._tasks()
        if not hits and (contextual or (self.last_task and n in ("por que esta parado","por que parou","porque esta aguardando","por que esta aguardando","o que bloqueia","o que falta resolver"))):hits=[self.last_task]
        if hits:
            found=[tasks[k] for k in hits if k in tasks]
            if len(hits)==1 and found:self.last_task=hits[0]
            report=task_report(found)
            missing=[TASK_NAMES.get(k,k) for k in hits if k not in tasks]
            if missing:report+="\n- Sem registro recente verificado para: "+", ".join(missing)+"."
        else:
            # A general review question describes every current activity, not an old last_task.
            report=task_report(list(tasks.values()))
        return self._reply("review_status",report,task_id=hits[0] if len(hits)==1 and hits[0] in tasks else None,verified_complete=False)
    def _local(self,raw):
        n=normalize(raw)
        n=re.sub(r"\bcomo ta\b","como esta",n)
        if not n or len(raw)>500 or any(ord(c)<32 for c in raw) or raw.lstrip().startswith(("#","/","!","{","[")) or re.search(r'[;&|<>\x60]',raw):
            return super().turn(raw)
        if self.pending:
            phrase="confirmo proposta "+self.pending["code"]
            if n==phrase and not raw.rstrip().endswith("?"):
                p=self.pending;self.pending=None
                # This local confirmation records a request for review, no activity/ring/command.
                return self._reply("proposal_confirmed","Pedido confirmado para revisão: "+TASK_NAMES[p["task_id"]]+". Nenhuma ação foi iniciada; o gerente precisa de escopo/capacidade autorizados.",task_id=p["task_id"])
            if n in ("nao","cancelar","cancela","desisto"):
                self.pending=None;return self._reply("proposal_cancelled","Proposta descartada. Nenhuma atividade foi criada.")
            if n in ("sim","ok","pode","manda ver","confirmo","beleza"):return self._reply("clarification","Para confirmar o registro da proposta, diga exatamente: "+phrase+".")
        hits=[k for k,aliases in TASK_ALIASES.items() if k in TASK_NAMES and any(re.search(r'\b'+re.escape(a)+r'\b',n) for a in aliases)]
        if re.fullmatch(r"(?:mostre|me mostre|qual|como esta|quanto tem|quanto sobra|consultar|verificar)(?: o| a| de| do| da)? (?:cpu|ram|memoria|espaco(?: em disco)?|disco e|recursos|computador)",n):
            r=self.source.resources()
            return self._reply("resources",f'CPU {r["cpu_pct"]:.1f}%; RAM livre {r["ram_gib"]:.1f} GiB; disco E livre {r["e_free_gib"]:.1f} GiB.' if r else "Telemetria recente indisponível. Não vou inventar valores.")
        if n in ("explique as atividades","me explica as atividades","o que cada atividade faz","explica o que esta fazendo","por que essas atividades","o que sao as tres atividades"):
            tasks=self._tasks();descriptions={"megavisi":"projeto supervisionado, com revisao cognitiva e recibos", "mining":"organiza e extrai conhecimento de arquivos autorizados; separa protegidos e retidos.",
                "motriz":"avalia ideias e contratos de motores, deduplica e valida antes de registrar/publicar com recibo.",
                "duplicates":"diagnostica imagens duplicadas por metadados; escopo e exclusão precisam de validação."}
            return self._reply("activities_explained",task_report(list(tasks.values()),descriptions))
        if n in ("historico dos pedidos","meus pedidos","nossos pedidos","o que eu pedi","o que pedi antes","historico da conversa"):
            rows=self.memory.rows()[-8:]
            return self._reply("history","Registros BIM desta conversa: "+"; ".join(str(x["intent"])+(f' ({TASK_NAMES[x["task_id"]]})' if x.get("task_id") else "") for x in rows) if rows else "Ainda não há pedidos registrados nesta memória.")
        if n in ("por que esta parado","por que parou","porque esta aguardando","por que esta aguardando","o que bloqueia","o que falta resolver") and self.last_task:
            tasks=self._tasks()
            if self.last_task in tasks:return self._task_reply(tasks[self.last_task])
        if re.match(r"^(?:o que e|como funciona|para que serve|me explica|qual a funcao de|como vejo|como consultar|como usar) ",n) and not UNSAFE.search(n):
            for name in sorted(GUIDES,key=len,reverse=True):
                if re.search(r'\b'+re.escape(name)+r'\b',n):return self._reply("guide",GUIDES[name],"catálogo BIM")
        if n in ("new api","xa","tem new api","new api funciona","new api esta integrado","xa esta integrado"):
            return self._reply("guide",GUIDES["new api"],"catálogo BIM")
        if re.match(r"^(?:quero|preciso|pode|por favor|crie|criar|adicione|adicionar|inicie|iniciar|retome|retomar|continue|continuar|faça|faca|verifique|verificar) ",n) and not UNSAFE.search(n):
            if len(hits)>1:return self._reply("clarification","Qual objetivo devo considerar primeiro: mineração, MOTRIZ ou duplicatas?")
            if len(hits)==1 and re.search(r"\b(?:crie|criar|adicione|adicionar|inicie|iniciar|retome|retomar|continue|continuar|faca)\b",n):
                self.last_task=hits[0];code=uuid.uuid4().hex[:6]
                self.pending={"task_id":hits[0],"code":code}
                return self._reply("proposal","Proposta consultiva para "+TASK_NAMES[hits[0]]+": verificar estado recente, causas, escopo e capacidades com recibo. Para registrar o pedido de revisão, diga: confirmo proposta "+code+". Nenhuma execução será disparada.",task_id=hits[0])
            if len(hits)==1 and re.search(r"\b(?:verifique|verificar|status|como|quanto)\b",n):
                self.last_task=hits[0];tasks=self._tasks()
                return self._task_reply(tasks[hits[0]]) if hits[0] in tasks else self._reply("status","Fonte atual indisponível.")
        return super().turn(n if n!=normalize(raw) and "?" not in raw and not UNSAFE.search(n) else raw)
    def turn(self,raw):
        reply=self.new_projects.turn(raw) if self.new_projects is not None else None
        if reply is None:reply=self._review_query(raw)
        if reply is None:reply=self.project_manager.turn(raw) if self.project_manager and isinstance(raw,str) else None
        if reply is None:reply=self._local(raw) if isinstance(raw,str) else super().turn(raw)
        if reply.get("intent")=="tasks":reply=dict(reply,message=task_report(list(self._tasks().values())))
        task=reply.get("task_id")
        if reply.get("intent","").startswith("rip_intake_"):task=None
        elif task not in TASK_NAMES:task=self.last_task if self.last_task in TASK_NAMES else None
        # Never persist raw text, model content or code/credentials.
        try:self.memory.append(reply["intent"],task,"pending" if reply["intent"]=="proposal" else "review_only" if reply["intent"]=="proposal_confirmed" else None)
        except OSError:pass
        return reply

def make_chat(stage,history,model_enabled=False):
    local=Path(os.environ["LOCALAPPDATA"])
    base=local/"Programs"/"CriaChatStudio"
    ccs=CCSMotor(base/"runtime-0.12.21-amd64/node.exe",base/"app-0.12.21/PROGRAMA_V1/web/motor.js",NODE_SHA,MOTOR_SHA)
    source=ActivitySource(stage)
    aliases=None
    if (HERE/"lab_aliases_private.json").exists():
        try:aliases=load_lab_alias_pack(HERE/"lab_aliases_private.json",LAB_SHA)
        except (OSError,ValueError):pass
    model=LoadedLocalModel(source) if model_enabled else None
    chat=Chat(ccs,source,History(history),model,aliases)
    chat.new_projects=NewProjectIntake(NativeRIP.installed())
    if model_enabled:chat.project_manager=ProjectManager(ProjectContext(stage),ManagerModel(source),history)
    return chat
