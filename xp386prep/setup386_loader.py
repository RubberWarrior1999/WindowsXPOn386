"""Build the uniprocessor Setup file selector for X14-73974."""
import hashlib
import struct

from .pe32 import PE32, checksum

ORIGINAL = '7d9951a0007f378d01f04c01141d6bd111fd4f4d0b3f1c76f05f5438c7121ddc'
EXPECTED = 'c0618c9ae5d8775f3e73c7f66b7b358066686aee026df533a1535e091f7d3286'


def relative(opcode, site, target):
    return bytes([opcode]) + struct.pack('<i', target - site - 5)


def build_loader(source):
    localized = hashlib.sha256(source).hexdigest() != ORIGINAL
    if localized:
        from .setup386_language import check_variant
        check_variant('SETUPLDR.BIN', source)
    prefix = 0x4cc0
    image = bytearray(source[prefix:])
    pe = PE32(image)
    section = pe.sections[0]
    start = section['va'] + section['virtual_size']
    file_at = pe.offset(start, 51)
    if start != 0x32dcd or any(image[file_at:file_at + 51]):
        raise ValueError('Espacio de código inesperado')

    def write(rva, data):
        at = pe.offset(rva, len(data))
        image[at:at + len(data)] = data

    # Reuse the two hardware probes. Preserve the native feature path.
    write(0x1f3c0, relative(0xe8, 0x1f3c0, 0x15cdc) + bytes.fromhex('85c0 7417 eb00'))
    stub = bytearray.fromhex('9c 50 51')  # pushfd, push eax, push ecx
    stub += relative(0xe8, start + len(stub), 0x15c98)
    stub += bytes.fromhex('84c0 7400')
    displacement = len(stub) - 1
    name = b'\\i386\\__v15xx.exe\0'
    site = start + len(stub)
    stub += relative(0xe8, site, site + 5 + len(name)) + name
    stub += bytes.fromhex('58 89442418')  # replace only the filename argument
    stub[displacement] = len(stub) - displacement - 1
    stub += bytes.fromhex('59 58 9d')
    stub += relative(0xe9, start + len(stub), 0x12a8e)
    write(start, stub)
    for site in (0x20f5d, 0x2132e):
        write(site, relative(0xe8, site, start))
    struct.pack_into('<I', image, section['header'] + 8, section['virtual_size'] + len(stub))
    struct.pack_into('<I', image, pe.checksum_at, checksum(image, pe.checksum_at))
    result = source[:prefix] + image
    if localized:
        check_variant('SETUPLDR.BIN', result, 'output')
    elif hashlib.sha256(result).hexdigest() != EXPECTED:
        raise ValueError('SETUPLDR.BIN generado difiere de la referencia')
    return result
