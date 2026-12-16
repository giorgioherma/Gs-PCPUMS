"""Shared OLX public HTML head adapter. No network or operational activation."""
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit,parse_qs,urlencode
import discovery_index as di
from acquisition_text import redact_title
from eu_sources import profile

MARKETS={"olx-pl":("www.olx.pl","PLN","oferta"),
         "olx-ro":("www.olx.ro","RON","oferta"),
         "olx-bg":("www.olx.bg","EUR","ad"),
         "olx-pt":("www.olx.pt","EUR","anuncio")}
CURRENCIES={"zł":"PLN","pln":"PLN","lei":"RON","ron":"RON","€":"EUR","eur":"EUR"}
NEGOTIABLE=r"(?:do negocjacji|pre[țţ]ul e negociabil|negociabil|по договаряне|negociável)"
TOKEN=r"(?:zł|PLN|lei|RON|€|EUR)"
AMOUNT=r"[0-9][0-9 .,]*"
PRICE=re.compile(rf"^(?:(?P<pre>{TOKEN})\s*(?P<a>{AMOUNT})|(?P<b>{AMOUNT})\s*(?P<post>{TOKEN}))(?:\s+{NEGOTIABLE})?$",re.I)

def route(source,category="components",newest=False):
    if source not in MARKETS or category not in ("components","desktops"):
        raise ValueError("Unsupported OLX scope")
    p=profile(source)
    if p["method_hold"]:
        raise ValueError("Restricted route")
    url=next(r["url"] for r in p["search_references"] if r["label"]==category)
    host,currency,kind=MARKETS[source]
    if urlsplit(url).hostname!=host:
        raise ValueError("Research route changed")
    if newest:
        # Candidate URL from A4; actual control value observed on all four heads.
        url+="?"+urlencode({"search[order]":"created_at:desc"})
    return dict(source_id=source,host=host,currency=currency,kind=kind,entry=url,
        scope=dict(source=host,query=url,category="misc-components" if category=="components" else ("mixed-computers" if source in {"olx-ro","olx-pt"} else "desktop"),
                   filters={},sort="requested created_at descending, unqualified" if newest else "native relevance order, unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                    proof="Live public l-card data-testid structure; chronology and repeat polling unqualified"))

def _url(value,r):
    if not isinstance(value,str):
        raise ValueError("Missing card href")
    u=urlsplit(urljoin(r["entry"],value))
    m=re.fullmatch(r"/d/"+r["kind"]+r"/[^/]+-ID([A-Za-z0-9]+)\.html",u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or not m:
        raise ValueError("Foreign or invalid listing URL")
    reason=parse_qs(u.query).get("search_reason",[])
    return urlunsplit((u.scheme,u.netloc,u.path,"","")),m[1],"search|promoted" in reason

def price(value,source):
    """Parse only one explicitly denominated amount in the observed price element."""
    value=" ".join(value.split())
    m=PRICE.fullmatch(value)
    if not m:return None
    currency=CURRENCIES[(m["pre"] or m["post"]).casefold()]
    if currency not in ({"RON","EUR"} if source=="olx-ro" else {MARKETS[source][1]}):
        return None
    amount=(m["a"] or m["b"]).strip()
    # Grouping is accepted only with complete three-digit groups. Comma is
    # decimal; dot is decimal for BG, or grouping for PT. Reject ambiguous forms.
    integer=r"(?:\d+|\d{1,3}(?: \d{3})+)"
    if source=="olx-pt":integer=r"(?:\d+|\d{1,3}(?:[.]\d{3})+|\d{1,3}(?: \d{3})+)"
    decimal=r"[.,]" if source=="olx-bg" else ","
    if not re.fullmatch(integer+rf"(?:{decimal}\d{{1,2}})?",amount):return None
    s=amount.replace(" ","")
    if source=="olx-pt":s=s.replace(".","")
    d=Decimal(s.replace(",","."))
    return (str(d),currency) if d>0 else None

def _field(node,field):
    vals=node.xpath('.//*[@data-testid=$field]',field=field)
    if len(vals)!=1:return None
    return vals[0]

def _text(node):
    if node is None:return ""
    return " ".join(" ".join(node.xpath('.//text()[not(ancestor::style) and not(ancestor::script)]')).split())

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    cards=dom.xpath('//*[@data-testid="l-card"]')
    rows={};conflicts=set();promoted=set();bad=0;duplicates=0;date_fields=0;price_fields=0
    selected_sort=[o.get("value") for o in dom.xpath('//select/option[@selected]') if o.get("value") in ("relevance:desc","created_at:desc")]
    for card in cards:
        try:
            title_node=_field(card,"ad-card-title")
            link=_field(card,"card-title-link")
            if link is None:raise ValueError("Missing unique title link")
            href=link.get("href")
            if not href:
                hrefs=link.xpath('.//a[@href]/@href')
                if len(hrefs)!=1:raise ValueError("Ambiguous title anchor")
                href=hrefs[0]
            url,ident,is_promoted=_url(href,r)
            title=redact_title(_text(title_node))
            if not title:raise ValueError("Empty card title")
            # Image and title links often duplicate an ID. Bind promotion only
            # to matching listing identity, not arbitrary seller/navigation links.
            for a in card.xpath('.//a[@href]'):
                try:_,other,p=_url(a.get("href"),r)
                except ValueError:continue
                if other==ident and p:is_promoted=True
            if is_promoted:promoted.add(ident)
            pn=_field(card,"ad-price")
            price_fields+=int(pn is not None)
            date_fields+=int(bool(_text(_field(card,"location-date"))))
            parsed=price(_text(pn),r["source_id"])
            material=dict(title=title,category_hint=r["scope"]["category"])
            if parsed:material.update(price=parsed[0],currency=parsed[1])
            row=dict(url=url,listing_id=ident,identity_proof="public OLX title link opaque path token",
                     retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material)
            if ident in conflicts:
                duplicates+=1
                continue
            if ident in rows:
                duplicates+=1
                old=rows[ident]["material"]
                if old["title"]!=title:
                    conflicts.add(ident);del rows[ident]
                elif old!=material:
                    # No chronology within the head: do not choose a conflicting price.
                    conflicts.add(ident)
                    old.pop("price",None);old.pop("currency",None)
                continue
            rows[ident]=row
        except (ValueError,TypeError,AttributeError,ArithmeticError):
            bad+=1
    result=list(rows.values())
    promotion_keys=[di.identity(row["url"],row["listing_id"],row["identity_proof"])["key"]
                    for row in result if row["listing_id"] in promoted]
    complete=bool(result and not bad and not conflicts and len(result)+duplicates==len(cards))
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,
                status="complete" if complete else "partial",proof=proof,observations=result,promoted_keys=promotion_keys),dict(
                card_rows=len(cards),parsed=len(result),duplicate_cards=duplicates,conflicting_ids=len(conflicts),
                rejected=bad,price_fields=price_fields,date_fields=date_fields,priced=sum("price" in row["material"] for row in result),
                promoted=len(promotion_keys),selected_sort=selected_sort,ordering_qualified=False)


def detail_page(body,r,row,stamp,proof):
    """Bound a detail price/title/description to the canonical native ID."""
    from lxml import html
    dom=html.fromstring(body)
    expected=di.identity(row["url"],row["listing_id"],row["identity_proof"])
    canonical=dom.xpath('//link[@rel="canonical"]/@href')
    if len(canonical)!=1:raise ValueError("Missing unique detail canonical")
    url,ident,_=_url(canonical[0],r)
    if ident!=row["listing_id"] or di.identity(url,ident,row["identity_proof"])["key"]!=expected["key"]:
        raise ValueError("Detail identity mismatch")
    if di.utc(stamp)<di.utc(row["retrieved_utc"]):raise ValueError("Detail predates card")
    title=redact_title(_text(_field(dom,"offer_title")))
    title_match=bool(title and title.casefold()==row["material"]["title"].casefold())
    ask=price(_text(_field(dom,"ad-price-container")),r["source_id"])
    prior=row["material"]
    confirmed=bool(title_match and ask and "price" in prior and
        Decimal(ask[0])==Decimal(prior["price"]) and ask[1]==prior.get("currency"))
    desc=redact_title(_text(_field(dom,"ad_description")))[:8000]
    return dict(listing_key=expected["key"],retrieved_utc=stamp,proof=proof,title_matches_summary=title_match,
        price_confirmed=confirmed,price_status="matches_summary" if confirmed else ("unknown" if not ask else "requires_reconciliation"),
        description=desc or None,requires_reconciliation=not confirmed,
        condition_verified=False,availability_verified=False)
