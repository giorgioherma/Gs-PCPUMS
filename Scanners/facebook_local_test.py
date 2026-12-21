
import argparse
import importlib.metadata
import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlencode, urlsplit, parse_qs
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = PROJECT_ROOT / "third-party" / "facebook-marketplace-scraper-main"
OUTPUT = PROJECT_ROOT / "facebook_snapshots"
REGISTRY = PROJECT_ROOT / "data" / "facebook_city_scopes.json"

sys.path.insert(0, str(UPSTREAM))


def extract_snapshot(html, scraper):
    """Read only embedded search-result JSON; never request listing details."""
    nodes = {}
    for doc in scraper._json_docs_from_html(html):
        scraper._collect_search_listing_nodes(doc, nodes)

    rows = []
    errors = 0
    for listing_id, node in nodes.items():
        try:
            row = scraper.flatten_listing(scraper.listing_from_json(node))
            if not str(listing_id).isdigit() or row.get("listing_id") != listing_id:
                raise ValueError("Invalid listing identity")
            rows.append(row)
        except Exception as exc:
            errors += 1
            print("Parser error:", listing_id, repr(exc))
    return rows, errors


def load_scopes():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    if registry.get("schema") != "facebook-city-scopes-v1":
        raise ValueError("Unexpected Facebook registry schema")
    scopes = registry["scopes"]
    for field in ("country", "native_location_id"):
        values = [scope[field] for scope in scopes]
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate scope {field}")
    if not all(scope["native_location_id"].isascii() and
               scope["native_location_id"].isdigit() for scope in scopes):
        raise ValueError("Invalid native location ID")
    return registry, scopes


def select_scope(scopes, selector):
    matches = [scope for scope in scopes if selector.casefold() in (
        scope["country"].casefold(), scope["city"].casefold(),
        scope["native_location_id"])]
    if len(matches) != 1:
        raise ValueError(f"Unknown or ambiguous registered scope: {selector}")
    return matches[0]


def search_url(scope, query):
    params = urlencode({"query": query, "sortBy": "creation_time_descend", "exact": "false"})
    return f"https://www.facebook.com/marketplace/{scope['native_location_id']}/search/?{params}"


def matches_search(url, scope, query, effective_radius=None, authenticated=False):
    import re
    parts = urlsplit(url)
    params = parse_qs(parts.query)
    path_ok = (parts.path.rstrip("/") == f"/marketplace/{scope['native_location_id']}/search"
               if effective_radius is None else
               re.fullmatch(r"/marketplace/[^/]+/search/?", parts.path) is not None)
    return (
        parts.scheme == "https"
        and parts.hostname == "www.facebook.com"
        and path_ok
        and (effective_radius is None or params.get("radius") == [str(effective_radius)] or (authenticated and "radius" not in params))
        and params.get("query") == [query]
        and params.get("sortBy") == ["creation_time_descend"]
    )


def search_route_locations(payload):
    """Only native search route props, never individual listing locations."""
    if isinstance(payload, dict):
        resource = payload.get("resource")
        props = payload.get("props")
        if (isinstance(resource, dict) and
                resource.get("__jsr") == "CometMarketplaceSearchContentContainer.react"
                and isinstance(props, dict) and isinstance(props.get("location"), dict)):
            yield props["location"]
        for value in payload.values():
            yield from search_route_locations(value)
    elif isinstance(payload, list):
        for value in payload:
            yield from search_route_locations(value)


def matches_location(location, scope, radius):
    import math
    try:
        lat, lon = float(location["latitude"]), float(location["longitude"])
        return (math.isfinite(lat) and math.isfinite(lon)
                and abs(lat - scope["latitude"]) <= 0.001
                and abs(lon - scope["longitude"]) <= 0.001
                and float(location["radius"]) == radius
                and str(location["vanityPageId"]) == scope["native_location_id"])
    except (KeyError, TypeError, ValueError):
        return False


