class Component extends DCLogic {
// ------------------------------------------------------------------ the inlined libraries
_core() {
  if (this._K) return this._K;
/*PREP_CORE*/
/*BENCH_CORE*/
  var P = prepCore(); this._K = { P: P, B: benchCore(P) }; return this._K;
}
_drawLib() {
  if (this._DL) return this._DL;
/*BENCH_DRAW*/
/*LOGO_SPINNER*/
  this._DL = { draw: benchDraw().draw, spin: logoSpinner }; return this._DL;
}
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer);
}
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
_pals() { if (!this._PL) this._PL = /*PALS*/; return this._PL; }
// ------------------------------------------------------------------ the data sources (the simulated bank)
// "synth" (named from names.json presets.synth): the synthetic project's bank, as the code writes its sidecar:
// hpc/pipeline/projects/synth/synth.json synthetic.builder fs 100.0, T_win 180.0; hpc/pipeline/stages/synthetic.py
// expect(): W = int(round(T_win fs)) = 18000; hpc/joint/stage1/build_latent_bank.py: build_sidecar(fs = spec.fs,
// w_size = 1.0 / spec.fs = 0.01, T_win = spec.T_win, W = spec.W, latent_spec = spec.to_dict()), whose latent_spec
// (hpc/joint/stage1/latent_sbi_simulator.py LatentSpec.to_dict) holds n_neurons, T_win, fs and no n_e. Its
// smoothing is the bench provider's gaussian_window 0.04 s (hpc/joint/stage1/bench_burst_provider.py), which no
// sidecar records. "illustrative": a bank made up for this page (labelled): w_size 0.02 s (the extractor's
// default), W 256 bins, T_win 5.12 s, latent_spec.n_e 9, as the Sbi-extractor's banks hold n_e (sbitool/export.py's
// comment on _EXTRACTION_VS_SIDECAR).
_banks() { var N = this._names();
  return {
    synth: { label: (N.presets && N.presets.synth) || 'Synthetic tutorial data', folderKind: 'synth', fix: { w_size_s: 0.01, gaussian_window_s: 0.04 }, W: 18000,
      sidecar: { fs: 100.0, w_size: 0.01, T_win: 180.0, W: 18000, latent_spec: { n_latent: 10, T_win: 180.0, fs: 100.0, n_neurons: 100 } },
      path: '<banks_root>/synth_sim/', recPath: '/data/recordings/synth_tutorial/' },
    illustrative: { label: 'Illustrative bank', folderKind: 'illustrative', fix: {}, W: 256,
      sidecar: { w_size: 0.02, T_win: 5.12, W: 256, latent_spec: { n_e: 9 } }, path: '/data/simulations/illustrative_bank/', recPath: '/data/recordings/' } };
}
_bankK() { var s = this.state || {}, k = s.bank || this.props.bank || 'synth'; return this._banks()[k] ? k : 'synth'; }
_bank() { return this._banks()[this._bankK()]; }
// ------------------------------------------------------------------ the settings (right panel, pipeline order)
// ids from shared/explain_ids.json. path: where the value is (the extraction block, sbitool/schema.py EXTRACTION_KEYS /
// DETECTION_KEYS), "W" (the bundle manifest's W, sbitool/schema.py MANIFEST_KEYS) or "prop.*" (PROPOSED, not in the
// code: written under the configuration's key "proposed"). min: the first layer that shows it.
_params() {
  return [
    { id: 'raw_bandpass_hz', group: 'raw', path: 'prop.bp', ctl: 'seg', opts: [[null, 'Off'], ['300-3000', '300–3000 Hz'], ['300-5000', '300–5000 Hz']], proposed: true, rawOnly: true, min: 0 },
    { id: 'raw_reference', group: 'raw', path: 'prop.ref', ctl: 'seg', opts: [['none', 'None'], ['median', 'Median'], ['average', 'Average']], proposed: true, rawOnly: true, min: 0 },
    { id: 'detect_method', group: 'det', path: 'detection.method', ctl: 'seg', opts: [['by_channel', 'by_channel']], rawOnly: true, min: 1 },
    { id: 'detect_peak_sign', group: 'det', path: 'detection.peak_sign', ctl: 'seg', opts: [['neg', 'neg']], rawOnly: true, min: 1 },
    { id: 'detect_threshold', group: 'det', path: 'detection.detect_threshold', ctl: 'range', min_: 2, max: 15, step: 0.5, rawOnly: true, min: 0 },
    { id: 'detect_exclude_sweep_ms', group: 'det', path: 'detection.exclude_sweep_ms', ctl: 'range', min_: 0.05, max: 3, step: 0.05, rawOnly: true, min: 0 },
    { id: 'mfr_threshold_hz', group: 'elec', path: 'mfr_threshold_hz', ctl: 'range', min_: 0, max: 2, step: 0.01, min: 0 },
    { id: 'mfr_max_hz', group: 'elec', path: 'prop.mfrMax', ctl: 'rangeOff', min_: 0.5, max: 20, step: 0.5, proposed: true, min: 0 },
    { id: 'n_subsets', group: 'reg', path: 'n_subsets', ctl: 'range', min_: 1, max: 16, step: 1, int: true, min: 0 },
    { id: 'electrodes_per_subset', group: 'reg', path: 'electrodes_per_subset', ctl: 'range', min_: 1, max: 16, step: 1, int: true, min: 0 },
    { id: 'grid_width', group: 'reg', path: 'grid_width', ctl: 'ro', min: 2 },
    { id: 'index_base', group: 'reg', path: 'index_base', ctl: 'ro', min: 2 },
    { id: 'pitch_um', group: 'reg', path: 'pitch_um', ctl: 'ro', min: 2 },
    { id: 'w_size_s', group: 'bin', path: 'w_size_s', ctl: 'range', min_: 0.001, max: 0.1, step: 0.001, min: 0 },
    { id: 'gaussian_window_s', group: 'smooth', path: 'gaussian_window_s', ctl: 'range', min_: 0.001, max: 0.2, step: 0.001, min: 0 },
    { id: 'window_bins', group: 'win', path: 'W', ctl: 'range', min_: 16, max: 24000, step: 16, int: true, min: 0 }
  ];
}
_groups() { return [['raw', 'Raw signal'], ['det', 'Spike detection'], ['elec', 'Electrodes'], ['reg', 'Regions'], ['bin', 'Bin width'], ['smooth', 'Smoothing'], ['win', 'Window length']]; }
// ------------------------------------------------------------------ state
_layer() { var s = this.state || {}, L = s.layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
_mode() { var s = this.state || {}, m = s.mode || this.props.model || 'loaded'; return m === 'preparing' ? 'preparing' : 'loaded'; }
_pal() { var s = this.state || {}, p = s.pal || this.props.palette || 'rose'; return this._pals()[p] ? p : 'rose'; }
_kind() { var s = this.state || {}, k = s.kind || this.props.source || 'raw'; return k === 'trains' ? 'trains' : 'raw'; }
_editable() { return this._layer() === 'author' && this._mode() === 'preparing'; }
_explainOn() { var s = this.state || {}; return s.explain === undefined ? !!this.props.explanations : !!s.explain; }
_paused() { return !!(this.state || {}).paused; }
_open(side) { var s = this.state || {}, k = side + 'Open'; return s[k] === undefined ? true : !!s[k]; }
// The model's values: the bank's (a loaded model was trained on it); edits exist only while a model is prepared.
_base() { var D = this._core().P.DEFAULTS, c = Object.assign({}, D, this._bank().fix); c.detection = Object.assign({}, D.detection); return c; }
_ed() { var s = this.state || {}; return this._mode() === 'preparing' ? (s.ed || {}) : {}; }
_cfg() { var B = this._base(), e = this._ed(), c = Object.assign({}, B, e.cfg || {}); c.detection = Object.assign({}, B.detection, (e.cfg || {}).detection || {}); return c; }
_W() { var e = this._ed(); return e.W != null ? e.W : this._bank().W; }
_prop() { var e = this._ed(), p = e.prop || {}; return { bp: p.bp === undefined ? null : p.bp, ref: p.ref || 'none', mfrMax: p.mfrMax === undefined ? null : p.mfrMax }; }
_bp() { var b = this._prop().bp; return b ? b.split('-').map(Number) : null; }
_get(p) { var c = this._cfg(), pr = this._prop();
  if (p.path === 'W') return this._W(); if (p.path === 'prop.bp') return pr.bp; if (p.path === 'prop.ref') return pr.ref; if (p.path === 'prop.mfrMax') return pr.mfrMax;
  var q = p.path.split('.'); return q.length === 1 ? c[q[0]] : c[q[0]][q[1]]; }
_setParam(id, val) {                    // refused unless a model is being prepared, in the author layer
  if (!this._editable()) return false;
  var p = this._params().find(function (q) { return q.id === id; }); if (!p || p.ctl === 'ro') return false;
  if (p.ctl === 'range' || (p.ctl === 'rangeOff' && val !== null)) { val = Number(val); if (!isFinite(val)) return false; val = Math.min(p.max, Math.max(p.min_, val));
    val = p.int ? Math.round(val) : Number((Math.round(val / p.step) * p.step).toFixed(6)); }
  else if (p.ctl === 'seg' && !p.opts.some(function (o) { return o[0] === val; })) return false;
  this.setState(function (st) { var e = JSON.parse(JSON.stringify((st && st.ed) || {}));
    if (p.path === 'W') e.W = val;
    else if (p.path.indexOf('prop.') === 0) { e.prop = e.prop || {}; e.prop[p.path.slice(5)] = val; }
    else { e.cfg = e.cfg || {}; var q = p.path.split('.'); if (q.length === 1) e.cfg[q[0]] = val; else { e.cfg[q[0]] = e.cfg[q[0]] || {}; e.cfg[q[0]][q[1]] = val; } }
    return { ed: e }; });
  return true;
}
// ------------------------------------------------------------------ the recording (illustrative folder)
_recs() { var k = this._bank().folderKind; if (!this._RL || this._RLk !== k) { this._RLk = k; this._RL = this._core().P.folder(k); } return this._RL; }
_recI() { var s = this.state || {}, R = this._recs(); return Math.max(0, Math.min(R.length - 1, s.rec | 0)); }
_recMeta() { return this._recs()[this._recI()]; }
_rec() { var m = this._recMeta(), D = this._core().P.DEFAULTS, key = m.seed + ':' + m.T;
  if (this._RO && this._ROk === key) return this._RO;
  this._ROk = key; this._RO = this._core().P.recording(D.fs_raw_hz, D.grid_width, D.index_base, m.T, m.seed); return this._RO; }
_mfr() { var r = this._rec(); if (this._MF && this._MFk === r) return this._MF; this._MFk = r; this._MF = this._core().P.rates(r); return this._MF; }
// The partition is the extractor's on the WHOLE recording's rates (sbitool/windows.py subregions); with the upper
// threshold, its electrodes are left out first (benchCore partitionWith). For a raw recording the rates are those of
// the illustrative recording's own spikes (the spikes planted in its voltage), standing in for a detection over the
// whole recording, which "Apply to the whole recording" would run; the detection's settings act on the preview span.
_part() { var c = this._cfg(), pr = this._prop(), r = this._rec(), key = JSON.stringify([r.seed, r.T_rec, c.n_subsets, c.electrodes_per_subset, c.mfr_threshold_hz, pr.mfrMax]);
  if (this._PT && this._PTk === key) return this._PT; this._PTk = key; this._PT = this._core().B.partitionWith(r, this._mfr(), c, pr.mfrMax); return this._PT; }
_span() { var s = this.state || {}, T = this._rec().T_rec, len = Math.max(2, Math.min(60, s.len || 5, T)), t0 = s.t0 === undefined ? Math.min(10, T - len) : s.t0;
  t0 = Math.max(0, Math.min(T - len, t0)); return { t0: Math.round(t0 * 1000) / 1000, len: len, T: T }; }
_subI() { var s = this.state || {}, n = this._part().subs.length; return n ? Math.max(0, Math.min(n - 1, s.sub | 0)) : 0; }
_members() { var p = this._part(); return p.subs.length ? p.subs[this._subI()].members : []; }
_page() { var s = this.state || {}, n = Math.ceil(this._members().length / 3); return Math.max(0, Math.min(Math.max(0, n - 1), s.page | 0)); }
// ------------------------------------------------------------------ keys of the views, the saved results
// The whole set of values a result depends on, per view. A view whose key is already saved is read back; a saved
// whole-recording result (Apply) serves every view whose values match it (the manifest of the proposed layout).
_params0() { var c = this._cfg(), pr = this._prop(), k = this._kind();
  return { bank: this._bankK(), kind: k, rec: this._recMeta().name, part: [c.n_subsets, c.electrodes_per_subset, c.mfr_threshold_hz, pr.mfrMax],
    raw: k === 'raw' ? [this._bp(), pr.ref, c.detection] : null, bin: c.w_size_s, smooth: c.gaussian_window_s, W: this._W() }; }
_subset(view, p) {
  if (view === 'overview') return [p.bank, p.kind, p.rec];
  if (view === 'raw') return [p.bank, p.kind, p.rec, p.part, p.raw];
  if (view === 'raster') return [p.bank, p.kind, p.rec, p.part, p.raw];
  if (view === 'counts') return [p.bank, p.kind, p.rec, p.part, p.raw, p.bin];
  if (view === 'ifr') return [p.bank, p.kind, p.rec, p.part, p.raw, p.bin, p.smooth, p.W];
  return [p.bank, p.kind, p.rec, p.part, p.raw, p.bin, p.smooth, p.W];   // the whole recording
}
_views() { return this._kind() === 'raw' ? ['raw', 'raster', 'counts', 'ifr'] : ['raster', 'counts', 'ifr']; }
_want() {
  var p = this._params0(), sp = this._span(), sub = this._subI(), out = { p: p };
  out.overview = JSON.stringify(['overview'].concat(this._subset('overview', p)));
  ['raw', 'raster', 'counts', 'ifr'].forEach(function (v) { out[v] = JSON.stringify([v, sp.t0, sp.len, sub].concat(this._subset(v, p))); }, this);
  out.whole = JSON.stringify(['whole'].concat(this._subset('whole', p)));
  return out;
}
_store() {                               // the saved results (proposed: sbitool_cache/<recording>/..., each with its manifest)
  if (this._S) return this._S;
  var self = this, S = { map: {}, whole: {} }, B = this._banks();
  // Recordings 2 and 5 of each folder were processed before (illustrative), with the model's values of their bank.
  Object.keys(B).forEach(function (bk) { var recs = self._core().P.folder(B[bk].folderKind);
    [1, 4].forEach(function (i) { ['raw', 'trains'].forEach(function (kind) { var D = self._core().P.DEFAULTS, c = Object.assign({}, D, B[bk].fix);
      var p = { bank: bk, kind: kind, rec: recs[i].name, part: [c.n_subsets, c.electrodes_per_subset, c.mfr_threshold_hz, null],
        raw: kind === 'raw' ? [null, 'none', D.detection] : null, bin: c.w_size_s, smooth: c.gaussian_window_s, W: B[bk].W };
      S.whole[JSON.stringify(['whole'].concat(self._subset('whole', p)))] = { p: p, date: '2026-11-27 16:42', summary: null }; }); }); });
  this._S = S; return S;
}
_wholeFor(view, p) {                     // a saved whole-recording result that serves this view, or null
  var S = this._store(), want = JSON.stringify(this._subset(view, p)), self = this, hit = null;
  Object.keys(S.whole).forEach(function (k) { var w = S.whole[k]; if (!hit && JSON.stringify(self._subset(view, w.p)) === want) hit = w; });
  return hit;
}
_now() { var h = this._hostExtra || {}; if (h.now) return h.now(); var d = new Date(), z = function (n) { return (n < 10 ? '0' : '') + n; };
  return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()) + ' ' + z(d.getHours()) + ':' + z(d.getMinutes()); }
