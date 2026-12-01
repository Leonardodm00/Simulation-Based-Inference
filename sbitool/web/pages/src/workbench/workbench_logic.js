// The preprocessing workbench (specs/SPEC.md blocks 52 and 53, block 53; CONTRACT.md D-207, D-218, D-221 with
// rounds 3 and 4, D-223 with rounds 6 and 7). A PORT of the approved frame docs/tool/prototype/frames/bench/
// (bench_logic.js: state, pages, panels, options, arrangements, layers; gen_bench.py: markup and style) onto live
// data: NO data and NO computation here -- every number comes from the workbench engine (block 68, 73, 74) through
// block 51's data layer (props.data.get, props.api.call / api.job), every drawing is block 72's window.SbiDraw. A
// setting is changed by sending it to the engine (set_settings); the stale names it answers invalidate the data
// layer's keys; what it refuses is shown beside the control, which goes back to the value in force.
// The page computes geometry only: the arrangement's slots (bench_core.js arrLayout, bandLayout, slotFracs,
// placeKeep, ported), a canvas's size, a pixel width to ask for.
// Classic JS (the runtime's helmet loads no script: the logic stays in this one file), pure ASCII, LF only.
class Component extends DCLogic {
constructor(props) {
  super(props);
  var self = this;
  this.state = { rec: null, page: null, more: null, zoom: null, preset: null, arr: null, slots: null, slotSel: null,
    rView: null, showThr: true, showWin: null, showBursts: false, rawMode: 'auto', span: null, tw: null,
    mapStat: 'rate_hz', mapMode: 'cells', mapSmooth: 0, statsPoints: 'all', cmp: [], workflow: 'quick',
    sidecar: null, sidecarIn: '', drafts: {}, errs: {}, settingsNow: null, sel: null, selAt: null, metaQ: '',
    recMenu: false, wfMenu: false, hover: null, probeTool: 'exclude', chosen: [], applyErr: null, applyBusy: false,
    copied: false, cw: 0, ch: 0, mine: this._loadMine(), shared: null, sharedErr: null, mapLH: null, boxTop: {} };
  this._cv = {}; this._hits = {}; this._refs = {}; this._timers = {}; this._raf = 0; this._t0 = 0; this._wheel = {};
  this._diag = { drawn: {}, panels: {}, sets: [], jobs: [] };
  // for the checks: the client point of electrode e's cell on the probe or the map (the hit regions of the drawing)
  this._diag.cellXY = function (panel, e) { var h = self._hits[panel], el = self._cv[panel]; if (!h || !h.cells || !el) return null;
    var q = h.cells.filter(function (c) { return +c.e === +e; })[0]; if (!q) return null; var r = el.getBoundingClientRect(), cs = h.geo.cs; return { x: r.left + q.x + cs / 2, y: r.top + q.y + cs / 2 }; };
  if (typeof window !== 'undefined') { window.__app = window.__app || {}; window.__app.workbench = this._diag; }
  this.setRoot = function (el) { self._root = el; };
  this.setCentre = function (el) {
    if (self._ro) { self._ro.disconnect(); self._ro = null; }
    self._centre = el;
    if (el && typeof ResizeObserver !== 'undefined') {
      self._ro = new ResizeObserver(function () { self._measure(); });
      self._ro.observe(el);
    }
    if (el) self._measure();
  };
  this.setSpin = function (el) { self._spinEl = el; };
  this.onKey = function (e) {
    if (!e || e.key !== 'Escape') return;
    var s = self.state;
    if (s.recMenu || s.wfMenu) self.setState({ recMenu: false, wfMenu: false });
    else if (s.sel) self.setState({ sel: null, selAt: null });
    else if (s.more) self.setState({ more: null });
    else if (s.zoom) self.setState({ zoom: null });
    else if (s.page) self.setState({ page: null });
  };
  this.toggleRec = function () { self.setState({ recMenu: !self.state.recMenu, wfMenu: false }); };
  this.toggleWf = function () { self.setState({ wfMenu: !self.state.wfMenu, recMenu: false }); };
  this.closeSheet = function () { self.setState({ page: null, sel: null, selAt: null }); };
  this.exClose = function () { self.setState({ sel: null, selAt: null }); };
  this.openArrange = function () { self.setState({ page: 'arrange' }); };
  this.setMetaQ = function (e) { self.setState({ metaQ: e && e.target ? e.target.value : '' }); };
  this.setA = function (e) { self._spanInput(0, e); };
  this.setB = function (e) { self._spanInput(1, e); };
  this.applyNow = function () { self._apply(); };
  this.cfgCopy = function () { self._copy(); };
  this._docKey = function (e) { self.onKey(e); };
}

// ------------------------------------------------------------------ constants of the layout (bench_logic.js)
_GEO() { return { barH: 40, statusH: 30, railW: 52, hdrH: 34, inset: 6, pad: 3, legendH: 22, scaleH: 22 }; }
_PAGES() { return [['meta', 'Metadata', 460], ['state', 'State', 460], ['settings', 'Settings', 360], ['comply', 'Compliance', 360], ['arrange', 'Arrangement', 360]]; }
_ICON() { return { meta: 'M5 4h10v12H5z M7 7h6 M7 10h6 M7 13h4', state: 'M4 5h3v3H4z M4 12h3v3H4z M5.5 8v4 M10 6.5h6 M10 13.5h6',
  settings: 'M4 6h12 M4 10h12 M4 14h12 M8 4v4 M13 8v4 M6 12v4', comply: 'M4 10l4 4 8-8', arrange: 'M3 4h6v5H3z M11 4h6v5h-6z M3 11h6v5H3z M11 11h6v5h-6z' }; }
// The workflows offered here (the chooser's other workflows are not built, SPEC blocks 52 and 53): only
// "Preprocess a recording" has no inference, where the compliance check is not part of the workflow.
_WF() { return [['quick', 'Preprocess and infer'], ['prepro', 'Preprocess a recording']]; }
// The statistics (block 70's keys) with their explanation ids, the ramp of their family (rates and counts seq1,
// bursts seq2, intervals and regularity seq3) and the first layer that lists them (bench_logic.js _STATS).
_STATS() { return [
  { key: 'n', id: 'stat_spike_count', fam: 'seq1', min: 0, dig: 0 }, { key: 'rate_hz', id: 'stat_firing_rate', fam: 'seq1', min: 0 },
  { key: 'isi_cv', id: 'stat_cv_isi', fam: 'seq3', min: 1 }, { key: 'mean_isi_s', id: 'stat_mean_isi', fam: 'seq3', min: 1 },
  { key: 'burst_rate_per_min', id: 'stat_burst', fam: 'seq2', min: 1 }, { key: 'burst_spike_fraction', id: 'stat_burst_spike_fraction', fam: 'seq2', min: 2 },
  { key: 'burst_count', id: 'stat_burst_count', fam: 'seq2', min: 2, dig: 0 },
  { key: 'noise_level', id: 'stat_noise_level', fam: 'seq1', min: 2, raw: true }, { key: 'amp_median', id: 'stat_peak_amplitude', fam: 'seq1', min: 2, raw: true } ]; }
// what each stale name of set_settings (block 68) makes the page ask again; every change also re-reads the
// description, the state, the configuration and the compliance. The map, the box plots and the status leave out
// the electrodes outside the rate thresholds (block 74), so a change of the regions' settings reaches them too.
_STALE() { var all = ['wb-desc?', 'wb-state?', 'wb-cfg?', 'wb-comply?', 'wb-status?', 'wb-spikes?', 'wb-bursts?', 'wb-boxes?', 'wb-map?', 'wb-raw?', 'wb-regions?', 'wb-trace?', 'wb-win?', 'wb-detect?'];
  return { spikes: all, statistics: ['wb-boxes?', 'wb-map?', 'wb-status?'], regions: ['wb-regions?', 'wb-trace?', 'wb-status?', 'wb-map?', 'wb-boxes?'],
    trace: ['wb-trace?'], windows: ['wb-win?'], always: ['wb-desc?', 'wb-state?', 'wb-cfg?', 'wb-comply?'] }; }

// ------------------------------------------------------------------ props, layers, explanations
_layer() { var L = this.props.layer; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
_C() { return this.props.colors || null; }
_explainOn() { return !!this.props.explain; }
// shared/explain_rt.js explainFor, as the frames inline it (the texts are shared/explain.json)
_explain(id) {
  var S = this.state.shared, DB = S ? S.explain : null, p = DB && DB.params ? DB.params[id] : null, k = this._li();
  if (!p) return { found: false, name: id, unit: '', sections: [] };
  var N = DB.names || {}, nm = function (t) { return typeof t === 'string' ? t.replace(/@(A\d+)@/g, function (m, a) { return N[a] || a; }).replace(/[_^]\{([^}]*)\}/g, '$1') : t; };
  var s = [{ label: 'What it does', text: p.guided }];
  if (k >= 1 && p.standard) s.push({ label: 'Works together with', text: p.standard.interacts }, { label: 'What it changes', text: p.standard.changes }, { label: 'Typical values', text: p.standard.typical });
  if (k >= 2 && p.expert) s.push({ label: 'In formulas', text: p.expert.math }, { label: 'Range in the code', text: p.expert.range }, { label: 'Where the code reads it', text: p.expert.code });
  if (k >= 3 && p.author) s.push({ label: 'In the bundle', text: p.author.bundle }, { label: 'Must match', text: p.author.match });
  return { found: true, name: nm(p.name), unit: p.unit || '', sections: s.filter(function (x) { return x.text; }).map(function (x) { return { label: x.label, text: nm(x.text) }; }) };
}
_name(id) { return this._explain(id).name; }
// an "i": shown with Explanations on; it selects the explanation where it is (C14: the sheet's foot, the popover's
// foot, else the card above the status bar)
_info(id, at) { var self = this, s = this.state, on = s.sel === id && s.selAt === at;
  return { show: this._explainOn(), aria: 'Explain ' + this._name(id), on: on, go: function () { self.setState(on ? { sel: null, selAt: null } : { sel: id, selAt: at }); } }; }
_exOf(at) { var s = this.state; if (!this._explainOn() || !s.sel || s.selAt !== at) return { on: false, title: '', unit: '', sections: [] };
  var X = this._explain(s.sel); return { on: true, title: X.name, unit: X.unit, sections: X.sections }; }

// ------------------------------------------------------------------ numbers as text (G4b, R8)
_f6(v) { if (v === null || v === undefined || (typeof v === 'number' && !isFinite(v))) return '\u2013'; if (typeof v !== 'number') return String(v); return String(Number(v.toPrecision(6))); }
_count(n) { var s = String(Math.round(n)); return s.replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009'); }
_t3(t) { return (+t).toFixed(3); }
_plain(v, unit) {
  var self = this, u = unit ? ' ' + unit : '';
  if (v === null || v === undefined) return '\u2013';
  if (v === true) return 'yes'; if (v === false) return 'no';
  if (typeof v === 'number') return (Number.isInteger(v) && Math.abs(v) >= 1000 ? this._count(v) : this._f6(v)) + u;
  if (typeof v === 'string') return v;
  if (Array.isArray(v) || (v && v.shape)) { var n = v.length; if (n === 0) return 'none'; if (n > 8) return this._count(n) + ' values';
    return Array.prototype.map.call(v, function (x) { return typeof x === 'object' && x !== null ? JSON.stringify(x) : self._plain(x); }).join(', ') + u; }
  if (typeof v === 'object') { if (v.shape && v.dtype) return v.shape.join(' x ') + ' values'; return Object.keys(v).length ? JSON.stringify(v) : 'none'; }
  return String(v);
}
// a value as Python prints it (expert and author layers), when the engine gives no repr: JSON's spelling mapped
_py(v) { if (v === null || v === undefined) return 'None'; if (v === true) return 'True'; if (v === false) return 'False';
  if (typeof v === 'string') return "'" + v + "'"; if (typeof v === 'number') return Number.isInteger(v) ? String(v) : String(v);
  return JSON.stringify(v).replace(/\btrue\b/g, 'True').replace(/\bfalse\b/g, 'False').replace(/\bnull\b/g, 'None'); }
_pretty(k) { var s = String(k).replace(/_/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1); }

// ------------------------------------------------------------------ the data layer (block 51)
// The engine has ONE current recording (block 68): an open() that changes it is made only when nothing else is in
// flight, and no other request is sent until it is done (the gate), so that no answer is ever of another recording.
_quiet() { var d = this.props.data, api = this.props.api; return d.pending() === 0 && !(api.running && api.running() > 0) && !this.state.applyBusy; }
_gateNow() { var r = this._recName(); if (!r) return false; var need = this._engineCur !== r || this._cmpList().some(function (n) { return !(this._opened || {})[n]; }, this);
  if (!need) return false;
  if (!this._switching) { if (this._quiet()) this._switch(r); else { var self = this; if (!this._timers.gate) this._timers.gate = setTimeout(function () { self._timers.gate = 0; self.forceUpdate(); }, 120); } }
  return true; }
_switch(r) { var self = this, api = this.props.api, todo = this._cmpList().filter(function (n) { return n !== r && !(self._opened || {})[n]; }), chain = Promise.resolve();
  this._switching = true; this._opened = this._opened || {};
  this._otherDesc = this._otherDesc || {};
  todo.forEach(function (n) { chain = chain.then(function () { return api.call('workbench', 'open', { name: n }); }).then(function (dn) { self._opened[n] = true; self._otherDesc[n] = dn; }); });
  chain.then(function () { return api.call('workbench', 'open', { name: r }); }).then(function () { self._engineCur = r; self._opened[r] = true; },
    function (err) { self._switchErr = self._line(err && err.error ? err.error : err); self._engineCur = r; })
    .then(function () { self._switching = false; self._inv(['wb-desc?']); self.forceUpdate(); }); }
_get(key, method, args, job) { var api = this.props.api, self = this;
  if (this._gate && key !== 'wb-recs?') return { state: 'computing', value: undefined, error: null };
  return this.props.data.get(key, function () { self._diag.jobs.push(method); return job ? api.job('workbench', method, args || {}) : api.call('workbench', method, args || {}); }); }
_getF(key, fetch) { if (this._gate) return { state: 'computing', value: undefined, error: null }; return this.props.data.get(key, fetch); }
_prev(key) { return this.props.data.previous(key); }
_inv(list) { var d = this.props.data; list.forEach(function (p) { d.invalidate(p); }); }
_k(fam, o) { return 'wb-' + fam + '?' + JSON.stringify(o); }
_line(err) { return String(err || '').split('\n')[0]; }

// ------------------------------------------------------------------ the recording, the span, the detection in force
_recs() { var e = this._get('wb-recs?', 'recordings', {}); return e.state === 'ready' ? e.value : (this._prev('wb-recs?') || null); }
_recName() { var R = this._recs(), s = this.state; if (!R || !R.length) return null; if (s.rec && R.some(function (r) { return r.name === s.rec; })) return s.rec; return R[0].name; }
// describe() of the current recording, through open (which makes it the engine's current one and answers describe)
_descE() { var r = this._recName(); if (!r) return null; if (this._switchErr && this._engineCur === r) return { state: 'error', error: this._switchErr };
  return this._get(this._k('desc', { r: r }), 'describe', {}); }
// the description: the fresh answer, else (while it is asked again after a change) the last one of this recording
_desc() { var e = this._descE(), r = this._recName(); if (e && e.state === 'ready' && e.value && e.value.name === r) return e.value;
  var p = this._prev(this._k('desc', {})); return p && p.name === r ? p : null; }
_fresh() { var e = this._descE(); return !!(e && e.state === 'ready' && e.value && e.value.name === this._recName()); }
_settings() { var d = this._desc(), s = this.state.settingsNow; return s || (d ? d.settings : null); }
_kind() { var d = this._desc(); return d ? d.kind : null; }
_spanDef(T, kind) { return [0, Math.min(T, kind === 'raw' ? 10 : 60)]; }
_span() { var d = this._desc(); if (!d) return null; var T = d.duration_s, s = this.state.span, sp = s && s.rec === d.name ? [s.t0, s.t1] : this._spanDef(T, d.kind);
  var t0 = Math.max(0, Math.min(T, sp[0])), t1 = Math.max(t0, Math.min(T, sp[1])); if (t1 - t0 < 1e-3) { t1 = Math.min(T, t0 + Math.min(T, 0.5)); t0 = Math.max(0, t1 - Math.min(T, 0.5)); }
  return { t0: Math.round(t0 * 1000) / 1000, t1: Math.round(t1 * 1000) / 1000, T: T }; }
// the time view inside the span (D-211: wheel zoom, drag, double click fits; C9: view state)
_tw() { var sp = this._span(); if (!sp) return null; var w = this.state.tw, L = sp.t1 - sp.t0, l = w && w.k === sp.t0 + ':' + sp.t1 ? Math.max(Math.min(L, 0.005), Math.min(L, w.l)) : L, a = w && w.k === sp.t0 + ':' + sp.t1 ? w.a : sp.t0;
  a = Math.max(sp.t0, Math.min(sp.t1 - l, a)); return { a: a, b: a + l, l: l, fit: Math.abs(l - L) < 1e-9 }; }
_setTw(a, l) { var sp = this._span(); if (!sp) return; this.setState({ tw: { k: sp.t0 + ':' + sp.t1, a: a, l: l } }); }
// the detection in force covers the span asked (block 68: the whole's, else the preview's span)
_covered() { var d = this._desc(), sp = this._span(); if (!d || !sp || !this._fresh()) return false; if (d.kind !== 'raw') return true; var det = d.detected || {};
  if (det.scope === 'whole') return true; return det.scope === 'span' && det.span && det.span[0] <= sp.t0 + 1e-9 && sp.t1 <= det.span[1] + 1e-9; }
// The live preview (D-207, D-210): a raw recording whose detection in force does not cover the span is detected on
// the span in view (detect(t0, t1) as a job); a change of the band-pass, the reference or the detection drops the
// detection in force (block 68), so it is tried on the span first.
_detectE() { var d = this._desc(), sp = this._span(), self = this; if (!d || d.kind !== 'raw' || !this._fresh() || this._covered()) return null;
  var key = this._k('detect', { r: d.name, t0: sp.t0, t1: sp.t1 }), api = this.props.api;
  return this._getF(key, function () { self._diag.jobs.push('detect'); return api.job('workbench', 'detect', { t0: sp.t0, t1: sp.t1 }).then(function (v) { self._afterDetect(); return v; }); }); }
_afterDetect() { var S = this._STALE(); this._inv(S.spikes.filter(function (p) { return p !== 'wb-detect?'; })); this.forceUpdate(); }
_ready() { var d = this._desc(); if (!d || !this._fresh()) return false; if (d.kind !== 'raw') return true; return this._covered(); }

// ------------------------------------------------------------------ settings (block 68's set_settings)
_editable() { return this._layer() === 'author'; }
_send(item, changes) {
  var self = this, api = this.props.api; this._diag.sets.push(changes);
  return api.call('workbench', 'set_settings', { changes: changes }).then(function (stale) {
    var S = self._STALE(), pre = S.always.slice(); (stale || []).forEach(function (n) { (S[n] || []).forEach(function (p) { if (pre.indexOf(p) < 0) pre.push(p); }); });
    self._diag.stale = stale; self._inv(pre);
    return api.call('workbench', 'settings', {}).then(function (st) { var dr = Object.assign({}, self.state.drafts), er = Object.assign({}, self.state.errs);
      Object.keys(dr).forEach(function (k) { if (k.indexOf(item + ':') === 0) delete dr[k]; }); delete er[item]; self.setState({ settingsNow: st, drafts: dr, errs: er }); });
  }, function (err) { var dr = Object.assign({}, self.state.drafts), er = Object.assign({}, self.state.errs);
    Object.keys(dr).forEach(function (k) { if (k.indexOf(item + ':') === 0) delete dr[k]; }); er[item] = self._line(err && err.error ? err.error : err); self.setState({ drafts: dr, errs: er }); });
}
_steps() { var s = this._settings(); return s && s.preprocessing ? s.preprocessing : []; }
_bp() { return this._steps().filter(function (q) { return q.name === 'bandpass_filter'; })[0] || null; }
_ref() { return this._steps().filter(function (q) { return q.name === 'common_reference'; })[0] || null; }
// the chain sent: the band-pass first, then the reference (the order of the contract's chain, T1)
_chainWith(bp, ref) { var out = []; if (bp) out.push(bp); if (ref) out.push(ref); return out.length ? out : null; }
// a number typed into a control: kept as a draft, sent 700 ms after the last key (or at Enter)
_numCtl(item, id, label, v, step, dis, build) { var self = this, dk = item + ':' + id, dr = this.state.drafts;
  var commit = function () { var d = self.state.drafts[dk]; if (d === undefined) return; if (self._timers[dk]) { clearTimeout(self._timers[dk]); self._timers[dk] = 0; }
    var x = d === '' ? null : Number(d); if (d !== '' && !isFinite(x)) { var er = Object.assign({}, self.state.errs); er[item] = 'not a number: ' + d; var dr2 = Object.assign({}, self.state.drafts); delete dr2[dk]; self.setState({ errs: er, drafts: dr2 }); return; }
    self._send(item, build(x)); };
  return { id: id, label: label, step: step, dis: dis, aria: label || this._name(item), v: dr[dk] !== undefined ? dr[dk] : (v === null || v === undefined ? '' : v),
    set: function (e) { var val = e && e.target ? e.target.value : ''; var d2 = Object.assign({}, self.state.drafts); d2[dk] = val; self.setState({ drafts: d2 });
      if (self._timers[dk]) clearTimeout(self._timers[dk]); self._timers[dk] = setTimeout(commit, 700); },
    key: function (e) { if (e && e.key === 'Enter') { if (e.preventDefault) e.preventDefault(); setTimeout(commit, 0); } } }; }
_toggleExcluded(e) { var s = this._settings(); if (!s) return; var x = (s.excluded || []).slice(), i = x.indexOf(e); if (i >= 0) x.splice(i, 1); else x.push(e); x.sort(function (a, b) { return a - b; });
  this._send('excluded_electrodes', { excluded: x }); }

// ------------------------------------------------------------------ the span (G5: one slider with two handles)
_spanInput(which, e) { var self = this, sp = this._span(), d = this._desc(); if (!sp || !d) return; var v = Number(e && e.target ? e.target.value : NaN); if (!isFinite(v)) return;
  var t0 = which === 0 ? Math.min(v, sp.t1 - 0.01) : sp.t0, t1 = which === 1 ? Math.max(v, sp.t0 + 0.01) : sp.t1;
  this._spanDraft = { rec: d.name, t0: Math.round(t0 * 1000) / 1000, t1: Math.round(t1 * 1000) / 1000 };
  if (this._timers.span) clearTimeout(this._timers.span);
  this._timers.span = setTimeout(function () { self._timers.span = 0; var x = self._spanDraft; self._spanDraft = null; if (x) self.setState({ span: x, tw: null }); }, 350);
  this.forceUpdate(); }

// ------------------------------------------------------------------ Apply, copy
_apply() { var self = this, d = this._desc(), api = this.props.api; if (!d || d.kind !== 'raw' || this.state.applyBusy) return;
  this.setState({ applyBusy: true, applyErr: null }); this._diag.jobs.push('detect-whole');
  api.job('workbench', 'detect', {}).then(function () { self._afterDetect(); self.setState({ applyBusy: false }); },
    function (err) { self.setState({ applyBusy: false, applyErr: self._line(err && err.error ? err.error : err) }); }); }
_copy() { var self = this, c = this._cfgE(); if (!c || c.state !== 'ready') return; var txt = JSON.stringify(c.value, null, 2);
  var done = function () { self.setState({ copied: true }); setTimeout(function () { self.setState({ copied: false }); }, 1500); };
  try { if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done, done); else done(); } catch (e) { done(); }
  this._diag.copied = txt; }
_cfgE() { var d = this._desc(); if (!d || !this._ready()) return null; return this._get(this._k('cfg', { r: d.name }), 'configuration', {}); }

// ------------------------------------------------------------------ the arrangement (G6, V1; bench_core.js, ported)
_reg() { return this.state.shared.panels; }
_ARRS() { return this.state.shared.arrangements; }
_benchPanels() { var R = this._reg().panels; return Object.keys(R).filter(function (k) { return R[k].layouts.indexOf('bench') >= 0; }); }
_presets() { return this._reg().presets.bench; }
_presetK() { var s = this.state, P = this._presets(); if (s.preset === 'mine' && s.mine) return 'mine'; return s.preset && P[s.preset] ? s.preset : this._reg()['default'].bench; }
_shape(p) { var R = this._reg().panels[p]; return R ? R.shape || 'free' : 'free'; }
_fits(arr, slot, p) { return this._shape(p) !== 'wide' || this._ARRS().arrangements[arr].wide_slots.indexOf(slot) >= 0; }
_arrNow() { var s = this.state, A = this._ARRS().arrangements, P = this._presetK(), base = P === 'mine' ? s.mine : this._presets()[P];
  var arr = s.arr && A[s.arr] ? s.arr : base.arrangement, slots = s.slots || base.slots || {}, n = A[arr].n_slots, ok = this._benchPanels(), out = {}, self = this;
  Object.keys(slots).forEach(function (k) { var i = +k.slice(1); if (/^s\d+$/.test(k) && i >= 1 && i <= n && ok.indexOf(slots[k]) >= 0 && self._fits(arr, k, slots[k])) out[k] = slots[k]; });
  return { arr: arr, slots: out }; }
_slotFracs(def) { var out = [], k = 0;
  if (def.bands) { var y = 0; def.bands.forEach(function (b) { var x = 0; b[1].forEach(function (wf) { k++; out.push({ slot: 's' + k, x: x, y: y, w: wf, h: b[0], wf: wf }); x += wf; }); y += b[0]; }); return out; }
  var x2 = 0; def.columns.forEach(function (c) { var y2 = 0; c[1].forEach(function (hf) { k++; out.push({ slot: 's' + k, x: x2, y: y2, w: c[0], h: hf, wf: c[0] }); y2 += hf; }); x2 += c[0]; }); return out; }
_arrLayout(def, slots, W, H, natural) { var out = [], x = 0, k = 0;
  if (def.bands) { var y = 0, carry = 0;
    def.bands.forEach(function (band, bi) { var avail = band[0] * H + carry, cells = [], xx = 0;
      band[1].forEach(function (wf) { k++; var sid = 's' + k, p = slots[sid] || null, w = wf * W, nat = p ? natural(p, w) : null; cells.push({ sid: sid, p: p, x: xx, w: w, nat: nat }); xx += w; });
      var fixed = cells.every(function (c) { return c.p && c.nat !== null; }), need = fixed ? Math.max.apply(null, cells.map(function (c) { return c.nat; })) : avail, bh = fixed ? Math.min(avail, need) : avail;
      cells.forEach(function (c) { var used = c.p ? (c.nat === null ? bh : Math.min(c.nat, bh)) : bh; out.push({ slot: c.sid, panel: c.p, x: c.x, y: y, w: c.w, h: used }); });
      y += bh; carry = avail - bh; });
    return out; }
  def.columns.forEach(function (col) { var w = col[0] * W, carry2 = 0, y2 = 0;
    col[1].forEach(function (fr) { k++; var sid = 's' + k, avail = fr * H + carry2, p = slots[sid] || null, used = 0, nat = null;
      if (p) { nat = natural(p, w); used = nat === null ? avail : Math.min(nat, avail); }
      out.push({ slot: sid, panel: p, x: x, y: y2, w: w, h: used }); y2 += used; carry2 = avail - used; });
    x += w; });
  return out; }
_placeKeep(def, panels) { var self = this, F = this._slotFracs(def), wm = this._ARRS().wide_min, wide = F.filter(function (q) { return q.wf >= wm - 1e-9; }).map(function (q) { return q.slot; }), z = {}, used = {};
  var isW = function (p) { return self._shape(p) === 'wide'; };
  panels.filter(isW).forEach(function (p) { var s2 = wide.filter(function (q) { return !used[q]; })[0]; if (s2) { z[s2] = p; used[s2] = 1; } });
  panels.filter(function (p) { return !isW(p); }).forEach(function (p) { var s2 = F.map(function (q) { return q.slot; }).filter(function (q) { return !used[q]; })[0]; if (s2) { z[s2] = p; used[s2] = 1; } });
  return z; }
_loadMine() { try { var v = localStorage.getItem('sbitool.bench.arrangement'); return v ? JSON.parse(v) : null; } catch (e) { return null; } }
_saveMine(m) { try { localStorage.setItem('sbitool.bench.arrangement', JSON.stringify(m)); } catch (e) { /* refused */ } }
_assign(slot, panel) { var a = this._arrNow(), z = Object.assign({}, a.slots); if (panel && !this._fits(a.arr, slot, panel)) return;
  Object.keys(z).forEach(function (k) { if (z[k] === panel) delete z[k]; }); if (panel) z[slot] = panel; else delete z[slot];
  var mine = { arrangement: a.arr, slots: z }; this._saveMine(mine); this.setState({ arr: a.arr, slots: z, mine: mine, preset: 'mine', slotSel: null }); }
_pickArr(id) { var a = this._arrNow(), placed = Object.keys(a.slots).sort(function (p, q) { return +p.slice(1) - +q.slice(1); }).map(function (k) { return a.slots[k]; });
  var z = this._placeKeep(this._ARRS().arrangements[id], placed), mine = { arrangement: id, slots: z }; this._saveMine(mine);
  this.setState({ arr: id, slots: z, mine: mine, preset: 'mine', slotSel: null }); }
_pickPreset(name) { var P = this._presets()[name], v = P && P.views ? P.views : {};
  this.setState({ preset: name, arr: null, slots: null, slotSel: null, zoom: null, rView: v.raster_view === 'raw' ? 'raw' : 'raster', showWin: !!v.show_windows }); }
_presetViews() { var k = this._presetK(), P = k === 'mine' ? null : this._presets()[k]; return P && P.views ? P.views : {}; }
_rView() { if (this._kind() !== 'raw') return 'raster'; var v = this.state.rView || this._presetViews().raster_view; return v === 'raw' ? 'raw' : 'raster'; }
_showWin() { var s = this.state; return s.showWin !== null && s.showWin !== undefined ? !!s.showWin : !!this._presetViews().show_windows; }

// ------------------------------------------------------------------ geometry of the centre
_measure() { var el = this._centre; if (!el) return; var w = el.clientWidth, h = el.clientHeight; if (w !== this.state.cw || h !== this.state.ch) this.setState({ cw: w, ch: h }); }
_complyE() { var d = this._desc(); if (!d || !this.state.shared) return null; var act = this.state.workflow !== 'prepro', p = this.state.sidecar;
  var args = { active: act }; if (act && p) args.sidecar_path = p; if (act && !this._ready()) return null;
  return this._get(this._k('comply', { r: d.name, a: act, p: act ? p : null }), 'compliance', args); }
_cstate() { var e = this._complyE(); if (this.state.workflow === 'prepro') return 'off'; if (!e || e.state !== 'ready') return this.state.sidecar ? 'pending' : 'none'; return e.value.state; }
_has(m) { var I = this.props.info; return !!(I && I.methods && I.methods.workbench && I.methods.workbench.indexOf(m) >= 0); }
_statusE() { var d = this._desc(); if (!d || !this._ready() || !this._has('status')) return null; return this._get(this._k('status', { r: d.name }), 'status', {}); }
_statusV() { var e = this._statusE(); if (e && e.state === 'ready') return e.value; return this._prev(this._k('status', {})) || null; }
_statusOf() { var st = this._statusV(), s = this._settings(), out = {}; if (st && st.status) return st.status;
  (s && s.excluded ? s.excluded : []).forEach(function (e) { out[e] = 'hand'; }); return out; }
_legendItems() { var st = this._statusV(), c = st && st.counts ? st.counts : null, s = this._settings(), C = this._C() || {};
  if (!c) return [];
  var it = [{ id: 'ok', label: c.ok + ' analysed', col: C.ok, dash: '', cross: '' }, { id: 'hand', label: c.hand + ' excluded', col: C.flag, dash: '', cross: 'M4 12L12 4' },
    { id: 'below', label: c.below + ' below threshold', col: C.muted, dash: '3 2', cross: '' }];
  if (s && s.extraction && s.extraction.mfr_max_hz !== null && s.extraction.mfr_max_hz !== undefined) it.push({ id: 'above', label: c.above + ' above threshold', col: C.accent3, dash: '1 2', cross: '' });
  return it; }
_legendRows(w) { var L = this._legendItems(); if (!L.length) return 1; var need = L.reduce(function (t, q) { return t + 22 + q.label.length * 6.4 + 12; }, 16); return need <= w - 8 ? 1 : need <= 2 * (w - 8) ? 2 : 3; }
_scaleRows(w) { var T = this._mapFoot(), inner = w - 16, items = [T.name.length * 6.4, (T.lo.length + T.hi.length) * 7 + 24 + 90, T.removed.length * 6.4], L = 1, x = 0;
  items.forEach(function (wd) { if (x && x + 6 + wd > inner) { L++; x = wd; } else x += (x ? 6 : 0) + wd; }); return L; }
// G7: the probe and the map keep the device's aspect, with their foot rows; the others take their slot
_natural(p, w) { var g = this._GEO(), d = this._desc(); if ((p !== 'probe' && p !== 'map') || !d || !d.grid) return null;
  var inner = w - 2 * g.pad - 2; return g.hdrH + 1 + 2 * g.pad + 2 + Math.ceil(inner * d.grid.rows / d.grid.cols) + 8 + (p === 'probe' ? g.legendH * this._legendRows(inner) : g.scaleH * this._scaleRows(inner)); }
_sheetW() { var p = this.state.page; if (!p) return 0; var q = this._PAGES().filter(function (x) { return x[0] === p; })[0]; return q ? q[2] : 0; }
_rects() { var g = this._GEO(), W = Math.max(100, this.state.cw - 2 * g.inset), H = Math.max(100, this.state.ch - 2 * g.inset), self = this, A = this._ARRS().arrangements;
  var nat = function (p, w) { return self._natural(p, w); };
  if (this.state.zoom) return this._arrLayout(A.one, { s1: this.state.zoom }, W, H, nat).filter(function (r) { return r.panel; });
  var a = this._arrNow(), cs = this._cstate(), shown = {};
  Object.keys(a.slots).forEach(function (k) { var p = a.slots[k]; if (p === 'checks' && cs !== 'known') return; if (p === 'raster' && !self._desc()) return; shown[k] = p; });
  return this._arrLayout(A[a.arr], shown, W, H, nat).filter(function (r) { return r.panel; }); }

// ------------------------------------------------------------------ what each panel draws
// A panel's spec: {state: ready | computing | error | empty, fn, data, opt, prevData, line, action}. While its data
// is computed, the previous drawing of the same families is drawn dimmed under the waiting mark (V7, T6).
_combine(parts, build) { var self = this, err = null, wait = false, vals = [], prevs = [], havePrev = true;
  parts.forEach(function (q) { if (!q) { vals.push(null); prevs.push(null); return; } var e = q.e;
    if (!e) { wait = true; } else if (e.state === 'error') { err = err || e.error; } else if (e.state !== 'ready') wait = true;
    vals.push(e && e.state === 'ready' ? e.value : undefined); var pv = e && e.state === 'ready' ? e.value : self._prev(q.key); if (pv === undefined && !q.optional) havePrev = false; prevs.push(pv); });
  if (err) return { state: 'error', line: this._line(err) };
  if (wait) return { state: 'computing', prev: havePrev ? build(prevs) : null };
  return { state: 'ready', draw: build(vals) }; }
_q(key, method, args, job, optional) { return { key: key, e: this._get(key, method, args, job), optional: !!optional }; }
_qp(key) { return { key: key, e: null }; }
_panelSpec(p, rect) {
  var self = this, d = this._desc(), sp = this._span(), tw = this._tw(), C = this._C(), D = window.SbiDraw, s = this.state, st = this._settings();
  if (!d || !sp || !C || !D) return { state: 'computing', prev: null };
  var r = d.name, ready = this._ready(), det = this._detectE(), w = rect.w, h = rect.h;
  var waitDet = function () { if (det && det.state === 'error') return { state: 'error', line: self._line(det.error) }; return null; };
  var status = this._statusOf(), rows = this.state.chosen.length ? d.electrodes.filter(function (e) { return self.state.chosen.indexOf(e) >= 0; }) : d.electrodes;
  var winOn = this._showWin(), winQ = function () { return winOn ? self._q(self._k('win', { r: r }), 'window_bands', {}, false, true) : null; };
  if (p === 'probe') {
    if (!d.grid) return { state: 'error', line: 'the recording has no electrode grid: the probe cannot be drawn' };
    var stE = ready ? this._statusE() : null;
    var regQ = ready && (d.kind !== 'raw' || (d.detected || {}).scope === 'whole') ? this._q(this._k('regions', { r: r }), 'regions', {}, false, true) : null;
    var res = this._combine([stE ? { key: this._k('status', { r: r }), e: stE, optional: true } : null, regQ], function (v) { return { fn: 'probe', data: d.grid,
      opt: { colors: C, status: v[0] && v[0].status ? v[0].status : status, selected: self.state.chosen, regions: Array.isArray(v[1]) ? v[1] : null, showIds: true } }; });
    if (res.state === 'error') res = { state: 'ready', draw: { fn: 'probe', data: d.grid, opt: { colors: C, status: status, selected: self.state.chosen, showIds: true } } };
    return res;
  }
  if (p === 'map') {
    var wd = waitDet(); if (wd) return wd; if (!ready) return { state: 'computing', prev: null };
    var stat = this._stat(), key = this._k('map', { r: r, t0: sp.t0, t1: sp.t1, s: stat.key, m: s.mapSmooth });
    return this._combine([this._q(key, 'map', { stat: stat.key, t0: sp.t0, t1: sp.t1, px_per_pitch: 8, smooth_um: s.mapSmooth })], function (v) {
      return { fn: 'map', data: v[0], opt: { colors: C, ramp: stat.fam, mode: s.mapMode === 'interp' ? 'interp' : 'cells', status: status, grid: d.grid, selected: self.state.chosen } }; });
  }
  if (p === 'stats') {
    var wd2 = waitDet(); if (wd2) return wd2; if (!ready) return { state: 'computing', prev: null };
    var names = [r].concat(this._cmpList().filter(function (n) { return n !== r; })), stats = this._boxStats(), api = this.props.api;
    var bk = this._k('boxes', { r: r, t0: sp.t0, t1: sp.t1, n: names, st: stats });
    var be = this._getF(bk, function () { return self._boxesFetch(names, stats, sp); });
    return this._combine([{ key: bk, e: be }], function (v) { return { fn: 'boxes', data: v[0], opt: { colors: C, stats: stats, labels: self._statLabels(), fmt: function (k, x) { return self._fmtStat(k, x); }, compare: names.length > 1, points: s.statsPoints } }; });
  }
  if (p === 'raster' && this._rView() === 'raw') {
    var npx = D.timePlot({ x: 0, y: 0, w: w, h: h }).px, els = rows;
    var rk = this._k('raw', { r: r, a: tw.a, b: tw.b, n: npx, e: els });
    var parts = [this._q(rk, 'raw_view', { t0: tw.a, t1: tw.b, n_px: npx, electrodes: els }, true)];
    if (ready) parts.push(this._q(this._k('spikes', { r: r, t0: sp.t0, t1: sp.t1 }), 'spikes', { t0: sp.t0, t1: sp.t1 }, false, true));
    else parts.push(null);
    if (ready && s.showBursts) parts.push(this._q(this._k('bursts', { r: r, t0: sp.t0, t1: sp.t1 }), 'bursts', { t0: sp.t0, t1: sp.t1 }, false, true)); else parts.push(null);
    parts.push(winQ());
    var rres = this._combine(parts, function (v) { return { fn: 'raw', data: v[0], opt: { colors: C, view: [tw.a, tw.b], spikes: v[1], bursts: v[2],
      windows: v[3], showThreshold: s.showThr, showBursts: s.showBursts, showWindows: winOn, excluded: self._notOk(status), mode: s.rawMode } }; });
    if (rres.state === 'ready' && det && det.state !== 'ready' && det.state !== 'error') rres = { state: 'computing', prev: rres.draw };   // the dots wait for the preview
    return rres;
  }
  if (p === 'raster') {
    var wd3 = waitDet(); if (wd3) return wd3; if (!ready) return { state: 'computing', prev: null };
    var q1 = this._q(this._k('spikes', { r: r, t0: sp.t0, t1: sp.t1 }), 'spikes', { t0: sp.t0, t1: sp.t1 });
    var q2 = s.showBursts ? this._q(this._k('bursts', { r: r, t0: sp.t0, t1: sp.t1 }), 'bursts', { t0: sp.t0, t1: sp.t1 }, false, true) : null;
    var q3 = winQ();
    return this._combine([q1, q2, q3], function (v) {
      return { fn: 'raster', data: { spikes: v[0], bursts: v[1], windows: v[2] }, opt: { colors: C, view: [tw.a, tw.b], rows: rows, excluded: self._notOk(status), showBursts: s.showBursts, showWindows: winOn } }; });
  }
  if (p === 'trace') {
    var wd4 = waitDet(); if (wd4) return wd4; if (!ready) return { state: 'computing', prev: null };
    // the marked window lines (V4 keeps them): the start of each window of block 70's window_bands, when W is set
    var qt = this._q(this._k('trace', { r: r }), 'trace', {}), qw = st && st.W !== null ? this._q(this._k('win', { r: r }), 'window_bands', {}, false, true) : null;
    var tres = this._combine([qt, qw], function (v) { var n = v[0] && v[0].x && v[0].x.shape ? v[0].x.shape[0] : 0, lab = [], marks = [], B = v[1] && v[1].bands ? v[1].bands : null;
      for (var i = 0; i < n; i++) lab.push('region ' + (i + 1));
      // (the first tenth of the view is left to the regions' direct labels)
      if (B && !winOn) { var nb = B.shape ? B.shape[0] : B.length; for (var j = 0; j < nb; j++) { var t = B.shape ? B[2 * j] : B[j][0]; if (t >= tw.a + 0.1 * (tw.b - tw.a) && t <= tw.b) marks.push({ t: t, label: 'window ' + (j + 1) }); } if (marks.length > 6) marks = []; }
      return { fn: 'trace', data: v[0], opt: { colors: C, view: [tw.a, tw.b], labels: lab, windows: winOn ? v[1] : null, showWindows: winOn, marks: marks } }; });
    if (tres.state === 'error' && d.kind === 'raw' && (d.detected || {}).scope !== 'whole') tres.action = { label: 'Apply to the whole recording', go: this.applyNow };
    return tres;
  }
  return { state: 'empty' };
}
_notOk(status) { return Object.keys(status || {}).filter(function (e) { return status[e] !== 'ok'; }).map(Number); }
_statList() { var li = this._li(), raw = this._kind() === 'raw'; return this._STATS().filter(function (q) { return li >= q.min && (!q.raw || raw); }); }
_stat() { var L = this._statList(), k = this.state.mapStat; return L.filter(function (q) { return q.key === k; })[0] || L[1] || L[0]; }
// A7: one box plot per statistic computed (the seven of the spike trains; the two of the raw signal are listed
// on the map at the expert layer only)
_boxStats() { return this._STATS().filter(function (q) { return !q.raw; }).map(function (q) { return q.key; }); }
_statUnit(q) { var u = this._explain(q.id).unit; if (q.raw && this._desc()) return this._desc().signal_unit === 'uV' ? '\u00b5V' : (this._desc().signal_unit || u); return u; }
_statLabels() { var self = this, out = {}; this._STATS().forEach(function (q) { var u = self._statUnit(q); out[q.key] = self._name(q.id) + (u ? ' [' + u + ']' : ''); }); return out; }
_fmtStat(k, v) { if (v === null || v === undefined || !isFinite(v)) return '\u2013'; var q = this._STATS().filter(function (x) { return x.key === k; })[0]; return q && q.dig === 0 ? String(Math.round(v)) : String(Number(Number(v).toPrecision(3))); }
// the recordings a comparison may hold: those of the folder (V6d); the open one always first
_cmpList() { var R = this._recs() || [], s = this.state; return (s.cmp || []).filter(function (n) { return R.some(function (x) { return x.name === n; }); }); }
// boxes over several recordings (block 68): each must be open and have its own detection in force over [t0,
// min(t1, T_r)); a raw one is detected on that span first (a preview), the open one made current again after
// boxes over several recordings (block 68): each must be open (done under the gate, _switch) and have its own
// detection in force over [t0, min(t1, T_r)): a raw one is detected on that span first (a preview; detect(name)
// changes nothing of the current recording), one shorter than t0 is left out by the engine
_boxesFetch(names, stats, sp) { var api = this.props.api, self = this, chain = Promise.resolve();
  names.slice(1).forEach(function (n) { var dn = (self._otherDesc || {})[n]; if (!dn || dn.kind !== 'raw' || dn.duration_s <= sp.t0) return;
    chain = chain.then(function () { self._diag.jobs.push('detect-' + n); return api.job('workbench', 'detect', { t0: sp.t0, t1: Math.min(sp.t1, dn.duration_s), name: n }); }); });
  return chain.then(function () { self._diag.jobs.push('boxes'); return api.call('workbench', 'boxes', { stats: stats, names: names, t0: sp.t0, t1: sp.t1 }); }); }
_mapFoot() { var q = this._stat(), u = q ? this._statUnit(q) : '', L = this.state.mapLH;
  return { name: q ? this._name(q.id) + (u ? ' [' + u + ']' : '') : '', lo: L && L.lo !== null ? this._fmtStat(q.key, L.lo) : '', hi: L && L.hi !== null ? this._fmtStat(q.key, L.hi) + (u ? '\u00a0' + u : '') : '',
    removed: L ? L.removed + '\u00a0removed' : '' }; }

// ------------------------------------------------------------------ drawing (block 72's SbiDraw; the waiting mark of block 51)
_canvasRef(id) { var self = this; if (!this._refs[id]) this._refs[id] = function (el) {
    var old = self._cv[id]; if (old && self._wheel[id]) old.removeEventListener('wheel', self._wheel[id]);
    if (el) { self._cv[id] = el; if (id === 'raster' || id === 'trace') { self._wheel[id] = self._wheel[id] || function (ev) { self._onWheel(id, ev); }; el.addEventListener('wheel', self._wheel[id], { passive: false }); } }
    else delete self._cv[id]; };
  return this._refs[id]; }
_onWheel(id, ev) { var tw = this._tw(), hit = this._hits[id], sp = this._span(); if (!tw || !sp) return; if (ev.preventDefault) ev.preventDefault();
  var el = this._cv[id], rc = el.getBoundingClientRect(), D = window.SbiDraw, P = D.timePlot({ x: 0, y: 0, w: rc.width, h: rc.height }), x = ev.clientX - rc.left;
  var f = Math.max(0, Math.min(1, (x - P.x0) / Math.max(1, P.x1 - P.x0))), tp = tw.a + f * tw.l, dy = (ev.deltaY || 0) / (ev.deltaMode === 1 ? 3 : 100);
  if (ev.shiftKey || Math.abs(ev.deltaX || 0) > Math.abs(ev.deltaY || 0)) { var dx = (ev.deltaX || ev.deltaY || 0) / 100; this._setTw(tw.a + 0.1 * tw.l * dx, tw.l); return; }
  var l = Math.max(Math.min(0.005, sp.t1 - sp.t0), Math.min(sp.t1 - sp.t0, tw.l * Math.pow(1.25, dy))); this._setTw(tp - (tp - tw.a) * l / tw.l, l); void hit; }
_drawAll(onlyWaiting) {
  var self = this, D = window.SbiDraw, C = this._C(), M = this.props.marks, dpr = window.devicePixelRatio || 1, now = (typeof performance !== 'undefined' ? performance.now() : 0) / 1000;
  if (!D || !C) return false; var anyWait = false;
  Object.keys(this._cv).forEach(function (id) { var el = self._cv[id], sp = self._specs ? self._specs[id] : null; if (!el || !sp) return;
    var waiting = sp.state === 'computing'; if (waiting) anyWait = true; if (onlyWaiting && !waiting) return;
    var w = Math.max(40, Math.round(el.clientWidth || 300)), h = Math.max(40, Math.round(el.clientHeight || 150));
    if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
    var ctx = el.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    self._last = self._last || {}; var dr = waiting ? (sp.prev || self._last[id] || null) : sp.draw, hit = null, rect = { x: 0, y: 0, w: w, h: h };
    if (!waiting && dr) self._last[id] = dr;
    if (dr) { try { var opt = Object.assign({}, dr.opt); if (dr.fn === 'boxes') { opt.full = h; opt.off = 0; } hit = D[dr.fn](ctx, rect, dr.data, opt); } catch (err) { console.error('[workbench] ' + id + ': ' + (err && err.stack ? err.stack.split('\n').slice(0, 2).join(' | ') : err)); } }
    else { ctx.fillStyle = C.surface; ctx.fillRect(0, 0, w, h); }
    if (waiting) M.waiting(ctx, w, h, C, now - self._t0, !!self.props.calm);
    if (!waiting) { self._hits[id] = hit; self._diag.drawn[id] = (self._diag.drawn[id] || 0) + 1; self._diag.panels[id] = self._summary(id, dr, hit); }
    if (id === 'map' && hit && !waiting) { var rem = (hit.cells || []).filter(function (q) { return q.M !== 1; }).length, LH = self.state.mapLH;
      if (!LH || LH.lo !== hit.lo || LH.hi !== hit.hi || LH.removed !== rem) setTimeout(function () { self.setState({ mapLH: { lo: hit.lo, hi: hit.hi, removed: rem } }); }, 0); }
  });
  if (this._spinEl && M) { var sc = this._spinEl, sctx = sc.getContext('2d'), px = Math.round(16 * dpr); if (sc.width !== px) { sc.width = px; sc.height = px; }
    sctx.setTransform(dpr, 0, 0, dpr, 0, 0); sctx.clearRect(0, 0, 16, 16); M.spinner(sctx, 8, 8, 7, now - this._t0, C.accent, !!this.props.calm); }
  return anyWait || this._busy(); }
// what a drawing gave, for the checks (window.__app.workbench.panels): numbers read from the page
_summary(id, dr, hit) { if (!hit) return { fn: dr ? dr.fn : null };
  var o = { fn: dr.fn };
  if (dr.fn === 'map') { o.lo = hit.lo; o.hi = hit.hi; o.cells = (hit.cells || []).map(function (q) { return { e: q.e, v: q.v, M: q.M }; }); o.mode = dr.opt.mode; }
  if (dr.fn === 'boxes') { o.boxes = (hit.boxes || []).map(function (b) { return { stat: b.stat, rows: (b.rows || []).map(function (r) { return { recording: r.recording, n: r.n, X: r.X }; }) }; }); }
  if (dr.fn === 'raster') { o.dots = hit.dots; o.rows = (hit.rows || []).map(function (r) { return r.e; }); o.windows = (hit.windows || []).length; o.bands = hit.bands; }
  if (dr.fn === 'raw') { o.mode = hit.mode; o.dots = hit.dots; o.thresholds = hit.thresholds; o.rows = (hit.rows || []).map(function (r) { return r.e; }); o.windows = (hit.windows || []).length; o.scale = hit.scale ? hit.scale.A : null; o.npx = dr.data && dr.data.min && dr.data.min.shape ? dr.data.min.shape[1] : null; o.exact = dr.data ? dr.data.exact : null; }
  if (dr.fn === 'trace') { o.ymax = hit.ymax; o.windows = (hit.windows || []).length; o.series = (hit.series || []).length; }
  if (dr.fn === 'probe') { o.cells = (hit.cells || []).length; o.status = dr.opt.status; }
  o.view = dr.opt.view || null; return o; }
_busy() { var api = this.props.api, d = this.props.data; return (d && d.pending() > 0) || (api && api.running && api.running() > 0) || this.state.applyBusy; }
_loop() { var self = this; if (this._raf || this.props.calm) return;
  this._raf = requestAnimationFrame(function () { self._raf = 0; if (!self._mounted) return; if (self._drawAll(true)) self._loop(); }); }
componentDidMount() { var self = this; this._mounted = true;
  // the data layer is the shell's, shared with the other layout, which may have changed the settings or the
  // engine's current recording meanwhile: nothing this page kept is trusted at its mount
  this.props.data.invalidate('wb-'); this._t0 = (typeof performance !== 'undefined' ? performance.now() : 0) / 1000;
  document.addEventListener('keydown', this._docKey);
  var get = function (n) { return fetch('/web/shared/' + n + '.json', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(n + '.json: HTTP ' + r.status); return r.json(); }); };
  Promise.all(['panels', 'arrangements', 'meta_labels', 'explain', 'names'].map(get)).then(function (J) {
    self.setState({ shared: { panels: J[0], arrangements: J[1], labels: J[2], explain: J[3], names: J[4] }, page: ['meta', 'state', 'settings', 'comply', 'arrange'].indexOf(self.props.page) >= 0 ? self.props.page : null, preset: self.props.preset || null }); },
    function (err) { self.setState({ sharedErr: String(err && err.message ? err.message : err) }); });
  this._measure(); }
