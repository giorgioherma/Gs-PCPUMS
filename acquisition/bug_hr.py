"""Conservative public topic-link extraction; no detail requests or price inference.

The observed URL pattern is verified by the earlier public category probe.
The live structural comparison identified board rows versus unrelated sidebar links.
The board selector passed prior live pilots; activity ordering remains unqualified.
"""
import re
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qs

import discovery_index as di
from acquisition_text import redact_title
from eu_sources import profile as research_profile


def config(profile):
    return dict(profile["ordering"], extraction_config_revision=di.digest(profile),
                adapter_version="bug-hr-board-rows-v3-contact-aware")


def scope(profile):
    return dict(source=profile["source"], query=profile["entry"],
                category=profile["category"], filters={}, sort="native activity; promotions/order unqualified")


def checked_url(profile, url):
    target, entry = urlsplit(url), urlsplit(profile["entry"])
    if (target.scheme != "https" or target.netloc != profile["host"] or
            target.username or target.password or target.fragment or
            target.path not in {"/robots.txt", entry.path}):
        raise ValueError("Request outside provider/category allowlist")
    query = parse_qs(target.query, keep_blank_values=True)
    if set(query) - {"sort", "page"} or any(len(v) != 1 for v in query.values()):
        raise ValueError("Unverified pagination query")
    if query.get("sort") != parse_qs(entry.query).get("sort") and target.path != "/robots.txt":
        raise ValueError("Pagination changed sort")
    if "page" in query and not re.fullmatch(r"\d+", query["page"][0]):
        raise ValueError("Invalid page token")
    return url


def clean(value):
    return redact_title(" ".join(value.split()))


def routes():
    p = research_profile("bug-hr")
    if p["method_hold"]:
        return []
    entries = {r["url"] for r in p["search_references"]}
    result=[]
    for category,entry in (
        ("misc-components","https://forum.bug.hr/forum/board/prodaja-komponente/141.aspx?sort=act"),
        ("desktop","https://forum.bug.hr/forum/board/prodaja-racunala/140.aspx?sort=act")):
        if entry not in entries:
            raise ValueError("Forum board absent from research profile")
        result.append(dict(source="bug-hr",host="forum.bug.hr",entry=entry,category=category,
                           ordering=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                               proof="Prior live board parser; activity ordering is not original creation"),
                           terminal_css=None,total_css=None))
    return result


def extract(response, profile, retrieved, evidence, cursor=None):
    """Extraction preserves every valid topic candidate, including non-offers.

    Forum titles do not bind a fixed ask, condition, country or configuration.
    Those fields remain unknown. Shared triage later determines offer status.
    """
    observations, rejected = [], 0
    # Positive board containment: sidebar/activity links share the topic URL pattern.
    board = response.css("#maincontent .f_tablica table")
    for anchor in board.css("tr td > a[href]"):
        url = urlsplit(urljoin(response.url, anchor.attrib["href"]))
        if url.hostname != profile["host"]:
            continue
        match = re.fullmatch(r"/forum/topic/.+/(\d+)\.aspx", url.path)
        if not match or url.query or url.fragment:
            continue  # reply/permalink navigation is not a topic title
        title = clean(" ".join(anchor.xpath(".//text()").getall()))
        if url.scheme != "https" or url.netloc != profile["host"] or not title:
            rejected += 1
            continue
        canonical = urlunsplit(("https", profile["host"], url.path, "", ""))
        observations.append(dict(url=canonical, listing_id=match[1],
            identity_proof="observed public topic URL", retrieved_utc=retrieved,
            observed_utc=None, evidence=evidence + "#" + match[1],
            material=dict(title=title, category_hint=profile["category"])))
    next_links = []
    invalid_next = False
    for anchor in response.css("a[href]"):
        label = " ".join(anchor.xpath(".//text()").getall()).strip().casefold()
        if "next" not in anchor.attrib.get("rel", "").split() and label not in {"sljedeća", "sljedeća »", "next", "next »"}:
            continue
        url = urljoin(response.url, anchor.attrib["href"])
        try:
            checked_url(profile, url)
        except ValueError:
            invalid_next = True
        else:
            if url not in next_links:
                next_links.append(url)
    next_url = next_links[0] if len(next_links) == 1 and not invalid_next else None
    terminal = bool(board and profile.get("terminal_css") and response.css(profile["terminal_css"]))
    gap = (not board or rejected > 0 or invalid_next or len(next_links) > 1 or
           (not next_url and not terminal) or (terminal and bool(next_url)) or
           (not observations and not terminal))
    # Displayed totals are context only. Never delete valid rows on mismatch.
    total = response.css(profile["total_css"]).get() if profile.get("total_css") else None
    keys = [di.identity(r["url"], r["listing_id"])["key"] for r in observations]
    return dict(scope=scope(profile), request_cursor=cursor, next_cursor=next_url,
        exhausted=terminal and not next_url, status="partial" if gap else "complete",
        proof=evidence, observations=observations,
        # Promotion flags are not yet qualified. Never invent anchors from them.
        promoted_keys=[], extraction=dict(topic_occurrences=len(observations),
            unique_identities=len(set(keys)), duplicates=len(keys)-len(set(keys)),
            rejected=rejected, board_present=bool(board), displayed_total=total, numeric_prices=0,
            ordering_qualified=profile["ordering"]["qualified"]))
