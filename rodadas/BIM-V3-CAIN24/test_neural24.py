# Portable synthetic test only; no host DB, model calls, or external execution.
from pathlib import Path
from contextlib import closing
import hashlib,json,shutil,sqlite3,subprocess,sys,tempfile
o=Path(__file__).resolve().parent/'overlay/PROGRAMA/v3'
sys.path.insert(0,str(o))
from neural24 import ColdNeural
node=shutil.which('node')
assert node
q={'context':{'domain':'bim-review','initial':[0,0,0],'target':[[2,1,1]],'horizon':4,'actions':[{'id':'review-1','requires':[]},{'id':'draft-proposal','requires':[[0,1,1]]},{'id':'human-review-gate','requires':[[1,1,1]]}]},'constraints':{'budget':120}}
ev=[{'id':'fixture-one','sequence':1,'evidence_sha':'a'*64,'receipt_sha':'b'*64}]
plan={'status':'proposed'}
checks=[{'valid':True}]
def refused(fn):
    try:fn()
    except (ValueError,sqlite3.Error):return
    raise AssertionError('not refused')
with tempfile.TemporaryDirectory(prefix='bim-cain-neural-fixture-') as tmp:
    root=Path(tmp)
    fake=root/'global.sqlite';fake.write_bytes(b'do-not-touch')
    p=ColdNeural(root,o/'cain24');a=p.inspect(node,'fixture-alpha',q,ev,plan,checks)
    assert a['status']=='cold_start' and len(a['descriptor'])==8 and a['samples']==a['cycles']==0 and a['influences_plan'] is False
    assert a['initial_sha']=='9bba00ea6603dea84a06872c7e65c21cf3193c7635f3468ab1c132d446f9424e'
    b=ColdNeural(root,o/'cain24').inspect(node,'fixture-alpha',q,ev,plan,checks);assert a==b
    c=p.inspect(node,'fixture-beta',q,ev,{'status':'abstain_budget'},[]);assert c['model_schema']!=a['model_schema'] and c['objective_outcome']=='abstention'
    refused(lambda:p.inspect(node,'fixture-alpha',q,ev,plan,[]))
    refused(lambda:p.inspect(node,'fixture-alpha',q,[],plan,checks))
    refused(lambda:p.inspect(node,'fixture-alpha',q,ev,{'status':'dispatch'},[]))
    assert fake.read_bytes()==b'do-not-touch'
    with closing(sqlite3.connect(p.db_path)) as db, db:
        rows=db.execute('SELECT project,snapshot FROM snapshots ORDER BY project').fetchall();assert len(rows)==2
        for project,raw in rows:
            d=json.loads(raw);assert d['project']==project and not d['receipts'] and d['state']['functionalGuard'] is None
        foreign=json.loads(rows[0][1]);bdy={'project':rows[1][0],'saved':foreign,'descriptor':a['descriptor']}
        bridge=o/'cain24/bim-neural.cjs';arg=[node,'--permission','--allow-fs-read='+str(o/'cain24'),str(bridge)]
        assert subprocess.run(arg,input=json.dumps(bdy),text=True,capture_output=True).returncode!=0
        bdy['project']=foreign['project'];bdy['saved']['sha']='0'*64
        assert subprocess.run(arg,input=json.dumps(bdy),text=True,capture_output=True).returncode!=0
        refused(lambda:db.execute("UPDATE snapshots SET snapshot='bad'"))
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
print(json.dumps({'status':'PASS','profiles':2,'initial_sha':a['initial_sha'],'schema_a':a['model_schema'],'schema_b':c['model_schema'],'cold_samples':0,'cold_cycles':0,'restart':True,'cross_profile_refused':True,'tamper_refused':True,'no_dispatch':True,'host_unchanged':True}))
