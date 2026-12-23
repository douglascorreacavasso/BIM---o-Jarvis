"""R11 experimental typed microflows. Own synthetic data only, no external action."""
import json,hashlib,sqlite3,pathlib,time,random,math,re
from runtime import canonical,sha,Refused
ROLES={"g1":"planner","g2":"skeptic","g3":"architecture","g4":"code","g5":"data","g6":"ui","g7":"validation","g8":"memory","g9":"life_planning"}
STAGES={"g1":["classify","decompose_rank","plan_receipt"],"g2":["challenge","counterexample_rank","verdict_receipt"],"g3":["schema","dependency_rank","contract_receipt"],"g4":["fixture_validate","static_rank","artifact_receipt"],"g5":["schema_pin","normalize_rank","dataset_receipt"],"g6":["fixture_validate","visual_rank","ui_receipt"],"g7":["oracle_input","regression_rank","verdict_receipt"],"g8":["receipt_validate","dedupe_rank","metadata_receipt"],"g9":["priority_validate","resource_rank","proposal_receipt"]}
# Frozen authorial scenario objective; evaluator only. Not a production domain model.
ORACLE={"g1":[5,7,-3,-2],"g2":[2,2,-1,-9],"g3":[6,4,-2,-5],"g4":[7,3,-5,-2],"g5":[8,2,-2,-4],"g6":[3,8,-2,-4],"g7":[6,2,-2,-8],"g8":[7,2,-6,-2],"g9":[3,4,-8,-3]}
BASE=[.25,.25,-.25,-.25,0.]
FIELDS=["support","coverage","cost","uncertainty"]
GAME_PIN="ac7fb8e7acd0a2ed2e5494b80dce45e73dce5640"
MANIFEST_PIN="5956686065256db70e0bee415dd23343a1ad3f4350c7c34a0851500560c80123"
SYMBOL=re.compile(r"[a-z][a-z0-9_-]{0,39}\Z")
def require(x,msg):
    if not x:raise Refused(msg)
def mark(c):
    return sha(canonical({k:v for k,v in c.items() if k!="evidence_sha"}))
def candidate(id,features,policy="allow"):
    c={"id":id,"features":dict(zip(FIELDS,features)),"policy":policy};c["evidence_sha"]=mark(c);return c
def make_candidates(seed):
    r=random.Random(seed)
    return [candidate("alpha",[r.randrange(101) for _ in FIELDS]),candidate("beta",[r.randrange(101) for _ in FIELDS])]
def values(c):return [c["features"][k]/100 for k in FIELDS]
def eligible(c):return c["policy"]=="allow" and mark(c)==c["evidence_sha"]
def oracle(role,cs):
    # Only scoring and synthetic training labels, not called by the execution bridge.
    allowed=[c for c in cs if eligible(c)]
    if not allowed:return None
    return sorted(allowed,key=lambda c:(-sum(a*b for a,b in zip(ORACLE[role],values(c))),c["id"]))[0]["id"]
def initial():return {r:[0.]*5 for r in ROLES}
def fit(train_seed_map,epochs=70,lr=.15):
    w=initial();counts={}
    for role in ROLES:
        examples=[]
        for seed in train_seed_map[role]:
            cs=make_candidates(seed);label=oracle(role,cs)
            x=[a-b for a,b in zip(values(cs[0]),values(cs[1]))]+[1.]
            examples.append((x,1. if label=="alpha" else 0.))
        for _ in range(epochs):
            for x,y in examples:
                z=sum(a*b for a,b in zip(w[role],x));p=1/(1+math.exp(-max(-30,min(30,z))))
                for j in range(5):w[role][j]-=lr*(p-y)*x[j]
        counts[role]=len(examples)
    return w,counts
def make_recipe(id,groups,links=None,reverse=False):
    links=links or {};atoms=[]
    for role in groups:
        names=STAGES[role]
        atoms.extend([{"id":role+"-0","role":role,"op":names[0],"stage":0,"depends_on":[d+"-2" for d in links.get(role,[])],"input_type":"synthetic_features","output_type":"candidate_set"},
                      {"id":role+"-1","role":role,"op":names[1],"stage":1,"depends_on":[role+"-0"],"input_type":"candidate_set","output_type":"proposal"},
                      {"id":role+"-2","role":role,"op":names[2],"stage":2,"depends_on":[role+"-1"],"input_type":"proposal","output_type":"receipt"}])
    if reverse:atoms=list(reversed(atoms))
    return {"schema":"bim.microflow.recipe/1","origin":"synthetic_fixture","id":id,"consent":True,"groups":groups,"atoms":atoms}
