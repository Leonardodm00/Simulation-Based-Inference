// node dyn_dump.js [out_dir] : the two planted recordings the Processing layout lists (its _RECDEF: culture_01, the
// illustrative folder's first recording, seed prepCore().SEED, 30 s; culture_03, its third, 24 s, another seed; 12 x 12
// electrodes each) written as plain data for dyn_data.py.
// Nothing is invented here: the spike trains are prep_core.js recording() (the same seeds as Processing), the
// subregions are Processing's partition at the extractor's defaults (proc_core.js partitionWith, no upper threshold,
// no hand-picked exclusion), the windows are Processing's (prep_core windowsOf on the bins of w_size_s, with the user
// bank's W = 256), the bursts per electrode are Processing's MaxInterval detector at its defaults (proc_core.js
// statsOf / bursts, shared/bursts.md) over the whole recording. Writes <out_dir>/dyn_raw_<name>.json
// (default /home/claude/work/frames_d232/dyn/data). ASCII only.
'use strict';
const fs = require('fs'), path = require('path');
const FR = path.join(__dirname, '..');
const prepCore = require(path.join(FR, 'prep', 'prep_core.js'));
const procCore = require(path.join(FR, 'processing', 'proc_core.js'));
const OUT = process.argv[2] || '/home/claude/work/frames_d232/dyn/data';
const P = prepCore(), B = procCore(P), D = P.DEFAULTS;
[0, 2].forEach(function (fi) {
const f = P.folder('illustrative')[fi];   // Processing _RECDEF: ['culture_01', 'illustrative', 0, 'raw'], ['culture_03', 'illustrative', 2, 'trains']
const rec = P.recording(D.fs_raw_hz, D.grid_width, D.index_base, f.T, f.seed);
const mfr = P.rates(rec), part = B.partitionWith(rec, mfr, D, null, []);
const W = 256, K = P.nBins(rec.T_rec, D.w_size_s), starts = P.windowsOf(K, W);   // proc_logic _W(): the user bank's W
const trains = {}, perBursts = {};
rec.ids.forEach(function (e) {
  const st = B.statsOf(rec.spikes[e], rec.fs, 0, rec.T_rec, B.BURST_DEFAULT);
  trains[e] = st.times.map(function (t) { return +t.toFixed(6); });
  perBursts[e] = st.bursts.map(function (c) { return [+st.times[c[0]].toFixed(6), +st.times[c[1]].toFixed(6)]; });
});
const out = { recording: f.name, seed: f.seed, T: rec.T_rec, fs: rec.fs, grid_width: D.grid_width, pitch_um: D.pitch_um, patch: rec.P,
  ids: rec.ids, coords: rec.ids.map(function (e) { return rec.coords[e]; }), mfr: rec.ids.map(function (e) { return mfr[e]; }),
  mfr_threshold_hz: D.mfr_threshold_hz, w_size_s: D.w_size_s, gaussian_window_s: D.gaussian_window_s, W: W,
  windows: starts.map(function (a) { return [+(a * D.w_size_s).toFixed(6), +((a + W) * D.w_size_s).toFixed(6)]; }),
  subregions: part.subs.map(function (s) { return { center: s.center, members: s.members }; }),
  burst_par: B.BURST_DEFAULT, trains: rec.ids.map(function (e) { return trains[e]; }), bursts_per_electrode: rec.ids.map(function (e) { return perBursts[e]; }),
  planted_burst_onsets: rec.bursts };
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(path.join(OUT, 'dyn_raw_' + f.name + '.json'), JSON.stringify(out));
console.log('written', path.join(OUT, 'dyn_raw_' + f.name + '.json'), rec.ids.length, 'electrodes', out.trains.reduce(function (s, t) { return s + t.length; }, 0), 'spikes', part.subs.length, 'subregions', starts.length, 'windows');
});
