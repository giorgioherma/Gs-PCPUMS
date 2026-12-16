import unittest
import acquisition_browser_recovery as a

class BrowserRecoveryIdentity(unittest.TestCase):
    def bakeca(self, slug="gpu", token="abc123", price="1.200,50 €", path_token="abc123"):
        return f'<div data-id="{token}"><a href="https://roma.bakeca.it/dettaglio/computer-informatica/{slug}-{path_token}"><h2>GPU</h2><strong class="text--section">{price}</strong></a></div>'

    def test_bakeca_native_id_survives_title_slug_change(self):
        for slug in ("gpu", "updated-gpu"):
            rows, stats = a.extract(self.bakeca(slug=slug), "bakeca")
            self.assertEqual((stats["parsed"], rows[0]["listing_id"], rows[0]["price"]), (1, "abc123", "1200.50"))

    def test_bakeca_identity_mismatch(self):
        self.assertEqual(a.extract(self.bakeca(path_token="different"), "bakeca")[1]["parsed"], 0)

    def test_bakeca_ambiguous_dot_price(self):
        self.assertEqual(a.extract(self.bakeca(price="12.50 €"), "bakeca")[1]["priced"], 1)
        self.assertEqual(a.extract(self.bakeca(price="12.50 €"), "bakeca")[0][0]["price"], "12.50")

    def vatera(self, price="1500", button_id="123", auction=False):
        badge = "auction-price" if auction else "fix-price"
        return f'<html><body><div class="prod-inner-container"><a class="product_link" href="https://www.vatera.hu/gpu-123.html"><h3>GPU</h3></a><span data-qv-product-id="123"></span><button data-pid="{button_id}" data-price="{price}"></button><div><span class="{badge}"></span><span class="ar">1 500 Ft</span></div></div></body></html>'

    def test_vatera_fixed_price_and_identity(self):
        self.assertEqual(a.extract(self.vatera(), "vatera")[0][0]["price"], "1500")
        self.assertEqual(a.extract(self.vatera(price="2000"), "vatera")[1]["priced"], 0)
        self.assertEqual(a.extract(self.vatera(button_id="124"), "vatera")[1]["parsed"], 0)
        self.assertEqual(a.extract(self.vatera(auction=True), "vatera")[1]["priced"], 0)

if __name__ == "__main__":
    unittest.main()
