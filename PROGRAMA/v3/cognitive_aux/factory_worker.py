"""Native factory calls on explicitly artificial data; fixed imports only, no model, no external operations."""
import os,sys,json,math,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[k]='1'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def checknum(rows,lo=12,hi=64):
 if type(rows) is not list or not lo<=len(rows)<=hi or any(type(r) is not list or len(r)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e6 for x in r) for r in rows) or len({r[0] for r in rows})!=len(rows):raise ValueError('numeric rows bounded and distinct')
 return rows
def rules(p):
 from mre import MotorRegras,Regra,Observacao
 if type(p) is not dict or set(p)!={'observations'} or type(p['observations']) is not dict or set(p['observations'])!={'sample_ready','limit_ok','error'} or any(x is not None and type(x) is not bool for x in p['observations'].values()):raise ValueError('synthetic observations only')
 m=MotorRegras()
 rs=[Regra('fixture-allow',((('sample_ready',True),('limit_ok',True)),),'permitir:review_fixture',3,'validado'),Regra('fixture-block',((('error',True),),),'proibir:review_fixture',1,'validado')]
 # Authority is confined to the synthetic test object, never the user's real rules.
 for r in rs:m.autorizar(r)
 obs=[Observacao(k,v,'synthetic_fixture') for k,v in p['observations'].items()]
 v=m.decidir(rs,obs,'review_fixture')
 return {'status':'candidate' if v=='permitido' else 'blocked' if v=='proibido' else 'abstain','native_verdict':v,'decision_is_authorization':False,'evaluations':[m.avaliar(r,obs).value for r in rs]}
def formulas(p):
 from fabrica.engine import discover
 if type(p) is not dict or set(p)!={'samples'}:raise ValueError('numeric samples only')
 rows=checknum(p['samples'])
 r=discover([[x] for x,y in rows],[y for x,y in rows],['x'],seed=73,quick=True,advanced=False,atol=1e-6,rtol=1e-5)
 keep={k:r[k] for k in ('estado','variaveis','dominio_observado','expressao','familia','tolerancias','treino','selecao','teste')}
 return {'status':'candidate' if r['estado']=='validada_empiricamente' else 'abstain','native_verdict':r['estado'],'donor':keep,'input_x':[x for x,y in rows],'units':{'x':'mm','y':'mm'},'context':{'modelo':'sensor_artificial_v1'},'externally_verified':False}
def recipes(p):
 from aprendiz_review import review
 if type(p) is not dict or set(p)!={'fixture'}:raise ValueError('synthetic transition only')
 r=review(p['fixture'])
 out={k:r.get(k) for k in ('estado','motivo','passos','testemunhos','estado_final','executado','promovido','evidencia_sha256')}
 if r['executado'] or r['promovido']:raise ValueError('native scope breached')
 return {'status':'candidate' if r['estado']=='sequencia_observada_verificada' else 'abstain','native_verdict':r['estado'],'review':out}
def meta(p):
 from meta import Metacognicao
 from transferencia_formulas import preparar_candidato,importar_candidato,avaliar_candidato,rascunho_para_revisao
 if type(p) is not dict or set(p)!={'fresh','donor'}:raise ValueError('meta needs actual dependency')
 fresh=checknum(p['fresh'],6,32);d=p['donor'];m=Metacognicao();before=canon(m.exp['biblioteca'])
 packet=preparar_candidato(d['donor'],d['input_x'],unidades=d['units'],contexto=d['context'])
 ident=importar_candidato(m,packet)
 result=avaliar_candidato(m,ident,fresh,unidades=d['units'],contexto=d['context'])
 ready=result['estado']=='apta_para_revisao';draft=rascunho_para_revisao(m,ident) if ready else None
 if canon(m.exp['biblioteca'])!=before or result.get('promovido'):raise ValueError('native library mutated')
 return {'status':'candidate' if ready else 'abstain','native_verdict':result['estado'],'proof':result,'library_preserved':True,'promotion':False,'draft_candidate':bool(draft)}
if __name__=='__main__':
 group=sys.argv[1] if len(sys.argv)==2 else ''
 if group not in ('rules','formulas','recipes','meta'):raise SystemExit(2)
 # Only own worker: enforce and verify one logical CPU.
 if os.name=='nt':
  import ctypes
  from ctypes import wintypes
  k=ctypes.WinDLL('kernel32',use_last_error=True)
  k.GetCurrentProcess.restype=wintypes.HANDLE
  k.GetProcessAffinityMask.argtypes=[wintypes.HANDLE,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
  k.SetProcessAffinityMask.argtypes=[wintypes.HANDLE,ctypes.c_size_t]
  handle=k.GetCurrentProcess();pm=ctypes.c_size_t();sm=ctypes.c_size_t()
  if not k.GetProcessAffinityMask(handle,ctypes.byref(pm),ctypes.byref(sm)) or not pm.value:raise SystemExit('affinity query failed')
  mask=pm.value & -pm.value
  if not k.SetProcessAffinityMask(handle,mask) or not k.GetProcessAffinityMask(handle,ctypes.byref(pm),ctypes.byref(sm)) or pm.value!=mask:raise SystemExit('affinity cap failed')
 elif hasattr(os,'sched_getaffinity'):
  allowed=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(allowed)})
  if len(os.sched_getaffinity(0))!=1:raise SystemExit('affinity cap failed')
 else:raise SystemExit('affinity unavailable')
 affinity_verified=True
 sentinel_absent='BIM_QA_ENV_SENTINEL' not in os.environ
 if not sentinel_absent:raise SystemExit('unexpected sentinel environment')
 sys.path.insert(0,str(ROOT/'vendor'/group))
 if group in ('formulas','meta'):
  # Isolated Python mode omits user site. Load only the known installed NumPy
  # package by its fixed module path; do not process .pth or arbitrary imports.
  import importlib.util
  if importlib.util.find_spec('numpy') is None:
   q=Path.home()/'AppData'/'Roaming'/'Python'/('Python'+str(sys.version_info.major)+str(sys.version_info.minor))/'site-packages'/'numpy'/'__init__.py'
   if not q.is_file():raise SystemExit('known NumPy unavailable')
   spec=importlib.util.spec_from_file_location('numpy',q,submodule_search_locations=[str(q.parent)])
   m=importlib.util.module_from_spec(spec);sys.modules['numpy']=m;spec.loader.exec_module(m)
 start=time.process_time()
 try:
  raw=sys.stdin.buffer.read(65537)
  if not 0<len(raw)<=65536:raise ValueError('payload bound')
  p=json.loads(raw)
  result={'rules':rules,'formulas':formulas,'recipes':recipes,'meta':meta}[group](p)
  print(canon({'ok':True,'result':result,'cpu_seconds':round(time.process_time()-start,6),'model_tokens':0,'cpu_affinity_verified':affinity_verified,'environment_sentinel_absent':sentinel_absent}))
 except Exception as e:
  # Error class only; never reveal local paths, raw input or source.
  print(canon({'ok':False,'error':type(e).__name__,'cpu_seconds':round(time.process_time()-start,6),'model_tokens':0,'cpu_affinity_verified':affinity_verified,'environment_sentinel_absent':sentinel_absent}))


