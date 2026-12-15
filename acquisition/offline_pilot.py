"""Synthetic extraction/worker compatibility check against a READ-ONLY private checkout.

This never fetches a marketplace, publishes output, or records synthetic rows
as market evidence. Only a labelled verification receipt is written.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from scrapy.http import HtmlResponse

from acquisition.bug_hr import config, extract, scope
from acquisition.core import Journal, atomic, now, plan
import discovery_index as di
import hybrid_storage as hs
from incremental_lookup import Lookup
from market_ledger import load_bundle, verify_bundle
from operational_run import stage_scan, verify_stage, verify_run
from opportunity_input import prepare


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    root = args.data_root.resolve()
    code = Path(__file__).resolve().parent.parent
    index = json.loads((root / "opportunities/discovery-index.json").read_text())
    history = json.loads((root / "opportunities/history.json").read_text())
    previous = dict(json.loads((root / "opportunities/current-run.json").read_text()), index=index, history=history)
    verify_run(previous)
    ledger = load_bundle(root / "ledger/current/markets")
    lm = verify_bundle(ledger, root)
    pointer = json.loads((root / "opportunities/hybrid-pointer.json").read_text())
    paths = [root / "opportunities" / name for name in (
        "discovery-index.json", "history.json", "current-run.json", "hybrid-pointer.json")]
    paths += list((root / "ledger/current/markets").rglob("*"))
    before = {str(p.relative_to(root)): sha(p) for p in paths if p.is_file()}
    source_commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    engine_commit = subprocess.check_output(["git", "-C", str(code), "rev-parse", "HEAD"], text=True).strip()
    profile = json.loads((code / "acquisition/bug_hr.json").read_text())
    fixture = code / "fixtures/acquisition/bug-board.html"
    expected = json.loads(fixture.with_name("bug-board.expected.json").read_text())
    cutoff = now()
    with tempfile.TemporaryDirectory() as temp:
        store = hs.DirectoryObjects(Path(temp) / "objects")
        manifest, _ = hs.stage(index, previous["report"], store.put, store.get)
        lookup = Lookup(Path(temp) / "lookup.sqlite")
        try:
            lookup.refresh(manifest, store.get, None)
            journal = Journal(Path(temp) / "journal.json", scope(profile), config(profile), manifest["revision"])
            page = extract(HtmlResponse(profile["entry"], body=fixture.read_bytes(), encoding="utf-8"),
                           profile, cutoff, "SYNTHETIC contract fixture sha256:" + sha(fixture))
            assert [r["listing_id"] for r in page["observations"]] == expected["listing_ids"]
            assert [r["material"]["title"] for r in page["observations"]] == expected["titles"]
            journal.append(page)
            planned = plan(journal, manifest, store.get, lookup, cutoff)
            batch = planned["batch"]
            document = dict(schema="reviewed-opportunity-input-v1", pointer_revision=pointer["revision"],
                valuation_manifest_revision=lm["revision"],
                bridge_request=dict(cutoff=cutoff, valuation_revision=lm["snapshot_revision"],
                                    reviews={}, image_reviews={}, compact_deferred_cache=True),
                discovery_batches=[batch])
            request = prepare(root, document, ledger)
            hashes = {"SYNTHETIC-fixture-not-market-evidence": sha(fixture)}
            staged = stage_scan(index, history, ledger, request, source_commit, engine_commit, hashes, previous)
            verify_stage(staged, index, history, ledger, request, source_commit, engine_commit, hashes, previous)
            # A second identical execution must reproduce all bytes/revisions.
            assert staged == stage_scan(index, history, ledger, request, source_commit, engine_commit, hashes, previous)
            assert staged["history"] == history
            assert len(staged["index"]["records"]) == len(index["records"]) + 2
            assert staged["index"]["scopes"][di.scope_key(scope(profile))]["last_complete"] is None
            receipt = dict(schema="acquisition-offline-verification-v1", synthetic=True,
                cutoff=cutoff, engine_commit=engine_commit, private_base_commit=source_commit,
                base_index_revision=index["revision"], valuation_manifest_revision=lm["revision"],
                fixture_sha256=sha(fixture), fixture_topic_occurrences=len(page["observations"]),
                fixture_unique_identities=page["extraction"]["unique_identities"],
                fixture_correct_identities=len(set(expected["listing_ids"])),
                fixture_correct_titles=len(expected["titles"]),
                base_identity_count=len(index["records"]), isolated_synthetic_identity_count=len(staged["index"]["records"]),
                replay_identical=True, history_unchanged=True, qualified_checkpoint=False,
                live_requests=0, live_records=0, actual_extraction_accuracy=None,
                actual_marketplace_coverage=None, reason="Live pilot blocked by published environment network policy",
                staged_index_revision=staged["index"]["revision"], staged_run_revision=staged["manifest"]["revision"])
        finally:
            lookup.close()
    assert before == {str(p.relative_to(root)): sha(p) for p in paths if p.is_file()}
    receipt["production_files_unchanged"] = True
    atomic(args.receipt, receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
