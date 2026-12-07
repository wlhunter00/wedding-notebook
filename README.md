# Will & Ally’s wedding notebook

A static, multi-page planning site built from the original source-linked wedding research. Source figures are not recalculated. The corrected audit is preserved verbatim in `content/audit.html`; build output splits its sections into focused pages and rewrites local references to the right page. The excluded Hudson Valley destination is omitted from active comparisons and navigation; historical research references are explicitly labeled.

## Build and serve

Python 3.10 or newer:

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
python server.py --port 8080
```

Build dependencies are Beautiful Soup and Mistune. The production server uses the Python standard library and serves only `dist/`. No third-party CDN, API keys, service worker, or client storage is required. The notebook is read-only and has no accounts beyond the Devin App’s access controls.

## Update

Replace a research file under `content/`, run the build and verification, commit, start the next production version on a different port, and redeploy the same App name `wedding-notebook`. Keep this managing session available: archiving or ending it takes its App offline.

The original single-page Wedding Cost Audit remains managed by its original session and is not overwritten. No remote repository was supplied or created; version history lives in this local git repository, and a portable source archive accompanies the handoff.

`content/front-runners.json` maintains the current regional favorites. The overview, planning notes, and matching destination pages show these consistently with direct venue links; they are shortlist preferences, not bookings or final location decisions.

The Foundry and Tavern on the Green have dedicated venue-research pages, linked from the sidebar, venue shortlists, and research index. Their supplied Exa research is copied unchanged into `content/`; verification checks every figure, table, and source link against these notes. No additional web research was needed to publish them.

## Verification and link research

`verify.py` checks every internal page/anchor/asset reference, every retained original audit table’s exact cell values, comparison-to-destination links, venue-name links, and the original source URL set. Sorting and column resizing use the final audit’s original script unchanged. The deployed home and comparison layouts were visually inspected; a recorded end-to-end test was not requested.

Official-venue-link discovery used four searches on the Exa MCP integration: a combined NYC/Long Island venue search; Gotham Hall; Crescent Beach Club and Wölffer; and Glasshouse Chelsea specifically (not the larger Hell’s Kitchen venue). No built-in web search was used, and no cost estimates were changed. The Glasshouse search exposed a conflicting current capacity, now explicitly noted on the 200-guest shortlist.

The subsequent all-pages venue-link sweep also used Exa only, covering California, New York, Italian, Spanish, Portuguese, and Japanese venue websites. Names now link throughout destination examples, prose, recommendations, corrections, source titles, and tables. Official venue URLs are used where found; otherwise links use the venue-specific directory or published source already cited in the research. `content/venue-links.json` records full names and short-name aliases; the build disambiguates Four Seasons and Park Hyatt by city. The verifier scans all venue mentions on all pages, rejects nested links, and confirms that every original source URL remains present. Text and figures are unchanged by link insertion.

Will and Ally’s wedding notebook: venue comparisons, original research, and a public GitHub Pages site.
