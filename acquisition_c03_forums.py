"""C03 Italian forum candidates. Activity heads only; no network or activation."""
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit, parse_qs, urlencode
from eu_sources import profile
from acquisition_text import redact_title
import discovery_index as di

SOURCES={"hardware-upgrade":("www.hwupgrade.it","component sales forum"),
         "toms-hardware-it":("forum.tomshw.it","components and PCs sales")}

def route(source):
    host,label=SOURCES[source]
    p=profile(source)
    if p["method_hold"]:raise ValueError("Method hold")
    entry=next(x["url"] for x in p["search_references"] if x["label"]==label)
    if urlsplit(entry).netloc!=host:raise ValueError("Route changed")
    return dict(source_id=source,entry=entry,host=host,scope=dict(source=host,query=entry,
        category="mixed-computers",filters={},sort="native activity head; creation ordering unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
        proof="Candidate public forum title identity; no publication ordering qualification"))

def identity(href,r):
    u=urlsplit(urljoin(r["entry"],href))
    if u.scheme!="https" or u.netloc!=r["host"]:raise ValueError("Foreign thread")
    if r["source_id"]=="hardware-upgrade":
        q=parse_qs(u.query)
        if u.path!="/forum/showthread.php" or len(q.get("t",[]))!=1 or not re.fullmatch(r"[0-9]+",q["t"][0]):raise ValueError("Invalid native topic")
        ident=q["t"][0]
        return "https://"+r["host"]+"/forum/showthread.php?"+urlencode({"t":ident}),ident
    m=re.fullmatch(r"(/threads/[^/]+\.([0-9]+)/)(?:latest|unread|page-[0-9]+)?",u.path)
    if not m:raise ValueError("Invalid native topic")
    return "https://"+r["host"]+m[1],m[2]

def txt(node):
    return " ".join(node.text_content().split())

def cls(node,token):
    return node.xpath('.//*[contains(concat(" ",normalize-space(@class)," "),$token)]',token=" "+token+" ")

def excluded(title):
    # Explicit non-sale markers only; don't turn model digits into price.
    return bool(re.match(r"^(?:(?:\[[^\]]+\]|\([^)]+\))\s*)*(?:cerco|compro|acquisto|venduto|chiuso|guida|regolamento|importante)(?:\b|:)",title,re.I))

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    source=r["source_id"]
    rows={};conflicts=set();bad=duplicates=skipped=0;dates=[]
    if source=="hardware-upgrade":
        # vBulletin candidate: unique native thread title id inside a table row.
        nodes=dom.xpath('//a[starts-with(@id,"thread_title_")]')
    else:
        nodes=cls(dom,"structItem--thread")
    for n in nodes:
        try:
            if source=="hardware-upgrade":
                a=n
                parents=a.xpath("ancestor::tr[1]")
                if len(parents)!=1:raise ValueError("Missing card row")
                card=parents[0]
                prefix=" ".join(txt(x) for x in card.xpath('.//strong|.//b') if not x.xpath(".//a"))
                if re.search(r"\b(?:importante|sticky)\b",prefix,re.I):skipped+=1;continue
            else:
                card=n
                if "is-sticky" in (card.get("class") or "").split() or cls(card,"structItem-status--sticky"):
                    skipped+=1;continue
                anchors=[a for t in cls(card,"structItem-title") for a in t.xpath(".//a[@href]")]
                prefixes=[a for a in anchors if "labelLink" in (a.get("class") or "").split()]
                if any(excluded(txt(x)) or re.search(r"\b(?:venduto|chiuso|guida|cerco|acquisto)\b",txt(x),re.I) for x in prefixes):
                    skipped+=1;continue
                candidates=[a for a in anchors if a not in prefixes]
                if len(candidates)!=1:raise ValueError("Ambiguous title")
                a=candidates[0]
            title=redact_title(txt(a))
            if not title:raise ValueError("Empty title")
            if excluded(title):skipped+=1;continue
            url,ident=identity(a.get("href"),r)
            if source=="hardware-upgrade" and a.get("id")!="thread_title_"+ident:raise ValueError("ID mismatch")
            row=dict(url=url,listing_id=ident,identity_proof="native forum title link and topic ID",
                     retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,
                     material=dict(title=title,category_hint=r["scope"]["category"]))
            if source=="toms-hardware-it":
                times=[v for t in cls(card,"structItem-startDate") for v in t.xpath(".//time/@datetime")]
                if len(times)==1:
                    try:
                        date=datetime.fromisoformat(times[0])
                        if date.tzinfo is not None and date<=di.utc(stamp):
                            row["first_post_utc"]=date.astimezone(timezone.utc).isoformat().replace("+00:00","Z")
                    except ValueError:pass
            if ident in conflicts:duplicates+=1;continue
            if ident in rows:
                duplicates+=1
                if rows[ident]["material"]!=row["material"] or rows[ident].get("first_post_utc")!=row.get("first_post_utc"):
                    conflicts.add(ident);del rows[ident]
                continue
            rows[ident]=row
        except (ValueError,TypeError,AttributeError):bad+=1
    data=list(rows.values())
    dates=[di.utc(x["first_post_utc"]) for x in data if "first_post_utc" in x]
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",
        proof=proof,observations=data,promoted_keys=[]),dict(cards=len(nodes),parsed=len(data),rejected=bad,
        skipped_non_sale_or_sticky=skipped,duplicate_cards=duplicates,conflicting_ids=len(conflicts),priced=0,
        first_post_dates=len(dates),first_post_descending=bool(dates) and len(dates)==len(data) and all(a>=b for a,b in zip(dates,dates[1:])),
        ordering_qualified=False)
