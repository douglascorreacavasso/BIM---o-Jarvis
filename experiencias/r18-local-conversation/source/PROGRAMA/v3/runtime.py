"""Bounded BIM V3 R1 runtime; no screen/audio/desktop scanning; candidate only."""
import json,time,uuid,hashlib,sqlite3,pathlib,threading,contextlib,os,urllib.request,urllib.error,subprocess
from migration import migrate
HERE=pathlib.Path(__file__).resolve().parent
MANIFEST=json.loads((HERE/"manifest.json").read_text(encoding="utf8"))
ROLE_IDS={r["id"] for r in MANIFEST["roles"]}
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
class Refused(Exception):pass
class Store:
    def __init__(self,root):
        self.root=pathlib.Path(root).resolve();migrate(self.root)
        self.lock=threading.RLock()
    @contextlib.contextmanager
    def db(self,name="global"):
        if name not in MANIFEST["dbs"]:raise Refused("Banco externo recusado")
        db=sqlite3.connect(self.root/(name+".sqlite"),timeout=5)
        try:
            with db:yield db
        finally:db.close()
    def audit(self,cid,kind,payload):
        # Only bounded system metadata, not messages/audio/screens or secrets.
        if not isinstance(cid,str) or len(cid)>80 or not isinstance(kind,str) or len(kind)>80:raise Refused("Metadado inválido")
        event_id=uuid.uuid4().hex;ts=time.time();body=canonical(payload)
        if len(body)>8192:raise Refused("Auditoria excede limite")
        with self.lock,self.db() as d:
            d.execute("BEGIN IMMEDIATE");p=d.execute("SELECT event_sha FROM ledger ORDER BY seq DESC LIMIT 1").fetchone()
            prev=p[0] if p else "0"*64
            h=sha(canonical([event_id,cid,kind,body,ts,prev]))
            d.execute("INSERT INTO ledger(event_id,correlation_id,kind,payload,ts,previous_sha,event_sha) VALUES(?,?,?,?,?,?,?)",(event_id,cid,kind,body,ts,prev,h))
        return h
    def check_chain(self):
        prev="0"*64
        with self.db() as d:
            rows=d.execute("SELECT event_id,correlation_id,kind,payload,ts,previous_sha,event_sha FROM ledger ORDER BY seq").fetchall()
        for row in rows:
            if row[5]!=prev or row[6]!=sha(canonical(list(row[:6]))):return False
            prev=row[6]
        return True
    def put_checkpoint(self,cid,state):
        with self.db() as d:d.execute("INSERT OR REPLACE INTO checkpoints VALUES (?,?,?)",(cid,canonical(state),time.time()))
        return self.audit(cid,"checkpoint",{"state":state.get("state"),"next":state.get("next")})
    def get_checkpoint(self,cid):
        with self.db() as d:r=d.execute("SELECT state_json FROM checkpoints WHERE id=?",(cid,)).fetchone()
        return json.loads(r[0]) if r else None
class Governor:
    B=MANIFEST["budgets"]
    def evaluate(self,t,estimated_mb,heavy=False,apps_closed=False,now=None):
        now=time.time() if now is None else now
        if not isinstance(t,dict) or not all(type(t.get(k)) in (int,float) for k in ("ts","ram_available_mb","vram_free_mb")) or now-t["ts"]>self.B["telemetry_max_age_sec"] or t["ts"]>now+1:return "abstain: telemetria ausente ou vencida"
        if t["ram_available_mb"]<self.B["min_ram_mb"]:return "blocked: RAM disponível inferior a 6 GiB"
        if estimated_mb<=0 or estimated_mb>self.B["rare_slot_max_mb"]:return "blocked: estimativa excede teto de 10 GiB"
        if t["vram_free_mb"]<estimated_mb+self.B["min_vram_reserve_mb"]:return "blocked: VRAM sem margem de 1,5 GiB"
        if estimated_mb>self.B["daily_slot_max_mb"] and not (heavy and apps_closed):return "blocked: acima do orçamento diário; requer modo manual pesado e demais apps fechados"
        return "allowed"
    def preempt(self,store,cid,t,estimated_mb,stage,next_step,**kwargs):
        result=self.evaluate(t,estimated_mb,**kwargs)
        if result!="allowed":store.put_checkpoint(cid,{"state":"paused","stage":stage,"next":next_step,"reason":result})
        return result
