"""Compose existing scanners into checked, offline publication candidates.

The caller supplies reviewed evidence and performs guarded Git publication.
No collection, scheduling, network access, price admission rules or notifications.
"""
import argparse
import copy
import json
from pathlib import Path

import discovery_index as di
import discovery_bridge as bridge
from deal_history import SCHEMA as HISTORY_SCHEMA, update as update_history
from market_ledger import commit_id, file_path, load_bundle, source_hashes, stage, verify_bundle
from scanners import digest, market, verify
from tracking import utc

SCHEMA = "opportunity-run-v1"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_reviewed(root, path, evidence_paths):
    """Bind the normalized review input and its named evidence to exact bytes.

    The caller reviews provenance, not this hash function. Nothing is inferred
    from archive filenames, cached listings, or the absence of a field.
    """
    if not evidence_paths or path in evidence_paths:
        raise ValueError("Explicit reviewed evidence files required")
    hashes = source_hashes(root, [path, *evidence_paths])
    return read_json(file_path(root, path)), hashes


def prepare_market(root, document_path, evidence_paths, source_commit, engine_commit,
                   previous=None, expected_previous_revision=None,
                   reviewed_losses=None, correction_proof=None,
                   hwindex_path=None, hwindex_observed_utc=None, hwindex_targets_path=None):
    doc, hashes = load_reviewed(root, document_path, evidence_paths)
    commit_id(doc["archive_revision"])
    if hwindex_path is not None:
        from hwindex import normalize
        if "hwindex" in doc or not hwindex_observed_utc:
            raise ValueError("Provide one HWIndex input with actual observation time")
        paths = [hwindex_path] + ([hwindex_targets_path] if hwindex_targets_path else [])
        if not all(p in hashes for p in paths):
            raise ValueError("HWIndex export and target inputs must be explicitly pinned evidence")
        raw = file_path(root, hwindex_path).read_bytes()
        targets = read_json(file_path(root, hwindex_targets_path)) if hwindex_targets_path else None
        doc["hwindex"] = normalize(raw, hwindex_observed_utc, targets)
        if doc["hwindex"]["source_sha256"] != hashes[hwindex_path]:
            raise ValueError("HWIndex source changed during import")
    elif hwindex_observed_utc or hwindex_targets_path:
        raise ValueError("HWIndex export path required")
    elif previous is not None and "hwindex" not in doc and "hwindex" in previous["snapshot"]:
        # Preserve the last valid aggregate through unrelated ledger refreshes.
        # Its original source date, observed timestamp and digest never advance.
        verify_bundle(previous)
        doc["hwindex"] = copy.deepcopy(previous["snapshot"]["hwindex"])
    snapshot = market(doc)
    verify(snapshot)
    bundle = stage(snapshot, source_commit, engine_commit, hashes, previous,
                   expected_previous_revision, reviewed_losses, correction_proof)
    # A same-input retry may return a prior manifest; its source bytes must
    # still be verifiable at the pinned checkout.
    verify_bundle(bundle, root)
    return bundle


def history_revision(history):
    if (history.get("schema") != HISTORY_SCHEMA or not isinstance(history.get("records"), list)
            or not isinstance(history.get("aliases"), dict)):
        raise ValueError("Invalid history schema")
    return digest(history)


def verify_run(run):
    if set(run) != {"index", "history", "report", "comparisons", "manifest"}:
        raise ValueError("Invalid opportunity run bundle")
    m = run["manifest"]
    if m.get("schema") != SCHEMA or m.get("revision") != digest({k:v for k,v in m.items() if k != "revision"}):
        raise ValueError("Invalid run manifest")
    commit_id(m["source_commit"])
    commit_id(m["engine_commit"])
    di.verify(run["index"])
    bridge.verify_report(run["report"])
    r = run["report"]
    if (m["index_revision"] != run["index"]["revision"] or
            m["history_revision"] != history_revision(run["history"]) or
            m["report_revision"] != r["revision"] or
            m["comparison_revision"] != digest(run["comparisons"]) or
            m["evaluated_base_revision"] != r["base_revision"] or
            m["valuation_revision"] != r["valuation_revision"] or
            m["cutoff"] != r["cutoff"]):
        raise ValueError("Run output does not match manifest")
    if run["history"].get("last_evaluation_utc") and utc(run["history"]["last_evaluation_utc"]) > utc(m["cutoff"]):
        raise ValueError("History later than run")
    return m


