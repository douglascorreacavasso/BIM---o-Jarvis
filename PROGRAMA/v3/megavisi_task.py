"""BIM -> RIP MegaVisi phase 1 receipt. Independent reimplementation, no deletion."""
from pathlib import Path
import hashlib,json,os,subprocess,time,uuid,sys
SCHEMA='bim-megavisi-development/1'
JOB='megavisi-development'
NODE_SCRIPT="""const fs=require('node:fs'); const mod=process.argv[1]; const payload=JSON.parse(fs.readFileSync(0,'utf8')); if(payload.schema!=='bim-rip-megavisi-request/1'||payload.stage!==1||payload.capability!=='installed_cloner_metadata_report'||payload.intent!=='independent_reimplementation')throw Error('scope refused'); const report=require(mod)().report(payload.inventory); console.log(JSON.stringify({schema:report.schema,platform:report.platform,confidence:report.confidence,totalFiles:report.totalFiles,totalBytes:report.totalBytes,dataFiles:report.dataFiles,inbox_ack:{schema:'bim-rip-phase1-inbox-ack/1',request_id:payload.id,accepted_scope:payload.capability,stage:payload.stage,intent:payload.intent,admitted_for_development:false,metadata_report_received:true}}));"""
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def atomic(p,obj):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(tmp,p)
def approved_request():
    return {'schema':'bim-rip-megavisi-request/1','id':'megavisi-phase1','objective':JOB,'name':'MegaVisi','manager':'BIM','developer':'RIP','stage':1,'intent':'independent_reimplementation','capability':'installed_cloner_metadata_report','phase1_goal':'Versão funcional própria equivalente ao VisiPics, sem copiar fonte/binários sem licença.',
     'phase1_acceptance':['selecionar pastas e exclusões','detectar igualdade byte a byte separadamente de similaridade visual','filtros de similaridade e revisão visual dos grupos','relatório com seleção de keeper, sem exclusão automática','testes sintéticos positivos/negativos, execução local e evidência de entrega'],
     'phase2':{'dispatch':False,'gate':'phase1_delivery_verified','goal':'melhorar RAM usando lotes, limite de memória, checkpoints persistentes, índices compactos e paginação; validar ganhos contra a fase 1'},
     'safety':{'no_original_binary_copy':True,'no_proprietary_source':True,'no_personal_image_access':True,'no_delete':True,'no_arbitrary_execution':True}}
def resource_ok(s,now):
    r=s.get('resources',{})
    return s.get('schema')=='bim-motriz-supervisor/1' and s.get('enabled') is True and isinstance(s.get('updated'),(int,float)) and -5<=now-s['updated']<=95 and 0<=r.get('cpu_pct',100)<55 and r.get('ram_gib',0)>=6.5 and r.get('e_free_gib',0)>=30
def inventory(root):
    # Direct filename/size metadata only; never read installed VisiPics binaries/content.
    items=[]
    with os.scandir(root) as scan:
        for e in scan:
            if not e.is_file(follow_symlinks=False):continue
            if len(items)>=256:raise ValueError('metadata limit')
            st=Path(e.path).lstat()
            if getattr(st,'st_file_attributes',0)&0x400:continue
            items.append({'path':e.name,'size':st.st_size})
    if not items:raise ValueError('installed inventory empty')
    return items
def phase2_allowed(verified_delivery):
    # A functional candidate needs independent executable + test evidence before phase 2.
    return False # Current Alpha10 has no authenticated delivery contract; never infer from report.
def projection(rec,status,now=None):
    now=time.time() if now is None else now
    if not isinstance(rec,dict) or rec.get('schema')!=SCHEMA or rec.get('id')!=JOB or rec.get('supervisor_pid')!=status.get('pid') or not isinstance(rec.get('updated'),(int,float)) or not -5<=now-rec['updated']<=370 or rec.get('objective_complete') is not False or rec.get('stage_complete') is not False or rec.get('source_changes')!=0 or rec.get('phase') not in ('waiting_rip_capability','waiting_resources','waiting_source','running','held'):return None
    detail=rec.get('detail')
    if not isinstance(detail,str) or not 1<=len(detail)<=800:return None
    return rec['phase'],detail
