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
        self.assertEqual(detail(first)["hwindex_context"]["target"]["basis"],"sold_price_lower_quartile_proxy")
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
