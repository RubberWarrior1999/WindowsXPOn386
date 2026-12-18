"""Build private component candidates from exact original inputs; never installs them."""
import argparse,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from xp386prep.components import build_component
from xp386prep.ntdll_source import build_ntdll
from xp386prep.kernel_sources import plan_kernel
from xp386prep.original import load_inputs,check_bytes,identity
from xp386prep.artifacts import canonical


def prepare(inputs,mode,target,cpuid):
    if mode not in ('historical-reference','cpu-candidate'):raise ValueError('Explicit construction mode required')
    if mode=='historical-reference':
        if target is not None or cpuid is not None:raise ValueError('Historical identity mode cannot override CPU routes; use cpu-candidate mode')
        family,capability=3,False
    else:
        if target not in ('386','486','pentium') or cpuid not in ('present','absent'):raise ValueError('CPU candidates require explicit target and CPUID capability')
        family={'386':3,'486':4,'pentium':5}[target];capability=cpuid=='present'
    catalog={r['name']:r for r in load_inputs()['files']}
    sources={}
    for name in ('NTOSKRNL.EXE','NTDLL.DLL','KSECDD.SYS','ADVAPI32.DLL'):
        p=(inputs/name).resolve()
        if not p.is_relative_to(inputs.resolve()) or p.stat().st_size!=catalog[name]['expanded']['bytes']:raise ValueError('Input path or size differs: '+name)
        source=p.read_bytes();check_bytes(source,catalog[name]['expanded']);sources[name]=source
    outputs={};reports=[]
    for name in ('ADVAPI32.DLL','KSECDD.SYS'):
        result,report=build_component(name,sources[name],family=family,cpuid_available=capability)
        outputs[name]=result;reports.append(report)
    if mode=='historical-reference':
        result,report=build_ntdll(sources['NTDLL.DLL'])
        outputs['NTDLL.DLL']=result;reports.append(report)
        if any(not r['matches_v15_reference']for r in reports):raise ValueError('Historical component identity mismatch')
    else:
        # Keep the original native CX8 sites. A 386/486 still needs the as-yet
        # unbound kernel #UD backend; this is not a standalone compatibility fix.
        outputs['NTDLL.DLL']=sources['NTDLL.DLL']
        reports.append(dict(name='NTDLL.DLL',output=identity(sources['NTDLL.DLL']),original_retained=True,
                            kernel_UD_backend_open=True,native_CX8_selection_open=True,strict_admitted=False,performance_admitted=False))
    plan=plan_kernel(sources['NTOSKRNL.EXE'])
    return outputs,dict(format='xp386-v15-component-build-v1',mode=mode,target=target if mode=='cpu-candidate' else '386-historical',cpuid_available=capability,
                        components=reports,kernel=plan,full_v15_reconstruction=False,
                        runtime_selector_integrated=False,strict_admitted=False,performance_admitted=False,cpu_tested=False,
                        installable=False,Windows_or_ISO_installed=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,required=True)
    p.add_argument('--mode',choices=('historical-reference','cpu-candidate'),required=True)
    p.add_argument('--target',choices=('386','486','pentium'))
    p.add_argument('--cpuid',choices=('present','absent'))
    p.add_argument('--output',type=Path);p.add_argument('--plan',action='store_true')
    a=p.parse_args()
    try:
        if not a.plan:
            if a.output is None or a.output.exists()or not a.output.parent.is_dir():raise ValueError('Choose a new output directory with an existing parent')
            if shutil.disk_usage(a.output.parent).free-4*2**20<35*2**30:raise ValueError('Storage reserve would be exceeded')
        outputs,receipt=prepare(a.inputs,a.mode,a.target,a.cpuid)
        if not a.plan:
            a.output.mkdir();(a.output/'INCOMPLETE.json').write_bytes(canonical({'status':'INCOMPLETE'}))
            for name,data in outputs.items():
                with (a.output/name).open('xb')as f:f.write(data)
            (a.output/'COMPONENTS.json').write_bytes(canonical(receipt))
            (a.output/'INCOMPLETE.json').unlink()
        print(json.dumps(receipt,indent=2,sort_keys=True))
    except (ValueError,OSError,KeyError)as error:p.exit(2,str(error)+'\n')


if __name__=='__main__':main()
