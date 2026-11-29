class Component extends DCLogic {
// ------------------------------------------------------------------ the inlined sources
_P() { if (this._PC) return this._PC;
/*PREP_CORE*/
  this._PC = prepCore(); return this._PC; }
_core() { if (this._C) return this._C;
/*CORE*/
  this._C = inspectCore(this._P(), /*SLICES*/); return this._C; }
_dr() { if (this._D) return this._D;
/*LOGO_SPINNER*/
/*DRAW*/
  this._D = inspectDraw(logoSpinner); return this._D; }
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer); }
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
_pals() { return /*PALS*/; }
_tourRt() { if (this._TRT) return this._TRT;
/*TOUR_RT*/
  this._TRT = { list: tourList, find: tourFind, step: tourStep, view: tourView, next: tourNext, prev: tourPrev }; return this._TRT; }
_tours() { if (!this._TR) this._TR = /*TOURS*/; return this._TR; }
// ------------------------------------------------------------------ the host (timers and clock; replaced in the node check)
_host() { var X = this._hostExtra || {}, W = typeof window !== 'undefined' ? window : {};
  return { now: X.now || function () { return Date.now(); },
    setTimeout: X.setTimeout || function (f, ms) { return setTimeout(f, ms); }, clearTimeout: X.clearTimeout || function (id) { clearTimeout(id); },
    raf: X.raf || (W.requestAnimationFrame ? function (f) { return W.requestAnimationFrame(f); } : function (f) { return setTimeout(function () { f(Date.now()); }, 33); }),
    caf: X.caf || (W.cancelAnimationFrame ? function (id) { W.cancelAnimationFrame(id); } : function (id) { clearTimeout(id); }),
    reduced: X.reduced !== undefined ? X.reduced : !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) }; }
// ------------------------------------------------------------------ the state
_layer() { var s = this.state || {}, L = s.layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
// "A loaded model" (the thresholds are the model's, read-only) or "Preparing a model" (set here, expert and author)
_mode() { var s = this.state || {}, m = s.modelMode || this.props.model || 'loaded'; return m === 'preparing' ? 'preparing' : 'loaded'; }
_pal() { var s = this.state || {}, p = s.pal || this.props.palette || 'rose'; return this._pals()[p] ? p : 'rose'; }
_source() { var s = this.state || {}; return (s.source || this.props.source) === 'synth' ? 'synth' : 'illustrative'; }
_recs() { if (!this._RL) this._RL = this._core().folder(); return this._RL; }
_recIdx() { var s = this.state || {}, n = this._recs().length; return Math.max(0, Math.min(n - 1, s.rec | 0)); }
_item() { return this._recs()[this._recIdx()]; }
_key(it) { return String(it.seed) + ':' + it.kind; }
_Trec(it) { return it.n_samples / this._core().FS; }       // T_rec = n_samples / fs_raw_hz (interfaces.py Recording.duration_s)
// the span [t0, t1) of the statistics: sbitool/session.py _span (defaults 0 and duration_s; 0 <= t0 < t1 <= duration_s)
_span() { var s = this.state || {}, T = this._Trec(this._item()); return s.span ? s.span : [0, T]; }
_isWhole(sp) { return sp[0] === 0 && sp[1] === this._Trec(this._item()); }
// the model's values with a loaded model: sbitool/schema.py EXTRACTION_KEYS mfr_threshold_hz (the extractor's 0.1 Hz
// default here, illustrative); no upper threshold exists in any model (PROPOSED, mfr_max_hz)
_theta() { var s = this.state || {}; return this._mode() === 'preparing' && typeof s.theta === 'number' ? s.theta : this._core().THETA; }
_max() { var s = this.state || {}; return this._mode() === 'preparing' && typeof s.max === 'number' ? s.max : null; }
_editThr() { return this._mode() === 'preparing' && this._li() >= 2; }
_excl() { var s = this.state || {}; return ((s.excl || {})[this._key(this._item())] || []).slice(); }
_sel() { var s = this.state || {}; return (s.sel || []).slice(); }
_view() { var s = this.state || {}; return ['traces', 'spikes', 'both'].indexOf(s.view) >= 0 ? s.view : 'both'; }
_open(side) { var s = this.state || {}; return side === 'left' ? s.leftOpen !== false : s.rightOpen !== false; }
// ------------------------------------------------------------------ saved results (PROPOSED: sbitool_cache/ in the folder)
// Every computed result is kept with the moment it was saved; a recording seen before is read back with no wait.
// One spike-train recording of the illustrative folder carries a result saved by an earlier session (illustrative).
_cache() { if (this._CA) return this._CA; var C = this._core(), self = this, CA = { recs: {}, stats: {} };
  this._CA = CA;
  var it = this._recs()[4], R = C.read(it), k = this._key(it), T = this._Trec(it);
  CA.recs[k] = { R: R, at: '2026-11-27 16:05', earlier: true };
  CA.stats[k + '|0|' + T] = { S: C.statistics(R, 0, T), at: '2026-11-27 16:05' };
  void self; return CA; }
_R() { var e = this._cache().recs[this._key(this._item())]; return e ? e.R : null; }
_S() { var R = this._R(); if (!R) return null; var sp = this._span(), e = this._cache().stats[this._key(this._item()) + '|' + sp[0] + '|' + sp[1]]; return e ? e.S : null; }
_stamp() { var d = new Date(this._host().now()), p = function (x) { return (x < 10 ? '0' : '') + x; };
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); }
// ------------------------------------------------------------------ the computations that take time (D-207)
// One job per view ("rec": reading a recording -- the detection for raw voltage --, "stats": the statistics of a
// span, "traces": the voltage of the drawn rows). A newer request on a view replaces the older one, which never
// lands. The wait is simulated: a seeded delay that grows with the size of the request (inspect_core delay), and
// for raw voltage at least the time this page's own detection takes; the work is done in steps under the mark.
_jobs() { if (!this._J) this._J = {}; return this._J; }
_request(slot, op, size, seed, work, land, label) {
  var H = this._host(), id = (this._seq = (this._seq || 0) + 1);
  this._jobs()[slot] = { id: id, op: op, start: H.now(), min: this._core().delay(op, size, seed), work: work, land: land, label: label };
  this._arm(); return id; }
_cancel(slot) { delete this._jobs()[slot]; }
_busy(slot) { return !!this._jobs()[slot]; }
_arm() { var self = this, H = this._host(); if (this._tm || !Object.keys(this._jobs()).length) return;
  this._tm = H.setTimeout(function () { self._tm = null; self._tick(); }, 30); this._loop(); }
_tick() {
  var J = this._jobs(), H = this._host(), now = H.now(), landed = false, self = this;
  Object.keys(J).forEach(function (slot) { var j = J[slot]; if (!j) return;
    if (!j.work.finished()) j.work.step(j.op === 'rec' ? 2 : 1);
    if (j.work.finished() && now - j.start >= j.min && self._jobs()[slot] === j) { delete J[slot]; j.land(j.work.result()); landed = true; } });
  this.setState({ jv: (this.state && this.state.jv || 0) + 1 });
  this._arm(); void landed; }
// the page's work as steps: a reader (inspect_core reader), or one function done at the first step
_once(f) { var done = false, out = null; return { total: 1, done: function () { return done ? 1 : 0; }, finished: function () { return done; },
  step: function () { if (!done) { out = f(); done = true; } }, result: function () { return out; } }; }
