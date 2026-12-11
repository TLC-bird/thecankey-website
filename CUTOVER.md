# Going live on www.thecankey.com

Checked on 10 December 2026. Facts first, then the steps in order.

## How it works

One small Worker (`worker/index.js`) sits in front of www.thecankey.com.

- Every page of the new site is served from `site/dist`.
- The shop is passed to WordPress untouched, on the same addresses as today:
  `/cart/`, `/checkout/`, `/my-account/`, `/wp-admin/`, `/wp-login.php`, `/wp-content/`,
  `/wp-includes/`, `/wp-json/`, `/xmlrpc.php`, `/wp-cron.php`, every form post, and the shop's background calls
  (`/?wc-ajax=...`, `/?wc-api=...`, `/?rest_route=...`).
- Nothing changes inside WordPress or WooCommerce. No address of the ordering path changes.
- `MODE` in `wrangler.jsonc`: `off` (all WordPress), `preview` (new site only for a browser that opened
  `/?tck_preview=on`), `live` (new site for everyone). Going back is one setting.

## Facts today

| | |
|---|---|
| Nameservers | ns1, ns2, ns3.hyp.net (Domeneshop). The domain is not on Cloudflare yet |
| Web server | 85.92.70.192 (LiteSpeed). `www` is a CNAME to the bare domain |
| Email | MX `smtp.google.com` (Google Workspace). SPF `include:_spf.google.com`. DMARC `p=none` |
| Other records seen | TXT `google-site-verification=...` (Search Console), TXT `linkedin-site-verification=...`, `mail` and `ftp` pointing to the web server |
| DNSSEC | On (DS records are published). Must be switched off before the nameservers change |
| Payments | WooPayments (Stripe). Block cart and block checkout |
| Staging | thecankey.designbyellie.me, Pages project `thecankey-website`, stays as it is |

DNS records cannot be listed from outside. Export the full zone at Domeneshop and compare it line by line
with what Cloudflare imports (look for DKIM and any record not in the table above).

## Timetable for a Monday 14 December launch

| When | What |
|---|---|
| Friday 11 | Steps 1 to 3: backup, add the domain to Cloudflare (DNS only), switch off DNSSEC at Domeneshop |
| Saturday 12, 24 hours later | Step 4: change the nameservers. Test email |
| Sunday 13 | Steps 5 to 7: settings, proxy on, test order, deploy the Worker in preview mode, test the new site |
| Monday 14 | Step 8: `MODE` to `live`. Launch day list |

DNSSEC is the item that cannot be hurried. If it is switched off later than Friday, everything moves a day.

## Contact form (Resend, Torben's own account)

1. Resend: create the account, add the domain thecankey.com, add the DNS records it shows in Cloudflare,
   wait until the domain shows as verified. Create an API key.
2. Cloudflare, Turnstile: add a widget for www.thecankey.com. Put the site key in `site/content/keys.json`
   (it is public) and rebuild. Without a site key the form works with the hidden robot field only.
3. In the `worker` folder: `npx wrangler secret put RESEND_API_KEY` and `npx wrangler secret put TURNSTILE_SECRET`.
4. The message goes from `website@thecankey.com` to `tj@thecankey.com` (change in `worker/wrangler.jsonc`).
   A reply goes to the visitor. A ticked newsletter box shows as a line in the email until Mailchimp is connected.

## Steps

Nothing in steps 1 to 6 changes what visitors see.

1. Back up WordPress (files and database).
2. Add thecankey.com to Cloudflare. Compare the imported records with the Domeneshop export. Set the web
   records (`@`, `www`) to DNS only for now. Keep every email and verification record.
3. Switch off DNSSEC at Domeneshop. Wait at least 24 hours, until the DS records are gone.
4. Change the nameservers at Domeneshop to the two Cloudflare gives. Wait until Cloudflare shows the domain as
   active. Send and receive a test email on tj@ and ellie@.
5. Cloudflare settings: SSL/TLS Full (strict), Always Use HTTPS on, Bot Fight Mode off (it can block
   WooPayments, Jetpack and the FedEx connection), Block AI bots off, managed robots.txt off,
   Email Address Obfuscation off, Rocket Loader off.
6. Set `@` and `www` to Proxied. The site is still WordPress, now through Cloudflare. Check: home page, WordPress
   login, one test order paid and refunded, FedEx order sync, a Mailchimp signup. Leave it a day.
7. Deploy the Worker with `MODE` `preview` (`cd worker && npx wrangler deploy`), then add the route `www.thecankey.com/*`.
   Everyone still gets WordPress. Open `https://www.thecankey.com/?tck_preview=on` and test the new site on
   the real domain (list below). `/?tck_preview=off` switches it off again.
8. Set `MODE` to `live` and deploy. Purge the Cloudflare cache.
9. Launch day list below.

Going back at any point after step 7: set `MODE` to `off`, or remove the route.

## Test in preview mode (step 7)

- Home, a product, a category, an article, FAQ, contact, the guide, search, a missing page (must be a 404)
- Add to cart from three products (one with a minimum quantity), cart, checkout, pay, order email, refund
- Account: log in, order list, lost password
- WordPress admin: log in, edit a product, save
- A PDF (catalog), a datasheet, the three article videos
- Old addresses: `tools/legacy_urls.txt`, each one ends on a page that returns 200
- Cookie banner: before a choice no analytics cookies; after Accept, a visit shows in GA4 real time
- Contact form sends and arrives
- PageSpeed (mobile) for the home page, a product page and an article
- A real iPhone and a real Android phone

## Launch day (after step 8)

- `https://www.thecankey.com/robots.txt` shows the site's own lines only, with the sitemap line
- Search Console: submit `https://www.thecankey.com/sitemap.xml`, remove `sitemap_index.xml`,
  request indexing for the home page, the three category pages and the top articles
- Bing Webmaster Tools: add the site, submit the sitemap
- Check `http://`, the bare domain and `www` all end on `https://www.thecankey.com/` in one step
- Link preview in WhatsApp and the Facebook Sharing Debugger
- Record the baseline: Search Console clicks and positions for the priority terms, GA4 visits and orders

## Afterwards

- Search Console daily in week one, then weekly for six weeks: 404s, indexing, crawl stats
- Rankings against the baseline at weeks 2, 4 and 6
- Redirects stay for good
- Prices: the product pages read `site/content/pricing.json`. When a price or quantity discount changes in
  WooCommerce, update that file and rebuild, or the page shows the old price while the cart charges the new one
- WordPress stays switched on: it runs the shop and serves `/wp-content/` (29 PDFs and images and three videos
  that the new pages link to)
