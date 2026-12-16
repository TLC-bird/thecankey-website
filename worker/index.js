// thecankey.com front door.
// The new static site answers every page. The shop (cart, checkout, account, WordPress admin,
// uploads and the shop's own background calls) is passed to WordPress untouched, on the same addresses.
//
// MODE (wrangler.jsonc "vars"):
//   "off"      everything goes to WordPress, as if this Worker was not there
//   "preview"  only a browser that opened /?tck_preview=on sees the new site; everyone else gets WordPress
//   "live"     the new site for everyone

// Addresses that belong to WordPress and WooCommerce.
export const WP_PREFIXES = [
  '/cart', '/checkout', '/my-account',
  '/wp-admin', '/wp-content', '/wp-includes', '/wp-json',
  '/.well-known/acme-challenge', '/.well-known/apple-developer-merchantid-domain-association',
];
export const WP_FILES = ['/wp-login.php', '/wp-cron.php', '/xmlrpc.php', '/wp-signup.php', '/wp-activate.php', '/wp-links-opml.php'];
// WooCommerce calls the home address with these in the query string (checked on the live cart and checkout, 10 Dec 2026).
export const WP_QUERY = ['wc-ajax', 'wc-api', 'rest_route', 'p', 'page_id', 'download_file', 'jetpack'];

export function toWordPress(url, method) {
  const p = url.pathname;
  if (p === '/api/contact') return false;
  if (method !== 'GET' && method !== 'HEAD') return true;           // every form post and background call is WordPress's
  if (WP_FILES.includes(p)) return true;
  if (WP_PREFIXES.some(x => p === x || p.startsWith(x + '/'))) return true;
  return WP_QUERY.some(k => url.searchParams.has(k));
}

function previewCookie(request) {
  return /(?:^|;\s*)tck_preview=1(?:;|$)/.test(request.headers.get('Cookie') || '');
}

// ---------------------------------------------------------------- site header and footer on the shop pages
// SHELL (wrangler.jsonc "vars"):
//   "off"      cart, checkout and account pages come from WordPress untouched
//   "preview"  only a browser that opened /cart/?tck_shell=on gets the new header and footer
//   "live"     everyone gets them
// Only the header and footer elements are swapped; everything WooCommerce renders stays as it is.
const SHELL_PAGES = ['/cart', '/checkout', '/my-account'];

function wantsShell(request, env, url) {
  const m = env.SHELL || 'off';
  if (m === 'off' || request.method !== 'GET') return false;
  if (m === 'preview' && !/(?:^|;\s*)tck_shell=1(?:;|$)/.test(request.headers.get('Cookie') || '')) return false;
  if (!SHELL_PAGES.some(x => url.pathname === x || url.pathname.startsWith(x + '/'))) return false;
  if (WP_QUERY.some(k => url.searchParams.has(k))) return false;                       // the shop's background calls
  if ((request.headers.get('X-Requested-With') || '') === 'XMLHttpRequest') return false;
  const dest = request.headers.get('Sec-Fetch-Dest');
  return !dest || dest === 'document';                                                 // full page loads only
}

