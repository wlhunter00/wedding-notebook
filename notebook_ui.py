"""Presentation only: compact browsing over the existing evidence-rich renderer.

The comparison table remains the source for filtering, ranking and headcounts.
No prices, source text or venue models are calculated or edited here.
"""
from html import escape

from bs4 import BeautifulSoup


def fragment(html):
    return BeautifulSoup(html, 'html.parser')


def compact_values(row):
    cost = row.select_one('.cost-range, .cost-weekend, .cost-reported, .cost-unavailable')
    fit = row.select_one('.guest-fit .fit-state')
    return {
        'cost': cost.get_text(' ', strip=True) if cost else 'Price not yet quantified',
        'scope': 'Beyond supported capacity' if row.select_one('.cost-unavailable') else 'Peak Saturday · separate scope' if row.select_one('.cost-reported') else 'Weekend-only · not day-comparable' if row.select_one('.cost-weekend') else ('Provisional · scope gaps' if row.select_one('.cost-gap') else 'Common-scope model') if cost else 'Known inputs in details',
        'fit': fit.get_text(' ', strip=True),
        'fit_class': ' '.join(fit.get('class', [])),
    }


def comparison(html):
    doc = fragment(html)
    section = doc.select_one('.venue-comparison')
    if section is None:
        return html

    form = section.form
    # Keep the existing named inputs and their defaults so the data controller
    # continues to own all filtering, ranking, pagination and sorting.
    labels = {label.find(['input', 'select']).get('name'): label for label in form.find_all('label', recursive=False)}
    primary = doc.new_tag('div', attrs={'class': 'browse-controls'})
    for name in ['query', 'guests', 'destination']:
        primary.append(labels[name].extract())
    drawer = fragment('<details class="filter-drawer"><summary>More filters<span class="filter-count"></span></summary><div class="filter-options"></div></details>').details
    options = drawer.select_one('.filter-options')
    for name in ['style', 'order', 'fitOnly', 'pricedOnly']:
        options.append(labels[name].extract())
    options.append(form.select_one('.reset-shortlist').extract())
    form.append(primary)
    form.append(drawer)

    scroll = section.select_one('.shortlist-scroll')
    caption = section.select_one('p.caption')
    expanded = fragment('<details class="expanded-comparison"><summary><span class="compact-mode-label">Full comparison <span aria-hidden="true">↗</span></span><span class="expanded-mode-label">← Back to compact view</span></summary></details>').details
    scroll.insert_before(expanded)
    if caption:
        expanded.append(caption.extract())
    expanded.append(scroll.extract())

    browser = fragment('<div class="venue-browser"><div class="venue-list-head" aria-hidden="true"><span>Venue & location</span><span>Estimate · check scope</span><span>Dinner & dancing</span><span></span></div><div class="venue-entries"></div><p class="browse-hint">Open a venue for the full estimate, weather plan and sources.</p></div>').div
    for row in scroll.select('tbody > tr'):
        venue_id = row['data-venue']
        value = compact_values(row)
        name = row['data-name']
        location = row.select_one('.venue-location').get_text(' ', strip=True)
        favorite = '<span class="entry-favorite">Your front-runner</span>' if row['data-favorite'] == 'true' else ''
        item = fragment(f'''<a class="venue-entry" href="/shortlist/venues/{escape(venue_id, quote=True)}/" data-summary-venue="{escape(venue_id, quote=True)}">
          <div class="entry-identity"><span class="entry-name">{escape(name)}</span><span class="entry-location">{escape(location)}</span>{favorite}</div>
          <div class="entry-estimate"><strong class="entry-price">{escape(value['cost'])}</strong><span class="entry-scope">{escape(value['scope'])}</span><small class="entry-rank"></small></div>
          <div class="entry-fit"><span class="{escape(value['fit_class'], quote=True)}">{escape(value['fit'])}</span></div>
          <span class="entry-arrow" aria-hidden="true">→</span>
        </a>''').a
        if row.has_attr('hidden'):
            item['hidden'] = ''
        browser.select_one('.venue-entries').append(item)
    expanded.insert_after(browser)
    return str(doc)


