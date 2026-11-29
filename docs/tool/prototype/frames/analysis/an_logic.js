class Component extends DCLogic {
// ------------------------------------------------------------------ the inlined sources
_core() { if (this._C) return this._C;
/*CORE*/
  this._C = analysisCore(/*DATA*/); return this._C; }
_dr() { if (this._D) return this._D;
/*LOGO_SPINNER*/
/*DRAW*/
  this._D = analysisDraw(logoSpinner); return this._D; }
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer); }
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
_pals() { if (!this._PL) this._PL = /*PALS*/; return this._PL; }
_panels() { if (!this._PN) this._PN = /*PANELS*/; return this._PN; }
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
_s() { return this.state || {}; }
_layer() { var L = this._s().layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
_pal() { var p = this._s().pal || this.props.palette || 'rose'; return this._pals().palettes[p] ? p : 'rose'; }
_MODES() { return ['Electrode', 'Culture', 'Spikes', 'Bursts']; }
_mode() { var m = this._s().mode || this.props.mode || 'Culture'; return this._MODES().indexOf(m) >= 0 ? m : 'Culture'; }
_PAGES() { return ['meta', 'state', 'settings', 'arrange', 'tours']; }
_page() { var s = this._s(), p = s.page !== undefined ? s.page : this.props.page; return this._PAGES().indexOf(p) >= 0 ? p : null; }
// the arrangement: a preset of the layout "analysis" (shared/panels.json), or the user's own (kept for the session)
_preset() { var s = this._s(), p = s.preset || this.props.preset || this._mode(), PR = this._panels().presets.analysis; return p === 'mine' && s.zones ? 'mine' : (PR[p] ? p : this._mode()); }
_zones() { var s = this._s(), p = this._preset(); if (p === 'mine') return Object.assign({}, s.zones); return Object.assign({}, this._panels().presets.analysis[p]); }
_source() { return (this._s().source || this.props.source) === 'synth' ? 'synth' : 'illustrative'; }
_T() { return this._core().T_REC; }
// the span [t0, t1) of every statistic: sbitool/session.py _span (0 <= t0 < t1 <= duration_s; defaults 0, duration_s)
_span() { var s = this._s(); return s.span ? s.span : [0, this._T()]; }
_th() { var s = this._s(); return s.th ? s.th : this._core().BURST_DEFAULT; }
_isi() { var s = this._s(), D = this._core().ISI_DEFAULT; return { window_ms: typeof s.isiW === 'number' ? s.isiW : D.window_ms, bin_ms: typeof s.isiB === 'number' ? s.isiB : D.bin_ms }; }
_excl() { return (this._s().excl || []).slice(); }
_sel() { return (this._s().sel || []).slice(); }
_status() { var C = this._core(); return C.status(this._excl(), C.THETA, C.MAXHZ); }
_analysed() { return this._core().analysed(this._status()); }
// the electrode of the Electrode analysis: the focus, else the first selected, else the analysed electrode with the most spikes
_focus() { var s = this._s(), C = this._core(), R = C.R, st = this._status();
  if (s.focus !== null && s.focus !== undefined && R.coords[s.focus]) return s.focus;
  var sel = this._sel(); if (sel.length) return sel[0];
  var an = C.analysed(st); return an.slice().sort(function (a, b) { return R.spikes[b].length - R.spikes[a].length || a - b; })[0]; }
// the electrodes the analysis is about: the selected ones that are analysed, else every analysed electrode
_scope() { var st = this._status(), sel = this._sel().filter(function (e) { return st[e] === 'ok'; }); return sel.length ? sel : this._analysed(); }
_rasterUnits() { var s = this._s(), C = this._core(), st = this._status(), base = s.rSel === 'selected' ? this._sel().filter(function (e) { return st[e] === 'ok'; }) : this._analysed();
  return C.rasterOrder(base, s.rOrder === 'position' ? 'position' : 'id'); }
_isiUnits() { var st = this._status(), sel = this._sel().filter(function (e) { return st[e] === 'ok'; }), f = this._focus(); return sel.length ? sel : (f !== undefined && f !== null ? [f] : []); }
// ------------------------------------------------------------------ saved results (PROPOSED: sbitool_cache/ beside the recordings)
// The spike trains came from the workbench's detection, saved; the statistics of the whole recording at the default
// thresholds were saved by an earlier session (illustrative dates). Everything computed here is saved and read back.
_SAVED_AT() { return '2026-11-29 16:40'; }
_cache() { if (this._CA) return this._CA; var C = this._core(), T = this._T();
  this._CA = { stats: {}, trace: {}, isi: {}, map: {} };
  this._CA.stats[this._statsKey([0, T], C.BURST_DEFAULT)] = { v: C.statistics(0, T, C.BURST_DEFAULT), at: this._SAVED_AT(), kind: 'read' };
  return this._CA; }
_statsKey(sp, th) { return sp[0] + '|' + sp[1] + '|' + th.a + '|' + th.b + '|' + th.g + '|' + th.dmin + '|' + th.m; }
_traceKey() { return this._rasterUnits().join(','); }
_isiKey() { var I = this._isi(), sp = this._span(); return this._isiUnits().slice(0, 4).join(',') + '|' + sp[0] + '|' + sp[1] + '|' + I.window_ms + '|' + I.bin_ms; }
_mapKey() { var M = this._mapOpts(); return this._statsKey(this._span(), this._th()) + '|' + M.stat + '|' + M.smooth + '|' + this._excl().join(','); }
_got(kind, key) { var e = this._cache()[kind][key]; return e || null; }
_S() { var e = this._got('stats', this._statsKey(this._span(), this._th())); return e ? e.v : null; }
_stamp() { var d = new Date(this._host().now()), p = function (x) { return (x < 10 ? '0' : '') + x; };
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); }
// ------------------------------------------------------------------ the computations that take time (D-207)
// One job per slot (stats, trace, isi, map); a newer request on a slot replaces the older one, which never lands.
// The wait is simulated: a seeded delay that grows with the request's size (an_core delay), labelled so.
_jobs() { if (!this._J) this._J = {}; return this._J; }
_request(slot, key, op, size, seed, f, label) {
  var self = this, H = this._host(), CA = this._cache(), id = (this._seq = (this._seq || 0) + 1);
  this._jobs()[slot] = { id: id, key: key, start: H.now(), min: this._core().delay(op, size, seed), f: f, label: label,
    land: function (v) { CA[slot][key] = { v: v, at: self._stamp(), kind: 'computed' }; } };
  this._arm(); }
_busy(slot) { return !!this._jobs()[slot]; }
_arm() { var self = this, H = this._host(); if (this._tm || !Object.keys(this._jobs()).length) return;
  this._tm = H.setTimeout(function () { self._tm = null; self._tick(); }, 30); this._loop(); }
_tick() { var J = this._jobs(), now = this._host().now(), self = this;
  Object.keys(J).forEach(function (slot) { var j = J[slot]; if (j && now - j.start >= j.min && self._jobs()[slot] === j) { delete J[slot]; j.land(j.f()); } });
  this.setState({ jv: (this._s().jv || 0) + 1 }); this._arm(); }
_finishNow() { var J = this._jobs(); Object.keys(J).forEach(function (k) { J[k].min = 0; }); this._tick(); }
// what the current state needs (called after every update, as componentDidUpdate is)
_need() {
  var self = this, C = this._core(), J = this._jobs(), sp = this._span(), th = this._th(), mo = this._mapOpts();
  var want = function (slot, key, op, size, seed, f, label) { if (self._got(slot, key)) { if (J[slot] && J[slot].key !== key) delete J[slot]; return; }
    if (J[slot] && J[slot].key === key) return; self._request(slot, key, op, size, seed, f, label); };
  want('stats', this._statsKey(sp, th), 'stats', C.R.ids.reduce(function (t, e) { return t + C.R.spikes[e].length; }, 0), 7 + Math.round(sp[0] * 10) + 3 * Math.round(sp[1] * 10) + Math.round(th.a * 1000),
    function () { return C.statistics(sp[0], sp[1], th); }, 'Computing the statistics and the bursts');
  var units = this._rasterUnits();
  if (this._shown('trace')) want('trace', this._traceKey(), 'trace', units.length, units.length + 11, function () { return C.pooled(units); }, 'Computing the pooled trace');
  var iu = this._isiUnits().slice(0, 4), I = this._isi();
  if (this._shown('isi')) want('isi', this._isiKey(), 'isi', iu.length, iu.length * 13 + Math.round(I.bin_ms * 10), function () { return iu.map(function (e) { return { e: e, H: C.isiHist(e, sp[0], sp[1], I.window_ms, I.bin_ms) }; }); }, 'Computing the ISI distributions');
  var S = this._S();
  if (S && mo.mode === 'interp' && (this._shown('map'))) { var vals = this._mapVals(S, mo.stat), sm = mo.smooth;
    want('map', this._mapKey(), 'map', sm * 40, 5 + sm, function () { return C.smoothMap(C.interp(C.mapGrid(vals)), sm); }, 'Interpolating the map'); }
}
_sync() { this._need(); }
componentDidMount() { var self = this;
  if (typeof document !== 'undefined' && document.addEventListener && !this._vis) { this._vis = function () { self._hidden = !!document.hidden; if (self._hidden && self._raf) { self._host().caf(self._raf); self._raf = null; } else self._loop(); };
    document.addEventListener('visibilitychange', this._vis); }
  this._sync(); this._redraw(); }
componentDidUpdate() { this._sync(); this._measure(); this._redraw(); this._loop(); }
componentWillUnmount() { var H = this._host(); if (this._tm) { H.clearTimeout(this._tm); this._tm = null; } if (this._raf) { H.caf(this._raf); this._raf = null; }
  this._J = {}; Object.keys(this._cv()).forEach(function (k) { this._detach(k); }, this);
  if (this._vis && typeof document !== 'undefined') { document.removeEventListener('visibilitychange', this._vis); this._vis = null; } this._rootOff(); }
// ------------------------------------------------------------------ which panels are on screen, and where
// The zones (an_core geometry); a panel expanded (the whole-layout zoom of a view) takes the whole centre.
_geo() { return this._core().geometry(this._zones()); }
_placed() { var g = this._geo().rects, o = {}; Object.keys(g).forEach(function (z) { o[g[z].panel] = g[z]; }); return o; }
_expand() { var x = this._s().expand; return x && this._placed()[x] ? x : null; }
_shown(p) { var x = this._expand(); return x ? x === p : !!this._placed()[p]; }
// ------------------------------------------------------------------ the map's options and values
_STATS() { return [   // key, id, label, unit, ramp (rates and counts seq1, bursts seq2, intervals and regularity seq3), first layer
  ['count', 'stat_spike_count', 'Spike count', 'spikes', 'seq1', 0], ['rate', 'stat_firing_rate', 'Firing rate', 'Hz', 'seq1', 0],
  ['cv', 'stat_cv_isi', 'CV of the ISIs', '', 'seq3', 1], ['misi', 'stat_mean_isi', 'Mean ISI', 's', 'seq3', 1],
  ['brate', 'stat_burst', 'Burst rate', 'per min', 'seq2', 0], ['bcount', 'stat_burst_count', 'Burst count', 'bursts', 'seq2', 1],
  ['bshare', 'stat_burst_spike_fraction', 'Spikes in bursts', 'share', 'seq2', 1]]; }
