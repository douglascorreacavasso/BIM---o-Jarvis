"""Closed, read-only independent QA of explicitly supplied JSON/text evidence bundles."""
import json,base64,hashlib
from decimal import Decimal,ROUND_HALF_UP,InvalidOperation
from runtime import Refused,canonical,sha
def need(ok,msg):
    if not ok:raise Refused(msg)
def value_at(obj,path):
    need(isinstance(path,list) and 1<=len(path)<=8 and all((isinstance(x,str) and 1<=len(x)<=80 and x.replace("_","").replace("-","").isalnum()) or (type(x) is int and 0<=x<200) for x in path),"Invalid QA field path")
    for k in path:
        if type(k) is int:need(type(obj) is list and k<len(obj),"Missing QA index")
        else:need(type(obj) is dict and k in obj,"Missing QA field")
        obj=obj[k]
    return obj
def check_bundle(raw):
    need(type(raw) is bytes and len(raw)<=262144,"QA bundle exceeds limit")
    b=json.loads(raw);need(type(b) is dict and set(b)=={"schema","documents","checks"} and b["schema"]=="bim.technical-qa.bundle.v1","Invalid QA bundle")
    need(type(b["documents"]) is list and 1<=len(b["documents"])<=8 and type(b["checks"]) is list and 1<=len(b["checks"])<=40,"QA bounds")
    docs={};doc_hashes={};facts={};rows=[]
    for d in b["documents"]:
        need(type(d) is dict and set(d)=={"id","kind","sha256","git_blob","bytes_b64"} and isinstance(d["id"],str) and d["id"].replace("_","").isalnum() and len(d["id"])<=40 and d["id"] not in docs,"Invalid document metadata")
        need(isinstance(d["bytes_b64"],str) and len(d["bytes_b64"])<=200000,"Document too large")
        x=base64.b64decode(d["bytes_b64"],validate=True);need(sha(x)==d["sha256"],"Document hash mismatch")
        if d["kind"]=="json":
            need(d["git_blob"] is None,"JSON blob contract");obj=json.loads(x);need(type(obj) is dict,"Expected JSON object")
        elif d["kind"]=="git_text":
            actual=hashlib.sha1(("blob "+str(len(x))+"\0").encode()+x).hexdigest();need(actual==d["git_blob"],"Public Git blob mismatch");obj=x.decode("utf8")
        else:raise Refused("Unsupported QA document type")
        docs[d["id"]]=obj;doc_hashes[d["id"]]=d["sha256"]
    seen=set()
    for c in b["checks"]:
        need(type(c) is dict and isinstance(c.get("id"),str) and c["id"].replace("_","").isalnum() and len(c["id"])<=80 and c["id"] not in seen,"Invalid QA check identifier")
        seen.add(c["id"]);kind=c.get("kind");passed=False;actual=None
        if kind=="json_eq":
            need(set(c)=={"id","kind","doc","path","expected"} and c["doc"] in docs and type(c["expected"]) in (str,int,bool),"Invalid equality check")
            actual=value_at(docs[c["doc"]],c["path"]);passed=type(actual) is type(c["expected"]) and actual==c["expected"]
        elif kind=="list_count":
            need(set(c)=={"id","kind","doc","path","expected"} and c["doc"] in docs and type(c["expected"]) is int,"Invalid list count")
            v=value_at(docs[c["doc"]],c["path"]);need(type(v) is list,"Expected list");actual=len(v);passed=actual==c["expected"]
        elif kind=="text_contains":
            need(set(c)=={"id","kind","doc","text"} and c["doc"] in docs and isinstance(docs[c["doc"]],str) and isinstance(c["text"],str) and 1<=len(c["text"])<=350,"Invalid public text check")
            actual=c["text"] in docs[c["doc"]];passed=actual is True
        elif kind in ("json_text_contains","text_occurrences"):
            need(set(c)==({"id","kind","doc","path","text"} if kind=="json_text_contains" else {"id","kind","doc","path","text","expected"}) and c["doc"] in docs and isinstance(c["text"],str) and 1<=len(c["text"])<=350,"Invalid JSON text check")
            v=value_at(docs[c["doc"]],c["path"]);need(isinstance(v,str),"Expected text")
            if kind=="json_text_contains":actual=c["text"] in v;passed=actual is True
            else:need(type(c["expected"]) is int,"Invalid occurrence count");actual=v.count(c["text"]);passed=actual==c["expected"]
        elif kind=="bool_count":
            need(set(c)=={"id","kind","doc","expected"} and c["doc"] in docs and type(c["expected"]) is int and type(docs[c["doc"]]) is dict,"Invalid boolean count")
            x=docs[c["doc"]];flags={k:v for k,v in x.items() if type(v)is bool}
            actual=sum(flags.values());passed=actual==c["expected"]==len(flags) and x.get("errors")==x.get("blocked")==0
        elif kind=="multiply_divide":
            need(set(c)=={"id","kind","factors","divisor","decimals","expected"} and type(c["factors"]) is list and 1<=len(c["factors"])<=8 and type(c["decimals"]) is int and 0<=c["decimals"]<=6,"Invalid finite arithmetic")
            need(all(isinstance(x,str) and 1<=len(x)<=20 for x in [*c["factors"],c["divisor"],c["expected"]]),"Invalid numeric literal")
            try:
                vals=[Decimal(x) for x in c["factors"]];div=Decimal(c["divisor"]);want=Decimal(c["expected"])
                need(all(x.is_finite() and 0<=x<=Decimal("1000000000") for x in vals) and div.is_finite() and div>0 and div<=Decimal("1000000000") and want.is_finite(),"Arithmetic bound")
                n=Decimal(1)
                for v in vals:n*=v
                actual=(n/div).quantize(Decimal(1).scaleb(-c["decimals"]),rounding=ROUND_HALF_UP);passed=actual==want;actual=str(actual)
            except InvalidOperation as e:raise Refused("Invalid arithmetic") from e
        else:raise Refused("Unknown QA operation")
        need(type(actual) in (str,int,bool),"QA data not persistable")
        facts[c["id"]]=actual;rows.append({"id":c["id"],"kind":kind,"passed":bool(passed),"actual":actual})
    return {"derived":{"checks_total":len(rows),"checks_passed":sum(r["passed"] for r in rows),**facts},"rows":rows,"documents":doc_hashes,"scope":"Independent read-only parse/count/arithmetic; no model, no code execution, no project changes"}
