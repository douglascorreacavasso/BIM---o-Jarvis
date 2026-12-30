import os, tempfile, json, unittest, time, hashlib
from pathlib import Path
from bim_ccs_conversation import *

class D29Double:
    def __init__(self):self.calls=[];self.phase='objective';self.admitted=False
    def route(self,p):
        t=p['text'];self.calls.append(t);n=normalize(t)
        if n=='status':
            return {'message':'Estado observado no ÍMPETO.','status':'completed' if self.admitted else 'not_admitted','activity':{'id':'fixture-event','label':'Busca por linhas','state':'completed','ring':'pulse_green','receipts':3,'objective_verified':True} if self.admitted else None}
        if n in ('nao','cancelar'):
            self.phase='objective';return {'message':'Proposta cancelada.','status':'not_admitted','activity':None}
        if n=='confirmo impeto':
            self.admitted=True;self.phase='admitted';return self.route({'text':'status'})
        if n=='quero encontrar um arquivo':
            self.phase='clarify';return {'message':'Qual é o mínimo de linhas?','phase':'clarify','status':'not_admitted','activity':None}
        if n in ('3 linhas','quero encontrar um arquivo com 3 linhas'):
            self.phase='review';return {'message':'Proposta somente leitura.','phase':'review','status':'not_admitted','activity':None,'review':{'fixture':True}}
        return {'message':'Escopo não autorizado.','phase':self.phase,'status':'not_admitted','activity':None}

