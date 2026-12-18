"""Repack the three Setup cabinets with reproducible CFFILE metadata."""
import os
import re
import shutil
import struct
import subprocess
from pathlib import Path

from .original import hash_file

FILE_META = {'ntoskrnl.exe': (23887, 35099, 32), 'advapi32.dll': (23954, 23854, 32)}
SET_ID = {'SP3.CAB': 6558, 'NTOSKRNL.EX_': 1259, 'ADVAPI32.DL_': 1092}


def entries(data):
    if len(data) < 36 or data[:4] != b'MSCF' or struct.unpack_from('<H', data, 30)[0]:
        raise ValueError('Formato de CAB inesperado')
    pos = struct.unpack_from('<I', data, 16)[0]
    count = struct.unpack_from('<H', data, 28)[0]
    if pos < 36 or not 1 <= count <= 4096:
        raise ValueError('Directorio CAB fuera de rango')
    for _ in range(count):
        if pos + 16 >= len(data):
            raise ValueError('Entrada CAB truncada')
        end = data.index(0, pos + 16, pos + 272)
        name = data[pos + 16:end].decode('ascii')
        if not re.fullmatch(r'[a-zA-Z0-9_.$~-]+', name) or name in ('.', '..'):
            raise ValueError('Nombre CAB inesperado')
        yield name, pos + 10
        pos = end + 1


def cabinet_members(data):
    if len(data) < 36 or struct.unpack_from('<I', data, 8)[0] != len(data):
        raise ValueError('CAB truncado o concatenado')
    sizes = {}
    for name, offset in entries(data):
        key = name.lower()
        if (key in sizes or name.endswith('.') or key.split('.')[0] in
                {'con','prn','aux','nul',*(f'com{i}' for i in range(10)),*(f'lpt{i}' for i in range(10))}):
            raise ValueError('Nombre CAB duplicado o reservado')
        size = struct.unpack_from('<I', data, offset - 10)[0]
        folder = struct.unpack_from('<H', data, offset - 2)[0]
        if size > 64 * 1024**2 or folder >= struct.unpack_from('<H', data, 26)[0]:
            raise ValueError('Miembro CAB fuera de rango')
        sizes[key] = size
    if not 1 <= len(sizes) <= 4096 or sum(sizes.values()) > 256 * 1024**2:
        raise ValueError('Tamaño expandido o inventario CAB fuera de rango')
    return sizes


def run(tool, args, cwd):
    exe = Path(os.environ['SystemRoot']) / 'System32' / tool
    result = subprocess.run([str(exe), *map(str, args)], cwd=cwd, capture_output=True,
                            creationflags=subprocess.CREATE_NO_WINDOW, timeout=1800)
    if result.returncode:
        raise ValueError(tool + ': ' + result.stdout[-1000:].decode(errors='replace'))


def pack(folder, name, metadata):
    members = folder / 'members'
    files = sorted(members.iterdir(), key=lambda f: f.name.casefold())
    if {f.name for f in files} != metadata.keys():
        raise ValueError('Lista de miembros inesperada en ' + name)
    recipe = ['.OPTION EXPLICIT', '.Set Cabinet=on', '.Set Compress=on',
              '.Set CompressionType=LZX', '.Set CompressionMemory=21',
              '.Set MaxDiskSize=0', '.Set MaxCabinetSize=0',
              '.Set CabinetNameTemplate=' + name, '.Set DiskDirectory1=.']
    recipe.extend(f'"members\\{f.name}" "{f.name}"' for f in files)
    (folder / 'build.ddf').write_text('\n'.join(recipe) + '\n', encoding='ascii')
    run('makecab.exe', ['/F', 'build.ddf'], folder)
    output = folder / name
    data = bytearray(output.read_bytes())
    struct.pack_into('<H', data, 32, SET_ID[name])
    emitted = list(entries(data))
    if [n for n, _ in emitted] != [f.name for f in files]:
        raise ValueError('Membresía u orden incorrecto en ' + name)
    for member, at in emitted:
        struct.pack_into('<3H', data, at, *metadata[member])
    output.write_bytes(data)
    check = folder / 'check'
    check.mkdir()
    run('expand.exe', ['-r' if len(files) == 1 else '-F:*', output, check], folder)
    if {f.name.casefold(): hash_file(f) for f in files} != {
        f.name.casefold(): hash_file(f) for f in check.iterdir()
    }:
        raise ValueError('Difiere la comprobación de miembros en ' + name)
    return output


def cabinets(work, original_cab, kernel, advapi):
    result = {}
    for name, member, source in [('NTOSKRNL.EX_', 'ntoskrnl.exe', kernel),
                                  ('ADVAPI32.DL_', 'advapi32.dll', advapi)]:
        folder = work / name
        members = folder / 'members'
        members.mkdir(parents=True)
        shutil.copyfile(source, members / member)
        result[name] = pack(folder, name, {member: FILE_META[member]})
    folder = work / 'service-pack'
    members = folder / 'members'
    members.mkdir(parents=True)
    cab = folder / 'input.cab'
    cab.write_bytes(original_cab)
    meta = {name: struct.unpack_from('<3H', original_cab, at) for name, at in entries(original_cab)}
    inventory = cabinet_members(original_cab)
    kernel_name = next(n for n in meta if n.lower() == 'ntoskrnl.exe')
    run('expand.exe', ['-F:*', cab, members], folder)
    if {p.name.lower(): p.stat().st_size for p in members.iterdir()} != inventory:
        raise ValueError('El inventario expandido difiere de SP3.CAB')
    shutil.copyfile(kernel, members / kernel_name)
    meta[kernel_name] = FILE_META['ntoskrnl.exe']
    result['SP3.CAB'] = pack(folder, 'SP3.CAB', meta)
    return result
