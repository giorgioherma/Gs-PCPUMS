"""Offline HWIndex aggregate adapter. No marketplace fetch, payment or liquidity inference."""
import argparse
import hashlib
import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

SCHEMA = "hwindex-aggregate-v1"
SOURCE = "https://hwindex.de/daten/preise.json"
LABEL = "HWIndex: Verkaufspreise gebrauchter PC-Hardware (eBay.de)"
CATEGORIES = {"Prozessoren": "cpu", "Grafikkarten": "gpu"}
PRICE_FIELDS = ("median_30_tage", "p25_30_tage", "p75_30_tage",
                "median_auktion_30_tage", "median_sofortkauf_30_tage",
                "median_preisvorschlag_30_tage", "median_alle_wege_30_tage",
                "median_gesamt")
COUNT_FIELDS = ("verkaeufe_30_tage", "verkaeufe_auktion_30_tage",
                "verkaeufe_sofortkauf_30_tage", "verkaeufe_preisvorschlag_30_tage",
                "verkaeufe_alle_wege_30_tage", "verkaeufe_gesamt")
TEXT_FIELDS = ("produkt_id", "produkt", "kategorie", "datenqualitaet", "seite")


def utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("UTC timestamp required")
    t = datetime.fromisoformat(value)
    if t.utcoffset() is None:
        raise ValueError("UTC timestamp required")
    return t


def number(value, positive=True):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("Invalid HWIndex number")
    d = Decimal(str(value))
    if not d.is_finite() or (positive and d <= 0):
        raise ValueError("Invalid HWIndex number")
    return format(d, "f")


def row(raw):
    out = {k: raw[k] for k in TEXT_FIELDS}
    if any(not isinstance(v, str) or not v.strip() for v in out.values()):
        raise ValueError("Missing HWIndex row identity")
    if out["seite"] != "https://hwindex.de/produkte/" + out["produkt_id"] + ".html":
        raise ValueError("Unexpected HWIndex product URL")
    for k in PRICE_FIELDS:
        out[k] = number(raw[k])
    for k in COUNT_FIELDS:
        n = raw[k]
        if type(n) is not int or n < 0:
            raise ValueError("Invalid HWIndex sale count")
        out[k] = n
    out["trend_7_zu_30_prozent"] = number(raw["trend_7_zu_30_prozent"], False)
    for p, n, minimum in (
        ("median_30_tage", "verkaeufe_30_tage", 3),
        ("median_auktion_30_tage", "verkaeufe_auktion_30_tage", 3),
        ("median_sofortkauf_30_tage", "verkaeufe_sofortkauf_30_tage", 3),
        ("median_preisvorschlag_30_tage", "verkaeufe_preisvorschlag_30_tage", 3),
        ("median_alle_wege_30_tage", "verkaeufe_alle_wege_30_tage", 3),
        ("median_gesamt", "verkaeufe_gesamt", 1)):
        if out[p] is not None and out[n] < minimum:
            raise ValueError("Median without required sample")
    m, lo, hi = (out[k] for k in ("median_30_tage", "p25_30_tage", "p75_30_tage"))
    if (lo is not None and (m is None or Decimal(lo) > Decimal(m))
            or hi is not None and (m is None or Decimal(hi) < Decimal(m))):
        raise ValueError("Inconsistent HWIndex quartiles")
    return out


def normalize(raw, observed_utc, targets=None):
    """Import the existing private JSON file, retaining aggregate provenance."""
    doc = json.loads(raw, parse_float=Decimal)
    if doc["quelle"] != LABEL:
        raise ValueError("Unexpected HWIndex source")
    rows = sorted((row(r) for r in doc["produkte"]), key=lambda r: r["produkt_id"])
    result = dict(schema=SCHEMA, provider="HWIndex", source=SOURCE,
                  market="DE", currency="EUR", source_date=doc["stand"],
                  observed_utc=observed_utc, source_sha256=hashlib.sha256(raw).hexdigest(),
                  methodology=doc["hinweis"], rows=rows, targets=targets or {})
    validate(result, observed_utc)
    return result


