(function () {
  "use strict";

  const { criteria, keys, guests, presets, rank, suggestWeights } = globalThis.VenueRanking;
  const get = name => document.getElementById("ranking-" + name);
  const venues = JSON.parse(get("data").textContent);
  const regions = [...new Set(venues.map(venue => venue.region))].sort();
  const ids = new Set(venues.map(venue => venue.id));
  const storageKey = "wedding-notebook/ranking/v1";
  const defaultBudget = 100000;
  const currency = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  const fitLabels = { fits: "Fits", conditional: "Conditional", "no-fit": "Doesn’t fit" };
  const colors = ["#445c46", "#7a764e", "#7f6453", "#627657", "#405e68", "#796b7b", "#405a42", "#67744a", "#5c6b80"];
  const sliders = {};
  const chips = {};
  let state = readState();
  let votes = loadVotes();
  let suggestion;

  function decode(value) {
    try { return JSON.parse(value); } catch { return null; }
  }

  function stored(key, value) {
    try {
      if (value === undefined) return decode(localStorage.getItem(key));
      localStorage.setItem(key, JSON.stringify(value));
    } catch { /* The ranking works when storage is unavailable. */ }
    return null;
  }

  function readState() {
    const hash = new URLSearchParams(location.hash.slice(1));
    const data = decode(hash.get("tune")) ?? stored(storageKey) ?? {};
    return {
      guests: guests.includes(data.guests) ? data.guests : 150,
      budget: Number.isFinite(data.budget) && data.budget >= 1 ? data.budget : defaultBudget,
      weights: Object.fromEntries(keys.map(key => {
        const value = data.weights?.[key];
        return [key, Number.isInteger(value) && value >= 0 && value <= 10 ? value : presets.Balanced[key]];
      })),
      hardFilter: data.hardFilter !== false,
      excludedRegions: Array.isArray(data.excludedRegions) ? regions.filter(region => data.excludedRegions.includes(region)) : [],
    };
  }

  function loadVotes() {
    return Object.fromEntries(Object.entries(stored(storageKey + "/votes") ?? {}).filter(([id, vote]) =>
      ids.has(id) && (vote === 1 || vote === -1)));
  }

  function shareHash() {
    return "#" + new URLSearchParams({ tune: JSON.stringify(state) });
  }

  function persist() {
    stored(storageKey, state);
    const hash = shareHash();
    if (location.hash !== hash) {
      try { history.replaceState(null, "", hash); } catch { location.hash = hash; }
    }
  }

  function element(tag, text, className) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function addOption(select, value, label = value) {
    select.add(new Option(label, value));
  }

  function syncControls() {
    get("guests").value = state.guests;
    get("budget").value = state.budget;
    get("preset").value = Object.keys(presets).find(name =>
      keys.every(key => presets[name][key] === state.weights[key])) ?? "";
    get("filter").checked = state.hardFilter;
    for (const key of keys) {
      sliders[key].input.value = state.weights[key];
      sliders[key].output.textContent = state.weights[key];
    }
    for (const region of regions) chips[region].checked = !state.excludedRegions.includes(region);
  }

  function notebookLink(path) {
    const [page, anchor] = path.slice(1).split("#", 2);
    return "../" + page + (location.protocol === "file:" ? "index.html" : "") + (anchor ? "#" + anchor : "");
  }

  function renderRow({ venue, total, breakdown }, index, open) {
    const item = get("venue-template").content.firstElementChild.cloneNode(true);
    const find = key => item.querySelector(".ranking-" + key);
    item.dataset.venue = venue.id;
    find("row").href = notebookLink(venue.url);
    find("position").textContent = index + 1;
    find("name").textContent = venue.name;
    find("meta").textContent = [venue.region, venue.country, ...venue.flags].join(" · ");
    find("total").textContent = total.toFixed(1);
    find("total").setAttribute("aria-label", `${total.toFixed(1)} points out of 100`);
    const cost = venue.costs[state.guests];
    find("cost").firstElementChild.textContent = !cost ? "Price unknown" :
      cost.low === cost.high ? currency.format(cost.low) : `${currency.format(cost.low)}–${currency.format(cost.high)}`;
    find("cost").lastElementChild.textContent = !cost ? "No venue-specific estimate" :
      cost.complete ? "Adjusted USD · wedding-day model" : "Adjusted USD · provisional, see gaps";
    const fit = venue.fit[state.guests];
    find("fit").textContent = fitLabels[fit] ?? "Fit unknown";
    find("fit").dataset.fit = fit ?? "";
    find("why").open = open;
    const strongest = breakdown.filter(item => item.rating != null && item.points > 0)
      .sort((a, b) => b.points - a.points).slice(0, 3).map(item => criteria[item.key]);
    const fitNote = venue.fitNotes[state.guests] ?? "No layout verified.";
    const modeledCost = cost ? ` Budget basis: ${currency.format(cost.middle)} (${cost.rank_note}). Original: ${cost.original}.` : "";
    find("reason").textContent = `${strongest.length ? "Main scoring drivers: " + strongest.join(", ") + ". " : ""}${fitNote} Travel: ${venue.travel?.category ?? "unknown"}.${modeledCost}`;
    const caveats = [...new Set([...(cost?.gaps ?? []), venue.caveats].filter(Boolean))];
    find("caveats").hidden = !caveats.length;
    find("caveats").textContent = caveats.join(" ");
    const precision = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
    for (const [index, entry] of breakdown.entries()) {
      const segment = element("span");
      segment.style.width = entry.points + "%";
      segment.style.backgroundColor = colors[index];
      find("bar").append(segment);
      const label = element("li");
      const key = element("span", null, "ranking-key");
      key.style.backgroundColor = colors[index];
      key.setAttribute("aria-hidden", "true");
      label.append(key, `${criteria[entry.key]}: ${precision.format(entry.points)} pts${entry.rating == null ? " (unknown)" : ""}`);
      find("legend").append(label);
    }
    const source = element("a", "Read the source report →");
    source.href = notebookLink(venue.report);
    find("source").append(source);
    return item;
  }

  function render() {
    const list = get("list");
    const open = new Set([...list.querySelectorAll("details[open]")].map(details => details.closest("li").dataset.venue));
    const ranked = rank(venues, state);
    list.replaceChildren(...ranked.map((entry, index) => renderRow(entry, index, open.has(entry.venue.id))));
    get("count").textContent = ranked.length
      ? `${ranked.length} of ${venues.length} venues · ${state.guests} guests`
      : "No venues match these filters. Include more regions or show known non-fits.";
    renderCalibration();
  }

  function renderCalibration() {
    const id = get("vote-venue").value;
    get("like").setAttribute("aria-pressed", votes[id] === 1);
    get("dislike").setAttribute("aria-pressed", votes[id] === -1);
    suggestion = suggestWeights(venues, state, votes);
    const changes = suggestion?.shifts.filter(({ before, after }) => before !== after) ?? [];
    get("apply").hidden = !changes.length;
    const likes = Object.values(votes).filter(vote => vote === 1).length;
    const dislikes = Object.values(votes).filter(vote => vote === -1).length;
    const status = `${likes} thumbs up · ${dislikes} thumbs down. `;
    if (!suggestion || !changes.length) {
      get("suggestion").textContent = status + (suggestion
        ? "The votes don’t point to a weight change at these settings." : "Vote both ways to see a suggestion.");
      return;
    }
    const preview = rank(venues, { ...state, weights: suggestion.weights }).slice(0, 3).map(({ venue }) => venue.name);
    get("suggestion").textContent = status + "Suggested weights: " +
      changes.map(({ key, before, after }) => `${criteria[key]} ${before} → ${after}`).join("; ") +
      (preview.length ? ". Top results if applied: " + preview.join(", ") : "") + ".";
  }

  function update(sync = true) {
    persist();
    if (sync) syncControls();
    render();
  }

  for (const count of guests) addOption(get("guests"), count, count + " guests");
  for (const name of Object.keys(presets)) addOption(get("preset"), name);
  const custom = new Option("Custom", "");
  custom.disabled = true;
  get("preset").add(custom);
  for (const key of keys) {
    const container = element("div", null, "ranking-slider");
    const input = element("input");
    const label = element("label", criteria[key]);
    const output = element("output");
    input.type = "range";
    input.id = "ranking-weight-" + key;
    input.min = 0;
    input.max = 10;
    label.htmlFor = input.id;
    label.append(output);
    container.append(label, input);
    get("sliders").append(container);
    sliders[key] = { input, output };
    input.addEventListener("input", () => {
      state.weights[key] = Number(input.value);
      update();
    });
  }
  for (const region of regions) {
    const label = element("label", null, "ranking-chip");
    const input = element("input");
    input.type = "checkbox";
    label.append(input, region);
    get("regions").append(label);
    chips[region] = input;
    input.addEventListener("change", () => {
      state.excludedRegions = regions.filter(item => !chips[item].checked);
      update();
    });
  }
  for (const venue of [...venues].sort((a, b) => a.name.localeCompare(b.name))) {
    addOption(get("vote-venue"), venue.id, venue.name);
  }
  get("guests").addEventListener("change", event => {
    state.guests = Number(event.target.value);
    update();
  });
  get("budget").addEventListener("input", event => {
    if (!event.target.validity.valid || !Number.isFinite(event.target.valueAsNumber)) return;
    state.budget = event.target.valueAsNumber;
    update(false);
  });
  get("budget").addEventListener("change", syncControls);
  get("preset").addEventListener("change", event => {
    state.weights = { ...presets[event.target.value] };
    update();
  });
  get("filter").addEventListener("change", event => {
    state.hardFilter = event.target.checked;
    update();
  });
  get("vote-venue").addEventListener("change", renderCalibration);
  for (const [button, vote] of [["like", 1], ["dislike", -1]]) {
    get(button).addEventListener("click", () => {
      const id = get("vote-venue").value;
      if (votes[id] === vote) delete votes[id];
      else votes[id] = vote;
      stored(storageKey + "/votes", votes);
      renderCalibration();
    });
  }
  get("apply").addEventListener("click", () => {
    if (!suggestion) return;
    state.weights = suggestion.weights;
    update();
  });
  get("share").addEventListener("click", async () => {
    persist();
    try {
      if (location.protocol === "file:") throw new Error("Not a shared URL");
      await navigator.clipboard.writeText(location.href);
      get("share-status").textContent = "Link copied.";
    } catch {
      get("share-status").textContent = location.protocol === "file:"
        ? "Open the hosted page to share this ranking." : "Copy the current address to share.";
    }
  });
  window.addEventListener("hashchange", () => {
    state = readState();
    syncControls();
    render();
  });
  syncControls();
  render();
})();
