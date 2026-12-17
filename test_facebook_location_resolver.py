import json
import tempfile
import unittest
from pathlib import Path
from facebook_location_resolver import read_har, resolve


def registry():
    return {"enabled": False, "scopes": [
        {"country": "DE", "city": "Berlin", "native_location_id": None, "status": "unqualified"},
        {"country": "PL", "city": "Warsaw", "native_location_id": None, "status": "unqualified"},
    ]}


class ResolverTests(unittest.TestCase):
    def test_exact_country_and_alias(self):
        r = registry()
        self.assertEqual(resolve(r, [("hash", {("berlin", "connecticut", "999"),
            ("berlin", "germany", "123"), ("warszawa", "poland", "456")}, {"berlin", "456"})]), [])
        self.assertEqual([s["native_location_id"] for s in r["scopes"]], ["123", "456"])
        self.assertEqual(r["scopes"][0]["captured_route_path"], "/marketplace/berlin/")
        self.assertEqual(r["scopes"][1]["captured_route_path"], "/marketplace/456/")
        self.assertFalse(r["enabled"])
        self.assertEqual(r["scopes"][0]["status"], "unqualified")

    def test_no_id_from_route_alone(self):
        r = registry()
        resolve(r, [("hash", set(), {"berlin", "123"})])
        self.assertIsNone(r["scopes"][0]["native_location_id"])
        self.assertNotIn("captured_route_path", r["scopes"][0])

    def test_conflict_preserves_existing(self):
        r = registry()
        r["scopes"][0]["native_location_id"] = "123"
        self.assertEqual(resolve(r, [("hash", {("berlin", "germany", "456")}, {"456"})]), [("DE", "Berlin")])
        self.assertEqual(r["scopes"][0]["native_location_id"], "123")

    def test_capture_filters(self):
        def entry(url, response):
            return {"request": {"url": url, "method": "POST"}, "response": {"status": 200,
                    "content": {"text": json.dumps(response)}}}
        def node(address, subtitle, pid):
            return {"node": {"single_line_address": address, "subtitle": subtitle, "page": {"id": pid}}}
        data = {"data": {"city_street_search": {"street_results": {"edges": [
            node("Berlin, Germany", "City", "123"), node("Berlin, Germany", "District", "456"),
            node("Berlin", "City", "789")]}}}}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sample.har"
            p.write_text(json.dumps({"log": {"entries": [
                entry("https://www.facebook.com/api/graphql/", data),
                entry("https://evil.example/api/graphql/", data),
                entry("https://www.facebook.com/ajax/bulk-route-definitions/", {"payload": {"payloads": {
                    "/marketplace/123/search/?q=x": {"result": {"type": "x"}},
                    "/marketplace/456/search/": {"error": True, "result": {"type": "x"}},
                    "/marketplace/item/888/": {"result": {"type": "x"}}}}})]}}))
            _, candidates, routes = read_har(p)
            self.assertEqual(candidates, {("berlin", "germany", "123")})
            self.assertEqual(routes, {"123"})

    def test_idempotent(self):
        r = registry()
        captures = [("hash", {("berlin", "germany", "123")}, {"berlin"})]
        resolve(r, captures)
        before = json.dumps(r)
        resolve(r, captures)
        self.assertEqual(before, json.dumps(r))


if __name__ == "__main__":
    unittest.main()
