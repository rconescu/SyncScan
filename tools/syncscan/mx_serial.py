"""Virtual PTY adapter qualification using the production original-MX C engine.

This module cannot open a device, pair Bluetooth, select arbitrary commands or
connect to a physical serial adapter. A future qualified platform provider must
be independently admitted; this fixture is not that provider.
"""
import ctypes
import os
import re
import selectors
import termios
import time
import tty

HARDWARE, FIRMWARE, ELM_VERSION = 1, 2, 3
ECHO_OFF, LINEFEEDS_OFF, SPACES_ON, HEADERS_OFF, BOUND_TIMEOUT = range(4, 9)
HS11, HS29, MS11, MS29, REPORT_NETWORK, READ_PID, READ_VIN = range(9, 16)


class AdapterError(ValueError):
    def __init__(self, status):
        self.status = status
        message = {-1: 'invalid request', -2: 'bounded scheduling limit', -3: 'response timeout; reconnect required',
                   -4: 'virtual adapter disconnected', -5: 'no diagnostic data', -6: 'unsupported adapter or command',
                   -7: 'bounded adapter buffer exhausted', -8: 'bus error; reconnect required',
                   -9: 'adapter initialization or prompt incomplete', -10: 'malformed adapter response'}.get(status, 'adapter contract failure')
        super().__init__(message)


class Result(ctypes.Structure):
    _fields_ = [('status', ctypes.c_int), ('command', ctypes.c_int), ('payload', ctypes.c_uint8 * 256),
                ('payload_size', ctypes.c_size_t), ('hardware', ctypes.c_char * 64),
                ('firmware', ctypes.c_char * 64), ('reported_network', ctypes.c_uint)]


def bind(library):
    library.ss_mx_state_size.restype = ctypes.c_size_t
    library.ss_mx_connect.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint64]
    library.ss_mx_disconnect.argtypes = [ctypes.c_void_p]
    library.ss_mx_begin.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8, ctypes.c_uint64,
                                  ctypes.c_uint, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    library.ss_mx_feed.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint64]
    library.ss_mx_tick.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
    library.ss_mx_observed_preset.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    library.ss_mx_result_copy.argtypes = [ctypes.c_void_p, ctypes.POINTER(Result)]
    return library


