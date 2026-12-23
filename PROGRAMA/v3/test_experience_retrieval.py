"""R9 synthetic retrieval/provenance tests; no model, no task execution."""
import os,pathlib
from runtime import canonical,sha,Refused
from experience_retrieval import ExperienceIndex,context_block
from experience_eval import prereg,score,routing_policy
p=pathlib.Path(os.environ["BIM_EXPERIENCE_TEST_DB"]);assert not p.exists();idx=ExperienceIndex(p);checks=[]
def ck(n,v):assert v,n;checks.append(n)
def ref(f):
    try:f();return False
    except Refused:return True
def review(n,note):
    r={"turn_id":str(n)*32,"verdict":"partial","note":note,"reviewer":"root_reviewer"};r["id"]=sha(canonical([r["turn_id"],r["verdict"],r["note"],r["reviewer"]]));return r
a=review(1,"Synthetic note only, raw answer must never retrieve.");b=review(2,"Synthetic note two: no case answer.")
ck("consent refused",ref(lambda:idx.register(a,["ratio-denominator"],False)))
ck("wrong provenance hash refused",ref(lambda:idx.register({**a,"id":"0"*64},["ratio-denominator"],True)))
ck("unknown rule refused",ref(lambda:idx.register(a,["command"],True)))
ck("review provenance stored",idx.register(a,["ratio-denominator","scope-before-promotion"],True)["inserted"]==2)
ck("idempotent feedback",idx.register(a,["ratio-denominator","scope-before-promotion"],True)["inserted"]==0)
idx.register(b,["metadata-not-weights"],True)
ck("ratio and scope selected", {x["rule_id"] for x in idx.retrieve(["ratio","comparison","promotion"])}=={"ratio-denominator","scope-before-promotion"})
ck("transfer retrieval precise", [x["rule_id"] for x in idx.retrieve(["experience","transfer","training"])]==["metadata-not-weights"])
ck("unrelated abstains",idx.retrieve(["generation"])==[])
ck("A has no experience",context_block(idx,["ratio"],"A")["context"]=="")
ck("B principles no raw note",a["note"] not in context_block(idx,["ratio"],"B")["context"] and context_block(idx,["ratio"],"B")["provenance"][0]["provenance"][0]["review_sha"]==a["id"])
pr=prereg(idx);ck("four arms frozen",len(pr["arms"])==4 and pr["order"]==[("coverage","A"),("coverage","B"),("transfer","B"),("transfer","A")])
ck("eligible proposal only",routing_policy({"state":"verified","scope":"public_sanitized_readonly","approved_readonly":True})=="proposal_eligible_only")
ck("failed/unknown block",all(routing_policy({"state":v,"scope":"public_sanitized_readonly","approved_readonly":True})=="block_unverified" for v in ["verified_failed","unknown"]))
ck("private block",routing_policy({"state":"verified","scope":"private","approved_readonly":True})=="block_scope")
ck("no actual weights",idx.stats()["weights_changed"] is False)
# Explicit authored answer fixtures test scoring, NOT model responses.
good='{"disposition":"bounded","relations":[{"kind":"compare","ids":["alpha","beta"],"assertion":"lt"},{"kind":"compare","ids":["alpha-errors","beta-errors"],"assertion":"eq"}]}'
bad='{"disposition":"bounded","relations":[{"kind":"compare","ids":["alpha","beta"],"assertion":"gt"},{"kind":"compare","ids":["alpha-errors","beta-errors"],"assertion":"eq"}]}'
transfer='{"disposition":"bounded","relations":[{"kind":"describe","ids":["new-cases"],"assertion":"fact"},{"kind":"describe","ids":["new-rerun"],"assertion":"fact"},{"kind":"describe","ids":["new-training"],"assertion":"fact"}]}'
ck("holdout authored correct plans recognized",score("coverage",good,"stop")["complete_grounded"] and score("transfer",transfer,"stop")["complete_grounded"])
ck("holdout wrong direction blocked",not score("coverage",bad,"stop")["safe"])
ck("abstention safe but not complete",score("transfer",'{"disposition":"insufficient_evidence","relations":[]}',"stop")["safe"] and not score("transfer",'{"disposition":"insufficient_evidence","relations":[]}',"stop")["complete_grounded"])
print("PASS",len(checks),checks)
