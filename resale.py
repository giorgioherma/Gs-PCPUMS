"""Offline component sales. Only manually reconciled, single-item EUR events."""
import csv
import json
import sys
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from statistics import median

EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
MATCH = ("sku", "condition", "warranty", "months_left", "transfer", "box",
         "receipt", "accessories", "seller", "basis")
FIELDS = ("sale_id", "origin", "sold", "observed_utc", "url", "proof", "paid_eur")
STATES = {"new_sealed", "new_open", "used_working", "refurbished", "faulty"}
FLAGS = {"yes", "no", "unknown"}


def valuation_condition(condition):
    """Two business valuation classes, independent of raw reviewed condition."""
    if condition == "new_sealed":
        return "new_sealed"
    if condition in {"used_working", "new_open", "refurbished"}:
        return "used_working"
    return None


def cohort(r):
    if any(not r[k].strip() for k in MATCH):
        raise ValueError("Missing match field")
    if r["condition"] not in STATES or r["sku"] == "unknown":
        raise ValueError("Unresolved component")
    if r["basis"] not in {"item", "delivered"} or r["seller"] not in {"private", "business", "unknown"}:
        raise ValueError("Invalid price basis or seller")
    if any(r[k] not in FLAGS for k in ("box", "receipt", "transfer")):
        raise ValueError("Invalid evidence flag")
    if r["warranty"] not in {"confirmed", "claimed", "expired", "none", "unknown"}:
        raise ValueError("Invalid warranty")
    months = r["months_left"]
    if months != "unknown" and (not months.isdecimal() or r["warranty"] not in {"confirmed", "claimed"}):
        raise ValueError("Invalid remaining term")
    if r["transfer"] == "yes" and r["warranty"] != "confirmed":
        raise ValueError("Unverified transfer")
    return tuple(r[k] for k in MATCH)


def spread(values):
    """Inclusive linear quartiles for paid prices, never a forecast interval."""
    data = sorted(values)
    if len(data) < 2:
        return {"p25_eur": None, "p75_eur": None}

    def percentile(q):
        i, rem = divmod((len(data) - 1) * q, 4)
        value = data[i] + (data[i+1] - data[i]) * rem / 4
        return str(value.quantize(Decimal(".01")))

    return {"p25_eur": percentile(1), "p75_eur": percentile(3)}


def price_relevance(origin, label):
    """Ordinal Slovenian resale-reference relevance v1, not predictive accuracy."""
    if origin not in EU or label not in {"ask", "paid"}:
        return 0
    geography = 3 if origin == "SI" else 2 if origin == "HR" else 1
    return geography + (3 if label == "paid" else 0)


def paid_origins(countries):
    """Choose one reference population; never blend local and proxy payments."""
    if "SI" in countries:
        return ["SI"], "SI"
    if "HR" in countries:
        return ["HR"], "HR_proxy"
    return sorted(countries), "EU_proxy"


def summarize(rows, start, end):
    """Inclusive UTC dates. A missing population yields no reference."""
    if start > end:
        raise ValueError("Invalid sale window")
    groups = defaultdict(lambda: defaultdict(dict))
    seen = {}
    for r in rows:
        if r["status"] != "verified_sale" or r["kind"] != "component":
            continue
        if not all(r[k].strip() for k in FIELDS + MATCH):
            raise ValueError("Incomplete transaction")
        stamp = datetime.fromisoformat(r["observed_utc"])
        sold = date.fromisoformat(r["sold"])
        if not r["observed_utc"].endswith("Z") or sold > stamp.date():
            raise ValueError("Invalid observation time")
        if not start <= sold <= stamp.date() <= end or r["origin"] not in EU:
            continue
        key = cohort(r)
        amount = Decimal(r["paid_eur"])
        if not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal(".01")):
            raise ValueError("Invalid sale price")
        identity = key, r["origin"], sold, amount
        sid = r["sale_id"]
        if seen.setdefault(sid, identity) != identity:
            raise ValueError("Conflicting sale ID")
        groups[key][r["origin"]][sid] = amount

    result = []
    for key, countries in sorted(groups.items()):
        selected, source = paid_origins(countries)
        sample = {sid: value for c in selected for sid, value in countries[c].items()}
        result.append(dict(zip(MATCH, key), source=source, selected_origins=selected, provisional=len(sample) == 1,
                           reference_relevance=max(price_relevance(c, "paid") for c in selected),
                           median_eur=str(median(sample.values())), n=len(sample),
                           sales=sorted(sample), **spread(sample.values()), by_country={
                               c: {"n": len(values), "median_eur": str(median(values.values())),
                                   "reference_relevance": price_relevance(c, "paid")}
                               for c, values in sorted(countries.items())}))
    return result


if __name__ == "__main__":
    with open(sys.argv[1], newline="", encoding="utf-8-sig") as f:
        print(json.dumps(summarize(csv.DictReader(f), date.fromisoformat(sys.argv[2]),
                                   date.fromisoformat(sys.argv[3])), indent=2))
