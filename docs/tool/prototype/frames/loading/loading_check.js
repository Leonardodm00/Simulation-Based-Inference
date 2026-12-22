// loading_check.js -- the node check of the waves module (waves.js) and of the opening's demo frame (contract V18,
// D-249).  Run after gen_loading.py:  node loading_check.js [dir]   (default /home/claude/work/frames_d232/load2)
// The logo's points are taken by the demo's own code (its component, compiled here with a stand-in for the page).
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const DIR = process.argv[2] || '/home/claude/work/frames_d232/load2';
const HERE = __dirname, PAL = JSON.parse(fs.readFileSync(path.join(HERE, '..', 'shared', 'palettes.json'), 'utf8'));
let fails = 0, passes = 0;
const ok = (c, m) => { if (c) { passes++; console.log('ok   ' + m); } else { fails++; console.log('FAIL ' + m); } };
const info = (m) => console.log('  ' + m);
const W = require('./waves.js'); W.palettes = PAL.palettes;
const WV = W.WAVES;

// ------------------------------------------------------------------ the demo's component, for the logo's points
const demoSrc = fs.readFileSync(path.join(DIR, 'Opening-Demo.dc.html'), 'utf8');
const script = /<script type="text\/x-dc" data-dc-script data-props='[^']*'>([\s\S]*)<\/script>/.exec(demoSrc)[1];
function demoPoints(w, h, palette, calm) {      // the logo canvas centred as on the page: side min(520, 72 vmin), 33 px above the centre
  const S = Math.min(520, 0.72 * Math.min(w, h + 52)), cx = w / 2, cy = h / 2 - 33, rect = (x, y, ww, hh) => ({ left: x, top: y, width: ww, height: hh });
  const sb = { Math, JSON, Date, Float64Array, Int32Array, Uint8Array, Uint16Array, Array, Object, String, Number, Error, Promise, console };
  vm.createContext(sb); const C = vm.runInContext('class DCLogic {}\n' + script + '\n;Component', sb), c = new C();
  c.props = { palette, motion: !calm }; c.state = null;
  c._lcv = { getBoundingClientRect: () => rect(cx - S / 2, cy - S / 2, S, S) }; c._bg = { getBoundingClientRect: () => rect(0, 0, w, h) };
  return Object.assign(c._points(), { word: { x: cx, y: cy + S / 2 + 18 + 24, r: 117 * 0.55 } });
}

// ------------------------------------------------------------------ A. the module and the demo
console.log('A. one global, one file; the demo frame');
for (const f of ['waves.js', 'opening.js', 'gen_loading.py', 'loading_check.js']) { const t = fs.readFileSync(path.join(HERE, f), 'utf8'); ok(/^[\x00-\x7f]*$/.test(t) && t.indexOf('\r') < 0, f + ' is ASCII, LF'); }
{ const src = fs.readFileSync(path.join(HERE, 'waves.js'), 'utf8'), sb = { Math, Date, Float64Array, Int32Array, Uint8Array, Uint16Array, Array, Object, String, Number, Error, Promise, JSON };
  vm.createContext(sb); const before = Object.keys(sb); vm.runInContext(src, sb); const added = Object.keys(sb).filter((k) => before.indexOf(k) < 0);
  ok(added.length === 1 && added[0] === 'Waves', 'waves.js defines one global, Waves (added: ' + added.join(', ') + ')'); }
// block 97: the opening itself, one script for the frame and for the application; the demo plays the logo by the same player
{ const src = fs.readFileSync(path.join(HERE, 'opening.js'), 'utf8'), sb = { Math, Date, Float64Array, Array, Object, String, Number, Error, Promise, JSON }; vm.createContext(sb); const before = Object.keys(sb); vm.runInContext(src, sb);
  const added = Object.keys(sb).filter((k) => before.indexOf(k) < 0), O = sb.Opening; ok(added.length === 1 && added[0] === 'Opening', 'opening.js defines one global, Opening (added: ' + added.join(', ') + ')');
  const S = O.SEQ; ok(S.T_ABS === 12.2 && S.TRAVEL === 8000 && S.WORD === 1 && S.PAGE_LEAD === 0.3 && S.PAGE_IN === 1 && S.FOCUS_MS === 1000 && S.TRAVEL === WV.TRAVEL_DEFAULT, 'the opening\'s sequence is the one approved (D-249, D-282)');
  const m = src.split('//<LOGO_METHODS>\n')[1].split('//</LOGO_METHODS>')[0].trim(); ok(demoSrc.indexOf(m) > 0, 'the demo\'s logo player is opening.js\'s, unchanged'); }
