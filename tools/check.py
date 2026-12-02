"""Health check of a production build (dist/): the same tests as the Client Hub site check, run before anything ships."""
import sys, re, json, pathlib
from bs4 import BeautifulSoup
D = pathlib.Path(sys.argv[1])
site = json.load(open('out/content/site.json'))
known_wp = {p['path'] for p in site['pages']}            # pages still served by WordPress in this phase (articles, shop system)
built = set()
for f in D.rglob('*.html'):
    rel = '/' + str(f.relative_to(D)).replace('index.html', '')
    built.add(rel)
problems = []
for f in sorted(D.rglob('*.html')):
    rel = '/' + str(f.relative_to(D)).replace('index.html', '')
    h = f.read_text()
    s = BeautifulSoup(h, 'html.parser')
    P = lambda m: problems.append((rel, m))
    if len(h.encode()) > 100_000: P(f'html {len(h.encode())//1024} KB')
    t = s.title.string if s.title else ''
    d = (s.find('meta', attrs={'name': 'description'}) or {}).get('content', '')
    if rel != '/404.html':
        if not 50 <= len(t) <= 60: P(f'title {len(t)}: {t}')
        if not 145 <= len(d) <= 160: P(f'description {len(d)}')
        can = (s.find('link', rel='canonical') or {}).get('href', '')
        if can != 'https://www.thecankey.com' + rel: P(f'canonical {can}')
        for og in ('og:title', 'og:description', 'og:url', 'og:type', 'og:image'):
            if not s.find('meta', property=og): P('missing ' + og)
    h1 = s.find_all('h1')
    if len(h1) != 1: P(f'{len(h1)} h1')
    last = 1
    for hx in s.find_all(re.compile('^h[1-6]$')):
        if hx.find_parent(['header'], class_='site-header') or hx.find_parent('footer'): continue
        n = int(hx.name[1])
        if n > last + 1: P(f'heading jump h{last} to h{n}: {hx.get_text(strip=True)[:50]}')
        last = n
    for im in s.find_all('img'):
        if not im.get('width') or not im.get('height'): P(f'img without size {im.get("src")}')
        if im.get('alt') is None: P(f'img without alt {im.get("src")}')
        src = im.get('src', '')
        if src.startswith('/') and not (D / src.lstrip('/')).exists(): P(f'missing image {src}')
    for a in s.find_all('a', href=True):
        u = a['href'].split('#')[0].split('?')[0]
        if not u.startswith('/') or u.startswith('//'): continue
        if u.startswith('/wp-content/') or u in ('/cart/', '/products/shop/', '/my-account/', '/checkout/'): continue
        if u in built or u in known_wp: continue
        if (D / u.lstrip('/')).exists(): continue
        P(f'link to unknown page {u}')
    for sc in s.find_all('script', src=True):
        if not sc['src'].startswith('/') and 'googletagmanager' not in sc['src']: P(f'third-party script {sc["src"]}')
    for l in s.find_all('link', rel='stylesheet'):
        if not l['href'].startswith('/'): P(f'third-party style {l["href"]}')
    for j in s.find_all('script', type='application/ld+json'):
        try: json.loads(j.string)
        except Exception as e: P(f'bad json-ld {e}')
for p, m in problems: print(p, '|', m)
print(len(built), 'pages,', len(problems), 'problems')