_progress(slot) { var j = this._jobs()[slot]; if (!j) return null; var H = this._host(), el = H.now() - j.start, wd = j.work.done(), wt = j.work.total;
  var share = Math.min(wd / wt, j.min ? el / j.min : 1); return { label: j.label, done: wd, total: wt, pct: Math.round(100 * Math.min(1, share)) }; }
// opening a recording: read from the saved results when present (no wait), computed otherwise
_openRec(k, force) {
  var self = this, C = this._core(), it = this._recs()[k], key = this._key(it), CA = this._cache(), T = this._Trec(it);
  this._cancel('stats'); this._cancel('traces');
  if (!force && CA.recs[key]) { this._cancel('rec');
    this.setState({ rec: k, sel: [], focus: null, span: null, win: null, rect: null, prov: { kind: 'read', at: CA.recs[key].at }, provS: { kind: 'read', at: CA.recs[key].at } }); return; }
  var label = it.kind === 'raw' ? 'Detecting spikes' : 'Reading the spike trains';
  this._request('rec', 'open', it.n_el * T, it.seed, C.reader(it), function (R) { var at = self._stamp();
    CA.recs[key] = { R: R, at: at }; CA.stats[key + '|0|' + T] = { S: C.statistics(R, 0, T), at: at };
    if (self._key(self._item()) === key) self.setState({ prov: { kind: 'computed', at: at }, provS: { kind: 'computed', at: at }, span: null }); }, label);
  this.setState({ rec: k, sel: [], focus: null, span: null, win: null, rect: null, prov: { kind: 'wait' }, provS: { kind: 'wait' } });
}
_setSpan(t0, t1) {
  var T = this._Trec(this._item()); t0 = Math.max(0, Math.min(T - 0.1, Number(t0))); t1 = Math.max(t0 + 0.1, Math.min(T, Number(t1)));
  if (!isFinite(t0) || !isFinite(t1)) return false;
  if (T - t1 < 0.05) t1 = T;                 // the slider's end is the recording's end, T_rec exactly
  t0 = Math.round(t0 * 1000) / 1000; if (t1 !== T) t1 = Math.round(t1 * 1000) / 1000;
  this.setState({ span: [t0, t1], win: null }); this._needStats([t0, t1]); return true; }
_needStats(sp) {
  var self = this, C = this._core(), R = this._R(), key = this._key(this._item()), sk = key + '|' + sp[0] + '|' + sp[1], CA = this._cache();
  if (!R) return;                             // the reading lands first; its statistics are the whole recording's
  if (CA.stats[sk]) { this._cancel('stats'); this.setState({ provS: { kind: 'read', at: CA.stats[sk].at } }); return; }
  var size = R.ids.reduce(function (t, e) { return t + R.spikes[e].length; }, 0);
  this._request('stats', 'stats', size, R.seed + Math.round(sp[0] * 10) + 7 * Math.round(sp[1] * 10), this._once(function () { return C.statistics(R, sp[0], sp[1]); }),
    function (S) { var at = self._stamp(); CA.stats[sk] = { S: S, at: at }; if (self._key(self._item()) === key) self.setState({ provS: { kind: 'computed', at: at } }); }, 'Computing the statistics');
  this.setState({ provS: { kind: 'wait' } }); }
_recompute() { var sp = this._span(), key = this._key(this._item()), CA = this._cache();
  delete CA.recs[key]; Object.keys(CA.stats).forEach(function (k) { if (k.indexOf(key + '|') === 0) delete CA.stats[k]; });
  this._openRec(this._recIdx(), true); if (!this._isWhole(sp)) this.setState({ pendingSpan: sp }); }
// ------------------------------------------------------------------ the trace view
// the rows: the selected electrodes by id, at most MAX_ROWS drawn; the window: [v0, v1] inside the span
_rows() { return this._sel().sort(function (a, b) { return a - b; }).slice(0, this._core().MAX_ROWS); }
_win() { var s = this.state || {}, sp = this._span(), it = this._item();
  if (s.win) return [Math.max(sp[0], s.win[0]), Math.min(sp[1], s.win[1])];
  return it.kind === 'raw' && this._view() !== 'spikes' ? [sp[0], Math.min(sp[1], sp[0] + 2)] : [sp[0], sp[1]]; }
_setWin(v0, v1) { var sp = this._span(), L = Math.max(0.05, Math.min(sp[1] - sp[0], v1 - v0));
  v0 = Math.max(sp[0], Math.min(sp[1] - L, v0)); this.setState({ win: [v0, v0 + L] }); }
_zoom(f) { var w = this._win(), c = (w[0] + w[1]) / 2, L = (w[1] - w[0]) * f; this._setWin(c - L / 2, c + L / 2); }
_scroll(f) { var w = this._win(), L = w[1] - w[0]; this._setWin(w[0] + f * L, w[1] + f * L); }
_traceOk() { var it = this._item(), w = this._win(); return it.kind === 'raw' && this._view() !== 'spikes' && w[1] - w[0] <= this._core().RAW_MAX_VIEW_S + 1e-9; }
_trKey() { var w = this._win(); return this._key(this._item()) + '|' + this._rows().join(',') + '|' + w[0].toFixed(4) + '|' + w[1].toFixed(4); }
_needTraces() {
  var R = this._R(); if (!R || !this._traceOk() || !this._rows().length) { if (this._busy('traces')) this._cancel('traces'); return; }
  var key = this._trKey(); if (this._env && this._env.key === key) return; if (this._busy('traces') && this._jobs().traces.key === key) return;
  var self = this, C = this._core(), rows = this._rows(), w = this._win(), FS = C.FS, COLS = 600, i = 0, env = [];
  var work = { total: rows.length, done: function () { return i; }, finished: function () { return i >= rows.length; },
    step: function () { if (i >= rows.length) return; var e = rows[i], k0 = Math.floor(w[0] * FS), k1 = Math.min(R.n_samples, Math.ceil(w[1] * FS)), mins = new Float64Array(COLS), maxs = new Float64Array(COLS);
      for (var c = 0; c < COLS; c++) { mins[c] = Infinity; maxs[c] = -Infinity; }
      for (var k = k0; k < k1; k++) { var x = C.v(R, e, k), cc = Math.min(COLS - 1, Math.floor((k - k0) / (k1 - k0) * COLS)); if (x < mins[cc]) mins[cc] = x; if (x > maxs[cc]) maxs[cc] = x; }
      for (c = 0; c < COLS; c++) if (mins[c] === Infinity) { mins[c] = c ? mins[c - 1] : 0; maxs[c] = c ? maxs[c - 1] : 0; }
      env.push({ e: e, mins: mins, maxs: maxs }); i++; },
    result: function () { return { key: key, rows: env }; } };
  this._request('traces', 'traces', rows.length * (w[1] - w[0]), R.seed + rows.length, work, function (E) { self._env = E; }, 'Reading the voltage');
  this._jobs().traces.key = key; }
// what a change of state needs next (called after every update, as React's componentDidUpdate is)
_sync() { var s = this.state || {};
  if (!this._booted) { this._booted = true; this._openRec(this._recIdx(), false); return; }
  if (s.pendingSpan && this._R()) { var p = s.pendingSpan; this.setState({ pendingSpan: null }); this._setSpan(p[0], p[1]); return; }
  if (this._R() && !this._S() && !this._busy('stats')) this._needStats(this._span());
  this._needTraces(); }