def stage_scan(index, history, ledger, request, source_commit, engine_commit,
               hashes, previous=None):
    """Stage discovery batches, reviewed evaluations and history as one unit.

    Existing final acknowledgements are independently recomputed by bridge.apply.
    Cached or partial work remains visible; never refresh its observation time.
    The input index/history are not modified, even on a failed history update.
    """
    di.verify(index)
    hrev = history_revision(history)
    source_commit, engine_commit = commit_id(source_commit), commit_id(engine_commit)
    lm = verify_bundle(ledger) if ledger is not None else None
    old = verify_run(previous) if previous is not None else None
    if (request["base_index_revision"] != index["revision"] or
            request["base_history_revision"] != hrev or
            request["previous_run_revision"] != (old["revision"] if old else None) or
            request["valuation_manifest_revision"] != (lm["revision"] if lm else None)):
        raise ValueError("Stale operational input lease")
    if old and (old["index_revision"] != index["revision"] or old["history_revision"] != hrev):
        raise ValueError("Published run and current state differ; reconcile first")
    doc = request["bridge_request"]
    cutoff = utc(doc["cutoff"])
    if old and cutoff < utc(old["cutoff"]):
        raise ValueError("Operational cutoff regressed")
    if history.get("last_evaluation_utc") and cutoff < utc(history["last_evaluation_utc"]):
        raise ValueError("History cutoff regressed")
    if not hashes or not isinstance(hashes, dict):
        raise ValueError("Reviewed input manifest required")
    working = copy.deepcopy(index)
    for batch in request.get("discovery_batches", []):
        if batch.get("evaluations"):
            raise ValueError("Discovery cannot bypass reviewed acknowledgements")
        if utc(batch["cutoff"]) > cutoff:
            raise ValueError("Discovery batch after run cutoff")
        working = di.advance(working, batch)["index"]
    snapshot = ledger["snapshot"] if ledger else None
    report = bridge.run(working, snapshot, doc, previous["report"] if previous else None)
    staged_index = bridge.apply(working, snapshot, doc, report)
    # Do not feed old cached partial evaluations into history as a new event.
    # Combine only actual reviewed opportunities at this evaluation cutoff.
    old_results = previous["report"]["results"] if previous else {}
    candidates = []
    for key, result in sorted(report["results"].items()):
        opp = result.get("opportunity")
        if not opp or result.get("evaluated_at") != doc["cutoff"]:
            continue
        if result == old_results.get(key):
            continue
        if (utc(opp["cutoff"]) != cutoff or opp["valuation_revision"] != report["valuation_revision"]
                or opp["archive_revision"] != working["revision"] or len(opp["candidates"]) != 1
                or opp["candidates"][0]["item"] != key):
            raise ValueError("Opportunity not bound to current review")
        candidates.extend(opp["candidates"])
    history_out, comparisons = copy.deepcopy(history), {}
    if candidates:
        combined = dict(cutoff=doc["cutoff"], valuation_cutoff=snapshot["cutoff"],
                        valuation_revision=snapshot["revision"], archive_revision=working["revision"],
                        candidates=candidates)
        changed = update_history(combined, history)
        history_out, comparisons = changed["history"], changed["comparisons"]
    m = dict(schema=SCHEMA, source_commit=source_commit, engine_commit=engine_commit,
             source_files=copy.deepcopy(hashes), cutoff=doc["cutoff"],
             request_revision=digest(request), previous_run_revision=old["revision"] if old else None,
             base_index_revision=index["revision"], base_history_revision=hrev,
             evaluated_base_revision=working["revision"], index_revision=staged_index["revision"],
             history_revision=history_revision(history_out), report_revision=report["revision"],
             comparison_revision=digest(comparisons),
             valuation_manifest_revision=lm["revision"] if lm else None,
             valuation_revision=report["valuation_revision"], new_history_evaluations=len(candidates),
             pending=report["counts"]["pending"], failed=report["counts"]["failed"])
    m["revision"] = digest(m)
    result = dict(index=staged_index, history=history_out, report=report,
                  comparisons=comparisons, manifest=m)
    verify_run(result)
    return result


