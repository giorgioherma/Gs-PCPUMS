"""Offline structural and local integration evidence, not marketplace observations."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import acquisition_dispatch as d
import acquisition_head_probe as p
import acquisition_head_batch as batch
import source_identity_audit as a

STAMP = "2026-12-16T08:00:00Z"


def ss_card(code, ident, selection):
    href = "/msg/lv/electronics/computers/completing-pc/video/" + code + ".html"
    return f'<tr id="tr_{ident}"><td><input type="checkbox" name="mid[]" id="ch_{selection}" value="{selection}"/></td><td class="msg2"><div class="d1"><a class="am" id="a_{ident}" href="{href}">RTX 3090</a></div></td><td class="msga2-o pp6">180 €</td></tr>'


class IdentityAuditTests(unittest.TestCase):
    def ss(self):
        return ("<table>" + ss_card("abcde", "987654321", "987654321")
                + ss_card("abcdf", "987654322", "987654323") + "</table>").encode()

    def test_ss_bindings_no_raw_values_and_no_promotion(self):
        plan = d.prepare("ss-com")
        body = self.ss()
        out = a.inspect(plan, d.parse(plan, body, STAMP, "fixture"), body)
        self.assertEqual(out["parsed_count"], 2)
        self.assertEqual(out["matched_url_count"], 2)
        self.assertEqual(out["binding_counts"]["anchor.id and card.id numeric agreement"], 2)
        self.assertEqual(out["binding_counts"]["card.id and selection.value numeric agreement"], 1)
        self.assertEqual(out["native_id_count"], 0)
        self.assertFalse(out["identity_qualified"])
        for secret in ("987654321", "abcde.html", "RTX 3090"):
            self.assertNotIn(secret, json.dumps(out))

    def test_same_fetch_and_aggregate_receipt(self):
        with tempfile.TemporaryDirectory() as td, patch.object(p, "_fetch", return_value=self.ss()) as fetch:
            result = p.execute("ss-com", Path(td), identity_audit=True)
            fetch.assert_called_once()
            self.assertEqual(result["identity_audit"]["parsed_count"], 2)
            receipt = next((Path(td) / "receipts").glob("*.json"))
            self.assertEqual(json.loads(receipt.read_text())["identity_audit"], result["identity_audit"])
            self.assertNotIn("987654321", receipt.read_text())

    def test_group_passes_option_without_extra_requests(self):
        def fake(source, directory, identity_audit=False):
            self.assertTrue(identity_audit)
            return dict(current_utc=STAMP,current_count=2,identity_audit={"source":source})
        with patch.object(p, "execute", side_effect=fake) as execute:
            report = batch.audit(["ss-com","sweclockers"], Path("unused"), run=True,
                                 sleeper=lambda t:None, identity_audit=True)
            self.assertEqual(execute.call_count, 2)
            self.assertEqual(report["results"][1]["identity_audit"]["source"], "sweclockers")

    def test_unsupported_source_preflight(self):
        with patch.object(p,"_fetch",side_effect=AssertionError("network")), self.assertRaises(ValueError):
            p.execute("bazos-cz",Path("unused"),identity_audit=True)
        with patch.object(p,"execute",side_effect=AssertionError("network")), self.assertRaises(ValueError):
            batch.audit(["ss-com","bazos-cz"],Path("unused"),run=True,identity_audit=True)

    def test_sweclockers_and_lokalnie_bindings(self):
        from test_acquisition_c07 import swe
        from test_acquisition_lokalnie import Lokalnie
        for source, body in (
            ("sweclockers", '<table class="classifieds"><tbody>'+swe()+'</tbody></table>'),
            ("allegro-lokalnie", Lokalnie().head(Lokalnie().card()))):
            plan=d.prepare(source)
            raw=body.encode()
            out=a.inspect(plan,d.parse(plan,raw,STAMP,"fixture"),raw)
            self.assertEqual(out["matched_url_count"],1,out)
            self.assertEqual(out["native_id_count"],0)
            self.assertFalse(out["identity_qualified"])
