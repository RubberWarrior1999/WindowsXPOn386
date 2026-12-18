"""Small 32-bit x86 encoder for these source-defined synthetic helpers.

No .byte directive, external object import or historical kernel payload.
This is not a general assembler and does not execute the emitted instructions.
"""
from dataclasses import dataclass
import struct

REG = {n:i for i,n in enumerate(("eax","ecx","edx","ebx","esp","ebp","esi","edi"))}
REG8 = {n:i for i,n in enumerate(("al","cl","dl","bl","ah","ch","dh","bh"))}
COND = {"je":0x84,"jne":0x85,"jb":0x82,"jae":0x83}
GROUP = {"add":0,"or":1,"and":4,"sub":5,"xor":6,"cmp":7}
BINARY = {"add":0x01,"or":0x09,"and":0x21,"sub":0x29,"xor":0x31,"cmp":0x39}

@dataclass(frozen=True)
class Mem:
    base: str
    displacement: int = 0

def u32(n):
    if type(n) is not int or not -(1<<31) <= n < (1<<32):
        raise ValueError("Immediate outside 32 bits")
    return struct.pack("<I",n & 0xffffffff)

def operand(value):
    if isinstance(value,Mem):
        d=value.displacement
        return "dword ["+value.base+("+"+str(d) if d>0 else str(d) if d else "")+"]"
    return hex(value) if isinstance(value,int) else str(value)

def modrm(field,target):
    if isinstance(target,str):
        return bytes([0xc0 | field<<3 | REG[target]])
    if not isinstance(target,Mem) or target.base not in REG:
        raise ValueError("Unsupported operand")
    base=REG[target.base];d=target.displacement
    if type(d) is not int or not -(1<<31)<=d<(1<<31):
        raise ValueError("Displacement outside signed 32 bits")
    if d==0 and base!=5:mode=0;tail=b""
    elif -128<=d<=127:mode=1;tail=struct.pack("b",d)
    else:mode=2;tail=struct.pack("<i",d)
    return bytes([(mode<<6)|(field<<3)|base])+(b"\x24" if base==4 else b"")+tail

