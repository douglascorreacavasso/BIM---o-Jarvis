"""R12 shared immutable technical references. Recipes are references, never executable code."""
import pathlib,sqlite3,json,re,math
from runtime import canonical,sha,Refused
from manager_hub import require,HEX
ID=re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
COLOR=re.compile(r"#[0-9A-Fa-f]{6}\Z")
VARIANTS=tuple("g"+str(i) for i in range(1,10))+("principal",)
def safe_value(x,depth=0):
    # Closed bounded metadata structure, never evaluated or imported as Python.
    if depth>5:return False
    if type(x) in (int,float):return math.isfinite(x) and abs(x)<=10**9
    if type(x) is str:return 1<=len(x)<=160 and all(ord(c)>=32 for c in x)
    if type(x) is list:return 1<=len(x)<=32 and all(safe_value(v,depth+1) for v in x)
    if type(x) is dict:return 1<=len(x)<=12 and all(type(k) is str and ID.fullmatch(k) and safe_value(v,depth+1) for k,v in x.items())
    return False
def validate_snapshot(raw,expected_sha):
    require(type(raw) is bytes and 1<=len(raw)<=4*1024*1024 and type(expected_sha) is str and HEX.fullmatch(expected_sha) and sha(raw)==expected_sha,"Reviewed snapshot SHA mismatch")
    d=json.loads(raw);require(type(d) is dict and set(d)=={"schema","origin","source_sha256","atoms","foundation_refs","higher_refs"} and d["schema"]=="bim.technical-atom-snapshot.v1" and d["origin"] in ("synthetic_fixture","canonical_technical_reference") and type(d["source_sha256"]) is str and HEX.fullmatch(d["source_sha256"]),"Snapshot contract")
    atoms=d["atoms"];require(type(atoms) is list and len(atoms)==500,"Exactly 500 active N1 references")
    refs=d["foundation_refs"];require(type(refs) is list and (len(refs)==217 if d["origin"]=="canonical_technical_reference" else 1<=len(refs)<=500),"Foundation references separately bounded")
    foundation={}
    for f in refs:
        require(type(f) is dict and set(f)=={"id","hex"} and type(f["id"]) is str and ID.fullmatch(f["id"]) and f["id"] not in foundation and type(f["hex"]) is str and COLOR.fullmatch(f["hex"]),"Foundation reference invalid")
        foundation[f["id"]]=f["hex"].upper()
    ids=set();colors=set();math_verified=0
    for a in atoms:
        require(type(a) is dict and set(a)=={"id","level","hex","recipe","recipe_sha256","family","source_status","maturity"} and type(a["id"]) is str and ID.fullmatch(a["id"]) and a["id"] not in ids and a["id"] not in foundation and a["level"]==1 and type(a["hex"]) is str and COLOR.fullmatch(a["hex"]) and a["hex"].upper() not in colors,"N1 identity/color invalid")
        r=a["recipe"];require(type(r) is dict and set(r)=={"tipo","proporcao","resultado_hex","ingredientes"} and safe_value(r) and type(r["resultado_hex"]) is str and r["resultado_hex"].upper()==a["hex"].upper() and a["recipe_sha256"]==sha(canonical(r)),"Technical recipe metadata/hash invalid")
        require(type(a["family"]) is str and 1<=len(a["family"])<=120 and type(a["source_status"]) is str and 1<=len(a["source_status"])<=120 and type(a["maturity"]) is int and 0<=a["maturity"]<=10,"Reference metadata invalid")
        ingredients=r["ingredientes"]
        require(type(ingredients) is list and len(ingredients)==3,"Three ingredient references")
        for i in ingredients:
            require(type(i) is dict and set(i)=={"id","hex","partes"} and type(i["id"]) is str and i["id"] in foundation and type(i["hex"]) is str and foundation[i["id"]]==i["hex"].upper() and type(i["partes"]) is int and 1<=i["partes"]<=100,"Ingredient reference/ratio invalid")
        require(r["proporcao"]==":".join(str(i["partes"]) for i in ingredients),"Declared proportional parts mismatch")
        require(weighted_rgb([i["hex"] for i in ingredients],[i["partes"] for i in ingredients])==a["hex"].upper(),"Reference RGB arithmetic failed")
        math_verified+=1;ids.add(a["id"]);colors.add(a["hex"].upper())
    hi=d["higher_refs"];require(type(hi) is list and len(hi)<=5000,"Higher reference bounds")
    seen=set()
    for h in hi:
        require(type(h) is dict and set(h)=={"id","level","reference_sha256","executable"} and type(h["id"]) is str and ID.fullmatch(h["id"]) and type(h["level"]) is int and 2<=h["level"]<=10 and (h["level"],h["id"]) not in seen and type(h["reference_sha256"]) is str and HEX.fullmatch(h["reference_sha256"]) and h["executable"] is False,"Higher level reference only")
        seen.add((h["level"],h["id"]))
    return d
