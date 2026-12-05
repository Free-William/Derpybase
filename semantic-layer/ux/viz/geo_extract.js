// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Builds viz/vendor/geo-new-england.js, the only geometry the map mark uses. Run once, by hand, with the two npm
// packages unpacked somewhere (they are not dependencies of the page):
//   node geo_extract.js <us-atlas package dir> <us-zips package dir>
// Inputs and licences:
//   us-atlas 3.0.1 (ISC, Mike Bostock): counties-10m.json, the US Census Bureau's 2017 cartographic boundary files
//     (public domain) as TopoJSON. We keep the New England states and New York, plus county lines inside New England.
//   us-zips 2022.9.1 (MIT, Blake Knight): the centre of every Census ZIP Code Tabulation Area (ZCTA, public domain).
//     A ZIP3 tile sits at the unweighted mean of its ZCTA centres. These are NOT ZIP3 boundaries.
// Projection: equirectangular with x scaled by cos(42.5°), in kilometres, which is close enough over 600 km.
// Tiles: one hexagon per ZIP3 on a fixed grid (radius R km), each placed at the free cell nearest its centroid;
// ZIP3s with more ZCTAs are placed first. Each tile records how far it moved, so the README can say so.
'use strict';
const fs = require('fs'), path = require('path');
const [atlasDir, zipsDir] = process.argv.slice(2);
if (!atlasDir || !zipsDir) { console.error('usage: node geo_extract.js <us-atlas dir> <us-zips dir>'); process.exit(2); }
const topo = JSON.parse(fs.readFileSync(path.join(atlasDir, 'counties-10m.json'), 'utf8'));
const zips = require(path.resolve(zipsDir, 'object.js'));
const STATES = {'09': 'CT', 23: 'ME', 25: 'MA', 33: 'NH', 44: 'RI', 50: 'VT', 36: 'NY'};
const NE = new Set(['09', '23', '25', '33', '44', '50']);
const LAT0 = 42.5, KX = 111.32 * Math.cos(LAT0 * Math.PI / 180), KY = 110.57;
const proj = ([lon, lat]) => [(lon + 71.5) * KX, (LAT0 + 1.5 - lat) * KY]; // origin near the middle; y grows south
const r1 = v => Math.round(v * 10) / 10;

// TopoJSON arcs: delta-encoded and quantized
const {scale, translate} = topo.transform;
const arcs = topo.arcs.map(a => { let x = 0, y = 0; return a.map(([dx, dy]) => { x += dx; y += dy; return proj([x * scale[0] + translate[0], y * scale[1] + translate[1]]); }); });
const arcPts = i => (i < 0 ? arcs[~i].slice().reverse() : arcs[i]);
function ring(ix) { const out = []; ix.forEach((i, j) => { const p = arcPts(i); out.push(...(j ? p.slice(1) : p)); }); return out; }
// drop points closer than `tol` km to the last kept one (outlines only; this is context, not measurement)
function thin(pts, tol) { const out = [pts[0]]; for (let i = 1; i < pts.length - 1; i++) { const q = out[out.length - 1]; if (Math.hypot(pts[i][0] - q[0], pts[i][1] - q[1]) >= tol) out.push(pts[i]); } out.push(pts[pts.length - 1]); return out; }
const d = (pts, close) => 'M' + pts.map(p => r1(p[0]) + ' ' + r1(p[1])).join('L') + (close ? 'Z' : '');
const polys = g => (g.type === 'Polygon' ? [g.arcs] : g.type === 'MultiPolygon' ? g.arcs : []);

const states = topo.objects.states.geometries.filter(g => STATES[g.id]).map(g => ({id: STATES[g.id], name: g.properties.name, d: polys(g).map(p => p.map(rr => { const t = thin(ring(rr), 1.2); return t.length > 3 ? d(t, true) : ''; }).join('')).join('')}));
// county lines inside New England: arcs shared by two counties of the same state
const use = new Map();
topo.objects.counties.geometries.filter(g => NE.has(g.id.slice(0, 2))).forEach(g => polys(g).forEach(p => p.forEach(rr => rr.forEach(i => { const k = i < 0 ? ~i : i; const u = use.get(k) || []; u.push(g.id.slice(0, 2)); use.set(k, u); }))));
const inner = [...use.entries()].filter(([, u]) => u.length === 2 && u[0] === u[1]).map(([k]) => thin(arcs[k], 1.5)).filter(p => p.length > 1);
const counties = inner.map(p => d(p, false)).join('');

