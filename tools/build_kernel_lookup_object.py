"""Build i386 COFF objects for the original UP kernel and the setup MP index.

Windows / Python 3.11+, requirements-kernel-source.txt and requirements-source-media.txt.
Example: python tools/build_kernel_lookup_object.py --iso original.iso --out PRIVATE/lookup
The object uses the register ABI in bundle/SOURCE-LOOKUP.json. It exports no Windows
entry point. Candidate matches do not authorize instruction emulation.
"""
import argparse
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import pycdlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from xp386prep.kernel_bundle import build, emit_index, OPS
from xp386prep.pe32 import PE32
from xp386prep.original import check_bytes, hash_file, identity, load_inputs
from verify_kernel_sources import verify


def extract_members(iso, scratch, profile):
    cd = pycdlib.PyCdlib()
    cd.open(str(iso))
    expand = Path(os.environ['SystemRoot'])/'System32'/'expand.exe'
    originals = {}
    try:
        cabinet = scratch/'sp3.cab'
        with cabinet.open('xb') as stream:
            cd.get_file_from_iso_fp(stream, iso_path='/I386/SP3.CAB')
        for name in ('NTOSKRNL.EXE', 'NTKRNLMP.EXE'):
            row = next(r for r in profile['files'] if r['name'] == name)
            compressed = scratch/Path(row['iso_path']).name
            with compressed.open('xb') as stream:
                cd.get_file_from_iso_fp(stream, iso_path=row['iso_path'])
            check_bytes(compressed.read_bytes(), row['container'])
            direct = scratch/('direct-' + name)
            subprocess.run([expand, compressed, direct], check=True, capture_output=True, timeout=60)
            subprocess.run([expand, '-F:' + name, cabinet, scratch], check=True, capture_output=True, timeout=60)
            direct_bytes = direct.read_bytes()
            cab_bytes = (scratch/name).read_bytes()
            check_bytes(direct_bytes, row['expanded'])
            check_bytes(cab_bytes, row['expanded'])
            if direct_bytes != cab_bytes:
                raise ValueError('Setup copies differ for ' + name)
            originals[name] = direct_bytes
    finally:
        cd.close()
    return originals


def setup_mp_table(original):
    # Restrict the separate setup index to exact instructions without loader fixups.
    import capstone
    expected = next(row['expanded'] for row in load_inputs()['files'] if row['name'] == 'NTKRNLMP.EXE')
    check_bytes(original, expected)
    if capstone.__version__ != '5.0.7':
        raise ValueError('Capstone 5.0.7 required')
    image = PE32(original)
    fixup_bytes = {address + i for address in image.relocations() for i in range(4)}
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.skipdata = True
    sites = []
    for section in image.sections:
        if not section['flags'] & 0x20000000:
            continue
        data = original[section['raw']:section['raw'] + section['raw_size']]
        for rva, size, mnemonic, _ in decoder.disasm_lite(data, section['va']):
            op = mnemonic.removeprefix('lock ')
            if op not in OPS or any(byte in fixup_bytes for byte in range(rva, rva + size)):
                continue
            offset = image.offset(rva, size)
            sites.append(dict(rva=rva, bytes=size, operation=op, locked=mnemonic.startswith('lock '),
                              instruction_sha256=identity(original[offset:offset + size])['sha256'],
                              runtime_qualified=False))
    sites.sort(key=lambda row: row['rva'])
    return emit_index(dict(input=expected, sites=sites)), len(sites)


def coff(sections):
    # Ordinary i386 COFF with one external symbol per aligned section.
    # The code is position independent. Its caller supplies the table address.
    headers, payload, symbols = bytearray(), bytearray(), bytearray()
    start = 20 + 40 * len(sections)
    for index, (name, symbol, data, flags) in enumerate(sections, 1):
        payload.extend(bytes((-(start + len(payload))) % 16))
        headers.extend(struct.pack('<8s6I2HI', name, 0, 0, len(data),
                                   start + len(payload), 0, 0, 0, 0, flags))
        payload.extend(data)
        symbols.extend(struct.pack('<8sIhHBB', symbol, 0, index,
                                   0x20 if flags & 0x20 else 0, 2, 0))
    header = struct.pack('<HHIIIHH', 0x14c, len(sections), 0, start + len(payload), len(sections), 0, 0)
    return header + headers + payload + symbols + struct.pack('<I', 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    profile = load_inputs()
    if hash_file(args.iso) != profile['iso']:
        parser.error('Expected the supported original Professional SP3 VL ISO')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        sources = extract_members(args.iso, Path(tmp), profile)
    original = sources['NTOSKRNL.EXE']
    directory = out/'bundle'
    build(original, directory)
    verified = verify(directory, original)
    code = (directory/'source-lookup.bin').read_bytes()
    index = (directory/'dispatch-index.bin').read_bytes()
    obj = coff([(b'.text', b'_xplook', code, 0x60500020),
                (b'.rdata', b'_xpindex', index, 0x40500040)])
    mp_index, mp_count = setup_mp_table(sources['NTKRNLMP.EXE'])
    mp_obj = coff([(b'.rdata', b'_xpmpidx', mp_index, 0x40500040)])
    report = dict(source_iso=profile['iso'], setup_copies={k: identity(v) for k,v in sources.items()},
                  target='NTOSKRNL.EXE', lookup=identity(code), index=identity(index),
                  object=identity(obj), candidates=verified['syntactic_candidates'],
                  setup_mp=dict(candidates_without_fixups=mp_count, object=identity(mp_obj), table=identity(mp_index)),
                  kernel_emitted=False, installation_tested=False)
    if hash_file(args.iso) != profile['iso']:
        raise ValueError('Source ISO changed')
    (out/'lookup.obj').write_bytes(obj)
    (out/'setup-mp-index.obj').write_bytes(mp_obj)
    (out/'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
