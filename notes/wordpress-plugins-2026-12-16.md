# WordPress plugins switched off, 16 Dec 2026 (about 12:30 CET)

Done in WP admin with Ellie's go-ahead ("switch off what is safe and def not needed").
They only served pages that the new static site now answers. None of them appeared in the
content of cart, checkout or account (checked before switching off). Deactivated, not deleted:
Plugins > Inactive > Activate brings any of them back.

| Plugin | Why it is not needed |
|---|---|
| Contact Form 7 | The contact form now sends through the Worker and Resend |
| Ultra Addons for Contact Form 7 | Add-on for Contact Form 7 |
| WP Google Map Plugin | The map was on the old Global footprint page; the new page has its own map |
| WPForms Lite | No WPForms form on any page WordPress still serves |
| Ultimate Addons for WPBakery (second round, about 12:40) | Nothing of it on cart, checkout or account; Ellie OK |
| Google for WooCommerce (second round) | Merchant Center not set up; Ellie OK |
| Site Kit (second round) | Loaded a second Google tag (GT-WRHXW2C4) and its own order events on the shop pages, next to Google Analytics for WooCommerce, so orders could be counted twice. The new pages carry their own Analytics tag. Ellie OK |

Effect on /my-account/ (logged out): script files 51 to 33, style sheets 18 to 10; Google Maps, reCAPTCHA and the second Google tag no longer load.
Analytics on the shop pages after the change: one tag, G-35WHPB2X20, from Google Analytics for WooCommerce (with consent defaults), which also sends the order events.
Checked after: account login form, cart (add, remove), checkout (fields, EU VAT field, card fields, bank transfer, Place Order).

Kept on purpose (needed by the shop, or not proven unneeded):
WooCommerce, WooPayments, Stripe gateway, Checkout Field Editor (EU VAT field), Custom Checkout Fields,
Checkout Files Upload (logo upload), Discount Rules (quantity tiers), Min Max Quantity, Fixed Quantity,
Product Addons, PDF Invoices and Packing Slips (+ templates), Mailchimp for WooCommerce, MC4WP
(checkout newsletter box), WP Mail SMTP (order emails), Google Analytics for WooCommerce, Code Snippets,
LiteSpeed Cache, Limit Login Attempts, UpdraftPlus, WooCommerce.com Update Manager, Yoast (shop page
breadcrumbs and noindex), WPBakery (button on the cart page), Neve Pro (theme), Sparks (Wish List tab in
customer accounts).

Still to decide: Sparks (do any customers use the wish list?).
