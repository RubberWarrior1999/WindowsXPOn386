"""Original source generators for isolated helper preparation.

No kernel hooks, trap-frame offsets, decoded Windows fragments or historical
recipe are read here. UP cores require a separately proved admission wrapper.
"""
from dataclasses import dataclass
from .assembler import Assembler,Mem

ARITH=0x8d5
ZF=0x40

@dataclass
class Program:
    name: str
    assembler: Assembler
    contract: dict

    @property
    def code(self):
        return self.assembler.finish()

def program(name,a,**contract):
    return Program(name,a,dict(stage="SYNTHETIC_SOURCE_PREPARATION",
                              windows_integrated=False,cpu_tested=False,
                              execution_context="32-bit ordinary call, TF/RF/VM/NT clear, valid resident stack; not an instruction-site substitute",
                              strict_admitted=False,**contract))

def cpu_probe():
    a=Assembler()
    a.emit("pushfd")
    for reg in ("ebx","ecx","edx","esi","edi"):a.emit("push",reg)
    # Saved flags are beneath five saved registers.
    a.emit("mov","ecx",Mem("esp",20))
    a.emit("mov","eax","ecx");a.emit("xor","eax",0x200000)
    a.emit("push","eax");a.emit("popfd")
    a.emit("pushfd");a.emit("pop","eax")
    a.emit("push","ecx");a.emit("popfd")
    a.emit("xor","eax","ecx");a.emit("test","eax",0x200000)
    a.branch("je","ac_probe")
    a.emit("xor","eax","eax");a.emit("cpuid")
    a.emit("test","eax",0xffffffff);a.branch("je","ac_probe")
    a.emit("mov","eax",1);a.emit("cpuid")
    a.emit("mov","edi","edx");a.emit("mov","esi","eax")
    a.emit("shr","eax",8);a.emit("and","eax",15)
    a.emit("cmp","eax",15);a.branch("jne","family_ready")
    a.emit("mov","edx","esi");a.emit("shr","edx",20)
    a.emit("and","edx",255);a.emit("add","eax","edx")
    a.label("family_ready")
    a.emit("mov","edx",1)  # bit 0: CPUID leaf 1 available
    a.emit("cmp","eax",4);a.branch("jb","cx8_probe")
    a.emit("or","edx",2)   # bit 1: family >= 4
    a.label("cx8_probe")
    a.emit("test","edi",0x100);a.branch("je","probe_result")
    a.emit("or","edx",4)   # CX8 is independent of the family gate.
    a.label("probe_result")
    a.emit("mov","eax","edx");a.branch("jmp","done")
    a.label("ac_probe")
    a.emit("mov","ecx",Mem("esp",20))
    a.emit("mov","eax","ecx");a.emit("xor","eax",0x40000)
    a.emit("push","eax");a.emit("popfd")
    a.emit("pushfd");a.emit("pop","eax")
    a.emit("push","ecx");a.emit("popfd")
    a.emit("xor","eax","ecx");a.emit("test","eax",0x40000)
    a.branch("je","family3")
    a.emit("mov","eax",2);a.branch("jmp","done")
    a.label("family3");a.emit("xor","eax","eax")
    a.label("done")
    for reg in ("edi","esi","edx","ecx","ebx"):a.emit("pop",reg)
    a.emit("popfd");a.emit("ret")
    return program("cpu_probe",a,privilege="FLAGS_PROBE_CONTEXT_REQUIRED",
                   returns="EAX mask: bit0 leaf1 usable, bit1 family>=4/AC, bit2 CPUID.CX8",
                   preserves="EBX ECX EDX ESI EDI EBP ESP and entry EFLAGS",
                   obligations=["Qualify EFLAGS.ID and AC behaviour on each target CPU",
                                "Aligned/resident stack and legal flag manipulation",
                                "No inference of CX8 from CPU family"])

def cpuid_compat(family,has_fpu):
    if family not in (3,4) or type(has_fpu) is not bool:
        raise ValueError("Explicit family 3/4 and FPU capability required")
    a=Assembler();a.emit("pushfd")
    a.emit("cmp","eax",0);a.branch("je","leaf0")
    a.emit("cmp","eax",1);a.branch("je","leaf1")
    for reg in ("eax","ebx","ecx","edx"):a.emit("xor",reg,reg)
    a.branch("jmp","done")
    a.label("leaf0")
    a.emit("mov","eax",1)
    for reg,text in (("ebx",b"Genu"),("edx",b"ineI"),("ecx",b"ntel")):
        a.emit("mov",reg,int.from_bytes(text,"little"))
    a.branch("jmp","done")
    a.label("leaf1")
    a.emit("mov","eax",family<<8)
    a.emit("xor","ebx","ebx");a.emit("xor","ecx","ecx")
    a.emit("mov","edx",1 if has_fpu else 0)
    a.label("done");a.emit("popfd");a.emit("ret")
    return program("cpuid_compat",a,privilege="ORDINARY_CALLABLE_BODY_ONLY",
                   configuration=dict(family=family,fpu=has_fpu,vendor="GenuineIntel",max_leaf=1),
                   returns="EAX EBX ECX EDX for leaves 0,1; zero for other leaves",
                   preserves="EFLAGS ESI EDI EBP ESP",
                   obligations=["Synthetic compatibility identity, not hardware identification",
                                "Does not emulate an FPU or alter EFLAGS.ID detection",
                                "Trap admission, fault-frame ABI, recovery and resume still unbound"])

