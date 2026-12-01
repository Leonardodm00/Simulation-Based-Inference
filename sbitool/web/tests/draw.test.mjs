/* draw.test.mjs -- unit checks of sbitool/web/draw.js (specs/SPEC.md block 72, test oracle 1) on a RECORDING canvas
 * context: a stub that records every call with the drawing state in force (fill and stroke colours, alpha, font,
 * dash, line width), so that each check reads what was drawn where.
 *
 * Run: node draw.test.mjs [FIXTURE.json]
 *   FIXTURE (written by sbitool/tests/test_smoke_tool_draw.py): the return values of block 67's and block 70's
 *   functions on a seeded recording, encoded by server.encode, decoded here by block 51's api.js decode; each
 *   panel is drawn from them (the data "as the server gives it").
 * Prints one "PASS <name>" or "FAIL <name>: <why>" line per check and "<k> of <n> checks pass"; exit 1 on a failure.
 * Pure ASCII, LF only. */

import { readFileSync } from 'node:fs';
import { runInThisContext } from 'node:vm';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const HERE = dirname(fileURLToPath(import.meta.url));
const WEB = join(HERE, '..');
globalThis.window = globalThis;
runInThisContext(readFileSync(join(WEB, 'draw.js'), 'utf8'), { filename: 'draw.js' });
const D = globalThis.SbiDraw;
const PAL = JSON.parse(readFileSync(join(WEB, 'shared', 'palettes.json'), 'utf8'));
const C = PAL.palettes.rose || PAL.palettes[PAL.order[0]];

// ------------------------------------------------------------------ the recording context
function recorder() {
  const st = { fillStyle: '#000', strokeStyle: '#000', globalAlpha: 1, font: '10px sans-serif', lineWidth: 1, textAlign: 'start', textBaseline: 'alphabetic', dash: [] };
  const stack = [], ops = [];
  let path = [];
  const snap = function () { return { fillStyle: st.fillStyle, strokeStyle: st.strokeStyle, globalAlpha: st.globalAlpha, font: st.font, lineWidth: st.lineWidth, textAlign: st.textAlign, dash: st.dash.slice() }; };
  const ctx = {
    ops: ops,
    save() { stack.push(snap()); },
    restore() { const s = stack.pop(); if (s) { Object.assign(st, s); st.dash = s.dash; } },
    beginPath() { path = []; },
    moveTo(x, y) { path.push(['M', x, y]); },
    lineTo(x, y) { path.push(['L', x, y]); },
    arc(x, y, r) { path.push(['A', x, y, r]); },
    rect(x, y, w, h) { path.push(['R', x, y, w, h]); },
    clip() {},
    fill() { ops.push({ op: 'fill', path: path.slice(), s: snap() }); },
    stroke() { ops.push({ op: 'stroke', path: path.slice(), s: snap() }); },
    fillRect(x, y, w, h) { ops.push({ op: 'fillRect', x: x, y: y, w: w, h: h, s: snap() }); },
    strokeRect(x, y, w, h) { ops.push({ op: 'strokeRect', x: x, y: y, w: w, h: h, s: snap() }); },
    clearRect() {},
    fillText(t, x, y) { ops.push({ op: 'fillText', t: String(t), x: x, y: y, s: snap() }); },
    measureText(t) { const m = /([\d.]+)px/.exec(st.font); return { width: String(t).length * (m ? +m[1] : 10) * 0.6 }; },
    setLineDash(d) { st.dash = d.slice(); },
    translate() { throw new Error('translate is not expected'); },
    createLinearGradient() { return { addColorStop() {} }; }
  };
  for (const k of ['fillStyle', 'strokeStyle', 'globalAlpha', 'font', 'lineWidth', 'textAlign', 'textBaseline'])
    Object.defineProperty(ctx, k, { get() { return st[k]; }, set(v) { st[k] = v; } });
  return ctx;
}
function f64(list, shape) { const a = Float64Array.from(list); a.shape = shape; return a; }

// ------------------------------------------------------------------ the checks
const results = [];
function check(name, fn) {
  try { fn(); results.push(['PASS', name]); } catch (e) { results.push(['FAIL', name + ': ' + (e && e.stack ? e.stack.split('\n').slice(0, 3).join(' | ') : e)]); }
}
function ok(c, msg) { if (!c) throw new Error(msg || 'assertion'); }
function near(a, b, tol, msg) { if (!(Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol))) throw new Error((msg || 'near') + ': ' + a + ' vs ' + b); }
function eqList(a, b, msg) { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error((msg || 'list') + ': ' + JSON.stringify(a) + ' vs ' + JSON.stringify(b)); }
function rgb(h) { h = h.replace('#', ''); return 'rgb(' + parseInt(h.slice(0, 2), 16) + ',' + parseInt(h.slice(2, 4), 16) + ',' + parseInt(h.slice(4, 6), 16) + ')'; }
const RECT = { x: 0, y: 0, w: 600, h: 300 };

check('scales by hand', function () {
  const L = D.linear(0, 10, 100, 200);
  near(L(0), 100); near(L(10), 200); near(L(2.5), 125); near(L.inv(150), 5);
  const X = D.time(RECT, 10, 20);
  near(X.x0, 46); near(X.x1, 588); near(X(15), 46 + 271); near(X.inv(X(12.34)), 12.34, 1e-12);
  eqList(D.ticks(0, 30, 6), [0, 5, 10, 15, 20, 25, 30], 'ticks 0-30');
  eqList(D.ticks(0, 1, 4), [0, 0.5, 1], 'ticks 0-1');
  eqList(D.ticks(0.13, 7.27, 5), [2, 4, 6], 'ticks 0.13-7.27');
  eqList(D.ticks(-0.03, 0.07, 5), [-0.02, 0, 0.02, 0.04, 0.06], 'ticks negative');
  eqList(D.ticks(1, 1, 5), [1], 'one value');
  near(D.barValue(1, 100), 50); near(D.barValue(0.5, 100), 100); near(D.barValue(2, 100), 20);
  ok(D.rawMode(64) === 'lines' && D.rawMode(65) === 'map' && D.rawMode(10, 'map') === 'map', 'rawMode at 64 and 65');
});

