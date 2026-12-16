"""Windows-local qualification of previously inconclusive cloud routes.

Explicit one-shot diagnostic, not dispatcher registration or permission grant.
No arbitrary URLs, retries, redirects, raw content storage or source activation.
"""
import argparse
from collections import Counter
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit, parse_qs

import acquisition_head_probe as probe
from eu_sources import profile

SCHEMA = "pcpums-local-route-qualification-v1"
# Exact previously attempted routes; no HTTP 403, challenge or method-hold cases.
ROUTES = {
    "allegro": ("https://allegro.pl/kategoria/podzespoly-komputerowe-4226", "content", "TimeoutError", "2026-12-16T02:12:57Z"),
    "bazar-sk": ("https://pocitace.bazar.sk/pc-komponenty/predaj/", "unknown", "ConnectionResetError", "2026-12-16T00:36:39Z"),
    "alo-bg": ("https://www.alo.bg/obiavi/komputri-ofis-tehnika/komputarni-komponenti/", "robots", "URLError", "2026-12-16T07:29:42Z"),
    "maltapark": ("https://maltapark.com/listings/category/13/", "robots", "ValueError", "2026-12-16T04:46:32Z"),
    "hinnavaatlus": ("https://foorum.hinnavaatlus.ee/viewforum.php?f=3", "robots", "ValueError", "2026-12-16T04:48:05Z"),
}


def prepare(sources):
    if not sources or len(sources) > len(ROUTES) or len(set(sources)) != len(sources):
        raise ValueError("Require explicit unique source list")
    result = []
    origins = set()
    for source in sources:
        if source not in ROUTES:
            raise ValueError("Source not eligible for inconclusive-route qualification")
        entry, stage, reason, stamp = ROUTES[source]
        p = profile(source)
        if not p or p["method_hold"] or p["enabled"] or not any(x["url"] == entry for x in p["search_references"]):
            raise ValueError("Source held or route changed")
        u = urlsplit(entry)
        if u.scheme != "https" or not u.hostname or u.username or u.password or u.fragment or u.hostname in origins:
            raise ValueError("Invalid or repeated origin")
        origins.add(u.hostname)
        result.append(dict(source=source, entry=entry, input_kind="html",
                           cloud_failure=dict(stage=stage, reason=reason, utc=stamp, http_status=None)))
    return result


def structure(source, entry, body):
    """Count only candidate link forms from the public response; not admitted IDs."""
    from lxml import html
    dom = html.fromstring(body)
    origin = urlsplit(entry).hostname
    candidates = set()
    same_origin = 0
    numeric_path_links = 0
    for anchor in dom.xpath("//a[@href]"):
        u = urlsplit(urljoin(entry, anchor.get("href")))
        if u.scheme != "https" or u.hostname != origin or u.username or u.password:
            continue
        same_origin += 1
        numeric_path_links += int(bool(re.search(r"[0-9]+", u.path)))
        token = None
        if source == "bazar-sk":
            m = re.fullmatch(r"/([0-9]+)-[^/]+/", u.path)
            token = m[1] if m else None
        elif source == "allegro":
            m = re.fullmatch(r"/oferta/[^/]+-([0-9]+)/?", u.path)
            q = parse_qs(u.query).get("offerId", [])
            token = m[1] if m else q[0] if u.path.startswith("/produkt/") and len(q)==1 and q[0].isdigit() else None
        elif source == "alo-bg":
            m = re.fullmatch(r"/[^/]+-([0-9]+)", u.path)
            token = m[1] if m else None
        elif source == "hinnavaatlus":
            q = parse_qs(u.query).get("t", [])
            token = q[0] if u.path == "/viewtopic.php" and len(q)==1 and q[0].isdigit() else None
        if token:
            candidates.add(token)
    extra = bazar_structure(dom, entry) if source == "bazar-sk" else {}
    return dict(**extra, same_origin_link_count=same_origin, numeric_path_link_count=numeric_path_links,
                candidate_token_count=len(candidates), candidate_pattern_available=source in {"allegro","alo-bg","hinnavaatlus","bazar-sk"},
                parser_qualified=False, listing_identity_verified=False)



