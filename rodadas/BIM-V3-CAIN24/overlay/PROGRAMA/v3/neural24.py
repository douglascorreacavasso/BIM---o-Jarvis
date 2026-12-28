# Independent CAIN neural cold profile for BIM consultative planning. No model training or dispatch.
from pathlib import Path
from contextlib import closing
import hashlib,json,sqlite3,subprocess,os

SCHEMA='bim.cain24.neural-cold/2'
class ColdNeural:
    def __init__(self,root,assets):
        self.db_path=Path(root)/'cain24-neural-v2.sqlite'
        self.assets=Path(assets)
    @staticmethod
    def descriptor(q,evidence):
        c=q['context']; n=len(evidence); b=q['constraints']['budget']
        if not 1<=n<=4 or c['domain'] not in ('bim-review','bim-coordination') or not 16<=b<=1000:
            raise ValueError('out-of-scope')
        if not all(isinstance(e,dict) and set(e)=={'id','sequence','evidence_sha','receipt_sha'} for e in evidence):
            raise ValueError('unverified evidence metadata')
        return [n/4,int(c['domain']=='bim-coordination'),b/1000,len(c['initial'])/12,c['horizon']/16,len(c['actions'])/64,sum(len(a['requires']) for a in c['actions'])/(len(c['actions'])*12),len(c['target'])/12]
    def inspect(self,node,project,q,evidence,plan,checks):
        # Existing Creative.plan calls only AFTER independent check_plan + reread of verified receipts.
        if plan['status']=='proposed':
            if len(checks)!=1 or checks[0].get('valid') is not True:raise ValueError('no independent proposal verification')
        elif plan['status'] not in ('abstain_budget','abstain_no_verified_plan') or checks:
            raise ValueError('unverified result')
        descriptor=self.descriptor(q,evidence)
        token='project-'+hashlib.sha256(project.encode('utf8')).hexdigest()[:40]
        with closing(sqlite3.connect(self.db_path,timeout=5)) as d, d:
            d.execute('CREATE TABLE IF NOT EXISTS snapshots(project TEXT PRIMARY KEY,snapshot TEXT NOT NULL)')
            d.execute("CREATE TRIGGER IF NOT EXISTS immutable_snapshot_update BEFORE UPDATE ON snapshots BEGIN SELECT RAISE(ABORT,'immutable'); END")
            d.execute("CREATE TRIGGER IF NOT EXISTS immutable_snapshot_delete BEFORE DELETE ON snapshots BEGIN SELECT RAISE(ABORT,'immutable'); END")
            old=d.execute('SELECT snapshot FROM snapshots WHERE project=?',(token,)).fetchone()
            saved=json.loads(old[0]) if old else None
            body={'project':token,'descriptor':descriptor,'saved':saved}
            r=subprocess.run([node,'--permission','--allow-fs-read='+str(self.assets),str(self.assets/'bim-neural.cjs')],input=json.dumps(body,allow_nan=False),capture_output=True,encoding='utf8',timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if r.returncode:raise ValueError('cold engine refused snapshot')
            data=json.loads(r.stdout);state=data['snapshot']
            if data['score']!={'status':'cold_start'} or data['training']!={'status':'cold_start','samples':0,'cycles':0} or state['receipts'] or state['state']['functionalGuard'] is not None or state['project']!=token or state['receiver']!='bim':raise ValueError('cold invariant')
            if saved is not None and state!=saved:raise ValueError('cold state changed')
            if old is None:d.execute('INSERT INTO snapshots VALUES(?,?)',(token,json.dumps(state,sort_keys=True,separators=(',',':'))))
        return {'schema':SCHEMA,'status':'cold_start','descriptor':descriptor,'model_schema':state['schema'],'initial_sha':state['initial_sha'],'snapshot_sha':state['sha'],'samples':0,'cycles':0,'weights_changed':False,'influences_plan':False,'objective_outcome':'verified_proposal' if checks else 'abstention','training':False}
