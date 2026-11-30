// Drive the BUILT workbench frame's logic with my stand-in runtime; dump what it computes and draws.
const { loadComponent, fakeCanvas } = require('./lib.js'); const fs = require('fs');
const { Component, props } = loadComponent(process.argv[2]);
let clock = 1e12, timers = [];
function mk(extraProps, state) { const c = new Component(Object.assign({}, props, extraProps || {}));
  c._hostExtra = { now: () => '2026-11-30 12:00', timer: { set: (f, ms) => { timers.push(f); return timers.length; }, clear: () => {} }, raf: () => 0, caf() {} };
  c.state = Object.assign({}, state || {}); return c; }
function settle(c) { for (let i = 0; i < 4000; i++) { c._sync(); if (!timers.length) { c._sync(); if (!timers.length) break; } const t = timers; timers = []; t.forEach(f => f()); } }
function draw(c, view, w, h) { const log = []; const cv = fakeCanvas(w, h, log); cv.parentElement = null; c._cv = {}; c._cv[view] = cv; c._sig = {}; c._drawAll(0); return { d: (c._lastD || {})[view], log }; }
const out = {};
const arr = x => x ? Array.from(x) : x;
// A: Activity preset on culture_01 (raw): stats over the preview span, map, boxes; trains of every electrode
{ const c = mk({ preset: 'Activity', layer: 'expert' }, {}); settle(c);
  const rec = c._rec(), sp = c._span(), R = c._R.stats; const E = {}; rec.ids.forEach(e => { const x = c._eGet(e); if (x) E[e] = { trains: x.trains, noise: x.noise, thr: x.thr }; });
  out.A = { name: c._recMeta().name, kind: c._kind(), fs: rec.fs, T: rec.T_rec, ids: rec.ids, coords: rec.coords, span: sp, cfg: c._cfg(), bp: c._bp(), ref: c._prop().ref, W: c._W(),
    per: R.data.per, E, mfr: c._mfr(), status: Object.fromEntries(rec.ids.map(e => [e, c._statusOf(e)])), spikesAll: rec.spikes, P: rec.P };
  ['stat_firing_rate', 'stat_cv_isi', 'stat_burst'].forEach(st => [0, 30].forEach(sm => { c.setState({ mapStat: st, mapMode: 'interp', mapSmooth: sm }); const M = c._mapCells(); const I = c._mapImage(M);
    out.A['map_' + st + '_' + sm] = { lo: M.lo, hi: M.hi, cells: M.cells, color: I.color.map(arr), alpha: I.alpha.map(arr), fill: I.fill.V.map(arr), sigmaPx: I.sigmaPx, pitch: M.pitch, stat: M.stat }; }));
  c.setState({ mapStat: 'stat_firing_rate', mapMode: 'interp', mapSmooth: 30 }); const dm = draw(c, 'map', 300, 300);
  out.A.mapDrawn = { fills: dm.log.filter(x => x[0] === 'fillRect' || x[0] === 'putImageData' || x[0] === 'drawImage').slice(0, 20).map(x => [x[0], x[1].length, x[2], x[4]]), nFill: dm.log.filter(x => x[0] === 'fillRect').length, calls: [...new Set(dm.log.map(x => x[0]))] };
  c.setState({ mapMode: 'cells' }); const dc = draw(c, 'map', 300, 300); out.A.mapCellsDrawn = { fills: dc.log.filter(x => x[0] === 'fillRect').map(x => [x[1], x[2], x[4]]) };
  [['all', []], ['beyond', []], ['all', ['culture_02']]].forEach(([p, cmp]) => { c.setState({ statsPoints: p, statsCompare: cmp }); const Bx = c._boxes(); const ds = draw(c, 'stats', 520, 700);
    out.A['box_' + p + '_' + cmp.length] = { boxes: Bx.map(b => ({ name: b.name, key: b.st.key, unit: b.st.unit, rows: b.rows.map(r => ({ rec: r.rec, pts: r.pts, box: r.box, n: r.n, t0: r.t0, t1: r.t1 })) })), cmpList: c._cmpList(), leftOut: c._cmpLeftOut(), geo: ds.d && ds.d.geo, texts: ds.log.filter(x => x[0] === 'fillText').map(x => x[1][0]) }; });
  // S4 edge: span starting after culture_02's end
  c.setState({ t0: 25, statsCompare: ['culture_02'] }); settle(c); out.A.leftOut25 = { span: c._span(), leftOut: c._cmpLeftOut(), T2: c._recs()[1].T, cmp: c._cmpList(), rows: (c._boxes() || [{ rows: [] }])[0].rows.map(r => [r.rec, r.n, r.t0, r.t1]) };
}
// B: Signal preset (raster panel, raw traces): lines, one scale, threshold, dots; and Windows preset
{ const c = mk({ preset: 'Signal', layer: 'expert' }, {}); settle(c); const rd = c._R.raw.data; const dr = draw(c, 'raster', 900, 400);
  const d = dr.d; out.B = { members: rd.members, thr: rd.thr, noise: rd.noise, fs: rd.fs, t0: rd.t0, len: rd.len, env: rd.env.map(x => ({ min: arr(x.min), max: arr(x.max), s0: x.s0, bk: x.bk })), trains: rd.trains, peakV: rd.peakV, tw: c._tw(),
    scale: d && d.scale, thrDrawn: d && d.thrDrawn, axes: d && d.axes, nDots: d && d.dotList && d.dotList.length, mode: c._traceMode(), texts: dr.log.filter(x => x[0] === 'fillText').map(x => x[1][0]), dashes: dr.log.filter(x => x[0] === 'setLineDash').map(x => x[1][0]).slice(0, 4) };
  // the voltage and the band-pass on one electrode (for the SciPy check)
  const K = c._core(), B = K.B, rec = c._rec(), e0 = rd.members[0], a = Math.floor(10 * rec.fs), b = a + 20000;
  out.B.volt = { e: e0, a, b, v: arr(B.voltageSpan(rec, e0, a, b)), sos: B.butterBandSOS(2, 300, 3000, rec.fs), filt: arr(B.sosfiltfilt(B.butterBandSOS(2, 300, 3000, rec.fs), B.voltageSpan(rec, e0, a, b))), seed: rec.seed };
  const cw = mk({ preset: 'Windows', layer: 'expert' }, {}); settle(cw); const WB = cw._winBands(); const dw = draw(cw, 'raster', 900, 400); const dt = draw(cw, 'trace', 900, 200);
  out.C = { WB, T: cw._rec().T_rec, cfg: cw._cfg(), W: cw._W(), drawnRaster: dw.d && dw.d.winDrawn, drawnTrace: dt.d && dt.d.winDrawn, tw: cw._tw(), span: cw._span(), traceTexts: dt.log.filter(x => x[0] === 'fillText').map(x => x[1][0]), rasterAxes: dw.d && dw.d.axes,
    rasterDot: dw.d && dw.d.dotSide, rasterBars: dw.log.filter(x => x[0] === 'fillRect' && x[2] === cw._pals()[cw._pal()].ink).slice(0, 3).map(x => x[1]) };
  // whole-span view with windows (zoom out): t0=0, len max
  cw.setState({ t0: 0, len: 30 }); settle(cw); const dw2 = draw(cw, 'raster', 900, 400); out.C.whole = { span: cw._span(), drawn: dw2.d && dw2.d.winDrawn };
}
// D: culture_02 (spike trains) open
{ const c = mk({ preset: 'Activity', layer: 'expert' }, { rec: 1 }); settle(c); const rec = c._rec();
  out.D = { name: c._recMeta().name, kind: c._kind(), span: c._span(), T: rec.T_rec, per: c._R.stats.data.per, spikesAll: rec.spikes, ids: rec.ids, status: Object.fromEntries(rec.ids.map(e => [e, c._statusOf(e)])), rView: c._rView(), cmpAvail: c._cmpAvail() };
}
fs.writeFileSync(process.argv[3], JSON.stringify(out)); console.log('ok', Object.keys(out));
