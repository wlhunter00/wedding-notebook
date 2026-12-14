"""Content and link checks for generated pages, independent of a browser."""
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit, unquote
import re
import json
import argparse
from bs4 import BeautifulSoup
import mistune
import guest_list

ROOT=Path(__file__).parent
parser=argparse.ArgumentParser()
parser.add_argument('--pages',action='store_true',help='Verify the /wedding-notebook/ Pages copy')
args=parser.parse_args()
OUT=ROOT/('docs' if args.pages else 'dist')
def read_page(path):
    text=path.read_text()
    if args.pages:
        text=text.replace('"/wedding-notebook/','"/').replace("'/wedding-notebook/","'/")
    return BeautifulSoup(text,'html.parser')
docs={('/'+str(p.parent.relative_to(OUT)).strip('.')+'/').replace('//','/'):read_page(p) for p in OUT.rglob('index.html')}
errors=[]
links=0
guest_list.parse_public_config((OUT / 'assets/guest-config.json').read_text())
guest_doc = docs.get(guest_list.PATH)
if not guest_doc:
    errors.append('Missing private guest-list shell')
else:
    for selector in ['#guest-workspace[hidden]', '#guest-rows:empty', '#guest-password[type="password"]', 'meta[name="robots"][content="noindex,nofollow"]', 'script[type="module"][src="/assets/guests.js"]']:
        if not guest_doc.select_one(selector):
            errors.append(f'Guest-list privacy shell missing: {selector}')
for pattern in ['*.xlsx', '*seed*.json', '.env*']:
    if list(OUT.rglob(pattern)):
        errors.append(f'Private import/configuration file in public output: {pattern}')
for path,doc in docs.items():
    ids=[el['id'] for el in doc.select('[id]')]
    if len(ids)!=len(set(ids)): errors.append(f'Duplicate ids: {path}')
    if len(doc.find_all('h1')) != 1: errors.append(f'Expected one h1: {path}')
    for a in doc.select('[href],[src]'):
        href=a.get('href') or a.get('src')
        if not href or href.startswith(('http:','https:','data:','mailto:')): continue
        links+=1
        target=urlsplit(href)
        if not target.path: target_doc=doc
        elif target.path in docs: target_doc=docs[target.path]
        else:
            file=OUT/target.path.lstrip('/')
            if not file.is_file(): errors.append(f'Missing file {href} on {path}')
            continue
        if target.fragment and not target_doc.find(id=unquote(target.fragment)):
            errors.append(f'Missing anchor {href} on {path}')
    if doc.select_one('script[src*="tables.js"]') is None: errors.append(f'Missing table behavior: {path}')

source=BeautifulSoup((ROOT/'content/audit.html').read_text(),'html.parser')
def texts(table):
    return [[re.sub(r'\s+',' ',c.get_text()).strip() for c in r.find_all(['td','th'],recursive=False)] for r in table.select('tr')]
# Every retained original table must survive with exactly the same cell values.
generated_tables=[texts(t) for doc in docs.values() for t in doc.select('.page-content table')]
original_count=0
for table in source.select('table'):
    if table.find_parent(id='hudson'): continue
    original=texts(table)
    original=[r for r in original if not r or 'Hudson Valley' not in r[0]]
    if table.find_parent(id='comparison'):
        candidates=[t for t in generated_tables if t and t[0]==original[0]]
        if not any(all(r in t for r in original) for t in candidates): errors.append('Comparison figures changed')
    elif original not in generated_tables:
        errors.append(f'Original table changed: {original[:2]}')
    original_count+=1

if 'Hudson Valley' in docs['/compare/'].select_one('#comparison').get_text(): errors.append('Unconfirmed broad Hudson region in comparison')
if 'Hudson' in docs['/budget-chart/'].select_one('#chart').get_text(): errors.append('Unconfirmed broad Hudson region in chart')
if '/destinations/hudson/' in docs: errors.append('Unconfirmed broad Hudson region has active page')
for row in docs['/compare/'].select('tbody tr'):
    link=row.find('td').find('a')
    if not link or not link['href'].startswith('/destinations/'):
        errors.append(f'Comparison location does not link to its destination: {row.get_text()}')
for path,doc in docs.items():
    for table in doc.select('.page-content table'):
        th=table.find('th')
        if not th or not re.match(r'^Venue\b',th.get_text(strip=True)): continue
        for row in table.select('tbody tr'):
            first=row.find('td')
            if first and not first.find('a') and not re.match(r'Area:|Hudson Valley',first.get_text(strip=True)):
                errors.append(f'Unlinked venue {first.get_text()} on {path}')

