"""Build a small, linkable notebook from the original, source-linked research."""
from pathlib import Path
from html import escape
import json
import re
import shutil
import unicodedata

from bs4 import BeautifulSoup
import mistune
from curated import install as install_curated
from notebook_ui import polish_page
from ranking import export as ranking
import guest_list
import guest_sheet

ROOT = Path(__file__).parent
OUT = ROOT / 'dist'
guest_list.parse_public_config((ROOT / 'static/guest-config.json').read_text())
OUT.mkdir(exist_ok=True)
shutil.copytree(ROOT / 'static', OUT / 'assets', dirs_exist_ok=True)
audit = BeautifulSoup((ROOT / 'content/audit.html').read_text(), 'html.parser')
front_runners = json.loads((ROOT / 'content/front-runners.json').read_text())
pages = {}
anchors = {}

def slug(text):
    return re.sub(r'[^\w\s-]', '', unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()).strip().replace(' ', '-')

def add(path, title, group, body, description=''):
    doc = BeautifulSoup(str(body), 'html.parser')
    polish_page(doc, path)
    used = {el['id'] for el in doc.select('[id]')}
    for h in doc.select('h2,h3,h4'):
        if not h.get('id'):
            base = slug(h.get_text(' ', strip=True))
            value = base
            n = 2
            while value in used:
                value = f'{base}-{n}'
                n += 1
            h['id'] = value
            used.add(value)
    pages[path] = dict(title=title, group=group, body=doc, description=description)
    for el in doc.select('[id]'):
        anchors.setdefault(el['id'], path)

def section(id):
    return str(audit.find(id=id))

# Broader Hudson Valley scope is unconfirmed; Catskills have their own active page.
for row in audit.select('tr'):
    if row.select_one('a[href="#hudson"]') or (row.find('td') and re.search(r'Hudson Valley', row.find('td').get_text())):
        row.decompose()
for bar in audit.select('.bar-row'):
    if 'Hudson' in bar.get_text():
        bar.decompose()

add('/compare/', 'Compare budgets', 'Planning', section('comparison'), 'The same wedding day, in different places. All amounts in U.S. dollars.')
add('/budget-chart/', 'Budgets at a glance', 'Planning', section('chart'), 'The original 150-guest planning comparison.')
add('/method/', 'How to read the numbers', 'Research', section('how-to-read'), 'What is included, what is not, and how the estimates were built.')
add('/travel/', 'Guest travel', 'Planning', section('travel'), 'Flights, access, and the practical side of a destination wedding.')
add(guest_list.PATH, 'Our guest list', 'Planning together', guest_list.BODY, 'A private space for your people, priorities, and headcount.')
add(guest_sheet.PATH, 'Guest spreadsheet', 'Planning together', guest_sheet.BODY, 'Your private guest list, with a little more room to edit.')
add('/venues/', 'Venues for 200 guests', 'Venues', section('venues-200'), 'Seated dinner and dancing matter more than the advertised maximum.')
pages['/venues/']['body'].find(id='venues-200').insert(1, BeautifulSoup('<aside class="notice"><strong>A new capacity check:</strong> Glasshouse Chelsea’s <a href="https://www.ghchelsea.com/weddings">official wedding page</a> now says up to 175 guests across two floors; its <a href="https://www.ghchelsea.com/">room specs</a> list 150 and 120 for seated dinners. Do not count it as a 200-guest option without a written dinner-and-dancing layout. The original audit row is retained below for context.</aside>','html.parser'))
add('/italy/', 'Choosing an Italian region', 'Destinations', section('italy-regions'), 'The original region-by-region comparison.')
add('/sources/', 'Source library', 'Research', section('sources'), 'The audit’s original sources, with the research notes alongside them.')

locations = [
 ('san-diego','San Diego','California'), ('la-jolla','La Jolla','California'),
 ('santa-barbara','Santa Barbara','California'), ('los-angeles','Los Angeles proper','California'),
 ('socal','Southern California areas','California'), ('napa','Napa Valley','California'),
 ('manhattan','Manhattan','New York'), ('brooklyn','Brooklyn','New York'), ('long-island','Long Island','New York'),
 ('tuscany','Tuscany','Europe'), ('riviera','Italian Riviera','Europe'), ('amalfi','Amalfi & Sorrento','Europe'),
 ('como','Milan & Lake Como','Europe'), ('san-sebastian','San Sebastián','Europe'), ('portugal','Portugal','Europe'),
 ('tokyo','Tokyo','Japan'), ('kyoto','Kyoto','Japan')]
for id, title, region in locations:
    add(f'/destinations/{id}/', title, region, section(id), 'Budgets, venue fit, timing, and the original source-linked notes.')
    # Explicit audit section ids outrank generated headings on other pages.
    anchors[id] = f'/destinations/{id}/'
    for el in audit.find(id=id).select('[id]'):
        anchors[el['id']] = f'/destinations/{id}/'

