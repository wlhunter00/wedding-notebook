"""Venue-first pages. Research enters through content/shortlist.json, not averages."""
from html import escape
import json
from report_catalog import load_reports
from catskills import install as install_catskills
from cost_models import normalize, money
from pathlib import Path
from urllib.parse import urlsplit
from notebook_ui import comparison as compact_comparison, venue_details as compact_details

GUESTS = (100, 150, 200, 250)
FIELDS = {'outdoor': 'Outdoor setting', 'backup': 'Scenic indoor backup',
          'architecture': 'Architecture with character', 'light': 'Abundant natural light',
          'season': 'Season & weather', 'travel': 'Travel', 'lodging': 'Lodging',
          'dealbreakers': 'Dealbreakers & open questions'}
FIT = {'supported': 'Capacity supported', 'conditional': 'Conditional fit',
       'no': 'Does not fit', 'unknown': 'Fit not verified'}
SELECTION = {'front-runner': 'Your front-runner', 'style-reference': 'Style reference',
             'research-lead': 'Research lead', 'shortlisted': 'Shortlisted', 'ruled-out': 'Ruled out'}
DESIGN = {'reference': 'Your style reference', 'aligned': 'Matches the shared brief',
          'conditional': 'Style match with conditions', 'unreviewed': 'Style review pending',
          'not-aligned': 'Does not match the brief', 'on-hold':'On hold — verify dealbreaker'}
SCOPE = ('One staffed wedding day: venue and ceremony, catering and hosted bar, staff, standard rentals, '
         'photography, florals, music, planning, attire/beauty, local host-paid transport, tax and mandatory fees. Guest travel, lodging, '
         'rings, honeymoon and extra hosted days are separate. No regional average stands in for a venue estimate.')


def href(url):
    """Allow only ordinary source URLs and root-relative notebook links."""
    parsed = urlsplit(url)
    if not ((parsed.scheme in ['http', 'https'] and parsed.netloc) or (url.startswith('/') and not url.startswith('//'))):
        raise ValueError(f'Invalid shortlist source URL: {url}')
    return escape(url, quote=True)


def evidence(urls):
    return ' '.join(f'<a class="evidence" href="{href(url)}" aria-label="Open supporting source {i}">source {i} ↗</a>' for i, url in enumerate(urls, 1))


def fact(value):
    value = value or {'text': 'Not yet researched.', 'sources': []}
    return f'<p>{escape(value["text"])}</p><small class="field-evidence">{evidence(value.get("sources", [])) or "Not verified yet"}</small>'


def capacity(venue, guests):
    return venue['fit'].get(str(guests), venue['fit'].get('default', {'status': 'unknown', 'text': 'Not yet verified.', 'sources': []}))


def comparable(cost):
    return bool(cost and cost.get('comparable') and cost.get('scope') == 'wedding-day' and cost.get('currency') == 'USD')


def fit_html(venue, guests):
    value = capacity(venue, guests)
    return f'<strong class="fit-state fit-{value["status"]}">{FIT[value["status"]]}</strong>' + fact(value)


