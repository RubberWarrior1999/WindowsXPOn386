"""Read-only identity checks and bounded extraction of user-supplied XP media."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAX_COMPONENT = 8 * 1024 * 1024


def identity(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def check_bytes(data, expected):
    if identity(data) != expected:
        raise ValueError('Input identity mismatch')


def load_inputs(root=ROOT):
    profile = json.loads((Path(root)/'patches/reference/original-inputs.json').read_text(encoding='utf-8'))
    if profile.get('format') != 'xp386-original-inputs-v1' or profile.get('id') != 'xp-pro-sp3-x86-en-vl-x14-73974':
        raise ValueError('Unsupported original media profile')
    rows = profile.get('files', [])
    if not rows or len(rows) > 32:
        raise ValueError('Expected a bounded input list')
    names = set()
    for row in rows:
        name = row['name']
        if not re.fullmatch(r'[A-Z0-9][A-Z0-9_.-]*', name) or name.casefold() in names:
            raise ValueError('Unsafe or duplicate input filename')
        names.add(name.casefold())
        if not re.fullmatch(r'/I386/[A-Z0-9_.-]+(?:;1)?', row['iso_path']):
            raise ValueError('Unexpected ISO member path')
        if type(row['compressed']) is not bool:
            raise ValueError('Explicit compression flag required')
        for field in ('container', 'expanded'):
            item = row[field]
            if type(item['bytes']) is not int or not 0 < item['bytes'] <= MAX_COMPONENT:
                raise ValueError('Unbounded component size')
            if not re.fullmatch(r'[0-9a-f]{64}', item['sha256']):
                raise ValueError('Invalid component digest')
    return profile


def hash_file(path):
    path = Path(path)
    before = path.stat()
    digest = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(1024*1024):
            digest.update(block)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Input changed during reading')
    return dict(bytes=before.st_size, sha256=digest.hexdigest())


def read_directory(directory, profile):
    directory = Path(directory).resolve()
    result = {}
    for row in profile['files']:
        path = (directory/row['name']).resolve()
        if not path.is_relative_to(directory) or path.stat().st_size != row['expanded']['bytes']:
            raise ValueError('Missing, aliased or wrong-size expanded input: '+row['name'])
        data = path.read_bytes()
        check_bytes(data, row['expanded'])
        result[row['name']] = data
    return result


class BoundedBuffer(io.BytesIO):
    def write(self, data):
        if self.tell()+len(data) > MAX_COMPONENT:
            raise ValueError('ISO member exceeds bounded extraction limit')
        return super().write(data)


def read_iso(path, profile):
    path = Path(path)
    if hash_file(path) != profile['iso']:
        raise ValueError('ISO does not match the supported original Professional SP3 edition')
    before = path.stat()
    try:
        import pycdlib
    except ImportError as error:
        raise ValueError('Install requirements-source-media.txt separately for ISO reading') from error
    cd = pycdlib.PyCdlib()
    cd.open(str(path))
    result = {}
    try:
        for row in profile['files']:
            out = BoundedBuffer()
            cd.get_file_from_iso_fp(out, iso_path=row['iso_path'])
            data = out.getvalue()
            check_bytes(data, row['container'])
            if row['compressed']:
                if os.name != 'nt':
                    raise ValueError('ISO expansion requires Windows expand.exe; use --inputs elsewhere')
                expand = Path(os.environ.get('SystemRoot', r'C:\Windows'))/'System32/expand.exe'
                with tempfile.TemporaryDirectory(prefix='xp386-original-') as td:
                    source = Path(td)/'input.ex_'
                    target = Path(td)/row['name']
                    source.write_bytes(data)
                    run = subprocess.run([str(expand), str(source), str(target)], capture_output=True, timeout=30)
                    if run.returncode or target.stat().st_size != row['expanded']['bytes']:
                        raise ValueError('Original media expansion failed: '+row['name'])
                    data = target.read_bytes()
            check_bytes(data, row['expanded'])
            result[row['name']] = data
    finally:
        cd.close()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('ISO changed during extraction')
    return result
