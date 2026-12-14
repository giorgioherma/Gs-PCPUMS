import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from triage import triage

CUT = '2026-12-14T12:00Z'
MATCH = dict(sku='exact gpu', condition='used_working', warranty='none', months_left='unknown',
             transfer='unknown', box='no', receipt='no', accessories='standard', seller='private', basis='item')


def row(**extra):
    return dict(listing='a', source='fixture', listing_id='a', url='https://example.org/a',
                observed_utc='2026-12-14T10:00Z', status='active', status_proof='reviewed page',
                offer_type='hardware', kind='component', origin='SI', match=MATCH.copy(),
                match_proof='fixture', ask_eur='120') | extra


def stats(price, item='peer'):
    return dict(n=1, ids=[item], min_eur=str(price), median_eur=str(price), max_eur=str(price))


def snapshot(*, countries=None, estimates=None, aliases=None, cutoff=CUT):
    # Isolated fixture: the real verification boundary has a separate integration test.
    return dict(revision='fixture', cutoff=cutoff, references=[dict(MATCH, kind='component',
                by_country={'SI': {'paid': stats(100)}} if countries is None else countries)],
                resale_estimates=estimates or [], aliases=aliases or [],
                valuation_rows=[dict(item_id='peer', observed_utc='2026-12-14T09:00Z')])


def scenario(country='SI', **extra):
    return dict(strategy='component', country=country, proof='reviewed exit',
                units=[dict(MATCH, kind='component', slot='gpu', confirmed=True)], minimum_outlay_eur='120') | extra


def economic(*scenarios, **extra):
    return dict(all_plausible_strategies_reviewed=True, all_plausible_destinations_reviewed=True,
                unknown_value_units=False, proof='reviewed complete strategy and destination coverage',
                scenarios=list(scenarios or [scenario()])) | extra


