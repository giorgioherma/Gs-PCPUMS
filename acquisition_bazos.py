"""Bazos current-head adapter, ported from the verified private category parser.
No network calls or historical traversal; the caller provides current page bytes.
"""
import html.parser, re, urllib.parse, xml.etree.ElementTree as ET
from decimal import Decimal
from datetime import timezone
from email.utils import parsedate_to_datetime
import discovery_index as di
from eu_sources import profile
from acquisition_text import redact_title

CATEGORIES = {"gpu":"graficka", "cpu":"procesor", "ram":"pamet", "desktop":"pc",
              "motherboard":"motherboard","storage":"hdd","cooling":"chladic","case_psu":"case"}
CURRENCY = {"cz":"CZK","sk":"EUR"}
def clean(s): return " ".join(s.split())
def redact(s): return redact_title(s)

def native_price(text, cc, *, require_currency=False):
    """Fixed positive amount only. Currency suffix, if present, must match market."""
    text=clean(text)
    suffix=r"(?:Kč|CZK)" if cc=="cz" else r"(?:€|EUR)"
    m=re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:[,.](\d{1,2}))?"+(r"\s*"+suffix if require_currency else r"(?:\s*"+suffix+r")?"),text,re.I|re.ASCII)
    if not m:
        return None
    value=m[1].replace(" ","")+("."+m[2] if m[2] else "")
    return value if Decimal(value)>0 else None

_NONFIXED=re.compile(r"(?i)^(?:dohodou|dohoda|v textu|v texte|nabídněte|nabidnete|ponúknite|ponuknite|nerozhoduje|zdarma|zadarmo|bez ceny|cena dohodou|cena v textu|cena v texte)$")

def split_feed_title(raw, cc):
    """Native RSS 'title: price' format. Do not treat arbitrary title digits as a price."""
    raw=clean(raw)
    title,sep,tail=raw.rpartition(":")
    if sep and title.strip():
        price=native_price(tail,cc)
        if price is not None:
            return redact(title.strip()),price,"fixed"
        if _NONFIXED.fullmatch(tail.strip()) or not tail.strip() or re.fullmatch(r"0+(?:[,.]0+)?",tail.strip()):
            return redact(title.strip()),None,"nonfixed"
    return redact(raw),None,"unresolved"

class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[];self.cards=[];self.links=[];self.words=[]
        self.card=None;self.anchor=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);classes=set(a.get("class","").split())
        if tag=="div" and "inzeraty" in classes and self.card is None:
            self.card={"href":None,"title":[],"price":[],"title_rank":0,"title_conflict":False}
        if tag=="a":
            self.anchor={"href":a.get("href",""),"text":[],"title_rank":0}
            if self.card is not None and any("inzeratynadpis" in cl or t=="h2" for t,cl in self.stack):
                href=a.get("href","")
                if re.search(r"/inzerat/\d+/[^/]+",href):
                    self.anchor["title_rank"]=2 if any(t=="h2" for t,_ in self.stack) else 1
        if tag not in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.stack.append((tag,classes))
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if self.stack and self.stack[-1][0]==tag:self.handle_endtag(tag)
    def handle_data(self,data):
        if self.stack and self.stack[-1][0] in {"script","style"}:return
        self.words.append(data)
        if self.anchor is not None:self.anchor["text"].append(data)
        if self.card is not None:
            if any("inzeratycena" in cl for _,cl in self.stack):self.card["price"].append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.anchor is not None:
            title=clean(" ".join(self.anchor["text"]))
            self.links.append((self.anchor["href"],title))
            rank=self.anchor["title_rank"]
            if self.card is not None and rank and title:
                if rank>self.card["title_rank"]:
                    self.card.update(href=self.anchor["href"],title=[title],title_rank=rank,title_conflict=False)
                elif rank==self.card["title_rank"] and (self.card["href"]!=self.anchor["href"] or self.card["title"]!=[title]):
                    self.card["title_conflict"]=True
            self.anchor=None
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                removed=self.stack[i:];del self.stack[i:]
                if self.card is not None and any("inzeraty" in cl for _,cl in removed):
                    self.cards.append(self.card);self.card=None
                break
