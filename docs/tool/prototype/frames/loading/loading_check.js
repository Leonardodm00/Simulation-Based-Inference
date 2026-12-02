// loading_check.js -- the node check of the three loading-screen frames (contract V17.6, D-242).
// Run after gen_loading.py:  node loading_check.js [dir]   (default /home/claude/work/frames_d232/load)
// Each frame's own script is compiled in a sandbox with a stand-in for the browser (window, document, a recording
// 2-D context), so what is checked is what the frames run.
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const DIR = process.argv[2] || '/home/claude/work/frames_d232/load';
const HERE = __dirname, PAL = JSON.parse(fs.readFileSync(path.join(HERE, '..', 'shared', 'palettes.json'), 'utf8'));
let fails = 0, passes = 0;
const ok = (cond, msg) => { if (cond) passes++; else { fails++; console.log('FAIL ' + msg); } };
const info = (msg) => console.log('  ' + msg);

// ------------------------------------------------------------------ the stand-in
function recCtx() {
  const log = [];
  const c = { log, globalAlpha: 1, fillStyle: '#000', filter: 'none',
    setTransform() {}, clearRect() { log.push(['clear']); }, beginPath() { log.push(['begin']); }, moveTo() {}, closePath() {},
    arc(x, y, r) { log.push(['arc', +x.toFixed(4), +y.toFixed(4), +r.toFixed(4)]); },
    fill() { log.push(['fill', this.fillStyle, +this.globalAlpha.toFixed(6)]); }, save() {}, restore() {} };
  return c;
}
function canvas(w, h) { const ctx = recCtx(); return { width: 0, height: 0, clientWidth: w, clientHeight: h, ctx, getContext: () => ctx }; }
function load(version, env) {
  const src = fs.readFileSync(path.join(DIR, 'Loading-' + version + '.dc.html'), 'utf8');
  const m = /<script type="text\/x-dc" data-dc-script data-props='([^']*)'>([\s\S]*)<\/script>/.exec(src);
  const sb = { console, Math, JSON, Float64Array, Uint16Array, Array, Object, String, Number, Date: env.Date || Date,
    window: env.window, document: env.document, performance: { now: () => env.now || 0 },
    requestAnimationFrame: (f) => { env.rafs.push(f); return env.rafs.length; }, cancelAnimationFrame() {},
    getComputedStyle: () => ({ getPropertyValue: (k) => (k === '--ink' ? '#F5EFEA' : '#94D0E6') }) };
  sb.window.matchMedia = sb.window.matchMedia || (() => ({ matches: !!env.reduced }));
  vm.createContext(sb);
  const C = vm.runInContext('class DCLogic { setState(o) { this.state = Object.assign({}, this.state || {}, typeof o === "function" ? o(this.state) : o); } }\n'
    + m[2] + '\n;Component', sb);
  return { C, src, props: JSON.parse(m[1]), script: m[2], sb };
}
function env(o) { return Object.assign({ rafs: [], now: 0, window: { innerWidth: 1440, innerHeight: 900, devicePixelRatio: 1 }, document: { hidden: false, addEventListener() {}, removeEventListener() {} } }, o || {}); }
function inst(version, props, e) { e = e || env(); const L = load(version, e), c = new L.C(); c.props = Object.assign({ palette: 'forest', ground: 'dark', logo: true, motion: true, clean: false }, props || {}); return { c, L, e }; }
const W = require('./waves.js');

