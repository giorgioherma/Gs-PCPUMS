import unittest
import discovery_index as di
CUT="2026-12-16T00:00:00Z"
def record(host,title,price):
    url="https://"+host+"/v/cat/sub/m123-gpu"
    import json
    key=json.dumps([host,"id","m123"],separators=(",",":"))
    r=di.new_record(dict(key=key,source=host,listing_id="m123",url=url))
    di.observe(r,dict(url=url,retrieved_utc=CUT,observed_utc=None,evidence="fixture "+host,material=dict(title=title,price=price,currency="EUR")),di.utc(CUT))
    return key,r
class BelgianMigration(unittest.TestCase):
    def test_revision_guard_and_preserve_conflicts(self):
        old=di.verify(di.initialize())
        for host,title,price in [("www.2dehands.be","GPU","100"),("www.2ememain.be","Carte GPU","120"),("www.marktplaats.nl","NL GPU","200")]:
            k,r=record(host,title,price);old["records"][k]=r
        state=di.seal(old)
        scope=dict(source="2dehands",query="fixture",category="gpu",filters={},sort="unqualified")
        batch=dict(base_revision=state["revision"],cutoff=CUT,scope=scope,status="partial",proof="fixture",observations=[])
        with self.assertRaisesRegex(ValueError,"Reconcile legacy"):di.advance(state,batch)
        with self.assertRaises(ValueError):di.reconcile_belgian(state,"stale","fixture")
        result=di.reconcile_belgian(state,state["revision"],"fixture migration")
        new=result["index"]
        self.assertEqual(result["rekeyed"],2);self.assertEqual(len(new["records"]),2)
        key=di.identity("https://www.2ememain.be/v/cat/sub/m123-gpu")["key"]
        r=new["records"][key]
        self.assertEqual(set([r["fields"]["price"]["value"]]+r["fields"]["price"]["alternatives"]),{"100","120"})
        self.assertEqual(len(r["alias_urls"]),2);self.assertEqual(len(r["previous_identity_keys"]),2)
        self.assertEqual(r["state"],"pending");self.assertIsNone(r["evaluation"])
        self.assertEqual(len(state["records"]),3);di.verify(new)
        self.assertEqual(di.reconcile_belgian(new,new["revision"],"fixture")["index"],new)
        self.assertEqual(len(di.advance(new,dict(batch,base_revision=new["revision"]))["index"]["records"]),2)
