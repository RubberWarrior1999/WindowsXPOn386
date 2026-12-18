"""Identify fixed-layout translations by hashing everything except bounded resource values."""
import hashlib
import json
import struct

from .original import ROOT
from .pe32 import PE32, checksum


def language_slots(data, pe):
    base, size = pe.directories[2]
    raw = pe.offset(base, size)
    section = pe.virtual_section(base, size)
    if section['name'] != '.rsrc' or section['flags'] & 0xa0000000:
        raise ValueError('Se requiere una sección de recursos de solo lectura')
    slots = {}

    def children(at):
        if at < 0 or at + 16 > size:
            raise ValueError('Directorio de recursos incompleto')
        named, ids = struct.unpack_from('<HH', data, raw + at + 12)
        if named + ids > 4096 or at + 16 + 8 * (named + ids) > size:
            raise ValueError('Tabla de recursos fuera de rango')
        for i in range(named + ids):
            pos = raw + at + 16 + i * 8
            key, target = struct.unpack_from('<II', data, pos)
            yield key, target, pos

    def directory(target):
        if not target & 0x80000000:
            raise ValueError('Jerarquía de recursos inesperada')
        return target & 0x7fffffff

    for kind, branch, _ in children(0):
        if kind not in (11, 16):  # message and version tables
            continue
        for name, languages, _ in children(directory(branch)):
            leaves = list(children(directory(languages)))
            if len(leaves) != 1 or (kind, name) in slots:
                raise ValueError('Recurso multilingüe o duplicado sin perfil')
            lang, entry, lang_pos = leaves[0]
            if lang > 65535 or entry + 16 > size:
                raise ValueError('Entrada de idioma inesperada')
            rva, length, _, reserved = struct.unpack_from('<IIII', data, raw + entry)
            if reserved or not length or rva < base or rva + length > base + size:
                raise ValueError('Datos de idioma fuera del directorio')
            slots[kind, name] = (lang_pos, pe.offset(rva, length), length)
    if not slots:
        raise ValueError('Sin recursos de idioma comprobables')
    return slots


def fingerprint(name, source):
    prefix = 0x4cc0 if name == 'SETUPLDR.BIN' else 0
    image = bytearray(source[prefix:])
    pe = PE32(image)
    if any(pe.directories[4]):
        raise ValueError('Firma embebida sin perfil')
    for lang, start, length in language_slots(image, pe).values():
        image[lang:lang+4] = bytes(4)
        image[start:start+length] = bytes(length)
    image[pe.checksum_at:pe.checksum_at+4] = bytes(4)
    return hashlib.sha256(source[:prefix] + image).hexdigest()


def check_variant(name, source, stage='input'):
    catalog = json.loads((ROOT / 'patches/reference/language-slots.json').read_text(encoding='utf-8'))
    if fingerprint(name, source) != catalog[name][stage]:
        raise ValueError(name + ': el código, los enlaces o la distribución de recursos requieren otro perfil.')


def localize_kernel(original, reference):
    check_variant('NTOSKRNL.EXE', original)
    target = bytearray(reference)
    pe = PE32(target)
    src = language_slots(original, PE32(original))
    dest = language_slots(target, pe)
    if src.keys() != dest.keys():
        raise ValueError('Los recursos del kernel no se corresponden')
    for key, (language, start, length) in src.items():
        out_language, out_start, out_length = dest[key]
        if length != out_length:
            raise ValueError('Tamaño de recurso de kernel incompatible')
        target[out_language:out_language+4] = original[language:language+4]
        target[out_start:out_start+length] = original[start:start+length]
    struct.pack_into('<I', target, pe.checksum_at, checksum(target, pe.checksum_at))
    check_variant('NTOSKRNL.EXE', target, 'output')
    return bytes(target)