# Scan every occurrence, not just the first column of selected tables.
venue_names=list(json.loads((ROOT/'content/venue-links.json').read_text())) + ['Four Seasons','Park Hyatt','Ritz-Carlton','The Lodge']
coverage=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(name.replace('’', "'")).replace("'", "['’]") for name in sorted(venue_names,key=len,reverse=True))+r')(?!\w)',re.I)
venue_mentions=0
for path,doc in docs.items():
    for node in doc.select_one('.page-content').find_all(string=True):
        if node.find_parent(['script','style','code']):continue
        matches=list(coverage.finditer(str(node)))
        venue_mentions+=len(matches)
        if matches and not node.find_parent('a'):
            errors.append(f'Unlinked venue mention on {path}: {matches[0].group()}')
    if doc.select('a a'): errors.append(f'Nested links on {path}')

for path,url in [('/venues/milan/','https://www.fourseasons.com/milan/weddings/venues/'),('/destinations/kyoto/','https://www.fourseasons.com/kyoto/weddings/')]:
    for link in docs[path].select('.page-content a'):
        if link.get_text(strip=True)=='Four Seasons' and link['href']!=url:
            errors.append(f'Four Seasons links to wrong city: {path}')

for favorite in json.loads((ROOT/'content/front-runners.json').read_text()):
    for path in ['/', '/plan/', favorite['destination']]:
        notice=docs[path].select_one('.page-content .front-runner-notice')
        if not notice or not any(link.get('href')==favorite['url'] and favorite['name'] in link.get_text() for link in notice.find_all('a')):
            errors.append(f'Front-runner missing or not directly linked: {favorite["name"]} on {path}')

source_links={a['href'] for a in source.select('#sources a[href]')}
library_links={a['href'] for a in docs['/sources/'].select('#sources a[href]')}
if not source_links.issubset(library_links): errors.append('Original source citation removed or changed')

# Newly supplied venue research must retain every figure, table, and source.
markdown=mistune.create_markdown(escape=False, plugins=['table','strikethrough','url'])
planner_page=docs.get('/planners/')
if planner_page is None:
    errors.append('Missing Rome planner page')
else:
    planner_source=BeautifulSoup(markdown((ROOT/'content/rome-planners.md').read_text()), 'html.parser')
    scorecard=planner_page.select_one('.page-content .scroll table')
    if scorecard is None or texts(scorecard)!=texts(planner_source.table):
        errors.append('Rome planner scorecard missing or changed')
    else:
        for actual, expected in zip(scorecard.select('td'), planner_source.table.select('td')):
            if [a['href'] for a in actual.select('a[href]')]!=[a['href'] for a in expected.select('a[href]')]:
                errors.append('Rome planner scorecard citation changed')
    if 'Draft inquiry' in planner_page.get_text():
        errors.append('Private inquiry draft published on Rome planner page')

for filename, path in [('foundry-research.md','/venues/the-foundry/'),('tavern-on-the-green.md','/venues/tavern-on-the-green/'),('gather-greene.md','/venues/gather-greene/'),('catskills-venues.md','/research/curated/catskills/')]:
    if not docs[path].select_one('.related a[href="/research/"]'):
        errors.append(f'Original venue related-navigation missing: {path}')
    raw=(ROOT/'content'/filename).read_text()
    raw=re.sub(r'^---\n.*?\n---\n','',raw,flags=re.S)
    raw=re.sub(r'^# .*\n','',raw,count=1)
    original=BeautifulSoup(markdown(raw), 'html.parser')
    if filename == 'gather-greene.md':
        # This scope update is outside the preserved research text.
        content_copy = BeautifulSoup(str(docs[path].select_one('.page-content')), 'html.parser')
        content_copy.select_one('aside.notice').decompose()
    else:
        content_copy = docs[path].select_one('.page-content')
    content=content_copy
    if re.sub(r'\s+',' ',original.get_text()).strip()!=re.sub(r'\s+',' ',content.get_text()).strip():
        errors.append(f'Venue research text or figures changed: {path}')
    source_urls = {a['href'] for a in original.select('a[href]')}
    if filename == 'catskills-venues.md':
        routes = {'gather-greene.md': '/venues/gather-greene/', 'nj-ct-suburbs-venues.md': '/research/curated/nj-ct-suburbs/'}
        source_urls = {routes.get(url, url) for url in source_urls}
    if not source_urls.issubset({a['href'] for a in content.select('a[href]')}):
        errors.append(f'Venue research source missing: {path}')
    if [texts(t) for t in original.select('table')]!=[texts(t) for t in content.select('table')]:
        errors.append(f'Venue research table changed: {path}')
    if content.select_one('h2.source-heading'):
        errors.append(f'Venue research section heading hidden: {path}')
assert not errors, '\n'.join(errors)
print(f'PASS: {len(docs)} pages, {links} internal links/assets, {venue_mentions} linked venue mentions, {original_count} original tables, and {len(source_links)} audit source URLs.')
