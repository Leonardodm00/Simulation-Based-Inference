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
// ------------------------------------------------------------------ the roles (U10) and their floor (orchestrator, 2026-12-02)
// FLOOR: two colours that must never be mistaken are at least 15 apart (OKLab x 100, normal vision) and at least 8 (the worst
// of protan and deutan). Required pairs (PAIRS): the flagged colour against EVERY other role colour (the chosen recording's
// ink, the recordings' identities, simulations, bursts, the nine subregions, window, hover); simulations against every role
// drawn with them (ink, identities, bursts, window, hover, flagged); bursts against every role drawn with them (ink,
// subregions, simulations, window, hover, flagged). Simulations and subregions never share a picture (subregions colour the
// probe's electrodes and their recorded traces; a simulation has no electrode), so that pair is not required.
// Solver: start from the palette's own (ink, muted for the window, accent for hover) and V5.1's nine; while a required pair
// is under the floor, re-pick its free member (never the flag, never the ink) from that role's pool -- the colour that
// meets the floor in all its required pairs and is the nearest to the colour it replaces (else the one that lifts its smallest
// pair most) -- keeping the nine and the identities at least as far apart as they started (normal vision and worst CVD).
const FLOOR = { normal: 15, cvd: 8 };
function cvdOnly(x, y) { return Math.min(dK(x, y, 'protan'), dK(x, y, 'deutan')); }
function fit(x, y) { return Math.min(dK(x, y) / FLOOR.normal, Math.min(dK(x, y), cvdOnly(x, y)) / FLOOR.cvd); }
function rolesFor(p, nine0, cat) {
  const recIds = [].concat(...PROJ.batches.map(b => b.recordings.map(r => r.id))), n = recIds.length;
  const L9 = nine0.map(c => lch(c)[0]), C9 = nine0.map(c => lch(c)[1]), Lmin = Math.min(...L9) - 0.03, Lmax = Math.max(...L9) + 0.03, Cmin = 0.6 * Math.min(...C9);
  const all = []; for (let L = 0.26; L <= 0.94; L += 0.03) for (let h = 0; h < 360; h += 5) [0.03, 0.05, 0.08, 0.11, 0.14, 0.17, 0.2].forEach(C => { const hr = h * Math.PI / 180, rgb = lab2lin([L, C * Math.cos(hr), C * Math.sin(hr)]); if (inGamut(rgb)) { const x = toHex(rgb); if (contrast(x, p.surface) >= 3) all.push({ x: x, L: L, C: C }); } });
  const band = all.filter(q => q.L >= Lmin && q.L <= Lmax && q.C >= Cmin).map(q => q.x), POOL = { sub: band, id: band, window: all.filter(q => q.C <= 0.06).map(q => q.x), hover: all.filter(q => q.C >= 0.05).map(q => q.x), sim: all.map(q => q.x), burst: all.map(q => q.x) };
  const minNorm = cols => { let m = Infinity; for (let i = 0; i < cols.length; i++) for (let j = i + 1; j < cols.length; j++) m = Math.min(m, dK(cols[i], cols[j])); return m; };
  const nineFloor = minNorm(nine0);
  // the variables: V[name] = colour; the identities start as the subset of the nine farthest apart (cat[n])
  const V = { ink: p.ink, flag: p.flag, window: p.muted, hover: p.accent }; nine0.forEach((c, i) => V['S' + (i + 1)] = c);
  cat[Math.max(2, Math.min(12, n))].slice(0, n).forEach((c, i) => V['I' + (i + 1)] = c);
  const ids = recIds.map((_, i) => 'I' + (i + 1)), subs = nine0.map((_, i) => 'S' + (i + 1));
  const cands = [p.seq1[3], p.seq1[4], p.seq2[3], p.seq2[4], p.seq3[3], p.seq3[4], p.accent2, p.accent3, p.muted];
  V.sim = cands.map(c => ({ c: c, m: Math.min(...ids.concat(['ink', 'flag']).map(q => worst(V[q], c))) })).sort((a, b) => b.m - a.m)[0].c;
  V.burst = cands.filter(c => c !== V.sim).map(c => ({ c: c, m: Math.min(...ids.concat(['ink', 'flag', 'sim']).map(q => worst(V[q], c))) })).sort((a, b) => b.m - a.m)[0].c;
  const others = Object.keys(V).filter(q => q !== 'flag'), PAIRS = [];
  others.forEach(q => PAIRS.push(['flag', q]));
  ['ink', 'window', 'hover', 'burst'].concat(ids).forEach(q => PAIRS.push(['sim', q]));
  ['ink', 'window', 'hover'].concat(subs).forEach(q => PAIRS.push(['burst', q]));
  const kind = q => q[0] === 'S' ? 'sub' : q[0] === 'I' ? 'id' : q, FIXED = { flag: 1, ink: 1 }, start = Object.assign({}, V);
  const pairsOf = q => PAIRS.filter(pr => pr[0] === q || pr[1] === q);
  const minCvd = cols => { let m = Infinity; for (let i = 0; i < cols.length; i++) for (let j = i + 1; j < cols.length; j++) m = Math.min(m, worst(cols[i], cols[j])); return m; };
  const G0 = { sub: { n: minNorm(subs.map(z => V[z])), c: minCvd(subs.map(z => V[z])) }, id: { n: minNorm(ids.map(z => V[z])), c: minCvd(ids.map(z => V[z])) } };
  // a group (the nine, the identities) never ends less separated than it started, in normal vision nor in the worst CVD
  const groupOk = (q, x) => { const k2 = kind(q), g = k2 === 'sub' ? subs : k2 === 'id' ? ids : null; if (!g) return true; const cols = g.map(z => z === q ? x : V[z]); return minNorm(cols) >= G0[k2].n - 1e-9 && minCvd(cols) >= G0[k2].c - 1e-9; };
  for (let round = 0; round < 60; round++) { const bad = PAIRS.map(pr => ({ pr: pr, f: fit(V[pr[0]], V[pr[1]]) })).filter(z => z.f < 1).sort((a, b) => a.f - b.f)[0]; if (!bad) break;
    let best = null; bad.pr.filter(q => !FIXED[q]).forEach(q => { const prs = pairsOf(q); POOL[kind(q)].forEach(x => { if (!groupOk(q, x)) return; const f = Math.min(...prs.map(pr => fit(x, V[pr[0] === q ? pr[1] : pr[0]]))), d = dK(x, start[q]);
      const fc = Math.min(f, 1); if (!best || fc > best.fc + 1e-9 || (Math.abs(fc - best.fc) <= 1e-9 && d < best.d)) best = { q: q, x: x, f: f, fc: fc, d: d }; }); });   /* the nearest colour that meets the floor; the best lift where none does */
    if (!best || best.f <= bad.f + 1e-9) break; V[best.q] = best.x; }
  const under = PAIRS.map(pr => ({ a: pr[0], b: pr[1], normal: +dK(V[pr[0]], V[pr[1]]).toFixed(1), cvd: +Math.min(dK(V[pr[0]], V[pr[1]]), cvdOnly(V[pr[0]], V[pr[1]])).toFixed(1) })).filter(z => z.normal < FLOOR.normal || z.cvd < FLOOR.cvd);
  const grp = (a, bs) => { let nn = Infinity, cc = Infinity; bs.forEach(b => { nn = Math.min(nn, dK(V[a], V[b])); cc = Math.min(cc, dK(V[a], V[b]), cvdOnly(V[a], V[b])); }); return { normal: +nn.toFixed(1), cvd: +cc.toFixed(1) }; };
  const recording = {}; recIds.forEach((id, i) => recording[id] = V[ids[i]]);
  const changed = Object.keys(V).filter(q => V[q] !== start[q]).map(q => q + ' ' + start[q] + ' -> ' + V[q]);
  return { roles: { chosen: V.ink, recording: recording, simulations: V.sim, bursts: V.burst, subregion: subs.map(q => V[q]), window: V.window, flagged: V.flag, selection: V.ink, hover: V.hover },
    measures: { floor: FLOOR, flaggedVsEveryRole: grp('flag', others), simulationsVsTheirs: grp('sim', ['ink', 'window', 'hover', 'burst'].concat(ids)), burstsVsTheirs: grp('burst', ['ink', 'window', 'hover'].concat(subs)),
      recordings: measure(ids.map(q => V[q]), p.surface), subregions: measure(subs.map(q => V[q]), p.surface), underFloor: under, rePicked: changed } }; }
function build() {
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
  // roles (D-246 U10; the floor of 2026-12-02): one colour per role, solved by rolesFor() below
  const R = rolesFor(p, nine, cat), roles = R.roles, rm = R.measures;
  out.palettes[k] = { dark: !!p.dark, surface: p.surface, cat: cat, measures: measures, seq: p.seq1, div: p.div, roles: roles, roleMeasures: rm };
});
return out; }
if (require.main === module) { const out = build();
fs.writeFileSync(__dirname + '/kit_colors.json', JSON.stringify(out, null, 1) + '\n');
Object.keys(out.palettes).forEach(k => { const q = out.palettes[k];
  console.log(k + ' roles: ' + JSON.stringify(q.roleMeasures));
  console.log(k + ': ' + Object.keys(q.measures).map(n => n + ' ' + q.measures[n].minPair + '/' + q.measures[n].minPairCvd + ' c' + q.measures[n].minContrast).join(' | ')); });
}
if (typeof module !== 'undefined') module.exports = { build: build, dK: dK, worst: worst, cvdOnly: cvdOnly, FLOOR: FLOOR };
