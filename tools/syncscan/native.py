"""Host bridge to the same portable C protocol and safety engine."""
import ctypes as C
import sys
from .package import ROOT


class Native:
    def __init__(self):
        path = ROOT / "build" / ("libsyncscan.dylib" if sys.platform == "darwin" else "libsyncscan.so")
        if not path.is_file():
            raise ValueError("Build the C core first: cmake -S . -B build && cmake --build build")
        self.lib = C.CDLL(str(path))
        self.lib.ss_pid_decode.argtypes = [C.POINTER(C.c_ubyte), C.c_size_t, C.POINTER(C.c_double)]
        self.lib.ss_pid_decode.restype = C.c_int
        self.lib.ss_safety_check.argtypes = [C.c_int] * 5 + [C.c_double] + [C.c_int] * 4
        self.lib.ss_safety_check.restype = C.c_int
        self.lib.ss_guard_message.argtypes = [C.c_int]
        self.lib.ss_guard_message.restype = C.c_char_p

    def decode(self, payload):
        raw = bytes(payload)
        value = C.c_double()
        if self.lib.ss_pid_decode((C.c_ubyte * len(raw)).from_buffer_copy(raw), len(raw), C.byref(value)) != 1:
            raise ValueError("Malformed or unsupported PID response")
        return value.value

    def guard(self, *, connected, operation=1, authorized=False, identity=True,
              firmware=True, voltage=13.8, stationary=True, ignition=True, backup=False, stable=True):
        code = self.lib.ss_safety_check(1 if connected else 0, operation, authorized, identity,
            firmware, voltage, stationary, ignition, backup, stable)
        return code, self.lib.ss_guard_message(code).decode()
