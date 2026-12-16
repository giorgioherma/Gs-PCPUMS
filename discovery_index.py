"""Incremental discovery bookkeeping. No retrieval, chronological ID assumptions or valuation."""
import argparse
import copy
import hashlib
import json
import re
from urllib.parse import urlsplit, urlunsplit
from pathlib import Path
from tracking import utc

SCHEMA = "discovery-index-v1"
SEED = "discovery-baseline-seed-v1"
# Only patterns observed in the archived public examples. Store country-local
# providers separately; globally shared item IDs use one provider namespace.
PATTERNS = (
    (r"(?:www\.)?bolha\.com", "bolha", r"-oglas-(\d+)/?$"),
    (r"(?:www\.)?njuskalo\.hr", "njuskalo", r"-oglas-(\d+)/?$"),
    (r"(?:www\.)?willhaben\.at", "willhaben", r"^/iad/kaufen-und-verkaufen/d/[^/]+-(\d+)/?$"),
    (r"(?:www\.)?kleinanzeigen\.de", "kleinanzeigen", r"^/s-anzeige/[^/]+/(\d+)-\d+-\d+/?$"),
    (r"(?:www\.)?ebay\.(?:de|it|fr|es|at|com|co\.uk|nl|ie|pl|be)", "ebay", r"^/itm/(?:[^/]+/)?(\d+)/?$"),
    (r"(?:www\.)?vinted\.(?:si|hr|de|it|fr|es|pl|at|cz|sk|nl|be|pt|ro|lt|fi|se|dk|com)", "vinted", r"^/items/(\d+)(?:-[^/]+)?/?$"),
    (r"(?:www\.)?subito\.it", "subito", r"-(\d+)\.htm$"),
    (r"pc\.bazos\.cz", "bazos-cz", r"^/inzerat/(\d+)/"),
    (r"pc\.bazos\.sk", "bazos-sk", r"^/inzerat/(\d+)/"),
    (r"(?:www\.)?slo-tech\.com", "slo-tech", r"^/forum/t(\d+)/?$"),
    (r"forum\.bug\.hr", "bug-hr", r"^/forum/topic/.+/(\d+)\.aspx$"),
    (r"(?:www\.)?facebook\.com", "facebook", r"^/marketplace/item/(\d+)/?$"),
    (r"(?:www\.)?allegrolokalnie\.pl", "allegro-lokalnie", None),
)
MATERIAL = {"title", "price", "currency", "description", "specs", "condition",
            "availability", "configuration", "terms", "image_revision", "category_hint", "price_admission"}
FINAL = {"evaluated", "excluded", "archived"}


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def text(v):
    if not isinstance(v, str) or not v.strip():
        raise ValueError("Nonempty text required")
    return v


def identity(url, supplied=None, proof=None):
    """Use observed IDs only. URL fallback preserves unknown query semantics."""
    u = urlsplit(text(url))
    if u.scheme not in {"http", "https"} or not u.hostname or u.username or u.password:
        raise ValueError("Public redacted HTTP(S) URL required")
    host = u.hostname.lower()
    # Do not strip arbitrary query params on unknown providers; they may be IDs.
    canonical = urlunsplit((u.scheme.lower(), u.netloc.lower(), u.path, u.query, ""))
    source, found = host, None
    # Only the positively observed Belgian native paths share this namespace.
    if re.fullmatch(r"(?:www\\.)?(?:2dehands|2ememain)\\.be", host):
        m = re.fullmatch(r"/v/[^/]+/[^/]+/(m\\d+)-[^/]+/?",u.path)
        if m:source,found="2dehands",m[1]
    for domain, family, pattern in PATTERNS:
        if re.fullmatch(domain, host):
            source = family
            m = re.search(pattern, u.path) if pattern else None
            if m:
                found = m[1]
            break
    if supplied is not None:
        text(supplied)
        if found is not None and found != supplied:
            raise ValueError("Conflicting observed provider identity")
        if found is None:
            text(proof)
        found = supplied
    key = json.dumps([source, "id" if found is not None else "url",
                      found if found is not None else canonical], separators=(",", ":"))
    return dict(key=key, source=source, listing_id=found, url=canonical)


def seal(body):
    return dict(body, revision=digest(body))


