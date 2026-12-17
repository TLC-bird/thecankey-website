"""Build thecankey.com static pages from content/site.json.

    python3 build.py                 production build into dist/      (root-relative links, GA4 on)
    python3 build.py --preview       preview build into dist-preview/ (relative assets, links to the live site, no GA4)
    python3 build.py --only /path/   build a single page (repeatable)

Stops on the first error and never leaves a half-built output folder.
"""
import json, re, hashlib, sys, math, shutil, os, html as H
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image

ROOT = Path(__file__).parent
SITE = 'https://www.thecankey.com'
GA4 = 'G-35WHPB2X20'
PREVIEW = '--preview' in sys.argv
V4 = '--v4-about' in sys.argv
ONLY = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--only']
STAGING = '--staging' in sys.argv   # thecankey.designbyellie.me: production layout, never indexed, shop and unbuilt pages on the live site
OUT = ROOT / ('dist-preview' if PREVIEW else 'dist-staging' if STAGING else 'dist')
BUILT = set()
RAW_MEDIA = ROOT.parent / 'raw' / 'media'
CACHE = ROOT / '.cache'          # originals pulled from wp-content
WIDTHS = (480, 768, 1200, 1600)

DATA = json.load(open(ROOT.parent / 'out' / 'content' / 'site.json'))
MEDIA = json.load(open(ROOT.parent / 'raw' / 'media_sizes.json'))
NAV = json.load(open(ROOT / 'content' / 'nav.json'))
RELATED = json.load(open(ROOT / 'content' / 'related.json'))
PAGES = {p['path']: p for p in DATA['pages']}
# 16 Dec 2026, Torben: the lab percentages "open questions"; outside the lab report table on Material quality the site just says FOD-free
TEXT_FIXES = {
    '/oil-debris-analysis-three-witnesses/': [
        ('Laboratories certified FOD-free: 0.00023% new, 0.00032% used, no metal particles by microscopy.',
         'Laboratories certified FOD-free, no metal particles by microscopy.')],
    '/netjets-fod-prevention/': [
        ('Laboratories. The certification showed particle levels of 0.00023 percent on new openers and 0.00032 percent after use, with no metal particles detectable by microscopy.',
         'Laboratories, with no metal particles detectable by microscopy.')],
    '/the-moment-oil-quality-ends/': [
        ('<li>New TheCanKey: 0.00023% weight deposited in the oil.</li>\n<li>Used TheCanKey: 0.00032% weight deposited in the oil.</li>',
         '<li>New and used TheCanKey: Saybolt certified FOD-free.</li>')],
    '/product/thecankey-fod-logo/': [
        ('Saybolt oil labs in Denmark:</p>\n<table>\n<tr>\n<td>\n<p>0.00023%</p>\n<p>weight deposited by a new TheCanKey</p>\n</td>\n<td>\n<p>0.00032%</p>\n<p>weight deposited by a used TheCanKey</p>\n</td>\n</tr>\n</table>',
         'Saybolt oil labs in Denmark. Both are certified FOD-free.</p>'),
        (' The minimal weight deposited is simply from handling.', '')],
}
# a typo repeated in Torben's article texts ("on the marked"), fixed everywhere it occurs
_typo = [_p for _p in PAGES.values() if ' on the marked.' in (_p.get('html') or '')]
assert len(_typo) >= 10, len(_typo)   # 12 in the export: 10 live pages plus 2 merged ones
for _p in _typo: _p['html'] = _p['html'].replace(' on the marked.', ' on the market.')
for _path, _pairs in TEXT_FIXES.items():
    for _a, _b in _pairs:
        assert PAGES[_path]['html'].count(_a) == 1, (_path, _a[:60])
        PAGES[_path]['html'] = PAGES[_path]['html'].replace(_a, _b)
for _path, _m in json.load(open(ROOT / 'content' / 'meta.json')).items():   # title and description fixes for the health check (50-60 / 150-160)
    if 't' in _m: PAGES[_path]['meta_title'] = _m['t']
    if 'd' in _m: PAGES[_path]['meta_description'] = _m['d']
ORG, PERSON = DATA['organization'], DATA['person']
ORG['vatID'] = 'DK29509867'   # as in the live site footer

esc = lambda s: H.escape(str(s or ''), quote=True)


# ---------------------------------------------------------------- urls
def asset(p):
    """Asset url: root-relative in production, relative to the page in preview (preview pages sit at the root)."""
    return ('' if PREVIEW else '/') + p.lstrip('/') + _ver(p)

_vers = {}
def _ver(p):
    """Style sheets and scripts carry a short content hash, so a browser never keeps an old copy after a change."""
    if not p.endswith(('.css', '.js')) or '/vendor/' in p: return ''
    if p not in _vers:
        f = ROOT / p.lstrip('/')
        _vers[p] = ('?v=' + hashlib.sha1(f.read_bytes()).hexdigest()[:8]) if f.exists() else ''
    return _vers[p]

PREVIEW_FILES = {}

def link(p):
    """Internal page link. In preview, pages built in this run link to each other; the rest open on the live site."""
    if not p or p.startswith(('http', 'mailto:', 'tel:', '#')): return p
    if PREVIEW:
        base, _, frag = p.partition('#')
        if base in PREVIEW_FILES: return PREVIEW_FILES[base] + ('#' + frag if frag else '')
        return SITE + p
    if STAGING and p.startswith('/'):
        base = p.split('#')[0].split('?')[0]
        if base not in BUILT and not base.startswith('/assets/'): return SITE + p
    return p

def canonical(p): return SITE + p


# ---------------------------------------------------------------- images
_done = {}
def media_variants(src):
    """Turn a wp-content image into local WebP files at a few widths.
    Returns (srcset, default_src, w, h) or None when no original is available (then the wp-content url passes through)."""
    if src in _done: return _done[src]
    rel = src.replace('/wp-content/uploads', '')
    cand = [RAW_MEDIA / rel.lstrip('/')]
    stem = re.sub(r'\.(jpe?g|png|webp|gif|avif)$', '', rel, flags=re.I)
    plain = re.sub(r'-\d+x\d+$', '', Path(stem).name)                                   # name without a WordPress size suffix
    folder = (RAW_MEDIA / stem.lstrip('/')).parent
    same = re.compile(re.escape(plain) + r'(-\d+x\d+)?\.(jpe?g|png|webp|gif|avif)$', re.I)
    copies = [f for f in folder.glob(plain + '*') if same.fullmatch(f.name)] if folder.exists() else []
    cand += sorted(copies, key=lambda f: Image.open(f).width, reverse=True)              # largest copy we fetched
    found = next((c for c in cand if c.exists()), None)
    if not found: _done[src] = None; return None
    im = Image.open(found)
    im = im.convert('RGBA') if im.mode in ('P', 'LA', 'RGBA') else im.convert('RGB')
    base = re.sub(r'-\d+x\d+$', '', Path(stem).name)
    base = re.sub(r'[^A-Za-z0-9._-]', '-', base)                                        # web-safe file names
    outdir = OUT / 'assets' / 'media' / Path(rel).parent.relative_to('/')
    outdir.mkdir(parents=True, exist_ok=True)
    widths = [w for w in WIDTHS if w < im.width] + [min(im.width, WIDTHS[-1])]
    parts = []
    for w in sorted(set(widths)):
        h = round(im.height * w / im.width)
        f = outdir / f'{base}-{w}.webp'
        c = CACHE / f.relative_to(OUT)                       # encoded once, reused by later builds
        if not c.exists() or c.stat().st_mtime < found.stat().st_mtime:   # re-encode when the original changed
            c.parent.mkdir(parents=True, exist_ok=True)
            im.resize((w, h), Image.LANCZOS).save(c, 'WEBP', quality=82, method=6)
        if not f.exists(): shutil.copy2(c, f)
        parts.append((w, asset(str(f.relative_to(OUT)))))
    srcset = ', '.join(f'{u} {w}w' for w, u in parts)
    default = next((u for w, u in parts if w >= 768), parts[-1][1])
    r = (srcset, default, im.width, im.height)
    _done[src] = r
    return r

def img_tag(src, alt, w=None, h=None, sizes='100vw', eager=False, cls=''):
    v = media_variants(src)
    if v:
        srcset, default, iw, ih = v
        w, h = w or iw, h or ih
        s = f'src="{default}" srcset="{srcset}" sizes="{sizes}"'
    else:
        s = f'src="{esc(src if not PREVIEW else SITE + src)}"'
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ''
    return f'<img {s} alt="{esc(alt)}" width="{w}" height="{h}" {load}{c}>'


# ---------------------------------------------------------------- body clean-up
INLINE = {'a', 'em', 'strong', 'b', 'i', 'span', 'br', 'sup', 'sub', 'code', 'abbr', 'mark', 'small'}

def body_html(raw):
    """Old WordPress markup to clean article HTML: loose text into paragraphs,
    image + italic caption into figure + figcaption, every image responsive."""
    soup = BeautifulSoup(raw, 'html.parser')
    out, buf = [], []
    def flush():
        txt = ''.join(str(x) for x in buf).strip()
        if txt: out.append(f'<p>{txt}</p>')
        buf.clear()
    nodes = list(soup.contents)
    i = 0
    while i < len(nodes):
        n = nodes[i]
        is_img_block = isinstance(n, Tag) and (n.name == 'img' or (n.name == 'p' and n.find('img') and not n.get_text(strip=True)))
        if is_img_block:
            flush()
            im = n if n.name == 'img' else n.find('img')
            j = i + 1
            while j < len(nodes) and isinstance(nodes[j], NavigableString) and not nodes[j].strip(): j += 1
            cap = None
            if j < len(nodes) and isinstance(nodes[j], Tag) and nodes[j].name == 'em':
                cap = nodes[j].decode_contents().strip(); i = j
            w, h = int(im.get('width') or 0) or None, int(im.get('height') or 0) or None
            narrow = ' class="narrow"' if (w and w < 560) or (w and h and h > w) else ''
            figure = f'<figure{narrow}>' + img_tag(im['src'], im.get('alt', ''), w, h, sizes='(min-width: 1024px) 420px, 100vw')
            if cap: figure += f'<figcaption>{cap}</figcaption>'
            out.append(figure + '</figure>')
        elif isinstance(n, NavigableString) or (isinstance(n, Tag) and n.name in INLINE):
            buf.append(n)
        else:
            flush(); out.append(str(n))
        i += 1
    flush()
    s = '\n'.join(out)
    s = re.sub(r'<p>\s*(<br\s*/?>\s*)+', '<p>', s)
    s = re.sub(r'(<br\s*/?>\s*)+</p>', '</p>', s)
    s = re.sub(r'href="(/[^"]*)"', lambda m: f'href="{link(m.group(1))}"', s)
    return s


TEXTY = {'p', 'ul', 'ol', 'blockquote', 'h3', 'table'}

def layout_rows(html_text, max_text=3):
    """Desktop layout: each figure sits in the right column beside the text that follows it
    (or, if nothing follows, the text just before it). Text always starts on the same left edge.
    Headings and order panels run full width and break a row. Source order is kept for phones."""
    soup = BeautifulSoup(html_text, 'html.parser')
    blocks = [b for b in soup.contents if isinstance(b, Tag)]
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        if b.name == 'figure':
            follow = []
            j = i + 1
            while j < len(blocks) and blocks[j].name in TEXTY and len(follow) < max_text:
                follow.append(blocks[j]); j += 1
            if not follow:                      # nothing after it: pair with the text just before
                while out and out[-1][0] == 'text' and len(follow) < max_text:
                    follow.insert(0, out.pop()[1])
            txt = ''.join(str(x) for x in follow)
            out.append(('row', f'<div class="row"><div class="txt">{txt}</div>{b}</div>'))
            i = j
        elif b.name in TEXTY:
            out.append(('text', b)); i += 1
        else:
            out.append(('full', b)); i += 1
    return '\n'.join(str(x) for _, x in out)


