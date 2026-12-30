"""Restricted proactive diagnosis for the duplicate-image objective; metadata only."""
from __future__ import annotations
import argparse, json, os, re, stat, time, unicodedata, uuid
from pathlib import Path
SCHEMA = 'bim-duplicate-diagnosis/1'
TTL = 1800
MAX_DIRS = 256
IMAGE_EXT={'.jpg','.jpeg','.png','.gif','.webp','.bmp','.tif','.tiff','.heic','.avif','.raw','.dng'}
BLOCKED=re.compile(r'nerael|lote50|cliente|client|tjpr|cjf|\bpmc\b|meta4|feedback|projeto|project|program|github|my_ai|me_processa|backup|sistema|appdata|windows|privad|sigilo|\.git|node_modules',re.I)
def discover(root,names,*,max_dirs=200,max_entries=10000,max_seconds=3,checkpoint=None):
    # Trusted host supplies direct mixed roots; no images are opened or hashed.
    queue=[]; found=[]; blocked=0; entries_seen=0; dirs_seen=0; start=time.monotonic()
    for n in names:
        if n in ('.','..') or Path(n).name!=n or BLOCKED.search(normalized(n)):raise ValueError('invalid discovery root')
        queue.append(root/n)
    if checkpoint is not None:
        queue=[]
        for rel in checkpoint[:256]:
            p=Path(rel)
            if p.is_absolute() or not p.parts or p.parts[0] not in names or any(x in ('.','..') or BLOCKED.search(normalized(x)) for x in p.parts):continue
            queue.append(root/p)
    def safe_path(d):
        for part in [d,*d.parents]:
            if part==root:return True
            st=part.lstat()
            if not stat.S_ISDIR(st.st_mode) or part.is_symlink() or getattr(st,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024):return False
        return False
    dropped=0
    while queue and dirs_seen<max_dirs and entries_seen<max_entries and time.monotonic()-start<max_seconds:
        d=queue.pop(0)
        try:
            if not safe_path(d):blocked+=1;continue
            st=d.lstat(); attrs=getattr(st,'st_file_attributes',0)
            if not stat.S_ISDIR(st.st_mode) or attrs & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024) or d.is_symlink():blocked+=1;continue
            dirs_seen+=1; count=0; byte_count=0
            with os.scandir(d) as entries:
                for e in entries:
                    if entries_seen>=max_entries or time.monotonic()-start>=max_seconds:break
                    entries_seen+=1
                    if BLOCKED.search(normalized(e.name)): blocked+=1;continue
                    if e.is_dir(follow_symlinks=False):
                        if len(queue)<256:queue.append(Path(e.path))
                        else:dropped+=1
                    elif Path(e.name).suffix.casefold() in IMAGE_EXT and e.is_file(follow_symlinks=False):
                        x=Path(e.path).lstat()
                        if x.st_nlink==1 and not getattr(x,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024):count+=1;byte_count+=x.st_size
            if count:found.append({'path':str(d.relative_to(root)),'image_count':count,'size_bytes':byte_count,'class':'candidate_needs_confirmation'})
        except OSError:blocked+=1
    found.sort(key=lambda x:x['image_count'],reverse=True)
    return {'directories_seen':dirs_seen,'entries_seen':entries_seen,'blocked':blocked,'candidate_folders':found[:20],'queue_remaining':len(queue),'queue_dropped_cap':dropped,'checkpoint':[str(p.relative_to(root)) for p in queue[:256]],'elapsed_seconds':round(time.monotonic()-start,3),'source_changes':0,'files_opened':0,'hashes':0,'removed':0}

def normalized(n):
    return ''.join(c for c in unicodedata.normalize('NFD', n.casefold()) if unicodedata.category(c)!='Mn')
def classify(name, attrs):
    n=normalized(name)
    if attrs & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024): return 'hold_reparse'
    if 'nerael' in n or 'lote50' in n or n.startswith('@'): return 'hold_protected'
    if n in {'system volume information','$recycle.bin','octoprint','boot','recovery','config.msi'}: return 'hold_system'
    if any(x in n for x in ('robo','robot','projeto','programa','github','me_processa')): return 'hold_project'
    if re.fullmatch(r'(fotos|imagens|fotografias|album|albums|pictures|photos)( pessoais| familia| familiar)?',n): return 'candidate_needs_confirmation'
    return 'hold_mixed_or_unknown'
