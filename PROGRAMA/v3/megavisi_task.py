"""BIM -> RIP MegaVisi phase 1 receipt. Independent reimplementation, no deletion."""
from pathlib import Path
import hashlib,json,os,subprocess,time,uuid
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
def run(stage):
    s=read(stage/'status.json');now=time.time();p=stage/'megavisi-development.json';work=stage/'megavisi-r1'
    req=approved_request();request=work/'phase1-request.json'
    if not work.is_dir():raise PermissionError('local task not provisioned')
    if not request.is_file():atomic(request,req)
    if read(request)!=req:raise PermissionError('request changed; preserve local approval')
    rec={'schema':SCHEMA,'id':JOB,'name':'MegaVisi','manager':'BIM','developer':'RIP','stage':1,'stage_label':'Fase 1: equivalente funcional independente','updated':now,'receipt_id':uuid.uuid4().hex,'supervisor_pid':s.get('pid'),'source_updated':s.get('updated'),'objective_complete':False,'stage_complete':False,'source_changes':0,'phase2_dispatch':False,'phase1_delivery_verified':False,'rip_delivery':False,'dispatch':'not_dispatched'}
    if not resource_ok(s,now) or (stage/'proactivity-stop.flag').exists():
        rec.update(phase='waiting_resources',detail='MegaVisi: fase 1 aguarda recursos/telemetria. Fase 2 não enviada.')
        atomic(p,rec);return rec
    try:
        config=read(work/'local-pins.json');module=Path(config['module']);node=Path(config['node']);root=Path(config['reference_root'])
        if sha(module)!=config['module_sha256'] or sha(node)!=config['node_sha256']:raise PermissionError('RIP or Node pin changed')
        old=read(work/'rip-preflight.json') if (work/'rip-preflight.json').is_file() else {}
        if old.get('module_sha256')==config['module_sha256'] and old.get('schema')=='bim-rip-megavisi-preflight/1' and (old.get('metadata_report') or {}).get('inbox_ack',{}).get('request_id')==req['id']:
            proof=old;rec['dispatch']='deduplicated_rip_metadata_preflight'
        else:
            items=inventory(root)
            payload={**req,'inventory':items}
            out=subprocess.run([str(node),'--max-old-space-size=128','-e',NODE_SCRIPT,str(module)],input=json.dumps(payload).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=15)
            if out.returncode:raise RuntimeError('RIP metadata report refused')
            report=json.loads(out.stdout)
            if report.get('schema')!='rip-clone-report/1' or report.get('totalFiles')!=len(items) or report.get('inbox_ack',{}).get('request_id')!=req['id'] or report['inbox_ack'].get('admitted_for_development') is not False:raise ValueError('RIP response invalid')
            proof={'schema':'bim-rip-megavisi-preflight/1','updated':time.time(),'receipt_id':uuid.uuid4().hex,'module_sha256':config['module_sha256'],'phase1_request_id':req['id'],'metadata_report':report,'source_changes':0,'source_content_reads':0,'functional_delivery':False}
            atomic(work/'rip-preflight.json',proof);rec['dispatch']='rip_installed_module_metadata_preflight'
        report=proof['metadata_report']
        inbox=work/'rip-inbox';inbox.mkdir(exist_ok=True)
        if not (inbox/'phase1-request.json').is_file():atomic(inbox/'phase1-request.json',req)
        if read(inbox/'phase1-request.json')!=req:raise PermissionError('inbox request mismatch')
        atomic(inbox/'phase1-ack.json',{'schema':'bim-rip-phase1-inbox-ack/1','request_id':req['id'],'accepted_scope':'metadata_preflight_only','native_report_receipt':proof['receipt_id'],'updated':proof['updated'],'admitted_for_development':False,'phase2_dispatch':False})
        rec.update(phase='waiting_rip_capability',rip_preflight_receipt_id=proof['receipt_id'],rip_inbox_ack=True,rip_metadata_files=report['totalFiles'],rip_platform=report['platform'],detail=f'MegaVisi fase 1: RIP analisou {report["totalFiles"]} arquivos por metadados. Pedido funcional registrado; falta o canal RIP de entrega autônoma. Fase 2 (RAM/checkpoints) bloqueada até prova funcional.')
    except (OSError,ValueError,KeyError,RuntimeError,PermissionError,subprocess.TimeoutExpired):
        rec.update(phase='waiting_rip_capability',detail='MegaVisi fase 1: pedido registrado. RIP não confirmou o relatório/recepção; adaptar contrato de tarefa restrita. Fase 2 não enviada.')
    atomic(p,rec);return rec