# Give the five LA-area choices their own short venue pages as well.
area_cards = ''
for area_index, (id, title) in enumerate([('socal-downtown-los-angeles','Downtown Los Angeles'),('socal-malibu-coast-and-canyons','Malibu coast & canyons'),('socal-temecula-wine-country','Temecula wine country'),('socal-coastal-orange-county','Coastal Orange County'),('socal-centralinland-orange-county','Central / inland Orange County')]):
    heading = audit.find(id=id)
    cells = audit.select('#socal table')[0].select('tbody tr')[area_index].find_all('td')
    budget = '<h2>Wedding-day budget</h2><p>Modeled scenarios, not venue quotes. Original low, middle, and high figures for one professionally staffed wedding day.</p><div class="scroll"><table><thead><tr><th>Guests</th><th class="num">Low</th><th class="num">Middle</th><th class="num">High</th></tr></thead><tbody>'
    for guests, cell in zip([100,150,200,250],cells[1:]):
        budget += f'<tr><td>{guests}</td>' + ''.join(f'<td class="num">{escape(value.strip())}</td>' for value in cell.get_text().split('/')) + '</tr>'
    budget += '</tbody></table></div><p class="caption"><a href="/destinations/socal/#socal-how-the-estimates-were-built">Model assumptions and source-linked inputs →</a></p><h2>Venue shortlist</h2>'
    nodes = [str(heading).replace('<h4','<h2').replace('</h4>','</h2>'),budget]
    for sibling in heading.next_siblings:
        if getattr(sibling,'name',None) in ['h3','h4']: break
        nodes.append(str(sibling))
    url = '/destinations/' + id.removeprefix('socal-') + '/'
    add(url,title,'Southern California',''.join(nodes), 'Venue fit, published pricing, and the original source links.')
    for el in pages[url]['body'].select('[id]'): anchors[el['id']] = url
    area_cards += f'<a class="area-link" href="{url}">{escape(title)} →</a>'
    # The overview keeps the full budget model but moves these venue tables to focused pages.
socal_page = pages['/destinations/socal/']['body']
for favorite in front_runners:
    notice = f'<aside class="notice front-runner-notice"><p class="eyebrow">Your {escape(favorite["area"])} front-runner</p><p><strong><a href="{escape(favorite["url"])}">{escape(favorite["name"])} ↗</a></strong></p><p>{escape(favorite["note"])}</p></aside>'
    if favorite['destination'] in pages:
        pages[favorite['destination']]['body'].insert(0, BeautifulSoup(notice,'html.parser'))
venue_heading = socal_page.find(id='socal-venue-shortlist')
for sibling in list(venue_heading.next_siblings):
    sibling.extract()
venue_heading.insert_after(BeautifulSoup('<div class="area-links">'+area_cards+'</div>','html.parser'))

markdown = mistune.create_markdown(escape=False, plugins=['table','strikethrough','url'])
add('/planners/', 'Wedding planners', 'Planning together', markdown((ROOT / 'content/rome-planners.md').read_text()), 'The Rome shortlist: villa experience, American couples, published fees and the questions still open.')
venue_research = [
 ('gather-greene.md','/venues/gather-greene/','Gather Greene','Coxsackie / Catskills · Weekend-only costs, cabin liability, Pavilion fit and open-air rain limitations.'),
 ('villa-vienna.md','/venues/villa-vienna/','Villa Vienna','Pala / Temecula · Ally’s garden-estate find, conditional outdoor layouts and modeled costs.'),
 ('foundry-research.md','/venues/the-foundry/','The Foundry','Long Island City · Guest-count fit, seasonal limits, rentals, catering, and curfew.'),
 ('tavern-on-the-green.md','/venues/tavern-on-the-green/','Tavern on the Green','Central Park · Room capacities, packages, fees, budget scenarios, and tour questions.'),
 ('brindare-estate-update.md','/venues/brindare-estate/','Brindare Estate: current name & official packet','St. Helena · Seasonal published fees, indoor rain limit, and the preserved Tre Posti evidence.')]
research = [
 ('hamptons-research.md','/destinations/hamptons/','The Hamptons','New York'),
 ('socal-research.md','/research/southern-california/','Southern California research','Research'),
 ('milan-venues.md','/venues/milan/','Milan venue shortlist','Venues'),
 ('audit-validation.md','/research/validation/','What the audit verifies','Research')]
