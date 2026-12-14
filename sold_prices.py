"""Sale-associated ASK evidence, never verified settlement or active supply."""
from collections import defaultdict

from evidence import describe
from lifecycle import text
from resale import EU, MATCH, cohort
from tracking import euros, utc

TYPES = {"pre_marker_ask", "marker_displayed_ask"}


def reviewed_match(event):
    match = {k: event["match"][k] for k in MATCH}
    cohort(match)
    text(event, "match_proof")
    return match


def source_time(event):
    # Retrieval time alone is not the chronology of a cached source page.
    if not event.get("source_observed_utc"):
        return None
    text(event, "source_time_proof")
    value = utc(event["source_observed_utc"])
    if value > utc(event["observed_utc"]):
        raise ValueError("Source observation after retrieval")
    return value


def project(item, selection, start, cutoff):
    """Select separate reviewed proxies; retain gaps rather than invent a price."""
    markers = [e for e in item["history"] if e["status"] == "sold_unknown"]
    if not markers:
        return [], []
    gaps = []
    def gap(reason):
        gaps.append(dict(item=item["item"], reason=reason))
    if item["status"] != "sold_unknown" or item["failed_refresh"]:
        gap("marker not current in successful replay")
        return [], gaps
    first = min(utc(e["observed_utc"]) for e in markers)
    if not start <= first.date() <= cutoff.date():
        gap("first observed marker outside window")
        return [], gaps
    if any(e["status"] == "active" and utc(e["observed_utc"]) >= first
           for e in item["history"]):
        gap("reactivation or cross-source order requires cycle review")
        return [], gaps
    if not selection or selection.get("admitted") is not True:
        gap("pending reviewed admission")
        return [], gaps
    if item["origin"] not in EU or item["kind"] not in {"component", "desktop"}:
        gap("unknown origin or non-comparable lot")
        return [], gaps
    # Require consistent exact reviewed cohort across first/current markers.
    try:
        matches = [reviewed_match(e) for e in markers]
    except (KeyError, TypeError, ValueError, AttributeError):
        gap("missing or invalid reviewed marker cohort")
        return [], gaps
    if any(m != matches[0] for m in matches):
        gap("conflicting marker cohorts")
        return [], gaps
    match = matches[0]
    candidates = defaultdict(list)
    disputed = set()
    by_source = defaultdict(list)
    for e in markers:
        by_source[e["source"], e["listing_id"]].append(e)
    for alias, events in sorted(by_source.items()):
        marker = events[0]
        common = dict(match, item=item["item"], origin=item["origin"], kind=item["kind"],
                      purpose=selection["purpose"], admission_proof=text(selection, "admission_proof"),
                      source=marker["source"], listing_id=marker["listing_id"], url=marker["url"],
                      first_marker_observed_utc=first.isoformat().replace("+00:00", "Z"),
                      marker_observed_utc=marker["observed_utc"], marker_evidence=marker["evidence"],
                      marker_match_proof=marker["match_proof"])
        # A contemporaneous displayed ask is a separate, explicitly reviewed
        # fact. A legacy snapshot_ask_eur is not an implicit admission.
        displayed = []
        for e in events:
            if e.get("sold_displayed_ask_eur") is not None:
                try:
                    value = euros(text(e, "sold_displayed_ask_eur"))
                    proof = text(e, "sold_displayed_ask_proof")
                    displayed.append((value, e, proof))
                except (ValueError, TypeError, ArithmeticError):
                    gap("invalid displayed ask evidence")
                    disputed.add("marker_displayed_ask")
                    displayed = []
                    break
        if displayed:
            if len({v for v, _, _ in displayed}) != 1:
                gap("conflicting displayed asks on source")
                disputed.add("marker_displayed_ask")
            else:
                value, e, proof = displayed[0]
                candidates["marker_displayed_ask"].append(dict(
                    common, series="marker_displayed_ask", ask_eur=str(value),
                    marker_observed_utc=e["observed_utc"], marker_evidence=e["evidence"],
                    marker_match_proof=e["match_proof"], price_observed_utc=e["observed_utc"],
                    price_evidence=e["evidence"], price_proof=proof,
                    price_source_observed_utc=None, marker_source_observed_utc=None))
        # Last active observation on this SAME listing, not a cross-post price.
        active = [e for e in item["history"] if (e["source"], e["listing_id"]) == alias
                  and e["status"] == "active" and utc(e["observed_utc"]) < utc(marker["observed_utc"])]
        if active:
            last = active[-1]
            try:
                price_time, marker_time = source_time(last), source_time(marker)
                times = [source_time(e) for e in active]
                if (price_time is None or marker_time is None or any(t is None for t in times)
                        or price_time != max(times) or not price_time < marker_time):
                    raise ValueError("unverified chronological order")
                if reviewed_match(last) != match:
                    raise ValueError("cohort changed")
                value = euros(text(last, "ask_eur"))
                # Reject contradictory earlier observations at same source time.
                if any(t == price_time and (e.get("ask_eur") != last["ask_eur"]
                       or e.get("match") != last["match"]) for e, t in zip(active, times)):
                    disputed.add("pre_marker_ask")
                    raise ValueError("conflicting source time")
                candidates["pre_marker_ask"].append(dict(
                    common, series="pre_marker_ask", ask_eur=str(value),
                    price_observed_utc=last["observed_utc"], price_evidence=last["evidence"],
                    price_proof=last["match_proof"],
                    price_source_observed_utc=last["source_observed_utc"],
                    marker_source_observed_utc=marker["source_observed_utc"],
                    price_time_proof=last["source_time_proof"],
                    marker_time_proof=marker["source_time_proof"]))
            except (KeyError, ValueError, TypeError, ArithmeticError, AttributeError):
                gap("missing or ambiguous same-source pre-marker ask or chronology")
    rows = []
    for series, values in sorted(candidates.items()):
        if series in disputed:
            gap("unreconciled source evidence for " + series)
        elif len({euros(r["ask_eur"]) for r in values}) != 1:
            gap("conflicting cross-post " + series)
        else:
            rows.append(min(values, key=lambda r: (utc(r["marker_observed_utc"]), r["source"], r["listing_id"])))
    if not rows:
        gap("no eligible sold-associated ask")
    return rows, gaps