// ------------------------------------------------------------------ A. the three frames: one source
console.log('A. one source, three frames');
const S = {}; for (const v of 'ABC') S[v] = load(v, env());
for (const v of 'ABC') {
  ok(/^[\x00-\x7f]*$/.test(S[v].src) && S[v].src.indexOf('\r') < 0, v + ': the frame is ASCII, LF');
  ok(S[v].src.indexOf('loading_bg_reference') < 0 && !/data:image/.test(S[v].src), v + ': nothing of the reference picture is embedded');
}
const norm = (s) => s.replace(/^const VERSION = .*$/m, '').replace(/^const VERSION_LABEL = .*$/m, '');
ok(norm(S.A.script) === norm(S.B.script) && norm(S.A.script) === norm(S.C.script), 'the three scripts differ only in VERSION and its label');
ok(JSON.stringify(S.A.props) === JSON.stringify(S.C.props) && JSON.stringify(S.A.props) === JSON.stringify(S.B.props), 'the three take the same props');
ok(S.A.props.palette.default === 'forest' && S.A.props.ground.default === 'dark' && S.A.props.logo.default === true, 'default: forest, dark ground, logo shown');
for (const f of ['waves.js', 'loading_logic.js', 'gen_loading.py', 'loading_check.js']) { const t = fs.readFileSync(path.join(HERE, f), 'utf8'); ok(/^[\x00-\x7f]*$/.test(t) && t.indexOf('\r') < 0, f + ' is ASCII, LF'); }

// ------------------------------------------------------------------ B. the same dots at the same time
console.log('B. the same dots at equal times (V17.1)');
const times = [0, 7.3, 333.3, 1234.5, 2519.9];
for (const sz of [[1440, 900], [1280, 800], [1100, 760]]) for (const t of times) {
  const st = {}; for (const v of 'ABC') { const e = env({ window: { innerWidth: sz[0], innerHeight: sz[1], devicePixelRatio: 1 } }), I = inst(v, { at: t }, e); const d = I.c._dots(t); st[v] = [Array.from(d.x), Array.from(d.y), Array.from(d.r), Array.from(d.a)]; }
  ok(JSON.stringify(st.A) === JSON.stringify(st.B) && JSON.stringify(st.A) === JSON.stringify(st.C), 'positions, radii and opacities equal in A, B, C at ' + sz.join('x') + ', t = ' + t);
}
{ // the drawn arcs: equal in A, B, C (positions), only the fill colours differ (B)
  const draw = (v, pal, ground) => { const cv = canvas(1440, 848), I = inst(v, { at: 500, palette: pal, ground }); I.c._wcv = cv; I.c._frame(); return cv.ctx.log; };
  for (const pal of PAL.order) for (const ground of ['dark', 'light']) {
    const a = draw('A', pal, ground), b = draw('B', pal, ground), c = draw('C', pal, ground);
    const arcs = (l) => JSON.stringify(l.filter((x) => x[0] === 'arc')), alphas = (l) => JSON.stringify(l.filter((x) => x[0] === 'fill').map((x) => x[2]));
    ok(arcs(a) === arcs(b) && arcs(a) === arcs(c) && alphas(a) === alphas(b) && alphas(a) === alphas(c), pal + '/' + ground + ': the same arcs and opacities drawn in A, B, C');
    ok(JSON.stringify(a) === JSON.stringify(c), pal + '/' + ground + ': A and C draw the same canvas (C differs only by the css blur)');
  }
}

