import unittest
import acquisition_hourly_scope as s
from eu_sources import load

class HourlyScope(unittest.TestCase):
    def test_partition(self):
        target = set(s.marketplace_ids())
        self.assertFalse(target & (s.FORUM_ONLY | s.OWNER_DEFERRED))
        self.assertEqual(target | s.FORUM_ONLY | s.OWNER_DEFERRED, set(load()[0]))
        self.assertEqual(s.POLL_INTERVAL_SECONDS, 3600)
    def test_dedicated_marketplaces_preserved(self):
        for key in ("insomnia", "tweakers", "bolha", "bakeca", "vatera", "salomon"):
            self.assertEqual(s.scope(key), "hourly_first_sighting_only")
            self.assertIn(key, s.marketplace_ids())
        self.assertEqual(s.scope("zwame"), "forum_skipped")
        self.assertEqual(s.scope("rakuten-fr"), "owner_deferred")
        self.assertEqual(s.scope("zoll-auktion"), "owner_deferred")
        self.assertNotIn("zoll-auktion", s.marketplace_ids())
        with self.assertRaises(ValueError):
            s.scope("unknown")
if __name__ == "__main__":
    unittest.main()