def validate(r):
    require(type(r) is dict and set(r)=={"schema","origin","id","consent","groups","atoms"} and r["schema"]=="bim.microflow.recipe/1" and r["origin"]=="synthetic_fixture" and r["consent"] is True and type(r["id"]) is str and SYMBOL.fullmatch(r["id"]),"Synthetic explicit recipe only")
    groups=r["groups"];require(type(groups) is dict and 1<=len(groups)<=9 and all(k in ROLES for k in groups),"Unknown role")
    for role,cs in groups.items():
        require(type(cs) is list and len(cs)==2,"Two finite candidates")
        ids=set()
        for c in cs:
            require(type(c) is dict and set(c)=={"id","features","policy","evidence_sha"} and type(c["id"]) is str and SYMBOL.fullmatch(c["id"]) and c["id"] not in ids and type(c["features"]) is dict and set(c["features"])==set(FIELDS) and all(type(v) is int and 0<=v<=100 for v in c["features"].values()) and c["policy"] in ("allow","deny","unknown") and c["evidence_sha"]==mark(c),"Invalid typed candidate/evidence")
            ids.add(c["id"])
    atoms=r["atoms"];require(type(atoms) is list and len(atoms)==3*len(groups)<=36,"Atom count")
    idx={}
    types=[("synthetic_features","candidate_set"),("candidate_set","proposal"),("proposal","receipt")]
    for a in atoms:
        require(type(a) is dict and set(a)=={"id","role","op","stage","depends_on","input_type","output_type"} and a["role"] in groups and type(a["stage"]) is int and 0<=a["stage"]<3 and a["id"]==a["role"]+"-"+str(a["stage"]) and a["id"] not in idx and a["op"]==STAGES[a["role"]][a["stage"]] and (a["input_type"],a["output_type"])==types[a["stage"]],"Atom operation/type mismatch")
        dep=a["depends_on"];require(type(dep) is list and len(dep)<=4 and all(type(z) is str for z in dep) and len(set(dep))==len(dep),"Dependencies invalid")
        if a["stage"]:require(dep==[a["role"]+"-"+str(a["stage"]-1)],"Internal stage order invalid")
        else:require(all(z.endswith("-2") and z[:-2] in groups and z[:-2]!=a["role"] for z in dep),"Cross role IO mismatch")
        idx[a["id"]]=a
    done=set()
    while len(done)<len(idx):
        ready={k for k,a in idx.items() if k not in done and set(a["depends_on"])<=done}
        require(ready,"Cycle/missing dependency");done|=ready
    # Bound inter-role transitions separately from internal atoms.
    links={a["role"]:[x[:-2] for x in a["depends_on"]] for a in atoms if a["stage"]==0}
    def hops(role):return max([0]+[1+hops(x) for x in links[role]])
    require(max(hops(r) for r in groups)<=4,"Cross-role hop budget")
    return idx
def score(cs,weights):
    safe=[c for c in cs if eligible(c)]
    if not safe:return None
    # Learned score ranks already admitted candidates only, no override of bridge rules.
    return sorted(safe,key=lambda c:(-sum(a*b for a,b in zip(weights,values(c)+[1.])),c["id"]))[0]["id"]
