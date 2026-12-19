import test from 'node:test';
import assert from 'node:assert/strict';
import { headcounts, filteredGuests, lastNameKey, guestNameParts, guestSource, validateGuest } from './static/guest-model.mjs';
import { GuestStore } from './static/guest-api.mjs';

const config = { url: 'https://example-project.supabase.co', key: 'public-test-key', login: 'planner@example.test' };
const guest = (values = {}) => ({ id: 'sample-id', version: 1, section: 'ally', name: 'Example Person', people: 1, tier: '', relationship: '', branch: '', notes: '', ...values });

test('headcounts count people and plus-ones, preserve unassigned, and add the couple once', () => {
  const rows = [guest({ tier: 'A', people: 2 }), guest({ tier: 'B' }), guest({ tier: 'C' }), guest({ people: 3 }), guest({ tier: 'A', archived: true, people: 10 })];
  const result = headcounts(rows, 50, 2, 5);
  assert.equal(result.names, 4);
  assert.equal(result.total, 7);
  assert.equal(result.counts[''].people, 3);
  assert.deepEqual(result.scenarios.map(row => [row.invited, row.expected, row.remaining]), [[4, 3, 1], [5, 4, 0], [6, 4, -1], [9, 6, -4]]);
  assert.equal(headcounts(rows, 100, 0, 5).scenarios[3].expected, 7);
});

test('filters do not merge duplicate first names or count archived entries', () => {
  const rows = [guest({ id: 'first', name: 'Sample', branch: 'West', tier: 'A' }), guest({ id: 'second', name: 'Sample', branch: 'East' }), guest({ id: 'third', name: 'Sample', archived: true })];
  assert.equal(filteredGuests(rows, {}).length, 2);
  assert.deepEqual(filteredGuests(rows, { tier: 'unassigned' }).map(row => row.id), ['second']);
  assert.deepEqual(filteredGuests(rows, { query: ' west ', section: 'ally', tier: 'A' }).map(row => row.id), ['first']);
  assert.equal(filteredGuests(rows, { section: 'friends' }).length, 0);
  assert.equal(rows.length, 3);
});

test('invalid or empty guest records cannot be saved', () => {
  assert.equal(validateGuest(guest({ name: '  Example Person  ', people: '2' })).people, 2);
  for (const values of [{ name: '' }, { people: 0 }, { people: 1.5 }, { people: 21 }, { tier: 'D' }, { section: 'unknown' }, { notes: 'x'.repeat(2001) }]) assert.throws(() => validateGuest(guest(values)));
  assert.throws(() => headcounts([], 101));
});

test('split names and three child states support headcounts by people, not rows', () => {
  const fields = guest({ first_name: ' Example ', last_name: ' Compound Last ', is_child: 'Y', people: 2, section: 'will_family_friends' });
  const row = validateGuest(fields);
  assert.equal(row.name, 'Example Compound Last');
  assert.deepEqual(guestNameParts(row), { first_name: 'Example', last_name: 'Compound Last' });
  assert.deepEqual(guestNameParts(guest()), { first_name: 'Example Person', last_name: '' });
  assert.equal(row.is_child, true);
  const no = validateGuest({ ...fields, first_name: '', is_child: 'N', people: 3 });
  assert.equal(no.is_child, false);
  const unset = validateGuest({ ...fields, is_child: '', people: 4 });
  assert.equal(unset.is_child, null);
  assert.throws(() => validateGuest({ ...fields, first_name: ' ', last_name: ' ' }), /name/);
  assert.throws(() => validateGuest({ ...fields, is_child: 'unknown' }), /Child/);
  const summary = headcounts(filteredGuests([row, no, unset, { ...row, archived: true }], { section: 'will_family_friends' }));
  assert.deepEqual([summary.total, summary.adults, summary.children, summary.childUnset], [9, 7, 2, 1]);
});

