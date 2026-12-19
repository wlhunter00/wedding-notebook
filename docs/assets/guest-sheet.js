import { sections, tiers, childCode, guestSource, filteredGuests, headcounts } from './guest-model.mjs';
import { GuestStore } from './guest-api.mjs';
import { columns, GuestSheet, parseTSV } from './guest-sheet-model.mjs';

const get = id => document.getElementById(`sheet-${id}`);
const gate = id => document.getElementById(`guest-${id}`);
const model = new GuestSheet();
const rowNodes = new Map();
let store = null, busy = false, opened = false, epoch = 0, visibleIds = [], sort = null, resize = null;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function feedback(message, error = false) {
  if (get('status').textContent !== message) get('status').textContent = message;
  get('status').classList.toggle('guest-over', error);
}
function metadata() {
  const pending = model.pending().length;
  for (const el of get('workspace').querySelectorAll('input, select, textarea, button')) {
    el.disabled = busy && el.id !== 'sheet-lock';
  }
  for (const [id, tr] of rowNodes) {
    const row = model.row(id), entry = model.entries.get(id);
    for (const el of tr.querySelectorAll('input, select, textarea')) el.disabled = busy || Boolean(entry.conflict);
    tr.querySelector('[data-plus]').disabled = busy || Boolean(entry.conflict) || Number(row.people) > 2;
  }
  for (const handle of get('head').querySelectorAll('[role=separator]')) handle.tabIndex = busy ? -1 : 0;
  get('save').disabled = busy || !pending;
  get('discard').disabled = busy || !pending;
  get('refresh').disabled = busy || Boolean(pending);
  get('save').textContent = pending ? `Save changes (${pending})` : 'Save changes';
  const summary = headcounts(model.savedRows());
  get('totals').textContent = `Saved list: ${summary.total} people + 2 of you · ${summary.adults} adults · ${summary.children} children · ${summary.childUnset} entries not marked (counted as adults) · A ${summary.counts.A.people} · B ${summary.counts.B.people} · C ${summary.counts.C.people} · Unassigned ${summary.counts[''].people}. Unsaved edits aren't counted yet.`;
  get('count').textContent = `${visibleIds.length} of ${model.entries.size} entries shown · ${pending} unsaved ${pending === 1 ? 'row' : 'rows'} across the whole sheet`;
}
function setBusy(value) { busy = value; metadata(); }
function staged() {
  metadata(); renderReview();
  const count = model.pending().length;
  feedback(count ? `${count} unsaved ${count === 1 ? 'row' : 'rows'} · review highlighted cells, then Save changes.` : 'No unsaved changes.');
}
function control(id, key) { return rowNodes.get(id)?.querySelector(`[data-column="${key}"]`); }
function focusCell(id, key) { control(id, key)?.focus({ preventScroll: false }); }
function cellValue(row, key) { return key === 'is_child' ? childCode(row[key]) : key === 'unlikely' ? (row[key] ? 'Y' : '') : row[key]; }
function syncRow(id) {
  const row = model.row(id), entry = model.entries.get(id), tr = rowNodes.get(id);
  for (const column of columns) {
    const input = control(id, column.key);
    if (document.activeElement !== input) input.value = cellValue(row, column.key);
    input.parentElement.classList.toggle('sheet-dirty', entry.isNew || Object.hasOwn(entry.draft, column.key));
    input.parentElement.classList.toggle('sheet-invalid', Boolean(entry.error));
    input.setAttribute('aria-label', `${column.label} for ${row.name || 'new guest'}`);
  }
  const plus = tr.querySelector('[data-plus]');
  plus.checked = Number(row.people) === 2;
  plus.disabled = busy || Boolean(entry.conflict) || Number(row.people) > 2;
  plus.setAttribute('aria-label', `Include plus-one for ${row.name || 'new guest'}`);
  tr.querySelector('[data-party]').textContent = Number(row.people) > 2 ? 'Group total above' : 'Include +1';
}
function edit(id, key, value) {
  if (busy || !opened) return;
  model.edit(id, key, value); syncRow(id); staged();
}