_PROPOSED_STATS() { return [['noise', 'stat_noise_level', 'Noise level'], ['amp', 'stat_peak_amplitude', 'Peak amplitude']]; }
_statDef(k) { return this._STATS().filter(function (d) { return d[0] === k; })[0]; }
_mapOpts() { var s = this._s(), li = this._li(), ok = this._STATS().filter(function (d) { return d[5] <= li; }).map(function (d) { return d[0]; });
  var stat = ok.indexOf(s.mapStat) >= 0 ? s.mapStat : (this._mode() === 'Bursts' ? 'brate' : 'rate');
  return { stat: stat, mode: s.mapMode === 'interp' ? 'interp' : 'cells', smooth: li >= 1 && typeof s.mapSmooth === 'number' ? s.mapSmooth : 0,
    range: li >= 1 && s.mapRange === 'fixed' ? 'fixed' : 'data', lo: s.mapLo, hi: s.mapHi }; }
_mapVals(S, k) { var st = this._status(), o = {}; this._core().R.ids.forEach(function (e) { o[e] = st[e] === 'ok' ? S[e][k] : null; }); return o; }
_holes(S, k) { var st = this._status(), o = {}; this._core().R.ids.forEach(function (e) { o[e] = st[e] !== 'ok' ? st[e] : (S && (S[e][k] === null || S[e][k] === undefined) ? 'undef' : null); }); return o; }
// the colour range: the data's own (the analysed electrodes' smallest and largest value) or fixed by the user
_range(S, k) { var M = this._mapOpts(), v = this._mapVals(S, k), lo = Infinity, hi = -Infinity; Object.keys(v).forEach(function (e) { var x = v[e]; if (x !== null && x !== undefined) { lo = Math.min(lo, x); hi = Math.max(hi, x); } });
  if (lo === Infinity) { lo = 0; hi = 1; }
  if (M.range === 'fixed' && typeof M.lo === 'number' && typeof M.hi === 'number' && M.hi > M.lo) return { lo: M.lo, hi: M.hi, fixed: true, dlo: lo, dhi: hi };
  return { lo: lo, hi: hi, fixed: false, dlo: lo, dhi: hi }; }
// ------------------------------------------------------------------ setters
_setSpan(t0, t1) { var T = this._T(); t0 = Number(t0); t1 = Number(t1); if (!isFinite(t0) || !isFinite(t1)) return false;
  t0 = Math.max(0, Math.min(T - 0.1, t0)); t1 = Math.max(t0 + 0.1, Math.min(T, t1)); if (T - t1 < 0.05) t1 = T;
  t0 = Math.round(t0 * 1000) / 1000; if (t1 !== T) t1 = Math.round(t1 * 1000) / 1000;
  this.setState({ span: t0 === 0 && t1 === T ? null : [t0, t1], win: null }); return true; }
// a threshold typed in: kept as typed; applied only when the five satisfy the definition's constraints
_setTh(k, v) { var s = this._s(), cur = Object.assign({}, this._th(), s.thDraft || {}); cur[k] = v === '' ? NaN : Number(v);
  var p = this._core().burstProblems(cur); if (!p.length) this.setState({ th: cur, thDraft: null }); else this.setState({ thDraft: cur }); return !p.length; }
_resetTh() { this.setState({ th: null, thDraft: null }); }
_setIsi(k, v) { v = Number(v); if (!isFinite(v)) return false;
  if (k === 'window_ms') { v = Math.max(1, Math.min(2000, v)); this.setState({ isiW: v }); } else { v = Math.max(0.1, Math.min(100, v)); this.setState({ isiB: v }); } return true; }
_exclude(ids) { var cur = this._excl(); ids.forEach(function (e) { if (cur.indexOf(e) < 0) cur.push(e); }); this.setState({ excl: cur.sort(function (a, b) { return a - b; }) }); }
_include(ids) { this.setState({ excl: this._excl().filter(function (e) { return ids.indexOf(e) < 0; }) }); }
_setZones(z) { this.setState({ zones: z, preset: 'mine', expand: null }); }
_pickMode(m) { this.setState({ mode: m, preset: m, expand: null, more: null }); }
_togglePage(p) { this.setState({ page: this._page() === p ? null : p, more: null }); }
_toggleMore(p) { this.setState({ more: this._s().more === p ? null : p }); }
_esc() { var s = this._s(); if (this._xWhere() === 'bar') { this.setState({ xsel: null }); return true; } if (s.more) { this.setState({ more: null }); return true; } if (s.wfOpen) { this.setState({ wfOpen: false }); return true; }
  if (this._page()) { this.setState({ page: null }); return true; } if (this._expand()) { this.setState({ expand: null }); return true; } return false; }
// ------------------------------------------------------------------ the time view (raster, trace, train share it)
_V() { var s = this._s(), sp = this._span(); return s.win && typeof s.win === 'object' ? this._core().view.norm(sp, s.win) : this._core().view.fit(sp); }
_win() { return this._core().view.win(this._span(), this._V()); }
_setV(V, op) { var o = { win: this._core().view.norm(this._span(), V) }; if (op) o.lastOp = op; this.setState(o); }
_zoom(f, tA, op) { var w = this._win(); if (tA === undefined || tA === null || !isFinite(tA)) tA = (w[0] + w[1]) / 2; this._setV(this._core().view.zoomAt(this._span(), this._V(), f, tA), op || 'zoom'); }
_scroll(frac, op) { var w = this._win(); this._setV(this._core().view.pan(this._span(), this._V(), frac * (w[1] - w[0])), op || 'scroll'); }
_fitT() { this._setV(this._core().view.fit(this._span()), 'fit'); }
_box(kind) { var c = this._cv()[kind], r = c && c.el.getBoundingClientRect ? c.el.getBoundingClientRect() : { width: 600, height: 300 }; return [Math.max(60, Math.round(r.width)), Math.max(40, Math.round(r.height))]; }
_tAt(kind, x) { var D = this._dr(), w = this._win(), pw = this._box(kind)[0] - D.TL - D.TR; return w[0] + (x - D.TL) / pw * (w[1] - w[0]); }
_tWheel(kind, x, dx, dy, mode, shift) { var C = this._core(), D = this._dr(), w = this._win(), pw = this._box(kind)[0] - D.TL - D.TR, px = C.view.wheelPx(shift ? (dy || dx) : dx, mode);
  if (shift || Math.abs(dx) > Math.abs(dy)) { this._setV(C.view.pan(this._span(), this._V(), px / pw * (w[1] - w[0])), 'wheelpan'); return; }
  this._zoom(C.view.wheelFactor(dy, mode), this._tAt(kind, Math.max(D.TL, Math.min(D.TL + pw, x))), 'wheel'); }
_tDown(kind, x, y) { this._tdrag = { kind: kind, x: x, y: y, V: this._V(), moved: false }; }
_tMove(kind, x, y) { var d = this._tdrag, D = this._dr();
  if (d && d.kind === kind) { if (Math.abs(x - d.x) > 2) d.moved = true; if (!d.moved) return; var sp = this._span(), C = this._core(), L = C.view.len(sp, d.V), pw = this._box(kind)[0] - D.TL - D.TR;
    this._setV(C.view.pan(sp, d.V, -(x - d.x) / pw * L), 'drag'); return; }
  this._hoverAt(kind, x, y); }
_tUp(kind, x, y) { var d = this._tdrag; this._tdrag = null; if (d && !d.moved && kind === 'raster') { var e = this._rowAt(y); if (e !== null) this.setState({ sel: [e], focus: e }); } }
_tKey(key) { if (key === 'ArrowLeft') { this._scroll(-0.25); return true; } if (key === 'ArrowRight') { this._scroll(0.25); return true; }
  if (key === '+' || key === '=') { this._zoom(2); return true; } if (key === '-' || key === '_') { this._zoom(0.5); return true; } if (key === '0') { this._fitT(); return true; } return false; }
_rowAt(y) { var H = (this._hits || {}).raster; if (!H) return null; var r = H.rows.filter(function (q) { return Math.abs(q.y - y) <= q.h / 2; })[0]; return r ? r.e : null; }
// ------------------------------------------------------------------ the probe (and the map): pointer, keys, zoom
_PV() { var b = this._box('probe'); return this._core().pview.norm(this._s().pv, b[0], b[1]); }
_L(kind) { var C = this._core(), b = this._box(kind), L = C.layout(b[0], b[1]); return kind === 'probe' ? C.pview.apply(L, this._PV()) : L; }
_cellXY(L) { var C = this._core(), P = C.P, R = C.R; return function (e) { var rc = R.coords[e]; return { x: L.x0 + rc[1] * L.cell, y: L.y0 + (P - 1 - rc[0]) * L.cell }; }; }
_pWheel(x, y, dy, mode) { var b = this._box('probe'), C = this._core(); this.setState({ pv: C.pview.zoomAt(this._PV(), C.view.wheelFactor(dy, mode), x, y, b[0], b[1]), lastOp: 'pwheel' }); }
_pZoom(f) { var b = this._box('probe'), C = this._core(); this.setState({ pv: C.pview.zoomAt(this._PV(), f, b[0] / 2, b[1] / 2, b[0], b[1]) }); }
_pFit() { this.setState({ pv: this._core().pview.fit() }); }
_pDown(kind, x, y, multi) { var L = this._L(kind), C = this._core(); this._drag = { kind: kind, a: [x, y], b: [x, y], multi: multi, e: C.hit(L, x, y), moved: false, pan: kind === 'probe' && this._PV().k > 1 && !multi, pv0: this._PV() }; }
_pMove(kind, x, y) { var d = this._drag; if (!d || d.kind !== kind) { this._hoverAt(kind, x, y); return; } d.b = [x, y]; if (Math.abs(x - d.a[0]) + Math.abs(y - d.a[1]) > 4) d.moved = true;
  if (d.moved && d.pan) { var bx = this._box('probe'); this.setState({ pv: this._core().pview.pan(d.pv0, x - d.a[0], y - d.a[1], bx[0], bx[1]) }); return; }
  if (d.moved && kind === 'probe') this.setState({ rect: [Math.min(d.a[0], x), Math.min(d.a[1], y), Math.max(d.a[0], x), Math.max(d.a[1], y)] }); }
_pUp(kind, x, y) { var d = this._drag, C = this._core(); this._drag = null; if (!d || d.kind !== kind) return; d.b = [x, y]; if (Math.abs(x - d.a[0]) + Math.abs(y - d.a[1]) > 4) d.moved = true;
  if (d.moved && d.pan) return;
  if (d.moved && kind === 'probe') { this.setState({ sel: C.sel.rect(this._sel(), C.inRect(this._L('probe'), d.a, [x, y]), d.multi), rect: null, lastOp: 'rect' }); return; }
  if (!d.moved) this.setState({ sel: C.sel.click(this._sel(), d.e, d.multi), focus: d.e === null ? this._s().focus : d.e, rect: null, lastOp: 'click' }); }
_pKey(key, mod) { var C = this._core(), s = this._s(), f = this._focus();
  if (/^Arrow/.test(key)) { this.setState({ focus: C.sel.move(f, key), keyed: true }); return true; }
  if (key === ' ' || key === 'Spacebar') { this.setState({ focus: f, sel: C.sel.click(this._sel(), f, true), keyed: true }); return true; }
  if ((key === 'a' || key === 'A') && mod) { this.setState({ sel: C.sel.all() }); return true; }
  if (key === '+' || key === '=') { this._pZoom(2); return true; } if (key === '-' || key === '_') { this._pZoom(0.5); return true; } if (key === '0') { this._pFit(); return true; }
  void s; return false; }
