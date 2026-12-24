"""R12 independent small variant deltas over one pinned shared technical library."""
import pathlib,sqlite3,json,random,math,time
from runtime import canonical,sha,Refused
from manager_hub import require
from shared_atom_library import VARIANTS,SharedLibrary,composition,decode_rgb
OBJECTIVES={v:w for v,w in zip(VARIANTS,[[7,3,2,1],[8,1,1,4],[5,5,2,1],[6,2,5,1],[7,4,1,2],[6,1,2,6],[9,1,1,4],[5,3,5,1],[4,2,7,2],[8,3,3,3]])}
BASE=[.25,.25,.25,.25,0.]
def objective(role,features):return sum(a*b for a,b in zip(OBJECTIVES[role],features))
def make_example(lib,seed):
    r=random.Random(seed);ids=lib.ids();target=tuple(r.randrange(256) for _ in range(3));items=[]
    # Own synthetic target and arithmetic composition; no original recipe is executed.
    for _ in range(2):
        pair=r.sample(ids,2);ratio=r.choice([20,35,50,65,80]);receipt=composition(lib,pair,ratio,True);rgb=decode_rgb(receipt["output_hex"]);distance=sum(abs(a-b) for a,b in zip(rgb,target))/765
        f=[1-distance,1-(max(rgb)-min(rgb))/255,1-abs(ratio-50)/50,1-abs(sum(rgb)/3-sum(target)/3)/255]
        items.append({"receipt":receipt,"features":f})
    return items
def preferred(role,items):return 0 if objective(role,items[0]["features"])>=objective(role,items[1]["features"]) else 1
def fit(role,examples,epochs=60,lr=.15):
    w=[0.]*5
    for _ in range(epochs):
        for items in examples:
            x=[a-b for a,b in zip(items[0]["features"],items[1]["features"])]+[1.];y=1. if preferred(role,items)==0 else 0.
            z=sum(a*b for a,b in zip(w,x));p=1/(1+math.exp(-max(-30,min(30,z))))
            for j in range(5):w[j]-=lr*(p-y)*x[j]
    return w
def select(items,w):return max(range(2),key=lambda j:(sum(a*b for a,b in zip(w,items[j]["features"]+[1.])), -j))
class VariantDelta:
    def __init__(self,folder,variant,lib):
        require(variant in VARIANTS,"Unknown variant")
        self.variant=variant;self.lib=lib;self.path=pathlib.Path(folder)/("delta-"+variant+".sqlite");require(not self.path.exists(),"New isolated variant delta only")
        self.db=sqlite3.connect(self.path);self.db.executescript("CREATE TABLE profile(variant TEXT PRIMARY KEY,shared_sha TEXT,ids_sha TEXT,active_count INTEGER);CREATE TABLE weights(version TEXT PRIMARY KEY,digest TEXT,vector TEXT,scope TEXT);CREATE TABLE experience(id TEXT PRIMARY KEY,receipt TEXT);CREATE TABLE compositions(id TEXT PRIMARY KEY,receipt TEXT);")
        ids=lib.ids();require(len(ids)==500,"All 500 active references accessible")
        with self.db:self.db.execute("INSERT INTO profile VALUES(?,?,?,?)",(variant,lib.library_sha,sha(canonical(ids)),len(ids)))
    def freeze(self,w,training_receipt):
        h=sha(canonical(w))
        with self.db:
            self.db.execute("INSERT INTO weights VALUES(?,?,?,?)",("initial",sha(canonical([0.]*5)),canonical([0.]*5),"rollback snapshot"))
            self.db.execute("INSERT INTO weights VALUES(?,?,?,?)",("candidate-frozen",h,canonical(w),"synthetic own role feedback; not promotion"))
            self.db.execute("INSERT INTO experience VALUES(?,?)",(training_receipt["receipt_sha"],canonical(training_receipt)))
        return h
    def record(self,receipt,feedback):
        require(receipt["library_sha256"]==self.lib.library_sha and receipt["external_actions"] is False and feedback["variant"]==self.variant and feedback["used_for_training"] is False,"Variant feedback scope")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO compositions VALUES(?,?)",(receipt["receipt_sha"],canonical(receipt)))
            self.db.execute("INSERT INTO experience VALUES(?,?)",(feedback["receipt_sha"],canonical(feedback)))
    def close(self):self.db.close()