check('ramps: steps, interpolation, diverging neutral at 0', function () {
  ok(D.ramp(C, 'seq1', 0) === rgb(C.seq1[0]) && D.ramp(C, 'seq1', 1) === rgb(C.seq1[6]) && D.ramp(C, 'seq1', 0.5) === rgb(C.seq1[3]), 'seq1 steps');
  ok(D.ramp(C, 'seq1', -3) === rgb(C.seq1[0]) && D.ramp(C, 'seq1', 7) === rgb(C.seq1[6]), 'clipped');
  ok(D.ramp(C, 'div', 0) === rgb(C.div[3]) && D.ramp(C, 'div', -1) === rgb(C.div[0]) && D.ramp(C, 'div', 1) === rgb(C.div[6]), 'div poles and centre');
  const a = C.seq2[0].replace('#', ''), b = C.seq2[1].replace('#', ''), mid = [0, 2, 4].map(function (k) { return Math.round((parseInt(a.slice(k, k + 2), 16) + parseInt(b.slice(k, k + 2), 16)) / 2); });
  ok(D.ramp(C, 'seq2', 1 / 12) === 'rgb(' + mid.join(',') + ')', 'halfway between two steps');
  ok(D.ramp(C, 'seq1', NaN) === null && D.ramp(C, 'seq1', null) === null, 'NaN');
});

// a raster: three electrodes, list and typed-array forms mixed, bursts and windows
const SPK = { '3': [0.5, 1.0, 1.5, 2.0, 2.999, 3.0, 4.0], '7': f64([1.2, 1.25, 2.5, 9.0], [4]), '12': [] };
const BUR = { '3': [[1.0, 2.0]], '7': f64([1.2, 1.25, 8.5, 9.5], [2, 2]), '12': [] };
const WIN = { n: 4, window_s: 0.6, bands: f64([0, 0.6, 0.6, 1.2, 1.2, 1.8, 1.8, 2.4], [4, 2]) };
check('raster: one dot per spike in view at the scale\'s pixel, none outside; bands at the bursts and windows', function () {
  const ctx = recorder(), v = [1, 3];
  const r = D.raster(ctx, RECT, { spikes: SPK, bursts: BUR, windows: WIN }, { colors: C, view: v, rows: [3, 7, 12], showBursts: true, showWindows: true });
  const X = D.time(RECT, 1, 3), side = r.dotSide;
  const dots = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.ink && Math.abs(o.w - side) < 1e-9 && Math.abs(o.h - side) < 1e-9; });
  const want = []; [3, 7, 12].forEach(function (e, i) { Array.from(SPK[e]).forEach(function (t) { if (t >= 1 && t < 3) want.push([e, i, t]); }); });
  ok(dots.length === want.length && r.dots === want.length, 'dots ' + dots.length + ' want ' + want.length);
  want.forEach(function (w, k) { near(dots[k].x, X(w[2]) - side / 2, 1e-9, 'x of a dot'); near(dots[k].y, r.rows[w[1]].y - side / 2, 1e-9, 'y of a dot'); });
  ok(r.rows[0].y > r.rows[1].y && r.rows[1].y > r.rows[2].y, 'the first row at the bottom');
  const bands = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent3; });
  ok(bands.length === 2 && r.bands === 2, 'two bursts in view, got ' + bands.length);
  near(bands[0].x, X(1.0) - 1); near(bands[0].w, X(2.0) - X(1.0) + 2); near(bands[1].x, X(1.2) - 1);
  near(bands[0].s.globalAlpha, 0.32);
  const sh = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent2; });
  ok(sh.length === 3, 'three windows reach the view, got ' + sh.length);
  near(sh[0].x, X(1)); near(sh[0].x + sh[0].w, X(1.2)); near(sh[2].x, X(1.8)); near(sh[2].x + sh[2].w, X(2.4));
  ok(sh[0].s.globalAlpha === 0.11 && sh[1].s.globalAlpha === 0.22, 'alternating opacities');
  ok(r.windows.map(function (w) { return w.label; }).join(',') === '2,3,4', 'window numbers ' + r.windows.map(function (w) { return w.label; }));
  const texts = ctx.ops.filter(function (o) { return o.op === 'fillText'; });
  ok(texts.every(function (o) { return o.s.fillStyle === C.ink || o.s.fillStyle === C.muted; }), 'text only in the ink or the muted ink');
  ok(texts.some(function (o) { return o.t === 'electrode'; }) && texts.some(function (o) { return / s$/.test(o.t); }), 'axes named');
  ok(texts.filter(function (o) { return / s$/.test(o.t); }).length === 1, 'the unit once, after the last tick');
  const hit = r.at(X(2.0), r.rows[1].y);
  ok(hit && hit.e === 7 && Math.abs(hit.t - 2.0) < 1e-9, 'hit ' + JSON.stringify(hit));
  ok(r.at(10, r.rows[1].y) === null && r.at(X(2), 1000) === null, 'no hit outside');
  const ctx2 = recorder(); D.raster(ctx2, RECT, { spikes: SPK }, { colors: C, view: v, rows: [3, 7, 12], excluded: [3] });
  const dim = ctx2.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.ink && o.s.globalAlpha === 0.35; });
  ok(dim.length === 4, 'the excluded row dimmed: ' + dim.length);
});

check('raster: more rows than pixels -- every spike drawn, labels thinned', function () {
  const sp = {}, rows = []; for (let e = 0; e < 400; e++) { sp[String(e)] = [1 + e / 1000]; rows.push(e); }
  const ctx = recorder(), r = D.raster(ctx, { x: 0, y: 0, w: 400, h: 200 }, { spikes: sp }, { colors: C, view: [0, 2], rows: rows });
  ok(r.dots === 400, 'dots ' + r.dots);
  const labs = ctx.ops.filter(function (o) { return o.op === 'fillText' && /^\d+$/.test(o.t) && o.s.textAlign === 'right'; });
  const step = Math.ceil(12 / (160 / 400)); ok(labs.length === Math.ceil(400 / step), 'labels ' + labs.length);
});

// raw traces: two rows of different amplitude, one scale
const RAW = { electrodes: [5, 9], min: [[-10, -2, -4], [-50, -20, -3]], max: [[3, 2, 10], [5, 40, 2]], unit: 'uV', exact: true,
  noise_level: { '5': 2, '9': 4 }, threshold: { '5': -10, '9': -20 } };
