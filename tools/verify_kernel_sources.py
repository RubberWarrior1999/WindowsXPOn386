"""Verify generated source data without importing the kernel bundle constructor."""
import argparse,hashlib,json,struct,sys
from bisect import bisect_left
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from xp386prep.original import identity,load_inputs
from xp386prep.pe32 import PE32
from xp386prep.verify_code import decode,verify_bank,verify_structure

OPS=('bswap','xadd','cmpxchg','cmpxchg8b','invlpg','cpuid')


def path_states(code):
    """Enumerate each acyclic path, independently of the generator's fixed point."""
    rows=decode(code);by={r.offset:r for r in rows};states={r.offset:set()for r in rows}
    paths=[(0,0,frozenset())]
    while paths:
        pc,bits,visited=paths.pop()
        if pc in visited or pc not in by:raise ValueError('Unbound recovery path or cycle')
        row=by[pc];states[pc].add(bits);visited=visited|{pc}
        if code[pc]==0x89:
            modrm=code[pc+1]
            if modrm&7==7:
                if modrm>>6==0:bits|=1
                elif modrm>>6==1 and code[pc+2]==4:bits|=2
        if row.mnemonic=='ret':continue
        if row.target is not None:
            paths.append((row.target,bits,visited))
            if not row.conditional:continue
        paths.append((pc+row.size,bits,visited))
    if any(not values for values in states.values()):raise ValueError('Unchecked recovery instruction')
    return rows,states


def check_maps(directory):
    report=json.loads((directory/'RECOVERY-MAPS.json').read_text(encoding='utf-8'))
    if report.get('format')!='xp386-source-recovery-maps-v1':raise ValueError('Unknown recovery map format')
    names={'xadd_up_core':'xadd','cmpxchg_up_core':'cmpxchg','cx8_up_core':'cmpxchg8b'}
    if {r['name']for r in report['programs']}!=set(names)or len(report['programs'])!=3:raise ValueError('Incomplete recovery map set')
    statistics=[]
    for program in report['programs']:
        name=program['name'];op=names[name]
        if program['operation']!=op or any(program.get(key)is not False for key in ('Windows_recovery_bound','strict_admitted','performance_admitted')):raise ValueError('Unproved recovery admission')
        code=(directory/'helpers'/(name+'.bin')).read_bytes();rows,states=path_states(code)
        if len(program['entries'])!=len(rows):raise ValueError('Missing recovery instruction')
        for row,entry in zip(rows,program['entries']):
            values=states[row.offset]
            if op=='cmpxchg8b' and 1 in values:action='PARTIAL_PUBLICATION_NO_GENERAL_RECOVERY'
            elif values=={0}:action='REPLAY_ONLY_WITH_ORIGINAL_FRAME'
            elif values=={3 if op=='cmpxchg8b'else 1}:action='RESUME_WITH_SAVED_RESULT_NEVER_REEXECUTE'
            else:action='OUTCOME_EVIDENCE_REQUIRED_NO_AUTOMATIC_RETRY'
            if entry!=dict(offset=row.offset,size=row.size,commit_before=sorted(values),action=action,stack_delta=row.stack):raise ValueError('Recovery state/action mismatch')
        statistics.append(dict(name=name,instructions=len(rows),partial_publication_locations=sum(1 in values for values in states.values())if op=='cmpxchg8b'else 0,ambiguous_outcome_locations=sum(len(values)>1 for values in states.values())))
    return statistics


