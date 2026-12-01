class Component extends DCLogic {
// The data-analysis layout (specs/SPEC.md blocks 52 and 74; docs/tool/prototype/frames/shared/CONTRACT.md: the shell
// of a working layout, D-218 "The data-analysis layout", D-221 A1-A8 and G1-G9, rounds 3 and 4, D-223 V1-V8 and
// P1-P9, rounds 6 and 7). PORT of the approved frame docs/tool/prototype/frames/analysis/an_logic.js (its state,
// pages, panels, options and layers) on live data: every number comes from the workbench engine (block 68, 70, 73,
// 74) through block 51's data layer (props.data.get, props.api.call / props.api.job), every drawing is block 72's
// (window.SbiDraw). The page computes geometry only (the arrangement's rectangles, the time view, a pixel width).
// Pure ASCII, LF only.
constructor(props) {
  super(props);
  this.state = { mode: 'Culture', preset: null, arr: null, slots: null, mine: null, expand: null, more: null, page: null, azone: null,
    rec: null, spans: {}, win: null, rawWin: null, sel: [], focus: null, hover: null, rect: null,
    mapStat: null, mapMode: 'cells', mapSmooth: 0, mapRange: 'data', mapLo: null, mapHi: null, wellBins: 20, wellSmooth: 0,
    rOrder: 'id', rSel: 'all', rView: null, showBursts: null, overlay: false, raw_mode: 'auto', isiW: 100, isiB: 1,
    computed: null, stats_points: 'all', stats_compare: null, statsTop: 0, statsEnd: false, burstView: 'list', probeIds: false,
    metaQ: '', xsel: null, xat: 'sheet', drafts: {}, setErr: {}, detecting: false, detectErr: null, wfOpen: false, recOpen: false,
    tables: null, tablesErr: null, cv: 0, drawn: 0 };
  try { var m = JSON.parse(localStorage.getItem('sbitool.analysis.arrangement') || 'null'); if (m && m.arr && m.slots) this.state.mine = m; } catch (e) { /* storage refused */ }
  this._chain = Promise.resolve(); this._engCur = null; this._CV = {}; this._hits = {}; this._snaps = {}; this._raf = 0; this._t0 = 0;
  this._diag = { panels: {}, calls: [], refused: [] };
  var A = typeof window !== 'undefined' ? (window.__app = window.__app || {}) : {}; A.analysis = this._diag;
  var self = this;
  this._refs = {};
  this.setCentre = function (el) { self._centreEl = el || null; if (el) self.setState({ cv: self.state.cv + 1 }); };
  this.setRoot = function (el) { self._root = el || null; };
  this.setScv = function (el) { var had = !!self._scvEl; self._scvEl = el || null; if (el && !had) self.setState({ cv: self.state.cv + 1 }); };
}
// ------------------------------------------------------------------ the shared tables and the engine
componentDidMount() {
  var self = this, get = function (n) { return fetch('/web/shared/' + n + '.json', { cache: 'no-store' }).then(function (r) { return r.json(); }); };
  Promise.all([get('panels'), get('arrangements'), get('meta_labels'), get('explain')]).then(function (v) {
    self.setState({ tables: { panels: v[0], arrs: v[1], labels: v[2], explain: v[3] } }); },
    function (err) { self.setState({ tablesErr: String(err) }); });
  this._onKey = function (ev) { if (ev.key === 'Escape' && self._esc()) ev.preventDefault(); };
  this._onResize = function () { self.setState({ cv: self.state.cv + 1 }); };
  document.addEventListener('keydown', this._onKey);
  window.addEventListener('resize', this._onResize);
}
componentWillUnmount() {
  document.removeEventListener('keydown', this._onKey); window.removeEventListener('resize', this._onResize);
  if (this._raf) cancelAnimationFrame(this._raf); this._raf = 0; if (this._rwT) clearTimeout(this._rwT);
  var self = this; Object.keys(this._CV).forEach(function (k) { self._detach(k); });
}
componentDidUpdate() { this._redraw(); this._debounceRaw(); }
_s() { return this.state; }
_T() { return this.state.tables; }
_api() { return this.props.api; }
_data() { return this.props.data; }
_eng() { return this.props.engine || 'workbench'; }
// every engine call goes through one queue: the engine has one current recording (block 68 open), so a call is made
// after the recording it is about is opened, and nothing else runs between the two
_q(fn) { var p = this._chain.then(fn, fn); this._chain = p.catch(function () {}); return p; }
_ensure(rec) { var self = this; if (!rec || this._engCur === rec) return Promise.resolve();
  return this._api().call(this._eng(), 'open', { name: rec }).then(function (d) { self._engCur = rec; return d; }); }
_log(method, args) { this._diag.calls.push({ method: method, args: JSON.parse(JSON.stringify(args || {})), rec: this._rec() }); }
_call(method, args, rec) { var self = this; this._log(method, args);
  return this._q(function () { return self._ensure(rec).then(function () { return self._api().call(self._eng(), method, args || {}); }); }); }
_job(method, args, rec) { var self = this; this._log(method, args);
  return this._q(function () { return self._ensure(rec).then(function () { return self._api().job(self._eng(), method, args || {}); }); }); }
// a data key: "<family>?<recording>|<the call's arguments>"; data.previous(key) keeps the family's last value (V7)
_key(fam, args) { return fam + '?' + (this._rec() || '') + '|' + JSON.stringify(args || {}); }
_get(fam, method, args, job) { var self = this, rec = this._rec(), k = this._key(fam, args);
  var e = this._data().get(k, function () { return job ? self._job(method, args, rec) : self._call(method, args, rec); });
  if (e.state === 'error') this._diag.refused.push(fam + ': ' + e.error);
  return { state: e.state, value: e.value, error: e.error, key: k, prev: this._data().previous(k) }; }
// the value to draw: the ready one, else the family's previous one (dimmed under the waiting mark)
_use(e) { return e ? (e.state === 'ready' ? e.value : e.prev) : undefined; }
// what a change of the settings made stale (block 68's names) -> the families of the data layer it invalidates
_STALE() { var ALL = ['status', 'stats', 'spikes', 'bursts', 'bsizes', 'map', 'kde', 'hist', 'box1', 'boxes', 'sum', 'isi', 'trace', 'raw'];
  return { spikes: ALL, statistics: ['status', 'stats', 'map', 'kde', 'hist', 'box1', 'boxes', 'sum', 'bursts', 'bsizes'], regions: ['status', 'trace'], trace: ['trace'], windows: [] }; }
_invalidate(names) { var D = this._data(), S = this._STALE(), fams = { desc: 1, state: 1 };
  names.forEach(function (n) { (S[n] || []).forEach(function (f) { fams[f] = 1; }); });
  Object.keys(fams).forEach(function (f) { D.invalidate(f + '?'); }); }
// a setting sent to the engine (block 68 set_settings): the stale names invalidate; a refusal is shown beside the
// control (setErr[ctl]) and the control goes back to the value in force (its draft is dropped)
_setSettings(ctl, changes) { var self = this, d = Object.assign({}, this.state.drafts); delete d[ctl];
  return this._call('set_settings', { changes: changes }, this._rec()).then(function (stale) {
    var e = Object.assign({}, self.state.setErr); delete e[ctl]; self._invalidate(stale || []); self.setState({ setErr: e, drafts: d }); },
    function (err) { var e = Object.assign({}, self.state.setErr); e[ctl] = err && err.error ? err.error : String(err); self.setState({ setErr: e, drafts: d }); }); }
_detect() { var self = this; if (this.state.detecting) return; this.setState({ detecting: true, detectErr: null });
  this._job('detect', {}, this._rec()).then(function () { self._invalidate(['spikes']); self.setState({ detecting: false }); },
    function (err) { self.setState({ detecting: false, detectErr: err && err.error ? err.error : String(err) }); }); }
// ------------------------------------------------------------------ the recording, its description, the span
_recList() { var self = this, e = this._data().get('recs?', function () { self._log('recordings', {}); return self._q(function () { return self._api().call(self._eng(), 'recordings', {}); }); });
  return e.state === 'ready' ? e.value : null; }
// the recording: the one chosen here, else the engine's current one (the recording travels between the two layouts), else the first
_rec() { var self = this, L = this._recList(), r = this.state.rec; if (!L || !L.length) return null;
  if (L.some(function (x) { return x.name === r; })) return r;
  var open = L.filter(function (x) { return x.open; }); if (!open.length) return L[0].name; if (open.length === 1) return open[0].name;
  var c = this._data().get('cur?', function () { self._log('describe', {}); return self._q(function () { return self._api().call(self._eng(), 'describe', {}); }); });
  if (c.state === 'computing') return null;
  var nm = c.state === 'ready' && c.value ? c.value.name : null; return L.some(function (x) { return x.name === nm; }) ? nm : L[0].name; }
_desc() { var self = this, rec = this._rec(); if (!rec) return null; var k = 'desc?' + rec;
  var e = this._data().get(k, function () { self._log('open', { name: rec }); return self._q(function () { return self._api().call(self._eng(), 'open', { name: rec }).then(function (d) { self._engCur = rec; return d; }); }); });
  return e.state === 'ready' ? e.value : this._data().previous(k) || null; }
_kind() { var d = this._desc(); return d ? d.kind : null; }
_detected() { var d = this._desc(); return !!d && (d.kind === 'spikes' || !!(d.detected && d.detected.scope)); }
_TT() { var d = this._desc(); return d ? d.duration_s : 1; }
// the span: [t0, t1) of every statistic (G5); with only a preview in force, inside the preview's span (block 68)
_bounds() { var d = this._desc(), T = this._TT(); if (d && d.detected && d.detected.scope === 'span') return d.detected.span; return [0, T]; }
_span() { var b = this._bounds(), s = this.state.spans[this._rec() || ''];
  return s && s[0] >= b[0] - 1e-9 && s[1] <= b[1] + 1e-9 && s[0] < s[1] ? s : [b[0], b[1]]; }
_setSpan(t0, t1) { var b = this._bounds(); t0 = Number(t0); t1 = Number(t1); if (!isFinite(t0) || !isFinite(t1)) return;
  t0 = Math.max(b[0], Math.min(b[1] - 0.1, t0)); t1 = Math.max(t0 + 0.1, Math.min(b[1], t1)); if (b[1] - t1 < 0.05) t1 = b[1]; if (t0 - b[0] < 0.05) t0 = b[0];
  t0 = Math.round(t0 * 1000) / 1000; if (t1 !== b[1]) t1 = Math.round(t1 * 1000) / 1000;
  var sp = Object.assign({}, this.state.spans); sp[this._rec()] = [t0, t1]; this.setState({ spans: sp, win: null }); }
_spanArgs() { var sp = this._span(); return { t0: sp[0], t1: sp[1] }; }
// ------------------------------------------------------------------ the data each panel needs (keys: family + arguments)
_status() { return this._detected() ? this._get('status', 'status', {}) : null; }
_statusMap() { var e = this._status(), v = this._use(e); return v ? v.status : null; }
_ids() { var d = this._desc(); return d ? d.electrodes.slice() : []; }
_okIds() { var st = this._statusMap(); if (!st) return this._ids(); return this._ids().filter(function (e) { return st[String(e)] === 'ok'; }); }
_stats() { return this._detected() ? this._get('stats', 'statistics', this._spanArgs()) : null; }
_spikesE() { return this._detected() ? this._get('spikes', 'spikes', this._spanArgs()) : null; }
_burstsE() { return this._detected() ? this._get('bursts', 'bursts', this._spanArgs()) : null; }
// ------------------------------------------------------------------ the electrodes the panels are about
_sel() { var ids = this._ids(); return this.state.sel.filter(function (e) { return ids.indexOf(e) >= 0; }); }
_focus() { var s = this.state, ids = this._ids(), ok = this._okIds(); if (s.focus !== null && ids.indexOf(s.focus) >= 0) return s.focus;
  var sel = this._sel(); if (sel.length) return sel[0];
  var S = this._use(this._stats()); if (!S || !ok.length) return ok.length ? ok[0] : null;   // the analysed electrode with the most spikes (the engine's n)
  return ok.slice().sort(function (a, b) { var na = (S[String(a)] || {}).n || 0, nb = (S[String(b)] || {}).n || 0; return nb - na || a - b; })[0]; }
_units() { var s = this.state, ok = this._okIds(), sel = this._sel(), base = s.rSel === 'selected' ? sel.filter(function (e) { return ok.indexOf(e) >= 0; }) : ok, d = this._desc();
  if (s.rOrder === 'position' && d && d.grid) { var c = d.grid.cell; return base.slice().sort(function (a, b) { var A = c[String(a)], B = c[String(b)]; return (A[0] - B[0]) || (A[1] - B[1]) || a - b; }); }
  return base.slice().sort(function (a, b) { return a - b; }); }
_isiUnits() { var sel = this._sel(), f = this._focus(); if (sel.length > 1) return sel.slice(0, 4); return f !== null && f !== undefined ? [f] : []; }
// ------------------------------------------------------------------ the statistics (T9: names and units of texts/explain.json)
_STATS() { return [['n', 'stat_spike_count', 'Spike count', 'spikes', 'seq1', 0], ['rate_hz', 'stat_firing_rate', 'Firing rate', 'Hz', 'seq1', 0],
  ['isi_cv', 'stat_cv_isi', 'Variability of the intervals (CV)', '', 'seq3', 1], ['mean_isi_s', 'stat_mean_isi', 'Mean interval between spikes', 's', 'seq3', 1],
  ['burst_rate_per_min', 'stat_burst', 'Burst rate', 'bursts/min', 'seq2', 0], ['burst_count', 'stat_burst_count', 'Burst count', 'bursts', 'seq2', 1],
  ['burst_spike_fraction', 'stat_burst_spike_fraction', 'Share of spikes in bursts', '', 'seq2', 1]]; }
_statDef(k) { return this._STATS().filter(function (d) { return d[0] === k; })[0]; }
_statLabel(d) { return d[2] + (d[3] ? ' [' + d[3] + ']' : ''); }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this.props.layer) < 0 ? 0 : ['guided', 'standard', 'expert', 'author'].indexOf(this.props.layer); }
_computed() { var c = this.state.computed; return Array.isArray(c) ? c : this._STATS().map(function (d) { return d[0]; }); }
_fmt(k, x) { if (x === null || x === undefined || (typeof x === 'number' && !isFinite(x))) return '\u2014';
  if (k === 'n' || k === 'burst_count' || k === 'size') return String(x);
  if (k === 'rate_hz' || k === 'burst_rate_per_min') return x >= 100 ? x.toFixed(0) : x >= 10 ? x.toFixed(1) : x >= 1 ? x.toFixed(2) : x.toFixed(3);
  if (k === 'isi_cv' || k === 'burst_spike_fraction') return x.toFixed(2);
  if (k === 'mean_isi_s' || k === 't') return x >= 1 ? x.toFixed(2) : x.toFixed(3);
  return String(Number(Number(x).toPrecision(3))); }