def summarize(rows, start, cutoff, aliases, admissions, outcome_items):
    """Recompute separate exact-cohort statistics from reviewed proxy rows."""
    seen, groups = set(), defaultdict(dict)
    alias_index = {(a["source"], a["listing_id"]): a["item"] for a in aliases}
    admitted = {a["item"]: a for a in admissions}
    outcomes = {r["item"]: r for r in outcome_items}
    for r in rows:
        series, item = r["series"], r["item"]
        key = (item, series)
        a = admitted.get(item, {})
        outcome = outcomes.get(item, {})
        if (series not in TYPES or key in seen or r["origin"] not in EU
                or r["kind"] not in {"component", "desktop"}
                or alias_index.get((r["source"], r["listing_id"])) != item
                or a.get("purpose") != r["purpose"]
                or outcome.get("purpose") != r["purpose"]
                or outcome.get("observed_status") != "sold_unknown" or outcome.get("failed_refresh") is not False
                or outcome.get("origin") != r["origin"] or outcome.get("kind") != r["kind"]
                or not outcome.get("first_marker_observed_utc")
                or utc(outcome["first_marker_observed_utc"]) != utc(r["first_marker_observed_utc"])
                or not a.get("admission_proof") or a["admission_proof"] != r["admission_proof"]):
            raise ValueError("Invalid sold-associated admission or identity")
        seen.add(key)
        for k in ("marker_evidence", "marker_match_proof", "price_evidence", "price_proof", "url"):
            text(r, k)
        first, marker, price = (utc(r[k]) for k in ("first_marker_observed_utc", "marker_observed_utc", "price_observed_utc"))
        if not (start <= first.date() and first <= marker <= cutoff and price <= cutoff):
            raise ValueError("Invalid sold-associated window")
        if series == "pre_marker_ask":
            pt, mt = utc(r["price_source_observed_utc"]), utc(r["marker_source_observed_utc"])
            if not (price < marker and pt <= price and mt <= marker and pt < mt):
                raise ValueError("Invalid pre-marker chronology")
            text(r, "price_time_proof")
            text(r, "marker_time_proof")
        elif price != marker or r["price_evidence"] != r["marker_evidence"]:
            raise ValueError("Displayed ask must share marker observation")
        g = (r["kind"], *cohort(r), r["origin"], series)
        groups[g][item] = euros(text(r, "ask_eur"))
    result = []
    for g, sample in sorted(groups.items()):
        related = [r for r in rows if (r["kind"], *cohort(r), r["origin"], r["series"]) == g]
        result.append(dict(zip(("kind", *MATCH, "origin", "series"), g), **describe(sample),
                           first_marker_observed_utc=min((r["first_marker_observed_utc"] for r in related), key=utc),
                           last_marker_observed_utc=max((r["marker_observed_utc"] for r in related), key=utc),
                           provisional=len(sample) == 1, price_type="historical_ask_not_payment"))
    return result


def build(state, selections, start, cutoff, aliases, admissions, outcome_items):
    rows, gaps = [], []
    for item in state["items"]:
        r, g = project(item, selections.get(item["item"]), start, cutoff)
        rows.extend(r)
        gaps.extend(g)
    return dict(basis="first reported marker observed in window; not sale date or verified price",
                rows=rows, series=summarize(rows, start, cutoff, aliases, admissions, outcome_items), gaps=gaps)
