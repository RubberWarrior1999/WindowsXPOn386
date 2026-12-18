"""Independent component output checks. Does not import any component constructor."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from xp386prep.original import identity,load_inputs
from xp386prep.pe32 import PE32
from verify_rc5 import pe_check


def check_unchanged(original,candidate,ranges):
    if len(original)!=len(candidate):raise ValueError('Unexpected component size change')
    for i,(a,b)in enumerate(zip(original,candidate)):
        if a!=b and not any(lo<=i<hi for lo,hi in ranges):raise ValueError('Change outside permitted component spans')


def verify_specialized(name,source,candidate,target,cpuid):
    if target not in ('386','486','pentium') or type(cpuid)is not bool:raise ValueError('Invalid CPU specialization')
    if target=='386' and cpuid:raise ValueError('Unsupported family-3 CPUID profile')
    native_bswap=target!='386'
    if name=='ADVAPI32.DLL' and native_bswap:
        if candidate!=source:raise ValueError('Native ADVAPI must remain identical to original')
    elif name=='KSECDD.SYS' and native_bswap and cpuid:
        if candidate!=source:raise ValueError('Native KSECDD must remain identical to original')
    elif name=='NTDLL.DLL':
        if candidate!=source:raise ValueError('CPU candidate must retain the original NTDLL native instructions')
    elif name=='KSECDD.SYS' and native_bswap:
        # Independent interpretation of the two declared jumps, not constructor bytes.
        p=PE32(source);q=PE32(candidate)
        allowed=[(p.checksum_at,p.checksum_at+4)]
        for rva,n,destination,zero in ((0x92ed,5,0x932f,False),(0xe274,8,0xe2f6,True)):
            at=p.offset(rva,n);block=candidate[at:at+n];offset=2 if zero else 0
            if zero and block[:2]!=bytes([0x33,0xc0]):raise ValueError('Generic selection must clear EAX')
            if block[offset]!=0xe9 or rva+offset+5+struct.unpack_from('<i',block,offset+1)[0]!=destination:raise ValueError('Generic selection destination differs')
            if zero and block[-1]!=0x90:raise ValueError('Unexpected instruction padding')
            allowed.append((at,at+n))
        check_unchanged(source,candidate,allowed)
        if p.sections!=q.sections or p.directories!=q.directories:raise ValueError('Native section layout changed')
    else:
        expected=json.loads((ROOT/'patches/reference/reference.json').read_text(encoding='utf-8'))
        wanted=next(r['output'] for r in expected['files']if r['name']==name)
        if identity(candidate)!=wanted:raise ValueError('Family-3 historical component differs')
    return dict(name=name,native_bswap_preserved=native_bswap if name!='NTDLL.DLL' else None)


def verify(directory,inputs):
    directory=Path(directory).resolve();inputs=Path(inputs).resolve()
    if (directory/'INCOMPLETE.json').exists():raise ValueError('Incomplete component construction')
    report=json.loads((directory/'COMPONENTS.json').read_text(encoding='utf-8'))
    for field in ('full_v15_reconstruction','runtime_selector_integrated','strict_admitted','performance_admitted','cpu_tested','installable','Windows_or_ISO_installed'):
        if report.get(field)is not False:raise ValueError('Unsupported admission claim: '+field)
    mode=report.get('mode')
    if mode not in ('historical-reference','cpu-candidate'):raise ValueError('Unknown construction mode')
    if mode=='historical-reference' and (report.get('target')!='386-historical' or report.get('cpuid_available')is not False):raise ValueError('Historical reconstruction cannot claim native CPU selection')
    names={'ADVAPI32.DLL','KSECDD.SYS','NTDLL.DLL'}
    if {r['name'] for r in report['components']}!=names or len(report['components'])!=3:raise ValueError('Incomplete component subset')
    if {p.name for p in directory.iterdir()}!=names|{'COMPONENTS.json'}:raise ValueError('Unexpected or missing component files')
    original={r['name']:r['expanded'] for r in load_inputs()['files']}
    references={r['name']:r['output'] for r in json.loads((ROOT/'patches/reference/reference.json').read_text(encoding='utf-8'))['files']}
    checks=[]
    for row in report['components']:
        if row.get('strict_admitted')is not False or row.get('performance_admitted')is not False:raise ValueError('Component admission is still open')
        name=row['name'];p=(inputs/name).resolve();candidate_path=(directory/name).resolve()
        if not p.is_relative_to(inputs) or not candidate_path.is_relative_to(directory):raise ValueError('Component resolves outside supplied directories')
        source=p.read_bytes();candidate=candidate_path.read_bytes()
        if identity(source)!=original[name] or identity(candidate)!=row['output']:raise ValueError('Original/output identity mismatch')
        pe_check(candidate)
        a=PE32(source);b=PE32(candidate)
        if a.entry!=b.entry or a.relocations()!=b.relocations():raise ValueError('Entry/relocation identity changed')
        if mode=='historical-reference':
            if identity(candidate)!=references[name] or row.get('matches_v15_reference')is not True:raise ValueError('Historical identity mismatch')
            checks.append(dict(name=name,exact_v15_identity=True))
        else:checks.append(verify_specialized(name,source,candidate,report['target'],report['cpuid_available']))
    kernel=report['kernel']
    if kernel.get('ready_for_kernel_construction')is not False or kernel.get('status')!='KERNEL_SOURCE_CLOSURE_OPEN':raise ValueError('Unproved kernel completion')
    if not kernel.get('obligations') or any(r['state']!='OPEN' for r in kernel['obligations']):raise ValueError('Kernel obligations were silently waived')
    return dict(status='COMPONENT_SUBSET_VERIFIED_KERNEL_OPEN',mode=mode,components=checks,
                full_v15_reconstruction=False,installable=False,strict_admitted=False,performance_admitted=False,
                CPU_execution_verified=False,remaining_kernel_source_closure=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--inputs',type=Path,required=True);a=p.parse_args()
    try:print(json.dumps(verify(a.directory,a.inputs),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError)as error:p.exit(2,str(error)+'\n')


if __name__=='__main__':main()