// ------------------------------------------------------------------ C. B paler, C blurred, nothing else
console.log('C. B: paler colours; C: blur (V17.1)');
const lch = (h) => W.hexLch(h);
for (const pal of PAL.order) for (const ground of ['dark', 'light']) {
  const tA = W.colourTable(PAL.palettes[pal], ground, 'A', pal).colours, tB = W.colourTable(PAL.palettes[pal], ground, 'B', pal).colours, tC = W.colourTable(PAL.palettes[pal], ground, 'C', pal).colours;
  ok(JSON.stringify(tA) === JSON.stringify(tC), pal + '/' + ground + ': C has the colours of A');
  let dC = 0, dL = 0, dh = 0, skipped = 0;
  tA.forEach((h, j) => { const a = lch(h), b = lch(tB[j]), ea = W.hexRgb(h).some((c) => c <= 1 || c >= 254);
    if (ea) { skipped++; return; }     // A clipped to the sRGB boundary: B is checked against the path itself in D
    dC = Math.max(dC, Math.abs(b[1] - a[1] * W.WAVES.V.B_CHROMA)); dL = Math.max(dL, Math.abs(b[0] - a[0] - W.WAVES.V.B_LIGHT)); dh = Math.max(dh, Math.abs(W.hueArc(a[2], b[2]))); });
  ok(dC < 0.005 && dL < 0.005 && dh < 2.5, pal + '/' + ground + ': B = A with chroma x' + W.WAVES.V.B_CHROMA + ' and lightness +' + W.WAVES.V.B_LIGHT + ' (max dev C ' + dC.toFixed(4) + ', L ' + dL.toFixed(4) + ', h ' + dh.toFixed(2) + ' deg' + (skipped ? '; ' + skipped + ' of A at the sRGB boundary, see D' : '') + ')');
}
for (const sz of [[1440, 900], [1280, 800], [1100, 760]]) {
  const fl = {}; for (const v of 'ABC') { const e = env({ window: { innerWidth: sz[0], innerHeight: sz[1], devicePixelRatio: 1 } }); fl[v] = /filter: ([^;]*)$/.exec(inst(v, {}, e).c.renderVals().waveStyle)[1]; }
  const px = W.WAVES.V.C_BLUR * Math.min(sz[0], sz[1] - 52) / 900;
  ok(fl.A === 'none' && fl.B === 'none' && fl.C === 'blur(' + px.toFixed(2) + 'px)', sz.join('x') + ': blur only in C (' + fl.C + ')');
  if (sz[0] === 1440) ok(px >= 1 && px <= 2, '1440x900: C\'s blur is within 1 to 2 px (' + px.toFixed(2) + ')');
}
{ const rv = {}; for (const v of 'ABC') rv[v] = inst(v, {}).c.renderVals();
  const strip = (r) => JSON.stringify(Object.assign({}, r, { waveStyle: r.waveStyle.replace(/filter: .*$/, ''), version: '', setWave: 0, setLogo: 0, pals: r.pals.map((o) => o.label + o.pressed + o.style), grounds: r.grounds.map((o) => o.label + o.pressed), logos: 0, motions: 0 }));
  ok(strip(rv.A) === strip(rv.B) && strip(rv.A) === strip(rv.C), 'the screens\' other values (ground, logo, aid) equal in A, B, C'); }

