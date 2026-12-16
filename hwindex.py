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


# Approximate discovery is deliberately separate from exact catalogue valuation.
# Index by intact model digits, never edit a numeric SKU or select the highest price.
_APPROX_FAMILY = re.compile(
    r"(?i)^(?:(?:AMD|INTEL|NVIDIA|ATI|GEFORCE|RADEON)\s+)*"
    r"(?P<family>RYZEN\s*[3579]|(?:CORE\s*)?I[3579]|(?:CORE\s*)?ULTRA\s*[579]|RTX|GTX|RX|ARC)"
    r"[\s-]*(?P<number>[AB]?\d{3,5})(?P<suffix>[A-Z0-9\s-]*)$")
_APPROX_MENTION = re.compile(
    r"(?i)(?<!\w)(?:(?P<prefix>(?:CORE\s*(?:I[3579]|ULTRA\s*[579])|"
    r"ULTRA\s*[579]|[RI][3579]|[A-Z]{2,8}(?:[ \t]*[3579](?=[ \t-]+\d))?))[\t -]*)?"
    r"(?P<number>[AB]?\d{3,5})(?P<attached>[A-Z][A-Z0-9]{0,7})?(?!\w)")
_APPROX_CAPACITY = re.compile(r"(?i)\s+(\d{1,2})\s*G(?:B)?$")
_APPROX_AFTER_CAPACITY = re.compile(r"(?i)^[ \t-]+(\d{1,2})[ \t]*G(?:B)?\b")
_APPROX_UNITS = re.compile(r"(?i)^[ \t]*(?:€|EUR\b|GB\b|TB\b|MHz\b|GHz\b|MT/s\b|W\b|Hz\b|Ft\b|Kč\b|zł\b)")
_APPROX_FAMILIES = {"RTX","GTX","RX","ARC","RYZEN3","RYZEN5","RYZEN7","RYZEN9",
                    "I3","I5","I7","I9","ULTRA5","ULTRA7","ULTRA9"}
_APPROX_SUFFIXES = {"","X","X3D","XT","XTX","GRE","G","GE","GT","T","F","K","KF",
                    "KS","S","TI","SUPER","TISUPER","PRO","E","TE","B","C"}
_APPROX_DISTINCT = {"X3D","X3","3D","XD","XTX","XT","GRE","TI","TISUPER","SUPER","SUPR","SUPE"}
_APPROX_NON_MODEL = {"OC","GB","TB","RAM","DDR","SSD","HDD","W","HZ","MHZ","GHZ","EUR","PC"}


def _one_edit(a, b):
    """At most one insertion/deletion/replacement or adjacent transposition."""
    if a == b:
        return True
    if abs(len(a)-len(b)) > 1:
        return False
    if len(a) == len(b):
        different = [i for i,(x,y) in enumerate(zip(a,b)) if x != y]
        return len(different) == 1 or (len(different) == 2 and
            different[1] == different[0]+1 and
            a[different[0]] == b[different[1]] and a[different[1]] == b[different[0]])
    if len(a) > len(b):
        a,b = b,a
    return any(b[:i]+b[i+1:] == a for i in range(len(b)))


def _approx_family(value):
    v = re.sub(r"[\s-]+", "", value.upper())
    if v.startswith("CORE"):
        v = v[4:]
    if re.fullmatch(r"R[3579]", v):
        v = "RYZEN"+v[1:]
    return v


def approximate_index(doc):
    """Use actual provider model names only; mainstream CPU/GPU signatures."""
    index = {}
    for r in doc["rows"]:
        kind = CATEGORIES.get(r["kategorie"])
        if kind is None:
            continue
        name = r["produkt"].strip()
        capacity = _APPROX_CAPACITY.search(name) if kind == "gpu" else None
        m = _APPROX_FAMILY.fullmatch(name[:capacity.start()] if capacity else name)
        if not m:
            continue
        family = _approx_family(m["family"])
        suffix = re.sub(r"[\s-]+","",m["suffix"].upper())
        if suffix not in _APPROX_SUFFIXES:
            continue
        index.setdefault(m["number"].upper(), []).append(
            (kind, family, suffix, int(capacity[1]) if capacity else None, r))
    return index


