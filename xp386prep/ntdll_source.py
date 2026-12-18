"""Historical NTDLL identity reconstruction from the caller's original Windows input.

Original functions/resources are read from that input, never embedded here.
Historical layout issues remain explicit: this output is not admitted for use.
"""
import json,struct
from .original import ROOT,identity
from .pe32 import PE32,align,checksum,span


def resource_leaves(data,pe):
    base,size=pe.directories[2];raw=pe.offset(base,size)
    found=[];seen=set()
    def walk(offset,path):
        if len(path)>3 or offset in seen or len(seen)>64 or offset<0 or offset+16>size:raise ValueError('Unbounded resource tree')
        seen.add(offset)
        header=span(data,raw+offset,16);named,ids=struct.unpack_from('<HH',header,12)
        if named or ids>64:raise ValueError('Expected bounded integer resource keys')
        if offset+16+ids*8>size:raise ValueError('Resource entries exceed directory bounds')
        for i in range(ids):
            key,target=struct.unpack('<II',span(data,raw+offset+16+i*8,8))
            if key&0x80000000:raise ValueError('Named resource not supported by this binding')
            if target&0x80000000:walk(target&0x7fffffff,path+(key,))
            else:
                if len(path)!=2:raise ValueError('Expected a resource language leaf')
                if target+16>size:raise ValueError('Resource data entry exceeds directory bounds')
                rva,n,codepage,reserved=struct.unpack('<IIII',span(data,raw+target,16))
                if reserved or rva<base or rva+n>base+size:raise ValueError('Invalid original resource payload')
                content=span(data,pe.offset(rva,n),n)
                found.append(dict(key=path+(key,),entry_offset=target,rva=rva,bytes=n,codepage=codepage,data=content))
    walk(0,())
    return found


def repack_resources(original,pe,new_rva,localized=False):
    leaves=resource_leaves(original,pe)
    if len(leaves)!=2 or {r['key'][:2] for r in leaves}!={(11,1),(16,1)} or (
        not localized and any(r['key'][2]!=1033 for r in leaves)
    ):raise ValueError('Original resources do not match this profile')
    base,size=pe.directories[2];head=min(r['rva']-base for r in leaves)
    if head!=160:raise ValueError('Unexpected resource directory extent')
    out=bytearray(original[pe.offset(base,head):pe.offset(base,head)+head])
    for row in sorted(leaves,key=lambda r:r['key']):
        out.extend(bytes(align(len(out),4)-len(out)))
        struct.pack_into('<IIII',out,row['entry_offset'],new_rva+len(out),row['bytes'],row['codepage'],0)
        out.extend(row['data'])
    return bytes(out)


def expanded_original_function(body):
    # The required opcode is LOCK CMPXCHG8B [EBP+0]; its bytes are ISA encodings.
    cas=body.find(bytes([0xf0,0x0f,0xc7,0x4d,0]))
    if cas<0 or body.find(bytes([0xf0,0x0f,0xc7,0x4d,0]),cas+1)>=0:raise ValueError('Expected one native CX8 instruction')
    pop=body.rfind(bytes([0x5d,0x5b]))
    prefix=bytearray(body[:pop]);ret=body[pop+2:]
    if pop<cas+5 or ret[:1] not in (b'\xc3',b'\xc2'):raise ValueError('Unexpected original epilogue')
    if len(ret)!=(1 if ret[0]==0xc3 else 3):raise ValueError('Unexpected return encoding')
    # Historical fixed recovery envelope: retain CAS/JNE, pad to CAS+18.
    new_pop=cas+18
    if len(prefix)>new_pop:raise ValueError('Original prefix exceeds recovery envelope')
    for i in range(len(prefix)-1):
        if prefix[i]==0x74 and i+2+struct.unpack_from('b',prefix,i+1)[0]==pop:
            prefix[i+1]=new_pop-i-2
    prefix.extend(bytes([0x90])*(new_pop-len(prefix)))
    prefix.extend(body[pop:pop+2])
    end=align(len(prefix)+len(ret),16)
    prefix.extend(bytes([0x90])*(end-len(prefix)-len(ret)))
    prefix.extend(ret)
    return bytes(prefix)