def validate(doc, cutoff):
    expected = {"schema", "provider", "source", "market", "currency", "source_date",
                "observed_utc", "source_sha256", "methodology", "rows", "targets"}
    if (set(doc) != expected or doc["schema"] != SCHEMA or doc["provider"] != "HWIndex"
            or doc["source"] != SOURCE or doc["market"] != "DE" or doc["currency"] != "EUR"):
        raise ValueError("Invalid HWIndex aggregate contract")
    observed = utc(doc["observed_utc"])
    if observed > utc(cutoff) or date.fromisoformat(doc["source_date"]) > observed.date():
        raise ValueError("Future HWIndex evidence")
    sha = doc["source_sha256"]
    if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("Invalid HWIndex source digest")
    if not isinstance(doc["methodology"], str) or not doc["methodology"].strip():
        raise ValueError("Missing provider methodology")
    ids = [r["produkt_id"] for r in doc["rows"]]
    if not ids or ids != sorted(set(ids)) or any(row(r) != r for r in doc["rows"]):
        raise ValueError("Noncanonical or duplicate HWIndex rows")
    if not isinstance(doc["targets"], dict) or set(doc["targets"]) - set(ids):
        raise ValueError("Unknown HWIndex target identity")
    for target in doc["targets"].values():
        if (set(target) != {"eur", "basis", "evidence"}
                or target["basis"] not in {"owner", "observed_fast_sale"}
                or number(target["eur"]) != target["eur"]
                or not isinstance(target["evidence"], str) or not target["evidence"].strip()):
            raise ValueError("Invalid explicitly supported acquisition target")
    return doc


def model_index(doc, recognize):
    """Match only unambiguous desktop CPU/GPU catalog identities; no fuzzy mapping."""
    matches = {}
    collisions = set()
    for r in doc["rows"]:
        kind = CATEGORIES.get(r["kategorie"])
        if kind is None:
            continue
        model = recognize(r["produkt"])
        if model is None or model[0] != kind:
            continue
        if model in matches:
            collisions.add(model)
        matches[model] = r
    return {k: v for k, v in matches.items() if k not in collisions}


def title_key(kind, value):
    """Only whole provider names; normalize spacing, hyphens and known vendor prefixes."""
    s = str(value).strip().lower()
    if kind == "cpu":
        s = re.sub(r"^(?:amd|intel)\s+", "", s)
        s = re.sub(r"^core\s+(?=i[3579]\b)", "", s)
    else:
        s = re.sub(r"^(?:nvidia|amd|ati|intel)\s+", "", s)
        s = re.sub(r"^geforce\s+(?=(?:rtx|gtx|gt|gts)\b)", "", s)
        s = re.sub(r"^radeon\s+(?=(?:rx|r[579])\b)", "", s)
        s = re.sub(r"(?<=\d)gb\b", "g", s)
    return re.sub(r"[\s-]+", "", s)


def exact_title_index(doc):
    """Provider-name fallback for otherwise unsupported standalone CPU/GPU titles.

    Ambiguous generic VRAM families cannot inherit a specific variant's valuation.
    Never match a prefix/substr, infer an unlisted suffix, or override the catalog.
    """
    matches, collisions, capacity_families = {}, set(), set()
    for r in doc["rows"]:
        kind = CATEGORIES.get(r["kategorie"])
        if kind is None:
            continue
        name = r["produkt"]
        k = (kind, title_key(kind, name))
        if k in matches:
            collisions.add(k)
        matches[k] = r
        if kind == "gpu":
            cap = re.search(r"[\s-]+\d{1,2}\s*g(?:b)?$", name, re.I)
            if cap:
                capacity_families.add((kind, title_key(kind, name[:cap.start()])))
    return {k: v for k,v in matches.items() if k not in collisions | capacity_families}


