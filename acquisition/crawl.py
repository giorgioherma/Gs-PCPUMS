"""Optional Scrapy acquisition tool; the production worker consumes only JSON.

Run with the already installed Scrapy environment. Never import from worker.
No Zyte client, service, API key, browser rendering or paid dependency.
"""
import argparse
import asyncio
import fcntl
import hashlib
import json
import math
from pathlib import Path
import time
import urllib.robotparser

import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.exceptions import IgnoreRequest

from acquisition import bolha as adapter
from acquisition.core import Journal, atomic, now, plan, retry_after
from hybrid_storage import DirectoryObjects, verify_manifest
from incremental_lookup import Lookup


class Pace:
    """One provider slot, durable minimum interval and Retry-After cooldown."""
    def __init__(self, crawler):
        self.crawler = crawler

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    async def process_request(self, request):
        spider = self.crawler.spider
        adapter.checked_url(spider.profile, request.url)
        if spider.journal.state.get("suspended"):
            raise IgnoreRequest("Provider suspended; review actual access failure")
        if url_path(request.url) != "/robots.txt":
            if spider.robots is None or not spider.robots.can_fetch(spider.user_agent, request.url):
                raise IgnoreRequest("Robots unavailable or path disallowed")
        state = spider.journal.state
        delay = max(state["not_before"], spider.provider_clock()) - time.time()
        if delay > 0:
            await asyncio.sleep(delay)
        state["not_before"] = time.time() + spider.interval
        spider.save_clock(state["not_before"])
        spider.journal.save()  # reserve the slot before issuing the request

    def process_response(self, request, response):
        spider = self.crawler.spider
        if url_path(request.url) == "/robots.txt" and response.status == 200:
            text = response.text
            if not any(line.strip().lower().startswith("user-agent:") for line in text.splitlines()):
                spider.suspend("Invalid robots representation")
                raise IgnoreRequest("Invalid robots representation")
            robot = urllib.robotparser.RobotFileParser()
            robot.parse(text.splitlines())
            rate = robot.request_rate(spider.user_agent)
            spider.robots = robot
            spider.interval = max(spider.interval, robot.crawl_delay(spider.user_agent) or 0,
                                  rate.seconds / rate.requests if rate and rate.requests else 0)
            spider.journal.state["not_before"] = max(spider.journal.state["not_before"], time.time() + spider.interval)
            spider.save_clock(spider.journal.state["not_before"])
            spider.journal.save()
        elif response.status in {401, 403, 407, 451} or (
                url_path(request.url) == "/robots.txt" and response.status not in {200, 408, 425, 429, 500, 502, 503, 504}):
            spider.suspend("HTTP access restriction or unavailable robots: " + str(response.status))
        if response.status in {408, 425, 429, 500, 502, 503, 504}:
            delay = max(spider.interval * 2 ** request.meta.get("retry_times", 0),
                        retry_after(response.headers.get(b"Retry-After", b"").decode("ascii", "replace"), time.time()))
            spider.journal.state["not_before"] = max(spider.journal.state["not_before"], time.time() + delay)
            spider.save_clock(spider.journal.state["not_before"])
            spider.journal.save()
        return response


def url_path(url):
    from urllib.parse import urlsplit
    return urlsplit(url).path


