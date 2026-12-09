// Run only after the private import. Never prints records, tokens or passwords.
// GUEST_LIST_PASSWORD is supplied through the secret-backed shell environment.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { GuestStore } from './static/guest-api.mjs';

const config = JSON.parse(await readFile(new URL('./static/guest-config.json', import.meta.url), 'utf8'));
const password = process.env.GUEST_LIST_PASSWORD;
if (!password) throw new Error('Provide GUEST_LIST_PASSWORD through the secret-backed environment.');
const first = new GuestStore(config);
const second = new GuestStore(config);
let created;
try {
  const anonymous = await fetch(config.url + '/rest/v1/guests?select=id&limit=1', { headers: { apikey: config.key }, cache: 'no-store' });
  assert.ok([401, 403].includes(anonymous.status), 'Anonymous guest reads must be denied');
  const settingsResponse = await fetch(config.url + '/auth/v1/settings', { headers: { apikey: config.key } });
  assert.ok(settingsResponse.ok, 'Auth settings must be available');
  const settings = await settingsResponse.json();
  assert.ok(settings.disable_signup === true || process.argv.includes('--allow-public-signup'),
    'Public signup must be disabled, or explicitly allowed after verifying unrelated-account RLS isolation');
  await assert.rejects(new GuestStore(config).unlock(password + '-incorrect'), /password didn't unlock/);
  await first.unlock(password);
  await second.unlock(password);
  const initial = await first.load();
  assert.ok(initial.length >= 88, 'The private workbook import must be present');
  assert.ok(initial.every(row => row.id && Number.isInteger(row.version)), 'Every imported row needs an identity and revision');
  const anotherView = await second.load();
  assert.ok(initial.length === anotherView.length && initial.every(row => anotherView.some(other => other.id === row.id)), 'Independent sessions must see the same list');
  console.log('PASS: anonymous and wrong-password access fail; two sessions can read the private import.');
  console.log(settings.disable_signup ? 'Auth signup: disabled.' : 'Auth signup: enabled with explicit approval; unrelated-account RLS isolation must be checked separately.');

  created = await first.save(null, { section: 'friends', name: 'Notebook verification entry', people: 2, tier: '', notes: 'Temporary synthetic verification row; archived after checks.' });
  const stale = (await second.load()).find(row => row.id === created.id);
  assert.ok(stale, 'The second session must see a newly saved row');
  let latest = await first.save(created, { tier: 'A' });
  await assert.rejects(second.save(stale, { tier: 'C' }), error => error.conflict === true);
  let visible = (await second.load()).find(row => row.id === created.id);
  assert.ok(visible.tier === 'A' && visible.version === latest.version, 'A stale save must not overwrite the current priority');
  latest = await second.save(visible, { tier: 'B' });
  visible = (await first.load()).find(row => row.id === created.id);
  assert.ok(visible.tier === 'B' && visible.version === latest.version, 'The refreshed session must save back to the first session');
  await first.lock();
  assert.ok((await second.load()).some(row => row.id === created.id), 'Locking one session must not sign out the other');
  console.log('PASS: shared writes persist; stale writes are rejected; locking one session preserves the other.');
} finally {
  if (created && second.session) {
    const current = (await second.load()).find(row => row.id === created.id);
    if (current) await second.save(current, { archived: true });
  }
  await Promise.all([first.lock(), second.lock()]);
}
