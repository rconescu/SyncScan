import copy
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.dashboard import default_gauge, display_value, validate_layouts, STYLES
from syncscan.model import Simulator


class DashboardTests(unittest.TestCase):
    def layout(self):
        return {"name": "Road", "pids": ["speed"], "gauges": {"speed": default_gauge("speed", 4)}}

    def test_unit_conversion_does_not_change_raw_values(self):
        self.assertAlmostEqual(display_value("speed", 100, "mph"), 62.13711922)
        self.assertEqual(display_value("coolant", 100, "°F"), 212)
        self.assertEqual(display_value("voltage", 13.8, "V"), 13.8)
        for args in (("speed", math.nan, "mph"), ("coolant", 10, "mph"), ("unknown", 10, "V")):
            with self.assertRaises(ValueError):
                display_value(*args)

    def test_legacy_layout_normalizes(self):
        layouts = validate_layouts([{"name": "Road", "pids": ["speed", "voltage"]}])
        self.assertEqual(layouts[0]["gauges"]["speed"]["size"], 2)

    def test_all_display_types_and_custom_units(self):
        layout = self.layout()
        gauge = layout["gauges"]["speed"]
        gauge.update(unit="mph", title="Road speed", max=120, warning_high=90, color="#dd8833")
        for style in STYLES:
            gauge["style"] = style
            self.assertEqual(validate_layouts([layout])[0]["gauges"]["speed"]["style"], style)

    def test_invalid_gauge_definitions(self):
        for key, value in (("color", "url(http://example.com)"), ("unit", "°C"), ("style", "script"),
                           ("min", 200), ("max", 0), ("warning_high", 1000), ("warning_low", math.nan),
                           ("size", True), ("title", "X\nY"), ("min", False)):
            layout = self.layout()
            layout["gauges"]["speed"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate_layouts([layout])

    def test_size_budget_and_parameter_association(self):
        layout = self.layout()
        layout["pids"].append("voltage")
        layout["gauges"]["voltage"] = default_gauge("voltage", 2)
        with self.assertRaisesRegex(ValueError, "slots"):
            validate_layouts([layout])
        del layout["gauges"]["voltage"]
        with self.assertRaises(ValueError):
            validate_layouts([layout])

    def test_custom_dashboard_persists_and_driving_guard_holds(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "state.json"
            model = Simulator(path)
            layout = self.layout()
            layout["gauges"]["speed"].update(unit="mph", max=120)
            model.save_layouts([layout])
            self.assertEqual(Simulator(path).layouts[0], layout)
            model.set_scenario("driving")
            with self.assertRaisesRegex(ValueError, "Park"):
                model.save_layouts([copy.deepcopy(layout)])


if __name__ == "__main__":
    unittest.main()
