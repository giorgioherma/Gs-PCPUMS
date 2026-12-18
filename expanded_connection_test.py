"""One-shot raw marketplace diagnostic; no valuation, state or scheduling."""
import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from threading import Lock
from urllib.parse import urlsplit
import acquisition_dispatch as dispatch
import acquisition_hourly_readers as readers
import acquisition_hourly_scope as scope
from acquisition_head_probe import _fetch, ProbeFailure
from eu_sources import profile

locks = {}
guard = Lock()

def route_for(source):
    module = readers._OFFLINE.get(source)
    route = getattr(module, 'ROUTES', {}).get(source)
    if isinstance(route, (tuple, list)):
        route = route[0]
    if isinstance(route, str):
        return route
    refs = profile(source).get('search_references', [])
    return next((r['url'] for r in refs if r.get('url')), None)

def check(source, dry=False):
    out = dict(source=source, reader=readers.reader_status(source))
    started = time.monotonic()
    try:
        hold = profile(source).get('method_hold')
        if hold:
            return dict(out, status='HOLD', reason=hold, route=route_for(source), attempted=False)
        if out['reader'] == 'registered_head':
            plan = dispatch.prepare(source)
        else:
            url = route_for(source)
            if not url:
                return dict(out, status='FAIL', reason='no_evidenced_route', attempted=False)
            plan = dict(source=source, entry=url, input_kind='html')
        out['route'] = plan['entry']
        if dry:
            return dict(out, status='READY', attempted=False)
        host = urlsplit(plan['entry']).hostname.removeprefix('www.')
        with guard:
            lock = locks.setdefault(host, Lock())
        with lock:
            out['attempted'] = True
            body = _fetch(plan, strict_policy=True)
        stamp = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
        out.update(retrieved_utc=stamp, bytes=len(body))
        if out['reader'] == 'registered_head':
            parsed = dispatch.parse(plan, body, stamp, 'local-head:sha256:'+hashlib.sha256(body).hexdigest())
            rows = readers.observations(parsed['pages'])
        else:
            rows = readers.read_saved(source, body, stamp)['listings']
        priced = sum(r.get('price') is not None for r in rows)
        return dict(out, status='PASS' if priced else 'PARTIAL' if rows else 'FAIL', parsed=len(rows), priced=priced, samples=rows[:3], availability_verified=False, seconds=round(time.monotonic()-started,2))
    except ProbeFailure as exc:
        return dict(out, status='RESTRICTED' if exc.kind=='source_disallows_this_route' or exc.status in (401,403) else 'FAIL', stage=exc.stage, reason=exc.kind, http_status=exc.status)
    except Exception as exc:
        return dict(out, status='FAIL', reason=type(exc).__name__, detail=str(exc)[:300])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--source',choices=scope.marketplace_ids())
    p.add_argument('--workers',type=int,choices=range(1,6),default=5)
    a=p.parse_args()
    sources=[a.source] if a.source else scope.marketplace_ids()
    counts={}
    started=time.monotonic()
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(check,s,a.dry_run) for s in sources]
        for f in as_completed(futures):
            r=f.result()
            print(json.dumps(r,ensure_ascii=True),flush=True)
            counts[r['status']]=counts.get(r['status'],0)+1
    print(json.dumps(dict(summary=counts,total=len(sources),seconds=round(time.monotonic()-started,2),dry_run=a.dry_run)),flush=True)
    return int(bool(counts.get('FAIL')))

if __name__=='__main__':
    raise SystemExit(main())
