import unittest,json,hashlib
from motriz_contract_reader import read_contract_insight
from motriz_intake import adapt_one
H=lambda b:hashlib.sha256(b).hexdigest()
def contract():
    return {"nome":"fixture","versao":"0.1.0","categoria":"simulacao",
            "origem":"proprio","autor":"fixture-author","licenca":"fixture-license",
            "descricao":"Explicit declarative fixture capability",
            "entradas":[{"nome":"x","tipo":"numero","obrigatorio":True}],
            "saidas":[{"nome":"y","tipo":"numero"}],"parametros":[],"dependencias":[],
            "limites":{"rede":False},"exemplos":[{"private":"must not leave adapter"}]}
def fixture(c=None,path="X:/fixture/motor.json",category=1):
    b=json.dumps(contract() if c is None else c).encode("utf8")
    return {"source":path,"bytes":len(b),"sha256":H(b),"category":category,
            "features":{"json_type":"dict"},"state":"extracted","approved_for_delete":False},b
def read(r,b,allow=lambda *a:True,verify=lambda *a:H(b"reviewed declaration")):
    return read_contract_insight(r,b,authorize_artifact=allow,verify_contract=verify)
class TestReader(unittest.TestCase):
    def test_verified_declaration_metadata_only(self):
        r,b=fixture()
        i=read(r,b)
        self.assertTrue(i)
        p,_,_=adapt_one(r,[i],verify_source=lambda *a:"proprio",verify_idea=lambda *a:True)
        self.assertEqual(p["records"][0]["kind"],"metadata")
        self.assertNotIn("fixture-author",json.dumps(p))
        self.assertNotIn("must not leave",json.dumps(i))
    def test_protected_or_wrong_artifact(self):
        for r,b in (fixture(path="X:/NERAEL/motor.json"),fixture(path="X:/anything.py"),fixture(category=8)):
            self.assertIsNone(read(r,b,allow=lambda *a:self.fail("Protected artifact inspected")))
    def test_preparse_authorization(self):
        r,b=fixture()
        self.assertIsNone(read(r,b,allow=lambda *a:False,verify=lambda *a:self.fail("Parsed without auth")))
        self.assertIsNone(read(r,b,verify=lambda *a:None))
        self.assertIsNone(read(r,b+b"x"))
    def test_declaration_only(self):
        for c in ({},dict(contract(),command="arbitrary"),dict(contract(),origem="terceiro"),
                  dict(contract(),saidas=[{"nome":"x","tipo":"unknown"}])):
            r,b=fixture(c)
            self.assertIsNone(read(r,b))
    def test_same_signature_different_name_version(self):
        a,b=fixture(); c,d=fixture(dict(contract(),nome="alternate",versao="0.2.0"))
        self.assertEqual(read(a,b)["signature_sha256"],read(c,d)["signature_sha256"])
    def test_duplicate_json_keys(self):
        r,b=fixture()
        b=b[:-1]+b',"nome":"duplicate"}'
        r.update(sha256=H(b),bytes=len(b))
        self.assertIsNone(read(r,b))
if __name__=="__main__":unittest.main(verbosity=2)
