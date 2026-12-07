# Tunable venue ranking

Open **Tune your venue ranking** in the Wedding Notebook sidebar. For local use,
run `python3 build.py`, then serve `dist/` or open `dist/ranking/index.html`
directly. The ranking page embeds its data, CSS and scripts at build time.

Start at 150 guests and a **$100,000 planning target** (not a stated budget).
Pick a preset or open **Tune weights & regions** to adjust the nine weights,
include/exclude destinations, and switch the hard capacity filter on or off.
The default filter hides only known non-fits; conditional and unverified
layouts stay marked. Click the venue row for full research, or **Score
breakdown** for the points, layout caveats and model gaps. The Notebook’s
**Compare venues** page still contains the full, sortable source comparison.

Settings save on this browser and to the URL fragment; a shared link overrides
local settings. Votes stay local. In **Calibrate with favorites**, give at least
one venue a thumbs up and another a thumbs down, then review the proposed
changes and top-three preview before applying. Each criterion compares the two
groups’ mean *known* ratings. A difference of one full rating point nudges the
weight by four; round to a whole step and clamp to 0–10. No evidence on one side
means no change. This suggests priorities, not guaranteed winners.

## Points

Each criterion rates the evidence from 0 to 1. Its contribution is
`100 × weight × rating / sum of weights`; the displayed score sums all nine
contributions. Zero weight removes a criterion; if all are zero, all totals
are zero. Exact ties sort by name. Picks and front-runners are labels, not
bonuses.

- **Design:** explicit report 0/1/2 trait ratings map to 0/0.5/1. Strong/High
  maps to 1, Med-High to 0.75, Moderate/Med/Mixed/Partial to 0.5, Low-Med to
  0.25 and Low/Weak to 0. Southern California check, caution and cross marks
  map to 1, 0.5 and 0. An explicit 6/6 full match means all six criteria match;
  other aggregate totals are not apportioned. Trait ratings reflect the report’s assessed design,
  not a verified layout at every guest count; the capacity score and notes
  are specific to the count selected.
- **Budget:** use the Notebook’s adjusted wedding-day model for the selected
  count, never a historical total or a scaled estimate. The rating is
  `min(1, target / modeled middle)`; any estimate at or under the target
  earns full credit. A provisional model can contribute but is shown with its
  scope gaps; a missing estimate is not $0.
- **Capacity:** use curated seated dinner-and-dancing statuses: supported 1,
  conditional 0.55, known non-fit 0. Consult the venue page for the exact
  room/tent/flip; marketed banquet maxima are not fit ratings.
- **Travel:** broad categories from Ridgefield/NYC: Northeast drive (1),
  California domestic flight (0.5), Italy international (0.2). These are
  modeled travel preferences, not drive times or flight itineraries.
- **Unknowns:** not estimated or read as zero; marked unknown with a fixed
  0.25 rating for weighted scoring. A published price or design score can be
  less favorable than uncertainty, so check the evidence before shortlisting.

## Data and maintenance

The exporter consumes the result of `curated.load()` via the existing
notebook builder. Fit statuses and notes, adjusted costs, price-scope gaps,
source links and venue URLs all come from those normalized records.
`ranking/export.py` decodes report-backed trait columns (from curated
excerpts, or in Southern California from its separate design table). It keeps
the favorites and style references plus up to three scored venues per primary
report, ordered by summed known trait ratings; tied rows preserve catalog
order. Explicitly ruled-out or on-hold entries are omitted. To add or correct
a venue, update the authoritative notebook catalog and rerun the build; do
not add a second price or capacity record here.

Run the scorer tests with `node --test ranking/score.test.js`.
