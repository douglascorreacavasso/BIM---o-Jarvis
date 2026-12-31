"""BIM conversational front-end: CCS deterministic routing; D29 owns authority.

No scheduler, network, model startup, shell, file mutation, execution or learning.
A trusted host provisions explicit adapters and a session for a single audience.
Only fixed read-only metadata and authorized D29 strings are forwarded.
"""
from __future__ import annotations
import hashlib
import json
import math
import re
import subprocess
import time
import unicodedata
from pathlib import Path
from dataclasses import dataclass

def normalize(s):
    s=unicodedata.normalize('NFD',s.casefold())
    s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    return ' '.join(re.sub(r'[^a-z0-9 ]',' ',s).split())

SOCIAL={
    'greeting':{'oi','ola','bom dia','boa tarde','boa noite','e ai','opa','tudo bem','como vai'},
    'thanks':{'obrigado','obrigada','valeu','muito obrigado','muito obrigada','de nada'},
    'farewell':{'tchau','ate logo','ate mais'},
    'ack':{'ok','certo','beleza','entendi','perfeito','sim','por favor'},
}
SOCIAL_PATTERNS={
 'greeting':re.compile(r'^(?:oi|ola|opa|e ai|fala|salve|bom dia|boa tarde|boa noite)(?: (?:tudo bem|tudo bom|beleza|como vai|como voce esta|como esta|como vai voce|tudo certo|tudo tranquilo|prazer))?$|^(?:tudo bem|tudo bom|como vai|como voce esta|como esta|tudo certo|tudo tranquilo|prazer em conhecer)(?: com voce)?$'),
 'thanks':re.compile(r'^(?:(?:muito )?obrigad[oa]|valeu|agradeco|grato|grata|brigad[oa]|vlw)(?: (?:pela ajuda|por ajudar|por isso|mesmo|muito|demais|por tudo))?$|^(?:de nada|imagina|por nada|nao ha de que)$'),
 'farewell':re.compile(r'^(?:tchau|ate logo|ate mais|ate breve|ate amanha|ate depois|te vejo depois|falou|boa noite)(?: (?:se cuida|um abraco|abracos))?$'),
 'ack':re.compile(r'^(?:ok|certo|beleza|entendi|perfeito|sim|ta bom|tudo bem|tudo certo|combinado|entendido|show|legal|bacana|maravilha|pode deixar|por favor|blz|beleza entendi|ok entendi|esta bem)$'),
}
def social_class(text):
    for name,pattern in SOCIAL_PATTERNS.items():
        if pattern.fullmatch(text):return name
    return None