componentDidMount() { var self = this;
  if (typeof document !== 'undefined' && document.addEventListener && !this._vis) { this._vis = function () { self._hidden = !!document.hidden; if (self._hidden && self._raf) { self._host().caf(self._raf); self._raf = null; } else self._loop(); };
    document.addEventListener('visibilitychange', this._vis); }
  this._sync(); }
componentDidUpdate() { this._sync(); this._measure(false); this._redraw(); this._loop(); }
componentWillUnmount() { this._teardown(); this._rootOff(); }
_teardown() { var H = this._host(); if (this._tm) { H.clearTimeout(this._tm); this._tm = null; } if (this._raf) { H.caf(this._raf); this._raf = null; }
  this._J = {}; ['probe', 'traces', 'hist'].forEach(function (k) { this._detach(k); }, this);
  if (this._vis && typeof document !== 'undefined') { document.removeEventListener('visibilitychange', this._vis); this._vis = null; } }
// ------------------------------------------------------------------ the canvases
_cv() { if (!this._CV) this._CV = {}; return this._CV; }
_cvRef(kind) { var self = this; if (!this._refs) this._refs = {};
  if (!this._refs[kind]) this._refs[kind] = function (el) { if (el) self._attach(kind, el); else self._detach(kind); };
  return this._refs[kind]; }
_attach(kind, el) {
  var self = this, CV = this._cv(); if (CV[kind] && CV[kind].el === el) return; this._detach(kind);
  var L = {};
  if (kind === 'probe') {
    var pos = function (ev) { var r = el.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
    L.pointerdown = function (ev) { var p = pos(ev); if (el.setPointerCapture && ev.pointerId !== undefined) try { el.setPointerCapture(ev.pointerId); } catch (e) {} self._pDown(p[0], p[1], !!(ev.shiftKey || ev.ctrlKey || ev.metaKey)); };
    L.pointermove = function (ev) { var p = pos(ev); self._pMove(p[0], p[1]); };
    L.pointerup = function (ev) { var p = pos(ev); self._pUp(p[0], p[1]); };
    L.keydown = function (ev) { if (self._pKey(ev.key, !!(ev.ctrlKey || ev.metaKey))) { if (ev.preventDefault) ev.preventDefault(); } };
  }
  if (kind === 'traces') {
    L.keydown = function (ev) { if (self._tKey(ev.key)) { if (ev.preventDefault) ev.preventDefault(); } };
    L.wheel = function (ev) { if (ev.preventDefault) ev.preventDefault(); if (ev.ctrlKey) self._zoom(ev.deltaY > 0 ? 1.25 : 0.8); else self._scroll((ev.deltaY || ev.deltaX) > 0 ? 0.2 : -0.2); };
  }
  Object.keys(L).forEach(function (t) { el.addEventListener(t, L[t], t === 'wheel' ? { passive: false } : false); });
  CV[kind] = { el: el, L: L }; this._redraw(); }
_detach(kind) { var CV = this._cv(), c = CV[kind]; if (!c) return; Object.keys(c.L).forEach(function (t) { c.el.removeEventListener(t, c.L[t]); }); delete CV[kind]; }
_size(el) { var r = el.getBoundingClientRect ? el.getBoundingClientRect() : { width: 600, height: 400 }, dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
  var w = Math.max(60, Math.round(r.width)), h = Math.max(60, Math.round(r.height));
  if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
  return { w: w, h: h, dpr: dpr }; }
_probeLayout() { var c = this._cv().probe, R = this._R() || this._core().planted(this._item()); var sz = c ? (c.el.getBoundingClientRect ? c.el.getBoundingClientRect() : { width: 600, height: 400 }) : { width: 600, height: 400 };
  return this._core().layout(R, Math.max(60, Math.round(sz.width)), Math.max(60, Math.round(sz.height))); }
// the probe's pointer: a click selects one, shift / ctrl / cmd-click adds or removes one, a drag draws a rectangle
_pDown(x, y, multi) { var R = this._R(); if (!R) return; var L = this._probeLayout(); this._drag = { a: [x, y], b: [x, y], multi: multi, e: this._core().hit(R, L, x, y), moved: false }; }
_pMove(x, y) { var d = this._drag; if (!d) return; d.b = [x, y]; if (Math.abs(x - d.a[0]) + Math.abs(y - d.a[1]) > 4) d.moved = true;
  if (d.moved) this.setState({ rect: [Math.min(d.a[0], x), Math.min(d.a[1], y), Math.max(d.a[0], x), Math.max(d.a[1], y)] }); }
_pUp(x, y) { var d = this._drag, R = this._R(), C = this._core(); this._drag = null; if (!d || !R) return; this._pMove(x, y);
  if (d.moved) this.setState({ sel: C.sel.rect(this._sel(), C.inRect(R, this._probeLayout(), d.a, [x, y]), d.multi), rect: null });
  else this.setState({ sel: C.sel.click(this._sel(), d.e, d.multi), focus: d.e === null ? (this.state || {}).focus : d.e, rect: null }); }
// keys on the probe: arrows move the focus, space toggles it, Escape selects none, ctrl / cmd + A selects all
_pKey(key, mod) { var R = this._R(), C = this._core(); if (!R) return false; var s = this.state || {}, f = s.focus === null || s.focus === undefined ? R.ids[0] : s.focus;
  if (/^Arrow/.test(key)) { this.setState({ focus: s.focus === null || s.focus === undefined ? f : C.sel.move(R, f, key), keyed: true }); return true; }
  if (key === ' ' || key === 'Spacebar') { this.setState({ focus: f, sel: C.sel.click(this._sel(), f, true), keyed: true }); return true; }
  if (key === 'Escape') { this.setState({ sel: [] }); return true; }
  if ((key === 'a' || key === 'A') && mod) { this.setState({ sel: C.sel.all(R) }); return true; }
  return false; }
_tKey(key) { if (key === 'ArrowLeft') { this._scroll(-0.25); return true; } if (key === 'ArrowRight') { this._scroll(0.25); return true; }
  if (key === '+' || key === '=') { this._zoom(0.5); return true; } if (key === '-' || key === '_') { this._zoom(2); return true; } return false; }
// ------------------------------------------------------------------ the drawing (and the one loop: the waiting mark)
_loop() { var self = this, H = this._host(), s = this.state || {};
  if (this._raf || s.paused || this._hidden || !Object.keys(this._jobs()).length) return;
  this._raf = H.raf(function () { self._raf = null; self._redraw(); self._loop(); }); }
_wait(slot) { var p = this._progress(slot); if (!p) return null; var s = this.state || {}, H = this._host(), j = this._jobs()[slot], calm = !!s.paused || H.reduced;
  return { label: p.label, progress: p.total > 1 ? p.done + ' of ' + p.total + (slot === 'rec' ? ' electrodes' : ' rows') : p.pct + ' %', note: 'simulated wait (illustrative)',
    t: calm ? 0 : (H.now() - j.start) / 1000, calm: calm }; }
_probeModel() { var R = this._R(), S = this._S(), C = this._core(), it = this._item(), Rg = R || C.planted(it), st = this._stat(), val = {}, lo = Infinity, hi = -Infinity;
  Rg.ids.forEach(function (e) { var x = S ? S[e][st] : null; if (x === undefined) x = null; val[e] = x; if (x !== null) { if (x < lo) lo = x; if (x > hi) hi = x; } });
  var G = R ? C.regions(R, this._theta(), this._max(), this._excl()) : null, set = function (a) { var o = {}; (a || []).forEach(function (e) { o[e] = true; }); return o; };
  var s = this.state || {};
  return { ids: Rg.ids, coords: Rg.coords, val: val, lo: lo === Infinity ? 0 : lo, hi: hi === -Infinity ? 1 : hi, below: set(G && G.below), above: set(G && G.above), hand: set(this._excl()),
    sel: set(this._sel()), focus: s.focus, rect: s.rect || null, pitchLabel: C.PITCH + ' µm', wait: this._wait('rec') || (R ? this._wait('stats') : null), Rg: Rg }; }
_redraw() {
  var CV = this._cv(), D = this._dr(), pal = this._pals()[this._pal()], C = this._core();
  if (CV.probe) { var el = CV.probe.el, z = this._size(el), ctx = el.getContext('2d'), M = this._probeModel(); M.L = C.layout(M.Rg, z.w, z.h);
    ctx.setTransform(z.dpr, 0, 0, z.dpr, 0, 0); D.probe(ctx, z.w, z.h, pal, M); }
  if (CV.traces) { var el2 = CV.traces.el, z2 = this._size(el2), c2 = el2.getContext('2d'), R = this._R(), w = this._win(), rows = this._rows(), env = this._env && this._env.key === this._trKey() ? this._env.rows : null, vw = this._view();
    var TM = { rows: rows.map(function (e, i) { return { e: e, env: env ? env[i] : null, t: R ? R.times[e].filter(function (t) { return t >= w[0] && t < w[1]; }) : [] }; }),
      v0: w[0], v1: w[1], showTrace: this._traceOk(), showSpikes: vw !== 'traces' || this._item().kind !== 'raw', note: R ? 'Select electrodes on the probe' : '',
      wait: this._wait('rec') || (this._traceOk() && rows.length ? this._wait('traces') : null) };
    c2.setTransform(z2.dpr, 0, 0, z2.dpr, 0, 0); D.traces(c2, z2.w, z2.h, pal, TM); }
  if (CV.hist) { var el3 = CV.hist.el, z3 = this._size(el3), c3 = el3.getContext('2d'), R3 = this._R(), P = this._P();
    var mf = R3 ? P.rates(R3) : {}, arr = Object.keys(mf).map(function (k) { return mf[k]; }), xm = Math.max(1, this._theta() * 1.3, (this._max() || 0) * 1.1, Math.max.apply(null, arr.concat([0])) * 1.05);
    c3.setTransform(z3.dpr, 0, 0, z3.dpr, 0, 0); D.hist(c3, z3.w, z3.h, pal, { mfr: arr, theta: this._theta(), max: this._max(), bins: 30, xmax: xm, unitLabel: 'Hz', wait: this._wait('rec') }); }
}
_stat() { var s = this.state || {}, K = ['count', 'rate', 'cv', 'noise', 'amp', 'burst']; return this._li() === 0 ? 'rate' : (K.indexOf(s.stat) >= 0 ? s.stat : 'rate'); }
// ------------------------------------------------------------------ texts
_segs(text) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text);
  while ((m = re.exec(text)) !== null) { if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false }); return out; }