check('raw lines: one voltage scale (the largest |value| maps to 1/1.5 of the pitch), threshold, dots, scale bar', function () {
  const ctx = recorder(), v = [0, 3];
  const r = D.rawLines(ctx, RECT, RAW, { colors: C, view: v, showThreshold: true, spikes: { '5': [0.5], '9': [1.5, 7] } });
  const P = { y0: 20, y1: 280 }, rh = 130, A = 50;
  near(r.scale.A, A); near(r.scale.ppu, rh / (1.5 * A)); near(r.scale.P, rh);
  const lines = ctx.ops.filter(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.ink && o.path.length === 6; });
  ok(lines.length === 2, 'two traces');
  lines.forEach(function (L, k) { const y = r.rows[k].y, mn = RAW.min[k], mx = RAW.max[k];
    for (let j = 0; j < 3; j++) { near(L.path[2 * j][2], y - mx[j] * r.scale.ppu, 1e-9, 'max point'); near(L.path[2 * j + 1][2], y - mn[j] * r.scale.ppu + 0.5, 1e-9, 'min point'); } });
  near(lines[1].path[1][2] - 0.5 - r.rows[1].y, rh / 1.5, 1e-9, 'largest |value| at 1/1.5 of the pitch');
  const thr = ctx.ops.filter(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.flag; });
  ok(thr.length === 2 && thr[0].s.dash.length === 2, 'dashed threshold lines');
  near(thr[0].path[0][2], r.rows[0].y + 10 * r.scale.ppu); near(thr[1].path[0][2], r.rows[1].y + 20 * r.scale.ppu);
  ok(r.dots === 2, 'dots in view ' + r.dots);
  const dots = ctx.ops.filter(function (o) { return o.op === 'fill' && o.s.fillStyle === C.accent; });
  near(dots[0].path[0][2], r.rows[0].y + 10 * r.scale.ppu, 1e-9, 'dot on the column minimum');
  ok(r.scale.bar === 20 && Math.abs(r.scale.barLen - 20 * r.scale.ppu) < 1e-9 && r.scale.label === '20 \u00b5V', 'bar ' + JSON.stringify(r.scale));
  const h = r.at(D.time(RECT, 0, 3)(2.5), r.rows[1].y); ok(h && h.e === 9 && h.min === -3 && h.max === 2, 'hit ' + JSON.stringify(h));
});

check('raw map: mid-range per cell on the diverging ramp, c the mean threshold, overlines', function () {
  const ctx = recorder(), r = D.rawMap(ctx, RECT, RAW, { colors: C, view: [0, 3], showBursts: true, bursts: { '5': [[1, 2]] } });
  near(r.c, 15); ok(r.cFrom === 'threshold' && r.cells === 6, 'c from the thresholds');
  const X = D.time(RECT, 0, 3), pw = (X.x1 - X.x0) / 3;
  for (let k = 0; k < 2; k++) for (let j = 0; j < 3; j++) {
    const u = (RAW.min[k][j] + RAW.max[k][j]) / 2, want = D.ramp(C, 'div', u / 15), xm = X.x0 + (j + 0.5) * pw, y = r.rows[k].y;
    const cov = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.x <= xm && o.x + o.w >= xm && o.y <= y && o.y + o.h >= y && o.s.fillStyle !== C.surface; });
    ok(cov.length === 1 && cov[0].s.fillStyle === want, 'cell ' + k + ',' + j + ' ' + (cov[0] || {}).s.fillStyle + ' vs ' + want);
  }
  ok(r.overlines === 1, 'one overline');
  const ol = ctx.ops.filter(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.ink && o.s.globalAlpha === 0.7; });
  ok(ol.length === 1 && Math.abs(ol[0].path[0][2] - (r.rows[0].y - 65 + 0.5)) < 1e-9, 'along the top of the row');
  const r2 = D.rawMap(recorder(), RECT, RAW, { colors: C, view: [0, 3], c: 40 }); near(r2.c, 40);
  const r3 = D.rawMap(recorder(), RECT, { electrodes: [1], min: [[-4]], max: [[2]], unit: 'uV', threshold: null }, { colors: C, view: [0, 1] });
  ok(r3.cFrom === 'amplitude' && r3.c === 4, 'without a detection');
});

// box plots: two statistics, two recordings
const BX = function (q1, med, q3, lo, hi, n) { return { q1: q1, med: med, q3: q3, whislo: lo, whishi: hi, fliers: [], iqr: q3 - q1, n: n }; };
const BOXES = { spans: { a: [0, 30], b: [0, 24] }, stats: {
  rate_hz: { lo: 0.1, hi: 9, rows: [{ recording: 'a', values: { '1': 0.1, '2': 2, '3': 3, '4': 9, '5': null }, box: BX(1.5, 2.5, 4, 0.1, 9, 4) },
                                   { recording: 'b', values: { '1': 1, '2': 5 }, box: BX(2, 3, 4, 1, 5, 2) }] },
  isi_cv: { lo: 0.2, hi: 2, rows: [{ recording: 'a', values: { '1': 0.2, '2': 1, '3': 2, '4': 1.5, '5': 0.7 }, box: BX(0.7, 1, 1.5, 0.2, 2, 5) },
                                  { recording: 'b', values: {}, box: null }] } } };
