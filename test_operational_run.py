"""Operational staging uses existing engine fixtures; no market claims."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import discovery_index as di
from market_ledger import stage
from operational_run import stage_scan, verify_stage, verify_run, prepare_market, prepare_scan, history_revision
from scanners import digest
from test_discovery_bridge import index, observation, request, reviewed, proxy, KEY, KEY2, URL2, LATER, SCOPE
from test_scanners import CUT
from test_approximate_sales import active, removed, selected

A, B = "a"*40, "b"*40
HASH = {"scans/fixture.json": "1"*64}


def history():
    return dict(schema="opportunity-history-v1", records=[], aliases={})


def ledger():
    return stage(proxy(), A, B, HASH)


def doc(idx, h, l, bridge_doc, previous=None, **extra):
    return dict(base_index_revision=idx["revision"], base_history_revision=history_revision(h),
                previous_run_revision=previous["manifest"]["revision"] if previous else None,
                valuation_manifest_revision=l["manifest"]["revision"] if l else None,
                bridge_request=bridge_doc, **extra)


class OperationalRun(unittest.TestCase):
    def test_actual_route_stages_ack_and_history_together(self):
        idx, h, l = index(), history(), ledger()
        v = l["snapshot"]
        q = doc(idx, h, l, request(v, {KEY:reviewed(idx)}))
        original = copy.deepcopy((idx, h, l, q))
        out = stage_scan(idx, h, l, q, A, B, HASH)
        self.assertEqual(out["index"]["records"][KEY]["state"], "evaluated")
        self.assertEqual(out["history"]["records"][0]["routes"]["component"]["destinations"]["SI"]
                         ["approximate_context"]["provisional_net_eur"], "200")
        self.assertEqual(out["manifest"]["new_history_evaluations"], 1)
        self.assertEqual(out["index"]["scopes"], idx["scopes"])
        self.assertEqual(out["index"]["last_cutoff"], idx["last_cutoff"])
        self.assertEqual((idx, h, l, q), original)
        verify_stage(out, idx, h, l, q, A, B, HASH)
        self.assertEqual(out, stage_scan(idx, h, l, q, A, B, HASH))
        again = doc(out["index"], out["history"], l, request(v, {KEY:reviewed(idx)}), out)
        retry = stage_scan(out["index"], out["history"], l, again, A, B, HASH, out)
        self.assertEqual(retry["history"], out["history"])
        self.assertEqual(retry["manifest"]["new_history_evaluations"], 0)

    def test_cached_partial_evaluation_not_recorded_again(self):
        idx, h, l = index(), history(), ledger()
        v = l["snapshot"]
        review = reviewed(idx)
        review.pop("completion_proof")
        q = doc(idx, h, l, request(v, {KEY:review}, max_valuation_age_seconds=3600))
        out = stage_scan(idx,h,l,q,A,B,HASH)
        self.assertEqual(out["index"], idx)
        self.assertEqual(out["manifest"]["new_history_evaluations"], 1)
        q2 = doc(idx,out["history"],l,request(v,{KEY:review},cutoff=LATER,max_valuation_age_seconds=3600),out)
        second = stage_scan(idx,out["history"],l,q2,A,B,HASH,out)
        self.assertEqual(second["history"],out["history"])
        self.assertEqual(second["report"]["counts"]["work_reused"],1)
        self.assertEqual(second["report"]["results"][KEY]["evaluated_at"],CUT)
        self.assertEqual(second["manifest"]["new_history_evaluations"],0)

    def test_batch_material_change_and_cache_reuse(self):
        idx,h,l = index(observation(),observation(URL2)),history(),ledger()
        v=l["snapshot"]
        first=stage_scan(idx,h,l,doc(idx,h,l,request(v)),A,B,HASH)
        batch=dict(base_revision=idx["revision"],cutoff=LATER,scope=SCOPE,status="partial",
                   proof="fixture",observations=[observation(price="90",at=LATER,observed=LATER)])
        q=doc(idx,h,l,request(v,cutoff=LATER),first,discovery_batches=[batch])
        second=stage_scan(idx,h,l,q,A,B,HASH,first)
        self.assertEqual(second["report"]["counts"]["recognition_run"],1)
        self.assertEqual(second["report"]["counts"]["recognition_reused"],1)
        self.assertEqual(second["index"]["records"][KEY]["fields"]["price"]["value"],"90")
        self.assertEqual(second["manifest"]["pending"],2)
        bad=copy.deepcopy(q)
        bad["discovery_batches"][0]["evaluations"]=[{"key":KEY}]
        with self.assertRaises(ValueError):
            stage_scan(idx,h,l,bad,A,B,HASH,first)

    def test_stale_lease_corruption_and_failure_leave_inputs(self):
        idx,h,l=index(),history(),ledger()
        q=doc(idx,h,l,request(l["snapshot"],{KEY:reviewed(idx)}))
        for field in ("base_index_revision","base_history_revision","previous_run_revision","valuation_manifest_revision"):
            bad=dict(q,**{field:"bad"})
            with self.assertRaises(ValueError):
                stage_scan(idx,h,l,bad,A,B,HASH)
        before=copy.deepcopy((idx,h,l))
        with patch("operational_run.update_history",side_effect=RuntimeError("fixture")):
            with self.assertRaises(RuntimeError):
                stage_scan(idx,h,l,q,A,B,HASH)
        self.assertEqual((idx,h,l),before)
        good=stage_scan(idx,h,l,q,A,B,HASH)
        corrupt=copy.deepcopy(good)
        corrupt["history"]["records"].clear()
        with self.assertRaises(ValueError):
            verify_run(corrupt)
        corrupt["manifest"]["history_revision"]=history_revision(corrupt["history"])
        corrupt["manifest"]["revision"]=digest({k:v for k,v in corrupt["manifest"].items() if k!="revision"})
        with self.assertRaises(ValueError):
            verify_stage(corrupt,idx,h,l,q,A,B,HASH)

    def test_missing_valuation_preserves_work(self):
        idx,h=index(),history()
        q=doc(idx,h,None,request(None))
        out=stage_scan(idx,h,None,q,A,B,HASH)
        self.assertEqual(out["index"],idx)
        self.assertEqual(out["history"],h)
        self.assertEqual(out["manifest"]["pending"],1)

    def test_reviewed_market_input_and_source_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"evidence.json").write_text("fixture original",encoding="utf-8")
            doc=dict(cutoff=CUT,start="2026-12-01",archive_revision=A,coverage=[],
                     observations=[active("proxy","300"),removed("proxy")],selections=selected("proxy"))
            (root/"review.json").write_text(json.dumps(doc),encoding="utf-8")
            out=prepare_market(root,"review.json",["evidence.json"],A,B)
            self.assertEqual(len(out["snapshot"]["approximate_sales"]["rows"]),1)
            self.assertEqual(set(out["manifest"]["source_files"]),{"review.json","evidence.json"})
            with self.assertRaises(ValueError):
                prepare_market(root,"review.json",[],A,B)
            self.assertEqual(out,prepare_market(root,"review.json",["evidence.json"],A,B,
                             out,out["manifest"]["revision"]))

    def test_published_cache_cannot_be_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"opportunities").mkdir()
            (root/"evidence.json").write_text("fixture",encoding="utf-8")
            idx,h=index(),history()
            for name,obj in (("discovery-index.json",idx),("history.json",h)):
                (root/"opportunities"/name).write_text(json.dumps(obj),encoding="utf-8")
            q=doc(idx,h,None,request(None))
            (root/"request.json").write_text(json.dumps(q),encoding="utf-8")
            first=prepare_scan(root,"request.json",["evidence.json"],A,B,ledger_path=None)
            (root/"opportunities/current-run.json").write_text(json.dumps(
                {k:first[k] for k in ("manifest","report","comparisons")}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Stale operational input lease"):
                prepare_scan(root,"request.json",["evidence.json"],A,B,ledger_path=None)
            q["previous_run_revision"]=first["manifest"]["revision"]
            (root/"request.json").write_text(json.dumps(q),encoding="utf-8")
            second=prepare_scan(root,"request.json",["evidence.json"],A,B,ledger_path=None)
            self.assertEqual(second["report"]["counts"]["work_reused"],1)
            self.assertEqual(second["history"],h)
