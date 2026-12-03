from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.model import KNOWLEDGE, DEFINITIONS, DEFAULT_CONFIG, Simulator


class KnowledgeTests(unittest.TestCase):
    def test_version_provenance_and_validation_boundary(self):
        self.assertEqual(KNOWLEDGE["schema_version"], 1)
        self.assertEqual(KNOWLEDGE["kind"], "authored-simulation-knowledge")
        self.assertTrue(KNOWLEDGE["provenance"])
        self.assertTrue(KNOWLEDGE["license"])
        self.assertFalse(KNOWLEDGE["hardware_validated"])

    def test_profiles_do_not_invent_network_addresses(self):
        ids = [p["id"] for p in KNOWLEDGE["profiles"]]
        self.assertEqual(len(ids), len(set(ids)))
        for profile in KNOWLEDGE["profiles"]:
            self.assertEqual(profile["diagnostic_addresses"], [])
            self.assertEqual(profile["validation"], "synthetic fixture only")

    def test_definition_integrity(self):
        self.assertEqual(set(DEFAULT_CONFIG), {d["id"] for d in DEFINITIONS})
        self.assertEqual(len(DEFINITIONS), len(DEFAULT_CONFIG))
        self.assertEqual(Simulator._validate_changes(DEFAULT_CONFIG, complete=True), DEFAULT_CONFIG)
        for definition in DEFINITIONS:
            self.assertTrue(definition["category"])
            self.assertTrue(definition["title"])

    def test_services_have_no_implicit_executor(self):
        for service in Simulator().state()["services"]:
            self.assertFalse(service["available"])
            self.assertNotIn("command", service)
            self.assertTrue(service["reason"])


if __name__ == "__main__":
    unittest.main()
