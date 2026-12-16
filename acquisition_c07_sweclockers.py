"""SweClockers marketplace table; excludes carousel, wanted rows and ambiguous prices."""
import collections,re
from acquisition_c07_common import route as make_route,text,native,amount,observation,finish
from acquisition_benelux import cls
def route(category="components"):
    return make_route("sweclockers",category,"www.sweclockers.com")

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    nodes=dom.xpath('//table[contains(concat(" ",normalize-space(@class)," ")," classifieds ")]/tbody/tr[contains(concat(" ",normalize-space(@class)," ")," row ")]')
    rows=[];bad=0;wanted=0;dates=0;modes=collections.Counter();price_shapes=collections.Counter()
    for n in nodes:
        try:
            title=n.xpath('./td[contains(concat(" ",normalize-space(@class)," ")," classifieds-body ")]/h2/a[@href]')
            badges=cls(n,"classifieds-badge")
            prices=n.xpath('./td[contains(concat(" ",normalize-space(@class)," ")," classifieds-price ")]')
            if len(title)!=1 or len(badges)!=1:raise ValueError("Unbound title or type")
            # The live path is number-leading; stable ID semantics not yet independently proven.
            u,i=native(title[0].get("href"),r,r"/marknad/[0-9][^/]*/?",stable=False)
            t=text(title[0]);mode=text(badges[0]).casefold()
            kind=mode if mode in ("säljes","köpes","bytes","skänkes") else "unknown"
            modes[kind]+=1
            if kind=="köpes":wanted+=1;continue
            val=None
            if len(prices)==1:
                raw=text(prices[0])
                price_shapes[re.sub(r"\d","9",raw) if re.fullmatch(r"[\d\s.,-]+(?:kr\.?)?",raw,re.I) else "other/nonfixed"]+=1
                if kind=="säljes" and not re.search(r"\b(?:bud|budgivning|intressekoll|bytes)\b",t,re.I):
                    val=amount(raw,"SEK",comma_group=True)
            times=n.xpath('./td[contains(concat(" ",normalize-space(@class)," ")," classifieds-date ")]//time/@datetime')
            dates+=int(len(times)==1 and bool(times[0]))
            rows.append(observation(u,i,t,val,"SEK",r,stamp,proof,mode=kind))
        except (ValueError,TypeError,AttributeError):bad+=1
    return finish(rows,r,proof,dict(cards=len(nodes),rejected=bad,wanted_excluded=wanted,display_date_fields=dates,
        sale_modes=dict(modes),price_shapes=dict(price_shapes),identity_mode="url_only",promotion_semantics="carousel excluded; table promotion unverified"))
