// loading_check.js -- the node check of the waves module (waves.js; contract V17 amended and V16.7, D-247) and of
// its demo frame.  Run after gen_loading.py:  node loading_check.js [dir]   (default /home/claude/work/frames_d232/load)
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const DIR = process.argv[2] || '/home/claude/work/frames_d232/load';
const HERE = __dirname, PAL = JSON.parse(fs.readFileSync(path.join(HERE, '..', 'shared', 'palettes.json'), 'utf8'));
let fails = 0, passes = 0;
const ok = (c, m) => { if (c) passes++; else { fails++; console.log('FAIL ' + m); } };
const info = (m) => console.log('  ' + m);
const W = require('./waves.js'); W.palettes = PAL.palettes;
const WV = W.WAVES, BW = 1440, BH = 360;
const zones = [1, 2, 3, 4, 5, 6].map((k) => ({ x: k * 220 - 60, y: 150, r: 52 })).concat([1, 2, 3, 4, 5, 6].map((k) => ({ x: k * 220 - 60, y: 222, r: 42 })));

// ------------------------------------------------------------------ the stand-in for a canvas and a window
function recCtx() { const log = []; return { log, globalAlpha: 1, fillStyle: '#000', setTransform() {}, clearRect() { log.push(['clear']); }, beginPath() {}, moveTo() {},
  arc(x, y, r) { log.push(['arc', +x.toFixed(4), +y.toFixed(4), +r.toFixed(4)]); }, fill() { log.push(['fill', this.fillStyle, +this.globalAlpha.toFixed(6)]); } }; }
function canvas(w, h) { const ctx = recCtx(); return { width: 0, height: 0, clientWidth: w, clientHeight: h, style: {}, ctx, getContext: () => ctx }; }
function withEnv(env, f) { const keep = { window: global.window, document: global.document, Date: global.Date };
  global.window = env.window; global.document = env.document; if (env.now != null) global.Date = { now: () => env.now * 1000 };
  try { return f(); } finally { global.window = keep.window; global.document = keep.document; global.Date = keep.Date; } }
function env(o) { const e = Object.assign({ rafs: [], now: null, reduced: false }, o || {});
  e.window = { devicePixelRatio: e.dpr || 1, requestAnimationFrame: (f) => { e.rafs.push(f); return e.rafs.length; }, cancelAnimationFrame() {}, matchMedia: () => ({ matches: e.reduced }) };
  e.document = { hidden: false, addEventListener() {}, removeEventListener() {} }; return e; }

