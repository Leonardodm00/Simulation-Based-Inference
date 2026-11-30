// Drive the BUILT analysis frame's logic (my stand-in runtime) and dump what it computes and draws.
const { loadComponent, fakeCanvas } = require('./lib.js'); const fs = require('fs');
const { Component, props } = loadComponent(process.argv[2]);
let clock = 1e12; const timers = [];
function mk(extraProps, state) { const c = new Component(Object.assign({}, props, extraProps || {}));
  c._hostExtra = { now: () => clock, setTimeout: (f) => { timers.push(f); return timers.length; }, clearTimeout() {}, raf: () => 0, caf() {}, reduced: true };
  c.state = Object.assign({}, state || {}); return c; }
function settle(c) { for (let i = 0; i < 20; i++) { c._sync(); c._finishNow(); clock += 1e6; c._tick(); if (!Object.keys(c._jobs()).length) break; } }
const out = { stats: {}, maps: [], well: [], box: [], isi: [], raw: [], pooled: [], layout: [], status: [], drawn: {} };
const c0 = mk(); const D = c0._data();
const recs = D.recordings.map((r, i) => r.recording.name);
const TH2 = { a: 0.1, b: 0.25, g: 0.4, dmin: 0.05, m: 4 };
recs.forEach((name, i) => { const C = c0._coreAt(i), T = C.T_REC;
  const spans = [[0, T], [3.7, 17.2], [0, 1.0]]; out.stats[name] = { T: T, MFR: C.MFR, cases: [] };
  spans.forEach(sp => [C.BURST_DEFAULT, TH2].forEach(th => { const S = C.statistics(sp[0], sp[1], th); const o = {};
    Object.keys(S).forEach(e => { const q = S[e]; o[e] = { count: q.count, rate: q.rate, cv: q.cv, misi: q.misi, bcount: q.bcount, brate: q.brate, bshare: q.bshare, b: q.bursts.map(b => [b.p, b.q]) }; });
    out.stats[name].cases.push({ span: sp, th: th, S: o }); }));
  // status with exclusions
  out.status.push({ rec: name, excl: [C.R.ids[5], C.R.ids[17], C.R.ids[60]], st: C.status([C.R.ids[5], C.R.ids[17], C.R.ids[60]], C.THETA, C.MAXHZ), theta: C.THETA, maxhz: C.MAXHZ });
});
// the map, on culture_01 with several removal patterns
const C = c0._coreAt(0), S = C.statistics(0, C.T_REC, C.BURST_DEFAULT), P = C.P, ids = C.R.ids;
const idAt = (r, q) => ids.filter(e => C.R.coords[e][0] === r && C.R.coords[e][1] === q)[0];
const pats = { none: [], single: [idAt(5, 5)], block: [idAt(4, 4), idAt(4, 5), idAt(5, 4), idAt(5, 5), idAt(6, 4), idAt(6, 5)], corner: [idAt(0, 0), idAt(0, 1), idAt(1, 0)],
  row: Array.from({ length: P }, (_, q) => idAt(7, q)), allbutone: ids.filter(e => e !== idAt(3, 8)) };
const st0 = C.status([], C.THETA, C.MAXHZ);
Object.keys(pats).forEach(pn => ['rate', 'cv', 'brate'].forEach(stat => [0, 30].forEach(sm => {
  const ex = {}; pats[pn].forEach(e => ex[e] = true); const st = C.status(pats[pn], C.THETA, C.MAXHZ);
  const vals = {}; ids.forEach(e => vals[e] = st[e] === 'ok' ? S[e][stat] : null);
  const F = C.mapField(vals, sm); if (pn !== 'none' && pn !== 'single' && stat !== 'rate' && sm) return;
  out.maps.push({ pat: pn, stat, sm, vals, F: F ? { Vs: F.Vs.map(r => Array.from(r)), col: F.col.map(r => Array.from(r)), op: F.op.map(r => Array.from(r)), N: F.N, ps: F.ps, lo: F.lo, hi: F.hi } : null });
})));
// the map as drawn (interp, smoothing 30) through the component: colours and alphas of the pixels
['interp', 'cells'].forEach(mode => [0, 30].forEach(sm => { const c = mk({ layer: 'expert' }, { mapMode: mode, mapSmooth: sm, mapStat: 'rate', excl: pats.block }); settle(c);
  const log = []; const cv = fakeCanvas(300, 300, log); c._CV = { map: { el: cv, L: {} } }; c._redraw();
  const fills = log.filter(x => x[0] === 'fillRect').map(x => [x[1][0], x[1][1], x[1][2], x[1][3], x[2], x[4]]);
  out.drawn['map_' + mode + '_' + sm] = { hits: { pixels: c._hits.map.pixels }, fills: fills, range: c._range(c._S(), 'rate'), pal: c._tok().seq1, ground: c._tok().ground, statusOf: c._status() }; }));
// whole well and KDE
['rate', 'cv', 'misi', 'brate', 'bshare'].forEach(stat => [0.5, 1, 2].forEach(cc => [10, 20, 40].forEach(bins => { if (bins !== 20 && cc !== 1) return;
  const c = mk({ layer: 'expert' }, { mapStat: stat, wellSmooth: cc, wellBins: bins }); settle(c); const M = c._wellModel(c._S());
  out.well.push({ stat, c: cc, bins, vals: M.vals, W: M.W, K: M.K }); })));