_n(x) { return isFinite(x) ? String(Number(Number(x).toPrecision(6))) : '\u2014'; }
_c(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009'); }
_mapOpts() { var s = this.state, li = this._li(), cp = this._computed(), mode = this._mode(), ok = this._STATS().filter(function (d) { return d[5] <= li && cp.indexOf(d[0]) >= 0; }).map(function (d) { return d[0]; });
  var dflt = mode === 'Bursts' && ok.indexOf('burst_rate_per_min') >= 0 ? 'burst_rate_per_min' : ok.indexOf('rate_hz') >= 0 ? 'rate_hz' : ok[0];
  return { stat: ok.indexOf(s.mapStat) >= 0 ? s.mapStat : dflt, mode: s.mapMode === 'interp' ? 'interp' : 'cells', smooth: li >= 1 ? s.mapSmooth : 0,
    range: li >= 1 && s.mapRange === 'fixed' ? 'fixed' : 'data', lo: s.mapLo, hi: s.mapHi }; }
// ------------------------------------------------------------------ analyses, presets, the arrangement (G6, G7, V1, V8)
_MODES() { return ['Culture', 'Spikes', 'Bursts']; }
_mode() { return this._MODES().indexOf(this.state.mode) >= 0 ? this.state.mode : 'Culture'; }
_preset() { var p = this.state.preset || this._mode(), T = this._T(); return T && T.panels.presets.analysis[p] ? p : this._mode(); }
_views() { var T = this._T(); return T ? T.panels.presets.analysis[this._preset()].views || {} : {}; }
_shape(p) { var T = this._T(), q = T && T.panels.panels[p]; return q ? q.shape || 'free' : 'free'; }
_panelIds() { return ['probe', 'map', 'well', 'stats', 'raster', 'trace', 'train', 'isi', 'bursts', 'summary']; }
_slotRects(A, W, H, gap) { var out = [], k = 0;   // PORT of an_core.js slotRects (columns and bands, V1)
  if (A.bands) { var y = 0, th = H - gap * (A.bands.length - 1);
    A.bands.forEach(function (b, bi) { var h = b[0] * th, x = 0, tw = W - gap * (b[1].length - 1);
      b[1].forEach(function (f) { k++; out.push({ id: 's' + k, x: x, y: y, w: f * tw, h: h, band: bi }); x += f * tw + gap; }); y += h + gap; }); return out; }
  var x0 = 0, cols = A.columns, tw2 = W - gap * (cols.length - 1);
  cols.forEach(function (col, ci) { var w = col[0] * tw2, yy = 0, th2 = H - gap * (col[1].length - 1);
    col[1].forEach(function (f) { k++; out.push({ id: 's' + k, x: x0, y: yy, w: w, h: f * th2, col: ci }); yy += f * th2 + gap; }); x0 += w + gap; });
  return out; }
_isWide(A, sid) { return (A.wide_slots || []).indexOf(sid) >= 0; }
// PORT of an_core.js layoutPanels (G7: a panel of fixed aspect is as tall as it needs; the height it leaves goes below)
_layoutPanels(A, slots, W, H, gap, need) { var rects = this._slotRects(A, W, H, gap), out = {};
  if (A.bands) { var byB = {}; rects.forEach(function (r) { (byB[r.band] = byB[r.band] || []).push(r); });
    var carry = 0, y = 0; Object.keys(byB).sort(function (a, b) { return a - b; }).forEach(function (bi) { var R0 = byB[bi], bh = R0[0].h + carry, fixed = true, tallest = 0, any = false;
      R0.forEach(function (r) { var p = slots[r.id] || null; if (!p) return; any = true; var want = need(p, r.w); if (want === null) fixed = false; else tallest = Math.max(tallest, Math.min(want, bh)); });
      var use = !any ? 0 : fixed && tallest < bh ? tallest : bh;
      R0.forEach(function (r) { var p = slots[r.id] || null, want = p ? need(p, r.w) : null, ph = p ? (want !== null && want < use ? want : use) : 0;
        out[r.id] = { slot: r.id, panel: p, x: r.x, y: y, w: r.w, h: ph }; });
      carry = bh - use; y += use + (any ? gap : 0); }); return out; }
  var byCol = {}; rects.forEach(function (r) { (byCol[r.col] = byCol[r.col] || []).push(r); });
  Object.keys(byCol).forEach(function (ci) { var carry2 = 0, y2 = byCol[ci][0].y;
    byCol[ci].forEach(function (r) { var h = r.h + carry2, p = slots[r.id] || null, ph = h;
      if (p) { var want = need(p, r.w); if (want !== null && want < h) ph = want; } else ph = 0;
      out[r.id] = { slot: r.id, panel: p, x: r.x, y: y2, w: r.w, h: ph }; carry2 = h - ph; y2 += ph + (p ? gap : 0); }); });
  return out; }
_assign(slots, sid, panel) { var o = {}; Object.keys(slots).forEach(function (k) { if (slots[k] && slots[k] !== panel && k !== sid) o[k] = slots[k]; }); if (panel) o[sid] = panel; return o; }
_reflow(slots, A) { var self = this, ord = Object.keys(slots).sort(function (a, b) { return +a.slice(1) - +b.slice(1); }).map(function (k) { return slots[k]; }).filter(Boolean), o = {}, ids = [];
  for (var i = 1; i <= A.n_slots; i++) ids.push('s' + i);
  var wideS = ids.filter(function (k) { return self._isWide(A, k); }), wp = ord.filter(function (p) { return self._shape(p) === 'wide'; }), op = ord.filter(function (p) { return self._shape(p) !== 'wide'; });
  wp.forEach(function (p, j) { if (j < wideS.length) o[wideS[j]] = p; });
  var rest = ids.filter(function (k) { return !o[k]; }); op.forEach(function (p, j) { if (j < rest.length) o[rest[j]] = p; }); return o; }
_fit(slots, A) { var self = this, o = {}; Object.keys(slots).forEach(function (k) { var p = slots[k]; if (!p || +k.slice(1) > A.n_slots) return; if (self._shape(p) === 'wide' && !self._isWide(A, k)) return; o[k] = p; }); return o; }
_layoutNow() { var s = this.state, T = this._T(), AR = T.arrs.arrangements;
  if (s.slots && s.arr && AR[s.arr]) return { arr: s.arr, slots: this._fit(s.slots, AR[s.arr]), own: true };
  var P = T.panels.presets.analysis[this._preset()]; return { arr: P.arrangement, slots: this._fit(P.slots, AR[P.arrangement]), own: false }; }
_centreBox() { var el = this._centreEl, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : null;
  return r && r.width > 50 && r.height > 50 ? [Math.round(r.width) - 18, Math.round(r.height) - 18] : [1370, 760]; }
// G7: the probe and the map keep the probe's aspect: header 38 + the drawing + the foot(s)
_gridRC() { var d = this._desc(), g = d && d.grid; return g ? [g.rows, g.cols] : [1, 1]; }
_drawH(w) { var g = this._gridRC(), cs = Math.max(4, Math.floor((w - 2 - 4) / g[1])); return cs * g[0] + 4; }
_needH(p, w) { if (p !== 'probe' && p !== 'map') return null; var lh = this._legendH(w); return 38 + this._drawH(w) + lh + (p === 'map' ? this._footH(w) : 0) + 2; }
_pack(widths, room, gap) { var lines = 1, x = 0; widths.forEach(function (iw) { if (x > 0 && x + gap + iw > room) { lines++; x = iw; } else x += (x > 0 ? gap : 0) + iw; }); return lines; }
_legendItems() { var c = this._counts(); return this._legendDefs().map(function (q) { return (c ? c[q[0]] : 0) + ' ' + q[1]; }); }
_legendH(w) { var n = this._pack(this._legendItems().map(function (t) { return 16 + t.length * 6.2; }), Math.max(40, w - 22), 12); return n === 1 ? 28 : 10 + 18 * n + 2 * (n - 1); }
_footH(w) { var d = this._statDef(this._mapOpts().stat) || ['', '', '', ''], sc = w - 2 <= 200 ? 36 : 72;
  var n = this._pack([d[2].length * 6.2, 7 * 6.8, sc, (8 + d[3].length) * 6.8, 11 * 6.8], Math.max(40, w - 22), 8); return n === 1 ? 28 : 10 + 18 * n + 2 * (n - 1); }
_geo() { var self = this, L = this._layoutNow(), A = this._T().arrs.arrangements[L.arr], b = this._centreBox();
  return { arr: L.arr, A: A, slots: L.slots, own: L.own, W: b[0], H: b[1], rects: this._layoutPanels(A, L.slots, b[0], b[1], 6, function (p, w) { return self._needH(p, w); }) }; }
_placed() { var g = this._geo().rects, o = {}; Object.keys(g).forEach(function (z) { if (g[z].panel) o[g[z].panel] = g[z]; }); return o; }
_expand() { var x = this.state.expand; return x && this._placed()[x] ? x : null; }
_shown(p) { var x = this._expand(); return x ? x === p : !!this._placed()[p]; }
_setLayout(arr, slots) { var m = { arr: arr, slots: slots }; try { localStorage.setItem('sbitool.analysis.arrangement', JSON.stringify(m)); } catch (e) { /* storage refused */ }
  this.setState({ arr: arr, slots: slots, mine: m, expand: null }); }
_pickArr(id) { var L = this._layoutNow(); this._setLayout(id, this._reflow(L.slots, this._T().arrs.arrangements[id])); }
_pickMode(m) { this.setState({ mode: m, preset: m, arr: null, slots: null, expand: null, more: null, showBursts: null, rView: null, mapStat: null }); }
_legendDefs() { var d = this._desc(), mx = d && d.settings && d.settings.extraction ? d.settings.extraction.mfr_max_hz : null;
  return [['ok', 'analysed', 'var(--ok)', ''], ['hand', 'excluded', 'var(--flag)', ''], ['below', 'below threshold', 'var(--muted)', '3 2']].concat(mx !== null && mx !== undefined ? [['above', 'above threshold', 'var(--accent3)', '1 2']] : []); }
_counts() { var e = this._status(), v = this._use(e); return v ? v.counts : null; }
// ------------------------------------------------------------------ the raster's views (A2, A3, A5, R6)
_isRaw() { return this._kind() === 'raw'; }
_rView() { var v = this.state.rView; if (v !== 'raw' && v !== 'raster') v = this._views().raster_view; return v === 'raw' && this._isRaw() ? 'raw' : 'raster'; }
_showBursts() { var s = this.state; return s.showBursts !== null && s.showBursts !== undefined ? !!s.showBursts : !!this._views().show_bursts; }
// ------------------------------------------------------------------ the time view (PORT of an_core.js view: zoom, pan, fit)
_VW() { var MIN = 0.005, qz = function (z) { return Math.round(z * 1e9) / 1e9; }, qt = function (t) { return Math.round(t * 1e6) / 1e6 + 0; };
  var V = { zmax: function (sp) { return Math.log2((sp[1] - sp[0]) / MIN); }, len: function (sp, W) { return W.z === 0 ? sp[1] - sp[0] : (sp[1] - sp[0]) * Math.pow(2, -W.z); } };
  V.norm = function (sp, W) { var z = Number(W && W.z), v0 = Number(W && W.v0); if (!isFinite(z)) z = 0; if (!isFinite(v0)) v0 = sp[0];
    z = qz(Math.max(0, Math.min(V.zmax(sp), z))); var o = { z: z, v0: 0 }, L = V.len(sp, o); v0 = qt(v0); if (v0 + L > sp[1]) v0 = sp[1] - L; if (v0 < sp[0]) v0 = sp[0]; o.v0 = v0; return o; };
  V.win = function (sp, W) { var o = V.norm(sp, W); return o.z === 0 ? [sp[0], sp[1]] : [o.v0, o.v0 + V.len(sp, o)]; };
  V.zoomAt = function (sp, W, f, tA) { var o = V.norm(sp, W), L = V.len(sp, o), u = (tA - o.v0) / L, o2 = { z: qz(Math.max(0, Math.min(V.zmax(sp), o.z + Math.log2(f)))), v0: 0 };
    o2.v0 = tA - u * V.len(sp, o2); return V.norm(sp, o2); };
  V.pan = function (sp, W, dt) { var o = V.norm(sp, W); return V.norm(sp, { z: o.z, v0: o.v0 + dt }); };
  return V; }
_V() { var w = this.state.win; return w && w.rk === this._rec() ? this._VW().norm(this._span(), w) : { z: 0, v0: this._span()[0] }; }
_win() { return this._VW().win(this._span(), this._V()); }
_setV(V) { this.setState({ win: Object.assign(this._VW().norm(this._span(), V), { rk: this._rec() }) }); }
_zoom(f, tA) { var w = this._win(); if (tA === undefined || tA === null || !isFinite(tA)) tA = (w[0] + w[1]) / 2; this._setV(this._VW().zoomAt(this._span(), this._V(), f, tA)); }
_scroll(frac) { var w = this._win(); this._setV(this._VW().pan(this._span(), this._V(), frac * (w[1] - w[0]))); }
_fitT() { this.setState({ win: null }); }
// the raw view is asked for the time view the user settled on (250 ms after the last change), not for every step of a drag
_debounceRaw() { var self = this, w = this._win(), r = this.state.rawWin; if (r && r[0] === w[0] && r[1] === w[1] && r[2] === this._rec()) return;
  if (this._rwT) clearTimeout(this._rwT); this._rwT = setTimeout(function () { self._rwT = null; self.setState({ rawWin: [w[0], w[1], self._rec()] }); }, r ? 250 : 0); }
_rawArgs() { var r = this.state.rawWin, w = r && r[2] === this._rec() ? [r[0], r[1]] : this._win(), b = this._box('raster');
  var px = window.SbiDraw.timePlot({ x: 0, y: 0, w: b[0], h: b[1] }).px; return { t0: w[0], t1: w[1], n_px: px, electrodes: this._units().slice().sort(function (a, b2) { return a - b2; }) }; }
// ------------------------------------------------------------------ the canvases: refs, pointer, drawing
_box(kind) { var c = this._CV[kind], r = c && c.el.getBoundingClientRect ? c.el.getBoundingClientRect() : { width: 600, height: 300 };
  return [Math.max(60, Math.round(r.width)), Math.max(40, Math.round(r.height))]; }
_cvRef(kind) { var self = this; if (!this._refs[kind]) this._refs[kind] = function (el) { if (el) self._attach(kind, el); else self._detach(kind); }; return this._refs[kind]; }
_attach(kind, el) { var self = this; if (this._CV[kind] && this._CV[kind].el === el) return; this._detach(kind);
  var L = {}, pos = function (ev) { var r = el.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  L.pointermove = function (ev) { var p = pos(ev); self._pMove(kind, p[0], p[1], ev); };
  L.pointerleave = function () { self._drag = null; if (self.state.hover) self.setState({ hover: null }); };
  L.pointerdown = function (ev) { var p = pos(ev); try { if (el.setPointerCapture) el.setPointerCapture(ev.pointerId); } catch (e) { /* none */ } self._drag = { kind: kind, a: p, b: p, moved: false, V: self._V(), multi: !!(ev.shiftKey || ev.ctrlKey || ev.metaKey) }; };
  L.pointerup = function (ev) { var p = pos(ev); self._pUp(kind, p[0], p[1]); };
  if (kind === 'raster' || kind === 'trace' || kind === 'train') {
    L.wheel = function (ev) { ev.preventDefault(); var p = pos(ev), w = self._win(), D = window.SbiDraw, b = self._box(kind), X = D.time({ x: 0, y: 0, w: b[0], h: b[1] }, w[0], w[1]);
      if (ev.shiftKey || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) { self._setV(self._VW().pan(self._span(), self._V(), (ev.shiftKey ? ev.deltaY || ev.deltaX : ev.deltaX) / X.px * (w[1] - w[0]))); return; }
      var px = Math.max(-300, Math.min(300, ev.deltaMode === 1 ? ev.deltaY * 33.333 : ev.deltaY)); self._zoom(Math.pow(1.25, -px / 100), X.inv(Math.max(X.x0, Math.min(X.x1, p[0])))); };
    L.dblclick = function () { self._fitT(); };
    L.keydown = function (ev) { var k = ev.key; if (k === 'ArrowLeft') self._scroll(-0.25); else if (k === 'ArrowRight') self._scroll(0.25); else if (k === '+' || k === '=') self._zoom(2); else if (k === '-') self._zoom(0.5); else if (k === '0') self._fitT(); else return; ev.preventDefault(); };
  }
  Object.keys(L).forEach(function (t) { if (L[t]) el.addEventListener(t, L[t], t === 'wheel' ? { passive: false } : false); });
  this._CV[kind] = { el: el, L: L }; this._redraw(); }
_detach(kind) { var c = this._CV[kind]; if (!c) return; Object.keys(c.L).forEach(function (t) { if (c.L[t]) c.el.removeEventListener(t, c.L[t]); }); delete this._CV[kind]; delete this._snaps[kind]; }
_pMove(kind, x, y) { var d = this._drag;
  if (d && d.kind === kind) { if (Math.abs(x - d.a[0]) + Math.abs(y - d.a[1]) > 4) d.moved = true; d.b = [x, y];
    if (d.moved && (kind === 'raster' || kind === 'trace' || kind === 'train')) { var b = this._box(kind), w = this._VW().win(this._span(), d.V), X = window.SbiDraw.time({ x: 0, y: 0, w: b[0], h: b[1] }, w[0], w[1]);
      this._setV(this._VW().pan(this._span(), d.V, -(x - d.a[0]) / X.px * (w[1] - w[0]))); return; }
    if (d.moved && kind === 'probe') { this.setState({ rect: [Math.min(d.a[0], x), Math.min(d.a[1], y), Math.max(d.a[0], x), Math.max(d.a[1], y)] }); return; } }
  this._hoverAt(kind, x, y); }
_pUp(kind, x, y) { var d = this._drag, H = this._hits[kind]; this._drag = null; if (!d || d.kind !== kind) return;
  if (d.moved && kind === 'probe' && H && H.cells) { var r = [Math.min(d.a[0], x), Math.min(d.a[1], y), Math.max(d.a[0], x), Math.max(d.a[1], y)], cs = H.geo.cs;
    var inR = H.cells.filter(function (q) { return q.x < r[2] && q.x + cs > r[0] && q.y < r[3] && q.y + cs > r[1]; }).map(function (q) { return q.e; });
    var sel = d.multi ? this._sel().concat(inR.filter(function (e) { return this.indexOf(e) < 0; }, this._sel())) : inR; this.setState({ sel: sel, rect: null }); return; }
  if (d.moved) return;
  var hit = H && H.at ? H.at(x, y) : null, e = hit && hit.e !== undefined ? +hit.e : null;
  if (kind === 'probe' || kind === 'map' || kind === 'raster') { if (e === null) { if (!d.multi && kind !== 'raster') this.setState({ sel: [], rect: null }); return; }
    var cur = this._sel(), nx = d.multi ? (cur.indexOf(e) >= 0 ? cur.filter(function (q) { return q !== e; }) : cur.concat([e])) : [e];
    this.setState({ sel: nx, focus: e, rect: null }); } }
_holeWord(k) { return { hand: 'excluded by hand', below: 'below the lower threshold', above: 'above the upper threshold', undef: 'undefined here' }[k] || ''; }
_hoverAt(kind, x, y) { var H = this._hits[kind], text = null, st = this._statusMap() || {};
  if (H && H.at) { var q = H.at(x, y);
    if (q) {
      if (kind === 'probe') { var sv = this._use(this._status()), r = sv && sv.rate_hz ? sv.rate_hz[String(q.e)] : null;
        text = 'electrode ' + q.e + (st[String(q.e)] && st[String(q.e)] !== 'ok' ? ' \u00b7 ' + this._holeWord(st[String(q.e)]) : '') + (r !== null && r !== undefined ? ' \u00b7 ' + this._fmt('rate_hz', r) + ' Hz over the ' + (sv.scope === 'span' ? 'detected span' : 'recording') : ''); }
      else if (kind === 'map') { var mo = this._mapOpts(), dd = this._statDef(mo.stat), s0 = st[String(q.e)];
        text = 'electrode ' + q.e + ' \u00b7 ' + (s0 && s0 !== 'ok' ? this._holeWord(s0) : q.M === 1 ? dd[2] + ' ' + this._fmt(mo.stat, q.v) + (dd[3] ? ' ' + dd[3] : '') : this._holeWord('undef')); }
      else if (kind === 'raster' || kind === 'train') { if (q.e !== undefined) text = 'electrode ' + q.e + ' \u00b7 t = ' + q.t.toFixed(3) + ' s' + (q.v !== undefined && q.v !== null ? ' \u00b7 ' + Number(q.v.toPrecision(3)) + ' \u00b5V' : q.u !== undefined ? ' \u00b7 ' + Number(q.u.toPrecision(3)) + ' \u00b5V' : ''); }
      else if (kind === 'trace') text = 'bin ' + q.k + ' \u00b7 ' + Number(q.v.toPrecision(3)) + ' spikes per bin per electrode';
      else if (kind === 'isi') { if (q.k !== undefined) text = 'electrode ' + q.e + ' \u00b7 ' + Number(q.a.toPrecision(3)) + '\u2013' + Number(q.b.toPrecision(3)) + ' ms \u00b7 ' + q.k + ' intervals'; }
      else if (kind === 'stats') { var d2 = this._statDef(q.stat), self = this, F = function (v) { return self._fmt(q.stat, v); };
        if (q.box) text = (d2 ? d2[2] : q.stat) + ' \u00b7 ' + q.recording + ' \u00b7 q1 ' + F(q.box.q1) + ' \u00b7 median ' + F(q.box.med) + ' \u00b7 q3 ' + F(q.box.q3) + ' \u00b7 n ' + q.box.n;
        else if (q.e !== undefined) text = 'electrode ' + q.e + ' \u00b7 ' + F(q.v); }
      else if (kind === 'well') { if (q.k !== undefined) text = q.k + ' electrodes \u00b7 ' + Number(q.a.toPrecision(3)) + '\u2013' + Number(q.b.toPrecision(3)); else if (q.x !== undefined) text = 'value ' + Number(q.x.toPrecision(3)) + (q.f !== undefined && q.f !== null ? ' \u00b7 density ' + Number(Number(q.f).toPrecision(3)) : ''); }
    } }
  var hv = text ? { panel: kind, x: Math.round(x), y: Math.round(y), text: text } : null;
  if (JSON.stringify(hv) !== JSON.stringify(this.state.hover)) this.setState({ hover: hv }); }
// one panel's drawing: what it draws, whether it waits (V7: its previous drawing dimmed under "Computing"), its hits
_redraw() { var self = this, C = this.props.colors, D = typeof window !== 'undefined' ? window.SbiDraw : null; if (!C || !D || !this._T()) return;
  var anyWait = false;
  Object.keys(this._CV).forEach(function (kind) { var c = self._CV[kind], el = c.el, r = el.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
    var w = Math.max(16, Math.round(r.width)), h = Math.max(16, Math.round(r.height));
    if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
    var ctx = el.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    var res = null; try { res = self._drawPanel(kind, ctx, { x: 0, y: 0, w: w, h: h }); } catch (err) { console.error('[analysis] ' + kind + ': ' + (err && err.stack || err)); res = { wait: false }; }
    res = res || { wait: false }; self._hits[kind] = res.hits || null;
    self._diag.panels[kind] = { drawn: true, waiting: !!res.wait, previous: !!res.prev, info: res.info || null, err: res.err || '', w: w, h: h };
    if (res.wait) { var snap = document.createElement('canvas'); snap.width = el.width; snap.height = el.height; snap.getContext('2d').drawImage(el, 0, 0); self._snaps[kind] = { snap: snap, w: w, h: h, dpr: dpr }; anyWait = true; }
    else delete self._snaps[kind]; });
  this._marks(0); if (anyWait) this._loop();
  var dg = this._diag.panels, key = JSON.stringify([this._footNow || null, this._rawNow || null, Object.keys(dg).sort().map(function (k) { return [k, dg[k].waiting, dg[k].err, k === 'stats' && dg[k].info ? dg[k].info.need : 0]; })]);
  if (key !== this._footKey) { this._footKey = key; setTimeout(function () { self.setState({ drawn: self.state.drawn + 1 }); }, 0); } }
// the waiting mark over every waiting panel (block 51's marks.waiting), animated unless motion is paused (calm)
_marks(t) { var self = this, M = this.props.marks, C = this.props.colors;
  Object.keys(this._snaps).forEach(function (kind) { var c = self._CV[kind], s = self._snaps[kind]; if (!c) return; var ctx = c.el.getContext('2d');
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, c.el.width, c.el.height); ctx.drawImage(s.snap, 0, 0); ctx.setTransform(s.dpr, 0, 0, s.dpr, 0, 0);
    M.waiting(ctx, s.w, s.h, C, t, !!self.props.calm); }); }
_loop() { var self = this; if (this._raf || this.props.calm) return;
  var step = function (now) { self._raf = 0; if (!Object.keys(self._snaps).length) return; if (!self._t0) self._t0 = now; self._marks((now - self._t0) / 1000); self._raf = requestAnimationFrame(step); };
  this._raf = requestAnimationFrame(step); }
// what each panel draws (block 72's functions on the engine's data); {wait, prev, hits, info}
_drawPanel(kind, ctx, rect) { var self = this, D = window.SbiDraw, C = this.props.colors, d = this._desc(), sel = this._sel(), focus = this._focus(), st = this._statusMap() || {};
  var waitOf = function (es) { return self.state.detecting || es.some(function (e) { return e && e.state === 'computing'; }); };
  var eo = function (es) { var e = es.filter(function (q) { return q && q.state === 'error'; })[0]; return e ? e.error : ''; };
  var prevOf = function (es) { return es.some(function (e) { return e && e.state !== 'ready' && e.prev !== undefined; }); };
  var view = this._win(), sp = this._span();
  if (!d) return { wait: true };
  if (kind === 'probe') { if (!d.grid) return { info: { empty: 'no grid' } }; var se = this._status();
    var h = D.probe(ctx, rect, d.grid, { colors: C, status: st, selected: sel, focus: focus, showIds: !!this.state.probeIds });
    if (this.state.rect) { var R = this.state.rect; ctx.save(); ctx.strokeStyle = C.accent; ctx.setLineDash([4, 3]); ctx.strokeRect(R[0] + 0.5, R[1] + 0.5, R[2] - R[0], R[3] - R[1]); ctx.restore(); }
    this._diag.probeCells = h.cells.map(function (q) { return { e: q.e, x: q.x, y: q.y, cs: h.geo.cs }; });
    return { wait: waitOf([se]), prev: prevOf([se]), err: eo([se]), hits: h, info: { cells: h.cells.length } }; }
  if (!this._detected()) return { wait: this.state.detecting, info: { undetected: true } };
  if (kind === 'map') { var mo = this._mapOpts(), me = this._get('map', 'map', { stat: mo.stat, t0: sp[0], t1: sp[1], px_per_pitch: 8, smooth_um: mo.smooth }), mv = this._use(me), df = this._statDef(mo.stat);
    var fixed = mo.range === 'fixed' && typeof mo.lo === 'number' && typeof mo.hi === 'number' && mo.hi > mo.lo;
    var hm = D.map(ctx, rect, mv || null, { colors: C, ramp: df[4], mode: mo.mode, lo: fixed ? mo.lo : undefined, hi: fixed ? mo.hi : undefined, status: st, selected: sel, focus: focus, grid: d.grid });
    var removed = hm.cells.filter(function (q) { return q.M !== 1; }).length;
    this._footNow = mv ? { lo: hm.lo, hi: hm.hi, removed: removed, stat: mo.stat } : null;
    return { wait: waitOf([me]), prev: prevOf([me]), err: eo([me]), hits: hm, info: { lo: hm.lo, hi: hm.hi, removed: removed, error: me.error } }; }
  if (kind === 'well') { var wo = this._wellOpts(), m2 = this._mapOpts(), a = { stat: m2.stat, t0: sp[0], t1: sp[1] };
    var he = this._get('hist', 'histogram', Object.assign({ bins: wo.bins }, a)), ke = wo.c > 0 ? this._get('kde', 'kde', Object.assign({ c: wo.c }, a)) : null, se2 = this._stats();
    var notOk = this._ids().filter(function (e) { return st[String(e)] !== 'ok'; }), d3 = this._statDef(m2.stat);
    var hw = D.density(ctx, rect, { kde: ke ? this._use(ke) || null : null, histogram: this._use(he) || null, statistics: this._use(se2) || null },
      { colors: C, stat: m2.stat, excluded: notOk, label: this._statLabel(d3), fmt: function (v) { return self._fmt(m2.stat, v); }, empty: 'no electrode with a value' });
    return { wait: waitOf([he, ke, se2]), prev: prevOf([he, ke, se2]), err: eo([he, ke, se2]), hits: hw, info: { n: hw.n, bars: hw.bars.length, curve: hw.curve.length } }; }
  if (kind === 'stats') { var be = this._boxesE(), bv = this._use(be), opt = this._boxOpt(), full = Math.max(rect.h, bv ? D.boxesNeed(rect.w, bv, opt) : rect.h);
    var off = Math.max(0, Math.min(this.state.statsTop || 0, full - rect.h)), hb = D.boxes(ctx, rect, bv || null, Object.assign({ colors: C, full: full, off: off }, opt));
    return { wait: waitOf([be]), prev: prevOf([be]), err: eo([be]), hits: hb, info: { ns: hb.ns, dots: hb.dots, need: full, error: be.error } }; }
  if (kind === 'raster') { var units = this._units(), spE = this._spikesE(), buE = this._showBursts() ? this._burstsE() : null, ov = this.state.overlay ? this._get('trace', 'trace', {}) : null;
    if (this._rView() === 'raw') { var ra = this._rawArgs(), rwE = units.length ? this._get('raw', 'raw_view', ra, true) : null, rv = this._use(rwE);
      var rvw = rv ? this._rowsOrdered(rv, units) : null, rview = rv && rwE && rwE.state === 'ready' ? [ra.t0, ra.t1] : (rv && rv.__view) || view;
      if (rv && rwE.state === 'ready') rv.__view = [ra.t0, ra.t1];
      var hr = D.raw(ctx, rect, rvw || { electrodes: [] }, { colors: C, view: rview, mode: this.state.raw_mode === 'line' ? 'lines' : this.state.raw_mode, spikes: this._use(spE) || null, bursts: buE ? this._use(buE) || null : null, showBursts: this._showBursts(), selected: sel, empty: units.length ? '' : 'no electrode selected' });
      this._rawNow = hr.mode === 'map' && hr.c !== null ? { c: hr.c, exact: !!(rv && rv.exact), px: ra.n_px, span: ra.t1 - ra.t0 } : null;
      return { wait: waitOf([rwE, spE, buE]), prev: prevOf([rwE]), err: eo([rwE, spE, buE]), hits: hr, info: { mode: hr.mode, rows: hr.rows.length, dots: hr.dots, error: rwE && rwE.error } }; }
    this._rawNow = null;
    var hrs = D.raster(ctx, rect, { spikes: this._use(spE) || {}, bursts: buE ? this._use(buE) || null : null, trace: ov ? this._use(ov) || null : null },
      { colors: C, view: view, rows: units, selected: sel, focus: focus, showBursts: this._showBursts(), overlay: ov && this._use(ov) ? 0 : null, empty: 'no electrode selected' });
    return { wait: waitOf([spE, buE, ov]), prev: prevOf([spE]), err: eo([spE, buE, ov]), hits: hrs, info: { rows: hrs.rows.length, dots: hrs.dots, bands: hrs.bands, overlay: !!hrs.overlay } }; }
  if (kind === 'train') { var sp2 = this._spikesE(), bu2 = this._burstsE();
    var ht = D.raster(ctx, rect, { spikes: this._use(sp2) || {}, bursts: this._use(bu2) || null }, { colors: C, view: view, rows: focus !== null && focus !== undefined ? [focus] : [], showBursts: this._showBursts(), empty: 'no electrode' });
    return { wait: waitOf([sp2, bu2]), prev: prevOf([sp2]), err: eo([sp2, bu2]), hits: ht, info: { dots: ht.dots, e: focus } }; }
  if (kind === 'trace') { var te = this._get('trace', 'trace', {}), tv = this._use(te);
    var tl = tv ? (tv.regions || []).map(function (q, i) { return 'region ' + (i + 1); }) : [];
    var htr = D.trace(ctx, rect, tv || null, { colors: C, view: view, labels: tl, empty: 'no trace' });
    return { wait: waitOf([te]), prev: prevOf([te]), err: eo([te]), hits: htr, info: { ymax: htr.ymax, error: te.error } }; }
  if (kind === 'isi') { var iu = this._isiUnits(), ie = iu.length ? this._get('isi', 'isi', { electrodes: iu, t0: sp[0], t1: sp[1], window_ms: this.state.isiW, bin_ms: this.state.isiB }) : null;
    var hi2 = D.isiRows(ctx, rect, ie ? this._use(ie) || {} : {}, { colors: C, rows: iu, none: 'no interval inside the window', empty: 'no electrode' });
    return { wait: waitOf([ie]), prev: prevOf([ie]), err: eo([ie]), hits: hi2, info: { rows: hi2.rows.map(function (q) { return { e: q.e, n: q.n, max: q.max }; }) } }; }
  return null; }
// the raw view's rows in the raster's order (a permutation of the engine's rows; no value is changed)
_rowsOrdered(rv, units) { var ids = rv.electrodes, order = units.filter(function (e) { return ids.indexOf(e) >= 0; });
  if (order.join(',') === ids.join(',')) return rv; var n = rv.min.shape ? rv.min.shape[1] : (rv.min[0] || []).length, mn = new Float32Array(order.length * n), mx = new Float32Array(order.length * n);
  var row = function (A, i, j) { return A.shape ? A[i * n + j] : A[i][j]; };
  order.forEach(function (e, k) { var i = ids.indexOf(e); for (var j = 0; j < n; j++) { mn[k * n + j] = row(rv.min, i, j); mx[k * n + j] = row(rv.max, i, j); } });
  mn.shape = [order.length, n]; mx.shape = [order.length, n]; return Object.assign({}, rv, { electrodes: order, min: mn, max: mx }); }
_wellOpts() { var s = this.state; return { bins: [10, 20, 40].indexOf(s.wellBins) >= 0 ? s.wellBins : 20, c: [0, 0.5, 1, 2].indexOf(s.wellSmooth) >= 0 ? s.wellSmooth : 0 }; }
// V6d, S4: the recordings compared (always the open one)
_cmpNames() { var L = this._recList() || [], open = this._rec(), U = L.map(function (r) { return r.name; }); if (U.length < 2) return [open];
  var C = Array.isArray(this.state.stats_compare) ? this.state.stats_compare : [open]; return [open].concat(U.filter(function (n) { return n !== open && C.indexOf(n) >= 0; })); }
_boxesE() { var self = this, names = this._cmpNames(), sp = this._span(), rec = this._rec(), args = { stats: this._computed().slice(), names: names, t0: sp[0], t1: sp[1] };
  if (names.length === 1) return this._get('boxes', 'boxes', args);
  var k = this._key('boxes', args), e = this._data().get(k, function () { self._log('boxes', args);   // the others are opened first (block 68: boxes over the open recordings)
    return self._q(function () { var p = Promise.resolve(); names.slice(1).forEach(function (n) { p = p.then(function () { return self._api().call(self._eng(), 'open', { name: n }); }); });
      return p.then(function () { self._engCur = null; return self._ensure(rec); }).then(function () { return self._api().call(self._eng(), 'boxes', args); }); }); });
  return { state: e.state, value: e.value, error: e.error, key: k, prev: this._data().previous(k) }; }
_boxOpt() { var self = this, labels = {}; this._STATS().forEach(function (d) { labels[d[0]] = self._statLabel(d); });
  return { stats: this._computed(), labels: labels, fmt: function (s, v) { return self._fmt(s, v); }, compare: this._cmpNames().length > 1, points: this.state.stats_points === 'beyond' ? 'beyond' : 'all', empty: 'no value' }; }
// ------------------------------------------------------------------ explanations (shared/explain_rt.js explainFor, inlined: the logic cannot import)
_explain(id) { var DB = this._T() ? this._T().explain : null, p = DB && DB.params && DB.params[id], L = ['guided', 'standard', 'expert', 'author'], k = this._li();
  if (!p) return { found: false, name: id, unit: '', sections: [{ label: 'What it does', text: 'No explanation is written for this setting yet.' }] };
  var N = (DB && DB.names) || {}, nm = function (t) { return typeof t === 'string' ? t.replace(/@(A\d+)@/g, function (m, a) { return N[a] || a; }) : t; };
  var s = [{ label: 'What it does', text: p.guided }]; void L;
  if (k >= 1) s.push({ label: 'Works together with', text: p.standard.interacts }, { label: 'What it changes', text: p.standard.changes }, { label: 'Typical values', text: p.standard.typical });
  if (k >= 2) s.push({ label: 'In formulas', text: p.expert.math }, { label: 'Range in the code', text: p.expert.range }, { label: 'Where the code reads it', text: p.expert.code });
  if (k >= 3) s.push({ label: 'In the bundle', text: p.author.bundle }, { label: 'Must match', text: p.author.match });
  return { found: true, name: nm(p.name), unit: p.unit || '', sections: s.filter(function (x) { return x.text; }).map(function (x) { return { label: x.label, text: nm(x.text) }; }) }; }
_segs(text) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text);
  while ((m = re.exec(text)) !== null) { if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false }); out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false }); return out; }