_fmt(st, x) { if (x === null || x === undefined) return '—';
  if (st === 'count') return String(x); if (st === 'rate') return (x >= 10 ? x.toFixed(1) : x >= 1 ? x.toFixed(2) : x.toFixed(3));
  if (st === 'cv') return x.toFixed(2); return x.toFixed(1); }
_statDefs() { return [['count', 'stat_spike_count', 'Count'], ['rate', 'stat_firing_rate', 'Rate'], ['cv', 'stat_cv_isi', 'CV'], ['noise', 'stat_noise_level', 'Noise'], ['amp', 'stat_peak_amplitude', 'Amplitude'], ['burst', 'stat_burst', 'Burst']]; }
// every parameter the frame shows, by its id of shared/explain_ids.json (the check opens each in every layer)
_shownIds() { return ['data_folder_recordings', 'selected_recording', 'source_kind', 'recording_span', 'cache_folder', 'grid_width', 'pitch_um',
  'stat_spike_count', 'stat_firing_rate', 'stat_cv_isi', 'stat_burst', 'stat_noise_level', 'stat_peak_amplitude',
  'mfr_threshold_hz', 'mfr_max_hz', 'excluded_electrodes', 'n_subsets', 'electrodes_per_subset']; }
// the refusal in words, from its numbers (inspect_core refusal; the code: windows.subregions -> WindowsError)
_refusalText(G) { var f = G.refusal; if (!f) return '';
  if (f.kind === 'complete') return 'Refused: region ' + (f.index + 1) + ' of ' + G.C + ' cannot be completed around electrode ' + f.centre + ' (' + f.have + ' free valid neighbours, ' + f.needNb + ' needed); ' + f.V + ' valid electrodes, ' + f.CE + ' needed in all.';
  if (f.kind === 'formed') return 'Refused: only ' + f.formed + ' of ' + f.C + ' regions can be formed from ' + f.V + ' valid electrodes; ' + f.CE + ' needed.';
  return 'Refused: ' + f.text; }
// ------------------------------------------------------------------ the tutorials (shared/tour_rt.js)
_tourDo() { var self = this, C = this._core(), set = function (o) { return function () { self.setState(o); }; };
  var big = function () { var R = self._R(); if (!R) return []; var m = self._P().rates(R); return R.ids.slice().sort(function (a, b) { return m[b] - m[a] || a - b; }); };
  return {
    setupGuided: function () { self.setState({ source: 'synth', layer: 'guided', modelMode: 'loaded', explOn: false, leftOpen: true, rightOpen: true, tourMenu: false, paused: false, view: 'both', xsel: null }); },
    setupStandard: function () { self.setState({ source: 'synth', layer: 'standard', modelMode: 'loaded', explOn: false, leftOpen: true, rightOpen: true, tourMenu: false, paused: false, stat: 'rate', xsel: null }); },
    setupExpert: function () { self.setState({ source: 'synth', layer: 'expert', modelMode: 'loaded', explOn: false, leftOpen: true, rightOpen: true, tourMenu: false, paused: false, theta: null, max: null, xsel: null }); },
    pickRec1: function () { self._openRec(0, false); }, pickRec2: function () { self._openRec(1, false); }, pickRec3: function () { self._openRec(2, false); }, pickRec4: function () { self._openRec(3, false); },
    waitRead: function () { self._finishNow(); },
    selOne: function () { var R = self._R(); if (R) self.setState({ sel: [R.ids[13]], focus: R.ids[13] }); },
    selRect: function () { var R = self._R(); if (!R) return; var L = self._probeLayout(); self._pDown(L.x0 + 2 * L.cell + 2, L.y0 + 2 * L.cell + 2, false); self._pMove(L.x0 + 5 * L.cell - 2, L.y0 + 4 * L.cell - 2); self._pUp(L.x0 + 5 * L.cell - 2, L.y0 + 4 * L.cell - 2); },
    selAdd: function () { var R = self._R(); if (R) self.setState({ sel: C.sel.click(self._sel(), R.ids[100], true) }); },
    selAll: function () { var R = self._R(); if (R) self.setState({ sel: C.sel.all(R), lastOp: 'all' }); }, selNone: set({ sel: [], lastOp: 'none' }),
    selInvert: function () { var R = self._R(); if (R) self.setState({ sel: C.sel.invert(R, self._sel()), lastOp: 'invert' }); },
    keyMove: function () { self._pKey('ArrowRight', false); self._pKey('ArrowRight', false); self._pKey(' ', false); },
    viewSpikes: set({ view: 'spikes' }), viewBoth: set({ view: 'both' }), viewTraces: set({ view: 'traces' }),
    zoomIn: function () { self._zoom(0.5); }, scrollOn: function () { self._scroll(0.5); self.setState({ lastOp: 'scroll' }); },
    statCv: set({ stat: 'cv' }), statNoise: set({ stat: 'noise' }), statAmp: set({ stat: 'amp' }), statBurst: set({ stat: 'burst' }), statCount: set({ stat: 'count' }),
    spanShort: function () { self._setSpan(5, 15); }, spanWhole: function () { var T = self._Trec(self._item()); self._setSpan(0, T); },
    exclTop: function () { var b = big().slice(0, 4); self.setState({ sel: b }); self._exclude(b); },
    inclOne: function () { var x = self._excl(); if (x.length) self._include([x[0]]); },
    exclMany: function () { var b = big().slice(0, 40); self._exclude(b); },
    inclAll: function () { self._include(self._excl()); },
    preparing: set({ modelMode: 'preparing' }), loaded: set({ modelMode: 'loaded' }),
    thetaUp: function () { self._setTheta(0.5); }, maxOn: function () { self._setMax(4); },
    layerAuthor: set({ layer: 'author' }), layerStandard: set({ layer: 'standard' }), layerGuided: set({ layer: 'guided' }), layerExpert: set({ layer: 'expert' }),
    explOn: set({ explOn: true, xsel: 'stat_firing_rate' }), explOff: set({ explOn: false }),
    pauseOn: set({ paused: true }), pauseOff: set({ paused: false }),
    hideLeft: set({ leftOpen: false }), showLeft: set({ leftOpen: true }), hideRight: set({ rightOpen: false }), showRight: set({ rightOpen: true }),
    recompute: function () { self._recompute(); }, palOlive: set({ pal: 'olive' }), palRose: set({ pal: 'rose' })
  }; }