class Assembler:
    def __init__(self):
        self.data=bytearray()
        self.labels={}
        self.fixups=[]
        self.listing=[]

    def label(self,name):
        if name in self.labels:
            raise ValueError("Duplicate label")
        self.labels[name]=len(self.data)

    def emit(self,mnemonic,*args):
        if mnemonic in {"pushfd","popfd","cli","ret","cpuid"}:
            if args:raise ValueError("Unexpected operands")
            blob={"pushfd":b"\x9c","popfd":b"\x9d","cli":b"\xfa","ret":b"\xc3","cpuid":b"\x0f\xa2"}[mnemonic]
        elif mnemonic in {"push","pop"}:
            if len(args)!=1:raise ValueError("Expected one operand")
            arg=args[0]
            if isinstance(arg,str) and arg in REG:
                blob=bytes([(0x50 if mnemonic=="push" else 0x58)+REG[arg]])
            elif mnemonic=="push" and isinstance(arg,int):
                blob=b"\x68"+u32(arg)
            elif mnemonic=="push" and isinstance(arg,Mem):
                blob=b"\xff"+modrm(6,arg)
            else:raise ValueError("Unsupported stack operand")
        elif mnemonic=="mov":
            if len(args)!=2:raise ValueError("Expected two operands")
            dst,src=args
            if (dst,src)==("eax","cr3"):blob=b"\x0f\x20\xd8"
            elif (dst,src)==("cr3","eax"):blob=b"\x0f\x22\xd8"
            elif isinstance(dst,str) and dst in REG and isinstance(src,int):
                blob=bytes([0xb8+REG[dst]])+u32(src)
            elif isinstance(dst,str) and dst in REG and isinstance(src,Mem):
                blob=b"\x8b"+modrm(REG[dst],src)
            elif isinstance(src,str) and src in REG and (isinstance(dst,Mem) or dst in REG):
                blob=b"\x89"+modrm(REG[src],dst)
            else:raise ValueError("Unsupported MOV")
        elif mnemonic in BINARY:
            if len(args)!=2:raise ValueError("Expected two operands")
            dst,src=args
            if isinstance(src,int):
                blob=b"\x81"+modrm(GROUP[mnemonic],dst)+u32(src)
            elif isinstance(src,str) and src in REG:
                blob=bytes([BINARY[mnemonic]])+modrm(REG[src],dst)
            elif mnemonic=="cmp" and isinstance(dst,str) and dst in REG and isinstance(src,Mem):
                blob=b"\x3b"+modrm(REG[dst],src)
            else:raise ValueError("Unsupported arithmetic form")
        elif mnemonic=="test":
            dst,src=args
            if not isinstance(src,int):raise ValueError("Immediate TEST only")
            blob=b"\xf7"+modrm(0,dst)+u32(src)
        elif mnemonic in {"shr","ror"}:
            reg,count=args
            if reg not in REG or type(count) is not int or not 0<=count<=31:
                raise ValueError("Invalid shift")
            blob=b"\xc1"+modrm(5 if mnemonic=="shr" else 1,reg)+bytes([count])
        elif mnemonic=="xchg8":
            left,right=args
            blob=b"\x86"+bytes([0xc0|(REG8[right]<<3)|REG8[left]])
        elif mnemonic=='xchg32':
            left,right=args
            if left=='eax' and right in REG:blob=bytes([0x90+REG[right]])
            elif right=='eax' and left in REG:blob=bytes([0x90+REG[left]])
            else:raise ValueError('Only EAX register exchange is supported')
        elif mnemonic=='rol':
            reg,count=args
            if reg not in REG or type(count)is not int or not 0<=count<=31:raise ValueError('Invalid rotate')
            blob=b'\xc1'+modrm(0,reg)+bytes([count])
        elif mnemonic=='lea':
            reg,source=args
            if reg not in REG or not isinstance(source,Mem):raise ValueError('Expected LEA register/memory')
            blob=b'\x8d'+modrm(REG[reg],source)
        elif mnemonic=='push8':
            if len(args)!=1 or type(args[0])is not int or not -128<=args[0]<=127:raise ValueError('Invalid signed push byte')
            blob=b'\x6a'+struct.pack('b',args[0])
        elif mnemonic in ('cld','lodsd','stosd','nop'):
            if args:raise ValueError('Unexpected string-instruction operands')
            blob=bytes([{'cld':0xfc,'lodsd':0xad,'stosd':0xab,'nop':0x90}[mnemonic]])
        else:
            raise ValueError("Unknown source instruction")
        at=len(self.data);self.data.extend(blob)
        self.listing.append(dict(offset=at,size=len(blob),mnemonic=mnemonic,operands=[operand(x) for x in args]))

    def branch(self,mnemonic,label):
        if mnemonic=="jmp":prefix=b"\xe9"
        elif mnemonic in COND:prefix=bytes([0x0f,COND[mnemonic]])
        else:raise ValueError("Unsupported branch")
        at=len(self.data);self.data.extend(prefix+bytes(4))
        self.fixups.append((len(self.data)-4,label))
        self.listing.append(dict(offset=at,size=len(prefix)+4,mnemonic=mnemonic,operands=[label]))

    def finish(self):
        result=bytearray(self.data)
        for at,label in self.fixups:
            if label not in self.labels:raise ValueError("Unresolved label: "+label)
            delta=self.labels[label]-at-4
            if not -(1<<31)<=delta<(1<<31):raise ValueError("Branch out of range")
            struct.pack_into("<i",result,at,delta)
        return bytes(result)

    def text(self):
        reverse={}
        for name,at in self.labels.items():reverse.setdefault(at,[]).append(name)
        lines=["BITS 32","; Generated from source; synthetic helper, no Windows integration."]
        for row in self.listing:
            lines.extend(x+":" for x in reverse.get(row["offset"],[]))
            mnemonic="xchg" if row["mnemonic"]in ('xchg8','xchg32') else 'push' if row['mnemonic']=='push8' else row["mnemonic"]
            lines.append("    "+mnemonic+(" "+", ".join(row["operands"]) if row["operands"] else ""))
        return "\n".join(lines)+"\n"

