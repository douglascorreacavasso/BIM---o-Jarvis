"""R7 verified relation planner. Native deterministic renderer; no model or task dispatch."""
import json,re
from decimal import Decimal,ROUND_HALF_UP
from runtime import sha,canonical
FORMAT={"type":"object","properties":{"disposition":{"type":"string","enum":["bounded","insufficient_evidence"]},"relations":{"type":"array","items":{"type":"object","properties":{"kind":{"type":"string","enum":["compare","describe","transfer_index","gate"]},"ids":{"type":"array","items":{"type":"string"}},"assertion":{"type":"string","enum":["lt","gt","eq","fact","metadata_only","pass","fail"]}},"required":["kind","ids","assertion"],"additionalProperties":False}}},"required":["disposition","relations"],"additionalProperties":False}
LIMIT="Esta síntese verifica apenas os registros e as relações selecionadas. Rótulos e escopos são anotações do operador. Não homologa o projeto, autonomia, resultados fora da amostra, importação efetiva ou treinamento de pesos."
def pct(d):return format(d.quantize(Decimal(".01"),rounding=ROUND_HALF_UP).normalize(),"f").replace(".",",")
def fmt(c):
    if c["unit"]=="percent":return c["value"].replace(".",",")+"% ("+c["ratio"]+")"
    if c["unit"]=="boolean":return "sim" if c["value"]=="true" else "não"
    return c["value"]
def source(c):
    return (c.get("event_id"),c.get("proof_sha"),c.get("doc"))
def siblings(a,b):
    p,q=a.get("path"),b.get("path")
    if not isinstance(p,list) or not isinstance(q,list) or len(p)!=len(q) or len(p)<2:return False
    return source(a)==source(b) and all(source(a)) and p[-1]==q[-1] and sum(x!=y for x,y in zip(p,q))==1 and p[-2]!=q[-2]
def exact_number(c):
    if c["unit"]=="count" and re.fullmatch(r"\d{1,16}",c["value"]):return Decimal(c["value"])
    if c["unit"]=="percent" and re.fullmatch(r"\d{1,16}/\d{1,16}",c["ratio"]):
        n,d=map(Decimal,c["ratio"].split("/"))
        if 0<=n<=d and d>0 and Decimal(c["value"])==(n*100/d).quantize(Decimal(".01"),rounding=ROUND_HALF_UP):return n*100/d
    raise ValueError("Valor ou denominador invalido")
def label(c):return c["label"]
def reject(reason,raw):
    return {"status":"not_verified","issues":[reason],"summary":"","facts":[],"relation_count":0,"plan_sha":sha(raw),"model_text_verified":False,"renderer":"native deterministic R7"}
