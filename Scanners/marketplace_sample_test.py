#!/usr/bin/env python3
"""One-shot market sample: one configured category route and at most two summaries.

Only enabled HTTP sources are requested. Disabled routes are reported as skipped.
The run never opens individual listing pages, retries requests, or advances scanner state.
Raw category pages and the JSON report are written locally under marketplace_sample_runs/.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from crawlee import ConcurrencySettings
from crawlee.crawlers import HttpCrawler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent
COMPONENT_TERMS = (
    "component", "komponent", "podzespol", "czesci", "parts", "pieces",
    "chasti", "komponente", "komponenty", "komponentu", "komponentai",
)
CHALLENGE_MARKERS = (
    b"verify you are human", b"complete the captcha", b"security check",
    b"access denied", b"automated requests are not allowed",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def choose_route(source: dict) -> tuple[str, str]:
    urls = list(dict.fromkeys(source.get("urls", [])))
    if not urls:
        raise ValueError("no configured route")

    def score(url: str) -> int:
        u = urlsplit(url)
        text = unquote((u.path + "?" + u.query).casefold())
        return sum(term in text for term in COMPONENT_TERMS) + int("8368" in text)

    scored = [(score(url), index, url) for index, url in enumerate(urls)]
    best = max(scored, key=lambda row: (row[0], -row[1]))
    return best[2], "components" if best[0] else "broad_computer"


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def save_report(output: Path, results: list[dict], started: str, limit: int) -> None:
    counts: dict[str, int] = {}
    for row in results:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    atomic_json(output / "results.json", {
        "schema": "pcpums-market-sample-v1",
        "started_utc": started,
        "completed_utc": utc_now(),
        "summary": {"sources": len(results), "statuses": counts, "max_listing_summaries_per_source": limit},
        "scope": {
            "category_policy": "prefer dedicated computer-components category; otherwise use the configured broad-computer route",
            "listing_detail_requests": 0,
            "retries": 0,
            "ordering_qualified": False,
        },
        "results": results,
    })


async def fetch_one(source_id: str, url: str) -> tuple[str, bytes | None, str | None]:
    capture: dict = {"body": None, "error": None}
    crawler = HttpCrawler(
        concurrency_settings=ConcurrencySettings(
            min_concurrency=1,
            desired_concurrency=1,
            max_concurrency=1,
            max_tasks_per_minute=4,
        ),
        max_request_retries=0,
        max_session_rotations=0,
        request_handler_timeout=timedelta(seconds=60),
        respect_robots_txt_file=True,
    )

    @crawler.failed_request_handler
    async def failed_handler(context, error):
        capture["error"] = f"{type(error).__name__}: {error}"[:500]

    @crawler.router.default_handler
    async def handler(context):
        body = context.parsed_content
        if isinstance(body, str):
            body = body.encode("utf-8")
        if not isinstance(body, bytes) or not body:
            raise ValueError("empty response body")
        capture["body"] = body

    try:
        await crawler.run([url])
    except Exception as exc:
        capture["error"] = f"{type(exc).__name__}: {exc}"[:500]

    body = capture["body"]
    if body is None:
        return "fetch_failed", None, capture["error"] or "no response captured"
    lowered = body.lower()
    if any(marker in lowered for marker in CHALLENGE_MARKERS):
        return "access_challenge", body, "challenge or access-denial marker in response"
    return "captured", body, None


async def run(args: argparse.Namespace) -> int:
    config_path = args.config.resolve()
    sources = json.loads(config_path.read_text(encoding="utf-8-sig"))["sources"]
    run_started = utc_now()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = args.out.resolve() if args.out else PROJECT_ROOT / "marketplace_sample_runs" / run_id
    pages = output / "pages"
    output.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(PROJECT_ROOT))
    try:
        import acquisition_hourly_readers as readers
    except Exception as exc:
        raise RuntimeError(f"existing offline readers could not load: {type(exc).__name__}: {exc}") from exc

    results: list[dict] = []
    last_request_by_host: dict[str, float] = {}
    blocked_hosts: set[str] = set()
    for source in sources:
        source_id = source["id"]
        base = {"source": source_id, "enabled": bool(source.get("enabled", True))}
        if not source.get("enabled", True):
            results.append({**base, "status": "skipped_disabled", "reason": source.get("note", "disabled in config")})
            continue
        if source.get("method", "http") != "http":
            results.append({**base, "status": "skipped_method", "reason": "sample runner supports configured HTTP routes only"})
            continue
        try:
            url, category = choose_route(source)
            parsed_url = urlsplit(url)
            if parsed_url.scheme != "https" or not parsed_url.hostname or parsed_url.username or parsed_url.password:
                raise ValueError("expected public HTTPS route")
        except Exception as exc:
            results.append({**base, "status": "route_invalid", "error": str(exc)})
            continue

        host = parsed_url.hostname.removeprefix("www.")
        row = {**base, "route": url, "category": category, "reader": readers.reader_status(source_id)}
        if host in blocked_hosts:
            results.append({**row, "status": "skipped_origin_after_access_failure"})
            continue
        if args.dry_run:
            results.append({**row, "status": "ready"})
            continue

        elapsed = time.monotonic() - last_request_by_host.get(host, 0)
        if host in last_request_by_host and elapsed < args.interval:
            await asyncio.sleep(args.interval - elapsed)
        status, body, error = await fetch_one(source_id, url)
        last_request_by_host[host] = time.monotonic()
        if body is None:
            row.update(status=status, error=error)
            results.append(row)
            if "403" in (error or "") or "401" in (error or "") or "429" in (error or ""):
                blocked_hosts.add(host)
            save_report(output, results, run_started, args.limit)
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
            continue

        raw_path = pages / f"{source_id}.html"
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(body)
        row.update(
            status=status,
            captured_utc=utc_now(),
            bytes=len(body),
            sha256=hashlib.sha256(body).hexdigest(),
            page_path=(str(raw_path.relative_to(PROJECT_ROOT))
                       if raw_path.is_relative_to(PROJECT_ROOT) else str(raw_path)),
        )
        if status == "access_challenge":
            row["error"] = error
            blocked_hosts.add(host)
        else:
            try:
                parsed = readers.read_saved(source_id, body, row["captured_utc"])
                listings = parsed.get("listings", [])
                row["parser_status"] = parsed.get("status")
                row["listing_count"] = len(listings)
                row["listings"] = listings[:args.limit]
                if not listings:
                    row["status"] = "captured_no_parsed_listings"
            except Exception as exc:
                row["parser_status"] = "parse_failed"
                row["parser_error"] = f"{type(exc).__name__}: {exc}"[:500]
                row["listings"] = []
        results.append(row)
        save_report(output, results, run_started, args.limit)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        if args.interval:
            await asyncio.sleep(args.interval)

    save_report(output, results, run_started, args.limit)
    print(f"Sample report: {output / 'results.json'}")
    print(f"Source pages: {pages}")
    return int(any(row["status"] in {"fetch_failed", "access_challenge", "route_invalid"} for row in results))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=SCRIPT_DIR / "crawlee_sources.json")
    parser.add_argument("--out", type=Path, help="local output directory; default creates a timestamped run")
    parser.add_argument("--limit", type=int, choices=(1, 2), default=2, help="maximum listing summaries retained per source")
    parser.add_argument("--interval", type=float, default=15, help="minimum seconds between requests to the same origin")
    parser.add_argument("--dry-run", action="store_true", help="show route selections without making requests")
    args = parser.parse_args()
    if args.interval < 0:
        parser.error("--interval cannot be negative")
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
