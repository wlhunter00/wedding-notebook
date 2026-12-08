"""Adapt the notebook's curated records to the browser ranker."""
import json
import re
from collections import defaultdict

from bs4 import BeautifulSoup

from curated import GUESTS, capacity
from report_catalog import markdown, row_text, venue_id


PATH = '/ranking/'
PICKS = {'ponte', 'crossed-keys-estate', 'villa-aurelia', 'saltwater-farm-vineyard',
         'tre-posti', 'serre-torrigiani'}
TRAITS = {
    'gardens': ('garden or landscape', 'gardens / landscape', 'landscape'),
    'architecture': ('character', 'architecture', 'arch. character', 'arch. w/ character', 'character arch.'),
    'light': ('natural light', 'indoor daylight'),
    'outdoors': ('outdoor experience', 'outdoor exp.', 'outdoors'),
    'backup': ('scenic backup', 'scenic wet backup', 'scenic indoor backup', 'scenic weather backup',
               'scenic rain backup'),
    'nonBallroom': ('not ballroom-generic', 'non-generic', 'non-ballroom feel',
                    'not a generic ballroom', 'non-hotel / non-corporate', 'non-hotel feel'),
}
RATINGS = {'strong': 1, 'high': 1, 'med-high': .75, 'moderate': .5, 'med': .5,
           'mixed': .5, 'partial': .5, 'low-med': .25, 'low': 0, 'weak': 0,
           '✅': 1, '⚠': .5, '❌': 0}
FIT = {'supported': 'fits', 'conditional': 'conditional', 'no': 'no-fit', 'unknown': None}


def trait_scores(text):
    columns = {}
    label = None
    for item in text.split(' · '):
        if ': ' in item:
            key, value = item.split(': ', 1)
            label = key.lower()
            columns[label] = value
        elif label:
            columns[label] += ' ' + item
    for label in ('trait score', 'six scores / total', 'l/c/d/o/r/n', 'l/a/d/o/r/n', 'g/a/l/o/r/n'):
        packed = re.search(r'(?<![\d/])([012](?:/[012]){5})(?![\d/])', columns.get(label, ''))
        if packed:
            return {key: int(value) / 2 for key, value in zip(TRAITS, packed[1].split('/'))}
    if re.match(r'^6/6\b', columns.get('dna match', '')):
        return dict.fromkeys(TRAITS, 1)
    scores = {}
    for key, labels in TRAITS.items():
        value = next((columns[label] for label in labels if label in columns), '')
        token = re.match(r'^(?:[012](?=\s|$)|✅|⚠|❌|[a-z-]+)', value.lower())
        if token:
            label = token[0]
            scores[key] = int(label) / 2 if label.isdigit() else RATINGS.get(label)
    return scores


def socal_scores(root):
    # The curated excerpts contain the fit/cost summary but omit the separate trait table.
    report = next(r for r in json.loads((root / 'content/curated-reports.json').read_text())
                  if r['id'] == 'socal')
    doc = BeautifulSoup(markdown((root / 'content' / report['filename']).read_text()), 'html.parser')
    table = next(t for t in doc.select('table') if 'Closest Reference DNA' in t.get_text())
    scores = {}
    for row in table.select('tbody tr'):
        cell = row.select('td')[2]
        link = cell.find('a', href=re.compile(r'^#.+'))
        name = link['href'][1:] if link else cell.get_text(' ', strip=True)
        scores[venue_id(name)] = trait_scores(row_text(table, row))
    return scores


def extract(data, destinations, root):
    groups = defaultdict(list)
    included = {}
    socal = socal_scores(root)
    for venue in data['venues']:
        if venue['selection'] == 'ruled-out' or venue['design']['status'] == 'on-hold':
            continue
        key = venue['id']
        region = destinations[venue['destination']]
        country = 'Italy' if region['region'] == 'Italy' else 'United States'
        report = venue['research_url']
        scores = {}
        for excerpt in venue.get('report_excerpts', []):
            if excerpt['report'] != report:
                continue
            candidate = trait_scores(excerpt['text'])
            if sum(v is not None for v in candidate.values()) > sum(v is not None for v in scores.values()):
                scores = candidate
        if report == '/research/curated/socal/':
            scores = socal.get(key, scores)
        scores = venue.get('dna_scores', scores)
        counts = {count: capacity(venue, count) for count in GUESTS}
        estimates = venue['comparison_costs']
        flags = (['Front-runner'] if venue['selection'] == 'front-runner' else []) + (['Planner pick'] if key in PICKS else [])
        if venue.get('cost_scope') == 'wedding-weekend':
            flags.append('Weekend-only budget · not day-comparable')
        if venue.get('cost_scope') == 'peak-saturday':
            flags.append('Peak-Saturday model · separate access/lodging scope')
        research_order = region.get('research_order', [])
        if key in research_order:
            suffix = ' (conditional, outdoor-only)' if key == 'villa-vienna' else ''
            label = region.get('research_order_label', 'Temecula')
            flags.append(f'{label} research #{research_order.index(key) + 1}{suffix}')
        row = {
            'id': key, 'name': venue['name'], 'region': region['title'], 'country': country,
            'report': '..' + report, 'url': f'../shortlist/venues/{key}/', 'flags': flags,
            'dna': {trait: scores.get(trait) for trait in TRAITS},
            'travel': {'category': 'international' if country == 'Italy' else
                       'domestic flight' if region['region'] in ('California', 'United States · California') else 'drive'},
            'fit': {count: FIT[value['status']] for count, value in counts.items()},
            'fitNotes': {count: value['text'] for count, value in counts.items()},
            'costs': {count: estimates.get(str(count)) for count in GUESTS},
            'caveats': venue['facts'].get('dealbreakers', {}).get('text'),
        }
        if flags or venue['selection'] == 'style-reference':
            included[key] = row
        if any(value is not None for value in scores.values()):
            groups[report].append(row)
    for venues in groups.values():
        venues.sort(key=lambda v: -sum(value or 0 for value in v['dna'].values()))
        for row in venues[:3]:
            included[row['id']] = row
    return list(included.values())


def body(data, destinations, root):
    here = root / 'ranking'
    payload = json.dumps(extract(data, destinations, root), ensure_ascii=False).replace('<', '\\u003c')
    return (here / 'panel.html').read_text() + f'<script type="application/json" id="ranking-data">{payload}</script>' + ''.join(
        f'<script>{(here / name).read_text()}</script>' for name in ('score.js', 'app.js'))
