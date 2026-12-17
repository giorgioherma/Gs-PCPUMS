"""Offline-only checks of the full-roster qualification coordinator."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch
from lxml.etree import ParserError

import acquisition_hourly_scan as s


class Qualification(unittest.TestCase):
    def test_exact_roster_preflight(self):
        with patch.object(s.transport, "_fetch") as fetch, patch.object(s, "_api_json") as api:
            plan = s.qualification_plan()
        self.assertEqual(plan["target_count"], 75)
        self.assertEqual(plan["test_candidate_count"], 56)
        self.assertEqual(plan["transport_counts"], {
            "registered_head": 32, "candidate_head": 24, "transport_pending": 1, "access_method_pending": 18})
        self.assertEqual(plan["reader_counts"], {
            "registered_head": 32, "saved_page_reader": 43})
        self.assertEqual(set(x["source"] for x in plan["sources"]), set(s.scope.marketplace_ids()))
        self.assertTrue(all(x["reader"] in ("registered_head","saved_page_reader") for x in plan["sources"] if x["eligible_for_test"]))
        self.assertFalse(plan["production_enabled"])
        self.assertEqual(plan["verified_recurring_count"], 0)
        fetch.assert_not_called()
        api.assert_not_called()

    def test_preflight_route_failure_excludes_only_affected_source(self):
        real=s.dispatch.prepare
        def prepare(source):
            if source == "ss-com":
                raise ValueError("fixture")
            return real(source)
        with patch.object(s.dispatch,"prepare",side_effect=prepare):
            plan=s.qualification_plan()
        self.assertEqual(plan["test_candidate_count"],55)
        self.assertEqual(plan["transport_counts"]["preflight_failed"],1)

    def test_two_cycles_all_eligible_others_not_requested(self):
        plan=s.qualification_plan()
        active=[r["source"] for r in plan["sources"] if r["eligible_for_test"]]
        fixture={"url":"https://example.invalid/fixture", "title":"PRIVATE_FIXTURE", "listing_id":"123",
                 "price":"1","currency":"EUR"}
        def mock_scan(source, client):
            return dict(source=source,at_utc=s.stamp(),status="observed",listings=[fixture],paused=source in s.capture_head.CANDIDATES)
        with patch.object(s,"scan",side_effect=mock_scan) as scan, patch.object(s.time,"sleep") as sleep, patch.object(s.time,"monotonic",side_effect=[0,5,3600]):
            events=list(s.qualify(plan))
        self.assertEqual([x.args[0] for x in scan.call_args_list],active+[x for x in active if x not in s.capture_head.CANDIDATES])
        sleep.assert_called_once_with(3595)
        self.assertEqual(events[-1]["observed_both_count"],32)
        self.assertEqual(events[-1]["completed_cycle_count"],2)
        self.assertEqual(events[-1]["automatically_enabled_count"],0)
        self.assertNotIn("PRIVATE_FIXTURE",json.dumps(events))
        self.assertNotIn("example.invalid",json.dumps(events))
        self.assertEqual(events[0]["results"][0]["numeric_ask_count"],1)

    def test_failures_empty_and_partial_pause_independently(self):
        names=["ss-com","bazos-cz","bazos-sk","bazar-sk"]
        plan={"sources":[dict(source=x,eligible_for_test=True) for x in names]}
        fixture=[{"title":"GPU","price":None}]
        def mock_scan(source,client):
            if source=="ss-com":
                raise s.transport.ProbeFailure("head","http_error",403)
            if source=="bazos-cz":
                return dict(source=source,status="no_parsed_listings",listings=[])
            if source=="bazos-sk":
                return dict(source=source,status="partial",listings=fixture)
            return dict(source=source,status="observed",listings=fixture)
        with patch.object(s,"scan",side_effect=mock_scan) as scan,patch.object(s.time,"sleep"):
            first,second,final=list(s.qualify(plan))
        self.assertEqual([x.args[0] for x in scan.call_args_list],names+["bazar-sk"])
        self.assertEqual(second["status_counts"],{"paused_after_failure":3,"observed":1})
        self.assertEqual(final["observed_both_cycles"],["bazar-sk"])
        self.assertEqual(set(final["needs_review"]),set(names[:3]))
        self.assertEqual(first["results"][2]["listing_count"],1)

    def test_parser_error_isolated(self):
        with patch.object(s,"scan",side_effect=[ParserError("fixture"),{"status":"observed"}]):
            reports=list(s.cycle(["ss-com","bazos-cz"],None,set()))
        self.assertEqual(reports[0]["error"],"ParserError")
        self.assertTrue(reports[0]["paused"])
        self.assertEqual(reports[1]["status"],"observed")

    def test_no_candidates_no_wait(self):
        with patch.object(s,"scan") as scan,patch.object(s.time,"sleep") as sleep:
            events=list(s.qualify({"sources":[{"source":"bolha","eligible_for_test":False}]}))
        self.assertEqual(events[-1]["completed_cycle_count"],0)
        scan.assert_not_called()
        sleep.assert_not_called()

    def test_opt_in_ebay_and_cli_windows_gate(self):
        plan=s.qualification_plan(ebay_api=True)
        self.assertEqual(plan["test_candidate_count"],57)
        self.assertEqual(plan["transport_counts"]["api_credentials_required"],1)
        with patch.object(s.transport,"_fetch") as fetch,contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(s.main(["--qualify"]),0)
            self.assertEqual(json.loads(out.getvalue())["target_count"],75)
        fetch.assert_not_called()
        with patch.object(s.sys,"platform","linux"),patch.object(s,"qualify") as qualify,contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                s.main(["--qualify","--run"])
        qualify.assert_not_called()

if __name__=="__main__":
    unittest.main()