// C14: an explanation shows where its "i" is: the open sheet's foot, the open popover's foot, else the card above the status row
_xWhere() { var s = this.state; if (!this.props.explain || !s.xsel) return null;
  if (this._panelIds().indexOf(s.xat) >= 0) return s.more === s.xat && this._shown(s.xat) ? s.xat : 'bar';
  return s.xat === 'sheet' && s.page ? 'sheet' : 'bar'; }
_esc() { var s = this.state; if (s.wfOpen || s.recOpen) { this.setState({ wfOpen: false, recOpen: false }); return true; } if (this._xWhere() === 'bar') { this.setState({ xsel: null }); return true; }
  if (s.more) { this.setState({ more: null }); return true; } if (s.page) { this.setState({ page: null }); return true; } if (s.expand) { this.setState({ expand: null }); return true; } return false; }
// ------------------------------------------------------------------ metadata and state (G4, G4a, G4b, R5, R7; block 69 with block 74's calls and reprs)
_pretty(k) { var t = String(k).replace(/^get_/, '').replace(/[_]+/g, ' ').replace(/\(\)$/, '').trim(); return t.charAt(0).toUpperCase() + t.slice(1); }
_plainName(dotted, leaf, calls, tail) { var L = this._T().labels, call = calls && calls[dotted], it = call ? (L.items[call] || L.items[String(call).replace(/\(segment_index=0\)/, '()')]) : tail ? L.items[tail] || null : null;
  if (it) return { name: it.name, unit: it.unit || '', lib: call || tail };
  var sk = (L.subkeys || {})[leaf]; return { name: sk || this._pretty(leaf), unit: '', lib: call || leaf }; }
