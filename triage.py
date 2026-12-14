"""Conservative discovery triage using the pinned Scanner A market snapshot."""
import argparse
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from resale import EU, cohort
from approximate_sales import reference_index as approximate_index

TERMINAL = {'expired', 'withdrawn', 'sold_unknown', 'verified_sale'}
STATES = TERMINAL | {'active', 'unresolved', 'fetch_failed', 'review_required'}
OFFER_TYPES = {'hardware', 'irrelevant', 'wanted_only', 'non_offer', 'unknown'}
STRATEGIES = {'component', 'complete_pc', 'partout', 'assembly'}


def proof(value):
    return isinstance(value, str) and value.strip().lower() not in {'', 'unknown', 'none'}


def stamp(value):
    if not isinstance(value, str) or not value.endswith('Z'):
        raise ValueError('UTC observation required')
    return datetime.fromisoformat(value)


def amount(value):
    try:
        d = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('Invalid EUR amount') from exc
    if not d.is_finite() or d < 0 or d != d.quantize(Decimal('.01')):
        raise ValueError('Invalid EUR amount')
    return d


def key(unit):
    if unit.get('kind') not in {'component', 'desktop'} or unit.get('basis') != 'item':
        return None
    try:
        return (unit['kind'], *cohort(unit))
    except (KeyError, ValueError, AttributeError, TypeError):
        return None


class MarketContext:
    def __init__(self, snapshot, document):
        self.revision = self.age = None
        self.fresh = False
        self.index, self.estimates, self.aliases, self.observations = {}, {}, {}, {}
        self.approximate_rows, self.approximate, self._filtered_approximate = [], {}, {}
        self.cutoff = stamp(document['cutoff'])
        limit = document.get('max_valuation_age_seconds')
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ValueError('Invalid explicit freshness limit')
        if snapshot is None:
            if document.get('valuation_revision') is not None:
                raise ValueError('Requested valuation is missing')
            return
        from scanners import verify
        body = verify(snapshot)
        self.revision = snapshot['revision']
        if document.get('valuation_revision') != self.revision:
            raise ValueError('Requested valuation revision differs')
        age = (self.cutoff - stamp(body['cutoff'])).total_seconds()
        if age < 0:
            raise ValueError('Future valuation')
        self.age = int(age)
        self.fresh = limit is not None and age <= limit
        self.index = {(r['kind'], *cohort(r)): r for r in body['references']}
        self.approximate_rows = body.get('approximate_sales', {}).get('rows', [])
        self.approximate = approximate_index(self.approximate_rows)
        self.aliases = {(a['source'], a['listing_id']): a['item'] for a in body['aliases']}
        for r in body['valuation_rows']:
            self.observations.setdefault(r['item_id'], []).append(r['observed_utc'])
        for e in body.get('resale_estimates', []):
            self.estimates.setdefault((key(e), e['country']), []).append(e)

    def excluded(self, row):
        ids = {row['listing']}
        alias = self.aliases.get((row.get('source'), row.get('listing_id')))
        if alias is not None:
            ids.add(alias)
        return ids

    def countries(self, unit):
        k = key(unit)
        return set(self.index.get(k, {}).get('by_country', {})) | set(self.approximate.get(k, {}))

    def prices(self, unit, country, excluded):
        k = key(unit)
        data = self.index.get(k, {}).get('by_country', {}).get(country, {})
        result, admitted, highs, withheld = {}, set(), [], False
        for label in ('paid', 'ask'):
            stats = data.get(label, {})
            ids = set(stats.get('ids', []))
            if ids & excluded:
                withheld = True
            if stats.get('n') and ids and not (ids & excluded):
                result[label] = {f: stats[f] for f in ('n', 'ids', 'min_eur', 'median_eur', 'max_eur')}
                result[label]['observation_dates_utc'] = sorted({t for i in ids for t in self.observations.get(i, [])})
                admitted.update(ids)
                highs.append(amount(stats['max_eur']))
        estimates = [e for e in self.estimates.get((k, country), [])
                     if e['evidence_ids'] and set(e['evidence_ids']) <= admitted]
        highs.extend(amount(e['price_high_eur']) for e in estimates)
        original = self.approximate.get(k, {}).get(country, {})
        if set(original.get('ids', [])) & excluded:
            withheld = True
        cache_key = tuple(sorted(excluded))
        if cache_key not in self._filtered_approximate:
            self._filtered_approximate[cache_key] = approximate_index(self.approximate_rows, excluded)
        proxy = self._filtered_approximate[cache_key].get(k, {}).get(country)
        if proxy:
            highs.append(amount(proxy['max_eur']))  # research signal, not a paid price or hard upper bound
        result = dict(country=country, cohort=list(k) if k else None, paid=result.get('paid'),
                      asks=result.get('ask'), estimates=estimates, self_reference_withheld=withheld,
                      highest_supported_eur=str(max(highs)) if highs else None)
        if proxy:
            result['approximate_sale_context'] = proxy
        return result


