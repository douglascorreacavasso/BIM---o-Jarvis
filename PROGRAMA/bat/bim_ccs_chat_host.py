"""BIM CCS conversation host: local, scoped, consultative, no arbitrary execution."""
from pathlib import Path
import json,math,os,re,time,threading,uuid,urllib.request
from bim_ccs_conversation import (Conversation,Task,BIMMetadata,CCSMotor,normalize,
    load_lab_alias_pack,UNSAFE,STATUS_QUERY,TASK_ALIASES,STATE_PT,TOOLS)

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
 "ram":"RAM � a mem�ria usada pelos programas. No Windows, abra o Gerenciador de Tarefas, Desempenho > Mem�ria.",
 "cpu":"CPU � o processador. O Gerenciador de Tarefas mostra utiliza��o e processos. Esta conversa s� consulta a telemetria do BIM.",
 "disco":"No Explorador, Este Computador mostra a capacidade e o espa�o livre. Eu posso ler o espa�o E observado pelo supervisor.",
 "arquivos":"Use o Explorador para consultar arquivos. Para uma opera��o no BIM, descreva a pasta e o objetivo; uma proposta n�o concede acesso.",
 "processos":"O Gerenciador de Tarefas lista os processos. N�o encerro processos por conversa. Posso mostrar a supervis�o atual.",
 "gpu":"GPU acelera tarefas compat�veis. N�o inicio treinamento, n�o altero drivers e n�o afirmo uso de GPU sem medi��o.",
 "github":"GitHub guarda vers�es de c�digo. O BIM n�o publica automaticamente sem comprovantes, autoriza��o e controle de licen�a.",
 "new api":"New API � um projeto de engenharia de API, mas n�o h� runtime/adaptador homologado dispon�vel neste perfil. N�o posso acion�-lo.",
 "xa":"N�o h� adaptador XA/New API homologado neste perfil.",
 "executor":"Executor Universal executa capacidades tipadas com escopo e recibo, n�o comandos arbitr�rios.",
 "impeto":"�MPETO organiza continuidade e replanejamento; uma a��o precisa de miss�o e autoriza��o espec�ficas.",
 "exegese":"EXEGESE traduz uma inten��o validada em capacidade tipada, sem conceder autoriza��o.",
 "cain":"CAIN prop�e alternativas criativas; propostas n�o s�o execu��o.",
 "ccs":"CCS reconhece inten��es usuais sem depender de modelo. Se n�o reconhecer, o BIM pede contexto ou usa apenas modelo local dispon�vel.",
 "motriz":"MOTRIZ cataloga e valida motores; rodada nativa conclu�da n�o significa objetivo geral conclu�do."}
TASK_NAMES={"mining":"Minera��o E","motriz":"Ciclo MOTRIZ","duplicates":"Duplicatas E"}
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
def positive(x):
    return type(x) is int and 0<=x<=10**10
class ActivitySource:
    def __init__(self,stage,now=time.time):self.stage=Path(stage);self.now=now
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
        mining=m.get("phase","unknown"); mining= mining if mining in VALID_STATES else "unknown"
        motriz=w.get("phase","unknown"); motriz=motriz if motriz in VALID_STATES else "unknown"
        if motriz=="completed":motriz="waiting_cycle_review"
        result=[Task("mining",TASK_NAMES["mining"],mining,"; ".join(f'{v} {k}' for k,v in [("pastas completas",counts.get("complete")),("pendentes",counts.get("pending")),("protegidas",counts.get("protected_hold"))] if v is not None),age,False),
                Task("motriz",TASK_NAMES["motriz"],motriz,"; ".join(vals)+"; ciclo n�o conclu�do",age,False)]
        mp=read_local(self.stage/"motriz-proactivity.json")
        if (fresh(mp,now,370) and mp.get("schema")=="bim-motriz-proactivity/1" and mp.get("supervisor_pid")==s.get("pid")
            and mp.get("native_actions")==0 and mp.get("dispatch_authorized") is False and mp.get("publication_authorized") is False):
            extra=[]
            if positive(mp.get("indexed_candidates")):extra.append(f'{mp["indexed_candidates"]} declara��es indexadas')
            if positive(mp.get("shape_compatible")):extra.append(f'{mp["shape_compatible"]} formas compat�veis')
            if positive(mp.get("campaign_remaining")) and mp["campaign_remaining"]==0:extra.append("campanha esgotada")
            t=result[-1];result[-1]=Task(t.id,t.label,t.state,t.detail+"; "+"; ".join(extra),t.age_s,False)
        d=read_local(self.stage/"duplicate-diagnosis.json")
        if (fresh(d,now,370) and d.get("schema")=="bim-duplicate-diagnosis/1" and d.get("supervisor_pid")==s.get("pid")
            and all(d.get(k)==0 for k in ("source_changes","files_opened","removed","hashes")) and d.get("recursive") is False):
            phase="waiting" if d.get("requires_review") is True else "unknown"
            result.append(Task("duplicates",TASK_NAMES["duplicates"],phase,"diagn�stico por metadados; requer valida��o de escopo; nenhuma exclus�o",age,False))
        else:result.append(Task("duplicates",TASK_NAMES["duplicates"],"unknown","diagn�stico atual n�o comprovado",age,False))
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
            result=self.request("/api/generate",{"model":models[0],"prompt":"Responda em portugu�s, apenas sugest�o consultiva, sem comandos, a��es ou alegar execu��o. Contexto limitado: "+json.dumps(ctx,ensure_ascii=False),"stream":False,"options":{"num_predict":120,"temperature":0.2}})
        answer=result.get("response")
        return answer if isinstance(answer,str) and 0<len(answer)<1200 else None

