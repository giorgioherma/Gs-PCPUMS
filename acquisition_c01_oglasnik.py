"""C01 Oglasnik safeguard; reuse existing shared parser without shared modifications."""
import json
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit
from acquisition_regional_more import route as shared_route, extract as shared_extract, identity, amount
from acquisition_benelux import text
from acquisition_text import redact_title

def route():
    return shared_route("oglasnik")

def structured_prices(dom):
    """Read only native active ad records from Next.js flight JSON, never execute JS."""
    out={}
    prefix="self.__next_f.push("
    for script in dom.xpath('//script'):
        raw=script.text or ""
        if not raw.startswith(prefix) or not raw.endswith(")"):continue
        try: chunk=json.loads(raw[len(prefix):-1])
        except ValueError:continue
        if not isinstance(chunk,list) or len(chunk)!=2 or chunk[0]!=1 or not isinstance(chunk[1],str):continue
        for line in chunk[1].splitlines():
            try:
                node=json.loads(line.split(":",1)[1]); ad=node[3]["ad"]
                ident=ad["id"]; title=ad["title"]; price=ad["price"]
                if type(ident) is not int or not isinstance(title,str):continue
                if ad.get("active") is not True or ad.get("restricted") is not False:continue
                eur=price["eur"]
                if not isinstance(eur,str) or not eur.startswith("€ "):continue
                val=amount(eur[2:]+" €","oglasnik")
                if val is None or Decimal(str(price["value"]))!=val:continue
                out.setdefault(str(ident),set()).add((redact_title(title),val))
            except (ValueError,TypeError,KeyError,IndexError,InvalidOperation):continue
    return out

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
    structured=structured_prices(dom)
    suppressed=0
    recovered=0
    for row in page["observations"]:
        m=row["material"]
        if "price" in m and visible.get(row["listing_id"])!={(m["title"],m["price"])}:
            if structured.get(row["listing_id"])=={(m["title"],Decimal(m["price"]))}:
                m["price_admission"]="structured_corroborated"
                recovered+=1
                continue
            del m["price"];m.pop("currency",None)
            row["identity_proof"]+="; native server markup; visible price not corroborated"
            suppressed+=1
        m["price_admission"]="corroborated" if "price" in m else "withheld"
    stats["structured_prices_corroborated"]=recovered
    stats["unverified_visibility_prices_suppressed"]=suppressed
    stats["priced"]=sum("price" in x["material"] for x in page["observations"])
    stats["browser_visibility_verified"]=False
    page["status"]="partial"
    return page,stats