_plainVal(v, unit, key) { var THIN = '\u2009', self = this, num = function (x) { if (Number.isInteger(x)) return Math.abs(x) >= 1000 ? (x < 0 ? '-' : '') + String(Math.abs(x)).replace(/\B(?=(\d{3})+(?!\d))/g, THIN) : String(x); return String(Number(x.toPrecision(6))); };
  if (v === null || v === undefined) return '\u2014'; if (v === true) return 'yes'; if (v === false) return 'no';
  if (typeof v === 'number') { var s = num(v) + (unit && unit !== 'bytes' ? ' ' + unit : ''); if (unit === 'bytes') { var U = [['GB', 1e9], ['MB', 1e6], ['kB', 1e3]]; s += ' bytes'; for (var j = 0; j < U.length; j++) if (v >= U[j][1]) { s += ' \u00b7 ' + (v / U[j][1]).toFixed(1) + ' ' + U[j][0]; break; } } return s; }
  if (typeof v === 'string') return v;
  if (Array.isArray(v)) { if (!v.length) return '\u2014'; if (v.length <= 4 && v.every(function (x) { return x === null || typeof x !== 'object'; })) return v.map(function (x) { return self._plainVal(x, '', key); }).join(', ');
    return num(v.length) + (/times/.test(key) ? ' times' : v.every(Array.isArray) ? ' points' : ' values'); }
  if (typeof v === 'object' && v.shape && v.dtype) return v.shape.map(num).join(' \u00d7 ') + ' values';
  if (typeof v === 'object') { var k = Object.keys(v); return k.length ? num(k.length) + ' entries' : '\u2014'; }
  return String(v); }
