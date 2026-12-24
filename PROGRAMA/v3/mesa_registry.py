"""Immutable technical mesa hierarchy registry and candidate capability mapping."""
import pathlib,json,sqlite3
from runtime import sha,canonical
from manager_hub import require
from mesa_runtime import GERAL,KIT
ROUTE={"arithmetic":("matematica_e_logica","aritmetica_e_numeros"),"numeric_compare":("matematica_e_logica","aritmetica_e_numeros"),"conditional":("matematica_e_logica","logica_e_raciocinio"),"sequence":("matematica_e_logica","logica_e_raciocinio"),"metacognition":("metacognicao_e_forja","metacognicao"),"level_audit":("metacognicao_e_forja","autocorrecao_e_lacunas")}
# Only directly evidenced bounded behavior, not full specialist implementations.
CAPABILITIES={"forja":"need_queue_only","laboratorio":"independent_checks","validador":"typed_oracle","raciocinador":"six_authored_routines","socratico":"not_implemented","gerente":"priority_scheduler","iip":"typed_intent_only","iirm":"not_implemented","tst":"fixture_regression","bib":"pinned_reference_lookup","anf":"unsupported_need","trilha":"receipt_journal"}
def build(path,raw,pin):
    p=pathlib.Path(path);require(not p.exists() and sha(raw)==pin,"New reviewed hierarchy pin")
    d=json.loads(raw);require(d["schema"]=="nerael.technical.mesa-architecture.reference/1","Technical map")
    m=d["hierarchy"]["mesas"];require(len(m)==74 and len({x["region"] for x in m})==17 and len({x["id"] for x in m})==74,"Exact map shape")
    require(tuple(x["family"] for x in d["principal_precedence"])==GERAL and [x["position"] for x in d["principal_precedence"]]==list(range(1,19)),"Exact precedence")
    routes=d["procedures"];require(routes["count"]==120 and routes["edge_count"]==490,"Historical procedures")
    c=sqlite3.connect(p)
    try:
        c.executescript("CREATE TABLE source(pin TEXT PRIMARY KEY);CREATE TABLE desks(id TEXT PRIMARY KEY,region TEXT,parent TEXT,record TEXT,digest TEXT);CREATE TABLE precedence(position INTEGER PRIMARY KEY,family TEXT);CREATE TABLE kit(piece TEXT PRIMARY KEY,implementation TEXT);")
        with c:
            c.execute("INSERT INTO source VALUES(?)",(pin,))
            c.executemany("INSERT INTO desks VALUES(?,?,?,?,?)",[(x["id"],x["region"],x["parent_derived_from_id"],canonical(x),sha(canonical(x))) for x in m])
            c.executemany("INSERT INTO precedence VALUES(?,?)",enumerate(GERAL,1))
            c.executemany("INSERT INTO kit VALUES(?,?)",CAPABILITIES.items())
        require(c.execute("PRAGMA integrity_check").fetchone()[0]=="ok","Hierarchy integrity")
    finally:c.close()
    return sha(p.read_bytes())
class Registry:
    def __init__(self,path,digest):
        self.path=pathlib.Path(path).resolve();require(sha(self.path.read_bytes())==digest,"Pinned hierarchy")
        self.digest=digest;self.db=sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)
    def counts(self):
        return {"desks":self.db.execute("SELECT count(*) FROM desks").fetchone()[0],"regions":self.db.execute("SELECT count(DISTINCT region) FROM desks").fetchone()[0],"kit_slots":self.db.execute("SELECT count(*) FROM kit").fetchone()[0],"parent_links_inferred":self.db.execute("SELECT count(*) FROM desks WHERE parent IS NOT NULL").fetchone()[0]}
    def route(self,routine):
        require(routine in ROUTE,"No inferred desk route")
        region,suffix=ROUTE[routine];rows=[x for x in self.db.execute("SELECT id,digest FROM desks WHERE region=?",(region,)) if x[0].split("/")[-1]==suffix]
        require(len(rows)==1,"Desk route reference not unique")
        return {"region":region,"reference_digest":rows[0][1],"source_id":rows[0][0],"interpretation":"authored routine mapping, not native executable"}
    def close(self):self.db.close()
