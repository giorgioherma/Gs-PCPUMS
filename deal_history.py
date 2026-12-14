"""Compact, reviewed acquisition history. No network, publication or alert policy."""
import argparse
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from resale import EU, cohort

SCHEMA = 'opportunity-history-v1'


def stamp(s):
    if not isinstance(s, str) or not s.endswith('Z'):
        raise ValueError('UTC timestamp required')
    return datetime.fromisoformat(s)


def money(v):
    d = Decimal(str(v))
    if not d.is_finite() or d <= 0 or d != d.quantize(Decimal('.01')):
        raise ValueError('Invalid positive price')
    return d.quantize(Decimal('.01'))


def below(price, reference):
    return str(((reference-price)*100/reference).quantize(Decimal('.01')))


def comparison_key(c):
    a = c.get('acquisition') or {}
    origin = a.get('origin')
    if not c.get('active_as_observed') or origin not in EU:
        return None
    if c['acquisition_kind'] in {'component', 'desktop'} and str(a.get('match_proof') or '').strip().lower() not in ('', 'unknown'):
        try:
            return [origin, c['acquisition_kind'], *cohort(a['match'])]
        except (KeyError, ValueError, AttributeError, TypeError):
            return None
    # Only complete, reviewed, fixed-price inventories with explicit purchase basis.
    contents = c.get('contents') or {}
    if (c['acquisition_kind'] == 'bundle' and contents.get('at_ask') is True
            and contents.get('inventory_complete') is True and a.get('price_basis') in {'item', 'delivered'}):
        units = [u for u in contents['units'] if u['inclusion'] in {'included', 'unknown'}]
        if units and all(u.get('confirmed') is True and u['inclusion'] == 'included' for u in units):
            return [origin, 'bundle', a['price_basis'], sorted([list(cohort(u)) for u in units])]
    return None


def route_summary(c):
    result = {}
    for name, route in sorted(c['routes'].items()):
        destinations = {}
        report = route.get('resale_reporting', {})
        outlay = money(route['outlay_eur'])
        for country, d in sorted(route['destinations'].items()):
            paid, asks = d.get('paid'), d.get('ask_context')
            def price_context(s):
                if not s:
                    return None
                subtotal = money(s['subtotal_eur'])
                complete = not s['unpriced_slots']
                return dict(subtotal_eur=str(subtotal), complete=complete,
                            samples={k: dict(n=v['n'], ids=v['ids']) for k,v in s['priced_slots'].items()},
                            unpriced_slots=s['unpriced_slots'],
                            outlay_below_reference_pct=below(outlay, subtotal) if complete else None)
            view = (report.get('slovenian_market', {}).get('SI') if country == 'SI'
                    else report.get('eu_resale', {}).get(country)) or {}
            destinations[country] = dict(paid=price_context(paid), asks=price_context(asks),
                access=d['access'], access_proof=d.get('access_proof'), known_costs_eur=str(d['known_costs_eur']), missing_costs=d['missing_costs'],
                estimated_net_eur=str(d['estimated_net_eur']) if d['estimated_net_eur'] is not None else None,
                estimated_roi_pct=d.get('estimated_roi_pct'), review_signal=d['review_signal'],
                observed_middle_half_sum_eur=view.get('observed_middle_half_sum_eur'),
                conditional_net_range_eur=view.get('conditional_net_range_eur'),
                price_time_estimates=view.get('price_time_estimates', []))
            if 'approximate_context' in d:
                approx = d['approximate_context']
                destinations[country]['approximate_context'] = dict(
                    basis=approx['basis'], proxy_references=approx['proxy_references'], uses_proxy=approx['uses_proxy'],
                    scenario=price_context(approx['scenario']), provisional_net_eur=approx['provisional_net_eur'],
                    approximate_review_candidate=d['approximate_review_candidate'])
        result[name] = dict(outlay_eur=str(outlay), destinations=destinations,
                            review_proof=route.get('review_proof'),
                            unit_evidence=report.get('unit_evidence', []),
                            portfolio_selling_time_days=None)
        if 'supporting_context' in route:
            result[name]['supporting_context'] = route['supporting_context']
    return result


