"""R10 pure bridge contract regression, no factory invocation or existing data."""
from runtime import canonical,sha,Refused
from cognitive_bridge import validate_payloads,CognitiveBridge
import copy
checks=[]
def ck(n,v):assert v,n;checks.append(n)
def rejected(f):
    try:f();return False
    except (Refused,ValueError,TypeError,KeyError):return True
def task(kind,payload):return {"steps":[{"kind":kind,"payload":payload}]}
rule=task("rule_check",{"observations":{"sample_ready":True,"limit_ok":False,"error":None}})
validate_payloads(rule);ck("symbolic tri-state rule allowed",True)
ck("rule arbitrary field refused",rejected(lambda:validate_payloads(task("rule_check",{"observations":{"sample_ready":True,"limit_ok":True,"error":False,"shell":"no"}}))))
rows=[[i,-2*i+7] for i in range(12)];validate_payloads(task("numeric_formula",{"samples":rows}));ck("numeric fixture allowed",True)
ck("duplicate samples refused",rejected(lambda:validate_payloads(task("numeric_formula",{"samples":rows[:-1]+[rows[0]]}))))
ck("nonfinite refused",rejected(lambda:validate_payloads(task("numeric_formula",{"samples":rows[:-1]+[[20,float("inf")]]}))))
ck("unknown specialist refused",rejected(lambda:validate_payloads(task("execute",{"script":"ignored"}))))
review={"schema":"receitas.aprendiz.observado/1","origem":"artificial","fatos":["ready","done"],"treino":[{"id":"t0","acao":"mark","antes":{"ready":True,"done":False},"sucesso":True,"depois":{"ready":True,"done":True}}],"validacao":[{"id":"v0","acao":"mark","antes":{"ready":False,"done":False},"sucesso":False,"depois":None}],"atual":{"ready":True,"done":False},"objetivo":["done"]}
validate_payloads(task("procedure_review",{"fixture":review}));ck("symbolic recipe allowed",True)
bad=copy.deepcopy(review);bad["treino"][0]["acao"]="arbitrary/path";ck("path in action refused",rejected(lambda:validate_payloads(task("procedure_review",{"fixture":bad}))))
bad=copy.deepcopy(review);bad["origem"]="real";ck("real recipe not masqueraded",rejected(lambda:validate_payloads(task("procedure_review",{"fixture":bad}))))
bridge=object.__new__(CognitiveBridge);contribution={"status":"abstain","model_tokens":0,"external_actions":False,"promoted":False};contribution["proof_sha"]=sha(canonical(contribution))
r={"schema":"bim.cognitive.receipt/1","task_sha":"a"*64,"model_tokens":0,"external_actions":False,"promoted":False,"native_invocations":1,"contributions":[contribution],"state":"partial_or_abstain"};r["receipt_sha"]=sha(canonical(r))
bridge.verify_receipt(r,"a"*64);ck("partial receipt verified only partial",True)
bad={**r,"state":"candidate_review_only"};bad["receipt_sha"]=sha(canonical({k:v for k,v in bad.items() if k!="receipt_sha"}));ck("partial cannot claim full candidate",rejected(lambda:bridge.verify_receipt(bad,"a"*64)))
bad={**r,"promoted":True};bad["receipt_sha"]=sha(canonical({k:v for k,v in bad.items() if k!="receipt_sha"}));ck("promotion rejected even with new hash",rejected(lambda:bridge.verify_receipt(bad,"a"*64)))
ck("tamper digest rejected",rejected(lambda:bridge.verify_receipt(r,"b"*64)))
print("PASS",len(checks),checks)
