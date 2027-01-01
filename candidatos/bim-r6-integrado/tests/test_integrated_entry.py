"""Integration probes use only synthetic files, no PC launch, no mic, no model."""
from pathlib import Path
import ast,hashlib,json,os,shutil,tempfile,time,types,sys,queue
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"reference"))
# Candidate v3 precedes original references for changed modules.
sys.path.insert(0,str(ROOT/"v3"))
sys.path.insert(0,str(ROOT/"ccs-chat-r4"))
import companion_chat
import companion_proactivity
import companion_model
from bim_ccs_chat_host import ActivitySource, watchdog_observation
import bim_ccs_chat_native as native
from test_bim_workspace_r6 import new_chat, native_registration_fixture
checks=[]
def ck(name,ok):
    assert ok,name;checks.append(name)
def synth_status(now=None):
    now=time.time() if now is None else now
    return {"schema":"bim-motriz-supervisor/1","updated":now,"pid":101,"enabled":True,"state":"running","ui_url":"http://127.0.0.1:50000",
        "resources":{"cpu_pct":30,"ram_gib":12,"e_free_gib":260},
        "mining":{"phase":"held","worker_state":"processing","pid":202,"directory_progress":[["complete",100],["pending",0],["protected_hold",3]],
            "file_status":[["pending",50,5000],["extracted",20,2000],["duplicate_extracted_reference",30,3000],["content_hold",2,200]],
            "watchdog":{"schema":"bim-mining-progress-watchdog/1","state":"review_no_progress","reason":"Amostras sem avanço, diagnóstico de fixture","observed_at":now,"actual_action":"none","approved_for_restart":False}},
        "motriz":{"phase":"completed","audited_pending":0,"queue_total":4,"queue_counts":{"descoberto":2,"hold":1,"publicado":1}}}
def write_json(p,obj):p.write_text(json.dumps(obj,ensure_ascii=True),encoding="utf-8")
def synthetic_stage(stage):
    stage.mkdir(parents=True,exist_ok=True);now=time.time();status=synth_status(now)
    write_json(stage/"status.json",status)
    write_json(stage/"duplicate-diagnosis.json",{"schema":"bim-duplicate-diagnosis/1","updated":now,"supervisor_pid":101,"source_changes":0,"files_opened":0,"removed":0,"hashes":0,"recursive":False,"phase":"transferred","transferred":True,"action":"handoff_to_dot","next_step":"transferred_to_dot"})
    write_json(stage/"megavisi-development.json",{"schema":"bim-megavisi-development/1","updated":now,"supervisor_pid":101,"phase":"held","security_detection_confirmed":True,"artifact_state":"missing","phase2_dispatch":False})
    write_json(stage/"companion-status.json",{"schema":"bim-companion/1","updated":now,"job_registry":[{"id":"lote50-e","title":"Mineração E","phase":"held"},{"id":"motriz-goal","title":"MOTRIZ","phase":"waiting_cycle_review"},{"id":"duplicate-images-e","title":"Duplicatas E","phase":"transferred"},{"id":"megavisi-development","title":"MegaVisi","phase":"held","detail":"Revisão técnica"}]})
    return status
def launcher_tests(root):
    local=root/"local";stage=local/"BIM"/"supervisao-motriz-v1"
    synthetic_stage(stage)
    package=local/"Programs"/"BIM"/"PROGRAMA"/"ccs-chat-r4";package.mkdir(parents=True)
    for name,sha in companion_chat.PINS.items():
        f=ROOT/"ccs-chat-r4"/name;ck("pin "+name,hashlib.sha256(f.read_bytes()).hexdigest()==sha);shutil.copyfile(f,package/name)
    c=companion_chat.command(stage,local=local,python=sys.executable)
    expected=[str(Path(sys.executable)),"-B",str(package/"bim_ccs_chat_native.py"),"--stage",str(stage),"--history",str(local/"BIM"/"ccs-chat-r2"/"history.json"),"--loaded-model"]
    ck("command mantém mesma entrada, stage e history",c==expected)
    # Exact original companion event body (read-only extracted AST), mocked launcher boundary.
    tree=ast.parse((ROOT/"reference"/"supervisor_companion.py").read_text(encoding="utf-8-sig"))
    branch=next(n for n in ast.walk(tree) if isinstance(n,ast.If) and ast.unparse(n.test)=="ev == 'chat'")
    code=compile(ast.Module(body=branch.body,type_ignores=[]),"<actual companion chat event>","exec")
    class Process:
        pid=555
        def poll(self):return None
    calls=[]
    obj=types.SimpleNamespace(qa=False,chat_process=None,ui_error=None,stage=stage,hover_leave=lambda:None)
    with patch.dict(os.environ,{"LOCALAPPDATA":str(local)}),patch.object(companion_chat.subprocess,"Popen",side_effect=lambda cmd,**kw:(calls.append(cmd) or Process())):
        fake_ctypes=types.SimpleNamespace(WINFUNCTYPE=lambda *a:lambda fn:fn)
        fake_w=types.SimpleNamespace(BOOL=1,HWND=2,LPARAM=3)
        fake_u=types.SimpleNamespace(EnumWindows=lambda fn,n:None)
        env={"self":obj,"open_chat":companion_chat.open_chat,"ctypes":fake_ctypes,"W":fake_w,"U":fake_u}
        exec(code,env);ck("evento real bolha -> mesmo command pinado",calls==[expected])
        exec(code,env);ck("evento bolha não abre segundo processo vivo",len(calls)==1)
    tray=(ROOT/"reference"/"companion_tray.py").read_text()
    ck("menu real mantém chat e painel separados no mesmo tray","Conversar com BIM" in tray and "Painel de supervisão" in tray and "'chat'" in tray and "'open'" in tray)
    # Refuse a divergent source and wrong stage, never try a different installation.
    f=package/"bim_ccs_chat_native.py";f.write_bytes(f.read_bytes()+b"\n# altered fixture")
    try:companion_chat.command(stage,local=local,python=sys.executable);ok=False
    except PermissionError:ok=True
    ck("pin modificado retido sem execução",ok)
    shutil.copyfile(ROOT/"ccs-chat-r4"/f.name,f)
    wrong=local/"other";wrong.mkdir()
    try:companion_chat.command(wrong,local=local,python=sys.executable);ok=False
    except PermissionError:ok=True
    ck("stage fora do escopo recusado",ok)
    # Same observation-only monitor; no launch of worker.
    import supervisor_monitor
    class Response:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def read(self,n):return (stage/"status.json").read_bytes()
    class Opener:
        def open(self,url,timeout):ck("monitor usa endpoint local validado",url=="http://127.0.0.1:50000/api/motriz-supervisor/status");return Response()
    with patch.object(supervisor_monitor.webbrowser,"open",side_effect=AssertionError("do not open browser")):
        ck("monitor localiza existente sem iniciar tarefa",supervisor_monitor.locate(stage/"status.json",sys.executable,match=lambda p,e:p==101,opener=Opener())=="http://127.0.0.1:50000")