research += [(filename, url, title, 'Venue research' if filename in ('brindare-estate-update.md', 'villa-vienna.md') else 'New York venues') for filename, url, title, _ in venue_research]
research += [(item['filename'], item['url'], item['title'], 'Curated research') for item in json.loads((ROOT/'content/curated-reports.json').read_text())]
research += [('catskills-venues.md', '/research/curated/catskills/', 'Catskills: peak-Saturday alternatives to Gather Greene', 'Curated research')]
file_links = {'wedding-cost-audit.html':'/compare/'}
for filename, path, title, group in research:
    source = (ROOT / 'content' / filename).read_text()
    source = re.sub(r'^---\n.*?\n---\n', '', source, flags=re.S)
    source = re.sub(r'^# .*\n', '', source, count=1)
    doc = BeautifulSoup(markdown(source.replace('\\$', '$')), 'html.parser')
    # Preserve historical wording without repeating an outdated geographic exclusion.
    if 'Hudson Valley' in doc.get_text():
        notice = BeautifulSoup('<aside class="notice">Scope update: Catskills are back in scope; Tarrytown is out. Broader Hudson Valley scope has not been reconfirmed. Older regional exclusions below describe the original research brief, not a current Catskills exclusion. <a href="/shortlist/destinations/catskills/">See Gather Greene and the Catskills notes →</a></aside>', 'html.parser')
        doc.insert(0, notice)
    for table in doc.select('table'):
        wrapper = doc.new_tag('div', attrs={'class':'scroll'})
        table.wrap(wrapper)
    research_date = {'gather-greene.md': 'December 7, 2026', 'catskills-venues.md': 'December 8, 2026'}.get(filename, 'December 6, 2026')
    add(path, title, group, doc, 'Source-linked research · ' + research_date)
    file_links[filename] = path

# Link venue names to source-backed URLs, never guessed addresses.
venue_links = json.loads((ROOT/'content/venue-links.json').read_text())
location_links = {'Central/inland OC': '/destinations/centralinland-orange-county/', 'Hamptons / South Fork': '/destinations/hamptons/'}
for page in pages.values():
    for row in page['body'].select('tr'):
        cells = row.find_all('td',recursive=False)
        if not cells or cells[0].find('a'): continue
        name = cells[0].get_text(' ',strip=True)
        url = next((url for key,url in (venue_links | location_links).items() if key.casefold() in name.casefold()), None)
        headers = row.find_parent('table').find_all('th')
        is_venue_table = headers and headers[0].get_text(' ',strip=True) == 'Venue'
        if not url and is_venue_table:
            source_link = row.select_one('a[href^="https://"]')
            if source_link: url = source_link['href']
        if url:
            link = page['body'].new_tag('a',href=url)
            for child in list(cells[0].contents): link.append(child.extract())
            cells[0].append(link)

# Hamptons figures come straight from the separate South Fork research table.
hamptons = pages['/destinations/hamptons/']['body'].find('table')
comparison = pages['/compare/']['body']
row = comparison.new_tag('tr')
label = comparison.new_tag('td')
link = comparison.new_tag('a',href='/destinations/hamptons/')
link.string = 'Hamptons / South Fork'
label.append(link); row.append(label)
for source_row in hamptons.select('tbody tr'):
    cell = comparison.new_tag('td',attrs={'class':'num'})
    cell.string = source_row.find_all('td')[2].get_text(' ',strip=True)
    row.append(cell)
cell = comparison.new_tag('td',attrs={'class':'num'}); cell.string = '—'; row.append(cell)
comparison.select_one('tbody').append(row)
note = comparison.new_tag('p',attrs={'class':'caption'})
note.string = 'Hamptons / South Fork shows the modeled middle scenarios from the separate December 6 research; per-guest amounts were not published in that table.'
comparison.find(id='comparison').append(note)

def card(url, title, text, eyebrow=''):
    return f'<a class="card" href="{url}"><span class="card-kicker">{escape(eyebrow)}</span><h2>{escape(title)} <span aria-hidden="true">↗</span></h2><p>{escape(text)}</p></a>'

venue_cards = '<div class="card-grid">' + ''.join(card(url, title, description) for _, url, title, description in venue_research) + '</div>'
venue_page = pages['/venues/']
venue_page['body'].find('h2').insert_after(BeautifulSoup('<section><h2>Venue deep dives</h2><p>Research by venue, including options for smaller guest counts. Check each page for seated dinner and dancing limits.</p>' + venue_cards + '</section>', 'html.parser'))
add('/venues/', venue_page['title'], venue_page['group'], venue_page['body'], venue_page['description'])
pages['/destinations/manhattan/']['body'].insert(0, BeautifulSoup('<aside class="quiet-note">A closer look at Central Park: <a href="/venues/tavern-on-the-green/">Tavern on the Green research →</a></aside>', 'html.parser'))

