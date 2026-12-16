"""Aggregate source-identity evidence from an already fetched local head.

No requests, identifiers in output, native-ID promotion or state migration.
Only cards bound to the existing parser's accepted listing URLs are inspected.
"""
from collections import Counter, defaultdict
from itertools import combinations
import re
from urllib.parse import urlsplit, urljoin, urlunsplit

import discovery_index as di

SOURCES = ("ss-com", "allegro-lokalnie", "sweclockers")
ATTRS = ("id", "data-id", "data-listing-id", "data-offer-id",
         "data-ad-id", "data-classified-id", "data-item-id", "data")
SS_PREFIXES = ("tr", "tr_", "msg", "msg_", "a", "a_", "m", "m_", "ch", "ch_", "check", "check_", "c", "c_", "td", "td_")


def shape(value):
    if re.fullmatch(r"[0-9]+", value):
        return "numeric"
    if re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value):
        return "uuid"
    m = re.fullmatch(r"([a-zA-Z_-]+)[0-9]+(?:\[\])?", value)
    if m:
        return "prefix_numeric:" + m[1] if m[1] in SS_PREFIXES else "prefix_numeric"
    if re.fullmatch(r"[a-zA-Z0-9_-]+", value):
        return "opaque"
    return "other"


def numeric(value):
    m = re.fullmatch(r"(?:[a-zA-Z_-]+)?([0-9]+)(?:\[\])?", value)
    return m[1] if m else None


def inspect(plan, parsed, body):
    from lxml import html
    from acquisition_c08_ss import native as ss_native, cls as ss_cls
    from acquisition_lokalnie import url_identity
    from acquisition_c07_common import native as swe_native
    from acquisition_benelux import cls
    source = plan["source"]
    if source not in SOURCES or parsed["source"] != source:
        raise ValueError("Unsupported identity evidence source")
    route = plan["route"]
    rows = [r for page in parsed["pages"] for r in page["observations"]]
    accepted = {r["url"] for r in rows}
    dom = html.fromstring(body)
    if source == "ss-com":
        cards = dom.xpath('//tr[td[' + ss_cls("msg2") + ']//a[' + ss_cls("am") + ' and @href]]')
        anchors = lambda node: node.xpath('./td[' + ss_cls("msg2") + ']//a[' + ss_cls("am") + ' and @href]')
        normalize = lambda href: ss_native(href, route)
    elif source == "allegro-lokalnie":
        cards = cls(dom, "mlc-itembox__container")
        anchors = lambda node: [a for a in cls(node, "mlc-itembox") if a.tag == "a"]
        normalize = lambda href: url_identity(href, route)
    else:
        cards = dom.xpath('//table[contains(concat(" ",normalize-space(@class)," ")," classifieds ")]/tbody/tr[contains(concat(" ",normalize-space(@class)," ")," row ")]')
        anchors = lambda node: node.xpath('./td[contains(concat(" ",normalize-space(@class)," ")," classifieds-body ")]/h2/a[@href]')
        normalize = lambda href: swe_native(href, route, r"/marknad/[0-9][^/]*/?", stable=False)[0]
    counts, matches = Counter(), Counter()
    values, url_values = defaultdict(set), defaultdict(lambda: defaultdict(set))
    matched = set()
    matched_cards = 0
    for node in cards:
        links = anchors(node)
        if len(links) != 1:
            continue
        a = links[0]
        try:
            url = normalize(a.get("href"))
        except (ValueError, TypeError, AttributeError):
            continue
        if url not in accepted:
            continue
        matched.add(url)
        matched_cards += 1
        fields = {}
        for label, element in (("card", node), ("anchor", a)):
            for attr in ATTRS:
                value = element.get(attr)
                if value:
                    fields[label + "." + attr] = value
        if source == "ss-com":
            selection = node.xpath('.//input[@type="checkbox"]')
            if len(selection) == 1:
                for attr in ("id", "name", "value"):
                    value = selection[0].get(attr)
                    if value:
                        fields["selection." + attr] = value
        if source == "sweclockers":
            token = re.fullmatch(r"/marknad/([0-9]+)-[^/]+/?", urlsplit(url).path)
            if token:
                fields["url.numeric_prefix"] = token[1]
                for label in ("classifieds-click", "comments-bubble"):
                    others = [x for x in cls(node, label) if x.tag == "a"]
                    for other in others:
                        target = urlsplit(urljoin(url, other.get("href", "")))
                        t = re.fullmatch(r"/marknad/([0-9]+)-[^/]+/?", target.path)
                        if target.scheme == "https" and target.netloc == route["host"] and t and t[1] == token[1]:
                            matches[label + " agrees with URL prefix"] += 1
                            break
        for key, value in fields.items():
            counts[key + ":" + shape(value)] += 1
            values[key].add(value)
            url_values[key][url].add(value)
        for k, j in combinations(sorted(fields), 2):
            x, y = numeric(fields[k]), numeric(fields[j])
            if x is not None and x == y:
                matches[k + " and " + j + " numeric agreement"] += 1
            elif shape(fields[k]) == "uuid" and fields[k] == fields[j]:
                matches[k + " and " + j + " UUID agreement"] += 1
    return dict(schema="local-source-identity-evidence-v1", source=source,
                parsed_count=len(rows), matched_card_count=matched_cards,
                matched_url_count=len(matched),
                native_id_count=sum(di.identity(r["url"], r.get("listing_id"), r.get("identity_proof"))["listing_id"] is not None for r in rows),
                attribute_shapes=dict(counts),
                attribute_distinct_counts={k:len(v) for k,v in values.items()},
                attribute_url_coverage={k:len(v) for k,v in url_values.items()},
                attribute_conflicting_url_counts={k:sum(len(v)>1 for v in group.values()) for k,group in url_values.items()},
                binding_counts=dict(matches), identity_qualified=False)
