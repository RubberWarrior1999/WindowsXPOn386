import hashlib,json,random,struct,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from xp386prep.assembler import Assembler,Mem
from xp386prep.generators import bank,bswap,cpuid_compat
from xp386prep.artifacts import build_bank
from xp386prep.verify_code import decode,verify_structure,verify_bank
from xp386prep.prove_bswap import prove
from xp386prep.models import *
from xp386prep.isa import update,verify,render

def sha(data):return hashlib.sha256(data).hexdigest()

def bit_arithmetic(a,b,width,subtract):
    # Independent per-bit carry/borrow construction, including carry into sign bit.
    carry=0;result=0;af=0;into_sign=0
    for bit in range(width):
        left=(a>>bit)&1;right=(b>>bit)&1
        if bit==width-1:into_sign=carry
        total=left-right-carry if subtract else left+right+carry
        out=total&1
        carry=int(total<0)if subtract else int(total>=2)
        result|=out<<bit
        if bit==3:af=carry
    flags=(CF if carry else 0)|(AF if af else 0)|(OF if into_sign!=carry else 0)
    flags|=ZF if result==0 else 0
    flags|=SF if result>>(width-1) else 0
    flags|=PF if sum((result>>i)&1 for i in range(8))%2==0 else 0
    return result,flags

class EncodingTests(unittest.TestCase):
    def test_known_386_encodings(self):
        a=Assembler()
        a.emit("mov","eax",Mem("esp",20));a.emit("cmp","eax","esi")
        a.emit("mov",Mem("ebp"),"ecx")
        self.assertEqual(a.finish().hex(),"8b44241439f0894d00")

    def test_all_source_bodies_decode_and_balance(self):
        for p in bank(3,False):
            with self.subTest(program=p.name):
                self.assertTrue(verify_structure(p.code,p.name)["stack_balanced"])

    def test_unresolved_duplicate_and_out_of_range(self):
        a=Assembler();a.branch("jmp","missing")
        with self.assertRaises(ValueError):a.finish()
        a=Assembler();a.label("x")
        with self.assertRaises(ValueError):a.label("x")
        with self.assertRaises(ValueError):Assembler().emit("mov","eax",1<<32)

    def test_jump_into_instruction_rejected(self):
        data=b"\xe9"+struct.pack("<i",-4)+b"\xc3"
        with self.assertRaises(ValueError):verify_structure(data,"fixture")

    def test_stack_and_truncated_code_rejected(self):
        for data in (b"\x58\xc3",b"\x50\xc3",b"\x0f",b"\x81\xc0\0"):
            with self.subTest(data=data),self.assertRaises(ValueError):verify_structure(data,"fixture")

    def test_no_native_post386_opcode_in_cores(self):
        for p in bank(3,False):
            names=[r.mnemonic for r in decode(p.code)]
            if p.name!="cpu_probe":self.assertNotIn("cpuid",names)
            self.assertNotIn("cmpxchg8b",names)
            self.assertNotIn("xadd",names)

    def test_deterministic_bank_and_independent_verifier(self):
        with tempfile.TemporaryDirectory()as d:
            d=Path(d);a=d/"a";b=d/"b"
            self.assertEqual(build_bank(a,3,False)["programs"],13)
            build_bank(b,3,False)
            self.assertEqual({p.name:p.read_bytes()for p in a.iterdir()},
                             {p.name:p.read_bytes()for p in b.iterdir()})
            result=verify_bank(a)
            self.assertEqual(sum("bit_permutation_proof"in p for p in result["programs"]),7)
            file=a/"bswap_eax.bin";file.write_bytes(file.read_bytes()[:-1]+b"\0")
            with self.assertRaises(ValueError):verify_bank(a)

    def test_output_not_overwritten(self):
        with tempfile.TemporaryDirectory()as d:
            with self.assertRaises(ValueError):build_bank(Path(d),3,False)

class BswapTests(unittest.TestCase):
    def test_symbolic_all_bits_all_seven_registers(self):
        for reg in ("eax","ecx","edx","ebx","ebp","esi","edi"):
            result=prove(bswap(reg).code,reg)
            self.assertTrue(result["all_input_bit_patterns"])
            self.assertTrue(result["flags_preserved"])
            self.assertTrue(result["other_registers_preserved"])

    def test_wrong_rotate_counterexample(self):
        data=bytearray(bswap().code);at=data.index(0xc1);data[at+2]=8
        with self.assertRaises(ValueError):prove(bytes(data),"eax")

    def test_bad_flags_restore_and_esp_rejected(self):
        data=bswap().code.replace(b"\x9d",b"\x58")
        with self.assertRaises(ValueError):prove(data,"eax")
        with self.assertRaises(ValueError):bswap("esp")

