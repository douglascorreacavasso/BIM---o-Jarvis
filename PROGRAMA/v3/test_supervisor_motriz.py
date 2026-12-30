import pathlib,tempfile,unittest,json,hashlib,os,urllib.request,sys
from unittest.mock import patch
import supervisor_motriz as sm
from runtime import Store
from server import App
from supervisor_motriz import Supervisor,SCHEMA,hashfile,Refused
from supervisor_entry import NoInference,measure
ROOT=pathlib.Path(__file__).resolve().parents[2]
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d),encoding='utf8')
class MockClient:
 def __init__(self):self.calls=[];self.status_ports=[];self.p={'state':'idle','mode':'auditado','batch_size':1};self.authorized=True;self.pending=1;self.fail=False
 def status(self,port):self.status_ports.append(port);return {'processor':{**self.p,'completed':[]},'queue':{'counts':{'descoberto':105},'total':105},'token':'ephemeral-test-not-persisted','bim_authorized':self.authorized,'automatic_publication':False,'audited_pending':self.pending}
 def request(self,port,action,body,csrf):
  self.calls.append((port,action,body,csrf))
  if self.fail:raise OSError('uncertain')
  self.p['state']='running'
  return {'ok':True}
class FX:
 def __init__(self):
  self.e=tempfile.TemporaryDirectory(dir=ROOT);self.c=tempfile.TemporaryDirectory()
  E=pathlib.Path(self.e.name);C=pathlib.Path(self.c.name)
  self.worker=E/'lote50_minerar.py';self.worker.write_text('# fixture only',encoding='utf8')
  self.status=E/'LOTE50-STATUS.json';self.lock=E/'LOTE50.lock';self.lock.write_bytes(b'0');self.origin=E/'origin';self.origin.mkdir()
  self.python=pathlib.Path(r'C:\Python314\python.exe')
  self.mexe=C/'MOTRIZ.exe';self.mexe.write_bytes(b'fake-no-execution')
  self.cap=C/'dados'/'fila_experiencias'/'runtime-capability.json'
  self.stage=E/'stage';self.stage.mkdir()
  self.recipe={'schema':SCHEMA,'approved':True,'scope':['lote50-e','motriz-auditado'],'mining':{'worker':str(self.worker),'worker_sha256':hashfile(self.worker),'python':str(self.python),'python_sha256':hashfile(self.python),'status':str(self.status),'lock':str(self.lock),'origin':str(self.origin)},'motriz':{'exe':str(self.mexe),'capability':str(self.cap)},'policy':{'batch_size':1,'mode':'auditado','poll_seconds':30,'resume_on_logon':True}}
  self.live={26120:(self.python,self.worker)};self.clock=1000.;self.boot_id=12;self.good=True;self.lock_free=True;self.launches=[];self.client=MockClient();self.put()
 def put(self,state='processing'):
  save(self.status,{'state':state,'pid':26120,'source':str(self.origin),'source_changes':0,'training_claim':False,'directory_progress':[['complete',10]],'file_status':[['extracted',2,100]]})
 def cap_ready(self):
  save(self.cap,{'schema':'motriz-supermotor-processor/1','host':'127.0.0.1','port':19999,'pid':12345,'processor_available':True,'candidate':'r1'});self.live[12345]=(self.mexe,None)
 def match(self,pid,exe,script=None):return self.live.get(pid)==(exe,script)
 def launch(self,exe,args,cwd):
  self.launches.append((exe,args,cwd));pid=20000+len(self.launches);self.live[pid]=(exe,pathlib.Path(args[1]) if args else None);return pid
 def sup(self):
  return Supervisor(Store(self.stage),self.recipe,resource=lambda p:{'cpu_pct':20 if self.good else 90,'ram_gib':10,'e_free_gib':100},clock=lambda:self.clock,boot_id=lambda:self.boot_id,match_pid=self.match,any_motriz=lambda x:any(y==(x,None) for y in self.live.values()),lock_probe=lambda p:self.lock_free,launch=self.launch,client=self.client)
 def close(self):self.e.cleanup();self.c.cleanup()