// ------------------------------------------------------------------ D. the colours lie on the palette's gradient
console.log('D. every dot\'s colour on the palette\'s gradient (V17.2)');
const arcSum = (hs) => Math.abs(W.hueArc(hs[0], hs[1])) + Math.abs(W.hueArc(hs[1], hs[2]));
for (const pal of PAL.order) {
  const P = PAL.palettes[pal], hue = (r) => lch(P[r][3])[2], order = W.RAMP_ORDER[pal], perms = [[0, 1, 2], [1, 0, 2], [0, 2, 1]].map((o) => o.map((i) => ['seq1', 'seq2', 'seq3'][i]));
  const best = Math.min.apply(null, perms.map((o) => arcSum(o.map(hue))));
  ok(order.slice().sort().join() === 'seq1,seq2,seq3' && arcSum(order.map(hue)) <= best + 2, pal + ': the ramps\' order ' + order.join(' > ') + ' has the shortest hue path, ties within 2 deg (' + arcSum(order.map(hue)).toFixed(1) + ' deg; shortest ' + best.toFixed(1) + ')');
  ok(['accent', 'accent2', 'accent3'].every((a, i) => Math.abs(W.hueArc(lch(P[a])[2], hue('seq' + (i + 1)))) < 3), pal + ': the ramps carry the hues of accent, accent2, accent3');
  for (const ground of ['dark', 'light']) for (const v of 'ABC') {
    const T = W.colourTable(P, ground, v, pal), an = T.anchors, LT = ground === 'light' ? W.WAVES.V.L_LIGHT : W.WAVES.V.L_DARK;
    ok(an.every((a) => P[a.ramp][a.step] === a.hex && P[a.ramp].every((h) => Math.abs(lch(h)[0] - LT) >= Math.abs(a.L - LT) - 1e-9)), pal + '/' + ground + '/' + v + ': anchors are ramp steps nearest L ' + LT + ' (' + an.map((a) => a.ramp + '[' + a.step + '] ' + a.hex).join(', ') + ')');
    // independent: the OKLCH path through the anchors, L and C linear, hue along the shorter arc
    let worst = 0, clipped = 0;
    T.colours.forEach((hx, j) => { const s = j / (T.colours.length - 1), k = s < 0.5 ? 0 : 1, w = s < 0.5 ? 2 * s : 2 * s - 1, p = an[k], q = an[k + 1];
      let L = p.L + (q.L - p.L) * w, C = p.C + (q.C - p.C) * w; const h = p.h + W.hueArc(p.h, q.h) * w;
      if (v === 'B') { L += W.WAVES.V.B_LIGHT; C *= W.WAVES.V.B_CHROMA; }
      // inside sRGB the colour is the path's; where the path leaves sRGB its chroma is reduced to the boundary (as
      // make_palettes.py clips): then the colour has a channel at 0 or 255 and less chroma, the same L and hue
      const g = lch(hx), rgb = W.hexRgb(hx), edge = rgb.some((c) => c <= 1 || c >= 254), dc = g[1] - C;
      worst = Math.max(worst, Math.abs(g[0] - L) / 0.004, (edge && dc < 0 ? Math.max(0, dc) : Math.abs(dc)) / 0.006, C > 0.03 ? Math.abs(W.hueArc(g[2], h)) / 2.5 : 0);
      if (edge && dc < -0.006) clipped++; });
    ok(worst <= 1, pal + '/' + ground + '/' + v + ': the ' + T.colours.length + ' colours lie on that path (worst ' + worst.toFixed(2) + ' of tolerance' + (clipped ? '; ' + clipped + ' at the sRGB boundary, chroma reduced' : '') + ')');
  }
  // drawn: every fill is one of the table's colours
  for (const v of 'AB') { const cv = canvas(1440, 848), I = inst(v, { at: 900, palette: pal }); I.c._wcv = cv; I.c._frame();
    const tab = new Set(W.colourTable(P, 'dark', v, pal).colours), fills = cv.ctx.log.filter((x) => x[0] === 'fill');
    ok(fills.length > 50 && fills.every((f) => tab.has(f[1])), pal + '/' + v + ': all ' + fills.length + ' fills use the gradient\'s colours'); }
}
{ // the muddy alternative, for the record: OKLab straight lines between the same anchors
  for (const pal of PAL.order) { const an = W.colourTable(PAL.palettes[pal], 'dark', 'A', pal).anchors; let cmin = 9;
    for (let k = 0; k < 2; k++) { const p = an[k], q = an[k + 1]; const pa = [p.C * Math.cos(p.h * Math.PI / 180), p.C * Math.sin(p.h * Math.PI / 180)], qa = [q.C * Math.cos(q.h * Math.PI / 180), q.C * Math.sin(q.h * Math.PI / 180)];
      for (let w = 0; w <= 1; w += 0.01) cmin = Math.min(cmin, Math.hypot(pa[0] + (qa[0] - pa[0]) * w, pa[1] + (qa[1] - pa[1]) * w)); }
    info(pal + ': lowest chroma on the gradient: OKLCH path ' + Math.min.apply(null, an.map((a) => a.C)).toFixed(3) + ', straight OKLab lines would fall to ' + cmin.toFixed(3)); } }
for (const pal of PAL.order) for (const g of ['dark', 'light']) { const sc = W.screenColours(PAL.palettes[pal], g); info(pal + '/' + g + ': ground ' + sc.ground + ', logo ink ' + sc.ink + ', accent ' + sc.accent); }
{ const g = W.screenColours(PAL.palettes.forest, 'dark').ground; ok(lch(g)[0] < 0.15, 'forest dark ground is near black (' + g + ')'); }

