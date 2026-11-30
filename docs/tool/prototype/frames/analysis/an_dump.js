// node an_dump.js : the INPUTS of the reference (an_cases.json) for an_ref.py -- the spans, the burst thresholds,
// seeded and hand-made spike trains for the burst detector's edge cases, the ISI views' parameters, the electrode
// sets of the pooled trace, the value grids of the map and the values of the whole-well panel. The trains of the
// recording are not dumped: an_ref.py reads them from an_data.json itself. The OUTPUTS are computed independently.
const fs = require('fs');
const D = JSON.parse(fs.readFileSync(__dirname + '/an_data.json', 'utf8'));
const A = require(__dirname + '/an_core.js')(D.recordings[0]);
const R = A.R, T = A.T_REC, out = { spans: [], thresholds: [], trains: [], isi: [], traces: [], maps: [], wells: [], kde: [], boxes: [], env: [], rawmap: [] };
out.spans = [[0, T], [5, 15.5], [0, 3], [T / 2, T], [12.25, 12.75], [1.111, 29.07]];
out.thresholds = [
  A.BURST_DEFAULT,
  { a: 0.1, b: 0.25, g: 0.4, dmin: 0.05, m: 5 },       // g > b: the merging is active
  { a: 0.3, b: 0.3, g: 0.0, dmin: 0.0, m: 2 },         // a = b, no gap, no duration
  { a: 0.05, b: 0.6, g: 1.0, dmin: 0.2, m: 4 },
  { a: 0.17, b: 0.17, g: 0.17, dmin: 0.01, m: 3 }];
// seeded trains (mulberry32) of four kinds, and the edge cases of shared/bursts.md
const u = A.rng(20261130);
function poissonTrain(rate, Tt) { const t = []; let x = 0; for (;;) { x += -Math.log(1 - u()) / rate; if (x >= Tt) break; t.push(x); } return t; }
function burstyTrain(Tt) { const t = []; let x = 0; while (x < Tt) { x += 0.2 + 4 * u(); const k = 1 + Math.floor(u() * 12); for (let j = 0; j < k; j++) { x += 0.002 + 0.25 * u() * u(); if (x < Tt) t.push(x); } } return t; }
function gridTrain(n) { const v = [0.0, 0.005, 0.01, 0.17, 0.2, 0.3, 0.31, 0.5, 1.0]; const t = []; let x = 0; for (let i = 0; i < n; i++) { x += v[Math.floor(u() * v.length)]; t.push(x); } return t; }
const add = (name, t, span) => out.trains.push({ name, t, span: span || [0, Math.max(1, (t.length ? t[t.length - 1] : 0) + 1)] });
for (let k = 0; k < 40; k++) { add('poisson ' + k, poissonTrain(0.2 + 20 * u(), 60)); add('bursty ' + k, burstyTrain(60)); add('grid ' + k, gridTrain(Math.floor(u() * 60))); }
add('empty', []); add('one spike', [1.0]); add('two spikes', [1.0, 1.05]); add('three equal times', [2.0, 2.0, 2.0]);
add('three spikes in 0.1 s', [0.0, 0.05, 0.1]); add('m - 1 spikes fast', [1, 1.01, 1.02].map(Number));
add('regular 8 Hz (all intervals below a)', Array.from({ length: 80 }, (_, i) => i * 0.125));
add('regular 5 Hz (intervals 0.2 s: above a, below b)', Array.from({ length: 50 }, (_, i) => i * 0.2));
add('intervals exactly a', Array.from({ length: 6 }, (_, i) => i * 0.17)); add('intervals exactly b', [0, 0.1, 0.4, 0.5, 0.6].map(Number));
add('gap exactly g', [0, 0.05, 0.1, 0.15, 0.45, 0.5, 0.55, 0.6]);
// a burst crossing the span's start and one crossing its end: only the part inside is seen
const cross = [0.8, 0.9, 0.95, 1.0, 1.05, 1.1, 3.0, 5.0, 5.05, 5.1, 5.15, 5.2, 5.25];
add('burst crossing t0', cross, [1.0, 4.0]); add('burst crossing t1', cross, [2.0, 5.12]); add('both crossings', cross, [0.94, 5.16]);
// the ISI views: every electrode at the defaults on the whole span; selected electrodes with other windows and bins
out.isi.push({ ids: R.ids, span: [0, T], window_ms: 100.0, bin_ms: 1.0 });
[[50, 0.5], [200, 2.5], [30, 0.3], [10, 3], [1000, 7], [100, 1]].forEach(([w, b], k) => out.isi.push({ ids: R.ids.filter((e, i) => i % 7 === k), span: out.spans[k % out.spans.length], window_ms: w, bin_ms: b }));
// the pooled trace of several electrode sets
const st = A.status([], A.THETA, null), an = A.analysed(st);
out.traces = [an, an.slice(0, 1), an.slice(10, 19), R.ids.filter(e => R.spikes[e].length === 0).concat(an.slice(0, 2)), R.ids];
// the map (D-221): value grids with removed electrodes -- the frame's own (statistics with holes) and the contract's
// cases: a single removed electrode, a block, a removed corner, a removed whole row, all but one removed
const S0 = A.statistics(0, T, A.BURST_DEFAULT), S1 = A.statistics(5, 15.5, { a: 0.1, b: 0.25, g: 0.4, dmin: 0.05, m: 5 });
const hand = [R.ids[5], R.ids[40], R.ids[41], R.ids[77], R.ids[143]], st2 = A.status(hand, 0.3, 4.0);
const gridOf = (vals) => { const G = A.grid(vals); return { V: G.V.map(r => Array.from(r)), M: G.M.map(r => Array.from(r)) }; };
const P = A.P, rc = e => R.coords[e], full = {}; R.ids.forEach(e => { full[e] = S0[e].rate; });
const drop = (pred) => { const o = {}; R.ids.forEach(e => { o[e] = pred(rc(e)[0], rc(e)[1]) ? null : full[e]; }); return o; };
const MC = [['frame rate', (() => { const o = {}; R.ids.forEach(e => { o[e] = st[e] === 'ok' ? S0[e].rate : null; }); return o; })()],
  ['frame cv', (() => { const o = {}; R.ids.forEach(e => { o[e] = st[e] === 'ok' ? S0[e].cv : null; }); return o; })()],
  ['frame share, excluded', (() => { const o = {}; R.ids.forEach(e => { o[e] = st2[e] === 'ok' ? S1[e].bshare : null; }); return o; })()],
  ['single removed', drop((r, c) => r === 5 && c === 6)], ['block removed', drop((r, c) => r >= 3 && r <= 6 && c >= 4 && c <= 8)],
  ['corner removed', drop((r, c) => r <= 2 && c <= 2)], ['row removed', drop((r, c) => r === 7)], ['all but one removed', drop((r, c) => !(r === 4 && c === 9))],
  ['none removed', full]];