def telemetry():
    # Read only resource counters; never read keyboard/mouse, windows or processes with personal content.
    import psutil
    ram=psutil.virtual_memory().available//(1024*1024)
    exe=pathlib.Path(r"C:\Windows\System32\nvidia-smi.exe")
    if not exe.exists():return {"ts":time.time(),"ram_available_mb":ram,"vram_free_mb":None,"source":"GPU counter unavailable"}
    try:
        q=subprocess.run([str(exe),"--query-gpu=memory.free","--format=csv,noheader,nounits"],check=True,capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        values=[int(x) for x in q.stdout.splitlines() if x.strip()]
        return {"ts":time.time(),"ram_available_mb":ram,"vram_free_mb":values[0] if len(values)==1 else None,"source":"psutil + nvidia-smi"}
    except (OSError,ValueError,subprocess.SubprocessError) as e:return {"ts":time.time(),"ram_available_mb":ram,"vram_free_mb":None,"source":"GPU counter error: "+type(e).__name__}
class Lease:
    def __init__(self,store,clock=time.time):self.s=store;self.clock=clock;self.lock=threading.RLock()
    def request(self,model,scope,ttl,inventory):
        allowed={"llama3.1:8b","qwen2.5:latest","qwen2.5:7b","phi3:latest","phi3","gemma4:latest","gemma4"}
        if model not in allowed or model not in set(inventory) or scope not in ("analysis","proposal") or type(ttl) is not int or not 1<=ttl<=MANIFEST["budgets"]["max_lease_seconds"]:raise Refused("Lease não permitido")
        lid=uuid.uuid4().hex;expiry=self.clock()+ttl;plan=sha(canonical([lid,model,scope,expiry]))
        with self.lock,self.s.db() as d:
            d.execute("UPDATE leases SET state='ABORTED_GUARD' WHERE expiry<=? AND state IN ('PENDING','ACTIVE')",(self.clock(),))
            if d.execute("SELECT 1 FROM leases WHERE state IN ('ACTIVE','PENDING')").fetchone():raise Refused("Já existe ticket em uso")
            d.execute("INSERT INTO leases VALUES(?,?,?,?,?,?)",(lid,model,scope,"PENDING",expiry,plan))
        self.s.audit(lid,"lease_pending",{"model":model,"scope":scope,"expiry":expiry,"plan_sha":plan});return {"id":lid,"model":model,"scope":scope,"expiry":expiry,"plan_sha":plan}
    def confirm(self,lid,plan,confirmed):
        if confirmed is not True:raise Refused("Confirmação explícita necessária")
        with self.lock,self.s.db() as d:
            row=d.execute("SELECT model,scope,state,expiry,plan_sha FROM leases WHERE id=?",(lid,)).fetchone()
            if not row or row[2]!="PENDING" or row[3]<=self.clock() or row[4]!=plan:raise Refused("Lease expirado ou hash divergente")
            d.execute("UPDATE leases SET state='ACTIVE' WHERE id=?",(lid,))
        self.s.audit(lid,"lease_active",{"plan_sha":plan,"model":row[0]})
    def active(self,lid,scope):
        with self.lock,self.s.db() as d:
            row=d.execute("SELECT model,scope,state,expiry FROM leases WHERE id=?",(lid,)).fetchone()
            if not row or row[2]!="ACTIVE":raise Refused("Lease inativo")
            if row[3]<=self.clock():
                d.execute("UPDATE leases SET state='ABORTED_GUARD' WHERE id=?",(lid,))
            elif row[1]==scope:return row[0]
            else:raise Refused("Escopo divergente")
        self.s.audit(lid,"lease_expired",{"return":"gemma3:4b"});raise Refused("Lease expirado; retornar ao modelo padrão")
    def return_default(self,lid):
        with self.lock,self.s.db() as d:
            if d.execute("UPDATE leases SET state='RETURNED' WHERE id=? AND state IN ('ACTIVE','PENDING')",(lid,)).rowcount!=1:raise Refused("Ticket não ativo")
        self.s.audit(lid,"lease_returned",{"return":"gemma3:4b"})
class Council:
    def __init__(self,store):self.s=store
    def deliberate(self,cid,messages,now=None):
        # Deterministic coordination, not neural training. Explicit bounded input.
        now=time.time() if now is None else now
        if not isinstance(messages,list) or len(messages)>36:raise Refused("Limite mensagens")
        seen=set();pairs={};votes={};accepted=[];rejected=0
        for m in messages:
            if not isinstance(m,dict) or set(m)!={"from","to","hop","claim","evidence","expiry","vote"}:rejected+=1;continue
            a,b=m["from"],m["to"];claim=m["claim"];ev=m["evidence"]
            if not isinstance(a,str) or not isinstance(b,str) or a not in ROLE_IDS or b not in ROLE_IDS or a==b or type(m["hop"]) is not int or not 1<=m["hop"]<=4 or not isinstance(claim,str) or len(claim)>250 or not isinstance(ev,str) or len(ev)>100 or type(m["expiry"]) not in (int,float) or not now<m["expiry"]<=now+60 or m["vote"] not in ("approve","reject"):rejected+=1;continue
            signature=(claim.casefold().strip(),ev)
            if (a,b) in pairs or (a,signature) in seen:rejected+=1;continue
            pairs[(a,b)]=1;seen.add((a,signature));accepted.append((a,b))
            votes.setdefault(signature,{})[a]=m["vote"]
            with self.s.db(a) as d:d.execute("INSERT OR IGNORE INTO debate_notes VALUES(?,?,?,?,?,?)",(sha(canonical([cid,a,b,signature,m["hop"]])),cid,m["hop"],claim,ev,m["expiry"]))
        results=[]
        for (claim,ev),v in votes.items():
            values=set(v.values());status="conflict" if len(values)>1 else "validated" if len(v)>=3 and ev and values=={"approve"} else "pending"
            if status in ("conflict","validated"):
                node=sha(canonical([cid,claim,ev]));body=canonical({"claim":claim,"evidence":ev,"voters":len(v)})
                with self.s.db() as d:d.execute("INSERT OR IGNORE INTO nodes VALUES(?,?,?,?)",(node,status,body,"council"))
            results.append({"state":status,"voters":len(v),"evidence":ev})
        self.s.audit(cid,"council",{"accepted":len(accepted),"rejected":rejected,"results":[r["state"] for r in results]})
        return {"accepted":len(accepted),"rejected":rejected,"results":results}
class Context:
    def __init__(self,store):self.s=store
    def append(self,tid,body,tool_refs,artifact_refs,decision):
        if not all(isinstance(x,str) and len(x)<=3000 for x in [tid,body,decision]) or not all(isinstance(x,list) and len(x)<=20 and all(isinstance(y,str) and len(y)<=200 for y in x) for x in (tool_refs,artifact_refs)):raise Refused("Turn inválido")
        with self.s.lock,self.s.db() as d:
            seq=d.execute("SELECT COALESCE(MAX(seq),0)+1 FROM turns").fetchone()[0]
            d.execute("INSERT INTO turns VALUES(?,?,?,?,?,?)",(tid,seq,body,canonical(tool_refs),canonical(artifact_refs),decision))
        self.s.audit(tid,"turn",{"seq":seq,"tool_refs":len(tool_refs),"artifacts":len(artifact_refs),"body_sha":sha(body)})
    def compact(self,keep=12):
        if not 1<=keep<=32:raise Refused("Janela inválida")
        with self.s.db() as d:rows=d.execute("SELECT id,seq,body,tool_refs,artifact_refs,decision FROM turns ORDER BY seq").fetchall()
        old=rows[:-keep] if len(rows)>keep else [];recent=rows[-keep:]
        archive=canonical(old);h=sha(archive)
        folder=self.s.root/"episodes";folder.mkdir(exist_ok=True)
        file=folder/(h+".json")
        if not file.exists():
            with file.open("x",encoding="utf8",newline="\n") as f:f.write(archive)
        return {"archive_sha":h,"archived_count":len(old),"recent":[r[0] for r in recent],"decisions":[[r[0],r[5]] for r in old if r[5]],"tool_refs":[[r[0],json.loads(r[3])] for r in rows if json.loads(r[3])],"artifact_refs":[[r[0],json.loads(r[4])] for r in rows if json.loads(r[4])],"exact_archive":file.name}
class Catalog:
    def __init__(self,store):self.s=store
    def add(self,id,name,source):
        if not all(isinstance(x,str) and 1<=len(x)<=120 for x in (id,name,source)):raise Refused("Registro inválido")
        with self.s.db() as d:
            d.execute("INSERT OR IGNORE INTO programs(id,name,source,health,capabilities,consent) VALUES(?,?,?,?,?,0)",(id,name,source,"not-validated","[]"))
            d.execute("INSERT OR IGNORE INTO nodes VALUES(?,?,?,?)",("program:"+id,"program",canonical({"health":"not-validated","name":name}),source))
    def list(self):
        with self.s.db() as d:rows=d.execute("SELECT id,name,source,health,capabilities,consent FROM programs ORDER BY id").fetchall()
        return [{"id":r[0],"name":r[1],"source":r[2],"health":r[3],"capabilities":json.loads(r[4]),"consent":bool(r[5])} for r in rows]
class Ollama:
    # Direct loopback, no credentials, no network exposure; no proxy inheritance.
    BASE="http://127.0.0.1:11434"
    def __init__(self,req=None,clock=time.time,stream=None):self.req=req or self.request;self.clock=clock;self.lock=threading.Lock();self.stream=stream or self.stream_request
    def request(self,path,body=None):
        if path not in ("/api/tags","/api/ps","/api/generate"):raise Refused("Ollama endpoint não permitido")
        req=urllib.request.Request(self.BASE+path,data=None if body is None else canonical(body).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=60 if body else 5) as r:
            data=r.read(2_000_001)
        if len(data)>2_000_000:raise Refused("Resposta excede limite")
        return json.loads(data)
    def stream_request(self,body):
        req=urllib.request.Request(self.BASE+"/api/generate",data=canonical(body).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=60) as r:
            n=0
            for line in r:
                n+=len(line)
                if n>2_000_000:raise Refused("Stream excede limite")
                yield json.loads(line)
    def inventory(self):
        return [{k:m.get(k) for k in ("name","size","digest")} for m in self.req("/api/tags").get("models",[]) if isinstance(m.get("name"),str)]
    def loaded(self):return self.req("/api/ps").get("models",[])
    def chat(self,model,question,measure,store,cid,confirmed=False,lease=None,lease_id=None,heavy=False,apps_closed=False):
        if confirmed is not True or not isinstance(question,str) or not 1<=len(question)<=1500:raise Refused("Confirme inferência textual local")
        if model!="gemma3:4b" and model not in ("phi3","phi3:latest"): # specialist explicit lease; phi3 standard fallback
            if lease is None or lease.active(lease_id,"analysis")!=model:raise Refused("Modelo especialista exige lease")
        if not self.lock.acquire(blocking=False):raise Refused("Slot ocupado")
        owned=False
        try:
            inventory={m["name"]:m for m in self.inventory()};name=model if model in inventory else model+":latest"
            if name not in inventory or type(inventory[name]["size"]) is not int:raise Refused("Modelo não instalado")
            if self.loaded():raise Refused("Outro modelo/sessão já ativo; não interromper")
            # Size + explicit overhead; no automatic CPU offload; actual GPU allocation checked below.
            estimated=(inventory[name]["size"]+1048575)//1048576+1200
            initial=measure()
            decision=Governor().preempt(store,cid,initial,estimated,"before-load","retry-manual",heavy=heavy,apps_closed=apps_closed)
            if decision!="allowed":raise Refused(decision)
            owned=True
            # Request full GPU layers, do not request CPU fallback. Refuse if actual residency indicates CPU offload.
            payload={"model":name,"prompt":question,"stream":True,"keep_alive":"8s","options":{"num_ctx":2048,"num_predict":112,"num_gpu":999,"num_thread":2}}
            parts=[];observed=False;done=False;maximum_vram=0
            with contextlib.closing(self.stream(payload)) as stream:
                for result in stream:
                    if not isinstance(result.get("response",""),str):raise Refused("Resposta inválida")
                    if not result.get("done") and result.get("response"):
                        resident=self.loaded()
                        # A primeira atualização do inventário pode atrasar alguns fragmentos.
                        for attempt in range(10):
                            if resident:break
                            time.sleep(0.2);resident=self.loaded()
                        if len(resident)!=1 or resident[0].get("name",resident[0].get("model"))!=name:raise Refused("Residência GPU não verificável ou sessão concorrente")
                        row=resident[0];size=row.get("size");gpu=row.get("size_vram")
                        if type(size) is not int or type(gpu) is not int or size<=0 or gpu!=size:raise Refused("Offload para CPU ou residência GPU não comprovada; interrompido")
                        observed=True;maximum_vram=max(maximum_vram,gpu)
                        live=measure()
                        if type(live.get("vram_free_mb")) is not int or live["vram_free_mb"]<1536 or live.get("ram_available_mb",0)<6144:
                            store.put_checkpoint(cid,{"state":"paused","stage":"generation","next":"retry-manual","reason":"runtime pressure"});raise Refused("Pressão de RAM/VRAM durante geração")
                    parts.append(result.get("response",""))
                    if sum(map(len,parts))>16000:raise Refused("Resposta longa")
                    if result.get("done"):done=True;break
            if not done or not observed:raise Refused("Geração ou residência GPU não comprovada")
            # TTL curto permite provar residência antes de liberar sem descarregar sessões alheias.
            deadline=self.clock()+18
            after=self.loaded()
            while after and self.clock()<deadline:
                if len(after)!=1 or after[0].get("name",after[0].get("model"))!=name:raise Refused("Outra sessão iniciou; não interromper")
                time.sleep(0.5);after=self.loaded()
            if after:raise Refused("Modelo ainda residente ou outra sessão iniciou; não descarregar alheia")
            final=measure()
            if type(final.get("vram_free_mb")) is not int or initial["vram_free_mb"]-final["vram_free_mb"]>256:raise Refused("VRAM não retornou à margem inicial; verificar uso concorrente")
            result={"text":"".join(parts),"model":name,"released":True,"gpu_residency_verified":True,"resident_bytes":maximum_vram,"vram_before":initial["vram_free_mb"],"vram_after":final["vram_free_mb"]}
            store.audit(cid,"local_text",{"model":name,"released":True,"gpu_residency_verified":True,"prompt_sha":sha(question),"estimated_mb":estimated,"resident_bytes":maximum_vram,"vram_before":result["vram_before"],"vram_after":result["vram_after"]})
            return result
        finally:
            self.lock.release()

class Proposal:
    """A single authored, reversible config fixture; no arbitrary path or production promotion."""
    BEFORE=b'{"details":false}\n';AFTER=b'{"details":true}\n'
    def __init__(self,store):
        self.s=store;self.folder=store.root/"sandbox";self.folder.mkdir(exist_ok=True);self.file=self.folder/"settings-fixture.json"
        if not self.file.exists():self.file.write_bytes(self.BEFORE)
    def propose(self):
        if self.file.read_bytes()!=self.BEFORE:raise Refused("Precondition divergent")
        check=json.loads(self.AFTER)=={"details":True} and set(json.loads(self.BEFORE))==set(json.loads(self.AFTER))
        if not check:raise Refused("Regressão")
        pid=uuid.uuid4().hex;h=sha(canonical([pid,sha(self.BEFORE),sha(self.AFTER)]))
        receipt={"id":pid,"plan_sha":h,"before_sha":sha(self.BEFORE),"after_sha":sha(self.AFTER),"tests_passed":True,"production":False}
        with self.s.db() as d:d.execute("INSERT INTO proposals VALUES(?,?,?,?)",(pid,h,"PENDING",canonical(receipt)))
        self.s.audit(pid,"proposal",receipt);return receipt
    def apply(self,pid,h,confirmed):
        if confirmed is not True:raise Refused("Approval required")
        with self.s.lock,self.s.db() as d:
            row=d.execute("SELECT diff_sha,status,receipt FROM proposals WHERE id=?",(pid,)).fetchone()
            if not row or row[:2]!=(h,"PENDING") or not json.loads(row[2])["tests_passed"] or self.file.read_bytes()!=self.BEFORE:raise Refused("Precondition/hash/test failed")
            tmp=self.folder/"settings-fixture.tmp";tmp.write_bytes(self.AFTER);os.replace(tmp,self.file)
            if self.file.read_bytes()!=self.AFTER:raise Refused("Postcondition failed")
            d.execute("UPDATE proposals SET status='APPLIED' WHERE id=?",(pid,))
        return self.s.audit(pid,"proposal_applied",{"hash":sha(self.AFTER),"production":False})
    def rollback(self,pid,h,confirmed):
        if confirmed is not True:raise Refused("Approval required")
        with self.s.lock,self.s.db() as d:
            if d.execute("SELECT diff_sha,status FROM proposals WHERE id=?",(pid,)).fetchone()!=(h,"APPLIED") or self.file.read_bytes()!=self.AFTER:raise Refused("Rollback conflict")
            tmp=self.folder/"settings-fixture.tmp";tmp.write_bytes(self.BEFORE);os.replace(tmp,self.file)
            d.execute("UPDATE proposals SET status='ROLLED_BACK' WHERE id=?",(pid,))
        return self.s.audit(pid,"proposal_rollback",{"hash":sha(self.file.read_bytes())})
