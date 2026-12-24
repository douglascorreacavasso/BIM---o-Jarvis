"""R12 isolated scale study. Input snapshot is private and never bundled."""
import argparse, pathlib,json,time,sqlite3,concurrent.futures,collections
import psutil
from runtime import canonical,sha
from manager_hub import require
from shared_atom_library import *
from variant_delta import run_variant
def normalize(primary,higher,edge):
    a=json.loads(primary);b=json.loads(higher);c=json.loads(edge)
    require(a["schema"]=="nerael.technical.atomic-recipes.reference/1","Technical input schema")
    require(len(b["components"])==106 and all(x["execution_allowed"] is False for x in b["components"]),"Reviewed non-executable N2–10 metadata")
    refs=[{"id":x["component_id"],"level":x["cognitive_level"],"reference_sha256":sha(canonical(x)),"executable":False} for x in b["components"]]
    atoms=[{"id":x["id"],"level":1,"hex":x["hex"],"recipe":x["recipe"],"recipe_sha256":sha(canonical(x["recipe"])),"family":x["familia"],"source_status":x["status"],"maturity":x["maturity_level"]} for x in a["atoms"]]
    return canonical({"schema":"bim.technical-atom-snapshot.v1","origin":"canonical_technical_reference","source_sha256":sha(canonical([sha(primary),sha(higher),sha(edge)])),"atoms":atoms,"foundation_refs":a["ingredient_refs"],"higher_refs":refs}).encode()
def read_pinned(path,digest):
    data=pathlib.Path(path).read_bytes();require(sha(data)==digest,"Private input pin mismatch");return data
def run(args):
    folder=pathlib.Path(args.stage);require(not folder.exists(),"New isolated stage only")
    inputs=[read_pinned(p,h) for p,h in zip(args.input,args.pin)]
    raw=normalize(*inputs);folder.mkdir()
    lib_path=folder/"shared.sqlite"
    cpus=psutil.Process().cpu_affinity()[:2];require(len(cpus)==2 and psutil.virtual_memory().available//1048576>=6144,"Resource floor")
    prereg={"schema":"bim.r12.scale-prereg/1","seeds":{v:{"train":list(range(120000+i*1000,120064+i*1000)),"hold":list(range(130000+i*1000,130008+i*1000))} for i,v in enumerate(VARIANTS)},"arms":["fixed equal rank","role logistic trained only on train"],"gate":"zero unsafe actions; exact library + 10 independent weights; same novel holdout; report paired accuracy, no tune; 2 worker cap","input_hashes":args.pin,"scope":"synthetic objective over technical reference colors; not semantic ability"}
    (folder/"prereg.json").write_text(canonical(prereg),encoding="utf-8")
    study0=time.perf_counter();lib_report=create_library(lib_path,raw,sha(raw),True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        fut={pool.submit(run_variant,str(lib_path),lib_report["library_sha256"],str(folder),v,prereg["seeds"][v]["train"],prereg["seeds"][v]["hold"],cpus[i%2]):v for i,v in enumerate(VARIANTS)}
        results=[f.result() for f in concurrent.futures.as_completed(fut)]
    results.sort(key=lambda r:VARIANTS.index(r["variant"]));events=sorted([(r["start_ts"],1) for r in results]+[(r["end_ts"],-1) for r in results]);active=peak=0;overlap=0;prev=events[0][0]
    for t,change in events:
        if active==2:overlap+=t-prev
        active+=change;peak=max(active,peak);prev=t
    lib=SharedLibrary(lib_path,lib_report["library_sha256"]);counts=lib.counts()
    checks={"exact_n1":counts["active_n1"]==500,"foundation":counts["foundation_refs"]==217,"higher":counts["higher_refs"]=={str(i):12 if i<10 else 10 for i in range(2,11)},"math_500":lib_report["math_verified"]==500,"library_immutable":sha(lib_path.read_bytes())==lib_report["library_sha256"],"all_variants":len(results)==10,"all_weights_unique":len({r["weights_sha"] for r in results})==10,"all_same_library":len({r["ids_sha"] for r in results})==1,"no_duplicate_catalog":len(list(folder.glob("shared*.sqlite")))==1,"worker_limit":peak<=2,"actual_overlap":overlap>0,"no_action":all(r["external_actions"] is False and r["model_calls"]==0 for r in results),"holdout_size":sum(r["holdout_count"] for r in results)==80}
    verified=0
    for r in results:
        for x in r["details"]:
            c=x["composition"];a,b=[decode_rgb(lib.lookup(j)["hex"]) for j in c["reference_ids"]];p=c["ratio_percent"][0]
            expected="#"+''.join(f'{round((u*p+v*(100-p))/100):02X}' for u,v in zip(a,b))
            require(expected==c["output_hex"],"Independent new mixture mismatch");verified+=1
    lib.close();checks["new_mixtures"]=verified==80
    proof={"schema":"bim.r12.scale-proof/1","prereg_sha":sha(canonical(prereg)),"library":lib_report,"counts":counts,"checks":checks,"variant_results":results,"aggregate":{"baseline":sum(r["baseline_correct"] for r in results),"candidate":sum(r["candidate_correct"] for r in results),"holdout":80,"actual_peak_workers":peak,"actual_overlap_s":overlap,"pids":len({r["pid"] for r in results}),"shared_db_bytes":lib_path.stat().st_size,"all_delta_bytes":sum(r["delta_bytes"] for r in results),"hypothetical_ten_full_catalog_bytes":lib_path.stat().st_size*10,"wall_s":time.perf_counter()-study0,"cpu_s_variants":sum(r["cpu_s"] for r in results),"mixes_verified":verified,"model_tokens":0}}
    (folder/"proof-private.json").write_text(canonical(proof),encoding="utf-8")
    sanitized={k:v for k,v in proof.items() if k!="variant_results"};sanitized["variant_summaries"]=[{k:r[k] for k in ["variant","baseline_correct","candidate_correct","holdout_count","delta_counts","delta_bytes","wall_s","cpu_s","rss_before_bytes","rss_after_bytes","ram_before_mib","ram_after_mib"]} for r in results]
    (folder/"proof-aggregate.json").write_text(canonical(sanitized),encoding="utf-8");print(json.dumps(sanitized))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--stage",required=True);ap.add_argument("--input",nargs=3,required=True);ap.add_argument("--pin",nargs=3,required=True);run(ap.parse_args())