function renderRows(keepOrder = false) {
  if (!keepOrder) {
    const rows = filteredGuests(model.rows(), { query: get('search').value, section: get('section').value, tier: get('tier').value });
    if (sort) rows.sort((a, b) => {
      const av = sort.key === 'source' ? guestSource(a) : a[sort.key];
      const bv = sort.key === 'source' ? guestSource(b) : b[sort.key];
      return (sort.key === 'people' ? Number(av) - Number(bv) : String(av ?? '').localeCompare(String(bv ?? ''), undefined, { numeric: true })) * sort.direction;
    });
    visibleIds = rows.map(row => row.id);
  }
  rowNodes.clear();
  get('rows').replaceChildren(...visibleIds.map((id, index) => {
    const row = model.row(id), tr = node('tr');
    tr.dataset.rowId = id;
    const number = node('th', String(index + 1), 'sheet-number');
    number.scope = 'row'; tr.append(number); rowNodes.set(id, tr);
    for (const column of columns) {
      const td = node('td', undefined, column.key === 'first_name' ? 'sheet-name' : undefined);
      const input = node(column.options ? 'select' : column.key === 'notes' ? 'textarea' : 'input');
      input.dataset.column = column.key;
      if (column.options) for (const [value, label] of Object.entries(column.options)) input.add(new Option(label, value));
      else if (column.key === 'people') { input.type = 'number'; input.min = '1'; input.max = '20'; input.step = '1'; }
      else { input.maxLength = column.max; input.autocomplete = 'off'; input.spellcheck = false; }
      input.value = cellValue(row, column.key);
      input.addEventListener(column.options ? 'change' : 'input', () => edit(id, column.key, input.value));
      input.addEventListener('focus', () => { if (typeof input.select === 'function' && column.key !== 'notes') input.select(); });
      input.addEventListener('keydown', event => cellKeys(event, id, column.key));
      input.addEventListener('paste', event => paste(event, id, column.key));
      td.append(input);
      if (column.key === 'people') {
        const label = node('label', undefined, 'sheet-plus'), checkbox = node('input');
        checkbox.type = 'checkbox'; checkbox.dataset.plus = '';
        checkbox.addEventListener('change', () => { edit(id, 'people', checkbox.checked ? 2 : 1); control(id, 'people').value = model.row(id).people; });
        const caption = node('span'); caption.dataset.party = '';
        label.append(checkbox, caption); td.append(label);
      }
      tr.append(td);
    }
    tr.append(node('td', guestSource(row), 'sheet-source'));
    syncRow(id);
    return tr;
  }));
  get('empty').hidden = Boolean(visibleIds.length);
  metadata(); renderReview();
}

function cellKeys(event, id, key) {
  if (busy || event.isComposing) return;
  if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') { event.preventDefault(); save(); return; }
  if (event.key === 'Escape') {
    event.preventDefault(); model.revert(id, key); event.target.value = cellValue(model.row(id), key); syncRow(id); staged(); return;
  }
  if (key === 'notes' && event.key === 'Enter' && event.altKey) {
    event.preventDefault(); event.target.setRangeText('\n', event.target.selectionStart, event.target.selectionEnd, 'end'); edit(id, key, event.target.value); return;
  }
  if (event.key === 'Enter' || (['ArrowUp', 'ArrowDown'].includes(event.key) && event.target.tagName !== 'SELECT' && !event.altKey)) {
    event.preventDefault();
    const step = event.key === 'ArrowUp' || (event.key === 'Enter' && event.shiftKey) ? -1 : 1;
    const target = visibleIds[visibleIds.indexOf(id) + step];
    if (target) focusCell(target, key);
  }
}
function paste(event, id, key) {
  const text = event.clipboardData?.getData('text/plain');
  if (busy || !text || (!text.includes('\t') && !text.includes('\n'))) return;
  event.preventDefault();
  try {
    model.paste(visibleIds, visibleIds.indexOf(id), columns.findIndex(column => column.key === key), parseTSV(text));
    renderRows(true); focusCell(id, key); staged();
  } catch (error) { feedback(`Nothing pasted. ${error.message}`, true); }
}

function display(key, value) {
  if (key === 'section') return sections[value];
  if (key === 'tier') return tiers[value];
  return (key === 'is_child' ? childCode(value) : key === 'unlikely' ? (value ? 'Y' : '') : String(value ?? '')) || '(blank)';
}
function renderReview() {
  const errors = [...model.entries].filter(([, entry]) => entry.error || entry.conflict);
  get('review').hidden = !errors.length;
  get('review').replaceChildren(...errors.map(([id, entry]) => {
    const card = node('article');
    card.append(node('h3', model.row(id).name || 'New guest'), node('p', entry.error));
    if (entry.conflict) {
      const latest = entry.conflict.latest;
      if (latest) {
        card.append(node('p', 'Only your highlighted fields will replace the latest values if you keep your edits and save again. Other fields stay as saved by the other person.'));
        const list = node('dl');
        for (const [key, value] of Object.entries(entry.draft)) {
          list.append(node('dt', columns.find(column => column.key === key).label), node('dd', `Latest: ${display(key, latest[key])}\nYour draft: ${display(key, value)}`));
        }
        card.append(list);
        const keep = node('button', 'Keep my edits for review'); keep.type = 'button'; keep.disabled = busy;
        keep.addEventListener('click', () => { model.resolve(id, true); renderRows(); staged(); }); card.append(keep);
      } else card.append(node('p', 'This guest was removed from the active list. Its draft cannot be saved.'));
      const discard = node('button', latest ? 'Use latest saved row' : 'Discard this draft'); discard.type = 'button'; discard.disabled = busy;
      discard.addEventListener('click', () => { model.resolve(id, false); renderRows(); staged(); }); card.append(discard);
    } else {
      const find = node('button', 'Go to this row'); find.type = 'button'; find.disabled = busy;
      find.addEventListener('click', () => { clearFilters(); renderRows(); focusCell(id, 'first_name'); }); card.append(find);
    }
    return card;
  }));
}

