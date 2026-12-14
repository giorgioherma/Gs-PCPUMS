"""Offline audit of manually reviewed Slovenian observations."""
import csv
import json
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def audit(rows):
    latest, events, sources, identities = {}, {}, {}, {}
    for r in rows:
        if not all(r[k].strip() for k in ('item', 'url', 'configuration', 'condition')):
            raise ValueError('Missing source or identity')
        item = r['item']
        if not r['observed_utc'].endswith('Z'):
            raise ValueError('UTC timestamp required')
        time = datetime.fromisoformat(r['observed_utc'])
        if r['kind'] not in ('pc', 'component') or r['review'] not in (
                'options', 'mixed', 'identified', 'pending'):
            raise ValueError('Unknown classification')
        status = r['status']
        if status not in ('listed', 'missing', 'withdrawn', 'reported_sold', 'verified_sale'):
            raise ValueError('Unknown status')
        for field in ('ask_eur', 'paid_eur'):
            if r[field]:
                amount = Decimal(r[field])
                if not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal('.01')):
                    raise ValueError('Invalid EUR amount')
        if status == 'verified_sale':
            if not r['paid_eur'] or not r['proof'].strip():
                raise ValueError('Missing final price or evidence reference')
        elif r['paid_eur']:
            raise ValueError('Unverified amount')
        identity = (r['kind'], r['configuration'], r['condition'])
        if identities.setdefault(item, identity) != identity or sources.setdefault(r['url'], item) != item:
            raise ValueError('Reconcile identity before counting')
        if events.setdefault((item, time), r) != r:
            raise ValueError('Conflicting simultaneous records')
        if item not in latest or time > latest[item][0]:
            latest[item] = time, r
    result = []
    for item, (time, r) in sorted(latest.items()):
        if any(key == item and t < time and row['status'] == 'verified_sale'
               for (key, t), row in events.items()):
            raise ValueError('Review activity after verified sale')
        result.append({k: r[k] for k in ('item', 'kind', 'review', 'status', 'ask_eur', 'paid_eur', 'url')})
    return result


if __name__ == '__main__':
    source = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / 'data/si.csv'
    with open(source, encoding='utf-8-sig', newline='') as stream:
        print(json.dumps(audit(csv.DictReader(stream)), indent=2))
