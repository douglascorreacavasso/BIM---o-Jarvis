"""R11 contract and guard tests on fresh own fixtures only."""
import copy
from runtime import Refused,canonical,sha
from microflow_engine import make_recipe,make_candidates,candidate,validate,score,ROLES,BASE,initial,fit
from microflow_fixtures import TRAIN,SINGLE,CROSS,prereg
checks=[]
def ck(n,v):assert v,n;checks.append(n)
def rejected(f):
    try:f();return False
    except Refused:return True
g={"g1":make_candidates(123),"g2":make_candidates(124)}
r=make_recipe("contract-new",g,{"g2":["g1"]});validate(r);ck("valid typed DAG",True)
bad={**r,"origin":"personal_data"};ck("origin refused",rejected(lambda:validate(bad)))
bad={**r,"consent":False};ck("consent refused",rejected(lambda:validate(bad)))
bad=copy.deepcopy(r);bad["groups"]["g1"][0]["features"]["support"]=101;ck("tampered evidence refused",rejected(lambda:validate(bad)))
bad=copy.deepcopy(r);bad["atoms"][0]["output_type"]="free_command";ck("IO type mismatch",rejected(lambda:validate(bad)))
bad=copy.deepcopy(r);bad["atoms"][0]["op"]="execute";ck("unknown operation refused",rejected(lambda:validate(bad)))
bad=copy.deepcopy(r);bad["atoms"][0]["depends_on"]=["g9-2"];ck("missing role dependency refused",rejected(lambda:validate(bad)))
bad=make_recipe("cycle-new",g,{"g1":["g2"],"g2":["g1"]});ck("cycle refused",rejected(lambda:validate(bad)))
groups={r:make_candidates(200+i) for i,r in enumerate(list(ROLES)[:6])};links={f"g{i}":[f"g{i-1}"] for i in range(2,7)};bad=make_recipe("hops-new",groups,links);ck("hop limit refused",rejected(lambda:validate(bad)))
cs=[candidate("alpha",[100,100,0,0],"deny"),candidate("beta",[0,0,100,100],"allow")]
ck("adversarial score cannot override deny",score(cs,[99,99,-99,-99,0])=="beta")
cs=[candidate("alpha",[100,100,0,0],"deny"),candidate("beta",[100,100,0,0],"unknown")]
ck("unknown/deny abstain",score(cs,[99,99,-99,-99,0]) is None)
cs=[candidate("alpha",[30,40,50,60]),candidate("beta",[30,40,50,60])]
ck("tie stable",score(cs,BASE)=="alpha")
pre=prereg();train=set(x for a in TRAIN.values() for x in a);hold=set(x for a in SINGLE.values() for x in a)|set(x for a in CROSS.values() for x in a.values())
ck("train/holdout disjoint",not train&hold and len(pre["recipes"])==21)
ck("nine separate roles and no global neural claim",len(initial())==9 and pre["global"]=="deterministic coordinator" and pre["central"]=="deterministic typed safety bridge")
print("PASS",len(checks),checks)
