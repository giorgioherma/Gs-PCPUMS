"""Ranked sale-associated ASK estimates, never payment or sale probability."""
from collections import defaultdict
from statistics import median

from evidence import describe
from lifecycle import replay, text
from resale import EU, MATCH, cohort
from sold_prices import reviewed_match, source_time
from tracking import euros, utc

WEIGHTS = {"reported_sold": 4, "strong_early_removal": 3, "early_removal": 2}
METHOD = "ordinal_4_3_2_weighted_median_v1_not_calibrated"


def observed_time(event):
    """Use a reviewed source observation or explicitly fresh direct observation."""
    if event.get("source_observed_utc"):
        return source_time(event)
    if event.get("live_status_proof"):
        text(event, "live_status_proof")
        return utc(event["observed_utc"])
    return None


def removal_inputs(state, selected):
    return [e for item in state["items"] if item["item"] in selected
            and any(e["status"] == "unresolved" and e.get("removal_evidence")
                    for e in item["history"]) for e in item["history"]]


def project(item, admission, start, cutoff):
    """An early disappearance is a prediction, not a lifecycle state change."""
    if item["status"] != "unresolved" or item["failed_refresh"]:
        return None, None, "current status, relist, conflict or failed refresh"
    candidates = []
    for source in item["sources"]:
        h = [e for e in item["history"] if (e["source"], e["listing_id"]) ==
             (source["source"], source["listing_id"])]
        active = [e for e in h if e["status"] == "active"]
        if not active:
            continue
        last = active[-1]
        previous_removal = [e for e in h if e["status"] == "unresolved"
                            and e.get("removal_evidence") and utc(e["observed_utc"]) < utc(last["observed_utc"])]
        if previous_removal:
            continue  # reactivated cycle needs explicit reconciliation
        removed = [e for e in h if e["status"] == "unresolved" and e.get("removal_evidence")
                   and utc(e["observed_utc"]) > utc(last["observed_utc"])]
        if not removed:
            continue
        first = removed[0]
        if any(e["status"] in {"expired", "withdrawn", "sold_unknown", "verified_sale"}
               for e in h):
            continue
        try:
            a, b = observed_time(last), observed_time(first)
            expiry = utc(text(last, "expected_expiry_utc"))
            expiry_proof = text(last, "expiry_proof")
            removal_proof = text(first, "removal_evidence")
            if a is None or b is None or not a < b < expiry or not start <= b.date() <= cutoff.date():
                continue
            if first.get("expected_expiry_utc") and utc(first["expected_expiry_utc"]) != expiry:
                continue  # inconsistent cycle
            if first.get("relist_proof") or first.get("withdrawal_proof") or first.get("moderation_proof"):
                continue
            if any(e.get("relist_proof") or e.get("withdrawal_proof") or e.get("moderation_proof")
                   for e in h if utc(e["observed_utc"]) >= utc(last["observed_utc"])):
                continue
        except (KeyError, ValueError, TypeError, AttributeError, ArithmeticError):
            continue
        supports = {}
        for field in ("reservation_proof", "competitive_price_proof"):
            if last.get(field):
                try:
                    supports[field] = text(last, field)
                except ValueError:
                    pass
        try:
            match = reviewed_match(last)
            price = euros(text(last, "ask_eur"))
        except (KeyError, ValueError, TypeError, AttributeError, ArithmeticError):
            match, price = None, None
        # A reviewed cut is supporting evidence, not proof of a negotiation.
        if price is not None:
            for prev in active[:-1]:
                try:
                    t = observed_time(prev)
                    if (t is not None and t < a and prev.get("expected_expiry_utc") == last["expected_expiry_utc"]
                            and reviewed_match(prev) == match and euros(text(prev, "ask_eur")) > price):
                        supports["observed_price_cut"] = prev["evidence"]
                except (KeyError, ValueError, TypeError, AttributeError, ArithmeticError):
                    continue
        tier = "strong_early_removal" if supports else "early_removal"
        outcome = dict(item=item["item"], origin=item["origin"], kind=item["kind"],
                       purpose=admission.get("purpose", "unselected"), tier=tier,
                       source=last["source"], listing_id=last["listing_id"], url=last["url"],
                       last_active_utc=a.isoformat().replace("+00:00", "Z"),
                       first_removed_utc=b.isoformat().replace("+00:00", "Z"),
                       expected_expiry_utc=last["expected_expiry_utc"], expiry_proof=expiry_proof,
                       remaining_lifetime_seconds=int((expiry-b).total_seconds()),
                       disappearance_interval_seconds=int((b-a).total_seconds()),
                       active_evidence=last["evidence"], removal_evidence=removal_proof,
                       removal_observation_evidence=first["evidence"], supporting_clues=supports,
                       posted_utc=None, posting_proof=None, age_at_removal_seconds=None,
                       outcome_is_prediction=True)
        if last.get("posted_utc") and last.get("posting_proof"):
            try:
                posted = utc(last["posted_utc"])
                if posted <= a:
                    outcome.update(posted_utc=last["posted_utc"], posting_proof=text(last, "posting_proof"),
                                   age_at_removal_seconds=int((b-posted).total_seconds()))
            except (ValueError, TypeError, AttributeError):
                pass
        row = None
        if (match is not None and price is not None and admission.get("admission_proof")
                and item["origin"] in EU and item["kind"] in {"component", "desktop"}
                and (not first.get("match") or first["match"] == last["match"])):
            row = dict(match, item=item["item"], origin=item["origin"], kind=item["kind"],
                       purpose=outcome["purpose"], tier=tier, weight=WEIGHTS[tier], ask_eur=str(price),
                       source=last["source"], listing_id=last["listing_id"], url=last["url"],
                       price_evidence=last["evidence"], outcome_evidence=first["evidence"],
                       price_observed_utc=last["observed_utc"], outcome_observed_utc=first["observed_utc"],
                       admission_proof=admission["admission_proof"], match_proof=last["match_proof"])
        candidates.append((outcome, row))
    if not candidates:
        return None, None, "no supported same-cycle early removal before known expiry"
    # Conflicting cross-post amounts or cohorts cannot be resolved by a stronger signal.
    rows = [r for _, r in candidates if r is not None]
    if len({(cohort(r), euros(r["ask_eur"])) for r in rows}) > 1:
        return None, None, "conflicting cross-post removal prices or cohorts"
    outcome, row = min(candidates, key=lambda x: (-WEIGHTS[x[0]["tier"]], x[0]["first_removed_utc"],
                                                x[0]["source"], x[0]["listing_id"]))
    # Keep one physical item; do not attach another alias's price to an outcome.
    return outcome, row, None if row else "prediction lacks admitted comparable price"