// ------------------------------------------------------------------ the computations of the views
_M() { return 1.0; }                     // the detection's margin around the span [s]: >= the widest kernel's reach (4 x 0.2 s + one bin)
_computeRaw(step) {                      // step 0: the noise levels; step 1: band-pass, reference, detection
  var K = this._core(), B = K.B, rec = this._rec(), mem = this._members(), c = this._cfg(), bp = this._bp(), ref = this._prop().ref, sp = this._span();
  if (step === 0) { this._noiseTmp = B.noiseLevels(rec, mem, bp, ref); return null; }
  var noise = this._noiseTmp || B.noiseLevels(rec, mem, bp, ref), fs = rec.fs, a = Math.max(0, Math.floor((sp.t0 - this._M()) * fs)), b = Math.min(rec.n_samples, Math.ceil((sp.t0 + sp.len + this._M()) * fs));
  var det = B.detectSpan(rec, mem, a, b, c.detection, bp, ref, noise), pr = det.proc;
  var s0 = Math.floor(sp.t0 * fs), s1 = Math.min(rec.n_samples, Math.ceil((sp.t0 + sp.len) * fs)), bk = Math.max(1, Math.floor(fs / 1000)), nb = Math.ceil((s1 - s0) / bk);
  var env = pr.v.map(function (v) { var mn = new Float32Array(nb), mx = new Float32Array(nb);
    for (var j = 0; j < nb; j++) { var lo = Infinity, hi = -Infinity; for (var i = s0 + j * bk; i < Math.min(s1, s0 + (j + 1) * bk); i++) { var x = v[i - pr.a]; if (x < lo) lo = x; if (x > hi) hi = x; } mn[j] = lo; mx[j] = hi; }
    return { min: mn, max: mx }; });
  this._noiseTmp = null;
  return { members: mem.slice(), noise: noise, thr: noise.map(function (n) { return n * c.detection.detect_threshold; }), trains: det.trains, env: env, fs: fs, t0: sp.t0, len: sp.len,
    sweep: det.sweep, filtered: !!bp, reference: ref, peaksIn: det.trains.map(function (tr) { return tr.filter(function (q) { return q >= s0 && q < s1; }).length; }) };
}
_computeRaster() {
  var rec = this._rec(), mem = this._members(), sp = this._span(), fs = rec.fs, a = (sp.t0 - this._M()) * fs, b = (sp.t0 + sp.len + this._M()) * fs, R = (this._R || {}).raw;
  var trains = this._kind() === 'raw' ? (R ? R.data.trains : mem.map(function () { return []; })) : mem.map(function (e) { return rec.spikes[e].filter(function (q) { return q >= a && q < b; }); });
  var n = 0; trains.forEach(function (tr) { tr.forEach(function (q) { if (q / fs >= sp.t0 && q / fs < sp.t0 + sp.len) n++; }); });
  return { members: mem.slice(), trains: trains, fs: fs, t0: sp.t0, len: sp.len, nSpan: n };
}
_bins() { var rec = this._rec(), c = this._cfg(), sp = this._span(), P = this._core().P, K = P.nBins(rec.T_rec, c.w_size_s);
  var k0 = Math.max(0, Math.min(K, Math.floor(sp.t0 / c.w_size_s))), k1 = Math.max(k0, Math.min(K, Math.ceil((sp.t0 + sp.len) / c.w_size_s))); return { K: K, k0: k0, k1: k1 }; }