// ------------------------------------------------------------------ E. motion off and reduced motion: one still frame
console.log('E. Motion off / prefers-reduced-motion: one still frame (V17.3)');
for (const mode of ['off', 'reduced']) {
  const logs = [10, 4321].map((sec) => { const e = env({ reduced: mode === 'reduced', Date: { now: () => sec * 1000 } }), I = inst('A', { motion: mode !== 'off' }, e), cv = canvas(1440, 848), lc = canvas(520, 520);
    I.c._wcv = cv; I.c._lcv = lc; I.c._frame(); return JSON.stringify(cv.ctx.log) + JSON.stringify(lc.ctx.log); });
  ok(logs[0] === logs[1] && logs[0].length > 1000, 'motion ' + mode + ': equal frames at two times (background and logo)');
}
{ const logs = [10, 14].map((sec) => { const e = env({ Date: { now: () => sec * 1000 } }), I = inst('A', {}, e), cv = canvas(1440, 848); I.c._wcv = cv; I.c._frame(); return JSON.stringify(cv.ctx.log); });
  ok(logs[0] !== logs[1], 'motion on: the frames at two times differ'); }
{ // the aid's Motion switch
  const e = env({ Date: { now: () => 99e3 } }), I = inst('A', {}, e); I.c.setState({ motion: false }); ok(I.c._calm() && I.c._time().t === W.WAVES.T_STILL, 'the aid\'s Motion Off stills the picture'); }

// ------------------------------------------------------------------ F. the wrap of the clock
console.log('F. time wrap continuous (V17.3)');
{ const D = W.wavesInit(), lb = { cx: 720, cy: 391, S: 520 }, TW = W.WAVES.TW;
  const st = (t) => { const s = W.wavesState(D, t, 1440, 848, lb); return [Array.from(s.x), Array.from(s.y), Array.from(s.a)]; };
  const md = (p, q) => { let m = 0; for (let k = 0; k < 3; k++) for (let i = 0; i < p[k].length; i++) m = Math.max(m, Math.abs(p[k][i] - q[k][i])); return m; };
  ok(W.WAVES.K.every((k) => Number.isInteger(k.n) && Number.isInteger(k.m)) && Number.isInteger(W.WAVES.BEND.nb) && Number.isInteger(W.WAVES.SWAY.n), 'every motion has an integer number of cycles in TW = ' + TW + ' s');
  ok(md(st(0), st(TW)) < 1e-6 && md(st(123.4), st(123.4 + TW)) < 1e-6, 'state(t) = state(t + TW)');
  const d = md(st(TW - 0.0005), st(0.0005)); ok(d < 0.02, 'across the wrap (1 ms) dots move ' + d.toFixed(4) + ' px at most');
  const e = env({ Date: { now: () => (TW * 1e6 - 0.0005) * 1000 } }), e2 = env({ Date: { now: () => (TW * 1e6 + 0.0005) * 1000 } });
  const ta = inst('A', {}, e).c._time().t, tb = inst('A', {}, e2).c._time().t; ok(md(st(ta), st(tb)) < 0.05, 'the wall clock across a wrap: t ' + ta.toFixed(4) + ' -> ' + tb.toFixed(4) + ', no jump'); }

