import unittest
try:from lxml import html,etree
except ImportError:html=None
import acquisition_c01_slo_tech as a
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class SloTech(unittest.TestCase):
    def board(self,rows):
        # Live aggregate selector shape only; synthetic text and identities.
        head='<tr><th>Tema</th><th>Sporočila</th><th>Ogledi</th><th>Zadnje sporočilo</th></tr>'
        return '<div id="content"><table class="forums"><tbody>'+head+rows+head+'</tbody></table><aside><a href="/forum/t999#reply">RTX 5090</a></aside><a href="/forum/20/1">&gt;</a></div>'
    def row(self,id,title,cls="",fragment="#reply"):
        return f'<tr class="{cls}"><td class="name"><h3><a href="/forum/t{id}{fragment}">{title}</a></h3></td><td><a href="/forum/t{id}#last">Latest reply</a></td></tr>'
    def test_scoped_fragment_identity_price_unknown(self):
        h=self.board(self.row(9,"Pravila","sticky")+self.row(123,"Prodam RTX 3090 300 EUR")+self.row(124,"Kupim računalnik")+self.row(125,"Pinned item","sticky"))
        p,s=a.extract(h,a.route(),CUT,"fixture")
        self.assertEqual([x["listing_id"] for x in p["observations"]],["123","124","125"])
        self.assertEqual(p["observations"][0]["url"],"https://slo-tech.com/forum/t123")
        self.assertEqual(s["fragment_title_anchors"],4);self.assertEqual(s["explicit_pinned_rules"],1)
        self.assertEqual(s["marked_promoted"],1);self.assertEqual(s["priced"],0)
        self.assertEqual(p["next_cursor"],"https://slo-tech.com/forum/20/1")
        self.assertFalse(s["ordering_qualified"])
    def test_duplicates_conflicts(self):
        h=self.board(self.row(123,"RTX 3090")*2+self.row(123,"RTX 3080"))
        p,s=a.extract(h,a.route(),CUT,"fixture")
        self.assertEqual(s["duplicates"],2);self.assertEqual(s["conflicts"],1);self.assertFalse(p["observations"])
    def test_unbound_or_invalid_html(self):
        p,s=a.extract('<aside><a href="/forum/t123">RTX 3090</a></aside>',a.route(),CUT,"fixture")
        self.assertEqual(s["broad_native_ids"],1);self.assertEqual(s["semantic_tables"],0);self.assertFalse(p["observations"])
        self.assertRaises(etree.ParserError,a.extract,"",a.route(),CUT,"fixture")
    def test_reject_query_and_foreign_host(self):
        h=self.board(self.row(123,"RTX 3090",fragment="?x=1#reply")+self.row(124,"GPU").replace('/forum/t124#reply','https://foreign.invalid/forum/t124#reply'))
        p,s=a.extract(h,a.route(),CUT,"fixture")
        self.assertEqual(s["rejected"],2);self.assertFalse(p["observations"])
