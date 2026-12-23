"""R5 explicit finite read-only worklists. One worker; durable consent and checkpoints."""
import base64,json,time,threading,pathlib
from runtime import Refused,canonical,sha
from manager_hub import normalize,require,ID,MAX_EVIDENCE
TERMINAL={"verified","verified_failed","blocked","cancelled"}
class ProfileLock:
    """One candidate manager process per profile; OS releases lock on process exit."""
    def __init__(self,root):
        import os
        self.file=open(pathlib.Path(root)/"manager-runtime.lock","a+b")
        if self.file.tell()==0:self.file.write(b"1");self.file.flush()
        self.file.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:
            self.file.close();raise Refused("Profile already has active manager") from e
    def close(self):self.file.close()
class LiveQueue:
    def __init__(self,hub,measure,auto_resume=False):
        self.h=hub;self.s=hub.s;self.measure=measure;self.lock=threading.RLock();self.stop=threading.Event();self.wake=threading.Event()
        with self.s.db() as d:
            d.execute("PRAGMA secure_delete=ON")
            d.execute("CREATE TABLE IF NOT EXISTS live_batch(id INTEGER PRIMARY KEY CHECK(id=1), mode TEXT NOT NULL, starts INTEGER NOT NULL)")
            d.execute("INSERT OR IGNORE INTO live_batch VALUES(1,'idle',0)")
            d.execute("CREATE TABLE IF NOT EXISTS live_items(id TEXT PRIMARY KEY,priority INTEGER,ordinal INTEGER UNIQUE,deps TEXT,envelope TEXT,proof BLOB,fp TEXT,state TEXT,reason TEXT,ticket TEXT,receipt TEXT,started REAL,ended REAL)")
            d.execute("CREATE TABLE IF NOT EXISTS live_trace(seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT,id TEXT,ts REAL,detail TEXT)")
            for eid, in d.execute("SELECT id FROM live_items WHERE state='running'").fetchall():
                r=d.execute("SELECT state,ticket_id,result FROM manager_events WHERE id=?",(eid,)).fetchone()
                if r and r[0] in ("verified","verified_failed"):
                    result=json.loads(r[2]);self.finish(d,eid,r[0],"Recovered committed receipt",r[1],result["receipt_sha"])
                elif r:self.finish(d,eid,"blocked","Interrupted native event; no replay",r[1],None)
                else:self.finish(d,eid,"blocked","Interrupted before durable native receipt; no replay",None,None)
            mode=d.execute("SELECT mode FROM live_batch").fetchone()[0]
            if mode=="running":
                d.execute("UPDATE live_batch SET mode=?",( "running" if auto_resume else "paused",))
                self.trace(d,"restart",None,{"auto_resume":auto_resume,"no_replay":True})
        self.worker=threading.Thread(target=self.run,daemon=True);self.worker.start()
    def trace(self,d,kind,eid,detail={}):
        d.execute("INSERT INTO live_trace(kind,id,ts,detail) VALUES(?,?,?,?)",(kind,eid,time.time(),canonical(detail)))
    def finish(self,d,eid,state,reason,ticket=None,receipt=None):
        d.execute("PRAGMA secure_delete=ON")
        d.execute("UPDATE live_items SET state=?,reason=?,ticket=?,receipt=?,proof=NULL,ended=? WHERE id=?",(state,reason,ticket,receipt,time.time(),eid))
        self.trace(d,"terminal",eid,{"state":state,"reason":reason,"ticket":ticket,"receipt":receipt})
    def add(self,items,confirmed):
        require(confirmed is True,"Confirme armazenamento local temporario das provas autorizadas")
        require(type(items) is list and 1<=len(items)<=12,"Lista de 1 a 12 tarefas")
        prepared=[]
        for obj in items:
            require(type(obj) is dict and set(obj)=={"event","proof_b64","priority","depends_on"},"Contrato de tarefa invalido")
            e=normalize(obj["event"]);require(e["kind"]!="manager_receipt","Recibo anterior nao e nova tarefa")
            require(type(obj["priority"]) is int and 0<=obj["priority"]<=100,"Prioridade 0-100")
            deps=obj["depends_on"];require(type(deps) is list and len(deps)<=12 and len(set(deps))==len(deps) and all(isinstance(x,str) and ID.fullmatch(x) for x in deps),"Dependencias invalidas")
            require(isinstance(obj["proof_b64"],str) and len(obj["proof_b64"])<=350000,"Prova excede limite")
            raw=base64.b64decode(obj["proof_b64"],validate=True);require(1<=len(raw)<=MAX_EVIDENCE and sha(raw)==e["proof_sha256"],"Hash da prova invalido")
            prepared.append((e,raw,obj["priority"],deps,sha(canonical(obj))))
        with self.lock,self.s.db() as d:
            d.execute("BEGIN IMMEDIATE")
            rows=d.execute("SELECT id,fp,deps FROM live_items").fetchall(); known={r[0]:(r[1],json.loads(r[2])) for r in rows};new=[]
            for e,raw,p,deps,fp in prepared:
                eid=e["event_id"]
                if eid in known:require(known[eid][0]==fp,"ID conflitante");continue
                known[eid]=(fp,deps);new.append((e,raw,p,deps,fp))
            require(len(known)<=48 and sum(len(x[1]) for x in new)<=2*1024*1024,"Limite local da fila")
            visited=set()
            def visit(k,seen):
                require(k in known and k not in seen,"Dependencia ausente ou ciclo")
                if k in visited:return
                for dep in known[k][1]:visit(dep,seen|{k})
                visited.add(k)
            for k in known:visit(k,set())
            if new:d.execute("UPDATE live_batch SET mode='idle' WHERE mode='complete'")
            n=d.execute("SELECT COALESCE(MAX(ordinal),0) FROM live_items").fetchone()[0]
            for e,raw,p,deps,fp in new:
                n+=1;d.execute("INSERT INTO live_items VALUES(?,?,?,?,?,?,?,'pending','',NULL,NULL,NULL,NULL)",(e["event_id"],p,n,canonical(deps),canonical(e),raw,fp))
                self.trace(d,"added",e["event_id"],{"priority":p,"consent":True,"proof_sha":e["proof_sha256"]})
        self.wake.set();return self.status()
    def control(self,action,confirmed,eid=None,priority=None):
        require(confirmed is True,"Confirme controle da fila")
        with self.lock,self.s.db() as d:
            mode=d.execute("SELECT mode FROM live_batch").fetchone()[0]
            if action=="start":
                require(mode=="idle" and d.execute("SELECT 1 FROM live_items WHERE state='pending'").fetchone(),"Fila vazia ou ja iniciada")
                d.execute("UPDATE live_batch SET mode='running',starts=starts+1")
            elif action=="pause":require(mode=="running","Fila nao ativa");d.execute("UPDATE live_batch SET mode='paused'")
            elif action=="resume":require(mode=="paused","Fila nao pausada");d.execute("UPDATE live_batch SET mode='running'")
            elif action=="reprioritize":
                require(type(priority) is int and 0<=priority<=100 and isinstance(eid,str) and d.execute("SELECT 1 FROM live_items WHERE id=? AND state='pending'",(eid,)).fetchone(),"Only pending tasks can be reordered; priority 0-100")
                d.execute("UPDATE live_items SET priority=? WHERE id=?",(priority,eid))
            elif action=="cancel":
                require(isinstance(eid,str) and d.execute("SELECT 1 FROM live_items WHERE id=? AND state='pending'",(eid,)).fetchone(),"Somente tarefa pendente pode cancelar")
                self.finish(d,eid,"cancelled","Operator cancelled")
            else:raise Refused("Controle nao permitido")
            self.trace(d,action,eid,{"explicit":True,"priority":priority} if action=="reprioritize" else {"explicit":True})
        self.wake.set();return self.status()
    def run(self):
        while not self.stop.is_set():
            try:self.step()
            except Exception:
                with self.lock,self.s.db() as d:
                    d.execute("UPDATE live_batch SET mode='paused'");self.trace(d,"worker-paused",None,{"reason":"controlled failure"})
            self.wake.wait(.5);self.wake.clear()
    def step(self):
        with self.lock,self.s.db() as d:
            if d.execute("SELECT mode FROM live_batch").fetchone()[0]!="running":return
            if not d.execute("SELECT 1 FROM live_items WHERE state='pending'").fetchone():
                d.execute("UPDATE live_batch SET mode='complete'");self.trace(d,"complete",None);return
            r=self.measure()
            if type(r.get("ram_available_mb")) is not int or r["ram_available_mb"]<6144 or type(r.get("ts")) not in (int,float) or abs(time.time()-r["ts"])>10:
                d.execute("UPDATE live_batch SET mode='paused'");self.trace(d,"resource-paused",None,{"reason":"RAM floor or stale telemetry"});return
            states=dict(d.execute("SELECT id,state FROM live_items").fetchall())
            selected=None
            for row in d.execute("SELECT id,deps,envelope,proof FROM live_items WHERE state='pending' ORDER BY priority DESC,ordinal").fetchall():
                deps=json.loads(row[1])
                if any(states[k] in TERMINAL-{"verified"} for k in deps):self.finish(d,row[0],"blocked","Prerequisite failed or cancelled");continue
                if all(states[k]=="verified" for k in deps):selected=row;break
            if not selected:return
            eid,_,env,raw=selected;d.execute("UPDATE live_items SET state='running',started=? WHERE id=?",(time.time(),eid));self.trace(d,"dispatch",eid,{"worker":1})
        try:
            result=self.h.ingest(json.loads(env),raw,True)
            if result.get("state") in ("verified","verified_failed") and result.get("result") and result.get("ticket_id"):
                state=result["state"];reason="Existing receipt, no re-dispatch" if result.get("idempotent") else "Native read-only receipt";ticket=result["ticket_id"];receipt=result["result"]["receipt_sha"]
            else:state="blocked";reason="No completed receipt; no replay";ticket=result.get("ticket_id");receipt=None
        except Exception:
            state="blocked";reason="Verification rejected or timeout; no replay";ticket=None;receipt=None
        with self.lock,self.s.db() as d:self.finish(d,eid,state,reason,ticket,receipt)
    def status(self):
        with self.lock,self.s.db() as d:
            mode,starts=d.execute("SELECT mode,starts FROM live_batch").fetchone()
            items=[dict(zip(("id","priority","ordinal","deps","state","reason","ticket","receipt","started","ended"),r)) for r in d.execute("SELECT id,priority,ordinal,deps,state,reason,ticket,receipt,started,ended FROM live_items ORDER BY ordinal")]
            for r in items:r["deps"]=json.loads(r["deps"])
            trace=[{"seq":x[0],"kind":x[1],"id":x[2],"ts":x[3],"detail":json.loads(x[4])} for x in d.execute("SELECT * FROM live_trace ORDER BY seq")]
            return {"mode":mode,"starts":starts,"items":items,"trace":trace,"workers":1,"read_only":True,"model_calls":0,"raw_proofs_pending":d.execute("SELECT COUNT(*) FROM live_items WHERE proof IS NOT NULL").fetchone()[0]}
    def close(self):
        self.stop.set();self.wake.set();self.worker.join(15)
        require(not self.worker.is_alive(),"Worker still draining; do not close native API")