def create_library(path,raw,expected_sha,confirmed):
    require(confirmed is True,"Explicit reviewed technical snapshot approval required")
    d=validate_snapshot(raw,expected_sha);p=pathlib.Path(path);require(not p.exists(),"Do not overwrite shared library")
    c=sqlite3.connect(p)
    try:
        c.executescript("PRAGMA application_id=1112100178;PRAGMA user_version=1;CREATE TABLE meta(snapshot_sha TEXT PRIMARY KEY,source_sha TEXT,origin TEXT);CREATE TABLE atoms(id TEXT PRIMARY KEY,hex TEXT UNIQUE,recipe TEXT,recipe_sha TEXT,ref_sha TEXT,family TEXT,source_status TEXT,maturity INTEGER);CREATE TABLE foundation(id TEXT PRIMARY KEY,hex TEXT);CREATE TABLE higher(level INTEGER,id TEXT,ref_sha TEXT,PRIMARY KEY(level,id));")
        with c:
            c.execute("INSERT INTO meta VALUES(?,?,?)",(expected_sha,d["source_sha256"],d["origin"]))
            c.executemany("INSERT INTO atoms VALUES(?,?,?,?,?,?,?,?)",[(a["id"],a["hex"].upper(),canonical(a["recipe"]),a["recipe_sha256"],sha(canonical(a)),a["family"],a["source_status"],a["maturity"]) for a in d["atoms"]])
            c.executemany("INSERT INTO foundation VALUES(?,?)",[(f["id"],f["hex"].upper()) for f in d["foundation_refs"]])
            c.executemany("INSERT INTO higher VALUES(?,?,?)",[(h["level"],h["id"],h["reference_sha256"]) for h in d["higher_refs"]])
        c.executescript("CREATE TRIGGER atoms_no_update BEFORE UPDATE ON atoms BEGIN SELECT RAISE(ABORT,'immutable reference');END;CREATE TRIGGER atoms_no_delete BEFORE DELETE ON atoms BEGIN SELECT RAISE(ABORT,'immutable reference');END;CREATE TRIGGER atoms_no_insert BEFORE INSERT ON atoms BEGIN SELECT RAISE(ABORT,'immutable reference');END;CREATE TRIGGER higher_no_update BEFORE UPDATE ON higher BEGIN SELECT RAISE(ABORT,'immutable reference');END;CREATE TRIGGER higher_no_delete BEFORE DELETE ON higher BEGIN SELECT RAISE(ABORT,'immutable reference');END;CREATE TRIGGER higher_no_insert BEFORE INSERT ON higher BEGIN SELECT RAISE(ABORT,'immutable reference');END;")
        require(c.execute("PRAGMA integrity_check").fetchone()[0]=="ok","Reference DB integrity")
    finally:c.close()
    return {"snapshot_sha256":expected_sha,"library_sha256":sha(p.read_bytes()),"active_n1":500,"foundation_ref_count":len(d["foundation_refs"]),"math_verified":500,"higher_reference_count":len(d["higher_refs"]),"executable_canonical":0}