def material_revision(record):
    # Times and retrieval metadata are not changes. Unknown-age disagreements
    # are retained separately, and repeating them does not reopen a review.
    return digest({k: {x: f[x] for x in ("value", "alternatives")}
                   for k, f in record["fields"].items()})


def new_record(i):
    return dict(i, first_retrieved_utc=None, last_retrieved_utc=None,
                fields={}, evidence=[], state="pending", evaluation=None)


def initialize(seed=None):
    body = dict(schema=SCHEMA, records={}, scopes={}, last_cutoff=None)
    if seed is not None:
        if seed.get("schema") != SEED:
            raise ValueError("Unsupported baseline seed")
        body["seed_revision"] = text(seed["archive_revision"])
        for raw in seed["records"] + seed.get("url_only", []):
            i = identity(raw["url"], raw.get("listing_id"), "archived source identity")
            if i["source"] != raw["source"] or i["key"] in body["records"]:
                raise ValueError("Reconcile seed identity")
            r = new_record(i)
            r["evidence"] = sorted(set(raw["evidence"]))
            r["seeded"] = True
            r["material_revision"] = material_revision(r)
            body["records"][i["key"]] = r
    return seal(body)


def verify(state):
    body = {k:v for k,v in state.items() if k != "revision"}
    if body.get("schema") != SCHEMA or state.get("revision") != digest(body):
        raise ValueError("Invalid discovery index revision")
    for k,r in body["records"].items():
        if k != r["key"] or r["material_revision"] != material_revision(r):
            raise ValueError("Invalid discovery record")
        if r["state"] in FINAL and (not r["evaluation"] or
                                    r["evaluation"]["material_revision"] != r["material_revision"]):
            raise ValueError("Evaluation not bound to current material")
    return copy.deepcopy(body)


def scope_key(scope):
    if not isinstance(scope, dict) or set(scope) != {"source","query","category","filters","sort"}:
        raise ValueError("Explicit source/query/category/filter/sort scope required")
    text(scope["source"])
    return digest(scope)


# Price admission is a retrieval-time safeguard, not listing chronology. The
# listed sources have evidenced price-corroboration defects in prior revisions.
PRICE_GUARDED_SOURCES={"oglasnik.hr","www.oglasnik.hr","www.blocket.se","www.dba.dk","www.tori.fi"}

def observation_material(row, source):
    material=row.get("material", {})
    if not isinstance(material,dict) or set(material)-MATERIAL:
        raise ValueError("Unknown material fields")
    material=dict(material)
    if source in PRICE_GUARDED_SOURCES and material.get("price") is not None and "price_admission" not in material:
        material["price_admission"]="withheld"
    if "price_admission" in material:
        if material["price_admission"] not in ("withheld","corroborated"):
            raise ValueError("Invalid price admission")
        if material["price_admission"]=="corroborated" and (material.get("price") is None or not material.get("currency")):
            raise ValueError("Corroboration requires an explicit native price and currency")
    return material

def price_admitted(record):
    guard=record["fields"].get("price_admission")
    if guard is None:
        return record["source"] not in PRICE_GUARDED_SOURCES
    return guard["value"]=="corroborated" and not guard["alternatives"]

def observe(record, row, cutoff):
    retrieved = utc(row["retrieved_utc"])
    observed = utc(row["observed_utc"]) if row.get("observed_utc") else None
    if retrieved > cutoff or (observed is not None and observed > retrieved):
        raise ValueError("Future discovery evidence")
    ref = text(row["evidence"])
    if ref not in record["evidence"]:
        record["evidence"].append(ref)
    if record["first_retrieved_utc"] is None or retrieved < utc(record["first_retrieved_utc"]):
        record["first_retrieved_utc"] = row["retrieved_utc"]
    if record["last_retrieved_utc"] is None or retrieved > utc(record["last_retrieved_utc"]):
        record["last_retrieved_utc"] = row["retrieved_utc"]
    material = observation_material(row, record["source"])
    for k,value in material.items():
        if value is None:
            continue  # absent summary fields do not erase detailed review
        f = record["fields"].get(k)
        field_observed = retrieved if k=="price_admission" else observed
        field_time = row["retrieved_utc"] if k=="price_admission" else row.get("observed_utc")
        if f is None:
            record["fields"][k] = dict(value=value, observed_utc=field_time, alternatives=[])
            continue
        old = utc(f["observed_utc"]) if f["observed_utc"] else None
        if field_observed is not None and (old is None or field_observed > old):
            f.update(value=value, observed_utc=field_time, alternatives=[])
        elif field_observed is None or old == field_observed:
            if value != f["value"] and value not in f["alternatives"]:
                f["alternatives"].append(value)
                f["alternatives"].sort(key=digest)
        # A dated older observation is historical evidence, not a current edit.
    record["material_revision"] = material_revision(record)


