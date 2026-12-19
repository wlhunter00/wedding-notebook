import test from 'node:test';
import assert from 'node:assert/strict';
import { GuestSheet, parseTSV } from './static/guest-sheet-model.mjs';
import { headcounts } from './static/guest-model.mjs';

const guest = (id, overrides = {}) => ({ id, version: 1, name: `Example ${id}`, section: 'friends', people: 1, tier: '', relationship: '', branch: '', notes: '', source_key: `workbook:example:${id}`, archived: false, ...overrides });

test('staging multiple fields does not change saved headcounts or import metadata', () => {
  const sheet = new GuestSheet([guest('one', { notes: 'Keep this note.' })]);
  sheet.edit('one', 'first_name', 'Example'); sheet.edit('one', 'last_name', 'Lastname'); sheet.edit('one', 'people', '2'); sheet.edit('one', 'tier', 'B');
  assert.equal(headcounts(sheet.savedRows()).total, 1);
  const [write] = sheet.prepare();
  assert.deepEqual(write.changes, { first_name: 'Example', last_name: 'Lastname', name: 'Example Lastname', people: 2, tier: 'B' });
  assert.equal(write.base.version, 1);
  assert.equal(sheet.row('one').source_key, 'workbook:example:one');
  assert.equal(sheet.row('one').notes, 'Keep this note.');
  sheet.accept('one', { ...sheet.row('one'), version: 2 });
  assert.equal(headcounts(sheet.savedRows()).total, 2); assert.equal(sheet.pending().length, 0);
});

test('only known editable fields can be staged; group counts survive unrelated edits', () => {
  const sheet = new GuestSheet([guest('group', { people: 9 })]);
  for (const field of ['source_key', 'id', 'version', 'owner_id', 'archived']) assert.throws(() => sheet.edit('group', field, 'unsafe'), /read-only/);
  sheet.edit('group', 'first_name', 'Example household');
  assert.equal(sheet.row('group').people, 9);
  assert.deepEqual(sheet.prepare()[0].changes, { first_name: 'Example household', last_name: null, name: 'Example household' });
});

test('saving an edited field does not normalize untouched imported text', () => {
  const base = guest('one', { name: ' Example Person ', relationship: ' Family ', branch: ' Group ', notes: '\n Keep spacing. \n' });
  const sheet = new GuestSheet([base]);
  sheet.edit('one', 'tier', 'B');
  assert.deepEqual(sheet.prepare()[0].changes, { tier: 'B' });
  sheet.conflict('one', { ...base, notes: '\n Updated elsewhere. \n', version: 2 });
  sheet.resolve('one', true);
  assert.deepEqual(sheet.prepare()[0].changes, { tier: 'B' });
  assert.equal(sheet.row('one').notes, '\n Updated elsewhere. \n');
  sheet.edit('one', 'first_name', '  Example Lastname  ');
  assert.deepEqual(sheet.prepare()[0].changes, { first_name: 'Example Lastname', last_name: null, name: 'Example Lastname', tier: 'B' });
});

test('quoted TSV preserves multiline notes, literal tabs and quotes', () => {
  assert.deepEqual(parseTSV('Example\t"Two lines\nwith a ""quote"" and\ttab"\r\nSecond\tPlain\r\n'), [['Example', 'Two lines\nwith a "quote" and\ttab'], ['Second', 'Plain']]);
  assert.deepEqual(parseTSV('A\t\r\nB\t\r\n'), [['A', ''], ['B', '']]);
  assert.throws(() => parseTSV('"unfinished'), /unfinished/);
  assert.throws(() => parseTSV('A\tB\nC'), /rectangular/);
});

test('paste follows the current visible order and keeps separate same-named people', () => {
  const sheet = new GuestSheet([guest('one'), guest('two'), guest('three')]);
  sheet.paste(['three', 'one'], 0, 0, parseTSV("Example\tLastname\tY\tWill family friends\t2\tB\nExample\tLastname\tN\tally\t4\tUnassigned"));
  assert.equal(sheet.row('three').section, 'will_family_friends'); assert.equal(sheet.row('three').people, 2);
  assert.equal(sheet.row('one').section, 'ally'); assert.equal(sheet.row('one').people, 4);
  assert.equal(sheet.row('three').is_child, true); assert.equal(sheet.row('one').is_child, false);
  assert.equal(sheet.row('two').people, 1); assert.equal(sheet.entries.size, 3);
  assert.equal(sheet.pending().length, 2);
});

test('a pasted single Notes column assigns each unquoted line to its own guest', () => {
  const sheet = new GuestSheet([guest('one'), guest('two')]);
  sheet.paste(['one', 'two'], 0, 9, parseTSV('First guest note\r\nSecond guest note\r\n'));
  assert.equal(sheet.row('one').notes, 'First guest note');
  assert.equal(sheet.row('two').notes, 'Second guest note');
  sheet.paste(['one', 'two'], 0, 9, parseTSV('"One guest\nwith two lines"'));
  assert.equal(sheet.row('one').notes, 'One guest\nwith two lines');
  assert.equal(sheet.row('two').notes, 'Second guest note');
});

test('invalid, overflowing and source-overwriting paste leaves every draft unchanged', () => {
  const sheet = new GuestSheet([guest('one'), guest('two')]);
  sheet.edit('one', 'notes', 'Existing draft');
  const before = JSON.stringify(sheet.rows());
  for (const matrix of [parseTSV('2\tA\n0\tB'), parseTSV('2\tA\n1.5\tB'), parseTSV('2\tA\n3\tD')]) {
    assert.throws(() => sheet.paste(['one', 'two'], 0, 4, matrix));
    assert.equal(JSON.stringify(sheet.rows()), before);
  }
  assert.throws(() => sheet.paste(['one'], 0, 4, [['2'], ['2']]), /visible rows/);
  assert.throws(() => sheet.paste(['one'], 0, 9, [['note', 'raw-key']]), /read-only/);
  assert.throws(() => sheet.paste(['one', 'two'], 0, 2, [['Y'], ['maybe']]), /Child/);
  assert.equal(JSON.stringify(sheet.rows()), before);
});

