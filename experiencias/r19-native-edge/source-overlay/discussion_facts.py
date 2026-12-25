"""Conservative claim gate. Verified fact cards are derived from exact reattached receipts; no jobs."""
import json,base64,re,hashlib
from decimal import Decimal,ROUND_HALF_UP
from runtime import canonical,sha,Refused
from technical_qa import value_at
from manager_hub import require,ID,HEX
def scalar(v):
    require(type(v) in (int,str,bool) and len(str(v))<=160,"Unsupported fact value")
    return str(v).lower() if type(v) is bool else str(v)
def cards_from_bundle(raw,specs):
    require(type(raw) is bytes and len(raw)<=262144 and type(specs) is list and 1<=len(specs)<=12,"Invalid fact attachment")
    b=json.loads(raw);require(b.get("schema")=="bim.technical-qa.bundle.v1","Typed facts require exact technical QA bundle")
    docs={}
    for d in b["documents"]:
        x=base64.b64decode(d["bytes_b64"],validate=True);require(sha(x)==d["sha256"],"Document hash mismatch")
        if d["kind"]=="json":docs[d["id"]]=json.loads(x)
        elif d["kind"]=="git_text":
            require(hashlib.sha1(("blob "+str(len(x))+"\0").encode()+x).hexdigest()==d["git_blob"],"Git blob mismatch")
    out=[];seen=set()
    for s in specs:
        require(type(s) is dict and set(s)=={"id","doc","kind","label","scope","path","denominator_path"} and isinstance(s["id"],str) and ID.fullmatch(s["id"]) and s["id"] not in seen and s["doc"] in docs,"Invalid fact specification")
        require(all(isinstance(s[k],str) and 1<=len(s[k])<=120 for k in ("label","scope")),"Invalid operator label/scope")
        seen.add(s["id"]);v=value_at(docs[s["doc"]],s["path"]);kind=s["kind"]
        if kind=="percent":
            den=value_at(docs[s["doc"]],s["denominator_path"]);require(type(v) is int and type(den) is int and 0<=v<=den and den>0,"Invalid percent denominator")
            val=str((Decimal(v)*100/Decimal(den)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP).normalize());unit="percent";ratio=str(v)+"/"+str(den)
        elif kind=="count":
            require(s["denominator_path"] is None and (type(v) is int and v>=0 or type(v) is list),"Invalid count")
            val=str(len(v) if type(v) is list else v);unit="count";ratio=""
        elif kind=="boolean":
            require(s["denominator_path"] is None and type(v) is bool,"Invalid boolean");val=scalar(v);unit="boolean";ratio=""
        else:raise Refused("Unsupported fact type")
        # Normalize Decimal scientific notation for user-facing verified values.
        if kind=="percent":val=format(Decimal(val),"f")
        out.append({"id":s["id"],"label":s["label"],"scope":s["scope"],"value":val,"unit":unit,"ratio":ratio,"doc":s["doc"],"path":s["path"],"denominator_path":s["denominator_path"],"scope_label_is_operator_annotation":True})
        if kind=="percent":
            # Support is derived only from the exact hashed JSON source, never labels/specs.
            parent=value_at(docs[s["doc"]],s["path"][:-1]) if len(s["path"])>1 else docs[s["doc"]]
            support=parent.get("comparison_support") if type(parent) is dict else None
            if (type(support) is dict and set(support)=={"cohort_sha256","protocol_sha256","metric_id","sample_count"}
                and all(type(support[k]) is str and HEX.fullmatch(support[k]) for k in ("cohort_sha256","protocol_sha256"))
                and type(support["metric_id"]) is str and ID.fullmatch(support["metric_id"])
                and type(support["sample_count"]) is int and support["sample_count"]==den
                and s["denominator_path"][:-1]==s["path"][:-1]):
                out[-1]["comparison_support"]={**support,"provenance":"exact_hashed_document_declaration"}
    return out
FORMAT={"type":"object","properties":{"answer":{"type":"string"},"claims":{"type":"array","items":{"type":"object","properties":{"id":{"type":"string"},"value":{"type":"string"},"unit":{"type":"string"},"ratio":{"type":"string"}},"required":["id","value","unit","ratio"],"additionalProperties":False}}},"required":["answer","claims"],"additionalProperties":False}
def validate_answer(raw,cards,done_reason):
    """No semantic guarantee for free text: only exact structured claims can pass."""
    issues=[]
    if done_reason=="length":issues.append("TRUNCADA")
    try:r=json.loads(raw)
    except (ValueError,TypeError):return {"status":"not_verified","issues":issues+["JSON estruturado invalido"],"claims":[],"answer":""}
    if type(r) is not dict or set(r)!={"answer","claims"} or not isinstance(r["answer"],str) or not 1<=len(r["answer"])<=600 or type(r["claims"]) is not list or len(r["claims"])>12:return {"status":"not_verified","issues":issues+["Formato fora do contrato"],"claims":[],"answer":""}
    expected={c["id"]:c for c in cards};matched=[];seen=set()
    for c in r["claims"]:
        if type(c) is not dict or set(c)!={"id","value","unit","ratio"} or not all(isinstance(v,str) for v in c.values()) or c["id"] not in expected or c["id"] in seen:issues.append("Claim desconhecida/duplicada");continue
        seen.add(c["id"]);e=expected[c["id"]]
        if any(c[k]!=e[k] for k in ("value","unit","ratio")):issues.append("Valor, unidade ou denominador diverge: "+c["id"]);continue
        matched.append(e)
    if seen!=set(expected):issues.append("Fatos selecionados omitidos")
    # Numeric assertions must be represented only by bound structured claims, not prose.
    stripped=re.sub(r"\[(?:[A-Za-z][A-Za-z0-9_-]*)\]","",r["answer"])
    stripped=re.sub(r"\bR\d+[A-Za-z]?\b","",stripped,flags=re.I)
    if re.search(r"(?<!\w)\d+(?:[.,]\d+)?(?:\s*%|\s*/\s*\d+|\b)",stripped):issues.append("Numero livre nao vinculado; apresente apenas claims")
    # No verified semantics for prose. It remains an interpretation, even when exact claims match.
    return {"status":"not_verified" if issues else "claims_verified_prose_unreviewed","issues":issues,"claims":matched,"answer":r["answer"],"prose_semantics_verified":False}
