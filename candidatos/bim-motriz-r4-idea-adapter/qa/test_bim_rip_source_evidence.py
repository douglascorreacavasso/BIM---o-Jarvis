import copy, hashlib, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from bim_rip_source_evidence import inspect,digest,pid,sha

def dump(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False),encoding='utf8')
def fixture(base):
    rip=base/'rip';hold=rip/'Projetos'/'Example';install=base/'programs'/'Example-Clean';snap=base/'snapshots'/'Example-Source'
    install.mkdir(parents=True);snap.mkdir(parents=True)
    data=b'x=1\n';(install/'mod.py').write_bytes(data);(snap/'mod.py').write_bytes(data)
    doc={'arquivos':[{'arquivo':'mod.py','sha256':sha(data),'bytes':len(data)}]};ir=install/'VALIDACAO.json';dump(ir,doc)
    origin={'kind':'local-independent-source','label':'Example own source','receipt_file':ir.name,'receipt_sha256':sha(ir.read_bytes()),'scope':'source_only','legacy_hold_unchanged':True}
    mf=snap/'MANIFEST-ORIGEM.json';dump(mf,{'schema':'rip.authorized-source-snapshot/1','origin':origin,'source_count':1,'source_bytes':len(data),'sources':[{'path':'mod.py','sha256':sha(data),'size_bytes':len(data)}]})
    ms=sha(mf.read_bytes());hpfile=hold/'RIP-ESTUDO'/'01-FICHA-BIM.json';j='example-development';label='Example';status='aguardando revisão de segurança';dump(hpfile,{'entries':[{'id':j,'origem':'BIM','status':status,'admitted_for_development':False}]})
    h,c=pid(hold),pid(install);ar=rip/'admissoes-bim-v1'/(j+'.json');dump(ar,{'schema':'rip.bim-task-admission/1','project_id':h,'registered_in_rip':True,'admitted_for_development':False,'executed':False,'files_received':0,'request':{'id':j,'label':label,'security_hold':True}})
    hp={'id':j,'status':status,'sha':sha(hpfile.read_bytes())}
    source={'root':str(snap),'manifestName':mf.name,'kind':'local-independent-source','origin':origin,'manifestSha':ms,'files':1,'bytes':len(data),'code':1}
    link={'projectId':c,'installation':str(install),'source':source,'originProof':{'receiptSha':origin['receipt_sha256'],'files':1,'scope':'source-byte-match-only','legacyApproval':False},'at':1,'receiptId':'source-'+digest([c,str(snap),ms])}
    a={'holdId':h,'cleanId':c,'holdProof':hp,'sourceManifest':ms,'scope':'review_only','legacyApproval':False};a['receiptId']='review-source-'+digest(a);a['at']=1
    l=rip/'project-source-links-v1.json';r=rip/'project-review-associations-v1.json'
    dump(l,{'schema':'rip.project-source-links/1','links':{c:link}});dump(r,{'schema':'rip.project-review-associations/1','links':{h:a}});dump(rip/'oficina.json',[{'root':str(install)}])
    return rip,{'id':j,'label':label,'phase':'held'},install.parent,snap.parent,l,r,h,c,install,snap,hpfile,ar
class EvidenceTests(unittest.TestCase):
    def setUp(self):
        # No profile or personal data. Temporary fixture inside candidate directory.
        self.t=tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='fixture-')
        self.f=fixture(Path(self.t.name).resolve())
    def tearDown(self):self.t.cleanup()
    def runcheck(self,ok=False):
        result=inspect(*self.f[:4]);self.assertIs(result['association_verified'],ok)
        self.assertIs(result['legacyApproval'],False);self.assertIs(result['execution_authorized'],False)
        return result
    def change(self,p,fn):v=json.loads(p.read_text('utf8'));fn(v);dump(p,v)
    def test_positive(self):
        r=self.runcheck(True);self.assertEqual(r['files_verified'],1);self.assertEqual(r['status'],'independent_source_verified_legacy_hold')
    def test_source_tamper(self): (self.f[9]/'mod.py').write_text('x=2\n');self.runcheck()
    def test_install_tamper(self): (self.f[8]/'mod.py').write_text('x=2\n');self.runcheck()
    def test_origin_receipt_tamper(self): (self.f[8]/'VALIDACAO.json').write_text('{}');self.runcheck()
    def test_hold_fiche_tamper(self): self.change(self.f[10],lambda v:v['entries'][0].update(status='altered'));self.runcheck()
    def test_hold_admission_true(self): self.change(self.f[11],lambda v:v.update(admitted_for_development=True));self.runcheck()
    def test_legacy_approval_true(self): self.change(self.f[5],lambda v:v['links'][self.f[6]].update(legacyApproval=True));self.runcheck()
    def test_origin_approval_true(self): self.change(self.f[4],lambda v:v['links'][self.f[7]]['originProof'].update(legacyApproval=True));self.runcheck()
    def test_source_receipt_wrong(self): self.change(self.f[4],lambda v:v['links'][self.f[7]].update(receiptId='source-wrong'));self.runcheck()
    def test_review_receipt_wrong(self): self.change(self.f[5],lambda v:v['links'][self.f[6]].update(receiptId='review-source-wrong'));self.runcheck()
    def test_conflicting_owner(self): self.change(self.f[5],lambda v:v['links'].update({'local-'+'f'*64:copy.deepcopy(v['links'][self.f[6]])}));self.runcheck()
    def test_hold_clean_same(self): self.change(self.f[5],lambda v:v['links'][self.f[6]].update(cleanId=self.f[6]));self.runcheck()
    def test_native_index_missing(self): dump(self.f[0]/'oficina.json',[]);self.runcheck()
    def test_untracked_source(self): (self.f[9]/'evil.exe').write_bytes(b'not executable, synthetic');self.runcheck()
    def test_missing_association(self): self.change(self.f[5],lambda v:v.update(links={}));self.assertEqual(self.runcheck()['status'],'no_review_association')
    def test_source_root_outside_scope(self): self.change(self.f[4],lambda v:v['links'][self.f[7]]['source'].update(root=str(self.f[8])));self.runcheck()
    def test_duplicate_json_key(self): self.f[5].write_text('{"schema":"rip.project-review-associations/1","links":{},"links":{}}');self.runcheck()
    def test_manifest_changed(self): self.change(self.f[9]/'MANIFEST-ORIGEM.json',lambda v:v.update(source_bytes=0));self.runcheck()
    def test_no_files_written_by_inspection(self):
        before={p.relative_to(self.t.name):sha(p.read_bytes()) for p in Path(self.t.name).rglob('*') if p.is_file()};self.runcheck(True)
        after={p.relative_to(self.t.name):sha(p.read_bytes()) for p in Path(self.t.name).rglob('*') if p.is_file()};self.assertEqual(before,after)
