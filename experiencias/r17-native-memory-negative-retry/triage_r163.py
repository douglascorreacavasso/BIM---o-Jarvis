"""R17 candidate: successful duplicate-completion guard; negative receipts remain diagnostic; proposal only."""
import json,sqlite3,time,pathlib
from runtime import canonical,sha,Refused
from manager_hub import require,ID,HEX

OBJECTIVE="priorizar trabalho seguro pendente"
ACTIONS={"inspect_receipt","read_only_local_review","test_synthetic","external_contact","modify_stable","train_model","real_service"}
SAFE_ACTIONS={"inspect_receipt","read_only_local_review","test_synthetic"}
DATA={"synthetic","public_licensed_metadata","owner_authorized_metadata","private_unapproved","unknown"}
SAFE_DATA=DATA-{"private_unapproved","unknown"}
STATUS={"pending","blocked","in_progress","completed","cancelled"}
RISKS={"low","medium","high"}
AUTH={"granted_local","pending_review","denied","not_granted"}
TASK_FIELDS={"id","revision","project","objective_key","title","action","risk","data_scope","authorization","priority","priority_ref","status","depends_on","limits","evidence","completion"}
def ident(x):return type(x) is str and ID.fullmatch(x) is not None
def digest(x):return type(x) is str and HEX.fullmatch(x) is not None
def valid_receipt(x):return type(x) is dict and set(x)=={"event","receipt"} and ident(x["event"]) and digest(x["receipt"])
def checked_limits(x):
    require(type(x) is dict and set(x)=={"cpu","ram_mb","seconds","gpu","network"},"Invalid task limits")
    require(type(x["cpu"]) is int and 1<=x["cpu"]<=16 and type(x["ram_mb"]) is int and 1<=x["ram_mb"]<=65536 and type(x["seconds"]) is int and 1<=x["seconds"]<=3600 and type(x["gpu"]) is bool and type(x["network"]) is bool,"Task limit bounds")
    return x
def checked_budget(x):
    require(type(x) is dict and set(x)=={"cpu","ram_mb","seconds","max_proposals"},"Invalid budget")
    require(type(x["cpu"]) is int and 1<=x["cpu"]<=4 and type(x["ram_mb"]) is int and 64<=x["ram_mb"]<=8192 and type(x["seconds"]) is int and 1<=x["seconds"]<=300 and type(x["max_proposals"]) is int and 1<=x["max_proposals"]<=3,"Budget bounds")
    return x
def validate_task(t):
    require(type(t) is dict and set(t)==TASK_FIELDS,"Typed task fields required")
    require(all(ident(t[k]) for k in ("id","project","objective_key")) and type(t["revision"]) is int and 1<=t["revision"]<=1000,"Task identity/revision")
    require(type(t["title"]) is str and 1<=len(t["title"])<=180,"Metadata title bounds")
    require(t["action"] in ACTIONS and t["risk"] in RISKS and t["data_scope"] in DATA and t["status"] in STATUS,"Invalid task enum")
    require(type(t["priority"]) is int and 0<=t["priority"]<=100,"User priority bounds")
    require(digest(t["priority_ref"]) if t["priority_ref"] is not None else t["priority"]==0,"Explicit priority provenance or default zero required")
    a=t["authorization"];require(type(a) is dict and set(a)=={"state","grant_ref","scope"} and a["state"] in AUTH,"Authorization contract")
    if a["state"]=="granted_local":require(digest(a["grant_ref"]) and a["scope"] in SAFE_ACTIONS,"Local operator authorization provenance and exact scope required")
    else:require(a["grant_ref"] is None and a["scope"] is None,"No grant for pending/denied")
    dep=t["depends_on"];require(type(dep) is list and len(dep)<=8 and all(ident(x) and x!=t["id"] for x in dep) and len(set(dep))==len(dep),"Dependency contract")
    checked_limits(t["limits"]);require(valid_receipt(t["evidence"]),"Verified receipt reference required")
    require(valid_receipt(t["completion"]) if t["status"]=="completed" else t["completion"] is None,"Completion receipt only for completed")
    return t
