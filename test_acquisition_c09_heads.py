import json,unittest
try:from lxml import html
except ImportError:html=None
import acquisition_c09_heads as a
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class C09(unittest.TestCase):
    def parse(self,s,body):return a.extract(body,a.route(s),CUT,"synthetic")
    def test_lajumate_binding(self):
        data={"props":{"pageProps":{"adsServer":[{"id":123,"title":"GPU","price":"1200","currency":"RON"}],"premiumAdsServer":[]}}}
        card='<a class="p-3 rounded-sm col-span-1" href="/ad/gpu-123"><h2>GPU</h2><div class="font-bold text-neutral-950 truncate">1.200 lei</div></a>'
        h='<script id="__NEXT_DATA__" type="application/json">'+json.dumps(data)+'</script>'+card
        p,s=self.parse("lajumate","<html>"+h+"</html>")
        self.assertEqual(s["parsed"],1);self.assertEqual(p["observations"][0]["material"]["price"],"1200")
        self.assertEqual(self.parse("lajumate",h.replace("1.200 lei","1.300 lei"))[1]["priced"],0)
        self.assertEqual(self.parse("lajumate",h.replace("<h2>GPU","<h2>Other"))[1]["parsed"],0)
    def test_okazii_scope(self):
        h='<div class="lising-old-li"><div class="item-title"><a href="/gpu-a123">GPU</a></div><div class="fixed-price">1.200 lei</div></div>'
        p,s=self.parse("okazii",h+'<li class="carousel-slide"><a href="/gpu-a456">GPU</a></li>')
        self.assertEqual(s["parsed"],1);self.assertEqual(s["priced"],0)
        self.assertEqual(self.parse("okazii",'<li class="carousel-slide">'+h+'</li>')[1]["parsed"],0)
    def test_vendora_price_agreement(self):
        h='<div class="grid-items-col"><a class="card-product" href="/items/abcd/gpu.html"><p class="title">GPU</p><p class="subtitle">100 €</p><span class="label-l tc-petrol-800">100 €</span></a></div>'
        p,s=self.parse("vendora",h)
        self.assertEqual(s["priced"],1);self.assertEqual(p["observations"][0]["listing_id"],"abcd")
        self.assertEqual(self.parse("vendora",h.replace(">100 €</p>",">200 €</p>"))[1]["priced"],0)
        self.assertEqual(self.parse("vendora",h+h.replace(">GPU<",">Different<"))[1]["parsed"],0)
    def test_price_currency(self):
        self.assertEqual(str(a.amount("1.234,56 Lei")[0]),"1234.56")
        self.assertIsNone(a.amount("123"));self.assertIsNone(a.amount("123 € - 200 €"))
