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

Build dependencies are Beautiful Soup and Mistune. The production server uses the Python standard library and serves only `dist/`. No third-party CDN or service worker is required. The research notebook is read-only; the guest-list page uses a separate private backend. GitHub Pages is public and needs no sign-in; the Devin App has Devin’s access controls.

## Wedding planners

`/planners/` publishes the Rome villa planner shortlist from `content/rome-planners.md`, with official sites, cited starting fees, American-couple experience and scope caveats. It is linked from the main navigation, home page and Rome venue page, and included in search. Only the public research belongs here; inquiry drafts stay outside the repository and publication pipeline.

## Private guest list

`/guests/` is a public shell inside the existing notebook, not a public list of names. `guest_list.py` and `static/guests.*` provide the password form, shared A/B/C priorities, guest editing, filters, and headcount scenarios. The look reuses `static/site.css` and `static/notebook.css`. No workbook, seed, password, service-role key, or guest records belong in this public repository, generated pages, or search index. Private records and short-lived auth sessions are held in browser memory only, cleared on Lock and page exit. A page reload requires the password again.

Both guest views list entries by last name (then first name). Entries without a saved last name use the last word of the name, or the family name for "X family" placeholders. Spreadsheet column headers can still re-sort the view.

Tap a guest's name to edit it directly in that row, then **Save name**; adding a last name updates the existing guest rather than creating a duplicate. Cancel or Escape leaves the saved name alone. Other list edits and filters wait until the name is saved or canceled so they cannot discard its draft. An unsuccessful save keeps the name draft for retry and shows the current shared name after a conflict; filters clear if needed to keep that entry visible.

The list has one-tap A/B/C/unassigned buttons and an **Include +1** checkbox on each single-person or two-person entry. These write only the chosen field, wait for the version-checked server response, and update shared totals. Failed saves restore the last known controls; stale edits reload the latest shared row instead of overwriting it. Groups larger than two show their existing people total and open the full editor, never a plus-one toggle that could collapse the group. The editor also has a companion checkbox and an expandable group-size field, which reopens if an invalid group total needs attention. A plus-one named on a separate row must not also be counted through the checkbox. Priority B means “really want,” not unlikely attendance. A separate **Don't think they'd show up** checkbox (column `unlikely`, “Unlikely to come” in the spreadsheet) records that guess without touching priority or headcounts; the totals card shows how many people carry it.

Original-source tags are derived from authenticated `source_key` metadata: Partiful, Original guest list, Aranda family list, Added in chat, or Added here (notebook entries without an import key). Unknown nonempty keys say Source not recorded instead of guessing. Raw source identifiers never appear as labels. Tags are independent of the current family/friend section and remain unchanged when a guest is renamed or moved. They record the original entry's source, not a complete history of later corrections or merged duplicates. Neither source metadata nor private row contents are embedded in the public shell or search index.

The backend is a dedicated Supabase project. On a fresh project, apply `supabase/guest-list.sql` first, then `supabase/guest-name-parts.sql`, then `supabase/guest-unlikely.sql`. On an existing guest-list project, apply only `supabase/guest-name-parts.sql` if it has not been applied yet. Apply it before deploying the guest editors, which read the new columns.

For a fresh project, create a confirmed shared planner account through the admin API (never expose the admin key), and set the project URL, **publishable** key, and non-personal planner login identifier in `static/guest-config.json`. Will and Ally use the same private-list password, with independent sessions; locking one session does not sign the other out. Enable only the password sign-in needed here and disable public sign-ups. Postgres row-level security restricts every read/write to this account's rows; anonymous users have no guest-table privileges. Version-checked updates detect concurrent edits rather than silently replacing the other person's work. Refresh retrieves the shared list. Removed entries are archived, not deleted. The build rejects privileged keys or additional configuration fields before copying assets.

The original Excel file is an import source only. Run `python import_guests.py /private/path/input.xlsx /private/path/seed.json` with an output **outside this checkout**; seed only private backend rows, assigning their owner ID. Source keys allow an idempotent import without replacing edits. Blank tiers remain unassigned, and repeated first names remain separate records. Never add real names to migrations or tests. Unconfigured builds fail closed with an unavailable message; they cannot unlock or display data. Before publication, verify wrong-password and anonymous access fail, both independent sessions see saves, and stale updates are rejected. Unit checks: `node --test test_guest_list.mjs` and `python -m unittest -q test_guest_list.py`.

