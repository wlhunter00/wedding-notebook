(() => {
  const menu = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.sidebar');
  const mobile = matchMedia('(max-width: 760px)');
  function syncNav() { nav.inert = mobile.matches && !nav.classList.contains('open'); }
  syncNav();
  mobile.addEventListener('change', syncNav);
  const backdrop = document.createElement('button');
  backdrop.className = 'nav-backdrop';
  backdrop.setAttribute('aria-label', 'Close navigation');
  document.body.append(backdrop);
  function setMenu(open) {
    nav.classList.toggle('open', open);
    backdrop.classList.toggle('visible', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    syncNav();
    if (open) nav.querySelector('a').focus();
    else menu.focus();
  }
  menu.addEventListener('click', () => setMenu(!nav.classList.contains('open')));
  backdrop.addEventListener('click', () => setMenu(false));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('open')) setMenu(false); });

  const comparison = document.querySelector('#comparison');
  if (comparison) {
    const tools = document.createElement('div');
    tools.className = 'table-tools';
    const input = document.createElement('input');
    input.type = 'search'; input.placeholder = 'Filter destinations…'; input.setAttribute('aria-label', 'Filter destinations');
    const help = document.createElement('span');
    help.textContent = 'Click a header to sort · Drag its edge to resize · Open a location for details';
    tools.append(input, help);
    comparison.querySelector('.scroll').before(tools);
    input.addEventListener('input', () => {
      for (const row of comparison.querySelectorAll('tbody tr')) row.hidden = !row.cells[0].textContent.toLowerCase().includes(input.value.toLowerCase());
    });
  }

  const query = document.querySelector('#query');
  if (query) {
    const form = query.closest('form');
    const results = document.querySelector('#search-results');
    const status = document.querySelector('#search-status');
    let index;
    async function search(value) {
      results.replaceChildren();
      const terms = value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      if (!terms.length) { status.textContent = 'Search destinations, venue names, or details across all the notes.'; return; }
      status.textContent = 'Searching…';
      try {
        index ||= await fetch('/wedding-notebook/assets/search.json').then(r => { if (!r.ok) throw Error(); return r.json(); });
        if (query.value !== value) return;
        const hits = index.map(p => ({...p, score: terms.reduce((s,t) => s + (p.title.toLowerCase().includes(t) ? 8 : 0) + (p.text.toLowerCase().includes(t) ? 1 : 0),0)})).filter(p => terms.every(t => (p.title+' '+p.text).toLowerCase().includes(t))).sort((a,b)=>b.score-a.score);
        status.textContent = hits.length ? `${hits.length} page${hits.length===1?'':'s'} found` : 'No pages found. Try a place name or a shorter phrase.';
        for (const p of hits) {
          const link = document.createElement('a'); link.href=p.url; link.className='search-result';
          const group=document.createElement('small'); group.textContent=p.group;
          const title=document.createElement('h2'); title.textContent=p.title;
          const excerpt=document.createElement('p');
          const match=p.text.toLowerCase().indexOf(terms[0]);
          const start=Math.max(0,match-60);
          excerpt.textContent=(start?'…':'')+p.text.slice(start,start+220)+(p.text.length>start+220?'…':'');
          link.append(group,title,excerpt); results.append(link);
        }
      } catch { status.textContent='The search index could not load. Please retry, or browse destinations and research from the menu.'; }
    }
    query.value = new URL(location.href).searchParams.get('q') || '';
    search(query.value);
    form.addEventListener('submit', e => {
      e.preventDefault(); const url=new URL(location.href); url.searchParams.set('q',query.value); history.replaceState(null,'',url); search(query.value);
    });
    let timer;
    query.addEventListener('input', () => { clearTimeout(timer); timer=setTimeout(()=>search(query.value),150); });
  }
})();
