"""Slo-Tech mixed classifieds: exact live title-anchor scope, no activity/date inference."""
import re
from urllib.parse import urljoin,urlsplit,urlunsplit
from eu_sources import profile
from acquisition_text import redact_title
import discovery_index as di

HEADINGS={"tema","sporočila","ogledi","zadnje sporočilo"}
TABLE='//*[@id="content"]/table[contains(concat(" ",normalize-space(@class)," ")," forums ")]'
TITLE='./td[contains(concat(" ",normalize-space(@class)," ")," name ")]/h3/a[@href]'
def route():
    p=profile("slo-tech")
    if p["method_hold"]:raise ValueError("Restricted route")
    url="https://slo-tech.com/forum/20"
    if url not in {x["url"] for x in p["search_references"]}:raise ValueError("Route absent")
    return dict(source_id="slo-tech",entry=url,host="slo-tech.com",
        scope=dict(source="slo-tech",query=url,category="mixed-classifieds",filters={},sort="native last-message activity; original publication unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,proof="Live table.forums and td.name > h3 > a; fragment on native title links; publication order unqualified"))

def text(n):return " ".join(n.text_content().split())
def identity(href,r):
    # All 77 live title anchors had a fragment. Strip fragment only AFTER
    # positive native table/title containment; never accept arbitrary reply links.
    u=urlsplit(urljoin(r["entry"],href or ""));m=re.fullmatch(r"/forum/t(\d+)/?",u.path)
    if not m or u.scheme!="https" or u.netloc!=r["host"] or u.query:raise ValueError("Not a native topic title")
    return urlunsplit(("https",r["host"],"/forum/t"+m[1],"","")),m[1]

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    tables=dom.xpath(TABLE)
    broad=set()
    for a in dom.xpath("//a[@href]"):
        u=urlsplit(urljoin(r["entry"],a.get("href")));m=re.fullmatch(r"/forum/t(\d+)/?",u.path)
        if m and u.scheme=="https" and u.netloc==r["host"]:broad.add(m[1])
    rows={};conflicts=set();duplicates=0;bad=0;pinned_rules=0;card_count=0;marked=set();fragment_titles=0;header_bound=False
    if len(tables)==1:
        trs=tables[0].xpath("./tr|./thead/tr|./tbody/tr|./tfoot/tr")
        header_bound=any(HEADINGS.issubset({text(c).casefold() for c in tr.xpath("./td|./th")}) for tr in trs)
        if header_bound:
            for tr in trs:
                anchors=tr.xpath(TITLE)
                if not anchors:continue
                card_count+=1
                if len(anchors)!=1:bad+=1;continue
                a=anchors[0]
                try:url,ident=identity(a.get("href"),r)
                except ValueError:bad+=1;continue
                title=redact_title(text(a))
                if not title:bad+=1;continue
                fragment_titles+=int(bool(urlsplit(urljoin(r["entry"],a.get("href"))).fragment))
                sticky="sticky" in (tr.get("class") or "").split()
                markers={text(c) for c in tr.xpath("./td")}
                if (sticky or "!" in markers) and re.search(r"\bpravila\b",title,re.I):
                    pinned_rules+=1;continue
                if sticky:marked.add(ident)
                row=dict(url=url,listing_id=ident,identity_proof="public native title anchor in table.forums td.name h3; fragment removed",retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=dict(title=title,category_hint=r["scope"]["category"]))
                if ident in rows:
                    duplicates+=1
                    if rows[ident]["material"]!=row["material"]:conflicts.add(ident)
                else:rows[ident]=row
    selected=[v for i,v in rows.items() if i not in conflicts]
    nxt=set()
    if header_bound:
        for a in dom.xpath("//a[@href]"):
            if text(a) not in {">","»"} and "next" not in (a.get("rel") or "").split():continue
            u=urlsplit(urljoin(r["entry"],a.get("href")))
            if u.scheme=="https" and u.netloc==r["host"] and re.fullmatch(r"/forum/20/\d+/?",u.path) and not u.query and not u.fragment:nxt.add(u.geturl())
    promos=[di.identity(x["url"],x["listing_id"],x["identity_proof"])["key"] for x in selected if x["listing_id"] in marked]
    return dict(scope=r["scope"],request_cursor=None,next_cursor=next(iter(nxt)) if len(nxt)==1 else None,exhausted=False,status="partial",proof=proof,observations=selected,promoted_keys=promos),dict(semantic_tables=len(tables),header_bound=header_bound,broad_native_ids=len(broad),cards=card_count,fragment_title_anchors=fragment_titles,parsed=len(selected),priced=0,duplicates=duplicates,rejected=bad,conflicts=len(conflicts),explicit_pinned_rules=pinned_rules,marked_promoted=len(promos),ordering_qualified=False)