def verify_plan(raw,cards,done_reason="stop",plan_source="operator_preview"):
    if not isinstance(raw,str) or len(raw)>6000:return reject("Plano invalido ou longo","")
    if done_reason!="stop":return reject("Plano incompleto/truncado",raw)
    try:
        p=json.loads(raw)
        if type(p) is not dict or set(p)!={"disposition","relations"} or type(p["relations"]) is not list:raise ValueError("Formato invalido")
        if p["disposition"]=="insufficient_evidence" and not p["relations"]:
            return {"status":"abstained","issues":["Evidencia insuficiente para escolher relacao"],"summary":"Não há evidência selecionada suficiente para responder com segurança. "+LIMIT,"facts":[],"relation_count":0,"plan_sha":sha(raw),"plan_source":plan_source,"model_text_verified":False,"renderer":"native deterministic R7"}
        if p["disposition"]!="bounded" or not 1<=len(p["relations"])<=6:raise ValueError("Disposicao invalida")
        if type(cards) is not list or not 1<=len(cards)<=6:raise ValueError("Selecao invalida")
        index={x["id"]:x for x in cards};seen=set();covered=set();paragraphs=[]
        if len(index)!=len(cards):raise ValueError("IDs duplicados")
        for r in p["relations"]:
            if type(r) is not dict or set(r)!={"kind","ids","assertion"} or type(r["ids"]) is not list or not all(isinstance(k,str) and k in index for k in r["ids"]) or len(set(r["ids"]))!=len(r["ids"]):raise ValueError("Relacao desconhecida ou referencia ausente")
            k=r["kind"];a=r["assertion"];cs=[index[x] for x in r["ids"]];key=(k,tuple(sorted(r["ids"])))
            if key in seen:raise ValueError("Relacao duplicada ou contraditoria")
            seen.add(key);covered.update(r["ids"])
            if k=="compare":
                if len(cs)!=2 or a not in ("lt","gt","eq"):raise ValueError("Comparacao invalida")
                l,h=cs
                if l["unit"]!=h["unit"] or l["unit"] not in ("count","percent") or not siblings(l,h):raise ValueError("Metricas/escopos nao comparaveis pela estrutura da fonte")
                if l["unit"]=="percent":
                    dl,dh=l.get("denominator_path"),h.get("denominator_path")
                    if not isinstance(dl,list) or not isinstance(dh,list) or len(dl)!=len(dh) or dl[-1]!=dh[-1] or dl[:-1]!=l["path"][:-1] or dh[:-1]!=h["path"][:-1]:raise ValueError("Denominadores de medidas diferentes")
                x,y=exact_number(l),exact_number(h);actual="lt" if x<y else "gt" if x>y else "eq"
                if a!=actual:raise ValueError("Direcao contradiz valores verificados")
                wording={"lt":"menor que","gt":"maior que","eq":"igual a"}[actual];delta=pct(abs(x-y))+" pontos percentuais" if l["unit"]=="percent" else pct(abs(x-y))+" unidades"
                paragraphs.append(label(l)+" registrou "+fmt(l)+", "+wording+" "+label(h)+" ("+fmt(h)+"). A diferença é de "+delta+" na medida registrada. Isso não autoriza substituir ou promover uma versão.")
            elif k=="describe":
                if len(cs)!=1 or a!="fact":raise ValueError("Descricao invalida")
                c=cs[0]
                if c["unit"] in ("count","percent"):exact_number(c)
                elif c["unit"]!="boolean" or c["value"] not in ("true","false"):raise ValueError("Valor desconhecido")
                paragraphs.append("No registro selecionado, "+label(c)+": "+fmt(c)+". Escopo informado: "+c["scope"]+".")
            elif k=="transfer_index":
                if len(cs)!=3 or a!="metadata_only" or not all(source(c)==source(cs[0]) for c in cs) or not all(source(cs[0])):raise ValueError("Escopo de transferencia invalido")
                by={tuple(c["path"]):c for c in cs}
                if set(by)!={("cases",),("execution_required_for_import",),("training_eligible",)}:raise ValueError("Campos de indice exigidos ausentes")
                cases,rerun,train=(by[x] for x in (("cases",),("execution_required_for_import",),("training_eligible",)))
                if cases["unit"]!="count" or any(x["unit"]!="boolean" or x["value"]!="false" for x in (rerun,train)):raise ValueError("Recibo nao confirma transferencia somente de metadados")
                exact_number(cases)
                paragraphs.append("O índice registra "+fmt(cases)+" casos agregados. Os campos registrados informam que a importação não exige nova execução e que o índice não é elegível para treinamento. Isso permite discutir a transferência de metadados, mas não comprova que a importação foi executada nem que pesos foram alterados.")
            elif k=="gate":
                if len(cs)!=1 or a not in ("pass","fail"):raise ValueError("Gate invalido")
                c=cs[0]
                if c["path"]!=["gate","passed"] or c["unit"]!="boolean" or c["value"]!=("true" if a=="pass" else "false"):raise ValueError("Gate contraditorio ou sem campo comprovado")
                paragraphs.append("O gate experimental registrado "+("passou" if a=="pass" else "não passou")+". Isso não equivale à homologação integral do projeto.")
            else:raise ValueError("Operacao nao permitida")
        if covered!=set(index):raise ValueError("Fatos selecionados foram omitidos")
        return {"status":"verified_summary","issues":[],"summary":"\n\n".join(paragraphs)+"\n\n"+LIMIT,"facts":[index[x] for x in index],"relation_count":len(paragraphs),"plan_sha":sha(raw),"plan_source":plan_source,"model_text_verified":False,"renderer":"native deterministic R7"}
    except (ValueError,KeyError,TypeError,ArithmeticError,AttributeError) as e:return reject(str(e)[:200],raw)
