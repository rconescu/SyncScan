"""Internal trace refusal fixtures, never simulated guest success receipts."""
import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from syncscan.boot_trace import summarize,MAX_BYTES
class BootTraceTests(unittest.TestCase):
    def test_repeated_faults_are_counted_without_growing_report(self):
        r=summarize(b'SS_COMPAT_BOOT\n'+b'SS_MMIO_UNSUPPORTED clock read 0x40\n'*100)
        self.assertEqual(r['deduplicated_events'][0]['count'],100)
        self.assertEqual(len(r['deduplicated_events']),1)
        self.assertFalse(r['QNX_or_Ford_boot_proven'])
    def test_semihost_exit_is_not_reported_as_cpu_fault(self):
        r=summarize(b'Taking exception 16 [Semihosting call] on CPU 0\nSS_COMPAT_PROCESS_EXIT\n')
        self.assertIsNone(r['first_failure'])
        self.assertEqual(r['stages_observed'],['SS_COMPAT_PROCESS_EXIT'])
    def test_first_actual_exception_is_preserved(self):
        r=summarize(b'Taking exception 1 [Undefined Instruction] on CPU 0\nSS_COMPAT_EXCEPTION pc=00101E5C\n')
        self.assertIn('Undefined Instruction',r['first_failure'])
        self.assertEqual(len(r['deduplicated_events']),2)
    def test_output_line_and_event_budgets_fail_closed(self):
        for raw in (b'x'*(MAX_BYTES+1),b'x'*4097,b'\n'.join(f'SS_MMIO_UNSUPPORTED r {i}'.encode() for i in range(129))):
            with self.assertRaises(ValueError):summarize(raw)

    def test_normal_interrupt_is_not_failure_and_initrd_failure_is_preserved(self):
        r=summarize(b'Taking exception 5 [IRQ] on CPU 0\n[0.5] Initramfs unpacking failed: no cpio magic\nKernel panic - not syncing: VFS\n')
        self.assertEqual(r['first_failure'],'Initramfs unpacking failed: no cpio magic')
        self.assertEqual(len(r['deduplicated_events']),2)
