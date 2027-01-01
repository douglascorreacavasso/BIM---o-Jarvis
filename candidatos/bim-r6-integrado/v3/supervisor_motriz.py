"""Restricted BIM V3 supervisor. Two names only: existing LOTE50 worker and native MOTRIZ audited processor.
No arbitrary commands, source scanning, DB mutation, credentials, or external messages."""
from __future__ import annotations
import os,sys,pathlib,json,hashlib,time,subprocess,datetime,threading,re,urllib.request,urllib.error
import psutil
from runtime import Store,Refused,canonical,sha
from urllib.parse import urlparse
from mining_progress_watchdog import ProgressWatchdog, observe_process, neutral
from worker_guard_telemetry import report as guard_report, number as guard_number
SCHEMA='bim-motriz-supervisor/1'
MOTRIZ_R2_SHA256='8b268019e0e6e0ed2d50b5734aff05fe00b0cb679f4d52cb5bef505f05493202'
RESUMABLE_MINING={'inventory_in_progress','waiting_resources','processing','inventory_checkpoint','processing_checkpoint'}
TERMINAL_MINING={'extraction_pass_terminal'}
STATES_MOTRIZ={'idle','running','waiting_resources','pause_requested','paused','paused_recovery','completed','held','error'}
def hashfile(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def literalpath(x):
    p=pathlib.Path(x).expanduser()
    if not p.is_absolute():raise Refused('Absolute path required')
    return p.resolve()
def read_json(p,max_bytes=262144):
    with open(p,'rb') as f:b=f.read(max_bytes+1)
    if len(b)>max_bytes:raise Refused('Receipt too large')
    j=json.loads(b.decode('utf-8-sig'))
    if not isinstance(j,dict):raise Refused('Receipt object expected')
    return j
def atomic(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8');os.replace(tmp,p)
def digest(s):return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s)
def resources(disk):
    return {'cpu_pct':psutil.cpu_percent(interval=.2),'ram_gib':round(psutil.virtual_memory().available/2**30,2),'e_free_gib':round(psutil.disk_usage(str(disk)).free/2**30,2)}
def resource_ok(r):
    return r['cpu_pct']<=55 and r['ram_gib']>=6.5 and r['e_free_gib']>=30
def boot():return int(psutil.boot_time())
class FileLock:
    def __init__(self,path):
        self.path=path;self.file=None
    def acquire(self):
        if self.file is not None:return True
        self.path.parent.mkdir(parents=True,exist_ok=True)
        f=open(self.path,'a+b')
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:f.close();return False
        self.file=f;return True
    def close(self):
        f=self.file
        if not f:return
        try:
            f.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_UN)
        finally:f.close();self.file=None
def worker_lock_free(path):
    # Existing lock only: don't create any file on miner path.
    if not path.is_file():raise Refused('Existing LOTE50 lock missing')
    with open(path,'r+b') as f:
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:return False
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError:return False
            fcntl.flock(f,fcntl.LOCK_UN)
        return True
def pid_matches(pid,exe,script=None):
    if type(pid)!=int or pid<=0:return False
    try:p=psutil.Process(pid)
    except psutil.NoSuchProcess:return False
    try:
        if pathlib.Path(p.exe()).resolve()!=exe:return False
        if script is None:return True
        args=p.cmdline()
        return len(args)==3 and args[1]=='-B' and pathlib.Path(args[2]).resolve()==script
    except (psutil.AccessDenied,OSError):return None
    except psutil.NoSuchProcess:return False
