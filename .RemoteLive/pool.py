"""Serialize reservations across the independent Windows game servers."""
from contextlib import contextmanager
import ctypes
import msvcrt
import time

LIMIT = 4
IDLE_SECONDS = 24 * 60 * 60
MIN_AVAILABLE = 4 * 1024**3
OCCUPIED = {'starting','playing','ready','stopping'}


class MemoryStatus(ctypes.Structure):
    _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong),
                ('total', ctypes.c_ulonglong), ('available', ctypes.c_ulonglong),
                ('remaining', ctypes.c_ulonglong * 5)]


def available_ram():
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return status.available
    return None


class Pool:
    def __init__(self, runtime, caches):
        self.lock = runtime/'sessions.lock'
        self.caches = caches

    @contextmanager
    def locked(self):
        with self.lock.open('a+b') as handle:
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)

    def state(self, name):
        try:
            return (self.caches[name]/'state.txt').read_text()
        except FileNotFoundError:
            return 'offline'

    def write(self, name, state):
        path = self.caches[name]/'state.txt'
        tmp = path.with_suffix('.tmp')
        tmp.write_text(state)
        for attempt in range(10):
            try:
                tmp.replace(path)
                return
            except PermissionError:
                if attempt==9:
                    raise
                time.sleep(.005)

    def change(self, name, state):
        with self.locked():
            if state in ('playing','ready') and self.state(name)=='stopping':
                return False
            self.write(name,state)
            return True

    def stop(self, name):
        self.write(name,'stopping')
        (self.caches[name]/'idle').touch()

    def expire(self, name, idle_seconds):
        if idle_seconds < IDLE_SECONDS:
            return
        with self.locked():
            if self.state(name)=='ready':
                self.stop(name)

    def stop_oldest(self, states):
        # Caller holds the same lock as player connections and slot reservations.
        idle = [key for key, state in states.items() if state == 'ready']
        if idle and 'stopping' not in states.values():
            name = min(idle, key=lambda key: (self.caches[key]/'state.txt').stat().st_mtime_ns)
            self.stop(name)
            return name

    def relieve_pressure(self, available):
        if available is None or available >= MIN_AVAILABLE:
            return
        with self.locked():
            return self.stop_oldest({key:self.state(key) for key in self.caches})

    def reserve(self, name):
        with self.locked():
            states = {key:self.state(key) for key in self.caches}
            if states[name] in OCCUPIED:
                return False
            if sum(s in OCCUPIED for s in states.values()) < LIMIT:
                (self.caches[name]/'idle').unlink(missing_ok=True)
                self.write(name,'starting')
                return True
            # Reserve no new slot until the previous Unity process has really exited.
            if states[name]!='waiting':
                self.write(name,'waiting')
            self.stop_oldest(states)
            return False
