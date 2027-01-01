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
    if phase in ('paused','paused_supervision','transferred'):return 'paused'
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
    duplicate_mode:str='consultive_only'
    motriz_detail:str=''
    megavisi_phase:str|None=None
    megavisi_detail:str=''
    files_done:int|None=None
    files_pending:int|None=None
    files_hold:int|None=None
    files_review:int|None=None
    files_unsupported:int|None=None
    files_protected:int|None=None
    files_duplicate_ref:int|None=None
    dirs_error:int|None=None
    @property
    def files_classified(self):
        return self.files_done+self.files_hold if self.files_done is not None and self.files_hold is not None else None
    mining_basis:str='directory_inventory'
    @property
    def files_observed(self):
        if None in (self.files_done,self.files_pending,self.files_hold):return None
        return self.files_done+self.files_pending+self.files_hold
    @property
    def mining_fraction(self):
        if self.mining_basis=='file_processing':
            n=self.files_observed
            return self.files_done/n if n else None
        return self.dir_fraction
    @property
    def mining_hold_fraction(self):
        if self.mining_basis=='file_processing':
            n=self.files_observed
            return self.files_hold/n if n else None
        return self.hold_fraction
    @property
    def dirs_observed(self):
        if None in (self.dirs_done,self.dirs_pending,self.dirs_hold):return None
        return self.dirs_done+self.dirs_pending+self.dirs_hold+(self.dirs_error or 0)
    @property
    def dir_fraction(self):
        total=self.dirs_observed
        return self.dirs_done/total if total else None
    @property
    def hold_fraction(self):
        total=self.dirs_observed
        return (self.dirs_hold+(self.dirs_error or 0))/total if total else None
    @property
    def rings(self):
        # Registry includes only explicit authorized objectives; V comes from validated receipt.
        # A future verified adapter may supply D, but no scanner is invoked here.
        jobs=(
            JobVisual('lote50-e','E','Mineração E',self.mining,self.mining_basis,self.mining_fraction,self.mining_hold_fraction,detail='Arquivos: extraidos/referencias, pendentes, retidos sem extração; passagem terminal não é absorção integral' if self.mining_basis=='file_processing' else 'Inventario de pastas; nao equivale a extracao'),
            JobVisual('motriz-goal','M','Objetivo MOTRIZ',self.motriz_goal,'observed',detail=self.motriz_detail or 'Rodada nativa: '+self.motriz),
            JobVisual('duplicate-images-e','D','Duplicatas de imagens E',self.duplicates,self.duplicate_mode,detail=self.duplicate_detail),
        )
        if self.megavisi_phase is not None:
            jobs+=(JobVisual('megavisi-development','V','MegaVisi',self.megavisi_phase,'rip_phase1_preflight',detail=self.megavisi_detail),)
        return jobs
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
    m0=status.get('mining') or {};t0=status.get('motriz') or {}
    if type(status.get('enabled')) is not bool or not isinstance(m0,dict) or not isinstance(t0,dict) or not isinstance(m0.get('phase','unknown'),str) or not isinstance(t0.get('phase','unknown'),str):return Snapshot('error')
    try:state,_=classify_status(status,now)
    except (TypeError,AttributeError,ValueError):return Snapshot('error')
    m=status.get('mining') or {};t=status.get('motriz') or {};r=status.get('resources') or {}
    if not all(isinstance(x,dict) for x in (m,t,r)):return Snapshot('error')
    dr=m.get('directory_progress');d=_rows(dr);f=_rows(m.get('file_status'))
    if isinstance(dr,list) and d and len(d)==len(dr) and set(d).issubset({'complete','pending','protected_hold','error'}):
        done=d.get('complete',0);pending=d.get('pending',0);hold=d.get('protected_hold',0);derror=d.get('error',0)
    else:done=pending=hold=derror=None
    # Worker receipts distinguish inventory from actual extraction. Never equate them.
    allowed_files={'pending','extracted','duplicate_extracted_reference','budget_hold','changed_or_error_hold','content_hold','partial_static_hold','partial_visual_hold','protected_content_hold','protected_hold','too_large_hold','unsupported_hold','error'}
    file_rows=m.get('file_status')
    valid_files=isinstance(file_rows,list) and bool(f) and len(f)==len(file_rows) and set(f)<=allowed_files
    fdone=f.get('extracted',0)+f.get('duplicate_extracted_reference',0) if valid_files else None
    fpending=f.get('pending',0) if valid_files else None
    fhold=sum(v for k,v in f.items() if k.endswith('_hold') or k=='error') if valid_files else None
    # Protected/unsupported are intentionally excluded; other holds still need review.
    freview=sum(v for k,v in f.items() if (k.endswith('_hold') or k=='error') and k not in ('protected_hold','protected_content_hold','unsupported_hold')) if valid_files else None
    funsupported=f.get('unsupported_hold',0) if valid_files else None
    fprotected=f.get('protected_hold',0)+f.get('protected_content_hold',0) if valid_files else None
    fdup=f.get('duplicate_extracted_reference',0) if valid_files else None
    worker=m.get('worker_state')
    basis='file_processing' if worker in ('processing','processing_checkpoint','extraction_pass_terminal') or (worker=='waiting_resources' and pending==0) else 'directory_inventory'
    mining=str(m.get('phase','unknown'))
    if mining=='completed':
        basis='file_processing'
        if worker!='extraction_pass_terminal' or pending is None or fpending is None: mining='waiting_cycle_evidence'
        elif pending or fpending or freview or derror: mining='waiting_cycle_review'
        elif fhold or hold: mining='waiting_terminal_exclusions'
        # Scope says every hold is unmined. A terminal pass and excluded files are not a fully green completion.
    cpu=r.get('cpu_pct')
    cpu=round(cpu,1) if type(cpu) in (int,float) and math.isfinite(cpu) and 0<=cpu<=100 else None
    q=t.get('queue_counts') or {};q=q if isinstance(q,dict) else {}
    goal,backlog,mhold=_motriz_goal(t,m)
    # Overall visual status also must not treat a completed round as end-to-end done.
    if state=='completed':state='waiting_resources' # D still awaits validated source
    return Snapshot(state,done,pending,hold,f.get('extracted'),cpu,str(t.get('phase','unknown')),
                    mining,_count(q.get('publicado')),_count(t.get('queue_total')),
                    goal,backlog,mhold, files_done=fdone, files_pending=fpending, files_hold=fhold, files_review=freview, files_unsupported=funsupported, files_protected=fprotected, files_duplicate_ref=fdup, dirs_error=derror, mining_basis=basis)