def verify_stage(result, index, history, ledger, request, source_commit, engine_commit,
                 hashes, previous=None):
    """Reproduce a candidate from exact inputs before publication; no trust in seal alone."""
    verify_run(result)
    if result != stage_scan(index, history, ledger, request, source_commit, engine_commit, hashes, previous):
        raise ValueError("Operational candidate does not reproduce")
    return result["manifest"]


def load_previous(root, path, index, history):
    if path is None:
        return None
    partial = read_json(file_path(root, path))
    if set(partial) != {"manifest", "report", "comparisons"}:
        raise ValueError("Invalid published run cache")
    result = dict(partial, index=index, history=history)
    verify_run(result)
    return result


def prepare_scan(root, request_path, evidence_paths, source_commit, engine_commit,
                 previous_path=None, ledger_path="ledger/current/markets"):
    pointer = root / "opportunities/hybrid-pointer.json"
    if pointer.exists() or pointer.is_symlink():
        raise ValueError("Published hybrid pointer is authoritative; use hybrid_runtime.stage")
    request, hashes = load_reviewed(root, request_path, evidence_paths)
    index = read_json(file_path(root, "opportunities/discovery-index.json"))
    history = read_json(file_path(root, "opportunities/history.json"))
    current_path = "opportunities/current-run.json"
    if (root / current_path).exists():
        if previous_path not in (None, current_path):
            raise ValueError("Use the current published run; reconcile alternate cache first")
        previous_path = current_path
    previous = load_previous(root, previous_path, index, history)
    ledger = None
    if ledger_path is not None:
        # Validate each path, including symlink escapes, before loading.
        for name in ("snapshot.json", "manifest.json", "README.md"):
            file_path(root, ledger_path + "/" + name)
        ledger = load_bundle(root / ledger_path)
        verify_bundle(ledger, root)
    out = stage_scan(index, history, ledger, request, source_commit, engine_commit, hashes, previous)
    verify_stage(out, index, history, ledger, request, source_commit, engine_commit, hashes, previous)
    if source_hashes(root, list(hashes)) != hashes:
        raise ValueError("Input changed during staging")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name in ("market", "opportunity"):
        q = sub.add_parser(name)
        q.add_argument("archive", type=Path)
        q.add_argument("request")
        q.add_argument("--evidence", nargs="+", required=True)
        q.add_argument("--source-commit", required=True)
        q.add_argument("--engine-commit", required=True)
        if name == "market":
            q.add_argument("--previous", type=Path)
            q.add_argument("--expected-previous-revision")
            q.add_argument("--reviewed-losses", type=Path)
            q.add_argument("--correction-proof")
            q.add_argument("--hwindex-export")
            q.add_argument("--hwindex-observed-utc")
            q.add_argument("--hwindex-targets")
        else:
            q.add_argument("--previous-run")
            q.add_argument("--without-ledger", action="store_true")
    a = p.parse_args()
    args = (a.archive, a.request, a.evidence, a.source_commit, a.engine_commit)
    if a.action == "market":
        result = prepare_market(*args, load_bundle(a.previous) if a.previous else None,
                                a.expected_previous_revision,
                                read_json(a.reviewed_losses) if a.reviewed_losses else None,
                                a.correction_proof, a.hwindex_export,
                                a.hwindex_observed_utc, a.hwindex_targets)
    else:
        result = prepare_scan(*args, previous_path=a.previous_run,
                              ledger_path=None if a.without_ledger else "ledger/current/markets")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
