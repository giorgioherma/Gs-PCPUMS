import unittest
from unittest.mock import patch
from test_hybrid_runtime import RuntimeTests
from opportunity_input import prepare
from hybrid_runtime import INDEX,CACHE
from test_discovery_bridge import request,LATER
from copy import deepcopy


class OpportunityInputTests(RuntimeTests):
    def input(self):
        return dict(schema="reviewed-opportunity-input-v1",pointer_revision=self.pointer["revision"],
                    valuation_manifest_revision=self.l["manifest"]["revision"],
                    bridge_request=request(self.l["snapshot"],cutoff=LATER),discovery_batches=[])

    def test_prepare_pins_authoritative_base(self):
        self.write(INDEX,self.run["index"])
        self.write(CACHE,{k:self.run[k] for k in ("manifest","report","comparisons")})
        with patch("opportunity_input.verify_bundle",return_value=self.l["manifest"]):
            d=self.input(); out=prepare(self.root,d,self.l)
            self.assertEqual(out["base_index_revision"],self.run["index"]["revision"])
            self.assertEqual(out["previous_run_revision"],self.run["manifest"]["revision"])
            bad=deepcopy(d); bad["pointer_revision"]="stale"
            with self.assertRaisesRegex(ValueError,"Stale"): prepare(self.root,bad,self.l)
            bad=deepcopy(d); bad["valuation_manifest_revision"]="stale"
            with self.assertRaisesRegex(ValueError,"Stale"): prepare(self.root,bad,self.l)
