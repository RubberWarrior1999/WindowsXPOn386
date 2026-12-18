import copy,hashlib,json,struct,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from xp386prep.component_sources import block16,esi_bswap,relative_jump
from xp386prep.components import build_component
from xp386prep.ntdll_source import expanded_original_function,resource_leaves
from xp386prep.kernel_sources import build_kernel,plan_kernel
from xp386prep.prove_bswap import prove
from xp386prep.pe32 import PE32
from xp386prep.original import identity
from build_reference_components import prepare
from verify_reference_components import check_unchanged,verify_specialized


class ComponentSourceTests(unittest.TestCase):
    def test_seven_original_preparation_bswap_proofs_still_hold(self):
        from xp386prep.generators import bswap
        for name in ('eax','ecx','edx','ebx','ebp','esi','edi'):self.assertTrue(prove(bswap(name).code,name)['all_input_bit_patterns'])

    def test_esi_exchange_source_has_full_bit_permutation_proof(self):
        code=esi_bswap();self.assertEqual(len(code),11)
        result=prove(code,'esi')
        self.assertTrue(result['all_input_bit_patterns']);self.assertTrue(result['flags_preserved'])

    def test_exchange_esp_or_wrong_rotate_rejected(self):
        code=esi_bswap()
        with self.assertRaises(ValueError):prove(code.replace(bytes([0x96]),bytes([0x94])),'esi')
        with self.assertRaises(ValueError):prove(code.replace(bytes([0xc1,0xc0,16]),bytes([0xc1,0xc0,8])),'esi')

    def test_block16_size_and_loop_branch(self):
        code=block16();self.assertEqual(len(code),24)
        at=code.index(bytes([0xe2]));target=at+2+struct.unpack_from('b',code,at+1)[0]
        self.assertEqual(code[target],0xad)
        self.assertEqual(code[-2:],bytes([0x9d,0x90]))

    def test_relative_jump_reaches_target_and_rejects_overflow(self):
        for start,end in ((0x1000,0x2000),(0x2000,0x1000)):
            code=relative_jump(start,end);self.assertEqual(start+5+struct.unpack_from('<i',code,1)[0],end)
        for start,end in ((-1,0),(0,2**40),(0,0xffffffff)):
            with self.assertRaises(ValueError):relative_jump(start,end)

    def test_wrong_component_and_profile_do_not_generate(self):
        for name in ('ADVAPI32.DLL','KSECDD.SYS','NTDLL.DLL','NTOSKRNL.EXE'):
            with self.assertRaises(ValueError):build_component(name,b'synthetic',family=3,cpuid_available=False)
        with self.assertRaises(ValueError):build_component('ADVAPI32.DLL',b'fixture',family=3,cpuid_available=True)

    def test_incomplete_kernel_never_emitted(self):
        with self.assertRaises(ValueError):build_kernel(b'synthetic')
        with self.assertRaises(ValueError):plan_kernel(b'synthetic')

    def test_historical_mode_cannot_silently_ignore_native_target(self):
        with self.assertRaisesRegex(ValueError,'cannot override'):prepare(Path('missing'),'historical-reference','486','present')

    def test_native_specialization_requires_original_instructions(self):
        source=b'synthetic native input'
        for name in ('ADVAPI32.DLL','KSECDD.SYS','NTDLL.DLL'):
            self.assertEqual(verify_specialized(name,source,source,'pentium',True)['name'],name)
            with self.assertRaises(ValueError):verify_specialized(name,source,source+b'!','pentium',True)

    def test_undeclared_changes_rejected(self):
        check_unchanged(b'abc',b'aBc',[(1,2)])
        with self.assertRaises(ValueError):check_unchanged(b'abc',b'Abc',[(1,2)])
        with self.assertRaises(ValueError):check_unchanged(b'abc',b'ab',[])

    def test_original_function_expansion_preserves_native_cx8(self):
        # Invented instruction fixture: CAS, backward retry and POP/RET epilogue.
        source=bytes([0x50,0xf0,0x0f,0xc7,0x4d,0,0x75,0xf9,0x5d,0x5b,0xc3])
        result=expanded_original_function(source)
        self.assertEqual(result[:8],source[:8]);self.assertEqual(result[-1],0xc3)
        self.assertEqual(len(result)%16,0)
        self.assertEqual(result[19:21],bytes([0x5d,0x5b]))

    def test_missing_cx8_or_bad_epilogue_rejected(self):
        for fixture in (b'fixture',bytes([0xf0,0x0f,0xc7,0x4d,0,0x5d,0x5b,0xc3,0x90])):
            with self.assertRaises(ValueError):expanded_original_function(fixture)

    def test_pe_reader_rejects_non_windows_fixture_without_side_effects(self):
        with self.assertRaises(ValueError):PE32(b'MZ')


if __name__=='__main__':unittest.main()