# ---------------------------------------------------------------- icons
ICON = {
 'cart': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 4h2l2.4 11.2a1.5 1.5 0 0 0 1.5 1.2h8.7a1.5 1.5 0 0 0 1.5-1.1L21 8H6.2"/><circle cx="9.5" cy="20" r="1.3"/><circle cx="17.5" cy="20" r="1.3"/></svg>',
 'chev': '<svg class="chev" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5"/></svg>',
 'menu': '<svg class="b-open" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg><svg class="b-close" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
 'user': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg>',
 'cal': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15" rx="1.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/></svg>',
 'clock': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
 'copy': '<svg class="cp" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="1.5"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/></svg><svg class="ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M5 12.5 10 17l9-10"/></svg>',
 'link': '<svg class="cp" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg><svg class="ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M5 12.5 10 17l9-10"/></svg>',
 'share': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3M7.5 7.5 12 3l4.5 4.5M5 12v7.5A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V12"/></svg>',
 'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
 'download': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>',
 'LinkedIn': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5ZM3 9.75h4v11H3v-11Zm6.5 0h3.8v1.5h.05c.53-1 1.83-1.8 3.77-1.8 4 0 4.88 2.4 4.88 5.6v5.7h-4v-5c0-1.2 0-2.75-1.7-2.75s-1.95 1.3-1.95 2.65v5.1h-4v-11Z"/></svg>',
 'Facebook': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13.5 21v-7.5h2.6l.4-3H13.5V8.6c0-.87.26-1.46 1.5-1.46H16.6V4.46A21 21 0 0 0 14.3 4.3c-2.3 0-3.8 1.4-3.8 3.9v2.3H8v3h2.5V21h3Z"/></svg>',
 'YouTube': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21.6 7.2a2.5 2.5 0 0 0-1.76-1.77C18.25 5 12 5 12 5s-6.25 0-7.84.43A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.76 1.77C5.75 19 12 19 12 19s6.25 0 7.84-.43a2.5 2.5 0 0 0 1.76-1.77A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8ZM10 15V9l5.2 3L10 15Z"/></svg>',
 'X': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.8 3h3.1l-6.8 7.7L22 21h-6.2l-4.9-6.3L5.3 21H2.2l7.3-8.3L2 3h6.4l4.4 5.8L17.8 3Zm-1.1 16.2h1.7L7.4 4.7H5.6l11.1 14.5Z"/></svg>',
 'WhatsApp': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2.5a9.4 9.4 0 0 0-8.1 14.2L2.5 21.5l4.9-1.3A9.4 9.4 0 1 0 12 2.5Zm0 17.1a7.7 7.7 0 0 1-3.9-1.1l-.3-.2-2.9.8.8-2.8-.2-.3A7.7 7.7 0 1 1 12 19.6Zm4.2-5.8c-.2-.1-1.4-.7-1.6-.8s-.4-.1-.5.1-.6.8-.7.9-.3.2-.5.1a6.3 6.3 0 0 1-3.1-2.7c-.2-.4.2-.4.7-1.3a.4.4 0 0 0 0-.4l-.7-1.7c-.2-.5-.4-.4-.5-.4h-.5a.9.9 0 0 0-.7.3 2.8 2.8 0 0 0-.9 2.1 4.9 4.9 0 0 0 1 2.6 11.2 11.2 0 0 0 4.3 3.8c1.6.7 2.2.7 3 .6a2.6 2.6 0 0 0 1.7-1.2 2.1 2.1 0 0 0 .1-1.2c0-.1-.2-.2-.4-.3Z"/></svg>',
 'Email': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="m3.5 6 8.5 7 8.5-7"/></svg>',
}


# ---------------------------------------------------------------- shared parts
def head(p, title, desc, image=None, og_type='article', extra_ld=()):
    url = canonical(p['path'])
    img = image or {'url': SITE + '/assets/img/og-default.jpg', 'w': 1200, 'h': 630, 'alt': 'TheCanKey FOD prevention products'}
    robots = '<meta name="robots" content="noindex">\n' if PREVIEW else ''
    ld = json.dumps({'@context': 'https://schema.org', '@graph': [ORG, PERSON, *extra_ld]}, ensure_ascii=False).replace('</', '<\\/')
    ga = '' if PREVIEW else f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA4}"></script>\n'
    return f'''<!DOCTYPE html>
<html lang="en-US">
<head>
<script>document.documentElement.classList.add('js')</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="TheCanKey">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{esc(img['url'])}">
<meta property="og:image:width" content="{img['w']}">
<meta property="og:image:height" content="{img['h']}">
<meta property="og:image:alt" content="{esc(img['alt'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="{asset('favicon.ico')}" sizes="any">
<link rel="icon" href="{asset('assets/img/favicon-32.png')}" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{asset('apple-touch-icon.png')}">
<meta name="apple-mobile-web-app-title" content="TheCanKey">
<link rel="preload" href="{asset('assets/fonts/archivo-latin-600-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{asset('assets/fonts/source-serif-4-latin-400-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset('assets/css/site.css')}">
<link rel="stylesheet" href="{asset('assets/vendor/cookieconsent.css')}" media="print" onload="this.media='all'">
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('consent','default',{{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',wait_for_update:500}});gtag('js',new Date());gtag('config','{GA4}');window.TCK_COOKIE_URL='{link('/cookie-policy/')}';</script>
{ga}<script type="application/ld+json">{ld}</script>
</head>'''

PREVIEW_NAMES = {'/articles/': 'Articles (all, with filters)', '/oil-debris-analysis-three-witnesses/': 'Article: Oil debris analysis', '/turbine-engine-oil-analysis-interpretation/': 'Article (draft): SOAP oil analysis', '/author/torben-biehl-jensen/': 'Author: Torben', '/search/': 'Search', '/?a': 'Homepage option A: the story', '/?b': 'Homepage option B: shop first', '/?c': 'Homepage option C: the evidence', '/?d': 'Homepage option D: results first', '/?e': 'Homepage', '/about-us/': 'About', '/material-quality/': 'Material quality', '/contact-us/': 'Contact', '/nato-stock-number-fod-free-turbine-oil-can-opener/': 'Article'}

def preview_bar():
    if not PREVIEW or len(PREVIEW_FILES) < 2: return ''
    # articles are reached from the Articles page; only the two examples are listed here
    shown = {p: f for p, f in PREVIEW_FILES.items() if PAGES.get(p, {}).get('type') != 'post' or p in PREVIEW_NAMES}
    items = ''.join(f'<li><a href="{f}">{esc(PREVIEW_NAMES.get(p) or PAGES.get(p, {}).get("h1") or p)}</a></li>' for p, f in shown.items())
    return f'<details class="pv-bar"><summary>Preview pages ({len(shown)})</summary><ul>{items}</ul></details>'

CAT_PDF = '/wp-content/uploads/2026/07/TheCanKey_Catalogue_2026.pdf'
MEGA = {
    'buy': ([('Order direct', '/products/', 'Prices shown online. Worldwide delivery with DHL and FedEx.',
              [('All products and prices', '/products/'), ('Delivery and returns', '/delivery-and-returns/'), ('Contact us', '/contact-us/')]),
             ('Buy from a distributor', '/local-dealer/', 'Aviation shops in the Americas, Europe and Africa.',
              [('Find a distributor', '/local-dealer/'), ('In the Americas', '/local-dealer/?region=americas'), ('In Europe', '/local-dealer/?region=europe'), ('In Africa', '/local-dealer/?region=africa')])],
            ('Larger or printed order?', 'Ask for a quote with your quantity and logo.', 'Ask for a quote', '/contact-us/', None)),
    'resources': ([('Articles', '/articles/', 'FOD prevention articles by Torben Biehl Jensen.',
                    [('Latest articles', '/articles/'), ('Engine health', '/articles/?topic=engine-health'), ('Oil servicing', '/articles/?topic=oil-servicing'), ('Client stories', '/articles/?topic=client-stories')]),
                   ('Learn', '/knowledge-hub/', 'Guides, answers and videos.',
                    [('FAQ', '/faq/'), ('Knowledge hub', '/knowledge-hub/'), ('2026 catalog (PDF)', CAT_PDF), ('YouTube channel', 'https://www.youtube.com/@TheCanKeyFOD')])],
                  ('FOD Prevention Guide', 'A free 37-page guide to preventing FOD in turbine oil servicing.', 'Get the FOD Guide', '/fod-guide/', None)),
    'about': ([('TheCanKey', '/about-us/', 'Aircraft engineers making FOD prevention products since 2006.',
                [('About us', '/about-us/'), ('Why choose TheCanKey', '/why-choose-thecankey/'), ('Global footprint', '/global-footprint/'), ('Meet Torben', '/author/torben-biehl-jensen/')]),
               ('Quality', '/material-quality/', 'Tested by Saybolt Laboratories.',
                [('Material quality', '/material-quality/'), ('Quality manual QM-001', '/material-quality/#s-qm'), ('Contact us', '/contact-us/')])],
              ('Saybolt certified FOD-free', 'Tested new and after 150 openings by Saybolt Laboratories.', 'See the test results', '/material-quality/', None)),
}

def _thumb(src, alt=''):
    """Small menu photo: one size, no srcset (keeps every page light); loads only when its menu opens."""
    f = RAW_MEDIA / src.replace('/wp-content/uploads/', '')
    if not f.exists(): f = f.with_suffix('.webp')
    w, h = Image.open(f).size if f.exists() else (640, 480)          # the photo's real shape, so the frame can match it
    t = img_tag(src, alt, w, h, sizes='240px')
    t = re.sub(r' (srcset|sizes)="[^"]*"', '', t)
    return t if 'loading=' in t else t.replace('<img ', '<img loading="lazy" ', 1)

MEGA_FEATURE_IMG = {'products': '/wp-content/uploads/2024/09/cankeys-1024x691.webp', 'buy': '/wp-content/uploads/2023/09/printed-keys.webp',
                    'resources': '/wp-content/uploads/2026/07/screwdriver-tip-debris.webp', 'about': '/wp-content/uploads/2026/12/torben-ec120-helicopter.jpg'}

def mega_feature(key, title, text, cta, url, big=None, icon=''):
    big = f'<strong class="mf-big">{big}</strong>' if big else ''
    return (f'<div class="mega-feature"><span class="mf-img">{_thumb(MEGA_FEATURE_IMG[key])}</span>{big}<b>{esc(title)}</b><span class="mf-t">{esc(text)}</span>'
            f'{btn4(cta, url)}</div>')

def mega_col(title, url, note, items, thumb=None):
    ext = lambda u: ' rel="noopener" target="_blank"' if u.startswith('http') else ''
    th = f'<a class="mc-img" href="{link(url)}" tabindex="-1" aria-hidden="true">{_thumb(thumb)}</a>' if thumb else ''
    li = ''.join(f'<li><a href="{link(lu)}"{ext(lu)}>{esc(lt)}</a></li>' for lt, lu in items)
    return f'<div class="mega-col">{th}<p class="mega-title"><a href="{link(url)}">{esc(title)}</a></p><p class="mega-note">{esc(note)}</p><ul>{li}</ul></div>'

def mega_panel(key):
    if key == 'products':
        img = {name: src for u, name, src, alt in CAT_CARDS}
        cols = ''.join(mega_col(c['title'], c['url'], c['note'], c['items'], img.get(c['title'])) for c in NAV['products'])
        feat = mega_feature('products', '2026 catalog', 'Every product, size and print option in one PDF.', 'Download', CAT_PDF)
        n = 'five'
    else:
        cs, (title, text, cta, url, big) = MEGA[key]
        cols = ''.join(mega_col(t, u, note, items) for t, u, note, items in cs)
        feat = mega_feature(key, title, text, cta, url, big)
        n = 'three'
    return f'<div class="panel"><div class="wrap mega-in mega-{n}">{cols}{feat}</div></div>'