// ------------------------------------------------------------------ the hover: the electrode or the mark under the pointer
_fmt(k, x) { if (x === null || x === undefined || (typeof x === 'number' && !isFinite(x))) return '—';
  if (k === 'count' || k === 'bcount' || k === 'size') return String(x);
  if (k === 'rate' || k === 'brate') return x >= 100 ? x.toFixed(0) : x >= 10 ? x.toFixed(1) : x >= 1 ? x.toFixed(2) : x.toFixed(3);
  if (k === 'cv') return x.toFixed(2); if (k === 'bshare') return x.toFixed(2); if (k === 'misi' || k === 't' || k === 'dur') return x >= 1 ? x.toFixed(2) : x.toFixed(3);
  return String(Math.round(x * 1000) / 1000); }
_holeWord(k) { return { hand: 'excluded by hand', below: 'below the lower threshold', above: 'above the upper threshold', undef: 'undefined here' }[k] || ''; }
_hoverAt(kind, x, y) { var s = this._s(), H = (this._hits || {})[kind], text = null, C = this._core();
  if (H) {
    if (kind === 'probe' || kind === 'map') { var L = this._L(kind), e = C.hit(L, x, y);
      if (e !== null) { var st = this._status()[e], S = this._S(), mo = this._mapOpts(), d = this._statDef(mo.stat);
        text = kind === 'probe' ? 'electrode ' + e + (st !== 'ok' ? ' · ' + this._holeWord(st) : ' · ' + this._fmt('rate', C.MFR[e]) + ' Hz over the recording')
          : 'electrode ' + e + ' · ' + (st !== 'ok' ? this._holeWord(st) : (S ? (S[e][mo.stat] === null ? this._holeWord('undef') : d[2] + ' ' + this._fmt(mo.stat, S[e][mo.stat]) + (d[3] ? ' ' + d[3] : '')) : 'computing')); } }
    else if (kind === 'raster') { var e2 = this._rowAt(y); if (e2 !== null) text = 'electrode ' + e2 + ' · t = ' + this._tAt('raster', x).toFixed(3) + ' s'; }
    else if (kind === 'train') { var b = H.bands.filter(function (q) { return x >= q.x0 && x <= q.x1; })[0], dt = H.dots.filter(function (q) { return Math.abs(q.x - x) <= 5 && Math.abs(q.y - y) <= 7; })[0];
      if (dt) text = 'spike at ' + dt.t.toFixed(4) + ' s'; else if (b) text = 'burst · ' + b.b.start.toFixed(3) + ' s · ' + this._fmt('dur', b.b.duration) + ' s · ' + b.b.size + ' spikes'; }
    else if (kind === 'trace') { var p = H.pts.filter(function (q) { return Math.abs(q.x - x) <= 3; })[0]; if (p) text = 'bin ' + p.k + ' · ' + p.v.toPrecision(3) + ' spikes / bin / electrode'; }
    else if (kind === 'isi') { var q = H.bars.filter(function (r) { return x >= r.x0 && x < r.x1 && y >= r.y0 && y <= r.y1; })[0];
      if (q) text = 'electrode ' + q.e + ' · ' + q.a.toPrecision(3) + '–' + q.b.toPrecision(3) + ' ms · ' + q.k + ' intervals' + (q.d !== null ? ' · density ' + q.d.toPrecision(3) + ' per ms' : ''); }
    else if (kind === 'well') { var r2 = H.bars.filter(function (r) { return x >= r.x0 && x < r.x1; })[0]; if (r2) text = r2.k + ' electrodes · ' + r2.a.toPrecision(3) + '–' + r2.b.toPrecision(3); }
  }
  var hv = text ? { panel: kind === 'probe' ? 'probe' : kind, x: Math.round(x), y: Math.round(y), text: text } : null;
  if (JSON.stringify(hv) !== JSON.stringify(s.hover || null)) this.setState({ hover: hv }); }
// ------------------------------------------------------------------ the canvases
_cv() { if (!this._CV) this._CV = {}; return this._CV; }
_cvRef(kind) { var self = this; if (!this._refs) this._refs = {};
  if (!this._refs[kind]) this._refs[kind] = function (el) { if (el) self._attach(kind, el); else self._detach(kind); };
  return this._refs[kind]; }
_attach(kind, el) {
  var self = this, CV = this._cv(); if (CV[kind] && CV[kind].el === el) return; this._detach(kind);
  var L = {}, pos = function (ev) { var r = el.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  var cap = function (ev) { if (el.setPointerCapture && ev.pointerId !== undefined) try { el.setPointerCapture(ev.pointerId); } catch (e) {} };
  if (kind === 'probe' || kind === 'map') {
    L.pointerdown = function (ev) { var p = pos(ev); cap(ev); self._pDown(kind, p[0], p[1], !!(ev.shiftKey || ev.ctrlKey || ev.metaKey)); };
    L.pointermove = function (ev) { var p = pos(ev); self._pMove(kind, p[0], p[1]); };
    L.pointerup = function (ev) { var p = pos(ev); self._pUp(kind, p[0], p[1]); };
    L.pointerleave = function () { if (self._s().hover) self.setState({ hover: null }); };
    L.keydown = function (ev) { if (self._pKey(ev.key, !!(ev.ctrlKey || ev.metaKey))) { if (ev.preventDefault) ev.preventDefault(); } };
    if (kind === 'probe') { L.wheel = function (ev) { if (ev.preventDefault) ev.preventDefault(); var p = pos(ev); self._pWheel(p[0], p[1], ev.deltaY || 0, ev.deltaMode || 0); }; L.dblclick = function () { self._pFit(); }; }
  } else if (kind === 'raster' || kind === 'trace' || kind === 'train') {
    L.keydown = function (ev) { if (self._tKey(ev.key)) { if (ev.preventDefault) ev.preventDefault(); } };
    L.wheel = function (ev) { if (ev.preventDefault) ev.preventDefault(); var p = pos(ev); self._tWheel(kind, p[0], ev.deltaX || 0, ev.deltaY || 0, ev.deltaMode || 0, !!ev.shiftKey); };
    L.pointerdown = function (ev) { var p = pos(ev); cap(ev); self._tDown(kind, p[0], p[1]); };
    L.pointermove = function (ev) { var p = pos(ev); self._tMove(kind, p[0], p[1]); };
    L.pointerup = function (ev) { var p = pos(ev); self._tUp(kind, p[0], p[1]); };
    L.pointerleave = function () { self._tdrag = null; if (self._s().hover) self.setState({ hover: null }); };
    L.dblclick = function () { self._fitT(); };
  } else if (kind === 'isi' || kind === 'well') {
    L.pointermove = function (ev) { var p = pos(ev); self._hoverAt(kind, p[0], p[1]); };
    L.pointerleave = function () { if (self._s().hover) self.setState({ hover: null }); };
  }
  Object.keys(L).forEach(function (t) { el.addEventListener(t, L[t], t === 'wheel' ? { passive: false } : false); });
  CV[kind] = { el: el, L: L }; this._redraw(); }
_detach(kind) { var CV = this._cv(), c = CV[kind]; if (!c) return; Object.keys(c.L).forEach(function (t) { c.el.removeEventListener(t, c.L[t]); }); delete CV[kind]; }
_size(el) { var r = el.getBoundingClientRect ? el.getBoundingClientRect() : { width: 600, height: 300 }, dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
  var w = Math.max(16, Math.round(r.width)), h = Math.max(16, Math.round(r.height));
  if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
  return { w: w, h: h, dpr: dpr }; }
// the palette's tokens as colours for the canvas (shared/palettes.json)
_tok() { var p = this._pals().palettes[this._pal()]; return { surface: p.surface, ground: p.ground, line: p.line, ink: p.ink, muted: p.muted, accent: p.accent, accent2: p.accent2, accent3: p.accent3,
  flag: p.flag, ok: p.ok, sel: p.sel, seq1: p.seq1, seq2: p.seq2, seq3: p.seq3 }; }
// ------------------------------------------------------------------ the drawing (and the one loop: the waiting mark)
_loop() { var self = this, H = this._host(), s = this._s();
  if (this._raf || s.paused || this._hidden || !Object.keys(this._jobs()).length) return;
  this._raf = H.raf(function () { self._raf = null; self._redraw(); self._loop(); }); }
_waitOf(slot) { var j = this._jobs()[slot]; if (!j) return null; var s = this._s(), H = this._host(), calm = !!s.paused || H.reduced;
  return { label: j.label, note: 'simulated wait (illustrative)', t: calm ? 0 : (H.now() - j.start) / 1000, calm: calm }; }
// which job a panel waits for
_slotOf(p) { return { map: this._mapOpts().mode === 'interp' ? (this._busy('stats') ? 'stats' : 'map') : 'stats', well: 'stats', train: 'stats', bursts: 'stats', summary: 'stats', raster: 'stats', trace: 'trace', isi: 'isi', probe: null }[p]; }
_panelWait(p) { var sl = this._slotOf(p); return sl ? this._waitOf(sl) : null; }
_lastS() { var S = this._S(); if (S) { this._LS = S; return S; } return this._LS || null; }
_redraw() {
  var CV = this._cv(), D = this._dr(), pal = this._tok(), C = this._core(), self = this, s = this._s(), S = this._S(), w = this._win(), th = this._th();
  if (!this._hits) this._hits = {};
  var draw = function (kind, f) { var c = CV[kind]; if (!c) return; var z = self._size(c.el), ctx = c.el.getContext('2d'); ctx.setTransform(z.dpr, 0, 0, z.dpr, 0, 0); self._hits[kind] = f(ctx, z.w, z.h); };
  var setOf = function (a) { var o = {}; a.forEach(function (e) { o[e] = true; }); return o; }, sel = setOf(this._sel()), focus = this._focus(), st = this._status();
  draw('probe', function (ctx, W, H) { var L = C.pview.apply(C.layout(W, H), C.pview.norm(s.pv, W, H));
    return D.probe(ctx, W, H, pal, { L: L, ids: C.R.ids, cellXY: self._cellXY(L), status: st, sel: sel, focus: focus, rect: s.rect || null, showIds: !!s.probeIds, pitchLabel: C.PITCH + ' µm', wait: null }); });
  draw('map', function (ctx, W, H) { var L = C.layout(W, H), mo = self._mapOpts(), d = self._statDef(mo.stat), rg = S ? self._range(S, mo.stat) : { lo: 0, hi: 1 }, img = mo.mode === 'interp' ? self._got('map', self._mapKey()) : null;
    return D.map(ctx, W, H, pal, { L: L, ids: C.R.ids, cellXY: self._cellXY(L), val: S ? self._mapVals(S, mo.stat) : {}, hole: self._holes(S, mo.stat), lo: rg.lo, hi: rg.hi, steps: pal[d[4]], mode: mo.mode,
      img: img ? img.v : null, pxPerPitch: C.PX_PER_PITCH, sel: sel, focus: focus, wait: self._panelWait('map') || (S ? null : self._waitOf('stats')) }); });
  draw('well', function (ctx, W, H) { var mo = self._mapOpts(), d = self._statDef(mo.stat), Wl = S ? C.wellOf(self._analysed().map(function (e) { return S[e][mo.stat]; }), 20) : null;
    return D.well(ctx, W, H, pal, { W: Wl, unit: d[3] === 'share' ? '' : d[3], fmt: function (x) { return self._fmt(mo.stat, x); }, empty: 'no electrode with a value', wait: self._panelWait('well') }); });
  draw('train', function (ctx, W, H) { var e = focus, ts = [], B = []; if (e !== undefined && e !== null) { C.inSpan(e, self._span()[0], self._span()[1]).forEach(function (j) { ts.push({ t: C.R.times[e][j] }); }); B = S ? S[e].bursts : []; }
    return D.train(ctx, W, H, pal, { v0: w[0], v1: w[1], e: e, spk: ts, bursts: B, showBursts: s.trainBursts !== false, empty: 'no electrode', wait: self._panelWait('train') }); });
  draw('raster', function (ctx, W, H) { var units = self._rasterUnits(), spk = {}, bu = {}, sp = self._span();
    units.forEach(function (e) { spk[e] = C.inSpan(e, sp[0], sp[1]).map(function (j) { return C.R.times[e][j]; }); bu[e] = S ? S[e].bursts : []; });
    return D.raster(ctx, W, H, pal, { v0: w[0], v1: w[1], units: units, spk: spk, bursts: bu, showBursts: s.rasterBursts !== false, sel: sel, focus: focus, empty: 'no electrode selected', wait: null }); });
  draw('trace', function (ctx, W, H) { var T = self._got('trace', self._traceKey()); return D.trace(ctx, W, H, pal, { v0: w[0], v1: w[1], x: T ? T.v.x : null, dt: C.W_SIZE, empty: 'no electrode in the raster', wait: self._panelWait('trace') }); });
  draw('isi', function (ctx, W, H) { var I = self._got('isi', self._isiKey()); return D.isi(ctx, W, H, pal, { rows: I ? I.v : [], window_ms: self._isi().window_ms, none: 'no interval inside the window', wait: self._panelWait('isi') }); });
  this._panelIds().forEach(function (p) { draw('mark_' + p, function (ctx, W, H) { D.mark(ctx, W, H, pal, self._panelWait(p)); return null; }); });
  draw('mark_status', function (ctx, W, H) { var j = Object.keys(self._jobs())[0]; D.mark(ctx, W, H, pal, j ? self._waitOf(j) : null); return null; });
  void th; }
// contract C14: where the selected explanation is shown (null when none is)
_xWhere() { var s = this._s(), xat = s.xat || 'sheet'; if (!s.explOn || !s.xsel) return null;
  if (this._panelIds().indexOf(xat) >= 0) return s.more === xat && this._shown(xat) ? xat : 'bar';
  return xat === 'sheet' && this._page() ? 'sheet' : 'bar'; }
_panelIds() { return ['probe', 'map', 'well', 'train', 'raster', 'trace', 'isi', 'bursts', 'summary']; }
// ------------------------------------------------------------------ texts
_segs(text) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text); for (var _k = 0; _k < 4; _k++) { var _f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (_f === text) break; text = _f; }
  while ((m = re.exec(text)) !== null) { if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false }); return out; }
