"""Independent decoder/CFG checker for the emitted instruction subset.

This verifier never imports the source encoder or the historical patch tools.
It establishes decoding, branch and stack properties, not Windows correctness.
"""
from dataclasses import dataclass
import hashlib,json,struct
from pathlib import Path

@dataclass(frozen=True)
class Instruction:
    offset: int
    size: int
    mnemonic: str
    stack: int=0
    target: int|None=None
    conditional: bool=False

def decode(data):
    rows=[];at=0
    def need(n):
        if at+n>len(data):raise ValueError("Truncated machine instruction")
    def rm_end(pos):
        if pos>=len(data):raise ValueError("Missing ModRM")
        m=data[pos];pos+=1;mode=m>>6;rm=m&7
        if mode!=3 and rm==4:
            if pos>=len(data)or data[pos]!=0x24:raise ValueError("Unsupported SIB")
            pos+=1
        if mode==0 and rm==5:raise ValueError("Absolute address not allowed in source helper")
        pos+=1 if mode==1 else 4 if mode==2 else 0
        if pos>len(data):raise ValueError("Truncated memory operand")
        return pos,(m>>3)&7
    while at<len(data):
        start=at;op=data[at];name=None;stack=0;target=None;conditional=False
        if 0x50<=op<=0x57:name="push";stack=4;at+=1
        elif 0x58<=op<=0x5f:name="pop";stack=-4;at+=1
        elif op in (0x9c,0x9d,0xfa,0xc3):
            name={0x9c:"pushfd",0x9d:"popfd",0xfa:"cli",0xc3:"ret"}[op]
            stack=4 if op==0x9c else -4 if op==0x9d else 0;at+=1
        elif 0x90<=op<=0x97:
            name='nop' if op==0x90 else 'xchg32';at+=1
        elif op==0x68:need(5);name="push";stack=4;at+=5
        elif 0xb8<=op<=0xbf:need(5);name="mov";at+=5
        elif op==0xe9:
            need(5);name="jmp";target=at+5+struct.unpack_from("<i",data,at+1)[0];at+=5
        elif op==0x0f:
            need(2);second=data[at+1]
            if second==0xa2:name="cpuid";at+=2
            elif second in (0x20,0x22):
                need(3)
                if data[at+2]!=0xd8:raise ValueError("Only EAX/CR3 transfer admitted")
                name="mov_cr3";at+=3
            elif second in (0x82,0x83,0x84,0x85):
                need(6);name={0x82:"jb",0x83:"jae",0x84:"je",0x85:"jne"}[second]
                target=at+6+struct.unpack_from("<i",data,at+2)[0];conditional=True;at+=6
            else:raise ValueError("Unsupported 0F opcode")
        elif op in (0x89,0x8b,0x01,0x09,0x21,0x29,0x31,0x39,0x3b,0x86):
            name={0x89:"mov",0x8b:"mov",0x01:"add",0x09:"or",0x21:"and",
                  0x29:"sub",0x31:"xor",0x39:"cmp",0x3b:"cmp",0x86:"xchg"}[op]
            at,_=rm_end(at+1)
        elif op in (0x81,0xf7,0xc1,0xff):
            at,field=rm_end(at+1)
            if op==0x81:
                names={0:"add",1:"or",4:"and",5:"sub",6:"xor",7:"cmp"}
                if field not in names:raise ValueError("Unsupported arithmetic group")
                name=names[field];at+=4
            elif op==0xf7:
                if field!=0:raise ValueError("Only immediate TEST admitted")
                name="test";at+=4
            elif op==0xc1:
                if field not in (0,1,5):raise ValueError("Unsupported shift")
                name={0:'rol',1:'ror',5:'shr'}[field];at+=1
            else:
                if field!=6:raise ValueError("Only PUSH r/m admitted")
                name="push";stack=4
            if at>len(data):raise ValueError("Truncated immediate")
        else:
            raise ValueError("Instruction outside preparation subset at "+str(at))
        rows.append(Instruction(start,at-start,name,stack,target,conditional))
    return rows