def legacy_belgian_records(records):
    """Report only positively matched old Belgian host-keyed identities."""
    out={}
    for key,record in records.items():
        if not re.fullmatch(r"(?:www\.)?(?:2dehands|2ememain)\.be",record["source"]):
            continue
        i=identity(record["url"],record["listing_id"],"archived identity migration")
        if i["source"]=="2dehands":
            out[key]=i
    return out


def reconcile_belgian(state, expected_revision, proof):
    """Pure candidate migration; caller retains immutable original state and publishes
    only via existing guarded index/manifest machinery. Never merge NL storefronts.
    Any conflicting material remains reviewable; old evaluations cannot be reused.
    """
    if state["revision"]!=expected_revision:
        raise ValueError("Stale Belgian migration revision")
    text(proof)
    body=verify(state)
    records=body["records"]
    aliases=legacy_belgian_records(records)
    groups={}
    for old,i in aliases.items():
        groups.setdefault(i["key"],[]).append(old)
    for key,oldkeys in groups.items():
        oldkeys=sorted(oldkeys)
        allkeys=oldkeys+([key] if key in records else [])
        originals=[records[k] for k in allkeys]
        winner=max(originals,key=lambda r:(utc(r["last_retrieved_utc"]) if r["last_retrieved_utc"] else utc("1970-01-01T00:00:00Z"),r["url"]))
        i=identity(winner["url"],winner["listing_id"],proof)
        if i["key"]!=key:raise ValueError("Conflicting Belgian identity")
        merged=new_record(i)
        merged["evidence"]=sorted({proof}|{e for row in originals for e in row["evidence"]})
        merged["previous_identity_keys"]=sorted(set(oldkeys)|{k for row in originals for k in row.get("previous_identity_keys",[])})
        merged["alias_urls"]=sorted({row["url"] for row in originals}|{u for row in originals for u in row.get("alias_urls",[])})
        for name,fn in (("first_retrieved_utc",min),("last_retrieved_utc",max)):
            vals=[row[name] for row in originals if row[name] is not None]
            merged[name]=fn(vals,key=utc) if vals else None
        for field in sorted({f for row in originals for f in row["fields"]}):
            entries=[row["fields"][field] for row in originals if field in row["fields"]]
            primary=winner["fields"].get(field,entries[0])["value"]
            alternatives={digest(v):v for entry in entries for v in [entry["value"],*entry["alternatives"]] if v!=primary}
            times=[entry["observed_utc"] for entry in entries if entry["observed_utc"]]
            merged["fields"][field]=dict(value=copy.deepcopy(primary),alternatives=[copy.deepcopy(alternatives[k]) for k in sorted(alternatives)],observed_utc=None if alternatives or not times else max(times,key=utc))
        merged["material_revision"]=material_revision(merged)
        for old in allkeys:del records[old]
        records[key]=merged
    # The old host scopes remain historical; never inherit a cursor into the
    # newly shared scope. If it already exists, invalidate its boundary.
    if aliases:
        for checkpoint in body["scopes"].values():
            if checkpoint["scope"]["source"]=="2dehands":
                checkpoint["last_complete"]=None
    return dict(index=seal(body),rekeyed=len(aliases),canonical_groups=len(groups))


