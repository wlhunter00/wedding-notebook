from pathlib import Path
import unittest

from curated import GUESTS, capacity, load
from ranking.export import FIT, PICKS, extract, trait_scores


class RankingExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        data = load(root)
        cls.catalog = {v['id']: v for v in data['venues']}
        destinations = {v['destination']: {'title': v['destination'], 'region': 'New York'}
                        for v in data['venues']} | data['destinations']
        cls.rows = {v['id']: v for v in extract(data, destinations, root)}

    def test_required_venues_and_design_evidence(self):
        self.assertTrue(PICKS <= self.rows.keys())
        for key in ('ponte', 'palm-house', 'villa-aurelia', 'hotel-cipriani'):
            self.assertIn('Front-runner', self.rows[key]['flags'])
            self.assertTrue(all(x is not None for x in self.rows[key]['dna'].values()))
        self.assertEqual(self.rows['hotel-cipriani']['dna']['nonBallroom'], .5)
        self.assertEqual(trait_scores('L/A/D/O/R/N: 11 · 2/1/2/2/2/2')['architecture'], .5)
        self.assertEqual(trait_scores('Rank: 3 · DNA match: 5.5/6 (at 100)'), {})
        self.assertEqual(trait_scores('Rank: 3 · DNA match: 6/6')['outdoors'], 1)

    def test_export_preserves_adjusted_cost_evidence_and_capacity_statuses(self):
        unknown_prices = 0
        for key, row in self.rows.items():
            venue = self.catalog[key]
            self.assertEqual(row['report'], '..' + venue['research_url'])
            self.assertEqual(row['url'], f'../shortlist/venues/{key}/')
            for guests in GUESTS:
                with self.subTest(venue=key, guests=guests):
                    cost = row['costs'][guests]
                    self.assertEqual(cost, venue['comparison_costs'].get(str(guests)))
                    self.assertEqual(row['fit'][guests], FIT[capacity(venue, guests)['status']])
                    unknown_prices += cost is None
        self.assertGreater(unknown_prices, 0)

    def test_socal_profile_anchors_match_catalog_ids_for_shortened_table_names(self):
        for key in ('calamigos-ranch', 'europa-village-wineries-resort'):
            with self.subTest(venue=key):
                self.assertEqual(list(self.rows[key]['dna'].values()), [1] * 6)
