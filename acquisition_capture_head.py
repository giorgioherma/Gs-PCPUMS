"""One-shot route registry for every saved-page reader.

A configured route is not permission or successful live access. Non-held
sources receive one ordinary direct category diagnostic, using strict robots
validation, bounded original bytes and the existing parser. No retry,
redirect, session replay, browser impersonation or recurring activation.
Sources with an existing method hold retain that hold. eBay's configured
HTML routes are retained for capture intake; live access uses optional Browse.
"""
from urllib.parse import urlsplit
import acquisition_browser_catalogs as catalogs
import acquisition_browser_heads as heads
import acquisition_browser_remaining as remaining
import acquisition_browser_recovery as recovery
import acquisition_browser_rendered as rendered
import acquisition_browser_round5 as round5
import acquisition_hourly_scope as scope
import acquisition_bolha_head as bolha
from eu_sources import profile

# Exact public category URLs already evidenced by source-local readers.
ROUTES = {}
for module in (catalogs, heads, remaining, recovery, rendered, round5):
    for source, value in module.ROUTES.items():
        if source in scope.marketplace_ids() and source not in scope.diagnostic_candidates():
            if source in ROUTES:
                raise ValueError("Duplicate capture route")
            ROUTES[source] = value[0] if isinstance(value, tuple) else value
ROUTES["bolha"] = bolha.ENTRY
# Browser location fragment isn't transmitted by HTTP; use the independently
# researched public computer category instead of pretending it filters results.
ROUTES["andele-mandele"] = "https://www.andelemandele.lv/perles/tehnika/datori/"

# Explicit route inventory, based on the 10 supplied owner captures and
# the same query parameters for the three not-yet-tested auction locales.
EBAY_SLUGS = {
    "de": ("Computer-Komponenten/175673/bn_1618755", "Desktops-All-in-One-PCs/171957/bn_1618744"),
    "es": ("Componentes-y-piezas-de-ordenador/175673/bn_16553734", "Ordenadores-de-sobremesa/171957/bn_16553696"),
    "fr": ("Composants-et-pieces-pour-ordinateur/175673/bn_16550111", "PC-de-bureau-et-tout-en-un/171957/bn_16550147"),
    "it": ("Componenti-e-parti-per-prodotti-informatici/175673/bn_16546704", "Computer-desktop/171957/bn_16546649"),
}
EBAY_ROUTES = {}
for country, (components, desktops) in EBAY_SLUGS.items():
    host = "https://www.ebay." + country + "/b/"
    EBAY_ROUTES[country+"-components"] = host+components+"?_sop=10&mag=1&rt=nc"
    EBAY_ROUTES[country+"-desktops"] = host+desktops+"?_sop=10&mag=1&rt=nc"
    EBAY_ROUTES[country+"-auctions"] = host+components+"?LH_Auction=1&_sop=1&mag=1&rt=nc"
for kind, category in (("components","175673"),("desktops","171957"),("auctions","175673")):
    EBAY_ROUTES["pl-"+kind] = ("https://www.ebay.pl/sch/i.html?_fsrp=1&_sacat="+category+
                              ("&LH_Auction=1&_sop=1" if kind=="auctions" else "&_sop=10"))

CANDIDATES = frozenset(source for source in ROUTES
                       if source != "ebay" and not profile(source)["method_hold"])


def _checked(url):
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("Unsafe route")
    return url


def describe(source):
    """Show the actual configured root even when the network gate is closed."""
    if source not in ROUTES:
        raise ValueError("Unknown capture route")
    hold = profile(source)["method_hold"]
    routes = EBAY_ROUTES if source == "ebay" else {"category": ROUTES[source]}
    result = dict(route_count=len(routes), public_routes={k:_checked(v) for k,v in routes.items()})
    if hold:
        result["access_gate"] = hold["reason"]
    elif source == "ebay":
        result["access_gate"] = "Optional official Browse API; HTML capture routes are not enabled for live access"
    else:
        result["access_gate"] = "strict_policy_one_shot"
    return result


def prepare(source):
    if source not in CANDIDATES or profile(source)["method_hold"]:
        raise ValueError("Not an approved diagnostic candidate")
    return dict(source_id=source,entry=_checked(ROUTES[source]),input_kind="html")
