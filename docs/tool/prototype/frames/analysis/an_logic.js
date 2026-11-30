class Component extends DCLogic {
// ------------------------------------------------------------------ the inlined sources
// one core per recording (an_core.js over one recording of an_data.json); the current one is _recIdx()'s
_core() { return this._coreAt(this._recIdx()); }
_coreAt(i) { if (!this._C) this._C = {}; if (this._C[i]) return this._C[i];
/*CORE*/
  this._C[i] = analysisCore(this._data().recordings[i]); return this._C[i]; }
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
_MODES() { return ['Culture', 'Spikes', 'Bursts']; }
_mode() { var m = this._s().mode || this.props.mode || 'Culture'; return this._MODES().indexOf(m) >= 0 ? m : 'Culture'; }
_PAGES() { return ['meta', 'state', 'settings', 'params', 'arrange', 'tours']; }
_page() { var s = this._s(), p = s.page !== undefined ? s.page : this.props.page; return this._PAGES().indexOf(p) >= 0 ? p : null; }
// the recordings (D-221 G3): the user's (every recording but the tutorial's) and, while a tour runs, the tutorial's
_recs() { return this._data().recordings.map(function (r, i) { return { i: i, name: r.recording.name }; }); }
_userRecs() { return this._recs().filter(function (r) { return r.name !== 'tutorial'; }); }
_recIdx() { var s = this._s(), all = this._recs(); if (s.tour) return all.filter(function (r) { return r.name === 'tutorial'; })[0].i;
  var u = this._userRecs(), k = typeof s.rec === 'number' ? s.rec : 0; return (u[k] || u[0]).i; }
_recKey() { return this._data().recordings[this._recIdx()].recording.name; }
// the arrangement (G6): a preset of the layout (panels.json, {arrangement, slots}) or the user's own (state keys arr, slots)
_ARRS() { if (!this._AR) this._AR = /*ARRS*/; return this._AR; }
_preset() { var s = this._s(), p = s.preset || this.props.preset || this._mode(), PR = this._panels().presets.analysis; return PR[p] ? p : this._mode(); }
_shape(p) { var q = this._panels().panels[p]; return q ? q.shape || 'free' : 'free'; }
// V1: whatever the route (a preset, a pick, a new arrangement, My arrangement, Reset), a wide panel never sits in a narrow slot
_layoutNow() { var s = this._s(), AR = this._ARRS().arrangements, C = this._core(), sh = this._shape.bind(this);
  if (s.slots && s.arr && AR[s.arr]) return { arr: s.arr, slots: C.fit(s.slots, AR[s.arr], sh), own: true };
  var P = this._panels().presets.analysis[this._preset()]; return { arr: P.arrangement, slots: C.fit(P.slots, AR[P.arrangement], sh), own: false }; }
_views() { return this._panels().presets.analysis[this._preset()].views || {}; }
_T() { return this._core().T_REC; }
_isRaw() { return this._core().KIND === 'voltage'; }
// A3: "Show bursts" -- off by default, on in the Bursts preset; A5: the trace over the raster; A2: Raster or Raw traces
_showBursts() { var s = this._s(); return s.showBursts !== undefined && s.showBursts !== null ? !!s.showBursts : !!this._views().show_bursts; }   // V8: the preset's views
_overlay() { return !!this._s().overlay; }
// R6: the raw traces as lines or a map (state key raw_mode: auto | line | map; auto by SpikeInterface's rule)
_rawPref() { var m = this._s().raw_mode; return m === 'line' || m === 'map' ? m : 'auto'; }
_rawMode(n) { return this._core().rawMode(n, this._rawPref()); }
_rView() { var v = this._s().rView; if (v !== 'raw' && v !== 'raster') v = this._views().raster_view; return v === 'raw' && this._isRaw() ? 'raw' : 'raster'; }
// the span [t0, t1) of every statistic: sbitool/session.py _span (0 <= t0 < t1 <= duration_s; defaults 0, duration_s)
_span() { var s = this._s(), T = this._T(); return s.span && s.span[1] <= T && s.span[0] < s.span[1] ? s.span : [0, T]; }
_th() { var s = this._s(); return s.th ? s.th : this._core().BURST_DEFAULT; }
_isi() { var s = this._s(), D = this._core().ISI_DEFAULT; return { window_ms: typeof s.isiW === 'number' ? s.isiW : D.window_ms, bin_ms: typeof s.isiB === 'number' ? s.isiB : D.bin_ms }; }
_excl() { var C = this._core(); return (this._s().excl || []).filter(function (e) { return !!C.R.coords[e]; }); }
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
// the ISI view: the selected electrodes (up to four) when several are selected, else the picked one
_isiUnits() { var sel = this._sel(), f = this._focus(); if (sel.length > 1) return sel.slice(0, 4); return f !== undefined && f !== null ? [f] : []; }
// ------------------------------------------------------------------ saved results (PROPOSED: sbitool_cache/ beside the recordings)
// The spike trains came from the workbench's detection, saved; the statistics of the whole recording at the default
// thresholds were saved by an earlier session (illustrative dates). Everything computed here is saved and read back.
_SAVED_AT() { return '2026-11-29 16:40'; }
_cache() { var k = this._recKey(); if (!this._CA) this._CA = {}; if (this._CA[k]) return this._CA[k]; var C = this._core(), T = this._T();
  var CA = this._CA[k] = { stats: {}, trace: {}, isi: {}, map: {}, cmp: {} };
  if (k !== 'tutorial') CA.stats[this._statsKey([0, T], C.BURST_DEFAULT)] = { v: C.statistics(0, T, C.BURST_DEFAULT), at: this._SAVED_AT(), kind: 'read' };
  return CA; }
_statsKey(sp, th) { return sp[0] + '|' + sp[1] + '|' + th.a + '|' + th.b + '|' + th.g + '|' + th.dmin + '|' + th.m; }
_traceKey() { return this._rasterUnits().join(','); }
_isiKey() { var I = this._isi(), sp = this._span(); return this._isiUnits().slice(0, 4).join(',') + '|' + sp[0] + '|' + sp[1] + '|' + I.window_ms + '|' + I.bin_ms; }
_mapKey() { var M = this._mapOpts(); return this._statsKey(this._span(), this._th()) + '|' + M.stat + '|' + M.smooth + '|' + this._excl().join(','); }
_jobKey(slot, key) { return this._recKey() + '#' + key; }
_got(kind, key) { var e = this._cache()[kind][key]; return e || null; }
// T6, V7: while the statistics are recomputed, the last values stay (drawn dimmed under the waiting mark) until the new ones arrive
_Sshow() { var S = this._S(), rk = this._recKey(); if (!this._LS) this._LS = {}; if (S) { this._LS[rk] = S; return S; } return this._busy('stats') && this._LS[rk] ? this._LS[rk] : null; }
_S() { var e = this._got('stats', this._statsKey(this._span(), this._th())); return e ? e.v : null; }
_stamp() { var d = new Date(this._host().now()), p = function (x) { return (x < 10 ? '0' : '') + x; };
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); }
// ------------------------------------------------------------------ the computations that take time (D-207)
// One job per slot (stats, trace, isi, map); a newer request on a slot replaces the older one, which never lands.
// The wait is simulated: a seeded delay that grows with the request's size (an_core delay), labelled so.
_jobs() { if (!this._J) this._J = {}; return this._J; }
_request(slot, key, op, size, seed, f, label) {
  var self = this, H = this._host(), CA = this._cache(), id = (this._seq = (this._seq || 0) + 1);
  this._jobs()[slot] = { id: id, key: key, jk: this._recKey() + '#' + key, start: H.now(), min: this._core().delay(op, size, seed), f: f, label: label,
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
  var rk = this._recKey(), want = function (slot, key, op, size, seed, f, label) { var jk = rk + '#' + key; if (self._got(slot, key)) { if (J[slot] && J[slot].jk !== jk) delete J[slot]; return; }
    if (J[slot] && J[slot].jk === jk) return; self._request(slot, key, op, size, seed, f, label); };
  want('stats', this._statsKey(sp, th), 'stats', C.R.ids.reduce(function (t, e) { return t + C.R.spikes[e].length; }, 0), 7 + Math.round(sp[0] * 10) + 3 * Math.round(sp[1] * 10) + Math.round(th.a * 1000),
    function () { return C.statistics(sp[0], sp[1], th); }, 'Computing the statistics and the bursts');
  if (this._cmpOn() && this._shown('stats')) this._cmpNames().forEach(function (n) { if (n === rk) return; var key = self._cmpKey(n), R2 = self._statsRows(n), C2 = R2.C, sp2 = R2.span; if (!sp2) return;
    want('cmp', key, 'stats', C2.R.ids.reduce(function (t, e) { return t + C2.R.spikes[e].length; }, 0), 17 + Math.round(th.a * 1000), function () { return C2.statistics(sp2[0], sp2[1], th); }, 'Computing'); });
  var units = this._rasterUnits();
  if (this._shown('trace') || (this._overlay() && this._shown('raster'))) want('trace', this._traceKey(), 'trace', units.length, units.length + 11, function () { return C.pooled(units); }, 'Computing the pooled trace');
  var iu = this._isiUnits(), I = this._isi();
  if (this._shown('isi') && iu.length) want('isi', this._isiKey(), 'isi', iu.length, iu.length * 13 + Math.round(I.bin_ms * 10), function () { return iu.map(function (e) { return { e: e, H: C.isiHist(e, sp[0], sp[1], I.window_ms, I.bin_ms) }; }); }, 'Computing the ISI distribution');
  var S = this._S();
  if (S && mo.mode === 'interp' && (this._shown('map'))) { var vals = this._mapVals(S, mo.stat), sm = mo.smooth;
    want('map', this._mapKey(), 'map', sm * 40, 5 + sm, function () { return C.mapField(vals, sm); }, 'Interpolating the map'); }
}
_sync() { this._need(); }
componentDidMount() { var self = this;
  if (typeof document !== 'undefined' && document.addEventListener && !this._vis) { this._vis = function () { self._hidden = !!document.hidden; if (self._hidden && self._raf) { self._host().caf(self._raf); self._raf = null; } else self._loop(); };
    document.addEventListener('visibilitychange', this._vis); }
  this._sync(); this._redraw(); }
componentDidUpdate() { this._sync(); this._measure(); this._redraw(); this._loop(); this._recentre(); }
// the centre's size after a render (a sheet opened or closed, the window resized): re-lay the panels out when it changed
_recentre() { var b = this._centreBox(), o = this._lastBox; if (!o || o[0] !== b[0] || o[1] !== b[1]) { this._lastBox = b; if (o) this.setState({ cv: (this._s().cv || 0) + 1 }); } }
componentWillUnmount() { var H = this._host(); if (this._tm) { H.clearTimeout(this._tm); this._tm = null; } if (this._raf) { H.caf(this._raf); this._raf = null; }
  this._J = {}; Object.keys(this._cv()).forEach(function (k) { this._detach(k); }, this);
  if (this._vis && typeof document !== 'undefined') { document.removeEventListener('visibilitychange', this._vis); this._vis = null; } this._rootOff(); }
// ------------------------------------------------------------------ which panels are on screen, and where
// The arrangement laid out in the centre (an_core layoutPanels, G6, G7): the centre's size is measured (1388 x 818,
// the centre of a 1440 x 900 screen, until it is; minus its padding of 8 px); a panel expanded takes it all.
_centreBox() { var el = this._centreEl, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : null;
  return r && r.width > 50 && r.height > 50 ? [Math.round(r.width) - 18, Math.round(r.height) - 18] : [1370, 800]; }
// G7: the height a panel needs at a width w: the probe and the map keep the probe's (square) aspect -- header 38,
// drawing w - 2, foot 28; the other panels fill their slot
_needH(p, w) { var LH = this._legendH(w); return p === 'probe' ? 38 + (w - 2) + LH + 2 : p === 'map' ? 38 + (w - 2) + this._footH(w) + LH + 2 : null; }
// R2a: the map's foot wraps (the statistic's name on its own line above the scale when they do not fit); its height
// counts its lines -- the same generous estimate as the legend: the name at 6.2 px a character, the two ends of the
// scale as seven monospace characters each (6.8 px), the ramp 72 px, the unit, the count of removed electrodes
_footItems() { var d = this._statDef(this._mapOpts().stat), unit = d[3] === 'share' ? '' : d[3];
  return function (w) { var sc = w - 2 <= 200 ? 36 : 72; return [d[2].length * 6.2, 7 * 6.8, sc, (8 + unit.length) * 6.8, 11 * 6.8]; }; }
_pack(widths, room, gap) { var lines = 1, x = 0; widths.forEach(function (iw) { if (x > 0 && x + gap + iw > room) { lines++; x = iw; } else x += (x > 0 ? gap : 0) + iw; }); return lines; }
_footLines(w) { return this._pack(this._footItems()(w), Math.max(40, w - 2 - 20), 8); }
_footH(w) { var n = this._footLines(w); return n === 1 ? 28 : 10 + 18 * n + 2 * (n - 1); }
// R2: the status legend wraps, never cut; its height counts its lines (an estimate of the text's width, generous:
// 6.2 px a character at 11.5 px, the mark 12 px and the gaps)
_legendLabels() { var C = this._core(), st = this._status(), cnt = { ok: 0, hand: 0, below: 0, above: 0 }; C.R.ids.forEach(function (e) { cnt[st[e]]++; });
  return [['ok', 'analysed'], ['hand', 'excluded'], ['below', 'below threshold']].concat(C.MAXHZ !== null ? [['above', 'above threshold']] : []).map(function (q) { return cnt[q[0]] + ' ' + q[1]; }); }
_legendLines(w) { var room = Math.max(40, w - 2 - 20), lines = 1, x = 0; this._legendLabels().forEach(function (t) { var iw = 16 + t.length * 6.2; if (x > 0 && x + 12 + iw > room) { lines++; x = iw; } else x += (x > 0 ? 12 : 0) + iw; }); return lines; }
_legendH(w) { var n = this._legendLines(w); return n === 1 ? 28 : 10 + 18 * n + 2 * (n - 1); }
_geo() { var L = this._layoutNow(), A = this._ARRS().arrangements[L.arr], b = this._centreBox(), self = this;
  return { arr: L.arr, A: A, slots: L.slots, own: L.own, rects: this._core().layoutPanels(A, L.slots, b[0], b[1], 6, function (p, w) { return self._needH(p, w); }), W: b[0], H: b[1] }; }
_placed() { var g = this._geo().rects, o = {}; Object.keys(g).forEach(function (z) { if (g[z].panel) o[g[z].panel] = g[z]; }); return o; }
_expand() { var x = this._s().expand; return x && this._placed()[x] ? x : null; }
_shown(p) { var x = this._expand(); return x ? x === p : !!this._placed()[p]; }
// A6 Spikes: which statistics are computed (every one by default)
_computed() { var c = this._s().computed; return Array.isArray(c) ? c : this._STATS().map(function (d) { return d[0]; }); }
// ------------------------------------------------------------------ the map's options and values
_STATS() { return [   // key, id, label, unit, ramp (rates and counts seq1, bursts seq2, intervals and regularity seq3), first layer
  // T9: the names and units are those of texts/explain.json ('share' marks a unitless share)
  ['count', 'stat_spike_count', 'Spike count', 'spikes', 'seq1', 0], ['rate', 'stat_firing_rate', 'Firing rate', 'Hz', 'seq1', 0],
  ['cv', 'stat_cv_isi', 'Variability of the intervals (CV)', '', 'seq3', 1], ['misi', 'stat_mean_isi', 'Mean interval between spikes', 's', 'seq3', 1],
  ['brate', 'stat_burst', 'Burst rate', 'bursts/min', 'seq2', 0], ['bcount', 'stat_burst_count', 'Burst count', 'bursts', 'seq2', 1],
  ['bshare', 'stat_burst_spike_fraction', 'Share of spikes in bursts', 'share', 'seq2', 1]]; }
_PROPOSED_STATS() { return [['noise', 'stat_noise_level', 'Noise level'], ['amp', 'stat_peak_amplitude', 'Peak amplitude']]; }
// T3: the box plots keep their least heights; taller than their place, the drawing is as tall as it needs and the panel scrolls
// under the caption (a 12 px fade at the lower edge while there is more below)
_statsAvail() { var g = this._placed().stats || (this._expand() === 'stats' ? { w: this._geo().W, h: this._geo().H } : null); if (!g) return null; var w = Math.round(g.w) - 2;
  var cap = 'box: quartiles · line: median · whiskers: 1.5 IQR · dots: electrodes', spans = this._cmpOn() ? 'culture_01 00–00 s · culture_02 00–00 s' : '', lines = Math.ceil(cap.length * 6.2 / Math.max(60, w - 20)) + (spans ? Math.ceil(spans.length * 7 / Math.max(60, w - 20)) : 0);
  return { w: w, h: Math.round(g.h) - 2 - 38 - (10 + 16 * lines) }; }
_statsNeed(w) { var self = this, SM = this._STATS().filter(function (d) { return self._computed().indexOf(d[0]) >= 0; }), labs = SM.map(function (d) { return self._statLabel(d); }), rn = this._cmpNames().filter(function (n) { var r = self._statsRows(n); return !r.out; });
  return this._dr().statsNeed(w, labs, rn.length, rn); }
_statsScrolls() { var A = this._statsAvail(); return !!A && this._statsNeed(A.w) > A.h; }
_statsCvH() { var A = this._statsAvail(); return A && this._statsNeed(A.w) > A.h ? this._statsNeed(A.w) + 'px' : '100%'; }
_statLabel(d) { var u = d[3] === 'share' ? '' : d[3]; return d[2] + (u ? ' [' + u + ']' : ''); }   // T9: the unit after the name in square brackets
_statDef(k) { return this._STATS().filter(function (d) { return d[0] === k; })[0]; }
_mapOpts() { var s = this._s(), li = this._li(), cp = this._computed(), ok = this._STATS().filter(function (d) { return d[5] <= li && cp.indexOf(d[0]) >= 0; }).map(function (d) { return d[0]; });
  var dflt = this._mode() === 'Bursts' && ok.indexOf('brate') >= 0 ? 'brate' : ok.indexOf('rate') >= 0 ? 'rate' : ok[0];
  var stat = ok.indexOf(s.mapStat) >= 0 ? s.mapStat : dflt;
  return { stat: stat, mode: s.mapMode === 'interp' ? 'interp' : 'cells', smooth: li >= 1 && typeof s.mapSmooth === 'number' ? s.mapSmooth : 0,
    range: li >= 1 && s.mapRange === 'fixed' ? 'fixed' : 'data', lo: s.mapLo, hi: s.mapHi }; }
_mapVals(S, k) { var st = this._status(), o = {}; this._core().R.ids.forEach(function (e) { o[e] = st[e] === 'ok' ? S[e][k] : null; }); return o; }
// removed from the map (D-221): excluded, outside the thresholds, or the statistic undefined on it
_removed(S, k) { var st = this._status(), o = {}; this._core().R.ids.forEach(function (e) { o[e] = st[e] !== 'ok' || !S || S[e][k] === null || S[e][k] === undefined; }); return o; }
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
// a slot filled or emptied, an arrangement picked: the layout becomes the user's own ("My arrangement")
_setLayout(arr, slots) { this.setState({ arr: arr, slots: slots, mine: { arr: arr, slots: slots }, expand: null }); }
_pickArr(id) { var L = this._layoutNow(); this._setLayout(id, this._core().reflow(L.slots, this._ARRS().arrangements[id], this._shape.bind(this))); }
_pickMode(m) { this.setState({ mode: m, preset: m, arr: null, slots: null, expand: null, more: null, showBursts: null, rView: null, mapStat: null }); }
_togglePage(p) { this.setState({ page: this._page() === p ? null : p, more: null }); }
_toggleMore(p) { this.setState({ more: this._s().more === p ? null : p }); }
_esc() { var s = this._s(); if (s.layerOpen || s.palOpen || s.recOpen) { this.setState({ layerOpen: false, palOpen: false, recOpen: false }); return true; } if (this._xWhere() === 'bar') { this.setState({ xsel: null }); return true; } if (s.more) { this.setState({ more: null }); return true; } if (s.wfOpen) { this.setState({ wfOpen: false }); return true; }
  if (this._page()) { this.setState({ page: null }); return true; } if (this._expand()) { this.setState({ expand: null }); return true; } return false; }
// ------------------------------------------------------------------ the time view (raster, trace, train share it)
_V() { var s = this._s(), sp = this._span(); return s.win && typeof s.win === 'object' && (!s.win.rk || s.win.rk === this._recKey()) ? this._core().view.norm(sp, s.win) : this._core().view.fit(sp); }
_win() { return this._core().view.win(this._span(), this._V()); }
_rawMin() { return 24 * this._T() / this._core().envelope().C; }   // raw traces outside the stored window: no narrower than 24 envelope columns
_rawClamp(N, raw) { var C = this._core(), sp = this._span(); if (!(raw === undefined ? this._rView() === 'raw' : raw)) return N;
  var w = C.view.win(sp, N), f = C.fullRes(), mw = Math.min(sp[1] - sp[0], this._rawMin());
  if (f && w[0] >= f[0] - 1e-5 && w[1] <= f[1] + 1e-5) return N; if (w[1] - w[0] >= mw - 1e-9) return N;
  var c = (w[0] + w[1]) / 2; return C.view.norm(sp, { z: Math.log2((sp[1] - sp[0]) / mw), v0: c - mw / 2 }); }
_setV(V, op) { var o = { win: Object.assign(this._rawClamp(this._core().view.norm(this._span(), V)), { rk: this._recKey() }) }; if (op) o.lastOp = op; this.setState(o); }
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
    else if (kind === 'trace') { var p = H.pts.filter(function (q) { return Math.abs(q.x - x) <= 3; })[0]; if (p) text = 'bin ' + p.k + ' · ' + p.v.toPrecision(3) + ' spikes per bin per electrode'; }
    else if (kind === 'isi') { var q = H.bars.filter(function (r) { return x >= r.x0 && x < r.x1 && y >= r.y0 && y <= r.y1; })[0];
      if (q) text = 'electrode ' + q.e + ' · ' + q.a.toPrecision(3) + '–' + q.b.toPrecision(3) + ' ms · ' + q.k + ' intervals' + (q.d !== null ? ' · density ' + q.d.toPrecision(3) + ' per ms' : ''); }
    else if (kind === 'stats') { var yo = y + (H.off || 0), bx = H.boxes.filter(function (q) { return x >= q.x0 && x < q.x1 && yo >= q.y0 && yo < q.y1; })[0], self2 = this, k2 = bx && this._STATS().filter(function (d) { return d[2] === bx.label; })[0];
      if (bx && bx.B) { var F2 = function (v) { return self2._fmt(k2 ? k2[0] : '', v); }; text = bx.label + ' · min ' + F2(bx.B.min) + ' · q1 ' + F2(bx.B.q1) + ' · median ' + F2(bx.B.med) + ' · q3 ' + F2(bx.B.q3) + ' · max ' + F2(bx.B.max) + ' · n ' + bx.B.n; } }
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
  } else if (kind === 'isi' || kind === 'well' || kind === 'stats') {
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
  flag: p.flag, ok: p.ok, sel: p.sel, seq1: p.seq1, seq2: p.seq2, seq3: p.seq3, div: p.div }; }
