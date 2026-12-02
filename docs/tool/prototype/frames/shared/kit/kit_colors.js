// node kit_colors.js : the kit's colour sets (contract GD9), written to kit_colors.json beside this script and
// inlined by kit_build.py. Per palette (shared/palettes.json):
//   cat[n], n = 2 .. 12 : the colours of n things told apart by colour alone.
//     n <= 3 : the palette's accents (accent, accent2, accent3), in that order.
//     4 <= n <= 9 : n of the nine subregion colours of contract V5.1 (frames/processing/region_colors.json, read
//       only), the subset whose smallest pair difference (worst of normal, protan, deutan) is largest, listed in
//       the nine's own order.
//     10 <= n <= 12 : the nine, then colours added one at a time from a pool in the same lightness band and chroma
//       family (hues every 5 degrees, five lightness levels 0.07 apart about the nine's mean, contrast at least 3 against the surface, chroma lowered only to stay in sRGB), each the pool's
//       colour whose smallest difference to the colours already chosen is largest. So cat[10] .. cat[12] extend one
//       another.
//   seq : the one sequential ramp (the palette's seq1), div : the diverging ramp (neutral midpoint).
// Every set is measured: the smallest OKLab distance x 100 over every pair, in normal vision and the worst of
// normal, protan, deutan (Machado, Oliveira and Fernandes 2009 at severity 1, the matrices of the dataviz skill's
// validator and of make_regions.js), and the smallest WCAG contrast of a colour against the panel's surface.
// ASCII only.
const fs = require('fs');
const SH = __dirname + '/../';
const PAL = JSON.parse(fs.readFileSync(SH + 'palettes.json', 'utf8'));
const REG = JSON.parse(fs.readFileSync(SH + '../processing/region_colors.json', 'utf8'));
const PROJ = JSON.parse(fs.readFileSync(__dirname + '/illustrative_project.json', 'utf8'));
const hex2rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const lin = c => c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4), gam = c => c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
function labLin(rgb) { const [r, g, b] = rgb;
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s]; }
function lab2lin([L, a, b]) { const l = Math.pow(L + 0.3963377774 * a + 0.2158037573 * b, 3), m = Math.pow(L - 0.1055613458 * a - 0.0638541728 * b, 3), s = Math.pow(L - 0.0894841775 * a - 1.2914855480 * b, 3);
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]; }
const inGamut = rgb => rgb.every(c => c >= -1e-9 && c <= 1 + 1e-9);
const toHex = rgb => '#' + rgb.map(c => Math.round(Math.max(0, Math.min(1, gam(c))) * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
const lch = h => { const [L, a, b] = labLin(hex2rgb(h).map(lin)); return [L, Math.hypot(a, b), (Math.atan2(b, a) * 180 / Math.PI + 360) % 360]; };
const MACHADO = { protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]] };
const sim = (h, k) => { const c = hex2rgb(h).map(lin); if (!k) return c; const M = MACHADO[k]; return M.map(r => Math.max(0, Math.min(1, r[0] * c[0] + r[1] * c[1] + r[2] * c[2]))); };
const dK = (x, y, k) => { const p = labLin(sim(x, k)), q = labLin(sim(y, k)); return 100 * Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
const worst = (x, y) => Math.min(dK(x, y), dK(x, y, 'protan'), dK(x, y, 'deutan'));
const relLum = h => { const [r, g, b] = hex2rgb(h).map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const contrast = (x, y) => { const a = relLum(x), b = relLum(y); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
function measure(cols, surface) { let n = Infinity, w = Infinity, adj = Infinity;
  for (let i = 0; i < cols.length; i++) for (let j = i + 1; j < cols.length; j++) { n = Math.min(n, dK(cols[i], cols[j])); w = Math.min(w, worst(cols[i], cols[j])); }
  for (let i = 0; i + 1 < cols.length; i++) adj = Math.min(adj, worst(cols[i], cols[i + 1]));
  return { minPair: +n.toFixed(1), minPairCvd: +w.toFixed(1), minAdjacentCvd: +adj.toFixed(1), minContrast: +Math.min(...cols.map(c => contrast(c, surface))).toFixed(2) }; }
function combos(n, k) { const out = []; (function rec(s, a) { if (a.length === k) { out.push(a.slice()); return; } for (let i = s; i < n; i++) { a.push(i); rec(i + 1, a); a.pop(); } })(0, []); return out; }
const out = { _note: 'The kit\'s colour sets (contract GD9), written by kit_colors.js. cat[n]: n things told apart by colour alone (n <= 3 the palette\'s accents; 4 to 9 a subset of the nine of V5.1; 10 to 12 the nine extended). seq: the sequential ramp; div: the diverging ramp. measures[n]: the smallest OKLab distance x 100 over every pair (minPair, normal vision; minPairCvd, the worst of normal, protan, deutan), the same between neighbours in the list (minAdjacentCvd), the smallest WCAG contrast against the surface (minContrast).', palettes: {} };
PAL.order.forEach(k => {
  const p = PAL.palettes[k], nine = REG.palettes[k].colors, cat = {}, measures = {};
  const A = [p.accent, p.accent2, p.accent3];
  cat[2] = A.slice(0, 2); cat[3] = A.slice();
  for (let n = 4; n <= 9; n++) { let best = null;
    combos(9, n).forEach(c => { const cols = c.map(i => nine[i]); let m = Infinity; for (let i = 0; i < n && m > (best ? best.m : -1); i++) for (let j = i + 1; j < n; j++) m = Math.min(m, worst(cols[i], cols[j]));
      if (!best || m > best.m + 1e-9) best = { m: m, c: c }; });
    cat[n] = best.c.map(i => nine[i]); }
  // the pool: the nine's lightness band and chroma family
  const L9 = nine.map(c => lch(c)[0]), C9 = nine.map(c => lch(c)[1]);
  const Lm = L9.reduce((s, x) => s + x, 0) / 9, Cm = C9.reduce((s, x) => s + x, 0) / 9, pool = [];
  [Lm - 0.14, Lm - 0.07, Lm, Lm + 0.07, Lm + 0.14].forEach(L => { for (let h = 0; h < 360; h += 5) { const hr = h * Math.PI / 180; let C = Cm + 0.01, rgb;
    for (;;) { rgb = lab2lin([L, C * Math.cos(hr), C * Math.sin(hr)]); if (inGamut(rgb) || C <= 0.02) break; C -= 0.002; }
    if (C >= 0.095 && contrast(toHex(rgb), p.surface) >= 3) pool.push(toHex(rgb)); } });
  let cur = nine.slice();
  for (let n = 10; n <= 12; n++) { let best = null;
    pool.forEach(c => { if (cur.indexOf(c) >= 0) return; const m = Math.min(...cur.map(q => worst(q, c))); if (!best || m > best.m) best = { m: m, c: c }; });
    cur = cur.concat([best.c]); cat[n] = cur.slice(); }
  for (let n = 2; n <= 12; n++) measures[n] = measure(cat[n], p.surface);
  // roles (D-246 U10): one colour per role. Recording identities: the set for the project's recordings, fixed by their
  // order in illustrative_project.json; simulations and bursts: the candidates (the ramps' middle steps, accent2, accent3)
  // farthest (worst of normal, protan, deutan) from the identities, the ink and the flag; subregion k: the k-th of the nine.
  const recIds = [].concat(...PROJ.batches.map(b => b.recordings.map(r => r.id))), recCols = cat[Math.max(2, Math.min(12, recIds.length))].slice(0, recIds.length);
  const recording = {}; recIds.forEach((id, i) => recording[id] = recCols[i]);
  const avoid = recCols.concat([p.ink, p.flag]), cands = [p.seq1[3], p.seq1[4], p.seq2[3], p.seq2[4], p.seq3[3], p.seq3[4], p.accent2, p.accent3, p.muted];
  const best = (ex) => cands.filter(c => ex.indexOf(c) < 0).map(c => ({ c: c, m: Math.min(...ex.map(q => worst(q, c))) })).sort((a, b) => b.m - a.m)[0];
  const sim = best(avoid), burst = best(avoid.concat([sim.c]));
  const roles = { chosen: p.ink, recording: recording, simulations: sim.c, bursts: burst.c, subregion: nine.slice(), window: p.muted, flagged: p.flag, selection: p.ink, hover: p.accent };
  const rm = { recordings: measure(recCols, p.surface), simulationsVsOthers: +sim.m.toFixed(1), burstsVsOthers: +burst.m.toFixed(1), subregions: measure(nine, p.surface) };
  out.palettes[k] = { dark: !!p.dark, surface: p.surface, cat: cat, measures: measures, seq: p.seq1, div: p.div, roles: roles, roleMeasures: rm };
});
fs.writeFileSync(__dirname + '/kit_colors.json', JSON.stringify(out, null, 1) + '\n');
Object.keys(out.palettes).forEach(k => { const q = out.palettes[k];
  console.log(k + ' roles: ' + JSON.stringify(q.roleMeasures));
  console.log(k + ': ' + Object.keys(q.measures).map(n => n + ' ' + q.measures[n].minPair + '/' + q.measures[n].minPairCvd + ' c' + q.measures[n].minContrast).join(' | ')); });
if (typeof module !== 'undefined') module.exports = out;
