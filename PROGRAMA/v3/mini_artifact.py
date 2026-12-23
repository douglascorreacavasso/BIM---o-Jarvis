"""R8 finite mini-executable builder: fixed stdlib templates, immutable local artifacts."""
import base64,io,json,zipfile,pathlib,hashlib
from decimal import Decimal,ROUND_HALF_UP
from runtime import canonical,sha,Refused
from technical_qa import value_at
from manager_hub import require,HEX
OPS={"metric_report","comparison_report"}
COMMON=r'''import sys,json,zipfile,base64,hashlib,pathlib
from decimal import Decimal,ROUND_HALF_UP
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def at(obj,path):
    for k in path:obj=obj[k]
    return obj
def expr(d,path):
    return sum(at(d,p) for p in path) if path and isinstance(path[0],list) else at(d,path)
def metric(d,m):
    x=expr(d,m["path"])
    if m["kind"]=="count":v=len(x) if type(x) is list else x;return {"id":m["id"],"label":m["label"],"unit":"count","value":str(v)}
    if m["kind"]=="boolean":return {"id":m["id"],"label":m["label"],"unit":"boolean","value":str(x).lower()}
    if m["kind"]=="digest":return {"id":m["id"],"label":m["label"],"unit":"sha256","value":h(canon(x))}
    n=x;den=expr(d,m["denominator_path"])
    v=(Decimal(n)*100/Decimal(den)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP)
    return {"id":m["id"],"label":m["label"],"unit":"percent","value":format(v.normalize(),"f"),"ratio":str(n)+"/"+str(den)}
def main():
    archive=pathlib.Path(sys.argv[0]).resolve()
    with zipfile.ZipFile(archive) as z:
        raw=z.read("input.json");manifest=json.loads(z.read("manifest.json"))
    if h(raw)!=manifest["input_sha256"]:raise ValueError("input digest")
    b=json.loads(raw);doc=base64.b64decode(b["document"]["bytes_b64"],validate=True)
    if h(doc)!=b["document"]["sha256"]:raise ValueError("source digest")
    d=json.loads(doc);rows=[metric(d,m) for m in b["metrics"]]
    out=generate(b,rows,manifest)
    data=canon(out)
    with open("result.json","xb") as f:f.write(data)
    print(json.dumps({"output_sha256":h(data),"input_sha256":h(raw)},sort_keys=True))
'''
TEMPLATES={
"metric_report":COMMON+r'''
def generate(b,rows,manifest):
    return {"schema":"bim.mini.result.v1","operation":"metric_report","title":b["title"],"source_sha256":b["document"]["sha256"],"input_sha256":manifest["input_sha256"],"metrics":rows,"scope":"derived from provided evidence; not project homologation"}
if __name__=="__main__":main()
''',
"comparison_report":COMMON+r'''
def generate(b,rows,manifest):
    pairs=[];indexed={m["id"]:m for m in rows}
    for p in b["pairs"]:
        l,r=(indexed[x] for x in p)
        ln,ld=map(Decimal,l["ratio"].split("/"));rn,rd=map(Decimal,r["ratio"].split("/"))
        diff=(ln*100/ld-rn*100/rd).quantize(Decimal(".01"),rounding=ROUND_HALF_UP)
        pairs.append({"left":p[0],"right":p[1],"difference_pp":format(diff.normalize(),"f")})
    return {"schema":"bim.mini.result.v1","operation":"comparison_report","title":b["title"],"source_sha256":b["document"]["sha256"],"input_sha256":manifest["input_sha256"],"metrics":rows,"comparisons":pairs,"scope":"derived from provided evidence; not project homologation"}
if __name__=="__main__":main()
'''}
def checked_expr(obj,path):
    if isinstance(path,list) and path and isinstance(path[0],list):
        require(1<=len(path)<=16 and len({canonical(p) for p in path})==len(path),"Sum path bounds/duplicates")
        values=[value_at(obj,p) for p in path]
        require(all(type(v) is int and 0<=v<=10**12 for v in values) and sum(values)<=10**12,"Sum integer bounds")
        return sum(values)
    return value_at(obj,path)
