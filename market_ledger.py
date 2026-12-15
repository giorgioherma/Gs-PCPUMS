"""Stage and verify the exact-market ledger. No network or production writes."""
import argparse
import copy
import hashlib
import json
import re
from collections import Counter
from pathlib import Path, PurePosixPath

from lifecycle import read, text
from resale import MATCH, cohort
from scanners import digest, market, verify
from tracking import utc

SCHEMA = "exact-market-ledger-v1"


def sha(content):
    return hashlib.sha256(content).hexdigest()


def commit_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40}", value):
        raise ValueError("Pinned Git commit required")
    return value


def file_path(root, relative):
    p = PurePosixPath(relative)
    if p.is_absolute() or ".." in p.parts or not p.parts or p.as_posix() != relative:
        raise ValueError("Invalid archive-relative path")
    target = (root / relative).resolve()
    if not target.is_relative_to(root.resolve()) or not target.is_file():
        raise ValueError("Missing or escaped archive input: " + relative)
    return target


def source_hashes(root, paths):
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("Unique nonempty source paths required")
    return {p: sha(file_path(root, p).read_bytes()) for p in sorted(paths)}


def reviewed_b2(root, review_path, verification_path):
    """Replay the existing B2 primary review; never admit other staged candidates.

    This adapter is deliberately restricted to the already verified B2 input
    contract. Later editions supply a new explicitly reviewed market document.
    """
    def load(p):
        return json.loads(file_path(root, p).read_text(encoding="utf-8-sig"))
    review = load(review_path)
    receipt = load(verification_path)
    if (review["schema"] != "b2-primary-provisional-admission-v1" or
            receipt["schema"] != "b2-primary-review-verification-v1" or
            receipt["result"] != "pass" or
            review["data_revision"] != receipt["input_data_commit"] or
            review["engine_revision"] != receipt["engine_commit"]):
        raise ValueError("Unverified B2 overlay")
    cutoff = review["cutoff"]
    source = review["source"]
    if not source.endswith("-followup.json"):
        raise ValueError("Unexpected B2 input path")
    stem = source.removesuffix("-followup.json")
    staged_path = stem + "-lifecycle-candidates.jsonl"
    holdout_path = stem + "-calibration-holdout.json"
    followup = load(source)
    holdout = load(holdout_path)
    if followup["cutoff"] != cutoff or holdout["frozen_utc"] != cutoff:
        raise ValueError("B2 cutoff mismatch")
    staged = list(read([file_path(root, staged_path)]))
    observed = {r["item"]: r for r in followup["ordinary"] + followup["targeted"]}
    if (len(observed) != len(staged) or len({e["item"] for e in staged}) != len(staged)
            or set(observed) != {e["item"] for e in staged}):
        raise ValueError("Staged B2 identities do not match review source")
    for e in staged:
        original = observed[e["item"]]
        if (e["observed_utc"] != cutoff or e["purpose"] != original["purpose"] or
                e["status"] != original["source_status"] or e["url"] != original["url"] or
                e["listing_id"] != original["listing_id"] or e["source"] != original["source"] or
                e["origin"] != original["origin"] or e["kind"] != original["kind"]):
            raise ValueError("Staged observation differs from research")
    admissions = {r["item"]: r for r in review["admissions"]}
    if len(admissions) != len(review["admissions"]):
        raise ValueError("Duplicate B2 review")
    reviewed = copy.deepcopy(staged)
    selections = {}
    for e in reviewed:
        if e["purpose"] != "sale_research":
            continue
        selections[e["item"]] = dict(item=e["item"], purpose="sale_research",
            selected_utc=cutoff, selection_proof=e["evidence"], admitted=False)
        if e["item"] in admissions:
            a = admissions[e["item"]]
            source_row = observed[e["item"]]
            if (e["status"] != "sold_unknown" or
                    e.get("sold_displayed_ask_eur") != a["expected_ask_eur"] or
                    source_row.get("displayed_amount") != a["expected_ask_eur"] or
                    source_row.get("currency") != "EUR" or
                    source_row.get("amount_basis") != "sold-page displayed ask"):
                raise ValueError("B2 sold ask proof mismatch")
            cohort(a["match"])
            e.update(match=a["match"], match_proof=text(a, "match_proof"))
            selections[e["item"]].update(admitted=True, admission_proof=text(a, "admission_proof"))
    if set(admissions) != {k for k, s in selections.items() if s["admitted"]}:
        raise ValueError("Unused B2 admission")
    ordinary = {r["item"] for r in followup["ordinary"]}
    if (len(holdout["rows"]) != len(ordinary) or {h["item"] for h in holdout["rows"]} != ordinary
            or any(h["outcome_after_freeze"] is not None for h in holdout["rows"])):
        raise ValueError("B2 frozen holdout differs")
    for h in holdout["rows"]:
        if h["initial_eligibility"].startswith("inactive at first"):
            continue
        selections[h["item"]] = dict(item=h["item"], purpose="market_sample",
            selected_utc=h["selected_utc"], selection_proof="frozen B2 ordinary holdout " + h["item"],
            admitted=False)
    # This is the previously verified archive input, not a new scan. Later
    # appended rows may be filtered by cutoff, but the verified digest must match.
    raw_paths = sorted(p.relative_to(root).as_posix() for p in
                       root.glob("listings/*/*/*/*-lifecycle.jsonl"))
    raw = list(read([file_path(root, p) for p in raw_paths]))
    doc = dict(cutoff=cutoff, start=utc(cutoff).date().isoformat(),
        archive_revision=review["data_revision"], coverage=[], observations=raw+reviewed,
        selections=list(selections.values()))
    snapshot = market(doc)
    verify(snapshot)
    if snapshot["revision"] != receipt["snapshot_revision"]:
        raise ValueError("B2 snapshot does not match verified replay")
    if (snapshot["lifecycle_counts"] != dict(unique_items=receipt["unique_items"],
                                              observations=receipt["observations"]) or
            len(snapshot["approximate_sales"]["references"]) != receipt["provisional_references"] or
            sum(g["marker_seen"] for g in snapshot["sale_tracking"]["groups"]) != receipt["reported_markers"]):
        raise ValueError("B2 replay count mismatch")
    paths = raw_paths + [review_path, verification_path, source, staged_path, holdout_path]
    return snapshot, source_hashes(root, paths)


