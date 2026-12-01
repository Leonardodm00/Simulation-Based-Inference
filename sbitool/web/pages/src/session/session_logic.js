// The session's page (specs/SPEC.md block 54; sec. 2.8 "The layers of use" with "Progress while something runs";
// the common entry of blocks 52 and 53). A PORT of the approved frames of the first canvas -- the guided screen
// (docs/tool/prototype/viewer/gen3.py: the steps Recording, Regions, Model, Inference, Posterior, Summary, the
// condensed row of dots, Back and Next, the probe with its statistic, the raster, the span, the run and its
// progress, the pooled result and the flagged share) and the Standard, Expert and Author frames (gen2.py: the
// windows, each window's posterior and gate, the calibration line, the per-network values, the sampling, the model
// file, the training and the search, the command, the author's commands) -- onto a live Session (blocks 49, 75, 76):
// NO data and NO computation here. Every number comes from the session engine through block 51's data layer
// (props.data.get, props.api.call, props.api.job for the LONG methods `windows` and `infer`); every drawing is
// window.SbiDraw's (blocks 72 and 54). What the page works out itself is geometry and labelling only: a canvas's
// size, a pixel position, the span's handles, a progress bar's width, a window's end (its start plus the
// engine's window_s), 1-based numbers for subregions and windows, a column of an array of draws.
// Classic JS (the runtime's helmet loads no script: the logic stays in the page), pure ASCII, LF only.
class Component extends DCLogic {
constructor(props) {
  super(props);
  var self = this;
  this.state = { step: 'recording', stat: 'rate_hz', sel: null, view: null, span: null, drafts: { n_post: '', seed: '', batch: '' },
    running: false, prog: null, seen: {}, result: null, runErr: null, staleNote: null, finished: null, runs: 0,
    excl: this._loadExcl(), exclReady: false, exclErr: null, exclBusy: false, winSel: 0, pairX: 0, pairY: 1,
    exSel: null, shared: null, sharedErr: null, copied: false };
  this._cv = {}; this._refs = {}; this._hits = {}; this._specs = {}; this._last = {}; this._geo = {}; this._t0 = 0; this._raf = 0;
  this._diag = { calls: [], panels: {}, drawn: {}, headline: null, windows: null, result: null };
  // for the checks: the client point of electrode e on a device drawing (its hit regions)
  this._diag.cellXY = function (id, e) { var h = self._hits[id], el = self._cv[id]; if (!h || !h.cells || !el) return null; var q = h.cells.filter(function (c) { return +c.e === +e; })[0]; if (!q) return null;
    var r = el.getBoundingClientRect(); return { x: r.left + q.x, y: r.top + q.y }; };
  this._diag.busy = function () { return self._busy(); };
  if (typeof window !== 'undefined') { window.__app = window.__app || {}; window.__app.session = this._diag; }
  this.setRoot = function (el) { self._root = el; };
  this.setScroll = function (el) { self._scroll = el; };
  this.setSpin = function (el) { self._spinEl = el; };
  this.cv = {};
  ['probe', 'raster', 'one', 'regions', 'curves', 'trials', 'spanraster', 'xraster', 'xtrace', 'wdevice', 'wgrid', 'wraster', 'wtrace', 'pairs', 'members'].forEach(function (id) { self.cv[id] = self._canvasRef(id); });
  this.onKey = function (e) { if (e && e.key === 'Escape' && self.state.exSel) self.setState({ exSel: null }); };
  this.exClose = function () { self.setState({ exSel: null }); };
  this.back = function () { self._move(-1); };
  this.next = function () { self._move(1); };
  this.goInference = function () { self._go('inference'); };
  this.goWindows = function () { self._go('windows'); };
  this.zoomIn = function () { self._zoom(0.5); };
  this.zoomOut = function () { self._zoom(2); };
  this.zoomFit = function () { self.setState({ view: null }); };
  this.probeClick = function (ev) { self._pick('probe', ev); };
  this.regionsClick = function (ev) { self._pick('regions', ev); };
  this.rasterClick = function (ev) { var h = self._hitAt('raster', ev); if (h && h.e !== undefined) self.setState({ sel: +h.e }); };
  this.gridClick = function (ev) { var h = self._hitAt('wgrid', ev); if (h && h.i !== undefined) self.setState({ winSel: h.i }); };
  this.winPrev = function () { self.setState({ winSel: Math.max(0, self.state.winSel - 1) }); };
  this.winNext = function () { var n = self._winList().n; self.setState({ winSel: Math.min(Math.max(0, n - 1), self.state.winSel + 1) }); };
  this.exclude = function () { self._toggleExclude(); };
  this.exclReset = function () { self._setExcluded([]); };
  this.setNpost = function (e) { self._draft('n_post', e); };
  this.setSeed = function (e) { self._draft('seed', e); };
  this.run = function () { self._run(); };
  this.setPairX = function (e) { self.setState({ pairX: +e.target.value }); };
  this.setPairY = function (e) { self.setState({ pairY: +e.target.value }); };
  this.copyCmd = function () { self._copy(); };
  this.dragDown = function (ev) { self._drag('down', ev); };
  this.dragMove = function (ev) { self._drag('move', ev); };
  this.dragUp = function (ev) { self._drag('up', ev); };
  this.setTrack = this._trackRef();
  this._docKey = function (e) { self.onKey(e); };
}

// ------------------------------------------------------------------ layers, steps
_layer() { var L = this.props.layer; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
_C() { return this.props.colors || null; }
// the guided screen's steps (gen3.py ALL, the workflow "Infer from a recording" without Load and Preprocessing: the
// model and the recording are loaded by the command that started the viewer, the preprocessing is the bundle's and
// is shown in Regions); the standard layer adds the windows (the Standard frame's "Windows" tab)
_STEPS() { var s = [['recording', 'Recording'], ['regions', 'Regions'], ['model', 'Model'], ['inference', 'Inference'], ['posterior', 'Posterior']];
  if (this._li() >= 1) s.push(['windows', 'Windows']); s.push(['summary', 'Summary']); return s; }
_step() { var s = this.state.step, L = this._STEPS(); return L.some(function (q) { return q[0] === s; }) ? s : (s === 'windows' ? 'posterior' : L[0][0]); }
_go(id) { this.setState({ step: id }); if (this._scroll) this._scroll.scrollTop = 0; }
_move(d) { var L = this._STEPS(), i = L.map(function (q) { return q[0]; }).indexOf(this._step()); var j = Math.max(0, Math.min(L.length - 1, i + d)); this._go(L[j][0]); }

// ------------------------------------------------------------------ explanations (shared/explain.json; explain_rt.js explainFor, as the frames inline it)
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
_info(id) { var self = this, on = this.state.exSel === id;
  return { show: !!this.props.explain, aria: 'Explain: ' + this._explain(id).name, on: on, go: function () { self.setState({ exSel: on ? null : id }); } }; }
_ex() { var id = this.state.exSel; if (!this.props.explain || !id) return { on: false, title: '', unit: '', sections: [] };
  var X = this._explain(id); return { on: true, title: X.name, unit: X.unit, sections: X.sections }; }
// display names (CONTRACT.md "Display names"): a campaign's or an arm's identifier is shown by its name in names.json
_dn(s) { var S = this.state.shared, N = S ? S.names : null; if (typeof s !== 'string' || !N) return s;
  var C = N.campaigns || {}, keys = Object.keys(C).sort(function (a, b) { return b.length - a.length; });
  keys.forEach(function (k) { if (s.indexOf(k) >= 0) s = s.split(k).join(C[k].label || k); }); return s; }

// ------------------------------------------------------------------ numbers as text (G4b)
_f3(v) { if (v === null || v === undefined || (typeof v === 'number' && !isFinite(v))) return '\u2013'; if (typeof v !== 'number') return String(v); return String(Number(v.toPrecision(3))); }
_f6(v) { if (v === null || v === undefined || (typeof v === 'number' && !isFinite(v))) return '\u2013'; if (typeof v !== 'number') return String(v); return String(Number(v.toPrecision(6))); }
_count(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009'); }
_s(t) { return this._f6(t) + ' s'; }
_dur(s) { if (s === null || s === undefined || !isFinite(s)) return '\u2013'; if (s < 60) return (s < 10 ? s.toFixed(1) : String(Math.round(s))) + ' s'; var m = s / 60; return (m < 10 ? m.toFixed(1) : String(Math.round(m))) + ' min'; }
_unit(u) { return !u || u === '1' ? 'no unit' : u; }
_plain(v) { var self = this; if (v === null || v === undefined) return '\u2013'; if (v === true) return 'yes'; if (v === false) return 'no';
  if (typeof v === 'number') return Number.isInteger(v) && Math.abs(v) >= 1000 ? this._count(v) : this._f6(v);
  if (typeof v === 'string') return this._dn(v);
  if (Array.isArray(v)) { if (!v.length) return 'none'; if (v.length > 12) return this._count(v.length) + ' values'; return v.map(function (x) { return typeof x === 'object' && x !== null && !Array.isArray(x) ? Object.keys(x).map(function (k) { return self._pretty(k) + ' ' + self._plain(x[k]); }).join(' \u00b7 ') : self._plain(x); }).join(', '); }
  if (v.shape) return v.shape.join(' x ') + ' values';
  return this._dn(JSON.stringify(v)); }
_pretty(k) { var s = String(k).replace(/_/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1); }
_line(err) { var e = err && err.error !== undefined ? err.error : err; return String(e === undefined || e === null ? '' : e).split('\n')[0]; }

// ------------------------------------------------------------------ the data layer (block 51); every engine call is logged for the checks
_call(method, args) { this._diag.calls.push({ method: method, args: args || {}, job: false }); return this.props.api.call('session', method, args || {}); }
_job(method, args, onP) { this._diag.calls.push({ method: method, args: args || {}, job: true }); return this.props.api.job('session', method, args || {}, onP); }
_get(key, method, args, job) { var self = this; if (!this.state.exclReady) return { state: 'computing', value: undefined, error: null };
  return this.props.data.get(key, function () { return job ? self._job(method, args) : self._call(method, args); }); }
_val(e) { return e && e.state === 'ready' ? e.value : null; }
_inv(list) { var d = this.props.data; list.forEach(function (p) { d.invalidate(p); }); }
// describe() as block 49 gives it (a value of another form is not used: the page then says so)
_desc() { if (!this.state.exclReady) return null; var e = this._get('ss-desc?', 'describe', {}), v = this._val(e) || this.props.data.previous('ss-desc?') || null;
  return v && v.recording && v.bundle && v.recording.electrodes && v.bundle.parameters ? v : null; }
_T() { var d = this._desc(); return d ? d.recording.duration_s : null; }
_ids() { var d = this._desc(); return d ? d.recording.electrodes.map(function (e) { return e.id; }) : []; }
_span() { var T = this._T(); if (T === null) return null; var s = this.state.span; if (!s) return [0, T]; return [Math.max(0, Math.min(T, s[0])), Math.max(0, Math.min(T, s[1]))]; }
_whole() { var s = this._span(), T = this._T(); return !!s && s[0] === 0 && s[1] === T; }
_spanArgs() { var s = this._span(); return this._whole() ? {} : { t0: s[0], t1: s[1] }; }
_spanKey() { var s = this._span(); return s ? s[0] + ',' + s[1] : ''; }
_subsE() { return this._get('ss-subs?', 'subregions', {}); }
_subs() { return this._val(this._subsE()) || this.props.data.previous('ss-subs?') || null; }
_statsE() { var s = this._span(); return s ? this._get('ss-stats?' + this._spanKey(), 'statistics', this._spanArgs()) : null; }
_spikesE() { return this._get('ss-spikes?', 'spikes', {}); }
_tracesE() { return this._get('ss-traces?', 'traces', {}); }
_winE() { var s = this._span(); return s ? this._get('ss-win?' + this._spanKey(), 'windows', this._spanArgs(), true) : null; }
_modelE() { return this._get('ss-model?', 'model', {}); }
_model() { return this._val(this._modelE()); }
// the windows shown: the inference's own (with its gate) when there is one, else windows() of the span
_winList() { var R = this.state.result, w = this._val(this._winE());
  if (R) return { n: R.n, subregion: R.windows.subregion, window_idx: R.windows.window_idx, t_start_s: R.windows.t_start_s, flag: R.gate.flag, p: R.gate.p, from: 'result' };
  if (w) return { n: w.n, subregion: w.subregion, window_idx: w.window_idx, t_start_s: w.t_start_s, flag: null, p: null, from: 'windows' };
  return { n: 0, subregion: [], window_idx: [], t_start_s: [], flag: null, p: null, from: null }; }

// ------------------------------------------------------------------ the excluded electrodes (set_excluded, D-189)
// The page keeps the list for its first drawing only (sessionStorage); the engine's list replaces it at mount.
_loadExcl() { try { var v = JSON.parse(sessionStorage.getItem('sbitool.session.excluded') || '[]'); return Array.isArray(v) ? v.map(Number) : []; } catch (e) { return []; } }
_saveExcl(L) { try { sessionStorage.setItem('sbitool.session.excluded', JSON.stringify(L)); } catch (e) { /* storage refused */ } }
_setExcluded(L) { var self = this; L = L.slice().sort(function (a, b) { return a - b; }); this.setState({ exclBusy: true });
  return this._call('set_excluded', { ids: L }).then(function () {
    self._saveExcl(L); self._inv(['ss-subs', 'ss-traces', 'ss-win', 'ss-wps', 'ss-wp', 'ss-repro']);
    var had = !!self.state.result;
    self.setState({ excl: L, exclErr: null, exclBusy: false, exclReady: true, result: null, prog: had ? null : self.state.prog, finished: had ? null : self.state.finished,
      staleNote: had ? 'The excluded electrodes changed since the inference: run it again.' : self.state.staleNote });
  }, function (err) { self.setState({ exclErr: self._line(err), exclBusy: false, exclReady: true }); }); }
// at mount the engine's own list is read (its `excluded`, a value the server reads): the engine, not this tab, says
// what is in force, so a page opened in another tab changes nothing on the engine
_readExcluded() { var self = this; return this._call('excluded', {}).then(function (L) { if (!self._mounted) return;
    L = (Array.isArray(L) ? L : []).map(Number); self._saveExcl(L); self.setState({ excl: L, exclErr: null, exclReady: true }); },
  function (err) { if (self._mounted) self.setState({ exclErr: self._line(err), exclReady: true }); }); }
_toggleExclude() { var e = this.state.sel; if (e === null || e === undefined) return; var L = this.state.excl.slice(), i = L.indexOf(e);
  if (i >= 0) L.splice(i, 1); else L.push(e); this._setExcluded(L); }

// ------------------------------------------------------------------ the span (G5: one slider with two handles; sec. 2.8: dragging on the raster)
_setSpan(t0, t1) { var T = this._T(); if (T === null) return; t0 = Math.max(0, Math.min(T, t0)); t1 = Math.max(0, Math.min(T, t1)); if (t1 < t0) { var x = t0; t0 = t1; t1 = x; }
  if (t1 - t0 < 0.01) return; this.setState({ span: [Math.round(t0 * 100) / 100, Math.round(t1 * 100) / 100], winSel: 0 }); }
_trackRef() { var self = this;
  return function (el) { if (self._trEl && self._trL) Object.keys(self._trL).forEach(function (t) { self._trEl.removeEventListener(t, self._trL[t]); }); self._trEl = el; self._trL = null; if (!el) return;
    var at = function (ev) { var r = el.getBoundingClientRect(), T = self._T() || 1; return Math.max(0, Math.min(1, (ev.clientX - r.left - 19) / Math.max(1, r.width - 38))) * T; };
    var L = { pointerdown: function (ev) { var t = at(ev), sp = self._span(); if (!sp) return; var h = Math.abs(t - sp[0]) <= Math.abs(t - sp[1]) ? 0 : 1; self._trDrag = h; try { el.setPointerCapture(ev.pointerId); } catch (e) { /* none */ } self._handle(h, t); },
      pointermove: function (ev) { if (self._trDrag !== undefined && self._trDrag !== null) self._handle(self._trDrag, at(ev)); },
      pointerup: function () { self._trDrag = null; },
      keydown: function (ev) { var h = ev.target && ev.target.getAttribute ? ev.target.getAttribute('data-h') : null; if (h === null) return;
        var dd = ev.key === 'ArrowLeft' || ev.key === 'ArrowDown' ? -1 : ev.key === 'ArrowRight' || ev.key === 'ArrowUp' ? 1 : 0; if (!dd) return;
        var sp = self._span(); self._handle(+h, sp[+h] + dd * (ev.shiftKey ? 1 : 0.1)); ev.preventDefault(); } };
    Object.keys(L).forEach(function (t) { el.addEventListener(t, L[t]); }); self._trL = L; }; }
_handle(h, t) { var sp = this._span(); if (!sp) return; t = Math.round(t * 10) / 10; if (h === 0) this._setSpan(Math.min(t, sp[1] - 0.1), sp[1]); else this._setSpan(sp[0], Math.max(t, sp[0] + 0.1)); }
_pct(t) { var T = this._T() || 1; return 'calc(19px + (100% - 38px) * ' + (t / T).toFixed(5) + ')'; }
_drag(kind, ev) { var g = this._geo.spanraster, el = this._cv.spanraster, T = this._T(); if (!g || !el || T === null) return;
  var r = el.getBoundingClientRect(), t = Math.max(0, Math.min(T, (ev.clientX - r.left - g.x0) / Math.max(1, g.x1 - g.x0) * T));
  if (kind === 'down') { this._dragFrom = t; try { el.setPointerCapture(ev.pointerId); } catch (e) { /* none */ } return; }
  if (this._dragFrom === null || this._dragFrom === undefined) return;
  if (kind === 'move') { if (Math.abs(t - this._dragFrom) * (g.x1 - g.x0) / T > 3) this._dragNow = t; return; }
  if (kind === 'up') { if (this._dragNow !== undefined && this._dragNow !== null) this._setSpan(Math.min(this._dragFrom, this._dragNow), Math.max(this._dragFrom, this._dragNow)); this._dragFrom = null; this._dragNow = null; } }

// ------------------------------------------------------------------ the inference (a job; its progress at the layer's level, sec. 2.8 "Progress while something runs")
_draft(k, e) { var d = Object.assign({}, this.state.drafts); d[k] = e && e.target ? e.target.value : ''; this.setState({ drafts: d }); }
_sample() { var d = this._desc(); return d && d.bundle && d.bundle.sample ? d.bundle.sample : {}; }
_intOr(s, dflt) { if (s === '' || s === null || s === undefined) return dflt; var v = Number(s); return isFinite(v) ? v : s; }
_run() { var self = this, sp = this._span(); if (!sp || this.state.running) return;
  var S = this._sample(), args = Object.assign({}, this._spanArgs()), dr = this.state.drafts;
  var np = this._intOr(dr.n_post, null); if (np !== null) args.n_post = np;
  if (this._li() >= 2) { var sd = this._intOr(dr.seed, null); if (sd !== null) args.seed = sd; }
  var seen = {}, runs = this.state.runs + 1;
  this.setState({ running: true, runErr: null, prog: null, seen: seen, finished: null, staleNote: null, runs: runs });
  this._job('infer', args, function (rec) { if (!rec) return; var sn = Object.assign({}, self.state.seen); if (rec.stage) sn[rec.stage_index] = rec.stage; self.setState({ prog: rec, seen: sn }); })
    .then(function (res) { self._inv(['ss-wps', 'ss-wp', 'ss-repro']); self._diag.result = res;
      self.setState({ running: false, result: res, resultSpan: sp.slice(), finished: self.state.prog ? self.state.prog.elapsed_s : null, winSel: 0 }); },
      function (err) { self.setState({ running: false, runErr: self._line(err), prog: null }); }); }
_SENT() { return { infer: 'Drawing each window\u2019s posterior with the model\u2019s networks', windows: 'Cutting the span into windows' }; }
_progVals() {
  var s = this.state, P = s.prog, li = this._li(), self = this;
  if (!s.running && !(s.finished !== null && s.result)) return { on: false, sentence: '', time: '', pct: '0%', stages: [], counts: '', detail: [], detailNote: '' };
  if (!s.running) return { on: true, sentence: 'Done', time: 'finished in ' + this._dur(s.finished), pct: '100%', stages: [], counts: '', detail: [], detailNote: '' };
  if (!P) return { on: true, sentence: this._SENT().infer, time: 'starting', pct: '0%', stages: [], counts: '', detail: [], detailNote: '' };
  var n = Math.max(1, P.n_stages || 1), k = Math.max(1, P.stage_index || 1), frac = P.total ? Math.min(1, (P.done || 0) / P.total) : 0;
  var rem = P.remaining_s === null || P.remaining_s === undefined ? 'estimating the time left' : (P.total_is_bound ? 'at most ' : 'about ') + this._dur(P.remaining_s) + ' left in this stage';
  var stages = []; for (var i = 1; i <= n; i++) stages.push({ label: s.seen[i] || 'stage ' + i, cur: i === k ? 'step' : 'false' });
  var det = P.detail && typeof P.detail === 'object' ? Object.keys(P.detail).map(function (q) { return { k: self._pretty(q), v: self._plain(P.detail[q]) }; }) : [];
  return { on: true, sentence: this._SENT()[P.operation] || P.operation, time: rem, pct: (100 * ((k - 1) + frac) / n).toFixed(1) + '%', stages: li >= 1 ? stages : [],
    counts: 'Stage ' + k + ' of ' + n + ': ' + (P.stage || '') + ' \u00b7 ' + (P.done || 0) + ' of ' + (P.total === null || P.total === undefined ? 'an unknown number' : (P.total_is_bound ? 'at most ' : '') + P.total) + ' \u00b7 ' + this._dur(P.elapsed_s) + ' elapsed',
    detail: det, detailNote: det.length ? '' : 'The engine reports no live numbers and no log lines for this operation.' }; }

// ------------------------------------------------------------------ canvases (SbiDraw; the waiting mark of block 51, V7)
_canvasRef(id) { var self = this; if (!this._refs[id]) this._refs[id] = function (el) { if (el) self._cv[id] = el; else delete self._cv[id]; }; return this._refs[id]; }
_hitAt(id, ev) { var h = this._hits[id], el = this._cv[id]; if (!h || !h.at || !el) return null; var r = el.getBoundingClientRect(); return h.at(ev.clientX - r.left, ev.clientY - r.top); }
_pick(id, ev) { var h = this._hitAt(id, ev); if (h && h.e !== undefined) this.setState({ sel: +h.e }); }
_zoom(f) { var T = this._T(); if (T === null) return; var v = this.state.view || [0, T], c = (v[0] + v[1]) / 2, l = Math.max(Math.min(T, 0.05), Math.min(T, (v[1] - v[0]) * f));
  var a = Math.max(0, Math.min(T - l, c - l / 2)); this.setState({ view: l >= T ? null : [a, a + l] }); }
// spec: {state: 'ready' | 'computing' | 'error', draw: {fn, data, opt} | null}; a computing panel keeps its last drawing, dimmed
_spec(id, entries, make) { var st = 'ready'; (entries || []).forEach(function (e) { if (!e || e.state === 'computing') st = 'computing'; else if (e.state === 'error' && st !== 'computing') st = 'error'; });
  var draw = st === 'ready' ? make() : null; this._specs[id] = { state: st, draw: draw }; return this._specs[id]; }
_drawAll(onlyWaiting) {
  var self = this, D = window.SbiDraw, C = this._C(), M = this.props.marks, dpr = window.devicePixelRatio || 1, now = (typeof performance !== 'undefined' ? performance.now() : 0) / 1000;
  if (!D || !C) return false; var anyWait = false;
  Object.keys(this._cv).forEach(function (id) { var el = self._cv[id], sp = self._specs[id]; if (!el || !sp || !el.isConnected) return;
    var waiting = sp.state === 'computing'; if (waiting) anyWait = true; if (onlyWaiting && !waiting) return;
    var w = Math.max(40, Math.round(el.clientWidth || 300)), h = Math.max(30, Math.round(el.clientHeight || 150));
    if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
    var ctx = el.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    var dr = waiting ? (self._last[id] || null) : sp.draw, hit = null, rect = { x: 0, y: 0, w: w, h: h };
    if (!waiting && dr) self._last[id] = dr;
    if (dr) { try { hit = D[dr.fn](ctx, rect, dr.data, Object.assign({ colors: C }, dr.opt)); } catch (err) { console.error('[session] ' + id + ': ' + (err && err.stack ? err.stack.split('\n').slice(0, 2).join(' | ') : err)); } }
    else { ctx.fillStyle = C.surface; ctx.fillRect(0, 0, w, h); if (sp.state === 'error' && sp.line) { ctx.fillStyle = C.muted; ctx.font = '12px ' + (getComputedStyle(document.documentElement).getPropertyValue('--font-ui') || 'sans-serif'); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(sp.line, w / 2, h / 2); } }
    if (waiting) M.waiting(ctx, w, h, C, now - self._t0, !!self.props.calm);
    if (!waiting) { self._hits[id] = hit; self._diag.drawn[id] = (self._diag.drawn[id] || 0) + 1; }
    self._diag.panels[id] = { fn: dr ? dr.fn : null, waiting: waiting, state: sp.state, summary: self._sum(dr, hit) };
    if (id === 'spanraster' && dr) { var P = D.timePlot(rect); self._geo.spanraster = { x0: P.x0, x1: P.x1, w: w }; }
  });
  if (this._spinEl && M) { var sc = this._spinEl, sctx = sc.getContext('2d'), px = Math.round(16 * dpr); if (sc.width !== px) { sc.width = px; sc.height = px; }
    sctx.setTransform(dpr, 0, 0, dpr, 0, 0); sctx.clearRect(0, 0, 16, 16); M.spinner(sctx, 8, 8, 7, now - this._t0, C.accent, !!this.props.calm); }
  var g = this._geo.spanraster, sh = this._shadeNow(); if (g && (!this._shadeAt || this._shadeAt !== sh)) { this._shadeAt = sh; var self2 = this; setTimeout(function () { if (self2._mounted) self2.forceUpdate(); }, 0); }
  return anyWait || this._busy(); }
_sum(dr, hit) { if (!dr || !hit) return null; var o = {};
  if (dr.fn === 'raster') { o.dots = hit.dots; o.rows = (hit.rows || []).map(function (r) { return r.e; }); }
  if (dr.fn === 'device') { o.cells = (hit.cells || []).length; o.lo = hit.lo; o.hi = hit.hi; }
  if (dr.fn === 'interval' || dr.fn === 'marginal') { o.dots = (hit.dots || []).length; o.flags = (hit.dots || []).filter(function (d) { return d.flag; }).length; o.bar = hit.bar; }
  if (dr.fn === 'windowGrid') { o.cells = (hit.cells || []).length; o.flagged = (hit.cells || []).filter(function (c) { return c.flag; }).length; }
  if (dr.fn === 'trace') { o.ymax = hit.ymax; o.series = (hit.series || []).length; }
  if (dr.fn === 'members') { o.rows = (hit.rows || []).length; }
  if (dr.fn === 'pairs') { o.n = hit.n; }
  if (dr.fn === 'curves') { o.lines = (hit.lines || []).length; }
  if (dr.fn === 'trials') { o.dots = hit.dots; o.chosen = !!hit.chosen; }
  return o; }
_shadeNow() { var g = this._geo.spanraster, sp = this._span(), T = this._T(); if (!g || !sp || !T) return ''; return sp[0] + ',' + sp[1] + ',' + g.x0 + ',' + g.x1; }
_busy() { var api = this.props.api, d = this.props.data; return (d && d.pending() > 0) || (api && api.running && api.running() > 0) || this.state.running; }
_loop() { var self = this; if (this._raf || this.props.calm) return;
  this._raf = requestAnimationFrame(function () { self._raf = 0; if (!self._mounted) return; if (self._drawAll(true)) self._loop(); }); }
componentDidMount() { var self = this; this._mounted = true; this._t0 = (typeof performance !== 'undefined' ? performance.now() : 0) / 1000;
  this.props.data.invalidate('ss-');
  document.addEventListener('keydown', this._docKey);
  var get = function (n) { return fetch('/web/shared/' + n + '.json', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(n + '.json: HTTP ' + r.status); return r.json(); }); };
  Promise.all(['explain', 'names'].map(get)).then(function (J) { self.setState({ shared: { explain: J[0], names: J[1] } }); },
    function (err) { self.setState({ sharedErr: String(err && err.message ? err.message : err) }); });
  // the engine is first asked what it is (describe, once): only a session's description lets the page ask for
  // anything else (a stand-in engine of another form gets one call and the page's one line)
  this._call('describe', {}).then(function (v) { if (!self._mounted) return; if (v && v.recording && v.bundle && v.recording.electrodes && v.bundle.parameters) self._readExcluded();
    else self.setState({ formErr: 'The session engine\u2019s description is not of the form this page reads (block 49\u2019s describe()).' }); },
    function (err) { if (self._mounted) self.setState({ formErr: self._line(err) }); }); }
componentDidUpdate() { if (this._drawAll(false)) this._loop(); }
componentWillUnmount() { this._mounted = false; document.removeEventListener('keydown', this._docKey); if (this._raf) cancelAnimationFrame(this._raf); }
_copy() { var self = this, c = this._val(this._reproE()); if (!c || !c.line) return;
  var done = function () { self.setState({ copied: true }); setTimeout(function () { if (self._mounted) self.setState({ copied: false }); }, 1500); };
  try { navigator.clipboard.writeText(c.line).then(done, done); } catch (e) { done(); } }
_reproE() { var R = this.state.result; if (!R || this._li() < 2) return null; return this._get('ss-repro?' + this.state.runs, 'reproduce', {}); }

// ------------------------------------------------------------------ the values of the markup
renderVals() {
  var self = this, s = this.state, li = this._li(), step = this._step(), d = this._desc(), C = this._C(), T = this._T(), sp = this._span();
  var descE = s.exclReady ? this._get('ss-desc?', 'describe', {}) : { state: 'computing' }, rec = d ? d.recording : null, B = d ? d.bundle : null, card = B && B.card ? B.card : {};
  var steps = this._STEPS(), si = steps.map(function (q) { return q[0]; }).indexOf(step);
  var show = { recording: false, regions: false, model: false, inference: false, posterior: false, windows: false, summary: false }; steps.forEach(function (q) { show[q[0]] = q[0] === step; });
  var subs = this._subs(), subsE = this._subsE(), ids = this._ids(), excl = s.excl, R = s.result, model = li >= 1 ? this._model() : null, modelE = li >= 1 ? this._modelE() : null;
  var view = s.view || (T !== null ? [0, T] : [0, 1]);
  var stat = { rate_hz: ['Rate', 'stat_firing_rate', 'Firing rate', 'Hz'], isi_cv: ['Regularity', 'stat_cv_isi', 'CV of the intervals', ''], n: ['Spikes', 'stat_spike_count', 'Spike count', 'spikes'] };
  var sk = stat[s.stat] ? s.stat : 'rate_hz';
  var statsE = this._statsE(), stats = this._val(statsE), vals = null;
  if (stats) { vals = {}; Object.keys(stats).forEach(function (e) { vals[e] = stats[e][sk]; }); }
  var spikesE = this._spikesE(), spikes = this._val(spikesE), tracesE = this._tracesE(), winE = this._winE(), win = this._val(winE);
  var E = rec ? rec.electrodes : [];
  // ---------- the drawings of the step shown
  if (step === 'recording') {
    var pr = this._spec('probe', [descE, statsE], function () { return { fn: 'device', data: { electrodes: E, values: vals, regions: null }, opt: { excluded: excl, selected: s.sel } }; });
    this._legend = pr.draw ? null : this._legend;
    this._spec('raster', [spikesE], function () { return { fn: 'raster', data: { spikes: spikes }, opt: { view: view, rows: ids, selected: s.sel !== null ? [s.sel] : [], excluded: excl } }; });
    this._spec('one', [spikesE], function () { return { fn: 'raster', data: { spikes: spikes }, opt: { view: view, rows: s.sel !== null ? [s.sel] : [], empty: 'choose an electrode on the probe or the raster' } }; });
  }
  if (step === 'regions') this._spec('regions', [descE, subsE], function () { return { fn: 'device', data: { electrodes: E, values: null, regions: subs }, opt: { excluded: excl, selected: s.sel } }; });
  var training = model ? model.training : null;
  if (step === 'model' && li >= 2) {
    var mE = [modelE];
    this._spec('curves', mE, function () { return { fn: 'curves', data: { members: training ? training.members : [] }, opt: { empty: 'the bundle holds no training curve' } }; });
    this._spec('trials', mE, function () { return { fn: 'trials', data: training && training.search ? training.search : {}, opt: { empty: 'the bundle holds no search' } }; });
  }
  var wl = this._winList(), ws = d ? d.window_s : null, wsel = Math.max(0, Math.min(Math.max(0, wl.n - 1), s.winSel));
  var traces = this._val(tracesE), wSub = wl.n ? wl.subregion[wsel] : null, wT = wl.n ? wl.t_start_s[wsel] : null;
  var members = subs && wSub !== null && subs[wSub] ? subs[wSub].members : [];
  if (step === 'inference') {
    this._spec('spanraster', [spikesE], function () { return { fn: 'raster', data: { spikes: spikes }, opt: { view: T !== null ? [0, T] : [0, 1], rows: ids, excluded: excl } }; });
    var x0 = win && win.n ? win : null, xs = x0 ? x0.subregion[0] : null, xt = x0 ? x0.t_start_s[0] : null, xm = subs && xs !== null && subs[xs] ? subs[xs].members : [];
    this._spec('xraster', [spikesE, winE, subsE], function () { return { fn: 'raster', data: { spikes: spikes }, opt: { view: xt !== null ? [xt, xt + ws] : [0, 1], rows: xm, empty: 'no whole window in the span' } }; });
    this._spec('xtrace', [tracesE, winE], function () { return { fn: 'trace', data: { fs_hz: traces.fs_ifr_hz, x: traces.x }, opt: { view: xt !== null ? [xt, xt + ws] : [0, 1], regions: xs !== null ? [xs] : [], empty: 'no whole window in the span' } }; });
    this._ex0 = { sub: xs, t: xt, m: xm.length };
  }
  var runWait = s.running ? { state: 'computing' } : { state: 'ready' };
  if (step === 'posterior' && R) R.parameters.forEach(function (p, j) { var id = 'post' + j; self.cv[id] = self.cv[id] || self._canvasRef(id);
    self._spec(id, [runWait], function () { return { fn: 'interval', data: { bounds: p.bounds, pooled: p.pooled, windows_q50: p.windows_q50, unit: p.unit, flag: R.gate.flag }, opt: {} }; }); });
  if (step === 'posterior' && !R && s.running && this._lastR) this._lastR.parameters.forEach(function (p, j) { self._specs['post' + j] = { state: 'computing', draw: null }; });
  var wpE = null, wp = null, wps = null;
  if (step === 'windows') {
    var gridWait = s.running || (!R && (!winE || winE.state === 'computing'));
    this._spec('wdevice', [descE, subsE], function () { return { fn: 'device', data: { electrodes: E, values: null, regions: subs }, opt: { excluded: excl, region: wSub } }; });
    this._spec('wgrid', [gridWait ? { state: 'computing' } : { state: 'ready' }, subsE], function () { return { fn: 'windowGrid', data: { subregion: wl.subregion, window_idx: wl.window_idx, t_start_s: wl.t_start_s, flag: wl.flag, n_sub: subs ? subs.length : undefined }, opt: { selected: wl.n ? wsel : null, empty: 'no whole window in the span' } }; });
    this._spec('wraster', [spikesE, subsE, gridWait ? { state: 'computing' } : { state: 'ready' }], function () { return { fn: 'raster', data: { spikes: spikes }, opt: { view: wT !== null ? [wT, wT + ws] : [0, 1], rows: members, empty: 'no whole window in the span' } }; });
    this._spec('wtrace', [tracesE, gridWait ? { state: 'computing' } : { state: 'ready' }], function () { return { fn: 'trace', data: { fs_hz: traces.fs_ifr_hz, x: traces.x }, opt: { view: wT !== null ? [wT, wT + ws] : [0, 1], regions: wSub !== null ? [wSub] : [], empty: 'no whole window in the span' } }; });
    if (R && wl.n) {
      var wpsE = this._get('ss-wps?' + s.runs, 'window_posteriors', {}); wps = this._val(wpsE);
      wpE = this._get('ss-wp?' + s.runs + '&row=' + wsel, 'window_posterior', { row: wsel }); wp = this._val(wpE);
      var dr = wp ? wp.draws : null, cols = dr && dr.shape ? dr.shape[1] : (dr && dr[0] ? dr[0].length : 0), mrow = dr && dr.shape ? dr.shape[0] : (dr ? dr.length : 0);
      var col = function (j) { var out = []; for (var i = 0; i < mrow; i++) out.push(dr.shape ? dr[i * cols + j] : dr[i][j]); return out; };
      R.parameters.forEach(function (p, j) { var id = 'wpost' + j; self.cv[id] = self.cv[id] || self._canvasRef(id);
        self._spec(id, [wpE, runWait], function () { return { fn: 'marginal', data: { values: col(j), q05: self._at(wp.q05, j), q50: self._at(wp.q50, j), q95: self._at(wp.q95, j), bounds: p.bounds, unit: p.unit }, opt: {} }; }); });
      var px = Math.min(s.pairX, R.parameters.length - 1), py = Math.min(s.pairY, R.parameters.length - 1);
      this._spec('pairs', [wpE, runWait], function () { var a = R.parameters[px], b = R.parameters[py]; return { fn: 'pairs', data: { x: col(px), y: col(py), xb: a.bounds, yb: b.bounds, xname: a.name, yname: b.name, xunit: a.unit, yunit: b.unit }, opt: {} }; });
      if (li >= 2) this._spec('members', [wpE, runWait], function () { return { fn: 'members', data: { members: wp.members, alpha: R.gate.alpha }, opt: {} }; });
    }
  }
  // ---------- the texts
  var stK = stat[sk], lo = null, hi = null;
  if (vals) { Object.keys(vals).forEach(function (e) { var v = vals[e]; if (v !== null && v !== undefined && isFinite(v)) { lo = lo === null ? v : Math.min(lo, v); hi = hi === null ? v : Math.max(hi, v); } }); }
  var grad = C && C.seq1 ? 'linear-gradient(90deg, ' + C.seq1.join(', ') + ')' : 'transparent';
  var selSt = stats && s.sel !== null ? stats[s.sel] : null, selSub = subs ? subs.filter(function (q) { return q.members.indexOf(s.sel) >= 0; })[0] : null;
  var selLine = s.sel === null ? 'Choose an electrode on the probe or the raster.' : 'Electrode ' + s.sel + (selSt ? ' \u00b7 ' + this._f3(selSt.rate_hz) + ' Hz \u00b7 ' + selSt.n + ' spikes \u00b7 CV ' + this._f3(selSt.isi_cv) : '') +
    (excl.indexOf(s.sel) >= 0 ? ' \u00b7 excluded' : selSub ? ' \u00b7 subregion ' + (selSub.index + 1) : subs ? ' \u00b7 in no subregion' : '');
  var ext = B ? B.extraction || {} : {}, extKeys = li >= 2 ? Object.keys(ext).sort() : ['electrodes_per_subset', 'n_subsets', 'mfr_threshold_hz', 'w_size_s', 'gaussian_window_s'];
  var EXID = { electrodes_per_subset: 'electrodes_per_subset', n_subsets: 'n_subsets', mfr_threshold_hz: 'mfr_threshold_hz', w_size_s: 'w_size_s', gaussian_window_s: 'gaussian_window_s', grid_width: 'grid_width', pitch_um: 'pitch_um', fs_raw_hz: 'fs_raw_hz', index_base: 'index_base', mfr_max_hz: 'mfr_max_hz' };
  var UN = { mfr_threshold_hz: 'Hz', mfr_max_hz: 'Hz', w_size_s: 's', gaussian_window_s: 's', pitch_um: '\u00b5m', fs_raw_hz: 'Hz' };
  var extRows = extKeys.filter(function (k) { return k in ext; }).map(function (k) { var id = EXID[k], X = id ? self._explain(id) : null;
    return { key: k, name: X && X.found ? X.name : self._pretty(k), value: self._plain(ext[k]) + (UN[k] && ext[k] !== null ? ' ' + UN[k] : ''), info: id ? self._info(id) : { show: false } }; });
  if (d) { var wb = self._explain('window_bins'); extRows.push({ key: 'W', name: wb.found ? wb.name : 'Window length', value: d.W + ' bins = ' + this._f6(d.window_s) + ' s', info: this._info('window_bins') }); }
  // the model (the card's header: describe(), block 49; the whole card and the rest: model(), block 76)
  var hdr = model && model.card && model.card.header ? model.card.header : card || {};
  var P = B ? B.parameters : { names: [], units: [] }, arm = hdr.training && hdr.training.arm ? this._armName(hdr.training.arm) : null;
  var mrows = [{ k: 'Infers', v: P.names.map(function (n, j) { var u = P.units[j]; return n + (u && u !== '1' ? ' [' + u + ']' : ''); }).join(' \u00b7 ') }];
  if (hdr.simulator || hdr.training) mrows.push({ k: 'Trained on', v: [hdr.simulator && hdr.simulator.model_type ? hdr.simulator.model_type : null, hdr.training && hdr.training.members ? hdr.training.members + ' neural networks' : null, arm ? 'arm ' + arm : null].filter(Boolean).join(', ') });
  if (ext && d) mrows.push({ k: 'Reads', v: ext.n_subsets + ' subregions of ' + ext.electrodes_per_subset + ' electrodes, bins of ' + this._f6(ext.w_size_s) + ' s, windows of ' + this._f6(d.window_s) + ' s' });
  if (hdr.authors || hdr.licence) mrows.push({ k: 'Authors, licence', v: [(Array.isArray(hdr.authors) ? hdr.authors : hdr.authors ? [hdr.authors] : []).map(function (a) { return a && a.name ? a.name : String(a); }).join(', ') || '\u2013', hdr.licence || '\u2013'].join(' \u00b7 ') });
  var ev = model ? model.evaluation : null, calib = { line: '', rows: [], axes: [] };
  if (li >= 1) {
    if (modelE && modelE.state === 'error') calib.line = this._line(modelE.error);
    else if (!model) calib.line = 'Computing';
    else if (!ev) calib.line = 'The bundle holds no held-out evaluation.';
    else { var cov = ev.coverage && ev.coverage.at ? ev.coverage.at['0.90'] : null;
      calib.rows.push({ k: '90% intervals cover', v: this._f3(cov) });
      if (ev.sbc) calib.rows.push({ k: 'SBC, ranks not uniform (Holm)', v: ev.sbc.n_rejected + ' of ' + (ev.sbc.ks_p || []).length + ' parameters' });
      if (ev.tarp && ev.tarp.random) calib.rows.push({ k: 'TARP, KS p', v: this._f3(ev.tarp.random.ks_p) });
      if (li >= 2 && ev.nll) calib.rows.push({ k: 'NLL, mean over held-out rows', v: this._f6(ev.nll.mean) + ' nats' });
      if (li >= 2 && ev.coverage && ev.coverage.verdict) calib.rows.push({ k: 'The evaluation\u2019s reading of the coverage', v: ev.coverage.verdict });
      if (li >= 2 && ev.coverage && ev.coverage.at) Object.keys(ev.coverage.at).sort().forEach(function (q) { calib.rows.push({ k: 'Coverage at ' + q, v: self._f3(ev.coverage.at[q]) }); });
      if (li >= 2 && ev.recovery && ev.recovery.axes) calib.axes = ev.recovery.axes.map(function (ax, j) { return { a: ax, c: self._f3(ev.recovery.contraction[j]), r: self._f3(ev.recovery.rmse[j]), v: self._f3(ev.recovery.interval90_coverage[j]), s: ev.sbc && ev.sbc.ks_p ? self._f3(ev.sbc.ks_p[j]) : '\u2013' }; }); } }
  var cardRows = [], flat = function (o, ind) { Object.keys(o).forEach(function (k) { var v = o[k];
    if (v && typeof v === 'object' && !Array.isArray(v) && !v.shape) { cardRows.push({ k: self._pretty(k), v: '', indent: ind }); flat(v, ind + 16); }
    else cardRows.push({ k: self._pretty(k), v: self._plain(v), indent: ind }); }); };
  if (li >= 1) flat(hdr || {}, 0);
  var mb = model ? model.bundle : null, fileRows = [];
  if (li >= 2) { fileRows = [{ k: 'Name', key: 'name', v: mb ? mb.name : B ? B.name : '\u2013' }, { k: 'sha256', key: 'sha256', v: mb ? mb.sha256 : B ? B.sha256 : '\u2013' }];
    if (mb) fileRows.push({ k: 'Format', key: 'schema', v: mb.schema }, { k: 'Size', key: 'size_bytes', v: this._count(mb.size_bytes) + ' bytes' }, { k: 'File', key: 'path', v: mb.path }); }
  var chk = model ? model.check : null, checkLine = li < 2 ? '' : !model ? (modelE && modelE.state === 'error' ? this._line(modelE.error) : 'Computing') : chk && chk.length ? 'The bundle check finds ' + chk.length + ' problem' + (chk.length > 1 ? 's' : '') + ':' : 'The bundle check finds no problem: every digest holds and the manifest agrees with its contents.';
  var softRows = [], sw = model ? model.software : null;
  if (sw && typeof sw === 'object') { var parts = sw.manifest || sw.running ? ['manifest', 'running'] : Object.keys(sw).filter(function (k) { return sw[k] && typeof sw[k] === 'object'; });
    if (parts.length >= 2) { var a = sw[parts[0]] || {}, b = sw[parts[1]] || {}, keys = {}; Object.keys(a).concat(Object.keys(b)).forEach(function (k) { keys[k] = 1; });
      Object.keys(keys).sort().forEach(function (k) { softRows.push({ k: k, a: self._plain(a[k]), b: self._plain(b[k]) }); }); }
    else Object.keys(sw).sort().forEach(function (k) { softRows.push({ k: k, a: self._plain(sw[k]), b: '\u2013' }); }); }
  var bpath = mb ? mb.path : 'MODEL.sbibundle';
  var authorCmds = ['# the bundle\'s check (every digest, the manifest against its contents)', 'python3 -m sbitool bundle-check ' + bpath, '', '# the card: a template from the bundle, then its check',
    'python3 -m sbitool card-template --bundle ' + bpath + ' --out CARD.md', 'python3 -m sbitool card-check CARD.md --bundle ' + bpath, '',
    '# verify the bundle against the project\'s evaluation', 'python3 -m sbitool verify --bundle ' + bpath + ' --config PROJECT.json --eval-config EVAL.json --ensemble ENSEMBLE', '',
    '# export a bundle from a project', 'python3 -m sbitool export --config PROJECT.json --eval-config EVAL.json --ensemble ENSEMBLE --out MODEL.sbibundle'].join('\n');
  // the inference step
  var spanText = !sp ? '' : this._whole() ? 'the whole recording, 0 to ' + this._f6(T) + ' s' : this._f6(sp[0]) + ' to ' + this._f6(sp[1]) + ' s';
  var winCount = !winE || winE.state === 'computing' ? (this.props.marks ? this.props.marks.word : 'Computing') : winE.state === 'error' ? this._line(winE.error) :
    win.n ? win.n + ' window' + (win.n > 1 ? 's' : '') + ' of ' + this._f6(ws) + ' s \u00b7 drag on the raster to change the span' : 'No whole window of ' + this._f6(ws) + ' s in this span: drag on the raster to change it.';
  var g = this._geo.spanraster, shade = { l: '0px', w: '0px' };
  if (g && sp && T) { var X0 = g.x0 + (sp[0] / T) * (g.x1 - g.x0), X1 = g.x0 + (sp[1] / T) * (g.x1 - g.x0); shade = { l: X0.toFixed(1) + 'px', w: Math.max(0, X1 - X0).toFixed(1) + 'px' }; }
  var S0 = this._sample(), drafts = { n_post: s.drafts.n_post !== '' ? s.drafts.n_post : (S0.n_post !== undefined ? S0.n_post : ''), seed: s.drafts.seed !== '' ? s.drafts.seed : (S0.seed !== undefined ? S0.seed : ''), batch: S0.batch_rows !== undefined ? S0.batch_rows : '' };
  // the result
  var post = { none: '', has: false, rows: [], lead: '', flagN: '', flagOf: '', share: '', coord: '' };
  if (R) { var rs = R.span;
    post.has = true; post.lead = 'Pooled over the ' + R.n + ' window' + (R.n > 1 ? 's' : '') + ' of ' + this._f6(rs[0]) + ' to ' + this._f6(rs[1]) + ' s: a description of where the windows put their mass, not one estimate for the culture.';
    post.rows = R.parameters.map(function (p, j) { return { name: p.name, unit: self._unit(p.unit), med: self._f3(p.pooled.q50), iv: self._f3(p.pooled.q05) + ' to ' + self._f3(p.pooled.q95), cvId: 'post' + j, ref: self.cv['post' + j] || (self.cv['post' + j] = self._canvasRef('post' + j)), aria: p.name + ': pooled median and 90% interval, with each window\u2019s median' }; });
    post.flagN = String(R.gate.n_flagged); post.flagOf = 'of ' + R.n + ' windows'; post.share = 'share flagged ' + this._f3(R.gate.share_flagged);
    post.coord = R.coordinate === 'physical' ? 'In each parameter\u2019s own unit: the networks\u2019 unit box mapped through the bundle\u2019s bounds.' : 'In the unit box [0, 1]: the bundle declares no bounds.';
    this._diag.headline = { n: R.n, n_flagged: R.gate.n_flagged, share: R.gate.share_flagged, params: R.parameters.map(function (p) { return { name: p.name, q05: p.pooled.q05, q50: p.pooled.q50, q95: p.pooled.q95 }; }), texts: post.rows.map(function (r) { return { med: r.med, iv: r.iv }; }) };
    this._lastR = R; }
  else post.none = s.running ? 'The inference is running.' : (s.staleNote || 'Choose a span, then run the inference. The result appears here.');
  this._diag.windows = win; this._diag.winList = { n: wl.n, subregion: wl.subregion, window_idx: wl.window_idx, t_start_s: wl.t_start_s, from: wl.from };
  // the windows step
  var perSub = win && win.per_subregion ? win.per_subregion.map(function (c, k) { return { n: k + 1, count: c }; }) : [];
  var winRows = []; for (var i = 0; i < wl.n; i++) (function (i) { winRows.push({ i: i, n: i + 1, sub: wl.subregion[i] + 1, idx: wl.window_idx[i] + 1, t: self._f6(wl.t_start_s[i]), p: wl.p ? self._f3(wl.p[i]) : '', flag: wl.flag ? (wl.flag[i] ? 'flagged' : 'no') : '', T: wps && wps.gate_T ? self._f3(self._at(wps.gate_T, i)) : '', on: i === wsel, pick: function () { self.setState({ winSel: i }); } }); })(i);
  var wselV = { title: wl.n ? 'Subregion ' + (wSub + 1) + ' \u00b7 window ' + (wl.window_idx[wsel] + 1) : 'No window', span: wl.n ? this._f6(wT) + ' to ' + this._f6(wT + ws) + ' s' : '', prevOff: wsel <= 0, nextOff: wsel >= wl.n - 1,
    caption: wl.n ? 'Spikes of the ' + members.length + ' electrodes of subregion ' + (wSub + 1) + ', and its trace x in spikes per bin per electrode.' : '' };
  var wpost = { none: '', err: '', has: false, rows: [], gate: '', flagText: '', members: [], drawsNote: '' };
  if (!R) wpost.none = 'Run the inference to see each window\u2019s posterior and its gate.';
  else if (wpE && wpE.state === 'error') wpost.err = this._line(wpE.error);
  else if (wp) { wpost.has = true;
    wpost.rows = R.parameters.map(function (p, j) { return { name: p.name + (p.unit && p.unit !== '1' ? ' [' + p.unit + ']' : ''), cvId: 'wpost' + j, ref: self.cv['wpost' + j], aria: p.name + ': the window\u2019s draws, median and 90% interval', med: self._f3(self._at(wp.q50, j)), iv: self._f3(self._at(wp.q05, j)) + ' to ' + self._f3(self._at(wp.q95, j)), contr: 'contraction ' + self._f3(self._at(wp.contraction, j)) }; });
    wpost.gate = 'Gate p = ' + this._f3(wp.gate_p) + (li >= 1 ? ' \u00b7 T = ' + this._f3(wp.gate_T) : ''); wpost.flagText = (wp.flag ? 'flagged' : 'not flagged') + ' (flagged below ' + this._f3(R.gate.alpha) + ')';
    wpost.drawsNote = wp.n_draws_total !== undefined && wp.draws && wp.draws.shape && wp.draws.shape[0] < wp.n_draws_total ? 'the first ' + wp.draws.shape[0] + ' of ' + wp.n_draws_total : 'all ' + (wp.n_draws_total !== undefined ? wp.n_draws_total : R.n_post);
    wpost.members = (wp.members || []).map(function (m) { return { n: m.member + 1, t: self._f3(m.gate_t), r: self._f3(m.gate_r), p: self._f3(m.gate_p), d: m.n_draws, q: self._f3(m.mean_logq_own) }; });
    this._diag.wpost = { row: wsel, q50: wp.q50, gate_p: wp.gate_p }; }
  var pairOpts = R ? R.parameters.map(function (p, j) { return { j: j, name: p.name, x: j === s.pairX, y: j === s.pairY }; }) : [];
  // the summary
  var sum = { data: [], model: [], none: '', has: !!R, flag: '' };
  if (rec) { sum.data.push({ k: 'Recording', v: rec.name }, { k: 'Duration', v: this._s(rec.duration_s) }, { k: 'Span', v: R ? this._f6(R.span[0]) + ' to ' + this._f6(R.span[1]) + ' s' : spanText },
    { k: 'Windows', v: R ? String(R.n) : win ? String(win.n) : '\u2013' }, { k: 'Electrodes excluded', v: excl.length ? excl.join(', ') : 'none' }, { k: 'Subregions', v: subs ? subs.length + ' of ' + ext.electrodes_per_subset + ' electrodes' : '\u2013' }); }
  if (B) { sum.model.push({ k: 'Model', v: hdr.title || B.name }, { k: 'Bins, smoothing', v: this._f6(ext.w_size_s) + ' s, ' + this._f6(ext.gaussian_window_s) + ' s' }, { k: 'Draws per window', v: R ? String(R.n_post) : String(drafts.n_post) });
    if (li >= 2) sum.model.push({ k: 'Seed', v: R ? String(R.seed) : String(drafts.seed) }, { k: 'Batch', v: R ? String(R.batch_rows) : String(drafts.batch) }, { k: 'sha256', v: B.sha256 }); }
  if (!R) sum.none = post.none; else sum.flag = 'Flagged windows: ' + R.gate.n_flagged + ' of ' + R.n + ' (share ' + this._f3(R.gate.share_flagged) + '). No verdict is drawn on the recording.';
  var cmd = { none: '', err: '', line: '', note: '', notExp: [], off: true, copyLabel: s.copied ? 'Copied' : 'Copy' };
  if (li >= 2) { var cE = this._reproE(), c = this._val(cE);
    if (!R) cmd.none = 'Run the inference: the command that repeats it appears here.';
    else if (cE && cE.state === 'error') cmd.err = this._line(cE.error);
    else if (c) { cmd.line = c.line; cmd.off = false; cmd.note = 'It writes posterior.npz and posterior.json to the folder after --out.'; cmd.notExp = (c.not_expressed || []).map(function (q) { return typeof q === 'string' ? q : self._plain(q); }); }
    else cmd.none = this.props.marks ? this.props.marks.word : 'Computing'; }
  // the bar's summary of a running inference, on every step (sec. 2.8: "The summary stays visible ... on every page")
  cmd.hasNot = cmd.notExp.length > 0; cmd.allIn = !!cmd.line && !cmd.hasNot;
  var prog = this._progVals(), mini = { on: s.running, text: prog.sentence, pct: prog.pct };
  var busy = this._busy();
  return {
    layer: this._layer(), setRoot: this.setRoot, onKey: this.onKey, setScroll: this.setScroll, setSpin: this.setSpin, cv: this.cv,
    isStd: li >= 1, isExp: li >= 2, isAuth: li >= 3,
    steps: steps.map(function (q, k) { return { id: q[0], label: q[1], cur: q[0] === step ? 'step' : 'false', link: k > 0, go: function () { self._go(q[0]); } }; }),
    back: this.back, next: this.next, backOff: si <= 0, nextOff: si >= steps.length - 1, mini: mini,
    descErr: s.formErr ? s.formErr : descE.state === 'error' ? this._line(descE.error) : '', show: show,
    rec: { name: rec ? rec.name : '', line: rec ? this._s(rec.duration_s) + ' \u00b7 ' + rec.n_electrodes + ' electrodes \u00b7 sampled at ' + this._f6(rec.fs_raw_hz) + ' Hz' + (li >= 1 && rec.position_unit ? ' \u00b7 positions in ' + (rec.position_unit === 'um' ? '\u00b5m' : rec.position_unit) : '') : '' },
    stats: Object.keys(stat).map(function (k) { return { key: k, label: stat[k][0], on: k === sk, pick: function () { self.setState({ stat: k }); } }; }), statInfo: this._info(stat[sk][1]),
    legend: { grad: grad, lo: statsE && statsE.state === 'computing' ? '' : this._f3(lo), hi: statsE && statsE.state === 'computing' ? '' : this._f3(hi) + (stK[3] && hi !== null ? ' ' + stK[3] : ''), name: stK[2] },
    selLine: selLine, zoomIn: this.zoomIn, zoomOut: this.zoomOut, zoomFit: this.zoomFit, viewText: this._f6(view[0]) + ' to ' + this._f6(view[1]) + ' s',
    oneTitle: s.sel === null ? 'The selected electrode' : 'Electrode ' + s.sel + ': its spikes in the view', probeClick: this.probeClick, rasterClick: this.rasterClick, regionsClick: this.regionsClick,
    subsErr: subsE.state === 'error' ? this._line(subsE.error) : '',
    subRows: (subs || []).map(function (q) { return { n: q.index + 1, center: q.center, members: q.members.length, rate: self._f3(q.mean_mfr) + ' Hz', crate: self._f3(q.center_mfr) + ' Hz' }; }),
    exclLine: (s.sel === null ? 'No electrode selected.' : 'Electrode ' + s.sel + ' selected.') + ' Excluded electrodes: ' + (excl.length ? excl.join(', ') : 'none') + '.', exclInfo: this._info('excluded_electrodes'),
    exclude: this.exclude, excludeOff: s.sel === null || s.exclBusy || s.running, excludeLabel: s.sel !== null && excl.indexOf(s.sel) >= 0 ? 'Include the selected electrode' : 'Exclude the selected electrode',
    exclReset: this.exclReset, resetOff: !excl.length || s.exclBusy || s.running, exclErr: s.exclErr || '', extRows: extRows,
    model: { title: hdr.title || (B ? B.name : ''), question: hdr.scientific_question || '', rows: mrows,
      infos: [{ label: 'Model file', info: this._info('model_file') }, { label: 'Networks', info: this._info('members') }, { label: 'Bin width', info: this._info('w_size_s') }, { label: 'Smoothing', info: this._info('gaussian_window_s') }, { label: 'Window length', info: this._info('window_bins') }] },
    calib: calib, cardRows: cardRows, cardLine: li >= 1 && !model ? (modelE && modelE.state === 'error' ? 'The card\u2019s header as the model file gives it (' + this._line(modelE.error) + ').' : '') : '',
    fileRows: fileRows, fileInfo: this._info('model_file'), checkLine: checkLine, checkRows: chk || [], softRows: softRows,
    trainTitle: training && training.members ? 'Training, ' + training.members.length + ' networks' : 'Training', searchTitle: training && training.search ? 'Search, ' + training.search.n_trials + ' trials' : 'Search', membInfo: this._info('members'),
    authorCmds: authorCmds, cardBody: model && model.card ? (model.card.body || '').trim() || '(no text after the header)' : (modelE && modelE.state === 'error' ? this._line(modelE.error) : 'Computing'),
    dragDown: this.dragDown, dragMove: this.dragMove, dragUp: this.dragUp, shade: shade, spanInfo: this._info('recording_span'), setTrack: this.setTrack,
    slider: { max: T || 0, t0: sp ? sp[0] : 0, t1: sp ? sp[1] : 0, l0: sp ? this._pct(sp[0]) : '19px', l1: sp ? this._pct(sp[1]) : '19px', selL: sp && T ? (100 * sp[0] / T).toFixed(3) + '%' : '0%', selW: sp && T ? (100 * (sp[1] - sp[0]) / T).toFixed(3) + '%' : '0%', t0Text: sp ? this._f6(sp[0]) + ' s' : '', t1Text: sp ? this._f6(sp[1]) + ' s' : '' },
    spanText: spanText, winCount: winCount, drafts: drafts, setNpost: this.setNpost, setSeed: this.setSeed, batchText: (S0.batch_rows !== undefined ? S0.batch_rows + ' rows' : '\u2013') + ' (the bundle\u2019s)',
    npostInfo: this._info('n_post_draws'), seedInfo: this._info('sample_seed'), batchInfo: this._info('sample_batch_rows'),
    run: this.run, runOff: s.running || !sp || !s.exclReady, runErr: s.runErr || '', prog: prog,
    exampleTitle: this._ex0 && this._ex0.sub !== null && this._ex0.sub !== undefined ? 'One window, as the model reads it: subregion ' + (this._ex0.sub + 1) + ', from ' + this._f6(this._ex0.t) + ' to ' + this._f6(this._ex0.t + (ws || 0)) + ' s' : 'One window, as the model reads it',
    exampleNote: this._ex0 && this._ex0.m ? 'Spikes of the ' + this._ex0.m + ' electrodes of the subregion, and its trace x in spikes per bin per electrode: what the networks read.' : '',
    post: post, goInference: this.goInference, goWindows: this.goWindows, coordInfo: this._info('display_coordinates'),
    perSub: perSub, winSubNote: ext.electrodes_per_subset ? ext.electrodes_per_subset + ' electrodes each \u00b7 bins of ' + this._f6(ext.w_size_s) + ' s. Set by the model.' : '',
    gridClick: this.gridClick, wsel: wselV, winPrev: this.winPrev, winNext: this.winNext, wpost: wpost, pairOpts: pairOpts, setPairX: this.setPairX, setPairY: this.setPairY,
    winRows: winRows, winHasGate: !!wl.p, winHasT: !!(wps && wps.gate_T),
    sum: sum, cmd: cmd, copyCmd: this.copyCmd,
    ex: this._ex(), exClose: this.exClose,
    status: { rec: rec ? rec.name + ' \u00b7 ' + this._s(rec.duration_s) : '', span: sp ? 'span ' + this._f6(sp[0]) + '\u2013' + this._f6(sp[1]) + ' s' : '', model: B ? 'model ' + (hdr.title || B.name) : '', busy: busy ? (this.props.marks ? this.props.marks.word : 'Computing') : '' }
  };
}
_at(a, j) { if (a === null || a === undefined) return null; if (typeof a === 'number') return a; return a[j] === undefined ? null : a[j]; }
_armName(a) { var S = this.state.shared, N = S && S.names ? S.names.arms || {} : {}; return N[a] || a; }
}
