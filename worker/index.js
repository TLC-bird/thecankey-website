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
  '/cart', '/checkout', '/my-account', '/products/shop',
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

    if (toWordPress(url, request.method)) return origin(request);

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

    if (url.pathname === '/api/contact') {
      // The contact form handler is not built yet (waiting for the choice of mail service).
      return new Response('The contact form is not connected yet. Please email tj@thecankey.com.', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
    }

    let res = await env.ASSETS.fetch(request);
    // an address typed without its closing slash moves for good (301), so old links pass their value on
    if (res.status === 307 && res.headers.get('Location')) {
      res = new Response(null, { status: 301, headers: { 'Location': res.headers.get('Location') } });
    }
    if (mode === 'preview') {                                       // a preview is never stored by a shared cache
      const r = new Response(res.body, res);
      r.headers.set('Cache-Control', 'private, no-store');
      return r;
    }
    return res;
  },
};
