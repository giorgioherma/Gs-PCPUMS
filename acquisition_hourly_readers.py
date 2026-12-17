"""Current-head reader assembly; *no* added live transport or activation.

Existing source-local parsers stay authoritative. Saved-page input alone is explicitly offline. A separate one-shot
diagnostic transport may pass a freshly fetched body through the same parser. Both paths use
the same flat hourly listing output, preserving native uncertainty.
"""
import hashlib
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

import acquisition_dispatch as dispatch
import acquisition_hourly_scope as scope
import acquisition_browser_catalogs as catalogs
import acquisition_browser_heads as heads
import acquisition_browser_remaining as remaining
import acquisition_browser_recovery as recovery
import acquisition_browser_rendered as rendered
import acquisition_browser_round5 as round5
import acquisition_bolha_head as bolha
import discovery_index as di

MAX_BODY_BYTES = 8_000_000

# Use only source-local readers already present, or a separately reviewed port.
# This registry is deliberately separate from the network-route allowlist.
_OFFLINE = {}
for module in (catalogs, heads, remaining, recovery, rendered, round5):
    for source in module.ROUTES:
        if source in scope.marketplace_ids() and source not in scope.diagnostic_candidates():
            if source in _OFFLINE:
                raise ValueError("Duplicate offline reader")
            _OFFLINE[source] = module
_OFFLINE["bolha"] = bolha


def reader_status(source):
    if source not in scope.marketplace_ids():
        return "outside_marketplace_scope"
    if source in scope.diagnostic_candidates():
        return "registered_head"
    if source in _OFFLINE:
        return "saved_page_reader"
    return "missing_reader"


def coverage():
    return {s: reader_status(s) for s in scope.marketplace_ids()}


def _bounded(body):
    if not isinstance(body, bytes) or not body or len(body) > MAX_BODY_BYTES:
        raise ValueError("Expected bounded nonempty response bytes")


def unwrap_saved_html(body):
    """Firefox View Source exports wrap original markup in numbered text spans.

    Decode the wrapper as UTF-8 rather than guessing its original page encoding.
    Direct HTML bytes are left untouched for each source parser.
    """
    from lxml import html
    _bounded(body)
    dom = html.fromstring(body)
    if not dom.xpath('//body[@id="viewsource"]'):
        return body
    # Saved Firefox wrapper is UTF-8; require valid text, do not repair silently.
    decoded = html.fromstring(body.decode("utf-8-sig"))
    lines = decoded.xpath('//body[@id="viewsource"]/span[starts-with(@id,"line")]')
    if not lines:
        raise ValueError("Empty Firefox source capture")
    raw = "".join(n.text_content() for n in lines)
    if not raw.strip():
        raise ValueError("Empty Firefox source capture")
    # Unicode input avoids reinterpreting text using the original HTML charset.
    return raw


def _listing(row):
    """Common worker output: no currency conversion or price invention."""
    url = row["url"]
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("Expected native HTTPS listing URL")
    ident = row.get("listing_id")
    title = row.get("title")
    if ident is not None:
        di.text(ident)
    di.text(title)
    price, currency = row.get("price"), row.get("currency")
    if price is None:
        currency = None
    else:
        if not isinstance(price, str) or not isinstance(currency, str) or len(currency) != 3:
            raise ValueError("Invalid native ask")
        try:
            d = Decimal(price)
        except InvalidOperation as exc:
            raise ValueError("Invalid native ask") from exc
        if not d.is_finite() or d < 0:
            raise ValueError("Invalid native ask")
    out = dict(url=url, listing_id=ident, title=title, price=price, currency=currency)
    # Preserve caveats for offline samples, auction modes, title hints and URLs.
    for key in ("offer_kind", "preview", "title_basis", "identity_mode"):
        if key in row:
            out[key] = row[key]
    return out


def observations(pages):
    """Use the same flat observation output from registered or saved readers."""
    return [_listing(dict(url=r["url"], listing_id=r.get("listing_id"),
                          title=r["material"].get("title"), price=r["material"].get("price"),
                          currency=r["material"].get("currency")))
            for p in pages for r in p["observations"]]


def read_saved(source, body, read_at_utc):
    """Read an owner-supplied snapshot; read time is not its publication time.

    No raw capture, result rows or credentials are written to disk by this
    function. Caller is responsible for selecting the evidenced category.
    """
    _bounded(body)
    di.utc(read_at_utc)
    mode = reader_status(source)
    proof = "saved:sha256:" + hashlib.sha256(body).hexdigest()
    if mode == "registered_head":
        plan = dispatch.prepare(source)
        raw = unwrap_saved_html(body) if plan["input_kind"] == "html" else body
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        parsed = dispatch.parse(plan, raw, read_at_utc, proof)
        listings = observations(parsed["pages"])
        stats = parsed["stats"]
    elif mode == "saved_page_reader":
        module = _OFFLINE[source]
        raw = unwrap_saved_html(body)
        if module is heads:
            page, stats = heads.extract(raw, heads.route(source), read_at_utc, proof)
            listings = observations([page])
        else:
            if module is bolha:
                rows, stats = bolha.extract(raw)
            elif module in (recovery, rendered, round5):
                rows, stats = module.extract(raw, source)
            else:
                rows, stats = module.extract(raw, module.route(source))
            listings = [_listing(r) for r in rows]
    else:
        raise ValueError("No current marketplace reader")
    return dict(source=source, read_at_utc=read_at_utc, input_kind="saved_page",
                status="parsed_snapshot" if listings else "no_parsed_listings",
                offline_only=True, enabled=False, ordering_qualified=False,
                listings=listings, stats=stats)


def main(argv=None):
    """Local offline parser check, aggregate output by default."""
    import argparse
    import json
    from lxml.etree import LxmlError
    from datetime import datetime, timezone

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--coverage", action="store_true", help="List all reader statuses")
    p.add_argument("--source", choices=scope.marketplace_ids())
    p.add_argument("--file", help="Saved HTML or RSS capture for the selected source")
    p.add_argument("--show-listings", action="store_true", help="Print extracted listings locally")
    args = p.parse_args(argv)
    if args.coverage:
        if args.source or args.file or args.show_listings:
            p.error("--coverage is a standalone audit")
        print(json.dumps(coverage(), sort_keys=True))
        return 0
    if not args.source or not args.file:
        p.error("Select --source and --file")
    try:
        with open(args.file, "rb") as f:
            body = f.read(MAX_BODY_BYTES + 1)
        at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        result = read_saved(args.source, body, at)
    except (OSError, ValueError, TypeError, UnicodeError, ArithmeticError, LxmlError) as exc:
        print(json.dumps(dict(source=args.source, status="offline_read_failed",
                              error=type(exc).__name__, offline_only=True, enabled=False)))
        return 2
    if not args.show_listings:
        result["listing_count"] = len(result.pop("listings"))
    print(json.dumps(result, sort_keys=True, ensure_ascii=True))
    return 0 if result["status"] == "parsed_snapshot" else 2


if __name__ == "__main__":
    raise SystemExit(main())

