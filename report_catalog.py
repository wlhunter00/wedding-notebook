"""Import cited report excerpts, never infer a capacity or extrapolate a price."""
from pathlib import Path
from difflib import SequenceMatcher
import json
import re
import unicodedata
from bs4 import BeautifulSoup
import mistune

markdown = mistune.create_markdown(escape=False, plugins=['table', 'strikethrough', 'url'])

def clean(value):
    return re.sub(r'\s+', ' ', value).strip()

def identity(value):
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '', value)

def venue_id(name):
    # Keep the historical URL and one identity after the Tre Posti rebrand.
    if 'brindare' in name.casefold():
        return 'tre-posti'
    name = name.split(' | ')[0].split('(')[0].strip()
    name = re.sub(r'\s+[—–]\s+Luxury.*$', '', name)
    key = identity(name)
    for needle, canonical in [('pontewinery','ponte'), ('palmhouse','palm-house'),
          ('tavernonthegreen','tavern-on-the-green'), ('thefoundry','the-foundry'),
          ('japanesefriendshipgarden','japanese-friendship-garden'), ('theprado','the-prado'),
          ('bedellcellars','bedell-cellars'), ('villaaurelia','villa-aurelia'),
          ('hotelcipriani','hotel-cipriani'), ('belmondhotelcipriani','hotel-cipriani'),
          ('sandiegobotanicgarden','san-diego-botanic-garden'),
          ('theinnatranchosantafe','the-inn-at-rancho-santa-fe'),
          ('fairmontgranddelmar','fairmont-grand-del-mar'),
          ('ranchobernardoinn','rancho-bernardo-inn')]:
        if key.startswith(needle) or (needle == 'palmhouse' and needle in key): return canonical
    plain = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', plain).strip('-')

def matching(a, b):
    if venue_id(re.sub(r'^#?\d+[.)]?\s*', '', a)) == venue_id(re.sub(r'^#?\d+[.)]?\s*', '', b)): return True
    a,b = [re.sub(r'^#?\d+[.)]?\s*', '', str(x)).split('(')[0].split(' — ')[0].split(' · ')[0].strip() for x in (a,b)]
    if venue_id(a) == venue_id(b): return True
    a, b = identity(a), identity(b)
    return bool(a and b and (a in b or b in a or SequenceMatcher(None, a, b).ratio() > .84))

def fit_status(text):
    """Decode only the reports' explicit matrix labels; keep qualifications verbatim."""
    text = text.strip()
    if text.startswith(('No','N /','—','✗','❌')) or text == 'N': return 'no'
    if text.startswith(('Yes','Fits','W','Y')) and not re.search(r'tight|limit|check|flip|conditional|confirm| / [NPC]',text,re.I):
        return 'supported'
    if text.startswith(('D / D','D / Y','✅')) and not re.search(r'\*|check|limit|confirm',text,re.I): return 'supported'
    return 'conditional'

def amounts(text, bare=False):
    if re.search(r'N/A|not feasible|^—', text, re.I): return []
    if '€' in text:
        if '$' not in text: return []
        text = text[text.index('$'):]
    if '$' not in text and not bare: return []
    values = re.findall(r'\$?([\d,]+(?:\.\d+)?)\s*(k)?', text.split('(')[0],re.I)
    if not values: return []
    use_k = bare or 'k' in text.lower()
    nums = [float(n.replace(',',''))*(1000 if k or use_k and float(n.replace(',',''))<1000 else 1) for n,k in values]
    return [int(n) for n in nums if n >= 1000]

def row_text(table, row):
    headers = [clean(c.get_text(' ', strip=True)) for c in table.select('thead th')]
    cells = row.find_all('td', recursive=False)
    return ' · '.join(f'{headers[i] if i < len(headers) else i}: {clean(c.get_text(" ", strip=True))}' for i,c in enumerate(cells))

def cell_name(cell):
    return cell.get_text(' ',strip=True).split(' — ')[0].split(' · ')[0]

