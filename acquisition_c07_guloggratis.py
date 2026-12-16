"""GulogGratis native category cards. UUID identity, single displayed asking field."""
import collections,re
from acquisition_c07_common import route as make_route,text,native,amount,observation,finish
from acquisition_benelux import cls
PATTERN=r"/annonce/([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})(?:/[^/]+)?/?"
def route(category="components"):
    return make_route("guloggratis",category,"www.guloggratis.dk")

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    nodes=dom.xpath('//main//article[contains(concat(" ",normalize-space(@class)," ")," relative ") and contains(concat(" ",normalize-space(@class)," ")," h-full ")]')
    rows=[];bad=0;external=0;unknown_prices=0;shapes=collections.Counter();badges=collections.Counter()
    for n in nodes:
        try:
            links=n.xpath('./a[contains(concat(" ",normalize-space(@class)," ")," decoration-none ") and @href]')
            if len(links)!=1:raise ValueError("Unbound card link")
            a=links[0]
            try:u,i=native(a.get("href"),r,PATTERN)
            except ValueError:external+=1;continue
            titles=a.xpath('./header/h4')
            if len(titles)!=1:raise ValueError("Unbound card title")
            t=text(titles[0])
            prices=a.xpath('./header/p[contains(concat(" ",normalize-space(@class)," ")," font-light ") and contains(concat(" ",normalize-space(@class)," ")," h-5 ")]')
            raw=text(prices[0]) if len(prices)==1 else ""
            shapes[re.sub(r"\d","9",raw) if re.fullmatch(r"[\d\s.,-]+(?:kr\.?)?",raw,re.I) else "other/nonfixed"]+=1
            val=amount(raw,"DKK") if len(prices)==1 and not prices[0].xpath('.//del|.//s|.//strike') else None
            if re.search(r"\b(?:søges|byttes|bud|auktion)\b",t,re.I):val=None
            unknown_prices+=int(val is None)
            marks=[text(x).casefold() for x in a.xpath('.//mark')]
            promo="fremhævet" in marks
            for b in marks:
                badges[b if b in ("fremhævet","ny") else "other"]+=1
            rows.append(observation(u,i,t,val,"DKK",r,stamp,proof,promo,mode="displayed_classified_ask" if val is not None else "unknown"))
        except (ValueError,TypeError,AttributeError):bad+=1
    return finish(rows,r,proof,dict(cards=len(nodes),rejected=bad,external_or_non_native=external,
        price_shapes=dict(shapes),badges=dict(badges),identity_mode="uuid",publication_time_verified=False))
