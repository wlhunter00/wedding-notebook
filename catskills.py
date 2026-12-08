"""Import the supplied peak-Saturday grid without extrapolating any guest count."""
from bs4 import BeautifulSoup

from report_catalog import markdown, row_text, clean

REPORT = '/research/curated/catskills/'
IDS = ('full-moon-resort', 'windham-mountain-club', 'hemlock-neversink',
       'hunter-mountain', 'the-inn-at-west-settlement', 'windham-manor',
       'onteora-mountain-house')
GUESTS = (100, 150, 200, 250)
TRAITS = ('gardens', 'architecture', 'light', 'outdoors', 'backup', 'nonBallroom')
FOOTNOTES = {
    '†': 'Conditional capacity: budget only, not an approved seated dinner plus dance-floor plan.',
    '‡': 'Tent-only sensitivity; does not meet the enclosed backup requirement or beat Gather Greene at this count.',
    '§': '100 physically fits; the peak Saturday model pays for 125–150.',
}
LODGING = (
    'Lodge rooms and private cottages. Verify required lodging, extra meals and Saturday minimums; no Friday/Sunday meals are assumed.',
    'Nearby inns, condos and homes rather than stand-alone design cabins. Room guarantees and shuttle routes are not quoted.',
    'All 33 rooms required at reported $359–799/night; 16+ property policy. Guests pay in the model. Two host-paid nights expose about $24–53k before tax; not a quote.',
    'Resort condos, not boutique cabins. Verify blocks and accessible base-level routes that do not rely on a chairlift.',
    'Model includes $3.8k host-paid lodging; whether required is not stated. Flowers and included coordination reduce modeled outside-vendor allowances, not every possible upgrade.',
    'Mandatory Victorian house sleeps 28+; $14k house and $2.5k house manager are included alongside the $26k barn in every modeled tier.',
    'Seven guest rooms; modeled $2k room commitment and bundled house-guest meals remain in the total. No modern cabin cluster.',
)


def install(root, data):
    doc = BeautifulSoup(markdown((root / 'content/catskills-venues.md').read_text()), 'html.parser')
    grid, dna, inputs = doc.select('table')
    rows = grid.select('tbody tr')[1:]  # Gather Greene stays the separately modeled benchmark.
    profiles = doc.find('h2', string='Venue-by-venue: what rain changes').find_next_sibling('ol').find_all('li', recursive=False)
    assert len(rows) == len(profiles) == len(IDS)
    budget_heading = doc.find('h2', string='How the budgets were built')
    scope = clean(budget_heading.find_next_sibling('p').get_text(' ', strip=True))
    for index, (key, row, profile) in enumerate(zip(IDS, rows, profiles)):
        cells = row.select('td')
        name, county = clean(cells[1].get_text(' ', strip=True)).split(' · ')
        traits = dna.select('tbody tr')[index].select('td')
        price_inputs = inputs.select('tbody tr')[index]
        urls = list(dict.fromkeys([REPORT] + [a['href'] for node in (profile, price_inputs) for a in node.select('a[href]')]))
        official = profile.select_one('a[href]')['href']
        verdict = clean(cells[6].get_text(' ', strip=True))
        profile_text = clean(profile.get_text(' ', strip=True))
        def fact(text):
            return {'text': text, 'sources': urls}
        costs, fits = {}, {}
        for guests, cell in zip(GUESTS, cells[2:6]):
            original = clean(cell.get_text(' ', strip=True))
            mark = next((mark for mark in FOOTNOTES if mark in original), '')
            if original == '—':
                fits[str(guests)] = {'status': 'no', **fact('— Beyond the supported planning capacity; not free or a missing price. ' + verdict)}
                continue
            low, middle, high = [int(value.strip()) * 1000 for value in original.split('(')[0].split('/')]
            costs[str(guests)] = {
                'low': low, 'middle': middle, 'high': high, 'currency': 'USD',
                'scope': 'peak-saturday', 'comparable': False,
                'original': original, 'footnote': mark,
                **{'note': f'Supplied peak-Saturday model: {original} (USD thousands; parenthesis is midpoint difference from Gather Greene). '
                    + FOOTNOTES.get(mark, '') + ' ' + verdict, 'sources': urls},
            }
            status = ('no' if mark == '‡' else 'conditional' if mark == '†' or key not in ('full-moon-resort', 'hemlock-neversink') else 'supported')
            fits[str(guests)] = {'status': status, **fact(FOOTNOTES.get(mark, '') + ' ' + verdict)}
        facts = {
            'outdoor': fact(clean(traits[1].get_text(' ', strip=True)) + '; ' + clean(traits[4].get_text(' ', strip=True))),
            'architecture': fact(clean(traits[2].get_text(' ', strip=True))),
            'light': fact(clean(traits[3].get_text(' ', strip=True))),
            'backup': fact(verdict),
            'season': fact('Peak-season Saturdays only, roughly late May–October, subject to each venue’s season and minimums. Heat, summer A/C, a permanent indoor ceremony/cocktail plan and the count-specific seated dinner/dance layout must be confirmed. No month removes weather risk.'),
            'travel': fact(f'{county} County, New York / Catskills; no Tarrytown or Westchester. The report includes $3k/$5k/$8k transport allowances, not a quoted shuttle route or drive time.'),
            'lodging': fact(LODGING[index]),
            'dealbreakers': fact(profile_text),
        }
        data['venues'].append({
            'id': key, 'name': name, 'destination': 'catskills', 'selection': 'shortlisted',
            'official_url': official, 'research_url': REPORT, 'cost_scope': 'peak-saturday',
            'preference': f'Catskills research #{index + 1}. ' + ('Start here: the strongest cheaper weekend match to Gather Greene, including 250 guests. ' if index == 0 else '') + verdict,
            'design': {'status': 'aligned' if index == 0 else 'conditional', **fact(row_text(dna, dna.select('tbody tr')[index]))},
            'dna_scores': {trait: .5 if clean(cell.get_text()).startswith('½') else 1 for trait, cell in zip(TRAITS, traits[1:7])},
            'costs': costs, 'fit': fits, 'facts': facts,
            'cost_notes': fact(scope + ' ' + row_text(inputs, price_inputs) + ' Planning estimates, not quotes. Apparent savings below about $10k are not decision-grade. These supplied seasonal models retain their access/lodging terms and are not silently normalized into the notebook’s cross-region wedding-day cost ranking.'),
        })
    location = data['destinations']['catskills']
    location.update({
        'title': 'Catskills', 'region': 'United States · New York',
        'summary': 'Start with Full Moon Resort. Seven alternatives to Gather Greene across Greene, Ulster, Delaware and Sullivan counties. Peak-season Saturdays only; indoor-weather limits stay beside the price. Tarrytown is out; broader Hudson Valley scope has not been reconfirmed.',
        'report_url': REPORT, 'legacy_url': '/venues/gather-greene/',
        'status': 'Peak-Saturday shortlist · seven alternatives + Gather Greene benchmark',
        'research_order': list(IDS), 'research_order_label': 'Catskills',
        'research_order_source': REPORT,
    })
    # Preserve the source grid, its midpoint deltas, weather column and footnotes
    # on the regional landing page as well as on the complete report page.
    heading = doc.find('h2', string='Ranked shortlist and peak Saturday cost grid')
    sections = [str(heading)]
    for node in heading.next_siblings:
        if getattr(node, 'name', None) == 'h2':
            break
        sections.append(str(node))
    location['comparison_html'] = ''.join(sections)
    return data
