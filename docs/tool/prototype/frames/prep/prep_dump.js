// node prep_dump.js : the frame's seeded signal for each case of the reference (prep_cases.json), for prep_ref.py.
// The signal comes from prep_core.js, the same file the frame inlines.
const fs = require('fs'), P = require('./prep_core.js')();
const D = P.DEFAULTS, det = o => Object.assign({}, D.detection, o);
const C = (tag, o, d) => ({ tag, cfg: Object.assign({}, D, o || {}, { detection: det(d || {}) }) });
const cases = [
  C('default'),
  C('fine bins', { w_size_s: 0.005, gaussian_window_s: 0.01 }),
  C('coarse bins', { w_size_s: 0.1, gaussian_window_s: 0.2 }),
  C('no window', { w_size_s: 0.2, gaussian_window_s: 0.2 }),
  C('kernel radius 0', { gaussian_window_s: 0.001 }),
  C('slider ends: finest bins, widest kernel', { w_size_s: 0.001, gaussian_window_s: 0.2 }),
  C('slider ends: coarsest bins, narrowest kernel', { w_size_s: 0.1, gaussian_window_s: 0.001 }),
  C('threshold 0', { mfr_threshold_hz: 0 }),
  C('threshold 0.5', { mfr_threshold_hz: 0.5 }),
  C('threshold 2 refused', { mfr_threshold_hz: 2 }),
  C('16 x 9 refused', { electrodes_per_subset: 16, n_subsets: 9 }),
  C('one of one', { electrodes_per_subset: 1, n_subsets: 1 }),
  C('16 of 4', { electrodes_per_subset: 4, n_subsets: 16 }),
  C('index base 1', { index_base: 1 }),
  C('grid width 12', { grid_width: 12 }),
  C('grid width 8', { grid_width: 8, n_subsets: 4, electrodes_per_subset: 9 }),
  C('grid width 1', { grid_width: 1, n_subsets: 1, electrodes_per_subset: 1 }),
  C('grid width 128', { grid_width: 128 }),
  C('fs 20000', { fs_raw_hz: 20000 }),
  C('fs 30000', { fs_raw_hz: 30000 }),
  C('fs 10000', { fs_raw_hz: 10000 }),
  C('detect 3', {}, { detect_threshold: 3 }),
  C('detect 8', {}, { detect_threshold: 8 }),
  C('detect 15', {}, { detect_threshold: 15 }),
  C('detect 1', {}, { detect_threshold: 1 }),
  C('sweep 0.1 ms', {}, { exclude_sweep_ms: 0.1 }),
  C('sweep 0.05 ms: zero samples', {}, { exclude_sweep_ms: 0.05 }),
  C('sweep 5 ms', {}, { exclude_sweep_ms: 5 }),
  C('sweep 3 ms at 30 kHz', { fs_raw_hz: 30000 }, { exclude_sweep_ms: 3 }),
  // the frame's "Synthetic tutorial data" source: the synthetic project's bin width 1 / fs = 0.01 s, the bench
  // provider's sigma_sm 0.04 s, W = T_win fs = 18000, on a 400-s illustrative recording (two windows fit)
  Object.assign(C('synthetic tutorial data', { w_size_s: 0.01, gaussian_window_s: 0.04 }), { source: 'synth', T: 400, W: 18000 }),
  // other recordings of the folder (prep_core folder()): each its own seed and length
  Object.assign(C('recording 3 of the folder'), { rec: 2 }),
  Object.assign(C('recording 5 of the folder', { mfr_threshold_hz: 0.05 }), { rec: 4 }),
  Object.assign(C('recording 6 of the folder, fine bins', { w_size_s: 0.005, gaussian_window_s: 0.01 }), { rec: 5 }),
  Object.assign(C('synthetic recording 2', { w_size_s: 0.01, gaussian_window_s: 0.04 }), { source: 'synth', W: 18000, rec: 1 })
];
cases.forEach(c => { if (c.rec !== undefined) { const r = P.folder(c.source || 'illustrative')[c.rec]; c.T = r.T; c.seed = r.seed; } });
const out = cases.map(c => {
  const rec = P.recording(c.cfg.fs_raw_hz, c.cfg.grid_width, c.cfg.index_base, c.T, c.seed), V = P.voltage(rec);
  return { tag: c.tag, cfg: c.cfg, rec: c.rec || 0, seed: rec.seed, source: c.source || 'illustrative', T: c.T || P.T_DEFAULT_S, W: c.W || P.W_DEFAULT, n_samples: rec.n_samples,
    spikes: rec.ids.map(e => [e, rec.spikes[e]]),
    volt: V.chans.map(ch => ({ id: ch.id, v: Array.from(ch.v) })) };
});
fs.writeFileSync(__dirname + '/prep_cases.json', JSON.stringify(out));
console.log('cases written:', out.length);
