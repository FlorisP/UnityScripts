"""Serialize reservations across the independent Windows game servers."""
from contextlib import contextmanager
import msvcrt
import time

LIMIT = 4
OCCUPIED = {'starting','playing','ready','stopping'}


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

    def expire(self, name):
        with self.locked():
            if self.state(name)=='ready':
                self.stop(name)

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
            idle = [key for key,s in states.items() if s=='ready']
            if idle and 'stopping' not in states.values():
                self.stop(min(idle,key=lambda key:(self.caches[key]/'state.txt').stat().st_mtime_ns))
            return False
