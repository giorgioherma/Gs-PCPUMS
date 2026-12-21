#!/usr/bin/env python3
"""Collect eBay listing summaries, then fetch details only for local-screen picks.

Requires EBAY_CLIENT_ID and EBAY_CLIENT_SECRET in the process environment.
The initial run saves a small newest-listing baseline per route and establishes
per-route watermarks. Later runs collect listings whose itemStartDate falls
after that baseline boundary.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
API_ROOT = "https://api.ebay.com"
MARKETPLACES = (
    "EBAY_AT", "EBAY_BE", "EBAY_CH", "EBAY_DE", "EBAY_ES", "EBAY_FR",
    "EBAY_GB", "EBAY_IE", "EBAY_IT", "EBAY_NL", "EBAY_PL",
)

# These IDs are present in the supplied eBay DE/ES/FR/IT/PL category pages.
# eBay category trees are marketplace-specific; use --audit-categories before
# collection and review the emitted category_audit.json for all 11 markets.
CATEGORIES = {
    "desktops": {market: "171957" for market in MARKETPLACES},
    "components": {market: "175673" for market in MARKETPLACES},
}


def utc_now() -> datetime:
    value = datetime.now(timezone.utc)
    return value.replace(microsecond=(value.microsecond // 1000) * 1000)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


class EbayClient:
    def __init__(self, client_id: str, client_secret: str, pause: float) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.pause = pause
        self.token = ""
        self.token_expiry = 0.0

    def _request(self, url: str, headers: dict[str, str], data: bytes | None = None) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(5):
            request = urllib.request.Request(url, data=data, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=40) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if self.pause:
                    time.sleep(self.pause)
                return payload
            except urllib.error.HTTPError as error:
                body = error.read().decode("utf-8", errors="replace")
                last_error = RuntimeError(f"HTTP {error.code} for {url}: {body[:1200]}")
                if error.code not in (429, 500, 502, 503, 504):
                    break
                time.sleep(min(2 ** attempt, 30))
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
                last_error = error
                time.sleep(min(2 ** attempt, 30))
        raise RuntimeError(str(last_error or "eBay request failed"))

    def get_token(self) -> str:
        if self.token and time.time() < self.token_expiry - 60:
            return self.token
        basic = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode("ascii")).decode("ascii")
        headers = {
            "Authorization": f"Basic {basic}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        body = urllib.parse.urlencode({
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope",
        }).encode("ascii")
        result = self._request(f"{API_ROOT}/identity/v1/oauth2/token", headers, body)
        self.token = result["access_token"]
        self.token_expiry = time.time() + int(result.get("expires_in", 7200))
        return self.token

    def get(self, path: str, marketplace: str | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.get_token()}", "Accept": "application/json"}
        if marketplace:
            headers["X-EBAY-C-MARKETPLACE-ID"] = marketplace
        return self._request(f"{API_ROOT}{path}", headers)


def audit_categories(client: EbayClient, out_dir: Path) -> int:
    audit: dict[str, Any] = {"checkedAt": iso_utc(utc_now()), "markets": {}}
    failures = 0
    for market in MARKETPLACES:
        try:
            query = urllib.parse.urlencode({"marketplace_id": market})
            tree_ref = client.get(f"/commerce/taxonomy/v1/get_default_category_tree_id?{query}")
            tree_id = str(tree_ref["categoryTreeId"])
            tree = client.get(f"/commerce/taxonomy/v1/category_tree/{urllib.parse.quote(tree_id, safe='')}")
            nodes: dict[str, dict[str, Any]] = {}
            tree_nodes: dict[str, dict[str, Any]] = {}

            def walk(node: dict[str, Any], ancestors: list[str]) -> None:
                category = node.get("category", {})
                cid = str(category.get("categoryId", ""))
                name = category.get("categoryName", "")
                path = ancestors + ([name] if name else [])
                if cid:
                    tree_nodes[cid] = node
                    nodes[cid] = {
                        "categoryName": name,
                        "path": path,
                        "leafCategoryTreeNode": not bool(node.get("childCategoryTreeNodes")),
                    }
                for child in node.get("childCategoryTreeNodes", []) or []:
                    walk(child, path)

            def leaf_ids(node: dict[str, Any]) -> list[str]:
                children = node.get("childCategoryTreeNodes", []) or []
                if not children:
                    category_id = node.get("category", {}).get("categoryId")
                    return [str(category_id)] if category_id is not None else []
                result: list[str] = []
                for child in children:
                    result.extend(leaf_ids(child))
                return result

            walk(tree.get("rootCategoryNode", {}), [])
            ids = {kind: CATEGORIES[kind][market] for kind in CATEGORIES}
            market_result = {
                "categoryTreeId": tree_id,
                "candidates": {
                    kind: {
                        "categoryId": cid,
                        **nodes[cid],
                        "leafCategoryIds": leaf_ids(tree_nodes[cid]),
                        "leafCount": len(leaf_ids(tree_nodes[cid])),
                    } if cid in nodes else {"categoryId": cid, "found": False}
                    for kind, cid in ids.items()
                },
            }
            if any(not entry.get("path") for entry in market_result["candidates"].values()):
                failures += 1
            audit["markets"][market] = market_result
        except Exception as error:
            failures += 1
            audit["markets"][market] = {"error": str(error)}
    write_json(out_dir / "category_audit.json", audit)
    return failures


def fetch_page(client: EbayClient, market: str, category_id: str,
               start: datetime, end: datetime, offset: int, limit: int = 200) -> dict[str, Any]:
    date_filter = f"itemStartDate:[{iso_utc(start)}..{iso_utc(end)}]"
    params = urllib.parse.urlencode({
        "category_ids": category_id,
        "filter": date_filter,
        "sort": "newlyListed",
        "fieldgroups": "EXTENDED",
        "limit": str(limit),
        "offset": str(offset),
    })
    return client.get(f"/buy/browse/v1/item_summary/search?{params}", market)


def fetch_auction_page(client: EbayClient, market: str, leaf_category_id: str,
                       start: datetime, end: datetime, offset: int,
                       limit: int = 200) -> dict[str, Any]:
    # buyingOptions is supported only against leaf categories in Browse.
    filters = f"buyingOptions:{{AUCTION}},itemEndDate:[{iso_utc(start)}..{iso_utc(end)}]"
    params = urllib.parse.urlencode({
        "category_ids": leaf_category_id,
        "filter": filters,
        "sort": "endingSoonest",
        "fieldgroups": "EXTENDED",
        "limit": str(limit),
        "offset": str(offset),
    })
    return client.get(f"/buy/browse/v1/item_summary/search?{params}", market)


def fetch_auction_window(client: EbayClient, market: str, leaf_category_ids: list[str],
                         start: datetime, end: datetime,
                         limit_per_leaf: int = 200, all_pages: bool = False) -> tuple[list[dict[str, Any]], int]:
    summaries: dict[str, dict[str, Any]] = {}
    total = 0
    for leaf_id in leaf_category_ids:
        first = fetch_auction_page(client, market, leaf_id, start, end, 0, limit_per_leaf)
        leaf_total = int(first.get("total", 0))
        total += leaf_total
        if all_pages and leaf_total >= 10000:
            raise RuntimeError(f"Auction query cap reached for leaf category {leaf_id}; route checkpoint held")
        pages = [first]
        page_size = int(first.get("limit", limit_per_leaf))
        if all_pages:
            for offset in range(page_size, min(int(first.get("total", 0)), 10000), page_size):
                pages.append(fetch_auction_page(client, market, leaf_id, start, end, offset, page_size))
        for page in pages:
            for item in page.get("itemSummaries", []) or []:
                if item.get("itemId") and "AUCTION" in (item.get("buyingOptions") or []):
                    summaries.setdefault(str(item["itemId"]), item)
        # Sample mode takes each leaf's soonest-ending page. Incremental mode
        # retrieves all pages within Browse's documented result cap.
    return list(summaries.values()), total


def fetch_latest_page(client: EbayClient, market: str, category_id: str,
                      limit: int) -> dict[str, Any]:
    params = urllib.parse.urlencode({
        "category_ids": category_id,
        "sort": "newlyListed",
        "fieldgroups": "EXTENDED",
        "limit": str(limit),
        "offset": "0",
    })
    return client.get(f"/buy/browse/v1/item_summary/search?{params}", market)


def fetch_window_pages(client: EbayClient, market: str, category_id: str,
                       start: datetime, end: datetime) -> list[tuple[int, dict[str, Any], datetime, datetime]]:
    first = fetch_page(client, market, category_id, start, end, 0)
    total = int(first.get("total", 0))
    if total >= 10000:
        span = end - start
        if span <= timedelta(seconds=2):
            raise RuntimeError("Browse result cap remains exceeded in a tiny time slice; checkpoint held")
        midpoint = start + span / 2
        # Separate time slices stay below Browse's per-query 10,000-item cap.
        # Boundary duplicates are expected and later removed by item ID.
        return (
            fetch_window_pages(client, market, category_id, start, midpoint)
            + fetch_window_pages(client, market, category_id, midpoint, end)
        )

    pages = [(0, first, start, end)]
    limit = int(first.get("limit", 200))
    for offset in range(limit, total, limit):
        pages.append((offset, fetch_page(client, market, category_id, start, end, offset), start, end))
    return pages


def is_fixed_price(summary: dict[str, Any]) -> bool:
    options = summary.get("buyingOptions") or []
    # Browse returns fixed-price-capable listings by default, including some
    # auctions with Buy It Now. Exclude every result that still says AUCTION.
    return "FIXED_PRICE" in options and "AUCTION" not in options


def collect_sample(args: argparse.Namespace, client: EbayClient) -> int:
    out_dir = Path(args.out).resolve()
    run_end = utc_now()
    window_start = run_end - timedelta(minutes=args.sample_minutes)
    sample_dir = out_dir / "sample_runs" / run_end.strftime("%Y%m%dT%H%M%SZ")
    audit = json.loads((out_dir / "category_audit.json").read_text(encoding="utf-8"))
    auction_end = run_end + timedelta(minutes=args.auction_minutes)
    selected_categories = ({args.category: CATEGORIES[args.category]}
                           if args.category else CATEGORIES)
    scan: dict[str, Any] = {
        "schema": "ebay-sample-scan-v1",
        "recordedAtUtc": iso_utc(run_end),
        "fixedPriceWindow": {"startUtc": iso_utc(window_start), "endUtc": iso_utc(run_end)},
        "auctionEndingWindow": {"startUtc": iso_utc(run_end), "endUtc": iso_utc(auction_end)},
        "scope": {"marketplaces": list(MARKETPLACES), "categories": list(selected_categories),
                  "sampleLimitPerRoute": args.sample_limit,
                  "itemDetailsFetched": False,
                  "detailPolicy": "summary snapshot only; local resolution is out of this collector pass"},
        "routes": [],
        "errors": [],
    }
    errors = 0
    fixed_cap = (args.sample_limit + 1) // 2
    auction_cap = args.sample_limit - fixed_cap
    for market in MARKETPLACES:
        for kind, market_categories in selected_categories.items():
            category_id = market_categories[market]
            key = route_key(market, kind)
            try:
                api_limit = min(200, max(args.sample_limit, args.sample_limit * 4))
                page = fetch_page(client, market, category_id, window_start, run_end, 0, api_limit)
                saved_fixed: list[dict[str, Any]] = []
                for summary in page.get("itemSummaries", []) or []:
                    if len(saved_fixed) >= fixed_cap:
                        break
                    item_id = summary.get("itemId")
                    if not item_id or not is_fixed_price(summary):
                        continue
                    saved_fixed.append({
                        "recordedAtUtc": iso_utc(run_end),
                        "marketplaceId": market,
                        "searchMarketplaceId": market,
                        "listingMarketplaceId": summary.get("listingMarketplaceId"),
                        "itemLocation": summary.get("itemLocation"),
                        "categoryKind": kind,
                        "categoryId": category_id,
                        "itemType": "fixed_price",
                        "itemSummary": summary,
                    })

                leaf_ids = (audit.get("markets", {}).get(market, {}).get("candidates", {})
                            .get(kind, {}).get("leafCategoryIds", []))
                if not leaf_ids:
                    raise RuntimeError("category audit has no leafCategoryIds; rerun --audit-categories")
                auction_leaf_ids = [str(leaf_ids[0])] if leaf_ids else []
                if auction_cap and auction_leaf_ids:
                    auctions, auction_total = fetch_auction_window(
                        client, market, auction_leaf_ids,
                        run_end, auction_end, api_limit)
                else:
                    auctions, auction_total = [], 0
                saved_auctions = [{
                    "recordedAtUtc": iso_utc(run_end),
                    "marketplaceId": market,
                    "searchMarketplaceId": market,
                    "listingMarketplaceId": summary.get("listingMarketplaceId"),
                    "itemLocation": summary.get("itemLocation"),
                    "categoryKind": kind,
                    "categoryId": category_id,
                    "itemType": "auction_ending_within_window",
                    "itemSummary": summary,
                } for summary in auctions[:auction_cap]]
                scan["routes"].append({
                    "route": key,
                    "fixedPrice": {"returned": len(page.get("itemSummaries", []) or []),
                                   "totalInWindow": int(page.get("total", 0)),
                                   "saved": saved_fixed},
                    "auctions": {"sampleLeafCategoryId": auction_leaf_ids[0] if auction_leaf_ids else None,
                                 "totalAcrossSampleLeaf": auction_total,
                                 "uniqueReturned": len(auctions), "saved": saved_auctions},
                })
                print(f"SAMPLE {key}: fixed_saved={len(saved_fixed)} auctions_saved={len(saved_auctions)}")
            except Exception as error:
                errors += 1
                scan["errors"].append({
                    "recordedAtUtc": iso_utc(utc_now()),
                    "route": key,
                    "categoryId": category_id,
                    "windowStartUtc": iso_utc(window_start),
                    "windowEndUtc": iso_utc(run_end),
                    "error": str(error),
                })
                print(f"SAMPLE ERROR {key}: {error}", file=sys.stderr)
    write_json(sample_dir / "scan.json", scan)
    print(f"Sample output: {sample_dir}")
    return 1 if errors else 0


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"routes": {}, "seen": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def route_key(market: str, kind: str) -> str:
    return f"{market}:{kind}"


def collect(args: argparse.Namespace, client: EbayClient) -> int:
    out_dir = Path(args.out).resolve()
    state_path = Path(args.state).resolve()
    state = load_state(state_path)
    state.setdefault("routes", {})
    state.setdefault("seen", {})
    run_end = utc_now()
    route_errors = 0
    auction_end = run_end + timedelta(minutes=args.auction_minutes)
    audit = json.loads((out_dir / "category_audit.json").read_text(encoding="utf-8"))
    selected_categories = ({args.category: CATEGORIES[args.category]}
                           if args.category else CATEGORIES)
    scan: dict[str, Any] = {
        "schema": "ebay-collection-scan-v1",
        "recordedAtUtc": iso_utc(run_end),
        "auctionEndingWindow": {"startUtc": iso_utc(run_end), "endUtc": iso_utc(auction_end)},
        "scope": {"marketplaces": list(MARKETPLACES), "categories": list(selected_categories),
                  "itemDetailsFetched": False,
                  "detailPolicy": "probe only IDs selected by the local screening stage"},
        "routes": [],
        "errors": [],
    }

    for market in MARKETPLACES:
        for kind, market_categories in selected_categories.items():
            category_id = market_categories[market]
            key = route_key(market, kind)
            route_state = state["routes"].get(key)
            try:
                boundary = utc_now()
                route_seen = set(state["seen"].get(key, []))
                if route_state:
                    window_start = parse_iso(route_state["checkpointUtc"])
                    fixed_pages = fetch_window_pages(client, market, category_id, window_start, run_end)
                    fixed_total = sum(int(page.get("total", 0)) for offset, page, _, _ in fixed_pages if offset == 0)
                    fixed_summaries = [summary for _, page, _, _ in fixed_pages
                                       for summary in (page.get("itemSummaries", []) or [])
                                       if summary.get("itemId") and summary.get("itemId") not in route_seen
                                       and is_fixed_price(summary)]
                    fixed_type = "fixed_price_new_listing"
                else:
                    window_start = boundary
                    baseline = fetch_latest_page(client, market, category_id, args.baseline_count)
                    fixed_total = int(baseline.get("total", 0))
                    fixed_summaries = [summary for summary in (baseline.get("itemSummaries", []) or [])
                                       if summary.get("itemId") and is_fixed_price(summary)]
                    fixed_type = "fixed_price_baseline"

                fixed_records = [{
                    "recordedAtUtc": iso_utc(run_end),
                    "marketplaceId": market,
                    "searchMarketplaceId": market,
                    "listingMarketplaceId": summary.get("listingMarketplaceId"),
                    "itemLocation": summary.get("itemLocation"),
                    "categoryKind": kind,
                    "categoryId": category_id,
                    "itemType": fixed_type,
                    "queryWindowStartUtc": iso_utc(window_start),
                    "queryWindowEndUtc": iso_utc(run_end),
                    "itemSummary": summary,
                } for summary in fixed_summaries]
                route_seen.update(record["itemSummary"]["itemId"] for record in fixed_records)

                leaf_ids = (audit.get("markets", {}).get(market, {}).get("candidates", {})
                            .get(kind, {}).get("leafCategoryIds", []))
                if not leaf_ids:
                    raise RuntimeError("category audit has no leafCategoryIds; rerun --audit-categories")
                auction_summaries, auction_total = fetch_auction_window(
                    client, market, [str(value) for value in leaf_ids], run_end, auction_end,
                    200, all_pages=True)
                auction_records = [{
                    "recordedAtUtc": iso_utc(run_end),
                    "marketplaceId": market,
                    "searchMarketplaceId": market,
                    "listingMarketplaceId": summary.get("listingMarketplaceId"),
                    "itemLocation": summary.get("itemLocation"),
                    "categoryKind": kind,
                    "categoryId": category_id,
                    "itemType": "auction_ending_within_window",
                    "itemSummary": summary,
                } for summary in auction_summaries]

                scan["routes"].append({
                    "route": key,
                    "status": "collected" if route_state else "baseline_established",
                    "fixedPrice": {"totalInWindow": fixed_total, "items": fixed_records},
                    "auctions": {"totalAcrossLeafCategories": auction_total, "items": auction_records},
                })
                state["seen"][key] = sorted(route_seen)
                state["routes"][key] = {"checkpointUtc": iso_utc(run_end), "baseline": False}
                write_json(state_path, state)
                print(f"OK {key}: fixed={len(fixed_records)} auctions={len(auction_records)}")
            except Exception as error:
                route_errors += 1
                scan["errors"].append({
                    "recordedAtUtc": iso_utc(utc_now()),
                    "route": key,
                    "categoryId": category_id,
                    "windowStartUtc": iso_utc(parse_iso(route_state["checkpointUtc"]) if route_state else run_end),
                    "windowEndUtc": iso_utc(run_end),
                    "error": str(error),
                })
                print(f"ERROR {key}: {error}", file=sys.stderr)

    scan_path = out_dir / "scans" / f"{run_end.strftime('%Y%m%dT%H%M%SZ')}.json"
    write_json(scan_path, scan)
    print(f"Collection output: {scan_path}")
    return 1 if route_errors else 0


def probe_selected_details(args: argparse.Namespace, client: EbayClient) -> int:
    scan_path = Path(args.probe_details).resolve()
    candidate_path = Path(args.candidate_ids).resolve()
    scan = json.loads(scan_path.read_text(encoding="utf-8"))
    candidates_doc = json.loads(candidate_path.read_text(encoding="utf-8"))
    values = candidates_doc if isinstance(candidates_doc, list) else candidates_doc.get("candidateItemIds", [])
    candidate_ids = {str(value.get("itemId")) if isinstance(value, dict) else str(value)
                     for value in values}
    if not candidate_ids:
        print("No local-screen candidates; no detail calls made.")
        return 0
    records: dict[tuple[str, str], dict[str, Any]] = {}

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            summary = value.get("itemSummary")
            if isinstance(summary, dict) and summary.get("itemId"):
                key = (str(value.get("marketplaceId", "")), str(summary["itemId"]))
                records[key] = value
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(scan.get("routes", []))
    selected = [(key, record) for key, record in records.items() if key[1] in candidate_ids]
    fetched = 0
    errors = 0
    for (market, item_id), record in selected:
        if record.get("itemDetail"):
            continue
        try:
            encoded_id = urllib.parse.quote(item_id, safe="")
            record["itemDetail"] = client.get(f"/buy/browse/v1/item/{encoded_id}", market or None)
            record["detailFetchedAtUtc"] = iso_utc(utc_now())
            fetched += 1
        except Exception as error:
            record["itemDetailError"] = str(error)
            errors += 1
    scan["detailProbe"] = {"candidateCount": len(candidate_ids), "matchedRecords": len(selected),
                           "fetched": fetched, "errors": errors,
                           "recordedAtUtc": iso_utc(utc_now())}
    scan["scope"]["itemDetailsFetched"] = fetched > 0
    write_json(scan_path, scan)
    print(f"Detail probe: selected={len(selected)} fetched={fetched} errors={errors}; updated={scan_path}")
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=PROJECT_ROOT / "ebay_collection", help="JSON output directory")
    parser.add_argument("--state", default=PROJECT_ROOT / "ebay_collection" / "state.json", help="checkpoint and seen-ID JSON")
    parser.add_argument("--baseline-count", type=int, default=5,
                        help="newest existing listings to save as the initial baseline per route (1-200)")
    parser.add_argument("--category", choices=tuple(CATEGORIES),
                        help="restrict collection to one category (e.g. components)")
    parser.add_argument("--sample-minutes", type=int,
                        help="one-shot recent-listing sample window; does not read or change checkpoints")
    parser.add_argument("--sample-limit", type=int, default=5,
                        help="maximum recent sample listings per route (1-200)")
    parser.add_argument("--auction-minutes", type=int, default=60,
                        help="include auctions ending within this many minutes (default: 60)")
    parser.add_argument("--probe-details", metavar="SCAN_JSON",
                        help="fetch full details only for IDs in --candidate-ids and update this JSON")
    parser.add_argument("--candidate-ids", metavar="JSON",
                        help="local-screen output: a JSON list or {\"candidateItemIds\": [...]}")
    parser.add_argument("--pause", type=float, default=0.2, help="seconds between API calls")
    parser.add_argument("--audit-categories", action="store_true", help="write Taxonomy category-ID audit and exit")
    parser.add_argument("--confirm-category-audit", action="store_true",
                        help="confirm you reviewed category_audit.json before collection")
    args = parser.parse_args()
    if not 1 <= args.baseline_count <= 200:
        parser.error("--baseline-count must be from 1 to 200")
    if not 1 <= args.sample_limit <= 200:
        parser.error("--sample-limit must be from 1 to 200")
    if args.sample_minutes is not None and args.sample_minutes < 1:
        parser.error("--sample-minutes must be at least 1")
    if args.auction_minutes < 1:
        parser.error("--auction-minutes must be at least 1")
    if bool(args.probe_details) != bool(args.candidate_ids):
        parser.error("--probe-details and --candidate-ids must be supplied together")
    if args.probe_details and args.sample_minutes is not None:
        parser.error("detail probing is a separate pass; omit --sample-minutes")

    client_id = os.environ.get("EBAY_CLIENT_ID", "").strip()
    client_secret = os.environ.get("EBAY_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        parser.error("set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET in this shell; don't pass secrets as command-line arguments")
    client = EbayClient(client_id, client_secret, args.pause)
    if args.probe_details:
        return probe_selected_details(args, client)
    if args.audit_categories:
        failures = audit_categories(client, Path(args.out).resolve())
        print(f"Category audit saved; routes needing review: {failures}")
        return 1 if failures else 0
    audit_path = Path(args.out).resolve() / "category_audit.json"
    if not audit_path.exists():
        parser.error("run --audit-categories first; verify the category paths for all marketplaces")
    if not args.confirm_category_audit:
        parser.error("review category_audit.json, then rerun with --confirm-category-audit")
    if args.sample_minutes is not None:
        return collect_sample(args, client)
    return collect(args, client)


if __name__ == "__main__":
    raise SystemExit(main())