_computeCounts() {
  var rec = this._rec(), c = this._cfg(), sp = this._span(), bn = this._bins(), R = (this._R || {}).raster, trains = R ? R.data.trains : [];
  var C = this._core().B.countsRange(trains, rec.fs, c.w_size_s, bn.K, bn.k0, bn.k1), tot = 0; for (var k = 0; k < C.length; k++) tot += C[k];
  return { C: C, K: bn.K, k0: bn.k0, kt0: bn.k0 * c.w_size_s, dt: c.w_size_s, t0: sp.t0, len: sp.len, total: tot };
}
_computeIfr() {
  var rec = this._rec(), c = this._cfg(), sp = this._span(), bn = this._bins(), R = (this._R || {}).raster, trains = R ? R.data.trains : [], P = this._core().P, W = this._W();
  var tr = this._core().B.traceRange(trains, rec.fs, c, bn.K, bn.k0, bn.k1, Math.max(1, this._members().length));
  var starts = P.windowsOf(bn.K, W), bounds = [];
  starts.forEach(function (st, j) { if (st >= bn.k0 && st <= bn.k1) bounds.push({ t: st * c.w_size_s, label: 'window ' + (j + 1) }); });
  var end = starts.length ? starts[starts.length - 1] + W : 0; if (starts.length && end >= bn.k0 && end <= bn.k1) bounds.push({ t: end * c.w_size_s, label: 'end of the windows' });
  return { x: tr.x.slice(bn.k0 - tr.kA, bn.k1 - tr.kA), K: bn.K, k0: bn.k0, kt0: bn.k0 * c.w_size_s, dt: c.w_size_s, t0: sp.t0, len: sp.len, sigmaBins: tr.sigmaBins, radius: tr.radius,
    W: W, nWin: starts.length, bounds: bounds };
}
_computeOverview(step, n) {              // the whole recording, per second: trains: spikes of every electrode; raw: the extremes of the most active one
  var rec = this._rec(), T = Math.ceil(rec.T_rec), K = this._core(), self = this;
  if (this._kind() === 'trains') { var v = new Float64Array(T); rec.ids.forEach(function (e) { rec.spikes[e].forEach(function (q) { var b = Math.floor(q / rec.fs); if (b < T) v[b] += 1; }); });
    return { vals: v, T: rec.T_rec, what: 'spikes per second, every electrode' }; }
  var mfr = this._mfr(), top = rec.ids.slice().sort(function (a, b) { return mfr[b] - mfr[a] || a - b; })[0];
  if (!this._ovTmp || this._ovTmp.key !== rec.seed + ':' + top) this._ovTmp = { key: rec.seed + ':' + top, v: new Float64Array(T) };
  var per = Math.ceil(T / n), fs = rec.fs;
  for (var sec = step * per; sec < Math.min(T, (step + 1) * per); sec++) { var x = K.B.voltageSpan(rec, top, Math.round(sec * fs), Math.min(rec.n_samples, Math.round((sec + 1) * fs))), lo = 0;
    for (var i = 0; i < x.length; i++) if (x[i] < lo) lo = x[i]; self._ovTmp.v[sec] = -lo; }
  if (step < n - 1) return null;
  var out = { vals: this._ovTmp.v, T: rec.T_rec, what: 'largest negative excursion per second of electrode ' + top + ', unfiltered' }; this._ovTmp = null; return out;
}
_computeWhole(step, n) {                 // Apply: every region's trace over the whole recording, its windows
  var rec = this._rec(), c = this._cfg(), part = this._part(), P = this._core().P, W = this._W();
  if (!this._whTmp) this._whTmp = { rows: [] };
  var per = Math.ceil(part.subs.length / n);
  for (var i = step * per; i < Math.min(part.subs.length, (step + 1) * per); i++) { var tr = P.pooled(rec, part.subs[i], c); this._whTmp.rows.push({ K: tr.K, nWin: P.windowsOf(tr.K, W).length }); }
  if (step < n - 1) return null;
  var rows = this._whTmp.rows, tot = rows.reduce(function (t, r) { return t + r.nWin; }, 0); this._whTmp = null;
  return { regions: rows.length, K: rows.length ? rows[0].K : 0, perRegion: rows.length ? rows[0].nWin : 0, windows: tot, W: W };
}
// ------------------------------------------------------------------ the jobs: simulated waiting, a newer request replaces an older one
_timer() { var h = this._hostExtra || {}; if (h.timer) return h.timer;
  return { set: function (f, ms) { return setTimeout(f, ms); }, clear: function (id) { clearTimeout(id); } }; }