def approximate_candidates(index, title, category=None, exact_kinds=()):
    """Review candidates, not an exact match, price or component inclusion.

    Intact model number required. Explicit valid family/suffix wins over a
    nearby more expensive variant. Bare numbers need hardware category or a
    distinctive suffix. Never interpret a capacity, price or wattage as a SKU.
    """
    if not isinstance(title, str):
        return []
    matches = []
    for m in _APPROX_MENTION.finditer(title):
        rows = index.get(m["number"].upper(), [])
        if not rows:
            continue
        prefix = _approx_family(m["prefix"] or "")
        suffix = (m["attached"] or "").upper()
        tail = title[m.end():]
        if suffix in _APPROX_NON_MODEL or (not suffix and _APPROX_UNITS.match(tail)):
            continue
        if category in ("cpu","gpu"):
            rows = [r for r in rows if r[0] == category]
        if not rows:
            continue
        exact_family = (prefix in _APPROX_FAMILIES or prefix == "RYZEN")
        def family_ok(f):
            return f == prefix or (prefix == "RYZEN" and f.startswith("RYZEN"))
        if exact_family:
            rows = [r for r in rows if family_ok(r[1])]
        else:
            typo_families = {f for f in _APPROX_FAMILIES if prefix and _one_edit(prefix, f)}
            if prefix and _one_edit(prefix, "RYZEN"):
                typo_families |= {f for f in _APPROX_FAMILIES if f.startswith("RYZEN")}
            if typo_families:
                rows = [r for r in rows if r[1] in typo_families]
            elif category not in ("cpu","gpu") and suffix not in _APPROX_DISTINCT:
                # A missing prefix in a broad scope needs a distinctive model suffix.
                spaced = re.match(r"(?i)^[ \t-]+(X3D|X3|3D|XTX|XT|GRE|TI|SUPER)\b",tail)
                if not spaced:
                    continue
        if not rows:
            continue
        spaced_bad = False
        # A separated typo such as '4070 T' must not become an exact 4070.
        if not suffix:
            s = re.match(r"(?i)^[ \t-]+(TI[ \t-]+SUPER|[A-Z0-9]{1,7})\b",tail)
            if s:
                word = re.sub(r"[\s-]+","",s[1].upper())
                valid = {r[2] for r in rows if r[2]}
                if word not in _APPROX_NON_MODEL and not word.isdecimal() and (
                        word in valid or any(_one_edit(word,v) for v in valid)):
                    suffix = word
                    spaced_bad = word not in valid
                    tail = tail[s.end():]
        cap = _APPROX_AFTER_CAPACITY.match(tail)
        if cap:
            rows = [r for r in rows if r[3] is None or r[3] == int(cap[1])]
        if not rows:
            continue
        same_suffix = [r for r in rows if r[2] == suffix]
        if suffix:
            rows = same_suffix or [r for r in rows if _one_edit(suffix,r[2])]
        elif exact_family and same_suffix:
            rows = same_suffix
        # Explicit valid model never upgrades to a different suffix. Missing
        # family or ambiguous memory may be a review even on an exact number.
        if exact_family and same_suffix and len(same_suffix)==1 and not spaced_bad:
            continue
        rows = [r for r in rows if r[0] not in exact_kinds or spaced_bad]
        if not rows:
            continue
        matches.append(dict(raw=title[m.start():m.end()], number=m["number"].upper(),
                            candidates=[r[4] for r in sorted(rows,key=lambda x:x[4]["produkt_id"])]))
    return matches


# These are HWIndex specification populations, not exact component SKUs.
# Do not assume missing system parts, infer quantities, or sum alternative groups.
PC_GROUP_CATEGORIES = {
    "Arbeitsspeicher":"ram", "Mainboards":"motherboard", "Netzteile":"psu",
    "SSDs":"ssd", "Festplatten":"hdd", "CPU-Kühler":"cooler",
}

def pc_group_index(doc):
    by_name={}
    duplicates=set()
    chipsets={}
    for r in doc["rows"]:
        kind=PC_GROUP_CATEGORIES.get(r["kategorie"])
        if not kind:
            continue
        key=(kind,r["produkt"].casefold())
        if key in by_name:
            duplicates.add(key)
        by_name[key]=r
        if kind=="motherboard":
            m=re.fullmatch(r"Mainboard (?:AM[2-5]|FM[12]|LGA \d+(?:-3)?) ([A-Z]\d{2,3}[A-Z0-9]*)",r["produkt"],re.I)
            if m:
                chipsets.setdefault(m[1].upper(),set()).add(key)
    return {k:v for k,v in by_name.items() if k not in duplicates},chipsets

