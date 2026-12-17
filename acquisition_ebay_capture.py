"""Read the five owner-evidenced eBay locales, without any network requests."""
import json
import re
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlsplit
from lxml import html
from acquisition_benelux import cls, text
from acquisition_hourly_readers import unwrap_saved_html, _listing
from acquisition_text import redact_title

# Keys match the owner captures, not inferred permissions to fetch these URLs.
ROUTES = {}
for country in ("de", "es", "fr", "it", "pl"):
    for category in ("components", "desktops"):
        ROUTES[f"{country}-{category}"] = (country, category, False)
    ROUTES[f"{country}-auctions"] = (country, "components", True)


def one(nodes):
    if len(nodes) != 1:
        raise ValueError("Ambiguous field")
    return nodes[0]


def identity(url, country):
    u = urlsplit(url or "")
    m = re.fullmatch(r"/itm/(\d{9,15})", u.path)
    if u.scheme != "https" or u.netloc != "www.ebay."+country or not m:
        raise ValueError("Foreign or invalid listing")
    return m[1]


def price(value, country):
    # Match exactly one native displayed monetary value, not shipping or ranges.
    s = " ".join(value.split())
    if country == "pl":
        m = re.fullmatch(r"(\d+(?: \d{3})*)(?:,(\d{2}))? zł", s)
    else:
        m = re.fullmatch(r"(?:EUR )?(\d+(?:[. ]\d{3})*)(?:,(\d{2}))?(?: EUR)?", s)
        if "EUR" not in s:
            return None
    if not m:
        return None
    return str(Decimal(m[1].replace(".", "").replace(" ", "") + "." + (m[2] or "00")))


def browse_index(dom):
    out = {}
    for script in dom.xpath("//script"):
        raw = script.text or ""
        for m in re.finditer(r'"browseListings"\s*:\s*\[', raw):
            try:
                items, _ = json.JSONDecoder().raw_decode(raw[m.end()-1:])
                for item in items:
                    ident = item["itemWatchDetails"]["listingId"]
                    details = [x for x in item.get("secondaryDetails", []) if
                               x.get("__typename") == "GridItemModuleAuctionInformationDetail"]
                    if len(details) == 1:
                        end = details[0]["endTime"]
                        if ident in out and out[ident] != end:
                            out[ident] = None
                        else:
                            out[ident] = end
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return out


def extract(body, route, at, captured_at=None):
    country, category, auctions = ROUTES[route]
    dom = html.fromstring(unwrap_saved_html(body))
    now = datetime.fromisoformat(at.replace("Z", "+00:00"))
    captured = datetime.fromisoformat(captured_at.replace("Z", "+00:00")) if captured_at else now
    age = (now-captured).total_seconds()
    end_times = browse_index(dom) if country != "pl" else {}
    cards = cls(dom, "s-card" if country == "pl" else "su-item-card")
    rows = {}
    rejected = auction_unknown = auction_outside = 0
    for card in cards:
        try:
            if country == "pl":
                title_node = one(cls(card, "s-card__title"))
                # Screen-reader suffix is not the title.
                title_spans = cls(title_node, "su-styled-text")
                title = text(title_spans[0]) if title_spans else text(title_node)
                links = [a for a in card.xpath(".//a[@href]") if "/itm/" in a.get("href")]
                ids = {identity(a.get("href"), country) for a in links}
                ident = one(list(ids))
                bid = bool(cls(card, "s-card__time") or re.search(r"\bOferty:\s*\d+",text(card)))
                end = None
                relative = None
                clocks = cls(card, "s-card__time-left")
                if len(clocks) == 1 and card.get("data-listingid") == ident:
                    clock = re.fullmatch(r"Pozostało: (\d+)([ms])",text(clocks[0]))
                    if clock and 0 <= age < 60:
                        factor = 60 if clock[2] == "m" else 1
                        lower = (int(clock[1])-1)*factor-age
                        upper = lower+2*factor
                        if lower > 0 and upper <= 3600:
                            relative = int(upper)
                amount = price(text(one(cls(card, "s-card__price"))),country)
            else:
                title_link = one(cls(card, "su-item-card__title"))
                ident = identity(title_link.get("href"), country)
                title = text(one(title_link.xpath(".//h3")))
                media = one(cls(card, "su-card-container__media"))
                ids = {identity(a.get("href"),country) for a in media.xpath(".//a[@href]") if "/itm/" in a.get("href")}
                if ids != {ident}:
                    raise ValueError("Card media mismatch")
                bid = bool(cls(card, "su-bid-countdown"))
                end = end_times.get(ident)
                amount = price(text(one(cls(card, "su-item-card__price"))),country)
            row = dict(url=f"https://www.ebay.{country}/itm/{ident}", listing_id=ident,
                       title=redact_title(title), price=amount, currency="PLN" if country=="pl" else "EUR",
                       offer_kind="auction" if bid else "purchase_mode_unknown")
            if auctions:
                if not bid or (not end and (country != "pl" or relative is None)):
                    auction_unknown += 1
                    continue
                remaining = (datetime.fromisoformat(end.replace("Z", "+00:00")) - now).total_seconds() if end else relative
                if not 0 < remaining <= 3600:
                    auction_outside += 1
                    continue
                row.update(auction_end_utc=end, auction_seconds_remaining=int(remaining))
            elif bid:
                # The normal newest route is not an ending-soon auction route.
                continue
            normalized = _listing(row)
            normalized.update(marketplace=country, category=category)
            if auctions:
                if end:
                    normalized.update(auction_end_utc=end, auction_seconds_remaining=int(remaining))
                else:
                    normalized.update(auction_seconds_remaining_upper=int(remaining))
            else:
                # Displayed prices are evidence, not proof of a fixed offer.
                normalized["displayed_price"] = normalized.pop("price")
                normalized["displayed_currency"] = normalized.pop("currency")
                normalized.update(price=None,currency=None)
            if ident in rows and rows[ident] != normalized:
                rows[ident] = None
            elif ident not in rows:
                rows[ident] = normalized
        except (ValueError, TypeError, AttributeError, ArithmeticError, KeyError):
            rejected += 1
    listings = [r for r in rows.values() if r is not None]
    return dict(listings=listings, stats=dict(cards=len(cards), parsed=len(listings),
                rejected=rejected, auction_time_unknown=auction_unknown,
                auction_outside_window=auction_outside))
