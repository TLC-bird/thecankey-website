"""Torben's SOAP article (.doc, 24 Nov 2026) to site article data. His wording; only formatting and the
style-guide fixes listed in EDITS are applied. Run: python3 tools/soap_article.py /tmp/soap/a.docx"""
import sys, json, re, html, docx
from docx.text.paragraph import Paragraph
d = docx.Document(sys.argv[1])
body = d.element.body
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

HEADINGS = {'The Three Sources of Metals in Turbine Oil', 'Understanding the Metallurgy of Turbine Engine Bearings',
 'What Does an Increase in Iron Really Mean?', 'When Iron Increases but Chromium and Molybdenum Do Not',
 'The Turbine Oil Can — An Unexpected Source of Metal', 'Why SOAP May Miss the Most Important Particles',
 'One PPM of Iron Can Represent Very Different Particle Populations', 'The Oil Filter May Contain Evidence That the SOAP Report Does Not',
 'The Chip Detector — Evidence That Is Easily Lost', 'Why Chromium, Molybdenum, and Vanadium Deserve More Attention',
 'What About Nickel, Titanium, Copper, and Aluminium?', 'Oil Additives Can Complicate the Picture',
 'Why Historical Trends Matter More Than One Isolated Result', 'Can a Normal SOAP Report Hide Developing Wear?',
 'The Missing Connection Between Oil Analysis and Maintenance Evidence'}
# style guide: US English, no em dashes. Each change is listed for Torben.
EDITS = [ ('Aluminium', 'Aluminum'), ('aluminium', 'aluminum'), ('Programmes', 'Programs'), ('programmes', 'programs'),
         ('micrometres', 'micrometers'), ('one litre', 'one liter'), ('analysed', 'analyzed')]
KEEP = {'Spectro | Jet-Care'}
LINKS = [  # internal links to existing articles and pages, descriptive anchors
 ('One well-known example is M50 bearing steel.', 'M50 bearing steel', '/m50-bearing-steel-turbine-engine-oil-analysis-aviation/'),
 ('TheCanKey investigated what happens when a turbine oil can is punctured using a 5 mm screwdriver.', 'punctured using a 5 mm screwdriver', '/one-punch-1000-particles/'),
 ('The condition of the oil filter and chip detectors can provide information that the oil sample alone cannot.', 'the oil filter and chip detectors', '/oil-debris-analysis-three-witnesses/'),
 ('Magnetic chip detectors collect ferromagnetic particles circulating through the oil system.', 'Magnetic chip detectors', '/sensitive-chip-detector-sensors-or-contaminated-oil-system/'),
]
def fix(t):
    for a, b in EDITS: t = t.replace(a, b)
    return t
def sentence(t):
    words = t.split(' ')
    out = [words[0]] + [w if (w.isupper() and len(w) > 1) or w in ('M50', 'PPM', 'SOAP') else w.lower() for w in words[1:]]
    return ' '.join(out).replace('ppm', 'PPM') if 'PPM' in t else ' '.join(out)

parts, title, stand = [], None, None
fig_after = {
 'Some laboratories may not measure every relevant alloying element in their standard SOAP programs.': None,
}
for el in body.iterchildren():
    tag = el.tag.split('}')[1]
    if tag == 'p':
        t = Paragraph(el, d).text.strip()
        if not t or t.startswith('Stay FOD free'): continue
        t = fix(t)
        if title is None: title = t; continue
        if stand is None: stand = t.replace(' — ', ', '); continue
        raw = t.replace(': ', ' — ') if False else t
        if t in {fix(h) for h in HEADINGS} or t.replace(' — ', ': ') in {fix(h).replace(' — ', ': ') for h in HEADINGS}:
            parts.append(('h2', sentence(t.replace(' — ', ': ')))); continue
        t = t.replace(' — ', ', ')
        if t.startswith('(Illustrative values'): parts.append(('note', t)); continue
        parts.append(('p', t))
    elif tag == 'tbl':
        rows = []
        for tr in el.iter(f'{{{W}}}tr'):
            rows.append([fix(' '.join(Paragraph(pp, d).text for pp in tc.iter(f'{{{W}}}p')).strip()) for tc in tr.iter(f'{{{W}}}tc')])
        parts.append(('table', rows))

def esc(t): return html.escape(t, quote=False)
out = []
for kind, v in parts:
    if kind == 'h2': out.append(f'<h2>{esc(v)}</h2>')
    elif kind == 'note': out.append(f'<p class="note">{esc(v)}</p>')
    elif kind == 'table':
        head = ''.join(f'<th scope="col">{esc(c)}</th>' for c in v[0])
        rows = ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in r) + '</tr>' for r in v[1:])
        out.append(f'<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>')
    else:
        p = esc(v)
        for sent, anchor, url in LINKS:
            if v == sent: p = p.replace(anchor, f'<a href="{url}">{anchor}</a>', 1)
        out.append(f'<p>{p}</p>')
open('/tmp/soap/parts.json', 'w').write(json.dumps({'title': title, 'stand': stand, 'html': out}, ensure_ascii=False, indent=0))
print(title); print(stand); print(len(out), 'blocks')
print([v for k, v in parts if k == 'h2'])
