"""Synthetic novel fixtures and actual pinned native calls. No personal data, network, LLM or actions."""
import copy,json,uuid,time,os
from pathlib import Path
from cognitive_port import CognitivePort,ROOT,hashobj
def task(id,steps):return {'schema':'bim.cognitive.task/1','origin':'synthetic_fixture','task_id':id,'goal':'synthetic_review','steps':steps}
def step(id,kind,payload,deps=None):return {'id':id,'kind':kind,'payload':payload,'depends_on':deps or []}
def rule(error=False):return {'observations':{'sample_ready':True,'limit_ok':True,'error':error}}
def sensor(m=2.5,b=3.0):return {'samples':[[i,m*i+b] for i in range(24)]}
def fresh(m=2.5,b=3.0):return [[i+.5,m*(i+.5)+b] for i in range(18)]
def recipe():
 import itertools
 facts=['ready','checked','variant','flag']
 def state(bits):return dict(zip(facts,bits))
 train=[];validation=[]
 for a in ('prepare','verify'):
  good=[];bad=[]
  for bits in itertools.product((False,True),repeat=4):
   before=state(bits);after=before.copy()
   ok=not before['checked'] and (not before['ready'] if a=='prepare' else before['ready'])
   if ok:after['ready' if a=='prepare' else 'checked']=True
   (good if ok else bad).append((before,after if ok else None))
  for group in (good,bad):
   for i,(before,after) in enumerate(group):
    dest=validation if i%3==0 else train
    dest.append({'id':('v' if dest is validation else 't')+str(len(dest)),'acao':a,'antes':before,'sucesso':after is not None,'depois':after})
 return {'fixture':{'schema':'receitas.aprendiz.observado/1','origem':'artificial','fatos':facts,'treino':train,'validacao':validation,'atual':state((False,False,False,False)),'objetivo':['checked']}}
def complex_task(id,samples,fresh_rows):
 return task(id,[step('meta','meta_review',{'fresh':fresh_rows},['formula']),step('recipe','procedure_review',recipe(),['rule']),step('rule','rule_check',rule()),step('formula','numeric_formula',samples)])
checks={};records={}
def run(port,label,t):
 x=port.run(t);r=x['receipt'];assert hashobj({k:v for k,v in r.items() if k!='receipt_sha'})==r['receipt_sha']
 records[label]=x
 print(label,r['state'],[(c['specialist'],c['status'],c['reason'],c['native'].get('native_verdict') if c['native'] else None) for c in r['contributions']],flush=True)
 return r
