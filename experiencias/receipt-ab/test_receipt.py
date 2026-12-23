"""Reproducible synthetic A/B; executes the real pinned run_flow with Fixture.request only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from server import run_flow, model_names, generation_metrics
from receipt import Fixture,Ledger,digest
import json,threading,copy

def task(k,deps=None):
    id='fixture-'+k
    return {'id':id,'prompt':'fixture:'+id,'model':'fixture-model','deps':deps or {}}
def must_fail(f):
    try:f()
    except ValueError:return
    raise AssertionError('expected refusal')

# Pre-fixed benchmark: 64 unique tasks, five attempts each (initial + four replays),
# identical synthetic request and native stages; no network.
A=Fixture(); B=Fixture(); baseline_complete=0; new_complete=0; replays=0
L=Ledger()
for i in range(64):
    t=task(str(i))
    receipt=None
    for j in range(5):
        events=[]
        run_flow(t['prompt'],t['model'],lambda stage,message,**kw:events.append(stage),request=A.request)
        assert events==['pedido','plano','execucao','resposta']
        baseline_complete+=1
        r=L.run(t,B)
        if j==0:
            assert r['status']=='completed';new_complete+=1;receipt=r['receipt_sha256']
        else:
            assert r['status']=='replayed' and r['receipt_sha256']==receipt;replays+=1
    snap=L.snapshot()
    L=Ledger.restore(snap,snap['sha256'])
assert A.calls.count('/api/chat')==320 and B.calls.count('/api/chat')==64
assert new_complete==64 and replays==256

checks={}
assert model_names({'models':[{'name':'z'},{'model':'a'},{'name':'z'}]})==['a','z']
assert generation_metrics({'eval_count':True,'eval_duration':-1,'total_duration':'unknown'})=={}
assert generation_metrics({'eval_count':0,'eval_duration':0})=={'eval_duration_ms':0.0,'tokens':0}
assert generation_metrics({'eval_count':20,'eval_duration':2000000000})['tokens_per_second']==10
def check(name,ok):
    assert ok,name
    checks[name]=True
s=L.snapshot();bad=copy.deepcopy(s)
bad['data']['fixture-0']['receipt']['events'][-1]['message']='tampered'
must_fail(lambda:Ledger.restore(bad,s['sha256']));checks['tampered_checkpoint']=True
bad['sha256']=digest(bad['data'])
must_fail(lambda:Ledger.restore(bad,bad['sha256']));checks['tampered_receipt_even_rehashed_checkpoint']=True
must_fail(lambda:Ledger.restore(s,'0'*64));checks['external_digest_mismatch']=True
prior=L.run(task('0'),B)
dep={task('0')['id']:prior['receipt_sha256']}
good=task('dependency-good',dep)
before=len(B.calls)
check('dependency_ok',L.run(good,B)['status']=='completed')
check('dependency_missing',L.run(task('dependency-missing',{'fixture-unavailable':'1'*64}),B)['status']=='abstain')
check('dependency_divergent',L.run(task('dependency-divergent',{'fixture-0':'1'*64}),B)['status']=='abstain')
check('hash_conflict',L.run(task('0',{'fixture-1':L.run(task('1'),B)['receipt_sha256']}),B)['reason']=='task hash conflict')
check('no_calls_on_refusals',len(B.calls)==before+2)
check('bad_model',L.run({**task('bad-model'),'model':'external'},B)['status']=='abstain')
check('bad_prompt',L.run({**task('bad-prompt'),'prompt':'not fixture'},B)['status']=='abstain')

for kind in ('before','query'):
    f=Fixture(fail=kind);t=task('fail-'+kind)
    check('failure_'+kind,L.run(t,f)['status']=='abstain')
    expected=0 if kind=='before' else 1
    check('query_count_'+kind,f.calls.count('/api/chat')==expected)
    snap=L.snapshot();L=Ledger.restore(snap,snap['sha256'])
    check('failure_replay_'+kind,L.run(t,f)['status']=='abstain' and f.calls.count('/api/chat')==expected)
f=Fixture();t=task('lost-commit')
check('lost_commit',L.run(t,f,interrupt_after_query=True)['status']=='abstain')
snap=L.snapshot();L=Ledger.restore(snap,snap['sha256'])
check('uncertain_recovery',L.run(t,f)['status']=='abstain' and f.calls.count('/api/chat')==1)
# First thread reaches synthetic inference, all duplicate callers see started; no lock held during request.
entered=threading.Event();release=threading.Event();f=Fixture(entered=entered,release=release);t=task('concurrent')
results=[]
first=threading.Thread(target=lambda:results.append(L.run(t,f)));first.start()
assert entered.wait(3)
workers=[threading.Thread(target=lambda:results.append(L.run(t,f))) for _ in range(16)]
for w in workers:w.start()
for w in workers:w.join(2)
assert all(not w.is_alive() for w in workers)
check('concurrent_abstain',len(results)==16 and all(x['status']=='abstain' for x in results))
release.set();first.join(3);assert not first.is_alive()
check('concurrent_one_complete',sum(x['status']=='completed' for x in results)==1 and f.calls.count('/api/chat')==1)
snap=L.snapshot();L=Ledger.restore(snap,snap['sha256'])
check('concurrent_post_replay',L.run(t,f)['status']=='replayed' and f.calls.count('/api/chat')==1)
print(json.dumps({'scope':'synthetic deterministic fixture only, no desktop queue or network','baseline':{'tasks':64,'attempts':320,'query_calls':320,'completion_events':baseline_complete},'candidate':{'tasks':64,'attempts':320,'query_calls':64,'new_completions':new_complete,'replays':replays},'negative_and_concurrent_checks':checks,'native_pure_regressions':4,'check_count':len(checks),'concurrent_callers':17,'concurrent_queries':1},indent=2))
