"""Observed BIM job presentation. No worker controls, no file deletion."""
from dataclasses import dataclass
import math,time
from companion_model import classify_status
from motriz_cycle import project_cycle,QUEUE_STATES

ACTIVE_PHASES={'running','starting','request_sent','pause_requested'}
QUEUE_STAGES=('descoberto','selecionado','melhorado','testado','aprovado','registrado')
def phase_kind(phase):
    if phase in ACTIVE_PHASES:return 'processing'
    if phase=='completed':return 'completed'
    if phase in ('held','error'):return 'error'
    if phase in ('paused','paused_supervision'):return 'paused'
    if phase.startswith('waiting_') or phase=='paused_recovery':return 'waiting_resources'
    return 'idle'

def _count(value):
    return value if type(value) is int and value>=0 else None

def _rows(rows):
    if not isinstance(rows,list):return {}
    out={}
    for row in rows:
        if isinstance(row,(list,tuple)) and len(row)>=2 and isinstance(row[0],str):
            v=_count(row[1])
            if v is not None:out[row[0]]=v
    return out

@dataclass(frozen=True)
class JobVisual:
    id:str
    short:str
    title:str
    phase:str
    mode:str='observed'
    fraction:float|None=None
    hold_fraction:float|None=None
    detail:str=''

@dataclass(frozen=True)
class Snapshot:
    state:str
    dirs_done:int|None=None
    dirs_pending:int|None=None
    dirs_hold:int|None=None
    extracted:int|None=None
    cpu_pct:float|None=None
    motriz:str='unknown'
    mining:str='unknown'
    published:int|None=None
    queue_total:int|None=None
    motriz_goal:str='unknown'
    motriz_backlog:int|None=None
    motriz_hold:int|None=None
    duplicates:str='waiting_validation'
    duplicate_detail:str='Aguardando fonte ou validação; somente acompanhamento, sem execução/exclusão.'
    @property
    def dirs_observed(self):
        if None in (self.dirs_done,self.dirs_pending,self.dirs_hold):return None
        return self.dirs_done+self.dirs_pending+self.dirs_hold
    @property
    def dir_fraction(self):
        total=self.dirs_observed
        return self.dirs_done/total if total else None
    @property
    def hold_fraction(self):
        total=self.dirs_observed
        return self.dirs_hold/total if total else None
    @property
    def rings(self):
        # Registry describes the exact three authorized presentation goals.
        # A future verified adapter may supply D, but no scanner is invoked here.
        return (
            JobVisual('lote50-e','E','Mineração E',self.mining,'observed',self.dir_fraction,self.hold_fraction),
            JobVisual('motriz-goal','M','Objetivo MOTRIZ',self.motriz_goal,'observed',detail='Rodada nativa: '+self.motriz),
            JobVisual('duplicate-images-e','D','Duplicatas de imagens E',self.duplicates,'consultive_only',detail=self.duplicate_detail),
        )
    @property
    def animated(self):
        return any(phase_kind(j.phase) in ('processing','completed') for j in self.rings)

def _motriz_goal(t,m):
    """Use the same conservative cycle projection as the proposed BIM backend."""
    cycle=project_cycle(m,t)
    q=cycle['queue_counts']
    hold=q['hold'] if q is not None else None
    unresolved=cycle['unresolved']
    return cycle['phase'],unresolved-hold if unresolved is not None and hold is not None else None,hold

def snapshot(status,now=None):
    """Use fresh observed counts only. D remains consultive without verified source."""
    if not isinstance(status,dict):return Snapshot('error')
    timestamp=status.get('updated')
    if type(timestamp) not in (int,float) or not math.isfinite(timestamp):return Snapshot('error')
    observed_now=time.time() if now is None else now
    if status.get('schema')!='bim-motriz-supervisor/1' or observed_now-timestamp>95 or timestamp>observed_now+5:
        return Snapshot('error')
    try:state,_=classify_status(status,now)
    except (TypeError,AttributeError,ValueError):return Snapshot('error')
    m=status.get('mining') or {};t=status.get('motriz') or {};r=status.get('resources') or {}
    if not all(isinstance(x,dict) for x in (m,t,r)):return Snapshot('error')
    dr=m.get('directory_progress');d=_rows(dr);f=_rows(m.get('file_status'))
    if isinstance(dr,list) and d and len(d)==len(dr) and set(d).issubset({'complete','pending','protected_hold'}):
        done=d.get('complete',0);pending=d.get('pending',0);hold=d.get('protected_hold',0)
    else:done=pending=hold=None
    cpu=r.get('cpu_pct')
    cpu=round(cpu,1) if type(cpu) in (int,float) and math.isfinite(cpu) and 0<=cpu<=100 else None
    q=t.get('queue_counts') or {};q=q if isinstance(q,dict) else {}
    goal,backlog,mhold=_motriz_goal(t,m)
    # Overall visual status also must not treat a completed round as end-to-end done.
    if state=='completed':state='waiting_resources' # D still awaits validated source
    return Snapshot(state,done,pending,hold,f.get('extracted'),cpu,str(t.get('phase','unknown')),
                    str(m.get('phase','unknown')),_count(q.get('publicado')),_count(t.get('queue_total')),
                    goal,backlog,mhold)

def short_count(n):
    if n is None:return '—'
    if n<1000:return str(n)
    if n<10000:return f'{n/1000:.1f}k'
    if n<1000000:return f'{n/1000:.0f}k'
    return f'{n/1000000:.1f}m'

PHASE_LABELS={'running':'em execução','starting':'iniciando','completed':'concluída',
              'waiting_cycle_review':'aguardando próxima rodada/revisão','waiting_validation':'aguardando validação',
              'waiting_cycle_evidence':'aguardando prova integral','waiting_mining':'aguardando mineração',
              'waiting_dependency':'aguardando mineração','waiting_resources':'aguardando recursos',
              'held':'revisão necessária','error':'erro','paused':'pausada','unknown':'não confirmado'}
def format_hover(s):
    def n(v):return '—' if v is None else f'{v:,}'.replace(',','.')
    cpu='—' if s.cpu_pct is None else f'{s.cpu_pct:.1f}%'
    phase=lambda p:PHASE_LABELS.get(p,p)
    return (f'E — Inventário observado: {n(s.dirs_done)}/{n(s.dirs_observed)} pastas; {n(s.dirs_hold)} protegidas. '
            f'Extraídos: {n(s.extracted)}. CPU: {cpu}.\n'
            f'M — Objetivo {phase(s.motriz_goal)}; rodada {phase(s.motriz)}. '
            f'Em fila: {n(s.motriz_backlog)}; holds: {n(s.motriz_hold)}; publicados: {n(s.published)}/{n(s.queue_total)}.\n'
            f'D — {s.duplicate_detail}')
