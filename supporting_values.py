"""Provisional specification groups from admitted Scanner A observations only."""
from collections import defaultdict
from itertools import combinations
from statistics import median
from decimal import Decimal
from datetime import date
from resale import EU, STATES, cohort, spread
from tracking import euros, utc

CATEGORIES = {"ram", "psu", "case", "cooler"}
DDR = {"DDR", "DDR2", "DDR3", "DDR4", "DDR5", "DDR6"}


def token(v):
    if not isinstance(v, str) or not v.strip() or v.strip().lower() in {"unknown", "none"}:
        return None
    return v.strip().lower()


def positive(v):
    if type(v) is not int or v <= 0:
        raise ValueError("Positive integer specification required")
    return v


def specification(s):
    """No price, invented brand, or default condition in a specification key."""
    category = s["category"]
    if category not in CATEGORIES:
        raise ValueError("Unsupported supporting category")
    out = {"category": category}
    if category == "ram":
        generation = s.get("generation")
        if generation not in DDR or s.get("capacity_gb") is None:
            return None
        out.update(generation=generation, capacity_gb=positive(s["capacity_gb"]))
        if s.get("module_count") is not None:
            count = positive(s["module_count"])
            if out["capacity_gb"] % count:
                raise ValueError("Inconsistent RAM kit")
            out["module_count"] = count
        if token(s.get("brand")):
            out["brand"] = token(s["brand"])
        if token(s.get("form_factor")):
            out["form_factor"] = token(s["form_factor"])
    elif category == "psu":
        if s.get("wattage") is None:
            return None
        out["wattage"] = positive(s["wattage"])
        if token(s.get("quality")):
            out["quality"] = token(s["quality"])
    elif token(s.get("type")):
        out["type"] = token(s["type"])
    return out


def key(d):
    return tuple(sorted(d.items()))


def projections(s):
    """Broad context is explicitly a mixed population, not equivalent SKUs."""
    optional = {"brand", "module_count", "form_factor", "quality", "type"}
    base = {k:v for k,v in s.items() if k not in optional}
    fields = sorted(set(s) & optional)
    for n in range(len(fields)+1):
        for subset in combinations(fields,n):
            yield dict(base, **{k:s[k] for k in subset})


def group_row(event, item, start, cutoff):
    """Reviewed group-only admission; caller applies shared selection/lifecycle gates."""
    if event.get("kind") != "component" or event.get("match"):
        raise ValueError("Group-only admission requires a standalone unresolved SKU")
    raw = event["supporting_group"]
    spec = specification(raw["specification"])
    if spec is None or raw.get("condition") not in STATES or raw.get("basis") not in {"item", "delivered"}:
        return None
    if not token(raw.get("proof")):
        raise ValueError("Reviewed group evidence required")
    status = event["status"]
    if status not in {"active", "verified_sale"}:
        return None
    row = dict(item=item, sku=None, origin=event["origin"], kind="component",
               source=event["source"], listing_id=event["listing_id"], url=event["url"],
               observed_utc=event["observed_utc"], status=status, evidence=event["evidence"],
               specification=spec, specification_proof=raw["proof"],
               condition=raw["condition"], basis=raw["basis"],
               ask_eur=event.get("ask_eur"), paid_eur=event.get("paid_eur"),
               sold=event.get("sold"), proof=event.get("proof"))
    if not start <= utc(row["observed_utc"]).date() <= cutoff.date():
        return None
    if status == "verified_sale" and (not row["sold"] or not start <= date.fromisoformat(row["sold"]) <= cutoff.date()):
        return None
    validate_group_row(row, start, cutoff)
    return row


def validate_group_row(row, start, cutoff):
    if (row.get("sku") is not None or row.get("kind") != "component" or row.get("origin") not in EU
            or row.get("condition") not in STATES or row.get("basis") not in {"item", "delivered"}
            or any(not token(row.get(k)) for k in ("item", "source", "listing_id", "url", "evidence", "specification_proof"))
            or specification(row["specification"]) != row["specification"]):
        raise ValueError("Invalid reviewed group-only row")
    t = utc(row["observed_utc"])
    if not start <= t.date() or t > cutoff:
        raise ValueError("Group-only observation outside window")
    if row["status"] == "verified_sale":
        if (row.get("ask_eur") or not token(row.get("proof")) or not row.get("sold")
                or not start <= date.fromisoformat(row["sold"]) <= t.date()):
            raise ValueError("Invalid group-only payment evidence")
        return "paid", euros(row["paid_eur"])
    if row["status"] != "active" or row.get("paid_eur") or row.get("sold"):
        raise ValueError("Invalid group-only ask evidence")
    return "ask", euros(row["ask_eur"])