def parse(body,url,cc,cat,stamp,ref):
    p=Page();p.feed(body);p.close()
    host=urllib.parse.urlsplit(url).hostname
    rows=[];bad=0;unpriced=0
    for card in p.cards:
        link=urllib.parse.urljoin(url,card["href"] or "")
        u=urllib.parse.urlsplit(link)
        m=re.fullmatch(r"/inzerat/(\d+)/[^/]+",u.path)
        title=redact(clean(" ".join(card["title"])))
        if not m or u.hostname!=host or u.query or not title or card["title_conflict"]:
            bad+=1;continue
        material={"title":title,"category_hint":cat,"currency":CURRENCY[cc]}
        price=clean(" ".join(card["price"]))
        amount=native_price(price,cc,require_currency=True)
        if amount is not None:
            material["price"]=amount
        else: unpriced+=1
        rows.append({"url":link,"listing_id":m.group(1),"identity_proof":"native category item URL",
                     "retrieved_utc":stamp,"observed_utc":None,"evidence":ref+"#"+m.group(1),"material":material})
    txt=clean(" ".join(p.words))
    rng=re.search(r"Zobrazen(?:o|ých|é|e)?\s+([\d ]+)\s*[-–]\s*([\d ]+)\s+inzerát[ůov]+\s+z\s+([\d ]+)",txt,re.I)
    displayed=[int(x.replace(" ","")) for x in rng.groups()] if rng else None
    next_links={urllib.parse.urljoin(url,h) for h,t in p.links if t.casefold() in {"další","ďalšia","ďalšie","ďalší","ďalej"}}
    next_url=next(iter(next_links)) if len(next_links)==1 else None
    if next_url:
        u=urllib.parse.urlsplit(next_url)
        if u.scheme!="https" or u.hostname!=host or u.query or not re.fullmatch(r"/"+CATEGORIES[cat]+r"/\d+/?",u.path):
            next_url=None; next_links.add("invalid-next-link")
    return rows,{"cards":len(p.cards),"parsed":len(rows),"unparsed":bad,"unpriced":unpriced,
                 "displayed_range":displayed,"next":next_url,"next_links":len(next_links)}

FEED_CATEGORIES={"gpu":4,"cpu":13,"ram":11,"desktop":12,"motherboard":19,
                 "storage":5,"cooling":27,"case_psu":16}

def routes(source, category):
    if source not in ("bazos-cz","bazos-sk") or category not in CATEGORIES:
        raise ValueError("Unsupported Bazos scope")
    cc=source[-2:]
    url="https://pc.bazos."+cc+"/"+CATEGORIES[category]+"/"
    p=profile(source)
    if p["method_hold"] or url not in {x["url"] for x in p["search_references"]}:
        raise ValueError("Missing or restricted research route")
    feed="https://www.bazos."+cc+"/rss.php?cat="+str(FEED_CATEGORIES[category])+"&rub=pc"
    return dict(source=source,category=category,head=url,feed=feed,
                scope=dict(source=source,category=category,query=url,filters={"country":cc.upper()},
                           sort="native category order; promotion possible"),
                feed_scope=dict(source=source,category=category,query=feed,filters={"country":cc.upper()},
                                sort="native RSS event date"),
                feed_config=dict(mode="newest_overlap",start_from_head=True,windowed_feed=True,qualified=False,
                                 proof="Native new-ad feed; original publication semantics unresolved"),
                config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                            proof="Native HTML and RSS structural evidence; creation and TOP semantics unresolved"))

def head_page(body, route, stamp, proof):
    rows, shape=parse(body,route["head"],route["source"][-2:],route["category"],stamp,proof)
    ids=[r["listing_id"] for r in rows]
    rng=shape["displayed_range"]
    good=bool(rows and rng and rng[0]==1 and len(rows)==rng[1]-rng[0]+1
              and len(ids)==len(set(ids)) and shape["unparsed"]==0 and shape["next_links"]<=1)
    exhausted=bool(good and rng[1]>=rng[2] and shape["next_links"]==0)
    page=dict(scope=route["scope"],request_cursor=None,next_cursor=shape["next"],
              exhausted=exhausted,status="complete" if good else "partial",
              proof=proof,observations=rows,promoted_keys=[])
    # Promotion mapping is still unknown. A shape-complete page is NOT ordering-qualified.
    return page,shape


