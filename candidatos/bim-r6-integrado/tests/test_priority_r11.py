import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"ccs-chat-r4"))
import unittest,tempfile
from pathlib import Path
from bim_priority_policy import *
def job(ch,label):
    return dict(id='rip-'+ch*32+'-development',label=label,managedReadOnly=True,authority='none_currently_verified',objectiveComplete=False,executionConfirmed=False,nativeProjectId='local-'+ch*64,registrationDigest=ch*64,phase='prepared',nativeTasks=[])
P,R,B,X=[job(c,n) for c,n in zip('abcd',('PLAYER','ROBOFICINA','BIM','other'))]
def bind(j):return {k:j[k] for k in ('nativeProjectId','registrationDigest')}
C=policy({'PLAYER':bind(P),'ROBOFICINA':bind(R),'BIM':bind(B)})
def proof(role,j):
    return dict(schema='bim.independent-learning-evidence/1',projectId=j['nativeProjectId'],registrationDigest=j['registrationDigest'],receiptSha='e'*64,revisionSha='f'*64,proofSha='0'*64,verifiedCurrent=True,acceptanceVerified=True,exportAuthorized=True,reviewOnly=False)
class Test(unittest.TestCase):
    def test_order_and_keep_all(self):
        v=plan(C,[X,B,R,P]);self.assertEqual(v['rows'],[P,R,B,X]);self.assertFalse(v['objectiveCompletionClaimed']);self.assertEqual(v['dispatches'],0)
    def test_stable_secondary(self):
        y=job('9','other2');self.assertEqual(plan(C,[X,y,P])['rows'],[P,X,y])
    def test_missing_bim_not_invented(self):
        v=plan(C,[P,R,X]);self.assertEqual(v['missingPriority'],[{'role':'BIM','reason':'identity_not_currently_verified'}])
    def test_wrong_revision(self):
        v=plan(C,[dict(P,registrationDigest='0'*64),X]);self.assertEqual(v['priorityRoles'],{})
    def test_name_spoof(self):
        v=plan(C,[dict(X,label='PLAYER')]);self.assertEqual(v['priorityRoles'],{})
    def test_unverified(self):
        v=plan(C,[dict(P,managedReadOnly=False)]);self.assertEqual(v['priorityRoles'],{})
    def test_no_implicit_learning(self):
        self.assertEqual(plan(C,[P,R,B])['learningOffers'],[])
    def test_verified_learning_is_review_only(self):
        v=plan(C,[P,R,B],proof);self.assertEqual(len(v['learningOffers']),3);self.assertTrue(all(not e['ingested'] for e in v['learningOffers']))
    def test_repeated_projection_stable(self):
        self.assertEqual(plan(C,[P,R,B],proof),plan(C,[P,R,B],proof))
    def test_review_not_accepted(self):
        self.assertEqual(plan(C,[P],lambda r,j:dict(proof(r,j),reviewOnly=True))['learningOffers'],[])
    def test_stale_not_accepted(self):
        self.assertEqual(plan(C,[P],lambda r,j:dict(proof(r,j),verifiedCurrent=False))['learningOffers'],[])
    def test_no_export_grant(self):
        self.assertEqual(plan(C,[P],lambda r,j:dict(proof(r,j),exportAuthorized=False))['learningOffers'],[])
    def test_wrong_scope(self):
        self.assertEqual(plan(C,[P],lambda r,j:dict(proof(r,j),projectId=R['nativeProjectId']))['learningOffers'],[])
    def test_duplicate_job(self):
        with self.assertRaises(ValueError):plan(C,[P,P])
    def test_duplicate_binding(self):
        with self.assertRaises(ValueError):policy({'PLAYER':bind(P),'ROBOFICINA':bind(P),'BIM':None})
    def test_persistence_idempotence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve(strict=True)/'priority-policy-v1.json'
            self.assertTrue(save_policy(p,C));self.assertFalse(save_policy(p,C));self.assertEqual(load_policy(p),C);self.assertEqual(list(Path(d).resolve(strict=True).iterdir()),[p])
    def test_persist_unresolved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve(strict=True)/'priority-policy-v1.json';c=policy({'PLAYER':bind(P),'ROBOFICINA':bind(R),'BIM':None});save_policy(p,c);self.assertEqual(load_policy(p),c)


# Verified native rows use exactly the repository's R11 synthetic projection.
class CatalogIntegration(unittest.TestCase):
    def test_read_only_priority_visible_in_native_catalog(self):
        from test_visual_r11_public import fixture,catalog
        from bim_native_project_catalog import ManagedCatalogAdapter
        a,b,c=fixture(); values=[c,a,b]
        c0=policy({'PLAYER':bind(b),'ROBOFICINA':bind(a),'BIM':None})
        class Ctx:
            def jobs(self):return values
            def __getattr__(self,name):raise AssertionError('must not dispatch/ask model')
        adapter=ManagedCatalogAdapter(Ctx,priority_loader=lambda:c0);adapter._publish()
        self.assertEqual(adapter.published,[b,a,c]);self.assertEqual(values,[c,a,b])
        cat,_=catalog(adapter.published);out=cat.refresh()
        native=[v.label for v in out.values() if v.origin=='rip-native']
        self.assertEqual(native,[b['label'],a['label'],c['label']])
    def test_invalid_policy_preserves_existing_catalog(self):
        from test_visual_r11_public import fixture
        from bim_native_project_catalog import ManagedCatalogAdapter
        values=fixture()
        class Ctx:
            def jobs(self):return values
        a=ManagedCatalogAdapter(Ctx,priority_loader=lambda:{'schema':'wrong'});a._publish();self.assertEqual(a.published,values)

if __name__=="__main__":unittest.main(verbosity=2)
