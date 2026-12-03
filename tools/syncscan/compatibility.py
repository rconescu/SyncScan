"""Version-aware adapter selection and capability requirements; no permissions."""
import ctypes as C

from .integrity import read_json
from .native import Native
from .package import ROOT

CAPABILITIES = ("graphics", "touch", "native_receive", "native_diagnostics", "mx_spp", "storage", "tls")


def database():
    data = read_json(ROOT / "data/compatibility.json")
    if data.get("schema_version") != 1 or data.get("hardware_validated") is not False:
        raise ValueError("Unsupported compatibility database")
    if any(row["status"] not in ("supported", "partially-supported", "unsupported", "untested") for row in data["environments"] + data["deployment"]):
        raise ValueError("Unknown compatibility status")
    if any(set(required)-set(CAPABILITIES) for required in data["operations"].values()):
        raise ValueError("Unknown runtime capability")
    return data


def assess(report):
    """Inputs are measured claims, not authenticated target/capability evidence."""
    data = database()
    system = report.get("system", {})
    os_name, release, architecture = (system.get(key) or "unknown" for key in ("os", "release", "architecture"))
    if any(not isinstance(s, str) or len(s)>128 or "\0" in s for s in (os_name, release, architecture)):
        raise ValueError("Invalid target identity field")
    matches = [e for e in data["environments"] if e["os"] == os_name and architecture in e["architectures"] and any(release == prefix or release.startswith(prefix+".") for prefix in e["release_prefixes"])]
    class Environment(C.Structure):
        _fields_ = [(name, C.c_char_p) for name in ("os", "release", "architecture", "graphics_adapter")] + [("observed", C.c_uint), ("qualified", C.c_uint), ("simulation", C.c_int)]
    class Result(C.Structure):
        _fields_ = [("status", C.c_int), ("missing", C.c_uint), ("unqualified", C.c_uint)]
    native = Native()
    native.lib.ss_compatibility_check.argtypes = [C.POINTER(Environment), C.c_uint, C.POINTER(Result)]
    native.lib.ss_compatibility_check.restype = C.c_int
    env = Environment(os_name.encode(), release.encode(), architecture.encode(), b"unqualified", 0, 0, 0)
    requirements = {}
    for operation, caps in data["operations"].items():
        result = Result(); mask = sum(1 << CAPABILITIES.index(cap) for cap in caps)
        if native.lib.ss_compatibility_check(C.byref(env), mask, C.byref(result)) != 1:
            raise ValueError("Shared compatibility contract rejected target facts")
        requirements[operation] = {"status": ("unsupported", "untested", "partially-supported", "supported")[result.status], "required": caps, "missing_or_unqualified": caps, "executable": False}
    return {"schema_version": 1, "database_revision": data["revision"], "system": system,
            "candidate_adapters": matches, "operations": requirements,
            "hardware_validated": False, "live_transmit_enabled": False,
            "notice": "Version/architecture select adapter candidates only. Named libraries, Tools and device nodes do not qualify a usable runtime or diagnostic path.",
            "physical_reference": "No physical discovery imported" if not any(v for v in system.values()) else "Untrusted captured metadata; explicit hardware qualification remains required"}