def compare(record, previous):
    if record['comparison_key'] is None:
        return dict(status='no_reviewed_comparable_key')
    current = money(record['ask_eur'])
    peers = [r for r in previous if r['comparison_key'] == record['comparison_key']
             and r['canonical_item'] != record['canonical_item']
             and stamp(r['first_observed_utc']) < stamp(record['first_observed_utc'])]
    own = [r for r in previous if r['comparison_key'] == record['comparison_key']
           and r['canonical_item'] == record['canonical_item']
           and stamp(r['first_observed_utc']) <= stamp(record['first_observed_utc'])]
    last_own = max(own, key=lambda r: stamp(r['first_observed_utc']), default=None)
    out = dict(status='reviewed_sample_only', comparable_items=len({r['canonical_item'] for r in peers}),
               comparison_since_utc=None, previous_lowest_ask_eur=None, new_record_low=None,
               below_previous_low_pct=None, previous_own_ask_eur=last_own['ask_eur'] if last_own else None)
    if peers:
        best = min(peers, key=lambda r: (money(r['ask_eur']), stamp(r['first_observed_utc'])))
        price = money(best['ask_eur'])
        out.update(comparison_since_utc=min(peers, key=lambda r: stamp(r['first_observed_utc']))['first_observed_utc'],
                   previous_lowest_ask_eur=str(price), previous_lowest_item=best['canonical_item'],
                   previous_lowest_url=best['source_url'], previous_lowest_observed_utc=best['first_observed_utc'],
                   new_record_low=current < price and all(current < money(r['ask_eur']) for r in own),
                   below_previous_low_pct=below(current, price),
                   previous_lowest_risk=best.get('risk'))
    return out


def update(report, history=None):
    """Return a staged replacement ledger and comparisons; never write the input."""
    import copy
    h = copy.deepcopy(history) if history is not None else dict(schema=SCHEMA, records=[], aliases={})
    if h['schema'] != SCHEMA:
        raise ValueError('Unknown history schema')
    cutoff = stamp(report['cutoff'])
    if h.get('last_evaluation_utc') and stamp(h['last_evaluation_utc']) > cutoff:
        raise ValueError('History cannot move backwards')
    if stamp(report['valuation_cutoff']) > cutoff:
        raise ValueError('Future valuation')
    previous = [r for r in h['records'] if stamp(r['first_evaluated_utc']) < cutoff]
    seen, comparisons = set(), {}
    for c in report['candidates']:
        a = c.get('acquisition') or {}
        aliases = ['item:'+str(i) for i in {c['item'], *c.get('excluded_reference_items', [])}]
        if a:
            aliases.append('source:'+json.dumps([a['source'],a['listing_id']], separators=(',', ':')))
        hits = {h['aliases'][alias] for alias in aliases if alias in h['aliases']}
        if len(hits)>1:
            raise ValueError('Reconcile historical aliases before evaluation')
        canonical = next(iter(hits), c['item'])
        if canonical in seen:
            raise ValueError('Duplicate acquisition in report')
        seen.add(canonical)
        for alias in aliases:
            h['aliases'][alias] = canonical
        observed = a.get('observed_utc')
        if observed and stamp(observed)>cutoff:
            raise ValueError('Future acquisition observation')
        key = comparison_key(c)
        ask = str(money(c['ask_eur'])) if c.get('ask_eur') is not None else None
        if key is not None and (not ask or not observed):
            raise ValueError('Missing comparable asking price or timestamp')
        material = dict(canonical_item=canonical, comparison_key=key, source_url=a.get('url'),
                        source=a.get('source'), listing_id=a.get('listing_id'), state=c['state'],
                        observation_evidence=a.get('evidence'), failed_refresh=c.get('failed_refresh'),
                        active_as_observed=c['active_as_observed'], ask_eur=ask,
                        acquisition_kind=c['acquisition_kind'], condition=c.get('reviewed_condition'),
                        valuation_revision=report['valuation_revision'], valuation_cutoff=report['valuation_cutoff'],
                        routes=route_summary(c), risk=c.get('risk'), positive_spread_review=c['positive_spread_review'])
        if c.get('approximate_spread_review'):
            material['approximate_spread_review'] = True
        record = dict(material, first_observed_utc=observed, last_observed_utc=observed,
                      first_evaluated_utc=report['cutoff'], last_evaluated_utc=report['cutoff'],
                      first_archive_revision=report['archive_revision'], last_archive_revision=report['archive_revision'])
        comparisons[c['item']] = compare(record, previous)
        last = next((r for r in reversed(h['records']) if r['canonical_item']==canonical), None)
        if last and all(last.get(k)==v for k,v in material.items()):
            if observed and (not last['last_observed_utc'] or stamp(observed)>stamp(last['last_observed_utc'])):
                last['last_observed_utc']=observed
            last['last_evaluated_utc']=report['cutoff']
            last['last_archive_revision']=report['archive_revision']
        else:
            h['records'].append(record)
    h['last_evaluation_utc']=report['cutoff']
    return dict(history=h, comparisons=comparisons)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path)
    p.add_argument('history',type=Path,nargs='?')
    a=p.parse_args()
    print(json.dumps(update(json.loads(a.report.read_text()), json.loads(a.history.read_text()) if a.history else None),indent=2))
