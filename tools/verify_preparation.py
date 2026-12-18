"""Independent file-only verifier; does not import or execute the preparation builder."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from xp386prep.original import load_inputs
from xp386prep.verify_code import verify_bank


def verify_isa_delta(original, modified):
    """Accept only insertion of the five public values; preserve every original byte."""
    if len(modified)<=len(original) or len(modified)-len(original)>4096:
        raise ValueError('Expected a bounded ISA insertion')
    at=next((i for i,(a,b) in enumerate(zip(original,modified)) if a!=b),len(original))
    added=len(modified)-len(original)
    if original[at:]!=modified[at+added:]:
        raise ValueError('Original INF bytes changed outside insertion')
    encoding='utf-16le' if original.startswith(b'\xff\xfe') else 'utf-16be' if original.startswith(b'\xfe\xff') else 'latin1'
    if encoding.startswith('utf-16') and (at%2 or added%2):
        # The first differing byte may lie inside a UTF-16 code unit.
        at-=at%2
        if original[at:]!=modified[at+added:]:raise ValueError('Invalid UTF-16 insertion')
    block=modified[at:at+added].decode(encoding)
    prefix=original[:at].decode(encoding).lstrip('\ufeff')
    headers=re.findall(r'(?m)^\s*\[([^\]]+)\]\s*(?:;[^\r\n]*)?$',prefix)
    if not headers or headers[-1].casefold()!='addreg':
        raise ValueError('ISA insertion is outside the operative AddReg section')
    found={}
    for line in block.splitlines():
        line=line.strip()
        if not line or line.startswith(';'):continue
        fields=next(csv.reader(io.StringIO(line),skipinitialspace=True))
        if len(fields)!=5 or fields[0]!='HKLM':raise ValueError('Unexpected inserted INF directive')
        key=(fields[1].casefold(),fields[2].casefold())
        if key in found:raise ValueError('Duplicate inserted ISA value')
        flag=int(fields[3],0)
        if flag not in (0,0x10001):raise ValueError('Unexpected inserted registry flags')
        found[key]=(flag, fields[4].casefold() if flag==0 else str(int(fields[4],0)))
    values=json.loads((ROOT/'patches/isa-ide/values.json').read_text(encoding='utf-8'))['values']
    expected={}
    for row in values:
        key=(('SYSTEM\\CurrentControlSet\\'+row['key'].replace('/','\\')).casefold(),row['name'].casefold())
        expected[key]=(0 if row['type']=='REG_SZ' else 0x10001,str(row['value']).casefold())
    if found!=expected:raise ValueError('Inserted ISA values differ from the public recipe')
    return dict(original_bytes_preserved=True,inserted_values=5)


def verify(directory):
    directory=Path(directory).resolve()
    if (directory/'INCOMPLETE.json').exists():raise ValueError('Incomplete preparation')
    receipt=json.loads((directory/'PREPARATION.json').read_text(encoding='utf-8'))
    if receipt.get('format')!='xp386-v15-preparation-v1' or receipt.get('status')!='PREPARATION_COMPLETE_INTEGRATION_OPEN':
        raise ValueError('Unknown preparation receipt')
    for flag in ('reconstructed_v15','windows_integrated','strict_admitted','performance_admitted','cpu_tested','pit_measured','original_media_written','bootable_ISO_created'):
        if receipt.get(flag) is not False:raise ValueError('Unsupported certification: '+flag)
    declared={}
    if not 1<=len(receipt['files'])<=128:raise ValueError('Unbounded preparation file list')
    for row in receipt['files']:
        rel=PurePosixPath(row['path'])
        if rel.is_absolute() or '..' in rel.parts or '\\' in str(rel) or str(rel) in declared:
            raise ValueError('Unsafe or duplicate receipt path')
        path=(directory/str(rel)).resolve()
        if not path.is_relative_to(directory):raise ValueError('Path resolves outside preparation')
        if path.stat().st_size!=row['bytes'] or row['bytes']>8*2**20:
            raise ValueError('Declared file size mismatch')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('Declared file hash mismatch')
        declared[str(rel)]=row
    actual={p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}
    if actual!=set(declared)|{'PREPARATION.json'}:raise ValueError('Undeclared or missing preparation files')
    profile=load_inputs()
    if receipt['original_profile']!=profile['id']:raise ValueError('Wrong original input profile')
    for row in profile['files']:
        data=(directory/'inputs'/row['name']).read_bytes()
        if len(data)!=row['expanded']['bytes'] or hashlib.sha256(data).hexdigest()!=row['expanded']['sha256']:
            raise ValueError('Original input identity mismatch')
    bank=verify_bank(directory/'helpers')
    expected_paths={'inputs/'+r['name'] for r in profile['files']}
    bank_manifest=json.loads((directory/'helpers/bank.json').read_text(encoding='utf-8'))
    expected_paths|={'helpers/'+r['name']+suffix for r in bank_manifest['programs'] for suffix in ('.bin','.asm','.listing.json')}
    expected_paths|={'helpers/bank.json','helpers/STATIC-VERIFIED.json','isa-overlay/HIVESYS.INF','RECONSTRUCTION-PLAN.json'}
    if set(declared)!=expected_paths:raise ValueError('Preparation contents differ from the required input/bank set')
    config=json.loads((directory/'helpers/bank.json').read_text(encoding='utf-8'))['synthetic_cpuid']
    if config!=receipt['source_parameters']:raise ValueError('CPU parameters differ')
    isa=verify_isa_delta((directory/'inputs/HIVESYS.INF').read_bytes(),(directory/'isa-overlay/HIVESYS.INF').read_bytes())
    reference=json.loads((ROOT/'patches/reference/reference.json').read_text(encoding='utf-8'))
    plan=json.loads((directory/'RECONSTRUCTION-PLAN.json').read_text(encoding='utf-8'))
    originals={r['name']:r['expanded'] for r in profile['files']}
    expected=[]
    for row in reference['files']:
        source=originals.get(row['name'])
        expected.append(dict(name=row['name'],input=source,reference=row['output'],state='UNCHANGED_INPUT_MATCHES_REFERENCE' if source==row['output'] else 'SOURCE_TRANSFORMATION_OPEN'))
    if plan.get('components')!=expected or plan.get('public_reconstruction_complete') is not False or plan.get('baseline')!='v15-classic':
        raise ValueError('Reconstruction plan does not match known reference identities')
    return dict(status='PREPARATION_VERIFIED_INTEGRATION_OPEN',inputs=len(profile['files']),helpers=len(bank['programs']),isa=isa,
                unchanged_reference_components=sum(r['state']=='UNCHANGED_INPUT_MATCHES_REFERENCE' for r in expected),
                source_transformations_open=sum(r['state']=='SOURCE_TRANSFORMATION_OPEN' for r in expected),
                reconstructed_v15=False,strict_admitted=False,performance_admitted=False,cpu_tested=False,pit_measured=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);args=p.parse_args()
    try:print(json.dumps(verify(args.directory),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError) as error:p.exit(2,str(error)+'\n')


if __name__=='__main__':main()
