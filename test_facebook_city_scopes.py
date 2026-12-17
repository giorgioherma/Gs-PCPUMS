import json
from pathlib import Path
import unittest

from acquisition_hourly_scope import marketplace_ids

class FacebookCityScope(unittest.TestCase):
    def test_candidate_config_is_inactive_and_unique(self):
        d = json.loads((Path(__file__).parent / "data/facebook_city_scopes.json").read_text())
        self.assertIn(d["source_id"], marketplace_ids())
        self.assertFalse(d["enabled"])
        self.assertEqual(d["requested_interval_seconds"], 3600)
        pairs = {(r["country"], r["city"]) for r in d["scopes"]}
        self.assertEqual(len(pairs), len(d["scopes"]))
        self.assertEqual(len(pairs), 27)
        self.assertEqual({country for country, _ in pairs}, set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()))
        self.assertIn((d["pilot"]["country"], d["pilot"]["city"]), pairs)
        for row in d["scopes"]:
            self.assertEqual(row["status"], "unqualified")
            self.assertRegex(row["native_location_id"], r"^\d+$")
            self.assertEqual(row["requested_radius_km"],500)
            self.assertIsNone(row["radius_km"])