def build_groups(rows, references, annotations, group_rows=(), start=None, cutoff=None):
    # Reuse admitted exact-reference membership. No bundle price allocation,
    # no new price admission, no reuse of terminal or failed-refresh asks.
    by_item = defaultdict(list)
    for r in rows:
        by_item[r["item_id"]].append(r)
    members = {}
    for ref in references:
        if ref["kind"] != "component":
            continue
        for country, data in ref["by_country"].items():
            for label in ("paid", "ask"):
                for item in data.get(label, {}).get("ids", []):
                    if item in members:
                        raise ValueError("Duplicate supporting reference member")
                    members[item] = (country,label,cohort(ref))
    groups, seen, gaps = defaultdict(dict), set(), []
    for a in sorted(annotations, key=lambda a:a["item"]):
        item = a["item"]
        if item in seen or not token(a.get("proof")):
            raise ValueError("Unique reviewed supporting annotation required")
        seen.add(item)
        if item not in members:
            gaps.append(dict(item=item,reason="no_admitted_price"))
            continue
        country,label,match = members[item]
        matching = [r for r in by_item[item] if r["origin"]==country and
                    r["status"]==("verified_sale" if label=="paid" else "active") and cohort(r)==match]
        r = max(matching,key=lambda r:utc(r["observed_utc"]))
        if a["sku"]!=r["sku"] or a["observed_utc"]!=r["observed_utc"]:
            raise ValueError("Supporting annotation must bind current admitted SKU and observation")
        s = specification(a["specification"])
        if s is None:
            gaps.append(dict(item=item,reason="incomplete_group_specification"))
            continue
        price = euros(r["paid_eur"] if label=="paid" else r["ask_eur"])
        for group in projections(s):
            k = (key(group),country,r["condition"],r["basis"],label)
            groups[k][item] = dict(item=item,sku=r["sku"],price_eur=str(price),
                                   observed_utc=r["observed_utc"],sold=r.get("sold") or None,
                                   url=r["url"],evidence=r["evidence"],specification=s,
                                   specification_proof=a["proof"])
    # Separate reviewed group-only population. Never feed an invented SKU into
    # exact references; no overlap with exact observations or duplicate aliases.
    group_ids, source_ids = set(), set()
    for r in sorted(group_rows, key=lambda x:x["item"]):
        if start is None or cutoff is None:
            raise ValueError("Group-only window required")
        item, source_id = r["item"], (r["source"], r["listing_id"])
        if item in by_item or item in seen or item in group_ids or source_id in source_ids:
            raise ValueError("Reconcile group-only and exact identities")
        group_ids.add(item)
        source_ids.add(source_id)
        label, price = validate_group_row(r, start, cutoff)
        for group in projections(r["specification"]):
            k = (key(group),r["origin"],r["condition"],r["basis"],label)
            groups[k][item] = dict(item=item,sku=None,price_eur=str(price),
                                   observed_utc=r["observed_utc"],sold=r.get("sold"),
                                   url=r["url"],evidence=r["evidence"],specification=r["specification"],
                                   specification_proof=r["specification_proof"])
    result = []
    for (spec,country,condition,basis,label),sample in sorted(groups.items(),key=lambda x:repr(x[0])):
        evidence = [sample[i] for i in sorted(sample)]
        values = [Decimal(r["price_eur"]) for r in evidence]
        result.append(dict(specification=dict(spec),country=country,condition=condition,basis=basis,
                           price_type=label,n=len(values),median_eur=str(median(values)),
                           min_eur=str(min(values)),max_eur=str(max(values)),**spread(values),
                           evidence=evidence,provisional=True))
    return dict(groups=result,gaps=gaps)


def unit_context(units, grouped):
    """Individual manual-review context only: never a sum, net, or alert gate."""
    result = []
    for u in units:
        if u.get("confirmed") is True or "supporting_spec" not in u:
            continue
        if u.get("inclusion") in {"optional","excluded"}:
            continue
        raw = u["supporting_spec"]
        if not token(raw.get("proof")):
            raise ValueError("Supporting-unit evidence required")
        s = specification(raw)
        condition = u.get("condition")
        if condition not in STATES:
            condition = None
        presence = u.get("inclusion") == "included"
        matching = [g for g in grouped["groups"] if s is not None and g["specification"]==s
                    and g["basis"]=="item" and (condition is None or g["condition"]==condition)]
        result.append(dict(slot=u["slot"],category=raw["category"],specification=s,
                           proof=raw["proof"],condition=condition,presence_reviewed=presence,
                           conditional=not presence or condition is None,
                           possible_lower_value=raw["category"]=="ram" and not token(raw.get("brand")),
                           references=matching,reference_status="available" if matching else "unknown",
                           manual_review=True,confirmed_proceeds=False))
    return result
