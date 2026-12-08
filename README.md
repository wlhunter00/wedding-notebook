# Will & Ally’s wedding notebook

A static, multi-page planning site built from the original source-linked wedding research. The main experience compares actual venues across Italy and the U.S., with compact rows and expandable details. Original reported figures stay visible beside explicitly constructed common-scope planning models; missing costs never become zero. The corrected historical audit is preserved verbatim in `content/audit.html` and remains accessible separately. Excluded destinations stay archived, not active curated choices.

## Build and serve

Python 3.10 or newer:

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
python -m unittest -q test_notebook_ui.py
python server.py --port 8080
```

Build dependencies are Beautiful Soup and Mistune. The production server uses the Python standard library and serves only `dist/`. No third-party CDN, API keys, service worker, or client storage is required. The notebook is read-only. GitHub Pages is public and needs no sign-in; the Devin App has Devin’s access controls.

## Data and presentation

`report_catalog.py` integrates the regional reports listed in `content/curated-reports.json`, merging duplicate venue identities. `curated.load()` applies `content/shortlist.json` overrides and `cost_models.py` to create authoritative venue records. `content/cost-inputs.json` holds labeled partial inputs. `content/cost-scope-adjustments.md` explains allowance sources, scope and FX. Cost details keep original figures, calculation, source URLs and unresolved gaps together.

`curated.py` renders the venue-first pages. `notebook_ui.py` adds compact summary rows and native disclosures without changing the full comparison or its scenario payload. `shortlist.js` owns filtering, ordering, guest counts and pagination; `notebook.js` mirrors its output for compact rows. Original table sorting and drag-to-resize remain available in Full comparison.

## GitHub Pages

The Catskills import in `catskills.py` reads the seven venues, all four cost scenarios, weather verdicts, conditional-capacity marks and six-trait scores directly from the supplied `content/catskills-venues.md`. The regional page retains the full source grid and fixed research order (Full Moon first), alongside the interactive venue comparison. Original peak-Saturday estimates retain their own access/lodging assumptions: they sort numerically within Catskills, but are not silently normalized into cross-region day-cost rankings. Every venue has its own official-site button and source-linked detail page. The complete report, including exclusions and search-method notes, remains available separately.

Public repository: https://github.com/wlhunter00/wedding-notebook

```sh
python build.py
python verify.py
python publish_pages.py
python verify.py --pages
```

`publish_pages.py` copies the same production output into `docs/`, prefixing only root-relative paths with `/wedding-notebook/`, including search, scenario links, scripts and the install manifest. Commit source and generated `docs/` together, and publish Pages from `main` and `/docs`. Check `gh api repos/wlhunter00/wedding-notebook/pages` for that configuration before updates. The Pages site and Devin App must be deployed from the same source commit. No vendor outreach or external writes happen at runtime.

## Update

Replace a research file under `content/`, run the build and verification, commit, start the next production version on a different port, and redeploy the same App name `wedding-notebook`. Keep this managing session available: archiving or ending it takes its App offline.

The original single-page Wedding Cost Audit remains managed by its original session and is not overwritten. Keep this source repository and both published notebook copies in sync.

`content/front-runners.json` maintains the current regional favorites. The overview, planning notes, and matching destination pages show these consistently with direct venue links; they are shortlist preferences, not bookings or final location decisions.

The Foundry and Tavern on the Green have dedicated venue-research pages, linked from the sidebar, venue shortlists, and research index. Their supplied Exa research is copied unchanged into `content/`; verification checks every figure, table, and source link against these notes. No additional web research was needed to publish them.

## Verification and link research

`verify.py` checks every internal page/anchor/asset reference, every retained original audit table’s exact cell values, comparison-to-destination links, venue-name links, and the original source URL set. Sorting and column resizing use the final audit’s original script unchanged. Data-preservation checks do not replace phone and desktop browser checks of filtering, history navigation, sorting and resizing.

Run the full Python suite with `python -m unittest -q test_notebook_ui.py test_brindare.py ranking.test_export`, and the ranking scorer checks with `node --test ranking/score.test.js`. The `/ranking/` page exports current names and common-scope costs from the same curated catalog. Brindare Estate retains the stable `tre-posti` ID and searchable historical aliases; its official packet update does not rewrite the original Napa report.

Official-venue-link discovery used four searches on the Exa MCP integration: a combined NYC/Long Island venue search; Gotham Hall; Crescent Beach Club and Wölffer; and Glasshouse Chelsea specifically (not the larger Hell’s Kitchen venue). No built-in web search was used, and no cost estimates were changed. The Glasshouse search exposed a conflicting current capacity, now explicitly noted on the 200-guest shortlist.

The subsequent all-pages venue-link sweep also used Exa only, covering California, New York, Italian, Spanish, Portuguese, and Japanese venue websites. Names now link throughout destination examples, prose, recommendations, corrections, source titles, and tables. Official venue URLs are used where found; otherwise links use the venue-specific directory or published source already cited in the research. `content/venue-links.json` records full names and short-name aliases; the build disambiguates Four Seasons and Park Hyatt by city. The verifier scans all venue mentions on all pages, rejects nested links, and confirms that every original source URL remains present. Text and figures are unchanged by link insertion.

Will and Ally’s wedding notebook: venue comparisons, original research, and a public GitHub Pages site.
