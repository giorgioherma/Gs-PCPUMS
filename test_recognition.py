import unittest

from recognition import recognize_fields, load_catalog
from discovery import review


def identify(text, field="description"):
    return recognize_fields([(field,text)])


class Recognition(unittest.TestCase):
    def test_seed_and_no_price_values(self):
        c = load_catalog()
        self.assertGreaterEqual(len(c["records"]), 100)
        self.assertTrue(all(r["source"].startswith("https://") for r in c["records"].values()))
        self.assertTrue(all(not any("price" in k for k in r) for r in c["records"].values()))

    def test_cpu_pilot_failures(self):
        cases = {"Ryzen 5 5600":"Ryzen 5 5600", "R5 7500F":"Ryzen 5 7500F",
                 "Core Ultra 7 265K":"Core Ultra 7 265K", "i5-13400F":"Core i5 13400F",
                 "Ryzen 7 5800 X3D":"Ryzen 7 5800X3D",
                 "i5 13600KF":"Core i5 13600KF"}
        for raw, model in cases.items():
            with self.subTest(raw=raw):
                r=identify(raw)["model_claims"]
                self.assertEqual(len(r),1)
                self.assertEqual(r[0]["model_candidate"],model)
                self.assertTrue(r[0]["manual_review"])

    def test_compressed_gpu_suffixes(self):
        for raw, expected, vram in (
                ("RTX2060Super8g","RTX 2060 SUPER",8),
                ("RTX 4070 Ti Super","RTX 4070 TI SUPER",None),
                ("RX9070XT 16GB","RX 9070 XT",16),
                ("GTX1080Ti","GTX 1080 TI",None)):
            with self.subTest(raw=raw):
                c=identify(raw)["model_claims"][0]
                self.assertEqual(c["model_candidate"],expected)
                self.assertEqual(c["vram_claim_gb"],vram)

    def test_memory_variants_and_ram_not_vram(self):
        for raw in ("RTX 4060 Ti","RTX 3060","RTX 3080","RTX 5060 Ti"):
            self.assertEqual(identify(raw)["model_claims"][0]["status"],"ambiguous_vram")
        c=identify("RTX 4060Ti 16GB")["model_claims"][0]
        self.assertEqual(c["vram_claim_gb"],16)
        self.assertEqual(c["status"],"catalog_candidate")
        c=identify("RTX 4060Ti 32GB RAM")["model_claims"][0]
        self.assertIsNone(c["vram_claim_gb"])
        self.assertEqual(c["status"],"ambiguous_vram")
        c=identify("RTX 3070 12GB")["model_claims"][0]
        self.assertEqual(c["status"],"vram_conflict")

    def test_unknown_suffix_and_grade_never_promoted(self):
        for raw in ("RTX 4070TiS","RTX 4070 TIS","Ryzen 7 5600","Ryzen 5 5600ZZ",
                    "RTX 9999","Core i5 13400H"):
            with self.subTest(raw=raw):
                c=identify(raw)["model_claims"]
                self.assertTrue(c)
                self.assertTrue(all(x["model_candidate"] is None for x in c))

    def test_shorthand_and_bare_alias(self):
        c=identify("RTX 4070 S")["model_claims"][0]
        self.assertEqual(c["status"],"alias_context_review")
        self.assertEqual(c["candidates"][0]["model"],"RTX 4070 SUPER")
        self.assertEqual(identify("5800X3D")["model_claims"][0]["status"],"alias_context_review")
        self.assertFalse(identify("DDR5 5600MHz")["model_claims"])
        self.assertFalse(identify("7600 EUR")["model_claims"])

    def test_conflicting_sources_and_mobile(self):
        r=recognize_fields([("title","RTX 3060 Ti"),("specs","GTX 1660 Super")])
        self.assertTrue(any(x["reason"]=="multiple_model_claims" for x in r["warnings"]))
        r=identify("Laptop RTX 4090")
        self.assertEqual(r["model_claims"][0]["status"],"mobile_context_review")
        self.assertIsNone(r["model_claims"][0]["model_candidate"])
        r=recognize_fields([("title","RTX 4060Ti 8GB"),("specs","RTX 4060Ti 16GB")])
        self.assertTrue(any(x["reason"]=="multiple_vram_claims" for x in r["warnings"]))

    def test_ram_separate_and_quantities(self):
        for raw, generation, capacity, count in (
                ("2x16GB DDR4 3600MHz","DDR4",32,2),
                ("DDR5 32GB","DDR5",32,None),
                ("RAM: 32GB DDR5","DDR5",32,None),
                ("64GB RAM",None,64,None)):
            with self.subTest(raw=raw):
                r=[x for x in identify(raw)["specification_claims"] if x["kind"]=="ram"]
                self.assertEqual(len(r),1)
                self.assertEqual((r[0]["generation"],r[0]["capacity_gb"],r[0]["module_count"]),(generation,capacity,count))
        self.assertFalse(identify("RTX 4060 Ti 16GB GDDR6; SSD 512GB")["specification_claims"])

    def test_psu_wattage_is_not_tdp(self):
        r=identify("PSU: 750W; CPU TDP 125W; 650W napajalnik")["specification_claims"]
        self.assertEqual([(x["kind"],x["wattage"]) for x in r],[("psu",750),("unbound_wattage",125),("psu",650)])

    def test_existing_discovery_photo_evidence_and_no_promotion(self):
        row=dict(listing="fixture",observed_utc="2026-12-14T12:00Z",title="Gaming PC",
                 description="optional RTX 4090; RAM 32GB DDR4", images=[
                     dict(number=1,state="read",kind="box",region="label",reading="RTX 4060 Ti 16GB"),
                     dict(number=2,state="blocked",reading="RTX 5090")])
        r=review(row)["recognition"]
        self.assertFalse(r["valuation_authorized"])
        self.assertTrue(any(c["field"]=="photo 1 box label" for c in r["model_claims"]))
        self.assertFalse(any(c["field"].startswith("photo 2") for c in r["model_claims"]))
        self.assertTrue(all(c["inclusion"]=="unknown" for c in r["model_claims"]))
        self.assertTrue(any(c["context_warning"] for c in r["model_claims"]))
        self.assertTrue(all(c["condition"]=="unknown" for c in r["model_claims"]))

    def test_pilot_board_label_and_kit_total(self):
        c=identify("RTX 4060 Ti Windforce OC 16GB")["model_claims"][0]
        self.assertEqual((c["status"],c["vram_claim_gb"]),("catalog_candidate",16))
        c=identify("RTX 4060 Ti Gaming X 32GB RAM")["model_claims"][0]
        self.assertEqual((c["status"],c["vram_claim_gb"]),("ambiguous_vram",None))
        for raw in ("32GB (2x16) DDR4","32GB (2x16GB) DDR4","DDR4 RAM 32GB"):
            s=[s for s in identify(raw)["specification_claims"] if s["kind"]=="ram"]
            self.assertEqual(len(s),1)
            self.assertEqual((s[0]["capacity_gb"],s[0]["generation"]),(32,"DDR4"))
        r=identify("32GB (2x8GB) DDR5")
        self.assertIsNone(r["specification_claims"][0]["capacity_gb"])
        self.assertTrue(any(w["reason"]=="kit_quantity_conflict" for w in r["warnings"]))

    def test_mobile_context_across_fields(self):
        r=recognize_fields([("title","Gaming laptop"),("description","RTX 4090")])
        self.assertEqual(r["model_claims"][0]["status"],"mobile_context_review")
        self.assertIsNone(r["model_claims"][0]["model_candidate"])
