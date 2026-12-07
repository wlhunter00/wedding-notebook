"""Rebrand identity, source preservation, and minimum-spend regression checks."""
from pathlib import Path
import unittest

from bs4 import BeautifulSoup
from curated import load, table
from report_catalog import venue_id


class BrindareCorrection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load(Path(__file__).parent)
        cls.venue = next(v for v in cls.data['venues'] if v['id'] == 'tre-posti')

    def test_rebrand_retains_one_stable_identity(self):
        self.assertEqual(self.venue['name'], 'Brindare Estate')
        self.assertEqual(venue_id('Brindare Napa'), 'tre-posti')
        self.assertEqual(venue_id('Brindare Estate'), 'tre-posti')
        self.assertEqual(self.venue['official_url'], 'https://brindarenapa.com/')
        self.assertEqual(sum(v['id'] == 'tre-posti' for v in self.data['venues']), 1)
        self.assertIn('Tre Posti', self.venue['aliases'])

    def test_minimum_is_a_floor_not_an_added_menu_bill(self):
        costs = self.venue['comparison_costs']
        # Both low cases hit the same published $22,500 F&B minimum.
        # Their sole modeled cost difference is one more required bartender.
        self.assertEqual(costs['150']['low'] - costs['100']['low'], 396)
        # Both actual menu spends exceed the floor in the 150 middle/high cases.
        self.assertEqual([costs['150'][tier] for tier in ('low', 'middle', 'high')],
                         [70732, 98967, 145513])
        self.assertIn('$56k / $90k / $141k', costs['150']['original'])
        self.assertIn('$46k / $77k / $124k', costs['100']['original'])
        self.assertTrue(any('peak-Saturday' in x for x in costs['150']['adjustments']))

    def test_current_and_historical_names_are_searchable(self):
        doc = BeautifulSoup(table([self.venue], {'napa': {'title': 'Napa', 'region': 'California'}}), 'html.parser')
        index = doc.select_one('tr[data-venue="tre-posti"]')['data-search']
        for name in ('tre posti', 'brindare napa', 'brindare estate'):
            self.assertIn(name, index)

    def test_missing_rain_plan_is_not_zero_filled(self):
        for guests in ('200', '250'):
            self.assertNotIn(guests, self.venue['comparison_costs'])
            self.assertEqual(self.venue['fit'][guests]['status'], 'no')
        for cost in self.venue['comparison_costs'].values():
            self.assertFalse(cost['complete'])
            self.assertTrue(cost['gaps'])
            self.assertTrue(any('brindare_estate_wedding_information.pdf' in s for s in cost['sources']))


if __name__ == '__main__':
    unittest.main()
