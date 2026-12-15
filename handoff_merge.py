"""Merge reviewed parallel handoffs without changing source chronology.

Pure input composition; the existing market, discovery and operational gates
remain authoritative. Selection conflicts require explicit review, never a
last-writer-wins policy. No Git, marketplace or cloud access.
"""
from copy import deepcopy
from tracking import utc
from lifecycle import replay
from scanners import market, verify, digest
from market_ledger import price_series
import discovery_index as di


def _event_key(row):
    return row["source"], row["listing_id"], utc(row["observed_utc"])


def merge_market(base, handoffs, cutoff, archive_revision):
    """Return full input, verified snapshot and reconciliation receipts.

    Each handoff is (immutable commit, normalized market delta). Sort by actual
    cutoff and commit, not by agent number or arrival order. Retain all distinct
    observations; exact retries are counted once. A competing selection is
    withheld, with both versions in the receipt, until explicitly reconciled.
    """
    end=utc(cutoff)
    if end<utc(base["cutoff"]):
        raise ValueError("Market cutoff regressed")
    original=market(base); verify(original)
    out=deepcopy(base)
    out.update(cutoff=cutoff,archive_revision=archive_revision)
    events={_event_key(e):e for e in out["observations"]}
    selected={s["item"]:s for s in out["selections"]}
    coverage={digest(c) for c in out["coverage"]}
    receipts=[]
    for commit,delta in sorted(handoffs,key=lambda h:(utc(h[1]["cutoff"]),h[0])):
        at=utc(delta["cutoff"])
        if at>end:
            raise ValueError("Future handoff")
        if not isinstance(commit,str) or len(commit)!=40 or any(c not in "0123456789abcdef" for c in commit):
            raise ValueError("Immutable handoff commit required")
        receipt=dict(commit=commit,new_observations=0,duplicate_observations=0,
                     new_selections=0,duplicate_selections=0,replaced_selections=0,
                     pending_selection_conflicts=[],new_coverage=0)
        for e in delta["observations"]:
            key=_event_key(e)
            if key[2]>at:
                raise ValueError("Observation after handoff cutoff")
            if key in events:
                if events[key]!=e:
                    raise ValueError("Conflicting simultaneous source observation: "+str(key[:2]))
                receipt["duplicate_observations"]+=1
                continue
            events[key]=deepcopy(e)
            out["observations"].append(events[key])
            receipt["new_observations"]+=1
        # A proposed replacement must match the exact currently reviewed selection.
        # It is accepted only from a handoff whose proposal was independently reviewed.
        # Callers pass approved replacements only; other proposals stay in staging.
        replaced=set()
        for row in delta.get("approved_selection_replacements",[]):
            item=row["item"]; prior=row["prior"]; proposed=row["proposed"]
            if item in replaced or prior["item"]!=item or proposed["item"]!=item:
                raise ValueError("Invalid replacement identity")
            if selected.get(item)!=prior:
                raise ValueError("Stale selection replacement: "+item)
            if prior["purpose"]!=proposed["purpose"] or utc(proposed["selected_utc"])>at:
                raise ValueError("Invalid replacement purpose or date")
            if not isinstance(row.get("review_proof"),str) or not row["review_proof"].strip():
                raise ValueError("Independent selection review required")
            selected[item]=deepcopy(proposed)
            replaced.add(item)
            receipt["replaced_selections"]+=1
        for row in delta.get("proposed_selection_replacements",[]):
            if row["item"] not in replaced:
                receipt["pending_selection_conflicts"].append(dict(reason="unreviewed replacement",proposal=deepcopy(row)))
        for s in delta["selections"]:
            item=s["item"]
            if utc(s["selected_utc"])>at:
                raise ValueError("Future selection")
            if item in selected:
                if s==selected[item]:
                    receipt["duplicate_selections"]+=1
                else:
                    receipt["pending_selection_conflicts"].append(dict(reason="competing selection",previous=deepcopy(selected[item]),proposal=deepcopy(s)))
                continue
            selected[item]=deepcopy(s)
            receipt["new_selections"]+=1
        for c in delta["coverage"]:
            key=digest(c)
            if key not in coverage:
                out["coverage"].append(deepcopy(c))
                coverage.add(key)
                receipt["new_coverage"]+=1
        receipts.append(receipt)
    out["selections"]=list(selected.values())
    replay(out["observations"],end)
    snapshot=market(out); verify(snapshot)
    before,after=price_series(original),price_series(snapshot)
    losses={k:{"previous":n,"current":after.get(k,0)}
            for k,n in before.items() if after.get(k,0)<n}
    # The caller must reconcile actual losses via existing market_ledger.stage.
    return dict(document=out,snapshot=snapshot,receipts=receipts,series_losses=losses)


def merge_discovery(index,handoffs):
    """Rebind partial discovery batches, preserving original cutoffs.

    Reject stale batches for explicit reconciliation. Never rewrite their
    collection time or move a successful checkpoint backward.
    """
    di.verify(index)
    work=deepcopy(index)
    ordered=[]
    for commit,batches in handoffs:
        for i,b in enumerate(batches):
            ordered.append((utc(b["cutoff"]),commit,i,b))
    receipts=[]; accepted=[]
    for _,commit,i,raw in sorted(ordered,key=lambda x:x[:3]):
        batch=deepcopy(raw)
        if batch.get("evaluations"):
            raise ValueError("Discovery handoff contains direct review acknowledgements")
        batch["base_revision"]=work["revision"]
        before=set(work["records"])
        work=di.advance(work,batch)["index"]
        receipts.append(dict(commit=commit,batch=i,observations=len(batch["observations"]),
                             new_ids=len(set(work["records"])-before),
                             status=batch["status"],revision=work["revision"]))
        accepted.append(batch)
    di.verify(work)
    return dict(index=work,batches=accepted,receipts=receipts)