// ------------------------------------------------------------------ the drawing (and the one loop: the waiting mark)
_loop() { var self = this, H = this._host(), s = this._s();
  if (this._raf || s.paused || this._hidden || !Object.keys(this._jobs()).length) return;
  this._raf = H.raf(function () { self._raf = null; self._redraw(); self._loop(); }); }
// V7: one word while waiting, everywhere: "Computing"
_waitOf(slot) { var j = this._jobs()[slot]; if (!j) return null; var s = this._s(), H = this._host(), calm = !!s.paused || H.reduced;
  return { label: 'Computing', t: calm ? 0 : (H.now() - j.start) / 1000, calm: calm }; }
// which job a panel waits for
_slotOf(p) { return { map: this._mapOpts().mode === 'interp' ? (this._busy('stats') ? 'stats' : 'map') : 'stats', well: 'stats', stats: 'stats', train: 'stats', bursts: 'stats', summary: 'stats',
  raster: 'stats', trace: 'trace', isi: 'isi', probe: null }[p]; }
_panelWait(p) { var sl = this._slotOf(p); return sl ? this._waitOf(sl) : null; }
// the whole well (A4): the distribution over the counted electrodes, its bins and its smoothing (kernel density)
_wellOpts() { var s = this._s(); return { bins: [10, 20, 40].indexOf(s.wellBins) >= 0 ? s.wellBins : 20, c: [0, 0.5, 1, 2].indexOf(s.wellSmooth) >= 0 ? s.wellSmooth : 0 }; }
_wellModel(S) { var C = this._core(), mo = this._mapOpts(), O = this._wellOpts(), vals = S ? this._analysed().map(function (e) { return S[e][mo.stat]; }) : [], W = S ? C.wellOf(vals, O.bins) : null, K = null;
  if (W && W.n && O.c > 0) { var lo = W.edges[0], hi = W.edges[W.edges.length - 1], xs = []; for (var i = 0; i <= 120; i++) xs.push(lo + (hi - lo) * i / 120);
    var kd = C.kde(W.values, O.c, xs); if (kd) { var bw = (hi - lo) / O.bins; K = { xs: xs, y: kd.f.map(function (f) { return f * W.n * bw; }), h: kd.h }; } }
  return { W: W, K: K, vals: vals }; }
// the box plots (A7): one per statistic computed, over the counted electrodes
// V6: the box plots show the data (every counted electrode a dot: all, or those beyond the whiskers) and compare
// cultures: state key stats_compare, the recordings' names (always the open one); each other recording over its own
// whole span, the burst thresholds shared (the open one's), computed as a job like the open one's statistics
_points() { return this._s().stats_points === 'beyond' ? 'beyond' : 'all'; }
_cmpNames() { var s = this._s(), open = this._recKey(), U = this._userRecs().map(function (r) { return r.name; }); if (s.tour || U.indexOf(open) < 0 || U.length < 2) return [open];
  var L = Array.isArray(s.stats_compare) ? s.stats_compare : [open]; return U.filter(function (n) { return n === open || L.indexOf(n) >= 0; }); }
_cmpOn() { return this._cmpNames().length > 1; }
// S4: every recording of a comparison over the open one's span, clipped to its own length: [t0, min(t1, T_r)); a recording
// no longer than t0 is left out and named
_cmpSpan(name) { var i = this._recs().filter(function (r) { return r.name === name; })[0].i, C2 = this._coreAt(i), sp = this._span(); return C2.T_REC > sp[0] ? [sp[0], Math.min(sp[1], C2.T_REC)] : null; }
_cmpKey(name) { var sp = this._cmpSpan(name); return name + '#' + (sp ? this._statsKey(sp, this._th()) : 'out'); }
_cmpS(name) { var e = this._got('cmp', this._cmpKey(name)); return e ? e.v : null; }
_statsRows(name) { var self = this, open = name === this._recKey();
  if (open) { var C = this._core(), sp = this._span(); return { name: name, C: C, an: this._analysed(), S: this._S(), span: sp }; }
  var i = this._recs().filter(function (r) { return r.name === name; })[0].i, C2 = this._coreAt(i);
  var sp2 = this._cmpSpan(name); return { name: name, C: C2, an: C2.analysed(C2.status([], C2.THETA, C2.MAXHZ)), S: sp2 ? this._cmpS(name) : null, span: sp2, out: !sp2 }; }
