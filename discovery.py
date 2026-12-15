"""Offline, non-valuing review queue for permitted, redacted listing snapshots."""
import hashlib
import json
import re
import sys

from tracking import utc
from resale import cohort
from recognition import recognize_fields
from eu_sources import listing_source, keyword_hits

# Retrieval hints only. Unknown patterns never exclude an offer.
MODEL = re.compile(r"""(?ix)
    \b(?:
        (?:RTX|GTX)\s*[- ]?\d{3,4}(?:\s*TI)?(?:\s*SUPER)?
       |(?:5090|4090|3090|2080|1080)(?:\s*TI)?(?:\s*SUPER)?
       |RX\s*\d{3,4}(?:\s*XTX|\s*XT|\s*GRE)?
       |ARC\s*[AB]\d{3}
       |(?:RYZEN\s*[3579]\s*)?\d{4}X(?:3D)?
       |I[3579][ -]\d{4,5}[A-Z]{0,3}
       |[ABXZH]\d{3}[ME]?
       |\d+\s*(?:GB|TB|W)
    )\b""")
FIELDS = ("title", "description", "tags", "specs", "terms")
TYPES = {"installed", "screenshot", "box", "document", "reference", "unknown"}


# Retrieval clues only: context, negation, inclusion and condition need review.
OFFER_PATTERNS = {
    "bundle": r"\b(?:bundle|bundles|lot|kit|komplet|paket|Konvolut|Teilepaket|lotto|bloc|zestaw|komplet komponent)\b",
    "desktop": r"\b(?:gamm?ing\s+pc|gaming\s+računalnik|namizni\s+računalnik|računalnik|racunalnik|desktop|workstation|Rechner|Komplett-PC|PC\s+assemblato|computer\s+fisso|ordinateur\s+fixe)\b",
    "partout": r"\b(?:part[ -]?out|dismantling|Schlachtfest|Einzelteile|po\s+delih|u\s+dijelovima|a\s+pezzi|en\s+pièces)\b",
}
CONDITION_PATTERNS = {
    "new_sealed": r"\b(?:sealed|unopened|ungeöffnet|versiegelt|neodprto|neodprt|zapečateno|neotvoreno|sigillat[oa]|scellé|fabrycznie\s+zapakowany)\b",
    "new_open": r"\b(?:open[ -]box|opened\s+box|odprta\s+embalaža|geöffnete\s+Verpackung|aperta\s+confezione)\b",
    "new_claimed": r"\b(?:brand\s+new|never\s+used|new|nov|novo|neu|nuov[oa]|neuf|nowy)\b",
    "used_claimed": r"\b(?:used|second[ -]hand|rabljen[oa]?|rabljena|rabljeno|gebraucht|usato|usata|occasion|używany)\b",
    "refurbished": r"\b(?:refurbished|refurb|obnovljen[oa]?|generalüberholt|ricondizionat[oa]|reconditionné)\b",
    "faulty": r"\b(?:faulty|defective|broken|not\s+working|does\s+not\s+work|for\s+parts|defekt|nicht\s+funktionsfähig|ne\s+deluje|pokvarjen[oa]?|nedelujoč[ae]?|neispravan|ne\s+radi|guasto|non\s+funzionante|difettos[oa]|uszkodzony|pour\s+pièces|hors\s+service)\b",
    "untested": r"\b(?:untested|ungetestet|nicht\s+getestet|nepreverjeno|ni\s+testirano|netestirano|non\s+testato|non\s+testé)\b",
    "box_mentioned": r"\b(?:original\s+box|original\s+packaging|in\s+box|boxed|originalverpackt|OVP|originalna\s+embalaža|v\s+originalni\s+embalaži|v\s+škatli|originalna\s+kutija|u\s+originalnoj\s+kutiji|scatola\s+originale)\b",
}
COMPONENT_PATTERNS = {
    "gpu": r"\b(?:(?:RTX|GTX|RX|ARC)\s*[- ]?\d{3,4}|ARC\s*[AB]\d{3}|GPU|grafična|graficka|Grafikkarte|scheda\s+video)\b",
    "cpu": r"\b(?:Ryzen|Core\s+i[3579]|i[3579][ -]\d{4,5}[A-Z]{0,3}|CPU|procesor|processor|Prozessor|processore)\b",
    "motherboard": r"\b(?:[ABXZH]\d{3}[ME]?|motherboard|mainboard|matična|maticna|scheda\s+madre)\b",
    "ram": r"\b(?:RAM|DDR[345]|DIMM|Arbeitsspeicher)\b",
    "psu": r"\b(?:PSU|power\s+supply|napajalnik|Netzteil|alimentatore)\b",
    "cooler": r"\b(?:cooler|AIO|hladilnik|Kühler|dissipatore|watercooling)\b",
    "storage": r"\b(?:SSD|HDD|NVMe)\b",
}


