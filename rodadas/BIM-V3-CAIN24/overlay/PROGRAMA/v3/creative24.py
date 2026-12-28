"""CAIN creative planning, explicitly local and proposal-only. Existing BIM executor not invoked."""
import pathlib,sqlite3,json,subprocess,shutil,threading,re,time,os,hashlib
from runtime import canonical,sha,Refused,HERE
from manager_hub import require,ID,HEX
from experience_r16 import receipt_ok
from neural24 import ColdNeural
A=HERE/'cain24'
GOALS={'review','coordination'}
LABELS={'prepare':'Revisar vínculo de evidência','route':'Mapear dependência para revisão','combine':'Consolidar proposta consultiva','verify':'Conferir plano para revisão humana'}
def gate_eval(n,row,depth=0):
    require(isinstance(n,dict) and depth<32,'AST inválida')
    if set(n)=={'op','v'} and n['op']=='const' and type(n['v']) is int and n['v'] in (0,1):return n['v']
    if set(n)=={'op','i'} and n['op']=='var' and type(n['i']) is int and 0<=n['i']<3:return (row>>n['i'])&1
    if set(n)=={'op','a','b'} and n['op']=='nand':return 1-(gate_eval(n['a'],row,depth+1)&gate_eval(n['b'],row,depth+1))
    raise Refused('AST fora do contrato')
def verify_assets():
    m=json.loads((A/'BIM-CAIN-MANIFEST.json').read_text(encoding='utf8'))
    require(isinstance(m,dict) and len(m)<100,'Manifesto CAIN')
    actual={p.relative_to(A).as_posix():sha(p.read_bytes()) for p in A.rglob('*') if p.is_file() and p.name!='BIM-CAIN-MANIFEST.json'}
    require(actual==m,'Integridade CAIN não confirmada')
def resources():
    import psutil
    ram=psutil.virtual_memory().available/2**30;cpu=psutil.cpu_percent(.5)
    require(ram>=10.5 and cpu<55,f'Aguardando recursos: {ram:.1f} GiB RAM / CPU {cpu:.1f}%')
    return {'ram_gib':round(ram,2),'cpu_pct':round(cpu,1)}
def planning_contract(project,request,goal,n,budget):
    # Every action is a typed simulated step, never executable or a delegated task.
    roles=[];flags=n if goal=='review' else 2*n
    state=[0]*(flags+2);limits=[1]*len(state);eq=lambda i:[i,1,1]
    def act(id,role,requires,assign):return {'id':id,'role':role,'requires':requires,'delta':[],'assign':assign}
    for i in range(n):roles.append(act(f'review-{i+1}','prepare',[],[[i,1]]))
    if goal=='coordination':
        for i in range(n):roles.append(act(f'map-{i+1}','route',[eq(i)],[[n+i,1]]))
    req=[eq(i) for i in range(n if goal=='review' else n,flags)] if goal=='coordination' else [eq(i) for i in range(n)]
    roles.append(act('draft-proposal','combine',req,[[flags,1]]))
    roles.append(act('human-review-gate','verify',[eq(flags)],[[flags+1,1]]))
    return {'version':3,'goal':'plan','id':'bim-'+sha(canonical([project,request]))[:24],'context':{'domain':'bim-coordination' if goal=='coordination' else 'bim-review','initial':state,'limits':limits,'target':[eq(flags+1)],'actions':roles,'horizon':len(roles)+1},'constraints':{'budget':budget,'alternatives':1}}
def check_plan(q,r):
    require(type(r.get('used')) is int and 0<=r['used']<=q['constraints']['budget'],'Orçamento de transições')
    require(r.get('status') in ('proposed','abstain_budget','abstain_no_verified_plan'),'Estado de planejamento')
    a=r.get('alternatives');require(type(a) is list and len(a)<=1 and bool(a)==(r['status']=='proposed'),'Formato de planos')
    c=q['context'];ops={x['id']:x for x in c['actions']};checks=[]
    for p in a:
        path=p.get('path');require(type(path) is list and len(path)<=c['horizon'] and len(set(path))==len(path),'Plano inválido/repetido')
        v=c['initial'][:];roles=[]
        for id in path:
            require(id in ops,'Ação não permitida');op=ops[id]
            require(all(lo<=v[i]<=hi for i,lo,hi in op['requires']),'Pré-condição não satisfeita')
            x=v[:]
            for i,z in op['assign']:x[i]=z
            require(x!=v and all(0<=z<=c['limits'][i] for i,z in enumerate(x)),'Transição fora do contrato')
            v=x;roles.append(op['role'])
        require(all(lo<=v[i]<=hi for i,lo,hi in c['target']) and v==p['state'] and roles==p['roles'] and len(path)==p['cost'],'Oracle BIM rejeitou caminho')
        checks.append({'path_sha':sha(canonical(path)),'state':v,'steps':len(path),'valid':True,'role_signature':sha(canonical(roles))})
    return checks