def motriz_alive(exe):
    for p in psutil.process_iter(['pid','name']):
        if str(p.info.get('name','')).casefold()!=exe.name.casefold():continue
        try:
            if pathlib.Path(p.exe()).resolve()==exe:return True
        except psutil.NoSuchProcess:continue
        except (OSError,psutil.AccessDenied):return None
    return False
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
class LocalMotriz:
    def __init__(self):
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def status(self,port):
        return self.request(port,'status')
    def request(self,port,action,body=None,csrf=None):
        if type(port)!=int or not 1024<=port<=65535 or action not in ('status','start','pause','resume'):raise Refused('MOTRIZ endpoint refused')
        base='http://127.0.0.1:'+str(port)
        headers={'Accept':'application/json'}
        if body is not None:
            if action=='status' or not isinstance(csrf,str) or not 8<=len(csrf)<=512:raise Refused('MOTRIZ session token unavailable')
            headers.update({'Origin':base,'Content-Type':'application/json','X-CAIN-CSRF':csrf})
        req=urllib.request.Request(base+'/api/supermotor/processor/'+action,data=json.dumps(body).encode() if body is not None else None,headers=headers,method='POST' if body is not None else 'GET')
        with self.opener.open(req,timeout=3) as r:
            raw=r.read(262145)
            if len(raw)>262144:raise Refused('MOTRIZ status too large')
            j=json.loads(raw.decode('utf8'))
            if not isinstance(j,dict):raise Refused('MOTRIZ status invalid')
            return j
def launch_exact(exe,args,cwd):
    return subprocess.Popen([str(exe),*map(str,args)],cwd=str(cwd),shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).pid
