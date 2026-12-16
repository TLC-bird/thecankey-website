# TheCanKey v4 templates: shop pages, content pages, legal pages, homepage options.
# Loaded by build.py with exec(), so it shares build.py's helpers (link, img_tag, media_variants, head_v4, header_v4, ...).
# Rule for every template here: Torben's wording is kept; layout, headings levels, links and data are what change.

# ---------------------------------------------------------------- shared
LINK_MAP = {
    '/product/new-fod-bag-available-from-thecankey/': '/product/fod-bag/',   # broken link in the guide (an article slug under /product/)
    '/new-home/': '/', '/comparison-table/': '/products/', '/shop/': '/products/', '/products/shop/': '/products/',
    # old addresses inside article text, sent straight to the live page (one hop)
    '/home/material-quality/': '/material-quality/', '/blog/': '/articles/', '/news/': '/articles/', '/fod-blog/': '/articles/',
    '/product/funnelcap/': '/product-category/funnel-cap/', '/product/thecankey-printed-1-color-x-50-special-offer/': '/product/thecankey-printed-1-color/',
    '/sign-up-for-our-fod-blog/': '/articles/',
}

def tidy(html_text):
    """Signed-off markup to clean v4 markup: own-domain links made relative (one hop, final URL), buttons inside links turned into buttons."""
    s = re.sub(r'https?://(?:www\.)?thecankey\.com(/[^"\s]*)', r'\1', html_text)
    s = re.sub(r'href="mailto:thecankey(?:%20| )shop"', 'href="/products/"', s)
    s = re.sub('[\u26a0\u2757\U0001F300-\U0001FAFF]\ufe0f?\\s*', '', s)  # style guide: no emojis
    s = re.sub(r'href="(/[^"#?]*)', lambda m: 'href="' + LINK_MAP.get(m.group(1), m.group(1)), s)
    s = re.sub(r'<a ([^>]*)>\s*<button>(?:<i></i>)?\s*([^<]*?)\s*</button>\s*</a>',
               lambda m: f'<a class="btn btn-line plain" {m.group(1)}>{m.group(2).strip().capitalize()}</a>', s)
    s = re.sub(r'href="(/[^"]*)"', lambda m: f'href="{link(m.group(1))}"', s)
    return s

def webpage_ld(p, kind='WebPage', name=None):
    url = canonical(p['path'])
    return {'@type': kind, '@id': url + '#webpage', 'url': url, 'name': name or p['meta_title'], 'description': p['meta_description'],
            'isPartOf': {'@id': SITE + '/#website'}, 'about': {'@id': ORG['@id']}, 'inLanguage': 'en-US'}

# One photo under the page title on pages that would otherwise open with text only (all approved library photos, no text in them)
PAGE_HERO = {
    '/products/': ('/wp-content/uploads/2026/07/gloved-oil-handling.webp', 'A row of TheCanKey openers printed with customer logos'),
    '/why-choose-thecankey/': ('/wp-content/uploads/2026/07/oil-fill-engine-bay.webp', 'Engineer filling turbine oil in an open engine bay'),
    '/material-quality/': ('/wp-content/uploads/2026/11/oil-debris-analysis-three-witnesses.webp', 'Oil filter, chip detector and oil sample bottle on a workbench'),
    '/local-dealer/': ('/wp-content/uploads/2026/07/engine-in-hangar.webp', 'Turbine engine on a stand in a maintenance hangar'),
    '/retailer/': ('/wp-content/uploads/2026/09/netjets-fod-prevention-thecankey-openers.webp', 'Boxes of red TheCanKey openers ready to ship'),
    '/knowledge-hub/': ('/wp-content/uploads/2026/07/cockpit-chip-warning.webp', 'Cockpit instrument panel with warning lights'),
    '/contact-us/': ('/wp-content/uploads/2023/03/tck01.webp', 'Torben Biehl Jensen pouring turbine oil through a FunnelCap'),
    '/delivery-and-returns/': ('/wp-content/uploads/2024/09/cankeys-1024x691.webp', 'Rows of logo printed TheCanKey openers ready to ship'),
    '/faq/': ('/wp-content/uploads/2026/07/oil-can-glove-cover.webp', 'Gloved hand holding a turbine oil can with a DustCap'),
    '/global-footprint/': ('/wp-content/uploads/2026/12/airliner-boarding-jet-bridge.jpg', 'Passengers boarding an airliner through a jet bridge on a wet apron'),
    '/author/torben-biehl-jensen/': ('/wp-content/uploads/2026/12/torben-ec120-helicopter.jpg', 'Torben Biehl Jensen working on an Airbus EC120 helicopter'),
}

def _raw_size(src):
    from PIL import Image
    f = ROOT.parent / 'raw' / 'media' / src.replace('/wp-content/uploads/', '')
    if not f.exists(): f = f.with_suffix('.webp')
    return Image.open(f).size

def page_hero(p, main):
    h = PAGE_HERO.get(p.get('path'))
    if not h or '<header class="top4"' not in main: return main
    src, alt = h; w, ht = _raw_size(src)
    fig = f'<figure class="phero wrap">{img_tag(src, alt, w, ht, sizes="(min-width: 1340px) 1240px, 100vw", eager=True)}</figure>'
    i = main.index('</header>', main.index('<header class="top4"')) + len('</header>')
    return main[:i] + fig + main[i:]

def page_rhythm(main):
    """Sections alternate grey and white down every page, whatever each template asked for, so two
    sections with the same background never touch. Bands, heroes and logo strips keep their own look."""
    if 'tck-guide' in main: return main
    prev = None
    def fix(m):
        nonlocal prev
        tag, cls = m.group(1), m.group(2)
        names = cls.split()
        if tag == 'figure': return m.group(0)
        if tag == 'header': prev = 'white'; return m.group(0)
        if names[0] == 'hero': prev = 'dark'; return m.group(0)
        if names[0] in ('logos',): prev = 'white'; return m.group(0)
        if names[0] == 'band': prev = 'band'; return m.group(0)
        if names[0] in ('sec', 'end'):
            soft = prev != 'soft'
            names = [x for x in names if x != 'soft'] + (['soft'] if soft else [])
            prev = 'soft' if soft else 'white'
            return m.group(0).replace(f'class="{cls}"', f'class="{" ".join(names)}"', 1)
        return m.group(0)
    return re.sub(r'<(section|header|figure) class="([^"]+)"', fix, main)

def shell(p, main, extra_ld=(), dark=False, image=None, og_type='website', title=None, desc=None, crumbs=None):
    crumbs = crumbs if crumbs is not None else crumbs_for(p)
    ld = ([crumbs_ld(crumbs)] if len(crumbs) > 1 else []) + list(extra_ld)
    hd = header_v4()
    if not dark: hd = hd.replace('<header class="site-header">', '<header class="site-header solid">')
    out = (head_v4(p, title or p['meta_title'], desc or p['meta_description'], image, og_type, ld) + hd
           + f'<main id="main"{"" if dark else " class=light-top"}>{main}</main>\n' + footer())
    if dark: out = out.replace('</body>', HEADER_JS + '\n</body>')
    return out

def top4(crumbs, h1, lead='', actions='', extra=''):
    h1 = sc(h1, ['FOD Bag', 'FOD Prevention Guide'])
    c = crumbs_v4(crumbs[:-1] + [dict(crumbs[-1], name=h1)]) if crumbs else ''
    lead = f'<p class="lead" data-edit="lead">{lead}</p>' if lead else ''
    # crumbs sit above the title in the reading column, the same as on articles and products
    return (f'<header class="top4"><div class="wrap g12"><span class="label-gap" aria-hidden="true"></span>'
            f'<div class="main">{c}<h1 data-edit="title">{esc(h1)}</h1>{lead}{actions}{extra}</div></div></header>')

def sec4(inner, soft=False, label=None, h2=None, sid=None, cls=''):
    lab = f'<p class="label">{esc(label)}</p>' if label else '<span class="label-gap" aria-hidden="true"></span>'
    hid = f' id="{sid}"' if sid else ''
    head = f'<div class="main"><h2{hid}>{h2}</h2></div>' if h2 else ''
    aria = f' aria-labelledby="{sid}"' if (sid and h2) else ''
    return f'<section class="sec{" soft" if soft else ""}{" " + cls if cls else ""}"{aria}><div class="wrap g12">{lab}{head}{inner}</div></section>'


KEEP_CASE = {'Saybolt', 'Laboratories', 'Torben', 'Biehl', 'Jensen', 'Denmark', 'NATO', 'EASA', 'FAA', 'I', 'US', 'USD', 'PDF', 'FOD', 'MRO', 'Avincis', 'Norway', 'King', 'Air'}

def sc(text, keep=()):
    """Sentence case for headings, keeping brand names, acronyms and the product's own name as written."""
    protected = {}
    for k, name in enumerate(sorted(keep, key=len, reverse=True)):
        if name and name in text:
            tok = f'\x00{k}\x00'; protected[tok] = name; text = text.replace(name, tok)
    def keep(part):
        core = re.sub(r'[^A-Za-z]', '', part)
        return not core or '\x00' in part or core in KEEP_CASE or (core.isupper() and len(core) > 1) or re.search(r'[a-z][A-Z]', core)
    out = []
    for i, w in enumerate(text.split(' ')):
        parts = w.split('-')
        new = []
        for j, part in enumerate(parts):
            if (i == 0 and j == 0) or keep(part): new.append(part)
            else: new.append(part[:1].lower() + part[1:])
        out.append('-'.join(new))
    text = ' '.join(out)
    for tok, name in protected.items(): text = text.replace(tok, name)
    return text[:1].upper() + text[1:]

def crumbs_for(p):
    return p.get('breadcrumbs') or [{'name': 'Home', 'url': '/'}, {'name': p['h1'], 'url': p['path']}]

def text_of(node): return re.sub(r'\s+', ' ', node.get_text(' ', strip=True)).strip()

def money0(v): return f'${v:,.2f}'

def from_price(path):
    pr = PRICES[path]
    return min([v for _, v in pr['tiers']] or [pr['price']])

