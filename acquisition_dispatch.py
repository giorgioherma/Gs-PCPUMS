"""Offline dispatch of partial EU adapters and explicit browser-evidenced diagnostic candidates.

Caller supplies one permitted current-head response and evidence. This module
does not fetch, schedule, publish, qualify chronology or activate any source.
"""
import importlib
from urllib.parse import urlsplit
import discovery_index as di
from eu_sources import profile

# Explicit selection from the integrated country receipts; no candidate-only
# parsers, denied routes, method holds, or owner-deferred sources.
_ADAPTERS = {}
def _register(module, sources, mode="source"):
    for source in sources.split():
        if source in _ADAPTERS:
            raise ValueError("Duplicate dispatcher source")
        _ADAPTERS[source]=(module,mode)

_register("acquisition_c01_bug_hr","bug-hr","single")
_register("acquisition_c01_oglasnik","oglasnik","single")
_register("acquisition_c01_slo_tech","slo-tech","single")
_register("acquisition_c02_native","hood")
_register("acquisition_benelux","2dehands 2ememain marktplaats")
_register("acquisition_c04_heads","olux paruvendu vavato")
_register("acquisition_lokalnie","allegro-lokalnie","single")
_register("acquisition_bazos","bazos-cz bazos-sk","rss")
_register("acquisition_regional","hyperinzerce sprzedajemy bazar-bg")
_register("acquisition_bazar_sk","bazar-sk","single")
# Browser-tested candidates only; strict local access qualification still required.
from acquisition_browser_heads import LOCAL_CANDIDATES
_register("acquisition_browser_heads"," ".join(LOCAL_CANDIDATES))
_register("acquisition_c05_lento","lento","multi")
_register("acquisition_olx","olx-pl olx-pt olx-bg olx-ro","olx")
_register("acquisition_regional_more","custojusto donedeal")
_register("acquisition_nordic","blocket dba tori")
_register("acquisition_c07_guloggratis","guloggratis","single")
_register("acquisition_c07_huuto","huuto","single")
_register("acquisition_c07_sweclockers","sweclockers","single")
_register("acquisition_techbbs","techbbs","single")
_register("acquisition_c08_ss","ss-com","single")
_register("acquisition_c09_heads","lajumate okazii vendora")

def sources():
    return tuple(sorted(_ADAPTERS))

def prepare(source, scope_kind=None):
    """Only the existing adapter's default tested scope; no arbitrary URLs."""
    if scope_kind is not None and (source != "bazar-sk" or scope_kind != "desktop"):
        raise ValueError("Unsupported explicit alternate scope")
    if source not in _ADAPTERS:
        raise ValueError("No live-tested partial adapter")
    p=profile(source)
    if not p or p["method_hold"] or p["enabled"] or p["operational_ordering_qualified"]:
        raise ValueError("Source unavailable for partial diagnostics")
    name,mode=_ADAPTERS[source]
    module=importlib.import_module(name)
    if mode=="rss":
        route=module.routes(source,"gpu")
        entry,scope,config=route["feed"],route["feed_scope"],route["feed_config"]
    else:
        route=(module.route("desktop") if scope_kind=="desktop" else module.route() if mode in ("single","multi") else
               module.route(source,newest=True) if mode=="olx" else module.route(source))
        entry=route["entry"]
        if source=="bug-hr":
            from acquisition.bug_hr import scope as board_scope
            scope,config=board_scope(route),route["ordering"]
        else:
            scope,config=route["scope"],route["config"]
    u=urlsplit(entry)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("Invalid diagnostic route")
    di.scope_key(scope)
    if config["qualified"] is not False:
        raise ValueError("Unexpected qualification")
    plan=dict(source=source,entry=entry,scope=scope,config=config,
                input_kind="rss" if mode=="rss" else "html",
                enabled=False,route=route)
    if scope_kind is not None:plan["scope_kind"]=scope_kind
    return plan

def parse(plan,body,stamp,proof):
    """Normalize one supplied response; never certify a traversal boundary."""
    if plan!=prepare(plan["source"],plan.get("scope_kind")):
        raise ValueError("Diagnostic plan does not match pinned route")
    di.utc(stamp)
    di.text(proof)
    if not isinstance(body,bytes) or not body or len(body)>8_000_000:
        raise ValueError("Expected bounded response bytes")
    source=plan["source"]
    name,mode=_ADAPTERS[source]
    module=importlib.import_module(name)
    route=plan["route"]
    if mode=="rss":
        result,stats=module.feed_page(module.feed_identities(body,route,stamp),route,stamp,proof)
    elif mode=="multi":
        result,stats=module.extract_pages(body.decode("utf-8-sig"),route,stamp,proof)
    else:
        result,stats=module.extract(body.decode("utf-8-sig"),route,stamp,proof)
    pages=result if isinstance(result,list) else [result]
    seen=set()
    for page in pages:
        scope=page["scope"]
        if mode=="multi":
            if dict(scope,source=plan["scope"]["source"])!=plan["scope"]:
                raise ValueError("Unexpected multi-host scope")
        elif scope!=plan["scope"]:
            raise ValueError("Unexpected parsed scope")
        di.scope_key(scope)
        keys=set()
        for row in page["observations"]:
            identity=di.identity(row["url"],row.get("listing_id"),row.get("identity_proof"))
            if identity["source"]!=scope["source"] or identity["key"] in seen or row["retrieved_utc"]!=stamp:
                raise ValueError("Conflicting diagnostic identity or time")
            if mode=="multi" and not identity["source"].endswith(".lento.pl"):
                raise ValueError("Unexpected Lento namespace")
            keys.add(identity["key"])
            seen.add(identity["key"])
        if not set(page["promoted_keys"])<=keys:
            raise ValueError("Unbound promotion flag")
        # A shape-complete response is not a chronology-qualified traversal.
        page.update(status="partial",next_cursor=None,exhausted=False)
    out=dict(source=source,pages=pages,stats=stats,ordering_qualified=False,
                enabled=False,parsed=len(seen))
    if "scope_kind" in plan:out["scope_kind"]=plan["scope_kind"]
    return out
