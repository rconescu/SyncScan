"""Replay a narrow sanitized receive-payload format without any transmit path.

Only supported mode-01 sensor payloads are accepted. VIN, arbitrary CAN frames,
requests, routines and commands cannot be represented by this format.
"""
import re
from .integrity import atomic_json, read_json
from .native import Native
from .application import Application

PID_NAMES = {4: "engine_load_percent", 5: "coolant_c", 11: "manifold_kpa", 12: "engine_rpm",
             13: "vehicle_speed_kmh", 15: "intake_air_c", 17: "throttle_percent",
             66: "control_module_voltage", 92: "oil_c"}


def replay(recording):
    if (not isinstance(recording, dict) or set(recording) != {"schema_version", "kind", "provenance", "frames"}
            or type(recording["schema_version"]) is not int or recording["schema_version"] != 1
            or recording["kind"] != "sanitized-obd-receive-payloads"
            or recording["provenance"] not in ("authored-fixture", "owner-sanitized-capture")
            or not isinstance(recording["frames"], list) or not 1 <= len(recording["frames"]) <= 4096):
        raise ValueError("Unsupported receive capture envelope")
    native = Native()
    application = Application(mode=0)
    last = -1
    samples = []
    for frame in recording["frames"]:
        if not isinstance(frame, dict) or set(frame) != {"time_ms", "network", "source", "payload"}:
            raise ValueError("Invalid receive frame")
        stamp = frame["time_ms"]
        if type(stamp) is not int or not 0 <= stamp <= 86_400_000 or stamp < last:
            raise ValueError("Capture timestamps must be ordered within 24 hours")
        if frame["network"] not in ("HS-CAN1", "HS-CAN2", "HS-CAN3", "MS-CAN", "unknown"):
            raise ValueError("Unknown capture network label")
        if type(frame["source"]) is not int or not 0 <= frame["source"] <= 0x1fffffff:
            raise ValueError("Invalid source address")
        if not isinstance(frame["payload"], str) or not re.fullmatch(r"41[0-9A-F]{4}(?:[0-9A-F]{2})?", frame["payload"]):
            raise ValueError("Only supported receive-side sensor payloads are accepted")
        raw = bytes.fromhex(frame["payload"])
        if raw[1] not in PID_NAMES:
            raise ValueError("PID definition is unavailable")
        application.receive(("HS-CAN1", "HS-CAN2", "HS-CAN3", "MS-CAN", "unknown").index(frame["network"]), frame["source"], raw, stamp)
        samples.append({"time_ms": stamp, "network_label": frame["network"], "source_address": frame["source"],
                        "pid": raw[1], "parameter": PID_NAMES[raw[1]], "value": native.decode(raw)})
        last = stamp
    return {"schema_version": 1, "kind": "offline-receive-replay", "provenance": recording["provenance"],
            "samples": samples, "vehicle_requests": 0, "hardware_validated": False,
            "limitations": "Transport labels/addresses are unverified capture metadata. Decoded values do not establish hardware support or diagnosis."}


def replay_file(source, output):
    result = replay(read_json(source))
    atomic_json(output, result)
    return result
