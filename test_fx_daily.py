import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from fx_daily import daily_cache
from fx_rates import SOURCE,parse_ecb
from test_fx_rates import XML,STAMP

class Response(io.BytesIO):
    status=200
    def geturl(self): return SOURCE

class DailyFXTests(unittest.TestCase):
    def test_once_per_day_and_no_future_rate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            fetch=Mock(side_effect=lambda *a,**k:Response(XML))
            out=daily_cache(root,"2026-12-15T04:59:00Z",now=lambda:STAMP,open_url=fetch)
            self.assertEqual(out["status"],"refreshed")
            self.assertIsNone(out["selected"])
            path,t=out["created"]
            p=root/path; p.parent.mkdir(parents=True); p.write_text(json.dumps(t))
            again=daily_cache(root,STAMP,now=lambda:STAMP,open_url=fetch)
            self.assertEqual(again["status"],"cached")
            self.assertEqual(again["selected"],(path,t))
            self.assertIsNone(again["created"])
            fetch.assert_called_once()

    def test_refresh_failure_retains_last_valid_table(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            t=parse_ecb(XML,STAMP)
            p=root/"ledger/fx/2026-12-15.json"
            p.parent.mkdir(parents=True); p.write_text(json.dumps(t))
            out=daily_cache(root,"2026-12-16T05:00:00Z",now=lambda:"2026-12-16T05:00:00Z",open_url=Mock(side_effect=OSError()))
            self.assertEqual(out["selected"][1],t)
            self.assertEqual(out["status"],"refresh_failed:OSError")
            self.assertIsNone(out["created"])
            p.write_text("{}")
            with self.assertRaises((ValueError,KeyError)):
                daily_cache(root,"2026-12-16T05:00:00Z",now=lambda:"2026-12-16T05:00:00Z")