def api_report(work,items):
    root=work/'newapi-rip-cloner'
    pins={'server.py': '871e9a286ce7c7452c9e5aef25003ca546d325e70ee182159392a8671140bef4', 'rip_cloner_api.py': 'f775957947d2f3044432e338ebc35c4d476ce5bbcc5ee7da88ad7f13292d24ba', 'rip_cloner_runner.cjs': 'b50335d416393fa005aa1cf0c5d5a99cec609f0034d4afe60e42f65104f1f0c6'}
    if any(sha(root/n)!=h for n,h in pins.items()):raise PermissionError('New API runtime pin changed')
    bootstrap="import json,sys; sys.path.insert(0,sys.argv[1]); from rip_cloner_api import report; print(json.dumps(report(json.loads(sys.stdin.read())),ensure_ascii=True))"
    out=subprocess.run([sys.executable,'-B','-I','-c',bootstrap,str(root)],input=json.dumps(items).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=20)
    if out.returncode:raise RuntimeError('New API RIP job failed')
    report=json.loads(out.stdout)
    receipt=report.get('newapi_receipt',{})
    if (report.get('request_id')!='megavisi-phase1' or report.get('admitted_for_development') is not False or receipt.get('state')!='completed' or receipt.get('scope')!='read_only_supplied_metadata' or not receipt.get('receipt_id')):raise ValueError('uncorrelated API receipt')
    report['inbox_ack']={'schema':'bim-rip-phase1-inbox-ack/1','request_id':'megavisi-phase1','accepted_scope':'installed_cloner_metadata_report','stage':1,'intent':'independent_reimplementation','admitted_for_development':False,'metadata_report_received':True}
    return report
def partial_progress(work):
    out={}
    for name,schema,key in [('rip-scaffold-receipt.json','bim-rip-megavisi-scaffold/1','visual_scaffold'),('rip-core-lab-receipt.json','bim-rip-megavisi-core-lab/1','core_lab')]:
        p=work/name
        if not p.is_file() or p.is_symlink() or p.stat().st_size>65536:continue
        x=read(p)
        if x.get('schema')==schema and x.get('phase')==1 and x.get('functional_delivery') is False and x.get('phase2_dispatch') is False and x.get('source_changes')==0:
            out[key]={'receipt_id':x.get('receipt_id'),'compiled':True,'passed':x.get('passed'),'visual_only':x.get('visual_only')}
    return out