// ------------------------------------------------------------------ G. slow, no pop
console.log('G. slow, no dot flickers or pops (V17.3)');
{ const D = W.wavesInit(), lb = { cx: 720, cy: 391, S: 520 }, dt = 1 / W.WAVES.FPS, NA = W.WAVES.NA;
  let vmax = 0, da = 0, dl = 0, sheet = 0; const sp = [];
  for (let t = 3.1; t < W.WAVES.TW; t += 61.7) {
    const p = W.wavesState(D, t, 1440, 848, lb), q = W.wavesState(D, t + dt, 1440, 848, lb); let mx = 0, my = 0, n = 0;
    for (let i = 0; i < D.N; i++) { if (p.a[i] < 0.02 || p.x[i] < 0 || p.x[i] > 1440 || p.y[i] < 0 || p.y[i] > 848) continue;
      const v = Math.hypot(q.x[i] - p.x[i], q.y[i] - p.y[i]) / dt; sp.push(v); vmax = Math.max(vmax, v); mx += q.x[i] - p.x[i]; my += q.y[i] - p.y[i]; n++;
      da = Math.max(da, Math.abs(q.a[i] - p.a[i])); dl = Math.max(dl, Math.abs(Math.round(q.a[i] * NA) - Math.round(p.a[i] * NA))); }
    sheet = Math.max(sheet, Math.hypot(mx, my) / n / dt); }
  sp.sort((a, b) => a - b);
  info('dot speed at 1440x900 (px/s): median ' + sp[sp.length >> 1].toFixed(2) + ', 95th percentile ' + sp[Math.floor(sp.length * 0.95)].toFixed(2) + ', max ' + vmax.toFixed(2));
  ok(sp[sp.length >> 1] < 5 && vmax < 20, 'slow: median dot speed < 5 px/s, none above 20 px/s');
  ok(sheet < 3, 'the sheet as a whole moves ' + sheet.toFixed(2) + ' px/s at most (< 3)');
  ok(da < 0.02 && dl <= 1, 'between two frames a dot\'s opacity changes by ' + da.toFixed(4) + ' at most (one level of ' + NA + ' at most): dots fade, never pop');
  info('periods (s): ' + W.WAVES.K.map((k) => (W.WAVES.TW / k.n).toFixed(0) + ' (A ' + k.A + ')').join(', ') + '; breathing ' + W.WAVES.K.map((k) => (W.WAVES.TW / k.m).toFixed(0)).join(', ') + '; bend ' + (W.WAVES.TW / W.WAVES.BEND.nb).toFixed(0) + '; sway ' + (W.WAVES.TW / W.WAVES.SWAY.n).toFixed(0));
  const rip = W.WAVES.K.filter((k) => k.A < 0.05); ok(rip.length >= 3 && rip.every((k) => W.WAVES.TW / k.n >= 20 && W.WAVES.TW / k.n <= 40), 'the ripples travel with periods of 20 to 40 s'); }

// ------------------------------------------------------------------ H. the quiet centre
console.log('H. the waves quieter around the logo (V17.4)');
{ const D = W.wavesInit(), lb = { cx: 720, cy: 391, S: 520 }; let inA = 0, inN = 0, outA = 0, outN = 0, inArea = 0, outArea = 0;
  for (let t = 0; t < W.WAVES.TW; t += 97) { const s = W.wavesState(D, t, 1440, 848, lb), s0 = W.wavesState(D, t, 1440, 848, null);
    for (let i = 0; i < D.N; i++) { const r = Math.hypot(s.x[i] - lb.cx, s.y[i] - lb.cy) / lb.S;
      if (r < 0.3) { inA += s.a[i]; inN += s0.a[i]; } else if (r > 0.8 && r < 1.1) { outA += s.a[i]; outN += s0.a[i]; } } }
  const qi = inA / inN, qo = outA / outN; info('opacity kept: within 0.3 S of the logo ' + (100 * qi).toFixed(1) + '%, at 0.8 to 1.1 S ' + (100 * qo).toFixed(1) + '%');
  ok(qi < 0.1 && qo > 0.97, 'around the logo the waves keep < 10% of their ink, away from it all of it');
  const I = inst('A', { logo: false }), J = inst('A', { logo: true }); ok(JSON.stringify(Array.from(I.c._dots(77).a)) === JSON.stringify(Array.from(J.c._dots(77).a)), 'the background is the same with the logo shown or hidden'); }

