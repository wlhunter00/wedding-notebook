"""Public guest-list shell. Private records are fetched only after authentication."""

PATH = '/guests/'

BODY = '''
<div id="guest-app">
  <section id="guest-lock" class="guest-lock" aria-labelledby="guest-lock-title">
    <p class="eyebrow">Just for the two of you</p>
    <h2 id="guest-lock-title">Who's coming along?</h2>
    <p>A little space to build your guest list, choose priorities together, and see what fits.</p>
    <form id="guest-unlock">
      <label for="guest-password">Your guest-list password</label>
      <input id="guest-password" name="password" type="password" autocomplete="current-password" required>
      <button class="primary" type="submit" id="guest-unlock-button">Open our guest list</button>
    </form>
    <p id="guest-login-message" role="status" aria-live="polite">Your names and notes are private. This page doesn't include the list until you unlock it.</p>
  </section>
  <div id="guest-workspace" hidden>
    <div class="guest-toolbar">
      <p id="guest-save-status" role="status" aria-live="polite">Opening shared list…</p>
      <div><button id="guest-refresh" type="button">Refresh</button><button id="guest-logout" type="button">Lock list</button></div>
    </div>
    <section aria-label="Guest-list totals" id="guest-totals" class="guest-totals"></section>
    <details class="guest-guide">
      <summary>A quick way to work through it</summary>
      <p>Start with everyone you might invite; don't worry about tiers yet. Agree on <strong>A · Must have</strong> together, then use <strong>B · Really want</strong> and <strong>C · If there's room</strong> to explore your options. Blank tiers stay unassigned.</p>
      <p>Use one row per person, or set People to 2 for a guest with an unnamed plus-one. Name a plus-one on a separate row only after reducing the original row to 1. The two of you are counted separately in the headcount planner.</p>
      <p>Changes save to the same private list for both of you. Refresh to see the latest changes from the other person. If you both edit the same entry, you'll be asked to review it instead of overwriting each other.</p>
    </details>
    <div class="guest-list-heading"><h2>The people</h2><button class="primary" id="guest-add" type="button">Add a guest</button></div>
    <div class="guest-filters">
      <label>Search names, relationships or notes<input id="guest-search" type="search" placeholder="Find someone…" autocomplete="off"></label>
      <label>List<select id="guest-section"><option value="">Everyone</option><option value="ally">Ally's family</option><option value="will">Will's family</option><option value="friends">Friends</option></select></label>
      <label>Priority<select id="guest-tier"><option value="">All priorities</option><option value="unassigned">Unassigned</option><option value="A">A · Must have</option><option value="B">B · Really want</option><option value="C">C · If there's room</option></select></label>
      <label>Branch / group<select id="guest-branch"><option value="">All branches / groups</option></select></label>
    </div>
    <p id="guest-result-count" class="guest-caption" role="status"></p>
    <div id="guest-rows" class="guest-rows"></div>
    <section class="guest-planner" aria-labelledby="guest-planner-title">
      <p class="eyebrow">Make room for your people</p><h2 id="guest-planner-title">Try a headcount</h2>
      <p>These scenarios use everyone in your list, not just the search results above. They are planning estimates, not invitations or confirmed attendance.</p>
      <div class="guest-scenario-inputs">
        <label>Attendance assumption (%)<input id="guest-rate" type="number" min="0" max="100" step="1" value="85"></label>
        <label>Count the two of you<input id="guest-couple" type="number" min="0" max="2" step="1" value="2"></label>
        <label>Venue capacity to explore<input id="guest-capacity" type="number" min="1" max="2000" step="1" value="150"></label>
      </div>
      <div id="guest-scenarios" class="guest-scenarios"></div>
      <p class="guest-caption">The percentage is a what-if assumption, not a prediction. Check the full invited count against capacity; don't rely on declines. Venue capacity still needs a confirmed seated-dinner-and-dancing plan.</p>
      <a href="/shortlist/">Compare venues and their capacity notes →</a>
    </section>
  </div>
  <noscript><p>Please enable JavaScript to unlock and edit the private guest list.</p></noscript>
  <dialog id="guest-editor" aria-labelledby="guest-editor-title">
    <form id="guest-edit-form">
      <div class="guest-editor-heading"><h2 id="guest-editor-title">Add a guest</h2><button type="button" id="guest-close" aria-label="Close guest editor">×</button></div>
      <label>Name<input name="name" required maxlength="160" autocomplete="off"></label>
      <div class="guest-edit-pair"><label>List<select name="section"><option value="ally">Ally's family</option><option value="will">Will's family</option><option value="friends">Friends</option></select></label><label>People<input name="people" type="number" min="1" max="20" step="1" value="1" required></label></div>
      <label>Priority<select name="tier"><option value="">Unassigned</option><option value="A">A · Must have</option><option value="B">B · Really want</option><option value="C">C · If there's room</option></select></label>
      <label>Relationship / whose friend<input name="relationship" maxlength="240" autocomplete="off"></label>
      <label>Family branch / friend group<input name="branch" maxlength="160" autocomplete="off"></label>
      <label>Notes<textarea name="notes" maxlength="2000" rows="3"></textarea></label>
      <p id="guest-editor-message" role="status" aria-live="polite"></p>
      <div class="guest-editor-actions"><button type="button" id="guest-remove" hidden>Remove from list</button><button class="primary" type="submit" id="guest-save">Save guest</button></div>
    </form>
  </dialog>
</div>
'''
