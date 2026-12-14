"""Independent EU market exit screens for reviewed sale units. No alert dispatch."""
import argparse
import csv
import json
from datetime import date
from decimal import Decimal

from evidence import evidence
from resale import EU, cohort
from tracking import euros

COSTS = ("transport", "payment", "tax_duty", "testing_repairs_accessories",
         "selling_fees", "packing_delivery", "returns_warranty")


def evidence_index(rows, start, end):
    return {(r['kind'], *cohort(r)): r for r in evidence(rows, start, end)}


def evaluate(units, index, outlay, terms=None, approximate_index=None):
    """One acquisition/outlay, mutually exclusive country scenarios, no pooling."""
    outlay = euros(str(outlay))
    terms = {} if terms is None else terms
    if not isinstance(terms, dict) or set(terms) - EU:
        raise ValueError('Invalid destination country')
    reviewed, approximate, countries = {}, {}, set(terms) | {'SI'}
    approximate_index = approximate_index or {}
    for unit in units:
        slot = unit['slot'].strip().lower()
        if not slot or slot in reviewed:
            raise ValueError('One entry per physical resale unit')
        kind = unit['kind']
        if kind not in {'component', 'desktop'}:
            raise ValueError('Invalid resale unit kind')
        ref = None
        if unit.get('confirmed') is True:
            if unit['basis'] != 'item':
                raise ValueError('Use item-only receipts')
            ref = index.get((kind, *cohort(unit)))
        reviewed[slot] = ref
        if unit.get('confirmed') is True:
            approximate[slot] = approximate_index.get((kind, *cohort(unit)), {})
            countries.update(approximate[slot])
        if ref:
            countries.update(ref['by_country'])
    if not reviewed:
        raise ValueError('Missing resale units')

    def scenario(selected, missing, known):
        if not selected:
            return None
        subtotal = sum(Decimal(s['median_eur']) for s in selected.values())
        lower = (sum(Decimal(s['p25_eur']) for s in selected.values())
                 if all(s['p25_eur'] is not None for s in selected.values()) else None)
        gap = subtotal - outlay
        return dict(priced_slots=selected, unpriced_slots=sorted(set(reviewed)-set(selected)),
                    subtotal_eur=subtotal, gross_gap_eur=gap,
                    after_known_costs_eur=gap-known,
                    after_all_costs_eur=None if missing else gap-known,
                    lower_quartile_sum_eur=lower,
                    singleton=any(s['n']==1 for s in selected.values()))

    results = {}
    for country in sorted(countries):
        term = terms.get(country, {})
        access = term.get('access', 'unknown')
        if access not in {'unknown', 'feasible', 'unavailable'}:
            raise ValueError('Invalid resale access state')
        if access != 'unknown' and not str(term.get('proof') or '').strip():
            raise ValueError('Missing route access evidence')
        costs = term.get('costs_eur', {})
        if not isinstance(costs, dict) or set(costs)-set(COSTS):
            raise ValueError('Unknown cost category')
        missing = [k for k in COSTS if costs.get(k) is None]
        known = sum((euros(str(v)) if v not in (0, '0', '0.00') else Decimal(0)
                     for v in costs.values() if v is not None), Decimal(0))
        paid, asks, activity = {}, {}, {}
        for slot, ref in reviewed.items():
            data = ref['by_country'].get(country, {}) if ref else {}
            activity[slot] = (ref['market_activity'].get(country) if ref else None)
            if activity[slot] is None:
                activity[slot] = dict(scope='no_matched_observations', coverage='not_established',
                                      no_in_window_sale_observed=None)
            for label, target in [('paid', paid), ('ask', asks)]:
                if label in data:
                    # Slovenian-reference relevance is not a destination-market score.
                    target[slot] = {k: v for k, v in data[label].items()
                                    if k != 'reference_relevance'}
        p, a = scenario(paid, missing, known), scenario(asks, missing, known)
        signal = ('paid_spread' if p and p['after_known_costs_eur'] > 0 else
                  'ask_only_spread' if not p and a and a['after_known_costs_eur'] > 0 else None)
        net = (p['after_all_costs_eur'] if p and not p['unpriced_slots']
               and access == 'feasible' else None)
        results[country] = dict(access=access, access_proof=term.get('proof'),
                                known_costs_eur=known, missing_costs=missing,
                                paid=p, ask_context=a, estimated_net_eur=net,
                                review_signal=signal, review_candidate=bool(signal and access != 'unavailable'),
                                market_activity=activity,
                                manual_review=True, selling_time=None)
        # A separate provisional scenario: paid references are preferred per slot;
        # approximate evidence can fill gaps without becoming confirmed receipts.
        proxies = {slot: values[country] for slot, values in approximate.items() if country in values}
        if proxies:
            selected = dict(paid)
            for slot, stats in proxies.items():
                if slot not in selected:
                    selected[slot] = dict(stats, median_eur=stats['weighted_median_eur'],
                                          p25_eur=None, p75_eur=None)
            provisional = scenario(selected, missing, known)
            uses_proxy = any(slot not in paid for slot in proxies)
            results[country]['approximate_context'] = dict(
                basis='paid_preferred_else_weighted_sale_associated_ask_not_payment',
                proxy_references=proxies, uses_proxy=uses_proxy,
                scenario=provisional if uses_proxy else None,
                provisional_net_eur=(str(provisional['after_all_costs_eur']) if uses_proxy and
                    not provisional['unpriced_slots'] and not missing and access == 'feasible' else None))
            results[country]['approximate_review_candidate'] = bool(uses_proxy and
                provisional['after_known_costs_eur'] > 0 and access != 'unavailable')
    return results


def screen(candidate, rows, start, end):
    if not candidate['listing'].strip():
        raise ValueError('Missing acquisition identity')
    return dict(listing=candidate['listing'], start=str(start), end=str(end),
                destination_markets=evaluate(candidate['units'], evidence_index(rows, start, end),
                                             candidate['outlay_eur'], candidate.get('destination_terms')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate')
    parser.add_argument('sales')
    parser.add_argument('start', type=date.fromisoformat)
    parser.add_argument('end', type=date.fromisoformat)
    args = parser.parse_args()
    with open(args.candidate, encoding='utf8') as pc, open(args.sales, encoding='utf-8-sig', newline='') as sales:
        print(json.dumps(screen(json.load(pc), csv.DictReader(sales), args.start, args.end), default=str, indent=2))
