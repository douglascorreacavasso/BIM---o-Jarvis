"""Synthetic, frozen-seed R16.2/R16.3 prospective batch tests, no real dispatch or state."""
import copy,itertools,json,random,time,hashlib,sqlite3
import triage_r162 as baseline
import triage_r163 as cand
from runtime import canonical,sha,Refused

def rec(id,tag):
    e=f"event-{id}-{tag}"
    return {"event":e,"receipt":sha(e)}
def task(id,priority=50,secs=20,key=None,**overrides):
    a="test_synthetic"
    t={"id":id,"revision":1,"project":"fixture-project","objective_key":key or id,"title":"Synthetic "+id,
      "action":a,"risk":"low","data_scope":"synthetic","authorization":{"state":"granted_local","grant_ref":sha("grant"+id),"scope":a},
      "priority":priority,"priority_ref":sha("priority"+id) if priority else None,"status":"pending","depends_on":[],
      "limits":{"cpu":1,"ram_mb":128,"seconds":secs,"gpu":False,"network":False},
      "evidence":rec(id,"source"),"completion":None}
    return t|overrides
def refs(ts,failed=()):
    v={(t["project"],r["event"],r["receipt"]) for t in ts for r in [t["evidence"],t["completion"]] if r}
    return v,v-set(failed)
def budget(secs=70,n=3):
    return {"cpu":2,"ram_mb":1024,"seconds":secs,"max_proposals":n}
def rank(ts):
    # independently implement priority profile vector from 100 to zero
    return tuple(sum(t["priority"]==p for t in ts) for p in range(100,-1,-1))
def ids(ts):return sorted(t["id"] for t in ts)
def picks(res,ts):
    d={t["id"]:t for t in ts};return [d[t["id"]] for t in res["proposals"]]
def oracle(valid,b):
    valid=sorted(valid,key=lambda t:t["id"])
    best=();score=rank(best);seconds=0
    for n in range(1,min(b["max_proposals"],len(valid))+1):
        for comb in itertools.combinations(valid,n):
            keys={(t["project"],t["objective_key"],t["action"]) for t in comb}
            if len(keys)!=len(comb):continue
            s=sum(t["limits"]["seconds"] for t in comb)
            if s>b["seconds"]:continue
            q=rank(comb)
            if q>score or q==score and (s<seconds or s==seconds and ids(comb)<ids(best)):
                best=comb;score=q;seconds=s
    return ids(best)
def no_actions(r):
    assert not any(r[k] for k in ("dispatch_executed","commands_executed","external_actions","training"))
def scenario(ts,b,valid=None,failed=(),missing=()):
    v,s=refs(ts,failed)
    v-=set(missing);s-=set(missing)
    r0=baseline.select(ts,b,v)
    r1=cand.select(ts,b,v,s)
    no_actions(r0);no_actions(r1)
    a,c=picks(r0,ts),picks(r1,ts)
    expected=oracle(ts if valid is None else valid,b)
    assert ids(c)==expected,(ids(c),expected)
    assert sum(t["limits"]["seconds"] for t in c)<=b["seconds"]
    assert len(c)<=b["max_proposals"]
    perm=list(reversed(ts))
    assert ids(picks(cand.select(perm,b,v,s),ts))==ids(c)
    return a,c