def sold_rows(proxy):
    """One item, one price: prefer a chronologically paired last ask."""
    items = defaultdict(dict)
    for r in proxy["rows"]:
        items[r["item"]][r["series"]] = r
    rows = []
    for item, series in sorted(items.items()):
        r = series.get("pre_marker_ask") or series["marker_displayed_ask"]
        rows.append(dict({k: r[k] for k in MATCH}, item=item, origin=r["origin"], kind=r["kind"],
                         purpose=r["purpose"], tier="reported_sold", weight=WEIGHTS["reported_sold"],
                         ask_eur=r["ask_eur"], source=r["source"], listing_id=r["listing_id"], url=r["url"],
                         price_evidence=r["price_evidence"], outcome_evidence=r["marker_evidence"],
                         price_observed_utc=r["price_observed_utc"], outcome_observed_utc=r["marker_observed_utc"],
                         admission_proof=r["admission_proof"], match_proof=r["marker_match_proof"],
                         proxy_series=r["series"]))
    return rows


def summarize(rows, excluded=()):
    """Weighted median of unique observed asks, not expected payment or confidence."""
    groups = defaultdict(list)
    seen = set()
    for r in rows:
        item = r["item"]
        if item in seen or r["weight"] != WEIGHTS.get(r["tier"]):
            raise ValueError("Invalid or duplicate approximate evidence")
        seen.add(item)
        if item not in excluded:
            groups[(r["kind"], *cohort(r), r["origin"])].append(r)
    result = []
    for k, sample in sorted(groups.items()):
        values = {r["item"]: euros(r["ask_eur"]) for r in sample}
        weighted = [values[r["item"]] for r in sample for _ in range(r["weight"])]
        stats = describe(values)
        tiers = {t: sum(r["tier"] == t for r in sample) for t in WEIGHTS}
        result.append(dict(zip(("kind", *MATCH, "origin"), k), **stats,
                           weighted_median_eur=str(median(weighted)),
                           evidence_weight_total=sum(r["weight"] for r in sample), tier_counts=tiers,
                           first_outcome_observed_utc=min((r["outcome_observed_utc"] for r in sample), key=utc),
                           last_outcome_observed_utc=max((r["outcome_observed_utc"] for r in sample), key=utc),
                           method=METHOD, provisional=True, price_type="sale_associated_ask_not_payment"))
    return result


def reference_index(rows, excluded=()):
    result = defaultdict(dict)
    for r in summarize(rows, excluded):
        result[(r["kind"], *cohort(r))][r["origin"]] = r
    return dict(result)


def build(inputs, proxy, start, cutoff, aliases, admissions, tracked):
    """Rebuild inference from the retained lifecycle slice, checking snapshot linkage."""
    state = replay(inputs, cutoff)
    admitted = {a["item"]: a for a in admissions}
    outcomes = {r["item"]: r for r in tracked}
    alias_set = {(a["item"], a["source"], a["listing_id"]) for a in aliases}
    rows, predictions, gaps = sold_rows(proxy), [], []
    for item in state["items"]:
        key = item["item"]
        tracked_item = outcomes.get(key, {})
        source_set = {(key, s["source"], s["listing_id"]) for s in item["sources"]}
        if (key not in admitted or source_set != {a for a in alias_set if a[0] == key}
                or tracked_item.get("observed_status") != item["status"]
                or tracked_item.get("failed_refresh") != item["failed_refresh"]
                or tracked_item.get("origin") != item["origin"] or tracked_item.get("kind") != item["kind"]
                or tracked_item.get("purpose") != admitted[key]["purpose"]):
            raise ValueError("Approximate evidence does not match lifecycle/admission")
        prediction, row, reason = project(item, admitted[key], start, cutoff)
        if prediction:
            predictions.append(prediction)
        if row:
            rows.append(row)
        if reason:
            gaps.append(dict(item=key, reason=reason))
    predicted = {p["item"] for p in predictions}
    weak = [dict(item=r["item"], purpose=r["purpose"], origin=r["origin"], kind=r["kind"],
                 observed_status=r["observed_status"], tier="weak_context_only")
            for r in tracked if r["purpose"] != "unselected" and not r["failed_refresh"]
            and r["observed_status"] in {"expired", "unresolved"} and r["item"] not in predicted]
    rows.sort(key=lambda r: r["item"])
    # Canonical, deduplicated order is part of the content-addressed projection.
    canonical_inputs = [e for item in state["items"] for e in item["history"]]
    return dict(method=METHOD, weights=WEIGHTS.copy(), rows=rows, predictions=predictions,
                weak_context=weak, gaps=gaps, references=summarize(rows), removal_inputs=canonical_inputs)