// ZIP3 centroids from ZCTA centres
const STATE_OF = z => { const n = +z; return n >= 10 && n <= 27 ? 'MA' : n <= 29 ? 'RI' : n <= 38 ? 'NH' : n <= 49 ? 'ME' : n === 55 ? 'MA' : n <= 59 ? 'VT' : n <= 69 ? 'CT' : null; };
const acc = {};
Object.entries(zips).forEach(([z, p]) => { const z3 = z.slice(0, 3); if (!STATE_OF(z3)) return; const a = acc[z3] = acc[z3] || {n: 0, lat: 0, lon: 0}; a.n++; a.lat += p.latitude; a.lon += p.longitude; });
const cents = Object.entries(acc).map(([z3, a]) => ({z3, n: a.n, lat: a.lat / a.n, lon: a.lon / a.n, st: STATE_OF(z3)}));
// hex grid, pointy-top, odd rows shifted right
const R = 8.5, DX = Math.sqrt(3) * R, DY = 1.5 * R;
const cellXY = (i, j) => [i * DX + (j & 1 ? DX / 2 : 0), j * DY];
const taken = new Set(), tiles = [];
cents.sort((a, b) => b.n - a.n || a.z3.localeCompare(b.z3)).forEach(c => {
  const [x, y] = proj([c.lon, c.lat]); let best = null;
  const j0 = Math.round(y / DY), i0 = Math.round(x / DX);
  for (let j = j0 - 6; j <= j0 + 6; j++) for (let i = i0 - 6; i <= i0 + 6; i++) { if (taken.has(i + ',' + j)) continue; const [cx, cy] = cellXY(i, j), dd = Math.hypot(cx - x, cy - y); if (!best || dd < best.dd) best = {i, j, cx, cy, dd}; }
  taken.add(best.i + ',' + best.j);
  tiles.push({z: c.z3, st: c.st, x: r1(best.cx), y: r1(best.cy), cx: r1(x), cy: r1(y), moved: r1(best.dd), zctas: c.n});
});
tiles.sort((a, b) => a.z.localeCompare(b.z));
const out = {
  name: 'New England ZIP3 tiles', version: 1, units: 'km', R,
  note: 'ZIP3 tiles at the mean of their ZCTA centres, snapped to a hex grid; not ZIP3 boundaries. State and county lines from the US Census Bureau 2017 cartographic boundary files via us-atlas.',
  sources: [{name: 'us-atlas 3.0.1 counties-10m.json', licence: 'ISC (us-atlas); boundaries public domain (US Census Bureau)', file: 'us-atlas-LICENSE.txt'},
    {name: 'us-zips 2022.9.1 object.js (ZCTA centres)', licence: 'MIT (us-zips); ZCTA centres public domain (US Census Bureau)', file: 'us-zips-LICENSE.txt'}],
  states, counties, tiles,
};
const js = `// Generated by viz/geo_extract.js from us-atlas 3.0.1 (ISC) and us-zips 2022.9.1 (MIT); licences beside this file.\n// Boundaries and ZCTA centres: US Census Bureau, public domain. ZIP3 tiles are hexagons at approximate centroids, not boundaries.\n(function (root) { const G = ${JSON.stringify(out)};\n  if (typeof module !== 'undefined' && module.exports) module.exports = G; else root.DVIZ_GEO = G; })(typeof window !== 'undefined' ? window : globalThis);\n`;
const dest = path.join(__dirname, 'vendor', 'geo-new-england.js');
fs.writeFileSync(dest, js);
console.log(`wrote ${dest}: ${(js.length / 1024).toFixed(1)} KB, ${states.length} states, ${inner.length} county arcs, ${tiles.length} ZIP3 tiles, max move ${Math.max(...tiles.map(t => t.moved))} km`);