def header(current=None):
    return f'''<body>
<a class="skip" href="#main">Skip to content</a>{preview_bar()}
<header class="site-header"><div class="utility"><div class="wrap">
<div class="u-contact"><a href="mailto:tj@thecankey.com">tj@thecankey.com</a><a href="tel:+4550910101">+45 50 91 01 01</a></div>
<div class="u-account"><a href="{link('/my-account/')}">Account</a></div>
</div></div>
<div class="wrap bar">
<a class="logo" href="{link('/')}"><img src="{asset('assets/img/thecankey-logo.webp')}" width="400" height="122" alt="TheCanKey, FOD Prevention Products, 20 years"></a>
<nav class="nav" id="site-nav" aria-label="Main">
<ul>
<li><details class="mega"><summary>Products {ICON['chev']}</summary>{mega_panel('products')}</details></li>
<li><details class="mega"><summary>Where to buy {ICON['chev']}</summary>{mega_panel('buy')}</details></li>
<li><details class="mega"><summary>Articles and guides {ICON['chev']}</summary>{mega_panel('resources')}</details></li>
<li><details class="mega"><summary>About {ICON['chev']}</summary>{mega_panel('about')}</details></li>
</ul>
<div class="mobile-cta"><a class="btn btn-primary" href="{link('/contact-us/')}">Contact us</a></div>
</nav>
<div class="header-actions">
<a class="icon-link" href="{link('/cart/')}" aria-label="Cart">{ICON['cart']}</a>
<a class="btn btn-primary" href="{link('/contact-us/')}">Contact us</a>
<button class="burger" type="button" aria-controls="site-nav" aria-expanded="false" aria-label="Open menu">{ICON['menu']}</button>
</div>
</div></header>'''

