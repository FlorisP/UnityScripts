"""Exercise the actual cross-process admission code without opening Unity."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import os
import tempfile
import unittest

from pool import Pool, MIN_AVAILABLE, available_ram


class Sessions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.games = {i: base/str(i) for i in range(20)}
        self.pool = Pool(base,self.games)
        for folder in self.games.values():
            folder.mkdir()

    def test_simultaneous_launches(self):
        with ProcessPoolExecutor(max_workers=6) as workers:
            results = list(workers.map(self.pool.reserve,self.games))
        self.assertEqual(sum(results),4)
        self.assertEqual(sum(self.pool.state(i)=='starting' for i in self.games),4)
        self.assertFalse(any(folder.joinpath('idle').exists() for folder in self.games.values()))

    def test_wait_for_oldest_idle_to_exit(self):
        p = self.pool
        for i in range(4):
            self.assertTrue(p.reserve(i))
            p.change(i,'playing')
        self.assertFalse(p.reserve(4))
        self.assertEqual(p.state(4),'waiting')
        p.change(2,'ready')
        p.change(1,'ready')
        # Make session 2 unambiguously older even on a coarse filesystem clock.
        os.utime(self.games[2]/'state.txt',(1000000000,1000000000))
        self.assertFalse(p.reserve(4))
        self.assertEqual(p.state(2),'stopping')
        self.assertTrue((self.games[2]/'idle').exists())
        self.assertFalse(p.change(2,'playing'))
        self.assertFalse(p.reserve(4))
        self.assertEqual(p.state(1),'ready')
        p.change(2,'cold')
        self.assertTrue(p.reserve(4))
        self.assertEqual(p.state(4),'starting')
        self.assertEqual(p.state(0),'playing')

    def test_memory_pressure(self):
        p = self.pool
        self.assertGreater(available_ram(), 0)
        self.assertEqual(MIN_AVAILABLE, 4 * 1024**3)
        for i,state in enumerate(('playing','starting','ready','ready')):
            p.change(i,state)
        os.utime(self.games[3]/'state.txt',(1000000000,1000000000))
        for available in (None, MIN_AVAILABLE, MIN_AVAILABLE+1):
            self.assertIsNone(p.relieve_pressure(available))
        self.assertEqual(p.relieve_pressure(MIN_AVAILABLE-1),3)
        self.assertTrue((self.games[3]/'idle').exists())
        self.assertIsNone(p.relieve_pressure(0))
        p.change(3,'cold')
        self.assertIsNone(p.relieve_pressure(MIN_AVAILABLE))
        self.assertEqual(p.relieve_pressure(0),2)
        p.change(2,'cold')
        self.assertIsNone(p.relieve_pressure(0))
        self.assertEqual(p.state(0),'playing')
        self.assertEqual(p.state(1),'starting')

    def test_reconnect_and_timeout(self):
        p = self.pool
        self.assertTrue(p.reserve(0))
        p.change(0,'ready')
        p.change(0,'playing')
        p.expire(0,86400)
        self.assertEqual(p.state(0),'playing')
        p.change(0,'ready')
        p.expire(0,86399)
        self.assertEqual(p.state(0),'ready')
        p.expire(0,86400)
        self.assertEqual(p.state(0),'stopping')
        p.change(0,'cold')
        self.assertTrue(p.reserve(0))
        self.assertFalse((self.games[0]/'idle').exists())

if __name__ == '__main__':
    unittest.main()
