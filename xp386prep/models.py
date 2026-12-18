"""Architecture-level reference models; not VM, CPU or Windows certification."""
from dataclasses import dataclass

CF,PF,AF,ZF,SF,IF,OF=1,4,0x10,0x40,0x80,0x200,0x800
ARITH=CF|PF|AF|ZF|SF|OF

def arithmetic(a,b,width=32,subtract=False):
    if width not in (8,16,32):raise ValueError("Unsupported width")
    mask=(1<<width)-1;sign=1<<(width-1);a&=mask;b&=mask
    full=a-b if subtract else a+b;result=full&mask
    flags=0
    if a<b if subtract else full>mask:flags|=CF
    if (result&255).bit_count()%2==0:flags|=PF
    if (a^b^result)&16:flags|=AF
    if result==0:flags|=ZF
    if result&sign:flags|=SF
    overflow=((a^b)&(a^result)&sign)if subtract else (~(a^b)&(a^result)&sign)
    if overflow:flags|=OF
    return result,flags

def merge(entry_flags,produced,mask):
    return (entry_flags&~mask)|(produced&mask)

def xadd(value,addend,entry_flags=0x202,width=32):
    result,flags=arithmetic(value,addend,width)
    return dict(memory=result,source=value&((1<<width)-1),flags=merge(entry_flags,flags,ARITH))

def cmpxchg(value,expected,desired,entry_flags=0x202,width=32):
    mask=(1<<width)-1;value&=mask;expected&=mask
    _,flags=arithmetic(expected,value,width,subtract=True)
    equal=expected==value
    return dict(memory=(desired&mask)if equal else value,accumulator=expected if equal else value,
                flags=merge(entry_flags,flags,ARITH))

def increment(value,entry_flags=0x202,width=32,decrement=False):
    result,flags=arithmetic(value,1,width,subtract=decrement)
    return dict(memory=result,flags=merge(entry_flags,flags,ARITH&~CF))

def cx8(current,expected,desired,entry_flags):
    current&=(1<<64)-1;expected&=(1<<64)-1;desired&=(1<<64)-1
    same=current==expected
    return dict(memory=desired if same else current,accumulator=expected if same else current,
                flags=merge(entry_flags,ZF if same else 0,ZF))

def split_pair_counterexample():
    # Low word matches, high word does not: first CAS has already published.
    current=(7<<32)|5;expected=(8<<32)|5;desired=(9<<32)|6
    partial=(current&0xffffffff00000000)|(desired&0xffffffff)
    return dict(current=current,expected=expected,desired=desired,
                whole_operation=cx8(current,expected,desired,0x202),
                split_memory=partial,high_retry_expected=8,high_memory=7,
                violations=["Partial write on overall mismatch",
                            "Stale high expectation can repeat without progress"])

@dataclass(frozen=True)
class Admission:
    cpl: int=0
    cpus: int=1
    non_pae: bool=True
    normal_ram: bool=True
    resident: bool=True
    writable: bool=True
    stack_resident: bool=True
    aligned: bool=True
    code_or_stack_alias: bool=False
    nmi_dma_or_other_agent: bool=False
    reentrant_observer: bool=False
    recovery_bound: bool=False

def admission_obligations(state):
    failures=[]
    for name,ok in (
        ("CPL0",state.cpl==0),("UP",state.cpus==1),("non-PAE",state.non_pae),
        ("normal RAM",state.normal_ram),("resident operand",state.resident),
        ("write permission",state.writable),("resident stack",state.stack_resident),
        ("alignment",state.aligned),("no code/stack alias",not state.code_or_stack_alias),
        ("no other observer",not state.nmi_dma_or_other_agent),
        ("no reentry",not state.reentrant_observer),("bound recovery",state.recovery_bound)):
        if not ok:failures.append(name)
    return failures

def cpuid_leaf(leaf,family,has_fpu):
    if family not in (3,4)or type(has_fpu)is not bool:raise ValueError("Explicit capability needed")
    if leaf==0:
        return (1,int.from_bytes(b"Genu","little"),int.from_bytes(b"ntel","little"),
                int.from_bytes(b"ineI","little"))
    if leaf==1:return (family<<8,0,0,int(has_fpu))
    return (0,0,0,0)

def probe_mask(id_changes,ac_changes,max_leaf=0,signature=0,features_edx=0):
    if not id_changes or max_leaf<1:
        return 2 if ac_changes else 0
    base=(signature>>8)&15
    family=base+((signature>>20)&255)if base==15 else base
    return 1|(2 if family>=4 else 0)|(4 if features_edx&0x100 else 0)

def native_routes(mask):
    """Selection model only; integration must bind and qualify the probe."""
    if type(mask) is not int or not 0<=mask<=7:
        raise ValueError('Invalid probe mask')
    return dict(cpuid=bool(mask&1),bswap=bool(mask&2),xadd=bool(mask&2),
                cmpxchg=bool(mask&2),cx8=bool(mask&1 and mask&4))

def return_contract(operation,old,delta=1,width=32):
    mask=(1<<width)-1
    if operation=="InterlockedExchangeAdd":return old&mask
    if operation=="InterlockedIncrement":return (old+1)&mask
    if operation=="InterlockedDecrement":return (old-1)&mask
    raise ValueError("Unknown return contract")

def call_context_obligations(flags):
    return [name for name,bit in (("TF",0x100),("NT",0x4000),("RF",0x10000),("VM",0x20000)) if flags&bit]

def slist_pack(pointer,depth,sequence):
    if not 0<=pointer<1<<32 or not 0<=depth<1<<16 or not 0<=sequence<1<<16:
        raise ValueError("SList field outside declared 32/16/16 layout")
    return pointer|(depth<<32)|(sequence<<48)

def slist_unpack(head):
    return head&0xffffffff,(head>>32)&0xffff,(head>>48)&0xffff