def verify(directory,original):
    directory=Path(directory).resolve()
    if (directory/'INCOMPLETE.json').exists():raise ValueError('Incomplete source generation')
    wanted=next(r['expanded']for r in load_inputs()['files']if r['name']=='NTOSKRNL.EXE')
    if identity(original)!=wanted:raise ValueError('Original kernel identity mismatch')
    receipt=json.loads((directory/'BUNDLE.json').read_text(encoding='utf-8'))
    if receipt.get('format')!='xp386-kernel-source-bundle-v1' or receipt.get('status')!='SOURCE_INDEX_AND_RECOVERY_MAPS_ONLY':raise ValueError('Unknown source bundle')
    for key in ('Windows_kernel_emitted','Windows_ABI_bound','runtime_dispatch_admitted','runtime_admission_closed','Windows_recovery_closed','strict_admitted','performance_admitted','native_paths_changed','CPU_tested','historical_payload_imported'):
        if receipt.get(key)is not False:raise ValueError('Unsupported source-bundle claim: '+key)
    if not 1<=len(receipt['files'])<=96:raise ValueError('Invalid source file count')
    declared=set()
    for row in receipt['files']:
        rel=PurePosixPath(row['path']);path=(directory/str(rel)).resolve()
        if rel.is_absolute()or '..'in rel.parts or '\\'in str(rel)or str(rel)in declared or not path.is_relative_to(directory):raise ValueError('Unsafe source-bundle path')
        if path.stat().st_size>2**20 or identity(path.read_bytes())!=dict(bytes=row['bytes'],sha256=row['sha256']):raise ValueError('Source file identity mismatch')
        declared.add(str(rel))
    actual={p.relative_to(directory).as_posix()for p in directory.rglob('*')if p.is_file()}
    if actual!=declared|{'BUNDLE.json'}:raise ValueError('Undeclared source-bundle file')
    verify_bank(directory/'helpers')
    lookup=json.loads((directory/'SOURCE-LOOKUP.json').read_text(encoding='utf-8'))
    code=(directory/'source-lookup.bin').read_bytes()
    if lookup.get('name')!='source_dispatch_lookup' or lookup.get('Windows_ABI_bound')is not False or identity(code)!=dict(bytes=lookup['bytes'],sha256=lookup['sha256']):raise ValueError('Source lookup identity or ABI claim differs')
    if any(lookup['contract'].get(k)is not False for k in ('strict_admitted','windows_integrated','cpu_tested')):raise ValueError('Unproved lookup admission')
    verify_structure(code,'source_dispatch_lookup')
    helper_manifest=json.loads((directory/'helpers/bank.json').read_text(encoding='utf-8'))
    expected_paths={'helpers/'+r['name']+suffix for r in helper_manifest['programs']for suffix in ('.bin','.asm','.listing.json')}
    expected_paths|={'helpers/bank.json','helpers/STATIC-VERIFIED.json','source-lookup.bin','source-lookup.asm','SOURCE-LOOKUP.json','SOURCE-INDEX.json','dispatch-index.bin','RECOVERY-MAPS.json','KERNEL-PLAN.json'}
    if declared!=expected_paths:raise ValueError('Incomplete source bundle layout')
    catalog=json.loads((directory/'SOURCE-INDEX.json').read_text(encoding='utf-8'));sites=catalog['sites']
    if catalog.get('format')!='xp386-kernel-source-index-v1' or catalog.get('runtime_activation')is not False or catalog['input']!=wanted or receipt['input']!=wanted:raise ValueError('Unbound index identity or runtime claim')
    table=(directory/'dispatch-index.bin').read_bytes();record=struct.Struct('<IBBH32s')
    if table[:8]!=b'XP386I01' or table[8:40]!=bytes.fromhex(wanted['sha256']):raise ValueError('Dispatch identity differs')
    count=struct.unpack_from('<I',table,40)[0]
    if not 0<count<=4096 or count!=len(sites)or receipt['sites']!=count or len(table)!=44+40*count:raise ValueError('Dispatch table extent differs')
    if [s['rva']for s in sites]!=sorted({s['rva']for s in sites}):raise ValueError('Dispatch keys are not unique and sorted')
    pe=PE32(original)
    import capstone
    if capstone.__version__!='5.0.7':raise ValueError('Decoder qualification differs')
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);decoder.skipdata=True
    expected=[];relocations=sorted(pe.relocations())
    for section in pe.sections:
        if not section['flags']&0x20000000:continue
        for pc,n,mnemonic,operands in decoder.disasm_lite(original[section['raw']:section['raw']+section['raw_size']],section['va']):
            op=mnemonic.removeprefix('lock ')
            if op not in OPS:continue
            raw=pe.offset(pc,n);digest=hashlib.sha256(original[raw:raw+n]).hexdigest()
            overlaps=relocations[bisect_left(relocations,pc-3):bisect_left(relocations,pc+n)]
            fields=[r-pc for r in overlaps if pc<=r and r+4<=pc+n]
            expected.append(dict(rva=pc,bytes=n,operation=op,locked=mnemonic.startswith('lock '),instruction_sha256=digest,relocation_offsets=fields,relocation_overlap_unresolved=len(fields)!=len(overlaps),runtime_qualified=False))
    if sites!=sorted(expected,key=lambda r:r['rva']):raise ValueError('Syntactic dispatch candidates are incomplete or altered')
    for i,row in enumerate(sites):
        rva,n,op,flags,digest=record.unpack_from(table,44+40*i)
        if (rva,n,op,flags,digest)!=(row['rva'],row['bytes'],OPS.index(row['operation']),int(row['locked']),bytes.fromhex(row['instruction_sha256'])):raise ValueError('Binary dispatch record mismatch')
    recovery=check_maps(directory)
    plan=json.loads((directory/'KERNEL-PLAN.json').read_text(encoding='utf-8'))
    if plan.get('ready_for_kernel_construction')is not False or plan.get('status')!='KERNEL_SOURCE_CLOSURE_OPEN' or plan.get('input')!=wanted or not plan.get('obligations')or any(r['state']!='OPEN'for r in plan['obligations']):raise ValueError('Kernel obligations were waived')
    return dict(status='SOURCE_BUNDLE_VERIFIED_RUNTIME_BINDING_OPEN',syntactic_candidates=count,recovery_maps=recovery,
                full_v15_reconstruction=False,Windows_kernel_emitted=False,Windows_recovery_closed=False,strict_admitted=False,performance_admitted=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--original',type=Path,required=True);a=p.parse_args()
    try:print(json.dumps(verify(a.directory,a.original.read_bytes()),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError,struct.error,ImportError)as error:p.exit(2,str(error)+'\n')

if __name__=='__main__':main()
