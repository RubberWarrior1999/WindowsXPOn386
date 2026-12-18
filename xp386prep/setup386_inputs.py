"""Check Setup members independently of the disc label, channel and whole-image hash."""
import io
import tempfile
from pathlib import Path

from .isa import update
from .original import identity, load_inputs
from .setup386_cab import cabinet_members, run
from .setup386_edition import detect, index_iso, text_decode
from .setup386_language import check_variant
from .setup386_layout import check_layout

BINARIES = ('NTOSKRNL.EXE', 'SETUPLDR.BIN', 'NTDLL.DLL', 'KSECDD.SYS', 'ADVAPI32.DLL')


def check_setup_paths(data):
    expected = {
        ('specialfiles', 'uniprocessor'): 'ntoskrnl.exe,2',
        ('specialfiles', 'multiprocessor'): 'ntkrnlmp.exe,2,ntoskrnl.exe',
        ('winntdirectories', '2'): 'system32',
        ('winntdirectories', '4'): 'system32\\drivers',
        ('setupdata', 'setupsourcepath'): '\\',
    }
    section = ''
    found = set()
    for line in text_decode(data).splitlines():
        line = line.partition(';')[0].strip().lower()
        if line.startswith('[') and line.endswith(']'):
            section = line[1:-1].strip()
        key, sep, value = line.partition('=')
        target = (section.removesuffix('.x86'), key.strip())
        if sep and target in expected:
            fields = [field.strip().strip('"') for field in value.split(',')]
            if ','.join(fields) != expected[target]:
                raise ValueError('TXTSETUP.SIF: ruta de instalación diferente en ' + key.strip())
            if section == target[0]:
                found.add(target)
    if found != expected.keys():
        raise ValueError('TXTSETUP.SIF: faltan rutas de instalación del perfil')


def read_member(cd, index, name, limit):
    path = index.get(name.lower())
    if path is None:
        raise ValueError('Falta ' + name)
    record = cd.get_record(iso_path=path)
    if not 0 < record.data_length <= limit:
        raise ValueError(name + ': tamaño fuera del perfil')
    data = io.BytesIO()
    cd.get_file_from_iso_fp(data, iso_path=path)
    return data.getvalue()


def expand_one(data, name, work, expected_size):
    if data.startswith(bytes.fromhex('535a444488f02733')):
        valid = len(data) >= 14 and data[8:9] == b'A' and int.from_bytes(data[10:14], 'little') == expected_size
    else:
        members = cabinet_members(data)
        valid = len(members) == 1 and members.get(name.lower()) == expected_size
    if not valid:
        raise ValueError('Miembro comprimido de otra revisión')
    source, dest = work / 'single.cab', work / 'expanded.bin'
    source.write_bytes(data)
    run('expand.exe', [source, dest], work)
    result = dest.read_bytes()
    dest.unlink()
    return result


def inspect_media(path):
    import pycdlib
    path = Path(path).resolve()
    before = path.stat()
    info = detect(path, fingerprint=False)
    if (info['edition'], info['service_pack'], info['architecture']) != ('professional', 3, 'x86'):
        raise ValueError(info['display_name'] + ': se necesita Professional SP3 x86.')
    rows = {r['name']: r for r in load_inputs()['files']}
    sources = {}
    cd = pycdlib.PyCdlib()
    cd.open(str(path))
    try:
        index, _ = index_iso(cd)
        check_setup_paths(read_member(cd, index, 'I386/TXTSETUP.SIF', 2 * 1024**2))
        check_layout(cd, path)
        with tempfile.TemporaryDirectory(prefix='xp386-inspect-') as temp:
            work = Path(temp)
            for name in BINARIES:
                row = rows[name]
                iso_name = row['iso_path'].lstrip('/')
                try:
                    data = read_member(cd, index, iso_name, 8 * 1024**2)
                    if row['compressed']:
                        data = expand_one(data, name, work, row['expanded']['bytes'])
                    if identity(data) != row['expanded']:
                        check_variant(name, data)
                    sources[name] = data
                except ValueError as error:
                    raise ValueError(f'{iso_name}: {error}') from error
            alias = read_member(cd, index, 'I386/SYSTEM32/NTDLL.DLL', 8 * 1024**2)
            if alias != sources['NTDLL.DLL']:
                raise ValueError('Las dos copias de NTDLL.DLL difieren')
            hive = read_member(cd, index, 'I386/HIVESYS.INF', 8 * 1024**2)
            sources['HIVESYS.INF'] = update(hive, identity(hive)['sha256'])[0]
            cab = read_member(cd, index, 'I386/SP3.CAB', 96 * 1024**2)
            members = cabinet_members(cab)
            if members.get('ntoskrnl.exe') != len(sources['NTOSKRNL.EXE']):
                raise ValueError('SP3.CAB: falta el kernel esperado')
            compressed = work / 'sp3.cab'
            compressed.write_bytes(cab)
            run('expand.exe', ['-F:ntoskrnl.exe', compressed, work], work)
            if (work / 'ntoskrnl.exe').read_bytes() != sources['NTOSKRNL.EXE']:
                raise ValueError('SP3.CAB: el kernel difiere del archivo suelto')
            sources['SP3.CAB'] = cab
    finally:
        cd.close()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('La ISO cambió durante el análisis')
    return info, sources
