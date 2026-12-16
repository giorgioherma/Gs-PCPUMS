"""eBay Browse API response normalization, documented contract only.

No authentication, HTTP request, paid service or live qualification. The existing
eBay legacy listing namespace cannot distinguish variations; those remain
outside this conservative single-item parser pending explicit identity review.
"""
import re
from decimal import Decimal
from urllib.parse import urlsplit,urlencode
from acquisition_text import redact_title
from eu_sources import profile
import discovery_index as di

API="https://api.ebay.com/buy/browse/v1/item_summary/search"
MARKETS={"EBAY_DE"}  # Initial documented German acquisition scope; expand only after verification.
CATEGORIES={"175673":"misc-components","179":"desktop"}
CURRENCIES={"EUR","GBP","PLN","CZK","HUF","DKK","SEK","NOK","RON","CHF"}

def route(market="EBAY_DE",category="175673"):
    p=profile("ebay")
    if p["method_hold"] or market not in MARKETS or category not in CATEGORIES:raise ValueError("Unsupported or held marketplace")
    if not any(x["url"]==API for x in p["search_references"]):raise ValueError("API route not documented")
    url=API+"?"+urlencode({"category_ids":category,"sort":"newlyListed"})
    return dict(source_id="ebay",entry=url,marketplace=market,
        scope=dict(source="ebay",query=url,category=CATEGORIES[category],filters={"marketplace":market},sort="newlyListed; API documents itemOriginDate; live ordering unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,proof="Official Browse API contract; authenticated access and operational verification outstanding"))

def extract(payload,r,stamp,proof):
    if not isinstance(payload,dict) or not isinstance(payload.get("itemSummaries"),list):
        raise ValueError("No verified item summary array; not an empty-market assertion")
    rows={};conflicts=set();duplicates=rejected=variations=0
    for raw in payload["itemSummaries"]:
        try:
            if not isinstance(raw,dict):raise ValueError("Malformed summary")
            item=raw.get("itemId")
            m=re.fullmatch(r"v1\|(\d+)\|(\d+)",item or "")
            if not m:raise ValueError("Unknown API identity")
            if m[2]!="0" or raw.get("itemGroupHref") or raw.get("itemGroupType"):
                variations+=1;continue
            u=urlsplit(raw.get("itemWebUrl",""))
            if u.scheme!="https" or u.username or u.password or u.port is not None:raise ValueError("Non-native public URL")
            ident=di.identity(u.geturl())
            if ident["source"]!="ebay" or ident["listing_id"]!=m[1]:raise ValueError("Legacy listing identity mismatch")
            # Variation-bearing URLs must not collapse into the ordinary listing namespace.
            if u.query or u.fragment:raise ValueError("Unverified URL query/fragment semantics")
            title=redact_title(raw.get("title",""))
            if not title:raise ValueError("Missing summary title")
            mat=dict(title=title,category_hint=r["scope"]["category"])
            opts=raw.get("buyingOptions")
            price=raw.get("price")
            if isinstance(opts,list) and "FIXED_PRICE" in opts and set(opts)<= {"FIXED_PRICE","BEST_OFFER"} and isinstance(price,dict):
                val=price.get("value");cur=price.get("currency")
                if isinstance(val,str) and re.fullmatch(r"\d+(?:\.\d{1,2})?",val) and cur in CURRENCIES and Decimal(val)>0:
                    mat.update(price=str(Decimal(val)),currency=cur)
            # Do not infer publication time or condition from an unverified response.
            i=m[1];row=dict(url=ident["url"],listing_id=i,identity_proof="Browse itemId zero variation matched legacy itemWebUrl",retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+i,material=mat)
            if i in conflicts:duplicates+=1;continue
            if i in rows:
                duplicates+=1
                if rows[i]["material"]!=mat:conflicts.add(i);del rows[i]
            else:rows[i]=row
        except (ValueError,TypeError,AttributeError):rejected+=1
    selected=list(rows.values())
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",proof=proof,observations=selected,promoted_keys=[]),dict(summaries=len(payload["itemSummaries"]),parsed=len(selected),priced=sum("price" in x["material"] for x in selected),variations_deferred=variations,rejected=rejected,duplicates=duplicates,conflicts=len(conflicts),ordering_qualified=False)
