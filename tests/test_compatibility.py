from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from syncscan.compatibility import assess, database
from syncscan.emulation import find_qemu, probe_virtual_can


class CompatibilityTests(unittest.TestCase):
    def test_unknown_target_is_untested_and_cannot_execute(self):
        value=assess({"system":{}})
        self.assertEqual(value["candidate_adapters"],[])
        self.assertTrue(all(v["status"]=="untested" and v["executable"] is False for v in value["operations"].values()))

    def test_versions_select_candidates_but_do_not_grant_capabilities(self):
        for release, architecture, candidate in (("6.5.0","armle","qnx65-armle"),("6.5.0","armle-v7","qnx65-armle-v7"),("6.6.0","armle-v7","qnx66-arm")):
            value=assess({"system":{"os":"QNX","release":release,"architecture":architecture},"qualified":True,"live_transmit_enabled":True})
            self.assertEqual(value["candidate_adapters"][0]["id"],candidate)
            self.assertFalse(value["live_transmit_enabled"])
            self.assertTrue(all(not operation["executable"] for operation in value["operations"].values()))

    def test_lookalike_versions_do_not_match(self):
        value=assess({"system":{"os":"QNX","release":"6.50","architecture":"armle-v7"}})
        self.assertEqual(value["candidate_adapters"],[])

    def test_database_distinguishes_scope_and_original_mx(self):
        data=database()
        self.assertEqual(data["operations"]["original_mx_read"],["mx_spp"])
        self.assertTrue(all(e["status"]!="supported" for e in data["environments"] if e["os"]=="QNX"))

    def test_documented_hardware_does_not_identify_the_owner_or_qualify_a_board(self):
        hardware=database()['reference_hardware']
        self.assertEqual(hardware['manufacturer_evidence']['processor_family'],'TI OMAP5')
        self.assertIsNone(hardware['personal_apim_chipset'])
        self.assertIsNone(hardware['personal_apim_qnx_version'])
        self.assertFalse(hardware['complete_apim_model_available'])
        for machine in hardware['machine_choices']:
            self.assertFalse(machine['APIM_model'])
            self.assertFalse(machine['Ford_firmware_boot_qualified'])

    @unittest.skipUnless(find_qemu(),"QEMU optional; no runtime is downloaded")
    def test_paused_generic_dual_can_model_has_no_host_connection(self):
        with tempfile.TemporaryDirectory() as temp:
            value=probe_virtual_can(Path(temp)/"receipt.json")
        self.assertEqual(value["status"],"paused-model-instantiated")
        self.assertEqual(value["can_networks"],["hscan","mscan"])
        for field in ("qnx_runtime_executed","apim_emulation","hardware_validated","host_can_connected","guest_cpu_executed"):
            self.assertFalse(value[field])
        self.assertNotIn("socketcan"," ".join(value["command"]))