def run(stage):
    s=read(stage/'status.json');now=time.time();p=stage/'megavisi-development.json';work=stage/'megavisi-r1'
    req=approved_request();request=work/'phase1-request.json'
    if not work.is_dir():raise PermissionError('local task not provisioned')
    if not request.is_file():atomic(request,req)
    if read(request)!=req:raise PermissionError('request changed; preserve local approval')
    rec={'schema':SCHEMA,'id':JOB,'name':'MegaVisi','manager':'BIM','developer':'RIP','stage':1,'stage_label':'Fase 1: equivalente funcional independente','updated':now,'receipt_id':uuid.uuid4().hex,'supervisor_pid':s.get('pid'),'source_updated':s.get('updated'),'objective_complete':False,'stage_complete':False,'source_changes':0,'phase2_dispatch':False,'phase1_delivery_verified':False,'rip_delivery':False,'dispatch':'not_dispatched'}
    if not resource_ok(s,now) or (stage/'proactivity-stop.flag').exists():
        rec.update(phase='waiting_resources',detail='MegaVisi: fase 1 aguarda recursos/telemetria. Fase 2 não enviada.')
        rec['phase1_milestones']=partial_progress(work)
        atomic(p,rec);return rec
    try:
        config=read(work/'local-pins.json');module=Path(config['module']);node=Path(config['node']);root=Path(config['reference_root'])
        if sha(module)!=config['module_sha256'] or sha(node)!=config['node_sha256']:raise PermissionError('RIP or Node pin changed')
        old=read(work/'rip-preflight.json') if (work/'rip-preflight.json').is_file() else {}
        if old.get('module_sha256')==config['module_sha256'] and old.get('schema')=='bim-rip-megavisi-preflight/1' and (old.get('metadata_report') or {}).get('newapi_receipt',{}).get('request_id')==req['id']:
            proof=old;rec['dispatch']='deduplicated_rip_metadata_preflight'
        else:
            items=inventory(root)
            payload={**req,'inventory':items}
            report=api_report(work,items)
            if report.get('schema')!='rip-clone-report/1' or report.get('totalFiles')!=len(items) or report.get('inbox_ack',{}).get('request_id')!=req['id'] or report['inbox_ack'].get('admitted_for_development') is not False:raise ValueError('RIP response invalid')
            proof={'schema':'bim-rip-megavisi-preflight/1','updated':time.time(),'receipt_id':uuid.uuid4().hex,'module_sha256':config['module_sha256'],'phase1_request_id':req['id'],'metadata_report':report,'source_changes':0,'source_content_reads':0,'functional_delivery':False}
            atomic(work/'rip-preflight.json',proof);rec['dispatch']='rip_installed_module_metadata_preflight'
        report=proof['metadata_report']
        inbox=work/'rip-inbox';inbox.mkdir(exist_ok=True)
        if not (inbox/'phase1-request.json').is_file():atomic(inbox/'phase1-request.json',req)
        if read(inbox/'phase1-request.json')!=req:raise PermissionError('inbox request mismatch')
        atomic(inbox/'phase1-ack.json',{'schema':'bim-rip-phase1-inbox-ack/1','request_id':req['id'],'accepted_scope':'metadata_preflight_only','native_report_receipt':proof['receipt_id'],'updated':proof['updated'],'admitted_for_development':False,'phase2_dispatch':False})
        rec.update(phase='waiting_rip_capability',rip_preflight_receipt_id=proof['receipt_id'],rip_inbox_ack=True,newapi_receipt_id=report['newapi_receipt']['receipt_id'],rip_metadata_files=report['totalFiles'],rip_platform=report['platform'],detail=f'MegaVisi fase 1: RIP analisou {report["totalFiles"]} arquivos por metadados. Pedido funcional registrado; falta o canal RIP de entrega autônoma. Fase 2 (RAM/checkpoints) bloqueada até prova funcional.')
    except (OSError,ValueError,KeyError,RuntimeError,PermissionError,subprocess.TimeoutExpired):
        rec.update(phase='waiting_rip_capability',detail='MegaVisi fase 1: pedido registrado. RIP não confirmou o relatório/recepção; adaptar contrato de tarefa restrita. Fase 2 não enviada.')
    rec['phase1_milestones']=partial_progress(work)
    if rec['phase1_milestones']:
        rec['detail']+=' RIP: protótipo visual compilado; núcleo comparador em laboratório (5 testes); falta integração funcional completa.'
    block=work/'rip-phase1-blocked.json'
    if block.is_file() and not block.is_symlink() and block.stat().st_size<=65536:
        b=read(block)
        if b.get('schema')=='bim-rip-megavisi-phase1-blocked/1' and b.get('functional_delivery') is False and b.get('phase2_dispatch') is False:
            rec.update(phase='held',phase1_execution_blocked_receipt=b.get('receipt_id'),detail='MegaVisi fase 1: RIP compilou candidato; teste WinError 5, artefato ausente. Fase 2 não enviada.')
            try:
                from megavisi_replan import run as replan
                z=replan(work,b)
                matches=sum(x.get('matches_blocked_receipt') is True and x.get('matches_reviewed_github') is True for x in z['source_provenance'])
                desc='ausente' if z['artifact_state']=='missing' else z['artifact_state']
                detected=z.get('security_detection_confirmed') is True
                classification=(z.get('kaspersky_profile_detections') or [{}])[0]
                evidence=('Kaspersky detectou o EXE em '+classification.get('time_local','horário registrado')+' ('+classification.get('detection','detecção registrada')+'; remoção não comprovada).') if detected else 'BIM verificou logs e relatório crítico; causa não confirmada.'
                rec.update(replan_receipt_id=z['receipt_id'],replan_decision_id=z['decision_id'],replan_action=z['next_action'],artifact_state=z['artifact_state'],security_detection_confirmed=detected,security_cause_confirmed=detected,executable_removal_cause_confirmed=False,detail=f'MegaVisi fase 1: WinError 5; artefato {desc}. Fontes {matches}/3 comprovadas. '+evidence+' Próximo: '+z['action_detail']+' Fase 2 não enviada.')
            except (OSError,ValueError,KeyError,RuntimeError,ImportError):pass
    atomic(p,rec);return rec

