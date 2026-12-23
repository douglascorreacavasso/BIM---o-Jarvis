"""Native RIP UI -> pinned New API -> native Regras/Metacog/Receitas -> schema compiler."""
import pathlib,sys,hashlib,json,threading,subprocess,os,urllib.request,urllib.error
W=pathlib.Path(__file__).resolve().parents[1]
N=pathlib.Path(os.environ["BIM_NATIVE_PINS_ROOT"])
pins=json.loads((N/"provenance.json").read_text(encoding="utf8"))
for p in pins:
    name="new_api_server.py" if p["role"]=="api" else pathlib.Path(p["source"]).name
    f=N/"source"/p["role"]/name
    assert hashlib.sha256(f.read_bytes()).hexdigest()==p["sha256"]
for part in ("rules","recipe","meta","api"):sys.path.insert(0,str(N/"source"/part))
from mre import MotorRegras,Regra,Observacao
from cognicao31 import plan
from receitas_v32 import replanejar
from new_api_server import LocalServer,Operation,object_schema
from bim_recipe import compile_recipe,validate,digest,canonical
ref=(W/"project-fixture"/"recipe.json").read_bytes();H=digest(ref)
OP="bim.v3.compile.r1";jobs=[]
def run(inp,ctx):
    assert inp=={"recipe_sha256":H} and not ctx.cancel.is_set()
    native=MotorRegras();a=Regra("closed",((("fixed",True),("sandbox",True)),),"permitir:editar",2,"validado")
    native.autorizar(a);assert native.decidir([a],[Observacao("fixed",True,"hash"),Observacao("sandbox",True,"scope")],"editar")=="permitido"
    m=plan(goal="candidato",limited=True,budget=128);assert m["estado"]=="plano_simbolico" and "extrair_limitado" in m["passos"]
    steps=["identificar","isolar","compilar","testar","registrar"]
    actions=[{"nome":s,"requer":[steps[i-1]] if i else [],"impede":[],"acrescenta":[s],"remove":[],"custo":1} for i,s in enumerate(steps)]
    rec=replanejar({"fatos":steps,"atual":dict.fromkeys(steps,False),"objetivo":{"registrar":True},"acoes":actions,"bloqueadas":[],"max_expansoes":32})
    assert rec["estado"]=="plano_encontrado" and rec["passos"]==steps
    files=compile_recipe(json.loads(ref));verification=validate(files);hs={n:digest(s.encode()) for n,s in files.items()}
    jobs.append({"hashes":hs,"verification":verification,"native_steps":rec["passos"],"metacognition":m["estado"]})
    return {"schema":"bim.v3.compile-result.r1","recipe_sha256":H,"files":files,"hashes":hs,"proof":verification,"native_gate":True,"activated":False}
def traced(inp,ctx):
    try:return run(inp,ctx)
    except Exception as e:
        import traceback; traceback.print_exc();raise
op=Operation(OP,"Closed BIM V3 schema recipe",object_schema({"recipe_sha256":{"type":"string","enum":[H]}}),traced,False,"sandbox only")
server=LocalServer(0,operations=[op],scope=[OP]);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
def request(url,data=None,auth=True):
    heads={"Content-Type":"application/json"}
    if auth:heads["Authorization"]="Bearer "+server.token
    try:
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:"+str(server.server_port)+url,data=None if data is None else canonical(data),headers=heads),timeout=5) as r:return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
try:
    assert request("/api/capabilities",auth=False)[0]==401
    assert request("/api/jobs",{"operation":OP,"input":{"recipe_sha256":"0"*64}})[0]==422
    assert request("/api/jobs",{"operation":OP,"input":{"recipe_sha256":H,"code":"invalid"}})[0]==422
    env=dict(os.environ,RIP_BIM_ENABLED="1",RIP_BIM_PORT=str(server.server_port),RIP_BIM_TOKEN=server.token,RIP_BIM_RECIPE_SHA=H,RIP_BIM_ROOT=str(W/"project-fixture"),RIP_BIM_WORKSPACE=str(W),RIP_BIM_PROFILE="rip-profile-r5")
    exe=pathlib.Path(os.environ["BIM_ELECTRON"])
    proc=subprocess.run([str(exe),str(W/"rip"/"bim-ui.cjs"),"--disable-gpu","--disable-background-networking"],cwd=W,env=env,capture_output=True,text=True,encoding="utf8",errors="replace",timeout=110)
    print(proc.stdout,proc.stderr[:3000]);assert proc.returncode==0 and len(jobs)==1
    _,events=request("/api/events")
    output=W/"rip-profile-r5"/"userData"/"bim-v3-r1-generated"
    assert {n:digest((output/n).read_bytes()) for n in jobs[0]["hashes"]}==jobs[0]["hashes"]
    proof={"ui":json.loads((W/"proof"/"rip-ui.json").read_text(encoding="utf8")),"job":jobs[0],"native_pins":pins,"api_negative":[401,422,422],"api_events":[e.get("event") for e in events.get("events",[])],"scope":"BIM schema R1 generated and verified by actual RIP candidate; no complete BIM claim"}
    (W/"proof"/"rip-job.json").write_bytes(canonical(proof));print("PASS",digest((W/"proof"/"rip-job.json").read_bytes()))
finally:server.shutdown();server.server_close();thread.join()
