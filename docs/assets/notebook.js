/* Presentation adapter. shortlist.js remains the only comparison controller. */
(() => {
  for (const section of document.querySelectorAll('.venue-comparison')) {
    const table = section.querySelector('.shortlist-table');
    const entries = section.querySelector('.venue-entries');
    if (!table || !entries) continue;
    const cards = new Map([...entries.children].map(card => [card.dataset.summaryVenue, card]));
    const count = section.querySelector('.filter-count');
    const form = section.querySelector('form');

    function sync() {
      for (const row of table.tBodies[0].rows) {
        const card = cards.get(row.dataset.venue);
        if (!card) continue;
        const price = row.querySelector('.cost-range, .cost-weekend, .cost-reported, .cost-unavailable');
        card.hidden = row.hidden;
        card.querySelector('.entry-price').textContent = price?.textContent || 'Price not yet quantified';
        card.querySelector('.entry-scope').textContent = !price ? 'Known inputs in details' : row.querySelector('.cost-unavailable') ? 'Beyond supported capacity' : row.querySelector('.cost-reported') ? 'Peak Saturday · separate scope' : row.querySelector('.cost-weekend') ? 'Weekend-only · not day-comparable' : row.querySelector('.cost-gap') ? 'Provisional · scope gaps' : 'Common-scope model';
        card.querySelector('.entry-rank').textContent = row.querySelector('.price-rank').textContent;
        const fit = row.querySelector('.guest-fit .fit-state');
        card.querySelector('.entry-fit').replaceChildren(fit.cloneNode(true));
        entries.append(card);
      }
      const changed = ['style', 'order', 'fitOnly', 'pricedOnly'].filter(name => {
        const input = form.elements[name];
        const defaultValue = input.type === 'checkbox' ? input.defaultChecked : ([...input.options].find(option => option.defaultSelected) || input.options[0]).value;
        return input.type === 'checkbox' ? input.checked !== defaultValue : input.value !== defaultValue;
      }).length;
      count.textContent = changed ? ` · ${changed} active` : '';
    }
    // Updates are batched after the existing controller finishes; never observe
    // the compact list itself or replace the table's sortable/resizable headers.
    new MutationObserver(sync).observe(table.tBodies[0], {
      childList: true, subtree: true, attributes: true, attributeFilter: ['hidden']
    });
    sync();
  }

  // A TOC or direct URL may target a fact inside a closed disclosure.
  function revealHash() {
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!target) return;
    let node = target.parentElement;
    while (node) {
      if (node.tagName === 'DETAILS') node.open = true;
      node = node.parentElement;
    }
    requestAnimationFrame(() => target.scrollIntoView({block: 'start'}));
  }
  if (location.hash) revealHash();
  addEventListener('hashchange', revealHash);
})();
