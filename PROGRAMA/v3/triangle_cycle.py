"""BIM autonomous receipt verification by the pinned native triangle. No source mutations."""
from pathlib import Path
import hashlib,json,os,subprocess,time,uuid
NAMES={'M':'motriz-proactivity.json','D':'duplicate-diagnosis.json'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def atom(p,obj):
    t=p.with_suffix('.tmp');t.write_text(json.dumps(obj,ensure_ascii=True,indent=2),encoding='utf-8');os.replace(t,p)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def decision_key(job,r):
    if job=='M':return r.get('decision_id')
    md=r.get('metadata_discovery') or {};f=md.get('candidate_folders') or []
    first=f[0] if f else {}
    payload=[r.get('phase'),r.get('old_source_exists'),r.get('requires_review'),first.get('path'),first.get('image_count'),md.get('checkpoint_exhausted')]
    return hashlib.sha256(json.dumps(payload,ensure_ascii=True,sort_keys=True).encode()).hexdigest()
def grant_ok(g,stage):
    return (g.get('schema')=='bim-fixed-diagnostic-grant/1' and g.get('stage')==str(stage.resolve()) and g.get('approved') is True and g.get('capability')=='files.stat' and g.get('effects')==['read_only'] and g.get('jobs')=={'M':{'basename':NAMES['M'],'authorization_ref':'bim_m_diagnostic_stat_20261230'},'D':{'basename':NAMES['D'],'authorization_ref':'bim_d_diagnostic_stat_20261230'}})
def allowed(stage,s):
    r=s.get('resources',{})
    return not (stage/'proactivity-stop.flag').exists() and s.get('enabled') is True and -5<=time.time()-s.get('updated',0)<=95 and 0<=r.get('cpu_pct',100)<55 and r.get('ram_gib',0)>=6.5 and r.get('e_free_gib',0)>=30
def run(stage,d,m,root):
    outpath=stage/'proactivity-triangle.json'
    old={}
    try:old=read(outpath).get('jobs',{})
    except (OSError,ValueError):pass
    summary={'schema':'bim-proactive-triangle-cycle/1','updated':time.time(),'nonce':uuid.uuid4().hex,'objective_complete':False,'source_changes':0,'jobs':{}}
    try:
        g=read(root/'local-grant.json')
        if not grant_ok(g,stage):raise PermissionError('Scoped grant missing or changed')
        s=read(stage/'status.json')
        if not allowed(stage,s):raise PermissionError('Guard or revocation')
        pins=read(root/'pins.json')
        exe=root/'venv'/'Scripts'/'pythonw.exe'
        if sha(exe)!=pins['pythonw_sha256']:raise PermissionError('Interpreter hash mismatch')
        for rel,expected in pins['file_sha256'].items():
            f=(root/rel).resolve(strict=True)
            if root.resolve() not in f.parents or sha(f)!=expected:raise PermissionError('Peer pin mismatch')
        for job,r in [('M',m),('D',d)]:
            if not allowed(stage,read(stage/'status.json')):
                summary['jobs'][job]={'state':'guarded','dispatch':False};continue
            key=decision_key(job,r)
            prev=old.get(job,{})
            if prev.get('decision_key')==key and prev.get('native_triangle_metadata') is True and time.time()-prev.get('verified_at',0)<3600:
                summary['jobs'][job]={**prev,'state':'deduplicated_same_decision','dispatch':False};continue
            # Explicit immutable local receipt names and already provisioned grant only.
            bootstrap="import importlib.metadata as m,json,runpy,sys; e=json.loads(sys.argv[1]); assert all(m.version(k)==v for k,v in e.items()); sys.argv=sys.argv[2:]; runpy.run_path(sys.argv[0],run_name='__main__')"
            args=[str(exe),'-B','-I','-c',bootstrap,json.dumps(pins['deps']),str(root/'bim_impeto_diagnostics.py'),'--stage',str(stage),'--job',job,'--work',str(root/'work'),'--peer-root',str(root/'peers'),'--authorization-ref',g['jobs'][job]['authorization_ref'],'--approve-scoped-stat']
            try:
                p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=50,check=False,creationflags=subprocess.CREATE_NO_WINDOW)
                if p.returncode:raise RuntimeError('Native hook refused or failed')
                result=json.loads(p.stdout)
                result={k:result.get(k) for k in ('state','native_triangle_metadata','native_receipt','translations','native_receipts','source_projection_current','objective_complete','check_id','deduplicated')}
                result.update(decision_key=key,verified_at=time.time(),dispatch=result.get('native_triangle_metadata') is True)
                summary['jobs'][job]=result
            except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):summary['jobs'][job]={'state':'waiting_native_evidence','decision_key':key,'dispatch':False}
    except (OSError,ValueError,PermissionError,KeyError,TypeError) as e:
        summary['state']='waiting_authorization_or_guard';summary['jobs']={job:{'state':'not_dispatched','dispatch':False} for job in NAMES}
    atom(outpath,summary)
    return summary