def cost_html(venue, guests):
    if venue.get('cost_scope') == 'peak-saturday':
        raw = venue['costs'].get(str(guests))
        if not raw:
            return '<strong class="cost-unavailable">—</strong><p>Beyond supported planning capacity, not free or a missing price.</p>'
        return ('<strong class="cost-reported">' + money(raw['low'], raw['high']) + '</strong>'
                + '<small>USD · peak-Saturday model · separate access/lodging terms</small>'
                + '<p>Middle: ' + money(raw['middle'], raw['middle']) + ' · planning estimate, not a quote.</p>'
                + fact({'text': raw['note'], 'sources': raw['sources']})
                + f'<a href="/shortlist/venues/{venue["id"]}/#cost-notes">Peak-Saturday inputs & lodging liabilities →</a>')
    if venue.get('cost_scope') == 'wedding-weekend':
        raw = venue['costs'].get(str(guests))
        if raw:
            return ('<strong class="cost-weekend">' + money(raw['low'], raw['high']) + '</strong>'
                    + '<small>USD · wedding-weekend model, not day-comparable</small>'
                    + '<p>Middle: ' + money(raw['middle'], raw['middle']) + ' · planning estimate, not a quote.</p>'
                    + fact({'text': raw['note'], 'sources': raw['sources']})
                    + f'<a href="/shortlist/venues/{venue["id"]}/#cost-notes">Weekend inputs, cabin liability & gaps →</a>')
    value = venue.get('comparison_costs',{}).get(str(guests))
    if not value:
        return '<strong class="cost-unknown">Price gap · still in comparison</strong><p>No venue-specific estimate at this headcount. Unpriced rows stay after numerical estimates, not at $0.</p>' + f'<a href="/shortlist/venues/{venue["id"]}/#cost-notes">Known inputs & missing items →</a>'
    html = '<strong class="cost-range">' + money(value['low'],value['high']) + '</strong><small>Adjusted USD · ' + ('provisional, gaps below' if value['gaps'] else 'common-scope model') + '</small>'
    html += '<p class="original-cost"><b>Original:</b> ' + escape(value['original']) + '</p><p><b>Rank basis:</b> ' + money(value['middle'],value['middle']) + ' · ' + escape(value['rank_note']) + '</p>'
    html += '<details class="cost-assumptions"><summary>Allowances & original evidence</summary>' + ''.join('<p>'+escape(note)+'</p>' for note in value['adjustments']) + evidence(value['sources']) + '</details>'
    html += ''.join('<p class="cost-gap"><b>Gap:</b> '+escape(gap)+'</p>' for gap in value['gaps'])
    return html


def load(root):
    data = load_reports(root, json.loads((Path(root) / 'content/shortlist.json').read_text()))
    install_catskills(Path(root), data)
    data['cost_inputs'] = json.loads((Path(root)/'content/cost-inputs.json').read_text())['venues']
    for venue in data['venues']:
        for key, value in data.get('venue_overrides', {}).get(venue['id'], {}).items():
            if key=='name' and venue['name']!=value:
                venue.setdefault('aliases',[]).append(venue['name'])
            if key in ['facts','fit','costs','design']:
                venue[key].update(value)
            else: venue[key] = value
    assert data['schema_version'] == 1
    seen = set()
    for venue in data['venues']:
        assert venue['id'] not in seen and venue['id'].replace('-', '').isalnum()
        seen.add(venue['id'])
        assert venue['selection'] in SELECTION
        assert venue['design']['status'] in DESIGN
        assert venue['design']['sources'] or venue['design']['status'] == 'unreviewed'
        assert venue['destination'] not in data['excluded_destinations'], f'Excluded destination in active venues: {venue["name"]}'
        if venue.get('official_url'):
            href(venue['official_url'])
        href(venue['research_url'])
        for key in FIELDS:
            value = venue['facts'].get(key, {'text': 'Not yet researched.', 'sources': []})
            assert value['text']
            for url in value.get('sources', []): href(url)
        for value in venue['fit'].values():
            assert value['status'] in FIT
            assert value['status'] == 'unknown' or value.get('sources'), f'Unsourced capacity: {venue["name"]}'
            for url in value.get('sources', []): href(url)
        for guests, value in venue['costs'].items():
            assert int(guests) in GUESTS and 0 < value['low'] <= value['high']
            assert value['sources'] and value['note']
            assert not value.get('comparable') or comparable(value), f'Incomplete cost marked comparable: {venue["name"]}'
            for url in value['sources']: href(url)
    return normalize(data)


def venue_name(venue):
    url = venue.get('official_url') or f'/shortlist/venues/{venue["id"]}/'
    return f'<a href="{href(url)}">{escape(venue["name"])}</a>'


