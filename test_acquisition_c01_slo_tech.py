import unittest
try:from lxml import html,etree
except ImportError:html=None
import acquisition_c01_slo_tech as a
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class SloTech(unittest.TestCase):
    def board(self,rows):
        return '<main><table><tr><th>Tema</th><th>Sporočila</th><th>Ogledi</th><th>Zadnje sporočilo</th></tr>'+rows+'</table><aside><a href="/forum/t999">RTX 5090</a></aside><a href="/forum/20/1">&gt;</a></main>'
    def test_scoped_identity_price_unknown(self):
        h=self.board('<tr><td>!</td><td><a href="/forum/t9">Pravila</a></td></tr><tr><td><a href="/forum/t123/">Prodam RTX 3090 300 EUR</a><a href="/forum/t123#reply">Reply</a></td></tr><tr><td><a href="/forum/t124">Kupim računalnik</a></td></tr>')
        p,s=a.extract(h,a.route(),CUT,"fixture")
        self.assertEqual([x["listing_id"] for x in p["observations"]],["123","124"])
        self.assertEqual(s["explicit_pinned_rules"],1);self.assertEqual(s["priced"],0)
        self.assertEqual(p["next_cursor"],"https://slo-tech.com/forum/20/1")
        self.assertFalse(s["ordering_qualified"])
    def test_duplicates_conflicts(self):
        h=self.board('<tr><td><a href="/forum/t123">RTX 3090</a></td></tr>'*2+'<tr><td><a href="/forum/t123">RTX 3080</a></td></tr>')
        p,s=a.extract(h,a.route(),CUT,"fixture")
        self.assertEqual(s["duplicates"],2);self.assertEqual(s["conflicts"],1);self.assertFalse(p["observations"])
    def test_unbound_or_invalid_html(self):
        p,s=a.extract('<aside><a href="/forum/t123">RTX 3090</a></aside>',a.route(),CUT,"fixture")
        self.assertEqual(s["broad_native_ids"],1);self.assertEqual(s["semantic_tables"],0);self.assertFalse(p["observations"])
        self.assertRaises(etree.ParserError,a.extract,"",a.route(),CUT,"fixture")
