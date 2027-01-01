"""Pinned clean-source synthetic test runner. Never accepts arbitrary command or test names."""
import hashlib,json,os,sys,tempfile,unittest,site
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from pathlib import Path
MANIFEST='c789f8bcf576a093f509cbce6d3f8b3685bf58b396b2bbe7960509b5ce813222'
def sha(b):return hashlib.sha256(b).hexdigest()
def run(root):
    root=Path(root).resolve(strict=True)
    # Only the explicitly authorized source snapshot, never installation or legacy program.
    if root.parent!=Path.home()/'Downloads':raise ValueError('scope')
    raw=(root/'MANIFEST-ORIGEM.json').read_bytes()
    if sha(raw)!=MANIFEST:raise ValueError('manifest')
    m=json.loads(raw.decode('utf-8-sig'));entries=m['sources']
    if len(entries)!=14 or not m['origin']['legacy_hold_unchanged']:raise ValueError('receipt')
    names={e['path'] for e in entries}
    if 'test_engine.py' not in names or 'test_media.py' not in names:raise ValueError('suite')
    with tempfile.TemporaryDirectory(prefix='bim-independent-fixture-') as tmp:
        scratch=Path(tmp);source=scratch/'source';source.mkdir();fixtures=scratch/'fixtures';fixtures.mkdir()
        for e in entries:
            rel=e['path']
            if '/' in rel or '\\' in rel or ':' in rel or rel in ('.','..') or Path(rel).suffix not in ('.py','.md'):raise ValueError('file')
            f=root/rel;st=f.lstat()
            if not f.is_file() or f.is_symlink() or getattr(st,'st_file_attributes',0)&0x400 or st.st_size!=e['size_bytes']:raise ValueError('source')
            b=f.read_bytes()
            if sha(b)!=e['sha256']:raise ValueError('source digest')
            (source/rel).write_bytes(b)
        # Reuse Python's normal user-site dependencies without .pth startup processing.
        deps=Path(site.getusersitepackages());
        if deps.is_dir():sys.path.append(str(deps))
        # Fixture code uses tempfile; HOME and app paths point only at disposable scratch.
        for n in ('TEMP','TMP','TMPDIR','HOME','USERPROFILE','LOCALAPPDATA','APPDATA'):
            os.environ[n]=str(fixtures)
        tempfile.tempdir=str(fixtures);os.chdir(source);sys.path.insert(0,str(source))
        out=StringIO()
        try:
            with redirect_stdout(out),redirect_stderr(out):
                import test_engine,test_media
                suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(test_engine),unittest.defaultTestLoader.loadTestsFromModule(test_media)])
                r=unittest.TextTestRunner(stream=out).run(suite)
        finally:os.chdir(root)
        # Do not return environment or paths in failure logs.
        return {'schema':'bim.independent-synthetic-fixture/1','source_manifest_sha256':MANIFEST,'scope':'synthetic_only','tests':r.testsRun,'passed':r.testsRun-len(r.errors)-len(r.failures)-len(r.skipped),'errors':len(r.errors),'failures':len(r.failures),'skips':len(r.skipped),'source_files':14,'legacyApproval':False,'personal_file_inputs':0,'objective_complete':False}
if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit(2)
    try:
        result=run(sys.argv[1]);print(json.dumps(result,separators=(',',':')));sys.exit(0 if result['tests']==33 and result['passed']==33 else 2)
    except (OSError,ValueError,KeyError,TypeError,ImportError):sys.exit(2)
