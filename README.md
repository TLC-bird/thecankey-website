# thecankey-website

Static front end for thecankey.com, built for Cloudflare Pages. The shop, cart, checkout and account stay on WooCommerce.

## Build

    pip install -r requirements.txt
    cd site
    python3 build.py --staging   # thecankey.designbyellie.me: noindex, shop links go to the live site -> site/dist-staging
    python3 build.py             # production -> site/dist
    python3 build.py --preview   # flat preview files -> site/dist-preview
    python3 ../tools/check.py dist   # titles, descriptions, headings, links, images, schema

## Where things are

- `site/build.py`, `site/pages4.py`, `site/pages5.py`: templates and the build
- `site/assets/`: CSS, JS, fonts, images, documents
- `site/content/`: navigation, prices, titles and descriptions, redirects, new articles
- `out/content/site.json`: the signed-off content taken from the WordPress site
- `raw/media/`: original images; the build writes WebP sizes into `assets/media/`

## Staging

Cloudflare Pages project, production branch `main`, no build command, output directory `site/dist-staging`.
