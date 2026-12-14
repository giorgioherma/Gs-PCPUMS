"""Price-free catalog matching over redacted listing evidence. Never confirms inclusion."""
import hashlib
import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

CATALOG = Path(__file__).with_name("data") / "hardware_catalog.json"


def norm(value):
    return re.sub(r"[\s-]+", "", value).upper()


@lru_cache(maxsize=1)
def load_catalog():
    raw = CATALOG.read_bytes()
    doc = json.loads(raw)
    if doc["schema"] != "hardware-catalog-v1":
        raise ValueError("Unsupported hardware catalog")
    records, aliases = {}, defaultdict(set)
    for group in doc["groups"]:
        kind, family = group["kind"], group["family"]
        if kind not in {"cpu", "gpu"} or group["source"] not in doc["sources"]:
            raise ValueError("Invalid catalog family or provenance")
        for model in group["models"]:
            name = family + " " + model
            identity = norm(group["vendor"] + name).lower()
            if identity in records:
                raise ValueError("Duplicate hardware identity")
            r = dict(id=identity, kind=kind, model=name, vendor=group["vendor"],
                     catalog_scope="desktop_reference", source=doc["sources"][group["source"]])
            if kind == "gpu":
                capacities = group["models"][model]
                if not capacities or any(type(v) is not int or v <= 0 for v in capacities):
                    raise ValueError("Invalid GPU memory options")
                r["vram_options_gb"] = sorted(set(capacities))
            else:
                r["socket"] = group["socket"]
                r["supported_memory"] = group["memory"]
            records[identity] = r
            prefixes = {family}
            if family.startswith("Ryzen "):
                prefixes |= {"Ryzen", "R" + family[-1]}
            elif family.startswith("Core i"):
                prefixes.add(family[5:])
            elif family.startswith("Core Ultra "):
                prefixes.add(family[5:])
            for prefix in prefixes:
                aliases[(kind, norm(prefix + model))].add(identity)
            aliases[("bare", norm(model))].add(identity)
    return dict(revision=hashlib.sha256(raw).hexdigest(), records=records, aliases=dict(aliases))


# Extract model-shaped claims, including unknown models, before consulting the table.
# Preserve suffixes and allow concatenated VRAM such as 2060Super8g.
GPU = re.compile(r"(?i)(?<!\w)(?P<prefix>RTX|GTX|RX|ARC)[ \t-]*"
                 r"(?P<number>[AB]?\d{3,4})(?P<suffix>[ \t-]*(?:TI[ \t-]*SUPER|SUPER|XTX|XT|GRE|TI|S|M))?"
                 r"(?:(?P<attached>[A-Z]+[0-9]*)|(?=[0-9]{1,2}[ \t]*G(?:B)?\b)|(?=$|\W))")
CPU = re.compile(r"(?i)(?<!\w)(?P<prefix>RYZEN(?:[ \t]*[3579](?!\d))?|R[3579]|(?:CORE[ \t]*)?I[3579]|(?:CORE[ \t]*)?ULTRA[ \t]*[579])"
                 r"[ \t-]*(?P<number>\d{3,5})(?P<suffix>[ \t-]*(?:X[ \t-]*3D|KF|KS|XT|GE|HX|HS|HK|X|G|F|K|T|U|H|S|M))?"
                 r"(?:(?P<attached>[A-Z0-9]+)|(?=$|\W))")
BARE = re.compile(r"(?i)(?<![\w.])(?P<number>[AB]?\d{3,5})(?P<suffix>[ \t-]*(?:TI[ \t-]*SUPER|SUPER|X[ \t-]*3D|XTX|XT|GRE|TI|KF|KS|GE|X|G|F|K|S))?(?![\w.])")
MOBILE = re.compile(r"(?i)\b(?:laptop|notebook|prenosnik|prijenosnik|portatile|ordinateur portable|gaming laptop|mobile)\b")
CAUTION = re.compile(r"(?i)\b(?:optional|option|upgrade|wahlweise|gegen aufpreis|ohne|without|brez|bez|senza|sans|comparison|vergleich|vs|equivalent|defekt|defective|faulty|untested|delid(?:ded)?|reference|example image)\b")
CPU_CONTEXT = re.compile(r"(?i)\b(?:cpu|processor|procesor|prozessor|processore|processeur|ryzen)\b")
GPU_CONTEXT = re.compile(r"(?i)\b(?:gpu|graphics|grafična|graficka|grafikkarte|scheda video|karta graficzna|grafická karta|geforce|radeon)\b")
# Unqualified wattage can be a GPU TDP, charger or suggested power supply.
PSU_CONTEXT = r"(?:PSU|power supply|napajalnik|napajanje|Netzteil|alimentatore|alimentation|zasilacz|zdroj)"
WATTS = re.compile(r"(?i)(?<![\w.])(\d{2,4})[ \t]*W\b")
RAM_CONTEXT = r"(?:RAM|DDR[345]|DIMM|Arbeitsspeicher|pomnilnik|memorija|pamięć|paměť)"
# Require explicit RAM context beside capacity; never confuse GDDR or SSD capacity with RAM.
RAM = re.compile(r"(?i)(?<!\w)(?:(?P<before>" + RAM_CONTEXT + r")[ \t:=-]*)?"
                 r"(?:(?P<count>\d{1,2})[ \t]*[x×][ \t]*)?(?P<gb>\d{1,4})[ \t]*GB\b"
                 r"(?:[ \t-]*(?P<after>" + RAM_CONTEXT + r")\b)?")