def diagnose(root, old_source, status, *, now=None, listdir=os.scandir, discovery_roots=(),previous=None):
    now=time.time() if now is None else now
    ts=status.get('updated')
    resources=status.get('resources',{})
    guard=(status.get('schema')=='bim-motriz-supervisor/1' and isinstance(ts,(int,float)) and -5<=now-ts<=95 and all(type(resources.get(k)) in (int,float) for k in ('cpu_pct','ram_gib','e_free_gib')) and 0<=resources['cpu_pct']<=55 and resources['ram_gib']>=6.5 and resources['e_free_gib']>=30)
    out={'schema':SCHEMA,'updated':now,'phase':'waiting_resources','mode':'metadata_only_diagnosis','objective':'duplicate-images-e','source_changes':0,'files_opened':0,'removed':0,'hashes':0,'recursive':False,'scope':'drive-root-direct-directory-metadata','requires_review':True,'guard_passed':guard,'directories':[],'action':'diagnose_missing_source','nonce':uuid.uuid4().hex,'supervisor_pid':status.get('pid'),'source_updated':ts,'old_source_exists':None}
    if not guard:
        out['detail']='Aguardando recursos/telemetria atual; diagnóstico automático adiado.'
        return out
    root=Path(root); old_source=Path(old_source)
    if old_source.parent!=root: raise ValueError('old source must be a direct child; no arbitrary path')
    try:
        out['old_source_exists']=old_source.is_dir()
        with listdir(root) as entries:
            for entry in entries:
                if len(out['directories'])>=MAX_DIRS: raise OverflowError('metadata limit')
                # Never enter protected or unknown directories, never enumerate files within them.
                try:
                    if not entry.is_dir(follow_symlinks=False):continue
                    attrs=getattr(entry.stat(follow_symlinks=False),'st_file_attributes',0)
                    label=classify(entry.name,attrs)
                    if label=='hold_protected': 
                        out['directories'].append({'class':label})
                    else:
                        out['directories'].append({'name':entry.name,'class':label})
                except OSError: out['directories'].append({'class':'hold_metadata_error'})
        choices=[r['name'] for r in out['directories'] if r['class']=='candidate_needs_confirmation']
        mixed=[r['name'] for r in out['directories'] if r['class']=='hold_mixed_or_unknown']
        out['phase']='waiting_validation'
        out['next_step']='confirm_exact_personal_root'
        if choices:
            out['detail']='Diagnóstico automático: fonte anterior '+('presente, requer revisão' if out['old_source_exists'] else 'ausente')+'. Confirmar pasta exclusivamente pessoal: '+', '.join(choices)+'. Sem hash/exclusão.'
        else:
            out['detail']='Diagnóstico automático: fonte anterior '+('presente, requer revisão' if out['old_source_exists'] else 'ausente')+'. '+str(len(out['directories']))+' pastas diretas avaliadas; nenhuma pessoal confirmada. Indicar raiz pessoal exata; áreas mistas/projetos em hold. Sem hash/exclusão.'
        out['candidates']=choices
        out['mixed_holds']=mixed
        if discovery_roots:
            old=(previous or {}).get('metadata_discovery',{})
            checkpoint=old.get('checkpoint') if isinstance(old,dict) else None
            scan=discover(root,discovery_roots,checkpoint=checkpoint)
            old_folders=old.get('candidate_folders',[]) if isinstance(old,dict) else []
            merged={x['path']:x for x in old_folders if isinstance(x,dict) and 'path' in x}
            merged.update({x['path']:x for x in scan['candidate_folders']})
            scan['candidate_folders']=sorted(merged.values(),key=lambda x:x['image_count'],reverse=True)[:20]
            scan['total_directories_seen']=scan['directories_seen']+int(old.get('total_directories_seen',0))
            scan['checkpoint_exhausted']=not bool(scan['checkpoint'])
            out['metadata_discovery']=scan
            if scan['candidate_folders']:
                best=scan['candidate_folders'][0]
                out['detail']='Diagnóstico automático: '+str(scan['total_directories_seen'])+' pastas avaliadas por metadados (acumulado, busca limitada). Candidato: '+best['path']+' ('+str(best['image_count'])+' imagens); requer confirmação de escopo pessoal. Sem hash/exclusão.'
            else:
                out['detail']+=' Busca limitada: '+str(scan['directories_seen'])+' pastas internas, sem candidato confirmado.'
    except (OSError,OverflowError):
        out['phase']='held'; out['next_step']='review_metadata_error'
        out['detail']='Diagnóstico interrompido por acesso ou limite de metadados; sem abrir imagens nem excluir.'
    return out
def projection(receipt, now=None, status=None):
    now=time.time() if now is None else now
    if not isinstance(receipt,dict) or receipt.get('schema')!=SCHEMA or receipt.get('objective')!='duplicate-images-e' or receipt.get('mode')!='metadata_only_diagnosis' or receipt.get('phase') not in ('waiting_resources','waiting_validation','held') or any(receipt.get(k)!=0 for k in ('removed','source_changes','files_opened','hashes')) or receipt.get('recursive') is not False or receipt.get('requires_review') is not True: return None
    if status is not None and (receipt.get('supervisor_pid')!=status.get('pid') or not isinstance(receipt.get('source_updated'),(float,int)) or receipt['source_updated']>status.get('updated',0)+5):return None
    ts=receipt.get('updated'); detail=receipt.get('detail')
    if type(ts) not in (int,float) or not -5<=now-ts<=TTL or not isinstance(detail,str) or not 1<=len(detail)<=1024: return None
    return receipt['phase'],detail
def read_projection(stage, now=None, status=None):
    try:
        p=Path(stage)/'duplicate-diagnosis.json'
        if p.is_symlink() or not p.is_file() or p.stat().st_size>65536:return None
        return projection(json.loads(p.read_text(encoding='utf-8-sig')),now,status)
    except (OSError,ValueError):return None
def run(stage,former_source_name,discovery_roots=()):
    if former_source_name in ('.','..') or not re.fullmatch(r'[\w .-]{1,100}',former_source_name):raise ValueError('Invalid direct source name')
    state=json.loads((stage/'status.json').read_text(encoding='utf-8-sig'))
    root=Path('E:/')
    p=stage/'duplicate-diagnosis.json'
    try:previous=json.loads(p.read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):previous={}
    receipt=diagnose(root,root/former_source_name,state,discovery_roots=discovery_roots,previous=previous)
    tmp=stage/f'.duplicate-diagnosis-{os.getpid()}.tmp'
    tmp.write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(tmp,p)
    return receipt
def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--former-source-name',required=True); parser.add_argument('--discovery-root',action='append',default=[]); args=parser.parse_args()
    stage=Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1'
    receipt=run(stage,args.former_source_name,args.discovery_root)
    print(receipt['phase'],receipt['detail'])
if __name__=='__main__':main()
