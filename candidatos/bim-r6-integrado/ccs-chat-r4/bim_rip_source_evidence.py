"""Read-only reconciliation of native RIP independent source and legacy review.
No execution, admission or protection changes. Hash receipts are integrity checks, not signatures.
"""
import hashlib,json,os,re,stat
from pathlib import Path

HEX=re.compile(r"^[a-f0-9]{64}$")
PID=re.compile(r"^local-[a-f0-9]{64}$")
REL=re.compile(r"^[A-Za-z0-9_-]+\.json$")
SUFFIX={'.py','.js','.cjs','.mjs','.ts','.tsx','.jsx','.html','.css','.cs','.java','.cpp','.go','.rs','.md','.txt','.json','.toml','.yml','.yaml'}
CODE=SUFFIX-{'.css','.md','.txt','.json','.toml','.yml','.yaml'}
class Invalid(ValueError):pass
def require(ok):
    if not ok:raise Invalid("independent source evidence invalid")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode())
def pid(p):return 'local-'+sha(str(p.absolute()).lower().encode())
def path_ok(p):
    p=Path(p);require(p.is_absolute() and not str(p).startswith(('\\\\','//')))
    for a in (p,*p.parents):
        s=a.lstat();require(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400)
    require(os.path.normcase(str(p.resolve(strict=True)))==os.path.normcase(str(p.absolute())))
    return p
def inside(p,base):
    p=Path(p);base=Path(base)
    require(p.is_absolute() and base.is_absolute() and p!=base and p.is_relative_to(base))
    return path_ok(p)
def blob(p,limit=4_000_000):
    p=path_ok(p);s=p.stat()
    require(stat.S_ISREG(s.st_mode) and 0<=s.st_size<=limit)
    with p.open('rb') as f:b=f.read(limit+1)
    require(len(b)==s.st_size)
    return b
def obj(b):
    def unique(pairs):
        d={}
        for k,v in pairs:require(k not in d);d[k]=v
        return d
    v=json.loads(b.decode('utf-8-sig'),object_pairs_hook=unique);require(isinstance(v,dict));return v
def load(p,lim=4_000_000):return obj(blob(p,lim))
def ident(v):return isinstance(v,str) and PID.fullmatch(v)
def bounded(n,lim):return type(n) is int and 0<=n<=lim
def check_hash(v):return isinstance(v,str) and HEX.fullmatch(v)
def entry(e,seen,extensions,limit):
    require(isinstance(e,dict));r=e.get('path')
    require(isinstance(r,str) and '\\' not in r and ':' not in r and all(x not in ('','.','..') for x in r.split('/')) and r.lower() not in seen)
    require(Path(r).suffix.lower() in extensions and check_hash(e.get('sha256')) and bounded(e.get('size_bytes'),limit))
    seen.add(r.lower());return r

