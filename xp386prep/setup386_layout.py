"""Append the Setup overlay while retaining the source CD's physical boot layout."""
import shutil
import struct

SECTOR = 2048


def both32(value):
    return struct.pack('<I', value) + struct.pack('>I', value)


def directory_records(cd, source, path):
    directory = cd.get_record(iso_path=path)
    base = directory.extent_location() * SECTOR
    source.seek(base)
    data = source.read(directory.data_length)
    pos = 0
    while pos < len(data):
        size = data[pos]
        if not size:
            pos = (pos // SECTOR + 1) * SECTOR
            continue
        if size < 34 or pos + size > len(data):
            raise ValueError('Registro ISO truncado')
        yield base + pos, data[pos:pos + size]
        pos += size


def directory_slot(cd, source):
    directory = cd.get_record(iso_path='/I386')
    base = directory.extent_location() * SECTOR
    pos, last = list(directory_records(cd, source, '/I386'))[-1]
    previous = last[33:33 + last[32]]
    name = b'__V15XX.EXE' + (b';1' if previous.endswith(b';1') else b'')
    entry = bytearray(last[:33] + name)
    entry[0] = len(entry)
    entry[32] = len(name)
    end = pos + len(last)
    if end % SECTOR + len(entry) > SECTOR:
        end += -end % SECTOR
    capacity = base + (directory.data_length + SECTOR - 1) // SECTOR * SECTOR
    source.seek(end)
    if (previous >= name or last[25] != 0 or end + len(entry) > capacity
            or source.read(len(entry)) != bytes(len(entry))):
        raise ValueError('I386: falta una entrada libre y ordenada para el kernel')
    return end, entry, max(directory.data_length, end + len(entry) - base)


def check_layout(cd, path):
    if cd.has_joliet() or cd.has_udf() or cd.has_rock_ridge() or len(cd.pvds) != 1:
        raise ValueError('Se requiere un único árbol ISO9660 sin vistas auxiliares')
    if cd.pvd.extent_location() != 16 or path.stat().st_size % SECTOR or path.stat().st_size > 2**32:
        raise ValueError('Tamaño o descriptor de volumen sin perfil')
    if not cd.eltorito_boot_catalog:
        raise ValueError('Falta el catálogo de arranque El Torito')
    with path.open('rb') as source:
        directory_slot(cd, source)


def master(cd, original, output, loader, kernel, components):
    with original.open('rb') as src, output.open('xb') as out:
        shutil.copyfileobj(src, out, 1024 * 1024)

        def append(file):
            extent = out.tell() // SECTOR
            with file.open('rb') as stream:
                shutil.copyfileobj(stream, out, 1024 * 1024)
            out.write(bytes(-out.tell() % SECTOR))
            return both32(extent) + both32(file.stat().st_size)

        kernel_entry = append(kernel)
        locations = {name: append(components[name]) for name in sorted(components)}
        total = out.tell() // SECTOR

        def update(offset, data):
            out.seek(offset)
            out.write(data)

        directory = cd.get_record(iso_path='/I386')
        end, entry, new_length = directory_slot(cd, src)
        entry[2:18] = kernel_entry
        update(end, entry)
        children = next(cd.walk(iso_path='/I386'))[1]
        for path in ['/', '/I386'] + ['/I386/' + child for child in children]:
            for offset, record in directory_records(cd, src, path):
                if (record[25] & 2 and record[2:10] == both32(directory.extent_location())
                        and record[10:18] == both32(directory.data_length)):
                    update(offset + 10, both32(new_length))

        for parent in ['/I386', '/I386/SYSTEM32']:
            changed = set()
            expected = locations.keys() if parent == '/I386' else {'NTDLL.DLL'}
            for offset, record in directory_records(cd, src, parent):
                filename = record[33:33 + record[32]].decode('ascii').removesuffix(';1')
                if filename in expected:
                    update(offset + 2, locations[filename])
                    changed.add(filename)
            if changed != expected:
                raise ValueError('Ubicación de Setup ausente en ' + parent)
        from .setup386_edition import index_iso
        names, _ = index_iso(cd)
        setup = cd.get_record(iso_path=names['i386/setupldr.bin'])
        if len(loader) != setup.data_length:
            raise ValueError('Tamaño de SETUPLDR inesperado')
        update(setup.extent_location() * SECTOR, loader)
        update(16 * SECTOR + 80, both32(total))