def breadcrumbs(items):
    li = []
    for i, c in enumerate(items):
        if i == len(items) - 1: li.append(f'<li><span aria-current="page">{esc(c["name"])}</span></li>')
        else: li.append(f'<li><a href="{link(c["url"])}">{esc(c["name"])}</a></li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(li)}</ol></nav>'

def crumbs_ld(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': c['name'], 'item': canonical(c['url'])} for i, c in enumerate(items)]}

# Newsletter signup: posts straight to the Mailchimp audience "TheCanKey ApS" (address read from the account on 16 Dec 2026)
MC_ACTION = 'https://thecankey.us18.list-manage.com/subscribe/post?u=fe7efaa689725f34e2a5608c1&amp;id=fa1d39e724'
NEWSLETTER = f'''<div class="f-news"><div class="f-news-text"><h2 id="f-news-h">Newsletter</h2><p>Get new articles by email. About one a month. Unsubscribe any time.</p></div>
<form class="f-form" action="{MC_ACTION}" method="post" target="_blank" aria-labelledby="f-news-h">
<label for="f-email">Email address</label>
<div class="f-row"><input id="f-email" type="email" name="EMAIL" autocomplete="email" required><button class="btn btn-primary" type="submit">Subscribe</button></div>
<div class="f-hp" aria-hidden="true"><input type="text" name="b_fe7efaa689725f34e2a5608c1_fa1d39e724" tabindex="-1" value="" autocomplete="off"></div>
</form></div>'''

def footer():
    col = lambda title, items: f'<div class="f-col"><h2>{title}</h2><ul>' + ''.join(f'<li><a href="{link(u)}">{esc(t)}</a></li>' for t, u in items) + '</ul></div>'
    products = [(c['title'], c['url']) for c in NAV['products']] + [('All products', '/products/')]
    company = [('About us', '/about-us/'), ('Material quality', '/material-quality/'), ('Global footprint', '/global-footprint/'), ('Find a distributor', '/local-dealer/'), ('Become a distributor', '/retailer/'), ('Delivery and returns', '/delivery-and-returns/'), ('Contact us', '/contact-us/')]
    social = ''.join(f'<a href="{u}" aria-label="TheCanKey on {n}" rel="noopener" target="_blank">{ICON[n]}</a>' for n, u in NAV['social'])
    return f'''<footer class="site-footer"><div class="wrap">
<div class="f-top">
<div class="f-brand"><img src="{asset('assets/img/thecankey-logo-white.webp')}" width="400" height="122" alt="" loading="lazy" decoding="async">
<p>Certified FOD-free oil servicing tools for aircraft engineers, from TheCanKey ApS since 2006.</p><p class="f-proof">Saybolt certified FOD-free. NATO Stock Number 7240-22-619-5935.</p>
<address>TheCanKey ApS<br>Pallasvej 99, 6960 Hvide Sande, Denmark<br>VAT No.: DK29509867<br><a href="mailto:tj@thecankey.com">tj@thecankey.com</a><br><a href="tel:+4550910101">+45 50 91 01 01</a></address>
<div class="f-social">{social}</div></div>
{col('Products', products)}
{col('Company', company)}
{col('Articles and guides', [(t, u) for t, u in NAV['resources']] + [('YouTube channel', 'https://www.youtube.com/@TheCanKeyFOD')])}
</div>
{NEWSLETTER}
<div class="f-bottom"><span>&copy; {datetime.now().year} TheCanKey ApS</span>
<div class="legal"><a href="{link('/privacy-policy/')}">Privacy policy</a><a href="{link('/terms-and-conditions/')}">Terms and conditions</a><a href="{link('/cookie-policy/')}">Cookie policy</a><button type="button" class="js-only" data-cc="show-preferencesModal">Cookie settings</button></div>
<span class="by">Website by <a href="https://designbyellie.me" rel="noopener" target="_blank">Design By Ellie</a></span></div>
</div></footer>
<script src="{asset('assets/vendor/cookieconsent.umd.js')}" defer></script>
<script src="{asset('assets/js/consent.js')}" defer></script>
<script src="{asset('assets/js/site.js')}" defer></script>
<script src="{asset('assets/js/search.js')}" defer></script>
</body>
</html>
'''


# ---------------------------------------------------------------- article
MODULES = json.load(open(ROOT / 'content' / 'article_modules.json'))
PRICES = json.load(open(ROOT / 'content' / 'pricing.json'))['products']
CLIENT_NAMES = {'airbus': 'Airbus', 'safran': 'Safran', 'lufthansa-technik': 'Lufthansa Technik', 'us-navy': 'United States Navy', 'united': 'United Airlines', 'delta': 'Delta', 'exxonmobil': 'ExxonMobil', 'shell': 'Shell'}
LOGO_H = {'airbus': 22, 'safran': 24, 'lufthansa-technik': 20, 'us-navy': 44, 'united': 18, 'delta': 20, 'exxonmobil': 20, 'shell': 40}

def fmt_date(iso): return datetime.fromisoformat(iso).strftime('%B %-d, %Y')
def read_min(words): return max(1, math.ceil((words or 0) / 230))
def money(v): return f'${v:,.2f}'

def related_for(p, n=3):
    picks = RELATED.get(p['path'])
    live = set(LIVE_ARTICLES)
    if picks: return [PAGES[x] for x in picks if x in live][:n]
    stop = set('the a of and to in for with is your you on why how what it from are fod'.split())
    words = lambda s: {t for t in re.findall(r'[a-z]+', (s or '').lower()) if t not in stop and len(t) > 2}
    mine = words(p['h1'])
    posts = [x for x in PAGES.values() if x['path'] in live and x['path'] != p['path']]
    posts.sort(key=lambda x: (len(mine & words(x['h1'])), x['date']), reverse=True)
    return posts[:n]

def price_table(path, caption):
    pr = PRICES[path]
    rows = ''.join(f'<tr><th scope="row">{esc(q)}</th><td>{money(v)}</td></tr>' for q, v in pr['tiers'])
    return (f'<table class="tiers"><caption>{esc(caption)}</caption><thead><tr><th scope="col">Quantity</th>'
            f'<th scope="col">Price each</th></tr></thead><tbody>{rows}</tbody></table>')

def proof_row(keys):
    if not keys: return ''
    logos = ''
    for k in keys:
        h = LOGO_H.get(k, 24)
        logos += f'<li><img src="{asset("assets/img/clients/" + k + ".webp")}" alt="{esc(CLIENT_NAMES[k])}" style="height:{h}px" loading="lazy" decoding="async"></li>'
    facts = ('<p class="proof-facts"><span>520+ clients in 60+ countries</span>'
             '<span>Saybolt certified FOD-free</span><span>NATO Stock Number 7240-22-619-5935</span></p>')
    return f'<div class="proof-row"><ul>{logos}</ul>{facts}</div>'

def order_panel(m):
    pn = m['panel']; path = pn['product']; pr = PRICES[path]; prod = PAGES[path]
    lo = min(v for _, v in pr['tiers'])
    media = img_tag(pr['image'], pr['image_alt'], 500, 500, sizes='(min-width: 900px) 320px, 100vw')
    table = price_table(path, pr['name'] + ' price per opener by quantity, USD')
    return (f'<aside class="order-panel" id="order-panel" aria-labelledby="op-title">'
            f'<div class="op-media">{media}</div><div class="op-body">'
            f'<p class="op-kicker">{esc(pr["name"])} <span>{esc(prod["sku"])}</span></p>'
            f'<h2 id="op-title">{esc(pn["title"])}</h2><p>{esc(pn["text"])}</p>{table}'
            f'<div class="op-actions"><a class="btn btn-primary" href="{link(path)}">Choose quantity and upload logo</a>'
            f'<span>Minimum {pr["min"]}. From {money(lo)} each.</span></div></div></aside>')

def end_block(m):
    e = m['end']
    opts = []
    for o in e['options']:
        pr = PRICES[o['product']]; lo = min(v for _, v in pr['tiers']); hi = max(v for _, v in pr['tiers'])
        opts.append(f'<li><div><h3>{esc(o["label"])}</h3><p>{esc(o["note"])}</p></div>'
                    f'<p class="range"><b>{money(lo)}</b> to {money(hi)} <span>each, by quantity</span></p>'
                    f'<a class="btn btn-primary" href="{link(o["product"])}">Order</a></li>')
    return (f'<section class="end" id="order-end" aria-labelledby="end-title"><div class="wrap"><div class="end-grid">'
            f'<div class="end-order"><h2 id="end-title">{esc(e["title"])}</h2><ul class="opts">{"".join(opts)}</ul>'
            f'<p class="end-help">Questions about print, artwork or larger quantities? <a href="{link("/contact-us/")}">Ask Torben for a quote</a>.</p></div>'
            f'{proof_row(m.get("proof"))}</div></div></section>')

def doc_block(p):
    upd = ''
    if p.get('modified') and p['modified'][:10] != p['date'][:10]:
        upd = f'<span>Updated <time datetime="{p["modified"][:10]}">{fmt_date(p["modified"])}</time></span>'
    return (f'<div class="byline"><p class="who">By <a href="{link(p["author_url"])}" rel="author">{esc(p["author"])}</a>, '
            f'founder of TheCanKey. EASA Part-66 B1/B2/C and FAA A&amp;P-I licensed.</p>'
            f'<p class="when"><time datetime="{p["date"][:10]}">{fmt_date(p["date"])}</time>{upd}<span>{read_min(p.get("words"))} min read</span></p></div>')

def insert_panel(body, m):
    if not m: return body
    i = body.find(m['after'])
    if i < 0: sys.exit(f'order panel anchor not found: {m["after"]!r}')
    j = body.find('</p>', i)
    return body[:j + 4] + '\n' + order_panel(m) + body[j + 4:]

def share(url, title, compact=False):
    q = lambda s: re.sub(r'[^A-Za-z0-9._~-]', lambda m: ''.join(f'%{b:02X}' for b in m.group(0).encode()), s)
    u, t = q(url), q(title)
    links = [('LinkedIn', f'https://www.linkedin.com/sharing/share-offsite/?url={u}'), ('WhatsApp', f'https://wa.me/?text={t}%20{u}'),
             ('Facebook', f'https://www.facebook.com/sharer/sharer.php?u={u}'), ('X', f'https://x.com/intent/post?url={u}&text={t}'),
             ('Email', f'mailto:?subject={t}&body={u}')]
    if compact: links = [l for l in links if l[0] in ('LinkedIn', 'WhatsApp', 'Email')]
    a = ''.join(f'<a href="{h}" aria-label="Share on {n}" rel="noopener" target="_blank">{ICON[n]}</a>' if n != 'Email' else f'<a href="{h}" aria-label="Share by email">{ICON[n]}</a>' for n, h in links)
    return f'''<div class="share"><b>Share</b>{a}<button class="copy-link js-only" type="button" data-copy="url" data-url="{esc(url)}" aria-label="Copy link">{ICON['link']}</button><button class="native" type="button" data-url="{esc(url)}" data-title="{esc(title)}" aria-label="More ways to share">{ICON['share']}</button></div>'''

def article(p):
    url = canonical(p['path'])
    crumbs = p['breadcrumbs']
    m = MODULES.get(p['path'])
    fm, fsize = p.get('featured_media'), p.get('featured_size') or [None, None]
    hero, og = '', None
    if fm:
        hero = (f'<figure class="lead-photo wrap" data-edit="hero-image">'
                f'{img_tag(fm, p.get("featured_alt") or "", fsize[0], fsize[1], sizes="(min-width: 1280px) 1200px, 100vw", eager=True)}</figure>')
        og = {'url': SITE + fm, 'w': fsize[0], 'h': fsize[1], 'alt': p.get('featured_alt') or ''}
    art_ld = {'@type': 'Article', '@id': url + '#article', 'headline': p['h1'], 'description': p['meta_description'],
              'datePublished': p['date'], 'dateModified': p.get('modified') or p['date'],
              'author': {'@id': PERSON['@id']}, 'publisher': {'@id': ORG['@id']},
              'mainEntityOfPage': url, 'inLanguage': 'en-US', 'wordCount': p.get('words')}
    if fm: art_ld['image'] = SITE + fm
    else:                                                    # no featured photo: the first photo in the article
        _im = re.search(r'<img[^>]+src="(?:https://www\.thecankey\.com)?(/wp-content/[^"]+)"', p['html'])
        if _im: art_ld['image'] = SITE + _im.group(1)
    body = layout_rows(insert_panel(body_html(p['html']), m))
    rel = related_for(p)
    rel_html = ''
    if rel:
        items = ''
        for x in rel:
            thumb = img_tag(x['featured_media'], x.get('featured_alt') or '', sizes='160px') if x.get('featured_media') else ''
            items += (f'<li>{thumb}<div><a href="{link(x["path"])}">{esc(x["h1"])}</a>'
                      f'<span><time datetime="{x["date"][:10]}">{fmt_date(x["date"])}</time>, {read_min(x.get("words"))} min read</span></div></li>')
        rel_html = (f'<nav class="next" aria-labelledby="next-title"><div class="wrap"><div class="next-head"><h2 id="next-title">Read next</h2>'
                    f'<a href="{link("/articles/")}">All articles</a></div><ul>{items}</ul></div></nav>')
    sticky = ''
    if m:
        lo = min(v for _, v in PRICES[m['panel']['product']]['tiers'])
        sticky = (f'<div class="buybar" hidden><p><b>TheCanKey</b> from {money(lo)} each</p>'
                  f'<a class="btn btn-primary" href="#order-end">Order</a>'
                  f'<button type="button" class="bb-close" aria-label="Hide order bar">&times;</button></div>')
    main = (f'<main id="main"><article><header class="ah"><div class="wrap">{breadcrumbs(crumbs)}<div class="ah-grid">'
            f'<h1 data-edit="title">{esc(p["h1"])}</h1>'
            f'<div class="ah-side">{doc_block(p)}{share(url, p["h1"], compact=True)}</div></div></div></header>'
            f'{hero}<div class="wrap"><div class="prose" data-edit="body">\n{body}\n</div></div></article>'
            f'{end_block(m) if m else ""}{rel_html}</main>{sticky}\n')
    return head(p, p['meta_title'], p['meta_description'], og, 'article', [crumbs_ld(crumbs), art_ld]) + header() + main + footer()


# ---------------------------------------------------------------- pages (about, material quality, contact, ...)
PAGE_FILES = {json.load(open(f))['path']: json.load(open(f)) for f in sorted((ROOT / 'content' / 'pages').glob('*.json'))}

def fix_links(html_text):
    return re.sub(r'href="(/[^"]*)"', lambda m: f'href="{link(m.group(1))}"', html_text)

def actions_html(actions):
    if not actions: return ''
    cls = {'primary': 'btn btn-primary', 'quiet': 'btn btn-quiet'}
    return '<div class="actions">' + ''.join(f'<a class="{cls[k]}" href="{link(u)}">{esc(t)}</a>' for t, u, k in actions) + '</div>'

def sec_text(s):
    return f'<section class="pg-sec"><div class="wrap"><div class="pg-text prose-ui">{fix_links(s["html"])}</div></div></section>'

def sec_stats(s):
    items = ''.join(f'<li><b>{esc(b)}</b><span>{esc(t)}</span></li>' for b, t in s['items'])
    return f'<section class="pg-sec"><div class="wrap"><ul class="stats">{items}</ul></div></section>'

def sec_split(s):
    aside = ''
    a = s.get('aside')
    if a:
        rows = ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in a['rows'])
        more = f'<a href="{link(a["link"][1])}">{esc(a["link"][0])}</a>' if a.get('link') else ''
        aside = f'<aside class="fact"><h3>{esc(a["title"])}</h3><dl>{rows}</dl>{more}</aside>'
    figs = ([s['figure']] if s.get('figure') else []) + s.get('figures', [])
    if figs:
        inner = ''
        for it in figs:
            im = img_tag(it['src'], it['alt'], it['w'], it['h'], sizes='(min-width: 900px) 380px, 100vw')
            if it.get('label'):
                v = media_variants(it['src'])
                full = v[0].split(', ')[-1].split(' ')[0] if v else link(it['src'])
                inner += f'<figure><a href="{full}">{im}</a><figcaption>{esc(it["label"])}</figcaption></figure>'
            else:
                inner += f'<figure>{im}</figure>'
        aside = f'<div class="side-figs n{len(figs)}">{inner}</div>'
    h2 = f'<h2>{esc(s["h2"])}</h2>' if s.get('h2') else ''
    after = ''.join(f'<h2 class="next-h2">{esc(x["h2"])}</h2>{fix_links(x["html"])}' for x in s.get('after', []))
    return (f'<section class="pg-sec"><div class="wrap split"><div class="pg-text prose-ui">{h2}{fix_links(s["html"])}{after}</div>'
            f'{aside}</div></section>')

def sec_results(s):
    items = ''.join(f'<li><b>{esc(n)}</b><span>{esc(l)}</span><em>{esc(w)}</em></li>' for n, l, w in s['items'])
    return (f'<section class="pg-sec"><div class="wrap split"><ul class="results">{items}</ul>'
            f'<div class="pg-text prose-ui">{fix_links(s["html"])}</div></div></section>')

def sec_table(s):
    head = ''.join(f'<th scope="col">{esc(h)}</th>' for h in s['head'])
    body = ''.join('<tr>' + f'<th scope="row">{esc(r[0])}</th>' + ''.join(f'<td>{esc(c)}</td>' for c in r[1:]) + '</tr>' for r in s['rows'])
    return (f'<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">{esc(s["h2"])}</h2><div class="table-wrap" tabindex="0" role="region" aria-label="{esc(s["h2"])}">'
            f'<table class="data"><caption>{esc(s["caption"])}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></div></section>')

def sec_reports(s):
    figs = ''
    for it in s['items']:
        v = media_variants(it['src'])
        full = v[1] if v else it['src']
        if v: full = v[0].split(', ')[-1].split(' ')[0]        # largest local copy
        figs += (f'<figure><a href="{full}">{img_tag(it["src"], it["alt"], it["w"], it["h"], sizes="(min-width: 900px) 360px, 100vw")}</a>'
                 f'<figcaption>{esc(it["label"])}</figcaption></figure>')
    return f'<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">{esc(s["h2"])}</h2><div class="reports">{figs}</div></div></section>'

def sec_docs(s):
    items = ''.join(f'<li><a href="{link(u)}">{ICON["download"]}<span>{esc(t)}</span><small>PDF</small></a></li>' for t, u in s['items'])
    return f'<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">{esc(s["h2"])}</h2><ul class="docs">{items}</ul></div></section>'

def sec_contact(s):
    note = '<p class="form-note" role="status" aria-live="polite"></p>'
    form = f'''<form class="form" id="contact-form" method="post" action="/api/contact" data-preview="{'1' if (PREVIEW or STAGING) else '0'}">
<div class="two"><label>First name<input name="first_name" autocomplete="given-name" required></label>
<label>Last name<input name="last_name" autocomplete="family-name" required></label></div>
<div class="two"><label>Email<input name="email" type="email" autocomplete="email" required></label>
<label><span class="lbl">Phone <span class="opt">optional</span></span><input name="phone" type="tel" autocomplete="tel"></label></div>
<label><span class="lbl">Company <span class="opt">optional</span></span><input name="company" autocomplete="organization"></label>
<label>Your message<textarea name="message" rows="6" required></textarea></label>
<label><span class="lbl">How did you hear about us? <span class="opt">optional</span></span><select name="source"><option value="">Select</option><option>Google</option><option>LinkedIn</option><option>A colleague</option><option>A distributor</option><option>A trade fair</option><option>Our newsletter</option><option>Other</option></select></label>
<label><span class="lbl">If other, where? <span class="opt">optional</span></span><input name="source_other" autocomplete="off"></label>
<label class="check"><input type="checkbox" name="newsletter" value="yes"> Sign me up for the newsletter</label>
<div class="hp" aria-hidden="true"><label>Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label></div>
{TURNSTILE_WIDGET}<button class="btn btn-primary" type="submit">Send message</button>{note}
</form>'''
    details = f'''<aside class="contact-card">
<h2>Talk to Torben</h2>
<p>Product questions, custom print and quotes all come straight to the founder.</p>
<dl>
<div><dt>Email</dt><dd><a href="mailto:tj@thecankey.com">tj@thecankey.com</a></dd></div>
<div><dt>Phone</dt><dd><a href="tel:+4550910101">+45 50 91 01 01</a></dd></div>
<div><dt>Address</dt><dd>TheCanKey ApS<br>Pallasvej 99<br>6960 Hvide Sande, Denmark</dd></div>
</dl>
</aside>'''
    return f'<section class="pg-sec"><div class="wrap split contact">{form}{details}</div></section>'

SECTION = {'text': sec_text, 'stats': sec_stats, 'split': sec_split, 'results': sec_results, 'table': sec_table,
           'reports': sec_reports, 'docs': sec_docs, 'contact': sec_contact}

def page(p):
    c = PAGE_FILES[p['path']]
    url = canonical(p['path'])
    crumbs = p['breadcrumbs']
    h = c['hero']
    img = ''
    if h.get('image'):
        im = h['image']
        img = f'<div class="pg-hero-img">{img_tag(im["src"], im["alt"], im["w"], im["h"], sizes="(min-width: 900px) 520px, 100vw", eager=True)}</div>'
    hero = (f'<header class="pg-hero"><div class="wrap">{breadcrumbs(crumbs)}<div class="pg-hero-grid{" has-img" if img else " no-img"}">'
            + (f'<div><h1 data-edit="title">{esc(h["h1"])}</h1><p class="lead" data-edit="lead">{esc(h["lead"])}</p>{actions_html(h.get("actions"))}</div>{img}</div></div></header>' if img else
             f'<h1 data-edit="title">{esc(h["h1"])}</h1><div class="pg-hero-side"><p class="lead" data-edit="lead">{esc(h["lead"])}</p>{actions_html(h.get("actions"))}</div></div></div></header>'))
    body = ''.join(SECTION[s['type']](s) for s in c['sections'])
    end = ''
    if c.get('end'):
        e = c['end']
        end = (f'<section class="end"><div class="wrap"><div class="end-cta"><div><h2>{esc(e["title"])}</h2><p>{esc(e["text"])}</p></div>'
               f'{actions_html(e.get("actions"))}</div>{proof_row(e.get("proof"))}</div></section>')
    ld = {'@type': c.get('schema_type', 'WebPage'), '@id': url + '#webpage', 'url': url, 'name': p['meta_title'],
          'description': p['meta_description'], 'isPartOf': {'@id': SITE + '/#website'}, 'about': {'@id': ORG['@id']}, 'inLanguage': 'en-US'}
    main = f'<main id="main">{hero}{body}{end}</main>\n'
    return head(p, p['meta_title'], p['meta_description'], None, 'website', [crumbs_ld(crumbs), ld]) + header() + main + footer()



# ---------------------------------------------------------------- v4 trial (About page): one grotesk, mono labels, 12-column grid
ARROW = '<span class="ic">' + ICON['arrow'] + '</span>'
CHECK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.7 2.7L16.2 9.5"/></svg>'

def btn4(text, url, kind='primary', arrow=True):
    return f'<a class="btn btn-{kind}{"" if arrow else " plain"}" href="{link(url)}">{esc(text)}{ARROW if arrow else ""}</a>'

def head_v4(*a, **k):
    h = head(*a, **k)
    h = h.replace(f'<link rel="preload" href="{asset("assets/fonts/archivo-latin-600-normal.woff2")}" as="font" type="font/woff2" crossorigin>',
                  f'<link rel="preload" href="{asset("assets/fonts/inter-tight-latin-500-normal.woff2")}" as="font" type="font/woff2" crossorigin>')
    h = h.replace(f'<link rel="preload" href="{asset("assets/fonts/source-serif-4-latin-400-normal.woff2")}" as="font" type="font/woff2" crossorigin>',
                  f'<link rel="preload" href="{asset("assets/fonts/inter-tight-latin-400-normal.woff2")}" as="font" type="font/woff2" crossorigin>')
    h = h.replace(asset('assets/css/site.css'), asset('assets/css/v4.css'))
    h = h.replace('<meta name="theme-color" content="#ffffff">', '<meta name="theme-color" content="#0d0d0d">')
    assert 'v4.css' in h and 'inter-tight-latin-500' in h
    return h

def header_v4():
    h = header()
    # no utility bar in this version: phone and email sit in the footer and on the contact page
    h = re.sub(r'<div class="utility">.*?</div></div>\n', '', h, flags=re.S)
    h = h.replace(f'<img src="{asset("assets/img/thecankey-logo.webp")}" width="400" height="122" alt="TheCanKey, FOD Prevention Products, 20 years">',
                  f'<img class="on-dark" src="{asset("assets/img/thecankey-logo-white.webp")}" width="400" height="122" alt="TheCanKey, FOD Prevention Products, 20 years" loading="lazy" decoding="async">'
                  f'<img class="on-light" src="{asset("assets/img/thecankey-logo.webp")}" width="400" height="122" alt="TheCanKey, FOD Prevention Products, 20 years" loading="lazy" decoding="async">')
    h = h.replace(f'<div class="header-actions">\n<a class="icon-link" href="{link("/cart/")}" aria-label="Cart">{ICON["cart"]}</a>\n<a class="btn btn-primary" href="{link("/contact-us/")}">Contact us</a>',
                  f'<div class="header-actions">\n<a class="icon-link search-open" href="{link("/search/")}" aria-label="Search" data-index="{asset("search-index.json")}">{SEARCH_ICON}</a>\n'
                  f'<a class="icon-link" href="{link("/my-account/")}" aria-label="Your account" title="Your account">{ICON["user"]}</a>\n'
                  f'<a class="icon-link" href="{link("/cart/")}" aria-label="Cart">{ICON["cart"]}</a>\n{btn4("Contact us", "/contact-us/")}')
    h = h.replace(f'<div class="mobile-cta"><a class="btn btn-primary" href="{link("/contact-us/")}">Contact us</a></div>',
                  f'<div class="mobile-cta">{btn4("Contact us", "/contact-us/")}<a class="m-account" href="{link("/my-account/")}">{ICON["user"]}Your account</a></div>')
    assert 'utility' not in h and 'on-light' in h and h.count('class="ic"') >= 2, 'header_v4 replacements failed'
    return h

HEADER_JS = '''<script>
/* header turns white once the hero has scrolled away */
{const h=document.querySelector('.site-header'),hero=document.querySelector('.hero');
 if(h&&hero){const io=new IntersectionObserver(([e])=>h.classList.toggle('solid',!e.isIntersecting),{rootMargin:'-80px 0px 0px 0px'});io.observe(hero)}}
</script>'''

def about_v4(p):
    c = PAGE_FILES[p['path']]
    url = canonical(p['path'])
    crumbs = p['breadcrumbs']
    s_intro, s_stats, s_founder, s_mission = c['sections']
    paras = re.findall(r'<p>.*?</p>', s_intro['html'], flags=re.S)
    first = re.sub(r'^<p>|</p>$', '', paras[0])

    hero_src = '/wp-content/uploads/2023/03/tck02-scaled-1-1536x878.jpg'
    hero = f'''<section class="hero" aria-labelledby="h1">
<div class="hero-img">{img_tag(hero_src, "Engineer pouring turbine oil from an open can through a funnel into the engine", 1536, 878, sizes="100vw", eager=True)}</div>
<div class="wrap">
<div class="hero-text"><p class="label">About us</p>
<h1 id="h1" data-edit="lead">{esc(c["hero"]["lead"])}</h1>
<div class="actions">{btn4("Shop now", "/products/")}{btn4("Contact us", "/contact-us/", "light", False)}</div></div>
<ul class="hero-cards" aria-label="Certification">
<li><b>FOD‑free</b><span>Saybolt certified</span></li>
<li><b>NATO</b><span>Stock Number 7240‑22‑619‑5935</span></li>
</ul>
</div></section>'''

    keys = c['end']['proof']
    logos = ''.join(f'<li><img src="{asset(f"assets/img/clients/{k}.webp")}" alt="{esc(CLIENT_NAMES[k])}" style="height:{round(LOGO_H[k]*1.05)}px" loading="lazy" decoding="async"></li>' for k in keys)
    strip = f'''<section class="logos" aria-label="Clients"><div class="wrap g12">
<p class="label">Trusted by<b>520+ clients in 60+ countries</b></p>
<ul class="logo-grid main">{logos}</ul></div></section>'''

    shot = lambda src, alt, w, h, cap, sizes: f'<figure class="shot">{img_tag(src, alt, w, h, sizes=sizes)}<figcaption>{esc(cap)}</figcaption></figure>'
    intro = f'''<section class="sec soft" aria-labelledby="s-why"><div class="wrap g12">
<p class="label" id="s-why">Why it exists</p>
<div class="main"><p class="statement" data-edit="intro.1">{first}</p>
<div class="cols2" data-edit="intro.2">{"".join(paras[1:])}</div></div>
<div class="shots full">
{shot("/wp-content/uploads/2026/07/screwdriver-test-result-768x737.webp", "Torben Biehl Jensen punching a hole in a turbine oil can lid with a screwdriver.", 768, 737, "Punching a hole in a can lid with a screwdriver", "(min-width: 700px) 40vw, 100vw")}
{shot("/wp-content/uploads/2024/10/cankey-768x490.jpg", "TheCanKey openers printed with client names", 768, 490, "TheCanKey openers, printed for clients", "(min-width: 700px) 58vw, 100vw")}
</div></div></section>'''

    a = s_founder['aside']
    checks = ''.join(f'<li>{CHECK}<span>{esc(k)}</span><b>{esc(v)}</b></li>' for k, v in a['rows'])
    fig = s_intro['figure']
    tiles_cls = ['t-dark', '', 't-red', '']
    tiles = ''.join(f'<li class="{tiles_cls[i]}"><span>{esc(t[:1].upper() + t[1:])}</span><b>{esc(n)}</b></li>' for i, (n, t) in enumerate(s_stats['items']))
    founder = f'''<section class="sec" aria-labelledby="s-founder"><div class="wrap g12">
<p class="label">Since 2006</p>
<div class="main"><h2 id="s-founder">{esc(s_founder["h2"])}</h2></div>
<div class="founder full">
<figure class="shot">{img_tag(fig["src"], fig["alt"], fig["w"], fig["h"], sizes="(min-width: 1024px) 40vw, 100vw")}</figure>
<div class="card"><div class="body" data-edit="founder">{fix_links(s_founder["html"])}</div>
<ul class="checks" aria-label="{esc(a["title"])}">{checks}</ul>
<a class="more" href="{link(a["link"][1])}"><span>{esc(a["link"][0])}</span>{ICON["arrow"]}</a></div>
</div>
<ul class="tiles full" aria-label="TheCanKey in numbers">{tiles}</ul>
</div></section>'''

    m = s_mission['aside']
    lab = ''.join(f'<div class="lab-tile"><b>{esc(v.replace(" wt", ""))}<small>wt</small></b><span>{esc(k)}</span></div>' for k, v in m['rows'] if 'Saybolt' in k)
    mission = f'''<section class="sec soft" aria-labelledby="s-mission"><div class="wrap g12">
<p class="label">What drives us</p>
<div class="main"><h2 id="s-mission">{esc(s_mission["h2"])}</h2></div>
<div class="mission"><div class="body" data-edit="mission">{fix_links(s_mission["html"])}</div>
<div class="lab">{lab}<a class="more" href="{link(m["link"][1])}"><span>{esc(m["link"][0])}</span>{ICON["arrow"]}</a></div></div>
</div></section>'''

    e = c['end']
    end = f'''<section class="end" aria-labelledby="s-end"><div class="wrap g12">
<p class="label">Next step</p>
<div class="main e-main"><div><h2 id="s-end">{esc(e["title"])}</h2><p>{esc(e["text"])}</p></div>
<div class="actions">{btn4("Shop now", "/products/")}{btn4("Contact us", "/contact-us/", "line", False)}</div></div>
</div></section>'''

    ld = {'@type': c.get('schema_type', 'WebPage'), '@id': url + '#webpage', 'url': url, 'name': p['meta_title'],
          'description': p['meta_description'], 'isPartOf': {'@id': SITE + '/#website'}, 'about': {'@id': ORG['@id']}, 'inLanguage': 'en-US'}
    main = f'<main id="main">{hero}{strip}{intro}{founder}{mission}{end}</main>\n'
    out = head_v4(p, p['meta_title'], p['meta_description'], None, 'website', [crumbs_ld(crumbs), ld]) + header_v4() + main + footer()
    return out.replace('</body>', HEADER_JS + '\n</body>')



# ---------------------------------------------------------------- v4 inner pages (light top, same grid and parts as the About page)
DOWNLOAD = ICON['download']

def crumbs_v4(items):
    li = []
    for i, c in enumerate(items):
        if i == len(items) - 1: li.append(f'<li><span aria-current="page">{esc(c["name"])}</span></li>')
        else: li.append(f'<li><a href="{link(c["url"])}">{esc(c["name"])}</a></li>')
    return f'<nav class="crumbs4" aria-label="Breadcrumb"><ol>{"".join(li)}</ol></nav>'

def actions_v4(actions, dark_second=False):
    if not actions: return ''
    out = []
    for t, u, k in actions:
        out.append(btn4(t, u) if k == 'primary' else btn4(t, u, 'line', False))
    return '<div class="actions">' + ''.join(out) + '</div>'

def logos_v4(keys):
    logos = ''.join(f'<li><img src="{asset(f"assets/img/clients/{k}.webp")}" alt="{esc(CLIENT_NAMES[k])}" style="height:{round(LOGO_H[k]*1.05)}px" loading="lazy" decoding="async"></li>' for k in keys)
    return f'''<div class="g12 logos-in"><p class="label">Trusted by<b>520+ clients in 60+ countries</b></p><ul class="logo-grid main">{logos}</ul></div>'''

LAB_H2 = 'No debris found in oil'
# 16 Dec 2026, Torben: the percentages "open questions"; the result block just says FOD-free and people can read the reports
LAB_LINE = 'Both new and used TheCanKey products were evaluated at Saybolt oil labs in Denmark.'
LAB_BOX = ('<ul class="tiles lab-ff" aria-label="Lab result"><li class="t-red"><span>New and used TheCanKey, after 150 openings<br>'
           'Tested by Saybolt Laboratories</span><b>FOD-free</b></li></ul>')

def v4_results(s, label):
    # the reports themselves are summarised in the table further down this page ("What the lab measured")
    return f'''<div class="g12"><p class="label">{label}</p>
<div class="main"><h2>{LAB_H2}</h2><div class="statement">{fix_links(s["html"])}</div>
{LAB_BOX}<a class="more" href="#s-lab-table"><span>Read the lab reports</span>{ICON["arrow"]}</a></div></div>'''

def v4_table(s, label):
    head = ''.join(f'<th scope="col">{esc(h)}</th>' for h in s['head'])
    body = ''.join('<tr>' + f'<th scope="row">{esc(r[0])}</th>' + ''.join(f'<td>{esc(c)}</td>' for c in r[1:]) + '</tr>' for r in s['rows'])
    return f'''<div class="g12"><p class="label">{label}</p>
<div class="main"><h2 id="s-lab-table">{esc(s["h2"])}</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="{esc(s["h2"])}"><table class="data"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div><p class="table-note">{esc(s["caption"])}</p></div></div>'''

def v4_split(s, label):
    side = ''
    if s.get('figures'):
        inner = ''
        for it in s['figures']:
            v = media_variants(it['src'])
            full = v[0].split(', ')[-1].split(' ')[0] if v else link(it['src'])
            inner += f'<figure><a href="{full}">{img_tag(it["src"], it["alt"], it["w"], it["h"], sizes="(min-width: 1024px) 200px, 45vw")}</a><figcaption>{esc(it["label"])}</figcaption></figure>'
        side = f'<div class="reports4">{inner}</div>'
    elif s.get('aside'):
        a = s['aside']
        checks = ''.join(f'<li>{CHECK}<span>{esc(k)}</span><b>{esc(v)}</b></li>' for k, v in a['rows'])
        ext = a['link'][1].startswith('http')
        more = f'<a class="more" href="{link(a["link"][1])}"{" rel=\"noopener\" target=\"_blank\"" if ext else ""}><span>{esc(a["link"][0])}</span>{ICON["arrow"]}</a>'
        side = f'<div class="card white"><h3>{esc(a["title"])}</h3><ul class="checks">{checks}</ul>{more}</div>'
    after = ''.join(f'<h3>{esc(x["h2"])}</h3>{fix_links(x["html"])}' for x in s.get('after', []))
    return f'''<div class="g12"><p class="label">{label}</p>
<div class="main"><h2>{esc(s["h2"])}</h2></div>
<div class="mission"><div class="body">{fix_links(s["html"])}{after}</div><div class="lab">{side}</div></div></div>'''

def v4_docs(s, label):
    items = ''.join(f'<li><a href="{link(u)}">{DOWNLOAD}<span>{esc(t)}</span><small>PDF</small></a></li>' for t, u in s['items'])
    return f'''<div class="g12"><p class="label">{label}</p>
<div class="main"><h2>{esc(s["h2"])}</h2><ul class="docs4">{items}</ul></div></div>'''

def v4_contact(s, label):
    form = sec_contact(s)
    m = re.search(r'(<form.*?</form>)', form, flags=re.S)
    f = m.group(1).replace('<button class="btn btn-primary" type="submit">Send message</button>',
                           f'<button class="btn btn-primary" type="submit">Send message{ARROW}</button>')
    assert 'class="ic"' in f
    card = '''<aside class="card contact4">
<h2 class="h3">Talk to Torben</h2>
<p>Product questions, custom print and quotes all come straight to the founder.</p>
<ul class="checks">
<li><span>Email</span><b><a href="mailto:tj@thecankey.com">tj@thecankey.com</a></b></li>
<li><span>Phone</span><b><a href="tel:+4550910101">+45 50 91 01 01</a></b></li>
<li class="addr"><span>Address</span><b>TheCanKey ApS<br>Pallasvej 99<br>6960 Hvide Sande, Denmark</b></li>
</ul></aside>'''
    return f'<div class="g12 contact-grid"><div class="form-box">{f}</div>{card}</div>'

V4_SECTION = {'results': v4_results, 'table': v4_table, 'split': v4_split, 'docs': v4_docs, 'contact': v4_contact}
V4_LABELS = {'/material-quality/': ['Lab results', 'Method', 'Microscopy', 'The lab', 'Documents'], '/contact-us/': ['Write to us']}

def page_v4(p):
    c = PAGE_FILES[p['path']]
    url = canonical(p['path'])
    crumbs = p['breadcrumbs']
    h = c['hero']
    hero = f'''<header class="top4"><div class="wrap g12">
<span class="label-gap" aria-hidden="true"></span>
<div class="main">{crumbs_v4(crumbs[:-1] + [dict(crumbs[-1], name=h['h1'])])}<h1 data-edit="title">{esc(h["h1"])}</h1><p class="lead" data-edit="lead">{esc(h["lead"])}</p>{actions_v4(h.get("actions"))}</div>
</div></header>'''
    labels = V4_LABELS[p['path']]
    body = ''
    for i, s in enumerate(c['sections']):
        soft = ' soft' if i % 2 == 0 else ''
        body += f'<section class="sec{soft}{" tight" if s["type"] == "contact" else ""}"><div class="wrap">{V4_SECTION[s["type"]](s, labels[i])}</div></section>'
    end = ''
    if c.get('end'):
        e = c['end']
        end = f'''<section class="end" aria-labelledby="s-end"><div class="wrap"><div class="g12">
<p class="label">Next step</p>
<div class="main e-main"><div><h2 id="s-end">{esc(e["title"])}</h2><p>{esc(e["text"])}</p></div>{actions_v4(e.get("actions"))}</div></div>
{logos_v4(e["proof"]) if e.get("proof") else ""}</div></section>'''
    ld = {'@type': c.get('schema_type', 'WebPage'), '@id': url + '#webpage', 'url': url, 'name': p['meta_title'],
          'description': p['meta_description'], 'isPartOf': {'@id': SITE + '/#website'}, 'about': {'@id': ORG['@id']}, 'inLanguage': 'en-US'}
    main = f'<main id="main" class="light-top">{hero}{body}{end}</main>\n'
    hd = header_v4().replace('<header class="site-header">', '<header class="site-header solid">')
    assert 'site-header solid' in hd
    return head_v4(p, p['meta_title'], p['meta_description'], None, 'website', [crumbs_ld(crumbs), ld]) + hd + main + footer()


exec(open(ROOT / 'pages4.py', encoding='utf-8').read())
exec(open(ROOT / 'pages5.py', encoding='utf-8').read())

# ---------------------------------------------------------------- build
# Image frames and the shape each one shows its photo in. A photo whose own shape differs by more than 12%
# is shown whole instead (class "natural"), so nothing is ever cut off: heads, products, text in graphics.
FRAME_RATIO = {'rc-img': 16 / 9, 'a-hero': 16 / 9, 'phero': 16 / 9, 'tor-img': 16 / 9, 'mf-img': 16 / 9}
def shots_row(html_text):
    """Photos side by side get widths in proportion to their shape, so they share one height and none is cropped."""
    def row(m):
        inner = m.group(2)
        def fig(f):
            wh = re.search(r'width="(\d+)" height="(\d+)"', f.group(0))
            if not wh: return f.group(0)
            r = int(wh.group(1)) / int(wh.group(2))
            return f.group(0).replace('<figure class="shot"', f'<figure class="shot" style="--r:{r:.3f}"', 1)
        return m.group(1) + re.sub(r'<figure class="shot".*?</figure>', fig, inner, flags=re.S) + m.group(3)
    return re.sub(r'(<div class="shots[^"]*">)(.*?)(</div>)', row, html_text, flags=re.S)

FRAME_RATIO['pc-img'] = 1.0
FRAME_RATIO['mf-img'] = 16 / 9
FRAME_RATIO['mc-img'] = 1.0
FRAME_RATIO['gal-main'] = 1.0
_FIT = {}
_BG = {}
def subject_fit(src, fr):
    """How to show a photo in a frame of ratio fr without losing anything that matters.
    Finds the subject (what differs from the plain background at the photo's edges).
    ('cover', 'x% y%'): the frame can be filled and the whole subject still shows, so crop only background.
    ('fill', '#rrggbb'): the subject needs the whole photo and the background is plain: show it all, bands in the photo's own background colour.
    ('blur', None): the subject needs the whole photo on a busy background: show it all over a soft blurred copy of itself."""
    key = (src, round(fr, 3))
    if key in _FIT: return _FIT[key]
    name = re.sub(r'-\d+\.webp$', '', src.split('assets/media/', 1)[-1])
    base = RAW_MEDIA / name
    cands = list(base.parent.glob(base.name + '.*')) + [c for c in base.parent.glob(base.name + '-*x*.*') if re.fullmatch(re.escape(base.name) + r'-\d+x\d+\.\w+', c.name)]
    f = max(cands, key=lambda c: Image.open(c).width) if cands else None
    res = ('blur', None)
    if f:
        im = Image.open(f)
        if im.mode in ('RGBA', 'LA', 'P'):   # see-through photos sit on white, as they do on the page
            im = im.convert('RGBA'); _w = Image.new('RGBA', im.size, 'white'); _w.alpha_composite(im); im = _w
        im = im.convert('RGB'); w, h = im.size; nat = w / h
        sm = im.resize((200, max(1, round(200 / nat)))); W, H = sm.size; px = sm.load()
        border = [px[x, y] for x in range(W) for y in (0, 1, H - 2, H - 1)] + [px[x, y] for y in range(H) for x in (0, 1, W - 2, W - 1)]
        bg = tuple(sorted(c[i] for c in border)[len(border) // 2] for i in range(3))
        _BG[src] = '#%02x%02x%02x' % bg
        spread = sum(1 for c in border if max(abs(c[i] - bg[i]) for i in range(3)) > 24) / len(border)
        far = lambda c: max(abs(c[i] - bg[i]) for i in range(3)) > 30
        cols = [sum(far(px[x, y]) for y in range(H)) for x in range(W)]
        rows = [sum(far(px[x, y]) for x in range(W)) for y in range(H)]
        xs = [x for x, n in enumerate(cols) if n > H * .02]; ys = [y for y, n in enumerate(rows) if n > W * .02]
        if xs and ys and spread < .35:
            x0, x1, y0, y1 = xs[0] / W, (xs[-1] + 1) / W, ys[0] / H, (ys[-1] + 1) / H
            m = .03
            if nat > fr:                      # frame is narrower: crop the sides
                cw = fr / nat
                if x1 - x0 + 2 * m <= cw:
                    pos = min(max((x0 + x1) / 2 - cw / 2, 0), 1 - cw)
                    res = ('cover', f'{(pos / (1 - cw) * 100) if cw < .999 else 50:.0f}% 50%')
            else:                             # frame is wider: crop top and bottom
                ch = nat / fr
                if y1 - y0 + 2 * m <= ch:
                    pos = min(max((y0 + y1) / 2 - ch / 2, 0), 1 - ch)
                    res = ('cover', f'50% {(pos / (1 - ch) * 100) if ch < .999 else 50:.0f}%')
            if res[0] != 'cover':
                # the subject needs the whole photo. A truly plain background continues seamlessly as the frame colour; anything else sits on a blurred copy
                res = ('fill', '#%02x%02x%02x' % bg) if spread < .06 else ('blur', None)
        else:
            # a busy photo with no single subject (hangar, engine, people): a centred crop is fine while it keeps at least three quarters of the picture
            if min(fr / nat, nat / fr) >= .74: res = ('cover', '50% 50%')
    _FIT[key] = res
    return res

def better_featured():
    """Articles whose featured photo would need bands in the 16:9 card and hero frames: use another photo from the same article that fits."""
    swapped = []
    for a in LIVE_ARTICLES:
        q = PAGES[a]; fm, fs = q.get('featured_media'), q.get('featured_size') or [None, None]
        if not fm or not fs[0]: continue
        if abs(fs[0] / fs[1] / (16 / 9) - 1) <= .04 or subject_fit(fm, 16 / 9)[0] == 'cover': continue
        for im in BeautifulSoup(q.get('html') or '', 'html.parser').find_all('img'):
            src = re.sub(r'-\d+x\d+(\.\w+)$', r'\1', im.get('src', ''))
            if not src.startswith('/wp-content/uploads/') or src == fm: continue
            f = RAW_MEDIA / src.replace('/wp-content/uploads/', '')
            cands = [f] + list(f.parent.glob(f.stem + '.*')) + list(f.parent.glob(f.stem + '-*x*.*'))
            cands = [c for c in cands if c.exists()]
            if not cands: continue
            w, h = max((Image.open(c).size for c in cands), key=lambda z: z[0])
            if w < 900: continue
            if abs(w / h / (16 / 9) - 1) <= .04 or subject_fit(src, 16 / 9)[0] == 'cover':
                q['featured_media'], q['featured_size'] = src, [w, h]
                if im.get('alt'): q['featured_alt'] = im['alt']
                swapped.append((a, fm, src)); break
    return swapped

def no_crop(html_text):
    html_text = shots_row(html_text)
    def fix(m):
        tag, cls, img = m.group(1), m.group(2), m.group(3)
        key = next((k for k in FRAME_RATIO if k in cls.split()), None)
        wh = re.search(r'width="(\d+)" height="(\d+)"', img)
        if not key or not wh: return m.group(0)
        nat = int(wh.group(1)) / int(wh.group(2)); fr = FRAME_RATIO[key]
        if abs(nat / fr - 1) <= 0.04: return m.group(0)
        src = re.search(r'src="([^"]+)"', img).group(1)
        how, val = subject_fit(src, fr)
        if key == 'gal-main':   # product gallery: the whole photo always shows; the frame takes the photo's own background colour
            return m.group(0).replace(f'class="{cls}"', f'class="{cls}" style="background:{_BG.get(src, "#fff")}"', 1) if how != 'blur' or src in _BG else m.group(0)
        if how == 'cover':
            new_img = img.replace('<img ', '<img class="cv" ' if val == '50% 50%' else f'<img class="cv" style="object-position:{val}" ', 1)
            return m.group(0).replace(img, new_img)
        if how == 'fill':
            return m.group(0).replace(f'class="{cls}"', f'class="{cls} natural" style="--frame-bg:{val}"', 1)
        u = src if src.startswith(('/', 'http')) else '/' + src
        return m.group(0).replace(f'class="{cls}"', f'class="{cls} natural blurbg" style="--frame-img:url(\'{u}\')"', 1)
    return re.sub(r'<(div|figure|span|a) class="([^"]*)"[^>]*>\s*(<img [^>]*>)', fix, html_text)

ARTICLE_VIDEO = {
    '/metal-you-dont-want/': 'https://www.thecankey.com/wp-content/uploads/2025/10/THECANKEY-1000-x-500-px.mp4',
    '/new-product-launch/': 'https://www.thecankey.com/wp-content/uploads/2026/02/The-Cut-To-Size-nozzle-.mp4',
    '/aircraft-maintenance-doesnt-happen-in-perfect-conditions/': 'https://www.thecankey.com/wp-content/uploads/2025/09/Product-Durability-Under-Extreme-Conditions-THECANKEY.mp4',
}

def write(path, html_text):
    if PREVIEW: target = TMP / PREVIEW_FILES[path]
    elif path == '/404.html': target = TMP / '404.html'
    else: target = (TMP / path.strip('/') / 'index.html') if path != '/' else TMP / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    html_text = re.sub('[\u26a0\u2757\U0001F300-\U0001FAFF]\ufe0f?[ \u00a0]*', '', html_text)  # style guide: no emojis, anywhere
    html_text = re.sub(r"(?:\s*<br\s*/?>)+\s*</p>", "</p>", html_text)  # a line break at the end of a paragraph only adds an empty line
    # every page: the page photo under a text-only title, and grey and white sections alternating (pages4.py)
    # videos in three articles: the capture kept the empty tag only; the files are on the live site (checked 2 December 2026)
    if path in ARTICLE_VIDEO:
        html_text = html_text.replace('<video></video>', f'<video controls preload="metadata" playsinline src="{ARTICLE_VIDEO[path]}"></video>')
    if path == '/fod-guide/' and '<pre' not in html_text: html_text = re.sub(r'\n[ \t]+', '\n', html_text)   # the long guide stays under the 100 KB page limit
    # links to other sites always open in a new tab, so a visitor (or a site saved to the phone's home screen) never loses the page
    def _ext(m):
        t = m.group(0)
        if 'target=' in t or re.search(r'href="https?://(www\.)?thecankey\.com/(?!wp-content/)', t): return t
        return t[:-1] + (' rel="noopener" target="_blank">' if 'rel=' not in t else ' target="_blank">')
    html_text = re.sub(r'<a\b[^>]*href="https?://[^"]+"[^>]*>', _ext, html_text)
    # an internal page link without its closing slash would be redirected: give it the slash
    html_text = re.sub(r'href="(/[^"#?.]*[^"#?./])(["#?])', lambda m: f'href="{m.group(1)}/{m.group(2)}' if m.group(1) + '/' in PAGES else m.group(0), html_text)
    # leftovers from the old site's editor: empty headings and their empty contents-list entries, and a dead newsletter form
    html_text = re.sub(r'<h([2-6])[^>]*>(?:\s|&nbsp;|<br\s*/?>|</?(?:strong|em|b|span)[^>]*>)*</h\1>', '', html_text)
    html_text = re.sub(r'<li><a href="#[^"]*"></a></li>', '', html_text)
    html_text = html_text.replace('<li><a href="#notify-me-at-launch">Notify Me at Launch</a></li>', '')
    html_text = re.sub(r'(?:<link/>\s*)?<form>\s*<h2[^>]*>Notify Me at Launch</h2>.*?</form>', '', html_text, flags=re.S)
    html_text = re.sub(r'<p><strong>Sign up below now, and we will contact you as soon as the <strong>Cut-To-Size filler nozzles</strong> are available\.</strong></p>', '', html_text)
    # a section with no words and no pictures (an empty category description, say) is dropped, so no blank grey panel shows
    def _empty(sm):
        inner = sm.group(0)
        return '' if not re.sub(r'<[^>]+>|\s|&nbsp;', '', inner) and not re.search(r'<(img|svg|iframe|video|form|input)\b', inner) else inner
    html_text = re.sub(r'<section class="sec[^"]*"[^>]*>(?:(?!<section\b).)*?</section>', _empty, html_text, flags=re.S)
    m = re.search(r'(<main id="main"[^>]*>)(.*)(</main>)', html_text, flags=re.S)
    if m and (path in PAGES or path in HOME_OPTIONS):
        html_text = html_text[:m.start(2)] + page_rhythm(page_hero(PAGES.get(path, {}), m.group(2))) + html_text[m.end(2):]
    html_text = no_crop(html_text)
    # one header everywhere: white, above the page, never laid over a photo; photo heroes sit under it as an inset panel
    if '<section class="hero' in html_text:
        html_text = re.sub(r'<section class="hero"', '<section class="hero hero-in"', html_text)
        html_text = html_text.replace('<header class="site-header">', '<header class="site-header solid">').replace(HEADER_JS, '')
    if STAGING:
        html_text = re.sub(r'<meta name="robots"[^>]*>\n?', '', html_text)
        html_text = html_text.replace('<head>', '<head>\n<meta name="robots" content="noindex, nofollow">', 1)
    # the page's main photo starts downloading with the style sheet, not after it (largest content shows sooner)
    _hero = re.search(r'<img\b[^>]*fetchpriority="high"[^>]*>', html_text)
    if _hero and 'rel="preload" as="image"' not in html_text:
        _a = lambda k: (re.search(k + r'="([^"]*)"', _hero.group(0)) or [None, None])[1]
        if _a('src'):
            _pre = f'<link rel="preload" as="image" href="{_a("src")}"' + (f' imagesrcset="{_a("srcset")}" imagesizes="{_a("sizes")}"' if _a('srcset') else '') + ' fetchpriority="high">'
            html_text = re.sub(r'(<meta name="viewport"[^>]*>)', lambda m: m.group(1) + '\n' + _pre, html_text, count=1)
    target.write_text(logo_sizes(html_text), encoding='utf-8')

_LOGO_DIM = {}
def logo_sizes(html_text):
    """Client logos carry their display height inline; give each one width and height so nothing shifts while it loads."""
    def fix(m):
        tag, k, hpx = m.group(0), m.group(1), int(m.group(2))
        if 'width=' in tag: return tag
        if k not in _LOGO_DIM: _LOGO_DIM[k] = Image.open(ROOT / 'assets' / 'img' / 'clients' / f'{k}.webp').size
        w, h = _LOGO_DIM[k]
        return tag.replace(' style=', f' width="{round(w * hpx / h)}" height="{hpx}" style=', 1)
    return re.sub(r'<img src="[^"]*clients/([a-z-]+)\.webp"[^>]*style="height:(\d+)px"[^>]*>', fix, html_text)

PAGES.setdefault('/search/', {'path': '/search/', 'type': 'system', 'h1': 'Search', 'meta_title': 'Search | TheCanKey', 'meta_description': '', 'html': ''})
V4_PAGES = {'/articles/': articles_page, '/delivery-and-returns/': delivery_page, '/about-us/': about_v4, '/material-quality/': material_quality_page, '/author/torben-biehl-jensen/': author_v6, '/search/': search_page, '/contact-us/': page_v4, '/products/': products_page, '/faq/': faq_page,
            '/fod-guide/': guide_page, '/global-footprint/': footprint_page, '/retailer/': retailer_v6, '/local-dealer/': dealer_page, '/why-choose-thecankey/': why_page,
            '/knowledge-hub/': knowledge_page, '/privacy-policy/': legal_page, '/terms-and-conditions/': legal_page, '/cookie-policy/': cookie_page,
            '/404.html': notfound_page}
HOME_OPTIONS = {'/?a': home_a, '/?b': home_b, '/?c': home_c, '/?d': home_d, '/?e': home_e}
# pages this phase builds (articles, the articles list and the author page come later)
SCOPE = ['/?e', '/about-us/', '/products/'] + [c for c in CAT_ORDER if c != '/product-category/fod-bag/'] + sorted(PRODUCT_PATHS, key=lambda p: PROD_ORDER.index(p.strip('/').split('/')[-1])) + [
         '/material-quality/', '/faq/', '/fod-guide/', '/global-footprint/', '/retailer/', '/local-dealer/', '/why-choose-thecankey/', '/knowledge-hub/', '/contact-us/',
         '/privacy-policy/', '/terms-and-conditions/', '/cookie-policy/', '/404.html'] + ['/articles/', '/delivery-and-returns/'] + ARTICLES + ['/author/torben-biehl-jensen/', '/search/']

def render(path):
    if path in HOME_OPTIONS: return HOME_OPTIONS[path](PAGES['/'])
    p = PAGES[path]
    if path in V4_PAGES: return V4_PAGES[path](p)
    if p['type'] == 'product': return product_page(p)
    if p['type'] == 'product-category': return category_page(p)
    if p['type'] == 'post': return article_v4(p)
    sys.exit(f'no template yet for {p["type"]}: {path}')

def main():
    global OUT, TMP
    for a, old, new in better_featured(): print('featured photo swapped:', a, old, '->', new)
    final = OUT
    TMP = OUT.with_name(OUT.name + '.tmp')
    if TMP.exists(): shutil.rmtree(TMP)
    OUT = TMP
    shutil.copytree(ROOT / 'assets', TMP / 'assets', ignore=shutil.ignore_patterns('*.md'))
    for f in ('favicon.ico', 'apple-touch-icon.png'): shutil.copy(ROOT / f, TMP / f)
    shutil.copytree(ROOT / 'email', TMP / 'email')                    # email signatures page (noindex, not in the sitemap)
    todo = ONLY or SCOPE
    BUILT.update('/' if t in HOME_OPTIONS else t for t in todo)
    if PREVIEW:
        for path in todo:
            if path == HOME: PREVIEW_FILES[path] = 'index.html'
            elif path in HOME_OPTIONS: PREVIEW_FILES[path] = 'home-' + path[-1] + '.html'
            else: PREVIEW_FILES[path] = path.strip('/').replace('/', '-').replace('.html', '') + '.html'
        PREVIEW_FILES['/'] = 'index.html'
    for path in todo:
        html_text = render(path)
        if not PREVIEW and path in HOME_OPTIONS:
            if path != HOME: continue
            path = '/'
        write(path, html_text)
    write_search_index()
    if not PREVIEW: write_site_files(todo)
    if not PREVIEW: build_shell()
    if STAGING:
        (TMP / 'robots.txt').write_text('User-agent: *\nDisallow: /\n')
        hd = (TMP / '_headers').read_text().replace("form-action 'self'", "form-action 'self' https://www.thecankey.com")
        hd = hd.replace('/*\n', '/*\n  X-Robots-Tag: noindex, nofollow\n', 1)   # into the one site-wide block
        (TMP / '_headers').write_text(hd)
        (TMP / '_redirects').write_text('')   # redirects belong to the live domain
    if final.exists(): shutil.rmtree(final)
    TMP.rename(final)
    print('built', len(todo), 'page(s) into', final.name)

HOME = '/?e'   # Ellie chose option E (2 Dec); A to D are no longer built

# Turnstile (spam check on the contact form): the public site key goes in content/keys.json; empty means no widget
KEYS = json.load(open(ROOT / 'content' / 'keys.json'))
TS = KEYS.get('turnstile_sitekey', '')
_TS = ' https://challenges.cloudflare.com' if TS else ''
TURNSTILE_WIDGET = (f'<div class="cf-turnstile" data-sitekey="{TS}"></div>'
                    '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>') if TS else ''
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://www.googletagmanager.com https://static.cloudflareinsights.com" + _TS + "; "
       "connect-src 'self' https://*.google-analytics.com https://*.analytics.google.com https://www.googletagmanager.com https://cloudflareinsights.com; "
       "img-src 'self' data: https://*.google-analytics.com https://www.googletagmanager.com; style-src 'self' 'unsafe-inline'; "
       "font-src 'self'; media-src 'self' https://www.thecankey.com; frame-src https://www.youtube.com https://www.youtube-nocookie.com" + _TS + "; frame-ancestors 'self'; form-action 'self' https://thecankey.us18.list-manage.com; base-uri 'self'; object-src 'none'; upgrade-insecure-requests")

def build_shell():
    """Header and footer for the shop pages that still come from WordPress (cart, checkout, account).
    The Worker swaps them in. Each sits in its own shadow root with its own copy of the style sheet,
    so the shop's styles and the site's styles cannot affect each other."""
    page_html = (TMP / 'about-us' / 'index.html').read_text(encoding='utf-8')
    hdr = re.search(r'<header class="site-header[^"]*">.*?</header>', page_html, flags=re.S).group(0)
    ftr = re.search(r'<footer class="site-footer">.*?</footer>', page_html, flags=re.S).group(0)
    hdr = re.sub(r' aria-current="[^"]*"', '', hdr)
    hdr = re.sub(r'<header class="site-header[^"]*">', '<header class="site-header solid">', hdr, count=1)
    assert ftr.count('data-cc="show-preferencesModal"') == 1   # opened from shell.js, since the banner script cannot see inside the shadow root
    css = (ROOT / 'assets' / 'css' / 'v4.css').read_text(encoding='utf-8')
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    fonts = re.findall(r'@font-face\s*\{[^}]*\}', css)
    assert len(fonts) >= 4
    css = re.sub(r'@font-face\s*\{[^}]*\}', '', css)
    css, k = re.subn(r'(?<![\w.#-])(?:html|body)(?![\w-])|:root\b', '.tck-root', css)   # page-level selectors point at the wrapper inside the shadow root
    assert k >= 28, k
    css = '.tck-root{all:initial}\n' + css.strip() + '\n'   # nothing inherited from the shop page gets in
    css += ('\n:host{all:initial;display:block;position:relative}\n:host(#tck-shell-header){z-index:9990}\n'
            '.tck-root{display:block;min-height:0;overflow:visible;visibility:visible;text-align:left}\n'
            '.site-header{top:var(--tck-top,0px)}\n.tck-spacer{height:calc(var(--header-h) + env(safe-area-inset-top,0px))}\n'
            '@media print{:host{display:none}}\n')
    (TMP / 'assets' / 'css' / 'shell.css').write_text(css, encoding='utf-8')
    (TMP / 'assets' / 'css' / 'shell-fonts.css').write_text('\n'.join(f.replace('../fonts/', '/assets/fonts/') for f in fonts) + '\n', encoding='utf-8')
    v = lambda f: hashlib.sha1((TMP / f).read_bytes()).hexdigest()[:8]
    open_ = ('<template shadowrootmode="open"><style>.tck-root{visibility:hidden}</style>'
             f'<link rel="stylesheet" href="/assets/css/shell.css?v={v("assets/css/shell.css")}"><div class="tck-root js">')
    shell = {
        'head': (f'<link rel="stylesheet" href="/assets/css/shell-fonts.css?v={v("assets/css/shell-fonts.css")}">'
                 f'<script src="/assets/js/shell.js?v={v("assets/js/shell.js")}" defer></script>'
                 f'<link rel="stylesheet" href="/assets/vendor/cookieconsent.css">'
                 f'<script src="/assets/vendor/cookieconsent.umd.js" defer></script>'
                 f'<script src="/assets/js/consent.js?v={v("assets/js/consent.js")}" defer></script>'
                 # type, titles, buttons and spacing of the shop pages in line with the site; also makes the account form labels readable (white on white in the old theme)
                 f'<link rel="stylesheet" href="/assets/css/shop-skin.css?v={v("assets/css/shop-skin.css")}">'),
        'header': f'<div id="tck-shell-header">{open_}{hdr}<div class="tck-spacer"></div></div></template></div>',
        'footer': f'<div id="tck-shell-footer">{open_}{ftr}</div></template></div>',
    }
    (TMP / 'assets' / 'shell').mkdir(exist_ok=True)
    (TMP / 'assets' / 'shell' / 'shell.json').write_text(json.dumps(shell), encoding='utf-8')


def llms_txt():
    """llms.txt, built from the same data as the pages, so it never lists a merged, draft or renamed page.
    Facts are the style guide's proof points and Torben's approved wording only."""
    u = lambda path: SITE + path
    t = lambda path: PAGES[path]['h1'].strip() if path in PAGES else path
    out = ['# TheCanKey', '',
           '> TheCanKey ApS (Hvide Sande, Denmark, founded 2006) makes FOD prevention products for turbine engine oil servicing: '
           'the TheCanKey turbine oil can opener, DustCap, FunnelCap and FOD Bag. Saybolt certified FOD-free. '
           'NATO Stock Number 7240-22-619-5935. 520+ clients in 60+ countries, 275,000+ sold. '
           'Founder: Torben Biehl Jensen, aircraft maintenance engineer with 33 years in aviation maintenance, EASA Part-66 B1/B2/C and FAA A&P-I licensed.', '',
           '## Key answers',
           '- The most overlooked source of FOD contamination in turbine engines is the oil can opening process itself. When a screwdriver, multi-tool, or improvised sharp tool is used to open a turbine oil can, small metal fragments are generated and fall directly into the oil.',
           '- In a test commissioned by TheCanKey, one 5 mm screwdriver punch through a turbine oil can produced more than 1,000 particles measuring up to 30 microns (Spectro | Jet-Care SEM/EDX analysis): ' + u('/one-punch-1000-particles/'),
           '- A standard turbine oil filter reliably captures particles from about 15 microns and above; the bearing oil film is between 0.05 and 0.5 microns thick: ' + u('/fod-guide/'),
           '- TheCanKey was tested by Saybolt Laboratories and found to introduce no metal particles into the oil, new and used: ' + u('/material-quality/'),
           '- How to prevent FOD contamination when servicing aircraft engine oil, and whether metal particles from opening oil cans can damage a turbine engine: ' + u('/faq/'), '',
           '## Products',
           f'- [TheCanKey turbine oil can opener]({u("/product-category/thecankey/")}): a FOD-free turbine oil can opener for one-quart cans; plain, FOD logo, or printed with your logo in up to 3 colors',
           f'- [DustCap]({u("/product-category/dust-cap/")}): a resealable lid for opened cans, so what is left in the can stays usable',
           f'- [FunnelCap]({u("/product-category/funnel-cap/")}): closed dispensing straight from the original can, for quart cans, gallon cans and bottles',
           f'- [FOD Bag]({u("/product/fod-bag/")}): two compartments on a clip-on belt, so collected debris has somewhere to go',
           f'- [All products and prices]({u("/products/")})',
           f'- [Material quality and Saybolt test results]({u("/material-quality/")})', '',
           '## Guides and company',
           f'- [The FOD Prevention Guide]({u("/fod-guide/")}): free, 37 pages, edition two 2026',
           f'- [FAQ]({u("/faq/")})',
           f'- [Knowledge hub]({u("/knowledge-hub/")})',
           f'- [Why choose TheCanKey]({u("/why-choose-thecankey/")})',
           f'- [About TheCanKey]({u("/about-us/")})',
           f'- [Global footprint: 520+ clients in 60+ countries]({u("/global-footprint/")})',
           f'- [Torben Biehl Jensen, founder]({u("/author/torben-biehl-jensen/")})',
           f'- [Find a distributor]({u("/local-dealer/")})',
           f'- [Become a distributor]({u("/retailer/")})',
           f'- [Contact]({u("/contact-us/")})', '',
           '## Articles']
    out += [f'- [{t(a)}]({u(a)})' for a in LIVE_ARTICLES]
    return '\n'.join(out) + '\n'

def write_site_files(todo):
    """sitemap.xml (live pages only), robots.txt, _headers (security, caching, staging noindex), _redirects (one hop), llms.txt."""
    today = datetime.now().strftime('%Y-%m-%d')
    urls = ['/' if p in HOME_OPTIONS else p for p in todo if p not in ('/404.html', '/search/') and p not in DRAFTS and (p not in HOME_OPTIONS or p == HOME)]
    import hashlib
    lm_file = ROOT / 'content' / 'lastmod.json'
    seen = json.load(open(lm_file)) if lm_file.exists() else {}
    def lm(u):
        f = (TMP / u.strip('/') / 'index.html') if u != '/' else TMP / 'index.html'
        m = re.search(r'<main\b.*?</main>', f.read_text(encoding='utf-8'), flags=re.S)
        h = hashlib.sha1((m.group(0) if m else '').encode()).hexdigest()[:16]
        post = max((PAGES[u].get('modified') or ''), PAGES[u]['date'])[:10] if (PAGES.get(u) or {}).get('type') == 'post' else ''
        old = seen.get(u)
        if old and old[0] == h: return old[1]
        d = post if (old is None and post) else today   # first run: an article keeps its own date
        seen[u] = [h, d]
        return d
    sm = ''.join(f'<url><loc>{canonical(u)}</loc><lastmod>{lm(u)}</lastmod></url>' for u in urls)
    (TMP / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + sm + '</urlset>\n')
    if not STAGING and not PREVIEW: lm_file.write_text(json.dumps(seen, indent=1, sort_keys=True) + '\n')
    (TMP / 'robots.txt').write_text('User-agent: *\nDisallow: /cart/\nDisallow: /checkout/\nDisallow: /my-account/\nDisallow: /*?add-to-cart=\nDisallow: /*?*add-to-cart=\nDisallow: /wp-admin/\nAllow: /wp-admin/admin-ajax.php\n\n'
                                   f'Sitemap: {SITE}/sitemap.xml\n')
    (TMP / '_headers').write_text(
        '/*\n  Strict-Transport-Security: max-age=31536000; includeSubDomains\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n'
        '  X-Frame-Options: SAMEORIGIN\n  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(self)\n'
        f'  Content-Security-Policy: {CSP}\n\n'
        '/assets/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n\n'
        '/assets/vendor/*\n  Cache-Control: public, max-age=31536000, immutable\n\n'
        '/assets/media/*\n  Cache-Control: public, max-age=2592000\n\n'
        '/assets/img/*\n  Cache-Control: public, max-age=2592000\n\n'
        '/assets/css/*\n  Cache-Control: public, max-age=86400\n\n'
        '/assets/js/*\n  Cache-Control: public, max-age=86400\n\n'
        'https://:project.pages.dev/*\n  X-Robots-Tag: noindex\n\n'
        'https://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex\n')
    red = json.load(open(ROOT / 'content' / 'redirects.json'))
    targets = {a: b for a, b, _ in red}
    lines = ['# From the page register. Every redirect goes straight to its final address (one hop).']
    for a, b, why in red:
        while b in targets: b = targets[b]
        lines.append(f'{a} {b} 301')
    lines += ['# Old paging, feeds and any other old category or tag address', '/feed/ /articles/ 301', '/comments/feed/ /articles/ 301',
              '/products/shop/* /products/ 301', '/articles/page/* /articles/ 301', '/category/* /articles/ 301', '/tag/* /articles/ 301']
    (TMP / '_redirects').write_text('\n'.join(lines) + '\n')
    (TMP / 'llms.txt').write_text(llms_txt(), encoding='utf-8')
    # og fallback image, 1200 x 630 JPG under 300 KB
    og = TMP / 'assets' / 'img' / 'og-default.jpg'
    if not og.exists():
        src = next((RAW_MEDIA / '2023' / '03').glob('tck02*'))
        im = Image.open(src).convert('RGB'); w, h = im.size; th = round(w * 630 / 1200)
        im.crop((0, (h - th) // 2, w, (h - th) // 2 + th)).resize((1200, 630), Image.LANCZOS).save(og, 'JPEG', quality=80, optimize=True, progressive=True)

if __name__ == '__main__':
    main()
