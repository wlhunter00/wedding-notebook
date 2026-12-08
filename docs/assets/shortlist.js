(() => {
  for (const section of document.querySelectorAll('.venue-comparison')) {
    const form = section.querySelector('form'), table = section.querySelector('table');
    const scenarios = JSON.parse(section.querySelector('.shortlist-scenarios').textContent);
    const rows = [...table.tBodies[0].rows], status = section.querySelector('.shortlist-status');
    const empty = section.querySelector('.shortlist-empty'), more = section.querySelector('.show-more');
    let limit = 12, column = null, direction = 1;
    function update() {
      const guests = form.elements.guests.value, destination = form.elements.destination.value;
      const style = form.elements.style.value;
      const terms = form.elements.query.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const dataFor = row => scenarios[row.dataset.venue][guests];
      const price = row => dataFor(row).costSort;
      const priceOrder = (a,b) => (price(a) ?? Infinity) - (price(b) ?? Infinity) || a.dataset.name.localeCompare(b.dataset.name);
      const matches = [];
      for (const row of rows) {
        const data = dataFor(row);
        row.querySelector('.guest-fit').innerHTML = data.fit;
        row.querySelector('.wedding-cost').innerHTML = data.cost;
        const styleOK = style === 'all' || (style === 'references' ? row.dataset.design === 'reference' : !['unreviewed','not-aligned','on-hold'].includes(row.dataset.design));
        const allowed = styleOK && (!destination || row.dataset.destination === destination)
          && terms.every(t => row.dataset.search.includes(t))
          && (!form.elements.fitOnly.checked || data.fitStatus !== 'no')
          && (!form.elements.pricedOnly.checked || data.priced);
        row.hidden = true;
        if (allowed) matches.push(row);
      }
      const ranks = new Map([...matches].sort(priceOrder).filter(r => price(r) != null).map((r,i) => [r,i+1]));
      for (const row of rows) {
        row.querySelector('.price-rank').textContent = ranks.has(row) ? 'Price rank '+ranks.get(row)
          : row.querySelector('.cost-unavailable') ? 'Beyond supported capacity'
          : row.querySelector('.cost-reported, .cost-weekend') ? 'Separate-scope estimate'
          : 'Price not yet quantified';
      }
      matches.sort((a,b) => {
        if (column === 2) {
          if (price(a) == null) return price(b) == null ? 0 : 1;
          if (price(b) == null) return -1;
          return direction * (price(a)-price(b));
        }
        if (column != null) {
          const val = r => column === 0 ? r.dataset.name : column === 1 ? dataFor(r).fitSort : r.cells[column].textContent;
          return direction * val(a).localeCompare(val(b));
        }
        if (form.elements.order.value === 'references') return Number(b.dataset.favorite==='true')-Number(a.dataset.favorite==='true') || priceOrder(a,b);
        if (form.elements.order.value === 'name') return a.dataset.name.localeCompare(b.dataset.name);
        return priceOrder(a,b);
      });
      table.tBodies[0].append(...matches);
      matches.slice(0,limit).forEach(r => r.hidden = false);
      status.textContent = Math.min(limit,matches.length)+' of '+matches.length+' matching venues · '+guests+' attending guests · '+ranks.size+' provisionally priced';
      empty.hidden = matches.length !== 0;
      more.hidden = matches.length <= limit;
      more.textContent = 'Show '+Math.min(12,matches.length-limit)+' more venues';
    }
    // Capture before the original audit sorter: costs use adjusted middle, never
    // the first dollar amount in the original/allowance text. Resizers stay native.
    section.addEventListener('click', e => {
      const button = e.target.closest('.sort-button');
      if (!button || !button.closest('.shortlist-table')) return;
      e.stopImmediatePropagation();
      const header = button.closest('th'), next = header.cellIndex;
      direction = column === next ? -direction : 1;
      column = next;
      table.querySelectorAll('th').forEach(h => h.removeAttribute('aria-sort'));
      header.setAttribute('aria-sort',direction === 1 ? 'ascending' : 'descending');
      update();
    }, true);
    function change() {
      limit=12; column=null; direction=1;
      table.querySelectorAll('th').forEach(h => h.removeAttribute('aria-sort'));
      update();
    }
    more.addEventListener('click', () => {limit+=12; update();});
    form.addEventListener('submit',e=>e.preventDefault());
    form.addEventListener('input',change);
    form.addEventListener('change',change);
    // A real Reset click can flush microtasks before the browser restores the
    // controls. Refresh in the next task, after the reset's default action.
    form.addEventListener('reset',()=>setTimeout(change,0));
    // Fresh history loads restore controls after render; cached DOM is current.
    addEventListener('pageshow',event=>{if(!event.persisted)setTimeout(update,0);});
    update();
  }
})();
