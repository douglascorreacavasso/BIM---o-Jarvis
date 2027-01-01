import unittest,sqlite3
from cooperative_pause import *
W=Worker('a'*64,'b'*64,'c'*64)
def verify(action,*args):
 return dict(scopeBound=True,explicitApproval=True,approvalSha=('d' if action=='pause' else 'e')*64,
             workerAbsent=True,leaseHeld=True,reconciliationApproved=True)
def valid(*args):return True
class Tests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:'); initialize(self.c);self.c.execute('create table work(id int primary key,state text)');self.c.execute("insert into work values(1,'pending')");self.c.commit()
 def pause(self):return request_pause(self.c,W,'f'*64,verify)
 def checkpoint(self,where='before_product'):return boundary(self.c,W,where,'1'*64,valid)
 def test_before_append(self):
  self.pause();products=[];r=self.checkpoint()
  if r is None:products.append('product')
  self.assertEqual(products,[]);self.assertEqual(self.c.execute('select state from work').fetchone()[0],'pending')
  self.assertFalse(r['workerAbsent']);self.assertFalse(r['resumeAuthorized'])
 def test_committed_boundary(self):
  self.c.execute("update work set state='complete'");self.c.commit();self.pause();r=self.checkpoint('file_committed')
  self.assertEqual(r['boundary'],'file_committed');self.assertEqual(self.c.execute('select state from work').fetchone()[0],'complete')
 def test_relaunch_hold_requested(self):
  self.pause();self.assertFalse(launch_decision(self.c,W.scope_sha)['allow'])
 def test_relaunch_hold_checkpoint(self):
  self.pause();self.checkpoint();self.assertFalse(launch_decision(self.c,W.scope_sha)['allow'])
 def test_idempotence(self):
  self.assertEqual(self.pause(),self.pause());a=self.checkpoint();b=self.checkpoint('after_resource_sleep')
  self.assertEqual(a,b)
 def test_no_pause(self):self.assertIsNone(self.checkpoint());self.assertTrue(launch_decision(self.c,W.scope_sha)['allow'])
 def test_conflict(self):
  self.pause()
  with self.assertRaises(Refused):request_pause(self.c,W,'2'*64,verify)
 def test_fake_authority(self):
  with self.assertRaises(Refused):request_pause(self.c,W,'f'*64,lambda *a:{'explicitApproval':True})
  self.assertTrue(launch_decision(self.c,W.scope_sha)['allow'])
 def test_stale_identity(self):
  self.pause()
  with self.assertRaises(Refused):boundary(self.c,Worker(W.scope_sha,W.binary_sha,'2'*64),'file_committed','1'*64,valid)
 def test_unsafe_tx(self):
  self.pause();self.c.execute("update work set state='prepared'")
  with self.assertRaises(Refused):self.checkpoint()
  self.c.rollback()
 def test_no_mid_append_stop(self):
  self.pause()
  with self.assertRaises(Refused):self.checkpoint('after_product_before_commit')
 def test_resume(self):
  self.pause();r=self.checkpoint()
  self.assertEqual(resume(self.c,W,r['requestSha'],r['receiptSha'],verify),'resumed')
  self.assertEqual(resume(self.c,W,r['requestSha'],r['receiptSha'],verify),'resumed')
  self.assertTrue(launch_decision(self.c,W.scope_sha)['allow'])
 def test_resume_no_checkpoint(self):
  self.pause()
  with self.assertRaises(Refused):resume(self.c,W,'f'*64,'1'*64,verify)
 def test_resume_guards(self):
  self.pause();r=self.checkpoint()
  for k in ['workerAbsent','leaseHeld','reconciliationApproved','scopeBound','explicitApproval']:
   with self.assertRaises(Refused):resume(self.c,W,r['requestSha'],r['receiptSha'],lambda action,*a:{**verify(action,*a),k:False})
  self.assertFalse(launch_decision(self.c,W.scope_sha)['allow'])
 def test_retired_replay(self):
  self.pause();r=self.checkpoint();resume(self.c,W,r['requestSha'],r['receiptSha'],verify)
  request_pause(self.c,W,'2'*64,verify);b=self.checkpoint();resume(self.c,W,b['requestSha'],b['receiptSha'],verify)
  with self.assertRaises(Refused):self.pause()
 def test_no_duplicate_across_resume(self):
  self.c.execute("insert into work values(2,'pending')");self.c.commit();products=[]
  products.append(1);self.c.execute("update work set state='complete' where id=1");self.c.commit()
  self.pause();r=self.checkpoint('file_committed')
  self.assertEqual(products,[1]);resume(self.c,W,r['requestSha'],r['receiptSha'],verify)
  for (job,) in self.c.execute("select id from work where state='pending'").fetchall():
   self.assertIsNone(self.checkpoint('before_product'))
   products.append(job);self.c.execute("update work set state='complete' where id=?",(job,));self.c.commit()
  self.assertEqual(products,[1,2])
 def test_missing_schema_hold(self):self.assertFalse(launch_decision(sqlite3.connect(':memory:'),W.scope_sha)['allow'])
 def test_request_revoked(self):
  self.pause()
  with self.assertRaises(Refused):boundary(self.c,W,'before_product','1'*64,lambda *a:False)
  self.assertEqual(launch_decision(self.c,W.scope_sha)['reason'],'pause_requested')
if __name__=='__main__':unittest.main()