def economic_signals(row, market):
    """Use observed maxima and reviewed estimates as signals, never true upper bounds."""
    ask = row.get('ask_eur')
    if ask is None or amount(ask) <= 0 or market.revision is None:
        return [], False
    ask = amount(ask)
    excluded = market.excluded(row)
    review = row.get('economic_review') or {}
    scenarios = review.get('scenarios') or []
    complete = (market.fresh and row.get('origin') in EU and proof(row.get('source'))
                and proof(row.get('listing_id')) and proof(review.get('proof'))
                and review.get('all_plausible_strategies_reviewed') is True
                and review.get('all_plausible_destinations_reviewed') is True
                and review.get('unknown_value_units') is False and bool(scenarios))
    # Cheap direct-match markers, even when complete route review is unavailable.
    if not scenarios and row.get('kind') in {'component', 'desktop'} and proof(row.get('match_proof')):
        unit = dict(row.get('match') or {}, kind=row['kind'], slot='direct', confirmed=True)
        if key(unit):
            scenarios = [dict(strategy='component' if unit['kind']=='component' else 'complete_pc',
                              country=c, units=[unit], minimum_outlay_eur=str(ask))
                         for c in sorted(market.countries(unit))]
    result, seen, supported = [], set(), set()
    for s in scenarios:
        identity = (s.get('strategy'), s.get('country'))
        if identity[0] not in STRATEGIES or identity[1] not in EU or identity in seen:
            raise ValueError('Unique valid strategy and destination required')
        seen.add(identity)
        outlay = amount(s.get('minimum_outlay_eur', str(ask)))
        if outlay < ask:
            raise ValueError('Scenario outlay below acquisition ask')
        units = s.get('units') or []
        slots = [str(u.get('slot') or '').strip().lower() for u in units]
        if '' in slots or len(set(slots)) != len(slots):
            raise ValueError('Unique physical resale slots required')
        for u in units:
            if u.get('confirmed') is True and key(u):
                supported.update((identity[0], c) for c in market.countries(u)
                                 if market.approximate.get(key(u), {}).get(c) or
                                 any(market.index.get(key(u), {}).get('by_country', {}).get(c, {}).get(t, {}).get('n')
                                     for t in ('paid', 'ask')))
        prices = [dict(slot=u['slot'], **market.prices(u, identity[1], excluded))
                  for u in units if u.get('confirmed') is True and key(u)]
        fully_priced = bool(units) and len(prices)==len(units) and all(p['highest_supported_eur'] is not None for p in prices)
        receipts = sum((amount(p['highest_supported_eur']) for p in prices
                        if p['highest_supported_eur'] is not None), Decimal(0))
        paid_complete = fully_priced and all(p['paid'] is not None for p in prices)
        # Direct/whole-system routes cannot substitute a different acquisition cohort.
        if identity[0] in {'component', 'complete_pc'}:
            expected = 'component' if identity[0]=='component' else 'desktop'
            acquisition = dict(row.get('match') or {}, kind=row.get('kind'))
            direct_ok = (row.get('kind') == expected and proof(row.get('match_proof')) and
                         len(units)==1 and key(acquisition) is not None and key(acquisition)==key(units[0]))
        else:
            direct_ok = ((identity[0]=='partout' and row.get('kind') in {'desktop','bundle'} and
                          all(u.get('kind')=='component' for u in units)) or
                         (identity[0]=='assembly' and len(units)==1 and units[0].get('kind')=='desktop'))
        eligible = (paid_complete and direct_ok and proof(s.get('proof')) and
                    not any(p['self_reference_withheld'] for p in prices))
        complete = complete and eligible
        result.append(dict(strategy=identity[0], country=identity[1], minimum_outlay_eur=str(outlay),
                           priced_units=prices, unpriced_slots=sorted(set(slots)-{p['slot'].strip().lower() for p in prices if p['highest_supported_eur'] is not None}),
                           highest_supported_receipts_eur=str(receipts) if fully_priced else None,
                           priced_subset_eur=str(receipts) if any(p['highest_supported_eur'] is not None for p in prices) else None,
                           paid_complete=paid_complete, review_eligible=eligible,
                           positive_gross_signal=receipts>outlay, review_proof=s.get('proof')))
    # Never defer because a country with usable evidence was omitted. Explicit reviewed
    # unavailable routes may be listed, but no implicit geography exclusion.
    unavailable = set()
    for r in review.get('unavailable_destinations', []):
        if r.get('strategy') not in STRATEGIES or r.get('country') not in EU or not proof(r.get('proof')):
            raise ValueError('Reviewed unavailable destination requires proof')
        unavailable.add((r['strategy'], r['country']))
    return result, bool(result) and complete and supported <= (seen | unavailable) and not (seen & unavailable)