componentDidUpdate() { this._measure(); if (this._drawAll(false)) this._loop(); }
componentWillUnmount() { this._mounted = false; document.removeEventListener('keydown', this._docKey); if (this._ro) this._ro.disconnect(); if (this._raf) cancelAnimationFrame(this._raf);
  var T = this._timers; Object.keys(T).forEach(function (k) { if (T[k]) clearTimeout(T[k]); }); }

// ------------------------------------------------------------------ pointer on a panel
_ptr(id) { var self = this; this._ph = this._ph || {}; if (this._ph[id]) return this._ph[id];
  var pos = function (ev) { var el = self._cv[id]; if (!el) return null; var r = el.getBoundingClientRect(); return { x: ev.clientX - r.left, y: ev.clientY - r.top, w: r.width }; };
  var H = {
    down: function (ev) { var p = pos(ev); if (!p) return; var tw = self._tw(); self._drag = { id: id, x: p.x, a: tw ? tw.a : 0, w: p.w, moved: false }; },
    move: function (ev) { var p = pos(ev); if (!p) return; var dg = self._drag;
      if (dg && dg.id === id && (id === 'raster' || id === 'trace')) { var dx = p.x - dg.x; if (Math.abs(dx) > 3) dg.moved = true;
        if (dg.moved) { var tw = self._tw(), P = window.SbiDraw.timePlot({ x: 0, y: 0, w: p.w, h: 100 }); self._setTw(dg.a - dx / Math.max(1, P.x1 - P.x0) * tw.l, tw.l); } return; }
      var hit = self._hits[id], q = hit && hit.at ? hit.at(p.x, p.y) : null, text = q ? self._tipText(id, q) : '';
      var cur = self.state.hover; if (!text) { if (cur && cur.id === id) self.setState({ hover: null }); return; }
      if (!cur || cur.text !== text || Math.abs(cur.x - p.x) > 2 || Math.abs(cur.y - p.y) > 2) self.setState({ hover: { id: id, x: Math.min(p.x + 12, p.w - 150), y: Math.max(0, p.y - 26), text: text } }); },
    up: function (ev) { var dg = self._drag; self._drag = null; if (dg && dg.moved) return; var p = pos(ev); if (!p) return;
      var hit = self._hits[id], q = hit && hit.at ? hit.at(p.x, p.y) : null; if (!q || q.e === undefined) return;
      if (id === 'probe' || id === 'map') { if (self.state.probeTool === 'exclude' && id === 'probe') self._toggleExcluded(+q.e); else { var c = self.state.chosen.slice(), i = c.indexOf(+q.e); if (i >= 0) c.splice(i, 1); else c.push(+q.e); self.setState({ chosen: c.sort(function (a, b) { return a - b; }) }); } } },
    leave: function () { self._drag = null; if (self.state.hover && self.state.hover.id === id) self.setState({ hover: null }); },
    dbl: function () { if (id === 'raster' || id === 'trace') self.setState({ tw: null }); } };
  this._ph[id] = H; return H; }
