"""Content and link checks for generated pages, independent of a browser."""
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit, unquote
import re
from bs4 import BeautifulSoup

ROOT=Path(__file__).parent
OUT=ROOT/'dist'
docs={('/'+str(p.parent.relative_to(OUT)).strip('.')+'/').replace('//','/'):BeautifulSoup(p.read_text(),'html.parser') for p in OUT.rglob('index.html')}
errors=[]
links=0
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
    return [[re.sub(r'\s+',' ',c.get_text(' ',strip=True)) for c in r.find_all(['td','th'],recursive=False)] for r in table.select('tr')]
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

if 'Hudson Valley' in docs['/compare/'].select_one('#comparison').get_text(): errors.append('Excluded destination in comparison')
if 'Hudson' in docs['/budget-chart/'].select_one('#chart').get_text(): errors.append('Excluded destination in chart')
if '/destinations/hudson/' in docs: errors.append('Excluded destination has active page')
for row in docs['/compare/'].select('tbody tr'):
    link=row.find('td').find('a')
    if not link or not link['href'].startswith('/destinations/'):
        errors.append(f'Comparison location does not link to its destination: {row.get_text()}')
for path in ['/venues/','/venues/milan/','/destinations/hamptons/','/destinations/socal/']:
    for table in docs[path].select('table'):
        th=table.find('th')
        if not th or not th.get_text(strip=True).startswith('Venue'): continue
        for row in table.select('tbody tr'):
            first=row.find('td')
            if first and not first.find('a'): errors.append(f'Unlinked venue {first.get_text()} on {path}')

source_links={a['href'] for a in source.select('#sources a[href]')}
library_links={a['href'] for a in docs['/sources/'].select('#sources a[href]')}
if source_links!=library_links: errors.append('Original source library changed')
assert not errors, '\n'.join(errors)
print(f'PASS: {len(docs)} pages, {links} internal links/assets, {original_count} original tables, and {len(source_links)} audit source URLs.')