class Tests(unittest.TestCase):
 def setUp(self):self.f=FX();self.s=self.f.sup()
 def tearDown(self):self.s.close();self.f.close()
 def test_alive_no_duplicate(self):
  d=self.s.tick();self.assertEqual(d['mining']['phase'],'running');self.assertFalse(self.f.launches);self.assertEqual(d['motriz']['phase'],'waiting_native_version')
 def test_guard(self):
  self.f.live.clear();self.f.good=False;d=self.s.tick();self.assertEqual(d['mining']['phase'],'waiting_resources');self.assertFalse(self.f.launches)
 def test_resume_once(self):
  self.f.live.clear();d=self.s.tick();self.assertEqual(d['mining']['phase'],'starting');self.assertEqual(len(self.f.launches),1);self.assertEqual(self.f.launches[0][1],['-B',self.f.worker]);self.s.tick();self.assertEqual(len(self.f.launches),1)
 def test_existing_lock(self):
  self.f.live.clear();self.f.lock_free=False;self.assertEqual(self.s.tick()['mining']['phase'],'waiting_lock');self.assertFalse(self.f.launches)
 def test_terminal_and_notice_restart(self):
  self.f.live.clear();self.f.put('extraction_pass_terminal');a=self.s.tick();self.assertEqual(a['mining']['phase'],'completed');self.s.close();self.s=self.f.sup();b=self.s.tick();self.assertEqual(a['notices'],b['notices']);self.assertFalse(self.f.launches);self.assertTrue(self.s.s.check_chain())
 def test_hash_changed(self):
  self.f.live.clear();self.f.worker.write_text('# changed');self.assertEqual(self.s.tick()['mining']['phase'],'held');self.assertFalse(self.f.launches)
 def test_offline_capability(self):
  self.assertEqual(self.s.tick()['motriz']['phase'],'waiting_native_version');self.assertFalse(self.f.client.calls)
 def test_motriz_optin(self):
  self.f.cap_ready();self.f.client.authorized=False;self.assertEqual(self.s.tick()['motriz']['phase'],'waiting_ui_authorization');self.assertFalse(self.f.client.calls)
 def test_native_audited_exact(self):
  self.f.cap_ready();d=self.s.tick();self.assertEqual(d['motriz']['phase'],'request_sent');self.assertEqual(self.f.client.calls[0][2],{'confirmed':True,'source':'bim','mode':'auditado','batch_size':1});self.s.tick();self.assertEqual(len(self.f.client.calls),1);self.assertNotIn('ephemeral-test',json.dumps(self.s.s.get_checkpoint('motriz-supervisor-v1')))
 def test_no_started_without_audited(self):
  self.f.cap_ready();self.f.client.pending=0;self.s.tick();self.assertFalse(self.f.client.calls)
 def test_manual_pause_never_resumed(self):
  self.f.cap_ready();self.f.client.p['state']='paused';self.s.tick();self.assertFalse(self.f.client.calls)
 def test_paused_recovery_resumes(self):
  self.f.cap_ready();self.f.client.p['state']='paused_recovery';self.s.tick();self.assertEqual(self.f.client.calls[0][1:3],('resume',{'confirmed':True,'source':'bim'}))
 def test_motriz_boot_resume_once(self):
  self.f.cap_ready();self.f.client.p['state']='running';self.s.tick();self.s.close();self.f.boot_id+=1;del self.f.live[12345];self.s=self.f.sup();d=self.s.tick();self.assertEqual(d['motriz']['phase'],'starting');self.assertEqual(self.f.launches[-1][0],self.f.mexe);self.s.tick();self.assertEqual(len(self.f.launches),1)
 def test_pause_persistence(self):
  self.s.control({'action':'pause','confirmed':True});self.s.close();self.s=self.f.sup();self.f.live.clear();d=self.s.tick();self.assertFalse(d['enabled']);self.assertFalse(self.f.launches);self.s.control({'action':'resume','confirmed':True});self.assertTrue(self.s.public()['enabled'])
 def test_uncertain_native_no_repeat(self):
  self.f.cap_ready();self.f.client.fail=True;self.s.tick();self.f.clock+=60;self.s.tick();self.assertEqual(len(self.f.client.calls),1)
 def test_dynamic_motriz_port(self):
  self.f.cap_ready();self.f.client.p['state']='running';self.s.tick();a=json.loads(self.f.cap.read_text());a['port']=21111;save(self.f.cap,a);b=self.s.tick();self.assertEqual(b['motriz']['port'],21111);self.assertEqual(self.f.client.status_ports,[19999,21111]);self.assertFalse(self.f.client.calls)
 def test_single_instance(self):
  with self.assertRaises(Refused):self.f.sup()
 def test_actual_app_entrypoint(self):
  self.s.close();app=App(self.f.stage,inference=False,broker=NoInference(),measure=measure);self.s=self.f.sup();app.motriz_supervisor=self.s;url=app.web()
  try:
   self.s.set_ui_url(url);self.s.tick()
   o=urllib.request.build_opener(urllib.request.ProxyHandler({}))
   u=lambda p:json.load(o.open(url+p,timeout=2))
   self.assertEqual(u('/api/motriz-supervisor/status')['mining']['phase'],'running')
   def post(p,x):
    return json.load(o.open(urllib.request.Request(url+p,data=json.dumps(x).encode(),method='POST',headers={'Content-Type':'application/json','Origin':url,'X-BIM-UI':'1'}),timeout=2))
   self.assertFalse(post('/api/motriz-supervisor/control',{'action':'pause','confirmed':True})['enabled'])
   with self.assertRaises(Exception):post('/api/cognitive',{})
   self.assertEqual(len(list(self.f.stage.glob('*.sqlite'))),11)
  finally:app.close()