_tipText(id, q) { var self = this, st = this._statusOf(), W = { ok: 'analysed', hand: 'excluded', below: 'below threshold', above: 'above threshold' };
  if (id === 'probe') return 'electrode ' + q.e + ' \u00b7 ' + (W[st[q.e] || 'ok'] || '');
  if (id === 'map') { var k = this._stat(); return 'electrode ' + q.e + ' \u00b7 ' + (q.M === 1 ? this._fmtStat(k.key, q.v) + ' ' + this._statUnit(k) : W[st[q.e] || 'ok'] === 'analysed' ? 'not defined' : W[st[q.e]]); }
  if (id === 'raster') { if (q.min !== undefined) return 'electrode ' + q.e + ' \u00b7 ' + this._t3(q.t) + ' s \u00b7 ' + this._f6(q.min) + ' to ' + this._f6(q.max); return 'electrode ' + q.e + ' \u00b7 ' + this._t3(q.t) + ' s'; }
  if (id === 'trace' && q.t !== undefined) return this._t3(q.t) + ' s \u00b7 ' + this._f6(q.v);
  if (id === 'stats' && q.stat) return q.e !== undefined ? 'electrode ' + q.e + ' \u00b7 ' + self._fmtStat(q.stat, q.v) : (q.recording || '');
  return ''; }