check('box plots: quartiles, whiskers and dots at the scale\'s pixels; one electrode one offset in every statistic', function () {
  const ctx = recorder(), r = D.boxes(ctx, { x: 0, y: 0, w: 640, h: 400 }, BOXES, { colors: C, labels: { rate_hz: { name: 'Firing rate', unit: 'Hz' }, isi_cv: 'Variability of the intervals (CV)' } });
  ok(r.boxes.length === 2 && r.dots === 4 + 2 + 5, 'dots ' + r.dots);
  r.boxes.forEach(function (b) { const S = BOXES.stats[b.stat], sc = b.scale, X = function (v) { return sc.x0 + (v - S.lo) / (S.hi - S.lo) * (sc.x1 - sc.x0); };
    b.rows.forEach(function (row, q) { const B = S.rows[q].box; if (!B) { ok(!row.X, 'no box'); return; }
      ['q1', 'med', 'q3', 'whislo', 'whishi'].forEach(function (k) { near(row.X[k], X(B[k]), 1e-9, b.stat + ' ' + k); });
      row.dots.forEach(function (d) { near(d.x, X(d.v), 1e-9, 'dot x'); });
      ok(row.dotTop > row.boxBot, 'the dots below the box (S1)'); ok(row.n === B.n, 'n'); }); });
  const off = {}; r.boxes.forEach(function (b) { const row = b.rows[0]; row.dots.forEach(function (d) { const rel = (d.y - (row.stripTop + row.stripBot) / 2) / (row.stripBot - row.stripTop - 2.4);
    if (off[d.e] === undefined) off[d.e] = rel; else near(off[d.e], rel, 1e-9, 'offset of ' + d.e); ok(Math.abs(rel) <= 0.35 + 1e-12, 'within +-0.35'); }); });
  ok(Object.keys(off).length === 5, 'electrodes seen in both');
  const texts = ctx.ops.filter(function (o) { return o.op === 'fillText'; }).map(function (o) { return o.t; });
  ok(texts.indexOf('Firing rate [Hz]') >= 0 && texts.indexOf('n 4') >= 0 && texts.indexOf('n 2') >= 0 && texts.indexOf('a') >= 0 && texts.indexOf('b') >= 0, 'names, n, recordings: ' + texts.join('|'));
  const b0 = r.boxes[0].rows[0], d0 = b0.dots[0], h = r.at(d0.x, d0.y); ok(h && h.e === d0.e && h.stat === 'rate_hz', 'hit a dot ' + JSON.stringify(h));
  const r2 = D.boxes(recorder(), { x: 0, y: 0, w: 640, h: 400 }, BOXES, { colors: C, points: 'beyond' });
  ok(r2.dots === 0, 'beyond the whiskers: none here, got ' + r2.dots);
  ok(D.boxesNeed(640, BOXES, {}) === r.need, 'boxesNeed');
});

check('ISI rows: the tallest bar reaches its row\'s top; n and max; one row a count axis', function () {
  const H = function (counts) { const e = []; for (let i = 0; i <= counts.length; i++) e.push(i * 10); const n = counts.reduce(function (a, b) { return a + b; }, 0); return { edges_ms: e, counts: counts, density: null, n_intervals: n + 1, n_in_window: n }; };
  const data = { '4': H([1, 5, 2, 0, 0, 0, 0, 0, 0, 0]), '8': H([0, 0, 9, 3, 0, 0, 0, 0, 0, 1]), '9': H([0, 0, 0, 0, 0, 0, 0, 0, 0, 0]) };
  const ctx = recorder(), r = D.isiRows(ctx, RECT, data, { colors: C });
  [0, 1].forEach(function (i) { const row = r.rows[i], bars = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.muted && o.y >= row.y0 - 1e-9 && o.y + o.h <= row.y1 + 1e-9; });
    const tall = bars.reduce(function (a, b) { return b.h > a.h ? b : a; }); near(tall.y, row.top, 1e-9, 'tallest bar'); near(tall.y + tall.h, row.y1, 1e-9, 'bar base'); });
  ok(r.rows[0].label === 'n 8 \u00b7 max 5' && r.rows[1].label === 'n 13 \u00b7 max 9' && r.rows[2].n === 0, 'labels ' + r.rows.map(function (x) { return x.label; }));
  const t = ctx.ops.filter(function (o) { return o.op === 'fillText'; }).map(function (o) { return o.t; });
  ok(t.indexOf('electrode') >= 0 && t.indexOf('100 ms') >= 0 && t.indexOf('no interval inside the window') >= 0, t.join('|'));
  const ctx1 = recorder(), r1 = D.isiRows(ctx1, RECT, { '8': data['8'] }, { colors: C });
  eqList(r1.rows[0].ticks, [0, 9], 'count axis'); ok(ctx1.ops.some(function (o) { return o.t === 'intervals per bin'; }), 'named');
  const h = r.at(D.linear(0, 100, 46, 588)(25), r.rows[1].y0 + 20); ok(h && h.e === 8 && h.j === 2 && h.k === 9, 'hit ' + JSON.stringify(h));
});

// a map on a 3 x 3 grid, electrode 4 (the centre) removed
const GRID = { rows: 3, cols: 3, pitch_um: 100, cell: {} };
for (let e = 0; e < 9; e++) GRID.cell[String(e)] = [Math.floor(e / 3), e % 3];
function mapData() { const ppp = 2, N = 4, col = [], op = []; for (let i = 0; i < N; i++) { col.push([]); op.push([]); for (let j = 0; j < N; j++) { col[i].push(i + j); op[i].push(i === 0 ? 0 : (j + 1) / N); } }
  const V = [[0, 1, 2], [3, null, 5], [6, 7, 8]], M = [[1, 1, 1], [1, 0, 1], [1, 1, 1]];
  return { colour: col, opacity: op, filled: V, pixel_um: 50, grid: GRID, V: V, M: M, ppp: ppp }; }
check('map: the ramp\'s colour for the field\'s value, alpha for the opacity; outlines everywhere', function () {
  const md = mapData(), ctx = recorder(), r = D.map(ctx, { x: 0, y: 0, w: 300, h: 300 }, md, { colors: C, status: { '4': 'hand' } });
  ok(r.lo === 0 && r.hi === 8, 'ends from the values where M = 1: ' + r.lo + ' ' + r.hi);
  const px = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle !== C.surface && o.s.fillStyle !== C.ground && o.s.fillStyle !== C.accent && o.w < r.pixelSide + 1; });
  ok(px.length === 12 && r.pixels === 12, 'pixels with alpha > 0: ' + px.length);
  const g = r.geo, c00 = g.cell(0, 0), xc = c00.x + g.cs / 2, yc = c00.y + g.cs / 2, pw = r.pixelSide;
  near(pw, g.cs * 2 / 4);
  px.forEach(function (o) { const j = Math.round((o.x - xc) / pw), i = Math.round((yc - o.y) / pw) - 1;
    ok(Math.abs(o.x - Math.round(xc + j * pw)) < 1e-9 && Math.abs(o.x + o.w - Math.round(xc + (j + 1) * pw)) < 1e-9, 'pixel edges');
    ok(o.s.fillStyle === D.ramp(C, 'seq1', md.colour[i][j] / 8), 'colour at ' + i + ',' + j); near(o.s.globalAlpha, md.opacity[i][j], 1e-12, 'alpha'); });
  const outl = ctx.ops.filter(function (o) { return o.op === 'strokeRect'; }); ok(outl.length === 9, 'nine outlines');
  ok(outl.some(function (o) { return o.s.strokeStyle === C.flag; }), 'the removed one keeps its outline');
  const ctx2 = recorder(), r2 = D.map(ctx2, { x: 0, y: 0, w: 300, h: 300 }, md, { colors: C, mode: 'cells' });
  const cells = ctx2.ops.filter(function (o) { return o.op === 'fillRect' && o.w === g.cs - 4; }); ok(cells.length === 8, 'eight cells, the removed one empty');
  const p8 = g.cell(2, 2), h = r2.at(p8.x + 3, p8.y + 3); ok(h && h.e === 8 && h.v === 8, 'hit ' + JSON.stringify(h));
  ok(g.cell(0, 0).y > g.cell(2, 0).y, 'row 0 at the bottom');
});

