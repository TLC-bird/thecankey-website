# Articles, the author page and site search (v4 design). Exec'd by build.py after pages4.py.

ART_CATS = {26: 'Dust Cap', 56: 'FOD Bag', 34: 'FOD blog', 31: 'FOD-free oil servicing tools', 27: 'FOD management', 19: 'FunnelCap', 30: 'TheCanKey'}
AUTHOR_PATH = '/author/torben-biehl-jensen/'
# the weaker copy of each merged pair: not built, 301 to the kept article
MERGE_PENDING = {'/nato-stock-number-fod-free-turbine-oil-can-opener-2/', '/get-your-own-customized-turbine-oil-can-openers/',
                 '/why-fod-shortens-turbine-engine-bearing-life-2/'}
# Merges (Search Console and GA4, Aug 2025 to Nov 2026): the stronger address stays, the other 301s to it (content/redirects.json)
_nato, _nato2 = '/nato-stock-number-fod-free-turbine-oil-can-opener/', '/nato-stock-number-fod-free-turbine-oil-can-opener-2/'
_last = re.findall(r'<p>Use TheCanKey turbine oil can opener to ensure NOT.*?</p>', PAGES[_nato2]['html'], flags=re.S)
if _last and 'ensure NOT' not in PAGES[_nato]['html']: PAGES[_nato]['html'] += '\n' + _last[0]
_bl, _bl2 = '/why-fod-shortens-turbine-engine-bearing-life/', '/why-fod-shortens-turbine-engine-bearing-life-2/'
PAGES[_bl]['html'] = PAGES[_bl2]['html']          # Torben's fuller 2025 version, at the address that ranks
PAGES[_bl]['modified'] = PAGES[_bl2]['date']
LINK_MAP.update({_nato2: _nato, _bl2: _bl, '/get-your-own-customized-turbine-oil-can-openers/': '/get-your-own-customized-turbine-oil-can-openers-2/'})
ARTICLES = sorted((q['path'] for q in PAGES.values() if q.get('type') == 'post' and q['path'] not in MERGE_PENDING),
                  key=lambda a: PAGES[a]['date'], reverse=True)
# SEO titles (50 to 60 characters) and descriptions (145 to 160) where the WordPress ones fell outside the range
exec(open(ROOT / 'content' / 'article_titles.py', encoding='utf-8').read())
exec(open(ROOT / 'content' / 'article_descs.py', encoding='utf-8').read())
def _auto_title(h):
    for t in (h + ' | TheCanKey', h, h + ' | TheCanKey FOD Blog'):
        if 50 <= len(t) <= 60: return t
for _a in ARTICLES:
    _q = PAGES[_a]
    _q['meta_title'] = T.get(_a) or _auto_title(_q['h1'].strip()) or _q.get('meta_title')
    if _a in D: _q['meta_description'] = D[_a]
    elif not _q.get('meta_description'): _q['meta_description'] = _q.get('old_meta_description')
# new articles written for the new site (not on WordPress yet); 'draft': True keeps them noindex, out of the sitemap, search and listings
for _f in sorted((ROOT / 'content' / 'articles').glob('*.json')):
    _a = json.load(open(_f, encoding='utf-8'))
    PAGES[_a['path']] = _a
    ARTICLES.append(_a['path'])
DRAFTS = {a for a in ARTICLES if PAGES[a].get('draft')}
LIVE_ARTICLES = [a for a in ARTICLES if a not in DRAFTS]

def slugify(t): return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60]

def art_desc(p): return p.get('meta_description') or p.get('old_meta_description') or ''

def art_dates(p):
    pub = p['date']; mod = max(p['date'], p.get('modified') or p['date'])
    return pub, mod

def art_crumbs(p):
    return [{'name': 'Home', 'url': '/'}, {'name': 'Articles', 'url': '/articles/'}, {'name': p['h1'], 'url': p['path']}]

def wp_clean(raw):
    """Older WordPress posts: plain headings (no bold or italic wrapped round the whole heading), no rules,
    a question set as a heading inside a quote becomes the quote's text."""
    soup = BeautifulSoup(raw, 'html.parser')
    for h in soup.find_all(['h2', 'h3', 'h4']):
        for t in h.find_all(['strong', 'b', 'em', 'i', 'span']): t.unwrap()
    for hr in soup.find_all('hr'): hr.decompose()
    for bq in soup.find_all('blockquote'):
        for h in bq.find_all(['h2', 'h3']): h.name = 'p'
    for h in soup.find_all(['h4', 'h5', 'h6']): h.name = 'h3'
    for x in soup.find_all('p'):
        if not x.get_text(strip=True) and not x.find('img'): x.decompose()
    return str(soup)

def art_parts(p):
    """Torben's article markup, unchanged in wording: 'In short' box, responsive figures, table wrapper,
    heading ids for the contents list, the FAQ as an accordion, the closing link as a button."""
    wp = '<article' not in p['html']
    soup = BeautifulSoup(body_html(wp_clean(p['html'])) if wp else p['html'], 'html.parser')
    art = soup.find('article') or soup
    # In short
    first = art.find('p')
    if first and first.get_text(strip=True).lower() == 'in short':
        ul = first.find_next_sibling()
        if ul is not None and ul.name == 'ul':
            box = BeautifulSoup(f'<aside class="inshort" aria-label="In short"><p class="label">In short</p>{ul}</aside>', 'html.parser')
            ul.decompose(); first.replace_with(box)
    # figures
    # every image not already made responsive (WordPress figures and linked images pass through body_html untouched)
    for im in [i for i in art.find_all('img') if not i.get('srcset') and not i.find_parent('picture') and i.get('src', '').startswith('/wp-content/')]:
        w, h = int(im.get('width') or 0) or None, int(im.get('height') or 0) or None
        narrow = bool(w and h and h >= w * 0.9)   # square and portrait photos at reading width, not full column
        if narrow and im.find_parent('figure'): im.find_parent('figure')['class'] = 'narrow'
        new = BeautifulSoup(img_tag(im['src'], im.get('alt', ''), w, h, sizes='(min-width: 700px) 520px, 100vw' if narrow else '(min-width: 1024px) 720px, 100vw'), 'html.parser')
        im.replace_with(new)
    for k, t in enumerate(art.find_all('table'), 1):
        t['class'] = 'cmp'
        cols = ', '.join(th.get_text(strip=True) for th in t.find_all('th')[:3])
        t.wrap(soup.new_tag('div', attrs={'class': 'table-wrap', 'tabindex': '0', 'role': 'region', 'aria-label': f'Table {k}: {cols}'}))
    # FAQ out of the body, into an accordion with its own schema
    faq = []
    fh = next((h for h in art.find_all('h2') if 'frequently asked' in h.get_text().lower()), None)
    if fh:
        for d in fh.find_all_next('details'):
            q = d.find('summary').get_text(strip=True); d.find('summary').decompose()
            faq.append((q, d.decode_contents().strip())); d.decompose()
        fh.decompose()
    # the closing download link becomes a button
    for a in art.find_all('a', recursive=False):
        a['class'] = 'btn btn-primary'
        a.wrap(soup.new_tag('p', attrs={'class': 'art-btn'}))
    toc = []
    for h in art.find_all('h2'):
        h['id'] = slugify(h.get_text()); toc.append((h['id'], h.get_text(strip=True)))
    if faq: toc.append(('faq', 'Frequently asked questions'))
    return tidy(art.decode_contents()), faq, toc