PRODUCT_PATHS = [k for k, v in PAGES.items() if v['type'] == 'product']
CAT_ORDER = ['/product-category/thecankey/', '/product-category/dust-cap/', '/product-category/funnel-cap/', '/product-category/fod-bag/']
CAT_SLUG = {c: c.rstrip('/').split('/')[-1] for c in CAT_ORDER}
# order within a category: plain first, then the print options, then accessories
PROD_ORDER = ['thecankey-non-printed', 'thecankey-fod-logo', 'thecankey-printed-1-color', 'thecankey-printed-2-colors', 'thecankey-printed-3-colors',
              'dust-cap-non-printed', 'dustcap-with-fod-logo', 'dust-cap-printed-1-color', 'dust-cap-printed-2-colors', 'dust-cap-printed-3-colors',
              'funnelcap-quart-can', 'funnelcap-gallon-can', 'funnelcap-bottle-cap', 'short-flex-hose', 'cut-to-size-filler-nozzles-for-small-oil-filler-openings',
              'fod-bag']

def pname(p):
    """Shop name 'TheCanKey | 1 Color Print' to 'TheCanKey 1-Color Print' (the name the product text already uses)."""
    n = p['h1'].replace(' | ', ' ')
    n = re.sub(r'(\d) Colou?rs? Print', r'\1-Color Print', n)
    return n.replace('Non Printed', 'Non-Printed').replace('Dust Cap', 'DustCap')

def prods_in(cat):
    slug = CAT_SLUG[cat]
    items = [PAGES[p] for p in PRODUCT_PATHS if slug in PAGES[p]['categories']]
    return sorted(items, key=lambda p: PROD_ORDER.index(p['path'].strip('/').split('/')[-1]))

def first_image(p):
    ims = p.get('images') or []
    key = 'DustCap' if 'dust' in p['path'] else ('TheCanKey' if 'thecankey' in p['path'] else None)
    return next((im for im in ims if key and im['alt'].startswith(key)), ims[0] if ims else None)

# category cards, wording and "from" prices as on the live products page
CAT_CARDS = [
    ('/product-category/thecankey/', 'TheCanKey', '/wp-content/uploads/2026/12/cat-thecankey.webp', 'TheCanKey opener on a one-quart turbine oil can'),
    ('/product-category/dust-cap/', 'DustCap', '/wp-content/uploads/2026/12/cat-dustcap.webp', 'DustCaps with the FOD reminder logo on an opened turbine oil can'),
    ('/product-category/funnel-cap/', 'FunnelCap', '/wp-content/uploads/2026/12/cat-funnelcap.webp', 'FunnelCap with flex hose and two bottle adapters'),
    ('/product/fod-bag/', 'FOD Bag', '/wp-content/uploads/2026/12/cat-fodbag.webp', 'Red TheCanKey FOD Bag with adjustable belt and FOD logo'),
]

def low_price(paths):
    """Lowest price per piece across products, from the live price data."""
    return min(min([v for _, v in PRICES[x]['tiers']] or [PRICES[x]['price']]) for x in paths)

def cat_from(url):
    paths = [url] if url.startswith('/product/') else [q['path'] for q in prods_in(url)]
    if url == '/product-category/funnel-cap/':   # the card shows the FunnelCap itself, not the hose and nozzle accessories
        paths = [x for x in paths if 'funnelcap' in x]
    return f'From {money0(low_price(paths))}'

def cat_cards(h='h3', exclude=None):
    li = ''
    for url, name, src, alt in CAT_CARDS:
        if url == exclude: continue
        price = cat_from(url)
        li += (f'<li class="pcard"><div class="pc-img">{img_tag(src, alt, 800, 800, sizes="(min-width: 1024px) 280px, 45vw")}</div>'
               f'<div class="pc-body"><{h}><a href="{link(url)}">{esc(name)}</a></{h}><p>{esc(price)}</p></div></li>')
    return f'<ul class="pcards">{li}</ul>'

CARD_SQUARE = {'/product/dustcap-with-fod-logo/': '/wp-content/uploads/2026/12/cat-dustcap.webp'}

def prod_cards(items, h='h3'):
    li = ''
    for p in items:
        im = first_image(p); pr = PRICES[p['path']]
        # the card frame is square: a wide product photo uses its square version, so the whole product shows and fills the card
        if p['path'] in CARD_SQUARE: im = {**im, 'src': CARD_SQUARE[p['path']], 'size': list(_raw_size(CARD_SQUARE[p['path']]))}
        lo = from_price(p['path'])
        price = (f'From {money0(lo)}' if pr['tiers'] else money0(pr['price']))
        mn = f'Minimum {pr["min"]:,}' if pr['min'] > 1 else (pr.get('note', '').replace('Minimum order quantity: ', 'Minimum ') if pr.get('note', '').startswith('Minimum order quantity') else '')
        li += (f'<li class="pcard"><div class="pc-img">{img_tag(im["src"], im["alt"], im["size"][0], im["size"][1], sizes="(min-width: 1024px) 280px, 45vw")}</div>'
               f'<div class="pc-body"><{h}><a href="{link(p["path"])}">{esc(pname(p))}</a></{h}><p>{esc(price)}{" each" if not pr["tiers"] else ""}</p>'
               + (f'<p class="pc-min">{esc(mn)}</p>' if mn else '') + '</div></li>')
    return f'<ul class="pcards">{li}</ul>'

CATALOGUE = '/wp-content/uploads/2026/07/TheCanKey_Catalogue_2026.pdf'

def catalogue_end(title=None, text=None, label='Next step'):
    """Closing block with the catalogue (copy as in the menu) and a quote route."""
    title = title or '2026 catalog'
    text = text or 'Every product, size and print option in one PDF.'
    acts = (f'<div class="actions"><a class="btn btn-primary" href="{link(CATALOGUE)}">Download the catalog<span class="ic">{ICON["download"]}</span></a>'
            f'{btn4("Contact us", "/contact-us/", "line", False)}</div>')
    return (f'<section class="end" aria-labelledby="s-end"><div class="wrap g12"><p class="label">{esc(label)}</p>'
            f'<div class="main e-main"><div><h2 id="s-end">{esc(title)}</h2><p>{esc(text)}</p></div>{acts}</div></div></section>')


# ---------------------------------------------------------------- product pages
def _features(tbl):
    cells = []
    for td in tbl.find_all('td'):
        ps = td.find_all('p')
        if len(ps) >= 2: cells.append((sc(text_of(ps[0])), ''.join(str(x) for x in ps[1].contents)))
    return '<ul class="feats">' + ''.join(f'<li><h3>{esc(t)}</h3><p>{d}</p></li>' for t, d in cells) + '</ul>'

def _steps(tbl):
    items = []
    for td in tbl.find_all('td'):
        s = td.decode_contents()
        s = re.sub(r'^\s*<strong>\s*\d+\.\s*</strong>\s*', '', s).strip()
        items.append(s)
    return '<ol class="steps4">' + ''.join(f'<li>{x}</li>' for x in items) + '</ol>'

def _spec(tbl, caption):
    rows = []
    for tr in tbl.find_all('tr'):
        tds = tr.find_all('td')
        if len(tds) != 2: continue
        k, v = text_of(tds[0]), tds[1].decode_contents().strip()
        if '[confirm' in v: continue                                   # unfinished placeholder on the live page, left out
        if k.lower() in ('price', 'minimum order', 'sku'): continue      # shown in the buy box from live shop data
        rows.append(f'<tr><th scope="row">{esc(k)}</th><td>{v}</td></tr>')
    return f'<div class="table-wrap"><table class="spec"><caption class="sr">{esc(caption)}</caption><tbody>{"".join(rows)}</tbody></table></div>'

def product_body(p):
    """Product description: features to tiles, numbered steps to a list, the spec table to a clean table,
    short stand-alone lines that act as headings to h3, the datasheet link to the buy box."""
    soup = BeautifulSoup(p['html'], 'html.parser')
    nodes = [n for n in soup.contents if not (isinstance(n, NavigableString) and not n.strip())]
    lead = text_of(nodes[0]) if nodes and getattr(nodes[0], 'name', '') == 'p' else ''
    if lead: nodes = nodes[1:]
    sheet = None; related = None; out = []
    i = 0
    while i < len(nodes):
        n = nodes[i]; name = getattr(n, 'name', None)
        nxt = nodes[i + 1] if i + 1 < len(nodes) else None
        if name == 'a' and n.get('href', '').endswith('.pdf'):
            sheet = n['href']
        elif name == 'h2':
            out.append(('h2', sc(text_of(n), [pname(p)])))
        elif name == 'table':
            first = n.find('td')
            if first and len(first.find_all('p')) >= 2: out.append(('html', _features(n)))
            elif first and first.find('strong') and re.match(r'\s*\d+\.', first.get_text()): out.append(('html', _steps(n)))
            else: out.append(('html', _spec(n, pname(p) + ' specification')))
        elif name == 'p':
            t = text_of(n)
            links = n.find_all('a')
            if links and all(a.get('href', '').startswith('/product/') for a in links) and len(links) >= 2 and nxt is None:
                related = (out.pop()[1] if out and out[-1][0] == 'h3' else None, str(n))
            elif (len(t) < 60 and not t.endswith(('.', ':', '!', '?')) and not links and getattr(nxt, 'name', None) in ('p', 'ul')):
                out.append(('h3', sc(t, [pname(p)])))
            else:
                out.append(('html', str(n)))
        elif name == 'ul':
            if related is None and nxt is None and out and out[-1][0] == 'html' and n.find('a'):
                out.append(('html', str(n)))
            else: out.append(('html', str(n)))
        elif isinstance(n, NavigableString):
            if n.strip(): out.append(('html', f'<p>{n.strip()}</p>'))
        else:
            out.append(('html', str(n)))
        i += 1
    # group into sections by h2
    secs = []; cur = {'h2': None, 'parts': []}
    for kind, v in out:
        if kind == 'h2':
            if cur['parts'] or cur['h2']: secs.append(cur)
            cur = {'h2': v, 'parts': []}
        elif kind == 'h3': cur['parts'].append(f'<h3>{esc(v)}</h3>')
        else: cur['parts'].append(v)
    if cur['parts'] or cur['h2']: secs.append(cur)
    return lead, sheet, secs, related

