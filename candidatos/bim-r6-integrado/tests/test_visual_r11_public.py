import sys,time,types,json,copy,unittest,tempfile,threading
from pathlib import Path
D=Path(__file__).resolve().parent
# For CI, source may be the repository's PROGRAMA/ccs-chat-r4; cloud fixture sets QA.
Q=D/'qa'/'ccs-chat-r4'
if not Q.is_dir():Q=D.parent/'ccs-chat-r4'
sys.path.insert(0,str(Q))
from bim_ccs_workspace import typed_managed_projects,ProjectCatalog,WorkspaceRouter,ROOT_PROJECT
from bim_native_project_catalog import ManagedCatalogAdapter
from bim_ccs_three_pane import ThreePaneWindow
from bim_ccs_conversation import Task
from bim_ccs_threads import MANAGER
NOW=time.time()
def task(rid,phase='prepared',route='improve',receipts=0,last=None,next0='request_native_planning_authority'):
 return {'id':rid,'phase':phase,'route':route,'receiptCount':receipts,'lastEvidenceAt':last,'lastAttemptAt':last,'lastReceiptId':'native-rec-'+rid if receipts else None,'lastReceiptState':'received' if receipts else None,'nextAction':next0,'executed':False,'objectiveComplete':False,'authority':'none_currently_verified'}
def row(char,label,tasks,phase=None,next0='request_native_planning_authority'):
 pid='local-'+char*64
 return {'id':'rip-'+char*32+'-development','label':label,'phase':phase or tasks[0]['phase'],'detail':'not displayed','managedReadOnly':True,'nativeProjectId':pid,'requestIds':[t['id'] for t in tasks],'nativeNext':next0,'receiptPending':True,'objectiveComplete':False,'executionConfirmed':False,'authority':'none_currently_verified','observedAt':NOW,'registrationDigest':'f'*64,'nativeDialogueSha':'e'*64 if tasks else None,'nativeReceiptCount':sum(t['receiptCount'] for t in tasks),'latestReceiptId':None,'latestReceiptState':None,'nativeTasks':tasks,'legacyProjectId':None,'companionJobId':None,'verifiedAliases':[]}
def fixture():
 return [row('a','Projeto A',[task('request-multi')]),row('b','Projeto B',[task('request-robo-a','native_execution_uncertain','improve',2,NOW-10,'reconcile_native_receipt_no_replay'),task('request-robo-b','native_clarification_required','adjust',0,None,'resolve_native_clarification')],next0='reconcile_native_receipt_no_replay'),row('c','Fonte Histórica C Limpa',[task('request-vizi')],next0='read_native_candidate_comparison_and_independent_pending_proofs')]
def catalog(rows,old=None,store=None):
 mgr=types.SimpleNamespace(source=types.SimpleNamespace(stage=None))
 router=types.SimpleNamespace(current_tasks=lambda:{'mining':Task('mining','Mineração','running','observação',0,False)},turn=lambda *a: {'intent':'root'})
 if store is None:store=types.SimpleNamespace(saved_projects=lambda:[])
 c=ProjectCatalog(mgr,router,store,provider=(lambda:old) if old is not None else None,managed_provider=lambda:rows)
 return c,router