_bump() { this.setState(function (st) { return { v: ((st && st.v) || 0) + 1 }; }); }
_land(view, key, data, how, date) {
  this._R = this._R || {}; this._R[view] = { key: key, data: data, how: how, date: date };
  if (how === 'computed') this._store().map[key] = { data: data, date: date };
  this._landed = (this._landed || 0) + 1; (this._landLog = this._landLog || []).push(key);
}
_steps(view, key, p, force) {            // the steps that make one view: read back (no wait) or computed (a simulated wait)
  var self = this, S = this._store(), sp = this._span(), B = this._core().B, mem = this._members().length || 1;
  var saved = !force && S.map[key], whole = !force && this._wholeFor(view, p);
  var fn = { raster: function () { return self._computeRaster(); }, counts: function () { return self._computeCounts(); }, ifr: function () { return self._computeIfr(); } };
  if (saved) return [{ view: view, ms: 0, label: '', fn: function () { self._land(view, key, saved.data, 'read', saved.date); } }];
  if (whole) return [{ view: view, ms: 0, label: '', fn: function () { self._land(view, key, view === 'raw' ? self._computeRaw(1) : fn[view](), 'read', whole.date); } }];
  if (view === 'raw') return [
    { view: view, ms: B.delayMs(key + '#n', 160, 4, mem * 10), label: 'noise levels', fn: function () { self._computeRaw(0); } },
    { view: view, ms: B.delayMs(key + '#d', 140, 6, mem * sp.len), label: this._bp() ? 'band-pass and detection' : 'detection', fn: function () { self._land(view, key, self._computeRaw(1), 'computed', self._now()); } }];
  var lab = { raster: 'the spikes of the region', counts: 'the counts per bin', ifr: 'the smoothed trace and the windows' }[view];
  return [{ view: view, ms: B.delayMs(key, 90, 3, sp.len), label: lab, fn: function () { self._land(view, key, fn[view](), 'computed', self._now()); } }];
}
_run(kind, steps, token, done) {
  var self = this, i = 0, T = this._timer();
  this._job = this._job || {};
  function go() {
    while (i < steps.length && steps[i].ms === 0) { if (self._tok[kind] !== token) return; steps[i].fn(); i++; }
    if (self._tok[kind] !== token) return;
    if (i >= steps.length) { self._job[kind] = null; if (done) done(); self._bump(); return; }
    var st = steps[i]; self._job[kind] = { token: token, view: st.view, label: st.label, progress: Math.round(100 * i / steps.length), views: steps.slice(i).map(function (q) { return q.view; }) };
    self._bump(); self._loop();
    self._tid[kind] = T.set(function () { if (self._tok[kind] !== token) return; st.fn(); i++; go(); }, st.ms);
  }
  go();
}
_cancel(kind) { this._tok = this._tok || {}; this._tid = this._tid || {}; this._tok[kind] = (this._tok[kind] || 0) + 1; if (this._tid[kind] != null) this._timer().clear(this._tid[kind]); this._tid[kind] = null; if (this._job) this._job[kind] = null; }
// Called after every render: start what the current values need, replacing a request that no longer applies.
_sync() {
  if (this._syncing) return; this._syncing = true;
  try {
    this._tok = this._tok || {}; this._tid = this._tid || {}; this._job = this._job || {};
    var w = this._want(), R = this._R || {}, self = this, force = this._force || null; this._force = null;
    // the overview of the whole recording
    if (!(R.overview && R.overview.key === w.overview) && this._pendOv !== w.overview) {
      var fo = !!this._forceOv; this._forceOv = false;
      this._cancel('overview'); this._pendOv = w.overview; var tok = this._tok.overview, S = this._store(), saved = !fo && S.map[w.overview], wh = !fo && this._wholeFor('overview', w.p);
      if (saved) { this._land('overview', w.overview, saved.data, 'read', saved.date); this._pendOv = null; this._bump(); }
      else if (wh) { this._land('overview', w.overview, this._computeOverview(0, 1), 'read', wh.date); this._pendOv = null; this._bump(); }
      else { var n = this._kind() === 'raw' ? 4 : 1, st = [];
        for (var q = 0; q < n; q++) (function (q) { st.push({ view: 'overview', ms: self._core().B.delayMs(w.overview + q, 220, 1.5, self._rec().T_rec / n), label: 'the whole recording (' + (q + 1) + ' of ' + n + ')',
          fn: function () { var d = self._computeOverview(q, n); if (d) self._land('overview', w.overview, d, 'computed', self._now()); } }); })(q);
        this._run('overview', st, tok, function () { self._pendOv = null; }); }
    }
    // the views of the preview span, in order; a part already made with the current values is kept
    if (!this._part().subs.length) { this._cancel('preview'); this._pend = null; return; }
    var views = this._views(), first = -1;
    views.forEach(function (v, k) { if (first < 0 && (force === v || !R[v] || R[v].key !== w[v])) first = k; });
    var sig = views.map(function (v) { return w[v]; }).join('|');
    if (first < 0) { if (this._pend && !this._pendForced) { this._cancel('preview'); this._pend = null; this._bump(); } return; }
    if (this._pend === sig && !force) return;
    this._cancel('preview'); this._pend = sig; this._pendForced = !!force; var tk = this._tok.preview, steps = [];
    var fi = views.indexOf(force);
    views.slice(first).forEach(function (v) { steps = steps.concat(self._steps(v, w[v], w.p, fi >= 0 && views.indexOf(v) >= fi)); });
    this._run('preview', steps, tk, function () { self._pend = null; self._pendForced = false; });
  } finally { this._syncing = false; }
}
_apply() {                               // "Apply to the whole recording": read back when saved, else computed with the waiting mark
  var w = this._want(), S = this._store(), self = this, n = Math.max(1, Math.min(6, this._part().subs.length));
  if (!this._part().subs.length) return;
  this._cancel('apply'); var tok = this._tok.apply, hit = S.whole[w.whole];
  if (hit && !this._forceApply) { if (!hit.summary) hit.summary = this._computeWhole(0, 1); this._applied = { key: w.whole, how: 'read', date: hit.date, summary: hit.summary }; this._bump(); return; }
  this._forceApply = false; var steps = [];
  for (var q = 0; q < n; q++) (function (q) { steps.push({ view: 'whole', ms: self._core().B.delayMs(w.whole + q, 300, 0.01, self._rec().T_rec * self._part().subs.length / n), label: 'regions, part ' + (q + 1) + ' of ' + n,
    fn: function () { var d = self._computeWhole(q, n); if (d) { var dt = self._now(); S.whole[w.whole] = { p: w.p, date: dt, summary: d }; self._applied = { key: w.whole, how: 'computed', date: dt, summary: d }; } } }); })(q);
  this._run('apply', steps, tok, null);
}
componentDidMount() { this._sync(); }
componentDidUpdate() { this._sync(); this._drawAll(); this._measure(false); }
componentWillUnmount() { ['preview', 'overview', 'apply'].forEach(function (k) { this._cancel(k); }, this); this._loopOff(); this._rootOff(); this._unobs(); }
// ------------------------------------------------------------------ drawing: one canvas per view, the waiting mark's loop
_canvasRef(view) { var self = this; this._cvRef = this._cvRef || {};
  if (!this._cvRef[view]) this._cvRef[view] = function (el) { self._cv = self._cv || {}; if (el) { self._cv[view] = el; self._obs(el); self._sig = {}; self._drawAll(); } else { delete self._cv[view]; } };
  return this._cvRef[view]; }
