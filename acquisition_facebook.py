"""Offline Facebook search response reader; no network or session handling."""
import re
from decimal import Decimal, InvalidOperation
from acquisition_text import redact_title


def extract(payload, currency):
    """Read a decoded search response; currency must be supplied by verified scope."""
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("Invalid currency")
    edges = payload["data"]["marketplace_search"]["feed_units"]["edges"]
    if not isinstance(edges, list):
        raise ValueError("Invalid search edges")
    rows, conflicts = {}, set()
    rejected = duplicates = 0
    for edge in edges:
        try:
            item = edge["node"]["listing"]
            ident = item["id"]
            if not isinstance(ident, str) or not re.fullmatch(r"[0-9]+", ident):
                raise ValueError("Invalid listing ID")
            title = redact_title(item["marketplace_listing_title"])
            if not title.strip():
                raise ValueError("Empty title")
            if item.get("is_sold") is True or item.get("is_live") is False:
                raise ValueError("Inactive listing")
            price = None
            try:
                raw = item["listing_price"]
                value = Decimal(str(raw["amount"]))
                # Do not use amount_with_offset_in_currency.
                if value.is_finite() and value > 1:
                    price = str(value)
            except (KeyError, TypeError, InvalidOperation):
                pass
            row = dict(listing_id=ident,
                       url="https://www.facebook.com/marketplace/item/" + ident + "/",
                       title=title, price=price,
                       currency=currency if price is not None else None,
                       is_pending=item.get("is_pending"),
                       creation_time=item.get("creation_time"))
            if ident in conflicts or ident in rows:
                duplicates += 1
                if ident in rows and rows[ident] != row:
                    del rows[ident]
                    conflicts.add(ident)
                continue
            rows[ident] = row
        except (KeyError, TypeError, AttributeError, ValueError):
            rejected += 1
    return list(rows.values()), dict(cards=len(edges), parsed=len(rows),
        rejected=rejected, duplicates=duplicates, conflicts=len(conflicts),
        priced=sum(row["price"] is not None for row in rows.values()),
        offline_only=True)