_plain(t) { var u = String(t == null ? '' : t), v; do { v = u; u = u.replace(/[_^]\{([^{}]*)\}/g, ' $1'); } while (u !== v); return u.replace(/\s{2,}/g, ' ').trim(); }
// every parameter the frame can show, by its id of shared/explain_ids.json (the check opens each in every layer)
_shownIds() { return ['analysis_mode', 'workflow_kind', 'selected_recording', 'source_kind', 'recording_span', 'cache_folder', 'grid_width', 'pitch_um', 'excluded_electrodes',
  'mfr_threshold_hz', 'mfr_max_hz', 'raw_bandpass_hz', 'raw_reference', 'detect_method', 'detect_peak_sign', 'detect_threshold', 'detect_exclude_sweep_ms', 'w_size_s', 'gaussian_window_s',
  'stat_spike_count', 'stat_firing_rate', 'stat_cv_isi', 'stat_mean_isi', 'stat_burst', 'stat_burst_count', 'stat_burst_spike_fraction', 'stat_noise_level', 'stat_peak_amplitude',
  'map_statistic', 'map_mode', 'map_smooth_um', 'map_color_range', 'stat_well_summary', 'burst_max_begin_isi_s', 'burst_max_end_isi_s', 'burst_min_ibi_s', 'burst_min_duration_s', 'burst_min_spikes',
  'isi_window_ms', 'isi_bin_ms', 'raster_order', 'raster_selection', 'burst_duration_s', 'burst_size_spikes', 'panel_arrangement', 'arrangement_preset', 'state_chain', 'state_is_filtered',
  'meta_recording', 'meta_channels', 'meta_annotations', 'meta_probe', 'meta_provenance']; }
// ------------------------------------------------------------------ the tutorials (shared/tour_rt.js)
_tourDo() { var self = this, C = this._core(), set = function (o) { return function () { self.setState(o); }; };
  var busy = function () { return self._analysed().slice().sort(function (a, b) { return C.R.spikes[b].length - C.R.spikes[a].length || a - b; }); };
  return {
    setupGuided: function () { self.setState({ source: 'synth', layer: 'guided', mode: 'Culture', preset: 'Culture', explOn: false, page: null, more: null, expand: null, paused: false, sel: [], focus: null, excl: [], span: null, th: null, thDraft: null, win: null, mapStat: null, mapMode: 'cells', xsel: null }); },
    setupStandard: function () { self.setState({ source: 'synth', layer: 'standard', mode: 'Culture', preset: 'Culture', explOn: false, page: null, more: null, expand: null, paused: false, sel: [], focus: null, excl: [], span: null, th: null, thDraft: null, win: null, mapStat: null, mapMode: 'cells', mapSmooth: 0, mapRange: 'data', isiW: null, isiB: null, rOrder: 'id', rSel: 'all', xsel: null }); },
    setupExpert: function () { self.setState({ source: 'synth', layer: 'expert', mode: 'Culture', preset: 'Culture', explOn: false, page: null, more: null, expand: null, paused: false, sel: [], focus: null, excl: [], span: null, th: null, thDraft: null, win: null, mapStat: null, mapMode: 'cells', mapSmooth: 0, isiW: null, isiB: null, rOrder: 'id', rSel: 'all', xsel: null }); },
    modeElectrode: function () { self._pickMode('Electrode'); }, modeCulture: function () { self._pickMode('Culture'); }, modeSpikes: function () { self._pickMode('Spikes'); }, modeBursts: function () { self._pickMode('Bursts'); },
    waitDone: function () { self._finishNow(); },
    pickBusy: function () { var e = busy()[0]; self.setState({ sel: [e], focus: e }); },
    pickFour: function () { var b = busy().slice(0, 4); self.setState({ sel: b, focus: b[0] }); },
    selNone: set({ sel: [], focus: null }),
    moreMap: function () { self.setState({ more: 'map' }); }, moreProbe: function () { self.setState({ more: 'probe' }); }, moreRaster: function () { self.setState({ more: 'raster' }); }, moreIsi: function () { self.setState({ more: 'isi' }); },
    moreBursts: function () { self.setState({ more: 'bursts' }); }, moreTrain: function () { self.setState({ more: 'train' }); }, moreTrace: function () { self.setState({ more: 'trace' }); }, moreWell: function () { self.setState({ more: 'well' }); }, moreSummary: function () { self.setState({ more: 'summary' }); },
    moreClose: set({ more: null }),
    statCv: set({ mapStat: 'cv' }), statBurst: set({ mapStat: 'brate' }), statShare: set({ mapStat: 'bshare' }), statRate: set({ mapStat: 'rate' }),
    mapInterp: set({ mapMode: 'interp' }), mapCells: set({ mapMode: 'cells' }), mapSmooth: set({ mapSmooth: 60 }), mapFixed: function () { var S = self._S(), r = S ? self._range(S, self._mapOpts().stat) : { dlo: 0, dhi: 1 }; self.setState({ mapRange: 'fixed', mapLo: 0, mapHi: Math.ceil(r.dhi * 10) / 10 }); },
    hoverMap: function () { var L = self._L('map'), e = busy()[0], q = self._cellXY(L)(e); self._hoverAt('map', q.x + L.cell / 2, q.y + L.cell / 2); },
    expandRaster: set({ expand: 'raster' }), collapse: set({ expand: null }),
    wheelZoom: function () { var D = self._dr(); for (var i = 0; i < 4; i++) self._tWheel('raster', D.TL + 0.3 * (self._box('raster')[0] - D.TL - D.TR), 0, -100, 0, false); },
    dragPan: function () { self._tDown('raster', 300, 40); self._tMove('raster', 220, 40); self._tUp('raster', 220, 40); }, fitT: function () { self._fitT(); },
    orderPos: set({ rOrder: 'position' }), selRaster: set({ rSel: 'selected' }), allRaster: set({ rSel: 'all' }),
    probeZoom: function () { var b = self._box('probe'); self._pWheel(b[0] * 0.4, b[1] * 0.4, -300, 0); }, probeFit: function () { self._pFit(); },
    exclTop: function () { var b = busy().slice(0, 3); self.setState({ sel: b }); self._exclude(b); }, inclAll: function () { self._include(self._excl()); },
    pageSettings: set({ page: 'settings', more: null }), pageMeta: set({ page: 'meta', more: null }), pageState: set({ page: 'state', more: null }), pageArrange: set({ page: 'arrange', more: null }), pageClose: set({ page: null }),
    spanShort: function () { self._setSpan(5, 15); }, spanWhole: function () { self._setSpan(0, self._T()); },
    thMerge: function () { self._setTh('g', 0.4); }, thBad: function () { self._setTh('b', 0.1); }, thReset: function () { self._resetTh(); },
    isiWide: function () { self._setIsi('window_ms', 200); self._setIsi('bin_ms', 2); },
    metaFilter: set({ metaQ: 'gain' }), metaClear: set({ metaQ: '' }),
    zoneEmpty: function () { var z = self._zones(); self._setZones(C.assign(z, 'z6', null)); },
    zonePick: set({ azone: 'z6' }), zoneAssign: function () { self._setZones(C.assign(self._zones(), 'z6', 'bursts')); self.setState({ azone: null }); },
    presetCulture: set({ preset: 'Culture' }), presetMine: set({ preset: 'mine' }),
    burstsPerEl: set({ burstView: 'electrode' }), burstsList: set({ burstView: 'list' }),
    wfOpen: set({ wfOpen: true }), wfPick: set({ wf: 'prepro', wfOpen: false }),
    layerAuthor: set({ layer: 'author' }), layerExpert: set({ layer: 'expert' }), layerStandard: set({ layer: 'standard' }), layerGuided: set({ layer: 'guided' }),
    explOn: set({ explOn: true }), explBar: set({ explOn: true, xsel: 'analysis_mode', xat: 'bar', page: null, more: null }), pageTours: set({ page: 'tours', more: null }), explPick: set({ explOn: true, xsel: 'stat_burst', xat: 'sheet' }), explOff: set({ explOn: false, xsel: null }),
    pauseOn: set({ paused: true }), pauseOff: set({ paused: false }), palOlive: set({ pal: 'olive' }), palRose: set({ pal: 'rose' }),
    recompute: function () { self._recompute('stats'); }
  }; }