// ------------------------------------------------------------------ I. cost, dpr, hidden page
console.log('I. cost (V17.5)');
{ ok(W.WAVES.NU * W.WAVES.NV <= 6200, 'dots: ' + W.WAVES.NU * W.WAVES.NV + ' (a few thousand)'); ok(W.WAVES.FPS <= 30, 'at most ' + W.WAVES.FPS + ' redraws per second');
  const e = env({ window: { innerWidth: 1440, innerHeight: 900, devicePixelRatio: 2 } }), I = inst('A', { at: 10 }, e), cv = canvas(1440, 848); I.c._wcv = cv; I.c._frame();
  ok(cv.width === 2880 && cv.height === 1696, 'device-pixel-ratio aware: backing store 2880 x 1696 at dpr 2');
  const fills = cv.ctx.log.filter((x) => x[0] === 'fill').length; info('fills per frame: ' + fills + ' (batched by colour and opacity), arcs ' + cv.ctx.log.filter((x) => x[0] === 'arc').length);
  // the loop: 30 fps cap and the hidden page
  const e2 = env({ Date: { now: () => 5e6 } }), I2 = inst('A', {}, e2), cv2 = canvas(1440, 848); I2.c._wcv = cv2; I2.c._start();
  let draws = 0; const orig = I2.c._frame.bind(I2.c); I2.c._frame = () => { draws++; orig(); };
  for (let k = 0; k < 60; k++) { const f = e2.rafs.shift(); if (f) f(k * 1000 / 60); }
  ok(draws >= 28 && draws <= 31, 'at 60 Hz requestAnimationFrame the picture is redrawn ' + draws + ' times per second');
  e2.document.hidden = true; const before = draws, pending = e2.rafs.length; for (let k = 60; k < 70; k++) { const f = e2.rafs.shift(); if (f) f(k * 1000 / 60); }
  ok(draws === before && e2.rafs.length === 0 && pending === 1, 'the loop stops while the page is hidden'); I2.c._stop(); }

// ------------------------------------------------------------------ J. the aid and the logo
console.log('J. the aid under the screen (V17.2) and the logo (V17.4)');
{ const src = S.A.src;
  ok(/role="region" aria-label="Preview aid, not part of the screen" data-tour="aid"/.test(src), 'the aid is a labelled region, apart from the screen');
  ok((src.match(/<button type="button"/g) || []).length === 4 && /aria-pressed="\{\{ o.pressed \}\}"/.test(src), 'the aid\'s choices are buttons with aria-pressed (keyboard reachable)');
  const rv = inst('A', {}).c.renderVals(); ok(rv.pals.map((o) => o.label).join() === 'Forest,Teal,Rose,Olive' && rv.grounds.length === 2 && rv.logos.length === 2 && rv.motions.length === 2, 'palette (4), ground (2), logo (2), motion (2)');
  ok(rv.pals[0].pressed === 'true' && rv.grounds[0].pressed === 'true' && rv.logos[0].pressed === 'true' && rv.motions[0].pressed === 'true', 'defaults pressed: Forest, Dark, Shown, On');
  ok(rv.aidOn === true && inst('A', { clean: true }).c.renderVals().aidOn === false, 'clean: no aid');
  ok(/height: calc\(100vh - 52px\)/.test(rv.screenStyle) && /height: 100vh/.test(inst('A', { clean: true }).c.renderVals().screenStyle), 'the screen fills the viewport above the aid (all of it when clean)');
  const I = inst('A', {}); I.c.renderVals().grounds[1].click(); ok(I.c._cur().ground === 'light' && I.c.renderVals().grounds[1].pressed === 'true', 'the aid switches the ground');
  I.c.renderVals().logos[1].click(); ok(I.c.renderVals().logoOn === false, 'the aid hides the logo');
  ok(/width: min\(520px, 72vmin\); height: min\(520px, 72vmin\)/.test(src), 'the logo at the size of the front page\'s first page (min(520 px, 72 vmin))');
  const lc = canvas(520, 520), J = inst('A', { at: 12.3 }); J.c._lcv = lc; J.c._frame(); ok(lc.ctx.log.filter((x) => x[0] === 'arc').length === 512, 'the logo is drawn by the shared logo player (512 points)');
  for (const pal of PAL.order) { const lb = inst('A', { palette: pal }).c.renderVals().logoVars; ok(/--ink: #[0-9A-F]{6}; --accent: #[0-9A-F]{6}/i.test(lb), pal + ': the logo\'s ink and accent are set for the ground'); } }

console.log('\n' + passes + ' passed, ' + fails + ' failed');
process.exit(fails ? 1 : 0);