class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='manager-')
        self.base=Path(self.t.name).resolve()
        self.f=fixture(self.base)
    def tearDown(self):self.t.cleanup()
    def test_manager_exposes_evidence_without_model(self):
        from bim_project_manager import ProjectManager
        f=self.f
        class Context:
            def match(self,raw):return f[1]
            def admission(self,job):return {'native_intake_available':True,'native_review_registered':True}
            def independent_source_association(self,job):return inspect(*f[:4])
        class Model:
            def decide(self,context):
                assert context['evidence']['independent_source_association']['association_verified'] is True
                assert 'inspect_independent_source_association' in context['capabilities']
                assert 'admit_project_review' not in context['capabilities']
                return None,'resources'
        r=ProjectManager(Context(),Model(),self.base/'local-qa.json').turn('Confira a fonte independente do Example')
        self.assertIn('O legado permanece HOLD',r['message'])
        e=json.loads((self.base/'project-manager-decisions.json').read_text('utf8'))['events'][0]
        self.assertFalse(e['admitted_for_development']);self.assertFalse(e['objective_complete'])
    def test_manager_typed_observation_preserves_hold(self):
        from bim_project_manager import ProjectManager
        f=self.f
        class Context:
            def match(self,raw):return f[1]
            def admission(self,job):return {'native_intake_available':True,'native_review_registered':True}
            def independent_source_association(self,job):return inspect(*f[:4])
            def observation(self,job,action):assert action=='inspect_independent_source_association';return self.independent_source_association(job)
        class Model:
            def decide(self,context):
                if context.get('prior_steps'):return None,'no_more'
                return {'action':'inspect_independent_source_association','reason':'Conferir os registros','next_step':'Preservar HOLD','model':'fixture'},None
        r=ProjectManager(Context(),Model(),self.base/'local-qa.json').turn('Confira Example')
        self.assertIn('O legado permanece HOLD',r['message'])
        e=json.loads((self.base/'project-manager-decisions.json').read_text('utf8'))['events'][0]
        self.assertEqual(e['steps'][0]['result']['status'],'independent_source_verified_legacy_hold')
        self.assertFalse(e['native_project_admitted']);self.assertFalse(e['admitted_for_development'])
    def test_explicit_fixture_only(self):
        from bim_project_manager import ProjectManager
        f=self.f
        class Context:
            calls=0
            def match(self,raw):return f[1]
            def admission(self,job):return {'native_intake_available':True,'native_review_registered':True}
            def independent_source_association(self,job):return inspect(*f[:4])
            def run_independent_fixture(self,job):
                self.calls+=1
                return {'status':'synthetic_fixture_verified','passed':33,'tests':33,'objective_complete':False,'legacyApproval':False}
        class Model:
            def decide(self,context):return None,'resources'
        c=Context();m=ProjectManager(c,Model(),self.base/'local-qa.json')
        m.turn('BIM o projeto Example repetiu a mesma situacao em tres ciclos')
        self.assertEqual(c.calls,0)
        r=m.turn('BIM teste a fonte independente de Example em dados sintéticos')
        self.assertEqual(c.calls,1);self.assertIn('33/33',r['message'])
        event=json.loads((self.base/'project-manager-decisions.json').read_text('utf8'))['events'][-1]
        self.assertFalse(event['objective_complete']);self.assertFalse(event['admitted_for_development'])
    def test_fixture_unverified_no_execution_claim(self):
        from bim_project_manager import ProjectManager
        f=self.f
        class Context:
            def match(self,raw):return f[1]
            def admission(self,job):return {'native_intake_available':True,'native_review_registered':True}
            def independent_source_association(self,job):return inspect(*f[:4])
            def run_independent_fixture(self,job):return {'status':'fixture_contract_unverified','available':False}
        class Model:
            def decide(self,context):raise AssertionError('no model on explicit typed operation')
        r=ProjectManager(Context(),Model(),self.base/'local-qa.json').turn('BIM teste a fonte independente de Example em dados sintéticos')
        self.assertIn('não comprovado',r['message'])
if __name__=='__main__':unittest.main(verbosity=2)

