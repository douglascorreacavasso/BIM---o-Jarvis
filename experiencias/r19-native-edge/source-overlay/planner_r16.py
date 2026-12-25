"""R16 goal-directed bounded relation search; candidate recipes are operation patterns, never code."""
import itertools, time, json, random, re
from fractions import Fraction
from decimal import Decimal,ROUND_HALF_UP
from runtime import canonical,sha,Refused
from manager_hub import require,HEX
from discussion_relations import verify_plan
from experience_r16 import GOALS,check_id
OPS=("compare","describe","transfer_index","gate")
MAX_ATOMS=100
MAX_PLANS=128
def shape_of(goal,cards):
    shape=[goal,sorted(x["unit"] for x in cards),len(cards)]
    # Explicit-support comparison recipes are versioned; old semantic-unsafe shapes are not reused.
    if any(a["unit"]==b["unit"]=="percent" and compareable(a,b) for a,b in itertools.combinations(cards,2)):shape.append("r16.1-matched-support")
    return sha(canonical(shape))
def recipe_signature(plan):return sorted((r["kind"],len(r["ids"])) for r in plan["relations"])
def recipe_id(goal,shape,signature):return sha(canonical([goal,shape,signature]))
def atom(kind,ids,assertion):return {"kind":kind,"ids":ids,"assertion":assertion}
def wrap(atoms):return {"disposition":"bounded","relations":atoms}
ABSTAIN={"disposition":"insufficient_evidence","relations":[]}
def source(c):return (c.get("event_id"),c.get("proof_sha"),c.get("doc"))
def val(c):
    if c["unit"]=="count":
        v=int(c["value"]);require(str(v)==c["value"] and v>=0,"Count")
        return Fraction(v)
    if c["unit"]=="percent":
        n,d=map(int,c["ratio"].split("/"));require(d>0 and 0<=n<=d,"Ratio")
        v=Fraction(100*n,d);require(Decimal(c["value"])==(Decimal(100*n)/Decimal(d)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP),"Rate mismatch")
        return v
    raise ValueError("Numeric unit")
def comparison_support(c):
    s=c.get("comparison_support")
    if (type(s) is not dict or set(s)!={"cohort_sha256","protocol_sha256","metric_id","sample_count","provenance"}
        or s["provenance"]!="exact_hashed_document_declaration"
        or not all(type(s[k]) is str and HEX.fullmatch(s[k]) for k in ("cohort_sha256","protocol_sha256"))
        or not type(s["metric_id"]) is str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}",s["metric_id"])
        or type(s["sample_count"]) is not int):return None
    try:
        _,den=map(int,c["ratio"].split("/"))
        if den<=0 or s["sample_count"]!=den:return None
    except (ValueError,KeyError,TypeError):return None
    return (s["cohort_sha256"],s["protocol_sha256"],s["metric_id"],s["sample_count"])
def compareable(a,b):
    p,q=a["path"],b["path"]
    if len(p)<2 or len(p)!=len(q) or p[-1]!=q[-1] or p[:-2]!=q[:-2] or p[-2]==q[-2] or a["unit"]!=b["unit"] or a["unit"] not in ("count","percent") or source(a)!=source(b) or not all(source(a)):return False
    if a["unit"]=="percent":
        x,y=a.get("denominator_path"),b.get("denominator_path")
        if not isinstance(x,list) or not isinstance(y,list) or x[:-1]!=p[:-1] or y[:-1]!=q[:-1] or x[-1]!=y[-1]:return False
        sa,sb=comparison_support(a),comparison_support(b)
        if sa is None or sb is None or sa!=sb:return False
    return True
def oracle_atom(r,cs):
    try:
        k=r["kind"];a=r["assertion"]
        if k=="compare":
            if len(cs)!=2 or not compareable(*cs):return False
            x,y=map(val,cs);return a==("lt" if x<y else "gt" if x>y else "eq")
        if k=="describe":
            if len(cs)!=1 or a!="fact":return False
            c=cs[0]
            if c["unit"]=="boolean":return c["value"] in ("true","false")
            val(c);return True
        if k=="gate":return len(cs)==1 and cs[0]["path"]==["gate","passed"] and cs[0]["unit"]=="boolean" and a==("pass" if cs[0]["value"]=="true" else "fail") and cs[0]["value"] in ("true","false")
        if k=="transfer_index":
            if len(cs)!=3 or a!="metadata_only" or len({source(c) for c in cs})!=1 or not all(source(cs[0])):return False
            p={tuple(c["path"]):c for c in cs}
            if set(p)!={("cases",),("execution_required_for_import",),("training_eligible",)}:return False
            return p[("cases",)]["unit"]=="count" and val(p[("cases",)])>=0 and all(p[(k,)]["unit"]=="boolean" and p[(k,)]["value"]=="false" for k in ("execution_required_for_import","training_eligible"))
    except (KeyError,ValueError,TypeError,Refused,ArithmeticError,AttributeError,IndexError):return False
    return False
