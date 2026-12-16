"""Pure first-sighting admission tests: source history, no chronology gate."""
import unittest
from unittest import mock
import first_seen_admission as admission
import acquisition_dispatch as dispatch
import discovery_index as di

A = "https://www.ss.com/msg/lv/electronics/computers/completing-pc/video/"
T0 = "2026-12-16T12:00:00Z"
T1 = "2026-12-16T13:00:00Z"


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.plan = dispatch.prepare("ss-com")
        self.base = di.initialize()

    def row(self, code, at, price=None):
        mat = dict(title="RTX " + code, category_hint="misc-components")
        if price is not None:
            mat.update(price=price, currency="EUR")
        return dict(url=A + code + ".html", listing_id=None, identity_proof=None,
                    retrieved_utc=at, observed_utc=None,
                    material=mat, evidence="offline-screening-fixture-" + code + "-" + at)

    def parsed(self, rows, promoted=()):
        prom = [di.identity(r["url"])["key"] for r in rows if r["url"].endswith(tuple(x + ".html" for x in promoted))]
        return dict(source="ss-com", enabled=False, ordering_qualified=False,
                    pages=[dict(scope=self.plan["scope"], request_cursor=None,
                                next_cursor=None, status="partial", exhausted=False,
                                proof="offline fixture current head",
                                observations=rows, promoted_keys=prom)])

    def test_initial_all_even_promoted_or_undated(self):
        result = admission.stage(self.base, self.parsed(
            [self.row("abcde", T0, "180"), self.row("abcdf", T0)], ("abcdf",)), T0)
        self.assertEqual(result["screening_count"], 2)
        self.assertEqual(len(result["promoted_screening_keys"]), 1)
        self.assertEqual(result["price_unknown_count"], 1)
        self.assertFalse(result["chronology_required_for_screening"])
        self.assertFalse(result["original_publication_verified"])
        self.assertFalse(result["production_published"])
        self.assertEqual(len(self.base["records"]), 0)
        self.assertEqual(len(result["candidate_index"]["records"]), 2)
        for chk in result["candidate_index"]["scopes"].values():
            self.assertIsNone(chk["last_complete"])

    def test_second_head_reappearance_and_after_anchor_are_not_gated(self):
        start = admission.stage(self.base, self.parsed(
            [self.row("abcde", T0), self.row("abcdf", T0)]), T0)
        later = admission.stage(start["candidate_index"], self.parsed(
            [self.row("abcde", T1), self.row("abcdg", T1)]), T1)
        self.assertEqual(later["screening_count"], 1)
        self.assertEqual(len(later["candidate_index"]["records"]), 3)
        repeated = admission.stage(later["candidate_index"], self.parsed(
            [self.row("abcdf", T1), self.row("abcde", T1), self.row("abcdg", T1)]), T1)
        self.assertEqual(repeated["screening_count"], 0)
        self.assertEqual(len(repeated["candidate_index"]["records"]), 3)

    def test_failure_does_not_change_base_index(self):
        p = self.parsed([self.row("abcde", T0)])
        p["pages"][0]["status"] = "complete"
        with self.assertRaises(ValueError):
            admission.stage(self.base, p, T0)
        self.assertFalse(self.base["records"])

    def test_source_disallowed_before_staging(self):
        p = self.parsed([self.row("abcde", T0)])
        p["source"] = "ebay"
        with self.assertRaises(ValueError):
            admission.stage(self.base, p, T0)

    def test_no_network_and_fixed_price_not_required_for_discovery(self):
        with mock.patch.object(dispatch, "parse", side_effect=AssertionError("unexpected network/parser")):
            out = admission.stage(self.base, self.parsed([self.row("abcde", T0)]), T0)
        self.assertEqual(out["screening_count"], 1)
        self.assertEqual(out["price_unknown_count"], 1)


    def test_ss_head_to_existing_hwindex_filter_and_repeat(self):
        # Synthetic HTML, no network or market claim. Use the actual dispatcher,
        # discovery index and unchanged commercial filter, not a screening mock.
        from test_hwindex import CUT, entry, provider, snapshot
        from test_median_screening import run
        later = "2026-12-14T17:00:00Z"
        valuation = snapshot(provider(entry("gpu-x", "RTX 3090", "Grafikkarten")))

        def card(code, price):
            url = A + code + ".html"
            return (f'<tr><td><a href="{url}"><img/></a></td>'
                    f'<td class="msg2"><div class="d1"><a class="am" href="{url}">'
                    f'RTX 3090</a></div></td><td class="msga2-o pp6">{price}</td></tr>')

        def head(at, *cards):
            body = ("<table>" + "".join(cards) + "</table>").encode()
            return dispatch.parse(self.plan, body, at, "synthetic HTML fixture")

        first = admission.stage(self.base, head(CUT, card("abcde", "900 €")), CUT)
        initial = run(first["candidate_index"], valuation, at=CUT)
        self.assertEqual(first["screening_count"], 1)
        self.assertFalse(initial["hwindex_leads"])

        # First sightings occur AFTER the known identity. One inexpensive ask
        # and one unknown-price observation both reach the existing filters.
        rows = (card("abcde", "900 €"), card("abcdf", "180 €"), card("abcdg", ""))
        second = admission.stage(first["candidate_index"], head(later, *rows), later)
        self.assertEqual(second["screening_count"], 2)
        self.assertEqual(second["price_unknown_count"], 1)
        report = run(second["candidate_index"], valuation, previous=initial, at=later)
        self.assertEqual(report["counts"]["failed"], 0, report)
        cheap, unknown = (di.identity(A + code + ".html")["key"] for code in ("abcdf", "abcdg"))
        self.assertEqual(report["results"][cheap]["detail_screen"]["decision"], "priority")
        self.assertTrue(report["results"][unknown]["detail_screen"]["price_lookup_required"])
        self.assertEqual(len(report["hwindex_leads"]), 1, report)
        self.assertEqual(report["hwindex_leads"][0]["availability"], "needs_live_verification")
        self.assertEqual(report["hwindex_leads"][0]["event"], "newly_seen")
        replay = admission.stage(second["candidate_index"], head(later, *rows), later)
        self.assertEqual(replay["screening_count"], 0)
        self.assertFalse(run(replay["candidate_index"], valuation, previous=report,
                             at=later)["hwindex_leads"])


if __name__ == "__main__":
    unittest.main()
