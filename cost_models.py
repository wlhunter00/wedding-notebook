"""Traceable adjustments: keep originals, add only identified missing categories.

Unquantified gaps remain in the ranking, explicitly provisional; never zero-fill
them or extrapolate a smaller wedding to a different attending headcount.
"""
from report_catalog import amounts

RATE = 1.0939  # The supplied reports' November 23 ECB reference, not live FX.
FLORENCE = '/research/curated/florence/'
SOCA = '/research/southern-california/'
ADJUSTMENTS = '/research/cost-scope/'
ATTIRE_SOURCES = [ADJUSTMENTS,'https://www.zola.com/expert-advice/average-wedding-dress-cost','https://www.zola.com/expert-advice/how-much-does-a-tuxedo-rental-cost','https://www.zola.com/expert-advice/average-wedding-cost-la']


def money(low, high):
    return f'${round(low):,}–${round(high):,}' if low != high else f'${round(low):,}'


def florence_models(inputs):
    """Venue-specific hire anchors plus explicitly borrowed, fixed-scope lines."""
    out={}
    for g,site in inputs['site_eur'].items():
        n=int(g)
        food=inputs.get('food_eur',{}).get(g,[195,275,380])
        vendors={100:(27000,45000,70000),150:(27000,45000,70000),200:(30000,49000,76000),250:(34000,54000,83000)}[n]
        totals=[site[0]+n*food[0]+vendors[0],sum(site)/2+n*food[1]+vendors[1],site[1]+n*food[2]+vendors[2]]
        out[g]={'low':round(totals[0]*RATE),'middle':round(totals[1]*RATE),'high':round(totals[2]*RATE),
                'original':inputs['original'],
                'adjustments':[f'Calculation at {n}: venue-specific hire €{site[0]:,.0f}–€{site[1]:,.0f} + {n} × €{food[0]}/€{food[1]}/€{food[2]} food/bar gross-model allowance + €{vendors[0]:,}/€{vendors[1]:,}/€{vendors[2]:,} core vendors, production, attire/beauty and local shuttles. Food and vendor lines use the Florence report’s low/middle/high model, not a venue offer. Published menu anchors are shown above, not added a second time. Hire middle is its range midpoint. Converted at $1.0939/€.'],
                'gaps':[inputs['gap']], 'sources':[FLORENCE,ADJUSTMENTS]+inputs['sources'],
                'complete':False,'kind':'adjusted-partial','rank_note':'venue hire midpoint + explicit middle allowances; provisional'}
    return out