class SharedLibrary:
    def __init__(self,path,expected_library_sha):
        self.path=pathlib.Path(path).resolve();require(self.path.is_file() and not self.path.is_symlink() and sha(self.path.read_bytes())==expected_library_sha,"Immutable library pin mismatch")
        self.library_sha=expected_library_sha;self.db=sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)
        require(self.db.execute("PRAGMA application_id").fetchone()[0]==1112100178 and self.db.execute("PRAGMA user_version").fetchone()[0]==1 and self.db.execute("SELECT COUNT(*) FROM atoms").fetchone()[0]==500,"Shared reference schema mismatch")
        self.snapshot_sha,self.source_sha,self.origin=self.db.execute("SELECT * FROM meta").fetchone()
    def lookup(self,id):
        require(type(id) is str and ID.fullmatch(id),"Invalid reference ID")
        r=self.db.execute("SELECT id,hex,recipe,recipe_sha,ref_sha,family,source_status,maturity FROM atoms WHERE id=?",(id,)).fetchone()
        require(r is not None,"Unknown N1 reference")
        require(sha(canonical(json.loads(r[2])))==r[3],"Recipe digest mismatch")
        return {"id":r[0],"hex":r[1],"recipe_sha256":r[3],"reference_sha256":r[4],"family":r[5],"source_status":r[6],"maturity":r[7],"scope":"technical reference only; not executable"}
    def ids(self):return [r[0] for r in self.db.execute("SELECT id FROM atoms ORDER BY id")]
    def counts(self):return {"active_n1":500,"foundation_refs":self.db.execute("SELECT COUNT(*) FROM foundation").fetchone()[0],"higher_refs":{str(i):self.db.execute("SELECT COUNT(*) FROM higher WHERE level=?",(i,)).fetchone()[0] for i in range(2,11)},"canonical_executables":0}
    def close(self):self.db.close()
def decode_rgb(color):
    require(type(color) is str and COLOR.fullmatch(color),"RGB hex only")
    return tuple(int(color[i:i+2],16) for i in (1,3,5))
def round_even(n,d):
    q,r=divmod(n,d)
    return q+int(2*r>d or 2*r==d and q%2==1)
def weighted_rgb(colors,parts):
    require(type(colors) is list and type(parts) is list and len(colors)==len(parts) and 1<=len(parts)<=8 and all(type(x) is int and x>=0 for x in parts) and sum(parts)>0,"Weighted RGB parts")
    rgb=[decode_rgb(x) for x in colors];den=sum(parts)
    channels=[round_even(sum(v[i]*w for v,w in zip(rgb,parts)),den) for i in range(3)]
    return "#"+"".join(f"{v:02X}" for v in channels)
def own_linear_mix(a,b,left_percent):
    require(type(left_percent) is int and 0<=left_percent<=100,"Own integer ratio only")
    return weighted_rgb([a,b],[left_percent,100-left_percent])
def composition(library,ids,left_percent,confirmed):
    require(confirmed is True and type(ids) is list and len(ids)==2 and len(set(ids))==2,"Explicit own two-reference composition")
    a,b=[library.lookup(x) for x in ids];out=own_linear_mix(a["hex"],b["hex"],left_percent)
    result={"schema":"bim.own.rgb-composition/1","operation":"own_linear_rgb_mix","reference_ids":ids,"reference_proofs":[a["reference_sha256"],b["reference_sha256"]],"library_sha256":library.library_sha,"ratio_percent":[left_percent,100-left_percent],"output_hex":out,"scope":"own arithmetic recipe, not canonical recipe replay or inferred technical capability","external_actions":False}
    result["receipt_sha"]=sha(canonical(result));return result
