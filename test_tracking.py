import unittest

from test_resale import Resale as _Fixture
from tracking import compare, follow_up, utc, weekly_sales, value

SALE = _Fixture.base
del _Fixture


class Tracking(unittest.TestCase):
    launch = dict(SALE, item='A', origin='SI', status='listed', paid_eur='',
                  posted_utc='2026-12-01T00:00Z', observed_utc='2026-12-24T00:00Z',
                  last_active_utc='2026-12-23T00:00Z', event_utc='', ask_eur='110')

    def speed(self, *rows):
        return list(follow_up(rows, utc('2026-12-01T00:00Z'), utc('2026-12-25T00:00Z')))

    def test_deadlines_and_negotiation(self):
        sold = dict(self.launch, status='verified_sale', last_active_utc='2026-12-01T01:00Z',
                    event_utc='2026-12-02T00:00Z', paid_eur='98')
        late = dict(sold, item='C', event_utc='2026-12-22T00:00Z', paid_eur='102')
        r, = self.speed(sold, sold, dict(self.launch, item='B'), late)
        h = r['hours']
        self.assertEqual([h[x]['sold'] for x in (24, 168, 504)], [1, 1, 2])
        self.assertEqual(h[504]['mature'], 3)
        self.assertEqual(h[504]['at_or_above'], 0)
        self.assertEqual(h[504]['paid_median'], 100)
        self.assertEqual(h[504]['p25_eur'], '99.00')

    def test_unresolved_and_competing_exits(self):
        a = dict(self.launch, last_active_utc='2026-12-01T10:00Z')
        b = dict(a, item='B', status='repriced', event_utc='2026-12-01T14:00Z')
        c = dict(b, item='C', status='withdrawn')
        h = self.speed(a, b, c)[0]['hours'][24]
        self.assertEqual(h['observed_bounds'], [0, 1/3])
        self.assertEqual((h['repriced'], h['withdrawn']), (1, 1))
        self.assertLess(h['wilson_envelope'][1], 1)

    def test_pending_and_exclusions(self):
        a = dict(self.launch, posted_utc='2026-12-22T00:00Z')
        self.assertIsNone(self.speed(a)[0]['hours'][504]['observed_bounds'])
        for changes in [dict(origin='DE'), dict(posted_utc=''), dict(kind='pc'),
                        dict(observed_utc='2026-12-26T00:00Z')]:
            self.assertEqual(self.speed(dict(a, **changes)), [])
        self.assertEqual(len(self.speed(a, dict(a, item='B', ask_eur='140'))), 2)
        with self.assertRaises(ValueError):
            self.speed(a, dict(a, ask_eur='140'))

    def test_benchmark(self):
        b = dict(source_url='test', group='item', median_eur_30d='100',
                 scope='platform_context_only', count_check='ok')
        r, = compare([b], [dict(b, count_check='review')], [dict(b, median_eur_30d='90')])
        self.assertEqual(r['vs_initial']['pct'], '-10.00')
        self.assertIsNone(r['vs_previous'])
        self.assertIsNone(next(compare([b], [b], []))['vs_initial'])

    def test_independent_anchors(self):
        rows = [SALE, dict(SALE, sale_id="two", origin="SI", paid_eur="80",
                           sold="2026-12-09", observed_utc="2026-12-09T01:00Z"),
                dict(SALE, sale_id="three", origin="SI", paid_eur="100",
                     sold="2026-12-15", observed_utc="2026-12-15T01:00Z")]
        first = '2026-11-30'
        self.assertIsNone(next(weekly_sales(rows, first, '2026-12-07'))['vs_previous'])
        r, = weekly_sales(rows, first, '2026-12-14')
        self.assertEqual(r['vs_initial']['pct'], '25.00')
        self.assertEqual(r['sale_deltas']['three']['eur'], '20')

    def test_price_without_time(self):
        a = dict(self.launch, posted_utc='', status='verified_sale', paid_eur='100')
        b = dict(a, item='B', paid_eur='90')
        c = dict(self.launch, item='C', status='repriced')
        d = dict(self.launch, item='D', status='withdrawn')
        rows = [a, a, b, c, d, dict(a, item='E', origin='DE')]
        r, = value(rows, 100, utc('2026-12-25T00:00Z'))
        self.assertEqual((r['at_or_above'], r['below'], r['unknown']), (1, 1, 1))
        self.assertEqual(r['observed_bounds'], [0.25, 0.5])
        self.assertEqual(r['paid_median'], 95)
        with self.assertRaises(ValueError):
            list(value([a, dict(a, paid_eur='90')], 100, utc('2026-12-25T00:00Z')))
