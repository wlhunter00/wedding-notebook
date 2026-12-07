"""Villa Vienna is a sourced outdoor-only option, never an all-weather bargain."""
import re
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

from curated import capacity, load
from ranking.export import extract

ROOT = Path(__file__).parent


class VillaViennaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load(ROOT)
        cls.venue = next(v for v in cls.data['venues'] if v['id'] == 'villa-vienna')

    def test_outdoor_layout_limits_and_no_extrapolation(self):
        self.assertEqual([capacity(self.venue, g)['status'] for g in (100, 150, 200, 250)],
                         ['conditional', 'conditional', 'unknown', 'no'])
        self.assertIn('not a verified seated dinner-and-dancing', capacity(self.venue, 200)['text'])
        self.assertIn('no enclosed guest event room', self.venue['facts']['backup']['text'])
        self.assertIn('unconfirmed', self.venue['facts']['season']['text'])
        self.assertEqual(self.venue['official_url'], 'https://villavienna.com/')

    def test_report_middles_retain_formula_scope_and_weather_gap(self):
        models = self.venue['comparison_costs']
        self.assertEqual({g: c['middle'] for g, c in models.items()},
                         {'100': 60000, '150': 70000, '200': 79000})
        for guests, cost in models.items():
            exact = 11500 + ((145 * int(guests) * 1.22) + 4500) * 1.0775 + 22000 + 3000
            self.assertIn(f'${exact:,.2f}', cost['adjustments'][0])
            self.assertFalse(cost['complete'])
            self.assertTrue(any('Tenting is excluded' in gap for gap in cost['gaps']))
            self.assertIn('$8,000', cost['original'])
            self.assertEqual(cost['low'], cost['high'])  # Point, not an invented range.

    def test_regional_order_and_interactive_ranking_keep_separate_meanings(self):
        order = self.data['destinations']['temecula-wine-country']['research_order']
        self.assertEqual(order, ['ponte', 'europa-village-wineries-resort',
                                 'south-coast-winery-resort-spa', 'villa-vienna'])
        destinations = {v['destination']: {'title': v['destination'], 'region': 'California'}
                        for v in self.data['venues']} | self.data['destinations']
        rows = {v['id']: v for v in extract(self.data, destinations, ROOT)}
        self.assertTrue(set(order) <= rows.keys())
        # Region labels are persisted in ranking URLs/local storage. Keep the old
        # label so an existing Temecula exclusion also covers the new Pala venue.
        self.assertEqual({rows[key]['region'] for key in order}, {'Temecula wine country'})
        self.assertIn('Temecula research #4 (conditional, outdoor-only)', rows['villa-vienna']['flags'])
        self.assertIn('Temecula research #1', rows['ponte']['flags'])
        self.assertEqual(rows['villa-vienna']['dna']['backup'], 0)
        self.assertEqual(sum(rows['villa-vienna']['dna'].values()), 5)
        self.assertIsNone(rows['villa-vienna']['costs'][250])

    def test_built_pages_keep_source_links_official_action_and_research_order(self):
        detail = BeautifulSoup((ROOT / 'dist/shortlist/venues/villa-vienna/index.html').read_text(), 'html.parser')
        report = BeautifulSoup((ROOT / 'dist/venues/villa-vienna/index.html').read_text(), 'html.parser')
        for page in (detail, report):
            self.assertEqual(page.select_one('.venue-site-button')['href'], 'https://villavienna.com/')
        source = (ROOT / 'content/villa-vienna.md').read_text()
        urls = set(re.findall(r'https?://[^\s)]+', source))
        self.assertTrue(urls <= {a['href'] for a in report.select('a[href]')})
        regional = BeautifulSoup((ROOT / 'dist/shortlist/destinations/temecula-wine-country/index.html').read_text(), 'html.parser')
        links = regional.select('.regional-research-order ol a')
        self.assertEqual([a['href'].split('/')[-2] for a in links],
                         self.data['destinations']['temecula-wine-country']['research_order'])
        self.assertIn('Villa Vienna', regional.select_one('.shortlist-table').get_text())


if __name__ == '__main__':
    unittest.main()
