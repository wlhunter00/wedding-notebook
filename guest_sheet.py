"""An empty, public spreadsheet shell; private data is loaded after unlock."""
from guest_list import BODY as GUEST_BODY

PATH = '/guests/sheet/'

# Reuse the exact password gate, not a second authentication mechanism.
LOCK = GUEST_BODY[GUEST_BODY.index('  <section id="guest-lock"'):GUEST_BODY.index('  <div id="guest-workspace"')]

BODY = '''
<div id="guest-app" class="guest-sheet-app">
  <nav class="guest-view-switch" aria-label="Guest list view"><a href="/guests/">Cards</a><a href="/guests/sheet/" aria-current="page">Spreadsheet</a><span>Same guest list · same password</span></nav>
''' + LOCK + '''
  <div id="sheet-workspace" hidden>
    <div class="sheet-toolbar">
      <div><button id="sheet-save" class="primary" type="button" disabled>Save changes</button><button id="sheet-discard" type="button" disabled>Discard changes</button></div>
      <div><button id="sheet-add" type="button">+ Add a row</button><button id="sheet-refresh" type="button">Refresh</button><button id="sheet-lock" type="button">Lock list</button></div>
    </div>
    <p id="sheet-status" role="status" aria-live="polite" tabindex="-1"></p>
    <p id="sheet-totals" class="guest-caption"></p>
    <details class="guest-guide"><summary>Editing, pasting and keyboard shortcuts</summary>
      <p>Click a cell and type. <strong>Tab</strong> moves across; <strong>Enter</strong> moves down (Shift moves back). <strong>Escape</strong> restores that cell's saved value. Use <strong>Ctrl/⌘ + Enter</strong> to save changes. In Notes, Alt + Enter adds a line break.</p>
      <p>Paste a block from Excel or Google Sheets into its top-left cell. Columns run <strong>First, Last, Child (Y/N), List, People, Priority, Relationship, Branch / group, Notes</strong>. Paste fills existing visible rows in their current order; add rows first if you need more. Source is read-only. Review highlighted cells, then choose <strong>Save changes</strong>. Nothing saves just by typing or pasting.</p>
      <p>People is the full count for that row, including any plus-one. The +1 checkbox switches between one and two people; larger groups keep their full count. Don't count a partner both here and on a separate row. A/B/C are invitation priorities, not RSVPs or attendance predictions; use <strong>Unlikely to come</strong> for guests you don't think would show up.</p>
      <p>Save changes includes edited rows hidden by filters. Saves happen one row at a time; if a row fails, other rows can still save and the failed draft stays here. If someone changed a row, review the latest version before keeping your edits. Refresh fetches the latest shared list after you save or discard drafts. Switching views asks you to unlock again.</p>
    </details>
    <div class="sheet-filters">
      <label>Search<input id="sheet-search" type="search" placeholder="Name, relationship, group or notes" autocomplete="off"></label>
      <label>List<select id="sheet-section"><option value="">Everyone</option><option value="ally">Ally's family</option><option value="will">Will's family</option><option value="will_family_friends">Will family friends</option><option value="friends">Friends</option></select></label>
      <label>Priority<select id="sheet-tier"><option value="">All priorities</option><option value="unassigned">Unassigned</option><option value="A">A · Must have</option><option value="B">B · Really want</option><option value="C">C · If there's room</option></select></label>
    </div>
    <p id="sheet-count" class="guest-caption"></p>
    <p class="guest-caption">Edit cells · save when ready · click a heading to sort · drag its right edge to resize. On a phone, swipe inside the sheet to see more columns.</p>
    <div id="sheet-scroll" class="sheet-scroll" role="region" aria-label="Guest spreadsheet, scroll for more columns" tabindex="0">
      <table id="sheet-table"><caption class="sheet-sr">Private guest spreadsheet. Changed cells are highlighted until you save.</caption><colgroup id="sheet-columns"></colgroup><thead><tr id="sheet-head"></tr></thead><tbody id="sheet-rows"></tbody></table>
    </div>
    <p id="sheet-empty" hidden>No matching guests. Clear the filters or add a row.</p>
    <section id="sheet-review" class="sheet-review" aria-label="Review unsaved rows" hidden></section>
  </div>
  <noscript><p>Please enable JavaScript to unlock and edit the private guest list.</p></noscript>
</div>
'''
