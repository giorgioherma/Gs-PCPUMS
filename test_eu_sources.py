import json
import unittest
from discovery import review
from eu_sources import load, profile, plan, keyword_hits

class EuropeanSources(unittest.TestCase):
    def test_complete_plan_no_excluded_marketplace(self):
        index,_=load()
        self.assertEqual(len(index),91)
        self.assertEqual(sum(bool(x["keyword_groups"]) for x in index.values()),90)
        p=plan()
        self.assertEqual({r["source_id"] for r in p},set(index))
        self.assertTrue(all(r["coverage_in_scope"] and r["collector_config"]["start_from_head"] for r in p))
        self.assertTrue(all(not r["enabled"] and not r["collector_config"]["qualified"] for r in p))
        self.assertEqual(profile("www.olx.pl")["source_id"],"olx-pl")
        self.assertEqual(profile("bolha")["source_id"],"bolha")
        self.assertIsNone(profile("unknown.example"))
        self.assertTrue(profile("car-gr")["method_hold"])
        self.assertTrue(profile("car-gr")["search_references"])

    def test_source_words_are_hints_not_confirmed_identity(self):
        row=dict(listing=json.dumps(["www.olx.pl","id","fixture"]),observed_utc="2026-12-15T20:00:00Z",
                 title="Karta graficzna RTX 4070, uszkodzony")
        result=review(row)
        self.assertTrue(any(x["hint_type"]=="gpu" for x in result["localized_hints"] if "hint_type" in x))
        self.assertTrue(any(h["type"]=="faulty" for h in result["condition_hints"]))
        self.assertFalse(result["recognition"]["valuation_authorized"])
        self.assertTrue(result["requires_review"])
        self.assertTrue(any(x.get("hint_type")=="used_claimed" for x in keyword_hits("bazos-cz","použité")))
        self.assertTrue(any(x.get("hint_type")=="desktop" for x in keyword_hits("tori","pöytäkone")))
        self.assertFalse(keyword_hits("facebook-marketplace","graphics card"))
        self.assertFalse(keyword_hits("unknown.example","graphics card"))
        self.assertFalse(any(x.get("hint_type")=="gpu" for x in keyword_hits("bolha","agrafična kartica")))
        self.assertFalse(any(x.get("hint_group")=="condition" for x in keyword_hits("markt-de","VB")))