check('probe, trace, density, legend', function () {
  const ctx = recorder(), r = D.probe(ctx, { x: 0, y: 0, w: 200, h: 200 }, GRID, { colors: C, status: { '1': 'below', '2': 'above' }, selected: [3], regions: [{ center: 4, members: [4] }], focus: 0, showIds: true });
  ok(r.cells.length === 9 && r.at(r.cells[5].x + 2, r.cells[5].y + 2).e === 5, 'probe hit');
  ok(ctx.ops.some(function (o) { return o.op === 'strokeRect' && o.s.dash.join() === '3,2'; }) && ctx.ops.some(function (o) { return o.op === 'strokeRect' && o.s.dash.join() === '1,2'; }), 'styles');
  const T = { fs_hz: 50, regions: [{ center: 1, members: [1] }, { center: 2, members: [2] }], x: f64(Array.from({ length: 200 }, function (_, k) { return k % 10; }).concat(Array.from({ length: 100 }, function () { return 1; })), [2, 150]) };
  const ct = recorder(), rt = D.trace(ct, RECT, T, { colors: C, view: [0, 3], showWindows: true, windows: WIN, marks: [{ t: 1.2, label: 'window 3' }] });
  near(rt.ymax, 9); ok(rt.series.length === 2 && rt.windows.length === 4 && rt.windows.every(function (w) { return w.label === ''; }), 'trace');
  const tl = ct.ops.filter(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.accent; })[0]; near(tl.path[0][1], D.time(RECT, 0, 3)(0.01));
  const cd = recorder(), rd = D.density(cd, RECT, { kde: { xs: [0, 1, 2], f: [0.2, 0.5, 0.1], h: 0.3, n: 3 }, statistics: { '1': { rate_hz: 0 }, '2': { rate_hz: 1.5 }, '3': { rate_hz: null }, '4': { rate_hz: 2 } } }, { colors: C, stat: 'rate_hz', excluded: [4], label: 'Firing rate [Hz]' });
  ok(rd.curve.length === 3 && rd.rug.length === 2 && rd.n === 3, 'density');
  near(rd.curve[1].y, 22, 1e-9, 'the peak at the top');
  const rn = D.density(recorder(), RECT, { kde: null }, { colors: C }); ok(rn.curve.length === 0, 'no curve');
  const lg = D.legend.ramp(recorder(), { x: 0, y: 0, w: 200, h: 30 }, { colors: C, name: 'div', lo: -30.2, hi: 30.2, unit: '\u00b5V' });
  ok(lg.labels.length === 2 && lg.labels[0] === '-30.2 \u00b5V' && lg.labels[1] === '+30.2 \u00b5V', 'legend ' + lg.labels);
  const lb = D.legend.scaleBar(recorder(), 10, 100, { colors: C, value: 50, ppu: 0.5, unit: 'uV' }); ok(lb.len === 25 && lb.label === '50 \u00b5V', 'bar');
});

check('block 73: the histogram under the density, its bars count / (n x width) on the density\'s scale', function () {
  const K = { xs: [0, 1, 2], f: [0.2, 0.5, 0.1], h: 0.3, n: 3 }, top = RECT.y + 22, base = RECT.y + RECT.h - 40;
  const X = D.linear(0, 2, RECT.x + 14, RECT.x + RECT.w - 14);
  const cases = [
    { counts: [1, 0, 2], edges: [0, 0.5, 1.5, 2], n: 3 },                       // a bar above the curve's peak
    { counts: Int32Array.from([3, 5, 2, 0]), edges: Float64Array.from([0, 0.5, 1, 1.5, 2]), n: 40 }  // all under it
  ];
  cases.forEach(function (H, ci) {
    const ctx = recorder(), r = D.density(ctx, RECT, { kde: K, histogram: H }, { colors: C });
    const k = Array.from(H.counts), e = Array.from(H.edges), d = k.map(function (c, j) { return c / (H.n * (e[j + 1] - e[j])); });
    const fm = Math.max(0.5, Math.max.apply(null, d)), ppu = (base - top) / fm;
    near(r.fmax, fm, 1e-12, 'scale top ' + ci);
    ok(r.bars.length === k.length, 'one bar per bin ' + ci);
    const rects = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent3; });
    ok(rects.length === k.filter(function (c) { return c > 0; }).length, 'a rectangle per non-empty bin ' + ci);
    let q = 0;
    r.bars.forEach(function (b, j) {
      near(base - b.y0, d[j] * ppu, 1e-9, 'bar height ' + ci + '/' + j); near(b.y1, base); near(b.x0, X(e[j]), 1e-9); near(b.x1, X(e[j + 1]), 1e-9);
      if (!k[j]) return; const o = rects[q++];
      near(o.h, d[j] * ppu, 1e-9, 'drawn height ' + ci + '/' + j); near(o.y + o.h, base, 1e-9, 'on the base line'); ok(o.x >= X(e[j]) && o.x + o.w <= X(e[j + 1]), 'inside its bin');
    });
    // the curve on the same scale, drawn after the bars (above them)
    r.curve.forEach(function (p, i) { near(p.y, base - K.f[i] * ppu, 1e-9, 'curve on the scale ' + ci); });
    const iBar = ctx.ops.findIndex(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent3; });
    const iCurve = ctx.ops.findIndex(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.ink && o.path.length === 3; });
    ok(iBar >= 0 && iCurve > iBar, 'the bars under the curve ' + iBar + ' ' + iCurve);
  });
  // without the key: no bar, the curve's peak at the top as before
  [{ kde: K }, { kde: K, histogram: null }].forEach(function (data) {
    const ctx = recorder(), r = D.density(ctx, RECT, data, { colors: C });
    ok(r.bars.length === 0 && !ctx.ops.some(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent3; }), 'nothing drawn');
    near(r.curve[1].y, top); near(r.fmax, 0.5);
  });
});

