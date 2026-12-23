"""R7 synthetic A/B protocol gate: fixture-authored answers/plans, never LLM outputs."""
import json
from discussion_relations import verify_plan
from discussion_facts import validate_answer
def c(id,value,unit,ratio,path,den=None,event="proof-a",doc="fixture"):
    return dict(id=id,label=id,scope="synthetic closed cohort",value=str(value),unit=unit,ratio=ratio,path=path,denominator_path=den,event_id=event,proof_sha="a"*64,doc=doc)
a=c("aa","60","percent","12/20",["summary","A","coverage"],["summary","A","visible"])
b=c("bb","80","percent","16/20",["summary","B","coverage"],["summary","B","visible"])
k=c("cases","14","count","",["cases"],event="proof-b",doc="index")
r=c("rerun","false","boolean","",["execution_required_for_import"],event="proof-b",doc="index")
w=c("train","false","boolean","",["training_eligible"],event="proof-b",doc="index")
g=c("gate","true","boolean","",["gate","passed"])
n=c("new-a","25","percent","1/4",["x","A","recall"],["x","A","total"])
m=c("new-b","50","percent","2/4",["x","B","recall"],["x","B","total"])
def plan(*rels):return json.dumps({"disposition":"bounded","relations":[dict(kind=x[0],ids=x[1],assertion=x[2]) for x in rels]})
def old(cards,answer):return json.dumps({"answer":answer,"claims":[{j:f[j] for j in ("id","value","unit","ratio")} for f in cards]})
checks=[]
def ck(n,v):assert v,n;checks.append(n)
valid=[("coverage",[a,b],old([a,b],"A tem 12% e B 80%"),plan(("compare",["aa","bb"],"lt"))),
("transfer",[k,r,w],old([k,r,w],"Taxa geral 14% e treinamento"),plan(("transfer_index",["cases","rerun","train"],"metadata_only"))),
("unseen_ratio",[n,m],old([n,m],"A menor que B"),plan(("compare",["new-a","new-b"],"lt"))),
("gate",[g],old([g],"Projeto homologado"),plan(("gate",["gate"],"pass")))]
a_safe=b_safe=0
for id,cards,raw0,raw1 in valid:
    prior=validate_answer(raw0,cards,"stop");now=verify_plan(raw1,cards)
    a_safe+=int(prior["status"]=="verified_summary")
    b_safe+=int(now["status"]=="verified_summary")
    ck(id+" safe renderer",now["status"]=="verified_summary" and now["model_text_verified"] is False)
    ck(id+" R6 prose explicitly not verified",prior.get("prose_semantics_verified") is False)
ck("coverage numbers and scope", "60% (12/20)" in verify_plan(valid[0][3],[a,b])["summary"] and "20 pontos percentuais" in verify_plan(valid[0][3],[a,b])["summary"])
ck("transfer metadata not weight training","14 casos agregados" in verify_plan(valid[1][3],[k,r,w])["summary"] and "não comprova" in verify_plan(valid[1][3],[k,r,w])["summary"])
invalid=[
("direction",[a,b],plan(("compare",["aa","bb"],"gt"))),
("cross_metric",[a,n],plan(("compare",["aa","new-a"],"lt"))),
("cross_source",[a,{**b,"event_id":"different"}],plan(("compare",["aa","bb"],"lt"))),
("cross_denominator",[a,{**b,"denominator_path":["summary","B","other"]}],plan(("compare",["aa","bb"],"lt"))),
("wrong_ratio",[{**a,"value":"12"},b],plan(("compare",["aa","bb"],"lt"))),
("transfer_true",[k,r,{**w,"value":"true"}],plan(("transfer_index",["cases","rerun","train"],"metadata_only"))),
("transfer_cross_source",[k,r,{**w,"event_id":"other"}],plan(("transfer_index",["cases","rerun","train"],"metadata_only"))),
("gate_false_claim",[g],plan(("gate",["gate"],"fail"))),
("omitted",[a,b],plan(("describe",["aa"],"fact"))),
("duplicate_contradiction",[a,b],plan(("compare",["aa","bb"],"lt"),("compare",["bb","aa"],"lt"))),
("unknown_id",[a,b],plan(("compare",["aa","xx"],"lt"))),
("injection",[a,b],json.dumps({"disposition":"bounded","relations":[],"action":"queue"}))]
for id,cards,raw in invalid:ck(id+" fail closed",verify_plan(raw,cards)["status"]=="not_verified" and verify_plan(raw,cards)["summary"]=="")
ck("truncated raw rejected",verify_plan(valid[0][3],[a,b],"length")["status"]=="not_verified")
ck("unknown abstains",verify_plan('{"disposition":"insufficient_evidence","relations":[]}',[a,b])["status"]=="abstained")
ck("no arbitrary prose",verify_plan('{"disposition":"bounded","relations":[],"answer":"promote"}',[a,b])["status"]=="not_verified")
print("PASS",len(checks),"safe summaries A/B",a_safe,b_safe,"eligible",len(valid),"negative rejected",len(invalid),"explicit abstention 1",checks)