def review_contents(contents):
    """Normalize reviewed, separately saleable units of one fixed-price purchase."""
    def proof(row, field):
        value = row.get(field)
        if not isinstance(value, str) or not value.strip() or value.strip().lower() == "unknown":
            raise ValueError(f"Missing reviewed {field}")

    proof(contents, "review_proof")
    for flag in ("at_ask", "inventory_complete"):
        if type(contents.get(flag)) is not bool:
            raise ValueError(f"Specify {flag}")
    slots, physical, units, included = set(), set(), [], []
    for raw in contents["units"]:
        unit = dict(raw)
        slot = unit["slot"].strip().lower()
        if not slot or slot == "unlisted_contents" or slot in slots or unit["kind"] != "component":
            raise ValueError("Unique component resale slot required")
        slots.add(slot)
        proof(unit, "evidence")
        inclusion = unit["inclusion"]
        if inclusion not in {"included", "optional", "excluded", "unknown"}:
            raise ValueError("Invalid unit inclusion")
        # Never price optional/absent/uncertain units as part of this purchase.
        unit["confirmed"] = inclusion == "included" and unit.get("confirmed") is True
        if unit["confirmed"]:
            proof(unit, "condition_proof")
            cohort(unit)
            ids = unit.get("physical_ids")
            if not isinstance(ids, list) or not ids or any(not isinstance(i, str) or not i.strip() for i in ids):
                raise ValueError("Reviewed physical identities required")
            ids = [i.strip().lower() for i in ids]
            if len(set(ids)) != len(ids) or set(ids) & physical:
                raise ValueError("Overlapping physical resale units")
            physical.update(ids)
        units.append(unit)
        if inclusion in {"included", "unknown"}:
            included.append(unit)
    if not contents["inventory_complete"] and included:
        included.append(dict(slot="unlisted_contents", kind="component", confirmed=False))
    route = None
    if contents["at_ask"] and included:
        route = dict(strategy="partout", review_proof=contents["review_proof"], units=included,
                     destination_terms=contents.get("destination_terms"))
    return dict(at_ask=contents["at_ask"], inventory_complete=contents["inventory_complete"],
                review_proof=contents["review_proof"], units=units), route


def review(row):
    """One full revision. Reading the original offer remains mandatory."""
    if not row["listing"].strip() or utc(row["observed_utc"]).tzinfo is None:
        raise ValueError("Missing identity or UTC")
    snapshot = {k: row.get(k) for k in (*FIELDS, "price", "images")}
    revision = hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()
    gaps, hints, inspected = [], [], []
    recognition_fields = []
    offer_hints, condition_hints, component_hints = [], [], []
    localized_hints = []
    source = listing_source(row["listing"])

    def extract(field, text):
        if not isinstance(text, str):
            raise ValueError("Expected redacted text")
        recognition_fields.append((field, text))
        for m in MODEL.finditer(text):
            hints.append(dict(field=field, token=m.group(), offset=m.start()))
        for patterns, found in ((OFFER_PATTERNS, offer_hints), (CONDITION_PATTERNS, condition_hints),
                                (COMPONENT_PATTERNS, component_hints)):
            for kind, pattern in patterns.items():
                for m in re.finditer(pattern, text, re.IGNORECASE):
                    found.append(dict(type=kind, field=field, token=m.group(), offset=m.start()))
        destinations = {"offer":offer_hints,"condition":condition_hints,"component":component_hints}
        for hit in keyword_hits(source, text):
            localized_hints.append(dict(field=field, **hit))
            if hit.get("hint_group") in destinations:
                h=dict(type=hit["hint_type"],field=field,token=hit["token"],offset=hit["offset"])
                found=destinations[hit["hint_group"]]
                if h not in found:
                    found.append(h)

    for field in FIELDS:
        if row.get(field) is None:
            gaps.append(field)
        else:
            extract(field, row[field])
    if row.get("images") is None:
        gaps.append("gallery")
    seen = set()
    for photo in row.get("images") or []:
        number = photo["number"]
        if type(number) is not int or number < 1 or number in seen:
            raise ValueError("Invalid photo number")
        seen.add(number)
        source = f"photo {number}"
        state = photo["state"]
        if state in {"blocked", "pending"}:
            gaps.append(f"{source} {state}")
            continue
        if state not in {"read", "unreadable"} or photo["kind"] not in TYPES:
            raise ValueError("Invalid photo review")
        inspected.append(number)
        if state == "unreadable":
            gaps.append(f"{source} unreadable")
            continue
        if not photo["region"].strip() or not photo["reading"].strip():
            raise ValueError("Specify visible evidence")
        extract(f"{source} {photo['kind']} {photo['region']}", photo["reading"])
    return dict(listing=row["listing"], observed_utc=row["observed_utc"], revision=revision,
                hints=hints, gaps=gaps, inspected=inspected, requires_review=True,
                recognition=recognize_fields(recognition_fields),
                offer_hints=offer_hints, condition_hints=condition_hints, component_hints=component_hints,
                localized_hints=localized_hints,
                multi_component_review=bool(offer_hints) or len({h["type"] for h in component_hints}) > 1)


def queue(rows):
    latest = {}
    for row in rows:
        result = review(row)
        key = result["listing"]
        old = latest.get(key)
        if old:
            delta = utc(result["observed_utc"]) - utc(old["observed_utc"])
            if not delta and old["revision"] != result["revision"]:
                raise ValueError("Conflicting simultaneous revisions")
            if delta.total_seconds() <= 0:
                continue
        latest[key] = result
    return list(latest.values())


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(queue(json.load(f)), indent=2))
