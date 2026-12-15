"""Offline synthetic contracts; no source access."""
import json
import unittest
from acquisition.bolha_detail import normalize, extract_saved, listing_identity


class MinimalDetailTests(unittest.TestCase):
    def test_factual_sidecar_drops_raw_text_and_payment_inference(self):
        fields = {"title": "RTX 4090", "description": "Ryzen 7 7800X3D; RAM 32 GB DDR5; contact seller@example.invalid",
                  "price": "1.200,00 €", "condition": "Rabljeno", "status": "Prodano"}
        sidecar = normalize("https://www.bolha.com/example/synthetic-oglas-123?tracking=1",
                            fields, "2026-12-15T10:00:00Z", "a" * 64,
                            {"condition_labels": {"rabljeno": "used"},
                             "status_labels": {"prodano": "sold"}})
        self.assertEqual(sidecar["listing_id"], "123")
        self.assertEqual(sidecar["asking_price"], "1200.00")
        self.assertEqual(sidecar["status"], "sold")
        self.assertEqual(sidecar["condition"], "used")
        self.assertIsNone(sidecar["confirmed_payment"])
        self.assertEqual(sidecar["inclusion"], "unknown")
        self.assertTrue(sidecar["requires_review"])
        self.assertFalse(sidecar["valuation_authorized"])
        self.assertTrue(sidecar["model_claims"])
        self.assertTrue(sidecar["specification_claims"])
        serialized = json.dumps(sidecar)
        for value in ("seller@example.invalid", "contact seller", '"raw"', '"description"', "tracking=1"):
            self.assertNotIn(value, serialized)

    def test_unknowns_and_unreviewed_selectors(self):
        with self.assertRaisesRegex(ValueError, "independently reviewed"):
            extract_saved(b"<html/>", "https://www.bolha.com/a-oglas-123",
                          "2026-12-15T10:00:00Z", {"enabled": False})
        with self.assertRaises(ValueError):
            listing_identity("https://unrelated.invalid/a-oglas-123")
        row = normalize("https://www.bolha.com/a-oglas-123",
                        {"title": "Generic PC", "price": "Po dogovoru", "status": "unknown"},
                        "2026-12-15T10:00:00Z", "a" * 64, {})
        self.assertIsNone(row["asking_price"])
        self.assertIsNone(row["status"])
