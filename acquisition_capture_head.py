"""One-shot diagnostic for a non-denied reader with a changed decode path.

Bazar.lu historical failures were strict UTF-8 decoding, not HTTP denials.
The source-local parser now accepts original bytes/encoding declarations;
the owner sample parsed successfully. Robots remain strict UTF-8 and no
policy or content failure may be retried automatically.
"""
from urllib.parse import urlsplit
import acquisition_browser_heads as heads
from eu_sources import profile

CANDIDATES = frozenset({"bazar-lu"})


def prepare(source):
    if source not in CANDIDATES or profile(source)["method_hold"]:
        raise ValueError("Not an approved diagnostic candidate")
    route = heads.route(source)
    u = urlsplit(route["entry"])
    if u.scheme != "https" or u.username or u.password or u.fragment:
        raise ValueError("Unsafe route")
    return dict(route, input_kind="html")
