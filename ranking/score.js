(function (root) {
  "use strict";

  const criteria = {
    gardens: "Gardens & landscape",
    architecture: "Character architecture",
    light: "Natural light",
    outdoors: "Outdoor experience",
    backup: "Scenic indoor backup",
    nonBallroom: "Non-ballroom feel",
    cost: "Cost vs. budget",
    capacity: "Capacity fit",
    travel: "Ease of travel",
  };
  const keys = Object.keys(criteria);
  const guests = [100, 150, 200, 250];

  function weights(values) {
    return Object.fromEntries(keys.map((key, index) => [key, values[index]]));
  }

  const presets = {
    Balanced: weights([3, 3, 3, 3, 4, 3, 6, 7, 4]),
    "Design first": weights([8, 8, 8, 8, 10, 8, 2, 7, 1]),
    "Budget first": weights([1, 1, 1, 1, 2, 1, 10, 5, 2]),
    "Close to home": weights([1, 1, 1, 1, 2, 1, 3, 5, 10]),
  };
  const unknown = 0.25;
  const clamp = n => Math.max(0, Math.min(1, n));
  const fitScores = { fits: 1, conditional: 0.55, "no-fit": 0 };
  const travelScores = { drive: 1, "domestic flight": 0.5, international: 0.2 };

  function restoreExcludedRegions(value, regions) {
    if (!Array.isArray(value)) return [];
    // Ranking v1 saves display names in both local storage and shared hashes.
    const excluded = value.map(region => region === "Catskills / Greene County" ? "Catskills" : region);
    return regions.filter(region => excluded.includes(region));
  }

  function costEstimate(cost) {
    if (!cost || cost.comparable === false) return null;
    if (Number.isFinite(cost.middle)) return cost.middle;
    return Number.isFinite(cost.low) && Number.isFinite(cost.high)
      ? (cost.low + cost.high) / 2
      : null;
  }

  function inputs(venue, settings) {
    const headcount = settings.guests;
    const estimate = costEstimate(venue.costs?.[headcount]);
    const scores = Object.fromEntries(keys.slice(0, 6).map(key => {
      const rating = venue.dna?.[key];
      return [key, Number.isFinite(rating) ? clamp(rating) : null];
    }));
    scores.cost = estimate > 0 && settings.budget > 0 ? clamp(settings.budget / estimate) : null;
    scores.capacity = fitScores[venue.fit?.[headcount]] ?? null;
    scores.travel = travelScores[venue.travel?.category] ?? null;
    return scores;
  }

  function score(venue, settings) {
    const ratings = inputs(venue, settings);
    const totalWeight = keys.reduce((sum, key) => sum + (settings.weights[key] || 0), 0);
    const breakdown = keys.map(key => ({
      key,
      rating: ratings[key],
      points: totalWeight ? 100 * (ratings[key] ?? unknown) * (settings.weights[key] || 0) / totalWeight : 0,
    }));
    return { venue, breakdown, total: breakdown.reduce((sum, item) => sum + item.points, 0) };
  }

  function rank(venues, settings) {
    return venues
      .filter(venue => !settings.excludedRegions?.includes(venue.region) &&
        !(settings.hardFilter && venue.fit?.[settings.guests] === "no-fit"))
      .map(venue => score(venue, settings))
      .sort((a, b) => b.total - a.total || a.venue.name.localeCompare(b.venue.name));
  }

  function suggestWeights(venues, settings, votes) {
    const liked = venues.filter(venue => votes[venue.id] === 1).map(venue => inputs(venue, settings));
    const disliked = venues.filter(venue => votes[venue.id] === -1).map(venue => inputs(venue, settings));
    if (!liked.length || !disliked.length) return null;
    const mean = list => list.reduce((sum, rating) => sum + rating, 0) / list.length;
    const shifts = keys.map(key => {
      const a = liked.map(item => item[key]).filter(Number.isFinite);
      const b = disliked.map(item => item[key]).filter(Number.isFinite);
      const gap = a.length && b.length ? mean(a) - mean(b) : 0;
      const before = settings.weights[key];
      const after = Math.max(0, Math.min(10, before + Math.round(4 * gap)));
      return { key, before, after };
    });
    return { weights: Object.fromEntries(shifts.map(({key, after}) => [key, after])), shifts };
  }

  const api = { criteria, keys, guests, presets, score, rank, suggestWeights, restoreExcludedRegions };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VenueRanking = api;
})(globalThis);
