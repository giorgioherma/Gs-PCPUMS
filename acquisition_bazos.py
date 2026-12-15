"""Bazos current-head adapter, ported from the verified private category parser.
No network calls or historical traversal; the caller provides current page bytes.
"""
import html.parser, re, urllib.parse, xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
import discovery_index as di
from eu_sources import profile

CATEGORIES = {"gpu":"graficka", "cpu":"procesor", "ram":"pamet", "desktop":"pc",
              "motherboard":"motherboard","storage":"hdd","cooling":"chladic","case_psu":"case"}
CURRENCY = {"cz":"CZK","sk":"EUR"}
def clean(s): return " ".join(s.split())
def redact(s):
    s=re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[redacted]", s)
    return re.sub(r"(?<!\d)(?:\+\d{1,3}[\s-]*)?(?:\d[\s-]*){9,}(?!\d)","[redacted]",s)
class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[];self.cards=[];self.links=[];self.words=[]
        self.card=None;self.anchor=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);classes=set(a.get("class","").split())
        if tag=="div" and "inzeraty" in classes and self.card is None:
            self.card={"href":None,"title":[],"price":[]}
        if tag=="a":
            self.anchor={"href":a.get("href",""),"text":[]}
            if self.card is not None and any("inzeratynadpis" in cl or t=="h2" for t,cl in self.stack):
                self.card["href"]=a.get("href")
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
            if any("inzeratynadpis" in cl or t=="h2" for t,cl in self.stack):self.card["title"].append(data)
            if any("inzeratycena" in cl for _,cl in self.stack):self.card["price"].append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.anchor is not None:
            self.links.append((self.anchor["href"],clean(" ".join(self.anchor["text"]))))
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
        if not m or u.hostname!=host or u.query or not title:
            bad+=1;continue
        material={"title":title,"category_hint":cat,"currency":CURRENCY[cc]}
        price=clean(" ".join(card["price"]))
        amount=re.fullmatch(r"(\d[\d ]*)(?:[,.](\d{1,2}))?\s*(?:Kč|CZK|€|EUR)",price,re.I)
        if amount and re.search(r"(?:Kč|CZK)$" if cc=="cz" else r"(?:€|EUR)$",price,re.I):
            material["price"]=amount.group(1).replace(" ","")+("."+amount.group(2) if amount.group(2) else "")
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

def feed_identities(raw, route, stamp):
    """RSS identities and advertised event dates only; do not infer original publication."""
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
        title=redact(clean(item.findtext("title") or ""))
        event_utc=dates[-1].astimezone(timezone.utc).isoformat().replace("+00:00","Z") if dates[-1] else None
        items.append(dict(key=ident["key"],url=ident["url"],listing_id=ident["listing_id"],
                          title=title,feed_event_date=date,feed_event_utc=event_utc))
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
    """Join prices only on the same ID and matching title. Feed-only rows stay unpriced.
    Event timestamp is not original publication or confirmed availability.
    """
    html = {}
    if html_page and html_page["status"]=="complete":
        html={di.identity(r["url"],r["listing_id"],r["identity_proof"])["key"]:r
              for r in html_page["observations"]}
    rows=[]
    joined=conflicts=0
    for item in feed["items"]:
        if not item["title"]:
            continue
        material=dict(title=item["title"],category_hint=route["category"],currency=CURRENCY[route["source"][-2:]])
        match=html.get(item["key"])
        if match:
            if match["material"]["title"].casefold()==item["title"].casefold():
                if "price" in match["material"]:
                    material["price"]=match["material"]["price"]
                    joined+=1
            else:
                conflicts+=1
        rows.append(dict(url=item["url"],listing_id=item["listing_id"],identity_proof="native RSS item link",
                         retrieved_utc=stamp,observed_utc=None,feed_event_utc=item["feed_event_utc"],
                         evidence=proof+"#"+item["listing_id"],material=material))
    good=bool(rows and len(rows)==len(feed["items"]) and feed["dated"]==len(rows)
              and feed["nonincreasing_feed_dates"])
    return dict(scope=route["feed_scope"],request_cursor=None,next_cursor=None,exhausted=False,
                status="complete" if good else "partial",proof=proof,observations=rows,promoted_keys=[]), \
        dict(items=len(feed["items"]),price_joined=joined,title_conflicts=conflicts,
             unpriced=sum("price" not in r["material"] for r in rows),original_publication_verified=False)
