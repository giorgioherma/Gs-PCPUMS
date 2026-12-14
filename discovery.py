"""Offline, non-valuing review queue for permitted, redacted listing snapshots."""
import hashlib
import json
import re
import sys

from tracking import utc

# Retrieval hints only. Unknown patterns never exclude an offer.
MODEL = re.compile(r"""(?ix)
    \b(?:
        (?:RTX|GTX)\s*[- ]?\d{3,4}(?:\s*TI)?(?:\s*SUPER)?
       |(?:5090|4090|3090|2080|1080)(?:\s*TI)?(?:\s*SUPER)?
       |RX\s*\d{3,4}(?:\s*XTX|\s*XT|\s*GRE)?
       |ARC\s*[AB]\d{3}
       |(?:RYZEN\s*[3579]\s*)?\d{4}X(?:3D)?
       |I[3579][ -]\d{4,5}[A-Z]{0,3}
       |[ABXZH]\d{3}[ME]?
       |\d+\s*(?:GB|TB|W)
    )\b""")
FIELDS = ("title", "description", "tags", "specs", "terms")
TYPES = {"installed", "screenshot", "box", "document", "reference", "unknown"}


def review(row):
    """One full revision. Reading the original offer remains mandatory."""
    if not row["listing"].strip() or utc(row["observed_utc"]).tzinfo is None:
        raise ValueError("Missing identity or UTC")
    snapshot = {k: row.get(k) for k in (*FIELDS, "price", "images")}
    revision = hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()
    gaps, hints, inspected = [], [], []

    def extract(field, text):
        if not isinstance(text, str):
            raise ValueError("Expected redacted text")
        for m in MODEL.finditer(text):
            hints.append(dict(field=field, token=m.group(), offset=m.start()))

    for field in FIELDS:
        if row.get(field) is None:
            gaps.append(field)
        else:
            extract(field, row[field])
    if row.get("images") is None:
        gaps.append("gallery")
    seen = set()
    for photo in row.get("images") or []:
        number = photo["number"]
        if type(number) is not int or number < 1 or number in seen:
            raise ValueError("Invalid photo number")
        seen.add(number)
        source = f"photo {number}"
        state = photo["state"]
        if state in {"blocked", "pending"}:
            gaps.append(f"{source} {state}")
            continue
        if state not in {"read", "unreadable"} or photo["kind"] not in TYPES:
            raise ValueError("Invalid photo review")
        inspected.append(number)
        if state == "unreadable":
            gaps.append(f"{source} unreadable")
            continue
        if not photo["region"].strip() or not photo["reading"].strip():
            raise ValueError("Specify visible evidence")
        extract(f"{source} {photo['kind']} {photo['region']}", photo["reading"])
    return dict(listing=row["listing"], observed_utc=row["observed_utc"], revision=revision,
                hints=hints, gaps=gaps, inspected=inspected, requires_review=True)


def queue(rows):
    latest = {}
    for row in rows:
        result = review(row)
        key = result["listing"]
        old = latest.get(key)
        if old:
            delta = utc(result["observed_utc"]) - utc(old["observed_utc"])
            if not delta and old["revision"] != result["revision"]:
                raise ValueError("Conflicting simultaneous revisions")
            if delta.total_seconds() <= 0:
                continue
        latest[key] = result
    return list(latest.values())


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(queue(json.load(f)), indent=2))