def related_cards(p, n=3):
    items = ''
    for x in related_for(p, n):
        im = img_tag(x['featured_media'], x.get('featured_alt') or '', sizes='(min-width: 900px) 30vw, 100vw') if x.get('featured_media') else ''
        items += (f'<li class="rcard"><div class="rc-img">{im}</div><div class="rc-body"><h3><a href="{link(x["path"])}">{esc(x["h1"])}</a></h3>'
                  f'<p class="rc-meta"><time datetime="{x["date"][:10]}">{fmt_date(x["date"])}</time> · {read_min(x.get("words"))} min read</p></div></li>')
    return f'<ul class="rcards">{items}</ul>'

def author_box():
    return (f'<div class="author4"><p class="label">Written by</p><p class="a-name"><a href="{link(AUTHOR_PATH)}">{esc(PERSON["name"])}</a></p>'
            f'<p>{esc(PERSON["description"])}</p></div>')

def article_v4(p):
    url = canonical(p['path']); crumbs = art_crumbs(p)
    body, faq, toc = art_parts(p)
    pub, mod = art_dates(p)
    _t = art_topics(p)
    cat = TOPIC_NAME.get(_t[0], 'Articles') if _t else 'Articles'
    meta = (f'<p class="a-meta"><span>{ICON["user"]}<a href="{link(AUTHOR_PATH)}">{esc(PERSON["name"])}</a></span>'
            f'<span>{ICON["cal"]}<time datetime="{pub[:10]}">{fmt_date(pub)}</time></span>'
            f'<span>{ICON["clock"]}{read_min(p.get("words"))} min read</span></p>')
    # one left edge: crumbs, topic, headline, standfirst and byline sit in the reading column, above a full-width photo
    top = (f'<header class="atop"><div class="wrap"><div class="a-col">{crumbs_v4(crumbs[:-1] + [{"name": "Article", "url": p["path"]}])}'
           f'<p class="a-topic"><a href="{link("/articles/")}{('?topic=' + _t[0]) if _t else ''}">{esc(cat)}</a></p><h1 data-edit="title">{esc(p["h1"])}</h1>'
           + (f'<p class="lead" data-edit="lead">{esc(p["standfirst"])}</p>' if p.get('standfirst') else '') + f'{meta}</div></div></header>')
    fm, fs = p.get('featured_media'), p.get('featured_size') or [None, None]
    hero = (f'<figure class="a-hero wrap" data-edit="hero-image">{img_tag(fm, p.get("featured_alt") or "", fs[0], fs[1], sizes="(min-width: 1280px) 1200px, 100vw", eager=True)}</figure>') if fm else ''
    lo = low_price([q['path'] for q in prods_in('/product-category/thecankey/')])
    toc_html = ''.join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc)
    aside = (f'<aside class="a-side" aria-label="On this page"><div class="a-stick">'
             f'<nav class="a-toc" aria-labelledby="toc-h"><p class="label" id="toc-h">On this page</p><ol>{toc_html}</ol></nav>'
             f'<div class="a-prod">{img_tag("/wp-content/uploads/2026/12/cat-thecankey.webp", "TheCanKey turbine oil can opener", sizes="240px")}'
             f'<p><b>TheCanKey</b> opens the can without adding metal.</p><p class="a-price">From {money0(lo)} each</p>'
             f'{btn4("Shop TheCanKey", "/product-category/thecankey/", "line", False)}</div>'
             + (f'<p class="a-guide"><a href="{link("/fod-guide/")}">FOD Prevention Guide</a> A free 37-page guide to preventing FOD in turbine oil servicing.</p>' if _t and 'fod' in _t[0] else '')
             + '</div></aside>')
    faq_html = (f'<section class="a-faq" aria-labelledby="faq"><h2 id="faq">Frequently asked questions</h2>{accordion(faq, "af", more=False)}</section>') if faq else ''
    main = (f'{top}{hero}<div class="wrap g12 a-grid"><article class="prose4" data-edit="body">{body}{faq_html}'
            f'<div class="a-end">{share(url, p["h1"])}{author_box()}</div></article>{aside}</div>'
            + sec4(f'<div class="full">{related_cards(p)}</div>', soft=True, label='Keep reading', h2='More from the FOD blog', sid='s-more'))
    og = {'url': SITE + fm, 'w': fs[0], 'h': fs[1], 'alt': p.get('featured_alt') or ''} if fm else None
    if fm:
        o = og_for({'src': fm, 'alt': p.get('featured_alt') or ''})
        og = o or og
    post = {'@type': 'BlogPosting', '@id': url + '#article', 'headline': p['h1'], 'description': art_desc(p), 'datePublished': pub, 'dateModified': mod,
            'author': {'@id': PERSON['@id']}, 'publisher': {'@id': ORG['@id']}, 'mainEntityOfPage': {'@id': url + '#webpage'}, 'inLanguage': 'en-US',
            'wordCount': p.get('words'), 'articleSection': cat}
    if fm: post['image'] = SITE + fm
    else:                                                    # no featured photo: the first photo in the article
        _im = re.search(r'<img[^>]+src="(?:https://www\.thecankey\.com)?(/wp-content/[^"]+)"', p['html'])
        if _im: post['image'] = SITE + _im.group(1)
    ld = [webpage_ld(p, name=p['h1']), post, dict(PERSON)]
    ld[0]['description'] = art_desc(p)
    if faq:
        ld.append({'@type': 'FAQPage', '@id': url + '#faq', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': BeautifulSoup(a, 'html.parser').get_text(' ', strip=True)}} for q, a in faq]})
    out = shell(p, main, ld, image=og, og_type='article', desc=art_desc(p), crumbs=crumbs)
    if p.get('draft'):   # awaiting Torben's sign-off: never indexed
        out = out.replace('<head>', '<head>\n<meta name="robots" content="noindex, follow">', 1)
    return out

def author_page(p):
    crumbs = [{'name': 'Home', 'url': '/'}, {'name': 'About us', 'url': '/about-us/'}, {'name': PERSON['name'], 'url': AUTHOR_PATH}]
    li = ''.join(f'<li><a href="{link(a)}">{esc(PAGES[a]["h1"])}</a><span><time datetime="{PAGES[a]["date"][:10]}">{fmt_date(PAGES[a]["date"])}</time></span></li>' for a in LIVE_ARTICLES)
    main = (top4(crumbs, PERSON['name'], esc(PERSON['jobTitle']))
            + sec4(f'<div class="main"><p class="statement-sm">{esc(PERSON["description"])}</p>'
                   '<ul class="tiles three" aria-label="Experience"><li><span>Aviation maintenance</span><b>33 years</b></li>'
                   '<li><span>EASA Part-66</span><b class="sm">B1/B2/C</b></li><li><span>FAA</span><b class="sm">A&amp;P-I</b></li></ul>'
                   f'<p class="a-links"><a href="https://www.linkedin.com/in/torben-biehl-jensen/" rel="noopener" target="_blank">Torben on LinkedIn</a>'
                   f'<a href="{link("/about-us/")}">The TheCanKey story</a></p></div>', label='About Torben', h2='Aircraft maintenance engineer and founder', sid='s-bio')
            + sec4(f'<div class="main"><ul class="alist">{li}</ul><a class="more" href="{link("/knowledge-hub/")}"><span>Knowledge hub</span>{ICON["arrow"]}</a></div>',
                   soft=True, label='Articles', h2=f'Articles by {esc(PERSON["name"])}', sid='s-arts'))
    person = dict(PERSON); person['sameAs'] = ['https://www.linkedin.com/in/torben-biehl-jensen/']
    ld = [{'@type': 'ProfilePage', '@id': canonical(AUTHOR_PATH) + '#webpage', 'url': canonical(AUTHOR_PATH), 'name': PERSON['name'],
           'mainEntity': {'@id': PERSON['@id']}, 'isPartOf': {'@id': SITE + '/#website'}, 'inLanguage': 'en-US'}, person]
    return shell(p, main, ld, crumbs=crumbs, og_type='profile')

# ---------------------------------------------------------------- search
SEARCH_PATH = '/search/'

def search_entries():
    """Everything on the built site a visitor might look for, from the same data the pages use."""
    out = []
    def add(kind, title, url, desc='', extra='', price=''):
        out.append({'k': kind, 't': title, 'u': link(url), 'd': desc, 'x': re.sub(r'\s+', ' ', extra).strip()[:600], 'p': price})
    alias = {'thecankey': 'oil can opener turbine oil can opener key opener', 'dust': 'dustcap dust cap lid cover can cap',
             'funnel': 'funnelcap funnel cap pour spout', 'hose': 'flex hose funnelcap', 'nozzle': 'filler nozzle spout',
             'fod-bag': 'fod pouch bag belt pouch debris bag'}
    for path in sorted(PRODUCT_PATHS, key=lambda x: PROD_ORDER.index(x.strip('/').split('/')[-1])):
        q = PAGES[path]; slug = path.strip('/').split('/')[-1]
        al = ' '.join(v for k, v in alias.items() if k in slug)
        pr = PRICES.get(path, {})
        nsn = (q.get('schema_product') or {}).get('nsn')
        if 'printed' in slug and 'non-printed' not in slug: al += ' printed logo print custom branded company logo'
        extra = f'{al} {pr.get("sku", "")} {"NSN NATO stock number " + nsn if nsn else ""} {BeautifulSoup(q["html"], "html.parser").get_text(" ")[:500]}'
        add('Product', pname(q), path, q.get('meta_description') or '', extra, f'From {money0(low_price([path]))}')
    for url, name, src, alt in CAT_CARDS:
        if url.startswith('/product-category/') and url in PAGES:
            add('Category', name, url, PAGES[url].get('meta_description') or '', alias.get(name.lower().replace('cap', '').strip(), '') + ' ' + alt, cat_from(url))
    for a in LIVE_ARTICLES:
        q = PAGES[a]
        add('Article', q['h1'], a, art_desc(q), BeautifulSoup(q['html'], 'html.parser').get_text(' ')[:1500])
    # FAQ page questions, with their accordion anchors
    for k, (g, items) in enumerate(faq_groups(PAGES['/faq/']['html'])):
        for n, (qq, aa) in enumerate(items):
            add('Question', qq, f'/faq/#q{k}-{n + 1}', BeautifulSoup(aa, 'html.parser').get_text(' ', strip=True)[:220])
    # FOD Prevention Guide sections
    g = BeautifulSoup(open(ROOT / 'content' / 'fod_guide.html', encoding='utf-8').read(), 'html.parser')
    for h in g.find_all(['h2']):
        sec = h.find_parent(id=True) or h
        hid = h.get('id') or sec.get('id')
        if hid and h.get_text(strip=True):
            add('Guide', h.get_text(' ', strip=True), f'/fod-guide/#{hid}', 'FOD Prevention Guide')
    add('Page', 'Quality Manual QM-001', '/material-quality/#s-qm', 'How TheCanKey ApS controls quality: incoming inspection, storage, outgoing inspection and customer feedback.', 'quality manual quality control inspection QM-001 PDF')
    for path in ['/products/', '/delivery-and-returns/', '/about-us/', '/material-quality/', '/fod-guide/', '/faq/', '/global-footprint/', '/retailer/', '/local-dealer/', '/why-choose-thecankey/',
                 '/knowledge-hub/', '/contact-us/', AUTHOR_PATH, '/terms-and-conditions/', '/privacy-policy/', '/cookie-policy/']:
        q = PAGES.get(path)
        if q: add('Page', sc(q['h1']) if path != AUTHOR_PATH else PERSON['name'], path, q.get('meta_description') or '')
    seen, uniq = set(), []
    for e in out:
        if e['u'] in seen: continue
        seen.add(e['u']); uniq.append(e)
    return uniq

KIND_ORDER = ['Product', 'Category', 'Article', 'Guide', 'Question', 'Page']
KIND_LABEL = {'Product': 'Products', 'Category': 'Product ranges', 'Article': 'Articles', 'Guide': 'FOD Prevention Guide', 'Question': 'Questions', 'Page': 'Pages'}

def search_page(p):
    ents = search_entries()
    groups = ''
    for k in KIND_ORDER:
        items = [e for e in ents if e['k'] == k]
        if not items: continue
        li = ''.join(f'<li><a href="{esc(e["u"])}"><b>{esc(e["t"])}</b>{f"<span class=sr-price>{esc(e["p"])}</span>" if e["p"] else ""}</a>'
                     f'{f"<p>{esc(e["d"][:160])}</p>" if e["d"] and k != "Guide" else ""}</li>' for e in items)
        groups += f'<section class="sr-group" data-kind="{k}"><h2>{KIND_LABEL[k]}</h2><ul>{li}</ul></section>'
    form = (f'<form class="sform" role="search" action="{link(SEARCH_PATH)}" method="get"><label class="sr" for="sq">Search products, articles and answers</label>'
            f'<input id="sq" name="q" type="search" placeholder="Search products, articles and answers" autocomplete="off" enterkeyhint="search">'
            f'<button class="btn btn-primary" type="submit">Search</button></form>')
    main = (top4([{'name': 'Home', 'url': '/'}, {'name': 'Search', 'url': SEARCH_PATH}], 'Search', 'Products, articles, the FOD Prevention Guide and answers to common questions.', extra=form)
            + f'<section class="sec"><div class="wrap g12"><div class="main"><p class="sr-status" aria-live="polite"></p><div class="sr-all">{groups}</div></div></div></section>')
    out = shell(p, main, [], crumbs=[{'name': 'Home', 'url': '/'}, {'name': 'Search', 'url': SEARCH_PATH}],
                title='Search Products, Articles and FOD Answers | TheCanKey', desc='Search TheCanKey oil can openers, DustCaps, FunnelCaps and FOD Bags, plus articles, the FOD Prevention Guide and answers to the most common questions.')
    out = out.replace('<meta name="robots" content="noindex">\n', '')
    return out.replace('<head>', '<head>\n<meta name="robots" content="noindex, follow">', 1)

def write_search_index():
    (OUT / 'search-index.json').write_text(json.dumps(search_entries(), ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

SEARCH_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>'

QM_PDF = 'assets/docs/TheCanKey-Quality-Manual-QM-001-Rev-1.0.pdf'

def material_quality_page(p):
    """Material quality plus the quality manual Torben asked to publish (QM-001, his wording for the summary)."""
    out = page_v4(p)
    dl = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
          '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>')
    size = round((ROOT / QM_PDF).stat().st_size / 1024)
    sec = ('<section class="sec" aria-labelledby="s-qm"><div class="wrap"><div class="g12"><p class="label">Quality manual</p>'
           '<div class="main"><h2 id="s-qm">How we control quality</h2>'
           '<p>TheCanKey ApS has no in-house production. Quality control is performed through incoming inspections, proper storage, outgoing inspections and the handling of customer feedback.</p>'
           '<ul class="steps-plain"><li>Products meet the approved design and specifications.</li><li>Products intended for oil handling are clean and free from visible foreign material.</li>'
           '<li>Customer-specific printing corresponds to the approved artwork.</li><li>Defective products are prevented from being delivered to customers.</li></ul>'
           f'<ul class="docs4"><li><a href="{asset(QM_PDF) if PREVIEW else "/" + QM_PDF}">{dl}<span>Quality Manual QM-001, Revision 1.0, 3 November 2026</span><small>PDF, {size} KB</small></a></li></ul></div></div></div></section>')
    i = out.find('<section class="end"')
    assert i > 0
    return out[:i] + sec + out[i:]

# ---------------------------------------------------------------- articles listing
exec(open(ROOT / 'content' / 'article_topics.py', encoding='utf-8').read())
TOPICS = [(None, slug, name) for slug, name in TOPIC_LIST]
TOPIC_NAME = dict(TOPIC_LIST)
_missing = [a for a in LIVE_ARTICLES if a != '/why-choose-thecankey/' and not (PAGES[a].get('topic') or ARTICLE_TOPIC.get(a))]
assert not _missing, f'articles without a topic (see content/ARTICLE_TOPICS.md): {_missing}'

def art_topics(q):
    t = q.get('topic') or ARTICLE_TOPIC.get(q['path'])
    return [t] if t else []

CARD_ONLY = {'/introducing-the-funnelcap-for-bottles/': ('/wp-content/uploads/2024/07/16.png', 'FunnelCap with flex hose and two bottle adapters')}

def article_card(q, eager=False):
    fm, fs = q.get('featured_media'), q.get('featured_size') or [None, None]
    if not fm and q['path'] in CARD_ONLY: fm, fs = CARD_ONLY[q['path']][0], [500, 500]   # article with a video and no photo: its card shows the product
    im = img_tag(fm, (q.get('featured_alt') or CARD_ONLY.get(q['path'], ('', ''))[1]), fs[0], fs[1], sizes='(min-width: 1100px) 360px, (min-width: 700px) 45vw, 100vw', eager=eager) if fm else ''
    im = re.sub(r', [^ ,"]+ 960w', '', im)   # cards are never wider than 360px, so 768w covers 2x screens
    tops = art_topics(q)
    label = TOPIC_NAME.get(tops[0], 'Articles') if tops else 'Articles'
    return (f'<li class="rcard acard" data-topics="{" ".join(tops)}">'
            f'<div class="rc-img">{im}</div><div class="rc-body"><p class="rc-label">{esc(label)}</p>'
            f'<h2 class="rc-h"><a href="{link(q["path"])}">{esc(q["h1"])}</a></h2>'
            f'<p class="rc-meta"><time datetime="{q["date"][:10]}">{fmt_date(q["date"])}</time> · {read_min(q.get("words"))} min read</p></div></li>')

def articles_page(p):
    items = [PAGES[a] for a in LIVE_ARTICLES]
    counts = {slug: sum(1 for q in items if slug in art_topics(q)) for _, slug, _ in TOPICS}
    chips = (f'<a class="chip" href="{link("/articles/")}" aria-current="true" data-topic="">All <span>{len(items)}</span></a>'
             + ''.join(f'<a class="chip" href="{link("/articles/")}?topic={slug}" aria-current="false" data-topic="{slug}">{esc(name)} <span>{counts[slug]}</span></a>'
                       for _, slug, name in TOPICS if counts[slug]))
    tools = (f'<div class="afilter"><div class="chips" role="group" aria-label="Filter by topic">{chips}</div>'
             f'<label class="sr" for="aq">Search articles</label><input id="aq" class="aq" type="search" placeholder="Search articles" autocomplete="off"></div>'
             '<p class="a-count" aria-live="polite"></p>')
    cards = ''.join(article_card(q, eager=(k < 3)) for k, q in enumerate(items))
    crumbs = [{'name': 'Home', 'url': '/'}, {'name': 'Articles', 'url': '/articles/'}]
    main = (top4(crumbs, 'FOD prevention articles', f'{len(items)} articles by {esc(PERSON["name"])} on FOD prevention, oil servicing and engine health, from 33 years in aviation maintenance.', extra=tools)
            + f'<section class="sec soft alist4"><div class="wrap"><ul class="rcards acards">{cards}</ul>'
              '<p class="a-none" hidden>No articles match. <a href="?">Show all articles</a></p></div></section>')
    ld = [{'@type': 'CollectionPage', '@id': canonical('/articles/') + '#webpage', 'url': canonical('/articles/'), 'name': 'FOD prevention articles',
           'isPartOf': {'@id': SITE + '/#website'}, 'inLanguage': 'en-US',
           'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(items),
                          'itemListElement': [{'@type': 'ListItem', 'position': k + 1, 'url': canonical(q['path']), 'name': q['h1']} for k, q in enumerate(items)]}}]
    desc = 'FOD prevention articles by aircraft engineer Torben Biehl Jensen: turbine oil servicing, contamination, chip detectors, oil analysis and engine health.'
    return shell(p, main, ld, crumbs=crumbs, title='FOD Prevention Articles for Aircraft Engineers | TheCanKey', desc=desc)

# ---------------------------------------------------------------- where to buy: the two pages point at each other
def _cross(out, label, h2, text, cta, url):
    sec = (f'<section class="sec soft" aria-labelledby="s-x"><div class="wrap"><div class="g12"><p class="label">{label}</p>'
           f'<div class="main"><h2 id="s-x">{h2}</h2><p>{text}</p><a class="more" href="{link(url)}"><span>{cta}</span>{ICON["arrow"]}</a></div></div></div></section>')
    i = out.find('<section class="end"')
    return out[:i] + sec + out[i:] if i > 0 else out.replace('</main>', sec + '</main>', 1)

def local_dealer_v5(p):
    return _cross(local_dealer_page(p), 'For businesses', 'Want to stock TheCanKey?',
                  'Aviation shops, distributors and MROs can sell TheCanKey products to their own customers.', 'Become a retailer', '/retailer/')

def _distributor_words(h):
    # Torben calls them distributors (emails and hub); the old page said retailers
    for a, b in (('Our collaborative retail network', 'Our distributor network'), ('retail network', 'distributor network'), ('why retailers should', 'why distributors should'),
                 ('any retailer’s offerings', 'any distributor’s offerings'), ('becoming a retail partner', 'becoming a distributor'), ('Retailers', 'Distributors'), ('retailers', 'distributors')):
        h = h.replace(a, b)
    return h

for _c in PAGES['/retailer/'].get('breadcrumbs') or []:
    if _c.get('name') == 'Retail': _c['name'] = 'Become a distributor'

def retailer_v5(p):
    return _cross(_distributor_words(retailer_page(p)), 'For engineers and operators', 'Looking to buy for your own team?',
                  'Order online with prices shown, or buy from one of our distributors.', 'Find a distributor', '/local-dealer/')

# ---------------------------------------------------------------- delivery and returns (facts from the FAQ and the terms, in their wording)
DELIVERY_PATH = '/delivery-and-returns/'
PAGES.setdefault(DELIVERY_PATH, {'path': DELIVERY_PATH, 'type': 'page', 'h1': 'Delivery and returns',
    'meta_title': 'Delivery, Shipping and Returns for TheCanKey Orders',
    'meta_description': 'Worldwide delivery with DHL and FedEx. Non-printed products normally ship the next day, printed products in 2 to 3 weeks. Shipping, duties, payment and returns.',
    'html': ''})

def delivery_page(p):
    crumbs = [{'name': 'Home', 'url': '/'}, {'name': 'Delivery and returns', 'url': DELIVERY_PATH}]
    tiles = ('<ul class="tiles three" aria-label="Delivery times"><li class="t-dark"><span>Non-printed products</span><b class="sm">Next day</b></li>'
             '<li><span>Printed products</span><b class="sm">2 to 3 weeks</b></li><li><span>E-proof for printed orders</span><b class="sm">1 to 2 days</b></li></ul>')
    rows = lambda items: ''.join(f'<tr><th scope="row">{a}</th><td>{b}</td></tr>' for a, b in items)
    main = (top4(crumbs, 'Delivery and returns', 'Worldwide delivery with DHL and FedEx. Non-printed products normally ship the next day after the order is placed; printed products normally take 2 to 3 weeks from order.')
        + sec4(f'<div class="full">{tiles}</div><div class="main"><p>Initial e-proof will be made within 1 to 2 days, following adjustments. Once the e-proof is approved, printing starts; changes are not possible after approval.</p></div>',
               label='Delivery times', h2='When your order ships', sid='s-time')
        + sec4('<div class="main"><div class="table-wrap"><table class="cmp spec-t"><tbody>' + rows([
                ('Carriers', 'Worldwide delivery with DHL and FedEx services.'),
                ('Your own account', 'We can book shipments also with your company customer number.'),
                ('Tracking', 'You will receive confirmation and tracking number from us when products are on the way.'),
                ('Shipping cost', 'The buyer covers the shipment costs. We apply the flat rate shipment cost to the order, which you see in the order process.'),
                ('Duties and taxes', 'The pricing does not reflect potential local import duties and taxes. The buyer covers duties and taxes costs.')]) + '</tbody></table></div></div>',
               soft=True, label='Shipping', h2='How we ship', sid='s-ship')
        + sec4('<div class="main"><div class="table-wrap"><table class="cmp spec-t"><tbody>' + rows([
                ('Non-printed products', 'Minimum order 80 USD'),
                ('Logo-printed TheCanKey openers', 'Minimum 100 each'),
                ('Printed DustCaps', 'Minimum 150 each'),
                ('Payment', 'All major credit cards and bank transfers. Online orders go to payment automatically; otherwise the invoice is sent to you for payment before we produce and ship the order, unless you have agreed credit terms with us.'),
                ('Currency', 'All prices are listed in USD ($).')]) + '</tbody></table></div>'
               f'<a class="more" href="{link("/products/")}"><span>See all products and prices</span>{ICON["arrow"]}</a></div>',
               label='Ordering', h2='Minimum order and payment', sid='s-order')
        + sec4('<div class="main"><ul class="steps-plain"><li>You may return a purchase within 30 days of receipt for a refund or exchange.</li>'
               '<li>The product must be returned in its original condition and packaging.</li>'
               '<li>Shipping costs for returns are the customer’s responsibility unless the return is due to a defect or error on our part.</li>'
               '<li>Logo-branded items cannot be returned unless it is due to a defect or error on our part.</li></ul>'
               f'<p class="a-links"><a href="{link("/terms-and-conditions/")}">Terms and conditions</a><a href="mailto:tj@thecankey.com">Ask about a return: tj@thecankey.com</a></p></div>',
               soft=True, label='Returns', h2='Returns and refunds', sid='s-returns')
        + catalogue_end())
    url = canonical(DELIVERY_PATH)
    pol = {'@type': 'MerchantReturnPolicy', '@id': url + '#returns', 'applicableCountry': 'DK', 'returnPolicyCountry': 'DK',
           'returnPolicyCategory': 'https://schema.org/MerchantReturnFiniteReturnWindow', 'merchantReturnDays': 30,
           'returnMethod': 'https://schema.org/ReturnByMail', 'returnFees': 'https://schema.org/ReturnShippingFees'}
    return shell(p, main, [webpage_ld(p, name='Delivery and returns'), pol], crumbs=crumbs)

# ---------------------------------------------------------------- homepage option E: research-led hybrid
BENEFIT_PROOF = {
    'safety': ('/turbine-oil-neuro-toxicity-tcp-safety-of-maintenance-personnel/', 'Oil and personnel safety'),
    'prevents': ('/why-is-it-that-chip-light-warnings-are-ignored/', 'Chip light warnings'),
    'cost': ('/75-000-engine-hours-of-proven-fod-prevention-with-thecankey/', '75,000 engine hours'),
    'efficiency': ('/product-category/dust-cap/', 'DustCap'),
    'longevity': ('/why-fod-shortens-turbine-engine-bearing-life/', 'FOD and bearing life'),
    'improved': ('/management-plays-a-critical-role-in-fod-prevention/', 'Management’s role'),
    'compliance': ('/material-quality/', 'Saybolt test results'),
    'environmental': ('/seaplane-operators-avoid-oil-spilling-and-environmental-fines/', 'Seaplane operator case'),
    'brand': ('/product-category/thecankey/', 'Logo printed openers'),
}

def home_e(p):
    """E: what it is and the product range first (Baymard: show the catalogue's breadth; B2B buyers look for products first),
    proof next to the claim it supports, the two buying routes the sales data shows (direct and dealers), the real person behind it."""
    n = newhome_parts()
    faq = {q: a for q, a in n['faq']}
    one = PAGES['/product/thecankey-printed-1-color/']; im = first_image(one)
    # the approved brand line from the live site, shown big; the Saybolt figures as the proof right under it
    hero = home_hero('/wp-content/uploads/2026/07/oil-service-ramp.webp', 'Engineer carrying out turbine oil servicing on an aircraft',
                     '<span class="h1-k">FOD prevention products for turbine engines</span>Stay <span class="fod-box">FOD</span> Free.',
                     '<span class="hb"><span>Foreign Object Damage Prevention Products.</span> <span>Certified. Safe. Logo Branded.</span></span><span class="hs">Saybolt certified FOD-free.</span>',
                     [('33', 'Years of experience'), ('520+', 'Clients worldwide'), ('275K+', 'Products sold'), ('60+', 'Countries served')],
                     '', primary=('Shop all products', '/products/'), second=('Download the 2026 catalog', CATALOGUE))
    prods = sec4(f'<div class="full">{cat_cards()}</div>', soft=True, label='Products', h2='Shop FOD prevention products', sid='s-prod')
    # the approved introduction from the live homepage, word for word
    intro = sec4(f'<div class="main"><p class="statement-sm wide">{esc(n["i1"])}</p><div class="cols2"><p>{esc(n["i2"])}</p></div></div>',
                 label='Certified. Safe. Logo Branded.', h2='FOD prevention products for turbine engines', sid='s-intro')
    # Benefits from option A, each linked to the page that proves it (the same pages the old Why choose page linked to).
    proof = BENEFIT_PROOF
    def tile(t, d, src):
        k = next((k for k in proof if t.lower().startswith(k)), None)
        more = f'<a class="more" href="{link(proof[k][0])}"><span>{proof[k][1]}</span>{ICON["arrow"]}</a>' if k else ''
        return f'<li><span class="b-ic">{img_tag(ben_ic(src), "", 500, 500, sizes="44px")}</span><h3>{esc(t)}</h3><p>{d}</p>{more}</li>'
    # one connected section: the approved introduction, then the benefits it leads into
    ben = sec4(f'<div class="main"><p class="statement-sm wide">{esc(n["i1"])}</p><p class="intro-2">{esc(n["i2"])}</p>'
               f'<h3 class="sub-h">Benefits of using our FOD prevention products</h3></div>'
               f'<div class="full"><ul class="feats four icons">{"".join(tile(*b) for b in n["ben"] if b[0].lower().startswith(("safety", "prevents", "compliance", "cost")))}</ul>'
               f'<a class="more" href="{link("/why-choose-thecankey/")}"><span>See all the benefits</span>{ICON["arrow"]}</a></div>',
               label='Certified. Safe. Logo Branded.', h2='FOD prevention products for turbine engines', sid='s-ben')
    q_how = 'How does FOD enter a turbine engine during oil servicing?'
    rows = ''.join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{c}</td></tr>' for a, b, c in [
        ('Material', 'Metal', 'Reinforced composite polymer'),
        ('What goes into the oil', 'Small metal fragments, often invisible, that pass through standard oil filters',
         'Saybolt certified FOD-free, new and after 150 openings')])
    first = BeautifulSoup(faq[q_how], 'html.parser').get_text().split('. ')[0].rstrip('.') + '.'
    compare = sec4(f'<div class="main"><p class="statement-sm">{esc(first)}</p>'
                   f'<div class="table-wrap"><table class="cmp"><caption class="sr">Screwdriver or multi-tool compared with TheCanKey</caption>'
                   f'<thead><tr><td></td><th scope="col">Screwdriver or multi-tool</th><th scope="col">TheCanKey</th></tr></thead><tbody>{rows}</tbody></table></div>'
                   f'<a class="more" href="{link("/material-quality/")}"><span>See the Saybolt test results</span>{ICON["arrow"]}</a></div>'
                   f'<div class="shots full"><figure class="shot">{img_tag("/wp-content/uploads/2026/07/screwdriver-test-result-768x737.webp", "Torben Biehl Jensen punching a hole in a turbine oil can lid with a screwdriver.", 768, 737, sizes="(min-width: 700px) 40vw, 100vw")}<figcaption>Punching a hole in a can lid with a screwdriver</figcaption></figure>'
                   f'<figure class="shot">{img_tag("/wp-content/uploads/2026/10/sem-turbine-oil-can-particles-one-screwdriver-punch.webp", "Scanning electron microscope image of metal particles collected from one screwdriver punch through a turbine oil can", sizes="(min-width: 700px) 58vw, 100vw")}<figcaption>More than 1,000 particles from one screwdriver punch, under the microscope</figcaption></figure></div>',
                   soft=True, label='Why it matters', h2='Screwdriver or TheCanKey', sid='s-compare')
    case = sec4('<div class="main"><p class="statement-sm">Avincis Aviation Norway AS operates air ambulance services with ten Textron Aviation Beechcraft King Air 250 aircraft, in service since July 2019.</p></div>'
                '<div class="full"><ul class="tiles" aria-label="Avincis Aviation Norway results"><li class="t-dark"><span>King Air 250 aircraft</span><b>10</b></li>'
                '<li><span>Engine hours</span><b>105,000</b></li><li><span>TBO hours extended</span><b class="sm">3,600→5,600</b></li><li class="t-red"><span>Invested in openers, estimated saving</span><b class="sm">$1,800 → $7M</b></li></ul>'
                f'<a class="more" href="{link("/fod-guide/")}#s21"><span>Read the case in the FOD Prevention Guide</span>{ICON["arrow"]}</a></div>',
                label='A fleet result', h2='$1,800 in openers, $7 million saved', sid='s-case')
    logo = sec4('<div class="main"><p class="statement-sm">Most promotional gifts end up in a drawer. TheCanKey does not. It lives on a key ring or in a flight bag, used every time a can of turbine oil is opened, keeping your brand in your customer’s hand and showing your commitment to aviation safety.</p>'
                '<ol class="steps4"><li>Select the number of can openers and the color you need.</li><li>Upload your logo as a PDF or similar graphics file, or email it to tj@thecankey.com.</li><li>Approve the e-proof we send you, then printing begins.</li></ol>'
                f'<div class="actions">{btn4("Shop printed openers", "/product-category/thecankey/", "line", False)}<a class="more" href="{link("/contact-us/")}"><span>Ask Torben for a quote</span>{ICON["arrow"]}</a></div></div>',
                label='Logo branded', h2='A gift that gets used, not filed away', sid='s-logo')
    buy = sec4('<div class="full"><ul class="buy2">'
               f'<li><h3>Order direct</h3><p>Order online with prices shown, or ask for a quote for larger and printed orders. Worldwide delivery with DHL and FedEx.</p>'
               f'<p class="b2-links"><a href="{link("/products/")}">All products and prices</a><a href="{link("/delivery-and-returns/")}">Delivery and returns</a></p></li>'
               f'<li><h3>Buy from a distributor</h3>{retail_logos()}'
               f'<p class="b2-links"><a href="{link("/local-dealer/")}">Find a distributor</a><a href="{link("/retailer/")}">Become a distributor</a></p></li></ul></div>',
               soft=True, label='Where to buy', h2='Buy direct or from a distributor', sid='s-buy')
    tor = sec4(f'<div class="full tor"><figure class="tor-img">{img_tag("/wp-content/uploads/2026/12/torben-ec120-helicopter.jpg", "Torben Biehl Jensen working on an Airbus EC120 helicopter", 1600, 720, sizes="(min-width: 1024px) 700px, 100vw")}</figure>'
               f'<div class="tor-text"><p class="statement-sm">{esc(PERSON["description"])}</p>'
               f'<a class="more" href="{link("/author/torben-biehl-jensen/")}"><span>Meet Torben</span>{ICON["arrow"]}</a></div></div>',
               label='Who is behind it', h2='Our founder', sid='s-tor')
    pick = [x for x in n['quotes'] if x[1] in ('Paul Murray', 'Stephen Gosling', 'Gary Hueser')]
    say = sec4(f'<div class="full">{quote_list(pick)}</div>', soft=True, label='What our clients say', h2='Trusted by aviation professionals around the world', sid='s-say')
    fq = [(q, a) for q, a in n['faq'] if q != q_how][:4]
    fq += [(q, a) for g in faq_groups(PAGES['/faq/']['html']) for q, a in g[1] if q in ('What is the standard delivery time?',)]
    faqs = sec4(f'<div class="main">{accordion(fq, "hf")}<a class="more" href="{link("/faq/")}"><span>See all questions</span>{ICON["arrow"]}</a></div>', label='Common questions', h2='Before you order', sid='s-faq')
    band = (f'<section class="band"><div class="wrap"><div class="band-in"><h2>Ready to make every oil service FOD free?</h2>'
            f'<div class="actions">{btn4("Shop all products", "/products/")}{btn4("Ask Torben for a quote", "/contact-us/", "light", False)}</div></div></div></section>')
    # 3 Dec 2026: Torben wants the articles easier to find; the three latest sit on the homepage (same block as the knowledge hub)
    arts = sec4(f'<div class="full"><ul class="rcards acards">{"".join(article_card(PAGES[a]) for a in LIVE_ARTICLES[:3])}</ul></div>'
                f'<div class="main"><div class="actions">{btn4(f"All {len(LIVE_ARTICLES)} articles", "/articles/")}</div></div>',
                label='Articles', h2='Latest articles', sid='s-arts')
    return home_shell(p, hero + logo_strip() + prods + ben + compare + case + band + logo + buy + tor + say + arts + faqs + catalogue_end(), {**n, 'faq': fq}, dark=False).replace('<section class="hero"', '<section class="hero hero-in"', 1)

