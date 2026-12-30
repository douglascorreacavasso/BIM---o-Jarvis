"""Megavisi phase-1 safe blockage diagnosis. No binary inspection, execution, or protection changes."""
import hashlib,json,os,subprocess,time,uuid,re
from pathlib import Path
SCHEMA='bim-megavisi-replan/1'
SOURCES=('Fingerprint.cs','Engine.cs','MegaVisiForm.cs')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def atom(p,obj):
    t=p.with_suffix('.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(t,p)
def artifact_state(p):
    try:p.lstat();return 'present_untrusted_no_execute'
    except FileNotFoundError:return 'missing'
    except PermissionError:return 'access_denied_metadata'
    except OSError:return 'unknown_metadata_error'
def source_provenance(root,blocked,remote):
    expected=blocked.get('source_hashes') or {};out=[]
    for name in SOURCES:
        p=root/name
        try:
            if p.is_symlink() or not p.is_file() or p.stat().st_size>512*1024:raise ValueError('not bounded source')
            digest=sha(p)
            remote_match=next((x.get('exact_text') for x in remote if x.get('name')==name and x.get('sha256')==digest),False)
            out.append({'name':name,'sha256':digest,'matches_blocked_receipt':digest==expected.get(name),'matches_reviewed_github':remote_match is True})
        except (OSError,ValueError):out.append({'name':name,'matches_blocked_receipt':False,'matches_reviewed_github':False})
    return out
def decision(artifact,provenance,probe):
    if any(not x.get('matches_blocked_receipt') or not x.get('matches_reviewed_github') for x in provenance):return 'review_source_provenance'
    if artifact!='missing':return 'review_artifact_metadata_no_execution'
    logs=probe.get('logs',[])
    if any(x.get('matches') for x in logs):return 'review_matching_security_event'
    if any('kaspersky' in x.get('name','').casefold() for x in probe.get('providers',[])):return 'review_kaspersky_report_read_only'
    return 'review_windows_protection_history_read_only'
def security_probe(work,blocked):
    epoch=int(blocked['updated']);script=work/'megavisi_security_probe.ps1'
    if script.is_symlink() or not script.is_file():raise PermissionError('probe missing')
    exe=Path(os.environ['SystemRoot'])/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    out=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-File',str(script),'-From',str(epoch-240),'-To',str(epoch+120)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=12)
    if out.returncode or len(out.stdout)>65536:raise RuntimeError('probe unavailable')
    data=json.loads(out.stdout)
    if data.get('schema')!='bim-megavisi-security-probe/1' or data.get('changes')!=0:raise ValueError('probe invalid')
    return data
def kaspersky_report(work):
    exe=Path('C:/Program Files (x86)/Kaspersky Lab/Kaspersky 21.27/avp.com')
    p=work/('kasp-report-'+uuid.uuid4().hex+'.tmp')
    proof={'schema':'bim-megavisi-kaspersky-report/1','updated':time.time(),'source_changes':0,'protection_changes':0,'binary_actions':0,'operation':'REPORT Product /R (critical events only)','matches':[]}
    try:
        if p.exists() or p.parent.resolve()!=work.resolve() or sha(exe)!='bc48b942513b6ee95ac130ca4c36e72445ff0744dd9bd9997b0c9f267dac193b':raise PermissionError('vendor CLI changed; do not run')
        q=subprocess.run([str(exe),'REPORT','Product','/R:'+str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),shell=False)
        proof['exit_code']=q.returncode
        if not p.is_file() or p.is_symlink():proof['status']='report_unavailable'
        elif p.stat().st_size>8*1024*1024:proof['status']='report_exceeds_read_limit'
        else:
            proof['bytes']=p.stat().st_size;raw=p.read_bytes()
            if raw[:2] in (bytes([255,254]),bytes([254,255])):text=raw.decode('utf-16',errors='replace')
            elif bytes([0]) in raw[:100]:text=raw.decode('utf-16-le',errors='replace')
            else:text=raw.decode('utf-8-sig',errors='replace')
            proof['matches']=[line[:500] for line in text.splitlines() if re.search(r'MegaVisi\.exe|phase1-functional-candidate',line,re.I)][:12]
            proof['status']='matching_critical_event' if proof['matches'] else 'no_matching_critical_event'
    except (OSError,subprocess.TimeoutExpired):proof['status']='report_unavailable'
    finally:
        if p.is_file() and not p.is_symlink() and p.parent.resolve()==work.resolve():p.unlink()
    proof['transient_report_removed']=not p.exists()
    atom(work/'kaspersky-critical-report-proof.json',proof);return proof

def static_review(root,provenance,work):
    if len(provenance)!=3 or any(not r.get('matches_blocked_receipt') or not r.get('matches_reviewed_github') for r in provenance):return {'state':'provenance_mismatch_no_review'}
    signature={r['name']:r['sha256'] for r in provenance}
    p=work/'phase1-static-review.json'
    try:old=read(p)
    except (ValueError,OSError):old={}
    if old.get('source_hashes')==signature and old.get('schema')=='bim-megavisi-static-review/1':return old
    patterns={'process_launch':r'Process\.Start|ProcessStartInfo|cmd\.exe|powershell','native_injection':r'DllImport|WriteProcessMemory|CreateRemoteThread|VirtualAlloc','network':r'HttpClient|WebClient|Socket|TcpClient|Dns\.','registry':r'RegistryKey|Registry\.','dynamic_code':r'Assembly\.Load|Reflection\.Emit|eval\(','destruction':r'File\.Delete|Directory\.Delete|File\.Move|Directory\.Move','unsafe':r'\bunsafe\b'}
    counts={k:0 for k in patterns}
    for n in SOURCES:
        text=(root/n).read_text(encoding='utf-8-sig')
        for k,pattern in patterns.items():counts[k]+=len(re.findall(pattern,text,re.I))
    review={'schema':'bim-megavisi-static-review/1','receipt_id':uuid.uuid4().hex,'updated':time.time(),'source_hashes':signature,'state':'reviewed_source_text_only','pattern_hits':counts,'limitations':['text pattern scan is not proof that compiled binary is safe','compiled executable is absent; no binary verification possible','image decoder processes potentially malformed images; scan cap and decode dimensions are not a complete memory safety boundary','baseline UI scans synchronously; not suitable for large real libraries until phase 2','file identity may change between read operations; no deletion capability exists'],'allowed_writes':['explicit CSV report selected by user','synthetic self-test proof in candidate directory'],'safe_next_steps':['preserve source and detection/provenance evidence','review source and dependencies manually','request vendor review only with explicit approval; no artifact restoration or allowlisting','validate in ordinary approved security workflow before functional test'],'source_changes':0,'binary_actions':0,'protection_changes':0}
    atom(p,review);return review

def run(work,blocked,*,now=None):
    now=time.time() if now is None else now
    root=work/'phase1-functional-candidate'
    p=work/'phase1-replan.json'
    try:prior=read(p)
    except (OSError,ValueError):prior={}
    try:remote=read(work/'source-provenance.json')['sources']
    except (OSError,ValueError,KeyError):remote=[]
    evidence=source_provenance(root,blocked,remote)
    artifact=artifact_state(root/'MegaVisi.exe')
    review=static_review(root,evidence,work)
    prior_probe=prior.get('security_probe',{})
    due=not prior_probe or now-prior.get('security_checked_at',0)>=1800 or prior.get('artifact_state')!=artifact or prior.get('source_provenance')!=evidence
    if due:
        try:probe=security_probe(work,blocked)
        except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):probe={'schema':'bim-megavisi-security-probe/1','providers':[],'logs':[],'changes':0,'status':'unavailable'}
        checked=now
    else:probe=prior_probe;checked=prior['security_checked_at']
    try:kasp=read(work/'kaspersky-critical-report-proof.json')
    except (OSError,ValueError):kasp={}
    try:profiles=read(work/'kaspersky-profile-proof.json')
    except (OSError,ValueError):profiles={}
    profile_matches=[]
    if profiles.get('schema')=='bim-megavisi-kaspersky-profile-proof/1' and profiles.get('source_changes')==0 and profiles.get('protection_changes')==0:
        for prof in profiles.get('profiles',[]):
            if prof.get('profile') not in ('File_Monitoring','Protection') or prof.get('exit_code')!=0 or not prof.get('transient_removed'):continue
            for line in prof.get('matches',[]):
                if not isinstance(line,str) or not re.search(r'MegaVisi\.exe',line,re.I):continue
                label=re.search(r"\b(?:HEUR|UDS|PDM):[A-Za-z0-9_.-]{3,100}",line)
                timestamp=re.search(r"\b\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}\b",line)
                if label and timestamp and ('Detectado' in line or 'Detected' in line):
                    profile_matches.append({'profile':prof['profile'],'detection':label.group(),'time_local':timestamp.group(),'method':'heuristic' if label.group().startswith('HEUR:') else 'vendor_classification','severity':'high' if "'Alto'" in line or "'High'" in line else 'reported','event':'detected'})
    if not profile_matches and any('kaspersky' in x.get('name','').casefold() for x in probe.get('providers',[])) and now-kasp.get('updated',0)>=3600:
        kasp=kaspersky_report(work)
    action=decision(artifact,evidence,probe)
    if action=='review_kaspersky_report_read_only' and profile_matches:action='review_confirmed_kaspersky_detection'
    elif action=='review_kaspersky_report_read_only' and kasp.get('matches'):action='review_matching_security_event'
    decisions={'review_source_provenance':'Revisar divergência da fonte candidata antes de qualquer homologação.',
    'review_artifact_metadata_no_execution':'Artefato não confirmado ausente; revisar metadados/proveniência sem abrir ou executar.',
    'review_matching_security_event':'Revisar evento específico de proteção com responsável local; nenhuma exceção/restauração.',
    'review_confirmed_kaspersky_detection':'Kaspersky registrou uma detecção do candidato. Revisar código/proveniência e consultar fornecedor pelo procedimento oficial se autorizado; não restaurar, permitir ou reexecutar.',
    'review_kaspersky_report_read_only':'Consultar relatório Segurança > Relatórios do Kaspersky para MegaVisi na hora do bloqueio; somente leitura, sem permitir/restaurar.',
    'review_windows_protection_history_read_only':'Consultar histórico de proteção Windows para o horário do bloqueio; somente leitura, sem executar/restaurar.'}
    semantic={'artifact':artifact,'sources':evidence,'action':action,'matched_events':[e for x in probe.get('logs',[]) for e in x.get('matches',[])],'kaspersky_matches':kasp.get('matches',[]),'kaspersky_status':kasp.get('status'),'profile_detection':profile_matches}
    decision_id=hashlib.sha256(json.dumps(semantic,sort_keys=True).encode()).hexdigest()
    rec={'schema':SCHEMA,'receipt_id':uuid.uuid4().hex,'updated':now,'blocked_receipt_id':blocked.get('receipt_id'),'artifact_state':artifact,'observed_execution_error':'WinError 5','observed_compile_exit':blocked.get('compile_exit_code'),'source_provenance':evidence,'static_review':review,'security_probe':probe,'kaspersky_critical_report':kasp,'security_checked_at':checked,'security_requeried':due,'security_detection_confirmed':bool(profile_matches),'executable_removal_cause_confirmed':False,'security_cause_confirmed':bool(profile_matches),'kaspersky_profile_detections':profile_matches,'decision_id':decision_id,'decision_changed':prior.get('decision_id')!=decision_id,'next_action':action,'action_detail':decisions[action],'phase1_delivery_verified':False,'phase2_dispatch':False,'source_changes':0,'binary_actions':0,'protection_changes':0,'scope':'bounded local source hashes, candidate artifact metadata, exact-window event metadata only'}
    packet={'schema':'bim-megavisi-review-packet/1','updated':now,'decision_id':decision_id,'artifact_state':artifact,'execution_error':'WinError 5','source_provenance':evidence,'security_detection_confirmed':bool(profile_matches),'detections':profile_matches,'static_review':review,'next_action':action,'external_send_authorized':False,'source_changes':0,'binary_actions':0,'protection_changes':0}
    atom(work/'phase1-review-packet.json',packet)
    atom(p,rec);return rec

