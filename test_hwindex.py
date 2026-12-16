"""Synthetic fixtures only: provider aggregates are not individual sale evidence."""
import copy
import json
import unittest
from decimal import Decimal
from hwindex import normalize, validate, signal, PRICE_FIELDS, COUNT_FIELDS, LABEL
from scanners import digest, verify
from test_median_screening import market, observation, advance, run, detail
import discovery_index as di

CUT = "2026-12-14T16:00:00Z"


def entry(id, name, category, median="300", low="200", high="350"):
    r = dict.fromkeys(PRICE_FIELDS)
    r.update(dict.fromkeys(COUNT_FIELDS, 0))
    r.update(produkt_id=id, produkt=name, kategorie=category, datenqualitaet="fixture",
             seite="https://hwindex.de/produkte/"+id+".html", trend_7_zu_30_prozent=None,
             median_30_tage=median, p25_30_tage=low, p75_30_tage=high,
             verkaeufe_30_tage=10 if median else 0, median_gesamt="320", verkaeufe_gesamt=20)
    return r


def provider(*rows, targets=None):
    raw = json.dumps(dict(quelle=LABEL, stand="2026-12-14", hinweis="synthetic fixture",
                          produkte=rows)).encode()
    return normalize(raw,CUT,targets)


def snapshot(p):
    v = market()
    body = {k:x for k,x in v.items() if k!="revision"}
    body["hwindex"] = p
    v = dict(body, revision=digest(body))
    verify(v)
    return v


