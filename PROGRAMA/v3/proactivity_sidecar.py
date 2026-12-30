"""Finite, low priority local BIM sidecar; no shell or deletion."""
import json,time,os,argparse,uuid,math,sys
from pathlib import Path
from duplicate_proactivity import run as run_d
from motriz_proactivity import run as run_m
import psutil
def should_run(stage,status,now):
    if (stage/'proactivity-stop.flag').exists():return False
    if status.get('enabled') is not True or not isinstance(status.get('updated'),(int,float)) or not -5<=now-status['updated']<=95:return False
    if status.get('state')=='completed' and (status.get('duplicate_images') or {}).get('phase')=='completed':return False
    return True
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--db',required=True,type=Path)
    ap.add_argument('--source',required=True)
    ap.add_argument('--root',action='append',default=[])
    ap.add_argument('--rounds',type=int,default=12,choices=range(1,13))
    a=ap.parse_args()
    stage=Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1'
    p=psutil.Process();p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    lock=stage/'proactivity-sidecar.lock'
    # FileLock uses Windows byte locking, no stale lock conflict after exit.
    sys.path.insert(0,str(Path(os.environ['LOCALAPPDATA'])/'Programs'/'BIM'/'PROGRAMA'/'v3'))
    from supervisor_motriz import FileLock
    lk=FileLock(lock)
    if not lk.acquire():return
    try:
        for i in range(a.rounds):
            if (stage/'proactivity-stop.flag').exists():break
            try:
                status=json.loads((stage/'status.json').read_text(encoding='utf-8-sig'))
                if not should_run(stage,status,time.time()):break
            except (OSError,ValueError,TypeError):break
            # Fresh status and resource guard rechecked in each adapter.
            try:
                d=run_d(stage,a.source,a.root)
                m=run_m(stage,a.db)
                triangle=None
                root=Path(__file__).resolve().parent/'triangle-r1'
                if root.is_dir():
                    from triangle_cycle import run as run_triangle
                    triangle=run_triangle(stage,d,m,root)
                v=None
                vroot=stage/'megavisi-r1'
                if vroot.is_dir():
                    sys.path.insert(0,str(vroot))
                    from megavisi_task import run as run_v
                    v=run_v(stage)
                row={'schema':'bim-proactivity-cycle/1','nonce':uuid.uuid4().hex,'at':time.time(),'pid':os.getpid(),'round':i+1,'d_nonce':d.get('nonce'),'d_phase':d.get('phase'),'m_state':m.get('state'),'m_updated':m.get('updated'),'m_check_id':m.get('check_id'),'m_decision_id':m.get('decision_id'),'native_actions':0,'source_changes':0,'triangle_nonce':triangle.get('nonce') if triangle else None,'triangle_jobs':{k:v.get('state') for k,v in triangle.get('jobs',{}).items()} if triangle else None,'megavisi_phase':v.get('phase') if v else None,'megavisi_receipt_id':v.get('receipt_id') if v else None}
                log=stage/'proactivity-cycle.jsonl'
                if log.exists() and log.stat().st_size>262144:
                    prior=log.read_text(encoding='utf-8').splitlines()[-160:]
                    tmp=log.with_suffix('.tmp');tmp.write_text('\n'.join(prior)+'\n',encoding='utf-8');os.replace(tmp,log)
                with log.open('a',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=True)+'\n')
            except (OSError,ValueError,KeyError):break
            if i+1<a.rounds:time.sleep(30 if i==0 else 180)
    finally:lk.close()
if __name__=='__main__':main()

