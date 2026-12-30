import unittest,tempfile,json,pathlib,hashlib
from motriz_intake import adapt_one,adapt_batch,dry_run_status,IDEA_SCHEMA,INBOX_SCHEMA
from motriz_intake import _digest as digest
try:
    from fixture_native_fila import Fila
except ImportError:
    Fila=None
H=lambda x:hashlib.sha256(x.encode()).hexdigest()
def row(category=1,state="extracted",source="X:/fixture/sanitized.py"):
    return {"source":source,"bytes":1200,"sha256":H("source"),"state":state,
            "category":category,"features":{"functions_total":2},"approved_for_delete":False}
def idea(r,signature="semantic",contract=None):
    return {"schema":IDEA_SCHEMA,"source_sha256":r["sha256"],"source_receipt_sha256":digest(r),
            "idea_receipt_sha256":H("explicit-fixture"),"signature_sha256":H(signature),
            "contract_receipt_sha256":contract}
def adapt(r,ideas,sv=lambda r,s:"proprio",iv=lambda r,i:True):
    return adapt_one(r,ideas,verify_source=sv,verify_idea=iv)
class Tests(unittest.TestCase):
    def test_metadata_no_idea(self):
        r=row()
        out,_,stats=adapt(r,[],lambda *a:self.fail("No verification without idea"))
        self.assertEqual(out["records"],[]);self.assertEqual(stats["no_ideas"],1)
    def test_protected_no_inspection(self):
        for r in ({"category":8},row(source="X:/NERAEL/a.py"),row(state="protected_hold")):
            out,_,stats=adapt(r,[{}],lambda *a:self.fail("Protected source opened"))
            self.assertEqual(out["records"],[]);self.assertEqual(stats["outside_scope"],1)
    def test_duplicate_source(self):
        r=row(state="duplicate_extracted_reference")
        out,_,stats=adapt(r,[{}],lambda *a:self.fail("Duplicate source opened"))
        self.assertEqual(stats["duplicate_source"],1);self.assertFalse(out["records"])
    def test_no_verifier_origin(self):
        r=row()
        for verifier in (None,lambda *a:True,lambda *a:"desconhecido"):
            out,_,stats=adapt(r,[idea(r)],sv=verifier)
            self.assertFalse(out["records"]);self.assertEqual(stats["source_unverified"],1)
    def test_idea_binding_and_verifier(self):
        r=row()
        for candidate in (dict(idea(r),source_sha256=H("other")),
                          dict(idea(r),source_receipt_sha256=H("other")),
                          dict(idea(r),contract_receipt_sha256="fake"),
                          dict(idea(r),prompt_or_command="arbitrary")):
            out,_,stats=adapt(r,[candidate]);self.assertFalse(out["records"])
            self.assertEqual(stats["idea_unverified"],1)
        for v in (None,lambda *a:1,lambda *a:False):
            out,_,stats=adapt(r,[idea(r)],iv=v)
            self.assertFalse(out["records"]);self.assertEqual(stats["idea_unverified"],1)
    def test_metadata_even_if_contract_receipt(self):
        r=row(source="X:/fixture/private-looking-local-path.py")
        out,proof,stats=adapt(r,[idea(r,contract=H("contract"))])
        n=out["records"][0]
        self.assertEqual(n["kind"],"metadata")
        self.assertEqual(digest(proof[0]),n["receipt_sha256"])
        self.assertNotIn(r["source"],json.dumps(out));self.assertNotIn("functions_total",json.dumps(out))
        self.assertTrue(n["authorized"]);self.assertFalse(n["protected"])
        self.assertEqual(n["origin"],"proprio")
    def test_deterministic_and_two_distinct_ideas(self):
        r=row()
        items=[(r,[idea(r,"one"),idea(r,"two")]),(r,[idea(r,"one")])]
        a,_,stats=adapt_batch(items,verify_source=lambda *a:"proprio",verify_idea=lambda *a:True)
        b,_,_=adapt_batch(items[::-1],verify_source=lambda *a:"proprio",verify_idea=lambda *a:True)
        self.assertEqual(a,b);self.assertEqual(len(a["records"]),2)
        self.assertEqual(stats["duplicates"],1)
    def test_dry_live_aggregate_contract(self):
        s={"source_changes":0,"training_claim":False,
           "by_category":[["extracted",1,8,120],["duplicate_extracted_reference",1,3,60],
                          ["protected_hold",8,20,10000],["pending",1,21,551]]}
        d=dry_run_status(s)
        self.assertEqual(d["extracted_rows"],8);self.assertEqual(d["duplicate_reference_rows"],3)
        self.assertEqual(d["inbox_records"],0);self.assertEqual(d["admissible_live_actions"],0)
        bad=dict(s,by_category=s["by_category"]+[s["by_category"][0]])
        self.assertIsNone(dry_run_status(bad)["extracted_rows"])
        self.assertIsNone(dry_run_status(dict(s,source_changes=False))["extracted_rows"])
    def test_bounded(self):
        r=row()
        with self.assertRaises(ValueError):adapt_batch([(r,[])]*101,verify_source=None,verify_idea=None)
        out,_,stats=adapt(r,[idea(r)]*9)
        self.assertFalse(out["records"]);self.assertEqual(stats["idea_unverified"],1)
    @unittest.skipIf(Fila is None,"native public Fila fixture not present")
    def test_native_fila_ingest_local_and_replay(self):
        r=row(); payload,_,_=adapt(r,[idea(r)])
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            root=base/"fila_experiencias"; root.mkdir()
            (root/"inbox-fixture.json").write_text(json.dumps(payload),encoding="utf8")
            fila=Fila(base)
            a=fila.ingest_local();b=fila.ingest_local()
            self.assertEqual((a["added"],b["added"],b["duplicates"]),(1,0,1))
            self.assertEqual(fila.status()["counts"]["descoberto"],1)
            self.assertEqual(fila.pending_metadata()[0]["metadata"]["kind"],"metadata")
            self.assertEqual(fila.status()["counts"]["registrado"],0)
if __name__=="__main__": unittest.main(verbosity=2)
