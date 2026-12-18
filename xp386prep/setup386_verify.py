"""Independent readback of all Setup replacements and unchanged ISO files."""
import hashlib
import json

from .original import hash_file
from .setup386_edition import index_iso


class Digest:
    def __init__(self):
        self.hash = hashlib.sha256()

    def write(self, data):
        self.hash.update(data)
        return len(data)


def digest_member(cd, path):
    sink = Digest()
    cd.get_file_from_iso_fp(sink, iso_path=path)
    return sink.hash.hexdigest()


def compare_media(source, output, replacements):
    import pycdlib
    verified = pycdlib.PyCdlib()
    verified.open(str(output))
    try:
        original, dirs = index_iso(source)
        candidate, new_dirs = index_iso(verified)
        if new_dirs != dirs or set(candidate) != set(original) | {'i386/__v15xx.exe'}:
            raise ValueError('Cambió el inventario del CD')
        compared = set()
        for key, path in candidate.items():
            if key in replacements:
                if digest_member(verified, path) != replacements[key]:
                    raise ValueError('Lectura de salida incorrecta: ' + path)
                continue
            other = original[key]
            a, b = source.get_record(iso_path=other), verified.get_record(iso_path=path)
            extent = (a.extent_location(), a.data_length)
            if extent != (b.extent_location(), b.data_length):
                raise ValueError('Se movió un archivo ajeno al parche: ' + path)
            if extent not in compared:
                if digest_member(source, other) != digest_member(verified, path):
                    raise ValueError('Cambió un archivo ajeno al parche: ' + path)
                compared.add(extent)
        if not replacements.keys() <= candidate.keys():
            raise ValueError('Faltan archivos del parche')
    finally:
        verified.close()


def receipt_path(path):
    return path.with_suffix(path.suffix + '.build.json')


def verify_saved(path, historical):
    actual = hash_file(path)
    if actual != historical:
        receipt = receipt_path(path)
        if not receipt.is_file() or receipt.stat().st_size > 65536:
            raise ValueError('Se necesita el recibo .iso.build.json que acompaña a esta variante')
        data = json.loads(receipt.read_text(encoding='utf-8'))
        if data.get('format') != 'xp386-media-components-v1' or data.get('output') != actual:
            raise ValueError('La ISO difiere del recibo de construcción')
    return actual['sha256']