class Supervisor:
    def __init__(self,store,recipe,*,resource=resources,clock=time.time,boot_id=boot,match_pid=pid_matches,any_motriz=motriz_alive,lock_probe=worker_lock_free,launch=launch_exact,client=None,process_sample=observe_process):
        self.s=store;self.root=store.root;self.recipe=self.validate(recipe);self.resource=resource;self.clock=clock;self.boot=boot_id
        self.match_pid=match_pid;self.any_motriz=any_motriz;self.lock_probe=lock_probe;self.launch=launch;self.client=client or LocalMotriz()
        self.mining_watchdog=ProgressWatchdog();self.process_sample=process_sample
        self.guard=threading.RLock();self.stop_event=threading.Event();self.thread=None
        self.lease=FileLock(self.root/'motriz-supervisor.lock')
        if not self.lease.acquire():raise Refused('Another BIM MOTRIZ supervisor already holds the stage')
        old=self.s.get_checkpoint('motriz-supervisor-v1')
        self.state=old if old else {'schema':SCHEMA,'enabled':True,'boot_id':self.boot(),'mining':{},'motriz':{},'notices':[],'state':'starting'}
        if self.state.get('schema')!=SCHEMA:self.lease.close();raise Refused('Supervisor checkpoint schema incompatible')
        self.state.setdefault('mining',{});self.state.setdefault('motriz',{});self.state.setdefault('notices',[])
        self.last_public=None;self.url=None
        self.log_event('supervisor_open',{'boot_changed':self.state.get('boot_id')!=self.boot(),'enabled':self.state['enabled']})
    @staticmethod
    def validate(d):
        if not isinstance(d,dict) or d.get('schema')!=SCHEMA or set(d)!={'schema','approved','scope','mining','motriz','policy'} or d.get('approved') is not True or d.get('scope')!=['lote50-e','motriz-auditado']:raise Refused('Recipe not explicitly approved for the two tasks')
        m=d['mining'];t=d['motriz'];p=d['policy']
        if set(m)!={'worker','worker_sha256','python','python_sha256','status','lock','origin'} or set(t)!={'exe','capability'} or p!={'batch_size':1,'mode':'auditado','poll_seconds':30,'resume_on_logon':True}:raise Refused('Recipe manifest outside restricted scope')
        worker=literalpath(m['worker']);python=literalpath(m['python']);status=literalpath(m['status']);lock=literalpath(m['lock']);origin=literalpath(m['origin'])
        mexe=literalpath(t['exe']);cap=literalpath(t['capability'])
        if worker.name!='lote50_minerar.py' or status!=worker.parent/'LOTE50-STATUS.json' or lock!=worker.parent/'LOTE50.lock' or worker.drive!=origin.drive or worker.name in origin.parts or python.name.lower()!='python.exe' or not digest(m['worker_sha256']) or not digest(m['python_sha256']):raise Refused('LOTE50 allowlist invalid')
        if mexe.name.lower()!='motriz.exe' or cap!=mexe.parent/'dados'/'fila_experiencias'/'runtime-capability.json':raise Refused('MOTRIZ capability not in official application')
        if os.name=='nt' and (worker.drive.upper()!='E:' or origin.drive.upper()!='E:' or mexe.drive.upper()!='C:' or python.drive.upper()!='C:'):raise Refused('Unexpected disk scope')
        return {'worker':worker,'worker_hash':m['worker_sha256'],'python':python,'python_hash':m['python_sha256'],'status':status,'lock':lock,'origin':origin,'mexe':mexe,'capability':cap,'poll':30}
    def log_event(self,kind,data):
        self.s.audit('motriz-supervisor-v1',kind,data)
    def notice(self,job,state,message):
        # deterministic notice identity per job/state; a later transition may create new notice.
        k=sha(canonical([job,state,message]))
        if any(n['id']==k for n in self.state['notices']):return
        n={'id':k,'job':job,'state':state,'message':message,'at':self.clock()}
        self.state['notices']=(self.state['notices']+[n])[-50:]
        self.log_event('notice',{'job':job,'state':state,'id':k})
    def set_ui_url(self,url):
        if urlparse(url).hostname!='127.0.0.1':raise Refused('UI URL must be loopback')
        self.url=url
    def mining_tick(self,allowed):
        r=self.recipe;old=self.state['mining'];out={'worker_guard':None}
        if not r['status'].is_file():
            self.mining_watchdog.reset()
            return {**old,**out,'phase':'waiting_status','detail':'Existing LOTE50 status unavailable; no launch.','watchdog':neutral(self.clock(),'receipt_missing','Recibo do trabalhador ausente.')}
        try:d=read_json(r['status'])
        except Exception:
            self.mining_watchdog.reset()
            return {**old,**out,'phase':'held','detail':'LOTE50 status invalid; no launch.','watchdog':neutral(self.clock(),'receipt_invalid','Recibo do trabalhador inválido.')}
        try: source_ok=literalpath(d.get('source',''))==r['origin']
        except Exception: source_ok=False
        if d.get('source_changes')!=0 or d.get('training_claim') is not False or not source_ok:
            self.mining_watchdog.reset()
            return {**old,**out,'phase':'held','detail':'LOTE50 scope mismatch; no launch.','watchdog':neutral(self.clock(),'scope_refused','Escopo do recibo recusado.')}
        state=d.get('state');pid=d.get('pid')
        out.update(worker_state=state,pid=pid,source_changes=0,directory_progress=d.get('directory_progress',[]),file_status=d.get('file_status',[]))
        match=self.match_pid(pid,r['python'],r['worker'])
        if match is None:
            self.mining_watchdog.reset()
            return {**old,**out,'phase':'held','detail':'Worker PID identity inaccessible; no duplicate launch.','watchdog':neutral(self.clock(),'identity_inaccessible','Identidade do processo inacessível; sem duplicar.')}
        if match:
            try: proc=self.process_sample(pid,r['python'],r['worker'])
            except Exception: proc=None
            # Causal resource telemetry is supplementary and has no authority.
            try:
                created=proc.get('created') if isinstance(proc,dict) else None
                created=created if guard_number(created) and created>0 else None
                prev=old.get('worker_guard')
                if not isinstance(prev,dict) or created is None or prev.get('process_generation')!=created:prev=None
                out['worker_guard']=guard_report(d,self.clock(),prev)
                out['worker_guard']['process_generation']=created
            except Exception:out['worker_guard']=None
            try: wd=self.mining_watchdog.observe(d,self.state.get('resources'),proc,self.clock())
            except Exception:
                self.mining_watchdog.reset()
                wd=neutral(self.clock(),'observation_error','Falha no diagnóstico; não atribuir travamento.')
            phase='waiting_resources' if state=='waiting_resources' else 'running'
            if wd['state'] in ('review_stale_idle','review_waiting_open','review_no_progress','process_blocked_reported'):
                phase='held'
            # One notice per new review episode; never a process signal, forced retry, or new launch.
            if wd.get('recommended_action')=='review' and (old.get('watchdog') if isinstance(old.get('watchdog'),dict) else {}).get('state')!=wd['state']:
                try:self.notice('lote50-e',wd['state'],wd['reason']+' [observação '+str(int(self.clock()))+']')
                except Exception:wd['notice_audit']='uncertain'
            return {**old,**out,'phase':phase,'detail':wd['reason'],'watchdog':wd}
        self.mining_watchdog.reset()
        out['watchdog']=neutral(self.clock(),'worker_not_observed','Processo não observado; manter política nativa de checkpoint e identidade.')
        # Another worker launched by us before status update: retain owner until confirmed.
        last=old.get('launched_pid')
        if last and self.match_pid(last,r['python'],r['worker']) is not False:
            return {**old,**out,'phase':'starting','detail':'Worker launched; waiting for official LOTE50 status.'}
        if state in TERMINAL_MINING:
            self.notice('lote50-e','completed','LOTE50 extraction pass terminal; holds and unsupported excluded, no claim of total absorption.')
            return {**old,**out,'phase':'completed','detail':'Terminal pass; no restart.'}
        if state not in RESUMABLE_MINING:return {**old,**out,'phase':'held','detail':'Non-resumable status; human review required.'}
        if not self.state['enabled']:return {**old,**out,'phase':'paused','detail':'Supervisor paused; existing worker not killed.'}
        if not allowed:return {**old,**out,'phase':'waiting_resources','detail':'CPU/RAM/E space guard; no launch.'}
        if old.get('launch_uncertain') or (old.get('launch_error') and old.get('error_boot')==self.boot()):return {**old,**out,'phase':'held','detail':'Previous launch uncertain/error; explicit review required.'}
        if old.get('launch_at') and self.clock()-old['launch_at']<30:return {**old,**out,'phase':'starting','detail':'Launch debounce; no duplicate.'}
        try:
            if hashfile(r['worker'])!=r['worker_hash'] or hashfile(r['python'])!=r['python_hash']:raise Refused('Pinned LOTE50 worker/interpreter changed')
            if not self.lock_probe(r['lock']):return {**old,**out,'phase':'waiting_lock','detail':'Existing LOTE50 lock held; no duplicate launch.'}
            # Persist intent before spawn; after crash, held unless known lock/PID/status proves ownership.
            self.state['mining']={**old,**out,'launch_uncertain':True,'launch_at':self.clock(),'phase':'starting'}
            self.persist()
            pid2=self.launch(r['python'],['-B',r['worker']],r['worker'].parent)
            self.log_event('worker_launch',{'job':'lote50-e','pid':pid2,'worker_sha256':r['worker_hash']})
            return {**old,**out,'phase':'starting','launch_uncertain':False,'launch_at':self.clock(),'launched_pid':pid2,'detail':'Same pinned checkpoint worker launched once.'}
        except Exception as e:
            self.notice('lote50-e','held','Worker launch refused/error; no automatic retries for uncertain launch.')
            return {**old,**out,'phase':'held','launch_error':type(e).__name__,'error_boot':self.boot(),'detail':'Worker verification or launch refused; inspect local receipt.'}
    def motriz_tick(self,allowed):
        r=self.recipe;old=self.state['motriz']
        if not r['capability'].is_file():return {**old,'phase':'waiting_native_version','detail':'MOTRIZ native processor capability unavailable; no fallback.'}
        try:c=read_json(r['capability'])
        except Exception:return {**old,'phase':'held','detail':'MOTRIZ capability invalid.'}
        port=c.get('port');pid=c.get('pid')
        r2=c.get('candidate')=='r2' and c.get('campaign_schema')=='motriz-campaign/1'
        if c.get('schema')!='motriz-supermotor-processor/1' or c.get('processor_available') is not True or c.get('host')!='127.0.0.1' or (c.get('candidate')!='r1' and not r2) or type(port)!=int or not 1024<=port<=65535:
            return {**old,'phase':'held','detail':'Capability contract mismatch; no API call.'}
        if r2:
            st=r['mexe'].stat();key=(st.st_size,st.st_mtime_ns)
            if getattr(self,'_exe_cache',None)!=key:self._exe_digest=hashfile(r['mexe']);self._exe_cache=key
            if self._exe_digest!=MOTRIZ_R2_SHA256:return {**old,'phase':'held','detail':'R2 executable not pinned; no API call.'}
        match=self.match_pid(pid,r['mexe'])
        if match is None:return {**old,'phase':'held','detail':'MOTRIZ PID identity inaccessible.'}
        if not match:
            # Only boot recovery of previously verified and authorized native app.
            if self.any_motriz(r['mexe']) is not False:return {**old,'phase':'waiting_native_version','detail':'Possibly running MOTRIZ; waiting new capability.'}
            if not self.state['enabled'] or not allowed:return {**old,'phase':'waiting_resources' if not allowed else 'paused','detail':'No native app launch while paused or resource guard.'}
            if not old.get('authorized_seen') or old.get('verified_boot')==self.boot() or old.get('verified_state') not in ('running','waiting_resources','pause_requested','paused_recovery') or not old.get('exe_sha256') or old.get('launch_boot')==self.boot():
                return {**old,'phase':'waiting_native_version','detail':'No prior authorized running capability for boot recovery; start native app manually.'}
            try:
                if hashfile(r['mexe'])!=old['exe_sha256']:raise Refused('MOTRIZ executable changed')
                self.state['motriz']={**old,'launch_boot':self.boot(),'phase':'starting','launch_uncertain':True};self.persist()
                p2=self.launch(r['mexe'],[],r['mexe'].parent)
                self.log_event('motriz_boot_launch',{'pid':p2,'exe_sha256':old['exe_sha256']})
                return {**old,'phase':'starting','launch_boot':self.boot(),'launch_pid':p2,'launch_uncertain':False,'detail':'Official previously authorized MOTRIZ launched once after logon.'}
            except Exception:return {**old,'phase':'held','launch_boot':self.boot(),'detail':'Native MOTRIZ launch uncertain; no automatic retry.'}
        try:
            s=self.client.status(port)
        except Exception:return {**old,'phase':'waiting_native_api','detail':'MOTRIZ local status not reachable; no external fallback.'}
        proc=s.get('processor');queue=s.get('queue')
        if not isinstance(proc,dict) or not isinstance(queue,dict) or s.get('automatic_publication') is not False:return {**old,'phase':'held','detail':'Native status schema or publication guard invalid.'}
        state=proc.get('state');auth=s.get('bim_authorized') is True
        if state not in STATES_MOTRIZ:return {**old,'phase':'held','detail':'Processor state unknown; no action.'}
        # Never persist the token or raw API body.
        out={**old,'verified_state':state,'verified_boot':self.boot(),'authorized_seen':auth,'phase':state,'pid':pid,'port':port,'detail':'Native audited processor observed.'}
        for k in ('pending','completed','held','failed','processed','total','pause_reason','resumable_after_restart','mode'):
            val=proc.get(k)
            if type(val) in (int,bool) or (isinstance(val,str) and len(val)<=80):out[k]=val
        counts=queue.get('counts',{})
        if isinstance(counts,dict):out['queue_counts']={str(k)[:60]:v for k,v in counts.items() if type(v) is int and v>=0}
        if type(queue.get('total')) is int:out['queue_total']=queue['total']
        if isinstance(proc.get('completed'),list):out['completed_count']=len(proc['completed'])
        if auth:
            st=r['mexe'].stat();key=(st.st_size,st.st_mtime_ns)
            if getattr(self,'_exe_cache',None)!=key:self._exe_cache=key;self._exe_digest=hashfile(r['mexe'])
            out['exe_sha256']=self._exe_digest
        aud=s.get('audited_pending')
        if type(aud) is int and 0<=aud<=2:out['audited_pending']=aud
        campaign=s.get('campaign') if r2 else None
        if r2 and not isinstance(campaign,dict):return {**out,'phase':'held','detail':'R2 campaign status missing.'}
        if r2:
            out['campaign']={k:v for k,v in campaign.items() if k in ('enabled','mode','status','remaining','next_seed','batch_size','manual_paused','pending','used_seed_count','deadline') and (v is None or type(v) in (bool,int,float) or isinstance(v,str) and len(v)<=60)}
        if state=='completed' and not (r2 and campaign.get('enabled') is True and campaign.get('pending') is True):
            self.notice('motriz-auditado','completed','Native audited processor reports completed. Metadata does not equal approved motors.')
            return out
        if state in ('held','error'):
            self.notice('motriz-auditado',state,'Native processor held/error; no retry or promotion.')
            return out
        if not auth:return {**out,'phase':'waiting_ui_authorization','detail':'Authorize BIM audited-only in native MOTRIZ UI first.'}
        if not self.state['enabled'] or not allowed:return {**out,'phase':'paused_supervision' if not self.state['enabled'] else 'waiting_resources','detail':'Supervisor guard; no start/resume.'}
        if state in ('running','waiting_resources','pause_requested'):return out
        token=s.get('token') # ephemeral, never recorded
        action=None; mode='auditado';batch=1;seed=None
        audited=s.get('audited_pending')
        active=r2 and campaign.get('enabled') is True
        if active:
            # Native opt-in and reservation are authoritative. BIM additionally limits
            # every campaign to 3 batches, one at a time, and a 30 minute horizon.
            dl=campaign.get('deadline');rem=campaign.get('remaining');mode=campaign.get('mode')
            if type(dl) not in (int,float) or not self.clock()<dl<=self.clock()+1800 or type(rem)!=int or not 0<=rem<=3 or mode not in ('triagem','series-r24') or type(campaign.get('batch_size'))!=int or campaign['batch_size']!=1:
                return {**out,'phase':'held','detail':'Campaign outside approved 3 batches/30 minutes/batch1 scope.'}
            if campaign.get('manual_paused') is not False:return {**out,'detail':'Native campaign manually paused; no auto resume.'}
            if state in ('idle','completed') and campaign.get('status')=='ready' and campaign.get('pending') is True and rem>0 and proc.get('lease') is None:
                if mode=='series-r24':
                    seed=campaign.get('next_seed')
                    if type(seed)!=int:return {**out,'phase':'held','detail':'Missing exact native seed.'}
                action='start'
            elif state=='paused_recovery' and mode=='triagem' and proc.get('mode')=='triagem' and proc.get('source')=='bim' and proc.get('batch_size')==1 and campaign.get('status')=='running':
                action='resume'
            # Native reservation is first line of defense; local attempt ledger prevents replay.
            ident=str(dl)+'|'+mode
            attempts=old.get('campaign_attempts',[]) if old.get('campaign_identity')==ident else []
            if not isinstance(attempts,list):return {**out,'phase':'held','detail':'Campaign attempt ledger invalid.'}
            if action=='start':
                if len(attempts)>=3 or (seed is not None and seed in attempts):return {**out,'phase':'held','detail':'Local budget or seed replay guard.'}
                pass # Record only after debounce.
        else:
            if state=='idle' and type(audited) is int and 1<=audited<=2:action='start'
            if state=='paused_recovery' and proc.get('mode')=='auditado' and proc.get('batch_size')==1:action='resume'
            if action and (proc.get('mode') not in (None,'auditado') or proc.get('batch_size') not in (None,1)):return {**out,'phase':'held','detail':'Native mode outside audited batch1; no action.'}
        if not action:return {**out,'detail':'No proven pending scope or manual pause; no automatic action.'}
        if old.get('uncertain_action'):return {**out,'phase':'held','detail':'Previous action uncertain; explicit review.'}
        if old.get('last_action_at') and self.clock()-old['last_action_at']<30:return {**old,**out,'campaign_attempts':old.get('campaign_attempts',[]),'phase':'waiting_native_api','detail':'Action debounce.'}
        if active and action=='start':out['campaign_identity']=ident;out['campaign_attempts']=attempts+[seed]
        body={'confirmed':True,'source':'bim'}
        if action=='start':
            body.update(mode=mode,batch_size=batch)
            if seed is not None:body['seed']=seed
        self.state['motriz']={**out,'uncertain_action':action,'last_action_at':self.clock()};self.persist()
        try:
            self.client.request(port,action,body,token)
            self.log_event('motriz_native_request',{'action':action,'mode':mode,'batch_size':batch,'seed':seed})
            return {**out,'uncertain_action':None,'last_action_at':self.clock(),'phase':'request_sent','detail':'Native action accepted; confirm next status.'}
        except Exception:
            return {**out,'uncertain_action':action,'last_action_at':self.clock(),'phase':'held','detail':'Native command result uncertain; no repeat.'}
    def persist(self):
        self.s.put_checkpoint('motriz-supervisor-v1',self.state)
    def tick(self):
        with self.guard:
            r=self.resource(self.recipe['worker'].anchor);ok=resource_ok(r)
            self.state['resources']=r;self.state['boot_id']=self.boot()
            m=self.mining_tick(ok);self.state['mining']=m
            try:t=self.motriz_tick(ok)
            except Exception:t={**self.state['motriz'],'phase':'held','detail':'Native status verification failed; no launch/retry.'}
            self.state['motriz']=t
            self.state['state']='running' if self.state['enabled'] else 'paused'
            # Persist on semantic transitions, not each telemetry tick.
            # The bounded watchdog window is volatile. Persist semantic transitions, not each raw sample.
            watch=m.get('watchdog') or {}
            mining_semantic={k:v for k,v in m.items() if k not in ('directory_progress','file_status','watchdog','worker_guard')}
            mining_semantic['watchdog_state']=watch.get('state')
            relevant=canonical([self.state['enabled'],mining_semantic,t,self.state['notices']])
            h=sha(relevant)
            if h!=self.last_public:self.last_public=h;self.persist()
            pub=self.public();atomic(self.root/'status.json',pub);return pub
    def public(self):
        with self.guard:
            return {'schema':SCHEMA,'scope':['lote50-e','motriz-auditado'],'enabled':self.state['enabled'],'state':self.state.get('state'),'pid':os.getpid(),'updated':self.clock(),'ui_url':self.url,'resources':self.state.get('resources',{}),'mining':self.state['mining'],'motriz':self.state['motriz'],'notices':self.state['notices'],'limitations':'No printer, deletion, arbitrary command, external messaging, provider, brain or other app; only pinned LOTE50 worker and approved audited MOTRIZ native API.'}
    def control(self,d):
        if not isinstance(d,dict) or set(d)!={'action','confirmed'} or d['confirmed'] is not True or d['action'] not in ('pause','resume','stop'):raise Refused('Explicit pause/resume only')
        with self.guard:
            self.state['enabled']=d['action']=='resume'
            if d['action']=='stop':self.stop_event.set()
            if d['action']=='resume':
                # User explicitly acknowledges held launch/action, not a license to override manually paused native MOTRIZ.
                self.state['mining'].pop('launch_uncertain',None);self.state['mining'].pop('launch_error',None)
                self.state['motriz'].pop('uncertain_action',None)
            self.log_event('control',{'action':d['action'],'external_worker_killed':False})
            self.persist();atomic(self.root/'status.json',self.public())
            return self.public()
    def start(self):
        if self.thread is not None:raise Refused('Supervisor already running')
        def loop():
            while not self.stop_event.is_set():
                try:self.tick()
                except Exception:
                    with self.guard:
                        self.state['state']='held';self.state['enabled']=False
                        try:self.persist();atomic(self.root/'status.json',self.public())
                        except Exception:pass
                self.stop_event.wait(self.recipe['poll'])
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def close(self):
        self.stop_event.set()
        if self.thread:self.thread.join(10)
        self.lease.close()