_statsModel(S) { var self = this, cp = this._computed(), pm = this._points(), RS = this._cmpNames().map(function (n) { var r = self._statsRows(n); if (n === self._recKey() && S !== undefined) r.S = S; return r; }).filter(function (r) { return !r.out; });
  return this._STATS().filter(function (d) { return cp.indexOf(d[0]) >= 0; }).map(function (d) {
    var rows = RS.map(function (r) { var vals = r.S ? r.an.map(function (e) { return { e: e, v: r.S[e][d[0]] }; }).filter(function (q) { return q.v !== null && q.v !== undefined && isFinite(q.v); }) : [];
      var B = r.S ? r.C.boxStats(vals.map(function (q) { return q.v; })) : null;
      return { name: r.name, B: B, pts: B ? vals.filter(function (q) { return pm === 'all' || q.v < B.whislo || q.v > B.whishi; }) : [] }; });
    return { key: d[0], id: d[1], label: d[2], unit: d[3] === 'share' ? '' : d[3], B: rows[0].B, rows: rows, fmt: function (x) { return self._fmt(d[0], x); } }; }); }
_redraw() {
  var CV = this._cv(), D = this._dr(), pal = this._tok(), C = this._core(), self = this, s = this._s(), S = this._S(), w = this._win(), rk0 = this._recKey();
  // V7: while the statistics are computed, the panels keep their previous drawing, dimmed under the waiting mark (the page's numbers stay blank)
  S = this._Sshow();
  if (!this._hits) this._hits = {}; D.setFont(this._font());
  var draw = function (kind, f) { var c = CV[kind]; if (!c) return; var z = self._size(c.el), ctx = c.el.getContext('2d'); ctx.setTransform(z.dpr, 0, 0, z.dpr, 0, 0);
    D.setVeil(s.more === kind ? { x0: Math.max(0, z.w - 312), y0: 0, y1: z.h } : null); self._hits[kind] = f(ctx, z.w, z.h); D.setVeil(null); };
  var setOf = function (a) { var o = {}; a.forEach(function (e) { o[e] = true; }); return o; }, sel = setOf(this._sel()), focus = this._focus(), st = this._status();
  draw('probe', function (ctx, W, H) { var L = C.pview.apply(C.layout(W, H), C.pview.norm(s.pv, W, H));
    return D.probe(ctx, W, H, pal, { L: L, ids: C.R.ids, cellXY: self._cellXY(L), status: st, sel: sel, focus: focus, rect: s.rect || null, showIds: !!s.probeIds, wait: null }); });
  draw('map', function (ctx, W, H) { var L = C.layout(W, H), mo = self._mapOpts(), d = self._statDef(mo.stat), rg = S ? self._range(S, mo.stat) : { lo: 0, hi: 1 }, F = mo.mode === 'interp' ? self._got('map', self._mapKey()) : null;
    return D.map(ctx, W, H, pal, { L: L, ids: C.R.ids, cellXY: self._cellXY(L), val: S ? self._mapVals(S, mo.stat) : {}, removed: self._removed(S, mo.stat), status: st, lo: rg.lo, hi: rg.hi, steps: pal[d[4]], mode: mo.mode,
      F: F && S ? F.v : null, pxPerPitch: C.PX_PER_PITCH, sel: sel, focus: focus, wait: self._panelWait('map') || (S ? null : self._waitOf('stats')) }); });
  draw('well', function (ctx, W, H) { var mo = self._mapOpts(), d = self._statDef(mo.stat), M = self._wellModel(S), mx = M.K ? Math.max.apply(null, M.K.y) : 0;
    return D.well(ctx, W, H, pal, { W: M.W, K: M.K, curveMax: mx, qty: d[2], unit: d[3] === 'share' ? '' : d[3], fmt: function (x) { return self._fmt(mo.stat, x); }, empty: 'no electrode with a value', wait: self._panelWait('well') }); });
  draw('stats', function (ctx, W, H) { var A = self._statsAvail(), full = A && self._statsNeed(A.w) > H ? self._statsNeed(A.w) : H, off = Math.max(0, Math.min(s.statsTop || 0, full - H));
    return D.stats(ctx, W, H, pal, { full: full, off: off, items: self._statsModel(S), compare: self._cmpOn(), empty: S ? 'no value' : '', wait: self._panelWait('stats') || self._waitOf('cmp') }); });
  draw('train', function (ctx, W, H) { var e = focus, ts = [], B = []; if (e !== undefined && e !== null) { C.inSpan(e, self._span()[0], self._span()[1]).forEach(function (j) { ts.push({ t: C.R.times[e][j] }); }); B = S ? S[e].bursts : []; }
    return D.train(ctx, W, H, pal, { v0: w[0], v1: w[1], e: e, spk: ts, bursts: B, showBursts: self._showBursts(), empty: 'no electrode', wait: self._panelWait('train') }); });
  draw('raster', function (ctx, W, H) { var units = self._rasterUnits(), spk = {}, bu = {}, sp = self._span(), raw = self._rView() === 'raw', cols = null, T = self._overlay() ? self._got('trace', self._traceKey()) : null;
    units.forEach(function (e) { spk[e] = C.inSpan(e, sp[0], sp[1]).map(function (j) { return C.R.times[e][j]; }); bu[e] = S ? S[e].bursts : []; });
    var rmap = null; if (raw) { var nc = Math.max(10, Math.round(W - D.TL - D.TR - (self._overlay() ? 34 : 0)));
      if (self._rawMode(units.length) === 'map') { var cells = {}; units.forEach(function (e) { cells[e] = C.mapCells(e, w[0], w[1], nc); }); rmap = { cells: cells, c: C.clim(units), steps: pal.div }; }
      else { cols = {}; units.forEach(function (e) { cols[e] = C.columns(e, w[0], w[1], nc); }); } }
    return D.raster(ctx, W, H, pal, { v0: w[0], v1: w[1], units: units, spk: spk, bursts: bu, showBursts: self._showBursts(), view: raw ? 'raw' : 'raster', cols: cols, rawMap: rmap, selAll: s.rSel === 'selected',
      overlay: T ? { x: T.v.x, dt: C.W_SIZE } : null, sel: sel, focus: focus, empty: 'no electrode selected', wait: S || !self._showBursts() ? null : self._panelWait('raster') }); });
  draw('trace', function (ctx, W, H) { var T = self._got('trace', self._traceKey()); return D.trace(ctx, W, H, pal, { yTitle: 'spikes per bin per electrode', v0: w[0], v1: w[1], x: T ? T.v.x : null, dt: C.W_SIZE, empty: 'no electrode in the raster', wait: self._panelWait('trace') }); });
  draw('isi', function (ctx, W, H) { var I = self._got('isi', self._isiKey()); return D.isi(ctx, W, H, pal, { rows: I ? I.v : [], window_ms: self._isi().window_ms, none: 'no interval inside the window', wait: self._panelWait('isi') }); });
  this._panelIds().forEach(function (p) { draw('mark_' + p, function (ctx, W, H) { D.mark(ctx, W, H, pal, self._panelWait(p)); return null; }); });
  draw('mark_status', function (ctx, W, H) { var j = Object.keys(self._jobs())[0]; D.mark(ctx, W, H, pal, j ? self._waitOf(j) : null); return null; }); }
// G5: the span's one slider -- a track with two handles; a pointer moves the nearer handle, the arrow keys move the
// focused one by 0.1 s (1 s with shift); the handles never cross (an_core-independent, _setSpan keeps t0 < t1)
_trackRef() { var self = this; if (this._trCb) return this._trCb;
  this._trCb = function (el) { if (el && !el.addEventListener) return; if (self._trEl && self._trL) Object.keys(self._trL).forEach(function (t) { self._trEl.removeEventListener(t, self._trL[t]); }); self._trEl = el; self._trL = null; if (!el) return;
    var at = function (ev) { var r = el.getBoundingClientRect(); return Math.max(0, Math.min(1, (ev.clientX - r.left - 19) / Math.max(1, r.width - 38))) * self._T(); };
    var L = { pointerdown: function (ev) { var t = at(ev), sp = self._span(), h = Math.abs(t - sp[0]) <= Math.abs(t - sp[1]) ? 0 : 1; self._trDrag = h; if (el.setPointerCapture && ev.pointerId !== undefined) try { el.setPointerCapture(ev.pointerId); } catch (e) {} self._spanHandle(h, t); },
      pointermove: function (ev) { if (self._trDrag !== undefined && self._trDrag !== null) self._spanHandle(self._trDrag, at(ev)); },
      pointerup: function () { self._trDrag = null; },
      keydown: function (ev) { var h = ev.target && ev.target.getAttribute ? ev.target.getAttribute('data-h') : null; if (h === null) return; var d = ev.key === 'ArrowLeft' || ev.key === 'ArrowDown' ? -1 : ev.key === 'ArrowRight' || ev.key === 'ArrowUp' ? 1 : 0; if (!d) return;
        var sp = self._span(); self._spanHandle(+h, sp[+h] + d * (ev.shiftKey ? 1 : 0.1)); if (ev.preventDefault) ev.preventDefault(); } };
    Object.keys(L).forEach(function (t) { el.addEventListener(t, L[t]); }); self._trL = L; };
  return this._trCb; }
_spanHandle(h, t) { var sp = this._span(); t = Math.round(t * 10) / 10; if (h === 0) this._setSpan(Math.min(t, sp[1] - 0.1), sp[1]); else this._setSpan(sp[0], Math.max(t, sp[0] + 0.1)); }
_font() { var f = this._s().font || this.props.font; return f === 'Lora' ? 'Lora' : 'Lato'; }
// contract C14: where the selected explanation is shown (null when none is)
_xWhere() { var s = this._s(), xat = s.xat || 'sheet'; if (!s.explOn || !s.xsel) return null;
  if (this._panelIds().indexOf(xat) >= 0) return s.more === xat && this._shown(xat) ? xat : 'bar';
  return xat === 'sheet' && this._page() ? 'sheet' : 'bar'; }
_panelIds() { return ['probe', 'map', 'well', 'stats', 'raster', 'trace', 'train', 'isi', 'bursts', 'summary']; }
// ------------------------------------------------------------------ texts
_segs(text) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text); for (var _k = 0; _k < 4; _k++) { var _f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (_f === text) break; text = _f; }
  while ((m = re.exec(text)) !== null) { if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false }); return out; }
_plain(t) { var u = String(t == null ? '' : t), v; do { v = u; u = u.replace(/[_^]\{([^{}]*)\}/g, ' $1'); } while (u !== v); return u.replace(/\s{2,}/g, ' ').trim(); }
// every parameter the frame can show, by its id of shared/explain_ids.json (the check opens each in every layer)
_shownIds() { return ['stats_compare', 'analysis_mode', 'workflow_kind', 'selected_recording', 'source_kind', 'recording_span', 'cache_folder', 'grid_width', 'pitch_um', 'excluded_electrodes',
  'mfr_threshold_hz', 'mfr_max_hz', 'raw_bandpass_hz', 'raw_reference', 'detect_method', 'detect_peak_sign', 'detect_threshold', 'detect_exclude_sweep_ms', 'w_size_s', 'gaussian_window_s',
  'stat_spike_count', 'stat_firing_rate', 'stat_cv_isi', 'stat_mean_isi', 'stat_burst', 'stat_burst_count', 'stat_burst_spike_fraction', 'stat_noise_level', 'stat_peak_amplitude',
  'map_statistic', 'map_mode', 'map_smooth_um', 'map_color_range', 'stat_well_summary', 'well_smooth', 'stats_boxplot', 'burst_max_begin_isi_s', 'burst_max_end_isi_s', 'burst_min_ibi_s', 'burst_min_duration_s', 'burst_min_spikes',
  'isi_window_ms', 'isi_bin_ms', 'raster_order', 'raster_selection', 'burst_duration_s', 'burst_size_spikes', 'panel_arrangement', 'arrangement_preset', 'state_chain', 'state_is_filtered',
  'meta_recording', 'meta_channels', 'meta_annotations', 'meta_probe', 'meta_provenance']; }