def acquisition_target(doc, r):
    return doc["targets"].get(r["produkt_id"])


def discovery_ceiling(r):
    """Provider Q1 is an inclusive discovery ceiling, not a buy recommendation."""
    return r["p25_30_tage"] if r["median_30_tage"] is not None else None


def watchlist(doc, cutoff):
    """Generate exact product query suggestions, not a marketplace crawl or sale forecast."""
    validate(doc, cutoff)
    rows = []
    for r in doc["rows"]:
        target = acquisition_target(doc, r)
        recent = r["median_30_tage"]
        ceiling = discovery_ceiling(r)
        ready = ceiling is not None
        rows.append(dict(product_id=r["produkt_id"], query=r["produkt"], category=r["kategorie"],
                         median_eur=recent or r["median_gesamt"],
                         median_basis="30_day" if recent else "historical_fallback" if r["median_gesamt"] else "unknown",
                         sales_n=r["verkaeufe_30_tage"] if recent else r["verkaeufe_gesamt"],
                         acquisition_target=target, discovery_ceiling_eur=ceiling,
                         search_ready=ready, discovery_unrestricted=ceiling is None, source=r["seite"],
                         exact_model_and_condition_review_required=True))
    return dict(schema="hwindex-watchlist-v1", source_sha256=doc["source_sha256"],
                source_date=doc["source_date"], observed_utc=doc["observed_utc"],
                market="DE", currency="EUR", rows=rows)


def signal(doc, r, ask, cutoff):
    """Q1 is a low-price sale proxy, never proof of a quick sale."""
    recent = r["median_30_tage"]
    median = recent or r["median_gesamt"]
    if median is None:
        return None
    target = acquisition_target(doc, r)
    ask = Decimal(str(ask))
    spread = Decimal(median) - ask
    ceiling = discovery_ceiling(r)
    discovery_hit = bool(ceiling is not None and 0 < ask <= Decimal(ceiling))
    hit = bool(discovery_hit and target and ask <= Decimal(target["eur"]))
    return dict(provider="HWIndex", country="DE", product_id=r["produkt_id"], model=r["produkt"],
                source=r["seite"], source_date=doc["source_date"],
                observed_utc=doc["observed_utc"], source_sha256=doc["source_sha256"],
                data_age_days=(utc(cutoff).date()-date.fromisoformat(doc["source_date"])).days,
                price_type="provider_reported_completed_sale_aggregate_including_shipping",
                median_basis="30_day" if recent else "historical_fallback",
                median_eur=median, sales_n=r["verkaeufe_30_tage"] if recent else r["verkaeufe_gesamt"],
                p25_eur=r["p25_30_tage"], p75_eur=r["p75_30_tage"],
                quality=r["datenqualitaet"], target=target, target_hit=hit,
                discovery_ceiling_eur=ceiling, discovery_hit=discovery_hit,
                gross_difference_eur=str(spread), fast_sale_time_verified=False,
                local_resale_unverified=True, net_profit_unknown=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--observed-utc", required=True)
    parser.add_argument("--targets", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--snapshot", type=Path, help="Attach to a verified snapshot whose cutoff is not earlier than retrieval")
    mode.add_argument("--watchlist", action="store_true", help="Produce exact product query suggestions and search limits")
    args = parser.parse_args()
    targets = json.loads(args.targets.read_text(encoding="utf-8-sig")) if args.targets else None
    provider = normalize(args.export.read_bytes(), args.observed_utc, targets)
    if args.snapshot:
        from scanners import verify, digest
        body = verify(json.loads(args.snapshot.read_text(encoding="utf-8-sig")))
        validate(provider, body["cutoff"])
        body = dict(body, hwindex=provider)
        result = dict(body, revision=digest(body))
        verify(result)
    elif args.watchlist:
        result = watchlist(provider, args.observed_utc)
    else:
        result = provider
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
