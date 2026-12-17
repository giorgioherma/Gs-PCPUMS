"""Windows-local current-head scanner: repeat observations are intentional.

No history/deduplication across hours, valuations, alerts, raw HTML retention,
or production publication. Explicit source selection; dry-run is default.
Registered diagnostic adapters keep their existing route/access gates.
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import time
from collections import Counter
from lxml.etree import LxmlError
from datetime import datetime, timezone
from urllib import error, parse, request

import acquisition_dispatch as dispatch
import acquisition_head_probe as transport
import acquisition_hourly_scope as scope
import acquisition_ebay_browse as ebay
import acquisition_capture_head as capture_head
from acquisition_hourly_readers import observations, reader_status
from eu_sources import profile

PRIORITY = ("bolha", "ebay", "vinted", "wallapop-es", "wallapop-it",
            "wallapop-pt", "facebook-marketplace")
TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
TOKEN_SCOPE = "https://api.ebay.com/oauth/api_scope"


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def plan_status(source, ebay_api=False):
    if source not in scope.marketplace_ids():
        return "outside_marketplace_scope"
    p = profile(source)
    if p["method_hold"]:
        return "access_method_pending"
    if source == "ebay":
        return "api_credentials_required" if ebay_api else "transport_pending"
    if source in scope.diagnostic_candidates():
        return "registered_head"
    if source in capture_head.CANDIDATES:
        return "candidate_head"
    return "transport_pending"


def _api_json(req, stage, opener):
    try:
        with opener.open(req, timeout=12) as res:
            if res.status != 200:
                raise transport.ProbeFailure(stage, "unexpected_http_status", res.status)
            if (res.headers.get_content_type() != "application/json"
                    or res.headers.get("Content-Encoding","identity").lower() != "identity"):
                raise transport.ProbeFailure(stage, "unexpected_content_type")
            data = res.read(transport.MAX_BODY_BYTES + 1)
            if not data or len(data) > transport.MAX_BODY_BYTES:
                raise transport.ProbeFailure(stage, "empty_or_oversized_response")
    except error.HTTPError as ex:
        # Never persist auth headers, secrets, or the server error body.
        raise transport.ProbeFailure(stage, "http_error", ex.code) from None
    except (error.URLError, TimeoutError, OSError):
        raise transport.ProbeFailure(stage, "transport_error") from None
    try:
        payload = json.loads(data)
    except (UnicodeError, ValueError):
        raise transport.ProbeFailure(stage, "invalid_json") from None
    if not isinstance(payload, dict):
        raise transport.ProbeFailure(stage, "invalid_json")
    return payload, hashlib.sha256(data).hexdigest()


class EbayClient:
    """Official Browse API client; secrets remain in the local environment."""
    def __init__(self):
        self.opener = request.build_opener(transport._NoRedirect)
        self.token = None
        self.expires = 0

    def _authorize(self):
        if self.token and time.monotonic() < self.expires:
            return self.token
        app = os.environ.get("PCPUMS_EBAY_APP_ID")
        secret = os.environ.get("PCPUMS_EBAY_CERT_ID")
        if not app or not secret:
            raise transport.ProbeFailure("preflight", "ebay_credentials_missing")
        basic = base64.b64encode((app + ":" + secret).encode()).decode("ascii")
        payload = parse.urlencode({"grant_type":"client_credentials","scope":TOKEN_SCOPE}).encode()
        req = request.Request(TOKEN_URL,data=payload,headers={
            "Authorization":"Basic "+basic,
            "Content-Type":"application/x-www-form-urlencoded",
            "Accept":"application/json","Accept-Encoding":"identity",
            "User-Agent":transport.USER_AGENT},method="POST")
        result,_ = _api_json(req,"ebay_oauth",self.opener)
        token = result.get("access_token")
        ttl = result.get("expires_in")
        if (not isinstance(token,str) or not token or any(c.isspace() for c in token)
                or type(ttl) is not int or ttl <= 60):
            raise transport.ProbeFailure("ebay_oauth","invalid_token_response")
        self.token,self.expires = token,time.monotonic()+ttl-60
        time.sleep(transport.MIN_ORIGIN_INTERVAL)
        return token

    def head(self, route):
        # The route is reconstructed from the existing pinned adapter, not user URL input.
        if route != ebay.route(route["marketplace"], next(k for k,v in ebay.CATEGORIES.items() if v==route["scope"]["category"])):
            raise ValueError("Invalid eBay route")
        req = request.Request(route["entry"],headers={
            "Authorization":"Bearer "+self._authorize(),
            "X-EBAY-C-MARKETPLACE-ID":route["marketplace"],
            "Accept":"application/json","Accept-Encoding":"identity",
            "User-Agent":transport.USER_AGENT})
        body,sha = _api_json(req,"ebay_head",self.opener)
        return ebay.extract(body,route,stamp(),"hourly:sha256:"+sha)


def scan(source, client):
    kind = plan_status(source, ebay_api=client is not None)
    if kind == "api_credentials_required":
        reports=[]
        for i, category in enumerate(ebay.CATEGORIES):
            if i:
                time.sleep(transport.MIN_ORIGIN_INTERVAL)
            try:
                page,stats = client.head(ebay.route(category=category))
                reports.append(dict(category=category,stats=stats,listings=observations([page])))
            except transport.ProbeFailure as ex:
                if not reports:
                    raise
                # Preserve the successful earlier category rather than discard it.
                return dict(source=source,at_utc=stamp(),status="partial",
                    listings=[r for p in reports for r in p["listings"]],
                    scopes=[dict(category=p["category"],stats=p["stats"]) for p in reports],
                    failed_category=category,stage=ex.stage,error=ex.kind,http_status=ex.status,
                    paused=ex.status in (401,403,429) or ex.kind in ("unexpected_content_type","invalid_json"))
        rows = [r for p in reports for r in p["listings"]]
        return dict(source=source,at_utc=stamp(),status="observed" if rows else "no_parsed_listings",
                    listings=rows,scopes=[dict(category=p["category"],stats=p["stats"]) for p in reports])
    if kind == "candidate_head":
        from acquisition_hourly_readers import read_saved
        plan = capture_head.prepare(source)
        body = transport._fetch(plan, strict_policy=True)
        at = stamp()
        parsed = read_saved(source,body,at)
        rows = parsed["listings"]
        return dict(source=source,at_utc=at,status="observed" if rows else "no_parsed_listings",
                    listings=rows,stats=parsed["stats"],paused=True,
                    input_kind="candidate_head",live_verified=False)
    if kind != "registered_head":
        return dict(source=source,at_utc=stamp(),status=kind)
    plan = dispatch.prepare(source)
    body = transport._fetch(plan,strict_policy=source in ("bazar-sk","hardwarehalle"))
    at = stamp()
    parsed = dispatch.parse(plan,body,at,"hourly:sha256:"+hashlib.sha256(body).hexdigest())
    rows = observations(parsed["pages"])
    return dict(source=source,at_utc=at,status="observed" if rows else "no_parsed_listings",
                listings=rows,stats=parsed["stats"])


def cycle(sources, client, paused, captures=None):
    for source in sources:
        if source in paused:
            yield dict(source=source,at_utc=stamp(),status="paused_after_failure")
            continue
        try:
            if captures and source in captures:
                from acquisition_capture_transport import scan_capture
                receipt=scan_capture(source,captures[source],stamp())
            else:
                receipt=scan(source,client)
            if receipt.get("paused"):
                paused.add(source)
            yield receipt
        except transport.ProbeFailure as ex:
            if (source in capture_head.CANDIDATES or ex.status in (401,403,429) or ex.stage in ("robots","preflight")
                    or ex.kind in ("unexpected_content_type","invalid_json")):
                paused.add(source)
            yield dict(source=source,at_utc=stamp(),status="failed",stage=ex.stage,
                       error=ex.kind,http_status=ex.status,paused=source in paused)
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,ArithmeticError,LxmlError) as ex:
            # Parser/route mismatch: do not continue hammering that source.
            paused.add(source)
            yield dict(source=source,at_utc=stamp(),status="failed",stage="parse",
                       error=type(ex).__name__,paused=True)


QUALIFICATION_SCHEMA = "pcpums-hourly-qualification-v1"
QUALIFICATION_ELIGIBLE = ("registered_head", "candidate_head", "api_credentials_required")


def qualification_plan(ebay_api=False):
    """Preflight every target without any marketplace network access."""
    results = []
    for source in scope.marketplace_ids():
        kind = plan_status(source, ebay_api=ebay_api)
        item = dict(source=source, reader=reader_status(source), transport=kind,
                    eligible_for_test=kind in QUALIFICATION_ELIGIBLE,
                    capture_input_supported=reader_status(source) in ("registered_head", "saved_page_reader"))
        if source in capture_head.ROUTES:
            item.update(capture_head.describe(source))
        if kind in ("registered_head", "candidate_head"):
            try:
                route = (capture_head.prepare(source) if kind == "candidate_head" else dispatch.prepare(source))
                item["input_kind"] = route["input_kind"]
                if kind == "registered_head":
                    item.update(route_count=1,public_routes={"category":route["entry"]},
                                access_gate="existing_registered_head")
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                item.update(eligible_for_test=False, transport="preflight_failed",
                            error=type(exc).__name__)
        results.append(item)
    from eu_sources import load
    excluded = [dict(source=s, reader="not_evaluated", transport=scope.scope(s), eligible_for_test=False)
                for s in sorted(set(load()[0]) - set(scope.marketplace_ids()))]
    return dict(schema=QUALIFICATION_SCHEMA, event="preflight", at_utc=stamp(),
                research_count=len(results)+len(excluded), excluded_sources=excluded,
                network_requests=0, production_enabled=False, verified_recurring_count=0,
                target_count=len(results),
                reader_counts=dict(Counter(r["reader"] for r in results)),
                transport_counts=dict(Counter(r["transport"] for r in results)),
                test_candidate_count=sum(r["eligible_for_test"] for r in results),
                sources=results)


def aggregate_receipt(receipt):
    """Shareable receipt: no listing titles, IDs, URLs, credentials or raw body."""
    rows = receipt.get("listings", [])
    out = {k:receipt[k] for k in ("source", "at_utc", "status", "stage",
           "error", "http_status", "paused", "failed_category", "input_kind",
           "live_verified", "capture_count", "capture_errors") if k in receipt}
    out["listing_count"] = len(rows)
    out["numeric_ask_count"] = sum(row.get("price") is not None for row in rows)
    return out


def qualify(plan, client=None):
    """Two bounded combined cycles; no calendar job or automatic activation.

    Any failed, partial or unparsed first read requires review before another
    request. Each independent candidate still receives its first attempt.
    """
    sources = [r["source"] for r in plan["sources"] if r["eligible_for_test"]]
    paused = set()
    observed = {}
    completed = 0
    for index in (1, 2):
        if not any(s not in paused for s in sources):
            break
        start = time.monotonic()
        results = []
        for receipt in cycle(sources, client, paused):
            summary = aggregate_receipt(receipt)
            source = summary["source"]
            if summary["status"] == "observed" and summary["listing_count"] > 0:
                observed[source] = observed.get(source, 0) + 1
            elif summary["status"] != "paused_after_failure":
                # Unknown/empty responses are not proof of an empty marketplace.
                paused.add(source)
                summary["paused"] = True
            results.append(summary)
        completed += 1
        yield dict(schema=QUALIFICATION_SCHEMA, event="cycle", cycle=index,
                   at_utc=stamp(), production_enabled=False,
                   status_counts=dict(Counter(r["status"] for r in results)),
                   results=results)
        if index == 1 and any(s not in paused for s in sources):
            time.sleep(max(0, scope.POLL_INTERVAL_SECONDS-(time.monotonic()-start)))
    twice = sorted(s for s,n in observed.items() if n == 2)
    yield dict(schema=QUALIFICATION_SCHEMA, event="result", at_utc=stamp(),
               production_enabled=False, completed_cycle_count=completed,
               test_candidate_count=len(sources), observed_both_cycles=twice,
               observed_both_count=len(twice), needs_review=sorted(paused),
               # No implicit production qualification from this diagnostic.
               automatically_enabled_count=0)


def main(argv=None):
    p=argparse.ArgumentParser(description="One current-head read per selected source per hour; no inter-cycle deduplication")
    p.add_argument("--sources",default=",".join(PRIORITY))
    p.add_argument("--run",action="store_true",help="Explicit local execution")
    p.add_argument("--repeat",action="store_true",help="Repeat every hour in this Windows process")
    p.add_argument("--ebay-api",action="store_true",help="Explicit optional official eBay Browse API fallback")
    p.add_argument("--qualify",action="store_true",help="Full-roster dry preflight, or with --run two bounded Windows-local qualification cycles; aggregate receipts only")
    p.add_argument("--capture-manifest", help="Owner-provided local captures (single pass, no network)")
    args=p.parse_args(argv)
    if args.capture_manifest:
        if args.run or args.repeat or args.qualify or args.ebay_api:
            p.error("Capture-only mode cannot fetch or schedule")
        from acquisition_capture_transport import manifest
        try:
            captures=manifest(args.capture_manifest)
        except (OSError, ValueError, TypeError, KeyError) as ex:
            p.error("Invalid capture manifest: "+type(ex).__name__)
        for receipt in cycle(sorted(captures),None,set(),captures):
            print(json.dumps(aggregate_receipt(receipt),sort_keys=True),flush=True)
        return 0
    if args.qualify:
        if args.repeat or args.sources != ",".join(PRIORITY):
            p.error("--qualify selects the full roster and performs at most two cycles")
        plan=qualification_plan(args.ebay_api)
        print(json.dumps(plan,sort_keys=True),flush=True)
        if not args.run:
            return 0
        if sys.platform!="win32":
            p.error("Live hourly execution is Windows-local only")
        client=EbayClient() if args.ebay_api else None
        try:
            for receipt in qualify(plan,client):
                print(json.dumps(receipt,sort_keys=True),flush=True)
            return 0 if receipt["observed_both_count"] else 2
        except KeyboardInterrupt:
            return 130
    sources=tuple(x.strip() for x in args.sources.split(",") if x.strip())
    if not sources or len(set(sources))!=len(sources) or any(x not in scope.marketplace_ids() for x in sources):
        p.error("Select distinct marketplace IDs")
    if args.repeat and not args.run:
        p.error("--repeat requires --run")
    if not args.run:
        print(json.dumps({s:plan_status(s, ebay_api=args.ebay_api) for s in sources},sort_keys=True))
        return 0
    if sys.platform!="win32":
        p.error("Live hourly execution is Windows-local only")
    client=EbayClient() if args.ebay_api and "ebay" in sources else None
    paused=set()
    successful=False
    try:
        while True:
            start=time.monotonic()
            for receipt in cycle(sources,client,paused):
                successful = successful or bool(receipt.get("listings"))
                print(json.dumps(receipt,ensure_ascii=True,sort_keys=True),flush=True)
            if not args.repeat or all(x in paused or plan_status(x, ebay_api=client is not None) not in ("registered_head","api_credentials_required") for x in sources):
                break
            time.sleep(max(0,scope.POLL_INTERVAL_SECONDS-(time.monotonic()-start)))
    except KeyboardInterrupt:
        return 0
    return 0 if successful else 2


if __name__=="__main__":
    raise SystemExit(main())
