import sys, pathlib, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.prepare import *
class Tests(unittest.TestCase):
    def test_seed(self):
        en=dictionary(HOME/'translations/en.json'); vi=dictionary(HOME/'translations/vi.json'); result,pending=merge(en,en,vi,{})
        self.assertEqual(len(en),3483); self.assertEqual(result,vi); self.assertEqual(pending,{})
    def test_new_changed_deleted(self):
        en={'a':'old','b':'hello {n}','c':'deleted'}; vi={'a':'cu','b':'chao {n}','c':'xoa'}
        result,pending=merge({'a':'new','b':'hello {n}','d':'new key'},en,vi,{})
        self.assertEqual(result,{'b':'chao {n}'}); self.assertEqual(set(pending),{'a','d'})
    def test_override(self):
        result,pending=merge({'a':'new'},{'a':'old'},{'a':'cu'},{'a':{'en':'new','vi':'moi'}})
        self.assertEqual(result,{'a':'moi'}); self.assertFalse(pending)
    def test_invalid(self):
        self.assertFalse(valid('Hi {name}','Chao')); self.assertFalse(valid('Hi','<script>hi</script>')); self.assertFalse(valid('https://example.com','https://bad.com'))
    def test_anchor_fail(self):
        with self.assertRaises(ValueError): patch_index('different structure')
if __name__=='__main__': unittest.main()
