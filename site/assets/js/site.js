/* TheCanKey site script. Everything here adds to a page that already works without it. */
{
  const html = document.documentElement;
  const desktop = window.matchMedia('(min-width: 1024px)');
  const canHover = window.matchMedia('(hover: hover) and (pointer: fine)');

  /* header: compact once the page has scrolled */
  const onScroll = () => html.classList.toggle('scrolled', window.scrollY > 12);
  onScroll(); window.addEventListener('scroll', onScroll, {passive: true});

  /* mobile menu */
  const burger = document.querySelector('.burger');
  const nav = document.getElementById('site-nav');
  const setMenu = open => {
    html.classList.toggle('menu-open', open);
    if (burger) {
      burger.setAttribute('aria-expanded', String(open));
      burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    }
  };
  if (burger && nav) {
    burger.addEventListener('click', () => setMenu(!html.classList.contains('menu-open')));
    desktop.addEventListener('change', e => { if (e.matches) setMenu(false); });
  }

  /* dropdowns: built on <details>, so they open without JavaScript.
     Here: one open at a time, close on outside click or Escape, forgiving hover on desktop. */
  const groups = [...document.querySelectorAll('.nav details')];
  const closeAll = except => groups.forEach(d => { if (d !== except) d.open = false; });
  groups.forEach(d => {
    d.addEventListener('toggle', () => { if (d.open) closeAll(d); });
    let timer;
    let hoverAt = 0;
    d.addEventListener('mouseenter', () => {
      if (!desktop.matches || !canHover.matches) return;
      clearTimeout(timer); if (!d.open) { d.open = true; hoverAt = Date.now(); }
    });
    /* a click straight after hovering would close the menu the hover just opened: keep it open */
    d.querySelector('summary').addEventListener('click', e => {
      if (d.open && hoverAt && Date.now() - hoverAt < 1000) { e.preventDefault(); hoverAt = 0; }
    });
    d.addEventListener('mouseleave', () => {
      if (!desktop.matches || !canHover.matches) return;
      timer = setTimeout(() => { d.open = false; }, 300);
    });
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('.nav details')) closeAll(null);
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const open = groups.find(d => d.open);
    if (open) { open.open = false; open.querySelector('summary').focus(); }
    else if (html.classList.contains('menu-open')) { setMenu(false); burger && burger.focus(); }
  });

  /* copy buttons: NSN and page link */
  const copyText = async (btn, text) => {
    try {
      await navigator.clipboard.writeText(text);
      btn.classList.add('done');
      const label = btn.getAttribute('aria-label');
      btn.setAttribute('aria-label', 'Copied');
      setTimeout(() => { btn.classList.remove('done'); btn.setAttribute('aria-label', label); }, 1800);
    } catch (err) { /* clipboard refused: the text stays visible to copy by hand */ }
  };
  document.querySelectorAll('[data-copy]').forEach(btn => {
    btn.addEventListener('click', () => copyText(btn, btn.dataset.copy === 'url' ? btn.dataset.url : btn.dataset.copy));
  });

  /* the phone's own share sheet, where it exists */
  const native = document.querySelector('.share .native');
  if (native && navigator.share) {
    native.style.display = 'inline-grid';
    native.addEventListener('click', () => {
      navigator.share({ title: native.dataset.title, url: native.dataset.url }).catch(() => {});
    });
  }

  /* phone order bar: appears once the in-article order panel has scrolled past,
     hides while the order block at the end is on screen, and stays away once closed */
  const bar = document.querySelector('.buybar');
  const panel = document.getElementById('order-panel');
  const endBlock = document.getElementById('order-end');
  if (bar && panel && 'IntersectionObserver' in window) {
    let closed = false, pastPanel = false, endVisible = false;
    try { closed = sessionStorage.getItem('tck-bar-closed') === '1'; } catch (err) {}
    bar.hidden = false;
    const update = () => {
      const on = !closed && pastPanel && !endVisible;
      bar.classList.toggle('show', on);
      html.classList.toggle('bb-on', on);
      bar.inert = !on;
    };
    new IntersectionObserver(([e]) => { pastPanel = !e.isIntersecting && e.boundingClientRect.top < 0; update(); }).observe(panel);
    if (endBlock) new IntersectionObserver(([e]) => { endVisible = e.isIntersecting; update(); }).observe(endBlock);
    bar.querySelector('.bb-close').addEventListener('click', () => {
      closed = true; update();
      try { sessionStorage.setItem('tck-bar-closed', '1'); } catch (err) {}
    });
    update();
  }

  /* contact form: in the preview it is not connected, so say so instead of pretending to send */
  const form = document.querySelector('form.form');
  if (form) {
    form.noValidate = false;
    form.addEventListener('submit', e => {
      if (form.dataset.preview !== '1') return;
      e.preventDefault();
      form.querySelector('.form-note').textContent = 'Preview only: this form is not connected yet, so nothing was sent.';
    });
  }
}

