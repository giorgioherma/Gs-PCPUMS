import unittest
try:from lxml import html
except ImportError:html=None
import acquisition_c08_ss as a
import discovery_index as di

CUT="2026-12-16T00:00:00Z"
URL="/msg/lv/electronics/computers/completing-pc/video/abcde.html"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class SS(unittest.TestCase):
    def row(self,title="RTX 3090",price="1,550 €",url=URL):
        return f'<tr><td><a href="{url}"><img/></a></td><td class="msg2"><div class="d1"><a class="am" href="{url}">{title}</a></div></td><td class="msga2-o pp6">{price}</td></tr>'
    def parse(self,rows):
        return a.extract("<table>"+rows+"</table>",a.route(),CUT,"fixture")
    def test_native_scope_and_amount(self):
        p,s=self.parse(self.row())
        self.assertEqual(s["parsed"],1);self.assertEqual(s["priced"],1)
        row=p["observations"][0]
        self.assertEqual(row["material"]["price"],"1550")
        self.assertEqual(row["material"]["currency"],"EUR")
        self.assertIsNone(row["listing_id"]);self.assertIsNone(row["observed_utc"])
        self.assertEqual(di.identity(row["url"])["source"],p["scope"]["source"])
        self.assertFalse(s["ordering_qualified"])
    def test_nonfixed_and_hidden(self):
        for price in ["8 € - 9 €","8,85 €","<span hidden>123 €</span>","<del>5 €</del>"]:
            self.assertEqual(self.parse(self.row(price=price))[1]["priced"],0)
        self.assertEqual(self.parse(self.row(title="Pērku RTX 3090"))[1]["priced"],0)
        self.assertEqual(a.amount("8.85 €"),"8.85")
    def test_duplicate_conflicting_identity(self):
        self.assertEqual(self.parse(self.row()*2)[1]["duplicates"],1)
        p,s=self.parse(self.row()+self.row(price="100 €"))
        self.assertEqual(s["conflicts"],1);self.assertFalse(p["observations"])
    def test_foreign_and_unscoped(self):
        p,s=self.parse(self.row(url="https://foreign.invalid"+URL))
        self.assertEqual(s["rejected"],1)
        p,s=a.extract('<aside><a href="'+URL+'">RTX 5090</a></aside>',a.route(),CUT,"fixture")
        self.assertEqual(s["parsed"],0);self.assertFalse(p["exhausted"])