def table(venues, destinations, selected=''):
    if not venues:
        return '<aside class="notice"><strong>Curated venue research is still arriving.</strong><p>No venue has been added here yet. The original destination research remains available below; its regional averages are not being presented as shortlisted venue prices.</p></aside>'
    options = '<option value="">All locations</option>' + ''.join(f'<option value="{escape(key)}"' + (' selected' if key == selected else '') + f'>{escape(value["title"])}</option>' for key, value in destinations.items() if any(v['destination'] == key for v in venues))
    html = '<section class="venue-comparison" aria-label="Curated venue comparison"><form class="shortlist-controls"><label>Attending guests<select name="guests">' + ''.join(f'<option value="{g}"' + (' selected' if g == 150 else '') + f'>{g} guests</option>' for g in GUESTS) + '</select></label>'
    html += '<label>Location<select name="destination">' + options + '</select></label><label>Find a venue<input name="query" type="search" placeholder="Name, setting, or place"></label><label>Order by<select name="order"><option value="price">Lowest modeled middle</option><option value="references">Front-runners first</option><option value="name">Venue name</option></select></label><label class="check-control"><input type="checkbox" name="fitOnly">Hide known non-fits</label><label class="check-control"><input type="checkbox" name="pricedOnly">Only models with no scope gaps</label><button type="reset" class="reset-shortlist">Reset</button></form><p class="shortlist-status" role="status"></p><p class="caption">Prices sort by modeled middle, or range midpoint when no middle is supplied—not by a low starting fee. Gaps stay visible and provisionally ranked. Unpriced entries follow numerical estimates. Click headers to sort; drag column edges to resize.</p><div class="scroll shortlist-scroll" tabindex="0" aria-label="Venue comparison, scroll horizontally"><table class="shortlist-table"><thead><tr>'
    html = html.replace('<label>Location', '<label>Style match<select name="style"><option value="target">Your references + matches</option><option value="all">All researched leads</option><option value="references">Your references only</option></select></label><label>Location', 1)
    if selected == 'catskills':
        regional_note = '<p class="caption">Catskills price sorting uses the supplied peak-Saturday middles, including the Gather Greene benchmark, without changing their access/lodging terms. These models are not included in cross-region day-price sorting. The sourced grid above keeps research order and conditional-capacity marks.</p>'
        html = html.replace('<div class="scroll shortlist-scroll"', regional_note + '<div class="scroll shortlist-scroll"', 1)
    cost_heading = 'Peak-Saturday estimate' if selected == 'catskills' else 'Wedding-day cost / separate-scope estimates'
    for label in ['Venue / location', 'Guest-count fit', cost_heading, 'Outdoor setting', 'Scenic indoor backup', 'Season / weather', 'Travel / lodging', 'Dealbreakers']:
        html += f'<th' + (' class="num"' if label == cost_heading else '') + f'>{label}</th>'
    html += '</tr></thead><tbody>'
    scenarios = {}
    for venue in venues:
        location = destinations[venue['destination']]
        scenario = {str(g): {'fit': fit_html(venue, g), 'cost': cost_html(venue, g), 'fitStatus': capacity(venue, g)['status'], 'priced': venue.get('comparison_costs',{}).get(str(g),{}).get('complete',False), 'costSort':venue.get('comparison_costs',{}).get(str(g),{}).get('middle'), 'fitSort':FIT[capacity(venue,g)['status']]} for g in GUESTS}
        scenarios[venue['id']] = scenario
        if selected == 'catskills':
            for g in GUESTS:
                scenario[str(g)]['costSort'] = venue['costs'].get(str(g), {}).get('middle')
        search = ' '.join([venue['name'], location['title'], location['region']] + venue.get('aliases', []) + [value['text'] for value in venue['facts'].values()]).lower()
        hidden = ' hidden' if venue['design']['status'] in ['unreviewed', 'not-aligned','on-hold'] else ''
        html += f'<tr data-venue="{venue["id"]}" data-name="{escape(venue["name"],quote=True)}" data-favorite="{str(venue["selection"]=="front-runner").lower()}" data-design="{venue["design"]["status"]}" data-destination="{escape(venue["destination"])}" data-search="{escape(search, quote=True)}"{hidden}><td><small class="price-rank"></small><strong>{venue_name(venue)}</strong><span class="selection-label">{SELECTION[venue["selection"]]}</span><span class="design-label">{DESIGN[venue["design"]["status"]]}</span><a class="venue-location" href="/shortlist/destinations/{venue["destination"]}/">{escape(location["title"])}</a><a class="venue-details" href="/shortlist/venues/{venue["id"]}/">Full comparison & sources →</a></td>'
        html += f'<td class="guest-fit">{scenario["150"]["fit"]}</td><td class="wedding-cost">{scenario["150"]["cost"]}</td>'
        for key in ['outdoor', 'backup', 'season']:
            html += '<td>' + fact(venue['facts'][key]) + '</td>'
        html += '<td><strong>Travel</strong>' + fact(venue['facts']['travel']) + '<strong>Lodging</strong>' + fact(venue['facts']['lodging']) + '</td><td>' + fact(venue['facts']['dealbreakers']) + '</td></tr>'
    payload = json.dumps(scenarios, ensure_ascii=False).replace('<', '\\u003c')
    html += '</tbody></table></div><p class="shortlist-empty" hidden>No venues match these filters. Try including unpriced venues or unknown guest-count fits.</p><button type="button" class="show-more" hidden>Show more venues</button><script type="application/json" class="shortlist-scenarios">' + payload + '</script><noscript><p>Showing 150 guests. Enable JavaScript to switch headcounts and filter; every venue’s page lists all four scenarios.</p></noscript></section>'
    return compact_comparison(html)


