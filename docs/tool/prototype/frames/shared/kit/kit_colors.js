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
// ------------------------------------------------------------------ the roles (U10) and their floors (orchestrator, 2026-12-02, twice)
// FLOOR (15 normal / 8 the worst of protan and deutan, OKLab x 100): the flagged colour against EVERY role colour (ink,
// identities, simulations, bursts, the nine subregions, window, hover); simulations against ink, identities, bursts, window,
// hover; the recordings' identities against the simulations' RAMP over its visible range (t 0.25 to 1: a density or band of
// simulations is drawn with that ramp, from the surface to role.simulations); bursts against ink, subregions, simulations,
// window, hover. Simulations and subregions never share a picture as like marks (a band or density against dots or lines).
// NINE: the nine subregion colours are drawn as small dots and thin lines, so they are chosen as a SET: the nine colours of
// the pool (contrast 3 against the surface, chroma 0.07 up, at the floor from the flag) whose smallest pair -- scored as the
// smaller of normal / 15 and worst-CVD / 8 -- is largest (farthest-point start, then swaps until no swap raises it), then
// numbered S1..S9 by nearness to V5.1's nine. Their floor (NINE_FLOOR) is the larger of 15 / 8 and the V5.1 nine's own
// smallest pair (7.5 to 8.9 / 0.3 to 2.1); kit_check fails below it. The identities are chosen the same way (n of them), after the simulations, at the
// floor from the flag, the simulations and the ramp. Window and hover: the colour nearest to the palette's muted / accent at
// the floor from the flag. Simulations: the palette's ramp steps and accents, else the pool, farthest from ink, window,
// hover and flag. Bursts: next, farthest from those and the simulations; the nine are then chosen at the floor from them.
const FLOOR = { normal: 15, cvd: 8 }, FLAG_SUB = { normal: 20, cvd: 10 }, EXTREME = { light: 0.40, dark: 0.85, max: 1 }, BURST_GROUND = 30;   // D-274 rule 2 asked for two; one applied: with two, forest kept navy #180B96 against plum #310E4D (14.1 / 12.9, both L < 0.33) and teal #670E78 against #2D025E (14.0 / 7.7) -- README (10)
const LABS = {};
function labs(h) { let v = LABS[h]; if (!v) { v = LABS[h] = [labLin(sim(h)), labLin(sim(h, 'protan')), labLin(sim(h, 'deutan'))]; } return v; }
const dl = (p, q) => 100 * Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
function dN(x, y) { return dl(labs(x)[0], labs(y)[0]); }
function cvdOnly(x, y) { const a = labs(x), b = labs(y); return Math.min(dl(a[1], b[1]), dl(a[2], b[2])); }
function dC(x, y) { return Math.min(dN(x, y), cvdOnly(x, y)); }
function fit(x, y) { return Math.min(dN(x, y) / FLOOR.normal, dC(x, y) / FLOOR.cvd); }
function mixOk(a, b, t) { const p = labLin(hex2rgb(a).map(lin)), q = labLin(hex2rgb(b).map(lin)); return toHex(lab2lin([0, 1, 2].map(i => p[i] + (q[i] - p[i]) * t))); }
function simRamp(surface, simc) { return [0, 1, 2, 3, 4, 5, 6].map(i => mixOk(surface, simc, i / 6)); }
const RAMP_VISIBLE = [0.25, 1];
function rampSamples(R) { const out = []; for (let t = RAMP_VISIBLE[0]; t <= RAMP_VISIBLE[1] + 1e-9; t += 0.05) { const x = t * 6, i = Math.min(5, Math.floor(x)); out.push(mixOk(R[i], R[i + 1], x - i)); } return out; }
function setMin(cols) { let m = Infinity; for (let i = 0; i < cols.length; i++) for (let j = i + 1; j < cols.length; j++) m = Math.min(m, fit(cols[i], cols[j])); return m; }
function pairMins(cols) { let n = Infinity, w = Infinity, pn = '', pw = ''; for (let i = 0; i < cols.length; i++) for (let j = i + 1; j < cols.length; j++) { const a = dN(cols[i], cols[j]), b = dC(cols[i], cols[j]); if (a < n) { n = a; pn = (i + 1) + '/' + (j + 1); } if (b < w) { w = b; pw = (i + 1) + '/' + (j + 1); } } return { normal: +n.toFixed(1), cvd: +w.toFixed(1), normalPair: pn, cvdPair: pw }; }
// the n colours of `pool` whose smallest pair is largest; `near` (n colours) numbers them and seeds the start
function bestSet(pool, n, near, valid) { valid = valid || (() => true); let best = null; const seeds = near.slice(); for (let i = 0; i < 40; i++) seeds.push(pool[(i * 7919 + 13) % pool.length]); seeds.forEach(seed => { const S = bestSet1(pool, n, seed, valid); if (!S) return; const m = setMin(S); if (!best || m > best.m + 1e-9) best = { m: m, S: S }; });   // one start per colour of `near`
  const S = best.S, out = new Array(n), used = {}, pairs = []; S.forEach((x, i) => near.forEach((y, j) => pairs.push([dN(x, y), i, j]))); pairs.sort((a, b) => a[0] - b[0]);
  pairs.forEach(([d, i, j]) => { if (used['s' + i] || out[j]) return; out[j] = S[i]; used['s' + i] = 1; }); return out; }
