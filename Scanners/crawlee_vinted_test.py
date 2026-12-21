# crawlee_vinted_test.py
"""Bounded Vinted acquisition pilot for Crawlee and Playwright."""

import asyncio
import json
import re
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from crawlee import ConcurrencySettings, Request
from crawlee.crawlers import PlaywrightCrawler


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = PROJECT_ROOT / "vinted_snapshots"
REQUEST_DELAY = 15

SOURCES = {
    "vinted_de_3581": (
        "https://www.vinted.de/catalog"
        "?catalog[]=3581&order=newest_first"
    ),
    "vinted_de_3582": (
        "https://www.vinted.de/catalog"
        "?catalog[]=3582&order=newest_first"
    ),
    "vinted_pl_3581": (
        "https://www.vinted.pl/catalog"
        "?catalog[]=3581&order=newest_first"
    ),
    "vinted_pl_3582": (
        "https://www.vinted.pl/catalog"
        "?catalog[]=3582&order=newest_first"
    ),
}

ITEM_PATTERN = re.compile(
    r"^product-item-id-(\d+)--overlay-link$"
)


def extract_listings(html, base_url):
    soup = BeautifulSoup(html, "lxml")
    listings = {}

    for link in soup.find_all(
        "a", attrs={"data-testid": ITEM_PATTERN}
    ):
        match = ITEM_PATTERN.match(link["data-testid"])
        listing_id = match.group(1)

        listings[listing_id] = {
            "id": listing_id,
            "url": urljoin(base_url, link.get("href", "")),
            "title": (
                link.get("title")
                or link.get("aria-label")
                or None
            ),
        }

    return list(listings.values())


async def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )
    run_dir = OUTPUT / run_id
    run_dir.mkdir()

    results = []
    last_finished = None

    crawler = PlaywrightCrawler(
            browser_type="chromium",
            headless=True,
            concurrency_settings=ConcurrencySettings(
                min_concurrency=1,
                desired_concurrency=1,
                max_concurrency=1,
                max_tasks_per_minute=4,
            ),
            max_requests_per_crawl=4,
            max_request_retries=0,
            max_session_rotations=0,
            retry_on_blocked=True,
            respect_robots_txt_file=False,
        )

    @crawler.pre_navigation_hook
    async def pace_requests(context):
        if last_finished is not None:
            remaining = REQUEST_DELAY - (
                time.monotonic() - last_finished
            )
            if remaining > 0:
                await asyncio.sleep(remaining)

        context.request.user_data["started"] = time.monotonic()

    @crawler.router.default_handler
    async def handler(context):
        nonlocal last_finished

        source = context.request.user_data["source"]
        page = context.page

        started = context.request.user_data.get(
            "started", time.monotonic()
        )

        status = (
            context.response.status
            if context.response is not None
            else None
        )

        try:
            if status == 200:
                try:
                    await page.locator(
                        'a[data-testid$="--overlay-link"]'
                    ).first.wait_for(
                        state="attached",
                        timeout=15000,
                    )
                except Exception:
                    pass

            html = await page.content()

            (run_dir / f"{source}.html").write_text(
                html, encoding="utf-8"
            )

            listings = extract_listings(html, page.url)

            title = (await page.title()).lower()
            body = (
                await page.locator("body").inner_text(
                    timeout=5000
                )
            ).lower()

            if listings:
                outcome = "PASS"
            else:
                outcome = "NO_LISTINGS"

            result = {
                "source": source,
                "requested_url": context.request.url,
                "final_url": page.url,
                "http_status": status,
                "outcome": outcome,
                "listing_count": len(listings),
                "html_bytes": len(html.encode("utf-8")),
                "elapsed_seconds": round(
                    time.monotonic() - started, 2
                ),
            }

            (run_dir / f"{source}.json").write_text(
                json.dumps(
                    {
                        **result,
                        "listings": listings,
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            results.append(result)
            print(json.dumps(result, indent=2))

        finally:
            last_finished = time.monotonic()

    @crawler.failed_request_handler
    async def failed_handler(context, error):
        nonlocal last_finished

        result = {
            "source": context.request.user_data["source"],
            "requested_url": context.request.url,
            "outcome": "FAILED",
            "listing_count": 0,
            "error": str(error),
        }

        results.append(result)
        print(json.dumps(result, indent=2))
        last_finished = time.monotonic()

    requests = [
        Request.from_url(
            url,
            user_data={"source": source},
        )
        for source, url in SOURCES.items()
    ]

    await crawler.run(requests)

    summary = {
        "run_id": run_id,
        "sources_requested": len(SOURCES),
        "sources_reported": len(results),
        "sources_passed": sum(
            r["outcome"] == "PASS" for r in results
        ),
        "total_listings": sum(
            r["listing_count"] for r in results
        ),
        "results": results,
    }

    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n========== VINTED SUMMARY ==========")
    print(json.dumps(summary, indent=2))
    print(f"\nSnapshots: {run_dir}")


if __name__ == "__main__":
    asyncio.run(main())