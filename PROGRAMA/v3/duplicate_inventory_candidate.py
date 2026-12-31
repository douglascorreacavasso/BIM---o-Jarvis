"""Candidate for a future authorized E personal-image duplicate inventory.
Read-only sources; no deletion, moves, decoding, or automatic supervisor launch.
Run only with an explicit reviewed recipe, separate output and approval.
"""
import argparse,hashlib,json,os,pathlib,sqlite3,stat,time,uuid
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime,timezone

SCHEMA='bim-duplicate-inventory-observation/1'
RECIPE_SCHEMA='bim-duplicate-inventory-recipe/1'
IMAGE_SUFFIXES={'.jpg','.jpeg','.png','.webp','.gif','.bmp','.tif','.tiff','.heic','.avif'}
# Conservative generic refusal: project, reference and protected areas not personal-image scope.
PROTECTED_TOKENS=('nerael','programas','projetos','project','motriz','orfeu','bim','biblioteca','minera','reference','referência','instalad','backup','system volume information','$recycle.bin')
REPARSE=0x400
def _protected(p):return any(any(t in part.casefold() for t in PROTECTED_TOKENS) for part in pathlib.PureWindowsPath(str(p)).parts)
def _utc():return datetime.now(timezone.utc).isoformat()
def _sha(data):return hashlib.sha256(data).hexdigest()
def _stat_id(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_nlink)
def _normal(s,kind):
    attr=getattr(s,'st_file_attributes',0)
    if attr&REPARSE:return False
    if kind=='dir':return stat.S_ISDIR(s.st_mode)
    return stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_ino!=0
def validate_recipe(d):
    """Validate syntax only; no source access, approval is not derived from JSON."""
    if not isinstance(d,dict) or d.get('schema')!=RECIPE_SCHEMA or d.get('mode')!='read_only_inventory':raise ValueError('Recipe schema/mode')
    if d.get('scope')!='confirmed-personal-images-E':raise ValueError('Explicit personal-image E scope required')
    if not isinstance(d.get('review_id'),str) or not d['review_id'].strip():raise ValueError('Reviewed scope identifier required')
    raw=d.get('roots')
    if not isinstance(raw,list) or not 1<=len(raw)<=32:raise ValueError('Explicit roots required; never entire drive')
    roots=[]
    for x in raw:
        if not isinstance(x,str):raise ValueError('Root must be string')
        p=pathlib.PureWindowsPath(x)
        if not p.is_absolute() or p.drive.casefold()!='e:' or len(p.parts)<2 or '..' in p.parts or _protected(p):raise ValueError('Refused root')
        if any(p==old or p.is_relative_to(old) or old.is_relative_to(p) for old in roots):raise ValueError('Overlapping roots')
        roots.append(p)
    cap=d.get('max_images');byte_cap=d.get('max_hash_bytes');dir_cap=d.get('max_dirs')
    if type(cap) is not int or not 1<=cap<=2_000_000 or type(byte_cap) is not int or not 1<=byte_cap<=2**41:raise ValueError('Bounded image and hashing caps required')
    if type(dir_cap) is not int or not 1<=dir_cap<=500_000:raise ValueError('Bounded directory cap required')
    return roots,cap,byte_cap,dir_cap
def _safe_dir(p,roots):
    if _protected(p) or not any(p.is_relative_to(r) for r in roots):return False
    try:
        # Refuse junction/reparse points on the complete ancestor chain.
        return all(_normal(x.stat(follow_symlinks=False),'dir') for x in (p,*p.parents))
    except OSError:return False
def _atomic(path,d):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8');os.replace(tmp,path)
def _resource_guard(output):
    import psutil
    cpu=psutil.cpu_percent(interval=.5);ram=psutil.virtual_memory().available/2**30
    e=psutil.disk_usage('E:\\').free/2**30
    out=psutil.disk_usage(str(output.anchor)).free/2**30
    return {'cpu_pct':round(cpu,1),'ram_gib':round(ram,2),'e_free_gib':round(e,2),'output_free_gib':round(out,2)},cpu<55 and ram>=6.5 and e>=30 and out>=5