def gallery(p):
    seen = set(); ims = []
    for im in p.get('images') or []:
        if im['src'] in seen: continue
        seen.add(im['src']); ims.append(im)
    key = 'DustCap' if 'dust' in p['path'] else ('TheCanKey' if 'thecankey' in p['path'] else None)
    if key and not ims[0]['alt'].startswith(key):
        pick = next((im for im in ims if im['alt'].startswith(key)), None)
        if pick: ims.remove(pick); ims.insert(0, pick)
    if p['path'] in CARD_SQUARE:   # wide main photo: its square version leads the gallery, so the frame is filled
        sq = CARD_SQUARE[p['path']]; ims[0] = {**ims[0], 'src': sq, 'size': list(_raw_size(sq))}
    main = ims[0]
    big = img_tag(main['src'], main['alt'], main['size'][0], main['size'][1], sizes='(min-width: 1024px) 560px, 100vw', eager=True)
    thumbs = ''
    for k, im in enumerate(ims):
        v = media_variants(im['src'])
        full = v[1] if v else link(im['src'])
        srcset = v[0] if v else ''
        thumbs += (f'<li><a href="{full}" data-srcset="{srcset}" data-alt="{esc(im["alt"])}"{" aria-current=true" if k == 0 else ""}>'
                   f'{img_tag(im["src"], im["alt"], im["size"][0], im["size"][1], sizes="88px")}</a></li>')
    return f'<div class="gal"><div class="gal-main">{big}</div>' + (f'<ul class="gal-thumbs" aria-label="More photos">{thumbs}</ul>' if len(ims) > 1 else '') + '</div>'

def buy_box(p, lead, sheet):
    pr = PRICES[p['path']]; name = pname(p)
    tiers = pr['tiers']
    if tiers:
        lo = min(v for _, v in tiers)
        price = f'<p class="bb-price"><span>From</span> <b>{money0(lo)}</b> <span>each at {esc(tiers[-1][0] if tiers[-1][1] == lo else "volume")}</span></p>'
        rows = ''.join(f'<tr><th scope="row">{esc(q)}</th><td>{money0(v)}</td></tr>' for q, v in tiers)
        table = (f'<details class="tiers4"{" open" if len(tiers) <= 8 else ""}><summary>Price per piece by quantity</summary>'
                 f'<table><caption class="sr">{esc(name)} price per piece by quantity, USD</caption><thead><tr><th scope="col">Quantity</th><th scope="col">Each</th></tr></thead><tbody>{rows}</tbody></table></details>')
    else:
        price = f'<p class="bb-price"><b>{money0(pr["price"])}</b> <span>each</span></p>'
        table = ''
    mn = pr['min']
    note = pr.get('note', '')
    note_min = int(re.search(r'(\d+) units', note).group(1)) if 'units' in note else 1
    qmin = max(mn, note_min)
    data_t = json.dumps([[int(re.sub(r'\D', '', q.split(' ')[0])), v] for q, v in tiers]) if tiers else json.dumps([[1, pr['price']]])
    form = (f'<form class="buy" method="get" action="{link("/cart/")}" data-tiers=\'{data_t}\'>'
            f'<input type="hidden" name="add-to-cart" value="{pr["id"]}">'
            f'<label class="qty"><span>Quantity</span><input type="number" name="quantity" min="{qmin}" step="1" value="{qmin}" inputmode="numeric" required></label>'
            f'<button class="btn btn-primary" type="submit">Add to cart{ARROW}</button>'
            f'<p class="buy-total" aria-live="polite"></p></form>')
    facts = [f'<li><span>Part number</span><b>{esc(pr["sku"].replace("P/N ", ""))}</b></li>']
    if mn > 1: facts.append(f'<li><span>Minimum order</span><b>{mn:,}</b></li>')
    elif note: facts.append(f'<li><span>Minimum order</span><b>{esc(note.replace("Minimum order quantity: ", ""))}</b></li>')
    if p.get('schema_product', {}).get('nsn'): facts.append(f'<li><span>NATO Stock Number</span><b>{esc(p["schema_product"]["nsn"])}</b></li>')
    sheet_a = f'<a class="more" href="{link(sheet)}"><span>Download the datasheet (PDF)</span>{ICON["download"]}</a>' if sheet else ''
    slug = p['path'].strip('/').split('/')[-1]
    printed = 'printed' in slug and 'non-printed' not in slug
    # FOD logo items are neither custom printed nor plain, so the FAQ's timing and the terms' return rule are not assumed for them
    fodlogo = 'fod-logo' in slug
    # what happens after the order, in the FAQ and terms wording
    nxt = (['E-proof within 1 to 2 days, for your approval before printing starts', 'Normally 2 to 3 weeks delivery from order']
           if printed else ([] if fodlogo else ['Non-printed products normally ship the next day after the order']))
    nxt += ['Worldwide delivery with DHL and FedEx, with a tracking number', 'Flat-rate shipping, shown before you pay']
    if not printed and not fodlogo: nxt.append(f'Return within 30 days of receipt. <a href="{link("/terms-and-conditions/")}">Terms</a>')
    after = '<div class="bb-next"><p class="bb-h">After you order</p><ul>' + ''.join(f'<li>{x if "<a" in x else esc(x)}</li>' for x in nxt) + f'</ul><a class="bb-faq" href="{link("/delivery-and-returns/")}">Delivery, payment and returns</a></div>'
    head = (f'<div class="bhead"><p class="label">{esc(pr["sku"])}</p><h1 data-edit="title">{esc(name)}</h1><p class="lead">{esc(lead)}</p>{price}</div>')
    return head, (f'<div class="bbox">'
            f'{form}{table}{after}<ul class="bb-facts">{"".join(facts)}</ul>'
            f'<p class="bb-help">Questions about print, artwork or larger quantities? <a href="{link("/contact-us/")}">Ask Torben for a quote</a>.</p>{sheet_a}</div>')

def product_ld(p, name):
    pr = PRICES[p['path']]; sp = p.get('schema_product', {})
    url = canonical(p['path'])
    imgs = []
    for im in p.get('images') or []:
        v = media_variants(im['src'])
        u = SITE + '/' + (v[0].split(', ')[-1].split(' ')[0]).lstrip('/') if v else SITE + im['src']
        if u not in imgs: imgs.append(u)
    if pr['tiers']:
        vals = [v for _, v in pr['tiers']]
        offers = {'@type': 'AggregateOffer', 'priceCurrency': 'USD', 'lowPrice': f'{min(vals):.2f}', 'highPrice': f'{max(vals):.2f}', 'offerCount': len(vals),
                  'availability': 'https://schema.org/InStock', 'url': url}
    else:
        offers = {'@type': 'Offer', 'priceCurrency': 'USD', 'price': f'{pr["price"]:.2f}', 'availability': 'https://schema.org/InStock', 'url': url,
                  'seller': {'@id': ORG['@id']}}
    d = {'@type': 'Product', '@id': url + '#product', 'name': name, 'url': url, 'sku': pr['sku'].replace('P/N ', ''), 'mpn': pr['sku'].replace('P/N ', ''),
         'description': p['meta_description'], 'image': imgs[:6], 'brand': {'@type': 'Brand', 'name': 'TheCanKey'}, 'manufacturer': {'@id': ORG['@id']}, 'offers': offers}
    if sp.get('nsn'): d['additionalProperty'] = [{'@type': 'PropertyValue', 'name': 'NATO Stock Number', 'value': sp['nsn']}]
    return d

def product_page(p):
    name = pname(p)
    lead, sheet, secs, related = product_body(p)
    crumbs = crumbs_for(p)[:-1] + [{'name': name, 'url': p['path']}]
    cat = next((c for c in CAT_ORDER if CAT_SLUG[c] in p['categories']), None)
    if cat and cat != '/product-category/fod-bag/':
        crumbs = [crumbs[0], crumbs[1], {'name': PAGES[cat]['h1'], 'url': cat}, crumbs[-1]]
    bhead, bbox = buy_box(p, lead, sheet)
    top = (f'<section class="ptop"><div class="wrap"><div class="label-crumbs">{crumbs_v4(crumbs)}</div>'
           f'<div class="ptop-grid">{bhead}{gallery(p)}{bbox}</div></div></section>')
    body = ''
    for k, s in enumerate(secs):
        h2 = esc(s['h2']) if s['h2'] else None
        inner = f'<div class="main body pbody">{"".join(s["parts"])}</div>'
        body += sec4(inner, soft=(k % 2 == 0), h2=h2, sid=f's{k}', cls='pb')
    if related:
        h, para = related
        body += sec4(f'<div class="main body">{tidy(re.sub(r"<br/?>\s*", " ", para))}</div>', h2=esc(sc(h)) if h else 'Other options', sid='s-rel', cls='pb')
    if cat:
        others = [x for x in prods_in(cat) if x['path'] != p['path']]
        if others:
            body += sec4(f'<div class="full">{prod_cards(others)}</div>', soft=True, h2=f'More in {esc(PAGES[cat]["h1"])}', sid='s-more')
    main = top + body + catalogue_end()
    return shell(p, main, [webpage_ld(p, 'ItemPage', name), product_ld(p, name)], crumbs=crumbs, og_type='product',
                 image=og_for(first_image(p)))

def og_for(im):
    if not im: return None
    v = media_variants(im['src'])
    if not v: return None
    u = v[0].split(', ')[-1].split(' ')[0]
    w = int(v[0].split(', ')[-1].split(' ')[1].rstrip('w'))
    h = round(v[3] * w / v[2])
    return {'url': SITE + '/' + u.lstrip('/'), 'w': w, 'h': h, 'alt': im['alt']}