# ---------------------------------------------------------------- Why choose TheCanKey: Torben's benefits page, now a page under About (was a blog post)
WHY_PATH = '/why-choose-thecankey/'
if WHY_PATH in ARTICLES: ARTICLES.remove(WHY_PATH)
if WHY_PATH in LIVE_ARTICLES: LIVE_ARTICLES.remove(WHY_PATH)
PAGES[WHY_PATH]['type'] = 'page'
PAGES[WHY_PATH]['meta_title'] = 'Why Choose TheCanKey: Benefits for Turbine Oil Servicing'
# Torben calls them distributors (emails and hub), so the page's search title and description say so too
PAGES['/local-dealer/']['meta_title'] = 'Find a Distributor of TheCanKey FOD Prevention Products'
PAGES['/local-dealer/']['meta_description'] = 'Find a TheCanKey distributor near you. Our distributors stock the turbine oil can opener, FunnelCap, DustCap and FOD Bag for operators and MROs worldwide.'

def ben_ic(src):
    """Benefit icon: the draft's icon, trimmed to one size, one stroke weight and one colour (raw/media/2026/12/ben-*.webp)."""
    n = src.rsplit('/', 1)[1].split('.')[0].split('_')[0].lower()
    return f'/wp-content/uploads/2026/12/ben-{n}.webp'

