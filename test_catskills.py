"""Preserve seasonal prices and the difference between a budget and a rain plan."""
import json
import re
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

from catskills import IDS, REPORT
from curated import load, table
from ranking.export import extract
from report_catalog import markdown

ROOT = Path(__file__).parent


class CatskillsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load(ROOT)
        cls.venues = {v['id']: v for v in cls.data['venues'] if v['id'] in IDS}

    def test_every_low_middle_high_is_preserved_without_extrapolation(self):
        expected = [
            [(47, 69, 100), (56, 81, 117), (66, 94, 133), (75, 106, 149)],
            [(62, 88, 122), (73, 101, 137), (85, 114, 153), (97, 127, 169)],
            [(97, 116, 141), (99, 119, 151), (121, 156, 199), None],
            [(55, 77, 108), (65, 89, 121), (76, 101, 134), (87, 113, 148)],
            [(68, 91, 120), (78, 103, 136), (90, 118, 154), None],
            [(94, 115, 149), (104, 127, 167), (114, 140, 185), (125, 153, 203)],
            [(89, 122, 153), (98, 122, 153), (116, 141, 175), None],
        ]
        self.assertEqual(len(self.venues), 7)
        for key, scenarios in zip(IDS, expected):
            venue = self.venues[key]
            for count, triple in zip(('100', '150', '200', '250'), scenarios):
                cost = venue['costs'].get(count)
                if triple is None:
                    self.assertIsNone(cost)
                    self.assertEqual(venue['fit'][count]['status'], 'no')
                else:
                    self.assertEqual(tuple(cost[k] for k in ('low', 'middle', 'high')), tuple(n * 1000 for n in triple))
                    self.assertFalse(cost['comparable'])
            self.assertEqual(venue['comparison_costs'], {})

    def test_capacity_footnotes_and_weather_are_not_upgraded(self):
        for key, count in [('windham-mountain-club', '250'), ('hunter-mountain', '250'),
                           ('the-inn-at-west-settlement', '200'), ('onteora-mountain-house', '200')]:
            self.assertEqual(self.venues[key]['fit'][count]['status'], 'conditional')
            self.assertEqual(self.venues[key]['costs'][count]['footnote'], '†')
        hemlock = self.venues['hemlock-neversink']
        self.assertEqual(hemlock['fit']['200']['status'], 'no')
        self.assertEqual(hemlock['costs']['200']['footnote'], '‡')
        self.assertIn('$24–53k', hemlock['facts']['lodging']['text'])
        self.assertEqual(self.venues['onteora-mountain-house']['costs']['100']['footnote'], '§')
        self.assertIn('Indoor ceremony assignment unverified', self.venues[IDS[0]]['facts']['backup']['text'])
        self.assertIn('mandatory', self.venues['windham-manor']['facts']['lodging']['text'].lower())

    def test_research_order_scores_and_region_only_price_sorting(self):
        region = self.data['destinations']['catskills']
        self.assertEqual(region['research_order'], list(IDS))
        destinations = {v['destination']: {'title': v['destination'], 'region': 'United States'}
                        for v in self.data['venues']} | self.data['destinations']
        exported = {v['id']: v for v in extract(self.data, destinations, ROOT)}
        for index, (key, score) in enumerate(zip(IDS, (6, 5, 5, 4.5, 5, 5.5, 5.5))):
            row = exported[key]
            self.assertEqual(sum(row['dna'].values()), score)
            self.assertIn(f'Catskills research #{index + 1}', row['flags'])
            self.assertTrue(all(value is None for value in row['costs'].values()))
        venues = list(self.venues.values())
        for selected, expected in [('', None), ('catskills', 81000)]:
            doc = BeautifulSoup(table(venues, destinations, selected), 'html.parser')
            scenarios = json.loads(doc.select_one('.shortlist-scenarios').string)
            self.assertEqual(scenarios[IDS[0]]['150']['costSort'], expected)

    def test_source_grid_and_all_source_links_survive_on_report_and_region(self):
        source = BeautifulSoup(markdown(re.sub(r'^# .*\n', '', (ROOT / 'content/catskills-venues.md').read_text(), count=1)), 'html.parser')
        report = BeautifulSoup((ROOT / 'dist/research/curated/catskills/index.html').read_text(), 'html.parser')
        region = BeautifulSoup((ROOT / 'dist/shortlist/destinations/catskills/index.html').read_text(), 'html.parser')
        self.assertEqual([a['href'].split('/')[-2] for a in region.select('.regional-research-order ol a')], list(IDS))
        self.assertIsNone(region.select_one('.regional-research-order').find_parent('details'))
        self.assertIsNone(region.select_one('.page-content table').find_parent('details'))
        def cells(doc):
            return [c.get_text(' ', strip=True) for c in doc.select('th,td')]
        grid = source.select_one('table')
        self.assertEqual(cells(grid), cells(report.select_one('.page-content table')))
        self.assertEqual(cells(grid), cells(region.select_one('.page-content table')))
        external = {a['href'] for a in source.select('a[href^="https://"]')}
        self.assertTrue(external <= {a['href'] for a in report.select('a[href]')})
        for text in ('† Conditional capacity', '‡ Tent-only sensitivity', '§ 100 physically fits',
                     'not free or a missing price', 'Peak-season Saturdays only'):
            self.assertIn(text, region.get_text(' ', strip=True))
        for key, venue in self.venues.items():
            page = BeautifulSoup((ROOT / f'dist/shortlist/venues/{key}/index.html').read_text(), 'html.parser')
            self.assertEqual(page.select_one('.venue-site-button')['href'], venue['official_url'])
            self.assertIn(REPORT, [a['href'] for a in page.select('a[href]')])
            self.assertEqual(len(page.select('.scenario-card')), 4)


if __name__ == '__main__':
    unittest.main()