class Chat(Conversation):
    """CCS lexical routes first; explicit proposals never create a false activity."""
    def __init__(self,ccs,source,memory,model=None,lab_aliases=None,manager=None):
        super().__init__(ccs,source,manager,model,lab_aliases)
        self.source=source;self.memory=memory;self.aliases.update(EXTRA_ALIASES)
        self.pending=None
        for entry in reversed(memory.rows()):
            if entry.get("task_id") in TASK_NAMES:self.last_task=entry["task_id"];break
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
                return self._reply("proposal_confirmed","Pedido confirmado para revis�o: "+TASK_NAMES[p["task_id"]]+". Nenhuma a��o foi iniciada; o gerente precisa de escopo/capacidade autorizados.",task_id=p["task_id"])
            if n in ("nao","cancelar","cancela","desisto"):
                self.pending=None;return self._reply("proposal_cancelled","Proposta descartada. Nenhuma atividade foi criada.")
            if n in ("sim","ok","pode","manda ver","confirmo","beleza"):return self._reply("clarification","Para confirmar o registro da proposta, diga exatamente: "+phrase+".")
        hits=[k for k,aliases in TASK_ALIASES.items() if k in TASK_NAMES and any(re.search(r'\b'+re.escape(a)+r'\b',n) for a in aliases)]
        if re.fullmatch(r"(?:mostre|me mostre|qual|como esta|quanto tem|quanto sobra|consultar|verificar)(?: o| a| de| do| da)? (?:cpu|ram|memoria|espaco(?: em disco)?|disco e|recursos|computador)",n):
            r=self.source.resources()
            return self._reply("resources",f'CPU {r["cpu_pct"]:.1f}%; RAM livre {r["ram_gib"]:.1f} GiB; disco E livre {r["e_free_gib"]:.1f} GiB.' if r else "Telemetria recente indispon�vel. N�o vou inventar valores.")
        if n in ("explique as atividades","me explica as atividades","o que cada atividade faz","explica o que esta fazendo","por que essas atividades","o que sao as tres atividades"):
            tasks=self._tasks();descriptions={"mining":"organiza e extrai conhecimento de arquivos autorizados; separa protegidos e retidos.",
                "motriz":"avalia ideias e contratos de motores, deduplica e valida antes de registrar/publicar com recibo.",
                "duplicates":"diagnostica imagens duplicadas por metadados; escopo e exclus�o precisam de valida��o."}
            return self._reply("activities_explained","\n".join(f'{TASK_NAMES[k]}: {descriptions[k]} Estado: {STATE_PT[tasks[k].state] if k in tasks else "sem confirma��o"}.' for k in TASK_NAMES))
        if n in ("historico dos pedidos","meus pedidos","nossos pedidos","o que eu pedi","o que pedi antes","historico da conversa"):
            rows=self.memory.rows()[-8:]
            return self._reply("history","Registros BIM desta conversa: "+"; ".join(str(x["intent"])+(f' ({TASK_NAMES[x["task_id"]]})' if x.get("task_id") else "") for x in rows) if rows else "Ainda n�o h� pedidos registrados nesta mem�ria.")
        if n in ("por que esta parado","por que parou","porque esta aguardando","por que esta aguardando","o que bloqueia","o que falta resolver") and self.last_task:
            tasks=self._tasks()
            if self.last_task in tasks:return self._task_reply(tasks[self.last_task])
        if re.match(r"^(?:o que e|como funciona|para que serve|me explica|qual a funcao de|como vejo|como consultar|como usar) ",n) and not UNSAFE.search(n):
            for name in sorted(GUIDES,key=len,reverse=True):
                if re.search(r'\b'+re.escape(name)+r'\b',n):return self._reply("guide",GUIDES[name],"cat�logo BIM")
        if n in ("new api","xa","tem new api","new api funciona","new api esta integrado","xa esta integrado"):
            return self._reply("guide",GUIDES["new api"],"cat�logo BIM")
        if re.match(r"^(?:quero|preciso|pode|por favor|crie|criar|adicione|adicionar|inicie|iniciar|retome|retomar|continue|continuar|fa�a|faca|verifique|verificar) ",n) and not UNSAFE.search(n):
            if len(hits)>1:return self._reply("clarification","Qual objetivo devo considerar primeiro: minera��o, MOTRIZ ou duplicatas?")
            if len(hits)==1 and re.search(r"\b(?:crie|criar|adicione|adicionar|inicie|iniciar|retome|retomar|continue|continuar|faca)\b",n):
                self.last_task=hits[0];code=uuid.uuid4().hex[:6]
                self.pending={"task_id":hits[0],"code":code}
                return self._reply("proposal","Proposta consultiva para "+TASK_NAMES[hits[0]]+": verificar estado recente, causas, escopo e capacidades com recibo. Para registrar o pedido de revis�o, diga: confirmo proposta "+code+". Nenhuma execu��o ser� disparada.",task_id=hits[0])
            if len(hits)==1 and re.search(r"\b(?:verifique|verificar|status|como|quanto)\b",n):
                self.last_task=hits[0];tasks=self._tasks()
                return self._task_reply(tasks[hits[0]]) if hits[0] in tasks else self._reply("status","Fonte atual indispon�vel.")
        return super().turn(n if n!=normalize(raw) and "?" not in raw and not UNSAFE.search(n) else raw)
    def turn(self,raw):
        reply=self._local(raw) if isinstance(raw,str) else super().turn(raw)
        task=reply.get("task_id")
        if task not in TASK_NAMES:task=self.last_task if self.last_task in TASK_NAMES else None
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
    return Chat(ccs,source,History(history),model,aliases)
