"""Owner-supplied local capture intake for the common scanner.

This is not a network transport: it does not open a browser, log in, retry a
denial, download a URL or mark a source live-qualified. Capture times are
explicit and distinct from scan time. No raw HTML is persisted by this module.
"""
import json
from pathlib import Path
from datetime import datetime, timezone
import acquisition_hourly_scope as scope
from acquisition_hourly_readers import MAX_BODY_BYTES, read_saved


def manifest(path):
    path = Path(path)
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, dict):
        raise ValueError("Capture manifest must map source IDs to captures")
    result = {}
    for source, raw in entries.items():
        if source not in scope.marketplace_ids():
            raise ValueError("Unknown or excluded capture source")
        records = raw if isinstance(raw, list) else [raw]
        if not records:
            raise ValueError("Empty capture group")
        result[source] = []
        for record in records:
            if not isinstance(record, dict) or set(record) - {"file", "captured_at_utc", "route"}:
                raise ValueError("Invalid capture entry")
            file = Path(record["file"])
            if not file.is_absolute():
                file = path.parent / file
            at = record["captured_at_utc"]
            if not isinstance(at, str) or not at.endswith("Z"):
                raise ValueError("Expected UTC capture timestamp")
            captured = datetime.fromisoformat(at[:-1] + "+00:00")
            if captured > datetime.now(timezone.utc):
                raise ValueError("Future capture timestamp")
            if source == "ebay":
                import acquisition_ebay_capture as ebay
                if record.get("route") not in ebay.ROUTES:
                    raise ValueError("Select an evidenced eBay route key")
            elif record.get("route") is not None:
                raise ValueError("Route overrides are not supported")
            result[source].append(dict(file=file, captured_at_utc=at, route=record.get("route")))
    return result


def scan_capture(source, records, at):
    """Same listing output as live scan; snapshot provenance stays explicit."""
    rows, scopes, errors = [], [], []
    for record in records:
        try:
            with record["file"].open("rb") as f:
                data = f.read(MAX_BODY_BYTES + 1)
            if source == "ebay" and record.get("route"):
                import acquisition_ebay_capture as ebay
                extracted = ebay.extract(data, record["route"], at, record["captured_at_utc"])
            else:
                extracted = read_saved(source, data, record["captured_at_utc"])
            for row in extracted["listings"]:
                rows.append(dict(row, captured_at_utc=record["captured_at_utc"],
                                 input_kind="owner_capture"))
            scopes.append(dict(route=record.get("route"), captured_at_utc=record["captured_at_utc"],
                               stats=extracted["stats"]))
        except Exception as ex:
            # One bad local capture must not hide independent inputs. This
            # handler intentionally emits only the exception class, not paths.
            errors.append(type(ex).__name__)
    return dict(source=source, at_utc=at, status="capture_partial" if rows and errors else
                "capture_observed" if rows else "capture_failed" if errors else "capture_no_parsed_listings",
                input_kind="owner_capture", live_verified=False, listings=rows,
                capture_count=len(records), scopes=scopes, capture_errors=errors)