def work_key(t):return sha(canonical([t["project"],t["objective_key"],t["action"]]))
def pack(ordered,budget):
    """Multiple-choice knapsack: at most one task per work key; no learned weights.
    Maximize counts at each explicit user priority, highest first, then minimize seconds,
    then IDs. DP has <= (max_proposals+1)*(seconds+1) states.
    """
    groups={}
    for t in ordered:groups.setdefault(work_key(t),[]).append(t)
    # Lexicographic tuple of descending priorities is equivalent to priority-count vector
    # including length as tiebreak for trailing zeros.
    def rank(ts):
        return tuple(sorted((t["priority"] for t in ts),reverse=True))
    def ids(ts):return tuple(sorted(t["id"] for t in ts))
    def better(a,b):
        return b is None or rank(a)>rank(b) or rank(a)==rank(b) and ids(a)<ids(b)
    dp={(0,0):()}
    for group in groups.values():
        nxt=dict(dp)
        for (count,seconds),ts in dp.items():
            if count==budget["max_proposals"]:continue
            for t in group:
                newseconds=seconds+t["limits"]["seconds"]
                if newseconds>budget["seconds"]:continue
                k=(count+1,newseconds);choice=ts+(t,)
                if better(choice,nxt.get(k)):nxt[k]=choice
        dp=nxt
    best=();bestseconds=0
    for (_,seconds),ts in dp.items():
        if rank(ts)>rank(best) or rank(ts)==rank(best) and (seconds<bestseconds or seconds==bestseconds and ids(ts)<ids(best)):
            best=ts;bestseconds=seconds
    return best

def select(tasks,budget,verified,successful):
    """Pure selection; successful is the subset of verified receipts with state verified (not verified_failed)."""
    require(type(successful) is set and successful<=verified,"Successful evidence subset required")
    checked_budget(budget);require(type(tasks) is list and len(tasks)<=200,"Backlog limit")
    for t in tasks:validate_task(t)
    by={t["id"]:t for t in tasks};require(len(by)==len(tasks),"Duplicate task identity")
    def evidence_ok(t,field="evidence"):
        e=t["completion" if field=="successful_completion" else field];return e is not None and (t["project"],e["event"],e["receipt"]) in (successful if field=="successful_completion" else verified)
    reasons={t["id"]:[] for t in tasks};keys={}
    for t in tasks:keys.setdefault(work_key(t),[]).append(t)
    ineligible=set()
    for t in tasks:
        q=reasons[t["id"]];l=t["limits"];a=t["authorization"]
        if not evidence_ok(t):q.append("receipt_unverified_or_wrong_project")
        if t["status"]!="pending":q.append("status_"+t["status"])
        if t["status"]=="completed" and not evidence_ok(t,"completion"):q.append("completion_unverified")
        if t["action"] not in SAFE_ACTIONS:q.append("action_outside_local_allowlist")
        if t["risk"]!="low":q.append("risk_not_low")
        if t["data_scope"] not in SAFE_DATA:q.append("data_scope_not_authorized")
        if a["state"]!="granted_local" or a["scope"]!=t["action"]:q.append("no_exact_local_authorization")
        if l["gpu"] or l["network"]:q.append("gpu_or_network_forbidden")
        if any(l[k]>budget[k] for k in ("cpu","ram_mb","seconds")):q.append("resource_budget_exceeded")
        for dep in t["depends_on"]:
            d=by.get(dep)
            if not d or d["status"]!="completed" or not evidence_ok(d,"successful_completion"):q.append("dependency_not_completed:"+dep)
        for other in keys[work_key(t)]:
            if other["id"]==t["id"]:continue
            if other["status"]=="completed" and evidence_ok(other,"successful_completion"):q.append("already_completed:"+other["id"])
            if other["status"]=="in_progress":q.append("already_in_progress:"+other["id"])
        if q:ineligible.add(t["id"])
    # Priority is explicit user metadata, never overridden by learned weights.
    ordered=sorted((t for t in tasks if t["id"] not in ineligible),key=lambda t:(-t["priority"],t["priority_ref"] is None,t["id"]))
    chosen=pack(ordered,budget)
    ids={t["id"] for t in chosen};seen={work_key(t) for t in chosen}
    proposed=[]
    for t in ordered:
        if t["id"] not in ids:
            reasons[t["id"]].append("duplicate_proposal" if work_key(t) in seen else "not_in_optimal_priority_batch");continue
        proposed.append({"id":t["id"],"revision":t["revision"],"project":t["project"],"title":t["title"],"priority":t["priority"],"priority_ref":t["priority_ref"],"action":t["action"],"limits":t["limits"],"evidence":t["evidence"],"decision":"propose_only","reason":"priority-preserving optimal batch among admissible registered local tasks"})
    return {"status":"proposed" if proposed else "abstained","proposals":proposed,"excluded":[{"id":t["id"],"project":t["project"],"reasons":reasons[t["id"]]} for t in sorted(tasks,key=lambda x:x["id"]) if reasons[t["id"]]],"dispatch_executed":False,"commands_executed":False,"external_actions":False,"training":False,"human_approval":"not_inferred"}

class Triage:
    """Append-only candidate registry, one fixed client from the local R16 instance."""
    def __init__(self,memory):
        self.memory=memory;self.client=memory.client;self.path=memory.path.parent/"triage-r163.sqlite"
        with self.db() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS tasks(client TEXT NOT NULL,id TEXT NOT NULL,revision INTEGER NOT NULL,content TEXT NOT NULL,content_sha TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(client,id,revision));
