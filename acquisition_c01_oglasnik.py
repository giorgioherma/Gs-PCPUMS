"""C01 Oglasnik safeguard; reuse existing shared parser without shared modifications."""
from urllib.parse import urlsplit
from acquisition_regional_more import route as shared_route, extract as shared_extract, identity, amount
from acquisition_benelux import text
from acquisition_text import redact_title

def route():
    return shared_route("oglasnik")

def extract(body,r,stamp,proof):
    """Keep unknown visibility leads for manual review; suppress uncorroborated asks.

    Hidden SSR is not browser visibility or proof of a currently purchasable offer.
    Non-hidden HTML is also not a browser-rendered visibility proof.
    """
    from lxml import html
    page,stats=shared_extract(body,r,stamp,proof)
    dom=html.fromstring(body)
    visible={}
    for a in dom.xpath('//a[contains(concat(" ",normalize-space(@class)," ")," short-ad-product-hover ") and @href]'):
        try:_,ident=identity(a.get("href"),r)
        except ValueError:continue
        if a.xpath('ancestor-or-self::*[@hidden or @aria-hidden="true"]'):continue
        titles=a.xpath(".//h3")
        prices=a.xpath('.//p[contains(concat(" ",normalize-space(@class)," ")," text-xl ") and contains(concat(" ",normalize-space(@class)," ")," font-bold ")]')
        if len(titles)!=1 or len(prices)!=1:continue
        if any(n.xpath('ancestor-or-self::*[@hidden or @aria-hidden="true"] | .//*[@hidden or @aria-hidden="true"]') for n in (titles[0],prices[0])):continue
        val=amount(text(prices[0]),"oglasnik")
        if val is not None:visible.setdefault(ident,set()).add((redact_title(text(titles[0])),str(val)))
    suppressed=0
    for row in page["observations"]:
        m=row["material"]
        if "price" in m and visible.get(row["listing_id"])!={(m["title"],m["price"])}:
            del m["price"];m.pop("currency",None)
            row["identity_proof"]+="; native server markup; visible price not corroborated"
            suppressed+=1
        m["price_admission"]="corroborated" if "price" in m else "withheld"
    stats["unverified_visibility_prices_suppressed"]=suppressed
    stats["priced"]=sum("price" in x["material"] for x in page["observations"])
    stats["browser_visibility_verified"]=False
    page["status"]="partial"
    return page,stats
