import unittest
import acquisition_browser_heads as a
import acquisition_dispatch as d
import first_seen_admission as f
import discovery_index as di

STAMP="2026-12-16T17:00:00Z"

def hh(i="123", title="RTX 3090", price="€180.00", alt=None):
    return f'<a class="lcard" href="/en/inserate/{i}-fixture"><div class="lcard-img"><img alt="{alt or title}"/></div><div class="lcard-body"><span class="price">{price}</span><span style="font-weight:600;line-height:1.35">{title}</span></div></a>'

def soov(i="123", label="Müüa:", price="180€", mobile="180€", cardid=None):
    return f'<div class="item-list" id="L{cardid or i}"><h4 class="mobile-price">{mobile}</h4><div class="item-details"><h4 class="add-title"><span class="thin">{label}</span><a href="/{i}-fixture/details.html">Gaming PC</a></h4></div><h4 class="item-price">{price}</h4></div>'

def lu(i="123", price="1 200 €"):
    return f'<div class="search_result_entry"><a class="annonces_entry_link" href="sql.exe?SqlDB=bazar&amp;Sql=Annonce.phs&amp;item={i}&amp;c=31"><div class="search_result_entry_desc_title">GPU</div><div class="search_result_entry_info_price">{price}</div></a></div>'

def mal(i="123",price="€ 150.00"):
    return f'<div class="item"><div class="content"><a class="header" href="/item/details/{i}">GPU</a><div class="meta"><span class="pricerow"><span class="price">{price}</span></span></div></div></div>'

def hv(i="123",label="M:"):
    return f'<table><tr><td><span class="topictitle"><a class="topictitle" href="viewtopic.php?t={i}"><span class="gensmall">{label}</span> RTX 3090 <span class="gensmall">:: category</span></a></span></td></tr></table>'

def offline(source,*parts):
    return a.extract("<main>"+"".join(parts)+"</main>",a.route(source),STAMP,"synthetic")

def dispatched(source,*parts):
    return d.parse(d.prepare(source),("<main>"+"".join(parts)+"</main>").encode(),STAMP,"synthetic")

class BrowserHeadTests(unittest.TestCase):
    def test_hardwarehalle_dispatch_and_replay(self):
        p=dispatched("hardwarehalle",hh(),hh("124",price="€1,800.00"))
        self.assertEqual(p["parsed"],2)
        self.assertEqual(p["stats"]["priced"],2)
        self.assertEqual(p["pages"][0]["observations"][1]["material"]["price"],"1800.00")
        out=f.stage(di.initialize(),p,STAMP)
        self.assertEqual(out["screening_count"],2)
        self.assertEqual(f.stage(out["candidate_index"],p,STAMP)["screening_count"],0)
    def test_hardwarehalle_conflicts(self):
        p=dispatched("hardwarehalle",hh(),hh(price="€200.00"),hh("124",alt="Wrong"))
        self.assertEqual(p["parsed"],0)
        self.assertEqual(p["stats"]["conflicts"],1)
        self.assertEqual(p["stats"]["rejected"],1)
    def test_soov_identity_sale_and_price_checks(self):
        p=dispatched("soov",soov(),soov("124",label="Soovin osta:"),soov("125",mobile="200€"),soov("126",cardid="999"))
        self.assertEqual(p["parsed"],2)
        self.assertEqual(p["stats"]["priced"],1)
        self.assertEqual(p["stats"]["rejected"],2)
        self.assertEqual(f.stage(di.initialize(),p,STAMP)["price_unknown_count"],1)
    def test_bazar_lu_offline_only(self):
        page,stats=offline("bazar-lu",lu(),lu("124","500 € à discuter"))
        self.assertEqual(stats["parsed"],2)
        self.assertEqual(stats["priced"],1)
        self.assertEqual(page["observations"][0]["material"]["price"],"1200")
        with self.assertRaises(ValueError):d.prepare("bazar-lu")
    def test_maltapark_offline_only(self):
        page,stats=offline("maltapark",mal(),mal("124","€ 1.00"),mal("125",""))
        self.assertEqual(stats["parsed"],3)
        self.assertEqual(stats["priced"],1)
        with self.assertRaises(ValueError):d.prepare("maltapark")
    def test_hinnavaatlus_offline_only(self):
        page,stats=offline("hinnavaatlus",hv(),hv("124","O:"))
        self.assertEqual(stats["parsed"],1)
        self.assertEqual(stats["priced"],0)
        self.assertEqual(page["observations"][0]["material"]["title"],"RTX 3090")
        with self.assertRaises(ValueError):d.prepare("hinnavaatlus")
    def test_cross_origin_and_query_rejected(self):
        for href in ("https://example.com/en/inserate/123-gpu","/en/inserate/123-gpu?x=1"):
            with self.assertRaises(ValueError):a.native(href,a.route("hardwarehalle"))
        with self.assertRaises(ValueError):a.native("viewtopic.php?t=123&t=456",a.route("hinnavaatlus"))
    def test_no_unknown_price_admission(self):
        for s in a.ROUTES:
            self.assertIsNone(a.amount("€ 1",s))
            self.assertIsNone(a.amount("100 € - 200 €",s))
