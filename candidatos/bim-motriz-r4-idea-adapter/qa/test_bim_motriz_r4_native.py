"""Synthetic QA of actual R3 source route/processor/fila and actual native CAIN gate.

Unrelated runtime constructor interfaces are explicitly stubbed; no motor source, user
data, existing catalog, or live profile is accessed. CAIN bridge JS matches official pins.
"""
import hashlib,json,tempfile,sys,pathlib,types,sqlite3,threading,urllib.request,urllib.error,time
from http.server import ThreadingHTTPServer
from unittest.mock import patch
if not getattr(sys,"frozen",False):sys.path.insert(0,str(pathlib.Path.cwd()))
from motriz.fila_experiencias import Fila,digest
from motriz.campanha_geracao import Campaign
from motriz.idea_service import IdeaHostProfile
from motriz import criativo,contrato
ROOT=pathlib.Path.cwd()
def forbid(*a,**k):raise AssertionError("forbidden motor execution/build")
def stub(name,**attrs):
 m=types.ModuleType("motriz."+name)
 for k,v in attrs.items():setattr(m,k,v)
 sys.modules[m.__name__]=m
 return m
class DB:
 def __init__(self):
  self.db=sqlite3.connect(":memory:",check_same_thread=False);self.db.row_factory=sqlite3.Row
  self.db.executescript("CREATE TABLE motores(slug,nome,categoria,origem,versao_ativa,estado); CREATE TABLE versoes(slug,versao,contrato,pasta);")
  for slug,name,inputs,outputs in [("civil-medida","Medida validada",[],[{"nome":"medida_validada","tipo":"numero"}]),("civil-resumo","Resumo medida validada",[{"nome":"medida_validada","tipo":"numero"}],[{"nome":"resumo","tipo":"numero"}])]:
   self.db.execute("INSERT INTO motores VALUES(?,?,?,?,?,?)",(slug,name,"validacao","proprio","1.0.0","ok"))
   self.db.execute("INSERT INTO versoes VALUES(?,?,?,?)",(slug,"1.0.0",json.dumps({"entradas":inputs,"saidas":outputs}),"motores/"+slug+"/1.0.0"))
  self.db.commit()
 def q(self,query,args=()):return [dict(r) for r in self.db.execute(query,args)]
class Workshop:
 def __init__(self,fab):self.fab=fab;self.fila=Fila(fab.dir_dados);self.bundle=pathlib.Path(fab.raiz)/"no-bundle"
 def _folder(self,*a):raise ValueError("no audited fixture package")
 def _verify(self,*a):raise ValueError("no audited fixture package")
class Gerador:
 def __init__(self,*a):pass
 def generate(self,*a):forbid()
def init_creative(self,fab):
 # Real suggest/inventory/bridge methods, synthetic catalog/no historical pool.
 self.fab=fab;self.root=pathlib.Path(fab.dir_dados)/"synthetic-cain";self.lock=threading.Lock();self.token="fixture-origin-token"
 self.manifest=criativo.read(criativo.A/"MANIFEST.json");self.verify_asset(criativo.A/"parents/pins.json");self.pins=criativo.read(criativo.A/"parents/pins.json");self.pool=[];self.poolmap={}
