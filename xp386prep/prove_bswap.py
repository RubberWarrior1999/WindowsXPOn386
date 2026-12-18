"""Symbolic bit-permutation proof of emitted BSWAP helper bodies.

Interprets only register moves, byte swaps, rotate and stack saves. No CPU/VM
is started. Every input bit is a distinct symbol, including original flags.
"""
from .verify_code import decode
REG=("eax","ecx","edx","ebx","esp","ebp","esi","edi")
BYTE=(("eax",0),("ecx",0),("edx",0),("ebx",0),
      ("eax",8),("ecx",8),("edx",8),("ebx",8))

def prove(data,destination):
    if destination not in REG or destination=="esp":raise ValueError("Unsupported destination")
    state={r:tuple((r,i)for i in range(32))for r in REG}
    original=dict(state);flags=tuple(("flags",i)for i in range(32))
    original_flags=flags;stack=[]
    for row in decode(data):
        at=row.offset;op=data[at]
        if 0x50<=op<=0x57:
            r=REG[op-0x50]
            if r=="esp":raise ValueError("Symbolic ESP operand not admitted")
            stack.append(state[r])
        elif 0x58<=op<=0x5f:
            r=REG[op-0x58]
            if r=="esp"or not stack:raise ValueError("Invalid symbolic pop")
            state[r]=stack.pop()
        elif op==0x9c:stack.append(flags)
        elif op==0x9d:
            if not stack:raise ValueError("Missing saved flags")
            flags=stack.pop()
        elif op==0x89:
            m=data[at+1]
            if m>>6!=3:raise ValueError("Memory outside bit-permutation model")
            state[REG[m&7]]=state[REG[(m>>3)&7]]
        elif op==0x86:
            m=data[at+1]
            if m>>6!=3:raise ValueError("Memory byte exchange not admitted")
            (lr,lo),(rr,ro)=BYTE[m&7],BYTE[(m>>3)&7]
            left=state[lr][lo:lo+8];right=state[rr][ro:ro+8]
            x=list(state[lr]);x[lo:lo+8]=right;state[lr]=tuple(x)
            x=list(state[rr]);x[ro:ro+8]=left;state[rr]=tuple(x)
        elif 0x91<=op<=0x97:
            r=REG[op-0x90]
            if r=='esp':raise ValueError('ESP exchange is outside the proof model')
            state['eax'],state[r]=state[r],state['eax']
        elif op==0xc1:
            m=data[at+1]
            if m>>6!=3 or (m>>3)&7 not in (0,1):raise ValueError("Only ROL/ROR admitted")
            r=REG[m&7];count=data[at+2]&31;old=state[r]
            state[r]=tuple(old[(i+(count if (m>>3)&7==1 else -count))%32]for i in range(32))
            # ROR modifies flags; POPFD must restore their original symbols.
            flags=tuple(("ror_flags",i)for i in range(32))
        elif op==0xc3:
            if stack:raise ValueError("Unbalanced symbolic stack")
        else:raise ValueError("Instruction outside BSWAP proof")
    expected=tuple((destination,(3-i//8)*8+i%8)for i in range(32))
    if state[destination]!=expected:raise ValueError("Output is not the required byte permutation")
    if any(state[r]!=original[r]for r in REG if r!=destination):
        raise ValueError("Another register changed")
    if flags!=original_flags:raise ValueError("Original flags not restored")
    return dict(destination=destination,all_input_bit_patterns=True,
                other_registers_preserved=True,flags_preserved=True,
                precondition="Ordinary call, TF/RF/VM/NT clear, valid nonfaulting stack; instruction-site recovery unbound",
                cpu_tested=False)