class Tests(unittest.TestCase):
 def test_three_native_records_four_requests(self):
  rows=typed_managed_projects(fixture(),lambda:NOW)
  self.assertEqual([p.label for p in rows],['Projeto A','Projeto B','Fonte Histórica C Limpa']);self.assertEqual([len(p.tasks) for p in rows],[1,2,1])
  robo=rows[1];a,b=robo.tasks
  self.assertIn('2',a.detail);self.assertIn('native-rec-request-robo-a',a.detail);self.assertIn('Conciliar recibo nativo sem repetir',a.detail);self.assertIn('Última tentativa nativa:',a.detail);self.assertIn('não comprovada',b.detail)
  v=rows[2].tasks[0];self.assertIn('provas independentes pendentes',v.detail)
 def test_bad_projection_flags(self):
  for field,val in [('executionConfirmed',True),('objectiveComplete',True),('authority','granted'),('managedReadOnly',False),('receiptPending',False),('registrationDigest','invalid'),('observedAt',NOW-401),('requestIds',[]),('nativeReceiptCount',999),('verifiedAliases',['local-'+'b'*64])]:
   r=fixture();r[0][field]=val;self.assertEqual(len(typed_managed_projects(r,lambda:NOW)),2,field)
 def test_task_bad_flags(self):
  for field,val in [('executed',True),('objectiveComplete',True),('authority','granted'),('lastAttemptAt',NOW+100),('receiptCount',10),('nextAction','submit_command')]:
   r=fixture();r[0]['nativeTasks'][0][field]=val;self.assertEqual(len(typed_managed_projects(r,lambda:NOW)),2,field)
 def test_duplicate_identity_fail_closed(self):
  r=fixture();r.append(copy.deepcopy(r[0]));self.assertEqual(len(typed_managed_projects(r,lambda:NOW)),2)
 def test_registration_not_objective(self):
  r=row('d','Projeto cadastrado',[],phase='registered_no_objective',next0='inspect_native_contract_and_proofs')
  x=typed_managed_projects([r],lambda:NOW)[0].tasks[0];self.assertEqual(x.id,'registration-observation');self.assertIn('não é execução',x.detail);self.assertIn('nenhum pedido',x.detail)
 def test_existing_intake_exact_id_replaced_not_duplicate(self):
  r=fixture();old=[{'project_id':r[0]['nativeProjectId'],'label':'Projeto A intake','state':'pending_review','receipt_id':'fake-registration-receipt','registered_in_rip':True,'receipt_verified':True,'tasks':[{'id':'old-admission','label':'Revisão','state':'pending_review','detail':'revisão'}]}]
  c,_=catalog(r,old);p=c.refresh();self.assertEqual(len(p),4);self.assertEqual(p[r[0]['nativeProjectId']].tasks[0].id,'request-multi')
 def test_clean_and_legacy_distinct(self):
  r=fixture();old=[{'project_id':'local-'+'d'*64,'label':'Fonte Histórica C','state':'pending_review','receipt_id':'legacy-review','registered_in_rip':True,'receipt_verified':True,'tasks':[{'id':'megavisi-development','label':'Revisão','state':'pending_review','detail':'HOLD'}]}]
  c,_=catalog(r,old);p=c.refresh();self.assertEqual(len(p),5);self.assertIn('local-'+'d'*64,p);self.assertIn('local-'+'c'*64,p)
  w=WorkspaceRouter(c.root_router,c);self.assertEqual(w.turn(('local-'+'c'*64,MANAGER),'status Fonte Histórica C Limpa')['intent'],'status');self.assertEqual(w.turn(('local-'+'c'*64,MANAGER),'status Fonte Histórica C Limpa e Fonte Histórica C')['intent'],'blocked')
 def test_stale_preserved_but_not_active(self):
  r=fixture();c,router=catalog(r);first=c.refresh();self.assertIn('local-'+'a'*64,first);r.clear();last=c.refresh();p=last['local-'+'a'*64];self.assertFalse(p.fresh);self.assertNotIn(p.id,c.current)
 def test_scoped_manager_commands_no_dispatch(self):
  r=fixture();c,router=catalog(r);c.refresh();w=WorkspaceRouter(router,c);a,b=r[:2]
  result=w.turn((b['nativeProjectId'],MANAGER),'qual é o status?');self.assertEqual(result['intent'],'status');self.assertIn('request-robo-a',result['message']);self.assertIn('não comprovadas',result['message']);self.assertNotIn('request-multi',result['message'])
  self.assertEqual(w.turn((a['nativeProjectId'],'request-robo-a'),'status')['intent'],'blocked')
  self.assertEqual(w.turn((a['nativeProjectId'],MANAGER),'autorize e execute')['intent'],'blocked')
  self.assertEqual(w.turn((a['nativeProjectId'],MANAGER),'continue')['intent'],'proposal')
 def test_ring_actual_method(self):
  p=typed_managed_projects(fixture(),lambda:NOW)[1];out=[]
  fake=types.SimpleNamespace(current={t.id:t for t in p.tasks},active_project=p.id,selected='request-robo-a',show_ring_detail=out.append)
  ThreePaneWindow.refresh_info(fake);self.assertIn('Última tentativa nativa:',out[0]);self.assertIn('native-rec-request-robo-a',out[0]);self.assertIn('Conciliar recibo nativo sem repetir',out[0]);self.assertNotIn('request-robo-b',out[0])
 def test_background_adapter_only_jobs(self):
  seen=[]
  class Context:
   def jobs(self):seen.append(1);return fixture()+[{'id':'legacy'}]
   def __getattr__(self,x):raise AssertionError('only read-only jobs allowed')
  clock=[1];a=ManagedCatalogAdapter(Context,now=lambda:clock[0]);a._publish();self.assertEqual(len(a.published),3);self.assertEqual(seen,[1]);clock[0]=40
  with a.lock:a.inflight=True
  self.assertEqual(a(),[])
if __name__=='__main__':unittest.main(verbosity=2)