// ------------------------------------------------------------------ the pages of the rail
_metaVals() {
  var self = this, d = this._desc(), li = this._li(), S = this.state.shared, LB = S.labels, q = (this.state.metaQ || '').toLowerCase();
  if (!d) return { line: '', groups: [], table: { has: false, columns: [], rows: [] } };
  var e = this._get(this._k('meta', { r: d.name }), 'metadata', {}); if (e.state !== 'ready') return { line: e.state === 'error' ? this._line(e.error) : 'Computing', groups: [], table: { has: false, columns: [], rows: [] } };
  var M = e.value, calls = M.calls || {}, reprs = M.reprs || {}, items = LB.items || {}, sub = LB.subkeys || {};
  // a value's plain name (G4, R7): through the library call the engine read it with (block 74's calls) in the
  // labels' table; in the provenance (to_dict), through its key relative to the provenance, the nested input's
  // "kwargs.recording." prefixes removed (the table's nesting rule); else the sub-keys' table; else prettified
  var NS = LB.nesting || {}, pre = NS.prefix || 'kwargs.recording.';
  var lab = function (path, k) { var c = calls[path], it = c ? (items[c] || items[String(c).replace(/\(segment_index=0\)/, '()')]) : null, lib = c || path;
    if (!it && path.indexOf('provenance.') === 0) { var rel = path.slice(11); while (rel.indexOf(pre) === 0) rel = rel.slice(pre.length); it = items[rel] || null; lib = path.slice(11); }
    if (!it && path === 'channels.property_keys') { it = items['get_property_keys()']; lib = 'get_property_keys()'; }
    if (!it && items[k]) it = items[k];
    return { name: it ? it.name : (sub[k] || self._pretty(k)), unit: it && it.unit ? it.unit : '', lib: lib }; };
  var depthOf = function (path) { if (path.indexOf('provenance.') !== 0) return 0; var rel = path.slice(11), n = 0; while (rel.indexOf(pre) === 0) { rel = rel.slice(pre.length); n++; } return n; };
  var heads = NS.headings || [];
  var rowsOf = function (obj, base, out, depth) { Object.keys(obj).forEach(function (k) { var v = obj[k], path = base ? base + '.' + k : k;
      if (v && typeof v === 'object' && !Array.isArray(v) && !v.shape && (depth < 3 || path.indexOf('provenance.') === 0) && Object.keys(v).length) { rowsOf(v, path, out, depth + 1); return; }
      var L = lab(path, k), val = li >= 2 ? (reprs[path] !== undefined ? reprs[path] : self._py(v)) : self._plain(v, L.unit), dp = depthOf(path);
      out.push({ key: path, name: L.name, lib: li >= 2 ? L.lib : '', value: val, head: '', depth: dp }); }); return out; };
  var groups = [], G = LB.groups || {}, info = { recording: 'meta_recording', channels: 'meta_channels', annotations: 'meta_annotations', probe: 'meta_probe', provenance: 'meta_provenance', source: 'meta_provenance' };
  ['recording', 'channels', 'annotations', 'probe', 'provenance', 'source'].forEach(function (g) { if (M[g] === undefined) return; var v = M[g], rows = [];
    if (g === 'channels') rowsOf({ ids: v.ids, property_keys: Object.keys(v.properties || {}) }, 'channels', rows, 1);
    else if (g === 'probe' && Array.isArray(v)) v.forEach(function (pr, i) { var r2 = rowsOf(pr, 'probe.' + i, [], 1); if (v.length > 1 && r2.length) r2[0].head = 'Probe ' + (i + 1); rows = rows.concat(r2); });
    else if (v && typeof v === 'object') rowsOf(v, g, rows, 1); else rows.push({ key: g, name: self._pretty(g), lib: '', value: self._plain(v), head: '' });
    // G4a: at the guided and standard layers, rows of one group with the same plain name and value are shown once
    if (li < 2) { var seen = {}; rows = rows.filter(function (r) { var k2 = r.depth + '\u0000' + r.name + '\u0000' + r.value; if (seen[k2]) return false; seen[k2] = 1; return true; }); }
    if (q) rows = rows.filter(function (r) { return (r.name + ' ' + r.key + ' ' + r.value).toLowerCase().indexOf(q) >= 0; });
    if (!rows.length && q) return;
    rows.forEach(function (r, i) { var last = i ? rows[i - 1].depth : 0; if (r.depth > 0 && r.depth !== last) r.head = (heads[Math.min(r.depth, heads.length - 1)] || 'Its input') + (r.depth > heads.length - 1 ? ' ' + r.depth : ''); });
    groups.push({ tour: 'meta-' + g, title: G[g] || self._pretty(g), count: String(rows.length), items: rows, info: self._info(info[g], 'sheet') }); });
  var table = { has: false, columns: [], rows: [] };
  if (M.channels && M.channels.ids) { var P = M.channels.properties || {}, keys = Object.keys(P);
    table = { has: true, columns: [{ t: 'Channel', lib: li >= 2 ? 'get_channel_ids()' : '' }].concat(keys.map(function (k) { var L = lab('channels.properties.' + k, k); return { t: L.name, lib: li >= 2 ? k : '' }; })),
      rows: M.channels.ids.map(function (id, i) { return { cells: [{ t: String(id) }].concat(keys.map(function (k) { var a = P[k]; return { t: Array.isArray(a) ? self._plain(a[i]) : '\u2013' }; })) }; }) }; }
  return { line: M.spikeinterface === false ? 'No SpikeInterface object exists for a recording that arrives as spike trains.' : '', groups: groups, table: table };
}
_stepTitle(step) { var LB = this.state.shared.labels.steps || {}, n = step.name, p = step.params || {}, L = LB[n] || LB[step['class']] || {};
  if (n === 'bandpass_filter') return 'Band-pass ' + this._f6(p.freq_min) + '\u2013' + this._f6(p.freq_max) + ' Hz, order ' + p.filter_order;
  if (n === 'common_reference') { var by = p.by === 'probe_row' || (Array.isArray(p.groups) && p.groups.length) ? 'per probe row' : 'over all channels'; return 'Reference: ' + (p.operator || '') + ' ' + by; }
  return L.name || this._pretty(n); }