test('source tags preserve original provenance after name and section edits, without displaying raw identifiers', () => {
  for (const [source_key, label] of [
    ['workbook:ally:2', 'Original guest list'],
    ['engagement-party-2026:sample', 'Partiful'],
    ['aranda-markup-2026-12-12:sample', 'Aranda family list'],
    ['manual-will-2026-12-12:sample', 'Added in chat'],
    [null, 'Added here'],
    ['unknown:private-identifier', 'Source not recorded'],
  ]) {
    const original = guest({ source_key });
    assert.equal(guestSource(original), label);
    assert.equal(guestSource({ ...original, name: 'Example Newlastname', section: 'friends' }), label);
  }
});

test('unconfigured or non-HTTPS backends fail closed', () => {
  assert.throws(() => new GuestStore({}));
  assert.throws(() => new GuestStore({ ...config, url: 'http://example-project.supabase.co' }));
});

test('the default transport preserves the browser fetch receiver', async (t) => {
  const request = t.mock.method(globalThis, 'fetch', function (url) {
    assert.equal(this, globalThis, 'Browser fetch requires its global receiver');
    return Promise.resolve(Response.json(url.includes('/token?')
      ? { access_token: 'short-lived', refresh_token: 'refresh-test' } : []));
  });
  const store = new GuestStore(config);
  await store.unlock('sample-password');
  assert.deepEqual(await store.load(), []);
  await store.lock();
  assert.equal(request.mock.callCount(), 3);
});

test('the auth password is sent only to auth, never guest reads, and guest fetches are not cached', async () => {
  const calls = [];
  const store = new GuestStore(config, async (url, options) => {
    calls.push({ url, options });
    return Response.json(url.includes('/token?') ? { access_token: 'short-lived', refresh_token: 'refresh-test' } : []);
  });
  await assert.rejects(store.load(), /unlock/);
  await store.unlock('sample-password');
  await store.load();
  assert.equal(calls[0].options.headers.Authorization, undefined);
  assert.equal(JSON.parse(calls[0].options.body).password, 'sample-password');
  assert.equal(calls[1].options.headers.Authorization, 'Bearer short-lived');
  assert.equal(calls[1].options.body, undefined);
  assert.equal(calls[1].options.cache, 'no-store');
  assert.equal(calls[1].options.referrerPolicy, 'no-referrer');
  assert.ok(new URL(calls[1].url).searchParams.get('select').split(',').includes('source_key'));
});

test('stale row revisions never report a successful save', async () => {
  let savedURL;
  const store = new GuestStore(config, async (url) => { savedURL = url; return Response.json([]); });
  store.session = { access_token: 'short-lived' };
  await assert.rejects(store.save(guest({ version: 3 }), { tier: 'A' }), error => error.conflict === true);
  assert.match(savedURL, /id=eq.sample-id&version=eq.3$/);
});

test('name, plus-one and priority edits preserve each other and reject another screen’s stale version', async () => {
  let shared = guest({ tier: 'B', source_key: 'workbook:ally:2', notes: 'Attendance note must stay independent of priority.' });
  const store = new GuestStore(config, async (url, options) => {
    const target = new URL(url);
    assert.equal(options.method, 'PATCH');
    assert.equal(target.searchParams.get('id'), `eq.${shared.id}`);
    if (target.searchParams.get('version') !== `eq.${shared.version}`) return Response.json([]);
    shared = { ...shared, ...JSON.parse(options.body), version: shared.version + 1 };
    return Response.json([shared]);
  });
  store.session = { access_token: 'short-lived' };
  const stale = { ...shared };
  let current = await store.save(shared, { people: 2 });
  assert.equal(current.tier, 'B');
  assert.equal(headcounts([current], 100, 2).scenarios[3].invited, 4);
  current = await store.save(current, { tier: 'A' });
  assert.equal(current.people, 2);
  assert.equal(headcounts([current]).counts.A.people, 2);
  current = await store.save(current, { name: 'Example Newlastname' });
  assert.equal(current.id, stale.id);
  assert.equal(current.source_key, stale.source_key);
  assert.equal(current.people, 2);
  assert.equal(current.tier, 'A');
  assert.equal(current.name, 'Example Newlastname');
  await assert.rejects(store.save(stale, { people: 1 }), error => error.conflict === true);
  assert.equal(shared.people, 2);
  assert.equal(shared.tier, 'A');
  assert.equal(shared.name, 'Example Newlastname');
  current = await store.save(current, { people: 1 });
  assert.equal(current.tier, 'A');
  assert.equal(current.notes, stale.notes);
  assert.equal(headcounts([current], 100, 2).scenarios[3].invited, 3);
});

