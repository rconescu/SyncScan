"""Validated, portable dashboard definitions. Units never alter source PID data."""
import copy
import math
import re

PARAMETERS = {
    "rpm": {"title": "Engine speed", "units": ["rpm"], "min": 0, "max": 6000},
    "speed": {"title": "Vehicle speed", "units": ["km/h", "mph"], "min": 0, "max": 180},
    "coolant": {"title": "Coolant temperature", "units": ["°C", "°F"], "min": 0, "max": 140},
    "voltage": {"title": "Battery voltage", "units": ["V"], "min": 0, "max": 16},
}
STYLES = ("analog", "digital", "horizontal-bar", "vertical-bar", "line")


def display_value(pid, value, unit):
    if pid not in PARAMETERS or unit not in PARAMETERS[pid]["units"]:
        raise ValueError("Unsupported parameter/unit association")
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("Value must be finite")
    if unit == "mph":
        return value / 1.609344
    if unit == "°F":
        return value * 1.8 + 32
    return value


def default_gauge(pid, size=1):
    definition = PARAMETERS[pid]
    return {"title": definition["title"], "unit": definition["units"][0],
            "min": definition["min"], "max": definition["max"], "style": "analog",
            "color": "#12669D", "warning_low": None, "warning_high": None, "size": size}


def validate_layouts(layouts):
    if not isinstance(layouts, list) or not 1 <= len(layouts) <= 8:
        raise ValueError("Save between 1 and 8 dashboard pages")
    result = []
    for layout in layouts:
        if (not isinstance(layout, dict) or set(layout) not in ({"name", "pids"}, {"name", "pids", "gauges"})
                or not isinstance(layout["name"], str) or not 1 <= len(layout["name"]) <= 32
                or any(ord(c) < 32 for c in layout["name"])
                or not isinstance(layout["pids"], list) or not 1 <= len(layout["pids"]) <= 4
                or any(not isinstance(pid, str) or pid not in PARAMETERS for pid in layout["pids"])
                or len(set(layout["pids"])) != len(layout["pids"])):
            raise ValueError("Invalid dashboard layout")
        gauges = layout.get("gauges", {pid: default_gauge(pid, 4 // len(layout["pids"])) for pid in layout["pids"]})
        if not isinstance(gauges, dict) or set(gauges) != set(layout["pids"]):
            raise ValueError("Gauge definitions must match this page's parameters")
        for pid, gauge in gauges.items():
            required = set(default_gauge(pid))
            if not isinstance(gauge, dict) or set(gauge) != required:
                raise ValueError("Incomplete gauge definition")
            if (not isinstance(gauge["title"], str) or not 1 <= len(gauge["title"]) <= 32
                    or any(ord(c) < 32 for c in gauge["title"])
                    or gauge["unit"] not in PARAMETERS[pid]["units"]
                    or gauge["style"] not in STYLES or type(gauge["size"]) is not int or gauge["size"] not in (1, 2, 4)
                    or not isinstance(gauge["color"], str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", gauge["color"])):
                raise ValueError("Invalid gauge appearance or units")
            for field in ("min", "max", "warning_low", "warning_high"):
                value = gauge[field]
                if value is None and field.startswith("warning_"):
                    continue
                if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1_000_000:
                    raise ValueError("Gauge ranges/thresholds must be finite numbers")
            if gauge["min"] >= gauge["max"]:
                raise ValueError("Gauge minimum must be below its maximum")
            low, high = gauge["warning_low"], gauge["warning_high"]
            for value in (low, high):
                if value is not None and not gauge["min"] <= value <= gauge["max"]:
                    raise ValueError("Warning threshold must be inside the gauge range")
            if low is not None and high is not None and low >= high:
                raise ValueError("Low warning must be below high warning")
        if sum(g["size"] for g in gauges.values()) > 4:
            raise ValueError("This dashboard exceeds four column slots; shrink a gauge or use another page")
        result.append({"name": layout["name"], "pids": list(layout["pids"]), "gauges": copy.deepcopy(gauges)})
    return result
