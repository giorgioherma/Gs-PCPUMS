"""Offline regression for local-only qualification; no marketplace HTTP."""
import json
import unittest
from unittest.mock import patch
import acquisition_head_probe as p
import local_route_qualification as q


class LocalRouteTests(unittest.TestCase):
    def test_exact_pins_and_dry_run(self):
        with patch.object(p,"_fetch",side_effect=AssertionError("network")) as fetch:
            report=q.audit(list(q.ROUTES))
            self.assertEqual(len(report["results"]),4)
            self.assertTrue(all(r["status"]=="ready_to_test" for r in report["results"]))
            fetch.assert_not_called()

    def test_denied_held_and_unknown_routes_fail_preflight(self):
        with patch.object(p,"_fetch",side_effect=AssertionError("network")):
            for source in ("kleinanzeigen","bolha","okidoki","aukro-sk","alo-bg","unknown"):
                with self.assertRaises(ValueError):
                    q.audit(["allegro",source],run=True)
            with self.assertRaises(ValueError):
                q.audit(["allegro","allegro"],run=True)

    def test_strict_robot_validation(self):
        plan=q.prepare(["allegro"])[0]
        with patch.object(p.request,"build_opener",return_value=object()), patch.object(p,"_download",return_value=(b"not a policy","text/plain")) as download, patch.object(p.time,"sleep") as sleep:
            with self.assertRaises(p.ProbeFailure) as caught:
                p._fetch(plan,strict_policy=True)
            self.assertEqual(caught.exception.kind,"unverified_policy_format")
            download.assert_called_once()
            sleep.assert_not_called()

    def test_denial_stops_and_other_source_isolated(self):
        body=b'<html><a href="/oferta/fixture-987654321">RTX 3090</a></html>'
        def fetch(plan,strict_policy=False):
            self.assertTrue(strict_policy)
            if plan["source"]=="maltapark":
                raise p.ProbeFailure("robots","http_error",403)
            return body
        with patch.object(p,"_fetch",side_effect=fetch) as f:
            report=q.audit(["maltapark","allegro"],run=True,sleeper=lambda t:None)
        self.assertEqual(f.call_count,2)
        self.assertEqual(report["results"][0]["http_status"],403)
        self.assertEqual(report["results"][1]["candidate_token_count"],1)
        self.assertFalse(report["results"][1]["listing_identity_verified"])
        self.assertNotIn("987654321",json.dumps(report))
        self.assertNotIn("RTX 3090",json.dumps(report))

    def test_rate_limit_and_explicit_disallow(self):
        plan=q.prepare(["allegro"])[0]
        for robots,kind in [(b"User-agent: *\nDisallow: /kategoria/","source_disallows_this_route"),
                            (b"User-agent: *\nDisallow:\nCrawl-delay: 120","defer_long_policy_interval")]:
            with patch.object(p.request,"build_opener",return_value=object()), patch.object(p,"_download",return_value=(robots,"text/plain")) as download, patch.object(p.time,"sleep") as sleep:
                with self.assertRaises(p.ProbeFailure) as caught:
                    p._fetch(plan,strict_policy=True)
                self.assertEqual(caught.exception.kind,kind)
                download.assert_called_once()
                sleep.assert_not_called()

    def test_linux_ci_cannot_invoke_live_cli(self):
        with patch.object(q.sys,"platform","linux"), patch.object(p,"_fetch",side_effect=AssertionError("network")):
            with self.assertRaises(SystemExit):
                q.main(["--sources","allegro","--run"])

    def test_bazar_card_shapes_are_aggregate_only(self):
        entry=q.prepare(["bazar-sk"])[0]["entry"]
        raw=b'<main><article class="card"><h2><a class="title" href="/987654321-fixture/">RTX 3090</a></h2><span class="price">200 EUR</span></article><article class="card"><h2><a class="title" href="/987654322-other/">GPU</a></h2><span class="price">300 EUR</span></article><a href="/category/123/">navigation</a></main>'
        out=q.structure("bazar-sk",entry,raw)
        self.assertEqual(out["candidate_token_count"],2)
        self.assertEqual(out["candidate_card_shapes"][0]["unique_ids"],2)
        self.assertEqual(out["candidate_card_shapes"][0]["field_shapes"]["span.price"],2)
        self.assertFalse(out["parser_qualified"])
        self.assertNotIn("987654321",json.dumps(out))
        self.assertNotIn("RTX 3090",json.dumps(out))
