import json,hashlib,os,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import bim_source_patch_bridge as B
class Fixture(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.base=Path(self.tmp.name).resolve();self.stage=self.base/'stage';self.rip=self.base/'rip';self.native=self.base/'native';self.root=self.base/'fixture'
  for p in (self.stage,self.rip,self.native,self.root):p.mkdir()
  (self.rip/'project-dialogue-v1').mkdir()
  self.id='local-'+B.sha(str(self.root).lower().encode());self.request='synthetic-request'
  self.old=b'# base fixture';(self.root/'base.py').write_bytes(self.old);(self.root/'dep.py').write_bytes(b'# dep')
  self.policy={'schema':'rip.source-patch-policy/1','projectId':self.id,'rootName':'fixture','packageSha':B.sha(b'synthetic package'),'manifestSha':B.sha(b'synthetic manifest'),'files':[{'path':'base.py','action':'replace','before_sha256':B.sha(self.old)},{'path':'new.py','action':'add'}],'dependencies':{'dep.py':B.sha(b'# dep')},'absentDirectories':[]}
  self.pf=self.native/'rip-source-patch-policies.json';self.pf.write_bytes(B.encoded({'schema':'rip.source-patch-policies/1','policies':[self.policy]}));self.pin=B.sha(self.pf.read_bytes())
  self.event={'root':str(self.root),'op':'Projeto aberto','at':1};(self.rip/'oficina.json').write_bytes(B.encoded([self.event]))
  self.s={'requestId':self.request,'route':'improve','phase':'prepared','text':'Review fixture safely'}
  self.q={'schema':'rip.project-dialogue/1','projectId':self.id,'revision':1,'selectedId':self.request,'pending':self.s,'objectives':[self.s.copy()]}
  self.qf=self.rip/'project-dialogue-v1'/(B.sha(self.id.encode())+'.json');self.qf.write_bytes(B.encoded(self.q))
  self.observed={'schema':'rip.native-supervision-observation/11','verifiedNativeObservation':True,'dispatches':0,'authorityCreated':False,'objectives':{'Fixture':{'id':self.id,'registered':True,'authority':'none_currently_verified','dialogueSha':B.sha(self.qf.read_bytes()),'registration':{'eventSha':B.digest(self.event)}}}}
  (self.stage/'status.json').write_bytes(B.encoded({'schema':'bim-motriz-supervisor/1','enabled':True,'updated':time.time()}))
 def tearDown(self):self.tmp.cleanup()
 def cycle(self):return B.cycle(self.stage,self.rip,self.native,self.observed,self.pin)
 def test_unpinned_policy_fails_closed(self):
  with self.assertRaises(ValueError):B.cycle(self.stage,self.rip,self.native,self.observed)
 def test_proposal_without_grant_dedup(self):
  r=self.cycle();self.assertEqual(r['proposals'][0]['state'],'awaiting_review_grant')
  f=self.stage/'source-patch-proposals-v1.json';t=f.stat().st_mtime_ns
  self.cycle();self.assertEqual(t,f.stat().st_mtime_ns);self.assertFalse((self.rip/'source-patch-review-v1.json').exists())
 def test_stale_dialogue(self):
  self.q['revision']=2;self.qf.write_bytes(B.encoded(self.q));self.assertEqual(self.cycle()['proposals'][0]['state'],'awaiting_fresh_native_objective')
 def test_base_and_path_protection(self):
  self.assertTrue(B.HEX.fullmatch(B.base_digest(self.root,self.policy)))
  (self.root/'new.py').write_text('occupied')
  with self.assertRaises(ValueError):B.base_digest(self.root,self.policy)
  for p in ['../x.py','DADOS/x.py','private/x.py','data.json']:
   with self.assertRaises(ValueError):B.safe_rel(p)
 def test_native_receipt_and_grant_fixture(self):
  self.cycle();a=json.loads((self.stage/'source-patch-proposals-v1.json').read_bytes())['proposals'][0];s=a['scope'];pd=a['proposalDigest'];g='synthetic-grant'
  record={'schema':'rip.source-patch-review-receipt/1',**{k:s[k] for k in ('projectId','requestId','objectiveSha','dialogueSha','policySha','archiveSha','manifestSha')},'baseDigest':B.base_digest(self.root,self.policy),'authorityDigest':B.sha(b'fixture idle'),'reviewOnly':True,'executionConfirmed':False,'objectiveComplete':False,'productionPromotion':False,'grantId':g,'proposalDigest':pd}
  receipt='source-patch-'+B.digest(record);stamp=int(time.time()*1000)-100
  rf=self.rip/'source-patch-review-v1.json';rf.write_bytes(B.encoded({'schema':'rip.source-patch-review-ledger/1','receipts':[{'receiptId':receipt,'record':record,'at':stamp+2,'authorityDigest':record['authorityDigest'],'dialogueSha':s['dialogueSha']}]}))
  events=[]
  for i,state in enumerate(['authorized','claimed','consumed']):
   e={'schema':'rip.source-patch-review-grant/1','grantId':g,'scope':s,'proposalDigest':pd,'issuedAt':stamp,'expiresAt':stamp+900000,'state':state,'at':stamp+i+1,'receiptId':receipt if state=='consumed' else None,'reviewOnly':True,'executionConfirmed':False,'objectiveComplete':False,'productionPromotion':False}
   events.append({'digest':B.digest(e),'event':e})
  gf=self.rip/'source-patch-review-grants-v1.json';gf.write_bytes(B.encoded({'schema':'rip.source-patch-review-grant-ledger/1','events':events}))
  r=self.cycle()['proposals'][0];self.assertEqual(r['state'],'native_review_receipt_verified');self.assertFalse(r['executionConfirmed']);self.assertFalse(r['archiveBytesRecheckedByBIM'])
  gf.write_bytes(B.encoded({'schema':'rip.source-patch-review-grant-ledger/1','events':events[:2]}))
  self.assertEqual(self.cycle()['proposals'][0]['state'],'native_review_reconciliation_pending')
  rc=json.loads(rf.read_bytes())['receipts'][0]
  term={**events[-1]['event'],'state':'reconciled_consumed','at':stamp+900001,'priorReceiptAt':rc['at'],'claimedEventDigest':events[1]['digest'],'receiptEntryDigest':B.digest(rc)}
  events[-1]={'event':term,'digest':B.digest(term)}
  gf.write_bytes(B.encoded({'schema':'rip.source-patch-review-grant-ledger/1','events':events}))
  self.assertEqual(self.cycle()['proposals'][0]['state'],'native_review_receipt_verified')
  term['receiptEntryDigest']='f'*64;events[-1]['digest']=B.digest(term)
  gf.write_bytes(B.encoded({'schema':'rip.source-patch-review-grant-ledger/1','events':events}))
  self.assertEqual(self.cycle()['proposals'][0]['state'],'receipt_unverified_replan')
if __name__=='__main__':unittest.main(verbosity=2)
