/* Site search: one small index (search-index.json) built with the site.
   The header link goes to /search/ without JavaScript; with it, a dialog opens on the current page.
   Shortcuts: "/" or Ctrl/Cmd+K. Arrow keys move through results, Enter opens one. */
(() => {
  const opener = document.querySelector('.search-open');
  if (!opener) return;
  const ORDER = ['Product', 'Category', 'Article', 'Guide', 'Question', 'Page'];
  const LABEL = { Product: 'Products', Category: 'Product ranges', Article: 'Articles', Guide: 'FOD Prevention Guide', Question: 'Questions', Page: 'Pages' };
  const BOOST = { Product: 6, Category: 5, Article: 4, Guide: 3, Question: 3, Page: 1 };
  let index = null, loading = null;

  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9.%$]+/g, ' ').trim();
  const load = () => loading || (loading = fetch(opener.dataset.index).then(r => r.json()).then(d => {
    index = d.map(e => ({ ...e, nt: norm(e.t), nd: norm(e.d), nx: norm(e.x) }));
    return index;
  }).catch(() => { loading = null; return null; }));

  // every word typed must start a word somewhere in the entry; matches in the title count most
  const score = (e, terms) => {
    let s = 0;
    for (let t of terms) {
      if (t.length > 3) t = t.replace(/(ing|ed|es|s)$/, '');   // printed -> print, caps -> cap
      const re = new RegExp('(^| )' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
      if (re.test(e.nt)) s += (' ' + e.nt).includes(' non ' + t) ? 2 : (e.nt.startsWith(t) ? 12 : 8);
      else if (re.test(e.nd)) s += 3;
      else if (re.test(e.nx)) s += 1;
      else return 0;
    }
    return s + BOOST[e.k];
  };
  const search = q => {
    const terms = norm(q).split(' ').filter(Boolean);
    if (!terms.length || !index) return [];
    return index.map(e => [score(e, terms), e]).filter(x => x[0] > 0).sort((a, b) => b[0] - a[0]).map(x => x[1]);
  };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const mark = (text, q) => {
    let out = esc(text);
    norm(q).split(' ').filter(t => t.length > 1).forEach(t => {
      out = out.replace(new RegExp('(^|[\\s(“"-])(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'ig'), '$1<mark>$2</mark>');
    });
    return out;
  };
  const render = (list, q, limitPer) => {
    let html = '', n = 0;
    // groups appear in the order of their best result, so the strongest match is always on top
    const kinds = [...new Set(list.map(e => e.k))].concat(ORDER.filter(k => !list.some(e => e.k === k)));
    for (const k of kinds) {
      const items = list.filter(e => e.k === k).slice(0, limitPer);
      if (!items.length) continue;
      html += `<li class="sg"><p class="sg-h">${LABEL[k]}</p><ul>`;
      for (const e of items) {
        html += `<li><a class="sres" id="sres-${n++}" role="option" href="${esc(e.u)}"><b>${mark(e.t, q)}</b>`
              + (e.p ? `<span class="sp">${esc(e.p)}</span>` : '')
              + (e.d && k !== 'Guide' ? `<small>${esc(e.d.slice(0, 120))}${e.d.length > 120 ? '…' : ''}</small>` : '') + '</a></li>';
      }
      html += '</ul></li>';
    }
    return html;
  };

  /* dialog */
  const dlg = document.createElement('dialog');
  dlg.className = 'sdlg';
  dlg.setAttribute('aria-label', 'Search');
  dlg.innerHTML = `<form method="get" action="${esc(opener.getAttribute('href'))}" role="search" class="sd-form">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
    <label class="sr" for="sd-q">Search products, articles and answers</label>
    <input id="sd-q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search products, articles and answers"
      role="combobox" aria-expanded="false" aria-controls="sd-list" aria-autocomplete="list" enterkeyhint="search">
    <button type="button" class="sd-close">Close</button></form>
    <ul id="sd-list" class="sd-list" role="listbox" aria-label="Results"></ul>
    <p class="sd-empty" aria-live="polite"></p>
    <p class="sd-hint">Try: printed opener, DustCap, NSN, chip detector, delivery</p>`;
  document.body.appendChild(dlg);
  const input = dlg.querySelector('input'), list = dlg.querySelector('.sd-list'), empty = dlg.querySelector('.sd-empty'), hint = dlg.querySelector('.sd-hint');
  let active = -1, timer;

  const setActive = i => {
    const opts = list.querySelectorAll('.sres');
    if (!opts.length) { active = -1; input.removeAttribute('aria-activedescendant'); return; }
    active = (i + opts.length) % opts.length;
    opts.forEach((o, k) => o.setAttribute('aria-selected', k === active ? 'true' : 'false'));
    input.setAttribute('aria-activedescendant', opts[active].id);
    opts[active].scrollIntoView({ block: 'nearest' });
  };
  const update = async () => {
    const q = input.value.trim();
    if (!q) { list.innerHTML = ''; empty.textContent = ''; hint.hidden = false; input.setAttribute('aria-expanded', 'false'); return; }
    hint.hidden = true;
    if (!index) { empty.textContent = 'Loading…'; await load(); }
    if (!index) { empty.textContent = 'Search is not available right now. Press Enter to open the search page.'; return; }
    const res = search(q);
    list.innerHTML = render(res, q, 4);
    empty.textContent = res.length ? `${res.length} result${res.length === 1 ? '' : 's'}` : `Nothing found for “${q}”. Try a product name, or ask Torben through the contact page.`;
    input.setAttribute('aria-expanded', res.length ? 'true' : 'false');
    setActive(0);
  };
  const open = () => {
    load();
    if (!dlg.open) dlg.showModal();
    input.select();
  };
  opener.addEventListener('click', e => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); open(); });
  ['pointerenter', 'focus'].forEach(ev => opener.addEventListener(ev, load, { once: true }));
  dlg.querySelector('.sd-close').addEventListener('click', () => dlg.close());
  dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(update, 80); });
  input.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive(active + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(active - 1); }
    else if (e.key === 'Enter') {
      const opt = list.querySelectorAll('.sres')[active];
      if (opt) { e.preventDefault(); location.href = opt.href; }
    }
  });
  document.addEventListener('keydown', e => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) || document.activeElement.isContentEditable;
    if ((e.key === 'k' && (e.metaKey || e.ctrlKey)) || (e.key === '/' && !typing)) { e.preventDefault(); open(); }
  });

  /* the search page: filter the full list in place, from ?q= */
  const page = document.querySelector('.sr-all');
  if (page) {
    const pq = document.getElementById('sq'), status = document.querySelector('.sr-status');
    const all = page.innerHTML;
    const run = async () => {
      const q = pq.value.trim();
      if (!q) { page.innerHTML = all; status.textContent = ''; return; }
      await load();
      if (!index) return;
      const res = search(q);
      status.textContent = res.length ? `${res.length} result${res.length === 1 ? '' : 's'} for “${q}”` : `Nothing found for “${q}”. Try a product name, or ask Torben through the contact page.`;
      page.innerHTML = `<ul class="sr-res">${render(res, q, 50)}</ul>`;
    };
    pq.value = new URLSearchParams(location.search).get('q') || '';
    pq.form.addEventListener('submit', e => { e.preventDefault(); history.replaceState(null, '', '?q=' + encodeURIComponent(pq.value.trim())); run(); });
    pq.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 120); });
    if (pq.value) run();
  }
})();

