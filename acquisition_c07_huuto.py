"""Huuto native cards; auction/offer modes are not fixed prices."""
import collections,re
from acquisition_c07_common import route as make_route,text,native,amount,observation,finish
PATTERN=r"/kohteet/[^/]+/(\d+)/?"
def route(category="components"):
    return make_route("huuto",category,"www.huuto.net")

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    nodes=dom.xpath('//*[@data-list-anchor and contains(concat(" ",normalize-space(@class)," ")," relative ")]')
    rows=[];bad=0;external=0;modes=collections.Counter();shapes=collections.Counter()
    for n in nodes:
        try:
            aa=n.xpath('.//a[contains(concat(" ",normalize-space(@class)," ")," flex-1 ") and @href]')
            if len(aa)!=1:raise ValueError("Unbound item link")
            a=aa[0]
            try:u,i=native(a.get("href"),r,PATTERN)
            except ValueError:external+=1;continue
            titles=a.xpath('.//h3')
            types=a.xpath('.//p[contains(concat(" ",normalize-space(@class)," ")," uppercase ") and contains(concat(" ",normalize-space(@class)," ")," font-bold ")]')
            prices=a.xpath('.//span[(contains(concat(" ",normalize-space(@class)," ")," text-lg ") or contains(concat(" ",normalize-space(@class)," ")," sm:text-lg ")) and contains(concat(" ",normalize-space(@class)," ")," text-blue-500 ") and contains(concat(" ",normalize-space(@class)," ")," font-bold ") and not(contains(concat(" ",normalize-space(@class)," ")," hidden ")) and not(@hidden)]')
            if len(titles)!=1:raise ValueError("Unbound title")
            t=text(titles[0])
            label=text(types[0]).casefold() if len(types)==1 else ""
            mode=label if label in ("osta heti","osta tai ehdota hintaa","myyntihinta","huutokauppa","lähtöhinta") else "unknown"
            modes[mode]+=1
            raw=text(prices[0]) if len(prices)==1 else ""
            shapes[re.sub(r"\d","9",raw) if re.fullmatch(r"[\d\s.,€-]+",raw) else "other/nonfixed"]+=1
            val=amount(raw,"EUR") if mode in ("osta heti","myyntihinta","osta tai ehdota hintaa") and len(prices)==1 else None
            promo=any(text(x).casefold()=="nosto" for x in n.xpath('.//mark|.//span|.//button'))
            rows.append(observation(u,i,t,val,"EUR",r,stamp,proof,promo,mode))
        except (ValueError,TypeError,AttributeError):bad+=1
    return finish(rows,r,proof,dict(cards=len(nodes),rejected=bad,external_or_non_native=external,
        sale_modes=dict(modes),price_shapes=dict(shapes),identity_mode="numeric",publication_time_verified=False))
