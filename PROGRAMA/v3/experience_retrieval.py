"""R9 bounded memory of reviewed principles, not neural training or prompt answers."""
import sqlite3,pathlib,json
from runtime import canonical,sha,Refused
from manager_hub import require,HEX
RULES={
"ratio-denominator":{"tags":["ratio","comparison"],"principle":"Compare rates using the exact numerator and denominator; never substitute a raw count for a percentage. Express scope and denominator."},
"scope-before-promotion":{"tags":["comparison","promotion","gate"],"principle":"A favorable metric or zero errors does not alone establish general superiority or promotion. Keep coverage, limitations and homologation separate."},
"metadata-not-weights":{"tags":["experience","transfer","training"],"principle":"An experience index can contain evidence metadata rather than trained weights. Check explicit rerun and training flags before claiming transfer; never infer execution from an index."},
"truncation-uncertainty":{"tags":["generation","uncertainty","gate"],"principle":"A truncated or incomplete response is not verified. Abstain or keep scope unresolved rather than inventing the missing conclusion."},
"structured-not-prose":{"tags":["ratio","generation","gate"],"principle":"Bound claims to exact evidence fields, units and denominators. A correct structured claim does not automatically validate its accompanying narrative."}
}
TAGS={x for r in RULES.values() for x in r["tags"]}
class ExperienceIndex:
    """Only explicit root-reviewed records, stored as provenance metadata and general rules."""
    def __init__(self,path):
        self.path=pathlib.Path(path)
        with sqlite3.connect(self.path) as d:
            d.execute("CREATE TABLE IF NOT EXISTS lessons(id TEXT PRIMARY KEY,rule_id TEXT NOT NULL,review_sha TEXT NOT NULL,turn_id TEXT NOT NULL,verdict TEXT NOT NULL,reviewer TEXT NOT NULL)")
            d.execute("CREATE TRIGGER IF NOT EXISTS lessons_no_update BEFORE UPDATE ON lessons BEGIN SELECT RAISE(ABORT,'immutable lesson'); END")
            d.execute("CREATE TRIGGER IF NOT EXISTS lessons_no_delete BEFORE DELETE ON lessons BEGIN SELECT RAISE(ABORT,'immutable lesson'); END")
    def register(self,review,rule_ids,confirmed):
        require(confirmed is True and type(review) is dict and set(review)=={"id","turn_id","verdict","note","reviewer"},"Explicit review provenance required")
        require(review["reviewer"]=="root_reviewer" and review["verdict"] in ("approved_scope","partial","rejected") and isinstance(review["turn_id"],str) and len(review["turn_id"])==32,"Human root review required")
        require(isinstance(review["note"],str) and 1<=len(review["note"])<=500,"Review note invalid")
        digest=sha(canonical([review["turn_id"],review["verdict"],review["note"],review["reviewer"]]))
        require(review["id"]==digest,"Review digest mismatch")
        require(type(rule_ids) is list and 1<=len(rule_ids)<=3 and len(set(rule_ids))==len(rule_ids) and all(x in RULES for x in rule_ids),"Unknown lesson rule")
        n=0
        with sqlite3.connect(self.path) as d:
            for r in rule_ids:
                lid=sha(canonical([r,digest]));cur=d.execute("INSERT OR IGNORE INTO lessons VALUES(?,?,?,?,?,?)",(lid,r,digest,review["turn_id"],review["verdict"],review["reviewer"]));n+=cur.rowcount
        return {"inserted":n,"weights_changed":False,"raw_note_retained":False}
    def retrieve(self,tags,limit=2):
        require(type(tags) is list and 1<=len(tags)<=5 and len(set(tags))==len(tags) and all(x in TAGS for x in tags) and type(limit) is int and 1<=limit<=3,"Invalid query")
        with sqlite3.connect(self.path) as d:rows=d.execute("SELECT rule_id,review_sha,turn_id,verdict,reviewer FROM lessons ORDER BY id").fetchall()
        grouped={}
        for rid,review,turn,verdict,reviewer in rows:
            grouped.setdefault(rid,[]).append({"review_sha":review,"turn_id":turn,"verdict":verdict,"reviewer_reported":reviewer})
        out=[]
        for rid,proofs in grouped.items():
            common=sorted(set(tags)&set(RULES[rid]["tags"]))
            if not common:continue
            out.append({"rule_id":rid,"principle":RULES[rid]["principle"],"score":len(common),"matched_tags":common,"provenance":proofs[:4],"scope":"operator-curated principle from human reviewed feedback; not a learned model weight"})
        return sorted(out,key=lambda x:(-x["score"],x["rule_id"]))[:limit]
    def stats(self):
        with sqlite3.connect(self.path) as d:return {"lessons":d.execute("SELECT COUNT(*) FROM lessons").fetchone()[0],"distinct_rules":d.execute("SELECT COUNT(DISTINCT rule_id) FROM lessons").fetchone()[0],"integrity":d.execute("PRAGMA integrity_check").fetchone()[0],"weights_changed":False}
def context_block(index,tags,arm):
    require(arm in ("A","B"),"Unknown A/B arm")
    found=index.retrieve(tags) if arm=="B" else []
    # Only general principle text enters the model; raw review notes and historical answers never enter.
    text="\n".join(x["principle"] for x in found)
    require(len(text)<=500,"Context budget exceeded")
    return {"arm":arm,"context":text,"provenance":found,"sha256":sha(text),"model_calls":0}
