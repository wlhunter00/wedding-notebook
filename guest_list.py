"""Public guest-list shell. Private records are fetched only after authentication."""
import base64
import json
import re


def parse_public_config(raw):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Repeated guest configuration keys are not allowed.')
            result[key] = value
        return result

    config = json.loads(raw, object_pairs_hook=unique_keys)
    validate_public_config(config)
    return config


def validate_public_config(config):
    """Fail before publishing if an operator supplies a privileged key or data."""
    if set(config) != {'url', 'key', 'login'} or not all(isinstance(value, str) for value in config.values()):
        raise ValueError('Guest config accepts only the public URL, key and login identifier.')
    if not any(config.values()):
        return  # An unconfigured shell cannot fetch records.
    if not re.fullmatch(r'https://[a-z0-9-]+\.supabase\.co', config['url']) or not config['login']:
        raise ValueError('Complete the public guest-list configuration.')
    key = config['key']
    if key.startswith('sb_publishable_'):
        return
    try:
        payload = key.split('.')[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
        if claims.get('role') == 'anon':
            return
    except (IndexError, ValueError, TypeError, AttributeError):
        pass
    raise ValueError('Only a Supabase publishable/anon key may enter the public build.')

PATH = '/guests/'

BODY = '''
<div id="guest-app">
  <nav class="guest-view-switch" aria-label="Guest list view"><a href="/guests/" aria-current="page">Cards</a><a href="/guests/sheet/">Spreadsheet</a></nav>
  <section id="guest-lock" class="guest-lock" aria-labelledby="guest-lock-title">
    <p class="eyebrow">Just for the two of you</p>
    <h2 id="guest-lock-title">Who's coming along?</h2>
    <p>A little space to build your guest list, choose priorities together, and see what fits.</p>
    <form id="guest-unlock" method="post">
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
      <p>Tap <strong>Include +1</strong> beside a guest to count their partner or plus-one. Tap a priority letter to change their tier; the dash leaves it unassigned. Check <strong>Don't think they'd show up</strong> for anyone you'd invite but don't expect to come; it is a guess, separate from priority. All three save straight away. If you add their partner as a separate guest, turn off +1 here so they aren't counted twice.</p>
      <p>Tap a name to add a last name or correct it, then choose <strong>Save name</strong>. Use <strong>Edit details</strong> for family, notes or a group of more than two people. The source tag shows where each entry originally came from, even if its name or family list changes. The two of you are counted separately in the headcount planner.</p>
      <p>Changes save to the same private list for both of you. Refresh to see the latest changes from the other person. If you both edit the same entry, you'll be asked to review it instead of overwriting each other.</p>
    </details>
    <div class="guest-list-heading"><div><p class="eyebrow">Your shared list</p><h2>The people</h2></div><button class="primary" id="guest-add" type="button">+ Add a guest</button></div>
    <p class="guest-edit-hint">Tap a name to edit it. Tap a tier or check a plus-one to save it. <strong>A</strong> Must have · <strong>B</strong> Really want · <strong>C</strong> If there's room. Priorities aren't RSVPs or attendance predictions.</p>
    <div class="guest-filters">
      <label>Search names, relationships or notes<input id="guest-search" type="search" placeholder="Find someone…" autocomplete="off"></label>
      <label>List<select id="guest-section"><option value="">Everyone</option><option value="ally">Ally's family</option><option value="will">Will's family</option><option value="will_family_friends">Will family friends</option><option value="friends">Friends</option></select></label>
      <label>Priority<select id="guest-tier"><option value="">All priorities</option><option value="unassigned">Unassigned</option><option value="A">A · Must have</option><option value="B">B · Really want</option><option value="C">C · If there's room</option></select></label>
      <label>Branch / group<select id="guest-branch"><option value="">All branches / groups</option></select></label>
    </div>
    <p id="guest-result-count" class="guest-caption" role="status" tabindex="-1"></p>
    <div id="guest-rows" class="guest-rows"></div>
    <section class="guest-planner" aria-labelledby="guest-planner-title">
      <p class="eyebrow">Make room for your people</p><h2 id="guest-planner-title">Try a headcount</h2>
      <p>These scenarios use everyone in your list, not just the search results above. Each one first takes out the people you checked <strong>Don't think they'd show up</strong>, then applies the percentage to everyone left. They are planning estimates, not invitations or confirmed attendance.</p>
      <div class="guest-scenario-inputs">
        <label>Of the likely guests, % who come<input id="guest-rate" type="number" min="0" max="100" step="1" value="85"></label>
        <label>Count the two of you<input id="guest-couple" type="number" min="0" max="2" step="1" value="2"></label>
        <label>Venue capacity to explore<input id="guest-capacity" type="number" min="1" max="2000" step="1" value="150"></label>
      </div>
      <div id="guest-scenarios" class="guest-scenarios"></div>
      <p class="guest-caption">The flags and the percentage are what-if guesses, not predictions. Check the full invited count against capacity; don't rely on declines. Venue capacity still needs a confirmed seated-dinner-and-dancing plan.</p>
      <a href="/shortlist/">Compare venues and their capacity notes →</a>
    </section>
  </div>
  <noscript><p>Please enable JavaScript to unlock and edit the private guest list.</p></noscript>
  <dialog id="guest-editor" aria-labelledby="guest-editor-title">
    <form id="guest-edit-form" method="post">
      <div class="guest-editor-heading"><h2 id="guest-editor-title">Add a guest</h2><button type="button" id="guest-close" aria-label="Close guest editor">×</button></div>
      <label>First name<input name="first_name" maxlength="160" autocomplete="off"></label>
      <label>Last name<input name="last_name" maxlength="160" autocomplete="off"></label>
      <label>Child (Y/N)<select name="is_child"><option value="">—</option><option value="Y">Y</option><option value="N">N</option></select></label>
      <label>List<select name="section"><option value="ally">Ally's family</option><option value="will">Will's family</option><option value="will_family_friends">Will family friends</option><option value="friends">Friends</option></select></label>
      <label class="guest-companion guest-editor-companion"><input id="guest-edit-plus-one" type="checkbox"><span>Include a partner / plus-one<small id="guest-edit-party-summary">1 person in this entry</small></span></label>
      <details id="guest-edit-group" class="guest-group-editor"><summary>More than two people?</summary><label>People in this entry<input name="people" type="number" min="1" max="20" step="1" value="1" required></label><p class="guest-caption">For a household or group. Each person counts once; don't add the same people on separate rows.</p></details>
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