def exact_key(row, country):
    return (row["kind"], *cohort(row), country)


def price_series(snapshot):
    """Separate series membership; no pooling or count multiplication."""
    result = {}
    def add(key, label, stats):
        if not stats.get("n"):
            return
        identity = json.dumps([*key, label], ensure_ascii=False, separators=(",", ":"))
        if identity in result:
            raise ValueError("Duplicate price series")
        result[identity] = stats["n"]
    for row in snapshot["references"]:
        for country, data in row["by_country"].items():
            for label in ("paid", "ask"):
                add(exact_key(row, country), label, data.get(label, {}))
    for row in snapshot.get("sold_associated", {}).get("series", []):
        add(exact_key(row, row["origin"]), row["series"], row)
    for row in snapshot.get("approximate_sales", {}).get("references", []):
        add(exact_key(row, row["origin"]), "approximate", row)
    for row in snapshot.get("supporting_references", {}).get("groups", []):
        key = ("specification_group", json.dumps(row["specification"], sort_keys=True),
               row["country"], row["condition"], row["basis"])
        add(key, row["price_type"], row)
    return result


def display(s):
    return str(s).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def format_stats(stats, weighted=False):
    if not stats or not stats.get("n"):
        return "—"
    value = stats["weighted_median_eur"] if weighted else stats["median_eur"]
    n = stats["n"]
    span = ("; single observation" if n == 1 else
            f'; observed {stats["min_eur"]}–{stats["max_eur"]}')
    return f'€{value} (n={n}{span})'


