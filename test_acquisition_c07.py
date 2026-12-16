"""Synthetic C07 regressions based on aggregate live DOM receipts (no market rows)."""
import unittest
from decimal import Decimal
from test_hwindex import CUT
import acquisition_c07_common as c
import acquisition_c07_sweclockers as s
import acquisition_c07_guloggratis as g
import acquisition_c07_huuto as h
try:
    from lxml import html
except ImportError:html=None

UUID="00000000-0000-4000-8000-000000000001"
def swe(mode="Säljes",price="1 500 kr",title="RTX 3090",path="/marknad/123-example"):
    return f'<tr class="row"><td class="classifieds-body"><h2><a href="{path}">{title}</a></h2><a class="classifieds-badge">{mode}</a></td><td class="classifieds-price">{price}</td><td class="classifieds-date"><time datetime="2026-12-14T10:00:00+01:00"></time></td></tr>'
def gg(price="1.500,50 kr.",badge="Fremhævet",title="RTX 3090",path="/annonce/"+UUID+"/example"):
    return f'<article class="relative h-full"><a class="decoration-none" href="{path}"><figure><mark>{badge}</mark></figure><header><h4>{title}</h4><p class="font-light h-5">{price}</p><p>9000 Aalborg</p></header></a></article>'
def hu(mode="Osta heti",price="1 500,50 €",title="RTX 3090",path="/kohteet/example/123",promo=""):
    return f'<div data-list-anchor="" class="relative flex flex-col"><span>{promo}</span><div class="group"><a class="flex flex-1" href="{path}"><p class="uppercase font-bold">{mode}</p><h3>{title}</h3><span class="text-lg text-blue-500 font-bold">{price}</span><span class="text-lg text-blue-500 hidden font-bold">9999 €</span></a></div></div>'

class Amount(unittest.TestCase):
    def test_strict_native_amount(self):
        for raw,cur,n in [("1 500 kr","SEK","1500"),("1.500,50 kr.","DKK","1500.50"),("1\u202f500,50 €","EUR","1500.50")]:
            self.assertEqual(c.amount(raw,cur),Decimal(n))
        for raw in ("100-200 kr","Bud 100 kr","100 kr 50 kr","0 kr","1,500 kr","100 EUR","99,999 kr","100"):
            self.assertIsNone(c.amount(raw,"SEK"))

@unittest.skipIf(html is None,"Existing optional selector dependency")
class Cards(unittest.TestCase):
    def test_sweclockers_scope_and_modes(self):
        r=s.route()
        body='<table class="classifieds"><tbody>'+swe()+swe("Köpes",path="/marknad/124-wanted")+swe("Bytes",path="/marknad/125-swap")+swe(title="Intressekoll RTX 3090",path="/marknad/126-interest")+'</tbody></table><a href="/marknad/999-carousel">other</a>'
        p,x=s.extract(body,r,CUT,"fixture")
        self.assertEqual((x["cards"],x["parsed"],x["priced"],x["wanted_excluded"]),(4,3,1,1))
        self.assertIsNone(p["observations"][0]["listing_id"])
        self.assertEqual(p["observations"][0]["material"]["price"],"1500")
        self.assertEqual(x["display_date_fields"],3)
        self.assertTrue(all(i["observed_utc"] is None for i in p["observations"]))
        self.assertFalse(r["config"]["qualified"])
    def test_guloggratis_uuid_promo_duplicate_conflict(self):
        r=g.route()
        p,x=g.extract("<main>"+gg()+gg("1.600 kr.")+gg(path="https://retailer.invalid/annonce/"+UUID)+gg(path="/annonce/not-a-uuid")+"</main>",r,CUT,"fixture")
        self.assertEqual((x["cards"],x["parsed"],x["duplicates"],x["conflicts"],x["priced"],x["marked_promoted"]),(4,1,1,1,0,1))
        self.assertEqual(p["observations"][0]["listing_id"],UUID)
        self.assertEqual(len(p["promoted_keys"]),1)
        p,x=g.extract("<main>"+gg(badge="Ny")+"</main>",r,CUT,"fixture")
        self.assertEqual(x["priced"],1);self.assertEqual(x["marked_promoted"],0)
        self.assertEqual(p["observations"][0]["material"]["price"],"1500.50")
    def test_huuto_auction_and_price_fields(self):
        r=h.route()
        p,x=h.extract(hu(promo="Nosto")+hu("Huutokauppa","100 €",path="/kohteet/auction/124")+hu("Osta tai ehdota hintaa","200 €",path="/kohteet/offer/125")+hu("unknown","500 €",path="/kohteet/other/126"),r,CUT,"fixture")
        self.assertEqual((x["cards"],x["parsed"],x["priced"],x["marked_promoted"]),(4,4,2,1))
        self.assertEqual(p["observations"][0]["material"]["price"],"1500.50")
        self.assertNotIn("price",p["observations"][1]["material"])
        self.assertEqual(p["observations"][2]["material"]["price"],"200")
        self.assertNotIn("price",p["observations"][3]["material"])
    def test_missing_and_drift_do_not_claim_empty_success(self):
        for mod in (s,g,h):
            r=mod.route("desktop")
            p,x=mod.extract("<html><body>challenge or empty</body></html>",r,CUT,"fixture")
            self.assertEqual(p["status"],"partial")
            self.assertEqual(x["parsed"],0)
            self.assertFalse(r["config"]["qualified"])
    def test_replay_and_identity_contract(self):
        import discovery_index as di
        for mod,body in [(s,'<table class="classifieds"><tbody>'+swe()+'</tbody></table>'),(g,"<main>"+gg()+"</main>"),(h,hu())]:
            r=mod.route();p,x=mod.extract(body,r,CUT,"fixture")
            index=di.initialize()
            def batch(i):
                return dict(base_revision=i["revision"],cutoff=CUT,scope=p["scope"],status="partial",proof="fixture",observations=p["observations"])
            first=di.advance(index,batch(index))["index"]
            second=di.advance(first,batch(first))["index"]
            self.assertEqual(len(first["records"]),1)
            self.assertEqual(first["records"],second["records"])