home = '''<section class="intro"><p class="eyebrow">Will Hunter & Ally Gerard</p><h1>Your wedding,<br>one page at a time.</h1><p class="lead">All the possibilities. A little less overwhelm.<br>A home for the research as you find your way to a plan.</p></section>
<section class="start-panel"><div><p class="eyebrow">A good place to start</p><h2>First, find your kind of place.</h2><p>Put the budgets side by side, then open the places that feel like you. Nothing is decided yet.</p><a class="primary" href="/compare/">Compare the destinations <span aria-hidden="true">→</span></a></div><div class="rings" aria-hidden="true"><span></span><span></span></div></section>
<section class="home-section"><div class="section-heading"><h2>The planning notebook</h2><span>Find what you need, not everything at once.</span></div><div class="card-grid">'''
home += card('/compare/', 'Compare budgets', 'One wedding day, across places and guest counts. Sort any column or drag its edge to resize.', '01 / The big picture')
home += card('/destinations/', 'Explore destinations', 'Coast, city, wine country, or somewhere abroad. Each place has its own page.', '02 / The possibilities')
home += card('/venues/', 'Find a room that fits', 'Venue notes for a larger celebration, plus closer looks at NYC and Milan.', '03 / The practical details')
home += card('/research/', 'Follow the research', 'The source library, corrections, and the assumptions behind every estimate.', '04 / The fine print')
home += '''</div></section><section class="home-section"><div class="section-heading"><h2>Where things stand</h2><a href="/plan/">Planning notes →</a></div><div class="status-grid"><div><span>Guest count</span><strong>100–250</strong><small>Exploring, not decided</small></div><div><span>Location & date</span><strong>Still open</strong><small>Room for the right place</small></div><div><span>Budget</span><strong>Not set yet</strong><small>Comparing the possibilities</small></div></div></section><aside class="quiet-note">All costs are planning estimates, not live quotes. Research dates and source links stay with the notes. <a href="/method/">How to read the numbers →</a></aside>'''
home += '<aside class="quiet-note front-runner-notice"><strong>Current front-runners:</strong> ' + '; '.join(f'<a href="{escape(item["url"])}">{escape(item["name"])}</a> in {escape(item["area"])}' for item in front_runners) + '. <a href="/plan/">Shortlist notes →</a></aside>'
add('/', 'Our wedding notebook', 'Home', home)

location_body = '<p class="lead">A smaller page for every possibility. Choose a region, then go a little deeper.</p><div class="jump-links">' + ''.join(f'<a href="#{slug(r)}">{r}</a>' for r in ['California','New York','Europe','Japan']) + '</div>'
for region in ['California','New York','Europe','Japan']:
    location_body += f'<section class="home-section" id="{slug(region)}"><h2>{region}</h2><div class="destination-grid">'
    for id, title, group in locations + [('hamptons','The Hamptons','New York')]:
        if group != region: continue
        desc = {'socal':'Downtown LA, Malibu, Temecula, and coastal or inland Orange County.', 'long-island':'Bundled halls and North Fork vineyards are different budgets.', 'como':'Separate city and lake budgets, with a Milan venue shortlist.', 'hamptons':'South Fork budgets, venue fit, seasonality, and source notes.'}.get(id, 'Budgets, guest counts, venue fit, and planning notes.')
        location_body += card(f'/destinations/{id}/', title, desc)
    location_body += '</div></section>'
location_body += '<aside class="quiet-note">Catskills are back in scope, including <a href="/shortlist/venues/gather-greene/">Gather Greene</a>; Tarrytown is out. Broader Hudson Valley scope has not been reconfirmed. New York suburbs, Long Island, and New Jersey remain open.</aside>'
add('/destinations/', 'Explore destinations', 'Destinations', location_body)

add('/research/cost-scope/','Common-scope cost allowances','Research', markdown((ROOT/'content/cost-scope-adjustments.md').read_text()),'Original costs, sourced top-ups and explicit gaps.')
research_body = '<p class="lead">The original notes and the transparent allowances that connect them.</p><div class="card-grid">'
research_body += card('/research/cost-scope/','Common-scope cost allowances','The exact attire, beauty, transport and vendor allowances used to adjust unlike reports.')
for url, title, desc in [('/method/','How the estimates work','Scope, currencies, exclusions, and the dates behind the numbers.'),('/research/validation/','Audit checks & corrections','What was verified, what needs relabeling, and what still needs a quote.'),('/research/southern-california/','Southern California deep dive','Source-linked venue and budget research for five distinct areas.'),('/destinations/hamptons/','The Hamptons','South Fork scenarios and source-linked venue research.'),('/venues/milan/','Milan venue research','The published starting prices and the rooms behind the shortlist.'),('/sources/','Original audit sources','Every original citation, with its destination links preserved.')]:
    research_body += card(url,title,desc)
for _, url, title, description in venue_research:
    research_body += card(url,title,description)
for report in json.loads((ROOT/'content/curated-reports.json').read_text()):
    research_body += card(report['url'],report['title'],'Complete supplied report, original tables, price inputs, source links and search methodology.')
research_body += card('/research/curated/catskills/', 'Catskills: alternatives to Gather Greene', 'Seven peak-Saturday picks, Full Moon first; 100–250 guests, weather verdicts, capacity footnotes and source links.')
add('/research/','Research & sources','Research',research_body+'</div>')