def verify_structure(data,name):
    rows=decode(data);by_offset={r.offset:r for r in rows}
    if not rows:raise ValueError("Empty program")
    for row in rows:
        if row.target is not None and row.target not in by_offset:
            raise ValueError("Branch outside instruction boundaries")
        if row.mnemonic=="cpuid"and name!="cpu_probe":
            raise ValueError("CPUID outside the feature-detection helper")
        if row.mnemonic=="cli"and name not in ("xadd_up_core","cmpxchg_up_core","cx8_up_core"):
            raise ValueError("CLI outside a conditional kernel core")
        if row.mnemonic=="mov_cr3"and name!="invlpg_386_core":
            raise ValueError("CR3 transfer outside its conditional core")
    visited={};todo=[(0,0)];returns=0
    while todo:
        offset,depth=todo.pop()
        if offset in visited:
            if visited[offset]!=depth:raise ValueError("Inconsistent stack depth at merge")
            continue
        if offset not in by_offset:raise ValueError("Execution falls off program")
        visited[offset]=depth;row=by_offset[offset];depth+=row.stack
        if depth<0:raise ValueError("Stack underflow")
        if row.mnemonic=="ret":
            if depth:raise ValueError("Unbalanced stack at return")
            returns+=1;continue
        if row.target is not None:
            todo.append((row.target,depth))
            if not row.conditional:continue
        todo.append((offset+row.size,depth))
    if not returns or len(visited)!=len(rows):
        raise ValueError("Unreachable code or no checked return")
    return dict(instructions=len(rows),returns=returns,stack_balanced=True,
                static_only=True,cpu_execution=False)

def verify_bank(directory):
    directory=Path(directory)
    manifest=json.loads((directory/"bank.json").read_text(encoding="utf-8"))
    if manifest["format"]!="xp386-source-bank-1":raise ValueError("Unknown bank")
    expected_names={'cpu_probe','cpuid_compat','xadd_up_core','cmpxchg_up_core','cx8_up_core',
                    'invlpg_386_core',*('bswap_'+r for r in ('eax','ecx','edx','ebx','ebp','esi','edi'))}
    rows=manifest.get('programs',[])
    if len(rows)!=13 or {r['name'] for r in rows}!=expected_names:
        raise ValueError('Incomplete or unexpected source program set')
    configuration=manifest.get('synthetic_cpuid',{})
    if configuration.get('family') not in (3,4) or type(configuration.get('fpu')) is not bool:
        raise ValueError('Invalid synthetic CPU configuration')
    reports=[]
    for row in manifest["programs"]:
        name=row["name"]
        if not name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_"for c in name):
            raise ValueError("Unsafe program name")
        data=(directory/(name+".bin")).read_bytes()
        if len(data)!=row["bytes"]or hashlib.sha256(data).hexdigest()!=row["sha256"]:
            raise ValueError("Code identity mismatch")
        for suffix,key in ((".asm","assembly_sha256"),(".listing.json","listing_sha256")):
            if hashlib.sha256((directory/(name+suffix)).read_bytes()).hexdigest()!=row[key]:
                raise ValueError("Source/listing identity mismatch")
        listing=json.loads((directory/(name+".listing.json")).read_text())
        decoded=decode(data)
        expected=[(r["offset"],r["size"],"xchg"if r["mnemonic"]=="xchg8"else
                   "mov_cr3"if r["mnemonic"]=="mov"and "cr3"in r["operands"]else r["mnemonic"])
                  for r in listing]
        if expected!=[(r.offset,r.size,r.mnemonic)for r in decoded]:
            raise ValueError("Source listing and independent decode differ")
        for source,instruction in zip(listing,decoded):
            if instruction.target is not None:
                if instruction.target!=row['labels'].get(source['operands'][0]):
                    raise ValueError('Branch does not resolve to its source label')
        report=dict(name=name,**verify_structure(data,name))
        if name.startswith('bswap_'):
            from .prove_bswap import prove
            report['bit_permutation_proof']=prove(data,name.removeprefix('bswap_'))
        reports.append(report)
    if len({r["name"]for r in reports})!=len(reports):raise ValueError("Duplicate program")
    return dict(programs=reports,status="SOURCE_BANK_STATIC_CHECKS_PASS",
                windows_integrated=False,cpu_tested=False,pit_measured=False)

