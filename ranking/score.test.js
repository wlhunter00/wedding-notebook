const assert = require("node:assert/strict");
const { test } = require("node:test");
const { keys, presets, score, rank, suggestWeights, restoreExcludedRegions } = require("./score");

const one = (key, value = 10) => Object.fromEntries(keys.map(k => [k, k === key ? value : 0]));
const settings = { guests: 150, budget: 100000, hardFilter: true, weights: presets.Balanced };
const local = {
  id: "local", name: "Local", region: "Northeast", travel: { category: "drive" },
  dna: { gardens: 1 }, fit: { 150: "fits", 250: "no-fit" },
  costs: { 150: { low: 60000, middle: 80000, high: 110000 } },
};
const distant = {
  id: "distant", name: "Distant", region: "Italy", travel: { category: "international" },
  dna: { gardens: 0 }, fit: { 150: "conditional", 250: null },
  costs: { 150: { low: 120000, high: 130000, complete: false } },
};

test("adjusted middle and range midpoint give the capped budget ratio", () => {
  assert.equal(score(local, { ...settings, weights: one("cost") }).total, 100);
  assert.equal(score(distant, { ...settings, weights: one("cost") }).total, 80);
  assert.equal(score(local, { ...settings, budget: 40000, weights: one("cost") }).total, 50);
});

test("unknown is distinct from known non-fit, on display and in points", () => {
  const input = { ...settings, guests: 250, weights: one("capacity") };
  assert.equal(score(local, input).total, 0);
  const result = score(distant, input);
  assert.equal(result.total, 25);
  assert.equal(result.breakdown.find(({key}) => key === "capacity").rating, null);
  assert.ok(Math.abs(score(distant, { ...settings, weights: one("capacity") }).total - 55) < 1e-10);
});

test("capacity and region filters act before ranking", () => {
  const ids = result => result.map(({venue}) => venue.id);
  assert.deepEqual(ids(rank([distant, local], settings)), ["local", "distant"]);
  assert.deepEqual(ids(rank([distant, local], { ...settings, guests: 250 })), ["distant"]);
  assert.deepEqual(ids(rank([distant, local], { ...settings, guests: 250, hardFilter: false, excludedRegions: ["Italy"] })), ["local"]);
});

test("saved Catskills exclusions survive the region rename without restoring removed regions", () => {
  const regions = ["Catskills", "Italy", "Northeast"];
  for (const saved of [["Catskills / Greene County", "Italy", "Removed"], ["Catskills", "Italy"]]) {
    const excludedRegions = restoreExcludedRegions(saved, regions);
    assert.deepEqual(excludedRegions, ["Catskills", "Italy"]);
    const catskills = { ...local, id: "gather-greene", region: "Catskills" };
    assert.deepEqual(rank([catskills, local, distant], { ...settings, excludedRegions }).map(({venue}) => venue.id), ["local"]);
  }
  assert.deepEqual(restoreExcludedRegions(null, regions), []);
  assert.deepEqual(restoreExcludedRegions("Catskills", regions), []);
  assert.deepEqual(restoreExcludedRegions(["Italy"], regions), ["Italy"]);
});

test("breakdown adds to the normalized score and all-zero weights produce zero", () => {
  const result = score(local, settings);
  assert.equal(result.total, result.breakdown.reduce((sum, item) => sum + item.points, 0));
  assert.equal(result.total, score(local, {
    ...settings, weights: Object.fromEntries(keys.map(key => [key, settings.weights[key] * 2])),
  }).total);
  assert.equal(score(local, { ...settings, weights: one("cost", 0) }).total, 0);
});

test("calibration favors known differences and does not change starting weights", () => {
  const original = { ...settings.weights };
  assert.equal(suggestWeights([local, distant], settings, { local: 1 }), null);
  const { weights } = suggestWeights([local, distant], settings, { local: 1, distant: -1 });
  assert.equal(weights.gardens, original.gardens + 4);
  assert.equal(weights.travel, original.travel + 3);
  assert.equal(weights.backup, original.backup);
  assert.deepEqual(settings.weights, original);
});
