"""D29 native BIM conversation + D28 native workers + pinned CAIN HTTP.
Only synthetic assets and explicit lab scope. Optional real Ollama is separate.
"""
import argparse, contextlib, hashlib, importlib, json, os, sys, tempfile, threading, time, types
from pathlib import Path
from unittest.mock import patch

HOST_BLOBS = {"bim_gerente.py":"e985a54a3712daeb6c37c1d0071cd1f7d9a98d18",
              "bim_acoes.py":"cecfa2acc0f62933a3534114fde6ef502822f0fc",
              "bim_maestro.py":"ebe6a5cd8ef33f99598ca242e2cf64c2c54ee08d"}
CAIN_BLOBS = {"server.py":"fd2eae00e98d2309fa9dd92a0e04d53d86f5dbc3",
              "cognitive_store.py":"6219d09469928c436b678e4f30697c8d80ccdd74"}

def copy_pinned(source, dest, pins):
    dest.mkdir()
    for name, sha in pins.items():
        raw = (source/name).read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if actual != sha:
            raise ValueError("Source pin mismatch: " + name)
        (dest/name).write_bytes(raw)

def main(a):
    sys.path[:0] = [str(a.adapter_dir.resolve()), str((a.peer_root/"IMPETO/exemplos").resolve())]
    from triade_d22_lab import BASE, PEERS, Impeto, Portfolio, LocalWorker, rows, write_json, verified_observation, require, denied
    from triade_d23_lab import join
    from triade_d27_lab import ModelDouble, mission
    from impeto.events import EventSupervisor
    from impeto.gerente import GerenteHost, SOURCE, EVENT_TYPE
    from impeto.local_service import LocalEventService
    from bim_impeto_d29 import ManagerConversation

    @contextlib.contextmanager
    def native_gerente(source):
        guard = types.ModuleType("ollama_guard")
        guard.generation_slot = lambda: require(False,"BIM model inference not allowed in this fixture")
        guard.OllamaBusy = type("OllamaBusy",(Exception,),{})
        providers = types.ModuleType("bim_provedores")
        providers.OLLAMA = "http://127.0.0.1:1"
        with patch.dict(sys.modules, {"ollama_guard":guard, "bim_provedores":providers, "bim_agenda":None}), patch.object(sys,"path",[str(source), *sys.path]):
            g = importlib.import_module("bim_gerente")
            def forbidden(*_a,**_k):
                raise AssertionError("legacy/external route was invoked")
            g.bim_maestro.modelo_disponivel = lambda: None
            g.pasta_do_programa = lambda *_a,**_k: None
            g.escrever_pedido = forbidden
            g.garantir_consumo_fila = forbidden
            yield g

    def scenario(p, g, config, tag, expected=None, expected_source=None):
        p.mkdir()
        root = p/"fixtures"
        root.mkdir()
        root = root.resolve(strict=True)
        fixtures = {"a.txt":b"one\n","b.txt":b"one\ntwo\n","c.txt":b"one\ntwo\nthree\n","d.txt":b"four\n"}
        for name, data in fixtures.items():
            (root/name).write_bytes(data)
        m = mission("d29-"+tag)
        ecfg = {"mission":m, "db":str(p/"e.db"), "root":str(root)}
        adapter = "posix-readonly-d8"
        if os.name == "nt":
            sys.path.insert(0,str(PEERS/"EXECUTOR-UNIVERSAL/programa"))
            try:
                from executor_universal.windows_native import NativeWindows
                native = NativeWindows()
                handle, info = native.open_root(str(root),listing=True)
                try:
                    ecfg["windows_candidate"] = {"approved":True,"root_identity":list(info.identity),"profile":"dynamic-d28"}
                finally:
                    native.close(handle)
            finally:
                sys.path.pop(0)
            adapter = "windows-readonly-d28-candidate"
        write_json(p/"e.json",ecfg)
        e = LocalWorker("executor",PEERS/"EXECUTOR-UNIVERSAL/programa",p/"e.json",m)
        require(set(e.catalog()) == set(m["allowed_capabilities"]),"unexpected catalog")
        write_json(p/"x.json",{"mission":m,"db":str(p/"x.db"),"catalog":e.catalog()})
        x = LocalWorker("exegese",PEERS/"EXEGESE/programa",p/"x.json",m)
        trace = []
        def services(q):
            require(q==m,"mission changed")
            def execute(c):
                tid = c["task_id"]
                require(tid not in [t[0] for t in trace],"duplicate execution")
                result = e.execute(c)
                require(result[0]["adapter_id"]==adapter and verified_observation(c,*result),"unverified execution")
                trace.append((tid,c["inputs"].get("path"),result[0]["receipt_id"]))
                return result
            return x.translate,execute,e.lookup
        def factory():
            i = Impeto(p/"i.db")
            port = Portfolio(p/"port.db",i)
            return EventSupervisor(port),services,lambda:(port.close(),i.close())
        broker,_,close = factory()
        conversation = None
        try:
            broker.port.register("p",[m],approved=True,policy={"max_steps":5,"weights":[1]})
            broker.arm("gerente","p",{"mode":"signal","source":SOURCE,"event_type":EVENT_TYPE,"max_events":1,
                        "tick_limit":5,"quantum":1,"chunk_ticks":1},approved=True)
            service = LocalEventService(p/"service.db","s")
            service.configure(broker,"gerente",approved=True,interval_ms=15,max_polls=10,cain=config)
            # Ficha from real BIM Gerente's deterministic existing fallback.
            pedido = g.montar_pedido("Localizar arquivo de fixture com pelo menos três linhas. Pronto quando houver prova.",origem="bancada D29")
            require(pedido["sem_modelo"],"unexpected model call")
            host = GerenteHost(service,factory,pedido,m,approved=True)
            denied(lambda:ManagerConversation(g,host))
            conversation = ManagerConversation(g,host,approved=True)
            send = lambda txt: conversation.route({"text":txt})
            require(send("status")["activity"] is None,"ring before admission")
            require(send("execute powershell")["activity"] is None,"ungranted request admitted")
            require(send("Quero encontrar um arquivo")["phase"]=="clarify","clarification absent")
            require(send("4 linhas")["activity"] is None,"unapproved criterion admitted")
            review = send("3 linhas")
            require(review["review"] == host.review() and review["activity"] is None,"review mismatch")
            require(send("sim")["activity"] is None,"generic confirmation admitted")
            require(send("confirmo impeto?")["activity"] is None,"question admitted")
            require(send("confirmo impeto")["activity"] is None,"immediate echo admitted")
            require(send("não")["activity"] is None,"cancel admitted")
            require(send("Quero encontrar um arquivo com 3 linhas")["phase"]=="review","second review missing")
            time.sleep(2.1)
            admission = send("confirmo impeto")
            require(admission["activity"] is not None,"activity not created by real Gerente admission")
            require(admission["activity"]["ring"] in ("cyan","pulse_green"),"invalid active ring")
            join(service,"finished")
            result = send("status")
            require(result["status"]=="completed" and result["activity"]["ring"]=="pulse_green","verified completion absent")
            r = host.status()["event"]["mission"]["report"]
            require(r["discovery"]["found_path"] == "c.txt","target not verified")
            count = len(trace)
            require(count == len(rows(p/"e.db","SELECT * FROM receipts")) == len(rows(p/"x.db","SELECT * FROM interpretations")),"proof/translation count")
            require(len(rows(p/"port.db","SELECT * FROM activations"))==1,"multiple activations")
            require(broker.report("gerente")["portfolio"]["budget"]["reserved_steps"]==count,"budget mismatch")
            sources = result["activity"]["replans"]
            if expected is not None:
                require(count==expected and sources==[expected_source]*(expected-2),"unexpected CAIN replan")
            repeat = send("confirmo impeto")
            require(repeat["activity"]==result["activity"] and len(trace)==count,"replay created work")
            require(all((root/n).read_bytes()==v for n,v in fixtures.items()),"fixture changed")
            return {"scenario":tag,"adapter":adapter,"actual_gerente_route":True,"objective_verified":True,
                    "clarification":True,"specific_confirmation":True,"legacy_queue_not_called":True,
                    "activity_created_after_admission":True,"green_only_from_receipts":True,
                    "receipts":count,"translations":count,"reservations":count,"activation_count":1,
                    "found":"c.txt","replan_sources":sources,"files_unchanged":True}
        finally:
            if conversation: conversation.close(approved=True)
            close()

    with tempfile.TemporaryDirectory(prefix="bim-d29-synthetic-") as td:
        base=Path(td)
        copy_pinned(a.host_dir,base/"host",HOST_BLOBS)
        copy_pinned(a.cain_dir,base/"cain",CAIN_BLOBS)
        sys.path.insert(0,str(base/"cain"))
        try:
            server=importlib.import_module("server")
        finally:
            sys.path.pop(0)
        model = ModelDouble() if a.model_double else None
        with contextlib.ExitStack() as stack:
            g=stack.enter_context(native_gerente(base/"host"))
            stack.enter_context(patch.object(server,"DATA",base/"isolated-cain-memory"))
            stack.enter_context(patch.object(server.Handler,"log_message",lambda *a:None))
            if model is not None:
                stack.enter_context(patch.object(server,"ollama",model))
            else:
                # No startup/download. Real Ollama must already be ready and have the explicitly selected model.
                tags=server.ollama("/api/tags",timeout=3)
                require(any(x.get("name")==a.model for x in tags.get("models",[])),"selected Ollama model not available")
            http=server.make_server()
            thread=threading.Thread(target=http.serve_forever,daemon=True)
            thread.start()
            try:
                config={"port":http.server_port,"instance":http.instance_id,
                        "model":"fixture-model" if model else a.model,"timeout":3 if model else 20}
                results=[scenario(base/"valid",g,config,"valid",3 if model else None,"proposal_accepted" if model else None)]
                if model:
                    model.answer='["../../outside",0,1]'
                    results.append(scenario(base/"bad",g,config,"invalid",4,"proposal_rejected"))
                require(not server.DATA.exists(),"CAIN memory written")
                return {"schema":"bim-d29-lab/1","native_platform":os.name,"real_cain_http":True,
                        "ollama_simulated":bool(model),"bim_gerente_model":"existing deterministic fallback (no BIM inference)",
                        "cain_memory_unchanged":True,"host_blobs":HOST_BLOBS,"cain_blobs":CAIN_BLOBS,
                        "scenarios":results,"production_changed":False,"homologated":False}
            finally:
                http.shutdown()
                http.server_close()
                thread.join(5)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--allow-lab",action="store_true")
    cli.add_argument("--peer-root",type=Path,required=True)
    cli.add_argument("--host-dir",type=Path,required=True)
    cli.add_argument("--cain-dir",type=Path,required=True)
    cli.add_argument("--adapter-dir",type=Path,required=True)
    m=cli.add_mutually_exclusive_group(required=True)
    m.add_argument("--model-double",action="store_true")
    m.add_argument("--model")
    args=cli.parse_args()
    if not args.allow_lab: cli.error("explicit isolated lab required")
    print(json.dumps(main(args),ensure_ascii=True,indent=2))
