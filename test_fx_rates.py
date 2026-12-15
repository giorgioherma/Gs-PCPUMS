import unittest
from copy import deepcopy
from fx_rates import parse_ecb, quote, verify_table, currency_for

STAMP="2026-12-15T05:00:00Z"
XML=b'''<Envelope xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref"><Cube><Cube time="2026-12-14"><Cube currency="CZK" rate="25"/><Cube currency="SEK" rate="11"/><Cube currency="PLN" rate="4.25"/></Cube></Cube></Envelope>'''

class FXTests(unittest.TestCase):
    def test_native_and_eur_provenance(self):
        t=parse_ecb(XML,STAMP)
        q=quote("2500","CZK",t,STAMP)
        self.assertEqual(q["ask_eur"],"100.00")
        self.assertEqual(q["native_amount"],"2500")
        self.assertEqual(q["rate_date"],"2026-12-14")
        self.assertEqual(q["fx_revision"],t["revision"])
        self.assertEqual(quote("100","SEK",t,STAMP)["ask_eur"],"9.09")

    def test_source_currency_defaults(self):
        self.assertEqual(currency_for("CZ"),"CZK")
        self.assertEqual(currency_for("HR"),"EUR")
        self.assertEqual(currency_for("SE","EUR"),"EUR")
        self.assertIsNone(currency_for(None))
        with self.assertRaises(ValueError): currency_for("CZ","kr")

    def test_missing_future_and_corrupt_evidence(self):
        t=parse_ecb(XML,STAMP)
        with self.assertRaises(ValueError): quote("100","HUF",t,STAMP)
        with self.assertRaises(ValueError): quote("100","CZK",t,"2026-12-14T05:00:00Z")
        bad=deepcopy(t); bad["units_per_eur"]["CZK"]="1"
        with self.assertRaises(ValueError): verify_table(bad,STAMP)
        with self.assertRaises(ValueError): parse_ecb(XML.replace(b"2026-12-14",b"2026-12-16"),STAMP)
        for value in ("NaN","-1","0","Infinity",1.3):
            with self.assertRaises(ValueError): quote(value,"CZK",t,STAMP)

    def test_xml_duplicate_and_entities(self):
        with self.assertRaises(ValueError): parse_ecb(b"<!DOCTYPE x>"+XML,STAMP)
        with self.assertRaises(ValueError): parse_ecb(XML.replace(b'currency="SEK"',b'currency="CZK"'),STAMP)

    def test_summary_fx_reopens_deferred_without_mutating_native_price(self):
        import discovery_bridge as bridge
        import discovery_index as di
        from test_median_screening import market, advance, observation, detail, CPU, KEY
        from test_scanners import CUT
        v=market(paid=[("si","SI",120,CPU)])
        idx=advance(di.initialize(),observation(currency="CZK",price="2500"))
        t=parse_ecb(XML,STAMP)
        req=dict(cutoff=STAMP,valuation_revision=v["revision"],reviews={},compact_deferred_cache=True,fx_table=t)
        first=bridge.run(idx,v,req)
        self.assertEqual(detail(first)["decision"],"priority",detail(first))
        self.assertEqual(detail(first)["fx_conversion"]["ask_eur"],"100.00")
        self.assertEqual(bridge.run(idx,v,req,first)["counts"]["work_reused"],1)
        low=parse_ecb(XML.replace(b'rate="25"',b'rate="20"'),STAMP)
        second=bridge.run(idx,v,dict(req,fx_table=low),first)
        self.assertEqual(detail(second)["decision"],"defer",detail(second))
        self.assertEqual(second["counts"]["work_run"],1)
        self.assertTrue(second["results"][KEY]["compact_deferred"])
        third=bridge.run(idx,v,req,second)
        self.assertEqual(detail(third)["decision"],"priority")
        self.assertEqual(idx["records"][KEY]["fields"]["price"]["value"],"2500")
        self.assertEqual(idx["records"][KEY]["fields"]["currency"]["value"],"CZK")
        self.assertFalse(third["acknowledgements"])
        missing=dict(req); missing.pop("fx_table")
        self.assertEqual(detail(bridge.run(idx,v,missing,third))["reason"],"no_supported_eur_ask")
