// Render the client map as a static SVG at build time (no browser libraries, no CDN).
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire('/tmp/npmx/');
const { geoNaturalEarth1, geoPath, geoGraticule } = require('d3-geo');
const topojson = require('topojson-client');
const world = JSON.parse(fs.readFileSync('/tmp/npmx/node_modules/world-atlas/countries-110m.json'));
const data = JSON.parse(fs.readFileSync(process.argv[2])).countries;
const W = 960, H = 500;
const proj = geoNaturalEarth1().scale(W * 0.172).center([10, 18]).translate([W / 2, H / 2]);
const path = geoPath(proj).digits(0);
const land = topojson.feature(world, world.objects.countries).features.filter(f => f.properties.name !== 'Antarctica');
let svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" ><style>.m-land{fill:#e2e2df;stroke:#fff;stroke-width:.6}.m-dot{fill:#cc0000;fill-opacity:.55}.m-dot.hi{fill-opacity:.95}</style>`;
svg += `<path class="m-land" d="${land.map(f => path(f)).join('')}"/>`;
const dots = Object.entries(data).sort((a, b) => a[1].n - b[1].n);
for (const [name, d] of dots) {
  const [x, y] = proj(d.c);
  const r = d.n >= 100 ? 9 : d.n >= 20 ? 6.5 : d.n >= 10 ? 5 : d.n >= 3 ? 3.6 : 2.8;
  const cls = d.n >= 10 ? 'm-dot hi' : 'm-dot';
  svg += `<circle class="${cls}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r}"><title>${name}: ${d.n} client${d.n > 1 ? 's' : ''}</title></circle>`;
}
svg += '</svg>';
fs.writeFileSync(process.argv[3], svg);
console.log('map', svg.length, 'bytes');
