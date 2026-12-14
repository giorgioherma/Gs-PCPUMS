"""Experimental warning points for reviewed observations. No alert or purchase decisions."""
import json
import sys

# Retain the strongest related clue within a family.
RULES = {
    "unrelated_photo_reuse": ("provenance", 35),
    "copied_description": ("provenance", 15),
    "stock_only": ("provenance", 10),
    "photo_mismatch": ("specification", 30),
    "inconsistent_specs": ("specification", 15),
    "low_price": ("pricing", 10),
    "extreme_price": ("pricing", 20),
    "cheap_inventory": ("pricing", 20),
    "new_account": ("history", 10),
    "pickup_refused": ("availability", 20),
    "pressure": ("pressure", 10),
}
PAYMENT = {"external_payment_link": ("payment", 40), "unprotected_advance": ("payment", 30)}
CHECKS = ("description", "photos", "seller_history", "comparables")
ROUTES = {"pickup", "shipping"}


def band(points):
    return ("low", "moderate", "elevated", "high", "critical")[min(4, points // 20)]


def score(flags, rules):
    groups = {}
    for flag, ref in flags.items():
        if flag not in rules or not isinstance(ref, str) or not ref.strip():
            raise ValueError("Unknown warning or missing evidence reference")
        group, weight = rules[flag]
        groups[group] = max(weight, groups.get(group, 0))
    return groups


def assess(row):
    checked = row.get("checked", [])
    routes = row.get("routes", {})
    if not isinstance(checked, list) or set(checked) - set(CHECKS):
        raise ValueError("Unknown check")
    if not isinstance(routes, dict) or set(routes) - ROUTES:
        raise ValueError("Unknown acquisition route")
    flags = row.get("flags", {})
    base = score(flags, RULES)
    missing = sorted(set(CHECKS) - set(checked))

    def result(groups, gaps):
        points = min(100, sum(groups.values()))
        return dict(points=points, missing=gaps, groups=groups,
                    assessment="insufficient coverage" if gaps and points < 20 else band(points))

    out = dict(listing=row["listing"], version="v1", mode="observe", flags=flags,
               listing_risk=result(base, missing), routes={},
               unassessed_routes=sorted(ROUTES - set(routes)))
    for name, route in routes.items():
        payment = route.get("flags", {})
        groups = dict(base, **score(payment, PAYMENT))
        gaps = missing + ([] if route.get("terms_checked") is True else ["payment terms"])
        out["routes"][name] = dict(result(groups, gaps), flags=payment,
                                   payment_warning=bool(payment))
    return out


def summarize_reviews(reviews):
    """Expose evidence-backed warnings and coverage gaps without ranking/filtering."""
    by_item = {}
    for r in reviews:
        item = r["listing"]
        if by_item.setdefault(item, r) != r:
            raise ValueError("Reconcile conflicting risk assessments")
    flagged, payment, incomplete = [], [], []
    for item, r in sorted(by_item.items()):
        payment_routes = sorted(name for name, route in r["routes"].items()
                                if route["payment_warning"])
        if r["flags"] or payment_routes:
            flagged.append(item)
        if payment_routes:
            payment.append(dict(item=item, routes=payment_routes))
        if r["listing_risk"]["missing"]:
            incomplete.append(item)
    return dict(assessed_items=len(by_item), flagged_items=flagged,
                payment_warnings=payment, incomplete_listing_checks=incomplete,
                mode="observe")


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps([assess(r) for r in json.load(f)], indent=2))
