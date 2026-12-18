"""Exact-original kernel source obligations; rejects incomplete kernel construction."""
import json
from .original import ROOT,identity
from .pe32 import PE32
from .generators import bank


REQUIRED=(
    'Source-defined KiTrap06 admission, complete saved-frame ABI and return paths',
    'Memory permissions/residency, partial faults, retry/unwind and reentry recovery',
    'CPU/HAL initialization order and independent IF/LOCK/UP/MP obligations',
    'Reproducible input identities, site selection and source-defined dispatch tables',
    'Original native paths and qualified no-CPUID/386 versus 486/CX8 selection',
    'Relocations, interior entries, ownership and original integrity/signature policy')


def plan_kernel(original):
    inputs=json.loads((ROOT/'patches/reference/original-inputs.json').read_text(encoding='utf-8'))
    row=next(r for r in inputs['files'] if r['name']=='NTOSKRNL.EXE')
    if identity(original)!=row['expanded']:raise ValueError('Exact original NTOSKRNL identity required')
    pe=PE32(original)
    if any(pe.directories[4]):raise ValueError('Embedded signing policy is unresolved')
    reference=json.loads((ROOT/'patches/reference/reference.json').read_text(encoding='utf-8'))
    target=next(r['output']for r in reference['files']if r['name']=='NTOSKRNL.EXE')
    programs=bank(3,False)
    return dict(format='xp386-v15-kernel-source-plan-v1',input=row['expanded'],reference=target,
                status='KERNEL_SOURCE_CLOSURE_OPEN',available_source_programs=[dict(name=p.name,**identity(p.code))for p in programs],
                available_code_bytes=sum(len(p.code)for p in programs),obligations=[dict(contract=c,state='OPEN')for c in REQUIRED],
                original_entry_rva=pe.entry,original_relocation_count=len(pe.relocations()),
                historical_payload_imported=False,original_kernel_replaced=False,
                independent_source_generator='tools/generate_kernel_sources.py',
                independent_source_verifier='tools/verify_kernel_sources.py',
                model_contracts='xp386prep/kernel_admission.py',
                strict_admitted=False,performance_admitted=False,ready_for_kernel_construction=False)


def build_kernel(original):
    plan_kernel(original)
    raise ValueError('NTOSKRNL source closure is open: no kernel is emitted. See kernel_sources.plan_kernel for the exact obligations.')

def generate_kernel_sources(original,output):
    """Emit disabled source data, not a patched Windows kernel."""
    from .kernel_bundle import build
    return build(original,output)
