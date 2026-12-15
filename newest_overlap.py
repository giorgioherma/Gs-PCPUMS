"""Shared newest-first traversal planner for qualified source page receipts.

No network adapter, no inferred source access or ordering guarantees. Existing
hybrid index metadata supplies the previous successful scoped cursor; the
disk lookup supplies observed-only discovery classification. Caller publishes
the resulting batch with the existing discovery/operational revision lease.
"""
import discovery_index as di
import hybrid_storage as hs

SCHEMA = "newest-overlap-v1"


def collect(manifest, get, lookup, scope, config, pages, cutoff, overlap_pages=1):
    m = hs.verify_manifest(manifest)
    if lookup.revision() != manifest["revision"]:
        raise ValueError("Lookup not pinned to source manifest")
    sk = di.scope_key(scope)
    end = di.utc(cutoff)
    if type(overlap_pages) is not int or overlap_pages < 1:
        raise ValueError("Require positive overlap page count")
    if (config.get("mode") != "newest_overlap" or
            type(config.get("qualified")) is not bool):
        raise ValueError("Explicit newest-overlap qualification required")
    prospective = config.get("start_from_head", False)
    if type(prospective) is not bool:
        raise ValueError("Explicit start_from_head boolean required")
    windowed = config.get("windowed_feed", False)
    if type(windowed) is not bool or (windowed and not prospective):
        raise ValueError("Windowed feed requires prospective mode")
    di.text(config["proof"])
    config_revision = di.digest(config)
    meta = hs.read_object(m["objects"]["index/meta"],get)
    if meta.get("revision") != m["index_revision"] or "records" in meta:
        raise ValueError("Index metadata mismatch")
    if meta.get("last_cutoff") and end < di.utc(meta["last_cutoff"]):
        raise ValueError("Out-of-order collection")
    previous = meta["scopes"].get(sk,{}).get("last_complete")
    prior = previous.get("cursor") if previous else None
    if (not isinstance(prior,dict) or prior.get("schema") != SCHEMA or
            prior.get("source_config_revision") != config_revision):
        prior = None
    anchors = set(prior["recent_ordered_identities"]) if prior else set()
    observations, receipts, head, leading = [], [], [], []
    expected_cursor = None
    used_cursors = set()
    reached = False
    clean = 0
    after_anchor = 0
    status, reason = "partial", "input_ended_before_boundary"
    feed_high = None
    for page in pages:
        if page.get("scope") != scope:
            raise ValueError("Page outside pinned source scope")
        if page.get("request_cursor") != expected_cursor or di.digest(expected_cursor) in used_cursors:
            reason = "cursor_gap_or_cycle"
            break
        used_cursors.add(di.digest(expected_cursor))
        di.text(page["proof"])
        if page["status"] not in {"complete","partial","failed"}:
            raise ValueError("Invalid page status")
        if type(page.get("exhausted")) is not bool:
            raise ValueError("Explicit page exhaustion flag required")
        if page["exhausted"] and page.get("next_cursor") is not None:
            raise ValueError("Exhausted page cannot have continuation")
        rows = page["observations"]
        keys = []
        for row in rows:
            i = di.identity(row["url"],row.get("listing_id"),row.get("identity_proof"))
            if i["source"] != scope["source"] or di.utc(row["retrieved_utc"]) > end:
                raise ValueError("Observation outside scope/cutoff")
            keys.append(i["key"])
        promoted = set(page.get("promoted_keys",[]))
        if not promoted <= set(keys):
            raise ValueError("Promotion marker not bound to page identity")
        plan = lookup.plan(rows,manifest["revision"])
        unseen = sum(v in {"new","identity_review"} for v in plan["work"].values())
        was_reached = reached
        if prospective and prior is not None and not was_reached:
            for row, key in zip(rows, keys):
                if key in promoted:
                    continue
                if key in anchors:
                    break
                leading.append(row)
        reached = reached or bool(anchors.intersection(set(keys)-promoted))
        if not head and page["status"] == "complete":
            head = list(dict.fromkeys(k for k in keys if k not in promoted))
        observations.extend(rows)
        receipts.append(dict(request_cursor=expected_cursor,next_cursor=page.get("next_cursor"),
            proof=page["proof"],status=page["status"],exhausted=page["exhausted"],
            ordered_keys_digest=di.digest(keys),rows=len(rows),unseen=unseen,
            changed=sum(v=="changed" for v in plan["work"].values()),
            anchor_reached=reached))
        if windowed and page["status"] == "complete":
            if expected_cursor is not None or page["next_cursor"] is not None or promoted or not rows or len(set(keys))!=len(keys):
                reason="invalid_feed_window"
                break
            dates=[di.utc(r["feed_event_utc"]) for r in rows if r.get("feed_event_utc")]
            if len(dates)!=len(rows) or any(t>end for t in dates) or any(a<b for a,b in zip(dates,dates[1:])):
                reason="invalid_feed_event_dates"
                break
            feed_high=rows[0]["feed_event_utc"]
            if config["qualified"] and prior is not None:
                old_high=di.utc(prior["feed_event_high_watermark"])
                if not reached or dates[0]<old_high:
                    reason="feed_window_gap_or_regression"
                else:
                    # Full-window comparison catches equal-time insertions after an old ID.
                    # Old tail spill-in is excluded; these are events, not original publication.
                    leading=[row for row,k,date in zip(rows,keys,dates) if k not in anchors and date>=old_high]
                    status,reason="complete","qualified_feed_window_overlap"
                break
        if page["status"] != "complete":
            status = "partial" if observations else "failed"
            reason = "page_"+page["status"]
            break
        # The anchor page is never itself counted as overlap.
        if was_reached and reached and unseen == 0:
            clean += 1
        else:
            clean = 0
        after_anchor = after_anchor + 1 if was_reached and reached else 0
        # A prospective source starts at its current head, not at the end of
        # the historical inventory. Qualification must support the head and
        # bounded overlap semantics. First sightings are not publication events.
        if prospective and prior is None:
            if config["qualified"] and previous is None and (head or page["exhausted"]):
                status, reason = "complete", "qualified_head_start_no_historical_coverage"
            else:
                reason = "head_start_requires_qualified_boundary_or_reconciliation"
            break
        if config["qualified"]:
            if page["exhausted"]:
                if prospective and prior is not None and anchors and not reached:
                    reason = "prior_boundary_missing"
                else:
                    status,reason = "complete","qualified_scope_exhausted"
                break
            if prior is not None and reached and clean >= overlap_pages:
                status,reason = "complete","previous_boundary_plus_clean_overlap"
                break
            if prospective and prior is not None and reached and after_anchor >= overlap_pages:
                # Unknown rows beyond the old head may predate activation.
                # Preserve them as first sightings, not proof of new publication.
                # This is bounded overlap, not exhaustive historical coverage.
                status,reason = "complete","previous_boundary_plus_bounded_prospective_overlap"
                break
            if prospective and prior is not None and not anchors and head:
                status,reason = "complete","previous_empty_head_current_head"
                break
        if page["exhausted"]:
            reason = "unqualified_scope"
            break
        expected_cursor = page.get("next_cursor")
        if expected_cursor is None:
            reason = "missing_continuation"
            break
    if not config["qualified"] and status != "failed":
        status = "partial"
        reason = "unqualified_scope"
    # A qualified prospective run keeps only the checkpoint at activation.
    # Later successful polls admit unseen/materially changed leading rows before
    # the first old non-promoted anchor. Overlap is verification, not acquisition.
    # Partial qualified polls never consume the pending boundary.
    # Unqualified input remains an explicitly partial evidence/diagnostic path.
    observed_rows = len(observations)
    if prospective and config["qualified"]:
        if status != "complete" or prior is None:
            observations = []
        else:
            work = lookup.plan(leading,manifest["revision"])["work"]
            observations = []
            emitted = set()
            for row in leading:
                key = di.identity(row["url"],row.get("listing_id"),row.get("identity_proof"))["key"]
                if key in work and key not in emitted:
                    observations.append(row)
                    emitted.add(key)
    proof = dict(schema=SCHEMA,scope_revision=sk,source_config_revision=config_revision,
                 base_index_revision=m["index_revision"],cutoff=cutoff,
                 status=status,reason=reason,page_receipts=receipts,
                 overlap_pages=overlap_pages,clean_overlap_pages=clean,
                 prospective_only=prospective,
                 head_start_only=reason == "qualified_head_start_no_historical_coverage",
                 after_anchor_pages=after_anchor,observed_rows=observed_rows,
                 admitted_rows=len(observations))
    batch = dict(base_revision=m["index_revision"],scope=scope,cutoff=cutoff,
                 status=status,proof="newest-overlap receipt sha256:"+di.digest(proof),
                 observations=observations)
    if status == "complete":
        batch["cursor"] = dict(schema=SCHEMA,source_config_revision=config_revision,
            head_listing_key=head[0] if head else None,recent_ordered_identities=head,
            coverage_reason=reason,receipt_revision=di.digest(proof))
        if windowed:
            batch["cursor"]["feed_event_high_watermark"]=feed_high
    return dict(batch=batch,receipt=proof,plan=lookup.plan(observations,manifest["revision"]))