def venue_details(html):
    """Keep every original cell and fact, with headcount and topic disclosures."""
    doc = fragment(html)
    scroll = doc.select_one('.scroll')
    if scroll and scroll.table:
        # A venue opens on its estimates, not a screenful of repeated context.
        # Keep the original official/location/research links immediately visible.
        first_link = doc.find('a')
        actions = first_link.find_parent('p') if first_link else None
        prefix = list(scroll.previous_siblings)
        context = doc.new_tag('details', attrs={'class': 'venue-context'})
        summary = doc.new_tag('summary')
        summary.string = 'Venue brief & comparison scope'
        context.append(summary)
        for node in reversed(prefix):
            if node is not actions:
                context.append(node.extract())
        if actions:
            actions['class'] = actions.get('class', []) + ['venue-actions']
        scroll.insert_before(context)
        stack = doc.new_tag('div', attrs={'class': 'scenario-stack', 'aria-label': 'Estimates by guest count'})
        for row in scroll.select('tbody > tr'):
            guests, fit, cost = row.find_all('td', recursive=False)
            count = guests.get_text(strip=True)
            cost_range = cost.select_one('.cost-range, .cost-weekend, .cost-reported, .cost-unavailable')
            summary_cost = cost_range.get_text(' ', strip=True) if cost_range else 'Price gap'
            fit_state = fit.select_one('.fit-state')
            card = fragment(f'<details class="scenario-card" name="guest-scenarios"><summary><span class="scenario-count">{count} guests</span><span class="scenario-fit">{escape(fit_state.get_text(" ", strip=True))}</span><span class="scenario-price">{escape(summary_cost)}</span></summary><div class="scenario-evidence"><section><h3>Dinner & dancing</h3></section><section><h3>Wedding-day estimate</h3></section></div></details>').details
            if cost.select_one('.cost-weekend'):
                card.select('.scenario-evidence h3')[1].string = 'Wedding-weekend estimate · separate scope'
            if cost.select_one('.cost-reported, .cost-unavailable'):
                card.select('.scenario-evidence h3')[1].string = 'Peak-Saturday estimate · separate scope'
            if count == '150':
                card['open'] = ''
            for target, cell in zip(card.select('.scenario-evidence > section'), [fit, cost]):
                for child in list(cell.contents):
                    target.append(child.extract())
            stack.append(card)
        scroll.replace_with(stack)
    for section in doc.select('.venue-fact'):
        heading = section.find('h2')
        disclosure = doc.new_tag('details', attrs={'class': 'venue-fact topic-disclosure'})
        summary = doc.new_tag('summary')
        # Keep the heading (and the generated anchor added later) for the TOC.
        summary.append(heading.extract())
        disclosure.append(summary)
        content = doc.new_tag('div', attrs={'class': 'topic-content'})
        for child in list(section.contents):
            content.append(child.extract())
        disclosure.append(content)
        section.replace_with(disclosure)
    return str(doc)


def polish_page(doc, path):
    """Fold secondary homepage prose without replacing the app owner's copy."""
    # Model-generated research tables need the same contained scrolling as
    # imported tables. Keep every cell and source link unchanged.
    for table in doc.select('table'):
        if table.find_parent(id='sheet-scroll'):
            continue  # The editor already owns both scroll axes and sticky headings.
        if table.find_parent(class_='scroll') is None:
            table.wrap(doc.new_tag('div', attrs={
                'class': 'scroll', 'tabindex': '0',
                'aria-label': 'Table, scroll horizontally',
            }))
    comparison_section = doc.select_one('.venue-comparison')
    # The Catskills research order and source grid are the region's primary
    # content, not secondary notes to hide behind the interactive comparison.
    if comparison_section and path not in ('/', '/shortlist/destinations/catskills/'):
        prefix = list(comparison_section.previous_siblings)
        if any(getattr(node, 'name', None) for node in prefix):
            context = doc.new_tag('details', attrs={'class': 'comparison-context'})
            summary = doc.new_tag('summary')
            summary.string = 'Scope & research notes'
            context.append(summary)
            for node in reversed(prefix):
                context.append(node.extract())
            comparison_section.insert_before(context)
    if path != '/':
        return
    for article in doc.select('.reference-strip article'):
        note = article.find('p', recursive=False)
        if note:
            disclosure = doc.new_tag('details', attrs={'class': 'reference-note'})
            summary = doc.new_tag('summary')
            summary.string = 'Why this venue'
            disclosure.append(summary)
            note.replace_with(disclosure)
            disclosure.append(note)
