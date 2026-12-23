import pathlib,sys,json,time,sqlite3,hashlib,os
from runtime import *
from server import App
R=pathlib.Path(os.environ["BIM_R1_PROOF"]).resolve();R.mkdir(exist_ok=True)
stage=R/"core-data";assert not stage.exists()
s=Store(stage);checks=[]
def ck(n,v):assert v,n;checks.append(n)
def refused(n,fn):
    try:fn();raise AssertionError(n)
    except Refused:checks.append(n)
ck("11 SQLite databases",len(list(stage.glob("*.sqlite")))==11)
migrate(stage);ck("migration idempotent",len(list(stage.glob("*.sqlite")))==11)
s.audit("test","event",{"synthetic":True})
for q in ("UPDATE ledger SET kind='x'","DELETE FROM ledger"):
    try:
        with s.db() as d:d.execute(q)
        raise AssertionError("ledger mutable")
    except sqlite3.IntegrityError:checks.append("append-only "+q.split()[0])
ck("ledger sha chain",s.check_chain())
g=Governor();now=1000
def t(r=6144,v=5632,at=now):return {"ts":at,"ram_available_mb":r,"vram_free_mb":v}
ck("RAM boundary allowed",g.evaluate(t(),4096,now=now)=="allowed")
ck("RAM floor minus 1 blocked","RAM" in g.evaluate(t(r=6143),4096,now=now))
ck("VRAM boundary allowed",g.evaluate(t(),4096,now=now)=="allowed")
ck("VRAM margin minus 1 blocked","VRAM" in g.evaluate(t(v=5631),4096,now=now))
ck("stale telemetry abstain","abstain" in g.evaluate(t(at=994),4096,now=now))
ck("missing telemetry abstain","abstain" in g.evaluate({"ts":now},4096,now=now))
ck("daily 6 GiB threshold",g.evaluate(t(v=7680),6144,now=now)=="allowed")
ck("rare requires explicit mode","manual" in g.evaluate(t(v=12000),8000,now=now))
ck("rare fit + manual allowed",g.evaluate(t(v=9536),8000,heavy=True,apps_closed=True,now=now)=="allowed")
ck("rare exceeds 10GiB blocked","10 GiB" in g.evaluate(t(v=15000),10241,heavy=True,apps_closed=True,now=now))
ck("17GB refused","10 GiB" in g.evaluate(t(v=22000),17000,heavy=True,apps_closed=True,now=now))
ck("preempt checkpoint durable",g.preempt(s,"g-job",t(r=6100),4096,"plan","resume",now=now)!="allowed" and Store(stage).get_checkpoint("g-job")["state"]=="paused")
clock=[1000];lease=Lease(s,clock=lambda:clock[0])
refused("uninstalled lease",lambda:lease.request("llama3.1:8b","analysis",60,[]))
p=lease.request("llama3.1:8b","analysis",60,["llama3.1:8b"])
refused("parallel lease",lambda:lease.request("llama3.1:8b","analysis",60,["llama3.1:8b"]))
refused("not confirmed",lambda:lease.confirm(p["id"],p["plan_sha"],False))
refused("wrong approval hash",lambda:lease.confirm(p["id"],"0"*64,True))
lease.confirm(p["id"],p["plan_sha"],True);ck("active ticket",lease.active(p["id"],"analysis")=="llama3.1:8b")
refused("scope mismatch",lambda:lease.active(p["id"],"proposal"));lease.return_default(p["id"])
refused("returned inactive",lambda:lease.active(p["id"],"analysis"))
p=lease.request("llama3.1:8b","analysis",60,["llama3.1:8b"]);lease.confirm(p["id"],p["plan_sha"],True);clock[0]=1061
refused("TTL expiry",lambda:lease.active(p["id"],"analysis"))
def msg(a,b,v="approve",hop=1,claim="safe",ev="artifact:own",expiry=1020):return {"from":a,"to":b,"hop":hop,"claim":claim,"evidence":ev,"expiry":expiry,"vote":v}
c=Council(s);out=c.deliberate("c1",[msg("g1","g2"),msg("g2","g3"),msg("g3","g4"),msg("g1","g2"),msg("g4","g5",hop=5),msg("g5","g6",expiry=999)],now=1000)
ck("quorum and 3 anti-loop controls",out["accepted"]==3 and out["rejected"]==3 and out["results"][0]["state"]=="validated")
out=c.deliberate("c2",[msg("g1","g2"),msg("g2","g3","reject")],now=1000);ck("divergence preserved",out["results"][0]["state"]=="conflict")
context=Context(s)
for i in range(120):context.append(f"synthetic-{i}","fixture text "+str(i),[f"tool_call-{i}",f"tool_result-{i}"],[f"artifact-{i}"],"approved" if i%10==0 else "")
result=context.compact();ck("compact 120 turns, 108 archived",result["archived_count"]==108 and len(result["recent"])==12)
ck("240 paired tool IDs preserved",sum(len(x[1]) for x in result["tool_refs"])==240)
ck("120 artifact IDs retained",len(result["artifact_refs"])==120)
ck("archive exact hash",sha((stage/"episodes"/result["exact_archive"]).read_bytes())==result["archive_sha"])
ck("archive decisions retained",len(result["decisions"])==11)
catalog=Catalog(s);records=json.loads(pathlib.Path(os.environ["BIM_R1_CATALOG"]).read_text(encoding="utf8"))
for row in records:catalog.add(row["id"],row["name"],row["source"])
with s.db() as d:count=d.execute("SELECT COUNT(*) FROM nodes WHERE kind='program'").fetchone()[0]
ck("all available catalog records graph nodes",count==len(records)==len(catalog.list()))
ck("no program falsely validated",all(not p["consent"] and p["health"]=="not-validated" for p in catalog.list()))
pro=Proposal(s);p=pro.propose();refused("proposal confirmation",lambda:pro.apply(p["id"],p["plan_sha"],False));pro.apply(p["id"],p["plan_sha"],True);ck("proposal applied fixture",pro.file.read_bytes()==pro.AFTER)
pro.file.write_bytes(b"independent fixture change");refused("protect concurrent change",lambda:pro.rollback(p["id"],p["plan_sha"],True));ck("concurrent bytes preserved",pro.file.read_bytes()==b"independent fixture change")
pro.file.write_bytes(pro.AFTER);pro.rollback(p["id"],p["plan_sha"],True);ck("rollback exact",pro.file.read_bytes()==pro.BEFORE)
class Fake:
    def __init__(self,mode="gpu"):self.mode=mode;self.running=[];self.calls=0
    def req(self,path,body=None):
        if path=="/api/tags":return {"models":[{"name":"gemma3:4b","size":3300000000,"digest":"test"},{"name":"llama3.1:8b","size":4900000000,"digest":"test2"}]}
        if path=="/api/ps":return {"models":self.running}
        raise AssertionError(path)
    def stream(self,body):
        self.calls+=1;assert body["keep_alive"]==0 and body["options"]["num_gpu"]==999
        size=4000000000;self.running=[{"name":body["model"],"size":size,"size_vram":size if self.mode=="gpu" else size//2}]
        try:
            yield {"done":False,"response":"OK"};self.running=[];yield {"done":True,"response":""}
        finally:self.running=[]
def mt():return {"ts":time.time(),"ram_available_mb":9000,"vram_free_mb":10000}
f=Fake();broker=Ollama(f.req,stream=f.stream)
refused("no explicit inference consent",lambda:broker.chat("gemma3:4b","synthetic",mt,s,"f",confirmed=False))
refused("specialist no lease",lambda:broker.chat("llama3.1:8b","synthetic",mt,s,"f",confirmed=True))
answer=broker.chat("gemma3:4b","synthetic",mt,s,"f",confirmed=True);ck("simulated full GPU + unload proof",answer["text"]=="OK" and answer["gpu_residency_verified"] and not f.running and f.calls==1)
f.running=[{"name":"other"}];refused("preserve other loaded model",lambda:broker.chat("gemma3:4b","synthetic",mt,s,"f2",confirmed=True));ck("other model unchanged",f.running==[{"name":"other"}] and f.calls==1)
bad=Fake("offload");bb=Ollama(bad.req,stream=bad.stream);refused("simulated CPU offload refusal",lambda:bb.chat("gemma3:4b","synthetic",mt,s,"f3",confirmed=True));ck("simulated stream cancelled",not bad.running)
ck("ledger chain after all",s.check_chain())
live={"inventory_checked":False,"inference_executed":False}
try:
    a=Ollama();inv=a.inventory();live={"inventory_checked":True,"count":len(inv),"default_present":any(m["name"]=="gemma3:4b" for m in inv),"loaded_count":len(a.loaded()),"inference_executed":False,"reason":"GPU exclusivity not verified"}
except (OSError,ValueError,Refused) as e:live["error_type"]=type(e).__name__
proof={"checks":checks,"passed":len(checks),"catalog":{"records":len(records),"github":sum(p["id"].startswith("installed:")==False for p in records),"installed_entries":sum(p["id"].startswith("installed:") for p in records),"capabilities_validated":0},"actual_ollama":live,"model_guards":"mock only, no GPU/LLM generation","context":{"turns":120,"archive":result["archive_sha"],"tool_refs":240,"artifact_refs":120},"controls":MANIFEST["controls"],"fixture_rollback":True}
(R/"core-proof.json").write_text(canonical(proof),encoding="utf8");print("PASS",len(checks),live)
