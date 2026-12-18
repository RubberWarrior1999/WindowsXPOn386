import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from build_rc5 import reconstruct, load_catalog
from verify_rc5 import pe_check
from isa_ide import render, verify

def h(b): return hashlib.sha256(b).hexdigest()
def spec(a,b,ops):
    return dict(name="FIXTURE.BIN",input=dict(bytes=len(a),sha256=h(a)),output=dict(bytes=len(b),sha256=h(b)),operations=ops)

class RecipeTests(unittest.TestCase):
    def test_all_operation_types(self):
        a=b"abcd"; b=b"abcdQQQQabcdabZd!"
        s=spec(a,b,[["source",0,4],["fill",81,4],["prior",0,4],["template",0,4,[[2,"5a"]]],["hex","21"]])
        self.assertEqual(reconstruct(a,s),b)

    def test_wrong_input_rejected(self):
        s=spec(b"abcd",b"abcd",[["source",0,4]])
        with self.assertRaises(ValueError):reconstruct(b"abce",s)

    def test_wrong_output_rejected(self):
        s=spec(b"abcd",b"abce",[["source",0,4]])
        with self.assertRaises(ValueError):reconstruct(b"abcd",s)

    def test_bad_ranges_rejected(self):
        for op in [["source",-1,1],["source",0,5],["prior",0,1],["fill",256,1],["fill",1,-1],["hex","ff"]]:
            s=spec(b"a",b"",[op])
            with self.subTest(op=op), self.assertRaises(ValueError):reconstruct(b"a",s)

    def test_template_overlap_rejected(self):
        s=spec(b"abcd",b"abcdabcd",[["source",0,4],["template",0,4,[[1,"7878"],[2,"79"]]]])
        with self.assertRaises(ValueError):reconstruct(b"abcd",s)

    def test_unknown_operation_rejected(self):
        with self.assertRaises(ValueError):reconstruct(b"",spec(b"",b"",[["execute","anything"]]))

    def test_public_catalog_identity_fields(self):
        root=Path(__file__).resolve().parents[1]
        catalog=json.loads((root/'patches/rc5/catalog.json').read_text())
        self.assertEqual(len(catalog['files']),33)
        for row in catalog['files']:
            self.assertEqual(len(row['recipe_sha256']),64)
            self.assertEqual(len(row['output']['sha256']),64)

    def test_missing_private_recipe_rejected(self):
        with self.assertRaisesRegex(ValueError,'Missing private recipe'):
            load_catalog()

    def test_isa_template_and_mutation(self):
        fragment=render().replace("[XP386.ISA.AddReg]","[AddReg]").encode("ascii")
        self.assertEqual(verify(fragment),5)
        altered=fragment.replace(b'"LegacyDetection",0x00010001,1',b'"LegacyDetection",0x00010001,0')
        with self.assertRaises(ValueError):verify(altered)

    def test_non_pe(self):
        self.assertEqual(pe_check(b"plain text"),{"pe32":False})

    def test_truncated_pe_rejected(self):
        data=bytearray(b"MZ"+bytes(66))
        data[0x3c:0x40]=(64).to_bytes(4,"little")
        data[64:68]=b"PE\0\0"
        with self.assertRaises(Exception):pe_check(bytes(data))

if __name__=="__main__":unittest.main()

