# Final check after go-live, 16 Dec 2026

Everything below was measured, not assumed. Sources: the built site (all 114 pages), the live domain, the
Client Hub (Search Console 90 days to 13 Dec, GA4 landing pages 90 days, insights, nightly site check,
action list, page targets, backlinks), and Lighthouse run locally.

Note on the hub's site check: it last ran at 04:30 UTC on 16 Dec, before go-live, so its 56 "long title"
and 49 "no description" findings describe the old WordPress pages. On the new site every page has a
title of 50 to 60 characters and a description (build check, 115 pages, 0 problems). Tonight's run is the
first one on the new site.

## Verified clean

| Check | Result |
|---|---|
| axe-core WCAG 2.2 A/AA, every page, 1440 and 390 px | 0 violations on 114 pages |
| Sideways scroll at 360, 390, 768, 1024, 1440 px | none on any page |
| One H1, no empty headings or sections, alt on every image, no broken images, no missing files | all 114 pages |
| Structured data | Organization on every page, BreadcrumbList below the homepage, Product with offer and price on all 16 products, BlogPosting on 76 articles, no review markup |
| Old addresses | 172 of 172 end on the right page |
| Headers on the live domain | HSTS, CSP, nosniff, referrer policy, permissions policy, SAMEORIGIN; zstd compression; fonts cached a year |
| Consent on the new pages | default denied before the Google tag; one GA4 tag (G-35WHPB2X20) |
| robots.txt, sitemap (112), llms.txt, 404 | correct on the live domain |
| Lighthouse mobile (local, uncompressed) | Accessibility 100, SEO 100, Best practices 96, Performance 87 home / 91 to 93 other templates |

## Must fix

1. **The new pages send no events to GA4.** Only page views reach GA4 from the new pages. The old site
   recorded key events (82 from homepage visits in 90 days). Not tracked now: contact form sent, phone and
   email clicks, add to cart from a product page, newsletter sign-up. Fix in site.js, then mark the events
   as key events in GA4.
2. **No cookie banner on cart, checkout and account.** Those pages carry WooCommerce's own consent default
   (denied for EU/EEA/UK) and nothing ever updates it, so EU buyers who accepted on the main site are
   still "denied" at checkout, and someone landing on the cart directly gets no choice. Fix: load the same
   banner and consent script in the shop header and footer, and put "Cookie settings" back in that footer.
3. **Typo in Torben's article text on 10 pages:** "the only FOD free oil can opener on the marked" (market).
   Pages: chip detector, customized openers, FunnelCap environment, chip light, Shepherd Aero, FOD vs HUMS,
   seaplane, pilot-introduced FOD, shocking inside, I am FOD aware. The hub's AI check also flags "the only"
   claims (action 35): for Torben to decide whether "the only" stays.
4. **Spam protection on the contact form is a honeypot only.** The skill asks for Turnstile. The code is
   ready; it needs a Turnstile widget in Torben's Cloudflare account (site key in keys.json, secret as a
   Worker secret).

## Should do (from the data)

5. **"Oil can opener" searches are split over 3 to 5 pages.** "oil can opener" (1,054 impressions, position
   6.3), "aviation", "aircraft" and "turbine oil can opener" show the TheCanKey category page, the NATO
   article, the customized-openers article and "shocking inside". The category page earns the clicks
   (261 clicks, 4,200 impressions) and the orders. Give it the search, and move the others' search titles
   and descriptions to their own subject: NATO article to "NSN / procurement", customized article to
   "logo-printed openers". Headlines stay as Torben wrote them.
6. **FOD Bag: product page and news article compete for "fod bag" (254 a month).** The product page sits at
   position 5 to 8 with 0.2% click rate. Give the product page the search, and reposition the 2024 news
   article. "fod bag variants" is rising (48 to 74): only worth answering if there really are variants.
7. **Turbine oil health is rising fast** (207 to 655 impressions in 28 days, 0 clicks, position about 37,
   split over the TCP article, the exposure article and "most common factor"). Make the TCP article the
   owner, link the other two to it, and sharpen its title and description.
