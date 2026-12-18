import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from verify_preparation import verify,verify_isa_delta
from xp386prep.artifacts import build_bank
from xp386prep.isa import update
from xp386prep.models import native_routes,probe_mask
from xp386prep.original import identity,read_directory,load_inputs,read_iso,BoundedBuffer,MAX_COMPONENT
from xp386prep.preparation import reconstruction_plan,prepare
from xp386prep.verify_code import verify_bank


class SourcePreparationTests(unittest.TestCase):
    def test_original_reference_gap_is_explicit(self):
        plan=reconstruction_plan(load_inputs())
        self.assertFalse(plan['public_reconstruction_complete'])
        self.assertEqual(len(plan['components']),10)
        changed={r['name'] for r in plan['components'] if r['state']=='SOURCE_TRANSFORMATION_OPEN'}
        self.assertEqual(changed,{'NTOSKRNL.EXE','NTDLL.DLL','KSECDD.SYS','ADVAPI32.DLL'})
        self.assertEqual(sum(r['state']=='UNCHANGED_INPUT_MATCHES_REFERENCE' for r in plan['components']),6)

    def test_486_without_cpuid_keeps_native_routes_in_model(self):
        routes=native_routes(probe_mask(False,True))
        self.assertEqual(routes,dict(cpuid=False,bswap=True,xadd=True,cmpxchg=True,cx8=False))

    def test_cx8_requires_reported_capability(self):
        self.assertFalse(native_routes(probe_mask(True,True,1,5<<8,0))['cx8'])
        self.assertTrue(native_routes(probe_mask(True,True,1,5<<8,0x100))['cx8'])
        self.assertFalse(native_routes(4)['cx8'])
        self.assertFalse(native_routes(0)['xadd'])
        with self.assertRaises(ValueError):native_routes(8)

    def test_empty_bank_no_longer_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);build_bank(p/'bank',3,False)
            path=p/'bank/bank.json';data=json.loads(path.read_text());data['programs']=[]
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'program set'):verify_bank(p/'bank')

    def test_invalid_bank_parameters_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);build_bank(p/'bank',3,False)
            path=p/'bank/bank.json';data=json.loads(path.read_text());data['synthetic_cpuid']['family']=5
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'configuration'):verify_bank(p/'bank')

    def test_expanded_input_identity_and_alias(self):
        data=b'synthetic original input'
        profile={'files':[dict(name='ONE.DLL',expanded=identity(data))]}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'ONE.DLL').write_bytes(data)
            self.assertEqual(read_directory(p,profile),{'ONE.DLL':data})
            (p/'ONE.DLL').write_bytes(data[:-1]+b'!')
            with self.assertRaises(ValueError):read_directory(p,profile)
            profile['files'][0]['name']='../ONE.DLL'
            with self.assertRaises(ValueError):read_directory(p,profile)

    def test_wrong_iso_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'wrong.iso';p.write_bytes(b'synthetic wrong media')
            with self.assertRaisesRegex(ValueError,'supported original'):read_iso(p,load_inputs())

    def test_component_buffer_is_bounded(self):
        b=BoundedBuffer();b.seek(MAX_COMPONENT)
        with self.assertRaises(ValueError):b.write(b'!')

    def test_isa_independent_insertion_verifier(self):
        for codec,bom in [('latin1',b''),('utf-16le',b'\xff\xfe'),('utf-16be',b'\xfe\xff')]:
            original=bom+'[Version]\r\nKeep=1\r\n[AddReg]\r\n; keep\r\n[Other]\r\nTail=2\r\n'.encode(codec)
            result,_=update(original,hashlib.sha256(original).hexdigest())
            self.assertEqual(verify_isa_delta(original,result)['inserted_values'],5)
            broken=result.replace('Tail=2'.encode(codec),'Tail=3'.encode(codec))
            with self.assertRaises(ValueError):verify_isa_delta(original,broken)

    def test_isa_wrong_section_and_extra_directive_rejected(self):
        original=b'[AddReg]\n; keep\n[Other]\nTail=2\n'
        result,_=update(original,hashlib.sha256(original).hexdigest())
        insertion=result[len(b'[AddReg]\n; keep\n'):-len(b'[Other]\nTail=2\n')]
        with self.assertRaises(ValueError):verify_isa_delta(original,original+insertion)
        modified=result.replace(b'[Other]',b'BadDirective=1\n[Other]')
        with self.assertRaises(ValueError):verify_isa_delta(original,modified)

    def test_low_storage_rejects_before_output_creation(self):
        profile={'files':[dict(name='ONE.DLL',expanded=identity(b'fixture'))]}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'out'
            with patch('xp386prep.preparation.shutil.disk_usage') as disk:
                disk.return_value.free=25*2**30
                with self.assertRaisesRegex(ValueError,'Storage reserve'):prepare(p,profile,{'ONE.DLL':b'fixture'},3,False)
            self.assertFalse(p.exists())

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'KEEP.txt').write_bytes(b'keep')
            with self.assertRaisesRegex(ValueError,'new output'):prepare(p,{}, {},3,False)
            self.assertEqual((p/'KEEP.txt').read_bytes(),b'keep')

    def test_incomplete_receipt_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'INCOMPLETE.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'Incomplete'):verify(p)

    def test_full_synthetic_preparation_and_independent_negative_controls(self):
        # Fixture bytes are invented, never Windows files. The verifier still
        # checks identities against an independent supplied fixture catalog.
        original=load_inputs()
        inputs={r['name']:('synthetic '+r['name']).encode() for r in original['files']}
        inputs['HIVESYS.INF']=b'[AddReg]\n; synthetic\n[Other]\nKeep=1\n'
        profile=copy.deepcopy(original)
        for row in profile['files']:row['expanded']=identity(inputs[row['name']])
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'prepared';prepare(out,profile,inputs,3,False)
            with patch('verify_preparation.load_inputs',return_value=profile):
                self.assertEqual(verify(out)['helpers'],13)
                receipt_path=out/'PREPARATION.json';receipt=receipt_path.read_bytes()
                data=json.loads(receipt);data['strict_admitted']=True
                receipt_path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError,'certification'):verify(out)
                receipt_path.write_bytes(receipt)
                extra=out/'EXTRA.txt';extra.write_bytes(b'unexpected')
                with self.assertRaisesRegex(ValueError,'Undeclared'):verify(out)
                extra.unlink()
                data=json.loads(receipt);data['files'][0]['path']='../OUTSIDE.json'
                receipt_path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError,'Unsafe'):verify(out)
                receipt_path.write_bytes(receipt)
                target=out/'inputs/NTDLL.DLL';target.write_bytes(b'corrupt')
                data=json.loads(receipt)
                for row in data['files']:
                    if row['path']=='inputs/NTDLL.DLL':row.update(identity(b'corrupt'))
                receipt_path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError,'Original input'):verify(out)

    def test_interrupted_generation_leaves_incomplete_marker(self):
        original=load_inputs();profile=copy.deepcopy(original)
        inputs={r['name']:b'synthetic' for r in profile['files']}
        inputs['HIVESYS.INF']=b'[AddReg]\n'
        for row in profile['files']:row['expanded']=identity(inputs[row['name']])
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'partial'
            with patch('xp386prep.preparation.build_bank',side_effect=OSError('simulated disk failure')):
                with self.assertRaises(OSError):prepare(out,profile,inputs,3,False)
            self.assertTrue((out/'INCOMPLETE.json').is_file())
            with self.assertRaisesRegex(ValueError,'Incomplete'):verify(out)


if __name__=='__main__':unittest.main()