def screen(row, market):
    for field in ('listing', 'url'):
        if not proof(row.get(field)):
            raise ValueError(f'Missing {field}')
    if stamp(row['observed_utc']) > market.cutoff:
        raise ValueError('Future acquisition observation')
    status = row.get('status', 'unresolved')
    kind = row.get('offer_type', 'unknown')
    if status not in STATES or kind not in OFFER_TYPES:
        raise ValueError('Invalid reviewed status or offer type')
    result = dict(listing=row['listing'], url=row['url'], observed_utc=row['observed_utc'],
                  decision='retain', reason='insufficient_or_potential_value', evidence=None,
                  valuation_revision=market.revision, markers=[])
    if status in {'fetch_failed', 'review_required'}:
        return dict(result, reason='unresolved_access_or_identity')
    if status in TERMINAL and proof(row.get('status_proof')):
        return dict(result, decision='archive', reason=status, evidence=row['status_proof'])
    if proof(row.get('offer_proof')):
        if (kind in {'wanted_only', 'non_offer'} and row.get('hardware_possible') is not True) or (kind=='irrelevant' and row.get('hardware_possible') is False):
            return dict(result, decision='exclude', reason=kind, evidence=row['offer_proof'])
    if status != 'active' or kind != 'hardware' or not proof(row.get('status_proof')):
        return result
    markers, complete = economic_signals(row, market)
    result['markers'] = markers
    if complete and not any(m['positive_gross_signal'] for m in markers):
        return dict(result, decision='deprioritize', reason='reviewed_scenarios_nonpositive',
                    evidence=row['economic_review']['proof'],
                    coverage_review={k: v for k, v in row['economic_review'].items() if k != 'scenarios'})
    if markers and not market.fresh:
        result['reason'] = 'valuation_freshness_unestablished'
    elif any(m['positive_gross_signal'] for m in markers):
        result['reason'] = 'potential_gross_value'
    return result


def triage(document, snapshot=None):
    market = MarketContext(snapshot, document)
    latest = {}
    count = 0
    for row in document['observations']:
        count += 1
        if not proof(row.get('listing')) or stamp(row['observed_utc']) > market.cutoff:
            raise ValueError('Invalid discovery identity or time')
        old = latest.get(row['listing'])
        if old is not None:
            delta = stamp(row['observed_utc']) - stamp(old['observed_utc'])
            if not delta and row != old:
                raise ValueError('Reconcile conflicting simultaneous observations')
            if delta.total_seconds() <= 0:
                continue
        latest[row['listing']] = row
    decisions = [screen(row, market) for _, row in sorted(latest.items())]
    counts = {d: sum(r['decision']==d for r in decisions) for d in ('retain','archive','exclude','deprioritize')}
    queue = [r for r in decisions if r['decision']=='retain']
    queue.sort(key=lambda r: r['reason']!='potential_gross_value')
    return dict(cutoff=document['cutoff'], valuation_revision=market.revision,
                valuation_age_seconds=market.age, valuation_freshness_established=market.fresh,
                observations=count, unique_reviewed_listing_ids=len(decisions), counts=counts,
                detail_queue=[r['listing'] for r in queue], decisions=decisions,
                scope='reviewed_input_only_not_market_coverage')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('valuation', type=Path, nargs='?')
    args = parser.parse_args()
    document = json.loads(args.input.read_text(encoding='utf-8-sig'))
    snapshot = json.loads(args.valuation.read_text(encoding='utf-8-sig')) if args.valuation else None
    print(json.dumps(triage(document, snapshot), indent=2))
