"""RIP native UI and compiled tensor-pager admission contract only. No model load."""
import pathlib,sys,hashlib,json,threading,subprocess,os,urllib.request,urllib.error
W=pathlib.Path(__file__).resolve().parents[1];N=pathlib.Path(os.environ["BIM_NATIVE_PINS_ROOT"])
pins=json.loads((N/"provenance.json").read_text(encoding="utf8"))
for p in pins:
    name="new_api_server.py" if p["role"]=="api" else pathlib.Path(p["source"]).name
    assert hashlib.sha256((N/"source"/p["role"]/name).read_bytes()).hexdigest()==p["sha256"]
for part in ("rules","recipe","meta","api"):sys.path.insert(0,str(N/"source"/part))
from mre import MotorRegras,Regra,Observacao
from cognicao31 import plan
from receitas_v32 import replanejar
from new_api_server import LocalServer,Operation,object_schema
from weight_recipe import compile_contract,verify,sha,canonical
ref=(W/"project-fixture"/"weight-pager-recipe.json").read_bytes();H=sha(ref)
baseline=pathlib.Path(os.environ["BIM_BASELINE_REPORT"])
BASE=json.loads(baseline.read_text(encoding="utf8"));T=BASE["trials"][0];recipe=json.loads(ref)
assert BASE["model"]==recipe["model"]["name"] and BASE["model_size_bytes"]==recipe["model"]["size_bytes"] and len(BASE["trials"])==1 and T["requested_use_mmap"] is True and T["unload_verified"] is True and T["gpu_residency_min_ratio"] is None
assert T["sampled_peak_gpu_used_mib"]-T["pre"]["gpu"]["used_mib"]==recipe["baseline"]["gpu_increment_peak_mib"] and T["sampled_min_ram_available_mib"]==recipe["baseline"]["ram_min_mib"]
OP="bim.v3.weight-pager.contract.r2";jobs=[]
def run(inp,ctx):
    assert inp=={"recipe_sha256":H} and not ctx.cancel.is_set()
    native=MotorRegras();a=Regra("contract-only",((("fixed",True),("noexec",True)),),"permitir:editar",2,"validado")
    native.autorizar(a);assert native.decidir([a],[Observacao("fixed",True,"hash"),Observacao("noexec",True,"contract scope")],"editar")=="permitido"
    m=plan(goal="candidato",limited=True,budget=128);assert m["estado"]=="plano_simbolico" and "extrair_limitado" in m["passos"]
    steps=["identificar","isolar","compilar_contrato","testar_refusas","registrar_bloqueio"]
    rec=replanejar({"fatos":steps,"atual":dict.fromkeys(steps,False),"objetivo":{"registrar_bloqueio":True},"acoes":[{"nome":s,"requer":[steps[i-1]] if i else [],"impede":[],"acrescenta":[s],"remove":[],"custo":1} for i,s in enumerate(steps)],"bloqueadas":[],"max_expansoes":32})
    assert rec["estado"]=="plano_encontrado" and rec["passos"]==steps
    files=compile_contract(recipe);proof=verify(files);hashes={n:sha(s) for n,s in files.items()}
    jobs.append({"checks":proof["checks"],"native_steps":rec["passos"],"hashes":hashes,"baseline_report_sha":sha(baseline.read_bytes())})
    return {"schema":"bim.weight-pager.compile-result.r2","recipe_sha256":H,"files":files,"hashes":hashes,"tests":proof["passed"],"native_gate":True,"backend_available":False,"tensor_paging_proven":False,"physical_ab_verified":False,"original_recovered":False}
def traced(inp,ctx):
    try:return run(inp,ctx)
    except Exception:
        import traceback;traceback.print_exc();raise
op=Operation(OP,"Closed weight pager COMPATIBILITY contract only",object_schema({"recipe_sha256":{"type":"string","enum":[H]}}),traced,False,"no model execution")
server=LocalServer(0,operations=[op],scope=[OP]);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
def request(route,data=None,auth=True):
    h={"Content-Type":"application/json"}
    if auth:h["Authorization"]="Bearer "+server.token
    try:
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:"+str(server.server_port)+route,data=None if data is None else canonical(data).encode(),headers=h),timeout=5) as r:return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
try:
    assert request("/api/capabilities",auth=False)[0]==401
    assert request("/api/jobs",{"operation":OP,"input":{"recipe_sha256":"0"*64}})[0]==422
    assert request("/api/jobs",{"operation":OP,"input":{"recipe_sha256":H,"execute_model":True}})[0]==422
    env=dict(os.environ,RIP_BIM_PAGER_ENABLED="1",RIP_BIM_PAGER_PORT=str(server.server_port),RIP_BIM_PAGER_TOKEN=server.token,RIP_BIM_PAGER_HASH=H,RIP_BIM_PAGER_ROOT=str(W/"project-fixture"),RIP_BIM_WORKSPACE=str(W))
    exe=pathlib.Path(os.environ["BIM_ELECTRON"])
    proc=subprocess.run([str(exe),str(W/"rip"/"weight-ui.cjs"),"--disable-gpu","--disable-background-networking"],cwd=W,env=env,capture_output=True,text=True,encoding="utf8",errors="replace",timeout=95)
    print(proc.stdout,proc.stderr[:3000]);assert proc.returncode==0 and len(jobs)==1
    _,events=request("/api/events")
    output=W/"rip-profile-r5"/"userData"/"bim-v3-r2-pager-contract"
    assert {n:sha((output/n).read_bytes()) for n in jobs[0]["hashes"]}==jobs[0]["hashes"]
    proof={"ui":json.loads((W/"proof"/"rip-pager-ui.json").read_text(encoding="utf8")),"job":jobs[0],"native_pins":pins,"api_negative":[401,422,422],"api_events":[e.get("event") for e in events.get("events",[])],"model_executed":False,"tensor_paging_proven":False,"status":"blocked_no_compatible_tensor_backend; contract generated and logical gates verified"}
    (W/"proof"/"rip-pager-job.json").write_text(canonical(proof),encoding="utf8");print("PASS",sha((W/"proof"/"rip-pager-job.json").read_bytes()))
finally:server.shutdown();server.server_close();thread.join()