def why_page(p):
    # the benefit icons from the approved homepage draft, matched by benefit name (same icons as the homepage tiles)
    global WHY_ICONS
    WHY_ICONS = {k: src for t, _, src in newhome_parts()['ben'] for k in BENEFIT_PROOF if t.lower().startswith(k)}
    # Brand recognition has no icon in the draft; the live site's own LOGO badge icon from the same set fills the gap
    WHY_ICONS.setdefault('brand', re.sub(r'[^/]+$', '76.webp', next(iter(WHY_ICONS.values()))))
    soup = BeautifulSoup(p['html'], 'html.parser')
    ps = soup.find_all('p')
    intro = next(x for x in ps if x.get_text().startswith('We are aircraft engineers'))
    tiles, i = [], 0
    while i < len(ps):
        b = ps[i].find('strong')
        if ps[i].get_text().startswith('Our products have already'): break
        if b and i + 1 < len(ps) and len(ps[i].get_text(strip=True)) == len(b.get_text(strip=True)) and not ps[i + 1].find('strong') and not ps[i + 1].find('img'):
            body = ps[i + 1]
            # Torben's closing "read more" link becomes the tile's link to the proof; the sentence itself is unchanged
            more = ''
            key = next((k for k in BENEFIT_PROOF if b.get_text(strip=True).lower().startswith(k)), None)
            last = body.find_all('a')[-1] if body.find_all('a') else None
            if last is not None and re.search(r'read more|inspired', last.get_text(), re.I):
                href = LINK_MAP.get(last['href'], last['href'])
                lab = {'/turbine-oil-neuro-toxicity-tcp-safety-of-maintenance-personnel/': 'Oil and personnel safety',
                       '/75-000-engine-hours-of-proven-fod-prevention-with-thecankey/': '75,000 engine hours',
                       '/material-quality/': 'Saybolt test results', '/seaplane-operators-avoid-oil-spilling-and-environmental-fines/': 'Seaplane operator case',
                       '/get-your-own-customized-turbine-oil-can-openers-2/': 'Logo printed openers'}.get(href, 'Read more')
                if href == '/get-your-own-customized-turbine-oil-can-openers-2/': href = '/product-category/thecankey/'
                prev = last.previous_sibling
                last.extract()
                if isinstance(prev, str): prev.replace_with(re.sub(r'[\s,(]+$', '', prev) + '.')
            for a in body.find_all('a'): a.unwrap()          # the tile's own link is the only link, as on the homepage
            if key: more = f'<a class="more" href="{link(BENEFIT_PROOF[key][0])}"><span>{BENEFIT_PROOF[key][1]}</span>{ICON["arrow"]}</a>'
            txt = re.sub(r'\s+', ' ', body.decode_contents()).strip().replace('..', '.').replace(' ,', ',').replace('.), ', ', ')
            ic = WHY_ICONS.get(key)
            ic = f'<span class="b-ic">{img_tag(ben_ic(ic), "", 500, 500, sizes="44px")}</span>' if ic else ''
            tiles.append(f'<li>{ic}<h3>{esc(sc(b.get_text(strip=True)))}</h3><p>{fix_links(txt)}</p>{more}</li>')
            i += 2; continue
        i += 1
    for a in intro.find_all('a'):
        a['href'] = LINK_MAP.get(a['href'], a['href'])
    crumbs = [{'name': 'Home', 'url': '/'}, {'name': 'About us', 'url': '/about-us/'}, {'name': 'Why choose TheCanKey', 'url': WHY_PATH}]
    main = (top4(crumbs, 'Why choose TheCanKey?', '', f'<div class="actions">{btn4("Shop all products", "/products/")}{btn4("See the Saybolt test results", "/material-quality/", "line", False)}</div>')
        + sec4(f'<div class="main"><p class="statement-sm">{fix_links(re.sub(chr(10), " ", intro.decode_contents()))}</p></div>',
               label='Who we are', h2='Aircraft engineers, passionate about FOD prevention', sid='s-intro')
        + sec4(f'<div class="full"><ul class="feats four icons">{"".join(tiles)}</ul></div>', soft=True, label='Benefits', h2='Benefits of using our FOD prevention products', sid='s-ben')
        + sec4(f'<div class="full tor"><figure class="tor-img">{img_tag("/wp-content/uploads/2024/06/cankey.jpg", "Wall of TheCanKey openers printed with customer logos", 654, 960, sizes="(min-width: 1024px) 400px, 100vw")}</figure>'
               f'<div class="tor-text"><p class="statement-sm">Our products have already been embraced and used by many, and are distributed by selected retail partners.</p>'
               f'<p class="b2-links"><a href="{link("/local-dealer/")}">Find a distributor</a><a href="{link("/global-footprint/")}">Global footprint</a></p></div></div>',
               label='Used worldwide', h2='520+ clients in 60+ countries', sid='s-used')
        + sec4(f'<div class="full">{cat_cards()}</div>', soft=True, label='Products', h2='Our FOD prevention products', sid='s-prod')
        + catalogue_end())
    return shell(p, main, [webpage_ld(p)], crumbs=crumbs)

