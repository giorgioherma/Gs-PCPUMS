import copy
import tempfile
import unittest

import discovery_index as di
import hybrid_storage as hs
from test_median_screening import observation, advance, run, market, CPU, CUT, LATER


class HybridStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = hs.DirectoryObjects(self.temp.name)
        self.v = market(paid=[("si1","SI",100,CPU)])
        self.idx = advance(di.initialize(), *[
            observation(url=f"https://www.bolha.com/cpu/a-oglas-{10000+i}", price=str(60+i))
            for i in range(160)])
        self.report = run(self.idx, self.v)

    def stage(self, idx=None, report=None, previous=None, **kw):
        return hs.stage(idx or self.idx, report or self.report, self.store.put,
                        self.store.get, previous, **kw)

    def test_roundtrip_and_retry(self):
        m, stats = self.stage()
        self.assertEqual(hs.restore(m, self.store.get), (self.idx, self.report))
        self.assertGreater(stats["uploaded"], 0)
        m2, stats2 = self.stage(previous=m, expected_previous_revision=m["revision"])
        self.assertEqual(stats2["uploaded"], 0)
        self.assertEqual(m2["objects"], m["objects"])
        self.assertEqual(hs.restore(m2, self.store.get), (self.idx, self.report))

    def test_incremental_price_change(self):
        m, _ = self.stage()
        changed = advance(self.idx, observation(url="https://www.bolha.com/cpu/a-oglas-10000",
            at=LATER, observed=LATER, price="45"), at=LATER)
        report = run(changed, self.v, self.report, at=LATER)
        m2, stats = self.stage(changed, report, m, expected_previous_revision=m["revision"])
        self.assertGreater(stats["uploaded"], 0)
        self.assertLess(stats["uploaded"], len(m2["objects"]))
        self.assertEqual(hs.restore(m2, self.store.get), (changed, report))
        self.assertEqual(hs.restore(m, self.store.get), (self.idx, self.report))

    def test_stale_and_interrupted_publication(self):
        m, _ = self.stage()
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.stage(previous=m, expected_previous_revision="wrong")
        def bad_put(raw, digest):
            raise OSError("interrupted upload")
        with self.assertRaises(OSError):
            hs.stage(self.idx, self.report, bad_put, self.store.get)
        self.assertEqual(hs.restore(m, self.store.get), (self.idx, self.report))

    def test_corruption(self):
        m, _ = self.stage()
        obj = next(iter(m["objects"].values()))
        (self.store.path / obj["locator"]).write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            hs.restore(m, self.store.get)
        bad = copy.deepcopy(m)
        bad["record_count"] += 1
        with self.assertRaisesRegex(ValueError, "Invalid hybrid manifest"):
            hs.restore(bad, self.store.get)


if __name__ == "__main__":
    unittest.main()