def projection_tests(root):
    stage=root/"stage";status=synthetic_stage(stage)
    source=ActivitySource(stage,motriz_root=root/"no_motriz")
    with patch("bim_ccs_chat_host.diagnose_motriz",return_value={}):
        tasks={t.id:t for t in source()}
        ck("quatro tarefas observadas via ActivitySource real",set(tasks)=={"mining","motriz","duplicates","megavisi"})
        ck("watchdog HOLD traduzido sem falsa conclusão",tasks["mining"].state=="hold" and "Amostras sem avanço" in tasks["mining"].detail and not tasks["mining"].verified_complete)
        ck("MOTRIZ e D/V preservados",tasks["motriz"].state=="waiting_cycle_review" and tasks["duplicates"].state=="paused" and tasks["megavisi"].state=="hold")
        status["mining"]["watchdog"]["observed_at"]-=300;write_json(stage/"status.json",status)
        ck("diagnóstico vencido não vira status confirmado",next(t for t in source() if t.id=="mining").state=="unknown")
    # Exercise original Snapshot.rings and candidate projection, with stubs only
    # for the three independently validated receipt adapters and cycle calculator.
    status=synthetic_stage(stage)
    cycle=types.ModuleType("motriz_cycle");cycle.QUEUE_STATES=("descoberto","hold","publicado")
    cycle.project_cycle=lambda m,t:{"queue_counts":{"hold":1},"unresolved":3,"phase":"waiting_cycle_review"}
    duplicate=types.ModuleType("duplicate_proactivity");duplicate.projection=lambda r,status:("waiting_validation","transferência fixture")
    motriz=types.ModuleType("motriz_proactivity");motriz.project_receipt=lambda r,s:{"state":"waiting_cycle_review","detail":"ciclo fixture","next_step":"revisar"}
    mega=types.ModuleType("megavisi_task");mega.projection=lambda r,s:("held","recibo fixture V")
    (stage/"proactivity-r1").mkdir();(stage/"megavisi-r1").mkdir()
    write_json(stage/"motriz-proactivity.json",{"fixture":True});write_json(stage/"megavisi-r1"/"phase1-request.json",{"fixture":True})
    with patch.dict(sys.modules,{"motriz_cycle":cycle,"duplicate_proactivity":duplicate,"motriz_proactivity":motriz,"megavisi_task":mega}):
        import companion_metrics
        initial=companion_metrics.snapshot(status)
        ck("bolha original mostra atenção quando watchdog retém",initial.state=="error" and initial.mining=="held")
        projected=companion_proactivity.apply_proactivity(initial,status,stage)
        ck("watchdog não apaga os quatro anéis",len(projected.rings)==4 and projected.duplicates=="transferred" and projected.megavisi_phase=="held")
        status["mining"]["watchdog"]["approved_for_restart"]=True
        ck("diagnóstico inconsistente não habilita projeções",companion_proactivity.apply_proactivity(initial,status,stage)==initial)
        status["mining"]["watchdog"]["approved_for_restart"]=False;status["updated"]-=300
        ck("status stale continua fail closed",companion_proactivity.apply_proactivity(initial,status,stage)==initial)
if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="bim-integrated-fixture-") as tmp:
        root=Path(tmp).resolve();launcher_tests(root);projection_tests(root)
    print(json.dumps({"schema":"bim-r6-entry-integration/1","checks":len(checks),"passed":checks,
        "actual_companion_event_ast":True,"real_companion_command":True,"watchdog_projection":True,
        "real_bubble_window":False,"production_writes":0,"real_worker_started":False},ensure_ascii=False))
