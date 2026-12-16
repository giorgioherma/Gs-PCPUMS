"""Stage first-seen current-head observations for existing discovery/valuation filters.

Pure in-memory adapter: no network, persistent writes, cursor qualification,
automatic activation or publication. Uses discovery_index.advance directly,
including price provenance and globally reconciled stable listing identities.
"""
import discovery_index as di
import acquisition_dispatch as dispatch

SCHEMA = "first-sighting-admission-v1"


def stage(index, parsed, cutoff):
    """Pass all new identities to downstream filters, independent of ad age.

    A source adapter's explicit partial status remains partial. Existing
    discovery_index records and scope checkpoints are preserved and staged
    deterministically by the existing index engine.
    """
    di.verify(index)
    if not isinstance(parsed, dict) or parsed.get("enabled") is not False or parsed.get("ordering_qualified") is not False:
        raise ValueError("Only disabled/unqualified current-head observations")
    source = parsed.get("source")
    if source not in dispatch.sources():
        raise ValueError("Unregistered source")
    plan = dispatch.prepare(source, parsed.get("scope_kind"))
    pages = parsed.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("No current-head observations")
    di.utc(cutoff)
    seen = set()
    changed = []
    current = index
    new_keys = []
    promoted_new = []
    for page in pages:
        scope = page.get("scope")
        di.scope_key(scope)
        if page.get("status") != "partial" or page.get("exhausted") is not False or page.get("next_cursor") is not None:
            raise ValueError("Diagnostic page may not be a completed traversal")
        if scope != plan["scope"]:
            # The Lento adapter's validated host-local scopes differ per host.
            if source != "lento" or dict(scope, source=plan["scope"]["source"]) != plan["scope"] or not scope["source"].endswith(".lento.pl"):
                raise ValueError("Source scope is not a pinned diagnostic route")
        if not isinstance(page.get("observations"), list):
            raise ValueError("Missing parsed observations")
        promoted = set(page.get("promoted_keys", ()))
        if not promoted <= {di.identity(r["url"], r.get("listing_id"), r.get("identity_proof"))["key"]
                           for r in page["observations"]}:
            raise ValueError("Unbound promoted IDs")
        for r in page["observations"]:
            native = di.identity(r["url"], r.get("listing_id"), r.get("identity_proof"))
            if native["key"] in seen or native["source"] != scope["source"] or di.utc(r["retrieved_utc"]) > di.utc(cutoff):
                raise ValueError("Duplicated, foreign or future observation")
            seen.add(native["key"])
        previous_keys = set(current["records"])
        submitted = dict(base_revision=current["revision"], scope=scope,
                         cutoff=cutoff, status="partial",
                         proof=di.text(page["proof"]),
                         observations=page["observations"])
        advanced = di.advance(current, submitted)
        current = advanced["index"]
        fresh = set(current["records"]) - previous_keys
        new_keys.extend(sorted(fresh))
        promoted_new.extend(sorted(k for k in fresh if k in promoted))
        changed.append(advanced["counts"])
    return dict(schema=SCHEMA, source=source,
                base_revision=index["revision"],
                candidate_index=current,
                screening_keys=sorted(new_keys),
                screening_count=len(new_keys),
                promoted_screening_keys=sorted(promoted_new),
                price_unknown_count=sum(not di.price_admitted(current["records"][k])
                                        or "price" not in current["records"][k]["fields"]
                                        or "currency" not in current["records"][k]["fields"]
                                        for k in new_keys),
                page_counts=changed,
                original_publication_verified=False,
                chronology_required_for_screening=False,
                production_published=False,
                cursor_qualified=False)
