/* TheCanKey header and footer on the shop pages (cart, checkout, account).
   Both sit in their own shadow root, so the shop's styles and ours never touch. */
(() => {
  const hosts = ['tck-shell-header', 'tck-shell-footer'].map(id => document.getElementById(id)).filter(Boolean);
  /* browsers without declarative shadow DOM: attach it by hand */
  hosts.forEach(h => {
    const t = h.querySelector(':scope > template[shadowrootmode]');
    if (!h.shadowRoot && t) { h.attachShadow({mode: 'open'}).appendChild(t.content); t.remove(); }
  });
  /* never leave the header hidden if the style sheet is slow or fails */
  setTimeout(() => hosts.forEach(h => { const r = h.shadowRoot && h.shadowRoot.querySelector('.tck-root'); if (r) r.style.visibility = 'visible'; }), 3000);

  /* Cookie settings in the footer: the banner script only looks in the page, not inside the shadow root */
  const foot = document.getElementById('tck-shell-footer');
  const ccBtn = foot && foot.shadowRoot && foot.shadowRoot.querySelector('[data-cc="show-preferencesModal"]');
  if (ccBtn) ccBtn.addEventListener('click', () => { if (window.CookieConsent) window.CookieConsent.showPreferences(); });

  const host = document.getElementById('tck-shell-header');
  const sr = host && host.shadowRoot;
  const root = sr && sr.querySelector('.tck-root');
  if (!root) return;
  const desktop = window.matchMedia('(min-width: 1024px)');
  const canHover = window.matchMedia('(hover: hover) and (pointer: fine)');

  /* WordPress admin bar (logged-in staff): sit below it */
  const bar = document.getElementById('wpadminbar');
  const place = () => root.style.setProperty('--tck-top', (bar && getComputedStyle(bar).position === 'fixed' ? bar.offsetHeight : 0) + 'px');
  place(); window.addEventListener('resize', place, {passive: true});

  const burger = sr.querySelector('.burger');
  const nav = sr.getElementById('site-nav');
  const setMenu = open => {
    root.classList.toggle('menu-open', open);
    document.documentElement.style.overflow = open ? 'hidden' : '';
    if (burger) {
      burger.setAttribute('aria-expanded', String(open));
      burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    }
  };
  if (burger && nav) {
    burger.addEventListener('click', () => setMenu(!root.classList.contains('menu-open')));
    desktop.addEventListener('change', e => { if (e.matches) setMenu(false); });
  }

  const groups = [...sr.querySelectorAll('.nav details')];
  const closeAll = except => groups.forEach(d => { if (d !== except) d.open = false; });
  groups.forEach(d => {
    d.addEventListener('toggle', () => { if (d.open) closeAll(d); });
    let timer; let hoverAt = 0;
    d.addEventListener('mouseenter', () => {
      if (!desktop.matches || !canHover.matches) return;
      clearTimeout(timer); if (!d.open) { d.open = true; hoverAt = Date.now(); }
    });
    d.querySelector('summary').addEventListener('click', e => {
      if (d.open && hoverAt && Date.now() - hoverAt < 1000) { e.preventDefault(); hoverAt = 0; }
    });
    d.addEventListener('mouseleave', () => {
      if (!desktop.matches || !canHover.matches) return;
      timer = setTimeout(() => { d.open = false; }, 300);
    });
  });
  document.addEventListener('click', e => {
    if (!e.composedPath().some(n => n.matches && n.matches('.nav details'))) closeAll(null);
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const open = groups.find(d => d.open);
    if (open) { open.open = false; open.querySelector('summary').focus(); }
    else if (root.classList.contains('menu-open')) { setMenu(false); burger && burger.focus(); }
  });
})();
