import csv
import unittest
from audit import audit


class Evidence(unittest.TestCase):
    def setUp(self):
        with open('data/si.csv', encoding='utf8') as stream:
            self.rows = list(csv.DictReader(stream))
        self.base = self.rows[-1]

    def test_pilot(self):
        out = audit(self.rows * 2)
        self.assertEqual(len(out), 4)
        self.assertEqual(sum(r['review'] == 'options' for r in out), 2)
        self.assertFalse(any(r['paid_eur'] for r in out))

    def test_exit(self):
        for status in ('missing', 'withdrawn', 'reported_sold'):
            later = dict(self.base, observed_utc='2026-12-15T10:00Z', status=status, ask_eur='')
            self.assertEqual(audit([later, self.base])[0]['status'], status)
            with self.assertRaises(ValueError):
                audit([dict(later, paid_eur='350')])

    def test_sale(self):
        sale = dict(self.base, status='verified_sale', paid_eur='300')
        with self.assertRaises(ValueError):
            audit([sale])
        self.assertEqual(audit([dict(sale, proof='synthetic')])[0]['paid_eur'], '300')

    def test_conflicts(self):
        for change in (dict(item='duplicate'), dict(configuration='other'), dict(ask_eur='340')):
            with self.assertRaises(ValueError):
                audit([self.base, dict(self.base, **change)])

    def test_reduction(self):
        later = dict(self.base, observed_utc='2026-12-16T10:00Z', ask_eur='320')
        self.assertEqual(audit([later, self.base])[0]['ask_eur'], '320')