_tourOk() { var self = this, S = function () { return self._s(); }, C = this._core(), L = function (l) { return function () { return self._layer() === l; }; };
  var M = function (m) { return function () { return self._mode() === m && self._preset() === m; }; };
  var ready = function (l) { return function () { return self._source() === 'synth' && self._layer() === l && self._mode() === 'Culture' && !S().explOn && !self._page() && !S().more && !self._excl().length && !S().span; }; };
  return {
    guidedReady: ready('guided'), standardReady: ready('standard'), expertReady: ready('expert'),
    isElectrode: M('Electrode'), isCulture: M('Culture'), isSpikes: M('Spikes'), isBursts: M('Bursts'),
    statsReady: function () { return !!self._S() && !self._busy('stats'); }, allDone: function () { return !Object.keys(self._jobs()).length && !!self._S(); },
    oneSel: function () { return self._sel().length === 1; }, fourSel: function () { return self._sel().length === 4; }, noneSel: function () { return self._sel().length === 0 && S().sel !== undefined; },
    moreMap: function () { return S().more === 'map'; }, moreProbe: function () { return S().more === 'probe'; }, moreRaster: function () { return S().more === 'raster'; }, moreIsi: function () { return S().more === 'isi'; },
    moreBursts: function () { return S().more === 'bursts'; }, moreTrain: function () { return S().more === 'train'; }, moreTrace: function () { return S().more === 'trace'; }, moreWell: function () { return S().more === 'well'; },
    moreSummary: function () { return S().more === 'summary'; }, moreClosed: function () { return !S().more; },
    isCv: function () { return self._mapOpts().stat === 'cv'; }, isBurstStat: function () { return self._mapOpts().stat === 'brate'; }, isShare: function () { return self._mapOpts().stat === 'bshare'; }, isRate: function () { return self._mapOpts().stat === 'rate'; },
    isInterp: function () { return self._mapOpts().mode === 'interp' && !!self._got('map', self._mapKey()); }, isCells: function () { return self._mapOpts().mode === 'cells'; },
    isSmooth: function () { return self._mapOpts().smooth === 60 && !!self._got('map', self._mapKey()); }, isFixed: function () { return self._mapOpts().range === 'fixed'; },
    hovering: function () { return !!S().hover; }, rasterExpanded: function () { return self._expand() === 'raster'; }, collapsed: function () { return !S().expand; },
    wheelZoomed: function () { return S().lastOp === 'wheel' && C.view.zoomOf(self._span(), self._V()) > 1; }, dragged: function () { return S().lastOp === 'drag'; },
    isFitT: function () { return S().lastOp === 'fit' && C.view.zoomOf(self._span(), self._V()) === 1; },
    orderPos: function () { return S().rOrder === 'position'; }, rasterSel: function () { return S().rSel === 'selected'; }, rasterAll: function () { return S().rSel === 'all'; },
    probeZoomed: function () { return self._PV().k > 1; }, probeFit: function () { return !!S().pv && self._PV().k === 1; },
    exclThree: function () { return self._excl().length === 3; }, exclNone: function () { return self._excl().length === 0 && S().excl !== undefined; },
    pageSettings: function () { return self._page() === 'settings'; }, pageMeta: function () { return self._page() === 'meta'; }, pageState: function () { return self._page() === 'state'; },
    pageArrange: function () { return self._page() === 'arrange'; }, pageClosed: function () { return !self._page(); },
    spanShort: function () { var sp = self._span(); return sp[0] === 5 && sp[1] === 15 && !!self._S(); }, spanWhole: function () { return !S().span && !!self._S(); },
    thMerge: function () { return self._th().g === 0.4 && !!self._S(); }, thBad: function () { return !!S().thDraft && self._core().burstProblems(S().thDraft).length > 0; }, thDefault: function () { return !S().th && !S().thDraft; },
    isiWide: function () { var I = self._isi(); return I.window_ms === 200 && I.bin_ms === 2 && !!self._got('isi', self._isiKey()); },
    metaFiltered: function () { return S().metaQ === 'gain'; }, metaClear: function () { return S().metaQ === ''; },
    zoneEmpty: function () { return self._preset() === 'mine' && !self._zones().z6; }, zonePicked: function () { return S().azone === 'z6'; },
    zoneAssigned: function () { return self._preset() === 'mine' && self._zones().z6 === 'bursts'; }, presetCulture: function () { return self._preset() === 'Culture'; }, presetMine: function () { return self._preset() === 'mine'; },
    burstsPerEl: function () { return S().burstView === 'electrode'; }, burstsList: function () { return S().burstView === 'list'; },
    wfOpen: function () { return !!S().wfOpen; }, wfPicked: function () { return S().wf === 'prepro' && !S().wfOpen; },
    isAuthor: L('author'), isExpert: L('expert'), isStandard: L('standard'), isGuided: L('guided'),
    explOn: function () { return !!S().explOn; }, explBar: function () { return S().xsel === 'analysis_mode' && self._xWhere() === 'bar'; }, pageTours: function () { return self._page() === 'tours'; }, explPicked: function () { return !!S().explOn && S().xsel === 'stat_burst'; }, explOff: function () { return !S().explOn && S().explOn !== undefined; },
    paused: function () { return !!S().paused; }, notPaused: function () { return S().paused === false; }, palOlive: function () { return self._pal() === 'olive'; }, palRose: function () { return self._pal() === 'rose'; },
    recomputed: function () { var e = self._got('stats', self._statsKey(self._span(), self._th())); return !!e && e.kind === 'computed'; }
  }; }
_tourOkNow() { var st = this._s().tour, R = this._tourRt(), step = st && R.step(this._tours(), st);
  if (!step || !step.expect) return true; var f = this._tourOk()[step.expect]; return f ? !!f() : false; }
_recompute(slot) { var CA = this._cache(), key = slot === 'stats' ? this._statsKey(this._span(), this._th()) : slot === 'trace' ? this._traceKey() : slot === 'isi' ? this._isiKey() : this._mapKey();
  delete CA[slot][key]; if (slot === 'stats') delete CA.map[this._mapKey()]; this.setState({ rq: (this._s().rq || 0) + 1 }); }
// ------------------------------------------------------------------ the root: Escape, the ring of the tours
_rootOff() { if (this._rootL && typeof window !== 'undefined' && window.removeEventListener) { window.removeEventListener('resize', this._rootL); window.removeEventListener('scroll', this._rootL, true); }
  if (this._root && this._rootK && this._root.removeEventListener) this._root.removeEventListener('keydown', this._rootK);
  this._rootL = null; this._rootK = null; this._root = null; }
_rootRef(el) { var self = this; if (!el) { this._rootOff(); return; } if (this._root === el) return; this._rootOff(); this._root = el;
  if (typeof window !== 'undefined' && window.addEventListener) { this._rootL = function () { self._measure(); self._redraw(); };
    window.addEventListener('resize', this._rootL); window.addEventListener('scroll', this._rootL, true); }
  this._rootK = function (ev) { if (ev.key === 'Escape' && self._esc()) { if (ev.preventDefault) ev.preventDefault(); } };
  if (el.addEventListener) el.addEventListener('keydown', this._rootK); }
_measure() {
  var s = this._s(), st = s.tour, R = this._tourRt(), step = st && R.step(this._tours(), st), root = this._root;
  if (!step || !root || !root.querySelector) { if (s.ring) this.setState({ ring: null }); return; }
  var key = st.id + ':' + st.i, el = root.querySelector('[data-tour="' + step.target + '"]');
  if (!el) { if (s.ring) this.setState({ ring: null }); return; }
  if (this._scrolled !== key && el.scrollIntoView) { this._scrolled = key; try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} }
  var r = el.getBoundingClientRect(), vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, vh = (typeof window !== 'undefined' && window.innerHeight) || 900;
  var ring = { x: Math.round(r.left) - 4, y: Math.round(r.top) - 4, w: Math.round(r.width) + 8, h: Math.round(r.height) + 8, vw: vw, vh: vh, key: key }, o = s.ring;
  if (!o || o.key !== key || Math.abs(o.x - ring.x) > 0.5 || Math.abs(o.y - ring.y) > 0.5 || Math.abs(o.w - ring.w) > 0.5 || Math.abs(o.h - ring.h) > 0.5 || o.vw !== vw || o.vh !== vh) this.setState({ ring: ring }); }