ALIASES={
    **{s:c for c,ss in SOCIAL.items() for s in ss},
    **{s:'help' for s in ['ajuda','o que voce faz','como voce funciona','como posso usar voce','como funciona o bim']},
    **{s:'tasks' for s in ['minhas tarefas','quais tarefas','quais atividades','lista de atividades','o que esta fazendo','quais trabalhos estao em andamento','estado das atividades']},
    **{s:'tools' for s in ['quais programas','quais ferramentas','lista de programas','catalogo de ferramentas','o que voce conhece de programas','quais motores voce usa']},
    **{s:'history' for s in ['historico','historico de atividades','o que terminou','quais tarefas terminaram','o que ja foi feito']},
    **{s:'computer' for s in ['como vejo o espaco em disco','como vejo a memoria','como consultar arquivos','como vejo os processos','o que e cpu','o que e ram']},
}
TASK_ALIASES={
    'mining': ['mineracao','mineracao do disco e','lote50','lote 50','minerador'],
    'motriz': ['motriz','fabrica de motores','ciclo motriz'],
    'duplicates':['duplicatas','imagens duplicadas','deduplicacao','limpeza de imagens'],
    'd29':['missao','busca por linhas','busca do arquivo','tarefa de arquivo'],
}
STATUSES={'running','inventory_in_progress','extracting','processing','active','completed','failed','cancelled','waiting_resources','waiting_cycle_review','waiting','hold','paused','not_admitted','unknown'}
STATE_PT={'running':'em execução','inventory_in_progress':'inventariando','extracting':'extraindo','processing':'processando','active':'ativa','completed':'concluída','failed':'falhou','cancelled':'cancelada','waiting_resources':'aguardando recursos','waiting_cycle_review':'aguardando revisão do ciclo','waiting':'aguardando','hold':'retida para revisão','paused':'em pausa','not_admitted':'não admitida','unknown':'sem confirmação'}
TOOLS={
    'BIM':'gerência, agenda e registro das atividades',
    'CCS':'estrutura de diálogo e reconhecimento determinístico de intenções',
    'ÍMPETO':'continuidade das missões explicitamente autorizadas',
    'EXEGESE':'tradução de intenções em operações verificáveis',
    'Executor Universal':'execução de capacidades limitadas e recibos',
    'CAIN':'alternativas consultivas; não executa nem autoriza',
    'MOTRIZ':'avaliação e catálogo de motores',
}
# Never normalize negation out of a task. Never translate "sim" to an approval.
D29_GOAL=re.compile(r'^(?:quero |preciso |por favor )?(?:localizar|encontrar|procurar|ache|encontre|localize) (?:um |o )?arquivo(?: com (?:pelo menos |no minimo )?[0-9]{1,5} linhas)?$')
D29_SLOT=re.compile(r'^[0-9]{1,5}(?: linhas)?$')
UNSAFE=re.compile(r'\b(?:apague|delet\w*|exclu\w*|formate|formatar|execute|executar|instal\w*|desinstal\w*|mate|encerre|deslig\w*|reinic\w*|envie|publique|upload|sudo|powershell|cmd|script|senha|token|credencial|segredo|ner\w*el)\b')
MUTATION=re.compile(r'\b(?:crie|criar|adicione|adicionar|inicie|iniciar|comece|comecar|rode|rodar|mude|alter\w*|pause|pausar|retome|retomar|cancele|cancelar|confirme|confirmar)\b')
STATUS_QUERY=re.compile(r'\b(?:status|progresso|como (?:esta|vai|andam|estao)|quanto falta|terminou|concluiu|resultado|andamento|situacao)\b')
@dataclass(frozen=True)
class Task:
    id: str
    label: str
    state: str
    detail: str = ''
    age_s: float|None = None
    verified_complete: bool = False

def safe_task(t):
    # Metadata objects provided by trusted host; no paths or arbitrary text.
    if not isinstance(t,Task) or t.id not in TASK_ALIASES or t.state not in STATUSES:
        return None
    if t.age_s is not None and (not math.isfinite(t.age_s) or t.age_s<0 or t.age_s>150):
        return Task(t.id,t.label,'unknown','registro desatualizado',t.age_s,False)
    if t.state=='completed' and not t.verified_complete:
        return Task(t.id,t.label,'waiting_cycle_review',t.detail,t.age_s,False)
    return t

def _int(x):
    return x if type(x) is int and 0<=x<=10**10 else None