_metaGroups(M) { var self = this, exp = this._li() >= 2, calls = M.calls || {}, reprs = M.reprs || {}, q = String(this.state.metaQ || '').toLowerCase(), G = [];
  var rowOf = function (dotted, leaf, v, depth, head, tail) { var P = self._plainName(dotted, leaf, calls, tail), sub = [];
    if (!exp && v && typeof v === 'object' && !Array.isArray(v) && !v.shape && Object.keys(v).length && Object.keys(v).length <= 12 && Object.keys(v).every(function (k) { return v[k] === null || typeof v[k] !== 'object'; }))
      sub = Object.keys(v).map(function (k) { var P2 = self._plainName(dotted + '.' + k, k, calls); return { name: P2.name, v: self._plainVal(v[k], P2.unit, k) }; });
    var val = exp ? (reprs[dotted] !== undefined ? String(reprs[dotted]) : JSON.stringify(v)) : sub.length ? '' : self._plainVal(v, P.unit, leaf);
    return { name: P.name, lib: P.lib, v: val, hasRows: sub.length > 0, rows: sub, depth: depth || 0, head: head || '', hasHead: false }; };
  var g4a = function (rows) { if (exp) return rows; var seen = {}, out = []; rows.forEach(function (r) { var k = r.depth + '|' + r.name; if (seen[k] === undefined) { seen[k] = out.length; out.push(r); return; }
      var o = out[seen[k]]; if (o.v === r.v) return; if (o.name.indexOf('(') < 0) o.name = o.name + ' (' + o.lib + ')'; out.push(Object.assign({}, r, { name: r.name + ' (' + r.lib + ')' })); }); return out; };
  var filt = function (rows) { return rows.filter(function (r) { return !q || (r.name + ' ' + r.lib + ' ' + r.v).toLowerCase().indexOf(q) >= 0; }); };
  var heads = function (rows) { var last = 0; return rows.map(function (r) { var h = r.depth !== last && r.depth > 0; last = r.depth; return h ? Object.assign({}, r, { hasHead: true }) : r; }); };
  var simple = function (id, title, obj, pre) { if (!obj || typeof obj !== 'object') return; var rows = Object.keys(obj).map(function (k) { return rowOf(pre + k, k, obj[k], 0); });
    rows = filt(g4a(rows)); if (rows.length) G.push({ id: id, title: title, rows: rows, hasRows: true, hasTable: false, table: { head: [], rows: [] } }); };
  simple('meta_recording', 'Recording', M.recording, 'recording.');
  if (M.channels) { var ch = M.channels, ids = ch.ids || [], props = ch.properties || {}, cols = Object.keys(props);
    var head = [{ name: 'Channel', lib: 'get_channel_ids()' }].concat(cols.map(function (k) { var P = self._plainName('channels.properties.' + k, k, calls); return { name: P.name + (P.unit ? ' (' + P.unit + ')' : ''), lib: P.lib }; }));
    var colsOk = head.map(function (c, j) { return j === 0 || !q || (c.name + ' ' + c.lib).toLowerCase().indexOf(q) >= 0; });
    var trows = ids.slice(0, 512).map(function (id, i) { return { cells: [id].concat(cols.map(function (k) { var a = props[k]; return Array.isArray(a) ? a[i] : a; })).filter(function (c, j) { return colsOk[j]; }).map(function (c) { return { v: exp ? JSON.stringify(c) : self._plainVal(c, '', '') }; }) }; });
    var tb = { head: head.filter(function (c, j) { return colsOk[j]; }), rows: trows };
    G.push({ id: 'meta_channels', title: 'Channels', rows: [], hasRows: false, hasTable: tb.head.length > 1 || !q, table: tb }); }
  simple('meta_annotations', 'Annotations', M.annotations, 'annotations.');
  (M.probe || []).forEach(function (p, i) { simple('meta_probe', 'Probe' + ((M.probe || []).length > 1 ? ' ' + (i + 1) : ''), p, 'probe.' + i + '.'); });
  if (M.source) simple('meta_recording', 'Source', M.source, 'source.');
  // R7, G4c: the provenance's nesting -- each "kwargs.recording." is one step back into the input; a key's plain name is its tail's
  if (M.provenance) { var N = this._T().labels.nesting, rows = [], hd = function (depth) { return depth < N.headings.length ? N.headings[depth] : N.headings[N.headings.length - 1] + ' ' + depth; };
    var walk = function (o, pre, depth) { Object.keys(o).forEach(function (k) { var v = o[k], dotted = pre + k;
      if (k === 'kwargs' && v && typeof v === 'object') { Object.keys(v).forEach(function (k2) { var v2 = v[k2];
        if (k2 === 'recording' && v2 && typeof v2 === 'object' && !Array.isArray(v2)) walk(v2, dotted + '.recording.', depth + 1);
        else rows.push(rowOf(dotted + '.' + k2, k2, v2, depth, hd(depth), 'kwargs.' + k2)); }); }
      else rows.push(rowOf(dotted, k, v, depth, hd(depth), k)); }); };
    walk(M.provenance, 'provenance.', 0); rows.sort(function (a, b) { return a.depth - b.depth; });
    rows = heads(filt(g4a(rows))); if (rows.length) G.push({ id: 'meta_provenance', title: 'Provenance', rows: rows, hasRows: true, hasTable: false, table: { head: [], rows: [] } }); }
  return G.filter(function (g) { return g.hasRows || g.hasTable; }); }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this.state, T = this._T(), P = this.props, li = this._li(), exp = li >= 2, std = li >= 1, explOn = !!P.explain, segs = this._segs.bind(this), sFmt = this._fmt.bind(this);
  var base = { ready: false, loading: !T ? (s.tablesErr ? 'The page cannot read its tables: ' + s.tablesErr : 'Loading') : 'Reading the recordings', setRoot: this.setRoot };
  if (!T) return base;
  var L = this._recList(), recE = this._data().get('recs?', function () { return self._call('recordings', {}, null); });
  if (recE.state === 'error') { base.loading = 'The recordings cannot be listed: ' + recE.error; return base; }
  if (!L) return base;
  if (!L.length) { base.loading = 'The folder holds no recording.'; return base; }
  var d = this._desc(), rec = this._rec();
  if (!d) { var de = this._data().get('desc?' + rec, function () { return Promise.reject({ error: 'no description' }); }); base.loading = de.state === 'error' ? 'The recording ' + rec + ' cannot be opened: ' + de.error : 'Opening ' + rec; return base; }
  this._diag.sel = this._sel().slice();
  var mode = this._mode(), page = s.page, sp = this._span(), Tt = this._TT(), detected = this._detected(), kind = d.kind, sel = this._sel(), focus = this._focus();
  var chip = function (label, on, pick, dis) { return { label: label, on: !!on, pick: dis ? function () {} : pick, dis: !!dis, bg: on ? 'var(--sel)' : 'transparent', bd: on ? 'var(--accent)' : 'var(--line)', op: dis ? '0.45' : '1' }; };
  var tab = function (label, on, pick) { return { label: label, on: !!on, pick: pick }; };
  var ib = function (id, at) { var E = self._explain(id); return { show: explOn, aria: 'Explain ' + E.name.replace(/[_^]\{([^}]*)\}/g, '$1'), on: s.xsel === id && s.xat === (at || 'sheet'), go: function () { self.setState({ xsel: id, xat: at || 'sheet' }); } }; };
  var xw = this._xWhere(), X = function (at) { if (!s.xsel || xw !== at) return null; var E = self._explain(s.xsel); return { nameS: segs(E.name), unit: E.unit || '', hasUnit: !!E.unit, sections: E.sections.map(function (q) { return { label: q.label, textS: segs(q.text) }; }) }; };
  var noX = { nameS: [], unit: '', hasUnit: false, sections: [] }, sheetX = X('sheet'), barX = X('bar');
  // ------------------------------------------------------------ the page bar (the contract's top-bar items the shell has no slot for)
  var modeTabs = this._MODES().map(function (m) { return tab(m, mode === m, function () { self._pickMode(m); }); });
  var recItems = L.map(function (r) { return chip(r.name, r.name === rec, function () { self.setState({ rec: r.name, recOpen: false, win: null, sel: [], focus: null, more: null, hover: null, rect: null }); }); });
  // ------------------------------------------------------------ the rail and the sheet
  var RAIL = [['meta', 'Metadata', 'M5 4h10v12H5z M7 7h6 M7 10h6 M7 13h4'], ['state', 'State', 'M4 5h3v3H4z M4 12h3v3H4z M5.5 8v4 M10 6.5h6 M10 13.5h6'], ['settings', 'Settings', 'M4 6h12 M4 10h12 M4 14h12 M8 4v4 M13 8v4 M6 12v4'],
    ['params', 'Analysis', 'M4 16v-5 M8 16V5 M12 16v-7 M16 16V8'], ['arrange', 'Arrangement', 'M3 4h6v5H3z M11 4h6v5h-6z M3 11h6v5H3z M11 11h6v5h-6z']];
  var rail = {}; RAIL.forEach(function (q) { var on = page === q[0]; rail[q[0]] = { label: q[1], path: q[2], on: on, go: function () { self.setState({ page: on ? null : q[0], more: null }); }, col: on ? 'var(--accent)' : 'var(--muted)', bar: on ? 'var(--accent)' : 'transparent' }; });
  var pageTitle = page ? RAIL.filter(function (q) { return q[0] === page; })[0][1] : '', sheetW = page === 'meta' || page === 'state' ? 460 : 360;
  // ------------------------------------------------------------ the panels: where each is, its header, its state
  var G = this._geo(), placed = this._placed(), ex = this._expand(), hv = s.hover || null, PN = T.panels.panels, stE = this._status(), statsE = this._stats();
  var stv = this._use(stE), counts = stv ? stv.counts : null;
  var stv2 = this._data().get('state?' + rec + '|{}', function () { return self._call('state', {}, rec); }), stateV = stv2.state === 'ready' ? stv2.value : stv2.prev;
  var detStep = stateV ? stateV.steps.filter(function (q) { return q.name === 'detection'; })[0] : null;
  var trainsProv = kind === 'spikes' ? 'spike trains read from the file' : !detected ? '' : detStep && detStep.saved ? 'detected ' + (detStep.scope === 'span' ? 'on a span' : 'on the whole recording') + ' \u00b7 saved' : 'detected ' + (d.detected.scope === 'span' ? 'on a span' : 'on the whole recording');
  var errOf = function (es) { var e = es.filter(function (q) { return q && q.state === 'error'; })[0]; return e ? e.error : ''; };
  var sp0 = { t0: sp[0], t1: sp[1] }, mo = this._mapOpts();
  void sp0; void errOf;
  var pn = {};
  this._panelIds().forEach(function (p) { var g = placed[p], on = ex ? ex === p : !!g, r = ex === p ? { x: 0, y: 0, w: G.W, h: G.H } : g ? g : { x: 0, y: 0, w: 0, h: 0 };
    var dg = self._diag.panels[p], waiting = !!(dg && dg.waiting), pv = p === 'probe' || p === 'raster' || p === 'train' ? trainsProv : detected ? (waiting ? '' : 'computed now') : '';
    var needDet = !detected && p !== 'probe', err = dg && dg.err ? dg.err : '';
    pn[p] = { on: on, title: PN[p].title, left: Math.round(r.x) + 9 + 'px', top: Math.round(r.y) + 9 + 'px', width: Math.round(r.w) + 'px', height: Math.round(r.h) + 'px',
      prov: pv, hasProv: !!pv && (ex === p || Math.round(r.w) >= 380), moreOn: s.more === p && on, more: function () { self.setState({ more: s.more === p ? null : p }); }, expanded: ex === p,
      expand: function () { self.setState({ expand: ex === p ? null : p, more: null }); }, expandLabel: ex === p ? 'Back to the arrangement' : 'Expand ' + PN[p].title, expWord: ex === p ? 'Back' : 'Expand',
      legH: self._legendH(Math.round(r.w)), footH: self._footH(Math.round(r.w)), hasHover: !!(hv && hv.panel === p), hoverText: hv && hv.panel === p ? hv.text : '',
      hoverX: hv ? Math.max(4, Math.min(Math.round(r.w) - 160, hv.x + 12)) : 0, hoverY: hv ? Math.max(4, hv.y + 10) : 0, x: X(p) || noX, hasX: !!X(p),
      needDetect: needDet && kind === 'raw' && !s.detecting, detecting: needDet && s.detecting, err: err, hasErr: !!err && !needDet,
      recompute: function () { self._recompute(p); }, cv: self._cvRef(p) }; });
  // ------------------------------------------------------------ the probe (G9) and the map
  var legend = this._legendDefs().map(function (q) { return { label: (counts ? counts[q[0]] : '\u2026') + ' ' + q[1], col: q[2], dash: q[3], diag: q[0] === 'hand' }; });
  var cp = this._computed(), statOk = this._STATS().filter(function (dd) { return dd[5] <= li && cp.indexOf(dd[0]) >= 0; });
  var statList = function (at) { return statOk.map(function (dd) { return Object.assign(chip(self._statLabel(dd), mo.stat === dd[0], function () { self.setState({ mapStat: dd[0] }); }), { info: ib(dd[1], at) }); }); };
  var sd = this._statDef(mo.stat), ramp = (this.props.colors || {})[sd[4]] || [], foot = this._footNow && this._footNow.stat === mo.stat ? this._footNow : null;
  var mapModes = [['cells', 'Per electrode'], ['interp', 'Interpolated']].map(function (q) { return chip(q[1], mo.mode === q[0], function () { self.setState({ mapMode: q[0] }); }); });
  var smoothChips = [0, 30, 60, 120].map(function (u) { return chip(u ? u + ' \u00b5m' : 'none', mo.smooth === u, function () { self.setState({ mapSmooth: u }); }, mo.mode !== 'interp'); });
  var rangeChips = [['data', 'The data\u2019s own'], ['fixed', 'Fixed']].map(function (q) { return chip(q[1], mo.range === q[0], function () {
    if (q[0] === 'fixed') self.setState({ mapRange: 'fixed', mapLo: typeof s.mapLo === 'number' ? s.mapLo : foot ? Math.floor(foot.lo * 100) / 100 : 0, mapHi: typeof s.mapHi === 'number' ? s.mapHi : foot ? Math.ceil(foot.hi * 100) / 100 : 1 }); else self.setState({ mapRange: 'data' }); }); });
  var fixedOn = mo.range === 'fixed' && typeof mo.lo === 'number' && typeof mo.hi === 'number' && mo.hi > mo.lo;
  var scLo = fixedOn ? mo.lo : foot ? foot.lo : null, scHi = fixedOn ? mo.hi : foot ? foot.hi : null;
  // ------------------------------------------------------------ the whole well and the box plots
  var WO = this._wellOpts(), b1 = detected && this._shown('well') ? this._get('box1', 'boxes', { stats: [mo.stat], names: [rec], t0: sp[0], t1: sp[1] }) : null, b1v = this._use(b1), wb = b1v && b1v.stats[mo.stat] && b1v.stats[mo.stat].rows[0] ? b1v.stats[mo.stat].rows[0].box : null;
  var wellLine = wb ? 'median ' + sFmt(mo.stat, wb.med) + ' \u00b7 quartiles ' + sFmt(mo.stat, wb.q1) + '\u2013' + sFmt(mo.stat, wb.q3) : '\u2014';
  var binChips = [10, 20, 40].map(function (b) { return chip(String(b), WO.bins === b, function () { self.setState({ wellBins: b }); }); });
  var kdeChips = [[0, 'Off'], [0.5, '\u00d7 0.5'], [1, '\u00d7 1'], [2, '\u00d7 2']].map(function (q) { return chip(q[1], WO.c === q[0], function () { self.setState({ wellSmooth: q[0] }); }); });
  var names = this._cmpNames(), bx = detected && this._shown('stats') ? this._boxesE() : null, bxv = this._use(bx);
  var cmpSpans = bxv && names.length > 1 ? names.map(function (n) { var q = bxv.spans[n]; return (q ? n + ' ' + self._n(q[0]) + '\u2013' + self._n(q[1]) + ' s' : n + ' left out: shorter than ' + self._n(sp[0]) + ' s').replace(/ /g, '\u00a0'); }).join(' \u00b7 ') : '';
  var statsDg = this._diag.panels.stats, statsFull = statsDg && statsDg.info ? statsDg.info.need : 0, statsVis = pn.stats.on && this._scvEl ? Math.max(40, this._scvEl.clientHeight) : 40;
  // ------------------------------------------------------------ the raster, the trace, the ISI view, the time view
  var units = this._units(), w = this._win(), zT = Math.pow(2, this._V().z), rView = this._rView();
  var rViewChips = [['raster', 'Raster'], ['raw', 'Raw traces']].filter(function (q) { return q[0] === 'raster' || self._isRaw(); }).map(function (q) { return chip(q[1], rView === q[0], function () { self.setState({ rView: q[0] }); }); });
  var orderChips = [['id', 'By electrode'], ['position', 'By position']].map(function (q) { return chip(q[1], (s.rOrder === 'position' ? 'position' : 'id') === q[0], function () { self.setState({ rOrder: q[0] }); }); });
  var rselChips = [['all', 'All analysed'], ['selected', 'Selected']].map(function (q) { return chip(q[1], (s.rSel === 'selected' ? 'selected' : 'all') === q[0], function () { self.setState({ rSel: q[0] }); }); });
  var sb = this._showBursts(), showBChips = [chip('Shown', sb, function () { self.setState({ showBursts: true }); }), chip('Hidden', !sb, function () { self.setState({ showBursts: false }); })];
  var ovChips = [chip('Overlay', !!s.overlay, function () { self.setState({ overlay: true }); }), chip('Off', !s.overlay, function () { self.setState({ overlay: false }); })];
  var rawModeChips = [['auto', 'Auto'], ['line', 'Lines'], ['map', 'Map']].map(function (q) { return chip(q[1], (s.raw_mode || 'auto') === q[0], function () { self.setState({ raw_mode: q[0] }); }); });
  var rn = this._rawNow, rCs = rn ? String(Number(rn.c.toPrecision(3))) : '';
  var winText = (function () { var Lw = w[1] - w[0], dd = Lw < 0.05 ? 4 : Lw < 1 ? 3 : 2; return w[0].toFixed(dd) + '\u2013' + w[1].toFixed(dd) + ' s \u00b7 \u00d7' + (zT < 10 ? zT.toFixed(1) : zT.toFixed(0)); })();
  var ext = d.settings && d.settings.extraction ? d.settings.extraction : {};
  // ------------------------------------------------------------ the bursts of the electrode picked, the summary
  var bu = detected && (this._shown('bursts') || this._shown('train')) ? this._burstsE() : null, buv = this._use(bu), fb = [], bsE = null;
  if (detected && this._shown('bursts') && focus !== null && focus !== undefined) bsE = this._get('bsizes', 'burst_sizes', { t0: sp[0], t1: sp[1], electrodes: [focus] });
  var bsv = this._use(bsE), sizes = bsv ? bsv[String(focus)] : null, S = this._use(statsE);
  if (buv && focus !== null && focus !== undefined && buv[String(focus)]) { var Bf = buv[String(focus)], nb = Bf.shape ? Bf.shape[0] : Bf.length;
    for (var i = 0; i < nb; i++) { var a0 = Bf.shape ? Bf[2 * i] : Bf[i][0], a1 = Bf.shape ? Bf[2 * i + 1] : Bf[i][1]; fb.push({ start: a0, end: a1, size: sizes ? (sizes.shape || Array.isArray(sizes) ? sizes[i] : null) : null }); } }
  var burstRows = fb.slice(0, 200).map(function (b) { return { start: b.start.toFixed(3), dur: (b.end - b.start).toFixed(3), size: b.size === null || b.size === undefined ? '\u2026' : String(b.size),
    go: function () { var span = sp[1] - sp[0], Lw = Math.max(0.005, b.end - b.start + 1); self._setV({ z: Math.log2(span / Lw), v0: b.start - 0.5 }); } }; });
  var bView = s.burstView === 'electrode' ? 'electrode' : 'list', scopeIds = (function () { var ok = self._okIds(), sl = sel.filter(function (e) { return ok.indexOf(e) >= 0; }); return sl.length ? sl : ok; })();
  var perEl = S ? scopeIds.slice(0, 144).map(function (e) { var r = S[String(e)] || {}; return { e: String(e), count: sFmt('burst_count', r.burst_count), rate: sFmt('burst_rate_per_min', r.burst_rate_per_min), share: sFmt('burst_spike_fraction', r.burst_spike_fraction) }; }) : [];
  var KEYS = { Culture: ['rate_hz', 'isi_cv', 'mean_isi_s', 'burst_rate_per_min', 'burst_spike_fraction'], Spikes: ['n', 'rate_hz', 'isi_cv', 'mean_isi_s'], Bursts: ['burst_count', 'burst_rate_per_min', 'burst_spike_fraction'] }[mode].filter(function (k) { return self._statDef(k)[5] <= li && cp.indexOf(k) >= 0; });
  var okSel = sel.filter(function (e) { return self._okIds().indexOf(e) >= 0; });
  var sumE = detected && this._shown('summary') && KEYS.length ? this._get('sum', 'boxes', Object.assign({ stats: KEYS, names: [rec], t0: sp[0], t1: sp[1] }, okSel.length ? { electrodes: okSel } : {})) : null, sumV = this._use(sumE);
  var sumRows = KEYS.map(function (k) { var dd = self._statDef(k), B = sumV && sumV.stats[k] && sumV.stats[k].rows[0] ? sumV.stats[k].rows[0].box : null;
    return { label: dd[2], v: B ? sFmt(k, B.med) + ' (' + sFmt(k, B.q1) + '\u2013' + sFmt(k, B.q3) + ')' : sumV ? '\u2014' : '\u2026', unit: dd[3] + (B ? (dd[3] ? ' \u00b7 ' : '') + 'n ' + B.n : ''), info: ib(dd[1], 'bar') }; });
  if (sumE && sumE.state === 'error') { pn.summary.err = sumE.error; pn.summary.hasErr = true; }
  // ------------------------------------------------------------ the analysis parameters (A6): the burst thresholds, the engine's (block 68 settings)
  var BUR = [['max_begin_isi_s', 'burst_max_begin_isi_s', 'Largest interval to start', 's', '0.01', 'a'], ['max_end_isi_s', 'burst_max_end_isi_s', 'Largest interval inside', 's', '0.01', 'b'],
    ['min_ibi_s', 'burst_min_ibi_s', 'Smallest gap between bursts', 's', '0.01', 'g'], ['min_duration_s', 'burst_min_duration_s', 'Smallest duration', 's', '0.005', 'D_min'], ['min_spikes', 'burst_min_spikes', 'Fewest spikes', 'spikes', '1', 'm']];
  // the engine takes the five burst thresholds together: a change sends all five, one changed
  var bset = (d.settings && d.settings.bursts) || {}, burstSet = BUR.map(function (q) { var ctl = 'bursts.' + q[0], dr = s.drafts[ctl], v = dr !== undefined ? dr : String(bset[q[0]]);
    return { label: q[2], sym: q[5], value: v, text: String(bset[q[0]]), unit: q[3], step: q[4], ctl: ctl, err: s.setErr[ctl] || '', hasErr: !!s.setErr[ctl],
      input: function (ev) { var dd = Object.assign({}, self.state.drafts); dd[ctl] = String(ev.target.value); self.setState({ drafts: dd }); },
      commit: function (ev) { if (ev && ev.type === 'keydown' && ev.key !== 'Enter') return; var raw = ev && ev.target && ev.target.value !== undefined ? String(ev.target.value) : self.state.drafts[ctl]; if (raw === undefined || raw === String(bset[q[0]])) return; var num = Number(raw), ch = {};
        ch[q[0]] = raw === '' || !isFinite(num) ? raw : num; self._setSettings(ctl, { bursts: Object.assign({}, bset, ch) }); }, info: ib(q[1]) }; });
  var computedChips = this._STATS().filter(function (dd) { return dd[5] <= li; }).map(function (dd) { var on = cp.indexOf(dd[0]) >= 0;
    return Object.assign(chip(self._statLabel(dd), on, function () { var c2 = self._computed().slice(); if (on) { if (c2.length > 1) c2 = c2.filter(function (k) { return k !== dd[0]; }); } else c2 = self._STATS().map(function (x) { return x[0]; }).filter(function (k) { return c2.indexOf(k) >= 0 || k === dd[0]; }); self.setState({ computed: c2 }); }), { info: ib(dd[1]) }); });
  var cmpOffered = L.length > 1, cmpChips = L.map(function (r) { var on = names.indexOf(r.name) >= 0, open = r.name === rec;
    return chip(r.name, on, function () { var C2 = names.filter(function (n) { return n !== r.name && n !== rec; }); if (!on) C2.push(r.name); self.setState({ stats_compare: [rec].concat(C2) }); }, open); });
  // ------------------------------------------------------------ the metadata and the state pages
  var meta = page === 'meta' ? this._get('meta', 'metadata', {}) : null, metaV = this._use(meta), metaGroups = metaV ? this._metaGroups(metaV) : [];
  metaGroups.forEach(function (g) { g.info = ib(g.id); });
  var ML = T.labels, chainV = stateV ? stateV.object_chain : [], plainRowsOf = function (params, pm) { return Object.keys(params || {}).map(function (k) { var v = params[k];
      return { name: (pm || {})[k] || self._pretty(k), lib: k, v: exp ? JSON.stringify(v) : self._plainVal(v, '', k), hasRows: false, rows: [], depth: 0, head: '', hasHead: false }; }); };
  var stepTitle = function (c) { var p = c.params || {}; if (c.name === 'bandpass_filter') return 'Band-pass ' + self._n(p.freq_min) + '-' + self._n(p.freq_max) + ' Hz' + (p.filter_order !== undefined ? ', order ' + p.filter_order : '');
    if (c.name === 'common_reference') return 'Reference: ' + (p.operator || '') + (p.groups ? ' per probe row' : ''); return (ML.steps[c.name] || {}).name || self._pretty(c.name); };
  var chain = chainV.map(function (c, k) { var bp = c.name === 'bandpass_filter', cr = c.name === 'common_reference';
    return { n: String(k + 1), title: stepTitle(c), lib: c.name + ' \u00b7 ' + c['class'], filt: bp ? 'filtered' : '', info: bp ? ib('raw_bandpass_hz') : cr ? ib('raw_reference') : ib('state_chain'), kw: plainRowsOf(c.params, (ML.steps[c.name] || {}).params) }; });
  var TS = ML.tool_steps, det = d.settings ? d.settings.detection : null;
  var whenOf = function (q) { return q && q.when_utc ? String(q.when_utc).replace('T', ' ').replace('Z', ' UTC') : ''; };
  var stepRows = stateV ? stateV.steps.filter(function (q) { return q.name === 'detection' || q.name === 'exclusion' || q.name === 'trace'; }).map(function (q, k) {
    var what = q.name === 'detection' ? (kind === 'spikes' ? 'spike trains of the file' : det ? (det.peak_sign === 'neg' ? 'negative' : det.peak_sign === 'pos' ? 'positive' : 'both') + ' peaks beyond ' + det.detect_threshold + ' \u00d7 the noise level' : '\u2014')
      : q.name === 'exclusion' ? (counts ? counts.hand + ' by hand \u00b7 ' + counts.below + ' below ' + ext.mfr_threshold_hz + ' Hz' + (ext.mfr_max_hz !== null && ext.mfr_max_hz !== undefined ? ' \u00b7 ' + counts.above + ' above ' + ext.mfr_max_hz + ' Hz' : '') : '\u2026')
      : 'the pooled trace \u00b7 ' + self._n(ext.w_size_s * 1000) + ' ms bins \u00b7 ' + self._n(ext.gaussian_window_s * 1000) + ' ms Gaussian';
    var where = q.scope === 'whole' ? 'whole recording' : q.scope === 'span' ? 'a span (preview)' : 'not done', saved = q.saved ? 'saved' + (whenOf(q) ? ' \u00b7 ' + whenOf(q) : '') : q.scope ? 'not saved' + (whenOf(q) ? ' \u00b7 ' + whenOf(q) : '') : '\u2014';
    var kv = function (nm, v) { return { name: nm, lib: '', v: v, hasRows: false, rows: [], depth: 0, head: '', hasHead: false }; };
    return { n: String(chainV.length + k + 1), step: TS[q.name === 'trace' ? 'smoothing' : q.name] || self._pretty(q.name), rows: [kv('What', what), kv('Where', where), kv('Saved', saved)], info: ib(q.name === 'detection' ? 'detect_threshold' : q.name === 'exclusion' ? 'excluded_electrodes' : 'gaussian_window_s') }; }) : [];
  // ------------------------------------------------------------ the arrangement page (G6, V1)
  var ARR = T.arrs, A = G.A, az = s.azone || null, preset = this._preset(), aspect = G.H / G.W;
  var pct = function (r, Wd, Hd) { return { l: (100 * r.x / Wd).toFixed(2) + '%', t: (100 * r.y / Hd).toFixed(2) + '%', w: (100 * r.w / Wd).toFixed(2) + '%', h: (100 * r.h / Hd).toFixed(2) + '%' }; };
  var miniSlots = this._slotRects(A, 1000, 1000 * aspect, 12).map(function (r) { var p = G.slots[r.id], P2 = pct(r, 1000, 1000 * aspect), n2 = r.id.slice(1);
    return { id: r.id, l: P2.l, t: P2.t, w: P2.w, h: P2.h, label: p ? PN[p].title : '+', has: !!p, on: az === r.id, bg: az === r.id ? 'var(--sel)' : 'transparent', bd: az === r.id ? 'var(--accent)' : 'var(--line)',
      pick: function () { self.setState({ azone: az === r.id ? null : r.id }); }, clear: function () { self._setLayout(G.arr, self._assign(G.slots, r.id, null)); },
      name: 'Slot ' + n2 + ', ' + (p ? PN[p].title : 'empty'), clearName: 'Empty slot ' + n2 }; });
  var thumbs = Object.keys(ARR.arrangements).map(function (id) { var A2 = ARR.arrangements[id]; return { id: id, title: A2.title, on: G.arr === id, bd: G.arr === id ? 'var(--accent)' : 'var(--line)', pick: function () { self._pickArr(id); },
    rects: self._slotRects(A2, 100, 62, 4).map(function (r) { var P3 = pct(r, 100, 62); return { l: P3.l, t: P3.t, w: P3.w, h: P3.h }; }) }; });
  var panelList = this._panelIds().map(function (p) { var where = Object.keys(G.slots).filter(function (k) { return G.slots[k] === p; })[0], fits = !az || self._shape(p) !== 'wide' || self._isWide(A, az);
    return Object.assign(chip(PN[p].title, !!where, function () { if (az && fits) { self._setLayout(G.arr, self._assign(G.slots, az, p)); self.setState({ azone: null }); } }, !az || !fits),
      { at: where ? 'slot ' + where.slice(1) : 'not placed', why: fits ? '' : 'needs a wide place', dimOp: fits ? '1' : '0.4' }); });
  var presetChips = this._MODES().map(function (m) { return chip(m, !G.own && preset === m, function () { self.setState({ preset: m, arr: null, slots: null, expand: null, showBursts: null, rView: null }); }); })
    .concat([chip('My arrangement', G.own, function () { if (s.mine) self.setState({ arr: s.mine.arr, slots: s.mine.slots, expand: null }); }, !s.mine)]);
  // ------------------------------------------------------------ the status row (the page's foot)
  var pre = d.settings ? d.settings.preprocessing || [] : [], chips2 = [];
  pre.forEach(function (q) { var p = q.params || {}; chips2.push(q.name === 'bandpass_filter' ? 'band-pass ' + self._n(p.freq_min) + '\u2013' + self._n(p.freq_max) + ' Hz' + (p.filter_order !== undefined ? ', order ' + p.filter_order : '') : q.name === 'common_reference' ? 'reference' : (ML.steps[q.name] || {}).name || q.name); });
  chips2.push(kind === 'spikes' ? 'spike trains' : !detected ? 'not detected' : d.detected.scope === 'span' ? 'detection ' + self._n(d.detected.span[0]) + '\u2013' + self._n(d.detected.span[1]) + ' s' : 'detection');
  if (counts) chips2.push('exclusion ' + (counts.hand + counts.below + counts.above));
  var stateChips = chips2.map(function (t) { return { label: t, go: function () { self.setState({ page: 'state', more: null }); } }; });
  var busy = this._data().pending() > 0 || s.detecting;
  // ------------------------------------------------------------ the values
  return {
    ready: true, loading: '', setRoot: this.setRoot, setCentre: this.setCentre, isExpert: exp, isStd: std, explOn: explOn,
    modeTabs: modeTabs, modeInfo: ib('analysis_mode', 'bar'), recLabel: rec, recMany: L.length > 1, recOne: L.length <= 1, recOpen: !!s.recOpen && L.length > 1, toggleRec: function () { self.setState({ recOpen: !s.recOpen, wfOpen: false }); }, recItems: recItems,
    wfLabel: 'Infer from a recording', wfOpen: !!s.wfOpen, toggleWf: function () { self.setState({ wfOpen: !s.wfOpen, recOpen: false }); }, wfInfo: ib('workflow_kind', 'bar'),
    bodyCols: page ? '52px ' + sheetW + 'px minmax(0, 1fr)' : '52px minmax(0, 1fr)', rail: rail, sheetOn: !!page, pageTitle: pageTitle, closePage: function () { self.setState({ page: null }); },
    isMeta: page === 'meta', isState: page === 'state', isSettings: page === 'settings', isParams: page === 'params', isArrange: page === 'arrange',
    sheetX: sheetX || noX, hasSheetX: !!sheetX, barX: barX || noX, hasBarX: !!barX, xClose: function () { self.setState({ xsel: null }); },
    pn: pn, detect: function () { self._detect(); }, detectErr: s.detectErr || '', hasDetectErr: !!s.detectErr,
    // probe
    legend: legend, selAll: function () { self.setState({ sel: self._ids() }); }, selNone: function () { self.setState({ sel: [] }); }, selInvert: function () { var c = self._sel(); self.setState({ sel: self._ids().filter(function (e) { return c.indexOf(e) < 0; }) }); },
    selCount: sel.length + ' of ' + this._ids().length + ' selected', excludeDis: !sel.length,
    exclude: function () { var cur = ((self._desc() || {}).settings || {}).excluded || []; self._setSettings('excluded', { excluded: cur.concat(self._sel().filter(function (e) { return cur.indexOf(e) < 0; })).sort(function (a, b) { return a - b; }) }); },
    include: function () { var cur = ((self._desc() || {}).settings || {}).excluded || [], c = self._sel(); self._setSettings('excluded', { excluded: cur.filter(function (e) { return c.indexOf(e) < 0; }) }); },
    includeAll: function () { self._setSettings('excluded', { excluded: [] }); }, exclErr: s.setErr.excluded || '', hasExclErr: !!s.setErr.excluded,
    exclCount: (counts ? counts.hand : '\u2026') + ' excluded', exclInfo: ib('excluded_electrodes', 'probe'),
    idsChips: [chip('Ids off', !s.probeIds, function () { self.setState({ probeIds: false }); }), chip('Ids on', !!s.probeIds, function () { self.setState({ probeIds: true }); })],
    thetaText: ext.mfr_threshold_hz + ' Hz', maxText: ext.mfr_max_hz === null || ext.mfr_max_hz === undefined ? 'off' : ext.mfr_max_hz + ' Hz', thetaInfo: ib('mfr_threshold_hz', 'probe'), maxInfo: ib('mfr_max_hz', 'probe'),
    probeAria: 'The probe: ' + this._ids().length + ' electrodes, row 0 at the bottom; the outline of each says its status. Click picks one, shift-click adds, drag selects a rectangle.',
    // map
    statList: statList('map'), statListP: statList(), statInfo: ib('map_statistic', 'map'), statInfoP: ib('map_statistic'), statName: sd[2],
    mapModes: mapModes, modeInfoMap: ib('map_mode', 'map'), modeInfoMapP: ib('map_mode'), smoothChips: smoothChips, smoothInfo: ib('map_smooth_um', 'map'), smoothInfoP: ib('map_smooth_um'),
    rangeChips: rangeChips, rangeInfo: ib('map_color_range'), isFixed: mo.range === 'fixed', mapLo: String(typeof s.mapLo === 'number' ? s.mapLo : ''), mapHi: String(typeof s.mapHi === 'number' ? s.mapHi : ''),
    setMapLo: function (e) { var v = Number(e.target.value); if (e.target.value !== '' && isFinite(v)) self.setState({ mapLo: v }); }, setMapHi: function (e) { var v = Number(e.target.value); if (e.target.value !== '' && isFinite(v)) self.setState({ mapHi: v }); },
    scaleBg: 'linear-gradient(90deg, ' + (ramp.length ? ramp.join(', ') : 'transparent, transparent') + ')', scaleLo: scLo === null ? '\u2026' : sFmt(mo.stat, scLo),
    scaleHiU: (scHi === null ? '\u2026' : sFmt(mo.stat, scHi)) + (sd[3] ? '\u00a0' + sd[3] : ''), removedText: foot ? foot.removed + ' removed' : '\u2026',
    mapAria: 'Map of ' + sd[2] + ' on the probe, ' + (mo.mode === 'interp' ? 'interpolated, fading towards the removed electrodes' : 'one cell per electrode') + '; the outline of each electrode says its status.',
    // well and box plots
    wellLine: wellLine, wellCount: wb ? wb.n + ' of ' + (counts ? counts.ok : '\u2026') + ' electrodes' : '', wellInfo: ib('stat_well_summary', 'well'), wellInfoP: ib('stat_well_summary'),
    binChips: binChips, kdeChips: kdeChips, kdeInfo: ib('well_smooth', 'well'), kdeInfoP: ib('well_smooth'), statsInfo: ib('stats_boxplot', 'stats'), statsCount: counts ? counts.ok + ' electrodes' : '\u2026',
    setScv: this.setScv, statsCvH: Math.max(statsFull, statsVis) + 'px', statsVisH: statsVis + 'px', statsFade: statsFull > statsVis + 1 && !s.statsEnd,
    statsScroll: function (ev) { var el = ev && ev.currentTarget, top = el ? el.scrollTop : 0, end = !el || top + el.clientHeight >= el.scrollHeight - 2; if (end !== !!self.state.statsEnd || top !== (self.state.statsTop || 0)) self.setState({ statsEnd: end, statsTop: top }); },
    pointsChips: [['all', 'All'], ['beyond', 'Beyond the whiskers']].map(function (q) { return chip(q[1], (s.stats_points === 'beyond' ? 'beyond' : 'all') === q[0], function () { self.setState({ stats_points: q[0] }); }); }),
    cmpOffered: cmpOffered, cmpOnNow: names.length > 1, cmpInfo: ib('stats_compare', 'stats'), cmpInfoP: ib('stats_compare'), cmpChips: cmpChips, cmpSpans: cmpSpans, hasCmpSpans: !!cmpSpans,
    // train, raster, trace, ISI
    trainTitle: focus !== null && focus !== undefined ? 'electrode ' + focus : '\u2014', trainStats: S && focus !== null && focus !== undefined && S[String(focus)] ? S[String(focus)].n + ' spikes \u00b7 ' + S[String(focus)].burst_count + ' bursts' : '\u2026',
    trainPrev: function () { var ok = self._okIds(), k = ok.indexOf(focus); self.setState({ focus: ok[(k - 1 + ok.length) % ok.length] }); }, trainNext: function () { var ok = self._okIds(), k = ok.indexOf(focus); self.setState({ focus: ok[(k + 1) % ok.length] }); },
    orderChips: orderChips, rselChips: rselChips, orderInfo: ib('raster_order', 'raster'), rselInfo: ib('raster_selection', 'raster'), orderInfoP: ib('raster_order'), rselInfoP: ib('raster_selection'),
    rViewChips: rViewChips, showBChips: showBChips, showBInfo: ib('stat_burst', 'raster'), showBInfoP: ib('stat_burst'), ovChips: ovChips, ovInfo: ib('gaussian_window_s', 'raster'),
    rawModeChips: rawModeChips, rawModeInfo: ib('raster_selection', 'raster'), isRawView: rView === 'raw', hasRawScale: !!rn && rView === 'raw', rawLo: '-' + rCs + ' \u00b5V', rawHi: '+' + rCs + ' \u00b5V',
    rawCap: rn && rn.exact && rn.span * (d.fs_hz || 1) <= rn.px ? 'voltage' : 'voltage, mid-range per cell', rawRamp: 'linear-gradient(to right, ' + [1, 2, 3, 4, 5, 6, 7].map(function (k) { return 'var(--div-' + k + ')'; }).join(', ') + ')',
    rasterCount: units.length + ' electrodes', libOrder: 'sort_by_depth', libSel: 'unit_ids', libRange: 'time_range', libW: 'window_ms', libB: 'bin_ms', winText: winText,
    zoomIn: function () { self._zoom(2); }, zoomOut: function () { self._zoom(0.5); }, scrollL: function () { self._scroll(-0.5); }, scrollR: function () { self._scroll(0.5); }, fitT: function () { self._fitT(); }, tFitOn: zT === 1,
    rasterAria: (rView === 'raw' ? 'Raw traces' : 'Raster') + ' of ' + units.length + ' electrodes, one row each, the first at the bottom, from ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. The wheel zooms, drag pans, double-click fits; click a row to pick its electrode.',
    timeAria: 'From ' + w[0].toFixed(2) + ' to ' + w[1].toFixed(2) + ' s. The wheel zooms around the pointer, shift and the wheel pans, drag pans, double-click fits.',
    traceOf: (function () { var te = self._data().previous(self._key('trace', {})); return te && te.regions ? te.regions.length + ' regions' : '\u2026'; })(), traceUnit: 'spikes per bin per electrode',
    traceDt: this._n((ext.w_size_s || 0) * 1000) + ' ms', traceSigma: this._n((ext.gaussian_window_s || 0) * 1000) + ' ms', wInfo: ib('w_size_s', 'trace'), gInfo: ib('gaussian_window_s', 'trace'),
    isiW: String(s.isiW), isiB: String(s.isiB), isiWInfo: ib('isi_window_ms', 'isi'), isiBInfo: ib('isi_bin_ms', 'isi'), isiWInfoP: ib('isi_window_ms'), isiBInfoP: ib('isi_bin_ms'),
    setIsiW: function (e) { var v = Number(e.target.value); if (e.target.value !== '' && isFinite(v) && v > 0) self.setState({ isiW: v }); }, setIsiB: function (e) { var v = Number(e.target.value); if (e.target.value !== '' && isFinite(v) && v > 0) self.setState({ isiB: v }); },
    isiOf: (function () { var u = self._isiUnits(); return u.length > 1 ? 'electrodes ' + u.join(', ') : u.length ? 'electrode ' + u[0] : '\u2014'; })(),
    // bursts and summary
    bViewChips: [['list', 'The bursts'], ['electrode', 'Per electrode']].map(function (q) { return chip(q[1], bView === q[0], function () { self.setState({ burstView: q[0] }); }); }),
    isList: bView === 'list', isPerEl: bView === 'electrode', burstRows: burstRows, burstMore: fb.length > 200, burstMoreText: (fb.length - 200) + ' more', burstNone: !!buv && !fb.length, burstWait: !buv && detected,
    burstCount: buv ? fb.length + ' bursts \u00b7 electrode ' + focus : '\u2026', perEl: perEl, durInfo: ib('burst_duration_s', 'bar'), sizeInfo: ib('burst_size_spikes', 'bar'), bcInfo: ib('stat_burst_count', 'bar'), brInfo: ib('stat_burst', 'bar'), bsInfo: ib('stat_burst_spike_fraction', 'bar'),
    copySummary: function () { var t2 = sumRows.map(function (r) { return r.label + '\t' + r.v + '\t' + r.unit; }).join('\n');
      try { if (navigator.clipboard) navigator.clipboard.writeText(t2).catch(function () {}); } catch (e) { /* refused */ } self.setState({ copied: (self.state.copied || 0) + 1 }); }, copiedText: s.copied ? 'copied' : '',
    sumRows: sumRows, sumScope: (okSel.length ? okSel.length + ' selected electrodes' : (counts ? counts.ok : '\u2026') + ' analysed electrodes') + ' \u00b7 median (quartiles)',
    // settings page
    recPath: this._pathParts((L.filter(function (r) { return r.name === rec; })[0] || {}).path || ''), recItemsS: recItems, recInfo: ib('selected_recording'), recDur: this._n(Tt) + ' s', recKind: kind === 'raw' ? 'voltage' : 'spike trains', kindInfo: ib('source_kind'),
    spanInfo: ib('recording_span'), t0: String(sp[0]), t1: String(sp[1]), spanMax: String(this._bounds()[1]), t0Text: this._n(sp[0]) + ' s', t1Text: this._n(sp[1]) + ' s',
    spanLeft: this._pctOf(sp[0]), spanRight: this._pctOf(sp[1]), spanSelL: (100 * (sp[0] - this._bounds()[0]) / Math.max(1e-9, this._bounds()[1] - this._bounds()[0])).toFixed(3) + '%', spanWidth: (100 * (sp[1] - sp[0]) / Math.max(1e-9, this._bounds()[1] - this._bounds()[0])).toFixed(3) + '%', setSpanTrack: this._trackRef(),
    cacheInfo: ib('cache_folder'), cachePath: this._pathParts((function () { var p = (L.filter(function (r) { return r.name === rec; })[0] || {}).path || ''; return p.slice(0, p.lastIndexOf('/') + 1) + 'sbitool_cache/' + rec + '/'; })()),
    // analysis page
    burstSet: burstSet, thEdit: std, thRo: !std, computedChips: computedChips,
    // metadata and state
    metaGroups: metaGroups, metaQ: String(s.metaQ || ''), setMetaQ: function (e) { self.setState({ metaQ: String(e.target.value || '') }); }, metaNone: !!metaV && !metaGroups.length,
    metaWait: !metaV, isTrains: !!metaV && metaV.spikeinterface === false, metaErr: meta && meta.state === 'error' ? meta.error : '',
    chain: chain, hasChain: chain.length > 0, chainInfo: ib('state_chain'), filtInfo: ib('state_is_filtered'), stepRows: stepRows, pipeJson: JSON.stringify(chainV.map(function (c) { return { name: c.name, params: c.params }; }), null, 1),
    // arrangement
    miniSlots: miniSlots, miniPad: (100 * aspect).toFixed(2) + '%', thumbs: thumbs, panelList: panelList, presetChips: presetChips, arrInfo: ib('panel_arrangement'), presetInfo: ib('arrangement_preset'),
    resetArr: function () { self.setState({ preset: mode, arr: null, slots: null, azone: null, expand: null }); }, arrJson: JSON.stringify({ layout: 'analysis', arrangement: G.arr, slots: G.slots }, null, 1),
    azoneText: az ? 'slot ' + az.slice(1) + ': choose a panel' : 'choose a slot',
    // status row
    statusRec: rec + ' \u00b7 ' + this._n(Tt) + ' s', statusSpan: 'span ' + sp[0].toFixed(1) + '\u2013' + sp[1].toFixed(1) + ' s', stateChips: stateChips, statusJob: busy ? (P.marks ? P.marks.word : 'Computing') : ''
  };
}
// G4b: a path cut in its middle when it does not fit (the head shrinks with an ellipsis; the last two parts stay)
_pathParts(p) { var parts = String(p).split('/'), n = parts[parts.length - 1] === '' ? 3 : 2, tail = parts.slice(-n).join('/'); return { head: String(p).slice(0, String(p).length - tail.length), tail: tail, full: String(p) }; }
_pctOf(t) { var b = this._bounds(); return 'calc(19px + (100% - 38px) * ' + ((t - b[0]) / Math.max(1e-9, b[1] - b[0])).toFixed(5) + ')'; }
_recompute(p) { var fams = { probe: ['status'], map: ['map', 'status'], well: ['hist', 'kde', 'box1', 'stats'], stats: ['boxes'], raster: ['spikes', 'bursts', 'raw', 'trace'], train: ['spikes', 'bursts'], trace: ['trace'], isi: ['isi'], bursts: ['bursts', 'bsizes'], summary: ['sum'] }[p] || [];
  var D = this._data(); fams.forEach(function (f) { D.invalidate(f + '?'); }); this.setState({ more: null }); }
