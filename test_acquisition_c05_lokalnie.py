import unittest
try:from lxml import html
except ImportError:html=None
import acquisition_c05_lokalnie as a
import acquisition_lokalnie as old
CUT="2026-12-16T00:00:00Z"
UUID="12345678-1234-1234-1234-123456789abc"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class LokalnieDetail(unittest.TestCase):
    def setUp(self):
        self.route=old.route("components")
        self.row=dict(url="https://allegrolokalnie.pl/oferta/synthetic",listing_id=None,retrieved_utc=CUT,material=dict(title="RTX 3090"))
    def doc(self,label=None,title="RTX 3090",url=None):
        if label is None:label=f"<p>Oferta: <span>{UUID}</span></p>"
        return f'<html><head><link rel="canonical" href="{url or self.row["url"]}"></head><body><h1>{title}</h1>{label}</body></html>'
    def test_exact_binding_not_promotion(self):
        result=a.detail_identity(self.doc(),self.route,self.row,CUT,"fixture")
        self.assertTrue(result["binding_verified"]);self.assertEqual(result["detail_id_candidate"],UUID)
        self.assertFalse(result["automatic_promotion"]);self.assertIsNone(self.row["listing_id"])
    def test_conflicts_and_hidden(self):
        for body in (self.doc(title="Other"),self.doc(url="https://allegrolokalnie.pl/oferta/other"),self.doc(label=f"<script>Oferta: {UUID}</script>"),self.doc(label=f"<p hidden>Oferta: {UUID}</p>"),self.doc(label=f'<a href="/oferta/other"><p>Oferta: {UUID}</p></a>'),self.doc(label=f"<p>Oferta: {UUID}</p><p>Oferta: {UUID}</p>"),self.doc(label=f"<p>UUID: {UUID}</p>")):
            result=a.detail_identity(body,self.route,self.row,CUT,"fixture")
            self.assertFalse(result["binding_verified"]);self.assertIsNone(result["detail_id_candidate"])
    def test_malformed_and_wrong_time(self):
        with self.assertRaises(ValueError):a.detail_identity("",self.route,self.row,CUT,"fixture")
        with self.assertRaises(ValueError):a.detail_identity(self.doc(),self.route,self.row,"2026-12-15T00:00:00Z","fixture")
