import pathlib,os,json,subprocess,time,uuid,re,hashlib
work=pathlib.Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1'/'megavisi-r1'
exe=pathlib.Path('C:/Program Files (x86)/Kaspersky Lab/Kaspersky 21.27/avp.com')
if hashlib.sha256(exe.read_bytes()).hexdigest()!='bc48b942513b6ee95ac130ca4c36e72445ff0744dd9bd9997b0c9f267dac193b':raise SystemExit('CLI pin changed')
result=[]
for profile in ('File_Monitoring','Protection'):
    p=work/('kasp-report-'+uuid.uuid4().hex+'.tmp')
    x={'profile':profile,'operation':'critical report only','matches':[],'source_changes':0,'protection_changes':0}
    try:
        if p.exists() or p.parent.resolve()!=work.resolve():raise PermissionError('invalid transient path')
        q=subprocess.run([str(exe),'REPORT',profile,'/R:'+str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15)
        x['exit_code']=q.returncode
        if p.is_file() and not p.is_symlink() and p.stat().st_size<=8*1024*1024:
            x['bytes']=p.stat().st_size;raw=p.read_bytes()
            if raw[:2] in (bytes([255,254]),bytes([254,255])):t=raw.decode('utf-16',errors='replace')
            elif bytes([0]) in raw[:100]:t=raw.decode('utf-16-le',errors='replace')
            else:t=raw.decode('utf-8-sig',errors='replace')
            x['matches']=[line[:500] for line in t.splitlines() if re.search(r'MegaVisi\.exe|phase1-functional-candidate',line,re.I)][:12]
            x['status']='matching_critical_event' if x['matches'] else 'no_matching_critical_event'
        else:x['status']='report_unavailable_or_bounded'
    except (OSError,subprocess.TimeoutExpired):x['status']='report_unavailable'
    finally:
        if p.is_file() and not p.is_symlink() and p.parent.resolve()==work.resolve():p.unlink()
    x['transient_removed']=not p.exists();result.append(x)
record={'schema':'bim-megavisi-kaspersky-profile-proof/1','updated':time.time(),'profiles':result,'source_changes':0,'protection_changes':0,'binary_actions':0}
(work/'kaspersky-profile-proof.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=True))

