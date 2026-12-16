import unittest
import acquisition_browser_rendered as a

class RenderedCatalogs(unittest.TestCase):
    def lux(self, url="/annonce/gpu-1234567890123", price="1.200,50 €"):
        return f'<div class="estate-grid"><article data-testid="listing-card"><h2><a href="{url}">GPU</a></h2><span class="text-base font-bold">{price}</span></article></div>'

    def andele(self, ident="123", state="", link_id="123", price="95 €"):
        return f'<div data-role="product-card" data-id="{ident}" class="product-card {state}"><a class="product-card__link" href="/perle/{link_id}/gaming-pc/"></a><span class="product-card__price">{price}</span><a data-bind="favorites.toggle" data-id="{ident}"></a></div>'

    def test_lux_url_only_and_grouping(self):
        rows, stats = a.extract(self.lux(), "luxmaart")
        self.assertEqual(stats["parsed"], 1)
        self.assertIsNone(rows[0]["listing_id"])
        self.assertEqual(rows[0]["price"], "1200.50")
        self.assertEqual(rows[0]["identity_mode"], "url_only")
        self.assertEqual(a.extract(self.lux(url="https://other.invalid/annonce/gpu-1234567890123"), "luxmaart")[1]["parsed"], 0)

    def test_andele_catalog_and_inactive(self):
        body='<main><div data-bind="products.slideshow">'+self.andele(ident="987",link_id="987")+'</div><div data-role="catalog.results">'+self.andele()+self.andele(ident="456",link_id="456",state="inactive")+self.andele(ident="999",link_id="888")+'</div></main>'
        rows, stats = a.extract(body, "andele-mandele")
        self.assertEqual((stats["cards"], stats["parsed"], stats["inactive"], stats["rejected"]), (3,1,1,1))
        self.assertEqual(rows[0]["listing_id"], "123")
        self.assertEqual(rows[0]["title_basis"], "url_slug_hint")
        self.assertEqual(rows[0]["price"], "95")

    def test_conflicting_urls_withheld(self):
        rows, stats = a.extract('<main>'+self.lux()+self.lux(price="200 €")+'</main>',"luxmaart")
        self.assertEqual((len(rows),stats["conflicts"]),(0,1))

if __name__ == "__main__":
    unittest.main()
