"""BIM cognitive auxiliary sandbox. Inspiration: NERAEL regional tables, not a restored brain or neural training."""
import hashlib,json,pathlib,re,sqlite3,subprocess,sys,time,threading,os
ROOT=pathlib.Path(__file__).resolve().parent
PIN_SHA='8a84348fafc11632f1dc5a2dc3b3ed12a70df71228fc7a37e35fe52b390f0c3c'
GROUP={'rule_check':'rules','numeric_formula':'formulas','procedure_review':'recipes','meta_review':'meta'}
ID=re.compile(r'[a-z][a-z0-9_-]{1,59}\Z')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def hashobj(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def verify_pins():
 raw=(ROOT/'source-pins.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=PIN_SHA:raise ValueError('pin manifest changed')
 entries=json.loads(raw.decode('utf-8-sig'))
 if len(entries)!=22:raise ValueError('unexpected pin count')
 for e in entries:
  p=(ROOT/'vendor'/e['relative']).resolve()
  if not p.is_relative_to(ROOT/'vendor'):raise ValueError('pin path escape')
  b=p.read_bytes()
  if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=e['blob']:raise ValueError('factory source changed')
 return {g:next({'repo':x['repo'],'commit':x['commit']} for x in entries if x['group']==g) for g in GROUP.values()}
def validate(task):
 if type(task) is not dict or set(task)!={'schema','origin','task_id','goal','steps'} or task['schema']!='bim.cognitive.task/1' or task['origin']!='synthetic_fixture' or not all(type(task[k]) is str and ID.fullmatch(task[k]) for k in ('task_id','goal')):raise ValueError('synthetic envelope only')
 if len(canon(task))>65536:raise ValueError('task bound')
 steps=task['steps']
 if type(steps) is not list or not 1<=len(steps)<=4:raise ValueError('1..4 steps')
 seen={}
 for s in steps:
  if type(s) is not dict or set(s)!={'id','kind','depends_on','payload'} or type(s['id']) is not str or not ID.fullmatch(s['id']) or s['id'] in seen or type(s['kind']) is not str or s['kind'] not in GROUP or type(s['payload']) is not dict or type(s['depends_on']) is not list or len(s['depends_on'])>3 or any(type(d) is not str or not ID.fullmatch(d) for d in s['depends_on']) or len(set(s['depends_on']))!=len(s['depends_on']):raise ValueError('invalid step')
  seen[s['id']]=s
 if len({s['kind'] for s in steps})!=len(steps):raise ValueError('specialist repetition refused')
 ordered=[];done=set()
 while len(ordered)<len(steps):
  ready=sorted([s for s in steps if s['id'] not in done and set(s['depends_on'])<=done],key=lambda s:s['id'])
  if not ready:raise ValueError('cycle or missing dependency')
  for s in ready:ordered.append(s);done.add(s['id'])
 for s in steps:
  if s['kind']=='meta_review' and (set(s['payload'])!={'fresh'} or sum(seen[d]['kind']=='numeric_formula' for d in s['depends_on'])!=1):raise ValueError('meta requires actual formula dependency')
 return ordered
class CognitivePort:
 def __init__(self,folder,resume=False):
  folder=pathlib.Path(folder).resolve()
  if folder.parent!=ROOT or not re.fullmatch(r'qa-[a-f0-9]{10}',folder.name):raise ValueError('QA folder only')
  self.pins=verify_pins();self.lock=threading.RLock()
  path=folder/'experience.sqlite'
  if resume is True:
   if not path.is_file() or path.is_symlink():raise ValueError('QA state missing')
   self.db=sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=5,check_same_thread=False)
   if self.db.execute('PRAGMA application_id').fetchone()[0]!=1112100176 or self.db.execute('PRAGMA user_version').fetchone()[0]!=1 or {x[0] for x in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}!={'tasks','feedback'}:
    self.db.close();raise ValueError('not auxiliary QA state')
  else:
   folder.mkdir(exist_ok=False)
   self.db=sqlite3.connect(path,timeout=5,check_same_thread=False)
   self.db.executescript('PRAGMA application_id=1112100176;PRAGMA user_version=1;CREATE TABLE tasks(id TEXT PRIMARY KEY,digest TEXT NOT NULL,receipt TEXT NOT NULL);CREATE TABLE feedback(id TEXT PRIMARY KEY,claim_key TEXT NOT NULL,task_id TEXT NOT NULL,source_step TEXT NOT NULL,proof_step TEXT NOT NULL,proof_sha TEXT NOT NULL,outcome TEXT NOT NULL,UNIQUE(task_id,source_step,proof_step));CREATE INDEX feedback_claim ON feedback(claim_key,outcome);')
  self.temp=folder/'temp'
  if self.temp.is_symlink():raise ValueError('QA temp path invalid')
  self.temp.mkdir(exist_ok=True)
 def child_env(self):
  # No inherited API keys, proxy variables, PYTHONPATH or unrelated environment.
  allowed=('SystemRoot','WINDIR','HOME','USERPROFILE','APPDATA')
  env={k:os.environ[k] for k in allowed if k in os.environ}
  env.update({k:'1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS')})
  env.update(TEMP=str(self.temp),TMP=str(self.temp),TMPDIR=str(self.temp),LANG='C.UTF-8')
  return env
 def invoke(self,kind,payload):
  # Fixed Python executable and worker, fixed group; no shell, no model.
  cmd=[sys.executable,'-I','-B',str(ROOT/'factory_worker.py'),GROUP[kind]]
  env=self.child_env()
  start=time.monotonic()
  try:
   r=subprocess.run(cmd,input=canon(payload).encode(),capture_output=True,timeout=20,check=True,cwd=ROOT,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   if len(r.stdout)>65536:raise ValueError('response limit')
   out=json.loads(r.stdout)
  except Exception as e:out={'ok':False,'error':type(e).__name__,'cpu_seconds':None,'model_tokens':0}
  out['wall_seconds']=round(time.monotonic()-start,6)
  return out
 def run(self,task):
  order=validate(task);d=hashobj(task)
  with self.lock:
   old=self.db.execute('SELECT digest,receipt FROM tasks WHERE id=?',(task['task_id'],)).fetchone()
   if old:
    if old[0]!=d:raise ValueError('task id conflict')
    return {'replayed':True,'native_invocations_this_call':0,'receipt':json.loads(old[1])}
   verify_pins();items={};calls=0;start=time.monotonic()
   for s in order:
    kind=s['kind'];key=hashobj([kind,s['payload']]);deps=s['depends_on'];p=s['payload'];group=GROUP[kind]
    result=None;reason=None;cpu=0;wall=0;affinity=None;sentinel=None
    if any(items[x]['status']!='candidate' for x in deps):status='skipped_dependency';reason='dependency_not_candidate'
    elif self.db.execute("SELECT 1 FROM feedback WHERE claim_key=? AND outcome='counterproof'",(key,)).fetchone():status='abstain';reason='prior_counterproof_same_input_requires_new_evidence'
    else:
     if kind=='meta_review':
      donor=next(items[x]['native'] for x in deps if items[x]['specialist']=='numeric_formula');p={**p,'donor':donor}
     out=self.invoke(kind,p);calls+=1;cpu=out.get('cpu_seconds');wall=out.get('wall_seconds');affinity=out.get('cpu_affinity_verified');sentinel=out.get('environment_sentinel_absent')
     if out.get('ok') is True and affinity is True and sentinel is True and type(out.get('result')) is dict and out['result'].get('status') in ('candidate','blocked','abstain'):
      result=out['result'];status=result['status']
     else:status='error';reason=out.get('error','invalid_native_result')
    c={'id':s['id'],'specialist':kind,'scope':'synthetic_fixture_only','status':status,'reason':reason,'dependencies':deps,'claim_key':key,'source':self.pins[group],'native':result,'cpu_seconds':cpu,'wall_seconds':wall,'cpu_affinity_verified':affinity,'environment_sentinel_absent':sentinel,'model_tokens':0,'external_actions':False,'promoted':False}
    c['proof_sha']=hashobj(c);items[s['id']]=c
   receipt={'schema':'bim.cognitive.receipt/1','task_id':task['task_id'],'goal':task['goal'],'mode':'simple' if len(order)==1 else 'complex_dag','task_sha':d,'state':'candidate_review_only' if all(x['status']=='candidate' for x in items.values()) else 'partial_or_abstain','contributions':list(items.values()),'native_invocations':calls,'model_tokens':0,'external_actions':False,'promoted':False,'elapsed_seconds':round(time.monotonic()-start,6)}
   receipt['receipt_sha']=hashobj(receipt);self.db.execute('INSERT INTO tasks VALUES(?,?,?)',(task['task_id'],d,canon(receipt)));self.db.commit()
   return {'replayed':False,'native_invocations_this_call':calls,'receipt':receipt}
 def feedback(self,event_id,task_id,formula_step,meta_step):
  if not all(type(x) is str and ID.fullmatch(x) for x in (event_id,task_id,formula_step,meta_step)):raise ValueError('feedback id')
  with self.lock:
   row=self.db.execute('SELECT receipt FROM tasks WHERE id=?',(task_id,)).fetchone()
   if not row:raise ValueError('unknown task')
   r=json.loads(row[0]);hc=r.pop('receipt_sha')
   if hashobj(r)!=hc:raise ValueError('receipt invalid')
   items={x['id']:x for x in r['contributions']};a=items.get(formula_step);b=items.get(meta_step)
   if not a or not b or a['specialist']!='numeric_formula' or b['specialist']!='meta_review' or formula_step not in b['dependencies'] or a['status']!='candidate' or not b['native']:raise ValueError('only formula + actual meta feedback')
   for c in (a,b):
    if hashobj({k:v for k,v in c.items() if k!='proof_sha'})!=c['proof_sha']:raise ValueError('contribution tamper')
   pr=b['native']['proof'];state=pr.get('estado');motivo=pr.get('motivo')
   if state=='apta_para_revisao':outcome='candidate_review_only'
   elif state=='nao_sei' and motivo=='contraevidencia_local':outcome='counterproof'
   else:raise ValueError('no discriminating feedback')
   rec=(event_id,a['claim_key'],task_id,formula_step,meta_step,b['proof_sha'],outcome)
   old=self.db.execute('SELECT id,claim_key,task_id,source_step,proof_step,proof_sha,outcome FROM feedback WHERE id=? OR (task_id=? AND source_step=? AND proof_step=?)',(event_id,task_id,formula_step,meta_step)).fetchone()
   if old:
    if old!=rec:raise ValueError('duplicate feedback conflict')
    return {'replayed':True,'outcome':outcome,'promoted':False}
   self.db.execute('INSERT INTO feedback VALUES(?,?,?,?,?,?,?)',rec);self.db.commit()
   return {'replayed':False,'outcome':outcome,'promoted':False}
 def counts(self):return {k:self.db.execute('SELECT count(*) FROM '+k).fetchone()[0] for k in ('tasks','feedback')}
 def close(self):self.db.close()

