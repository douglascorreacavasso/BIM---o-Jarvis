"""Synthetic factual gate regression, no model or real project."""
import json,base64
from runtime import canonical,sha,Refused
from discussion_facts import cards_from_bundle,validate_answer
raw=canonical({"a":{"hits":12,"total":20},"b":{"hits":16,"total":20},"cases":[{"id":i} for i in range(14)],"train":False}).encode()
bundle=canonical({"schema":"bim.technical-qa.bundle.v1","documents":[{"id":"d","kind":"json","sha256":sha(raw),"git_blob":None,"bytes_b64":base64.b64encode(raw).decode()}],"checks":[]}).encode()
def sp(id,kind,label,path,den=None):return dict(id=id,doc="d",kind=kind,label=label,scope="synthetic",path=path,denominator_path=den)
specs=[sp("fa","percent","candidate coverage",["a","hits"],["a","total"]),sp("fb","percent","baseline coverage",["b","hits"],["b","total"]),sp("fc","count","case index",["cases"]),sp("fd","boolean","training eligibility",["train"])]
cards=cards_from_bundle(bundle,specs);checks=[]
def ck(n,v):assert v,n;checks.append(n)
def refuse(f):
    try:f();return False
    except Refused:return True
def response(answer,claims=None):return json.dumps({"answer":answer,"claims":claims if claims is not None else [{k:c[k] for k in ("id","value","unit","ratio")} for c in cards]})
claims=[{k:c[k] for k in ("id","value","unit","ratio")} for c in cards]
ck("exact ratio and scope",cards[0]["value"]=="60" and cards[0]["ratio"]=="12/20" and cards[1]["value"]=="80")
ck("case count vs weight eligibility",cards[2]["value"]=="14" and cards[3]["value"]=="false")
ck("exact claims only; prose unreviewed",validate_answer(response("Nao promover; indice nao implica treino."),cards,"stop")["status"]=="claims_verified_prose_unreviewed")
ck("unsupported prose 12 percent",validate_answer(response("A cobertura ficou em 12%."),cards,"stop")["status"]=="not_verified")
bad=[dict(x) for x in claims];bad[0]["value"]="12";ck("numerator as percent rejected",validate_answer(response("Cobertura menor.",bad),cards,"stop")["status"]=="not_verified")
bad=[dict(x) for x in claims];bad[0]["ratio"]="12/12";ck("wrong denominator rejected",validate_answer(response("Cobertura menor.",bad),cards,"stop")["status"]=="not_verified")
bad=[dict(x) for x in claims];bad[0]["unit"]="count";ck("wrong unit rejected",validate_answer(response("Cobertura menor.",bad),cards,"stop")["status"]=="not_verified")
bad=[dict(x) for x in claims];bad[-1]["value"]="true";ck("weight claim contradiction rejected",validate_answer(response("Treinado.",bad),cards,"stop")["status"]=="not_verified")
ck("truncated output rejected",validate_answer(response("Analise."),cards,"length")["status"]=="not_verified")
ck("unknown ID or missing facts rejected",validate_answer(response("Analise.",claims[:-1]+[{"id":"other","value":"0","unit":"count","ratio":""}]),cards,"stop")["status"]=="not_verified")
ck("raw non JSON rejected",validate_answer("A taxa geral e 5%",cards,"stop")["status"]=="not_verified")
ck("unseen invalid denom rejected",refuse(lambda:cards_from_bundle(bundle,[sp("fx","percent","invalid",["b","total"],["b","hits"])])))
ck("invented path rejected",refuse(lambda:cards_from_bundle(bundle,[sp("fx","count","invalid",["unknown"])])))
ck("no semantic overclaim",validate_answer(response("Interpretacao incerta."),cards,"stop")["prose_semantics_verified"] is False)
print("PASS",len(checks),checks)
