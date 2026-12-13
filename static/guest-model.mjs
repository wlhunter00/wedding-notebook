export const sections = { ally: "Ally's family", will: "Will's family", friends: "Friends" };
export const tiers = { "": "Unassigned", A: "A · Must have", B: "B · Really want", C: "C · If there's room" };

// Original import provenance stays independent of a guest's current list/name.
// Never display raw source keys: they can contain names or internal identifiers.
export function guestSource(row) {
  const key = String(row.source_key ?? '');
  if (key.startsWith('engagement-party-2026:')) return 'Partiful';
  if (key.startsWith('workbook:')) return 'Original guest list';
  if (/^aranda-markup-\d{4}-\d{2}-\d{2}:/.test(key)) return 'Aranda family list';
  if (/^manual-will-\d{4}-\d{2}-\d{2}:/.test(key)) return 'Added in chat';
  return key ? 'Source not recorded' : 'Added here';
}

export function validateGuest(values) {
  const out = {};
  for (const [key, max] of Object.entries({ name: 160, relationship: 240, branch: 160, notes: 2000 })) {
    out[key] = String(values[key] ?? "").trim();
    if (out[key].length > max) throw new Error(`${key} is too long.`);
  }
  if (!out.name) throw new Error("Please add a name.");
  out.section = values.section;
  out.tier = values.tier;
  out.people = Number(values.people);
  if (!Object.hasOwn(sections, out.section)) throw new Error("Choose a list.");
  if (!Object.hasOwn(tiers, out.tier)) throw new Error("Choose A, B, C, or Unassigned.");
  if (!Number.isInteger(out.people) || out.people < 1 || out.people > 20) throw new Error("People must be a whole number from 1 to 20.");
  return out;
}

export function filteredGuests(rows, filters) {
  const query = (filters.query || "").trim().toLocaleLowerCase();
  return rows.filter(row => !row.archived &&
    (!filters.section || row.section === filters.section) &&
    (!filters.tier || row.tier === (filters.tier === "unassigned" ? "" : filters.tier)) &&
    (!filters.branch || row.branch === filters.branch) &&
    (!query || [row.name, row.relationship, row.branch, row.notes].join(" ").toLocaleLowerCase().includes(query)));
}

export function headcounts(rows, rate = 85, couple = 2, capacity = 150) {
  if (![rate, couple, capacity].every(Number.isFinite) || rate < 0 || rate > 100 || !Number.isInteger(couple) || couple < 0 || couple > 2 || !Number.isInteger(capacity) || capacity < 1) throw new Error("Check the headcount assumptions.");
  const counts = Object.fromEntries(Object.keys(tiers).map(tier => [tier, { names: 0, people: 0 }]));
  for (const row of rows.filter(row => !row.archived)) {
    if (!counts[row.tier]) throw new Error("Unknown priority in the saved list.");
    counts[row.tier].names += 1;
    counts[row.tier].people += Number(row.people);
  }
  const total = Object.values(counts).reduce((sum, item) => sum + item.people, 0);
  const scenarios = [
    ["A only", counts.A.people],
    ["A + B", counts.A.people + counts.B.people],
    ["A + B + C", counts.A.people + counts.B.people + counts.C.people],
    ["Everyone, including unassigned", total],
  ].map(([label, people]) => ({ label, invited: people + couple, expected: Math.round(people * rate / 100) + couple, remaining: capacity - people - couple }));
  return { counts, total, names: rows.filter(row => !row.archived).length, scenarios };
}
