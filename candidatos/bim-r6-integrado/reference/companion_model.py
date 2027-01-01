"""Pure BIM companion status and geometry. No native actions."""
import time,math
COLORS={'processing':'#42d8fa','waiting_resources':'#f4b75a','idle':'#89acc8','completed':'#59dbb0','paused':'#b6a6d0','error':'#ef727c','waiting_native':'#9ab7de'}
def classify_status(s,now=None):
    now=time.time() if now is None else now
    if not isinstance(s,dict) or s.get('schema')!='bim-motriz-supervisor/1' or type(s.get('updated')) not in (int,float) or not math.isfinite(s['updated']):return 'error','BIM: status indisponível'
    if now-s['updated']>95 or s['updated']>now+5:return 'error','BIM: status vencido, não presumir atividade'
    m=s.get('mining') or {};t=s.get('motriz') or {}
    if not isinstance(m,dict) or not isinstance(t,dict):return 'error','BIM: status nativo malformado'
    mp=m.get('phase','unknown');tp=t.get('phase','unknown')
    if not isinstance(mp,str) or not isinstance(tp,str):return 'error','BIM: fase nativa malformada'
    detail=f'LOTE50: {mp} • MOTRIZ: {tp}'
    if type(s.get('enabled')) is not bool:return 'error','BIM: estado de supervisao malformado'
    if not s.get('enabled'):return 'paused','BIM: supervisão pausada • '+detail
    if s.get('state')=='held' or mp in ('held','error') or tp in ('held','error'):return 'error','BIM: atenção • '+detail
    if mp in ('running','starting') or tp in ('running','starting','request_sent','pause_requested'):return 'processing','BIM: gerenciando • '+detail
    if mp=='waiting_resources' or tp=='waiting_resources':return 'waiting_resources','BIM: aguardando recursos • '+detail
    if mp=='completed' and tp=='completed':return 'completed','BIM: etapas concluídas • '+detail
    if tp in ('waiting_native_version','waiting_native_api','waiting_ui_authorization','paused_recovery') or mp in ('waiting_status','waiting_lock'):return 'waiting_native','BIM: aguardando • '+detail
    if tp=='paused' or mp=='paused':return 'paused','BIM: tarefa pausada • '+detail
    return 'idle','BIM: sem atividade confirmada • '+detail
def clamp_position(x,y,size,rect):
    l,t,r,b=rect;return max(l,min(int(x),max(l,r-size))),max(t,min(int(y),max(t,b-size)))
def initial_position(saved,size,rect):
    l,t,r,b=rect
    if isinstance(saved,dict) and type(saved.get('x')) is int and type(saved.get('y')) is int:
        return clamp_position(saved['x'],saved['y'],size,rect)
    return clamp_position(r-size-18,b-size-18,size,rect)
def should_drag(dx,dy,dpi=96):
    return abs(dx)+abs(dy)>=max(4,round(4*dpi/96))
