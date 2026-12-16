"""Offline regression for grouped diagnostics: no HTTP access."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import acquisition_dispatch as dispatch
import acquisition_head_batch as batch
import acquisition_head_probe as probe


class BatchTests(unittest.TestCase):
    def test_registered_source_roster_without_requests(self):
        with mock.patch.object(probe, "execute", side_effect=AssertionError("network")):
            self.assertEqual(len(dispatch.sources()), 35)
            self.assertEqual(batch.main(["--list"]), 0)

    def test_dry_run_does_not_execute(self):
        with mock.patch.object(probe, "execute", side_effect=AssertionError("network")) as execute:
            report = batch.audit(["ss-com", "bazos-cz"], Path("unused"))
        self.assertEqual(report["requested_count"], 2)
        self.assertEqual(report["mode"], "dry_run")
        self.assertEqual(report["attempted_count"], 0)
        self.assertEqual(report["ordering_qualified_count"], 0)
        execute.assert_not_called()

    def test_requires_finite_unique_explicit_sources(self):
        for raw in ("", "ss-com,ss-com", "SS-COM", ",ss-com",
                    "ss-com,", ",".join(["ss-com"] * 7)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                batch.names(raw)
        self.assertEqual(batch.names("ss-com, bazos-cz"), ["ss-com", "bazos-cz"])

    def test_fails_closed_for_unregistered_or_held_source(self):
        with mock.patch.object(probe, "execute", side_effect=AssertionError("network")) as fetch:
            for source in ("ebay", "bolha", "facebook-marketplace", "hardwarehalle", "unknown"):
                with self.subTest(source=source), self.assertRaises(ValueError):
                    batch.preflight(["ss-com", source])
            fetch.assert_not_called()

    def test_same_origin_rejected_before_probe(self):
        a = dispatch.prepare("ss-com")
        with mock.patch.object(dispatch, "prepare", return_value=a):
            with self.assertRaises(ValueError):
                batch.preflight(["ss-com", "bazos-cz"])

    def test_one_success_one_denial_without_retry(self):
        attempts = []
        sleeps = []
        def execute(source, state_dir):
            attempts.append(source)
            if source == "bazos-cz":
                raise probe.ProbeFailure("head", "http_error", 403)
            return {"current_utc": "2026-12-16T13:00:00Z",
                    "current_count": 32, "initial_head_only": True}
        with tempfile.TemporaryDirectory() as td, mock.patch.object(probe, "execute", side_effect=execute):
            report = batch.audit(["ss-com", "bazos-cz"], Path(td), run=True, sleeper=sleeps.append)
        self.assertEqual(attempts, ["ss-com", "bazos-cz"])
        self.assertEqual(sleeps, [batch.BETWEEN_ORIGINS_SECONDS])
        self.assertEqual(report["successful_count"], 1)
        self.assertEqual(report["failed_count"], 1)
        self.assertEqual(report["results"][1]["http_status"], 403)
        self.assertFalse(report["results"][1]["ordering_qualified"])
        self.assertFalse(report["production_enabled"])

    def test_per_source_parser_exception_isolated(self):
        def execute(source, directory):
            if source == "ss-com":
                raise ValueError("a title or user detail that must not be echoed")
            return {"current_utc": "2026-12-16T13:00:00Z",
                    "current_count": 25, "unseen_identity_count": 1,
                    "price_changed_count": 0, "material_changed_count": 0,
                    "prior_nonpromoted_anchor_seen": True}
        with mock.patch.object(probe, "execute", side_effect=execute):
            report = batch.audit(["ss-com", "bazos-cz"], Path("unused"), run=True,
                                 sleeper=lambda t: None)
        self.assertEqual(report["failed_count"], 1)
        self.assertEqual(report["successful_count"], 1)
        self.assertEqual(report["results"][0]["error"], "ValueError")
        self.assertNotIn("a title", json.dumps(report))
        self.assertEqual(report["results"][1]["unseen_identities"], 1)
        self.assertFalse(report["results"][1]["publication_verified"])

    def test_no_implicit_run_from_cli(self):
        with mock.patch.object(probe, "execute", side_effect=AssertionError("network")) as execute:
            self.assertEqual(batch.main(["--sources", "ss-com"]), 0)
            self.assertEqual(batch.main(["--sources", "ss-com,ss-com", "--run"]), 2)
            execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