class FeedDescription(html.parser.HTMLParser):
    """Native RSS description, stripped to text; no external resource requests."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in {"script","style"}:
            self.hidden+=1
    def handle_endtag(self,tag):
        if tag in {"script","style"}:
            self.hidden=max(0,self.hidden-1)
    def handle_data(self,data):
        if not self.hidden:
            self.parts.append(data)

def feed_description(raw):
    if not raw:
        return None
    p=FeedDescription()
    p.feed(raw);p.close()
    value=redact(clean(" ".join(p.parts)))
    return value[:8000] or None


def feed_identities(raw, route, stamp):
    """RSS identities, native asking prices and PC descriptions; publication unverified."""
    if len(raw)>2_000_000 or re.search(br"<!DOCTYPE|<!ENTITY",raw,re.I):
        raise ValueError("Invalid RSS payload")
    root=ET.fromstring(raw)
    if root.tag!="rss" or root.find("channel") is None:
        raise ValueError("Expected RSS channel")
    items=[]; seen=set(); dates=[]
    for item in root.findall("./channel/item"):
        url=(item.findtext("link") or "").strip()
        ident=di.identity(url)
        if ident["source"]!=route["source"] or ident["listing_id"] is None or ident["key"] in seen:
            raise ValueError("Unexpected RSS identity or duplicate")
        seen.add(ident["key"])
        raw_date=item.findtext("pubDate")
        date=None
        if raw_date:
            try:
                dt=parsedate_to_datetime(raw_date)
                if dt.tzinfo is not None and dt<=di.utc(stamp):
                    date=dt.isoformat()
            except (TypeError,ValueError,OverflowError):
                pass
        dates.append(di.utc(date.replace("+00:00","Z")) if date and date.endswith("+00:00") else
                     parsedate_to_datetime(raw_date) if date else None)
        title,price,price_status=split_feed_title(item.findtext("title") or "",route["source"][-2:])
        event_utc=dates[-1].astimezone(timezone.utc).isoformat().replace("+00:00","Z") if dates[-1] else None
        item_row=dict(key=ident["key"],url=ident["url"],listing_id=ident["listing_id"],
                          title=title,price=price,price_status=price_status,feed_event_date=date,feed_event_utc=event_utc)
        if route["category"]=="desktop":
            description=feed_description(item.findtext("description"))
            if description:
                item_row["description"]=description
        items.append(item_row)
    if not items:
        raise ValueError("Empty feed not qualified")
    return dict(items=items,dated=sum(d is not None for d in dates),
                nonincreasing_feed_dates=all(a>=b for a,b in zip(dates,dates[1:]) if a is not None and b is not None),
                publication_verified=False)

def coverage(page, feed):
    html={di.identity(r["url"],r["listing_id"],r["identity_proof"])["key"] for r in page["observations"]}
    rss={r["key"] for r in feed["items"]}
    return dict(html_ids=len(html),feed_ids=len(rss),overlap=len(html & rss),
                feed_only=len(rss-html),html_only=len(html-rss),
                dated=feed["dated"],nonincreasing_feed_dates=feed["nonincreasing_feed_dates"],
                ordering_qualified=False)


def feed_page(feed, route, stamp, proof, html_page=None):
    """Use native RSS asking prices. Optional HTML comparison detects disagreements.
    Event timestamp is not original publication or confirmed availability.
    """
    html = {}
    if html_page and html_page["status"]=="complete":
        html={di.identity(r["url"],r["listing_id"],r["identity_proof"])["key"]:r
              for r in html_page["observations"]}
    rows=[]
    joined=conflicts=price_conflicts=confirmed=0
    for item in feed["items"]:
        if not item["title"]:
            continue
        material=dict(title=item["title"],category_hint=route["category"],currency=CURRENCY[route["source"][-2:]])
        if item.get("price") is not None:
            material["price"]=item["price"]
        if route["category"]=="desktop" and item.get("description"):
            material["description"]=item["description"]
        match=html.get(item["key"])
        if match:
            if match["material"]["title"].casefold()==item["title"].casefold():
                native=match["material"].get("price")
                rss=material.get("price")
                if rss is not None and native is not None and Decimal(rss)==Decimal(native):
                    confirmed+=1
                elif rss is not None and (native is None or Decimal(rss)!=Decimal(native)):
                    price_conflicts+=1
                    material.pop("price",None)
                elif native is not None and item.get("price_status")=="unresolved":
                    material["price"]=native
                    joined+=1
            else:
                conflicts+=1
                material.pop("price",None)
        rows.append(dict(url=item["url"],listing_id=item["listing_id"],identity_proof="native RSS item link",
                         retrieved_utc=stamp,observed_utc=None,feed_event_utc=item["feed_event_utc"],
                         evidence=proof+"#"+item["listing_id"],material=material))
    good=bool(rows and len(rows)==len(feed["items"]) and feed["dated"]==len(rows)
              and feed["nonincreasing_feed_dates"])
    return dict(scope=route["feed_scope"],request_cursor=None,next_cursor=None,exhausted=False,
                status="complete" if good else "partial",proof=proof,observations=rows,promoted_keys=[]), \
        dict(items=len(feed["items"]),price_joined=joined,title_conflicts=conflicts,
             price_confirmed=confirmed,price_conflicts=price_conflicts,
             rss_fixed=sum(i.get("price") is not None for i in feed["items"]),
             descriptions_present=sum(bool(r["material"].get("description")) for r in rows),
             unpriced=sum("price" not in r["material"] for r in rows),original_publication_verified=False)


class Detail(html.parser.HTMLParser):
    """Minimal structure parser; ignore contact widgets, scripts and images."""
    VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]
        self.titles=[]
        self.descriptions=[]
        self.price_cells=[]
    def handle_starttag(self,tag,attrs):
        if tag in self.VOID:
            return
        classes=set(dict(attrs).get("class","").split())
        frame=dict(tag=tag,classes=classes,text=[],cells=[])
        self.stack.append(frame)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)
    def handle_data(self,data):
        if any(f["tag"] in {"script","style"} or "teldetail" in f["classes"] for f in self.stack):
            return
        for f in self.stack:
            if f["tag"]=="td" or (f["tag"]=="h1" and "nadpisdetail" in f["classes"]) or (f["tag"]=="div" and "popisdetail" in f["classes"]):
                f["text"].append(data)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i]["tag"]!=tag:
                continue
            frame=self.stack[i]
            del self.stack[i:]
            value=clean(" ".join(frame["text"]))
            if tag=="h1" and "nadpisdetail" in frame["classes"]:
                self.titles.append(value)
            if tag=="div" and "popisdetail" in frame["classes"]:
                self.descriptions.append(value)
            if tag=="td" and self.stack and self.stack[-1]["tag"]=="tr":
                self.stack[-1]["cells"].append(value)
            if tag=="tr":
                cells=frame["cells"]
                if len(cells)==2 and cells[0].rstrip(":").strip().casefold()=="cena":
                    self.price_cells.append(cells[1])
            break

def detail_page(body,route,url,expected,stamp,proof):
    """Compare a fetched detail to the exact feed/card observation.
    This is page evidence, not proof of working hardware, seller trust or sale.
    Return only minimal comparison evidence; description text is caller-local.
    Never overwrite a conflicting summary silently.
    """
    u=urllib.parse.urlsplit(url)
    ident=di.identity(url)
    wanted=di.identity(expected["url"],expected["listing_id"],expected.get("identity_proof"))
    if (u.scheme!="https" or u.hostname!="pc.bazos."+route["source"][-2:]
            or u.query or ident["key"]!=wanted["key"] or ident["source"]!=route["source"]
            or not ident["listing_id"] or not re.fullmatch(r"/inzerat/\d+/[^/]+",u.path)):
        raise ValueError("Detail outside selected listing identity")
    if di.utc(stamp)<di.utc(expected["retrieved_utc"]):
        raise ValueError("Detail retrieval precedes summary")
    di.text(proof)
    if len(body)>8_000_000:
        raise ValueError("Oversized detail")
    parser=Detail()
    parser.feed(body);parser.close()
    title=redact(parser.titles[0]) if len(parser.titles)==1 and parser.titles[0] else None
    description=redact(parser.descriptions[0]) if len(parser.descriptions)==1 else None
    price=native_price(parser.price_cells[0],route["source"][-2:],require_currency=True) if len(parser.price_cells)==1 else None
    material=expected["material"]
    expected_price=material.get("price")
    title_match=title is not None and title.casefold()==material.get("title","").casefold()
    if price is None:
        price_status="unknown"
    elif expected_price is None:
        price_status="newly_observed"
    elif Decimal(expected_price)==Decimal(price) and material.get("currency")==CURRENCY[route["source"][-2:]]:
        price_status="matches_summary"
    else:
        price_status="differs_from_summary"
    # Do not bind a price to a different or unresolved title.
    structure_ok=bool(title and len(parser.price_cells)==1)
    return dict(listing_key=ident["key"],retrieved_utc=stamp,proof=proof,
        title=title,description=description,price=price,currency=CURRENCY[route["source"][-2:]],
        detail_structure_observed=structure_ok,title_matches_summary=title_match,
        price_status=price_status,price_confirmed=structure_ok and title_match and price_status=="matches_summary",
        requires_reconciliation=not structure_ok or not title_match or price_status=="differs_from_summary",
        condition_verified=False,availability_verified=False,net_profit_unknown=True)