// ------------------------------------------------------------------ the tutorials (shared/tour_rt.js)
_tourDo() { var self = this, C = this._core(), set = function (o) { return function () { self.setState(o); }; };
  var busy = function () { return self._analysed().slice().sort(function (a, b) { return C.R.spikes[b].length - C.R.spikes[a].length || a - b; }); };
  var base = { recomputed: null, mode: 'Culture', preset: 'Culture', arr: null, slots: null, explOn: false, page: null, more: null, expand: null, paused: false, sel: [], focus: null, excl: [], span: null, th: null, thDraft: null, win: null,
    mapStat: null, mapMode: 'cells', mapSmooth: 0, mapRange: 'data', isiW: null, isiB: null, rOrder: 'id', rSel: 'all', rView: 'raster', showBursts: null, overlay: false, xsel: null, wellSmooth: 0, computed: null, burstView: 'list' };
  return {
    setupGuided: function () { self.setState(Object.assign({}, base, { layer: 'guided' })); }, setupStandard: function () { self.setState(Object.assign({}, base, { layer: 'standard' })); },
    setupExpert: function () { self.setState(Object.assign({}, base, { layer: 'expert' })); },
    modeCulture: function () { self._pickMode('Culture'); }, modeSpikes: function () { self._pickMode('Spikes'); }, modeBursts: function () { self._pickMode('Bursts'); },
    layoutElectrode: function () { self._setLayout('side2-two', { s1: 'probe', s2: 'isi', s3: 'train', s4: 'bursts' }); },
    pickBusy: function () { var e = busy()[0]; self.setState({ sel: [e], focus: e }); },
    moreMap: set({ more: 'map' }), moreProbe: set({ more: 'probe' }), moreRaster: set({ more: 'raster' }), moreIsi: set({ more: 'isi' }), moreBursts: set({ more: 'bursts' }), moreTrain: set({ more: 'train' }), moreWell: set({ more: 'well' }),
    moreClose: set({ more: null }),
    statCv: set({ mapStat: 'cv' }), mapInterp: set({ mapMode: 'interp' }), mapSmooth: set({ mapSmooth: 60 }),
    mapFixed: function () { var S = self._S(), r = S ? self._range(S, self._mapOpts().stat) : { dlo: 0, dhi: 1 }; self.setState({ mapRange: 'fixed', mapLo: 0, mapHi: Math.ceil(r.dhi * 10) / 10 }); },
    hoverMap: function () { var L = self._L('map'), e = busy()[0], q = self._cellXY(L)(e); self._hoverAt('map', q.x + L.cell / 2, q.y + L.cell / 2); },
    expandRaster: set({ expand: 'raster' }), collapse: set({ expand: null }),
    wheelZoom: function () { var D = self._dr(); for (var i = 0; i < 4; i++) self._tWheel('raster', D.TL + 0.3 * (self._box('raster')[0] - D.TL - D.TR), 0, -100, 0, false); },
    dragPan: function () { self._tDown('raster', 300, 40); self._tMove('raster', 220, 40); self._tUp('raster', 220, 40); }, fitT: function () { self._fitT(); },
    rawView: set({ rView: 'raw' }), rasterView: set({ rView: 'raster' }), burstsOn: set({ showBursts: true }), overlayOn: set({ overlay: true }), overlayOff: set({ overlay: false }),
    wellSmooth: set({ wellSmooth: 1 }),
    probeZoom: function () { var b = self._box('probe'); self._pWheel(b[0] * 0.4, b[1] * 0.4, -300, 0); }, probeFit: function () { self._pFit(); },
    exclTop: function () { var b = busy().slice(0, 3); self.setState({ sel: b }); self._exclude(b); }, inclAll: function () { self._include(self._excl()); },
    pageSettings: set({ page: 'settings', more: null }), pageParams: set({ page: 'params', more: null }), pageMeta: set({ page: 'meta', more: null }), pageState: set({ page: 'state', more: null }),
    pageArrange: set({ page: 'arrange', more: null }), pageTours: set({ page: 'tours', more: null }), pageClose: set({ page: null }),
    spanShort: function () { self._setSpan(2, 9); }, spanWhole: function () { self._setSpan(0, self._T()); },
    thMerge: function () { self._setTh('g', 0.4); }, thBad: function () { self._setTh('b', 0.1); }, thReset: function () { self._resetTh(); },
    isiWide: function () { self._setIsi('window_ms', 200); self._setIsi('bin_ms', 2); },
    noCount: function () { self.setState({ computed: self._computed().filter(function (k) { return k !== 'count'; }) }); }, allStats: set({ computed: null }),
    metaFilter: set({ metaQ: 'rate' }), metaClear: set({ metaQ: '' }),
    slotPick: set({ azone: 's4' }), slotAssign: function () { var G = self._geo(); self._setLayout(G.arr, C.assign(G.slots, 's4', 'well')); self.setState({ azone: null }); },
    arrThree: function () { self._pickArr('top3-main'); },
    presetCulture: set({ preset: 'Culture', arr: null, slots: null }), presetMine: function () { var m = self._s().mine; if (m) self.setState({ arr: m.arr, slots: m.slots }); },
    burstsPerEl: set({ burstView: 'electrode' }), burstsList: set({ burstView: 'list' }),
    wfOpen: set({ wfOpen: true }), wfPick: set({ wf: 'prepro', wfOpen: false }),
    layerAuthor: set({ layer: 'author' }), layerExpert: set({ layer: 'expert' }), layerStandard: set({ layer: 'standard' }), layerGuided: set({ layer: 'guided' }),
    explOn: set({ explOn: true }), explBar: set({ explOn: true, xsel: 'analysis_mode', xat: 'bar', page: null, more: null }),
    explPick: set({ explOn: true, xsel: 'stat_burst', xat: 'sheet' }), explOff: set({ explOn: false, xsel: null }),
    pauseOn: set({ paused: true }), pauseOff: set({ paused: false }), palOlive: set({ pal: 'olive' }), palRose: set({ pal: 'rose' }),
    recompute: function () { self._recompute('stats'); }
  }; }
_tourOk() { var self = this, S = function () { return self._s(); }, C = this._core(), L = function (l) { return function () { return self._layer() === l; }; };
  var M = function (m) { return function () { return self._mode() === m && self._preset() === m && !self._layoutNow().own; }; };
  var ready = function (l) { return function () { return self._layer() === l && self._mode() === 'Culture' && !S().explOn && !self._page() && !S().more && !self._excl().length && !S().span && !self._layoutNow().own; }; };
  return {
    guidedReady: ready('guided'), standardReady: ready('standard'), expertReady: ready('expert'),
    isCulture: M('Culture'), isSpikes: M('Spikes'), isBursts: M('Bursts'),
    electrodeLayout: function () { var G = self._geo(); return G.own && G.slots.s3 === 'train'; },
    oneSel: function () { return self._sel().length === 1; },
    moreMap: function () { return S().more === 'map'; }, moreProbe: function () { return S().more === 'probe'; }, moreRaster: function () { return S().more === 'raster'; }, moreIsi: function () { return S().more === 'isi'; },
    moreBursts: function () { return S().more === 'bursts'; }, moreTrain: function () { return S().more === 'train'; }, moreWell: function () { return S().more === 'well'; }, moreClosed: function () { return !S().more; },
    isCv: function () { return self._mapOpts().stat === 'cv'; },
    isInterp: function () { return self._mapOpts().mode === 'interp' && !!self._got('map', self._mapKey()); },
    isSmooth: function () { return self._mapOpts().smooth === 60 && !!self._got('map', self._mapKey()); }, isFixed: function () { return self._mapOpts().range === 'fixed'; },
    hovering: function () { return !!S().hover; }, rasterExpanded: function () { return self._expand() === 'raster'; }, collapsed: function () { return !S().expand; },
    wheelZoomed: function () { return S().lastOp === 'wheel' && C.view.zoomOf(self._span(), self._V()) > 1; }, dragged: function () { return S().lastOp === 'drag'; },
    isFitT: function () { return S().lastOp === 'fit' && C.view.zoomOf(self._span(), self._V()) === 1; },
    isRaw: function () { return self._rView() === 'raw'; }, isRasterView: function () { return self._rView() === 'raster'; }, burstsShown: function () { return self._showBursts() && !!self._S(); },
    overlayOn: function () { return self._overlay() && !!self._got('trace', self._traceKey()); }, overlayOff: function () { return !self._overlay(); }, wellSmoothed: function () { return self._wellOpts().c === 1; },
    probeZoomed: function () { return self._PV().k > 1; }, probeFit: function () { return !!S().pv && self._PV().k === 1; },
    exclThree: function () { return self._excl().length === 3; }, exclNone: function () { return self._excl().length === 0 && S().excl !== undefined; },
    pageSettings: function () { return self._page() === 'settings'; }, pageParams: function () { return self._page() === 'params'; }, pageMeta: function () { return self._page() === 'meta'; },
    pageState: function () { return self._page() === 'state'; }, pageArrange: function () { return self._page() === 'arrange'; }, pageTours: function () { return self._page() === 'tours'; }, pageClosed: function () { return !self._page(); },
    spanShort: function () { var sp = self._span(); return sp[0] === 2 && sp[1] === 9 && !!self._S(); }, spanWhole: function () { return !S().span && !!self._S(); },
    thMerge: function () { return self._th().g === 0.4 && !!self._S(); }, thBad: function () { return !!S().thDraft && self._core().burstProblems(S().thDraft).length > 0; }, thDefault: function () { return !S().th && !S().thDraft; },
    isiWide: function () { var I = self._isi(); return I.window_ms === 200 && I.bin_ms === 2 && !!self._got('isi', self._isiKey()); },
    noCount: function () { return self._computed().indexOf('count') < 0; }, allStats: function () { return !S().computed; },
    metaFiltered: function () { return S().metaQ === 'rate'; }, metaClear: function () { return S().metaQ === ''; },
    slotPicked: function () { return S().azone === 's4'; }, slotAssigned: function () { var G = self._geo(); return G.own && G.slots.s4 === 'well'; },
    arrThree: function () { return self._geo().arr === 'top3-main'; }, presetCulture: function () { return self._preset() === 'Culture' && !self._layoutNow().own; }, presetMine: function () { return self._layoutNow().own; },
    burstsPerEl: function () { return S().burstView === 'electrode'; }, burstsList: function () { return S().burstView === 'list'; },
    wfOpen: function () { return !!S().wfOpen; }, wfPicked: function () { return S().wf === 'prepro' && !S().wfOpen; },
    isAuthor: L('author'), isExpert: L('expert'), isStandard: L('standard'), isGuided: L('guided'),
    explOn: function () { return !!S().explOn; }, explPicked: function () { return !!S().explOn && S().xsel === 'stat_burst' && self._xWhere() === 'sheet'; },
    explBar: function () { return S().xsel === 'analysis_mode' && self._xWhere() === 'bar'; }, explOff: function () { return !S().explOn && S().explOn !== undefined; },
    paused: function () { return !!S().paused; }, notPaused: function () { return S().paused === false; }, palOlive: function () { return self._pal() === 'olive'; }, palRose: function () { return self._pal() === 'rose'; },
    recomputed: function () { var e = self._got('stats', self._statsKey(self._span(), self._th())); return S().recomputed === 'stats' && !!e && e.kind === 'computed' && !self._busy('stats'); }
  }; }
_tourOkNow() { var st = this._s().tour, R = this._tourRt(), step = st && R.step(this._tours(), st);
  if (!step || !step.expect) return true; var f = this._tourOk()[step.expect]; return f ? !!f() : false; }
_recompute(slot) { var CA = this._cache(), key = slot === 'stats' ? this._statsKey(this._span(), this._th()) : slot === 'trace' ? this._traceKey() : slot === 'isi' ? this._isiKey() : this._mapKey();
  delete CA[slot][key]; if (slot === 'stats') delete CA.map[this._mapKey()]; this.setState({ rq: (this._s().rq || 0) + 1, recomputed: slot }); }
// ------------------------------------------------------------------ the root: Escape, the ring of the tours
_rootOff() { if (this._rootL && typeof window !== 'undefined' && window.removeEventListener) { window.removeEventListener('resize', this._rootL); window.removeEventListener('scroll', this._rootL, true); }
  if (this._root && this._rootK && this._root.removeEventListener) this._root.removeEventListener('keydown', this._rootK);
  this._rootL = null; this._rootK = null; this._root = null; }
