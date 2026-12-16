"""Frozen country-work-package allocation checks; no network."""
import json
import unittest
from pathlib import Path

DATA=Path(__file__).with_name("data")

class CountryWorkPackages(unittest.TestCase):
    def test_exact_roster_partition(self):
        manifest=json.loads((DATA/"eu_country_work_packages.json").read_text(encoding="utf-8"))
        roster=json.loads((DATA/"eu_source_roster.json").read_text(encoding="utf-8"))["sources"]
        cfg=json.loads((DATA/"eu_source_config.json").read_text(encoding="utf-8"))["sources"]
        expected={x["id"]:x for x in roster}
        config={x["source_id"]:x for x in cfg}
        rows=[s for g in manifest["groups"] for s in g["sources"]]
        self.assertEqual(len(rows),91)
        self.assertEqual(set(x["id"] for x in rows),set(expected))
        self.assertEqual(sum(x["state"]=="live_tested_partial" for x in rows),21)
        self.assertFalse(manifest["production_enabled"])
        for g in manifest["groups"]:
            self.assertTrue(all(x["country"] in g["countries"] and x["country"]==expected[x["id"]]["country"] for x in g["sources"]))
            self.assertTrue(set(g["priority"]) <= {x["id"] for x in g["sources"] if x["state"]=="pending_implementation"})
        for x in rows:
            if config[x["id"]]["method_hold"]:self.assertEqual(x["state"],"method_hold")
        workers=[g for g in manifest["groups"] if g["id"]!="A1"]
        self.assertEqual(len({g["branch"] for g in workers}),len(workers))
        self.assertEqual(len({g["private_branch"] for g in workers}),len(workers))
        self.assertTrue(all(g["branch"].startswith("dev/eu-country-") and g["private_branch"].startswith("dev/eu-country-") for g in workers))
