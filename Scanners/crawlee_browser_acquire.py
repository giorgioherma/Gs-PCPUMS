"""Bounded browser acquisition for Crawlee 1.11.7."""

import argparse
import asyncio
import hashlib
import json
import time

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from crawlee import ConcurrencySettings
from crawlee.crawlers import PlaywrightCrawler


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
REQUEST_DELAY = 15


async def main():
    p = argparse.ArgumentParser()

    p.add_argument(
        "--source",
        default="all",
        help="Comma-separated source IDs or 'all'",
    )

    p.add_argument(
        "--config",
        type=Path,
        default=SCRIPT_DIR / "crawlee_sources.json",
    )

    args = p.parse_args()

    sources = json.loads(
        args.config.read_text(encoding="utf-8-sig")
    )["sources"]

    configured_sources = {
        source["id"]
        for source in sources
        if source.get("enabled", True)
    }

    if args.source.strip().lower() == "all":
        selected = configured_sources
    else:
        selected = {
            s.strip()
            for s in args.source.split(",")
            if s.strip()
        }

    unknown = selected - configured_sources

    if unknown:
        p.error(
            "Unknown or disabled sources: "
            + ", ".join(sorted(unknown))
        )

    jobs = []

    for source in sources:
        sid = source["id"]

        if sid not in selected:
            continue

        if not source.get("enabled", True):
            continue

        for url in dict.fromkeys(source["urls"]):
            u = urlsplit(url)

            if (
                u.scheme != "https"
                or not u.hostname
                or u.username
                or u.password
            ):
                p.error("Expected public HTTPS URL")

            jobs.append((sid, url))

    if not jobs:
        p.error("No enabled URLs selected")

    results = []
    failed_hosts = set()

    print(f"\nSelected marketplaces: {len(selected)}")
    print(f"Acquisition jobs: {len(jobs)}")

    for index, (sid, url) in enumerate(jobs):
        host = urlsplit(url).hostname.removeprefix("www.")

        if index:
            await asyncio.sleep(REQUEST_DELAY)

        print(
            f"\n===== [{index + 1}/{len(jobs)}] "
            f"{sid.upper()} ====="
        )

        start = time.monotonic()

        rec = {
            "source": sid,
            "url": url,
            "method": "playwright",
            "status": "NOT_SAVED",
        }

        crawler = PlaywrightCrawler(
            browser_type="chromium",
            headless=False,
            concurrency_settings=ConcurrencySettings(
                min_concurrency=1,
                desired_concurrency=1,
                max_concurrency=1,
                max_tasks_per_minute=4,
            ),
            max_requests_per_crawl=1,
            max_request_retries=0,
            max_session_rotations=0,
            retry_on_blocked=True,
            navigation_timeout=timedelta(seconds=60),
            request_handler_timeout=timedelta(seconds=180),
            respect_robots_txt_file=False,
        )

        @crawler.failed_request_handler
        async def failed_handler(context, error):
            rec["error_type"] = type(error).__name__
            rec["error"] = str(error)

        @crawler.router.default_handler
        async def handler(context):
            page = context.page

            await page.wait_for_load_state(
                "domcontentloaded"
            )

            print(f"\nMarketplace: {sid}")
            print(f"Current URL: {page.url}")
            print(f"Page title: {await page.title()}")

            print(
                "\nInspect the browser window."
                "\nComplete ordinary cookie consent if required."
                "\nDo not proceed through access denials or CAPTCHA."
                "\nReturn here when the marketplace listings are visible."
            )

            choice = await asyncio.to_thread(
                input,
                "Listings visible? [y/N]: ",
            )

            if choice.strip().lower() != "y":
                rec["status"] = "MANUAL_REVIEW_REQUIRED"
                return

            await page.wait_for_load_state(
                "domcontentloaded"
            )

            body = (await page.content()).encode("utf-8")

            if not body:
                raise ValueError("Empty rendered response")

            key = hashlib.sha256(
                url.encode()
            ).hexdigest()[:16]

            path = (
                PROJECT_ROOT
                / "browser_snapshots"
                / sid
                / (key + ".html")
            )

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(body)
            tmp.replace(path)

            rec.update(
                status="SAVED",
                path=str(path.relative_to(PROJECT_ROOT)),
                bytes=len(body),
                sha256=hashlib.sha256(body).hexdigest(),
                final_url=page.url,
                title=await page.title(),
                manually_confirmed=True,
                content_validated=False,
            )

        try:
            await crawler.run([url])

        except Exception as exc:
            rec["error_type"] = type(exc).__name__
            rec["error"] = str(exc)

        rec["utc"] = datetime.now(
            timezone.utc
        ).isoformat()

        rec["elapsed_ms"] = round(
            (time.monotonic() - start) * 1000, 1
        )

        results.append(rec)

    out = PROJECT_ROOT / "browser_snapshots" / "latest-run.json"

    out.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    out.write_text(
        json.dumps(
            results,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    saved = sum(r["status"] == "SAVED" for r in results)

    print(
        f"\nSaved {saved}/{len(results)} rendered responses; "
        f"report: {out}"
    )

    return int(
        any(r["status"] != "SAVED" for r in results)
    )


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))