def bazar_structure(dom, entry):
    """Report repeated candidate card shapes, not individual offers or seller data."""
    def token(a):
        u = urlsplit(urljoin(entry, a.get("href", "")))
        m = re.fullmatch(r"/([0-9]+)-[^/]+/", u.path)
        return m[1] if u.scheme == "https" and u.netloc == urlsplit(entry).netloc and m else None
    def signature(n):
        classes = sorted(c for c in n.get("class", "").split()
                         if re.fullmatch(r"[a-zA-Z_-][a-zA-Z0-9_-]{0,60}", c)
                         and not re.search(r"[0-9]{3,}", c))
        return n.tag + ("." + ".".join(classes) if classes else "")
    links = Counter()
    ancestors = {}
    fields = {}
    seen = set()
    for a in dom.xpath("//a[@href]"):
        ident = token(a)
        if not ident:
            continue
        links[signature(a)] += 1
        for parent in list(a.iterancestors())[:6]:
            if parent.tag not in ("div", "article", "li", "section", "tr"):
                continue
            ids = {x for child in parent.xpath(".//a[@href]") if (x := token(child))}
            if ids != {ident}:
                continue
            sig = signature(parent)
            key = (ident, sig)
            if key in seen:
                continue
            seen.add(key)
            ancestors.setdefault(sig, set()).add(ident)
            stats = fields.setdefault(sig, Counter())
            for child in parent.xpath(".//*"):
                cls = child.get("class", "")
                if child.tag in ("h2","h3","h4") or re.search(r"price|cena|title|name|nadpis|top|date|datum", cls, re.I):
                    stats[signature(child)] += 1
    ranked = sorted(ancestors, key=lambda x: (-len(ancestors[x]), x))[:12]
    return dict(candidate_link_shapes=dict(links.most_common(12)),
                candidate_card_shapes=[dict(shape=s, unique_ids=len(ancestors[s]),
                                            field_shapes=dict(fields[s].most_common(15))) for s in ranked])


def audit(sources, run=False, sleeper=time.sleep):
    plans = prepare(sources)
    out = dict(schema=SCHEMA, mode="one_shot" if run else "dry_run",
               production_enabled=False, results=[])
    if not run:
        out["results"] = [dict(p, status="ready_to_test") for p in plans]
        return out
    for i, plan in enumerate(plans):
        if i:
            sleeper(10)
        result = dict(source=plan["source"], entry=plan["entry"], cloud_failure=plan["cloud_failure"],
                      utc=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z"))
        try:
            body = probe._fetch(plan, strict_policy=True)
            result.update(status="response_received", http_status=200,
                          body_sha256=hashlib.sha256(body).hexdigest(),
                          environment_difference_possible=True)
            result.update(structure(plan["source"],plan["entry"],body))
        except probe.ProbeFailure as e:
            result.update(status="stopped", stage=e.stage, reason=e.kind, http_status=e.status,
                          environment_difference_possible=False)
        except (ValueError,TypeError,KeyError,UnicodeError,AttributeError) as e:
            result.update(status="structure_unverified", reason=type(e).__name__)
        result["production_enabled"] = False
        out["results"].append(result)
    return out


def main(argv=None):
    cli = argparse.ArgumentParser(description="One local qualification pass on previously inconclusive cloud routes")
    cli.add_argument("--sources", required=True, help="Explicit comma-separated sources; supported: "+",".join(ROUTES))
    cli.add_argument("--run", action="store_true", help="Perform the strictly policy-checked head request")
    args = cli.parse_args(argv)
    # Live qualification belongs on the owner's Windows machine, not CI.
    if args.run and sys.platform != "win32":
        cli.error("Live route qualification is Windows-local only")
    try:
        out = audit([s.strip() for s in args.sources.split(",")], run=args.run)
    except ValueError:
        print(json.dumps(dict(schema=SCHEMA,status="preflight_failed",network_requests=0)))
        return 2
    print(json.dumps(out,sort_keys=True,ensure_ascii=False))
    return 0 if all(r["status"] in ("response_received","ready_to_test") for r in out["results"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
