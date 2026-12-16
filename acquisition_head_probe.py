"""One-shot, read-only local head diagnostic for live-tested partial sources.

Windows Task Scheduler may invoke this executable in the future only after
separate approval/qualification. The script itself is not a scanner, scheduler,
source activation, publication, or evidence of original listing publication.
It retains only hashed public identity/material fingerprints and aggregate
receipts, never HTML, titles, seller data, photos, or live valuation records.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import time
from urllib import error, parse, request, robotparser

SCHEMA = "pcpums-head-diagnostic-v1"
USER_AGENT = "Gs-PCPUMS-BuyerResearch/0.1 (+https://github.com/giorgioherma/Gs-PCPUMS)"
MAX_BODY_BYTES = 8_000_000
MIN_ORIGIN_INTERVAL = 15


class ProbeFailure(Exception):
    def __init__(self, stage, kind, status=None):
        super().__init__(kind)
        self.stage, self.kind, self.status = stage, kind, status


class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _digest(obj):
    canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("UTC timestamp with Z required")
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.utcoffset().total_seconds() != 0:
        raise ValueError("Non-UTC timestamp")
    return date


def known_identities(state):
    """Previous source-scoped sightings, including IDs absent from latest head.

    Old single-head state without a seen-history field remains compatible;
    initial history begins with that previous head, never a fabricated census.
    """
    if state is None:
        return set()
    if state.get("schema") != SCHEMA or state.get("coverage") != "partial_unqualified":
        raise ValueError("Invalid local diagnostic state")
    ordered = state["ordered_identity_sha256"]
    items = state["items"]
    if not isinstance(ordered, list) or not isinstance(items, dict) or len(ordered) != len(set(ordered)) or set(ordered) != set(items):
        raise ValueError("Corrupt local head order")
    history = state.get("seen_identity_sha256", ordered)
    if not isinstance(history, list) or len(history) != len(set(history)) or not set(items) <= set(history):
        raise ValueError("Corrupt local seen-history")
    if any(not isinstance(key, str) or len(key) != 64 or any(c not in "0123456789abcdef" for c in key) for key in history):
        raise ValueError("Invalid local identity hash")
    return set(history)


def attach_seen_history(previous, current):
    """Revision-local union; no marketplace history scan or extra request."""
    old = known_identities(previous)
    new = known_identities(current)
    current["seen_identity_sha256"] = sorted(old | new)
    return current


def _first_seen_keys(previous, current):
    return set(current["items"]) - known_identities(previous)


def _head_only_keys(previous, current):
    return set(current["items"]) - (set(previous["items"]) if previous else set())


def _reappeared_keys(previous, current):
    return _head_only_keys(previous, current) & known_identities(previous)


def _first_seen_count(previous, current):
    return len(_first_seen_keys(previous, current))


def _candidate_policy():
    return "new_to_persistent_source_scope_no_posting_date_gate"


def _candidate_completion():
    return "screen first-seen identities with existing model/condition/value/risk filters; original publication remains unverified"


def _candidate_status(previous, current):
    unseen = _first_seen_keys(previous, current)
    return dict(first_seen_identity_count=len(unseen),
                discovery_candidates_count=len(unseen),
                promoted_first_seen_count=sum(current["items"][key]["promoted"] for key in unseen),
                reappeared_identity_count=len(_reappeared_keys(previous, current)),
                new_to_latest_head_count=len(_head_only_keys(previous, current)),
                discovery_policy=_candidate_policy())


def _validate_seen_transition(previous, current):
    if "seen_identity_sha256" in current:
        expected = known_identities(previous) | set(current["items"])
        if known_identities(current) != expected:
            raise ValueError("Seen-history mismatch")


def _checked_candidate_source(previous, current):
    _validate_seen_transition(previous, current)
    known_identities(current)
    if previous is not None:
        compare(previous, current)


def _candidate_position(order, previous, current):
    if previous is None:
        return None
    old_head = set(previous["items"])
    return next((i for i, key in enumerate(order)
                 if key in old_head and not current["items"][key]["promoted"]), None)


def _candidate_relation(previous, anchor_pos, position):
    if previous is None:
        return "initial_head_first_sighting"
    if anchor_pos is None:
        return "prior_anchor_missing"
    return "first_seen_before_anchor" if position < anchor_pos else "first_seen_after_anchor_or_reordered"


def _empty_preview():
    return dict(candidate_preview_total=0, candidate_preview_promoted_count=0,
                candidate_preview_truncated=False, candidate_previews=[],
                candidate_previews_persisted=False)


def snapshot(plan, parsed, stamp, body_sha):
    """Store identity order and fingerprint evidence, not source content."""
    import discovery_index as di
    if not isinstance(plan, dict) or not isinstance(parsed, dict):
        raise ValueError("Bad source response")
    if parsed.get("source") != plan.get("source") or parsed.get("enabled") is not False:
        raise ValueError("Unexpected source or enabled scan")
    if parsed.get("ordering_qualified") is not False or plan.get("enabled") is not False:
        raise ValueError("Head is not a partial diagnostic")
    _utc(stamp)
    if not isinstance(body_sha, str) or len(body_sha) != 64 or any(c not in "0123456789abcdef" for c in body_sha):
        raise ValueError("Malformed body SHA256")
    pages = parsed.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("No parsed head pages")
    order, items, promo = [], {}, set()
    for page in pages:
        if page.get("status") != "partial" or page.get("exhausted") is not False:
            raise ValueError("Unexpected qualified page status")
        promo.update(page.get("promoted_keys", []))
        for row in page.get("observations", []):
            canonical = di.identity(row["url"], row.get("listing_id"), row.get("identity_proof"))["key"]
            key = _digest([plan["source"], canonical])
            if key in items or row.get("retrieved_utc") != stamp:
                raise ValueError("Duplicated or stale row")
            material = row.get("material")
            if not isinstance(material, dict) or not isinstance(material.get("title"), str):
                raise ValueError("Missing normalized material")
            has_price = material.get("price") is not None and material.get("currency") is not None
            items[key] = {
                "material_sha256": _digest(material),
                "price_sha256": _digest([material["price"], material["currency"]]) if has_price else None,
                "price_known": has_price,
                "feed_event_utc": row.get("feed_event_utc"),
                "promoted": canonical in promo,
            }
            order.append(key)
    if not order:
        raise ValueError("Zero parsed rows cannot overwrite last-good head")
    return {
        "schema": SCHEMA,
        "source": plan["source"],
        "scope_sha256": _digest(plan["scope"]),
        "route_sha256": _digest([plan["entry"], plan["config"]]),
        "retrieved_utc": stamp,
        "body_sha256": body_sha,
        "ordered_identity_sha256": order,
        "items": items,
        "coverage": "partial_unqualified",
    }


def compare(previous, current):
    """Evidence for change and reorder; never infer posts, sales or exits."""
    for state in (previous, current):
        if state.get("schema") != SCHEMA or state.get("coverage") != "partial_unqualified":
            raise ValueError("Incompatible diagnostic version")
        order, items = state["ordered_identity_sha256"], state["items"]
        if not isinstance(order, list) or not isinstance(items, dict) or len(set(order)) != len(order) or set(order) != set(items):
            raise ValueError("Corrupt or inconsistent diagnostic state")
    if any(previous[k] != current[k] for k in ("source", "scope_sha256", "route_sha256")):
        raise ValueError("Source/config changed; reconciliation required")
    if _utc(current["retrieved_utc"]) <= _utc(previous["retrieved_utc"]):
        raise ValueError("Non-increasing retrieval timestamps")
    _validate_seen_transition(previous, current)
    old, new = previous["items"], current["items"]
    first_seen = _first_seen_keys(previous, current)
    common = set(old) & set(new)
    anchor = next((k for k in current["ordered_identity_sha256"] if k in old and not new[k]["promoted"]), None)
    anchor_pos = current["ordered_identity_sha256"].index(anchor) if anchor else None
    unseen_ahead = unseen_behind = 0
    for pos, k in enumerate(current["ordered_identity_sha256"]):
        if k not in old:
            if anchor_pos is None or pos < anchor_pos:
                unseen_ahead += 1
            else:
                unseen_behind += 1
    common_unpromoted = {x for x in common if not old[x]["promoted"] and not new[x]["promoted"]}
    old_order = [x for x in previous["ordered_identity_sha256"] if x in common_unpromoted]
    new_order = [x for x in current["ordered_identity_sha256"] if x in common_unpromoted]
    return {
        "schema": "pcpums-head-compare-v1",
        "source": current["source"],
        "previous_utc": previous["retrieved_utc"],
        "current_utc": current["retrieved_utc"],
        "previous_count": len(old), "current_count": len(new),
        "unseen_identity_count": len(first_seen),
        "first_seen_identity_count": len(first_seen),
        "discovery_candidates_count": len(first_seen),
        "promoted_first_seen_count": sum(new[k]["promoted"] for k in first_seen),
        "new_to_latest_head_count": len(set(new) - set(old)),
        "reappeared_identity_count": len(_reappeared_keys(previous, current)),
        "discovery_policy": _candidate_policy(),
        "missing_from_head_count": len(set(old) - set(new)),
        "material_changed_count": sum(old[k]["material_sha256"] != new[k]["material_sha256"] for k in common),
        "price_changed_count": sum(old[k]["price_known"] and new[k]["price_known"] and old[k]["price_sha256"] != new[k]["price_sha256"] for k in common),
        "price_became_unverified_count": sum(old[k]["price_known"] and not new[k]["price_known"] for k in common),
        "price_became_verified_count": sum(not old[k]["price_known"] and new[k]["price_known"] for k in common),
        "event_timestamp_changed_count": sum(old[k]["feed_event_utc"] != new[k]["feed_event_utc"] for k in common),
        "promoted_in_current_count": sum(x["promoted"] for x in new.values()),
        "promotion_state_changed_count": sum(old[k]["promoted"] != new[k]["promoted"] for k in common),
        "shared_nonpromoted_order_changed": old_order != new_order,
        "prior_nonpromoted_anchor_seen": anchor is not None,
        "unseen_before_anchor": unseen_ahead,
        "unseen_after_anchor": unseen_behind,
        "late_or_reordered_candidates": unseen_behind > 0,
        "ordering_qualified": False,
        "publication_verified": False,
        "sale_or_exit_inferred": False,
        "next_action": _candidate_completion(),
    }



def candidate_previews(previous, current, parsed, limit=None):
    """All source-scoped first sightings, regardless of original posting date.

    Promoted, reordered and old/relisted first sightings are not silently
    dropped; carry uncertainty as labels for downstream buyer-side filters.
    Transient titles/URLs/asks never enter JSON state or persisted receipts.
    """
    import discovery_index as di
    from acquisition_text import redact_title

    _checked_candidate_source(previous, current)
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("Invalid explicit display limit")
    old_keys = known_identities(previous)
    order = current["ordered_identity_sha256"]
    anchor = _candidate_position(order, previous, current)
    rows = [row for page in parsed["pages"] for row in page["observations"]]
    if len(rows) != len(order):
        raise ValueError("Parsed row count differs from checked snapshot")
    preview, total, promoted_count = [], 0, 0
    for pos, row in enumerate(rows):
        canonical = di.identity(row["url"], row.get("listing_id"), row.get("identity_proof"))["key"]
        key = _digest([current["source"], canonical])
        if key != order[pos]:
            raise ValueError("Candidate row order/identity differs from snapshot")
        if key in old_keys:
            continue
        total += 1
        promoted_count += int(current["items"][key]["promoted"])
        if limit is not None and len(preview) >= limit:
            continue
        material = row["material"]
        priced = current["items"][key]["price_known"]
        preview.append({
            "url": row["url"],
            "title": redact_title(material["title"])[:180],
            "ask": material.get("price") if priced else None,
            "currency": material.get("currency") if priced else None,
            "ask_status": "parser_observed_ask" if priced else "unverified",
            "identity_relation": _candidate_relation(previous, anchor, pos),
            "promoted_on_head": current["items"][key]["promoted"],
            "screening_candidate": True,
            "first_seen_in_source_scope": True,
            "original_publication_verified": False,
            "availability_verified": False,
        })
    return {
        "candidate_preview_total": total,
        "candidate_preview_promoted_count": promoted_count,
        "candidate_preview_truncated": total > len(preview),
        "candidate_previews": preview,
        "candidate_previews_persisted": False,
    }


def _download(opener, url, stage, accept):
    req = request.Request(url, headers={
        "User-Agent": USER_AGENT, "Accept": accept, "Accept-Encoding": "identity",
    })
    try:
        with opener.open(req, timeout=12) as res:
            if res.status != 200:
                raise ProbeFailure(stage, "unexpected_http_status", res.status)
            if res.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise ProbeFailure(stage, "unsupported_content_encoding")
            body = res.read(MAX_BODY_BYTES + 1)
            mime = res.headers.get_content_type()
            if not body or len(body) > MAX_BODY_BYTES:
                raise ProbeFailure(stage, "empty_or_oversized_response")
            return body, mime
    except error.HTTPError as ex:
        raise ProbeFailure(stage, "http_error", ex.code) from ex
    except (error.URLError, TimeoutError, OSError) as ex:
        raise ProbeFailure(stage, "transport_error") from ex


def _fetch(plan, strict_policy=False):
    """Exactly one robots and one category request; no redirects or retries."""
    entry = plan["entry"]
    u = parse.urlsplit(entry)
    robots_url = parse.urlunsplit((u.scheme, u.netloc, "/robots.txt", "", ""))
    opener = request.build_opener(_NoRedirect)
    try:
        body, mime = _download(opener, robots_url, "robots", "text/plain")
        if mime not in ("text/plain", "application/octet-stream"):
            raise ProbeFailure("robots", "unexpected_content_type")
        rules = robotparser.RobotFileParser()
        try:
            lines = body.decode("utf-8-sig").splitlines()
            if strict_policy and not any(line.strip().lower().startswith("user-agent:") for line in lines):
                raise ProbeFailure("robots", "unverified_policy_format")
            rules.parse(lines)
        except UnicodeError as ex:
            raise ProbeFailure("robots", "invalid_encoding") from ex
        if not rules.can_fetch(USER_AGENT, entry):
            raise ProbeFailure("robots", "source_disallows_this_route")
        delay = rules.crawl_delay(USER_AGENT)
        rate = rules.request_rate(USER_AGENT)
        if rate and rate.requests > 0:
            delay = max(delay or 0, rate.seconds / rate.requests)
    except ProbeFailure as ex:
        if strict_policy or ex.stage != "robots" or ex.status != 404:
            raise
        delay = None  # Standard no-robots-file case; still pace the origin.
    interval = max(MIN_ORIGIN_INTERVAL, delay if isinstance(delay, (int, float)) and delay >= 0 else 0)
    if strict_policy and interval > 90:
        raise ProbeFailure("robots", "defer_long_policy_interval")
    time.sleep(interval)
    kind = plan["input_kind"]
    accept = "application/rss+xml, application/xml, text/xml" if kind == "rss" else "text/html"
    body, mime = _download(opener, entry, "head", accept)
    allowed = ("application/rss+xml", "application/xml", "text/xml") if kind == "rss" else ("text/html",)
    if mime not in allowed:
        raise ProbeFailure("head", "unexpected_content_type")
    return body


def _write_atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, delete=False) as handle:
            tmp = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()


def execute(source, state_dir, include_candidates=False, identity_audit=False, scope_kind=None):
    import acquisition_dispatch as dispatch
    plan = dispatch.prepare(source, scope_kind)  # Reject held/disabled/unregistered sources before HTTP.
    if source in ("bazar-sk", "hardwarehalle") and sys.platform != "win32":
        raise ProbeFailure("preflight", "windows_local_only")
    state_key = source + ("-" + scope_kind if scope_kind else "")
    if identity_audit:
        import source_identity_audit as identity_evidence
        if source not in identity_evidence.SOURCES:
            raise ValueError("Unsupported identity audit source")
    state_file = state_dir / (state_key + ".json")
    old = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else None
    if old is not None and (old.get("schema") != SCHEMA or old.get("source") != source or
                            old.get("scope_sha256") != _digest(plan["scope"]) or
                            old.get("route_sha256") != _digest([plan["entry"], plan["config"]])):
        raise ValueError("Stale or incompatible prior head; reconcile before fetching")
    body = _fetch(plan, strict_policy=True) if source in ("bazar-sk", "hardwarehalle") else _fetch(plan)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    sha = hashlib.sha256(body).hexdigest()
    parsed = dispatch.parse(plan, body, stamp, "local-head:sha256:" + sha)
    new = attach_seen_history(old, snapshot(plan, parsed, stamp, sha))
    audit = compare(old, new) if old else {
        "schema": "pcpums-head-compare-v1", "source": source,
        "current_utc": stamp, "initial_head_only": True,
        "current_count": len(new["items"]), "ordering_qualified": False,
        "publication_verified": False, "sale_or_exit_inferred": False,
        **_candidate_status(old, new),
        "unseen_identity_count": len(new["items"]),
        "next_action": _candidate_completion(),
    }
    if identity_audit:
        audit["identity_audit"] = identity_evidence.inspect(plan, parsed, body)
    # Candidate links are transient stdout only. Neither state nor receipt
    # gains titles, URLs or ask amounts when preview is requested.
    review = candidate_previews(old, new, parsed) if include_candidates else None
    # Never commit raw source text or seller-identifying fields.
    if scope_kind is not None:audit["scope_kind"]=scope_kind
    _write_atomic(state_file, new)
    _write_atomic(state_dir / "receipts" / (state_key + "-" + stamp.replace(":", "") + ".json"), audit)
    return dict(audit, **review) if review is not None else audit


def main(argv=None):
    p = argparse.ArgumentParser(description="One current-head diagnostic; no automation or publication")
    p.add_argument("--source", required=True, help="One of the disabled partial-source adapters")
    p.add_argument("--state-dir", type=Path, default=Path.home() / ".pcpums-head-diagnostics")
    p.add_argument("--show-candidates", action="store_true",
                   help="Print ALL first-sighting direct links and observed asks locally; never retain them")
    p.add_argument("--scope", choices=("desktop",), help="Explicit alternate Bazar.sk desktop scope")
    p.add_argument("--identity-audit", action="store_true",
                   help="Collect aggregate identity bindings from the same head; no extra requests")
    args = p.parse_args(argv)
    try:
        print(json.dumps(execute(args.source, args.state_dir, include_candidates=args.show_candidates, identity_audit=args.identity_audit, scope_kind=args.scope),
                         ensure_ascii=False, sort_keys=True))
    except ProbeFailure as ex:
        print(json.dumps({"source": args.source, "stage": ex.stage, "error": ex.kind,
                          "http_status": ex.status, "state_unchanged": True}, sort_keys=True))
        return 2
    except (ValueError, KeyError, TypeError, UnicodeError) as ex:
        print(json.dumps({"source": args.source, "stage": "validate", "error": type(ex).__name__,
                          "state_unchanged": True}, sort_keys=True))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