test('all drafts validate before a save plan is returned', () => {
  const sheet = new GuestSheet([guest('one'), guest('two')]);
  sheet.edit('one', 'people', 2); sheet.edit('two', 'first_name', ' ');
  assert.throws(() => sheet.prepare(), /name/);
  assert.equal(sheet.pending().length, 2);
  assert.equal(headcounts(sheet.savedRows()).total, 2);
  for (const count of ['', '0', '21', '1.5']) {
    sheet.edit('two', 'first_name', 'Example Valid'); sheet.edit('two', 'people', count);
    assert.throws(() => sheet.prepare(), /whole number/);
  }
});

test('a conflict cannot silently rebase a draft, and keeping edits changes only edited fields', () => {
  const sheet = new GuestSheet([guest('one', { tier: 'A', people: 2 })]);
  sheet.edit('one', 'tier', 'B');
  const latest = guest('one', { version: 3, name: 'Example Sharedlastname', people: 4, notes: 'A newer shared note.', tier: 'C' });
  sheet.conflict('one', latest);
  assert.throws(() => sheet.prepare(), /Review/);
  assert.throws(() => sheet.edit('one', 'first_name', 'Discarded'), /Review/);
  assert.equal(sheet.row('one').tier, 'B');
  sheet.resolve('one', true);
  const [write] = sheet.prepare();
  assert.deepEqual(write.changes, { tier: 'B' }); assert.equal(write.base.version, 3);
  assert.equal(sheet.row('one').people, 4); assert.equal(sheet.row('one').name, latest.name); assert.equal(sheet.row('one').notes, latest.notes);
});

test('use-latest and archived-row conflicts discard drafts without resurrecting guests', () => {
  const sheet = new GuestSheet([guest('one'), guest('two')]);
  sheet.edit('one', 'tier', 'A'); sheet.conflict('one', guest('one', { version: 2, tier: 'B' }));
  sheet.resolve('one', false); assert.equal(sheet.row('one').tier, 'B');
  sheet.edit('two', 'tier', 'A'); sheet.conflict('two', undefined);
  assert.throws(() => sheet.resolve('two', true), /no longer active/);
  sheet.resolve('two', false); assert.equal(sheet.entries.size, 1); assert.equal(sheet.pending().length, 0);
});

test('partial save success clears only accepted rows; Escape and discard restore the rest', () => {
  const sheet = new GuestSheet([guest('one'), guest('two')]);
  sheet.edit('one', 'tier', 'A'); sheet.edit('two', 'tier', 'B'); sheet.edit('two', 'notes', 'Draft note');
  sheet.accept('one', guest('one', { tier: 'A', version: 2 }));
  assert.equal(sheet.pending().length, 1);
  sheet.revert('two', 'notes'); assert.equal(sheet.row('two').notes, ''); assert.equal(sheet.row('two').tier, 'B');
  sheet.discard(); assert.equal(sheet.row('one').tier, 'A'); assert.equal(sheet.row('two').tier, '');
});

test('new-row saves reuse one UUID and do not add a second row after acceptance', () => {
  const sheet = new GuestSheet([guest('one')]);
  sheet.add('ec0c77bf-4267-4a80-9bec-3bcfe7b1ec84');
  const id = [...sheet.entries.keys()][1]; sheet.edit(id, 'first_name', 'Example Newguest');
  const [first] = sheet.prepare(), [retry] = sheet.prepare();
  assert.equal(first.base, null); assert.equal(first.changes.id, retry.changes.id);
  assert.equal(Object.hasOwn(first.changes, 'source_key'), false);
  sheet.accept(id, { ...first.changes, version: 1, source_key: null });
  assert.equal(sheet.entries.size, 2); assert.equal(sheet.pending().length, 0);
  sheet.add('unused'); sheet.discard(); assert.equal(sheet.entries.size, 2);
});

test('adding a last name preserves the unsplit legacy name and child can be cleared', () => {
  const sheet = new GuestSheet([guest('one', { name: 'Example legacy', is_child: false })]);
  sheet.edit('one', 'last_name', 'New');
  sheet.edit('one', 'is_child', '');
  assert.equal(sheet.row('one').name, 'Example legacy New');
  assert.equal(sheet.savedRows()[0].name, 'Example legacy');
  assert.deepEqual(sheet.prepare()[0].changes, { first_name: 'Example legacy', last_name: 'New', name: 'Example legacy New', is_child: null });
});

test('the unlikely-to-come column stages a boolean and pastes Y, the label or blank', () => {
  const sheet = new GuestSheet([guest('one'), guest('two', { unlikely: true })]);
  assert.equal(sheet.row('one').unlikely, false);
  sheet.edit('one', 'unlikely', 'Y');
  assert.deepEqual(sheet.prepare()[0].changes, { unlikely: true });
  sheet.edit('one', 'unlikely', '');
  assert.equal(sheet.pending().length, 0);
  sheet.paste(['one', 'two'], 0, 5, parseTSV('A\tUnlikely to come\nB\t'));
  assert.equal(sheet.row('one').unlikely, true); assert.equal(sheet.row('two').unlikely, false);
  assert.equal(sheet.row('one').tier, 'A');
  assert.throws(() => sheet.paste(['one'], 0, 6, [['maybe']]), /Unlikely/);
});