def assert_raises(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('expected rejection')
folder=ROOT/('qa-'+uuid.uuid4().hex[:10]);p=CognitivePort(folder)
assert 'BIM_QA_ENV_SENTINEL' not in os.environ
os.environ['BIM_QA_ENV_SENTINEL']='synthetic_marker_not_credential'
assert 'BIM_QA_ENV_SENTINEL' not in p.child_env()
try:
 a=run(p,'simple',task('simple-one',[step('rule','rule_check',rule())]));assert a['contributions'][0]['native']['native_verdict']=='permitido';assert a['native_invocations']==1;checks['simple_native_rule']=True
 unknown=run(p,'unknown',task('simple-unknown',[step('rule','rule_check',rule(None))]));assert unknown['contributions'][0]['status']=='abstain';checks['unknown_abstains']=True
 # Deliberately prohibited artificial scenario remains non-authorizing.
 blocked=run(p,'blocked',task('simple-blocked',[step('rule','rule_check',rule(True))]));assert blocked['contributions'][0]['status']=='blocked';checks['rule_blocked']=True
 t=complex_task('complex-positive',sensor(),fresh())
 u=run(p,'complex_positive',t);assert u['native_invocations']==4;assert all(c['status']=='candidate' for c in u['contributions']),u
 assert [c['id'] for c in u['contributions']]==['formula','rule','meta','recipe'];assert u['contributions'][2]['native']['library_preserved'];checks['native_all_four']=True
 rec=next(c['native']['review'] for c in u['contributions'] if c['id']=='recipe');d=recipe()['fixture'];by={x['id']:x for x in d['treino']+d['validacao']};cur=sorted(k for k,v in d['atual'].items() if v)
 for witness in rec['testemunhos']:
  row=by[witness['testemunho']];assert row['sucesso'] and witness['acao']==row['acao'] and witness['antes']==cur==sorted(k for k,v in row['antes'].items() if v);cur=sorted(k for k,v in row['depois'].items() if v);assert cur==witness['depois']
 assert set(d['objetivo'])<=set(cur);checks['recipe_independent_witness_replay']=True
 v=run(p,'idempotent',t);assert v==u and records['idempotent']['native_invocations_this_call']==0;checks['idempotent_no_repeat']=True
 bad=copy.deepcopy(t);bad['goal']='another_goal';assert_raises(lambda:p.run(bad));checks['same_id_conflict']=True
 feedback=p.feedback('positive-feedback','complex-positive','formula','meta');assert feedback['outcome']=='candidate_review_only' and not feedback['promoted'];assert p.feedback('positive-feedback','complex-positive','formula','meta')['replayed']
 assert_raises(lambda:p.feedback('duplicate-feedback','complex-positive','formula','meta'));checks['unique_positive_feedback']=True
 neg=run(p,'counterproof',complex_task('complex-counterproof',sensor(),fresh(2.5,103.0)));assert next(c for c in neg['contributions'] if c['id']=='meta')['native']['proof']['motivo']=='contraevidencia_local'
 f=p.feedback('negative-feedback','complex-counterproof','formula','meta');assert f['outcome']=='counterproof';assert not f['replayed'];checks['native_meta_counterproof']=True
 p.close();p=CognitivePort(folder,resume=True);assert p.counts()['feedback']==2;checks['reopen_feedback_state']=True
 replay=run(p,'post_feedback_new_id',task('new-after-proof',[step('formula','numeric_formula',sensor())]));assert replay['native_invocations']==0 and replay['contributions'][0]['reason']=='prior_counterproof_same_input_requires_new_evidence';checks['causal_guard_new_id']=True
 distinct=run(p,'fresh_input',task('fresh-evidence',[step('formula','numeric_formula',sensor(3.75,4.0))]));assert distinct['native_invocations']==1 and distinct['contributions'][0]['status']=='candidate';checks['new_input_eligible']=True
 fail=task('failure-chain',[step('formula','numeric_formula',{'samples':[[0,1]]*12}),step('meta','meta_review',{'fresh':fresh()},['formula']),step('rule','rule_check',rule())])
 z=run(p,'failure_independent',fail);by={c['id']:c for c in z['contributions']};assert by['formula']['status']=='error' and by['meta']['status']=='skipped_dependency' and by['rule']['status']=='candidate' and z['native_invocations']==2;checks['fail_blocks_dependents_independent_continues']=True
 assert_raises(lambda:p.run(task('cycle',[step('rule','rule_check',rule(),['rule'])])))
 assert_raises(lambda:p.run({**t,'origin':'real_private'}));checks['cycle_origin_refused']=True
 assert all(r['receipt']['model_tokens']==0 and not r['receipt']['external_actions'] and not r['receipt']['promoted'] for r in records.values());checks['no_model_external_or_promotion']=True
 assert all(c['cpu_affinity_verified'] is True for r in records.values() for c in r['receipt']['contributions'] if c['native'] is not None);checks['cpu_affinity_verified']=True
 assert all(c['environment_sentinel_absent'] is True for r in records.values() for c in r['receipt']['contributions'] if c['native'] is not None);checks['minimal_env_no_sentinel']=True
 patch=run(p,'env_guard_new_formula',task('env-guard-fresh',[step('formula','numeric_formula',sensor(1.75,8.0))]));assert patch['contributions'][0]['status']=='candidate' and patch['contributions'][0]['environment_sentinel_absent'] is True;checks['new_fixture_env_guard']=True
 out={'checks':checks,'records':records,'counts':p.counts(),'scope':'synthetic only, independent native factory proof and explicit counterproof guard, no neural training','simple':{'wall':a['elapsed_seconds'],'cpu':sum(c['cpu_seconds'] or 0 for c in a['contributions'])},'complex':{'wall':u['elapsed_seconds'],'cpu':sum(c['cpu_seconds'] or 0 for c in u['contributions'])}}
 (folder/'qa-receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2),encoding='utf8');print('PASS',len(checks),'receipt',folder/'qa-receipt.json','counts',out['counts'])
finally:p.close();os.environ.pop('BIM_QA_ENV_SENTINEL',None)

