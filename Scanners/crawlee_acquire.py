
"""Local, bounded HTTP acquisition pilot for Crawlee 1.11.7."""

import argparse
import asyncio
import hashlib
import json
import time

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from crawlee import ConcurrencySettings
from crawlee.crawlers import HttpCrawler


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
REQUEST_DELAY = 15


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", help="Comma-separated source IDs")
    p.add_argument(
        "--config",
        type=Path,
        default=SCRIPT_DIR / "crawlee_sources.json",
    )
    args = p.parse_args()

    sources = json.loads(
        args.config.read_text(encoding="utf-8-sig")
    )["sources"]

    selected = (
        {s.strip() for s in args.source.split(",")}
        if args.source
        else None
    )

    known = {s["id"] for s in sources}

    if selected and selected - known:
        p.error("Unknown source: " + ", ".join(selected - known))

    groups = {}

    for source in sources:
        sid = source["id"]

        if not source.get("enabled", True):
            continue

        if selected and sid not in selected:
            continue

        if not sid.isascii() or not sid.replace(
            "-", ""
        ).replace("_", "").isalnum():
            p.error("Invalid source ID")

        if source.get("method", "http") != "http":
            p.error("Only HTTP is implemented in this pilot")

        for url in dict.fromkeys(source["urls"]):
            u = urlsplit(url)

            if (
                u.scheme != "https"
                or not u.hostname
                or u.username
                or u.password
            ):
                p.error("Expected public HTTPS URL")

            host = u.hostname.removeprefix("www.")
            groups.setdefault(host, {})[url] = sid

    if not groups:
        p.error("No enabled URLs selected")

    results = []
    first_request = True

    # Globally sequential acquisition.
    for host, routes in groups.items():

        for i, (url, sid) in enumerate(routes.items()):

            if not first_request:
                await asyncio.sleep(REQUEST_DELAY)

            first_request = False
            start = time.monotonic()

            rec = {
                "source": sid,
                "url": url,
                "status": "NOT_SAVED",
            }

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
                respect_robots_txt_file=False,
            )

            @crawler.failed_request_handler
            async def failed_handler(context, error):
                rec["error_type"] = type(error).__name__
                rec["error"] = str(error)

            @crawler.router.default_handler
            async def handler(context):
                body = context.parsed_content

                if not body:
                    raise ValueError("Empty response")

                key = hashlib.sha256(
                    url.encode()
                ).hexdigest()[:16]

                path = (
                    PROJECT_ROOT / "snapshots" / sid / (key + ".html")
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

            print(
                json.dumps(rec, ensure_ascii=False),
                flush=True,
            )

            # Stop processing this origin after a failure.
            if rec["status"] != "SAVED":
                for pending, pending_sid in list(
                    routes.items()
                )[i + 1:]:
                    results.append({
                        "source": pending_sid,
                        "url": pending,
                        "status": "SKIPPED_ORIGIN_FAILURE",
                    })

                break

    out = PROJECT_ROOT / "snapshots" / "latest-run.json"
    out.parent.mkdir(parents=True, exist_ok=True)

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
        f"Saved {saved}/{len(results)} responses; "
        f"report: {out}"
    )

    return int(
        any(r["status"] != "SAVED" for r in results)
    )


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