_stateVals() {
  var self = this, d = this._desc(), li = this._li(), LB = this.state.shared.labels;
  var out = { info: this._info('state_chain', 'sheet'), line: '', chain: [], pipe: '', tool: [] }; if (!d) return out;
  var e = this._get(this._k('state', { r: d.name }), 'state', {}); if (e.state !== 'ready') { out.line = e.state === 'error' ? this._line(e.error) : 'Computing'; return out; }
  var ch = e.value.object_chain || [];
  if (d.kind !== 'raw') out.line = 'No SpikeInterface object exists for a recording that arrives as spike trains.';
  else if (!ch.length) out.line = 'The recording is used as read: no step before the detection.';
  out.chain = ch.map(function (st, i) { var P = (LB.steps[st.name] || {}).params || {};
    return { n: String(i + 1), title: self._stepTitle(st), filt: st.name === 'bandpass_filter' ? 'filtered' : '', lib: li >= 2 ? st['class'] + ' \u00b7 ' + st.name : '',
      args: li >= 1 ? Object.keys(st.params || {}).map(function (k) { return { name: P[k] || self._pretty(k), lib: li >= 2 ? k : '', value: li >= 2 ? self._py(st.params[k]) : self._plain(st.params[k]) }; }) : [] }; });
  if (li >= 2 && ch.length) out.pipe = JSON.stringify(ch.map(function (st) { return { name: st.name, params: st.params }; }), null, 2);
  var TS = LB.tool_steps || {}, where = function (s) { return s.scope === 'whole' ? 'the whole recording' : s.scope === 'span' ? 'the preview span' : 'not done'; };
  out.tool = e.value.steps.map(function (s) { var rows = li >= 1 ? [{ name: 'Where', value: where(s) }, { name: 'When', value: s.when_utc || '\u2013' }, { name: 'Saved', value: s.saved ? 'yes' : 'no' }] : [];
    if (s.name === 'detection' && d.detected && d.detected.span && li >= 1) rows.splice(1, 0, { name: 'Span', value: self._t3(d.detected.span[0]) + '\u2013' + self._t3(d.detected.span[1]) + ' s' });
    return { id: s.name, name: (TS[s.name] || self._pretty(s.name)) + (li < 1 ? ' \u00b7 ' + where(s) : ''), rows: rows }; });
  return out;
}
_settingsVals() {
  var self = this, d = this._desc(), st = this._settings(), li = this._li(), ed = this._editable(), errs = this.state.errs, sel = this.state.sel;
  if (!d || !st) return [];
  var raw = d.kind === 'raw', ext = st.extraction, det = st.detection, bp = this._bp(), ref = this._ref();
  var item = function (id, o) { return Object.assign({ id: id, name: self._name(id), unit: '', shown: '', info: self._info(id, 'sheet'), lib: '', chips: [], nums: [], err: errs[id] || '', note: '', bg: sel === id ? 'var(--sel)' : 'transparent' }, o); };
  var chip = function (id, label, on, pick, dis) { return { id: id, label: label, on: on, pick: pick, dis: dis === undefined ? !ed : dis }; };
  var G = [];
  var R = this._recs() || [];
  G.push({ tour: 'group-source', title: 'Source', items: [
    item('selected_recording', { shown: d.name, chips: R.length > 1 ? R.map(function (x) { return chip('rec:' + x.name, x.name, x.name === d.name, function () { self._pickRec(x.name); }, false); }) : [],
      note: li >= 1 ? (R.filter(function (x) { return x.name === d.name; })[0] || {}).path || '' : '' }),
    item('source_kind', { shown: raw ? 'voltage' : 'spike trains', note: 'Not in this version: the tutorials, dragging panels, the other workflows; My arrangement is kept in this browser only.' }) ] });
  if (raw) {
    var bpOn = !!bp, B = bp ? bp.params : { freq_min: 300, freq_max: 3000, filter_order: 2 };
    var bpBuild = function (k) { return function (x) { var p = Object.assign({}, B); p[k] = x; return { preprocessing: self._chainWith({ name: 'bandpass_filter', params: p }, ref) }; }; };
    var R2 = ref ? ref.params : null;
    G.push({ tour: 'group-raw', title: 'Raw signal', items: [
      item('raw_bandpass_hz', { unit: 'Hz', shown: bpOn ? this._f6(B.freq_min) + '\u2013' + this._f6(B.freq_max) + ' Hz, order ' + B.filter_order : 'off',
        chips: [chip('bp:off', 'Off', !bpOn, function () { self._send('raw_bandpass_hz', { preprocessing: self._chainWith(null, ref) }); }),
                chip('bp:on', 'On', bpOn, function () { if (!bpOn) self._send('raw_bandpass_hz', { preprocessing: self._chainWith({ name: 'bandpass_filter', params: { freq_min: 300.0, freq_max: 3000.0, filter_order: 2 } }, ref) }); })],
        nums: bpOn ? [this._numCtl('raw_bandpass_hz', 'lo', 'from', B.freq_min, 'any', !ed, bpBuild('freq_min')), this._numCtl('raw_bandpass_hz', 'hi', 'to', B.freq_max, 'any', !ed, bpBuild('freq_max')),
                      this._numCtl('raw_bandpass_hz', 'ord', 'order', B.filter_order, 1, !ed, bpBuild('filter_order'))] : [] }),
      item('raw_reference', { shown: R2 ? R2.operator + (R2.by === 'probe_row' ? ', per probe row' : ', all channels') : 'none',
        chips: [chip('ref:none', 'None', !R2, function () { self._send('raw_reference', { preprocessing: self._chainWith(bp, null) }); }),
                chip('ref:median', 'Median', !!R2 && R2.operator === 'median', function () { self._send('raw_reference', { preprocessing: self._chainWith(bp, { name: 'common_reference', params: { operator: 'median', by: R2 ? R2.by : 'probe_row' } }) }); }),
                chip('ref:average', 'Average', !!R2 && R2.operator === 'average', function () { self._send('raw_reference', { preprocessing: self._chainWith(bp, { name: 'common_reference', params: { operator: 'average', by: R2 ? R2.by : 'probe_row' } }) }); })]
          .concat(R2 ? [chip('by:all', 'All channels', R2.by === 'all', function () { self._send('raw_reference', { preprocessing: self._chainWith(bp, { name: 'common_reference', params: { operator: R2.operator, by: 'all' } }) }); }),
                        chip('by:row', 'Per probe row', R2.by === 'probe_row', function () { self._send('raw_reference', { preprocessing: self._chainWith(bp, { name: 'common_reference', params: { operator: R2.operator, by: 'probe_row' } }) }); })] : []) }) ] });
    var detB = function (k) { return function (x) { var o = {}; o[k] = x; return { detection: Object.assign({}, det, o) }; }; };
    var di = [item('detect_threshold', { shown: this._f6(det.detect_threshold), nums: [this._numCtl('detect_threshold', 'v', '', det.detect_threshold, 0.5, !ed, detB('detect_threshold'))] }),
              item('detect_exclude_sweep_ms', { unit: 'ms', shown: this._f6(det.exclude_sweep_ms) + ' ms', nums: [this._numCtl('detect_exclude_sweep_ms', 'v', '', det.exclude_sweep_ms, 0.05, !ed, detB('exclude_sweep_ms'))] })];
    if (li >= 1) di.push(item('detect_method', { shown: det.method }), item('detect_peak_sign', { shown: det.peak_sign }));
    G.push({ tour: 'group-det', title: 'Detection', items: di });
  }
  var exB = function (k) { return function (x) { var o = {}; o[k] = x; return { extraction: o }; }; };
  var exc = st.excluded || [];
  G.push({ tour: 'group-elec', title: 'Electrodes', items: [
    item('mfr_threshold_hz', { unit: 'Hz', shown: this._f6(ext.mfr_threshold_hz) + ' Hz', nums: [this._numCtl('mfr_threshold_hz', 'v', '', ext.mfr_threshold_hz, 0.01, !ed, exB('mfr_threshold_hz'))] }),
    item('mfr_max_hz', { unit: 'Hz', shown: ext.mfr_max_hz === null ? 'off' : this._f6(ext.mfr_max_hz) + ' Hz', nums: [this._numCtl('mfr_max_hz', 'v', '', ext.mfr_max_hz, 0.5, !ed, exB('mfr_max_hz'))],
      note: ed ? 'Empty: no upper threshold.' : '' }),
    item('excluded_electrodes', { shown: exc.length ? String(exc.length) : 'none', chips: exc.map(function (e) { return chip('ex:' + e, e + ' \u00d7', true, function () { self._toggleExcluded(e); }, false); })
      .concat(exc.length ? [chip('ex:clear', 'Clear', false, function () { self._send('excluded_electrodes', { excluded: [] }); }, false)] : []), note: 'A click on an electrode of the Probe panel excludes it or brings it back.' }) ] });
  var cfg = this._cfgE(), cv = cfg && cfg.state === 'ready' ? cfg.value : null, ti = [
    item('n_subsets', { shown: String(ext.n_subsets), nums: [this._numCtl('n_subsets', 'v', '', ext.n_subsets, 1, !ed, exB('n_subsets'))] }),
    item('electrodes_per_subset', { shown: String(ext.electrodes_per_subset), nums: [this._numCtl('electrodes_per_subset', 'v', '', ext.electrodes_per_subset, 1, !ed, exB('electrodes_per_subset'))] }) ];
  if (li >= 2) ['grid_width', 'index_base', 'pitch_um'].forEach(function (k) { ti.push(item(k, { shown: cv ? self._f6(cv[k]) + (k === 'pitch_um' ? ' \u00b5m' : '') : '\u2013' })); });
  ti.push(item('w_size_s', { unit: 's', shown: this._f6(ext.w_size_s) + ' s', nums: [this._numCtl('w_size_s', 'v', '', ext.w_size_s, 0.001, !ed, exB('w_size_s'))] }),
          item('gaussian_window_s', { unit: 's', shown: this._f6(ext.gaussian_window_s) + ' s', nums: [this._numCtl('gaussian_window_s', 'v', '', ext.gaussian_window_s, 0.001, !ed, exB('gaussian_window_s'))] }));
  G.push({ tour: 'group-trace', title: 'Trace', items: ti });
  G.push({ tour: 'group-win', title: 'Window', items: [item('window_bins', { unit: 'bins', shown: st.W === null ? 'not set' : String(st.W) + ' bins',
    nums: [this._numCtl('window_bins', 'v', '', st.W, 1, !ed, function (x) { return { W: x === null ? null : Math.round(x) }; })], note: st.W === null && ed ? 'The windows need it set.' : '' })] });
  return G;
}
_complyVals() {
  var self = this, s = this.state, cs = this._cstate(), e = this._complyE(), C = this._C() || {}, act = s.workflow !== 'prepro', v = e && e.state === 'ready' ? e.value : null;
  var o = { state: cs, info: this._info('compliance_status', 'sheet'), active: act, known: false, rows: [], problems: [], err: '', path: s.sidecarIn, hasRef: !!s.sidecar,
    fieldName: this._name('reference_simulated_data') + ' (the path of a bank\u2019s sidecar file)',
    setPath: function (ev) { self.setState({ sidecarIn: ev && ev.target ? ev.target.value : '' }); },
    pathKey: function (ev) { if (ev && ev.key === 'Enter') self.setState({ sidecar: (self.state.sidecarIn || '').trim() || null }); },
    read: function () { self.setState({ sidecar: (self.state.sidecarIn || '').trim() || null }); },
    forget: function () { self.setState({ sidecar: null, sidecarIn: '' }); } };
  if (cs === 'off') { o.title = 'Not part of this workflow'; o.col = 'var(--muted)'; return o; }
  if (e && e.state === 'error') o.err = this._line(e.error);
  if (!v || v.state === 'none') { o.title = 'No simulated data given: nothing is checked'; o.col = 'var(--flag)'; if (!this._ready() && !o.err) o.err = ''; return o; }
  o.known = true; o.title = v.ok ? 'Compliant with the simulated data' : 'Not compliant with the simulated data'; o.col = v.ok ? 'var(--ok)' : 'var(--flag)';
  o.rows = this._checkRows(v); o.problems = (v.problems || []).map(function (t) { return { text: t }; }); return o;
}
_checkRows(v) { var self = this, IDS = { W: 'window_bins' };
  return (v.rows || []).map(function (r) { var ok = r.outcome === 'equal', bad = r.outcome === 'differs';
    return { key: r.name, mark: ok ? '\u2713' : bad ? '\u2717' : '\u2013', col: ok ? 'var(--ok)' : bad ? 'var(--flag)' : 'var(--muted)', name: self._name(IDS[r.name] || r.name),
      mine: self._plain(r.mine), bank: self._plain(r.bank), outcome: r.outcome }; }); }
