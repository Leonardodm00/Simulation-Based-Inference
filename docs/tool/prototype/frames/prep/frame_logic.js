class Component extends DCLogic {
_core() {
  if (this._C) return this._C;
/*CORE*/
  this._C = prepCore(); return this._C;
}
_drawLib(host) {
/*DRAW*/
  return prepDraw(host);
}
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer);
}
// ------------------------------------------------------------------ the settings
// One entry per parameter the frame shows; ids from shared/explain_ids.json (groups extraction and detection).
// path: where the value sits in the extraction block (sbitool/schema.py EXTRACTION_KEYS / DETECTION_KEYS).
// The control ranges keep every value valid for sbitool/schema.py _extraction; "range" is what the code accepts.
_params() {
  return [
    { id: 'fs_raw_hz', path: ['fs_raw_hz'], group: 'det', stages: [0, 1, 4], ctl: 'seg', opts: [[10000, '10 000'], [10110.09, '10 110.09'], [20000, '20 000'], [30000, '30 000']], unit: 'Hz', code: 'a finite number > 0' },
    { id: 'detect_method', path: ['detection', 'method'], group: 'det', stages: [0, 1], ctl: 'seg', opts: [['by_channel', 'by_channel']], code: 'only "by_channel"' },
    { id: 'detect_peak_sign', path: ['detection', 'peak_sign'], group: 'det', stages: [0, 1], ctl: 'seg', opts: [['neg', 'neg']], code: 'only "neg"' },
    { id: 'detect_threshold', path: ['detection', 'detect_threshold'], group: 'det', stages: [0, 1], ctl: 'range', min: 1, max: 15, step: 0.5, unit: '× noise', code: 'a finite number > 0' },
    { id: 'detect_exclude_sweep_ms', path: ['detection', 'exclude_sweep_ms'], group: 'det', stages: [1], ctl: 'range', min: 0.05, max: 5, step: 0.05, unit: 'ms', code: 'a finite number > 0' },
    { id: 'mfr_threshold_hz', path: ['mfr_threshold_hz'], group: 'rate', stages: [2, 3], ctl: 'range', min: 0, max: 2, step: 0.01, unit: 'Hz', code: 'a finite number >= 0' },
    { id: 'n_subsets', path: ['n_subsets'], group: 'reg', stages: [3, 7], ctl: 'range', min: 1, max: 16, step: 1, unit: '', int: true, code: 'an integer >= 1' },
    { id: 'electrodes_per_subset', path: ['electrodes_per_subset'], group: 'reg', stages: [3, 4, 6], ctl: 'range', min: 1, max: 16, step: 1, unit: '', int: true, code: 'an integer >= 1' },
    { id: 'grid_width', path: ['grid_width'], group: 'reg', stages: [2, 3], ctl: 'range', min: 1, max: 128, step: 1, unit: 'electrodes', int: true, code: 'an integer >= 1' },
    { id: 'index_base', path: ['index_base'], group: 'reg', stages: [3], ctl: 'seg', opts: [[0, '0'], [1, '1']], code: '0 or 1' },
    { id: 'pitch_um', path: ['pitch_um'], group: 'reg', stages: [3], ctl: 'range', min: 10, max: 200, step: 5, unit: 'µm', code: 'a finite number > 0' },
    { id: 'w_size_s', path: ['w_size_s'], group: 'bin', stages: [4, 5, 6, 7], ctl: 'range', min: 0.001, max: 0.1, step: 0.001, unit: 's', code: 'a finite number > 0' },
    { id: 'gaussian_window_s', path: ['gaussian_window_s'], group: 'bin', stages: [5], ctl: 'range', min: 0.001, max: 0.2, step: 0.001, unit: 's', code: 'a finite number > 0' },
    // W: the bundle's manifest "W" (sbitool/schema.py MANIFEST_KEYS; sbitool/export.py takes it from the bank's
    // meta "W"), the encoder's input length; not an extraction key, so never editable here. Illustrative 256.
    { id: 'window_bins', path: null, group: 'win', stages: [7], ctl: 'none', fixed: true, unit: 'bins', code: 'an integer, the model’s own (the bundle’s W)' }
  ];
}
_groups() { return [['det', 'Spike detection', '1–2'], ['rate', 'Electrodes kept', '3'], ['reg', 'Regions and the grid', '4'], ['bin', 'Bins and smoothing', '5–6'], ['win', 'The window', '8']]; }
_stages() {
  // Plain caption (every layer), formulas (expert and author), the code that does it, what the code refuses.
  // Each formula is the code's (file: function in sCode); nothing here is an explanation of a single parameter.
  return [
    { title: 'Raw voltage', plain: 'Each electrode records a voltage. A recording that arrives as raw voltage first has its spikes found in it; one that arrives as spike trains skips this step and the next.',
      math: ['σ_{c} = median_{i} |v_{c}[i] − median v_{c}| / 0.6745, the noise level of channel c (its MAD estimate)', 'threshold line: −T σ_{c}, with T = detect_threshold'],
      code: 'sbitool/recordings/si.py: from_recording, which calls SpikeInterface’s detect_peaks (peak_detection/by_channel.py: ByChannelPeakDetector); the noise: core/recording_tools.py, get_noise_levels, method “mad”',
      refuse: ['a raw recording without a detection declared by the model', 'a method other than by_channel, a peak sign other than neg (the extraction block’s validation)', 'a detection given on the command line: the detection is always the model’s'],
      note: 'Drawn: four electrodes, 250 ms around the first burst. SpikeInterface estimates σ_{c} on random chunks of the recording (seed 0) and averages them; the drawing uses the whole excerpt.' },
    { title: 'Detected spikes', plain: 'A spike is a downward peak below the threshold line that is the lowest point within the exclusion sweep on either side of it.',
      math: ['s = int(exclude_sweep_ms · fs_{raw} / 1000) samples', 'a spike at sample i of channel c ⇔ v_{c}[i] < −T σ_{c}, v_{c}[i] < v_{c}[i − j] and v_{c}[i] ≤ v_{c}[i + j] for j = 1 … s', 'past either end of the recording the neighbours count as 0; with s = 0 nothing is detected (the slice [0 : −0] is empty)', 'spike time t_{e,j} = s_{e,j} / fs_{raw} [s]'],
      code: 'SpikeInterface peak_detection/by_channel.py: ByChannelPeakDetector.compute; sbitool/recordings/si.py: from_recording',
      refuse: ['a sorting (spike trains) given a detection'],
      note: 'Filled marks: detected. Rings: spikes planted in the illustrative signal that the rule does not detect.' },
    { title: 'Electrodes kept', plain: 'An electrode whose mean firing rate is under the threshold is dropped: it is the centre of no region and a member of none. An electrode the user excludes is treated the same way.',
      math: ['MFR_{e} = N_{e} / T_{rec}, T_{rec} = n_{samples} / fs_{raw}', 'V = {e : MFR_{e} ≥ θ}, θ = mfr_threshold_hz'],
      code: 'channel_subset_extraction.py: mean_firing_rates, partition_subregions (step 1); sbitool/windows.py: subregions (its exclude)',
      refuse: ['an excluded electrode id the recording does not hold'],
      note: 'Drawn: a 12 × 12 patch of the grid (fewer when the grid is narrower); the threshold and the partition act on that patch only.' },
    { title: 'Regions', plain: 'The kept electrodes are split into regions that do not overlap: the most active free electrode becomes a centre and takes its nearest free neighbours, until there are enough regions.',
      math: ['rank V by (MFR_{e} descending, linear index ascending)', 'region S = the centre and its n_{e} − 1 nearest unassigned e ∈ V, by (row − row_{0})^{2} + (col − col_{0})^{2}, ties to the lower index', 'linear index = index_base + row · grid_width + col', 'stop at n_subsets regions; the channels are ordered by the centre’s MFR'],
      code: 'channel_subset_extraction.py: partition_subregions, _nearest_indices; sbitool/windows.py: subregions, _placement',
      refuse: ['fewer than n_subsets regions of n_{e} electrodes can be formed (InsufficientElectrodesError)', 'a recording whose grid_width, index_base or pitch_um differs from the model’s (a pitch from positions within 1 µm)', 'a recording sampled at another fs_{raw}'],
      note: '' },
    { title: 'Binning', plain: 'Time is cut into bins of equal width, and the spikes of a region’s electrodes are counted in each bin.',
      math: ['K = int(T_{rec} / Δt), bin edges k Δt for k = 0 … K', 'C_{S}[k] = Σ_{e ∈ S} #{j : k Δt ≤ t_{e,j} < (k + 1) Δt}, the last bin closed (numpy.histogram)'],
      code: 'hpc/dsn/generate_burst_data.py: compute_ifr_trace; channel_subset_extraction.py: _spike_seconds',
      refuse: [], note: 'Drawn: about 1.6 s around the first burst.' },
    { title: 'Smoothing', plain: 'The counts are smoothed with a bell-shaped kernel, so that the trace changes gradually from bin to bin.',
      math: ['σ_{b} = σ_{sm} / Δt bins, radius r = int(4 σ_{b} + 0.5)', 'g[m] = exp(−m^{2} / (2 σ_{b}^{2})) / Σ_{m′ = −r}^{r} exp(−m′^{2} / (2 σ_{b}^{2}))', 'R̃_{S}[k] = max(0, Σ_{m = −r}^{r} g[m] C_{S}[k + m]), the counts reflected at both ends'],
      code: 'scipy.ndimage.gaussian_filter1d (truncate 4.0, mode “reflect”), called by compute_ifr_trace',
      refuse: [], note: '' },
    { title: 'Pooled trace', plain: 'Dividing by the number of electrodes in the region gives the trace of one region, in spikes per bin per electrode.',
      math: ['x_{S}[k] = R̃_{S}[k] / n_{e}, k = 0 … K − 1 [spikes per bin of width Δt per electrode]', 'x_{S}[k] / Δt is the same quantity in Hz per electrode', 'one trace per region, channel 0 the region whose centre fires most'],
      code: 'channel_subset_extraction.py: subregion_ifr, subregion_ifrs; sbitool/windows.py: traces',
      refuse: ['no region: nothing to extract'], note: '' },
    { title: 'The window', plain: 'The trace is cut into back-to-back windows of a fixed number of bins, from its start; each window is one input of the model.',
      math: ['starts j W for j = 0 … ⌊(K − W) / W⌋: ⌊K / W⌋ windows per region', 'x^{(j)} = (x_{S}[jW], …, x_{S}[jW + W − 1]) ∈ ℝ^{W}', 't_{start} = j W / fs_{IFR}, fs_{IFR} = 1 / Δt', 'the encoder reads (n, W) as (n, 1, W): one channel'],
      code: 'export_windows/bank_real.py: windows_of; sbitool/windows.py: cut, from_file; hpc/dsn/backbone.py: forward',
      refuse: ['every trace shorter than one window (K < W): no window'],
      note: 'W, the window’s length in bins, belongs to the model, not to the extraction; drawn here: W = 256 bins (illustrative).' }
  ];
}
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
// The data sources. "illustrative": the page's own signal and the extractor's defaults. "synth" (its name from
// names.json presets.synth): exactly what the synthetic project fixes for this chain, read in
// hpc/pipeline/projects/synth/synth.json synthetic.builder (provider "bench", fs 100.0, T_win 180.0, n_neurons 100)
// and the code it runs: hpc/pipeline/stages/synthetic.py (W = round(T_win fs) = 18000; --fs to the bank builder),
// hpc/joint/stage1/bench_burst_provider.py BenchBurstProvider.__call__ (Delta t = 1 / fs = 0.01 s; sigma_sm = the
// provider's gaussian_window 0.04 s, load_bench_provider's default, which build_latent_bank.py
// make_provider_and_spec does not change; compute_ifr_trace unchanged; x = R~ / n_neurons; windows back to back
// from 0). The synthetic data have no raw voltage, no detection, no electrodes, no grid, no threshold and no
// partition: for those stages the page's illustrative signal is drawn, and the tours say so. The illustrative
// recording is made 400 s long there so that two windows of 180 s fit.
_sources() { var N = this._names();
  return { illustrative: { label: 'Illustrative signal', fix: {}, W: 256, T: 30 },
           synth: { label: (N.presets && N.presets.synth) || 'Synthetic tutorial data', fix: { w_size_s: 0.01, gaussian_window_s: 0.04 }, W: 18000, T: 400 } }; }