def brindare_models(inputs, venue):
    """Current official venue inputs + unchanged, sourced Napa vendor allowances."""
    out = {}
    gross = (1 + inputs['service_rate']) * (1 + inputs['tax_rate'])
    for guests in inputs['guests']:
        g = str(guests)
        bartenders = inputs['bartender_usd_per_50'] * ((guests + 49) // 50)
        totals = [round((inputs['site_usd'] + max(guests * food, inputs['food_minimum_usd']) + bartenders) * gross
                        + rentals * (1 + inputs['tax_rate']) + vendors + transport)
                  for food, rentals, vendors, transport in zip(inputs['food_per_guest_usd'], inputs['rental_top_up_usd'], inputs['vendors_usd'], inputs['transport_usd'])]
        old = venue['reported_costs'][g]
        out[g] = {
            'low': totals[0], 'middle': totals[1], 'high': totals[2],
            'original': f'{old["text"]} · historical Tre Posti wedding-day model; retained, not a current quote',
            'adjustments': [
                f'Current official-packet scenario: {inputs["scenario"]}; no season/date is selected. Replace the old $5k/$10k/$15k gross site allowances with $13,500 plus 22% service and the packet’s 8.25% tax. Use max({guests} × $145/$200/$260 food/bar allowance, $22,500 published F&B floor), not floor plus menu spend. The old food/bar/staff line remains a model, not a quoted package.',
                f'Itemize the packet’s required $300-per-50 bartender fee: ${bartenders:,} before 22% service and 8.25% tax. Conservatively added; reconcile any bar staffing already inside the retained blended allowance rather than paying twice.',
                'Retain Napa report allowances: $0/$4,000/$12,000 rental additions (plus 8.25% tax); $20,000/$32,000/$55,000 other vendors/day-of extras including photography, flowers, music, planning and attire/beauty; $2,000/$4,000/$7,000 local transport. Recomputed from the original inputs, not an arithmetic delta on rounded historic totals. All three model levels use the same peak-Saturday venue terms.'
            ],
            'gaps': [
                'Undated packet, not a binding wedding-date proposal. Confirm current fees/tax and their bases, selected menus/hosted-bar consumption, whether the F&B floor excludes labor and which inventory is included. Mandatory fees are modeled, not certified.',
                'Approved-list planner and professional month-of coordinator are required. Existing planning/vendor allowance is retained; confirm scope and price. Packet inventory language says both 150 and 180; reconcile it. Heaters, moves, upgrades and payment fees depend on selections and remain unpriced, not assumed free.',
                '150 is the Harvest Room dinner-and-dance limit; winter caps at 125. Obtain the full wet-weather layout. No same-brief cost is invented for 200/250, where a tent or relocation is required. Reconcile possible bartender overlap with the historical blended staff allowance.'
            ],
            'sources': list(inputs['sources']), 'complete': False,
            'kind': 'official-fees-plus-model',
            'rank_note': 'official peak-Saturday site/F&B floor + retained Napa vendor allowances · provisional'
        }
    return out


def villa_vienna_models(inputs):
    """Preserve the report's rounded point estimates, not fabricated ranges."""
    out = {}
    for guests in inputs['guests']:
        total = inputs['site_usd'] + (
            guests * inputs['food_bar_per_guest_usd'] * (1 + inputs['service_rate'])
            + inputs['rental_top_up_usd']
        ) * (1 + inputs['tax_rate']) + inputs['vendors_usd'] + inputs['transport_usd']
        middle = round(total / 1000) * 1000
        out[str(guests)] = {
            'low': middle, 'middle': middle, 'high': middle,
            'original': f'~${middle:,} reported wedding-day middle before tenting; venue rental from $8,000, third-party $9,000–$13,000 for 100–155 guests (unconfirmed).',
            'adjustments': [
                f'$11,500 site + (($145 × {guests} × 1.22) + $4,500 supplemental rentals) × 1.0775 + $22,000 other vendors + $3,000 local transport = ${total:,.2f}, rounded to the report’s nearest $1,000. All inputs are planning placeholders, not a venue quote.',
                'No extra numerical top-up: preserve the supplied model. Supplemental rentals must not duplicate included tables/chairs; no separate site service fee or minimum is assumed. The $11,500 site proxy is based on 100–155 guest quotes and is particularly uncertain at 200.'
            ],
            'gaps': [
                'Tenting is excluded, unpriced and not approved. The regional $8k–$18k+ allowance is not a Villa Vienna quote or proof that a tent fits. This does not buy weather protection equivalent to Ponte.',
                'Food/bar, service/tax and their bases, rental additions, attire/beauty within the $22,000 vendor line, and any mandatory site fees are not confirmed. Reconcile scope, rather than assuming missing costs are zero.',
                'No documented scenic indoor backup. Dry-weather dinner and dancing require a scaled plan; 200 is only the advertised ceiling. Guest lodging/airfare and extra hosted days are excluded.'
            ],
            'sources': list(inputs['sources']), 'complete': False,
            'kind': 'outdoor-only-point-model',
            'rank_note': 'reported rounded middle before tenting; provisional, not an all-weather equivalent'
        }
    return out


def normalize(data):
    for venue in data['venues']:
        out = venue['comparison_costs'] = {}
        # Keep supplied weekend/seasonal access models visible without silently
        # normalizing their lodging and buyout assumptions into a common day.
        if venue.get('cost_scope', 'wedding-day') != 'wedding-day':
            continue
        inputs = data.get('cost_inputs',{}).get(venue['id'])
        if inputs and inputs['report']=='villa-vienna':
            out.update(villa_vienna_models(inputs))
            continue
        if inputs and inputs['report']=='brindare':
            out.update(brindare_models(inputs, venue))
            # No extrapolation above the permanent indoor rain-plan limit.
            continue
        if inputs and inputs['report']=='florence':
            out.update(florence_models(inputs))
            inputs=None
        if inputs:
            for g, pair in inputs['scenarios'].items():
                low,high=[n*1000 for n in pair]
                vendors=({100:(27000,45000,70000),150:(27000,45000,70000),200:(30000,49000,76000),250:(34000,54000,83000)}[int(g)] if inputs['report']=='rome' else (22000,33500,45000) if venue['id']=='palazzo-nani-bernardo' else (19000,30500,42000))
                out[g]={'low':round((low+vendors[0])*RATE),'high':round((high+vendors[2])*RATE),'middle':round(((low+high)/2+vendors[1])*RATE),
                        'original':f'€{low:,.0f}–€{high:,.0f} · report’s partial input, not a complete wedding',
                        'adjustments':[f'+€{vendors[0]:,}/€{vendors[1]:,}/€{vendors[2]:,} low/middle/high core vendors/production/local logistics allowance from the '+('Florence (including attire/beauty)' if inputs['report']=='rome' else 'Venice')+' report. Cross-region proxy for Rome; not a venue offer. Rank uses the partial-input midpoint plus the stated middle allowance. Converted at the reports’ $1.0939/€, not live FX.'],
                        'gaps':[inputs['gap']], 'sources':['/research/curated/'+inputs['report']+'/',FLORENCE] if inputs['report']=='rome' else ['/research/curated/venice/'],
                        'complete':False,'kind':'adjusted-partial','rank_note':'partial-input midpoint + middle allowances · provisional'}
                if inputs['report']=='venice':
                    out[g]['low']+=3118; out[g]['middle']+=3893; out[g]['high']+=4668
                    out[g]['adjustments'].append('+$3,118/$3,893/$4,668 low/middle/high personal attire-and-beauty allowance; calculation and Zola sources in the linked scope-adjustments page. Reconcile any beauty already in incidentals.')
                    out[g]['sources'].extend(ATTIRE_SOURCES)
        for g in ['100','150','200','250']:
            original = venue.get('reported_costs',{}).get(g)
            cost = venue['costs'].get(g)
            if original and 'low' not in original:
                nums = amounts(original['text'])
                if nums: original = dict(original,low=min(nums),high=max(nums))
            # A newer report has priority over a historical model of another scope.
            if original:
                low,high = original['low'],original['high']
                middle = original.get('middle') or (low+high)/2
                sources = list(original['sources'])
                label = original['text']
                kind = original.get('kind','reported')
                report = original.get('report_id','venice' if venue['id']=='hotel-cipriani' else '')
            elif cost:
                low,high = cost['low'],cost['high']
                middle = cost.get('middle') or (low+high)/2
                sources = list(cost['sources'])
                label = money(low,high) + ' USD'
                kind = 'full' if cost.get('comparable') else 'partial'
                report = ''
            else:
                continue
            additions, gaps = [], []
            if report == 'la-jolla':
                # Explicit exclusion in La Jolla; transferred, not a local quote.
                low += 1000; high += 4000; middle += 2000
                additions.append('+$1,000 / $2,000 / $4,000 low/middle/high host-paid local transport allowance, transferred from the Southern California coastal-OC model. Quote the actual San Diego route/fleet.')
                sources.append(SOCA)
            if report in ['brooklyn','la-jolla','manhattan','venice'] or venue['id']=='hotel-cipriani':
                low += 3118; middle += 3893; high += 4668
                additions.append('+$3,118 / $3,893 / $4,668 low/middle/high attire-and-beauty allowance for two people: dress $1,500–2,500 + related extras $800–1,200 + tux rental $150–300 + hair/makeup $668. Mid uses each range midpoint. Transferred from Zola, the Southern California report’s vendor benchmark; not a chosen outfit budget, designer ceiling or destination salon quote. No wedding-party attire included. Reconcile beauty if already bundled.')
                sources.extend(ATTIRE_SOURCES)
                gaps.append('Original scope does not separately itemize beauty/local incidentals. The attire/beauty top-up is provisional; reconcile any already-included overlap rather than paying twice.')
            if venue['id']=='hotel-cipriani':
                gaps.append('Event-space-only model. Mandatory hotel buyout, guaranteed rooms × nights and attrition commitments are unverified and unpriced, not assumed zero; obtain an event-only vs. exclusive-hotel proposal.')
            if report == 'long-island':
                gaps.append('Full vendor/extras allowance is reported, but attire/beauty and host-transport inclusions are not itemized. Confirm rather than double-count an allowance.')
            if venue['id']=='winvian-farm':
                gaps.append('Mandatory multi-night room commitment: reconcile the host-funded amount; not assumed zero.')
            if '+' in label:
                gaps.append('Open-ended reported upper bound; the displayed upper is not a ceiling.')
            if kind in ['partial']:
                # Only Milan's site + catering subtotals qualify for this top-up.
                if venue['destination']=='milan':
                    vendors = {100:(27000,45000,70000),150:(27000,45000,70000),200:(30000,49000,76000),250:(34000,54000,83000)}[int(g)]
                    low+=vendors[0]*RATE; middle+=vendors[1]*RATE; high+=vendors[2]*RATE
                    additions.append(f'+€{vendors[0]:,}/€{vendors[1]:,}/€{vendors[2]:,} vendor, production, attire and local-transport allowance, borrowed from the Florence report; regional proxy, not a Milan quote.')
                    sources.append(FLORENCE)
                    gaps.append('VAT, bar/inventory differences, mandatory venue fees and any lodging commitments remain unverified. Site/F&B plus allowance is provisional, not a full proposal.')
                else:
                    gaps.append('Partial original figure: some venue, vendor, fee/tax or weather-production costs remain unpriced. See cost notes; not a full-day quote.')
            if not additions:
                additions.append('No numerical top-up: retain the original model; do not add already-included vendors/transport twice.')
            out[g] = {'low':round(low),'middle':round(middle),'high':round(high),'original':label,
                      'adjustments':additions,'gaps':gaps,'sources':list(dict.fromkeys(sources)),
                      'complete':not gaps,'kind':kind,'rank_note':'modeled middle' if kind=='middle' else 'original range midpoint + stated middle allowances (not a quote)' if any(a.startswith('+') for a in additions) else 'range midpoint (not a quote)'}
    return data