_arrangeVals() {
  var self = this, s = this.state, a = this._arrNow(), A = this._ARRS().arrangements, R = this._reg().panels, li = this._li(), P = this._presets(), pk = this._presetK();
  var fr = this._slotFracs(A[a.arr]), sel = s.slotSel, cw = Math.max(1, s.cw), ch = Math.max(1, s.ch);
  var mini = fr.map(function (q) { var p = a.slots[q.slot], t = p ? R[p].title : '+', on = sel === q.slot;
    return { slot: q.slot, l: q.x * 100, t: q.y * 100, w: q.w * 100, h: q.h * 100, label: t, has: !!p, on: on, bd: on ? 'var(--accent)' : 'var(--line)', bg: on ? 'var(--sel)' : 'transparent',
      aria: 'Slot ' + q.slot.slice(1) + ', ' + (p ? R[p].title : 'empty'), removeAria: 'Empty slot ' + q.slot.slice(1), pick: function () { self.setState({ slotSel: on ? null : q.slot }); }, remove: function () { self._assign(q.slot, null); } }; });
  var placed = {}; Object.keys(a.slots).forEach(function (k) { placed[a.slots[k]] = k; });
  var panels = this._benchPanels().map(function (p) { var fits = !sel || self._fits(a.arr, sel, p);
    return { id: p, title: R[p].title, at: placed[p] ? 'slot ' + placed[p].slice(1) : 'not placed', dis: !sel || !fits, op: sel && !fits ? 0.4 : 1, tip: sel && !fits ? 'needs a wide place' : sel ? 'Place in slot ' + sel.slice(1) : 'Pick a slot first',
      pick: function () { if (sel) self._assign(sel, p); } }; });
  var presets = Object.keys(P).map(function (k) { return { id: k, label: k, on: pk === k, dis: false, pick: function () { self._pickPreset(k); } }; })
    .concat([{ id: 'mine', label: 'My arrangement', on: pk === 'mine', dis: !s.mine, pick: function () { if (s.mine) self.setState({ preset: 'mine', arr: s.mine.arrangement, slots: s.mine.slots, slotSel: null }); } }]);
  var thumbs = Object.keys(A).map(function (id) { return { id: id, aria: A[id].title, on: a.arr === id, bd: a.arr === id ? 'var(--accent)' : 'var(--line)', pick: function () { self._pickArr(id); },
    cells: self._slotFracs(A[id]).map(function (q) { return { l: q.x * 100 + 2, t: q.y * 100 + 6, w: q.w * 100 - 4, h: q.h * 100 - 12 }; }) }; });
  return { info: this._info('panel_arrangement', 'sheet'), selLabel: sel ? 'slot ' + sel.slice(1) + ': pick a panel' : 'pick a slot', aspect: Math.round(ch / cw * 1000) / 10, mini: mini, presets: presets, thumbs: thumbs, panels: panels,
    reset: function () { self._pickPreset(self._reg()['default'].bench); }, json: li >= 2 ? JSON.stringify({ layout: 'bench', arrangement: a.arr, slots: a.slots }, null, 2) : '',
    kept: 'My arrangement is kept in this browser.' }; }
