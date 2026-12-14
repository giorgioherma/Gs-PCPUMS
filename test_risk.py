import unittest

from risk import assess, band, RULES, PAYMENT, CHECKS


class Risk(unittest.TestCase):
    def run_case(self, **fields):
        return assess(dict(listing="fixture", **fields))

    def test_empty_never_cleared(self):
        r = self.run_case()
        self.assertEqual(r["listing_risk"]["assessment"], "insufficient coverage")
        self.assertEqual(r["unassessed_routes"], ["pickup", "shipping"])
        self.assertFalse(r["routes"])

    def test_payment_is_independent_of_band_and_pickup(self):
        r = self.run_case(checked=list(CHECKS), routes={
            "pickup": {"terms_checked": True},
            "shipping": {"terms_checked": True, "flags": {"unprotected_advance": "terms"}}})
        self.assertEqual(r["routes"]["shipping"]["points"], 30)
        self.assertTrue(r["routes"]["shipping"]["payment_warning"])
        self.assertEqual(r["routes"]["pickup"]["points"], 0)
        self.assertFalse(r["routes"]["pickup"]["payment_warning"])

    def test_same_family_and_replay(self):
        flags = {"stock_only":"a", "unrelated_photo_reuse":"b", "copied_description":"c",
                 "low_price":"d", "extreme_price":"e", "cheap_inventory":"f"}
        r = self.run_case(flags=flags)
        self.assertEqual(r["listing_risk"]["points"], 55)
        self.assertEqual(r, self.run_case(flags=flags))
        self.assertEqual(len(r["flags"]), 6)

    def test_payment_and_missing_terms(self):
        r = self.run_case(checked=list(CHECKS), routes={"shipping":{}})
        self.assertEqual(r["routes"]["shipping"]["assessment"], "insufficient coverage")
        r = self.run_case(routes={"shipping":{"flags":dict.fromkeys(PAYMENT,"terms")}})
        self.assertEqual(r["routes"]["shipping"]["points"], 40)

    def test_cap_and_bands(self):
        self.assertEqual(self.run_case(flags=dict.fromkeys(RULES,"fixture"))["listing_risk"]["points"], 100)
        self.assertEqual([band(n) for n in (19,20,40,60,80,100)],
                         ["low","moderate","elevated","high","critical","critical"])

    def test_bad_evidence(self):
        for flags in ({"new_account":""}, {"no_reviews":"x"}, {"unprotected_advance":"x"}):
            with self.assertRaises(ValueError):
                self.run_case(flags=flags)