_rootRef(el) { var self = this; if (!el) { this._rootOff(); return; } if (this._root === el) return; this._rootOff(); this._root = el;
  if (typeof window !== 'undefined' && window.addEventListener) { this._rootL = function () { self._measure(); self._recentre(); self._redraw(); };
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
  var self = this, s = this._s(), C = this._core(), li = this._li(), layer = this._layer(), pal = this._pal(), segs = this._segs.bind(this);
  var explOn = !!s.explOn, xsel = explOn ? (s.xsel || null) : null, xat = s.xat || 'sheet', mode = this._mode(), page = this._page(), sp = this._span(), T = this._T(), th = this._th();
  var S = this._Sshow(), st = this._status(), an = this._analysed(), sel = this._sel(), excl = this._excl(), focus = this._focus(), exp = li >= 2, PL = this._pals().palettes, PNL = this._panels(), D0 = this._data();
  var chip = function (label, on, pick, dis) { return { label: label, on: !!on, pick: dis ? function () {} : pick, dis: !!dis, bg: on ? 'var(--sel)' : 'transparent', fg: 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)', op: dis ? '0.45' : '1' }; };
  // a tab (the analyses, the layers): plain text, the chosen one bold with an underline (as the workbench's layers)
  var tab = function (label, on, pick) { return { label: label, on: !!on, pick: pick, weight: on ? 'var(--wb)' : '400', color: on ? 'var(--ink)' : 'var(--muted)', border: on ? '2px solid var(--accent)' : '2px solid transparent' }; };
  var ib = function (id, at) { var E = self._explain(id, layer); return { show: explOn, aria: self._plain('Explain ' + E.name), on: xsel === id && xat === (at || 'sheet'), go: function () { self.setState({ explOn: true, xsel: id, xat: at || 'sheet' }); } }; };
  // contract C14: an explanation shows where its "i" is -- the open sheet's foot, the open popover's foot -- and
  // otherwise (the top bar, a panel's body, a setting whose popover is closed) in the card above the status bar
  var xWhere = this._xWhere();
  var X = function (at) { if (!xsel || xWhere !== at) return null; var E = self._explain(xsel, layer); return { nameS: segs(E.name), unit: E.unit || '', hasUnit: !!E.unit, sections: E.sections.map(function (q) { return { label: q.label, textS: segs(q.text) }; }), found: E.found }; };
  var sheetX = X('sheet'), barX = X('bar'), noX = { nameS: [], unit: '', hasUnit: false, sections: [] };
  var sFmt = this._fmt.bind(this), touring = !!s.tour;
  // ------------------------------------------------------------ the top bar
  var modeChips = this._MODES().map(function (m) { return tab(m, mode === m, function () { self._pickMode(m); }); });
  var layerChips = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) { return tab(q[1], layer === q[0], function () { self.setState({ layer: q[0] }); }); });
  var palettes = this._pals().order.map(function (k) { return { name: k.charAt(0).toUpperCase() + k.slice(1), ground: PL[k].ground, accent: PL[k].accent, line: PL[k].line, ring: pal === k ? '0 0 0 1.5px ' + PL[k].accent : 'none', on: pal === k, pick: function () { self.setState({ pal: k }); } }; });
  var WF = [['infer', 'Infer from a recording'], ['quick', 'Preprocess and infer'], ['full', 'Full pipeline, with training'], ['diag', 'Diagnose a model'], ['prepro', 'Preprocess a recording']];
  var wf = WF.filter(function (q) { return q[0] === s.wf; })[0] || WF[0];
  var wfItems = WF.map(function (q) { return chip(q[1], q[0] === wf[0], function () { self.setState({ wf: q[0], wfOpen: false }); }); });
  // the recordings (G3): the file's name; with several, a chooser
  var UR = this._userRecs(), recNow = this._recKey(), ri = typeof s.rec === 'number' && UR[s.rec] ? s.rec : 0;
  var recItems = UR.map(function (r, k) { return chip(r.name, k === ri, function () { self.setState({ rec: k, recOpen: false, span: null, win: null, sel: [], focus: null, excl: [], more: null, hover: null }); }); });
  // ------------------------------------------------------------ the rail and the sheet
  var RAIL = [['meta', 'Metadata', 'M5 4h10v12H5z M7 7h6 M7 10h6 M7 13h4'], ['state', 'State', 'M4 5h3v3H4z M4 12h3v3H4z M5.5 8v4 M10 6.5h6 M10 13.5h6'], ['settings', 'Settings', 'M4 6h12 M4 10h12 M4 14h12 M8 4v4 M13 8v4 M6 12v4'],
    ['params', 'Analysis', 'M4 16v-5 M8 16V5 M12 16v-7 M16 16V8'], ['arrange', 'Arrangement', 'M3 4h6v5H3z M11 4h6v5h-6z M3 11h6v5H3z M11 11h6v5h-6z'], ['tours', 'Tutorials', 'M10 3a7 7 0 1 0 0.01 0z M8 8a2 2 0 1 1 3 1.7c-.8.5-1 .9-1 1.8 M10 14.5v.5']];
  var rail = {}; RAIL.forEach(function (q) { var on = page === q[0]; rail[q[0]] = { label: q[1], path: q[2], on: on, go: function () { self._togglePage(q[0]); }, col: on ? 'var(--accent)' : 'var(--muted)', bar: on ? 'var(--accent)' : 'transparent' }; });
  var pageTitle = page ? RAIL.filter(function (q) { return q[0] === page; })[0][1] : '';
  var sheetW = page === 'meta' || page === 'state' ? 460 : 360;
  // ------------------------------------------------------------ provenance
  var CA = this._cache(), J = this._jobs(), rk = this._recKey();
  var prov = function (slot, key) { if (J[slot] && J[slot].jk === rk + '#' + key) return { text: 'Computing', title: 'Computing', busy: true };
    var e = key ? CA[slot][key] : null; if (!e) return { text: '', title: '', busy: false };
    return e.kind === 'read' ? { text: 'read from the saved results · ' + e.at, title: 'read from the saved results · ' + e.at, busy: false } : { text: 'computed now · saved', title: 'computed now · ' + e.at + ' · saved', busy: false }; };
  var sk = this._statsKey(sp, th), mo = this._mapOpts();
  var trainsProv = { text: 'read from the saved results · 2026-11-29 10:12', title: 'spike trains read from the saved results · 2026-11-29 10:12', busy: false };
  var provOf = { probe: trainsProv, raster: trainsProv, map: mo.mode === 'interp' && !J.stats ? prov('map', this._mapKey()) : prov('stats', sk), well: prov('stats', sk), stats: prov('stats', sk),
    train: prov('stats', sk), bursts: prov('stats', sk), summary: prov('stats', sk), trace: prov('trace', this._traceKey()), isi: prov('isi', this._isiKey()) };
  var slotP = { map: mo.mode === 'interp' ? 'map' : 'stats', well: 'stats', stats: 'stats', train: 'stats', bursts: 'stats', summary: 'stats', raster: 'stats', trace: 'trace', isi: 'isi', probe: 'stats' };
  // ------------------------------------------------------------ the panels: where each is (G6, G7), its header, its options
  var G = this._geo(), placed = this._placed(), ex = this._expand(), hv = s.hover || null;
  var pn = {};
  this._panelIds().forEach(function (p) { var g = placed[p], on = ex ? ex === p : !!g, pv = provOf[p];
    var r = ex === p ? { x: 0, y: 0, w: G.W, h: G.H } : g ? g : { x: 0, y: 0, w: 0, h: 0 };
    pn[p] = { on: on, title: PNL.panels[p].title, left: Math.round(r.x) + 9 + 'px', top: Math.round(r.y) + 9 + 'px', width: Math.round(r.w) + 'px', height: Math.round(r.h) + 'px', rect: r,
      prov: pv.text, provTitle: pv.title, moreOn: s.more === p && on, more: function () { self._toggleMore(p); }, expanded: ex === p, expand: function () { self.setState({ expand: ex === p ? null : p, more: null }); },
      expandLabel: ex === p ? 'Back to the arrangement' : 'Expand ' + PNL.panels[p].title, expWord: ex === p ? 'Back' : 'Expand', hasProv: !!pv.text && (ex === p || Math.round(r.w) >= 380),
      legH: self._legendH(Math.round(r.w)), footH: self._footH(Math.round(r.w)), hasHover: !!(hv && hv.panel === p), hoverText: hv && hv.panel === p ? hv.text : '', hoverX: hv ? Math.max(4, Math.min(Math.round(r.w) - 160, hv.x + 12)) : 0, hoverY: hv ? Math.max(4, hv.y + 10) : 0,
      x: X(p) || noX, hasX: !!X(p), recompute: function () { self._recompute(slotP[p]); }, setMark: self._cvRef('mark_' + p) }; });
  // ------------------------------------------------------------ the probe (G9: the legend in one row)
  var cnt = { ok: 0, hand: 0, below: 0, above: 0 }; C.R.ids.forEach(function (e) { cnt[st[e]]++; });
  var legend = [['ok', 'analysed', 'var(--ok)', ''], ['hand', 'excluded', 'var(--flag)', ''], ['below', 'below threshold', 'var(--muted)', '3 2']].concat(C.MAXHZ !== null ? [['above', 'above threshold', 'var(--accent3)', '1 2']] : [])
    .map(function (q) { return { label: cnt[q[0]] + ' ' + q[1], col: q[2], dash: q[3], diag: q[0] === 'hand' }; });
  var PV = this._PV();
  // ------------------------------------------------------------ the map and the statistics
  var cp = this._computed(), statOk = this._STATS().filter(function (d) { return d[5] <= li && cp.indexOf(d[0]) >= 0; });
  var statList = statOk.map(function (d) { return Object.assign(chip(self._statLabel(d), mo.stat === d[0], function () { self.setState({ mapStat: d[0] }); }), { info: ib(d[1], 'map') }); });
  var statListP = statOk.map(function (d) { return Object.assign(chip(self._statLabel(d), mo.stat === d[0], function () { self.setState({ mapStat: d[0] }); }), { info: ib(d[1]) }); });
  var propStats = exp ? this._PROPOSED_STATS().map(function (d) { return { label: d[2], tag: 'proposed', info: ib(d[1]) }; }) : [];
  var sd = this._statDef(mo.stat), rg = S ? this._range(S, mo.stat) : { lo: 0, hi: 1, fixed: false, dlo: 0, dhi: 1 }, ramp = PL[pal][sd[4]];
  var mapModes = function (at) { return [['cells', 'Per electrode'], ['interp', 'Interpolated']].map(function (q) { return chip(q[1], mo.mode === q[0], function () { self.setState({ mapMode: q[0] }); }); }); };
  var smoothChips = [0, 30, 60, 120].map(function (u) { return chip(u ? u + ' µm' : 'none', mo.smooth === u, function () { self.setState({ mapSmooth: u }); }, mo.mode !== 'interp'); });
  var rangeChips = [['data', 'The data’s own'], ['fixed', 'Fixed']].map(function (q) { return chip(q[1], mo.range === q[0], function () {
    if (q[0] === 'fixed') self.setState({ mapRange: 'fixed', mapLo: typeof s.mapLo === 'number' ? s.mapLo : Math.floor(rg.dlo * 100) / 100, mapHi: typeof s.mapHi === 'number' ? s.mapHi : Math.ceil(rg.dhi * 100) / 100 }); else self.setState({ mapRange: 'data' }); }); });
  var removedN = S ? C.R.ids.filter(function (e) { return self._removed(S, mo.stat)[e]; }).length : null;
  // ------------------------------------------------------------ the whole well
  var WO = this._wellOpts(), WM = this._wellModel(S), Wl = WM.W;
  var wellLine = Wl && Wl.n ? 'median ' + sFmt(mo.stat, Wl.med) + ' · quartiles ' + sFmt(mo.stat, Wl.q1) + '–' + sFmt(mo.stat, Wl.q3) : '—';
  var binChips = [10, 20, 40].map(function (b) { return chip(String(b), WO.bins === b, function () { self.setState({ wellBins: b }); }); });
  var kdeChips = [[0, 'Off'], [0.5, '× 0.5'], [1, '× 1'], [2, '× 2']].map(function (q) { return chip(q[1], WO.c === q[0], function () { self.setState({ wellSmooth: q[0] }); }); });
  // ------------------------------------------------------------ the bursts and the summary
  var scope = this._scope(), fb = S && focus !== undefined && focus !== null ? S[focus].bursts : [], perEl = [];
  if (S) scope.forEach(function (e) { perEl.push({ e: String(e), count: String(S[e].bcount), rate: sFmt('brate', S[e].brate), share: sFmt('bshare', S[e].bshare) }); });
  var burstRows = fb.slice(0, 200).map(function (b) { return { e: String(b.e), start: b.start.toFixed(3), dur: b.duration.toFixed(3), size: String(b.size),
    go: function () { var V = C.view.norm(sp, { z: Math.log2((sp[1] - sp[0]) / Math.max(C.MIN_WIN_S, b.duration + 1)), v0: b.start - 0.5 }); self.setState({ win: V }); } }; });
  var bView = s.burstView === 'electrode' ? 'electrode' : 'list';
  var bViewChips = [['list', 'The bursts'], ['electrode', 'Per electrode']].map(function (q) { return chip(q[1], bView === q[0], function () { self.setState({ burstView: q[0] }); }); });
  var sumRows = [], KEYS = { Culture: ['rate', 'cv', 'misi', 'brate', 'bshare'], Spikes: ['count', 'rate', 'cv', 'misi'], Bursts: ['bcount', 'brate', 'bshare'] }[mode];
  KEYS.forEach(function (k) { var d = self._statDef(k); if (d[5] > li || cp.indexOf(k) < 0) return; if (S) { var W = C.wellOf(scope.map(function (e) { return S[e][k]; }), 20);
      sumRows.push({ label: d[2], v: W.n ? sFmt(k, W.med) + ' (' + sFmt(k, W.q1) + '–' + sFmt(k, W.q3) + ')' : '—', unit: (d[3] === 'share' ? '' : d[3]) + (W.n ? ' · n ' + W.n : ''), info: ib(d[1], 'bar') }); }
    else sumRows.push({ label: d[2], v: '…', unit: d[3] === 'share' ? '' : d[3], info: ib(d[1], 'bar') }); });
  var sumScope = (sel.filter(function (e) { return st[e] === 'ok'; }).length ? scope.length + ' selected electrodes' : scope.length + ' analysed electrodes') + ' · median (quartiles)';
  // ------------------------------------------------------------ the raster, the ISI view, the time view
  var I = this._isi(), rOrder = s.rOrder === 'position' ? 'position' : 'id', rSel = s.rSel === 'selected' ? 'selected' : 'all';
  var orderChips = [['id', 'By electrode'], ['position', 'By position']].map(function (q) { return chip(q[1], rOrder === q[0], function () { self.setState({ rOrder: q[0] }); }); });
  var rselChips = [['all', 'All analysed'], ['selected', 'Selected']].map(function (q) { return chip(q[1], rSel === q[0], function () { self.setState({ rSel: q[0] }); }); });
  var rawPref = this._rawPref(), rawModeChips = [['auto', 'Auto'], ['line', 'Lines'], ['map', 'Map']].map(function (q) { return chip(q[1], rawPref === q[0], function () { self.setState({ raw_mode: q[0] }); }); });
  var rUnits = this._rasterUnits(), rIsMap = this._rView() === 'raw' && this._rawMode(rUnits.length) === 'map', rC = rIsMap ? C.clim(rUnits) : null, rCs = rC === null ? '' : String(Number(rC.toPrecision(3)));
  var rViewChips = [['raster', 'Raster'], ['raw', 'Raw traces']].filter(function (q) { return q[0] === 'raster' || self._isRaw(); }).map(function (q) { return chip(q[1], self._rView() === q[0], function () { var o = { rView: q[0] }; if (q[0] === 'raw') o.win = Object.assign(self._rawClamp(self._V(), true), { rk: self._recKey() }); self.setState(o); }); });
  var sb = this._showBursts(), showBChips = [chip('Shown', sb, function () { self.setState({ showBursts: true }); }), chip('Hidden', !sb, function () { self.setState({ showBursts: false }); })];
  var ov = this._overlay(), ovChips = [chip('Overlay', ov, function () { self.setState({ overlay: true }); }), chip('Off', !ov, function () { self.setState({ overlay: false }); })];
  var units = this._rasterUnits(), w = this._win(), zT = C.view.zoomOf(sp, this._V());
  var winText = (function () { var L = w[1] - w[0], d = L < 0.05 ? 4 : L < 1 ? 3 : 2; return w[0].toFixed(d) + '–' + w[1].toFixed(d) + ' s · ×' + (zT < 10 ? zT.toFixed(1) : zT.toFixed(0)); })();
  // ------------------------------------------------------------ the analysis parameters (A6): the bursts' thresholds
  var draft = Object.assign({}, th, s.thDraft || {}), probs = C.burstProblems(draft), thEdit = li >= 1;
  var BUR = [['a', 'burst_max_begin_isi_s', 'Largest interval to start', 's', 0.01], ['b', 'burst_max_end_isi_s', 'Largest interval inside', 's', 0.01], ['g', 'burst_min_ibi_s', 'Smallest gap between bursts', 's', 0.01],
    ['dmin', 'burst_min_duration_s', 'Smallest duration', 's', 0.005], ['m', 'burst_min_spikes', 'Fewest spikes', 'spikes', 1]];
  var burstSet = BUR.map(function (q) { var v = draft[q[0]]; return { label: q[2], sym: { a: 'a', b: 'b', g: 'g', dmin: 'D_min', m: 'm' }[q[0]], value: isFinite(v) ? String(v) : '', text: isFinite(v) ? String(v) : '—', unit: q[3], step: String(q[4]),
    set: function (e) { self._setTh(q[0], e.target.value); }, info: ib(q[1]) }; });
  var computedChips = this._STATS().filter(function (d) { return d[5] <= li; }).map(function (d) { var on = cp.indexOf(d[0]) >= 0;
    return Object.assign(chip(self._statLabel(d), on, function () { var c2 = self._computed().slice(); if (on) { if (c2.length > 1) c2 = c2.filter(function (k) { return k !== d[0]; }); } else c2.push(d[0]); self.setState({ computed: c2 }); }), { info: ib(d[1]) }); });
  // ------------------------------------------------------------ the metadata and the state (G4: plain names; the library's at expert and author)
  var q = String(s.metaQ || '').toLowerCase(), MDg = this._meta();
  // G4b: at the guided and standard layers a value as a person writes it (_pv, as the workbench); at the expert and author
  // layers as Python prints it (C16). G4a: at the guided and standard layers, rows of one group with the same plain name
  // and the same value are shown once; with different values, each row's name is followed by the library's name.
  var natural = function (n) { var U = [['GB', 1e9], ['MB', 1e6], ['kB', 1e3]]; for (var j = 0; j < U.length; j++) if (n >= U[j][1]) return (n / U[j][1]).toFixed(1) + ' ' + U[j][0]; return ''; };
  var plainRow = function (r) { var o = { name: r.name, lib: r.lib, raw: r.raw, v: r.v, isPath: false, pathHead: '', pathTail: '', pathFull: '', hasRows: false, rows: [], keys: [r.lib], depth: r.depth || 0, head: r.head || '', hasHead: false }; if (exp) return o;
    var pv = self._pv(r.lib, r.raw); if (pv.path) { o.v = ''; o.isPath = true; Object.assign(o, self._pathParts(pv.path)); return o; }
    if (pv.rows) { o.v = ''; o.hasRows = true; o.rows = pv.rows.map(function (x) { var P1 = self._subName(r.tail || r.lib, x[0]); return { name: P1.name, v: x[1] + (P1.unit && /^-?[0-9][0-9.\u2009]*$/.test(x[1]) ? ' ' + P1.unit : '') }; }); return o; }
    if (r.lib === 'get_property_keys()') { var ks = self._pyLit(r.raw); if (Array.isArray(ks)) { o.v = ks.map(function (k0) { return self._plainKey("get_property('" + k0 + "')").name; }).join(', '); return o; } }   // the properties by their plain names
    var u = r.unit && /^-?[0-9][0-9.\u2009]*$/.test(pv.t) ? ' ' + r.unit : '', nat = r.unit === 'bytes' && /^\d+$/.test(r.raw) ? natural(Number(r.raw)) : '';
    o.v = pv.t + u + (nat ? ' · ' + nat : ''); return o; };
  var g4a = function (all) { if (exp) return all; var by = {}, out = []; all.forEach(function (r) { var kk = r.depth + '|' + r.name; (by[kk] = by[kk] || []).push(r); });
    all.forEach(function (r) { var B = by[r.depth + '|' + r.name], same = B.every(function (b) { return b.raw === B[0].raw; }); if (B.length === 1) { out.push(r); return; }
      if (same) { if (B[0] === r) out.push(Object.assign({}, r, { keys: B.map(function (b) { return b.lib; }) })); return; }
      out.push(Object.assign({}, r, { name: r.name + ' (' + r.lib + ')' })); }); return out; };
  var metaGroups = MDg.map(function (g) { var rows = g4a(g.rows.map(plainRow)).filter(function (r) { return !q || (r.name + ' ' + r.lib + ' ' + r.v).toLowerCase().indexOf(q) >= 0; });
    var lastD = 0; rows = rows.map(function (r) { var h = r.depth !== lastD && r.depth > 0; lastD = r.depth; return h ? Object.assign({}, r, { hasHead: true }) : r; });
    var colsOk = g.cols ? g.cols.map(function (c, j) { return j === 0 || !q || (c.name + ' ' + c.lib).toLowerCase().indexOf(q) >= 0; }) : null;
    var tab = g.cols ? { head: g.cols.filter(function (c, j) { return colsOk[j]; }), rows: g.table.map(function (r) { return { cells: r.filter(function (c, j) { return colsOk[j]; }).map(function (c, j) { var k0 = g.cols.filter(function (c2, j2) { return colsOk[j2]; })[j].lib; return { v: exp ? c : self._pv(k0, c).t || c }; }) }; }) } : null;
    return { title: g.title, info: ib(g.id), rows: rows, hasRows: rows.length > 0, hasTable: !!tab && tab.head.length > 1, table: tab || { head: [], rows: [] }, on: rows.length > 0 || (!!tab && tab.head.length > 1) }; }).filter(function (g) { return g.on; });
  var RD = D0.recordings[this._recIdx()], ML = this._labels(), stepT = function (c) { var P0 = {}; c.params.forEach(function (x) { P0[x[0]] = x[1]; });
    if (c.name === 'bandpass_filter') return 'Band-pass ' + P0.freq_min.replace('.0', '') + '-' + P0.freq_max.replace('.0', '') + ' Hz, order ' + P0.filter_order;
    if (c.name === 'common_reference') return 'Reference: ' + P0.operator.replace(/'/g, '') + ' per probe row'; return (ML.steps[c.name] || {}).name || self._pretty(c.name); };
  var chain = RD.state.steps.map(function (c, i) { var bp = c.name === 'bandpass_filter', cr = c.name === 'common_reference', after = RD.state.chain[i + 1], pm = (ML.steps[c.name] || {}).params || {};
    return { n: String(i + 1), title: stepT(c), lib: c.name + (after ? ' · ' + after.class : ''), filt: after && after.is_filtered === 'True' ? 'filtered' : '', tag: exp && (bp || cr) ? 'proposed' : '', hasTag: exp && (bp || cr),
      info: bp ? ib('raw_bandpass_hz') : cr ? ib('raw_reference') : ib('state_chain'), kw: c.params.map(function (x) { var P1 = { name: pm[x[0]] || self._pretty(x[0]), unit: '', lib: x[0], raw: x[1], v: x[1] }; return plainRow(P1); }) }; });
  var chainInput = ((ML.steps[RD.state.chain[0].class] || {}).name || RD.state.chain[0].class);
  var bandText = D0.band_hz[0] + '–' + D0.band_hz[1] + ' Hz, order ' + D0.filter_order;
  var det = D0.detection, nH = cnt.hand, nB = cnt.below, nA = cnt.above, TS = ML.tool_steps, stepsRows = [
    { step: TS.detection, what: 'negative peaks beyond ' + det.detect_threshold + ' × the noise level, ' + det.exclude_sweep_ms + ' ms apart', where: 'whole recording', saved: 'saved · 2026-11-29 10:12', info: ib('detect_threshold') },
    { step: TS.spike_trains, what: self._c(C.R.ids.length) + ' electrodes · ' + self._c(C.R.ids.reduce(function (t, e) { return t + C.R.spikes[e].length; }, 0)) + ' spikes', where: 'whole recording', saved: 'saved · 2026-11-29 10:12', info: ib('selected_recording') },
    { step: TS.exclusion, what: nH + ' by hand · ' + nB + ' below ' + C.THETA + ' Hz' + (C.MAXHZ !== null ? ' · ' + nA + ' above' : ''), where: 'whole recording', saved: nH ? 'changed here' : 'none by hand', info: ib('excluded_electrodes') },
    { step: TS.binning + ' and ' + TS.smoothing.toLowerCase(), what: 'the pooled trace · ' + (C.W_SIZE * 1000) + ' ms bins · ' + (C.GAUSS_W * 1000) + ' ms Gaussian', where: 'the raster’s electrodes', saved: provOf.trace.title || '—', info: ib('gaussian_window_s') }];
  // R5: each step after the voltage as a block of rows What / Where / Saved (wrapping), numbered after the preprocessing
  stepsRows = stepsRows.map(function (r, i) { var kv = function (nm, v) { return { name: nm, lib: '', raw: v, v: v, isPath: false, pathHead: '', pathTail: '', pathFull: '', hasRows: false, rows: [], keys: [], depth: 0, head: '', hasHead: false }; };
    return Object.assign({}, r, { n: String(RD.state.steps.length + i + 1), rows: [kv('What', r.what), kv('Where', r.where), kv('Saved', r.saved)] }); });
  // ------------------------------------------------------------ the arrangement page (G6)
  var ARR = this._ARRS(), A = G.A, az = s.azone || null, preset = this._preset(), aspect = G.H / G.W;
  var pct = function (r, Wd, Hd) { return { l: (100 * r.x / Wd).toFixed(2) + '%', t: (100 * r.y / Hd).toFixed(2) + '%', w: (100 * r.w / Wd).toFixed(2) + '%', h: (100 * r.h / Hd).toFixed(2) + '%' }; };
  var miniSlots = C.slotRects(A, 1000, 1000 * aspect, 12).map(function (r) { var p = G.slots[r.id], P2 = pct(r, 1000, 1000 * aspect), n2 = r.id.slice(1);
    return { id: r.id, l: P2.l, t: P2.t, w: P2.w, h: P2.h, label: p ? PNL.panels[p].title : '+', has: !!p, empty: !p, on: az === r.id, bg: az === r.id ? 'var(--sel)' : 'transparent', bd: az === r.id ? 'var(--accent)' : 'var(--line)',
      pick: function () { self.setState({ azone: az === r.id ? null : r.id }); }, clear: function () { self._setLayout(G.arr, C.assign(G.slots, r.id, null)); },
      name: 'Slot ' + n2 + ', ' + (p ? PNL.panels[p].title : 'empty'), clearName: 'Empty slot ' + n2 }; });
  var thumbs = Object.keys(ARR.arrangements).map(function (id) { var A2 = ARR.arrangements[id]; return { id: id, title: A2.title, on: G.arr === id, bd: G.arr === id ? 'var(--accent)' : 'var(--line)', pick: function () { self._pickArr(id); },
    rects: C.slotRects(A2, 100, 62, 4).map(function (r) { var P3 = pct(r, 100, 62); return { l: P3.l, t: P3.t, w: P3.w, h: P3.h }; }) }; });
  var panelList = this._panelIds().map(function (p) { var where = Object.keys(G.slots).filter(function (k) { return G.slots[k] === p; })[0];
    var fits = !az || self._shape(p) !== 'wide' || C.isWide(A, az);   // V1: with a slot picked, the panels that do not fit it are dimmed and cannot be chosen
    return Object.assign(chip(PNL.panels[p].title, !!where, function () { if (az && fits) { self._setLayout(G.arr, C.assign(G.slots, az, p)); self.setState({ azone: null }); } }, !az || !fits), { p: p, at: where ? 'slot ' + where.slice(1) : 'not placed', why: fits ? '' : 'needs a wide place', dim: !fits, dimOp: fits ? '1' : '0.4' }); });
  var presetChips = this._MODES().map(function (m) { return chip(m, !G.own && preset === m, function () { self.setState({ preset: m, arr: null, slots: null, expand: null, showBursts: null, rView: null }); }); })
    .concat([chip('My arrangement', G.own, function () { if (s.mine) self.setState({ arr: s.mine.arr, slots: s.mine.slots, expand: null }); }, !s.mine)]);
  var arrJson = JSON.stringify({ layout: 'analysis', arrangement: G.arr, slots: G.slots }, null, 1);
  // ------------------------------------------------------------ the status bar
  var jobsNow = Object.keys(J).map(function (k) { return J[k].label; });
  var stateChips = [['band-pass', 'band-pass ' + bandText], ['reference', 'reference'], ['detection', 'detection'], ['exclusion', 'exclusion ' + (nH + nB + nA)]].map(function (q2) {
    return { label: q2[1], go: function () { self.setState({ page: 'state', more: null }); } }; });
  // ------------------------------------------------------------ the tutorials
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow());
  var tourItems = TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps, start: function () { self.setState({ tour: { id: t.id, i: 0 }, page: null, ring: null, span: null, win: null, sel: [], focus: null, excl: [], more: null, hover: null }); } }; });
  var ring = tv.on && s.ring && s.ring.key === (tst.id + ':' + tst.i) ? s.ring : null, slot = this._coachSlot(ring), stepNow = tv.on ? TR.step(TT, tst) : null;
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  if (!this._centreCb) this._centreCb = function (el) { self._centreEl = el || null; if (el) self.setState({ cv: (self._s().cv || 0) + 1 }); };
  return {
    setRoot: this._rootCb, setCentre: this._centreCb, pal: pal, font: this._font(), isExpert: exp, isStd: li >= 1, isGuided: li === 0, isAuthor: li === 3,
    // top bar
    modeChips: modeChips, modeInfo: ib('analysis_mode', 'bar'), layerChips: layerChips, palettes: palettes,
    layerNow: ['Guided', 'Standard', 'Expert', 'Author'][li], layerOpen: !!s.layerOpen, toggleLayer: function () { self.setState({ layerOpen: !s.layerOpen, palOpen: false }); },
    layerItems: layerChips.map(function (q2) { return Object.assign({}, q2, { pick: function () { q2.pick(); self.setState({ layerOpen: false }); } }); }),
    palNow: palettes.filter(function (p2) { return p2.on; })[0], palOpen: !!s.palOpen, togglePal: function () { self.setState({ palOpen: !s.palOpen, layerOpen: false }); },
    palItems: palettes.map(function (p2) { return Object.assign({}, p2, { pick: function () { p2.pick(); self.setState({ palOpen: false }); } }); }),
    pauseIcon: s.paused ? 'M6 4l9 5-9 5z' : 'M6 4v10M12 4v10',
    recLabel: touring ? 'tutorial' : recNow, recMany: !touring && UR.length > 1, recOne: touring || UR.length <= 1, recOpen: !!s.recOpen && !touring && UR.length > 1, toggleRec: function () { self.setState({ recOpen: !s.recOpen }); }, recItems: recItems,
    wfLabel: wf[1], wfOpen: !!s.wfOpen, toggleWf: function () { self.setState({ wfOpen: !s.wfOpen }); }, wfItems: wfItems, wfInfo: ib('workflow_kind', 'bar'),
    linkHover: 'Open the preprocessing workbench. In the application the recording, the span, the selection and the exclusions travel with you.',
    explOn: explOn, explLabel: explOn ? 'Explanations on' : 'Explanations off', toggleExpl: function () { self.setState({ explOn: !explOn }); }, explKnob: explOn ? '18px' : '2px', explTrack: explOn ? 'var(--accent)' : 'var(--line)',
    paused: !!s.paused, pauseLabel: s.paused ? 'Resume motion' : 'Pause motion', togglePause: function () { self.setState({ paused: !s.paused }); },
    tourItems: tourItems, tourDataS: segs(TT.data || ''),
    tourOn: tv.on, tTitle: this._plain(tv.title), tCount: tv.on ? 'Step ' + tv.count : '', tStepTitle: tv.stepTitle, tTextS: segs(tv.text),
    tHasAction: tv.hasAction, tWaiting: tv.waiting, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast, tCanBack: tv.on && !tv.isFirst,
    tDo: function () { var a2 = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a2) a2(); },
    tNext: function () { self.setState({ tour: TR.next(TT, tst), ring: null }); }, tBack: function () { self.setState({ tour: TR.prev(TT, tst), ring: null }); },
    tEnd: function () { self.setState({ tour: null, ring: null, span: null, win: null, sel: [], focus: null, excl: [] }); },
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0, coachX: slot.x, coachY: slot.y, coachW: slot.w, coachH: slot.h,
    // body
    bodyCols: page ? '52px ' + sheetW + 'px minmax(0, 1fr)' : '52px minmax(0, 1fr)', rail: rail, sheetOn: !!page, pageTitle: pageTitle, closePage: function () { self.setState({ page: null }); },
    isMeta: page === 'meta', isState: page === 'state', isSettings: page === 'settings', isParams: page === 'params', isArrange: page === 'arrange', isTours: page === 'tours',
    sheetX: sheetX || noX, hasSheetX: !!sheetX, barX: barX || noX, hasBarX: !!barX, xClose: function () { self.setState({ xsel: null }); },
    pn: pn, setCv: { probe: this._cvRef('probe'), map: this._cvRef('map'), well: this._cvRef('well'), stats: this._cvRef('stats'), train: this._cvRef('train'), raster: this._cvRef('raster'), trace: this._cvRef('trace'), isi: this._cvRef('isi'), status: this._cvRef('mark_status') },
    // probe
    legend: legend, selAll: function () { self.setState({ sel: C.sel.all(), lastOp: 'all' }); }, selNone: function () { self.setState({ sel: [], lastOp: 'none' }); }, selInvert: function () { self.setState({ sel: C.sel.invert(self._sel()), lastOp: 'invert' }); },
    selCount: sel.length + ' of ' + C.R.ids.length + ' selected', exclude: function () { self._exclude(self._sel()); }, include: function () { self._include(self._sel()); }, includeAll: function () { self._include(self._excl()); },
    excludeDis: !sel.length, exclCount: cnt.hand + ' excluded', exclInfo: ib('excluded_electrodes', 'probe'), idsChips: [chip('Ids off', !s.probeIds, function () { self.setState({ probeIds: false }); }), chip('Ids on', !!s.probeIds, function () { self.setState({ probeIds: true }); })],
    pZoomIn: function () { self._pZoom(C.BUTTON_STEP); }, pZoomOut: function () { self._pZoom(1 / C.BUTTON_STEP); }, pFit: function () { self._pFit(); }, pZoomText: '×' + PV.k.toFixed(1), pFitOn: PV.k === 1, pZoomMaxOn: PV.k >= C.PROBE_MAX_ZOOM,
    thetaText: C.THETA + ' Hz', maxText: C.MAXHZ === null ? 'off' : C.MAXHZ + ' Hz', thetaInfo: ib('mfr_threshold_hz', 'probe'), maxInfo: ib('mfr_max_hz', 'probe'),
    probeAria: 'The probe: ' + C.R.ids.length + ' electrodes on a grid of ' + C.PITCH + ' µm pitch, row 0 at the bottom; the outline of each says its status. Click picks one, shift-click adds, drag selects a rectangle; arrows move, space toggles, the wheel zooms, 0 fits.',
    // map
    statList: statList, statListP: statListP, propStats: propStats, hasProp: propStats.length > 0, statName: sd[2], statInfo: ib('map_statistic', 'map'), statInfoP: ib('map_statistic'),
    mapModes: mapModes(), modeInfoMap: ib('map_mode', 'map'), modeInfoMapP: ib('map_mode'), smoothChips: smoothChips, smoothInfo: ib('map_smooth_um', 'map'), smoothInfoP: ib('map_smooth_um'),
    rangeChips: rangeChips, rangeInfo: ib('map_color_range'), isFixed: mo.range === 'fixed',
    mapLo: String(typeof s.mapLo === 'number' ? s.mapLo : ''), mapHi: String(typeof s.mapHi === 'number' ? s.mapHi : ''),
    setMapLo: function (e) { var v = Number(e.target.value); if (isFinite(v)) self.setState({ mapLo: v }); }, setMapHi: function (e) { var v = Number(e.target.value); if (isFinite(v)) self.setState({ mapHi: v }); },
    scaleBg: 'linear-gradient(90deg, ' + ramp.join(', ') + ')', scaleLo: S ? sFmt(mo.stat, rg.lo) : '…', scaleHi: S ? sFmt(mo.stat, rg.hi) : '…', scaleUnit: sd[3] === 'share' ? '' : sd[3], scaleHiU: (S ? sFmt(mo.stat, rg.hi) : '…') + (sd[3] === 'share' || !sd[3] ? '' : '\u00a0' + sd[3]),   // S2: a number and its unit never part
    removedText: removedN === null ? '…' : removedN + ' removed',
    mapAria: 'Map of ' + sd[2] + ' on the probe, ' + (mo.mode === 'interp' ? 'interpolated, fading towards the removed electrodes' : 'one cell per electrode') + '; the outline of each electrode says its status.',
    // well and statistics
    wellLine: S ? wellLine : '…', wellCount: S && Wl ? Wl.n + ' of ' + an.length + ' electrodes' : '', wellInfo: ib('stat_well_summary', 'well'), wellInfoP: ib('stat_well_summary'),
    binChips: binChips, kdeChips: kdeChips, kdeInfo: ib('well_smooth', 'well'), kdeInfoP: ib('well_smooth'), statsInfo: ib('stats_boxplot', 'stats'), statsCount: S ? an.length + ' electrodes' : '…', statsCvH: this._statsCvH(), statsVisH: this._statsAvail() ? Math.max(40, this._statsAvail().h) + 'px' : '100%', statsFade: this._statsScrolls() && !this._s().statsEnd, statsScroll: function (ev) { var el = ev && ev.currentTarget, top = el ? el.scrollTop : 0, end = !el || top + el.clientHeight >= el.scrollHeight - 2; if (end !== !!self._s().statsEnd || top !== (self._s().statsTop || 0)) self.setState({ statsEnd: end, statsTop: top }); }, pointsChips: [['all', 'All'], ['beyond', 'Beyond the whiskers']].map(function (q) { return chip(q[1], self._points() === q[0], function () { self.setState({ stats_points: q[0] }); }); }),
    cmpOffered: this._userRecs().length > 1 && !s.tour && this._userRecs().some(function (r) { return r.name === self._recKey(); }), cmpOnNow: this._cmpOn(), cmpInfo: ib('stats_compare', 'stats'), cmpInfoP: ib('stats_compare'),
    cmpChips: this._userRecs().map(function (r) { var on = self._cmpNames().indexOf(r.name) >= 0, open = r.name === self._recKey(); return chip(r.name, on, function () { if (open) return; var L = self._cmpNames().filter(function (n) { return n !== r.name; }); if (!on) L.push(r.name); self.setState({ stats_compare: L }); }, open); }),
    cmpSpans: this._cmpNames().map(function (n) { var r = self._statsRows(n); return (r.out ? n + ' left out: shorter than ' + self._n(self._span()[0]) + ' s' : n + ' ' + self._n(r.span[0]) + '–' + self._n(r.span[1]) + ' s').replace(/ /g, '\u00a0'); }).join(' · '),   // S2: an item never parts
    // train, raster, trace, isi
    trainTitle: focus !== undefined && focus !== null ? 'electrode ' + focus : '—', trainPrev: function () { var i = an.indexOf(focus); self.setState({ focus: an[(i - 1 + an.length) % an.length] }); },
    trainNext: function () { var i = an.indexOf(focus); self.setState({ focus: an[(i + 1) % an.length] }); }, trainStats: S && focus !== undefined ? S[focus].count + ' spikes · ' + S[focus].bcount + ' bursts' : '…',
    orderChips: orderChips, rselChips: rselChips, orderInfo: ib('raster_order', 'raster'), rselInfo: ib('raster_selection', 'raster'), orderInfoP: ib('raster_order'), rselInfoP: ib('raster_selection'),
    rViewChips: rViewChips, rViewChipsP: rViewChips, showBChips: showBChips, showBInfo: ib('stat_burst', 'raster'), showBInfoP: ib('stat_burst'), ovChips: ovChips, ovInfo: ib('gaussian_window_s', 'raster'),
    rawModeChips: rawModeChips, rawModeInfo: ib('raster_selection', 'raster'), hasRawScale: rIsMap && rC !== null, rawCap: C.mapInside(this._win()[0], this._win()[1]) ? 'voltage' : 'voltage, mid-range per cell', rawLo: '-' + rCs + ' µV', rawHi: '+' + rCs + ' µV', rawRamp: 'linear-gradient(to right, ' + [1, 2, 3, 4, 5, 6, 7].map(function (i) { return 'var(--div-' + i + ')'; }).join(', ') + ')',
    fullResText: C.fullRes() ? 'voltage in full detail from ' + C.fullRes()[0].toFixed(2) + ' to ' + C.fullRes()[1].toFixed(2) + ' s; elsewhere the zoom stops at ' + this._rawMin().toFixed(2) + ' s, ' + C.envelope().C + ' columns over the recording' : 'voltage at ' + C.envelope().C + ' columns over the recording; the zoom stops at ' + this._rawMin().toFixed(2) + ' s', hasFullRes: !!C.fullRes() && this._rView() === 'raw', isRawView: this._rView() === 'raw',
    goFullRes: function () { var f2 = C.fullRes(); if (!f2) return; var sp2 = self._span(); if (f2[0] < sp2[0] || f2[1] > sp2[1]) self._setSpan(0, T); self._setV(C.view.norm(self._span(), { z: Math.log2((self._span()[1] - self._span()[0]) / (f2[1] - f2[0])), v0: f2[0] }), 'fullres'); },
    rasterCount: units.length + ' electrodes', libOrder: 'sort_by_depth', libSel: 'unit_ids', libRange: 'time_range', libW: 'window_ms', libB: 'bin_ms', winText: winText,
    zoomIn: function () { self._zoom(C.BUTTON_STEP); }, zoomOut: function () { self._zoom(1 / C.BUTTON_STEP); }, scrollL: function () { self._scroll(-0.5); }, scrollR: function () { self._scroll(0.5); }, fitT: function () { self._fitT(); },
    tFitOn: zT === 1, tMinOn: w[1] - w[0] <= C.MIN_WIN_S + 1e-9 || (this._rView() === 'raw' && !(C.fullRes() && w[0] >= C.fullRes()[0] - 1e-5 && w[1] <= C.fullRes()[1] + 1e-5) && w[1] - w[0] <= Math.min(this._span()[1] - this._span()[0], this._rawMin()) + 1e-9),
    rasterAria: (this._rView() === 'raw' ? 'Raw traces' : 'Raster') + ' of ' + units.length + ' electrodes, one row each, the first at the bottom, from ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. The wheel zooms, drag pans, double-click fits; click a row to pick its electrode.',
    timeAria: 'From ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. The wheel zooms around the pointer, shift and the wheel pans, drag pans, double-click fits.',
    traceUnit: 'spikes per bin per electrode', traceDt: (C.W_SIZE * 1000) + ' ms', traceSigma: (C.GAUSS_W * 1000) + ' ms', wInfo: ib('w_size_s', 'trace'), gInfo: ib('gaussian_window_s', 'trace'), traceOf: units.length + ' electrodes',
    isiW: String(I.window_ms), isiB: String(I.bin_ms), setIsiW: function (e) { self._setIsi('window_ms', e.target.value); }, setIsiB: function (e) { self._setIsi('bin_ms', e.target.value); },
    isiWInfo: ib('isi_window_ms', 'isi'), isiBInfo: ib('isi_bin_ms', 'isi'), isiWInfoP: ib('isi_window_ms'), isiBInfoP: ib('isi_bin_ms'), isiOf: (function () { var u = self._isiUnits(); return u.length > 1 ? 'electrodes ' + u.join(', ') : u.length ? 'electrode ' + u[0] : '—'; })(),
    // bursts and summary
    bViewChips: bViewChips, isList: bView === 'list', isPerEl: bView === 'electrode', burstRows: burstRows, burstMore: fb.length > 200, burstMoreText: (fb.length - 200) + ' more', burstNone: !!S && !fb.length, burstWait: !S,
    burstCount: S ? fb.length + ' bursts · electrode ' + focus : '…', perEl: perEl.slice(0, 144),
    durInfo: ib('burst_duration_s', 'bar'), sizeInfo: ib('burst_size_spikes', 'bar'), bcInfo: ib('stat_burst_count', 'bar'), brInfo: ib('stat_burst', 'bar'), bsInfo: ib('stat_burst_spike_fraction', 'bar'),
    sumRows: sumRows, sumScope: sumScope, copySummary: function () { var t2 = sumRows.map(function (r) { return r.label + '\t' + r.v + '\t' + r.unit; }).join('\n');
      try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText(t2); } catch (e) {} self.setState({ copied: (s.copied || 0) + 1 }); }, copiedText: s.copied ? 'copied' : '',
    // settings page: recording, span, saved results
    recPath: RD.recording.path + '/', recItemsS: recItems, recInfo: ib('selected_recording'), recDur: this._n(T) + ' s', recFile: RD.recording.file,
    spanInfo: ib('recording_span'), t0: String(sp[0]), t1: String(sp[1]), spanMax: String(T), t0Text: this._n(sp[0]) + ' s', t1Text: this._n(sp[1]) + ' s', spanWhole: function () { self._setSpan(0, T); }, spanIsWhole: !s.span,
    setT0: function (e) { var v = Number(e.target.value); self._setSpan(Math.min(v, sp[1] - 0.1), sp[1]); }, setT1: function (e) { var v = Number(e.target.value); self._setSpan(sp[0], Math.max(v, sp[0] + 0.1)); },
    spanLeft: 'calc(19px + (100% - 38px) * ' + (sp[0] / T).toFixed(5) + ')', spanRight: 'calc(19px + (100% - 38px) * ' + (sp[1] / T).toFixed(5) + ')', spanWidth: 'calc((100% - 38px) * ' + ((sp[1] - sp[0]) / T).toFixed(5) + ')',
    setSpanTrack: this._trackRef(),
    cacheInfo: ib('cache_folder'), cachePath: RD.recording.path + '/sbitool_cache/' + RD.recording.name + '/',
    // analysis page
    burstSet: burstSet, thEdit: thEdit, thRo: !thEdit, thProblems: probs.length ? 'not applied: needs ' + probs.join(', ') : '', thBad: probs.length > 0, resetTh: function () { self._resetTh(); }, thIsDefault: !s.th && !s.thDraft,
    computedChips: computedChips,
    // metadata page
    metaGroups: metaGroups, metaQ: String(s.metaQ || ''), setMetaQ: function (e) { self.setState({ metaQ: String(e.target.value || '') }); }, metaNone: !metaGroups.length, showLib: exp,
    // state page
    chain: chain, chainInput: chainInput, chainInputLib: RD.state.chain[0].class, chainInfo: ib('state_chain'), filtInfo: ib('state_is_filtered'), stepsRows: stepsRows, pipeJson: RD.state.pipeline_repr, bandText: bandText,
    // arrangement page
    miniSlots: miniSlots, miniPad: (100 * aspect).toFixed(2) + '%', thumbs: thumbs, panelList: panelList, presetChips: presetChips, arrInfo: ib('panel_arrangement'), presetInfo: ib('arrangement_preset'),
    resetArr: function () { self.setState({ preset: mode, arr: null, slots: null, azone: null, expand: null }); }, arrJson: arrJson, azoneText: az ? 'slot ' + az.slice(1) + ': choose a panel' : 'choose a slot',
    // status bar
    statusRec: (touring ? 'tutorial data' : recNow) + ' · ' + String(Number(T.toFixed(2))) + ' s', statusSpan: 'span ' + sp[0].toFixed(1) + '–' + sp[1].toFixed(1) + ' s', stateChips: stateChips, statusBusy: jobsNow.length > 0,
    statusJob: jobsNow.length ? 'Computing' : ''
  };
}
_data() { if (!this._DD) this._DD = /*DATA*/; return this._DD; }
_labels() { if (!this._ML) this._ML = /*LABELS*/; return this._ML; }
// R8: one way to write a number -- a real number with at most six significant digits, no grouping; a count with thin spaces
_n(x) { return isFinite(x) ? String(Number(Number(x).toPrecision(6))) : '—'; }
_c(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009'); }
_pretty(k) { var t = String(k).replace(/^get_/, '').replace(/[_]+/g, ' ').replace(/\(\)$/, '').trim(); return t.charAt(0).toUpperCase() + t.slice(1); }
// G4: a key of the dump under its plain name (shared/meta_labels.json), else prettified; the library's own name kept
// (the three channel calls are in the shared table since round 3; no alias is needed -- the orchestrator, 2026-11-30)
_plainKey(k) { var L = this._labels().items, n = String(k).replace(/\(segment_index=0\)/, '()'), it = L[k] || L[n]; if (it) return { name: it.name, unit: it.unit || '' };
  // the fallback (R7: no key of the dumps should need it; the check asserts the set stays empty)
  if (!this._FB) this._FB = {}; this._FB[k] = true;
  var m = /^get_property\('(.+)'\)$/.exec(k) || /^get_annotation\('(.+)'\)$/.exec(k) || /^get_probe\(\)\.(.+)$/.exec(k); if (m) return { name: this._pretty(m[1]), unit: '' };
  return { name: this._pretty(k), unit: '' }; }
// a name inside a dictionary value (R7, 'subkeys'): as listed, else under its parent's key, else as a key
_subName(parent, x) { var SK = this._labels().subkeys || {}, I = this._labels().items; if (SK[x]) return { name: SK[x], unit: '' }; var it = I[parent + '.' + x] || I[x]; if (it) return { name: it.name, unit: it.unit || '' };
  if (!this._FB) this._FB = {}; this._FB[parent + '.' + x] = true; return { name: this._pretty(x), unit: '' }; }
// R7, G4c: the provenance's nesting -- each leading 'kwargs.recording.' is one step back into the input; the plain
// name is that of the tail; the depth gives the quiet sub-heading
_provSplit(k) { var N = this._labels().nesting, pre = N.prefix, depth = 0, rest = String(k); while (rest.indexOf(pre) === 0) { depth++; rest = rest.slice(pre.length); }
  var H = N.headings, head = depth < H.length ? H[depth] : H[H.length - 1] + ' ' + depth; return { depth: depth, tail: rest, head: head }; }
// G4b: copied from bench/bench_logic.js (_pyLit, _pv, _pathParts) so that the two layouts write a value alike; two additions:
// an array or a long list printed inside a container ("ndarray, shape (144,), dtype int64", "list of 3 (...)") reads as a count.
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
    if ((m = /^ndarray, shape \(([\d, ]*)\), dtype (\w+)/.exec(s.slice(i)))) { i += m[0].length; return { arr: m[1].split(',').filter(function (x) { return x.trim(); }).map(Number), dtype: m[2] }; }
    if ((m = /^(list|tuple) of (\d+) \(/.exec(s.slice(i)))) { i += m[0].length; var depth = 1; while (i < s.length && depth) { if (s[i] === '(') depth++; else if (s[i] === ')') depth--; i++; } return { many: Number(m[2]) }; }
    if ((m = /^(None|True|False)\b/.exec(s.slice(i)))) { i += m[0].length; return m[1] === 'None' ? null : m[1] === 'True'; }
    if ((m = /^-?(\d+\.?\d*(e[-+]?\d+)?|\.\d+)/i.exec(s.slice(i)))) { i += m[0].length; return /[.e]/i.test(m[0]) ? { f: Number(m[0]) } : Number(m[0]); }
    throw new Error('value at ' + i); };
  var v = val(); ws(); if (i !== s.length) throw new Error('trailing'); return v; }