def render(snapshot, archive_commit, engine_commit):
    """Human view of the same snapshot; no independent valuation logic."""
    groups = {}
    def put(row, country, label, value):
        groups.setdefault(exact_key(row, country), {})[label] = value
    for row in snapshot["references"]:
        for country, data in row["by_country"].items():
            for label in ("paid", "ask"):
                if data.get(label, {}).get("n"):
                    put(row, country, label, data[label])
    for row in snapshot.get("sold_associated", {}).get("series", []):
        put(row, row["origin"], row["series"], row)
    for row in snapshot.get("approximate_sales", {}).get("references", []):
        put(row, row["origin"], "approximate", row)
    lines = ["# Exact-market valuation snapshot", "",
        f'**Evidence window:** {snapshot["start"]} through {snapshot["cutoff"]} UTC.',
        "Historical evidence projection, not a fresh marketplace scan, verified availability or a settlement guarantee.",
        "", f'Valuation revision: `{snapshot["revision"]}`.',
        f'Pinned private source commit: `{archive_commit}`. Engine: `{engine_commit}`.',
        "See [machine-readable snapshot](snapshot.json) and [input manifest](manifest.json).", "",
        "SI, HR and every other destination remain separate. A reported sold ask or predicted early-removal ask is not a paid amount.",
        "Weighted estimates use uncalibrated 4/3/2 relative evidence weights, not probabilities or forecast intervals.",
        "All exact cohort attributes are retained; unknown means unknown. No inferred selling time or market-wide coverage.", ""]
    counts = snapshot["lifecycle_counts"]
    outcomes = snapshot["sale_tracking"]["groups"]
    a = snapshot.get("approximate_sales", {})
    lines += [f'- Replayed {counts["observations"]} observations across {counts["unique_items"]} canonical items.',
              f'- Unique reported marker histories: {sum(g["marker_seen"] for g in outcomes)}; verified payment histories: {sum(g["verified_payment"] for g in outcomes)}.',
              f'- Early-removal predictions: {len(a.get("predictions", []))}; eligible approximate-price rows: {len(a.get("rows", []))}.',
              "- No comparable prior scheduled exact-market edition is assumed; no price delta or sale-rate inference.", ""]
    if "hwindex" in snapshot:
        from hwindex import watchlist
        p = snapshot["hwindex"]
        watches = watchlist(p, snapshot["cutoff"])["rows"]
        lines += ["## External HWIndex — Germany only", "",
            f'Provider date: {p["source_date"]}; saved export observed: {p["observed_utc"]}.',
            f'Provider-reported completed-sale aggregates including shipping; {len(watches)} products, '
            f'{sum(r["median_basis"] == "30_day" for r in watches)} recent medians, '
            f'{sum(r["search_ready"] for r in watches)} provisional search limits.',
            "No individual payments added to the ledger. Lower quartile is not proof of fast selling.",
            "Historical fallback and local resale evidence remain separate.", ""]
    sections = [("Slovenian resale — SI", {"SI"}), ("Croatian comparator and independent EU resale", None)]
    for title, countries in sections:
        lines += ["## " + title, "", "| Country | Exact hardware / condition | Verified paid | Pre-marker ask | Sold-page ask | Provisional weighted ask | Active ask |", "|---|---|---|---|---|---|---|"]
        found = False
        for key, data in sorted(groups.items()):
            country = key[-1]
            if (country in countries if countries else country != "SI"):
                found = True
                kind, sku, condition = key[:3]
                details = "; ".join(f"{k}={v}" for k, v in zip(MATCH[2:], key[3:-1]))
                name = display(f"{sku} ({kind}; {condition}; {details})")
                cols = [country, name, format_stats(data.get("paid")),
                        format_stats(data.get("pre_marker_ask")), format_stats(data.get("marker_displayed_ask")),
                        format_stats(data.get("approximate"), True), format_stats(data.get("ask"))]
                lines.append("| " + " | ".join(cols) + " |")
        if not found:
            lines.append("| — | No admitted exact price evidence | — | — | — | — | — |")
        lines.append("")
    lines += ["## Provisional evidence and gaps", "",
        "| Item | Origin | Evidence tier | Historical ask | Observed outcome UTC |",
        "|---|---|---|---:|---|"]
    for row in a.get("rows", []):
        # Source URLs and full price/marker provenance are in snapshot.json.
        lines.append("| " + " | ".join(map(display, (row["item"], row["origin"], row["tier"],
                     "€"+row["ask_eur"], row["outcome_observed_utc"]))) + " |")
    if not a.get("rows"):
        lines.append("| — | — | No admitted provisional evidence | — | — |")
    for label, gaps in (("Selection", snapshot["gaps"]), ("Sold proxy", snapshot.get("sold_associated", {}).get("gaps", [])),
                        ("Approximate", a.get("gaps", []))):
        for reason, n in sorted(Counter(g["reason"] for g in gaps).items()):
            lines.append(f"- {label} gap: {display(reason)} ({n} records; categories may overlap).")
    lines += ["", "Supporting specification groups, individual evidence, lifecycle activity, risk, "
        "unresolved gaps and reviewed timing scenarios are preserved in the snapshot. "
        "Historical platform tables have their own cutoff and are not refreshed by this publication.", ""]
    return "\n".join(lines)


def has_hwindex_values(snapshot):
    return any(r["median_30_tage"] is not None or r["median_gesamt"] is not None
               for r in snapshot.get("hwindex", {}).get("rows", []))


def verify_bundle(bundle, root=None):
    if set(bundle) != {"snapshot", "manifest", "report"}:
        raise ValueError("Invalid ledger bundle")
    s, m = bundle["snapshot"], bundle["manifest"]
    verify(s)
    if (m.get("schema") != SCHEMA or m.get("revision") != digest({k:v for k,v in m.items() if k != "revision"})
            or m.get("snapshot_revision") != s["revision"] or m.get("cutoff") != s["cutoff"]
            or m.get("archive_revision") != s["archive_revision"]):
        raise ValueError("Ledger manifest does not match snapshot")
    commit_id(m["source_commit"])
    commit_id(m["engine_commit"])
    hashes = m["source_files"]
    if (not hashes or any(not isinstance(p, str) or PurePosixPath(p).is_absolute() or
                          ".." in PurePosixPath(p).parts or PurePosixPath(p).as_posix() != p
                          or not isinstance(h, str) or not re.fullmatch(r"[a-f0-9]{64}", h)
                          for p, h in hashes.items())):
        raise ValueError("Invalid source manifest")
    if root is not None and source_hashes(root, list(hashes)) != hashes:
        raise ValueError("Source file hash mismatch")
    if (bundle["report"] != render(s, m["source_commit"], m["engine_commit"]) or
            m["report_sha256"] != sha(bundle["report"].encode("utf-8")) or
            m["price_series"] != price_series(s)):
        raise ValueError("Ledger projection does not reproduce")
    if not m["price_series"] and not has_hwindex_values(s):
        raise ValueError("Empty price refresh cannot replace last valid ledger")
    return m