ok(/^[\x00-\x7f]*$/.test(demoSrc), 'Opening-Demo.dc.html is ASCII');
ok((demoSrc.match(/<canvas /g) || []).length === 2 && /<canvas id="page-bg"/.test(demoSrc), 'the demo has ONE background canvas (page-bg) and the logo\'s canvas');
const comp = script.split('class Component')[1];
ok((comp.match(/Waves\.mount\(/g) || []).length === 1 && /if \(!this\._w\) \{ this\._w = Waves\.mount/.test(comp), 'the background is mounted once and never remounted by the sequence');
ok(!/setQuiet\(\[\]\)|quiet: \[/.test(script.split('class Component')[1].replace(/const q = \[Waves\.logoQuiet/, '')), 'the demo sets no quiet zone but the logo\'s region (and the word under it)');

// ------------------------------------------------------------------ the scenario on three canvases
const sizes = [[1440, 848], [1360, 1308], [1750, 1193]];
for (const [w, h] of sizes) {
  console.log('B. ' + w + ' x ' + h + ': the absorption');
  const L = demoPoints(w, h, 'rose', false), D = W.init(W.gridOf(w, h));
  const zone = W.calibrate(W.logoQuiet(L.cx, L.cy, L.S, L.pts.length), D, WV.ABSORB.T_CAL, w, h, L.pts.length), quiet = [zone, L.word];
  const t1 = Date.now(), plan = W.planAbsorb(L.pts, 12.2, { D, w, h, quiet, fade: 0 }, false), ms = Date.now() - t1;
  const N = plan.N, set = new Set(Array.from(plan.dot));
  ok(N === 512 && set.size === N && Array.from(plan.dot2pt).filter((x) => x >= 0).length === N, 'one-to-one: ' + N + ' points onto ' + set.size + ' distinct dots');
  info('holes (deficit) ' + plan.holes + ' candidates, keep ' + zone.keep.toFixed(3) + ', pool ' + plan.pool + ', assignment ' + ms + ' ms, duration ' + (plan.end - plan.start).toFixed(2) + ' s');
  ok(plan.end - plan.start >= 2 && plan.end - plan.start <= 3.5, 'the absorption lasts ' + (plan.end - plan.start).toFixed(2) + ' s (2 to 3.5)');
  const st = (ts) => { const ab = W.absorbAt(plan, ts); ab.D_cs = D.cs; return { ab, s: W.state(D, ts, w, h, quiet, 0, null, ab) }; };
  const T = W.colourTable(PAL.palettes.rose, 'dark', 'A', 'rose').colours;
  // the points' start: at the logo's place
  { const a = st(12.2), pts = W.pointsAt(a.ab, a.s, T); let d = 0; pts.forEach((p) => { d = Math.max(d, Math.hypot(p.x - L.pts[p.i].x, p.y - L.pts[p.i].y)); });
    ok(pts.length === N && d < 1e-9, 'at the start every point is where the logo drew it'); }
  // landing: just before, the point is its dot; just after, the dot is drawn as the point was
  { let dp = 0, dr = 0, dc = 0, da = 0, n0 = 0;
    for (let i = 0; i < N; i += 7) { const tl = plan.t0[i] + plan.du[i], a = st(tl - 1e-4), b = st(tl + 1e-4), n = plan.dot[i];
      const p = W.pointsAt(a.ab, a.s, T).find((q) => q.i === i); if (!p) continue; n0++;
      dp = Math.max(dp, Math.hypot(p.x - a.s.x[n], p.y - a.s.y[n])); dr = Math.max(dr, Math.abs(p.r - a.s.r[n]));
      const c = W.hexRgb(T[D.cs[n]]); dc = Math.max(dc, Math.abs(p.rgb[0] - c[0]), Math.abs(p.rgb[1] - c[1]), Math.abs(p.rgb[2] - c[2]));
      da = Math.max(da, Math.abs(p.alpha - b.s.a[n]), Math.abs(a.s.a[n])); }
    ok(n0 > 60 && dp < 0.05 && dr < 0.01 && dc < 0.5 && da < 0.01, 'at landing (' + n0 + ' points): position ' + dp.toFixed(3) + ' px, size ' + dr.toFixed(4) + ' px, colour ' + dc.toFixed(2) + '/255, opacity ' + da.toFixed(4) + ' from their dots'); }
  { let bad = 0; for (let i = 0; i < N; i += 5) { const tl = plan.t0[i] + plan.du[i]; for (const dt of [0.01, 0.5, 2]) { const b = st(tl + dt), n = plan.dot[i];
      if (W.pointsAt(b.ab, b.s, T).some((q) => q.i === i) || Math.abs(b.s.a[n] - b.s.ad[n]) > 1e-12) bad++; } }
    ok(bad === 0, 'from its landing on a point IS its dot (no point drawn, the dot at its full opacity)'); }
  // after the absorption: the wave whole, the same as a run without the logo, no quiet zone
  { let dmax = 0; for (const ts of [plan.end + 0.001, plan.end + 3, plan.end + 60]) { const a = st(ts).s, b = W.state(D, ts, w, h, null, 0, null, null);
      for (let n = 0; n < D.N; n++) dmax = Math.max(dmax, Math.abs(a.a[n] - b.a[n]), Math.abs(a.x[n] - b.x[n]), Math.abs(a.r[n] - b.r[n]), Math.abs(a.a[n] - a.af[n])); }
    ok(dmax === 0, 'after the absorption every dot equals the run without the logo, and no dot is quieted (max diff ' + dmax + ')'); }
  // continuity of every dot's opacity (with its point's, for the assigned holes) at 30 frames per second
  if (w === 1440) { let jump = 0, at = 0;
    for (let ts = 11.9; ts < plan.end + 0.3; ts += 1 / 30) { const a = st(ts), b = st(ts + 1 / 30), pa = W.pointsAt(a.ab, a.s, T), pb = W.pointsAt(b.ab, b.s, T), ma = {}, mb = {};
      // before the start the logo's canvas draws the points (the same pixels): their opacity counts there
      const logoA = (tt, m) => { if (tt < plan.start) L.pts.forEach((p, i) => { m[plan.dot[i]] = p.alpha; }); };
      logoA(ts, ma); logoA(ts + 1 / 30, mb);
      pa.forEach((q) => { ma[plan.dot[q.i]] = q.alpha; }); pb.forEach((q) => { mb[plan.dot[q.i]] = q.alpha; });
      for (let n = 0; n < D.N; n++) { if (b.s.x[n] < 0 || b.s.x[n] > w || b.s.y[n] < 0 || b.s.y[n] > h) continue;
        const va = a.s.a[n] + (ma[n] || 0), vb = b.s.a[n] + (mb[n] || 0), d = Math.abs(vb - va); if (d > jump) { jump = d; at = ts; } } }
    ok(jump < 0.12, 'every dot\'s opacity (its point\'s included) changes by at most ' + jump.toFixed(3) + ' per frame over the sequence (at ' + at.toFixed(2) + ' s)'); }
  // the points' speeds: no stop together, none too fast
  { let vmax = 0; const sp = [];
    for (let ts = 12.2; ts < plan.end; ts += 0.25) { const a = st(ts), b = st(ts + 1 / 30), pa = W.pointsAt(a.ab, a.s, T), pb = {}; W.pointsAt(b.ab, b.s, T).forEach((q) => { pb[q.i] = q; });
      pa.forEach((q) => { const r = pb[q.i]; if (!r) return; const v = Math.hypot(r.x - q.x, r.y - q.y) * 30; vmax = Math.max(vmax, v); sp.push(v); }); }
    sp.sort((a, b) => a - b); info('points\' speeds (px/s): median ' + sp[sp.length >> 1].toFixed(0) + ', 95th percentile ' + sp[Math.floor(0.95 * sp.length)].toFixed(0) + ', max ' + vmax.toFixed(0));
    const ends = Array.from(plan.t0).map((t, i) => t + plan.du[i]).sort((a, b) => a - b), gaps = []; for (let i = 1; i < ends.length; i++) gaps.push(ends[i] - ends[i - 1]);
    ok(vmax < 400 && ends[ends.length - 1] - ends[0] > 1.0, 'landings spread over ' + (ends[ends.length - 1] - ends[0]).toFixed(2) + ' s; the fastest point ' + vmax.toFixed(0) + ' px/s'); }
  // the holes filled: the deficit of the region before, and after
  { const a = st(12.2).s, b = st(plan.end).s; let d0 = 0, d1 = 0; for (let n = 0; n < D.N; n++) { d0 += a.af[n] - a.a[n]; d1 += b.af[n] - b.a[n]; }
    info('the logo\'s region takes ' + d0.toFixed(0) + ' dots of opacity before, ' + d1.toFixed(3) + ' after'); ok(d1 === 0, 'the quiet region is closed at the end'); }
}

// ------------------------------------------------------------------ G. the assembly (D-280): the logo's points become the wave
for (const [w, h] of sizes) {
  console.log('G. ' + w + ' x ' + h + ': the assembly (no waves before; the points rearrange into the pattern)');
  const L = demoPoints(w, h, 'rose', false), D = W.init(W.gridOf(w, h)), T = W.colourTable(PAL.palettes.rose, 'dark', 'A', 'rose').colours;
  const t1 = Date.now(), plan = W.planAssemble(L.pts, 12.2, { D, w, h, quiet: [], fade: 0 }, false), ms = Date.now() - t1, N = plan.N;
  const st = (ts) => { const ab = W.absorbAt(plan, ts); ab.D_cs = D.cs; return { ab, s: W.state(D, ts, w, h, null, 0, null, ab) }; };
  ok(plan.assemble && N === 512 && new Set(Array.from(plan.dot)).size === N, 'one-to-one: ' + N + ' points onto distinct dots (plan ' + ms + ' ms, ' + (plan.end - plan.start).toFixed(2) + ' s)');
  ok(plan.end - plan.start >= 2.5 && plan.end - plan.start <= 5, 'the assembly lasts ' + (plan.end - plan.start).toFixed(2) + ' s (2.5 to 5)');
  { const s0 = W.state(D, 5, w, h, null, 0, null, null, true); let any = 0; for (let n = 0; n < D.N; n++) if (s0.a[n] > 0) any++;
    const a = st(12.2 - 1e-6).s; let bef = 0; for (let n = 0; n < D.N; n++) if (a.a[n] > 0) bef++;
    ok(any === 0 && bef === 0, 'no dot of the waves is drawn before the points leave (hidden: ' + any + ', planned, before the start: ' + bef + ')'); }
  { const a = st(12.2 + WV.ABSORB.T_ASSIGN).s, xs = Array.from(plan.dot).map((n) => a.x[n]), ys = Array.from(plan.dot).map((n) => a.y[n]);
    const bw = Math.max(...xs) - Math.min(...xs), bh = Math.max(...ys) - Math.min(...ys);
    ok(bw > 0.6 * w && bh > 0.4 * h, 'the points land over the whole wave, not where the logo was (their landings span ' + Math.round(bw) + ' x ' + Math.round(bh) + ' px)'); }
  { const a = st(12.2), pts = W.pointsAt(a.ab, a.s, T); let d = 0; pts.forEach((p) => { d = Math.max(d, Math.hypot(p.x - L.pts[p.i].x, p.y - L.pts[p.i].y)); });
    ok(pts.length === N && d < 1e-9, 'at the start every point is where the logo drew it'); }
  { let dp = 0, dr = 0, dc = 0, da = 0, n0 = 0;
    for (let i = 0; i < N; i += 7) { const tl = plan.t0[i] + plan.du[i], a = st(tl - 1e-4), b = st(tl + 1e-4), n = plan.dot[i];
      const p = W.pointsAt(a.ab, a.s, T).find((q) => q.i === i); if (!p) continue; n0++;
      dp = Math.max(dp, Math.hypot(p.x - a.s.x[n], p.y - a.s.y[n])); dr = Math.max(dr, Math.abs(p.r - a.s.r[n]));
      const c = W.hexRgb(T[D.cs[n]]); dc = Math.max(dc, Math.abs(p.rgb[0] - c[0]), Math.abs(p.rgb[1] - c[1]), Math.abs(p.rgb[2] - c[2]));
      da = Math.max(da, Math.abs(p.alpha - b.s.a[n]), Math.abs(a.s.a[n])); }
    ok(n0 > 60 && dp < 0.05 && dr < 0.01 && dc < 0.5 && da < 0.01, 'at landing (' + n0 + ' points) a point becomes its dot: position ' + dp.toFixed(3) + ' px, size ' + dr.toFixed(4) + ', colour ' + dc.toFixed(2) + ', opacity ' + da.toFixed(4)); }
  { let lost = 0; for (let ts = 12.2; ts < plan.end + 0.2; ts += 0.1) { const a = st(ts), fl = {}; W.pointsAt(a.ab, a.s, T).forEach((q) => { fl[q.i] = q.alpha; });
      for (let i = 0; i < N; i++) if (!(fl[i] > 0) && !(a.s.a[plan.dot[i]] > 0)) lost++; }
    ok(lost === 0, 'no point of the logo disappears: at every instant each is drawn, flying or as its dot (' + lost + ' misses)'); }
  { let dmax = 0; for (const ts of [plan.end + 0.001, plan.end + 3, plan.end + 60]) { const a = st(ts).s, b = W.state(D, ts, w, h, null, 0, null, null);
      for (let n = 0; n < D.N; n++) dmax = Math.max(dmax, Math.abs(a.a[n] - b.a[n]), Math.abs(a.x[n] - b.x[n])); }
    ok(dmax === 0, 'at the end the whole pattern stands: every dot equals the wave alone (max diff ' + dmax + ')'); }
  if (w === 1440) { let jump = 0, at = 0;
    for (let ts = 12.1; ts < plan.end + 0.3; ts += 1 / 30) { const a = st(ts), b = st(ts + 1 / 30), ma = {}, mb = {};
      const logoA = (tt, m) => { if (tt < plan.start) L.pts.forEach((p, i) => { m[plan.dot[i]] = p.alpha; }); };
      logoA(ts, ma); logoA(ts + 1 / 30, mb);
      W.pointsAt(a.ab, a.s, T).forEach((q) => { ma[plan.dot[q.i]] = 0; }); W.pointsAt(b.ab, b.s, T).forEach((q) => { mb[plan.dot[q.i]] = 0; });
      for (let n = 0; n < D.N; n++) { if (plan.dot2pt[n] >= 0 || b.s.x[n] < 0 || b.s.x[n] > w || b.s.y[n] < 0 || b.s.y[n] > h) continue;
        const d = Math.abs(b.s.a[n] - a.s.a[n]); if (d > jump) { jump = d; at = ts; } } }
    ok(jump < 0.12, 'the other dots fade in smoothly around the arrivals: at most ' + jump.toFixed(3) + ' of opacity per frame (at ' + at.toFixed(2) + ' s)'); }
  { let vmax = 0; const sp = [];
    for (let ts = 12.2; ts < plan.end; ts += 0.25) { const a = st(ts), b = st(ts + 1 / 30), pb = {}; W.pointsAt(b.ab, b.s, T).forEach((q) => { pb[q.i] = q; });
      W.pointsAt(a.ab, a.s, T).forEach((q) => { const r = pb[q.i]; if (!r) return; const v = Math.hypot(r.x - q.x, r.y - q.y) * 30; vmax = Math.max(vmax, v); sp.push(v); }); }
    sp.sort((a, b) => a - b); info('points\' speeds (px/s): median ' + sp[sp.length >> 1].toFixed(0) + ', 95th percentile ' + sp[Math.floor(0.95 * sp.length)].toFixed(0) + ', max ' + vmax.toFixed(0));
    ok(vmax < 1600, 'the fastest point ' + vmax.toFixed(0) + ' px/s (under 1600)'); }
}
{ const w = 1440, h = 848, L = demoPoints(w, h, 'forest', true), D = W.init(W.gridOf(w, h)), plan = W.planAssemble(L.pts, 12.2, { D, w, h, quiet: [], fade: 0 }, true), T = W.colourTable(PAL.palettes.forest, 'light', 'A', 'forest').colours;
  let moved = 0, mono = true, prev = -1;
  for (let ts = 12.2; ts <= plan.end + 0.05; ts += 0.1) { const ab = W.absorbAt(plan, ts); ab.D_cs = D.cs; const s = W.state(D, WV.T_STILL, w, h, null, 0, null, ab);
    W.pointsAt(ab, s, T).forEach((q) => { moved = Math.max(moved, Math.hypot(q.x - L.pts[q.i].x, q.y - L.pts[q.i].y)); });
    let sum = 0; for (let n = 0; n < D.N; n += 11) sum += s.a[n]; if (sum < prev - 1e-9) mono = false; prev = sum; }
  ok(plan.calm && moved === 0 && mono && Math.abs(plan.end - plan.start - WV.ABSORB.FADE) < 1e-9, 'motion off: the points fade out in place while the wave fades in, over ' + WV.ABSORB.FADE + ' s'); }

// ------------------------------------------------------------------ G2. D-281: the two ways (every dot travels from a logo point)
for (const way of ['concealed', 'source']) for (const [w, h] of sizes) {
  console.log('G2. ' + way + ', ' + w + ' x ' + h);
  const L = demoPoints(w, h, 'rose', false), D = W.init(W.gridOf(w, h)), T = W.colourTable(PAL.palettes.rose, 'dark', 'A', 'rose').colours;
  const t1 = Date.now(), P = W.planAssemble(L.pts, 12.2, { D, w, h, quiet: [], fade: 0 }, false, way), ms = Date.now() - t1, N = P.N;
  const st = (ts) => { const ab = W.absorbAt(P, ts); ab.D_cs = D.cs; return { ab, s: W.state(D, ts, w, h, null, 0, null, ab) }; };
  const trav = []; for (let n = 0; n < D.N; n++) if (P.src[n] >= 0) trav.push(n);
  ok(P.way === way && new Set(Array.from(P.dot)).size === N && trav.length === P.travelling, way + ': ' + N + ' points onto distinct dots, ' + P.travelling + ' other dots travel from them (of ' + D.N + ' in the grid; plan ' + ms + ' ms)');
  ok(P.end - P.start <= 4.6, way + ': the rearrangement lasts ' + (P.end - P.start).toFixed(2) + ' s (about 4, at most 4.6)');
  { const a = st(12.2 - 1e-6).s; let bef = 0; for (let n = 0; n < D.N; n++) if (a.a[n] > 0) bef++; ok(bef === 0, way + ': nothing of the waves drawn before the start (' + bef + ')'); }
  { let early = 0; for (let ts = 12.2; ts < P.end; ts += 0.2) { const a = st(ts).s; for (const n of trav) if (ts <= P.te[n] && a.a[n] > 0) early++; }
    ok(early === 0, way + ': no wave dot is drawn before it leaves its point (' + early + ' drawn early)'); }
  { let dmax = 0, amax = 0, cnt = 0, o = [0, 0, 0];
    for (let k = 0; k < trav.length; k += 37) { const n = trav[k], s = P.src[n], tq = P.te[n] + 1e-7, a = st(tq);
      const pts = W.pointsAt(a.ab, a.s, T), p = pts.find((q) => q.i === s), px = p ? p.x : a.s.x[P.dot[s]], py = p ? p.y : a.s.y[P.dot[s]];
      dmax = Math.max(dmax, Math.hypot(a.s.x[n] - px, a.s.y[n] - py)); amax = Math.max(amax, a.s.a[n]); cnt++; }
    ok(dmax < 0.05 && amax < 1e-6, way + ': at its leaving (' + cnt + ' dots sampled) each dot stands on its logo point (within ' + dmax.toFixed(4) + ' px), still invisible (opacity ' + amax.toExponential(1) + ')'); }
  { let lost = 0; for (let ts = 12.2; ts < P.end + 0.2; ts += 0.1) { const a = st(ts), fl = {}; W.pointsAt(a.ab, a.s, T).forEach((q) => { fl[q.i] = q.alpha; });
      for (let i = 0; i < N; i++) if (!(fl[i] > 0) && !(a.s.a[P.dot[i]] > 0)) lost++; }
    ok(lost === 0, way + ': no logo point lost (' + lost + ')'); }
  { let dmax = 0; for (const ts of [P.end + 0.001, P.end + 3]) { const a = st(ts).s, b = W.state(D, ts, w, h, null, 0, null, null);
      for (let n = 0; n < D.N; n++) dmax = Math.max(dmax, Math.abs(a.a[n] - b.a[n]), Math.abs(a.x[n] - b.x[n]), Math.abs(a.r[n] - b.r[n])); }
    ok(dmax === 0, way + ': at the end the pattern equals the wave alone (max diff ' + dmax + ')'); }
  if (w === 1440) { let ja = 0, jp = 0, at = 0;
    for (let ts = 12.2; ts < P.end + 0.1; ts += 1 / 30) { const a = st(ts).s, b = st(ts + 1 / 30).s;
      for (let k = 0; k < trav.length; k += 3) { const n = trav[k]; if (!(b.a[n] > 0) && !(a.a[n] > 0)) continue; const da = Math.abs(b.a[n] - a.a[n]), dp = Math.hypot(b.x[n] - a.x[n], b.y[n] - a.y[n]);
        if (da > ja) { ja = da; at = ts; } if (a.a[n] > 0 && b.a[n] > 0) jp = Math.max(jp, dp); } }   // a position counts once the dot is drawn (before, it is hidden at its point)
    ok(ja < 0.12, way + ': continuity: a dot\'s opacity changes by at most ' + ja.toFixed(3) + ' per frame (at ' + at.toFixed(2) + ' s); the largest step of a travelling dot ' + jp.toFixed(1) + ' px per frame'); }
  { const tm = (P.start + P.end) / 2, a = W.absorbAt(P, tm); a.D_cs = D.cs; let buf = null; const t2 = Date.now(); for (let k = 0; k < 10; k++) buf = W.state(D, tm, w, h, null, 0, buf, a); const per = (Date.now() - t2) / 10;
    let drawn = 0; for (let n = 0; n < D.N; n++) if (buf.a[n] > 0) drawn++;
    info(way + ' ' + w + ' x ' + h + ': a frame of the travelling phase computes ' + D.N + ' dots (' + P.travelling + ' travelling, ' + drawn + ' drawn at mid-way) in ' + per.toFixed(1) + ' ms (positions, not the drawing)'); }
}
{ const w = 1440, h = 848, L = demoPoints(w, h, 'forest', true), D = W.init(W.gridOf(w, h));
  for (const way of ['concealed', 'source']) { const P = W.planAssemble(L.pts, 12.2, { D, w, h, quiet: [], fade: 0 }, true, way); let moved = 0, mono = true, prev = -1;
    for (let ts = 12.2; ts <= P.end + 0.05; ts += 0.1) { const ab = W.absorbAt(P, ts); ab.D_cs = D.cs; const s = W.state(D, WV.T_STILL, w, h, null, 0, null, ab), s0 = W.state(D, WV.T_STILL, w, h, null, 0, null, null);
      for (let n = 0; n < D.N; n += 13) moved = Math.max(moved, Math.abs(s.x[n] - s0.x[n]));
      let sum = 0; for (let n = 0; n < D.N; n += 11) sum += s.a[n]; if (sum < prev - 1e-9) mono = false; prev = sum; }
    ok(P.calm && moved === 0 && mono, way + ', motion off: nothing travels; the logo\'s points fade out in place while the still wave fades in, over ' + WV.ABSORB.FADE + ' s'); } }

// ------------------------------------------------------------------ G3. D-282: way 2 with fewer travellers; the rest under the blur
for (const [w, h] of sizes) for (const TN of (w === 1440 ? [8000, 4000, 12000] : [8000])) {
  console.log('G3. source, travel ' + TN + ', ' + w + ' x ' + h);
  const L = demoPoints(w, h, 'rose', false), D = W.init(W.gridOf(w, h)), T = W.colourTable(PAL.palettes.rose, 'dark', 'A', 'rose').colours;
  const P = W.planAssemble(L.pts, 12.2, { D, w, h, quiet: [], fade: 0 }, false, 'source', TN), N = P.N;
  // the page's rack of focus: from plan.end - 0.3 over 1 s, minimum-jerk; the veil of a dark ground
  const f = W.focusFor(false, w), F = { b0: 0, v0: 0, b1: f.blur, v1: f.veil, t0: P.end - 0.3, dur: 1 }, fu = (ts) => W.focusAt(F, ts).u;
  const st = (ts) => { const ab = W.absorbAt(P, ts, fu(ts)); ab.D_cs = D.cs; return { ab, s: W.state(D, ts, w, h, null, 0, null, ab) }; };
  const trav = new Set(); for (let n = 0; n < D.N; n++) if (P.src[n] >= 0) trav.add(n); P.dot.forEach((n) => trav.add(n));
  ok(P.limited && trav.size === TN, 'source: ' + trav.size + ' dots travel (' + N + ' logo points and ' + P.travelling + ' emitted), of ' + D.N);
  { // evenness: the travellers' landing places cover the drawn wave: share of 60 px cells holding wave dots that hold a traveller
    const a = W.state(D, P.end, w, h, null, 0, null, null), cell = {}, tc = {}; for (let n = 0; n < D.N; n++) { if (!(a.a[n] > 0.25) || a.x[n] < 0 || a.y[n] < 0 || a.x[n] > w || a.y[n] > h) continue;
      const k = Math.floor(a.x[n] / 60) + ',' + Math.floor(a.y[n] / 60); cell[k] = 1; if (trav.has(n)) tc[k] = 1; }
    const nc = Object.keys(cell).length, nt = Object.keys(tc).length; ok(nt / nc > 0.9, 'source ' + TN + ': the travellers land spread over the wave: ' + nt + ' of ' + nc + ' 60-px cells of the drawn wave hold one (' + (100 * nt / nc).toFixed(0) + ' %)'); }
  { let bad = 0; for (let ts = 12.2; ts < F.t0; ts += 0.1) { const a = st(ts).s; for (let n = 0; n < D.N; n++) if (a.a[n] > 0 && !trav.has(n)) bad++; }
    ok(bad === 0, 'source ' + TN + ': before the blur starts only logo points and emitted travellers are drawn (' + bad + ' others)'); }
  { let lost = 0; for (let ts = 12.2; ts < P.end + 0.2; ts += 0.1) { const a = st(ts), fl = {}; W.pointsAt(a.ab, a.s, T).forEach((q) => { fl[q.i] = q.alpha; });
      for (let i = 0; i < N; i++) if (!(fl[i] > 0) && !(a.s.a[P.dot[i]] > 0)) lost++; } ok(lost === 0, 'source ' + TN + ': no logo point lost (' + lost + ')'); }
  { let dmax = 0; for (const ts of [F.t0 + F.dur + 0.001, F.t0 + F.dur + 3]) { const a = st(ts).s, b = W.state(D, ts, w, h, null, 0, null, null);
      for (let n = 0; n < D.N; n++) dmax = Math.max(dmax, Math.abs(a.a[n] - b.a[n]), Math.abs(a.x[n] - b.x[n]), Math.abs(a.r[n] - b.r[n])); }
    ok(dmax === 0, 'source ' + TN + ': once the blur is in place the pattern equals the wave alone (max diff ' + dmax + ')'); }
  { let step = 0, at = 0; for (let ts = F.t0 - 0.05; ts < F.t0 + F.dur + 0.05; ts += 1 / 30) { const a = st(ts).s, b = st(ts + 1 / 30).s;
      for (let n = 0; n < D.N; n += 2) { if (trav.has(n)) continue; const d = Math.abs(b.a[n] - a.a[n]); if (d > step) { step = d; at = ts; } } }
    const v = W.focusAt(F, at).veil; info('source ' + TN + ': the rest comes in under the blur: largest opacity step of a dot ' + step.toFixed(3) + ' per frame (at ' + at.toFixed(2) + ' s), under a veil of ' + v.toFixed(2) + ' and a blur of ' + W.focusAt(F, at).blur.toFixed(1) + ' px: step x veil = ' + (step * v).toFixed(3) + ', step x (1 - veil), what shows through = ' + (step * (1 - v)).toFixed(3));
    ok(step < 0.12, 'source ' + TN + ': the rest comes in smoothly with the blur (largest step ' + step.toFixed(3) + ' per frame)'); }
  { const tm = (P.start + P.end) / 2, a = W.absorbAt(P, tm, 0); a.D_cs = D.cs; let buf = null; const t2 = Date.now(); for (let k = 0; k < 10; k++) buf = W.state(D, tm, w, h, null, 0, buf, a);
    info('source ' + TN + ' ' + w + ' x ' + h + ': a frame of the travelling phase ' + ((Date.now() - t2) / 10).toFixed(1) + ' ms (positions; ' + D.N + ' dots computed)'); }
}
{ const w = 1440, h = 848, L = demoPoints(w, h, 'forest', true), D = W.init(W.gridOf(w, h)), P = W.planAssemble(L.pts, 12.2, { D, w, h, quiet: [], fade: 0 }, true, 'source', 8000);
  let moved = 0; for (let ts = 12.2; ts <= P.end + 1.5; ts += 0.1) { const ab = W.absorbAt(P, ts); ab.D_cs = D.cs; const s = W.state(D, WV.T_STILL, w, h, null, 0, null, ab), s0 = W.state(D, WV.T_STILL, w, h, null, 0, null, null);
    for (let n = 0; n < D.N; n += 13) moved = Math.max(moved, Math.abs(s.x[n] - s0.x[n])); }
  ok(P.calm && moved === 0, 'source 8000, motion off: nothing travels; the points fade out in place while the travellers fade in, the rest with the blur'); }

// ------------------------------------------------------------------ C. motion off: cross-fades
console.log('C. motion off: cross-fades');
{ const w = 1440, h = 848, L = demoPoints(w, h, 'forest', true), D = W.init(W.gridOf(w, h)), quiet = [W.calibrate(W.logoQuiet(L.cx, L.cy, L.S, L.pts.length), D, WV.T_STILL, w, h, L.pts.length)];
  const plan = W.planAbsorb(L.pts, 12.2, { D, w, h, quiet, fade: 0 }, true), T = W.colourTable(PAL.palettes.forest, 'light', 'A', 'forest').colours;
  let moved = 0, wmove = 0;
  for (let ts = 12.2; ts <= plan.end; ts += 0.1) { const ab = W.absorbAt(plan, ts); ab.D_cs = D.cs; const s = W.state(D, WV.T_STILL, w, h, quiet, 0, null, ab), s0 = W.state(D, WV.T_STILL, w, h, null, 0, null, null);
    W.pointsAt(ab, s, T).forEach((q) => { moved = Math.max(moved, Math.hypot(q.x - L.pts[q.i].x, q.y - L.pts[q.i].y)); });
    for (let n = 0; n < D.N; n += 13) wmove = Math.max(wmove, Math.abs(s.x[n] - s0.x[n])); }
  ok(plan.calm && moved === 0 && wmove === 0, 'motion off: the points fade in place (no flight), the wave still'); }
{ const F = { b0: 0, v0: 0, b1: 6, v1: 0.72, t0: 15, dur: 1 }; let j = 0; for (let t = 14.9; t < 16.1; t += 1 / 30) { const a = W.focusAt(F, t), b = W.focusAt(F, t + 1 / 30); j = Math.max(j, Math.abs(b.blur - a.blur), Math.abs(b.veil - a.veil) * 10); }
  ok(j < 0.5 && W.focusAt(F, 14).blur === 0 && W.focusAt(F, 17).blur === 6, 'the rack of focus: from sharp to the blur, smooth (largest step ' + j.toFixed(3) + ')'); }

// ------------------------------------------------------------------ D. the colours (V17.2 as before)
console.log('D. the palette\'s colours');
for (const pal of PAL.order) { const P = PAL.palettes[pal], g = W.groundOf(P, 'page'), T = W.colourTable(P, g.light ? 'light' : 'dark', 'A', pal), B = W.colourTable(P, g.light ? 'light' : 'dark', 'B', pal);
  let pk = 0; T.colours.forEach((hx) => { pk = Math.max(pk, W.hexLch(hx)[1]); });
  let dl = 0; B.colours.forEach((hx, j) => { dl = Math.max(dl, Math.abs(W.hexLch(hx)[0] - W.hexLch(T.colours[j])[0] - WV.V.B_LIGHT)); });
  ok(T.anchors.every((a, i) => a.ramp === W.RAMP_ORDER[pal][i]) && dl < 0.005, pal + ': A through ' + W.RAMP_ORDER[pal].join(', ') + ' (peak chroma ' + pk.toFixed(3) + '); B lighter by ' + WV.V.B_LIGHT + ' and paler'); }

// ------------------------------------------------------------------ E. the front page's legibility: no quiet zone, blur and veil only
console.log('E. contrast of the page\'s text over the blurred waves (V18.5), ten instants');
{ const w = 1440, h = 848, D = W.init(W.gridOf(w, h));
  // the demo's names at 1440 x 900 (rendered: the circles' row at y 241..319 of the page, the names under them)
  const xs = [73, 188, 302, 417, 532, 646].map((x) => 2 * x), names = xs.map((x) => ({ x: x - 45, y: 287, w: 90, h: 18 })), head = { x: 86, y: 98, w: 112, h: 30 };
  for (const pal of PAL.order) { const P = PAL.palettes[pal], f = W.focusFor(!P.dark, w); let wn = 99, wh = 99;
    for (let k = 0; k < 10; k++) { const t = 20 + 37.3 * k, spec = { palette: pal, ground: 'page', version: 'A', w, h, quiet: [], fade: 0, D, blur: f.blur, veil: f.veil };
      names.forEach((r) => { wn = Math.min(wn, W.behind(spec, r, t, P.ink).worstRatio); }); wh = Math.min(wh, W.behind(spec, head, t, P.ink).worstRatio); }
    ok(wn >= 4.5 && wh >= 4.5, pal + ': blur ' + f.blur.toFixed(1) + ' px, veil ' + f.veil + ': the names\' worst pixel ' + wn.toFixed(2) + ':1 (target 7), the heading ' + wh.toFixed(2) + ':1 (>= 4.5)'); } }

// ------------------------------------------------------------------ F. mount: one canvas, focus, the promise, still frame
console.log('F. mount');
{ const rafs = [], win = { devicePixelRatio: 1, requestAnimationFrame: (f) => { rafs.push(f); return rafs.length; }, cancelAnimationFrame() {}, matchMedia: () => ({ matches: false }) };
  const doc = { hidden: false, addEventListener() {}, removeEventListener() {}, createElement: () => ({ getContext: () => null }) };
  global.window = win; global.document = doc;
  const log = [], ctx = { setTransform() {}, clearRect() { log.push('clear'); }, beginPath() {}, moveTo() {}, arc() {}, rect() {}, fill() {}, fillRect() { log.push('veil'); }, drawImage() {}, globalAlpha: 1, fillStyle: '', filter: 'none', globalCompositeOperation: 'source-over' };
  const cv = { width: 0, height: 0, clientWidth: 1440, clientHeight: 848, style: {}, getContext: () => ctx };
  let ts = 0; const L = demoPoints(1440, 848, 'olive', false);
  const h = W.mount(cv, { palette: 'olive', ground: 'page', version: 'A', clock: () => ts, quiet: [W.logoQuiet(L.cx, L.cy, L.S, L.pts.length)] });
  let done = null; h.absorb(L.pts, { start: 12.2 }).then((p) => { done = p; });
  h.setFocus({ blur: 0, veil: 0 }, 0, -1e9); h.setFocus(W.focusFor(false, 1440), 1000, h.plan().end - 0.3);
  const run = (t) => { ts = t; const f = rafs.shift(); if (f) f(t * 1000); };
  run(5); ok(cv.style.filter === 'none' || cv.style.filter === undefined, 'stage 1: sharp (filter ' + cv.style.filter + ')');
  { const cv2 = { width: 0, height: 0, clientWidth: 1440, clientHeight: 848, style: {}, getContext: () => ctx }, h2 = (global.window = Object.assign({}, win, { requestAnimationFrame: null }), W.mount(cv2, { palette: 'olive', hidden: true, clock: () => 5 }));
    global.window = win; h2.draw(); ok(h2.fills === 0, 'mounted hidden: nothing of the waves is drawn (' + h2.fills + ' fills)'); h2.destroy(); }
  run(h.plan().end + 0.01); run(h.plan().end + 2);
  setTimeout(() => {
    ok(done && done === h.plan(), 'absorb() resolves when the last point has landed');
    ok(/^blur\(5\.00px\)$/.test(cv.style.filter) && log.indexOf('veil') >= 0, 'stage 3: the canvas blurred (' + cv.style.filter + ') and veiled');
    h.destroy();
    console.log('\n' + passes + ' passed, ' + fails + ' failed'); process.exit(fails ? 1 : 0); }, 10);
}
