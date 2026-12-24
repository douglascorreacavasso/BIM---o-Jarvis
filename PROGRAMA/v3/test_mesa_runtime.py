"""Pure tests: no canonical data or native invocation."""
import unittest,tempfile,pathlib
from mesa_runtime import *
from mesa_study import make_case
class MesaTests(unittest.TestCase):
 def test_contracts(self):
  inputs=[("arithmetic",{"a":-5,"b":3,"op":"mul"},-15),("numeric_compare",{"a":9,"b":9},0),("conditional",{"condition":False,"yes":9,"no":0},0),("sequence",{"values":[3,1,3]},[1,3,3]),("metacognition",{"observed":[False],"required":[True]},False),("level_audit",{"level":3,"minimum":2,"signed":False},False)]
  for f,p,expected in inputs:
   self.assertEqual(eval_routine(f,p),expected);self.assertTrue(verify(f,p,expected))
  with self.assertRaises(Refused):eval_routine("arithmetic",{"a":None,"b":0,"op":"sub"})
  with self.assertRaises(Refused):eval_routine("conditional",{"condition":"yes","yes":1,"no":2})
  with self.assertRaises(Refused):eval_routine("shell",{})
 def test_order_cache_scope(self):
  with tempfile.TemporaryDirectory() as tmp:
   t=pathlib.Path(tmp);m=Mesa(t/"a.sqlite","g1","a"*64)
   tasks,truth=make_case(29);r=schedule(m,tasks,True);self.assertEqual({x["task_id"]:[x["state"],x.get("result")] for x in r["receipts"]},truth)
   self.assertEqual(sum(x.get("reason")=="cache_verified" for x in r["receipts"]),1);self.assertEqual(r["factory_calls"],0)
   self.assertEqual(m.db.execute("select count(*) from needs").fetchone()[0],1);m.close()
   with self.assertRaises(Refused):Mesa(t/"a.sqlite","g2","a"*64,resume=True)
   m=Mesa(t/"a.sqlite","g1","a"*64,resume=True);self.assertEqual(m.run(tasks[0])["role"],"g1");m.close()
 def test_cycle_and_conflict(self):
  with tempfile.TemporaryDirectory() as tmp:
   m=Mesa(pathlib.Path(tmp)/"a.sqlite","g1","a"*64)
   tasks,_=make_case(1);t=tasks[:2];t[0]["depends"]=[t[1]["id"]];r=schedule(m,t,True);self.assertEqual(len(r["pending"]),2);self.assertEqual(len(r["receipts"]),0)
   m.close()
if __name__=="__main__":unittest.main()
