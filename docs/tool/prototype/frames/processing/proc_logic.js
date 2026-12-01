class Component extends DCLogic {
// The Processing layout (D-232): ONE page in which the data-visualization windows are always present and the results
// of the preprocessing and of the analysis are drawn on them as overlays. A copy of frames/bench/bench_logic.js (the
// workbench's chain, pages, checks and saved results) with: the settings menu of V1; the right menu of V2.3 in three
// stacked sections (Preprocessing, Analysis, Visualization); the steps that are RUN (before a step is run its overlay
// does not exist); the traces' stage (V2.4); one selection of electrodes for the page, set by the probe picker of the
// raster and trace panels and by the probe window (V2.5); the subregions on the probe by shape and hue (V2.6); the
// whole well's histogram of the analysis layout. It computes nothing the two layouts did not compute.
// ------------------------------------------------------------------ the inlined libraries
_core() {
  if (this._K) return this._K;
/*PREP_CORE*/
/*BENCH_CORE*/
  var P = prepCore(); this._K = { P: P, B: procCore(P) }; return this._K;
}
_drawLib() {
  if (this._DL) return this._DL;
/*BENCH_DRAW*/
/*LOGO_SPINNER*/
  var DR = procDraw(); this._DL = { draw: DR.draw, geo: DR, spin: logoSpinner }; return this._DL;
}
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer);
}
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
// shared/palettes.json (written by make_palettes.py): every token, the two secondary hues, ok, the three ramps
_pals() { if (!this._PL) { var J = /*PALS*/, out = {}; J.order.forEach(function (k) { out[k] = Object.assign({ label: k.charAt(0).toUpperCase() + k.slice(1) }, J.palettes[k]); }); this._PL = out; } return this._PL; }
// shared/panels.json: the registry of the panels and the layout's presets
_panelsReg() { if (!this._PR) this._PR = /*PANELS*/; return this._PR; }
// bench_meta.py: what SpikeInterface returns for each recording of the two folders (real objects, the frame's signal)
_meta() { if (!this._MD) this._MD = /*META*/; return this._MD; }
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
// The simulated data (D-221, G3: named by their folder, never "illustrative" or "synthetic" on the screen). "user":
// the bank the user names (its sidecar as the Sbi-extractor's banks write it: w_size 0.02 s, W 256, T_win 5.12 s,
// latent_spec.n_e 9). "synth": the tutorial's bank, used only while a tour runs: the synthetic project's
// (hpc/pipeline/projects/synth/synth.json synthetic.builder fs 100.0, T_win 180.0; hpc/pipeline/stages/synthetic.py
// expect(): W = int(round(T_win fs)) = 18000; hpc/joint/stage1/build_latent_bank.py build_sidecar: w_size = 1 / fs
// = 0.01, latent_spec without n_e); its smoothing 0.04 s (bench_burst_provider.py) no sidecar records.
_banks() { var N = this._names();
  return {
    synth: { label: (N.presets && N.presets.synth) || 'Synthetic tutorial data', fix: { w_size_s: 0.01, gaussian_window_s: 0.04 }, W: 18000,
      sidecar: { fs: 100.0, w_size: 0.01, T_win: 180.0, W: 18000, latent_spec: { n_latent: 10, T_win: 180.0, fs: 100.0, n_neurons: 100 } }, path: '<sbitool>/tutorial/simulations/' },
    user: { label: '/data/simulations/bank_01/', fix: {}, W: 256, sidecar: { w_size: 0.02, T_win: 5.12, W: 256, latent_spec: { n_e: 9 } }, path: '/data/simulations/bank_01/' } };
}
_tourOn() { return !!(this.state || {}).tour; }
_bankK() { return this._tourOn() ? 'synth' : 'user'; }
_bank() { return this._banks()[this._bankK()]; }
// ------------------------------------------------------------------ the workflow and the reference (D-218)
// The viewer's five workflows; "Diagnose a model" has no preprocessing step and is not offered here. Only
// "Preprocess a recording" has no inference: there the compliance check is not part of the workflow.
_WF() { return [['infer', 'Infer from a recording'], ['quick', 'Preprocess and infer'], ['full', 'Full pipeline, with training'], ['prepro', 'Preprocess a recording']]; }
_wf() { var s = this.state || {}, w = s.workflow || this.props.workflow || 'full'; return this._WF().some(function (q) { return q[0] === w; }) ? w : 'full'; }
_ref() { var s = this.state || {}, r = s.reference || this.props.reference || 'bank'; return r === 'none' ? 'none' : 'bank'; }
// (i) off: no inference in the workflow; (ii) none: inference, but nothing says what the simulated windows are;
// (iii) known: the bank's sidecar is known and the checks of the code (and the proposed ones) are made.
_cstate() { return this._wf() === 'prepro' ? 'off' : this._ref() === 'none' ? 'none' : 'known'; }
// ------------------------------------------------------------------ the settings (the Settings page, pipeline order)
// ids from shared/explain_ids.json. path: where the value is (the extraction block, sbitool/schema.py EXTRACTION_KEYS /
// DETECTION_KEYS), "W" (the bundle manifest's W, sbitool/schema.py MANIFEST_KEYS) or "prop.*" (PROPOSED, not in the
// code: written under the configuration's key "proposed"). min: the first layer that shows it.
_params() {
  return [
    { id: 'raw_bandpass_hz', group: 'raw', note: 'order 2', path: 'prop.bp', ctl: 'seg', opts: [[null, 'Off'], ['300-3000', '300–3000 Hz'], ['300-5000', '300–5000 Hz']], proposed: true, rawOnly: true, min: 0 },
    { id: 'raw_reference', group: 'raw', path: 'prop.ref', ctl: 'seg', opts: [['none', 'None'], ['median', 'Median'], ['average', 'Average']], proposed: true, rawOnly: true, min: 0 },
    { id: 'detect_method', group: 'det', path: 'detection.method', ctl: 'seg', opts: [['by_channel', 'by_channel']], rawOnly: true, min: 1 },
    { id: 'detect_peak_sign', group: 'det', path: 'detection.peak_sign', ctl: 'seg', opts: [['neg', 'neg']], rawOnly: true, min: 1 },
    { id: 'detect_threshold', group: 'det', path: 'detection.detect_threshold', ctl: 'range', min_: 2, max: 15, step: 0.5, rawOnly: true, min: 0 },
    { id: 'detect_exclude_sweep_ms', group: 'det', path: 'detection.exclude_sweep_ms', ctl: 'range', min_: 0.05, max: 3, step: 0.05, rawOnly: true, min: 0 },
    { id: 'mfr_threshold_hz', group: 'elec', path: 'mfr_threshold_hz', ctl: 'range', min_: 0, max: 2, step: 0.01, min: 0 },
    { id: 'mfr_max_hz', group: 'elec', path: 'prop.mfrMax', ctl: 'rangeOff', min_: 0.5, max: 20, step: 0.5, proposed: true, min: 0 },
    { id: 'excluded_electrodes', group: 'elec', path: 'hand', ctl: 'hand', min: 0 },
    { id: 'n_subsets', group: 'trace', path: 'n_subsets', ctl: 'range', min_: 1, max: 16, step: 1, int: true, min: 0 },
    { id: 'electrodes_per_subset', group: 'trace', path: 'electrodes_per_subset', ctl: 'range', min_: 1, max: 16, step: 1, int: true, min: 0 },
    { id: 'grid_width', group: 'trace', path: 'grid_width', ctl: 'ro', min: 2 },
    { id: 'index_base', group: 'trace', path: 'index_base', ctl: 'ro', min: 2 },
    { id: 'pitch_um', group: 'trace', path: 'pitch_um', ctl: 'ro', min: 2 },
    { id: 'w_size_s', group: 'trace', path: 'w_size_s', ctl: 'range', min_: 0.001, max: 0.1, step: 0.001, min: 0 },
    { id: 'gaussian_window_s', group: 'trace', path: 'gaussian_window_s', ctl: 'range', min_: 0.001, max: 0.2, step: 0.001, min: 0 },
    { id: 'window_bins', group: 'win', path: 'W', ctl: 'range', min_: 16, max: 24000, step: 16, int: true, min: 0 }
  ];
}
_groups() { return [['raw', 'Raw signal'], ['det', 'Detection'], ['elec', 'Electrodes'], ['trace', 'Trace'], ['win', 'Window']]; }
// The statistics a map can show (each an explain id); min: the first layer that lists it. fam: the ramp of the
// palette (rates and counts seq1, bursts seq2, intervals and regularity seq3). pkg: returned by the package's
// Session.statistics (n, rate_hz, isi_cv); the others are defined (shared/bursts.md, the mean ISI) and not yet in the
// package. proposed: raw voltage only, not computed by the package, listed and never drawn.
_STATS() { return [
  { id: 'stat_spike_count', key: 'n', unit: 'spikes', fam: 'seq1', min: 0, pkg: true, dig: 0 },
  { id: 'stat_firing_rate', key: 'rate', unit: 'Hz', fam: 'seq1', min: 0, pkg: true, dig: 2 },
  { id: 'stat_cv_isi', key: 'cv', unit: '', fam: 'seq3', min: 1, pkg: true, dig: 2 },
  { id: 'stat_mean_isi', key: 'meanIsi', unit: 's', fam: 'seq3', min: 1, dig: 3 },
  { id: 'stat_burst', key: 'burstRate', unit: 'bursts per minute', fam: 'seq2', min: 1, burst: true, dig: 2 },
  { id: 'stat_burst_spike_fraction', key: 'burstFrac', unit: '', fam: 'seq2', min: 2, burst: true, dig: 2 },
  { id: 'stat_burst_count', key: 'burstCount', unit: 'bursts', fam: 'seq2', min: 2, burst: true, dig: 0 },
  { id: 'stat_noise_level', key: null, unit: 'µV', fam: 'seq1', min: 2, proposed: true },
  { id: 'stat_peak_amplitude', key: null, unit: 'µV', fam: 'seq1', min: 2, proposed: true } ]; }