def _enter_up(a):
    a.emit("pushfd");a.emit("cli")
    a.emit("push","esi");a.emit("push","ebx")

def _leave_arithmetic(a):
    # EFLAGS at entry remains at [ESP+8]. EBX holds arithmetic result flags.
    a.emit("and","ebx",ARITH)
    a.emit("and",Mem("esp",8),(~ARITH)&0xffffffff)
    a.emit("or",Mem("esp",8),"ebx")
    a.emit("pop","ebx");a.emit("pop","esi")
    a.emit("popfd");a.emit("ret")

def _up_contract():
    return dict(privilege="CPL0_UP_NONPAE_NORMAL_RAM_ONLY",
                obligations=["Resident writable operand and stack; no fault in critical window",
                             "Write permission required even for a failed CMPXCHG",
                             "No NMI/DMA/MP/reentrant observer admitted by this core",
                             "Independent admission, LOCK domain and recovery proof required",
                             "Not a universal Strict or Performance replacement"])

def xadd_up():
    a=Assembler();_enter_up(a)
    a.emit("mov","esi",Mem("edi"));a.emit("mov","ebx","esi")
    a.emit("add","ebx","eax");a.emit("mov",Mem("edi"),"ebx")
    a.emit("mov","eax","esi");a.emit("pushfd");a.emit("pop","ebx")
    _leave_arithmetic(a)
    return program("xadd_up_core",a,abi="EDI=address, EAX=addend; EAX returns old value",
                   preserves="Other GPRs; non-arithmetic EFLAGS including IF",
                   **_up_contract())

def cmpxchg_up():
    a=Assembler();_enter_up(a)
    a.emit("mov","esi",Mem("edi"));a.emit("cmp","eax","esi")
    a.emit("pushfd");a.emit("pop","ebx")
    a.branch("jne","failed")
    a.emit("mov",Mem("edi"),"ecx");a.branch("jmp","merge_flags")
    a.label("failed");a.emit("mov","eax","esi")
    a.label("merge_flags");_leave_arithmetic(a)
    return program("cmpxchg_up_core",a,abi="EDI=address, EAX=expected, ECX=desired",
                   preserves="Other GPRs; non-arithmetic EFLAGS including IF",
                   **_up_contract())

def cx8_up():
    a=Assembler();a.emit("pushfd");a.emit("cli")
    a.emit("push","esi");a.emit("push","ebp")
    a.emit("mov","esi",Mem("edi"));a.emit("mov","ebp",Mem("edi",4))
    a.emit("cmp","eax","esi");a.branch("jne","failed")
    a.emit("cmp","edx","ebp");a.branch("jne","failed")
    a.emit("mov",Mem("edi"),"ebx");a.emit("mov",Mem("edi",4),"ecx")
    a.emit("or",Mem("esp",8),ZF);a.branch("jmp","done")
    a.label("failed")
    a.emit("mov","eax","esi");a.emit("mov","edx","ebp")
    a.emit("and",Mem("esp",8),(~ZF)&0xffffffff)
    a.label("done");a.emit("pop","ebp");a.emit("pop","esi")
    a.emit("popfd");a.emit("ret")
    return program("cx8_up_core",a,abi="EDI=address; EDX:EAX expected; ECX:EBX desired",
                   preserves="EBX ECX ESI EDI EBP ESP; all EFLAGS except ZF, including IF",
                   extra_requirements=["8-byte alignment", "Full-head comparison before either store"],
                   **_up_contract())

def bswap(reg="eax"):
    if reg not in ("eax","ecx","edx","ebx","ebp","esi","edi"):
        raise ValueError("ESP is not a supported destination")
    a=Assembler();a.emit("pushfd")
    if reg!="eax":a.emit("push","eax");a.emit("mov","eax",reg)
    a.emit("xchg8","al","ah");a.emit("ror","eax",16);a.emit("xchg8","al","ah")
    if reg!="eax":a.emit("mov",reg,"eax");a.emit("pop","eax")
    a.emit("popfd");a.emit("ret")
    return program("bswap_"+reg,a,privilege="CALLABLE_WITH_VALID_STACK",
                   returns=reg+" byte-swapped",preserves="Other GPRs and EFLAGS",
                   obligations=["Instruction-site stack, exception and alias behaviour remains unbound"])

def invlpg_386():
    a=Assembler();a.emit("push","eax")
    a.emit("mov","eax","cr3");a.emit("mov","cr3","eax")
    a.emit("pop","eax");a.emit("ret")
    return program("invlpg_386_core",a,privilege="CPL0_386_PAGING_CONTEXT",
                   preserves="GPRs and EFLAGS",
                   obligations=["Full local TLB reload, not selective INVLPG",
                                "CPU gate, CR3 validity and recovery unbound",
                                "No performance or later-CPU equivalence claim"])

def bank(family,has_fpu):
    return [cpu_probe(),cpuid_compat(family,has_fpu),xadd_up(),cmpxchg_up(),cx8_up(),
            *[bswap(r)for r in ("eax","ecx","edx","ebx","ebp","esi","edi")],invlpg_386()]

