"""Offline baseline comparison and Slovenian launch-price follow-up."""
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from math import sqrt
from statistics import median

from resale import EU, MATCH, cohort, spread, summarize


def utc(value):
    if not value.endswith('Z'):
        raise ValueError('UTC timestamps required')
    return datetime.fromisoformat(value)


def euros(value):
    x = Decimal(value)
    if not x.is_finite() or x <= 0 or x != x.quantize(Decimal('0.01')):
        raise ValueError('Invalid EUR price')
    return x


def delta(current, reference):
    if current is None or reference is None:
        return None
    diff = current - reference
    return {'eur': str(diff), 'pct': str((100 * diff / reference).quantize(Decimal('.01')))}


def weekly_sales(rows, first, monday):
    """First and previous completed Monday-Sunday windows, same market mix only."""
    from datetime import date
    first, monday = map(date.fromisoformat, (first, monday))
    if first.weekday() or monday.weekday() or first > monday:
        raise ValueError('Expected ordered Mondays')

    def index(start):
        results = summarize(rows, start, start + timedelta(days=6))
        return {tuple(r[k] for k in MATCH): r for r in results}

    current = index(monday)
    previous = index(monday - timedelta(days=7)) if monday > first else {}
    initial = {}
    day = first
    while day <= monday:
        for key, row in index(day).items():
            initial.setdefault((key, origins(row)), (day, row))
        day += timedelta(days=7)
    by_id = {r['sale_id']: r for r in rows if r['status'] == 'verified_sale'
             and r['kind'] == 'component' and monday <= date.fromisoformat(r['sold'])
             <= utc(r['observed_utc']).date() <= monday + timedelta(days=6)
             and r['origin'] in EU}
    for key, row in current.items():
        anchor, base = initial[key, origins(row)]
        prior = previous.get(key)
        ref = Decimal(base['median_eur'])
        now = Decimal(row['median_eur'])
        yield dict(row, baseline_week=anchor, baseline_eur=ref,
                   vs_initial=delta(now, ref) if monday > anchor else None,
                   vs_previous=delta(now, Decimal(prior['median_eur']))
                   if prior and origins(prior) == origins(row) else None,
                   sale_deltas={sid: delta(euros(by_id[sid]['paid_eur']), ref)
                                for sid in row['sales']})


def origins(row):
    return ('SI',) if row['source'] == 'SI' else tuple(sorted(row['by_country']))


def benchmark(rows):
    result = {}
    for r in rows:
        key = (r['source_url'], r['group'])
        if not all(key) or key in result:
            raise ValueError('Missing or duplicate benchmark identity')
        usable = r['scope'] == 'platform_context_only' and r['count_check'] == 'ok'
        result[key] = euros(r['median_eur_30d']) if usable and r['median_eur_30d'] else None
    return result


def compare(initial, previous, current):
    """Inputs must use the same provider, method, currency and window length."""
    base, prior, latest = map(benchmark, (initial, previous, current))
    for url, name in sorted(base.keys() | prior.keys() | latest.keys()):
        key = url, name
        now = latest.get(key)
        yield dict(group=name, source_url=url, current_eur=now,
                   vs_initial=delta(now, base.get(key)), vs_previous=delta(now, prior.get(key)))


def wilson(k, n, sign):
    z = 1.959964
    p = k / n
    return (p + z*z/(2*n) + sign*z*sqrt((p*(1-p)+z*z/(4*n))/n)) / (1+z*z/n)


def support(paid, target, total, unresolved):
    """Bounds include every unresolved outcome as a possible hit or miss."""
    hits = sum(x >= target for x in paid)
    if not 0 <= unresolved <= total - len(paid):
        raise ValueError('Invalid outcome counts')
    return dict(target_eur=target, at_or_above=hits, below=len(paid)-hits,
                unknown=unresolved, other_closed=total-unresolved-len(paid),
                total=total, paid_median=median(paid) if paid else None,
                **spread(paid),
                observed_bounds=[hits/total, (hits+unresolved)/total] if total else None,
                wilson_envelope=[max(0, wilson(hits,total,-1)),
                                 min(1, wilson(hits+unresolved,total,1))] if total else None)