_source() { var s = this.state || {}, k = s.source || this.props.source || 'illustrative'; return this._sources()[k] ? k : 'illustrative'; }
_src() { return this._sources()[this._source()]; }
// The folder of recordings (illustrative): six recordings, each with its own seed and length (prep_core folder()).
// The user works on ONE at a time (state key rec); the extraction's values are one set for all of them.
_recs() { var k = this._source(); if (!this._RL || this._RLk !== k) { this._RLk = k; this._RL = this._core().folder(k); } return this._RL; }
_rec() { var s = this.state || {}, R = this._recs(), k = Math.max(0, Math.min(R.length - 1, (s.rec | 0))); return R[k]; }
_folderPath() { return this._source() === 'synth' ? '<banks_root>/synth_real_R0/' : '/data/recordings/'; }
_metaVal(id) { if (id === 'data_folder_recordings') return this._folderPath() + ' (illustrative)';
  if (id === 'selected_recording') { var r = this._rec(); return r.name + ' (illustrative)'; } return ''; }
_get(cfg, path) { if (!path) return this._src().W; return path.length === 1 ? cfg[path[0]] : cfg[path[0]][path[1]]; }
_base() { var D = this._core().DEFAULTS, c = Object.assign({}, D, this._src().fix); c.detection = Object.assign({}, D.detection); return c; }
// With an existing model the values are the model's (the source's); edits exist only while a model is prepared.
_cfg() { var s = this.state || {}, B = this._base(), own = this._mode() === 'preparing' ? (s.cfg || {}) : {}, c = Object.assign({}, B, own);
  c.detection = Object.assign({}, B.detection, own.detection || {}); return c; }
