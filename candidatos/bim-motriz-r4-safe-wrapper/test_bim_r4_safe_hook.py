"""Synthetic R6 safe wrapper equivalence and metadata hook controls; no process or live state."""
import importlib.util,json,tempfile,itertools,ast,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(p,name):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main(base_path,candidate_path):
 a=load(base_path,"r6_base");b=load(candidate_path,"r6_new")
 # The prior R6 state transition function AST must be byte-for-byte equivalent structurally.
 def fn(p,n):return ast.dump(next(x for x in ast.parse(p.read_text(encoding="utf8")).body if isinstance(x,ast.FunctionDef) and x.name==n),include_attributes=False)
 assert fn(base_path,"next_state")==fn(candidate_path,"next_state")
 assert fn(base_path,"fingerprint")==fn(candidate_path,"fingerprint")
 prev=[None,{},[],{"same_cycles":"bad"},{"same_cycles":-1},{"key":"wrong","same_cycles":2}]
 for n,key,state,new,prior in itertools.product(range(4),("k","other"),("watching","replanned","awaiting_native_capability","manager_waiting"),(True,False),("id","other",None)):
  prev.append({"key":key,"same_cycles":n,"state":state,"new_evidence":new,"last_decision":prior})
 count=0
 for p,key,action,decision in itertools.product(prev,("k","other"),(None,"request_native_capability","inspect_admission_receipt"),(None,"id","other")):
  assert a.next_state(p,key,action,decision)==b.next_state(p,key,action,decision)
  count+=1
 class C:
  def __init__(self):self.calls=[]
  def motriz_idea_observation(self,prior,dispatch=False):
   self.calls.append((prior,dispatch));return {"state":"capability_missing","objectives":{}}
 hooks=0
 with tempfile.TemporaryDirectory() as d:
  stage=Path(d).resolve();ctx=C();writes=[]
  def read(p,*args):return json.loads(p.read_text()) if p.exists() else None
  def atomic(p,v):writes.append(p.name);p.write_text(json.dumps(v),encoding="utf8")
  assert b.motriz_ideas_tick(stage,ctx,read,atomic)["state"]=="authorization_required" and not ctx.calls;hooks+=1
  (stage/"motriz-idea-objectives.json").write_text("{}",encoding="utf8")
  assert b.motriz_ideas_tick(stage,ctx,read,atomic)["state"]=="capability_missing" and ctx.calls==[({},True)] and writes==["motriz-ideas-watch.json"];hooks+=1
  assert b.motriz_ideas_tick(stage,ctx,read,atomic)["state"]=="capability_missing" and ctx.calls[-1][0]["state"]=="capability_missing";hooks+=1
  class Broken:
   def motriz_idea_observation(self,*a,**k):raise OSError("synthetic native failure")
  assert b.motriz_ideas_tick(stage,Broken(),read,atomic)["state"]=="native_unverified_reconcile";hooks+=1
  (stage/"motriz-ideas-watch.tmp").write_text("busy")
  assert b.motriz_ideas_tick(stage,ctx,read,atomic)["state"]=="journal_guarded" and len(ctx.calls)==2;hooks+=1
 # Existing native guard path for invalid fixture directory (no stage access).
 result=b.run(ROOT)
 assert result["state"]=="guarded";hooks+=1
 print(json.dumps({"r6_equivalence_cases":count,"hook_cases":hooks,"original_next_state_ast_unchanged":True,"original_fingerprint_ast_unchanged":True,"live_changes":False,"scope":"synthetic R6 state/cycle and isolated hook; full 11M not repeated"}))
if __name__=="__main__":
 import sys;main(Path(sys.argv[1]),Path(sys.argv[2]))