// The five burst thresholds of shared/bursts.md (their defaults; set in the data-analysis layout).
_BURSTPAR() { return [['burst_max_begin_isi_s', 'a', 's'], ['burst_max_end_isi_s', 'b', 's'], ['burst_min_ibi_s', 'g', 's'], ['burst_min_duration_s', 'dmin', 's'], ['burst_min_spikes', 'm', '']]; }
// ------------------------------------------------------------------ state
_layer() { var s = this.state || {}, L = s.layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
// No simulated data and no model file given: no model is loaded, the values are being prepared.
_mode() { if (this._ref() === 'none') return 'preparing'; var s = this.state || {}, m = s.mode || this.props.model || 'loaded'; return m === 'preparing' ? 'preparing' : 'loaded'; }
_pal() { var s = this.state || {}, p = s.pal || this.props.palette || 'rose'; return this._pals()[p] ? p : 'rose'; }
_kind() { return this._recMeta().kind; }   // read from the file (G3): voltage or spike trains
_editable() { return this._layer() === 'author' && this._mode() === 'preparing'; }
_explainOn() { var s = this.state || {}; return s.explain === undefined ? !!this.props.explanations : !!s.explain; }
_paused() { return !!(this.state || {}).paused; }
_PAGES() { return [['meta', 'Metadata', 460], ['state', 'State', 460], ['settings', 'Settings', 360], ['comply', 'Compliance', 360], ['arrange', 'Arrangement', 360]]; }
// The pages of the rail, and "tours" (contract C10): the tutorials, the rail's last button, at its foot, apart from the pages.
_page() { var s = this.state || {}, p = s.page === undefined ? this.props.page : s.page; return p === 'tours' || this._PAGES().some(function (q) { return q[0] === p; }) ? p : null; }
// The shell's fixed measures [px]: the top bar and the status bar of one row, the rail, a panel's header row, the
// centre's inset, a panel's padding, the rows at the foot of the probe (its legend) and the map (scale and legend).
_GEO() { return { topH: 48, barH: 40, railW: 52, hdrH: 38, inset: 6, pad: 3, legendH: 26, scaleH: 22, regH: 28, ovH: 30, rmW: 280, rmStrip: 52 }; }
// D-232 V2.3: the right menu (state key rm): open, or collapsed to a strip of icons; each section open or collapsed to its heading
_rm() { var r = (this.state || {}).rm || {}; return { open: r.open !== false, prep: r.prep !== false, an: r.an !== false, view: r.view !== false }; }
// while a page of the rail is open the right menu stands as its strip, so that the windows keep their room (two side
// columns would leave the centre too narrow at 1100 px); closing the page gives it back as it was
_rmShown() { return this._rm().open && !this._page() && !this._zoomP(); }   // D-236 V5.3: also while a panel is expanded, so that it is as wide as the view
_rmW() { var g = this._GEO(); return this._rmShown() ? g.rmW : g.rmStrip; }
// The centre's box in a viewport of vw x vh [px] (at 1100 px and above): right of the rail and of the open page,
// between the top bar and the status bar (each with its 1-px line). The rail and the sheet are border-box.
_centreBox(vw, vh) { var g = this._GEO(), x = g.railW + this._sheetW(); return { x: x, y: g.topH + 1, w: vw - x - this._rmW(), h: vh - g.topH - 1 - g.barH - 1 }; }
// The centre's size as measured (a ResizeObserver on the centre), else as computed for 1440 x 900.
_cbox() { var g = this._GEO(), m = this._cmeas, C = m && m.w > 0 && m.h > 0 ? m : this._centreBox(1440, 900); return { w: C.w - 2 * g.inset, h: C.h - 2 * g.inset }; }
// G7: the height a panel needs at slot width w: the probe and the map keep the probe's aspect (a square drawing) with
// their foot rows; the others take their slot.
_natural(panel, w) { var g = this._GEO(), R = this._panelsReg().panels[panel]; if (!R || R.aspect !== 'probe') return null;
  var inner = w - 2 * g.pad - 2; return g.hdrH + 1 + 2 * g.pad + 2 + inner + (panel === 'probe' ? (this._legendRows(w) === 1 ? g.legendH : 0) : g.legendH * this._legendRows(w)) + (panel === 'map' ? g.scaleH * this._scaleRows(w) : 0); }   // V5.2: under the probe the counts line only when it fits one line
// the rows the one-row legend needs at a panel's width (an estimate of Lato at 11.5 px: 6.2 px a character, 22 px a mark): it wraps
// into a second row of its own, never over the drawing
// R2a (round 4): the map's foot: lower end, ramp (at least 48 px), upper end and the statistic's name on one line when
// they fit (Lato 11 px about 6.2 px a character, the mono ends 6.7 px); else the name on its own line(s) above the scale
_scaleText() { var st = this._stat(), self = this, M = this._mapCells(), nm = this._explain(st.id, this._layer()).name + (st.unit ? ' [' + st.unit + ']' : '');
  // T9: the foot in the order name, low end (bare), ramp, high end with its unit, the count of removed electrodes
  return { name: nm, lo: M && M.lo !== null ? self._fmtStat(st, M.lo).split('\u00a0')[0] : '', hi: M && M.hi !== null ? self._fmtStat(st, M.hi) : '', mid: M && M.lo !== null ? self._fmtStat(st, (M.lo + M.hi) / 2).split('\u00a0')[0] : '', removed: M ? M.cells.filter(function (q) { return q.why; }).length + '\u00a0removed' : '' }; }
_scaleRows(w) { var T = this._scaleText(), inner = w - 2 * this._GEO().pad - 2 - 16, items = [T.name.length * 6.6, (T.lo.length + T.mid.length + T.hi.length) * 7 + 2 * 20 + 4 * 6 + 8, T.removed.length * 6.4], L = 1, x = 0;   // the foot's items packed (Lato 11 px, generous): a line each when they do not fit
  // V8.1: the scale's group (low, ramp, middle, ramp, high) wraps inside itself when the panel is narrower than it
  items.forEach(function (wd) { if (x && x + 6 + wd > inner) { L++; x = 0; } if (wd > inner) { L += Math.ceil(wd / Math.max(1, inner)) - 1; x = inner; } else x += (x ? 6 : 0) + wd; }); return L; }
_legendRows(w) { var L = this._legendItems(this._statusCounts()), need = L.reduce(function (t, q) { return t + 22 + q.label.length * 6.2 + 12; }, 16); return need <= w - 8 ? 1 : need <= 2 * (w - 8) ? 2 : 3; }
_panelBoxes(vw, vh) { var g = this._GEO(), C = this._centreBox(vw, vh), W = C.w - 2 * g.inset, H = C.h - 2 * g.inset, self = this;
  return this._arrRects(W, H).map(function (r) { var x = C.x + g.inset + r.x, y = C.y + g.inset + r.y;
    return { panel: r.panel, x: x, y: y, w: r.w, h: r.h, slotH: r.slotH, natural: r.natural, body: { x: x + g.pad + 1, y: y + g.pad + 1 + g.hdrH + 1, w: r.w - 2 * g.pad - 2, h: r.h - 2 * g.pad - 2 - g.hdrH - 1 } }; }); }
_sheetW() { var p = this._page(); if (!p) return 0; if (p === 'tours') return 360; return this._PAGES().filter(function (q) { return q[0] === p; })[0][2]; }
_hand() { var s = this.state || {}, ids = this._rec().ids; return (s.hand || []).filter(function (e) { return ids.indexOf(e) >= 0; }).slice().sort(function (a, b) { return a - b; }); }
// The values: a loaded model's (trained on the bank); with no simulated data and no model, the extractor's
// defaults and the model builder's W (prep_core W_DEFAULT); edits exist only while a model is prepared.
_base() { var D = this._core().P.DEFAULTS, c = Object.assign({}, D, this._ref() === 'bank' ? this._bank().fix : {}); c.detection = Object.assign({}, D.detection); return c; }
_ed() { var s = this.state || {}; return this._mode() === 'preparing' ? (s.ed || {}) : {}; }
_cfg() { var B = this._base(), e = this._ed(), c = Object.assign({}, B, e.cfg || {}); c.detection = Object.assign({}, B.detection, (e.cfg || {}).detection || {}); return c; }
_W() { var e = this._ed(); return e.W != null ? e.W : (this._ref() === 'bank' ? this._bank().W : this._core().P.W_DEFAULT); }
// T1 (round 7): one chain in both layouts, at rest: band-pass 300-3000 Hz of order 2, the median reference per probe
// row, then the detection; a loaded model shows them, a model being prepared can change them or switch them off
_prop() { var e = this._ed(), p = e.prop || {}; return { bp: p.bp === undefined ? '300-3000' : p.bp, ref: p.ref || 'median', mfrMax: p.mfrMax === undefined ? null : p.mfrMax }; }
_bp() { var b = this._prop().bp; return b ? b.split('-').map(Number) : null; }
_get(p) { var c = this._cfg(), pr = this._prop();
  if (p.path === 'W') return this._W(); if (p.path === 'prop.bp') return pr.bp; if (p.path === 'prop.ref') return pr.ref; if (p.path === 'prop.mfrMax') return pr.mfrMax; if (p.path === 'hand') return this._hand();
  var q = p.path.split('.'); return q.length === 1 ? c[q[0]] : c[q[0]][q[1]]; }
_setParam(id, val) {                    // refused unless a model is being prepared, in the author layer
  if (!this._editable()) return false;
  var p = this._params().find(function (q) { return q.id === id; }); if (!p || p.ctl === 'ro' || p.ctl === 'hand') return false;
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
// Excluding an electrode by hand is the user's choice in every layer and mode (sbitool/session.py set_excluded:
// "the electrodes left out of the algorithm"); it enters the regions as windows.subregions(exclude=...).
_toggleHand(e) { var h = this._hand(), i = h.indexOf(e); if (i >= 0) h.splice(i, 1); else h.push(e); this.setState({ hand: h }); }
// ------------------------------------------------------------------ the arrangement (D-221, G6: state arr and slots, prop preset)
_ARRS() { if (!this._AR) this._AR = /*ARRS*/; return this._AR; }
// D-232 V2.1: the Processing layout's windows: the workbench's panels and the analysis layout's whole well (their titles
// from shared/panels.json); its presets are this layout's own (shared/panels.json has none for it: kept here)
_procPanels() { return ['probe', 'map', 'stats', 'well', 'raster', 'trace', 'checks']; }
_presets() { return {
  Traces: { arrangement: 'side-two', slots: { s1: 'probe', s2: 'raster', s3: 'trace' }, views: { raster_view: 'raw', show_windows: false } },
  Activity: { arrangement: 'side2-strip', slots: { s1: 'map', s2: 'stats', s3: 'raster', s4: 'trace' }, views: { raster_view: 'raster', show_windows: false } },
  Summaries: { arrangement: 'side3-strip', slots: { s1: 'map', s2: 'well', s3: 'stats', s4: 'raster', s5: 'trace' }, views: { raster_view: 'raster', show_windows: false } },
  Everything: { arrangement: 'top4-strip', slots: { s1: 'probe', s2: 'map', s3: 'stats', s4: 'checks', s5: 'raster', s6: 'trace' }, views: { raster_view: 'raster', show_windows: false } } }; }
_defPreset() { return 'Traces'; }
_presetK() { var s = this.state || {}, p = s.preset !== undefined ? s.preset : this.props.preset, P = this._presets();
  if (p === 'mine' && s.mine) return 'mine'; return P[p] ? p : this._defPreset(); }
_benchPanels() { return this._procPanels(); }
// The arrangement now: the user's (state arr and slots) or the preset's; slots beyond the arrangement's are dropped.
_arrNow() { var s = this.state || {}, A = this._ARRS().arrangements, P = this._presetK(), base = P === 'mine' ? s.mine : this._presets()[P];
  var arr = s.arr && A[s.arr] ? s.arr : base.arrangement, slots = s.slots || base.slots || {}, n = this._nSlots(arr), ok = this._benchPanels(), out = {};
  var self = this; Object.keys(slots).forEach(function (k) { var i = +k.slice(1); if (/^s\d+$/.test(k) && i >= 1 && i <= n && ok.indexOf(slots[k]) >= 0 && self._fits(arr, k, slots[k])) out[k] = slots[k]; });   // V1: never a wide panel in a narrow slot, by any route
  return { arr: arr, slots: out }; }
_nSlots(arr) { return this._ARRS().arrangements[arr].n_slots; }
// D-223 V1: a panel's shape (panels.json) and the wide rule: a wide panel goes only into a wide slot
_shape(p) { var R = this._panelsReg().panels[p]; return R ? R.shape || 'free' : 'free'; }
_wideSlot(arr, slot) { return this._ARRS().arrangements[arr].wide_slots.indexOf(slot) >= 0; }
_fits(arr, slot, p) { return this._shape(p) !== 'wide' || this._wideSlot(arr, slot); }
_arrIds() { return Object.keys(this._ARRS().arrangements); }
// What is drawn: the slots' panels, except the compliance panel outside state (iii); with a panel expanded, it alone.
_shownSlots() { var a = this._arrNow(), out = {}, cs = this._cstate(); Object.keys(a.slots).forEach(function (k) { if (a.slots[k] !== 'checks' || cs === 'known') out[k] = a.slots[k]; }); return out; }
_arrRects(W, H) { var Z = this._zoomP(), self = this, A = this._ARRS().arrangements;
  if (Z && !this._isStackZoom()) return this._core().B.arrLayout(A.one, { s1: Z }, W, H, function (p, w) { return self._natural(p, w); });
  return this._core().B.arrLayout(A[this._arrNow().arr], this._shownSlots(), W, H, function (p, w) { return self._natural(p, w); }).filter(function (r) { return r.panel; }); }
_vis() { var Z = this._zoomP(); if (Z) return [Z]; var z = this._shownSlots(); return Object.keys(z).map(function (k) { return z[k]; }); }
// Fill a slot (a panel sits in one slot only: placing it again moves it) or empty it; the result is "My arrangement".
_assign(slot, panel) { var a = this._arrNow(), z = Object.assign({}, a.slots); if (panel && !this._fits(a.arr, slot, panel)) return; Object.keys(z).forEach(function (k) { if (z[k] === panel) delete z[k]; }); if (panel) z[slot] = panel; else delete z[slot];
  var mine = { arrangement: a.arr, slots: z }; this.setState({ arr: a.arr, slots: z, mine: mine, preset: 'mine', slotSel: null }); }
// Lay the centre out in another arrangement, keeping the panels placed in slot order.
// V1: the wide panels take the wide slots in slot order, the others the remaining slots in slot order; a panel
// that finds no slot is "not placed"
_pickArr(id) { var a = this._arrNow(), self = this, placed = Object.keys(a.slots).sort(function (p, q) { return +p.slice(1) - +q.slice(1); }).map(function (k) { return a.slots[k]; });
  var K = this._core().B.placeKeep(this._ARRS().arrangements[id], placed, function (p) { return self._shape(p) === 'wide'; }, this._ARRS().wide_min), z = K.slots;
  var mine = { arrangement: id, slots: z }; this.setState({ arr: id, slots: z, mine: mine, preset: 'mine', slotSel: null }); }
_pickPreset(name) { var P = this._presets()[name], v = P && P.views ? P.views : {}, o = { preset: name, arr: null, slots: null, slotSel: null, ph: null, regOpen: null };
  if (P) { o.rView = v.raster_view === 'raw' ? 'raw' : 'raster'; o.showWin = !!v.show_windows; } this.setState(o); }   // V8: a preset's views set the raster panel's view
// ------------------------------------------------------------------ the recording (illustrative folder)
// The recordings found at the path (G3): the user's two (bench_meta.py writes them: culture_01 with voltage, 30 s;
// culture_03 of spike trains, 24 s, another seed), or, while a tour runs, the tutorial's two. Seeds from prep_core folder.
_RECDEF() { return { user: [['culture_01', 'illustrative', 0, 'raw'], ['culture_03', 'illustrative', 2, 'trains']], tour: [['tutorial_voltage', 'synth', 0, 'raw'], ['tutorial_trains', 'synth', 1, 'trains']] }; }
_recPath() { return this._tourOn() ? '<sbitool>/tutorial/' : '/home/claude/work/proto/bench/data/'; }
_recs() { var k = this._tourOn() ? 'tour' : 'user', P = this._core().P; if (!this._RL || this._RLk !== k) { this._RLk = k;
    this._RL = this._RECDEF()[k].map(function (q) { var f = P.folder(q[1])[q[2]]; return { name: q[0], T: f.T, seed: f.seed, kind: q[3] }; }); } return this._RL; }
_recI() { var s = this.state || {}, R = this._recs(); return Math.max(0, Math.min(R.length - 1, (this._tourOn() ? s.trec : s.rec) | 0)); }
_recKey() { return this._tourOn() ? 'trec' : 'rec'; }
_recMeta() { return this._recs()[this._recI()]; }
_rec() { var m = this._recMeta(), D = this._core().P.DEFAULTS, key = m.seed + ':' + m.T;
  if (this._RO && this._ROk === key) return this._RO;
  this._ROk = key; this._RO = this._core().P.recording(D.fs_raw_hz, D.grid_width, D.index_base, m.T, m.seed); return this._RO; }
_mfr() { var r = this._rec(); if (this._MF && this._MFk === r) return this._MF; this._MFk = r; this._MF = this._core().P.rates(r); return this._MF; }
// The partition is the extractor's on the WHOLE recording's rates (sbitool/windows.py subregions); with the upper
// threshold, its electrodes are left out first (benchCore partitionWith). For a raw recording the rates are those of
// the illustrative recording's own spikes (the spikes planted in its voltage), standing in for a detection over the
// whole recording, which "Apply to the whole recording" would run; the detection's settings act on the preview span.
_part() { var c = this._cfg(), pr = this._prop(), r = this._rec(), h = this._hand(), key = JSON.stringify([r.seed, r.T_rec, c.n_subsets, c.electrodes_per_subset, c.mfr_threshold_hz, pr.mfrMax, h]);
  if (this._PT && this._PTk === key) return this._PT; this._PTk = key; this._PT = this._core().B.partitionWith(r, this._mfr(), c, pr.mfrMax, h); return this._PT; }
// The preview span's limits, from what the page computes live (measured in node, bench_check.js prints them): the
// raster, the counts and the smoothing of spike trains cost ~3 ms per region per 100 s, so spike-train sources go to
// 300 s; the detection on raw voltage costs 0.5 to 1.2 ms per electrode-second over two runs (plus 26 to 44 ms per electrode once,
// for its noise level), so raw sources go to 30 s, detected on the electrodes shown only. Before: 2 to 60 s, 5 s.
_lims() { return this._kind() === 'raw' ? { min: 1, max: 30, def: 10, opts: [2, 5, 10, 20, 30] } : { min: 2, max: 300, def: 60, opts: [10, 30, 60, 120, 300] }; }
_span() { var s = this.state || {}, T = this._rec().T_rec, Lm = this._lims(), len = Math.max(Math.min(Lm.min, T), Math.min(Lm.max, s.len || Lm.def, T)), t0 = s.t0 === undefined ? Math.min(10, T - len) : s.t0;
  t0 = Math.max(0, Math.min(T - len, t0)); return { t0: Math.round(t0 * 1000) / 1000, len: len, T: T }; }
_subI() { var s = this.state || {}, n = this._part().subs.length; return n ? Math.max(0, Math.min(n - 1, s.sub | 0)) : 0; }
_members() { var p = this._part(); return p.subs.length ? p.subs[this._subI()].members : []; }
_epage() { var s = this.state || {}, n = Math.ceil(this._members().length / 3); return Math.max(0, Math.min(Math.max(0, n - 1), s.epage | 0)); }
// ------------------------------------------------------------------ the steps that are run (D-232 V2.2, V2.3)
// Nothing is drawn of a step before it is run. The preprocessing (band-pass, reference, detection) is run by "Run" in the
// right menu's Preprocessing section; its result is the stages of the traces and the detected spikes, on the preview
// span. The analyses (firing rates, bursts, statistics, histograms) are run by their icons in the Analysis section; each
// needs the detection. A run holds for the values it was run with: when one of them changes, the step is to be run again.
// State key runs: { <recording>: { pre: <the chain's key>, an: { rates|bursts|stats|hist: <the analysis's key> } } }.
_preKey() { var r = this._recMeta(); if (this._kind() !== 'raw') return 'trains:' + r.name; return JSON.stringify([r.name, r.seed, this._bp(), this._prop().ref, this._cfg().detection]); }
_runs() { var R = (this.state || {}).runs || {}; return R[this._recMeta().name] || {}; }
_preDone() { return this._kind() !== 'raw' || this._runs().pre === this._preKey(); }
_preStale() { var r = this._runs(); return this._kind() === 'raw' && !!r.pre && r.pre !== this._preKey(); }
_anKey() { return JSON.stringify([this._preKey(), this._burstPar()]); }
_anDone(k) { var a = this._runs().an || {}; return this._preDone() && a[k] === this._anKey(); }
_anStale(k) { var a = this._runs().an || {}; return !!a[k] && !this._anDone(k); }
_setRun(fn) { var nm = this._recMeta().name; this.setState(function (st) { var R = JSON.parse(JSON.stringify((st && st.runs) || {})), r = R[nm] = R[nm] || {}; r.an = r.an || {}; fn(r); return { runs: R }; }); }
_runPre() { var k = this._preKey(); this._setRun(function (r) { r.pre = k; }); }
_runAn(k) { if (!this._preDone()) return false; var key = this._anKey(); this._setRun(function (r) { r.an[k] = key; }); return true; }
// the burst thresholds (shared/bursts.md; the analysis layout let them be set: its Analysis page), state key bpar
_burstPar() { var B = this._core().B.BURST_DEFAULT, o = (this.state || {}).bpar || {}; return { a: o.a !== undefined ? o.a : B.a, b: o.b !== undefined ? o.b : B.b, g: o.g !== undefined ? o.g : B.g, dmin: o.dmin !== undefined ? o.dmin : B.dmin, m: o.m !== undefined ? o.m : B.m }; }
// the statistic families an analysis gives: the spike statistics (count, rate, CV, mean ISI) with any of firing rates,
// statistics, histograms; the burst statistics with bursts
_famOn(st) { return st.burst ? this._anDone('bursts') : (this._anDone('rates') || this._anDone('stats') || this._anDone('hist')); }
_statsNeeded() { var V = this._vis(), self = this; return ['rates', 'bursts', 'stats', 'hist'].some(function (k) { return self._anDone(k); }) && (V.some(function (p) { return p === 'map' || p === 'stats' || p === 'well'; }) || (this._anDone('bursts') && V.indexOf('raster') >= 0)); }
// D-232 V2.4: the stages of the traces that exist for the recording, in the order the chain applies them: raw always;
// once the preprocessing is run, band-passed (when a band is set) and referenced (when a reference is set)
_stages() { var out = ['raw']; if (this._kind() !== 'raw' || !this._preDone()) return out; if (this._bp()) out.push('filtered'); if (this._prop().ref !== 'none') out.push('referenced'); return out; }
_stage() { var s = (this.state || {}).stage, L = this._stages(); return L.indexOf(s) >= 0 ? s : 'raw'; }
_detStage() { var L = this._stages(); return L[L.length - 1]; }   // the stage the detection ran on: the chain's last
_STAGEN() { return { raw: 'Raw', filtered: 'Filtered', referenced: 'Referenced' }; }
// D-232 V2.2: the overlays and their switches (state key ov): spikes and bursts exist once their step has run; the windows
// of the extraction exist always (the workbench's "Show windows", off at first)
_ovOn(k) { var o = (this.state || {}).ov || {}; if (k === 'windows') return this._showWin(); return o[k] !== false; }
_ovExists(k) { if (k === 'spikes') return this._preDone(); if (k === 'bursts') return this._anDone('bursts') && !!this._statsLanded(); return k === 'windows'; }
_statsLanded() { var R = (this._R || {}).stats; return R && R.key === this._want().stats ? R : null; }
// ------------------------------------------------------------------ keys of the views, the saved results
// The whole set of values a result depends on, per view. A view whose key is already saved is read back; a saved
// whole-recording result (Apply) serves every view whose values match it (the manifest of the proposed layout).
_params0() { var c = this._cfg(), pr = this._prop(), k = this._kind();
  return { bank: this._bankK(), kind: k, rec: this._recMeta().name, part: [c.n_subsets, c.electrodes_per_subset, c.mfr_threshold_hz, pr.mfrMax, this._hand()],
    raw: k === 'raw' ? [this._bp(), pr.ref, c.detection] : null, bin: c.w_size_s, smooth: c.gaussian_window_s, W: this._W(), bpar: this._burstPar() }; }
_subset(view, p) {
  if (view === 'overview') return [p.bank, p.kind, p.rec];
  if (view === 'raw') return [p.bank, p.kind, p.rec, p.part, p.raw];
  if (view === 'renv') return [p.bank, p.kind, p.rec];
  if (view === 'raster') return [p.bank, p.kind, p.rec, p.part, p.raw];
  if (view === 'counts') return [p.bank, p.kind, p.rec, p.part, p.raw, p.bin];
  if (view === 'ifr') return [p.bank, p.kind, p.rec, p.part, p.raw, p.bin, p.smooth, p.W];
  if (view === 'stats') return [p.bank, p.kind, p.rec, p.raw, p.bpar];
  if (view === 'windows') return [p.bank, p.kind, p.rec, p.part, p.bin, p.smooth, p.W];
  return [p.bank, p.kind, p.rec, p.part, p.raw, p.bin, p.smooth, p.W];   // the whole recording
}
// The computations the panels shown need, in order: the raster of the region needs its detection (raw), the
// trace needs the raster; the map and the whole well need the statistics of every electrode on the span; the
// windows panel the region's trace over the whole recording. Nothing is computed for a panel not shown.
// D-232: nothing of a step that is not run: before the preprocessing only the raw stage of the selection's traces
// ('renv'); after it the detection ('raw'), the raster, the region's trace; the statistics once an analysis is run.
_views() { var V = this._vis(), raw = this._kind() === 'raw', has = function (p) { return V.indexOf(p) >= 0; }, out = [], pre = this._preDone();
  if (raw && !pre && has('raster') && this._rView() === 'raw') out.push('renv');
  if (raw && pre && (has('raster') || has('trace') || has('raw'))) out.push('raw');
  if (pre && (has('raster') || has('trace'))) out.push('raster');
  if (pre && has('trace')) out.push('counts', 'ifr');
  if (pre && this._statsNeeded()) out.push('stats');
  return out; }
// D-223: the raster panel's view (Raster | Raw traces; a preset's views, else the user's), "Show threshold" (on by
// default) and "Show windows" (V4)
_presetViews() { var P = this._presets()[this._presetK()]; return P && P.views ? P.views : {}; }
_rView() { var s = this.state || {}; if (this._kind() !== 'raw') return 'raster'; var v = s.rView || this._presetViews().raster_view; return v === 'raw' ? 'raw' : 'raster'; }
_showThr() { return (this.state || {}).showThr !== false; }
_showWin() { var s = this.state || {}; return s.showWin !== undefined && s.showWin !== null ? !!s.showWin : !!this._presetViews().show_windows; }
// V4: window i = 0 .. floor(K / W) - 1, K = int(T_rec / dt): from i W dt to (i + 1) W dt (prep_core windowsOf, the
// bank's windows_of); null while the option is off
_winBands() { if (!this._showWin()) return null; var rec = this._rec(), c = this._cfg(), P = this._core().P, W = this._W(), K = P.nBins(rec.T_rec, c.w_size_s), st = P.windowsOf(K, W);
  return { dt: c.w_size_s, W: W, K: K, starts: st, bands: st.map(function (a, i) { return { i: i, t0: a * c.w_size_s, t1: (a + W) * c.w_size_s }; }) }; }
_want() {
  var p = this._params0(), sp = this._span(), sub = this._subI(), out = { p: p };
  out.overview = JSON.stringify(['overview'].concat(this._subset('overview', p)));
  var sh = this._shown();
  ['raw', 'raster', 'counts', 'ifr'].forEach(function (v) { out[v] = JSON.stringify([v, sp.t0, sp.len, sub, v === 'counts' || v === 'ifr' ? [] : sh].concat(this._subset(v, p))); }, this);
  out.renv = JSON.stringify(['renv', sp.t0, sp.len, sh].concat(this._subset('renv', p)));
  out.stats = JSON.stringify(['stats', sp.t0, sp.len].concat(this._subset('stats', p)));
  out.windows = JSON.stringify(['windows', sub].concat(this._subset('windows', p)));
  out.whole = JSON.stringify(['whole'].concat(this._subset('whole', p)));
  return out;
}
_store() {                               // the saved results (proposed: sbitool_cache/<recording>/..., each with its manifest)
  if (this._S) return this._S;
  var self = this, S = { map: {}, whole: {} }, B = this._banks(), D = this._core().P.DEFAULTS;
  // The second recording of each list was processed before, with the model's values of its bank.
  [['user', 'culture_03', 'trains'], ['synth', 'tutorial_trains', 'trains']].forEach(function (q) { var c = Object.assign({}, D, B[q[0]].fix);
    var p = { bank: q[0], kind: q[2], rec: q[1], part: [c.n_subsets, c.electrodes_per_subset, c.mfr_threshold_hz, null, []], raw: null, bin: c.w_size_s, smooth: c.gaussian_window_s, W: B[q[0]].W };
    S.whole[JSON.stringify(['whole'].concat(self._subset('whole', p)))] = { p: p, date: '2026-11-27 16:42', summary: null }; });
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
// ------------------------------------------------------------------ raw voltage: per electrode, in blocks
// Each electrode's detection on the span is computed once per set of values and kept (the saved results): the
// region's view, the expanded stack and the overlays read the same per-electrode results. The electrodes processed
// together are benchCore blockOf's (the electrode alone, or its probe row with a reference).
_rawKey() { var r = this._rec(), sp = this._span(), c = this._cfg(); return JSON.stringify([r.seed, r.T_rec, sp.t0, sp.len, this._bp(), this._prop().ref, c.detection]); }
_ekey(e) { return this._rawKey() + '|' + e; }
_eGet(e) { return (this._E || {})[this._ekey(e)] || null; }
_elecSteps(ids, label, read) {           // the steps that compute the missing electrodes of ids, block by block
  var self = this, B = this._core().B, rec = this._rec(), sp = this._span(), ref = this._prop().ref, bp = this._bp(), det = this._cfg().detection, rk = this._rawKey(), fs = rec.fs;
  var a = Math.max(0, Math.floor((sp.t0 - this._M()) * fs)), b = Math.min(rec.n_samples, Math.ceil((sp.t0 + sp.len + this._M()) * fs));
  var s0 = Math.floor(sp.t0 * fs), s1 = Math.min(rec.n_samples, Math.ceil((sp.t0 + sp.len) * fs)), bk = Math.max(1, Math.floor(fs / 1000)), nb = Math.ceil((s1 - s0) / bk);
  this._E = this._E || {}; this._NZ = this._NZ || {};
  var todo = [], seen = {}, steps = [], miss = ids.filter(function (e) { return !self._E[rk + '|' + e]; });
  miss.forEach(function (e) { if (seen[e]) return; var G = B.blockOf(rec, e, ref); G.forEach(function (q) { seen[q] = true; }); todo.push(G); });
  var total = todo.reduce(function (t, G) { return t + G.length; }, 0), done = 0;
  todo.forEach(function (G) { var nk = JSON.stringify([rec.seed, bp, ref, G]), plan = null, mk = function () { if (!plan) plan = B.blockPlan(rec, G, a, b, det, bp, ref, self._NZ[nk] || null); return plan; };
    G.forEach(function (e, i) { done++; var lab = label + ', electrode ' + done + ' of ' + total;
      steps.push({ ms: read ? 1 : B.delayMs(rk + e, 25, 0.9, sp.len), label: lab, fn: function () { mk().steps[i](); } }); });
    steps.push({ ms: read ? 1 : B.delayMs(rk + nk, 20, 0.2, sp.len * G.length), label: label + ', detection', fn: function () { var res = mk().finish(); self._NZ[nk] = res.noise;
      G.forEach(function (e, c) { var tr = res.trains[c], envs = {}, pv = {};
        // D-232 V2.4: every stage of the chain as its envelope, and each spike's voltage on every stage at its sample
        ['raw', 'filtered', 'referenced'].forEach(function (k) { var X = res.stages[k]; if (!X) return; envs[k] = B.envelope(X[c], res.proc.a, s0, s1, bk); pv[k] = tr.map(function (q) { return X[c][q - res.proc.a]; }); });
        var last = res.stages.referenced ? 'referenced' : res.stages.filtered ? 'filtered' : 'raw';
        self._E[rk + '|' + e] = { e: e, noise: res.noise[c], thr: res.noise[c] * det.detect_threshold, trains: tr, peakV: res.peakV[c], env: envs[last], envs: envs, pv: pv, last: last,
          nIn: tr.filter(function (q) { return q >= s0 && q < s1; }).length, date: self._now(), how: read ? 'read' : 'computed' }; }); plan = null; } }); });
  return steps;
}
_composeRaw() { var self = this, mem = this._shown(), sp = this._span(), rec = this._rec(), E = mem.map(function (e) { return self._eGet(e); });
  if (E.some(function (x) { return !x; })) return null;
  return { members: mem.slice(), noise: E.map(function (x) { return x.noise; }), thr: E.map(function (x) { return x.thr; }), trains: E.map(function (x) { return x.trains; }),
    env: E.map(function (x) { return x.env; }), envs: E.map(function (x) { return x.envs; }), pv: E.map(function (x) { return x.pv; }), peakV: E.map(function (x) { return x.peakV; }), fs: rec.fs, t0: sp.t0, len: sp.len, peaksIn: E.map(function (x) { return x.nIn; }) }; }
// The raw stage before the preprocessing is run (V2.4: the traces are there from the start): the unfiltered voltage's
// envelope of each electrode of the selection, kept per electrode and span
_renvKey(e) { var r = this._rec(), sp = this._span(); return JSON.stringify([r.seed, r.T_rec, sp.t0, sp.len, e]); }
_renvGet(e) { return (this._RV || {})[this._renvKey(e)] || null; }
_renvSteps(ids) { var self = this, rec = this._rec(), sp = this._span(), fs = rec.fs, B = this._core().B, s0 = Math.floor(sp.t0 * fs), s1 = Math.min(rec.n_samples, Math.ceil((sp.t0 + sp.len) * fs)), bk = Math.max(1, Math.floor(fs / 1000));
  this._RV = this._RV || {};
  return ids.filter(function (e) { return !self._renvGet(e); }).map(function (e) { return { ms: B.delayMs(self._renvKey(e), 8, 0.4, sp.len), label: '', fn: function () { self._RV[self._renvKey(e)] = B.rawEnvelope(rec, e, s0, s1, bk); } }; }); }
_composeRenv() { var self = this, mem = this._shown(), rec = this._rec(), sp = this._span(), E = mem.map(function (e) { return self._renvGet(e); }); if (E.some(function (x) { return !x; })) return null;
  return { members: mem.slice(), env: E, envs: E.map(function (x) { return { raw: x }; }), fs: rec.fs, t0: sp.t0, len: sp.len }; }
// the region's trains (the smoothed trace is the extraction's: of the region shown, not of the selection)
_regionTrains() { var self = this, rec = this._rec(), sp = this._span(), fs = rec.fs, a = (sp.t0 - this._M()) * fs, b = (sp.t0 + sp.len + this._M()) * fs;
  return this._members().map(function (e) { return self._kind() === 'raw' ? ((self._eGet(e) || {}).trains || []) : rec.spikes[e].filter(function (q) { return q >= a && q < b; }); }); }
_detIds() { var u = {}, out = []; this._shown().concat(this._members()).forEach(function (e) { if (!u[e]) { u[e] = 1; out.push(e); } }); return out; }
_runSync(steps) { steps.forEach(function (st) { st.fn(); }); }
_computeRaster() {
  var rec = this._rec(), mem = this._shown(), sp = this._span(), fs = rec.fs, a = (sp.t0 - this._M()) * fs, b = (sp.t0 + sp.len + this._M()) * fs, R = (this._R || {}).raw;
  var trains = this._kind() === 'raw' ? (R ? R.data.trains : mem.map(function () { return []; })) : mem.map(function (e) { return rec.spikes[e].filter(function (q) { return q >= a && q < b; }); });
  var n = 0; trains.forEach(function (tr) { tr.forEach(function (q) { if (q / fs >= sp.t0 && q / fs < sp.t0 + sp.len) n++; }); });
  return { members: mem.slice(), trains: trains, fs: fs, t0: sp.t0, len: sp.len, nSpan: n };
}
_bins() { var rec = this._rec(), c = this._cfg(), sp = this._span(), P = this._core().P, K = P.nBins(rec.T_rec, c.w_size_s);
  var k0 = Math.max(0, Math.min(K, Math.floor(sp.t0 / c.w_size_s))), k1 = Math.max(k0, Math.min(K, Math.ceil((sp.t0 + sp.len) / c.w_size_s))); return { K: K, k0: k0, k1: k1 }; }
_computeCounts() {
  var rec = this._rec(), c = this._cfg(), sp = this._span(), bn = this._bins(), trains = this._regionTrains();
  var C = this._core().B.countsRange(trains, rec.fs, c.w_size_s, bn.K, bn.k0, bn.k1), tot = 0; for (var k = 0; k < C.length; k++) tot += C[k];
  return { C: C, K: bn.K, k0: bn.k0, kt0: bn.k0 * c.w_size_s, dt: c.w_size_s, t0: sp.t0, len: sp.len, total: tot };
}
_computeIfr() {
  var rec = this._rec(), c = this._cfg(), sp = this._span(), bn = this._bins(), trains = this._regionTrains(), P = this._core().P, W = this._W();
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
// The statistics of every electrode on the preview span [t0, t0 + len) (benchCore statsOf: Session.statistics' n,
// rate, CV; the mean ISI; the bursts of shared/bursts.md at the five default thresholds). Spike trains as given, or
// the spikes detected on the span (raw), electrode by electrode.
_computeStats() {
  var self = this, rec = this._rec(), sp = this._span(), B = this._core().B, out = {};
  rec.ids.forEach(function (e) { var tr = self._kind() === 'raw' ? ((self._eGet(e) || {}).trains || []) : rec.spikes[e];
    var st = B.statsOf(tr, rec.fs, sp.t0, sp.t0 + sp.len, self._burstPar()); st.biv = st.bursts.map(function (c2) { return [st.times[c2[0]], st.times[c2[1]]]; }); delete st.times; out[e] = st; });   // D-232 V2.2: each burst as [t_start, t_end], its first and last spike's times
  return { per: out, t0: sp.t0, len: sp.len };
}
// The windows of the region shown over the whole recording: prep_core pooled (compute_ifr_trace, subregion_ifr) and
// windowsOf (bank_real.py windows_of). For a raw recording, on the planted spikes (the regions' stand-in).
_computeWindows() {
  var rec = this._rec(), c = this._cfg(), part = this._part(), P = this._core().P, W = this._W(), sub = part.subs[this._subI()];
  if (!sub) return null; var tr = P.pooled(rec, sub, c), starts = P.windowsOf(tr.K, W);
  return { x: tr.x, K: tr.K, dt: c.w_size_s, W: W, starts: starts, T: rec.T_rec, tail: tr.K - (starts.length ? starts[starts.length - 1] + W : 0) };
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
  if (force && view === 'raw') { this._E = this._E || {}; this._detIds().forEach(function (e) { delete self._E[self._ekey(e)]; }); }
  if (view === 'renv') { if (force) { this._RV = this._RV || {}; this._shown().forEach(function (e) { delete self._RV[self._renvKey(e)]; }); }
    return this._renvSteps(this._shown()).map(function (st) { return Object.assign({ view: 'renv' }, st); }).concat([{ view: 'renv', ms: 0, label: '', fn: function () { self._land('renv', key, self._composeRenv(), 'computed', self._now()); } }]); }
  var saved = !force && S.map[key], whole = !force && this._wholeFor(view, p);
  var fn = { raster: function () { return self._computeRaster(); }, counts: function () { return self._computeCounts(); }, ifr: function () { return self._computeIfr(); },
    stats: function () { return self._computeStats(); }, windows: function () { return self._computeWindows(); } };
  var elecOf = { raw: function () { return self._detIds(); }, stats: function () { return self._rec().ids; } };
  if (saved) return [{ view: view, ms: 0, label: '', fn: function () { self._land(view, key, saved.data, 'read', saved.date); } }];
  var rawK = this._kind() === 'raw', viaE = view === 'raw' || (view === 'stats' && rawK);
  if (whole) return [{ view: view, ms: 0, label: '', fn: function () { if (viaE) self._runSync(self._elecSteps(elecOf[view](), '', true)); self._land(view, key, view === 'raw' ? self._composeRaw() : fn[view](), 'read', whole.date); } }];
  if (viaE) return this._elecSteps(elecOf[view](), (this._bp() ? 'band-pass and detection' : 'detection') + (view === 'stats' ? ' for the map' : '')).map(function (st) { return Object.assign({ view: view }, st); })
    .concat([{ view: view, ms: 0, label: '', fn: function () { self._land(view, key, view === 'raw' ? self._composeRaw() : fn[view](), 'computed', self._now()); } }]);
  var lab = { raster: 'the spikes of the region', counts: 'the counts per bin', ifr: 'the smoothed trace', stats: 'the statistics of every electrode', windows: 'the windows over the whole recording' }[view];
  return [{ view: view, ms: B.delayMs(key, 90, view === 'windows' ? 0.4 : 3, view === 'windows' ? this._rec().T_rec : sp.len), label: lab, fn: function () { self._land(view, key, fn[view](), 'computed', self._now()); } }];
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
    // while a view is expanded only it is computed (the others are not drawn)
    if (this._zoom()) { if (this._pend) { this._cancel('preview'); this._pend = null; } if (this._part().subs.length || this._zoom() === 'raw') this._zSync(w); return; }
    // the views a refused partition cannot make: those of a region; the statistics of the map need none
    this._cancel('stack'); this._pendSt = null; this._cancel('ztrace'); this._pendZt = null;
    // the views of the preview span, in order; a part already made with the current values is kept
    var views = this._views().filter(function (v) { return self._part().subs.length || (v !== 'counts' && v !== 'ifr'); }), first = -1;
    if (!views.length) { this._cancel('preview'); this._pend = null; return; }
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

// ------------------------------------------------------------------ an expanded view (state key zoom)
// One panel takes the whole centre (D-210, kept in the D-218 shell): the raw voltage and the raster become the stack
// of every chosen electrode, the trace the large trace with regions overlaid; any other panel is drawn alone.
// The electrode choice, the row height and the zoom in time are view choices: they change nothing that enters the
// regions or the windows.
_zoomP() { var z = (this.state || {}).zoom; if (!z || (this._benchPanels().indexOf(z) < 0 && z !== 'raw')) return null;   // 'raw': the raster panel expanded in its Raw traces view (D-223 V2)
  if (z === 'raw' && this._kind() !== 'raw') return null; if (z === 'checks' && this._cstate() !== 'known') return null; return z; }
_isStackZoom() { var z = this._zoomP(); return z === 'raw' || z === 'raster' || z === 'trace'; }
_traceShow() { return (this.state || {}).traceShow === 'counts' ? 'counts' : 'ifr'; }
_zoom() { var z = this._zoomP(); if (z === 'raw' || z === 'raster') return z; if (z === 'trace') return this._traceShow(); return null; }   // the expanded engine view
_ZH() { var C = this._cbox(); return Math.max(200, Math.min(640, Math.floor(C.h - 230))); }   // D-236: the navigator (about 110 px) under it   // the stack's height [px]: the centre's height less the view's toolbars, 240 .. 640
_rowH() { var h = (this.state || {}).rowH; return Math.max(16, Math.min(80, h || 32)); }
_CAP() { return Math.ceil(this._ZH() / 16) + 1; }   // the most rows drawn at once: 41 (640 px at the smallest row, 16 px)
_allIds() { return this._rec().ids.slice(); }        // the probe's order: row by row (the linear index)
// D-232 V2.5: ONE selection for the page (state key pick): the electrodes the raster and trace panels show, set by the
// picker of either panel and by the probe window alike. At first, the first subregion's electrodes.
_pickS() { var p = (this.state || {}).pick; if (p && (p.mode === 'some' || p.mode === 'all')) return p; var pt = this._part(); return pt.subs.length ? { mode: 'some', ids: pt.subs[0].members.slice() } : { mode: 'all', ids: [] }; }
_shown() { return this._chosen(); }
// a rectangle of the probe [r0..r1] x [c0..c1] (rows and columns of the drawn patch); Shift adds it, Alt removes it, else it
// replaces the selection (V2.5)
_pickBox(e1, e2, how) { var C = this._rec().coords; if (!C[e1] || !C[e2]) return; var r0 = Math.min(C[e1][0], C[e2][0]), r1 = Math.max(C[e1][0], C[e2][0]), c0 = Math.min(C[e1][1], C[e2][1]), c1 = Math.max(C[e1][1], C[e2][1]);
  var inR = this._allIds().filter(function (e) { return C[e][0] >= r0 && C[e][0] <= r1 && C[e][1] >= c0 && C[e][1] <= c1; }), cur = this._chosen();
  if (how === 'add') this._setPick('some', cur.concat(inR)); else if (how === 'remove') this._setPick('some', cur.filter(function (e) { return inR.indexOf(e) < 0; })); else this._setPick('some', inR); }
_pickSub(k) { var p = this._part(); if (p.subs[k]) this._setPick('some', p.subs[k].members); }
_chosen() { var p = this._pickS(), all = this._allIds(); if (p.mode === 'all') return all; var set = {}; p.ids.forEach(function (e) { set[e] = true; }); return all.filter(function (e) { return set[e]; }); }
_setPick(mode, ids) { var u = {}; (ids || []).forEach(function (e) { u[e] = true; }); this.setState({ pick: { mode: mode, ids: this._allIds().filter(function (e) { return u[e]; }) } }); }
_pickToggle(e) { var cur = this._chosen(), i = cur.indexOf(e); if (i >= 0) cur.splice(i, 1); else cur.push(e); this._setPick('some', cur); }
_pickRect(e1, e2) { var C = this._rec().coords; if (!C[e1] || !C[e2]) return; var r0 = Math.min(C[e1][0], C[e2][0]), r1 = Math.max(C[e1][0], C[e2][0]), c0 = Math.min(C[e1][1], C[e2][1]), c1 = Math.max(C[e1][1], C[e2][1]);
  var inR = this._allIds().filter(function (e) { return C[e][0] >= r0 && C[e][0] <= r1 && C[e][1] >= c0 && C[e][1] <= c1; }); this._setPick('some', this._chosen().concat(inR)); }
_pickAll() { this.setState({ pick: { mode: 'all', ids: [] } }); }
_pickNone() { this._setPick('some', []); }
_pickInvert() { var cur = this._chosen(); this._setPick('some', this._allIds().filter(function (e) { return cur.indexOf(e) < 0; })); }
_pickRegion() { this._setPick('some', this._members()); }
// ------------------------------------------------------------------ the shared time window (state key tw)
// Every time view, stacked or expanded, draws the same window [a, a + l) inside the preview span. Limits: l from
// 5 ms (raw voltage; 20 ms for spike trains) to the whole span; the window never leaves the span.
_twMin() { return this._kind() === 'raw' ? 0.005 : 0.02; }
_tw() { var s = this.state || {}, sp = this._span(), w = s.tw || {}, l = Math.max(Math.min(this._twMin(), sp.len), Math.min(sp.len, w.l || sp.len)), a = w.a === undefined ? sp.t0 : w.a;
  a = Math.max(sp.t0, Math.min(sp.t0 + sp.len - l, a)); return { a: a, l: l, min: this._twMin(), fit: Math.abs(l - sp.len) < 1e-12 }; }
_twClamp(a, l) { var sp = this._span(); l = Math.max(Math.min(this._twMin(), sp.len), Math.min(sp.len, l)); a = Math.max(sp.t0, Math.min(sp.t0 + sp.len - l, a)); return { a: a, l: l }; }
_twZoom(f, tp) { var w = this._tw(); if (tp === undefined) tp = w.a + w.l / 2; var n = this._twClamp(0, w.l * f), a = tp - (tp - w.a) * n.l / w.l; this.setState({ tw: this._twClamp(a, n.l) }); }
_twPan(dt) { var w = this._tw(); this.setState({ tw: this._twClamp(w.a + dt, w.l) }); }
_twFit() { this.setState({ tw: null }); }
_ztime() { var w = this._tw(); return { ta: w.a, tl: w.l }; }
// The handlers of a time view's canvas: drag pans, a click without a drag expands (normal views), a double click
// fits, keys + - 0 and the arrows; the wheel through a native, non-passive listener (_wheel) so that the page is not
// scrolled while the pointer is over a view, and only then.
_padOf(view) { return view === 'zstack' ? [92, 12] : [64, 12]; }
_tAt(view, ev) { var el = ev && ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, width: 800 }, pd = this._padOf(view), w = this._tw();
  var x = (ev.clientX || 0) - r.left, f = (x - pd[0]) / Math.max(1, r.width - pd[0] - pd[1]); return w.a + Math.max(0, Math.min(1, f)) * w.l; }
_wheelOf(view) { var self = this; this._WH = this._WH || {};
  if (!this._WH[view]) this._WH[view] = function (ev) { if (ev.preventDefault) ev.preventDefault(); self._wheelN = (self._wheelN || 0) + 1;
    if (view === 'zprobe') { var z = (self.state || {}).pz || 1; self.setState({ pz: Math.max(1, Math.min(3, z * Math.pow(1.25, -(ev.deltaY || 0) / (ev.deltaMode === 1 ? 3 : ev.deltaMode === 2 ? 1 : 100)))) }); return; }
    var u = ev.deltaMode === 1 ? 3 : ev.deltaMode === 2 ? 1 : 100, dx = (ev.deltaX || 0) / u, dy = (ev.deltaY || 0) / u, w = self._tw();
    if (ev.shiftKey || Math.abs(dx) > Math.abs(dy)) { self._twPan(0.1 * w.l * (Math.abs(dx) > Math.abs(dy) ? dx : dy)); return; }
    self._twZoom(Math.pow(1.25, dy), self._tAt(view, ev)); };
  return this._WH[view]; }
_tH(view) { var self = this; this._TH = this._TH || {};
  if (this._TH[view]) return this._TH[view];
  var H = { down: function (ev) { self._drag = { view: view, x: ev.clientX || 0, a: self._tw().a, moved: false }; },
    move: function (ev) { var d = self._drag; if (d && d.view === view) { var dx = (ev.clientX || 0) - d.x; if (Math.abs(dx) > 3) d.moved = true;
        if (d.moved) { var el = ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { width: 800 }, pd = self._padOf(view), w = self._tw();
          self.setState({ tw: self._twClamp(d.a - dx / Math.max(1, r.width - pd[0] - pd[1]) * w.l, w.l) }); } return; }
      if (view === 'zstack' && self._hoverMove) self._hoverMove(ev); },
    up: function () { var d = self._drag; self._drag = null; if (!d || d.moved || view.charAt(0) === 'z') return; var T = self._timer();
      if (self._clickT) T.clear(self._clickT); self._clickT = T.set(function () { self._clickT = null; self.setState({ zoom: view === 'raster' && self._rView() === 'raw' ? 'raw' : view }); }, 250); },
    dbl: function () { if (self._clickT) { self._timer().clear(self._clickT); self._clickT = null; } self._twFit(); },
    key: function (ev) { var k = ev && ev.key, w = self._tw(), hit = true;
      if (k === '+' || k === '=') self._twZoom(1 / 1.25); else if (k === '-' || k === '_') self._twZoom(1.25); else if (k === '0') self._twFit();
      else if (k === 'ArrowLeft') self._twPan(-0.1 * w.l); else if (k === 'ArrowRight') self._twPan(0.1 * w.l); else if (k === 'Enter' && view.charAt(0) !== 'z') self.setState({ zoom: view === 'raster' && self._rView() === 'raw' ? 'raw' : view }); else hit = false;
      if (hit && ev.preventDefault) ev.preventDefault(); } };
  this._TH[view] = H; return H; }
_zTop() { var n = this._chosen().length; return Math.max(0, Math.min(Math.max(0, n * this._rowH() - this._ZH()), (this.state || {}).zTop || 0)); }
_inView() { var ids = this._chosen(), rh = this._rowH(), first = Math.floor(this._zTop() / rh), k = Math.min(this._CAP(), Math.ceil(this._ZH() / rh) + 1);
  return { first: first, ids: ids.slice(first, first + k) }; }
// the gate of D-236: the expanded view's probe panel stands whole and unscrolled inside the view: its cell size is the
// largest (at most 22 px, at least 10) with which the panel's height, _zpH(cs), fits the view's height less 16 px
_ZPFIX() { return 160; }   // the panel's height beside its cells: paddings 16 and borders 2, heading 38, count 17, the canvas's margins 8 and its own 24 (insets and the pitch line), All / Clear / Invert 38: 143, with room to spare
_zpH(cs) { return this._ZPFIX() + this._rec().P * cs; }
_probeGeo() { var P = this._rec().P, pz = (this.state || {}).pz || 1, fit = Math.floor((this._ZH() - 16 - this._ZPFIX()) / P), cs = Math.max(10, Math.min(Math.floor(264 * pz / P), fit)); return { P: P, cs: cs, x0: 4, y0: 4, w: 8 + P * cs, h: 8 + P * cs + 16 }; }
_probeAt(x, y) { var g = this._probeGeo(), c = Math.floor((x - g.x0) / g.cs), r = Math.floor((y - g.y0) / g.cs), C = this._rec().coords, hit = null;
  if (r < 0 || c < 0 || r >= g.P || c >= g.P) return null; this._allIds().forEach(function (e) { if (C[e][0] === r && C[e][1] === c) hit = e; }); return hit; }
_ovl() { var s = this.state || {}, n = this._part().subs.length, o = (s.ovl || [this._subI()]).filter(function (k) { return k >= 0 && k < n; }); return o.length ? o : (n ? [this._subI()] : []); }
_zSync(w) {                              // the expanded view's own computations
  var self = this, z = this._zoom(), kind = this._kind(), R = this._R = this._R || {}, B = this._core().B;
  if ((z === 'raw' || z === 'raster') && kind === 'raw') {
    var iv = this._inView(), key = this._rawKey() + '#' + JSON.stringify(iv.ids) + (this._preDone() ? '' : '#renv');
    if ((R.stack && R.stack.key === key) || this._pendSt === key) return;
    if (!this._preDone()) { this._cancel('stack'); this._pendSt = key; var st0 = this._renvSteps(iv.ids).map(function (q) { return Object.assign({ view: 'stack' }, q); });
      st0.push({ view: 'stack', ms: 0, label: '', fn: function () { self._land('stack', key, { n: iv.ids.length }, 'computed', self._now()); } }); this._run('stack', st0, this._tok.stack, function () { self._pendSt = null; }); return; }
    this._cancel('stack'); this._pendSt = key; var whole = this._wholeFor('raw', w.p), steps = this._elecSteps(iv.ids, this._bp() ? 'band-pass and detection' : 'detection', !!whole).map(function (q) { return Object.assign({ view: 'stack' }, q); });
    var computed = steps.length > 0 && !whole;
    steps.push({ view: 'stack', ms: 0, label: '', fn: function () { var E = iv.ids.map(function (e) { return self._eGet(e); }), rd = E.filter(function (x) { return x && x.how === 'read'; });
      self._land('stack', key, { n: iv.ids.length }, computed ? 'computed' : 'read', computed ? self._now() : (whole ? whole.date : (E[0] ? E[0].date : self._now()))); } });
    this._run('stack', steps, this._tok.stack, function () { self._pendSt = null; });
  }
  if (z === 'counts' || z === 'ifr') {
    var ov = this._ovl(), part = this._part(), kz = JSON.stringify([w[z], ov]);
    if ((R.ztrace && R.ztrace.key === kz) || this._pendZt === kz) return;
    this._cancel('ztrace'); this._pendZt = kz; var mem = [].concat.apply([], ov.map(function (k) { return part.subs[k].members; }));
    var st = kind === 'raw' ? this._elecSteps(mem, 'detection for the overlays').map(function (q) { return Object.assign({ view: 'ztrace' }, q); }) : [];
    st.push({ view: 'ztrace', ms: B.delayMs(kz, 80, 1.2, this._span().len), label: 'the traces of the regions overlaid', fn: function () { self._land('ztrace', kz, self._computeZtrace(ov), 'computed', self._now()); } });
    this._run('ztrace', st, this._tok.ztrace, function () { self._pendZt = null; });
  }
}
_computeZtrace(ov) {
  var self = this, rec = this._rec(), c = this._cfg(), part = this._part(), bn = this._bins(), sp = this._span(), M = this._M(), fs = rec.fs, P = this._core().P, W = this._W();
  var series = ov.map(function (k) { var mem = part.subs[k].members, a = (sp.t0 - M) * fs, b = (sp.t0 + sp.len + M) * fs;
    var tr = self._kind() === 'raw' ? mem.map(function (e) { var x = self._eGet(e); return x ? x.trains : []; }) : mem.map(function (e) { return rec.spikes[e].filter(function (q) { return q >= a && q < b; }); });
    var T = self._core().B.traceRange(tr, fs, c, bn.K, bn.k0, bn.k1, mem.length);
    return { k: k, label: 'region ' + (k + 1), counts: self._core().B.countsRange(tr, fs, c.w_size_s, bn.K, bn.k0, bn.k1), x: T.x.slice(bn.k0 - T.kA, bn.k1 - T.kA) }; });
  var starts = P.windowsOf(bn.K, W), bounds = []; starts.forEach(function (st, j) { if (st >= bn.k0 && st <= bn.k1) bounds.push({ t: st * c.w_size_s, label: 'window ' + (j + 1) }); });
  return { series: series, bounds: bounds, kt0: bn.k0 * c.w_size_s, dt: c.w_size_s };
}
componentDidMount() { this._sync(); }
componentDidUpdate() { this._sync(); this._drawAll(); this._measure(false); this._focusNow(); this._regDoc(); }
componentWillUnmount() { if (this._RD && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('pointerdown', this._RD, true); this._RD = null; ['preview', 'overview', 'apply', 'stack', 'ztrace'].forEach(function (k) { this._cancel(k); }, this); this._loopOff(); this._rootOff(); this._unobs(); }
// ------------------------------------------------------------------ drawing: one canvas per panel, the waiting mark's loop
_canvasRef(view) { var self = this; this._cvRef = this._cvRef || {};
  var timeView = view === 'raw' || view === 'raster' || view === 'trace' || view === 'zstack' || view === 'zbig' || view === 'zprobe';
  if (!this._cvRef[view]) this._cvRef[view] = function (el) { self._cv = self._cv || {}; self._wl = self._wl || {};
    var old = self._wl[view]; if (old && old.removeEventListener) old.removeEventListener('wheel', self._wheelOf(view)); self._wl[view] = null;
    if (el) { self._cv[view] = el; if (timeView && el.addEventListener) { el.addEventListener('wheel', self._wheelOf(view), { passive: false }); self._wl[view] = el; } self._obs(el); self._sig = {}; self._drawAll(); } else { delete self._cv[view]; } };
  return this._cvRef[view]; }
_obs(el) { var self = this; if (typeof window === 'undefined' || !window.ResizeObserver) return;
  if (!this._ro) { this._ro = new ResizeObserver(function () { self._sig = {}; self._drawAll(); });
    this._vis2 = function () { self._hidden = !!document.hidden; if (!self._hidden) self._loop(); };
    if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', this._vis2); }
  this._ro.observe(el.parentElement || el); }
_unobs() { if (this._ro) { this._ro.disconnect(); this._ro = null; } if (this._vis2 && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._vis2); this._vis2 = null; }
// The engine's views each panel waits for.
_needOf(panel) { var raw = this._kind() === 'raw', pre = this._preDone(); return { raw: ['raw'], raster: raw ? (pre ? ['raw', 'raster'] : ['renv']) : ['raster'], trace: (raw ? ['raw', 'raster'] : ['raster']).concat(['counts', 'ifr']),
  map: ['stats'], well: ['stats'], stats: ['stats'], windows: ['windows'], probe: [], checks: [] }[panel] || []; }
_waitOf(view) { var J = this._job || {}; if (view === 'overview') return !!J.overview; if (view === 'zstack') return !!J.stack; if (view === 'zbig') return !!J.ztrace; if (view === 'zprobe') return false;
  if (view === 'spin') return this._anyWait();
  var need = this._needOf(view); return !!(J.preview && J.preview.views.some(function (v) { return need.indexOf(v) >= 0; })); }
_reduced() { return typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : false; }
_stat() { var s = this.state || {}, L = this._statAvail(), k = s.mapStat || 'stat_firing_rate'; return L.filter(function (q) { return q.id === k; })[0] || L[0] || this._STATS()[1]; }
// D-232: the statistics whose analysis has been run (the spike statistics with firing rates, statistics or histograms; the
// burst statistics with bursts), among those the layer lists
_statAvail() { var self = this; return this._statList().filter(function (q) { return !q.proposed && self._famOn(q); }); }
_statList() { var li = this._li(); return this._STATS().filter(function (q) { return li >= q.min; }); }
_mapMode() { return (this.state || {}).mapMode === 'interp' ? 'interp' : 'cells'; }
_mapSmooth() { var v = (this.state || {}).mapSmooth; return v === undefined || v === null ? 0 : Math.max(0, Math.min(180, +v)); }
// Each electrode on the map: its value, or why it is REMOVED (D-221: excluded by hand, below the lower threshold,
// above the upper one, the statistic undefined there); its status for the outline (G9). With no statistics yet, null.
_mapCells() {
  var self = this, R = (this._R || {}).stats, rec = this._rec(), st = this._stat(), c = this._cfg(), mfr = this._mfr(), mx = this._prop().mfrMax, H = {};
  this._hand().forEach(function (e) { H[e] = true; });
  if (!R || R.key !== this._want().stats || !this._famOn(st)) return null;
  var cells = rec.ids.map(function (e) { var v = R.data.per[e] ? R.data.per[e][st.key] : null, why = H[e] ? 'hand' : mfr[e] < c.mfr_threshold_hz ? 'below' : (mx !== null && mfr[e] > mx) ? 'above' : (v === null || v === undefined || !isFinite(v)) ? 'undefined' : null;
    return { e: e, r: rec.coords[e][0], c: rec.coords[e][1], v: why ? null : v, why: why, status: self._statusOf(e) }; });
  var sm = this._core().B.summary(cells.map(function (q) { return q.v; })), fixed = (this.state || {}).mapRange, rg = fixed && fixed.stat === st.id ? fixed : null;
  return { cells: cells, stat: st, lo: rg ? rg.lo : sm.min, hi: rg ? rg.hi : sm.max, fixed: !!rg, summary: sm, P: rec.P, pitch: c.pitch_um };
}
// The interpolated map (the map across removed electrodes): the harmonic fill V*, the colour field bilinear in V*
// and the opacity field bilinear in M; only the colour is smoothed by gaussian_filter when map_smooth_um > 0 (round 3, R1: the opacity never is) (benchCore mapFields);
// kept while its inputs are the same.
_mapImage(M) {
  var B = this._core().B, sub = 8, key = JSON.stringify([M.stat.id, M.cells.map(function (q) { return q.v; }), this._mapSmooth(), M.P]);
  if (this._MI && this._MIk === key) return this._MI;
  var G = []; for (var r = 0; r < M.P; r++) { var row = []; for (var c = 0; c < M.P; c++) row.push(NaN); G.push(row); }
  M.cells.forEach(function (q) { G[q.r][q.c] = q.v === null ? NaN : q.v; });
  var sw = this._mapSmooth(), sig = sw / (M.pitch / sub), F = B.mapFields(G, M.P, sub, sw > 0 ? sig : 0);
  this._MIk = key; this._MI = F ? { color: F.color, alpha: F.alpha, fill: F.fill, sub: sub, sigmaPx: sw > 0 ? sig : 0, G: G } : null; return this._MI;
}
// The whole well (the analysis layout's A4, now a window of this page; D-233: built, so offered): the histogram of the
// map's statistic over the counted electrodes (numpy's Sturges bins, benchCore histogram) and, when smoothed, the Gaussian
// kernel density (benchCore kde, scipy's gaussian_kde with bw_method c n^(-1/5)) at the histogram's scale, f(x) n w.
_wellData() { if (!this._anDone('hist')) return null; var M = this._mapCells(); if (!M) return null; var B = this._core().B, st = M.stat, vals = M.cells.filter(function (q) { return !q.why; }).map(function (q) { return q.v; });
  var H = B.histogram(vals), c = this._wellSmooth(), K = null;
  if (H && c !== null) { var ts = []; for (var i = 0; i <= 120; i++) ts.push(H.lo + (H.hi - H.lo) * i / 120); var k = B.kde(vals, c, ts); if (k) K = { t: ts, f: k.f, h: k.h, scale: vals.length * H.w }; }
  var nm = this._explain(st.id, this._layer()).name + (st.unit ? ' [' + st.unit + ']' : '');
  return { vk: JSON.stringify([this._want().stats, st.id, c, vals.length]), d: { as: 'well', hist: H, kde: K, M: M, lab: { n: nm + ' \u00b7 n ' + vals.length, q: nm, lo: H ? this._fmtStat(st, H.lo).split('\u00a0')[0] : '', mid: H ? this._fmtStat(st, (H.lo + H.hi) / 2).split('\u00a0')[0] : '', hi: H ? this._fmtStat(st, H.hi).split('\u00a0')[0] : '' } } }; }
// What the raster panel draws (D-232): the traces of the selection at the stage shown, or its raster; the overlays that
// exist and are switched on: the spikes (dots on the traces at (t_spike, v(t_spike)) of the stage shown; the raster's
// marks), the bursts (shaded intervals on their electrode's row), the windows (shades across the rows).
_panelData(TW) { var self = this, R = this._R || {}, rv = this._rView(), WB = this._winBands(), pre = this._preDone(), sp = this._span(), rec = this._rec();
  var BU = this._ovExists('bursts') && this._ovOn('bursts') ? this._statsLanded() : null, SPK = this._ovOn('spikes'), stg = this._stage(), det = stg === this._detStage();
  var burstsOf = function (ids) { return BU ? ids.map(function (e) { return (BU.data.per[e] || {}).biv || []; }) : null; };
  var Bc = this._core().B, TM = this._traceMode(), cM = pre ? this._rawMapC() : null, cc = cM || 200, c3 = String(Number(cc.toPrecision(3)));
  var mapPart = { mode: TM.mode, mid: Bc.midrangeCells, rc: Bc.rampColor, div: this._pals()[this._pal()].div, c: cc, c3: c3, mapCaption: 'voltage, mid-range per cell' };
  var vx = JSON.stringify([rv, !!WB, this._showThr(), stg, SPK, !!BU, BU ? BU.key : '', TM.mode, cc]);
  if (rv === 'raw' && pre && R.raw && R.raw.key === this._want().raw && this._views().indexOf('raw') >= 0) { var D0 = R.raw.data;
    return { vk: R.raw.key + vx, d: Object.assign({}, D0, mapPart, { as: 'raw', shown: D0.members.map(function (m, i) { return i; }), env: D0.envs.map(function (E, i) { return E[stg] || D0.env[i]; }),
      peaks: SPK ? D0.trains : null, peakV: D0.pv.map(function (P, i) { return P[stg] || D0.peakV[i]; }), thr: det ? D0.thr : null, t0: TW.a, len: TW.l, showThr: this._showThr() && det, win: WB, bursts: burstsOf(D0.members), stage: stg }) }; }
  if (rv === 'raw' && !pre && R.renv && R.renv.key === this._want().renv && this._views().indexOf('renv') >= 0) { var D1 = R.renv.data;
    return { vk: R.renv.key + vx, d: Object.assign({}, D1, mapPart, { as: 'raw', shown: D1.members.map(function (m, i) { return i; }), peaks: null, thr: null, t0: TW.a, len: TW.l, showThr: false, win: WB, bursts: null, stage: 'raw' }) }; }
  if (rv !== 'raw' && R.raster && R.raster.key === this._want().raster && this._views().indexOf('raster') >= 0) { var D2 = R.raster.data;
    return { vk: R.raster.key + vx, d: Object.assign({}, D2, { as: 'raster', t0: TW.a, len: TW.l, win: WB, hideSpikes: !SPK, bursts: burstsOf(D2.members) }) }; }
  if (rv !== 'raw' && !pre) { var sh = this._shown(); return { vk: 'empty' + JSON.stringify(sh) + vx, d: { as: 'raster', members: sh, trains: sh.map(function () { return []; }), fs: rec.fs, t0: TW.a, len: TW.l, win: WB, nSpan: 0 } }; }
  return null; }
_drawAll(t) {
  var self = this, cv = this._cv || {}, L = this._drawLib(), C = Object.assign({}, this._pals()[this._pal()], { sans: this._font() + ', system-ui, sans-serif' }), R = this._R || {}, now = t === undefined ? this._t || 0 : t, calm = this._paused() || this._reduced();
  this._sig = this._sig || {}; this._geo = this._geo || {};
  var Z = this._zoom(); this._drawn = this._drawn || {};
  Object.keys(cv).forEach(function (view) { var isZ = view.charAt(0) === 'z';
    if (!!Z !== isZ && view !== 'overview' && view !== 'spin') return;
    var el = cv[view], par = el.parentElement || el; if (view === 'stats' && par.parentElement && par.className === 'wb-cvw') par = par.parentElement;   // the box plots: the visible part of their scroller
    var r = par.getBoundingClientRect ? par.getBoundingClientRect() : { width: 800, height: 100 };
    if (isZ) { self._drawZ(view, el, r, C, L, now, calm); return; }
    var w = Math.max(80, Math.floor(r.width || 800)), h = Math.max(40, Math.floor(r.height || +(el.getAttribute ? el.getAttribute('data-h') : 0) || 100)), dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
    if (view === 'spin') { w = 18; h = 18; }
    if (view === 'ppick') { w = h = Math.max(80, +(el.getAttribute ? el.getAttribute('data-h') : 0) || 240); }   // the picker's probe: its own square size
    if (view === 'overview') h = 46;
    var wait = self._waitOf(view), TW = self._tw(), d = null, as = view, vk = '';
    // D-223 V2: the raster panel draws the raster (dots, V3) or the raw traces of the same electrodes (lines, one scale,
    // R6b); V4: the windows as shades on it and on the trace while "Show windows" is on
    if (view === 'raster') { var PD = self._panelData(TW); if (PD) { d = PD.d; vk = PD.vk; } }
    else if (view === 'trace') { var ts = self._traceShow(), WB2 = self._winBands(); as = ts; if (R[ts] && self._views().indexOf(ts) >= 0) { vk = R[ts].key + (WB2 ? '|win' : ''); d = Object.assign({}, R[ts].data, { t0: TW.a, len: TW.l, win: WB2 }); } }
    else if (view === 'overview' && R.overview) { var sp = self._span(); vk = R.overview.key; d = Object.assign({}, R.overview.data, { t0: sp.t0, len: sp.len }); }
    else if (view === 'map') { var M = self._mapCells(); if (M) { d = { as: 'map', M: M, mode: self._mapMode(), img: self._mapMode() === 'interp' ? self._mapImage(M) : null, hover: (self.state || {}).mapHover, rc: self._core().B.rampColor }; vk = JSON.stringify([R.stats.key, M.stat.id, M.lo, M.hi, d.mode, self._mapSmooth(), d.hover, M.cells.map(function (q) { return q.status; })]); } }
    else if (view === 'stats') { var Bx = self._boxes(); if (Bx) { var cmp = Bx[0].rows.length > 1;
        var stTop = (self.state || {}).statsTop || 0;
        d = { as: 'stats', compare: cmp, points: self._statsPoints(), top: 0, fullH: 0, stTop: stTop, boxes: Bx.map(function (b) { var okr = b.rows.filter(function (r) { return r.box; }), lo = okr.length ? Math.min.apply(null, okr.map(function (r) { return Math.min(r.box.min, r.box.whislo); })) : null, hi = okr.length ? Math.max.apply(null, okr.map(function (r) { return r.box.max; })) : null;
          return { name: b.name, unit: b.st.unit, box: b.box, vlo: lo, vhi: hi, lo: lo !== null ? self._fmtStat(b.st, lo) : '', hi: hi !== null ? self._fmtStat(b.st, hi) : '', mid: lo !== null ? self._fmtStat(b.st, (lo + (hi === lo ? lo + 1 : hi)) / 2) : '', rows: b.rows.map(function (r) { return { label: r.rec, box: r.box, pts: r.pts, n: r.n }; }) }; }), hover: (self.state || {}).statsHover };
        vk = JSON.stringify([R.stats.key, self._statusCounts(), d.hover, d.points, self._cmpList(), stTop]); } }
    else if (view === 'probe' || view === 'ppick') { var pdr = (self.state || {}).pdrag; d = { as: 'pprobe', cells: self._probeCells(), P: self._rec().P, pitch: self._cfg().pitch_um, regCols: self._regCols(), drag: pdr && pdr.view === view ? pdr : null, hiReg: self._regHi() }; vk = JSON.stringify([d.cells.map(function (q) { return [q.chosen, q.status, q.reg, q.focus]; }), d.drag, d.hiReg]); }
    else if (view === 'well') { var Wd = self._wellData(); if (Wd) { d = Wd.d; vk = Wd.vk; } }
    var sg = [w, h, dpr, self._pal(), vk, wait, wait && !calm ? now : 0, '', view === 'overview' ? JSON.stringify(self._span()) : JSON.stringify(TW)].join('|');
    if (self._sig[view] === sg) return; self._sig[view] = sg; self._drawn[view] = (self._drawn[view] || 0) + 1;
    if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
    var ctx = el.getContext && el.getContext('2d'); if (!ctx) return;
    if (view === 'map') self._geo.map = L.geo.mapGeo(w, h, self._rec().P); if (view === 'probe' || view === 'ppick') self._geo[view] = L.geo.probeGeo(w, h, self._rec().P); if (view === 'stats') self._geo.stats = L.geo.statsGeo(w, h, 7);
    if (wait && view !== 'overview') d = (self._lastD || {})[view] || null;   // V7 (D-223): under the waiting mark the panel's previous drawing stays, dimmed
    L.draw(ctx, d && d.as ? d.as : as, w, h, dpr, d, C, wait ? { t: calm ? 0 : now, calm: calm } : null, L.spin); if (view === 'stats' && d && d.geo) self._geo.stats = d.geo; self._lastD = self._lastD || {}; if (!wait) self._lastD[view] = d; self._waitD = self._waitD || {}; self._waitD[view] = !!wait; });
}
// The probe panel's marks: chosen, the region shown, below / above the thresholds, excluded by hand.
_probeCells() { var rec = this._rec(), ch = {}, reg = {}, H = {}, mfr = this._mfr(), c = this._cfg(), mx = this._prop().mfrMax, s = this.state || {};
  this._chosenSet().forEach(function (e) { ch[e] = true; }); this._members().forEach(function (e) { reg[e] = true; }); this._hand().forEach(function (e) { H[e] = true; });
  var self = this, RG = this._regOf(); return rec.ids.map(function (e) { return { e: e, r: rec.coords[e][0], c: rec.coords[e][1], chosen: !!ch[e], below: mfr[e] < c.mfr_threshold_hz, above: mx !== null && mfr[e] > mx, hand: !!H[e], region: !!reg[e], reg: RG[e] === undefined ? -1 : RG[e], focus: s.pf === e, status: self._statusOf(e) }; }); }
// V2.6: each electrode's subregion (its index in the partition), and the hues of the subregions: the palette's two
// secondary hues and its accent, in turn (the shape alone tells the nine apart; the hue helps)
_regOf() { var o = {}; this._part().subs.forEach(function (q, j) { q.members.forEach(function (e) { o[e] = j; }); }); return o; }
// D-236 V5.1: the subregions' dot colours, nine per palette, from ONE table (region_colors.json, written and measured by
// make_regions.js); subregion j takes colour j
_regTable() { if (!this._RCT) this._RCT = /*REGC*/; return this._RCT; }
_regCols() { var T = this._regTable().palettes[this._pal()]; return T ? T.colors : this._regTable().palettes.rose.colors; }
// the words an electrode carries on hover and focus: its id and its subregion's number (identity never rests on colour)
_elecText(e) { var RG = this._regOf(); return 'electrode ' + e + ' · ' + (RG[e] === undefined ? 'no subregion' : 'subregion ' + (RG[e] + 1)); }
// V5.2: the concealed regions panel's list: each subregion with its dot, number and count, then those in none. A click
// selects the subregion (Shift adds it, Alt removes it), as the picker's subregion gesture did.
_regList() { var self = this, cols = this._regCols(), part = this._part(), RG = this._regOf(), none = this._rec().ids.filter(function (e) { return RG[e] === undefined; }).length;
  return { items: part.subs.map(function (q, j) { var n = q.members.length; return { j: j, tour: 'reg-' + (j + 1), label: 'Subregion ' + (j + 1), count: n + (n === 1 ? ' electrode' : ' electrodes'), col: cols[j % cols.length],
      aria: 'Subregion ' + (j + 1) + ', ' + n + ' electrodes: choose', pick: function (ev) { self._pickSubHow(j, ev && ev.shiftKey ? 'add' : ev && ev.altKey ? 'remove' : 'set'); },
      // the gate of D-236: a row hovered or focused highlights its subregion on the probe; leaving it restores the drawing
      hi: function () { if ((self.state || {}).regHi !== j) self.setState({ regHi: j }); }, lo: function () { if ((self.state || {}).regHi === j) self.setState({ regHi: null }); } }; }),
    none: none + ' in no subregion', hasNone: part.subs.length > 0 && none > 0 }; }
_pickSubHow(k, how) { var p = this._part(); if (!p.subs[k]) return; var m = p.subs[k].members, cur = this._chosen();
  if (how === 'add') this._setPick('some', cur.concat(m)); else if (how === 'remove') this._setPick('some', cur.filter(function (e) { return m.indexOf(e) < 0; })); else this._setPick('some', m); }
// the regions panel is open at one place at a time (state regOpen: 'probe' | 'pick' | 'zoom'); a click outside closes it
_regToggle(at) { var o = (this.state || {}).regOpen; this.setState({ regOpen: o === at ? null : at, regHi: null }); }
// the highlighted subregion (a row of the regions panel hovered or focused), while the panel is open
_regHi() { var s = this.state || {}; return s.regOpen && s.regHi !== undefined && s.regHi !== null ? s.regHi : null; }
_regDoc() { var self = this, on = !!(this.state || {}).regOpen;
  if (on && !this._RD && typeof document !== 'undefined' && document.addEventListener) { this._RD = function (ev) { self._regOutside(ev); }; document.addEventListener('pointerdown', this._RD, true); }
  if (!on && this._RD) { if (typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('pointerdown', this._RD, true); this._RD = null; } }
// D-238 V8.2: the route. Processing runs on this computer (the frame computes, as before) or on the HPC (the frame
// writes the job as text and submits nothing; the overlays appear once the results are loaded back). ONE Run panel,
// opened from the "Run on ..." control of the Preprocessing and the Analysis cards' heads, holds (a) the route, (b) the
// steps to perform in the chain's order (the frame's chain, proc_core: band-pass, then the reference, then the
// detection), each with what it needs (a step checked checks what it needs; a step unchecked unchecks what needs it),
// (c) the parameters of the steps checked, read from the two cards, and (d) what will be run.
// The cluster's fields are the front page's (viewer/gen3.py, read-only), for a recordings project: real.extract_root,
// paths.work_root, envs.extract, the submission settings' queue and max_resubmits, the driver's mem and walltime,
// sim.ncpus (the window-extraction job's cores), and the command line of its "Full run". None is new.
_RUNSTEPS() { return [
  ['filt', 'Filtering', 'pre', [], ['raw_bandpass_hz']], ['ref', 'Referencing', 'pre', ['filt'], ['raw_reference']],
  ['det', 'Detection', 'pre', ['ref'], ['detect_method', 'detect_peak_sign', 'detect_threshold', 'detect_exclude_sweep_ms']],
  ['win', 'Subregions and windows', 'pre', ['det'], ['mfr_threshold_hz', 'mfr_max_hz', 'excluded_electrodes', 'n_subsets', 'electrodes_per_subset', 'w_size_s', 'gaussian_window_s', 'window_bins']],
  ['rates', 'Firing rates', 'an', ['win'], []], ['bursts', 'Bursts', 'an', ['win'], []], ['stats', 'Statistics', 'an', ['win'], []], ['hist', 'Histograms', 'an', ['win'], []]]; }
_HPC() { return { recs: '/home/you/recordings/cortex_div21', work: '/home/you/projects/cortical', env: 'sbi_export', queue: 'cpu', ncpus: 8, mem: '16gb', walltime: '24:00:00', resub: 2,
  cmd: 'python3 hpc/pipeline/pipeline.py submit --config <project>.json' }; }   // gen3.py P_ (recs, work), ENVS.extract, CL0 (queue, resub), DRV0 (mem, walltime), bankN (sim.ncpus), CLCMD.full
_route() { return (this.state || {}).route === 'hpc' ? 'hpc' : 'local'; }
_stepDone(k) { if (['filt', 'ref', 'det', 'win'].indexOf(k) >= 0) return this._kind() === 'raw' && this._preDone(); return this._anDone(k); }
_stepApplies(k) { return this._kind() === 'raw' || ['filt', 'ref', 'det'].indexOf(k) < 0; }
_runChecked() { var s = this.state || {}, self = this, RS = this._RUNSTEPS(); if (s.runSteps) return s.runSteps.filter(function (k) { return self._stepApplies(k); });
  return RS.filter(function (q) { return self._stepApplies(q[0]) && !self._stepDone(q[0]); }).map(function (q) { return q[0]; }); }
_runToggle(k) { var RS = this._RUNSTEPS(), self = this, on = this._runChecked().slice(), needs = {}, i;
  RS.forEach(function (q) { needs[q[0]] = q[3].filter(function (n) { return self._stepApplies(n); }); });
  var add = function (x) { if (on.indexOf(x) < 0 && self._stepApplies(x)) { on.push(x); needs[x].forEach(add); } };
  var drop = function (x) { var j = on.indexOf(x); if (j >= 0) { on.splice(j, 1); RS.forEach(function (q) { if (needs[q[0]].indexOf(x) >= 0) drop(q[0]); }); } };
  if (on.indexOf(k) >= 0) drop(k); else add(k);
  var order = RS.map(function (q) { return q[0]; }); on.sort(function (a, b) { return order.indexOf(a) - order.indexOf(b); }); this.setState({ runSteps: on, jobCopied: false }); }
_runLocal() { var on = this._runChecked(), pre = on.some(function (k) { return ['filt', 'ref', 'det', 'win'].indexOf(k) >= 0; }), ans = on.filter(function (k) { return ['rates', 'bursts', 'stats', 'hist'].indexOf(k) >= 0; });
  var pk = this._preKey(), ak = this._anKey(), ok = pre || this._preDone();   // one update: the analyses need the windows, checked with them or already there
  this._setRun(function (r) { if (pre) r.pre = pk; if (ok) ans.forEach(function (k) { r.an[k] = ak; }); }); this.setState({ runSteps: null }); }
// on the HPC: "Load results" reads the job's results back (here, the frame computes them, as the local run does)
_loadResults() { this._runLocal(); this.setState({ hpcLoaded: (this.state || {}).hpcJob || null }); }
_runParams() { var self = this, layer = this._layer(), on = this._runChecked(), BP = this._burstPar(), P = this._params(), out = [];
  var nm = function (id) { return self._explain(id, layer).name; };
  this._RUNSTEPS().forEach(function (q) { if (on.indexOf(q[0]) < 0) return; var rows = [];
    q[4].forEach(function (id) { var p = P.filter(function (x) { return x.id === id; })[0]; if (!p || (p.rawOnly && self._kind() !== 'raw')) return; var v = self._get(p);
      rows.push({ name: nm(id), value: p.ctl === 'hand' ? v.length + (v.length === 1 ? ' electrode' : ' electrodes') + (v.length ? ' (' + v.join(', ') + ')' : '') : self._fmt(id, v), key: id }); });
    if (q[0] === 'bursts') self._BURSTPAR().forEach(function (b) { rows.push({ name: nm(b[0]), value: BP[b[1]] + (b[2] ? ' ' + b[2] : ''), key: b[0] }); });
    if (q[0] === 'rates') rows.push({ name: 'Map statistic', value: nm(self._stat().id) + (self._stat().unit ? ' [' + self._stat().unit + ']' : ''), key: 'map_statistic' });
    if (q[0] === 'hist') { var c = self._wellSmooth(); rows.push({ name: nm('well_smooth'), value: c === null ? 'off' : 'c = ' + c, key: 'well_smooth' }); }
    if (q[0] === 'stats') rows.push({ name: 'Statistics', value: self._statAvail().map(function (st) { return nm(st.id); }).join(', '), key: 'stats' });
    out.push({ step: q[1], rows: rows, none: !rows.length }); });
  return out; }
_jobText() { var H = this._HPC(), r = this._recMeta(), on = this._runChecked(), self = this, RS = this._RUNSTEPS(), T = this._rec().T_rec, PR = this._runParams();
  var lines = ['# The job, as the frame would write it. The frame submits nothing: copy it, submit it on the cluster, then "Load results".',
    '# Proposed: no stage of hpc/pipeline reads a "processing" section yet (the nearest is real_extraction).',
    '# written to: <project>.json, its "processing" section (the project file the front page\'s Run step writes)', '',
    '$ ' + H.cmd, '', 'processing:', '  recordings_folder: ' + H.recs + '        # real.extract_root', '  recording: ' + r.name,
    '  span_s: [0, ' + (Math.round(T * 1000) / 1000) + ']        # the whole recording (the preview span is only what this frame shows)',
    '  steps: [' + RS.filter(function (q) { return on.indexOf(q[0]) >= 0; }).map(function (q) { return q[1].toLowerCase(); }).join(', ') + ']', '  parameters:'];
  PR.forEach(function (g) { lines.push('    ' + g.step.toLowerCase() + ':' + (g.none ? ' {}' : '')); g.rows.forEach(function (x) { lines.push('      ' + x.key + ': ' + String(x.value).replace(/ /g, ' ')); }); });
  lines.push('  results_folder: ' + H.work + '/processing/' + r.name + '        # under paths.work_root');
  lines.push('job:', '  env: ' + H.env + '        # envs.extract', '  queue: ' + H.queue, '  ncpus: ' + H.ncpus + '        # sim.ncpus, the window-extraction job', '  mem: ' + H.mem + '        # driver.mem',
    '  walltime: ' + H.walltime + '        # driver.walltime', '  max_resubmits: ' + H.resub);
  return lines.join('\n'); }
_runPanel() { var s = this.state || {}, self = this, route = this._route(), on = this._runChecked(), RS = this._RUNSTEPS(), nameOf = {};
  RS.forEach(function (q) { nameOf[q[0]] = q[1]; });
  var steps = RS.map(function (q) { var ap = self._stepApplies(q[0]), ck = on.indexOf(q[0]) >= 0, done = self._stepDone(q[0]), nd = q[3].filter(function (n) { return self._stepApplies(n); });
    return { k: q[0], id: 'run-step-' + q[0], label: q[1], on: ck, box: ck ? '✓' : '', cls: ck ? 'on' : '', dis: !ap, group: q[2] === 'pre' ? 'Preprocessing' : 'Analysis',
      state: !ap ? 'spike trains as given: nothing to do' : done ? 'done' + (ck ? ', run again' : '') : '',
      needs: nd.length ? 'needs ' + nd.map(function (n) { return nameOf[n].toLowerCase(); }).join(', ') + (ck ? ' (checked with it)' : '') : '', go: function () { if (ap) self._runToggle(q[0]); } }; });
  var job = this._jobText(), wait = !!(s.jobCopied || s.hpcJob);
  return { runOpen: !!s.runOpen, right: this._rmW() + 8, top: this._GEO().topH + 8, routeLabel: route === 'hpc' ? 'Run on the HPC' : 'Run on this computer', routeAria: 'Route: ' + (route === 'hpc' ? 'the HPC' : 'this computer') + '. Open the Run panel',
    routeOpen: function () { self.setState({ runOpen: !s.runOpen, regOpen: null }); }, runClose: function () { self.setState({ runOpen: false }); },
    routeChips: [['local', 'This computer', 'The steps run here, in this window; their overlays appear as each one finishes.'], ['hpc', 'The HPC', 'The frame writes the job as text for you to submit on the cluster; nothing runs here, and the overlays appear only when you load the results back.']].map(function (q) {
      return { k: q[0], tour: 'route-' + q[0], dtour: 'route-diff-' + q[0], label: q[1], on: route === q[0], bg: route === q[0] ? 'var(--sel)' : 'transparent', bd: route === q[0] ? 'var(--accent)' : 'var(--line)', diff: q[2], pick: function () { self.setState({ route: q[0], jobCopied: false }); } }; }),
    routeDiff: route === 'hpc' ? 'The HPC: the frame writes the job as text for you to submit on the cluster; nothing runs here, and the overlays appear only when you load the results back.' : 'This computer: the steps run here, in this window; their overlays appear as each one finishes.',
    runSteps: steps, runParams: this._runParams(), runNone: !on.length, runNoneText: 'No step checked: nothing to run.',
    isLocal: route === 'local', isHpc: route === 'hpc', runGo2: function () { if (on.length) self._runLocal(); }, runGoDis: !on.length,
    runGoLabel: 'Run ' + on.length + (on.length === 1 ? ' step' : ' steps') + ' here', runProg: this._runProgText(),
    jobText: job, jobCopy: function () { try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText(job); } catch (e) {} self.setState({ jobCopied: true, hpcJob: JSON.stringify(on) }); },
    jobCopyLabel: s.jobCopied ? 'Copied' : 'Copy', jobFile: '<project>.json, its "processing" section', jobNote: 'The frame submits nothing: copy the job, submit it on the cluster, then load the results back.',
    loadDis: !on.length || !wait, loadGo: function () { if (on.length && wait) self._loadResults(); }, loadNote: wait ? 'When the job has finished on the cluster, load its results: the overlays appear then.' : 'Copy the job first; load its results once it has run on the cluster.' }; }
_runProgText() { var self = this, pre = this._kind() === 'raw' ? (this._preDone() ? 'preprocessing done' : 'preprocessing not run') : 'spike trains as given';
  var an = ['rates', 'bursts', 'stats', 'hist'].filter(function (k) { return self._anDone(k); }).length; return pre + ' · ' + an + ' of 4 analyses done'; }
_regOutside(ev) { var t = ev && ev.target; while (t) { if (t.getAttribute && t.getAttribute('data-reg-keep') === '1') return; t = t.parentNode; } if ((this.state || {}).regOpen) this.setState({ regOpen: null, regHi: null }); }
_chosenSet() { return this._pickS().mode === 'some' ? this._chosen() : []; }
_drawZ(view, el, r, C, L, now, calm) {
  var self = this, Z = this._zoom(), s = this.state || {}, rec = this._rec(), wait = this._waitOf(view), dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, d = null, w, h;
  var zt = this._ztime();
  if (view === 'zprobe') { var g = this._probeGeo(), ch = {}, mfr = this._mfr(), c = this._cfg(), mx = this._prop().mfrMax, mem = this._members(), reg = {};
    this._chosen().forEach(function (e) { ch[e] = true; }); mem.forEach(function (e) { reg[e] = true; });
    var RGz = this._regOf(); this._geo = this._geo || {}; this._geo.zprobe = g;
    w = g.w; h = g.h; d = { as: 'probe', geo: g, P: g.P, pitch: c.pitch_um, drag: s.pdrag && s.pdrag.view === 'zprobe' ? s.pdrag : null, regCols: this._regCols(), hiReg: this._regHi(),
      cells: this._allIds().map(function (e) { return { e: e, r: rec.coords[e][0], c: rec.coords[e][1], chosen: !!ch[e], status: self._statusOf(e), region: !!reg[e], reg: RGz[e] === undefined ? -1 : RGz[e], focus: s.pf === e }; }) }; }
  else if (view === 'zstack') { var iv = this._inView(), kind = Z === 'raw' ? 'raw' : 'raster', fs = rec.fs, sp = this._span(), M = this._M();
    w = Math.max(200, Math.floor(r.width || 900)); h = this._ZH();
    var TMd = this._traceMode(), Bc = this._core().B; d = { as: 'stack', kind: kind, mode: kind === 'raw' ? TMd.mode : 'line', mid: Bc.midrangeCells, rc: Bc.rampColor, div: this._pals()[this._pal()].div, c: this._rawMapC() || 1, first: iv.first, top: this._zTop(), rowH: this._rowH(), ta: zt.ta, tl: zt.tl, fs: fs, hover: s.hover,
      rows: iv.ids.map(function (e) { var lab = String(e);
        if (self._kind() === 'trains') return { e: e, label: lab, trains: rec.spikes[e].filter(function (q) { return q >= (sp.t0 - M) * fs && q < (sp.t0 + sp.len + M) * fs; }) };
        if (!self._preDone()) { var rv0 = self._renvGet(e); return rv0 ? { e: e, label: lab, trains: [], env: rv0, thr: null, peakV: [] } : { e: e, label: lab, pending: true }; }   // D-232: the raw stage, nothing detected yet
        var x = self._eGet(e), stg = self._stage(), det = stg === self._detStage(); return x ? { e: e, label: lab, trains: self._ovOn('spikes') ? x.trains : [], env: x.envs[stg] || x.env, thr: det ? x.thr : null, peakV: x.pv[stg] || x.peakV } : { e: e, label: lab, pending: true }; }) }; }
  else if (view === 'ztnav') { var T0 = rec.T_rec, sp0 = this._span(), ovR = (this._R || {}).overview, cfg0 = this._cfg(), P0 = this._core().P, W0 = this._W(), K0 = P0.nBins(T0, cfg0.w_size_s), SLb = this._ovExists('bursts') ? this._statsLanded() : null;
    w = Math.max(200, Math.floor(r.width || 900)); h = 58;
    d = { as: 'tnav', T: T0, span: [sp0.t0, sp0.t0 + sp0.len], ov: ovR ? Array.from(ovR.data.vals) : null, ovWhat: ovR ? ovR.data.what : '', sel: [zt.ta, zt.ta + zt.tl], hover: s.tnHover ? s.tnHover.t : null, drag: !!s.tnDrag,
      wins: P0.windowsOf(K0, W0).map(function (a) { return [a * cfg0.w_size_s, (a + W0) * cfg0.w_size_s]; }), bursts: SLb ? [].concat.apply([], this._shown().map(function (e) { return (SLb.data.per[e] || {}).biv || []; })) : [] }; }
  else if (view === 'zbig') { var Rz = (this._R || {}).ztrace; w = Math.max(200, Math.floor(r.width || 900)); h = 480;
    if (Rz) d = { as: 'big', ta: zt.ta, tl: zt.tl, kt0: Rz.data.kt0, dt: Rz.data.dt, bounds: Z === 'ifr' ? Rz.data.bounds : [], series: Rz.data.series.map(function (S) { return { label: S.label, v: Z === 'ifr' ? S.x : S.counts }; }) }; }
  var sg = JSON.stringify([view, w, h, dpr, this._pal(), Z, s.pick, this._regHi(), s.tnHover, s.tnDrag, ((this._R || {}).overview || {}).key, this._ovExists('bursts'), this._W(), this._cfg().w_size_s, this._span(), s.rawMode, s.rowH, s.zTop, s.tw, s.pz, s.hover, s.pf, s.pdrag, Object.keys(this._E || {}).length, ((this._R || {}).ztrace || {}).key, this._rawKey(), wait, wait && !calm ? now : 0, this._chosen().length, this._cfg().mfr_threshold_hz, this._prop().mfrMax, this._subI()]);
  if (this._sig[view] === sg) return; this._sig[view] = sg;
  if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
  var ctx = el.getContext && el.getContext('2d'); if (!ctx) return;
  L.draw(ctx, view, w, h, dpr, d, C, wait ? { t: calm ? 0 : now, calm: calm } : null, L.spin);
  this._drawn[view] = (this._drawn[view] || 0) + 1; this._lastD = this._lastD || {}; this._lastD[view] = d; if (view === 'zstack' && d) this._rowsDrawn = d.drawn;
}
_viewOk(view) { return view === 'overview' || this._views().indexOf(view) >= 0; }
_anyWait() { var J = this._job || {}; return !!(J.preview || J.overview || J.apply || J.stack || J.ztrace); }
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
  // A tour starts on the tutorial's recordings (G3): trec 0 the tutorial recording with voltage, 1 the one of spike trains;
  // nothing is run at its start (D-232: the steps are the tour's to run).
  var start = function (o) { var kind = o.kind || 'raw'; delete o.kind; return function () { self.setState(Object.assign({ tstart: (o.layer || 'standard') + ':' + kind + ':' + (o.preset || 'Traces'), trec: kind === 'trains' ? 1 : 0, t0: 10, len: 5, sub: 0, epage: 0,
    layer: 'standard', mode: 'loaded', ed: null, sel: null, explain: false, page: null, more: null, zoom: null, preset: 'Traces', arr: null, slots: null, slotSel: null, workflow: 'full', reference: 'bank', wfMenu: false, recMenu: false, setMenu: false, wellSmooth: null, rView: null, showWin: null, showThr: null, statsCompare: null, statsPoints: null,
    hand: [], pick: null, picker: null, probeTool: 'choose', mapStat: 'stat_firing_rate', mapMode: 'cells', mapSmooth: 0, mapRange: null, traceShow: 'ifr', paused: false, metaQ: '', tw: null, runs: {}, stage: null, ov: null, bpar: null, rm: null, pdrag: null, pf: null, anSel: null, regOpen: null, zpick: false, ph: null, tnMsg: null, tnDraft: null, tnHover: null, tnDrag: null }, o)); }; };
  var run = function (k) { return function () { self.setState({ anSel: k }); self._runAn(k); var ex2 = { rates: 'map', bursts: 'raster', stats: 'stats', hist: 'well' }[k]; self._ensureShown(ex2); }; };
  return {
    startScenario: start({}), startGlance: start({}), startPages: start({ kind: 'trains' }), startPanels: start({ preset: 'Everything', kind: 'trains', len: 10 }), startPrep: start({ layer: 'author', mode: 'preparing' }), startSettings: start({}), startExpand: start({ len: 5 }),
    runPre: function () { self._runPre(); }, runRates: run('rates'), runBursts: run('bursts'), runStats: run('stats'), runHist: run('hist'),
    rasterView: set({ rView: 'raster' }), rawView: set({ rView: 'raw' }), pickOpen: set({ picker: 'raster', more: null }), pickClose: set({ picker: null }),
    pickRect: function () { var C = self._rec().coords, ids = self._allIds(), a = ids.filter(function (e) { return C[e][0] === 3 && C[e][1] === 3; })[0], b = ids.filter(function (e) { return C[e][0] === 6 && C[e][1] === 5; })[0]; self._pickBox(a, b, 'set'); },
    pickSub2: function () { self._pickSub(1); }, pickAll: function () { self._pickAll(); },
    stageFiltered: set({ rView: 'raw', stage: 'filtered' }), stageReferenced: set({ rView: 'raw', stage: 'referenced' }),
    ovSpikesOff: function () { self.setState({ ov: Object.assign({}, (self.state || {}).ov || {}, { spikes: false }) }); }, ovSpikesOn: function () { self.setState({ ov: Object.assign({}, (self.state || {}).ov || {}, { spikes: true }) }); }, showWinOn: set({ showWin: true }),
    setOpen: function () { self._setMenu(true); }, setClose: function () { self._setMenu(false); }, layerExpert: set({ layer: 'expert' }), layerStandard: set({ layer: 'standard' }), explainOn: set({ explain: true }), explainOff: set({ explain: false, sel: null }), pauseOn: function () { self.setState({ paused: true }); self._loopOff(); }, pauseOff: set({ paused: false }), palOlive: set({ pal: 'olive' }), palRose: set({ pal: 'rose' }),
    rmPrepClose: set({ rm: { prep: false } }), rmPrepOpen: set({ rm: null }), rmCollapse: set({ rm: { open: false } }), rmOpen: set({ rm: null }), winWell: function () { var k = self._freeSlot('well'); if (k) self._assign(k, 'well'); else self._pickPreset('Summaries'); },
    presetSummaries: function () { self._pickPreset('Summaries'); }, presetEverything: function () { self._pickPreset('Everything'); },
    pageMeta: set({ page: 'meta' }), pageState: set({ page: 'state' }), pageSettings: set({ page: 'settings' }), pageComply: set({ page: 'comply' }), pageArrange: set({ page: 'arrange' }), pageClose: set({ page: null }), metaGain: set({ metaQ: 'gain' }),
    moreRaster: set({ more: 'raster', picker: null }), moreProbe: set({ more: 'probe' }), moreMap: set({ more: 'map' }), moreStats: set({ more: 'stats' }), moreTrace: set({ more: 'trace' }), moreClose: set({ more: null }),
    toolExclude: set({ probeTool: 'exclude' }), toolChoose: set({ probeTool: 'choose' }), excludeOne: function () { self._toggleHand(self._members()[0]); }, clearHand: set({ hand: [] }),
    statBurst: set({ mapStat: 'stat_burst' }), modeInterp: set({ mapMode: 'interp' }), wellSmooth1: set({ wellSmooth: 1 }), bstart25: function () { self.setState({ bpar: Object.assign({}, (self.state || {}).bpar || {}, { a: 0.25 }) }); },
    thr4: sp('detect_threshold', 4), bp5000: sp('raw_bandpass_hz', '300-5000'),
    expandRaw: set({ rView: 'raw', zoom: 'raw', more: null, picker: null }), back: set({ zoom: null }), zx5: function () { self.setState({ tw: null }); self._twZoom(1 / 5); }, fit: function () { self._twFit(); },
    recMenu: set({ recMenu: true }), recTrains: set({ trec: 1, sub: 0, epage: 0, recMenu: false }), wfMenu: set({ wfMenu: true }), wfFull: set({ workflow: 'full', wfMenu: false }),
    tourList: set({ page: 'tours' }), apply: function () { self._apply(); },
    regOpenProbe: set({ regOpen: 'probe' }), regClose: set({ regOpen: null }), zpOpen: set({ zpick: true }), regOpenZoom: set({ regOpen: 'zoom' }), zpClose: set({ zpick: false, regOpen: null }),
    tnStart12: function () { self._tnType('start', '12.6 s'); }, tnShift: function () { self._tnH().key({ key: 'ArrowRight', preventDefault: function () {} }); }
  };
}
_tourOk() {                              // the predicates: a step is done when its predicate holds
  var self = this, S = function () { return self.state || {}; }, R = function (v) { return (self._R || {})[v]; };
  var ready = function (layer, mode, kind, preset) { return function () { return S().tstart === layer + ':' + kind + ':' + preset && self._bankK() === 'synth' && self._layer() === layer && self._mode() === mode && self._kind() === kind && !S().ed && !self._explainOn() && self._presetK() === preset; }; };
  var landed = function () { var w = self._want(); return self._views().every(function (v) { return R(v) && R(v).key === w[v]; }) && !(self._job || {}).preview; };
  var C = function () { return self._rec().coords; };
  return {
    scenarioReady: function () { return ready('standard', 'loaded', 'raw', 'Traces')() && !self._preDone(); }, glanceReady: ready('standard', 'loaded', 'raw', 'Traces'), pagesReady: ready('standard', 'loaded', 'trains', 'Traces'),
    panelsReady: ready('standard', 'loaded', 'trains', 'Everything'), prepReady: ready('author', 'preparing', 'raw', 'Traces'), settingsReady: ready('standard', 'loaded', 'raw', 'Traces'), expandReady: ready('standard', 'loaded', 'raw', 'Traces'),
    preDone: function () { return self._preDone() && landed(); }, viewsLanded: landed, rasterView: function () { return self._rView() === 'raster' && landed(); }, rawView: function () { return self._rView() === 'raw'; },
    ratesDone: function () { return self._anDone('rates') && landed(); }, burstsDone: function () { return self._ovExists('bursts') && landed(); }, statsDone: function () { return self._anDone('stats') && landed(); }, histDone: function () { return self._anDone('hist') && landed(); },
    pickOpen: function () { return S().picker === 'raster'; }, pickClosed: function () { return !S().picker; },
    pickRect: function () { var ch = self._chosen(); return ch.length === 12 && ch.every(function (e) { return C()[e][0] >= 3 && C()[e][0] <= 6 && C()[e][1] >= 3 && C()[e][1] <= 5; }); },
    pickSub2: function () { var m = self._part().subs[1]; return !!m && self._chosen().length === m.members.length && m.members.every(function (e) { return self._chosen().indexOf(e) >= 0; }); }, pickAll: function () { return self._pickS().mode === 'all'; },
    stageFiltered: function () { return self._rView() === 'raw' && self._stage() === 'filtered' && landed(); }, stageReferenced: function () { return self._stage() === 'referenced'; },
    ovSpikesOff: function () { return !self._ovOn('spikes'); }, ovSpikesOn: function () { return self._ovOn('spikes'); }, showWinOn: function () { return self._showWin(); },
    setOpen: function () { return !!S().setMenu; }, setClosed: function () { return !S().setMenu; }, isExpert: function () { return self._layer() === 'expert'; }, isStandard: function () { return self._layer() === 'standard'; },
    explainOn: function () { return self._explainOn(); }, explainOff: function () { return !self._explainOn(); }, isPaused: function () { return self._paused(); }, notPaused: function () { return !self._paused(); }, palOlive: function () { return self._pal() === 'olive'; }, palRose: function () { return self._pal() === 'rose'; },
    rmPrepClosed: function () { return !self._rm().prep; }, rmPrepOpen: function () { return self._rm().prep; }, rmCollapsed: function () { return !self._rm().open; }, rmOpen: function () { return self._rm().open; }, wellShown: function () { return self._vis().indexOf('well') >= 0; },
    presetSummaries: function () { return self._presetK() === 'Summaries'; }, presetEverything: function () { return self._presetK() === 'Everything'; },
    pageMeta: function () { return self._page() === 'meta'; }, pageState: function () { return self._page() === 'state'; }, pageSettings: function () { return self._page() === 'settings'; }, pageComply: function () { return self._page() === 'comply'; }, pageArrange: function () { return self._page() === 'arrange'; }, pageClosed: function () { return !self._page(); }, metaGain: function () { return S().metaQ === 'gain'; },
    moreRaster: function () { return S().more === 'raster'; }, moreProbe: function () { return S().more === 'probe'; }, moreMap: function () { return S().more === 'map'; }, moreStats: function () { return S().more === 'stats'; }, moreTrace: function () { return S().more === 'trace'; }, moreClosed: function () { return !S().more; },
    toolExclude: function () { return S().probeTool === 'exclude'; }, toolChoose: function () { return S().probeTool !== 'exclude'; }, excludeOne: function () { return self._hand().length === 1; }, clearHand: function () { return self._hand().length === 0; },
    statBurst: function () { return self._stat().id === 'stat_burst'; }, modeInterp: function () { return self._mapMode() === 'interp'; }, wellSmooth1: function () { return self._wellSmooth() === 1; }, bstart25: function () { return self._burstPar().a === 0.25; },
    thr4: function () { return self._cfg().detection.detect_threshold === 4; }, bp5000: function () { return self._prop().bp === '300-5000'; }, preStale: function () { return self._preStale(); },
    zoomRaw: function () { return self._zoomP() === 'raw'; }, notZoom: function () { return !self._zoomP(); }, zx5: function () { var w = self._tw(); return Math.abs(w.l * 5 - self._span().len) < 1e-9; }, fitted: function () { return self._tw().fit; },
    recMenu: function () { return !!S().recMenu; }, recTrains: function () { return self._kind() === 'trains'; }, wfMenu: function () { return !!S().wfMenu; }, wfFull: function () { return self._wf() === 'full' && !S().wfMenu; },
    regOpenProbe: function () { return S().regOpen === 'probe'; }, regClosed: function () { return !S().regOpen; }, zpOpen: function () { return !!S().zpick; }, regOpenZoom: function () { return S().regOpen === 'zoom'; }, zpClosed: function () { return !S().zpick; },
    tnStart12: function () { return Math.abs(self._tw().a - 12.6) < 1e-9; }, tnShifted: function () { return self._tw().a > 12.6 + 1e-9; },
    tourList: function () { return self._page() === 'tours'; }, applied: function () { return !!self._applied && self._applied.key === self._want().whole && !(self._job || {}).apply; }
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
_num(v, d) { // R8 (round 3): a count with thin spaces between thousands; a real number with at most six significant digits, no grouping
  if (d === undefined && Number.isInteger(v)) return String(v).replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009');
  var t = d === undefined ? String(v) : v.toFixed(d), sig = t.replace(/^-/, '').replace('.', '').replace(/^0+/, '').length; return sig > 6 && isFinite(v) ? String(Number(v.toPrecision(6))) === String(v) ? String(v) : v.toPrecision(6) : t; }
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
// The configuration block: the extraction (the code's keys and order), W, and the proposed settings apart under
// "_proposed" (contract C12). The extraction object is exactly the bundle's extraction block (sbitool/schema.py
// EXTRACTION_KEYS; validate_extraction accepts it). No code reads the block as a whole today: the project file
// (hpc/pipeline/config.py) has no key for it, and the one call that would take it is proposed. "_proposed" follows
// the project file's convention for notes (load_config drops a key that starts with "_", refuses one like "proposed").
_block() {
  var P = this._core().P, c = this._cfg(), o = {}, kind = this._kind(), pr = this._prop();
  P.EXTRACTION_KEYS.forEach(function (k) { if (k === 'detection') { if (kind === 'trains') o.detection = null; else { var d = {}; P.DETECTION_KEYS.forEach(function (q) { d[q] = c.detection[q]; }); o.detection = d; } } else o[k] = c[k]; });
  return { extraction: o, W: this._W(), _proposed: { raw_bandpass_hz: kind === 'raw' ? this._bp() : null, raw_reference: kind === 'raw' && pr.ref !== 'none' ? pr.ref : null, mfr_max_hz: pr.mfrMax } };
}
_compliance() { var c = this._cfg(); return this._core().B.compliance(c, this._W(), this._bank().sidecar, '<the configuration>'); }
// ------------------------------------------------------------------ the values the markup reads
// G9: the electrodes' statuses and their counts: analysed, excluded by hand, below the rate threshold, above the
// upper one (proposed; only when it is set). An electrode has one status, in that order of precedence.
_statusOf(e) { var c = this._cfg(), mfr = this._mfr(), mx = this._prop().mfrMax; if (this._hand().indexOf(e) >= 0) return 'hand';
  if (mfr[e] < c.mfr_threshold_hz) return 'below'; if (mx !== null && mfr[e] > mx) return 'above'; return 'ok'; }
_statusCounts() { var self = this, n = { ok: 0, hand: 0, below: 0, above: 0 }; this._rec().ids.forEach(function (e) { n[self._statusOf(e)]++; }); return n; }
// The one-row legend: a small mark per status (the outline's colour AND style) with its count and its word.
_legendItems(n) { var mx = this._prop().mfrMax, L = [{ key: 'ok', word: 'analysed', col: 'var(--ok)', dash: '', cross: '' }, { key: 'hand', word: 'excluded', col: 'var(--flag)', dash: '', cross: 'M3 13L13 3' },
    { key: 'below', word: 'below threshold', col: 'var(--muted)', dash: '3 2', cross: '' }];
  if (mx !== null) L.push({ key: 'above', word: 'above threshold', col: 'var(--accent3)', dash: '1 2', cross: '' });
  return L.map(function (q) { return Object.assign(q, { label: n[q.key] + ' ' + q.word, tour: 'legend-' + q.key, thick: false, sw: 1.4 }); }); }
// The box plots (A7): one per statistic computed, over the electrodes counted (C8).
_STATS7() { var self = this; return this._STATS().filter(function (q) { return q.key && self._famOn(q); }); }
_boxes() { var R = (this._R || {}).stats, self = this, B = this._core().B; if (!R || R.key !== this._want().stats || !this._anDone('stats') || !this._STATS7().length) return null;
  var ids = this._rec().ids.filter(function (e) { return self._statusOf(e) === 'ok'; }), sp = this._span(), open = this._recMeta().name;
  var sets = this._cmpList().map(function (nm) { if (nm === open) return { rec: nm, ids: ids, per: R.data.per, of: self._rec().ids.length, t0: sp.t0, t1: sp.t0 + sp.len };
    var O = self._otherStats(nm); return O ? { rec: nm, ids: O.ids, per: O.per, of: O.of, t0: O.t0, t1: O.t1 } : null; }).filter(Boolean);
  return this._STATS7().map(function (st) {
    var rows = sets.map(function (S) { var pts = []; S.ids.forEach(function (e) { var x = S.per[e] ? S.per[e][st.key] : null; if (x !== null && x !== undefined && isFinite(x)) pts.push({ e: e, v: x }); });
      return { rec: S.rec, pts: pts, box: B.boxStats(pts.map(function (q) { return q.v; })), n: pts.length, of: S.of, t0: S.t0, t1: S.t1 }; });
    return { st: st, name: self._explain(st.id, self._layer()).name, box: rows[0].box, rows: rows }; }); }
// V6 (D-223): the dots of the box plots (state statsPoints: all | beyond) and Compare (state statsCompare: recording
// names; the open one always). The recordings offered: the open one and the folder's spike-train recordings (their
// statistics are computed here from the trains as given; a voltage recording's need its detection: open it).
_statsPoints() { return (this.state || {}).statsPoints === 'beyond' ? 'beyond' : 'all'; }
_cmpAvail() { var open = this._recMeta().name; return this._recs().filter(function (r) { return r.name === open || r.kind === 'trains'; }).map(function (r) { return r.name; }); }
_cmpList() { var open = this._recMeta().name, A = this._cmpAvail(), L = (this.state || {}).statsCompare || []; return A.filter(function (nm) { return nm === open || L.indexOf(nm) >= 0; }); }
// S4 (round 6): another recording's statistics over the SAME span as the open one, clipped to its own length:
// [t0, min(t1, T_r)); a recording shorter than t0 is left out (null here, named as left out in the spans line). Every
// electrode, at the shared burst thresholds; counted: its rate over the whole recording within the rate thresholds.
_otherStats(name) { var m = this._recs().filter(function (r) { return r.name === name; })[0]; if (!m || m.kind !== 'trains') return null;
  var P = this._core().P, B = this._core().B, D = P.DEFAULTS, sp = this._span(), c = this._cfg(), mx = this._prop().mfrMax, t0 = sp.t0, t1 = Math.min(sp.t0 + sp.len, m.T);
  if (!(t1 > t0)) return null;
  var key = JSON.stringify([name, m.seed, m.T, t0, t1, c.mfr_threshold_hz, mx, this._burstPar()]), self = this; this._OS = this._OS || {}; if (this._OS[key]) return this._OS[key];
  var rec = P.recording(D.fs_raw_hz, D.grid_width, D.index_base, m.T, m.seed), rates = P.rates(rec), per = {};
  rec.ids.forEach(function (e) { var st = B.statsOf(rec.spikes[e], rec.fs, t0, t1, self._burstPar()); delete st.times; per[e] = st; });
  var ids = rec.ids.filter(function (e) { return rates[e] >= c.mfr_threshold_hz && (mx === null || rates[e] <= mx); });
  this._OS[key] = { rec: name, per: per, ids: ids, of: rec.ids.length, t0: t0, t1: t1 }; return this._OS[key]; }
// the recordings of a comparison left out: shorter than the span's start
_cmpLeftOut() { var sp = this._span(), self = this, open = this._recMeta().name; return this._cmpList().filter(function (nm) { if (nm === open) return false; var m = self._recs().filter(function (r) { return r.name === nm; })[0]; return m && m.T <= sp.t0; }); }
_statsHit(ev) { var g = (this._geo || {}).stats, el = ev && ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 };
  if (!g) return null; var x = (ev.clientX || 0) - r.left, y = (ev.clientY || 0) - r.top + (g.off || 0), i = -1; (g.ys || []).forEach(function (y1, k) { if (y >= y1 && y < y1 + g.hs[k]) i = k; }); if (i < 0 || i >= g.n) return null; return { i: i, x: Math.round(x), y: Math.round(y) }; }
_statsHoverText(h) { var Bx = this._boxes(); if (!h || !Bx || !Bx[h.i] || !Bx[h.i].box) return ''; var b = Bx[h.i].box, st = Bx[h.i].st, f = this._fmtStat.bind(this, st);
  return Bx[h.i].name + ' · n ' + b.n + ' · ' + f(b.whislo) + ' | ' + f(b.q1) + ' | ' + f(b.med) + ' | ' + f(b.q3) + ' | ' + f(b.whishi); }
_labels() { if (!this._LB) this._LB = /*LABELS*/; return this._LB; }
_pretty(k) { return this._prettyU(k).name; }
// a key that shared/meta_labels.json does not hold, made readable: its last part, without get_ and underscores; len(x)
// read as "Number of x"; a unit suffix (_hz, _s, _ms, _um) taken off the name and given as the unit; fs as sampling rate
_prettyU(k) { var t = String(k).replace(/\s*\((distinct|first, last)\)$/, ''), m = /\[['"]?([^'"\]]+)['"]?\]\s*$/.exec(t), pre = '', unit;
  var L0 = /^len\((.*)\)$/.exec(t); if (L0) { pre = 'Number of '; t = L0[1] === 'spikes' ? 'spike_trains' : L0[1]; }
  if (m) t = m[1]; else { t = t.replace(/\([^()]*\)/g, ''); t = t.split('.').filter(Boolean).pop() || t; }
  var U = /_(hz|s|ms|um)$/.exec(t); if (U) { unit = { hz: 'Hz', s: 's', ms: 'ms', um: 'µm' }[U[1]]; t = t.slice(0, -U[0].length); }
  var w = t.replace(/^get_/, '').split('_').filter(Boolean), raw = w.indexOf('raw');
  if (w[0] === 'n' || w[0] === 'num') { pre = pre || 'Number of '; w = w.slice(1); }
  w = w.map(function (x) { return x === 'fs' ? 'sampling rate' : x === 'dtype' ? 'number format' : x; }); if (raw > 0) { w.splice(raw, 1); w.unshift('raw'); }
  t = w.join(' ').trim(); t = pre ? pre + t.toLowerCase() : t; return { name: t.charAt(0).toUpperCase() + t.slice(1), unit: unit }; }
// the plain name of a library key: as listed, or listed without its segment argument or its "(distinct)" note, else prettified
_plainOf(k) { var I = this._labels().items, n = String(k).replace(/\(segment_index=0\)/, '()').replace(/\s*\((distinct|first, last)\)$/, '');
  var hit = I[k] || I[n]; if (!hit && /^get_probe\(\)\.annotations\[/.test(n)) return { name: this._pretty(n) };
  return hit ? { name: hit.name + (n !== k && /first, last/.test(k) ? ' (first, last)' : ''), unit: hit.unit } : this._prettyU(k); }
// G4b: a dumped value (as Python prints it) read plainly at the guided and standard layers. _pyLit reads the Python
// literal (None, True/False, numbers, quoted strings, dtype('x'), lists, tuples, dicts); _pv writes it as a person would.
_pyLit(raw) { var s = String(raw), i = 0;
  var ws = function () { while (i < s.length && /\s/.test(s[i])) i++; };
  var val = function () { ws(); var c = s[i], m;
    if (c === '[' || c === '(') { var close = c === '[' ? ']' : ')', out = []; i++; ws(); if (s[i] === close) { i++; return c === '(' ? { tuple: out } : out; }
      for (;;) { out.push(val()); ws(); if (s[i] === ',') { i++; ws(); if (s[i] === close) { i++; break; } continue; } if (s[i] === close) { i++; break; } throw new Error('list'); }
      return c === '(' ? { tuple: out } : out; }
    if (c === '{') { var o = { dict: [] }; i++; ws(); if (s[i] === '}') { i++; return o; }
      for (;;) { var k = val(); ws(); if (s[i] !== ':') throw new Error('dict'); i++; var v = val(); o.dict.push([k, v]); ws(); if (s[i] === ',') { i++; ws(); if (s[i] === '}') { i++; break; } continue; } if (s[i] === '}') { i++; break; } throw new Error('dict'); }
      return o; }
    if (c === "'" || c === '"') { var q = c, t = ''; i++; while (i < s.length && s[i] !== q) { if (s[i] === '\\') { i++; t += s[i] === 'n' ? '\n' : s[i]; } else t += s[i]; i++; } i++; return t; }
    if ((m = /^dtype\('([^']*)'\)/.exec(s.slice(i)))) { i += m[0].length; return { dtype: m[1] }; }
    if ((m = /^(None|True|False)\b/.exec(s.slice(i)))) { i += m[0].length; return m[1] === 'None' ? null : m[1] === 'True'; }
    if ((m = /^-?(\d+\.?\d*(e[-+]?\d+)?|\.\d+)/i.exec(s.slice(i)))) { i += m[0].length; return /[.e]/i.test(m[0]) ? { f: Number(m[0]) } : Number(m[0]); }
    throw new Error('value at ' + i); };
  var v = val(); ws(); if (i !== s.length) throw new Error('trailing'); return v; }
_pv(key, raw) { var THIN = ' ', DT = { '<f4': 'float32', '<f8': 'float64', '<f2': 'float16', '<i2': 'int16', '<i4': 'int32', '<i8': 'int64', '<u2': 'uint16', '<u4': 'uint32', '|u1': 'uint8', '|i1': 'int8' }, m;
  var num = function (x) { if (typeof x === 'number') { var a = String(Math.abs(x)); if (Math.abs(x) >= 1000) a = a.replace(/\B(?=(\d{3})+(?!\d))/g, THIN); return (x < 0 ? '-' : '') + a; }
    var y = x.f; return Number(y.toPrecision(6)) === y ? String(y) : y.toPrecision(6); };
  var isPath = function (v) { return typeof v === 'string' && (v.charAt(0) === '/' || v.indexOf('<sbitool>') === 0) && v.indexOf('/') >= 0; };
  var scalar = function (v) { if (v === null) return '—'; if (v === true) return 'yes'; if (v === false) return 'no'; if (typeof v === 'number' || (v && typeof v.f === 'number')) return num(v);
    if (v && v.dtype !== undefined) return v.dtype; if (typeof v === 'string') return DT[v] || (/^<U/.test(v) ? 'text' : v); return null; };
  var inner = function (x) { var s1 = scalar(x); if (s1 !== null) return s1; var L = Array.isArray(x) ? x : x && x.tuple;
    if (L) { if (!L.length) return '—'; if (L.length <= 4 && L.every(function (y) { return scalar(y) !== null; })) return L.map(scalar).join(', ');
      if (L.every(function (y) { return Array.isArray(y) || (y && y.tuple); })) return num(L.length) + ' points'; return num(L.length) + ' values'; }
    if (x && x.dict) return x.dict.length ? num(x.dict.length) + ' entries' : '—'; throw new Error('value'); };
  raw = String(raw);
  if ((m = /^ndarray, shape \((\d+),\), dtype (\S+)$/.exec(raw))) return { t: num(Number(m[1])) + (/times/.test(key) ? ' times' : ' values') };
  if ((m = /^list of (\d+) \(list of (\d+) /.exec(raw))) return { t: m[1] + ' lists of ' + m[2] + ' values' };
  if ((m = /^dict of (\d+) keys$/.exec(raw))) return { t: num(Number(m[1])) + ' entries' };
  if ((m = /^\[dict of (\d+) keys\]$/.exec(raw))) return { t: '1 entry of ' + m[1] + ' fields' };
  var v = this._pyLit(raw);
  if (isPath(v)) return { path: v }; if (Array.isArray(v) && v.length === 1 && isPath(v[0])) return { path: v[0] };
  if (v && v.dict && v.dict.length) return { rows: v.dict.map(function (kv) { return [String(kv[0]), inner(kv[1])]; }) };
  if (v && v.tuple && /shape/.test(key) && v.tuple.length) return { t: v.tuple.map(scalar).join(' × ') };
  return { t: inner(v) }; }
// R5: a step's argument as a row: its plain name (the step's own table, else the provenance's kwargs.<key>, else the
// fallback); at the standard layer its value read plainly (G4b), at the expert and author layers as Python prints it
_argRow(a, PL, libOn) { var I = this._labels().items, hit = PL[a.key] ? { name: PL[a.key] } : I['kwargs.' + a.key] || null, P0 = hit ? { name: hit.name, unit: hit.unit } : this._prettyU(a.key);
  var row = { key: a.key, raw: a.value, name: P0.name, lib: libOn, libName: a.key, fallback: !hit, isPath: false, pathHead: '', pathTail: '', pathFull: '', hasRows: false, rows: [] };
  if (libOn) { row.value = a.value; return row; }
  var pv = this._pv(a.key, a.value); if (pv.path) { row.value = ''; row.isPath = true; return Object.assign(row, this._pathParts(pv.path)); }
  if (pv.rows) { var self = this; row.value = ''; row.hasRows = true; row.rows = pv.rows.map(function (r) { var nm = self._subName(r[0]); return { name: nm, value: r[1], isPath: false, notPath: true, pathHead: '', pathTail: '', pathFull: '' }; }); return row; }
  row.value = pv.t + (P0.unit && /^-?[0-9][0-9. ]*$/.test(pv.t) ? ' ' + P0.unit : ''); return row; }
// R7: the plain name of a key inside a dictionary value (shared/meta_labels.json "subkeys"), else the fallback
_subName(k) { var S = this._labels().subkeys || {}; return S[k] && k !== '_note' ? S[k] : this._prettyU(k).name; }
// a path cut in its middle when it does not fit: the head shrinks (with an ellipsis), the last two parts stay
_pathParts(p) { var parts = String(p).split('/'), n = parts[parts.length - 1] === '' ? 3 : 2, tail = parts.slice(-n).join('/'), head = String(p).slice(0, String(p).length - tail.length);
  return { pathHead: head, pathTail: tail, pathFull: String(p) }; }
// R7: does shared/meta_labels.json name this key (looked up as listed, or with '(segment_index=0)' as '()', or without its note)?
_labelled(k) { var I = this._labels().items, n = String(k).replace(/\(segment_index=0\)/, '()'), n2 = n.replace(/\s*\((distinct|first, last)\)$/, ''); return !!(I[k] || I[n] || I[n2]); }
// R6 (round 4) in the expanded raw view: SpikeInterface's rule on the electrodes chosen (lines at most 64, else a map),
// or the user's choice (state rawMode: auto | line | map)
_traceMode() { var n = this._chosen().length, ch = (this.state || {}).rawMode || 'auto'; return { n: n, choice: ch, mode: this._core().B.traceMode(n, ch) }; }
// the map's colour range -c .. +c: c = detect_threshold x the mean noise level over the chosen electrodes computed so far,
// the mean detection threshold (a peak that crosses its threshold reaches the pole's colour)
_rawMapC() { var self = this, rk = this._rawKey(), E = this._E || {}, th = this._chosen().map(function (e) { return E[rk + '|' + e]; }).filter(Boolean).map(function (x) { return x.thr; });
  return th.length ? th.reduce(function (t, x) { return t + x; }, 0) / th.length : null; }
// the caption's height: its lines at the panel's width (Lato 10.5 px, about 5.4 px a character), 13 px each, plus padding
_capH(w, span) { var inner = Math.max(60, w - 2 * this._GEO().pad - 2 - 16);
  // the lines the caption takes: its words packed at about 6 px a character (Lato 10.5 px, generous); the spans line packed by
  // its items (a number never parts from its unit, S2), about 7 px a character (the monospace face, generous)
  var pack = function (items, cw, sep) { var L = 1, x = 0; items.forEach(function (t) { var wd = t.length * cw; if (x && x + sep + wd > inner) { L++; x = wd; } else x += (x ? sep : 0) + wd; }); return L; };
  var L = pack('box: quartiles · line: median · whiskers: 1.5 IQR · dots: electrodes'.split(' '), 6.0, 3) + (span ? pack(span.split(' ').filter(Boolean), 7.0, 7.0) : 0); return 13 * L + 9; }
// the box plots' least height: per statistic its name's lines (13 px; Lato 11 px about 6 px a character), 2 px, and a
// row of 13 px per recording compared; when the panel is shorter, its drawing scrolls (V6: nothing is cut)
_statsNeed(w, k) { var self = this, inner = Math.max(60, w - 2 * this._GEO().pad - 2 - 12); return 8 + this._STATS7().reduce(function (t, st) { var nm = self._explain(st.id, self._layer()).name + (st.unit ? ' [' + st.unit + ']' : ''); return t + 13 * Math.max(1, Math.ceil(nm.length * 6 / inner)) + 6 + 22 * k; }, 0); }
_font() { var s = this.state || {}, f = s.font || this.props.font || 'Lato'; return f === 'Lora' ? 'Lora' : 'Lato'; }
// The centre measured (G7: the panels' heights depend on the real width); re-laid out when it changes.
_centreCb() { var self = this; if (this._ccb) return this._ccb;
  this._ccb = function (el) { if (self._cro) { self._cro.disconnect(); self._cro = null; } if (!el || typeof window === 'undefined' || !window.ResizeObserver) return;
    var m = function () { var r = el.getBoundingClientRect(), o = self._cmeas; if (!o || Math.abs(o.w - r.width) > 0.5 || Math.abs(o.h - r.height) > 0.5) { self._cmeas = { w: r.width, h: r.height }; self._bump(); } };
    self._cro = new ResizeObserver(m); self._cro.observe(el); m(); }; return this._ccb; }
_wellSmooth() { var v = (this.state || {}).wellSmooth; return v === undefined || v === null ? null : Math.max(0.3, Math.min(3, +v)); }
// the overlays' legend's lines at a panel's width (Lato 11.5 px, about 6.4 px a character, a 30-px button each)
_ovRows(L, w) { var rows = 1, x = 8, inner = w - 16; L.forEach(function (q) { var wd = 26 + q.label.length * 6.4 + 14; if (x > 8 && x + wd > inner) { rows++; x = 8 + wd; } else x += wd; }); return rows; }
// D-232 V2.5: the gestures on a probe (the picker's popover 'ppick' and the probe window 'probe'), one selection for the
// page: a click toggles an electrode; a press and drag selects the electrodes inside the rectangle (Shift adds them,
// Alt removes them, else they replace the selection); the arrows move over the electrodes and Space toggles. In the
// probe window the tool "Excludes" makes a click exclude instead (the workbench's).
_pHit(view, ev) { var g = (this._geo || {})[view], el = ev && ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 };
  if (!g) return null; var c = Math.floor(((ev.clientX || 0) - r.left - g.x0) / g.cs), rr = Math.floor(((ev.clientY || 0) - r.top - g.y0) / g.cs), rec = this._rec(), hit = null;
  if (c < 0 || rr < 0 || c >= g.P || rr >= g.P) return null; rec.ids.forEach(function (e) { if (rec.coords[e][0] === rr && rec.coords[e][1] === c) hit = e; }); return hit; }
// ------------------------------------------------------------------ D-236 V5.4: the time navigator of the expanded view
// A strip of the WHOLE recording (its time axis; the activity profile the frame already has: the overview's per-second
// summary), the preview span on it (the time view stays inside it: the detection runs on the span), and the selection
// window, which IS the range shown above (state tw). Drag the window to move it, an edge to resize it, the empty strip
// to draw a new one; the wheel zooms about the pointer; a double click fits the span; the ends can be typed; keys on
// the window. The limits (inside the span; at least the old control's 5 ms, 20 ms for spike trains) are stated when hit.
_tnApply(a, l, what) { var sp = this._span(), c = this._twClamp(a, l), min = this._twMin(), hit = null;
  if (l < Math.min(min, sp.len) - 1e-12) hit = 'At least ' + (min * 1000) + ' ms'; else if (l > sp.len + 1e-12) hit = 'At most the preview span, ' + this._num(sp.len, 1) + ' s';
  else if (Math.abs(c.a - a) > 1e-9) hit = 'Inside the preview span ' + this._num(sp.t0, 1) + '–' + this._num(sp.t0 + sp.len, 1) + ' s';
  this.setState({ tw: c, tnMsg: hit, tnDraft: null }); return { c: c, hit: hit }; }
_tnTime(ev) { var el = this._tnEl || (ev && ev.currentTarget), r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, width: 600 }, T = this._rec().T_rec;
  return { t: Math.max(0, Math.min(T, ((ev.clientX || 0) - r.left) / Math.max(1, r.width) * T)), px: (ev.clientX || 0) - r.left, w: Math.max(1, r.width), T: T }; }
_tnH() { var self = this; if (this._TNH) return this._TNH;
  var H = { down: function (ev) { var q = self._tnTime(ev), w = self._tw(), x0 = w.a / q.T * q.w, x1 = (w.a + w.l) / q.T * q.w, mode = Math.abs(q.px - x0) <= 7 ? 'l' : Math.abs(q.px - x1) <= 7 ? 'r' : q.px > x0 && q.px < x1 ? 'move' : 'new';
      if (ev && ev.preventDefault) ev.preventDefault(); self._tnd = { mode: mode, t0: q.t, a: w.a, l: w.l, moved: false }; self.setState({ tnDrag: mode }); },
    move: function (ev) { var q = self._tnTime(ev), d = self._tnd; if (!d) { var w2 = self._tw(), x0 = w2.a / q.T * q.w, x1 = (w2.a + w2.l) / q.T * q.w, zone = Math.abs(q.px - x0) <= 7 || Math.abs(q.px - x1) <= 7 ? 'edge' : q.px > x0 && q.px < x1 ? 'move' : 'new';
        var hv = (self.state || {}).tnHover; if (!hv || Math.abs(hv.t - q.t) > q.T / q.w * 0.5 || hv.zone !== zone) self.setState({ tnHover: { t: q.t, zone: zone } }); return; }
      var dt = q.t - d.t0; if (Math.abs(dt) > q.T / q.w * 2) d.moved = true; if (!d.moved) return;
      var mn = Math.min(self._twMin(), self._span().len);
      if (d.mode === 'move') self._tnApply(d.a + dt, d.l); else if (d.mode === 'l') { if (d.l - dt < mn) self._tnApply(d.a + d.l - mn, d.l - dt); else self._tnApply(d.a + dt, d.l - dt); }   // the right edge stays where it is
      else if (d.mode === 'r') self._tnApply(d.a, d.l + dt); else self._tnApply(Math.min(d.t0, q.t), Math.abs(q.t - d.t0)); },
    up: function (ev) { var d = self._tnd; self._tnd = null; if (!d) return; self.setState({ tnDrag: null }); if (!d.moved && d.mode === 'new') { var q = self._tnTime(ev); self._tnApply(q.t - d.l / 2, d.l); } },   // a click on the empty strip centres the window there
    leave: function () { if (!self._tnd && (self.state || {}).tnHover) self.setState({ tnHover: null }); },
    dbl: function () { self._tnd = null; self.setState({ tw: null, tnMsg: null, tnDrag: null }); },
    wheel: function (ev) { if (ev.preventDefault) ev.preventDefault(); var q = self._tnTime(ev), w = self._tw(), u = ev.deltaMode === 1 ? 3 : ev.deltaMode === 2 ? 1 : 100, f = Math.pow(1.25, (ev.deltaY || 0) / u), l = w.l * f;
      self._tnApply(q.t - (q.t - w.a) * l / w.l, l); },
    key: function (ev) { var k = ev && ev.key, w = self._tw(), sp = self._span(), st = 0.1 * w.l, hit = true;
      if (k === 'ArrowLeft' || k === 'ArrowRight') { var sg = k === 'ArrowLeft' ? -1 : 1; if (ev.shiftKey) self._tnApply(w.a, w.l + sg * st); else self._tnApply(w.a + sg * st, w.l); }
      else if (k === 'Home') self._tnApply(sp.t0, w.l); else if (k === 'End') self._tnApply(sp.t0 + sp.len - w.l, w.l); else hit = false;
      if (hit && ev.preventDefault) ev.preventDefault(); } };
  this._TNH = H; return H; }
_tnRef() { var self = this; if (!this._TNR) this._TNR = function (el) { if (self._tnEl && self._tnEl.removeEventListener) self._tnEl.removeEventListener('wheel', self._tnH().wheel); self._tnEl = el || null; if (el && el.addEventListener) el.addEventListener('wheel', self._tnH().wheel, { passive: false }); }; return this._TNR; }
// a typed time: "12.5", "12.5 s" or "12500 ms"; null when it is not one
_parseT(txt) { var m = /^\s*(-?\d*\.?\d+)\s*(ms|s)?\s*$/.exec(String(txt == null ? '' : txt)); if (!m) return null; var v = parseFloat(m[1]); return m[2] === 'ms' ? v / 1000 : v; }
_tnType(which, txt) { var t = this._parseT(txt), w = this._tw(); if (t === null) { this.setState({ tnMsg: 'Type a time in s or ms, as 12.5 s', tnDraft: null }); return; }
  if (which === 'start') this._tnApply(t, w.a + w.l - t); else this._tnApply(w.a, t - w.a); }
_tnVals() { var self = this, rec = this._rec(), T = rec.T_rec, sp = this._span(), w = this._tw(), s = this.state || {}, pct = function (t) { return Math.round(t / T * 100000) / 1000; }, f3 = function (t) { return (Math.round(t * 1000) / 1000).toFixed(3) + ' s'; }, dr = s.tnDraft || {};
  var H = this._tnH();
  return { ref: this._tnRef(), canvas: this._canvasRef('ztnav'), down: H.down, move: H.move, up: H.up, leave: H.leave, dbl: H.dbl, key: H.key,
    winL: pct(w.a), winW: Math.max(0.2, pct(w.l)), spanL: pct(sp.t0), spanW: pct(sp.len), drag: !!s.tnDrag, cursor: s.tnDrag === 'l' || s.tnDrag === 'r' || (s.tnHover && s.tnHover.zone === 'edge') ? 'ew-resize' : s.tnDrag === 'move' || (s.tnHover && s.tnHover.zone === 'move') ? 'grab' : 'crosshair',
    winCls: 'wb-tnw' + (s.tnDrag ? ' on' : ''), aria: 'The range shown, from ' + f3(w.a) + ' to ' + f3(w.a + w.l) + ', inside the preview span ' + f3(sp.t0) + ' to ' + f3(sp.t0 + sp.len) + '. Arrows move it, Shift and arrows resize it, Home and End go to the span\'s ends.',
    vmin: sp.t0, vmax: Math.round((sp.t0 + sp.len) * 1000) / 1000, vnow: Math.round(w.a * 1000) / 1000, vtext: f3(w.a) + ' to ' + f3(w.a + w.l),
    startText: dr.start !== undefined ? dr.start : f3(w.a), endText: dr.end !== undefined ? dr.end : f3(w.a + w.l), len: this._num(Math.round(w.l * 1000) / 1000) + ' s shown',
    setStart: function (e) { self.setState({ tnDraft: Object.assign({}, (self.state || {}).tnDraft || {}, { start: e && e.target ? String(e.target.value) : '' }) }); },
    setEnd: function (e) { self.setState({ tnDraft: Object.assign({}, (self.state || {}).tnDraft || {}, { end: e && e.target ? String(e.target.value) : '' }) }); },
    keyStart: function (e) { if (e && e.key === 'Enter') self._tnType('start', e.target ? e.target.value : ''); }, keyEnd: function (e) { if (e && e.key === 'Enter') self._tnType('end', e.target ? e.target.value : ''); },
    blurStart: function (e) { if (((self.state || {}).tnDraft || {}).start !== undefined) self._tnType('start', e && e.target ? e.target.value : ''); }, blurEnd: function (e) { if (((self.state || {}).tnDraft || {}).end !== undefined) self._tnType('end', e && e.target ? e.target.value : ''); },
    hoverOn: !!s.tnHover && !s.tnDrag, hoverText: s.tnHover ? f3(s.tnHover.t) : '', hoverL: s.tnHover ? pct(s.tnHover.t) : 0,
    msg: s.tnMsg || '', hasMsg: !!s.tnMsg, limits: 'at least ' + (this._twMin() * 1000) + ' ms, inside the preview span', fit: function () { self.setState({ tw: null, tnMsg: null }); }, fitOn: w.fit };
}
// V5.1: the hover and focus text of the electrode under the pointer or under the keyboard's focus, on a probe drawing
_tipOf(view) { var ph = (this.state || {}).ph; if (!ph || ph.view !== view || !this._rec().coords[ph.e]) return { on: false, text: '', x: 0, y: 0 };
  var g = (this._geo || {})[view], C = this._rec().coords[ph.e], x = ph.focus && g ? g.x0 + (C[1] + 1) * g.cs : ph.x + 12, y = ph.focus && g ? g.y0 + C[0] * g.cs - 22 : ph.y + 14;
  return { on: true, text: this._elecText(ph.e), x: Math.max(0, Math.round(x)), y: Math.max(0, Math.round(y)) }; }
_pg(view) { var self = this; this._PG = this._PG || {}; if (this._PG[view]) return this._PG[view];
  var C = function () { return self._rec().coords; };
  var H = { down: function (ev) { var e = self._pHit(view, ev); if (e === null) return; if (ev && ev.preventDefault) ev.preventDefault();
      self._pd = { view: view, e0: e, e1: e, how: ev && ev.shiftKey ? 'add' : ev && ev.altKey ? 'remove' : 'set' }; var c = C()[e]; self.setState({ pdrag: { view: view, r0: c[0], c0: c[1], r1: c[0], c1: c[1] } }); },
    move: function (ev) { var d = self._pd; if (!d || d.view !== view) { var eh = self._pHit(view, ev), ph = (self.state || {}).ph, el = ev && ev.currentTarget, rr = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 };   // V5.1: the hover text
        if (eh === null) { if (ph && ph.view === view) self.setState({ ph: null }); return; }
        if (!ph || ph.e !== eh || ph.view !== view) self.setState({ ph: { view: view, e: eh, x: Math.round((ev.clientX || 0) - rr.left), y: Math.round((ev.clientY || 0) - rr.top) } }); return; }
      var e = self._pHit(view, ev); if (e === null || e === d.e1) return; d.e1 = e; var a = C()[d.e0], b = C()[e]; self.setState({ pdrag: { view: view, r0: a[0], c0: a[1], r1: b[0], c1: b[1] } }); },
    up: function () { var d = self._pd; self._pd = null; if (!d || d.view !== view) return;
      if (d.e1 !== d.e0) self._pickBox(d.e0, d.e1, d.how);
      else if (view === 'probe' && (self.state || {}).probeTool === 'exclude') self._toggleHand(d.e0);
      else self._pickToggle(d.e0);
      self.setState({ pdrag: null, pf: d.e0 }); },
    leave: function () { if (self._pd && self._pd.view === view) { self._pd = null; self.setState({ pdrag: null }); } var ph = (self.state || {}).ph; if (ph && ph.view === view && !ph.focus) self.setState({ ph: null }); },
    key: function (ev) { var k = ev && ev.key, ids = self._allIds(), CC = C(), s0 = self.state || {}, f = s0.pf !== undefined && s0.pf !== null && CC[s0.pf] ? s0.pf : ids[0], mv = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[k];
      if (mv) { if (ev.preventDefault) ev.preventDefault(); var nx = ids.filter(function (e) { return CC[e][0] === CC[f][0] + mv[0] && CC[e][1] === CC[f][1] + mv[1]; })[0]; var nf = nx !== undefined ? nx : f; self.setState({ pf: nf, ph: { view: view, e: nf, focus: true } }); return; }
      if (k === ' ' || k === 'Spacebar') { if (ev.preventDefault) ev.preventDefault(); if (view === 'probe' && s0.probeTool === 'exclude') self._toggleHand(f); else self._pickToggle(f); self.setState({ pf: f, ph: { view: view, e: f, focus: true } }); } } };
  H.blur = function () { var ph = (self.state || {}).ph; if (ph && ph.view === view) self.setState({ ph: null }); };
  this._PG[view] = H; return H; }
// V1: the settings menu opens and closes (state key setMenu); on closing, by any route, the focus returns to the gear
_setMenu(on) { this._focusAfter = on ? 'menu' : 'gear'; this.setState({ setMenu: !!on, recMenu: false, wfMenu: false }); }
// V1: the arrows, Home and End move through the menu's items (Tab too), in the order they stand
_setKey(ev) { var k = ev && ev.key, root = this._root; if (!root || !root.querySelectorAll || ['ArrowDown', 'ArrowUp', 'Home', 'End'].indexOf(k) < 0) return;
  var L = Array.prototype.slice.call(root.querySelectorAll('#settings-menu [role^="menuitem"]')); if (!L.length) return;
  var cur = typeof document !== 'undefined' ? L.indexOf(document.activeElement) : -1, n = L.length;
  var nx = k === 'Home' ? 0 : k === 'End' ? n - 1 : k === 'ArrowDown' ? (cur + 1) % n : (cur <= 0 ? n - 1 : cur - 1);
  if (ev.preventDefault) ev.preventDefault(); if (L[nx] && L[nx].focus) L[nx].focus(); this._setFocusI = nx; }
_gearRef() { var self = this; if (!this._GR) this._GR = function (el) { self._gear = el || null; }; return this._GR; }
_focusNow() { var f = this._focusAfter; this._focusAfter = null; if (!f) return;
  if (f === 'gear' && this._gear && this._gear.focus) this._gear.focus();
  if (f === 'menu' && this._root && this._root.querySelector) { var el = this._root.querySelector('#settings-layer-' + this._layer()); if (el && el.focus) el.focus(); } }
// the first empty slot of the arrangement shown that fits a panel (D-223 V1: a wide panel only in a wide slot), or null
_freeSlot(p) { var a = this._arrNow(), n = this._nSlots(a.arr), self = this; for (var i = 1; i <= n; i++) { var k = 's' + i; if (!a.slots[k] && self._fits(a.arr, k, p)) return k; } return null; }
// an analysis run shows its window when it is not shown and a place is free (its result is never hidden)
_ensureShown(p) { if (this._vis().indexOf(p) >= 0) return; var k = this._freeSlot(p); if (k) { this._assign(k, p); return; }
  var P = this._presets(), hit = Object.keys(P).filter(function (n) { return Object.keys(P[n].slots).some(function (q) { return P[n].slots[q] === p; }); })[0]; if (hit) this._pickPreset(hit); }   // no free place: the first preset that shows it
// ------------------------------------------------------------------ small actions
_fixRange(on) { var M = this._mapCells(); if (!on || !M || M.lo === null) { this.setState({ mapRange: null }); return; } this.setState({ mapRange: { stat: M.stat.id, lo: M.lo, hi: M.hi } }); }
_copy() { var txt = JSON.stringify(this._block(), null, 2); this._copied = true;
  try { if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt); } catch (e) {}
  this.setState({ copied: Date.now() }); }
_mapHit(ev) { var g = (this._geo || {}).map, el = ev && ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 };
  if (!g) return null; var x = (ev.clientX || 0) - r.left, y = (ev.clientY || 0) - r.top, c = Math.floor((x - g.x0) / g.cs), rr = Math.floor((y - g.y0) / g.cs), rec = this._rec(), hit = null;
  if (c < 0 || rr < 0 || c >= g.P || rr >= g.P) return null; rec.ids.forEach(function (e) { if (rec.coords[e][0] === rr && rec.coords[e][1] === c) hit = e; }); return hit === null ? null : { e: hit, x: x, y: y }; }
_probeHit(ev) { var g = (this._geo || {}).probe, el = ev && ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 };
  if (!g) return null; var c = Math.floor(((ev.clientX || 0) - r.left - g.x0) / g.cs), rr = Math.floor(((ev.clientY || 0) - r.top - g.y0) / g.cs), rec = this._rec(), hit = null;
  if (c < 0 || rr < 0 || c >= g.P || rr >= g.P) return null; rec.ids.forEach(function (e) { if (rec.coords[e][0] === rr && rec.coords[e][1] === c) hit = e; }); return hit; }
_fmtStat(st, v) { if (v === null || v === undefined) return '—'; return (st.dig === 0 ? String(Math.round(v)) : this._num(v, st.dig)) + (st.unit ? '\u00a0' + st.unit : ''); }   // S2: a number and its unit never part (a no-break space)
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this.state || {}, layer = this._layer(), li = this._li(), mode = this._mode(), pal = this._pal(), edit = this._editable(), ex = this._explainOn();
  var segs = this._segs.bind(this), cfg = this._cfg(), kind = this._kind(), bank = this._bank(), bankK = this._bankK(), R = this._R || {}, J = this._job || {}, sel = s.sel || null;
  var page = this._page(), more = s.more || null, cs = this._cstate(), wf = this._wf();
  var chip = function (label, on, pick, extra) { return Object.assign({ label: label, on: on, pick: pick, bg: on ? 'var(--sel)' : 'transparent', fg: 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)', dis: false }, extra || {}); };
  // An "i" knows where it is (contract C14): in a page ("sheet"), in a panel's popover ("more"), or elsewhere ("bar":
  // the top bar, a panel's body); its explanation is shown in that place's foot, or in the card above the status bar.
  var selAt = s.selAt || 'sheet';
  var info = function (id, at) { var E = self._explain(id, layer); at = at || 'sheet'; return { id: id, at: at, aria: 'Explain ' + self._plain(E.name), on: sel === id && selAt === at, show: ex, found: E.found, go: function () { var same = sel === id && selAt === at; self.setState({ sel: same ? null : id, selAt: at }); } }; };
  var nameOf = function (id) { return self._explain(id, layer).name; };
  var numOf = function (e) { var x = Number(e && e.target ? e.target.value : e); return isFinite(x) ? x : null; };
  // a generic option row (pages and popovers): a name, a value, an "i", chips, a slider, a list, a note
  var opt = function (o) { return Object.assign({ key: '', tour: '', nameS: segs(o.name || (o.id ? nameOf(o.id) : '')), proposed: false, propLabel: 'proposed', shown: '', info: o.id ? info(o.id, o.at) : { show: false, aria: '', on: false, go: null, found: true },
    isPath: false, pathHead: '', pathTail: '', pathFull: '', isChips: false, chips: [], isRange: false, min: 0, max: 1, step: 1, v: 0, set: null, isList: false, list: [], showCode: false, code: '', hasNote: false, note: '', hasProb: false, prob: '', hasMark: false, mark: '', bgSel: o.id && sel === o.id ? 'var(--sel)' : 'transparent' }, o, { name: undefined, at: undefined }); };
  // the top bar
  var layerTabs = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) { var on = layer === q[0];
    return { label: q[1], on: on, pick: function () { self.setState({ layer: q[0] }); }, weight: on ? 'var(--bold)' : 400, color: on ? 'var(--ink)' : 'var(--muted)', border: on ? '2px solid var(--accent)' : '2px solid transparent' }; });
  var palettes = Object.keys(this._pals()).map(function (k) { var P0 = self._pals()[k];
    return { label: P0.label, on: k === pal, ground: P0.ground, accent: P0.accent, line: P0.line, ring: k === pal ? '0 0 0 1.5px ' + P0.accent : 'none', pick: function () { self.setState({ pal: k }); self._sig = {}; } }; });
  var wfItems = this._WF().map(function (q) { return { label: q[1], on: q[0] === wf, mark: q[0] === wf ? '✓' : '', pick: function () { self.setState({ workflow: q[0], wfMenu: false }); } }; });
  var wfLabel = this._WF().filter(function (q) { return q[0] === wf; })[0][1];
  // the rail
  var ICON = { meta: 'M5 4h10v12H5z M7 7h6 M7 10h6 M7 13h4', state: 'M4 5h3v3H4z M4 12h3v3H4z M5.5 8v4 M10 6.5h6 M10 13.5h6', settings: 'M4 6h12 M4 10h12 M4 14h12 M8 4v4 M13 8v4 M6 12v4',
    comply: 'M4 10l4 4 8-8', arrange: 'M3 4h6v5H3z M11 4h6v5h-6z M3 11h6v5H3z M11 11h6v5h-6z' };
  var railItems = this._PAGES().map(function (q) { var on = page === q[0], flag = q[0] === 'comply' && cs === 'none';
    return { id: q[0], label: q[1], tour: 'rail-' + q[0], on: on, icon: ICON[q[0]], col: on ? 'var(--accent)' : flag ? 'var(--flag)' : 'var(--muted)', bar: on ? 'var(--accent)' : 'transparent',
      pick: function () { self.setState({ page: on ? null : q[0], sel: null }); } }; });
  // the recording, the span, the overview
  var recs = this._recs(), ri = this._recI(), S = this._store(), rec = this._rec(), sp = this._span(), ov = R.overview, recName = this._recMeta().name;
  var savedRec = function (r) { return Object.keys(S.whole).some(function (k) { var w = S.whole[k]; return w.p.bank === bankK && w.p.kind === kind && w.p.rec === r.name; }); };
  var Lm = this._lims();
  // the status of a panel: where its data came from (the provenance mark) and what it waits for
  var lastOf = function (panel) { var need = self._needOf(panel); return need.length ? need[need.length - 1] : null; };
  var statusOf = function (panel) { var v = panel === 'overview' ? 'overview' : panel === 'trace' ? self._traceShow() : lastOf(panel), r = v && R[v], jb = panel === 'overview' ? J.overview : J.preview, waiting = self._waitOf(panel);
    var cur = waiting && jb && self._needOf(panel).indexOf(jb.view) >= 0 || (panel === 'overview' && waiting);
    var fresh = !!r && (panel === 'overview' ? r.key === self._want().overview : r.key === self._want()[v]);
    return { waiting: waiting, waitLabel: waiting ? 'Computing' : '',   // V7 (D-223): one word while waiting
      has: fresh && !waiting, how: r ? (r.how === 'read' ? 'read from the saved results · ' + r.date : 'computed now · saved') : '',
      recompute: function () { self._nRe = (self._nRe || 0) + 1; if (panel === 'overview') { self._forceOv = true; self._R.overview = null; } else self._force = self._needOf(panel)[0]; self._bump(); } }; };
  var part = this._part(), mem = this._members(), nSub = part.subs.length, ep = this._epage(), nPg = Math.ceil(mem.length / 3);
  var Rr = R.raw && R.raw.data, Rs = R.raster && R.raster.data, Rf = R.ifr && R.ifr.data, Rc = R.counts && R.counts.data, Rw = R.windows && R.windows.data;
  var ro = function (id, name, shown) { return opt({ id: id, name: name, shown: shown, key: id + ':' + name, tour: 'ro-' + id, at: 'more' }); };
  var btns = function (key, tour, list) { return opt({ key: key, tour: tour, isChips: true, chips: list.map(function (q) { return chip(q[0], false, q[1]); }) }); };
  var M = this._mapCells(), stNow = this._stat(), mx = this._prop().mfrMax, mfr = this._mfr();
  var nBelow = rec.ids.filter(function (e) { return mfr[e] < cfg.mfr_threshold_hz; }).length, nAbove = mx === null ? 0 : rec.ids.filter(function (e) { return mfr[e] > mx; }).length;
  // ---------------------------------------------------------------- D-232: the overlays, the stage (V2.2, V2.4)
  // An overlay's switch exists only once its step has run (the windows always); its explanation is its step's: the
  // detection's, the bursts' definition, the windows'.
  var OVK = ['spikes', 'bursts', 'windows'], OVN = { spikes: 'Spikes', bursts: 'Bursts', windows: 'Windows' }, OVID = { spikes: 'detect_threshold', bursts: 'stat_burst', windows: 'show_windows' };
  var setOv = function (k, on) { if (k === 'windows') self.setState({ showWin: on }); else { var o = Object.assign({}, s.ov || {}); o[k] = on; self.setState({ ov: o }); } };
  var ovOpt = function (k, at) { var on = self._ovOn(k); return opt({ at: at, id: OVID[k], name: OVN[k], key: 'ov-' + k + at, tour: k === 'windows' && at === 'more' ? 'opt-swin' : 'sw-' + k + '-' + at, shown: on ? 'shown' : 'hidden', isChips: true,
    chips: [chip('Off', !on, function () { setOv(k, false); }), chip('On', on, function () { setOv(k, true); })] }); };
  var STN = this._STAGEN(), stagesNow = this._stages(), stageNow = this._stage();
  var stageChips = stagesNow.map(function (k) { return chip(STN[k], k === stageNow, function () { self.setState({ stage: k }); }, { tour: 'stage-' + k }); });
  var stageOpt = function (tour, at) { return opt({ at: at, id: 'state_chain', name: 'Stage', key: 'stage' + at, tour: tour, shown: STN[stageNow].toLowerCase(), isChips: true, chips: stageChips }); };
  // ---------------------------------------------------------------- the panels' own options (the "more" popovers)
  var MORE = {
    // D-223 V2: the raster panel's options: its view, "Show threshold" (raw traces), "Show windows" (V4), the counts
    raster: function () { var rv = self._rView(), o = [];
      if (kind === 'raw') o.push(opt({ key: 'rview', tour: 'opt-rview', name: 'View', shown: rv === 'raw' ? 'traces' : 'raster', isChips: true, chips: [chip('Raster', rv === 'raster', function () { self.setState({ rView: 'raster' }); }), chip('Traces', rv === 'raw', function () { self.setState({ rView: 'raw' }); })] }));
      if (kind === 'raw' && rv === 'raw') o.push(stageOpt('opt-stage', 'more'));   // V2.4: the traces' stage, in the panel's own menu
      OVK.forEach(function (k) { if (self._ovExists(k)) o.push(ovOpt(k, 'more')); });   // V2.2: a switch per overlay that exists
      if (kind === 'raw' && rv === 'raw') o.push(opt({ at: 'more', id: 'raster_selection', name: 'Traces as', key: 'tmode', tour: 'opt-tmode', shown: self._traceMode().mode === 'map' ? 'a map' : 'lines', isChips: true, chips: [['auto', 'Auto'], ['line', 'Lines'], ['map', 'Map']].map(function (q2) { return chip(q2[1], self._traceMode().choice === q2[0], function () { self.setState({ rawMode: q2[0] }); }); }) }));
      if (rv === 'raw' && self._preDone() && self._stage() === self._detStage()) { o.push(opt({ at: 'more', id: 'detect_threshold', name: 'Show threshold', key: 'sthr', tour: 'opt-sthr', shown: self._showThr() ? 'a dashed line on each row' : 'hidden', isChips: true, chips: [chip('Off', !self._showThr(), function () { self.setState({ showThr: false }); }), chip('On', self._showThr(), function () { self.setState({ showThr: true }); })] }));
        if (Rr) o.push(ro('stat_noise_level', 'noise σ · e ' + Rr.members[0], self._num(Rr.noise[0], 1) + ' µV'), ro('detect_threshold', 'threshold · e ' + Rr.members[0], '−' + self._num(Rr.thr[0], 1) + ' µV'), ro('stat_spike_count', 'peaks in the span', String(Rr.peaksIn.reduce(function (a, b) { return a + b; }, 0))));
        o.push(opt({ key: 'dots', tour: 'dot-legend', name: 'A dot', shown: 'a detected spike' }), opt({ key: 'proc', tour: 'opt-proc', name: 'Signal', hasNote: !!self._bp(), note: 'order 2', shown: (self._bp() ? 'band-pass ' + self._prop().bp.replace('-', '–') + ' Hz' : 'no filter') + ' · ' + (self._prop().ref === 'none' ? 'no reference' : self._prop().ref + ' reference') + (li >= 2 && (self._bp() || self._prop().ref !== 'none') ? ' · proposed' : '') })); }
      else if (rv !== 'raw') { if (Rs && self._preDone()) o.push(ro('stat_spike_count', 'spikes in the span', String(Rs.nSpan)), ro('raster_selection', 'electrodes', String(Rs.members.length)));
        o.push(opt({ key: 'rsrc', tour: 'opt-rsrc', name: 'Spikes', shown: kind === 'raw' ? 'detected in the span' : 'spike trains as given' })); }
      var WBo = self._winBands(); if (WBo) o.push(ro('window_bins', 'windows of the recording', String(WBo.starts.length) + ' · ' + self._num(WBo.W) + ' bins each'));
      return o; },
    trace: function () { var ts = self._traceShow(), o = [ovOpt('windows', 'more'), opt({ key: 'tshow', tour: 'opt-tshow', name: 'Draw', isChips: true, chips: [chip('Smoothed trace', ts === 'ifr', function () { self.setState({ traceShow: 'ifr' }); }), chip('Counts per bin', ts === 'counts', function () { self.setState({ traceShow: 'counts' }); })] })];
      if (Rf) o.push(ro('gaussian_window_s', 'kernel', self._num(Rf.sigmaBins, 2) + ' bins'), ro('window_bins', 'windows per region', String(Rf.nWin)));
      if (Rc) o.push(ro('w_size_s', 'bin width', self._ms(Rc.dt)), ro('stat_spike_count', 'spikes counted', String(Rc.total))); return o; },
    map: function () { var L = self._statList(), mm = self._mapMode();
      var o = [opt({ at: 'more', id: 'map_statistic', key: 'mstat', tour: 'opt-mstat', shown: nameOf(stNow.id), isChips: true, chips: L.map(function (q) { return chip(nameOf(q.id) + (q.proposed ? ' · proposed' : ''), q.id === stNow.id, q.proposed ? null : function () { self.setState({ mapStat: q.id }); }, { dis: !!q.proposed }); }) }),
        ro(stNow.id, null, stNow.unit || 'no unit'),
        opt({ at: 'more', id: 'map_mode', key: 'mmode', tour: 'opt-mmode', shown: mm === 'interp' ? 'interpolated' : 'per electrode', isChips: true, chips: [chip('Per electrode', mm === 'cells', function () { self.setState({ mapMode: 'cells' }); }), chip('Interpolated', mm === 'interp', function () { self.setState({ mapMode: 'interp' }); })] })];
      if (mm === 'interp') o.push(opt({ at: 'more', id: 'map_smooth_um', key: 'msm', tour: 'opt-msmooth', shown: self._mapSmooth() ? self._mapSmooth() + ' µm' : 'none', isRange: true, min: 0, max: 180, step: 10, v: self._mapSmooth(), set: function (e) { var x = numOf(e); if (x !== null) self.setState({ mapSmooth: Math.max(0, Math.min(180, Math.round(x / 10) * 10)) }); } }));
      var fx = !!(s.mapRange && s.mapRange.stat === stNow.id);
      o.push(opt({ at: 'more', id: 'map_color_range', key: 'mrange', tour: 'opt-mrange', shown: M && M.lo !== null ? self._fmtStat(stNow, M.lo) + ' – ' + self._fmtStat(stNow, M.hi) : '—', isChips: true,
        chips: [chip('The data’s own', !fx, function () { self._fixRange(false); }), chip('Fixed', fx, function () { self._fixRange(true); })] }));
      if (stNow.burst && li >= 2) self._BURSTPAR().forEach(function (q) { var v = self._core().B.BURST_DEFAULT[q[1]]; o.push(ro(q[0], null, String(v) + (q[2] ? ' ' + q[2] : '') + ' · default')); });
      o.push(ro('preview_span', 'over', 'the preview span ' + self._num(sp.t0, 1) + '–' + self._num(sp.t0 + sp.len, 1) + ' s'));
      return o; },
    // V6: the box plots' options: the dots (All | Beyond the whiskers) and Compare (the recordings whose statistics can
    // be computed here: the open one, always, and the spike-train recordings of the folder)
    stats: function () { var Bx = self._boxes(), pts = self._statsPoints(), CMP = self._cmpList(), avail = self._cmpAvail(), o = [ro('stats_boxplot', null, Bx ? Bx.length + ' statistics' : '—')];
      o.push(opt({ at: 'more', id: 'stats_boxplot', name: 'Dots', key: 'spts', tour: 'opt-spts', shown: pts === 'all' ? 'every electrode' : 'beyond the whiskers', isChips: true, chips: [chip('All', pts === 'all', function () { self.setState({ statsPoints: 'all' }); }), chip('Beyond the whiskers', pts === 'beyond', function () { self.setState({ statsPoints: 'beyond' }); })] }));
      if (avail.length > 1) o.push(opt({ at: 'more', id: 'stats_compare', key: 'scmp', tour: 'opt-scmp', shown: CMP.length > 1 ? CMP.join(' · ') : 'the open recording', isChips: true,
        chips: avail.map(function (nm) { var on = CMP.indexOf(nm) >= 0, open = nm === self._recMeta().name; return chip(nm, on, open ? null : function () { var L2 = self._cmpList().slice(), k2 = L2.indexOf(nm); if (k2 >= 0) L2.splice(k2, 1); else L2.push(nm); self.setState({ statsCompare: L2 }); }, { dis: open }); }) }));
      if (Bx && Bx[0].rows) Bx[0].rows.forEach(function (r) { o.push(ro('stat_well_summary', 'electrodes counted · ' + r.rec, r.n + ' of ' + r.of)); });
      return o; },
    probe: function () { var tool = s.probeTool === 'exclude' ? 'exclude' : 'choose';
      return [opt({ key: 'ptool', tour: 'opt-ptool', name: 'A click', isChips: true, chips: [chip('Chooses', tool === 'choose', function () { self.setState({ probeTool: 'choose' }); }), chip('Excludes', tool === 'exclude', function () { self.setState({ probeTool: 'exclude' }); })] }),
        btns('psel', 'opt-psel', [['All', function () { self._pickAll(); }], ['None', function () { self._pickNone(); }], ['Invert', function () { self._pickInvert(); }], ['This region', function () { self._pickRegion(); }]]),
        opt({ at: 'more', id: 'excluded_electrodes', key: 'phand', tour: 'opt-phand', shown: self._hand().length + ' by hand', isChips: true, chips: [chip('Clear', false, function () { self.setState({ hand: [] }); })] }),
        ro('mfr_threshold_hz', 'below the lower threshold', String(nBelow)), ro('mfr_max_hz', 'above the upper threshold', String(nAbove))]; },
    // the whole well's own options (the analysis layout's): the statistic (the map's), the smoothing; n
    well: function () { var L2 = self._statAvail(), ws = self._wellSmooth(), o = [];
      if (L2.length) o.push(opt({ at: 'more', id: 'map_statistic', key: 'wstat', tour: 'opt-wstat', shown: nameOf(stNow.id), isChips: true, chips: L2.map(function (q) { return chip(nameOf(q.id), q.id === stNow.id, function () { self.setState({ mapStat: q.id }); }); }) }));
      o.push(opt({ at: 'more', id: 'well_smooth', key: 'wsm2', tour: 'opt-wsmooth', shown: ws === null ? 'off' : 'c = ' + ws, isChips: true, chips: [chip('Off', ws === null, function () { self.setState({ wellSmooth: null }); }), chip('c = 1', ws === 1, function () { self.setState({ wellSmooth: 1 }); }), chip('c = 0.5', ws === 0.5, function () { self.setState({ wellSmooth: 0.5 }); })] }));
      var Mw = self._mapCells(); if (Mw) o.push(ro('stat_well_summary', 'electrodes counted', String(Mw.cells.filter(function (q) { return !q.why; }).length) + ' of ' + Mw.cells.length));
      return o; },
    checks: function () { return [btns('copen', 'opt-copen', [['Open the Compliance page', function () { self.setState({ page: 'comply', more: null }); }]])]; } };
  // ---------------------------------------------------------------- the panels in their zones
  var REG = this._panelsReg().panels, CB = this._cbox(), LAY = { rects: this._arrRects(CB.w, CB.h) }, Zp = this._zoomP(), stackZ = this._isStackZoom(), GG = this._GEO();
  var SC = this._statusCounts(), legend = this._legendItems(SC);
  var CP = cs === 'known' ? this._compliance() : null, mark = function (ok) { return ok === true ? '✓' : ok === false ? '✗' : '—'; };
  var checkRows = function (at) { if (!CP) return []; return CP.codeRows.map(function (r) { return { label: segs(nameOf(r.key)), mine: self._fmt(r.key, r.mine), bank: r.missing ? 'not recorded' : (r.key === 'w_size_s' ? self._ms(r.bank) : String(r.bank)), mark: mark(r.ok), col: r.ok === false ? 'var(--flag)' : r.ok ? 'var(--ok)' : 'var(--muted)',
      note: r.missing && r.ok === null ? 'not recorded by the bank' : (r.ok === false ? 'refused by the code' : 'equal'), cls: 'code', info: info(r.key, at), tour: 'row-' + r.key }; })
    .concat(CP.propRows.map(function (r) { var isW = r.key === 'window_bins';
      return { label: segs(isW ? nameOf('window_bins') : nameOf('window_bins') + ' × ' + nameOf('w_size_s')), mine: isW ? self._num(r.mine) + ' bins' : self._num(Math.round(r.mine * 1e6) / 1e6) + ' s',
        bank: r.missing ? 'not recorded' : (isW ? self._num(r.bank) + ' bins' : self._num(r.bank) + ' s'), mark: mark(r.ok), col: r.ok === false ? 'var(--flag)' : r.ok ? 'var(--ok)' : 'var(--muted)',
        note: r.ok === false ? 'differs' : r.ok ? 'equal' : 'not recorded by the bank', cls: 'prop', info: info('window_bins', at), tour: 'row-' + r.key }; }))
    .concat(CP.noneRows.map(function (r) { return { label: segs(nameOf(r.key)), mine: self._fmt(r.key, r.mine), bank: 'not recorded', mark: '—', col: 'var(--muted)', note: 'cannot be compared', cls: 'none', info: info(r.key, at), tour: 'row-' + r.key }; })); };
  var statsHov = s.statsHover || null, statsHovText = this._statsHoverText(statsHov), hov = s.mapHover, M0 = M, hovCell = M0 && hov !== undefined && hov !== null ? M0.cells.filter(function (q) { return q.e === hov.e; })[0] : null;
  var WHY = { hand: 'excluded by hand', below: 'below the lower threshold', above: 'above the upper threshold', undefined: 'undefined here' };
  // V6c: the box plots' caption, at the panel's foot; with Compare, each recording's span once under it
  var CAP = 'box: quartiles · line: median · whiskers: 1.5 IQR · dots: electrodes', cmpL = this._cmpList(), cmpOn = cmpL.length > 1, BXc = cmpOn ? this._boxes() : null;
  // S4: every recording over the same span as the open one, clipped to its own length; one left out is named.
  // S2: a span is one item (no-break spaces before its unit, word joiners around its dash)
  var NB = '\u00a0', capSpan = BXc ? 'same span, clipped to each: ' + BXc[0].rows.map(function (r) { return r.rec + ' ' + self._num(r.t0, 1) + '\u2060–\u2060' + self._num(r.t1, 1) + NB + 's'; }).concat(this._cmpLeftOut().map(function (nm) { return nm + ' left out (shorter than ' + self._num(self._span().t0, 1) + NB + 's)'; })).join(' · ') : '';
  // D-232: a panel's title (the raster panel's names the view and the stage shown, and counts the selection: V2.4, V2.5),
  // its state before the step that feeds it is run (one line: what to run, and where)
  var shownN = this._shown().length, allN0 = rec.ids.length, pre = this._preDone(), rv0 = this._rView();
  var titleOf = function (id) { if (id !== 'raster') return REG[id].title; return (rv0 === 'raw' ? STN[stageNow] + ' traces' : 'Raster') + ' · ' + shownN + ' of ' + allN0 + ' electrodes'; };
  var emptyOf = function (id, st) { if (st.waiting) return '';
    if (id === 'raster') return !shownN ? 'No electrode selected' : rv0 !== 'raw' && !pre ? 'No spikes yet · run Detection' : '';
    if (id === 'trace') return !pre ? 'No spikes yet · run Detection' : !nSub ? (part.err ? 'No region · too few electrodes' : 'No region') : '';
    if (id === 'map') return !self._statAvail().length ? 'Not computed · run Firing rates' : '';
    if (id === 'stats') return !self._anDone('stats') ? 'Not computed · run Statistics' : '';
    if (id === 'well') return !self._anDone('hist') ? 'Not computed · run Histograms' : '';
    return ''; };
  // V2.2: the overlays' legend at the foot of the raster panel (and of the trace panel, for the windows): one entry per
  // overlay that exists, its mark, its name, its count, and its switch
  var Rraw = R.raw && R.raw.data, Rras = R.raster && R.raster.data, SL = this._statsLanded(), TWv = this._tw(), WBv = this._winBands();
  var inW = function (t) { return t >= TWv.a && t < TWv.a + TWv.l; };
  var nSpk = function () { var D = rv0 === 'raw' ? Rraw : Rras, n = 0; if (!D) return 0; D.trains.forEach(function (tr) { tr.forEach(function (q) { if (inW(q / rec.fs)) n++; }); }); return n; };
  var nBur = function () { var n = 0; if (!SL) return 0; self._shown().forEach(function (e) { ((SL.data.per[e] || {}).biv || []).forEach(function (b) { if (b[1] >= TWv.a && b[0] < TWv.a + TWv.l) n++; }); }); return n; };
  var ovItems = function (list) { return list.filter(function (k) { return self._ovExists(k); }).map(function (k) { var on = self._ovOn(k), cnt = k === 'spikes' ? nSpk() : k === 'bursts' ? nBur() : (WBv ? WBv.bands.filter(function (b) { return b.t1 > TWv.a && b.t0 < TWv.a + TWv.l; }).length : self._core().P.windowsOf(self._core().P.nBins(rec.T_rec, cfg.w_size_s), self._W()).length);
    return { k: k, tour: 'ov-' + k, label: OVN[k] + ' ' + cnt, on: on, aria: (on ? 'Hide ' : 'Show ') + OVN[k].toLowerCase(), op: on ? '1' : '0.45', sw: k === 'spikes' ? (rv0 === 'raw' ? 'var(--accent)' : 'var(--ink)') : k === 'bursts' ? 'var(--accent3)' : 'var(--accent2)', dot: k === 'spikes', band: k !== 'spikes', toggle: function () { setOv(k, !on); } }; }); };
  var panels = LAY.rects.map(function (Rt) { var id = Rt.panel, st = statusOf(id), isMore = more === id;
    var isCanvas = id !== 'checks', timeV = id === 'raw' || id === 'raster' || id === 'trace';
    var empty = emptyOf(id, st), pk = s.picker === id, pkId = id === 'raster' ? (rv0 === 'raw' ? 'pick-traces' : 'pick-raster') : '';
    var ovL = id === 'raster' ? ovItems(OVK) : id === 'trace' && pre ? ovItems(['windows']) : [], isReg = id === 'probe', regHere = (s.regOpen || null) === 'probe' && id === 'probe', RL = regHere ? self._regList() : null;
    var popBelow = CB.h - Rt.y - GG.hdrH >= Math.min(420, Rt.y + 2) || CB.h - Rt.y - GG.hdrH >= 360;
    var o = isMore ? MORE[id]().filter(function (q) { return !st.waiting || q.tour.indexOf('ro-') !== 0; }) : [];
    return { id: id, title: titleOf(id), tour: 'panel-' + id,
      hasPick: id === 'raster', pickId: pkId, pickOn: pk, pickAria: 'Choose the electrodes on the probe', togglePick: function () { self.setState({ picker: pk ? null : id, more: null, sel: null }); },
      hasOv: ovL.length > 0, ovItems: ovL, ovH: GG.ovH * Math.max(1, self._ovRows(ovL, Rt.w)), hasRegBtn: isReg, regOn: regHere, regToggle: function () { self._regToggle('probe'); }, regList: RL ? RL.items : [], regNone: RL ? RL.none : '', regHasNone: !!RL && RL.hasNone, moreTour: 'more-' + id, expTour: 'expand-' + id, l: Math.round(Rt.x * 10) / 10, t: Math.round(Rt.y * 10) / 10, w: Math.round(Rt.w * 10) / 10, h: Math.round(Rt.h * 10) / 10,
      hasProv: st.has && id !== 'probe' && id !== 'checks' && Rt.w >= 380, how: st.how, waiting: st.waiting, waitLabel: st.waitLabel,
      hasView: id === 'raster' && kind === 'raw', viewChips: id === 'raster' && kind === 'raw' ? [['raster', 'Raster'], ['raw', 'Traces']].map(function (q2) { return chip(q2[1], self._rView() === q2[0], function () { self.setState({ rView: q2[0] }); }); }) : [],
      cvH: id === 'stats' && self._statsNeed(Rt.w, cmpOn ? 2 : 1) > Rt.h - GG.hdrH - 2 * GG.pad - 3 - self._capH(Rt.w, cmpOn ? capSpan : '') ? self._statsNeed(Rt.w, cmpOn ? 2 : 1) + 'px' : '100%', pcOver: id === 'stats' ? 'auto' : 'visible',
      // the box plots taller than their place scroll: a tall spacer, the canvas sticky at the top, drawn at the scroll offset (V6)
      cvPos: id === 'stats' ? 'sticky' : 'absolute', cvCH: id === 'stats' ? Math.max(40, Math.floor(Rt.h - GG.hdrH - 2 * GG.pad - 3 - self._capH(Rt.w, cmpOn ? capSpan : ''))) + 'px' : '100%',
      pcScroll: id === 'stats' ? function (ev) { var t = ev && ev.currentTarget ? ev.currentTarget.scrollTop : 0; if (t !== ((self.state || {}).statsTop || 0)) self.setState({ statsTop: t }); } : null,
      hasCap: id === 'stats' && !empty, capText: CAP, hasCapSpan: id === 'stats' && cmpOn, capSpan: capSpan, capH: id === 'stats' ? self._capH(Rt.w, cmpOn ? capSpan : '') : 0,
      hasLegend: id === 'map' || (id === 'probe' && self._legendRows(Rt.w) === 1), legend: legend, legendH: GG.legendH * self._legendRows(Rt.w), scaleH: GG.scaleH, scaleRows: id === 'map' ? self._scaleRows(Rt.w) : 1, scaleBoxH: id === 'map' ? GG.scaleH * self._scaleRows(Rt.w) : 0, hdrCls: Rt.w < 210 ? 'wb-ph wb-phn' : 'wb-ph',
      popTop: popBelow ? GG.hdrH + 'px' : 'auto', popBottom: popBelow ? 'auto' : (Rt.h - 2) + 'px', popMax: Math.max(160, Math.floor((popBelow ? CB.h - Rt.y - GG.hdrH : Rt.y + 2) - 12)),
      // D-232: a window whose step is not run shows its one line, not a blank drawing (the raster keeps its rows)
      // the probe and the map keep a drawing of at least 110 px: when their legends need more room than the slot gives,
      // the panel's body scrolls (nothing is cut, the drawing never vanishes)
      pbOver: id === 'probe' || id === 'map' ? 'auto' : 'hidden', pcMin: id === 'probe' || id === 'map' ? 110 : 0, pcFlex: id === 'probe' || id === 'map' ? '1 0 auto' : '1 1 0%',
      isCanvas: isCanvas, showCv: isCanvas && !(empty && id !== 'raster'), isChecks: id === 'checks', checkRows: id === 'checks' ? checkRows('bar') : [], setCanvas: isCanvas ? self._canvasRef(id) : null,
      blur: id === 'probe' ? self._pg('probe').blur : null, th: timeV ? self._tH(id) : id === 'probe' ? { down: self._pg('probe').down, move: self._pg('probe').move, up: self._pg('probe').up, dbl: null, key: self._pg('probe').key } : { down: null, move: id === 'map' ? function (ev) { var h = self._mapHit(ev); if (JSON.stringify(h) !== JSON.stringify(s.mapHover || null)) self.setState({ mapHover: h }); } : id === 'stats' ? function (ev) { var h = self._statsHit(ev); if (JSON.stringify(h) !== JSON.stringify(s.statsHover || null)) self.setState({ statsHover: h }); } : null, up: null, dbl: null, key: null },
      leave: id === 'probe' ? self._pg('probe').leave : id === 'map' ? function () { if (s.mapHover) self.setState({ mapHover: null }); } : id === 'stats' ? function () { if (s.statsHover) self.setState({ statsHover: null }); } : null,
      aria: REG[id].title + (timeV ? ', on the preview span ' + sp.t0 + ' to ' + (sp.t0 + sp.len) + ' s' : ''), cursor: timeV ? 'zoom-in' : id === 'probe' || id === 'map' ? 'crosshair' : 'default',
      hasEmpty: !!empty, empty: empty, moreOn: isMore, opts: o, moreAria: 'Options of the panel ' + REG[id].title, expandAria: 'Expand the panel ' + REG[id].title,
      more: function () { self.setState({ more: isMore ? null : id, sel: null, picker: null }); }, expand: function () { var zt2 = id === 'raster' && self._rView() === 'raw' ? 'raw' : id; self.setState({ zoom: Zp === zt2 ? null : zt2, more: null, ph: null, regOpen: null, picker: null }); }, expLabel: Zp === id || (id === 'raster' && Zp === 'raw') ? 'Back' : Rt.w < (id === 'raster' ? 560 : 210) ? '⤢' : 'Expand',   // R4: a narrow panel keeps its whole title; Expand becomes its sign (its name stays in aria-label)
      recompute: st.recompute, canRecompute: isCanvas && id !== 'probe',
      hasHover: !st.waiting && (id === 'map' && !!hovCell || id === 'stats' && !!statsHov) || id === 'probe' && self._tipOf('probe').on, hoverText: id === 'probe' ? self._tipOf('probe').text : id === 'stats' ? statsHovText : hovCell ? 'e ' + hovCell.e + ' · row ' + hovCell.r + ', column ' + hovCell.c + ' · ' + (hovCell.why ? WHY[hovCell.why] : self._fmtStat(stNow, hovCell.v)) : '',
      tipMax: id === 'probe' ? Math.max(60, Math.floor(Rt.w - 16)) + 'px' : 'calc(100% - 16px)', tipWrap: id === 'probe' ? 'normal' : 'nowrap',
      hoverX: id === 'probe' ? Math.max(4, Math.min(self._tipOf('probe').x, Math.floor(Rt.w - 12 - Math.min(Rt.w - 16, 7 * self._tipOf('probe').text.length + 14)))) : id === 'stats' ? (statsHov ? Math.round(Math.min(statsHov.x + 12, Rt.w - 240)) : 0) : hov ? Math.round(Math.min(hov.x + 12, Rt.w - 240)) : 0, hoverY: id === 'probe' ? self._tipOf('probe').y : id === 'stats' ? (statsHov ? Math.round(statsHov.y + 12) : 0) : hov ? Math.round(hov.y + 12) : 0,
      hasScale: id === 'map' && !!M && M.lo !== null && !st.waiting, scaleLo: id === 'map' ? self._scaleText().lo : '', scaleHi: id === 'map' ? self._scaleText().hi : '', scaleMid: id === 'map' ? self._scaleText().mid : '', scaleRemoved: id === 'map' ? self._scaleText().removed : '',
      scaleName: nameOf(stNow.id) + (stNow.unit ? ' [' + stNow.unit + ']' : ''), scaleSteps: (self._pals()[pal][stNow.fam] || []).map(function (c) { return { c: c }; }), scaleStepsA: (function (L) { return L.slice(0, Math.ceil(L.length / 2)); })((self._pals()[pal][stNow.fam] || []).map(function (c) { return { c: c }; })), scaleStepsB: (function (L) { return L.slice(Math.floor(L.length / 2)); })((self._pals()[pal][stNow.fam] || []).map(function (c) { return { c: c }; })) }; });
  // ---------------------------------------------------------------- the pages
  var pageDef = this._PAGES().filter(function (q) { return q[0] === page; })[0];
  // Settings: Source, then the setting groups, then Preview and saving, then Configuration
  var warn = this._core().P.warnings(cfg).filter(function () { return kind === 'raw'; });
  var item = function (p, at) { var v = self._get(p), pw = warn.filter(function (w) { return w.id === p.id; });
    var it = opt({ id: p.id, at: at, key: p.id, tour: 'ctl-' + p.id, shown: p.ctl === 'hand' ? v.length + (v.length === 1 ? ' electrode' : ' electrodes') : self._fmt(p.id, v), proposed: !!p.proposed && li >= 2, propLabel: 'proposed',
      code: p.path === 'W' ? 'W (the bundle’s)' : p.path.indexOf('prop.') === 0 ? '_proposed.' + p.id : p.path === 'hand' ? 'Session.set_excluded' : 'extraction.' + p.path, showCode: li >= 2,
      isRange: edit && (p.ctl === 'range' || (p.ctl === 'rangeOff' && v !== null)), isChips: (edit && (p.ctl === 'seg' || p.ctl === 'rangeOff')) || (p.ctl === 'hand' && v.length > 0),
      min: p.min_, max: p.max, step: p.step, v: v === null ? p.min_ : v, set: function (e) { self._setParam(p.id, Number(e.target.value)); },
      hasProb: pw.length > 0 && ex, prob: pw.map(function (w) { return w.text; }).join(' '), hasMark: pw.length > 0, mark: 'zero samples: no spike is detected', hasNote: !!p.note && v !== null, note: p.note || '' });
    if (p.ctl === 'seg') it.chips = p.opts.map(function (o) { return chip(o[1], v === o[0], function () { self._setParam(p.id, o[0]); }); });
    if (p.ctl === 'rangeOff') it.chips = [chip('Off', v === null, function () { self._setParam(p.id, null); }), chip('On', v !== null, function () { if (v === null) self._setParam(p.id, 3); })];
    if (p.ctl === 'hand') it.chips = [chip('Clear', false, function () { self.setState({ hand: [] }); })];
    return it; };
  var PRm = this._params().filter(function (p) { return li >= p.min && (!p.rawOnly || kind === 'raw'); });
  var recList = recs.map(function (r, k) { var on = k === ri; return { name: r.name, dur: r.T.toFixed(3) + '\u00a0s', saved: savedRec(r), savedLabel: 'saved', on: on, bg: on ? 'var(--sel)' : 'transparent', pick: function () { var o = { sub: 0, epage: 0, recMenu: false }; o[self._recKey()] = k; self.setState(o); } }; });
  var srcItems = [opt({ key: 'mode', tour: 'ctl-model', name: 'Model', shown: mode === 'loaded' ? 'loaded · read-only' : (edit ? 'being prepared · editable' : 'being prepared · read-only in this layer'), isChips: this._ref() === 'bank',
      chips: [chip('A loaded model', mode === 'loaded', function () { self.setState({ mode: 'loaded' }); }), chip('Preparing a model', mode === 'preparing', function () { self.setState({ mode: 'preparing' }); })] }),
    opt(Object.assign({ id: 'data_folder_simulations', key: 'bank', tour: 'ctl-bank', shown: this._ref() === 'bank' ? '' : 'not given', isPath: this._ref() === 'bank', isChips: this._ref() !== 'bank',
      chips: [chip('Name the folder', false, function () { self.setState({ reference: 'bank' }); })] }, this._ref() === 'bank' ? this._pathParts(bank.path) : {})),
    opt(Object.assign({ id: 'data_folder_recordings', key: 'folder', tour: 'ctl-folder', shown: '', isPath: true }, this._pathParts(this._recPath()))),
    opt({ id: 'selected_recording', key: 'rec', tour: 'ctl-recording', shown: recName, isList: recs.length > 1, list: recList }),
    opt({ id: 'source_kind', key: 'kind', tour: 'ctl-kind', shown: kind === 'raw' ? 'voltage' : 'spike trains' }),
    opt({ id: 'fs_raw_hz', key: 'fs', tour: 'ctl-fs', shown: this._fmt('fs_raw_hz', rec.fs) })];
  var allGroups = [{ key: 'src', tour: 'group-src', title: 'Source', items: srcItems }].concat(this._groups().filter(function (g) { return PRm.some(function (p) { return p.group === g[0]; }); }).map(function (g) {
    var items = PRm.filter(function (p) { return p.group === g[0]; }).map(function (p) { return item(p, 'bar'); });   // D-232: in the right menu, explained in the card above the status bar (C14)
    if (g[0] === 'trace') items.unshift(opt({ id: 'n_subsets', at: 'bar', name: 'Region shown', key: 'region', tour: 'ctl-region', shown: nSub ? (self._subI() + 1) + ' of ' + nSub : 'none', isChips: nSub > 1,
      chips: [chip('‹', false, function () { self.setState({ sub: Math.max(0, self._subI() - 1), epage: 0 }); }, { aria: 'Previous region' }), chip('›', false, function () { self.setState({ sub: Math.min(nSub - 1, self._subI() + 1), epage: 0 }); }, { aria: 'Next region' })] }));
    return { key: g[0], tour: 'group-' + g[0], title: g[1], items: items }; }));
  // D-232 V2.3: the workbench's options of the chain move to the right menu's Preprocessing section; Settings keeps the
  // Source, the preview and saving, and the configuration
  var groups = allGroups.filter(function (g) { return g.key === 'src'; }), prepGroups = allGroups.filter(function (g) { return g.key !== 'src'; });
  var probs = this._core().P.validate(Object.assign({}, cfg)).concat(warn.map(function (w) { return w.text; }));
  var JA = J.apply, ap = this._applied && this._applied.key === this._want().whole ? this._applied : null, cacheDir = this._recPath() + 'sbitool_cache/' + recName + '/';
  // Compliance (three states)
  var codeOk = CP ? CP.codeOk : null, CPok = CP ? CP.ok : null;
  var cTitle = cs === 'off' ? 'Not part of this workflow' : cs === 'none' ? 'No simulated data given: nothing is checked' : !CP.codeOk ? 'Refused by the code' : !CP.propOk ? 'Differs from the simulated windows' : 'Complies with the simulated data';
  var reasons = CP ? (CP.codeMessage ? [CP.codeMessage] : []).concat(CP.propRows.filter(function (r) { return r.ok === false; }).map(function (r) {
    return r.key === 'window_bins' ? 'W is ' + r.mine + ' bins, the bank’s W is ' + r.bank + ' bins: the windows would not have the simulated length. Checked here; the code does not make this check yet (proposed).'
      : 'A window lasts ' + (Math.round(r.mine * 1e6) / 1e6) + ' s, the bank’s T_{win} is ' + r.bank + ' s. Checked here; the code does not make this check yet (proposed).'; })) : [];
  var rows = checkRows('sheet');
  // Metadata: the dump of the recording's SpikeInterface object (or the tool's Recording for spike trains)
  // G4: every item under its plain name (shared/meta_labels.json; a key it does not hold, prettified), its unit after
  // the value; the library's own name as a second, muted line at the expert and author layers only.
  var MD = this._meta(), mrec = MD.recs[this._recMeta().name], q = String(s.metaQ || '').toLowerCase(), LB = this._labels(), libOn = li >= 2;
  // G4b: at the guided and standard layers the value as a person writes it (a path on its own line, a dictionary as
  // rows); at the expert and author layers as Python prints it (C16).
  var natural = function (n) { var U = [['GB', 1e9], ['MB', 1e6], ['kB', 1e3]]; for (var j = 0; j < U.length; j++) if (n >= U[j][1]) return (n / U[j][1]).toFixed(1) + ' ' + U[j][0]; return ''; };
  var plain = function (it) { var P0 = self._plainOf(it.key), row = { key: it.key, raw: it.value, fallback: !self._labelled(it.key), name: P0.name, lib: libOn, libName: it.key, isPath: false, pathHead: '', pathTail: '', pathFull: '', hasRows: false, rows: [] };
    if (libOn) { var u0 = P0.unit && /^-?[0-9.]/.test(it.value) ? ' ' + P0.unit : ''; row.value = it.value + u0; return row; }
    var pv = self._pv(it.key, it.value);
    if (pv.path) { row.value = ''; row.isPath = true; Object.assign(row, self._pathParts(pv.path)); return row; }
    if (pv.rows) { row.value = ''; row.hasRows = true; row.rows = pv.rows.map(function (r) { var P1 = { name: self._subName(r[0]) }, pth = /^(\/|<sbitool>)/.test(r[1]) && r[1].indexOf('/') >= 0; return Object.assign({ name: P1.name, value: r[1] + (P1.unit && /^-?[0-9][0-9.\u2009]*$/.test(r[1]) ? ' ' + P1.unit : ''), isPath: pth, notPath: !pth }, pth ? self._pathParts(r[1]) : { pathHead: '', pathTail: '', pathFull: '' }); }); return row; }
    var u = P0.unit && /^-?[0-9][0-9.\u2009]*$/.test(pv.t) ? ' ' + P0.unit : '', nat = P0.unit === 'bytes' && /^\d+$/.test(it.value) ? natural(Number(it.value)) : '';
    row.value = pv.t + u + (nat ? ' · ' + nat : ''); return row; };
  var keep = function (it) { return !q || it.name.toLowerCase().indexOf(q) >= 0 || it.key.toLowerCase().indexOf(q) >= 0 || it.value.toLowerCase().indexOf(q) >= 0 || it.raw.toLowerCase().indexOf(q) >= 0; };
  // G4a: at the guided and standard layers, rows of one group with the same plain name and the same value are shown
  // once (the row keeps the keys it stands for); if the values differ, each row's name is followed by the library's
  // name in brackets. At the expert and author layers every row is shown.
  var g4a = function (all) { if (libOn) return all; var by = {}, out = [];
    all.forEach(function (it) { (by[it.name] = by[it.name] || []).push(it); });
    all.forEach(function (it) { var B = by[it.name]; if (B.length === 1) { out.push(it); return; } if (B[0] !== it && B.every(function (b) { return b.raw === B[0].raw; })) return;
      if (B.every(function (b) { return b.raw === B[0].raw; })) { var m = Object.assign({}, it); m.keys = B.map(function (b) { return b.key; }); out.push(m); }
      else { var d = Object.assign({}, it); d.name = it.name + ' (' + it.key + ')'; out.push(d); } });
    return out; };
  var mg = function (key, title, id, items) { var all = g4a(items.map(plain)), its = all.filter(keep); return { key: key, title: LB.groups[key] || title, info: info(id), tour: 'meta-' + key, items: its, has: its.length > 0, count: its.length + ' of ' + all.length }; };
  var metaGroups, chTable = { columns: [], rows: [], has: false };
  if (kind === 'raw') { var rw = mrec.raw, C0 = rw.channels, colKeep = C0.columns.map(function (c) { var P0 = self._plainOf(c); return !q || c.toLowerCase().indexOf(q) >= 0 || P0.name.toLowerCase().indexOf(q) >= 0 || 'channels'.indexOf(q) >= 0; });
    if (!colKeep.some(Boolean)) colKeep = C0.columns.map(function () { return false; }); else colKeep[0] = true;
    chTable = { columns: C0.columns.filter(function (c, i) { return colKeep[i]; }).map(function (c) { var P0 = self._plainOf(c); return { t: P0.name + (P0.unit ? ' [' + P0.unit + ']' : ''), lib: libOn, libName: c }; }), rows: C0.rows.map(function (r) { return { cells: r.filter(function (c, i) { return colKeep[i]; }).map(function (c) { return { t: c }; }) }; }), has: colKeep.some(Boolean) };
    metaGroups = [mg('recording', 'Recording', 'meta_recording', rw.recording), mg('channels', 'Channels', 'meta_channels', C0.calls), mg('annotations', 'Annotations', 'meta_annotations', rw.annotations), mg('probe', 'Probe', 'meta_probe', rw.probe), mg('provenance', 'Provenance', 'meta_provenance', rw.provenance)]; }
  else metaGroups = [mg('recording', 'Recording', 'meta_recording', mrec.trains)];
  // State: (1) the chain the SpikeInterface object records; (2) the tool's own steps after the voltage
  var chKey = (this._bp() ? this._prop().bp : 'off') + '|' + this._prop().ref, chain = kind === 'raw' ? mrec.chains[chKey] : null;
  var whenOf = function (v) { var r = R[v]; return r ? (r.how === 'read' ? 'read from the saved results · ' + r.date : 'computed now · ' + r.date + ' · saved') : 'not computed yet'; };
  var onSpan = 'preview span ' + this._num(sp.t0, 1) + '–' + this._num(sp.t0 + sp.len, 1) + ' s', whole = ap ? 'whole recording · ' + (ap.how === 'read' ? 'read from the saved results · ' + ap.date : 'applied ' + ap.date + ' · saved') : null;
  var toolSteps = [], TSN = LB.tool_steps;
  if (kind === 'raw') toolSteps.push({ name: TSN.detection, what: 'by_channel, threshold ' + cfg.detection.detect_threshold + ' × noise, sweep ' + cfg.detection.exclude_sweep_ms + ' ms', where: whole || onSpan, when: whole ? '' : whenOf('raw'), tour: 'tstep-detection' });
  toolSteps.push({ name: TSN.spike_trains, what: kind === 'raw' ? 'the peaks detected, per electrode' : 'as given, ' + rec.ids.length + ' electrodes', where: kind === 'raw' ? (whole || onSpan) : 'whole recording', when: kind === 'raw' && !whole ? whenOf('raster') : 'read with the recording', tour: 'tstep-trains' },
    { name: TSN.exclusion, what: this._hand().length + ' by hand · ' + nBelow + ' below ' + cfg.mfr_threshold_hz + ' Hz' + (mx === null ? '' : ' · ' + nAbove + ' above ' + mx + ' Hz'), where: 'whole recording’s rates', when: 'with the regions', tour: 'tstep-exclusion' },
    { name: TSN.regions, what: nSub ? nSub + ' × ' + cfg.electrodes_per_subset + ' electrodes' : 'refused', where: 'whole recording’s rates', when: 'at once', tour: 'tstep-regions' },
    { name: TSN.binning, what: this._ms(cfg.w_size_s), where: whole || onSpan, when: whole ? '' : whenOf('counts'), tour: 'tstep-binning' },
    { name: TSN.smoothing, what: 'Gaussian, ' + this._ms(cfg.gaussian_window_s), where: whole || onSpan, when: whole ? '' : whenOf('ifr'), tour: 'tstep-smoothing' },
    { name: TSN.windows, what: 'W = ' + this._num(this._W()) + ' bins', where: whole || 'not applied to the whole recording yet', when: whole ? '' : (Rw ? 'drawn for the region · ' + whenOf('windows') : ''), tour: 'tstep-windows' });
  // R5 (round 3): from the standard layer each step after the voltage is a block of rows What, Where and Saved
  toolSteps.forEach(function (t) { t.hasWhen = !!t.when; var wh = t.where, sv = t.when;
    if (/^whole recording · /.test(wh)) { sv = wh.replace(/^whole recording · /, ''); wh = 'whole recording'; }
    if (sv === 'with the regions') sv = 'computed with the regions'; if (sv === 'at once') sv = 'computed at once';
    t.rows = [{ name: 'What', value: t.what }, { name: 'Where', value: wh }, { name: 'Saved', value: sv || '—' }]; t.showRows = li >= 1; });
  // Arrangement (G6): the miniature of the main view (the centre's aspect), the predefined arrangements as
  // thumbnails, the presets and "My arrangement", the list of panels.
  var AN = this._arrNow(), ADEF = this._ARRS(), slotSel = s.slotSel || null, where = {};
  Object.keys(AN.slots).forEach(function (k) { where[AN.slots[k]] = k; });
  var slotsOf = function (id) { return self._core().B.slotFracs(ADEF.arrangements[id]).map(function (q) { return { s: q.slot, x: q.x, y: q.y, w: q.w, h: q.h }; }); };
  var pct = function (v) { return Math.round(v * 10000) / 100; };
  var miniSlots = slotsOf(AN.arr).map(function (q) { var p = AN.slots[q.s], on = slotSel === q.s;
    return { s: q.s, tour: 'slot-' + q.s, l: pct(q.x), t: pct(q.y), w: pct(q.w), h: pct(q.h), label: p ? REG[p].title : '+', has: !!p, on: on, bd: on ? 'var(--accent)' : 'var(--line)', bg: on ? 'var(--sel)' : 'transparent',
      aria: 'Slot ' + q.s.slice(1) + ', ' + (p ? REG[p].title : 'empty'), pick: function () { self.setState({ slotSel: on ? null : q.s }); }, remove: function () { self._assign(q.s, null); }, removeAria: 'Empty slot ' + q.s.slice(1) }; });
  var thumbs = this._arrIds().map(function (id) { var on = id === AN.arr; return { id: id, tour: 'thumb-' + id, title: ADEF.arrangements[id].title, on: on, bd: on ? 'var(--accent)' : 'var(--line)', aria: 'Arrangement ' + ADEF.arrangements[id].title,
    cells: slotsOf(id).map(function (q) { return { l: pct(q.x), t: pct(q.y), w: pct(q.w), h: pct(q.h) }; }), pick: function () { self._pickArr(id); } }; });
  // V1: with a slot picked, the panels that do not fit it are dimmed and cannot be chosen ("needs a wide place")
  var panelList = this._benchPanels().map(function (p) { var fit = !slotSel || self._fits(AN.arr, slotSel, p); return { id: p, tour: 'plist-' + p, title: REG[p].title, at: where[p] ? 'slot ' + where[p].slice(1) : 'not placed', note: p === 'checks' ? 'when the reference is known' : '', hasNote: p === 'checks' && li >= 1,
    dis: !slotSel || !fit, dim: !!slotSel && !fit, op: !!slotSel && !fit ? '0.4' : '1', tip: !fit ? 'needs a wide place' : '', pick: function () { if (slotSel && fit) self._assign(slotSel, p); } }; });
  var pk = this._presetK(), presetChips = Object.keys(this._presets()).map(function (n) { return chip(n, pk === n, function () { self._pickPreset(n); }); })
    .concat([chip('My arrangement', pk === 'mine', s.mine ? function () { self._pickPreset('mine'); } : null, { dis: !s.mine })]);   // T9: shown, disabled until it exists
  var arrJson = JSON.stringify({ layout: 'bench', arrangement: AN.arr, slots: Object.keys(AN.slots).sort(function (p, q) { return +p.slice(1) - +q.slice(1); }).reduce(function (o, k) { o[k] = AN.slots[k]; return o; }, {}) }, null, 1);
  // the explanation of the selected setting: in the open popover's foot, else at the top of the sheet
  var E0 = sel ? this._explain(sel, layer) : null, showEx = ex && !!sel, exInMore = showEx && selAt === 'more' && !!more && !stackZ && panels.some(function (p) { return p.moreOn; });
  var exInPick = showEx && selAt === 'pick' && s.picker === 'raster' && panels.some(function (p) { return p.id === 'raster'; });   // D-232: an "i" in the picker, explained in the picker's foot
  var exInSheet = showEx && selAt === 'sheet' && !!page, exInBar = showEx && !exInMore && !exInSheet && !exInPick;
  var exVals = { exTitleS: segs(E0 ? E0.name : ''), exUnit: E0 ? E0.unit : '', exHasUnit: !!(E0 && E0.unit), exFound: E0 ? E0.found : true, exSections: E0 ? E0.sections.map(function (x) { return { label: x.label, textS: segs(x.text) }; }) : [] };
  panels.forEach(function (p) { p.exOn = exInMore && p.moreOn; });
  // the status bar
  var stepsChips = [];   // D-232: the steps that have been run
  if (kind === 'raw') { if (pre) { if (this._bp()) stepsChips.push('band-pass'); if (this._prop().ref !== 'none') stepsChips.push('reference'); stepsChips.push('detection'); } else stepsChips.push('raw'); } else stepsChips.push('spike trains');
  stepsChips = [stepsChips.join(' · ')]; var anDoneL = [['rates', 'firing rates'], ['bursts', 'bursts'], ['stats', 'statistics'], ['hist', 'histograms']].filter(function (q) { return self._anDone(q[0]); }).map(function (q) { return q[1]; });
  if (anDoneL.length) stepsChips.push(anDoneL.join(' · '));
  if (this._hand().length || nAbove) stepsChips.push('exclusion'); stepsChips.push(ap ? 'applied' : 'preview only');
  stepsChips = stepsChips.map(function (t) { return { label: t, pick: function () { self.setState({ page: 'state' }); } }; });
  var JJ = J.apply || J.preview || J.overview || J.stack || J.ztrace, busy = !!JJ;
  // the tutorials
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow());
  var tourItems = TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps, start: function () { self.setState({ tour: { id: t.id, i: 0 }, page: null, ring: null }); } }; });
  var ring = tv.on && s.ring && s.ring.key === (tst.id + ':' + tst.i) ? s.ring : null, slot = this._coachSlot(ring), stepNow = tv.on ? TR.step(TT, tst) : null;
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  // the expanded stack or trace (D-210)
  var TW = this._tw(), tz = { tzIn: function () { self._twZoom(1 / 1.25); }, tzOut: function () { self._twZoom(1.25); }, tzFit: function () { self._twFit(); },
    tzShown: this._num(Math.round(TW.a * 1000) / 1000) + '–' + this._num(Math.round((TW.a + TW.l) * 1000) / 1000) + ' s', tzFitOn: TW.fit,
    tzLimits: 'window ' + (TW.min * 1000) + ' ms to the span', tzLib: li >= 2, tzLibName: 'time_range', tzNote: 'Wheel zooms around the pointer; Shift and wheel, or drag, pans; double click fits; keys + − 0 and arrows.' };
  var zv = {}, Z = this._zoom();
  if (Z) { var zt = this._ztime(), stackish = Z === 'raw' || Z === 'raster', pkS = this._pickS(), chosen = this._chosen(), rh = this._rowH(), allN = this._allIds().length, Rst = R.stack, Rzt = R.ztrace;
    var geo = this._probeGeo(), evPos = function (ev) { var el = ev && ev.currentTarget, rr = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 }; return [(ev.clientX || 0) - rr.left, (ev.clientY || 0) - rr.top]; };
    var C0c = rec.coords, pitch = cfg.pitch_um, hv = s.hover, hvOk = hv !== undefined && hv !== null && C0c[hv];
    var rawSt = Z === 'raw' && kind === 'raw', TM = this._traceMode(), cM = this._rawMapC(), c3 = cM ? String(Number(cM.toPrecision(3))) : '';
    zv = { zoomTitle: Zp === 'raw' ? STN[stageNow] + ' traces · ' + chosen.length + ' of ' + allN + ' electrodes' : Zp === 'raster' ? 'Raster · ' + chosen.length + ' of ' + allN + ' electrodes' : REG[Zp].title, isStack: stackish, isTrace: !stackish, zBack: function () { self.setState({ zoom: null, ph: null, regOpen: null, zpick: false }); },
      isRawStack: rawSt, isMap: rawSt && TM.mode === 'map', modeInfo: info('raster_selection', 'bar'),
      modeChips: [['auto', 'Auto'], ['line', 'Lines'], ['map', 'Map']].map(function (q2) { return chip(q2[1], TM.choice === q2[0], function () { self.setState({ rawMode: q2[0] }); }); }),
      modeNow: TM.choice === 'auto' ? (TM.mode === 'map' ? 'a map' : 'lines') + ': ' + TM.n + ' electrodes, ' + (TM.n <= 64 ? 'at most 64' : 'more than 64') : TM.mode === 'map' ? 'a map' : 'lines',
      mapLo: c3 ? '−' + c3 + ' µV' : '', mapHi: c3 ? '+' + c3 + ' µV' : '', mapCaption: 'voltage, mid-range per cell', mapSteps: (this._pals()[pal].div || []).map(function (c, i) { return { c: 'var(--div-' + (i + 1) + ')' }; }),
      pickChips: [chip('All', pkS.mode === 'all', function () { self._pickAll(); }), chip('Some', pkS.mode === 'some', function () { if (pkS.mode !== 'some') self._setPick('some', self._members()); })],
      showProbe: stackish && pkS.mode === 'some', probeRef: this._canvasRef('zprobe'), probeW: geo.w, probeH: geo.h,
      probeAria: 'The probe, ' + geo.P + ' by ' + geo.P + ' electrodes at ' + pitch + ' µm; ' + chosen.length + ' chosen. Arrow keys move, Space chooses, Shift and Space chooses a rectangle.',
      // D-232 V2.5: the expanded view's probe takes the same gestures as the picker and the probe window (one selection)
      pDown: this._pg('zprobe').down, pMove: this._pg('zprobe').move, pUp: this._pg('zprobe').up, pKey: this._pg('zprobe').key,
      pAll: function () { self._pickAll(); }, pNone: function () { self._pickNone(); }, pInvert: function () { self._pickInvert(); }, pRegion: function () { self._pickRegion(); },
      legend: legend.concat([{ key: 'chosen', word: 'chosen', col: 'var(--ink)', dash: '', cross: '', label: chosen.length + ' chosen', tour: 'legend-chosen', thick: true, sw: 2.6 }]),
      rowHv: rh, setRowH: function (e) { var x = numOf(e); if (x !== null) self.setState({ rowH: Math.max(16, Math.min(80, Math.round(x))) }); },
      zTimeShown: this._num(Math.round(zt.ta * 1000) / 1000) + '–' + this._num(Math.round((zt.ta + zt.tl) * 1000) / 1000) + ' s',
      stackRef: this._canvasRef('zstack'), zH: this._ZH(), zTotal: Math.max(this._ZH(), chosen.length * rh),
      zScroll: function (ev) { var t = ev && ev.currentTarget ? ev.currentTarget.scrollTop : 0; if (t !== s.zTop) self.setState({ zTop: t }); },
      sMoveX: function (ev) { var q2 = evPos(ev), i = Math.floor((q2[1] + self._zTop()) / rh), e = chosen[i]; if (e !== undefined && e !== s.hover) self.setState({ hover: e }); },
      sLeave: function () { if (s.hover !== null && s.hover !== undefined) self.setState({ hover: null }); },
      hoverShown: hvOk ? 'e ' + hv + ' · row ' + C0c[hv][0] + ', column ' + C0c[hv][1] + ' · x ' + C0c[hv][1] * pitch + ' µm, y ' + C0c[hv][0] * pitch + ' µm' : 'point at a row',
      capShown: chosen.length + ' of ' + allN + ' · ' + Math.min(chosen.length, this._inView().ids.length) + ' rows drawn, at most ' + this._CAP() + ' · scroll for all',
      stackStatus: { waiting: !!J.stack, waitLabel: J.stack ? 'Computing' : '', has: !!Rst && !J.stack && kind === 'raw', how: Rst ? (Rst.how === 'read' ? 'read from the saved results · ' + Rst.date : 'computed now · saved') : '' },
      ovlChips: part.subs.map(function (q2, k) { var on = self._ovl().indexOf(k) >= 0; return chip(String(k + 1), on, function () { var o = self._ovl().slice(), i = o.indexOf(k); if (i >= 0) { if (o.length > 1) o.splice(i, 1); } else o.push(k); self.setState({ ovl: o }); }); }),
      bigRef: this._canvasRef('zbig'), traceStatus: { waiting: !!J.ztrace, waitLabel: J.ztrace ? 'Computing' : '', has: !!Rzt && !J.ztrace, how: Rzt ? 'computed now · saved' : '' },
      pickNote: 'Which electrodes are drawn: a view choice; it changes nothing that enters the regions.', rowNote: 'The height of each row: a view choice.',
      ovlNote: 'Regions overlaid: a view choice.', stH: this._tH('zstack'), bgH: this._tH('zbig'),
      // D-236 V5.3: the panel as wide as the view; the probe a concealed panel over it, opened by the probe icon, with the
      // same gestures and the subregions' panel inside it
      zpW: geo.w + 26, zpHeight: this._zpH(geo.cs), regRight: 8 + geo.w + 26 + 8, regMaxH: Math.max(160, this._ZH() - 16),
      zpOn: stackish && !!s.zpick, zpId: Z === 'raw' ? 'pick-traces' : 'pick-raster', zpAria: 'Choose the electrodes on the probe', zpToggle: function () { self.setState({ zpick: !s.zpick, regOpen: null }); },
      zpClose: function () { self.setState({ zpick: false, regOpen: null }); }, zpBlur: this._pg('zprobe').blur, zpCount: chosen.length + ' of ' + allN + ' electrodes',
      zTip: this._tipOf('zprobe'), regOn: (s.regOpen || null) === 'zoom', regToggle: function () { self._regToggle('zoom'); }, regList: (s.regOpen || null) === 'zoom' ? this._regList().items : [], regNone: this._regList().none, regHasNone: this._regList().hasNone,
      tn: this._tnVals() }; this._hoverMove = zv.sMoveX; }
  // ---------------------------------------------------------------- D-232 V1: the settings menu
  var setOn = !!s.setMenu, closeSet = function () { self._setMenu(false); };
  var setLayers = layerTabs.map(function (q, i) { var nm = ['guided', 'standard', 'expert', 'author'][i]; return { id: 'settings-layer-' + nm, label: q.label, on: q.on, mark: q.on ? '●' : '', pick: q.pick }; });
  var setPals = palettes.map(function (q) { var nm = q.label.toLowerCase(); return Object.assign({}, q, { id: 'settings-palette-' + nm, mark: q.on ? '●' : '' }); });
  // ---------------------------------------------------------------- D-232 V2.3: the right menu
  var RM = this._rm(), rmSet = function (k) { return function () { var o = Object.assign({}, s.rm || {}); o[k] = !RM[k]; self.setState({ rm: o }); }; };
  var RMICON = { prep: 'M3 10h3l2-5 3 10 2-5h4', an: 'M4 16V9 M8 16V5 M12 16v-6 M16 16V7', view: 'M2 10s3-5 8-5 8 5 8 5-3 5-8 5-8-5-8-5z M10 8a2 2 0 1 0 0.01 0z' };
  var rmStrip = [['prep', 'Preprocessing'], ['an', 'Analysis'], ['view', 'Visualization']].map(function (q) { return { id: 'rmenu-strip-' + q[0], label: q[1], icon: RMICON[q[0]], pick: function () { var o = Object.assign({}, s.rm || {}); o.open = true; o[q[0]] = true; self.setState({ rm: o, page: null }); } }; });
  var preStale = this._preStale(), JP = J.preview || null, waitPre = !!(JP && JP.views.some(function (v) { return v === 'raw' || v === 'raster' || v === 'renv'; }) && pre);
  var runInfo = kind !== 'raw' ? 'spike trains as given · nothing to detect' : pre ? (waitPre ? 'Computing' : 'run · ' + (Rraw ? (R.raw.how === 'read' ? 'read from the saved results' : 'computed now') : 'computed now')) : preStale ? 'changed since the last run' : 'not run';
  var waitStats = !!(JP && JP.views.indexOf('stats') >= 0);
  var AN = [['rates', 'Firing rates', 'stat_firing_rate', 'M3 15l4-6 3 3 4-7 3 4'], ['bursts', 'Bursts', 'stat_burst', 'M2 14h2v-8h2v8h1 M10 14h1v-8h2v8h1v-8h2v8h2'], ['stats', 'Statistics', 'stats_boxplot', 'M5 4v3 M5 13v3 M3 7h4v6H3z M3 10h4 M14 3v4 M14 12v5 M12 7h4v5h-4z M12 9h4'], ['hist', 'Histograms', 'stat_well_summary', 'M3 16V11h3v5 M8 16V5h3v11 M13 16V8h3v8 M2 16.5h16']];
  var anIcons = AN.map(function (q) { var done = self._anDone(q[0]), stale = self._anStale(q[0]), computing = done && waitStats;
    return { k: q[0], id: 'an-' + q[0], tour: 'an-' + q[0], label: q[1], icon: q[3], on: done, dis: !pre || kind === 'trains' && false, state: computing ? 'Computing' : done ? 'done' : stale ? 'run again' : pre ? '' : 'after the detection',
      aria: q[1] + (done ? ', done' : pre ? ', run it' : ', needs the detection'), info: info(q[2], 'bar'), col: done ? 'var(--accent)' : 'var(--muted)', go: function () { self.setState({ anSel: q[0] }); if (self._route() === 'hpc') { if (!done && self._runChecked().indexOf(q[0]) < 0) self._runToggle(q[0]); self.setState({ runOpen: true, regOpen: null }); return; } if (self._runAn(q[0])) { var ex2 = { rates: 'map', bursts: 'raster', stats: 'stats', hist: 'well' }[q[0]]; self._ensureShown(ex2); } } }; });
  var BP = this._burstPar(), BPDEF = this._core().B.BURST_DEFAULT;
  var bparItems = this._BURSTPAR().map(function (q) { var v = BP[q[1]], rng = { a: [0.01, 1, 0.01], b: [0.01, 1, 0.01], g: [0.01, 1, 0.01], dmin: [0, 0.5, 0.01], m: [2, 10, 1] }[q[1]];
    return opt({ id: q[0], at: 'bar', key: 'bp-' + q[1], tour: 'ctl-' + q[0], shown: String(v) + (q[2] ? ' ' + q[2] : ''), isRange: true, min: rng[0], max: rng[1], step: rng[2], v: v,
      set: function (e) { var x = numOf(e); if (x === null) return; var o = Object.assign({}, s.bpar || {}); o[q[1]] = q[1] === 'm' ? Math.round(x) : Math.round(x * 100) / 100; self.setState({ bpar: o }); } }); });
  var wsm = this._wellSmooth(), wellItem = opt({ id: 'well_smooth', at: 'bar', key: 'wsm', tour: 'ctl-well_smooth', shown: wsm === null ? 'off' : 'c = ' + wsm, isChips: true, chips: [chip('Off', wsm === null, function () { self.setState({ wellSmooth: null }); }), chip('c = 1', wsm === 1, function () { self.setState({ wellSmooth: 1 }); }), chip('c = 0.5', wsm === 0.5, function () { self.setState({ wellSmooth: 0.5 }); })] });
  // the parameters of the analysis chosen (its icon pressed last), under the icons, from the standard layer
  var anSel = s.anSel || null, LST = this._statAvail(), PTS = this._statsPoints();
  var anPItems = !anSel || li < 1 ? [] : anSel === 'bursts' ? bparItems : anSel === 'hist' ? [wellItem]
    : anSel === 'rates' ? (LST.length ? [opt({ at: 'bar', id: 'map_statistic', key: 'anstat', tour: 'ctl-map_statistic', shown: nameOf(stNow.id), isChips: true, chips: LST.map(function (q) { return chip(nameOf(q.id), q.id === stNow.id, function () { self.setState({ mapStat: q.id }); }); }) })] : [])
    : [opt({ at: 'bar', id: 'stats_boxplot', name: 'Dots', key: 'andots', tour: 'ctl-stats_points', shown: PTS === 'all' ? 'every electrode' : 'beyond the whiskers', isChips: true, chips: [chip('All', PTS === 'all', function () { self.setState({ statsPoints: 'all' }); }), chip('Beyond the whiskers', PTS === 'beyond', function () { self.setState({ statsPoints: 'beyond' }); })] })];
  var anPHas = anPItems.length > 0, anPTitle = anSel ? { rates: 'Firing rates', bursts: 'Bursts', stats: 'Statistics', hist: 'Histograms' }[anSel] : '';
  var shownP = this._vis(), ANf = this._arrNow();
  var winToggles = this._procPanels().filter(function (p) { return p !== 'checks' || cs === 'known'; }).map(function (p) { var on = shownP.indexOf(p) >= 0, free = self._freeSlot(p);
    return { id: p, tour: 'win-' + p, label: REG[p].title + (p === 'raster' ? ' and traces' : ''), on: on, cls: on ? 'on' : '', tick: on ? '✓' : '', dis: !on && !free, tip: !on && !free ? 'no free place: choose another arrangement' : '', go: function () { if (on) { var k = Object.keys(ANf.slots).filter(function (q2) { return ANf.slots[q2] === p; })[0]; if (k) self._assign(k, null); } else if (free) self._assign(free, p); } }; });
  var presetChipsV = Object.keys(this._presets()).map(function (n) { return chip(n, self._presetK() === n, function () { self._pickPreset(n); }); });
  // ---------------------------------------------------------------- D-232 V2.5: the probe picker's popover
  var pkP = s.picker === 'raster' && panels.some(function (p) { return p.id === 'raster'; }), pkRect = pkP ? panels.filter(function (p) { return p.id === 'raster'; })[0] : null, pkG = this._pg('ppick');
  // the picker stays inside the raster panel: its probe as large as the panel leaves room for (the legend's lines, the
  // buttons, the header), scrolled when the panel is short
  var pkW0 = pkRect ? Math.min(pkRect.w - 8, 300) : 300, pkSize = pkRect ? Math.max(150, Math.min(264, Math.floor(pkW0 - 26), Math.floor(pkRect.h - GG.hdrH - 12 - 46 - 38 - 18))) : 240;
  var prR = panels.filter(function (p) { return p.id === 'probe'; })[0], RLm = prR && s.regOpen === 'probe' ? this._regList() : null, RW = 250, rX = 0;
  if (prR) { rX = prR.l + prR.w + 4; if (rX + RW > CB.w) rX = Math.max(0, prR.l - RW - 4); }
  var regMain = { on: !!RLm, x: Math.round(rX), y: prR ? Math.round(prR.t + GG.hdrH) : 0, w: RW, maxH: prR ? Math.max(160, Math.floor(CB.h - prR.t - GG.hdrH - 4)) : 300, list: RLm ? RLm.items : [], none: RLm ? RLm.none : '', hasNone: !!RLm && RLm.hasNone,
    side: prR && rX >= prR.l + prR.w ? 'right' : 'left' };
  return Object.assign({
    regMain: regMain, rp: this._runPanel(),
    regIcon: { a: this._regCols()[0], b: this._regCols()[1], c: this._regCols()[2] },
    // the settings menu (V1)
    layerName: layerTabs.filter(function (q) { return q.on; })[0].label, setOn: setOn, toggleSet: function () { self._setMenu(!setOn); }, closeSet: closeSet, setGear: this._gearRef(),
    setLayers: setLayers, setPals: setPals, setExplainOn: ex, setExplainLabel: ex ? 'on' : 'off', setExplain: function () { self.setState({ explain: !ex, sel: ex ? null : sel }); },
    setMotionOn: !this._paused(), setMotionLabel: this._paused() ? 'paused' : 'on', setMotion: function () { var v = !self._paused(); self.setState({ paused: v }); if (v) self._loopOff(); },
    // the right menu (V2.3)
    rmOpen: this._rmShown(), rmClosed: !this._rmShown(), rmW: this._rmW(), rmToggle: function () { if (!RM.open || !page) rmSet('open')(); if (page) self.setState({ page: null }); }, rmStrip: rmStrip, rmToggleAria: self._rmShown() ? 'Collapse the menu to its icons' : 'Open the menu',
    rmPrepOn: RM.prep, rmAnOn: RM.an, rmViewOn: RM.view, rmPrepChev: RM.prep ? '−' : '+', rmAnChev: RM.an ? '−' : '+', rmViewChev: RM.view ? '−' : '+', rmPrepT: rmSet('prep'), rmAnT: rmSet('an'), rmViewT: rmSet('view'), rmIcon: RMICON,
    prepGroups: prepGroups, prepRo: mode === 'loaded' ? 'read-only · loaded model' : edit ? 'editable' : 'read-only in this layer', isRawRec: kind === 'raw', notRawRec: kind !== 'raw',
    runLabel: self._route() === 'hpc' ? 'Prepare the job…' : pre && !preStale ? 'Run again' : 'Run', runGo: function () { if (self._route() === 'hpc') { self.setState({ runOpen: true, regOpen: null }); return; } if (pre) { self._force = 'raw'; self._nRe = (self._nRe || 0) + 1; self._bump(); } else self._runPre(); }, runInfo: runInfo, runInfoCol: preStale ? 'var(--flag)' : 'var(--muted)', runDis: kind !== 'raw' || waitPre,
    // the analyses' parameters from the standard layer (the guided layer: the icons alone)
    anIcons: anIcons, bparItems: bparItems, wellItem: wellItem, anParams: li >= 1, anPHas: anPHas, anPTitle: anPTitle, anPItems: anPItems,
    // V2.3, three stacked panes all in view: each open pane takes its share of the height (Preprocessing 5, Analysis 3,
    // Visualization 3) and never less than its heading and a usable body; a collapsed pane is its heading alone
    rmPrepFlex: RM.prep ? '5 1 0px' : '0 0 auto', rmAnFlex: RM.an ? '3 1 0px' : '0 0 auto', rmViewFlex: RM.view ? '3 1 0px' : '0 0 auto',
    rmPrepMin: RM.prep ? 150 : 0, rmAnMin: RM.an ? 140 : 0, rmViewMin: RM.view ? 130 : 0,
    setKey: function (ev) { self._setKey(ev); }, anNeedsPre: !pre, anNeedText: 'Run the detection first',
    winToggles: winToggles, presetChipsV: presetChipsV, openArrange2: function () { self.setState({ page: 'arrange' }); }, stageChips: stageChips, stageNowLabel: STN[stageNow], hasStages: kind === 'raw', ovSwitches: OVK.filter(function (k) { return self._ovExists(k); }).map(function (k) { return ovOpt(k, 'bar'); }), stageInfo: info('state_chain', 'bar'),
    // the picker (V2.5)
    pkOn: pkP, pkX: pkRect ? Math.round(pkRect.l + pkRect.w - pkW0 - 4) : 0, pkY: pkRect ? Math.round(pkRect.t + GG.hdrH + 4) : 0, pkW: pkW0, pkMaxH: pkRect ? Math.round(pkRect.h - GG.hdrH - 10) : 400, pkSize: pkSize, pkRef: this._canvasRef('ppick'),
    pkDown: pkG.down, pkMove: pkG.move, pkUp: pkG.up, pkLeave: pkG.leave, pkKey: pkG.key, pkCount: this._shown().length + ' of ' + rec.ids.length + ' electrodes', pkAll: function () { self._pickAll(); }, pkClear: function () { self._pickNone(); },
    pkClose: function () { self.setState({ picker: null }); }, pkRegOn: (s.regOpen || null) === 'pick', pkRegToggle: function () { self._regToggle('pick'); }, pkRegList: (s.regOpen || null) === 'pick' ? this._regList().items : [], pkRegNone: this._regList().none, pkRegHasNone: this._regList().hasNone, pkTip: this._tipOf('ppick'), pkBlur: this._pg('ppick').blur, pkAria: 'The probe, ' + rec.P + ' by ' + rec.P + ' electrodes; ' + this._shown().length + ' chosen. A click toggles one; a drag chooses a rectangle, Shift adds, Alt removes; arrows move, Space toggles.',
    pkHint: 'A click toggles an electrode; a drag selects a rectangle (Shift adds, Alt removes); arrows and Space from the keyboard.', pkInfo: info('raster_selection', 'pick'), pkExOn: ex && !!sel && selAt === 'pick' && pkP,
    tz: tz, zv: zv, dotLegend: 'detected spike', zoomOn: !!Z, notStack: !Z,
    geo: this._GEO(),
    onKey: function (ev) { if (!ev || ev.key !== 'Escape') return; var hit = true, S0 = self.state || {};
      if (S0.setMenu) self._setMenu(false);   // V1: Escape closes the settings menu; the focus returns to the gear
      else if (S0.recMenu || S0.wfMenu || S0.layerMenu || S0.palMenu) self.setState({ recMenu: false, wfMenu: false, layerMenu: false, palMenu: false });   // T7: Escape closes an open menu first
      else if (S0.runOpen) self.setState({ runOpen: false });   // V8.2: Escape closes the Run panel
      else if (S0.regOpen) self.setState({ regOpen: null });   // V5.2: Escape closes the regions panel
      else if (S0.zpick && self._zoomP()) self.setState({ zpick: false });
      else if (S0.picker) self.setState({ picker: null });
      else if (self.state && self.state.sel && self._explainOn()) self.setState({ sel: null }); else if (self.state && self.state.more) self.setState({ more: null }); else if (self._zoomP()) self.setState({ zoom: null }); else if (self._page()) self.setState({ page: null }); else hit = false;
      if (hit && ev.preventDefault) ev.preventDefault(); },
    setRoot: this._rootCb, rootCls: 'wb pal-' + pal + ' font-' + this._font().toLowerCase() + (this._paused() ? ' wb-still' : ''),
    // top bar
    layerTabs: layerTabs, palettes: palettes,
    // T5: below 1380 px the layers and the palettes collapse into two menus (the analysis frame's rule)
    layerNow: layerTabs.filter(function (q) { return q.on; })[0].label, layerMenuOn: !!s.layerMenu, toggleLayer: function () { self.setState({ layerMenu: !s.layerMenu, palMenu: false, recMenu: false, wfMenu: false }); },
    layerItems: layerTabs.map(function (q) { return { label: q.label, on: q.on, mark: q.on ? '✓' : '', pick: function () { q.pick(); self.setState({ layerMenu: false }); } }; }),
    palNow: palettes.filter(function (q) { return q.on; })[0], palMenuOn: !!s.palMenu, togglePal: function () { self.setState({ palMenu: !s.palMenu, layerMenu: false, recMenu: false, wfMenu: false }); },
    palItems: palettes.map(function (q) { return Object.assign({}, q, { pick: function () { q.pick(); self.setState({ palMenu: false }); } }); }), wfLabel: wfLabel, wfInfo: info('workflow_kind', 'bar'), wfMenuOn: !!s.wfMenu, wfItems: wfItems, toggleWf: function () { self.setState({ wfMenu: !s.wfMenu }); },
    analysisHover: 'Open the data-analysis layout. The selection is not carried over.',
    explainOn: ex, explainLabel: ex ? 'Explanations on' : 'Explanations off', toggleExplain: function () { self.setState({ explain: !ex, sel: ex ? null : sel }); },
    paused: this._paused(), pauseLabel: this._paused() ? 'Resume motion' : 'Pause motion', togglePause: function () { var v = !self._paused(); self.setState({ paused: v }); if (v) self._loopOff(); },
    // rail and sheet
    recName: recName, recMany: recs.length > 1, recOne: recs.length <= 1, recMenuOn: !!s.recMenu && recs.length > 1, recList: recList, toggleRec: function () { self.setState({ recMenu: !s.recMenu }); }, recInfo: info('selected_recording', 'bar'),
    sbTour: this._tourOn(), sbTourText: 'tutorial data', setCentre: this._centreCb(),
    railItems: railItems, tourMenuOn: page === 'tours', pgTours: page === 'tours', toursOn: page === 'tours', toursBar: page === 'tours' ? 'var(--accent)' : 'transparent', toggleMenu: function () { self.setState({ page: page === 'tours' ? null : 'tours', sel: null }); }, tourItems: tourItems, tourDataS: segs(TT.data || ''),
    sheetOn: !!page, sheetW: this._sheetW(), sheetTitle: pageDef ? pageDef[1] : page === 'tours' ? 'Tutorials' : '', closeSheet: function () { self.setState({ page: null, sel: null }); },
    pgMeta: page === 'meta', pgState: page === 'state', pgSettings: page === 'settings', pgComply: page === 'comply', pgArrange: page === 'arrange',
    showExSheet: exInSheet, showExBar: exInBar, exClose: function () { self.setState({ sel: null }); },
    // centre
    panels: panels, noPanels: !panels.length && !Z, emptyText: 'No panel is placed', openArrange: function () { self.setState({ page: 'arrange' }); },
    // Settings
    groups: groups, roLabel: mode === 'loaded' ? 'read-only · loaded model' : edit ? 'editable' : 'read-only in this layer', spanInfo: info('preview_span'), spanShown: this._num(sp.t0, 1) + '–' + this._num(sp.t0 + sp.len, 1) + ' s',
    // G5: the span is one slider with two handles (its start and its end); its length stays within the limits
    spanA: sp.t0, spanB: Math.round((sp.t0 + sp.len) * 1000) / 1000, spanT: Math.floor(sp.T * 10) / 10, spanStep: 0.1, spanAShown: this._num(sp.t0, 1) + ' s', spanBShown: this._num(sp.t0 + sp.len, 1) + ' s',
    setA: function (e) { var x = numOf(e); if (x === null) return; var end = sp.t0 + sp.len, a = Math.max(0, Math.min(end - Lm.min, x)); if (end - a > Lm.max) end = a + Lm.max; self.setState({ t0: Math.round(a * 1000) / 1000, len: Math.round((end - a) * 1000) / 1000 }); },
    setB: function (e) { var x = numOf(e); if (x === null) return; var a = sp.t0, end = Math.min(sp.T, Math.max(a + Lm.min, x)); if (end - a > Lm.max) a = end - Lm.max; self.setState({ t0: Math.round(a * 1000) / 1000, len: Math.round((end - a) * 1000) / 1000 }); },
    spanAAria: 'Start of the span', spanBAria: 'End of the span',
    ovCanvas: this._canvasRef('overview'), ovStatus: statusOf('overview'),
    ovAria: 'The whole recording, ' + this._num(sp.T, 0) + ' s; the span ' + this._num(sp.t0, 1) + ' to ' + this._num(sp.t0 + sp.len, 1) + ' s shaded',
    cacheInfo: info('cache_folder'), cachePath: cacheDir, cacheTag: li >= 2 ? 'proposed layout' : 'saved here',
    canApply: nSub > 0 && !JA, applyLabel: JA ? 'Applying…' : 'Apply to the whole recording', applyNow: function () { self._apply(); },
    applyWaiting: !!JA, applyWait: JA ? 'Computing' : '', applyDone: !!ap && !JA, applyHow: ap ? (ap.how === 'read' ? 'read from the saved results · ' + ap.date : 'computed now · saved') : '',
    applySummary: ap ? ap.summary.regions + ' regions × ' + ap.summary.perRegion + ' windows = (' + ap.summary.windows + ', 1, ' + this._num(ap.summary.W) + ')' : '', applyWhere: cacheDir + 'extraction/',
    applyRecompute: function () { self._forceApply = true; self._apply(); }, applyNone: !ap && !JA, applyNoneLabel: 'not applied to this recording yet', applyInfo: info('cache_folder'),
    cfgInfo: info('config_block'), cfgJson: JSON.stringify(this._block(), null, 2), cfgValidText: probs.length ? probs.length + ' problem' + (probs.length > 1 ? 's' : '') : 'extraction block valid',
    cfgProbs: probs.map(function (t) { return { text: t }; }), cfgHasProbs: ex && probs.length > 0, cfgCopy: function () { self._copy(); }, cfgCopyLabel: s.copied ? 'Copied' : 'Copy',
    cfgWhere: 'It goes into the project’s configuration, here or on a cluster; the one call that would take it, python -m sbitool run <project>.json, is proposed.',
    cfgNote: 'extraction = the bundle’s block · W and “_proposed” beside it', cfgHasNote: li >= 2,
    // Compliance
    cOff: cs === 'off', cNone: cs === 'none', cKnown: cs === 'known', cTitle: cTitle, cCol: cs === 'known' ? (CPok ? 'var(--ok)' : 'var(--flag)') : cs === 'none' ? 'var(--flag)' : 'var(--muted)', cInfo: info('compliance_status'),
    refInfo: info('reference_simulated_data'), refChips: [chip('No simulated data', this._ref() === 'none', function () { self.setState({ reference: 'none' }); }), chip('The simulated bank', this._ref() === 'bank', function () { self.setState({ reference: 'bank' }); })],
    protoLabel: 'what was given', fixItem: srcItems[1],
    codeRowsC: rows.filter(function (r) { return r.cls === 'code'; }), propRowsC: rows.filter(function (r) { return r.cls === 'prop'; }), noneRowsC: rows.filter(function (r) { return r.cls === 'none'; }),
    codeClass: 'Refused by the code', propClass: 'Compared here · proposed', noneClass: 'Not recorded by the bank', codeCite: '', propCite: '',
    hasReasons: ex && reasons.length > 0, reasons: reasons.map(function (t) { return { textS: segs(t) }; }),
    // Metadata
    metaQ: s.metaQ || '', setMetaQ: function (e) { self.setState({ metaQ: e && e.target ? String(e.target.value) : '' }); }, metaGroups: metaGroups, metaIsRaw: kind === 'raw', metaNoSi: kind !== 'raw',
    metaNoSiText: 'No SpikeInterface object exists for a recording that arrives as spike trains: this is the tool’s own Recording.', chTable: chTable, chInfo: info('meta_channels'),
    
    // State
    stInfo: info('state_chain'), stFiltInfo: info('state_is_filtered'), stIsRaw: kind === 'raw', stNoSi: kind !== 'raw', stNoSiText: 'spike trains as given · no SpikeInterface chain',
    stSteps: chain ? chain.steps.map(function (q2, i) { var cls = q2['class'].split('.').pop(), fn = { BandpassFilterRecording: 'bandpass_filter', CommonReferenceRecording: 'common_reference' }[cls], PL = fn ? LB.steps[fn].params : {};
      var av = function (k) { var a = q2.args.filter(function (x) { return x.key === k; })[0]; return a ? a.value : ''; };
      var title = cls === 'BandpassFilterRecording' ? 'Band-pass ' + Number(av('freq_min')) + '–' + Number(av('freq_max')) + ' Hz, order ' + av('filter_order')
        : cls === 'CommonReferenceRecording' ? 'Reference: ' + av('operator').replace(/'/g, '') + ' per probe row' : ((LB.steps[cls] || {}).name || self._pretty(cls));
      return { n: String(i + 1), cls: title, full: q2['class'], showFull: libOn, filt: q2.is_filtered === 'True' ? 'filtered' : 'not filtered', tour: 'chain-' + i,
        args: q2.args.map(function (a) { return self._argRow(a, PL, libOn); }), hasArgs: li >= 1 && q2.args.length > 0 }; }) : [],
    stFiltered: chain ? (chain.is_filtered === 'True' ? 'yes' : 'no') : '', stFilteredShow: li >= 1 && !!chain, stFilteredLib: chain ? 'is_filtered() = ' + chain.is_filtered : '', stProposed: li >= 2 && !!chain && chain.steps.length > 1,
    stShowPipe: li >= 2 && !!chain, stPipe: chain ? chain.pipeline : '',
    toolSteps: toolSteps,
    // Arrangement
    miniSlots: miniSlots, miniAspect: Math.round(CB.h / CB.w * 10000) / 100, thumbs: thumbs, panelList: panelList, presetChips: presetChips, arrInfo: info('panel_arrangement'), presetInfo: info('arrangement_preset'),
    slotSelLabel: slotSel ? 'slot ' + slotSel.slice(1) + ' · choose a panel' : 'choose a slot', resetArr: function () { self._pickPreset(self._panelsReg()['default'].bench); }, showArrJson: li >= 2, arrJson: arrJson,
    // status bar
    sbRec: recName + ' · ' + this._num(this._recMeta().T) + ' s', sbSpan: 'span ' + this._num(sp.t0, 1) + '–' + this._num(sp.t0 + sp.len, 1) + ' s', stepsChips: stepsChips,
    sbHasMark: cs !== 'off', sbMark: cs === 'none' ? 'No simulated data given: nothing is checked' : cs === 'known' ? (CPok ? '✓ complies' : codeOk ? '✗ differs (proposed check)' : '✗ refused by the code') : '',
    sbMarkCol: cs === 'none' ? 'var(--flag)' : CPok ? 'var(--ok)' : 'var(--flag)', openComply: function () { self.setState({ page: 'comply' }); },
    busy: busy, busyLabel: busy ? 'Computing' : '', spinRef: this._canvasRef('spin'), spinVis: busy ? 'visible' : 'hidden',
    // the coach card and the ring
    tourOn: tv.on, tTitle: tv.title, tCount: tv.on ? 'Step ' + tv.count : '', tStepTitle: tv.stepTitle, tTextS: segs(tv.text),
    tHasAction: tv.hasAction, tWaiting: tv.waiting, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast, tCanBack: tv.on && !tv.isFirst,
    tDo: function () { var a = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a) a(); },
    tNext: function () { self.setState({ tour: TR.next(TT, tst), ring: null }); }, tBack: function () { self.setState({ tour: TR.prev(TT, tst), ring: null }); },
    tEnd: function () { self.setState({ tour: null, ring: null }); },
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0, coachX: slot.x, coachY: slot.y, coachW: slot.w, coachH: slot.h
  }, exVals);
}
}
