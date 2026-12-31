import unittest
from bim_fixture_policy import grant_for,decide_fixture,key
A={'association_verified':True,'clean_id':'clean','manifest_sha256':'a'*64,'source_receipt_id':'source-x'}
C={'runner_sha256':'b'*64,'expected_tests':33}
J='example-development'; G=grant_for(J,A,C,'receipt-grant')
E={'job_id':J,'receipt_id':'receipt-grant','fixture_grant':G}
R={'job_id':J,'fixture_grant_id':'receipt-grant','fixture_result':{'status':'synthetic_fixture_verified','passed':33,'source_manifest_sha256':'a'*64,'runner_sha256':'b'*64,'source_receipt_id':'source-x','legacyApproval':False,'objective_complete':False}}
class PolicyTests(unittest.TestCase):
 def test_no_grant(self):self.assertEqual(decide_fixture(J,A,C,[])['state'],'awaiting_authorization')
 def test_valid_grant(self):self.assertTrue(decide_fixture(J,A,C,[E])['dispatch'])
 def test_wrong_job(self):self.assertFalse(decide_fixture('other',A,C,[E])['dispatch'])
 def test_changed_source(self):self.assertFalse(decide_fixture(J,A|{'manifest_sha256':'c'*64},C,[E])['dispatch'])
 def test_changed_runner(self):self.assertFalse(decide_fixture(J,A,C|{'runner_sha256':'d'*64},[E])['dispatch'])
 def test_grant_legacy_true(self):self.assertFalse(decide_fixture(J,A,C,[E|{'fixture_grant':G|{'legacyApproval':True}}])['dispatch'])
 def test_no_contract(self):self.assertEqual(decide_fixture(J,A,None,[E])['state'],'contract_unverified')
 def test_completed_not_repeat(self):self.assertEqual(decide_fixture(J,A,C,[E,R])['state'],'synthetic_fixture_verified')
 def test_invalid_result_no_repeat(self):self.assertEqual(decide_fixture(J,A,C,[E,R|{'fixture_result':{'status':'bad'}}])['state'],'fixture_attempt_not_verified')
 def test_crash_checkpoint(self):self.assertEqual(decide_fixture(J,A,C,[E],{'grant_key':key(G),'state':'dispatch_reserved'})['state'],'dispatch_uncertain')
 def test_new_grant_explicit(self):
  e=E|{'receipt_id':'second','fixture_grant':grant_for(J,A,C,'second')}
  self.assertTrue(decide_fixture(J,A,C,[E,R,e],{'grant_key':key(G),'state':'dispatch_reserved'})['dispatch'])
class WatcherIntegration(unittest.TestCase):
 def test_watcher_native_lock_checkpoint_and_once(self):
  import json,os,sys,tempfile,types
  from pathlib import Path
  from unittest.mock import patch
  import project_manager_watch
  with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='watch-qa-') as t:
   local=Path(t).resolve();stage=local/'BIM'/'supervisao-motriz-v1';stage.mkdir(parents=True)
   history=stage/'chat.json';decisions=stage/'project-manager-decisions.json';watch=stage/'project-manager-watch.json'
   def read(p,*_):
    try:return json.loads(Path(p).read_text('utf8'))
    except OSError:return None
   def atomic(p,v):Path(p).write_text(json.dumps(v),encoding='utf8')
   calls=[]
   class Context:
    def __init__(self,st):assert st==stage
    def jobs(self):return [{'id':J,'label':'Example','phase':'held'}]
    def admission(self,j):return {'native_review_registered':True}
    def independent_source_association(self,j):return A
    def independent_fixture_contract(self,a):return C,None,None
    def objective_plan(self,*args,**kw):return {'invoke_manager':False,'objective_complete':False}
    def run_independent_fixture(self,j):
     assert read(watch)['jobs'][J]['fixture']['state']=='dispatch_reserved'
     calls.append(j['id']);return R['fixture_result']
   class PM:
    def __init__(self,*a):pass
    def turn(self,*a):return None
   c=types.SimpleNamespace(command=lambda *_a,**_k:['python','-B',str(local/'ccs-chat-r4'/'entry.py'),'--history',str(history)])
   mgr=types.SimpleNamespace(ProjectContext=Context,ProjectManager=PM,ManagerModel=lambda x:x,read=read,atomic=atomic)
   host=types.SimpleNamespace(ActivitySource=lambda x:x)
   with patch.dict(os.environ,{'LOCALAPPDATA':str(local)}),patch.dict(sys.modules,{'companion_chat':c,'bim_project_manager':mgr,'bim_ccs_chat_host':host}):
    first=project_manager_watch.run(stage);self.assertEqual(first['jobs'][J]['fixture']['state'],'awaiting_authorization');self.assertFalse(calls)
    atomic(decisions,{'events':[E]})
    second=project_manager_watch.run(stage);self.assertEqual(second['jobs'][J]['fixture']['state'],'synthetic_fixture_verified');self.assertEqual(calls,[J])
    third=project_manager_watch.run(stage);self.assertEqual(third['jobs'][J]['fixture']['state'],'synthetic_fixture_verified');self.assertEqual(calls,[J])
    self.assertFalse(read(decisions)['events'][-1]['objective_complete'])
if __name__=='__main__':unittest.main(verbosity=2)
