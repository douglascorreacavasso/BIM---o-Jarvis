"""R25 candidate: evidence-driven mathematical proposals, not executor or vision model."""
import ast,hashlib,json,math,itertools,sqlite3
from pathlib import Path

def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(encode(x)).hexdigest()
ALLOWED={'eps','past_q75','past_q90','past_pos_q90','past_neg_q90','past_short_scale','past_long_scale'}
FUN={'max':max,'min':min,'sqrt':math.sqrt}
def eval_expr(text,features=None):
 node=ast.parse(text,mode='eval');count=sum(1 for _ in ast.walk(node));assert count<50
 def check(n):
  if isinstance(n,ast.Expression):return check(n.body)
  if isinstance(n,ast.Name):assert n.id in ALLOWED;return features[n.id] if features else 1.
  if isinstance(n,ast.Constant):assert type(n.value) in (int,float) and .0<=n.value<=2;return n.value
  if isinstance(n,ast.BinOp):
   x,y=check(n.left),check(n.right)
   if isinstance(n.op,ast.Add):return x+y
   if isinstance(n.op,ast.Mult):return x*y
   if isinstance(n.op,ast.Div):assert y>0;return x/y
   raise AssertionError('op')
  if isinstance(n,ast.Call):assert isinstance(n.func,ast.Name) and n.func.id in FUN and not n.keywords and len(n.args)==(1 if n.func.id=='sqrt' else 2);return FUN[n.func.id](*[check(x) for x in n.args])
  raise AssertionError('node')
 v=check(node);assert math.isfinite(v) and v>0;return v,ast.dump(node,include_attributes=False)

def validate_formula(f):
 assert set(f)=={'lower','upper'}
 canonical={}
 for k,s in f.items():
  _,canonical[k]=eval_expr(s)
  for z in (0.01,.1,1.,5.,100.):
   for ratio in (.1,1.,10.):
    features=dict(eps=.001,past_q75=z,past_q90=z*1.4,past_pos_q90=z*2,past_neg_q90=z*.7,past_short_scale=z*ratio,past_long_scale=z);v,_=eval_expr(s,features);assert 0<v<10000
 return canonical

def source_key(r):return {'event':r['event_id'],'proof_sha':r['proof_sha'],'receipt_sha':r['receipt_sha']}
def generate(project,refs):
 facts=[r['facts'] for r in refs];sources=[source_key(r) for r in refs];out=[]
 def append(kind,body,objective,metrics,conditions):
  signature=validate_formula(body) if kind=='formula' else body
  key=digest([project,kind,signature]);out.append({'schema':'bim.proposal.hypothesis/1','id':key,'project':project,'kind':kind,'body':body,'objective':objective,'metrics':metrics,'prerequisites':conditions,'evidence':sources,'state':'proposal_only','execution_authorized':False,'dispatch_executed':False,'training_eligible':False,'promotion':False,'confidence':'unvalidated_hypothesis'})
 if project=='mrc-mrcf':
  assert len(facts)==2 and all(f['rejected'] and not f['training_eligible'] and f['prior_ledgers_unchanged'] for f in facts)
  assert {f['round'] for f in facts}=={'R19','R20'} and all(f['criteria_passed']<f['criteria_total'] for f in facts)
  # Failed conditional- and abrupt-scale approaches motivate different, non-gated robust asymmetric families.
  lowerupper=[('past_q90','past_q90'),('past_neg_q90','past_pos_q90')]
  combiners=[lambda q:f'max(eps,{q})',lambda q:f'max(eps,max({q},sqrt(past_short_scale*past_long_scale)))',lambda q:f'max(eps,(0.5*{q}+0.5*past_q75))']
  for (l,u),fn in itertools.product(lowerupper,combiners):
   body={'lower':fn(l),'upper':fn(u)};append('formula',body,'Reduce causal interval score without coverage loss after rejected R19/R20',{'coverage_min':.85,'score_ratio_max':.98,'abrupt_score_ratio_max':.95,'width_ratio_max':1.10,'family_coverage_loss_max':.05},{'past_only_features':True,'fit_cal_holdout_disjoint':True,'new_source_or_seed_holdout':True,'no_R19_R20_reuse':True,'ledgers_15200_6112_unchanged':True,'synthetic_only':True,'no_lottery_or_bets':True,'native_executor_pin_required':True,'no_recalculate_history':True})
 elif project=='escriba':
  assert len(facts)==4 and all(not f['training_eligible'] and f['not_homologated'] for f in facts)
  c=next(f for f in facts if f['round']=='R24-independent-contours');m=next(f for f in facts if f['round']=='R22-mask');assert c['multiply_assigned_regions']>0 and c['gaps']>0 and m['stop_mechanism']
  # From evidence-triggered symptoms, compose distinct review recipes rather than repeat crop/mask methods.
  methods={'collision':('one_to_one_bipartite_matching','hierarchy_parent_child_assignment'),'fragmentation':('connected_component_topology','multi_component_union_with_gap_bound')}
  for symptom,ops in methods.items():
   for op,metric in itertools.product(ops,('unique_native_assignments','abstention_precision')):
    append('geometry_recipe',{'symptom':symptom,'method':op,'validation_target':metric,'orientation':'exact_inverse_matrix','index':'non_text_control','ambiguous':'abstain','human_review_required':True},'Improve distinct geometry feedback after R21/R22 and R23/R24 collisions',{'iou_min':.5,'no_duplicate_claims':True,'holdout_source_groups_disjoint':True,'manual_second_review':True},{'local_authorized_metadata_only':True,'new_annotated_sources':True,'original_ids_preserved':True,'no_repeat_crop_mask':True,'no_translation_claim':True,'vision_capability':'unverified_request_assisted_review','native_executor_pin_required':True,'no_recalculate_corpus':True})
 else:raise ValueError('project')
 assert len(set(p['id'] for p in out))==len(out)
 # Choose two distinct strategy signatures; proposals only, never performance scores.
 if project=='mrc-mrcf': selected=[out[1],out[3]]
 else:selected=[out[0],out[4]]
 return out,selected

class Ledger:
 def __init__(self,p):self.p=p;self.db=sqlite3.connect(p);self.db.execute('create table if not exists proposals(id text primary key,body text not null)');self.db.commit()
 def add(self,rows):
  inserted=0
  with self.db:
   for r in rows:
    assert r['state']=='proposal_only' and r['execution_authorized'] is False
    text=encode(r).decode();old=self.db.execute('select body from proposals where id=?',(r['id'],)).fetchone()
    if old:assert old[0]==text
    else:self.db.execute('insert into proposals values (?,?)',(r['id'],text));inserted+=1
  return inserted
 def close(self):self.db.close()