def validate_input(op,raw):
    require(op in OPS and type(raw) is bytes and 1<=len(raw)<=180000,"Unsupported operation/input size")
    b=json.loads(raw);require(type(b) is dict and set(b)=={"schema","title","document","metrics","pairs"} and b["schema"]=="bim.mini.input.v1","Invalid input contract")
    require(isinstance(b["title"],str) and 1<=len(b["title"])<=120,"Invalid title")
    src=b["document"];require(type(src) is dict and set(src)=={"sha256","bytes_b64"} and isinstance(src["bytes_b64"],str) and len(src["bytes_b64"])<=160000 and HEX.fullmatch(src["sha256"]),"Invalid source")
    doc=base64.b64decode(src["bytes_b64"],validate=True);require(sha(doc)==src["sha256"],"Source SHA mismatch")
    obj=json.loads(doc);require(type(obj) is dict,"Source must be JSON")
    metrics=b["metrics"];require(type(metrics) is list and 1<=len(metrics)<=16,"Metric bounds")
    ids=set();rows=[]
    for m in metrics:
        require(type(m) is dict and set(m)=={"id","label","kind","path","denominator_path"} and isinstance(m["id"],str) and m["id"].replace("_","").isalnum() and 1<=len(m["id"])<=40 and m["id"] not in ids and isinstance(m["label"],str) and 1<=len(m["label"])<=120,"Invalid metric")
        ids.add(m["id"]);v=checked_expr(obj,m["path"]);kind=m["kind"]
        row={"id":m["id"],"label":m["label"]}
        if kind=="count":
            require(m["denominator_path"] is None and (type(v) is list or type(v) is int and 0<=v<=10**12),"Count type")
            row.update(unit="count",value=str(len(v) if type(v) is list else v))
        elif kind=="boolean":
            require(m["denominator_path"] is None and type(v) is bool,"Boolean type")
            row.update(unit="boolean",value=str(v).lower())
        elif kind=="digest":
            require(m["denominator_path"] is None and type(v) in (list,dict,str) and len(canonical(v).encode())<=120000,"Digest bounds")
            row.update(unit="sha256",value=sha(canonical(v)))
        elif kind=="percent":
            den=checked_expr(obj,m["denominator_path"]);require(type(v) is int and type(den) is int and 0<=v<=den<=10**12 and den>0,"Ratio invalid")
            p=Decimal(v)*100/den
            row.update(unit="percent",value=format(p.quantize(Decimal(".01"),rounding=ROUND_HALF_UP).normalize(),"f"),ratio=str(v)+"/"+str(den))
        else:raise Refused("Metric kind forbidden")
        rows.append(row)
    pairs=b["pairs"];require(type(pairs) is list and (not pairs if op=="metric_report" else 1<=len(pairs)<=8),"Comparison bounds")
    by={x["id"]:x for x in rows};cm=[]
    for pair in pairs:
        require(type(pair) is list and len(pair)==2 and all(type(x) is str and x in by for x in pair) and pair[0]!=pair[1] and all(by[x]["unit"]=="percent" for x in pair),"Comparison invalid")
        left,right=(by[x] for x in pair);a,b1=map(Decimal,left["ratio"].split("/"));c,d=map(Decimal,right["ratio"].split("/"))
        cm.append({"left":pair[0],"right":pair[1],"difference_pp":format((a*100/b1-c*100/d).quantize(Decimal(".01"),rounding=ROUND_HALF_UP).normalize(),"f")})
    output={"schema":"bim.mini.result.v1","operation":op,"title":b["title"],"source_sha256":src["sha256"],"input_sha256":sha(raw),"metrics":rows,"scope":"derived from provided evidence; not project homologation"}
    if op=="comparison_report":output["comparisons"]=cm
    return output
def build_bytes(op,raw):
    validate_input(op,raw);src=TEMPLATES[op].encode()
    manifest={"schema":"bim.mini.manifest.v1","operation":op,"template_sha256":sha(src),"input_sha256":sha(raw),"runtime":"python stdlib zipapp","output":"result.json","model_calls":0}
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
        for name,data in (("__main__.py",src),("manifest.json",canonical(manifest).encode()),("input.json",raw)):
            zi=zipfile.ZipInfo(name,(1980,1,1,0,0,0));zi.create_system=0;z.writestr(zi,data)
    return buf.getvalue(),manifest
