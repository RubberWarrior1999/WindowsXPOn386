"""Prepare and verify the reference subset from XP Professional SP3 x86 VL media.

Windows, Python 3.11+, and requirements-source-media.txt.
From the repository root:
  python tools/reproduce_reference_subset.py --iso ORIGINAL.iso --out PRIVATE/new-directory

The output includes private Windows files. REPORT.json records the remaining
kernel and setup obligations. This command does not produce an installation ISO.
"""
import argparse
import json
import struct
import subprocess
import sys
from pathlib import Path

import pycdlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from xp386prep.original import hash_file, load_inputs


def cabinet_names(stream, size):
    """Read only the CFFILE directory of a cabinet in the verified ISO."""
    header = stream.read(36)
    if len(header) != 36 or header[:4] != b'MSCF':
        raise ValueError('Invalid cabinet header')
    length, offset = struct.unpack_from('<I4xI', header, 8)
    count = struct.unpack_from('<H', header, 28)[0]
    if not 36 <= offset <= length <= size:
        raise ValueError('Invalid cabinet bounds')
    stream.seek(offset)
    for _ in range(count):
        if stream.tell() + 17 > length or len(stream.read(16)) != 16:
            raise ValueError('Truncated cabinet entry')
        name = bytearray()
        for _ in range(min(4096, length - stream.tell())):
            char = stream.read(1)
            if char == b'\0':
                break
            if not char:
                raise ValueError('Truncated cabinet filename')
            name.extend(char)
        else:
            raise ValueError('Unterminated cabinet filename')
        yield name.decode('latin-1').replace('\\', '/').rsplit('/', 1)[-1].upper()


def setup_inventory(iso, profile):
    cd = pycdlib.PyCdlib()
    cd.open(str(iso))
    try:
        direct = {}
        members = {}
        cabinets = 0
        for row in profile['files']:
            record = cd.get_record(iso_path=row['iso_path'])
            direct.setdefault((record.extent_location(), record.data_length), []).append(row['name'])
            members[row['name']] = {'iso_paths': [], 'cab_paths': []}
        for parent, _, files in cd.walk(iso_path='/'):
            for filename in files:
                path = parent.rstrip('/') + '/' + filename
                record = cd.get_record(iso_path=path)
                for name in direct.get((record.extent_location(), record.data_length), []):
                    members[name]['iso_paths'].append(path)
                if filename.upper().split(';')[0].endswith('.CAB'):
                    cabinets += 1
                    with cd.open_file_from_iso(iso_path=path) as stream:
                        for name in cabinet_names(stream, record.data_length):
                            if name in members:
                                members[name]['cab_paths'].append(path)
        for entry in members.values():
            for paths in entry.values():
                paths.sort()
        return {'cabinet_directories_read': cabinets, 'members': members}
    finally:
        cd.close()


def run(*args):
    subprocess.run([sys.executable, '-B', *map(str, args)], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    iso, out = args.iso.resolve(), args.out.resolve()
    profile = load_inputs()
    if hash_file(iso) != profile['iso']:
        parser.error('Expected XP Professional SP3 x86 English VL X14-73974')
    out.mkdir(parents=True, exist_ok=False)
    prep, built = out/'preparation', out/'components'
    run('-m', 'xp386prep', 'prepare', '--iso', iso, '--out', prep, '--family', '3', '--fpu', 'absent')
    run('tools/verify_preparation.py', prep)
    run('tools/build_reference_components.py', '--inputs', prep/'inputs', '--mode', 'historical-reference', '--output', built)
    run('tools/verify_reference_components.py', built, '--inputs', prep/'inputs')
    reference = json.loads((ROOT/'patches/reference/reference.json').read_text(encoding='utf-8'))
    matched, missing = {}, []
    for row in reference['files']:
        name = row['name']
        path = built/name if (built/name).is_file() else prep/'inputs'/name
        if hash_file(path) == row['output']:
            matched[name] = {'path': path.relative_to(out).as_posix(), **row['output']}
        else:
            missing.append(name)
    if len(matched) != 9 or missing != ['NTOSKRNL.EXE']:
        raise ValueError('Unexpected reference subset; review the media plan')
    inventory = setup_inventory(iso, profile)
    if hash_file(iso) != profile['iso']:
        raise ValueError('Source ISO changed during preparation')
    report = dict(source=profile['iso'], matched=matched, missing=missing,
                  setup_inventory=inventory, installation_iso_built=False,
                  setup_copy_selection_verified=False, desktop_tested=False)
    with (out/'REPORT.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print('9 reference files verified. NTOSKRNL and setup integration pending.')


if __name__ == '__main__':
    main()