_coachSlot(ring) {
  var vw = ring ? ring.vw : 1440, vh = ring ? ring.vh : 900, slots;
  if (vw >= 1100) slots = [{ x: vw - 440, y: vh - 300, w: 420, h: 260 }, { x: 70, y: vh - 300, w: 420, h: 260 }, { x: vw - 440, y: 56, w: 420, h: 260 }, { x: 70, y: 56, w: 420, h: 260 }];
  else slots = [{ x: 12, y: vh - 272, w: vw - 24, h: 260 }, { x: 12, y: 12, w: vw - 24, h: 260 }];
  var hit = function (a) { return ring && a.x < ring.x + ring.w && ring.x < a.x + a.w && a.y < ring.y + ring.h && ring.y < a.y + a.h; };
  for (var i = 0; i < slots.length; i++) if (!hit(slots[i])) return slots[i];
  return slots[slots.length - 1]; }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this._s(), C = this._core(), li = this._li(), layer = this._layer(), pal = this._pal(), segs = this._segs.bind(this), N = this._names();
  var explOn = !!s.explOn, xsel = explOn ? (s.xsel || null) : null, xat = s.xat || 'sheet', mode = this._mode(), page = this._page(), sp = this._span(), T = this._T(), th = this._th();
  var S = this._S(), SL = S, st = this._status(), an = this._analysed(), sel = this._sel(), excl = this._excl(), focus = this._focus(), prop = li >= 2, PL = this._pals().palettes, PNL = this._panels();
  var chip = function (label, on, pick, dis) { return { label: label, on: !!on, pick: dis ? function () {} : pick, dis: !!dis, bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)', op: dis ? '0.45' : '1' }; };
  var ib = function (id, at) { var E = self._explain(id, layer); return { show: explOn, aria: self._plain('Explain ' + E.name), on: xsel === id && xat === (at || 'sheet'), go: function () { self.setState({ explOn: true, xsel: id, xat: at || 'sheet' }); } }; };
  // contract C14: an explanation shows where its "i" is -- the open sheet's foot, the open popover's foot -- and
  // otherwise (the top bar, a panel's body, a setting whose popover is closed) in the card above the status bar
  var xWhere = this._xWhere();
  var X = function (at) { if (!xsel || xWhere !== at) return null; var E = self._explain(xsel, layer); return { nameS: segs(E.name), unit: E.unit || '', hasUnit: !!E.unit, sections: E.sections.map(function (q) { return { label: q.label, textS: segs(q.text) }; }), found: E.found }; };
  var sheetX = X('sheet'), barX = X('bar');
  var f = this._fmt.bind(this), sFmt = function (k, x) { return f(k, x); };
  // ------------------------------------------------------------ the top bar
  var modeChips = this._MODES().map(function (m) { return chip(m, mode === m, function () { self._pickMode(m); }); });
  var layerChips = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) { return chip(q[1], layer === q[0], function () { self.setState({ layer: q[0] }); }); });
  var palettes = this._pals().order.map(function (k) { return { name: k.charAt(0).toUpperCase() + k.slice(1), ground: PL[k].ground, accent: PL[k].accent, ring: pal === k ? 'var(--ink)' : 'transparent', on: pal === k, pick: function () { self.setState({ pal: k }); } }; });
  // the workflows of the viewer (viewer_mock/gen3.py WF); the analysis is the same in every one of them
  var WF = [['infer', 'Infer from a recording'], ['quick', 'Preprocess and infer'], ['full', 'Full pipeline, with training'], ['diag', 'Diagnose a model'], ['prepro', 'Preprocess a recording']];
  var wf = WF.filter(function (q) { return q[0] === s.wf; })[0] || WF[0];
  var wfItems = WF.map(function (q) { return chip(q[1], q[0] === wf[0], function () { self.setState({ wf: q[0], wfOpen: false }); }); });
  // ------------------------------------------------------------ the rail and the sheet
  var RAIL = [['meta', 'Metadata', 'M3 4h12M3 9h12M3 14h8'], ['state', 'State', 'M4 9a3 3 0 1 0 6 0a3 3 0 1 0-6 0M10 9h4M14 6v6'], ['settings', 'Settings', 'M3 5h12M3 13h12M6 3v4M12 11v4'], ['arrange', 'Arrangement', 'M2 3h6v5H2zM10 3h6v5h-6zM2 10h6v5H2zM10 10h6v5h-6z'], ['tours', 'Tutorials', 'M9 2a7 7 0 1 0 0.01 0M7 7a2 2 0 1 1 2.5 2c-.5.3-.5.8-.5 1.5M9 13v.5']];
  var rail = {}; RAIL.forEach(function (q) { rail[q[0]] = { label: q[1], path: q[2], on: page === q[0], go: function () { self._togglePage(q[0]); }, bg: page === q[0] ? 'var(--sel)' : 'transparent' }; });
  var pageTitle = page ? RAIL.filter(function (q) { return q[0] === page; })[0][1] : '';
  var sheetW = page === 'meta' || page === 'state' ? 460 : 360;
  // ------------------------------------------------------------ provenance
  var CA = this._cache(), J = this._jobs();
  var prov = function (slot, key) { if (J[slot]) return { text: 'computing', title: J[slot].label + ' · simulated wait (illustrative)', busy: true };
    var e = key ? CA[slot][key] : null; if (!e) return { text: '—', title: '', busy: false };
    return e.kind === 'read' ? { text: 'saved results', title: 'read from the saved results · ' + e.at, busy: false } : { text: 'computed now', title: 'computed now · saved ' + e.at, busy: false }; };
  var sk = this._statsKey(sp, th), mo = this._mapOpts();
  var trainsProv = { text: 'saved results', title: 'spike trains read from the saved results · 2026-11-29 10:12 (detected in the workbench)', busy: false };
  var provOf = { probe: trainsProv, raster: trainsProv, map: mo.mode === 'interp' && !J.stats ? prov('map', this._mapKey()) : prov('stats', sk), well: prov('stats', sk), train: prov('stats', sk), bursts: prov('stats', sk), summary: prov('stats', sk),
    trace: prov('trace', this._traceKey()), isi: prov('isi', this._isiKey()) };
  // ------------------------------------------------------------ the panels: where each is, its header, its "more"
  var geo = this._geo().rects, placed = this._placed(), ex = this._expand(), hv = s.hover || null;
  var slotP = { map: mo.mode === 'interp' ? 'map' : 'stats', well: 'stats', train: 'stats', bursts: 'stats', summary: 'stats', raster: 'stats', trace: 'trace', isi: 'isi', probe: 'stats' };
  var pn = {};
  this._panelIds().forEach(function (p) { var g = placed[p], on = ex ? ex === p : !!g, pv = provOf[p];
    pn[p] = { on: on, title: PNL.panels[p].title, col: ex === p ? '1 / span 4' : g ? (g.c0 + 1) + ' / span ' + g.cs : '1', row: ex === p ? '1 / span 2' : g ? (g.r0 + 1) + ' / span ' + g.rs : '1',
      prov: pv.text, provTitle: pv.title, moreOn: s.more === p && on, more: function () { self._toggleMore(p); }, expanded: ex === p, expand: function () { self.setState({ expand: ex === p ? null : p, more: null }); },
      expandLabel: ex === p ? 'Restore the arrangement' : 'Expand ' + PNL.panels[p].title, expandIcon: ex === p ? 'M6 2v4H2M12 2v4h4M6 16v-4H2M12 16v-4h4' : 'M2 6V2h4M16 6V2h-4M2 12v4h4M16 12v4h-4',
      hasHover: !!(hv && hv.panel === p), hoverText: hv && hv.panel === p ? hv.text : '', hoverX: hv ? Math.max(4, hv.x + 12) : 0, hoverY: hv ? Math.max(4, hv.y + 10) : 0,
      x: X(p), hasX: !!X(p), recompute: function () { self._recompute(slotP[p]); }, setMark: self._cvRef('mark_' + p) }; });
  // ------------------------------------------------------------ the probe panel
  var nHand = excl.length, nBelow = C.R.ids.filter(function (e) { return st[e] === 'below'; }).length, nAbove = C.R.ids.filter(function (e) { return st[e] === 'above'; }).length;
  var legend = [['ok', 'analysed', an.length], ['hand', 'excluded', nHand], ['below', 'below threshold', nBelow], ['above', 'above threshold', nAbove]].filter(function (q) { return q[0] === 'ok' || q[2] > 0 || q[0] === 'hand'; })
    .map(function (q) { return { label: q[1], count: String(q[2]), svg: { ok: 'M3 7a4 4 0 1 0 8 0a4 4 0 1 0-8 0', hand: 'M3 3L11 11M11 3L3 11', below: 'M2 2H12V12H2z', above: 'M7 2L12 12H2z' }[q[0]],
      dash: q[0] === 'below' ? '2 2' : '', col: q[0] === 'ok' ? 'var(--line)' : q[0] === 'below' ? 'var(--muted)' : 'var(--flag)', fill: q[0] === 'ok' ? 'var(--line)' : 'none' }; });
  var PV = this._PV();
  // ------------------------------------------------------------ the map panel
  var statList = this._STATS().filter(function (d) { return d[5] <= li; }).map(function (d) { return Object.assign(chip(d[2], mo.stat === d[0], function () { self.setState({ mapStat: d[0] }); }), { info: ib(d[1], 'map') }); });
  var propStats = prop ? this._PROPOSED_STATS().map(function (d) { return { label: d[2], tag: 'proposed · raw voltage only', info: ib(d[1], 'map') }; }) : [];
  var sd = this._statDef(mo.stat), rg = SL ? this._range(SL, mo.stat) : { lo: 0, hi: 1, fixed: false, dlo: 0, dhi: 1 }, PLc = PL[pal], ramp = PLc[sd[4]];
  var scaleBg = 'linear-gradient(90deg, ' + ramp.join(', ') + ')';
  var mapModes = [['cells', 'Per electrode'], ['interp', 'Interpolated']].map(function (q) { return chip(q[1], mo.mode === q[0], function () { self.setState({ mapMode: q[0] }); }); });
  var smoothChips = [0, 30, 60, 120].map(function (u) { return chip(u ? u + ' µm' : 'none', mo.smooth === u, function () { self.setState({ mapSmooth: u }); }, mo.mode !== 'interp'); });
  var rangeChips = [['data', 'The data’s own'], ['fixed', 'Fixed']].map(function (q) { return chip(q[1], mo.range === q[0], function () {
    if (q[0] === 'fixed') self.setState({ mapRange: 'fixed', mapLo: typeof s.mapLo === 'number' ? s.mapLo : Math.floor(rg.dlo * 100) / 100, mapHi: typeof s.mapHi === 'number' ? s.mapHi : Math.ceil(rg.dhi * 100) / 100 }); else self.setState({ mapRange: 'data' }); }); });
  var holesN = C.R.ids.filter(function (e) { return st[e] !== 'ok' || (SL && SL[e][mo.stat] === null); }).length;
  // ------------------------------------------------------------ the whole well
  var Wl = SL ? C.wellOf(an.map(function (e) { return SL[e][mo.stat]; }), 20) : null;
  var wellLine = Wl && Wl.n ? 'median ' + sFmt(mo.stat, Wl.med) + ' · quartiles ' + sFmt(mo.stat, Wl.q1) + '–' + sFmt(mo.stat, Wl.q3) : '—';
  var wellCount = Wl ? 'defined on ' + Wl.n + ' of ' + an.length : '';
  // ------------------------------------------------------------ the bursts panel
  var scope = this._scope(), bl = [], perEl = [];
  if (SL) { scope.forEach(function (e) { SL[e].bursts.forEach(function (b) { bl.push(b); }); perEl.push({ e: String(e), count: String(SL[e].bcount), rate: sFmt('brate', SL[e].brate), share: sFmt('bshare', SL[e].bshare) }); });
    bl.sort(function (a, b) { return a.start - b.start || a.e - b.e; }); }
  var BMAX = 120, burstRows = bl.slice(0, BMAX).map(function (b) { return { e: String(b.e), start: b.start.toFixed(3), dur: sFmt('dur', b.duration), size: String(b.size),
    go: function () { var V = C.view.norm(sp, { z: Math.log2((sp[1] - sp[0]) / Math.max(C.MIN_WIN_S, b.duration + 1)), v0: b.start - 0.5 }); self.setState({ focus: b.e, win: V }); } }; });
  var bView = s.burstView === 'electrode' ? 'electrode' : 'list';
  var bViewChips = [['list', 'The bursts'], ['electrode', 'Per electrode']].map(function (q) { return chip(q[1], bView === q[0], function () { self.setState({ burstView: q[0] }); }); });
  // ------------------------------------------------------------ the summary of the current analysis
  var sumRows = [], one = mode === 'Electrode';
  var addOne = function (k, id, label, unit) { var x = SL && focus !== undefined ? SL[focus][k] : null; sumRows.push({ label: label, v: sFmt(k, x), unit: unit, info: ib(id, 'bar') }); };
  var addMany = function (k, id, label, unit, vals) { var W = C.wellOf(vals, 20); sumRows.push({ label: label, v: W.n ? sFmt(k, W.med) + ' (' + sFmt(k, W.q1) + '–' + sFmt(k, W.q3) + ')' : '—', unit: unit + (W.n ? ' · n ' + W.n : ''), info: ib(id, 'bar') }); };
  var KEYS = { Electrode: ['count', 'rate', 'cv', 'misi', 'bcount', 'brate', 'bshare'], Culture: ['rate', 'cv', 'misi', 'brate', 'bshare'], Spikes: ['count', 'rate', 'cv', 'misi'], Bursts: ['bcount', 'brate', 'bshare'] }[mode];
  KEYS.forEach(function (k) { var d = self._statDef(k); if (d[5] > li) return; if (one) addOne(k, d[1], d[2], d[3]); else if (SL) addMany(k, d[1], d[2], d[3], scope.map(function (e) { return SL[e][k]; })); else sumRows.push({ label: d[2], v: '…', unit: d[3], info: ib(d[1], 'bar') }); });
  if (mode === 'Bursts' && SL && li >= 1) { var durs = bl.map(function (b) { return b.duration; }), sizes = bl.map(function (b) { return b.size; });
    addMany('dur', 'burst_duration_s', 'Burst duration', 's', durs); addMany('size', 'burst_size_spikes', 'Spikes per burst', 'spikes', sizes); }
  var sumScope = one ? 'electrode ' + focus + (st[focus] !== 'ok' ? ' · ' + this._holeWord(st[focus]) : '') : (sel.filter(function (e) { return st[e] === 'ok'; }).length ? scope.length + ' selected electrodes' : scope.length + ' analysed electrodes') + ' · median (quartiles)';
  // ------------------------------------------------------------ the ISI, raster, trace, train options
  var I = this._isi(), iu = this._isiUnits();
  var rOrder = s.rOrder === 'position' ? 'position' : 'id', rSel = s.rSel === 'selected' ? 'selected' : 'all';
  var orderChips = [['id', 'By electrode id'], ['position', 'By position']].map(function (q) { return chip(q[1], rOrder === q[0], function () { self.setState({ rOrder: q[0] }); }); });
  var rselChips = [['all', 'All analysed'], ['selected', 'Selected']].map(function (q) { return chip(q[1], rSel === q[0], function () { self.setState({ rSel: q[0] }); }); });
  var units = this._rasterUnits(), w = this._win(), zT = C.view.zoomOf(sp, this._V());
  var winText = (function () { var L = w[1] - w[0], d = L < 0.05 ? 4 : L < 1 ? 3 : 2; return w[0].toFixed(d) + '–' + w[1].toFixed(d) + ' s · ×' + (zT < 10 ? zT.toFixed(1) : zT.toFixed(0)); })();
  // ------------------------------------------------------------ the settings page
  var draft = Object.assign({}, th, s.thDraft || {}), probs = C.burstProblems(draft), thEdit = li >= 1;
  var BUR = [['a', 'burst_max_begin_isi_s', 'Largest interval to start', 's', 0.01], ['b', 'burst_max_end_isi_s', 'Largest interval inside', 's', 0.01], ['g', 'burst_min_ibi_s', 'Smallest gap between bursts', 's', 0.01],
    ['dmin', 'burst_min_duration_s', 'Smallest duration', 's', 0.005], ['m', 'burst_min_spikes', 'Fewest spikes', 'spikes', 1]];
  var burstSet = BUR.map(function (q) { var v = draft[q[0]]; return { label: q[2], sym: { a: 'a', b: 'b', g: 'g', dmin: 'D_min', m: 'm' }[q[0]], value: isFinite(v) ? String(v) : '', text: isFinite(v) ? String(v) : '—', unit: q[3], step: String(q[4]),
    set: function (e) { self._setTh(q[0], e.target.value); }, info: ib(q[1]), isDefault: v === C.BURST_DEFAULT[q[0]] }; });
  var srcK = this._source(), synthName = (N.presets && N.presets.synth) || 'Synthetic tutorial data';
  var sourceChips = [['illustrative', 'Illustrative recording'], ['synth', synthName]].map(function (q) { return chip(q[1], srcK === q[0], function () { self.setState({ source: q[0] }); }); });
  // ------------------------------------------------------------ the metadata page: what SpikeInterface returns
  var MD = C.R && this._meta(), q = String(s.metaQ || '').toLowerCase(), match = function (k) { return !q || String(k).toLowerCase().indexOf(q) >= 0; };
  var metaGroups = MD.map(function (g) { var rows = g.rows.filter(function (r) { return match(r.k); }), cols = g.cols ? g.cols.filter(function (c, j) { return j === 0 || match(c); }) : null;
    var tab = cols ? { head: cols.map(function (c) { return { label: c }; }), rows: g.table.map(function (r) { return { cells: cols.map(function (c) { return { v: r[c] }; }) }; }) } : null;
    return { title: g.title, info: ib(g.id), rows: rows, hasRows: rows.length > 0, hasTable: !!tab && cols.length > 1, table: tab || { head: [], rows: [] }, on: rows.length > 0 || (!!tab && cols.length > 1) }; }).filter(function (g) { return g.on; });
  // ------------------------------------------------------------ the state page
  // the chain in the LIST form the library accepts (contract C4: [{name, params}], innermost first), exactly as
  // an_build.py verified it (get_preprocessing_list_from_file on the dump, rebuilt by apply_preprocessing_pipeline);
  // is_filtered: the annotation of the recording each step returns (read with get_parent())
  var D0 = this._data(), chain = D0.state.steps.map(function (c, i) { var bp = c.name === 'bandpass_filter', cr = c.name === 'common_reference', after = D0.state.chain[i + 1];
    return { n: String(i + 1), cls: c.name, filt: 'is_filtered ' + (after ? after.is_filtered : ''), tag: prop && (bp || cr) ? 'proposed for the tool' : '', hasTag: prop && (bp || cr),
      info: bp ? ib('raw_bandpass_hz') : cr ? ib('raw_reference') : ib('state_chain'), kw: c.params.map(function (q) { return { k: q[0], v: q[1] }; }) }; });
  var chainInput = D0.state.chain[0].class + ' · is_filtered ' + D0.state.chain[0].is_filtered;
  var bandText = D0.band_hz[0] + '–' + D0.band_hz[1] + ' Hz · order ' + D0.filter_order;
  var det = D0.detection, stepsRows = [
    { step: 'Detection', what: 'by_channel · ' + det.peak_sign + ' · ' + det.detect_threshold + ' × noise · ' + det.exclude_sweep_ms + ' ms', where: 'whole recording', saved: 'saved · 2026-11-29 10:12', info: ib('detect_threshold') },
    { step: 'Spike trains', what: C.R.ids.length + ' electrodes · ' + C.R.ids.reduce(function (t, e) { return t + C.R.spikes[e].length; }, 0) + ' spikes', where: 'whole recording', saved: 'saved · 2026-11-29 10:12', info: ib('selected_recording') },
    { step: 'Exclusion', what: nHand + ' by hand · ' + nBelow + ' below ' + C.THETA + ' Hz · ' + nAbove + ' above', where: 'whole recording', saved: nHand ? 'changed here · not saved' : 'none by hand', info: ib('excluded_electrodes') },
    { step: 'Regions', what: 'not used by the analysis', where: '—', saved: '—', info: ib('mfr_threshold_hz') },
    { step: 'Binning and smoothing', what: 'the pooled trace · Δt ' + (C.W_SIZE * 1000) + ' ms · σ ' + (C.GAUSS_W * 1000) + ' ms', where: 'the raster’s electrodes', saved: provOf.trace.title || '—', info: ib('gaussian_window_s') },
    { step: 'Windows', what: 'not used by the analysis', where: '—', saved: '—', info: ib('recording_span') }];
  // ------------------------------------------------------------ the arrangement page
  var zones = this._zones(), az = s.azone || null, preset = this._preset();
  var zoneCells = C.ZONES.map(function (z) { var p = zones[z]; return { z: z, label: p ? PNL.panels[p].title : 'empty', has: !!p, on: az === z, bg: az === z ? 'var(--sel)' : 'transparent',
    pick: function () { self.setState({ azone: az === z ? null : z }); }, clear: function () { self._setZones(C.assign(zones, z, null)); }, aria: 'Empty zone ' + z.slice(1), name: 'Zone ' + z.slice(1) + ', ' + (p ? PNL.panels[p].title : 'empty') }; });
  var panelList = this._panelIds().map(function (p) { var where = C.ZONES.filter(function (z) { return zones[z] === p; })[0];
    return Object.assign(chip(PNL.panels[p].title + (where ? ' · ' + where.slice(1) : ''), !!where, function () { if (az) { self._setZones(C.assign(zones, az, p)); self.setState({ azone: null }); } }, !az), { p: p }); });
  var presetChips = this._MODES().map(function (m) { return chip(m, preset === m, function () { self.setState({ preset: m, expand: null }); }); }).concat([chip('My arrangement', preset === 'mine', function () { self.setState({ preset: 'mine', expand: null }); }, !s.zones)]);
  var arrJson = JSON.stringify({ layout: 'analysis', preset: preset === 'mine' ? null : preset, zones: zones }, null, 1);
  // ------------------------------------------------------------ the status bar
  var jobsNow = Object.keys(J).map(function (k) { return J[k].label; });
  var stateChips = [['band-pass', 'BandpassFilterRecording'], ['reference', 'CommonReferenceRecording'], ['detection', null], ['exclusion', null]].map(function (q) {
    return { label: q[0] === 'exclusion' ? 'exclusion ' + (nHand + nBelow + nAbove) : q[0] === 'band-pass' ? 'band-pass ' + bandText : q[0], go: function () { self.setState({ page: 'state', more: null }); } }; });
  // ------------------------------------------------------------ the tutorials
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow());
  var tourItems = TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps, start: function () { self.setState({ tour: { id: t.id, i: 0 }, page: null, ring: null }); } }; });
  var ring = tv.on && s.ring && s.ring.key === (tst.id + ':' + tst.i) ? s.ring : null, slot = this._coachSlot(ring), stepNow = tv.on ? TR.step(TT, tst) : null;
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  var spanText = sp[0].toFixed(2) + '–' + sp[1].toFixed(2) + ' s';
  return {
    setRoot: this._rootCb, pal: pal, layerName: ['Guided', 'Standard', 'Expert', 'Author'][li], isExpert: li >= 2, isStd: li >= 1, isGuided: li === 0, isAuthor: li === 3,
    // top bar
    modeChips: modeChips, modeInfo: ib('analysis_mode', 'bar'), layerChips: layerChips, palettes: palettes,
    wfLabel: wf[1], wfOpen: !!s.wfOpen, toggleWf: function () { self.setState({ wfOpen: !s.wfOpen }); }, wfItems: wfItems, wfInfo: ib('workflow_kind', 'bar'),
    wfNote: 'The analysis is the same in every workflow: it reads the preprocessed recording.',
    linkHover: 'Open the preprocessing workbench. In the application the recording, the span, the selection and the exclusions travel with you; in this prototype each screen starts from the same seeded recording, so the selection is not carried over.',
    explOn: explOn, explLabel: 'Explanations', toggleExpl: function () { self.setState({ explOn: !explOn }); }, explKnob: explOn ? '18px' : '2px', explTrack: explOn ? 'var(--accent)' : 'var(--line)',
    paused: !!s.paused, pauseLabel: s.paused ? 'Resume motion' : 'Pause motion', togglePause: function () { self.setState({ paused: !s.paused }); },
    tourItems: tourItems, tourDataS: segs(TT.data || ''),
    tourOn: tv.on, tTitle: this._plain(tv.title), tCount: tv.on ? 'Step ' + tv.count : '', tStepTitle: tv.stepTitle, tTextS: segs(tv.text),
    tHasAction: tv.hasAction, tWaiting: tv.waiting, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast, tCanBack: tv.on && !tv.isFirst,
    tDo: function () { var a = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a) a(); },
    tNext: function () { self.setState({ tour: TR.next(TT, tst), ring: null }); }, tBack: function () { self.setState({ tour: TR.prev(TT, tst), ring: null }); },
    tEnd: function () { self.setState({ tour: null, ring: null }); },
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0, coachX: slot.x, coachY: slot.y, coachW: slot.w, coachH: slot.h,
    // body
    bodyCols: page ? '52px ' + sheetW + 'px minmax(0, 1fr)' : '52px minmax(0, 1fr)', rail: rail, sheetOn: !!page, pageTitle: pageTitle, closePage: function () { self.setState({ page: null }); },
    isMeta: page === 'meta', isState: page === 'state', isSettings: page === 'settings', isArrange: page === 'arrange', isTours: page === 'tours',
    sheetX: sheetX || { nameS: [], unit: '', hasUnit: false, sections: [] }, hasSheetX: !!sheetX, barX: barX || { nameS: [], unit: '', hasUnit: false, sections: [] }, hasBarX: !!barX, xClose: function () { self.setState({ xsel: null }); },
    pn: pn, setCv: { probe: this._cvRef('probe'), map: this._cvRef('map'), well: this._cvRef('well'), train: this._cvRef('train'), raster: this._cvRef('raster'), trace: this._cvRef('trace'), isi: this._cvRef('isi'), status: this._cvRef('mark_status') },
    // probe
    legend: legend, selAll: function () { self.setState({ sel: C.sel.all(), lastOp: 'all' }); }, selNone: function () { self.setState({ sel: [], lastOp: 'none' }); }, selInvert: function () { self.setState({ sel: C.sel.invert(self._sel()), lastOp: 'invert' }); },
    selCount: sel.length + ' of ' + C.R.ids.length + ' selected', exclude: function () { self._exclude(self._sel()); }, include: function () { self._include(self._sel()); }, includeAll: function () { self._include(self._excl()); },
    excludeDis: !sel.length, exclCount: nHand + ' excluded by hand', exclInfo: ib('excluded_electrodes', 'probe'), idsChips: [chip('Ids off', !s.probeIds, function () { self.setState({ probeIds: false }); }), chip('Ids on', !!s.probeIds, function () { self.setState({ probeIds: true }); })],
    pZoomIn: function () { self._pZoom(C.BUTTON_STEP); }, pZoomOut: function () { self._pZoom(1 / C.BUTTON_STEP); }, pFit: function () { self._pFit(); }, pZoomText: '×' + PV.k.toFixed(1), pFitOn: PV.k === 1, pZoomMaxOn: PV.k >= C.PROBE_MAX_ZOOM,
    thetaText: C.THETA + ' Hz', maxText: C.MAXHZ === null ? 'off' : C.MAXHZ + ' Hz', thetaInfo: ib('mfr_threshold_hz', 'probe'), maxInfo: ib('mfr_max_hz', 'probe'), gridText: C.GW + ' per row · ' + C.P + ' × ' + C.P + ' drawn', pitchText: C.PITCH + ' µm',
    gridInfo: ib('grid_width', 'probe'), pitchInfo: ib('pitch_um', 'probe'),
    probeAria: 'The probe: ' + C.R.ids.length + ' electrodes on a grid of ' + C.PITCH + ' µm pitch, row 0 at the bottom. Click selects, shift-click adds, drag selects a rectangle; arrows move the focus, space toggles, the wheel and plus and minus zoom, 0 fits.',
    // map
    statList: statList, propStats: propStats, hasProp: propStats.length > 0, statName: sd[2], statUnit: sd[3], statInfo: ib('map_statistic', 'map'), mapModes: mapModes, modeInfoMap: ib('map_mode', 'map'),
    smoothChips: smoothChips, smoothInfo: ib('map_smooth_um', 'map'), rangeChips: rangeChips, rangeInfo: ib('map_color_range', 'map'), isFixed: mo.range === 'fixed',
    mapLo: String(typeof s.mapLo === 'number' ? s.mapLo : ''), mapHi: String(typeof s.mapHi === 'number' ? s.mapHi : ''),
    setMapLo: function (e) { var v = Number(e.target.value); if (isFinite(v)) self.setState({ mapLo: v }); }, setMapHi: function (e) { var v = Number(e.target.value); if (isFinite(v)) self.setState({ mapHi: v }); },
    scaleBg: scaleBg, scaleLo: SL ? sFmt(mo.stat, rg.lo) : '…', scaleHi: SL ? sFmt(mo.stat, rg.hi) : '…', scaleUnit: sd[3], scaleFixed: rg.fixed ? 'fixed' : 'data', holesText: SL ? holesN + ' holes' : '…',
    mapAria: 'Map of ' + sd[2] + ' on the probe, ' + (mo.mode === 'interp' ? 'interpolated' : 'per electrode') + '; holes are left blank.',
    // well
    wellLine: wellLine, wellCount: wellCount, wellInfo: ib('stat_well_summary', 'well'), wellStatInfo: ib('map_statistic', 'well'), wellStats: statList.map(function (c) { return { label: c.label, on: c.on, pick: c.pick, bg: c.bg, fg: c.fg, bd: c.bd }; }),
    // train
    trainTitle: focus !== undefined && focus !== null ? 'electrode ' + focus : '—', trainPrev: function () { var i = an.indexOf(focus); self.setState({ focus: an[(i - 1 + an.length) % an.length] }); },
    trainNext: function () { var i = an.indexOf(focus); self.setState({ focus: an[(i + 1) % an.length] }); }, trainBChips: [chip('Bursts shown', s.trainBursts !== false, function () { self.setState({ trainBursts: true }); }), chip('Hidden', s.trainBursts === false, function () { self.setState({ trainBursts: false }); })],
    trainStats: SL && focus !== undefined ? SL[focus].count + ' spikes · ' + SL[focus].bcount + ' bursts' : '…',
    // raster and the time view
    orderChips: orderChips, rselChips: rselChips, orderInfo: ib('raster_order', 'raster'), rselInfo: ib('raster_selection', 'raster'), orderInfoS: ib('raster_order'), rselInfoS: ib('raster_selection'), thetaInfoS: ib('mfr_threshold_hz'), maxInfoS: ib('mfr_max_hz'), rasterBChips: [chip('Bursts shown', s.rasterBursts !== false, function () { self.setState({ rasterBursts: true }); }), chip('Hidden', s.rasterBursts === false, function () { self.setState({ rasterBursts: false }); })],
    rasterCount: units.length + ' electrodes', libOrder: 'sort_by_depth', libSel: 'unit_ids', libRange: 'time_range', winText: winText,
    zoomIn: function () { self._zoom(C.BUTTON_STEP); }, zoomOut: function () { self._zoom(1 / C.BUTTON_STEP); }, scrollL: function () { self._scroll(-0.5); }, scrollR: function () { self._scroll(0.5); }, fitT: function () { self._fitT(); },
    tFitOn: zT === 1, tMinOn: w[1] - w[0] <= C.MIN_WIN_S + 1e-9, orderSame: 'ids are row-major here: both orders coincide',
    rasterAria: 'Raster of ' + units.length + ' electrodes, one row each, the first at the bottom, from ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. The wheel zooms, drag pans, double-click fits; click a row to select its electrode.',
    timeAria: 'From ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. The wheel zooms around the pointer, shift and the wheel pans, drag pans, double-click fits.',
    // trace
    traceUnit: 'spikes / bin / electrode', traceDt: (C.W_SIZE * 1000) + ' ms', traceSigma: (C.GAUSS_W * 1000) + ' ms', wInfo: ib('w_size_s', 'trace'), gInfo: ib('gaussian_window_s', 'trace'), traceOf: units.length + ' electrodes',
    // isi
    isiW: String(I.window_ms), isiB: String(I.bin_ms), setIsiW: function (e) { self._setIsi('window_ms', e.target.value); }, setIsiB: function (e) { self._setIsi('bin_ms', e.target.value); },
    isiWInfo: ib('isi_window_ms', 'isi'), isiBInfo: ib('isi_bin_ms', 'isi'), isiWSInfo: ib('isi_window_ms'), isiBSInfo: ib('isi_bin_ms'), libW: 'window_ms', libB: 'bin_ms',
    isiOf: iu.length > 4 ? '4 of ' + iu.length + ' electrodes' : iu.length + (iu.length === 1 ? ' electrode' : ' electrodes'),
    // bursts
    bViewChips: bViewChips, isList: bView === 'list', isPerEl: bView === 'electrode', burstRows: burstRows, burstMore: bl.length > BMAX, burstMoreText: (bl.length - BMAX) + ' more', burstNone: !!SL && !bl.length, burstWait: !SL, burstCount: bl.length + ' bursts · ' + scope.length + ' electrodes',
    perEl: perEl.slice(0, 144), durInfo: ib('burst_duration_s', 'bar'), sizeInfo: ib('burst_size_spikes', 'bar'), bcInfo: ib('stat_burst_count', 'bar'), brInfo: ib('stat_burst', 'bar'), bsInfo: ib('stat_burst_spike_fraction', 'bar'),
    notInPackage: 'defined; not yet in the package',
    // summary
    sumRows: sumRows, sumScope: sumScope, copySummary: function () { var t = sumRows.map(function (r) { return r.label + '\t' + r.v + '\t' + r.unit; }).join('\n');
      try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText(t); } catch (e) {} self.setState({ copied: (s.copied || 0) + 1 }); }, copiedText: s.copied ? 'copied' : '',
    // settings page
    sourceChips: sourceChips, srcInfo: ib('source_kind'), isSynth: srcK === 'synth', synthLabel: 'no electrodes · the illustrative recording is shown',
    synthNote: 'The synthetic tutorial data have no electrodes, no probe and no spike detection: their windows come from 100 simulated neurons pooled together. The analysis therefore shows the illustrative recording, made from a fixed seed.',
    recName: C.R.name, recInfo: ib('selected_recording'), recDur: T.toFixed(3) + ' s', recFile: C.R.file,
    spanInfo: ib('recording_span'), t0: String(sp[0]), t1: String(sp[1]), spanMax: String(T), spanText: spanText, spanWhole: function () { self._setSpan(0, T); }, spanIsWhole: !s.span,
    setT0: function (e) { self._setSpan(Number(e.target.value), sp[1]); }, setT1: function (e) { self._setSpan(sp[0], Number(e.target.value)); },
    burstSet: burstSet, thEdit: thEdit, thRo: !thEdit, thProblems: probs.length ? 'not applied: needs ' + probs.join(', ') : '', thBad: probs.length > 0, resetTh: function () { self._resetTh(); }, thIsDefault: !s.th && !s.thDraft,
    workbenchThr: 'the workbench’s', cacheInfo: ib('cache_folder'), cachePath: 'sbitool_cache/' + C.R.name + '/', cacheTag: 'proposed',
    // metadata page
    metaGroups: metaGroups, metaQ: String(s.metaQ || ''), setMetaQ: function (e) { self.setState({ metaQ: String(e.target.value || '') }); }, metaVersion: 'spikeinterface ' + D0.versions.spikeinterface + ' · probeinterface ' + D0.versions.probeinterface,
    metaNone: !metaGroups.length,
    // state page
    chain: chain, chainInput: chainInput, chainInfo: ib('state_chain'), filtInfo: ib('state_is_filtered'), stepsRows: stepsRows, pipeJson: D0.state.pipeline_repr, bandText: bandText, pipeNote: 'Read by apply_preprocessing_pipeline',
    // arrangement page
    zoneCells: zoneCells, zoneTop: zoneCells.slice(0, 4), zoneBottom: zoneCells.slice(4), panelList: panelList, presetChips: presetChips, arrInfo: ib('panel_arrangement'), presetInfo: ib('arrangement_preset'),
    resetArr: function () { self.setState({ preset: mode, zones: null, azone: null, expand: null }); }, arrJson: arrJson, azoneText: az ? 'zone ' + az.slice(1) + ' chosen · pick a panel' : 'choose a zone', keptTag: 'kept for this session (prototype)',
    // status bar
    statusRec: C.R.name + ' · ' + T.toFixed(1) + ' s', statusSpan: 'span ' + spanText, stateChips: stateChips, statusBusy: jobsNow.length > 0, statusJob: jobsNow.length ? jobsNow[0] + (jobsNow.length > 1 ? ' +' + (jobsNow.length - 1) : '') : 'ready',
    illus: 'illustrative recording'
  };
}
_data() { if (!this._DD) this._DD = /*DATA*/; return this._DD; }
// the Metadata page's groups: the keys the library returned, verbatim; the values in JSON
_meta() { if (this._MD) return this._MD; var M = this._data().meta, kv = function (a) { return a.map(function (q) { return { k: q[0], v: q[1] }; }); };
  var ch = M.channels, table = ch.rows.map(function (r) { var o = {}; ch.cols.forEach(function (c, i) { o[c] = r[i]; }); return o; });
  this._MD = [{ id: 'meta_recording', title: 'Recording', rows: kv(M.recording) },
    { id: 'meta_channels', title: 'Channels', rows: kv(ch.calls), cols: ch.cols, table: table },
    { id: 'meta_annotations', title: 'Annotations', rows: kv(M.annotations) },
    { id: 'meta_probe', title: 'Probe', rows: kv(M.probe) },
    { id: 'meta_provenance', title: 'Provenance', rows: kv(M.provenance) }];
  return this._MD; }
}
