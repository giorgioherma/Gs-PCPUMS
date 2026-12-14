"""Screen one reviewed desktop against separate component payments."""
import csv
import json
import sys
from datetime import date
from decimal import Decimal

from exits import COSTS, evidence_index, evaluate as evaluate_exits
from resale import cohort
from tracking import euros


def screen(pc, rows, start, end):
    return scan([pc], rows, start, end)[0]


def scan(pcs, rows, start, end):
    index = evidence_index(rows, start, end)
    results = {}
    for pc in pcs:
        key = pc["listing"].strip()
        if not key:
            raise ValueError("Missing canonical listing ID")
        result = evaluate(pc, index, start, end)
        if results.setdefault(key, result) != result:
            raise ValueError("Reconcile conflicting desktop revisions")
    return list(results.values())


def evaluate(pc, index, start, end):
    if pc["kind"] != "desktop" or pc["complete_at_ask"] is not True:
        raise ValueError("Confirm one complete desktop at this price")
    ask = euros(pc["ask_eur"])
    costs = pc.get("costs_eur", {})
    if set(costs) - set(COSTS):
        raise ValueError("Unknown cost category")
    missing = [k for k in COSTS if costs.get(k) is None]
    known = sum((euros(str(v)) if v not in (0, "0", "0.00") else Decimal(0)
                 for v in costs.values() if v is not None), Decimal(0))
    used, parts, local, proxy = set(), [], [], []
    for p in pc["parts"]:
        slot = p["slot"].strip().lower()
        if not slot or slot in used:
            raise ValueError("One row per physical resale unit")
        used.add(slot)
        line = dict(slot=slot, sku=p.get("sku"), reason="unconfirmed")
        parts.append(line)
        if p.get("confirmed") is not True:
            continue
        if p["basis"] != "item":
            raise ValueError("Use item-only prices")
        ref = index.get(("component", *cohort(p)))
        if not ref or ref["evidence_score"] < 3:
            line.update(reason="no matched payment", evidence=ref)
            continue
        domestic = ref["evidence_score"] == 4
        stats = ref["preferred_paid"]
        (local if domestic else proxy).append(stats)
        line.update(reason=ref["strongest"], reference_source=ref["preferred_paid_source"], evidence=ref)

    def scenario(selected):
        if not selected:
            return None
        total = sum(Decimal(s["median_eur"]) for s in selected)
        low = (sum(Decimal(s["p25_eur"]) for s in selected)
               if all(s["p25_eur"] is not None for s in selected) else None)
        gap = total - ask
        return dict(priced=len(selected), subtotal_eur=total, gross_gap_eur=gap,
                    lower_quartile_sum_eur=low,
                    lower_gap_eur=low-ask if low is not None else None,
                    above_ask=gap > 0, after_known_costs_eur=gap-known,
                    after_all_costs_eur=None if missing else gap-known,
                    provisional=any(s["n"] == 1 for s in selected))

    return dict(listing=pc["listing"], start=str(start), end=str(end), ask_eur=ask,
                known_costs_eur=known, missing_costs=missing, parts=parts,
                SI=scenario(local), SI_with_EU_fallback=scenario(local+proxy) if proxy else None,
                destination_markets=evaluate_exits([dict(p, kind="component") for p in pc["parts"]],
                                                  index, ask, pc.get("destination_terms")))


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as pc, open(
            sys.argv[2], newline="", encoding="utf-8-sig") as sales:
        data = json.load(pc)
        print(json.dumps(scan(data if isinstance(data, list) else [data], csv.DictReader(sales),
                                date.fromisoformat(sys.argv[3]), date.fromisoformat(sys.argv[4])),
                         default=str, indent=2))
