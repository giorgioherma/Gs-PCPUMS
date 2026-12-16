import os
import unittest
from unittest.mock import patch, Mock
import acquisition_hourly_scan as s

class Hourly(unittest.TestCase):
    def test_priority_status_no_network(self):
        with patch.object(s.transport,"_fetch") as fetch:
            self.assertEqual(s.plan_status("bolha"),"access_method_pending")
            self.assertEqual(s.plan_status("ebay"),"transport_pending")
            self.assertEqual(s.plan_status("ebay", ebay_api=True),"api_credentials_required")
            self.assertEqual(s.scan("ebay",None)["status"],"transport_pending")
            self.assertEqual(s.plan_status("facebook-marketplace"),"access_method_pending")
            self.assertEqual(s.plan_status("wallapop-es"),"transport_pending")
            self.assertEqual(s.plan_status("ss-com"),"registered_head")
            fetch.assert_not_called()

    def test_current_head_repeats_are_emitted(self):
        page={"observations":[{"url":"https://example.invalid/item/1","listing_id":"1",
                "material":{"title":"GPU","price":"100","currency":"EUR"}}]}
        result={"pages":[page],"stats":{"parsed":1}}
        with patch.object(s.dispatch,"prepare",return_value={"entry":"fixture"}), \
             patch.object(s.transport,"_fetch",return_value=b"fixture") as fetch, \
             patch.object(s.dispatch,"parse",return_value=result):
            one=list(s.cycle(["ss-com"],None,set()))[0]
            two=list(s.cycle(["ss-com"],None,set()))[0]
        self.assertEqual(one["listings"],two["listings"])
        self.assertEqual(fetch.call_count,2)

    def test_access_denial_suspends_only_affected_source(self):
        paused=set()
        exc=s.transport.ProbeFailure("head","http_error",403)
        with patch.object(s,"scan",side_effect=[exc,{"status":"observed"}]) as scan:
            reports=list(s.cycle(["ss-com","ebay"],None,paused))
            self.assertEqual(reports[0]["status"],"failed")
            self.assertEqual(reports[1]["status"],"observed")
            self.assertEqual(list(s.cycle(["ss-com"],None,paused))[0]["status"],"paused_after_failure")
            self.assertEqual(scan.call_count,2)

    def test_ebay_second_scope_failure_preserves_first(self):
        client=Mock()
        page={"observations":[{"url":"https://www.ebay.de/itm/123","listing_id":"123","material":{"title":"GPU"}}]}
        client.head.side_effect=[(page,{"parsed":1}),s.transport.ProbeFailure("ebay_head","http_error",403)]
        paused=set()
        with patch.object(s.time,"sleep"):
            receipt=list(s.cycle(["ebay"],client,paused))[0]
        self.assertEqual(receipt["status"],"partial")
        self.assertEqual(len(receipt["listings"]),1)
        self.assertIn("ebay",paused)

    def test_ebay_missing_credentials(self):
        with patch.dict(os.environ,{},clear=True),patch.object(s,"_api_json") as network:
            with self.assertRaises(s.transport.ProbeFailure):
                s.EbayClient().head(s.ebay.route())
            network.assert_not_called()

    def test_ebay_oauth_and_scopes(self):
        app="fixture_app"; secret="fixture_secret"
        item={"itemId":"v1|123456789|0","itemWebUrl":"https://www.ebay.de/itm/123456789","title":"GPU",
              "buyingOptions":["FIXED_PRICE"],"price":{"value":"123.45","currency":"EUR"}}
        with patch.dict(os.environ,{"PCPUMS_EBAY_APP_ID":app,"PCPUMS_EBAY_CERT_ID":secret}), \
             patch.object(s.time,"sleep"),patch.object(s,"_api_json",side_effect=[
             ({"access_token":"fixture_token","expires_in":7200},"digest"),
             ({"itemSummaries":[item]},"digest"),({"itemSummaries":[item]},"digest")]) as api:
            receipt=s.scan("ebay",s.EbayClient())
            self.assertEqual(len(receipt["listings"]),2)
            self.assertNotIn("fixture_token",str(receipt))
            reqs=[a.args[0] for a in api.call_args_list]
            self.assertEqual(reqs[0].get_method(),"POST")
            self.assertEqual(reqs[0].full_url,s.TOKEN_URL)
            self.assertTrue(all(x.get_header("Authorization")=="Bearer fixture_token" for x in reqs[1:]))
            self.assertTrue(all("sort=newlyListed" in x.full_url for x in reqs[1:]))
            self.assertTrue(all(x.get_header("X-ebay-c-marketplace-id")=="EBAY_DE" for x in reqs[1:]))

if __name__=="__main__":
    unittest.main()
