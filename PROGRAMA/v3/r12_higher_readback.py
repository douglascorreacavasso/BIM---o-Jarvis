"""Read-only verification of separate upper-level literature/edge metadata, not execution."""
import argparse,pathlib,json
from runtime import canonical,sha
from manager_hub import require
from shared_atom_library import SharedLibrary
def verify(lib,meta_raw,edge_raw,meta_sha,edge_sha):
    require(sha(meta_raw)==meta_sha and sha(edge_raw)==edge_sha,"Upper-level private source pin")
    m=json.loads(meta_raw);e=json.loads(edge_raw)
    refs=m["components"];edges=e["edges"];nodes=e["node_metrics"]
    require(len(refs)==106 and len(edges)==20 and len(nodes)==22,"Reviewed sample shape")
    require(all(r["execution_allowed"] is False for r in refs+edges+nodes),"No executable source claim")
    require(all(x["transitive_closure_verified"] is False for x in nodes),"No closure claim")
    db={tuple(r) for r in lib.db.execute("SELECT level,id,ref_sha FROM higher")}
    found={(r["cognitive_level"],r["component_id"],sha(canonical(r))) for r in refs}
    require(db==found,"Higher source not linked to shared catalog")
    return {"higher_ref_digest_matches":len(found),"edge_metadata_count":len(edges),"edge_nodes":len(nodes),"executable":0,"closure_verified":False,"scope":"read-only references, not program library or runnable dependency DAG"}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("library","library-sha","metadata","metadata-sha","edges","edges-sha"):p.add_argument("--"+key,required=True)
    a=p.parse_args();l=SharedLibrary(a.library,a.library_sha)
    try:print(json.dumps(verify(l,pathlib.Path(a.metadata).read_bytes(),pathlib.Path(a.edges).read_bytes(),a.metadata_sha,a.edges_sha)))
    finally:l.close()
