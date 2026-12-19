import { sections, tiers, childCode, guestNameParts, guestSource, validateGuest, validateGuestName, filteredGuests, headcounts } from './guest-model.mjs';
import { GuestStore } from './guest-api.mjs';

const get = id => document.getElementById(`guest-${id}`);
let store = null;
let rows = [];
let editing = null;
let busy = false;
let epoch = 0;
const form = get('edit-form');

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function setBusy(value) {
  busy = value;
  const nameEditor = get('rows').querySelector('.guest-name-edit');
  for (const el of document.querySelectorAll('#guest-workspace button, #guest-workspace .guest-row input, #guest-editor button, #guest-editor input, #guest-editor select, #guest-editor textarea')) {
    el.disabled = value || Boolean(nameEditor && !nameEditor.contains(el) && el.id !== 'guest-logout');
  }
  for (const id of ['search', 'section', 'tier', 'branch']) get(id).disabled = value || Boolean(nameEditor);
  if (!value) syncEditorParty();
}

function status(message, error = false) {
  get('save-status').textContent = message;
  get('save-status').classList.toggle('guest-over', error);
}

function renderScenarios() {
  const output = get('scenarios');
  try {
    const summary = headcounts(rows, Number(get('rate').value), Number(get('couple').value), Number(get('capacity').value));
    const cards = summary.scenarios.map(item => {
      const card = node('article');
      card.append(node('h3', item.label));
      const invited = node('p');
      invited.append(node('strong', item.invited), document.createTextNode(' people invited, including you'));
      const rate = Number(get('rate').value);
      card.append(invited,
        node('p', `− ${item.unlikely} you don't think would show up = ${item.likely} likely`),
        node('p', `About ${item.expected} attending if ${rate}% of the likely guests come`));
      card.append(node('p', item.remaining >= 0 ? `${item.remaining} places left if everyone comes` : `${-item.remaining} over capacity if everyone comes`, item.remaining >= 0 ? 'guest-fit' : 'guest-over'));
      return card;
    });
    const table = node('table', undefined, 'guest-distribution');
    const head = node('tr');
    for (const label of ['Priority', 'People', "Don't think they'd show up", 'Likely to come']) head.append(node('th', label));
    table.append(head);
    const lines = Object.entries(summary.counts).filter(([key, item]) => key || item.people).map(([key, item]) => [key || 'Unassigned', item.people, item.unlikely]);
    lines.push(['Total', summary.total, summary.unlikely]);
    for (const [label, people, flagged] of lines) {
      const line = node('tr');
      for (const value of [label, people, flagged, people - flagged]) line.append(node('td', value));
      table.append(line);
    }
    output.replaceChildren(table, ...cards);
  } catch (error) { output.replaceChildren(node('p', error.message, 'guest-over')); }
}

function renderTotals() {
  const summary = headcounts(rows);
  const cards = [
    ['People on the list', summary.total, `${summary.names} entries · couple added below`],
    ['A · Must have', summary.counts.A.people, 'people'],
    ['B · Really want', summary.counts.B.people, 'people'],
    ["C · If there's room", summary.counts.C.people, 'people'],
    ['Unassigned', summary.counts[''].people, 'people · no priority chosen'],
  ].map(([title, count, caption]) => {
    const card = node('article');
    card.append(node('span', title), node('strong', count), node('small', caption));
    return card;
  });
  cards[0].append(node('small', `${summary.adults} adults · ${summary.children} children · ${summary.childUnset} entries not marked (counted as adults)`), node('small', `${summary.unlikely} people flagged "don't think they'd show up" · ${summary.total - summary.unlikely} without them`));
  get('totals').replaceChildren(...cards);
  renderScenarios();
}

