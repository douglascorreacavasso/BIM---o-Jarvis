"""Pure safety-contract checks; no worker invocation or access to E."""
import unittest
from types import SimpleNamespace
import stat
from duplicate_inventory_candidate import validate_recipe,_normal,_protected
def fixture(*roots):return dict(schema='bim-duplicate-inventory-recipe/1',mode='read_only_inventory',
    scope='confirmed-personal-images-E',review_id='synthetic',roots=list(roots),max_images=250,max_hash_bytes=2**30,max_dirs=100)
class ContractTests(unittest.TestCase):
 def test_scope_syntax(self):self.assertEqual(validate_recipe(fixture(r'E:\FotosPessoais'))[1:],(250,2**30,100))
 def test_drive_root_refused(self):
    for p in ('E:\\','D:\\Fotos','C:\\Fotos','E:relative',r'E:\Foo\..\Pessoal'):
     with self.assertRaises(ValueError):validate_recipe(fixture(p))
 def test_no_protected_root(self):
    for p in (r'E:\NERAEL',r'E:\Projetos\Fotos',r'E:\Referência\Fotos',r'E:\mineração\Fotos'):
     with self.assertRaises(ValueError):validate_recipe(fixture(p))
 def test_overlap_case_insensitive(self):
    with self.assertRaises(ValueError):validate_recipe(fixture(r'E:\Pessoal',r'e:\pessoal\Festa'))
 def test_caps(self):
    d=fixture(r'E:\Fotos');d['max_images']=True
    with self.assertRaises(ValueError):validate_recipe(d)
 def test_no_nonpersonal_scope(self):
    d=fixture(r'E:\Fotos');d['scope']='all'
    with self.assertRaises(ValueError):validate_recipe(d)
 def test_links_skipped(self):
    for attrs,nlink,ino in [(0x400,1,1),(0,2,1),(0,1,0)]:
     self.assertFalse(_normal(SimpleNamespace(st_file_attributes=attrs,st_mode=stat.S_IFREG,st_nlink=nlink,st_ino=ino),'file'))
 def test_regular_identity(self):
    self.assertTrue(_normal(SimpleNamespace(st_file_attributes=0,st_mode=stat.S_IFREG,st_nlink=1,st_ino=1),'file'))
if __name__=='__main__':unittest.main(verbosity=2)
