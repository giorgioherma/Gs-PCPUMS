"""Refresh one shared ECB table per UTC collection day.

The worker publishes a successful daily cache file under its existing Git lease.
An input's observation/evaluation cutoff is never moved to make FX evidence fit.
"""
from datetime import datetime, timezone
from pathlib import Path
import json
from urllib.request import urlopen
from fx_rates import SOURCE,parse_ecb,verify_table,_stamp

PREFIX="ledger/fx/"
LIMIT=1024*1024


def now_utc():
    return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")


def daily_cache(root,cutoff,*,now=now_utc,open_url=urlopen):
    """Return (usable_table, new_cache_path, new_table, status).

    A later retrieval may be stored for the next run but cannot be used at
    the earlier input cutoff. Retain the last valid table on network failure.
    Invalid existing cache is a verification failure, not a silent fallback.
    """
    root=Path(root)
    instant=_stamp(now())
    bound=_stamp(cutoff)
    if bound>instant:
        raise ValueError("Future evaluation cutoff")
    folder=root/PREFIX
    tables=[]
    for p in sorted(folder.glob("????-??-??.json")) if folder.exists() else []:
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
            raise ValueError("Invalid FX cache path")
        t=json.loads(p.read_text(encoding="utf-8"))
        verify_table(t,instant.isoformat().replace("+00:00","Z"))
        if p.stem!=_stamp(t["retrieved_utc"]).date().isoformat():
            raise ValueError("FX cache date mismatch")
        tables.append((p.relative_to(root).as_posix(),t))
    today=instant.date().isoformat()
    created=None
    status="cached"
    if not any(path==PREFIX+today+".json" for path,_ in tables):
        try:
            with open_url(SOURCE,timeout=20) as res:
                if res.status!=200 or res.geturl()!=SOURCE:
                    raise ValueError("Unexpected ECB response")
                raw=res.read(LIMIT+1)
            t=parse_ecb(raw,now())
            created=(PREFIX+_stamp(t["retrieved_utc"]).date().isoformat()+".json",t)
            if any(path==created[0] for path,_ in tables):
                raise ValueError("Duplicate daily cache")
            if tables and t["rate_date"]<max(old["rate_date"] for _,old in tables):
                raise ValueError("ECB reference date regressed")
            tables.append(created)
            status="refreshed"
        except (OSError,ValueError,KeyError,ArithmeticError) as exc:
            created=None
            status="refresh_failed:"+type(exc).__name__
        except Exception as exc:
            # XML parse failures are source failures; unexpected programming
            # errors remain visible rather than being misreported.
            import xml.etree.ElementTree as ET
            if not isinstance(exc,ET.ParseError):
                raise
            created=None
            status="refresh_failed:ParseError"
    eligible=[(p,t) for p,t in tables if _stamp(t["retrieved_utc"])<=bound]
    selected=max(eligible,key=lambda v:(_stamp(v[1]["retrieved_utc"]),v[0])) if eligible else None
    return dict(selected=selected,created=created,status=status)
