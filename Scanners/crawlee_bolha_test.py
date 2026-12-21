import asyncio
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
from crawlee.crawlers import HttpCrawler

URL = "https://www.bolha.com/amd-graficne-kartice"

async def main():
    crawler = HttpCrawler(
        respect_robots_txt_file=False,
        max_request_retries=2,
        max_session_rotations=0,
        retry_on_blocked=True,
        max_requests_per_crawl=3,
    )

    @crawler.router.default_handler
    async def handler(context):
        body = context.parsed_content

        path = PROJECT_ROOT / "snapshots" / "bolha.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

        print(f"Saved: {path}")
        print(f"Bytes: {len(body)}")

    await crawler.run([URL])

if __name__ == "__main__":
    asyncio.run(main())