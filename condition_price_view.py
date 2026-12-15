"""Primary two-condition sale price view over a verified immutable snapshot."""
from statistics import median
from scanners import verify, digest
from triage import SaleMedianIndex


def build(snapshot):
    body = verify(snapshot)
    index = SaleMedianIndex(body)
    rows = []
    for group, countries in sorted(index.groups.items()):
        if group[0] != "exact":
            continue
        _, kind, sku, condition = group
        for country, samples in sorted(countries.items()):
            for name in ("paid", "approximate"):
                sample = samples[name]
                if not sample:
                    continue
                values = [price for price, weight in sample.values() for _ in range(weight)]
                rows.append(dict(kind=kind, sku=sku, valuation_condition=condition,
                    country=country, basis="item", price_type=("verified_paid" if name=="paid"
                        else "sale_associated_ask_weighted"), n=len(sample),
                    median_eur=str(median(values)), min_eur=str(min(values)), max_eur=str(max(values)),
                    ids=sorted(sample), sample_revision=digest({i:[str(p),w] for i,(p,w) in sample.items()})))
    result = dict(schema="condition-price-view-v1", source_revision=snapshot["revision"],
                  start=body["start"], cutoff=body["cutoff"], rows=rows)
    return dict(result, revision=digest(result))


def compare(previous, current):
    """Compare same series; never substitute conditions or evidence types."""
    from decimal import Decimal
    def key(r):
        return tuple(r[k] for k in ("kind","sku","valuation_condition","country","basis","price_type"))
    for v in (previous, current):
        if (v.get("schema")!="condition-price-view-v1"
                or digest({k:x for k,x in v.items() if k!="revision"})!=v.get("revision")):
            raise ValueError("Invalid condition view revision")
    if current["cutoff"] < previous["cutoff"]:
        raise ValueError("Regressive comparison cutoff")
    old={key(r):r for r in previous["rows"]}
    new={key(r):r for r in current["rows"]}
    result=[]
    for k in sorted(old.keys() | new.keys()):
        a,b=old.get(k),new.get(k)
        delta=None
        if a and b and Decimal(a["median_eur"])>0:
            delta=str((Decimal(b["median_eur"])/Decimal(a["median_eur"])-1)*100)
        result.append(dict(zip(("kind","sku","valuation_condition","country","basis","price_type"),k),
            previous_n=a["n"] if a else 0,current_n=b["n"] if b else 0,
            previous_median_eur=a["median_eur"] if a else None,
            current_median_eur=b["median_eur"] if b else None,change_pct=delta,
            status="comparable_observed_samples" if a and b else "missing_comparable_sample",
            singleton=bool(a and a["n"]==1 or b and b["n"]==1)))
    return result