def stage(snapshot, source_commit, engine_commit, hashes, previous=None,
          expected_previous_revision=None, reviewed_losses=None, correction_proof=None):
    """Pure publication gate. Git ref CAS/readback is the caller's responsibility."""
    verify(snapshot)
    current = price_series(snapshot)
    old = verify_bundle(previous) if previous is not None else None
    if expected_previous_revision != (old["revision"] if old else None):
        raise ValueError("Previous ledger revision changed")
    if not current and (not has_hwindex_values(snapshot) or (old and old["price_series"])):
        raise ValueError("Empty price refresh cannot replace last valid ledger")
    if previous is not None and has_hwindex_values(previous["snapshot"]):
        before = previous["snapshot"]["hwindex"]
        after = snapshot.get("hwindex")
        if not has_hwindex_values(snapshot) or after["source_date"] < before["source_date"]:
            raise ValueError("HWIndex refresh missing or regressive; retain prior valid provider data")
    if (old and snapshot["revision"] == old["snapshot_revision"] and
            source_commit == old["source_commit"] and engine_commit == old["engine_commit"] and
            hashes == old["source_files"] and not reviewed_losses and correction_proof is None):
        return copy.deepcopy(previous)  # Exact replay is not a new publication.
    losses = {}
    if old:
        if utc(snapshot["cutoff"]) < utc(old["cutoff"]):
            raise ValueError("Ledger cutoff regressed")
        if (utc(snapshot["cutoff"]) == utc(old["cutoff"]) and
                snapshot["revision"] != old["snapshot_revision"] and
                not correction_proof):
            raise ValueError("Same-cutoff correction requires reviewed proof")
        losses = {k: (n, current.get(k, 0)) for k, n in old["price_series"].items()
                  if current.get(k, 0) < n}
    approved = reviewed_losses or {}
    if set(approved) != set(losses) or any(not isinstance(v, str) or
            v.strip().lower() in {"", "unknown", "none"} for v in approved.values()):
        raise ValueError("Regressive price coverage requires reviewed series-specific reason")
    if correction_proof is not None:
        text({"proof": correction_proof}, "proof")
    report = render(snapshot, commit_id(source_commit), commit_id(engine_commit))
    m = dict(schema=SCHEMA, snapshot_revision=snapshot["revision"], cutoff=snapshot["cutoff"],
        archive_revision=snapshot["archive_revision"], source_commit=source_commit, engine_commit=engine_commit,
        source_files=copy.deepcopy(hashes), price_series=current, report_sha256=sha(report.encode("utf-8")),
        previous_revision=old["revision"] if old else None,
        previous_snapshot_revision=old["snapshot_revision"] if old else None,
        reviewed_losses=approved, correction_proof=correction_proof)
    m["revision"] = digest(m)
    bundle = dict(snapshot=copy.deepcopy(snapshot), manifest=m, report=report)
    verify_bundle(bundle)
    return bundle


def load_bundle(directory):
    return dict(snapshot=json.loads((directory / "snapshot.json").read_text(encoding="utf-8")),
                manifest=json.loads((directory / "manifest.json").read_text(encoding="utf-8")),
                report=(directory / "README.md").read_text(encoding="utf-8"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("stage-b2")
    b.add_argument("archive", type=Path)
    b.add_argument("review")
    b.add_argument("verification")
    b.add_argument("--source-commit", required=True)
    b.add_argument("--engine-commit", required=True)
    b.add_argument("--previous", type=Path)
    b.add_argument("--expected-previous-revision")
    v = sub.add_parser("verify")
    v.add_argument("directory", type=Path)
    v.add_argument("--archive", type=Path)
    args = p.parse_args()
    if args.command == "verify":
        print(json.dumps(verify_bundle(load_bundle(args.directory), args.archive), sort_keys=True))
    else:
        snapshot, hashes = reviewed_b2(args.archive, args.review, args.verification)
        bundle = stage(snapshot, args.source_commit, args.engine_commit, hashes,
                       load_bundle(args.previous) if args.previous else None,
                       args.expected_previous_revision)
        verify_bundle(bundle, args.archive)
        print(json.dumps(bundle, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
