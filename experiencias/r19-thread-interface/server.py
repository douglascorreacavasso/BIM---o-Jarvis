"""BIM V3 R1 isolated local UI, no startup registration or background capture."""
import pathlib,sys,os,json,threading,argparse,uuid,re
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from runtime import Store,Governor,telemetry,Lease,Council,Context,Catalog,Ollama,Proposal,MANIFEST,Refused,canonical,sha,HERE
SOURCE=HERE.parent/"conversa_orbital"
class App:
    def __init__(self,stage,catalog_path=None,inference=False,broker=None,measure=telemetry,manager_native_path=None,resume_queue=False,discussion_enabled=False,mini_enabled=False,resume_mini=False,cognitive_aux_root=None,r16_memory_path=None,r16_client=None,r162_triage=False,r163_triage=False):
        if resume_queue and resume_mini:raise Refused("Only one work pool may resume at startup")
        self.r16=None
        self.r162=None
        self.r163=None
        if r16_memory_path:
            root=HERE.parents[2].resolve();mp=pathlib.Path(r16_memory_path).resolve();sp=pathlib.Path(stage).resolve()
            if not manager_native_path or not discussion_enabled or not mp.is_relative_to(root) or not sp.is_relative_to(root):raise Refused("R16 candidate paths and manager/discussion required")
            from experience_r16 import Memory
            self.r16=Memory(mp,r16_client)
        if r162_triage:
            if self.r16 is None:raise Refused("R16.2 requires candidate R16 memory")
            from triage_r162 import Triage
            self.r162=Triage(self.r16)
        if r163_triage:
            if self.r16 is None:raise Refused("R16.3 requires candidate R16 memory")
            from triage_r163 import Triage
            self.r163=Triage(self.r16)
        self.s=Store(stage);self.manager=None;self.queue=None;self.profile_lock=None;self.discussion=None;self.mini=None;self.work_control_lock=threading.RLock();self.cognitive=None;self.cognitive_busy=False
        if manager_native_path:
            from manager_hub import ManagerHub
            from live_queue import LiveQueue,ProfileLock
            self.profile_lock=ProfileLock(self.s.root)
            try:
                self.manager=ManagerHub(self.s,manager_native_path)
                if self.r16:
                    self.manager.experience_hook=lambda:self.r16.sync_manager(self.s)
                    self.r16.sync_manager(self.s)
                self.queue=LiveQueue(self.manager,measure,auto_resume=resume_queue)
                if discussion_enabled:
                    from discussion import Discussion
                    self.discussion=Discussion(self.manager)
                if mini_enabled:
                    from mini_pool import MiniPool
                    self.mini=MiniPool(self.s,manager_native_path,measure,auto_resume=resume_mini)
                if cognitive_aux_root:self.cognitive=self.manager.open_cognitive(cognitive_aux_root,manager_native_path,measure)
            except Exception:
                if self.manager:self.manager.close()
                self.profile_lock.close()
                raise
        self.catalog=Catalog(self.s);self.lease=Lease(self.s);self.ctx=Context(self.s);self.proposal=Proposal(self.s);self.broker=broker or Ollama();self.measure=measure;self.inference=inference
        if catalog_path:
            records=json.loads(pathlib.Path(catalog_path).read_text(encoding="utf8"))
            if not isinstance(records,list) or len(records)>2000:raise ValueError("Catálogo excede limite")
            for p in records:self.catalog.add(p["id"],p["name"],p["source"])
    def weight_pager_status(self):
        p=HERE/"weight_pager"/"weight-pager-contract.json"
        source=HERE/"weight_pager"/"weight_pager_gate.py"
        if not p.exists() or not source.exists():return {"status":"blocked-no-contract","tensor_paging_proven":False}
        if sha(p.read_bytes())!="11c7cd0c40e2b5b45c7d933b5d619769b80529bb867935b13d631d28eae2650a" or sha(source.read_bytes())!="b47394e40aaec4d6588e673553d1cea7008b2aedff6882f27d21fde3f7813337":return {"status":"blocked-contract-integrity","tensor_paging_proven":False}
        c=json.loads(p.read_text(encoding="utf8"))
        return {"status":c["status"],"tensor_paging_proven":False,"original_recovered":False,"target_incremental_gpu_mib":c["budget"]["target_incremental_gpu_mib"],"baseline":c["baseline"],"execution_available":False}
    def get_state(self):
        try:models=self.broker.inventory()
        except (OSError,ValueError,Refused) as e:models=[];self.s.audit("inventory","inventory_error",{"type":type(e).__name__})
        programs=self.catalog.list()
        return {"models":[{"name":m["name"],"size":m["size"]} for m in models],"programs":programs,"program_count":len(programs),"manager_enabled":self.manager is not None,"discussion_enabled":self.discussion is not None,"mini_enabled":self.mini is not None,"cognitive_enabled":self.cognitive is not None,"r16_enabled":self.r16 is not None,"r162_enabled":self.r162 is not None,"r163_enabled":self.r163 is not None,"roles":MANIFEST["roles"],"resources":self.measure(),"controls":MANIFEST["controls"],"inference":self.inference,"weight_pager":self.weight_pager_status(),"adapter_status":{"triangle":"not-tested","new_api":"RIP schema candidate tested only","paging":"blocked-no-compatible-tensor-backend","media":"blocked-unverified-weights"}}
    def route(self,path,data):
        if not isinstance(data,dict):raise Refused("Contrato inválido")
        if path=="/api/r18/chat":return self.chat18.ask(data)
        if path=="/api/r163":
            if self.r163 is None:raise Refused("R16.3 triage disabled")
            action=data.get("action")
            if action=="register" and set(data)=={"action","tasks","confirmed"}:return self.r163.register(data["tasks"],data["confirmed"])
            if action=="prioritize" and set(data)=={"action","request","objective","budget","confirmed"}:return self.r163.prioritize(data["request"],data["objective"],data["budget"],data["confirmed"])
            raise Refused("R16.3 operation forbidden")
        if path=="/api/r162":
            if self.r162 is None:raise Refused("R16.2 triage disabled")
            action=data.get("action")
            if action=="register" and set(data)=={"action","tasks","confirmed"}:return self.r162.register(data["tasks"],data["confirmed"])
            if action=="prioritize" and set(data)=={"action","request","objective","budget","confirmed"}:
                # A local proposal only, not permission to execute. Bound requested budget explicitly.
                return self.r162.prioritize(data["request"],data["objective"],data["budget"],data["confirmed"])
            raise Refused("R16.2 operation forbidden")
        if path=="/api/r16":
            if self.r16 is None:raise Refused("R16 disabled")
            from planner_r16 import execute
            action=data.get("action");fields=set(data)
            if action=="plan" and fields=={"action","project","request","goal","event_ids","fact_ids","confirmed"}:
                if data["confirmed"] is not True:raise Refused("Explicit task approval required")
                ids=data["event_ids"];refs=self.discussion.references(ids)
                with self.s.db() as d:
                    for eid in ids:
                        row=d.execute("SELECT project,state FROM manager_events WHERE id=?",(eid,)).fetchone()
                        if not row or row!=(data["project"],"verified"):raise Refused("Project scope or verified state mismatch")
                cards=self.discussion.selected_cards(ids,data["fact_ids"])
                self.r16.sync_manager(self.s)
                return execute(self.r16,data["project"],data["request"],data["goal"],cards,confirmed=True)
            if action=="synthetic" and fields=={"action","project","request","goal","cards","confirmed"}:
                if not isinstance(data["project"],str) or not data["project"].startswith("fixture-") or not all(isinstance(c,dict) and str(c.get("event_id","")).startswith("fixture-") for c in data["cards"]):raise Refused("Only explicitly synthetic fixture namespace")
                result=execute(self.r16,data["project"],data["request"],data["goal"],data["cards"],confirmed=data["confirmed"])
                result["synthetic_only"]=True;return result
            if action=="feedback" and fields=={"action","project","request","verdict","confirmed"}:return self.r16.feedback(data["project"],data["request"],data["verdict"],data["confirmed"])
            if action=="rollback" and fields=={"action","recipe","confirmed"}:return self.r16.rollback(data["recipe"],data["confirmed"])
            raise Refused("R16 operation not allowed")
        if path=="/api/cognitive":
            if self.cognitive is None:raise Refused("Cognitive sidecar disabled")
            action=data.get("action")
            if action=="run" and set(data)=={"action","task","confirmed"}:
                with self.work_control_lock:
                    if self.cognitive_busy:raise Refused("Cognitive sidecar active")
                    if self.queue:
                        q=self.queue.status()
                        if q["mode"]=="running" or any(x["state"]=="running" for x in q["items"]):raise Refused("QA queue active")
                    if self.mini:
                        q=self.mini.status()
                        if q["mode"]=="running" or any(x["state"] in ("building","running") for x in q["items"]):raise Refused("Mini pool active")
                    self.cognitive_busy=True
                try:return self.cognitive.run(data["task"],data["confirmed"])
                finally:
                    with self.work_control_lock:self.cognitive_busy=False
            if action=="feedback" and set(data)=={"action","event_id","task_id","formula_step","meta_step","confirmed"}:
                return self.cognitive.feedback(data["event_id"],data["task_id"],data["formula_step"],data["meta_step"],data["confirmed"])
            raise Refused("Cognitive operation forbidden")
        if path=="/api/mini":
            if self.mini is None:raise Refused("Mini workers disabled")
            action=data.get("action")
            if action=="add" and set(data)=={"action","items","confirmed"}:return self.mini.add(data["items"],data["confirmed"])
            if action in ("start","pause","resume") and set(data)=={"action","confirmed"}:
                with self.work_control_lock:
                    if action in ("start","resume") and self.cognitive_busy:raise Refused("Cognitive sidecar active")
                    if action in ("start","resume") and self.queue:
                        q=self.queue.status()
                        if q["mode"]=="running" or any(x["state"]=="running" for x in q["items"]):raise Refused("QA queue active; mini pool waits")
                    return self.mini.control(action,data["confirmed"])
            if action=="cancel" and set(data)=={"action","confirmed","id"}:return self.mini.control(action,data["confirmed"],data["id"])
            if action=="reprioritize" and set(data)=={"action","confirmed","id","priority"}:return self.mini.control(action,data["confirmed"],data["id"],data["priority"])
            raise Refused("Mini operation forbidden")
        if path=="/api/discussion/review":
            if self.discussion is None or set(data)!={"turn_id","verdict","note","reviewer","confirmed"}:raise Refused("Discussion review disabled or invalid")
            return self.discussion.review(data["turn_id"],data["verdict"],data["note"],data["reviewer"],data["confirmed"])
        if path=="/api/discussion/facts":
            if self.discussion is None or set(data)!={"attachments","confirmed"}:raise Refused("Discussion attachment disabled or invalid")
            return self.discussion.attach(data["attachments"],data["confirmed"])
        if path=="/api/discussion/preview":
            if self.discussion is None or set(data)!={"text","event_ids","fact_ids","plan","confirmed"}:raise Refused("Discussion preview disabled or invalid")
            return self.discussion.preview_relations(data["text"],data["event_ids"],data["fact_ids"],data["plan"],data["confirmed"])
        if path=="/api/discussion":
            if self.discussion is None or set(data) not in ({"text","event_ids","fact_ids","confirmed"},{"text","event_ids","fact_ids","confirmed","mode"}):raise Refused("Discussion disabled or contract invalid")
            return self.discussion.answer(data["text"],data["event_ids"],data["fact_ids"],data["confirmed"],data.get("mode","relations"))
        if path=="/api/manager/queue":
            if self.queue is None:raise Refused("Queue disabled")
            action=data.get("action")
            if action=="add" and set(data)=={"action","items","confirmed"}:return self.queue.add(data["items"],data["confirmed"])
            if action in ("start","pause","resume") and set(data)=={"action","confirmed"}:
                with self.work_control_lock:
                    if action in ("start","resume") and self.cognitive_busy:raise Refused("Cognitive sidecar active")
                    if action in ("start","resume") and self.mini:
                        q=self.mini.status()
                        if q["mode"]=="running" or any(x["state"] in ("building","running") for x in q["items"]):raise Refused("Mini pool active; QA queue waits")
                    return self.queue.control(action,data["confirmed"])
            if action=="cancel" and set(data)=={"action","confirmed","id"}:return self.queue.control(action,data["confirmed"],data["id"])
            if action=="reprioritize" and set(data)=={"action","confirmed","id","priority"}:return self.queue.control(action,data["confirmed"],data["id"],data["priority"])
            raise Refused("Queue operation forbidden")
        if path=="/api/manager/qa":
            if self.manager is None:raise Refused("Gerência desabilitada")
            a=self.manager.allocation;action=data.get("action");fields=set(data)
            if action=="allocate" and fields=={"action","plan","confirmed"}:return a.allocate(data["plan"],data["confirmed"])
            if data.get("confirmed") is not True:raise Refused("Confirmação explícita necessária")
            if action=="start" and fields=={"action","id","confirmed"}:a.start_bim(data["id"]);return {"state":"running"}
            if action=="finish" and fields=={"action","id","event_id","confirmed"}:return a.finish_bim(data["id"],data["event_id"])
            if action=="root-result" and fields=={"action","id","proof_b64","proof_sha","confirmed"}:
                import base64
                if not isinstance(data["proof_b64"],str) or len(data["proof_b64"])>45000:raise Refused("Recibo root inválido")
                return a.record_root(data["id"],base64.b64decode(data["proof_b64"],validate=True),data["proof_sha"],True)
            if action=="feedback" and fields=={"action","id","reviewer","verdict","text","confirmed"}:return a.feedback(data["id"],data["reviewer"],data["verdict"],data["text"],True)
            raise Refused("Operação QA não permitida")
        if path=="/api/manager/ingest":
            if self.manager is None:raise Refused("Gerência de eventos desabilitada")
            if self.queue and self.queue.status()["mode"]=="running":raise Refused("Live queue active; add authorized item instead")
            if self.mini:
                q=self.mini.status()
                if q["mode"]=="running" or any(x["state"] in ("building","running") for x in q["items"]):raise Refused("Mini pool active; wait until boundary")
            if self.cognitive_busy:raise Refused("Cognitive sidecar active; wait until boundary")
            return self.manager.ingest_body(data)
        if path=="/api/compact" and data=={}:
            return self.ctx.compact()
        if path=="/api/lease":
            a=data.get("action");fields=set(data)
            if a=="prepare" and fields=={"action","model"}:
                inventory={x["name"]:x for x in self.broker.inventory()}
                model=data["model"];row=inventory.get(model)
                if not row or type(row.get("size")) is not int:raise Refused("Modelo ou tamanho não confirmado")
                fit=Governor().evaluate(self.measure(),(row["size"]+1048575)//1048576+1200)
                if fit!="allowed":raise Refused(fit)
                return self.lease.request(model,"analysis",120,inventory)
            if a=="confirm" and fields=={"action","id","hash","confirmed"}:self.lease.confirm(data["id"],data["hash"],data["confirmed"]);return {"state":"active"}
            if a=="return" and fields=={"action","id"}:self.lease.return_default(data["id"]);return {"state":"returned"}
        if path=="/api/proposal":
            a=data.get("action")
            if a=="prepare" and set(data)=={"action"}:return self.proposal.propose()
            if set(data)=={"action","id","hash","confirmed"} and a in ("apply","rollback"):
                h=getattr(self.proposal,a)(data["id"],data["hash"],data["confirmed"]);return {"state":"applied" if a=="apply" else "restored","receipt_sha":h}
        if path=="/api/text" and set(data)=={"text","model","lease_id","confirmed"}:
            if not self.inference:raise Refused("Inferência física ainda não homologada neste candidato. Nenhum modelo carregado.")
            if data["model"]!="gemma3:4b" and data["lease_id"] is None and data["model"] not in ("phi3","phi3:latest"):raise Refused("Modelo especialista requer ticket")
            cid=uuid.uuid4().hex
            result=self.broker.chat(data["model"],data["text"],self.measure,self.s,cid,confirmed=data["confirmed"],lease=self.lease,lease_id=data["lease_id"])
            self.ctx.append(cid,data["text"],[],[],"local response verified")
            return result
        raise Refused("Rota ou campos não permitidos")
    def web(self):
        a=self
        class H(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,status,raw,typ):
                self.send_response(status);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=(), display-capture=()");self.end_headers();self.wfile.write(raw)
            def json(self,status,obj):self.send(status,canonical(obj).encode(),"application/json")
            def do_GET(self):
                p=urlparse(self.path).path
                if p=="/api/r18/chat":
                    try:return self.json(200,a.chat18.status(parse_qs(urlparse(self.path).query).get("thread",[None])[0]))
                    except Refused as e:return self.json(400,{"error":str(e)})
                if p=="/api/r17/portfolio":
                    if a.r163 is None:return self.json(403,{"error":"R17 disabled"})
                    with a.r163.db() as c: rows=a.r163.current(c)
                    allowed=("id","project","title","status","priority","action","revision")
                    return self.json(200,{"proposal_only":True,"tasks":[{k:t[k] for k in allowed} for t in rows]})
                if p=="/api/r163":
                    if a.r163 is None:return self.json(403,{"error":"R16.3 triage disabled"})
                    return self.json(200,a.r163.status())
                if p=="/api/r162":
                    if a.r162 is None:return self.json(403,{"error":"R16.2 triage disabled"})
                    return self.json(200,a.r162.status())
                if p=="/api/r16":
                    if a.r16 is None:return self.json(403,{"error":"R16 disabled"})
                    return self.json(200,a.r16.stats())
                if p=="/api/cognitive":
                    if a.cognitive is None:return self.json(403,{"error":"Cognitive sidecar disabled"})
                    return self.json(200,a.cognitive.status())
                if p=="/api/mini":
                    if a.mini is None:return self.json(403,{"error":"Mini workers disabled"})
                    return self.json(200,a.mini.status())
                if p=="/api/discussion":
                    if a.discussion is None:return self.json(403,{"error":"Discussion disabled"})
                    return self.json(200,a.discussion.history())
                if p=="/api/manager/queue":
                    if a.queue is None:return self.json(403,{"error":"Queue disabled"})
                    return self.json(200,a.queue.status())
                if p=="/api/manager/status":
                    if a.manager is None:return self.json(403,{"error":"Gerência desabilitada"})
                    return self.json(200,a.manager.status())
                if p=="/api/state":
                    try:return self.json(200,a.get_state())
                    except Exception as e:return self.json(503,{"error":type(e).__name__})
                if p=="/baseline":
                    bytes_=(SOURCE/"index.html").read_bytes()
                    # Exact installed source pin; disable legacy runtime scripts. Only the visual shader is allowed.
                    baseline=bytes_.decode("utf8").replace('href="orbital.css?v=20261214-30"','href="/orbital.css"')
                    baseline=re.sub(r'<script[^>]*src="[^"]*"[^>]*></script>','',baseline)
                    baseline=baseline.replace("</body>",'<script src="/orbital_webgl.js"></script></body>')
                    return self.send(200,baseline.encode(),"text/html; charset=utf-8")
                files={"/conversation.js":(HERE/"conversation.js","text/javascript"),"/desktop.js":(HERE/"desktop.js","text/javascript"),"/bim-brand.svg":(HERE/"bim-brand.svg","image/svg+xml"),"/":(HERE/"index.html","text/html"),"/v3.css":(HERE/"v3.css","text/css"),"/v3.js":(HERE/"v3.js","text/javascript"),"/orbital.css":(SOURCE/"orbital.css","text/css"),"/orbital_webgl.js":(SOURCE/"orbital_webgl.js","text/javascript")}
                if p not in files:return self.json(404,{"error":"Rota inexistente"})
                f,t=files[p];return self.send(200,f.read_bytes(),t+"; charset=utf-8")
            def do_POST(self):
                origin="http://127.0.0.1:"+str(self.server.server_port)
                try:n=int(self.headers.get("Content-Length","0"))
                except ValueError:n=0
                if self.headers.get("Origin")!=origin or self.headers.get("X-BIM-UI")!="1" or self.headers.get("Content-Type")!="application/json" or not 1<=n<=(96000 if self.path in ("/api/r162","/api/r163") else 24000 if self.path=="/api/r16" else 80000 if self.path=="/api/cognitive" else 1400000 if self.path=="/api/mini" else 800000 if self.path=="/api/discussion/facts" else 2900000 if self.path=="/api/manager/queue" else 400000 if self.path=="/api/manager/ingest" else 48000 if self.path=="/api/manager/qa" else 8192):return self.json(403,{"error":"Origem ou contrato não permitido"})
                try:return self.json(200,a.route(urlparse(self.path).path,json.loads(self.rfile.read(n))))
                except (Refused,ValueError,KeyError,TypeError) as e:return self.json(409,{"error":str(e)})
                except Exception as e:
                    a.s.audit("route","controlled_error",{"type":type(e).__name__})
                    return self.json(503,{"error":"Falha controlada: "+type(e).__name__})
        self.http=ThreadingHTTPServer(("127.0.0.1",0),H);self.thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.thread.start();return "http://127.0.0.1:"+str(self.http.server_port)
    def close(self):
        self.http.shutdown();self.http.server_close();self.thread.join(3)
        if self.mini:self.mini.close()
        if self.queue:self.queue.close()
        if self.manager:self.manager.close()
        if self.profile_lock:self.profile_lock.close()
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--stage",required=True);ap.add_argument("--catalog");ap.add_argument("--manager-native");ap.add_argument("--resume-manager",action="store_true");ap.add_argument("--resume-queue",action="store_true");ap.add_argument("--discussion",action="store_true");ap.add_argument("--mini-workers",action="store_true");ap.add_argument("--resume-mini",action="store_true");ap.add_argument("--cognitive-aux");ap.add_argument("--r16-memory");ap.add_argument("--r16-client");ap.add_argument("--r162-triage",action="store_true");ap.add_argument("--r163-triage",action="store_true");args=ap.parse_args()
    p=pathlib.Path(args.stage).resolve()
    if p.exists() and not (args.resume_manager and args.manager_native and (p/"manager-hub-meta.json").is_file()):raise SystemExit("Use stage novo ou --resume-manager explícito em stage candidato marcado")
    if args.resume_manager and not p.exists():raise SystemExit("Stage de recuperação não encontrado")
    app=App(p,args.catalog,manager_native_path=args.manager_native,resume_queue=args.resume_queue,discussion_enabled=args.discussion,mini_enabled=args.mini_workers,resume_mini=args.resume_mini,cognitive_aux_root=args.cognitive_aux,r16_memory_path=args.r16_memory,r16_client=args.r16_client,r162_triage=args.r162_triage,r163_triage=args.r163_triage);print(app.web(),flush=True)
    try:input("Enter para encerrar: ")
    finally:app.close()