class VirtualMXSession:
    """Bounded virtual serial fixture; accepts an already-owned PTY slave only."""
    def __init__(self, fd, library=None):
        name = os.ttyname(fd)
        if not (re.fullmatch(r'/dev/pts/[0-9]+', name) or re.fullmatch(r'/dev/ttys[0-9A-Za-z]+', name)):
            raise ValueError('Only an owned pseudo-terminal can enter virtual adapter qualification')
        if library is None:
            from .native import Native
            library = Native().lib
        self.library = bind(library)
        size = self.library.ss_mx_state_size()
        if not 1024 <= size <= 32768:
            raise ValueError('Unexpected production adapter state budget')
        self.state = ctypes.create_string_buffer(size)
        self.fd = os.dup(fd)
        self.saved = termios.tcgetattr(self.fd)
        self.was_blocking = os.get_blocking(self.fd)
        tty.setraw(self.fd)
        os.set_blocking(self.fd, False)
        self.next_command = 0.0
        self.last_pid = {}
        self.closed = False
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.fd, selectors.EVENT_READ)
        self.library.ss_mx_connect(self.state, 1, self.milliseconds())

    @staticmethod
    def milliseconds():
        return time.monotonic_ns() // 1000000

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.library.ss_mx_disconnect(self.state)
        self.selector.close()
        try:
            termios.tcsetattr(self.fd, termios.TCSANOW, self.saved)
            os.set_blocking(self.fd, self.was_blocking)
        except (OSError, termios.error):
            pass
        os.close(self.fd)

    def _read(self, timeout_ms):
        end = time.monotonic() + timeout_ms / 1000
        while True:
            remaining = end - time.monotonic()
            if remaining <= 0:
                self.library.ss_mx_disconnect(self.state)
                raise AdapterError(-3)
            if not self.selector.select(remaining):
                continue
            try:
                raw = os.read(self.fd, 512)
            except BlockingIOError:
                continue
            except OSError:
                raw = b''
            if not raw:
                self.library.ss_mx_disconnect(self.state)
                raise AdapterError(-4)
            status = self.library.ss_mx_feed(self.state, raw, len(raw), self.milliseconds())
            if status < 0:
                raise AdapterError(status)
            if status == 1:
                result = Result()
                self.library.ss_mx_result_copy(self.state, ctypes.byref(result))
                return {'status': status, 'payload': bytes(result.payload[:result.payload_size]),
                        'hardware': bytes(result.hardware).decode('ascii'),
                        'firmware': bytes(result.firmware).decode('ascii'),
                        'reported_network': result.reported_network,
                        'physical_connected': False, 'bluetooth_connected': False}

    def await_prompt(self, timeout_ms=1000):
        if self.closed or type(timeout_ms) is not int or not 50 <= timeout_ms <= 5000:
            raise ValueError('Invalid virtual prompt wait')
        return self._read(timeout_ms)

    def transact(self, command, pid=0, timeout_ms=1000):
        if self.closed or type(command) is not int or type(pid) is not int or not 0 <= pid <= 255 or type(timeout_ms) is not int or not 50 <= timeout_ms <= 5000:
            raise ValueError('Invalid bounded virtual adapter transaction')
        ready = self.next_command
        if command in (READ_PID, READ_VIN):
            ready = max(ready, self.last_pid.get(pid if command == READ_PID else 2, 0) + .5)
        delay = ready - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        output = ctypes.create_string_buffer(32); written = ctypes.c_size_t()
        now = self.milliseconds()
        result = self.library.ss_mx_begin(self.state, command, pid, now, timeout_ms, output, len(output), ctypes.byref(written))
        if result < 0:
            raise AdapterError(result)
        raw = output.raw[:written.value]
        # Never allow an empty CR repeat, even if a future FFI changes unexpectedly.
        if not 2 <= len(raw) <= 24 or raw[-1:] != b'\r' or b'\r' in raw[:-1] or b'\n' in raw:
            self.library.ss_mx_disconnect(self.state)
            raise ValueError('Unexpected production command frame')
        self.next_command = time.monotonic() + .201
        if command in (READ_PID, READ_VIN):
            self.last_pid[pid if command == READ_PID else 2] = time.monotonic()
        # Only one bounded short write to a PTY, never a physical adapter.
        try:
            count = os.write(self.fd, raw)
        except OSError:
            count = 0
        if count != len(raw):
            self.library.ss_mx_disconnect(self.state)
            raise AdapterError(-4)
        return self._read(timeout_ms)

    def initialize(self):
        """Original identity + nonpersistent formatting; no bus open or reset."""
        identity = self.transact(HARDWARE)
        firmware = self.transact(FIRMWARE)
        for command in (ECHO_OFF, LINEFEEDS_OFF, SPACES_ON, HEADERS_OFF, BOUND_TIMEOUT):
            self.transact(command)
        return {**identity, 'firmware': firmware['firmware'], 'physical_connected': False,
                'bluetooth_connected': False, 'qualification': 'actual virtual PTY bytes; original-MX contract only'}

    def select_network(self, network):
        if network not in ('hs-11', 'hs-29', 'ms-11', 'ms-29'):
            raise ValueError('Only fixed reviewed CAN preset contracts are available')
        self.transact({'hs-11': HS11, 'hs-29': HS29, 'ms-11': MS11, 'ms-29': MS29}[network])
        return self.transact(REPORT_NETWORK)

    def capabilities(self):
        return {'kind': 'original-MX-virtual-serial-contract',
                'observed_presets': [p for p in (33, 34, 53, 54) if self.library.ss_mx_observed_preset(self.state, p)],
                'physical_connected': False, 'bluetooth_connected': False,
                'arbitrary_commands': False, 'firmware_programming': False}