check('block 74: the bars alone (no curve) on the histogram\'s own axes, count / (n x width); neither: the "no value" line', function () {
  const top = RECT.y + 22, base = RECT.y + RECT.h - 40;
  const cases = [
    { counts: [2, 0, 5, 1], edges: [1, 1.5, 2, 2.5, 3], n: 8 },
    { counts: Int32Array.from([4]), edges: Float64Array.from([6.5, 7.5]), n: 4 },          // all values equal
    { counts: [1, 3, 0, 6, 2], edges: [-4, -1, 0.5, 2, 3, 10], n: 12 }                      // unequal widths
  ];
  cases.forEach(function (H, ci) {
    const ctx = recorder();
    const st = { '1': { rate_hz: 1.2 }, '2': { rate_hz: 2.9 }, '3': { rate_hz: null } };
    const r = D.density(ctx, RECT, { kde: null, histogram: H, statistics: st }, { colors: C, stat: 'rate_hz', label: 'Firing rate [Hz]' });
    const k = Array.from(H.counts), e = Array.from(H.edges), d = k.map(function (c, j) { return c / (H.n * (e[j + 1] - e[j])); });
    const fm = Math.max.apply(null, d), ppu = (base - top) / fm, X = D.linear(e[0], e[e.length - 1], RECT.x + 14, RECT.x + RECT.w - 14);
    near(r.fmax, fm, 1e-12, 'scale top = the largest density ' + ci);
    ok(r.curve.length === 0 && !ctx.ops.some(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.ink && o.s.lineWidth === 1.6; }), 'no curve ' + ci);
    ok(r.bars.length === k.length && r.n === H.n, 'one bar per bin, n ' + ci);
    const rects = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent3; });
    ok(rects.length === k.filter(function (c) { return c > 0; }).length, 'a rectangle per non-empty bin ' + ci);
    let q = 0;
    r.bars.forEach(function (b, j) {
      near(base - b.y0, d[j] * ppu, 1e-9, 'bar height ' + ci + '/' + j); near(b.x0, X(e[j]), 1e-9); near(b.x1, X(e[j + 1]), 1e-9);
      if (!k[j]) return; const o = rects[q++];
      near(o.h, d[j] * ppu, 1e-9, 'drawn height ' + ci + '/' + j); near(o.y + o.h, base, 1e-9, 'on the base line');
    });
    // the tallest bar reaches the top; the axis runs from the first edge to the last
    near(Math.min.apply(null, r.bars.map(function (b) { return b.y0; })), top, 1e-9, 'tallest at the top ' + ci);
    near(r.bars[0].x0, RECT.x + 14, 1e-9); near(r.bars[r.bars.length - 1].x1, RECT.x + RECT.w - 14, 1e-9);
    const texts = ctx.ops.filter(function (o) { return o.op === 'fillText'; }).map(function (o) { return o.t; });
    ok(texts.indexOf('n ' + H.n) >= 0, 'n written ' + ci);
    ok(r.rug.length === 2, 'rug: the two defined values ' + ci);
    r.rug.forEach(function (g) { near(g.x, X(g.v), 1e-9, 'rug on the bars\' scale'); });
    // the pointer reads the bar's density
    const j = d.indexOf(fm), h = r.at((r.bars[j].x0 + r.bars[j].x1) / 2, (top + base) / 2);
    ok(h && Math.abs(h.f - fm) < 1e-12, 'at() gives the bar\'s density ' + ci);
  });
  // neither: the "no value" line, nothing else
  [{ kde: null }, { kde: null, histogram: null }, {}].forEach(function (data, ci) {
    const ctx = recorder(), r = D.density(ctx, RECT, data, { colors: C });
    const texts = ctx.ops.filter(function (o) { return o.op === 'fillText'; });
    ok(r.curve.length === 0 && r.bars.length === 0 && texts.length === 1 && /no curve/.test(texts[0].t) && r.at(1, 1) === null, 'no value line ' + ci);
    ok(!ctx.ops.some(function (o) { return (o.op === 'fillRect' && o.s.fillStyle === C.accent3) || o.op === 'stroke'; }), 'no bar, no line ' + ci);
  });
});