def inspect(rip,job,install_root,snapshot_root):
    """No caller-controlled absolute paths beyond the two authorized roots."""
    try:
        rip=path_ok(rip);j=job['id'];label=job['label']
        require(isinstance(j,str) and re.fullmatch(r'[a-z][a-z0-9-]{2,63}',j) and isinstance(label,str) and re.fullmatch(r'[\w -]{1,64}',label))
        hold=inside(rip/'Projetos'/label,rip/'Projetos');hold_id=pid(hold)
        admission=load(rip/'admissoes-bim-v1'/(j+'.json'))
        request=admission.get('request',{})
        require(admission.get('schema')=='rip.bim-task-admission/1' and admission.get('project_id')==hold_id and admission.get('registered_in_rip') is True and admission.get('admitted_for_development') is False and admission.get('executed') is False and admission.get('files_received')==0 and request.get('id')==j and request.get('label')==label)
        fiche=blob(hold/'RIP-ESTUDO'/'01-FICHA-BIM.json'); rows=obj(fiche).get('entries')
        require(isinstance(rows,list) and len(rows)==1 and rows[0].get('id')==j and rows[0].get('origem')=='BIM' and rows[0].get('admitted_for_development') is False)
        hp={'id':j,'status':str(rows[0].get('status') or 'revisão pendente')[:100],'sha':sha(fiche)}
        rev_file=rip/'project-review-associations-v1.json';link_file=rip/'project-source-links-v1.json';rev_raw=blob(rev_file);link_raw=blob(link_file);rev=obj(rev_raw);links=obj(link_raw)
        require(rev.get('schema')=='rip.project-review-associations/1' and links.get('schema')=='rip.project-source-links/1' and isinstance(rev.get('links'),dict) and isinstance(links.get('links'),dict))
        a=rev['links'].get(hold_id)
        if a is None:return {'available':True,'association_verified':False,'status':'no_review_association','legacy_hold':True,'legacyApproval':False,'execution_authorized':False}
        require(isinstance(a,dict));clean=a.get('cleanId')
        require(ident(clean) and clean!=hold_id and a.get('holdId')==hold_id and a.get('holdProof')==hp and a.get('scope')=='review_only' and a.get('legacyApproval') is False)
        require(all(isinstance(x,dict) for x in rev['links'].values()))
        require(sum(x.get('cleanId')==clean for x in rev['links'].values())==1 and clean not in rev['links'] and hold_id not in links['links'])
        s=links['links'].get(clean);require(isinstance(s,dict) and s.get('projectId')==clean)
        info=s.get('source',{});origin=info.get('origin',{});proof=s.get('originProof',{})
        require(info.get('kind')=='local-independent-source' and info.get('manifestName')=='MANIFEST-ORIGEM.json' and origin.get('kind')=='local-independent-source' and origin.get('scope')=='source_only' and origin.get('legacy_hold_unchanged') is True and proof.get('legacyApproval') is False and proof.get('scope')=='source-byte-match-only' and isinstance(origin.get('receipt_file'),str) and REL.fullmatch(origin['receipt_file']))
        install=inside(s['installation'],install_root);snapshot=inside(info['root'],snapshot_root);require(pid(install)==clean and len({hold,install,snapshot})==3 and not (install.is_relative_to(snapshot) or snapshot.is_relative_to(install)))
        # Native recent-project index is auxiliary evidence. Only compare roots for this project.
        idx=json.loads(blob(rip/'oficina.json').decode('utf-8-sig'))
        require(isinstance(idx,list) and any(isinstance(i,dict) and i.get('root')==str(install) for i in idx))
        raw=blob(snapshot/'MANIFEST-ORIGEM.json');m=obj(raw);ms=sha(raw)
        require(ms==info.get('manifestSha')==a.get('sourceManifest') and m.get('schema')=='rip.authorized-source-snapshot/1' and m.get('origin')==origin)
        require(s.get('receiptId')=='source-'+digest([clean,str(snapshot),ms]))
        review={'holdId':hold_id,'cleanId':clean,'holdProof':hp,'sourceManifest':ms,'scope':'review_only','legacyApproval':False}
        require(a.get('receiptId')=='review-source-'+digest(review))
        require(check_hash(origin.get('receipt_sha256')) and proof.get('receiptSha')==origin['receipt_sha256'])
        ir=blob(install/origin['receipt_file'],2_000_000);require(sha(ir)==origin['receipt_sha256']);r=obj(ir);records=r.get('arquivos',r.get('files'))
        entries=m.get('sources')
        require(isinstance(entries,list) and 0<len(entries)<=5000 and len(entries)==info.get('files')==proof.get('files')==m.get('source_count') and isinstance(records,list) and len(records)==len(entries))
        declared={x.get('arquivo',x.get('path')):x for x in records};require(len(declared)==len(entries))
        seen=set();total=code=0
        for e in entries:
            rel=entry(e,seen,SUFFIX,8_000_000);d=declared.get(rel)
            require(isinstance(d,dict) and str(d.get('sha256','')).lower()==e['sha256'] and d.get('bytes',d.get('size_bytes'))==e['size_bytes'])
            total+=e['size_bytes'];require(total<=50_000_000)
            for root in (install,snapshot):
                b=blob(root/rel,8_000_000);require(len(b)==e['size_bytes'] and sha(b)==e['sha256'])
            code+=Path(rel).suffix.lower() in CODE
        require(code>0 and total==info.get('bytes')==m.get('source_bytes') and code==info.get('code'))
        docs=m.get('analysis_documents',[]);require(isinstance(docs,list) and len(docs)<=50)
        for e in docs:
            rel=entry(e,seen,SUFFIX,2_000_000);b=blob(snapshot/rel,2_000_000);require(len(b)==e['size_bytes'] and sha(b)==e['sha256'])
        seen.add('manifest-origem.json');count=0
        def walk_error(e):raise e
        for folder,dirs,files in os.walk(snapshot,followlinks=False,onerror=walk_error):
            for n in dirs+files:
                count+=1;require(count<=10000);q=path_ok(Path(folder)/n)
                if n in files:require(q.is_file() and q.relative_to(snapshot).as_posix().lower() in seen)
        require(blob(snapshot/'MANIFEST-ORIGEM.json')==raw and blob(hold/'RIP-ESTUDO'/'01-FICHA-BIM.json')==fiche and blob(rev_file)==rev_raw and blob(link_file)==link_raw)
        return {'available':True,'association_verified':True,'status':'independent_source_verified_legacy_hold','legacy_hold':True,'legacyApproval':False,'execution_authorized':False,'admitted_for_development':False,'source_scope':'source-byte-match-only','hold_id':hold_id,'clean_id':clean,'review_receipt_id':a['receiptId'],'source_receipt_id':s['receiptId'],'manifest_sha256':ms,'origin_receipt_sha256':proof['receiptSha'],'files_verified':len(entries),'bytes_verified':total,'source_changes':0}
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return {'available':False,'association_verified':False,'status':'unverified_evidence','legacy_hold':True,'legacyApproval':False,'execution_authorized':False,'source_changes':0}
