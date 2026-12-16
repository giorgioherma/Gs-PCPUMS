"""Public TechBBS first-post-sorted board head. No requests or inferred prices."""
import re
from datetime import datetime,timezone
from urllib.parse import urljoin,urlsplit,urlunsplit,parse_qs
from eu_sources import profile
from acquisition_text import redact_title
import discovery_index as di

def route(category="gpu"):
    labels={"gpu":"GPU","misc-components":"CPU motherboard RAM","desktop":"desktop"}
    if category not in labels:
        raise ValueError("Unsupported forum scope")
    p=profile("techbbs")
    if p["method_hold"]:
        raise ValueError("Restricted route")
    entry=next(r["url"] for r in p["search_references"] if r["label"]==labels[category])
    url=entry+"?direction=desc&order=post_date&prefix_id=1"
    host=urlsplit(url).hostname
    return dict(source_id="techbbs",entry=url,host=host,
        scope=dict(source=host,query=url,category=category,filters={"prefix_id":"1"},sort="requested first-post descending"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                    proof="Live XenForo thread row and first-post datetime; repeat/order qualification pending"))

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    nodes=dom.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," structItem--thread ")]')
    rows=[];bad=0;seen=set();dates=[];sale_prefix=0
    for node in nodes:
        try:
            anchors=node.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," structItem-title ")]//a[@href]')
            prefixes=[a for a in anchors if "labelLink" in a.get("class","").split()]
            candidates=[a for a in anchors if a not in prefixes]
            if len(candidates)!=1:
                raise ValueError("Ambiguous thread title")
            u=urlsplit(urljoin(r["entry"],candidates[0].get("href")))
            m=re.fullmatch(r"(/threads/[^/]+\.(\d+)/)(?:latest)?",u.path)
            if u.scheme!="https" or u.netloc!=r["host"] or u.query or u.fragment or not m or m[2] in seen:
                raise ValueError("Invalid thread identity")
            title=redact_title(" ".join(candidates[0].text_content().split()))
            if not title:raise ValueError("Missing title")
            times=node.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," structItem-startDate ")]//time/@datetime')
            if len(times)!=1:raise ValueError("Missing first post date")
            date=datetime.fromisoformat(times[0])
            if date.tzinfo is None or date>di.utc(stamp):
                raise ValueError("Invalid first post date")
            utc=date.astimezone(timezone.utc).isoformat().replace("+00:00","Z")
            prefix=any(parse_qs(urlsplit(urljoin(r["entry"],a.get("href"))).query).get("prefix_id")==["1"] for a in prefixes)
            sale_prefix+=int(prefix)
            seen.add(m[2]);dates.append(date)
            rows.append(dict(url=urlunsplit((u.scheme,u.netloc,m[1],"","")),listing_id=m[2],
                identity_proof="public thread title anchor and canonical topic ID",retrieved_utc=stamp,observed_utc=None,
                first_post_utc=utc,evidence=proof+"#"+m[2],material=dict(title=title,category_hint=r["scope"]["category"])))
        except (ValueError,TypeError,AttributeError):
            bad+=1
    descending=bool(rows) and all(a>=b for a,b in zip(dates,dates[1:]))
    complete=bool(rows and not bad and sale_prefix==len(rows))
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="complete" if complete else "partial",
                proof=proof,observations=rows,promoted_keys=[]), \
        dict(thread_rows=len(nodes),parsed=len(rows),rejected=bad,sale_prefix=sale_prefix,
             first_post_dates=len(dates),first_post_descending=descending,ordering_qualified=False)
