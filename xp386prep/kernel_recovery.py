"""Source-level commit-state maps; they do not bind Windows exception recovery."""
from .verify_code import decode
from .kernel_admission import recovery_action

PROGRAMS={'xadd_up_core':'xadd','cmpxchg_up_core':'cmpxchg','cx8_up_core':'cmpxchg8b'}


def operand_store(data,row):
    """Independently recognize the emitted MOV [EDI]/[EDI+4] operand stores."""
    if data[row.offset]!=0x89:return 0
    m=data[row.offset+1];mode=m>>6
    if m&7!=7:return 0
    if mode==0:return 1
    if mode==1 and data[row.offset+2]==4:return 2
    return 0


def map_program(data,name):
    operation=PROGRAMS[name];rows=decode(data);by={r.offset:r for r in rows}
    incoming={r.offset:set()for r in rows};todo=[(0,0)]
    while todo:
        offset,state=todo.pop()
        if state in incoming[offset]:continue
        incoming[offset].add(state);row=by[offset]
        # State at a faulting store is its state BEFORE the precise store.
        after=state|operand_store(data,row)
        if row.mnemonic=='ret':continue
        if row.target is not None:
            todo.append((row.target,after))
            if not row.conditional:continue
        todo.append((row.offset+row.size,after))
    return dict(name=name,operation=operation,entries=[dict(offset=r.offset,size=r.size,commit_before=sorted(incoming[r.offset]),action=recovery_action(incoming[r.offset],operation),stack_delta=r.stack)for r in rows],
                state_bits=dict(low_or_32bit_store=1,high_store=2),
                requires=['precise non-partial 32-bit stores','bound original-frame snapshot','resident stack and recovery record','qualified synchronization/observer domain'],
                Windows_recovery_bound=False,strict_admitted=False,performance_admitted=False)