plan = '''<p class="lead">A clear record of what is open, what matters, and what comes next.</p><section><h2>Still open</h2><p>No location, date, season, budget, or guest count has been decided. The current exploration is roughly 100 to 250 attending guests.</p></section><section><h2>What matters so far</h2><ul><li>Family is in Ridgefield, Connecticut, so East Coast access matters.</li><li>In the LA area, start with the water or wine country: Malibu, Temecula, and the Orange County coast.</li><li>Hudson Valley is off the list because a close friend is marrying there. New York suburbs, Long Island, and New Jersey remain open.</li></ul></section><section><h2>Make the next comparison useful</h2><ol><li>Pick a guest-count scenario in <a href="/compare/">Compare budgets</a>.</li><li>Open a few <a href="/destinations/">destination pages</a> and compare guest travel, not just the wedding-day total.</li><li>For venues, confirm seated dinner <em>with dancing</em> and the same-sized rain backup.</li><li>Before requesting a quote, choose the same scope: date options, headcount, minimums, room fees, food and bar, rentals, tax, administration, and gratuity.</li></ol><p>No vendor will be contacted without an approved draft.</p></section><aside class="quiet-note">This notebook organizes the research. To add a decision or update a page, <a href="https://app.devin.ai/sessions/88ae85f283364c2183a7dd95b9522d80">request a change</a>.</aside>'''
plan = '<aside class="notice front-runner-notice"><p class="eyebrow">Current front-runners</p><ul>' + ''.join(f'<li><strong><a href="{escape(item["url"])}">{escape(item["name"])}</a></strong> — {escape(item["note"])} <a href="{escape(item["destination"])}">{escape(item["area"])} notes →</a></li>' for item in front_runners) + '</ul></aside>' + plan
plan = plan.replace('Hudson Valley is off the list because a close friend is marrying there.', 'Catskills are back in scope, including <a href="/shortlist/venues/gather-greene/">Gather Greene</a>. Tarrytown is out; broader Hudson Valley scope has not been reconfirmed.')
add('/plan/','Planning notes','Planning',plan)
add('/search/','Search the notebook','Search','<p class="lead">Find a place, a venue, or a detail in the research.</p><form class="search-form" action="/search/"><label for="query">Search all pages</label><div><input id="query" name="q" type="search" placeholder="Try Malibu, 200 guests, or rain backup" autocomplete="off"><button class="primary">Search</button></div></form><p id="search-status" role="status"></p><div id="search-results" class="search-results"></div>')

legacy_locations = [(key,title,region,f'/destinations/{key}/') for key,title,region in locations]
legacy_locations += [('hamptons','The Hamptons','New York','/destinations/hamptons/')]
legacy_locations += [(key.removeprefix('socal-'), pages['/destinations/'+key.removeprefix('socal-')+'/']['title'], 'California', '/destinations/'+key.removeprefix('socal-')+'/') for key in ['socal-downtown-los-angeles','socal-malibu-coast-and-canyons','socal-temecula-wine-country','socal-coastal-orange-county','socal-centralinland-orange-county']]
shortlist = install_curated(add, pages, ROOT, legacy_locations)
pages['/']['body'].insert(0, BeautifulSoup('''<nav class="home-guest-actions" aria-label="Guest planning">
<a class="primary" href="/guests/">Guest list</a>
<a class="primary" href="/guests/sheet/">Guest spreadsheet</a>
<small>Private · same guest-list password</small>
</nav>''', 'html.parser'))
pages['/']['body'].append(BeautifulSoup('<section class="home-section"><h2>Find your planning team</h2><div class="card-grid">' + card('/planners/', 'Wedding planners', 'Ranked Rome shortlist and a source-linked scorecard for villa experience, reviews and fees.', 'Planning together') + '</div></section>', 'html.parser'))
pages['/shortlist/destinations/rome/']['body'].insert(0, BeautifulSoup('<aside class="quiet-note"><strong>Build the Rome team:</strong> <a href="/planners/">Compare wedding planners →</a> Villa experience, fees and work with American couples.</aside>', 'html.parser'))
pages['/research/curated/napa/']['body'].insert(0, BeautifulSoup('<aside class="notice"><strong>Current-name and pricing correction:</strong> <a href="/shortlist/venues/tre-posti/">Brindare Estate</a> is the current name of the venue this original report calls Tre Posti. <a href="/venues/brindare-estate/">Read the current official seasonal packet and updated model →</a> The historical wording, estimates and source URLs below are retained unchanged; they are not the latest published rate card.</aside>', 'html.parser'))
ranking_locations = {key: {'title': title, 'region': region} for key, title, region, _ in legacy_locations}
ranking_locations['queens'] = {'title': 'Queens / Long Island City', 'region': 'New York'}
for key, details in shortlist['destinations'].items():
    ranking_locations[key] = ranking_locations.get(key, {}) | details
add(ranking.PATH, 'Find your venue', 'Curated shortlist', ranking.body(shortlist, ranking_locations, ROOT),
    'Rank the shortlist by what matters to you, then compare the price, feel and wet-weather plan.')
for favorite in front_runners:
    if favorite['destination'].startswith('/shortlist/'):
        notice = f'<aside class="notice front-runner-notice"><p class="eyebrow">Your {escape(favorite["area"])} front-runner</p><p><strong><a href="{escape(favorite["url"])}">{escape(favorite["name"])}</a></strong></p><p>{escape(favorite["note"])}</p></aside>'
        pages[favorite['destination']]['body'].insert(0,BeautifulSoup(notice,'html.parser'))
for venue in shortlist['venues']:
    url=venue.get('official_url') or f'/shortlist/venues/{venue["id"]}/'
    for name in [venue['name']] + venue.get('aliases',[]):
        venue_links[name] = url