class BIMMetadata:
    """Read only an explicitly configured status JSON file, no corpus or arbitrary paths."""
    def __init__(self,status_path,now=time.time): self.path=Path(status_path); self.now=now
    def __call__(self):
        try:
            if self.path.is_symlink() or not self.path.is_file() or self.path.stat().st_size>100_000: return []
            s=json.loads(self.path.read_text(encoding='utf-8'))
            if s.get('schema')!='bim-motriz-supervisor/1': return []
            age=self.now()-float(s['updated'])
            m=s.get('mining',{}); w=s.get('motriz',{})
            counts={pair[0]:_int(pair[1]) for pair in m.get('directory_progress',[]) if isinstance(pair,list) and len(pair)==2 and pair[0] in ('complete','pending','protected_hold')}
            tally=w.get('queue_counts',{}); discovered=_int(tally.get('descoberto')); holds=_int(tally.get('hold'))
            return [
             Task('mining','Mineração E',m.get('worker_state','unknown') if m.get('worker_state') in STATUSES else 'unknown',
                  '; '.join(f'{v} {k}' for k,v in [('pastas completas',counts.get('complete')),('pendentes',counts.get('pending')),('protegidas',counts.get('protected_hold'))] if v is not None),age,False),
             Task('motriz','Ciclo MOTRIZ','waiting_cycle_review' if w.get('verified_state')=='completed' and (discovered or holds or w.get('phase')=='completed') else (w.get('verified_state') if w.get('verified_state') in STATUSES else 'unknown'),
                  '; '.join(f'{v} {k}' for k,v in [('descobertas',discovered),('retidas',holds)] if v is not None)+'; rodada não comprova ciclo inteiro',age,False),
             Task('duplicates','Duplicatas E','unknown','fonte de progresso não verificada',age,False)]
        except (OSError,ValueError,TypeError,KeyError,AttributeError): return []

class CCSMotor:
    """Invoke exact installed CCS interpreter/motor only, with an immutable trusted pin."""
    def __init__(self,node,motor,node_sha,motor_sha,runner=None):
        self.node=Path(node); self.motor=Path(motor); self.runner=Path(runner or Path(__file__).with_name('ccs_bim_route.cjs'))
        self.node_sha=node_sha.lower(); self.motor_sha=motor_sha.lower()
        for p,d in [(self.node,self.node_sha),(self.motor,self.motor_sha)]:
            if not p.is_absolute() or p.is_symlink() or not p.is_file() or not re.fullmatch('[a-f0-9]{64}',d) or hashlib.sha256(p.read_bytes()).hexdigest()!=d:
                raise ValueError('CCS não verificado')
        self._stats=[(p.stat().st_size,p.stat().st_mtime_ns) for p in (self.node,self.motor)]
    def intent(self,text,aliases):
        try:
            if self._stats!=[(p.stat().st_size,p.stat().st_mtime_ns) for p in (self.node,self.motor)]: return None
            kwargs={'creationflags':getattr(subprocess,'CREATE_NO_WINDOW',0)} if hasattr(subprocess,'CREATE_NO_WINDOW') else {}
            p=subprocess.run([str(self.node),str(self.runner)],input=json.dumps({'text':text,'aliases':aliases,'motor':str(self.motor),'sha':self.motor_sha}),encoding='utf-8',capture_output=True,timeout=3,check=True,**kwargs)
            r=json.loads(p.stdout)
            if r.get('engine')=='CCS.motor.js' and r.get('intent') in set(aliases.values())|{'unknown'}: return r['intent']
        except (OSError,ValueError,subprocess.SubprocessError): pass
        return None

def lab_social_aliases(file,expected_sha):
    """Optional local-only generic vocabulary from the independently authorized LAB.
    No corpus content emitted; exact hash; no names, stories, training or redistribution.
    """
    p=Path(file)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>2_000_000: raise ValueError('Arquivo LAB inválido')
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected_sha.lower(): raise ValueError('LAB não verificado')
    obj=json.loads(data)
    phrases=obj.get('frases') if isinstance(obj,dict) else None
    if not isinstance(phrases,list) or len(phrases)>20_000: raise ValueError('Formato LAB inválido')
    aliases={}
    for s in phrases:
        if isinstance(s,str) and len(s)<64:
            n=normalize(s); label=social_class(n)
            if label: aliases[n]=label
    return aliases

def load_lab_alias_pack(file,expected_sha):
    p=Path(file)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>20_000:raise ValueError('Pacote LAB inválido')
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected_sha.lower():raise ValueError('Pacote LAB divergente')
    obj=json.loads(data)
    if obj.get('schema')!='bim-lab-social-aliases/1' or not isinstance(obj.get('aliases'),dict):raise ValueError('Schema LAB inválido')
    a=obj['aliases']
    if len(a)>300 or any(not isinstance(k,str) or len(k)>=64 or social_class(k)!=v for k,v in a.items()):raise ValueError('Vocabulário LAB inseguro')
    return a