def advance(state, batch):
    """Pure staged update; caller publishes with expected previous revision."""
    body = verify(state)
    if batch["base_revision"] != state["revision"]:
        raise ValueError("Discovery base changed; reconcile before publishing")
    cutoff = utc(batch["cutoff"])
    if body["last_cutoff"] and cutoff < utc(body["last_cutoff"]):
        raise ValueError("Out-of-order discovery run")
    scope = batch["scope"]
    sk = scope_key(scope)
    status = batch["status"]
    if status not in {"complete", "partial", "failed"}:
        raise ValueError("Invalid traversal status")
    text(batch["proof"])
    recs = body["records"]
    if scope["source"]=="2dehands" and legacy_belgian_records(recs):
        raise ValueError("Reconcile legacy Belgian identities before shared scope collection")
    by_url = {}
    for r in recs.values():
        if r["listing_id"] is not None:
            by_url.setdefault((r["source"], r["url"]), []).append(r)
    counts = dict(observations=0, new=0, changed=0, unchanged=0, identity_resolved=0)
    # A URL-only lead can be promoted only if this exact public URL now has an
    # observed stable ID. A prior evaluation is invalidated, not silently copied.
    for row in batch["observations"]:
        i = identity(row["url"], row.get("listing_id"), row.get("identity_proof"))
        if i["source"] != scope["source"]:
            raise ValueError("Observation outside declared source scope")
        # A later URL-only observation of a resolved item must not recreate it.
        matching = by_url.get((i["source"], i["url"]), [])
        if len(matching) > 1 or (i["listing_id"] is not None and matching
                                and matching[0]["listing_id"] != i["listing_id"]):
            raise ValueError("Reconcile conflicting URL identities")
        if i["listing_id"] is None and matching:
            i = {k: matching[0][k] for k in ("key","source","listing_id","url")}
        k = i["key"]
        fallback = json.dumps([i["source"], "url", i["url"]], separators=(",", ":"))
        counts["observations"] += 1
        migrated = False
        if i["listing_id"] is not None and fallback in recs and fallback != k:
            old = recs.pop(fallback)
            if k not in recs:
                old.update(i)
                recs[k] = old
            else:
                r = recs[k]
                r["evidence"] = sorted(set(r["evidence"] + old["evidence"]))
                # Do not discard unresolved historical material at a merge.
                r.setdefault("prior_url_records", []).append(old)
            recs[k].update(state="pending", evaluation=None)
            migrated = True
            counts["identity_resolved"] += 1
        fresh = k not in recs
        if fresh:
            recs[k] = new_record(i)
        r = recs[k]
        if i["listing_id"] is not None and not matching:
            by_url.setdefault((i["source"], i["url"]), []).append(r)
        before = material_revision(r)
        observe(r, row, cutoff)
        if fresh:
            counts["new"] += 1
        elif migrated or before != r["material_revision"]:
            r.update(state="pending", evaluation=None)
            counts["changed"] += 1
        else:
            counts["unchanged"] += 1
    # Review acknowledgements are tied to the exact material state, never merely
    # a seen ID. A failed or partial traversal may still carry reviewed evidence.
    for ack in batch.get("evaluations", []):
        r = recs[ack["key"]]
        if ack["material_revision"] != r["material_revision"]:
            raise ValueError("Evaluation is for another listing revision")
        if ack["state"] not in FINAL | {"pending", "failed", "review_required"}:
            raise ValueError("Invalid evaluation state")
        text(ack["proof"])
        if ack["state"] == "evaluated":
            text(ack["valuation_revision"])
        r.update(state=ack["state"], evaluation=copy.deepcopy(ack))
    checkpoint = body["scopes"].setdefault(sk, dict(scope=scope, last_complete=None))
    checkpoint["last_attempt"] = dict(cutoff=batch["cutoff"], status=status, proof=batch["proof"])
    if status == "complete":
        # Cursor is a provider/scoped traversal artifact; never infer max ID.
        checkpoint["last_complete"] = dict(cutoff=batch["cutoff"], cursor=batch.get("cursor"),
                                           proof=batch["proof"])
    body["last_cutoff"] = batch["cutoff"]
    pending = [k for k,r in sorted(recs.items()) if r["state"] not in FINAL]
    return dict(index=seal(body), counts=counts, pending=pending,
                scope_checkpoint=copy.deepcopy(checkpoint))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("initialize")
    init.add_argument("seed", type=Path, nargs="?")
    run = sub.add_parser("advance")
    run.add_argument("index", type=Path)
    run.add_argument("batch", type=Path)
    args = parser.parse_args()
    def read(p):
        return json.loads(p.read_text(encoding="utf-8-sig"))
    result = initialize(read(args.seed) if args.seed else None) if args.action == "initialize" else advance(read(args.index),read(args.batch))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
