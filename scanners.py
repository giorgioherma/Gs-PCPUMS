"""Independent offline market and opportunity workflows over reviewed evidence."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from decimal import Decimal

from discovery import review, review_contents
from evidence import evidence
from exits import evaluate
from lifecycle import replay, sale_outcomes, text
from resale import EU, MATCH, STATES, FLAGS, cohort
from resale_report import market_views, route_view, validate_estimates
from risk import assess, summarize_reviews
from tracking import euros, utc
from supporting_values import build_groups, unit_context, group_row
from sold_prices import build as sold_prices, summarize as summarize_sold_prices
from approximate_sales import build as approximate_sales, removal_inputs, reference_index as approximate_index

SCHEMA = 'scanner-market-v1'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()


def index_rows(rows, ordinary, start, end):
    """Price evidence may include targeted sales; supply counts use ordinary sample only."""
    sampled = {(r['kind'], *cohort(r)): r for r in evidence(ordinary, start, end)}
    refs = evidence(rows, start, end)
    for r in refs:
        key = (r['kind'], *cohort(r))
        r['market_activity'] = sampled.get(key, {}).get('market_activity', {})
    return refs


def project_row(event, item, match, status):
    row = dict(match, item_id=item, origin=event['origin'], kind=event['kind'],
               observed_utc=event['observed_utc'], url=event['url'], status=status,
               ask_eur=event.get('ask_eur') or '', paid_eur=event.get('paid_eur') or '',
               sold=event.get('sold') or '', proof=event.get('proof') or '',
               evidence=event['evidence'])
    return row


def market(document):
    """Produce a content-addressed, dated valuation view. No file/network writes."""
    cutoff = utc(document['cutoff'])
    start = date.fromisoformat(document['start'])
    end = cutoff.date()
    if start > end:
        raise ValueError('Invalid window')
    archive_revision = text(document, 'archive_revision')
    coverage = document['coverage']
    if not isinstance(coverage, list):
        raise ValueError('Coverage records required')
    state = replay(document['observations'], cutoff)
    items = {i['item']: i for i in state['items']}
    selected, gaps, ordinary, rows, admissions, group_rows = {}, [], [], [], [], []
    for selection in sorted(document['selections'], key=lambda s: s['item']):
        key = text(selection, 'item')
        purpose = selection['purpose']
        if key in selected or key not in items or purpose not in {'market_sample', 'sale_research'}:
            raise ValueError('Reconcile selection identity and purpose')
        selected[key] = selection
        at = utc(selection['selected_utc'])
        text(selection, 'selection_proof')
        item = items[key]
        if at > cutoff:
            raise ValueError('Future selection')
        if purpose == 'market_sample' and any(utc(e['observed_utc']) <= at and
                e['status'] in {'verified_sale', 'sold_unknown', 'expired', 'withdrawn'}
                for e in item['history']):
            raise ValueError('Ordinary selection must precede observed outcome')
        risk = assess(dict(selection.get('risk', {}), listing=key))
        admission = dict(item=key, purpose=purpose, selected_utc=selection['selected_utc'],
                         selection_proof=selection['selection_proof'], risk=risk)
        admissions.append(admission)
        def gap(reason):
            gaps.append(dict(item=key, reason=reason, purpose=purpose))
        if selection.get('admitted') is not True:
            gap('pending reviewed admission')
            continue
        admission['admission_proof'] = text(selection, 'admission_proof')
        if item['origin'] not in EU or item['status'] == 'review_required':
            gap('unknown origin or conflicting lifecycle')
            continue
        if purpose == 'sale_research' and item['status'] != 'verified_sale':
            gap('targeted sale research requires verified payment')
            continue
        event = item['verified_payment'] or max(
            (s['last_success'] for s in item['sources'] if s['last_success']),
            key=lambda r: (utc(r['observed_utc']), r['source'], r['listing_id']), default=None)
        if event is None:
            gap('no successful observation')
            continue
        if item['kind'] == 'bundle':
            gap('bundle total is not an individual component price')
            continue
        if event.get('supporting_group') is not None and not event.get('match'):
            if item['kind'] != 'component':
                gap('group-only evidence must be a standalone component')
                continue
            if item['status'] == 'active':
                asks = {euros(s['last_success']['ask_eur']) for s in item['sources']
                        if s['last_success'] and s['last_success']['status'] == 'active'
                        and s['last_success'].get('ask_eur')}
                if (item['failed_refresh'] or not event.get('ask_eur') or len(asks) != 1
                        or any(s['last_success'] and s['last_success']['status'] == 'active'
                               and s['last_success'].get('supporting_group') != event['supporting_group']
                               for s in item['sources'])):
                    gap('group-only ask not refreshed, unknown or conflicting')
                    continue
            if item['status'] not in {'active', 'verified_sale'} or event['status'] != item['status']:
                gap('group-only price unavailable')
                continue
            group = group_row(event, key, start, cutoff)
            if group is None:
                gap('group-only evidence incomplete or outside window')
                continue
            group_rows.append(group)
            admission['group_only'] = True
            continue
        if not event.get('match'):
            gap('missing reviewed hardware cohort')
            continue
        match = {k: event['match'][k] for k in MATCH}
        cohort(match)
        text(event, 'match_proof')
        status = item['status']
        if status == 'verified_sale' and not event.get('sold'):
            gap('verified payment without sale date')
            continue
        active_asks = {euros(s['last_success']['ask_eur']) for s in item['sources']
                       if s['last_success'] and s['last_success']['status'] == 'active' and
                       s['last_success'].get('ask_eur')}
        if status == 'active' and (item['failed_refresh'] or not event.get('ask_eur') or len(active_asks) != 1):
            gap('active price not refreshed, unknown or conflicting')
            status = 'unresolved'
        if purpose == 'market_sample' and status == 'active':
            # Keep same-source, same-cohort active revisions for cut counts only.
            for previous in item['history']:
                if (previous['source'], previous['listing_id']) != (event['source'], event['listing_id']):
                    continue
                if (previous['status'] == 'active' and previous.get('ask_eur') and
                    previous.get('match') == event['match'] and previous.get('match_proof') and
                    utc(previous['observed_utc']) < utc(event['observed_utc'])):
                    r = project_row(previous, key, match, 'active')
                    ordinary.append(r)
                    rows.append(r)
        r = project_row(event, key, match, status)
        rows.append(r)
        if purpose == 'market_sample':
            ordinary.append(r)
    # Retain exact source aliases even for excluded items for self-comparison checks.
    aliases = [dict(item=i['item'], source=s['source'], listing_id=s['listing_id'])
               for i in state['items'] for s in i['sources']]
    risk_summary = summarize_reviews(a['risk'] for a in admissions)
    risk_summary['flagged_valuation_items'] = sorted(
        set(risk_summary['flagged_items']) & ({r['item_id'] for r in rows} | {r['item'] for r in group_rows}))
    references = index_rows(rows, ordinary, start, end)
    estimates = validate_estimates(document.get('resale_estimates', []),
                                   {(r['kind'], *cohort(r)): r for r in references})
    tracked_sales = sale_outcomes(state, selected)
    result = dict(schema=SCHEMA, cutoff=document['cutoff'], start=document['start'],
                  resale_estimates=estimates, resale_reporting_version=2,
                  risk_summary=risk_summary,
                  archive_revision=archive_revision, coverage=coverage, selections=admissions,
                  gaps=gaps, aliases=aliases, ordinary_rows=ordinary, valuation_rows=rows,
                  references=references,
                  lifecycle_counts=dict(unique_items=state['unique_items'], observations=state['observations']),
                  followups=state['followups'], sale_tracking=tracked_sales,
                  sold_associated=sold_prices(state, selected, start, cutoff, aliases, admissions,
                                              tracked_sales['items']))
    result['resale_reporting'] = market_views(references, estimates, result['sold_associated'])
    result['approximate_sales'] = approximate_sales(removal_inputs(state, selected), result['sold_associated'],
        start, cutoff, aliases, admissions, tracked_sales['items'])
    risk_summary['flagged_sold_associated_items'] = sorted(
        set(risk_summary['flagged_items']) & {r['item'] for r in result['sold_associated']['rows']})
    if 'supporting_annotations' in document or group_rows:
        annotations = sorted(document.get('supporting_annotations', []), key=lambda a: a['item'])
        result['supporting_annotations'] = annotations
        if group_rows:
            result['supporting_group_rows'] = group_rows
        result['supporting_references'] = build_groups(rows, references, annotations, group_rows, start, cutoff)
    if 'hwindex' in document:
        from hwindex import validate as validate_hwindex
        result['hwindex'] = validate_hwindex(document['hwindex'], document['cutoff'])
    return dict(result, revision=digest(result))


def verify(snapshot):
    body = {k: v for k, v in snapshot.items() if k != 'revision'}
    if body.get('schema') != SCHEMA or snapshot.get('revision') != digest(body):
        raise ValueError('Invalid valuation revision')
    if 'hwindex' in body:
        from hwindex import validate as validate_hwindex
        validate_hwindex(body['hwindex'], body['cutoff'])
    if body['references'] != index_rows(body['valuation_rows'], body['ordinary_rows'],
                                       date.fromisoformat(body['start']), utc(body['cutoff']).date()):
        raise ValueError('Valuation references do not reproduce')
    if 'sold_associated' in body:
        proxy = body['sold_associated']
        if proxy['series'] != summarize_sold_prices(proxy['rows'], date.fromisoformat(body['start']),
                                                     utc(body['cutoff']), body['aliases'], body['selections'],
                                                     body['sale_tracking']['items']):
            raise ValueError('Sold-associated references do not reproduce')
    if 'approximate_sales' in body:
        approximate = body['approximate_sales']
        if approximate != approximate_sales(approximate['removal_inputs'], body['sold_associated'],
                date.fromisoformat(body['start']), utc(body['cutoff']), body['aliases'],
                body['selections'], body['sale_tracking']['items']):
            raise ValueError('Approximate sale references do not reproduce')
    if any(k in body for k in ('resale_estimates', 'resale_reporting', 'resale_reporting_version')):
        estimates = validate_estimates(body['resale_estimates'],
                                       {(r['kind'], *cohort(r)): r for r in body['references']})
        version = body.get('resale_reporting_version', 1)
        if type(version) is not int or version not in {1, 2} or (version == 2 and 'sold_associated' not in body):
            raise ValueError('Invalid resale reporting version')
        proxies = body['sold_associated'] if version == 2 else None
        if estimates != body['resale_estimates'] or market_views(body['references'], estimates, proxies) != body['resale_reporting']:
            raise ValueError('Resale reporting does not reproduce')
    if any(k in body for k in ('supporting_annotations', 'supporting_references', 'supporting_group_rows')):
        groups = body.get('supporting_group_rows', [])
        alias_index = {(a['source'], a['listing_id']): a['item'] for a in body['aliases']}
        group_admissions = {a['item']: a for a in body['selections'] if a.get('group_only') is True}
        if set(group_admissions) != {r['item'] for r in groups}:
            raise ValueError('Missing group-only admission')
        for r in groups:
            a = group_admissions[r['item']]
            if (alias_index.get((r['source'], r['listing_id'])) != r['item']
                    or not text(a, 'admission_proof') or a['purpose'] not in {'market_sample', 'sale_research'}
                    or (a['purpose'] == 'sale_research' and r['status'] != 'verified_sale')):
                raise ValueError('Invalid group-only admission')
        if build_groups(body['valuation_rows'], body['references'], body['supporting_annotations'],
                        groups, date.fromisoformat(body['start']), utc(body['cutoff'])) != body['supporting_references']:
            raise ValueError('Supporting references do not reproduce')
    return body


def opportunity(document, snapshot):
    """Read a pinned valuation revision and review one acquisition once."""
    body = verify(snapshot)
    cutoff = utc(document['cutoff'])
    valuation_cutoff = utc(body['cutoff'])
    if valuation_cutoff > cutoff:
        raise ValueError('Future valuation revision')
    if document['valuation_revision'] != snapshot['revision']:
        raise ValueError('Requested valuation revision differs')
    state = replay(document['observations'], cutoff)
    items = {i['item']: i for i in state['items']}
    aliases = {(a['source'], a['listing_id']): a['item'] for a in body['aliases']}
    results, seen_refs = {}, set()
    for candidate in document['candidates']:
        key = text(candidate, 'item')
        if key not in items:
            raise ValueError('Candidate must link a canonical acquisition observation')
        if key in results:
            raise ValueError('Combine alternative routes under one acquisition')
        item = items[key]
        excluded = {key}
        excluded.update(aliases[(s['source'], s['listing_id'])] for s in item['sources']
                        if (s['source'], s['listing_id']) in aliases)
        if excluded & seen_refs:
            raise ValueError('Reconcile acquisition aliases across valuation and review')
        seen_refs.update(excluded)
        refs = index_rows([r for r in body['valuation_rows'] if r['item_id'] not in excluded],
                          [r for r in body['ordinary_rows'] if r['item_id'] not in excluded],
                          date.fromisoformat(body['start']), valuation_cutoff.date())
        index = {(r['kind'], *cohort(r)): r for r in refs}
        approximate = approximate_index(body.get('approximate_sales', {}).get('rows', []), excluded)
        supporting = build_groups([r for r in body['valuation_rows'] if r['item_id'] not in excluded], refs,
                                  [a for a in body.get('supporting_annotations', []) if a['item'] not in excluded],
                                  [r for r in body.get('supporting_group_rows', []) if r['item'] not in excluded],
                                  date.fromisoformat(body['start']), valuation_cutoff)
        active = [s['last_success'] for s in item['sources'] if s['last_success'] and
                  s['last_success']['status'] == 'active' and s['last_success'].get('ask_eur')]
        last = max(active, key=lambda r: (utc(r['observed_utc']), r['source'], r['listing_id']), default=None)
        ask = euros(last['ask_eur']) if last else None
        available = item['status'] == 'active' and not item['failed_refresh'] and ask is not None
        # Divergent cross-post asks need reconciliation before an actionable screen.
        available = available and len({euros(r['ask_eur']) for r in active}) == 1
        discovery = candidate.get('snapshot')
        hints = review(dict(discovery, listing=key)) if discovery is not None else None
        if hints and utc(hints['observed_utc']) > cutoff:
            raise ValueError('Future discovery snapshot')
        contents = None
        reviewed_condition = reviewed_box = 'unknown'
        condition_proof = last.get('match_proof') if last else None
        if (last and isinstance(last.get('match'), dict) and isinstance(condition_proof, str)
                and condition_proof.strip().lower() not in {'', 'unknown'}):
            match = last['match']
            if match.get('condition') in STATES:
                reviewed_condition = match['condition']
            if match.get('box') in FLAGS:
                reviewed_box = match['box']
        route_inputs = list(candidate.get('routes', []))
        if 'contents' in candidate:
            if item['kind'] not in {'desktop', 'bundle'} or any(r['strategy'] == 'partout' for r in route_inputs):
                raise ValueError('Reconcile reviewed contents and acquisition type')
            contents, automatic = review_contents(candidate['contents'])
            if automatic is not None:
                route_inputs.append(automatic)
        if item['kind'] == 'bundle' and contents is None and any(r['strategy'] == 'partout' for r in route_inputs):
            raise ValueError('Bundle part-out requires reviewed contents')
        routes, names = {}, set()
        for route in route_inputs:
            name = route['strategy']
            if name not in {'component', 'complete_pc', 'partout', 'assembly'} or name in names:
                raise ValueError('Unique reviewed strategy required')
            names.add(name)
            if not available:
                continue
            text(route, 'review_proof')
            # Assembly requires explicit total outlay including other inputs; no planner yet.
            outlay = euros(route['outlay_eur']) if name == 'assembly' else ask
            if outlay < ask:
                raise ValueError('Outlay below purchase price')
            if name == 'component' and (item['kind'] != 'component' or len(route['units']) != 1 or
                                         route['units'][0]['kind'] != 'component'):
                raise ValueError('Invalid component route')
            if name == 'complete_pc' and (item['kind'] != 'desktop' or len(route['units']) != 1 or
                                           route['units'][0]['kind'] != 'desktop'):
                raise ValueError('Invalid complete PC route')
            if name == 'partout' and (item['kind'] not in {'desktop', 'bundle'} or any(u['kind'] != 'component' for u in route['units'])):
                raise ValueError('Invalid part-out route')
            if name == 'assembly' and (len(route['units']) != 1 or route['units'][0]['kind'] != 'desktop'):
                raise ValueError('Assembly requires one reviewed final desktop')
            if name in {'component', 'complete_pc'} and last.get('match') and route['units'][0].get('confirmed') is True:
                if cohort(last['match']) != cohort(route['units'][0]):
                    raise ValueError('Resale unit differs from reviewed acquisition cohort')
            destinations = evaluate(route['units'], index, outlay, route.get('destination_terms'), approximate)
            for d in destinations.values():
                net = d['estimated_net_eur']
                d['estimated_roi_pct'] = (str((100 * net / (outlay + d['known_costs_eur'])).quantize(
                    Decimal('.01'))) if net is not None else None)
            routes[name] = dict(outlay_eur=str(outlay), review_proof=route['review_proof'],
                                destinations=destinations,
                                resale_reporting=route_view(route['units'], index, destinations,
                                                            body.get('resale_estimates', []), outlay))
            if name in {'component', 'partout'}:
                context = unit_context(route['units'], supporting)
                if context:
                    routes[name]['supporting_context'] = context
        positive = any(d['review_candidate'] for route in routes.values() for d in route['destinations'].values())
        approximate_positive = any(d.get('approximate_review_candidate', False)
                                   for route in routes.values() for d in route['destinations'].values())
        results[key] = dict(item=key, state=item['status'], last_success_utc=item['last_success_utc'],
                            acquisition_kind=item['kind'], reviewed_condition=reviewed_condition,
                            reviewed_box=reviewed_box, contents=contents,
                            failed_refresh=item['failed_refresh'], active_as_observed=available,
                            availability_recheck_required=True,
                            acquisition_age_seconds=int((cutoff-utc(last['observed_utc'])).total_seconds()) if last else None,
                            ask_eur=str(ask) if ask is not None else None, acquisition=last,
                            excluded_reference_items=sorted(excluded), discovery=hints,
                            risk=assess(dict(candidate.get('risk', {}), listing=key)), routes=routes,
                            positive_spread_review=positive, manual_review=True)
        if approximate_positive:
            results[key]['approximate_spread_review'] = True
    return dict(valuation_revision=snapshot['revision'], valuation_cutoff=body['cutoff'],
                valuation_age_seconds=int((cutoff-valuation_cutoff).total_seconds()),
                cutoff=document['cutoff'], archive_revision=text(document, 'archive_revision'),
                candidates=list(results.values()),
                interesting_listing_ids=[k for k, r in results.items() if r['positive_spread_review']],
                approximate_listing_ids=[k for k, r in results.items() if r.get('approximate_spread_review')],
                risk_summary=summarize_reviews(r['risk'] for r in results.values()),
                notification_dispatched=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='workflow', required=True)
    for name in ('market', 'opportunity'):
        p = sub.add_parser(name)
        p.add_argument('input', type=Path)
        if name == 'opportunity':
            p.add_argument('valuation', type=Path)
    args = parser.parse_args()
    doc = json.loads(args.input.read_text(encoding='utf-8-sig'))
    result = market(doc) if args.workflow == 'market' else opportunity(
        doc, json.loads(args.valuation.read_text(encoding='utf-8-sig')))
    print(json.dumps(result, indent=2, default=str))


if __name__ == '__main__':
    main()