// G5: the span's one slider -- a track with two handles; a pointer moves the nearer handle, the arrow keys the focused one
_trackRef() { var self = this; if (this._trCb) return this._trCb;
  this._trCb = function (el) { if (self._trEl && self._trL) Object.keys(self._trL).forEach(function (t) { self._trEl.removeEventListener(t, self._trL[t]); }); self._trEl = el; self._trL = null; if (!el) return;
    var at = function (ev) { var r = el.getBoundingClientRect(), b = self._bounds(); return b[0] + Math.max(0, Math.min(1, (ev.clientX - r.left - 19) / Math.max(1, r.width - 38))) * (b[1] - b[0]); };
    var L = { pointerdown: function (ev) { var t = at(ev), sp = self._span(), h = Math.abs(t - sp[0]) <= Math.abs(t - sp[1]) ? 0 : 1; self._trDrag = h; try { el.setPointerCapture(ev.pointerId); } catch (e) { /* none */ } self._spanHandle(h, t); },
      pointermove: function (ev) { if (self._trDrag !== undefined && self._trDrag !== null) self._spanHandle(self._trDrag, at(ev)); },
      pointerup: function () { self._trDrag = null; },
      keydown: function (ev) { var h = ev.target && ev.target.getAttribute ? ev.target.getAttribute('data-h') : null; if (h === null) return; var dd = ev.key === 'ArrowLeft' || ev.key === 'ArrowDown' ? -1 : ev.key === 'ArrowRight' || ev.key === 'ArrowUp' ? 1 : 0; if (!dd) return;
        var sp = self._span(); self._spanHandle(+h, sp[+h] + dd * (ev.shiftKey ? 1 : 0.1)); ev.preventDefault(); } };
    Object.keys(L).forEach(function (t) { el.addEventListener(t, L[t]); }); self._trL = L; };
  return this._trCb; }
_spanHandle(h, t) { var sp = this._span(); t = Math.round(t * 10) / 10; if (h === 0) this._setSpan(Math.min(t, sp[1] - 0.1), sp[1]); else this._setSpan(sp[0], Math.max(t, sp[0] + 0.1)); }
}
