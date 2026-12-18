"""One-shot snapshot retrieval; no parsing, valuation or scheduling."""
import argparse
import hashlib
import json
import time
from pathlib import Path
import os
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
blocked_hosts = set()
last_finished = {}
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

def check(source, dry=False, output=Path("marketplace_snapshots")):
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
            if host in blocked_hosts:
                return dict(out, status='HOLD', reason='prior_host_access_failure', attempted=False)
            if host in last_finished:
                time.sleep(max(0, 15 - (time.monotonic()-last_finished[host])))
            out['attempted'] = True
            try:
                body = _fetch(plan, strict_policy=True)
            except ProbeFailure:
                blocked_hosts.add(host)
                raise
            finally:
                last_finished[host] = time.monotonic()
        stamp = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
        out.update(retrieved_utc=stamp, bytes=len(body))
        kind = plan.get('input_kind', 'html')
        suffix = '.html' if kind == 'html' else '.xml' if kind in ('rss', 'xml') else '.raw'
        target = output / (source + suffix)
        digest = hashlib.sha256(body).hexdigest()
        temp = target.with_suffix(target.suffix + '.tmp')
        temp.write_bytes(body)
        os.replace(temp, target)
        return dict(out, status='SAVED', path=str(target), sha256=digest,
                    input_kind=kind, content_validated=False,
                    seconds=round(time.monotonic()-started,2))
    except ProbeFailure as exc:
        return dict(out, status='RATE_LIMITED' if exc.status==429 else 'RESTRICTED' if exc.kind=='source_disallows_this_route' or exc.status in (401,403) else 'FAIL', stage=exc.stage, reason=exc.kind, http_status=exc.status)
    except Exception as exc:
        return dict(out, status='FAIL', reason=type(exc).__name__, detail=str(exc)[:300])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--source',choices=scope.marketplace_ids())
    p.add_argument('--workers',type=int,choices=range(1,6),default=5)
    p.add_argument('--output', type=Path, default=Path('marketplace_snapshots'))
    a=p.parse_args()
    if not a.dry_run:
        a.output.mkdir(parents=True, exist_ok=True)
    sources=[a.source] if a.source else scope.marketplace_ids()
    counts={}
    started=time.monotonic()
    receipts=[]
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(check,s,a.dry_run,a.output) for s in sources]
        for f in as_completed(futures):
            r=f.result()
            receipts.append(r)
            print(json.dumps(r,ensure_ascii=True),flush=True)
            counts[r['status']]=counts.get(r['status'],0)+1
    summary=dict(summary=counts,total=len(sources),seconds=round(time.monotonic()-started,2),dry_run=a.dry_run)
    if not a.dry_run:
        report=a.output / ('latest-'+a.source+'.json' if a.source else 'latest-run.json')
        tmp=report.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(summary=summary,results=receipts),indent=2,ensure_ascii=True),encoding='utf-8')
        os.replace(tmp,report)
    print(json.dumps(summary),flush=True)
    return int(bool(counts.get('FAIL')))

if __name__=='__main__':
    raise SystemExit(main())