# Both the comparison detail and the original single-venue research get the
# same official-site action. Regional/collection pages are not venue pages.
venue_pages = {f'/shortlist/venues/{venue["id"]}/': venue for venue in shortlist['venues']}
venues_by_id = {venue['id']: venue for venue in shortlist['venues']}
for path, venue_id in {
    '/venues/gather-greene/': 'gather-greene',
    '/venues/villa-vienna/': 'villa-vienna',
    '/venues/the-foundry/': 'the-foundry',
    '/venues/tavern-on-the-green/': 'tavern-on-the-green',
    '/venues/brindare-estate/': 'tre-posti',
}.items():
    venue_pages[path] = venues_by_id[venue_id]
for key in shortlist['excluded_destinations']:
    path = f'/destinations/{key}/'
    if path in pages:
        pages[path]['group'] = 'Archived · no longer an option'
        pages[path]['description'] = 'Retained historical research. This destination is no longer in your active shortlist.'
        pages[path]['body'].insert(0, BeautifulSoup('<aside class="notice"><strong>Archived — no longer a current option.</strong> Will and Ally have ruled out this destination. <a href="/destinations/">See the active Italy and U.S. locations →</a></aside>', 'html.parser'))

nav = [('Start here',[('/', 'Overview'),('/compare/','Compare budgets'),('/destinations/','Destinations'),('/venues/','Venues for 200'),('/venues/milan/','Milan venues')]),('The details',[('/travel/','Guest travel'),('/budget-chart/','Budgets at a glance'),('/plan/','Planning notes')]),('The research',[('/research/','Research & sources'),('/method/','How to read the numbers'),('/research/validation/','Audit checks')])]
nav.insert(1, ('Venue deep dives', [(url, title) for _, url, title, _ in venue_research]))
nav = [('Your venue shortlist', [('/', 'Start with your venues'),('/shortlist/','Compare venues'),('/destinations/','Italy & U.S. locations'),('/shortlist/method/','The style & cost brief')]), ('Planning together', [('/plan/','Preferences & decisions'),('/travel/','Guest travel research')]), ('Original research', [('/compare/','Regional budget archive'),('/budget-chart/','Original budget chart'),('/venues/','Earlier venue shortlists'),('/research/','Research & sources'),('/research/destination-index/','Original destination index')])]
nav[0][1].insert(2, (ranking.PATH, 'Tune your venue ranking'))
nav[1][1].insert(0, (guest_list.PATH, 'Our guest list · private'))
nav[1][1].insert(1, ('/planners/', 'Wedding planners'))
nav[1][1].insert(1, (guest_sheet.PATH, 'Guest spreadsheet · private'))
base_style = audit.style.string
(OUT/'assets/audit.css').write_text(base_style)
(OUT/'assets/tables.js').write_text('\n'.join(s.get_text() for s in audit.find_all('script')))

