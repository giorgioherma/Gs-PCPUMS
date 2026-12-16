"""Offline-only Bolha current-category reader, ported from the isolated branch.

Exact card selectors were reviewed on the owner's AMD category capture in
staging/bolha-acquisition at a7bc0dbcad8f8560f9d3cc9488ec86cc2615a422.
No pagination, network, authorization or baseline runner is imported.
"""
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit

from lxml import html

from acquisition_benelux import cls, text
from acquisition_browser_heads import one
from acquisition_browser_remaining import row

ENTRY = "https://www.bolha.com/amd-graficne-kartice"


def asking_price(value):
    """Reuse the reviewed dedicated EUR price field; never use title digits."""
    value = " ".join(value.split())
    m = re.fullmatch(
        r"(?:(?:EUR|€)\s*)?((?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{2})?)\s*(?:EUR|€)?",
        value, re.I)
    if not m or not re.search(r"EUR|€", value, re.I):
        return None
    price = Decimal(m[1].replace(".", "").replace(",", ".")).quantize(Decimal("0.01"))
    return price if price > 0 else None


def extract(body):
    dom = html.fromstring(body)
    containers = [n for n in cls(dom, "listingsContainer")
                  for n in n.xpath('./ul[contains(concat(" ",normalize-space(@class)," ")," listings ")]')]
    cards = cls(containers[0], "listing") if len(containers) == 1 else []
    cards = [n for n in cards if n.tag == "li"]
    rows, conflicts = {}, set()
    rejected = duplicates = 0
    for card in cards:
        try:
            heading = one([n for n in cls(card, "title") if n.tag == "h3"])
            link = one([n for n in heading.xpath("./a[@href]") if "link" in n.get("class", "").split()])
            u = urlsplit(urljoin(ENTRY, link.get("href")))
            ident = re.search(r"-oglas-(\d+)/?$", u.path)
            if (u.scheme != "https" or u.netloc not in {"bolha.com", "www.bolha.com"}
                    or not ident or u.username or u.password):
                raise ValueError("Non-native listing URL")
            ident = ident[1]
            url = urlunsplit(("https", "www.bolha.com", u.path.rstrip("/"), "", ""))
            prices = [n for parent in cls(card, "price") for n in parent.xpath("./p")
                      if "amount" in n.get("class", "").split()]
            price = asking_price(text(prices[0])) if len(prices) == 1 else None
            record = row(url, ident, text(heading), "EUR", price,
                         "ask" if price is not None else "unknown")
            if ident in conflicts or ident in rows:
                duplicates += 1
                if ident in rows and record != rows[ident]:
                    del rows[ident]
                    conflicts.add(ident)
                continue
            rows[ident] = record
        except (ValueError, TypeError, AttributeError, ArithmeticError):
            rejected += 1
    return list(rows.values()), dict(cards=len(cards), parsed=len(rows), rejected=rejected,
        duplicates=duplicates, conflicts=len(conflicts),
        priced=sum(r["price"] is not None for r in rows.values()),
        container_present=len(containers) == 1, offline_only=True)