def load_reports(root, data):
    """Excerpts remain report-attributed. Reviewed structured overrides live in JSON."""
    by_id = {v['id']: v for v in data['venues']}
    reports = json.loads((Path(root)/'content/curated-reports.json').read_text())
    for report in reports:
        source = (Path(root)/'content'/report['filename']).read_text()
        source = re.sub(r'^---\n.*?\n---\n', '', source, flags=re.S)
        doc = BeautifulSoup(markdown(source.replace('\\$', '$')), 'html.parser')
        tables = doc.select('table')
        entries = []
        if report.get('table_profiles'):
            table = tables[report.get('names_table', 0)]
            for row in table.select('tbody tr'):
                cell = row.find_all('td', recursive=False)[report.get('name_col', 0)]
                name = re.sub(r'^#?\d+[.)]?\s*', '', clean(cell.get_text(' ', strip=True))).split(' · ')[0]
                heading = next((h for h in doc.select('h2,h3') if matching(name,re.sub(r'^#?\d+[.)]?\s*','',h.get_text(' ',strip=True)))),None)
                entries.append((name, heading, cell))
        else:
            for heading in doc.select(report.get('profile_level', 'h3')):
                title = clean(heading.get_text(' ', strip=True))
                if not (re.match(r'^#?\d+[.)]?\s', title) or title in report.get('profile_names', []) or title.startswith('Benchmark:')):
                    continue
                if re.search(r'inputs|cost basis|estimates|guest count|modeling|scorecard', title, re.I):
                    continue
                name = re.sub(r'^(?:Benchmark:\s*|#?\d+[.)]?\s*)', '', title).split(' | ')[0]
                # These are locality suffixes, not different rooms at the venue.
                name = re.sub(r'\s+[—–]\s+(?:St\. Helena|south Napa|Sonoma Carneros|Impruneta|Oltrarno, Florence|Grassina.*|Signa|Marignolle.*|Carmignano.*|Montefiesole.*|northern Greve.*|Giardino.*|Santa Rita Hills|Gaviota coast|Santa Ynez.*|Carpinteria coast|Santa Barbara Riviera|Los Olivos|Sagaponack.*|Peconic.*|Southold.*|Old Westbury.*|Hampton Bays.*|Riverhead.*|Cutchogue.*|Andover.*|Stonington.*|West Orange.*|Allentown.*|Whitehouse Station.*|Middletown.*|Morris.*|Peapack.*|Huntington.*)$', '', name)
                entries.append((name, heading, None))
        for extra in report.get('extra_profiles', []):
            heading = next(h for h in doc.select('h2,h3') if h.get_text().startswith(extra['heading']))
            entries.append((extra['name'],heading,None))
        for name, heading, cell in entries:
            chunks, urls, named_urls = [], [], []
            if heading:
                urls += [a['href'] for a in heading.select('a[href]') if a['href'].startswith(('https://','http://'))]
                for node in heading.next_siblings:
                    if getattr(node,'name',None) in ['h1','h2','h3']:
                        break
                    if getattr(node,'name',None):
                        text = clean(node.get_text(' ', strip=True))
                        if text: chunks.append(text)
                        urls += [a['href'] for a in node.select('a[href]') if a['href'].startswith(('https://','http://'))]
            for table in tables:
                for row in table.select('tbody tr'):
                    cells = row.find_all('td', recursive=False)
                    if not cells: continue
                    candidates = [cell_name(c) for c in cells[:2]]
                    if any(matching(name, candidate) for candidate in candidates if len(candidate) < 180):
                        chunks.append(row_text(table,row))
                        urls += [a['href'] for a in row.select('a[href]') if a['href'].startswith(('https://','http://'))]
                        for candidate in cells[:2]:
                            if matching(name,cell_name(candidate)):
                                named_urls += [a['href'] for a in candidate.select('a[href]') if a['href'].startswith(('https://','http://'))]
            if cell:
                urls = [a['href'] for a in cell.select('a[href]') if a['href'].startswith(('https://','http://'))] + urls
            urls = list(dict.fromkeys(named_urls + urls))
            report_url = report['url']
            def excerpt(pattern, fallback=None):
                text = next((t for t in chunks if re.search(pattern,t,re.I)), fallback)
                return {'text': text or 'Not separately verified in this comparison. See the full location report.', 'sources':[report_url]}
            key = venue_id(name)
            selection = 'shortlisted'
            target = report.get('destination', report['id'])
            for needle, destination in report.get('destination_by_venue', {}).items():
                if needle.casefold() in name.casefold(): target = destination
            style = 'conditional'
            design = excerpt(r'Design.DNA|Why it fits|Why it ranks|What makes it work|DNA|character|light|garden|vineyard')
            design['status'] = style
            value = {'id':key, 'name':name, 'destination':target, 'selection':selection,
                'preference':'Regional research shortlist; not a booking or a personal front-runner.',
                'official_url':urls[0] if urls else None, 'research_url':report_url,
                'design':design,
                'fit':{'default':{'status':'unknown','text':'See the report-attributed layout evidence below. A maximum is not a verified dinner-and-dancing plan.', 'sources':[report_url]}},
                'costs':{}, 'cost_notes':excerpt(r'Pricing|Cost|\$|€|F&B'),
                'facts':{'outdoor':excerpt(r'outdoor|garden|landscape|vineyard|courtyard|terrace'),
                    'backup':excerpt(r'backup|rain|wet:|indoors|indoor|conservatory|pavilion'),
                    'architecture':excerpt(r'architecture|historic|villa|character|glass|manor|mansion'),
                    'light':excerpt(r'daylight|natural light|light.filled|window|glass|light:'),
                    'season':excerpt(r'Weather|Season|heat|smoke|rain|winter|curfew'),
                    'travel':excerpt(r'Travel|transfer|airport|drive|shuttle'),
                    'lodging':excerpt(r'Stay|Lodging|hotel|room.block|cottage|suite'),
                    'dealbreakers':excerpt(r'Dealbreaker|Trade.off|curfew|restriction|confirm|caveat|risk')},
                'supporting_sources':urls, 'report_excerpts': [{'report':report_url,'text':t} for t in dict.fromkeys(chunks)]}
            if heading and report['id']=='manhattan':
                for node in heading.next_siblings:
                    if getattr(node,'name',None) in ['h1','h2']: break
                    if getattr(node,'name',None)=='table':
                        for row in node.select('tbody tr'):
                            c=[clean(td.get_text(' ',strip=True)) for td in row.select('td')]
                            if len(c)>1 and c[0] in ['100','150','200','250']:
                                value['fit'][c[0]]={'status':'no' if c[1].startswith('No') else 'supported' if c[1]=='Yes / Yes / Yes' else 'conditional','text':' · '.join(c[1:]),'sources':[report_url]}
            # Capacity matrices are evidence for a particular plan, never headline maxima.
            if 'fit_table' in report:
                ft = tables[report['fit_table']]
                headers = [c.get_text(' ',strip=True) for c in ft.select('thead th')]
                for row in ft.select('tbody tr'):
                    cells = row.find_all('td',recursive=False)
                    label = cells[report.get('fit_name_col',0)].get_text(' ',strip=True)
                    if not matching(name,label): continue
                    for guest in ['100','150','200','250']:
                        index = next((i for i,h in enumerate(headers) if h == guest or h.lower() == guest+' guests'),None)
                        if index is not None:
                            raw = cells[index].get_text(' ',strip=True)
                            value['fit'][guest] = {'status':fit_status(raw),'text':f'Regional layout screen at {guest}: {raw}. Check the full report for the exact indoor/outdoor configuration.', 'sources':[report_url]}
                        elif report['id'] in ['milan','venice']:
                            col=2 if report['id']=='milan' else 1
                            parts=clean(cells[col].get_text(' ',strip=True)).split(' / ')
                            n=['100','150','200','250'].index(guest)
                            if len(parts)>n:
                                raw=parts[n]
                                value['fit'][guest]={'status':'no' if raw.startswith('No') else 'unknown' if raw.startswith('Unproven') else 'conditional','text':clean(cells[col].get_text(' ',strip=True)), 'sources':[report_url]}
            if 'cost_table' in report:
                ct = tables[report['cost_table']]
                headers = [c.get_text(' ',strip=True) for c in ct.select('thead th')]
                for row in ct.select('tbody tr'):
                    cells = row.find_all('td',recursive=False)
                    if not any(matching(name,c.get_text(' ',strip=True)) for c in cells[:2] if len(c.get_text())<180): continue
                    packed = clean(cells[report['packed_cost_column']].get_text(' ',strip=True)).split(' / ') if 'packed_cost_column' in report else []
                    for gi, guest in enumerate(report.get('packed_cost_guests',['100','150','200','250'])):
                        index = report.get('cost_columns',{}).get(guest)
                        if index is None:
                            index = next((i for i,h in enumerate(headers) if h == guest or h.lower() == guest+' guests'),None)
                        if index is None and not packed: continue
                        raw = packed[gi] if packed and gi < len(packed) else cells[index].get_text(' ',strip=True) if index is not None else ''
                        nums = amounts(raw, report.get('bare_cost_thousands',False) or report['id']=='santa-barbara')
                        if not nums: continue
                        value.setdefault('reported_costs',{})[guest] = {'text':raw,'low':min(nums),'high':max(nums),'middle':nums[1] if len(nums)==3 else (min(nums)+max(nums))/2,'kind':report.get('cost_kind','partial'),'report_id':report['id'],'sources':[report_url], 'note':'Report estimate, not a quote. Consult the report’s modeling inputs, tax/fee allowances and layout conditions.'}
                        if report.get('cost_kind') == 'full' and key not in report.get('not_comparable_ids',[]):
                            value['costs'][guest] = {'low':min(nums),'high':max(nums),'middle':nums[1] if len(nums)==3 else None,'currency':'USD','scope':'wedding-day','comparable':True,'sources':[report_url], 'note':'One-day report model; public price anchors plus vendor, fee/tax, rental and local-transport allowances. Not a dated quote. Layout and rain-plan conditions apply; see the full inputs.'}
            # Explicitly reviewed fit/price/style overrides are never guessed from maxima.
            override = report.get('overrides', {}).get(key,{})
            for field, entry in override.items():
                if field in ['facts','fit','costs','design']:
                    value[field].update(entry)
                else: value[field] = entry
            if key in by_id:
                existing = by_id[key]
                existing.setdefault('additional_reports',[]).append(report_url)
                existing.setdefault('supporting_sources',[]).extend(urls)
                existing.setdefault('report_excerpts',[]).extend(value['report_excerpts'])
                # Existing preferences survive; added evidence does not silently overwrite disagreements.
                if key not in report.get('replace_existing', []):
                    for guest, fit in value['fit'].items():
                        if guest != 'default' and existing['fit'].get(guest,existing['fit'].get('default',{})).get('status') == 'unknown':
                            existing['fit'][guest] = fit
                    existing['costs'].update(value['costs'])
                    existing.setdefault('reported_costs',{}).update(value.get('reported_costs',{}))
                    continue
                value['selection'] = existing['selection']
                value['preference'] = existing['preference']
                value['design'] = existing['design'] if existing['design']['status'] == 'reference' else value['design']
                value['additional_reports'] = list(dict.fromkeys(existing['additional_reports']+[existing['research_url']]))
                value['report_excerpts'] = existing['report_excerpts']
                value['supporting_sources'] = list(dict.fromkeys(existing['supporting_sources']))
                value['costs'] = existing['costs'] | value['costs']
                data['venues'][data['venues'].index(existing)] = value
            else:
                data['venues'].append(value)
            by_id[key] = value
    return data
