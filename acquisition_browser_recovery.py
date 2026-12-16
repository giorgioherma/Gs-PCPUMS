"""Offline recovery adapters for owner-saved computer category pages."""
import re
from urllib.parse import urljoin, urlsplit
from acquisition_browser_remaining import row, amount, norm
from acquisition_benelux import cls, text
from acquisition_browser_heads import one

ROUTES = {
    "salomon": ("https://oglasi.svet24.si/oglasi/racunalnistvo", "EUR"),
    "vatera": ("https://www.vatera.hu/szamitastechnika/index-c159.html", "HUF"),
    "bakeca": ("https://www.bakeca.it/annunci/computer-informatica/", "EUR"),
}

def extract(body, source):
    from lxml import html
    entry, currency = ROUTES[source]
    dom = html.fromstring(body)
    if dom.xpath('//body[@id="viewsource"]'):
        dom = html.fromstring("".join(n.text_content() for n in dom.xpath('//body/span[starts-with(@id,"line")]')))
    if source == "salomon":
        cards = [n for n in cls(dom, "head") if n.xpath('.//h4/a[starts-with(@href,"/oglas/racunalnistvo/")]')]
    elif source == "vatera":
        cards = cls(dom, "prod-inner-container")
    else:
        cards = dom.xpath('//a[contains(@href,"/dettaglio/computer-informatica/") and .//h2]')
    rows = {}
    conflicts = set()
    rejected = 0
    for card in cards:
        try:
            price = None
            kind = "unknown"
            if source == "salomon":
                a = one(card.xpath('.//h4/a'))
                if text(one(cls(card,"label"))) != "Prodam":
                    raise ValueError("Not a sale")
                title = text(a)
                price = amount(" ".join(one(cls(card,"price")).xpath('./text()')), currency)
                pattern = r"/oglas/racunalnistvo/.+/([0-9]+\.[A-Z0-9]+)"
            elif source == "vatera":
                a = one(cls(card,"product_link"))
                title = text(one(a.xpath('.//h3')))
                pattern = r"/[^/]+-(\d+)\.html"
                auction = cls(card,"auction-price")
                fixed = cls(card,"fix-price")
                if auction:
                    kind = "auction"
                elif fixed:
                    values = {amount(text(n),currency) for b in fixed for n in cls(b.getparent(),"ar")}
                    if len(values)==1:
                        price = values.pop()
                        if price is not None:
                            bound = card.xpath('.//button[@data-pid and @data-price]/@data-price')
                            if not bound or any(amount(v + " Ft", currency) != price for v in bound):
                                price = None
            else:
                a = card
                title = text(one(a.xpath('.//h2')))
                pattern = r"/dettaglio/computer-informatica/([^/]+)"
                p = [n for n in a.xpath('.//strong') if "text--section" in n.get("class","").split()]
                if len(p)==1:
                    # Dot grouping only; do not turn a decimal point into a space.
                    raw = norm(text(p[0]))
                    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?\s*€", raw):
                        raw = raw.replace(".", "")
                    price = amount(raw, currency)
            url = urljoin(entry,a.get("href"))
            u = urlsplit(url)
            host_ok = (bool(re.fullmatch(r"[a-z0-9-]+\.bakeca\.it",u.netloc)) if source=="bakeca" else u.netloc==urlsplit(entry).netloc)
            m = re.fullmatch(pattern,u.path)
            if not host_ok or u.scheme!="https" or u.query or u.fragment or not m:
                raise ValueError("Invalid native URL")
            ident = m[1]
            if source == "bakeca":
                # The human-readable URL slug can change; bind the actual
                # native data-id to the exact final path token.
                parent = card.getparent()
                token = parent.get("data-id", "") if parent is not None else ""
                if (not re.fullmatch(r"[a-z0-9]+", token)
                        or not ident.endswith("-" + token)):
                    raise ValueError("Bakeca card identity mismatch")
                ident = token
            if source=="vatera" and (set(card.xpath('.//*[@data-qv-product-id]/@data-qv-product-id')) != {ident}
                    or set(card.xpath('.//button[@data-pid]/@data-pid')) != {ident}):
                raise ValueError("Identity mismatch")
            record = row(url,ident,title,currency,price,"fixed" if price is not None else kind)
            if ident in rows and rows[ident]!=record:
                conflicts.add(ident)
            rows[ident]=record
        except (ValueError,TypeError,AttributeError,ArithmeticError):
            rejected+=1
    for ident in conflicts:
        rows.pop(ident,None)
    return list(rows.values()), dict(cards=len(cards),parsed=len(rows),rejected=rejected,conflicts=len(conflicts),priced=sum(r["price"] is not None for r in rows.values()),offline_only=True)
