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

    def test_desktop_scope_and_shared_identity_replay(self):
        plan=d.prepare("bazar-sk","desktop")
        self.assertEqual(plan["scope"]["category"],"desktop")
        self.assertEqual(plan["entry"],"https://pocitace.bazar.sk/pc-zostavy/predaj/")
        body=("<main>"+card(title="Gaming PC RTX 3090")+card("12345679",title="Gaming PC RTX 4070")+"</main>").encode()
        parsed=d.parse(plan,body,STAMP,"synthetic desktop")
        self.assertEqual(parsed["scope_kind"],"desktop")
        base=f.stage(di.initialize(),parse(card()),STAMP)["candidate_index"]
        out=f.stage(base,parsed,STAMP)
        self.assertEqual(out["screening_count"],1)
        self.assertEqual(len(out["candidate_index"]["records"]),2)
        self.assertEqual(len(out["candidate_index"]["scopes"]),2)
        self.assertEqual(f.stage(out["candidate_index"],parsed,STAMP)["screening_count"],0)
        del parsed["scope_kind"]
        with self.assertRaises(ValueError):f.stage(base,parsed,STAMP)
    def test_only_pinned_alternate_scope(self):
        for source,scope in (("hardwarehalle","desktop"),("bazar-sk","other")):
            with self.assertRaises(ValueError):d.prepare(source,scope)
    def test_new_routes_windows_only_before_fetch(self):
        import acquisition_head_probe as probe
        from unittest import mock
        from pathlib import Path
        with mock.patch.object(probe.sys,"platform","linux"), mock.patch.object(probe,"_fetch",side_effect=AssertionError("network")):
            for source,scope in (("hardwarehalle",None),("bazar-sk",None),("bazar-sk","desktop")):
                with self.assertRaises(probe.ProbeFailure) as caught:probe.execute(source,Path("unused"),scope_kind=scope)
                self.assertEqual(caught.exception.kind,"windows_local_only")

    def test_desktop_and_component_state_are_separate(self):
        import acquisition_head_probe as probe
        from unittest import mock
        import tempfile,json
        from pathlib import Path
        body=("<main>"+card(title="Gaming PC RTX 3090")+"</main>").encode()
        with tempfile.TemporaryDirectory() as td, mock.patch.object(probe.sys,"platform","win32"), mock.patch.object(probe,"_fetch",return_value=body) as fetch:
            state=Path(td)
            first=probe.execute("bazar-sk",state)
            second=probe.execute("bazar-sk",state,scope_kind="desktop")
            self.assertTrue(first["initial_head_only"])
            self.assertTrue(second["initial_head_only"])
            self.assertEqual(fetch.call_count,2)
            self.assertTrue(all(call.kwargs["strict_policy"] for call in fetch.call_args_list))
            self.assertNotEqual(json.loads((state/"bazar-sk.json").read_text())["scope_sha256"],json.loads((state/"bazar-sk-desktop.json").read_text())["scope_sha256"])
            receipt=next((state/"receipts").glob("bazar-sk-desktop-*.json"))
            self.assertEqual(json.loads(receipt.read_text())["scope_kind"],"desktop")
