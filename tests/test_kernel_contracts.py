from dataclasses import replace
import copy,json,struct,tempfile,unittest
from pathlib import Path
from xp386prep.kernel_admission import Context,decide,recovery_action,normalize_instruction
from xp386prep.kernel_bundle import emit_index
from xp386prep.kernel_recovery import map_program
from xp386prep.generators import xadd_up,cmpxchg_up,cx8_up
from xp386prep.kernel_lookup import generate as generate_lookup
from xp386prep.verify_code import verify_structure
from xp386prep.models import xadd
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_kernel_sources import path_states


def qualified():
    return Context(cpu_initialized=True,image_identity_matches=True,instruction_identity_matches=True,
                   instruction_boundary_proved=True,frame_abi_bound=True,encoding_legal=True,
                   frame_snapshot_bound=True,lease_epoch_matches=True,normal_resident_writable=True,
                   whole_span_nonfaulting=True,stack_nonfaulting=True,exclusive_observers=True,
                   no_code_stack_alias=True,recovery_bound=True)


class KernelContractsTests(unittest.TestCase):
    def test_malformed_model_evidence_is_not_truthy_admission(self):
        for fields in ({'cpu_initialized':'false'},{'cpus':True},{'cpus':0},{'flags':-1}):
            with self.assertRaises(ValueError):Context(**fields)

    def test_unknown_operation_has_no_recovery_policy(self):
        with self.assertRaises(ValueError):recovery_action({0},'unknown')

    def test_instruction_normalization_handles_loaded_base_and_wrap(self):
        original=b'\x90'+(0x12345678).to_bytes(4,'little')+b'\x90'
        for delta in (0,0x800d0000,-0x300000):
            live=original[:1]+((0x12345678+delta)&0xffffffff).to_bytes(4,'little')+original[-1:]
            self.assertEqual(normalize_instruction(live,[1],delta),original)

    def test_relocation_crossing_or_overlapping_instruction_rejected(self):
        for offsets in ([-1],[4],[0,1],[1,1]):
            with self.assertRaises(ValueError):normalize_instruction(b'fixture',[*offsets],0)

    def test_source_lookup_decodes_and_has_balanced_call_stack(self):
        p=generate_lookup();r=verify_structure(p.code,p.name)
        self.assertTrue(r['stack_balanced']);self.assertFalse(p.contract['strict_admitted'])

    def test_default_never_admits_compatibility(self):
        for op in ('bswap','xadd','cmpxchg','cmpxchg8b','cpuid','invlpg'):
            self.assertTrue(decide(op,Context()).startswith('DELEGATE'))

    def test_each_identity_frame_lease_requirement_remains_necessary(self):
        ready=qualified();self.assertEqual(decide('xadd',ready),'MODEL_UP_BACKEND_ONLY')
        for key in ('image_identity_matches','instruction_identity_matches','instruction_boundary_proved','frame_abi_bound','encoding_legal','frame_snapshot_bound','lease_epoch_matches','normal_resident_writable','whole_span_nonfaulting','stack_nonfaulting','exclusive_observers','no_code_stack_alias','recovery_bound'):
            with self.subTest(requirement=key):self.assertTrue(decide('xadd',replace(ready,**{key:False})).startswith('DELEGATE'))

    def test_interrupt_debug_and_reentry_contexts_are_rejected(self):
        for flags in (0x302,0x4202,0x10202,0x20202):self.assertTrue(decide('bswap',replace(qualified(),flags=flags)).startswith('DELEGATE'))
        self.assertEqual(decide('xadd',replace(qualified(),nesting_depth=1)),'DELEGATE_CONTEXT')

    def test_kernel_user_and_mp_obligations_are_independent(self):
        for op in ('xadd','cmpxchg','cmpxchg8b'):
            self.assertEqual(decide(op,replace(qualified(),cpl=3)),'DELEGATE_MEMORY_CONTRACT')
            self.assertEqual(decide(op,replace(qualified(),cpus=2)),'DELEGATE_MEMORY_CONTRACT')
        self.assertEqual(decide('bswap',replace(qualified(),cpl=3,cpus=2)),'MODEL_REGISTER_BACKEND_ONLY')

    def test_native_and_initialization_order(self):
        cpu=replace(qualified(),family_486_or_later=True)
        for op in ('bswap','xadd','cmpxchg','invlpg'):self.assertEqual(decide(op,cpu),'DELEGATE_NATIVE')
        self.assertNotEqual(decide('cmpxchg8b',cpu),'DELEGATE_NATIVE')
        cpu=replace(cpu,cpuid=True,cx8=True)
        self.assertEqual(decide('cmpxchg8b',cpu),'DELEGATE_NATIVE')
        self.assertEqual(decide('cpuid',cpu),'DELEGATE_NATIVE')
        self.assertEqual(decide('cpuid',replace(cpu,cpu_initialized=False)),'DELEGATE_INITIALIZATION')

    def test_invlpg_and_unknown_operations_not_silently_substituted(self):
        self.assertEqual(decide('invlpg',qualified()),'DELEGATE_TLB_CONTRACT')
        self.assertEqual(decide('rdtsc',qualified()),'DELEGATE_UNKNOWN')

    def test_post_commit_xadd_retry_is_a_counterexample(self):
        first=xadd(41,1,0x202);repeated=xadd(first['memory'],1,0x202)
        self.assertEqual(first['memory'],42);self.assertEqual(repeated['memory'],43)
        self.assertNotEqual(first['source'],repeated['source'])
        self.assertEqual(recovery_action({1},'xadd'),'RESUME_WITH_SAVED_RESULT_NEVER_REEXECUTE')

    def test_cx8_partial_write_cannot_be_called_general_recovery(self):
        original=(1<<32)|2;desired=(0xaabbccdd<<32)|0x11223344
        partial=(original&0xffffffff00000000)|(desired&0xffffffff)
        self.assertNotIn(partial,(original,desired))
        self.assertEqual(recovery_action({1},'cmpxchg8b'),'PARTIAL_PUBLICATION_NO_GENERAL_RECOVERY')

    def test_failed_successful_cmpxchg_merge_requires_outcome(self):
        result=map_program(cmpxchg_up().code,'cmpxchg_up_core')
        self.assertTrue(any(r['commit_before']==[0,1]and r['action']=='OUTCOME_EVIDENCE_REQUIRED_NO_AUTOMATIC_RETRY'for r in result['entries']))

    def test_source_recovery_map_matches_independent_path_enumeration(self):
        for program in (xadd_up(),cmpxchg_up(),cx8_up()):
            report=map_program(program.code,program.name);rows,states=path_states(program.code)
            self.assertEqual(len(report['entries']),len(rows))
            for entry in report['entries']:self.assertEqual(entry['commit_before'],sorted(states[entry['offset']]))

    def test_commit_state_policy_does_not_treat_unknown_as_replay(self):
        for values in (set(),{2},{4}):
            with self.assertRaises(ValueError):recovery_action(values,'xadd')

    def test_index_is_bound_to_whole_image_identity(self):
        catalog=dict(input=dict(sha256='a'*64),sites=[dict(rva=0x1000,bytes=2,operation='bswap',locked=False,instruction_sha256='b'*64,runtime_qualified=False)])
        blob=emit_index(catalog);self.assertEqual(len(blob),84)
        self.assertEqual(blob[8:40],bytes.fromhex('a'*64))
        changed=copy.deepcopy(catalog);changed['input']['sha256']='c'*64
        self.assertNotEqual(blob,emit_index(changed))

    def test_duplicate_keys_or_runtime_promotion_are_rejected(self):
        row=dict(rva=0x1000,bytes=2,operation='bswap',locked=False,instruction_sha256='b'*64,runtime_qualified=False)
        catalog=dict(input=dict(sha256='a'*64),sites=[row,row])
        with self.assertRaises(ValueError):emit_index(catalog)
        catalog['sites']=[dict(row,runtime_qualified=True)]
        with self.assertRaises(ValueError):emit_index(catalog)


if __name__=='__main__':unittest.main()