class Creative:
    def __init__(self,store):
        self.s=store;self.path=store.root/'cain24-projects.sqlite';self.lock=threading.Lock()
        with self.db() as d:
            d.executescript("""CREATE TABLE IF NOT EXISTS plans(project TEXT NOT NULL, request TEXT NOT NULL, input_sha TEXT NOT NULL, receipt TEXT NOT NULL UNIQUE, result TEXT NOT NULL, created REAL NOT NULL, PRIMARY KEY(project,request));
CREATE TABLE IF NOT EXISTS ratings(project TEXT NOT NULL,receipt TEXT NOT NULL,verdict TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(project,receipt));""")
            for t in ('plans','ratings'):
                for act in ('UPDATE','DELETE'):d.execute(f"CREATE TRIGGER IF NOT EXISTS c24_{t}_{act.lower()} BEFORE {act} ON {t} BEGIN SELECT RAISE(ABORT,'immutable'); END")
    def db(self):return sqlite3.connect(self.path,timeout=10)
    def projects(self):
        with self.s.db() as d:
            try:rows=d.execute('SELECT id,project,seq,state FROM manager_events ORDER BY project,seq LIMIT 500').fetchall()
            except sqlite3.OperationalError:return {'projects':[],'enabled':True}
        grouped={}
        for id,project,seq,state in rows:grouped.setdefault(project,[]).append({'id':id,'sequence':seq,'state':state})
        return {'projects':[{'id':k,'events':v} for k,v in grouped.items()],'enabled':True,'scope':'metadados de eventos; nenhuma leitura de arquivos externos'}
    def evidence(self,project,ids):
        require(type(project) is str and ID.fullmatch(project),'Projeto inválido')
        require(type(ids) is list and 1<=len(ids)<=4 and len(set(ids))==len(ids) and all(type(i) is str and ID.fullmatch(i) for i in ids),'Selecione 1 a 4 recibos únicos')
        result=[]
        with self.s.db() as d:
            for id in sorted(ids):
                e=d.execute('SELECT project,seq,proof_sha,state,result,ticket_id FROM manager_events WHERE id=?',(id,)).fetchone()
                require(e and e[0]==project,'Evento inexistente ou fora do projeto')
                if e[3]!='verified' or not e[4] or not e[5]:return None
                r=json.loads(e[4]);ticket=d.execute('SELECT event_id,receipt_sha,state FROM manager_tickets WHERE id=?',(e[5],)).fetchone()
                if not receipt_ok(r,e[2]) or not ticket or ticket!=(id,r.get('receipt_sha'),'completed'):return None
                result.append({'id':id,'sequence':e[1],'evidence_sha':e[2],'receipt_sha':r['receipt_sha']})
        return result
    def stored(self,project,request):
        with self.db() as d:return d.execute('SELECT input_sha,receipt,result FROM plans WHERE project=? AND request=?',(project,request)).fetchone()
    def attest(self,obj):
        receipt=obj.get('receipt')
        require(isinstance(receipt,str) and HEX.fullmatch(receipt) and sha(canonical({k:v for k,v in obj.items() if k!='receipt'}))==receipt,'Recibo local alterado')
    def save(self,project,req,input_sha,out):
        out['receipt']=sha(canonical(out))
        with self.db() as d:d.execute('INSERT INTO plans VALUES(?,?,?,?,?,?)',(project,req,input_sha,out['receipt'],canonical(out),time.time()))
        return out
    def local_gate(self,project,goal,n,budget):
        # Pair independent verified experimental and baseline proposals on exactly the same
        # evidence/goal/budget. Dedup evidence groups, require useful explicit preference,
        # never count a replay, guarded run or missing/abstained proposal as a gain.
        by={}
        with self.db() as db:
            rows=db.execute("SELECT p.result,r.verdict FROM plans p LEFT JOIN ratings r ON r.project=p.project AND r.receipt=p.receipt WHERE p.project=? ORDER BY p.created,p.request",(project,)).fetchall()
        for raw,verdict in rows:
            p=json.loads(raw);self.attest(p)
            if p.get("goal")!=goal or len(p.get("references",[]))!=n or p.get("budget")!=budget or p.get("mode") not in ("adaptive","legacy"):continue
            key=sha(canonical([p["goal"],p["references"],p["budget"]]))
            group=by.setdefault(key,{})
            # First immutable observation per mode and group; never cherry-pick repetitions.
            group.setdefault(p["mode"],(p,verdict))
        pairs=[g for g in by.values() if {"adaptive","legacy"}<=set(g)]
        positive=0;bad=0;base_work=0;adaptive_work=0
        for g in pairs:
            a,rating=g["adaptive"];b,_=g["legacy"]
            ok=a["status"]==b["status"]=="proposed" and len(a["checks"])==len(b["checks"])==1 and a["checks"][0]["steps"]<=b["checks"][0]["steps"] and a["used"]<=.85*b["used"] and rating=="useful"
            if ok:positive+=1
            else:bad+=1
            base_work+=b["used"];adaptive_work+=a["used"]
        return {"eligible":positive>=3 and bad==0 and base_work>0 and adaptive_work<=.85*base_work,"distinct_pairs":len(pairs),"positive":positive,"not_qualified":bad,"base_work":base_work,"adaptive_work":adaptive_work,"policy":"3+ distinct verified matched evidence groups; 15%+ saving, no worse steps or negative/missing preference; scope project/goal/count/budget."}
    def plan(self,d):
        require(set(d)=={'action','project','request','goal','event_ids','mode','budget','confirmed'} and d['confirmed'] is True,'Confirme o planejamento exclusivamente consultivo.')
        project,req,goal,ids,mode,budget=(d[k] for k in ('project','request','goal','event_ids','mode','budget'))
        require(type(req) is str and ID.fullmatch(req) and goal in GOALS and mode in ('adaptive','legacy','guarded') and type(budget) is int and 16<=budget<=1000,'Contrato de planejamento')
        ev=self.evidence(project,ids);input_sha=sha(canonical([project,goal,sorted(ids),mode,budget,ev]))
        old=self.stored(project,req)
        if old:
            require(old[0]==input_sha,'Pedido repetido com evidência ou parâmetros diferentes')
            out=json.loads(old[2]);self.attest(out);return {'idempotent':True,'record':out}
        base={'schema':'bim.cain24.plan/1','project':project,'request':req,'goal':goal,'mode':mode,'event_ids':sorted(ids),'references':ev or [],'input_sha':input_sha,'proposal_only':True,'dispatch_executed':False,'commands_executed':False,'external_actions':False,'model_calls':0,'weights_changed':False,'training':False}
        if ev is None:return {'idempotent':False,'record':self.save(project,req,input_sha,{**base,'status':'abstain_evidence','reason':'Recibo não verificado ou importado sem prova independente.','alternatives':[],'checks':[],'used':0,'budget':budget})}
        verify_assets();res=resources();q=planning_contract(project,req,goal,len(ev),budget);node=shutil.which('node.exe' if os.name=='nt' else 'node')
        if not node:return {'idempotent':False,'record':self.save(project,req,input_sha,{**base,'status':'abstain_engine','reason':'Node.js não disponível; CAIN R19 e planejador não executados.','alternatives':[],'checks':[],'used':0,'budget':budget})}
        version=subprocess.run([node,'--version'],capture_output=True,text=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));m=re.match(r'v(\d+)\.(\d+)',version.stdout.strip());require(m and (int(m[1]),int(m[2]))>=(22,15),'Node.js 22.15+ requerido')
        gate_local=self.local_gate(project,goal,len(ev),budget) if mode=='guarded' else None
        effective='adaptive' if mode=='adaptive' or (gate_local and gate_local['eligible']) else 'legacy'
        memory=json.loads((A/'calibration.json').read_text(encoding='utf8')) if effective=='adaptive' else {}
        # Only the fixed local symbolic engine; no user input can select executable, shell or command.
        body={'mode':effective,'request':q,'memory':memory,'flags':{'authorized':True,'verified':True,'proposalOnly':True}}
        r=subprocess.run([node,'--permission','--allow-fs-read='+str(A),str(A/'bim-bridge.cjs')],input=canonical(body),capture_output=True,text=True,encoding='utf8',errors='replace',timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
        try:response=json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:raise Refused('CAIN não respondeu; nenhuma ação executada')
        require(r.returncode==0 and response.get('ok') is True,'CAIN recusou contrato; sem fallback fora do orçamento')
        g=response['gate'];require(g['mask']==128 and all(gate_eval(g['ast'],row)==int(row==7) for row in range(8)),'R19 gate não comprovado')
        x=response['result'];checks=check_plan(q,x)
        # Re-read evidence at completion; if changed, refuse rather than store stale plan.
        require(self.evidence(project,ids)==ev,'Evidência mudou durante planejamento')
        # Neural inspection is optional consultative metadata only; no gating, action dispatch or model training.
        try:
            neural=ColdNeural(self.s.root,A).inspect(node,project,q,ev,x,checks)
        except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError,KeyError,TypeError):
            neural={'schema':'bim.cain24.neural-cold/2','status':'unavailable','weights_changed':False,'training':False,'influences_plan':False}
        signatures=[z['role_signature'] for z in checks];seen=set()
        with self.db() as db:
            for (raw,) in db.execute('SELECT result FROM plans WHERE project=?',(project,)):
                p=json.loads(raw);self.attest(p)
                if p.get('goal')==goal:seen.update(z['role_signature'] for z in p.get('checks',[]))
        return {'idempotent':False,'record':self.save(project,req,input_sha,{**base,'status':x['status'],'route':('legacy_no_local_evidence' if mode=='guarded' and effective=='legacy' else x.get('route')),'local_gate':gate_local,'effective_mode':effective,'alternatives':x['alternatives'],'checks':checks,'used':x['used'],'budget':budget,'gate_r19':{'method':g['method'],'used':g['used'],'verified_rows':8},'method_program':x.get('method_program',[]),'resources':res,'neural_cold':neural,'novel_within_project':bool(signatures and any(z not in seen for z in signatures)),'novelty_scope':'assinatura estrutural de papéis no mesmo projeto/objetivo; não novidade global','feedback_scope':'preferência append-only por projeto; calibração e pesos intactos'})}
    def resume(self,d):
        require(set(d)=={'action','project','receipt','confirmed'} and d['confirmed'] is True,'Confirme retomada de consulta')
        with self.db() as db:r=db.execute('SELECT result FROM plans WHERE project=? AND receipt=?',(d['project'],d['receipt'])).fetchone()
        require(r,'Recibo inexistente neste projeto')
        p=json.loads(r[0]);self.attest(p)
        require(p['status']=='proposed' and self.evidence(p['project'],p['event_ids'])==p['references'],'Recibo obsoleto ou sem proposta; reavalie.')
        return {'record':p,'resumed_read_only':True,'new_search':False,'dispatch_executed':False}
    def rate(self,d):
        require(set(d)=={'action','project','receipt','verdict','confirmed'} and d['confirmed'] is True and d['verdict'] in ('useful','not_useful'),'Feedback inválido')
        with self.db() as db:
            r=db.execute('SELECT result FROM plans WHERE project=? AND receipt=?',(d['project'],d['receipt'])).fetchone();require(r,'Recibo fora do projeto')
            p=json.loads(r[0]);self.attest(p);require(p['status']=='proposed','Não há proposta a avaliar')
            require(not db.execute('SELECT 1 FROM ratings WHERE project=? AND receipt=?',(d['project'],d['receipt'])).fetchone(),'Feedback já registrado')
            db.execute('INSERT INTO ratings VALUES(?,?,?,?)',(d['project'],d['receipt'],d['verdict'],time.time()))
        return {'ok':True,'preference_only':True,'project':d['project'],'weights_changed':False}
    def history(self,d):
        require(set(d)=={'action','project'} and type(d['project']) is str and ID.fullmatch(d['project']),'Projeto inválido')
        with self.db() as db:
            rows=db.execute('SELECT p.result,r.verdict FROM plans p LEFT JOIN ratings r ON r.project=p.project AND r.receipt=p.receipt WHERE p.project=? ORDER BY p.created DESC LIMIT 30',(d['project'],)).fetchall()
        out=[]
        for raw,v in rows:
            p=json.loads(raw);self.attest(p);out.append({k:p.get(k) for k in ('project','request','goal','status','route','receipt','used','budget','novel_within_project')}|{'verdict':v})
        return {'project':d['project'],'history':out,'memory_isolated':True}
    def dispatch(self,d):
        require(type(d) is dict and type(d.get('action')) is str,'Contrato CAIN')
        require(self.lock.acquire(False),'Planejamento em execução; aguarde')
        try:
            action=d['action']
            if action=='projects' and set(d)=={'action'}:return self.projects()
            if action=='plan':return self.plan(d)
            if action=='history':return self.history(d)
            if action=='resume':return self.resume(d)
            if action=='feedback':return self.rate(d)
            raise Refused('Ação não permitida; não há execução ou delegação')
        finally:self.lock.release()
