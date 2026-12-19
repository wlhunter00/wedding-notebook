import { childOptions, childValue, unlikelyOptions, unlikelyValue, displayName, guestNameParts, sections, tiers, validateGuest } from './guest-model.mjs';

export const columns = [
  { key: 'first_name', label: 'First', width: 170, max: 160 },
  { key: 'last_name', label: 'Last', width: 170, max: 160 },
  { key: 'is_child', label: 'Child (Y/N)', width: 120, options: childOptions },
  { key: 'section', label: 'List', width: 180, options: sections },
  { key: 'people', label: 'People', width: 150 },
  { key: 'tier', label: 'Priority', width: 180, options: tiers },
  { key: 'unlikely', label: 'Unlikely to come', width: 170, options: unlikelyOptions },
  { key: 'relationship', label: 'Relationship', width: 210, max: 240 },
  { key: 'branch', label: 'Branch / group', width: 200, max: 160 },
  { key: 'notes', label: 'Notes', width: 300, max: 2000 },
];
const keys = columns.map(column => column.key);
const nameKeys = ['first_name', 'last_name'];
const empty = { name: '', first_name: '', last_name: '', is_child: null, section: 'friends', people: 1, tier: '', unlikely: false, relationship: '', branch: '', notes: '' };
const editable = row => ({ ...row, ...guestNameParts(row), is_child: row.is_child ?? null, unlikely: row.unlikely === true });

// Excel/Sheets use quoted TSV for cells with tabs, quotes or line breaks.
export function parseTSV(text) {
  const rows = [[]];
  let cell = '', quoted = false, closed = false;
  const source = String(text).replace(/\r\n?/g, '\n');
  for (let i = 0; i < source.length; i++) {
    const char = source[i];
    if (quoted) {
      if (char === '"' && source[i + 1] === '"') { cell += '"'; i++; }
      else if (char === '"') { quoted = false; closed = true; }
      else cell += char;
    } else if (char === '\t' || char === '\n') {
      rows.at(-1).push(cell); cell = ''; closed = false;
      if (char === '\n') rows.push([]);
    } else if (char === '"' && cell === '' && !closed) quoted = true;
    else {
      if (closed) throw new Error('Paste a tab-separated block from Excel or Google Sheets.');
      cell += char;
    }
  }
  if (quoted) throw new Error('The pasted block has an unfinished quoted cell.');
  rows.at(-1).push(cell);
  if (source.endsWith('\n') && rows.at(-1).length === 1 && rows.at(-1)[0] === '') rows.pop();
  if (!rows.length || rows.some(row => row.length !== rows[0].length)) throw new Error('Paste a rectangular block of cells.');
  if (rows.length * rows[0].length > 5000) throw new Error('Paste at most 5,000 cells at once.');
  return rows;
}

function pasteValue(column, value) {
  if (column.key === 'is_child') return childValue(value.trim().toUpperCase());
  if (column.key === 'unlikely') {
    const text = value.trim().toUpperCase();
    return unlikelyValue(text === 'UNLIKELY TO COME' ? 'Y' : ['-', '—'].includes(text) ? '' : text);
  }
  if (column.options) {
    const text = value.trim().toLocaleLowerCase().replaceAll('’', "'");
    const match = Object.entries(column.options).find(([key, label]) => key.toLowerCase() === text || label.toLowerCase() === text);
    if (match) return match[0];
    if (column.key === 'tier' && ['-', '—'].includes(text)) return '';
    throw new Error(`Choose a valid ${column.label.toLowerCase()} in the pasted block.`);
  }
  return column.key === 'people' ? (value.trim() ? Number(value) : '') : value;
}