let shellParts = null;
async function withShell(request, env, url, origin) {
  const res = await origin(request);
  try {
    if (!(res.headers.get('Content-Type') || '').includes('text/html')) return res;
    if (!shellParts) {
      const r = await env.ASSETS.fetch(new Request(url.origin + '/assets/shell/shell.json'));
      if (!r.ok) return res;
      shellParts = await r.json();
    }
    const parts = shellParts;
    if (!parts.header || !parts.footer || !parts.head) return res;
    let h = false, f = false;
    const out = new HTMLRewriter()
      .on('head', { element(e) { e.append(parts.head, { html: true }); } })
      .on('header.header', { element(e) { if (!h) { h = true; e.replace(parts.header, { html: true }); } } })
      .on('footer#site-footer', { element(e) { if (!f) { f = true; e.replace(parts.footer, { html: true }); } } })
      .transform(res);
    const r = new Response(out.body, out);
    r.headers.set('X-TCK-Shell', '1');
    return r;
  } catch (err) {
    return res;                                                                        // on any problem the shop page goes out as WordPress sent it
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const mode = env.MODE || 'off';
    const origin = (req) => env.ORIGIN_OVERRIDE                      // local tests only; on Cloudflare the request goes to the WordPress server
      ? fetch(new Request(env.ORIGIN_OVERRIDE + url.pathname + url.search, req))
      : fetch(req);

    if (mode === 'off') return origin(request);

    // switch the preview on or off for this browser
    if (mode === 'preview' && url.searchParams.has('tck_preview')) {
      const on = url.searchParams.get('tck_preview') === 'on';
      return new Response(null, { status: 302, headers: {
        'Location': '/',
        'Set-Cookie': `tck_preview=${on ? 1 : 0}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=${on ? 604800 : 0}`,
        'Cache-Control': 'no-store',
      } });
    }
    if (mode === 'preview' && !previewCookie(request)) return origin(request);

    // switch the new header and footer on the shop pages on or off for this browser (SHELL "preview" only)
    if (env.SHELL === 'preview' && url.searchParams.has('tck_shell')) {
      const on = url.searchParams.get('tck_shell') === 'on';
      url.searchParams.delete('tck_shell');
      return new Response(null, { status: 302, headers: {
        'Location': url.pathname + url.search,
        'Set-Cookie': `tck_shell=${on ? 1 : 0}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=${on ? 604800 : 0}`,
        'Cache-Control': 'no-store',
      } });
    }

    if (toWordPress(url, request.method)) {
      if (wantsShell(request, env, url)) return withShell(request, env, url, origin);
      return origin(request);
    }

    // an old "add to cart" link on any page goes to the cart, which adds the item
    if (url.searchParams.has('add-to-cart')) {
      const q = new URLSearchParams({ 'add-to-cart': url.searchParams.get('add-to-cart') });
      if (url.searchParams.has('quantity')) q.set('quantity', url.searchParams.get('quantity'));
      return Response.redirect(`${url.origin}/cart/?${q}`, 302);
    }
    // the old site's search address
    if (url.pathname === '/' && url.searchParams.has('s')) {
      return Response.redirect(`${url.origin}/search/?q=${encodeURIComponent(url.searchParams.get('s'))}`, 301);
    }

    if (url.pathname === '/api/contact') return contact(request, env, url);

    let res = await env.ASSETS.fetch(request);
    // an address typed without its closing slash moves for good (301), so old links pass their value on
    if (res.status === 307 && res.headers.get('Location')) {
      res = new Response(null, { status: 301, headers: { 'Location': res.headers.get('Location') } });
    }
    // back from the contact form: the result is written into the page, so it shows without JavaScript too
    if (url.pathname === '/contact-us/' && url.searchParams.has('sent')) {
      const ok = url.searchParams.get('sent') === '1';
      const text = ok ? 'Thank you. Your message has been sent and we will reply by email.'
                      : 'Sorry, your message could not be sent. Please email tj@thecankey.com.';
      const out = new HTMLRewriter().on('p.form-note', { element(e) { e.setInnerContent(text); e.setAttribute('data-state', ok ? 'ok' : 'error'); } }).transform(res);
      const r = new Response(out.body, out);
      r.headers.set('Cache-Control', 'private, no-store');
      r.headers.set('X-Robots-Tag', 'noindex');
      return r;
    }
    if (mode === 'preview') {                                       // a preview is never stored by a shared cache
      const r = new Response(res.body, res);
      r.headers.set('Cache-Control', 'private, no-store');
      return r;
    }
    return res;
  },
};

// ---------------------------------------------------------------- contact form
// Secrets (set in Cloudflare, never in the repo): RESEND_API_KEY, TURNSTILE_SECRET (optional).
// Vars: CONTACT_TO, CONTACT_FROM.
const clean = (v, max) => String(v || '').replace(/[\r\n]+/g, ' ').trim().slice(0, max);

async function contact(request, env, url) {
  const back = (ok) => new Response(null, { status: 303, headers: { 'Location': `/contact-us/?sent=${ok ? 1 : 0}#contact-form`, 'Cache-Control': 'no-store' } });
  if (request.method !== 'POST') return new Response('Method not allowed', { status: 405, headers: { 'Allow': 'POST' } });
  let f;
  try { f = await request.formData(); } catch { return back(false); }
  if (clean(f.get('website'), 10)) return back(true);              // the hidden field was filled in: a robot, tell it nothing

  const first = clean(f.get('first_name'), 80), last = clean(f.get('last_name'), 80), email = clean(f.get('email'), 200);
  const message = String(f.get('message') || '').trim().slice(0, 5000);
  if (!first || !last || !message || !/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(email)) return back(false);

  if (env.TURNSTILE_SECRET) {
    const body = new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: String(f.get('cf-turnstile-response') || ''), remoteip: request.headers.get('CF-Connecting-IP') || '' });
    const check = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body });
    if (!(await check.json()).success) return back(false);
  }
  if (!env.RESEND_API_KEY || !env.CONTACT_TO || !env.CONTACT_FROM) return back(false);

  const source = [clean(f.get('source'), 60), clean(f.get('source_other'), 120)].filter(Boolean).join(': ');
  const lines = [
    `Name: ${first} ${last}`, `Email: ${email}`,
    `Phone: ${clean(f.get('phone'), 40) || '-'}`, `Company: ${clean(f.get('company'), 120) || '-'}`,
    `Heard about us: ${source || '-'}`, `Newsletter: ${f.get('newsletter') === 'yes' ? 'yes, please add' : 'no'}`,
    '', message,
  ];
  const send = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { 'Authorization': `Bearer ${env.RESEND_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ from: env.CONTACT_FROM, to: [env.CONTACT_TO], reply_to: email, subject: `Website message from ${first} ${last}`, text: lines.join('\n') }),
  });
  return back(send.ok);
}
