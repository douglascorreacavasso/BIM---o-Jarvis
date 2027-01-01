"""Display-only distinction between LOTE50 causal guard and later CPU telemetry.
No changes to CPU/RAM limits, worker pinned hash, polling, launch or process control.
"""
from datetime import datetime,timezone
import math
LIMITS={'cpu':55.0,'ram_gib':6.5,'e_free_gib':30.0}
def number(x):
    try:return type(x) in (int,float) and math.isfinite(x)
    except (OverflowError,ValueError):return False
def sample(d):
    if not isinstance(d,dict):return None
    if not all(number(d.get(k)) for k in LIMITS):return None
    if not 0<=d['cpu']<=100 or any(d[k]<0 for k in ('ram_gib','e_free_gib')):return None
    return {k:float(d[k]) for k in LIMITS}
def epoch(s):
    if not isinstance(s,str):return None
    try:
        dt=datetime.fromisoformat(s.replace('Z','+00:00'))
        return dt.timestamp() if dt.tzinfo is not None else None
    except (ValueError,OverflowError,OSError):return None
def counters(rows):
    if not isinstance(rows,list):return None
    wanted={'pending','extracted','duplicate_extracted_reference'}
    out={}
    for row in rows:
        if isinstance(row,(list,tuple)) and len(row)>=2 and isinstance(row[0],str) and row[0] in wanted:
            if row[0] in out or type(row[1]) is not int or row[1]<0:return None
            out[row[0]]=row[1]
    return out if set(out)==wanted else None
def report(worker,observed_at,previous=None):
    """Worker JSON is the existing trusted receipt, not a new launch decision."""
    if not isinstance(worker,dict):worker={}
    state=worker.get('state')
    stamp=epoch(worker.get('utc'))
    age=observed_at-stamp if number(observed_at) and stamp is not None else None
    fresh=age is not None and -5<=age<=100
    observation=sample(worker.get('resources'))
    extra=worker.get('extra')
    trigger=sample(extra.get('trigger')) if isinstance(extra,dict) and state=='waiting_resources' else None
    wait=extra.get('resume_after_seconds') if isinstance(extra,dict) else None
    reasons=[]
    if trigger:
        if trigger['cpu']>LIMITS['cpu']:reasons.append('cpu_high')
        if trigger['ram_gib']<LIMITS['ram_gib']:reasons.append('ram_low')
        if trigger['e_free_gib']<LIMITS['e_free_gib']:reasons.append('disk_low')
    waiting=state=='waiting_resources'
    causal=waiting and bool(reasons) and fresh and type(wait) is int and wait==30
    progress=counters(worker.get('file_status'))
    delta=None
    if (fresh and progress and isinstance(previous,dict) and
        previous.get('pid')==worker.get('pid') and number(previous.get('worker_reported_at')) and
        stamp>previous['worker_reported_at'] and isinstance(previous.get('counts'),dict)):
        before=previous['counts']
        if set(before)==set(progress) and all(type(before[k]) is int and before[k]>=0 for k in progress):
            delta={k:progress[k]-before[k] for k in progress}
    return {'schema':'bim.worker-guard-telemetry/1','state':state,'pid':worker.get('pid'),
            'worker_reported_at':stamp,'fresh':fresh,'age_seconds':round(age,1) if age is not None else None,
            'guard_trigger':trigger,'later_observation':observation,'causal_reasons':reasons,
            'causal_wait_verified':causal,'recheck_estimate_at':stamp+30 if causal else None,
            'counts':progress,'delta_since_previous_receipt':delta,'limits':dict(LIMITS),
            'can_conclude_resume':False,'affects_launch':False}
def describe(r):
    if not r.get('fresh'):return 'Telemetria do trabalhador antiga ou sem horário válido; retomada não confirmada.'
    if r.get('state')!='waiting_resources':return 'Trabalhador informou '+str(r.get('state'))+'; verifique avanço real.'
    if not r.get('causal_wait_verified'):return 'Espera relatada; amostra causal não comprovada. Não inferir retomada pela CPU atual.'
    t=r['guard_trigger'];parts=[]
    if 'cpu_high' in r['causal_reasons']:parts.append(f"CPU {t['cpu']:.1f}% > 55%")
    if 'ram_low' in r['causal_reasons']:parts.append(f"RAM {t['ram_gib']:.2f} GiB < 6,5 GiB")
    if 'disk_low' in r['causal_reasons']:parts.append(f"E livre {t['e_free_gib']:.2f} GiB < 30 GiB")
    obs=r.get('later_observation')
    tail=f" Amostra posterior CPU {obs['cpu']:.1f}% não prova retomada." if obs else ''
    return 'Espera disparada: '+', '.join(parts)+'. Rechecagem estimada após 30 s do registro.'+tail
