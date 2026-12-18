"""Optional PE regression with the user's privately extracted X14-73974 NTDLL."""
import os
import struct
import tempfile
import unittest
from pathlib import Path

from xp386prep.ntdll_source import build_ntdll
from xp386prep.pe32 import PE32, checksum
from xp386prep.setup386_cab import cabinet_members
from xp386prep.setup386_language import check_variant, language_slots
from xp386prep.setup386_verify import verify_saved


class MediaTests(unittest.TestCase):
    def test_incomplete_cabinet(self):
        with self.assertRaises(ValueError):
            cabinet_members(b'MSCF')

    def test_unknown_iso_needs_matching_receipt(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'disc.iso'
            path.write_bytes(b'fixture')
            with self.assertRaisesRegex(ValueError, 'recibo'):
                verify_saved(path, {})

    @unittest.skipUnless(os.environ.get('XP386_ORIGINAL_INPUTS'), 'Set XP386_ORIGINAL_INPUTS to run the private PE test')
    def test_translated_message_preserved_and_code_change_rejected(self):
        image = bytearray((Path(os.environ['XP386_ORIGINAL_INPUTS']) / 'NTDLL.DLL').read_bytes())
        pe = PE32(image)
        lang, start, size = language_slots(image, pe)[11, 1]
        messages = image[start:start + size]
        old = 'System'.encode('utf-16le')
        self.assertIn(old, messages)
        messages = messages.replace(old, 'Equipo'.encode('utf-16le'), 1)
        image[start:start + size] = messages
        struct.pack_into('<I', image, lang, 0x0c0a)
        struct.pack_into('<I', image, pe.checksum_at, checksum(image, pe.checksum_at))
        result, _ = build_ntdll(bytes(image), localized=True)
        check_variant('NTDLL.DLL', result, 'output')
        dest_lang, dest, dest_size = language_slots(result, PE32(result))[11, 1]
        self.assertEqual(result[dest:dest + dest_size], messages)
        self.assertEqual(struct.unpack_from('<I', result, dest_lang)[0], 0x0c0a)
        image[pe.offset(pe.entry)] ^= 1
        with self.assertRaisesRegex(ValueError, 'NTDLL'):
            build_ntdll(bytes(image), localized=True)


if __name__ == '__main__':
    unittest.main()
