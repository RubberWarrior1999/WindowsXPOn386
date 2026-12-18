"""Hash-bound component candidates from private original inputs; no live patching."""
import hashlib,json,struct
from pathlib import Path
from .component_sources import block16,esi_bswap,relative_jump
from .original import ROOT,identity
from .pe32 import PE32,checksum


def load_bindings(root=ROOT):
    return json.loads((Path(root)/'patches/reference/component-bindings.json').read_text(encoding='utf-8'))['components']


def build_component(name,original,*,family,cpuid_available,localized=False):
    if name not in ('ADVAPI32.DLL','KSECDD.SYS'):raise ValueError('Component source integration is still open')
    if family not in (3,4,5) or type(cpuid_available)is not bool:raise ValueError('Explicit qualified CPU profile required')
    if family==3 and cpuid_available:raise ValueError('Unsupported family-3 CPUID profile')
    binding=load_bindings()[name]
    if identity(original)!=binding['input']:
        if not localized:raise ValueError('Exact original component identity required')
        from .setup386_language import check_variant
        check_variant(name,original)
    pe=PE32(original)
    if any(pe.directories[4]):raise ValueError('Embedded signing policy is unresolved')
    out=bytearray(original);allowed=[];actions=[]
    def edit(rva,code,guard=None):
        at=pe.offset(rva,len(code))
        if guard and identity(original[at:at+len(code)])!=dict(bytes=guard['bytes'],sha256=guard['sha256']):
            raise ValueError('Original site precondition mismatch')
        if any(rva<r+4 and r<rva+len(code) for r in pe.relocations()):raise ValueError('A relocation owns the edit')
        out[at:at+len(code)]=code;allowed.append((at,at+len(code)))
    if name=='KSECDD.SYS' and not cpuid_available:
        for site in binding['cpuid_fallbacks']:
            # XOR r32,r/m32 with both EAX operands; architectural encoding,
            # chosen explicitly to reproduce the historical register-zero form.
            prefix=bytes([0x33,0xc0]) if site['zero_result'] else b''
            code=prefix+relative_jump(site['rva']+len(prefix),site['destination'])
            code+=b'\x90'*(site['bytes']-len(code))
            edit(site['rva'],code,site)
        actions.append('explicit-no-CPUID generic selection; native capable profile retains original')
    if family==3:
        spans={r['role']:r for r in binding['bswap']['spans']}
        block=spans['block16'];load=spans['load_bswap_esi'];space=spans['helper_space']
        edit(block['rva'],block16(),block)
        at=pe.offset(load['rva'],5)
        if identity(original[at:at+5])!=dict(bytes=load['bytes'],sha256=load['sha256']):raise ValueError('Load/BSWAP precondition mismatch')
        # The original load is read from the user's exact input, never bundled.
        helper=original[at:at+3]+esi_bswap()+relative_jump(space['rva']+3+len(esi_bswap()),load['rva']+5)
        if len(helper)!=19:raise ValueError('Unexpected source helper size')
        if identity(original[pe.offset(space['rva'],20):pe.offset(space['rva'],20)+20])!=dict(bytes=space['bytes'],sha256=space['sha256']):raise ValueError('Helper space identity mismatch')
        edit(space['rva'],helper)
        edit(load['rva'],relative_jump(load['rva'],space['rva']))
        section=next(s for s in pe.sections if s['name']==binding['bswap']['helper_section'])
        at=section['header']+8
        struct.pack_into('<I',out,at,binding['bswap']['new_virtual_size']);allowed.append((at,at+4))
        actions.append('historical family-3 BSWAP candidate; space ownership and live-state contracts remain open')
    if allowed:
        struct.pack_into('<I',out,pe.checksum_at,checksum(out,pe.checksum_at));allowed.append((pe.checksum_at,pe.checksum_at+4))
    candidate=bytes(out);result=PE32(candidate)
    if result.entry!=pe.entry or result.directories!=pe.directories or result.relocations()!=pe.relocations():raise ValueError('PE execution identity/relocations changed')
    if any(a['flags']!=b['flags'] for a,b in zip(pe.sections,result.sections)):raise ValueError('Section permissions changed')
    for at,(a,b)in enumerate(zip(original,candidate)):
        if a!=b and not any(lo<=at<hi for lo,hi in allowed):raise ValueError('Undeclared original byte change')
    return candidate,dict(name=name,input=identity(original),output=identity(candidate),family=family,cpuid_available=cpuid_available,
                         matches_v15_reference=identity(candidate)==binding['reference'],actions=actions,allowed_ranges=allowed,
                         native_bswap_retained=family>=4,native_cpuid_retained=cpuid_available,
                         runtime_selector_integrated=False,strict_admitted=False,performance_admitted=False,cpu_tested=False,
                         ownership_certified=False,exception_recovery_certified=False,
                         scope='Private, per-CPU experimental component. Identity is not execution equivalence; no installation or production admission.')