DDR = re.compile(r"(?i)\bDDR[345]\b")
# Bounded board descriptors or explicit memory labels only. Never scan a whole
# listing for the nearest arbitrary GB number.
VRAM = re.compile(r"(?i)^[ \t-]*(?:(?:WINDFORCE|EAGLE|GAMING|X|TRIO|OC|VENTUS|DUAL|TUF|STRIX|SUPRIM|PULSE|NITRO|PURE|SWIFT|MERC|VRAM|GDDR[567]X?)[ \t:+-]+){0,6}"
                  r"(\d{1,2})[ \t]*G(?:B)?\b(?![ \t]*(?:RAM|DDR[345]|SSD|HDD|NVME|DIMM)\b)")
KIT_TOTAL = re.compile(r"(?i)(?<!\w)(?:(?P<before>"+RAM_CONTEXT+r")[ \t:=-]*)?"
                       r"(?P<total>\d{1,4})[ \t]*GB[ \t]*\([ \t]*(?P<count>\d{1,2})[ \t]*[x×][ \t]*"
                       r"(?P<module>\d{1,3})(?:[ \t]*GB)?[ \t]*\)[ \t-]*(?P<after>"+RAM_CONTEXT+r")?\b")
SHORTHAND = {"S": "SUPER"}
UNBOUND_SUFFIX = re.compile(r"(?i)^[ \t-]+(?:TI|SUPER|XT|XTX|GRE|TIS|S|M|LAPTOP|MOBILE)(?!\w)")


def _claim(field, text, match, kind, candidates, catalog, bare=False):
    end = match.end()
    suffix = norm(match.group("suffix") or "")
    prefix = norm(match.groupdict().get("prefix") or "")
    shorthand = kind == "gpu" and suffix in SHORTHAND
    attached = match.groupdict().get("attached")
    tail = text[end:]
    # A separate suffix that was not consumed is never silently treated as a base model.
    unresolved_suffix = bool(UNBOUND_SUFFIX.match(tail))
    line = text[text.rfind("\n", 0, match.start())+1:text.find("\n", end) if "\n" in tail else len(text)]
    mobile = bool(MOBILE.search(line))
    options = [catalog["records"][i] for i in sorted(candidates)]
    vram = None
    if kind == "gpu" and not attached:
        capacity = VRAM.match(tail)
        if capacity:
            vram = int(capacity.group(1))
            end += capacity.end()
    compatible = [r for r in options if vram is None or vram in r.get("vram_options_gb", [])]
    status = "catalog_candidate"
    if not options or attached or unresolved_suffix:
        status = "unrecognized_or_incomplete_model"
    elif mobile:
        status = "mobile_context_review"
    elif bare or shorthand:
        status = "alias_context_review"
    elif not compatible:
        status = "vram_conflict"
    elif len(compatible) != 1:
        status = "ambiguous_model"
    elif kind == "gpu" and vram is None and len(compatible[0]["vram_options_gb"]) > 1:
        status = "ambiguous_vram"
    return dict(field=field, offset=match.start(), end=end, raw=text[match.start():end],
                kind=kind, status=status, candidates=options, compatible_ids=[r["id"] for r in compatible],
                model_candidate=compatible[0]["model"] if len(compatible)==1 and status=="catalog_candidate" else None,
                vram_claim_gb=vram, context_warning=bool(CAUTION.search(line)), mobile_context=mobile,
                inclusion="unknown", condition="unknown", manual_review=True)