def build_ntdll(original,localized=False):
    facts=json.loads((ROOT/'patches/reference/ntdll-bindings.json').read_text(encoding='utf-8'))
    if identity(original)!=facts['input']:
        if not localized:raise ValueError('Exact original NTDLL identity required')
        from .setup386_language import check_variant
        check_variant('NTDLL.DLL',original)
    pe=PE32(original)
    if any(pe.directories[4]):raise ValueError('Embedded signing policy is unresolved')
    old=bytearray(original);new_base=facts['reference_image_base']
    delta=new_base-pe.image_base
    for rva in pe.relocations():
        at=pe.offset(rva,4);value=struct.unpack_from('<I',old,at)[0]
        struct.pack_into('<I',old,at,(value+delta)&0xffffffff)
    helper_rva=0x83000;helper_raw=525824;helpers=bytearray(512);destinations={}
    for i,row in enumerate(facts['original_functions']):
        at=pe.offset(row['rva'],row['bytes']);body=original[at:at+row['bytes']]
        if identity(body)!=dict(bytes=row['bytes'],sha256=row['sha256']):raise ValueError('Original function identity mismatch')
        emitted=expanded_original_function(body)
        if len(emitted)>79:raise ValueError('Function exceeds historical slot')
        begin=79*i;helpers[begin:begin+len(emitted)]=emitted
        if i<4:helpers[begin+len(emitted):begin+79]=bytes([0x90])*(79-len(emitted))
        destinations[row['rva']]=helper_rva+begin
    slots=facts['old_slots'];at=pe.offset(slots['rva'],slots['bytes'])
    if identity(original[at:at+slots['bytes']])!=dict(bytes=slots['bytes'],sha256=slots['sha256']):raise ValueError('Original slots differ')
    old[at:at+slots['bytes']]=bytes([0x90])*slots['bytes']
    for row in facts['call_sites']:
        at=pe.offset(row['rva'],5)
        if identity(original[at:at+5])!=dict(bytes=5,sha256=row['sha256']) or original[at]!=0xe8:raise ValueError('Original direct-call guard differs')
        struct.pack_into('<i',old,at+1,destinations[row['target']]-row['rva']-5)
    sections={s['name']:s for s in pe.sections}
    resources=repack_resources(original,pe,0x84000,localized)
    if len(resources)!=179812:raise ValueError('Resource repacking size mismatch')
    resources+=bytes(align(len(resources),pe.file_alignment)-len(resources))
    out=bytearray(len(original)+512)
    out[:pe.header_size]=old[:pe.header_size]
    layouts=[]
    for name,va,raw,size,virtual,flags in [
        ('.text',0x1000,1024,499712,499638,0x60000020),
        ('.data',0x7b000,500736,12800,18944,0xc0000040),
        ('.reloc',0x80000,513536,12288,11908,0x42000040),
        ('.cx8e',helper_rva,helper_raw,512,512,0xc0000000),
        ('.rsrc',0x84000,526336,180224,179812,0x40000040)]:
        if name=='.cx8e':payload=helpers
        elif name=='.rsrc':payload=resources
        else:
            s=sections[name];payload=old[s['raw']:s['raw']+s['raw_size']]
        if len(payload)!=size:raise ValueError('Section payload extent differs')
        out[raw:raw+size]=payload
        layouts.append(struct.pack('<8sIIIIIIHHI',name.encode().ljust(8,b'\0'),virtual,va,size,raw,0,0,0,0,flags))
    out[pe.table:pe.table+40*5]=b''.join(layouts)
    struct.pack_into('<H',out,pe.pe+6,5)
    struct.pack_into('<I',out,pe.pe+8,facts['reference_timestamp'])
    struct.pack_into('<I',out,pe.optional+8,0x32200)
    struct.pack_into('<I',out,pe.optional+28,new_base)
    struct.pack_into('<I',out,pe.optional+56,0xb0000)
    struct.pack_into('<II',out,pe.optional+96+2*8,0x84000,179812)
    struct.pack_into('<II',out,pe.optional+96+5*8,0x80000,11908)
    struct.pack_into('<I',out,pe.checksum_at,checksum(out,pe.checksum_at))
    candidate=bytes(out)
    return candidate,dict(name='NTDLL.DLL',input=identity(original),output=identity(candidate),matches_v15_reference=identity(candidate)==facts['reference'],
                         original_function_bytes_read_from_private_input=True,resource_payloads_preserved=True,
                         native_CX8_instruction_retained=True,call_sites_retargeted=len(facts['call_sites']),
                         mode='HISTORICAL_IDENTITY_ONLY',strict_admitted=False,performance_admitted=False,cpu_tested=False,
                         runtime_selector_integrated=False,exception_recovery_certified=False,
                         obligations=['Historical .cx8e lacks execute permission; no protection changes admitted',
                                      'Historical slot clearing overlaps exported entries; runtime reachability/admission unresolved',
                                      'Fresh build CPU/CX8 recovery and native regressions remain open'])
