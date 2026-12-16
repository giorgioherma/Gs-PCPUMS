"""Offline bridge from a verified discovery index to reviewed Scanner B evaluation.

No retrieval, lifecycle invention, valuation construction, persistence or notification.
A report is a reusable work cache, not an authority to acknowledge evaluation.
Only apply() stages final acknowledgements; callers retain the original index until
guarded publication. All input reviews are explicit, revision-bound evidence.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import discovery_index as di
from discovery import review as recognize
from recognition import load_catalog
from resale import EU, cohort
from scanners import opportunity
from triage import MarketContext, screen, median_detail_screen, proof, amount, TERMINAL, STATES, OFFER_TYPES
from tracking import utc

SCHEMA = "discovery-bridge-v1"
# Reviewed facts only; never let an overlay replace canonical identity or hint data.
FACTS = {"observed_utc", "status", "status_proof", "offer_type", "offer_proof",
         "hardware_possible", "origin", "kind", "ask_eur", "price_proof",
         "native_amount", "native_currency", "conversion_proof", "match", "match_proof",
         "source_observed_utc", "source_time_proof", "live_status_proof", "evidence",
         "economic_review"}
CANDIDATE = {"routes", "contents", "risk"}
TEXT_FIELDS = ("title", "description", "specs", "terms")


def implementation_revision():
    # A previous report is reusable only with the same executable pipeline.
    # This is content identity, not a second valuation revision.
    root = Path(__file__).resolve().parent
    modules = ("discovery_bridge.py", "discovery_index.py", "discovery.py",
               "recognition.py", "triage.py", "scanners.py", "hwindex.py", "exits.py",
               "approximate_sales.py", "sold_prices.py", "supporting_values.py",
               "resale.py", "resale_report.py", "evidence.py", "lifecycle.py",
               "tracking.py", "risk.py", "partout.py", "fx_rates.py", "eu_sources.py",
               "data/eu_source_config.json", "data/eu_source_roster.json")
    return di.digest({name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                      for name in modules})


def serial(value):
    return json.loads(json.dumps(value, default=str, allow_nan=False))


def require(value, label):
    if not proof(value):
        raise ValueError("Missing reviewed " + label)
    return value


def values(record, field):
    f = record["fields"].get(field)
    return [] if f is None else [f["value"], *f["alternatives"]]


def as_text(value):
    return value if isinstance(value, str) else json.dumps(value, sort_keys=True, ensure_ascii=False)


def bound(overlay, record):
    if overlay.get("material_revision") != record["material_revision"]:
        raise ValueError("Review for another material revision")
    require(overlay.get("proof"), "evidence proof")


def recognition_input(record, image_review, cutoff):
    """Use only the indexed material and actually reviewed, same-revision photos."""
    row = dict(listing=record["key"],
               observed_utc=record["last_retrieved_utc"] or cutoff)
    for field in TEXT_FIELDS:
        texts = values(record, field)
        if texts:
            row[field] = "\n".join(as_text(v) for v in texts)
    # Condition/configuration claims are useful context, not reviewed inclusion.
    context = [field + ": " + as_text(v)
               for field in ("configuration", "condition") for v in values(record, field)]
    if context:
        row["specs"] = "\n".join(([row["specs"]] if "specs" in row else []) + context)
    photos, gaps = [], []
    gallery = values(record, "image_revision")
    known = gallery[0] if len(gallery) == 1 and isinstance(gallery[0], list) else []
    if len(gallery) > 1:
        gaps.append("conflicting image revisions")
    if image_review is not None:
        bound(image_review, record)
        if image_review.get("evidence") not in record["evidence"]:
            raise ValueError("Image review not linked to indexed evidence")
        if not known:
            raise ValueError("No unambiguous indexed image revision")
        seen = set()
        for photo in image_review["photos"]:
            url = photo["url"]
            if url not in known or url in seen:
                raise ValueError("Image outside indexed revision or duplicate")
            seen.add(url)
            # Original image URLs alone are not inspected. Explicit read/unreadable
            # evidence comes from the caller, with the original archive reference.
            if photo["state"] not in {"read", "unreadable"}:
                raise ValueError("Only actually inspected photos enter review")
            p = {k: photo[k] for k in ("state", "kind")}
            p["number"] = len(photos) + 1
            if p["state"] == "read":
                p.update(region=require(photo.get("region"), "image region"),
                         reading=require(photo.get("reading"), "visual reading"))
            photos.append(p)
        if len(seen) < len(known):
            gaps.append("partially inspected indexed gallery")
        row["images"] = photos
    elif gallery:
        gaps.append("indexed images not reviewed")
    # No photo URL is treated as text, and URL slugs are not model evidence.
    return row, gaps


def source_time(facts, cutoff, max_age):
    """Return supported status time and age; retrieval alone is never proof."""
    observed = utc(facts["observed_utc"])
    if observed > cutoff:
        raise ValueError("Future reviewed observation")
    claimed = facts.get("source_observed_utc")
    if claimed is not None:
        t = utc(claimed)
        if t > observed:
            raise ValueError("Source time after retrieval")
        require(facts.get("source_time_proof"), "source chronology")
    elif proof(facts.get("live_status_proof")):
        t = observed
    else:
        return None, None, False
    age = (cutoff - t).total_seconds()
    # With no acquisition TTL, only claim a reviewed as-of observation, never live
    # inventory. Opportunity output always requires recheck before owner action.
    return t, int(age), max_age is None or age <= max_age


def price_bound(record, facts):
    """Use the indexed native amount; a different offer must first update the index."""
    if not di.price_admitted(record):
        raise ValueError("Indexed price admission requires reconciliation")
    require(facts.get("price_proof"), "fixed-price/configuration binding")
    ask = amount(facts["ask_eur"])
    if ask <= 0:
        raise ValueError("Nonpositive acquisition price")
    currency = facts.get("native_currency", "EUR")
    native = facts.get("native_amount", facts["ask_eur"])
    if currency not in values(record, "currency"):
        raise ValueError("Reviewed currency not present in indexed revision")
    if not any(amount(v) == amount(native) for v in values(record, "price")):
        raise ValueError("Reviewed amount not present in indexed revision")
    if currency == "EUR":
        if ask != amount(native):
            raise ValueError("EUR amount differs from native price")
    else:
        require(facts.get("conversion_proof"), "EUR conversion provenance")
        if "native_amount" not in facts:
            raise ValueError("Non-EUR offer requires reviewed native amount")


def completed_routes(candidate):
    """Completion is an explicit reviewed outcome, not recognition or gross signal."""
    if not candidate["routes"] or not candidate["active_as_observed"]:
        return False
    feasible = False
    for route in candidate["routes"].values():
        for dest in route["destinations"].values():
            if dest["access"] == "unavailable":
                continue
            if dest["access"] != "feasible" or dest["missing_costs"]:
                return False
            if (dest["estimated_net_eur"] is None and
                    (dest.get("approximate_context") or {}).get("provisional_net_eur") is None):
                return False
            feasible = True
    return feasible


def _facts(record, overlay, cutoff, max_age):
    """Conservative triage row plus separately retained reviewed raw facts."""
    base = dict(listing=record["key"], url=record["url"], source=record["source"],
                listing_id=record["listing_id"], observed_utc=cutoff.isoformat().replace("+00:00", "Z"),
                status="unresolved", offer_type="unknown")
    gaps = []
    if record["listing_id"] is None:
        gaps.append("unresolved stable identity")
    conflicts = sorted(k for k, f in record["fields"].items() if f["alternatives"])
    if overlay is None:
        return base, None, gaps + ["no revision-bound reviewed offer"] + [
            "conflicting material: " + k for k in conflicts], None
    bound(overlay, record)
    facts = overlay["facts"]
    if not isinstance(facts, dict) or set(facts) - FACTS:
        raise ValueError("Unknown reviewed fact field")
    require(facts.get("evidence"), "offer source evidence")
    if facts.get("status", "unresolved") not in STATES or facts.get("offer_type", "unknown") not in OFFER_TYPES:
        raise ValueError("Invalid reviewed offer or status")
    resolutions = overlay.get("resolutions", {})
    if not isinstance(resolutions, dict) or set(resolutions) - set(conflicts):
        raise ValueError("Resolution not linked to conflicting material")
    unresolved = [k for k in conflicts if not proof(resolutions.get(k))]
    gaps.extend("conflicting material: " + k for k in unresolved)
    t, age, status_fresh = source_time(facts, cutoff, max_age)
    if not status_fresh:
        gaps.append("status chronology or freshness unestablished")
    status = facts.get("status", "unresolved")
    # Even a terminal cached representation is not a confirmed current outcome.
    if status in TERMINAL | {"active"} and not proof(facts.get("status_proof")):
        gaps.append("status not reviewed")
    reviewed_status = status if status_fresh and proof(facts.get("status_proof")) else (
        status if status in {"fetch_failed", "review_required"} else "unresolved")
    if record["listing_id"] is None or unresolved:
        reviewed_status = "review_required"
    base.update({k: facts[k] for k in ("offer_type", "offer_proof", "hardware_possible",
                "origin", "kind", "status_proof") if k in facts})
    base.update(status=reviewed_status, observed_utc=facts["observed_utc"])
    if reviewed_status == "active":
        if facts.get("offer_type") != "hardware" or not proof(facts.get("offer_proof")):
            gaps.append("hardware offer not reviewed")
            base["offer_type"] = "unknown"
        if facts.get("origin") not in EU or facts.get("kind") not in {"component", "desktop", "bundle"}:
            gaps.append("unknown acquisition origin or kind")
            base["status"] = "review_required"
        if not di.price_admitted(record):
            gaps.append("indexed price admission requires reconciliation")
            base["status"]="review_required"
        elif facts.get("ask_eur") is None:
            gaps.append("missing acquisition ask")
        else:
            price_bound(record, facts)
            base["ask_eur"] = facts["ask_eur"]
        if facts.get("match") is not None:
            require(facts.get("match_proof"), "exact cohort")
            cohort(facts["match"])
            base.update(match=facts["match"], match_proof=facts["match_proof"])
        elif facts.get("kind") in {"component", "desktop"}:
            gaps.append("unreviewed exact acquisition cohort")
        if facts.get("economic_review") is not None:
            base["economic_review"] = facts["economic_review"]
    return base, facts, gaps, age


def _candidate(record, overlay, row, facts, recognition_row, market, archive_revision):
    candidate = overlay.get("candidate")
    if candidate is None or not market.fresh or row["status"] != "active" or row["offer_type"] != "hardware":
        return None
    if row.get("ask_eur") is None or row.get("origin") not in EU:
        return None
    if not isinstance(candidate, dict) or set(candidate) - CANDIDATE:
        raise ValueError("Unknown reviewed candidate field")
    routes = candidate.get("routes", [])
    if not isinstance(routes, list):
        raise ValueError("Reviewed routes must be a list")
    if not routes and "contents" not in candidate:
        return None
    if row.get("kind") in {"component", "desktop"} and not row.get("match"):
        # A reviewed contents-only part-out can still carry partial values; direct
        # whole-unit valuation or assembly must have a reviewed acquisition match.
        if routes or "contents" not in candidate or row["kind"] != "desktop":
            return None
    if any(r["strategy"] == "partout" for r in routes):
        raise ValueError("Part-out must use reviewed physical contents")
    event = dict(item=record["key"], source=record["source"], listing_id=record["listing_id"],
                 url=record["url"], origin=row["origin"], kind=row["kind"],
                 observed_utc=row["observed_utc"], status="active", ask_eur=row["ask_eur"],
                 evidence=facts["evidence"])
    for k in ("match", "match_proof", "source_observed_utc", "source_time_proof", "live_status_proof"):
        if k in facts:
            event[k] = facts[k]
    # The scanner checks canonical aliases and recomputes reference self-exclusion.
    return serial(opportunity(dict(cutoff=market.cutoff.isoformat().replace("+00:00", "Z"),
                      archive_revision=archive_revision, valuation_revision=market.revision,
                      observations=[event], candidates=[dict(copy.deepcopy(candidate),
                          item=record["key"], snapshot=recognition_row)]), market.snapshot))


def _limit(document, name):
    v = document.get(name)
    if v is not None and (type(v) is not int or v < 0):
        raise ValueError("Invalid explicit " + name)
    return v


def _context(index, snapshot, document):
    di.verify(index)
    cutoff = utc(document["cutoff"])
    if index["last_cutoff"] and cutoff < utc(index["last_cutoff"]):
        raise ValueError("Bridge cutoff precedes discovery")
    _limit(document, "max_acquisition_age_seconds")
    market = MarketContext(snapshot, document)
    market.snapshot = snapshot
    # Match the existing opportunity engine's acquisition alias guard across
    # per-record calls. Known cross-posts remain visible until reconciled.
    groups = {}
    for key, record in index["records"].items():
        alias = market.aliases.get((record["source"], record["listing_id"]))
        if alias is not None:
            groups.setdefault(alias, []).append(key)
    market.disputed_aliases = {key for keys in groups.values() if len(keys) > 1 for key in keys}
    for field in ("reviews", "image_reviews"):
        overlays = document.get(field, {})
        if not isinstance(overlays, dict) or set(overlays) - set(index["records"]):
            raise ValueError("Unknown discovery key in " + field)
    return market


def _recognition(record, image, cutoff, catalog_revision, prior):
    rev = di.digest([record["key"], record["material_revision"], image, catalog_revision])
    if prior and prior.get("recognition_revision") == rev and prior.get("recognition") is not None:
        return rev, copy.deepcopy(prior["recognition_input"]), copy.deepcopy(prior["recognition"]), list(prior["image_gaps"]), True
    row, gaps = recognition_input(record, image, cutoff)
    return rev, row, recognize(row), gaps, False


def _compact_deferred(result, enabled, overlay, image):
    # Only summary-only deferrals are disposable detailed recognition work.
    # Reviewed results and all possible candidates retain the full contract.
    if (enabled and overlay is None and image is None
            and result.get("state") == "pending"
            and result.get("detail_screen", {}).get("decision") == "defer"
            and not result.get("acknowledgement") and not result.get("opportunity")):
        result = {k:v for k,v in result.items() if k not in {
            "recognition_input", "recognition", "image_gaps", "material_conflicts",
            "reviewed_facts", "opportunity"}}
        result["compact_deferred"] = True
    return result


def _fx_lease(record, market):
    currency = record["fields"].get("currency",{}).get("value")
    if currency not in (None,"EUR") and market.fx_table is not None:
        return [market.fx_table["revision"]]
    return []


def _work(record, document, market, index_revision, catalog_revision, prior=None):
    key = record["key"]
    overlay = document.get("reviews", {}).get(key)
    image = document.get("image_reviews", {}).get(key)
    max_age = document.get("max_acquisition_age_seconds")
    compact = document.get("compact_deferred_cache", False)
    if type(compact) is not bool:
        raise ValueError("compact_deferred_cache must be boolean")
    if prior and prior.get("compact_deferred"):
        # No reviewed facts or image overlays were present at compaction.
        # Reconstruct the same work lease, not an independent screening rule.
        if compact and overlay is None and image is None:
            row, _, _, _ = _facts(record, None, market.cutoff, max_age)
            disputed = key in market.disputed_aliases
            if disputed:
                row["status"] = "review_required"
            rev = di.digest([key, record["material_revision"], None, catalog_revision])
            work = di.digest([rev, None, market.revision, market.fresh,
                              document.get("max_valuation_age_seconds"), max_age, row["status"], disputed, *_fx_lease(record,market)])
            if (prior.get("work_revision") == work and prior.get("recognition_revision") == rev
                    and prior.get("material_revision") == record["material_revision"]
                    and prior.get("state") == "pending"
                    and prior.get("detail_screen", {}).get("decision") == "defer"):
                return copy.deepcopy(prior), True, True
        prior = None
    # Reuse recognition across valuation-only changes. For an explicit completion
    # use the current indexed observation time so independent apply can reproduce it.
    if overlay and proof(overlay.get("completion_proof")) and prior and (
            prior.get("recognition_input", {}).get("observed_utc") !=
            (record["last_retrieved_utc"] or document["cutoff"])):
        prior = None
    rev, rinput, recognition, image_gaps, reused = _recognition(record, image,
                                                document["cutoff"], catalog_revision, prior)
    row, facts, gaps, age = _facts(record, overlay, market.cutoff, max_age)
    if key in market.disputed_aliases:
        row["status"] = "review_required"
        gaps.append("known cross-post acquisition requires reconciliation")
    # Cache only successful work at identical material, review, valuation and
    # freshness class. Original result cutoff/age remain visible on cache hits.
    work_revision = di.digest([rev, overlay, market.revision, market.fresh,
                              document.get("max_valuation_age_seconds"), max_age, row["status"],
                              key in market.disputed_aliases, *_fx_lease(record,market)])
    if (prior and prior.get("work_revision") == work_revision and prior.get("state") != "failed"
            and not prior.get("acknowledgement")):
        return _compact_deferred(copy.deepcopy(prior), compact, overlay, image), reused, True
    gaps += image_gaps
    if market.revision is None:
        gaps.append("valuation missing")
    elif not market.fresh:
        gaps.append("valuation freshness unestablished or stale")
    decision = screen(row, market)
    detail = median_detail_screen(record, recognition, facts, overlay, market)
    evaluation = (_candidate(record, overlay, row, facts, rinput, market, index_revision)
                  if overlay is not None and decision["decision"] not in {"archive", "exclude"} else None)
    if evaluation is not None and not completed_routes(evaluation["candidates"][0]):
        gaps.append("economic review incomplete")
    result = serial(dict(key=key, material_revision=record["material_revision"],
        recognition_revision=rev, recognition_input=rinput, recognition=recognition,
        image_gaps=image_gaps, work_revision=work_revision, reviewed_facts=facts,
        material_conflicts={k: copy.deepcopy(f) for k, f in record["fields"].items() if f["alternatives"]},
        decision=decision, detail_screen=detail, opportunity=evaluation, gaps=sorted(set(gaps)),
        status_as_of_age_seconds=age, evaluated_at=document["cutoff"],
        valuation_revision=market.revision, valuation_age_seconds=market.age,
        valuation_freshness_established=market.fresh, state="pending"))
    if detail.get("hwindex_priority") and row["status"] not in TERMINAL | {"fetch_failed", "review_required"}:
        result["hwindex_alert"] = dict(listing_key=key, url=record["url"],
            ask_eur=detail["ask_eur"], material_revision=record["material_revision"],
            availability=("reviewed_active" if row["status"] == "active" and row["offer_type"] == "hardware" else "needs_live_verification"),
            context=detail.get("hwindex_context") or detail.get("hwindex_pc_context") or detail.get("hwindex_approximate_context"),
            condition_and_net_profit_require_review=True)
        if detail.get("hwindex_approximate_context"):
            result["hwindex_alert"]["approximate_model_context"] = detail["hwindex_approximate_context"]
            result["hwindex_alert"]["exact_model_verification_required"] = True
    # Explicit human completion is necessary, never sufficient by itself. A
    # completed economic review may use paid or clearly labelled provisional net.
    final = None
    if overlay and proof(overlay.get("completion_proof")) and market.fresh and record["listing_id"] is not None:
        if decision["decision"] in {"archive", "exclude"} and row["status"] not in {"fetch_failed", "review_required"}:
            final = {"archive":"archived", "exclude":"excluded"}[decision["decision"]]
        elif evaluation and completed_routes(evaluation["candidates"][0]) and not any(
                g.startswith(("conflicting material", "unreviewed exact", "unknown acquisition"))
                for g in gaps):
            final = "evaluated"
    if final:
        result["state"] = final
        result["acknowledgement"] = dict(key=key, material_revision=record["material_revision"],
            valuation_revision=market.revision, state=final, proof=overlay["completion_proof"],
            review_revision=di.digest(overlay), result_revision=di.digest(result),
            evaluated_at=document["cutoff"])
    return _compact_deferred(result, compact, overlay, image), reused, False


def verify_report(report):
    body = {k:v for k,v in report.items() if k != "revision"}
    if body.get("schema") != SCHEMA or di.digest(body) != report.get("revision"):
        raise ValueError("Invalid bridge report revision")
    return body


def _skip_final(record, market):
    return record["state"] in di.FINAL and not (
        record["state"] == "evaluated" and (
            record["evaluation"].get("valuation_revision") != market.revision or not market.fresh))


def run(index, snapshot, document, previous=None):
    """Produce a pure staged work report; no evaluation state is published."""
    market = _context(index, snapshot, document)
    pipeline = implementation_revision()
    old = verify_report(previous)["results"] if previous is not None else {}
    if previous is not None and previous.get("implementation_revision") != pipeline:
        old = {}
    if previous is not None and utc(previous["cutoff"]) > market.cutoff:
        raise ValueError("Out-of-order bridge cache")
    catalog_revision = load_catalog()["revision"]
    results, acks, skipped, revaluation = {}, [], [], []
    counts = dict(recognition_run=0, recognition_reused=0, work_reused=0,
                  work_run=0, failed=0, skipped_final=0, needs_revaluation=0)
    for key, record in sorted(index["records"].items()):
        # Final terminal/excluded reviews do not reopen on a valuation-only change.
        # Completed economic reviews are historical if the valuation pin changes.
        if record["state"] in di.FINAL:
            if _skip_final(record, market):
                skipped.append(key)
                counts["skipped_final"] += 1
                continue
            if key not in document.get("reviews", {}):
                revaluation.append(key)
                counts["needs_revaluation"] += 1
                continue
        try:
            result, reused, cached = _work(record, document, market, index["revision"],
                                           catalog_revision, old.get(key))
            counts["recognition_reused" if reused else "recognition_run"] += 1
            counts["work_reused" if cached else "work_run"] += 1
            if result.get("acknowledgement"):
                acks.append(result["acknowledgement"])
        except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError, RuntimeError) as exc:
            # One malformed review or failed engine invocation must not consume
            # pending work or stop unrelated records. A retry is never cached.
            result = dict(key=key, material_revision=record["material_revision"], state="failed",
                          error_type=type(exc).__name__, error=str(exc), evaluated_at=document["cutoff"],
                          valuation_revision=market.revision)
            counts["failed"] += 1
        results[key] = result
    pending = sorted(set(revaluation) | {k for k,r in results.items() if r["state"] not in di.FINAL})
    deferred = [k for k in pending if results.get(k, {}).get("detail_screen", {}).get("decision") == "defer"]
    deferred_set = set(deferred)
    detail_queue = sorted((k for k in pending if k not in deferred_set),
                          key=lambda k: (results.get(k, {}).get("detail_screen", {}).get("decision") != "priority", k))
    counts.update(detail_deferred=len(deferred), detail_queue=len(detail_queue),
                  detail_priority=sum(results.get(k, {}).get("detail_screen", {}).get("decision") == "priority" for k in detail_queue))
    counts.update(total_records=len(index["records"]), pending=len(pending),
                  staged_final=len(acks), reviewed_opportunities=sum(r.get("opportunity") is not None for r in results.values()))
    report = dict(schema=SCHEMA, base_revision=index["revision"],
        valuation_revision=market.revision, valuation_cutoff=snapshot["cutoff"] if snapshot else None,
        cutoff=document["cutoff"], request_revision=di.digest(document), catalog_revision=catalog_revision,
        implementation_revision=pipeline,
        counts=counts, results=results, acknowledgements=acks, skipped_final=skipped,
        needs_revaluation=revaluation, pending=pending, deferred_detail=deferred, detail_queue=detail_queue)
    if market.hwindex is not None:
        leads = []
        comparable_previous = previous is not None and previous.get("implementation_revision") == pipeline
        for k, result in sorted(results.items()):
            alert = result.get("hwindex_alert")
            if not alert:
                continue
            prior = old.get(k, {}).get("hwindex_alert") or {}
            if (prior.get("material_revision") == alert["material_revision"] and
                    prior.get("availability") == alert["availability"]):
                continue
            event = ("first_evaluation" if not comparable_previous else "newly_seen" if k not in old else
                     "material_or_signal_changed")
            leads.append(dict(alert, event=event))
        report["hwindex_leads"] = leads
    return di.seal(report)


def apply(index, snapshot, document, report):
    """Stage exact reviewed acknowledgements through the existing index engine.

    Recompute each proposed final result independently (not from the cache).
    Restore traversal metadata: review completion is not a source scan.
    """
    body = verify_report(report)
    market = _context(index, snapshot, document)
    if (body["base_revision"] != index["revision"] or body["valuation_revision"] != market.revision
            or body["request_revision"] != di.digest(document) or body["cutoff"] != document["cutoff"]):
        raise ValueError("Stale bridge acknowledgement base or valuation/review")
    catalog_revision = load_catalog()["revision"]
    if body["catalog_revision"] != catalog_revision or body.get("implementation_revision") != implementation_revision():
        raise ValueError("Recognition catalog or implementation changed")
    acks, seen = body["acknowledgements"], set()
    for ack in acks:
        key = ack["key"]
        if key in seen or key not in index["records"]:
            raise ValueError("Duplicate or unknown acknowledgement")
        seen.add(key)
        record = index["records"][key]
        if _skip_final(record, market):
            raise ValueError("Already completed acknowledgement")
        recomputed, _, _ = _work(record, document, market, index["revision"], catalog_revision)
        if (recomputed.get("acknowledgement") != ack or body["results"].get(key) != recomputed
                or ack["material_revision"] != record["material_revision"]):
            raise ValueError("Acknowledgement not supported by exact reviewed result")
    if not acks:
        return copy.deepcopy(index)
    scope = dict(source="discovery-bridge-evaluation", query="", category="review",
                 filters={}, sort="none")
    staged = di.advance(index, dict(base_revision=index["revision"], cutoff=document["cutoff"],
        scope=scope, status="partial", proof="review-only staged acknowledgements",
        observations=[], evaluations=acks))["index"]
    out = di.verify(staged)
    out["scopes"] = copy.deepcopy(index["scopes"])
    out["last_cutoff"] = index["last_cutoff"]
    return di.seal(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("request", type=Path)
    parser.add_argument("--valuation", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--apply-report", type=Path)
    args = parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig")) if path else None
    index, document, snapshot = read(args.index), read(args.request), read(args.valuation)
    result = (apply(index, snapshot, document, read(args.apply_report)) if args.apply_report
              else run(index, snapshot, document, read(args.previous)))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
