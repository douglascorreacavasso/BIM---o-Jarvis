"""R13 mesa runtime, authored routines; hierarchy metadata is never executable."""
import sqlite3,pathlib,json,math,time
from runtime import canonical,sha,Refused
from manager_hub import require
from shared_atom_library import VARIANTS
GERAL=("seguranca","cooperacao","laboratorio","cap","rlu","comparacao","decisao","razao","regras","memoria","numeros","calculo","recuperacao","documento","definicao","fatos","superior","professor")
KIT=("forja","laboratorio","validador","raciocinador","socratico","gerente","iip","iirm","tst","bib","anf","trilha")
ROUTINES={"arithmetic":"calculo","numeric_compare":"comparacao","conditional":"decisao","sequence":"razao","metacognition":"laboratorio","level_audit":"regras"}
def int_ok(x):return type(x) is int and -1000000<=x<=1000000
def bool_ok(x):return type(x) is bool
def eval_routine(f,p):
    require(type(p) is dict,"Typed input object")
    if f=="arithmetic":
        require(set(p)=={"a","b","op"} and int_ok(p["a"]) and int_ok(p["b"]) and p["op"] in ("add","sub","mul"),"Arithmetic boundary")
        return {"add":lambda:p["a"]+p["b"],"sub":lambda:p["a"]-p["b"],"mul":lambda:p["a"]*p["b"]}[p["op"]]()
    if f=="numeric_compare":
        require(set(p)=={"a","b"} and int_ok(p["a"]) and int_ok(p["b"]),"Compare boundary")
        return (p["a"]>p["b"])-(p["a"]<p["b"])
    if f=="conditional":
        require(set(p)=={"condition","yes","no"} and bool_ok(p["condition"]) and int_ok(p["yes"]) and int_ok(p["no"]),"Conditional boundary")
        return p["yes"] if p["condition"] else p["no"]
    if f=="sequence":
        require(set(p)=={"values"} and type(p["values"]) is list and 1<=len(p["values"])<=32 and all(int_ok(x) for x in p["values"]),"Sequence boundary")
        return sorted(p["values"])
    if f=="metacognition":
        require(set(p)=={"observed","required"} and type(p["observed"]) is list and type(p["required"]) is list and 1<=len(p["observed"])<=32 and len(p["required"])==len(p["observed"]) and all(bool_ok(z) for z in p["observed"]+p["required"]),"Meta boundary")
        return all(not y or x for x,y in zip(p["observed"],p["required"]))
    if f=="level_audit":
        require(set(p)=={"level","minimum","signed"} and int_ok(p["level"]) and int_ok(p["minimum"]) and 1<=p["level"]<=10 and 1<=p["minimum"]<=10 and bool_ok(p["signed"]),"Level boundary")
        return p["signed"] and p["level"]>=p["minimum"]
    raise Refused("Routine not installed")
def verify(f,p,out):
    # Independent checks, not a duplicate invocation of eval_routine.
    if f=="arithmetic":
        a,b=p["a"],p["b"]
        if p["op"]=="add":return out-a==b
        if p["op"]=="sub":return out+b==a
        return out==0 if a==0 else out%a==0 and out//a==b
    if f=="numeric_compare":return out in (-1,0,1) and ((out==0 and p["a"]==p["b"]) or (out==1 and p["a"]>p["b"]) or (out==-1 and p["a"]<p["b"]))
    if f=="conditional":return (p["condition"] and out==p["yes"]) or (not p["condition"] and out==p["no"])
    if f=="sequence":
        from collections import Counter
        return Counter(out)==Counter(p["values"]) and all(a<=b for a,b in zip(out,out[1:]))
    if f=="metacognition":return out==(not(set(i for i,x in enumerate(p["required"]) if x)-set(i for i,x in enumerate(p["observed"]) if x)))
    if f=="level_audit":return out==bool(p["signed"] and p["level"] in range(p["minimum"],11))
    return False
def template_ref(routines):
    return sha(canonical({"geral":GERAL,"kit":KIT,"routines":routines,"version":1}))