// box plots, one recording and two, both dots options, and a span
[[null, 'all'], [['culture_01', 'culture_02'], 'all'], [['culture_01', 'culture_02'], 'beyond'], ['span', 'all'], ['span2', 'all']].forEach(([cmp, pts]) => {
  const stt = { stats_points: pts }; if (Array.isArray(cmp)) stt.stats_compare = cmp; if (cmp === 'span') { stt.stats_compare = ['culture_01', 'culture_02']; stt.span = [5, 28]; }
  if (cmp === 'span2') { stt.stats_compare = ['culture_01', 'culture_02']; stt.span = [25, 30.00002967332635]; }
  const c = mk({ layer: 'expert', preset: 'Bursts', mode: 'Bursts' }, stt); settle(c);
  const items = c._statsModel(c._S()); const log = []; const cv = fakeCanvas(520, 600, log); c._CV = { stats: { el: cv, L: {} } }; c._redraw();
  const texts = log.filter(x => x[0] === 'fillText').map(x => x[1][0]);
  out.box.push({ cmp, pts, span: c._span(), names: c._cmpNames(), spans: c._cmpNames().map(n => [n, n === c._recKey() ? c._span() : c._cmpSpan(n)]), items: items.map(it => ({ key: it.key, label: it.label, unit: it.unit, rows: it.rows.map(r => ({ name: r.name, B: r.B, pts: r.pts })) })), hits: c._hits.stats, texts });
});
// ISI
[[100, 1], [50, 2.5], [30, 0.7]].forEach(([W, B]) => [ids[0], ids[13], ids[77]].forEach(e => [[0, C.T_REC], [2, 11.5]].forEach(sp => {
  out.isi.push({ e, W, B, sp, H: C.isiHist(e, sp[0], sp[1], W, B) }); })));
{ const c = mk({ layer: 'expert', preset: 'Spikes', mode: 'Spikes' }, { sel: [ids[13], ids[77], ids[100]] }); settle(c); const log = []; c._CV = { isi: { el: fakeCanvas(500, 400, log), L: {} } }; c._redraw();
  out.drawn.isi3 = { hits: c._hits.isi, texts: log.filter(x => x[0] === 'fillText').map(x => x[1][0]) };
  const c2 = mk({ layer: 'expert', preset: 'Spikes', mode: 'Spikes' }, { sel: [ids[13]] }); settle(c2); const log2 = []; c2._CV = { isi: { el: fakeCanvas(500, 300, log2), L: {} } }; c2._redraw();
  out.drawn.isi1 = { hits: c2._hits.isi, texts: log2.filter(x => x[0] === 'fillText').map(x => x[1][0]) }; }
// raw traces: rawMode, cells, columns, clim
out.rawMode = [63, 64, 65, 144].map(n => [n, C.rawMode(n, 'auto'), C.rawMode(n, 'line'), C.rawMode(n, 'map')]);
const fr = C.fullRes(); out.fullRes = fr;
const E = C.envelope(); out.env = { C: E.C, noise: Array.from(E.noise), thr: E.thr, bnd: E.bnd };
const vws = [[0, C.T_REC, 600], [3.1, 4.7, 333], [fr[0], fr[1], 200], [fr[0] + 0.005, fr[0] + 0.03, 250]];
[ids[0], ids[13], ids[77], ids[143]].forEach(e => vws.forEach(([v0, v1, nc]) => { out.raw.push({ e, v0, v1, nc, inside: C.mapInside(v0, v1), cells: C.mapCells(e, v0, v1, nc), cols: C.columns(e, v0, v1, nc).map(q => [q[0], q[1]]) }); }));
out.clim = { all: C.clim(ids), some: C.clim([ids[0], ids[13], ids[77]]), ids_some: [ids[0], ids[13], ids[77]] };
// raster drawn in raw view: lines (selection of 10) and map (all), with bursts
[['line', ids.slice(0, 10)], ['map', null]].forEach(([m, sel]) => [false, true].forEach(sb => { const stt = { rView: 'raw', showBursts: sb }; if (sel) { stt.sel = sel; stt.rSel = 'selected'; }
  const c = mk({ layer: 'expert' }, stt); settle(c); const log = []; c._CV = { raster: { el: fakeCanvas(900, 420, log), L: {} } }; c._redraw();
  const H = c._hits.raster; out.drawn['raster_' + m + (sb ? '_b' : '')] = { units: c._rasterUnits(), win: c._win(), hits: { lineScale: H.lineScale, mapN: H.mapN, mapC: H.mapC, mapColours: H.mapColours, stripes: H.stripes, overlines: H.overlines, dots: H.dots, axes: H.axes, rows: H.rows.slice(0, 3) },
    texts: log.filter(x => x[0] === 'fillText').map(x => x[1][0]), strokesInk: log.filter(x => x[0] === 'stroke').length, fillRectAlpha: log.filter(x => x[0] === 'fillRect' && x[4] !== 1).map(x => [x[4], x[2]]).slice(0, 5), TL: c._dr().TL, TR: c._dr().TR, rv: c._rawMode(c._rasterUnits().length) }; }));
// pooled trace
out.pooled.push({ members: ids.slice(), x: Array.from(C.pooled(ids).x) });
// layout: every arrangement at three sizes, presets' slots
const AR = c0._ARRS();
fs.writeFileSync(process.argv[3], JSON.stringify(out));
console.log('ok', Object.keys(out).map(k => k + ':' + (Array.isArray(out[k]) ? out[k].length : typeof out[k])).join(' '));