8. **FOD as a topic: 2,224 impressions and 1 click in three months.** "FOD Prevention Strategies in Aviation"
   shows 2,361 times at position 19. The 37-page FOD Prevention Guide is the strongest page on the subject
   but sits at 14.8 with a 0.4% click rate. Decide one owner for "FOD prevention in aviation" (the guide is
   the natural one) and link the strategies article into it.
9. **Low click rates at good positions:** chip detector article (position 6.4, 0.8%), "chip detector" and
   "filter debris analysis" rising (9 to 127). Rewrite those search titles and descriptions.
10. **AI answers cite the site but do not name TheCanKey** for four questions (screwdriver safety, tools for
    helicopter operators, metal particles and turbines, preventing FOD when servicing oil). An FAQ answer that
    names TheCanKey on the page the assistants already cite, in Torben's approved wording.

## Launch steps still open

11. Bing Webmaster Tools: import from Search Console, submit the sitemap.
12. Request indexing: homepage, TheCanKey category, Material quality, FOD guide, and the two new articles
    (hub actions 30, 32 and 51; 51 is a duplicate of 32).
13. GA4 admin: link Search Console, filter internal traffic, mark the new key events.
14. Newsletter: one real sign-up to confirm Mailchimp's confirmation email (double opt-in).
15. Test order with refund (card payment through Cloudflare not yet proven).

## Can improve

16. **Homepage speed:** local mobile score 87 (target 90). The 89 KB style sheet blocks rendering (the skill
    asks for critical CSS inline) and the hero image waits 0.6 s to start. The live site compresses it, so
    check tomorrow's figure in the hub before acting.
17. **Cloudflare Web Analytics is not connected to the hub** ("no host"), and Clarity runs nowhere. Cloudflare's
    analytics is free and needs no cookie; switching it on gives the hub traffic data without consent issues.
18. **Bot traffic:** GA4 shows 75 visits with "(not set)" landing page and 1.3% engagement (hub action 22).
    With Cloudflare in front, a rule can challenge the worst sources; GA4 can filter them.
19. **Old guide PDF still in Google:** /wp-content/uploads/2024/12/FOD-prevention-recommendation-guide.pdf
    (289 impressions). A redirect to /fod-guide/ points that traffic at the current guide.
20. **Small structured-data gaps:** FOD guide Article has no datePublished; the FunnelCap bottles article has
    no image in its schema.
21. **"How did you hear about us?"** is on the new contact form; the checkout still lacks it (hub action 28).
22. **Real-device test** (iPhone Safari, Android Chrome) and a WhatsApp link-preview test have not been done.

## Hub actions the new site has already covered (status not changed, waiting for Ellie's OK)

- 86 Avincis Aviation Norway case: on the homepage ("$1,800 in openers, $7 million saved").
- 87 Founder licences and 33 years: on the homepage, "Who is behind it".
- 88 Distributor list: /local-dealer/.
- 28 Contact form part: done (source question); checkout part open.

## Done on 16 Dec 2026 (afternoon)
- Code: GA4 events, cookie banner on shop pages, typo, schema gaps, hero preload (05ea51b); search repositioning, FAQ screwdriver answer, guide link in FOD article sidebar (2f1c24c); CSP for Cloudflare Web Analytics (ce1bd3f); Turnstile widget (454f299).
- Cloudflare: redirect rule, old guide PDF to /fod-guide/ (301); Web Analytics on for thecankey.com (automatic setup); Turnstile widget "TheCanKey contact form" (managed). Secret still to be pasted by Ellie as TURNSTILE_SECRET.
- Search Console: indexing requested for home, TheCanKey category, Material Quality, FOD guide, One Punch, Three Witnesses.
- GA4: Search Console linked. New events can be starred as key events once received.
- Hub: 23, 30, 32, 86, 87, 88 done; 51 closed as duplicate of 32; notes on 22, 28, 35; new actions 92 to 101.
- Checked live: shop pages show the cookie banner and pass consent to GA4; email_click and generate_lead fire; Turnstile and the Web Analytics beacon load with no console errors.
