"""Read-only project catalogue from the verified optional native RIP adapter.
No shell, arbitrary path, executable import, project content or old conversation.
"""
import json,os,re,time,subprocess,threading

# The ONLY script evaluated by the pinned Node executable. Arguments are supplied
# by the trusted NativeRIP installed adapter, not by the user/composer/model.
EVENTS_SCRIPT = "const x=require(process.argv[1]);process.stdout.write(JSON.stringify(x.events(process.argv[2])));"

class NativeCatalogAdapter:
    def __init__(self,native,now=time.monotonic):
        from bim_new_project_intake import NativeRIP
        if not isinstance(native,NativeRIP):raise ValueError("adaptador nativo não reconhecido")
        self.native=native;self.now=now;self.last=None;self.cached=[];self.lock=threading.RLock();self.schedule=threading.Lock();self.inflight=False;self.published=[];self.published_at=None
    def __call__(self):
        # UI never waits for a Node hash or subprocess. Within 60s only the
        # last verified projection is displayed; subsequent polls recheck.
        with self.schedule:
            if not self.inflight:
                self.inflight=True
                threading.Thread(target=self._publish,daemon=True).start()
            age=self.now()-self.published_at if self.published_at is not None else float("inf")
            return list(self.published) if 0<=age<=60 else []
    def _publish(self):
        try:rows=self.read_now()
        except Exception:rows=[]
        with self.schedule:
            self.published=rows;self.published_at=self.now();self.inflight=False
    def read_now(self):
        from bim_new_project_intake import INTAKE_SHA,digest,require_plain_dir,validate,IntakeError
        n=self.native
        with self.lock:
            try:
                require_plain_dir(n.profile);require_plain_dir(n.profile/"Projetos")
                ledger=n.profile/"admissoes-bim-v1"
                if not ledger.exists():self.cached=[];self.last=None;return []
                require_plain_dir(ledger)
                st=ledger.stat()
                # Avoid re-hashing large Node binary every 15 seconds if the registry
                # did not change; reverify periodically, immediately on ledger change.
                marker=(st.st_mtime_ns,st.st_size,n.module.stat().st_mtime_ns,n.node.stat().st_mtime_ns)
                now=self.now()
                if self.last and self.last[0]==marker and now-self.last[1]<60:
                    return list(self.cached)
                if digest(n.node)!=n.node_sha or digest(n.module)!=INTAKE_SHA:return []
                proc=n.runner([str(n.node),"-e",EVENTS_SCRIPT,str(n.module),str(n.profile)],
                    capture_output=True,text=True,encoding="utf-8",timeout=15,shell=False,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if proc.returncode or len(proc.stdout)>512000:return []
                if digest(n.module)!=INTAKE_SHA:return []
                rows=json.loads(proc.stdout)
                if not isinstance(rows,list) or len(rows)>128:return []
                out=[];seen=set()
                for row in rows:
                    try:
                        if not isinstance(row,dict) or row.get("origin")!="BIM":continue
                        raw=row.get("admission")
                        if not isinstance(raw,dict):continue
                        req=raw.get("request")
                        if not isinstance(req,dict) or set(req)!={"id","label","objective","security_hold"}:continue
                        if not re.fullmatch(r"[a-z][a-z0-9-]{2,63}",req.get("id","")) or type(req.get("security_hold")) is not bool:continue
                        validate(req["label"],req["objective"])
                        verified=n._verify(req,raw)
                        if verified!=raw or raw["project_id"] in seen:continue
                        seen.add(raw["project_id"])
                        out.append({"project_id":raw["project_id"],"label":req["label"],"state":raw["status"],
                            "receipt_id":raw["receipt_id"],"registered_in_rip":True,"receipt_verified":True,
                            "tasks":[{"id":req["id"],"label":"Revisão de "+req["label"],"state":raw["status"],
                                "detail":"Registro nativo confirmado para revisão "+("de segurança" if req["security_hold"] else "técnica")+". Desenvolvimento e execução não autorizados."}]})
                    except (OSError,ValueError,TypeError,KeyError,AttributeError,IntakeError):continue
                self.cached=out;self.last=(marker,now)
                return list(out)
            except (OSError,ValueError,TypeError,KeyError,AttributeError,IntakeError,subprocess.SubprocessError):
                self.cached=[];self.last=None
                return []

class ManagedCatalogAdapter:
    """Bounded background read of ProjectContext.jobs(), not the native observer itself.
    No native admission, provider, model, execution or transcript access.
    """
    def __init__(self,context_factory,now=time.monotonic,priority_loader=None):
        self.priority_loader=priority_loader
        self.factory=context_factory;self.now=now;self.lock=threading.Lock();self.inflight=False;self.published=[];self.published_at=None
    def __call__(self):
        with self.lock:
            if not self.inflight:
                self.inflight=True;threading.Thread(target=self._publish,daemon=True).start()
            age=self.now()-self.published_at if self.published_at is not None else float("inf")
            return list(self.published) if 0<=age<=30 else []
    def _publish(self):
        rows=[]
        try:
            # Fresh consumer validates native state/identity itself. This layer only supplies UI rows.
            context=self.factory()
            values=context.jobs()
            if isinstance(values,list) and len(values)<=128:
                # Priority is a view only: still use only verified ProjectContext.jobs().
                # Any absent or malformed policy leaves the existing order unchanged.
                if self.priority_loader is not None:
                    try:
                        from bim_priority_policy import plan
                        values=plan(self.priority_loader(),values)["rows"]
                    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError):pass
                rows=[x for x in values if isinstance(x,dict) and x.get("managedReadOnly") is True]
        except Exception:pass
        with self.lock:
            self.published=rows;self.published_at=self.now();self.inflight=False