// ------------------------------------------------------------------ A. the module and the demo
console.log('A. one global, one file; the demo frame');
for (const f of ['waves.js', 'gen_loading.py', 'loading_check.js']) { const t = fs.readFileSync(path.join(HERE, f), 'utf8'); ok(/^[\x00-\x7f]*$/.test(t) && t.indexOf('\r') < 0, f + ' is ASCII, LF'); }
{ const src = fs.readFileSync(path.join(HERE, 'waves.js'), 'utf8'), sb = { Math, Date, Float64Array, Int32Array, Uint16Array, Array, Object, String, Number, Error };
  vm.createContext(sb); const before = Object.keys(sb); vm.runInContext(src, sb); const added = Object.keys(sb).filter((k) => before.indexOf(k) < 0);
  ok(added.length === 1 && added[0] === 'Waves', 'waves.js defines one global, Waves (added: ' + added.join(', ') + ')');
  const M = vm.runInContext('Waves', sb); ok(['mount', 'behind', 'state', 'init', 'gridOf'].every((k) => typeof M[k] === 'function'), 'Waves.mount, behind, state, init are functions'); }
{ const py = require('child_process').execFileSync('python3', ['-c', 'import sys; sys.path.insert(0, "' + HERE + '"); import gen_loading; sys.stdout.write(gen_loading.waves_script())']).toString();
  ok(/^var Waves = \(function/m.test(py) && /\nWaves\.palettes = \{/.test(py) && py.indexOf('module.exports') < 0, 'gen_loading.waves_script(): the script with Waves.palettes, no module line'); }
const demoSrc = fs.readFileSync(path.join(DIR, 'Waves-Demo.dc.html'), 'utf8');
ok(/^[\x00-\x7f]*$/.test(demoSrc) && /<canvas id="flow-bg"/.test(demoSrc) && (demoSrc.match(/\{\{ s\.setC \}\}/g) || []).length === 1, 'Waves-Demo.dc.html: ASCII, the canvas flow-bg, the stand-in circles');
ok(!fs.existsSync(path.join(DIR, 'Loading-A.dc.html')) || fs.statSync(path.join(DIR, 'Loading-A.dc.html')).mtimeMs < fs.statSync(path.join(DIR, 'Waves-Demo.dc.html')).mtimeMs, 'the generator no longer writes the Loading frames');

// ------------------------------------------------------------------ B. the quiet zones only dim and thin
console.log('B. the same dots whatever the quiet zones, except inside them');
{ const D = W.init(W.gridOf(BW, BH));
  for (const t of [0, 77.7, 1512.3]) {
    const a = W.state(D, t, BW, BH, null, 0, null), b = W.state(D, t, BW, BH, zones, 0, null), c = W.state(D, t, BW, BH, zones.map((z) => ({ x: z.x + 37, y: z.y - 11, r: z.r })), 0, null);
    let pos = true, outside = true, inside = 0;
    for (let n = 0; n < D.N; n++) { if (a.x[n] !== b.x[n] || a.y[n] !== b.y[n] || a.r[n] !== b.r[n] || a.x[n] !== c.x[n] || a.y[n] !== c.y[n] || a.r[n] !== c.r[n]) pos = false;
      const inZ = zones.some((z) => Math.hypot(a.x[n] - z.x, a.y[n] - z.y) < z.r * WV.QUIET.ROUT);
      if (!inZ && a.a[n] !== b.a[n]) outside = false; if (inZ && b.a[n] < a.a[n]) inside++; }
    ok(pos, 't = ' + t + ': positions and radii equal with no zones, with zones, with zones moved');
    ok(outside && inside > 100, 't = ' + t + ': opacities equal outside the zones; ' + inside + ' dots quieter inside');
  }
  let inA = 0, inN = 0; for (let t = 0; t < WV.TW; t += 157) { const a = W.state(D, t, BW, BH, null, 0, null), b = W.state(D, t, BW, BH, zones, 0, null);
    for (let n = 0; n < D.N; n++) if (zones.some((z) => Math.hypot(a.x[n] - z.x, a.y[n] - z.y) < z.r)) { inA += b.a[n]; inN += a.a[n]; } }
  info('ink kept within the zones\' radius: ' + (100 * inA / inN).toFixed(1) + '%'); ok(inA / inN < 0.08, 'within r of a zone the waves keep < 8% of their ink'); }

// ------------------------------------------------------------------ C. the fade at the canvas's edges
console.log('C. the fade to nothing at the edges');
{ const D = W.init(W.gridOf(BW, BH)), F = 80, a = W.state(D, 500, BW, BH, null, 0, null), b = W.state(D, 500, BW, BH, null, F, null); let edge = 0, beyond = true, n0 = 0;
  for (let n = 0; n < D.N; n++) { const d = Math.min(a.x[n], a.y[n], BW - a.x[n], BH - a.y[n]);
    if (d <= 0) { edge = Math.max(edge, b.a[n]); n0++; } else if (d >= F && b.a[n] !== a.a[n]) beyond = false; }
  ok(edge === 0 && n0 > 0, 'at and beyond the edge the opacity is 0 (' + n0 + ' dots there)'); ok(beyond, 'farther than ' + F + ' px from every edge the fade changes nothing'); }

// ------------------------------------------------------------------ D. the wrap and the speed
console.log('D. continuity at the wrap; slow');
{ const D = W.init(W.gridOf(BW, BH)), st = (t) => W.state(D, t, BW, BH, zones, 80, null), md = (p, q) => { let m = 0; for (const k of ['x', 'y', 'a']) for (let i = 0; i < p.N; i++) m = Math.max(m, Math.abs(p[k][i] - q[k][i])); return m; };
  ok(WV.K.every((k) => Number.isInteger(k.n) && Number.isInteger(k.m)) && Number.isInteger(WV.BEND.nb) && Number.isInteger(WV.SWAY.n), 'every motion has an integer number of cycles in TW = ' + WV.TW + ' s');
  ok(md(st(0), st(WV.TW)) < 1e-6 && md(st(123.4), st(123.4 + WV.TW)) < 1e-6, 'state(t) = state(t + TW)');
  const d = md(st(WV.TW - 0.0005), st(0.0005)); ok(d < 0.02, 'across the wrap (1 ms) dots move ' + d.toFixed(4) + ' px at most');
  const sp = []; let mx = 0, da = 0; for (let t = 3.1; t < WV.TW; t += 97.3) { const p = st(t), q = st(t + 1 / 30);
    for (let i = 0; i < D.N; i++) { if (p.a[i] < 0.05) continue; const v = Math.hypot(q.x[i] - p.x[i], q.y[i] - p.y[i]) * 30; sp.push(v); mx = Math.max(mx, v); da = Math.max(da, Math.abs(q.a[i] - p.a[i])); } }
  sp.sort((a, b) => a - b); info('dot speed in a 1440 x 360 band (px/s): median ' + sp[sp.length >> 1].toFixed(2) + ', 95th percentile ' + sp[Math.floor(0.95 * sp.length)].toFixed(2) + ', max ' + mx.toFixed(2));
  ok(sp[sp.length >> 1] < 5 && mx < 25, 'slow: median < 5 px/s, none above 25 px/s'); ok(da < 0.05, 'between two frames a dot\'s opacity changes by ' + da.toFixed(4) + ' at most: a dot fades over 20 frames or more, never pops'); }

// ------------------------------------------------------------------ E. the colours
console.log('E. the palette\'s colours (V17.2), on the page\'s own ground');
for (const pal of PAL.order) for (const ground of ['page', 'dark']) {
  const P = PAL.palettes[pal], g = W.groundOf(P, ground), T = W.colourTable(P, g.light ? 'light' : 'dark', 'A', pal), an = T.anchors, LT = g.light ? WV.V.L_LIGHT : WV.V.L_DARK;
  ok(an.every((a, i) => a.ramp === W.RAMP_ORDER[pal][i] && Math.abs(W.hueArc(a.h, W.hexLch(P[a.ramp][3])[2])) < 1e-9), pal + '/' + ground + ': the anchors are the hues of ' + W.RAMP_ORDER[pal].join(', '));
  // independent: the gamut's largest chroma by a coarse scan, then the colour on the path at that chroma
  const cmax = (L, h) => { let c = 0; for (let k = 1; k <= 400; k++) { const cc = k / 1000, x = W.lchRgb(L, cc, h), y = W.hexLch(W.rgbHex(x)); if (Math.abs(y[1] - cc) > 0.002) break; c = cc; } return c; };
  let worst = 0, peak = 0;
  T.colours.forEach((hx, j) => { const s = j / (T.colours.length - 1), k = s < 0.5 ? 0 : 1, w = s < 0.5 ? 2 * s : 2 * s - 1, p = an[k], q = an[k + 1];
    const L = p.L + (q.L - p.L) * w, h = p.h + W.hueArc(p.h, q.h) * w, C = Math.min(WV.V.C_MAX, cmax(L, h)), y = W.hexLch(hx);
    peak = Math.max(peak, y[1]); worst = Math.max(worst, Math.abs(y[0] - L) / 0.004, Math.abs(y[1] - C) / 0.006, Math.abs(W.hueArc(y[2], h)) / 2.5); });
  ok(worst <= 1, pal + '/' + ground + ': the ' + T.colours.length + ' colours lie on the OKLCH path at L ' + LT + ' (worst ' + worst.toFixed(2) + ' of tolerance); ground ' + g.hex + ', peak chroma ' + peak.toFixed(3));
  const TB = W.colourTable(P, g.light ? 'light' : 'dark', 'B', pal), TC = W.colourTable(P, g.light ? 'light' : 'dark', 'C', pal);
  ok(JSON.stringify(TC.colours) === JSON.stringify(T.colours), pal + '/' + ground + ': C has the colours of A');
  let dl = 0; TB.colours.forEach((hx, j) => { dl = Math.max(dl, Math.abs(W.hexLch(hx)[0] - W.hexLch(T.colours[j])[0] - WV.V.B_LIGHT)); }); ok(dl < 0.005, pal + '/' + ground + ': B is A lighter by ' + WV.V.B_LIGHT);
}
{ const P = PAL.palettes.forest; ok(W.groundOf(P, 'page').hex === P.ground && W.groundOf(PAL.palettes.rose, 'page').hex === PAL.palettes.rose.ground, 'ground \'page\' is the palette\'s own ground'); }

// ------------------------------------------------------------------ F. mounting: blur, still frame, loop, hidden page
console.log('F. mount: version C\'s blur, motion off, 30 fps, hidden page');
{ const draws = (o, now, reduced) => { const e = env({ now, reduced }); return withEnv(e, () => { const cv = canvas(BW, BH), h = W.mount(cv, o); const f = e.rafs.shift(); f(16); h.destroy(); return { log: JSON.stringify(cv.ctx.log), cv }; }); };
  const c = draws({ palette: 'forest', version: 'C', quiet: zones, fade: 80 }, 1000), a = draws({ palette: 'forest', version: 'A', quiet: zones, fade: 80 }, 1000);
  ok(c.cv.style.filter === 'blur(1.30px)' && a.cv.style.filter === 'none', 'version C blurs its own canvas (' + c.cv.style.filter + ' at 1440 px), A not');
  ok(c.log === a.log, 'C and A draw the same dots and colours (C differs by its blur only)');
  const s1 = draws({ palette: 'teal', motion: false, quiet: zones }, 100), s2 = draws({ palette: 'teal', motion: false, quiet: zones }, 4321);
  ok(s1.log === s2.log && s1.log.length > 1000, 'motion off: equal frames at two times');
  const r1 = draws({ palette: 'teal', quiet: zones }, 100, true), r2 = draws({ palette: 'teal', quiet: zones }, 4321, true); ok(r1.log === r2.log, 'prefers-reduced-motion: equal frames at two times');
  const m1 = draws({ palette: 'teal', quiet: zones }, 100), m2 = draws({ palette: 'teal', quiet: zones }, 104); ok(m1.log !== m2.log, 'motion on: frames at two times differ');
  const e = env({ now: 5e6 }); withEnv(e, () => { const cv = canvas(BW, BH), h = W.mount(cv, { palette: 'olive' });
    for (let k = 0; k < 60; k++) { const f = e.rafs.shift(); if (f) f(k * 1000 / 60); }
    const clears = cv.ctx.log.filter((x) => x[0] === 'clear').length; ok(clears >= 28 && clears <= 31, 'at 60 Hz requestAnimationFrame the waves are redrawn ' + clears + ' times per second');
    e.document.hidden = true; const c0 = cv.ctx.log.length; for (let k = 60; k < 70; k++) { const f = e.rafs.shift(); if (f) f(k * 1000 / 60); }
    ok(cv.ctx.log.length === c0 && e.rafs.length === 0, 'the loop stops while the page is hidden'); h.destroy(); });
  const e2 = env({ now: 5e6 }); withEnv(e2, () => { const cv = canvas(BW, BH), h = W.mount(cv, { palette: 'rose' }); e2.rafs.shift()(0); h.pause(true); const c0 = cv.ctx.log.length;
    for (let k = 1; k < 30; k++) { const f = e2.rafs.shift(); if (f) f(k * 40); } ok(cv.ctx.log.length === c0, 'pause(true) (a window over the flow): no redraws'); h.destroy(); });
  const e3 = env({ now: 10, dpr: 2 }); withEnv(e3, () => { const cv = canvas(BW, BH), h = W.mount(cv, { palette: 'rose' }); e3.rafs.shift()(0); ok(cv.width === 2880 && cv.height === 720, 'device-pixel-ratio aware: 2880 x 720 at dpr 2'); h.destroy(); });
}

// ------------------------------------------------------------------ G. cost (node; the browser's is measured by the render)
console.log('G. cost');
{ const D = W.init(W.gridOf(BW, BH)); let st = null; const cols = new Array(WV.NB).fill('#000');
  for (let i = 0; i < 10; i++) st = W.state(D, i, BW, BH, zones, 80, st);
  const t0 = process.hrtime.bigint(); for (let i = 0; i < 40; i++) { st = W.state(D, i * 0.033, BW, BH, zones, 80, st); W.draw({ beginPath() {}, moveTo() {}, arc() {}, fill() {} }, D, st, cols, BW, BH); }
  const ms = Number(process.hrtime.bigint() - t0) / 1e6 / 40; let vis = 0; for (let n = 0; n < D.N; n++) if (st.a[n] > 0.5 / WV.NA && st.x[n] > 0 && st.x[n] < BW && st.y[n] > 0 && st.y[n] < BH) vis++;
  info('dots: ' + D.N + ' on the sheet, ' + vis + ' drawn in a 1440 x 360 band; state + bucketing in node ' + ms.toFixed(2) + ' ms per frame'); }

// ------------------------------------------------------------------ H. the contrast helper
console.log('H. the contrast helper (what is behind a rectangle)');
{ const spec = { palette: 'forest', ground: 'page', version: 'C', w: BW, h: BH, fade: 80 }, name = { x: zones[8].x - 35, y: zones[8].y - 9, w: 70, h: 18 };
  for (const pal of PAL.order) { const P = PAL.palettes[pal];
    const q = W.behind(Object.assign({}, spec, { palette: pal, quiet: zones }), name, 1512.3, P.ink), n = W.behind(Object.assign({}, spec, { palette: pal, quiet: [] }), name, 1512.3, P.ink);
    ok(q.worstRatio >= 0.95 * q.groundRatio, pal + ': a name\'s ink against the quiet waves ' + q.worstRatio.toFixed(2) + ':1, on the bare ground ' + q.groundRatio.toFixed(2) + ':1 (>= 95%); without the zone ' + n.worstRatio.toFixed(2) + ':1'); }
  const r = W.behind(Object.assign({}, spec, { quiet: [] }), { x: 0, y: 0, w: 4, h: 4 }, 0, '#000000'); ok(Math.abs(r.mean - r.ground) < 1e-9, 'in the faded corner the ground alone'); }

console.log('\n' + passes + ' passed, ' + fails + ' failed');
process.exit(fails ? 1 : 0);
