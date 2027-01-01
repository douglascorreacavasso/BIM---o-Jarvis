import sqlite3,unittest
from contextlib import contextmanager
from path_reconcile import *
@contextmanager
def lease():yield
def rec(p,h='a',size=7,mtime=123,state='extracted',protected=False):
 return Record(p,size,mtime,h*64 if h else None,state,protected)
def proof(*args):return dict(workerAbsent=True,lockHeld=True,manifestVerified=True,dbBound=True,scopeConfirmed=True,checkpoint='processing_checkpoint',receiptSha='f'*64)
def db(rows):
 c=sqlite3.connect(':memory:');c.execute('create table files(path text primary key,size int,mtime int,sha text,state text,result text)')
 c.executemany('insert into files values(?,?,?,?,?,?)',[(r.path,r.size,r.mtime,r.sha,r.state,'native history') for r in rows]);c.commit();return c
class QA(unittest.TestCase):
 def test_move(self):
  old=[rec('before/a.py')];now=[rec('after/b.py')];p=build_plan(old,now);c=db(old)
  self.assertEqual(p['actions'][0]['kind'],'relocate')
  self.assertEqual(c.execute('select path from files').fetchone()[0],'before/a.py')
  r=apply(c,old,now,p['planSha'],lease(),proof)
  self.assertEqual(c.execute('select path,result from files').fetchone(),('after/b.py','native history'))
  self.assertEqual(c.execute('select old_path,new_path from path_reconciliation').fetchone(),('before/a.py','after/b.py'))
  self.assertEqual(r['productsWritten'],0)
 def test_duplicate_sha(self):
  o=[rec('a'),rec('b')];n=[rec('c'),rec('d')]
  self.assertTrue(all(a['kind']=='hold' for a in build_plan(o,n)['actions']))
 def test_duplicate_existing(self):
  o=[rec('a'),rec('b')];n=[rec('a'),rec('c')]
  self.assertEqual([a['kind'] for a in build_plan(o,n)['actions']],['unchanged','hold'])
 def test_same_path_collision(self):
  o=[rec('a')];n=[rec('a','b'),rec('new')]
  self.assertEqual(build_plan(o,n)['actions'][0]['reason'],'same_path_changed_case_or_identity')
 def test_case_collision(self):
  with self.assertRaises(Refused):build_plan([], [rec('A'),rec('a')])
 def test_protected(self):
  p=build_plan([rec('NERAEL/a'),rec('private/a'),rec('safe/a',protected=True)],[rec('NERAEL/b')])
  self.assertEqual(p['protectedOmitted'],4);self.assertEqual(p['actions'],[])
 def test_metadata(self):
  for n in [rec('b',mtime=124),rec('b',size=8),rec('b','b')]:
   self.assertEqual(build_plan([rec('a')],[n])['actions'][0]['kind'],'hold')
 def test_unknown_pending(self):
  o=[rec('a',None,state='pending')];n=[rec('b')];p=build_plan(o,n);c=db(o)
  apply(c,o,n,p['planSha'],lease(),proof)
  self.assertEqual(c.execute('select state from files').fetchone()[0],'relocation_review_hold')
 def test_pending_unchanged(self):
  o=[rec('a',None,state='pending')];n=[rec('a')];p=build_plan(o,n);c=db(o)
  self.assertEqual(p['actions'][0]['reason'],'pending_same_path_metadata_only')
  apply(c,o,n,p['planSha'],lease(),proof)
  self.assertEqual(c.execute('select state from files').fetchone()[0],'pending')
 def test_invalid_metadata(self):
  with self.assertRaises(Refused):build_plan([],[rec('a',None,size=-1)])
 def test_active(self):
  o=[rec('a')];n=[rec('b')];p=build_plan(o,n);c=db(o)
  for k in ['workerAbsent','lockHeld','manifestVerified','dbBound','scopeConfirmed']:
   with self.assertRaises(Refused):apply(c,o,n,p['planSha'],lease(),lambda *a:{**proof(),k:False})
  self.assertEqual(c.execute('select path from files').fetchone()[0],'a')
 def test_rollback(self):
  o=[rec('a')];n=[rec('b')];p=build_plan(o,n);c=db(o);seq=iter([proof(),dict(proof(),lockHeld=False)])
  with self.assertRaises(Refused):apply(c,o,n,p['planSha'],lease(),lambda *a:next(seq))
  self.assertEqual(c.execute('select path from files').fetchone()[0],'a')
  self.assertIsNone(c.execute("select name from sqlite_master where name='path_reconciliation'").fetchone())
 def test_stale(self):
  o=[rec('a')];n=[rec('b')];p=build_plan(o,n);c=db([rec('a',mtime=999)])
  with self.assertRaises(Refused):apply(c,o,n,p['planSha'],lease(),proof)
 def test_unapproved(self):
  o=[rec('a')];n=[rec('b')];c=db(o)
  with self.assertRaises(Refused):apply(c,o,n,'fake',lease(),proof)
 def test_traversal(self):
  for s in ['../a','/a','C:/a','a//b','a/../b','a\\b']:
   with self.assertRaises(Refused):build_plan([],[rec(s)])
if __name__=='__main__':unittest.main()