_layer() { var s = this.state || {}, L = s.layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_mode() { var s = this.state || {}; return s.modelMode || this.props.model || 'existing'; }
_pal() { var s = this.state || {}; return s.pal || this.props.palette || 'rose'; }
_editable() { return this._layer() === 'author' && this._mode() === 'preparing'; }
_setParam(id, val) {                    // refused unless a model is being prepared, in the author layer
  if (!this._editable()) return false;
  var p = this._params().find(function (q) { return q.id === id; }); if (!p || p.fixed) return false;
  if (p.ctl === 'range') { val = Number(val); if (!isFinite(val)) return false; val = Math.min(p.max, Math.max(p.min, val));
    if (p.int) val = Math.round(val); else val = Number(val.toFixed(6)); }
  else if (!p.opts.some(function (o) { return o[0] === val; })) return false;
  // a function of the state it is given: two changes in one batch both survive
  this.setState(function (st) { var c = JSON.parse(JSON.stringify((st && st.cfg) || {}));
    if (p.path.length === 1) c[p.path[0]] = val; else { c[p.path[0]] = Object.assign({}, c[p.path[0]] || {}); c[p.path[0]][p.path[1]] = val; }
    return { cfg: c }; });
  return true;
}
_data() {
  var s = this.state || {}, cfg = this._cfg(), src = this._src(), rec = this._rec(), key = JSON.stringify([cfg, s.sub || 0, src.W, rec.T, rec.seed]);
  if (this._dKey !== key) { this._dKey = key; var D = this._core().run(cfg, { sub: s.sub || 0, W: src.W, T: rec.T, seed: rec.seed }); D.cfg = cfg; this._D = D;
    if (this._eng) this._eng.setData(D); }
  return this._D;
}
_fmt(id, v) {
  if (id === 'w_size_s' || id === 'gaussian_window_s') return (v * 1000).toFixed(v < 0.01 ? 1 : 0) + ' ms (' + v + ' s)';
  if (id === 'fs_raw_hz') return String(v) + ' Hz';
  if (id === 'mfr_threshold_hz') return v + ' Hz';
  if (id === 'detect_threshold') return v + ' × noise';
  if (id === 'detect_exclude_sweep_ms') return v + ' ms';
  if (id === 'pitch_um') return v + ' µm';
  if (id === 'window_bins') return v + (this._source() === 'synth' ? ' bins (180 s at 100 Hz)' : ' bins (illustrative)');
  return String(v);
}
_plain(t) {                              // a label's plain form for aria-labels: each _{x} / ^{x} as " x", no brackets
  var s = String(t == null ? '' : t), o; do { o = s; s = s.replace(/[_^]\{([^{}]*)\}/g, ' $1'); } while (s !== o);
  return s.replace(/[{}]/g, '').replace(/\s+/g, ' ').trim(); }
_segs(text) {
  var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text); for (var _k = 0; _k < 4; _k++) { var _f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (_f === text) break; text = _f; }   // a mark inside a mark is flattened: q_{omega_{m}} -> q_{omega_m}
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false });
  return out;
}
_block(cfg) {                            // the configuration block, in the code's key order
  var C = this._core(), o = {}; C.EXTRACTION_KEYS.forEach(function (k) {
    if (k === 'detection') { var d = {}; C.DETECTION_KEYS.forEach(function (q) { d[q] = cfg.detection[q]; }); o.detection = d; } else o[k] = cfg[k]; });
  return { extraction: o };
}
// ------------------------------------------------------------------ the drawing's life cycle
_boot(el) {
  var self = this; if (this._eng || !el) return;
  var reduced = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : false;
  var host = Object.assign({ canvas: el, palette: this._pal(), reduced: reduced,
    onStage: function (i) { self.setState({ stage: i, sel: null }); },
    onPlay: function (v) { self.setState({ playing: v }); } }, this._hostExtra || {});
  try { this._eng = this._drawLib(host); } catch (e) { this.setState({ err: 'The drawing could not start: ' + (e && e.message ? e.message : e) }); return; }
  this._eng.setData(this._data());
  if ((this.state || {}).paused) this._eng.setPaused(true);
  var par = el.parentElement;
  this._fit = function () { if (!self._eng || !par) return; var r = par.getBoundingClientRect();
    self._eng.resize(r.width, r.height); if (r.width >= 1100) self._eng.setInsets(348, 388, 84, 104); else self._eng.setInsets(0, 0, 0, 0); };
  this._fit();
  if (typeof window !== 'undefined' && window.ResizeObserver) { this._ro = new ResizeObserver(this._fit); this._ro.observe(par); }
  if (typeof window !== 'undefined' && window.IntersectionObserver) { this._io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (self._eng) self._eng.setVisible(e.isIntersecting && !document.hidden); }); }); this._io.observe(el); }
  this._vis = function () { if (self._eng) self._eng.setVisible(!document.hidden); };
  document.addEventListener('visibilitychange', this._vis);
  var s = this.state || {}; if (s.stage !== undefined && s.stage !== null) this._eng.focus(s.stage);
}
_teardown() {
  clearTimeout(this._cpT); if (this._ro) this._ro.disconnect(); if (this._io) this._io.disconnect();
  if (this._vis) document.removeEventListener('visibilitychange', this._vis);
  if (this._eng) { this._eng.dispose(); this._eng = null; }
}
componentWillUnmount() { this._teardown(); this._rootOff(); }
// ------------------------------------------------------------------ the tutorials (shared/tour_rt.js)
_tourRt() {
  if (this._TRT) return this._TRT;
/*TOUR_RT*/
  this._TRT = { list: tourList, find: tourFind, step: tourStep, view: tourView, next: tourNext, prev: tourPrev }; return this._TRT;
}
_tours() { if (!this._TR) this._TR = /*TOURS*/; return this._TR; }
_tourDo() {                              // the actions behind "Do it for me"
  var self = this, set = function (o) { return function () { self.setState(o); }; };
  var go = function (i) { return function () { self.setState({ sel: null }); self._go(i); }; };
  var sel = function (id) { return function () { self.setState({ sel: id }); }; };
  return {
    setupChain: function () { self.setState({ source: 'synth', layer: 'guided', modelMode: 'existing', cfg: null, sel: null, sub: 0, tourMenu: false }); self._go(null); },
    setupSettings: function () { self.setState({ source: 'synth', layer: 'standard', modelMode: 'existing', cfg: null, sel: null, tourMenu: false }); self._go(null); },
    setupAuthor: function () { self.setState({ source: 'synth', layer: 'author', modelMode: 'existing', cfg: null, sel: null, tourMenu: false }); self._go(null); },
    setupIllustrative: function () { self.setState({ source: 'illustrative', layer: 'standard', modelMode: 'existing', cfg: null, sel: null, tourMenu: false }); self._go(null); },
    stage0: go(0), stage1: go(1), stage2: go(2), stage3: go(3), stage4: go(4), stage5: go(5), stage6: go(6), stage7: go(7), toOverview: go(null),
    play: function () { self.setState({ sel: null }); if (self._eng) self._eng.play(); else self.setState({ playing: true }); },
    stopRun: function () { if (self._eng) self._eng.stop(); self.setState({ playing: false, sel: null }); self._go(null); },
    layerGuided: set({ layer: 'guided' }), layerStandard: set({ layer: 'standard' }), layerExpert: set({ layer: 'expert' }), layerAuthor: set({ layer: 'author' }),
    modeExisting: set({ modelMode: 'existing' }), modePreparing: set({ modelMode: 'preparing' }),
    selThreshold: sel('detect_threshold'), selMfr: sel('mfr_threshold_hz'), selRegions: sel('n_subsets'), selBin: sel('w_size_s'),
    selKernel: sel('gaussian_window_s'), selW: sel('window_bins'), selSweep: sel('detect_exclude_sweep_ms'),
    setBin: function () { self._setParam('w_size_s', 0.02); },
    sweepBad: function () { self._setParam('detect_exclude_sweep_ms', 0.05); },
    sweepFix: function () { self._setParam('detect_exclude_sweep_ms', 0.1); },
    pauseOn: function () { self.setState({ paused: true, playing: false }); if (self._eng) self._eng.setPaused(true); },
    pauseOff: function () { self.setState({ paused: false }); if (self._eng) self._eng.setPaused(false); },
    palOlive: function () { self.setState({ pal: 'olive' }); if (self._eng) self._eng.setPalette('olive'); },
    palRose: function () { self.setState({ pal: 'rose' }); if (self._eng) self._eng.setPalette('rose'); },
    srcIllustrative: set({ source: 'illustrative', cfg: null }), srcSynth: set({ source: 'synth', cfg: null }),
    pickRec3: set({ rec: 2, sub: 0 }), pickRec5: set({ rec: 4, sub: 0 }), pickRec1: set({ rec: 0, sub: 0 })
  };
}
_tourOk() {                              // the predicates: a step is done when its predicate holds
  var self = this, S = function () { return self.state || {}; }, L = function (l) { return function () { return self._layer() === l; }; };
  var at = function (i) { return function () { return S().stage === i && !S().sel; }; }, sel = function (id) { return function () { return S().sel === id; }; };
  var warnN = function () { return self._core().warnings(self._cfg()).length; };
  return {
    chainReady: function () { return self._source() === 'synth' && self._layer() === 'guided' && self._mode() === 'existing' && S().stage == null && !S().sel; },
    settingsReady: function () { return self._source() === 'synth' && self._layer() === 'standard' && self._mode() === 'existing' && S().stage == null && !S().sel; },
    authorReady: function () { return self._source() === 'synth' && self._layer() === 'author' && self._mode() === 'existing' && !S().cfg; },
    illustrativeReady: function () { return self._source() === 'illustrative' && self._layer() === 'standard' && S().stage == null && !S().sel; },
    atStage0: at(0), atStage1: at(1), atStage2: at(2), atStage3: at(3), atStage4: at(4), atStage5: at(5), atStage6: at(6), atStage7: at(7),
    atOverview: function () { return S().stage == null && !S().playing && !S().sel; },
    playing: function () { return !!S().playing; },
    isGuided: L('guided'), isStandard: L('standard'), isExpert: L('expert'), isAuthor: L('author'),
    isExisting: function () { return self._mode() === 'existing'; }, isPreparing: function () { return self._mode() === 'preparing'; },
    selThreshold: sel('detect_threshold'), selMfr: sel('mfr_threshold_hz'), selRegions: sel('n_subsets'), selBin: sel('w_size_s'),
    selKernel: sel('gaussian_window_s'), selW: sel('window_bins'), selSweep: sel('detect_exclude_sweep_ms'),
    binSet: function () { return self._mode() === 'preparing' && self._cfg().w_size_s === 0.02; },
    sweepBad: function () { return self._editable() && warnN() === 1; },
    sweepFixed: function () { return self._editable() && warnN() === 0 && self._cfg().detection.exclude_sweep_ms === 0.1; },
    isPaused: function () { return !!S().paused; }, notPaused: function () { return !S().paused && S().paused !== undefined; },
    palOlive: function () { return self._pal() === 'olive'; }, palRose: function () { return self._pal() === 'rose'; },
    srcIllustrative: function () { return self._source() === 'illustrative'; }, srcSynth: function () { return self._source() === 'synth'; },
    rec3: function () { return (S().rec | 0) === 2; }, rec5: function () { return (S().rec | 0) === 4; }, rec1: function () { return (S().rec | 0) === 0 && S().rec !== undefined; }
  };
}
_tourOkNow() { var st = (this.state || {}).tour, R = this._tourRt(), step = st && R.step(this._tours(), st);
  if (!step || !step.expect) return true; var f = this._tourOk()[step.expect]; return f ? !!f() : false; }