def main():
 stub("servico",Fabrica=object);stub("design");stub("janela");stub("geracao_r24",Gerador=Gerador)
 stub("supermotor_serial",Workshop=Workshop,STAGES=[],SUPER=None);stub("provas",rodar_provas=forbid)
 from motriz.servidor import criar
 from motriz import processador_fila
 # Fixture resource guard only; native planning gate still invokes real pinned CAIN bridge.
 resources=lambda:{"fixture_guard":True}
 with tempfile.TemporaryDirectory() as d,patch.object(criativo.Criativo,"__init__",init_creative),patch.object(criativo,"guard",resources),patch.object(processador_fila,"guard",resources),patch.object(contrato,"rodar",forbid),patch.object(criativo.Criativo,"build",forbid):
  root=pathlib.Path(d).resolve();data=root/"dados";data.mkdir();(root/"motores").mkdir()
  db=DB();fab=types.SimpleNamespace(raiz=str(root),dir_dados=str(data),dir_motores=str(root/"motores"),b=db)
  fila=Fila(data);records=[]
  for i in range(72):
   sid=digest(["synthetic-contract",i]);r=digest(["synthetic-receipt",i]);records.append({"sha256":sid,"receipt_sha256":r,"kind":"contract","label":"fixture_same_label" if i<2 else f"fixture_{i}","category":"validacao","origin":"proprio","authorized":True,"protected":False,"priority":65,"source_status":"generated" if i%2==0 else "extracted"})
  # One public/non-contract and one protected entry should not enter idea scope.
  public={**records[0],"sha256":digest(["public"]),"receipt_sha256":digest(["public-receipt"]),"origin":"publico"}
  metadata={**records[0],"sha256":digest(["metadata"]),"receipt_sha256":digest(["metadata-receipt"]),"kind":"metadata"}
  protected={**records[0],"sha256":digest(["protected"]),"receipt_sha256":digest(["protected-receipt"]),"protected":True}
  assert fila.ingest({"schema":"motriz-experience-inbox/1","records":[*records,public,metadata,protected]})["held_outside_scope"]==1
  head=fila.status()["head"];pins={r["sha256"]:r["receipt_sha256"] for r in [*records,public,metadata,protected]}
  campaign=Campaign(fila.root);campaign.data.update(enabled=True,status="ready",mode="series-r24",batch_size=1,max_batches=2,used_batches=1,deadline=time.time()-60,seeds=[7,8],consumed=[7]);campaign._save(campaign.path,campaign.data)
  before=fila.ledger.read_bytes();campaign_before=campaign.path.read_bytes();catalog_before=db.q("SELECT * FROM motores ORDER BY slug")
  descriptor={"schema":"motriz-structural-idea-descriptor/1","goal":"medida validada","scope":"general","purpose":"review civil numeric measure summary","source_metadata_sha256":digest(["fixture reviewed purpose and declared semantic contract"]),"authorization_scope":"own_static_metadata_only","link":{"from_slug":"civil-medida","from_version":"1.0.0","out_name":"medida_validada","to_slug":"civil-resumo","to_version":"1.0.0","in_name":"medida_validada","type":"numero","semantic":"validated abstract measurement","unit":"pontos"}}
  assert IdeaHostProfile.from_native_registry(fab) is None
  registry={"schema":"motriz-idea-authorization/1","confirmed":True,"scope":"metadata-only","pins":pins,"descriptors":{records[0]["sha256"]:descriptor}}
  registry["sha256"]=digest(registry)
  rp=fila.root/"idea-authorization.json";rp.write_text(json.dumps(registry,ensure_ascii=False),encoding="utf8")
  assert IdeaHostProfile.from_native_registry(fab).pins==pins
  srv=ThreadingHTTPServer(("127.0.0.1",0),criar(fab));srv.daemon_threads=True;threading.Thread(target=srv.serve_forever,daemon=True).start()
  base=f"http://127.0.0.1:{srv.server_port}";op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  path="/api/supermotor/processor/"
  def req(route,body=None,token="fixture-origin-token"):
   headers={}
   if body is not None:headers={"Origin":base,"Content-Type":"application/json","X-CAIN-CSRF":token}
   request=urllib.request.Request(base+path+route,data=json.dumps(body).encode() if body is not None else None,headers=headers,method="POST" if body is not None else "GET")
   try:
    with op.open(request,timeout=45) as resp:return resp.status,json.load(resp)
   except urllib.error.HTTPError as e:return e.code,json.load(e)
  def body(r):return {"confirmed":True,"candidate_id":r["sha256"],"native_receipt_sha256":r["receipt_sha256"],"expected_head":head}
  checks=[]
  def ck(label,condition):assert condition,label;checks.append(label)
  try:
 
   # BIM R4 native adapter QA, no real profile or production API.
   from bim_motriz_idea_adapter import Native,cycle,watch,grants,digest as bdigest
   from bim_objective_plan import decide
   stage=root/"bim-stage";stage.mkdir()
   def grant(r,i,complete=False,age=0):
    g={"schema":"bim-motriz-idea-grant/1","objective_id":f"civil-motor-{i}","candidate_id":r["sha256"],"native_receipt_sha256":r["receipt_sha256"],"confirmed":True,"scope":"metadata-only","purpose":"structural-idea-review","contract_complete":complete,"issued_at":time.time()-10-age,"expires_at":time.time()+100-age}
    return {**g,"sha256":bdigest(g)}
   g0,g1,g2,g3=grant(records[0],0),grant(records[1],1),grant(records[2],2),grant(records[3],3,True)
   ds={"schema":"bim-motriz-idea-objectives/1","objectives":[g0,g1,g2,g3,grant(records[4],4,age=200)]}
   (stage/"motriz-idea-objectives.json").write_text(json.dumps({**ds,"sha256":bdigest(ds)}),encoding="utf8")
   client=Native(base)
   class Count:
    def __init__(self, mode=None):self.calls=[];self.mode=mode
    def request(self,route,body=None,token=None):
     self.calls.append(route)
     if self.mode=="legacy" and route=="status":
      v=client.request(route);v.pop("nonexecutable_ideas",None);return v
     if self.mode=="race" and route=="status":
      v=client.request(route);v["queue"]["head"]="0"*64;return v
     if self.mode=="lost" and route=="propor-ideia-estrutural":
      client.request(route,body,token);raise OSError("synthetic lost response")
     if self.mode=="tamper" and route=="recibo-ideia-estrutural":
      v=client.request(route,body,token)
      if v.get("ticket"):v["ticket"]["published"]=True
      return v
     return client.request(route,body,token)
   ck("BIM grants only four valid",len(grants(stage))==4)
   c=Count("legacy");v=cycle(g0,fila.root,c,dispatch=True);ck("BIM legacy unavailable no write",v["state"]=="capability_missing" and c.calls==["status"])
   c=Count("race");v=cycle(g0,fila.root,c,dispatch=True);ck("BIM stale head no write",v["state"]=="stale_head" and c.calls==["status"])
   c=Count();v=cycle(g0,fila.root,c,dispatch=False);ck("BIM read-only preview no submit",v["state"]=="idea_ready" and "propor-ideia-estrutural" not in c.calls)
   c=Count("lost");v=cycle(g0,fila.root,c,dispatch=True);ck("BIM simulated lost reply reconcile",v["state"]=="unverified_reconcile" and c.calls.count("propor-ideia-estrutural")==1)
   c=Count();v=cycle(g0,fila.root,c,dispatch=True);ck("BIM recovery actual CAIN native no duplicate",v["state"]=="proposal_for_review" and "propor-ideia-estrutural" not in c.calls and v["objective_complete"] is False and v["objective_plan"]["next_action"]=="request_separate_native_review")
   c=Count();repeat=cycle(g0,fila.root,c,v,dispatch=True);ck("BIM durable plan historical no rerun",repeat["plan_sha256"]==v["plan_sha256"] and repeat["plan_historical"] and "planejar-ideia-estrutural" not in c.calls)
   c=Count("tamper");bad=cycle(g0,fila.root,c,dispatch=True);ck("BIM tampered receipt refused",bad["state"]=="unverified_reconcile" and "planejar-ideia-estrutural" not in c.calls)
   c=Count();ab=cycle(g1,fila.root,c,dispatch=True);ck("BIM semantic abstention no false completion",ab["state"]=="awaiting_semantic_contract" and ab["objective_plan"]["next_action"]=="request_semantic_descriptor" and not ab["objective_complete"])
   c=Count();complete=cycle(g3,fila.root,c,dispatch=True);ck("BIM full contract separate R3",complete["state"]=="contract_complete_r3_review_separate" and not c.calls)
   c=Count();g=grant(public,9);bad=cycle(g,fila.root,c,dispatch=True);ck("BIM public source HOLD",bad["state"]=="security_hold" and not c.calls)
   c=Count();bad=cycle(grant(records[0],22,age=200),fila.root,c,dispatch=True);ck("BIM expired grant denied",bad["state"]=="authorization_required" and not c.calls)
   qsave=fila.ledger.read_bytes();fila.transition(records[2]["sha256"],"hold",{"receipt_sha256":records[2]["receipt_sha256"],"reason":"fixture hold"});c=Count();hold=cycle(g2,fila.root,c,dispatch=True);ck("BIM held native row never dispatched",hold["state"]=="hold" and not c.calls);fila.ledger.write_bytes(qsave)
   c=Count();other=watch(stage,fila.root,c,{"objectives":{g0["objective_id"]:v,g1["objective_id"]:ab}},dispatch=True);ck("BIM one objective watcher dispatch and no completion",all(not x["objective_complete"] for x in other["objectives"].values()) and c.calls.count("propor-ideia-estrutural")<=1)
   original=fila.ledger.read_bytes();sid=records[5]["sha256"];r=records[5]["receipt_sha256"]
   fila.transition(sid,"selecionado",{"receipt_sha256":r});fila.transition(sid,"melhorado",{"receipt_sha256":r});fila.transition(sid,"testado",{"receipt_sha256":r,"factory_verified":True})
   c=Count();tested=cycle(grant(records[5],5),fila.root,c,dispatch=True);ck("BIM testado is observed not promoted",tested["state"]=="testado" and not tested["objective_complete"] and not c.calls);fila.ledger.write_bytes(original)
   backup=rp.read_bytes();raw=json.loads(backup);raw["pins"].pop(g0["candidate_id"]);rp.write_text(json.dumps(raw),encoding="utf8")
   c=Count();bad=cycle(g0,fila.root,c,dispatch=True);ck("BIM tampered host grant no dispatch",bad["state"]=="unverified_reconcile" and c.calls==["status"]);rp.write_bytes(backup)
   ck("BIM native queue and catalog unchanged",fila.ledger.read_bytes()==before and campaign.path.read_bytes()==campaign_before and db.q("SELECT * FROM motores ORDER BY slug")==catalog_before)
   proof={"passed":len(checks),"checks":checks,"native_fixture":True,"live_changes":False,"objective_complete":False,"proposal_state":v["state"],"abstention_state":ab["state"],"scope":"synthetic real local HTTP R4 Fila/Campaign/CAIN + BIM adapter; no material code"}
   (ROOT/"PROVA-BIM-MOTRIZ-R4.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf8")
   print(json.dumps(proof))
   return
  finally:srv.shutdown();srv.server_close();db.db.close()
if __name__=="__main__":main()