function renderBranches() {
  const select = get('branch');
  const previous = select.value;
  select.replaceChildren(new Option('All branches / groups', ''));
  const branches = [...new Set(rows.map(row => row.branch).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  branches.forEach(branch => select.add(new Option(branch, branch)));
  if (branches.includes(previous)) select.value = previous;
}

function renderRows() {
  const visible = filteredGuests(rows, { query: get('search').value, section: get('section').value, tier: get('tier').value, branch: get('branch').value });
  get('result-count').textContent = `${visible.length} of ${rows.length} entries · ${visible.reduce((sum, row) => sum + row.people, 0)} people shown · sorted by last name`;
  const cards = visible.map(row => {
    const card = node('article', undefined, 'guest-row');
    card.dataset.guestId = row.id;
    const person = node('div', undefined, 'guest-person');
    const name = node('button', undefined, 'guest-name-button');
    name.type = 'button';
    name.dataset.control = 'name';
    name.setAttribute('aria-label', `Edit name for ${row.name}`);
    name.append(node('strong', row.name), node('span', 'Edit name', 'guest-rename-hint'));
    name.addEventListener('click', () => editName(row, name));
    const source = node('span', guestSource(row), 'guest-source');
    source.title = `Original source: ${guestSource(row)}`;
    person.append(name, node('small', [sections[row.section], row.relationship, row.branch,
      row.is_child == null ? '' : `Child: ${childCode(row.is_child)}`].filter(Boolean).join(' · ')), source);
    if (row.notes) {
      const notes = node('details', undefined, 'guest-notes');
      notes.append(node('summary', 'Notes'), node('p', row.notes, 'guest-note'));
      person.append(notes);
    }
    const priority = node('div', undefined, 'guest-priority');
    priority.append(node('span', 'Priority', 'guest-control-label'));
    const choices = node('div', undefined, 'guest-tier-choices');
    choices.setAttribute('role', 'group');
    choices.setAttribute('aria-label', `Priority for ${row.name}`);
    for (const value of ['A', 'B', 'C', '']) {
      const choice = node('button', value || '—');
      choice.type = 'button';
      choice.dataset.control = `tier-${value || 'unassigned'}`;
      choice.dataset.tier = value;
      choice.title = tiers[value];
      choice.setAttribute('aria-label', `${tiers[value]} for ${row.name}`);
      choice.setAttribute('aria-pressed', String(row.tier === value));
      choice.disabled = busy;
      choice.addEventListener('click', () => {
        if (row.tier !== value) saveQuickChange(row, { tier: value }, choice.dataset.control);
      });
      choices.append(choice);
    }
    priority.append(choices);
    const party = node('div', undefined, 'guest-party');
    party.append(node('span', row.people > 2 ? 'Group entry' : 'Partner / plus-one', 'guest-control-label'));
    if (row.people > 2) {
      const group = node('button', `${row.people} people · edit`);
      group.type = 'button';
      group.disabled = busy;
      group.setAttribute('aria-label', `Edit group of ${row.people} for ${row.name}`);
      group.addEventListener('click', () => openEditor(row));
      party.append(group);
    } else {
      const companion = node('label', undefined, 'guest-companion');
      const checkbox = node('input');
      checkbox.type = 'checkbox';
      checkbox.checked = row.people === 2;
      checkbox.disabled = busy;
      checkbox.dataset.control = 'plus-one';
      checkbox.setAttribute('aria-label', `Include plus-one for ${row.name}`);
      checkbox.addEventListener('change', () => saveQuickChange(row, { people: checkbox.checked ? 2 : 1 }, 'plus-one'));
      companion.append(checkbox, node('span', 'Include +1'));
      party.append(companion);
    }
    const doubt = node('label', undefined, 'guest-companion guest-unlikely');
    const doubtBox = node('input');
    doubtBox.type = 'checkbox';
    doubtBox.checked = row.unlikely === true;
    doubtBox.disabled = busy;
    doubtBox.dataset.control = 'unlikely';
    doubtBox.setAttribute('aria-label', `Don't think ${row.name} would show up`);
    doubtBox.addEventListener('change', () => saveQuickChange(row, { unlikely: doubtBox.checked }, 'unlikely'));
    doubt.append(doubtBox, node('span', "Don't think they'd show up"));
    party.append(doubt);
    const edit = node('button', 'Edit details', 'guest-edit-button');
    edit.type = 'button';
    edit.disabled = busy;
    edit.dataset.control = 'edit';
    edit.setAttribute('aria-label', `Edit ${row.name}`);
    edit.addEventListener('click', () => openEditor(row));
    card.append(person, priority, party, edit);
    return card;
  });
  get('rows').replaceChildren(...(cards.length ? cards : [node('p', rows.length ? 'No one matches these filters. Try another search or priority.' : 'A fresh page. Add the first person whenever you’re ready.')]));
}

function render() { renderBranches(); renderRows(); renderTotals(); }

function editName(row, button, draft = guestNameParts(row)) {
  if (busy) return;
  const active = get('rows').querySelector('.guest-name-edit input');
  if (active) { active.focus(); return; }
  const editor = node('form', undefined, 'guest-name-edit');
  editor.method = 'post';
  const makeInput = (caption, value) => {
    const label = node('label', caption), input = node('input');
    input.value = value ?? '';
    input.maxLength = 160;
    input.autocomplete = 'off';
    label.append(input);
    return [label, input];
  };
  const [firstLabel, first] = makeInput('First name', draft.first_name);
  const [lastLabel, last] = makeInput('Last name', draft.last_name);
  for (const input of [first, last]) input.addEventListener('input', () => first.setCustomValidity(''));
  const actions = node('div', undefined, 'guest-name-actions');
  const save = node('button', 'Save name', 'primary');
  save.type = 'submit';
  const cancel = node('button', 'Cancel');
  cancel.type = 'button';
  const close = () => {
    if (busy) return;
    editor.replaceWith(button);
    setBusy(false);
    button.focus();
  };
  cancel.addEventListener('click', close);
  editor.addEventListener('keydown', event => { if (event.key === 'Escape') { event.preventDefault(); close(); } });
  actions.append(save, cancel);
  editor.append(firstLabel, lastLabel, node('small', `Current name: ${row.name}`), node('small', 'Save or cancel this name before making other changes.'), actions);
  editor.addEventListener('submit', async event => {
    event.preventDefault();
    if (busy) return;
    let changes;
    try { changes = validateGuestName({ first_name: first.value, last_name: last.value }); }
    catch (error) { first.setCustomValidity(error.message); first.reportValidity(); return; }
    if (changes.first_name === (row.first_name ?? null) && changes.last_name === (row.last_name ?? null) &&
        changes.name === row.name) { close(); return; }
    const run = epoch;
    const saved = await saveQuickChange(row, changes, 'name');
    if (!saved && run === epoch) {
      const current = rows.find(item => item.id === row.id);
      const card = [...get('rows').children].find(item => item.dataset.guestId === row.id);
      const target = card?.querySelector('[data-control="name"]');
      if (current && target) editName(current, target, changes);
    }
  });
  button.replaceWith(editor);
  setBusy(false);
  first.focus();
  first.setSelectionRange(first.value.length, first.value.length);
}

async function refresh() {
  if (busy || !store?.session) return;
  setBusy(true);
  status('Checking the shared list…');
  const run = epoch;
  try {
    const loaded = await store.load();
    if (run !== epoch) return;
    rows = loaded;
    render();
    status('Up to date · changes save for both of you');
  } catch (error) { if (run === epoch) status(error.message, true); }
  finally { setBusy(false); }
}

async function saveQuickChange(row, changes, control) {
  if (busy) return;
  setBusy(true);
  const field = Object.hasOwn(changes, 'name') ? 'name' : Object.hasOwn(changes, 'tier') ? 'priority' : Object.hasOwn(changes, 'unlikely') ? 'attendance guess' : 'plus-one';
  status(`Saving ${field}…`);
  const run = epoch;
  try {
    const saved = await store.save(row, changes);
    if (run !== epoch) return;
    rows = rows.map(item => item.id === saved.id ? saved : item);
    render();
    status(field === 'name' ? `Saved name · ${saved.name}` : field === 'priority' ? `Saved · ${row.name} · ${tiers[saved.tier]}` : field === 'attendance guess' ? `Saved · ${row.name} · ${saved.unlikely ? "marked unlikely to show up" : "no longer marked unlikely"}` : `Saved · ${row.name} · ${saved.people === 2 ? 'plus-one included' : 'no plus-one'}`);
    return saved;
  } catch (error) {
    if (run !== epoch) return;
    let message = error.message;
    if (error.conflict) {
      try {
        rows = await store.load();
        message = 'This guest changed on another screen. The latest shared list is shown; review it and try your change again.';
      } catch {
        message = "This guest changed on another screen, but we couldn't reload the list. Your change wasn't saved. Refresh before editing again.";
      }
    }
    if (run !== epoch) return;
    if (field === 'name') {
      const current = rows.find(item => item.id === row.id);
      const matches = current && filteredGuests([current], { query: get('search').value, section: get('section').value, tier: get('tier').value, branch: get('branch').value }).length;
      if (current && !matches) {
        for (const id of ['search', 'section', 'tier', 'branch']) get(id).value = '';
        message += ' Filters cleared so your name draft stays visible.';
      }
    }
    render();
    status(message, true);
  } finally {
    setBusy(false);
    if (run === epoch) {
      const card = [...get('rows').children].find(item => item.dataset.guestId === row.id);
      const target = card ? [...card.querySelectorAll('[data-control]')].find(item => item.dataset.control === control) : null;
      (target || get('result-count')).focus({ preventScroll: true });
    }
  }
}

function syncEditorParty() {
  const people = Number(form.elements.namedItem('people').value);
  get('edit-plus-one').checked = people === 2;
  get('edit-plus-one').disabled = busy || people > 2;
  get('edit-party-summary').textContent = people > 2 ? `${people} people · use the group total below` : `${people} ${people === 1 ? 'person' : 'people'} in this entry`;
}

function openEditor(row = null) {
  if (busy) return;
  editing = row;
  form.reset();
  if (row) {
    const values = { ...row, ...guestNameParts(row), is_child: childCode(row.is_child) };
    for (const key of ['first_name', 'last_name', 'is_child', 'section', 'people', 'tier', 'relationship', 'branch', 'notes']) {
      form.elements.namedItem(key).value = values[key];
    }
  }
  if (!row && get('section').value) form.elements.namedItem('section').value = get('section').value;
  get('edit-group').open = Boolean(row && row.people > 2);
  syncEditorParty();
  get('editor-title').textContent = row ? 'Edit guest' : 'Add a guest';
  get('editor-message').textContent = '';
  get('remove').hidden = !row;
  get('editor').showModal();
  form.elements.namedItem('first_name').focus();
}

async function saveEditor(event) {
  event.preventDefault();
  if (busy) return;
  let changes;
  try { changes = validateGuest(Object.fromEntries(new FormData(form))); }
  catch (error) { get('editor-message').textContent = error.message; return; }
  if (editing) {
    const savedParts = guestNameParts(editing);
    if (Object.keys(savedParts).every(key => (changes[key] ?? '') === savedParts[key].trim())) {
      for (const key of ['name', 'first_name', 'last_name']) delete changes[key];
    }
  }
  setBusy(true);
  get('editor-message').textContent = 'Saving…';
  const run = epoch;
  try {
    const saved = await store.save(editing, changes);
    if (run !== epoch) return;
    rows = editing ? rows.map(row => row.id === saved.id ? saved : row) : [...rows, saved];
    get('editor').close();
    editing = null;
    render();
    status('Saved to your shared list');
  } catch (error) { if (run === epoch) get('editor-message').textContent = error.message; }
  finally { setBusy(false); }
}

get('unlock').addEventListener('submit', async event => {
  event.preventDefault();
  if (busy) return;
  busy = true;
  get('unlock-button').disabled = true;
  get('login-message').textContent = 'Opening your private list…';
  const run = epoch;
  try {
    if (!store) {
      const response = await fetch('/wedding-notebook/assets/guest-config.json', { cache: 'no-store' });
      if (!response.ok) throw new Error('The private list is still being connected. Please try again shortly.');
      store = new GuestStore(await response.json());
    }
    if (run !== epoch) return;
    const activeStore = store;
    await activeStore.unlock(get('password').value);
    const loaded = await activeStore.load();
    if (run !== epoch) { await activeStore.lock(); return; }
    rows = loaded;
    get('password').value = '';
    get('lock').hidden = true;
    get('workspace').hidden = false;
    get('login-message').textContent = '';
    render();
    status('Up to date · changes save for both of you');
    get('add').focus();
  } catch (error) {
    if (run !== epoch) return;
    rows = [];
    get('login-message').textContent = error.message;
    if (store?.session) await store.lock();
  } finally {
    setBusy(false);
    get('unlock-button').disabled = false;
  }
});

async function lockList() {
  if (busy) return;
  epoch += 1;
  get('workspace').hidden = true;
  get('editor').close();
  form.reset();
  editing = null;
  rows = [];
  get('rows').replaceChildren();
  get('totals').replaceChildren();
  get('scenarios').replaceChildren();
  get('branch').replaceChildren(new Option('All branches / groups', ''));
  get('search').value = '';
  get('result-count').textContent = '';
  get('save-status').textContent = '';
  get('lock').hidden = false;
  get('login-message').textContent = 'List locked. Your saved changes are safe.';
  get('password').focus();
  if (store) await store.lock();
}

get('logout').addEventListener('click', lockList);
get('refresh').addEventListener('click', refresh);
get('add').addEventListener('click', () => openEditor());
get('close').addEventListener('click', () => { if (!busy) get('editor').close(); });
get('editor').addEventListener('cancel', event => { if (busy) event.preventDefault(); });
form.addEventListener('submit', saveEditor);
get('edit-plus-one').addEventListener('change', event => {
  form.elements.namedItem('people').value = event.target.checked ? 2 : 1;
  syncEditorParty();
});
form.elements.namedItem('people').addEventListener('input', syncEditorParty);
form.elements.namedItem('people').addEventListener('invalid', () => {
  get('edit-group').open = true;
  get('editor-message').textContent = 'People must be a whole number from 1 to 20.';
});
get('remove').addEventListener('click', async () => {
  if (busy || !editing || !confirm('Remove this entry from the active guest list? It will no longer count toward your headcount.')) return;
  setBusy(true);
  get('editor-message').textContent = 'Removing…';
  const run = epoch;
  try {
    const saved = await store.save(editing, { archived: true });
    if (run !== epoch) return;
    rows = rows.filter(row => row.id !== saved.id);
    editing = null;
    get('editor').close();
    render();
    status('Removed from your shared list');
  } catch (error) { if (run === epoch) get('editor-message').textContent = error.message; }
  finally { setBusy(false); }
});
get('search').addEventListener('input', renderRows);
for (const id of ['section', 'tier', 'branch']) get(id).addEventListener('change', renderRows);
for (const id of ['rate', 'couple', 'capacity']) get(id).addEventListener('input', renderScenarios);

// Never persist private names, notes, passwords, or access tokens in web storage.
// Lock on page exit so a browser Back/BFcache restoration cannot expose the list.
window.addEventListener('pagehide', () => {
  epoch += 1;
  get('workspace').hidden = true;
  get('editor').close();
  form.reset();
  rows = [];
  editing = null;
  store = null;
  get('rows').replaceChildren();
  get('totals').replaceChildren();
  get('scenarios').replaceChildren();
  get('branch').replaceChildren(new Option('All branches / groups', ''));
  get('search').value = '';
  get('result-count').textContent = '';
  get('password').value = '';
  get('save-status').textContent = '';
  get('lock').hidden = false;
});
window.addEventListener('pageshow', event => {
  if (event.persisted) {
    setBusy(false);
    get('unlock-button').disabled = false;
    get('login-message').textContent = 'Please unlock your private list again.';
  }
});
