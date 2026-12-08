"""The presentation layer must never discard or recalculate research evidence."""
from pathlib import Path
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

import curated
from notebook_ui import comparison, venue_details, polish_page


def soup(html):
    return BeautifulSoup(html, 'html.parser')


class NotebookPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.venues = curated.load(Path(__file__).parent)['venues']
        cls.destinations = {
            venue['destination']: {'title': venue['destination'], 'region': 'Test region'}
            for venue in cls.venues
        }

    def test_compact_view_keeps_the_complete_comparison_and_controls(self):
        with patch.object(curated, 'compact_comparison', lambda html: html):
            original = soup(curated.table(self.venues, self.destinations))
        result = soup(comparison(str(original)))
        self.assertEqual(str(original.table), str(result.table))
        self.assertEqual(original.select_one('.shortlist-scenarios').string,
                         result.select_one('.shortlist-scenarios').string)
        for control in original.select('form input, form select'):
            actual = result.select_one(f'form [name="{control["name"]}"]')
            self.assertEqual(str(control), str(actual))
        self.assertFalse(result.select_one('.expanded-comparison').has_attr('open'))
        self.assertEqual(len(result.select('.venue-entry')), len(self.venues))
        for venue in self.venues:
            entry = result.select_one(f'[data-summary-venue="{venue["id"]}"]')
            self.assertEqual(entry['href'], f'/shortlist/venues/{venue["id"]}/')
            self.assertIn(venue['name'], entry.get_text())

    def test_every_venue_retains_all_scenarios_facts_and_source_links(self):
        for venue in self.venues:
            with self.subTest(venue=venue['id']):
                with patch.object(curated, 'compact_details', lambda html: html):
                    original = soup(curated.details(venue, self.destinations))
                result = soup(venue_details(str(original)))
                rows = original.select('table tbody tr')
                cards = result.select('.scenario-card')
                self.assertEqual(len(rows), len(cards))
                self.assertEqual([card.select_one('.scenario-count').text for card in cards],
                                 ['100 guests', '150 guests', '200 guests', '250 guests'])
                self.assertEqual([card.select_one('.scenario-count').text for card in cards if card.has_attr('open')], ['150 guests'])
                for row, card in zip(rows, cards):
                    for cell, section in zip(row.select('td')[1:], card.select('.scenario-evidence > section')):
                        heading = section.h3.extract()
                        self.assertIsNotNone(heading)
                        self.assertEqual(cell.decode_contents(), section.decode_contents())
                self.assertEqual({a['href'] for a in original.select('a[href]')},
                                 {a['href'] for a in result.select('a[href]')})
                for before, after in zip(original.select('.venue-fact'), result.select('.venue-fact')):
                    self.assertEqual(before.get_text(' ', strip=True), after.get_text(' ', strip=True))

    def test_missing_prices_stay_explicit_in_compact_rows(self):
        with patch.object(curated, 'compact_comparison', lambda html: html):
            original = soup(curated.table(self.venues, self.destinations))
        result = soup(comparison(str(original)))
        for row in original.select('tbody tr'):
            if row.select_one('.cost-range, .cost-weekend, .cost-reported, .cost-unavailable'):
                continue
            entry = result.select_one(f'[data-summary-venue="{row["data-venue"]}"]')
            self.assertEqual(entry.select_one('.entry-price').text, 'Price not yet quantified')
            self.assertNotIn('$0', entry.get_text())

    def test_empty_location_preserves_original_notice(self):
        self.assertEqual(comparison('<aside>No research yet.</aside>'), '<aside>No research yet.</aside>')

    def test_context_disclosure_preserves_text_and_links(self):
        doc = soup('<p>Original research text.</p><aside><a href="/research/">Sources</a></aside><section class="venue-comparison"></section>')
        polish_page(doc, '/shortlist/')
        context = doc.select_one('.comparison-context')
        self.assertFalse(context.has_attr('open'))
        self.assertIn('Original research text.', context.get_text())
        self.assertEqual(context.a['href'], '/research/')
        self.assertEqual(doc.select_one('.venue-comparison').previous_sibling, context)


if __name__ == '__main__':
    unittest.main()