_finishNow() { var J = this._jobs(); Object.keys(J).forEach(function (k) { var j = J[k]; while (!j.work.finished()) j.work.step(8); j.min = 0; }); this._tick(); }
_tourOk() { var self = this, S = function () { return self.state || {}; }, L = function (l) { return function () { return self._layer() === l; }; };
  var at = function (k) { return function () { return self._recIdx() === k && !!self._R() && !!self._S(); }; };
  return {
    guidedReady: function () { return self._source() === 'synth' && self._layer() === 'guided' && self._mode() === 'loaded' && !S().explOn && S().leftOpen !== false && S().rightOpen !== false; },
    standardReady: function () { return self._source() === 'synth' && self._layer() === 'standard' && self._mode() === 'loaded' && S().leftOpen !== false && S().rightOpen !== false; },
    expertReady: function () { return self._source() === 'synth' && self._layer() === 'expert' && self._mode() === 'loaded' && S().leftOpen !== false && S().rightOpen !== false; },
    rec1Ready: at(0), rec2Ready: at(1), rec3Ready: at(2), rec4Ready: at(3), recWaiting: function () { return self._busy('rec'); },
    readDone: function () { return !!self._R() && !!self._S() && !self._busy('rec') && !self._busy('stats'); },
    oneSel: function () { return self._sel().length === 1; }, rectSel: function () { return self._sel().length >= 6 && (S().rect === null || S().rect === undefined); },
    multiSel: function () { return self._sel().length >= 7; }, allSel: function () { var R = self._R(); return !!R && self._sel().length === R.ids.length; },
    noneSel: function () { return self._sel().length === 0 && S().sel !== undefined; }, invSel: function () { var R = self._R(); return !!R && self._sel().length > 0 && self._sel().length < R.ids.length && S().lastOp === 'invert'; },
    keyMoved: function () { return S().focus !== null && S().focus !== undefined && self._sel().indexOf(S().focus) >= 0 && S().keyed === true; },
    isSpikes: function () { return self._view() === 'spikes'; }, isBoth: function () { return self._view() === 'both'; }, isTraces: function () { return self._view() === 'traces'; },
    zoomed: function () { var w = self._win(); return !!S().win && w[1] - w[0] <= 1.0001; }, scrolled: function () { return !!S().win && S().lastOp === 'scroll'; },
    tracesShown: function () { return !!self._env && self._env.key === self._trKey() && self._traceOk() && !self._busy('traces'); },
    isCv: function () { return self._stat() === 'cv'; }, isNoise: function () { return self._stat() === 'noise'; }, isAmp: function () { return self._stat() === 'amp'; }, isBurst: function () { return self._stat() === 'burst'; }, isCount: function () { return self._stat() === 'count'; },
    spanShort: function () { var sp = self._span(); return sp[0] === 5 && sp[1] === 15 && !!self._S(); }, spanWhole: function () { return self._isWhole(self._span()) && !!self._S(); },
    exclFour: function () { return self._excl().length === 4; }, exclThree: function () { return self._excl().length === 3; },
    refused: function () { var R = self._R(); return !!R && !!self._core().regions(R, self._theta(), self._max(), self._excl()).err; },
    exclNone: function () { return self._excl().length === 0 && !!S().excl; },
    isPreparing: function () { return self._mode() === 'preparing'; }, isLoaded: function () { return self._mode() === 'loaded' && S().modelMode === 'loaded'; },
    thetaUp: function () { return self._editThr() && self._theta() === 0.5; }, maxOn: function () { return self._editThr() && self._max() === 4; },
    isAuthor: L('author'), isStandard: L('standard'), isGuided: L('guided'), isExpert: L('expert'),
    explOn: function () { return !!S().explOn; }, explOff: function () { return !S().explOn && S().explOn !== undefined; },
    paused: function () { return !!S().paused; }, notPaused: function () { return S().paused === false; },
    leftHidden: function () { return S().leftOpen === false; }, leftShown: function () { return S().leftOpen === true; },
    rightHidden: function () { return S().rightOpen === false; }, rightShown: function () { return S().rightOpen === true; },
    readSaved: function () { return (S().prov || {}).kind === 'read'; }, recomputed: function () { return (S().prov || {}).kind === 'computed' && !self._busy('rec'); },
    palOlive: function () { return self._pal() === 'olive'; }, palRose: function () { return self._pal() === 'rose'; }
  }; }
_tourOkNow() { var st = (this.state || {}).tour, R = this._tourRt(), step = st && R.step(this._tours(), st);
  if (!step || !step.expect) return true; var f = this._tourOk()[step.expect]; return f ? !!f() : false; }
