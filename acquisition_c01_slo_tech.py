"""Slo-Tech mixed classifieds: bind only the native topic table identified by headings.

A1 observed the board headings Tema, Sporočila, Ogledi, Zadnje sporočilo.
Semantic binding is intentionally fail-closed; last-message order is not
publication order. No price inference from forum title or surrounding text.
"""
import re
from urllib.parse import urljoin,urlsplit,urlunsplit
from eu_sources import profile
from acquisition_text import redact_title

HEADINGS={"tema","sporočila","ogledi","zadnje sporočilo"}
def route():
    p=profile("slo-tech")
    if p["method_hold"]:raise ValueError("Restricted route")
    url="https://slo-tech.com/forum/20"
    if url not in {x["url"] for x in p["search_references"]}:raise ValueError("Route absent")
    return dict(source_id="slo-tech",entry=url,host="slo-tech.com",
        scope=dict(source="slo-tech",query=url,category="mixed-classifieds",filters={},sort="native last-message activity; original publication unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,proof="A1 headings and prior native topic link probe; live table binding required"))

def text(n):return " ".join(n.text_content().split())
def identity(href,r):
    u=urlsplit(urljoin(r["entry"],href or ""));m=re.fullmatch(r"/forum/t(\d+)/?",u.path)
    if not m or u.scheme!="https" or u.netloc!=r["host"] or u.query or u.fragment:raise ValueError("Not a canonical native topic")
    return urlunsplit(("https",r["host"],"/forum/t"+m[1],"","")),m[1]

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    # Find unique table with observed exact semantic header; avoid unrelated sidebar.
    tables=[]
    for table in dom.xpath("//table"):
        trs=table.xpath("./tr|./thead/tr|./tbody/tr|./tfoot/tr")
        headers=[tr for tr in trs if HEADINGS.issubset({text(c).casefold() for c in tr.xpath("./td|./th")})]
        if len(headers)==1:tables.append((table,trs,headers[0]))
    broad=set()
    for a in dom.xpath("//a[@href]"):
        u=urlsplit(urljoin(r["entry"],a.get("href")));m=re.fullmatch(r"/forum/t(\d+)/?",u.path)
        if m and u.scheme=="https" and u.netloc==r["host"]:broad.add(m[1])
    rows={};conflicts=set();duplicates=0;bad=0;pinned_rules=0;card_count=0
    if len(tables)==1:
        _,trs,header=tables[0]
        for tr in trs[trs.index(header)+1:]:
            found=[]
            for a in tr.xpath("./td//a[@href]"):
                try:url,ident=identity(a.get("href"),r)
                except ValueError:continue
                title=redact_title(text(a))
                if title:found.append((url,ident,title))
            if not found:continue
            card_count+=1
            if len(set((i,t) for _,i,t in found))!=1:bad+=1;continue
            url,ident,title=found[0]
            markers={text(c) for c in tr.xpath("./td")}
            if "!" in markers and re.search(r"\bpravila\b",title,re.I):
                pinned_rules+=1;continue
            row=dict(url=url,listing_id=ident,identity_proof="public canonical topic anchor in semantic classifieds table",retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=dict(title=title,category_hint=r["scope"]["category"]))
            if ident in rows:
                duplicates+=1
                if rows[ident]["material"]!=row["material"]:conflicts.add(ident)
            else:rows[ident]=row
    selected=[v for i,v in rows.items() if i not in conflicts]
    nxt=set()
    if len(tables)==1:
        for a in dom.xpath("//a[@href]"):
            if text(a) not in {">","»"} and "next" not in (a.get("rel") or "").split():continue
            u=urlsplit(urljoin(r["entry"],a.get("href")))
            if u.scheme=="https" and u.netloc==r["host"] and re.fullmatch(r"/forum/20/\d+/?",u.path) and not u.query and not u.fragment:nxt.add(u.geturl())
    return dict(scope=r["scope"],request_cursor=None,next_cursor=next(iter(nxt)) if len(nxt)==1 else None,exhausted=False,status="partial",proof=proof,observations=selected,promoted_keys=[]),dict(semantic_tables=len(tables),broad_native_ids=len(broad),cards=card_count,parsed=len(selected),priced=0,duplicates=duplicates,rejected=bad,conflicts=len(conflicts),explicit_pinned_rules=pinned_rules,ordering_qualified=False)