async function save() {
  if (busy || !opened) return;
  let plan;
  try { plan = model.prepare(); }
  catch (error) { renderRows(true); feedback(error.message, true); get('review').scrollIntoView({ block: 'nearest' }); return; }
  if (!plan.length) { renderRows(); feedback('No unsaved changes.'); return; }
  setBusy(true); renderReview();
  const run = epoch, activeStore = store;
  let saved = 0;
  for (const [index, item] of plan.entries()) {
    if (run !== epoch) return;
    feedback(`Saving row ${index + 1} of ${plan.length}…`);
    try {
      const result = await activeStore.save(item.base, item.changes);
      if (run !== epoch) return;
      model.accept(item.id, result); saved++;
    } catch (error) {
      if (run !== epoch) return;
      model.entries.get(item.id).error = error.message;
      // Reload only for reconciliation, never silently retry against a new version.
      if (error.conflict || !item.base) {
        try {
          const latest = (await activeStore.load()).find(row => row.id === item.id);
          if (run !== epoch) return;
          if (error.conflict) model.conflict(item.id, latest);
          else if (latest) {
            if (columns.every(column => latest[column.key] === item.changes[column.key])) { model.accept(item.id, latest); saved++; }
            else model.conflict(item.id, latest);
          }
        } catch { /* Draft and its original revision stay available for retry. */ }
      }
    }
  }
  if (run !== epoch) return;
  busy = false; renderRows();
  const pending = model.pending().length;
  feedback(pending ? `${saved} of ${plan.length} rows saved. ${pending} draft rows still need attention below; they have not been saved by this action.` : `${saved} ${saved === 1 ? 'row' : 'rows'} saved to your shared guest list.`, Boolean(pending));
  (pending ? get('review') : get('status')).scrollIntoView({ block: 'nearest' });
  get('status').focus({ preventScroll: true });
}

function clearFilters() { for (const id of ['search', 'section', 'tier']) get(id).value = ''; }
async function refresh() {
  if (busy || model.pending().length || !opened) return;
  const run = epoch; setBusy(true); feedback('Checking the shared list…');
  try { const rows = await store.load(); if (run !== epoch) return; model.reset(rows); renderRows(); feedback('Up to date.'); }
  catch (error) { if (run === epoch) feedback(error.message, true); }
  finally { if (run === epoch) setBusy(false); }
}
function clearPrivate() {
  epoch++; opened = false; busy = false; resize?.abort(); resize = null;
  model.reset(); visibleIds = []; rowNodes.clear();
  get('rows').replaceChildren(); get('review').replaceChildren(); get('review').hidden = true;
  for (const id of ['status', 'totals', 'count']) get(id).textContent = '';
  clearFilters(); gate('password').value = ''; gate('login-message').textContent = '';
  get('workspace').hidden = true; gate('lock').hidden = false; gate('unlock-button').disabled = false;
  store = null;
}
async function lock() {
  if (model.pending().length && !confirm('Lock the list and clear this page’s drafts? Saved changes stay.')) return;
  const activeStore = store; clearPrivate(); gate('password').focus();
  if (activeStore) await activeStore.lock();
}
gate('unlock').addEventListener('submit', async event => {
  event.preventDefault(); if (busy) return;
  busy = true; gate('unlock-button').disabled = true; gate('login-message').textContent = 'Opening your private list…';
  const run = epoch;
  let activeStore;
  try {
    const response = await fetch('/wedding-notebook/assets/guest-config.json', { cache: 'no-store' });
    if (!response.ok) throw new Error('The private list is still being connected. Please try again shortly.');
    const config = await response.json(); if (run !== epoch) return;
    activeStore = new GuestStore(config); await activeStore.unlock(gate('password').value);
    if (run !== epoch) { await activeStore.lock(); return; }
    const rows = await activeStore.load();
    if (run !== epoch) { await activeStore.lock(); return; }
    store = activeStore; model.reset(rows); opened = true; busy = false;
    gate('password').value = ''; gate('login-message').textContent = ''; gate('lock').hidden = true; get('workspace').hidden = false;
    renderRows(); feedback('Up to date · edit cells, then Save changes.');
    (visibleIds.length ? control(visibleIds[0], 'first_name') : get('add')).focus({ preventScroll: true });
  } catch (error) {
    if (activeStore?.session) await activeStore.lock();
    if (run === epoch) gate('login-message').textContent = error.message;
  } finally { if (run === epoch) { busy = false; gate('unlock-button').disabled = false; } }
});