def details(venue, destinations):
    location = destinations[venue['destination']]
    html = f'<p class="eyebrow">{SELECTION[venue["selection"]]}</p><p class="lead">{escape(venue["preference"])}</p><p>{venue_name(venue)} · <a href="/shortlist/destinations/{venue["destination"]}/">{escape(location["title"])}</a> · <a href="{href(venue["research_url"])}">Original research →</a></p><aside class="notice"><strong>{DESIGN[venue["design"]["status"]]}</strong>{fact(venue["design"])}</aside><h2>Fit and cost at the same headcounts</h2><p>Capacity supported means evidence for seated dinner with dancing, not approval of the weather plan or a booking guarantee.</p><div class="scroll"><table><thead><tr><th>Guests</th><th>Dinner & dancing</th><th>Adjusted wedding-day estimate</th></tr></thead><tbody>'
    for g in GUESTS:
        html += f'<tr><td>{g}</td><td>{fit_html(venue,g)}</td><td>{cost_html(venue,g)}</td></tr>'
    html += '</tbody></table></div><section id="cost-notes"><h2>Cost notes, not substitute totals</h2>' + fact(venue['cost_notes'])
    for g in GUESTS:
        value = venue['costs'].get(str(g))
        if value and not comparable(value):
            scope = {'wedding-weekend': 'wedding-weekend model', 'peak-saturday': 'peak-Saturday model'}.get(value.get('scope'), 'incomplete comparison scope')
            html += f'<h3>{g} guests · {scope}</h3><p>${value["low"]:,}–${value["high"]:,} USD · partial / conditional planning figure, not a comparable full-day price.</p>' + fact({'text': value['note'], 'sources': value['sources']})
    html += '</section><div class="venue-fact-grid">'
    for key, title in FIELDS.items():
        html += f'<section class="venue-fact"><h2>{title}</h2>{fact(venue["facts"].get(key))}</section>'
    urls = [venue['research_url']]
    if venue.get('official_url'): urls.append(venue['official_url'])
    for value in list(venue['facts'].values()) + list(venue['fit'].values()) + list(venue['costs'].values()) + [venue['cost_notes'], venue['design']]:
        urls.extend(value.get('sources', []))
    html += '</div>'
    if venue.get('report_excerpts'):
        html += '<h2>Report-attributed evidence</h2><p>Original wording from the regional reports. Where reports differ, confirm the exact room, date and layout rather than combining their maxima.</p>'
        for item in venue['report_excerpts']:
            html += '<details><summary>Research excerpt</summary>' + fact({'text':item['text'],'sources':[item['report']]}) + '</details>'
    urls += venue.get('supporting_sources', []) + venue.get('additional_reports', [])
    html += '<h2 id="sources">Sources & evidence</h2><ul class="venue-sources">' + ''.join(f'<li><a href="{href(url)}">{escape(url)}</a></li>' for url in dict.fromkeys(urls)) + '</ul><p><a href="/shortlist/">← Compare all shortlisted venues</a></p>'
    return compact_details(html)


