"""Synthetic bridge contracts; real archived coverage is separately replayed."""
import copy
import unittest
from unittest.mock import patch

import discovery_bridge as bridge
import discovery_index as di
from exits import COSTS
from test_approximate_sales import active, removed, selected
from test_scanners import CUT, MATCHED, event, publish, selection

LATER = "2026-12-14T17:00Z"
SCOPE = dict(source="bolha", query="", category="component", filters={}, sort="newest")
URL = "https://www.bolha.com/grafika/gpu-oglas-12345"
URL2 = "https://www.bolha.com/grafika/gpu-oglas-12346"
PHOTO = "https://www.bolha.com/image/item.jpg"
KEY = di.identity(URL)["key"]
KEY2 = di.identity(URL2)["key"]


def observation(url=URL, at=CUT, observed=CUT, **material):
    return dict(url=url, retrieved_utc=at, observed_utc=observed, evidence="fixture/photo-reading",
                material=dict(title="Gaming PC", price="100", currency="EUR",
                              description="RTX 3070 8GB; Ryzen 5 5600X; DDR4 16GB", **material)
                if not set(material) & {"title","price","currency","description"} else
                (dict(title="Gaming PC", price="100", currency="EUR",
                      description="RTX 3070 8GB; Ryzen 5 5600X; DDR4 16GB") | material))


def index(*rows):
    return advance(di.initialize(), list(rows) or [observation()])


def advance(state, rows, at=CUT, status="partial"):
    return di.advance(state, dict(base_revision=state["revision"], cutoff=at,
        scope=SCOPE, status=status, proof="fixture", observations=rows))["index"]


def reviewed(idx, key=KEY, at=CUT, **extra):
    return dict(material_revision=idx["records"][key]["material_revision"], proof="fixture reviewed offer",
                facts=dict(observed_utc=at, status="active", status_proof="fixture active",
                           live_status_proof="fixture direct fresh check", offer_type="hardware",
                           offer_proof="fixture fixed offer", origin="SI", kind="component",
                           ask_eur=idx["records"][key]["fields"]["price"]["value"],
                           price_proof="fixture item-only ask", match=MATCHED.copy(),
                           match_proof="fixture reviewed exact working cohort", evidence="fixture review"),
                candidate=dict(routes=[dict(strategy="component", review_proof="fixture route",
                    units=[dict(MATCHED, slot="gpu", kind="component", confirmed=True)],
                    destination_terms={"SI": dict(access="feasible", proof="fixture access",
                        costs_eur=dict.fromkeys(COSTS,"0"))})]),
                completion_proof="fixture completed economic review") | extra


def request(v, reviews=None, **extra):
    return dict(cutoff=CUT, valuation_revision=v["revision"] if v else None,
                max_valuation_age_seconds=0, reviews=reviews or {}) | extra


def proxy():
    return publish([active("proxy", "300"), removed("proxy")], selected("proxy"))