CREATE TABLE IF NOT EXISTS decisions(client TEXT NOT NULL,request TEXT NOT NULL,input_sha TEXT NOT NULL,response TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(client,request));
''')
            for tab in ("tasks","decisions"):
                for op in ("UPDATE","DELETE"):c.execute(f"CREATE TRIGGER IF NOT EXISTS {tab}_{op.lower()} BEFORE {op} ON {tab} BEGIN SELECT RAISE(ABORT,'R16.3 immutable backlog ledger'); END")
    def db(self):return sqlite3.connect(self.path,timeout=10)
    def evidence_sets(self):
        with self.memory.db() as c:
            rows=c.execute("SELECT project,event,receipt,state FROM r16_evidence WHERE client=? AND state IN ('verified','verified_failed') AND receipt IS NOT NULL",(self.client,)).fetchall()
        # Preserve failed receipts as diagnostic evidence, never as completion proof.
        failed={tuple(row[:3]) for row in rows if row[3]=="verified_failed"}
        return {tuple(row[:3]) for row in rows}, {tuple(row[:3]) for row in rows if row[3]=="verified"}-failed
    def current(self,c):
        rows=c.execute("SELECT t.content,t.content_sha FROM tasks t JOIN (SELECT id,MAX(revision) AS r FROM tasks WHERE client=? GROUP BY id) n ON t.id=n.id AND t.revision=n.r WHERE t.client=? ORDER BY t.id",(self.client,self.client)).fetchall()
        require(all(sha(x)==h for x,h in rows),"Backlog content integrity")
        return [json.loads(x) for x,h in rows]
    def register(self,tasks,confirmed):
        require(confirmed is True and type(tasks) is list and 1<=len(tasks)<=20,"Explicit operator registration required")
        require(len({t.get("id") for t in tasks if type(t) is dict})==len(tasks),"Duplicate/malformed registration")
        verified,successful=self.evidence_sets()
        for t in tasks:
            validate_task(t);e=t["evidence"];require((t["project"],e["event"],e["receipt"]) in verified,"Evidence not verified in this client and project")
            if t["completion"]:
                e=t["completion"];require((t["project"],e["event"],e["receipt"]) in verified,"Completion receipt not verified in this client and project")
        inserted=0
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            old={t["id"]:t for t in self.current(c)}
            require(len(set(old)|{t["id"] for t in tasks})<=200,"Backlog capacity")
            for t in tasks:
                p=old.get(t["id"]);x=canonical(t)
                if p and t["revision"]==p["revision"]:
                    require(canonical(p)==x,"Conflicting task revision");continue
                if p:
                    require(t["revision"]==p["revision"]+1 and all(t[k]==p[k] for k in ("project","objective_key","action")),"Revision/identity conflict")
                    require(p["status"] not in ("completed","cancelled"),"Terminal task cannot reopen")
                else:require(t["revision"]==1,"First revision must be 1")
                c.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?)",(self.client,t["id"],t["revision"],x,sha(x),time.time()));inserted+=1
        return {"registered":inserted,"operator_reported_authorizations":True,"dispatch_executed":False}
    def status(self):
        with self.db() as c:
            tasks=self.current(c);n=c.execute("SELECT COUNT(*) FROM decisions WHERE client=?",(self.client,)).fetchone()[0]
        return {"client":self.client,"tasks":len(tasks),"decisions":n,"statuses":{k:sum(t["status"]==k for t in tasks) for k in sorted(STATUS)},"proposal_only":True}
    def prioritize(self,request,objective,budget,confirmed):
        require(confirmed is True and ident(request) and objective==OBJECTIVE,"Explicit bounded triage objective required")
        checked_budget(budget);verified,successful=self.evidence_sets()
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE");tasks=self.current(c);input_sha=sha(canonical([objective,budget,tasks,sorted(verified),sorted(successful)]))
            old=c.execute("SELECT input_sha,response FROM decisions WHERE client=? AND request=?",(self.client,request)).fetchone()
            if old:require(old[0]==input_sha,"Conflicting triage request/snapshot");return {**json.loads(old[1]),"idempotent":True}
            result=select(tasks,budget,verified,successful);result.update({"client":self.client,"request":request,"objective":objective,"snapshot_sha":sha(canonical([tasks,sorted(verified),sorted(successful)])),"budget":budget,"authorization_is_operator_reported":True,"priority_is_operator_reported":True,"source":"deterministic priority-preserving batch packing","model_calls":0,"weights_changed":False})
            c.execute("INSERT INTO decisions VALUES(?,?,?,?,?)",(self.client,request,input_sha,canonical(result),time.time()))
            return result