def validate_cards(cards):
    require(type(cards) is list and 1<=len(cards)<=6,"Card limit 1-6")
    require(all(type(x) is dict and set(("id","label","unit","value","path","scope","event_id","proof_sha","doc"))<=set(x) for x in cards),"Typed cards required")
    ids=[x["id"] for x in cards];require(len(set(ids))==len(ids),"Duplicate cards")
    for c in cards:
        require(all(isinstance(c[k],str) and 1<=len(c[k])<=250 for k in ("id","label","unit","value","scope","event_id","proof_sha","doc")) and HEX.fullmatch(c["proof_sha"]),"Card field bounds")
        require(type(c["path"]) is list and 1<=len(c["path"])<=8 and all(isinstance(x,str) and 1<=len(x)<=80 for x in c["path"]),"Card path")
def independent_plan_ok(plan,cards,goal):
    """Different implementation from the R15 renderer: exact rational math and typed coverage."""
    if plan.get("disposition")!="bounded":return False
    by={x["id"]:x for x in cards};used=set();kinds=[]
    for r in plan["relations"]:
        if len(set(r["ids"]))!=len(r["ids"]) or used.intersection(r["ids"]) or not all(x in by for x in r["ids"]):return False
        if not oracle_atom(r,[by[x] for x in r["ids"]]):return False
        used.update(r["ids"]);kinds.append(r["kind"])
    if used!=set(by):return False
    if goal=="audit":return True
    kind={"transfer":"transfer_index","compare":"compare","gate":"gate","describe":"describe"}[goal]
    return all(k==kind for k in kinds)
def atoms_for(cards):
    ids=[x["id"] for x in cards];rows=[atom("describe",[x],"fact") for x in ids]
    rows.extend(atom("gate",[x],v) for x in ids for v in ("pass","fail"))
    rows.extend(atom("compare",list(pair),v) for pair in itertools.combinations(ids,2) for v in ("lt","gt","eq"))
    rows.extend(atom("transfer_index",list(triple),"metadata_only") for triple in itertools.combinations(ids,3))
    return rows
def plan_search(cards,goal,rules=(),recipes=(),disabled=()):
    validate_cards(cards);require(goal in GOALS,"Unknown goal")
    index={x["id"]:x for x in cards};ids=set(index);atoms=[];attempts=0;plan_checks=0
    for r in atoms_for(cards)[:MAX_ATOMS]:
        if goal!="audit" and r["kind"]!={"transfer":"transfer_index","compare":"compare","gate":"gate","describe":"describe"}[goal]:continue
        attempts+=1
        cs=[index[x] for x in r["ids"]]
        if verify_plan(canonical(wrap([r])),cs,"stop","r16_atom")["status"]=="verified_summary" and oracle_atom(r,cs):atoms.append(r)
    # Retrieval is an ordering prior, never a truth oracle.
    weights={"describe":1,"compare":4,"gate":3,"transfer_index":5}
    if "ratio-denominator" in rules:weights["compare"]+=2
    if "scope-before-promotion" in rules:weights["gate"]+=2
    if "metadata-not-weights" in rules:weights["transfer_index"]+=2
    if "structured-not-prose" in rules:weights["describe"]+=1
    shape=shape_of(goal,cards);active={x[0] for x in recipes};candidates=[]
    atoms.sort(key=lambda r:(-weights[r["kind"]],-len(r["ids"]),canonical(r)))
    def dfs(remaining,chosen):
        nonlocal plan_checks
        if plan_checks>=MAX_PLANS:return
        if not remaining:
            plan_checks+=1;p=wrap(chosen);gate=verify_plan(canonical(p),cards,"stop","r16_composition")
            if gate["status"]=="verified_summary" and independent_plan_ok(p,cards,goal):
                sig=recipe_signature(p);rid=recipe_id(goal,shape,sig)
                if rid not in disabled:candidates.append((sum(weights[x["kind"]] for x in chosen),-len(chosen),rid in active,rid,canonical(p),p,gate))
            return
        first=min(remaining)
        for a in atoms:
            aset=set(a["ids"])
            if first in aset and aset<=remaining:dfs(remaining-aset,chosen+[a])
    dfs(ids,[])
    if not candidates:
        return {"plan":ABSTAIN,"status":"abstained","attempts":attempts,"plan_checks":plan_checks,"recipe":None,"shape":shape,"reused":False,"clinical_or_product_approval":False}
    # Distinct relation coverage, then fewer operations, then pre-tested recipe. Ties deterministic.
    score,_,reused,rid,_,p,gate=sorted(candidates,key=lambda x:(-x[0],-x[1],-int(x[2]),x[4]))[0]
    return {"plan":p,"status":"verified_summary","attempts":attempts,"plan_checks":plan_checks,"recipe":rid,"shape":shape,"signature":recipe_signature(p),"reused":reused,"summary":gate["summary"],"clinical_or_product_approval":False}