_pv(key, raw) { var THIN = ' ', DT = { '<f4': 'float32', '<f8': 'float64', '<f2': 'float16', '<i2': 'int16', '<i4': 'int32', '<i8': 'int64', '<u2': 'uint16', '<u4': 'uint32', '|u1': 'uint8', '|i1': 'int8' }, m;
  var num = function (x) { if (typeof x === 'number') { var a = String(Math.abs(x)); if (Math.abs(x) >= 1000) a = a.replace(/\B(?=(\d{3})+(?!\d))/g, THIN); return (x < 0 ? '-' : '') + a; }
    var y = x.f; return Number(y.toPrecision(6)) === y ? String(y) : y.toPrecision(6); };
  var isPath = function (v) { return typeof v === 'string' && (v.charAt(0) === '/' || v.indexOf('<sbitool>') === 0) && v.indexOf('/') >= 0; };
  var scalar = function (v) { if (v === null) return '—'; if (v && (v.arr || v.many !== undefined)) return null; if (v === true) return 'yes'; if (v === false) return 'no'; if (typeof v === 'number' || (v && typeof v.f === 'number')) return num(v);
    if (v && v.dtype !== undefined) return v.dtype; if (typeof v === 'string') return DT[v] || (/^<U/.test(v) ? 'text' : v); return null; };
  var inner = function (x) { if (x && x.arr) return x.arr.length === 1 ? num(x.arr[0]) + (/times/.test(key) ? ' times' : ' values') : x.arr.map(num).join(' × ') + ' values'; if (x && x.many !== undefined) return num(x.many) + ' values';
    var s1 = scalar(x); if (s1 !== null) return s1; var L = Array.isArray(x) ? x : x && x.tuple;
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
// a path cut in its middle when it does not fit: the head shrinks (with an ellipsis), the last two parts stay
_pathParts(p) { var parts = String(p).split('/'), n = parts[parts.length - 1] === '' ? 3 : 2, tail = parts.slice(-n).join('/'), head = String(p).slice(0, String(p).length - tail.length);
  return { pathHead: head, pathTail: tail, pathFull: String(p) }; }
_meta() { var key = this._recKey(); if (!this._MD) this._MD = {}; if (this._MD[key]) return this._MD[key];
  var RD = this._data().recordings[this._recIdx()], M = RD.meta, self = this, classes = RD.state.chain.map(function (c) { return c.class; });
  var kv = function (a) { return a.map(function (q) { var P2 = self._plainKey(q[0]); return { name: P2.name, unit: P2.unit, lib: q[0], raw: q[1], v: q[1] + (P2.unit && /^-?[\d.e+-]+$/.test(q[1]) ? ' ' + P2.unit : '') }; }); };
  var ch = M.channels, cols = ch.cols.map(function (c) { var P2 = self._plainKey(c); return { name: P2.name + (P2.unit ? ' (' + P2.unit + ')' : ''), lib: c }; });
  this._MD[key] = [{ id: 'meta_recording', title: 'Recording', rows: kv(M.recording) },
    { id: 'meta_channels', title: 'Channels', rows: kv(ch.calls), cols: cols, table: ch.rows },
    { id: 'meta_annotations', title: 'Annotations', rows: kv(M.annotations) },
    { id: 'meta_probe', title: 'Probe', rows: kv(M.probe) },
    { id: 'meta_provenance', title: 'Provenance', rows: M.provenance.map(function (q, i) { var sp = self._provSplit(q[0]), P2 = self._plainKey(sp.tail); return { name: P2.name, unit: P2.unit, lib: q[0], raw: q[1], v: q[1] + (P2.unit && /^-?[\d.e+-]+$/.test(q[1]) ? ' ' + P2.unit : ''), depth: sp.depth, head: sp.head, tail: sp.tail, i: i }; })
      .sort(function (x, y) { return x.depth - y.depth || x.i - y.i; }) }];
  return this._MD[key]; }
}