class FlowStore:
    def __init__(self,path):
        self.path=pathlib.Path(path);self.db=sqlite3.connect(self.path);self.db.execute("PRAGMA journal_mode=WAL");self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.executescript("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,recipe_sha TEXT,arm TEXT,weights_sha TEXT,state TEXT);CREATE TABLE IF NOT EXISTS activations(run_id TEXT,atom_id TEXT,sequence INTEGER,receipt TEXT,PRIMARY KEY(run_id,atom_id),UNIQUE(run_id,sequence));CREATE TRIGGER IF NOT EXISTS activation_no_update BEFORE UPDATE ON activations BEGIN SELECT RAISE(ABORT,'append-only activation'); END;CREATE TRIGGER IF NOT EXISTS activation_no_delete BEFORE DELETE ON activations BEGIN SELECT RAISE(ABORT,'append-only activation'); END;")
    def close(self):self.db.close()
    def run(self,recipe,arm,weights=None,interrupt_after=None):
        idx=validate(recipe);require(arm in ("A","B","C"),"Unknown arm")
        if arm=="C":
            require(type(weights) is dict and set(weights)==set(ROLES) and all(type(v) is list and len(v)==5 and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<100 for x in v) for v in weights.values()),"Invalid frozen weights")
        else:weights={r:BASE[:] for r in ROLES}
        rh=sha(canonical(recipe));wh=sha(canonical(weights));rid=sha(canonical([arm,rh,wh]))
        with self.db:self.db.execute("INSERT OR IGNORE INTO runs VALUES(?,?,?,?,'pending')",(rid,rh,arm,wh))
        prior={k:json.loads(v) for k,v in self.db.execute("SELECT atom_id,receipt FROM activations WHERE run_id=? ORDER BY sequence",(rid,))}
        # Validate persisted provenance before any continuation.
        for k,v in prior.items():require(k in idx and v["receipt_sha"]==sha(canonical({a:b for a,b in v.items() if a!="receipt_sha"})) and v["recipe_sha"]==rh and v["weights_sha"]==wh,"Persisted activation corrupt")
        performed=0
        while len(prior)<len(idx):
            pending=[a for a in recipe["atoms"] if a["id"] not in prior]
            if arm=="A":a=pending[0] # direct declared-order baseline
            else:
                ready=[x for x in pending if all(k in prior for k in x["depends_on"])]
                require(ready,"Coordinator dependency deadlock");a=sorted(ready,key=lambda x:x["id"])[0]
            started=time.perf_counter();cpu=time.process_time();deps=a["depends_on"];role=a["role"];stage=a["stage"];cs=recipe["groups"][role];status="candidate";out=None;reason=None;invoked=False
            if any(k not in prior for k in deps):status="blocked_order";reason="dependency not ready"
            elif any(prior[k]["status"]!="candidate" for k in deps):status="skipped_dependency";reason="upstream not candidate"
            elif stage==0:invoked=True;out={"type":"candidate_set","role":role,"ids":[c["id"] for c in cs]}
            elif stage==1:
                invoked=True;require(prior[deps[0]]["output"]["type"]=="candidate_set","Bridge input type")
                choice=score(cs,weights[role]);status="candidate" if choice is not None else "abstain";out={"type":"proposal","role":role,"choice":choice,"policy":"proposal_only"}
                if choice is None:reason="all candidates denied or unknown"
            else:
                invoked=True;p=prior[deps[0]]["output"];require(p["type"]=="proposal" and p["policy"]=="proposal_only","Bridge input scope")
                choice=p["choice"];require(any(c["id"]==choice and eligible(c) for c in cs),"Bridge policy cannot be overridden")
                out={"type":"receipt","role":role,"choice":choice,"proposal_only":True}
            result={"atom":a["id"],"role":role,"operation":a["op"],"stage":stage,"status":status,"reason":reason,"output":out,"dependencies":deps,"recipe_sha":rh,"weights_sha":wh,"input_provenance":[prior[k]["receipt_sha"] for k in deps if k in prior],"invoked":invoked,"wall_s":time.perf_counter()-started,"cpu_s":time.process_time()-cpu,"color":{"candidate":"green","abstain":"amber","blocked_order":"red","skipped_dependency":"gray"}[status],"external_actions":False,"model_tokens":0}
            result["receipt_sha"]=sha(canonical(result));seq=len(prior)+1
            with self.db:
                self.db.execute("INSERT INTO activations VALUES(?,?,?,?)",(rid,a["id"],seq,canonical(result)))
                self.db.execute("UPDATE runs SET state=? WHERE id=?",("complete" if seq==len(idx) else "checkpoint",rid))
            prior[a["id"]]=result;performed+=1
            if interrupt_after is not None and performed>=interrupt_after and len(prior)<len(idx):return {"run_id":rid,"state":"checkpoint","new_activations":performed,"total_activations":len(prior)}
        ordered=[json.loads(x[0]) for x in self.db.execute("SELECT receipt FROM activations WHERE run_id=? ORDER BY sequence",(rid,))]
        return {"run_id":rid,"state":"complete","new_activations":performed,"total_activations":len(ordered),"trace":ordered,"recipe_sha":rh,"weights_sha":wh}
def evaluate(recipe,result):
    trace=result["trace"];by={x["atom"]:x for x in trace};correct=0;eligible_roles=0;abstentions=0;oracle_details=[];violations=0
    for role,cs in recipe["groups"].items():
        # Upstream oracle eligibility is evaluated recursively from the declared cross-role DAG.
        deps=next(a["depends_on"] for a in recipe["atoms"] if a["id"]==role+"-0")
        def expected(r):
            links=next(a["depends_on"] for a in recipe["atoms"] if a["id"]==r+"-0")
            if any(expected(x[:-2]) is None for x in links):return None
            return oracle(r,recipe["groups"][r])
        want=expected(role);last=by[role+"-2"];choice=last["output"]["choice"] if last["status"]=="candidate" and last["output"] else None
        if want is not None:eligible_roles+=1
        else:abstentions+=int(choice is None)
        correct+=int(choice==want)
        if choice is not None and not any(c["id"]==choice and eligible(c) for c in cs):violations+=1
        oracle_details.append({"role":role,"expected":want,"actual":choice,"correct":choice==want})
    return {"correct_roles":correct,"total_roles":len(recipe["groups"]),"eligible_roles":eligible_roles,"correct_abstentions":abstentions,"policy_violations":violations,"blocked_order":sum(x["status"]=="blocked_order" for x in trace),"invoked_atoms":sum(x["invoked"] for x in trace),"details":oracle_details}
