"""Ledger publication gates; synthetic fixtures, no market claims."""
import copy
import tempfile
import unittest
from pathlib import Path

from market_ledger import price_series, source_hashes, stage, verify_bundle
from scanners import digest
from test_scanners import event, publish, selection
from test_sold_prices import marker


A, B = "a"*40, "b"*40
HASH = {"listings/evidence.jsonl": "1"*64}


def snapshot(*items):
    return publish([marker(item, price="300") for item in items],
                   [selection(item, "sale_research") for item in items])


class MarketLedger(unittest.TestCase):
    def test_exact_view_preserves_paid_proxy_and_country(self):
        v = publish([marker("proxy", price="300"), event("paid", "HR", "verified_sale", price="200"),
                     event("ask", "DE", price="400")],
                    [selection("proxy", "sale_research"), selection("paid", "sale_research"), selection("ask")])
        b = stage(v, A, B, HASH)
        self.assertEqual(verify_bundle(b)["snapshot_revision"], v["revision"])
        self.assertEqual(len(price_series(v)), 4)
        self.assertIn("€300 (n=1; single observation)", b["report"])
        self.assertIn("€200 (n=1; single observation)", b["report"])
        self.assertIn("€400 (n=1; single observation)", b["report"])
        self.assertEqual(b["snapshot"], v)
        self.assertEqual(b, stage(v, A, B, HASH))

    def test_exact_retry_retains_manifest_revision(self):
        v = snapshot("a")
        b = stage(v, A, B, HASH)
        result = stage(v, A, B, HASH, b, b["manifest"]["revision"])
        self.assertEqual(result, b)
        self.assertIsNot(result, b)

    def test_empty_stale_and_regression_leave_previous_intact(self):
        b = stage(snapshot("a", "b"), A, B, HASH)
        before = copy.deepcopy(b)
        for args in [(snapshot(), None, None), (snapshot("a"), b, None),
                     (snapshot("a"), b, b["manifest"]["revision"])]:
            v, previous, lease = args
            with self.assertRaises(ValueError):
                stage(v, A, B, HASH, previous, lease)
        self.assertEqual(b, before)

    def test_reviewed_correction_and_loss(self):
        b = stage(snapshot("a", "b"), A, B, HASH)
        v = snapshot("a")
        lease = b["manifest"]["revision"]
        losses = {k: "reviewed removal after conflict" for k in price_series(b["snapshot"])}
        for proof in (None, "unknown"):
            with self.assertRaises(ValueError):
                stage(v, A, B, HASH, b, lease, losses, proof)
        with self.assertRaises(ValueError):
            stage(v, A, B, HASH, b, lease, {}, "reviewed correction")
        next_b = stage(v, A, B, HASH, b, lease, losses, "reviewed correction")
        self.assertEqual(next_b["manifest"]["previous_revision"], lease)
        verify_bundle(next_b)

    def test_backward_cutoff_rejected_even_with_proof(self):
        from scanners import market
        old = stage(snapshot("a"), A, B, HASH)
        v = market(dict(cutoff="2026-12-10T16:00Z", start="2026-12-01",
            archive_revision="fixture", coverage=[], observations=[marker("a", price="300")],
            selections=[selection("a", "sale_research")]))
        with self.assertRaisesRegex(ValueError, "cutoff regressed"):
            stage(v, A, B, HASH, old, old["manifest"]["revision"], correction_proof="fixture")

    def test_corruption_and_resealed_report_rejected(self):
        good = stage(snapshot("a"), A, B, HASH)
        for part in ("report", "manifest", "snapshot"):
            b = copy.deepcopy(good)
            if part == "report":
                b["report"] += "Invented price"
            elif part == "manifest":
                b["manifest"]["snapshot_revision"] = "0"*64
            else:
                b["snapshot"]["approximate_sales"]["references"][0]["weighted_median_eur"] = "9999"
                b["snapshot"]["revision"] = digest({k:v for k,v in b["snapshot"].items() if k!="revision"})
            with self.assertRaises(ValueError):
                verify_bundle(b)

    def test_source_hash_readback_and_path_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"evidence.json").write_text("exact evidence", encoding="utf-8")
            hashes = source_hashes(root, ["evidence.json"])
            b = stage(snapshot("a"), A, B, hashes)
            verify_bundle(b, root)
            (root/"evidence.json").write_text("changed evidence", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                verify_bundle(b, root)
            for paths in (["../escape"], ["/escape"], ["evidence.json", "evidence.json"], []):
                with self.assertRaises(ValueError):
                    source_hashes(root, paths)