# ---------------------------------------------------------------- dealers: who sells TheCanKey, searchable by country
# Names, shop links and articles from Torben's own pages; countries from the Client Hub client file.
# 3 Dec 2026, Torben: Boeing's main facility is in the USA, the Dutch one stays mentioned; Pilot John International added (USA).
DEALERS = [
    ('Aircraft Spruce & Specialty Co.', 'United States', 'americas', '/wp-content/uploads/2026/12/partner-95.webp', 'https://www.aircraftspruce.com/catalog/eppages/cankey08-13836.php', '/stay-fod-free-with-aircraft-spruce-specialty-co/'),
    ('SkyGeek', 'United States', 'americas', '/wp-content/uploads/2026/12/partner-96.webp', 'https://skygeek.com/shop/?search_query=THECANKEY', '/skygeek-supports-oil-system-fod-prevention/'),
    ('Helicopter Work Aids', 'United States', 'americas', '/wp-content/uploads/2026/12/partner-94.webp', 'https://helicopterworkaids.com/oil-can-opener/', '/stay-fod-free-with-helicopter-work-aids/'),
    ('Puerto Rico Aircraft Suppliers & SJU Pilot Store', 'Puerto Rico', 'americas', '/wp-content/uploads/2026/12/partner-sju.webp', None, None),
    ('Pilot John International', 'United States', 'americas', '/wp-content/uploads/2026/12/partner-pji.webp', 'https://pilotjohn.com/part-search?q=thecankey', None),
    ('Boeing Distribution', 'United States and Netherlands', 'americas europe', '/wp-content/uploads/2026/12/partner-66.webp', 'https://shop.boeing.com/aviation-supply/search?text=funnelcap01', '/are-you-chasing-engine-oil-leaks-or-someone-just-spilled-the-oil/'),
    ('Pooleys Flight Equipment', 'United Kingdom', 'europe', '/wp-content/uploads/2026/12/partner-93.webp', 'https://www.pooleys.com/shop/cankey/thecankey/?from=search', '/pooleys-flight-equipment-is-a-new-dealer-of-thecankey-fod-free-products/'),
    ('Stahlwille', 'United Kingdom', 'europe', '/wp-content/uploads/2026/12/partner-92.webp', None, None),
    ('Aero Parts Africa', 'South Africa', 'africa', '/wp-content/uploads/2026/12/partner-apa.webp', None, None),
]
REGIONS = [('', 'All'), ('americas', 'Americas'), ('europe', 'Europe'), ('africa', 'Africa')]