// ------------------------------------------------------------------ block 54: the session page's drawings
const R54 = { x: 0, y: 0, w: 516, h: 60 };
function fills(ctx, color) { return ctx.ops.filter(function (o) { return o.op === 'fill' && o.s.fillStyle === color; }); }
check('block 54 interval: the pooled bar and median on the bounds, the windows\' medians as dots, the flagged ones as triangles', function () {
  const ctx = recorder();
  const r = D.interval(ctx, R54, { name: 'g_E', unit: 'nS', bounds: [0, 10], pooled: { q05: 2, q50: 5, q95: 8 }, windows_q50: [4, 5, 6], flag: [false, true, false] }, { colors: C });
  const X = function (v) { return 8 + v / 10 * (516 - 16); };
  near(r.bar.x05, X(2)); near(r.bar.x50, X(5)); near(r.bar.x95, X(8));
  const med = ctx.ops.filter(function (o) { return o.op === 'fillRect' && o.s.fillStyle === C.accent; });
  ok(med.length === 1 && Math.abs(med[0].x + 1 - X(5)) < 1e-9 && med[0].w === 2, 'the median mark at X(q50)');
  const bar = ctx.ops.filter(function (o) { return o.op === 'fill' && o.s.fillStyle === C.accent && Math.abs(o.s.globalAlpha - 0.3) < 1e-9; });
  ok(bar.length === 1 && Math.abs(bar[0].path[0][1] - X(2)) < 1e-9 && Math.abs(bar[0].path[0][3] - (X(8) - X(2))) < 1e-9, 'the bar from X(q05) to X(q95)');
  const dots = fills(ctx, C.ink).filter(function (o) { return o.path[0][0] === 'A'; });
  eqList(dots.map(function (o) { return o.path[0][1]; }), [X(4), X(6)], 'two dots at the unflagged medians');
  const tri = ctx.ops.filter(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.flag; });
  ok(tri.length === 1 && Math.abs(tri[0].path[0][1] - X(5)) < 1e-9 && tri[0].path.length === 4, 'one hollow triangle at the flagged median');
  eqList(r.dots.map(function (d) { return [d.i, d.flag]; }), [[0, false], [1, true], [2, false]], 'the dots in order');
  const lab = ctx.ops.filter(function (o) { return o.op === 'fillText'; }).map(function (o) { return o.t; });
  eqList(lab, ['0', '10 nS'], 'the axis\'s ends, the unit after the last');
  const hit = r.at(r.dots[2].x, r.dots[2].y); ok(hit && hit.i === 2 && hit.v === 6, 'at() a dot');
  const u = D.interval(recorder(), R54, { unit: '1', bounds: null, pooled: { q05: 0.1, q50: 0.5, q95: 0.9 }, windows_q50: f64([0.2, 0.3], [2]) }, { colors: C });
  ok(u.lo === 0 && u.hi === 1 && u.dots.length === 2, 'no bounds: the unit box; a typed array of medians');
});
check('block 54 marginal and pairs: one dot per draw at the scale\'s pixel', function () {
  const ctx = recorder(), vals = [0.1, 0.5, 0.9, 0.25];
  const m = D.marginal(ctx, R54, { values: vals, q05: 0.1, q50: 0.4, q95: 0.9, bounds: [0, 1] }, { colors: C });
  ok(m.dots.length === 4, 'four draws'); m.dots.forEach(function (d, i) { near(d.x, 8 + vals[i] * 500); });
  const c2 = recorder(), P = D.pairs(c2, { x: 0, y: 0, w: 300, h: 300 }, { x: [0, 1, 0.5], y: [0, 1, 0.25], xb: [0, 1], yb: [0, 2], xname: 'a', yname: 'b', yunit: 'Hz' }, { colors: C });
  ok(P.n === 3, 'three points'); const side = Math.min(300 - 56, 300 - 48);
  near(P.X(1), 44 + side); near(P.Y(0), 14 + side); near(P.Y(2), 14);
  const pts = fills(c2, C.ink).map(function (o) { return [o.path[0][1], o.path[0][2]]; });
  eqList(pts, [[P.X(0), P.Y(0)], [P.X(1), P.Y(1)], [P.X(0.5), P.Y(0.25)]], 'the points');
  ok(c2.ops.some(function (o) { return o.op === 'fillText' && o.t === 'b [Hz]'; }), 'the y quantity with its unit');
});
check('block 54 windowGrid: a cell per window at its subregion\'s row and its index, flagged cells and the selection', function () {
  const ctx = recorder(), W = { subregion: [0, 0, 1, 1, 1], window_idx: [0, 1, 0, 1, 2], t_start_s: [0, 2, 0, 2, 4], flag: [false, true, false, false, false], n_sub: 2 };
  const g = D.windowGrid(ctx, { x: 0, y: 0, w: 330, h: 80 }, W, { colors: C, selected: 3 });
  ok(g.cells.length === 5 && g.rows === 2 && g.cols === 3, 'cells, rows, cols');
  const cw = (330 - 6 - 24) / 3, rowh = Math.min(30, (80 - 12) / 2);
  g.cells.forEach(function (q) { near(q.x, 24 + W.window_idx[q.i] * cw); near(q.y, 10 + W.subregion[q.i] * rowh); });
  ok(g.cells[1].flag && !g.cells[0].flag, 'flag');
  const fl = fills(ctx, C.flag); ok(fl.length === 2, 'a flagged cell and its triangle: ' + fl.length);
  const sel = ctx.ops.filter(function (o) { return o.op === 'strokeRect' && o.s.strokeStyle === C.ink; });
  ok(sel.length === 1 && Math.abs(sel[0].x - (g.cells[3].x - 2.5)) < 1e-9, 'the selection framed');
  const h = g.at(g.cells[4].x + 2, g.cells[4].y + 2); ok(h && h.i === 4 && h.t === 4, 'at() a cell');
  eqList(fills(ctx, C.ink), [], 'nothing else filled in the ink');
  ok(D.windowGrid(recorder(), R54, { subregion: [], window_idx: [], t_start_s: [] }, { colors: C }).cells.length === 0, 'no window');
});
check('block 54 members, curves, trials: dots and lines at the scale\'s pixels', function () {
  const ctx = recorder(), rc = { x: 0, y: 0, w: 400, h: 120 };
  const m = D.members(ctx, rc, { members: [{ member: 0, gate_p: 0.2 }, { member: 1, gate_p: 0.9 }], alpha: 0.05 }, { colors: C });
  const X = function (p) { return 58 + p * (400 - 10 - 58); };
  eqList(m.rows.map(function (r) { return r.x; }), [X(0.2), X(0.9)], 'gate p on [0, 1]');
  ok(ctx.ops.some(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.flag && o.s.dash.length === 2 && Math.abs(o.path[0][1] - X(0.05) - 0.5) < 1e-9; }), 'alpha dashed');
  const c2 = recorder(), cv = D.curves(c2, rc, { members: [{ epoch: [0, 1, 2], val_npe: [3, 2, 1] }, { epoch: [0, 1, 2], val_npe: [4, null, 2] }] }, { colors: C });
  ok(cv.lo === 1 && cv.hi === 4 && cv.lines[0].points === 3 && cv.lines[1].points === 2, 'curves: range and points');
  const ln = c2.ops.filter(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.ink && Math.abs(o.s.globalAlpha - 0.8) < 1e-9; });
  ok(ln.length === 2 && JSON.stringify(ln[0].s.dash) !== JSON.stringify(ln[1].s.dash), 'two lines, two dashes');
  ok(ln[1].path.filter(function (q) { return q[0] === 'M'; }).length === 2, 'a null breaks the line');
  near(ln[0].path[0][1], 46); near(ln[0].path[0][2], 20 + (120 - 40) * (1 - (3 - 1) / 3));
  const c3 = recorder(), tr = D.trials(c3, rc, { objective: 'nll', chosen: 'b', trials: [{ trial_id: 'a', nll: 2 }, { trial_id: 'b', nll: 1 }, { trial_id: 'c', nll: null, status: 'failed' }] }, { colors: C });
  ok(tr.dots === 2 && tr.chosen, 'two dots, the chosen one');
  const Xt = D.linear(1, 3, 50, 386); near(tr.chosen.x, Xt(2));
  ok(fills(c3, C.flag).length === 1, 'the diamond in the attention colour');
});
check('block 54 device: the electrodes at their positions (aspect kept), the statistic on seq1, regions, exclusion, selection', function () {
  const ctx = recorder(), E = [{ id: 1, x: 0, y: 0 }, { id: 2, x: 60, y: 0 }, { id: 3, x: 0, y: 60 }, { id: 4, x: 60, y: 60 }];
  const d = D.device(ctx, { x: 0, y: 0, w: 248, h: 128 }, { electrodes: E, values: { '1': 0, '2': 1, '3': 2, '4': null }, regions: [{ index: 0, center: 1, members: [1, 2] }] },
    { colors: C, excluded: [3], selected: 2, region: 0 });
  const k = Math.min(240 / 120, 120 / 120), ox = (248 - 120 * k) / 2 + 30 * k, oy = (128 - 120 * k) / 2 + 30 * k;
  eqList(d.cells.map(function (q) { return [q.e, q.x, q.y]; }), [[1, ox, oy + 60 * k], [2, ox + 60 * k, oy + 60 * k], [3, ox, oy], [4, ox + 60 * k, oy]], 'y upward, aspect kept');
  ok(d.lo === 0 && d.hi === 2, 'the values\' range');
  ok(fills(ctx, D.ramp(C, 'seq1', 0)).length === 1 && fills(ctx, D.ramp(C, 'seq1', 1)).length === 1 && fills(ctx, D.ramp(C, 'seq1', 0.5)).length === 1, 'ramp colours');
  ok(ctx.ops.some(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.flag; }), 'excluded outlined in the attention colour');
  ok(ctx.ops.some(function (o) { return o.op === 'stroke' && o.s.strokeStyle === C.ink && o.s.lineWidth === 2 && Math.abs(o.path[0][1] - (ox + 60 * k)) < 1e-9; }), 'selected ring');
  ok(ctx.ops.some(function (o) { return o.op === 'fillText' && o.t === '1'; }), 'the region numbered');
  const h = d.at(ox, oy); ok(h && h.e === 3, 'at() an electrode');
});

