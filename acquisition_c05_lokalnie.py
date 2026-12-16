"""Selective Allegro Lokalnie offer identity proof (no fetching or promotion).

The pinned card adapter is deliberately URL-only. A detail may provide a
native UUID candidate only if its canonical URL and unique h1 match the
selected card and an explicit visible Oferta label uniquely identifies it.
Keep this as a separate review receipt; no automatic identity migration.
"""
import re
from acquisition_benelux import text
from acquisition_text import redact_title
from acquisition_lokalnie import url_identity
import discovery_index as di

LABEL=re.compile(r"(?i)^Oferta\s*:\s*([0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})$")
def detail_identity(body,route,row,stamp,proof):
    from lxml import html,etree
    try:dom=html.fromstring(body)
    except (etree.ParserError,ValueError,TypeError) as e:raise ValueError("Invalid detail HTML") from e
    if row.get("listing_id") is not None:raise ValueError("Expected URL-only summary")
    if di.utc(stamp)<di.utc(row["retrieved_utc"]):raise ValueError("Detail predates card")
    expected=url_identity(row["url"],route)
    canonical=dom.xpath('//link[@rel="canonical"]/@href')
    try:canonical_match=len(canonical)==1 and url_identity(canonical[0],route)==expected
    except ValueError:canonical_match=False
    h1=[redact_title(text(n)) for n in dom.xpath("//h1[not(ancestor::*[@hidden])]")]
    title_match=len(h1)==1 and h1[0].casefold()==row["material"]["title"].casefold()
    # Do not extract arbitrary UUIDs from hydration, URLs, analytics or
    # scripts. Require the exact standalone labeled value, even if split
    # across inline elements; use the smallest matching DOM container.
    labels=[]
    for n in dom.xpath('//body//*[not(self::script or self::style or self::noscript or self::template) and not(ancestor::script or ancestor::style or ancestor::noscript or ancestor::template or ancestor::*[@hidden] or @hidden)]'):
        if n.tag in ("html","body"):continue
        if not isinstance(n.tag,str):continue
        m=LABEL.fullmatch(text(n))
        if not m:continue
        if any(isinstance(c.tag,str) and LABEL.fullmatch(text(c)) for c in n):continue
        # A labeled offer inside a link to a different offer is not current detail evidence.
        bad_link=False
        for a in n.xpath('ancestor::a[@href]|.//a[@href]'):
            try:u=url_identity(a.get("href"),route)
            except ValueError:continue
            if u!=expected:bad_link=True
        if not bad_link:labels.append(m[1].lower())
    unique_labels=set(labels)
    bound=canonical_match and title_match and len(labels)==1 and len(unique_labels)==1
    return dict(canonical_matches=canonical_match,title_matches_summary=title_match,
        explicit_label_count=len(labels),distinct_label_ids=len(unique_labels),
        detail_id_candidate=next(iter(unique_labels)) if bound else None,
        binding_verified=bound,proof=proof,retrieved_utc=stamp,
        prior_url_key=di.identity(expected)["key"],stable_over_time_verified=False,
        automatic_promotion=False)