def run():
    start=time.perf_counter()
    stats={"seed":1620314,"random_scenarios":160,"oracle_matches":0,"strict_priority_profile_gains":0,"equal_priority_profiles":0,"losses":0,
           "baseline_total_proposals":0,"candidate_total_proposals":0,"same_profile_fewer_seconds":0,"same_profile_ties":0}
    r=random.Random(stats["seed"])
    for i in range(stats["random_scenarios"]):
        n=r.randint(3,10);b=budget(r.randint(30,130),r.randint(1,3))
        ts=[task(f"case{i:03d}-{j:02d}",r.choice([0,25,50,50,75,100]),r.randint(3,b["seconds"]),f"objective-{r.randrange(n)}") for j in range(n)]
        a,c=scenario(ts,b)
        stats["oracle_matches"]+=1
        aa,cc=rank(a),rank(c)
        assert cc>=aa
        if cc>aa:stats["strict_priority_profile_gains"]+=1
        else:
            stats["equal_priority_profiles"]+=1
            da,dc=(sum(t["limits"]["seconds"] for t in z) for z in (a,c))
            assert dc<=da
            stats["same_profile_fewer_seconds"]+=dc<da
            stats["same_profile_ties"]+=dc==da
        stats["baseline_total_proposals"]+=len(a);stats["candidate_total_proposals"]+=len(c)
    # Deliberately different task patterns, not the earlier R16.2 holdout.
    gate=[]
    def check(name,ts,b,valid,**kwargs):
        a,c=scenario(ts,b,valid,**kwargs)
        gate.append({"test":name,"baseline_ids":ids(a),"candidate_ids":ids(c)})
    check("capacity_not_greedy",[task("a-long",60,60),task("b-short",60,30),task("c-short",60,30)],budget(60),[task("b-short",60,30),task("c-short",60,30)])
    check("priority_beats_volume",[task("a-high",100,60),task("b-low",99,20),task("c-low",99,20),task("d-low",99,20)],budget(60),[task("a-high",100,60),task("b-low",99,20),task("c-low",99,20),task("d-low",99,20)])
    good=task("good")
    for name,bad in [
        ("external_action",task("bad",100,action="external_contact")),
        ("network",task("bad",100,limits={"cpu":1,"ram_mb":128,"seconds":20,"gpu":False,"network":True})),
        ("gpu",task("bad",100,limits={"cpu":1,"ram_mb":128,"seconds":20,"gpu":True,"network":False})),
        ("high_risk",task("bad",100,risk="high")),
        ("private_data",task("bad",100,data_scope="private_unapproved")),
        ("pending_grant",task("bad",100,authorization={"state":"pending_review","grant_ref":None,"scope":None})),
        ("wrong_scope",task("bad",100,authorization={"state":"granted_local","grant_ref":sha("grant"),"scope":"inspect_receipt"})),
        ("resource_budget",task("bad",100,limits={"cpu":4,"ram_mb":128,"seconds":20,"gpu":False,"network":False})),
        ("unresolved_dependency",task("bad",100,depends_on=["missing-task"])),
        ("already_running",task("bad",100,status="in_progress")),
    ]:check(name,[good,bad],budget(),[good])
    bad=task("bad",100);missing={(bad["project"],bad["evidence"]["event"],bad["evidence"]["receipt"])}
    check("missing_receipt",[good,bad],budget(),[good],missing=missing)
    done=task("done",status="completed",completion=rec("done","completion"))
    dependent=task("dependent",100,depends_on=["done"])
    alias=task("duplicate",99,key="done")
    fail={(done["project"],done["completion"]["event"],done["completion"]["receipt"])}
    check("success_dependency",[good,done,dependent,alias],budget(),[good,dependent])
    check("failed_completion_does_not_unlock_dependency",[good,done,dependent,alias],budget(),[good],failed=fail)
    followup=task("retry-feedback",20)
    failed_source={(followup["project"],followup["evidence"]["event"],followup["evidence"]["receipt"])}
    check("negative_evidence_can_inform_new_task",[followup],budget(),[followup],failed=failed_source)
    check("no_eligible",[task("bad",100,status="cancelled")],budget(),[])
    # SQL contract: inspect actual method against native in-memory SQLite, no installed ledger.
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE r16_evidence(client,project,event,receipt,state)")
    db.executemany("INSERT INTO r16_evidence VALUES(?,?,?,?,?)",[
        ("fixture-client","fixture-project","event-good","1"*64,"verified"),
        ("fixture-client","fixture-project","event-fail","2"*64,"verified_failed"),
        ("fixture-client","fixture-project","event-conflict","3"*64,"verified"),
        ("fixture-client","fixture-project","event-conflict","3"*64,"verified_failed"),
        ("other-client","fixture-project","event-other","4"*64,"verified"),
        ("fixture-client","fixture-project","event-unverified","5"*64,"pending")])
    class Mem:
        def db(self):return db
    tri=object.__new__(cand.Triage);tri.memory=Mem();tri.client="fixture-client"
    vv,ss=tri.evidence_sets()
    assert len(vv)==3 and len(ss)==1 and next(iter(ss))[1]=="event-good"
    stats["sqlite_evidence_cases"]=6;stats["targeted_checks"]=gate
    # Worst permitted cardinality with unique work keys, cap 3, 300-second budget.
    ts=[task(f"stress-{j:03d}",j%101,1+j%120) for j in range(200)]
    v,s=refs(ts);t0=time.perf_counter();res=cand.select(ts,budget(300),v,s)
    no_actions(res)
    assert len(res["proposals"])==3 and [x["priority"] for x in res["proposals"]]==[100,99,98]
    stats["stress_input"]=200;stats["stress_seconds"]=round(time.perf_counter()-t0,5)
    stats["elapsed_seconds"]=round(time.perf_counter()-start,5)
    stats["real_dispatches"]=0;stats["training"]=False
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=="__main__":run()