class Triage(unittest.TestCase):
    def run_triage(self, *rows, market=None, **extra):
        doc = dict(cutoff=CUT, observations=list(rows), valuation_revision=market['revision'] if market else None,
                   max_valuation_age_seconds=0) | extra
        with patch.dict(sys.modules, {'scanners': SimpleNamespace(verify=lambda s: s)}):
            return triage(doc, market)

    def decision(self, r, market=None, **extra):
        return self.run_triage(r, market=market, **extra)['decisions'][0]

    def test_explicit_nonoffer(self):
        for k in ('wanted_only', 'non_offer'):
            self.assertEqual(self.decision(row(offer_type=k, offer_proof='reviewed'))['decision'], 'exclude')
            self.assertEqual(self.decision(row(offer_type=k))['decision'], 'retain')
            self.assertEqual(self.decision(row(offer_type=k, offer_proof='reviewed', hardware_possible=True))['decision'], 'retain')

    def test_irrelevant_requires_explicit_no_hardware(self):
        for possible in (True, None):
            self.assertEqual(self.decision(row(offer_type='irrelevant', offer_proof='reviewed', hardware_possible=possible))['decision'], 'retain')
        self.assertEqual(self.decision(row(offer_type='irrelevant', offer_proof='reviewed', hardware_possible=False))['decision'], 'exclude')

    def test_terminal_and_failed_access(self):
        self.assertEqual(self.decision(row(status='expired', status_proof='source expiry'))['decision'], 'archive')
        self.assertEqual(self.decision(row(status='expired', status_proof=None))['decision'], 'retain')
        self.assertEqual(self.decision(row(status='fetch_failed', offer_type='wanted_only', offer_proof='old evidence'))['decision'], 'retain')

    def test_uncertain_hardware_not_filtered(self):
        for condition in ('faulty', 'untested', 'unknown', 'new_sealed'):
            self.assertEqual(self.decision(row(match=dict(MATCH, condition=condition)), snapshot())['decision'], 'retain')
        self.assertEqual(self.decision(row(kind='bundle', match=None), snapshot())['decision'], 'retain')

    def test_market_derived_not_supplied_receipts(self):
        r = row(economic_review=economic(scenario(optimistic_receipts_eur='9999')))
        d = self.decision(r, snapshot())
        self.assertEqual(d['decision'], 'deprioritize')
        self.assertEqual(d['markers'][0]['highest_supported_receipts_eur'], '100')
        d = self.decision(r, snapshot(countries={'SI': {'paid':stats(150)}}))
        self.assertEqual(d['reason'], 'potential_gross_value')
        self.assertEqual(d['decision'], 'retain')
        self.assertEqual(self.decision(r)['decision'], 'retain')

    def test_eu_route_missing_or_positive_survives(self):
        m = snapshot(countries={'SI':{'paid':stats(100)}, 'DE':{'paid':stats(150)}})
        self.assertEqual(self.decision(row(economic_review=economic()),m)['decision'],'retain')
        d = self.decision(row(economic_review=economic(scenario(),scenario('DE'))),m)
        self.assertTrue(d['markers'][1]['positive_gross_signal'])
        self.assertEqual(d['decision'],'retain')

    def test_ask_only_and_partial_bundle_remain(self):
        m = snapshot(countries={'SI':{'ask':stats(80)}})
        self.assertEqual(self.decision(row(economic_review=economic()),m)['decision'],'retain')
        r = row(kind='bundle',match=None,economic_review=economic(scenario(strategy='partout',units=[dict(MATCH,kind='component',confirmed=True,slot='gpu'),dict(slot='psu',kind='component',confirmed=False)])))
        d=self.decision(r,snapshot())
        self.assertEqual(d['decision'],'retain')
        self.assertEqual(d['markers'][0]['unpriced_slots'],['psu'])

    def test_stale_missing_or_future_revision(self):
        r = row(economic_review=economic())
        self.assertEqual(self.decision(r,snapshot(),max_valuation_age_seconds=None)['decision'],'retain')
        self.assertEqual(self.decision(r,snapshot(cutoff='2026-12-13T12:00Z'))['decision'],'retain')
        self.assertEqual(self.decision(row(ask_eur='50'),snapshot(),max_valuation_age_seconds=None)['reason'],'valuation_freshness_unestablished')
        for kwargs in (dict(valuation_revision='other'),dict(max_valuation_age_seconds=-1)):
            with self.assertRaises(ValueError):
                self.decision(r,snapshot(),**kwargs)
        with self.assertRaises(ValueError):
            self.decision(r,snapshot(cutoff='2026-12-15T12:00Z'))

    def test_self_alias_and_unverified_coverage(self):
        m=snapshot(countries={'SI':{'paid':stats(100,'old-a')}},aliases=[dict(source='fixture',listing_id='a',item='old-a')])
        r=row(economic_review=economic())
        d=self.decision(r,m)
        self.assertEqual(d['decision'],'retain')
        self.assertTrue(d['markers'][0]['priced_units'][0]['self_reference_withheld'])
        for e in (economic(all_plausible_strategies_reviewed=False),economic(all_plausible_destinations_reviewed=False),economic(unknown_value_units=True)):
            self.assertEqual(self.decision(row(economic_review=e),snapshot())['decision'],'retain')
        with self.assertRaises(ValueError):
            self.decision(row(ask_eur='130',economic_review=economic()),snapshot())

    def test_forecast_upper_and_cheap_direct_marker(self):
        m=snapshot(estimates=[dict(MATCH,kind='component',country='SI',price_high_eur='140',evidence_ids=['peer'])])
        d=self.decision(row(economic_review=economic()),m)
        self.assertEqual(d['markers'][0]['highest_supported_receipts_eur'],'140')
        self.assertEqual(d['reason'],'potential_gross_value')
        self.assertEqual(self.decision(row(ask_eur='90'),snapshot())['reason'],'potential_gross_value')

    def test_latest_counts_and_prioritization(self):
        a=row(offer_type='wanted_only',offer_proof='reviewed')
        b=row(observed_utc='2026-12-14T11:00Z')
        c=row(listing='b',status='expired',status_proof='source expiry')
        d=row(listing='c',listing_id='c',ask_eur='50')
        r=self.run_triage(a,b,b,c,d,market=snapshot())
        self.assertEqual(r['unique_reviewed_listing_ids'],3)
        self.assertEqual(r['observations'],5)
        self.assertEqual(r['detail_queue'],['c','a'])
        self.assertEqual(r['counts'],dict(retain=2,archive=1,exclude=0,deprioritize=0))
        with self.assertRaises(ValueError):
            self.run_triage(a,row())

    def test_verifier_failure_not_ignored(self):
        with patch.dict(sys.modules, {'scanners': SimpleNamespace(verify=lambda s: (_ for _ in ()).throw(ValueError('bad revision')))}):
            with self.assertRaisesRegex(ValueError,'bad revision'):
                triage(dict(cutoff=CUT,observations=[row()],valuation_revision='fixture'),snapshot())
