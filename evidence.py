"""Ordinal price evidence for manually reconciled snapshots. No deal ranking."""
import csv
import json
import sys
from collections import defaultdict
from datetime import date
from statistics import median

from resale import EU, MATCH, cohort, spread, paid_origins, price_relevance
from tracking import euros, utc


def describe(sample):
    prices = list(sample.values())
    if not prices:
        return {"n": 0}
    return dict(n=len(prices), ids=sorted(sample), min_eur=str(min(prices)),
                median_eur=str(median(prices)), max_eur=str(max(prices)),
                **spread(prices))


def evidence(rows, start, end):
    """Inclusive UTC dates. One reconciled item per marketed unit and cycle."""
    if start > end:
        raise ValueError("Invalid window")
    items = {}
    for r in rows:
        if r["origin"] not in EU or r["kind"] not in {"component", "desktop"}:
            continue
        stamp = utc(r["observed_utc"])
        if stamp.tzinfo is None or stamp.utcoffset().total_seconds() != 0:
            raise ValueError("UTC time required")
        if not start <= stamp.date() <= end or r["status"] == "fetch_failed":
            continue
        key = (r["kind"], *cohort(r))
        uid = r["item_id"].strip()
        if not uid or not r["url"].strip():
            raise ValueError("Missing identity or source")
        origin = r["origin"]
        state = items.setdefault(uid, (key, origin, {}))
        if state[:2] != (key, origin):
            raise ValueError("Conflicting unit or configuration")
        events = state[2]
        status = r["status"]
        value = sold = None
        if status == "verified_sale":
            sold = date.fromisoformat(r["sold"])
            if sold > stamp.date() or r["proof"].strip().lower() in {"", "unknown"}:
                raise ValueError("Invalid payment evidence")
            value = euros(r["paid_eur"])
        elif status == "active":
            value = euros(r["ask_eur"])
        elif status not in {"sold_unknown", "withdrawn", "expired", "unresolved"}:
            raise ValueError("Unrecognized status")
        event = (status, value, sold)
        if events.setdefault(stamp, event) != event:
            raise ValueError("Conflicting observations")

    groups = defaultdict(lambda: defaultdict(dict))
    activity = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for uid, (key, origin, events) in items.items():
        bucket = groups[key][origin]
        payments = {e for e in events.values() if e[0] == "verified_sale"}
        status, price, sold = events[max(events)]
        if len(payments) > 1 or (payments and status == "active"):
            raise ValueError("Reconcile disputed payment or relist")
        if payments:
            _, price, sold = payments.pop()
            label = "paid" if start <= sold <= end else "late"
        else:
            label = "ask" if status == "active" else "excluded"
        bucket.setdefault(label, {})[uid] = price
        counts = activity[key][origin]
        counts['reviewed_items'] += 1
        counts[{'ask': 'active', 'paid': 'verified_sales', 'late': 'late_payments'}.get(label, status)] += 1
        if label == 'ask':
            asks = [e[1] for _, e in sorted(events.items()) if e[0] == 'active']
            if any(b < a for a, b in zip(asks, asks[1:])):
                counts['active_with_observed_cut'] += 1

    result = []
    for key, countries in sorted(groups.items()):
        def collect(label, local):
            return {i: p for country, data in countries.items() if (country == "SI") == local
                    for i, p in data.get(label, {}).items()}

        levels = [("EU_ask", collect("ask", False)), ("SI_ask", collect("ask", True)),
                  ("EU_proxy", collect("paid", False)), ("SI_paid", collect("paid", True))]
        score = max((i for i, (_, s) in enumerate(levels, 1) if s), default=0)
        paid_countries = {c: data["paid"] for c, data in countries.items() if data.get("paid")}
        selected, source = paid_origins(paid_countries)
        preferred = {i: p for c in selected for i, p in paid_countries[c].items()}
        relevance = max((price_relevance(c, label) for c, data in countries.items()
                         for label in ("ask", "paid") if data.get(label)), default=0)
        result.append(dict(zip(("kind", *MATCH), key),
                           reference_relevance=relevance,
                           evidence_score=score, strongest=levels[score-1][0] if score else None,
                           strongest_n=len(levels[score-1][1]) if score else 0,
                           by_country={c: {k: dict(describe(v), reference_relevance=price_relevance(c, k))
                                           if k in {"ask", "paid"} else sorted(v)
                                           for k, v in data.items()}
                                       for c, data in sorted(countries.items())},
                           market_activity={c: dict(
                               {k: counts.get(k, 0) for k in (
                                   'reviewed_items', 'active', 'verified_sales', 'sold_unknown',
                                   'late_payments', 'expired', 'withdrawn', 'unresolved',
                                   'active_with_observed_cut')},
                               scope='reviewed_sample_only', coverage='not_established',
                               no_in_window_sale_observed=not (counts['verified_sales'] or counts['sold_unknown']))
                               for c, counts in sorted(activity[key].items())},
                           EU_proxy=describe(levels[2][1]),
                           HR_proxy=describe(paid_countries.get("HR", {})),
                           preferred_paid_source=source if preferred else None,
                           preferred_paid_origins=selected,
                           preferred_paid=describe(preferred)))
    return result


if __name__ == "__main__":
    with open(sys.argv[1], newline="", encoding="utf-8-sig") as f:
        print(json.dumps(evidence(csv.DictReader(f), date.fromisoformat(sys.argv[2]),
                                  date.fromisoformat(sys.argv[3])), indent=2))