class CampaignTests(unittest.TestCase):
 def setUp(self):
  self.f=FX();self.s=self.f.sup();self.f.cap_ready()
  c=json.loads(self.f.cap.read_text());c.update(candidate='r2',campaign_schema='motriz-campaign/1');save(self.f.cap,c)
  self.pin=patch.object(sm,'MOTRIZ_R2_SHA256',hashfile(self.f.mexe));self.pin.start()
  self.camp={'enabled':True,'mode':'series-r24','status':'ready','remaining':3,'next_seed':777,'batch_size':1,'manual_paused':False,'pending':True,'used_seed_count':0,'deadline':2800}
  self.status0=self.f.client.status
  self.f.client.status=lambda port:{**self.status0(port),'campaign':dict(self.camp)}
  self.f.client.p.update(state='completed',lease=None)
 def tearDown(self):
  self.s.close();self.f.close();self.pin.stop()
 def test_exact_seed_and_repeat(self):
  self.assertEqual(self.s.tick()['motriz']['phase'],'request_sent')
  self.assertEqual(self.f.client.calls[0][2],{'confirmed':True,'source':'bim','mode':'series-r24','batch_size':1,'seed':777})
  self.f.clock+=31;self.f.client.p['state']='completed';self.camp['remaining']=2;self.s.tick()
  self.assertEqual(len(self.f.client.calls),1)
  self.camp['next_seed']=778;self.s.tick();self.assertEqual(len(self.f.client.calls),2)
 def test_optin_missing(self):
  self.f.client.authorized=False;self.s.tick();self.assertFalse(self.f.client.calls)
 def test_campaign_manual_pause(self):
  self.camp['manual_paused']=True;self.s.tick();self.assertFalse(self.f.client.calls)
 def test_native_busy_lease(self):
  self.f.client.p['lease']='busy';self.s.tick();self.assertFalse(self.f.client.calls)
 def test_budget(self):
  self.camp['remaining']=4;self.s.tick();self.assertFalse(self.f.client.calls)
 def test_deadline(self):
  self.camp['deadline']=2801;self.s.tick();self.assertFalse(self.f.client.calls)
 def test_expired(self):
  self.camp['deadline']=999;self.s.tick();self.assertFalse(self.f.client.calls)
 def test_triagem_resume(self):
  self.camp.update(mode='triagem',status='running')
  self.f.client.p.update(state='paused_recovery',mode='triagem',source='bim',batch_size=1)
  self.s.tick();self.assertEqual(self.f.client.calls[0][1:3],('resume',{'confirmed':True,'source':'bim'}))
 def test_series_recovery_refused(self):
  self.camp.update(status='running');self.f.client.p.update(state='paused_recovery',mode='series-r24',source='bim');self.s.tick();self.assertFalse(self.f.client.calls)
 def test_pinned_exe(self):
  self.f.mexe.write_bytes(b'other');self.s.tick();self.assertFalse(self.f.client.calls);self.assertEqual(self.f.client.status_ports,[])
 def test_uncertain_after_restart(self):
  self.f.client.fail=True;self.s.tick();self.s.close();self.s=self.f.sup();self.f.clock+=31;self.camp['next_seed']=778;self.s.tick();self.assertEqual(len(self.f.client.calls),1)
if __name__=='__main__':unittest.main(verbosity=2)