class CategorySpider(scrapy.Spider):
    name = "bolha_acquisition"
    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "USER_AGENT": "Gs-PCPUMS public category research/1.0",
        "CONCURRENT_REQUESTS": 1,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "DOWNLOAD_DELAY": 15,
        "RANDOMIZE_DOWNLOAD_DELAY": False,
        "AUTOTHROTTLE_ENABLED": False,
        "COOKIES_ENABLED": False,
        "REDIRECT_ENABLED": False,
        "METAREFRESH_ENABLED": False,
        "RETRY_TIMES": 2,
        "RETRY_HTTP_CODES": [408, 425, 429, 500, 502, 503, 504],
        "DOWNLOAD_TIMEOUT": 30,
        "DOWNLOAD_MAXSIZE": 8_000_000,
        "DOWNLOADER_MIDDLEWARES": {"acquisition.crawl.Pace": 560},
        "TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",
        "TELNETCONSOLE_ENABLED": False,
        "REMOTE_CONTROL_ENABLED": False,
    }

    def __init__(self, profile, journal, planner, output, max_pages, provider_state, interval=None, **kwargs):
        super().__init__(**kwargs)
        self.profile, self.journal, self.planner = profile, journal, planner
        self.output, self.max_pages = Path(output), max_pages
        self.provider_state = Path(provider_state)
        self.interval = max(15, profile["interval_seconds"], interval or 0)
        self.session_pages = 0
        self.robots = None
        self.user_agent = self.custom_settings["USER_AGENT"]

    def suspend(self, reason):
        self.journal.state["suspended"] = True
        self.journal.fail(reason)

    def provider_clock(self):
        if not self.provider_state.exists():
            return 0
        return json.loads(self.provider_state.read_text())["not_before"]

    def save_clock(self, value):
        atomic(self.provider_state, dict(not_before=value))

    def request(self):
        url = self.journal.state["pending"] or self.profile["entry"]
        adapter.checked_url(self.profile, url)
        return scrapy.Request(url, callback=self.parse, errback=self.failed,
                              cb_kwargs={"cursor": self.journal.state["pending"]})

    async def start(self):
        if not self.journal.state["terminal"] and not self.journal.state.get("suspended"):
            yield self.request()

    def parse(self, response, cursor):
        title = response.css("title::text").get("")
        if (any(word in title.casefold() for word in ("captcha", "access denied", "just a moment", "forbidden")) or
                response.css('script[src*="challenge-platform"], form[action*="captcha"]')):
            self.suspend("Challenge or denial representation; suspended")
            self.crawler.engine.close_spider(self, reason="access_denied")
            return
        # Do not keep whole pages/contact data. Save minimal native-row facts
        # and a response digest; source fixtures need a separate permitted capture.
        digest = hashlib.sha256(response.body).hexdigest()
        page = adapter.extract(response, self.profile, now(), "response sha256:" + digest, cursor)
        if self.journal.retry_partial():
            self.journal.replace_partial(page)
        else:
            self.journal.append(page)
        self.session_pages += 1
        result = self.planner(self.journal, now())
        atomic(self.output, result)
        if page["status"] != "complete":
            self.journal.fail("Partial pagination/extraction; good rows retained, cursor unchanged")
            return
        visited = [p["request_cursor"] or self.profile["entry"] for p in self.journal.state["pages"]]
        if page["next_cursor"] in visited:
            self.journal.fail("Native pagination cycle; continuation retained for reconciliation")
            return
        if result["batch"]["status"] == "complete" or page["exhausted"]:
            return
        if self.max_pages is not None and self.session_pages >= self.max_pages:
            self.journal.fail("Bounded pilot page budget reached; continuation preserved")
            return
        yield self.request()

    def failed(self, failure):
        # Failed robots is also a coverage failure, never an empty inventory.
        self.journal.fail("Request failed: " + failure.type.__name__)
        atomic(self.output, self.planner(self.journal, now()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path(__file__).with_name("bolha.json"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--objects", type=Path, required=True, help="Existing verified DirectoryObjects staging directory")
    parser.add_argument("--lookup", type=Path, required=True)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-pages", type=int, default=None, help="Optional session budget; baseline has no arbitrary page cap")
    parser.add_argument("--category", default="gpu", help="Category key from the Bolha profile")
    parser.add_argument("--execute", action="store_true", help="Explicit future live invocation; profile must also be reviewed/enabled")
    parser.add_argument("--interval", type=float, default=15)
    parser.add_argument("--overlap-pages", type=int, default=1)
    parser.add_argument("--provider-lock", type=Path, default=Path("/tmp/pcpums-bolha-acquisition.lock"))
    args = parser.parse_args()
    if ((args.max_pages is not None and args.max_pages < 1) or
            not math.isfinite(args.interval) or args.interval < 15 or args.overlap_pages < 1):
        parser.error("Require positive page budgets/overlap and interval >=15")
    profile = json.loads(args.profile.read_text())
    if not args.execute:
        parser.error("Preparation only: live collection requires explicit --execute and a reviewed profile")
    categories = {item["category"]: item["url"] for item in profile["categories"]}
    if args.category not in categories:
        parser.error("Unknown Bolha category: " + args.category)
    profile = dict(profile, category=args.category, entry=categories[args.category])
    try:
        adapter.ready(profile)
    except ValueError as exc:
        parser.error(str(exc))
    manifest = json.loads(args.manifest.read_text())
    verify_manifest(manifest)
    store = DirectoryObjects(args.objects)
    lookup = Lookup(args.lookup)
    lookup.refresh(manifest, store.get, lookup.revision())
    journal = Journal(args.journal, adapter.scope(profile), adapter.config(profile), manifest["revision"])
    planner = lambda journal, cutoff: plan(journal, manifest, store.get, lookup, cutoff, args.overlap_pages)
    args.provider_lock.parent.mkdir(parents=True, exist_ok=True)
    # Host-wide lock prevents two instances from collecting this provider.
    with args.provider_lock.open("a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        process = CrawlerProcess()
        process.crawl(CategorySpider, profile=profile, journal=journal, planner=planner,
                      output=args.output, max_pages=args.max_pages,
                      provider_state=str(args.provider_lock) + ".clock.json", interval=args.interval)
        process.start()
        atomic(args.output, planner(journal, now()))
    lookup.close()


if __name__ == "__main__":
    main()