class HWIndexTests(unittest.TestCase):
    def test_normalize_deterministic_and_fail_closed(self):
        r = entry("cpu-x","Ryzen 5 5600X","Prozessoren")
        p = provider(r)
        self.assertEqual(p, provider(r))
        self.assertEqual(p["rows"][0]["median_30_tage"],"300")
        with self.assertRaises(ValueError):
            provider(r,r)
        with self.assertRaises(ValueError):
            validate(p,"2026-12-14T15:00:00Z")
        bad = copy.deepcopy(p); bad["rows"][0]["p25_30_tage"]="500"
        with self.assertRaises(ValueError):
            validate(bad,CUT)

    def test_separate_price_and_acquisition_signals(self):
        r = entry("cpu-x","Ryzen 5 5600X","Prozessoren")
        p = provider(r,targets={"cpu-x":{"eur":"180","basis":"owner","evidence":"fixture"}})
        s = signal(p,p["rows"][0],Decimal(180),CUT)
        self.assertTrue(s["target_hit"])
        self.assertFalse(s["fast_sale_time_verified"])
        self.assertEqual(s["median_eur"],"300")
        self.assertEqual(s["target"]["eur"],"180")
        self.assertFalse(signal(p,p["rows"][0],Decimal(181),CUT)["target_hit"])
        self.assertTrue(signal(p,p["rows"][0],Decimal(181),CUT)["discovery_hit"])
        self.assertTrue(signal(p,p["rows"][0],Decimal(200),CUT)["discovery_hit"])
        self.assertFalse(signal(p,p["rows"][0],Decimal("200.01"),CUT)["discovery_hit"])
        historical = provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren",None,None,None))
        s = signal(historical,historical["rows"][0],Decimal(100),CUT)
        self.assertEqual(s["median_basis"],"historical_fallback")
        self.assertFalse(s["target_hit"])

    def test_real_bridge_model_and_alert_dedup(self):
        p = provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren"))
        v = snapshot(p)
        idx = advance(di.initialize(),observation(price="180"))
        first = run(idx,v)
        self.assertEqual(detail(first)["decision"],"priority",first)
        self.assertIsNone(detail(first)["hwindex_context"]["target"])
        self.assertEqual(detail(first)["hwindex_context"]["discovery_ceiling_eur"],"200")
        self.assertEqual(first["hwindex_leads"][0]["availability"],"needs_live_verification")
        self.assertEqual(first["hwindex_leads"][0]["event"],"first_evaluation")
        self.assertEqual(run(idx,v,previous=first)["hwindex_leads"],[])
        wrong = run(advance(di.initialize(),observation(title="Ryzen 5 5600G",price="180")),v)
        self.assertEqual(wrong["hwindex_leads"],[])

    def test_pc_gpu_alone_prioritizes_review(self):
        p = provider(entry("gpu-x","RTX 3090","Grafikkarten"))
        v = snapshot(p)
        idx = advance(di.initialize(),observation(title="Gaming PC RTX 3090",category_hint="desktop",price="180"))
        result = run(idx,v)
        self.assertEqual(detail(result)["decision"],"priority",result)
        self.assertTrue(detail(result)["hwindex_pc_context"]["whole_system_value_unknown"])
        self.assertEqual(result["hwindex_leads"][0]["availability"],"needs_live_verification")


    def test_exact_title_fallback_and_search_plan(self):
        from hwindex import exact_title_index, watchlist, title_key
        p = provider(entry("legacy","Xeon X5650","Prozessoren"),
                     entry("gpu-generic","GTX 1060","Grafikkarten"),
                     entry("gpu-6g","GTX 1060 6G","Grafikkarten"))
        index = exact_title_index(p)
        self.assertIn(("cpu", title_key("cpu","Intel Xeon X5650")),index)
        self.assertNotIn(("gpu", title_key("gpu","GTX 1060")),index)
        self.assertIn(("gpu", title_key("gpu","NVIDIA GeForce GTX 1060 6GB")),index)
        v = snapshot(p)
        report = run(advance(di.initialize(),observation(title="Intel Xeon X5650",price="180")),v)
        self.assertEqual(detail(report)["hwindex_context"]["match_basis"],"provider_exact_title_only")
        self.assertEqual(len(report["hwindex_leads"]),1)
        for title in ("Intel Xeon X5650 bundle","Intel Xeon X5650 laptop","Intel Xeon X5660","Intel Xeon X5650 optional"):
            q = run(advance(di.initialize(),observation(title=title,price="180")),v)
            self.assertEqual(q["hwindex_leads"],[],title)
        w = watchlist(p,CUT)
        self.assertEqual(len(w["rows"]),3)
        self.assertTrue(all(r["search_ready"] for r in w["rows"]))

    def test_operational_source_hash_and_preservation(self):
        import tempfile
        from pathlib import Path
        from operational_run import prepare_market
        r = entry("legacy","Xeon X5650","Prozessoren")
        raw = json.dumps(dict(quelle=LABEL,stand="2026-12-14",hinweis="fixture",produkte=[r]))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            doc = dict(cutoff=CUT,start="2026-12-14",archive_revision="a"*40,coverage=[],observations=[],selections=[])
            (root/"request.json").write_text(json.dumps(doc))
            (root/"preise.json").write_text(raw)
            (root/"evidence.txt").write_text("fixture")
            b = prepare_market(root,"request.json",["preise.json","evidence.txt"],"a"*40,"b"*40,
                               hwindex_path="preise.json",hwindex_observed_utc=CUT)
            self.assertEqual(len(b["snapshot"]["hwindex"]["rows"]),1)
            doc["cutoff"]="2026-12-15T16:00:00Z"
            (root/"request.json").write_text(json.dumps(doc))
            b2 = prepare_market(root,"request.json",["evidence.txt"],"c"*40,"b"*40,
                                previous=b,expected_previous_revision=b["manifest"]["revision"])
            self.assertEqual(b["snapshot"]["hwindex"],b2["snapshot"]["hwindex"])
            with self.assertRaises(ValueError):
                prepare_market(root,"request.json",["evidence.txt"],"c"*40,"b"*40,
                               hwindex_path="preise.json",hwindex_observed_utc=CUT)


    def test_external_only_cannot_erase_existing_independent_series(self):
        from market_ledger import stage
        from scanners import market as build
        from test_median_screening import CPU
        p = provider(entry("legacy","Xeon X5650","Prozessoren"))
        with_local = market(paid=[("local","SI",100,CPU)])
        old = stage(with_local,"a"*40,"b"*40,{"fixture":"f"*64})
        external_only = snapshot(p)
        with self.assertRaises(ValueError):
            stage(external_only,"c"*40,"b"*40,{"fixture":"f"*64},
                  previous=old,expected_previous_revision=old["manifest"]["revision"],
                  correction_proof="fixture")
        old_external = stage(external_only,"a"*40,"b"*40,{"fixture":"f"*64})
        with self.assertRaises(ValueError):
            stage(with_local,"c"*40,"b"*40,{"fixture":"f"*64},
                  previous=old_external,expected_previous_revision=old_external["manifest"]["revision"],
                  correction_proof="fixture")

    def test_dynamic_ceiling_without_owner_target(self):
        from hwindex import watchlist
        for low in ("199", "240"):
            p = provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren",low=low))
            w = watchlist(p,CUT)["rows"][0]
            self.assertIsNone(w["acquisition_target"])
            self.assertEqual(w["discovery_ceiling_eur"],low)
            v = snapshot(p)
            at = run(advance(di.initialize(),observation(price=low)),v)
            self.assertEqual(len(at["hwindex_leads"]),1)
            above = run(advance(di.initialize(),observation(price=str(Decimal(low)+Decimal("0.01")))),v)
            self.assertEqual(above["hwindex_leads"],[])
        missing = provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren",None,None,None))
        self.assertTrue(watchlist(missing,CUT)["rows"][0]["discovery_unrestricted"])
        self.assertFalse(signal(missing,missing["rows"][0],100,CUT)["discovery_hit"])

    def test_approximate_discovery_is_not_exact_valuation(self):
        p = provider(entry("5800x3d","Ryzen 7 5800X3D","Prozessoren",low="250"),
                     entry("5800x","Ryzen 7 5800X","Prozessoren",low="100"),
                     entry("4090","RTX 4090","Grafikkarten",low="200"),
                     entry("4070","RTX 4070","Grafikkarten",low="100"),
                     entry("4070ti","RTX 4070 TI","Grafikkarten",low="200"),
                     entry("9070xt","RX 9070 XT","Grafikkarten",low="200"))
        v = snapshot(p)
        for title,cat,expected in (
                ("5800 X3D","cpu","5800x3d"), ("Ryzen 7 5800X3","cpu","5800x3d"),
                ("RXT 4090","gpu","4090"), ("RTX 4070 T","gpu","4070ti"),
                ("9070XT","gpu","9070xt"), ("5800","cpu","5800x3d")):
            report = run(advance(di.initialize(),observation(title=title,category_hint=cat,price="180")),v)
            row = detail(report)
            ctx = row["hwindex_approximate_context"]
            self.assertFalse(ctx["valuation_authorized"])
            self.assertIn(expected,{c["product_id"] for m in ctx["matches"] for c in m["candidates"]})
            self.assertEqual(row["decision"],"priority",title)
            self.assertNotIn("hwindex_context",row)
            self.assertTrue(report["hwindex_leads"][0]["exact_model_verification_required"])
            self.assertEqual(run(advance(di.initialize(),observation(title=title,category_hint=cat,price="180")),v,previous=report)["hwindex_leads"],[])
        for title,cat in (("Ryzen 7 5800X","cpu"),("RTX 4070","gpu"),("RTX 4080","gpu"),
                          ("RXT 4090 laptop","gpu"),("RXT 4090 faulty","gpu")):
            report = run(advance(di.initialize(),observation(title=title,category_hint=cat,price="180")),v)
            self.assertEqual(report["hwindex_leads"],[],title)
        pc=run(advance(di.initialize(),observation(title="Gaming PC RXT 4090",category_hint="desktop",price="180")),v)
        self.assertTrue(pc["hwindex_leads"][0]["exact_model_verification_required"])
        self.assertFalse(detail(pc)["hwindex_approximate_context"]["valuation_authorized"])

    def test_unknown_condition_and_price_are_discovery_only(self):
        v=snapshot(provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren"),
                            entry("legacy","Xeon X5650","Prozessoren"),
                            entry("gpu-x","RTX 4090","Grafikkarten")))
        for title in ("Ryzen 5 5600X","Intel Xeon X5650"):
            r=run(advance(di.initialize(),observation(title=title,condition=None,price="180")),v)
            d=detail(r)
            self.assertEqual(d["decision"],"priority",r)
            self.assertNotIn("valuation_condition",d)
            self.assertEqual(len(r["hwindex_leads"]),1)
        for title,cat in (("Ryzen 5 5600X","cpu"),("RXT 4090","gpu"),("RXT 4090","misc-components")):
            r=run(advance(di.initialize(),observation(title=title,category_hint=cat,condition=None,price=None)),v)
            d=detail(r)
            self.assertTrue(d["price_lookup_required"])
            self.assertNotIn("ask_eur",d)
            self.assertEqual(r["hwindex_leads"],[])
        r=run(advance(di.initialize(),observation(title="Ryzen 5 5600X faulty",condition=None,price=None)),v)
        self.assertNotIn("price_lookup_required",detail(r))


    def test_pc_supporting_groups_trigger_review_not_exact_valuation(self):
        v=snapshot(provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren",median="100",low="80",high="120"),
                            entry("gpu-x","RTX 3090","Grafikkarten",median="300",low="200",high="350"),
                            entry("ram","DDR4 32 GB","Arbeitsspeicher",median="60",low="40",high="70"),
                            entry("mb","Mainboard AM4 B550","Mainboards",median="80",low="60",high="90"),
                            entry("ssd","SSD 1 TB NVMe","SSDs",median="50",low="40",high="60"),
                            entry("psu","650 W Netzteil","Netzteile",median="50",low="30",high="60")))
        title="Gaming PC Ryzen 5 5600X + RTX 3090, DDR4 32GB, B550, 1 TB NVMe SSD, PSU 650W"
        r=run(advance(di.initialize(),observation(title=title,category_hint="desktop",price="450")),v)
        d=detail(r)
        self.assertEqual(d["decision"],"priority",d)
        c=d["hwindex_pc_context"]
        self.assertTrue(c["supporting_groups_triggered_review"])
        self.assertEqual(Decimal(c["recent_partial_subtotal_eur"]),Decimal(400))
        self.assertGreater(Decimal(c["provisional_combined_subtotal_eur"]),Decimal(450))
        self.assertTrue(c["whole_system_value_unknown"] and c["net_profit_unknown"])
        self.assertTrue(all(not s["valuation_authorized"] for s in c["supporting_groups"]))
        self.assertIn("case",c["unpriced_slots"])
        for bad in (title+" optional",title+" faulty",title+" laptop",title+" wanted"):
            r=run(advance(di.initialize(),observation(title=bad,category_hint="desktop",price="450")),v)
            self.assertFalse(r["hwindex_leads"],bad)
        r=run(advance(di.initialize(),observation(title=title,category_hint="cpu",price="450")),v)
        # Explicit desktop wording establishes PC context even in a wrong source category.
        self.assertTrue(detail(r).get("hwindex_pc_context"))
        r=run(advance(di.initialize(),observation(title="Ryzen 5 5600X + RTX 3090",category_hint="cpu",price="180")),v)
        self.assertFalse(r["hwindex_leads"])
