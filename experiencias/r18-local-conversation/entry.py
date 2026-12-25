import sys,pathlib,json,time,base64,os,urllib.request
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'source'/'PROGRAMA'/'v3'))
from server import App
from runtime import canonical,sha
from triage_r163 import OBJECTIVE
import psutil
p=psutil.Process();p.cpu_affinity(p.cpu_affinity()[:2])
native=pathlib.Path(os.environ.get('BIM_NATIVE_API',str(ROOT/'new_api_server.py')))
app=App(ROOT/'profile',catalog_path=ROOT/'catalog-portfolio.json',manager_native_path=native,discussion_enabled=True,mini_enabled=True,cognitive_aux_root=ROOT/'cognitive-aux',r16_memory_path=ROOT/'memory'/'experience-r16.sqlite',r16_client='owner-candidate',r162_triage=True,r163_triage=True)
from conversation_r18 import Conversation
app.chat18=Conversation(app)
url=app.web()
def call(path,data=None):
    req=urllib.request.Request(url+path,data=None if data is None else canonical(data).encode(),headers={'Origin':url,'X-BIM-UI':'1','Content-Type':'application/json'})
    try:return json.load(urllib.request.urlopen(req,timeout=20))
    except urllib.error.HTTPError as e:raise RuntimeError(e.read().decode()) from e
try:
    if '--prepare' in sys.argv:
        doc=json.loads((ROOT/'portfolio-private.json').read_text(encoding='utf-8-sig'));items=[]
        for t in doc['tasks']:
            raw={'schema':'bim.owner.portfolio.assignment/1','operator_reported':True,'task_id':t['id'],'project':t['project'],'requested_management':'metadata_review','priority':t['priority'],'status_reported':t['status'],'safe_dispatch':False}
            body=canonical(raw).encode()
            e={'schema':'bim.manager.event.v2','project_id':t['project'],'event_id':'owner-portfolio-'+t['id'],'sequence':1,'previous_event':None,'kind':'json_counts','proof_sha256':sha(body),'claims':{k:{'path':[k],'expected':raw[k]} for k in ('operator_reported','task_id','priority','safe_dispatch')},'relations':[],'operator_context':'Owner assignment metadata only; this receipt does not prove project outcome, execution or authorization for dispatch.'}
            items.append({'event':e,'proof_b64':base64.b64encode(body).decode(),'priority':t['priority'],'depends_on':[]})
        for i in range(0,len(items),8):print(call('/api/manager/queue',{'action':'add','items':items[i:i+8],'confirmed':True}),flush=True)
        if not all(x['state']=='verified' for x in call('/api/manager/queue')['items']):call('/api/manager/queue',{'action':'start','confirmed':True})
        deadline=time.time()+90
        while time.time()<deadline:
            q=call('/api/manager/queue');print('QUEUE',q['mode'],[(x['id'],x['state']) for x in q['items']],flush=True)
            if q['mode']=='complete':break
            time.sleep(1)
        assert len(q['items'])==len(items) and all(x['state']=='verified' for x in q['items']),q
        app.r16.sync_manager(app.s)
        refs={x['id']:x['receipt'] for x in q['items']};tasks=[]
        grant=sha(doc['owner_request_ref'])
        for t in doc['tasks']:
            event='owner-portfolio-'+t['id']
            tasks.append({**t,'revision':1,'objective_key':'management-'+t['id'],'risk':'low','data_scope':'owner_authorized_metadata','authorization':{'state':'granted_local','grant_ref':grant,'scope':t['action']} if t['status']=='pending' else {'state':'pending_review','grant_ref':None,'scope':None},'priority_ref':grant,'depends_on':[],'limits':{'cpu':1,'ram_mb':512,'seconds':45,'gpu':False,'network':False},'evidence':{'event':event,'receipt':refs[event]},'completion':None})
        reg=call('/api/r163',{'action':'register','tasks':tasks,'confirmed':True})
        par={'action':'prioritize','request':'owner-portfolio-20261225','objective':OBJECTIVE,'budget':{'cpu':2,'ram_mb':1024,'seconds':135,'max_proposals':3},'confirmed':True}
        decision=call('/api/r163',par)
        proof={'verified_metadata_receipts':len(refs),'registration':reg,'decision':decision,'portfolio':call('/api/r17/portfolio'),'duplicate_registration':call('/api/r163',{'action':'register','tasks':tasks,'confirmed':True}),'replay':call('/api/r163',par)}
        (ROOT/'qa-portfolio-private.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
        print('PORTFOLIO VERIFIED',len(refs),reg,flush=True)
    else:
        print(url,flush=True);sys.stdin.readline()
finally:app.close()