def short_count(n):
    if n is None:return '—'
    if n<1000:return str(n)
    if n<10000:return f'{n/1000:.1f}k'
    if n<1000000:return f'{n/1000:.0f}k'
    return f'{n/1000000:.1f}m'

PHASE_LABELS={'waiting_rip_capability':'aguardando capacidade RIP','waiting_contract':'aguardando contrato','waiting_campaign_decision':'aguardando revisão da campanha','waiting_native_review':'aguardando revisão nativa','running':'em execução','starting':'iniciando','completed':'concluída',
              'waiting_cycle_review':'aguardando próxima rodada/revisão','waiting_validation':'aguardando validação',
              'waiting_cycle_evidence':'aguardando prova integral','waiting_terminal_exclusions':'passagem terminal com retidos sem extração','waiting_mining':'aguardando mineração',
              'waiting_dependency':'aguardando mineração','waiting_resources':'aguardando recursos',
              'held':'revisão necessária','error':'erro','transferred':'transferida ao Dot','paused':'pausada','unknown':'não confirmado'}
def format_hover(s):
    def n(v):return '—' if v is None else f'{v:,}'.replace(',','.')
    cpu='—' if s.cpu_pct is None else f'{s.cpu_pct:.1f}%'
    phase=lambda p:PHASE_LABELS.get(p,p)
    return (f'E — Inventário observado: {n(s.dirs_done)}/{n(s.dirs_observed)} pastas; {n(s.dirs_hold)} protegidas. '
            f'Extraídos únicos: {n(s.extracted)}; referências SHA: {n(s.files_duplicate_ref)}. Arquivos classificados: {n(s.files_classified)}/{n(s.files_observed)} (inclui retidos; não é extração).\n'
            f'Extração/referência: {n(s.files_done)}; pendentes: {n(s.files_pending)}; retidos sem extração: {n(s.files_hold)} (incompatíveis {n(s.files_unsupported)}, protegidos {n(s.files_protected)}, revisão {n(s.files_review)}). Pastas com erro: {n(s.dirs_error)}. Nenhuma exclusão. CPU: {cpu}.\n'
            f'M — Objetivo {phase(s.motriz_goal)}; rodada {phase(s.motriz)}. '
            f'Em fila: {n(s.motriz_backlog)}; holds: {n(s.motriz_hold)}; publicados: {n(s.published)}/{n(s.queue_total)}.\n'
            f'{s.motriz_detail}\n'
            f'D — {s.duplicate_detail}' + (f'\nV - {s.megavisi_detail}' if s.megavisi_phase is not None else ''))
