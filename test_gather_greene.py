"""Keep weekend costs, open-air risk and the Catskills scope correction honest."""
import json
import re
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

from curated import capacity, load
from ranking.export import extract

ROOT = Path(__file__).parent


class GatherGreeneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load(ROOT)
        cls.venue = next(v for v in cls.data['venues'] if v['id'] == 'gather-greene')

    def test_weekend_prices_survive_without_entering_day_price_ranking(self):
        expected = {'100': (78000, 111000, 155000), '150': (89000, 128000, 178000),
                    '200': (100000, 144000, 200000), '250': (111000, 161000, 223000)}
        for guests, totals in expected.items():
            raw = self.venue['costs'][guests]
            self.assertEqual(tuple(raw[k] for k in ('low', 'middle', 'high')), totals)
            self.assertEqual(raw['scope'], 'wedding-weekend')
            self.assertFalse(raw['comparable'])
        self.assertEqual(self.venue['comparison_costs'], {})
        notes = self.venue['cost_notes']['text']
        self.assertIn('hosts bear unfilled cabins', notes)
        self.assertIn('$9,350 before tax', notes)
        self.assertIn('Extra hosted meals are not itemized', notes)

    def test_advertised_ceiling_and_open_air_are_not_layout_approval(self):
        self.assertEqual([capacity(self.venue, g)['status'] for g in (100, 150, 200, 250)],
                         ['conditional', 'conditional', 'conditional', 'unknown'])
        self.assertIn('not verified seated dinner plus a dance floor', capacity(self.venue, 250)['text'])
        self.assertIn('not fully enclosed', self.venue['facts']['backup']['text'])
        self.assertIn('Cold-month comfort unverified', self.venue['facts']['season']['text'])
        self.assertIn('Curfew/music end time not found', self.venue['facts']['season']['text'])

    def test_new_york_catskills_active_but_tarrytown_excluded(self):
        self.assertEqual(self.venue['destination'], 'catskills')
        self.assertIn('catskills', self.data['active_destinations'])
        self.assertNotIn('catskills', self.data['excluded_destinations'])
        self.assertIn('New York', self.data['destinations']['catskills']['region'])
        self.assertIn('Tarrytown', self.data['excluded_places'])
        self.assertIn('hudson', self.data['pending_destinations'])
        self.assertNotIn('hudson', self.data['active_destinations'])
        location = BeautifulSoup((ROOT / 'dist/shortlist/destinations/catskills/index.html').read_text(), 'html.parser')
        self.assertIsNotNone(location.select_one('a[href="/shortlist/venues/gather-greene/"]'))
        self.assertIn('Tarrytown is out', location.get_text())
        index = BeautifulSoup((ROOT / 'dist/destinations/index.html').read_text(), 'html.parser')
        self.assertIsNotNone(index.select_one('a[href="/shortlist/destinations/catskills/"]'))
        plan = BeautifulSoup((ROOT / 'dist/plan/index.html').read_text(), 'html.parser').get_text()
        self.assertNotIn('Hudson Valley is off the list', plan)
        self.assertIn('Tarrytown is out', plan)

    def test_public_pages_keep_official_action_source_tables_and_scope(self):
        detail = BeautifulSoup((ROOT / 'dist/shortlist/venues/gather-greene/index.html').read_text(), 'html.parser')
        report = BeautifulSoup((ROOT / 'dist/venues/gather-greene/index.html').read_text(), 'html.parser')
        for page in (detail, report):
            self.assertEqual(page.select_one('.venue-site-button')['href'], 'https://www.gathergreene.com/weddings')
        source = (ROOT / 'content/gather-greene.md').read_text()
        self.assertTrue(set(re.findall(r'https?://[^\s)]+', source)) <= {a['href'] for a in report.select('a[href]')})
        cells = [[td.get_text() for td in row.select('td')] for row in report.select('table')[0].select('tbody tr')]
        self.assertEqual(cells, [['100', '$78k', '$111k', '$155k'], ['150', '$89k', '$128k', '$178k'],
                                 ['200', '$100k', '$144k', '$200k'], ['250', '$111k', '$161k', '$223k']])
        open_scenario = detail.select_one('.scenario-card[open]')
        self.assertIn('$128,000', open_scenario.get_text())
        self.assertIn('Wedding-weekend estimate', open_scenario.get_text())
        self.assertNotIn('Wedding-day estimate', open_scenario.get_text())
        overview = BeautifulSoup((ROOT / 'dist/shortlist/index.html').read_text(), 'html.parser')
        payload = json.loads(overview.select_one('.shortlist-scenarios').string)['gather-greene']
        for scenario in payload.values():
            self.assertIsNone(scenario['costSort'])
            self.assertFalse(scenario['priced'])
        compact = overview.select_one('[data-summary-venue="gather-greene"]')
        self.assertIn('$89,000–$178,000', compact.get_text())
        self.assertIn('Weekend-only · not day-comparable', compact.get_text())

    def test_ranking_keeps_unknown_day_prices_and_does_not_invent_trait_scores(self):
        destinations = {k: dict(v, title=v['title']) for k, v in self.data['destinations'].items()}
        for venue in self.data['venues']:
            destinations.setdefault(venue['destination'], {'title': venue['destination'], 'region': 'United States'})
        groups, _ = extract(self.data, destinations, ROOT)
        row = next(v for group in groups for v in group['venues'] if v['id'] == 'gather-greene')
        self.assertEqual(row['region'], 'Catskills / Greene County')
        self.assertTrue(all(cost is None for cost in row['costs'].values()))
        self.assertTrue(all(score is None for score in row['dna'].values()))
        self.assertIn('Weekend-only budget · not day-comparable', row['flags'])


if __name__ == '__main__':
    unittest.main()