class ArithmeticTests(unittest.TestCase):
    def test_exhaustive_eight_bit_add_and_subtract_flags(self):
        for sub in (False,True):
            for a in range(256):
                for b in range(256):
                    actual=arithmetic(a,b,8,sub)
                    if actual!=bit_arithmetic(a,b,8,sub):
                        self.fail(str((a,b,sub,actual)))

    def test_thirty_two_bit_boundaries_and_random(self):
        rng=random.Random(386)
        pairs=[(a,b)for a in (0,1,15,16,0x7fffffff,0x80000000,0xffffffff)
               for b in (0,1,15,16,0x7fffffff,0x80000000,0xffffffff)]
        pairs += [(rng.getrandbits(32),rng.getrandbits(32))for _ in range(1000)]
        for a,b in pairs:
            for sub in (False,True):self.assertEqual(arithmetic(a,b,32,sub),bit_arithmetic(a,b,32,sub))

    def test_xadd_and_cmpxchg_return_and_if(self):
        for flags in (2,0x202,0x246,0x8d7):
            x=xadd(0xffffffff,1,flags)
            self.assertEqual((x["memory"],x["source"]),(0,0xffffffff))
            self.assertEqual(x["flags"]&~ARITH,flags&~ARITH)
            good=cmpxchg(7,7,9,flags);bad=cmpxchg(7,8,9,flags)
            self.assertEqual((good["memory"],good["accumulator"]),(9,7))
            self.assertEqual((bad["memory"],bad["accumulator"]),(7,7))

    def test_inc_cf_and_dec_af_are_not_universally_equivalent(self):
        x=xadd(0xffffffff,1,2)
        inc=increment(0xffffffff,2)
        self.assertEqual(x["memory"],inc["memory"])
        self.assertNotEqual(x["flags"]&CF,inc["flags"]&CF)
        x=xadd(1,0xffffffff,2)
        dec=increment(1,2,decrement=True)
        self.assertEqual(x["memory"],dec["memory"])
        self.assertNotEqual(x["flags"]&AF,dec["flags"]&AF)

    def test_interlocked_return_contracts(self):
        self.assertEqual(return_contract("InterlockedExchangeAdd",7,3),7)
        self.assertEqual(return_contract("InterlockedIncrement",7),8)
        self.assertEqual(return_contract("InterlockedDecrement",7),6)

class Cx8Tests(unittest.TestCase):
    def test_slist_whole_header_and_sequence_wrap_limit(self):
        head=slist_pack(0x1000,3,7)
        self.assertEqual(slist_unpack(head),(0x1000,3,7))
        wrong_sequence=slist_pack(0x1000,3,8)
        result=cx8(wrong_sequence,head,slist_pack(0x2000,2,9),0x202)
        self.assertEqual(result['memory'],wrong_sequence)
        self.assertFalse(result['flags']&ZF)
        wrapped=slist_pack(0x1000,3,(7+65536)&65535)
        self.assertEqual(wrapped,head)  # finite sequence cannot prove universal ABA immunity

    def test_pointer_bit_lock_changes_observable_header(self):
        head=slist_pack(0x1000,1,5)
        self.assertNotEqual(slist_unpack(head|1),slist_unpack(head))

    def test_whole_head_result_and_flags(self):
        for flags in (2,0x202,0x8d7):
            for current in (0,1,0xffffffff,0x100000000,0xffffffffffffffff):
                for expected in (current,current^1,current^(1<<32)):
                    result=cx8(current,expected,0x123456789abcdef0,flags)
                    self.assertEqual(result["flags"]&~ZF,flags&~ZF)
                    self.assertEqual(bool(result["flags"]&ZF),current==expected)
                    self.assertEqual(result["memory"],0x123456789abcdef0 if current==expected else current)

    def test_split_cas_partial_publication_counterexample(self):
        case=split_pair_counterexample()
        self.assertNotEqual(case["whole_operation"]["memory"],case["split_memory"])
        self.assertNotEqual(case["high_retry_expected"],case["high_memory"])

    def test_every_admission_obligation_remains_enforced(self):
        admitted=Admission(recovery_bound=True)
        self.assertEqual(admission_obligations(admitted),[])
        bad=dict(cpl=3,cpus=2,non_pae=False,normal_ram=False,resident=False,writable=False,
                 stack_resident=False,aligned=False,code_or_stack_alias=True,
                 nmi_dma_or_other_agent=True,reentrant_observer=True,recovery_bound=False)
        for field,value in bad.items():
            with self.subTest(field=field):
                self.assertTrue(admission_obligations(replace(admitted,**{field:value})))

    def test_unconditional_sti_would_violate_if(self):
        result=cx8(1,1,2,2)
        self.assertEqual(result["flags"]&IF,0)
        self.assertNotEqual(result["flags"],result["flags"]|IF)

