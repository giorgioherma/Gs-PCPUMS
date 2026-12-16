import unittest
import acquisition_ebay_browse as a
CUT="2026-12-16T00:00:00Z"
class EbayBrowse(unittest.TestCase):
    def row(self,**kwargs):
        return dict({"itemId":"v1|123456789|0","itemWebUrl":"https://www.ebay.de/itm/123456789","title":"GPU","buyingOptions":["FIXED_PRICE"],"price":{"value":"123.45","currency":"EUR"}},**kwargs)
    def parse(self,*rows):return a.extract({"itemSummaries":list(rows)},a.route(),CUT,"fixture")
    def test_fixed_price(self):
        p,s=self.parse(self.row());self.assertEqual(s["priced"],1)
        self.assertEqual(p["observations"][0]["material"]["price"],"123.45")
        self.assertFalse(s["ordering_qualified"])
    def test_auction_and_ambiguous(self):
        for opts in (["AUCTION"],["AUCTION","FIXED_PRICE"],[],["BEST_OFFER"]):
            self.assertEqual(self.parse(self.row(buyingOptions=opts))[1]["priced"],0)
    def test_variation_and_identity(self):
        self.assertEqual(self.parse(self.row(itemId="v1|123456789|1"))[1]["variations_deferred"],1)
        self.assertEqual(self.parse(self.row(itemWebUrl="https://www.ebay.de/itm/999"))[1]["rejected"],1)
        self.assertEqual(self.parse(self.row(itemWebUrl="https://www.ebay.de/itm/123456789?var=1"))[1]["rejected"],1)
    def test_duplicate_conflict(self):
        self.assertEqual(self.parse(self.row(),self.row())[1]["duplicates"],1)
        self.assertEqual(self.parse(self.row(),self.row(title="Other"))[1]["parsed"],0)
        self.assertRaises(ValueError,a.extract,{},a.route(),CUT,"fixture")