function bestSet1(pool, n, seed, valid) { let S = [pool.slice().sort((a, b) => dN(a, seed) - dN(b, seed))[0]];
  while (S.length < n) { let best = null; pool.forEach(x => { if (S.indexOf(x) >= 0 || !valid(S.concat([x]))) return; const m = Math.min(...S.map(q => fit(q, x))); if (!best || m > best.m) best = { m: m, x: x }; }); if (!best) return null; S.push(best.x); }
  for (let pass = 0; pass < 25; pass++) { let improved = false, cur = setMin(S);
    for (let i = 0; i < n; i++) { const rest = S.filter((_, j) => j !== i), rm = setMin(rest); if (rm <= cur + 1e-9) continue; let best = null;
      pool.forEach(x => { if (S.indexOf(x) >= 0 || !valid(rest.concat([x]))) return; const m = Math.min(rm, ...rest.map(q => fit(q, x))); if (m > cur + 1e-6 && (!best || m > best.m)) best = { m: m, x: x }; });
      if (best) { S[i] = best.x; cur = best.m; improved = true; } }
    if (!improved) break; }
  return S; }
// S1..S4 the best-separated four of the set (from each other, from the inks and from the flag; the ones drawn beside the pooled
// ink line and flagged items); S5..S9 the rest in the order bestSet gave
function firstFour(nine, inks, flag) { let best = null; combos(nine.length, 4).forEach(cb => { const F = cb.map(i => nine[i]); let m = setMin(F); F.forEach(x => { inks.concat([flag]).forEach(y => { m = Math.min(m, fit(x, y)); }); });
    if (!best || m > best.m + 1e-9) best = { m: m, cb: cb }; }); return best.cb.map(i => nine[i]).concat(nine.filter((_, i) => best.cb.indexOf(i) < 0)); }