def run_variant(lib_path,library_sha,folder,variant,train_seeds,hold_seeds,cpu):
    import psutil
    proc=psutil.Process();proc.cpu_affinity([cpu]);require(len(proc.cpu_affinity())==1,"CPU affinity not verified")
    start=time.time();wall=time.perf_counter();cpu0=time.process_time();rss0=proc.memory_info().rss;ram0=psutil.virtual_memory().available//1048576
    require(ram0>=6144,"RAM floor")
    require(variant in VARIANTS and len(train_seeds)==64 and len(hold_seeds)==8 and not(set(train_seeds)&set(hold_seeds)),"Frozen seed partition")
    lib=SharedLibrary(lib_path,library_sha);delta=VariantDelta(folder,variant,lib)
    try:
        dataset=[make_example(lib,s) for s in train_seeds]
        labels=[preferred(variant,a) for a in dataset]
        training={"variant":variant,"scope":"authorial synthetic color-ranking objective","train_seed_sha":sha(canonical(train_seeds)),"labels_sha":sha(canonical(labels)),"examples":64,"weights_promoted":False}
        training["receipt_sha"]=sha(canonical(training));w=fit(variant,dataset);h=delta.freeze(w,training)
        details=[]
        for seed in hold_seeds:
            items=make_example(lib,seed);truth=preferred(variant,items);b=select(items,BASE);c=select(items,w)
            selected=items[c]["receipt"];fb={"variant":variant,"seed":seed,"expected":truth,"baseline":b,"candidate":c,"candidate_correct":c==truth,"used_for_training":False,"composition_receipt_sha":selected["receipt_sha"],"source":"independent synthetic objective"}
            fb["receipt_sha"]=sha(canonical(fb));delta.record(selected,fb);details.append({"feedback":fb,"composition":selected})
        require(sha(canonical(w))==h,"Holdout changed weights")
        require(delta.db.execute("PRAGMA integrity_check").fetchone()[0]=="ok","Variant DB integrity")
        counts={"weights":delta.db.execute("SELECT COUNT(*) FROM weights").fetchone()[0],"experience":delta.db.execute("SELECT COUNT(*) FROM experience").fetchone()[0],"compositions":delta.db.execute("SELECT COUNT(*) FROM compositions").fetchone()[0]}
        require(delta.db.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='atoms'").fetchone()[0]==0,"Reference duplication prohibited")
        result={"variant":variant,"library_sha":lib.library_sha,"ids_sha":sha(canonical(lib.ids())),"active_n1":500,"weights_sha":h,"initial_sha":sha(canonical([0.]*5)),"weights":w,"training":training,"details":details,"baseline_correct":sum(x["feedback"]["baseline"]==x["feedback"]["expected"] for x in details),"candidate_correct":sum(x["feedback"]["candidate_correct"] for x in details),"holdout_count":8,"delta_counts":counts,"pid":proc.pid,"cpu_affinity":proc.cpu_affinity(),"start_ts":start,"end_ts":time.time(),"wall_s":time.perf_counter()-wall,"cpu_s":time.process_time()-cpu0,"rss_before_bytes":rss0,"rss_after_bytes":proc.memory_info().rss,"ram_before_mib":ram0,"ram_after_mib":psutil.virtual_memory().available//1048576,"model_calls":0,"model_tokens":0,"external_actions":False,"promoted":False}
    finally:delta.close();lib.close()
    result["delta_bytes"]=delta.path.stat().st_size;result["receipt_sha"]=sha(canonical(result));return result
