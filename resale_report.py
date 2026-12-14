"""Two-block resale presentation; reviewed forecasts stay distinct from facts."""
from decimal import Decimal

from resale import EU, MATCH, cohort
from tracking import euros


def key(row):
    return (row['kind'], *cohort(row))


def price_ids(reference, country):
    data = reference.get('by_country', {}).get(country, {})
    return {i for label in ('paid', 'ask') for i in data.get(label, {}).get('ids', [])}


def validate_estimates(estimates, index):
    """Explicit, evidence-linked judgments. No inferred price/time relationship."""
    seen, result = set(), []
    for e in estimates:
        k, country, scenario = key(e), e['country'], e['scenario']
        identity = (k, country, scenario)
        if country not in EU or scenario not in {'quick', 'typical', 'patient'} or identity in seen:
            raise ValueError('Invalid or duplicate resale estimate')
        seen.add(identity)
        ref = index.get(k, {})
        ids = e['evidence_ids']
        if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids) or not set(ids) <= price_ids(ref, country):
            raise ValueError('Estimate needs admitted same-country price evidence')
        low, high = euros(e['price_low_eur']), euros(e['price_high_eur'])
        if low > high:
            raise ValueError('Reversed price range')
        days = e.get('days')
        if days is not None and (not isinstance(days, list) or len(days) != 2 or
                any(type(d) is not int or d < 0 for d in days) or days[0] > days[1]):
            raise ValueError('Invalid estimated days range')
        for field in ('rationale', *(['timing_basis'] if days is not None else [])):
            if not isinstance(e.get(field), str) or not e[field].strip() or e[field].strip().lower() == 'unknown':
                raise ValueError('Missing estimate rationale or timing basis')
        result.append(dict(zip(('kind', *MATCH), k), country=country, scenario=scenario,
                           price_low_eur=str(low), price_high_eur=str(high), days=days,
                           evidence_ids=sorted(ids), rationale=e['rationale'],
                           timing_basis=e.get('timing_basis') if days is not None else None,
                           estimate_basis='reviewed_estimate_not_calibrated'))
    return sorted(result, key=lambda e: (key(e), e['country'], e['scenario']))


def observed(stats):
    if not stats or not stats['n']:
        return dict(n=0, observed_range_eur=None, middle_half_eur=None, median_eur=None,
                    singleton=False)
    return dict(n=stats['n'], observed_range_eur=[stats['min_eur'], stats['max_eur']],
                middle_half_eur=[stats['p25_eur'], stats['p75_eur']] if stats['p25_eur'] is not None else None,
                median_eur=stats['median_eur'], singleton=stats['n'] == 1,
                evidence_ids=stats['ids'])


def resale_view(reference, estimates=(), sold_by_country=None):
    """HR supports SI separately and may also be a direct EU destination."""
    countries = reference.get('by_country', {})
    k = key(reference)

    def country_view(country):
        data = countries.get(country, {})
        admitted_ids = price_ids(reference, country)
        forecasts = [e for e in estimates if key(e) == k and e['country'] == country
                     and set(e['evidence_ids']) <= admitted_ids]
        result = dict(country=country, paid=observed(data.get('paid')))
        if sold_by_country is not None:
            series = sold_by_country.get(country, {})
            result['price_evidence_order'] = ['paid', 'pre_marker_ask',
                                              'marker_displayed_ask', 'asks']
            proxies = {}
            for name in ('pre_marker_ask', 'marker_displayed_ask'):
                stats = series.get(name)
                proxies[name] = dict(observed(stats),
                                     price_type='historical_ask_not_payment',
                                     first_marker_observed_utc=stats['first_marker_observed_utc'] if stats else None,
                                     last_marker_observed_utc=stats['last_marker_observed_utc'] if stats else None)
            result['sold_associated_asks'] = proxies
            result['unique_sold_proxy_items'] = len({item for s in series.values() for item in s['ids']})
        result.update(asks=observed(data.get('ask')),
                      activity=reference.get('market_activity', {}).get(country),
                      price_time_estimates=forecasts, timing_status='reviewed_estimate' if any(
                          e['days'] is not None for e in forecasts) else 'unknown')
        return result

    return dict(slovenian_market=dict(SI=country_view('SI'), HR_comparator=country_view('HR'),
                                      pooled=False),
                eu_resale={c: country_view(c) for c in
                           sorted(set(countries) | set(sold_by_country or {})) if c != 'SI'})


def market_views(references, estimates, sold_associated=None):
    """Report exact matched paid and ask proxies; never add proxies to references.

    None preserves the v1 view for verification of archived snapshots.
    """
    if sold_associated is None:
        return [dict(zip(('kind', *MATCH), key(ref)), **resale_view(ref, estimates))
                for ref in references]
    index = {key(ref): ref for ref in references}
    proxies = {}
    for series in sold_associated['series']:
        k = key(series)
        index.setdefault(k, dict(zip(('kind', *MATCH), k)))
        proxies.setdefault(k, {}).setdefault(series['origin'], {})[series['series']] = series
    return [dict(zip(('kind', *MATCH), k),
                 **resale_view(index[k], estimates, proxies.get(k, {})))
            for k in sorted(index)]


def route_view(units, index, destinations, estimates, outlay):
    """Show ranges per country and unit; don't invent a portfolio sale duration."""
    views = []
    for u in units:
        if u.get('confirmed') is True:
            ref = index.get(key(u), dict(zip(('kind', *MATCH), key(u))))
            views.append(dict(slot=u['slot'], sku=u['sku'], condition=u['condition'],
                              box=u['box'], **resale_view(ref, estimates)))
        else:
            views.append(dict(slot=u['slot'], condition='unknown', unconfirmed=True))

    def destination(country):
        d = destinations.get(country)
        if d is None:
            return None
        paid = d['paid']
        complete = paid and not paid['unpriced_slots'] and all(
            s['p25_eur'] is not None and s['p75_eur'] is not None for s in paid['priced_slots'].values())
        gross, net = None, None
        if complete:
            low = sum(Decimal(s['p25_eur']) for s in paid['priced_slots'].values())
            high = sum(Decimal(s['p75_eur']) for s in paid['priced_slots'].values())
            gross = [str(low), str(high)]
            if d['estimated_net_eur'] is not None:
                cost = paid['subtotal_eur'] - d['estimated_net_eur']
                net = [str(low-cost), str(high-cost)]
        paired = []
        if len(units) == 1 and units[0].get('confirmed') is True:
            ref = index.get(key(units[0]), {})
            for e in estimates:
                if key(e) != key(units[0]) or e['country'] != country or not set(e['evidence_ids']) <= price_ids(ref, country):
                    continue
                pair = dict(e, conditional_net_range_eur=None)
                if d['access'] == 'feasible' and not d['missing_costs']:
                    cost = Decimal(str(outlay)) + d['known_costs_eur']
                    pair['conditional_net_range_eur'] = [str(Decimal(e[k])-cost) for k in ('price_low_eur', 'price_high_eur')]
                paired.append(pair)
        return dict(observed_middle_half_sum_eur=gross, conditional_net_range_eur=net,
                    price_time_estimates=paired,
                    range_basis='sum_of_observed_quartiles_not_forecast',
                    selling_time_days=None, access=d['access'])

    return dict(slovenian_market=dict(SI=destination('SI'), HR_comparator=destination('HR')),
                eu_resale={c: destination(c) for c in sorted(destinations) if c != 'SI'},
                unit_evidence=views, portfolio_selling_time_days=None)
