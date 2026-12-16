import unittest
import acquisition_dispatch as d
import acquisition_bazar_sk as a
import first_seen_admission as f
import discovery_index as di
STAMP="2026-12-16T16:40:53Z"
def card(i="12345678",title="RTX 3090",price="180 €",extra=""):
    return f'<div class="hmr-col"><div class="hmr-card"><a href="/{i}-fixture/"><img/></a></div><div class="hmr-card-desc"><h2 class="offer-title title"><a href="/{i}-fixture/">{title}</a></h2><div class="subtitle">fixture</div><div class="price">{price}</div>{extra}</div></div>'
def parse(*cards):
    return d.parse(d.prepare("bazar-sk"),("<main>"+"".join(cards)+"</main>").encode(),STAMP,"synthetic")
class BazarSk(unittest.TestCase):
    def test_native_and_first_seen(self):
        p=parse(card(),card("12345679",price="Dohodou"))
        self.assertEqual(p["parsed"],2)
        self.assertEqual(p["stats"]["priced"],1)
        out=f.stage(di.initialize(),p,STAMP)
        self.assertEqual(out["screening_count"],2)
        self.assertEqual(out["price_unknown_count"],1)
        self.assertEqual(f.stage(out["candidate_index"],p,STAMP)["screening_count"],0)
    def test_conflicts_and_placeholder(self):
        p=parse(card(),card(price="200 €"),card("12345679",price="1 €"),
                card("12345680",extra='<a href="/12345681-other/">conflict</a>'))
        self.assertEqual(p["parsed"],1)
        self.assertEqual(p["stats"]["conflicts"],1)
        self.assertEqual(p["stats"]["rejected"],1)
        self.assertEqual(p["stats"]["priced"],0)
    def test_price_shapes(self):
        self.assertEqual(a.fixed_price("1 200,50 €"),"1200.50")
        for value in ("1 €","0 €","100","100 € dohodou","100-200 €","100 € 20 €"):
            self.assertIsNone(a.fixed_price(value))
