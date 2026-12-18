"""Generate a bounded source dispatch index and recovery maps from original inputs.

No old manifests, executable Windows bodies, kernel hooks or payload are imported.
The generated index is disabled until its runtime contracts are independently bound.
"""
import hashlib,json,struct,shutil
from bisect import bisect_left
from pathlib import Path
from .original import ROOT,identity
from .pe32 import PE32
from .artifacts import build_bank,canonical
from .kernel_sources import plan_kernel
from .kernel_recovery import PROGRAMS,map_program
from .kernel_lookup import generate as generate_lookup
from .verify_code import verify_structure

OPS=('bswap','xadd','cmpxchg','cmpxchg8b','invlpg','cpuid')
RECORD=struct.Struct('<IBBH32s')
MAGIC=b'XP386I01'


def scan(original):
    plan_kernel(original)
    try:import capstone
    except ImportError as error:raise ValueError('Install requirements-kernel-source.txt separately')from error
    if capstone.__version__!='5.0.7':raise ValueError('This source index requires Capstone 5.0.7')
    pe=PE32(original);decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);decoder.skipdata=True
    rows=[];decoded=0;undecoded=0;relocations=sorted(pe.relocations())
    for section in pe.sections:
        if not section['flags']&0x20000000:continue
        data=original[section['raw']:section['raw']+section['raw_size']]
        for rva,size,mnemonic,operands in decoder.disasm_lite(data,section['va']):
            if mnemonic=='.byte':undecoded+=size;continue
            decoded+=1;operation=mnemonic.removeprefix('lock ')
            if operation not in OPS:continue
            at=pe.offset(rva,size);code=original[at:at+size]
            overlaps=relocations[bisect_left(relocations,rva-3):bisect_left(relocations,rva+size)]
            fields=[r-rva for r in overlaps if rva<=r and r+4<=rva+size]
            rows.append(dict(rva=rva,bytes=size,operation=operation,locked=mnemonic.startswith('lock '),instruction_sha256=hashlib.sha256(code).hexdigest(),relocation_offsets=fields,relocation_overlap_unresolved=len(fields)!=len(overlaps),runtime_qualified=False))
            if len(rows)>4096:raise ValueError('Source index exceeds declared bound')
    rows.sort(key=lambda r:r['rva'])
    if len({r['rva']for r in rows})!=len(rows):raise ValueError('Ambiguous source dispatch key')
    return dict(format='xp386-kernel-source-index-v1',input=identity(original),decoder='Capstone 5.0.7',sites=rows,decoded_instructions=decoded,undecoded_bytes=undecoded,
                scope='Linear syntax candidates; not CFG reachability or a runtime dispatch certificate',runtime_activation=False)


def emit_index(catalog):
    rows=catalog['sites']
    if len(rows)>4096 or [r['rva']for r in rows]!=sorted({r['rva']for r in rows}):raise ValueError('Expected sorted unique bounded dispatch keys')
    out=bytearray(MAGIC+bytes.fromhex(catalog['input']['sha256'])+struct.pack('<I',len(rows)))
    for row in rows:
        if not 1<=row['bytes']<=15 or row['runtime_qualified']is not False:raise ValueError('Runtime admission is not established by scanning')
        out.extend(RECORD.pack(row['rva'],row['bytes'],OPS.index(row['operation']),int(row['locked']),bytes.fromhex(row['instruction_sha256'])))
    return bytes(out)


def build(original,output):
    output=Path(output)
    if output.exists()or not output.parent.is_dir():raise ValueError('Choose a new output with an existing parent')
    if shutil.disk_usage(output.parent).free-4*2**20<35*2**30:raise ValueError('Storage reserve would be exceeded')
    catalog=scan(original);index=emit_index(catalog);plan=plan_kernel(original)
    output.mkdir();(output/'INCOMPLETE.json').write_bytes(canonical(dict(status='INCOMPLETE')))
    build_bank(output/'helpers',3,False)
    lookup=generate_lookup();verify_structure(lookup.code,lookup.name)
    (output/'source-lookup.bin').write_bytes(lookup.code)
    (output/'source-lookup.asm').write_bytes(lookup.assembler.text().encode('utf-8'))
    (output/'SOURCE-LOOKUP.json').write_bytes(canonical(dict(name=lookup.name,**identity(lookup.code),contract=lookup.contract,Windows_ABI_bound=False)))
    maps=[]
    for name in PROGRAMS:
        data=(output/'helpers'/(name+'.bin')).read_bytes();maps.append(map_program(data,name))
    (output/'SOURCE-INDEX.json').write_bytes(canonical(catalog))
    (output/'dispatch-index.bin').write_bytes(index)
    (output/'RECOVERY-MAPS.json').write_bytes(canonical(dict(format='xp386-source-recovery-maps-v1',programs=maps)))
    (output/'KERNEL-PLAN.json').write_bytes(canonical(plan))
    files=[]
    for path in sorted(output.rglob('*')):
        if path.is_file()and path.name!='INCOMPLETE.json':files.append(dict(path=path.relative_to(output).as_posix(),**identity(path.read_bytes())))
    receipt=dict(format='xp386-kernel-source-bundle-v1',status='SOURCE_INDEX_AND_RECOVERY_MAPS_ONLY',files=files,sites=len(catalog['sites']),input=identity(original),
                 Windows_kernel_emitted=False,Windows_ABI_bound=False,runtime_dispatch_admitted=False,
                 runtime_admission_closed=False,Windows_recovery_closed=False,strict_admitted=False,performance_admitted=False,
                 native_paths_changed=False,CPU_tested=False,historical_payload_imported=False)
    (output/'BUNDLE.json').write_bytes(canonical(receipt));(output/'INCOMPLETE.json').unlink()
    return receipt