function rolesFor(p, nine0, cat, prev) {
  const recIds = [].concat(...PROJ.batches.map(b => b.recordings.map(r => r.id))), n = recIds.length, flag = p.flag, ink = p.ink;
  const all = []; for (let L = 0.26; L <= 0.94; L += 0.03) for (let h = 0; h < 360; h += 5) [0.03, 0.05, 0.07, 0.09, 0.11, 0.14, 0.17, 0.2].forEach(C => { const hr = h * Math.PI / 180, rgb = lab2lin([L, C * Math.cos(hr), C * Math.sin(hr)]); if (inGamut(rgb)) { const x = toHex(rgb); if (contrast(x, p.surface) >= 3) all.push({ x: x, C: C, L: L }); } });
  const ok = (x, ys) => ys.every(y => fit(x, y) >= 1);
  // (2026-12-12) the flag stands FLAG_SUB from every subregion (small dots beside a flagged item); the nine and the identities
  // also stand at the floor from the ink (role.chosen) and the muted ink; the nine keep inside V5.1's lightness band, never
  // near black nor near the ground
  const okFlagSub = x => dN(x, flag) >= FLAG_SUB.normal && dC(x, flag) >= FLAG_SUB.cvd, inks = [ink, p.muted];
  const grounds = [p.surface, p.ground];   // (ruling 2026-12-12) no lightness band: each of the nine at the floor from the panel's ground (and the page's)
  const v51 = pairMins(nine0), NINE_FLOOR = { normal: 11, cvd: 6 };   // (ruling 2026-12-12) the nine always carry a second cue (place, name, hover): 11 / 6 among themselves
  const nearest = (target, ys, filt) => all.filter(q => (!filt || filt(q)) && ok(q.x, ys)).map(q => q.x).sort((a, b) => dN(a, target) - dN(b, target))[0] || target;
  const win = ok(p.muted, [flag]) ? p.muted : nearest(p.muted, [flag], q => q.C <= 0.06), hov = ok(p.accent, [flag]) ? p.accent : nearest(p.accent, [flag], q => q.C >= 0.05);
  const far = (cands, ys) => cands.map(x => ({ x: x, m: Math.min(...ys.map(y => fit(x, y))) })).sort((a, b) => b.m - a.m)[0];
  const simCands = [p.seq1[3], p.seq1[4], p.seq2[3], p.seq2[4], p.seq3[3], p.seq3[4], p.accent2, p.accent3].concat(all.filter(q => q.C >= 0.05).map(q => q.x));
  const simc = far(simCands, [ink, win, hov, flag]).x, ramp = simRamp(p.surface, simc), rs = rampSamples(ramp);
  const poolId = all.filter(q => q.C >= 0.07 && ok(q.x, [flag, simc].concat(inks)) && rs.every(y => fit(q.x, y) >= 1)).map(q => q.x);
  const idNear = (prev && prev.length === n ? prev : cat[Math.max(2, Math.min(12, n))].slice(0, n));
  const ids = poolId.length >= n ? bestSet(poolId, n, idNear) : bestSet(all.filter(q => q.C >= 0.07 && ok(q.x, [flag])).map(q => q.x), n, idNear);
  // (D-274) the nine BEFORE the burst colour; at most two of the nine darker than L 0.40 on a light ground, lighter than 0.85 on a dark one
  const extreme = h => p.dark ? lch(h)[0] > EXTREME.dark : lch(h)[0] < EXTREME.light, validNine = S => S.filter(extreme).length <= EXTREME.max;
  // The burst colour must also stand 15 / 8 from each of the nine; choosing it first let it take the hues the nine needed (teal:
  // yellow, olive, green, brown). So the nine are searched for each burst colour that meets its other floors (the 12 farthest
  // from ink, window, hover, flag and simulations), and the pair (nine, burst) whose nine have the largest closest pair wins.
  const pool9 = all.filter(q => q.C >= 0.07 && okFlagSub(q.x) && ok(q.x, inks.concat(grounds))).map(q => q.x);
  const bOthers = [ink, win, hov, flag, simc], bOk = simCands.filter(x => x !== simc && ok(x, bOthers)), bList = (bOk.length ? bOk : simCands.filter(x => x !== simc)).map(x => ({ x: x, m: Math.min(...bOthers.map(y => fit(x, y))) })).sort((a, b) => b.m - a.m);
  const bTry = []; bList.forEach(q => { if (bTry.length < 12 && bTry.every(t => dN(t, q.x) >= 6)) bTry.push(q.x); });
  let pick = null; bTry.forEach(b => { const S = bestSet(pool9.filter(x => ok(x, [b])), 9, nine0, validNine); if (!S || S.some(x => !x)) return; const m = setMin(S); if (!pick || m > pick.m + 1e-9) pick = { m: m, S: S, b: b }; });
  const nineFree = bestSet(pool9, 9, nine0, validNine), nine = firstFour(pick ? pick.S : nineFree, [ink, p.muted], flag);
  // (D-277) the burst colour, chosen last against the nine as they stand: 15 / 8 from ink, window, hover, flag, simulations,
  // the palette's accent, the strong end of the time ramp (C.seq(1), what draws the trajectory) and each of the nine, and at
  // least BURST_GROUND (normal) from the panel's and the page's ground; the farthest such candidate (else the best, reported)
  const seqEnd = p.seq1[p.seq1.length - 1], bFloor = bOthers.concat([p.accent, seqEnd], nine), bGround = x => Math.min(dN(x, p.surface), dN(x, p.ground));
  const bScore = x => Math.min(Math.min(...bFloor.map(y => fit(x, y))), bGround(x) / BURST_GROUND), bAll = simCands.filter(x => x !== simc);
  const bMeet = bAll.filter(x => ok(x, bFloor) && bGround(x) >= BURST_GROUND), burst = (bMeet.length ? bMeet : bAll).map(x => ({ x: x, m: bScore(x) })).sort((a, b) => b.m - a.m)[0].x;
  const V = { ink: ink, flag: flag, window: win, hover: hov, sim: simc, burst: burst }; nine.forEach((x, i) => V['S' + (i + 1)] = x); ids.forEach((x, i) => V['I' + (i + 1)] = x);
  const subs = nine.map((_, i) => 'S' + (i + 1)), idk = ids.map((_, i) => 'I' + (i + 1)), PAIRS = [];
  Object.keys(V).filter(q => q !== 'flag').forEach(q => PAIRS.push(['flag', q]));
  ['ink', 'window', 'hover', 'burst'].concat(idk).forEach(q => PAIRS.push(['sim', q]));
  ['ink', 'window', 'hover'].concat(subs).forEach(q => PAIRS.push(['burst', q]));
  const under = PAIRS.map(pr => ({ a: pr[0], b: pr[1], normal: +dN(V[pr[0]], V[pr[1]]).toFixed(1), cvd: +dC(V[pr[0]], V[pr[1]]).toFixed(1) })).filter(z => z.normal < FLOOR.normal || z.cvd < FLOOR.cvd);
  idk.forEach(q => { const m = Math.min(...rs.map(y => fit(V[q], y))); if (m < 1) under.push({ a: q, b: 'simulations ramp', normal: +Math.min(...rs.map(y => dN(V[q], y))).toFixed(1), cvd: +Math.min(...rs.map(y => dC(V[q], y))).toFixed(1) }); });
  const vsInks = cols => ({ normal: +Math.min(...cols.map(x => Math.min(dN(x, ink), dN(x, p.muted)))).toFixed(1), cvd: +Math.min(...cols.map(x => Math.min(dC(x, ink), dC(x, p.muted)))).toFixed(1) });
  const nineVsInk = vsInks(nine), idsVsInk = vsInks(ids), flagVsNine = { normal: +Math.min(...nine.map(x => dN(x, flag))).toFixed(1), cvd: +Math.min(...nine.map(x => dC(x, flag))).toFixed(1) };
  if (nineVsInk.normal < FLOOR.normal || nineVsInk.cvd < FLOOR.cvd) under.push({ a: 'nine', b: 'ink / muted ink', normal: nineVsInk.normal, cvd: nineVsInk.cvd });
  if (idsVsInk.normal < FLOOR.normal || idsVsInk.cvd < FLOOR.cvd) under.push({ a: 'identities', b: 'ink / muted ink', normal: idsVsInk.normal, cvd: idsVsInk.cvd });
  if (flagVsNine.normal < FLAG_SUB.normal || flagVsNine.cvd < FLAG_SUB.cvd) under.push({ a: 'flag', b: 'nine', normal: flagVsNine.normal, cvd: flagVsNine.cvd });
  const nm = pairMins(nine); if (nm.normal < NINE_FLOOR.normal || nm.cvd < NINE_FLOOR.cvd) under.push({ a: 'nine', b: 'nine', normal: nm.normal, cvd: nm.cvd });
  const grp = (a, bs) => ({ normal: +Math.min(...bs.map(b => dN(V[a], V[b]))).toFixed(1), cvd: +Math.min(...bs.map(b => dC(V[a], V[b]))).toFixed(1) });
  const recording = {}; recIds.forEach((id, i) => recording[id] = ids[i]);
  return { roles: { chosen: ink, recording: recording, simulations: simc, simRamp: ramp, bursts: burst, subregion: nine, window: win, flagged: flag, selection: ink, hover: hov },
    measures: { floor: FLOOR, flagSubFloor: FLAG_SUB, extreme: Object.assign({ count: nine.filter(extreme).length }, EXTREME), nineWithoutBurstFloor: pairMins(nineFree), burstVsNine: { normal: +Math.min(...nine.map(x => dN(x, burst))).toFixed(1), cvd: +Math.min(...nine.map(x => dC(x, burst))).toFixed(1) }, burstVsAccent: { normal: +dN(burst, p.accent).toFixed(1), cvd: +dC(burst, p.accent).toFixed(1) }, burstVsRampEnd: { normal: +dN(burst, seqEnd).toFixed(1), cvd: +dC(burst, seqEnd).toFixed(1) }, burstVsGround: { normal: +bGround(burst).toFixed(1), surface: +dN(burst, p.surface).toFixed(1), ground: +dN(burst, p.ground).toFixed(1) }, burstMeetsAll: bMeet.length > 0, nineVsGround: { normal: +Math.min(...nine.map(x => Math.min(...grounds.map(g => dN(x, g))))).toFixed(1), cvd: +Math.min(...nine.map(x => Math.min(...grounds.map(g => dC(x, g))))).toFixed(1) }, firstFour: (function () { const F4 = nine.slice(0, 4), pm = pairMins(F4); return { amongThemselves: pm, vsInk: vsInks(F4), vsFlag: { normal: +Math.min(...F4.map(x => dN(x, flag))).toFixed(1), cvd: +Math.min(...F4.map(x => dC(x, flag))).toFixed(1) } }; })(), nineVsInk: nineVsInk, identitiesVsInk: idsVsInk, flagVsNine: flagVsNine, nineFloor: NINE_FLOOR, nineV51: v51, nine: nm, flaggedVsEveryRole: grp('flag', Object.keys(V).filter(q => q !== 'flag')), simulationsVsTheirs: grp('sim', ['ink', 'window', 'hover', 'burst'].concat(idk)),
      identitiesVsSimRamp: { normal: +Math.min(...ids.map(x => Math.min(...rs.map(y => dN(x, y))))).toFixed(1), cvd: +Math.min(...ids.map(x => Math.min(...rs.map(y => dC(x, y))))).toFixed(1) }, rampVisible: RAMP_VISIBLE,
      burstsVsTheirs: grp('burst', ['ink', 'window', 'hover'].concat(subs)), recordings: pairMins(ids), underFloor: under } }; }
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
  const R = rolesFor(p, nine, cat), roles = R.roles, rm = R.measures;   /* the measures: kit_colors.json roleMeasures */
  out.palettes[k] = { dark: !!p.dark, surface: p.surface, cat: cat, measures: measures, seq: p.seq1, div: p.div, roles: roles, roleMeasures: rm };
});
return out; }
if (require.main === module) { const out = build();
fs.writeFileSync(__dirname + '/kit_colors.json', JSON.stringify(out, null, 1) + '\n');
Object.keys(out.palettes).forEach(k => { const q = out.palettes[k];
  console.log(k + ' roles: ' + JSON.stringify(q.roleMeasures));
  console.log(k + ': ' + Object.keys(q.measures).map(n => n + ' ' + q.measures[n].minPair + '/' + q.measures[n].minPairCvd + ' c' + q.measures[n].minContrast).join(' | ')); });
}
if (typeof module !== 'undefined') module.exports = { build: build, dK: dK, worst: worst, cvdOnly: cvdOnly, FLOOR: FLOOR, FLAG_SUB: FLAG_SUB, EXTREME: EXTREME, BURST_GROUND: BURST_GROUND, lch: lch, rampSamples: rampSamples, pairMins: pairMins };