/* product page: photo thumbnails swap the main photo; the buy box shows the total for the chosen quantity */
{
  const gal = document.querySelector('.gal');
  if (gal) {
    const main = gal.querySelector('.gal-main img');
    gal.querySelectorAll('.gal-thumbs a').forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      main.src = a.getAttribute('href');
      if (a.dataset.srcset) main.srcset = a.dataset.srcset; else main.removeAttribute('srcset');
      main.alt = a.dataset.alt || '';
      gal.querySelectorAll('.gal-thumbs a').forEach(x => x.removeAttribute('aria-current'));
      a.setAttribute('aria-current', 'true');
    }));
  }
  const buy = document.querySelector('form.buy');
  if (buy) {
    const tiers = JSON.parse(buy.dataset.tiers || '[]').sort((a, b) => a[0] - b[0]);
    const qty = buy.querySelector('input[name=quantity]');
    const out = buy.querySelector('.buy-total');
    const fmt = v => '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const update = () => {
      const n = parseInt(qty.value, 10);
      if (!n || n < +qty.min) { out.textContent = 'Minimum ' + (+qty.min).toLocaleString('en-US') + '.'; return; }
      let each = tiers.length ? tiers[0][1] : 0;
      tiers.forEach(([from, price]) => { if (n >= from) each = price; });
      out.textContent = n.toLocaleString('en-US') + ' × ' + fmt(each) + ' = ' + fmt(n * each);
    };
    qty.addEventListener('input', update);
    update();
  }
}

/* GA4 events: enquiry sent, phone and email clicks, add to cart, newsletter sign-up.
   Downloads and clicks to distributor sites are recorded by GA4's own enhanced measurement. */
{
  const send = (name, params) => { if (typeof window.gtag === 'function') window.gtag('event', name, Object.assign({ transport_type: 'beacon' }, params || {})); };
  if (location.pathname === '/contact-us/' && new URLSearchParams(location.search).get('sent') === '1') send('generate_lead', { form_name: 'contact' });
  document.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a[href^="tel:"], a[href^="mailto:"]');
    if (!a) return;
    send(a.getAttribute('href').startsWith('tel:') ? 'phone_click' : 'email_click', { link_text: (a.textContent || '').trim().slice(0, 60), page_path: location.pathname });
  });
  document.querySelectorAll('form.buy').forEach(f => f.addEventListener('submit', () => {
    const qty = parseInt((f.querySelector('input[name=quantity]') || {}).value, 10) || 1;
    const tiers = JSON.parse(f.dataset.tiers || '[]').sort((a, b) => a[0] - b[0]);
    let each = tiers.length ? tiers[0][1] : 0;
    tiers.forEach(([from, price]) => { if (qty >= from) each = price; });
    const id = (f.querySelector('[name="add-to-cart"]') || {}).value || '';
    const name = (document.querySelector('h1') || {}).textContent || '';
    send('add_to_cart', { currency: 'USD', value: +(qty * each).toFixed(2), items: [{ item_id: id, item_name: name.trim(), price: each, quantity: qty }] });
  }));
  document.querySelectorAll('form.f-form').forEach(f => f.addEventListener('submit', () => send('sign_up', { method: 'newsletter' })));
}
