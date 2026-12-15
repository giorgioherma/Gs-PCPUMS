"""Shared dated ECB reference rates. Pure normalization, no per-listing requests."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import hashlib
import re
import xml.etree.ElementTree as ET

from discovery_index import digest

SOURCE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
NS = "{http://www.ecb.int/vocabulary/2002-08-01/eurofxref}"
SCHEMA = "ecb-eur-reference-v1"
DEFAULT_CURRENCY = dict.fromkeys(
    "AT BE BG CY DE EE ES FI FR GR HR IE IT LT LU LV MT NL PT SI SK".split(), "EUR")
DEFAULT_CURRENCY.update(CZ="CZK", DK="DKK", HU="HUF", PL="PLN", RO="RON", SE="SEK",
                        NO="NOK", CH="CHF", GB="GBP")


def _stamp(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("UTC timestamp required")
    return datetime.fromisoformat(value)


def _decimal(value):
    if not isinstance(value, (str, int, Decimal)) or isinstance(value, bool):
        raise ValueError("Explicit decimal value required")
    try:
        x = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal") from exc
    if not x.is_finite() or x <= 0:
        raise ValueError("Positive finite decimal required")
    return x


def currency_for(country, explicit=None):
    """Use only the known listing market, not seller nationality or site language."""
    if explicit is not None:
        if not isinstance(explicit, str) or not re.fullmatch(r"[A-Z]{3}", explicit):
            raise ValueError("Explicit ISO currency code required")
        return explicit
    return DEFAULT_CURRENCY.get(country)


def parse_ecb(raw, retrieved_utc):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= 1024*1024:
        raise ValueError("Invalid ECB payload size")
    if re.search(br"<!DOCTYPE|<!ENTITY", raw, re.I):
        raise ValueError("Unsafe XML")
    root = ET.fromstring(raw)
    days = root.findall("./"+NS+"Cube/"+NS+"Cube")
    if len(days) != 1:
        raise ValueError("Expected one daily rate table")
    day = days[0]
    rates = {"EUR":"1"}
    for node in day:
        if node.tag != NS+"Cube":
            raise ValueError("Unexpected rate element")
        c = node.attrib["currency"]
        if c in rates:
            raise ValueError("Duplicate currency")
        rates[c] = str(_decimal(node.attrib["rate"]))
    body = dict(schema=SCHEMA, source=SOURCE, rate_date=day.attrib["time"],
                retrieved_utc=retrieved_utc, payload_sha256=hashlib.sha256(raw).hexdigest(),
                units_per_eur=rates)
    table = dict(body, revision=digest(body))
    verify_table(table, retrieved_utc)
    return table


def verify_table(table, cutoff):
    body = {k:v for k,v in table.items() if k != "revision"}
    if (set(body) != {"schema","source","rate_date","retrieved_utc","payload_sha256","units_per_eur"}
            or body["schema"] != SCHEMA or body["source"] != SOURCE
            or table.get("revision") != digest(body)):
        raise ValueError("Invalid FX table")
    retrieved = _stamp(body["retrieved_utc"])
    if date.fromisoformat(body["rate_date"]) > retrieved.date() or retrieved > _stamp(cutoff):
        raise ValueError("Future FX evidence")
    if not re.fullmatch(r"[0-9a-f]{64}", body["payload_sha256"]):
        raise ValueError("Invalid ECB payload digest")
    rates = body["units_per_eur"]
    if not isinstance(rates, dict) or rates.get("EUR") != "1" or len(rates) < 2:
        raise ValueError("Incomplete FX table")
    for c,r in rates.items():
        if not re.fullmatch(r"[A-Z]{3}",c):
            raise ValueError("Invalid currency code")
        _decimal(r)
    return body


def quote(native_amount, currency, table, cutoff, *, verified=False):
    """Convert current review price, not historical settlement. Fees are separate."""
    if not verified:
        verify_table(table,cutoff)
    rate = table["units_per_eur"].get(currency)
    if rate is None:
        raise ValueError("Unsupported FX currency")
    amount = _decimal(native_amount)
    with localcontext() as ctx:
        ctx.prec = 40
        eur = (amount / _decimal(rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if eur <= 0:
        raise ValueError("Converted price below cent")
    return dict(native_amount=str(amount), native_currency=currency, ask_eur=str(eur),
                units_per_eur=rate, rate_date=table["rate_date"], source=table["source"],
                fx_revision=table["revision"], reference_rate_only=True)
