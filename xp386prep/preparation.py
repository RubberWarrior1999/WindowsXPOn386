"""Prepare original inputs, ISA configuration and source banks; no kernel patching."""
import json
from pathlib import Path
import shutil
from .artifacts import build_bank, canonical
from .isa import update
from .original import ROOT, check_bytes, identity, load_inputs, read_directory, read_iso

MIN_FREE = 35 * 2**30
MAX_PREPARATION = 256 * 2**20


def reconstruction_plan(profile, root=ROOT):
    reference = json.loads((Path(root)/'patches/reference/reference.json').read_text(encoding='utf-8'))
    originals = {r['name']:r['expanded'] for r in profile['files']}
    rows = []
    for row in reference['files']:
        matched = originals.get(row['name']) == row['output']
        rows.append(dict(name=row['name'], input=originals.get(row['name']), reference=row['output'],
                         state='UNCHANGED_INPUT_MATCHES_REFERENCE' if matched else 'SOURCE_TRANSFORMATION_OPEN'))
    return dict(format='xp386-v15-reconstruction-plan-v1', baseline='v15-classic',
                status='PREPARATION_ONLY_NOT_A_RECONSTRUCTED_V15', components=rows,
                public_reconstruction_complete=False, windows_integrated=False,
                strict_admitted=False, performance_admitted=False,
                cpu_tested=False, pit_measured=False,
                obligations=[
                    'Source-defined kernel dispatcher, admission and recovery implementation',
                    'NTDLL and remaining changed components from original inputs',
                    'Full instruction-site registers, FLAGS, memory and exception contracts',
                    'No-CPUID first use, HAL initialization and execution identity',
                    'Native 486 BSWAP/XADD/CMPXCHG and CPUID.CX8-selected native backend',
                    'Independent UP/MP synchronization, observers, partial failure and reentry',
                    'All setup/CAB copies, catalogue/signature policy and integrity',
                    'Clean installation and private boot regression; desktop evidence is separate'])


def prepare(output, profile, inputs, family, has_fpu):
    output = Path(output)
    if output.exists() or not output.parent.is_dir():
        raise ValueError('Choose a new output directory with an existing parent')
    if family not in (3,4) or type(has_fpu) is not bool:
        raise ValueError('Explicit synthetic family 3/4 and FPU capability required')
    for row in profile['files']:
        check_bytes(inputs[row['name']], row['expanded'])
    estimate = sum(r['expanded']['bytes'] for r in profile['files'])*2 + 2*2**20
    if estimate > MAX_PREPARATION or shutil.disk_usage(output.parent).free-estimate < MIN_FREE:
        raise ValueError('Storage reserve would be exceeded; continue read-only planning')
    # Mark partial work explicitly if an ordinary I/O failure interrupts preparation.
    output.mkdir()
    (output/'INCOMPLETE.json').write_bytes(canonical(dict(status='INCOMPLETE_PREPARATION')))
    expanded = output/'inputs'; expanded.mkdir()
    for row in profile['files']:
        (expanded/row['name']).write_bytes(inputs[row['name']])
    overlay = output/'isa-overlay'; overlay.mkdir()
    source = inputs['HIVESYS.INF']
    inf, _ = update(source, identity(source)['sha256'])
    (overlay/'HIVESYS.INF').write_bytes(inf)
    build_bank(output/'helpers', family, has_fpu)
    plan = reconstruction_plan(profile)
    (output/'RECONSTRUCTION-PLAN.json').write_bytes(canonical(plan))
    records=[dict(path='RECONSTRUCTION-PLAN.json', **identity((output/'RECONSTRUCTION-PLAN.json').read_bytes()))]
    for folder in (expanded, overlay, output/'helpers'):
        for p in sorted(folder.iterdir()):
            records.append(dict(path=p.relative_to(output).as_posix(), **identity(p.read_bytes())))
    receipt = dict(format='xp386-v15-preparation-v1', status='PREPARATION_COMPLETE_INTEGRATION_OPEN',
                   original_profile=profile['id'], files=records, source_parameters=dict(family=family,fpu=has_fpu),
                   original_media_written=False, bootable_ISO_created=False,
                   reconstructed_v15=False, windows_integrated=False, strict_admitted=False,
                   performance_admitted=False, cpu_tested=False, pit_measured=False)
    (output/'PREPARATION.json').write_bytes(canonical(receipt))
    (output/'INCOMPLETE.json').unlink()
    return receipt


def main(args):
    profile = load_inputs()
    inputs = read_iso(args.iso, profile) if args.iso else read_directory(args.inputs, profile)
    if args.plan:
        return reconstruction_plan(profile)
    if args.out is None:
        raise ValueError('Preparation requires --out; --plan only reads the inputs')
    return prepare(args.out, profile, inputs, args.family, args.fpu=='present')
