import contextlib
import html
import io
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import acquisition_hourly_readers as r
import acquisition_hourly_scan as scanner

AT = "2026-12-16T12:00:00Z"


def card(ident="123", title="Grafična kartica RTX 3090", price="1.200,50 €", path=None):
    path = path or "/amd-graficne-kartice/gpu-oglas-" + ident
    field = "" if price is None else '<div class="price"><p class="amount">'+price+'</p></div>'
    return '<li class="listing"><h3 class="title"><a class="link" href="'+path+'">'+title+'</a></h3>'+field+'</li>'


def page(*cards):
    return '<html><meta charset="utf-8"><body><div class="listingsContainer"><ul class="listings">'+''.join(cards)+'</ul></div></body></html>'


class Readers(unittest.TestCase):
    def test_exact_coverage(self):
        cov = r.coverage()
        self.assertEqual(len(cov), 75)
        self.assertEqual(Counter(cov.values()), {"registered_head":32,"saved_page_reader":30,"missing_reader":13})
        self.assertEqual(cov["bolha"],"saved_page_reader")
        self.assertEqual(r.reader_status("bug-hr"),"outside_marketplace_scope")
        self.assertEqual(r.reader_status("tradera"),"outside_marketplace_scope")
        self.assertEqual(set(cov),set(r.scope.marketplace_ids()))
        for source in r._OFFLINE:
            with self.subTest(source=source), self.assertRaises(ValueError):
                r.dispatch.prepare(source)

    def test_bolha_scope_title_price_and_native_identity(self):
        raw = page(card(), card("124",price=None)).replace("</body>",card("999")+"</body>")
        with patch.object(scanner.transport, "_fetch") as fetch:
            receipt = r.read_saved("bolha", raw.encode(), AT)
            fetch.assert_not_called()
        self.assertEqual(receipt["status"],"parsed_snapshot")
        self.assertFalse(receipt["enabled"])
        self.assertFalse(receipt["ordering_qualified"])
        self.assertTrue(receipt["offline_only"])
        self.assertEqual(receipt["read_at_utc"],AT)
        self.assertEqual([x["listing_id"] for x in receipt["listings"]],["123","124"])
        self.assertEqual(receipt["listings"][0]["price"],"1200.50")
        self.assertEqual(receipt["listings"][0]["title"],"Grafična kartica RTX 3090")
        self.assertEqual(receipt["listings"][0]["currency"],"EUR")
        self.assertIsNone(receipt["listings"][1]["price"])
        self.assertIsNone(receipt["listings"][1]["currency"])

    def test_bolha_conflicting_identity_rejected_and_repeat_kept_once(self):
        raw=page(card(), card(), card(title="different title"),card("124"),card("124"),
                 card("125",path="https://other.invalid/gpu-oglas-125"))
        receipt=r.read_saved("bolha",raw.encode(),AT)
        self.assertEqual([x["listing_id"] for x in receipt["listings"]],["124"])
        self.assertEqual(receipt["stats"]["conflicts"],1)
        self.assertEqual(receipt["stats"]["rejected"],1)

    def test_bolha_price_ambiguity_and_missing_container(self):
        raw=page(card("1",price="Cena po dogovoru"), card("2",price="100 € / 200 €"),card("3",price="0 €"))
        receipt=r.read_saved("bolha", raw.encode(), AT)
        self.assertEqual(receipt["stats"]["priced"],0)
        self.assertEqual(r.read_saved("bolha",("<html>"+card()+"</html>").encode(),AT)["status"],"no_parsed_listings")

    def test_firefox_view_source_unicode(self):
        original=page(card()).replace('charset="utf-8"','charset="windows-1252"')
        wrapped='<html><body id="viewsource"><span id="line1">'+html.escape(original)+'</span></body></html>'
        rec=r.read_saved("bolha",wrapped.encode("utf-8"),AT)
        self.assertEqual(rec["listings"][0]["title"],"Grafična kartica RTX 3090")
        self.assertEqual(rec["listings"][0]["price"],"1200.50")
        with self.assertRaises(ValueError):
            r.unwrap_saved_html(b'<html><body id="viewsource"></body></html>')

    def test_ebay_uncertain_offer_preserved(self):
        body=b'<html><div class="su-item-card"><div class="su-card-container__media"><a class="su-media-container__link" href="https://www.ebay.de/itm/123"></a></div><a class="su-item-card__title" href="https://www.ebay.de/itm/123"><h3>GPU</h3></a><span class="su-item-card__price">EUR 150,00</span></div></html>'
        row=r.read_saved("ebay",body,AT)["listings"][0]
        self.assertEqual(row["offer_kind"],"purchase_mode_unknown")
        self.assertIsNone(row["price"])

    def test_missing_and_invalid_input_fail_closed(self):
        with self.assertRaises(ValueError):
            r.read_saved("facebook-marketplace",b"<html></html>",AT)
        with self.assertRaises(ValueError):
            r.read_saved("bolha",b"",AT)
        with self.assertRaises(ValueError):
            r.read_saved("bolha",b"x"*(r.MAX_BODY_BYTES+1),AT)
        with self.assertRaises(ValueError):
            r._listing(dict(url="https://example.invalid/#identity",title="GPU"))
        for price in ("NaN","-1","Infinity"):
            with self.assertRaises(ValueError):
                r._listing(dict(url="https://example.invalid/1",title="GPU",price=price,currency="EUR"))

    def test_offline_cli_aggregate_and_read_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"page.html"
            source.write_bytes(page(card()).encode())
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(r.main(["--source","bolha","--file",str(source)]),0)
            result=json.loads(out.getvalue())
            self.assertEqual(result["listing_count"],1)
            self.assertNotIn("listings",result)
            source.write_bytes(b" ")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(r.main(["--source","bolha","--file",str(source)]),2)

if __name__ == "__main__":
    unittest.main()