def observe_route(response, locations):
    """Observe normal browser route delivery; never replay requests."""
    parts = urlsplit(response.url)
    if (parts.hostname != "www.facebook.com" or
            parts.path.rstrip("/") != "/ajax/bulk-route-definitions" or
            response.status != 200):
        return
    try:
        raw = response.text()
        if raw.startswith("for (;;);"):
            raw = raw[len("for (;;);"):]
        for location in search_route_locations(json.loads(raw)):
            locations.append({key: location.get(key) for key in
                              ("latitude", "longitude", "radius", "vanityPageId")})
    except (ValueError, TypeError):
        return


def snapshot_directory(scope, query):
    query_key = hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]
    return OUTPUT / scope["country"] / query_key


def apply_radius_last(page, scraper, requested):
    """Use the native dialog on the current search; never reload afterward."""
    import re
    target = scraper.supported_radius_km(requested)
    button = page.get_by_role("button", name=scraper._LOCATION_BUTTON_RE)
    button.first.wait_for(timeout=10000)
    if button.count() != 1:
        raise ValueError("Ambiguous location button")
    button.click(timeout=10000)
    dialog = page.locator(scraper._RADIUS_DIALOG).last
    field = dialog.locator('[role="combobox"][aria-haspopup="listbox"]')
    field.first.wait_for(timeout=10000)
    if field.count() != 1:
        raise ValueError("Ambiguous radius selector")
    field.click(timeout=10000)
    options = page.get_by_role("option")
    options.first.wait_for(timeout=10000)
    offered = {}
    for option in options.all():
        label = option.inner_text().strip()
        print("Radius option:", repr(label))
        number = re.match(r"^\s*(\d+)\b", label)
        if number:
            offered.setdefault(int(number.group(1)), []).append(option)
    if len(offered.get(target, [])) != 1:
        raise ValueError(f"Expected one {target} km option; found {sorted(offered)}")
    offered[target][0].click(timeout=10000)
    apply = dialog.get_by_role("button", name=re.compile(r"^(?:" + "|".join(map(re.escape, scraper._APPLY_LABELS)) + r")$", re.I))
    apply.click(timeout=10000)
    dialog.wait_for(state="hidden", timeout=10000)
    confirmed = page.get_by_role("button", name=re.compile(r"\b" + str(target) + r"\s*km\b", re.I))
    confirmed.wait_for(timeout=10000)
    page.wait_for_timeout(3000)
    if not confirmed.is_visible():
        raise ValueError("Radius reverted after Apply")
    return target


def prepare_public_search(page, scraper):
    """Dismiss optional overlays only; stop on required login or challenges."""
    import re
    page.wait_for_timeout(2000)
    scraper._raise_if_blocked(page, "public search")
    challenge = page.locator('iframe[src*="captcha" i], iframe[title*="captcha" i]')
    blocked = page.get_by_text(re.compile(r"^(Access denied|Verify you are human|Security check|Complete the CAPTCHA)$", re.I))
    if any(item.is_visible() for item in challenge.all() + blocked.all()):
        raise ValueError("Access challenge or denial")
    # Use the upstream ordinary UI controls (decline optional cookies).
    scraper.dismiss_overlays(page)
    scraper._raise_if_blocked(page, "public search")
    if any(item.is_visible() for item in challenge.all() + blocked.all()):
        raise ValueError("Access challenge or denial")
    if any(item.is_visible() for item in page.get_by_role("dialog").all()):
        raise ValueError("Unresolved dialog; manual inspection required")
    page.get_by_role("button", name=scraper._LOCATION_BUTTON_RE).first.wait_for(timeout=10000)


