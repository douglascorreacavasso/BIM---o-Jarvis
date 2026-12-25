"""R16 optional closed loop of bounded technical evidence, no arbitrary execution or neural training."""
import json, sqlite3, pathlib, time, itertools, re, hashlib
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP
from runtime import canonical,sha,Refused
from manager_hub import require,ID,HEX
from experience_retrieval import RULES
from discussion_relations import verify_plan
R9_PIN="cba3bfc35ed7515222adc13145db38b39db70d13ff59c13498ac46409bd8c0e2"
GOALS={"audit","compare","transfer","gate","describe"}
RULE_TAGS={"compare":["ratio-denominator","scope-before-promotion","structured-not-prose"],"transfer":["metadata-not-weights","scope-before-promotion"],"gate":["scope-before-promotion","truncation-uncertainty"],"describe":["structured-not-prose"],"audit":list(RULES)}
def check_id(v):require(isinstance(v,str) and ID.fullmatch(v),"Invalid scope ID")
def ro(p):return sqlite3.connect(pathlib.Path(p).resolve().as_uri()+"?mode=ro",uri=True)
def chain(c):
    prev="0"*64
    for row in c.execute("SELECT event_id,correlation_id,kind,payload,ts,previous_sha,event_sha FROM ledger ORDER BY seq"):
        if row[5]!=prev or row[6]!=sha(canonical(list(row[:6]))):return False
        prev=row[6]
    return True
def receipt_ok(r,proof):
    if not isinstance(r,dict):return False
    if r.get("read_only") is not True or r.get("model_executed") is not False or r.get("commands_executed") is not False or r.get("imported_prior_ticket"):return False
    if r.get("evidence_sha")!=proof or r.get("api_events")!=["queued","running","completed"]:return False
    obj={k:v for k,v in r.items() if k not in ("receipt_sha","api_events","bridge_wall_s")}
    return sha(canonical(obj))==r.get("receipt_sha")
def derive_rules(r,state):
    """General rule IDs only; never ingest arbitrary text as instruction or semantic approval."""
    facts=r.get("facts",{}); names=set(facts)
    tech=r.get("technical_qa",{}).get("rows",[])
    flags={x.get("id"):x.get("actual") for x in tech if isinstance(x,dict) and x.get("passed") is True}
    combined={**facts,**flags};out=set()
    if state=="verified_failed" or r.get("verification_passed") is False or any(type(v) is bool and not v and ("pass" in k or "homolog" in k or "promot" in k) for k,v in combined.items()):out.add("scope-before-promotion")
    if any(k in combined for k in ("native_game_launches","native_runtime","speaker_identity_confirmed","speaker_separation_confirmed","source_rehashed","qa3146_radius_semantics_pass")):out.add("scope-before-promotion")
    if any(k in names for k in ("source_sha256","source_proof_sha256","source_zip_sha256","source_history_sha256")) or tech:out.add("structured-not-prose")
    if any(k in combined for k in ("learning","model_calls","source_rehashed","speaker_separation_confirmed","audio_retained","neural_weights_changed")):out.add("metadata-not-weights")
    if "catalog_file_count_corrected" in combined:out.add("structured-not-prose")
    return sorted(out)