class BridgeTests(unittest.TestCase):
    def test_unreviewed_recognition_and_repeat_no_economics(self):
        idx = index(observation(), observation(URL2, title="Power supply", description="PSU 650W"))
        v = proxy()
        doc = request(v)
        with patch("discovery_bridge.recognize", wraps=bridge.recognize) as recognition, \
             patch("discovery_bridge.screen", wraps=bridge.screen) as triage, \
             patch("discovery_bridge.opportunity", wraps=bridge.opportunity) as opp:
            first = bridge.run(idx,v,doc)
            self.assertEqual(recognition.call_count, 2)
            self.assertEqual(triage.call_count, 2)
            self.assertEqual(opp.call_count, 0)
            self.assertEqual(first["counts"]["pending"], 2)
            self.assertTrue(first["results"][KEY]["recognition"]["recognition"]["model_claims"])
            self.assertFalse(first["results"][KEY]["recognition"]["recognition"]["valuation_authorized"])
            repeat = bridge.run(idx,v,doc,first)
            self.assertEqual(recognition.call_count, 2)
            self.assertEqual(triage.call_count, 2)
            self.assertEqual(repeat["counts"]["work_reused"], 2)
            self.assertEqual(bridge.apply(idx,v,doc,first),idx)

    def test_reviewed_proxy_route_and_exact_ack(self):
        idx = index()
        v = proxy()
        doc = request(v,{KEY:reviewed(idx)})
        report = bridge.run(idx,v,doc)
        self.assertEqual(report["counts"]["staged_final"],1,report["results"][KEY])
        r = report["results"][KEY]
        candidate = r["opportunity"]["candidates"][0]
        dest = candidate["routes"]["component"]["destinations"]["SI"]
        self.assertIsNone(dest["estimated_net_eur"])
        self.assertEqual(dest["approximate_context"]["provisional_net_eur"],"200")
        self.assertTrue(candidate["availability_recheck_required"])
        self.assertEqual(r["decision"]["reason"],"potential_gross_value")
        self.assertEqual(r["acknowledgement"]["material_revision"],idx["records"][KEY]["material_revision"])
        self.assertEqual(r["acknowledgement"]["valuation_revision"],v["revision"])
        out=bridge.apply(idx,v,doc,report)
        di.verify(out)
        self.assertEqual(out["records"][KEY]["state"],"evaluated")
        self.assertEqual(out["scopes"],idx["scopes"])
        self.assertEqual(out["last_cutoff"],idx["last_cutoff"])
        self.assertEqual(idx["records"][KEY]["state"],"pending")
        self.assertEqual(bridge.run(out,v,doc)["counts"]["skipped_final"],1)
        with self.assertRaises(ValueError):
            bridge.apply(out,v,doc,report)

    def test_material_change_reopens_only_changed_and_stale_ack_rejected(self):
        idx=index(observation(),observation(URL2))
        v=proxy()
        doc=request(v,{KEY:reviewed(idx)},max_valuation_age_seconds=3600)
        r=bridge.run(idx,v,doc)
        evaluated=bridge.apply(idx,v,doc,r)
        new=advance(evaluated,[observation(price="90",at=LATER,observed=LATER)],at=LATER)
        self.assertEqual(new["records"][KEY]["state"],"pending")
        with self.assertRaises(ValueError):
            bridge.apply(new,v,doc,r)
        fresh=request(v,cutoff=LATER,max_valuation_age_seconds=3600)
        again=bridge.run(new,v,fresh,r)
        self.assertEqual(again["counts"]["recognition_run"],1)
        self.assertEqual(again["counts"]["recognition_reused"],1)
        self.assertEqual(again["counts"]["work_reused"],1)
        self.assertEqual(again["counts"]["pending"],2)

    def test_unchanged_retrieval_metadata_does_not_repeat_work(self):
        idx=index()
        v=proxy()
        first=bridge.run(idx,v,request(v))
        changed=advance(idx,[observation(at=LATER,observed=CUT)],at=LATER)
        self.assertNotEqual(idx["revision"],changed["revision"])
        self.assertEqual(idx["records"][KEY]["material_revision"],changed["records"][KEY]["material_revision"])
        second=bridge.run(changed,v,request(v,cutoff=LATER,max_valuation_age_seconds=0),first)
        self.assertEqual(second["counts"]["recognition_reused"],1)
        # Freshness changed, so work is rechecked once; a repeated stale run is not.
        third=bridge.run(changed,v,request(v,cutoff=LATER,max_valuation_age_seconds=0),second)
        self.assertEqual(third["counts"]["work_reused"],1)
        # Completion after metadata-only refresh is reproducible.
        doc=request(v,{KEY:reviewed(changed,at=LATER)},cutoff=LATER,max_valuation_age_seconds=3600)
        final=bridge.run(changed,v,doc,first)
        self.assertEqual(final["counts"]["staged_final"],1,final["results"][KEY])
        bridge.apply(changed,v,doc,final)

    def test_missing_stale_and_new_valuation_keep_leads(self):
        idx=index()
        v=proxy()
        raw={KEY:reviewed(idx)}
        missing=bridge.run(idx,None,request(None,raw))
        self.assertEqual(missing["counts"]["staged_final"],0)
        self.assertIsNone(missing["results"][KEY]["opportunity"])
        stale=bridge.run(idx,v,request(v,raw,cutoff=LATER))
        self.assertEqual(stale["counts"]["pending"],1)
        self.assertIsNone(stale["results"][KEY]["opportunity"])
        doc=request(v,raw)
        final=bridge.apply(idx,v,doc,bridge.run(idx,v,doc))
        other=publish([],[])
        changed=bridge.run(final,other,request(other))
        self.assertEqual(changed["needs_revaluation"],[KEY])
        self.assertEqual(changed["pending"],[KEY])
        self.assertEqual(final["records"][KEY]["state"],"evaluated")

    def test_conflict_and_unproven_cached_availability(self):
        idx=index()
        idx=advance(idx,[observation(price="120",observed=None)])
        v=proxy()
        rev=reviewed(idx)
        r=bridge.run(idx,v,request(v,{KEY:rev}))
        self.assertEqual(r["counts"]["pending"],1)
        self.assertIn("price",r["results"][KEY]["material_conflicts"])
        self.assertIsNone(r["results"][KEY]["opportunity"])
        rev["resolutions"]={"price":"fixture resolved current price"}
        rev["facts"].pop("live_status_proof")
        r=bridge.run(idx,v,request(v,{KEY:rev}))
        self.assertIsNone(r["results"][KEY]["opportunity"])
        self.assertIn("status chronology or freshness unestablished",r["results"][KEY]["gaps"])
        rev["facts"]["live_status_proof"]="fixture"
        rev["facts"]["ask_eur"]="999"
        r=bridge.run(idx,v,request(v,{KEY:rev}))
        self.assertEqual(r["results"][KEY]["state"],"failed")

    def test_images_bound_to_material_and_only_inspected(self):
        idx=index(observation(image_revision=[PHOTO,"https://www.bolha.com/image/unread.jpg"]))
        image=dict(material_revision=idx["records"][KEY]["material_revision"], proof="fixture inspected pixels",
                   evidence="fixture/photo-reading",photos=[dict(url=PHOTO,state="read",kind="installed",
                     region="GPU label",reading="RTX 4090 24GB")])
        r=bridge.run(idx,None,request(None,image_reviews={KEY:image}))
        out=r["results"][KEY]
        self.assertEqual(out["recognition"]["inspected"],[1])
        self.assertIn("partially inspected indexed gallery",out["gaps"])
        self.assertTrue(any(c["field"].startswith("photo 1") for c in out["recognition"]["recognition"]["model_claims"]))
        self.assertEqual(out["state"],"pending")
        changed=advance(idx,[observation(price="90",at=LATER,observed=LATER)],at=LATER)
        bad=bridge.run(changed,None,request(None,cutoff=LATER,image_reviews={KEY:image}))
        self.assertEqual(bad["results"][KEY]["state"],"failed")
        self.assertEqual(bad["pending"],[KEY])

    def test_failure_isolation_and_retry(self):
        idx=index(observation(),observation(URL2))
        v=proxy()
        doc=request(v,{KEY:reviewed(idx)})
        with patch("discovery_bridge.opportunity",side_effect=RuntimeError("fixture failure")):
            failed=bridge.run(idx,v,doc)
        self.assertEqual(failed["counts"]["failed"],1)
        self.assertEqual(failed["counts"]["pending"],2)
        self.assertEqual(bridge.apply(idx,v,doc,failed),idx)
        retry=bridge.run(idx,v,doc,failed)
        self.assertEqual(retry["counts"]["staged_final"],1)
        self.assertEqual(retry["counts"]["work_reused"],1)

    def test_tamper_and_revision_binding(self):
        idx=index()
        v=proxy()
        doc=request(v,{KEY:reviewed(idx)})
        r=bridge.run(idx,v,doc)
        bad=copy.deepcopy(r)
        bad["acknowledgements"][0]["proof"]="forged"
        with self.assertRaises(ValueError):
            bridge.apply(idx,v,doc,bad)
        bad=di.seal({k:x for k,x in bad.items() if k!="revision"})
        with self.assertRaises(ValueError):
            bridge.apply(idx,v,doc,bad)
        forged=copy.deepcopy(r)
        forged["results"][KEY]["opportunity"]["candidates"][0]["ask_eur"]="1"
        forged=di.seal({k:x for k,x in forged.items() if k!="revision"})
        with self.assertRaises(ValueError):
            bridge.apply(idx,v,doc,forged)
        other=publish([],[])
        with self.assertRaises(ValueError):
            bridge.apply(idx,other,request(other,{KEY:reviewed(idx)}),r)
        corrupt=copy.deepcopy(v)
        corrupt["approximate_sales"]["references"][0]["weighted_median_eur"]="9999"
        with self.assertRaises(ValueError):
            bridge.run(idx,corrupt,doc)
        bad_idx=copy.deepcopy(idx)
        bad_idx["records"][KEY]["fields"]["price"]["value"]="1"
        with self.assertRaises(ValueError):
            bridge.run(bad_idx,v,doc)

    def test_unpriced_or_incomplete_route_not_completed(self):
        idx=index()
        v=proxy()
        rev=reviewed(idx)
        rev["candidate"]["routes"][0]["destination_terms"]["SI"]["costs_eur"]["transport"]=None
        r=bridge.run(idx,v,request(v,{KEY:rev}))
        self.assertEqual(r["counts"]["staged_final"],0)
        self.assertIsNotNone(r["results"][KEY]["opportunity"])
        self.assertIn("economic review incomplete",r["results"][KEY]["gaps"])
        self.assertEqual(r["pending"],[KEY])
        rev["facts"]["match"]["condition"]="unknown"
        r=bridge.run(idx,v,request(v,{KEY:rev}))
        self.assertEqual(r["results"][KEY]["state"],"failed")

    def test_known_crosspost_conflict_and_self_exclusion(self):
        # One reviewed physical reference, two provider IDs. Preserve both leads.
        a=active("proxy","300",source="bolha",listing_id="12345",url=URL)
        m=removed("proxy",source="bolha",listing_id="12345",url=URL)
        alias=dict(a,listing_id="12346",url=URL2,link_proof="fixture same physical item")
        alias_m=dict(m,listing_id="12346",url=URL2,link_proof="fixture same physical item")
        v=publish([a,m,alias,alias_m],selected("proxy"))
        idx=index(observation(),observation(URL2))
        r=bridge.run(idx,v,request(v,{KEY:reviewed(idx),KEY2:reviewed(idx,KEY2)}))
        self.assertEqual(r["counts"]["pending"],2)
        self.assertIn("known cross-post acquisition requires reconciliation",r["results"][KEY]["gaps"])
        self.assertEqual(r["counts"]["reviewed_opportunities"],0)
        idx=index()
        r=bridge.run(idx,v,request(v,{KEY:reviewed(idx)}))
        d=r["results"][KEY]["opportunity"]["candidates"][0]["routes"]["component"]["destinations"]["SI"]
        self.assertNotIn("approximate_context",d)
        self.assertEqual(r["counts"]["staged_final"],0)

    def test_terminal_requires_review_and_source_time(self):
        idx=index()
        v=proxy()
        rev=reviewed(idx)
        rev["facts"]["status"]="sold_unknown"
        rev["facts"].pop("live_status_proof")
        doc=request(v,{KEY:rev})
        self.assertEqual(bridge.run(idx,v,doc)["counts"]["staged_final"],0)
        rev["facts"]["source_observed_utc"]=CUT
        rev["facts"]["source_time_proof"]="fixture source timestamp"
        doc=request(v,{KEY:rev})
        report=bridge.run(idx,v,doc)
        self.assertEqual(report["acknowledgements"][0]["state"],"archived")
        self.assertEqual(bridge.apply(idx,v,doc,report)["records"][KEY]["state"],"archived")


if __name__ == "__main__":
    unittest.main()
