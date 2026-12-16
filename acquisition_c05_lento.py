"""Lento current-head cards, verified against C05 2026-12-16 structural receipts.

City subdomains are separate identities in the pinned shared engine. Return
one partial page per native source scope; never rewrite a listing's hostname
or assume a global Lento namespace. No network or operational activation.
"""
import re
from collections import defaultdict
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
import discovery_index as di
from acquisition_text import redact_title
from acquisition_benelux import cls,text
from eu_sources import profile

def route(category="components"):
    if category not in ("components","desktops"):raise ValueError("Unsupported Lento scope")
    p=profile("lento")
    if p["method_hold"]:raise ValueError("Restricted route")
    url=next(x["url"] for x in p["search_references"] if x["label"]==category)
    if urlsplit(url).netloc!="www.lento.pl":raise ValueError("Research route changed")
    return dict(source_id="lento",entry=url,host="www.lento.pl",
        scope=dict(source="www.lento.pl",query=url,category="misc-components" if category=="components" else "desktop",filters={},sort="native head; newest unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                    proof="Live public Lento title and price card markup; city namespace and chronology unqualified"))

def identity(value,r):
    if not isinstance(value,str):raise ValueError("Missing card href")
    u=urlsplit(urljoin(r["entry"],value))
    m=re.fullmatch(r"/[^/]+,(\d+)\.html",u.path)
    if u.scheme!="https" or not u.hostname or not re.fullmatch(r"[a-z0-9-]+\.lento\.pl",u.netloc) or not m:
        raise ValueError("Foreign or invalid listing URL")
    url=urlunsplit((u.scheme,u.netloc,u.path,u.query,""))
    return url,m[1]

def fixed_price(value):
    """Single positive native ask; not shipping, range, bid or exchange."""
    value=" ".join(value.split())
    m=re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:\s*,(\d{1,2}))?\s*zł",value,re.I)
    if not m:return None
    d=Decimal(m[1].replace(" ","")+("."+m[2] if m[2] else ""))
    return str(d) if d>0 else None

# Explicit demand/exchange markers are not offers to purchase. Do not
# classify ambiguous wording or condition; retain such leads unpriced.
NONOFFER=re.compile(r"^(?:kupię|kupie|poszukuję|poszukuje|zamienię|zamienie|wymienię|wymienie)(?:\s|[:!,-]|$)",re.I)

def extract_pages(body,r,stamp,proof):
    from lxml import html,etree
    try:dom=html.fromstring(body)
    except (etree.ParserError,ValueError,TypeError) as e:raise ValueError("Invalid Lento HTML") from e
    cards=[n for n in cls(dom,"tablelist-tr") if n.tag=="div"]
    if not cards:raise ValueError("Missing verified Lento card structure; do not infer empty category")
    rows={};conflicts=set();bad=duplicates=price_fields=nonoffer=0
    price_node_counts={};price_agreements=price_conflicts=0
    id_hosts=defaultdict(set)
    for card in cards:
        try:
            anchors=[a for a in cls(card,"title-list-item") if a.tag=="a"]
            if len(anchors)!=1:raise ValueError("Missing unique title anchor")
            a=anchors[0];url,ident=identity(a.get("href"),r)
            title=redact_title(text(a))
            if not title:raise ValueError("Empty card title")
            native=di.identity(url,ident,"public Lento title link numeric path token")
            key=native["key"]
            id_hosts[ident].add(native["source"])
            material=dict(title=title,category_hint=r["scope"]["category"])
            pn=[n for n in cls(card,"price-list-item") if n.tag=="span"]
            price_fields+=int(bool(pn))
            count=str(len(pn));price_node_counts[count]=price_node_counts.get(count,0)+1
            if NONOFFER.search(title):nonoffer+=1
            elif pn:
                amounts=[fixed_price(text(n)) for n in pn]
                numeric={Decimal(v) for v in amounts if v is not None}
                # A card may repeat the exact observed price class. Only
                # admit a positive amount when every rendition independently
                # parses and agrees. Do not select among conflicting values.
                if len(numeric)==1 and all(v is not None for v in amounts):
                    material.update(price=amounts[0],currency="PLN")
                    price_agreements+=int(len(pn)>1)
                elif len(pn)>1:
                    price_conflicts+=1
            if key in conflicts:duplicates+=1;continue
            if key in rows:
                duplicates+=1
                if rows[key]["material"]!=material or rows[key]["url"]!=url:
                    conflicts.add(key);del rows[key]
                continue
            rows[key]=dict(url=url,listing_id=ident,identity_proof="public Lento title link numeric path token",
                retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+di.digest(url),material=material)
        except (ValueError,TypeError,AttributeError,ArithmeticError):bad+=1
    # Keep ambiguous cross-host ID collisions visible as a count, not merged.
    # Pinned engine namespaces are individual hostnames.
    grouped=defaultdict(list)
    for row in rows.values():
        native=di.identity(row["url"],row["listing_id"],row["identity_proof"])
        grouped[native["source"]].append(row)
    pages=[dict(scope=dict(r["scope"],source=source),request_cursor=None,next_cursor=None,
        exhausted=False,status="partial",proof=proof,observations=group,promoted_keys=[])
        for source,group in grouped.items()]
    newest=[]
    for select in dom.xpath("//select"):
        for option in select.xpath("./option"):
            if text(option).casefold()=="od najnowszych":
                newest.append(dict(value=option.get("value"),explicit_selected=option.get("selected") is not None,
                    first_option=select.xpath("./option")[0] is option))
    return pages,dict(cards=len(cards),parsed=len(rows),rejected=bad,duplicate_cards=duplicates,
        conflicting_ids=len(conflicts),price_fields=price_fields,priced=sum("price" in row["material"] for row in rows.values()),
        explicit_nonoffer_titles=nonoffer,native_host_scopes=len(grouped),
        price_node_counts=price_node_counts,duplicate_price_agreements=price_agreements,duplicate_price_conflicts=price_conflicts,
        cross_host_id_collisions=sum(len(h)>1 for h in id_hosts.values()),
        newest_controls=newest,ordering_qualified=False,global_identity_qualified=False)
