"""Owner-approved preliminary median screen; never a completed review."""
import copy
import unittest
from decimal import Decimal
from unittest.mock import patch

import discovery_bridge as bridge
import discovery_index as di
from test_scanners import CUT, MATCHED, event, publish, selection
from test_sold_prices import marker

CPU = dict(MATCHED, sku="AMD Ryzen 5 5600X", condition="used_working")
GPU = dict(MATCHED, sku="MSI GeForce RTX 3060 Ti Gaming X 8GB", condition="used_working")
LATER = "2026-12-14T17:00Z"
URL = "https://www.bolha.com/cpu/a-oglas-12345"
KEY = di.identity(URL)["key"]
SCOPE = dict(source="bolha", category="cpu", query="", filters={}, sort="newest")


def market(paid=(), proxies=(), asks=()):
    rows = []
    for item, country, price, match in paid:
        rows.append(event(item, country, "verified_sale", price=str(price), match=match))
    for item, country, price, match in proxies:
        rows.append(marker(item, country, price=str(price), match=match))
    for item, country, price, match in asks:
        rows.append(event(item, country, price=str(price), match=match))
    return publish(rows, [selection(r["item"], "sale_research") for r in rows])


def observation(url=URL, at=CUT, observed=None, **extra):
    return dict(url=url, retrieved_utc=at, observed_utc=observed, evidence="fixture category row",
                material=dict(title="AMD Ryzen 5 5600X", condition="rabljeno",
                              category_hint="cpu", price="250", currency="EUR") | extra)


def advance(index, *rows, at=CUT):
    return di.advance(index, dict(base_revision=index["revision"], cutoff=at,
        scope=SCOPE, status="partial", proof="fixture category page", observations=list(rows)))["index"]


def run(index, v, previous=None, at=CUT, reviews=None):
    return bridge.run(index, v, dict(cutoff=at, valuation_revision=v["revision"] if v else None,
                                    reviews=reviews or {}), previous)


def detail(result, key=KEY):
    return result["results"][key]["detail_screen"]