def value(rows, target, cutoff):
    """One reconciled listing lifecycle per physical item, including repricing."""
    groups = defaultdict(list)
    seen = {}
    for r in rows:
        if r['origin'] != 'SI' or r['kind'] != 'component':
            continue
        observed = utc(r['observed_utc'])
        if observed > cutoff:
            continue
        state = r['status']
        if state not in {'listed', 'unresolved', 'repriced', 'withdrawn', 'verified_sale'}:
            raise ValueError('Invalid outcome')
        if not r['item'].strip() or not r['url'].strip():
            raise ValueError('Missing identity')
        if state in {'verified_sale', 'withdrawn'} and not r['proof'].strip():
            raise ValueError('Missing outcome evidence')
        if bool(r['paid_eur']) != (state == 'verified_sale'):
            raise ValueError('Unverified amount')
        paid = euros(r['paid_eur']) if r['paid_eur'] else None
        group = cohort(r), euros(r['ask_eur'])
        identity = group, state, paid
        if r['item'] in seen:
            if seen[r['item']] != identity:
                raise ValueError('Reconcile listing history first')
            continue
        seen[r['item']] = identity
        groups[group].append((state, paid))
    for (key, ask), items in sorted(groups.items()):
        paid = [p for _, p in items if p is not None]
        withdrawn = sum(s == 'withdrawn' for s, _ in items)
        unresolved = len(items) - len(paid) - withdrawn
        yield dict(zip(MATCH, key), launch_eur=ask,
                   **support(paid, target, len(items), unresolved))


def follow_up(rows, start, cutoff, target=None):
    """One reconciled first-price episode per item, known by the cutoff."""
    if start >= cutoff:
        raise ValueError('Invalid window')
    groups = defaultdict(list)
    items = {}
    for r in rows:
        if r['origin'] != 'SI' or r['kind'] != 'component':
            continue
        observed = utc(r['observed_utc'])
        if observed > cutoff or not r['posted_utc']:
            continue
        posted = utc(r['posted_utc'])
        if posted < start:
            continue
        last = utc(r['last_active_utc'])
        event = utc(r['event_utc']) if r['event_utc'] else None
        state = r['status']
        if not posted <= last <= (event or observed) <= observed:
            raise ValueError('Inconsistent episode dates')
        if state not in {'listed', 'unresolved', 'repriced', 'withdrawn', 'verified_sale'}:
            raise ValueError('Invalid outcome')
        if bool(event) != (state in {'verified_sale', 'repriced', 'withdrawn'}):
            raise ValueError('Event time mismatch')
        if not r['item'].strip() or not r['url'].strip() or (event and not r['proof'].strip()):
            raise ValueError('Missing evidence')
        if bool(r['paid_eur']) != (state == 'verified_sale'):
            raise ValueError('Only a confirmed sale has a paid amount')
        paid = euros(r['paid_eur']) if r['paid_eur'] else None
        group = cohort(r), euros(r['ask_eur'])
        episode = (group, posted, last, event, state, paid)
        if r['item'] in items:
            if items[r['item']] != episode:
                raise ValueError('Reconcile revisions before analysis')
            continue
        items[r['item']] = episode
        groups[group].append((posted, last, event, state, paid))

    for (key, ask), episodes in sorted(groups.items()):
        horizons = {}
        for hours in (24, 168, 504):
            elapsed = timedelta(hours=hours)
            paid_by = []
            n = unknown = changed = withdrawn = 0
            for posted, last, event, state, paid in episodes:
                deadline = posted + elapsed
                if deadline > cutoff:
                    continue
                n += 1
                if event and event <= deadline:
                    if state == 'verified_sale':
                        paid_by.append(paid)
                    elif state == 'repriced':
                        changed += 1
                    else:
                        withdrawn += 1
                elif not event and last < deadline:
                    unknown += 1
            hits = len(paid_by)
            horizons[hours] = dict(mature=n, pending=len(episodes)-n, sold=hits,
                repriced=changed, withdrawn=withdrawn,
                **support(paid_by, ask if target is None else target, n, unknown))
        yield dict(zip(MATCH, key), ask_eur=ask, hours=horizons)


def read(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    mode, a, b, c, *args = sys.argv[1:]
    if args and (mode != 'speed' or len(args) != 1):
        raise SystemExit('Only speed accepts an optional target')
    if mode == 'compare':
        output = compare(read(a), read(b), read(c))
    elif mode == 'sales':
        output = weekly_sales(read(a), b, c)
    elif mode == 'value':
        output = value(read(a), euros(b), utc(c))
    elif mode == 'speed':
        output = follow_up(read(a), utc(b), utc(c), euros(args[0]) if args else None)
    else:
        raise SystemExit('Expected compare, sales, value or speed')
    print(json.dumps(list(output), default=str, indent=2))