for path, page in pages.items():
    doc = page['body']
    # Names in recommendations, examples, corrections, and source titles matter
    # just as much as names in table cells. Leave existing citations untouched.
    names = dict(venue_links)
    local_aliases={
        'florence':{'Corsini':'villa-corsini-a-mezzomonte','Lilliano':'villa-medicea-di-lilliano-wine-estate','Castelletti':'villa-castelletti','Tolomei':'villa-tolomei','Artimino':'tenuta-di-artimino-villa-la-ferdinanda','Lavacchio':'fattoria-lavacchio','Vicchiomaggio':'castello-vicchiomaggio','Tepidarium':'tepidarium-del-roster','Tenuta di Artimino':'tenuta-di-artimino-villa-la-ferdinanda'},
        'santa-barbara':{'Gainey':'gainey-vineyard','Rincon':'rincon-beach-club','Firestone':'firestone-vineyard','Sunstone':'sunstone-villa','Dos Pueblos':'dos-pueblos-orchid-farm','Roblar':'roblar-farm'},
        'rome':{'Torcrescenza':'torcrescenza','La Serra':'la-serra-eventi-green','Antiche Scuderie':'antiche-scuderie-odescalchi','Pietra Porzia':'tenuta-di-pietra-porzia'},
        'la-jolla':{'Fairmont':'fairmont-grand-del-mar','Lodge':'the-lodge-at-torrey-pines','Scripps':'scripps-seaside-forum','Woman’s Club':'la-jolla-woman-s-club','The Inn':'the-inn-at-rancho-santa-fe','L’Auberge':'lauberge-del-mar'},
        'napa':{'Tre Posti':'tre-posti','CIA':'cia-at-greystone','Stanly':'stanly-ranch','Jacuzzi':'jacuzzi-family-vineyards'},
        'nj-ct-suburbs':{'Wadsworth Mansion':'wadsworth-mansion-at-long-hill-estate'}
    }
    for region,aliases in local_aliases.items():
        if path==f'/research/curated/{region}/':
            names.update({name:f'/shortlist/venues/{key}/' for name,key in aliases.items()})
    if path in ['/venues/milan/', '/destinations/como/']:
        names['Four Seasons'] = names['Four Seasons Hotel Milano']
        names['Park Hyatt'] = names['Park Hyatt Milan']
    elif path == '/destinations/kyoto/':
        names['Four Seasons'] = names['Four Seasons Hotel Kyoto']
        names['Park Hyatt'] = names['Park Hyatt Kyoto']
        names['Ritz-Carlton'] = names['The Ritz-Carlton Kyoto']
    if path == '/destinations/la-jolla/':
        names['The Lodge'] = names['The Lodge at Torrey Pines']
    if path == '/venues/':
        names['Wall Street'] = names['Cipriani 42nd']
        names['25 Broadway'] = names['Cipriani 42nd']
    normalized = {name.replace('’', "'").casefold(): url for name,url in names.items()}
    expressions = [re.escape(name.replace('’', "'")).replace("'", "['’]") for name in sorted(names,key=len,reverse=True)]
    venue_pattern = re.compile(r'(?<!\w)(?:' + '|'.join(expressions) + r')(?!\w)', re.IGNORECASE)
    for node in list(doc.find_all(string=True)):
        if node.find_parent(['a','script','style','code','button']): continue
        value = str(node)
        matches = list(venue_pattern.finditer(value))
        if not matches: continue
        fragments = []
        position = 0
        for match in matches:
            fragments.append(value[position:match.start()])
            link = doc.new_tag('a', href=normalized[match.group().replace('’', "'").casefold()])
            link['class'] = ['venue-link']
            link.string = match.group()
            fragments.append(link)
            position = match.end()
        fragments.append(value[position:])
        node.replace_with(*fragments)
    for link in doc.select('a[href]'):
        href = link['href']
        if href.startswith('#'):
            target = href[1:]
            if not doc.find(id=target):
                if target in anchors: link['href'] = anchors[target] + '#' + target
                else: raise ValueError(f'Unresolved source anchor {href} on {path}')
        elif not href.startswith(('http://','https://','/','mailto:','tel:')):
            filename, _, fragment = href.partition('#')
            filename = filename.rsplit('/',1)[-1]
            if filename=='wedding.md':
                link['href']='/compare/#comparison' if fragment else '/plan/'
            if filename in file_links:
                destination = anchors.get(fragment,file_links[filename]) if filename == 'wedding-cost-audit.html' else file_links[filename]
                link['href'] = destination + (('#'+fragment) if fragment else '')
        if link['href'].startswith(('http://','https://')):
            link['target'] = '_blank'
            link['rel'] = 'noopener noreferrer'
    if path.startswith('/research/curated/'):
        # An unverified screened lead may have no official URL. Link its name to
        # its cited evidence, never manufacture a venue website.
        for table in doc.select('table'):
            headers=table.select('thead th')
            vi=next((i for i,h in enumerate(headers) if re.search(r'venue',h.get_text(),re.I)),None)
            if vi is None: continue
            for row in table.select('tbody tr'):
                cells=row.find_all('td',recursive=False)
                if vi>=len(cells) or cells[vi].find('a'): continue
                cell=cells[vi]
                if not cell.get_text(strip=True) or re.match(r'Area:|Hudson Valley|Scenario|Input',cell.get_text(strip=True),re.I): continue
                source=row.find('a',href=re.compile(r'^https?://'))
                if source:
                    link=doc.new_tag('a',href=source['href'],target='_blank',rel='noopener noreferrer')
                    link['title']='Open the cited evidence for this screened venue'
                else:
                    heading=table.find_previous(['h2','h3'])
                    if not heading: continue
                    if not heading.get('id'): heading['id']=slug(heading.get_text())
                    link=doc.new_tag('a',href=path+'#'+heading['id'])
                    link['title']='Read the research context; no official venue URL verified'
                for child in list(cell.contents): link.append(child.extract())
                cell.append(link)
    # Avoid repeating the old section title below the new page title.
    first = doc.find(['h1','h2'])
    if not path.startswith('/shortlist/') and path not in ['/', '/destinations/', '/research/', '/plan/', '/planners/', '/search/', ranking.PATH, guest_list.PATH, guest_sheet.PATH] + [item[1] for item in research] and first:
        first.name = 'h2'
        first['class'] = first.get('class', []) + ['source-heading']
    headings = [h for h in doc.select('h2,h3,h4') if 'source-heading' not in h.get('class',[])]
    toc = ''
    if headings and path not in ['/', '/destinations/', '/research/', ranking.PATH, guest_list.PATH, guest_sheet.PATH]:
        toc = '<details class="page-toc"><summary>On this page</summary><div>' + ''.join(f'<a href="#{h["id"]}">{escape(h.get_text(" ",strip=True))}</a>' for h in headings) + '</div></details>'
    sidebar = ''
    for label, items in nav:
        sidebar += f'<div class="nav-group"><p>{label}</p>'
        for url, title in items:
            selected = path == url or (url == '/destinations/' and path.startswith('/shortlist/destinations/'))
            sidebar += f'<a href="{url}"' + (' aria-current="page"' if selected else '') + f'><span class="nav-dot" aria-hidden="true"></span>{title}</a>'
        sidebar += '</div>'
    venue_action = ''
    if path in venue_pages:
        venue = venue_pages[path]
        if venue.get('official_url'):
            venue_action = f'<a class="primary venue-site-button" href="{escape(venue["official_url"], quote=True)}" target="_blank" rel="noopener noreferrer" aria-label="Visit {escape(venue["name"], quote=True)} website (opens in a new tab)">Visit venue site <span aria-hidden="true">↗</span></a>'
        else:
            venue_action = '<p class="venue-site-pending">Official site pending — venue identity not yet confirmed.</p>'
    title = '' if path in ('/', ranking.PATH) else f'<header class="page-header"><p class="eyebrow">{escape(page["group"])}</p><h1>{escape(page["title"])}</h1>{venue_action}<p class="lead">{escape(page["description"])}</p></header>'
    related = ''
    if path.startswith('/destinations/') and path != '/destinations/':
        related = '<aside class="related"><a href="/destinations/">← All destinations</a><a href="/compare/">Compare budgets →</a>'
        if path.endswith('/como/'): related += '<a href="/venues/milan/">Milan venue shortlist →</a>'
        if path.endswith('/socal/'): related += '<a href="/research/southern-california/">Full Southern California research →</a>'
        if page['group'] == 'Southern California': related += '<a href="/destinations/socal/">All LA-area budgets & assumptions →</a>'
        related += '</aside>'
    elif page['group'] == 'New York venues':
        related = '<aside class="related"><a href="/venues/">← Venue shortlists</a><a href="/destinations/#new-york">New York destinations →</a><a href="/research/">All research →</a></aside>'
    elif path == '/research/curated/catskills/':
        related = '<aside class="related"><a href="/shortlist/destinations/catskills/">← Catskills venue comparison</a><a href="/venues/gather-greene/">Gather Greene benchmark →</a><a href="/research/">All research →</a></aside>'
    extra = '<link rel="stylesheet" href="/assets/shortlist.css"><link rel="stylesheet" href="/assets/notebook.css"><script defer src="/assets/shortlist.js"></script><script defer src="/assets/notebook.js"></script>'
    if path == ranking.PATH:
        extra += '<style>' + (ROOT / 'ranking/ranking.css').read_text() + '</style>'
    if path in [guest_list.PATH, guest_sheet.PATH]:
        extra += '<meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\'; style-src \'self\'; connect-src \'self\' https://*.supabase.co; img-src \'self\' data:; object-src \'none\'; base-uri \'self\'; form-action \'none\'"><link rel="stylesheet" href="/assets/guests.css"><script type="module" src="/assets/guests.js"></script>'
        if path == guest_sheet.PATH:
            extra = extra.replace('/assets/guests.js', '/assets/guest-sheet.js') + '<link rel="stylesheet" href="/assets/guest-sheet.css">'
    html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(page['title'])} · Will & Ally</title><meta name="theme-color" content="#f7f6f2"><meta name="description" content="Will and Ally’s wedding planning notebook: destinations, costs, venues, and the research behind them."><link rel="icon" href="/assets/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/assets/icon-192.png"><link rel="manifest" href="/assets/manifest.json" crossorigin="use-credentials"><link rel="stylesheet" href="/assets/audit.css"><link rel="stylesheet" href="/assets/site.css"><script defer src="/assets/tables.js"></script><script defer src="/assets/site.js"></script>{extra}</head><body><a class="skip-link" href="#main">Skip to content</a><aside class="sidebar" id="navigation"><a href="/" class="wordmark"><span class="monogram">W<span>&</span>A</span><span>Will & Ally<small>The wedding notebook</small></span></a><a class="search-link" href="/search/">⌕ <span>Search the notebook</span></a><nav aria-label="Main navigation">{sidebar}</nav><div class="sidebar-foot">A little closer to “I do.”<small>Planning together, one decision at a time.</small></div></aside><div class="workspace"><header class="topbar"><button class="menu-toggle" aria-controls="navigation" aria-expanded="false" aria-label="Open navigation">☰</button><div class="breadcrumb"><a href="/">Our wedding</a><span aria-hidden="true">/</span><span>{escape(page['title'])}</span></div><span class="top-note">A work in progress, together.</span></header><main id="main" class="page {'home' if path=='/' else ''}">{title}{toc}<div class="page-content">{str(doc)}</div>{related}<footer class="site-footer"><span>Will & Ally · Wedding notebook</span><a href="https://app.devin.ai/sessions/88ae85f283364c2183a7dd95b9522d80" target="_blank" rel="noopener">Request a change ↗</a></footer></main></div></body></html>'''
    dest = OUT / path.strip('/') / 'index.html'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html)

index = [dict(url=path,title=p['title'],group=p['group'],text=p['body'].get_text(' ',strip=True)) for path,p in pages.items() if path != '/search/']
(OUT/'assets/search.json').write_text(json.dumps(index,ensure_ascii=False))
expected={OUT / path.strip('/') / 'index.html' for path in pages}
for stale in set(OUT.rglob('index.html'))-expected:
    stale.unlink()  # Remove only obsolete generated pages, never source files.
print(f'Built {len(pages)} pages; preserved source anchors and original table scripts.')