class MedianScreening(unittest.TestCase):
    def test_condition_separation_paid_and_provisional(self):
        from triage import SaleMedianIndex
        from scanners import verify
        from resale import cohort
        sealed = dict(CPU, condition="new_sealed", box="yes")
        opened = dict(CPU, condition="new_open", box="yes")
        refurbished = dict(CPU, condition="refurbished")
        faulty = dict(CPU, condition="faulty")
        boxed_used = dict(CPU, box="yes")
        v = market(paid=[("used1","SI",100,CPU),("used2","SI",120,boxed_used),
                         ("sealed","DE",400,sealed),("open","SI",350,opened),
                         ("refurb","SI",300,refurbished),("broken","SI",5,faulty)],
                   proxies=[("used-proxy","HR",130,CPU),("sealed-proxy","HR",450,sealed),
                            ("broken-proxy","HR",1,faulty)])
        verify(v)
        d = detail(run(advance(di.initialize(),observation(price="150")),v))
        self.assertEqual(d["decision"],"defer",d)
        self.assertEqual(d["selected"]["country"],"HR")
        self.assertEqual(Decimal(d["selected"]["median_eur"]),Decimal(130))
        si = next(x for x in d["country_medians"] if x["country"]=="SI")
        self.assertEqual(Decimal(si["median_eur"]),Decimal(110))
        self.assertEqual(si["n"],2)
        index = SaleMedianIndex(v)
        for condition, match, expected in (("sealed",sealed,450),("opened",opened,350),
                                            ("refurbished",refurbished,300)):
            with self.subTest(condition=condition):
                rows = index.medians(("exact","component",*cohort(match)))
                self.assertEqual(Decimal(rows[0]["median_eur"]),Decimal(expected))
        self.assertEqual(index.medians(("exact","component",*cohort(faulty))),[])
        self.assertEqual(index.medians(("model",*d["match_group"][1:-1],"faulty")),[])
        # Retain original faulty evidence for audit; do not silently delete it.
        self.assertTrue(any(r["condition"]=="faulty" for r in v["valuation_rows"]))

    def test_no_used_median_from_sealed_or_faulty_sales(self):
        v = market(paid=[("new","SI",400,dict(CPU,condition="new_sealed")),
                         ("broken","HR",10,dict(CPU,condition="faulty"))])
        d = detail(run(advance(di.initialize(),observation(price="100")),v))
        self.assertEqual(d["reason"],"no_admitted_sale_median")

    def test_select_highest_country_median_not_max_or_min(self):
        v = market(paid=[("si1","SI",100,CPU),("si2","SI",120,CPU),("si3","SI",1000,CPU),
                         ("hr","HR",180,CPU),("de1","DE",200,CPU),("de2","DE",220,CPU),("de3","DE",240,CPU)])
        idx = advance(di.initialize(), observation())
        report = run(idx,v)
        d = detail(report)
        self.assertEqual(d["decision"],"defer",d)
        self.assertEqual(d["selected"]["country"],"DE")
        self.assertEqual(Decimal(d["selected"]["median_eur"]),Decimal(220))
        self.assertEqual(d["selected"]["n"],3)
        self.assertEqual(d["gross_difference_eur"],"-30")
        self.assertEqual(report["deferred_detail"],[KEY])
        self.assertEqual(report["detail_queue"],[])
        self.assertEqual(report["pending"],[KEY])
        self.assertEqual(report["counts"]["detail_deferred"],1)
        self.assertFalse(report["acknowledgements"])
        self.assertEqual(bridge.apply(idx,v,dict(cutoff=CUT,valuation_revision=v["revision"],reviews={}),report),idx)

    def test_paid_priority_within_country_provisional_across_markets(self):
        v = market(paid=[("si","SI",100,CPU)],
                   proxies=[("si-p","SI",900,CPU),("hr-p","HR",180,CPU)],
                   asks=[("ask","DE",5000,CPU)])
        idx = advance(di.initialize(), observation(price="150"))
        d = detail(run(idx,v))
        self.assertEqual(d["decision"],"priority",d)
        self.assertEqual(d["selected"]["country"],"HR")
        self.assertEqual(d["selected"]["price_type"],"sale_associated_ask_weighted")
        self.assertTrue(d["selected"]["provisional"])
        si = next(r for r in d["country_medians"] if r["country"]=="SI")
        self.assertEqual(si["price_type"],"verified_paid")
        self.assertEqual(Decimal(si["median_eur"]),Decimal(100))
        self.assertEqual(si["approximate_n"],1)
        self.assertNotIn("DE", {r["country"] for r in d["country_medians"]})

    def test_proxy_weighted_median_not_highest_proxy(self):
        v=market(proxies=[("a","HR",100,CPU),("b","HR",150,CPU),("c","HR",900,CPU)])
        d=detail(run(advance(di.initialize(),observation(price="200")),v))
        self.assertEqual(d["decision"],"defer",d)
        self.assertEqual(Decimal(d["selected"]["median_eur"]),Decimal(150))
        self.assertEqual(d["selected"]["n"],3)

    def test_unresolved_offers_and_ambiguous_models_never_deferred(self):
        v=market(paid=[("si","SI",100,CPU)])
        for kw in (dict(title="Gaming PC AMD Ryzen 5 5600X",category_hint="desktop"),
                   dict(title="Ryzen 5 5600X + ASUS B550"),dict(title="Ryzen 5 5600X 2 kos"),dict(title="10x Ryzen 5 5600X"),
                   dict(title="Ryzen 5 5600X or 5600G"),dict(title="Kupim Ryzen 5 5600X"),
                   dict(condition="novo"),dict(condition="unknown"),dict(condition="faulty"),
                   dict(category_hint="mixed"),dict(currency="CZK"),dict(price="0"),
                   dict(title="Ryzen 5 5600"),dict(title="Ryzen 5 5600X optional"),
                   dict(title="generic gaming desktop")):
            with self.subTest(kw=kw):
                report=run(advance(di.initialize(),observation(**kw)),v)
                self.assertEqual(report["counts"]["failed"],0,report["results"][KEY])
                self.assertEqual(detail(report)["decision"],"review")
                self.assertEqual(report["detail_queue"],[KEY])
        self.assertEqual(detail(run(advance(di.initialize(),observation()),None))["reason"],"no_valuation")

    def test_vram_and_suffix_never_substitute(self):
        a=dict(GPU,sku="GeForce RTX 3060 12GB")
        v=market(paid=[("gpu","DE",100,a)])
        for title in ("GeForce RTX 3060 8GB","GeForce RTX 3060","GeForce RTX 3060 Ti 8GB"):
            d=detail(run(advance(di.initialize(),observation(title=title,category_hint="gpu")),v))
            self.assertEqual(d["decision"],"review",d)
        d=detail(run(advance(di.initialize(),observation(title="GeForce RTX 3060 12GB",category_hint="gpu")),v))
        self.assertEqual(d["decision"],"defer",d)

    def test_self_exclusion_and_unknown_price_conflicts(self):
        self_sale=event("self","SI","verified_sale",price="900",match=CPU,
                        source="bolha",listing_id="12345",url=URL)
        v=publish([self_sale],[selection("self","sale_research")])
        idx=advance(di.initialize(),observation())
        d=detail(run(idx,v))
        self.assertEqual(d["decision"],"review",d)
        self.assertEqual(d["reason"],"no_admitted_sale_median")
        v=market(paid=[("other","SI",100,CPU)])
        idx=advance(idx,observation(price="99"))
        self.assertEqual(detail(run(idx,v))["reason"],"identity_or_material_conflict")

    def test_cache_skip_and_reopen_on_price_or_valuation(self):
        v=market(paid=[("a","SI",100,CPU)])
        idx=advance(di.initialize(),observation(observed=CUT))
        with patch("discovery_bridge.median_detail_screen",wraps=bridge.median_detail_screen) as screen:
            first=run(idx,v)
            same=advance(idx,observation(at=LATER,observed=CUT),at=LATER)
            repeat=run(same,v,first,at=LATER)
            self.assertEqual(screen.call_count,1)
            self.assertEqual(repeat["counts"]["work_reused"],1)
            self.assertEqual(detail(first),detail(repeat))
            self.assertEqual(repeat["deferred_detail"],[KEY])
            cut=advance(same,observation(at=LATER,observed=LATER,price="80"),at=LATER)
            changed=run(cut,v,repeat,at=LATER)
            self.assertEqual(changed["counts"]["work_run"],1)
            self.assertEqual(detail(changed)["decision"],"priority")
            self.assertNotEqual(detail(first)["screen_id"],detail(changed)["screen_id"])
            self.assertEqual(changed["detail_queue"],[KEY])
            newer=market(paid=[("b","DE",350,CPU)])
            updated=run(same,newer,repeat,at=LATER)
            self.assertEqual(updated["counts"]["recognition_reused"],1)
            self.assertEqual(updated["counts"]["work_run"],1)
            self.assertEqual(detail(updated)["decision"],"priority")
            self.assertNotEqual(detail(first)["screen_id"],detail(updated)["screen_id"])
            self.assertEqual(same["records"][KEY]["state"],"pending")

    def test_explicit_detailed_route_never_skipped(self):
        v=market(paid=[("a","SI",100,CPU)])
        idx=advance(di.initialize(),observation())
        rec=idx["records"][KEY]
        ov=dict(material_revision=rec["material_revision"],proof="fixture",facts=dict(
            status="active",status_proof="fixture",observed_utc=CUT,offer_type="hardware",
            offer_proof="fixture",origin="SI",kind="component",evidence="fixture"),
            candidate={"routes":[]})
        report=run(idx,v,reviews={KEY:ov})
        self.assertEqual(detail(report)["reason"],"explicit_detailed_route_review")
        self.assertEqual(report["detail_queue"],[KEY])

    def test_exact_supporting_component_when_reviewed(self):
        unit=dict(MATCHED,sku="Exact 650W PSU")
        v=market(paid=[("p","AT",60,unit)])
        idx=advance(di.initialize(),observation(title="PSU 650W",category_hint="psu"))
        ov=dict(material_revision=idx["records"][KEY]["material_revision"],proof="fixture",facts=dict(
            status="active",status_proof="fixture",observed_utc=CUT,offer_type="hardware",
            offer_proof="fixture",origin="SI",kind="component",evidence="fixture",match=unit,match_proof="fixture"))
        d=detail(run(idx,v,reviews={KEY:ov}))
        self.assertEqual(d["decision"],"defer",d)
        self.assertEqual(d["match_group"][0],"exact")
        self.assertEqual(d["selected"]["country"],"AT")

    def test_partial_pc_priority_same_country_never_defer(self):
        v=market(paid=[("cpu-at","AT",180,CPU),("gpu-at","AT",260,GPU),
                       ("cpu-si","SI",100,CPU),("gpu-de","DE",320,GPU)])
        row=observation(title="Gaming PC AMD Ryzen 5 5600X RTX 3060 Ti 8GB",
                        category_hint="desktop",price="400")
        idx=advance(di.initialize(),row)
        d=detail(run(idx,v))
        self.assertEqual(d["decision"],"priority",d)
        self.assertEqual(d["selected_partial_country"],"AT")
        self.assertEqual(d["partial_pc_context"][0]["partial_subtotal_eur"],"440")
        self.assertTrue(d["partial_pc_context"][0]["whole_system_value_unknown"])
        self.assertEqual(d["gross_difference_eur"],"40")
        # No mixing CPU from AT and GPU from DE to invent a EUR500 subtotal.
        expensive=advance(di.initialize(),observation(title=row["material"]["title"],category_hint="desktop",price="490"))
        result=run(expensive,v)
        self.assertEqual(detail(result)["decision"],"review")
        self.assertEqual(result["detail_queue"],[KEY])

    def test_pc_unknown_variant_and_optional_parts_not_counted(self):
        v=market(paid=[("gpu","AT",260,GPU)])
        for title in ("Gaming PC RTX 3060 Ti optional", "Gaming PC without RTX 3060 Ti", "Gaming PC RTX 3060 Ti / RTX 3070"):
            with self.subTest(title=title):
                d=detail(run(advance(di.initialize(),observation(title=title,category_hint="desktop",price="100")),v))
                self.assertEqual(d["decision"],"review",d)

    def test_cached_review_price_mismatch_not_skipped(self):
        v=market(paid=[("a","SI",100,CPU)])
        idx=advance(di.initialize(),observation())
        ov=dict(material_revision=idx["records"][KEY]["material_revision"],proof="fixture",facts=dict(
            status="active",status_proof="fixture",observed_utc=CUT,offer_type="hardware",
            offer_proof="fixture",origin="SI",kind="component",evidence="fixture",ask_eur="80"))
        d=detail(run(idx,v,reviews={KEY:ov}))
        self.assertEqual(d["decision"],"review",d)
        self.assertEqual(d["reason"],"reviewed_ask_conflicts")
