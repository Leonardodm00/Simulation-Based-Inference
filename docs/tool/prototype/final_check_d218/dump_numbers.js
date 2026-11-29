// Takes the data and the computed numbers out of the two frames (as the frames compute them), for numbers.py.
const { H, drive } = require('./driver.js'); const fs = require('fs');
const TR = JSON.parse(fs.readFileSync(__dirname + '/data/trains.json'));
const arr = a => Array.from(a, x => (x === null || x === undefined || (typeof x === 'number' && isNaN(x))) ? null : x);
const img = I => I.map(r => arr(r));
const which = process.argv[2];
function rnd(seed) { let s = seed >>> 0; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
const PANELS = require('/home/claude/work/proto/shared/panels.json');
function randomZones(r, ids) { const z = {}; const n = 1 + Math.floor(r() * 8); const zs = ['z1','z2','z3','z4','z5','z6','z7','z8']; const pan = ids.slice();
  for (let i = 0; i < n; i++) { const zz = zs[Math.floor(r() * 8)]; if (z[zz]) continue; const k = Math.floor(r() * pan.length); if (!pan.length) break; z[zz] = pan.splice(k, 1)[0]; } return z; }
if (which === 'analysis') {
  const D = drive('analysis', { layer: 'author' }); D.settle(); const c = D.c, C = c._core(), R = C.R;
  const out = { R: { ids: R.ids, coords: R.ids.map(e => R.coords[e]), spikes: R.ids.map(e => R.spikes[e]), fs: R.fs, n_samples: R.n_samples, P: C.P, pitch: C.PITCH, T: C.T_REC }, status: c._status() };
  out.shownStats = c._S();   // what the frame shows (the saved full-span statistics)
  const th2 = { a: 0.1, b: 0.25, g: 0.5, dmin: 0.02, m: 4 };
  out.spans = [[0, C.T_REC, C.BURST_DEFAULT], [2.5, 17.3, C.BURST_DEFAULT], [1.25, 29.0, th2]].map(([t0, t1, th]) => ({ t0, t1, th, S: C.statistics(t0, t1, th) }));
  // ISI
  const iu = R.ids.filter(e => R.spikes[e].length > 20).slice(0, 6);
  out.isi = []; for (const e of iu) for (const [w, b, t0, t1] of [[100, 1, 0, C.T_REC], [50, 0.7, 0, C.T_REC], [30, 2.5, 3, 20], [200, 3, 0, C.T_REC]]) out.isi.push({ e, w, b, t0, t1, H: C.isiHist(e, t0, t1, w, b) });
  // map
  const excl = R.ids.filter((e, i) => i % 17 === 3);
  const st = C.status(excl, C.THETA, C.MAXHZ);
  out.maps = [];
  for (const k of ['rate', 'cv', 'misi', 'brate', 'bshare']) { const S = out.spans[0].S, vals = {}; R.ids.forEach(e => vals[e] = st[e] === 'ok' ? S[e][k] : null);
    const G = C.mapGrid(vals), I = C.interp(G); const o = { k, excl, G: G.map(arr), img: img(I.img), N: I.N, ps: I.ps, sm: {} };
    for (const sm of [30, 60, 120]) { const Q = C.smoothMap(I, sm); o.sm[sm] = { img: img(Q.img), Gv: img(Q.Gv), Gm: img(Q.Gm), sigma: Q.sigma }; }
    o.well = C.wellOf(R.ids.filter(e => st[e] === 'ok').map(e => S[e][k]), 20); out.maps.push(o); }
  // the frame's own map as rendered: drive the state, read what the panel computes
  c.setState({ mapMode: 'interp', mapSmooth: 60, mapStat: 'cv', excl: excl }); D.settle();
  const mk = c._mapKey(), ent = c._got('map', mk); out.frameMap = { key: mk, img: ent ? img(ent.v.img) : null, statusExcl: excl };
  // the whole well as the panel shows it
  out.frameWell = { text: D.text('well-line'), scale: D.text('map-scale') };
  // colour rule
  const DR = c._dr(); const PAL = c._pals().palettes; out.colour = [];
  for (const p of Object.keys(PAL)) for (const r of ['seq1', 'seq2', 'seq3']) for (const u of [0, 0.05, 1 / 6, 0.3, 0.5, 0.77, 5 / 6, 0.99, 1, -0.2, 1.4]) out.colour.push({ p, r, u, c: DR.ramp(PAL[p][r], u) });
  // bursts on the constructed trains
  out.trains = TR.map(t => C.bursts(t.s, t.par));
  // zones
  const ids = Object.keys(PANELS.panels).filter(k => PANELS.panels[k].layouts.includes('analysis'));
  const r = rnd(4242); out.zones = Object.values(PANELS.presets.analysis).concat(Array.from({ length: 300 }, () => randomZones(r, ids))).map(z => ({ z, g: C.geometry(z).rects }));
  fs.writeFileSync(__dirname + '/data/an_dump.json', JSON.stringify(out));
  console.log('analysis dumped', Object.keys(out));
}
if (which === 'bench') {
  const D = drive('bench', { layer: 'author', source: 'trains', preset: 'Activity' }); D.set({ kind: 'trains' }); D.settle(); const c = D.c, B = c._core().B;
  const rec = c._rec(); const out = { R: { ids: rec.ids, coords: rec.ids.map(e => rec.coords[e]), spikes: rec.ids.map(e => Array.from(rec.spikes[e])), fs: rec.fs, T: rec.T_rec, P: rec.P, kind: c._kind() } };
  const sp = c._span(); out.span = sp;
  out.stats = rec.ids.map(e => { const s = B.statsOf(rec.spikes[e], rec.fs, sp.t0, sp.t0 + sp.len, B.BURST_DEFAULT); delete s.times; return s; });
  out.stats2 = rec.ids.map(e => { const s = B.statsOf(rec.spikes[e], rec.fs, 3.3, 77.7, { a: 0.1, b: 0.25, g: 0.5, dmin: 0.02, m: 4 }); delete s.times; return s; });
  out.maps = [];
  for (const id of ['stat_firing_rate', 'stat_cv_isi', 'stat_mean_isi', 'stat_burst', 'stat_burst_spike_fraction', 'stat_burst_count', 'stat_spike_count']) for (const sm of [0, 30, 90]) {
    c.setState({ mapStat: id, mapMode: 'interp', mapSmooth: sm, hand: [rec.ids[5], rec.ids[40]] }); D.settle(); const M = c._mapCells(); if (!M) { out.maps.push({ id, sm, none: true }); continue; }
    const MI = c._mapImage(M); let parts = null; if (sm) { parts = B.smooth2d(B.interpMap(MI.G, M.P, MI.sub), MI.sigmaPx, true); }
    out.maps.push({ id, sm, cells: M.cells, lo: M.lo, hi: M.hi, summary: Object.assign({}, M.summary, { sorted: undefined }), G: MI.G.map(arr), sub: MI.sub, sigmaPx: MI.sigmaPx, img: img(MI.img), Gv: parts ? img(parts.GV) : null, Gm: parts ? img(parts.GM) : null, fam: M.stat.fam,
      hand: c._hand(), mfr: rec.ids.map(e => c._mfr()[e]), thr: c._cfg().mfr_threshold_hz }); }
  const PAL = c._pals(); out.colour = [];
  for (const p of Object.keys(PAL)) for (const r of ['seq1', 'seq2', 'seq3']) for (const [v, lo, hi] of [[0, 0, 1], [0.05, 0, 1], [1 / 6, 0, 1], [0.3, 0, 1], [0.5, 0, 1], [0.77, 0, 1], [5 / 6, 0, 1], [1, 0, 1], [-1, 0, 1], [3, 0, 1], [2, 2, 2], [7, 2, 12]]) out.colour.push({ p, r, v, lo, hi, c: B.rampColor(PAL[p][r], v, lo, hi) });
  out.trains = TR.map(t => B.bursts(t.s, t.par));
  const ids = c._benchPanels(); const r = rnd(9191); out.zones = Object.values(PANELS.presets.bench).concat(Array.from({ length: 300 }, () => randomZones(r, ids))).map(z => ({ z, g: B.zoneLayout(z).rects }));
  fs.writeFileSync(__dirname + '/data/bench_dump.json', JSON.stringify(out));
  console.log('bench dumped', out.maps.length, rec.ids.length, sp);
}