def native_city_probe(page, scraper, scope, query, previous_scope, batch=False, extra_page=False, authenticated=False, batch_nodes=None):
    """Diagnostic only: never publish a potentially stale native-navigation snapshot."""
    import re
    if batch:
        previous = json.loads((snapshot_directory(previous_scope, query) / "latest.json").read_text(encoding="utf-8"))
        before, errors = previous["listings"], previous["parser_errors"]
    else:
        before, errors = extract_snapshot(page.content(), scraper)
    if not before or errors:
        raise ValueError("Initial listing identities unavailable")
    before_ids = {row["listing_id"] for row in before}
    scraper._raise_if_blocked(page, "native city transition")
    location_button = page.get_by_role("button", name=scraper._LOCATION_BUTTON_RE)
    if not location_button.is_visible() or any(item.is_visible() for item in page.get_by_role("dialog").all()):
        print("UI recovery: upstream overlay dismissal")
        scraper.dismiss_overlays(page)
        scraper._raise_if_blocked(page, "native city transition after dismissal")
        if not location_button.is_visible() or any(item.is_visible() for item in page.get_by_role("dialog").all()):
            print("STOP: unresolved overlay or missing location control")
            return 1
    # Reuse upstream dialog readiness and ordinary UI recovery.
    dialog = scraper._open_location_dialog(page, page.url, 'input:not([readonly])')
    field = dialog.locator('input[role="combobox"]')
    if field.count() != 1:
        raise ValueError("Ambiguous city input")
    suggestions = []
    def observe_suggestions(response):
        if scraper.GRAPHQL_URL_PART not in response.url:
            return
        if scope["city"] not in scraper._request_texts(response.request.post_data):
            return
        try:
            body = response.text()
            if "city_street_search" in body:
                suggestions[:] = [item for doc in scraper._json_docs_from_graphql(body) for item in scraper._location_suggestions(doc)]
        except Exception as exc:
            print("Autocomplete read error:", type(exc).__name__)
    page.on("response", observe_suggestions)
    try:
        field.click(timeout=10000)
        field.fill("")
        field.press_sequentially(scope["city"], delay=scraper.TYPING_DELAY_MS)
        for _ in range(40):
            if suggestions:
                break
            page.wait_for_timeout(250)
    finally:
        page.remove_listener("response", observe_suggestions)
    print("Autocomplete suggestions:", json.dumps(suggestions, ensure_ascii=False))
    if not suggestions:
        raise ValueError("No complete city autocomplete response")
    import math
    def distance(item):
        return math.hypot(item["lat"] - scope["latitude"], (item["lon"] - scope["longitude"]) * math.cos(math.radians(scope["latitude"])))
    ranked = sorted(suggestions, key=distance)
    target = ranked[0]
    if distance(target) > 0.1 or (len(ranked) > 1 and abs(distance(ranked[1]) - distance(target)) < 0.00001):
        raise ValueError("City coordinates ambiguous or outside diagnostic tolerance")
    print("Resolved city:", json.dumps(target, ensure_ascii=False))
    # Inspect the page-wide dropdown; use the live full address only when unique.
    label = target.get("name")
    if not label:
        raise ValueError("Resolved city has no display label")
    candidate = page.get_by_text(label, exact=True).filter(visible=True)
    if candidate.count() != 1:
        print("Autocomplete UI:", json.dumps(page.evaluate("""() => Array.from(document.querySelectorAll('[role="option"],[role="listbox"],[role="combobox"]')).filter(e => e.getClientRects().length).map(e => ({role:e.getAttribute('role'),text:(e.innerText||'').slice(0,500),label:e.getAttribute('aria-label'),controls:e.getAttribute('aria-controls')}))"""), ensure_ascii=False))
        raise ValueError("Resolved city label not uniquely visible; inspect autocomplete UI")
    candidate.click(timeout=10000)
    apply = dialog.get_by_role("button", name=re.compile(r"^(?:" + "|".join(map(re.escape, scraper._APPLY_LABELS)) + r")$", re.I))
    responses = []
    destination = snapshot_directory(scope, query)
    capture = destination / ("native_capture_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    capture.mkdir(parents=True, exist_ok=False)
    manifest = []
    def observe_finished(request):
        parts = urlsplit(request.url)
        if parts.hostname == "www.facebook.com" and request.resource_type in ("xhr", "fetch"):
            responses.append(request)
    page.on("requestfinished", observe_finished)
    nodes = {}
    payloads = []
    try:
        apply.click(timeout=10000)
        dialog.wait_for(state="hidden", timeout=10000)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            scraper._raise_if_blocked(page, "native city probe")
            while responses:
                request = responses.pop(0)
                response = request.response()
                if not response:
                    continue
                params = parse_qs(request.post_data or "")
                operation = params.get("fb_api_req_friendly_name", [""])[0]
                entry = {"path": urlsplit(request.url).path, "status": response.status,
                         "operation": operation, "content_type": response.headers.get("content-type", "")}
                manifest.append(entry)
                # Save only marketplace search/route bodies, not unrelated account traffic.
                relevant = ("Marketplace" in operation and "Search" in operation) or entry["path"].rstrip("/") == "/ajax/route-definition"
                try:
                    if relevant and response.status == 200:
                        body = response.body()
                        entry["bytes"] = len(body)
                        name = f"response_{len(manifest):03d}.json"
                        (capture / name).write_bytes(body)
                        entry["file"] = name
                        for doc in scraper._json_docs_from_graphql(body.decode("utf-8-sig")):
                            found = {}
                            scraper._collect_search_listing_nodes(doc, found)
                            if found:
                                nodes.update(found)
                                payloads.append(doc)
                        entry["recognized_ids"] = len(nodes)
                except Exception as exc:
                    entry["error"] = type(exc).__name__
                print("Observed:", json.dumps(entry))
            if nodes:
                rendered_ids = {item["listing_id"] for anchor in scraper.BeautifulSoup(page.content(), "lxml").find_all("a", href=scraper.ITEM_RE) if (item := scraper.parse_tile(anchor)) and item.get("listing_id")}
                if rendered_ids == set(nodes):
                    break
            if batch_nodes:
                rendered_ids = {item['listing_id'] for anchor in scraper.BeautifulSoup(page.content(), 'lxml').find_all('a', href=scraper.ITEM_RE) if (item := scraper.parse_tile(anchor)) and item.get('listing_id')}
                if rendered_ids and rendered_ids <= batch_nodes.keys() and rendered_ids != before_ids:
                    nodes.update({key: batch_nodes[key] for key in rendered_ids})
                    print('Batch-wide structured ID match:', len(rendered_ids))
                    break
            page.wait_for_timeout(250)
        if extra_page and nodes:
            initial_ids = set(nodes)
            initial_visible = set()
            for attempt in range(41):
                initial_visible = set()
                for anchor in scraper.BeautifulSoup(page.content(), "lxml").find_all("a", href=scraper.ITEM_RE):
                    item = scraper.parse_tile(anchor)
                    if item and item.get("listing_id"):
                        initial_visible.add(item["listing_id"])
                if initial_ids == initial_visible:
                    break
                if attempt < 40:
                    page.wait_for_timeout(250)
            print("Render readiness:", json.dumps({"structured": len(initial_ids), "rendered": len(initial_visible), "overlap": len(initial_ids & initial_visible), "wait_iterations": attempt}))
            if initial_ids != initial_visible:
                raise ValueError("Initial batch not rendered; pagination not attempted")
            scraper._raise_if_blocked(page, "before pagination")
            def collect_extra():
                while responses:
                    request = responses.pop(0)
                    response = request.response()
                    operation = parse_qs(request.post_data or "").get("fb_api_req_friendly_name", [""])[0]
                    if not response or response.status != 200 or "MarketplaceSearch" not in operation:
                        continue
                    body = response.body()
                    for doc in scraper._json_docs_from_graphql(body.decode("utf-8-sig")):
                        found = {}
                        scraper._collect_search_listing_nodes(doc, found)
                        if found:
                            nodes.update(found)
                            payloads.append(doc)
                    (capture / "pagination_response.json").write_bytes(body)
                return len(nodes)
            feeds = [feed for doc in payloads for feed in scraper._search_feed_units(doc)]
            print("Initial page_info:", json.dumps([{"has_next_page": (feed.get("page_info") or {}).get("has_next_page")} for feed in feeds]))
            if any(item.is_visible() for item in page.get_by_role("dialog").all()):
                scraper.dismiss_overlays(page)
                if any(item.is_visible() for item in page.get_by_role("dialog").all()):
                    raise ValueError("Unresolved overlay; pagination stopped")
            grid_link = page.locator('a[href*="/marketplace/item/"]').filter(visible=True).first
            grid_link.hover(timeout=10000)
            def scroll_state():
                return page.evaluate("""() => ({windowY: window.scrollY, height: document.body.scrollHeight,
                    containers: Array.from(document.querySelectorAll('*')).filter(e => e.scrollTop > 0).map(e => ({tag: e.tagName, top: e.scrollTop}))})""")
            print("Scroll before:", json.dumps(scroll_state()))
            if not feeds or not all((feed.get("page_info") or {}).get("has_next_page") is False for feed in feeds):
                scraper.scroll_to_load(page, max_scrolls=1, pause_ms=4000, progress=collect_extra)
                collect_extra()
            print("Scroll after:", json.dumps(scroll_state()))
            scraper._raise_if_blocked(page, "after pagination")
            print("Pagination:", json.dumps({"initial": len(initial_ids), "additional": len(set(nodes)-initial_ids), "total": len(nodes)}))
    finally:
        page.remove_listener("requestfinished", observe_finished)
        (capture / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("Raw diagnostic capture:", capture)
    html = page.content()
    rows = []
    errors = 0
    for listing_id, node in nodes.items():
        try:
            row = scraper.flatten_listing(scraper.listing_from_json(node))
            if not str(listing_id).isdigit() or row.get("listing_id") != listing_id:
                raise ValueError("Invalid listing identity")
            rows.append(row)
        except Exception as exc:
            errors += 1
            print("Parser error:", listing_id, repr(exc))
    # Upstream rendered tile parser provides independent evidence of visible results.
    visible = {}
    for anchor in scraper.BeautifulSoup(html, "lxml").find_all("a", href=scraper.ITEM_RE):
        item = scraper.parse_tile(anchor)
        if item and item.get("listing_id"):
            visible[item["listing_id"]] = scraper.flatten_listing(item)
    print("Rendered tile IDs:", len(visible), "new:", len(set(visible) - before_ids))
    ids = {row["listing_id"] for row in rows}
    destination = snapshot_directory(scope, query)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "native_probe.html").write_text(html, encoding="utf-8")
    (destination / "native_response_listings.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (destination / "native_rendered_listings.json").write_text(json.dumps(list(visible.values()), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    report = {"rendered_count": len(visible), "rendered_new_ids": len(set(visible) - before_ids), "response_rendered_overlap": len(ids & set(visible)), "observed_responses": len(manifest), "saved_bodies": sum("file" in item for item in manifest), "capture_directory": str(capture), "response_payload_count": len(payloads), "previous_country": previous_scope["country"], "country": scope["country"],
              "final_url": page.url, "before_count": len(before_ids), "after_count": len(ids),
              "shared_ids": len(before_ids & ids), "new_ids": len(ids - before_ids),
              "parser_errors": errors, "city_verified": False}
    (destination / "native_probe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Native probe:", json.dumps(report))
    valid = bool(ids and not errors and visible and (set(visible) <= ids if extra_page else ids == set(visible)))
    valid = valid and matches_search(page.url, scope, query, scraper.supported_radius_km(scope["requested_radius_km"]), authenticated=authenticated)
    if batch:
        if not valid:
            print("STOP: native batch validation failed; previous snapshot preserved")
            return 2
        report.update({"scope": scope, "captured_utc": datetime.now(timezone.utc).isoformat(),
                       "collection_boundary": "native_first_batch_no_scroll",
                       "ordering_verified": False, "requested_radius_km": scope["requested_radius_km"],
                       "effective_radius_km": None, "radius_evidence": "keyword-start UI validation; native centre unverified" if authenticated else "URL only; native centre unverified",
                       "requested_url": search_url(scope, query), "http_status": None,
                       "listing_count": len(rows), "listings": rows})
        (destination / "latest_native_nodes.json").write_text(json.dumps(list(nodes.values()), ensure_ascii=False, indent=2), encoding="utf-8")
        (destination / "latest.html").write_text(html, encoding="utf-8")
        (destination / "latest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if valid else 2


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--login", action="store_true", help="Manually authenticate a dedicated local browser profile")
    parser.add_argument("--authenticated", action="store_true", help="Reuse the local authenticated profile")
    mode.add_argument("--snapshot", type=Path, help="Replay saved HTML without network access")
    mode.add_argument("--list-scopes", action="store_true")
    mode.add_argument("--plan", action="store_true", help="Print one search URL without network access")
    parser.add_argument("--extra-page", action="store_true", help="Test one extra scroll on the native probe destination")
    parser.add_argument("--native-probe", action="store_true", help="Diagnostic AT to BE native city switch")
    parser.add_argument("--all-cities", action="store_true", help="Select every registered scope for --plan or --live")
    parser.add_argument("--city", help="Registered country code, city name or native ID; default registry pilot")
    parser.add_argument("--query", default="grafická karta")
    parser.add_argument("--sample-limit", type=int,
                        help="retain at most this many listing summaries; raw first-page HTML remains local")
    parser.add_argument("--headed", action="store_true", help="Show Chromium for visual debugging")
    args = parser.parse_args()

    if args.sample_limit is not None and args.sample_limit < 1:
        parser.error("--sample-limit must be at least 1")
    if args.authenticated and not args.live:
        parser.error("--authenticated requires --live")
    if args.extra_page and not args.native_probe:
        parser.error("--extra-page requires --native-probe")
    if args.native_probe and (not args.live or args.all_cities or args.city):
        parser.error("--native-probe requires --live without other scope selectors")
    if args.all_cities and (args.city or not (args.live or args.plan)):
        parser.error("--all-cities requires --live or --plan and cannot be combined with --city")

    if args.list_scopes or args.live or args.plan:
        try:
            registry, scopes = load_scopes()
            if args.list_scopes:
                for scope in scopes:
                    print(scope["country"], scope["city"], scope["native_location_id"],
                          "requested radius:", scope["requested_radius_km"],
                          "verified radius:", scope["radius_km"], scope["status"])
                print("Scopes:", len(scopes))
                return 0
            selected = [select_scope(scopes, c) for c in ("AT", "BE")] if args.native_probe else scopes if args.all_cities else [select_scope(scopes, args.city or registry["pilot"]["country"])]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            parser.error(str(exc))

    if args.plan:
        for scope in selected:
            print(scope["country"], search_url(scope, args.query))
            print("Snapshot directory:", snapshot_directory(scope, args.query))
            print("Requested radius:", scope["requested_radius_km"], "(not applied or verified)")
        print("Scopes:", len(selected))
        return 0

    print("Python:", sys.version)
    print("Environment:", sys.executable)

    for package in ("crawlee", "playwright", "beautifulsoup4", "lxml"):
        try:
            print(package, importlib.metadata.version(package))
        except importlib.metadata.PackageNotFoundError:
            print(package, "NOT INSTALLED")

    try:
        from fb_scraper import scraper, browser as upstream_browser
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        print("IMPORT FAILED:", repr(exc))
        return 1

    print("Upstream import: PASS")
    print("Source:", scraper.__file__)

    if args.snapshot:
        rows, errors = extract_snapshot(args.snapshot.read_text(encoding="utf-8"), scraper)
        OUTPUT.mkdir(exist_ok=True)
        (OUTPUT / "latest_structured.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        print("Listings:", len(rows))
        print("Parser errors:", errors)
        return 0 if rows and not errors else 2

    import os
    profile = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local" / "share"))) / "PCPUMS" / "facebook-profile"
    if args.login:
        profile.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(str(profile), channel="chromium", headless=False)
            try:
                page = context.pages[0] if context.pages else context.new_page()
                page.goto("https://www.facebook.com/marketplace/", wait_until="domcontentloaded")
                input("Log in manually, complete any verification, then press Enter here (leave Chromium open): ")
                scraper._raise_if_blocked(page, "manual login")
                if not upstream_browser.is_logged_in(page) or not any(c["name"] == "c_user" and c.get("value") for c in context.cookies("https://www.facebook.com/")):
                    print("STOP: authentication not confirmed")
                    return 1
                print("Authenticated profile saved locally:", profile)
                return 0
            finally:
                context.close()
    if not args.live:
        return 0
    if args.authenticated and not profile.is_dir():
        print("STOP: run --login first")
        return 1

    started = time.monotonic()
    outcomes = []
    with sync_playwright() as playwright:
        launch_started = time.monotonic()
        browser = None
        if args.authenticated:
            context = playwright.chromium.launch_persistent_context(str(profile), channel="chromium", headless=not args.headed)
        else:
            browser = playwright.chromium.launch(channel="chromium", headless=not args.headed)
            context = browser.new_context()
        print("Browser startup seconds:", round(time.monotonic() - launch_started, 2))
        try:
            page = context.pages[0] if context.pages else context.new_page()
            if args.authenticated:
                if not upstream_browser.is_logged_in(page) or not any(c["name"] == "c_user" and c.get("value") for c in context.cookies("https://www.facebook.com/")):
                    print("STOP: authentication expired or unavailable; run --login")
                    return 1
                scraper._raise_if_blocked(page, "authenticated session")
                print("Authenticated session: PASS")
            batch_nodes = {}
            def collect_batch_response(request):
                parts = urlsplit(request.url)
                if parts.hostname != 'www.facebook.com' or request.resource_type not in ('xhr', 'fetch'):
                    return
                operation = parse_qs(request.post_data or '').get('fb_api_req_friendly_name', [''])[0]
                if not (('Marketplace' in operation and 'Search' in operation) or parts.path.rstrip('/') == '/ajax/route-definition'):
                    return
                try:
                    response = request.response()
                    if response and response.status == 200:
                        found = {}
                        for doc in scraper._json_docs_from_graphql(response.body().decode('utf-8-sig')):
                            scraper._collect_search_listing_nodes(doc, found)
                        if found:
                            batch_nodes.update(found)
                            print('Batch collector:', parts.path, operation, len(found), 'IDs')
                except Exception as exc:
                    print('Batch collector read error:', type(exc).__name__)
            page.on('requestfinished', collect_batch_response)
            for index, scope in enumerate(selected):
                if index:
                    time.sleep(2 if args.all_cities else 15)
                scope_started = time.monotonic()
                print("Scope:", scope["country"], scope["city"])
                try:
                    if (args.native_probe or args.all_cities) and index:
                        code = native_city_probe(page, scraper, scope, args.query, selected[index-1], batch=args.all_cities, extra_page=args.extra_page, authenticated=args.authenticated, batch_nodes=batch_nodes)
                    else:
                        code = acquire_scope(scope, args.query, scraper, page, initialize=(index == 0), authenticated=args.authenticated, sample_limit=args.sample_limit)
                except Exception as exc:
                    print("STOP: acquisition exception:", str(exc))
                    code = 1
                outcomes.append({"country": scope["country"], "exit_code": code, "elapsed_seconds": round(time.monotonic() - scope_started, 2)})
                # A delivery/access/UI failure may affect the entire shared origin.
                # Do not continue issuing requests after an ambiguous stop.
                if code != 0:
                    break
        finally:
            try:
                context.close()
            finally:
                if browser is not None:
                    browser.close()
    attempted = {item["country"] for item in outcomes}
    for scope in selected:
        if scope["country"] not in attempted:
            outcomes.append({"country": scope["country"], "status": "not_attempted"})
    print(json.dumps({"outcomes": outcomes, "elapsed_seconds": round(time.monotonic()-started, 2)}, indent=2))
    return 0 if all(item.get("exit_code") == 0 for item in outcomes) else 1


def acquire_scope(scope, query, scraper, page, initialize=True, authenticated=False, sample_limit=None):
    OUTPUT.mkdir(exist_ok=True)

    url = search_url(scope, query)
    destination = snapshot_directory(scope, query)

    started = time.monotonic()

    navigation_started = time.monotonic()
    response = page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=60000,
    )

    print("Navigation seconds:", round(time.monotonic() - navigation_started, 2))
    ui_started = time.monotonic()
    status = response.status if response else None
    print("HTTP status:", status)

    if status is None or status >= 400:
        print("STOP: unsuccessful delivery")
        return 1

    import re
    locations = []
    effective_radius = scraper.supported_radius_km(scope["requested_radius_km"])
    if initialize:
        try:
            prepare_public_search(page, scraper)
        except Exception as exc:
            print("STOP: public search unavailable:", str(exc))
            return 1

        if not matches_search(page.url, scope, query):
            print("STOP: final URL does not match requested newest-first search")
            return 1

        observer = lambda response: observe_route(response, locations)
        page.on("response", observer)
        try:
            if authenticated and page.get_by_role("button", name=re.compile(r"\b" + str(effective_radius) + r"\s*km\b", re.I)).is_visible():
                print("Saved radius validated; no change needed")
            else:
                effective_radius = apply_radius_last(page, scraper, scope["requested_radius_km"])
        except Exception as exc:
            print("STOP: radius selection failed:", str(exc))
            return 1
        finally:
            page.remove_listener("response", observer)
        print("Radius displayed:", effective_radius, "km")
        try:
            prepare_public_search(page, scraper)
        except Exception as exc:
            print("STOP: refreshed public search unavailable:", str(exc))
            return 1
        if not matches_search(page.url, scope, query, effective_radius, authenticated=authenticated):
            print("STOP: search changed after radius selection")
            print("Requested URL:", url)
            print("Final URL:", page.url)
            return 3
        if not page.get_by_role("button", name=scraper._LOCATION_BUTTON_RE).count():
            print("STOP: location control missing")
            return 1
        if not page.get_by_role("button", name=re.compile(r"\b" + str(effective_radius) + r"\s*km\b", re.I)).is_visible():
            print("STOP: radius no longer displayed")
            return 1


    else:
        scraper._raise_if_blocked(page, "public search")
        challenge = page.locator('iframe[src*="captcha" i], iframe[title*="captcha" i]')
        blocked = page.get_by_text(re.compile(r"^(Access denied|Verify you are human|Security check|Complete the CAPTCHA)$", re.I))
        if any(item.is_visible() for item in challenge.all() + blocked.all()):
            print("STOP: access challenge or denial")
            return 1
        if any(item.is_visible() for item in page.get_by_role("dialog").all()):
            print("STOP: unresolved overlay")
            return 1
        print("Session settings reused; radius and sorting not verified")

    # Route metadata may describe the default radius, not the refreshed feed.
    # Missing or stale optional evidence must not discard a successful delivery.
    unique_locations = list({json.dumps(item, sort_keys=True): item
                             for item in locations}.values())
    verified = bool(locations and matches_location(locations[-1], scope, effective_radius))
    print("Native search centre:", "verified" if verified else "unverified",
          unique_locations)
    print("UI preparation seconds:", round(time.monotonic() - ui_started, 2))
    extraction_started = time.monotonic()
    html = page.content()
    rows, errors = extract_snapshot(html, scraper)
    print("Extraction seconds:", round(time.monotonic() - extraction_started, 2))
    if not rows or errors:
        print("STOP: incomplete extraction; previous snapshot preserved")
        print("Listings:", len(rows), "Parser errors:", errors)
        return 2

    destination.mkdir(parents=True, exist_ok=True)
    (destination / "latest.html").write_text(html, encoding="utf-8")

    report = {
        "scope": scope,
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "collection_boundary": "initial_render_no_scroll",
        "ordering_verified": False,
        "requested_radius_km": scope["requested_radius_km"],
        "displayed_radius_km": effective_radius if initialize else None,
        "effective_radius_km": effective_radius if verified else None,
        "radius_evidence": ("native route and UI" if verified else "UI only; native route unverified") if initialize else "session reuse; radius unverified",
        "native_search_locations": unique_locations,
        "requested_url": url,
        "final_url": page.url,
        "http_status": status,
        "listing_count": len(rows),
        "sample_limit": sample_limit,
        "parser_errors": errors,
        "elapsed_seconds": round(
            time.monotonic() - started, 2
        ),
        "listings": rows[:sample_limit] if sample_limit is not None else rows,
    }

    (destination / "latest.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    print("Listings:", len(rows))
    print("Parser errors:", errors)
    print("Output:", destination)

    return 0 if rows and not errors else 2




if __name__ == "__main__":
    sys.exit(main())
