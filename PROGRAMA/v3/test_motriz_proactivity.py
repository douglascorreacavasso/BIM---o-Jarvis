import json,sqlite3,tempfile,time,unittest
from pathlib import Path
from motriz_proactivity import *
from motriz_contract_reader import REQUIRED
class Tests(unittest.TestCase):
    def status(self):
        q={k:0 for k in QUEUE_STATES};q.update(descoberto=12,hold=3,publicado=5)
        return {"schema":"bim-motriz-supervisor/1","enabled":True,"pid":1234,"updated":100,
            "resources":{"cpu_pct":10,"ram_gib":8,"e_free_gib":40},"mining":{"phase":"running"},
            "motriz":{"phase":"completed","queue_counts":q,"queue_total":20,"campaign":{"remaining":0,"status":"expired"}}}
    def idx(self):
        return {"extracted_cat1":0,"indexed_candidates":20,"shape_compatible":0,"unique_shape_compatible":0,"scan_state":"completed"}
    def test_expired(self):
        r=diagnose(self.status(),self.idx(),now=100)
        self.assertEqual(r['state'],'waiting_contract');self.assertEqual(r['pending_review'],15)
        self.assertEqual(r['native_actions'],0);self.assertFalse(r['dispatch_authorized'])
        self.assertIn('20 declaracoes',r['detail'])
    def test_stale(self):
        self.assertEqual(diagnose(self.status(),self.idx(),now=200)['state'],'waiting_evidence')
    def test_mismatch(self):
        s=self.status();s['motriz']['queue_total']=21
        self.assertEqual(diagnose(s,self.idx(),now=100)['state'],'waiting_evidence')
    def test_resource(self):
        s=self.status();s['resources']['cpu_pct']=100
        self.assertEqual(diagnose(s,self.idx(),now=100)['state'],'waiting_resources')
    def test_active(self):
        s=self.status();s['motriz']['phase']='running'
        self.assertEqual(diagnose(s,self.idx(),now=100)['state'],'observing_native')
    def test_receipt_binding(self):
        s=self.status();r=diagnose(s,self.idx(),now=100)
        self.assertIsNotNone(project_receipt(r,s,now=100))
        s['pid']+=1;self.assertIsNone(project_receipt(r,s,now=100))
    def test_no_stale_campaign(self):
        s=self.status();r=diagnose(s,self.idx(),now=100);s['motriz']['campaign']['remaining']=1
        self.assertIsNone(project_receipt(r,s,now=100))
    def test_failure_then_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d); path=stage/'index.db'
            (stage/'status.json').write_text(json.dumps(self.status()),encoding='utf-8')
            failure=run(stage,path,now=100)
            self.assertEqual(failure['state'],'waiting_index_review')
            c=sqlite3.connect(path);c.execute('create table files(path,category,size,sha,result,state)');c.close()
            first=run(stage,path,now=101);second=run(stage,path,now=102)
            self.assertEqual(first['state'],'waiting_contract')
            self.assertEqual(first['decision_id'],second['decision_id'])
            self.assertNotEqual(first['check_id'],second['check_id'])
            self.assertEqual(first['native_actions'],0)
    def test_unverified_shape(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'index.db'
            c=sqlite3.connect(path);c.execute('create table files(path,category,size,sha,result,state)')
            shape=json.dumps({'field_shapes':{k:{} for k in REQUIRED}})
            bad=json.dumps({'field_shapes':{'nome':{}}})
            c.executemany('insert into files values(?,?,?,?,?,?)',[
                ('C:/qa/motor.json',3,100,'a'*64,shape,'extracted'),
                ('C:/old/motor.json',7,100,'a'*64,shape,'extracted'),
                ('C:/old2/motor.json',7,100,'b'*64,bad,'extracted'),
                ('C:/nerael/motor.json',7,100,'c'*64,shape,'extracted'),
                ('C:/old_xmotor.json',7,100,'d'*64,shape,'extracted'),
                ('C:/pending/motor.json',7,100,'e'*64,shape,'pending')])
            c.commit();c.close()
            counts=inventory_contracts(path)
            self.assertEqual(counts['indexed_candidates'],3);self.assertEqual(counts['shape_compatible'],2)
            self.assertEqual(counts['unique_shape_compatible'],1)
            r=diagnose(self.status(),counts,now=100);self.assertEqual(r['verified_contracts'],0)
            self.assertFalse(r['publication_authorized'])
if __name__=='__main__':unittest.main()