MC.forEach(([name, vals]) => { const G = gridOf(vals); [0, 30, 60, 120].forEach(w => out.maps.push({ name, V: G.V, M: G.M, smooth_um: w })); });
[['rate', S0, st], ['cv', S0, st], ['bshare', S0, st2], ['misi', S1, st2], ['brate', S1, st], ['count', S1, st2]].forEach(([k, S, ss]) => {
  out.wells.push({ stat: k, values: R.ids.filter(e => ss[e] === 'ok').map(e => S[e][k]) }); });
out.wells.push({ stat: 'constant', values: [2, 2, 2] }, { stat: 'one', values: [0.5] }, { stat: 'none', values: [] });
out.wells.forEach(w0 => { [0.5, 1, 2].forEach(c => out.kde.push({ values: w0.values, c })); out.boxes.push({ values: w0.values }); });
out.boxes.push({ values: [1, 2, 3, 4, 100] }, { values: [5] }, { values: [2, 2, 2, 9] });
// the raw traces: an_ref.py reads every recording's saved samples itself (the whole envelope and the stored windows)
// R6: the map of the raw traces -- views over the whole span, a zoom outside the stored window (the envelope), and a
// zoom inside it (the samples); c over all the electrodes and over a few
out.rawmap = [];
D.recordings.forEach((rec, ri) => { const Tn = rec.recording.n_samples / rec.recording.fs, w = rec.env.win, V = [[0, Tn, 300], [Tn * 0.2, Tn * 0.2 + 1.5, 400]];
  if (w) V.push([w.k0 / rec.recording.fs + 0.005, w.k0 / rec.recording.fs + 0.045, 360]);
  const ids = rec.recording.ids; V.forEach(v => out.rawmap.push({ rec: ri, v0: v[0], v1: v[1], ncol: v[2], few: ids.slice(3, 9) })); });
out.env = D.recordings.map((rec, ri) => ({ rec: ri, cols: rec.env.cols, win: rec.env.win ? { k0: rec.env.win.k0, L: rec.env.win.L } : null }));
out.px_per_pitch = A.PX_PER_PITCH; out.pitch = A.PITCH; out.P = A.P;
fs.writeFileSync(__dirname + '/an_cases.json', JSON.stringify(out));
console.log('cases written:', out.spans.length, 'spans x', out.thresholds.length, 'threshold sets;', out.trains.length, 'trains;', out.isi.length, 'ISI cases;',
  out.traces.length, 'trace sets;', out.maps.length, 'maps;', out.wells.length, 'wells;', out.kde.length, 'densities;', out.boxes.length, 'box plots;', out.env.length, 'envelope blocks;', out.rawmap.length, 'raw-trace map views');
