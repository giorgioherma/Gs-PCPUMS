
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


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--snapshot", type=Path, help="Replay saved HTML without network access")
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
            rows, errors = extract_snapshot(html, scraper)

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

            return 0 if rows and not errors else 2

        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