_rootOff() { if (this._rootL && typeof window !== 'undefined') { window.removeEventListener('resize', this._rootL); window.removeEventListener('scroll', this._rootL, true); } this._rootL = null; this._root = null; }
_rootRef(el) {
  var self = this;
  if (!el) { this._rootOff(); return; }
  this._root = el;
  if (!this._rootL && typeof window !== 'undefined' && window.addEventListener) { this._rootL = function () { self._measure(true); };
    window.addEventListener('resize', this._rootL); window.addEventListener('scroll', this._rootL, true); }
}
componentDidUpdate() { this._measure(false); }
// The ring: measured from the element with data-tour="<target>" after each render that changes the step, again on
// resize and scroll; the target scrolled into view inside its panel once per step.
_measure(force) {
  var s = this.state || {}, st = s.tour, R = this._tourRt(), step = st && R.step(this._tours(), st), root = this._root;
  if (!step || !root || !root.querySelector) { if (s.ring) this.setState({ ring: null }); return; }
  var key = st.id + ':' + st.i, el = root.querySelector('[data-tour="' + step.target + '"]');
  if (!el) { if (s.ring) this.setState({ ring: null }); return; }
  if (this._scrolled !== key && el.scrollIntoView) { this._scrolled = key; try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} }
  var r = el.getBoundingClientRect(), vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, vh = (typeof window !== 'undefined' && window.innerHeight) || 900;
  var ring = { x: Math.round(r.left) - 4, y: Math.round(r.top) - 4, w: Math.round(r.width) + 8, h: Math.round(r.height) + 8, vw: vw, vh: vh, key: key };
  var o = s.ring;
  if (!o || o.key !== key || Math.abs(o.x - ring.x) > 0.5 || Math.abs(o.y - ring.y) > 0.5 || Math.abs(o.w - ring.w) > 0.5 || Math.abs(o.h - ring.h) > 0.5 || o.vw !== vw || o.vh !== vh) this.setState({ ring: ring });
}
_coachSlot(ring) {                       // a fixed place for the coach card that does not cover the target
  var vw = ring ? ring.vw : 1440, vh = ring ? ring.vh : 900, slots;
  if (vw >= 1100) slots = [{ x: Math.round((vw - 560) / 2), y: vh - 112 - 300, w: 560, h: 290 }, { x: 14, y: 86, w: 320, h: 330 }, { x: vw - 374, y: 86, w: 360, h: 330 }, { x: Math.round((vw - 560) / 2), y: 86, w: 560, h: 290 }];
  else slots = [{ x: 12, y: vh - 272, w: vw - 24, h: 260 }, { x: 12, y: 12, w: vw - 24, h: 260 }];
  var hit = function (a) { return ring && a.x < ring.x + ring.w && ring.x < a.x + a.w && a.y < ring.y + ring.h && ring.y < a.y + a.h; };
  for (var i = 0; i < slots.length; i++) if (!hit(slots[i])) return slots[i];
  return slots[slots.length - 1];
}
_go(i) { if (this._eng) this._eng.focus(i); else this.setState({ stage: i, sel: null }); }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this.state || {}, layer = this._layer(), mode = this._mode(), pal = this._pal(), edit = this._editable();
  var cfg = this._cfg(), D = this._data(), segs = this._segs.bind(this), L = ['guided', 'standard', 'expert', 'author'], li = L.indexOf(layer);
  if (!this._refCb) this._refCb = function (el) { if (el) self._boot(el); else self._teardown(); };
  var chipC = function (on) { return { bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--hair2)' }; };
  var chipOf = function (label, on, pick) { var c = chipC(on); return { label: label, on: on, pick: pick, bg: c.bg, fg: c.fg, bd: c.bd }; };
  var layerChips = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) {
    return chipOf(q[1], layer === q[0], function () { self.setState({ layer: q[0] }); }); });
  var modeChips = [['existing', 'Existing model'], ['preparing', 'Preparing a model']].map(function (q) {
    return chipOf(q[1], mode === q[0], function () { self.setState({ modelMode: q[0] }); }); });
  var stage = s.stage === undefined ? null : s.stage, ST = this._stages(), PR = this._params(), sel = s.sel || null;
  var ro = mode === 'existing' ? (layer === 'author' ? 'Read-only: these values came with the model. Switch to “Preparing a model” to set them for a new one.' :
      'Read-only: these values came with the model. One configuration cut the simulated data it was trained on and cuts every recording, so they cannot change here.')
    : (edit ? '' : 'Read-only in this layer: a model’s preprocessing is set in the author layer, while it is prepared.');
  var warn = edit ? self._core().warnings(cfg) : [];
  var FIXED = 'Read-only in every layer and mode: W is the model’s (the length its encoder reads), not a setting of the extraction block. ' +
    (this._source() === 'synth' ? 'The synthetic project’s W = 18 000 bins: windows of 180 s at 100 Hz.' : 'Drawn: W = 256 bins (illustrative).');
  var item = function (p) {
    var pw = warn.filter(function (w) { return w.id === p.id; });
    var v = self._get(cfg, p.path), E = self._explain(p.id, layer), chg = li >= 1 ? (E.sections.find(function (x) { return x.label === 'What it changes'; }) || {}).text : '';
    var it = { id: p.id, nameS: segs(E.name), code: p.path ? 'extraction.' + p.path.join('.') : 'manifest W', showCode: li >= 2, shown: self._fmt(p.id, v),
      isRange: edit && p.ctl === 'range', isSeg: edit && p.ctl === 'seg', isRo: !edit, roNote: ro, hasRo: !edit && !!ro,
      changesS: segs(chg || ''), hasChanges: !!chg, rangeText: 'The code accepts ' + p.code + '.', showRange: li >= 2,
      info: function () { self.setState({ sel: p.id }); }, infoAria: 'Explain ' + self._plain(E.name), on: sel === p.id,
      bgSel: sel === p.id ? 'var(--sel)' : 'transparent', min: p.min, max: p.max, step: p.step, v: v,
      set: function (e) { self._setParam(p.id, Number(e.target.value)); }, opts: [],
      isFixed: !!p.fixed, fixedNote: FIXED, hasProb: pw.length > 0, probText: pw.map(function (w) { return w.text; }).join(' ') };
    if (p.ctl === 'seg') it.opts = p.opts.map(function (o) { return chipOf(o[1], v === o[0], function () { self._setParam(p.id, o[0]); }); });
    return it;
  };
  var open = s.open || { det: true, rate: true, reg: true, bin: true };
  var groups = this._groups().map(function (g) { var isOpen = open[g[0]] !== false;
    return { key: g[0], title: g[1], stagesS: 'stage ' + g[2], open: isOpen, chev: isOpen ? 'rotate(90deg)' : 'rotate(0deg)',
      toggle: function () { var o = Object.assign({}, open); o[g[0]] = !isOpen; self.setState({ open: o }); },
      items: PR.filter(function (p) { return p.group === g[0]; }).map(item) }; });
  var stageList = ST.map(function (t, i) { return { n: String(i + 1), title: t.title, captionS: segs(t.plain), on: stage === i,
    bg: stage === i ? 'var(--sel)' : 'transparent', go: function () { self._go(i); } }; });
  // the inspector
  var insParam = !!sel, insStage = !sel && stage !== null, insNone = !sel && stage === null, pv = {}, sv = {};
  if (insParam) { var P0 = PR.find(function (q) { return q.id === sel; }), E0 = this._explain(sel, layer);
    pv = { pTitleS: segs(E0.name), pUnit: E0.unit || (P0 && P0.unit) || '', hasUnit: !!(E0.unit || (P0 && P0.unit)), pValue: P0 ? this._fmt(sel, this._get(cfg, P0.path)) : this._metaVal(sel), pFixed: !!(P0 && P0.fixed),
      pStatus: !P0 ? 'The data, not a preprocessing value: choosing another recording changes nothing in the model’s values.' : P0 && P0.fixed ? FIXED : edit ? 'Editable: you are preparing a model. The simulated data and the recordings will both be cut with this value.' : ro,
      pStatusCol: edit && !(P0 && P0.fixed) ? 'var(--accent)' : 'var(--muted)', pFound: E0.found,
      pSections: E0.sections.map(function (x) { return { label: x.label, textS: segs(x.text) }; }),
      pStages: P0 ? P0.stages.map(function (i) { return { label: (i + 1) + ' · ' + ST[i].title, go: function () { self.setState({ sel: null }); self._go(i); } }; }) : [],
      pBack: function () { self.setState({ sel: null }); } }; }
  if (insStage) { var T = ST[stage];
    sv = { sTitle: (stage + 1) + ' · ' + T.title, sPlainS: segs(T.plain),
      sReads: PR.filter(function (p) { return p.stages.indexOf(stage) >= 0; }).map(item),
      hasMath: li >= 2, sMath: T.math.map(function (m) { return { s: segs(m) }; }), sCode: T.code,
      hasRefuse: li >= 2 && T.refuse.length > 0, sRefuse: T.refuse.map(function (m) { return { s: segs(m) }; }),
      hasNote: !!T.note, sNoteS: segs(T.note), canPrev: stage > 0, canNext: stage < 7,
      prev: function () { self._go(Math.max(0, stage - 1)); }, next: function () { self._go(Math.min(7, stage + 1)); },
      hasRegions: stage >= 3 && D.part.subs.length > 1,
      regions: D.part.subs.map(function (r, k) { return chipOf(String(k + 1), D.sel === k, function () { self.setState({ sub: k }); }); }) };
    sv.hasReads = sv.sReads.length > 0; }
  // the numbers
  var nKept = D.part.valid.length, refused = D.part.err;
  var hud = [
    { k: 'Bins per window', v: String(D.W), s: 'W, set by the model; ' + (D.W * cfg.w_size_s).toFixed(2) + ' s of ' + (cfg.w_size_s * 1000).toFixed(cfg.w_size_s < 0.01 ? 1 : 0) + ' ms bins', go: function () { self.setState({ sel: 'window_bins' }); } },
    { k: 'Kernel width', v: D.sigmaBins.toFixed(2) + ' bins', s: 'σ_{b} = σ_{sm} / Δt; radius ' + D.radius + ' bins', go: function () { self.setState({ sel: 'gaussian_window_s' }); } },
    { k: 'Electrodes kept', v: nKept + ' of ' + D.rec.ids.length, s: 'MFR ≥ ' + cfg.mfr_threshold_hz + ' Hz, in the drawn patch', go: function () { self.setState({ sel: 'mfr_threshold_hz' }); } },
    { k: 'Regions', v: refused ? 'refused' : String(D.part.subs.length), s: refused ? 'too few electrodes' : 'of ' + cfg.electrodes_per_subset + ' electrodes', go: function () { self.setState({ sel: 'n_subsets' }); } },
    { k: 'The encoder receives', v: '(' + D.nWin + ', 1, ' + D.W + ')', s: 'float32, spikes per bin per electrode; ' + D.starts.length + ' windows per region', go: function () { self.setState({ sel: null }); self._go(7); } }
  ].map(function (h) { var dv = h.k === 'Kernel width' ? 'gaussian_window_s' : h.k === 'Electrodes kept' ? 'mfr_threshold_hz' : h.k === 'The encoder receives' ? 'window_bins' : null, E1 = dv ? self._explain(dv, layer) : null;
    return { k: h.k, v: h.v, sS: segs(h.s), go: h.go, hasInfo: !!dv, infoId: dv, infoAria: E1 ? 'Explain ' + self._plain(E1.name) + ', from which ' + h.k.toLowerCase() + ' is derived' : '',
      info: function () { self.setState({ sel: dv, derived: h.k }); } }; });
  // the derived numbers of the HUD: the line saying how each is derived from the parameter its "i" opens
  var DERIV = { 'Kernel width': ['gaussian_window_s', 'Derived from it: the kernel width in bins σ_{b} = σ_{sm} / Δt (the smoothing width over the bin width), radius int(4 σ_{b} + 0.5) bins.'],
    'Electrodes kept': ['mfr_threshold_hz', 'Derived from it: the electrodes kept are those of the drawn patch with MFR_{e} = N_{e} / T_{rec} ≥ θ, out of all the patch’s electrodes.'],
    'The encoder receives': ['window_bins', 'Derived from it: the encoder’s input is (n, 1, W), n = ⌊K / W⌋ windows per region times the regions, K = int(T_{rec} / Δt) bins.'] };
  var dK = s.derived && DERIV[s.derived] && DERIV[s.derived][0] === sel ? DERIV[s.derived] : null;
  // the configuration card (author layer)
  var block = this._block(cfg), probs = this._core().validate(cfg);
  var palettes = [['forest', 'Forest', '#F5EFEA', '#0F4454'], ['teal', 'Teal', '#F5EFEA', '#1A6B67'], ['rose', 'Rose', '#000000', '#E9BCB9'], ['olive', 'Olive', '#000000', '#8A9A5B']]
    .map(function (q) { return { name: q[1], ground: q[2], accent: q[3], ring: pal === q[0] ? 'var(--ink)' : 'transparent', on: pal === q[0],
      pick: function () { self.setState({ pal: q[0] }); if (self._eng) self._eng.setPalette(q[0]); } }; });
  var cp = chipC(!!s.playing);
  var leftNote = li === 0 ? 'These values come with the model. Click a stage to see what it does and the values it uses; the “i” beside a value explains it.' :
    (edit ? 'You are preparing a model: every value is yours to set, and the drawing follows. The simulated data and the recordings will use the same values.' : ro);
  // the data source
  var srcK = this._source(), SRC = this._sources(), curRec = this._rec();
  var recItems = this._recs().map(function (r) { var on = r.k === curRec.k;
    return { name: r.name, meta: r.T + ' s · ' + r.active + ' active electrodes', on: on, bg: on ? 'var(--sel)' : 'transparent',
      pick: function () { self.setState({ rec: r.k, sub: 0 }); } }; });
  var recInfo = function (id) { var E = self._explain(id, layer); return { aria: 'Explain ' + self._plain(E.name), on: sel === id, go: function () { self.setState({ sel: id }); } }; };
  var sourceChips = ['illustrative', 'synth'].map(function (k) { return chipOf(SRC[k].label, srcK === k, function () { self.setState({ source: k, cfg: null, sub: 0 }); }); });
  var sourceNote = srcK === 'synth' ? 'The synthetic project fixes the bin width (0.01 s, one bin per sample of its 100 Hz trace), the smoothing (0.04 s) and the window (18 000 bins, 180 s). It has no raw voltage, no spike detection, no electrodes and no grid: its spikes are made by a simulator for 100 neurons, pooled together. Stages 1 to 4 and every value without a synthetic counterpart show the page’s illustrative signal and the extractor’s defaults; the drawn recording is 400 s long so that two windows fit.'
    : 'The page’s own signal (illustrative, made from a fixed seed) with the extractor’s default values; the window W = 256 bins is illustrative.';
  // the tutorials
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow());
  var tourItems = TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps,
    start: function () { self.setState({ tour: { id: t.id, i: 0 }, tourMenu: false, ring: null }); } }; });
  var ring = tv.on && s.ring && s.ring.key === (tst.id + ':' + tst.i) ? s.ring : null, slot = this._coachSlot(ring), stepNow = tv.on ? TR.step(TT, tst) : null;
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  return Object.assign({}, pv, sv, {
    setRoot: this._rootCb, sourceChips: sourceChips, sourceNote: sourceNote,
    recFolder: this._folderPath(), recItems: recItems, recName: curRec.name, recFolderInfo: recInfo('data_folder_recordings'), recSelInfo: recInfo('selected_recording'),
    recFolderNote: srcK === 'synth' ? 'Illustrative path and list. The synthetic cohorts’ folder holds windows that are already traces (made by the simulator), not recordings; the chain is drawn here on an illustrative recording with the synthetic values.'
      : 'Illustrative path and list: six recordings made in this page, each with its own signal. The tool lists what it finds in the folder and reads one recording at a time.',
    recOneSet: 'The values are one set for all the recordings and the simulated data, not one per recording: choosing another recording shows the same values on other data.', recShowOneSet: edit,
    tourMenuOn: !!s.tourMenu && !tv.on, toggleMenu: function () { self.setState({ tourMenu: !s.tourMenu }); }, tourItems: tourItems,
    tourMenuLabel: s.tourMenu ? 'Close the list' : 'Tutorials', tourDataS: segs(TT.data || ''),
    tourOn: tv.on, tTitle: tv.title, tCount: tv.on ? 'Step ' + tv.count : '', tStepTitle: tv.stepTitle, tTextS: segs(tv.text),
    tHasAction: tv.hasAction, tWaiting: tv.waiting, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast, tCanBack: tv.on && !tv.isFirst,
    tDo: function () { var a = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a) a(); },
    tNext: function () { var nx = TR.next(TT, tst); self.setState({ tour: nx, ring: null }); },
    tBack: function () { self.setState({ tour: TR.prev(TT, tst), ring: null }); },
    tEnd: function () { self.setState({ tour: null, ring: null }); }, tTarget: tv.target,
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0,
    coachX: slot.x, coachY: slot.y, coachW: slot.w, coachH: slot.h,
    pal: pal, rootCls: 'pal-' + pal + (s.paused ? ' mb-still' : ''), setCanvas: this._refCb, err: s.err || '', hasErr: !!s.err, layerName: ['Guided', 'Standard', 'Expert', 'Author'][li],
    layerChips: layerChips, modeChips: modeChips, palettes: palettes, editable: edit, readOnly: !edit,
    modeNote: mode === 'existing' ? 'Existing model: nothing is editable, in any layer.' : (edit ? 'Preparing a model: editable here.' : 'Preparing a model: editable in the author layer.'),
    isGuided: li === 0, notGuided: li > 0, leftNote: leftNote, stageList: stageList, groups: groups,
    insParam: insParam, insStage: insStage, insNone: insNone,
    overviewS: segs('Eight stages turn a recording into the windows the encoder reads. The drawing is a synthetic signal made in this page (illustrative); the rules applied to it are the code’s, so every value changes the drawing as it would change the windows.'),
    hud: hud, hasDerived: !!dK, derivedS: segs(dK ? dK[1] : ''), hasRefused: !!refused, hudRefused: refused ? 'Refused: ' + refused : '',
    showCard: layer === 'author', cardTitle: edit ? 'The configuration you are writing' : 'The model’s configuration (read-only)',
    cfgJson: JSON.stringify(block, null, 2), cfgValid: probs.length === 0,
    cfgValidText: probs.length ? probs.length + ' problem' + (probs.length > 1 ? 's' : '') + ' (the code would refuse this block)' :
      (warn.length ? 'The code’s validation passes, but ' + warn.length + ' problem' + (warn.length > 1 ? 's' : '') + ' below: the block would cut the recordings wrongly.' : 'Valid: the code’s validation of the extraction block passes.'),
    cfgValidCol: probs.length || warn.length ? 'var(--flag)' : 'var(--accent)',
    cfgProbs: probs.map(function (t) { return { text: t }; }).concat(warn.map(function (w) { return { text: w.text }; })), cfgWarnN: warn.length,
    cfgRule: 'One block, shared: the simulated data the model is trained on and every recording it is applied to are cut with these values, one set for all recordings, not one per recording. A model’s values cannot change once it exists; a recording that does not fit them is refused.',
    copyLabel: s.copied ? 'Copied' : (s.copyFail ? 'Select the text to copy' : 'Copy the block'),
    copyCfg: function () { var txt = JSON.stringify(block, null, 2);
      try { if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(txt).then(function () { self.setState({ copied: true, copyFail: false }); clearTimeout(self._cpT); self._cpT = setTimeout(function () { self.setState({ copied: false }); }, 1600); }, function () { self.setState({ copyFail: true }); }); }
        else self.setState({ copyFail: true }); } catch (e) { self.setState({ copyFail: true }); } },
    paused: !!s.paused, pauseLabel: s.paused ? 'Resume motion' : 'Pause motion',
    togglePause: function () { var v = !s.paused; self.setState({ paused: v, playing: v ? false : !!s.playing }); if (self._eng) self._eng.setPaused(v); },
    playDisabled: !!s.paused, playNote: s.paused ? 'Run through is off while motion is paused.' : '',
    playLabel: s.playing ? 'Stop' : 'Run through', playing: !!s.playing, cpBg: cp.bg, cpFg: cp.fg, cpBd: cp.bd,
    play: function () { if (!self._eng || s.paused) return; if (s.playing) self._eng.stop(); else { self.setState({ sel: null }); self._eng.play(); } },
    overview: function () { self.setState({ sel: null }); self._go(null); },
    canvasAria: 'The preprocessing in eight stages, drawn on an illustrative signal: raw voltage, detected spikes, electrodes kept, regions, binning, smoothing, the pooled trace and the window. Click a stage to open it; arrow keys move between stages; Escape returns to the overview.'
  });
}
}