get('save').addEventListener('click', save);
get('refresh').addEventListener('click', refresh);
get('lock').addEventListener('click', lock);
get('discard').addEventListener('click', () => {
  if (busy || !confirm('Discard all unsaved edits on this page? Saved changes stay.')) return;
  model.discard(); renderRows(); feedback('Unsaved edits discarded.');
});
get('add').addEventListener('click', () => {
  if (busy) return;
  clearFilters(); sort = null; syncHeadings();
  const id = model.add(crypto.randomUUID()); renderRows(); focusCell(id, 'first_name'); staged();
});
for (const id of ['search', 'section', 'tier']) get(id).addEventListener(id === 'search' ? 'input' : 'change', () => { if (!busy) renderRows(); });
window.addEventListener('beforeunload', event => { if (opened && model.pending().length) { event.preventDefault(); event.returnValue = ''; } });
window.addEventListener('pagehide', clearPrivate);
window.addEventListener('pageshow', event => { if (event.persisted) { clearPrivate(); gate('login-message').textContent = 'Please unlock your private list again.'; } });

// Layout only; never store private data or credentials in browser storage.
const headerColumns = [...columns, { key: 'source', label: 'Source · read-only', width: 180 }];
const widths = headerColumns.map(column => column.width);
function dimensions() {
  [...get('columns').children].slice(1).forEach((col, index) => { col.style.width = `${widths[index]}px`; });
  const numberWidth = parseInt(getComputedStyle(document.getElementById('guest-app')).getPropertyValue('--sheet-number'), 10);
  get('columns').firstElementChild.style.width = `${numberWidth}px`;
  get('table').style.width = `${widths.reduce((sum, width) => sum + width, numberWidth)}px`;
}
function syncHeadings() {
  for (const th of get('head').querySelectorAll('[data-sort]')) {
    th.setAttribute('aria-sort', sort?.key === th.dataset.sort ? (sort.direction === 1 ? 'ascending' : 'descending') : 'none');
    const column = headerColumns.find(item => item.key === th.dataset.sort);
    th.querySelector('button').textContent = column.label + (sort?.key === column.key ? (sort.direction === 1 ? ' ↑' : ' ↓') : '');
  }
}
get('columns').append(node('col'));
get('head').append(node('th', '#', 'sheet-number'));
headerColumns.forEach((column, index) => {
  get('columns').append(node('col'));
  const th = node('th', undefined, column.key === 'first_name' ? 'sheet-name' : undefined); th.scope = 'col'; th.dataset.sort = column.key;
  const button = node('button', column.label, 'sheet-sort'); button.type = 'button';
  button.addEventListener('click', () => { if (busy) return; sort = { key: column.key, direction: sort?.key === column.key ? -sort.direction : 1 }; syncHeadings(); renderRows(); });
  const handle = node('span', undefined, 'sheet-resize'); handle.tabIndex = 0; handle.setAttribute('role', 'separator'); handle.setAttribute('aria-orientation', 'vertical'); handle.setAttribute('aria-label', `Resize ${column.label} column`);
  handle.setAttribute('aria-valuemin', '120'); handle.setAttribute('aria-valuemax', '700'); handle.setAttribute('aria-valuenow', String(widths[index]));
  const changeWidth = value => { widths[index] = Math.max(120, Math.min(700, value)); dimensions(); handle.setAttribute('aria-valuenow', String(widths[index])); };
  handle.addEventListener('keydown', event => { if (!busy && ['ArrowLeft', 'ArrowRight', 'Home'].includes(event.key)) { event.preventDefault(); changeWidth(event.key === 'Home' ? column.width : widths[index] + (event.key === 'ArrowLeft' ? -10 : 10)); } });
  handle.addEventListener('pointerdown', event => {
    if (busy || event.button !== 0) return;
    event.preventDefault(); resize?.abort(); resize = new AbortController();
    const start = event.clientX, width = widths[index];
    handle.setPointerCapture(event.pointerId);
    handle.addEventListener('pointermove', move => changeWidth(width + move.clientX - start), { signal: resize.signal });
    const stop = () => { resize?.abort(); resize = null; };
    handle.addEventListener('pointerup', stop, { signal: resize.signal }); handle.addEventListener('pointercancel', stop, { signal: resize.signal });
  });
  th.append(button, handle); get('head').append(th);
});
dimensions(); syncHeadings(); window.addEventListener('resize', dimensions);
