"""Reproduce the single-CPU 386 Setup CD from two locally supplied inputs."""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from xp386prep.components import build_component
from xp386prep.ntdll_source import build_ntdll
from xp386prep.original import hash_file, identity, load_inputs
from xp386prep.setup386_cab import cabinets
from xp386prep.setup386_layout import master
from xp386prep.setup386_loader import build_loader
from xp386prep.setup386_inputs import inspect_media
from xp386prep.setup386_language import check_variant, localize_kernel
from xp386prep.setup386_verify import compare_media, receipt_path, verify_saved

KERNEL = dict(bytes=11374848, sha256='0193419687b634126f965c1480252032469781d0a5d542e155c3f46e6d9b8552')
OUTPUT = dict(bytes=652388352, sha256='9bdd009547675d2b61719e406df511b9f0e473daab9d006a3bbb551fbf465e16')


def verify(path, expected, description):
    if path.stat().st_size != expected['bytes'] or hash_file(path) != expected:
        raise ValueError(description + ': tamaño o SHA-256 distinto del perfil.')


def build(iso, kernel, output):
    if os.name != 'nt':
        raise ValueError('La construcción necesita Windows con MakeCab y Expand.')
    iso, kernel, output = (p.resolve() for p in (iso, kernel, output))
    receipt = receipt_path(output)
    if output.exists() or receipt.exists() or not output.parent.is_dir() or output.suffix.lower() != '.iso':
        raise ValueError('Elige una ISO nueva en una carpeta existente.')
    if shutil.disk_usage(output.parent).free < 36 * 1024**3 + iso.stat().st_size:
        raise ValueError('Espacio insuficiente para la salida, los CAB y la reserva de 35 GiB.')
    if kernel.stat().st_size != KERNEL['bytes']:
        raise ValueError('NTOSKRNL de referencia: tamaño incorrecto')
    kernel_bytes = kernel.read_bytes()
    if identity(kernel_bytes) != KERNEL:
        raise ValueError('NTOSKRNL de referencia: SHA-256 incorrecto')
    print('Verificando los componentes de XP Professional SP3 x86…', flush=True)
    start_stat = iso.stat()
    info, sources = inspect_media(iso)
    loader = build_loader(sources['SETUPLDR.BIN'])
    import pycdlib
    with tempfile.TemporaryDirectory(prefix='xp386-', dir=output.parent) as temporary:
        work = Path(temporary)
        original_kernel = sources['NTOSKRNL.EXE']
        kernel_id = next(r['expanded'] for r in load_inputs()['files'] if r['name'] == 'NTOSKRNL.EXE')
        if identity(original_kernel) != kernel_id:
            kernel_bytes = localize_kernel(original_kernel, kernel_bytes)
        kernel = work / 'kernel-v15.exe'
        kernel.write_bytes(kernel_bytes)
        components = {}
        for name in ('ADVAPI32.DLL', 'KSECDD.SYS'):
            data, _ = build_component(name, sources[name], family=3, cpuid_available=False, localized=True)
            check_variant(name, data, 'output')
            file = work / name
            file.write_bytes(data)
            components[name] = file
        ntdll = work / 'NTDLL.DLL'
        ntdll_data = build_ntdll(sources[ntdll.name], localized=True)[0]
        check_variant(ntdll.name, ntdll_data, 'output')
        ntdll.write_bytes(ntdll_data)
        components[ntdll.name] = ntdll
        hive = work / 'HIVESYS.INF'
        hive.write_bytes(sources[hive.name])
        components[hive.name] = hive
        candidate = work / 'setup.iso'
        cd = pycdlib.PyCdlib()
        cd.open(str(iso))
        try:
            print('Preparando y comprobando los tres CAB de Setup…', flush=True)
            components.update(cabinets(work, sources.pop('SP3.CAB'), kernel, components.pop('ADVAPI32.DLL')))
            print('Escribiendo el CD y releyendo sus archivos…', flush=True)
            master(cd, iso, candidate, loader, kernel, components)
            members = {'i386/' + n.lower(): hash_file(p)['sha256'] for n, p in components.items()}
            members['i386/__v15xx.exe'] = hash_file(kernel)['sha256']
            members['i386/setupldr.bin'] = identity(loader)['sha256']
            members['i386/system32/ntdll.dll'] = members['i386/ntdll.dll']
            compare_media(cd, candidate, members)
        finally:
            cd.close()
        end_stat = iso.stat()
        if (start_stat.st_size, start_stat.st_mtime_ns) != (end_stat.st_size, end_stat.st_mtime_ns):
            raise ValueError('El original cambió durante la construcción')
        actual = hash_file(candidate)
        report = dict(format='xp386-media-components-v1', output=actual, members=members,
                      edition=info['edition'], language=info['language'])
        temp_receipt = work / 'receipt.json'
        temp_receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        temp_receipt.rename(receipt)
        try:
            candidate.rename(output)
        except OSError:
            receipt.unlink()
            raise
    print('ISO verificada: ' + actual['sha256'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path)
    parser.add_argument('--kernel', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--verify', type=Path)
    parser.add_argument('--inspect', type=Path)
    args = parser.parse_args()
    try:
        if args.verify or args.inspect:
            if any((args.iso, args.kernel, args.output)) or (args.verify and args.inspect):
                parser.error('Elige una operación.')
            if args.verify:
                print('ISO verificada: ' + verify_saved(args.verify, OUTPUT))
            else:
                info, _ = inspect_media(args.inspect)
                print(info['display_name'], info.get('language') or '', '· componentes compatibles')
        elif all((args.iso, args.kernel, args.output)):
            build(args.iso, args.kernel, args.output)
        else:
            parser.error('La creación requiere --iso, --kernel y --output.')
    except (ImportError, OSError, ValueError) as error:
        parser.exit(2, str(error) + '\n')


if __name__ == '__main__':
    main()