// ------------------------------------------------------------------ the server's own data (optional fixture)
const fixture = process.argv[2];
if (fixture) {
  const api = await import(join(WEB, 'api.js'));
  const F = api.decode(JSON.parse(readFileSync(fixture, 'utf8')));
  check('fixture: every panel drawn from block 67 and 70 values as the server sends them', function () {
    const v = F.view, ids = Object.keys(F.spikes).map(Number).sort(function (a, b) { return a - b; });
    let want = 0; ids.forEach(function (e) { Array.from(F.spikes[e]).forEach(function (t) { if (t >= v[0] && t < v[1]) want++; }); });
    ok(ids.some(function (e) { return F.spikes[e].shape; }), 'some train arrives as a typed array');
    const r = D.raster(recorder(), RECT, { spikes: F.spikes, bursts: F.bursts, windows: F.windows || null }, { colors: C, view: v, showBursts: true, showWindows: true });
    ok(r.dots === want, 'raster dots ' + r.dots + ' vs ' + want); ok(r.bands > 0, 'bursts drawn');
    const bx = D.boxes(recorder(), { x: 0, y: 0, w: 640, h: 600 }, F.boxes, { colors: C });
    ok(bx.boxes.length === Object.keys(F.boxes.stats).length && bx.dots > 0, 'boxes');
    bx.boxes.forEach(function (b) { const S = F.boxes.stats[b.stat]; b.rows.forEach(function (row, q) { const B = S.rows[q].box; if (B) ok(row.n === B.n && row.dots.length === Object.keys(S.rows[q].values).filter(function (e) { return S.rows[q].values[e] !== null; }).length, 'dots per row ' + b.stat); }); });
    const is = D.isiRows(recorder(), RECT, F.isi, { colors: C }); ok(is.rows.length === Object.keys(F.isi).length && is.bars > 0, 'isi');
    const mp = D.map(recorder(), { x: 0, y: 0, w: 300, h: 300 }, F.map, { colors: C }); ok(mp.pixels > 0 && mp.cells.length === Object.keys(F.grid.cell).length, 'map');
    ok(F.map.colour.shape || Array.isArray(F.map.colour), 'map field');
    const pr = D.probe(recorder(), { x: 0, y: 0, w: 300, h: 300 }, F.grid, { colors: C }); ok(pr.cells.length === Object.keys(F.grid.cell).length, 'probe');
    const de = D.density(recorder(), RECT, { kde: F.kde, statistics: F.statistics }, { colors: C, stat: 'rate_hz' }); ok(de.curve.length === F.kde.xs.length && de.rug.length > 0, 'density');
    const rl = D.raw(recorder(), RECT, F.raw_lines, { colors: C, view: v, spikes: F.spikes, showThreshold: true }); ok(rl.mode === 'lines' && rl.scale.A > 0, 'raw lines');
    const rm = D.raw(recorder(), RECT, F.raw_map, { colors: C, view: v }); ok(rm.mode === 'map' && rm.cells === F.raw_map.electrodes.length * F.raw_map.min.shape[1], 'raw map');
    if (F.trace) { const tr = D.trace(recorder(), RECT, F.trace, { colors: C, view: v, windows: F.windows, showWindows: true }); ok(tr.series.length === F.trace.regions.length && tr.ymax > 0, 'trace'); }
  });
}

let bad = 0;
results.forEach(function (r) { if (r[0] !== 'PASS') bad++; console.log(r[0] + ' ' + r[1]); });
console.log((results.length - bad) + ' of ' + results.length + ' checks pass');
process.exit(bad ? 1 : 0);