_pickRec(name) { this._inv(['wb-desc?']); this.setState({ rec: name, recMenu: false, zoom: null, more: null, chosen: [], cmp: [], hover: null }); }

// ------------------------------------------------------------------ a panel's own options (the popover)
_opts(p) { var self = this, s = this.state, li = this._li(), set = function (o) { return function () { self.setState(o); }; };
  var o = function (id, name, shown, chips) { return { id: id, name: name, shown: shown, info: self._info(id, 'pop'), chips: chips }; };
  var ch = function (id, label, on, pick) { return { id: id, label: label, on: on, pick: pick, dis: false }; };
  if (p === 'probe') return [o('excluded_electrodes', 'A click on an electrode', '', [ch('tool:exclude', 'Excludes it', s.probeTool === 'exclude', set({ probeTool: 'exclude' })), ch('tool:choose', 'Selects it', s.probeTool === 'choose', set({ probeTool: 'choose' }))])]
    .concat(s.chosen.length ? [o('raster_selection', 'Selected', String(s.chosen.length), [ch('sel:clear', 'Clear the selection', false, set({ chosen: [] }))])] : []);
  if (p === 'map') { var out = [o('map_statistic', this._name('map_statistic'), '', this._statList().map(function (q) { return ch('stat:' + q.key, self._name(q.id), self._stat().key === q.key, set({ mapStat: q.key, mapLH: null })); })),
      o('map_mode', this._name('map_mode'), '', [ch('mode:cells', 'Per electrode', s.mapMode !== 'interp', set({ mapMode: 'cells' })), ch('mode:interp', 'Interpolated', s.mapMode === 'interp', set({ mapMode: 'interp' }))])];
    if (s.mapMode === 'interp') out.push(o('map_smooth_um', this._name('map_smooth_um'), s.mapSmooth + ' \u00b5m', [0, 30, 60, 120].map(function (v) { return ch('sm:' + v, v ? v + ' \u00b5m' : 'None', s.mapSmooth === v, set({ mapSmooth: v })); })));
    return out; }
  if (p === 'stats') { var R = this._recs() || [], cur = this._recName(), L = this._cmpList();
    var out2 = [o('stats_boxplot', 'Dots', '', [ch('pts:all', 'All', s.statsPoints !== 'beyond', set({ statsPoints: 'all' })), ch('pts:beyond', 'Beyond the whiskers', s.statsPoints === 'beyond', set({ statsPoints: 'beyond' }))])];
    if (R.length > 1) out2.push(o('stats_compare', this._name('stats_compare'), String(1 + L.filter(function (n) { return n !== cur; }).length), R.filter(function (x) { return x.name !== cur; }).map(function (x) { var on = L.indexOf(x.name) >= 0;
      return ch('cmp:' + x.name, x.name, on, function () { var c = self._cmpList().slice(), i = c.indexOf(x.name); if (i >= 0) c.splice(i, 1); else c.push(x.name); self.setState({ cmp: c }); }); })));
    return out2; }
  if (p === 'raster') { var raw = this._rView() === 'raw', out3 = [o('show_windows', 'Show windows', '', [ch('win:on', 'On', this._showWin(), set({ showWin: true })), ch('win:off', 'Off', !this._showWin(), set({ showWin: false }))]),
      o('stat_burst', 'Show bursts', '', [ch('bu:on', 'On', s.showBursts, set({ showBursts: true })), ch('bu:off', 'Off', !s.showBursts, set({ showBursts: false }))])];
    if (raw) out3.push(o('detect_threshold', 'Show threshold', '', [ch('thr:on', 'On', s.showThr, set({ showThr: true })), ch('thr:off', 'Off', !s.showThr, set({ showThr: false }))]),
      o('raster_selection', 'Traces as', '', [['auto', 'Auto'], ['lines', 'Lines'], ['map', 'Map']].map(function (q) { return ch('tm:' + q[0], q[1], s.rawMode === q[0], set({ rawMode: q[0] })); })));
    return out3; }
  if (p === 'trace') return [o('show_windows', 'Show windows', '', [ch('win:on', 'On', this._showWin(), set({ showWin: true })), ch('win:off', 'Off', !this._showWin(), set({ showWin: false }))])];
  if (p === 'checks') return [o('compliance_status', this._name('compliance_status'), this._cstate() === 'known' ? '' : '', [ch('open:comply', 'Open the Compliance page', false, set({ page: 'comply', more: null }))])];
  void li; return []; }