_rootOff() { if (this._rootL && typeof window !== 'undefined') { window.removeEventListener('resize', this._rootL); window.removeEventListener('scroll', this._rootL, true); } this._rootL = null; this._root = null; }
_rootRef(el) { var self = this; if (!el) { this._rootOff(); return; } this._root = el;
  if (!this._rootL && typeof window !== 'undefined' && window.addEventListener) { this._rootL = function () { self._measure(true); self._redraw(); };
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
  void force;
  if (!o || o.key !== key || Math.abs(o.x - ring.x) > 0.5 || Math.abs(o.y - ring.y) > 0.5 || Math.abs(o.w - ring.w) > 0.5 || Math.abs(o.h - ring.h) > 0.5 || o.vw !== vw || o.vh !== vh) this.setState({ ring: ring }); }
_coachSlot(ring) {                       // a fixed place for the coach card that does not cover the target
  var vw = ring ? ring.vw : 1440, vh = ring ? ring.vh : 900, slots;
  if (vw >= 1100) slots = [{ x: Math.round((vw - 520) / 2), y: vh - 290, w: 520, h: 270 }, { x: 14, y: 70, w: 330, h: 300 }, { x: vw - 374, y: 70, w: 360, h: 300 }, { x: Math.round((vw - 520) / 2), y: 70, w: 520, h: 270 }];
  else slots = [{ x: 12, y: vh - 272, w: vw - 24, h: 260 }, { x: 12, y: 12, w: vw - 24, h: 260 }];
  var hit = function (a) { return ring && a.x < ring.x + ring.w && ring.x < a.x + a.w && a.y < ring.y + ring.h && ring.y < a.y + a.h; };
  for (var i = 0; i < slots.length; i++) if (!hit(slots[i])) return slots[i];
  return slots[slots.length - 1]; }
// ------------------------------------------------------------------ actions
_exclude(ids) { var key = this._key(this._item()), s = this.state || {}, ex = Object.assign({}, s.excl || {}), cur = (ex[key] || []).slice();
  ids.forEach(function (e) { if (cur.indexOf(e) < 0) cur.push(e); }); ex[key] = cur.sort(function (a, b) { return a - b; }); this.setState({ excl: ex }); }
_include(ids) { var key = this._key(this._item()), s = this.state || {}, ex = Object.assign({}, s.excl || {});
  ex[key] = (ex[key] || []).filter(function (e) { return ids.indexOf(e) < 0; }); this.setState({ excl: ex }); }
_setTheta(v) { if (!this._editThr()) return false; v = Number(v); if (!isFinite(v)) return false; v = Math.round(Math.max(0, Math.min(2, v)) * 100) / 100; this.setState({ theta: v }); return true; }
_setMax(v) { if (!this._editThr()) return false; if (v === null) { this.setState({ max: null }); return true; } v = Number(v); if (!isFinite(v)) return false;
  v = Math.round(Math.max(0.5, Math.min(20, v)) * 10) / 10; this.setState({ max: v }); return true; }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this.state || {}, C = this._core(), li = this._li(), layer = this._layer(), mode = this._mode(), pal = this._pal(), segs = this._segs.bind(this);
  var it = this._item(), R = this._R(), S = this._S(), sp = this._span(), T = this._Trec(it), explOn = !!s.explOn, xsel = explOn ? (s.xsel || null) : null, N = this._names();
  var prop = li >= 2, st = this._stat(), sel = this._sel(), excl = this._excl(), theta = this._theta(), max = this._max(), editThr = this._editThr();
  var chipC = function (on) { return { bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)' }; };
  var chip = function (label, on, pick, dis) { var c = chipC(on); return { label: label, on: on, pick: dis ? function () {} : pick, bg: c.bg, fg: c.fg, bd: c.bd, dis: !!dis, op: dis ? '0.45' : '1' }; };
  var ib = function (id) { var E = self._explain(id, layer); return { show: explOn, aria: 'Explain ' + E.name, on: xsel === id, go: function () { self.setState({ explOn: true, xsel: id }); } }; };
  // the top bar
  var layerChips = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) { return chip(q[1], layer === q[0], function () { self.setState({ layer: q[0] }); }); });
  var modeChips = [['loaded', 'A loaded model'], ['preparing', 'Preparing a model']].map(function (q) { return chip(q[1], mode === q[0], function () { self.setState({ modelMode: q[0] }); }); });
  var PL = this._pals(), palettes = ['forest', 'teal', 'rose', 'olive'].map(function (k) { return { name: PL[k].label, ground: PL[k].ground, accent: PL[k].accent, ring: pal === k ? 'var(--ink)' : 'transparent', on: pal === k, pick: function () { self.setState({ pal: k }); } }; });
  // the left panel: source, folder, recordings, span, saved results, the probe's facts
  var srcK = this._source(), synthName = (N.presets && N.presets.synth) || 'Synthetic tutorial data';
  var sourceChips = [['illustrative', 'Illustrative recordings'], ['synth', synthName]].map(function (q) { return chip(q[1], srcK === q[0], function () { self.setState({ source: q[0] }); }); });
  var CA = this._cache(), J = this._jobs();
  var recItems = this._recs().map(function (r) { var on = r.k === it.k, saved = !!CA.recs[self._key(r)];
    return { name: r.name, kind: r.kind === 'raw' ? 'raw voltage' : 'spike trains', meta: self._Trec(r).toFixed(1) + ' s · ' + r.n_el + ' electrodes', on: on, bg: on ? 'var(--sel)' : 'transparent',
      badge: saved ? 'saved' : (on && J.rec ? 'reading' : ''), hasBadge: saved || !!(on && J.rec), pick: function () { self._openRec(r.k, false); } }; });
  var prov = s.prov || { kind: 'wait' }, provS = s.provS || { kind: 'wait' };
  var provText = function (p) { return p.kind === 'read' ? 'read from the saved results · ' + p.at : p.kind === 'computed' ? 'computed now · saved ' + p.at : 'computing'; };
  var spanStep = 0.1;
  // statistics and the probe
  var statChips = this._statDefs().filter(function (d) { return li >= 1 || d[0] === 'rate'; }).map(function (d) { var E = self._explain(d[1], layer);
    var c = chip(d[2], st === d[0], function () { self.setState({ stat: d[0], xsel: explOn ? d[1] : s.xsel }); });
    c.tag = d[0] === 'burst' ? 'not defined yet' : (prop && (d[0] === 'noise' || d[0] === 'amp') ? 'proposed' : ''); c.hasTag = !!c.tag; c.key = d[0]; c.name = E.name; c.info = ib(d[1]); return c; });
  var SD = this._statDefs().find(function (d) { return d[0] === st; }), SE = this._explain(SD[1], layer), PM = this._probeModel();
  var unit = st === 'count' ? 'spikes' : st === 'rate' ? 'Hz' : st === 'cv' ? 'no unit' : st === 'burst' ? '' : 'recording units';
  var nVal = PM.ids.filter(function (e) { return PM.val[e] !== null; }).length;
  var noValue = st === 'burst' ? 'not defined yet' : (it.kind !== 'raw' && (st === 'noise' || st === 'amp')) ? 'spike trains: no voltage' : (st === 'cv' ? 'fewer than 4 spikes' : st === 'amp' ? 'no peak in the span' : 'no value');
  var G = R ? C.regions(R, theta, max, excl) : null;
  var legend = [
    { key: 'below', label: 'below the lower threshold', n: G ? G.below.length : 0, svg: 'M2 9a7 7 0 1 0 14 0a7 7 0 1 0-14 0', dash: '2 2', col: 'var(--ink)', show: true },
    { key: 'above', label: 'above the upper threshold' + (prop ? ' · proposed' : ''), n: G ? G.above.length : 0, svg: 'M9 1.5L16.5 16H1.5z', dash: '', col: 'var(--flag)', show: max !== null || li >= 2 },
    { key: 'hand', label: 'excluded by hand', n: excl.length, svg: 'M3 3L15 15M15 3L3 15', dash: '', col: 'var(--flag)', show: true },
    { key: 'none', label: noValue, n: PM.ids.length - nVal, svg: 'M4 9a5 5 0 1 0 10 0a5 5 0 1 0-10 0', dash: '', col: 'var(--muted)', show: PM.ids.length - nVal > 0 },
    { key: 'sel', label: 'selected', n: sel.length, svg: 'M2 2H16V16H2z', dash: '', col: 'var(--ink)', show: true }
  ].filter(function (x) { return x.show; }).map(function (x) { x.count = String(x.n); return x; });
  var D = this._dr(), PLc = PL[pal], scaleBg = 'linear-gradient(90deg, ' + D.colour(PLc, 0) + ', ' + D.colour(PLc, 0.5) + ', ' + D.colour(PLc, 1) + ')';
  var waitRec = this._progress('rec'), waitStats = this._progress('stats'), waitTr = this._progress('traces');
  // the trace view
  var w = this._win(), vw = this._view(), raw = it.kind === 'raw', rows = this._rows();
  var viewChips = [['traces', 'Traces'], ['spikes', 'Spikes'], ['both', 'Both']].map(function (q) { return chip(q[1], vw === q[0] && (raw || q[0] === 'spikes'), function () { self.setState({ view: q[0] }); }, !raw && q[0] !== 'spikes'); });
  var rowNote = sel.length > C.MAX_ROWS ? C.MAX_ROWS + ' of ' + sel.length + ' drawn · lowest ids' : (sel.length ? sel.length + ' drawn' : 'none selected');
  var trNote = !raw ? 'spike trains: no voltage' : (vw !== 'spikes' && w[1] - w[0] > C.RAW_MAX_VIEW_S + 1e-9 ? 'voltage drawn at ' + C.RAW_MAX_VIEW_S + ' s or less' : '');
  // the right panel: the table of the selected electrodes
  var cols = li === 0 ? ['rate'] : ['count', 'rate', 'cv', 'noise', 'amp'];
  var colHead = cols.map(function (c) { var d = self._statDefs().find(function (q) { return q[0] === c; }); return { label: d[2], info: ib(d[1]) }; });
  var tSel = sel.slice().sort(function (a, b) { return a - b; }), tRows = tSel.slice(0, 64).map(function (e) { var x = S ? S[e] : null;
    return { id: String(e), cells: cols.map(function (c) { return { v: x ? self._fmt(c, x[c]) : '…' }; }), bg: excl.indexOf(e) >= 0 ? 'var(--sel)' : 'transparent' }; });
  // thresholds, exclusion, regions
  var nEl = PM.ids.length, kept = G ? G.kept.length : null;
  var regLine = !G ? 'waiting for the recording' : G.err ? 'refused' : G.C + ' regions of ' + G.E + ' can be formed';
  var exclItems = excl.map(function (e) { return { label: String(e), pick: function () { self._include([e]); } }; });
  var thetaInfo = ib('mfr_threshold_hz'), maxInfo = ib('mfr_max_hz');
  var maxChips = [['off', 'Off'], ['on', 'On']].map(function (q) { return chip(q[1], (max !== null) === (q[0] === 'on'), function () { self._setMax(q[0] === 'on' ? (typeof s.lastMax === 'number' ? s.lastMax : 4) : null); }, !editThr); });
  // the explanation (explanations on)
  var X = xsel ? this._explain(xsel, layer) : null;
  // the tutorials
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow());
  var tourItems = TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps, start: function () { self.setState({ tour: { id: t.id, i: 0 }, tourMenu: false, ring: null }); } }; });
  var ring = tv.on && s.ring && s.ring.key === (tst.id + ':' + tst.i) ? s.ring : null, slot = this._coachSlot(ring), stepNow = tv.on ? TR.step(TT, tst) : null;
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  var lw = this._open('left'), rw = this._open('right');
  return {
    setRoot: this._rootCb, pal: pal, setProbe: this._cvRef('probe'), setTraces: this._cvRef('traces'), setHist: this._cvRef('hist'),
    gridCols: (lw ? '300px' : '40px') + ' minmax(0, 1fr) ' + (rw ? '370px' : '40px'),
    layerName: ['Guided', 'Standard', 'Expert', 'Author'][li], layerChips: layerChips, modeChips: modeChips, palettes: palettes,
    explOn: explOn, explLabel: explOn ? 'Explanations on' : 'Explanations off', toggleExpl: function () { self.setState({ explOn: !explOn }); },
    explKnob: explOn ? '18px' : '2px', explTrack: explOn ? 'var(--accent)' : 'var(--line)',
    paused: !!s.paused, pauseLabel: s.paused ? 'Resume motion' : 'Pause motion', togglePause: function () { self.setState({ paused: !s.paused }); },
    tourMenuOn: !!s.tourMenu && !tv.on, toggleMenu: function () { self.setState({ tourMenu: !s.tourMenu }); }, tourItems: tourItems, tourDataS: segs(TT.data || ''),
    tourOn: tv.on, tTitle: tv.title, tCount: tv.on ? 'Step ' + tv.count : '', tStepTitle: tv.stepTitle, tTextS: segs(tv.text),
    tHasAction: tv.hasAction, tWaiting: tv.waiting, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast, tCanBack: tv.on && !tv.isFirst,
    tDo: function () { var a = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a) a(); },
    tNext: function () { self.setState({ tour: TR.next(TT, tst), ring: null }); }, tBack: function () { self.setState({ tour: TR.prev(TT, tst), ring: null }); },
    tEnd: function () { self.setState({ tour: null, ring: null }); },
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0, coachX: slot.x, coachY: slot.y, coachW: slot.w, coachH: slot.h,
    // left
    leftOpen: lw, leftClosed: !lw, hideLeft: function () { self.setState({ leftOpen: false }); }, showLeft: function () { self.setState({ leftOpen: true }); },
    sourceChips: sourceChips, isSynth: srcK === 'synth', synthLabel: 'no electrodes · illustrative recordings shown',
    synthNote: 'The synthetic tutorial data have no electrodes, no probe and no spike detection: their windows come from 100 simulated neurons pooled together. This screen therefore shows the illustrative recordings below, made in this page from a fixed seed.',
    folder: '/data/recordings/', folderTag: prop ? 'illustrative · listing proposed' : 'illustrative', folderInfo: ib('data_folder_recordings'),
    folderNote: 'The tool lists what it finds in the folder and reads one recording at a time; this list is made in the page (illustrative). Listing a folder is proposed, not built.',
    recItems: recItems, recInfo: ib('selected_recording'), kindInfo: ib('source_kind'), recName: it.name, recKind: raw ? 'raw voltage' : 'spike trains',
    spanInfo: ib('recording_span'), t0: sp[0], t1: sp[1], spanMax: T, spanStep: spanStep, spanText: sp[0].toFixed(1) + ' – ' + sp[1].toFixed(1) + ' s', spanLen: (sp[1] - sp[0]).toFixed(1) + ' s',
    setT0: function (e) { self._setSpan(Number(e.target.value), sp[1]); }, setT1: function (e) { self._setSpan(sp[0], Number(e.target.value)); },
    spanWhole: function () { self._setSpan(0, T); }, spanIsWhole: this._isWhole(sp),
    spanNote: 'The statistics are computed on the spikes with t0 ≤ t < t1. The thresholds and the regions always use the whole recording’s rates.',
    cacheInfo: ib('cache_folder'), cachePath: '/data/recordings/sbitool_cache/', cacheTag: prop ? 'proposed' : '',
    hasCacheTag: prop, provRec: provText(prov), provStats: provText(provS), recompute: function () { if (!J.rec && R) self._recompute(); }, canRecompute: !J.rec && !!R, recomputeDis: !(!J.rec && !!R),
    cacheNote: 'Proposed layout: one sub-folder per recording, each result with a small manifest of what produced it; a result is read back only when its manifest matches. In this page the results are kept while it is open.',
    gridInfo: ib('grid_width'), pitchInfo: ib('pitch_um'), gridText: C.GW + ' per row · drawn ' + (PM.Rg.P) + ' × ' + (PM.Rg.P), pitchText: C.PITCH + ' µm',
    // centre: the probe
    statChips: statChips, statName: SE.name, statUnit: unit, statInfo: ib(SD[1]), scaleBg: scaleBg, isBurst: st === 'burst',
    scaleLo: nVal ? this._fmt(st, PM.lo) : '—', scaleHi: nVal ? this._fmt(st, PM.hi) : '—', hasScale: nVal > 0, legend: legend,
    statSpan: st === 'noise' ? 'whole recording' : 'span ' + sp[0].toFixed(1) + ' – ' + sp[1].toFixed(1) + ' s',
    probeAria: 'The probe: ' + nEl + ' electrodes of ' + it.name + ' on a grid of ' + C.PITCH + ' µm pitch, coloured by ' + SE.name + '. Arrow keys move the focus, space selects, Escape selects none, ctrl or cmd and A selects all.',
    selAll: function () { if (R) self.setState({ sel: C.sel.all(R), lastOp: 'all' }); }, selNone: function () { self.setState({ sel: [], lastOp: 'none' }); },
    selInvert: function () { if (R) self.setState({ sel: C.sel.invert(R, self._sel()), lastOp: 'invert' }); }, selCount: sel.length + ' of ' + nEl + ' selected',
    probeBusy: !!(waitRec || waitStats), probeWaitText: waitRec ? waitRec.label + ' · ' + waitRec.done + ' of ' + waitRec.total : waitStats ? waitStats.label : '',
    probeHow: 'Click an electrode to select it; shift-, ctrl- or cmd-click adds or removes one; drag a rectangle to select the electrodes inside it. Arrow keys and space do the same from the keyboard.',
    // centre: the traces
    viewChips: viewChips, rowNote: rowNote, trNote: trNote, hasTrNote: !!trNote, winText: w[0].toFixed(2) + ' – ' + w[1].toFixed(2) + ' s',
    zoomIn: function () { self._zoom(0.5); }, zoomOut: function () { self._zoom(2); }, scrollL: function () { self._scroll(-0.5); self.setState({ lastOp: 'scroll' }); },
    scrollR: function () { self._scroll(0.5); self.setState({ lastOp: 'scroll' }); }, winSpan: function () { self.setState({ win: [sp[0], sp[1]] }); },
    tracesAria: 'The selected electrodes’ ' + (raw ? 'voltage and ' : '') + 'spikes from ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. Left and right arrows scroll, plus and minus zoom.',
    trBusy: !!waitTr, trWaitText: waitTr ? waitTr.label + ' · ' + waitTr.done + ' of ' + waitTr.total : '',
    traceHow: 'Each row is one selected electrode, scaled to its own range; ticks mark its spikes. The voltage is read only for views of ' + C.RAW_MAX_VIEW_S + ' s or less.',
    // centre: the explanation
    xOn: !!X, xNameS: X ? segs(X.name) : [], xUnit: X ? (X.unit || '') : '', xHasUnit: !!(X && X.unit), xSections: X ? X.sections.map(function (q) { return { label: q.label, textS: segs(q.text) }; }) : [],
    xClose: function () { self.setState({ xsel: null }); }, xFound: X ? X.found : false,
    // right
    rightOpen: rw, rightClosed: !rw, hideRight: function () { self.setState({ rightOpen: false }); }, showRight: function () { self.setState({ rightOpen: true }); },
    colHead: colHead, tRows: tRows, tMore: tSel.length > 64, tMoreText: (tSel.length - 64) + ' more selected', tEmpty: !tSel.length, burstInfo: ib('stat_burst'),
    showBurstLine: li >= 1, burstText: 'not defined yet', tableBusy: !S, statsSpanText: S ? 'span ' + sp[0].toFixed(1) + ' – ' + sp[1].toFixed(1) + ' s' : 'computing',
    showThr: li >= 2, editThr: editThr, roThr: !editThr, theta: theta, thetaText: theta.toFixed(2) + ' Hz', thetaInfo: thetaInfo, maxInfo: maxInfo,
    maxText: max === null ? 'none' : max.toFixed(1) + ' Hz', maxOn: max !== null && editThr, max: max === null ? 4 : max, maxChips: maxChips,
    setTheta: function (e) { self._setTheta(e.target.value); }, setMaxV: function (e) { var v = Number(e.target.value); self._setMax(v); self.setState({ lastMax: Math.round(Math.max(0.5, Math.min(20, v)) * 10) / 10 }); },
    thrTag: editThr ? 'yours to set' : (mode === 'loaded' ? 'the model’s · read-only' : 'set in the expert and author layers'),
    maxTag: 'proposed', histNoteS: segs('The electrodes’ mean rates over the whole recording, N_{e} / T_{rec}; the solid line is the lower threshold, the dashed one the upper.'),
    thrNote: mode === 'loaded' ? 'With a loaded model the thresholds are the model’s: they cut its simulated data too and cannot change here.' : (editThr ? 'You are preparing a model: these thresholds become part of its configuration.' : 'While preparing a model the thresholds are set in the expert and author layers.'),
    showExcl: li >= 1, exclInfo: ib('excluded_electrodes'), exclItems: exclItems, exclCount: excl.length + ' excluded', hasExcl: excl.length > 0,
    exclude: function () { self._exclude(self._sel()); }, include: function () { self._include(self._sel()); }, canExclude: sel.length > 0 && !!R, excludeDis: !(sel.length > 0 && !!R),
    exclTag: mode === 'loaded' ? 'your choice · recorded with the result' : 'part of the configuration',
    exclNote: 'An excluded electrode is treated as one below the lower threshold: it is the centre of no region and a member of none.',
    keptText: G ? kept + ' of ' + nEl + ' kept' : '…', regLine: regLine, regRefused: !!(G && G.err), refusalText: G ? this._refusalText(G) : '',
    refusalShort: G && G.refusal ? G.refusal.V + ' valid · ' + G.refusal.CE + ' needed' : '', regInfoN: ib('n_subsets'), regInfoT: ib('mfr_threshold_hz'), regInfoE: ib('electrodes_per_subset'),
    regSub: G ? 'below ' + G.below.length + ' · above ' + G.above.length + ' · by hand ' + G.hand.length : '', thetaRo: 'lower threshold ' + theta.toFixed(2) + ' Hz',
    isAuthor: li === 3, authorShort: 'one configuration · holds for the simulated data too', authorLine: 'Exclusions and thresholds belong to the one configuration of the project and must hold for the simulated data too: the simulated data are cut with the same lower threshold (and the upper one, if it is adopted).',
    regNote: 'The regions are formed by the extractor’s partition from the electrodes kept, ranked by their rate.',
    illus: 'illustrative signal', illusNote: 'The recordings and their signal are made in this page from a fixed seed (illustrative); the rules applied to them are the code’s: the detection, the statistics and the partition.'
  };
}
}