/* Articles page: topic chips (deep link ?topic=) and a text filter; every card is in the HTML */
(() => {
  const list = document.querySelector('.acards');
  if (!list || !document.getElementById('aq')) return;
  const cards = [...list.children], chips = [...document.querySelectorAll('.chips .chip')], q = document.getElementById('aq');
  const count = document.querySelector('.a-count'), none = document.querySelector('.a-none');
  let topic = new URLSearchParams(location.search).get('topic') || '';
  const apply = () => {
    const words = (q.value || '').toLowerCase().trim().split(/\s+/).filter(Boolean);
    let n = 0;
    cards.forEach(c => {
      const ok = (!topic || c.dataset.topics.split(' ').includes(topic)) && words.every(w => (c.dataset.text || (c.dataset.text = c.querySelector('.rc-h').textContent.toLowerCase())).includes(w));
      c.hidden = !ok; if (ok) n++;
    });
    chips.forEach(ch => ch.setAttribute('aria-current', String(ch.dataset.topic === topic)));
    const on = chips.find(ch => ch.dataset.topic === topic);
    if (on && on.parentElement.scrollWidth > on.parentElement.clientWidth) on.parentElement.scrollLeft = on.offsetLeft - 20;
    count.textContent = (topic || words.length) ? `${n} article${n === 1 ? '' : 's'}` : '';
    none.hidden = n > 0;
  };
  chips.forEach(ch => ch.addEventListener('click', e => {
    e.preventDefault(); topic = ch.dataset.topic;
    history.replaceState(null, '', topic ? '?topic=' + topic : location.pathname);
    apply();
  }));
  q.addEventListener('input', apply);
  if (!chips.some(ch => ch.dataset.topic === topic)) topic = '';
  apply();
})();

/* Find a dealer: region chips (deep link ?region=) and a country or company filter; every dealer is in the HTML */
(() => {
  const list = document.querySelector('.dcards');
  if (!list) return;
  const cards = [...list.children], chips = [...document.querySelectorAll('.chips .chip')], q = document.getElementById('dq');
  const count = document.querySelector('.a-count'), none = document.querySelector('.d-none');
  let region = new URLSearchParams(location.search).get('region') || '';
  const apply = () => {
    const words = (q.value || '').toLowerCase().trim().split(/\s+/).filter(Boolean);
    let n = 0;
    cards.forEach(c => { const ok = (!region || c.dataset.region.split(' ').includes(region)) && words.every(w => c.dataset.text.includes(w)); c.hidden = !ok; if (ok) n++; });
    chips.forEach(ch => ch.setAttribute('aria-current', String(ch.dataset.region === region)));
    count.textContent = (region || words.length) ? `${n} distributor${n === 1 ? '' : 's'}` : '';
    none.hidden = n > 0;
  };
  chips.forEach(ch => ch.addEventListener('click', e => { e.preventDefault(); region = ch.dataset.region; history.replaceState(null, '', region ? '?region=' + region : location.pathname); apply(); }));
  q.form.addEventListener('submit', e => e.preventDefault());
  q.addEventListener('input', apply);
  if (!chips.some(ch => ch.dataset.region === region)) region = '';
  apply();
})();
