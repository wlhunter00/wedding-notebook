export const sections = { ally: "Ally's family", will: "Will's family", will_family_friends: "Will family friends", friends: "Friends" };
export const tiers = { "": "Unassigned", A: "A · Must have", B: "B · Really want", C: "C · If there's room" };
export const childOptions = { "": "—", Y: "Y", N: "N" };

export function guestNameParts(row) {
  return {
    first_name: row.first_name ?? (row.last_name == null ? row.name ?? "" : ""),
    last_name: row.last_name ?? "",
  };
}

export function displayName({ first_name, last_name }) {
  return [first_name, last_name].map(value => String(value ?? "").trim()).filter(Boolean).join(" ");
}

export function childValue(value) {
  if (value === true || value === "Y") return true;
  if (value === false || value === "N") return false;
  if (value == null || value === "") return null;
  throw new Error("Choose Y, N, or leave Child blank.");
}

// "Don't think they'd show up": an attendance guess, separate from A/B/C priority.
export const unlikelyOptions = { "": "—", Y: "Unlikely to come" };

export function unlikelyValue(value) {
  if (value === true || value === "Y") return true;
  if (value === false || value == null || value === "" || value === "N") return false;
  throw new Error("Choose Y or leave Unlikely blank.");
}

export function childCode(value) {
  return value == null ? "" : value ? "Y" : "N";
}

export function validateGuestName(values) {
  const first_name = String(values.first_name ?? "").trim() || null;
  const last_name = String(values.last_name ?? "").trim() || null;
  const name = displayName({ first_name, last_name });
  if (!name) throw new Error("Please add a name.");
  if (name.length > 160) throw new Error("Name is too long.");
  return { first_name, last_name, name };
}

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
  for (const [key, max] of Object.entries({ relationship: 240, branch: 160, notes: 2000 })) {
    out[key] = String(values[key] ?? "").trim();
    if (out[key].length > max) throw new Error(`${key} is too long.`);
  }
  if (Object.hasOwn(values, "first_name") || Object.hasOwn(values, "last_name")) Object.assign(out, validateGuestName(values));
  else out.name = validateGuestName({ first_name: values.name }).name;
  if (Object.hasOwn(values, "is_child")) out.is_child = childValue(values.is_child);
  if (Object.hasOwn(values, "unlikely")) out.unlikely = unlikelyValue(values.unlikely);
  out.section = values.section;
  out.tier = values.tier;
  out.people = Number(values.people);
  if (!Object.hasOwn(sections, out.section)) throw new Error("Choose a list.");
  if (!Object.hasOwn(tiers, out.tier)) throw new Error("Choose A, B, C, or Unassigned.");
  if (!Number.isInteger(out.people) || out.people < 1 || out.people > 20) throw new Error("People must be a whole number from 1 to 20.");
  return out;
}

const suffixes = /^(jr\.?|sr\.?|ii|iii|iv)$/i;
const collate = { sensitivity: "base", numeric: true };

// Rows without a saved last name fall back to the display name: "X family — guest 3"
// sorts under X, and trailing "+1" or suffixes are ignored.
export function lastNameKey(row) {
  const last = String(row.last_name ?? "").trim();
  if (last) return last;
  const base = String(row.name ?? "").split(" — ")[0].replace(/\([^)]*\)/g, " ").replace(/\s*\+\s*\d*\s*$/, "").trim();
  const family = base.match(/(\S+)\s+family\b/i);
  if (family) return family[1];
  return base.split(/\s+/).filter(word => word && !suffixes.test(word)).at(-1) ?? "";
}

export function compareByLastName(a, b) {
  return lastNameKey(a).localeCompare(lastNameKey(b), undefined, collate) ||
    String(guestNameParts(a).first_name).localeCompare(String(guestNameParts(b).first_name), undefined, collate) ||
    String(a.name ?? "").localeCompare(String(b.name ?? ""), undefined, collate);
}

export function filteredGuests(rows, filters) {
  const query = (filters.query || "").trim().toLocaleLowerCase();
  return rows.filter(row => !row.archived &&
    (!filters.section || row.section === filters.section) &&
    (!filters.tier || row.tier === (filters.tier === "unassigned" ? "" : filters.tier)) &&
    (!filters.branch || row.branch === filters.branch) &&
    (!query || [row.name, row.relationship, row.branch, row.notes].join(" ").toLocaleLowerCase().includes(query))).sort(compareByLastName);
}

export function headcounts(rows, rate = 85, couple = 2, capacity = 150) {
  if (![rate, couple, capacity].every(Number.isFinite) || rate < 0 || rate > 100 || !Number.isInteger(couple) || couple < 0 || couple > 2 || !Number.isInteger(capacity) || capacity < 1) throw new Error("Check the headcount assumptions.");
  const counts = Object.fromEntries(Object.keys(tiers).map(tier => [tier, { names: 0, people: 0, unlikely: 0 }]));
  const active = rows.filter(row => !row.archived);
  let children = 0, childUnset = 0, unlikely = 0;
  for (const row of active) {
    if (!counts[row.tier]) throw new Error("Unknown priority in the saved list.");
    counts[row.tier].names += 1;
    counts[row.tier].people += Number(row.people);
    if (row.is_child === true) children += Number(row.people);
    if (row.is_child == null) childUnset += 1;
    if (row.unlikely === true) { unlikely += Number(row.people); counts[row.tier].unlikely += Number(row.people); }
  }
  const total = Object.values(counts).reduce((sum, item) => sum + item.people, 0);
  // Flagged "don't think they'd show up" people come out first; the percentage applies to who is left.
  const scenarios = [
    ["A only", ["A"]],
    ["A + B", ["A", "B"]],
    ["A + B + C", ["A", "B", "C"]],
    ["Everyone, including unassigned", Object.keys(counts)],
  ].map(([label, keys]) => {
    const people = keys.reduce((sum, key) => sum + counts[key].people, 0);
    const flagged = keys.reduce((sum, key) => sum + counts[key].unlikely, 0);
    return { label, invited: people + couple, unlikely: flagged, likely: people - flagged + couple, expected: Math.round((people - flagged) * rate / 100) + couple, remaining: capacity - people - couple };
  });
  return { counts, total, names: active.length, adults: total - children, children, childUnset, unlikely, scenarios };
}
