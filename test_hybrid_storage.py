import copy
import tempfile
import unittest

import discovery_index as di
import discovery_bridge as bridge
from unittest.mock import patch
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

    def test_compact_deferred_cache_reopens(self):
        def scan(idx, v, prev=None, at=CUT, compact=True, reviews=None):
            return bridge.run(idx, v, dict(cutoff=at, valuation_revision=v["revision"],
                reviews=reviews or {}, compact_deferred_cache=compact), prev)
        idx = advance(di.initialize(), observation(observed=CUT))
        first = scan(idx, self.v)
        key = next(iter(idx["records"]))
        row = first["results"][key]
        self.assertTrue(row["compact_deferred"])
        self.assertNotIn("recognition", row)
        self.assertEqual(row["detail_screen"], run(idx, self.v)["results"][key]["detail_screen"])
        self.assertFalse(first["acknowledgements"])
        with patch("discovery_bridge.recognize", wraps=bridge.recognize) as recognition:
            repeat = scan(idx, self.v, first)
            self.assertEqual(recognition.call_count, 0)
            self.assertEqual(repeat["counts"]["work_reused"], 1)
            changed = advance(idx, observation(at=LATER, observed=LATER, price="45"), at=LATER)
            reopened = scan(changed, self.v, repeat, at=LATER)
            self.assertEqual(reopened["detail_queue"], [key])
            self.assertIn("recognition", reopened["results"][key])
            v2 = market(paid=[("de","DE",350,CPU)])
            updated = scan(idx, v2, repeat, at=LATER)
            self.assertEqual(updated["detail_queue"], [key])
            full = scan(idx, self.v, repeat, compact=False)
            self.assertIn("recognition", full["results"][key])
            self.assertEqual(recognition.call_count, 3)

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