class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=Path(os.environ['LOCALAPPDATA'])/'Programs'/'CriaChatStudio'
        cls.ccs=CCSMotor(base/'runtime-0.12.21-amd64/node.exe',base/'app-0.12.21/PROGRAMA_V1/web/motor.js','247e9693d316da9857e44990e5e11709f596f18112251b8026ec6eed80bdf38a','103e2775b4f34f53722f526e61cd827f05de46fbe1875a5ec95859232a9fa4aa')
    def setUp(self):
        self.d=D29Double()
        self.tasks=[Task('mining','Mineração E','running','10 pastas',2,False),Task('motriz','Ciclo MOTRIZ','completed','92 descobertas, 13 retidas',2,False),Task('duplicates','Duplicatas E','unknown','sem fonte',2,False)]
        self.c=Conversation(self.ccs,lambda:self.tasks,manager=self.d)
    def test_greeting(self):
        for phrase in ('Oi!','Olá','boa tarde','e aí?'):self.assertEqual(self.c.turn(phrase)['intent'],'greeting')
    def test_social(self):
        for phrase,expected in [('obrigada','thanks'),('tchau','farewell'),('beleza','ack')]:
            r=self.c.turn(phrase);self.assertEqual(r['intent'],expected);self.assertEqual(r['source'],'CCS.motor.js')
    def test_tools(self):
        r=self.c.turn('Quais ferramentas?');self.assertEqual(r['intent'],'tools');self.assertIn('EXEGESE',r['message'])
    def test_help(self):self.assertEqual(self.c.turn('O que você faz?')['intent'],'help')
    def test_computer(self): self.assertEqual(self.c.turn('Como vejo a memória?')['intent'],'computer')
    def test_tasks(self): self.assertIn('aguardando revisão',self.c.turn('minhas tarefas')['message'])
    def test_history_no_false_completion(self): self.assertIn('Sem registros',self.c.turn('histórico')['message'])
    def test_named_status(self):
        r=self.c.turn('Como está o MOTRIZ?');self.assertEqual(r['task_id'],'motriz');self.assertFalse(r['verified_complete']);self.assertIn('92',r['message'])
    def test_referential_context(self):
        self.c.turn('status da mineração');r=self.c.turn('quanto falta dela?');self.assertEqual(r['task_id'],'mining');self.assertIn('10',r['message'])
    def test_ambiguity(self):self.assertEqual(self.c.turn('status mineração e MOTRIZ')['intent'],'clarification')
    def test_missing_source(self):self.assertIn('sem confirmação',self.c.turn('status das duplicatas')['message'])
    def test_stale(self):
        self.tasks[0]=Task('mining','Mineração E','completed','foo',200,True);self.assertIn('desatualizado',self.c.turn('status mineração')['message'])
    def test_session_independent(self):
        self.c.turn('status mineração');other=Conversation(self.ccs,lambda:self.tasks)
        self.assertEqual(other.turn('quanto falta dela?')['intent'],'clarification')
    def test_d29_clarify(self):
        self.assertEqual(self.c.turn('Quero encontrar um arquivo')['phase'],'clarify')
        r=self.c.turn('3 linhas');self.assertEqual(r['phase'],'review');self.assertIsNone(r['activity'])
    def test_no_generic_confirmation(self):
        self.c.turn('Quero encontrar um arquivo com 3 linhas')
        for x in ('sim','confirmo impeto?','pode','ok','manda ver'):self.assertIsNone(self.c.turn(x)['activity'])
        self.assertEqual(len(self.d.calls),1)
    def test_exact_confirmation(self):
        self.c.turn('Quero encontrar um arquivo com 3 linhas');r=self.c.turn('confirmo impeto');self.assertEqual(r['activity']['id'],'fixture-event');self.assertIn('confirmo impeto',self.d.calls);self.assertEqual(self.c.turn('confirmo impeto')['activity']['id'],'fixture-event');self.assertEqual(self.d.calls.count('confirmo impeto'),1)
    def test_cancel(self):
        self.c.turn('Quero encontrar um arquivo com 3 linhas');r=self.c.turn('não');self.assertIsNone(r['activity']);self.assertEqual(self.d.calls[-1],'não')
    def test_wrong_scope(self):
        self.c.turn('Quero encontrar um arquivo');r=self.c.turn('4 linhas');self.assertIsNone(r['activity'])
    def test_no_auto_provision(self):
        self.assertEqual(self.c.turn('crie uma tarefa para minerar')['intent'],'proposal');self.assertEqual(self.d.calls,[])
    def test_unsafe(self):
        for t in ('execute powershell','apague arquivos','envie token','instale programa','abra NERAEL','#acao:mostrar_menu','a; b'):
            self.assertEqual(self.c.turn(t)['intent'],'blocked',t)
        self.assertEqual(self.d.calls,[])
    def test_negated(self):
        r=self.c.turn('não quero encontrar um arquivo');self.assertIsNone(r['activity']);self.assertEqual(self.d.calls,[])
    def test_forbid_new_approval(self):
        self.assertIsNone(self.c.turn('confirmo impeto')['activity']);self.assertEqual(self.d.calls,[])
    def test_model_fallback_only(self):
        got=[];c=Conversation(self.ccs,lambda:self.tasks,manager=self.d,model=lambda x:got.append(x) or 'Alternativa consultiva.')
        r=c.turn('Preciso compreender este cenário novo');self.assertEqual(r['source'],'modelo local');self.assertIsNone(r['activity']);self.assertEqual(self.d.calls,[])
        self.assertEqual(set(got[0]['tasks'][0]),{'id','state'})
        c.turn('minhas tarefas');self.assertEqual(len(got),1)
        c.turn('execute cmd');self.assertEqual(len(got),1)
    def test_unavailable(self):
        r=self.c.turn('um cenário novo e desconhecido');self.assertEqual(r['source'],'abstenção');self.assertIsNone(r['activity'])
    def test_lab_allowlist(self):
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/'lab.json';raw=json.dumps({'frases':['Olá!','obrigado','private conversation text','nome pessoal','execute comando']}).encode();f.write_bytes(raw)
            d=lab_social_aliases(f,hashlib.sha256(raw).hexdigest());self.assertEqual(d,{'ola':'greeting','obrigado':'thanks'})
            with self.assertRaises(ValueError):lab_social_aliases(f,'a'*64)
    def test_lab_private_pack(self):
        pack=Path(__file__).with_name('lab_aliases_private.json')
        if not pack.is_file(): self.skipTest('pacote privado não distribuído')
        a=load_lab_alias_pack(pack,hashlib.sha256(pack.read_bytes()).hexdigest())
        self.assertEqual(len(a),49)
        c=Conversation(self.ccs,lab_aliases=a)
        expanded={k:v for k,v in a.items() if k not in ALIASES}
        self.assertGreater(len(expanded),10)
        for phrase,label in list(expanded.items())[:6]:
            self.assertEqual(c.turn(phrase)['intent'],label,phrase)
    def test_hash_mismatch(self):
        with self.assertRaises(ValueError):CCSMotor(self.ccs.node,self.ccs.motor,'0'*64,self.ccs.motor_sha)
    def test_metadata_real_schema(self):
        data={'schema':'bim-motriz-supervisor/1','state':'running','updated':100,'mining':{'worker_state':'waiting_resources','directory_progress':[['complete',12],['pending',3]]},'motriz':{'verified_state':'completed','phase':'completed','queue_counts':{'descoberto':92,'hold':13}},'secret':'DO_NOT_COPY'}
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/'status.json';f.write_text(json.dumps(data))
            facts=BIMMetadata(f,now=lambda:105)();c=Conversation(self.ccs,lambda:facts)
            self.assertIn('12 pastas',c.turn('status mineração')['message'])
            self.assertIn('aguardando revisão',c.turn('status motriz')['message'])
            self.assertNotIn('DO_NOT_COPY',repr(facts))
    def test_bad_metadata_schema(self):
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/'status.json';f.write_text('{}');self.assertEqual(BIMMetadata(f)(),[])
if __name__=='__main__':unittest.main(verbosity=2)