export class GuestSheet {
  constructor(rows = []) { this.reset(rows); }
  reset(rows = []) {
    this.entries = new Map(rows.filter(row => !row.archived).map(row => [row.id, { base: editable(row), draft: {}, isNew: false, conflict: null, error: '' }]));
  }
  row(id) {
    const entry = this.entries.get(id);
    if (!entry) return;
    const row = { ...entry.base, ...entry.draft };
    if (nameKeys.some(key => Object.hasOwn(entry.draft, key))) row.name = displayName(row);
    return row;
  }
  rows() { return [...this.entries.keys()].map(id => this.row(id)); }
  savedRows() { return [...this.entries.values()].filter(entry => !entry.isNew).map(entry => entry.conflict ? entry.conflict.latest : entry.base).filter(Boolean); }
  pending() { return [...this.entries].filter(([, entry]) => entry.isNew || Object.keys(entry.draft).length > 0); }
  add(id) { this.entries.set(id, { base: { ...empty, id }, draft: {}, isNew: true, conflict: null, error: '' }); return id; }
  edit(id, key, value) {
    if (!keys.includes(key)) throw new Error('That column is read-only.');
    const entry = this.entries.get(id);
    if (!entry || entry.conflict) throw new Error('Review the changed row before editing it.');
    if (key === 'people' && value !== '') value = Number(value);
    if (key === 'is_child') value = childValue(value);
    if (key === 'unlikely') value = unlikelyValue(value);
    if (value === entry.base[key]) delete entry.draft[key];
    else entry.draft[key] = value;
    entry.error = '';
  }
  revert(id, key) { this.edit(id, key, this.entries.get(id).base[key]); }
  discard() {
    for (const [id, entry] of this.entries) {
      if (entry.isNew) this.entries.delete(id);
      else if (entry.conflict) this.resolve(id, false);
      else { entry.draft = {}; entry.error = ''; }
    }
  }
  paste(ids, startRow, startColumn, matrix) {
    if (startRow + matrix.length > ids.length) throw new Error('Not enough visible rows. Add rows first, then paste again.');
    if (startColumn + matrix[0].length > columns.length) throw new Error('Source is read-only. Paste no farther than Notes.');
    // Validate the entire rectangle before changing even one draft cell.
    const updates = matrix.map((values, offset) => {
      const id = ids[startRow + offset], entry = this.entries.get(id);
      if (entry.conflict) throw new Error('Review changed rows before pasting over them.');
      const changes = Object.fromEntries(values.map((value, index) => {
        const column = columns[startColumn + index];
        return [column.key, pasteValue(column, value)];
      }));
      validateGuest({ ...this.row(id), ...changes });
      return [id, changes];
    });
    for (const [id, changes] of updates) for (const [key, value] of Object.entries(changes)) this.edit(id, key, value);
  }
  prepare() {
    const plan = [];
    for (const [id, entry] of this.pending()) {
      try {
        if (entry.conflict) throw new Error('Review the latest version of this row first.');
        const valid = validateGuest(this.row(id));
        // A stable client-generated UUID makes a retried new row non-duplicating.
        const changes = entry.isNew ? { ...valid, id } : Object.fromEntries(Object.keys(entry.draft).filter(key =>
          (nameKeys.includes(key) ? (valid[key] ?? '') : valid[key]) !== entry.base[key]).map(key => [key, valid[key]]));
        if (!entry.isNew && nameKeys.some(key => Object.hasOwn(changes, key))) {
          for (const key of [...nameKeys, 'name']) changes[key] = valid[key];
        }
        if (Object.keys(changes).length) plan.push({ id, base: entry.isNew ? null : { ...entry.base }, changes });
        else { entry.draft = {}; entry.error = ''; }
      } catch (error) { entry.error = error.message; error.rowId = id; throw error; }
    }
    return plan;
  }
  accept(id, saved) {
    const entry = this.entries.get(id);
    entry.base = editable(saved); entry.draft = {}; entry.isNew = false; entry.conflict = null; entry.error = '';
    if (id !== saved.id) { this.entries.delete(id); this.entries.set(saved.id, entry); }
  }
  conflict(id, latest) {
    const entry = this.entries.get(id);
    entry.conflict = { latest: latest && !latest.archived ? editable(latest) : null };
    entry.error = 'Changed on another screen. Review the latest version below.';
  }
  resolve(id, keep) {
    const entry = this.entries.get(id), latest = entry.conflict?.latest;
    if (!entry.conflict || (keep && !latest)) throw new Error('This entry is no longer active. Discard its draft.');
    if (!latest) { this.entries.delete(id); return; }
    const draft = keep ? entry.draft : {};
    entry.base = latest; entry.draft = {}; entry.conflict = null; entry.error = '';
    for (const [key, value] of Object.entries(draft)) this.edit(id, key, value);
  }
}
