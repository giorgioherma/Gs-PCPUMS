"""Replay reviewed, append-only listing observations. No network or inferred sales."""
import argparse
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from tracking import euros, utc
from resale import EU

STATES = {"active", "expired", "withdrawn", "sold_unknown", "unresolved",
          "fetch_failed", "verified_sale"}
REQUIRED = ("item", "source", "listing_id", "url", "origin", "kind",
            "observed_utc", "status", "evidence")


def text(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip() or value.lower() == "unknown":
        raise ValueError(f"Missing {key}")
    return value


def validate(row):
    for key in REQUIRED:
        if key != "origin":
            text(row, key)
    if row["origin"] not in EU | {"unknown"} or row["kind"] not in {"component", "desktop", "bundle"}:
        raise ValueError("Invalid origin or kind")
    stamp = utc(row["observed_utc"])
    status = row["status"]
    if status not in STATES:
        raise ValueError("Invalid status")
    if row.get("posted_utc") and utc(row["posted_utc"]) > stamp:
        raise ValueError("Future posting time")
    if status == "active":
        if row.get("ask_eur") not in (None, ""):
            euros(text(row, "ask_eur"))
    elif row.get("ask_eur") not in (None, ""):
        raise ValueError("Only active checks carry an ask; preserve earlier asks")
    if status == "verified_sale":
        euros(text(row, "paid_eur"))
        text(row, "proof")
        if row.get("sold") and date.fromisoformat(row["sold"]) > stamp.date():
            raise ValueError("Future sale date")
    elif row.get("paid_eur") not in (None, "") or row.get("sold"):
        raise ValueError("Unverified payment or sale date")
    return stamp


def replay(rows, cutoff):
    """Deduplicate identical retries and retain source-specific observations."""
    events = {}
    aliases = {}
    identity = {}
    for row in rows:
        stamp = utc(row["observed_utc"])
        if stamp > cutoff:
            continue
        validate(row)
        key = (row["source"], row["listing_id"])
        item = row["item"]
        if aliases.setdefault(key, item) != item:
            raise ValueError("Reconcile disputed alias")
        # A reviewed correction must be reconciled explicitly, not silently merged.
        if identity.setdefault(item, (row["origin"], row["kind"])) != (row["origin"], row["kind"]):
            raise ValueError("Reconcile disputed origin or kind")
        if row.get("link_proof"):
            text(row, "link_proof")
        if events.setdefault((key, stamp), row) != row:
            raise ValueError("Conflicting simultaneous source observations")
    histories = defaultdict(list)
    for (key, stamp), row in sorted(events.items(), key=lambda e: (e[0][1], e[0][0])):
        histories[row["item"]].append((key, stamp, row))
    items, followups = [], []
    for item, history in sorted(histories.items()):
        sources = defaultdict(list)
        for key, stamp, row in history:
            sources[key].append((stamp, row))
        # One original source may lack a link reference; every additional alias
        # requires reviewed evidence on its first sighting.
        unlinked = [key for key, h in sources.items() if not h[0][1].get("link_proof")]
        if len(unlinked) > 1:
            raise ValueError("Additional aliases require reviewed link evidence")
        source_states, sales = [], []
        for key, h in sorted(sources.items()):
            checked = [(t, r) for t, r in h if r["status"] != "fetch_failed"]
            active = [(t, r) for t, r in checked if r["status"] == "active" and r.get("ask_eur")]
            sales.extend((t, r) for t, r in checked if r["status"] == "verified_sale")
            changes = []
            for t, r in active:
                if not changes or euros(r["ask_eur"]) != euros(changes[-1]["ask_eur"]):
                    changes.append({"observed_utc": r["observed_utc"], "ask_eur": r["ask_eur"]})
            last = checked[-1][1] if checked else None
            attempt = h[-1][1]
            state = dict(source=key[0], listing_id=key[1], url=attempt["url"],
                         first_seen=h[0][1]["observed_utc"], last_attempt=attempt["observed_utc"],
                         last_attempt_status=attempt["status"],
                         last_success=last, ask_history=changes,
                         failures=sum(r["status"] == "fetch_failed" for _, r in h))
            source_states.append(state)
        amounts = {euros(r["paid_eur"]) for _, r in sales}
        known_sale_dates = {r["sold"] for _, r in sales if r.get("sold")}
        first_sale = min((t for t, _ in sales), default=None)
        conflict = len(amounts) > 1 or len(known_sale_dates) > 1 or bool(first_sale and any(
            t >= first_sale and r["status"] == "active" for _, t, r in history))
        successful = [r for _, _, r in history if r["status"] != "fetch_failed"]
        if conflict:
            status = "review_required"
        elif sales:
            status = "verified_sale"
        elif successful:
            # Cross-post states are source-specific; use newest observation only
            # when all latest successful source states agree.
            states = {s["last_success"]["status"] for s in source_states if s["last_success"]}
            status = next(iter(states)) if len(states) == 1 else "review_required"
        else:
            status = "unresolved"
        for state in source_states:
            last = state["last_success"]
            if status != "verified_sale" and (status == "review_required" or not last
                    or state["last_attempt_status"] == "fetch_failed"
                    or last["status"] != "withdrawn"):
                followups.append(dict(item=item, source=state["source"],
                                      listing_id=state["listing_id"], url=state["url"],
                                      last_attempt=state["last_attempt"],
                                      reason="conflict" if status == "review_required"
                                      else state["last_attempt_status"]))
        items.append(dict(item=item, origin=identity[item][0], kind=identity[item][1],
                          status=status, first_seen=history[0][2]["observed_utc"],
                          last_success_utc=successful[-1]["observed_utc"] if successful else None,
                          failed_refresh=any(s["last_attempt_status"] == "fetch_failed" for s in source_states),
                          observed_events=len(history), sources=source_states,
                          verified_payment=max(sales, key=lambda x: (bool(x[1].get("sold")), x[0]))[1]
                          if status == "verified_sale" else None,
                          history=[r for _, _, r in history]))
    followups.sort(key=lambda r: (utc(r["last_attempt"]), r["source"], r["listing_id"]))
    return dict(cutoff=cutoff.isoformat(), unique_items=len(items),
                unique_source_ids=len(aliases), observations=len(events),
                items=items, followups=followups)



def sale_outcomes(state, selections):
    """Report observed outcomes independently of price/cohort admission.

    Counts describe unique tracked items as of replay cutoff, not sales during
    a period or live marketplace inventory. Targeted/unselected items never
    enter the prospectively selected ordinary denominator.
    """
    groups = {}
    records = []
    for item in state["items"]:
        purpose = selections.get(item["item"], {}).get("purpose", "unselected")
        key = (purpose, item["origin"], item["kind"])
        bucket = groups.setdefault(key, dict(purpose=purpose, origin=item["origin"],
                            kind=item["kind"], tracked=0, states={}, marker_seen=0,
                            verified_payment=0, verified_payment_dated=0,
                            failed_refresh=0))
        bucket["tracked"] += 1
        status = item["status"]
        bucket["states"][status] = bucket["states"].get(status, 0) + 1
        markers = [e for e in item["history"] if e["status"] == "sold_unknown"]
        first = markers[0] if markers else None
        payment = item["verified_payment"]
        bucket["marker_seen"] += bool(first)
        bucket["verified_payment"] += bool(payment)
        bucket["verified_payment_dated"] += bool(payment and payment.get("sold"))
        bucket["failed_refresh"] += item["failed_refresh"]
        records.append(dict(item=item["item"], purpose=purpose, origin=item["origin"],
                            kind=item["kind"], observed_status=status,
                            failed_refresh=item["failed_refresh"],
                            first_marker_observed_utc=first["observed_utc"] if first else None,
                            marker_evidence=first["evidence"] if first else None,
                            payment_observed_utc=payment["observed_utc"] if payment else None,
                            paid_eur=payment["paid_eur"] if payment else None,
                            sale_date=payment.get("sold") or None if payment else None,
                            payment_proof=payment["proof"] if payment else None))
    return dict(basis="tracked items at cutoff; not period sales or live inventory",
                groups=[groups[k] for k in sorted(groups)], items=records)


def read(paths):
    for path in paths:
        with path.open(encoding="utf-8-sig") as stream:
            for number, line in enumerate(stream, 1):
                if line.strip():
                    try:
                        yield json.loads(line)
                    except ValueError as exc:
                        raise ValueError(f"{path}:{number}: invalid JSON") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Private archive or JSONL file")
    parser.add_argument("cutoff", type=utc)
    args = parser.parse_args()
    paths = (sorted(args.archive.glob("listings/*/*/*/*-lifecycle.jsonl"))
             if args.archive.is_dir() else [args.archive])
    print(json.dumps(replay(read(paths), args.cutoff), indent=2))