def dealer_page(p):
    soup = BeautifulSoup(p['html'], 'html.parser')
    # Torben's two lines, with "distributors" (his word in the hub and in email) in place of "dealers", so the page uses one term
    h3 = text_of(soup.find('h3')).replace('Authorized Local Dealers for TheCanKey Products', 'Authorized distributors for TheCanKey products')
    intro = [x for x in soup.find_all('p') if 'Find trusted local dealers' in x.get_text()][0]
    for t in intro.find_all(string=True): t.replace_with(t.replace('Find trusted local dealers', 'Find trusted distributors'))
    crumbs = [{'name': 'Home', 'url': '/'}, {'name': 'Find a distributor', 'url': '/local-dealer/'}]
    cards = ''
    for n, country, reg, logo, shop, art in DEALERS:
        short = esc(n.split(" &")[0])
        links = (f'<a href="{shop}" rel="noopener" target="_blank" aria-label="Visit shop: {short}">Visit shop</a>' if shop else '') + (f'<a href="{link(art)}" aria-label="Read more: {short}">Read more</a>' if art else '')
        cards += (f'<li class="dcard" data-region="{reg}" data-text="{esc((n + " " + country).lower())}"><span class="d-logo">{img_tag(logo, n + " logo", 500, 200, sizes="120px")}</span>'
                  f'<div><h3>{esc(n)}</h3><p class="d-c">{esc(country)}</p>{f"<p class={chr(34)}b2-links{chr(34)}>{links}</p>" if links else ""}</div></li>')
    chips = ''.join(f'<a class="chip" href="?region={k}" data-region="{k}" aria-current="{str(not k).lower()}">{v}</a>' for k, v in REGIONS)
    finder = (f'<div class="main"><p class="statement-sm">{intro.decode_contents()}</p>'
              f'<form class="d-tools" role="search" action=""><label class="sr" for="dq">Search by country or company</label>'
              f'<input id="dq" class="aq" type="search" placeholder="Search by country or company" autocomplete="off"></form>'
              f'<nav class="chips" aria-label="Regions">{chips}</nav><p class="a-count" aria-live="polite"></p></div>'
              f'<div class="full"><ul class="dcards">{cards}</ul>'
              f'<div class="d-none" hidden><p><b>No distributor in that country yet.</b> Order direct: we ship worldwide with DHL and FedEx.</p></div>'
              f'<div class="d-direct"><div><h3>No distributor near you?</h3><p>Order direct from TheCanKey. Prices are shown online, and we ship worldwide with DHL and FedEx.</p></div>'
              f'<div class="actions">{btn4("Shop all products", "/products/")}<a class="more" href="{link("/delivery-and-returns/")}"><span>Delivery and returns</span>{ICON["arrow"]}</a></div></div></div>')
    main = (top4(crumbs, 'Find a distributor', esc(h3))
            + sec4(finder, soft=True, label='Distributors', h2='Where to buy TheCanKey products', sid='s-dealers')
            + sec4(f'<div class="main"><p class="statement-sm">Aviation shops, distributors and MROs can sell TheCanKey products to their own customers.</p>'
                   f'<a class="more" href="{link("/retailer/")}"><span>Become a distributor</span>{ICON["arrow"]}</a></div>', label='For businesses', h2='Want to stock TheCanKey?', sid='s-become')
            + catalogue_end())
    return shell(p, main, [webpage_ld(p)], crumbs=crumbs)

