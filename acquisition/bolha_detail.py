"""Offline Bolha detail review. No HTTP, raw source storage or production write.

Use only a permitted saved representation with independently reviewed selectors.
Output is a candidate sidecar, NOT a discovery batch or economic review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, urlunsplit

from acquisition.bolha import asking_price, clean
from recognition import recognize_fields

FIELDS = {"title", "description", "price", "condition", "status"}
CONDITIONS = {"new", "used", "refurbished", "untested", "defective"}
STATUSES = {"active", "sold", "expired", "withdrawn", "unavailable"}


def listing_identity(url):
    u = urlsplit(url)
    m = re.search(r"-oglas-(\d+)/?$", u.path)
    if (u.scheme != "https" or u.netloc not in {"bolha.com", "www.bolha.com"}
            or not m or u.username or u.password):
        raise ValueError("Observed public Bolha listing URL required")
    return m[1], urlunsplit(("https", "www.bolha.com", u.path.rstrip("/"), "", ""))


def mapped_label(value, mapping, allowed):
    result = mapping.get(" ".join(value.split()).casefold()) if value else None
    return result if result in allowed else None


def normalize(url, fields, retrieved_utc, evidence_digest, profile):
    """Transient text in, allowlisted typed facts out. Never persist raw claims."""
    from discovery_index import utc
    utc(retrieved_utc)
    if not re.fullmatch(r"[a-f0-9]{64}", evidence_digest):
        raise ValueError("SHA-256 source digest required")
    if set(fields) - FIELDS or any(not isinstance(v, str) for v in fields.values()):
        raise ValueError("Unexpected detail fields")
    listing_id, canonical = listing_identity(url)
    recognition = recognize_fields([(k, clean(fields[k])) for k in ("title", "description")
                                    if fields.get(k)])
    model_keys = ("kind", "status", "compatible_ids", "model_candidate",
                  "vram_claim_gb", "context_warning", "mobile_context")
    spec_keys = ("kind", "capacity_gb", "module_count", "module_gb", "generation",
                 "generation_claims", "quantity_conflict", "wattage")
    models = [{k: c[k] for k in model_keys if k in c}
              for c in recognition["model_claims"]]
    specs = [{k: c[k] for k in spec_keys if k in c}
             for c in recognition["specification_claims"]]
    # Avoid recording duplicate claims, raw strings, offsets or source sentences.
    def unique(rows):
        return list({json.dumps(x, sort_keys=True): x for x in rows}.values())
    price = asking_price(fields.get("price", ""))
    return dict(schema="bolha-minimal-detail-review-v1", source="bolha",
                listing_id=listing_id, url=canonical, retrieved_utc=retrieved_utc,
                observed_utc=None, evidence_sha256=evidence_digest,
                asking_price=price, currency="EUR" if price is not None else None,
                condition=mapped_label(fields.get("condition"), profile.get("condition_labels", {}), CONDITIONS),
                status=mapped_label(fields.get("status"), profile.get("status_labels", {}), STATUSES),
                model_claims=unique(models), specification_claims=unique(specs),
                catalog_revision=recognition["catalog_revision"],
                inclusion="unknown", confirmed_payment=None, requires_review=True,
                valuation_authorized=False)


def extract_saved(html, url, retrieved_utc, profile):
    """Only a deliberately supplied local page; selectors must be reviewed."""
    if not profile.get("enabled") or not profile.get("review_proof"):
        raise ValueError("Detail selectors not independently reviewed")
    selectors = profile.get("selectors", {})
    if set(selectors) - FIELDS or not selectors.get("title"):
        raise ValueError("Reviewed detail title selector required")
    from scrapy.http import HtmlResponse
    response = HtmlResponse(url, body=html, encoding="utf-8")
    fields = {}
    for key, selector in selectors.items():
        if selector:
            nodes = response.css(selector)
            if len(nodes) == 1:
                fields[key] = " ".join(nodes[0].xpath(".//text()").getall())
    if not fields.get("title", "").strip():
        raise ValueError("Missing or ambiguous reviewed title")
    return normalize(url, fields, retrieved_utc, hashlib.sha256(html).hexdigest(), profile)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--url", required=True)
    parser.add_argument("--retrieved-utc", required=True, help="Actual saved representation retrieval timestamp")
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text())["detail_review"]
    result = extract_saved(args.html.read_bytes(), args.url, args.retrieved_utc, profile)
    # Exclusive create prevents accidental overwrite of an existing evidence file.
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