class Memory:
    def __init__(self,path,client):
        check_id(client);self.path=pathlib.Path(path).resolve();self.client=client
        require(self.path.name=="experience-r16.sqlite","Dedicated memory file required")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.db() as c:
            c.executescript("""
CREATE TABLE IF NOT EXISTS r16_evidence(client TEXT, project TEXT,event TEXT, proof TEXT, receipt TEXT, state TEXT, source TEXT, created REAL, PRIMARY KEY(client,project,event,state), UNIQUE(client,project,proof,state));
CREATE TABLE IF NOT EXISTS r16_rules(client TEXT,rule TEXT,provenance TEXT,source_type TEXT,project TEXT,created REAL,PRIMARY KEY(client,rule,provenance));
CREATE TABLE IF NOT EXISTS r16_recipe(client TEXT,recipe TEXT,goal TEXT,shape TEXT,source TEXT,test_sha TEXT,created REAL,PRIMARY KEY(client,recipe));
CREATE TABLE IF NOT EXISTS r16_recipe_action(client TEXT,recipe TEXT,action TEXT,provenance TEXT,created REAL,PRIMARY KEY(client,recipe,action,provenance));
CREATE TABLE IF NOT EXISTS r16_decision(client TEXT,project TEXT,request TEXT,input_sha TEXT,result TEXT,created REAL,PRIMARY KEY(client,project,request));
CREATE TABLE IF NOT EXISTS r16_feedback(client TEXT,project TEXT,request TEXT,verdict TEXT,proof TEXT,created REAL,PRIMARY KEY(client,project,request,proof));
""")
            for t in ("r16_evidence","r16_rules","r16_recipe","r16_recipe_action","r16_decision","r16_feedback"):
                for action in ("UPDATE","DELETE"):
                    c.execute(f"CREATE TRIGGER IF NOT EXISTS {t}_{action.lower()} BEFORE {action} ON {t} BEGIN SELECT RAISE(ABORT,'R16 immutable ledger'); END")
    def db(self):return sqlite3.connect(self.path,timeout=20)
    def import_r9(self,path,expected,confirmed):
        require(confirmed is True and expected==R9_PIN and sha(pathlib.Path(path).read_bytes())==expected,"R9 reviewed index pin mismatch")
        with ro(path) as c:
            require(c.execute("PRAGMA quick_check").fetchone()[0]=="ok","R9 integrity")
            rows=c.execute("SELECT id,rule_id,review_sha,turn_id,verdict,reviewer FROM lessons").fetchall()
        n=0
        with self.db() as c:
            for lid,r,d,turn,verdict,reviewer in rows:
                require(r in RULES and HEX.fullmatch(d) and sha(canonical([r,d]))==lid and reviewer=="root_reviewer" and verdict in ("approved_scope","partial","rejected"),"Invalid historical provenance")
                n+=c.execute("INSERT OR IGNORE INTO r16_rules VALUES(?,?,?,?,?,?)",(self.client,r,d,"r9_reviewed_index",None,time.time())).rowcount
        return n
    def import_profile(self,path,expected,confirmed):
        require(confirmed is True and HEX.fullmatch(expected) and sha(pathlib.Path(path).read_bytes())==expected,"Explicit exact profile pin required")
        with ro(path) as c:
            require(c.execute("PRAGMA quick_check").fetchone()[0]=="ok" and chain(c),"Profile integrity/ledger invalid")
            rows=c.execute("SELECT id,project,proof_sha,state,result,ticket_id FROM manager_events").fetchall()
            tickets={x[0]:x[1:] for x in c.execute("SELECT id,event_id,receipt_sha,state FROM manager_tickets")}
        n=0
        for eid,project,proof,state,result,ticket in rows:
            if state not in ("verified","verified_failed","awaiting_authorized_revalidation"):continue
            rr=json.loads(result) if result else None
            if state in ("verified","verified_failed"):
                if not receipt_ok(rr,proof) or tickets.get(ticket)!=(eid,rr["receipt_sha"],"completed"):continue
                n+=self.record(project,eid,proof,state,rr,expected)
            elif result is None:
                n+=self.record(project,eid,proof,"blocked_no_receipt",None,expected)
        return n
    def record(self,project,event,proof,state,receipt,source):
        check_id(project);check_id(event);require(HEX.fullmatch(proof) and HEX.fullmatch(source),"Hash bounds")
        require(state in ("verified","verified_failed","blocked_no_receipt"),"Untrusted event state")
        require((receipt is None and state=="blocked_no_receipt") or (receipt_ok(receipt,proof) and state==("verified_failed" if receipt.get("verification_passed") is False else "verified")),"Receipt not native verified")
        rh=receipt["receipt_sha"] if receipt else None
        with self.db() as c:
            olds=c.execute("SELECT proof,receipt,state FROM r16_evidence WHERE client=? AND project=? AND event=?",(self.client,project,event)).fetchall()
            for old in olds:
                require(old[0]==proof,"Conflicting event")
                if old[2]==state:require(old[1]==rh,"Conflicting receipt");return 0
                require(old[2]=="blocked_no_receipt" and state in ("verified","verified_failed"),"Conflicting terminal state")
            n=c.execute("INSERT OR IGNORE INTO r16_evidence VALUES(?,?,?,?,?,?,?,?)",(self.client,project,event,proof,rh,state,source,time.time())).rowcount
            if n and receipt:
                for rule in derive_rules(receipt,state):c.execute("INSERT OR IGNORE INTO r16_rules VALUES(?,?,?,?,?,?)",(self.client,rule,rh,"verified_receipt_derived",project,time.time()))
        return n
    def sync_manager(self,store):
        """Reads only the live, already authorized manager ledger, no source path scanning."""
        with store.db() as c:
            rows=c.execute("SELECT id,project,proof_sha,state,result,ticket_id FROM manager_events WHERE state IN ('verified','verified_failed','awaiting_authorized_revalidation')").fetchall()
            tickets={x[0]:x[1:] for x in c.execute("SELECT id,event_id,receipt_sha,state FROM manager_tickets")}
        n=0
        for eid,project,proof,state,result,ticket in rows:
            rr=json.loads(result) if result else None
            if rr and receipt_ok(rr,proof) and tickets.get(ticket)==(eid,rr["receipt_sha"],"completed"):
                n+=self.record(project,eid,proof,state,rr,sha(canonical([eid,proof,rr["receipt_sha"]])))
            elif state=="awaiting_authorized_revalidation" and not rr:
                n+=self.record(project,eid,proof,"blocked_no_receipt",None,sha(canonical([eid,proof,state])))
        return n
    def rules(self,goal):
        with self.db() as c:
            rows=c.execute("SELECT rule,provenance,source_type FROM r16_rules WHERE client=? ORDER BY rule,provenance",(self.client,)).fetchall()
        out={}
        for rule,proof,typ in rows:
            if rule in RULE_TAGS[goal]:out.setdefault(rule,[]).append({"hash":proof,"type":typ})
        return out
    def active_recipes(self,goal,shape):
        with self.db() as c:
            rows=c.execute("SELECT recipe,source,test_sha FROM r16_recipe WHERE client=? AND goal=? AND shape=? ORDER BY recipe",(self.client,goal,shape)).fetchall()
            return [r for r in rows if c.execute("SELECT action FROM r16_recipe_action WHERE client=? AND recipe=? ORDER BY rowid DESC LIMIT 1",(self.client,r[0])).fetchone()==("activate",)]
    def disabled_recipes(self,goal,shape):
        with self.db() as c:
            rows=c.execute("SELECT recipe FROM r16_recipe WHERE client=? AND goal=? AND shape=?",(self.client,goal,shape)).fetchall()
            return {r[0] for r in rows if c.execute("SELECT action FROM r16_recipe_action WHERE client=? AND recipe=? ORDER BY rowid DESC LIMIT 1",(self.client,r[0])).fetchone()==("rollback",)}
    def stats(self,project=None):
        if project is not None:check_id(project)
        with self.db() as c:
            q=" WHERE client=?"+(" AND project=?" if project else "");args=(self.client,project) if project else (self.client,)
            count=lambda t:c.execute("SELECT COUNT(*) FROM "+t+q,args).fetchone()[0]
            return {"client":self.client,"project":project,"evidence":count("r16_evidence"),"states":dict(c.execute("SELECT state,COUNT(*) FROM r16_evidence"+q+" GROUP BY state",args)),"decisions":count("r16_decision"),"feedback":count("r16_feedback"),"rule_provenances":c.execute("SELECT COUNT(*) FROM r16_rules WHERE client=?",(self.client,)).fetchone()[0],"recipes":c.execute("SELECT COUNT(*) FROM r16_recipe WHERE client=?",(self.client,)).fetchone()[0],"weights_changed":False,"model_calls":0,"scope":"technical evidence, no product/human approval by verification"}
    def feedback(self,project,request,verdict,confirmed):
        check_id(project);check_id(request);require(confirmed is True and verdict in ("approved_scope","rejected","blocked"),"Explicit scoped human review required")
        with self.db() as c:
            d=c.execute("SELECT input_sha,result FROM r16_decision WHERE client=? AND project=? AND request=?",(self.client,project,request)).fetchone()
            require(d,"Decision not found");proof=sha(canonical([project,request,d[0],d[1],verdict]))
            c.execute("INSERT OR IGNORE INTO r16_feedback VALUES(?,?,?,?,?,?)",(self.client,project,request,verdict,proof,time.time()))
        return {"reviewer_reported":"operator","verdict":verdict,"proof":proof,"weights_changed":False}
    def rollback(self,recipe,confirmed):
        require(confirmed is True and HEX.fullmatch(recipe),"Explicit rollback required")
        with self.db() as c:
            require(c.execute("SELECT 1 FROM r16_recipe WHERE client=? AND recipe=?",(self.client,recipe)).fetchone(),"Unknown recipe")
            c.execute("INSERT OR IGNORE INTO r16_recipe_action VALUES(?,?,?,?,?)",(self.client,recipe,"rollback",sha(canonical([recipe,"rollback"])),time.time()))
        return {"recipe":recipe,"state":"disabled","source_changed":False}

