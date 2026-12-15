import copy
import unittest
from handoff_merge import merge_market,merge_discovery
from test_scanners import event,selection,CUT
from test_discovery_bridge import index,observation,SCOPE,LATER
import discovery_index as di

A="a"*40
B="b"*40
C="c"*40
END="2026-12-15T10:00Z"


def base():
    return dict(cutoff=CUT,start="2026-12-01",archive_revision=A,coverage=[],
                observations=[event("old")],selections=[selection("old")])


def delta(events=(),selections=(),**extra):
    return dict(cutoff=END,observations=list(events),selections=list(selections),
                coverage=[],**extra)


class MergeTests(unittest.TestCase):
    def test_exact_duplicate_and_competing_selection(self):
        old=base(); original=copy.deepcopy(old)
        new=event("new")
        s=selection("new")
        x=delta([new],[s])
        y=delta([new],[dict(s,selection_proof="other agent")])
        a=merge_market(old,[(C,y),(B,x)],END,C)
        b=merge_market(old,[(B,x),(C,y)],END,C)
        self.assertEqual(a,b)
        self.assertEqual(old,original)
        self.assertEqual(len(a["document"]["observations"]),2)
        self.assertEqual(len(a["document"]["selections"]),2)
        self.assertEqual(a["receipts"][1]["duplicate_observations"],1)
        self.assertEqual(len(a["receipts"][1]["pending_selection_conflicts"]),1)
        self.assertEqual(a["document"]["selections"][1],s)

    def test_simultaneous_conflict_is_not_silently_discarded(self):
        with self.assertRaisesRegex(ValueError,"Conflicting simultaneous"):
            merge_market(base(),[(B,delta([event("old",price="200")]))],END,C)

    def test_replacement_is_explicit_and_lease_bound(self):
        old=base()
        prior=old["selections"][0]
        proposal=dict(prior,admission_proof="reviewed improvement")
        row=dict(item="old",prior=prior,proposed=proposal)
        a=merge_market(old,[(B,delta(proposed_selection_replacements=[row]))],END,C)
        self.assertEqual(a["document"]["selections"],old["selections"])
        approved=dict(row,review_proof="independent fixture review")
        b=merge_market(old,[(B,delta(approved_selection_replacements=[approved]))],END,C)
        self.assertEqual(b["document"]["selections"],[proposal])
        with self.assertRaisesRegex(ValueError,"Stale selection"):
            merge_market(old,[(B,delta(approved_selection_replacements=[dict(approved,prior=proposal)]))],END,C)

    def test_discovery_duplicate_and_chronological_rebinding(self):
        idx=index()
        obs=observation()
        batch=dict(base_revision="stale",cutoff=LATER,scope=SCOPE,status="partial",
                   proof="fixture",observations=[obs])
        out=merge_discovery(idx,[(C,[batch]),(B,[batch])])
        self.assertEqual(len(out["index"]["records"]),len(idx["records"]))
        self.assertEqual(out["receipts"][1]["new_ids"],0)
        self.assertEqual(out["batches"][0]["base_revision"],idx["revision"])
        self.assertEqual(out["batches"][0]["cutoff"],LATER)
        self.assertFalse(any(s["last_complete"] for s in out["index"]["scopes"].values()))
