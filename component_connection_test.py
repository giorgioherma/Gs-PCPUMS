"""Manual component connectivity smoke test. No state, valuation or scheduling."""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone

import acquisition_dispatch as dispatch
import acquisition_hourly_readers as readers
import acquisition_hourly_scope as scope
from acquisition_head_probe import _fetch, ProbeFailure
from eu_sources import profile

# Explicit component category routes from existing research. Mixed categories
# are deliberately not used. These are diagnostic inputs, not activation.
SAVED_COMPONENTS = {
    "alio": "https://www.alio.lt/kompiuterija/kompiuteriu-dalys/parduoda.html",
    "allegro": "https://allegro.pl/kategoria/podzespoly-komputerowe-4226",
    "annonce": "https://www.annonce.cz/hardware.html",
    "aukcije-hr": "https://aukcije.hr/komponente-za-pc",
    "aukro-cz": "https://aukro.cz/pc-komponenty",
    "aukro-sk": "https://aukro.sk/komponenty-pre-pc",
    "bazaraki": "https://www.bazaraki.com/computers-and-games/hardware/",
    "ebay": "https://www.ebay.de/b/Computer-Komponenten/175673/bn_1618755?_sop=10&rt=nc",
    "jofogas": "https://www.jofogas.hu/magyarorszag/alkatresz-kiegeszito?q=pc",
    "okidoki": "https://www.okidoki.ee/buy/2506/?p=4",
    "osta-ee": "https://www.osta.ee/kategooria/arvutid/komponendid",
    "publi24": "https://www.publi24.ro/anunturi/electronice/calculatoare/componente/",
    "sbazar": "https://www.sbazar.cz/57-pc-prislusenstvi",
    "wallapop-it": "https://it.wallapop.com/informatica-e-elettronica/componenti-pc",
}
COMPONENT_SCOPES = {"gpu", "cpu", "ram", "motherboard", "storage", "cooling",
                    "case_psu", "components", "component", "misc-components",
                    "pc-components", "graphics-cards"}

def plan(source):
    if profile(source)["method_hold"]:
        return None, "method_hold"
    mode = readers.reader_status(source)
    if mode == "missing_reader":
        return None, "missing_reader"
    if mode == "registered_head":
        p = dispatch.prepare(source)
        category = str(p["scope"].get("category", "")).lower()
        if category not in COMPONENT_SCOPES:
            return None, "component_scope_not_established:" + category
        if source == "hardwarehalle":
            return None, "mixed_default_route"
        return p, None
    url = SAVED_COMPONENTS.get(source)
    if not url:
        return None, "component_route_not_established"
    return dict(source=source, entry=url, input_kind="html"), None

def check(source, dry=False):
    mode = readers.reader_status(source)
    out = dict(source=source, reader=mode)
    try:
        p, reason = plan(source)
        if p is None:
            return dict(out, status="SKIP", reason=reason)
        out["route"] = p["entry"]
        if dry:
            return dict(out, status="READY")
        if source in ("bazar-sk", "hardwarehalle") and sys.platform != "win32":
            return dict(out, status="SKIP", reason="windows_local_only")
        body = _fetch(p, strict_policy=True)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        if mode == "registered_head":
            parsed = dispatch.parse(p, body, stamp, "local-head:sha256:" + hashlib.sha256(body).hexdigest())
            rows = readers.observations(parsed["pages"])
        else:
            rows = readers.read_saved(source, body, stamp)["listings"]
        return dict(out, status="PASS" if rows else "FAIL", retrieved_utc=stamp,
                    parsed=len(rows), priced=sum(r["price"] is not None for r in rows),
                    samples=rows[:3], availability_verified=False)
    except ProbeFailure as exc:
        return dict(out, status="FAIL", stage=exc.stage, reason=exc.kind, http_status=exc.status)
    except Exception as exc:
        return dict(out, status="FAIL", reason=type(exc).__name__)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--source", choices=scope.marketplace_ids())
    args = parser.parse_args()
    counts = {}
    for source in ([args.source] if args.source else scope.marketplace_ids()):
        result = check(source, args.dry_run)
        print(json.dumps(result, ensure_ascii=True), flush=True)
        status = result["status"]
        counts[status] = counts.get(status, 0) + 1
    print(json.dumps({"summary": counts, "dry_run": args.dry_run}), flush=True)
    return int(bool(counts.get("FAIL")))

if __name__ == "__main__":
    raise SystemExit(main())