def recognize_fields(fields):
    """Fields are (source name, redacted text) pairs, including reviewed photo readings."""
    catalog = load_catalog()
    claims, specs = [], []
    fields = list(fields)
    listing_mobile = any(MOBILE.search(text) for _, text in fields)
    for field, text in fields:
        reserved = []
        for kind, pattern in (("gpu", GPU), ("cpu", CPU)):
            for m in pattern.finditer(text):
                prefix = norm(m["prefix"])
                suffix = norm(m["suffix"] or "")
                if kind == "gpu":
                    suffix = SHORTHAND.get(suffix, suffix)
                alias = prefix + norm(m["number"]) + suffix
                ids = catalog["aliases"].get((kind, alias), set()) if not m["attached"] else set()
                claim = _claim(field, text, m, kind, ids, catalog)
                reserved.append((m.start(), claim["end"]))
                if listing_mobile and not claim["mobile_context"]:
                    claim.update(status="mobile_context_review", mobile_context=True, model_candidate=None)
                claims.append(claim)
        for m in BARE.finditer(text):
            if any(m.start()<b and m.end()>a for a,b in reserved):
                continue
            alias = norm(m["number"] + (m["suffix"] or ""))
            ids = catalog["aliases"].get(("bare", alias), set())
            if not ids:
                continue
            before = text[max(0,m.start()-35):m.start()]
            after = text[m.end():]
            # Do not interpret clocks, capacities, watts, currency or arbitrary bare
            # numbers as a known part; distinctive model suffixes can cue review.
            if re.match(r"(?i)^[ \t]*(?:MHz|MT/s|GHz|GB|TB|W|EUR|€)\b", after):
                continue
            cpu_cue, gpu_cue = bool(CPU_CONTEXT.search(before)), bool(GPU_CONTEXT.search(before))
            suffix = norm(m["suffix"] or "")
            if not cpu_cue and not gpu_cue and not suffix:
                continue
            kinds = {catalog["records"][i]["kind"] for i in ids}
            if cpu_cue != gpu_cue:
                kinds &= {"cpu" if cpu_cue else "gpu"}
            for kind in sorted(kinds):
                same = {i for i in ids if catalog["records"][i]["kind"]==kind}
                claim = _claim(field,text,m,kind,same,catalog,bare=True)
                if listing_mobile:
                    claim.update(status="mobile_context_review", mobile_context=True, model_candidate=None)
                claims.append(claim)
        # Specification evidence stays local to the same line / comma-separated segment.
        for segment_match in re.finditer(r"[^,\n;]+", text):
            segment = segment_match.group()
            offset = segment_match.start()
            kits = []
            for m in KIT_TOTAL.finditer(segment):
                if not (m["before"] or m["after"]):
                    continue
                total, count, module = (int(m[k]) for k in ("total","count","module"))
                if not all(v>0 for v in (total,count,module)):
                    continue
                generations = sorted(set(x.upper() for x in DDR.findall(m.group())))
                specs.append(dict(kind="ram", field=field, offset=offset+m.start(), raw=m.group(),
                                  capacity_gb=total if total==count*module else None, module_count=count,
                                  module_gb=module, generation=generations[0] if len(generations)==1 else None,
                                  generation_claims=generations, quantity_conflict=total!=count*module,
                                  manual_review=True))
                kits.append((m.start(),m.end()))
            for m in RAM.finditer(segment):
                if any(m.start()<b and m.end()>a for a,b in kits):
                    continue
                if not (m["before"] or m["after"]):
                    continue
                count = int(m["count"]) if m["count"] else None
                capacity = int(m["gb"])
                if capacity <= 0 or count == 0:
                    continue
                generations = sorted(set(x.upper() for x in DDR.findall(m.group())))
                # Capture adjacent DDR when a RAM label occupied the optional slot.
                adjacent = segment[m.end():m.end()+12]
                next_ddr = re.match(r"(?i)^[ \t-]*(DDR[345])\b", adjacent)
                prior_ddr = re.search(r"(?i)\b(DDR[345])[ \t:-]*$", segment[max(0,m.start()-12):m.start()])
                if prior_ddr:
                    generations = sorted(set(generations + [prior_ddr.group(1).upper()]))
                if next_ddr:
                    generations = sorted(set(generations + [next_ddr.group(1).upper()]))
                specs.append(dict(kind="ram", field=field, offset=offset+m.start(), raw=m.group(),
                                  capacity_gb=capacity*(count or 1), module_count=count,
                                  module_gb=capacity if count else None,
                                  generation=generations[0] if len(generations)==1 else None,
                                  generation_claims=generations, manual_review=True))
            for m in WATTS.finditer(segment):
                watts = int(m.group(1))
                if watts <= 0:
                    continue
                nearby = segment[max(0,m.start()-45):m.end()+25]
                explicit = bool(re.search(r"(?i)\b"+PSU_CONTEXT+r"\b",nearby))
                specs.append(dict(kind="psu" if explicit else "unbound_wattage", field=field,
                                  offset=offset+m.start(), raw=m.group(), wattage=watts,
                                  manual_review=True))
    warnings = []
    for kind in ("cpu","gpu"):
        ids = {i for c in claims if c["kind"]==kind for i in c["compatible_ids"]}
        if len(ids)>1:
            warnings.append(dict(kind=kind, reason="multiple_model_claims", ids=sorted(ids)))
    for i in sorted({i for c in claims for i in c["compatible_ids"]}):
        capacities = {c["vram_claim_gb"] for c in claims if i in c["compatible_ids"] and c["vram_claim_gb"] is not None}
        if len(capacities)>1:
            warnings.append(dict(kind="gpu", reason="multiple_vram_claims", id=i, capacities_gb=sorted(capacities)))
    if any(s.get("quantity_conflict") for s in specs):
        warnings.append(dict(kind="ram", reason="kit_quantity_conflict"))
    generations = {g for s in specs if s["kind"]=="ram" for g in s["generation_claims"]}
    if len(generations)>1:
        warnings.append(dict(kind="ram", reason="multiple_generation_claims", generations=sorted(generations)))
    return dict(catalog_revision=catalog["revision"], catalog_models=len(catalog["records"]),
                model_claims=claims, specification_claims=specs, warnings=warnings,
                requires_review=True, valuation_authorized=False)
