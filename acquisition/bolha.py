"""Bolha native-row adapter. Real selectors and ordering remain unqualified.


Never search all page links as a fallback for a missing results container.
"""
import re
from decimal import Decimal
from urllib.parse import parse_qs, urljoin, urlsplit, urlunsplit

import discovery_index as di


def config(profile):
    return dict(profile["ordering"], extraction_config_revision=di.digest(profile),
                adapter_version="bolha-native-rows-v2")


def scope(profile):
    return dict(source="bolha", query=profile["entry"], category=profile["category"],
                filters={}, sort="native category; newest order unqualified")


def checked_url(profile, url):
    target, entry = urlsplit(url), urlsplit(profile["entry"])
    if (target.scheme != "https" or target.netloc != "www.bolha.com" or
            target.username or target.password or target.fragment or
            target.path not in {"/robots.txt", entry.path}):
        raise ValueError("Request outside provider/category allowlist")
    if target.path == "/robots.txt":
        if target.query:
            raise ValueError("Unexpected robots query")
        return url
    query = parse_qs(target.query, keep_blank_values=True)
    # Only parameters explicitly verified in native pagination may be enabled.
    if (set(query) - set(profile["pagination_query_keys"]) or
            any(len(values) != 1 or not values[0] for values in query.values())):
        raise ValueError("Unverified native pagination query")
    base = parse_qs(entry.query, keep_blank_values=True)
    if any(query.get(key) != value for key, value in base.items()):
        raise ValueError("Pagination changed entry filters/sort")
    return url


def ready(profile):
    """Fail before opening local state or making requests; no CLI bypass."""
    if profile.get("source") != "bolha" or profile.get("host") != "www.bolha.com":
        raise ValueError("Only the isolated Bolha profile is supported")
    checked_url(profile, profile["entry"])
    if not profile.get("live_enabled"):
        raise ValueError("Bolha runner is prepared only; live execution is disabled")
    if not isinstance(profile.get("access_review_proof"), str) or not profile["access_review_proof"].strip():
        raise ValueError("Documented permitted source-terms review required")
    if profile["ordering"]["qualified"]:
        raise ValueError("Bolha promotion/order support is not qualified for early-stop checkpoints")
    extraction = profile["extraction"]
    if not extraction.get("review_proof") or any(
            not extraction.get(key) for key in ("container_css", "row_css", "link_css", "title_css")):
        raise ValueError("Reviewed native result-row selectors are required")


def clean(value):
    """Reuse Bug.hr's contact-shape approach; preserve hardware model numbers."""
    value = " ".join(value.split())
    value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[redacted]", value)
    value = re.sub(
        r"(?i)(?<!\w)((?:tel(?:efon)?|mob(?:itel)?|kontakt|contact|phone|"
        r"whatsapp|viber|sms)\.?\s*[:=]?\s*)"
        r"(?:\+\s*)?\(?\d(?:[ ()./\-]*\d){6,14}\)?(?!\w)",
        r"\1[redacted]", value)
    value = re.sub(r"(?<![\w+])(?:\+|00)\s*\d(?:[ ()./\-]*\d){6,14}(?!\w)",
                   "[redacted]", value)
    value = re.sub(r"(?<![\w+])(?:\(0\d{1,2}\)|0\d{1,2})(?:[ ()./\-]*\d){6,8}(?!\w)",
                   "[redacted]", value)
    return re.sub(r"(?<!\w)\d{9,}(?!\w)", "[redacted]", value)


def asking_price(text):
    """An entire dedicated EUR field, never title digits or alternative amounts."""
    text = " ".join(text.replace("\xa0", " ").split())
    match = re.fullmatch(
        r"(?:(?:EUR|€)\s*)?((?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{2})?)\s*(?:EUR|€)?",
        text, re.IGNORECASE)
    if not match or not re.search(r"EUR|€", text, re.IGNORECASE):
        return None
    amount = Decimal(match[1].replace(".", "").replace(",", "."))
    return format(amount, ".2f")


def displayed_count(text):
    """Only unambiguous numeric result counts; never serialized HTML."""
    text = " ".join(text.split())
    match = re.fullmatch(r"(\d{1,3}(?:[. ]\d{3})+|\d+)(?:\s+(?:oglas|oglasa|oglasi|oglasov|rezultat|rezultata|rezultati|rezultatov))?", text, re.I)
    return int(re.sub(r"[. ]", "", match[1])) if match else None


def extract(response, profile, retrieved, evidence, cursor=None):
    selectors = profile["extraction"]
    container = response.css(selectors["container_css"])
    # Exactly one qualified container; multiple matches could include recommendations.
    rows = container.css(selectors["row_css"]) if len(container) == 1 else []
    observations, rejected, numeric_prices = [], 0, 0
    for row in rows:
        links = row.css(selectors["link_css"])
        titles = row.css(selectors["title_css"])
        if len(links) != 1 or len(titles) != 1:
            rejected += 1
            continue
        target = urlsplit(urljoin(response.url, links[0].attrib.get("href", "")))
        match = re.search(r"-oglas-(\d+)/?$", target.path)
        title = clean(" ".join(titles[0].xpath(".//text()").getall()))
        if (target.scheme != "https" or target.netloc not in {"bolha.com", "www.bolha.com"}
                or not match or not title or target.username or target.password):
            rejected += 1
            continue
        canonical = urlunsplit(("https", "www.bolha.com", target.path.rstrip("/"), "", ""))
        material = dict(title=title, category_hint=profile["category"])
        prices = row.css(selectors["price_css"]) if selectors.get("price_css") else []
        price = asking_price(" ".join(prices[0].xpath(".//text()").getall())) if len(prices) == 1 else None
        # Null summary fields never erase existing detailed evidence in discovery_index.
        material.update(price=price, currency="EUR" if price is not None else None)
        numeric_prices += price is not None
        observations.append(dict(url=canonical, listing_id=match[1],
            identity_proof="observed Bolha -oglas- URL suffix", retrieved_utc=retrieved,
            observed_utc=None, evidence=evidence + "#" + match[1], material=material))
    next_links, invalid_next = [], False
    for anchor in response.css(selectors["next_css"]) if selectors.get("next_css") else []:
        url = urljoin(response.url, anchor.attrib.get("href", ""))
        try:
            checked_url(profile, url)
        except ValueError:
            invalid_next = True
        else:
            if url not in next_links:
                next_links.append(url)
    next_url = next_links[0] if len(next_links) == 1 and not invalid_next else None
    terminal = bool(len(container) == 1 and selectors.get("terminal_css") and response.css(selectors["terminal_css"]))
    gap = (len(container) != 1 or rejected > 0 or invalid_next or len(next_links) > 1 or
           (not next_url and not terminal) or (terminal and bool(next_url)) or
           (not observations and not terminal))
    keys = [di.identity(r["url"], r["listing_id"])["key"] for r in observations]
    totals = response.css(selectors["total_css"]) if selectors.get("total_css") else []
    total = displayed_count(" ".join(totals[0].xpath(".//text()").getall())) if len(totals) == 1 else None
    return dict(scope=scope(profile), request_cursor=cursor, next_cursor=next_url,
        exhausted=terminal and not next_url, status="partial" if gap else "complete",
        proof=evidence, observations=observations, promoted_keys=[],
        extraction=dict(row_occurrences=len(rows), retained_occurrences=len(observations),
            unique_identities=len(set(keys)), duplicates=len(keys) - len(set(keys)),
            rejected=rejected, container_present=len(container) == 1, displayed_total=total,
            numeric_prices=numeric_prices, ordering_qualified=profile["ordering"]["qualified"]))