def pc_group_candidates(index, recognition, summary):
    """Match one explicitly described group per slot; no guessed configuration."""
    names,chipsets=index
    wanted={}
    def add(kind,name):
        wanted.setdefault(kind,set()).add((kind,name.casefold()))
    # Use existing local RAM/PSU specification claims rather than counting
    # every capacity/wattage number (GPU VRAM, TDP etc.).
    specs=recognition.get("specification_claims",[])
    rams=[s for s in specs if s["kind"]=="ram"]
    if rams and all(s.get("capacity_gb") and not s.get("quantity_conflict") for s in rams):
        ram_keys={(s["capacity_gb"],s.get("generation")) for s in rams}
        capacities={k[0] for k in ram_keys}
        generations={k[1] for k in ram_keys if k[1]}
        if len(capacities)==1 and len(generations)<=1:
            cap=next(iter(capacities))
            gen=next(iter(generations),"RAM")
            # ECC and SO-DIMM populations are different; don't use ordinary RAM
            # prices for explicit server/laptop memory.
            if not re.search(r"(?i)\b(?:ECC|SO[ -]?DIMM|RDIMM|LRDIMM)\b",summary):
                add("ram",f"{gen} {cap} GB")
    watts={s["wattage"] for s in specs if s["kind"]=="psu"}
    if len(watts)==1 and not re.search(r"(?i)\b(?:SFX|TFX|Flex[ -]?ATX)\b",summary):
        add("psu",f"{next(iter(watts))} W Netzteil")
    # Explicit chipset; only a unique provider group, never a socket-wide
    # fallback derived from the CPU. Boundary avoids X5700 etc.
    for chip in set(re.findall(r"(?i)(?<!\w)([ABXZH]\d{3}E?)(?!\w)",summary)):
        keys=chipsets.get(chip.upper(),set())
        if keys:
            wanted.setdefault("motherboard",set()).update(keys)
    # Require nearby type AND capacity; NVMe is a separate interface group.
    # Do not infer SATA from an unspecified SSD or HDD.
    for segment in re.split(r"[,;\n+|/]",summary):
        if re.search(r"(?i)\b(?:SSD|NVMe|HDD)\b",segment):
            capacities=set(re.findall(r"(?i)(?<![\w.])(\d+(?:[.,]\d+)?)\s*(GB|TB)\b",segment))
            # Ambiguous VRAM/RAM and storage capacities in the same segment
            # remain unpriced instead of guessing which capacity is storage.
            if len(capacities)!=1 or re.search(r"(?i)\b(?:[2-9]\s*[x×]\s*\d+)",segment):
                continue
            cap,unit=next(iter(capacities))
            cap=cap.replace(".",",")
            nvme=bool(re.search(r"(?i)\bNVMe\b",segment))
            sata=bool(re.search(r"(?i)\bSATA\b",segment))
            hdd=bool(re.search(r"(?i)\bHDD\b",segment))
            if nvme and not sata and not hdd:
                add("ssd",f"SSD {cap} {unit.upper()} NVMe")
            elif sata and not nvme:
                if hdd and not re.search(r"(?i)\bSSD\b",segment):
                    add("hdd",f"HDD {cap} {unit.upper()} SATA")
                elif not hdd:
                    add("ssd",f"SSD {cap} {unit.upper()} SATA")
    if re.search(r"(?i)\bAIO\b",summary):
        radiators=set(re.findall(r"(?i)\b(120|240|280|360|420)\s*mm\b",summary))
        if len(radiators)==1:
            add("cooler",f"AIO-Wasserkühlung {next(iter(radiators))} mm")
    elif re.search(r"(?i)\b(?:CPU[ -]Luftkühler|CPU[ -]air[ -]cooler)\b",summary):
        add("cooler","CPU-Luftkühler")
    return [(kind,names[next(iter(keys))]) for kind,keys in sorted(wanted.items())
            if len(keys)==1 and next(iter(keys)) in names]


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
    ask = Decimal(str(ask)) if ask is not None else None
    spread = Decimal(median) - ask if ask is not None else None
    ceiling = discovery_ceiling(r)
    discovery_hit = bool(ask is not None and ceiling is not None and 0 < ask <= Decimal(ceiling))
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
                gross_difference_eur=str(spread) if spread is not None else None, fast_sale_time_verified=False,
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