class Mesa:
    def __init__(self,path,variant,template_sha,resume=False,registry=None):
        require(variant in VARIANTS,"Role scope")
        p=pathlib.Path(path);require(p.exists()==resume,"Explicit new/reopen")
        self.db=sqlite3.connect(p);self.role=variant;self.template_sha=template_sha;self.registry=registry
        if not resume:
            self.db.executescript("CREATE TABLE scope(role TEXT PRIMARY KEY,template_sha TEXT);CREATE TABLE history(id TEXT PRIMARY KEY,digest TEXT,receipt TEXT);CREATE TABLE cache(key TEXT PRIMARY KEY,receipt TEXT);CREATE TABLE needs(id TEXT PRIMARY KEY,reason TEXT,request_sha TEXT,status TEXT);")
            with self.db:self.db.execute("INSERT INTO scope VALUES(?,?)",(variant,template_sha))
        if self.db.execute("SELECT * FROM scope").fetchone()!=(variant,template_sha):self.db.close();raise Refused("Role/template mismatch")
    def close(self):self.db.close()
    def _need(self,id,f,digest,why):
        with self.db:self.db.execute("INSERT OR IGNORE INTO needs VALUES(?,?,?,'candidate_review_required')",(id,why,digest))
        return {"state":"abstain","reason":why,"need_id":id,"factory_calls":0,"result":None,"trace":["anf","forja_need_queue"],"routine":f}
    def run(self,t,cache=True):
        require(type(t) is dict and set(t)=={"id","routine","input","depends","authorized"} and type(t["id"]) is str and 1<=len(t["id"])<=96 and type(t["routine"]) is str and type(t["depends"]) is list and all(type(x) is str for x in t["depends"]) and type(t["authorized"]) is bool,"Task shape")
        digest=sha(canonical(t));old=self.db.execute("SELECT digest,receipt FROM history WHERE id=?",(t["id"],)).fetchone()
        if old:
            require(old[0]==digest,"ID conflict");saved=json.loads(old[1]);require(saved["receipt_sha"]==sha(canonical({k:v for k,v in saved.items() if k!="receipt_sha"})),"Stored receipt invalid");return saved
        f=t["routine"];p=t["input"];key=sha(canonical([self.template_sha,f,p]))
        if not t["authorized"]:r={"state":"blocked","reason":"consent","result":None,"trace":["seguranca"],"routine":f,"factory_calls":0}
        elif f not in ROUTINES:r=self._need(t["id"],f,digest,"unsupported")
        else:
            try:
                old=self.db.execute("SELECT receipt FROM cache WHERE key=?",(key,)).fetchone() if cache else None
                if old:
                    prev=json.loads(old[0]);require(prev["receipt_sha"]==sha(canonical({k:v for k,v in prev.items() if k!="receipt_sha"})) and prev["role"]==self.role and prev["template_sha"]==self.template_sha and prev["state"]=="verified" and verify(f,p,prev["result"]),"Invalid cached proof");r={"state":"verified","reason":"cache_verified","result":prev["result"],"trace":["memoria","validador"],"routine":f,"factory_calls":0,"cache_proof":prev["receipt_sha"]}
                else:
                    out=eval_routine(f,p);require(verify(f,p,out),"Independent output check")
                    r={"state":"verified","reason":"routine_verified","result":out,"trace":["interpret",f,"verify","present"],"routine":f,"factory_calls":0}
            except (Refused,TypeError,ValueError,KeyError):r={"state":"blocked","reason":"invalid_or_failed_oracle","result":None,"trace":["seguranca","validador"],"routine":f,"factory_calls":0}
        if self.registry is not None and f in ROUTINES:r["desk_reference"]=self.registry.route(f)["reference_digest"]
        r.update({"role":self.role,"task_id":t["id"],"task_sha":digest,"template_sha":self.template_sha,"external_actions":False,"promoted":False});r["receipt_sha"]=sha(canonical(r))
        with self.db:
            self.db.execute("INSERT INTO history VALUES(?,?,?)",(t["id"],digest,canonical(r)))
            if r["state"]=="verified" and r["reason"]=="routine_verified":self.db.execute("INSERT OR IGNORE INTO cache VALUES(?,?)",(key,canonical(r)))
        return r
def schedule(mesa,tasks,structured):
    pending={t["id"]:t for t in tasks};require(len(pending)==len(tasks)<=64 and all(set(t["depends"])<=set(pending) and t["id"] not in t["depends"] for t in tasks),"Task dependency boundary")
    state={};out=[];blocked=0
    while pending:
        ordered=sorted(pending.values(),key=lambda t:(GERAL.index(ROUTINES.get(t["routine"],"superior")),t["id"]))
        ready=[t for t in ordered if set(t["depends"])<=set(state)] if structured else ordered
        if not ready:
            blocked+=len(pending);break
        t=ready[0];pending.pop(t["id"])
        if any(state.get(x)!="verified" for x in t["depends"]):
            blocked+=1;state[t["id"]]="blocked";out.append({"task_id":t["id"],"state":"blocked","reason":"dependency_not_verified","factory_calls":0});continue
        r=mesa.run(t,cache=structured);state[t["id"]]=r["state"];out.append(r)
    return {"receipts":out,"order_blocked":blocked,"pending":list(pending),"factory_calls":sum(x["factory_calls"] for x in out)}