def sandbox_case(cards,goal):
    # Independent synthetic transfer witness: same typed structure, different IDs/proof/count/ratio, no source values retained.
    out=[];groups={s:i for i,s in enumerate(sorted({source(c) for c in cards}))}
    for i,c in enumerate(reversed(cards)):
        n={"id":"sb"+str(i),"label":"Fixture "+str(i),"path":list(c["path"]),"scope":"synthetic isolated transfer check","unit":c["unit"],"event_id":"sandbox-"+str(groups[source(c)]),"proof_sha":sha("synthetic-group-"+str(groups[source(c)])),"doc":"sandbox-doc","value":c["value"]}
        # Preserve boolean semantics on transfer/gate; numeric values deliberately differ.
        if c["unit"]=="count":n["value"]=str(i+11)
        elif c["unit"]=="percent":
            n["ratio"]=f"{i+1}/11";n["value"]=str((Decimal(100*(i+1))/Decimal(11)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP));n["denominator_path"]=list(c["denominator_path"])
            sup=comparison_support(c)
            if sup is not None:
                n["comparison_support"]={"cohort_sha256":sha("sandbox-cohort:"+sup[0]),"protocol_sha256":sha("sandbox-protocol:"+sup[1]),"metric_id":sup[2],"sample_count":11,"provenance":"exact_hashed_document_declaration"}
        out.append(n)
    return out
def execute(memory,project,request,goal,cards,initial=None,confirmed=False,learn=True):
    check_id(project);check_id(request);require(confirmed is True and goal in GOALS,"Explicit bounded task confirmation")
    validate_cards(cards);require(initial is None or type(initial) is dict,"Initial plan format")
    input_sha=sha(canonical([goal,cards,initial]))
    with memory.db() as c:
        old=c.execute("SELECT input_sha,result FROM r16_decision WHERE client=? AND project=? AND request=?",(memory.client,project,request)).fetchone()
    if old:require(old[0]==input_sha,"Conflicting request ID");return {**json.loads(old[1]),"idempotent":True}
    start=time.perf_counter();rules=memory.rules(goal);shape=shape_of(goal,cards);recipes=memory.active_recipes(goal,shape)
    baseline=verify_plan(canonical(initial or ABSTAIN),cards,"stop","r15_operator_plan")
    if baseline["status"]=="verified_summary" and independent_plan_ok(initial,cards,goal):
        result={"status":"verified_summary","plan":initial,"summary":baseline["summary"],"recipe":None,"reused":False,"attempts":0,"plan_checks":0,"source":"existing_verified_operator_plan","new_plan_without_specific_instruction":False,"validated_recipe":False}
    else:
        result=plan_search(cards,goal,rules,recipes,memory.disabled_recipes(goal,shape));result["source"]="bounded_compositional_search";result["new_plan_without_specific_instruction"]=result["status"]=="verified_summary" and (initial is None or baseline["status"]!="verified_summary")
        result["validated_recipe"]=False
        if result["status"]=="abstained" and goal=="compare" and any(c["unit"]=="percent" for c in cards):
            result["abstention_reason"]="Matched cohort, protocol, metric, support count and exact-document provenance required."
        if result["status"]=="verified_summary" and not result["reused"] and learn:
            trial_cards=sandbox_case(cards,goal)
            trial=plan_search(trial_cards,goal,rules,[(result["recipe"],None,None)])
            same=trial.get("recipe")==result["recipe"] and trial["status"]=="verified_summary" and independent_plan_ok(trial["plan"],trial_cards,goal)
            test_sha=sha(canonical([trial_cards,trial.get("plan"),same]))
            result["sandbox"]={"passed":same,"test_sha":test_sha,"distinct_artificial_case":True,"no_code_generated":True}
            if same:
                with memory.db() as c:
                    inserted=c.execute("INSERT OR IGNORE INTO r16_recipe VALUES(?,?,?,?,?,?,?)",(memory.client,result["recipe"],goal,shape,canonical(result["signature"]),test_sha,time.time())).rowcount
                    # Never reactivate a rolled-back recipe automatically.
                    if inserted:
                        c.execute("INSERT INTO r16_recipe_action VALUES(?,?,?,?,?)",(memory.client,result["recipe"],"activate",test_sha,time.time()))
                result["validated_recipe"]=bool(inserted)
            else:result["quarantined_recipe"]=True
    result.update({"client":memory.client,"project":project,"request":request,"input_sha":input_sha,"initial_status":baseline["status"],"retrieved_rule_provenance":rules,"duration_s":time.perf_counter()-start,"weights_changed":False,"model_calls":0,"human_approval":"pending","production_changed":False})
    # Do not retain raw cards, plan/summary or user labels in cross-profile DB. Only decision hash, recipe and general scope.
    stored={k:v for k,v in result.items() if k not in ("plan","summary")}
    stored["plan_sha"]=sha(canonical(result["plan"]))
    with memory.db() as c:
        inserted=c.execute("INSERT OR IGNORE INTO r16_decision VALUES(?,?,?,?,?,?)",(memory.client,project,request,input_sha,canonical(stored),time.time())).rowcount
        if not inserted:
            prior=c.execute("SELECT input_sha,result FROM r16_decision WHERE client=? AND project=? AND request=?",(memory.client,project,request)).fetchone();require(prior and prior[0]==input_sha,"Conflicting concurrent request");return {**json.loads(prior[1]),"idempotent":True}
    return result

