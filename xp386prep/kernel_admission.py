"""Abstract dispatch admission; no Windows trap-frame or page-table binding."""
from dataclasses import dataclass
import struct
from .models import call_context_obligations

MEMORY={'xadd','cmpxchg','cmpxchg8b'}


def normalize_instruction(code,relocation_offsets,load_delta):
    """Undo declared HIGHLOW relocation fields in a copied instruction span.

    The loader identity, delta and relocation ownership must be established by
    the caller. This pure transform never reads or writes live kernel memory.
    """
    if not 1<=len(code)<=15 or type(load_delta)is not int or not -(1<<32)<load_delta<(1<<32):raise ValueError('Invalid normalized instruction context')
    offsets=list(relocation_offsets)
    if any(type(n)is not int for n in offsets)or offsets!=sorted(set(offsets))or any(n<0 or n+4>len(code)for n in offsets)or any(a+4>b for a,b in zip(offsets,offsets[1:])):raise ValueError('Relocation fields overlap or cross the instruction')
    result=bytearray(code)
    for at in offsets:struct.pack_into('<I',result,at,(struct.unpack_from('<I',result,at)[0]-load_delta)&0xffffffff)
    return bytes(result)


@dataclass(frozen=True)
class Context:
    vector:int=6
    flags:int=0x202
    cpl:int=0
    nesting_depth:int=0
    flat_32bit:bool=True
    cpu_initialized:bool=False
    cpuid:bool=False
    family_486_or_later:bool=False
    cx8:bool=False
    image_identity_matches:bool=False
    instruction_identity_matches:bool=False
    instruction_boundary_proved:bool=False
    frame_abi_bound:bool=False
    encoding_legal:bool=False
    frame_snapshot_bound:bool=False
    cpus:int=1
    lease_epoch_matches:bool=False
    normal_resident_writable:bool=False
    whole_span_nonfaulting:bool=False
    stack_nonfaulting:bool=False
    exclusive_observers:bool=False
    no_code_stack_alias:bool=False
    recovery_bound:bool=False

    def __post_init__(self):
        integers={'vector':(0,255),'flags':(0,0xffffffff),'cpl':(0,3),'nesting_depth':(0,65535),'cpus':(1,65535)}
        for name,value in self.__dict__.items():
            if name in integers:
                lo,hi=integers[name]
                if type(value)is not int or not lo<=value<=hi:raise ValueError('Invalid model context field: '+name)
            elif type(value)is not bool:raise ValueError('Boolean model evidence required: '+name)


def decide(operation,context):
    """Closed only as a model: a positive decision is not a Windows certificate."""
    c=context
    if operation not in MEMORY|{'bswap','cpuid','invlpg'}:return 'DELEGATE_UNKNOWN'
    if c.vector!=6 or c.cpl not in (0,3) or c.nesting_depth!=0 or not c.flat_32bit or call_context_obligations(c.flags):return 'DELEGATE_CONTEXT'
    if not c.cpu_initialized:return 'DELEGATE_INITIALIZATION'
    native=(operation in {'bswap','xadd','cmpxchg'} and c.family_486_or_later)or(operation=='cpuid' and c.cpuid)or(operation=='cmpxchg8b' and c.cpuid and c.cx8)or(operation=='invlpg' and c.family_486_or_later)
    if native:return 'DELEGATE_NATIVE'
    if not all((c.image_identity_matches,c.instruction_identity_matches,c.instruction_boundary_proved,c.frame_abi_bound,c.encoding_legal,c.frame_snapshot_bound,c.stack_nonfaulting)):
        return 'DELEGATE_IDENTITY_OR_FRAME'
    if operation=='invlpg':return 'DELEGATE_TLB_CONTRACT'
    if operation not in MEMORY:return 'MODEL_REGISTER_BACKEND_ONLY'
    if not(c.cpl==0 and c.cpus==1 and c.lease_epoch_matches and c.normal_resident_writable and c.whole_span_nonfaulting and c.exclusive_observers and c.no_code_stack_alias and c.recovery_bound):return 'DELEGATE_MEMORY_CONTRACT'
    return 'MODEL_UP_BACKEND_ONLY'


def recovery_action(commit_states,operation):
    if operation not in MEMORY:raise ValueError('Unknown memory recovery operation')
    states=set(commit_states)
    if not states or not states<={0,1,3}:raise ValueError('Invalid operand commit state')
    if operation=='cmpxchg8b' and 1 in states:return 'PARTIAL_PUBLICATION_NO_GENERAL_RECOVERY'
    if states=={0}:return 'REPLAY_ONLY_WITH_ORIGINAL_FRAME'
    done=3 if operation=='cmpxchg8b' else 1
    if states=={done}:return 'RESUME_WITH_SAVED_RESULT_NEVER_REEXECUTE'
    return 'OUTCOME_EVIDENCE_REQUIRED_NO_AUTOMATIC_RETRY'