class Conversation:
    def __init__(self,ccs,task_provider=lambda:[],manager=None,model=None,lab_aliases=None):
        self.ccs=ccs; self.task_provider=task_provider; self.manager=manager; self.model=model
        self.aliases=dict(ALIASES)
        for k,v in (lab_aliases or {}).items():
            if isinstance(k,str) and len(k)<64 and social_class(k)==v:self.aliases[k]=v
        self.phase='objective'; self.last_task=None; self.activity=None
    def _reply(self,kind,message,source='BIM',**extra):
        return {'intent':kind,'message':message,'source':source,'activity':None,**extra}
    def _tasks(self):
        try: raw=self.task_provider()
        except Exception: raw=[]
        out={}
        if isinstance(raw,(list,tuple)):
            for item in raw[:20]:
                t=safe_task(item)
                if t:out[t.id]=t
        return out
    def _task_reply(self,t):
        suffix=f' ({t.detail})' if t.detail else ''
        return self._reply('status',f'{t.label}: {STATE_PT[t.state]}{suffix}.',task_id=t.id,verified_complete=t.verified_complete)
    def _manager(self,raw):
        if self.manager is None:return self._reply('clarification','Nenhuma missão foi provisionada neste perfil. Posso preparar uma proposta, mas não executar.')
        try:r=self.manager.route({'text':raw})
        except (ValueError,PermissionError,RuntimeError):
            self.phase='objective';return self._reply('clarification','O gerente não validou a sessão ou a revisão. Nenhuma autorização adicional foi criada.')
        if not isinstance(r,dict) or not isinstance(r.get('message'),str):return self._reply('clarification','Resposta do gerente inválida; não declarei execução.')
        if r.get('phase') in ('objective','clarify','review','admitted'): self.phase=r['phase']
        a=r.get('activity')
        if isinstance(a,dict) and isinstance(a.get('id'),str) and a.get('state') in STATUSES and r.get('status')!='not_admitted':
            # Activity ID/ring only comes from the real trusted manager, never model output.
            self.activity={k:a[k] for k in ('id','label','state','ring','receipts','objective_verified','replans') if k in a}
            self.last_task='d29';self.phase='admitted'
        elif r.get('status')=='not_admitted' and r['message'].startswith('Proposta cancelada'):self.phase='objective'
        return self._reply('manager',r['message'],'D29',activity=self.activity if r.get('status')!='not_admitted' else None,phase=self.phase,review=r.get('review'),status=r.get('status'))
    def turn(self,raw):
        if not isinstance(raw,str) or not raw.strip() or len(raw)>500 or any(ord(c)<32 for c in raw):
            return self._reply('clarification','Escreva uma solicitação curta em texto.')
        n=normalize(raw)
        if not n or raw.lstrip().startswith(('#','/','!','{','[')) or re.search(r'[;&|<>\x60]',raw):
            return self._reply('blocked','Comandos diretos não são aceitos nesta conversa. Descreva seu objetivo.')
        if n=='confirmo impeto' and not raw.rstrip().endswith('?') and self.phase=='review':
            return self._manager(raw) # exact user words, never synthesized
        if n=='confirmo impeto' and self.phase=='admitted':
            return self._manager('status')  # no second admission
        if n in ('nao','cancelar','cancele') and self.phase in ('clarify','review'):
            return self._manager(raw) if n in ('nao','cancelar') else self._reply('clarification','Para descartar a proposta, diga “não” ou “cancelar”.')
        if UNSAFE.search(n):
            return self._reply('blocked','Essa operação não está disponível no perfil atual. Posso discutir um plano de forma consultiva, sem executar.')
        if self.phase=='clarify' and D29_SLOT.fullmatch(n):
            return self._manager(raw)
        if self.phase=='review' and (social_class(n)=='ack' or n in ('pode','manda ver','confirmo','pode iniciar','confirmo impeto')):
            return self._reply('clarification','Ainda não autorizei nada. Revise a proposta e confirme especificamente, ou diga não.')
        if D29_GOAL.fullmatch(n) and not raw.rstrip().endswith('?') and self.phase!='review':
            return self._manager(raw)
        if MUTATION.search(n):
            return self._reply('proposal','Posso ajudar a definir a atividade. Qual objetivo e escopo autorizado? Ainda não criei tarefa nem executei.')
        # Tasks and history from trusted, scoped metadata; no fabricated completion or percent.
        hits=[k for k,aliases in TASK_ALIASES.items() if any(re.search(r'\b'+re.escape(a)+r'\b',n) for a in aliases)]
        if (STATUS_QUERY.search(n) or n=='status') and n not in self.aliases:
            if not hits and re.search(r'\b(?:isso|essa|esta|ela|ele|dela|dele|e agora)\b',n) and self.last_task: hits=[self.last_task]
            if len(hits)>1:return self._reply('clarification','Você quer saber de qual atividade?')
            if hits==['d29'] and self.manager:return self._manager('status') # read-only, no authorization
            tasks=self._tasks()
            if n=='status' and not tasks and self.manager:return self._manager(raw)
            if hits:
                self.last_task=hits[0]
                if hits[0] in tasks:return self._task_reply(tasks[hits[0]])
                return self._reply('status','Ainda não tenho uma fonte verificada para essa atividade.')
            if self.last_task and self.last_task in tasks:return self._task_reply(tasks[self.last_task])
            return self._reply('clarification','Qual atividade: mineração E, MOTRIZ ou duplicatas E?')
        intent=self.ccs.intent(n,self.aliases)
        if intent is None:
            return self._reply('unavailable','O motor CCS não respondeu ou mudou de versão. Não tentei executar nada.','CCS indisponível')
        if intent in ('greeting','thanks','farewell','ack','help','computer'):
            messages={'greeting':'Oi! Como posso ajudar hoje?','thanks':'De nada!','farewell':'Até mais!','ack':'Entendi. Se quiser, podemos continuar.','help':'Posso consultar atividades, explicar ferramentas e preparar objetivos para revisão. Não executo comandos arbitrários.','computer':'Posso explicar como consultar arquivos, processos, RAM ou espaço, sem executar comandos. Qual informação você precisa?'}
            return self._reply(intent,messages[intent],'CCS.motor.js')
        if intent=='tools':
            return self._reply(intent,'Papéis previstos no catálogo: '+'; '.join(f'{k}: {v}' for k,v in TOOLS.items())+'. Disponibilidade operacional exige validação.','CCS.motor.js')
        if intent in ('tasks','history'):
            tasks=list(self._tasks().values())
            if intent=='history': tasks=[t for t in tasks if t.verified_complete]
            return self._reply(intent,('; '.join(f'{t.label}: {STATE_PT[t.state]}' for t in tasks) if tasks else 'Sem registros verificados para responder.')+'.','CCS.motor.js')
        # Never include raw histories, paths or arbitrary task labels in model context.
        if self.model:
            context={'question':raw,'scope':'consultivo apenas','tasks':[{'id':t.id,'state':t.state} for t in self._tasks().values()],'last_task':self.last_task}
            try: advice=self.model(context)
            except Exception: advice=None
            if isinstance(advice,str) and advice.strip() and len(advice)<1200:
                return self._reply('fallback','Sugestão consultiva, sem ação: '+advice,'modelo local')
        return self._reply('fallback','Não reconheci essa situação com segurança, e o modelo consultivo não está disponível. Pode explicar o objetivo com mais detalhes?','abstenção')