// ------------------------------------------------------------------ renderVals
renderVals() {
  var self = this, s = this.state, g = this._GEO(), li = this._li();
  var base = { layer: this._layer(), setRoot: this.setRoot, onKey: this.onKey, setCentre: this.setCentre, setSpin: this.setSpin, closeSheet: this.closeSheet, exClose: this.exClose, openArrange: this.openArrange };
  var empty = { recMany: false, recOne: false, recName: '', recMenuOn: false, wfMenuOn: false, toggleRec: this.toggleRec, toggleWf: this.toggleWf, wfLabel: '', wfInfo: { show: false }, kindLabel: '', recList: [], wfItems: [],
    railItems: [], sheetOn: false, panels: [], noPanels: false, exBar: { on: false }, exSheet: { on: false }, sb: { rec: '', span: '', chips: [], mark: '', busy: false, word: '', spinVis: 'hidden' } };
  if (s.sharedErr) return Object.assign(base, empty, { pageLine: 'The shared tables cannot be read: ' + s.sharedErr });
  if (!s.shared || !this.props.colors) return Object.assign(base, empty, { pageLine: 'Computing' });
  this._gate = false; var recsE = this._get('wb-recs?', 'recordings', {}); this._gate = this._gateNow();
  if (recsE.state === 'error') return Object.assign(base, empty, { pageLine: this._line(recsE.error) });
  var R = this._recs() || [], rname = this._recName(), de = this._descE(), d = this._desc();
  if (recsE.state === 'ready' && !R.length) return Object.assign(base, empty, { pageLine: 'The folder holds no recording the adapter reads.' });
  var pageLine = de && de.state === 'error' ? this._line(de.error) : '';
  this._detectE();
  // the page bar: the recording chooser (G3) and the workflow (D-218)
  var wf = s.workflow, wfL = this._WF().filter(function (q) { return q[0] === wf; })[0][1];
  var vals = Object.assign(base, {
    recMany: R.length > 1, recOne: R.length === 1, recName: rname || '', recMenuOn: s.recMenu && R.length > 1, toggleRec: this.toggleRec,
    recList: R.map(function (x) { return { name: x.name, on: x.name === rname, mark: x.name === rname ? '\u2713' : '', size: (x.size_bytes / 1048576).toFixed(1) + ' MB', pick: function () { self._pickRec(x.name); } }; }),
    wfMenuOn: s.wfMenu, toggleWf: this.toggleWf, wfLabel: wfL, wfInfo: this._info('workflow_kind', 'bar'),
    wfItems: this._WF().map(function (q) { return { id: q[0], label: q[1], on: q[0] === wf, mark: q[0] === wf ? '\u2713' : '', pick: function () { self.setState({ workflow: q[0], wfMenu: false }); } }; }),
    kindLabel: '', pageLine: pageLine });
  // the rail and the sheet
  var page = s.page, cs = this._cstate();
  vals.railItems = this._PAGES().map(function (q) { var on = page === q[0], flag = q[0] === 'comply' && cs === 'none';
    return { tour: 'rail-' + q[0], label: q[1], on: on, icon: self._ICON()[q[0]], col: on ? 'var(--accent)' : flag ? 'var(--flag)' : 'var(--muted)', bar: on ? 'var(--accent)' : 'transparent',
      pick: function () { self.setState({ page: on ? null : q[0], sel: null, selAt: null }); } }; });
  var P0 = this._PAGES().filter(function (q) { return q[0] === page; })[0];
  vals.sheetOn = !!P0; vals.sheetTitle = P0 ? P0[1] : ''; vals.sheetW = this._sheetW();
  vals.pgMeta = page === 'meta'; vals.pgState = page === 'state'; vals.pgSettings = page === 'settings'; vals.pgComply = page === 'comply'; vals.pgArrange = page === 'arrange';
  vals.metaQ = s.metaQ; vals.setMetaQ = this.setMetaQ;
  vals.meta = page === 'meta' ? this._metaVals() : { line: '', groups: [], table: { has: false } };
  vals.st = page === 'state' ? this._stateVals() : { info: { show: false }, line: '', chain: [], pipe: '', tool: [] };
  vals.groups = page === 'settings' ? this._settingsVals() : [];
  vals.roLabel = this._editable() ? 'Editable: the values are sent to the engine as they are set.' : 'Read-only in this layer: the settings are changed in the Author layer.';
  var sp = this._span(), dr = this._spanDraft && d && this._spanDraft.rec === d.name ? this._spanDraft : null;
  vals.spanName = this._name('preview_span'); vals.spanInfo = this._info('preview_span', 'sheet');
  vals.spanT = sp ? sp.T : 1; vals.spanStep = sp ? Math.max(0.001, Math.round(sp.T / 1000 * 1000) / 1000) : 0.01;
  vals.spanA = dr ? dr.t0 : sp ? sp.t0 : 0; vals.spanB = dr ? dr.t1 : sp ? sp.t1 : 1; vals.setA = this.setA; vals.setB = this.setB;
  vals.spanAShown = this._t3(vals.spanA) + ' s'; vals.spanBShown = this._t3(vals.spanB) + ' s'; vals.spanShown = this._t3(vals.spanB - vals.spanA) + ' s';
  var det = d ? d.detected || {} : {}, stE = d && page === 'settings' ? this._get(this._k('state', { r: d.name }), 'state', {}) : null, saved = stE && stE.state === 'ready' ? stE.value.steps[0].saved : false;
  vals.applyShow = !!d && d.kind === 'raw'; vals.applyBusy = s.applyBusy; vals.applyNow = this.applyNow; vals.applyErr = s.applyErr || '';
  vals.applyState = s.applyBusy ? 'Computing' : det.scope === 'whole' ? 'In force: the whole recording' + (saved ? ', saved' : '') : det.scope === 'span' ? 'In force: the preview of ' + this._t3(det.span[0]) + '\u2013' + this._t3(det.span[1]) + ' s' : 'Nothing is detected yet';
  var cfg = page === 'settings' ? this._cfgE() : null;
  vals.cfgJson = cfg && cfg.state === 'ready' ? JSON.stringify(cfg.value, null, 2) : ''; vals.cfgErr = cfg && cfg.state === 'error' ? this._line(cfg.error) : (cfg ? '' : d && !this._ready() ? 'Computing' : '');
  vals.cfgCopy = this.cfgCopy; vals.cfgCopyLabel = s.copied ? 'Copied' : 'Copy'; vals.cfgInfo = this._info('config_block', 'sheet');
  vals.cfgWhere = 'This block goes into the configuration file of the model: the same block whether the chain then runs on this computer or on a cluster.';
  vals.cp = this._complyVals();
  vals.ar = page === 'arrange' ? this._arrangeVals() : { info: { show: false }, mini: [], presets: [], thumbs: [], panels: [], json: '', aspect: 50, selLabel: '', kept: '' };
  vals.exSheet = vals.sheetOn ? this._exOf('sheet') : { on: false };
  vals.exBar = this._exOf('bar');
  vals.exPop = this._exOf('pop');
  // the panels
  var specs = {}, panels = [];
  if (d) {
    var rects = this._rects(), PR = this._reg().panels, hov = s.hover;
    rects.forEach(function (rc) { var id = rc.panel, body = { w: rc.w - 2 * g.pad - 2, h: rc.h - 2 * g.pad - 2 - g.hdrH - 1 };
      var foot = 0, legend = null, scale = null, cap = null;
      if (id === 'probe') { var items = self._legendItems(); if (items.length) { var lr = self._legendRows(body.w); legend = { h: g.legendH * lr, items: items }; foot = legend.h; } }
      if (id === 'map') { var F = self._mapFoot(), sr = self._scaleRows(body.w), q = self._stat(), C = self._C();
        scale = { h: g.scaleH * sr, name: F.name, lo: F.lo, hi: F.hi, removed: F.removed, steps: (C[q.fam] || []).map(function (c) { return { c: c }; }) }; foot = scale.h; }
      var spec = { state: 'empty' }, isCanvas = id !== 'checks';
      if (id === 'stats') { var bx = self._boxesFoot(body.w); cap = bx; foot = cap.h; }
      var drawH = body.h - foot;
      if (isCanvas) spec = self._panelSpec(id, { w: body.w, h: Math.max(40, drawH) });
      var scroll = false, fullH = drawH;
      if (id === 'stats' && window.SbiDraw) { var dd = spec.state === 'ready' ? spec.draw : spec.prev; if (dd) { var need = window.SbiDraw.boxesNeed(body.w, dd.data, dd.opt); if (need > drawH) { scroll = true; fullH = need; } } }
      specs[id] = spec;
      var title = id === 'raster' && self._rView() === 'raw' ? 'Raw traces' : PR[id].title;
      var checkRows = [];
      if (id === 'checks') { var ce = self._complyE(); if (ce && ce.state === 'ready' && ce.value.state === 'known') checkRows = self._checkRows(ce.value); }
      var moreOn = s.more === id;
      panels.push({ id: id, title: PR[id].title, l: rc.x, t: rc.y, w: rc.w, h: rc.h, state: spec.state,
        hasView: id === 'raster' && d.kind === 'raw', viewChips: [['raster', 'Raster'], ['raw', 'Raw traces']].map(function (q) { return { id: q[0], label: q[1], on: self._rView() === q[0], pick: function () { self.setState({ rView: q[0] }); } }; }),
        prov: self._prov(id, spec), more: function () { self.setState({ more: moreOn ? null : id, sel: null, selAt: null }); }, moreOn: moreOn, moreAria: title + ': options', opts: moreOn ? self._opts(id) : [],
        expand: function () { self.setState({ zoom: s.zoom === id ? null : id, more: null }); }, expandAria: s.zoom === id ? 'Back to the panels' : 'Expand ' + title, expLabel: s.zoom === id ? 'Back' : 'Expand',
        isCanvas: isCanvas, scroll: scroll, noScroll: !scroll, fullH: fullH, setCanvas: self._canvasRef(id), onScroll: null, aria: title,
        cursor: id === 'probe' || id === 'map' ? 'pointer' : id === 'raster' || id === 'trace' ? 'grab' : 'default',
        down: self._ptr(id).down, move: self._ptr(id).move, up: self._ptr(id).up, leave: self._ptr(id).leave, dbl: self._ptr(id).dbl,
        isChecks: id === 'checks', checkRows: checkRows, line: spec.state === 'error' ? spec.line : '', action: spec.action || null,
        tip: hov && hov.id === id ? hov : null, scale: scale, cap: cap, legend: legend });
    });
  }
  this._specs = specs;
  vals.panels = panels; vals.noPanels = !!d && !panels.length && !pageLine;
  if (!d && !pageLine) vals.pageLine = 'Computing';
  // the status row (D-218): the recording, the span, the steps, the compliance mark, what is being computed
  var chips = [];
  if (d) { var pp = this._steps(); pp.forEach(function (q) { chips.push({ id: q.name, label: self._stepTitle(q), pick: function () { self.setState({ page: 'state' }); } }); });
    if (d.kind === 'raw') chips.push({ id: 'detection', label: det.scope === 'whole' ? 'Detection: whole recording' : det.scope === 'span' ? 'Detection: preview' : 'Detection: none', pick: function () { self.setState({ page: 'state' }); } });
    var stt = this._settings(); if (stt && stt.excluded && stt.excluded.length) chips.push({ id: 'exclusion', label: 'Excluded: ' + stt.excluded.length, pick: function () { self.setState({ page: 'state' }); } }); }
  var mark = cs === 'off' ? '' : cs === 'known' ? (this._complyE().value.ok ? 'Compliant' : 'Not compliant') : cs === 'none' ? 'No simulated data given: nothing is checked' : '';
  var busy = this._busy();
  vals.sb = { rec: d ? d.name + ' \u00b7 ' + this._t3(d.duration_s) + ' s' : (rname || ''), span: sp ? this._t3(sp.t0) + '\u2013' + this._t3(sp.t1) + ' s' : '', chips: chips,
    mark: mark, markCol: cs === 'known' && this._complyE().value.ok ? 'var(--ok)' : 'var(--flag)', openComply: function () { self.setState({ page: 'comply' }); },
    busy: busy, word: this.props.marks ? this.props.marks.word : 'Computing', spinVis: busy ? 'visible' : 'hidden' };
  void li;
  return vals;
}
_boxesFoot(bw) { var self = this, d = this._desc(), sp = this._span(), L = this._cmpList(), txt = 'box: quartiles \u00b7 line: median \u00b7 whiskers: 1.5 IQR \u00b7 dots: electrodes', spans = '';
  if (d && sp && L.filter(function (n) { return n !== d.name; }).length) { var key = this._k('boxes', { r: d.name, t0: sp.t0, t1: sp.t1, n: [d.name].concat(L.filter(function (n) { return n !== d.name; })), st: this._boxStats() });
    var e = this._getF(key, function () { return self._boxesFetch([d.name].concat(L.filter(function (n) { return n !== d.name; })), self._boxStats(), sp); });
    if (e.state === 'ready' && e.value.spans) spans = Object.keys(e.value.spans).map(function (n) { var q = e.value.spans[n]; return n + ' ' + (q ? self._f6(q[0]) + '\u2013' + self._f6(q[1]) + ' s' : 'left out'); }).join(' \u00b7 '); }
  // the caption's lines at the panel's width (Lato 10.5 px: about 5.6 px a character, mono 6.4), so that the panel's
  // height counts them (G7) and nothing is cut
  var room = Math.max(60, bw - 16), lines = Math.ceil(txt.length * 5.6 / room) + (spans ? Math.ceil(spans.length * 6.4 / room) : 0);
  return { text: txt, spans: spans, h: 6 + 13 * lines }; }
_prov(id, spec) { var d = this._desc(); if (!d || id === 'checks' || id === 'probe') return '';
  if (spec.state === 'computing') return ''; if (spec.state !== 'ready') return '';
  if (id === 'raster' && this._rView() === 'raw') { var dt = spec.draw.data; return dt && dt.exact === false ? 'from the saved envelope' : 'computed now'; }
  var det = d.detected || {}; if (d.kind !== 'raw') return 'read from the file';
  var se = this._get(this._k('state', { r: d.name }), 'state', {}), saved = se.state === 'ready' && se.value.steps[0] && se.value.steps[0].saved;
  return det.scope === 'whole' ? (saved ? 'whole recording \u00b7 saved' : 'whole recording \u00b7 computed now') : 'preview of the span \u00b7 computed now'; }
}