_obs(el) { var self = this; if (typeof window === 'undefined' || !window.ResizeObserver) return;
  if (!this._ro) { this._ro = new ResizeObserver(function () { self._sig = {}; self._drawAll(); });
    this._vis = function () { self._hidden = !!document.hidden; if (!self._hidden) self._loop(); };
    if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', this._vis); }
  this._ro.observe(el.parentElement || el); }
_unobs() { if (this._ro) { this._ro.disconnect(); this._ro = null; } if (this._vis && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._vis); this._vis = null; }
_waitOf(view) { var J = this._job || {}; if (view === 'overview') return !!J.overview; return !!(J.preview && J.preview.views.indexOf(view) >= 0); }
_reduced() { return typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : false; }
_drawAll(t) {
  var self = this, cv = this._cv || {}, L = this._drawLib(), C = this._pals()[this._pal()], R = this._R || {}, now = t === undefined ? this._t || 0 : t, calm = this._paused() || this._reduced();
  this._sig = this._sig || {};
  Object.keys(cv).forEach(function (view) { var el = cv[view], par = el.parentElement || el, r = par.getBoundingClientRect ? par.getBoundingClientRect() : { width: 800 };
    var w = Math.max(80, Math.floor(r.width || 800)), h = +(el.getAttribute ? el.getAttribute('data-h') : 0) || 100, dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
    var wait = self._waitOf(view), d = R[view] && self._viewOk(view) ? R[view].data : null, sg = [w, h, dpr, self._pal(), R[view] ? R[view].key : '', wait, wait && !calm ? now : 0, self._page(), view === 'overview' ? JSON.stringify(self._span()) : ''].join('|');
    if (self._sig[view] === sg) return; self._sig[view] = sg;
    if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
    var ctx = el.getContext && el.getContext('2d'); if (!ctx) return;
    if (d && view === 'raw') { var pg = self._page(); d = Object.assign({}, d, { shown: d.members.map(function (m, i) { return i; }).slice(pg * 3, pg * 3 + 3), peaks: d.trains }); }
    if (d && view === 'overview') { var sp = self._span(); d = Object.assign({}, d, { t0: sp.t0, len: sp.len }); }
    L.draw(ctx, view, w, h, dpr, d, C, wait ? { t: calm ? 0 : now, calm: calm } : null, L.spin); });
}
_viewOk(view) { return view === 'overview' || this._views().indexOf(view) >= 0; }
_anyWait() { var J = this._job || {}; return !!(J.preview || J.overview || J.apply); }
_raf() { var h = this._hostExtra || {}; return h.raf || (typeof window !== 'undefined' && window.requestAnimationFrame ? window.requestAnimationFrame.bind(window) : null); }
_caf() { var h = this._hostExtra || {}; return h.caf || (typeof window !== 'undefined' && window.cancelAnimationFrame ? window.cancelAnimationFrame.bind(window) : function () {}); }
// The loop runs only while something computes, the motion is not paused and the page is visible.
_loop() { var self = this, raf = this._raf();
  if (this._fr || !raf || this._paused() || this._hidden || !this._anyWait()) return;
  this._fr = raf(function (ts) { self._fr = null; self._t = ts / 1000; self._drawAll(self._t); self._loop(); }); }
_loopOff() { if (this._fr) { this._caf()(this._fr); this._fr = null; } }
// ------------------------------------------------------------------ the tutorials (shared/tour_rt.js)
_tourRt() {
  if (this._TRT) return this._TRT;
/*TOUR_RT*/
  this._TRT = { list: tourList, find: tourFind, step: tourStep, view: tourView, next: tourNext, prev: tourPrev }; return this._TRT;
}
_tours() { if (!this._TR) this._TR = /*TOURS*/; return this._TR; }
_tourDo() {                              // the actions behind "Do it for me"
  var self = this, set = function (o) { return function () { self.setState(o); }; }, sp = function (id, v) { return function () { self._setParam(id, v); }; };
  var start = function (o) { return function () { self.setState(Object.assign({ tstart: (o.layer || 'standard') + ':' + (o.kind || 'raw'), bank: 'synth', kind: 'raw', rec: 0, t0: 10, len: 5, sub: 0, page: 0, layer: 'standard', mode: 'loaded', ed: null, sel: null, explain: false, leftOpen: true, rightOpen: true, cfgOpen: false, tourMenu: false, paused: false }, o)); }; };
  return {
    startStandard: start({}), startTrains: start({ kind: 'trains' }), startAuthor: start({ layer: 'author', mode: 'preparing' }),
    startExpert: start({ layer: 'expert', mode: 'preparing' }), startGuided: start({ layer: 'guided' }),
    hideLeft: set({ leftOpen: false }), showLeft: set({ leftOpen: true }), hideRight: set({ rightOpen: false }), showRight: set({ rightOpen: true }),
    pickRec3: set({ rec: 2, sub: 0, page: 0 }), pickRec2: set({ rec: 1, sub: 0, page: 0 }), kindTrains: set({ kind: 'trains' }), kindRaw: set({ kind: 'raw' }),
    bankIll: set({ bank: 'illustrative', rec: 0, t0: 10, ed: null }), bankSynth: set({ bank: 'synth', rec: 0, t0: 10, ed: null }),
    span10: set({ len: 10 }), spanLater: function () { var s = self._span(); self.setState({ t0: s.t0 + s.len }); },
    region2: set({ sub: 1, page: 0 }), page2: set({ page: 1 }),
    thr4: sp('detect_threshold', 4), bp3000: sp('raw_bandpass_hz', '300-3000'), refMedian: sp('raw_reference', 'median'),
    bin20: sp('w_size_s', 0.02), bin10: sp('w_size_s', 0.01), smooth100: sp('gaussian_window_s', 0.1), w256: sp('window_bins', 256), w18000: sp('window_bins', 18000),
    max3: sp('mfr_max_hz', 3), maxOff: sp('mfr_max_hz', null),
    recompute: function () { self._nRe = (self._nRe || 0) + 1; self._force = self._kind() === 'raw' ? 'raw' : 'raster'; self._bump(); },
    apply: function () { self._apply(); }, cfgOpen: set({ cfgOpen: true }),
    explainOn: set({ explain: true }), explainOff: set({ explain: false, sel: null }), selBin: set({ sel: 'w_size_s', rightOpen: true }), selSpan: set({ sel: 'preview_span' }),
    layerGuided: set({ layer: 'guided' }), layerStandard: set({ layer: 'standard' }), layerExpert: set({ layer: 'expert' }), layerAuthor: set({ layer: 'author' }),
    modeLoaded: set({ mode: 'loaded' }), modePreparing: set({ mode: 'preparing' }),
    pauseOn: function () { self.setState({ paused: true }); self._loopOff(); }, pauseOff: function () { self.setState({ paused: false }); },
    palOlive: set({ pal: 'olive' }), palRose: set({ pal: 'rose' })
  };
}
_tourOk() {                              // the predicates: a step is done when its predicate holds
  var self = this, S = function () { return self.state || {}; }, R = function (v) { return (self._R || {})[v]; };
  var at = function (o) { return function () { return Object.keys(o).every(function (k) { return S()[k] === o[k]; }); }; };
  var ready = function (layer, mode, kind) { return function () { return S().tstart === layer + ':' + kind && self._bankK() === 'synth' && self._layer() === layer && self._mode() === mode && self._kind() === kind && !S().ed && !self._explainOn(); }; };
  var landed = function () { var w = self._want(); return self._views().every(function (v) { return R(v) && R(v).key === w[v]; }) && !(self._job || {}).preview; };
  return {
    standardReady: ready('standard', 'loaded', 'raw'), trainsReady: ready('standard', 'loaded', 'trains'), authorReady: ready('author', 'preparing', 'raw'),
    expertReady: ready('expert', 'preparing', 'raw'), guidedReady: ready('guided', 'loaded', 'raw'),
    leftHidden: function () { return !self._open('left'); }, leftShown: function () { return self._open('left') && S().leftOpen === true; },
    rightHidden: function () { return !self._open('right'); }, rightShown: function () { return self._open('right') && S().rightOpen === true; },
    rec3: function () { return self._recI() === 2; }, rec2: function () { return self._recI() === 1; }, kindTrains: function () { return self._kind() === 'trains'; }, kindRaw: function () { return self._kind() === 'raw' && S().kind === 'raw'; },
    bankIll: function () { return self._bankK() === 'illustrative'; }, bankSynth: function () { return self._bankK() === 'synth' && S().bank === 'synth'; },
    span10: function () { return self._span().len === 10; }, spanLater: function () { return self._span().t0 >= 20; },
    region2: function () { return self._subI() === 1; }, page2: function () { return self._page() === 1; },
    thr4: function () { return self._cfg().detection.detect_threshold === 4; }, bp3000: function () { return self._prop().bp === '300-3000'; }, refMedian: function () { return self._prop().ref === 'median'; },
    bin20: function () { return self._cfg().w_size_s === 0.02; }, bin10: function () { return self._cfg().w_size_s === 0.01 && !!S().ed; }, smooth100: function () { return self._cfg().gaussian_window_s === 0.1; },
    w256: function () { return self._W() === 256; }, w18000: function () { return self._W() === 18000 && !!S().ed && S().ed.W === 18000; },
    max3: function () { return self._prop().mfrMax === 3; }, maxOff: function () { return self._prop().mfrMax === null && !!S().ed && S().ed.prop && 'mfrMax' in S().ed.prop; },
    refusedByCode: function () { return !self._compliance().codeOk; }, complies: function () { return self._compliance().ok; }, propFails: function () { return self._compliance().codeOk && !self._compliance().propOk; },
    viewsLanded: landed, readBack: function () { return landed() && self._views().every(function (v) { return R(v).how === 'read'; }); },
    recomputed: function () { return !!self._nRe && landed() && R(self._views()[0]).how === 'computed'; },
    applied: function () { return !!self._applied && self._applied.key === self._want().whole && !(self._job || {}).apply; }, cfgOpen: at({ cfgOpen: true }),
    explainOn: function () { return self._explainOn(); }, explainOff: function () { return !self._explainOn() && S().explain === false; }, selBin: at({ sel: 'w_size_s' }), selSpan: at({ sel: 'preview_span' }),
    isGuided: function () { return self._layer() === 'guided'; }, isStandard: function () { return self._layer() === 'standard'; }, isExpert: function () { return self._layer() === 'expert'; }, isAuthor: function () { return self._layer() === 'author'; },
    isLoaded: function () { return self._mode() === 'loaded'; }, isPreparing: function () { return self._mode() === 'preparing'; },
    isPaused: function () { return self._paused(); }, notPaused: function () { return !self._paused() && S().paused === false; },
    palOlive: function () { return self._pal() === 'olive'; }, palRose: function () { return self._pal() === 'rose' && S().pal === 'rose'; }
  };
}
_tourOkNow() { var st = (this.state || {}).tour, R = this._tourRt(), step = st && R.step(this._tours(), st);
  if (!step || !step.expect) return true; var f = this._tourOk()[step.expect]; return f ? !!f() : false; }
_rootOff() { if (this._rootL && typeof window !== 'undefined') { window.removeEventListener('resize', this._rootL); window.removeEventListener('scroll', this._rootL, true); } this._rootL = null; this._root = null; }
_rootRef(el) { var self = this; if (!el) { this._rootOff(); return; } this._root = el;
  if (!this._rootL && typeof window !== 'undefined' && window.addEventListener) { this._rootL = function () { self._measure(true); };
    window.addEventListener('resize', this._rootL); window.addEventListener('scroll', this._rootL, true); } }
// The ring: measured from the element with data-tour="<target>" after each render that changes the step, again on
// resize and scroll; the target scrolled into view inside its panel once per step.
_measure(force) {
  var s = this.state || {}, st = s.tour, R = this._tourRt(), step = st && R.step(this._tours(), st), root = this._root;
  if (!step || !root || !root.querySelector) { if (s.ring) this.setState({ ring: null }); return; }
  var key = st.id + ':' + st.i, el = root.querySelector('[data-tour="' + step.target + '"]');
  if (!el) { if (s.ring) this.setState({ ring: null }); return; }
  if (this._scrolled !== key && el.scrollIntoView) { this._scrolled = key; try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} }
  var r = el.getBoundingClientRect(), vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, vh = (typeof window !== 'undefined' && window.innerHeight) || 900;
  var ring = { x: Math.round(r.left) - 4, y: Math.round(r.top) - 4, w: Math.round(r.width) + 8, h: Math.round(r.height) + 8, vw: vw, vh: vh, key: key }, o = s.ring;
  if (!o || o.key !== key || Math.abs(o.x - ring.x) > 0.5 || Math.abs(o.y - ring.y) > 0.5 || Math.abs(o.w - ring.w) > 0.5 || Math.abs(o.h - ring.h) > 0.5 || o.vw !== vw || o.vh !== vh) this.setState({ ring: ring });
}
_coachSlot(ring) {                       // a fixed place for the coach card that does not cover the target
  var vw = ring ? ring.vw : 1440, vh = ring ? ring.vh : 900, slots;
  if (vw >= 1100) slots = [{ x: Math.round((vw - 520) / 2), y: vh - 300, w: 520, h: 280 }, { x: Math.round((vw - 520) / 2), y: 70, w: 520, h: 280 }, { x: 16, y: 70, w: 360, h: 300 }, { x: vw - 376, y: 70, w: 360, h: 300 }, { x: 16, y: vh - 316, w: 360, h: 300 }, { x: vw - 312, y: 70, w: 296, h: 300 }];
  else slots = [{ x: 12, y: vh - 272, w: vw - 24, h: 260 }, { x: 12, y: 12, w: vw - 24, h: 260 }];
  var hit = function (a) { return ring && a.x < ring.x + ring.w && ring.x < a.x + a.w && a.y < ring.y + ring.h && ring.y < a.y + a.h; };
  for (var i = 0; i < slots.length; i++) if (!hit(slots[i])) return slots[i];
  return slots[slots.length - 1];
}
// ------------------------------------------------------------------ formatting
_segs(text) {
  var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text);
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false });
  return out;
}
_num(v, d) { var s = (d === undefined ? String(v) : v.toFixed(d)), p = s.split('.'); p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' '); return p.join('.'); }
_ms(v) { return this._num(Math.round(v * 1e6) / 1e3) + ' ms'; }
_fmt(id, v) {
  var self = this, c = this._cfg();
  if (id === 'raw_bandpass_hz') return v ? v.replace('-', '–') + ' Hz' : 'off';
  if (id === 'raw_reference') return v === 'none' ? 'none' : v;
  if (id === 'detect_threshold') return v + ' × noise';
  if (id === 'detect_exclude_sweep_ms') return v + ' ms';
  if (id === 'mfr_threshold_hz') return v + ' Hz';
  if (id === 'mfr_max_hz') return v === null ? 'off' : v + ' Hz';
  if (id === 'pitch_um') return v + ' µm';
  if (id === 'w_size_s' || id === 'gaussian_window_s') return this._ms(v);
  if (id === 'window_bins') return this._num(v) + ' bins · ' + this._num(Math.round(v * c.w_size_s * 1000) / 1000) + ' s';
  if (id === 'fs_raw_hz') return this._num(v) + ' Hz';
  return String(v);
}
_block() {                               // the configuration block: the extraction (the code's keys and order), W, and the proposed settings apart
  var P = this._core().P, c = this._cfg(), o = {}, kind = this._kind(), pr = this._prop();
  P.EXTRACTION_KEYS.forEach(function (k) { if (k === 'detection') { if (kind === 'trains') o.detection = null; else { var d = {}; P.DETECTION_KEYS.forEach(function (q) { d[q] = c.detection[q]; }); o.detection = d; } } else o[k] = c[k]; });
  return { extraction: o, W: this._W(), proposed: { raw_bandpass_hz: kind === 'raw' ? this._bp() : null, raw_reference: kind === 'raw' && pr.ref !== 'none' ? pr.ref : null, mfr_max_hz: pr.mfrMax } };
}
_compliance() { var c = this._cfg(); return this._core().B.compliance(c, this._W(), this._bank().sidecar, '<the configuration>'); }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this.state || {}, layer = this._layer(), li = this._li(), mode = this._mode(), pal = this._pal(), edit = this._editable(), ex = this._explainOn();
  var segs = this._segs.bind(this), cfg = this._cfg(), kind = this._kind(), bank = this._bank(), bankK = this._bankK(), R = this._R || {}, J = this._job || {}, sel = s.sel || null;
  var chip = function (label, on, pick, extra) { return Object.assign({ label: label, on: on, pick: pick, bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)' }, extra || {}); };
  var info = function (id) { var E = self._explain(id, layer); return { id: id, aria: 'Explain ' + E.name, on: sel === id, show: ex, found: E.found, go: function () { self.setState({ sel: sel === id ? null : id, rightOpen: true }); } }; };
  // the top bar
  var layerTabs = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) { var on = layer === q[0];
    return { label: q[1], on: on, pick: function () { self.setState({ layer: q[0] }); }, weight: on ? 600 : 400, color: on ? 'var(--ink)' : 'var(--muted)', border: on ? '2px solid var(--accent)' : '2px solid transparent' }; });
  var modeChips = [['loaded', 'A loaded model'], ['preparing', 'Preparing a model']].map(function (q) { return chip(q[1], mode === q[0], function () { self.setState({ mode: q[0] }); }); });
  var palettes = Object.keys(this._pals()).map(function (k) { var P0 = self._pals()[k];
    return { label: P0.label, on: k === pal, ground: P0.ground, accent: P0.accent, line: P0.line, ring: k === pal ? '0 0 0 1.5px ' + P0.accent : 'none', pick: function () { self.setState({ pal: k }); self._sig = {}; } }; });
  // the left panel
  var recs = this._recs(), ri = this._recI(), S = this._store();
  var savedRec = function (r) { return Object.keys(S.whole).some(function (k) { var w = S.whole[k]; return w.p.bank === bankK && w.p.kind === kind && w.p.rec === r.name; }); };
  var recItems = recs.map(function (r, k) { var on = k === ri; return { name: r.name, dur: self._num(r.T) + ' s', saved: savedRec(r), savedLabel: 'saved', on: on, bg: on ? 'var(--line)' : 'transparent', pick: function () { self.setState({ rec: k, sub: 0, page: 0 }); } }; });
  var bankChips = ['synth', 'illustrative'].map(function (k) { return chip(self._banks()[k].label, bankK === k, function () { self.setState({ bank: k, rec: 0, sub: 0, page: 0 }); }); });
  var kindChips = [['raw', 'Raw recording'], ['trains', 'Spike trains']].map(function (q) { return chip(q[1], kind === q[0], function () { self.setState({ kind: q[0], page: 0 }); }); });
  var sp = this._span(), ov = R.overview, rec = this._rec();
  var spanOpts = [2, 5, 10, 20, 30, 60].filter(function (L) { return L <= sp.T; }).map(function (L) { return chip(L + ' s', sp.len === L, function () { self.setState({ len: L }); }); });
  var ovClick = function (e) { var el = e && e.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, width: 280 }, f = Math.max(0, Math.min(1, ((e.clientX || 0) - r.left - 4) / Math.max(1, r.width - 8)));
    self.setState({ t0: Math.round(Math.max(0, Math.min(sp.T - sp.len, f * sp.T - sp.len / 2)) * 10) / 10 }); };
  var ovKey = function (e) { var k = e && e.key; if (k === 'ArrowLeft' || k === 'ArrowRight') { if (e.preventDefault) e.preventDefault(); self.setState({ t0: Math.max(0, Math.min(sp.T - sp.len, sp.t0 + (k === 'ArrowLeft' ? -1 : 1) * sp.len / 2)) }); } };
  // the status of a view: where its data came from
  var statusOf = function (view) { var r = R[view], jb = view === 'overview' ? J.overview : J.preview, waiting = view === 'overview' ? !!J.overview : !!(jb && jb.views.indexOf(view) >= 0);
    var cur = waiting && jb.view === view;
    return { waiting: waiting, waitLabel: waiting ? (cur ? 'Computing ' + jb.label + ' · ' + jb.progress + ' %' : 'Queued after ' + jb.label) : '', simLabel: 'simulated wait',
      has: !!r && !waiting, how: r ? (r.how === 'read' ? 'read from the saved results · ' + r.date : 'computed now · saved') : '', readBack: !!r && r.how === 'read',
      recompute: function () { self._nRe = (self._nRe || 0) + 1; if (view === 'overview') { self._forceOv = true; self._R.overview = null; } else self._force = view; self._bump(); } }; };
  // the centre's views
  var part = this._part(), mem = this._members(), nSub = part.subs.length, pg = this._page(), nPg = Math.ceil(mem.length / 3);
  var Rr = R.raw && R.raw.data, Rs = R.raster && R.raster.data, Rc = R.counts && R.counts.data, Rf = R.ifr && R.ifr.data;
  var stat = function (id, label, value) { return { label: label, value: value, info: info(id) }; };
  var VIEW = {
    raw: { title: 'Raw voltage', tour: 'view-raw', h: 150, stats: Rr ? [stat('stat_noise_level', 'noise σ', self._num(Rr.noise[Math.min(pg * 3, Rr.noise.length - 1)], 1) + ' µV'),
        stat('detect_threshold', 'threshold', '−' + self._num(Rr.thr[Math.min(pg * 3, Rr.thr.length - 1)], 1) + ' µV'), stat('stat_spike_count', 'peaks in the span', String(Rr.peaksIn.reduce(function (a, b) { return a + b; }, 0)))] : [],
      tag: (this._bp() ? 'band-pass ' + this._prop().bp.replace('-', '–') + ' Hz' : 'no filter') + ' · ' + (this._prop().ref === 'none' ? 'no reference' : this._prop().ref + ' reference') + (this._bp() || this._prop().ref !== 'none' ? ' · proposed' : ''),
      math: 'σ_{e} = mean over 20 chunks of 0.5 s of median|v_{e} − median v_{e}| / 0.6745; a spike at sample s ⇔ v_{e}[s] < −T σ_{e} and v_{e}[s] is the lowest within ±n_{δ} samples, n_{δ} = int(exclude_sweep_ms · fs_{raw} / 1000)',
      code: 'SpikeInterface peak_detection/by_channel.py ByChannelPeakDetector; sbitool/recordings/si.py from_recording (no filter, no reference today)' },
    raster: { title: 'Spikes of the region', tour: 'view-raster', h: Math.max(72, Math.min(160, mem.length * 12 + 16)), stats: Rs ? [stat('stat_spike_count', 'spikes in the span', String(Rs.nSpan)), stat('electrodes_per_subset', 'electrodes', String(Rs.members.length))] : [],
      tag: kind === 'raw' ? 'detected in the span' : 'spike trains as given',
      math: 't_{e,j} = s_{e,j} / fs_{raw}, e ∈ S, the region shown; S formed on the whole recording’s rates MFR_{e} = N_{e} / T_{rec}',
      code: 'Sbi-extractor channel_subset_extraction.py mean_firing_rates, partition_subregions; sbitool/windows.py subregions' },
    counts: { title: 'Counts per bin', tour: 'view-counts', h: 90, stats: Rc ? [stat('w_size_s', 'bin width', self._ms(Rc.dt)), stat('stat_spike_count', 'spikes counted', String(Rc.total))] : [],
      tag: 'bins of the whole recording',
      math: 'C_{S}[k] = Σ_{e ∈ S} #{j : k Δt ≤ t_{e,j} < (k + 1) Δt}, K = int(T_{rec} / Δt)',
      code: 'hpc/dsn/generate_burst_data.py compute_ifr_trace (numpy.histogram)' },
    ifr: { title: 'Smoothed trace and windows', tour: 'view-ifr', h: 130, stats: Rf ? [stat('gaussian_window_s', 'kernel', self._num(Rf.sigmaBins, 2) + ' bins'), stat('window_bins', 'windows per region', String(Rf.nWin))] : [],
      tag: 'spikes per bin per electrode',
      math: 'x_{S}[k] = max(0, Σ_{m = −r}^{r} g[m] C_{S}[k + m]) / n_{e}, σ_{b} = σ_{sm} / Δt, r = int(4 σ_{b} + 0.5); windows x_{S}[jW : (j + 1)W], j = 0 … ⌊K / W⌋ − 1',
      code: 'scipy.ndimage.gaussian_filter1d in compute_ifr_trace; channel_subset_extraction.py subregion_ifr; bank_real.py windows_of' } };
  var views = this._views().map(function (v) { var V = VIEW[v], st = statusOf(v);
    return Object.assign({ key: v, title: V.title, tour: V.tour, h: V.h, stats: V.stats, tag: V.tag, setCanvas: self._canvasRef(v), mathS: segs(V.math), code: V.code,
      showMath: ex && li >= 2, aria: V.title + ', drawn on the preview span ' + sp.t0 + ' to ' + (sp.t0 + sp.len) + ' s' }, st); });
  // the right panel: the settings in pipeline order
  var ro = mode === 'loaded' ? 'Read-only: the values came with the loaded model.' : (edit ? '' : 'Read-only in this layer: a model’s values are set in the author layer.');
  var warn = this._core().P.warnings(cfg).filter(function () { return kind === 'raw'; });
  var item = function (p) { var v = self._get(p), E = self._explain(p.id, layer), pw = warn.filter(function (w) { return w.id === p.id; });
    var it = { id: p.id, tour: 'ctl-' + p.id, nameS: segs(E.name), shown: self._fmt(p.id, v), proposed: !!p.proposed, propLabel: 'proposed', info: info(p.id),
      code: p.path === 'W' ? 'W (the bundle’s)' : p.path.indexOf('prop.') === 0 ? 'proposed.' + p.id : 'extraction.' + p.path, showCode: li >= 2,
      isRange: edit && (p.ctl === 'range' || (p.ctl === 'rangeOff' && v !== null)), isSeg: edit && (p.ctl === 'seg' || p.ctl === 'rangeOff'),
      min: p.min_, max: p.max, step: p.step, v: v === null ? p.min_ : v, set: function (e) { self._setParam(p.id, Number(e.target.value)); },
      bgSel: sel === p.id ? 'var(--line)' : 'transparent', hasProb: pw.length > 0 && ex, prob: pw.map(function (w) { return w.text; }).join(' '), hasProbMark: pw.length > 0, probMark: 'zero samples: no spike is detected', opts: [] };
    if (p.ctl === 'seg') it.opts = p.opts.map(function (o) { return chip(o[1], v === o[0], function () { self._setParam(p.id, o[0]); }); });
    if (p.ctl === 'rangeOff') it.opts = [chip('Off', v === null, function () { self._setParam(p.id, null); }), chip('On', v !== null, function () { if (v === null) self._setParam(p.id, 3); })];
    return it; };
  var PR = this._params().filter(function (p) { return li >= p.min && (!p.rawOnly || kind === 'raw'); });
  var groups = this._groups().filter(function (g) { return PR.some(function (p) { return p.group === g[0]; }); }).map(function (g) {
    return { key: g[0], tour: 'group-' + g[0], title: g[1], items: PR.filter(function (p) { return p.group === g[0]; }).map(item) }; });
  // the explanation of the selected setting (only with the switch on)
  var E0 = sel ? this._explain(sel, layer) : null, showEx = ex && !!sel;
  // compliance
  var CP = this._compliance(), nameOf = function (id) { return self._explain(id, layer).name; }, mark = function (ok) { return ok === true ? '✓' : ok === false ? '✗' : '—'; };
  var codeRows = CP.codeRows.map(function (r) { return { label: segs(nameOf(r.key)), mine: self._fmt(r.key, r.mine), bank: r.missing ? 'not recorded' : (r.key === 'w_size_s' ? self._ms(r.bank) : String(r.bank)), mark: mark(r.ok),
    col: r.ok === false ? 'var(--flag)' : r.ok ? 'var(--accent)' : 'var(--muted)', note: r.missing && r.ok === null ? 'not recorded by the bank · not compared by the code' : (r.ok === false ? 'refused by the code' : 'equal'), info: info(r.key), tour: 'row-' + r.key }; });
  var propRows = CP.propRows.map(function (r) { var isW = r.key === 'window_bins';
    return { label: segs(isW ? nameOf('window_bins') : nameOf('window_bins') + ' × ' + nameOf('w_size_s')), mine: isW ? self._num(r.mine) + ' bins' : self._num(Math.round(r.mine * 1e6) / 1e6) + ' s',
      bank: r.missing ? 'not recorded' : (isW ? self._num(r.bank) + ' bins' : self._num(r.bank) + ' s'), mark: mark(r.ok), col: r.ok === false ? 'var(--flag)' : r.ok ? 'var(--accent)' : 'var(--muted)',
      note: r.ok === false ? 'differs (checked here)' : r.ok ? 'equal' : 'not recorded by the bank', info: info('window_bins'), tour: 'row-' + r.key }; });
  var noneRows = CP.noneRows.map(function (r) { return { label: segs(nameOf(r.key)), mine: self._fmt(r.key, r.mine), bank: 'not recorded', mark: '—', col: 'var(--muted)', note: 'the bank does not record it; cannot be compared', info: info(r.key), tour: 'row-' + r.key }; });
  var status = !CP.codeOk ? 'The code would refuse this configuration' : !CP.propOk ? 'Does not match the simulated windows (proposed check)' : 'Complies with the simulated data';
  var reasons = (CP.codeMessage ? [CP.codeMessage] : []).concat(CP.propRows.filter(function (r) { return r.ok === false; }).map(function (r) {
    return r.key === 'window_bins' ? 'W is ' + r.mine + ' bins, the bank’s W is ' + r.bank + ' bins: the windows would not have the simulated length. Checked here; the code does not make this check yet (proposed).'
      : 'A window lasts ' + (Math.round(r.mine * 1e6) / 1e6) + ' s, the bank’s T_{win} is ' + r.bank + ' s. Checked here; the code does not make this check yet (proposed).'; }));
  var probs = this._core().P.validate(Object.assign({}, cfg)).concat(warn.map(function (w) { return w.text; }));
  // apply and the saved results
  var JA = J.apply, ap = this._applied && this._applied.key === this._want().whole ? this._applied : null, recName = this._recMeta().name;
  var cacheDir = bank.recPath + 'sbitool_cache/' + recName + '/';
  // the tutorials
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow());
  var tourItems = TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps, start: function () { self.setState({ tour: { id: t.id, i: 0 }, tourMenu: false, ring: null }); } }; });
  var ring = tv.on && s.ring && s.ring.key === (tst.id + ':' + tst.i) ? s.ring : null, slot = this._coachSlot(ring), stepNow = tv.on ? TR.step(TT, tst) : null;
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  var leftOpen = this._open('left'), rightOpen = this._open('right');
  return {
    setRoot: this._rootCb, rootCls: 'wb pal-' + pal + (this._paused() ? ' wb-still' : ''),
    layerTabs: layerTabs, layerName: ['Guided', 'Standard', 'Expert', 'Author'][li], modeChips: modeChips, palettes: palettes,
    modeLabel: mode === 'loaded' ? 'read-only' : (edit ? 'editable' : 'read-only in this layer'),
    explainOn: ex, explainLabel: ex ? 'Explanations on' : 'Explanations off', toggleExplain: function () { self.setState({ explain: !ex }); },
    paused: this._paused(), pauseLabel: this._paused() ? 'Resume motion' : 'Pause motion', togglePause: function () { var v = !self._paused(); self.setState({ paused: v }); if (v) self._loopOff(); },
    tourMenuOn: !!s.tourMenu && !tv.on, toggleMenu: function () { self.setState({ tourMenu: !s.tourMenu }); }, tourMenuLabel: s.tourMenu ? 'Close the list' : 'Tutorials', tourItems: tourItems, tourDataS: segs(TT.data || ''),
    // panels
    leftOpen: leftOpen, leftClosed: !leftOpen, rightOpen: rightOpen, rightClosed: !rightOpen,
    toggleLeft: function () { self.setState({ leftOpen: !leftOpen }); }, toggleRight: function () { self.setState({ rightOpen: !rightOpen }); },
    leftHandle: leftOpen ? '‹' : '›', rightHandle: rightOpen ? '›' : '‹', leftAria: leftOpen ? 'Hide the source panel' : 'Show the source panel', rightAria: rightOpen ? 'Hide the settings panel' : 'Show the settings panel',
    // left
    bankChips: bankChips, bankInfo: info('data_folder_simulations'), bankPath: bank.path + (bankK === 'illustrative' ? ' · illustrative' : ''),
    folderInfo: info('data_folder_recordings'), folderPath: bank.recPath, folderTag: 'illustrative recordings', recInfo: info('selected_recording'), recItems: recItems,
    kindChips: kindChips, kindInfo: info('source_kind'), fsInfo: info('fs_raw_hz'), fsShown: this._fmt('fs_raw_hz', rec.fs), durShown: this._num(this._recMeta().T) + ' s',
    spanInfo: info('preview_span'), spanShown: this._num(sp.t0, 1) + '–' + this._num(sp.t0 + sp.len, 1) + ' s', spanOpts: spanOpts,
    spanPrev: function () { self.setState({ t0: Math.max(0, sp.t0 - sp.len) }); }, spanNext: function () { self.setState({ t0: Math.min(sp.T - sp.len, sp.t0 + sp.len) }); },
    ovCanvas: this._canvasRef('overview'), ovClick: ovClick, ovKey: ovKey, ovWhat: ov ? ov.data.what : '', ovStatus: statusOf('overview'),
    ovAria: 'The whole recording, ' + this._num(sp.T, 0) + ' s; the preview span ' + this._num(sp.t0, 1) + ' to ' + this._num(sp.t0 + sp.len, 1) + ' s is shaded. Click to move it; arrow keys step it.',
    cacheInfo: info('cache_folder'), cachePath: cacheDir, cacheTag: 'proposed layout',
    illusNote: 'The folder, the recordings and their signal are illustrative, made in this page from a fixed seed; the rules applied to them are the code’s.',
    // centre
    recName: recName, regionInfo: info('n_subsets'), regionShown: nSub ? 'Region ' + (this._subI() + 1) + ' of ' + nSub : 'No region', hasRegions: nSub > 0, noRegions: nSub === 0,
    regionPrev: function () { self.setState({ sub: Math.max(0, self._subI() - 1), page: 0 }); }, regionNext: function () { self.setState({ sub: Math.min(nSub - 1, self._subI() + 1), page: 0 }); },
    refusedText: part.err ? (ex ? 'Refused: ' + part.err : 'Refused · too few electrodes for the regions') : '', isRaw: kind === 'raw',
    elecInfo: info('electrodes_per_subset'), elecShown: mem.length ? 'Electrodes ' + (pg * 3 + 1) + '–' + Math.min(mem.length, pg * 3 + 3) + ' of ' + mem.length : '',
    pagePrev: function () { self.setState({ page: Math.max(0, pg - 1) }); }, pageNext: function () { self.setState({ page: Math.min(Math.max(0, nPg - 1), pg + 1) }); },
    views: views, illusTag: 'Illustrative signal · simulated waits', standIn: kind === 'raw' ? 'regions from the planted spikes (illustrative)' : '',
    standInNote: 'Raw recording: the regions are formed on the rates of the spikes planted in the illustrative voltage, standing in for a detection over the whole recording; the detection settings act on the preview span.',
    // right
    groups: groups, roLabel: ro ? (mode === 'loaded' ? 'read-only · loaded model' : 'read-only in this layer') : 'editable', roNote: ro, hasRoNote: ex && !!ro,
    showEx: showEx, exTitleS: segs(E0 ? E0.name : ''), exUnit: E0 ? E0.unit : '', exHasUnit: !!(E0 && E0.unit), exFound: E0 ? E0.found : true,
    exSections: E0 ? E0.sections.map(function (x) { return { label: x.label, textS: segs(x.text) }; }) : [], exClose: function () { self.setState({ sel: null }); },
    // the bottom strip
    status: status, statusCol: CP.ok ? 'var(--accent)' : 'var(--flag)', codeRows: codeRows, propRows: propRows, noneRows: noneRows,
    codeClass: 'checked by the code', propClass: 'checked here, proposed', noneClass: 'not recorded by the bank',
    hasReasons: ex && reasons.length > 0, reasons: reasons.map(function (t) { return { textS: segs(t) }; }),
    codeCite: 'sbitool/export.py _extraction_vs_bank', propCite: 'not in the code yet',
    cfgOpen: !!s.cfgOpen, cfgLabel: s.cfgOpen ? 'Hide the configuration' : 'Show the configuration', toggleCfg: function () { self.setState({ cfgOpen: !s.cfgOpen }); },
    cfgJson: JSON.stringify(this._block(), null, 2), cfgValid: probs.length === 0, cfgValidText: probs.length ? probs.length + ' problem' + (probs.length > 1 ? 's' : '') : 'valid for the code',
    cfgProbs: probs.map(function (t) { return { text: t }; }), cfgHasProbs: ex && probs.length > 0, cfgNote: 'The key “proposed” holds settings the code does not read yet.',
    canApply: nSub > 0 && !JA, applyLabel: JA ? 'Applying…' : 'Apply to the whole recording', applyNow: function () { self._apply(); },
    applyWaiting: !!JA, applyWait: JA ? 'Computing ' + JA.label + ' · ' + JA.progress + ' %' : '', applyDone: !!ap && !JA, applyHow: ap ? (ap.how === 'read' ? 'read from the saved results · ' + ap.date : 'computed now · saved') : '',
    applySummary: ap ? ap.summary.regions + ' regions × ' + ap.summary.perRegion + ' windows = (' + ap.summary.windows + ', 1, ' + this._num(ap.summary.W) + ')' : '', applyWhere: cacheDir + 'extraction/',
    applyRecompute: function () { self._forceApply = true; self._apply(); }, applyNone: !ap && !JA, applyNoneLabel: 'not applied to this recording yet', applyInfo: info('cache_folder'),
    // the coach card and the ring
    tourOn: tv.on, tTitle: tv.title, tCount: tv.on ? 'Step ' + tv.count : '', tStepTitle: tv.stepTitle, tTextS: segs(tv.text),
    tHasAction: tv.hasAction, tWaiting: tv.waiting, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast, tCanBack: tv.on && !tv.isFirst,
    tDo: function () { var a = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a) a(); },
    tNext: function () { self.setState({ tour: TR.next(TT, tst), ring: null }); }, tBack: function () { self.setState({ tour: TR.prev(TT, tst), ring: null }); },
    tEnd: function () { self.setState({ tour: null, ring: null }); },
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0, coachX: slot.x, coachY: slot.y, coachW: slot.w, coachH: slot.h
  };
}
}