@contextmanager
def single_instance(path):
    import msvcrt
    with path.open('a+b') as f:
        f.seek(0,2)
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def run(recipe: pathlib.Path,output: pathlib.Path):
    if os.name!='nt':raise RuntimeError('Windows E only')
    if recipe.stat().st_size>65536:raise ValueError('Recipe exceeds cap')
    raw=recipe.read_bytes();d=json.loads(raw);windows_roots,cap,byte_cap,dir_cap=validate_recipe(d)
    roots=tuple(pathlib.Path(x) for x in windows_roots)
    # Produce metadata only in a separate dedicated stage. Never choose output in source tree.
    if not output.is_absolute() or '..' in output.parts or any('nerael' in x.casefold() for x in output.parts) or output.name!='BIM-DUPLICATE-INVENTORY-CANDIDATE' or any(output.is_relative_to(r) or r.is_relative_to(output) for r in roots):raise ValueError('Output must be dedicated, separate from sources')
    if not all(_safe_dir(r,roots) for r in roots):raise ValueError('Source invalid/reparse/protected')
    if not all(_normal(x.stat(follow_symlinks=False),'dir') for x in (output.parent,*output.parent.parents)):raise ValueError('Output parent path not safe')
    output.mkdir(exist_ok=True)
    if not all(_normal(x.stat(follow_symlinks=False),'dir') for x in (output,*output.parents)):raise ValueError('Output reparse refused')
    recipe_sha=_sha(raw);marker=output/'recipe-sha.json'
    with single_instance(output/'worker.lock'):
        if marker.exists():
            prior=json.loads(marker.read_text(encoding='utf8'))
            if prior!={'schema':RECIPE_SCHEMA,'sha256':recipe_sha}:raise ValueError('Recipe changed; do not resume old receipts')
        else:
            if any(x.name!='worker.lock' for x in output.iterdir()):raise ValueError('Unmarked output, preserve')
            _atomic(marker,{'schema':RECIPE_SCHEMA,'sha256':recipe_sha})
        db=sqlite3.connect(output/'inventory.sqlite')
        try:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS dirs(path TEXT PRIMARY KEY,state TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS images(path TEXT PRIMARY KEY,dev INTEGER,ino TEXT,size INTEGER,mtime_ns INTEGER,nlink INTEGER,sha TEXT,state TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS image_size_state ON images(size,state);
            CREATE INDEX IF NOT EXISTS image_sha ON images(state,size,sha);
            """)
            db.executemany("INSERT OR IGNORE INTO dirs VALUES (?,'pending')",[(str(r),) for r in roots]);db.commit()
            run_id=uuid.uuid4().hex;hashed_bytes=int((db.execute("SELECT value FROM meta WHERE key='hashed_bytes'").fetchone() or ['0'])[0])
            def status(phase,resources=None,detail=None):
                dirs=dict(db.execute('SELECT state,count(*) FROM dirs GROUP BY state'))
                files=dict(db.execute('SELECT state,count(*) FROM images GROUP BY state'))
                # Group summaries comprise candidates only. No claim of removals.
                groups=db.execute("SELECT count(*) FROM (SELECT size,sha FROM images WHERE state='hashed' GROUP BY size,sha HAVING count(*)>1)").fetchone()[0]
                excess=db.execute("SELECT coalesce(sum(n-1),0) FROM (SELECT count(*) n FROM images WHERE state='hashed' GROUP BY size,sha HAVING n>1)").fetchone()[0]
                _atomic(output/'status.json',{'schema':SCHEMA,'mode':'read_only_inventory','scope':'confirmed-personal-images-E','recipe_sha256':recipe_sha,'run_id':run_id,'pid':os.getpid(),'updated':time.time(),'updated_utc':_utc(),'phase':phase,'directory_counts':dirs,'image_counts':files,'candidate_groups':groups,'candidate_excess':excess,'hashed_bytes':hashed_bytes,'source_changes':0,'removal_authorized':False,'removed':None,'requires_review':True,'resources':resources,'detail':detail})
            last=0.0
            def guard(phase):
                nonlocal last
                if time.monotonic()-last<2:return
                while True:
                    resources,ok=_resource_guard(output)
                    if ok:status(phase,resources);last=time.monotonic();return
                    status('waiting_resources',resources,'Cooldown; source untouched.');time.sleep(30)
            status('inventory_running')
            item_count=db.execute('SELECT count(*) FROM images').fetchone()[0]
            dir_count=db.execute('SELECT count(*) FROM dirs').fetchone()[0]
            while True:
                guard('inventory_running')
                row=db.execute("SELECT path FROM dirs WHERE state='pending' ORDER BY path LIMIT 1").fetchone()
                if row is None:break
                p=pathlib.Path(row[0])
                if not _safe_dir(p,roots):
                    db.execute("UPDATE dirs SET state='hold' WHERE path=?",(str(p),));db.commit();continue
                stopped=False
                try:
                    with os.scandir(p) as entries:
                        for entry in entries:
                            guard('inventory_running')
                            path=pathlib.Path(entry.path)
                            if _protected(path):continue
                            try:
                                info=entry.stat(follow_symlinks=False)
                                if _normal(info,'dir'):
                                    if dir_count>=dir_cap:stopped=True;break
                                    insert=db.execute("INSERT OR IGNORE INTO dirs VALUES (?,'pending')",(str(path),));dir_count+=insert.rowcount
                                elif path.suffix.casefold() in IMAGE_SUFFIXES and _normal(info,'file'):
                                    if item_count>=cap:
                                        stopped=True;break
                                    insert=db.execute("INSERT OR IGNORE INTO images VALUES (?,?,?,?,?,?,NULL,'inventory')",(str(path),info.st_dev,str(info.st_ino),info.st_size,info.st_mtime_ns,info.st_nlink))
                                    item_count+=insert.rowcount
                            except OSError:continue
                        db.commit()
                except OSError:
                    db.execute("UPDATE dirs SET state='hold' WHERE path=?",(str(p),));db.commit();continue
                if stopped:status('held',detail='Image/directory cap; explicit review required.');return
                db.execute("UPDATE dirs SET state='complete' WHERE path=?",(str(p),));db.commit()
            # SHA only for matching-size groups; source identity must stay stable.
            db.execute("UPDATE images SET state='sha_pending' WHERE state='inventory' AND size IN (SELECT size FROM images GROUP BY size HAVING count(*)>1)")
            db.execute("UPDATE images SET state='unique_size' WHERE state='inventory'");db.commit()
            status('sha_running');last=0.0
            while True:
                guard('sha_running')
                row=db.execute("SELECT path,dev,ino,size,mtime_ns,nlink FROM images WHERE state='sha_pending' ORDER BY path LIMIT 1").fetchone()
                if row is None:break
                path=pathlib.Path(row[0]);expected=(row[1],int(row[2]),row[3],row[4],row[5])
                if hashed_bytes+row[3]>byte_cap:status('held',detail='Hash byte cap; explicit review required.');return
                state='hold';digest=None
                try:
                    before=path.stat(follow_symlinks=False)
                    if _safe_dir(path.parent,roots) and _normal(before,'file') and _stat_id(before)==expected:
                        h=hashlib.sha256()
                        with path.open('rb') as f:
                            opened=os.fstat(f.fileno())
                            if _stat_id(opened)==expected:
                                remaining=row[3]
                                while remaining:
                                    block=f.read(min(1024*1024,remaining))
                                    if not block:break
                                    h.update(block);hashed_bytes+=len(block);remaining-=len(block);guard('sha_running')
                                after=os.fstat(f.fileno());named=path.stat(follow_symlinks=False)
                                if remaining==0 and _stat_id(after)==expected==_stat_id(named) and _safe_dir(path.parent,roots):
                                    state='hashed';digest=h.hexdigest()
                except OSError:pass
                db.execute('UPDATE images SET sha=?,state=? WHERE path=?',(digest,state,str(path)))
                db.execute("INSERT OR REPLACE INTO meta VALUES ('hashed_bytes',?)",(str(hashed_bytes),));db.commit()
            db.execute("UPDATE images SET state='unique_size' WHERE state='inventory'");db.commit()
            # All group claims remain provisional until separately revalidated by identity/hash.
            status('review_ready',detail='Read-only inventory finished; candidate groups require revalidation. No removal claim.')
        finally:db.close()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--recipe',required=True,type=pathlib.Path)
    ap.add_argument('--output',required=True,type=pathlib.Path)
    ap.add_argument('--ack-reviewed-scope',action='store_true')
    a=ap.parse_args()
    if not a.ack_reviewed_scope:raise SystemExit('Review and authorize exact roots first.')
    run(a.recipe,a.output)
if __name__=='__main__':main()
