
import argparse
import importlib.metadata
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / "third-party" / "facebook-marketplace-scraper-main"
OUTPUT = ROOT / "facebook_snapshots"

sys.path.insert(0, str(UPSTREAM))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--city", default="110589025635590")
    parser.add_argument("--query", default="grafická karta")
    args = parser.parse_args()

    print("Python:", sys.version)
    print("Environment:", sys.executable)

    for package in ("crawlee", "playwright", "beautifulsoup4", "lxml"):
        try:
            print(package, importlib.metadata.version(package))
        except importlib.metadata.PackageNotFoundError:
            print(package, "NOT INSTALLED")

    try:
        from fb_scraper import scraper
        from playwright.sync_api import sync_playwright
        from bs4 import BeautifulSoup
    except Exception as exc:
        print("IMPORT FAILED:", repr(exc))
        return 1

    print("Upstream import: PASS")
    print("Source:", scraper.__file__)

    if not args.live:
        return 0

    OUTPUT.mkdir(exist_ok=True)

    params = urlencode({
        "query": args.query,
        "sortBy": "creation_time_descend",
        "exact": "false",
    })

    url = (
        f"https://www.facebook.com/marketplace/"
        f"{args.city}/search/?{params}"
    )

    started = time.monotonic()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)

        try:
            page = browser.new_page()
            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            status = response.status if response else None
            print("HTTP status:", status)

            if status is None or status >= 400:
                print("STOP: unsuccessful delivery")
                return 1

            print("Inspect the browser.")
            print("If login, CAPTCHA or access denial appears,")
            print("type STOP. Otherwise type OK when listings load.")

            if input("> ").strip().upper() != "OK":
                print("STOP: page not approved")
                return 1

            html = page.content()
            soup = BeautifulSoup(html, "html.parser")

            rows = []
            seen = set()
            errors = 0

            for anchor in soup.select(
                'a[href*="/marketplace/item/"]'
            ):
                try:
                    item = scraper.parse_tile(anchor)

                    if item is None:
                        continue

                    row = scraper.flatten_listing(item)
                    identity = str(
                        row.get("url") or anchor.get("href")
                    ).split("?")[0]

                    if identity in seen:
                        continue

                    seen.add(identity)
                    rows.append(row)

                except Exception as exc:
                    errors += 1
                    print("Parser error:", repr(exc))

            (OUTPUT / "latest.html").write_text(
                html, encoding="utf-8"
            )

            report = {
                "requested_url": url,
                "final_url": page.url,
                "http_status": status,
                "listing_count": len(rows),
                "parser_errors": errors,
                "elapsed_seconds": round(
                    time.monotonic() - started, 2
                ),
                "listings": rows,
            }

            (OUTPUT / "latest.json").write_text(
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
            print("Output:", OUTPUT)

            return 0 if rows else 2

        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