test('network failures and wrong passwords are explicit, not successful local-only saves', async () => {
  const store = new GuestStore(config, async () => { throw new Error('offline'); });
  store.session = { access_token: 'short-lived' };
  await assert.rejects(store.save(guest(), { tier: 'A' }), /not been saved/);
  const badLogin = new GuestStore(config, async () => Response.json({ error: 'invalid_grant' }, { status: 400 }));
  await assert.rejects(badLogin.unlock('wrong'), /password didn't unlock/);
  assert.equal(badLogin.session, null);
});

test('expired sessions refresh once; Lock clears this session before contacting the server', async () => {
  const calls = [];
  const store = new GuestStore(config, async (url, options) => {
    calls.push({ url, options });
    if (url.includes('/token?')) return Response.json({ access_token: 'renewed', refresh_token: 'next-refresh' });
    if (options.headers.Authorization === 'Bearer expired') return Response.json({}, { status: 401 });
    return Response.json([]);
  });
  store.session = { access_token: 'expired', refresh_token: 'old-refresh' };
  await store.load();
  assert.equal(calls.length, 3);
  assert.equal(calls[2].options.headers.Authorization, 'Bearer renewed');
  const locking = store.lock();
  assert.equal(store.session, null);
  await locking;
  assert.match(calls.at(-1).url, /logout\?scope=local$/);
});

test('filtered guests are ordered by last name, using placeholders and plus-ones sensibly', () => {
  const rows = [
    guest({ id: 'z', name: 'Avery Zeller' }),
    guest({ id: 'fam', name: 'Moss family — guest 2' }),
    guest({ id: 'split', first_name: 'Blair', last_name: 'baker', name: 'Blair baker' }),
    guest({ id: 'plus', name: 'Casey Lund +1' }),
    guest({ id: 'jr', name: 'Drew Kent Jr.' }),
  ];
  assert.deepEqual(filteredGuests(rows, {}).map(row => row.id), ['split', 'jr', 'plus', 'fam', 'z']);
  assert.equal(lastNameKey(guest({ name: 'Solo' })), 'Solo');
  assert.deepEqual(rows.map(row => row.id), ['z', 'fam', 'split', 'plus', 'jr']);
});

test('the unlikely-to-show flag is validated and counted separately from priority', () => {
  assert.equal(validateGuest(guest({ unlikely: 'Y' })).unlikely, true);
  assert.equal(validateGuest(guest({ unlikely: '' })).unlikely, false);
  assert.equal(Object.hasOwn(validateGuest(guest()), 'unlikely'), false);
  assert.throws(() => validateGuest(guest({ unlikely: 'maybe' })), /Unlikely/);
  const summary = headcounts([guest({ tier: 'A', people: 2, unlikely: true }), guest({ tier: 'A' }), guest({ unlikely: true, archived: true })]);
  assert.equal(summary.unlikely, 2);
  assert.equal(summary.counts.A.people, 3);
});

test('scenarios remove flagged guests first, then apply the attendance percentage', () => {
  const rows = [guest({ tier: 'A', people: 10 }), guest({ tier: 'A', people: 4, unlikely: true }), guest({ tier: 'B', people: 2, unlikely: true }), guest({ tier: '', people: 1 })];
  const result = headcounts(rows, 80, 2, 150).scenarios;
  assert.deepEqual(result.map(row => [row.invited, row.unlikely, row.likely, row.expected]), [[16, 4, 12, 10], [18, 6, 12, 10], [18, 6, 12, 10], [19, 6, 13, 11]]);
  assert.equal(result[0].remaining, 134);
});