# ---------------------------------------------------------------- category pages and the products overview
def category_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    paras = [str(x) for x in soup.find_all('p')]
    if not paras:   # DustCap and FunnelCap: the live text sits loose under the heading, not in <p> tags
        for h in soup.find_all(re.compile('^h[1-6]$')): h.decompose()
        loose = re.sub(r'\s+', ' ', soup.get_text(' ')).strip()
        paras = [f'<p>{esc(loose)}</p>'] if loose else []
    items = prods_in(p['path'])
    hero = top4(crumbs_for(p), p['h1'], '', '')
    intro = sec4(f'<div class="main body"><div class="statement-sm">{"".join(tidy(x) for x in paras)}</div></div>', label=None)
    grid = sec4(f'<div class="full">{prod_cards(items)}</div>', soft=True, h2=f'{esc(p["h1"])} options', sid='s-opts')
    extra = ''
    if p['path'] == '/product-category/thecankey/':
        # proof that is specific to the opener: the lab result, wording from the Material Quality page
        extra = sec4('<div class="main"><p class="statement-sm">' + LAB_LINE + '</p>' + LAB_BOX + f'<a class="more" href="{link("/material-quality/")}"><span>See the test results</span>{ICON["arrow"]}</a></div>',
                     label='Lab results', h2=LAB_H2, sid='s-lab')
    ld = webpage_ld(p, 'CollectionPage', p['h1'])
    ld['mainEntity'] = {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': canonical(x['path']), 'name': pname(x)} for i, x in enumerate(items)]}
    return shell(p, hero + intro + grid + extra + catalogue_end(), [ld])

def products_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    lead = text_of(soup.find('h3'))
    hero = top4(crumbs_for(p), p['h1'], esc(lead), f'<div class="actions">{btn4("Shop all products", "/products/")}</div>')
    cats = sec4(f'<div class="full">{cat_cards()}</div>', soft=True, h2='Product categories', sid='s-cats')
    # sector counts, as on the live page (the counters animate from 0, so the numbers come from the page source)
    sectors = [('94', 'Maintenance Firms', '2024/10/6.png'), ('49', 'Airlines', '2024/10/3.png'), ('38', 'Helicopter Operators', '2024/10/4.png'),
               ('68', 'Aircraft Operators', '2024/10/5.png'), ('17', 'Air Forces', '2024/10/1.png'), ('11', 'Air Ambulances', '2024/10/9.png'),
               ('96', 'Parts Distributors', '2024/10/8.png'), ('14', 'Manufacturers', '2024/10/7.png'), ('3', 'Police Forces', '2024/10/2.png')]
    tl = ''.join(f'<li><span class="s-ic">{img_tag("/wp-content/uploads/" + ic, "", 500, 500, sizes="40px")}</span><b>{n}+</b><span>{esc(t)}</span></li>' for n, t, ic in sectors)
    users = sec4(f'<div class="full"><ul class="sectors">{tl}</ul></div>', h2='Users of TheCanKey products', sid='s-users')
    quotes = testimonials(soup)
    say = sec4(f'<div class="full">{quotes}</div>', soft=True, h2='What our clients say', sid='s-say')
    ld = webpage_ld(p, 'CollectionPage', p['h1'])
    return shell(p, hero + cats + users + say + catalogue_end(), [ld])

def testimonials(soup):
    """Quotes with name and role, from the live markup (name line in <strong>, quote in the next <p>)."""
    out = []
    ps = soup.find_all('p')
    for k, para in enumerate(ps):
        st = para.find_all('strong')
        who = ' '.join(text_of(s) for s in st).strip()
        if who and ' | ' in who and k + 1 < len(ps):
            q = text_of(ps[k + 1]).strip('“”"')
            name, role = [x.strip() for x in who.split(' | ', 1)]
            out.append((q, name, role))
    li = ''.join(f'<li><blockquote><p>{esc(q)}</p></blockquote><p class="q-who"><b>{esc(n)}</b><span>{esc(r)}</span></p></li>' for q, n, r in out)
    return f'<ul class="quotes">{li}</ul>'


# ---------------------------------------------------------------- FAQ
def faq_groups(html_text):
    """Groups of (question, answer html) under their h3, from the live FAQ markup."""
    soup = BeautifulSoup(html_text, 'html.parser')
    groups = []; cur = None
    for n in soup.find_all(['h3', 'details']):
        if n.name == 'h3':
            t = text_of(n)
            if t.endswith('.'): continue                      # the page's tagline, not a group
            cur = [t, []]; groups.append(cur)
        elif cur is not None:
            q = text_of(n.find('summary')); n.find('summary').extract()
            a = n.decode_contents().strip()
            if not a.startswith(('<p', '<ul', '<ol')): a = f'<p>{a}</p>'
            a = re.sub(r'<a href="(https://(?:www\.)?youtu[^"]+)"[^>]*>[^<]+</a>', r'<a href="\1" rel="noopener" target="_blank">watch the video</a>', a)
            cur[1].append((q, a))
    return groups

FAQ_MORE = {
    'What does FOD stand for in aviation?': ('/fod-guide/', 'Read the FOD Prevention Guide'),
    'How does FOD enter a turbine engine during oil servicing?': ('/fod-guide/', 'How contamination happens, in the FOD Prevention Guide'),
    'What is TheCanKey and how is it different from a standard can opener?': ('/material-quality/', 'See the Saybolt test results'),
    "Why can't the oil filter protect the engine from contamination?": ('/fod-guide/', 'Filters and the oil film, in the FOD Prevention Guide'),
    'Is TheCanKey certified and approved for military use?': ('/product-category/thecankey/', 'See the TheCanKey openers'),
    'How long does TheCanKey last?': ('/material-quality/', 'See the material and test detail'),
    'Does TheCanKey work with all turbine oil cans?': ('/product-category/funnel-cap/', 'See the FunnelCap range'),
    'Can I get TheCanKey with my company logo?': ('/product/thecankey-printed-1-color/', 'See logo print options and prices'),
}

def accordion(items, prefix, more=True):
    out = ''
    for k, (q, a) in enumerate(items):
        m = FAQ_MORE.get(q) if more else None
        extra = f'<p class="acc-more"><a href="{link(m[0])}">{esc(m[1])}</a></p>' if m else ''
        out += (f'<details class="acc" id="{prefix}{k + 1}"><summary><h3>{esc(q)}</h3><span class="acc-ic" aria-hidden="true"></span></summary>'
                f'<div class="acc-a">{tidy(a)}{extra}</div></details>')
    return f'<div class="accs">{out}</div>'

# Questions AI assistants answer without naming TheCanKey (Client Hub, AI checks, November 2026).
# Every sentence is Torben's own wording from the approved homepage FAQ, the FOD Prevention Guide, his articles, or a style-guide proof point.
def faq_fod():
    return [
        ('How do I prevent FOD contamination when servicing aircraft engine oil?',
         '<p>Control the moment the can is opened, then keep the oil clean until it is in the engine. '
         'The most overlooked source of FOD contamination in turbine engines is the oil can opening process itself. '
         'When a screwdriver, multi-tool, or improvised sharp tool is used to open a turbine oil can, small metal fragments are generated and fall directly into the oil.</p>'
         '<ul><li>Before you open the can: can exterior and lid wiped clean and dry; funnel or filler clean, dry and dedicated to this fluid; clean gloves on.</li>'
         '<li>Open with a tool designed and tested for the purpose. No screwdrivers, pliers or knives.</li>'
         '<li>Pour without spilling, inside or outside the cowling.</li>'
         "<li>Seal any part used can immediately, and mark it with today's date.</li></ul>"
         f'<p>TheCanKey makes a product for each step: <a href="{link("/product-category/thecankey/")}">TheCanKey</a>, a FOD-free turbine oil can opener (Saybolt certified FOD-free); '
         f'the <a href="{link("/product-category/dust-cap/")}">DustCap</a>, a resealable lid for opened cans; and the <a href="{link("/product-category/funnel-cap/")}">FunnelCap</a>, closed dispensing straight from the original can.</p>'
         f'<p class="acc-more"><a href="{link("/fod-guide/")}#s23">The full hangar checklist, in the FOD Prevention Guide</a></p>'),
        ('Is it safe to open a turbine oil can with a screwdriver?',
         '<p>No. The risk of metal debris in the oil, and so in the engine, increases significantly when the wrong tools, like flat-nosed pliers, screwdrivers or Leatherman tools, are used to open the can. '
         'In a test commissioned by TheCanKey, a turbine oil can was punctured once with a 5 mm screwdriver, and Spectro | Jet-Care reported more than 1,000 particles measuring up to 30 microns from that single punch.</p>'
         '<p>Unlike screwdrivers or multi-tools, TheCanKey is made from a reinforced composite polymer that does not shed metal particles or debris during the opening process.</p>'
         f'<p class="acc-more"><a href="{link("/product-category/thecankey/")}">See TheCanKey oil can opener</a></p>'),
        ('Can metal particles from opening oil cans damage a turbine engine?',
         '<p>Yes. When a screwdriver, multi-tool, or improvised sharp tool is used to open a turbine oil can, small metal fragments are generated and fall directly into the oil. '
         'These particles are often invisible to the naked eye, pass through standard oil filters undetected, and reach the bearing surfaces, where even microscopic contamination can cause significant long-term damage.</p>'
         '<p>In a test commissioned by TheCanKey, a turbine oil can was punctured once with a 5 mm screwdriver. Spectro | Jet-Care reported more than 1,000 particles measuring up to 30 microns from that single punch. '
         'A standard turbine oil filter reliably captures particles from about 15 microns and above, and the bearing oil film is between 0.05 and 0.5 microns thick. '
         'Damage to bearings and gear teeth can occur from hard particles as small as 5 microns. Metal cast off when a can is opened can also end up on the chip detector and trigger a false chip light warning.</p>'
         f'<p>TheCanKey was tested by Saybolt Laboratories and found to introduce no metal particles into the oil, new and used.</p>'
         f'<p class="acc-more"><a href="{link("/one-punch-1000-particles/")}">Read the lab result: one punch, more than 1,000 particles</a></p>'),
    ]

def faq_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    tag = text_of(soup.find('h3'))
    groups = [('FOD and oil servicing', faq_fod())] + [(sc(g), items) for g, items in faq_groups(p['html']) if items]
    hero = top4(crumbs_for(p), p['h1'], esc(tag), f'<div class="actions">{btn4("Contact us", "/contact-us/")}</div>',
                extra='<ul class="jump">' + ''.join(f'<li><a href="#g{k}">{esc(g)}</a></li>' for k, (g, _) in enumerate(groups)) + '</ul>')
    body = ''
    for k, (g, items) in enumerate(groups):
        body += sec4(f'<div class="main">{accordion(items, f"q{k}-", more=False)}</div>', soft=(k % 2 == 0), h2=esc(g), sid=f'g{k}')
    body += sec4(f'<div class="full">{cat_cards()}</div>', h2='Our FOD prevention products', sid='s-prod')
    qa = [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': re.sub(r'\s+', ' ', BeautifulSoup(a, 'html.parser').get_text(' ', strip=True))}}
          for _, items in groups for q, a in items]
    ld = webpage_ld(p, 'FAQPage', p['h1']); ld['mainEntity'] = qa
    return shell(p, hero + body + catalogue_end(), [ld])


# ---------------------------------------------------------------- global footprint
FOOT = json.load(open(ROOT / 'content' / 'footprint.json'))['countries']

def footprint_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    intro = [str(x) for x in soup.find_all('p')][:1]
    hero = top4(crumbs_for(p), p['h1'], re.sub(r'^<p>|</p>$', '', intro[0].strip()), '')
    intro_s = ''
    rows = sorted(FOOT.items(), key=lambda kv: (-kv[1]['n'], kv[0]))
    def sectors(s):
        return ', '.join(f'{k} {v}' for k, v in sorted(s.items(), key=lambda kv: -kv[1])) or '–'
    top = ''.join(f'<tr><th scope="row">{esc(c)}</th><td class="num">{d["n"]}</td><td>{esc(sectors(d["s"]))}</td></tr>' for c, d in rows)
    mapfig = (f'<figure class="map4"><img src="{asset("assets/img/client-map.svg")}" width="960" height="500" alt="World map with a red dot for each country where TheCanKey has clients; larger dots mean more clients" loading="lazy" decoding="async">'
              '<figcaption><span class="lg"><i class="hi"></i>10 or more clients</span><span class="lg"><i></i>1 to 9 clients</span></figcaption></figure>')
    table = (f'<details class="tiers4 wide"><summary>Clients by country and sector</summary><div class="table-wrap" tabindex="0" role="region" aria-label="Clients by country">'
             f'<table class="data"><thead><tr><th scope="col">Country</th><th scope="col" class="num">Clients</th><th scope="col">Sectors</th></tr></thead><tbody>{top}</tbody></table></div></details>')
    tiles = ('<ul class="tiles" aria-label="TheCanKey in numbers"><li class="t-dark"><span>Years of experience in aviation</span><b>33</b></li>'
             '<li><span>Clients worldwide</span><b>520+</b></li><li class="t-red"><span>Products sold globally</span><b>275,000+</b></li><li><span>Countries across the globe</span><b>60+</b></li></ul>')
    m = sec4(f'<div class="full">{mapfig}{tiles}{table}</div>', soft=True, h2='Where our clients are', sid='s-map')
    # sectors block (raw text in the export: title line, then description line)
    txt = soup.get_text('\n')
    sec_text = txt[txt.find('Trusted Across Every Sector'):txt.find('Your Brand. One Standard.')]
    lines = [l.strip() for l in sec_text.split('\n') if l.strip()]
    head, lead_s, pairs = lines[0], lines[1], lines[2:]
    cells = ''.join(f'<li><h3>{esc(sc(pairs[i]))}</h3><p>{esc(pairs[i + 1])}</p></li>' for i in range(0, len(pairs) - 1, 2))
    sect = sec4(f'<div class="main"><p class="statement-sm">{esc(lead_s)}</p></div><div class="full"><ul class="feats three">{cells}</ul></div>', h2=esc(sc(head)), sid='s-sect')
    # brand block and photo gallery
    b0 = txt.find('Your Brand. One Standard.')
    bl = [l.strip() for l in txt[b0:].split('\n') if l.strip()]
    brand_h, brand_sub = bl[0], bl[1]
    brand_p = [str(x) for x in soup.find_all('p')][-1]
    imgs = soup.find_all('img')
    gal = ''.join(f'<li>{img_tag(im["src"], im.get("alt", ""), int(im.get("width") or 1200), int(im.get("height") or 1200), sizes="(min-width: 1024px) 300px, 45vw")}</li>' for im in imgs)
    brand = sec4(f'<div class="main"><p class="statement-sm">{esc(sc(brand_sub))}</p><div class="body">{tidy(brand_p).replace(".Whether", ". Whether")}</div>'
                 f'<div class="actions">{btn4("Contact us", "/contact-us/")}</div></div><div class="full"><ul class="photos">{gal}</ul></div>',
                 soft=True, h2=esc(sc(brand_h)), sid='s-brand')
    return shell(p, hero + intro_s + m + sect + brand, [webpage_ld(p)])


# ---------------------------------------------------------------- retail and dealers
RETAIL = [('/wp-content/uploads/2026/12/partner-94.webp', 'Helicopter Work Aids'), ('/wp-content/uploads/2026/12/partner-95.webp', 'Aircraft Spruce & Specialty Co.'),
          ('/wp-content/uploads/2026/12/partner-66.webp', 'Boeing'), ('/wp-content/uploads/2026/12/partner-93.webp', 'Pooleys Flight Equipment'),
          ('/wp-content/uploads/2026/12/partner-96.webp', 'SkyGeek'), ('/wp-content/uploads/2026/12/partner-sju.webp', 'SJU Pilot Store'),
          ('/wp-content/uploads/2026/12/partner-pji.webp', 'Pilot John International'), ('/wp-content/uploads/2026/12/partner-92.webp', 'Stahlwille'), ('/wp-content/uploads/2026/12/partner-apa.webp', 'Aero Parts Africa')]

def retail_logos():
    li = ''.join(f'<li>{img_tag(src, n + " logo", 500, 200, sizes="240px")}</li>' for src, n in RETAIL)
    return f'<ul class="logo-dark">{li}</ul>'

def benefits(soup):
    """Benefit tiles: icon, title, text (the page repeats each title with an arrow; the second copy holds the text)."""
    out = []
    stop = soup.find('h2', string=re.compile('Products'))
    for h in soup.find_all('h3'):
        if stop and h.find_previous('h2') is not None and 'Products' in text_of(h.find_previous('h2')) and 'Benefits' not in text_of(h.find_previous('h2')): break
        t = text_of(h)
        if '➜' in t: continue
        t = sc(t)
        p_ = h.find_next_sibling('p')
        ic = h.find_previous('img')
        if p_ is None or ic is None: continue
        out.append((t, p_.decode_contents(), ic['src']))
    return out

def benefit_tiles(items, cols=''):
    li = ''.join(f'<li><span class="b-ic">{img_tag(src, "", 500, 500, sizes="44px")}</span><h3>{esc(t)}</h3><p>{d}</p></li>' for t, d, src in items)
    return f'<ul class="feats{(" " + cols) if cols else ""} icons">{li}</ul>'

def retailer_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    h3 = text_of(soup.find('h3'))
    hero = top4(crumbs_for(p), p['h1'], esc(h3), f'<div class="actions">{btn4("Contact us", "#s-form")}</div>')
    net = sec4(f'<div class="full">{retail_logos()}</div>', soft=True, h2='Our collaborative retail network', sid='s-net')
    b_intro = [x for x in soup.find_all('p') if 'take pride in fostering' in x.get_text()][0]
    ben = sec4(f'<div class="main"><div class="body">{str(b_intro)}</div></div><div class="full">{benefit_tiles(benefits(soup), "three")}</div>',
               h2='Benefits of adding our products', sid='s-ben')
    prods = sec4(f'<div class="full">{cat_cards()}</div>', soft=True, h2='Our FOD prevention products', sid='s-prod')
    form_note = [x for x in soup.find_all('p') if 'retail partner' in x.get_text()][0]
    form = v4_contact({}, '').replace('<div class="g12 contact-grid">', '<div class="contact-grid full g12">')
    form = form.replace('<form class="form"', '<form class="form" data-topic="retail"').replace(
        '<label>Your message', '<input type="hidden" name="topic" value="Distributor"><label>Your message')
    contact = sec4(f'<div class="main"><div class="body">{str(form_note)}</div></div>{form}', h2='Contact us', sid='s-form', cls='tight-top')
    return shell(p, hero + net + ben + prods + contact, [webpage_ld(p)])

def local_dealer_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    h3 = text_of(soup.find('h3'))
    intro = [x for x in soup.find_all('p') if 'Find trusted local dealers' in x.get_text()][0]
    hero = top4(crumbs_for(p), p['h1'], esc(h3), f'<div class="actions">{btn4("Shop now", "/products/")}</div>')
    body = sec4(f'<div class="main"><p class="statement-sm">{intro.decode_contents()}</p></div><div class="full">{retail_logos()}</div>',
                soft=True, h2='Where to buy TheCanKey products', sid='s-dealers')
    # The mission text on the live page repeats the About page word for word; it lives there, and this page links to it.
    more = sec4(f'<div class="main"><div class="body"><p>Our mission and commitment, the tests behind the products and the founder are on the '
                f'<a href="{link("/about-us/")}">About us</a> page. To stock TheCanKey products yourself, see <a href="{link("/retailer/")}">Become a distributor</a>.</p></div></div>',
                h2='About TheCanKey', sid='s-about')
    return shell(p, hero + body + more + catalogue_end(), [webpage_ld(p)])


# ---------------------------------------------------------------- knowledge hub
VIDEOS = [('https://youtu.be/a7T8E_HoyJ8', 'Video on the TheCanKey YouTube channel'), ('https://youtu.be/-GkmpaqhMc4', 'Video on the TheCanKey YouTube channel')]

def knowledge_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    lead = text_of(soup.find('p'))
    hero = top4(crumbs_for(p), p['h1'], esc(lead), f'<div class="actions">{btn4("Read the FOD Prevention Guide", "/fod-guide/")}{btn4("Contact us", "/contact-us/", "line", False)}</div>')
    guide = sec4(f'<div class="main"><div class="guide-card"><div><p class="label">Edition two, 2026</p><h3>The FOD Prevention Guide</h3>'
                 f'<p>The forgotten foreign object debris. What it does to a turbine engine, and how to keep it out.</p><p class="meta">Edition two, 2026 · 37 pages · free to read, download and share</p></div>'
                 f'<div class="actions">{btn4("Read the guide", "/fod-guide/")}<a class="btn btn-line" href="{link("/wp-content/uploads/2026/08/TheCanKey_FOD_Guide_2026.pdf")}">Download the PDF<span class="ic">{ICON["download"]}</span></a></div></div></div>',
                 soft=True, h2='The FOD Prevention Guide', sid='s-guide')
    # the three latest articles, so the section shows what is there instead of only a button
    latest = ''.join(article_card(PAGES[a]) for a in LIVE_ARTICLES[:3])
    arts = sec4(f'<div class="full"><ul class="rcards acards">{latest}</ul></div><div class="main"><div class="actions">{btn4(f"All {len(LIVE_ARTICLES)} articles", "/articles/")}</div></div>',
                label='Articles', h2='Latest articles', sid='s-arts')
    vids = ''.join(f'<li><a href="{u}" rel="noopener" target="_blank"><span class="play" aria-hidden="true"></span><span>{esc(t)}</span><small>YouTube</small></a></li>' for u, t in VIDEOS)
    video = sec4(f'<div class="main"><ul class="vids">{vids}</ul><div class="actions">'
                 f'<a class="btn btn-line" href="https://www.youtube.com/@TheCanKeyFOD/featured" rel="noopener" target="_blank">Visit our YouTube channel for more{ARROW}</a></div></div>',
                 soft=True, h2='Video resources', sid='s-vid')
    cp = [x for x in soup.find_all('p') if 'expert guidance' in x.get_text()][0]
    contact = sec4(f'<div class="main e-main"><div class="body">{str(cp)}</div><div class="actions">{btn4("Contact us", "/contact-us/")}</div></div>', h2='Contact us', sid='s-contact')
    return shell(p, hero + guide + arts + video + contact, [webpage_ld(p, 'CollectionPage')])


# ---------------------------------------------------------------- legal, cookie policy, 404
def legal_html(html_text):
    s = re.sub(r'^\s*<h2>.*?</h2>', '', html_text, flags=re.S)
    s = re.sub(r'<p>\s*<strong>([^<]{2,90})</strong>\s*</p>', r'<h2>\1</h2>', s)
    s = re.sub(r'<p>\s*<strong>([^<]{2,90})</strong>\s*<br/?>', r'<h3>\1</h3><p>', s)
    return tidy(s)

PRIVACY_HTML = '''
<h2>Who we are</h2>
<p>TheCanKey ApS, Pallasvej 99, 6960 Hvide Sande, Denmark. CVR 29509867, VAT No. DK29509867.<br>Email: <a href="mailto:tj@thecankey.com">tj@thecankey.com</a>. Phone: <a href="tel:+4550910101">+45 50 91 01 01</a>.</p>
<p>TheCanKey ApS is the data controller for the personal data described here.</p>
<h2>What we collect and why</h2>
<h3>When you contact us</h3>
<p>The contact form asks for your name and email address, and optionally your phone number, company and how you heard about us. We use this to answer your message.</p>
<h3>When you order</h3>
<p>To deliver your order and send your invoice we collect your name, company, delivery and billing address, email address, phone number and order details. Card payments are handled by our payment provider. We do not see or store your card number.</p>
<h3>When you sign up for the newsletter</h3>
<p>We store your email address to send you our articles and news. Every email has an unsubscribe link.</p>
<h3>When you visit the website</h3>
<p>If you accept analytics cookies, Google Analytics records which pages are visited, in what order and from which country. If you decline, no analytics cookies are set. You can change your choice at any time with the "Cookie settings" link in the footer.</p>
<h3>Customer references</h3>
<p>As described in our <a href="/terms-and-conditions/">terms and conditions</a>, we may name business customers as references. We do not publish the names of private persons without their consent.</p>
<h2>Who receives your data</h2>
<p>We share data only with the companies that help us run the website and deliver orders:</p>
<ul>
<li>Cloudflare (website hosting and security)</li>
<li>WooCommerce and WooPayments, with Stripe (shop and payments)</li>
<li>Google (website statistics, email)</li>
<li>Mailchimp (newsletter)</li>
<li>Resend (delivery of contact form messages)</li>
<li>DHL and FedEx (delivery)</li>
</ul>
<p>Some of these companies are based in the United States. Where data leaves the EU, we rely on the safeguards these companies provide, such as the EU-US Data Privacy Framework or the EU standard contractual clauses.</p>
<p>We do not sell personal data.</p>
<h2>How long we keep it</h2>
<p>We keep personal data only as long as we need it for the purpose it was collected for. Order and invoice data is kept for as long as Danish bookkeeping rules require. Newsletter addresses are kept until you unsubscribe.</p>
<h2>Your rights</h2>
<p>You can ask us for a copy of the personal data we hold about you, ask us to correct or delete it, object to how we use it, or withdraw a consent you have given. Write to <a href="mailto:tj@thecankey.com">tj@thecankey.com</a>.</p>
<p>You can also complain to the Danish Data Protection Agency (Datatilsynet), <a href="https://www.datatilsynet.dk/">www.datatilsynet.dk</a>.</p>
<h2>Changes</h2>
<p>We update this page when something changes. Last updated: 15 December 2026.</p>
'''

def legal_page(p):
    hero = top4(crumbs_for(p), p['h1'], '', '')
    html_text = legal_html(p["html"])
    if p['path'] == '/terms-and-conditions/':   # TheCanKey ApS is Danish (confirmed by Ellie, 2 Dec 2026)
        html_text = html_text.replace('laws of Spain', 'laws of Denmark').replace('courts of Spain', 'courts of Denmark')
        # 3 Dec 2026, asked for by Torben: training use allowed, and customer references in marketing (wording signed off by Ellie, 15 Dec 2026; a Danish legal check is still recommended)
        a = 'except for content specifically made available for redistribution.</li>\n</ul>'
        assert a in html_text
        html_text = html_text.replace(a, a + '\n<p><strong>Training use.</strong> You may use our articles, guides and other information for internal training and education, provided TheCanKey is credited as the source and the material is not changed or sold. Any other use needs our written agreement. Contact <a href="mailto:tj@thecankey.com">tj@thecankey.com</a>.</p>', 1)
        b = 'include VAT where applicable.</p>'
        assert b in html_text
        html_text = html_text.replace(b, b + '\n<p><strong>Customer references.</strong> We may mention your company name, and logo-printed products we have made for you, as a reference in our marketing, for example on our website and social media. If you prefer not to be mentioned, tell us at <a href="mailto:tj@thecankey.com">tj@thecankey.com</a> and we will not do so, or will remove the mention.</p>', 1)
    if p['path'] == '/privacy-policy/':   # new text for the new site, signed off by Ellie on 15 Dec 2026 (replaces the WordPress boilerplate)
        html_text = PRIVACY_HTML
    body = sec4(f'<div class="main body legal">{html_text}</div>')
    return shell(p, hero + body, [webpage_ld(p)])

COOKIES = [
    ('Strictly necessary', 'cc_cookie', 'thecankey.com', 'Remembers your cookie choice.', '6 months'),
    ('Strictly necessary', 'woocommerce_cart_hash, woocommerce_items_in_cart', 'thecankey.com (shop)', 'Keep your cart working while you shop.', 'Session'),
    ('Strictly necessary', 'wp_woocommerce_session_*', 'thecankey.com (shop)', 'Links your cart to your visit.', '2 days'),
    ('Strictly necessary', '__stripe_mid, __stripe_sid', 'Stripe (checkout)', 'Fraud prevention when you pay by card.', '1 year / 30 minutes'),
    ('Analytics, only after you accept', '_ga, _ga_35WHPB2X20', 'Google Analytics 4', 'Anonymous statistics on which pages are read and how visitors find us.', '2 years'),
]

def cookie_page(p):
    hero = top4(crumbs_for(p), p['h1'], '', '')
    rows = ''.join(f'<tr><th scope="row">{esc(n)}</th><td>{esc(c)}</td><td>{esc(w)}</td><td>{esc(f)}</td><td>{esc(d)}</td></tr>' for c, n, w, f, d in COOKIES)
    body = (f'<p>This page lists the cookies thecankey.com uses, what each one does and how long it lasts. Analytics cookies are only set if you accept them in the cookie banner. '
            f'You can change your choice at any time with <button type="button" class="linklike js-only" data-cc="show-preferencesModal">Cookie settings</button>, which is also at the bottom of every page.</p>'
            f'<h2>The cookies we use</h2><div class="table-wrap" tabindex="0" role="region" aria-label="Cookies"><table class="data"><thead><tr><th scope="col">Cookie</th><th scope="col">Type</th>'
            f'<th scope="col">Set by</th><th scope="col">What it does</th><th scope="col">How long</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<h2>Questions</h2><p>See the <a href="{link("/privacy-policy/")}">privacy policy</a>, or write to <a href="mailto:tj@thecankey.com">tj@thecankey.com</a>.</p>')
    return shell(p, hero + sec4(f'<div class="main body legal">{body}</div>'), [webpage_ld(p)])

def notfound_page(p):
    hero = top4([], p['h1'], esc(BeautifulSoup(p['html'], 'html.parser').get_text(' ', strip=True)),
                f'<div class="actions">{btn4("Products", "/products/")}{btn4("FOD Prevention Guide", "/fod-guide/", "line", False)}</div>')
    out = shell(p, hero + sec4(f'<div class="full">{cat_cards()}</div>', soft=True, h2='Our FOD prevention products', sid='s-prod'), [], crumbs=[])
    return out.replace('<link rel="canonical" href="https://www.thecankey.com/404.html">\n', '').replace('<meta name="robots" content="noindex">\n', '').replace('<head>', '<head>\n<meta name="robots" content="noindex">', 1) if True else out


# ---------------------------------------------------------------- FOD Prevention Guide (the crafted guide block, restyled; text untouched)
GUIDE_RAW = ROOT / 'content' / 'fod_guide.html'   # the guide block as published in WordPress (decoded from the page export)

def guide_page(p):
    h = GUIDE_RAW.read_text(encoding='utf-8')
    h = re.sub(r'<style>.*?</style>', '', h, flags=re.S)
    h = re.sub(r'<script.*?</script>', '', h, flags=re.S)
    h = re.sub(r'<!--.*?-->', '', h, flags=re.S)
    h = h.replace('<a class="tck-skip" href="#guide-start">Skip to the guide</a>', '')
    h = re.sub(r'<div class="tck-corner[^"]*"></div>\s*', '', h)
    h = h.replace('<main id="guide-start">', '<div id="guide-start" class="tck-main">').replace('</main>', '</div>')
    h = h.replace('<span style="color:var(--tck-red);">can</span>', '<span class="red">can</span>')
    # images to local responsive copies
    def im(m):
        tag = m.group(0)
        src = re.search(r'src="([^"]+)"', tag).group(1).replace('https://www.thecankey.com', '')
        alt = re.search(r'alt="([^"]*)"', tag).group(1)
        return img_tag(src, alt, sizes='(min-width: 1024px) 720px, 100vw')
    h = re.sub(r'<img [^>]*>', im, h)
    h = tidy(h)
    h = h.replace('href="#toc-h">Back to contents', 'href="#toc-h">Back to contents')
    # the hero h1 is the page's only h1
    assert h.count('<h1') == 1
    crumbs = [{'name': 'Home', 'url': '/'}, {'name': 'Knowledge hub', 'url': '/knowledge-hub/'}, {'name': 'FOD Prevention Guide', 'url': '/fod-guide/'}]
    h = re.sub(r'<a class="tck-btn" (href="[^"]+") download>Download the PDF</a>',
               lambda m: f'<a class="btn btn-primary" {m.group(1)} download>Download the PDF<span class="ic">{ICON["download"]}</span></a>', h)
    main = f'<div class="wrap guide-crumbs label-crumbs">{crumbs_v4(crumbs)}</div>{h}'
    # FAQ answers for structured data, read from the guide's own FAQ block
    soup = BeautifulSoup(h, 'html.parser')
    qa = []
    for it in soup.select('.tck-faq-item'):
        q = text_of(it.select_one('.tck-faq-q-text')); a = text_of(it.select_one('.tck-faq-a'))
        qa.append({'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}})
    ld = webpage_ld(p, 'WebPage', 'FOD Prevention Guide'); ld['mainEntity'] = {'@type': 'FAQPage', 'mainEntity': qa}
    art = {'@type': 'Article', '@id': canonical(p['path']) + '#guide', 'headline': 'The FOD Prevention Guide: keeping debris out of turbine engine oil',
           'author': {'@id': PERSON['@id']} if PERSON.get('@id') else {'@type': 'Person', 'name': 'Torben Biehl Jensen'},
           'publisher': {'@id': ORG['@id']}, 'inLanguage': 'en-US', 'datePublished': p['date'], 'dateModified': p.get('modified') or p['date'], 'mainEntityOfPage': {'@id': canonical(p['path']) + '#webpage'},
           }
    og = og_for({'src': '/wp-content/uploads/2026/07/engine-in-hangar.webp', 'alt': 'Turbine engine open for maintenance in a hangar'})
    art['image'] = og['url'] if og else None
    out = shell(p, main, [ld, art], crumbs=crumbs, image=og)
    out = out.replace(f'<link rel="stylesheet" href="{asset("assets/css/v4.css")}">',
                      f'<link rel="stylesheet" href="{asset("assets/css/v4.css")}">\n<link rel="stylesheet" href="{asset("assets/css/guide.css")}">')
    return out.replace('</body>', f'<script src="{asset("assets/js/guide.js")}" defer></script>\n</body>')


# ---------------------------------------------------------------- homepage options (all built only from the live homepage, the /new-home/ draft, the guide and About)
def newhome_parts():
    h = PAGES['/new-home/']['html']
    soup = BeautifulSoup(h, 'html.parser')
    txt = lambda x: re.sub(r'\s+', ' ', x).strip()
    paras = [txt(x.get_text()) for x in soup.find_all('p')]
    intro = [x for x in paras if x.startswith('We are aircraft engineers')][0]
    i1, i2 = intro.split(' TheCanKey addresses', 1); i2 = 'TheCanKey addresses' + i2
    # benefits: icon image, then a title line, then a <p>
    ben = []
    for im in soup.find_all('img'):
        if '/2024/05/' not in im['src'] or 'Untitled' in im['src']: continue
        title = txt(im.next_sibling if isinstance(im.next_sibling, str) else '')
        p_ = im.find_next('p')
        if title and p_: ben.append((sc(title), esc(txt(p_.get_text())), im['src']))
    # testimonials: quote <p>, then name and role lines
    quotes = []
    for p_ in soup.find_all('p'):
        prev = p_.previous_sibling
        if isinstance(prev, str) and '“' in prev:
            tail = p_.next_sibling if isinstance(p_.next_sibling, str) else ''
            lines = [l.strip() for l in tail.split('\n') if l.strip()]
            if len(lines) >= 2: quotes.append((txt(p_.get_text()), lines[0], lines[1]))
    # FAQ: button = question, text after it = answer
    faq = []
    for b in soup.find_all('button'):
        a = b.next_sibling
        if isinstance(a, str) and txt(a): faq.append((txt(b.get_text()), f'<p>{esc(txt(a))}</p>'))
    return {'i1': i1, 'i2': i2, 'ben': ben, 'quotes': quotes, 'faq': faq}

def quote_list(quotes):
    li = ''.join(f'<li><blockquote><p>{esc(q)}</p></blockquote><p class="q-who"><b>{esc(n)}</b><span>{esc(r)}</span></p></li>' for q, n, r in quotes)
    return f'<ul class="quotes">{li}</ul>'

def big_logos():
    keys = ['airbus', 'safran', 'lufthansa-technik', 'us-navy', 'united', 'delta', 'exxonmobil', 'shell']
    return ''.join(f'<li><img src="{asset(f"assets/img/clients/{k}.webp")}" alt="{esc(CLIENT_NAMES[k])}" style="height:{round(LOGO_H[k]*1.05)}px" loading="lazy" decoding="async"></li>' for k in keys)

def home_hero(img_src, img_alt, h1, lead, cards, eyebrow, primary=('Shop now', '/products/'), second=('About TheCanKey', '/about-us/')):
    cl = ''.join(f'<li><b>{b}</b><span>{esc(t)}</span></li>' for b, t in cards)
    return (f'<section class="hero" aria-labelledby="h1"><div class="hero-img">{img_tag(img_src, img_alt, sizes="100vw", eager=True)}</div>'
            f'<div class="wrap"><div class="hero-text">{f'<p class="label">{esc(eyebrow)}</p>' if eyebrow else ''}<h1 id="h1" data-edit="title">{h1}</h1><p class="lead" data-edit="lead">{lead}</p>'
            f'<div class="actions">{btn4(*primary)}{btn4(second[0], second[1], "light", False)}</div></div>'
            f'<ul class="hero-cards{" four" if len(cards) > 2 else ""}" aria-label="TheCanKey in numbers">{cl}</ul></div></section>')

def logo_strip():
    return (f'<section class="logos" aria-label="Clients"><div class="wrap g12"><p class="label">Trusted by<b>520+ clients in 60+ countries</b></p>'
            f'<ul class="logo-grid main">{big_logos()}</ul></div></section>')

def home_ld(p):
    ws = {'@type': 'WebSite', '@id': SITE + '/#website', 'url': SITE + '/', 'name': 'TheCanKey', 'publisher': {'@id': ORG['@id']}, 'inLanguage': 'en-US'}
    return [ws, webpage_ld(p, 'WebPage', 'TheCanKey')]

def home_a(p):
    """Option A, the story: the /new-home/ draft order, cinematic."""
    n = newhome_parts()
    hero = home_hero('/wp-content/uploads/2026/07/oil-service-ramp.webp', 'Engineer carrying out turbine oil servicing on an aircraft', 'Stay FOD Free.',
                     'Foreign Object Damage Prevention Products. Certified. Trusted by 520+ clients in 60+ countries.',
                     [('33', 'Years of experience'), ('520+', 'Clients worldwide'), ('275K+', 'Products sold'), ('60+', 'Countries served')],
                     'FOD Prevention Products for Turbine Engines')
    intro = sec4(f'<div class="main"><p class="statement-sm wide">{esc(n["i1"])}</p><div class="cols2"><p>{esc(n["i2"])}</p></div></div>',
                 soft=True, label='Certified. Safe. Logo Branded.', h2='FOD prevention products for turbine engines', sid='s-intro')
    ben = sec4(f'<div class="main"><p class="statement-sm">The benefits of using TheCanKey products include significant improvements to safety, efficiency, compliance, and the long-term performance of your engines and gearboxes.</p></div>'
               f'<div class="full">{benefit_tiles(n["ben"], "four")}</div>', label='Why TheCanKey', h2='Benefits of using our FOD prevention products', sid='s-ben')
    band = (f'<section class="band"><div class="wrap"><div class="band-in"><h2>Ready to make every oil service FOD free?</h2>'
            f'<div class="actions">{btn4("Shop all products", "/products/")}{btn4("Get in touch", "/contact-us/", "light", False)}</div></div></div></section>')
    prods = sec4(f'<div class="full">{cat_cards()}</div>', soft=True, label='Products', h2='Our FOD prevention products', sid='s-prod')
    say = sec4(f'<div class="full">{quote_list(n["quotes"])}</div>', label='What our clients say', h2='Trusted by aviation professionals around the world', sid='s-say')
    faq = sec4(f'<div class="main"><p class="statement-sm">Everything you need to know about FOD prevention in aviation, turbine oil handling, and why the right tools make the difference.</p>{accordion(n["faq"], "hf")}<a class="more" href="{link("/faq/")}"><span>See all questions</span>{ICON["arrow"]}</a></div>',
               soft=True, label='Common questions', h2='FOD prevention: frequently asked questions', sid='s-faq')
    return home_shell(p, hero + logo_strip() + intro + ben + band + prods + say + faq, n)

def home_b(p):
    """Option B, shop first: products straight under a short light top, proof next to them, then the reasons."""
    n = newhome_parts()
    top = (f'<header class="top4 home-top"><div class="wrap g12"><p class="label">Stay FOD Free.</p><div class="main">'
           f'<h1 data-edit="title">FOD prevention products for turbine engines</h1><p class="lead">Foreign Object Damage Prevention Products. Certified. Trusted by 520+ clients in 60+ countries.</p></div>'
           f'<div class="full">{cat_cards("h2")}</div></div></header>')
    proof = sec4('<div class="full"><ul class="tiles" aria-label="Proof">'
                 '<li class="t-red"><span>Saybolt certified</span><b>FOD-free</b></li>'
                 '<li><span>NATO Stock Number</span><b class="sm">7240-22-619-5935</b></li>'
                 '<li class="t-dark"><span>Clients in 60+ countries</span><b>520+</b></li>'
                 '<li><span>Products sold</span><b>275,000+</b></li></ul>'
                 f'<a class="more" href="{link("/material-quality/")}"><span>See the test results</span>{ICON["arrow"]}</a></div>',
                 soft=True, label='Certified. Safe. Logo Branded.', h2='Tested, and trusted', sid='s-proof')
    intro = sec4(f'<div class="main"><p class="statement-sm wide">{esc(n["i1"])}</p><div class="cols2"><p>{esc(n["i2"])}</p></div></div>',
                 label='Why TheCanKey', h2='Benefits of using our FOD prevention products', sid='s-why')
    ben = sec4(f'<div class="full">{benefit_tiles(n["ben"], "four")}</div>', soft=True)
    say = sec4(f'<div class="full">{quote_list(n["quotes"][:3])}</div>', label='What our clients say', h2='Trusted by aviation professionals around the world', sid='s-say')
    faq = sec4(f'<div class="main">{accordion(n["faq"], "hf")}<a class="more" href="{link("/faq/")}"><span>See all questions</span>{ICON["arrow"]}</a></div>', soft=True, label='Common questions', h2='FOD prevention: frequently asked questions', sid='s-faq')
    return home_shell(p, top + logo_strip() + proof + intro + ben + say + faq, n, dark=False)

def home_c(p):
    """Option C, the evidence: the hidden risk, what the lab and a fleet measured, then the products."""
    n = newhome_parts()
    hero = home_hero('/wp-content/uploads/2026/07/screwdriver-tip-debris.webp', 'Magnet tip lifting metal debris from an opened turbine oil can', 'Stay FOD Free.',
                     'Foreign Object Damage Prevention Products. Certified. Trusted by 520+ clients in 60+ countries.',
                     [('FOD-free', 'Saybolt certified'), ('15 µm', 'The size from which a standard turbine oil filter reliably captures particles')],
                     'FOD Prevention Products for Turbine Engines', second=('Read the FOD guide', '/fod-guide/'))
    risk = sec4(f'<div class="main"><p class="statement-sm wide">{esc(n["i1"])}</p></div>'
                f'<div class="shots full"><figure class="shot">{img_tag("/wp-content/uploads/2026/07/screwdriver-test-result-768x737.webp", "Torben Biehl Jensen punching a hole in a turbine oil can lid with a screwdriver.", 768, 737, sizes="(min-width: 700px) 40vw, 100vw")}<figcaption>Punching a hole in a can lid with a screwdriver</figcaption></figure>'
                f'<figure class="shot">{img_tag("/wp-content/uploads/2026/07/bearing-gear-damage.webp", "Turbine gear train with magnified detail of surface damage", sizes="(min-width: 700px) 58vw, 100vw")}<figcaption>Turbine gear train with magnified detail of surface damage</figcaption></figure></div>',
                soft=True, label='The devil is in the details', h2='The debris you cannot see', sid='s-risk')
    case = sec4('<div class="main"><p class="statement-sm">Avincis Aviation Norway AS operates air ambulance services with ten Textron Aviation Beechcraft King Air 250 aircraft, in service since July 2019.</p></div>'
                '<div class="full"><ul class="tiles" aria-label="Avincis Aviation Norway results"><li class="t-dark"><span>King Air 250 aircraft</span><b>10</b></li>'
                '<li><span>Engine hours</span><b>105,000</b></li><li class="t-red"><span>TBO hours extended</span><b class="sm">3,600→5,600</b></li><li><span>Invested in openers, estimated saving</span><b class="sm">$1,800 → $7M</b></li></ul>'
                f'<a class="more" href="{link("/fod-guide/")}#s21"><span>Read the case in the FOD Prevention Guide</span>{ICON["arrow"]}</a></div>',
                label='Evidence', h2='$1,800 in openers, $7 million saved', sid='s-case')
    lab = sec4(f'<div class="main"><p class="statement-sm">{esc(n["i2"])}</p>' + f'<a class="more" href="{link("/material-quality/")}"><span>See the test results</span>{ICON["arrow"]}</a></div>',
               soft=True, label='Lab results', h2='Tested by Saybolt Laboratories', sid='s-lab')
    prods = sec4(f'<div class="full">{cat_cards()}</div>', label='Products', h2='Our FOD prevention products', sid='s-prod')
    say = sec4(f'<div class="full">{quote_list(n["quotes"][:3])}</div>', soft=True, label='What our clients say', h2='Trusted by aviation professionals around the world', sid='s-say')
    faq = sec4(f'<div class="main">{accordion(n["faq"], "hf")}<a class="more" href="{link("/faq/")}"><span>See all questions</span>{ICON["arrow"]}</a></div>', label='Common questions', h2='FOD prevention: frequently asked questions', sid='s-faq')
    return home_shell(p, hero + logo_strip() + risk + case + lab + prods + say + faq, n)

def home_d(p):
    """Option D, results first: the outcome and the lab numbers on the first screen, prices and product types next,
    then a fair comparison, a fleet result, the logo route that drives most revenue, and what happens after an order."""
    n = newhome_parts()
    faq = {q: a for q, a in n['faq']}
    one = PAGES['/product/thecankey-printed-1-color/']; im = first_image(one)
    opener_lo = low_price([q['path'] for q in prods_in('/product-category/thecankey/')])
    cap_lo = low_price([q['path'] for q in prods_in('/product-category/dust-cap/')])
    hero = (f'<header class="dhero" aria-labelledby="h1"><div class="wrap g12">'
            f'<div class="dh-text"><p class="label">FOD prevention products for turbine engines</p>'
            f'<h1 id="h1" data-edit="title">Make every oil service FOD free</h1>'
            f'<p class="lead" data-edit="lead">Saybolt certified FOD-free. Trusted by 520+ clients in 60+ countries.</p>'
            f'<div class="actions">{btn4("Shop all products", "/products/")}'
            f'<a class="btn btn-line" href="{link(CATALOGUE)}">Download the 2026 catalog</a></div></div>'
            f'<figure class="dh-img">{img_tag(im["src"], im["alt"], im["size"][0], im["size"][1], sizes="(min-width: 1024px) 560px, 100vw", eager=True)}'
            f'<figcaption><a href="{link(one["path"])}">{esc(pname(one))}</a><span>From {money0(low_price([one["path"]]))} each</span></figcaption></figure></div></header>')
    strip = ('<section class="astrip" aria-label="At a glance"><div class="wrap"><ul>'
             '<li><a href="#s-compare"><span class="label">What it does</span><b>Opens turbine oil cans without shedding metal debris</b></a></li>'
             f'<li><a href="#s-prod"><span class="label">What it costs</span><b>TheCanKey from {money0(opener_lo)}, DustCap from {money0(cap_lo)}</b></a></li>'
             '<li><a href="#s-logo"><span class="label">Your logo</span><b>Printed in up to three colors, e-proof before printing</b></a></li>'
             '<li><a href="#s-faq"><span class="label">Delivery</span><b>Worldwide with DHL and FedEx</b></a></li></ul></div></section>')
    prods = sec4(f'<div class="full">{cat_cards()}</div>', soft=True, label='Products', h2='Shop FOD prevention products', sid='s-prod')
    q_open = 'What is TheCanKey and how is it different from a standard can opener?'
    q_how = 'How does FOD enter a turbine engine during oil servicing?'
    cmp_rows = [('Material', 'Metal', 'Reinforced composite polymer'),
                ('What goes into the oil', 'Small metal fragments, often invisible, that pass through standard oil filters',
                 'Saybolt certified FOD-free, new and after 150 openings')]
    rows = ''.join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{c}</td></tr>' for a, b, c in cmp_rows)
    first = BeautifulSoup(faq[q_how], 'html.parser').get_text().split('. ')[0].rstrip('.') + '.'
    compare = sec4(f'<div class="main"><p class="statement-sm">{esc(first)}</p>'
                   f'<div class="table-wrap"><table class="cmp"><caption class="sr">Screwdriver or multi-tool compared with TheCanKey</caption>'
                   f'<thead><tr><td></td><th scope="col">Screwdriver or multi-tool</th><th scope="col">TheCanKey</th></tr></thead><tbody>{rows}</tbody></table></div>'
                   f'<a class="more" href="{link("/material-quality/")}"><span>See the Saybolt test results</span>{ICON["arrow"]}</a></div>'
                   f'<div class="shots full"><figure class="shot">{img_tag("/wp-content/uploads/2026/07/screwdriver-test-result-768x737.webp", "Torben Biehl Jensen punching a hole in a turbine oil can lid with a screwdriver.", 768, 737, sizes="(min-width: 700px) 40vw, 100vw")}<figcaption>Punching a hole in a can lid with a screwdriver</figcaption></figure>'
                   f'<figure class="shot">{img_tag("/wp-content/uploads/2026/07/bearing-gear-damage.webp", "Turbine gear train with magnified detail of surface damage", sizes="(min-width: 700px) 58vw, 100vw")}<figcaption>Turbine gear train with magnified detail of surface damage</figcaption></figure></div>',
                   label='Why it matters', h2='Screwdriver or TheCanKey', sid='s-compare')
    case = sec4('<div class="main"><p class="statement-sm">Avincis Aviation Norway AS operates air ambulance services with ten Textron Aviation Beechcraft King Air 250 aircraft, in service since July 2019.</p></div>'
                '<div class="full"><ul class="tiles" aria-label="Avincis Aviation Norway results"><li class="t-dark"><span>King Air 250 aircraft</span><b>10</b></li>'
                '<li><span>Engine hours</span><b>105,000</b></li><li><span>TBO hours extended</span><b class="sm">3,600→5,600</b></li><li class="t-red"><span>Invested in openers, estimated saving</span><b class="sm">$1,800 → $7M</b></li></ul>'
                f'<a class="more" href="{link("/fod-guide/")}#s21"><span>Read the case in the FOD Prevention Guide</span>{ICON["arrow"]}</a></div>',
                soft=True, label='A fleet result', h2='$1,800 in openers, $7 million saved', sid='s-case')
    logo = sec4('<div class="main"><p class="statement-sm">Most promotional gifts end up in a drawer. TheCanKey does not. It lives on a key ring or in a flight bag, used every time a can of turbine oil is opened, keeping your brand in your customer’s hand and showing your commitment to aviation safety.</p>'
                '<ol class="steps4"><li>Select the number of can openers and the color you need.</li><li>Upload your logo as a PDF or similar graphics file, or email it to tj@thecankey.com.</li><li>Approve the e-proof we send you, then printing begins.</li></ol>'
                '<ul class="tiles three" aria-label="Logo print in numbers"><li><span>Minimum, printed TheCanKey</span><b>100</b></li><li><span>Minimum, printed DustCap</span><b>150</b></li><li><span>E-proof</span><b class="sm">1 to 2 days</b></li></ul>'
                f'<div class="actions">{btn4("Shop printed openers", "/product-category/thecankey/", "line", False)}<a class="more" href="{link("/contact-us/")}"><span>Ask Torben for a quote</span>{ICON["arrow"]}</a></div></div>',
                label='Logo branded', h2='A gift that gets used, not filed away', sid='s-logo')
    pick = [x for x in n['quotes'] if x[1] in ('Paul Murray', 'Stephen Gosling', 'Gary Hueser')]
    say = sec4(f'<div class="full">{quote_list(pick)}</div>', soft=True, label='What our clients say', h2='Trusted by aviation professionals around the world', sid='s-say')
    fq = [(q, a) for q, a in n['faq'] if q not in (q_open, q_how)][:5]
    fq += [(q, a) for g in faq_groups(PAGES['/faq/']['html']) for q, a in g[1] if q in ('What is the standard delivery time?', 'Where and how do you ship?')]
    faqs = sec4(f'<div class="main">{accordion(fq, "hf")}<a class="more" href="{link("/faq/")}"><span>See all questions</span>{ICON["arrow"]}</a></div>', label='Common questions', h2='Before you order', sid='s-faq')
    return home_shell(p, hero + strip + logo_strip() + prods + compare + case + logo + say + faqs + catalogue_end(), {**n, 'faq': fq}, dark=False)


def home_shell(p, main, n, dark=True):
    faq = {'@type': 'FAQPage', '@id': SITE + '/#faq', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': BeautifulSoup(a, 'html.parser').get_text(' ', strip=True)}} for q, a in n['faq']]}
    og = og_for({'src': '/wp-content/uploads/2026/07/oil-service-ramp.webp', 'alt': 'Engineer carrying out turbine oil servicing on an aircraft'})
    return shell(p, main, home_ld(p) + [faq], dark=dark, crumbs=[], image=og)