class CpuTests(unittest.TestCase):
    def test_debug_resume_and_v86_contexts_remain_unbound(self):
        self.assertEqual(call_context_obligations(0x202),[])
        for bit in (0x100,0x4000,0x10000,0x20000):
            self.assertTrue(call_context_obligations(0x202|bit))

    def test_explicit_cpuid_capabilities(self):
        for family in (3,4):
            for fpu in (False,True):
                self.assertEqual(cpuid_leaf(1,family,fpu),(family<<8,0,0,int(fpu)))
                self.assertEqual(cpuid_leaf(7,family,fpu),(0,0,0,0))
                verify_structure(cpuid_compat(family,fpu).code,"cpuid_compat")
        with self.assertRaises(ValueError):cpuid_compat(3,None)

    def test_probe_no_cpuid_and_extended_family(self):
        self.assertEqual(probe_mask(False,False),0)
        self.assertEqual(probe_mask(False,True),2)
        self.assertEqual(probe_mask(True,True,0),2)
        self.assertEqual(probe_mask(True,False,1,4<<8,0),3)
        self.assertEqual(probe_mask(True,False,1,4<<8,0x100),7)
        self.assertEqual(probe_mask(True,False,1,(15<<8)|(2<<20),0),3)
        self.assertEqual(probe_mask(True,False,1,3<<8,0x100),5)

class IsaTests(unittest.TestCase):
    def test_preserves_prefix_suffix_and_idempotence(self):
        for newline in ("\n","\r\n"):
            text="[Version]"+newline+"Keep=1"+newline+"[AddReg]"+newline+"; untouched"+newline+"[Other]"+newline+"Data=keep"+newline
            for codec,bom in (("latin1",b""),("utf-16le",b"\xff\xfe"),("utf-16be",b"\xfe\xff")):
                data=bom+text.encode(codec);out,report=update(data,sha(data))
                self.assertTrue(report["changed"]);self.assertEqual(verify(out),5)
                self.assertTrue(out.endswith(("[Other]"+newline+"Data=keep"+newline).encode(codec)))
                self.assertEqual(update(out,sha(out))[0],out)

    def test_conflicting_defaults_comments_and_deletion(self):
        text='[AddReg]\nHKLM,"SYSTEM\\CurrentControlSet\\Services\\atapi","Start",0x10003,4\n'
        data=text.encode("ascii");out,_=update(data,sha(data));self.assertEqual(verify(out),5)
        final=("[AddReg]\n"+render()+"HKLM,\"SYSTEM\\CurrentControlSet\\Services\\atapi\",\"Start\",4\n").encode()
        with self.assertRaises(ValueError):verify(final)
        rendered=("[AddReg]\n"+render()).replace('"isapnp"','"isapnp" ; comment').encode()
        self.assertEqual(verify(rendered),5)

    def test_bad_source_hash_and_missing_section_rejected(self):
        with self.assertRaises(ValueError):update(b"[AddReg]\n","0"*64)
        data=b"[Other]\n"
        with self.assertRaises(ValueError):update(data,sha(data))

    def test_original_inf_style_repeated_addreg_sections(self):
        data=b'[AddReg]\n; first\n[Upgrade]\n; keep\n[AddReg]\n; continuation\n[Other]\nkeep=1\n'
        out,_=update(data,sha(data))
        self.assertEqual(verify(out),5)
        self.assertTrue(out.startswith(data[:data.index(b'[Other]')]))
        self.assertTrue(out.endswith(b'[Other]\nkeep=1\n'))

if __name__=="__main__":unittest.main()