After configuring the backend and importing privately, run `node verify_guest_backend.mjs` with `GUEST_LIST_PASSWORD` supplied through a secret-backed environment. It checks access controls and two real sessions, uses only one synthetic write-test entry, archives that entry afterward, and never prints guest records or credentials. By default it requires public signup to be disabled. The explicit `--allow-public-signup` option is only for an approved exception after separately verifying that an unrelated authenticated identity cannot read or write this list; owner-scoped RLS, not the signup switch, protects guest records. Browser checks still need to verify the phone layout and editing flow.

### Spreadsheet view

`/guests/sheet/` is a separate spreadsheet-style editor for the **same** private Supabase list; `/guests/` remains the card view. Both pages link to each other and use the same password gate, memory-only sessions, source labels, RLS and version-checked API. Changing views locks the page and requires a fresh unlock. No private rows are part of either public shell.

The sheet supports direct name/list/people/priority/relationship/group/notes cells, plus-one checkboxes, sortable headings, draggable (or keyboard-resizable) columns, search and filters. People is the full party count; groups above two disable the +1 toggle. Tab moves across, Enter/Shift+Enter move down/up, Escape reverts the focused cell, and Ctrl/Command+Enter saves. Alt+Enter inserts a newline in Notes. Paste accepts rectangular quoted TSV from Excel/Sheets into existing visible rows; it validates the entire block before staging any cell and never writes source metadata. Add rows first for a longer pasted block.

Edits are highlighted drafts until **Save changes**, including drafts hidden by filters. Saved headcounts exclude unsaved drafts. All drafts validate before any write. Rows save sequentially, not as a database transaction: a partial failure keeps failed drafts and clears only acknowledged successes. Conflicts require an explicit choice between the latest saved row and keeping edited fields for review; neither silently retries against the latest version. Archived rows cannot be resurrected. New rows use one client-generated UUID through retries to prevent duplicate creates; an uncertain create is reconciled by that ID when the backend is reachable. Refresh waits for drafts to be saved or discarded. Navigation warns about unsaved edits; Lock/page exit clears rows, notes, drafts, error panels and session references. Print hides the private workspace.

The implementation uses the notebook's existing styles and native controls without a new grid dependency. Model checks: `node --test test_guest_sheet.mjs test_guest_list.mjs ranking/score.test.js`. Public-shell checks: `python -m unittest -q test_guest_list.py` after both builds.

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

`docs/` is generated by `publish_pages.py` and marked as generated in `.gitattributes`, so automated review analyzes the source rather than counting the large mirrored HTML against its diff limit. Both generated builds still run through `verify.py`.

`verify.py` checks every internal page/anchor/asset reference, every retained original audit table’s exact cell values, comparison-to-destination links, venue-name links, and the original source URL set. Sorting and column resizing use the final audit’s original script unchanged. Data-preservation checks do not replace phone and desktop browser checks of filtering, history navigation, sorting and resizing.

Run the full Python suite with `python -m unittest -q test_notebook_ui.py test_brindare.py ranking.test_export`, and the ranking scorer checks with `node --test ranking/score.test.js`. The `/ranking/` page exports current names and common-scope costs from the same curated catalog. Brindare Estate retains the stable `tre-posti` ID and searchable historical aliases; its official packet update does not rewrite the original Napa report.

Official-venue-link discovery used four searches on the Exa MCP integration: a combined NYC/Long Island venue search; Gotham Hall; Crescent Beach Club and Wölffer; and Glasshouse Chelsea specifically (not the larger Hell’s Kitchen venue). No built-in web search was used, and no cost estimates were changed. The Glasshouse search exposed a conflicting current capacity, now explicitly noted on the 200-guest shortlist.

The subsequent all-pages venue-link sweep also used Exa only, covering California, New York, Italian, Spanish, Portuguese, and Japanese venue websites. Names now link throughout destination examples, prose, recommendations, corrections, source titles, and tables. Official venue URLs are used where found; otherwise links use the venue-specific directory or published source already cited in the research. `content/venue-links.json` records full names and short-name aliases; the build disambiguates Four Seasons and Park Hyatt by city. The verifier scans all venue mentions on all pages, rejects nested links, and confirms that every original source URL remains present. Text and figures are unchanged by link insertion.

Will and Ally’s wedding notebook: venue comparisons, original research, and a public GitHub Pages site.
