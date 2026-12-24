import json,tempfile,pathlib,unittest
from shared_atom_library import *
from runtime import Refused
def fixture():
    colors=["#%06X"%i for i in range(500)]
    refs=[{"id":"f"+str(i),"hex":c} for i,c in enumerate(colors)]
    atoms=[]
    for i,c in enumerate(colors):
        r={"tipo":"synthetic","proporcao":"1:1:1","resultado_hex":c,"ingredientes":[{"id":refs[i]["id"],"hex":c,"partes":1} for _ in range(3)]}
        atoms.append({"id":"a"+str(i),"level":1,"hex":c,"recipe":r,"recipe_sha256":sha(canonical(r)),"family":"fixture","source_status":"synthetic","maturity":1})
    return {"schema":"bim.technical-atom-snapshot.v1","origin":"synthetic_fixture","source_sha256":"a"*64,"atoms":atoms,"foundation_refs":refs,"higher_refs":[{"id":"h"+str(i),"level":i,"reference_sha256":"b"*64,"executable":False} for i in range(2,11)]}
def enc(x):return canonical(x).encode()
class TestLibrary(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(weighted_rgb(["#000000","#010101"],[1,1]),"#000000")
        self.assertEqual(weighted_rgb(["#010101","#020202"],[1,1]),"#020202")
    def test_guards(self):
        for edit in [lambda d:d["atoms"].pop(),lambda d:d["higher_refs"][0].update(executable=True),lambda d:d["atoms"][0]["recipe"].update(proporcao="9:9:9"),lambda d:d["atoms"][0].update(hex="#FFFFFF")]:
            d=fixture();edit(d);raw=enc(d)
            with self.assertRaises(Refused):validate_snapshot(raw,sha(raw))
        d=fixture();raw=enc(d)
        with self.assertRaises(Refused):validate_snapshot(raw,"0"*64)
    def test_reference(self):
        d=fixture();raw=enc(d)
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"lib.sqlite"
            with self.assertRaises(Refused):create_library(p,raw,sha(raw),False)
            r=create_library(p,raw,sha(raw),True);lib=SharedLibrary(p,r["library_sha256"])
            try:
                self.assertEqual(len(lib.ids()),500)
                self.assertEqual(lib.counts()["canonical_executables"],0)
                self.assertEqual(composition(lib,["a0","a2"],50,True)["output_hex"],"#000001")
                with self.assertRaises(Refused):composition(lib,["h2","a0"],50,True)
                with self.assertRaises(Refused):composition(lib,["a1","a0"],50,False)
                with self.assertRaises(sqlite3.OperationalError):lib.db.execute("DELETE FROM atoms")
            finally:lib.close()
            with self.assertRaises(Refused):SharedLibrary(p,"f"*64)
            self.assertEqual(sha(p.read_bytes()),r["library_sha256"])
if __name__=="__main__":unittest.main()
