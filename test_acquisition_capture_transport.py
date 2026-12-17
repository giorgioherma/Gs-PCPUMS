import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import acquisition_hourly_scan as scanner
import acquisition_capture_transport as capture
import acquisition_ebay_capture as ebay
import run_scan_test as runner

class CaptureTransport(unittest.TestCase):
    def test_all_readers_exposed(self):
        plan = scanner.qualification_plan()
        self.assertEqual(len(plan["sources"]),75)
        self.assertTrue(all(x["capture_input_supported"] for x in plan["sources"]))
        self.assertEqual(plan["test_candidate_count"],33)

    def test_manifest_offline_held_and_full_report(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"capture.html").write_bytes(b"<html/>")
            (root/"manifest.json").write_text(json.dumps({"bolha":{
                "file":"capture.html","captured_at_utc":"2020-01-01T00:00:00Z"}}))
            manifest=capture.manifest(root/"manifest.json")
            with patch.object(scanner.transport,"_fetch") as fetch, patch.object(capture,"read_saved",return_value={
                "listings":[{"title":"GPU","price":"10"}],"stats":{}}):
                report=runner.test_report(False,root/"report.json",manifest)
            fetch.assert_not_called()
            self.assertEqual(len(report["results"]),91)
            self.assertEqual(report["capture_observed_count"],1)
            self.assertEqual(report["observed_count"],0)
            self.assertEqual(report["attempted_count"],1)
            row=next(x for x in report["results"] if x["source"]=="bolha")
            self.assertFalse(row["live_verified"])
            self.assertEqual(row["transport"],"access_method_pending")

    def test_candidate_strict_only_once(self):
        with patch.object(scanner.transport,"_fetch",return_value=b"<html/>") as fetch:
            paused=set()
            first=list(scanner.cycle(["bazar-lu"],None,paused))[0]
            second=list(scanner.cycle(["bazar-lu"],None,paused))[0]
        self.assertTrue(fetch.call_args.kwargs["strict_policy"])
        self.assertEqual(fetch.call_count,1)
        self.assertTrue(first["paused"])
        self.assertEqual(second["status"],"paused_after_failure")

    def test_ebay_polish_auction_time_and_stale_capture(self):
        body=b"""<ul><li class="s-card" data-listingid="123456789012">
        <a href="https://www.ebay.pl/itm/123456789012"><div class="s-card__title">GPU</div></a>
        <span class="s-card__price">100,00 z\xc5\x82</span>
        <span class="s-card__time"><span class="s-card__time-left">Pozosta\xc5\x82o: 2m</span></span>
        </li></ul>"""
        body=b'<html><head><meta charset="UTF-8"></head><body>'+body+b'</body></html>'
        at="2026-01-01T00:00:00Z"
        rows=ebay.extract(body,"pl-auctions",at,at)["listings"]
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["price"],"100.00")
        self.assertEqual(rows[0]["auction_seconds_remaining_upper"],180)
        self.assertEqual(ebay.extract(body,"pl-auctions","2026-01-01T00:02:00Z",at)["listings"],[])
        self.assertEqual(ebay.extract(body,"pl-components",at,at)["listings"],[])