def install(add, pages, root, legacy_locations):
    data = load(root)
    destinations = {key: {'title': title, 'region': region, 'legacy_url': url} for key, title, region, url in legacy_locations}
    destinations['queens'] = {'title': 'Queens / Long Island City', 'region': 'New York', 'legacy_url': '/venues/the-foundry/'}
    for key, value in data['destinations'].items():
        destinations[key] = destinations.get(key, {}) | value
    destinations = {key: value for key, value in destinations.items() if key in data['active_destinations'] and key not in data['excluded_destinations']}
    for report in json.loads((root/'content/curated-reports.json').read_text()):
        key = report['destination']
        destinations[key]['report_url'] = report['url']
        destinations[key]['status'] = 'Curated research available'
    for venue in data['venues']:
        assert venue['destination'] in destinations, f'Unknown destination for {venue["name"]}'

    original = pages['/']
    add('/research/original-overview/', 'Original notebook overview', 'Original research', str(original['body']), 'The earlier research-first starting page, retained for context.')
    # The archived overview already contains its own h1; subpages get a generated h1.
    archived = pages['/research/original-overview/']['body'].find('h1')
    archived.name = 'h2'
    original_destinations = pages['/destinations/']
    add('/research/destination-index/', 'Original destination index', 'Original research', str(original_destinations['body']), 'All original destination budgets and notes remain available.')

    brief = 'The shared DNA across Ponte Winery, Brooklyn Botanic Garden Palm House, The Glasshouse, Tavern on the Green and Villa Aurelia is the primary filter: gardens or landscape, architecture with character, abundant natural light, a strong outdoor experience, a scenic indoor weather backup, and no generic hotel-ballroom feel.'
    method = '<p class="lead">A room you would actually book, compared on the same terms.</p><h2>The style brief comes first</h2><p>' + brief + '</p><p>Active locations are in Italy and the United States only. Portugal, San Sebastián, Tokyo and Kyoto are archived, not current options. Villa Aurelia is the Rome leader and Hotel Cipriani is the Venice leader. Both are included, with their indoor-layout limits made explicit.</p><h2>One cost scope</h2><p>' + SCOPE + '</p><p>Compare 100, 150, 200 or 250 attending guests. Every researched venue stays in the price comparison. We retain its original figure beside the adjusted USD model, then add named, source-backed allowances for identified omissions. Borrowed allowances are planning proxies, not local quotes. Priced rows sort by an explicit modeled middle or range midpoint; incomplete models remain provisionally ranked with visible gaps. Unquantified rows remain after numerical models, never at $0. Attire and local transport use the same intended scope, and known inclusions are not added twice. A lower provisional subtotal is not proof a venue is cheaper. We do not scale a smaller wedding or substitute an old regional total for a venue estimate.</p><h2>Capacity is a layout, not a headline</h2><dl><dt>Capacity supported</dt><dd>A source supports seated dinner plus dancing at that headcount; still confirm the exact plan.</dd><dt>Conditional fit</dt><dd>Depends on a named layout, season, tent, split space or unresolved condition.</dd><dt>Does not fit</dt><dd>A known limit rules out the requested dinner-and-dancing scenario.</dd><dt>Fit not verified</dt><dd>No adequate evidence yet. It stays visible, not treated as a fit.</dd></dl><h2>Weather backup has its own test</h2><p>Enough seats is not enough. The backup must fit the same guests and event portions, have a clear changeover and weather trigger, and still look like a place you would choose. A tent is not silently called an indoor room.</p><h2>Evidence before scores</h2><p>No invented aesthetic score or weighted ranking. Each venue has sources, assumptions, missing fields and dealbreakers. The default style filter shows your references and assessed matches, not every old research lead. Front-runners are your preferences, not bookings.</p><h2>Keep the original research</h2><p><a href="/compare/">Original regional budget tables</a>, <a href="/research/">full research notes</a>, and the <a href="/sources/">original source library</a> stay available. They are context, not venue-specific price evidence.</p>'
    add('/shortlist/method/', 'How this comparison works', 'Curated shortlist', method, 'Same guest counts. Same scope. Unknowns stay unknown.')

    intro = '<section class="curated-intro"><p class="eyebrow">Will & Ally · The venue shortlist</p><h1>First, find the place<br>that feels like you.</h1><p class="lead">Wine country. Garden light. Somewhere scenic outside, with a rain plan you would choose on purpose.</p><p>Ponte and Palm House set the direction. The next question is which real venues deliver that feeling, at your guest count and with the whole wedding day priced.</p><p class="curated-links"><a href="/destinations/">Explore the curated locations →</a><a href="/shortlist/method/">What counts as comparable →</a></p></section>'
    references = '<div class="reference-strip front-runner-notice">'
    for venue in data['venues']:
        if venue['selection'] == 'front-runner':
            references += f'<article><small>Your core reference</small><h2>{venue_name(venue)}</h2><p>{escape(venue["preference"])}</p><a href="/shortlist/venues/{venue["id"]}/">Fit, cost gaps & weather backup →</a></article>'
    references += '</div>'
    note = '<aside class="quiet-note"><strong>Regional research, one venue-first notebook.</strong> Compare the actual venues at your guest count. Original costs, explicit adjustments, remaining gaps and wet-weather limits stay together. Catskills peak-Saturday models retain separate access/lodging terms; use their regional grid, not the cross-region day-price ranking. <a href="/research/">The earlier research is still here →</a></aside>'
    add('/', 'Your venue shortlist', 'Curated shortlist', intro + references + note + '<h2>Compare the actual venues</h2>' + table(data['venues'], destinations), 'A venue-first wedding notebook built around your style and real constraints.')
    add('/shortlist/', 'Compare shortlisted venues', 'Curated shortlist', '<p class="lead">The same guest count, the same wedding-day scope, and the compromises beside the view.</p><p><a href="/shortlist/method/">Comparison scope & evidence rules →</a></p>' + note + table(data['venues'], destinations), 'No generic market averages. No missing costs disguised as bargains.')

    destination_index = '<p class="lead">Start with a location, then judge the real venues—not a market average.</p><p>All regional reports are included. Open a location for its venue shortlist, then click a venue for layouts, cost assumptions and the full source evidence.</p><span id="new-york"></span><div class="destination-grid">'
    for key, location in destinations.items():
        venues = [v for v in data['venues'] if v['destination'] == key]
        count = len(venues)
        research_order = location.get('research_order', [])
        state = location.get('status', 'Reference notes available' if count else 'Curated research pending')
        destination_index += f'<a class="card" href="/shortlist/destinations/{key}/"><small>{escape(location["region"])}</small><h2>{escape(location["title"])}</h2><p>{count} venue' + ('' if count == 1 else 's') + f' · {escape(state)}</p></a>'
        body = '<p class="lead">' + escape(location.get('summary', 'A venue-level comparison for your style brief. No regional average is being used as a venue price.')) + '</p><p class="eyebrow">' + escape(state) + '</p>'
        if research_order:
            by_id = {v['id']: v for v in venues}
            order = '<section class="regional-research-order"><h2>' + escape(location.get('research_order_label', 'Temecula')) + ' research order</h2><ol>'
            for venue_id in research_order:
                venue = by_id[venue_id]
                conditional = ' — conditional, outdoor-only; no documented scenic indoor backup' if venue_id == 'villa-vienna' else ''
                order += f'<li><a href="/shortlist/venues/{venue_id}/">{escape(venue["name"])}</a>{conditional}</li>'
            order += '</ol><p>Research preference, not price order or a booking. The comparison below can still be sorted by cost, and your interactive ranking changes with your weights. <a href="' + href(location['research_order_source']) + '">Sourced head-to-head reasoning →</a></p></section>'
            body += order
        body += location.get('comparison_html', '')
        body += table(venues, destinations, key)
        report_url = location.get('report_url')
        if report_url:
            body += f'<p><a href="{href(report_url)}">Full curated location research & sources →</a></p>'
        body += f'<aside class="quiet-note"><a href="{href(location["legacy_url"])}">Original {escape(location["title"])} budgets & research →</a><p>Retained as background. These regional scenarios do not establish a shortlisted venue’s price.</p></aside><p><a href="/destinations/">← All curated locations</a></p>'
        add(f'/shortlist/destinations/{key}/', location['title'], 'Curated destinations', body, 'Guest fit, complete cost, setting, backup, weather, travel and dealbreakers.')
    add('/destinations/', 'Explore locations by venue', 'Curated shortlist', destination_index + '</div><p><a href="/research/destination-index/">Original destination index →</a></p>', 'Real venue choices, with the old research a click away.')
    for venue in data['venues']:
        add(f'/shortlist/venues/{venue["id"]}/', venue['name'], 'Curated venue', details(venue, destinations), destinations[venue['destination']]['title'] + ' · Evidence, unknowns and tradeoffs together.')
    style = '<section id="style-brief"><h2>Your venue style brief</h2><p>' + brief + '</p><p>Active research is Italy and the U.S. only. Villa Aurelia is the Rome leader and Hotel Cipriani is the Venice leader. No location or venue is booked.</p><p>Compare actual bookable venues at the same guest count and wedding-day cost scope, with outdoor setting, scenic indoor backup, season/weather, travel, lodging and dealbreakers visible.</p></section>'
    plan = pages['/plan/']
    add('/plan/', plan['title'], plan['group'], style + str(plan['body']), plan['description'])
    # The original research index remains the way back to every supplied report.
    return data