# The word for the companies that sell TheCanKey on: distributor, as in the hub and Torben's emails
PAGES['/retailer/'].update(h1='Become a distributor', meta_title='Become a Distributor: Stock TheCanKey FOD Products')
PAGES['/local-dealer/'].update(h1='Find a distributor')
retailer_v6 = retailer_v5

# ---------------------------------------------------------------- author page: photo, and the latest articles rather than all of them
def author_v6(p):
    out = author_page(p)
    photo = (f'<div class="full tor"><figure class="tor-img">{img_tag("/wp-content/uploads/2026/12/torben-ec120-helicopter.jpg", "Torben Biehl Jensen working on an Airbus EC120 helicopter", 1600, 720, sizes="(min-width: 1024px) 700px, 100vw", eager=True)}</figure></div>')
    latest = ''.join(article_card(PAGES[a]) for a in LIVE_ARTICLES[:6])
    out = re.sub(r'<ul class="alist">.*?</ul><a class="more" href="[^"]*"><span>Knowledge hub</span>',
                 lambda m: f'<ul class="rcards acards">{latest}</ul><a class="more" href="{link("/articles/")}"><span>All {len(LIVE_ARTICLES)} articles</span>', out, count=1, flags=re.S)
    return out.replace(f'Articles by {esc(PERSON["name"])}</h2>', 'Latest articles by Torben</h2>', 1)
PAGES['/retailer/']['meta_description'] = "Become a distributor: join TheCanKey's network and stock certified FOD-free oil servicing tools, from the turbine oil can opener to the FunnelCap and DustCap."
