// The kit's component (contract GD0-GD11, with V1, V5.4, V7.4, V8.2): the ONE implementation of the shell, the panel
// and its head, the status icons and their popover, the waiting spiral, the information and parameters panels, the
// Run card and Run panel with the checklist, the problems, the Configuration page, the splitters, the presets and
// arrangements, the settings menu, the time navigator's gestures, the n-dimensional view's gestures and the tours.
// A layout is the object returned by kitLayout(kit) (README.md, "The interface"); it supplies its panels' drawings,
// its parameters, its steps, its model and its data, and NOTHING of the shell. kit_build.py inlines, before this file:
// KIT_PALS, KIT_COLORS, KIT_ARRS, KIT_TOURS, KIT_DATA (JSON), logoSpinner (shared/logo_spinner.js), the tour runtime
// (shared/tour_rt.js), kitDraw, kitView, kitNav and the layout's kitLayout. ASCII only.
// KIT_STATES, KIT_PAGE_KINDS and KIT_LAYOUTS (U5, U6, U9, U11) are defined in kit_parts.js, inlined before this file
// what each layer adds, in every frame (U13)
var KIT_LAYER_TABLE = { guided: 'the plain parts: results, the plain explanation, how to read it, the main panels', standard: 'the formal definitions and estimators; every main panel and parameter',
  expert: 'every panel, the configuration keys, the code\u2019s functions and the result keys', author: 'what writes the project: the saved arrangement, the configuration as written, the job' };
class Component extends DCLogic {
// with a host (README (13), H1) the first state is the project's; without one this is the default constructor
constructor(...args) { super(...args); var H = this._hs(); if (H && H.initial) { var o = H.initial() || {}; this.state = Object.assign({}, this.state || {}, this._patchOf(o, {}), this._putResults(o, {}), this._adoptOf(o)); } }
// ------------------------------------------------------------------ constants
_G() { return { top: 46, bar: 30, rail: 52, head: 34, pad: 3, inset: 6, split: 8, minW: 220, minPic: 92, navC: 44, navF: 44, legend: 26, rmW: 288, rmMin: 240, rmMax: 440, strip: 52, sheetW: 340, acts: 36, actH: 230 }; }
_LAYERS() { return ['guided', 'standard', 'expert', 'author']; }
_ICONS() { return {
  info: 'M8 2.6a5.4 5.4 0 1 0 .01 0z M8 7.3v4 M8 5.1v.05',
  params: 'M2.5 4.5h11 M2.5 8h11 M2.5 11.5h11 M5.5 3v3 M10.5 6.5v3 M7 10v3',
  more: 'M3.6 8h.05 M8 8h.05 M12.4 8h.05',
  expand: 'M9.5 2.5h4v4 M13.5 2.5l-4.5 4.5 M6.5 13.5h-4v-4 M2.5 13.5l4.5-4.5',
  collapse: 'M13.5 6.5h-4v-4 M9.5 6.5l4-4 M2.5 9.5h4v4 M6.5 9.5l-4 4',
  ok: 'M8 2.6a5.4 5.4 0 1 0 .01 0z M5.4 8.2l1.8 1.8 3.5-3.7',
  flag: 'M4 13.5V2.5 M4 3h7.5l-1.8 2.7 1.8 2.7H4',
  stale: 'M12.9 6.4A5.2 5.2 0 1 0 13.2 9.4 M13.2 3.2v3.3H9.9',
  computing: 'M8 2.6v1.8 M8 11.6v1.8 M2.6 8h1.8 M11.6 8h1.8 M4.2 4.2l1.3 1.3 M10.5 10.5l1.3 1.3 M4.2 11.8l1.3-1.3 M10.5 5.5l1.3-1.3',
  notrun: 'M8 2.6a5.4 5.4 0 1 0 .01 0z',
  needs: 'M8 2.6l5.9 10.4H2.1z M8 6.6v3 M8 11.3v.05',
  reset: 'M3.2 8a4.8 4.8 0 1 0 1.4-3.4 M3.2 2.8v2.6h2.6',
  play: 'M5 3.2l7.5 4.8L5 12.8z', pause: 'M5.5 3.5v9 M10.5 3.5v9',
  close: 'M4 4l8 8 M12 4l-8 8',
  arrange: 'M3 3h6v6H3z M11 3h6v6h-6z M3 11h6v6H3z M11 11h6v6h-6z',
  config: 'M5 2.5h7l3 3v12H5z M12 2.5v3h3 M7.5 9h5 M7.5 12h5 M7.5 15h3',
  tours: 'M10 3a7 7 0 1 0 .01 0z M8 8a2 2 0 1 1 3 1.7c-.8.5-1 .9-1 1.8 M10 14.5v.5',
  page: 'M4 3.5h12v13H4z M7 7h6 M7 10h6 M7 13h3',
  // added 2026-12-02 (2): icons a layout's tools may name
  focus: 'M8 4.5v-2 M8 13.5v-2 M4.5 8h-2 M13.5 8h-2 M8 5.6a2.4 2.4 0 1 0 .01 0z',
  neighbours: 'M8 6.4a1.6 1.6 0 1 0 .01 0z M3.5 2.5a1.2 1.2 0 1 0 .01 0z M12.5 3.5a1.2 1.2 0 1 0 .01 0z M4.2 10.1a1.2 1.2 0 1 0 .01 0z M12 10.6a1.2 1.2 0 1 0 .01 0z',
  probe: 'M2.5 2.5h11v11h-11z M5.3 5.3h.01 M8 5.3h.01 M10.7 5.3h.01 M5.3 8h.01 M8 8h.01 M10.7 8h.01 M5.3 10.7h.01 M8 10.7h.01 M10.7 10.7h.01',
  regions: 'M6 3.2a2.8 2.8 0 1 0 .01 0z M10.5 3.7a2.8 2.8 0 1 0 .01 0z M8.2 7.7a2.8 2.8 0 1 0 .01 0z',
  list: 'M5.5 4.5h8 M5.5 8h8 M5.5 11.5h8 M2.5 4.5h.01 M2.5 8h.01 M2.5 11.5h.01',
  layers: 'M8 2.5l5.5 3-5.5 3-5.5-3z M2.5 8l5.5 3 5.5-3 M2.5 10.5l5.5 3 5.5-3' }; }
_icon(k) { var I = this._ICONS(); return I[k] || k; }
// the inlined libraries
_lib() { if (this._LB) return this._LB; var D = kitDraw(); this._LB = { D: D, V: kitView(D), N: kitNav(D) }; return this._LB; }
_L() { if (!this._LY) { var self = this; this._LY = kitLayout(this._kitApi()); this._PB = kitProbeMerge(this._LY);   /* a layout's `probe` (kit_probe.js, step 2c) */ this._LY.panels.forEach(function (p) { self._PI = self._PI || {}; self._PI[p.id] = p; }); } return this._LY; }
_P(id) { this._L(); return (this._PI || {})[id]; }
_eq(a, b) { if (Array.isArray(a) || Array.isArray(b)) { if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false; var x = a.slice().sort(), y = b.slice().sort(); return x.every(function (v, i) { return v === y[i]; }); } return a === b; }
_pSteps(p) { return p.step ? [p.step] : (p.feeds || []); }
// a layout's callback: a throw is recorded in this._cbErr (kit_check.js fails on it) and the fallback is used
_cb(fn, args, fb, where) { try { var v = fn.apply(null, args); return v === undefined ? fb : v; } catch (e) { (this._cbErr = this._cbErr || []).push(where + ': ' + (e && e.message ? e.message : e)); return fb; } }
_par(id) { return this._L().params.filter(function (q) { return q.id === id; })[0]; }
_step(id) { return (this._L().steps || []).filter(function (q) { return q.id === id; })[0]; }
_host() { var h = this._hostExtra || {}; return { now: h.now || function () { return Date.now(); }, timer: h.timer || { set: function (f, ms) { return setTimeout(f, ms); }, clear: function (i) { clearTimeout(i); } },
  raf: h.raf || (typeof requestAnimationFrame !== 'undefined' ? function (f) { return requestAnimationFrame(f); } : function (f) { return setTimeout(f, 16); }),
  caf: h.caf || (typeof cancelAnimationFrame !== 'undefined' ? function (i) { cancelAnimationFrame(i); } : function (i) { clearTimeout(i); }) }; }
// what a layout may call (README.md, "The kit's API")
_kitApi() { var self = this; return {
  data: KIT_DATA, draw: function () { return self._lib().D; }, fmt: this._lib().D.fmtx, project: KIT_PROJECT, states: KIT_STATES,
  select: function (ids, how) { self.kitSelect(ids, how); }, hover: function (id) { self.kitHover(id); },
  setTime: function (a, b) { self.kitSetTime(a, b); }, setParam: function (id, v) { if (self._setOk(id)) self._setParam(id, v); }, setPhase: function (p, o) { self.kitSetPhase(p, o); }, setView: function (pid, opt, v) { self.kitSetView(pid, opt, v); },
  state: function () { return self._S(); }, patch: function (o) { self.kitPatch(o); }, figure: function (pid, o) { return self.kitFigure(pid, o); }, probe: function () { self._L(); return self._PB; } }; }
// ------------------------------------------------------------------ the settings (V1)
_st() { return this.state || {}; }
_layer() { var L = this._st().layer || this.props.layer || 'guided'; return this._LAYERS().indexOf(L) >= 0 ? L : 'guided'; }
_li() { return this._LAYERS().indexOf(this._layer()); }
_pal() { var p = this._st().pal || this.props.palette || KIT_PALS.order[0]; return KIT_PALS.palettes[p] ? p : KIT_PALS.order[0]; }
_font() { var f = this._st().font || this.props.font || 'Lato'; return f === 'Lora' ? 'Lora' : 'Lato'; }
_explainOn() { var s = this._st(); return s.explain === undefined ? !!this.props.explanations : !!s.explain; }
_motion() { var s = this._st(); if (s.motion !== undefined) return !!s.motion; if (this.props.motion === false) return false;
  if (typeof matchMedia !== 'undefined') { try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return false; } catch (e) {} } return true; }
_route() { var r = this._st().route || this.props.route; return r === 'hpc' ? 'hpc' : 'local'; }
_ex() { var L = this._L(); if (!L.example) return null; var e = this._st().ex || this.props.example || L.example.default; return L.example.options.some(function (o) { return o.id === e; }) ? e : L.example.default; }
// the colours (GD9): the palette's variables and the kit's sets
_C() { var k = this._pal(); if (this._CC && this._CCk === k) return this._CC; var p = KIT_PALS.palettes[k], K = KIT_COLORS.palettes[k];
  function lerp(r, t) { var n = r.length - 1, x = Math.max(0, Math.min(1, t)) * n, i = Math.min(n - 1, Math.floor(x)), f = x - i, a = r[i], b = r[i + 1];
    function h(s, o) { return parseInt(s.slice(o, o + 2), 16); } var c = [1, 3, 5].map(function (o) { return Math.round(h(a, o) + f * (h(b, o) - h(a, o))); });
    return '#' + c.map(function (v) { return (v < 16 ? '0' : '') + v.toString(16); }).join(''); }
  var C = { ground: p.ground, surface: p.surface, line: p.line, ink: p.ink, muted: p.muted, accent: p.accent, accent2: p.accent2, accent3: p.accent3, flag: p.flag, ok: p.ok, hair: p.hair, hair2: p.hair2, sel: p.sel, dark: !!p.dark,
    cat: function (n) { n = Math.max(1, n); if (n === 1) return [p.accent]; if (n > 12) { var out = []; for (var i = 0; i < n; i++) out.push(K.cat[12][i % 12]); return out; } return K.cat[n].slice(); },
    seq: function (t) { return lerp(K.seq, t); }, div: function (t) { return lerp(K.div, t); }, role: K.roles, recording: function (id) { return K.roles.recording[id] || p.muted; }, subregion: function (k) { return K.roles.subregion[(k - 1 + 900) % 9]; }, seqStops: K.seq.slice(), sim: function (t) { return lerp(K.roles.simRamp, t); }, simStops: K.roles.simRamp.slice(),   /* U10: a density or band of simulations: the ramp from the surface to role.simulations */ divStops: K.div.slice() };
  this._CC = C; this._CCk = k; return C; }
// ------------------------------------------------------------------ the model (GD11): names are data of the loaded model
_model() { return this._L().model || { name: '', parameters: [] }; }
_pname(i) { var M = this._model(), q = (M.parameters || [])[i]; return q && q.name ? q.name : 'parameter ' + (i + 1); }
// ------------------------------------------------------------------ parameters (GD4) and configuration (GD7)
_params() { var s = this._st(), out = {}, self = this; this._L().params.forEach(function (q) { out[q.id] = s.params && s.params[q.id] !== undefined ? (s.params[q.id] === null && self._hasNone(q) ? q.none_at : s.params[q.id]) : (q.kind === 'ids' ? (q.default || []).slice() : q.default); }); return out; }
_setParam(id, v) { var self = this, q = this._par(id), H = this._hs(), hv = {}; if (!q) return; v = this._clamp(q, v); if (H && H.setParam) { hv[id] = v; this._hostSet(hv, function () { return H.setParam(id, v); }); } this.setState(function (s) { var P = Object.assign({}, (s || {}).params || {}); P[id] = v; return Object.assign({ params: P }, self._rowsClean(s, [id])); }); }
// the typed texts and the refusals of the rows `ids` taken away: at any change of a row, and when its step is closed (README (28), 36)
_rowsClean(s, ids) { s = s || {}; var D = s.numDraft || {}, E = s.numErr || {}, o = {}; if (ids.some(function (id) { return D[id] !== undefined; })) { D = o.numDraft = Object.assign({}, D); ids.forEach(function (id) { delete D[id]; }); } if (ids.some(function (id) { return E[id] !== undefined; })) { E = o.numErr = Object.assign({}, E); ids.forEach(function (id) { delete E[id]; }); } return o; }
// a range's end (H4): null, or no range at all, is an open end: nothing is clamped to it or refused against it
_end(q, k) { var v = q.range ? q.range[k] : null; return v === null || v === undefined ? (k ? Infinity : -Infinity) : v; }
_open(q) { return (q.kind === 'int' || q.kind === 'float') && (this._end(q, 0) === -Infinity || this._end(q, 1) === Infinity); }
_openNote(q) { if (!this._open(q)) return ''; var H = this._hs(), t = H && H.openEnd ? this._cb(function (x) { return H.openEnd(x); }, [q], '', 'KIT_HOST.openEnd') : ''; if (t) return String(t);
  return this._end(q, 1) < Infinity ? 'no lower limit' : this._end(q, 0) > -Infinity ? 'no upper limit' : 'no limit'; }
// a row with `none_at`: that value means "none" in the file, whether or not it lies in the range, and null reads as it; a row
// whose default is null (the end of the data) also takes null
// the word for a row's `none_at` value, one wherever a value is printed: its option's label, else 'none' (README (21))
_noneWord(q) { var o = this._hasNone(q) ? (q.options || []).filter(function (x) { return x.v === q.none_at; })[0] : null; return o && o.label !== String(o.v) ? o.label : 'none'; }
_hasNone(q) { return q.none_at !== undefined && q.none_at !== null; }
_isNone(q, v) { return this._hasNone(q) ? v === null || (v !== '' && typeof v !== 'boolean' && Number(v) === q.none_at) : v === null && q.default === null; }
_clamp(q, v) { if ((q.kind === 'int' || q.kind === 'float') && q.list) { var self = this, q1 = Object.assign({}, q, { list: false }); return [].concat(v || []).map(function (x) { return self._clamp(q1, x); }); }
  if (q.kind === 'int' || q.kind === 'float') { if (this._isNone(q, v)) return this._hasNone(q) ? q.none_at : null; var lo = this._end(q, 0), hi = this._end(q, 1), g0 = lo === -Infinity ? 0 : lo;
    v = Number(v); if (!isFinite(v)) v = q.default; if (v === null) return v; v = Math.max(lo, Math.min(hi, v)); if (q.kind === 'int') v = Math.round(v); else if (q.step && q.stepOnly) v = g0 + Math.round((v - g0) / q.step) * q.step; return +(+v).toPrecision(10); }
  if (q.kind === 'ids') { var seen = {}; return [].concat(v || []).filter(function (x) { var k = typeof x + ':' + x; if (seen[k]) return false; seen[k] = true; return true; }); }
  if (q.kind === 'bool') return !!v; if (q.kind === 'choice') return q.options.some(function (o) { return o.v === v; }) ? v : q.default; return v; }
_fmtVal(q, v) { if ((q.kind === 'int' || q.kind === 'float') && !q.list && this._isNone(q, v)) return v === null && !this._hasNone(q) ? this._openNote(q) || 'none' : this._noneWord(q); if (q.kind === 'ids') { var n = (v || []).length; if (!n && q.empty) return q.empty; return n + ' ' + (n === 1 ? (q.noun1 || (q.noun || 'items').replace(/s$/, '')) : (q.noun || 'items')); } if (q.kind === 'bool') return v ? 'On' : 'Off'; if (q.kind === 'choice') { var o = q.options.filter(function (x) { return x.v === v; })[0]; return o ? o.label : String(v); }
  var self = this, U = this._dsp(q).unit; if (q.list) return (v || []).map(function (x) { return self._toD(q, x); }).join(', ') + (U ? ' ' + U : ''); var x = this._toD(q, Number(v)), st = this._toD(q, q.step || (q.kind === 'int' ? 1 : 0.01)), d = Math.max(this._lib().D.decimals(st), this._lib().D.decimals(x)); return x.toFixed(Math.min(6, d)) + (U ? ' ' + U : ''); }
_cfgValue(q, v) { return q.list || q.kind === 'ids' ? JSON.stringify(v || []) : q.kind === 'choice' || q.kind === 'text' ? JSON.stringify(v) : q.kind === 'bool' ? (v ? 'true' : 'false') : String(v); }
// the configuration section as it stands: the keys of every parameter, in the order of the table
_config() { var L = this._L(), P = this._params(), self = this;
  return L.params.map(function (q) { return { id: q.id, key: q.key, value: P[q.id], text: self._cfgValue(q, P[q.id]), differs: !self._eq(P[q.id], q.default) }; }); }
// a key may lie under another key that holds a value (`a.b` and `a.b.c`): the rest of its path is then one dotted key beside the value, in whatever order the two come (README (28), 31).
// A parameter kept per recording (`per: 'subject'`) is a mapping from the recording to its list, as the project's file holds it
_configText() { var L = this._L(), self = this, rows = this._config(), o = {}, made = [o], x = {}, sub = this._skey(), by = this._st().parBy || {};
  function put(at, parts, v) { var cur = at, i, k; for (i = 0; i < parts.length - 1; i++) { k = parts[i]; if (cur[k] === undefined) { cur[k] = {}; made.push(cur[k]); } else if (made.indexOf(cur[k]) < 0) { cur[parts.slice(i).join('.')] = v; return; } cur = cur[k]; }
    k = parts[i]; var old = cur[k]; cur[k] = v; if (old !== undefined && made.indexOf(old) >= 0) (function flat(p, q) { Object.keys(q).forEach(function (n) { if (made.indexOf(q[n]) >= 0) flat(p + '.' + n, q[n]); else cur[p + '.' + n] = q[n]; }); })(k, old); }
  rows.forEach(function (r) { var q = self._par(r.id), v = r.value, m; if (q.per === 'subject') { m = {}; Object.keys(by).concat([sub]).forEach(function (n) { var w = n === sub ? r.value : by[n][r.id]; if (w && w.length) m[n] = w; }); v = m; } put(o, r.key.split('.'), v); });
  if (o[L.section] !== undefined) { x[L.section] = o[L.section]; o = x; } return JSON.stringify(o, null, 2); }
// ------------------------------------------------------------------ steps, runs, staleness (GD4, GD6)
_steps() { return this._L().steps || []; }
_stepParams(sid) { var st = this._step(sid), ids = {}; (st.params || []).forEach(function (p) { ids[p] = true; });
  this._L().panels.forEach(function (p) { if (p.step === sid || (p.feeds || []).indexOf(sid) >= 0) (p.params || []).forEach(function (x) { ids[x] = true; }); }); return Object.keys(ids); }
// the latest results: the runtime may batch setState, so a step that follows another in one run reads them here
// results and their parameters are kept per subject (added 2026-12-02 (2)); '_' when the layout has no subject chooser
_subj() { var L = this._L(), sb = L.topbar && L.topbar.subject; if (!sb) return null; var v = this._st().subj || this.props.subject || sb.default; return sb.options.some(function (o) { return o.id === v; }) ? v : sb.default; }
_skey() { return this._subj() || '_'; }
// another recording: the parameters kept per recording (`params[].per: 'subject'`, README (28)) go with it. With a host the host keeps them and puts them in
_subjSet(to) { var from = this._skey(), own = this._hs() ? [] : this._L().params.filter(function (q) { return q.per === 'subject'; }), P0 = this._params(); this.setState(function (s) { var u = { subj: to, tipP: null, pop: null, refused: null }, B, P; s = s || {}; if (own.length && to !== from) { B = Object.assign({}, s.parBy || {}); P = Object.assign({}, s.params || {}); B[from] = {};
    own.forEach(function (q) { B[from][q.id] = P0[q.id]; var v = (B[to] || {})[q.id]; if (v === undefined) delete P[q.id]; else P[q.id] = v; }); u.params = P; u.parBy = B; } return u; }); }
_results() { return ((this._resLatest || this._st().results || {})[this._skey()]) || {}; }
_ranWith() { return ((this._ranLatest || this._st().ranWith || {})[this._skey()]) || {}; }
// with a host the project's files say whether a step has a result and whether it is stale (H3): {state: 'done' | 'stale' |
// 'not_run', reasons: [text]}, or null when the host does not know (then the kit's own rule holds)
_answer(sid) { var H = this._hs(); if (!H || !H.state) return null; var a = this._cb(function (x, y) { return H.state(x, y); }, [sid, this._subj()], null, 'KIT_HOST.state'); return a && a.state ? { state: a.state === 'not_run' ? 'notrun' : a.state, reasons: [].concat(a.reasons || []) } : null; }
_has(sid) { var a = this._answer(sid); return a ? a.state !== 'notrun' : sid in this._results(); }
// the files hold a result that is not in the page yet: its panels wait for it
_reading(sid) { return !!this._hs() && !(sid in this._results()) && !(this._st().runFail || {})[sid] && this._has(sid); }
// a parameter that differs from the value the step ran with; a record need not hold every parameter of the page
_differs(w, P, p) { return (!this._hs() || p in w) && !this._eq(w[p], P[p]); }
_stale(sid, seen) { var W = this._ranWith(), P = this._params(), self = this, A; if (!this._has(sid)) return false; seen = seen || {}; if (seen[sid]) return false; seen[sid] = true;
  var w = W[sid] || {}; if (this._stepParams(sid).some(function (p) { return !self._fixed(self._par(p)) && w.params && self._differs(w.params, P, p); })) return true;
  if (w.shown && this._shownOff(sid).length) return true;
  if (w.ex !== undefined && w.ex !== this._ex()) return true;
  A = this._answer(sid); if (A) return A.state === 'stale';
  return (this._step(sid).needs || []).some(function (n) { return self._stale(n, seen) || (W[n] && W[n].at > w.at); }); }
_done(sid) { return this._has(sid) && !this._stale(sid); }
// a step that shows a card's rows and still runs by Run (`step.shows`, README (21)): what is chosen there is a setting of the step. Its values are kept with the result, as the
// parameters are, and one that differs puts the result out of date. A record without them (a host's file) is left to the host. {key: {name, v, t, set}}
_shownVals(sid) { var self = this, id = this._step(sid).shows, c = id ? (this._L().cards || []).filter(function (x) { return x.id === id; })[0] : null, out = {}; if (!c || !c.rows) return out;
  this._cb(c.rows, [this._S()], [], 'card ' + id + '.rows').forEach(function (r) { if (!r || r.more || !r.set || !r.options) return; var o = self._optsOf(r).filter(function (x) { return self._eq(x.v, r.value); })[0]; out[r.id || r.name] = r.many ? { name: r.name, many: true, n: self._optsOf(r).length, v: self._manyOf(r, r.value), t: self._manyText(r, r.value), words: function (v) { return self._manyText(r, v); }, set: function (v) { r.set(self._manyOf(r, v)); } } : { name: r.name, v: r.value, t: o ? o.label : String(r.value), set: r.set }; }); return out; }
_shownOff(sid) { var w = this._ranWith()[sid], self = this, now; if (!w || !w.shown || !this._step(sid).shows) return []; now = this._shownVals(sid); return Object.keys(now).filter(function (k) { return k in w.shown && !self._eq(w.shown[k].v, now[k].v); }).map(function (k) { return Object.assign({ key: k, name: now[k].name, was: w.shown[k].v, t: w.shown[k].t, now: now[k].t }, now[k].many ? self._manyDiff(w.shown[k], now[k]) : {}); }); }
// a card's row in which several options are chosen (`many`, README (29)): the chosen list in the options' order; its words, up to four labels, else 'k of n'; a change in words, or in counts when one of the two is long
_manyOf(r, v) { v = [].concat(v === undefined || v === null ? [] : v); return this._optsOf(r).map(function (o) { return o.v; }).filter(function (x) { return v.indexOf(x) >= 0; }); }
_manyText(r, v) { v = this._manyOf(r, v); var O = this._optsOf(r); return !v.length ? 'none' : v.length > 4 ? v.length + ' of ' + O.length : O.filter(function (o) { return v.indexOf(o.v) >= 0; }).map(function (o) { return o.label; }).join(', '); }
_manyDiff(w, now) { var a = [].concat(w.v || []), b = now.v, na = w.n || now.n, more; if (a.length <= 4 && b.length <= 4) return { t: w.t !== undefined ? w.t : now.words(a), now: now.t }; more = b.filter(function (x) { return a.indexOf(x) < 0; }).length;
  return { t: a.length + ' of ' + na, now: b.length + ' of ' + now.n + (a.length === b.length && na === now.n ? ' (' + more + ' replaced)' : '') }; }
_shownSnap(sid) { var V = this._shownVals(sid), out = {}; Object.keys(V).forEach(function (k) { out[k] = { v: V[k].v, t: V[k].t }; if (V[k].many) out[k].n = V[k].n; }); return Object.keys(out).length ? out : undefined; }
_staleNames(sid) { var self = this; return this._staleParams(sid).map(function (p) { return self._par(p).name; }).concat(this._shownOff(sid).map(function (x) { return x.name; })); }
_staleParams(sid) { var W = this._ranWith()[sid], P = this._params(), self = this; if (!W) return []; return this._stepParams(sid).filter(function (p) { return self._differs(W.params, P, p); }); }
_needsAll(sid, acc) { var self = this; acc = acc || []; (this._step(sid).needs || []).forEach(function (n) { if (acc.indexOf(n) < 0) { acc.push(n); self._needsAll(n, acc); } }); return acc; }
// the checklist: the user's choices, with dependencies forced
_runSel() { var s = this._st(), route = this._route(), self = this, chosen = {}, forced = {};
  this._steps().forEach(function (st) { var c = s.runSel && s.runSel[st.id] !== undefined ? s.runSel[st.id] : !self._done(st.id); if ((st.route === 'hpc' && route === 'local') || self._unav(st.id)) c = false; chosen[st.id] = c; });
  this._steps().forEach(function (st) { if (!chosen[st.id]) return; self._needsAll(st.id).forEach(function (n) { if (!self._done(n) && !chosen[n]) { chosen[n] = true; forced[n] = st.id; } }); });
  return { chosen: chosen, forced: forced }; }
_running() { return this._st().running || null; }
// what Run runs (D-245.7): the chosen steps that are not done or are stale
_runList() { var R = this._runSel(), self = this; return this._steps().filter(function (st) { return R.chosen[st.id] && !self._done(st.id); }).map(function (st) { return st.id; }); }
// a Problem that names its step (`step`, README (28), 35): the id, where the layout has that step
_probStep(q) { return q.step && this._step(q.step) ? q.step : ''; }
// the refusals that stop a run of the steps `list`: one that names its step, only while that step is in it
_refusals(probs, list) { var self = this; return probs.filter(function (q) { return q.severity === 'refuse' && (!self._probStep(q) || list.indexOf(q.step) >= 0); }); }
_problems() { var L = this._L(); if (!L.problems) return []; try { return L.problems(this._S()) || []; } catch (e) { return [{ id: 'error', severity: 'refuse', name: 'The check failed', line: String(e.message || e), what: String(e), why: '', fixes: [] }]; } }
_runGo() {
  if (this._running()) return; var list = this._runList(), probs = this._problems();
  if (!list.length || this._refusals(probs, list).length) return;
  if (this._route() === 'hpc') { if (this._hs() && this._hs().writeJob) this._hostRun('write', list); else this.setState({ rp: true, pop: null }); return; }
  var self = this, steps = list.map(function (id) { var st = self._step(id); return { id: id, ms: st.ms || 1400 }; });
  this._runSubj = this._skey(); this.setState({ running: { steps: list, i: 0, frac: 0 }, pop: null, runFail: this._failKeep(list) }, function () { self._tick(steps, 0, 0); }); this._scrollRunCard();
}
_tick(steps, i, frac) { var self = this, H = this._host(), dt = 80;
  if (i >= steps.length) { this.setState({ running: null, runEnded: (this._st().runEnded || 0) + 1, lastRun: steps.map(function (q) { return q.id; }), lastTotal: this._runTotal(steps) }); return; }
  if (frac === 0 && this._step(steps[i].id).run) { this._runAsync(steps, i); return; }   /* an asynchronous step (2026-12-13, risk test A) */
  frac += dt / steps[i].ms;
  if (frac >= 1) { this._compute(steps[i].id, 'local', this._runSubj); var du = Object.assign({}, this._st().stepDur || {}); du[steps[i].id] = steps[i].ms / 1000; this.setState({ stepDur: du }); i++; frac = 0; }
  var patch = { running: i < steps.length ? { steps: steps.map(function (q) { return q.id; }), i: i, frac: frac } : null };
  if (i >= steps.length) { patch.runEnded = (this._st().runEnded || 0) + 1; patch.lastRun = steps.map(function (q) { return q.id; }); patch.lastTotal = this._runTotal(steps); }
  this.setState(patch);
  if (i < steps.length) this._tm = H.timer.set(function () { self._tick(steps, i, frac); }, dt); }
// ------------------------------------------------------------------ an asynchronous step (2026-12-13, risk test A for block 96)
// A step may declare run(ctx) returning a promise (or a value). ctx = {step, params (a copy, as at the step's start), data,
// results (this subject's results so far), subject, example, progress(frac, note), onCancel(fn)}. Resolve with the step's
// result (stored as compute's would be); reject with an Error or {name, line, what}: the step is Failed with that problem and
// the run stops (later steps do not start). The parameters are recorded as they were at the START, so a change during the run
// leaves the step out of date after it. While such a step runs the Run card shows Cancel; a second Run is refused until the run ends.
// Steps without run are simulated exactly as before.
_runTotal(steps) { var self = this, du = this._st().stepDur || {}; return steps.reduce(function (a, q) { return a + (self._step(q.id).run ? du[q.id] || 0 : q.ms / 1000); }, 0); }   // a step that ran asynchronously counts its measured time
_failKeep(list) { var F = Object.assign({}, this._st().runFail || {}); list.forEach(function (id) { delete F[id]; }); return F; }
_runAsync(steps, i) { var self = this, H = this._host(), id = steps[i].id, st = this._step(id), ids = steps.map(function (q) { return q.id; }), subj = this._runSubj;
  var tok = this._runTok = (this._runTok || 0) + 1, t0 = H.now(), P = Object.assign({}, this._params()), snap = {}, shown = this._shownSnap(id), cancels = this._runCancels = [];
  this._stepParams(id).forEach(function (p) { snap[p] = P[p]; });
  this._asyncOn = true;   // also kept outside the state: a runtime that batches setState may apply the run's first patch after this one
  this.setState({ running: { steps: ids, i: i, frac: 0, async: true, elapsed: 0, note: '' } });
  var allR = this._resLatest || this._st().results || {}, ctx = { step: id, params: P, data: KIT_DATA, results: Object.assign({}, allR[subj] || {}), subject: subj === '_' ? null : subj, example: this._ex(),
    progress: function (f, note) { if (tok !== self._runTok) return; var r = self._running(); if (r) self.setState({ running: Object.assign({}, r, { async: true, frac: Math.max(0, Math.min(1, +f || 0)), note: note || '', elapsed: (H.now() - t0) / 1000 }) }); },
    onCancel: function (fn) { cancels.push(fn); } }, pr;
  try { pr = Promise.resolve(st.run(ctx)); } catch (e) { pr = Promise.reject(e); }
  pr.then(function (v) { if (tok !== self._runTok) return; self._asyncOn = false; self._compute(id, 'local', subj, { value: v, snap: snap, shown: shown }); var du = Object.assign({}, self._st().stepDur || {}); du[id] = (H.now() - t0) / 1000; self.setState({ stepDur: du }); self._tick(steps, i + 1, 0); },
    function (e) { if (tok !== self._runTok) return; self._asyncOn = false; var F = Object.assign({}, self._st().runFail || {}); F[id] = self._failOf(e); self.setState({ running: null, runFail: F, runEnded: (self._st().runEnded || 0) + 1, lastRun: ids.slice(), lastTotal: null }); }); }
_failOf(e) { var o = e && typeof e === 'object' ? e : { message: String(e) }; return { name: o.name && o.name !== 'Error' ? o.name : 'The step failed', line: o.line || o.message || '', what: o.what || o.message || '' }; }
// Cancel: the running asynchronous step is abandoned (its host is told through onCancel), nothing of it is recorded; the steps
// finished before it stay done; the run ends
_runCancel() { var r = this._running(), A = this._adopt; if (r && r.adopted) { if (!A || !r.canCancel) return; this._adopt = null; this._adoptOff = A; this.setState({ running: null, runEnded: (this._st().runEnded || 0) + 1, lastRun: r.steps.slice(), lastTotal: null, runCancelled: A.step }); this._cb(function () { A.cancel(); }, [], null, 'the adopted run\u2019s cancel'); return; }
  if (r && !r.host && !r.async && !this._asyncOn && this._vw()) { if (this._tm) this._host().timer.clear(this._tm); this.setState({ running: null, runEnded: (this._st().runEnded || 0) + 1, lastRun: r.steps.slice(), lastTotal: null }); return; }   /* (16) Settings offers Cancel for every run of its own */
  if (!r || r.host || !(r.async || this._asyncOn)) return; this._asyncOn = false; this._runTok = (this._runTok || 0) + 1; (this._runCancels || []).forEach(function (f) { try { f(); } catch (e) {} });
  this.setState({ running: null, runEnded: (this._st().runEnded || 0) + 1, lastRun: r.steps.slice(), lastTotal: null, runCancelled: r.steps[r.i] }); }
_compute(sid, route, subj, given) { var k = subj || this._skey(), allR = Object.assign({}, this._resLatest || this._st().results || {}), allW = Object.assign({}, this._ranLatest || this._st().ranWith || {});
  var st = this._step(sid), P = this._params(), res = Object.assign({}, allR[k] || {}), W = Object.assign({}, allW[k] || {}), snap = {};
  if (given) snap = given.snap; else this._stepParams(sid).forEach(function (p) { snap[p] = P[p]; });
  res[sid] = given ? given.value : st.compute ? st.compute(P, KIT_DATA, res, this._ex(), k === '_' ? null : k) : true; W[sid] = { params: snap, at: (this._clock = (this._clock || 0) + 1), route: route, ex: this._ex() }; if (st.shows) { var shw = given ? given.shown : this._shownSnap(sid); if (shw) W[sid].shown = shw; } if (this._vw()) { W[sid].when = this._host().now(); if (this._notes) Object.keys(snap).forEach(function (p) { delete this._notes[p]; }, this); }
  allR[k] = res; allW[k] = W; this._resLatest = allR; this._ranLatest = allW;
  this.setState({ results: allR, ranWith: allW }); if (this._vw()) { var g = this._stageOf(sid), ok = g ? k + '|' + g.id : ''; if (ok && (this._st().opened || {})[ok]) this.setState(function (z) { var o = Object.assign({}, (z || {}).opened || {}); delete o[ok]; return { opened: o }; }); } }
_loadResults(given) { var self = this, list = given || this._runList(); if (this._hs() && this._hs().loadResults) { this._hostRun('load', list); return; } if (list.some(function (id) { return self._step(id).run; })) { this._loadRun(list); return; } list.forEach(function (id) { self._compute(id, 'hpc'); }); this.setState({ lastRun: list.slice(), lastTotal: null }); this.setState({ rp: false }); }
// without a host, a job whose steps declare `run` (15): each ends as its run ends, with its result or its failure; the steps after
// a failed one have no result, as in a job
_loadRun(list) { var self = this, subj = this._skey(), tok; if (this._running()) return; tok = this._runTok = (this._runTok || 0) + 1;
  this.setState({ running: { steps: list.slice(), i: 0, frac: 0, async: true, host: 'load', elapsed: 0, note: '' }, runFail: this._failKeep(list), pop: null });
  function end(F) { var u = { running: null, runEnded: (self._st().runEnded || 0) + 1, lastRun: list.slice(), lastTotal: null, rp: !!F }; if (F) u.runFail = F; self.setState(u); }
  function go(i) { if (i >= list.length) { end(null); return; } var id = list[i], st = self._step(id), P = Object.assign({}, self._params()), snap = {}, shown = self._shownSnap(id), pr; self._stepParams(id).forEach(function (p) { snap[p] = P[p]; });
    if (!st.run) { self._compute(id, 'hpc', subj); go(i + 1); return; }
    try { pr = Promise.resolve(st.run({ step: id, params: P, data: KIT_DATA, results: Object.assign({}, (self._resLatest || self._st().results || {})[subj] || {}), subject: subj === '_' ? null : subj, example: self._ex(), progress: function () {}, onCancel: function () {} })); } catch (e) { pr = Promise.reject(e); }
    pr.then(function (v) { if (tok !== self._runTok) return; self._compute(id, 'hpc', subj, { value: v, snap: snap, shown: shown }); go(i + 1); },
      function (e) { if (tok !== self._runTok) return; var F = Object.assign({}, self._st().runFail || {}); F[id] = self._failOf(e); end(F); }); }
  go(0); }
_jobText(given) { var L = this._L(), list = given || this._runList(), cfg = this._configText(), self = this;
  if (this._hs() && this._hs().writeJob) { var hj = this._st().hostJob; return { text: hj ? String(hj.text || '') : '', file: hj ? String(hj.folder || hj.file || '') : '', id: hj && hj.id, host: true, old: !!hj && hj.sig !== this._jobSig(list) }; }
  var j = L.job ? L.job(list, this._S()) : null; if (j) return j;
  return { file: 'jobs/' + L.id + '_run.pbs', text: ['#!/bin/bash', '#PBS -N ' + L.id, '#PBS -l select=1:ncpus=8:mem=16gb', '#PBS -l walltime=02:00:00', 'cd "$PBS_O_WORKDIR"',
    'python3 -m sbitool ' + L.id + ' --config ' + L.configPath + ' --steps ' + list.join(','), '', '# ' + L.configPath + ', section [' + L.section + ']:'].concat(cfg.split('\n').map(function (l) { return '# ' + l; })).join('\n') }; }
// ------------------------------------------------------------------ the state a panel's drawing sees
_S(id) { return this._fig ? Object.assign(this._S0(id), { sel: {}, hov: null, play: null, playing: false, scrubbed: false }) : this._S0(id); }   // an exported picture (H6) has no selection, no hover, no playback
_S0(id) { var self = this, s = this._st(), L = this._L(), P = this._params(), sel = {}; (s.sel || []).forEach(function (q) { sel[q] = true; });
  var more = {}; if (id) { var pp = this._P(id); (pp.more || []).forEach(function (m) { more[m.id] = s.more && s.more[id] && s.more[id][m.id] !== undefined ? s.more[id][m.id] : m.default; }); }
  var vst = null; if (id && this._P(id).view) { var dm = this._dim(id); vst = { dim: dm, axes: this._axes(id).slice(0, dm), view: more }; }
  return { speed: this._speed(), playing: !!this._st().playing, scrubbed: typeof this._st().play === 'number', viewState: vst, dim: vst ? vst.dim : null, axes: vst ? vst.axes : null, params: P, results: this._results(), ran: this._ranWith(), data: KIT_DATA, view: more, C: this._C(), font: this._font(), layer: this._li(), example: this._ex(),
    sel: sel, hov: s.hov, views: this._views(), subject: this._subj(), time: this._time(), play: this._playT(), model: this._model(), pname: function (i) { return self._pname(i); }, dpr: this._dpr(), motion: this._motion(), route: this._route(), phase: this._phase() }; }
_dpr() { if (this._fig) return this._fig.scale; return typeof devicePixelRatio === 'number' && devicePixelRatio > 0 ? devicePixelRatio : 1; }
// ------------------------------------------------------------------ selection, hover, time (the API between the navigator and the view)
kitSelect(ids, how) { var cur = (this._st().sel || []).slice(); ids = [].concat(ids || []);
  if (how === 'add') ids.forEach(function (q) { if (cur.indexOf(q) < 0) cur.push(q); });
  else if (how === 'remove') cur = cur.filter(function (q) { return ids.indexOf(q) < 0; });
  else if (how === 'toggle') ids.forEach(function (q) { var k = cur.indexOf(q); if (k >= 0) cur.splice(k, 1); else cur.push(q); });
  else cur = ids.slice();
  this.setState({ sel: cur }); }
kitHover(id) { if (this._st().hov !== id) this.setState({ hov: id === undefined ? null : id }); }
// time.T and time.def may be functions of the state (added 2026-12-02 (2)); the window is clamped to the current T
_tS() { return { params: this._params(), results: this._results(), data: KIT_DATA, example: this._ex(), subject: this._subj() }; }
_tv(v) { return typeof v === 'function' ? v(this._tS()) : v; }
_time() { var T = this._L().time; if (!T) return null; var TT = this._tv(T.T), d = this._tv(T.def) || [0, TT], w = (this._st().winBy || {})[this._skey()] || d;
  var a = Math.max(0, Math.min(w[0], TT)), b = Math.max(a, Math.min(w[1], TT)); if (b - a <= 0) { a = d[0]; b = Math.min(d[1], TT); } return { a: a, b: b, T: TT }; }
kitSetTime(a, b, why) { var T0 = this._L().time; if (!T0) return; var T = { T: this._time().T, unit: T0.unit, minLen: T0.minLen }, mn = T.minLen || T.T / 1000, msg = null;
  if (b - a < mn) { msg = 'The shortest is ' + this._fmtT(mn) + '.'; if (why === 'a') a = b - mn; else b = a + mn; }
  if (a < 0) { if (why !== 'move') msg = msg || 'The recording starts at 0 ' + (T.unit || 's') + '.'; b -= a; a = 0; }
  if (b > T.T) { if (why !== 'move') msg = msg || 'The recording ends at ' + this._fmtT(T.T) + '.'; a -= b - T.T; b = T.T; }
  a = Math.max(0, a); b = Math.min(T.T, b); var pt = this._playT(), wb = Object.assign({}, this._st().winBy || {}); wb[this._skey()] = [a, b]; var patch = { winBy: wb, navMsg: msg, navDraft: null };
  if (typeof pt === 'number' && (pt < a || pt > b)) patch.play = a;
  this.setState(patch); if (msg) { var self = this, H = this._host(); if (this._msgT) H.timer.clear(this._msgT); this._msgT = H.timer.set(function () { self.setState({ navMsg: null }); }, 2400); } }
_fmtT(t) { var T = this._L().time; return (t < 0.1 ? (t * 1000).toFixed(0) + ' ms' : t.toFixed(t < 10 ? 2 : 1) + ' ' + ((T && T.unit) || 's')); }
_playT() { var T = this._L().time; if (!T || !T.play) return null; var p = this._st().play; var w = this._time(); return typeof p === 'number' ? p : w.a; }
// ------------------------------------------------------------------ arrangement (G6, GD8)
_ARR(id) { return KIT_ARRS.arrangements[id]; }
_presets() { var li = this._li(); return (this._L().presets || []).filter(function (p) { return (p.min || 0) <= li; }); }
_presetObj(id) { return (this._L().presets || []).filter(function (p) { return p.id === id; })[0]; }
_arrState() { var s = this._st(), pr = this._presetObj(this.props.preset) || this._presets()[0];
  var sizes = s.sizes !== undefined && s.sizes !== null ? s.sizes : pr.sizes ? JSON.parse(JSON.stringify(pr.sizes)) : {};
  if (s.arr) return { arr: s.arr, slots: s.slots || {}, sizes: sizes };
  return { arr: pr.arrangement, slots: Object.assign({}, pr.slots), sizes: sizes }; }
_curPreset() { var s = this._st(); return s.preset !== undefined ? s.preset : (this._presetObj(this.props.preset) || this._presets()[0]).id; }
_applyPreset(id) { var pr = this._presetObj(id); if (!pr) return; if (this._vw() && this._phase() === 'results') this._lookAt(id); this.setState({ arr: pr.arrangement, slots: Object.assign({}, pr.slots), sizes: pr.sizes ? JSON.parse(JSON.stringify(pr.sizes)) : {}, preset: id, zoom: null, ext: null, dims: pr.dims ? Object.assign({}, pr.dims) : {}, cams: {}, pickSlot: null }); }
_avail(pid) { var p = this._P(pid); return !!p && (p.min || 0) <= this._li(); }
// the arrangement's tree: groups along the primary direction, children across it; fractions from sizes or the arrangement
_tree(A, sizes) { var cols = !!A.columns, src = cols ? A.columns : A.bands, root = src.map(function (g) { return g[0]; }), n = 0, groups = [];
  src.forEach(function (g, gi) { var ch = g[1].map(function (f) { n++; return { slot: 's' + n, f: f }; }); groups.push(ch); });
  var r = sizes && sizes.root && sizes.root.length === root.length ? sizes.root : root;
  groups = groups.map(function (ch, gi) { var o = sizes && sizes['g' + gi]; return ch.map(function (c, k) { return { slot: c.slot, f: o && o.length === ch.length ? o[k] : c.f, f0: c.f }; }); });
  return { cols: cols, root: r, root0: root, groups: groups }; }
_zone() { var s = this._st(), G = this._G(), cw = s.cw || (typeof innerWidth === 'number' ? innerWidth : 1440) - G.rail - (this._rmOn() ? (s.rmW || G.rmW) + 1 : this._rmFolded() ? G.strip + 1 : 0) - (this._page() ? G.sheetW + 1 : 0);
  var ch = s.ch || (typeof innerHeight === 'number' ? innerHeight : 900) - this._top() - G.bar - 1, ext = s.ext || {}; var w = Math.max(200, cw - 2 * G.inset), h = Math.max(200, ch - 2 * G.inset);
  return { w: w + (ext.w || 0), h: h + (ext.h || 0), vw: w, vh: h }; }
// the panels that are shown: the expanded one, or those in the arrangement's places
_shown() { var s = this._st(), self = this; if (s.zoom && this._avail(s.zoom)) return [s.zoom]; var AS = this._arrState(), n = (this._ARR(AS.arr).columns || this._ARR(AS.arr).bands).reduce(function (a, g) { return a + g[1].length; }, 0), out = []; for (var i = 1; i <= n; i++) if (AS.slots['s' + i] && self._avail(AS.slots['s' + i])) out.push(AS.slots['s' + i]); return out; }
// has a panel its time navigator now? `nav: 'alone'`: only while no other shown panel has one; of several such panels the first (README (19))
_navOn(p) { if (!p || !p.nav) return false; if (p.nav !== 'alone') return true; var self = this, N = this._shown().map(function (id) { return self._P(id); }).filter(function (q) { return q.nav; }); return !N.some(function (q) { return q.nav !== 'alone'; }) && (!N.length || N[0].id === p.id); }
_minH(pid) { var G = this._G(), p = this._P(pid); if (!p) return 60; return G.head + G.minPic + 2 * G.pad + (this._navOn(p) ? G.navF : 0) + (p.legend ? G.legend : 0); }
_layout() { var s = this._st(), G = this._G(), Z = this._zone(), AS = this._arrState(), A = this._ARR(AS.arr), self = this, out = { panels: [], splits: [], zone: Z, companions: [] };
  if (s.zoom && this._avail(s.zoom)) { var comp = this._companions(s.zoom), cw = 0; out.companions = [];
    // companions stand beside the expanded picture, the first at the right, the next to its left (added 2026-12-02 (2))
    // the head must never clip (added 2026-12-02 (3)): side by side when the picture keeps its head's width; else one column
    // of companions, stacked, each scrolling in its share; else a row of companions under the picture
    var ws = comp.map(function (id) { var P2 = self._LP(id); return P2 ? P2.width || 280 : 0; }), minP = this._headMin(s.zoom);
    cw = ws.reduce(function (a, w) { return a + w + G.inset; }, 0);
    if (!comp.length || Z.vw - cw >= minP) { var acc = 0; comp.forEach(function (id, i) { acc += ws[i] + G.inset; out.companions.push({ id: id, x: Z.vw - acc + G.inset, y: 0, w: ws[i], h: Z.vh }); }); }
    else { var mw = Math.max.apply(null, ws); if (Z.vw - mw - G.inset >= minP) { cw = mw + G.inset; var hh = (Z.vh - G.inset * (comp.length - 1)) / comp.length; comp.forEach(function (id, i) { out.companions.push({ id: id, x: Z.vw - mw, y: i * (hh + G.inset), w: mw, h: hh }); }); }
      else { var bh = Math.round(Z.vh * 0.42), wsum = ws.reduce(function (a, w) { return a + w; }, 0) + G.inset * (comp.length - 1), f = Math.min(1, Z.vw / wsum), x = 0; cw = 0;
        comp.forEach(function (id, i) { var w = Math.floor(ws[i] * f); out.companions.push({ id: id, x: x, y: Z.vh - bh, w: w, h: bh }); x += w + G.inset; });
        out.panels.push({ id: s.zoom, l: 0, t: 0, w: Z.vw, h: Z.vh - bh - G.inset, slot: 'zoom' }); out.zone = { w: Z.vw, h: Z.vh, vw: Z.vw, vh: Z.vh }; return out; } }
    out.panels.push({ id: s.zoom, l: 0, t: 0, w: Math.max(G.minW, Z.vw - cw), h: Z.vh, slot: 'zoom' }); out.zone = { w: Z.vw, h: Z.vh, vw: Z.vw, vh: Z.vh }; return out; }
  var T = this._tree(A, AS.sizes), W = Z.w, H = Z.h, along = T.cols ? W : H, pos = 0;
  T.root.forEach(function (rf, gi) { var len = rf * along, ch = T.groups[gi], across = T.cols ? H : W, q = 0;
    ch.forEach(function (c, k) { var l2 = c.f * across, r = T.cols ? { l: pos, t: q, w: len, h: l2 } : { l: q, t: pos, w: l2, h: len }, pid = AS.slots[c.slot];
      if (pid && self._avail(pid)) out.panels.push({ id: pid, l: r.l, t: r.t, w: r.w, h: r.h, slot: c.slot });
      if (k < ch.length - 1) { var at = q + l2; out.splits.push(T.cols ? { kind: 'g' + gi, i: k, orient: 'horizontal', l: pos + 6, t: at - G.split / 2, w: len - 12, h: G.split }
        : { kind: 'g' + gi, i: k, orient: 'vertical', l: at - G.split / 2, t: pos + 6, w: G.split, h: len - 12 }); }
      q += l2; });
    if (gi < T.root.length - 1) { var at2 = pos + len; out.splits.push(T.cols ? { kind: 'root', i: gi, orient: 'vertical', l: at2 - G.split / 2, t: 6, w: G.split, h: H - 12 } : { kind: 'root', i: gi, orient: 'horizontal', l: 6, t: at2 - G.split / 2, w: W - 12, h: G.split }); }
    pos += len; });
  // the outer borders: bottom and right, where the centre then scrolls
  out.splits.push({ kind: 'outer-h', i: 0, orient: 'horizontal', l: 6, t: H - G.split + 2, w: W - 12, h: G.split - 2 });
  out.splits.push({ kind: 'outer-w', i: 0, orient: 'vertical', l: W - G.split + 2, t: 6, w: G.split - 2, h: H - 12 });
  out.tree = T; out.A = A; return out; }
// a splitter's move by d pixels along its axis: the two neighbours share the change, each kept above its minimum
_moveSplit(kind, i, d, base) { var s = this._st(), G = this._G(), AS = this._arrState(), A = this._ARR(AS.arr), T = this._tree(A, AS.sizes), Z = this._zone(), self = this, sizes = JSON.parse(JSON.stringify(AS.sizes || {}));
  if (kind === 'outer-h' || kind === 'outer-w') { var e = Object.assign({}, s.ext || {}), k = kind === 'outer-h' ? 'h' : 'w', b0 = base ? base.ext : (e[k] || 0); e[k] = Math.max(0, Math.min((k === 'h' ? Z.vh : Z.vw) * 1.5, b0 + d)); this.setState({ ext: e }); return; }
  var fr = base ? base.fr.slice() : (kind === 'root' ? T.root.slice() : T.groups[+kind.slice(1)].map(function (c) { return c.f; }));
  var len = kind === 'root' ? (T.cols ? Z.w : Z.h) : (T.cols ? Z.h : Z.w), minOf = function (j) {
    if (kind === 'root') { if (T.cols) return G.minW; return Math.max.apply(null, T.groups[j].map(function (c) { return self._minH(AS.slots[c.slot]); })); }
    var gi = +kind.slice(1), c = T.groups[gi][j]; return T.cols ? self._minH(AS.slots[c.slot]) : G.minW; };
  var a = fr[i] * len, b = fr[i + 1] * len, tot = a + b, na = Math.max(Math.min(minOf(i), tot / 2), Math.min(tot - Math.min(minOf(i + 1), tot / 2), a + d));
  fr[i] = na / len; fr[i + 1] = (tot - na) / len;
  sizes[kind === 'root' ? 'root' : kind] = fr; this.setState({ sizes: sizes, preset: null }); }
_resetSplit(kind, i) { var s = this._st(), AS = this._arrState(), A = this._ARR(AS.arr), T = this._tree(A, AS.sizes), sizes = JSON.parse(JSON.stringify(AS.sizes || {}));
  if (kind === 'outer-h' || kind === 'outer-w') { var e = Object.assign({}, s.ext || {}); e[kind === 'outer-h' ? 'h' : 'w'] = 0; this.setState({ ext: e }); return; }
  var pr = this._presetObj(this._curPreset()) || {}, pres = pr.arrangement === AS.arr && pr.sizes ? pr.sizes : {};
  var cur = kind === 'root' ? T.root.slice() : T.groups[+kind.slice(1)].map(function (c) { return c.f; }), ref = kind === 'root' ? (pres.root || T.root0) : (pres[kind] || T.groups[+kind.slice(1)].map(function (c) { return c.f0; }));
  var tot = cur[i] + cur[i + 1], rt = ref[i] + ref[i + 1]; cur[i] = tot * ref[i] / rt; cur[i + 1] = tot * ref[i + 1] / rt; sizes[kind === 'root' ? 'root' : kind] = cur; this.setState({ sizes: sizes }); }
_splitHandlers(sp) { var self = this, key = sp.kind + ':' + sp.i, vert = sp.orient === 'vertical';
  return { down: function (e) { if (e.button !== undefined && e.button !== 0) return; var AS = self._arrState(), T = self._tree(self._ARR(AS.arr), AS.sizes);
      self._drag = { key: key, x: e.clientX, y: e.clientY, base: { fr: sp.kind === 'root' ? T.root.slice() : sp.kind[0] === 'g' ? T.groups[+sp.kind.slice(1)].map(function (c) { return c.f; }) : [], ext: ((self._st().ext || {})[sp.kind === 'outer-h' ? 'h' : 'w']) || 0 } };
      if (e.target && e.target.setPointerCapture && e.pointerId !== undefined) { try { e.target.setPointerCapture(e.pointerId); } catch (x) {} } self.setState({ dragKey: key }); if (e.preventDefault) e.preventDefault(); },
    move: function (e) { var g = self._drag; if (!g || g.key !== key) return; var d = vert ? e.clientX - g.x : e.clientY - g.y; self._moveSplit(sp.kind, sp.i, d, g.base); },
    up: function () { if (self._drag && self._drag.key === key) { self._drag = null; self.setState({ dragKey: null }); } },
    dbl: function () { self._resetSplit(sp.kind, sp.i); },
    key: function (e) { var k = e.key, st = e.shiftKey ? 48 : 16, d = 0; if (vert && (k === 'ArrowLeft' || k === 'ArrowRight')) d = k === 'ArrowLeft' ? -st : st; if (!vert && (k === 'ArrowUp' || k === 'ArrowDown')) d = k === 'ArrowUp' ? -st : st;
      if (k === 'Enter' || k === 'Home') { self._resetSplit(sp.kind, sp.i); if (e.preventDefault) e.preventDefault(); return; }
      if (d) { self._moveSplit(sp.kind, sp.i, d); if (e.preventDefault) e.preventDefault(); } } }; }
// "My arrangement": the arrangement, the sizes, the menu, the views (GD7: view choices are the arrangement, not configuration)
_arrSaved() { var s = this._st(), AS = this._arrState(); return { layout: this._L().id, arrangement: AS.arr, slots: AS.slots, sizes: AS.sizes, ext: s.ext || {}, menu: { width: s.rmW || this._G().rmW, cards: s.cardH || {} }, dims: s.dims || {}, cams: s.cams || {}, speed: s.speed, phase: this._phase() || undefined, opened: this._vw() ? s.opened || {} : undefined }; }
_saveMine() { var m = this._arrSaved(); try { if (typeof localStorage !== 'undefined') localStorage.setItem('kit-arr-' + this._L().id, JSON.stringify(m)); } catch (e) {} this.setState({ mine: m, savedFlash: true }); }
_useMine() { var m = this._st().mine; if (!m) return; this.setState({ arr: m.arrangement, slots: Object.assign({}, m.slots), sizes: JSON.parse(JSON.stringify(m.sizes || {})), ext: m.ext, rmW: m.menu.width, cardH: m.menu.cards, dims: m.dims, cams: m.cams, preset: null, zoom: null }); if (m.opened) this.setState({ opened: Object.assign({}, m.opened, this._st().opened || {}) }); if (m.phase) this.kitSetPhase(m.phase); }
_resetArr() { var pr = this._presets()[0]; this._applyPreset(pr.id); this.setState({ rmW: null, cardH: {} }); }
// picking another arrangement keeps the placed panels: wide panels to wide slots first, in slot order
_pickArr(id) { var AS = this._arrState(), A = this._ARR(id), placed = [], self = this; Object.keys(AS.slots).sort(function (a, b) { return +a.slice(1) - +b.slice(1); }).forEach(function (k) { if (AS.slots[k]) placed.push(AS.slots[k]); });
  var slots = {}, free = []; for (var i = 1; i <= A.n_slots; i++) free.push('s' + i); var wide = A.wide_slots || [];
  placed.filter(function (p) { return (self._P(p) || {}).shape === 'wide'; }).forEach(function (p) { var k = free.filter(function (q) { return wide.indexOf(q) >= 0; })[0]; if (k) { slots[k] = p; free.splice(free.indexOf(k), 1); } });
  placed.filter(function (p) { return (self._P(p) || {}).shape !== 'wide'; }).forEach(function (p) { var k = free[0]; if (k) { slots[k] = p; free.shift(); } });
  this.setState({ arr: id, slots: slots, sizes: {}, preset: null, zoom: null, pickSlot: null }); }
_placePanel(pid) { var AS = this._arrState(), A = this._ARR(AS.arr), slots = Object.assign({}, AS.slots), ps = this._st().pickSlot, self = this, wide = A.wide_slots || [];
  var where = Object.keys(slots).filter(function (k) { return slots[k] === pid; })[0];
  if (ps) { if ((this._P(pid) || {}).shape === 'wide' && wide.indexOf(ps) < 0) return; if (where) delete slots[where]; slots[ps] = pid; this.setState({ slots: slots, preset: null, pickSlot: null }); return; }
  if (where) { delete slots[where]; this.setState({ slots: slots, preset: null }); return; }
  for (var i = 1; i <= A.n_slots; i++) { var k = 's' + i; if (!slots[k] || !self._avail(slots[k])) { if ((this._P(pid) || {}).shape === 'wide' && wide.indexOf(k) < 0) continue; slots[k] = pid; this.setState({ slots: slots, preset: null }); return; } }
  this.setState({ notPlaced: pid }); }
// ------------------------------------------------------------------ the right menu
// while a page of the rail is open the right menu stands as its strip (the centre keeps room for the panels' heads)
_rmFolded() { return !!this._st().rmFold || !!this._page(); }
_rmOn() { return !this._rmFolded(); }
_pageId(q) { return q.kind || q.id; }
_page() { var self = this, s = this._st(), p = s.page === undefined ? this.props.page : s.page; var ok = ['arrange', 'config', 'tours'].concat((this._L().railPages || []).map(function (q) { return self._pageId(q); })); return ok.indexOf(p) >= 0 ? p : null; }
// ------------------------------------------------------------------ panel status (GD5)
_status(pid) { var p0 = this._P(pid), pq = this._pend(pid), rq = this._running(), fq = this._st().runFail || {}; if (pq && !this._pSteps(p0).some(function (q) { return (rq && rq.steps.indexOf(q) >= rq.i) || fq[q]; })) return { kind: pq.wait ? 'computing' : pq.off ? 'needs' : 'notrun', word: pq.none && !pq.off && (!p0.step || this._has(p0.step)) ? 'Nothing yet' : '', off: pq.off, reason: pq.reason || 'The data of this picture are on their way.', link: pq.link, avail: '' };
  if (!p0.step && (p0.feeds || []).length) return this._statusFeeds(pid);
  var p = this._P(pid), run = this._running(), R = this._results(), W = this._ranWith(), route = this._route(), self = this, st = p.step ? this._step(p.step) : null, S;
  function avail() { if (!st) return p.availText || 'Computed here from the loaded data.'; var w = W[p.step]; if (!w) return st.route === 'hpc' ? 'Computed on the cluster: needs ' + (st.needsWhat || 'the cluster') + '.' : 'Computed here or on the HPC, by the run step \u201c' + st.name + '\u201d.';
    return w.route === 'hpc' ? 'Loaded from the cluster\u2019s results.' : 'Computed here.'; }
  if (run && p.step && run.steps.indexOf(p.step) >= run.i) return { kind: 'computing', reason: 'Computing: the run step \u201c' + st.name + '\u201d.', avail: avail() };
  var fl = p.step && (this._st().runFail || {})[p.step]; if (fl) return { kind: 'failed', reason: 'Failed: ' + fl.name + (fl.line ? ': ' + fl.line : '') + '. ' + (fl.what && fl.what !== fl.line ? fl.what + ' ' : '') + 'Run again once it is fixed.', avail: avail() };
  if (st && this._reading(p.step)) return { kind: 'computing', reason: 'The saved result of \u201c' + st.name + '\u201d is being read.', avail: avail() };
  if (st && !this._has(p.step)) { if (st.route === 'hpc' && route === 'local') return { kind: 'needs', reason: 'Needs ' + (st.needsWhat || 'the cluster') + ': the step \u201c' + st.name + '\u201d runs on the cluster only. Choose the HPC route, run the job there, then load the results.', avail: avail() };
    return { kind: 'notrun', reason: 'Not run yet. The run step \u201c' + st.name + '\u201d computes it' + ((st.needs || []).length ? ', after ' + st.needs.map(function (n) { return '\u201c' + self._step(n).name + '\u201d'; }).join(' and ') : '') + '.', avail: avail() }; }
  if (st && this._stale(p.step)) { var ch = this._staleNames(p.step); return { kind: 'stale', reason: this._staleWhy(ch, [p.step]), avail: avail() }; }
  var own = p.status ? this._cb(p.status, [this._S(pid)], null, pid + '.status') : null;
  if (own && own.kind === 'flag') return { kind: 'flag', reason: own.reason, avail: avail() };
  if (own && own.kind === 'needs') return { kind: 'needs', reason: own.reason, avail: avail() };
  if (!st && !own) return null;
  return { kind: 'ok', reason: (own && own.reason) || 'Up to date.', avail: avail() }; }
// why a panel is stale: the changed parameters' names; without one, the reasons the project's files give (H3)
_staleWhy(ch, sids) { if (this._vw()) return 'Out of date: ' + this._staleText(sids) + '. The picture keeps the earlier results until the run is repeated in Settings.'; var self = this, why = []; if (!ch.length) sids.forEach(function (q) { var a = self._answer(q); if (a) a.reasons.forEach(function (t) { t = String(t).replace(/\.$/, ''); if (why.indexOf(t) < 0) why.push(t); }); });
  if (why.length) return 'Out of date: ' + why.join('; ') + '. Run again to update it; nothing is recomputed until then.';
  return 'Out of date: ' + (ch.length ? ch.join(', ') + (ch.length > 1 ? ' have' : ' has') + ' changed' : 'an earlier step or the example has changed') + ' since the run. Run again to update it; nothing is recomputed until then.'; }
_stCol(k) { var C = this._C(); return { ok: C.ok, done: C.ok, flag: C.flag, flagged: C.flag, stale: C.accent3, computing: C.accent, running: C.accent, notrun: C.muted, waiting: C.ink, needs: C.flag, blocked: C.flag, failed: C.flag }[k]; }
// the eight states (D-246 U9): one name and one mark each, in every frame
_stName(k) { return k === 'stale' && this._vw() ? 'Out of date' : KIT_STATES[k] ? KIT_STATES[k].name : k; }
// ------------------------------------------------------------------ text with notation: _{...} and ^{...}
_segs(t) { return kitSegs(t); }
// the information panel's four parts (GD3), by layer
_infoParts(pid) { var p = this._P(pid), I = p.info || {}, li = this._li(), S = this._S(pid), self = this, parts = [];
  function para(t, cls) { return { cls: cls || 'kt-dp', segs: self._segs(t) }; }
  var R0 = this._results(), res = null; if (I.result && !this._none(pid) && (p.step ? p.step in R0 : !(p.feeds || []).length || p.feeds.some(function (q) { return q in R0; }))) { try { res = I.result(S); } catch (e) { res = null; } }
  if (res) parts.push({ tour: 'info-result', head: 'This result', paras: [].concat(res).map(function (t) { return para(t, 'kt-res'); }), srcs: [] });
  var what = typeof I.what === 'string' ? { plain: I.what } : (I.what || {}), wp = [para(what.plain || '')];
  if (li >= 1 && what.formal) [].concat(what.formal).forEach(function (t) { wp.push(para(t)); });
  if (li >= 2) { if (I.estimator) wp.push(para('Estimator: ' + I.estimator, 'kt-code')); if (I.code) wp.push(para('Function: ' + I.code, 'kt-code')); if (I.keys) wp.push(para('Result keys: ' + I.keys, 'kt-code')); }
  parts.push({ tour: 'info-what', head: 'What it is', paras: wp, srcs: [] });
  parts.push({ tour: 'info-read', head: 'How to read it', paras: [].concat(I.read || []).map(function (t) { return para(t); }), srcs: [] });
  // D-243 point 4: literature references only (tags kb, full, abstract, preprint), plain, the DOI as a link; no part without one
  var lit = kitLitSources(I.sources);
  if (lit.length) parts.push({ tour: 'info-sources', head: 'Sources', paras: [], srcs: lit });
  return parts; }
// ------------------------------------------------------------------ parameter rows (GD4), the same in both places
_parRows(ids) { var self = this, P = this._params(), s = this._st(), run = !!this._running();
  return ids.map(function (id) { var q = self._par(id), v = P[id], num = q.kind === 'int' || q.kind === 'float', err = (s.numErr || {})[id] || '';
    var dr = s.numDraft && s.numDraft[id] !== undefined ? s.numDraft[id] : num ? self._numText(q, v) : String(v);
    var xid = self._explainId(q.explain || q.id), xo = !!xid && s.exOpen === 'par:' + id;
    var fx = self._fixed(q), mk = self._mark(q, !self._eq(v, q.default));
    return { isFixed: !!fx, notFixed: !fx, fixedWhy: fx || '', exOn: !!xid, exTour: 'explain-par-' + id, exAria: 'Explain: ' + q.name, exPressed: xo, exToggle: function () { self.setState({ exOpen: xo ? null : 'par:' + id }); }, exShow: xo, exSecs: xo ? self._explainSecs(xid) : [], tour: 'par-' + id, domId: 'kt-par-' + id, name: q.name, markVis: mk.vis, markCls: mk.cls, markTitle: mk.title, ownOn: !fx && self._stored(q), ownDis: run, ownTour: 'par-default-' + id, ownAria: 'Reset to default: ' + q.name, ownReset: function () { self._resetParams([id]); self._refocus('#kt-par-' + id + ' input, #kt-par-' + id + ' button'); },   /* its button goes with the mark: the focus stays in the row */
      valText: self._fmtVal(q, v), defText: self._fmtVal(q, q.default), key: q.key,
      // a numeric parameter: its chips (its options) or, without options, a slider; and always ONE typed field (D-243, point 2)
      isNum: num, isSlider: num && !q.list && !(q.options || []).length && !self._open(q), openOn: num && self._open(q), openNote: self._openNote(q), isNumChips: num && (q.options || []).length > 0, hasErr: !!err, err: err,
      isChoice: q.kind === 'choice' && !fx, isBool: q.kind === 'bool', isIds: q.kind === 'ids', idsClearDis: q.kind !== 'ids' || !(v || []).length || run, idsClear: function () { self._setParam(id, []); },
      min: num && !self._open(q) ? self._toD(q, q.range[0]) : 0, max: num && !self._open(q) ? self._toD(q, q.range[1]) : 1, step: self._toD(q, q.step || (q.kind === 'int' ? 1 : (q.range && !self._open(q) ? (q.range[1] - q.range[0]) / 100 : 0.01))), value: num && !q.list && v !== null ? self._toD(q, v) : 0, numText: dr,
      numAria: q.name + ', typed value' + (self._dsp(q).unit ? ' in ' + self._dsp(q).unit : '') + (q.list ? ', a list separated by commas' : ''), errId: 'kt-perr-' + id,
      onRange: function (e) { self._setParam(id, self._fromD(q, Number(e.target.value))); },
      onNumType: function (e) { var d = Object.assign({}, self._st().numDraft || {}); d[id] = e.target.value; self.setState({ numDraft: d }); },
      onNumKey: function (e) { if (e.key === 'Enter') self._commitTyped(id); if (e.key === 'Escape') { var d = Object.assign({}, self._st().numDraft || {}), E2 = Object.assign({}, self._st().numErr || {}); delete d[id]; delete E2[id]; self.setState({ numDraft: d, numErr: E2 }); } },
      onNumCommit: function () { self._commitTyped(id); },
      // an option may be off, `dis` (true, or a function of S0) with its reason `title` (15)
      whyOn: self._optWhy(q).length > 0, whys: self._optWhy(q),
      opts: (q.options || []).map(function (o) { var od = self._optDis(o); return { label: o.label, on: self._eq(v, o.v) ? 'true' : 'false', dis: run || od, title: od ? o.title || 'Not available' : o.title || '', pick: function () { if (od) return; var E2 = Object.assign({}, self._st().numErr || {}), d = Object.assign({}, self._st().numDraft || {}); delete E2[id]; delete d[id]; self.setState({ numErr: E2, numDraft: d }); self._setParam(id, o.v); } }; }),
      boolOn: v ? 'true' : 'false', boolLabel: v ? 'On' : 'Off', toggle: function () { self._setParam(id, !v); }, dis: run }; }); }
_optDis(o) { return typeof o.dis === 'function' ? !!this._cb(o.dis, [this._tS()], false, 'an option\u2019s dis') : !!o.dis; }
_optWhy(q) { var self = this; return (q.options || []).filter(function (o) { return o.title && self._optDis(o); }).map(function (o) { return { text: o.label + ': ' + o.title }; }); }
// the typed value: checked against kind, range and (when declared) the step; refused in place with the reason
// a parameter's display scale (2026-12-02, (7)): `display: {factor, unit}` -- the value, chips, field and default are shown
// through it; the configuration and compute's P keep the stored value (a level: stored 0.95, shown 95 %)
_dsp(q) { var d = q.display || {}; return { f: d.factor || 1, unit: d.unit !== undefined ? d.unit : (q.unit || '') }; }
_toD(q, v) { var f = this._dsp(q).f; return f === 1 || typeof v !== 'number' ? v : +(v * f).toPrecision(10); }
_fromD(q, x) { var f = this._dsp(q).f; return f === 1 ? x : +(x / f).toPrecision(10); }
_numText(q, v) { var self = this; if (v === null) return ''; return q.list ? (v || []).map(function (x) { return self._toD(q, x); }).join(', ') : String(this._toD(q, v)); }
_checkTyped(q, raw) { var parts = q.list ? String(raw).split(',') : [String(raw)], out = [], self = this, U = this._dsp(q).unit, unit = U ? ' ' + U : '', r0 = this._toD(q, this._end(q, 0)), r1 = this._toD(q, this._end(q, 1)), g0 = r0 === -Infinity ? 0 : r0, out1, stD = q.step ? this._toD(q, q.step) : 0;
  if (q.list && !String(raw).trim()) return { err: 'Type at least one value, separated by commas.' };
  for (var i = 0; i < parts.length; i++) { var t = parts[i].trim(), x = Number(t), what = q.list ? 'Item ' + (i + 1) + ' (' + t + ')' : t;
    if (!q.list && t === '' && q.default === null) return { v: null };
    if (!q.list && t !== '' && this._hasNone(q) && x === this._toD(q, q.none_at)) return { v: q.none_at };
    if (t === '' || !isFinite(x)) return { err: (q.list ? what + ' is' : '\u201c' + t + '\u201d is') + ' not a number.' };
    if (q.kind === 'int' && Math.round(x) !== x) return { err: what + (q.list ? ' is' : ' is') + ' not a whole number.' };
    out1 = kitOutside(what, x, r0, r1, unit); if (out1) return { err: out1 };
    if (q.stepOnly && q.step && Math.abs((x - g0) / stD - Math.round((x - g0) / stD)) > 1e-6) return { err: what + ' is not a multiple of ' + stD + unit + ' from ' + g0 + '.' };
    out.push(self._fromD(q, x)); }
  return { v: q.list ? out : out[0] }; }
_commitTyped(id) { var s = this._st(), d = Object.assign({}, s.numDraft || {}), E2 = Object.assign({}, s.numErr || {}); if (d[id] === undefined) return; var q = this._par(id), r = this._checkTyped(q, d[id]);
  if (r.err) { E2[id] = r.err; delete d[id]; this.setState({ numErr: E2, numDraft: d }); return false; }   // the row shows the value in force, the line names the one refused (README (28), 36)
  delete d[id]; delete E2[id]; this.setState({ numDraft: d, numErr: E2 }); this._setParam(id, r.v); return true; }
_resetParams(ids) { var P = Object.assign({}, this._st().params || {}), self = this, H = this._hs(), hv = {}; ids.forEach(function (id) { var d = self._par(id).default; P[id] = Array.isArray(d) ? d.slice() : d; hv[id] = P[id]; });
  if (H && H.reset && ids.length) this._hostSet(hv, function () { return H.reset(ids.slice()); }); this.setState(function (s) { return Object.assign({ params: P }, self._rowsClean(s, ids), { numDraft: {} }); }); }
// ------------------------------------------------------------------ popovers aligned to their buttons
_openPop(kind, pid) { var s = this._st(); if (s.pop && s.pop.kind === kind && s.pop.panel === pid) { this._closePop(); return; } this._popFrom = { kind: kind, panel: pid }; this.setState({ pop: { kind: kind, panel: pid }, setOn: false, rp: false }); }
_closePop() { var s = this._st(), f = s.pop; this.setState({ pop: null }); if (f) this._refocus('[data-tour="' + this._btnTour(f) + '"]'); }
_btnTour(f) { return { status: 'status-' + f.panel, info: 'info-' + f.panel, params: 'params-' + f.panel, more: 'more-' + f.panel }[f.kind]; }
_refocus(sel) { var r = this._root; if (r && r.querySelector) { var self = this; this._host().timer.set(function () { var el = self._root && self._root.querySelector(sel); if (el && el.focus) el.focus(); }, 0); } }
// the popover's box: its right edge on its button's right edge, its top under the panel's head; inside the window
_popBox(kind, pid, lay) { var G = this._G(), q = lay.panels.filter(function (x) { return x.id === pid; })[0], s = this._st(); if (!q) return null;
  var idx = { more: 1, params: 2, info: 3, status: 4 }[kind], btnR = q.l + q.w - G.pad - 1 - 3 - 28 * idx, W = kind === 'status' ? 280 : kind === 'more' ? 260 : 340;
  var ox = G.rail + (this._page() ? G.sheetW : 0) + G.inset - (s.scrollX || 0), oy = this._top() + G.inset - (s.scrollY || 0);
  var vw = typeof innerWidth === 'number' ? innerWidth : 1440, vh = typeof innerHeight === 'number' ? innerHeight : 900;
  var x = Math.round(ox + btnR - W), y = Math.round(oy + q.t + G.pad + 1 + G.head - 2); x = Math.max(8, Math.min(vw - W - 8, x));
  var H = Math.max(160, vh - y - G.bar - 10); if (H < 260 && kind !== 'status') { y = Math.max(this._top() + 4, vh - G.bar - 10 - 420); H = vh - y - G.bar - 10; }
  return { x: x, y: y, w: W, h: Math.min(H, kind === 'status' ? 200 : 560) }; }
// ------------------------------------------------------------------ lifecycle
componentDidMount() { var self = this;
  try { if (typeof localStorage !== 'undefined') { var m = localStorage.getItem('kit-arr-' + this._L().id); if (m) this.setState({ mine: JSON.parse(m) }); } } catch (e) {}
  this._onResize = function () { self._measure(); if (self._phase() === 'settings') self.setState({}); if (self._st().tour) self._ringUpdate(); };
  if (typeof addEventListener === 'function') addEventListener('resize', this._onResize);
  this._onScroll = function () { if (self._st().tour) self._ringUpdate(); }; if (typeof addEventListener === 'function') addEventListener('scroll', this._onScroll, true);
  // what a tour points at may still be sliding in when the step opens (the board's rows): the highlight is placed again as each movement ends (README (22))
  if (typeof addEventListener === 'function') ['animationend', 'transitionend'].forEach(function (t) { addEventListener(t, self._onScroll, true); });
  this._measure(); this._drawAll(); }
componentWillUnmount() { if (this._hs()) this._hostLateFlush(); if (typeof removeEventListener === 'function') { removeEventListener('resize', this._onResize); removeEventListener('scroll', this._onScroll, true); ['animationend', 'transitionend'].forEach(function (t) { removeEventListener(t, this._onScroll, true); }, this); } var H = this._host(); if (this._tm) H.timer.clear(this._tm); if (this._rafId) H.caf(this._rafId); }
componentDidUpdate() { this._measure(); this._drawAll(); this._loop(); this._ringUpdate(); if (this._hs()) { this._hostChanged(); this._adoptWaiting(); } }
_measure() { var el = this._centre; if (!el || !el.getBoundingClientRect) return; var r = el.getBoundingClientRect(), s = this._st(), w = Math.round(r.width), h = Math.round(r.height);
  if (w > 0 && h > 0 && (w !== s.cw || h !== s.ch)) this.setState({ cw: w, ch: h }); }
// the animation loop: the spirals while computing, the playback
_busyOn() { return !!this._running() || ((!!this._hs() || this._pendOn) && Object.keys(this._busyIds || {}).length > 0); }   // a run, or a saved result on its way (H3)
_loop() { var self = this, run = this._busyOn(), pl = this._st().playing && this._motion();
  if ((run || pl) && !this._rafId) { var last = null; var step = function (ts) { self._rafId = null; var now = typeof ts === 'number' ? ts : Date.now(), dt = last === null ? 0 : Math.min(0.1, (now - last) / 1000); last = now;
      self._spinAll(now / 1000);
      if (self._st().playing && self._motion()) { var w = self._time(), t = self._playT() + self._playRate() * dt; if (t > w.b) t = w.a; self._st().play = t; self._drawAll(true); }
      if (self._busyOn() || (self._st().playing && self._motion())) self._rafId = self._host().raf(step); else if (self._st().playing) self.setState({ play: self._st().play }); };
    this._rafId = this._host().raf(step); }
  if (run && !this._motion()) this._spinAll(0); }
_spinAll(t) { var self = this, C = this._C(), calm = !this._motion(); Object.keys(this._spins || {}).forEach(function (k) { var el = self._spins[k]; if (!el || !el.getContext) return; var d = self._dpr(), sz = k === 'bar' ? 16 : /^stdot-/.test(k) ? 14 : self._spinS || 44;
  if (el.width !== Math.round(sz * d)) { el.width = Math.round(sz * d); el.height = Math.round(sz * d); } var c = el.getContext('2d'); c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, sz, sz); logoSpinner(c, sz / 2, sz / 2, sz * 0.42, t, C.accent, calm); }); }
// ------------------------------------------------------------------ drawing the panels
_size(pid) { if (this._lpSize && this._lpSize[pid] && !(this._cv && this._cv[pid] && this._cv[pid].parentElement && this._cv[pid].parentElement.getBoundingClientRect && this._cv[pid].parentElement.getBoundingClientRect().width > 0)) return this._lpSize[pid]; var el = this._cv && this._cv[pid]; if (el && el.parentElement && el.parentElement.getBoundingClientRect) { var r = el.parentElement.getBoundingClientRect(); if (r.width > 0) return { w: Math.round(r.width), h: Math.round(r.height) }; }
  var q = (this._lay || { panels: [] }).panels.filter(function (x) { return x.id === pid; })[0], G = this._G(), p = this._P(pid); if (!q) return { w: 400, h: 240 };
  return { w: Math.round(q.w - 2 * G.pad - 2), h: Math.round(q.h - 2 * G.pad - 2 - G.head - (this._navOn(p) ? G.navF : 0) - (p.legend ? G.legend : 0) - (this._acts(p).length && q.h >= G.actH ? G.acts : 0)) }; }
_drawAll(fast) { var self = this; (this._lay || { panels: [] }).panels.forEach(function (q) { self._drawPanel(q.id, fast); self._drawNav(q.id); }); (this._openCv || []).forEach(function (k) { self._drawPanel(k, fast); }); }
_viewSpec(pid) { var p = this._P(pid); if (!p.view || this._none(pid) || (p.step && !(p.step in this._results()))) return null; var S = this._S(pid), sp = this._cb(p.view, [S], null, pid + '.view'); if (!sp || !sp.comps || !sp.pts) return null; var s = this._st();
  sp.sel = S.sel; sp.hov = S.hov; sp.revealing = S.playing || S.scrubbed; if ((sp.paths || []).some(function (pa) { return pa.reveal; })) { var rm = this._viewVal(pid, 'reveal'); if (rm === 'trail' || rm === 'shadow') sp.revealMode = rm; } if (sp.play === undefined) sp.play = S.play; if (sp.win === undefined && S.time && p.timeLink !== false) sp.win = [S.time.a, S.time.b]; return sp; }
_cam(pid) { var s = this._st(), p = this._P(pid), V = this._lib().V, dim = this._dim(pid), c = (this._camLive && this._camLive[pid]) || (s.cams && s.cams[pid] && s.cams[pid][dim]); return c ? Object.assign({}, c, { dim: dim, ax: this._axes(pid) }) : V.defCam(dim, this._axes(pid)); }
_dim(pid) { var s = this._st(), p = this._P(pid); return (s.dims && s.dims[pid]) || p.dim || 2; }
_axes(pid) { var s = this._st(), p = this._P(pid), m = s.more && s.more[pid]; var d = p.axes || [0, 1, 2]; return [m && m.ax0 !== undefined ? m.ax0 : d[0], m && m.ax1 !== undefined ? m.ax1 : d[1], m && m.ax2 !== undefined ? m.ax2 : d[2]]; }
// the picture itself, in the page and in an exported file (H6): false when the panel's step has no result yet (a ring)
_paint(ctx, pid, sz, S) { var p = this._P(pid), C = S.C;
  this._hits = this._hits || {}; this._proj = this._proj || {}; this._axRec = this._axRec || {}; this._hits[pid] = []; this._proj[pid] = null;
  var ready = (!p.step || p.step in this._results()) && !this._none(pid);
  if (!ready && this._none(pid) && this._none(pid).reason) { this._axRec[pid] = { empty: true, said: this._say(ctx, this._none(pid).reason, sz, S, this._none(pid).go ? Math.round(sz.h / 2) + 2 : undefined) }; return false; }
  if (!ready) { ctx.save(); ctx.strokeStyle = C.line; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.arc(sz.w / 2, sz.h / 2, Math.min(18, sz.h / 5), 0, 6.2832); ctx.stroke(); ctx.restore(); this._axRec[pid] = { empty: true }; return false; }
  if (p.view) { var sp = this._viewSpec(pid); if (sp) { var out = this._lib().V.draw(ctx, sz, sp, this._cam(pid), S); this._proj[pid] = out; } }
  else if (p.draw && p.contentHeight) { this._drawTall(pid, ctx, sz, S); }
  else if (p.draw) { var h = this._cb(p.draw, [ctx, { x: 0, y: 0, w: sz.w, h: sz.h }, S, this._lib().D], [], pid + '.draw'); this._hits[pid] = Array.isArray(h) ? h : []; }
  return true; }
_drawPanel(pid, fast) { var el = this._cv && this._cv[pid]; if (!el || !el.getContext || (el.__ktPid !== undefined && el.__ktPid !== pid)) return; var p = this._P(pid), sz = this._size(pid), d = this._dpr();
  if (sz.w < 4 || sz.h < 4) return;
  if (el.width !== Math.round(sz.w * d) || el.height !== Math.round(sz.h * d)) { el.width = Math.round(sz.w * d); el.height = Math.round(sz.h * d); }
  var ctx = el.getContext('2d'), S = this._S(pid), C = S.C; ctx.setTransform(d, 0, 0, d, 0, 0); ctx.clearRect(0, 0, sz.w, sz.h); ctx.kitAxes = [];
  if (!this._paint(ctx, pid, sz, S)) return;
  var rb = this._rubber; if (rb && rb.pid === pid) { ctx.save(); ctx.strokeStyle = C.accent; ctx.fillStyle = C.sel; ctx.lineWidth = 1; ctx.fillRect(rb.x0, rb.y0, rb.x1 - rb.x0, rb.y1 - rb.y0); ctx.strokeRect(rb.x0 + 0.5, rb.y0 + 0.5, rb.x1 - rb.x0, rb.y1 - rb.y0); ctx.restore(); }
  this._axRec[pid] = { axes: ctx.kitAxes.slice(), w: sz.w, h: sz.h }; }
_navOut(pid) { return (this._navO || {})[pid]; }
_drawNav(pid) { var el = this._nv && this._nv[pid], L = this._L(); if (!el || !el.getContext || !L.time) return; var w = 600, h = 34;
  if (el.getBoundingClientRect) { var r = el.getBoundingClientRect(); if (r.width > 0) { w = Math.round(r.width); h = Math.round(r.height); } }
  var d = this._dpr(); if (el.width !== Math.round(w * d)) { el.width = Math.round(w * d); el.height = Math.round(h * d); }
  var ctx = el.getContext('2d'), S = this._S(pid), T = this._time(), s = this._st(), sel = S.sel, kinds = {}; ctx.setTransform(d, 0, 0, d, 0, 0); ctx.clearRect(0, 0, w, h); ctx.kitAxes = [];
  Object.keys(L.time.kinds || {}).forEach(function (k) { kinds[k] = L.time.kinds[k].color ? L.time.kinds[k].color(S.C) : null; });
  var marks = L.time.marks ? this._cb(L.time.marks, [S], [], 'time.marks') : [];
  var out = this._lib().N.draw(ctx, { w: w, h: h }, { T: T.T, win: [T.a, T.b], act: L.time.activity ? this._cb(L.time.activity, [S], null, 'time.activity') : null, marks: marks, kinds: kinds, sel: sel, hov: s.hov, play: L.time.play ? S.play : null, unit: L.time.unit }, S);
  this._navO = this._navO || {}; this._navO[pid] = out; this._axRec = this._axRec || {}; this._axRec['nav:' + pid] = { axes: ctx.kitAxes.slice() }; }
// ------------------------------------------------------------------ the panels' pointer and keys
_evts(pid) { var self = this; this._EV = this._EV || {}; if (this._EV[pid]) return this._EV[pid];
  function pos(e) { var el = self._cv[pid], r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 }; return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  var ev = {
    down: function (e) { var p = self._P(pid), q = pos(e); if (e.button === 2) return;
      self._pd = { pid: pid, x0: q.x, y0: q.y, x: q.x, y: q.y, moved: false, shift: !!e.shiftKey, alt: !!e.altKey || e.button === 1, cam: p.view ? self._cam(pid) : null };
      if (e.target && e.target.setPointerCapture && e.pointerId !== undefined) { try { e.target.setPointerCapture(e.pointerId); } catch (x) {} } },
    move: function (e) { var q = pos(e), g = self._pd, p = self._P(pid);
      if (g && g.pid === pid) { var dx = q.x - g.x0, dy = q.y - g.y0; if (!g.moved && Math.hypot(dx, dy) < 3) return; g.moved = true;
        if (g.shift) { self._rubber = { pid: pid, x0: Math.min(g.x0, q.x), y0: Math.min(g.y0, q.y), x1: Math.max(g.x0, q.x), y1: Math.max(g.y0, q.y) }; self._drawPanel(pid, true); return; }
        if (p.view) { var V = self._lib().V, mode = g.cam.dim === 3 && !g.alt ? 'orbit' : 'pan'; self._camLive = self._camLive || {}; self._camLive[pid] = V.drag(g.cam, mode, dx, dy); self._drawPanel(pid, true); }
        return; }
      self._hoverAt(pid, q.x, q.y); },
    up: function (e) { var g = self._pd, q = pos(e); self._pd = null; if (!g || g.pid !== pid) return; var p = self._P(pid);
      if (self._rubber && self._rubber.pid === pid) { var rb = self._rubber; self._rubber = null; var ids = self._idsIn(pid, rb); self.kitSelect(ids, e.altKey ? 'remove' : 'add'); return; }
      if (g.moved && p.view) { self._commitCam(pid); return; }
      if (!g.moved) self._clickAt(pid, q.x, q.y, e); },
    leave: function () { if (!self._pd) { var s = self._st(); if (s.tipP === pid) self.setState({ tipP: null, hov: null }); } },
    dbl: function () { if (self._P(pid).view) self._resetCam(pid); },
    blur: function () { var s = self._st(); if (s.tipP === pid) self.setState({ tipP: null }); },
    key: function (e) { self._panelKey(pid, e); } };
  this._EV[pid] = ev; return ev; }
_items(pid) { var p = this._P(pid), N = this._none(pid), z; if (N) { if (this._said(pid)) return []; z = this._size(pid); return [{ id: null, x: 8, y: z.h / 2, text: N.reason }]; } if (p.view) { var o = this._proj[pid]; return o ? o.proj.map(function (q) { return { id: q.id, x: q.x, y: q.y, text: q.name }; }) : []; }
  return (this._hits[pid] || []).map(function (h) { return { id: h.id, x: (h.x0 + h.x1) / 2, y: (h.y0 + h.y1) / 2, text: h.text, h: h }; }); }
_hoverAt(pid, x, y) { var p = this._P(pid), it = null, N = this._none(pid);
  if (N) it = this._said(pid) ? null : { id: null, x: 8, y: y, text: N.reason };
  else if (p.view) { var o = this._proj && this._proj[pid]; if (o) { var n = this._lib().V.nearest(o.proj, x, y); if (n) it = { id: n.id, x: n.x, y: n.y, text: n.name }; } }
  else { var H = this._hits && this._hits[pid] || []; for (var i = H.length - 1; i >= 0; i--) { var h = H[i]; if (x >= h.x0 && x <= h.x1 && y >= h.y0 && y <= h.y1) { it = { id: h.id, x: x, y: h.y0 + 4, text: h.text }; break; } } }
  var s = this._st(); if (!it) { if (s.tipP === pid) this.setState({ tipP: null, hov: p.view ? null : s.hov }); return; }
  if (s.tipP === pid && s.tipId === it.id && Math.abs((s.tipX0 || 0) - it.x) < 1) return;
  var patch = { tipP: pid, tipId: it.id, tipText: it.text, tipX0: it.x, tipY0: it.y }; if (p.view || p.selects) patch.hov = it.id; this.setState(patch); }
_clickAt(pid, x, y, e) { var p = this._P(pid); if (this._none(pid)) return;
  if (p.view) { var o = this._proj && this._proj[pid], n = o ? this._lib().V.nearest(o.proj, x, y) : null; if (n) this.kitSelect([n.id], e.shiftKey ? 'toggle' : e.altKey ? 'remove' : 'set'); else if (!e.shiftKey) this.kitSelect([], 'set'); return; }
  if (p.selects && !p.click) { var H0 = this._hits[pid] || [], h0 = null; for (var i0 = H0.length - 1; i0 >= 0; i0--) if (x >= H0[i0].x0 && x <= H0[i0].x1 && y >= H0[i0].y0 && y <= H0[i0].y1) { h0 = H0[i0]; break; }
    if (h0) this.kitSelect([h0.id], e.shiftKey ? 'toggle' : e.altKey ? 'remove' : 'set'); else if (!e.shiftKey && !e.altKey) this.kitSelect([], 'set'); return; }
  if (p.click) { var H = this._hits[pid] || [], h = null; for (var i = H.length - 1; i >= 0; i--) if (x >= H[i].x0 && x <= H[i].x1 && y >= H[i].y0 && y <= H[i].y1) { h = H[i]; break; } p.click(h ? h.id : null, this._kitApi(), e); } }
_idsIn(pid, rb) { var p = this._P(pid); if (p.view) { var o = this._proj[pid]; return o ? this._lib().V.inRect(o.proj, { x0: rb.x0, y0: rb.y0, x1: rb.x1, y1: rb.y1 }) : []; }
  return (this._hits[pid] || []).filter(function (h) { return h.x1 >= rb.x0 && h.x0 <= rb.x1 && h.y1 >= rb.y0 && h.y0 <= rb.y1; }).map(function (h) { return h.id; }); }
_commitCam(pid) { var s = this._st(), c = this._camLive && this._camLive[pid]; if (!c) return; var cams = JSON.parse(JSON.stringify(s.cams || {})); cams[pid] = cams[pid] || {}; cams[pid][c.dim] = c; delete this._camLive[pid]; this.setState({ cams: cams }); }
_resetCam(pid) { var s = this._st(), cams = JSON.parse(JSON.stringify(s.cams || {})); if (cams[pid]) delete cams[pid][this._dim(pid)]; if (this._camLive) delete this._camLive[pid]; this.setState({ cams: cams }); }
_wheel(pid) { var self = this; return function (e) { var p = self._P(pid); if (p && !p.view && p.contentHeight) { if (self._scrollBy(pid, e.deltaY) && e.preventDefault) e.preventDefault(); return; } if (!p || !p.view) return; if (e.preventDefault) e.preventDefault(); var el = self._cv[pid], r = el.getBoundingClientRect();
  var c = self._lib().V.wheel(self._cam(pid), e.clientX - r.left, e.clientY - r.top, e.deltaY, self._size(pid)); self._camLive = self._camLive || {}; self._camLive[pid] = c; self._drawPanel(pid, true);
  var H = self._host(); self._wtBy = self._wtBy || {}; if (self._wtBy[pid]) H.timer.clear(self._wtBy[pid]); self._wtBy[pid] = H.timer.set(function () { self._wtBy[pid] = null; self._commitCam(pid); }, 250); }; }
_panelKey(pid, e) { var k = e.key, s = this._st(), it = this._items(pid), p = this._P(pid);
  if (p.contentHeight && (k === 'PageDown' || k === 'PageUp' || k === 'Home' || k === 'End')) { var hh = this._size(pid).h; this._scrollBy(pid, k === 'PageDown' ? hh * 0.9 : k === 'PageUp' ? -hh * 0.9 : k === 'Home' ? -1e9 : 1e9); if (e.preventDefault) e.preventDefault(); return; }
  if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'ArrowLeft' || k === 'ArrowUp') { if (!it.length) return; var cur = s.tipP === pid ? it.map(function (q) { return q.id; }).indexOf(s.tipId) : -1, n = (cur + (k === 'ArrowRight' || k === 'ArrowDown' ? 1 : -1) + it.length) % it.length;
    var q = it[n], patch = { tipP: pid, tipId: q.id, tipText: q.text, tipX0: q.x, tipY0: q.y }; if (p.view || p.selects) patch.hov = q.id; this.setState(patch); if (e.preventDefault) e.preventDefault(); return; }
  if (k === 'Enter' && s.tipP === pid && this._none(pid)) return;
  if (k === 'Enter' && s.tipP === pid) { if (p.view || p.selects) this.kitSelect([s.tipId], e.shiftKey ? 'toggle' : 'set'); else if (p.click) p.click(s.tipId, this._kitApi(), e); return; }
  if (p.view && (k === '+' || k === '-' || k === '=')) { var c = this._cam(pid); c.z = Math.max(0.4, Math.min(30, c.z * (k === '-' ? 0.83 : 1.2))); var cams = JSON.parse(JSON.stringify(s.cams || {})); cams[pid] = cams[pid] || {}; cams[pid][c.dim] = c; this.setState({ cams: cams }); } }
// ------------------------------------------------------------------ the time navigator's gestures (V5.4)
_navEv(pid) { var self = this; this._NE = this._NE || {}; if (this._NE[pid]) return this._NE[pid];
  function pos(e) { var el = self._nv[pid], r = el.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  var N = function () { return self._lib().N; };
  var ev = {
    down: function (e) { var o = self._navOut(pid); if (!o) return; var q = pos(e), h = N().hit(o, q.x, q.y), T = self._time();
      self._nd = { pid: pid, x0: q.x, h: h, a: T.a, b: T.b, moved: false, shift: !!e.shiftKey };
      if (e.target && e.target.setPointerCapture && e.pointerId !== undefined) { try { e.target.setPointerCapture(e.pointerId); } catch (x) {} } },
    move: function (e) { var o = self._navOut(pid); if (!o) return; var q = pos(e), g = self._nd, TT = self._time().T, N0 = N();
      if (!g || g.pid !== pid) { var h = N0.hit(o, q.x, q.y), hv = h.k === 'mark' ? h.id : null, s = self._st(); if (hv !== (s.navHov || null)) self.setState({ navHov: hv, hov: hv }); return; }
      var dt = (q.x - g.x0) / (o.g.x1 - o.g.x0) * TT; if (!g.moved && Math.abs(q.x - g.x0) < 3) return; g.moved = true;
      if (g.h.k === 'a') self.kitSetTime(Math.min(g.a + dt, g.b), g.b, 'a');
      else if (g.h.k === 'b') self.kitSetTime(g.a, Math.max(g.a, g.b + dt), 'b');
      else if (g.h.k === 'win') self.kitSetTime(g.a + dt, g.b + dt, 'move');
      else { var t0 = N0.x2t(o.g, TT, g.x0), t1 = N0.x2t(o.g, TT, q.x); self.kitSetTime(Math.min(t0, t1), Math.max(t0, t1), t1 < t0 ? 'a' : 'b'); } },
    up: function (e) { var g = self._nd; self._nd = null; if (!g || g.pid !== pid || g.moved) return;
      if (g.h.k === 'mark') self.kitSelect([g.h.id], e.shiftKey ? 'toggle' : e.altKey ? 'remove' : 'set');
      else if (g.h.k === 'win' && self._L().time.play) { var o = self._navOut(pid), q = pos(e); self.setState({ play: N().x2t(o.g, self._time().T, q.x) }); } },
    leave: function () { var s = self._st(); if (s.navHov) self.setState({ navHov: null, hov: null }); },
    dbl: function () { var T = self._time(); self.kitSetTime(0, T.T, 'fit'); },
    key: function (e) { var T = self._time(), w = T.b - T.a, st = w * 0.05, k = e.key, pl = self._L().time.play;
      if (k === 'ArrowLeft' || k === 'ArrowRight') { var d = k === 'ArrowLeft' ? -st : st; if (e.shiftKey) self.kitSetTime(T.a, T.b + d, 'b'); else self.kitSetTime(T.a + d, T.b + d, 'move'); }
      else if (k === 'Home') self.kitSetTime(0, w, 'move'); else if (k === 'End') self.kitSetTime(T.T - w, T.T, 'move');
      else if (pl && (k === '[' || k === ']')) { var t = self._playT() + (k === ']' ? 1 : -1) * w / 50; if (t > T.b) t = T.a; if (t < T.a) t = T.b; self.setState({ play: t }); }
      else if (pl && k === ' ') self._togglePlay(); else return;
      if (e.preventDefault) e.preventDefault(); },
    typeA: function (e) { self.setState({ navDraft: Object.assign({}, self._st().navDraft || {}, { a: e.target.value }) }); },
    typeB: function (e) { self.setState({ navDraft: Object.assign({}, self._st().navDraft || {}, { b: e.target.value }) }); },
    typeKey: function (e) { if (e.key === 'Enter') { ev.commitA(); ev.commitB(); } },
    commitA: function () { var d = self._st().navDraft; if (!d || d.a === undefined) return; var v = parseFloat(d.a), T = self._time(); if (isFinite(v)) self.kitSetTime(v, T.b, 'a'); else self.setState({ navDraft: null }); },
    commitB: function () { var d = self._st().navDraft; if (!d || d.b === undefined) return; var v = parseFloat(d.b), T = self._time(); if (isFinite(v)) self.kitSetTime(T.a, v, 'b'); else self.setState({ navDraft: null }); } };
  this._NE[pid] = ev; return ev; }
_navWheel(pid) { var self = this; return function (e) { if (e.preventDefault) e.preventDefault(); var o = self._navOut(pid); if (!o) return; var el = self._nv[pid], r = el.getBoundingClientRect(), T = self._time();
  var t = self._lib().N.x2t(o.g, T.T, e.clientX - r.left), f = Math.exp(e.deltaY * 0.0015); self.kitSetTime(t - (t - T.a) * f, t + (T.b - t) * f, 'zoom'); }; }
_togglePlay() { if (!this._motion()) return; this.setState({ playing: !this._st().playing, play: this._playT() }); }
// ------------------------------------------------------------------ refs
_cvRef(pid) { var self = this; this._CR = this._CR || {}; if (this._CR[pid]) return this._CR[pid];
  // D-243 point 3: the runtime may hand a canvas element to another panel (positional reuse); its wheel listener is replaced, never added to
  this._CR[pid] = function (el) { self._cv = self._cv || {}; if (el) { self._cv[pid] = el; el.__ktPid = pid; if (el.addEventListener) { if (el.__ktWheel) el.removeEventListener('wheel', el.__ktWheel); el.__ktWheel = self._wheel(pid); el.addEventListener('wheel', el.__ktWheel, { passive: false }); } self._drawPanel(pid); } else { var o = self._cv[pid]; if (o && (o.__ktPid !== pid || o.isConnected === false)) delete self._cv[pid]; } }; return this._CR[pid]; }
_nvRef(pid) { var self = this; this._NR = this._NR || {}; if (this._NR[pid]) return this._NR[pid];
  this._NR[pid] = function (el) { self._nv = self._nv || {}; if (el) { self._nv[pid] = el; el.__ktPid = pid; if (el.addEventListener) { if (el.__ktWheel) el.removeEventListener('wheel', el.__ktWheel); el.__ktWheel = self._navWheel(pid); el.addEventListener('wheel', el.__ktWheel, { passive: false }); } self._drawNav(pid); } else { var o = self._nv[pid]; if (o && (o.__ktPid !== pid || o.isConnected === false)) delete self._nv[pid]; } }; return this._NR[pid]; }
_spRef(k) { var self = this; this._SR = this._SR || {}; if (this._SR[k]) return this._SR[k];
  this._SR[k] = function (el) { self._spins = self._spins || {}; if (el) { self._spins[k] = el; self._spinAll(0); } else delete self._spins[k]; }; return this._SR[k]; }
// ------------------------------------------------------------------ tours (shared/tour_rt.js)
_tourOk() { var s = this._st(), L = this._L(), st = tourStep(KIT_TOURS, s.tour); if (!st || !st.expect) return true; var f = L.tourOk && L.tourOk[st.expect]; return f ? !!f(this._S()) : true; }
// the tour's highlight (U13; the front page's defect of 2026-12-02): computed from the target's rectangle after layout and scroll,
// recomputed on every update, resize and scroll while a tour is shown; a hidden target is first made visible (its page, popover
// or Run panel opened from the step's `open`, then scrolled into view inside its scroller, never the document sideways); a target
// that cannot be found shows no frame (the Author layer says which); the coach card stands where it does not cover the target
_ringUpdate() { var s = this._st(), self = this; if (!s.tour || !this._root || !this._root.querySelector) return; var st = tourStep(KIT_TOURS, s.tour); if (!st) return;
  if (st.open && !this._opened) { this._opened = s.tour.id + ':' + s.tour.i; this._tourOpen(st.open); return; }
  var el = this._root.querySelector('[data-tour="' + st.target + '"]'), aw = !el && /^dim-(.+)-\d$/.exec(st.target); if (aw) el = this._root.querySelector('[data-tour="more-' + aw[1] + '"]');   // (20): a narrow head has it in 'more'
  if (!el || !el.getBoundingClientRect || !(el.getBoundingClientRect().width > 0)) { if (!s.ring || !s.ring.missing || s.ring.missing !== st.target) this.setState({ ring: { x: 0, y: 0, w: 0, h: 0, missing: st.target }, coach: null }); return; }
  var vw = typeof innerWidth === 'number' ? innerWidth : 1440, vh = typeof innerHeight === 'number' ? innerHeight : 900, b = el.getBoundingClientRect();
  if ((b.top < 0 || b.bottom > vh || b.left < 0 || b.right > vw) && el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} b = el.getBoundingClientRect(); }
  this._noSideScroll();
  var r = kitTourRect(b), o = s.ring || {}, G = this._G(), ce = this._root.querySelector('.kt-coach'), mh = ce && ce.scrollHeight > 0 ? ce.scrollHeight : 0, P0 = kitCoachPlace(r, vw, vh, G.top, mh), pick = { x: P0.x, y: P0.y };   /* the card's measured height (2026-12-13) */
  if (o.x !== r.x || o.y !== r.y || o.w !== r.w || o.h !== r.h || o.missing || !s.coach || s.coach.x !== pick.x || s.coach.y !== pick.y) this.setState({ ring: r, coach: pick }); }
// a tour step's `open`, in full and in this order: layer, route, preset (applied first: a panel of another preset is then
// placed), then page, Run panel, popover and zoom (orchestrator, 2026-12-02: open.preset, open.route, open.layer)
_tourOpen(o) { if (!o) return; var s = this._st(), u = {};
  if (o.layer) u.layer = o.layer; if (o.route) u.route = o.route; if (Object.keys(u).length) this.setState(u);
  if (o.phase) this.kitSetPhase(o.phase, { param: o.param, focus: false }); if (o.preset) this._applyPreset(o.preset); s = this._st();
  this.setState({ page: o.page !== undefined ? o.page : s.page, rp: o.rp !== undefined ? o.rp : s.rp, pop: o.pop || s.pop, zoom: o.zoom !== undefined ? o.zoom : s.zoom }); }
_noSideScroll() { var d = typeof document !== 'undefined' ? document : null; if (d && d.scrollingElement && d.scrollingElement.scrollLeft) d.scrollingElement.scrollLeft = 0; if (this._root && this._root.scrollLeft) this._root.scrollLeft = 0; }
// ------------------------------------------------------------------ keys
_onKey(e) { var s = this._st(), k = e.key; if (k !== 'Escape' || (this._vw() && this._bdEsc(e))) return; if (s.barPop) { this.setState({ barPop: null }); this._refocus('[data-tour="bar-info"]'); return; } if (s.pickOn) { var pk = s.pickOn.id; this.setState({ pickOn: null }); this._refocus('[data-tour="pick-' + pk + '"]'); return; }
  if ((s.lp || []).length) { this._lpClose(s.lp.length - 1); return; }
  if (s.pop) { this._closePop(); return; } if (s.rp) { this.setState({ rp: false }); this._refocus('#run-open'); return; } if (s.setOn) { this.setState({ setOn: false }); this._refocus('#settings-open'); return; } if (s.layOn) { this.setState({ layOn: false }); this._refocus('#layouts-open'); return; }
  if (s.tour) { this.setState({ tour: null, ring: null }); return; } if (s.zoom) { this.setState({ zoom: null }); return; } if ((s.sel || []).length) this.kitSelect([], 'set'); }
_setKey(e) { var k = e.key; if (k !== 'ArrowDown' && k !== 'ArrowUp' && k !== 'Home' && k !== 'End') return; var r = this._root; if (!r || !r.querySelectorAll) return;
  var it = Array.prototype.slice.call(r.querySelectorAll('#settings-menu [role^="menuitem"]')), i = it.indexOf(typeof document !== 'undefined' ? document.activeElement : null);
  var n = k === 'Home' ? 0 : k === 'End' ? it.length - 1 : (i + (k === 'ArrowDown' ? 1 : -1) + it.length) % it.length; if (it[n] && it[n].focus) it[n].focus(); if (e.preventDefault) e.preventDefault(); }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  this._bar = this._rbar();
  var self = this, s = this._st(), L = this._L(), G = this._G(), C = this._C(), li = this._li(), I = this._ICONS(), lay = this._layout(), page = this._page(), run = this._running(), route = this._route(), VW = !!this._vw(), inSet = this._phase() === 'settings';
  if (inSet) lay = Object.assign({}, lay, { panels: [], splits: [], companions: [] });   // (16): Settings has no panels
  this._lay = lay; if (this._hs() && !this._hostSnap) this._hostSnap = this._snap();   /* H7: what the host already knows */
  var SM = kitSettingsModel({ layer: this._layer(), explain: this._explainOn(), motion: this._motion(), palette: this._pal() }, KIT_PALS), setPick = { layer: function (n) { self.setState({ layer: n }); }, palette: function (n) { self.setState({ pal: n }); } };
  function setItems(sec) { return sec.items.map(function (it) { return { id: it.id, on: it.on ? 'true' : 'false', mark: it.mark, label: it.label, ground: it.ground, accent: it.accent, pick: function () { setPick[it.key](it.value); } }; }); }
  var setLayers = setItems(SM[0]), setPals = setItems(SM[3]);
  // the rail: Arrangement, Configuration, Tutorials, then the layout's own pages (GD1)
  var rail = [['arrange', 'Arrangement', I.arrange], ['config', 'Configuration', I.config], ['tours', 'Tutorials', I.tours]].concat((L.railPages || []).map(function (q) { var K = q.kind && KIT_PAGE_KINDS[q.kind]; return [self._pageId(q), K ? K.name : q.title, K ? K.icon : (q.icon || I.page)]; }));
  var railItems = rail.map(function (r) { var on = page === r[0]; return { tour: 'rail-' + r[0], label: r[1], icon: r[2], on: on ? 'true' : 'false', pick: function () { self.setState({ page: on ? null : r[0], pop: null }); } }; });
  var sheetTitle = page ? rail.filter(function (r) { return r[0] === page; })[0][1] : '';
  // the panels
  var stAll = {}, busyIds = {};
  var panels = lay.panels.map(function (q) { var p = self._P(q.id), id = q.id, st = self._status(id), pop = s.pop && s.pop.panel === id ? s.pop.kind : null, zoomed = s.zoom === id;
    var pd = self._pend(id), parIds = p.params || [], busy = (!!run && self._pSteps(p).some(function (q) { return run.steps.indexOf(q) >= run.i; })) || self._pSteps(p).some(function (q) { return self._reading(q); }) || (!!pd && pd.wait), pdn = pd && pd.none ? pd : null, cnt = p.count ? self._cb(p.count, [self._S(id)], null, id + '.count') : null, legend = self._legendOf(id);
    stAll[id] = st; if (busy) busyIds[id] = true;
    var hf = self._headFit(id), dims = p.view ? [1, 2, 3].filter(function (d) { return !p.dims || p.dims.indexOf(d) >= 0; }).map(function (d) { var on = self._dim(id) === d; return { tour: 'dim-' + id + '-' + d, label: d + 'D', on: on ? 'true' : 'false', title: ['', 'One dimension: the distribution along an axis', 'Two dimensions: the plane', 'Three dimensions: drag to turn the view'][d], pick: function () { var D2 = Object.assign({}, s.dims || {}); D2[id] = d; self.setState({ dims: D2, tipP: null }); } }; }) : [];
    var cam = p.view ? self._cam(id) : null, tipOn = s.tipP === id && s.tipText, sz = self._size(id);
    var nav = null; if (self._navOn(p) && L.time) { var T = self._time(), full = !!L.time.play, ev = self._navEv(id), d = s.navDraft || {}, first = lay.panels.filter(function (x) { return self._navOn(self._P(x.id)); })[0].id === id, sfx = first ? '' : '-' + id;
      nav = { id: 'timenav' + sfx, winId: 'timenav-window' + sfx, startId: 'timenav-start' + sfx, endId: 'timenav-end' + sfx, playTour: 'timenav-play' + sfx, full: full, setCanvas: self._nvRef(id), max: T.T.toFixed(3), now: T.a.toFixed(3), text: T.a.toFixed(3) + ' to ' + T.b.toFixed(3) + ' ' + (L.time.unit || 's'),
        a: d.a !== undefined ? d.a : T.a.toFixed(2), b: d.b !== undefined ? d.b : T.b.toFixed(2), unit: L.time.unit || 's', hasMsg: !!s.navMsg && full, msg: s.navMsg || '',
        playing: s.playing ? 'true' : 'false', playIcon: s.playing ? I.pause : I.play, playAria: !self._motion() ? 'Play (motion is off: step with [ and ])' : s.playing ? 'Pause' : 'Play', playToggle: function () { self._togglePlay(); }, hasSpeed: !!L.time.play, speedOpts: self._speeds().map(function (v) { return { v: String(v), label: v === 'fit' ? 'fit' : v + '\u00d7', sel: String(self._speed()) === String(v) }; }), speedSet: function (e) { var v = e.target.value; self.setState({ speed: v === 'fit' ? 'fit' : +v }); },
        down: ev.down, move: ev.move, up: ev.up, leave: ev.leave, dbl: ev.dbl, key: ev.key, typeA: ev.typeA, typeB: ev.typeB, typeKey: ev.typeKey, commitA: ev.commitA, commitB: ev.commitB }; }
    var tipX = tipOn ? Math.max(4, Math.min(sz.w - 8 - Math.min(320, 7 * String(s.tipText).length), (s.tipX0 || 0) + 10)) : 0, tipY = tipOn ? Math.max(2, (s.tipY0 || 0) - 26) : 0;
    return { cls: 'kt-panel' + (pdn && pdn.off ? ' kt-off' : ''), tipCls: 'kt-tip' + (pdn ? ' kt-tipw' : ''), id: id, domId: 'panel-' + id, tour: 'panel-' + id, headTour: 'head-' + id, title: p.title, l: Math.round(q.l), t: Math.round(q.t), w: Math.round(q.w), h: Math.round(q.h),
      hasCount: cnt !== null && cnt !== undefined, count: cnt === null || cnt === undefined ? '' : String(cnt), countTour: 'count-' + id, countTitle: 'Selected',
      hasDim: hf.dim, dims: dims, dimTour: 'dims-' + id,
      hasStatus: !!st, stTour: 'status-' + id, stAria: st ? st.word || self._stName(st.kind) : '', stOpen: pop === 'status' ? 'true' : 'false', stCol: st ? (st.off ? C.muted : self._stCol(st.kind)) : C.muted, stIcon: st ? KIT_STATES[st.kind].icon : KIT_STATES.ok.icon, stToggle: function () { self._openPop('status', id); },
      infoTour: 'info-' + id, infoAria: 'Information: ' + p.title, infoOpen: pop === 'info' ? 'true' : 'false', infoToggle: function () { self._openPop('info', id); },
      parTour: 'params-' + id, parAria: (VW ? 'Computed with: ' : 'Parameters: ') + p.title, parTitle: parIds.length ? (VW ? 'Computed with: ' : 'Parameters: ') + p.title : 'No parameter of its own: this picture is drawn from the data as loaded', parOpen: pop === 'params' ? 'true' : 'false', parDis: !parIds.length, parToggle: function () { self._openPop('params', id); },
      moreTour: 'more-' + id, moreAria: 'View options: ' + p.title, moreTitle: self._moreRows(id).length ? 'View options' : p.view ? 'The axes can be chosen once the run has drawn the view' : 'No view options', moreOpen: pop === 'more' ? 'true' : 'false', moreDis: !self._moreRows(id).length, moreToggle: function () { self._openPop('more', id); },
      expTour: 'expand-' + id, expAria: zoomed ? 'Back to the arrangement' : 'Expand', expIcon: zoomed ? I.collapse : I.expand, expToggle: function () { self.setState({ zoom: zoomed ? null : id, pop: null }); },
      setCanvas: self._cvRef(id), cvTour: 'cv-' + id, cvAria: p.title + (pdn ? ': ' + pdn.reason : ''), cursor: p.view ? (cam.dim === 3 ? 'grab' : 'move') : (p.click || p.selects ? 'pointer' : 'default'), dimOp: busy ? '0.3' : '1', ev: self._evts(id),
      busy: busy, busyTour: 'busy-' + id, setSpin: self._spRef(id), spinS: self._spinS = 44, busyCls: 'kt-busychip' + (q.h < 190 ? ' kt-busyrow' : ''),   /* the spiral and its label on one opaque chip (2026-12-02): never over the dimmed picture's text; side by side in a short panel */
      hasTip: !!tipOn, tip: tipOn ? s.tipText : '', tipX: Math.round(tipX), tipY: Math.round(tipY),
      hasReset: !!(p.view && !self._lib().V.isDefault(cam)) && !busy, resetTour: 'reset-' + id, resetView: function () { self._resetCam(id); },
      hasNav: !!nav, nav: nav || { id: '', winId: '', startId: '', endId: '', full: false, hasMsg: false },
      tools: self._toolVals(p.tools || [], id, null).slice(0, hf.tools), goOn: !!(pdn && pdn.go), goTour: 'go-settings-' + id, go: function () { self.kitSetPhase('settings', { stage: self._goStage(p.step) }); }, hasActs: self._acts(p).length > 0 && q.h >= G.actH,   /* a low panel keeps its picture: expanded, or in a taller place, it has them */ actsTour: 'acts-' + id, acts: self._actVals(p),
      hasLegend: !!p.legend || self._fieldLegend(id).length > 0, legendTour: 'legend-' + id,
      legend: legend.map(function (g) { return { notBar: true, isBar: false, hasMid: false, lo: '', mid: '', hi: '', label: '', grad1: '', grad2: '', title: kitPlain(g.name), name: g.name, segs: self._segs(g.name), color: g.color, cls: 'kt-lgi' + (g.form === 'line' ? ' kt-lgl' : g.form === 'band' ? ' kt-lgb' : ''), enter: function () { if (g.id !== undefined) self.kitHover(g.id); }, leave: function () { if (g.id !== undefined) self.kitHover(null); } }; }).concat(self._fieldLegend(id)) }; });
  this._stAll = stAll; this._busyIds = busyIds; this._pendOn = L.panels.some(function (p) { return !!p.pending; });
  var splits = lay.panels.length && !s.zoom ? lay.splits.map(function (sp) { var h = self._splitHandlers(sp), key = sp.kind + ':' + sp.i, vert = sp.orient === 'vertical';
    var aria = sp.kind === 'outer-h' ? 'Height of the centre' : sp.kind === 'outer-w' ? 'Width of the centre' : vert ? 'Resize the panels on either side' : 'Resize the panels above and below';
    return { cls: 'kt-split ' + (vert ? 'kt-v' : 'kt-h') + (s.dragKey === key ? ' kt-drag' : ''), tour: 'split-' + sp.kind + '-' + sp.i, aria: aria, orient: sp.orient, now: '50', l: Math.round(sp.l), t: Math.round(sp.t), w: Math.round(sp.w), h: Math.round(sp.h), down: h.down, move: h.move, up: h.up, dbl: h.dbl, key: h.key }; }) : [];
  // the arrangement page
  var AS = this._arrState(), A = this._ARR(AS.arr), Tr = this._tree(A, AS.sizes), mini = [], ps = s.pickSlot, ZZ = lay.zone;
  (function () { var pos = 0; Tr.root.forEach(function (rf, gi) { var q = 0; Tr.groups[gi].forEach(function (c) { var r = Tr.cols ? { l: pos, t: q, w: rf, h: c.f } : { l: q, t: pos, w: c.f, h: rf }, pid = AS.slots[c.slot], av = pid && self._avail(pid);
    mini.push({ l: (100 * r.l).toFixed(2), t: (100 * r.t).toFixed(2), w: (100 * r.w).toFixed(2), h: (100 * r.h).toFixed(2), tour: 'mini-' + c.slot, on: ps === c.slot ? 'true' : 'false', label: av ? self._P(pid).title : '+', aria: (av ? self._P(pid).title : 'Empty') + ' (' + ((A.wide_slots || []).indexOf(c.slot) >= 0 ? 'a wide place' : 'a narrow place') + '): pick it, then a panel',
      pick: function () { self.setState({ pickSlot: ps === c.slot ? null : c.slot }); } }); q += c.f; }); pos += rf; }); })();
  var arrThumbs = Object.keys(KIT_ARRS.arrangements).map(function (k) { var a = KIT_ARRS.arrangements[k], t = self._tree(a, null), cells = [], pos = 0;
    t.root.forEach(function (rf, gi) { var q = 0; t.groups[gi].forEach(function (c) { var r = t.cols ? { l: pos, t: q, w: rf, h: c.f } : { l: q, t: pos, w: c.f, h: rf }; cells.push({ l: (100 * r.l + 4).toFixed(1), t: (100 * r.t + 8).toFixed(1), w: Math.max(2, 100 * r.w - 8).toFixed(1), h: Math.max(4, 100 * r.h - 16).toFixed(1) }); q += c.f; }); pos += rf; });
    return { tour: 'thumb-' + k, title: a.title, on: k === AS.arr ? 'true' : 'false', cells: cells, pick: function () { self._pickArr(k); } }; });
  var placedIn = {}; Object.keys(AS.slots).forEach(function (k) { if (AS.slots[k]) placedIn[AS.slots[k]] = k; });
  var plist = L.panels.map(function (p) { var av = (p.min || 0) <= li, where = placedIn[p.id], wideNo = !!ps && p.shape === 'wide' && (A.wide_slots || []).indexOf(ps) < 0;
    return { tour: 'pl-' + p.id, name: p.title, where: !av ? ['Guided', 'Standard', 'Expert', 'Author'][p.min] + ' layer' : where ? 'in ' + where.replace('s', 'place ') : s.notPlaced === p.id ? 'not placed' : '', dis: !av || wideNo, title: wideNo ? 'needs a wide place' : !av ? 'From the ' + ['Guided', 'Standard', 'Expert', 'Author'][p.min] + ' layer' : where && !ps ? 'Remove it from the centre' : 'Place it', pick: function () { self._placePanel(p.id); } }; });
  var arrPresets = this._presets().map(function (p) { var on = self._curPreset() === p.id; return { tour: 'arr-preset-' + p.id, vtour: 'preset-' + p.id, title: p.title, on: on ? 'true' : 'false', pick: function () { self._applyPreset(p.id); } }; });
  // the configuration page (GD7) and the model's names (GD11)
  var M = this._model(), cfgRows = this._config().map(function (r) { var q = self._par(r.id), mk = self._mark(q, r.differs); return { tour: 'cfg-' + r.id, key: r.key, value: r.text, markVis: mk.vis, markCls: mk.cls, title: q.name + (self._stored(q) ? ': your own value' : '') + (r.differs ? ': differs from the default, ' + self._cfgValue(q, q.default) : ': the default') }; });
  var namesText = !L.model ? '' : !(M.parameters || []).length ? 'The model declares no parameter names: its parameters are shown by index.' : M.placeholder ? 'Placeholder names: the loaded model\u2019s file declares the names, symbols, units and prior ranges that replace them.' : '';
  // the layout's own page
  var lp = (L.railPages || []).filter(function (q) { return self._pageId(q) === page; })[0], lpRows = lp ? (lp.rows(this._S()) || []).map(function (r) { return { head: !!r.head, kv: !r.head, k: r.k, v: r.v === undefined ? '' : String(r.v) }; }) : [];
  // the right menu
  var probs = this._problems(), refuse = probs.filter(function (q) { return q.severity === 'refuse'; }).length, list = this._runList();
  var routes = [['local', this._routeName('local')], ['hpc', this._routeName('hpc')]].map(function (r) { var on = route === r[0]; return { tour: 'route-' + r[0], tourP: 'rp-route-' + r[0], label: r[0] === 'hpc' ? 'The cluster' : r[1], on: on ? 'true' : 'false', pick: function () { self.setState({ route: r[0], runSel: null }); } }; });
  var stop = this._refusals(probs, list).length, runDis = !!run || !list.length || stop > 0, runTitle = run ? (run.adopted && !run.canCancel ? 'A run is in progress' : run.async && !run.host ? 'A run is in progress: cancel it to start another' : 'Computing') : stop ? 'A problem prevents the run: see Problems' : !list.length ? 'Nothing to run: every chosen step is done' : route === 'hpc' ? (this._hs() && this._hs().writeJob ? 'Writes the job to run on the cluster' : 'Shows the job to run on the cluster') : 'Runs ' + list.length + (list.length > 1 ? ' steps' : ' step') + ' on this computer';
  var progPct = run ? Math.round(100 * (run.i + run.frac) / run.steps.length) : 0;
  var RS = this._runSel(), rpSteps = this._steps().map(function (st) { var on = RS.chosen[st.id], forced = RS.forced[st.id], done = self._done(st.id), stale = self._has(st.id) && self._stale(st.id), hpcOnly = st.route === 'hpc' && route === 'local', un = self._unav(st.id), fl = !run && (s.runFail || {})[st.id];
    var dependents = self._steps().filter(function (o) { return RS.chosen[o.id] && o.id !== st.id && self._needsAll(o.id).indexOf(st.id) >= 0 && !done; });
    var note = un && !done ? un : fl ? 'Failed: ' + fl.name + (fl.line ? ': ' + fl.line : '') : hpcOnly ? 'On the cluster only: needs ' + (st.needsWhat || 'the cluster') : forced ? 'Needed by \u201c' + self._step(forced).name + '\u201d' : done ? 'Done and up to date: can be skipped' : stale ? 'Out of date: run again to update' : (st.needs || []).length ? 'After ' + st.needs.map(function (n) { return '\u201c' + self._step(n).name + '\u201d'; }).join(', ') : 'Not run yet';
    var dis = !!un || hpcOnly || !!forced || dependents.length > 0 || !!run;
    var ln = st.line ? self._cb(st.line, [self._tS()], null, st.id + '.line') : null; if (typeof ln === 'string') ln = { text: ln };
    return { lineOn: !!ln, lineTour: 'step-line-' + st.id, lineText: ln ? (ln.busy ? 'Computing' : ln.text || '') : '', lineBtns: ln ? (ln.buttons || []).map(function (b, bi) { return self._btn(ln.busy ? Object.assign({}, b, { dis: true }) : b, 'step-act-' + st.id + '-' + (b.id || bi)); }) : [],
      tour: 'step-' + st.id, name: st.name, note: note, noteCls: 'kt-sts' + (fl && !(un && !done) ? ' kt-stfl' : ''), on: on ? 'true' : 'false', dis: dis, title: fl && !un ? note + (fl.what && fl.what !== fl.line ? '. ' + fl.what : '') : dependents.length ? 'Needed by \u201c' + dependents[0].name + '\u201d' : note, box: 'kt-box' + (on ? ' on' : ''), mark: on ? '\u2713' : '',
      pick: function () { var R0 = Object.assign({}, s.runSel || {}); self._steps().forEach(function (o) { if (R0[o.id] === undefined) R0[o.id] = RS.chosen[o.id]; }); R0[st.id] = !on; self.setState({ runSel: R0 }); } }; });
  var stepGroups = this._stepGroupVals(rpSteps);
  // D-243 point 1: a parameter once, under the first chosen step in run order that uses it (by its configuration key)
  var seenKey = {}, rpGroups = this._steps().filter(function (st) { return RS.chosen[st.id]; }).map(function (st) { var ids = self._stepParams(st.id).filter(function (pid) { var k = self._par(pid).key; if (seenKey[k]) return false; seenKey[k] = true; return true; }); return { tour: 'grp-' + st.id, name: st.name, rows: self._parRows(ids) }; }).filter(function (g) { return g.rows.length; });
  var rpProbs = probs.map(function (q, i) { var open = s.probOpen === q.id; return { tour: 'prob-' + q.id, open: open, exp: open ? 'true' : 'false', toggle: function () { self.setState({ probOpen: open ? null : q.id }); }, sev: kitSev(q, self._route()), sevCls: 'kt-sev ' + (q.severity === 'refuse' ? 'kt-refuse' : 'kt-advice'), name: q.name, line: q.line || '', what: q.what || '',
    hasCause: !!q.cause, cause: q.cause ? self._par(q.cause).name : '', goCause: function () { if (VW) { self.kitSetPhase('settings', { param: q.cause }); return; } self.setState({ rp: true }); self._refocus('#kt-par-' + q.cause + ' input, #kt-par-' + q.cause + ' button'); }, why: q.why || '',
    fixes: (q.fixes || []).map(function (f) { return { label: f.label, hasDo: !!f.patch, text: !f.patch, apply: function () { if (self._hs() && self._hs().setParam) { Object.keys(f.patch || {}).forEach(function (k) { self._setParam(k, f.patch[k]); }); return; } var P = Object.assign({}, s.params || {}); Object.keys(f.patch || {}).forEach(function (k) { P[k] = self._clamp(self._par(k), f.patch[k]); }); self.setState({ params: P }); } }; }) }; });
  var job = route === 'hpc' ? this._jobText() : { text: '', file: '' };
  var cardH = s.cardH || {}, lcards = (L.cards || []).map(function (c, i) { var rows = (c.rows ? self._cb(c.rows, [self._S()], [], 'card ' + c.id + '.rows') : []).map(function (r) { return r.more ? self._moreAsRow(r.more) : r; }).filter(Boolean).map(function (r, k) { return { tour: r.tour || ('card-' + c.id + '-' + k), cls: 'kt-crow' + (r.many ? ' kt-crm' : ''), isMany: !!r.many, many: r.many ? self._manyVals('card-' + c.id + '-' + (r.id || k), r) : self._noMany(), name: r.name, isPick: !!r.list && !r.many, hasPick: !!r.list && !r.many, pk: r.list && !r.many ? self._pickVals('card-' + c.id + '-' + (r.id || k), r.name, self._optsOf(r), r.value, function (v) { r.set(v); }) : self._noPick(), isBtns: !!r.buttons, btns: (r.buttons || []).map(function (b, bi) { return self._btn(b, 'cardbtn-' + c.id + '-' + (b.id || bi)); }), hasName: r.name !== undefined && r.name !== '',
      isChoice: !!r.options && !r.list && !r.many, isText: !r.options && !r.buttons, text: r.text || '',
      opts: (r.list || r.many ? [] : r.options || []).map(function (o) { var dis = typeof o.dis === 'function' ? !!o.dis() : !!o.dis; return { label: o.label, on: o.v === r.value ? 'true' : 'false', dis: dis, title: dis ? (o.title || 'Not available') : (o.title || o.label), pick: function () { if (!dis) r.set(o.v); } }; }) }; });
    var cx = self._explainId(c.explain || c.id), co = !!cx && s.exOpen === 'card:' + c.id;
    return { exOn: !!cx, exTour: 'explain-card-' + c.id, exAria: 'Explain: ' + c.title, exPressed: co, exToggle: function () { self.setState({ exOpen: co ? null : 'card:' + c.id }); }, exShow: co, exSecs: co ? self._explainSecs(cx) : [], tour: 'card-' + c.id, title: c.title, h: cardH[c.id] ? cardH[c.id] + 'px' : 'auto', rows: rows, split: self._cardSplit(c.id, 'Height of the card ' + c.title) }; });
  this._lcards = lcards;
  var vPanels = L.panels.map(function (p) { var av = (p.min || 0) <= li, on = !!placedIn[p.id] && av; return { tour: 'vp-' + p.id, name: p.title, on: on ? 'true' : 'false', dis: !av, title: av ? (on ? 'Remove it from the centre' : 'Place it in the first free place') : 'From the ' + ['Guided', 'Standard', 'Expert', 'Author'][p.min] + ' layer', box: 'kt-box' + (on ? ' on' : ''), mark: on ? '\u2713' : '', pick: function () { self._placePanel(p.id); } }; });
  var nDone = this._steps().filter(function (st) { return self._done(st.id); }).length, nStale = this._steps().filter(function (st) { return self._has(st.id) && self._stale(st.id); }).length;
  // the status bar: the same fields in the same order in every layout (GD1)
  var T = this._time(), subjO = L.topbar && L.topbar.subject ? L.topbar.subject.options.filter(function (o) { return o.id === self._subj(); })[0] : null, subj = (subjO ? [subjO.name] : []).concat((L.topbar && L.topbar.items || []).map(function (q) { return q.text; })).join(' \u00b7 ');
  var sbFields = [{ tour: 'status-subject', text: subj, cls: 'kt-mono kt-ink', title: 'What this layout works on' }];
  if (T && !inSet) sbFields.push({ tour: 'status-span', text: this._lib().D.fmtx.span(T.a, T.b, L.time.unit || 's'), cls: 'kt-mono', title: 'The time shown' });
  sbFields.push({ tour: 'status-route', text: this._routeName(route), cls: '', title: 'Where the run is performed' });
  // the run's state is the stepper's (GD7 amended): its miniature and "k of n" stand in the status bar
  if (probs.length) sbFields.push({ tour: 'status-problems', text: probs.length + (probs.length > 1 ? ' problems' : ' problem'), cls: '', title: VW ? 'Problems: see Settings' : 'Problems: see the Run card' });
  // the popover
  var pop = s.pop && this._P(s.pop.panel) && lay.panels.some(function (q) { return q.id === s.pop.panel; }) ? s.pop : null, box = pop ? this._popBox(pop.kind, pop.panel, lay) : null, pp = pop ? this._P(pop.panel) : null, stP = pop ? stAll[pop.panel] : null;
  if (pop && pop.kind === 'status' && !stP) pop = null;
  var tv = tourView(KIT_TOURS, s.tour, this._layer(), this._tourOk()), vw = typeof innerWidth === 'number' ? innerWidth : 1440, vh = typeof innerHeight === 'number' ? innerHeight : 900, ring = s.ring || { x: 0, y: 0, w: 0, h: 0 };
  var rmW = s.rmW || G.rmW;
  return Object.assign(this._stepperVals(), {
    rootCls: 'kt pal-' + this._pal() + (this._font() === 'Lora' ? ' font-lora' : '') + (this._motion() ? '' : ' kt-calm') + (VW ? ' kt-two' : ''), setRoot: function (el) { self._root = el; }, onKey: function (e) { self._onKey(e); },
    kitCommit: KIT_COMMIT, subjOn: !!(L.topbar && L.topbar.subject), subjGroups: this._subjGroups(),
    modelOn: !!(L.model && L.model.name) && !(L.topbar && L.topbar.model === false), modelName: L.model && L.model.name ? String(L.model.name).replace(/\.[A-Za-z0-9]+$/, '') : '',
    layOn: !!s.layOn, layX: kitLayoutsX(s.layX || 300, vw), layToggle: function (e) { var on = !s.layOn, bt = e && e.currentTarget && e.currentTarget.getBoundingClientRect ? e.currentTarget.getBoundingClientRect() : null; self.setState({ layOn: on, layX: bt ? Math.round(bt.left) : 300, setOn: false, pop: null }); if (on) self._refocus('#layouts-menu a'); }, layClose: function () { self.setState({ layOn: false }); self._refocus('#layouts-open'); },
    layItems: KIT_LAYOUTS.map(function (q) { var cur = self._isLayout(q); return { tour: 'layout-' + q.id, href: q.file, label: q.name, cur: cur, mark: cur ? '\u2713' : '' }; }), subjSet: function (e) { self._subjSet(e.target.value); }, subjName: L.topbar && L.topbar.subject ? L.topbar.subject.name || 'Recording' : '',
    tName: L.name, topItems: (L.topbar && L.topbar.items || []).filter(function (q) { return !(L.model && L.model.name && q.tour === 'model-name') && !(L.topbar.subject && q.tour === 'rec-name'); }).map(function (q, i) { var keep = q.keep || q.tour === 'model-name' || q.tour === 'rec-name'; return { tour: q.tour || ('top-item-' + i), text: q.text, title: (q.title ? q.title + ': ' : '') + q.text, shrink: keep ? '0.15' : '1' }; }),
    topLinks: [].map(function (q) { return { tour: q.tour || ('link-' + q.href.replace(/\.dc\.html$/, '').toLowerCase()), href: q.href, label: q.label, title: q.title || q.label }; }),
    layerName: this._layer().charAt(0).toUpperCase() + this._layer().slice(1),
    setOn: !!s.setOn, toggleSet: function () { var on = !s.setOn; self.setState({ setOn: on, layOn: false, pop: null, rp: false }); if (on) self._refocus('#settings-layer-' + self._layer()); }, setGear: function (el) { self._gear = el; },
    closeSet: function () { self.setState({ setOn: false }); self._refocus('#settings-open'); }, setKey: function (e) { self._setKey(e); },
    setLayers: setLayers, setExplainOn: this._explainOn() ? 'true' : 'false', setExplain: function () { self.setState({ explain: !self._explainOn() }); }, setExplainLabel: this._explainOn() ? 'On' : 'Off',
    setMotionOn: this._motion() ? 'true' : 'false', setMotion: function () { self.setState({ motion: !self._motion(), playing: false }); }, setMotionLabel: this._motion() ? 'On' : 'Off', setPals: setPals,
    setMain: function (el) { self._main = el; }, railAria: 'Pages of the ' + L.name + ' layout', railItems: railItems,
    sheetOn: !!page, sheetTitle: sheetTitle, sheetW: G.sheetW, closeSheet: function () { self.setState({ page: null, pickSlot: null }); self._refocus('#rail-' + page); },
    pgArrange: page === 'arrange', pgConfig: page === 'config', pgTours: page === 'tours', pgLayout: !!lp, lpTour: lp ? 'page-' + this._pageId(lp) : '', lpRows: lpRows,
    arrPresets: arrPresets, mineDis: !s.mine, mineTitle: s.mine ? 'Your arrangement, as last saved' : 'Nothing saved yet', useMine: function () { self._useMine(); }, saveMine: function () { self._saveMine(); }, saveLabel: s.savedFlash ? 'Saved' : 'Save as mine', resetArr: function () { self._resetArr(); },
    miniH: Math.round((G.sheetW - 30) * ZZ.vh / ZZ.vw), miniSlots: mini, arrThumbs: arrThumbs, plistTitle: ps ? 'Panels for ' + ps.replace('s', 'place ') : 'Panels', plist: plist,
    arrJsonOn: li >= 2, arrJson: JSON.stringify(this._arrSaved()),
    cfgPath: L.configPath, cfgSection: L.section, cfgCopy: function () { self._copy(self._configText(), 'cfgCopied'); }, cfgCopyLabel: s.cfgCopied ? 'Copied' : 'Copy', cfgRows: cfgRows, cfgNamesOn: !!namesText, cfgNames: namesText,
    tourItems: (KIT_TOURS.tours || []).map(function (t) { return { title: t.title, about: t.about || '', tour: 'tour-start-' + t.id, start: function () { if (self._vw()) self._opened = null; self.setState({ tour: { id: t.id, i: 0 }, page: null }); } }; }),
    centreCls: 'kt-centre' + ((s.ext && (s.ext.h || s.ext.w)) ? ' kt-scroll' : ''), setCentre: function (el) { self._centre = el; }, onCentreScroll: function (e) { var t = e.target; self.setState({ scrollX: t.scrollLeft, scrollY: t.scrollTop }); },
    zoneW: Math.round(lay.zone.w), zoneH: Math.round(lay.zone.h), panels: panels, splits: splits, noPanels: !panels.length, openArrange: function () { self.setState({ page: 'arrange' }); },
    rmOn: this._rmOn() && !inSet, rmFolded: this._rmFolded() && !inSet, rmW: rmW, rmMin: G.rmMin, rmMax: G.rmMax, rmAria: L.name + ' menu', rmhCls: 'kt-rmh' + (s.dragKey === 'rmw' ? ' kt-drag' : ''), rmh: this._rmHandlers(),
    rmFold: function () { self.setState({ rmFold: true }); }, rmUnfold: function () { self.setState({ rmFold: false, page: null }); },
    runCardH: cardH.run ? cardH.run + 'px' : 'auto', cs0: this._cardSplit('run', 'Height of the Run card'), lcards: lcards.filter(function (q, i) { return self._cardOn(L.cards[i]); }).map(function (q) { return self._cardSeen(q); }), viewCardH: 'auto',
    routes: routes, runDis: runDis, againDis: !!run || !this._steps().length, runAllAgain: function () { self._runAllAgain(); },
 runTitle: runTitle, cancelOn: !!(run && !run.host && (run.adopted ? run.canCancel : run.async || this._asyncOn)), cancelLineOn: !!this._cancelLine(), cancelLine: this._cancelLine(), runCancel: function () { self._runCancel(); }, runLabel: 'Run', runGo: function () { self._runGo(); }, stepsLabel: list.length ? list.length + ' of ' + this._steps().length + ' to run' : nDone === this._steps().length ? 'all ' + nDone + ' done' : 'nothing to run',
    rpOn: !!s.rp && !VW, rpToggle: function () { self.setState({ rp: !s.rp, pop: null, rmFold: false }); }, progOn: !!run, progPct: progPct, progLabel: run ? 'Computing' : '',
    probOn: probs.length > 0, probLabel: kitProblemsHead(probs, this._route()).label, probOpen: function () { self.setState({ rp: true, probOpen: probs[0].id }); self._refocus('#problems button'); },
    vPanels: vPanels, exOn: !!L.example, exName: L.example ? L.example.name : '', exOpts: L.example ? L.example.options.map(function (o) { return { tour: 'example-' + o.id, label: o.label, on: self._ex() === o.id ? 'true' : 'false', pick: function () { self.setState({ ex: o.id }); } }; }) : [],
    sbTour: !!s.tour, sbTourText: 'tutorial', sbFields: sbFields, busy: !!run, setBarSpin: this._spRef('bar'), barSpinVis: run ? 'visible' : 'hidden',
    popOn: !!(pop && box), popClose: function () { self._closePop(); }, popId: pop ? 'pop-' + pop.kind + '-' + pop.panel : '', popTour: pop ? 'pop-' + pop.kind : '', popTitle: pop ? pp.title : '', popKind: pop ? ({ info: '', params: VW ? 'computed with' : 'parameters', status: (stP && stP.word || self._stName(stP ? stP.kind : 'ok')).toLowerCase(), more: 'view' })[pop.kind] : '',
    popX: box ? box.x : 0, popY: box ? box.y : 0, popW: box ? box.w : 0, popH: box ? box.h : 0, popKey: function () {}, setPop: function (el) { self._popEl = el; if (el && el.querySelector && self._popFrom) { var f = el.querySelector('button, input'); self._popFrom = null; if (f && f.focus) f.focus(); } },
    popInfo: !!pop && pop.kind === 'info', infoParts: pop && pop.kind === 'info' ? this._infoParts(pop.panel) : [],
    popParams: !!pop && pop.kind === 'params' && !VW, popRows: pop && pop.kind === 'params' ? this._parRows(pp.params || []) : [], popResetDis: !(pop && pop.kind === 'params' && (pp.params || []).some(function (id) { return !self._eq(self._params()[id], self._par(id).default) || self._stored(self._par(id)); })), popReset: function () { self._resetParams(pp.params || []); },
    popStatus: !!pop && pop.kind === 'status', stReason: stP ? stP.reason : '', stLinkOn: !!(stP && stP.link), stLinkHref: stP && stP.link ? stP.link.href : '', stLinkLabel: stP && stP.link ? stP.link.label : '', stAvail: stP ? stP.avail : '',
    popMore: !!pop && pop.kind === 'more', moreRows: pop && pop.kind === 'more' ? this._moreRows(pop.panel) : [],
    rpX: Math.max(G.rail + 8, vw - (this._rmOn() ? rmW : G.strip) - 410), rpY: G.top + 6, rpH: vh - G.top - G.bar - 14, rpClose: function () { self.setState({ rp: false }); self._refocus('#run-open'); }, rpKey: function () {}, setRp: function (el) { self._rpEl = el; },
    routeLines: this._routeLines(),
    rpSteps: rpSteps, rpStepGroups: stepGroups.panel, cardGroupsOn: stepGroups.card.length > 0, cardGroups: stepGroups.card, rpGroups: rpGroups,
    lpops: this._lpVals(lay), lpBack: (s.lp || []).length > 0, lpCloseAll: function () { self._lpClose(0); }, rpProbOn: probs.length > 0, rpProbHead: kitProblemsHead(probs, this._route()).head, rpProbSub: kitProblemsHead(probs, this._route()).sub, rpProbs: rpProbs,
    rpLocal: route === 'local', rpLocalNote: run ? 'Computing' : list.length ? list.length + (list.length > 1 ? ' steps' : ' step') : 'Nothing to run', rpHpc: route === 'hpc',
    jobSim: !job.host, jobHost: !!job.host, jobTextOn: !job.host || !!job.text, jobCopyDis: !!job.host && !job.text, jobFolderOn: !!job.host && !!job.file, jobNote: !job.host ? '' : !job.text ? 'Run writes the job\u2019s folder in the project and shows its text here. Nothing is submitted.' : 'Copy this folder to the cluster, submit the job there, then load the results.',
    jobOldOn: !!job.old, jobFailOn: !!s.hostFail && route === 'hpc', jobFail: s.hostFail ? s.hostFail.name + (s.hostFail.line ? ': ' + s.hostFail.line : '') : '', jobLineOn: !!s.hostLine && route === 'hpc', jobLine: s.hostLine || '',
    jobText: job.text, jobFile: job.file, jobCopy: function () { self._copy(job.text, 'jobCopied'); }, jobCopyLabel: s.jobCopied ? 'Copied' : 'Copy', loadDis: !list.length || stop > 0, loadTitle: stop ? 'A problem prevents the run' : 'Load the results the job wrote', loadResults: function () { self._loadResults(); },
    ringOn: tv.on && ring.w > 0 && !ring.missing, ringX: ring.x, ringY: ring.y, ringW: ring.w, ringH: ring.h, cMissing: tv.on && !!ring.missing && this._li() >= 3, cMissingText: ring.missing ? 'This step\u2019s target \u201c' + ring.missing + '\u201d is not on the page.' : '',
    coachOn: tv.on, cTitle: tv.title, cCount: tv.count, cStepTitle: tv.stepTitle, cText: this._segs(tv.text), cWaiting: tv.waiting, cHasAction: tv.hasAction,
    cDo: function () { var st = tourStep(KIT_TOURS, s.tour), f = st && L.tourDo && L.tourDo[st.action]; if (f) f(self._kitApi(), self); }, cCanBack: tv.on && !tv.isFirst, cBack: function () { self._opened = null; self.setState({ tour: tourPrev(KIT_TOURS, s.tour) }); },
    cCanNext: tv.canNext && !tv.isLast, cNext: function () { self._opened = null; self.setState({ tour: tourNext(KIT_TOURS, s.tour) }); }, cEnd: function () { self.setState({ tour: null, ring: null }); },
    coachX: s.coach ? s.coach.x : Math.max(8, vw - 330), coachY: s.coach ? s.coach.y : G.top + 8, coachH: Math.min(300, vh - G.top - 16) }, this._viewVals(rpProbs, probs, pop)); }
// (20) a panel's head: its title keeps its first word. Where the controls leave less than that, the dimension control goes into 'more', then the panel's own tools; the
// buttons every panel has stay. {dim: the dimension control stands in the head, tools: how many tools do}
_textW(t) { var c = this._twc; if (c === undefined) { try { c = document.createElement('canvas').getContext('2d'); } catch (e) { c = null; } this._twc = c || null; } if (!c || !c.measureText) return 7.2 * t.length; var lora = this._root && this._root.classList && this._root.classList.contains('font-lora'); c.font = lora ? '600 12.5px Lora, Georgia, serif' : 'bold 12.5px Lato, system-ui, sans-serif'; var m = c.measureText(t); return m && m.width > 0 ? m.width : 7.2 * t.length; }
_headFit(pid) { var p = this._P(pid), q = this._layout().panels.filter(function (x) { return x.id === pid; })[0], nd = p.view ? (p.dims || [1, 2, 3]).length : 0, out = { dim: nd > 0, tools: this._toolVals(p.tools || [], pid, null).length }, W = p.title.split(/\s+/), word, room; if (!q || (!nd && !out.tools)) return out;
  word = Math.ceil(this._textW(W[0] + (W.length > 1 ? '\u2026' : ''))); room = function (dim, tools) { return Math.round(q.w) - 8 - 14 - 12 - 28 * (4 + (this._status(pid) ? 1 : 0) + tools) - (dim ? 28 * nd + 2 + 12 : 0); }.bind(this);
  if (out.dim && room(true, out.tools) < word) out.dim = false; while (out.tools > 0 && room(out.dim, out.tools) < word) out.tools--; return out; }
_moreRows(pid) { var p = this._P(pid), s = this._st(), self = this, S = this._S(pid), rows = [], hf = this._headFit(pid), away = this._toolVals(p.tools || [], pid, null).slice(hf.tools);
  if (p.view && !hf.dim) rows.push({ tour: 'more-' + pid + '-dims', name: 'Dimensions', opts: [1, 2, 3].filter(function (d) { return !p.dims || p.dims.indexOf(d) >= 0; }).map(function (d) { return { label: d + 'D', on: self._dim(pid) === d ? 'true' : 'false', dis: false, title: ['', 'One dimension: the distribution along an axis', 'Two dimensions: the plane', 'Three dimensions: drag to turn the view'][d], pick: function () { var D2 = Object.assign({}, self._st().dims || {}); D2[pid] = d; self.setState({ dims: D2, tipP: null }); } }; }) });
  if (away.length) rows.push({ tour: 'more-' + pid + '-tools', name: 'Tools', opts: away.map(function (t) { return { label: t.label, on: t.pressed ? 'true' : 'false', dis: false, title: t.label, pick: t.toggle }; }) });
  (p.more || []).filter(function (m) { return (m.min || 0) <= self._li(); }).forEach(function (m) { rows.push({ tour: 'more-' + pid + '-' + m.id, name: m.name, isPick: !!m.list, pk: m.list ? self._pickVals('more-' + pid + '-' + m.id, m.name, self._optsOf(m), S.view[m.id], function (v) { self.kitSetView(pid, m.id, v); }) : null, opts: m.list ? [] : self._optsOf(m).map(function (o) { var dis = !!(o.dis && self._cb(o.dis, [S], false, pid + '.more.' + m.id)); return { label: o.label, on: S.view[m.id] === o.v ? 'true' : 'false', dis: dis, title: dis ? (o.title || 'Not available') : o.label, pick: function () { if (dis) return; self.kitSetView(pid, m.id, o.v); } }; }) }); });
  var spR = p.view ? this._viewSpec(pid) : null;
  if (spR && (spR.paths || []).some(function (pa) { return pa.reveal; }) && !this._moreOpt(pid, 'reveal')) { var cur = this._lib().V.revealMode(spR.paths.filter(function (pa) { return pa.reveal; })[0], spR);
    rows.push({ tour: 'more-' + pid + '-reveal', name: 'Path while playing', opts: [['shadow', 'Shadow'], ['trail', 'Trail']].map(function (o) { return { label: o[1], on: cur === o[0] ? 'true' : 'false', dis: false, title: o[0] === 'shadow' ? 'The whole path quiet, the recent part strong' : 'The marker and a trail that fades out', pick: function () { var M = JSON.parse(JSON.stringify(self._st().more || {})); M[pid] = M[pid] || {}; M[pid].reveal = o[0]; self.setState({ more: M }); } }; }) }); }
  if (p.view && this._viewSpec(pid)) { var sp = this._viewSpec(pid), nComp = sp.comps.length, ax = this._axes(pid), dim = this._dim(pid);
    ['Horizontal axis', 'Vertical axis', 'Depth axis'].slice(0, dim === 1 ? 1 : dim).forEach(function (nm, k) { if (nComp <= dim) return;
      rows.push({ tour: 'more-' + pid + '-ax' + k, name: dim === 3 && k === 2 ? 'Up axis' : dim === 3 && k === 1 ? 'Depth axis' : nm, opts: sp.comps.map(function (c, ci) { return { label: c, on: ax[k] === ci ? 'true' : 'false', dis: false, title: c, pick: function () { var M = JSON.parse(JSON.stringify(s.more || {})); M[pid] = M[pid] || {}; var cur = self._axes(pid), j = cur.indexOf(ci); if (j >= 0 && j !== k) M[pid]['ax' + j] = cur[k]; M[pid]['ax' + k] = ci; self.setState({ more: M }); } }; }) }); }); }
  return rows.map(function (r) { return r.isPick ? Object.assign({ isChips: false }, r) : Object.assign({}, r, { isPick: false, isChips: true, pk: self._noPick() }); }); }
_copy(text, flag) { try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText(text); } catch (e) {} var self = this, p = {}; p[flag] = true; this.setState(p); this._host().timer.set(function () { var q = {}; q[flag] = false; self.setState(q); }, 1600); }
_rmHandlers() { var self = this; if (this._RMH) return this._RMH; var G = this._G();
  this._RMH = { down: function (e) { self._rmd = { x: e.clientX, w: self._st().rmW || G.rmW }; if (e.target && e.target.setPointerCapture && e.pointerId !== undefined) { try { e.target.setPointerCapture(e.pointerId); } catch (x) {} } self.setState({ dragKey: 'rmw' }); },
    move: function (e) { var d = self._rmd; if (!d) return; self.setState({ rmW: Math.max(G.rmMin, Math.min(G.rmMax, d.w - (e.clientX - d.x))), cw: null }); },
    up: function () { if (self._rmd) { self._rmd = null; self.setState({ dragKey: null }); } }, dbl: function () { self.setState({ rmW: null, cw: null }); },
    key: function (e) { var w = self._st().rmW || G.rmW; if (e.key === 'ArrowLeft') self.setState({ rmW: Math.min(G.rmMax, w + 16), cw: null }); else if (e.key === 'ArrowRight') self.setState({ rmW: Math.max(G.rmMin, w - 16), cw: null }); } }; return this._RMH; }
_cardSplit(cid, aria) { var self = this; this._CS = this._CS || {}; var s = this._st();
  if (!this._CS[cid]) this._CS[cid] = { down: function (e) { var el = e.target && e.target.previousElementSibling, h = el && el.getBoundingClientRect ? el.getBoundingClientRect().height : 200; self._csd = { cid: cid, y: e.clientY, h: (self._st().cardH || {})[cid] || h };
      if (e.target && e.target.setPointerCapture && e.pointerId !== undefined) { try { e.target.setPointerCapture(e.pointerId); } catch (x) {} } self.setState({ dragKey: 'card:' + cid }); },
    move: function (e) { var d = self._csd; if (!d || d.cid !== cid) return; var H = Object.assign({}, self._st().cardH || {}); H[cid] = Math.max(80, Math.min(900, Math.round(d.h + e.clientY - d.y))); self.setState({ cardH: H }); },
    up: function () { if (self._csd) { self._csd = null; self.setState({ dragKey: null }); } }, dbl: function () { var H = Object.assign({}, self._st().cardH || {}); delete H[cid]; self.setState({ cardH: H }); },
    key: function (e) { var H = Object.assign({}, self._st().cardH || {}), h = H[cid] || 200; if (e.key === 'ArrowUp') H[cid] = Math.max(80, h - 16); else if (e.key === 'ArrowDown') H[cid] = Math.min(900, h + 16); else return; self.setState({ cardH: H }); } };
  return Object.assign({ cls: 'kt-csplit' + (s.dragKey === 'card:' + cid ? ' kt-drag' : ''), tour: 'card-split-' + cid, aria: aria }, this._CS[cid]); }

// ------------------------------------------------------------------ added 2026-12-02 (2): a layout's tools, popovers, companions,
// step groups, tall drawn panels (contract "GD2 / GD5 extended")
_LP(id) { return (this._L().popovers || []).filter(function (q) { return q.id === id; })[0]; }
_companions(pid) { var p = this._P(pid), h = this._st().compHide || {}; return (p && p.companions || []).filter(function (id) { return !h[id]; }); }
_lpOpen(id) { var s = this._st(); return (s.lp || []).some(function (q) { return q.id === id; }) || (s.zoom && this._companions(s.zoom).indexOf(id) >= 0); }
// a tool: toggles its popover; in the expanded view, where the popover is a companion, it shows or hides the companion
_toolVals(tools, pid, fromPop) { var self = this, s = this._st(), S = this._S(pid);
  if (this._vw()) tools = tools.filter(function (t) { return !t.sets && !t.proposed; });   // (16): these stand under the picture, with their words
  return tools.slice(0, 3).map(function (t) { var open = !!t.opens && !!self._lpOpen(t.opens), pr = t.pressed ? !!self._cb(t.pressed, [S], false, 'tool ' + t.id + '.pressed') : open;
    return { tour: 'tool-' + (fromPop ? fromPop + '-' : pid + '-') + t.id, label: t.label, icon: self._icon(t.icon), pressed: pr, open: open, toggle: function () { self._toolClick(t, pid, fromPop); } }; }); }
_toolClick(t, pid, fromPop) { var s = this._st(), self = this;
  if (t.do) this._doTool(t);
  if (!t.opens) return;
  if (s.zoom === pid && (this._P(pid).companions || []).indexOf(t.opens) >= 0) { var h = Object.assign({}, s.compHide || {}); if (h[t.opens]) delete h[t.opens]; else h[t.opens] = true; this.setState({ compHide: h }); return; }
  var lp = (s.lp || []).slice(), k = lp.map(function (q) { return q.id; }).indexOf(t.opens);
  if (k >= 0) { this._lpClose(k); return; }
  if (!fromPop) lp = []; else { var j = lp.map(function (q) { return q.id; }).indexOf(fromPop); lp = lp.slice(0, j + 1); }
  lp.push({ id: t.opens, panel: pid, tool: 'tool-' + (fromPop ? fromPop + '-' : pid + '-') + t.id });
  this.setState({ lp: lp, pop: null, rp: false, setOn: false }); }
_lpClose(k) { var lp = (this._st().lp || []).slice(), f = lp[k]; this.setState({ lp: lp.slice(0, k) }); if (f) this._refocus('[data-tour="' + f.tool + '"]'); }
// placement: beside the panel it acts on, never over its picture: to its right, or to its left when there is no room;
// a popover opened from another stands beside that one, further out
_lpVals(lay) { var self = this, s = this._st(), G = this._G(), vw = typeof innerWidth === 'number' ? innerWidth : 1440, vh = typeof innerHeight === 'number' ? innerHeight : 900, out = [], boxes = [];
  var ox = G.rail + (this._page() ? G.sheetW : 0) + G.inset - (s.scrollX || 0), oy = this._top() + G.inset - (s.scrollY || 0); this._openCv = [];
  (lay.companions || []).forEach(function (c) { out.push(self._lpOne(c.id, s.zoom, { x: ox + c.x, y: oy + c.y + G.pad, w: c.w, h: c.h - 2 * G.pad }, true)); });
  (s.lp || []).forEach(function (e, i) { var P2 = self._LP(e.id), q = lay.panels.filter(function (x) { return x.id === e.panel; })[0]; if (!P2 || !q) return;
    var w = P2.width || 280, px0 = ox + q.l + G.pad, px1 = ox + q.l + q.w - G.pad, y = oy + q.t + G.pad, x, side;
    if (i === 0) { var pl0 = self._lpPlace(P2, q, lay, ox, oy, w, self._lpEst(P2, e, w), vw, vh); x = pl0.x; side = pl0.side; if (pl0.y !== undefined) y = pl0.y; }
    else { var b = boxes[i - 1]; side = b.side; x = side > 0 ? b.x + b.w + 6 : b.x - 6 - w;
      // no room further out: the other side of the panel (beyond any popover already there), never over the panel's picture
      if (x + w > vw - 8 || x < 8) { var other = boxes.filter(function (q) { return q.side === -b.side; }), edge = b.side > 0 ? (other.length ? Math.min.apply(null, other.map(function (q) { return q.x; })) : px0) : (other.length ? Math.max.apply(null, other.map(function (q) { return q.x + q.w; })) : px1);
        side = -b.side; x = side > 0 ? edge + 6 : edge - 6 - w; } x = Math.max(8, Math.min(vw - 8 - w, x)); }
    // its height, estimated from its blocks: raised so that it ends inside the window when it can
    var est = self._lpEst(P2, e, w);
    y = Math.max(self._top() + 4, Math.min(y, vh - G.bar - 8 - est)); var box = { x: Math.round(x), y: Math.round(y), w: w, h: vh - G.bar - 8 - Math.round(y), side: side, panel: e.panel }; boxes.push(box);
    out.push(self._lpOne(e.id, e.panel, box, false, i)); });
  this._lpBoxes = boxes; return out; }
_lpEst(P2, e, w) { var self = this, S2 = this._S(e.panel); return 50 + (P2.blocks || []).reduce(function (t, b) { return t + 8 + (b.kind === 'canvas' ? (b.height ? self._cb(b.height, [S2, w - 2], 200, e.id + '.height') : 200) : b.kind === 'list' ? 30 * (self._cb(b.rows, [S2], [], e.id + '.rows') || []).length : b.kind === 'actions' ? 30 : 20); }, 0); }
// a tool's popover (orchestrator, 2026-12-02): among beside-right, beside-left, below, above and over its own panel, the place
// that covers the least of the other panels and of the right menu; its own panel is the last resort before covering others;
// the layout may hint `side` ('right' | 'left' | 'below' | 'above' | 'over'), preferred among places of equal cover
_lpPlace(P2, q, lay, ox, oy, w, est, vw, vh) { var G = this._G(), s = this._st(), px0 = ox + q.l + G.pad, px1 = ox + q.l + q.w - G.pad, pt = oy + q.t + G.pad, pb = oy + q.t + q.h - G.pad, top = this._top() + 4, bot = vh - G.bar - 8;
  var h = Math.min(est, bot - top), others = lay.panels.filter(function (r) { return r.id !== q.id; }).map(function (r) { return { x: ox + r.l + G.pad, y: oy + r.t + G.pad, w: r.w - 2 * G.pad, h: r.h - 2 * G.pad }; });
  if (this._rmOn()) { var rw = s.rmW || G.rmW; others.push({ x: vw - rw, y: this._top(), w: rw, h: vh - this._top() }); }
  function cl(x) { return Math.max(8, Math.min(vw - 8 - w, x)); } function cy(y) { return Math.max(top, Math.min(y, bot - h)); }
  var C = [{ side: 'right', x: px1 + 6, y: cy(pt), ok: px1 + 6 + w <= vw - 8 }, { side: 'left', x: px0 - 6 - w, y: cy(pt), ok: px0 - 6 - w >= 8 },
    { side: 'below', x: cl(px1 - w), y: pb + 6, ok: pb + 6 + h <= bot }, { side: 'above', x: cl(px1 - w), y: pt - 6 - h, ok: pt - 6 - h >= top },
    { side: 'over', x: cl(px1 - w - 4), y: cy(pt + G.head), ok: true, own: true }];
  function cover(c) { return others.reduce(function (t, r) { var ix = Math.max(0, Math.min(c.x + w, r.x + r.w) - Math.max(c.x, r.x)), iy = Math.max(0, Math.min(c.y + h, r.y + r.h) - Math.max(c.y, r.y)); return t + ix * iy; }, 0); }
  var hint = P2.side || (P2.popover && P2.popover.side), best = null;
  C.filter(function (c) { return c.ok; }).forEach(function (c) { c.cost = cover(c); c.rank = c.cost > 0 ? 2 : c.own ? 1 : 0;
    if (!best || c.rank < best.rank || (c.rank === best.rank && (c.cost < best.cost || (c.cost === best.cost && c.side === hint && best.side !== hint)))) best = c; });
  this._lpLast = Object.assign({ all: C }, best); return { x: best.x, y: best.y, side: best.side === 'left' ? -1 : 1, place: best.side }; }
_lpOne(id, pid, box, isComp, k) { var self = this, P2 = this._LP(id), S = this._S(pid), s = this._st();
  var blocks = (P2.blocks || []).map(function (b, bi) { var key = 'pb-' + id + '-' + bi, tour = 'blk-' + id + '-' + bi;
    if (b.kind === 'canvas') { self._PI[key] = { id: key, title: P2.title, draw: b.draw, selects: b.selects !== false, click: b.click, params: [], legend: null };
      var w = box.w - 2, h = Math.round(b.height ? self._cb(b.height, [S, w], 200, id + '.height') : 200); self._lpSize = self._lpSize || {}; self._lpSize[key] = { w: w, h: h }; self._openCv.push(key);
      var tipOn = s.tipP === key && s.tipText;
      return { kind: 'canvas', isCanvas: true, isList: false, isActions: false, isText: false, tour: tour, h: h, setCanvas: self._cvRef(key), aria: P2.title, ev: self._evts(key), cvTour: 'cv-' + key,
        hasTip: !!tipOn, tip: tipOn ? s.tipText : '', tipX: tipOn ? Math.round(Math.max(2, Math.min(w - 8 - 7 * String(s.tipText).length, (s.tipX0 || 0) + 10))) : 0, tipY: tipOn ? Math.round(Math.max(2, (s.tipY0 || 0) - 26)) : 0 }; }
    var base = { kind: b.kind, isCanvas: false, isList: b.kind === 'list', isActions: b.kind === 'actions', isText: b.kind === 'text', tour: tour, h: 0, rows: [], buttons: [], text: '', hasTip: false, tip: '', tipX: 0, tipY: 0 };
    if (b.kind === 'list') base.rows = (self._cb(b.rows, [S], [], id + '.rows') || []).map(function (r, ri) { var hid = r.hoverId !== undefined ? r.hoverId : r.id;
      return { tour: 'row-' + id + '-' + r.id, color: r.color || 'transparent', name: r.name, value: r.value === undefined ? '' : String(r.value), on: s.hov === hid,
        enter: function () { self.kitHover(hid); }, leave: function () { if (self._st().hov === hid) self.kitHover(null); },
        click: function (e) { e = e || {}; if (r.onClick) r.onClick(self._kitApi(), e); else self.kitSelect(r.selectIds || [r.id], e.shiftKey ? 'add' : e.altKey ? 'remove' : 'set'); } }; });
    if (b.kind === 'actions') base.buttons = (b.buttons || []).map(function (q, qi) { var dis = !!(q.dis && self._cb(q.dis, [S], false, id + '.' + (q.id || qi) + '.dis')); return { tour: 'act-' + id + '-' + (q.id || qi), label: q.label, dis: dis, title: q.title || q.label, run: function () { if (!dis) self._doTool(q); } }; });
    if (b.kind === 'text') base.text = String(self._cb(b.text, [S], '', id + '.text'));
    return base; });
  return { domId: 'pop-' + id, tour: 'lpop-' + id, title: P2.title, x: box.x, y: box.y, w: box.w, h: box.h, isComp: isComp, cls: 'kt-pop kt-lpop' + (isComp ? ' kt-comp' : ''),
    canClose: !isComp, close: function () { self._lpClose(k || 0); }, tools: this._toolVals(P2.tools || [], pid, id), blocks: blocks }; }
// step groups in the Run card and the Run panel; a group's note (K-g), a text or a function of S0, says what the group is of
_groupNote(g) { var t = typeof g.note === 'function' ? this._cb(g.note, [this._tS()], '', 'the group ' + g.id + '\u2019s note') : g.note; return t ? String(t) : ''; }
_stepGroupVals(rpSteps) { var L = this._L(), self = this, G2 = L.stepGroups || [], byId = {}; rpSteps.forEach(function (r) { byId[r.tour.slice(5)] = r; });
  if (!G2.length) return { panel: [{ name: '', hasName: false, noteOn: false, note: '', links: [], steps: rpSteps }], card: [] };
  var panel = G2.map(function (g) { var st = self._steps().filter(function (x) { return x.group === g.id; }); return { name: g.name, hasName: true, noteOn: !!self._groupNote(g), note: self._groupNote(g), tour: 'sgroup-' + g.id, links: (g.links || []).map(function (l) { return { label: l.label, href: l.href, tour: 'sglink-' + g.id }; }), steps: st.map(function (x) { return byId[x.id]; }) }; });
  var rest = this._steps().filter(function (x) { return !G2.some(function (g) { return g.id === x.group; }); }); if (rest.length) panel.push({ name: 'Other steps', hasName: true, noteOn: false, note: '', tour: 'sgroup-other', links: [], steps: rest.map(function (x) { return byId[x.id]; }) });
  var card = G2.map(function (g) { var st = self._steps().filter(function (x) { return x.group === g.id; }), done = st.filter(function (x) { return self._done(x.id); }).length;
    return { tour: 'cgroup-' + g.id, name: g.name, text: done + ' of ' + st.length + ' done', links: (g.links || []).map(function (l) { return { label: l.label, href: l.href, tour: 'cglink-' + g.id }; }) }; });
  return { panel: panel, card: card }; }
// a drawn panel taller than its box scrolls inside itself: the drawing is offset, words outside the box are not
// drawn, a thin scrollbar of the kit stands at the right edge
_scrollMax(pid) { var p = this._P(pid), sz = this._size(pid); if (p.step && !(p.step in this._results())) return 0; return Math.max(0, Math.round(this._cb(p.contentHeight, [this._S(pid), sz.w - 8], 0, pid + '.contentHeight')) - sz.h); }
_scrollBy(pid, d) { this._scroll = this._scroll || {}; var m = this._scrollMax(pid), o = this._scroll[pid] || 0, n = Math.max(0, Math.min(m, o + d)); if (n === o) return false; this._scroll[pid] = n; this._drawPanel(pid, true); return true; }
_drawTall(pid, ctx, sz, S) { var p = this._P(pid), H = Math.max(sz.h, Math.round(this._cb(p.contentHeight, [S, sz.w - 8], sz.h, pid + '.contentHeight'))), m = H - sz.h; this._scroll = this._scroll || {}; var off = Math.max(0, Math.min(m, this._scroll[pid] || 0)); this._scroll[pid] = off;
  var ft = ctx.fillText, st = ctx.strokeText, inBox = function (y) { return y >= 12 && y <= sz.h - 12; };
  ctx.fillText = function (t, x, y) { if (inBox(y)) return ft.apply(ctx, arguments); }; ctx.strokeText = function (t, x, y) { if (inBox(y)) return st.apply(ctx, arguments); };
  ctx.save(); ctx.beginPath(); ctx.rect(0, 0, sz.w, sz.h); ctx.clip();
  var h = this._cb(p.draw, [ctx, { x: 0, y: -off, w: m > 0 ? sz.w - 8 : sz.w, h: H }, S, this._lib().D], [], pid + '.draw'); ctx.restore();
  delete ctx.fillText; delete ctx.strokeText; if (ctx.fillText !== ft) { ctx.fillText = ft; ctx.strokeText = st; }
  this._hits[pid] = (h || []).filter(function (q) { return q.y1 >= 0 && q.y0 <= sz.h; });
  if (m > 0) { var C = S.C, th = Math.max(24, sz.h * sz.h / H), ty = (sz.h - th) * off / m; ctx.save(); ctx.fillStyle = C.hair; ctx.fillRect(sz.w - 5, 2, 3, sz.h - 4); ctx.fillStyle = C.hair2; ctx.fillRect(sz.w - 5, 2 + ty * (sz.h - 4) / sz.h, 3, th - 4); ctx.restore(); }
  this._tall = this._tall || {}; this._tall[pid] = { H: H, off: off, max: m }; }
// added 2026-12-02 (2): a panel drawn from the data before any step, changed by the steps it names (`feeds`)
_statusFeeds(pid) { var p = this._P(pid), run = this._running(), R = this._results(), W = this._ranWith(), self = this, F = p.feeds.map(function (q) { return self._step(q); });
  var names = F.map(function (st) { return '\u201c' + st.name + '\u201d'; }).join(' and '), ran = p.feeds.filter(function (q) { return self._has(q); });
  var avail = !ran.length ? 'Drawn from the loaded data; the steps ' + names + ' add to it.' : ran.every(function (q) { return (W[q] || {}).route === 'hpc'; }) ? 'The data, with the cluster\u2019s results loaded.' : 'The data, with what was computed here.';
  if (run && p.feeds.some(function (q) { return run.steps.indexOf(q) >= run.i; })) return { kind: 'computing', reason: 'Computing: ' + names + '.', avail: avail };
  if (p.feeds.some(function (q) { return self._reading(q); })) return { kind: 'computing', reason: 'The saved result of ' + names + ' is being read.', avail: avail };
  if (!ran.length) return { kind: 'notrun', reason: 'The picture shows the data as loaded; the run steps ' + names + ' have not run yet.', avail: avail };
  var stale = p.feeds.filter(function (q) { return self._has(q) && self._stale(q); }); if (stale.length) { var ch = []; stale.forEach(function (q) { self._staleNames(q).forEach(function (n) { if (ch.indexOf(n) < 0) ch.push(n); }); });
    return { kind: 'stale', reason: this._staleWhy(ch, stale), avail: avail }; }
  var own = p.status ? this._cb(p.status, [this._S(pid)], null, pid + '.status') : null; if (own && (own.kind === 'flag' || own.kind === 'needs')) return { kind: own.kind, reason: own.reason, avail: avail };
  return { kind: 'ok', reason: (own && own.reason) || (ran.length < p.feeds.length ? 'Up to date; ' + p.feeds.filter(function (q) { return !self._has(q); }).map(function (q) { return '\u201c' + self._step(q).name + '\u201d'; }).join(' and ') + ' not run yet.' : 'Up to date.'), avail: avail }; }
// added 2026-12-02 (2): one view value, two places (a panel's "more" and a card); kit.setView; S.views
_moreOpt(pid, oid) { var p = this._P(pid); return p && (p.more || []).filter(function (m) { return m.id === oid; })[0]; }
_viewVal(pid, oid) { var s = this._st(), m = this._moreOpt(pid, oid); return s.more && s.more[pid] && s.more[pid][oid] !== undefined ? s.more[pid][oid] : m ? m.default : undefined; }
_views() { var out = {}, self = this; this._L().panels.forEach(function (p) { if (!(p.more || []).length) return; out[p.id] = {}; p.more.forEach(function (m) { out[p.id][m.id] = self._viewVal(p.id, m.id); }); }); return out; }
kitSetView(pid, oid, v) { var m = this._moreOpt(pid, oid); if (!m) return; var o = this._optsOf(m).filter(function (x) { return x.v === v; })[0], S = this._S(pid); if (!o || (o.dis && o.dis(S))) return;
  this.setState(function (st) { var M = JSON.parse(JSON.stringify((st || {}).more || {})); M[pid] = M[pid] || {}; M[pid][oid] = v; return { more: M }; }); }
_moreAsRow(ref) { var self = this, k = ref.split('.'), pid = k[0], oid = k[1], m = this._moreOpt(pid, oid); if (!m) return null; var S = this._S(pid);
  return { tour: 'cardmore-' + pid + '-' + oid, name: m.name, value: this._viewVal(pid, oid), list: m.list, id: oid, options: this._optsOf(m).map(function (o) { return { v: o.v, label: o.label, group: o.group, dis: function () { return typeof o.dis === 'function' ? !!o.dis(S) : !!o.dis; }, title: o.title }; }), set: function (v) { self.kitSetView(pid, oid, v); } }; }
_legendOf(pid) { var p = this._P(pid); return p.legend && !this._none(pid) && (!p.step || p.step in this._results()) ? this._cb(p.legend, [this._S(pid)], [], pid + '.legend') : []; }
// added 2026-12-02 (3): a field's scale (the ramp used, its ends, the centre of a diverging one, the label) and its contours in the legend
_fieldLegend(pid) { var self = this, p = this._P(pid); if (!p || !p.view) return []; var sp = this._viewSpec(pid); if (!sp || !sp.field) return []; var F = sp.field, C = this._C(), D = this._lib().D, div = F.ramp === 'div';
  var stops = div ? C.divStops : F.ramp === 'seq' && F.sim === false ? C.seqStops : C.simStops, mid = div ? (F.center !== undefined ? F.center : (F.lo + F.hi) / 2) : null, tk = div ? [F.lo, mid, F.hi] : [F.lo, (F.lo + F.hi) / 2, F.hi];
  function grad(a) { return 'linear-gradient(90deg, ' + a.join(', ') + ')'; } var h = Math.floor(stops.length / 2);
  var bar = { stops1: div ? stops.slice(0, h + 1) : stops, stops2: div ? stops.slice(h) : [], segs: [], notBar: false, isBar: true, hasMid: div, lo: D.fmt(F.lo, tk), mid: div ? D.fmt(mid, tk) : '', hi: D.fmt(F.hi, tk), label: F.label || F.unit || F.name || '', grad1: grad(div ? stops.slice(0, h + 1) : stops), grad2: div ? grad(stops.slice(h)) : '',
    title: (F.name || 'field') + ': ' + D.fmt(F.lo, tk) + ' to ' + D.fmt(F.hi, tk) + (F.unit ? ' ' + F.unit : ''), name: '', color: '', cls: 'kt-lgi kt-lgr', enter: function () {}, leave: function () {} };
  var out = [bar]; (F.contours || []).forEach(function (lv) { out.push({ notBar: true, isBar: false, hasMid: false, lo: '', mid: '', hi: '', label: '', grad1: '', grad2: '', title: 'contour at ' + D.fmt(lv, [0, lv]), name: 'level ' + D.fmt(lv, [0, lv]), segs: self._segs('level ' + D.fmt(lv, [0, lv])), color: C.ink, cls: 'kt-lgi kt-lgl', enter: function () {}, leave: function () {} }); });
  return out; }
// added 2026-12-02 (3): the narrowest a panel's head may be (title, count, dimension control, tools and the five buttons)
_headMin(pid) { var p = this._P(pid); return 11 + 110 + (p.count ? 70 : 0) + (p.view ? 96 : 0) + 28 * (5 + Math.min(3, (p.tools || []).length)) + 12; }
// playback speed: 'fit' plays the window in 8 s; a number k plays k seconds of the recording per second of clock
_speeds() { var T = this._L().time; return (T && T.speeds) || [0.25, 0.5, 1, 2, 4, 'fit']; }
_speed() { var T = this._L().time, v = this._st().speed; if (v === undefined || this._speeds().indexOf(v) < 0) v = T && T.speed !== undefined ? T.speed : 'fit'; return v; }
_playRate() { var w = this._time(), v = this._speed(); return v === 'fit' ? (w.b - w.a) / 8 : +v; }
// ------------------------------------------------------------------ the run stepper (GD7 amended, D-245)
// the steps it shows: during a run, the run's; otherwise the chosen steps and those of the last run (a step the user unticked is gone)
_stepperSteps() { var s = this._st(), run = this._running(), RS = this._runSel(), last = s.lastRun || [], self = this, route = this._route(), R = this._results(), W = this._ranWith(), dur = s.stepDur || {};
  var probs = this._problems().filter(function (q) { return q.severity === 'refuse'; }), G = {}; (this._L().stepGroups || []).forEach(function (g) { G[g.id] = g; });
  var ids = run ? run.steps : this._vw() ? this._steps().filter(function (st) { return route === 'hpc' || st.route !== 'hpc' || self._has(st.id); }).map(function (st) { return st.id; }) : this._steps().filter(function (st) { var ex = s.runSel && s.runSel[st.id] !== undefined; return RS.chosen[st.id] || !!self._unav(st.id) || (!ex && (last.indexOf(st.id) >= 0 || (!!self._hs() && self._has(st.id)))); }).map(function (st) { return st.id; });
  return ids.map(function (id, i) { var st = self._step(id), state, reason = '', hover = '', off = false, un = run ? '' : self._unav(id);
    if (run) state = i < run.i ? 'done' : i === run.i ? 'running' : 'waiting';
    else if (un && !self._has(id)) { state = 'blocked'; reason = un; off = true; }
    else if ((s.runFail || {})[id]) { state = 'failed'; reason = s.runFail[id].name + ': ' + s.runFail[id].line; }
    else { var pr = probs.filter(function (q) { return self._probStep(q) ? q.step === id : q.cause && self._stepParams(id).indexOf(q.cause) >= 0; })[0];
      if (pr) { state = 'blocked'; reason = pr.name + ': ' + (pr.line || ''); }
      else if (self._has(id)) state = self._stale(id) ? 'stale' : 'done'; else state = 'notrun';
      if (route === 'hpc') hover = id in R && W[id] && W[id].route === 'hpc' ? (state === 'stale' ? 'loaded back, then a parameter changed' : 'loaded back') : state === 'blocked' ? 'blocked' : self._hs() && self._hs().writeJob && !s.hostJob ? 'no job written yet' : 'job written, not submitted'; }
    var g = st.group && G[st.group];
    return { id: id, name: st.name, short: st.short, group: st.group || null, groupName: g ? g.name : st.group, groupNote: g ? self._groupNote(g) : '', off: off, links: g ? (g.links || []) : [], state: state, reason: reason, hover: hover,
      elapsed: state === 'running' && !run.host ? (run.async ? run.elapsed || 0 : run.frac * (st.ms || 1400) / 1000) : -1, duration: dur[id] !== undefined ? dur[id] : -1 }; }); }
_stepperVals() { var self = this, s = this._st(), steps = this._stepperSteps(), M = kitStepperModel(steps, { total: this._running() ? -1 : (s.lastTotal >= 0 ? s.lastTotal : -1) }), L = this._L();
  var rows = M.rows.map(function (r) { if (r.isGroup) return { isGroup: true, isStep: false, tour: 'stg-' + r.id.slice(2), name: r.name, noteOn: !!r.note, note: r.note || '', links: r.links.map(function (l) { return { label: l.label, href: l.href, tour: 'stlink-' + r.id.slice(2) }; }), cls: '', aria: '', time: '', pick: function () {} };
    return { running: r.state === 'running', notRunning: r.state !== 'running', setSpin: self._spRef('stdot-' + r.id), isGroup: false, isStep: true, tour: 'stp-' + r.id, name: r.name, links: [], cls: r.cls, aria: r.aria, time: r.time, pick: function () { self.setState({ rp: true, pop: null, rmFold: false }); self._refocus('[data-tour="step-' + r.id + '"]'); } }; });
  var job = this._route() === 'hpc' ? this._jobText() : null, h = 0; if (job) for (var i = 0; i < job.text.length; i++) h = (h * 31 + job.text.charCodeAt(i)) >>> 0;
  return { stRows: rows, stH: M.height, stLineT: M.line.top, stLineH: M.line.height, stFillT: M.fill.top, stFillH: M.fill.height, stTotalOn: !!M.total, stTotal: M.total ? 'total ' + M.total : '',
    stMini: steps.map(function (q) { return { cls: 'kt-smd kt-st-' + q.state + (q.off ? ' kt-stoff' : '') }; }), stMiniText: M.n ? M.k + ' of ' + M.n : 'Nothing chosen', stMiniTitle: steps.map(function (q) { return (q.short || q.name) + ': ' + (q.state === 'stale' && self._vw() ? 'out of date' : q.state); }).join('; '),
    jobIdOn: !!job && (!job.host || !!job.text), jobId: job && job.host ? 'job ' + (job.id || job.file.replace(/\/+$/, '').split('/').pop()) : job ? 'job ' + L.id + '-' + h.toString(16).slice(0, 6) : '', _model: M, _steps: steps }; }
_runAllAgain() { var self = this, sel = {}, local = this._route() === 'local'; this._steps().forEach(function (st) { sel[st.id] = !(local && st.route === 'hpc'); });
  var R = Object.assign({}, this._resLatest || this._st().results || {}), k = this._skey(), W = Object.assign({}, this._ranLatest || this._st().ranWith || {}); this.setState({ runSel: sel }, function () { self._runGoAll(); }); }
_runGoAll() { if (this._route() === 'hpc' && !(this._hs() && this._hs().writeJob)) { this.setState({ rp: true }); return; } var self = this, list = this._steps().filter(function (st) { return self._runSel().chosen[st.id]; }).map(function (st) { return st.id; });
  if (!list.length || this._running()) return; if (this._route() === 'hpc') { this._hostRun('write', list); return; } var steps = list.map(function (id) { var st = self._step(id); return { id: id, ms: st.ms || 1400 }; });
  this._runSubj = this._skey(); this.setState({ running: { steps: list, i: 0, frac: 0 }, pop: null, runFail: this._failKeep(list) }, function () { self._tick(steps, 0, 0); }); this._scrollRunCard(); }
// the eye goes to the stepper when Run is clicked: the Run card scrolls into view
_scrollRunCard() { if (this._root && this._root.querySelector) { var card = this._root.querySelector('[data-tour="card-run"]'); if (card && card.scrollIntoView) { try { card.scrollIntoView({ block: 'nearest' }); } catch (e) {} } } }
// ------------------------------------------------------------------ added 2026-12-02 (6): D-246 2a
// the subject chooser, grouped by the batch's label (options may name their batch; the project's batches otherwise)
_subjGroups() { var L = this._L(), sb = L.topbar && L.topbar.subject, self = this; if (!sb) return []; var byRec = {}; (KIT_PROJECT.batches || []).forEach(function (b) { b.recordings.forEach(function (r) { byRec[r.id] = b.label; }); });
  var out = [], idx = {}; sb.options.forEach(function (o) { var g = o.batch || byRec[o.id] || ''; if (!(g in idx)) { idx[g] = out.length; out.push({ label: g || 'Recordings', opts: [] }); } out[idx[g]].opts.push({ v: o.id, label: o.name, sel: self._subj() === o.id }); });
  return out; }
_isLayout(q) { var L = this._L(); return L.id === q.id || L.name === q.name || L.layout === q.id; }
// explanations (U13): an id the shared explanations hold; their sections at the current layer
// U13 (2026-12-02, (9)): a parameter or a card carries its own explanation, `explain: {plain, formal}` (formal from Standard up);
// a string names an entry of the shared explanations (explain_ids / explain_stub / texts/explain.json), which stay the source for theirs
_explainId(id) { if (!this._explainOn() || !id) return null; if (typeof id === 'object') return id.plain ? id : null; if (!KIT_EXPLAIN.params || !KIT_EXPLAIN.params[id]) return null; return id; }
_explainSecs(id) { var self = this; if (typeof id === 'object') { var li = this._li(), out = [{ head: 'What it does', segs: this._segs(id.plain) }]; if (li >= 1 && id.formal) [].concat(id.formal).forEach(function (t) { out.push({ head: 'Formally', segs: self._segs(t) }); }); return out; } var E = explainFor(KIT_EXPLAIN, id, this._layer()); return E.sections.map(function (x) { return { head: x.label, segs: self._segs(x.text) }; }); }
_kitPageKinds() { return KIT_PAGE_KINDS; }
_kitStates() { return KIT_STATES; }
// a fixed parameter (a configuration key that accepts one value): shown as plain text, never a control, never stale
_fixed(q) { if (!q) return ''; if (q.fixed) return typeof q.fixed === 'string' ? q.fixed : 'The only value the configuration accepts'; if (q.kind === 'choice' && (q.options || []).length < 2) return 'The only value the configuration accepts'; return ''; }
// ------------------------------------------------------------------ (14) 2026-12-22: what the application's pages need of the kit (K-a to K-h); each is used only by a
// layout that declares it
_btn(b, tour) { var self = this, S = b.dis && typeof b.dis === 'function' ? this._S() : null, dis = typeof b.dis === 'function' ? !!this._cb(b.dis, [S], false, tour + '.dis') : !!b.dis; return { tour: tour, label: b.label, dis: dis, title: b.title || b.label, cls: 'kt-btn kt-sm' + (b.primary ? ' kt-pri' : ''), run: function () { if (!dis) self._cb(b.do, [self._kitApi()], null, tour + '.do'); } }; }
// K-a: one choice from a long list: a button that names the current one and opens the list under it, with a search field from
// eleven entries on. options: [{v, label, group, dis, title}]; the field (or the list) keeps the focus and the arrows move a mark
_optsOf(m) { return typeof m.options === 'function' ? this._cb(m.options, [this._tS()], [], (m.id || 'choice') + '.options') || [] : m.options || []; }
_pickVals(id, name, opts, value, set) { var self = this, s = this._st(), P = s.pickOn && s.pickOn.id === id ? s.pickOn : null, cur = opts.filter(function (o) { return o.v === value; })[0], long = opts.length > 10, words = P && P.q ? P.q.toLowerCase().split(/\s+/).filter(Boolean) : [];
  function dis(o) { return typeof o.dis === 'function' ? !!self._cb(o.dis, [self._tS()], false, id + '.dis') : !!o.dis; }
  function show(p) { self.setState({ pickOn: p }); }
  function close() { show(null); self._refocus('[data-tour="pick-' + id + '"]'); }
  var found = P ? opts.filter(function (o) { var t = (o.label + ' ' + (o.group || '')).toLowerCase(); return words.every(function (w) { return t.indexOf(w) >= 0; }); }) : [], free = found.filter(function (o) { return !dis(o); }), act = P ? free.filter(function (o) { return o.v === P.at; })[0] || free.filter(function (o) { return o.v === value; })[0] || free[0] : null, rows = [], g = null;
  function take(o) { close(); if (o && o.v !== value) set(o.v); }
  found.forEach(function (o) { if (o.group && o.group !== g) rows.push({ isGroup: true, isOpt: false, label: o.group }); g = o.group || g; var i = opts.indexOf(o), d = dis(o); rows.push({ isGroup: false, isOpt: true, label: o.label, domId: 'pick-' + id + '-' + i, on: o.v === value ? 'true' : 'false', mark: o.v === value ? '\u2713' : '', dis: d, title: o.title || o.label, cls: 'kt-seti kt-po' + (o === act ? ' kt-at' : ''), take: function () { if (!d) take(o); } }); });
  return { tour: 'pick-' + id, name: name, label: cur ? cur.label : opts.length ? 'Choose' : 'None to choose from', none: !opts.length, open: !!P, exp: P ? 'true' : 'false', aria: name + ': ' + (cur ? cur.label : 'none chosen'), long: long, short: !long, listId: 'pick-' + id + '-list', q: P ? P.q || '' : '', active: act ? 'pick-' + id + '-' + opts.indexOf(act) : '', rows: rows, nothing: !!P && !found.length,
    toggle: function () { if (P) { close(); return; } show({ id: id, q: '', at: value }); self._refocus('[data-tour="pick-' + id + '-in"]'); self._pickSeen(); }, inTour: 'pick-' + id + '-in',
    type: function (e) { show({ id: id, q: e.target.value, at: null }); },
    key: function (e) { var k = e.key, i = free.indexOf(act), n = free.length, to = k === 'ArrowDown' ? (i + 1) % n : k === 'ArrowUp' ? (i - 1 + n) % n : k === 'PageDown' ? Math.min(n - 1, i + 8) : k === 'PageUp' ? Math.max(0, i - 8) : (k === 'Home' && !long) ? 0 : (k === 'End' && !long) ? n - 1 : -1;
      if (k === 'Enter') { if (act) take(act); } else if (k === 'Escape') close(); else if (to >= 0 && n) { show({ id: id, q: P ? P.q : '', at: free[to].v }); self._pickSeen(); } else return; if (e.preventDefault) e.preventDefault(); if (e.stopPropagation) e.stopPropagation(); } }; }
_pickSeen() { var self = this; this._host().timer.set(function () { var el = self._root && self._root.querySelector && self._root.querySelector('.kt-at'); if (el && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' }); }, 0); }
// the list itself: one tab stop, a listbox in which several can be chosen; the arrows move, Space or Enter turns the option on or off. A row that cannot be chosen (`dis`) keeps what it is, also under All and None
_manyVals(id, r) { var self = this, O = this._optsOf(r), sel = {}, s = this._st(), P = s.manyAt && s.manyAt.id === id ? s.manyAt.at : -1, n = 0, dom = 'many-' + id, rows = [], g = null, free = [], D, at, act;
  (r.value || []).forEach(function (v) { sel[typeof v + ':' + v] = true; }); function on(o) { return !!sel[typeof o.v + ':' + o.v]; }
  D = O.map(function (o, i) { var d = typeof o.dis === 'function' ? !!self._cb(o.dis, [self._tS()], false, id + '.dis') : !!o.dis; if (!d) free.push(i); if (on(o)) n++; return d; });
  function put(f) { r.set(O.filter(function (o, i) { return D[i] ? on(o) : f(o, i); }).map(function (o) { return o.v; })); }
  function turn(i) { self.setState({ manyAt: { id: id, at: i } }); if (!D[i]) put(function (o, k) { return k === i ? !on(o) : on(o); }); }
  function go(i) { self.setState({ manyAt: { id: id, at: i } }); self._host().timer.set(function () { var el = self._root && self._root.querySelector && self._root.querySelector('[id="' + dom + '-' + i + '"]'); if (el && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' }); }, 0); }
  at = free.indexOf(P); if (at < 0) at = Math.max(0, free.findIndex(function (i) { return on(O[i]); })); act = free.length ? free[at] : -1;
  O.forEach(function (o, i) { if (o.group && o.group !== g) rows.push({ isGroup: true, isOpt: false, label: o.group }); g = o.group || g; var c = on(o); rows.push({ isGroup: false, isOpt: true, domId: dom + '-' + i, label: o.label, note: o.note || '', on: c ? 'true' : 'false', box: 'kt-box' + (c ? ' on' : ''), mark: c ? '\u2713' : '', dis: D[i] ? 'true' : 'false', title: D[i] ? o.title || 'Not available' : o.title || o.label,
    aria: [o.label, o.group, o.note].filter(Boolean).join(', '), cls: 'kt-mnr' + (i === act ? ' at' : '') + (D[i] ? ' dis' : ''), take: function () { if (!D[i]) turn(i); } }); });
  return { tour: dom, name: r.name, aria: r.name + ', ' + n + ' of ' + O.length + ' chosen', count: n + ' of ' + O.length, text: this._manyText(r, r.value), none: !O.length, some: O.length > 0, rows: rows, boxS: '', h: 46 + Math.min(196, rows.reduce(function (a, q) { return a + (q.isGroup ? 26 : 28); }, 0)), active: act >= 0 ? dom + '-' + act : '', allTour: dom + '-all', noneTour: dom + '-none',
    allAria: 'Choose all: ' + r.name, noneAria: 'Choose none: ' + r.name, allDis: free.every(function (i) { return on(O[i]); }), noneDis: !free.some(function (i) { return on(O[i]); }), all: function () { put(function () { return true; }); }, clear: function () { put(function () { return false; }); },
    key: function (e) { var k = e.key, m = free.length, to = k === 'ArrowDown' ? Math.min(m - 1, at + 1) : k === 'ArrowUp' ? Math.max(0, at - 1) : k === 'PageDown' ? Math.min(m - 1, at + 6) : k === 'PageUp' ? Math.max(0, at - 6) : k === 'Home' ? 0 : k === 'End' ? m - 1 : -1; if (!m) return;
      if (k === ' ' || k === 'Enter') turn(act); else if (to >= 0) go(free[to]); else return; if (e.preventDefault) e.preventDefault(); if (e.stopPropagation) e.stopPropagation(); } }; }
_noMany() { return { tour: '', name: '', aria: '', count: '', text: '', none: false, some: false, rows: [], boxS: '', h: 0, active: '', allTour: '', noneTour: '', allAria: '', noneAria: '', allDis: true, noneDis: true, all: function () {}, clear: function () {}, key: function () {} }; }
_noPick() { return { tour: '', name: '', label: '', none: false, open: false, exp: 'false', aria: '', long: false, short: false, listId: '', q: '', active: '', rows: [], nothing: false, toggle: function () {}, inTour: '', type: function () {}, key: function () {} }; }
// K-c: why a step cannot run on either route: `unavailable`, a text or a function of S0 ('' when it can); a step that needs such a
// step, not done, waits for it. '' for every other step
_unav(sid, seen) { var self = this, st = this._step(sid), t; if (this._anyUn === undefined) this._anyUn = this._steps().some(function (q) { return !!q.unavailable; }); if (!this._anyUn) return ''; seen = seen || {}; if (seen[sid]) return ''; seen[sid] = true;
  t = typeof st.unavailable === 'function' ? this._cb(st.unavailable, [this._tS()], '', sid + '.unavailable') : st.unavailable; if (t) return String(t);
  (st.needs || []).some(function (n) { if (self._done(n)) return false; var w = self._unav(n, seen); if (w) t = 'Waits for \u201c' + self._step(n).name + '\u201d: ' + w; return !!w; }); return t || ''; }
// K-b: what a panel waits for: {wait, reason} (the Computing chip over the last picture) or {none, reason, link} (no picture:
// the ring with the reason under it, also for a panel the kit's view draws; the reason in the status and in the picture's name too). A step that cannot run gives its panels the second
_pend(pid) { var p = this._P(pid), t, self = this; if (!p) return null; if (p.pending) { t = this._cb(p.pending, [this._S(pid)], null, pid + '.pending'); if (t && (t.wait || t.none)) return { wait: !!t.wait, none: !t.wait, reason: String((t.wait === true ? '' : t.wait) || (t.none === true ? '' : t.none) || t.reason || ''), link: t.link || null, off: false }; }
  if (p.step && !this._has(p.step)) { t = this._unav(p.step); if (t) return { wait: false, none: true, reason: t, link: null, off: true }; }
  if (p.step && this._vw() && !this._has(p.step)) { var run = this._running(); if (!run || run.steps.indexOf(p.step) < run.i) return { wait: false, none: true, reason: this._whyNot(p.step), link: null, off: false, go: true }; }   // (16)
  return null; }
// the ring with the reason under it, in lines; false when it does not fit whole (then hovering says it)
_say(ctx, text, sz, S, base) { var C = S.C, D = this._lib().D, lh = 16, W = Math.min(420, sz.w - 32), lines = [], cur = '', all = true, low = base === undefined ? sz.h - 12 : base - 6, max = Math.floor(low / lh), rad = Math.min(18, sz.h / 5), h, y;
  ctx.save(); ctx.font = D.font(S, 12); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = C.muted;
  if (W < 90) max = 0; text.split(/\s+/).forEach(function (w) { var t = cur ? cur + ' ' + w : w; if (cur && ctx.measureText(t).width > W) { lines.push(cur); cur = w; } else cur = t; }); if (cur) lines.push(cur);
  if (lines.length > max) { all = false; lines = lines.slice(0, max); if (max) lines[max - 1] += '\u2026'; }
  h = lines.length * lh; if (!lines.length || 2 * rad + 12 + h <= low) { y = base !== undefined ? base - h - 12 - rad : lines.length ? (sz.h - h - 12) / 2 : sz.h / 2; ctx.strokeStyle = C.line; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.arc(sz.w / 2, y, rad, 0, 6.2832); ctx.stroke(); y += rad + 12; } else y = base !== undefined ? base - h : (sz.h - h) / 2;
  lines.forEach(function (t, i) { ctx.fillText(t, sz.w / 2, Math.round(y + (i + 0.5) * lh)); }); ctx.restore(); return all; }
_said(pid) { var r = (this._axRec || {})[pid]; return !!(r && r.said); }
_none(pid) { var q = this._pend(pid); return q && q.none ? q : null; }
// ------------------------------------------------------------------ the host's seam (README (13), H1 to H9). In a frame there is no host and nothing below is reached,
// except kitFigure, which only an application calls.
_hs() { return typeof KIT_HOST !== 'undefined' && KIT_HOST ? KIT_HOST : null; }
// H2: the host is told of a change and may refuse it: the value goes back to the last one it accepted and its line stands in the
// row. vals: {id: new value}. Only the LAST change of a parameter speaks: an older one refused while a newer one is on its way
// says nothing; an older one accepted after the newer was refused is the value that counts.
_hostSet(vals, call) { var self = this, B = this._hostPar = this._hostPar || {}, P = this._params(), ids = Object.keys(vals), mine = {}, pr, seen = this._phase() === 'results', n = this._hostN = (this._hostN || 0) + 1;   // a write made in Results: its refusal is said there (README (28), 33)
  ids.forEach(function (id) { var b = B[id] = B[id] || { base: P[id], tok: 0, open: 0 }; b.tok++; b.open++; b.refused = false; mine[id] = b.tok; });
  this.setState(function (s) { var E = Object.assign({}, (s || {}).numErr || {}); ids.forEach(function (id) { delete E[id]; }); return { numErr: E }; });
  function settle(f) { var back = {}, line = {};
    ids.forEach(function (id) { var b = B[id]; b.open--;
      if (!f) { b.base = vals[id]; if (b.refused) back[id] = b.base; }
      else if (b.tok === mine[id]) { b.refused = true; back[id] = b.base; if (ids.indexOf(f.id) < 0 || f.id === id) line[id] = f.line; }
      if (!b.open) delete B[id]; });
    if (Object.keys(back).length) self.setState(function (s) { s = s || {}; var P2 = Object.assign({}, s.params || {}), E = Object.assign({}, s.numErr || {}), D = Object.assign({}, s.numDraft || {});
      Object.keys(back).forEach(function (id) { P2[id] = back[id]; delete D[id]; }); Object.keys(line).forEach(function (id) { E[id] = line[id]; }); return { params: P2, numErr: E, numDraft: D }; }); }
  try { pr = Promise.resolve(call()); } catch (x) { pr = Promise.reject(x); }
  pr.then(function () { settle(null); if (self._st().refused && n > self._hostNo) self.setState({ refused: null }); }, function (x) { var o = self._failOf(x), last = ids.some(function (id) { return B[id] && B[id].tok === mine[id]; }); settle({ id: x && x.id, line: o.line || o.name }); if (seen && last) { self._hostNo = self._hostN; self.setState({ refused: { name: o.name, line: o.line || '' } }); } }); }
// H5: the cluster. kind 'write' (Run: the host writes the job's folder and gives {text, folder, id}) or 'load' (Load results: the
// host reads a folder and gives what kitPatch takes, and a `line`; null when the user chose no folder)
_jobSig(list) { return JSON.stringify([this._subj(), list, this._configText()]); }
_hostRun(kind, list) { if (this._running()) return; var self = this, H = this._hs(), ids = list.slice(), sig = this._jobSig(ids), tok = this._runTok = (this._runTok || 0) + 1, pr;
  this.setState({ running: { steps: ids, i: 0, frac: 0, async: true, host: kind, elapsed: 0, note: '' }, runFail: this._failKeep(ids), hostFail: null, hostLine: '', rp: true, pop: null });
  try { pr = Promise.resolve(kind === 'write' ? H.writeJob(ids.slice()) : H.loadResults(ids.slice())); } catch (e) { pr = Promise.reject(e); }
  pr.then(function (v) { if (tok !== self._runTok) return; var u = { running: null, runEnded: (self._st().runEnded || 0) + 1 };
      if (kind === 'write') u.hostJob = Object.assign({}, v || {}, { sig: sig });
      else if (v) { u.lastRun = ids; u.lastTotal = null; u.hostLine = v.line ? String(v.line) : ''; u.rp = !!v.line || Object.keys(v.fail || {}).some(function (id) { return !!v.fail[id]; }); self.kitPatch(v, 'hpc'); }
      self.setState(u); },
    function (e) { if (tok !== self._runTok) return; var f = self._failOf(e), F = Object.assign({}, self._st().runFail || {}); F[e && ids.indexOf(e.step) >= 0 ? e.step : ids[0]] = f;
      self.setState({ running: null, runFail: F, hostFail: f, runEnded: (self._st().runEnded || 0) + 1, lastRun: ids, lastTotal: null }); }); }
// H9: the line the card shows after Cancel, until the host takes it away (cancelLine empty, then kitPatch({})) or says that the
// job has ended (kitPatch({jobEnded: true}))
_cancelLine() { var H = this._hs(), t = H && this._st().runCancelled ? (typeof H.cancelLine === 'function' ? this._cb(function () { return H.cancelLine(); }, [], '', 'KIT_HOST.cancelLine') : H.cancelLine) : ''; return t ? String(t) : ''; }
// H8 (and H1's first state): what the host read goes into the state. o: {results: {subject: {step: value | null}}, ran: {subject:
// {step: {params, at, route, ex}}}, params: {id: value}, layer, explain, motion, pal, route, subj, time: {subject: [a, b]}, view,
// fail: {step: {name, line, what} | null}, jobEnded: true}; `_` is the subject of a layout without a chooser. Only what is named
// changes; {} draws again. A change the host makes is not told back to it (H7).
_VIEW() { return ['arr', 'slots', 'sizes', 'ext', 'preset', 'rmW', 'rmFold', 'cardH', 'dims', 'cams', 'more', 'speed', 'runSel', 'phase', 'opened']; }
_patchOf(o, s) { var self = this, u = {}, B = this._hostPar || {};
  ['layer', 'explain', 'motion', 'pal', 'route', 'subj'].forEach(function (k) { if (o[k] !== undefined) u[k] = o[k]; });
  if (o.phase !== undefined) u.phase = o.phase;
  if (o.view) this._VIEW().forEach(function (k) { if (k !== 'phase' && o.view[k] !== undefined) u[k] = o.view[k]; });
  if (o.time) u.winBy = Object.assign({}, s.winBy || {}, o.time);
  if (o.params) { u.params = Object.assign({}, s.params || {}); Object.keys(o.params).forEach(function (id) { if (B[id]) B[id].base = o.params[id]; else u.params[id] = o.params[id]; }); }   // a change the user has just made stands until the host answers it
  if (o.fail) { u.runFail = Object.assign({}, s.runFail || {}); Object.keys(o.fail).forEach(function (id) { if (o.fail[id]) u.runFail[id] = self._failOf(o.fail[id]); else delete u.runFail[id]; }); }
  if (o.jobEnded) u.runCancelled = null;
  return u; }
// the results part is made at once, not when a batched setState is applied: a step may end in between
_putResults(o, s, route) { var self = this, u = {};
  if (o.results || o.ran) { var R = Object.assign({}, this._resLatest || s.results || {}), W = Object.assign({}, this._ranLatest || s.ranWith || {});
    Object.keys(Object.assign({}, o.results, o.ran)).forEach(function (k) { var r = Object.assign({}, R[k] || {}), w = Object.assign({}, W[k] || {}), nr = (o.results || {})[k] || {}, nw = (o.ran || {})[k] || {};
      Object.keys(Object.assign({}, nr, nw)).forEach(function (id) { if (id in nr && (nr[id] === null || nr[id] === undefined)) { delete r[id]; delete w[id]; return; }
        if (id in nr) r[id] = nr[id]; var q = Object.assign({ params: {}, route: route || 'local' }, id in nr ? {} : w[id], nw[id]);
        if (q.at === undefined) q.at = (self._clock || 0) + 1; self._clock = Math.max(self._clock || 0, q.at); w[id] = q; });
      R[k] = r; W[k] = w; });
    this._resLatest = u.results = R; this._ranLatest = u.ranWith = W; }
  return u; }
kitPatch(o, route) { var self = this, Q = this._hostQuiet = this._hostQuiet || {}; o = o || {}; this._KEPT().forEach(function (k) { if (o[k] !== undefined) Q[k] = true; });
  var rs = this._putResults(o, this._st(), route), ad = this._adoptOf(o); this.setState(function (s) { var u = Object.assign(self._patchOf(o, s || {}), rs, ad); if (ad.running) { u.runFail = Object.assign({}, u.runFail || (s || {}).runFail || {}); delete u.runFail[ad.running.steps[0]]; } return u; }); }
// H10: a run this page did not start (another tab's, or this page's before a reload). o.running: {step, subject, frac, note,
// elapsed, cancel()}: shown as a run of the page's own; the same step again brings its progress (what is not named stays). It ends
// when the step's result or its failure is put in, with jobEnded, or with running: null. While another run is shown, the page's own
// or an adopted one, it waits (the last one told) and shows when that has ended. After Cancel the same run is not shown again.
_adoptKey(r) { return (r.subject === null || r.subject === undefined ? '_' : r.subject) + ' ' + r.step; }
_adoptOf(o) { var self = this, u = {}, r = o.running, run = this._st().running, own = (run && !run.adopted) || this._asyncOn;
  function over(q) { if (r === null || o.jobEnded || (o.fail && o.fail[q.step])) return true; var R = (o.results || {})[q.subject === null || q.subject === undefined ? '_' : q.subject]; return !!R && R[q.step] !== undefined && R[q.step] !== null; }
  if (this._adoptOff && over(this._adoptOff)) this._adoptOff = null;
  if (this._adoptNext && over(this._adoptNext)) this._adoptNext = null;
  if (this._adopt && over(this._adopt)) { var A = this._adopt, d = Object.assign({}, this._st().stepDur || {}); this._adopt = null; if (A.elapsed >= 0 && !(o.fail && o.fail[A.step]) && r !== null) { d[A.step] = A.elapsed; u.stepDur = d; }
    Object.assign(u, { running: null, runEnded: (this._st().runEnded || 0) + 1, lastRun: [A.step], lastTotal: null }); }
  if (r) { var k = this._adoptKey(r), same = function (q) { return !!q && self._adoptKey(q) === k; };
    if (same(this._adoptOff) || (own && run && run.steps[run.i] === r.step && this._runSubj === k.slice(0, k.length - r.step.length - 1))) return u;
    if (same(this._adopt)) { this._adopt = Object.assign({}, this._adopt, r); u.running = this._adoptRun(); }
    else if (own || this._adopt) this._adoptNext = Object.assign({}, same(this._adoptNext) ? this._adoptNext : {}, r);
    else { this._adopt = Object.assign({}, r); u.running = this._adoptRun(); } }
  return u; }
_adoptRun() { var A = this._adopt; return { steps: [A.step], i: 0, async: true, adopted: true, canCancel: typeof A.cancel === 'function', frac: Math.max(0, Math.min(1, +A.frac || 0)), note: A.note || '', elapsed: A.elapsed >= 0 ? A.elapsed : 0 }; }
_adoptWaiting() { var N = this._adoptNext; if (!N || this._running() || this._asyncOn) return; this._adoptNext = null; this.kitPatch({ running: N }); }
// H12: is the value the user's own (KIT_HOST.stored: {key: value}, the keys the project's file holds, or a list of them)
_stored(q) { var H = this._hs(), S = H && (typeof H.stored === 'function' ? this._cb(function () { return H.stored(); }, [], null, 'KIT_HOST.stored') : H.stored); return !!S && (Array.isArray(S) ? S.indexOf(q.key) >= 0 : q.key in S); }
_mark(q, differs) { var own = this._stored(q); return { vis: differs || own ? 'visible' : 'hidden', cls: 'kt-dot' + (own && !differs ? ' kt-own' : ''), title: own ? (differs ? 'Your own value: differs from the default' : 'Your own value: equal to the default') : 'Differs from the default' }; }
// H11: where the run is performed, in the host's words: KIT_HOST.routeLines {local, hpc}, each optional
_hostRoutes() { var H = this._hs(); return (H && (typeof H.routeLines === 'function' ? this._cb(function () { return H.routeLines(); }, [], null, 'KIT_HOST.routeLines') : H.routeLines)) || {}; }
// the titles of the two 'where' buttons: the host's line where it gives one (README (28), 34)
_whereTitle(r) { var t = this._hostRoutes()[r]; return t ? String(t).charAt(0).toUpperCase() + String(t).slice(1) : r === 'hpc' ? 'Write a job for the cluster' : 'Run on this computer'; }
_routeLines() { var T = this._hostRoutes();
  return [{ k: 'This computer:', v: T.local || 'the steps run in this window, on the loaded data; the results appear as each step ends.' }, { k: 'The cluster:', v: T.hpc || 'the same steps and parameters as a job for the cluster; the results appear when they are loaded back.' }]; }
// H7: what is kept between pages and saved with the project. KIT_HOST.changed(key, value) with the keys and forms of H1; the time
// window and the view 250 ms after their last change (a drag is one change)
_KEPT() { return ['layer', 'explain', 'motion', 'pal', 'route', 'subj', 'time', 'view']; }
_snap() { var s = this._st(), V = {}; this._VIEW().forEach(function (k) { if (s[k] !== undefined) V[k] = s[k]; });
  var o = { layer: this._layer(), explain: this._explainOn(), motion: this._motion(), pal: this._pal(), route: this._route(), subj: this._subj(), time: s.winBy || {}, view: V }; Object.keys(o).forEach(function (k) { o[k] = JSON.stringify(o[k]); }); return o; }
_hostTell(k) { var H = this._hs(), v = JSON.parse(this._hostSnap[k]); if (H.changed) this._cb(function (a, b) { H.changed(a, b); }, [k, v], null, 'KIT_HOST.changed'); }
_hostChanged() { var self = this, Q = this._hostQuiet || {}, S0 = this._hostSnap, S1 = this._snap(), T = this._host().timer, L = this._hostLate = this._hostLate || {}; this._hostQuiet = {}; this._hostSnap = S1; if (!S0) return;
  this._KEPT().forEach(function (k) { if (S0[k] === S1[k] || Q[k]) return; if (k !== 'time' && k !== 'view') { self._hostTell(k); return; }
    if (L[k]) T.clear(L[k]); L[k] = T.set(function () { delete L[k]; self._hostTell(k); }, 250); }); }
_hostLateFlush() { var self = this, L = this._hostLate || {}, T = this._host().timer; Object.keys(L).forEach(function (k) { T.clear(L[k]); delete L[k]; self._hostTell(k); }); }
// H6: a panel as a picture. o: {w, h (CSS px, 960 x 600), scale (2), surface (the palette's surface)} -> a canvas of w x h at the
// scale, opaque: the panel's drawing in the view the page shows it in, without selection, hover or playback, and under it its
// legend with the field's colour bar (HTML on the page, drawn here). A panel that scrolls is drawn whole: the picture is then
// taller than h. canvas.kitPicture {x, y, w, h} and canvas.kitLegend [{x, y, w, h, name}] say where the parts are (CSS px). null
// when the panel has nothing to draw (its step has not run); a drawing that fails throws. The page's own state is untouched.
kitFigure(pid, o) { o = o || {}; var self = this, p = this._P(pid); if (!p) throw new Error('No panel "' + pid + '"'); if ((p.step && !(p.step in this._results())) || this._none(pid)) return null;
  var w = Math.round(o.w || 960), h = Math.round(o.h || 600), k = o.scale || 2, D = this._lib().D, C = this._C(), errs = (this._cbErr || []).length, keep = {}, held = ['_hits', '_proj', '_axRec', '_scroll', '_tall'], out, pic;
  function mk(W, H) { var c = self._hostExtra && self._hostExtra.canvas ? self._hostExtra.canvas() : document.createElement('canvas'); c.width = Math.round(W * k); c.height = Math.round(H * k); return c; }
  function fail() { var E = self._cbErr || []; if (E.length > errs) { var m = E[errs]; E.length = errs; throw new Error('The panel "' + p.title + '" could not be drawn: ' + m); } }
  held.forEach(function (n) { keep[n] = self[n]; self[n] = Object.assign({}, keep[n] || {}); }); this._scroll[pid] = 0; this._fig = { scale: k };
  try { if (p.view && !this._viewSpec(pid)) { fail(); return null; }
    var S = this._S(pid), mx = mk(1, 1).getContext('2d'), LG = this._figLegend(mx, this._legendOf(pid), this._fieldLegend(pid), w, S), ph = Math.max(40, h - LG.h);
    if (p.contentHeight) ph = Math.max(ph, Math.round(this._cb(p.contentHeight, [S, w - 8], ph, pid + '.contentHeight')));
    pic = mk(w, ph); var c1 = pic.getContext('2d'); c1.setTransform(k, 0, 0, k, 0, 0); c1.kitAxes = []; this._paint(c1, pid, { w: w, h: ph }, S);
    fail();
    out = mk(w, ph + LG.h); var c2 = out.getContext('2d'); c2.setTransform(1, 0, 0, 1, 0, 0); c2.fillStyle = o.surface || C.surface; c2.fillRect(0, 0, out.width, out.height); c2.drawImage(pic, 0, 0);
    c2.setTransform(k, 0, 0, k, 0, 0); LG.draw(c2, ph); out.kitPicture = { x: 0, y: 0, w: w, h: ph }; out.kitLegend = LG.items.map(function (q) { return { x: q.x, y: q.y + ph, w: q.w, h: LG.row, name: q.name }; }); return out; }
  finally { this._fig = null; held.forEach(function (n) { self[n] = keep[n]; }); } }
// the legend as kit.css draws it (.kt-legend, .kt-lgi, .kt-lgr): 11.5 px, 12 px between items, a dot of 8, a line of 14 x 2.5, a
// band of 12 x 8 at 0.55, a ramp of 44 x 8 between its ends; wrapped to the picture's width; an item wider than that is set smaller
_figLegend(ctx, legend, field, w, S) { var D = this._lib().D, C = S.C, row = 19, padX = 10, W = w - 2 * padX, x = 0, y = 4, items = [];
  function wide(t, font) { ctx.font = font; return D.richWidth(ctx, t); }
  function add(q, parts) { var tot = parts.reduce(function (a, t, i) { return a + t.w + (i ? q.gap : 0); }, 0), f = Math.min(1, W / tot); q.f = f; q.parts = parts; q.w = tot * f; if (x > 0 && x + q.w > W + 0.01) { x = 0; y += row; } q.x = padX + x; q.y = y; x += q.w + 12; items.push(q); }
  var f1 = D.font(S, 11.5), f2 = D.mono(11.5);
  function plain(g, form) { var m = form === 'line' ? [14, 2.5] : form === 'band' ? [12, 8] : [8, 8]; add({ gap: 5, name: String(g.name) }, [{ mark: form === 'line' || form === 'band' ? form : 'dot', w: m[0], h: m[1], color: g.color }, { t: String(g.name), font: f1, w: wide(g.name, f1) }]); }
  legend.forEach(function (g) { plain(g, g.form); });
  field.forEach(function (g) { if (g.notBar) { plain(g, 'line'); return; } var P = [{ t: g.lo, font: f2, w: wide(g.lo, f2) }, { mark: 'ramp', w: 44, h: 8, stops: g.stops1 }];
    if (g.hasMid) P.push({ t: g.mid, font: f2, w: wide(g.mid, f2) }, { mark: 'ramp', w: 44, h: 8, stops: g.stops2 }); P.push({ t: g.hi, font: f2, w: wide(g.hi, f2) }); if (g.label) P.push({ t: g.label, font: f1, w: wide(g.label, f1), raw: true }); add({ gap: 4, name: g.title }, P); });
  return { items: items, row: row, h: items.length ? y + row + 4 : 0, draw: function (c, top) { items.forEach(function (q) { var px = 0; c.save(); c.translate(q.x, top + q.y + row / 2); c.scale(q.f, q.f); c.textBaseline = 'middle';
    q.parts.forEach(function (t) { if (t.mark) { c.save(); c.fillStyle = t.color || 'transparent'; if (t.mark === 'band') c.globalAlpha = 0.55; if (t.mark === 'ramp') { var gr = c.createLinearGradient(px, 0, px + t.w, 0); t.stops.forEach(function (v, i) { gr.addColorStop(i / Math.max(1, t.stops.length - 1), v); }); c.fillStyle = gr; }
        if (t.mark === 'dot') { c.beginPath(); c.arc(px + 4, 0, 4, 0, 6.2832); c.fill(); } else c.fillRect(px, -t.h / 2, t.w, t.h); c.restore(); }
      else { c.fillStyle = C.ink; c.font = t.font; if (t.raw) { c.textAlign = 'left'; c.fillText(t.t, px, 0); } else D.rich(c, t.t, px, 0, 'left'); } px += t.w + q.gap; }); c.restore(); }); } }; }
// ------------------------------------------------------------------ (16) 2026-12-27: two views of one layout, Settings and Results (D-327 to D-329, SPEC 106.1). Everything
// below is used only by a layout with `views`: {stages: [{id, name, steps, intro, check, next, guide}]}; without it `_vw()` is null
// and the page is the one it was.
_vw() { var V = this._L().views; return V && V.stages && V.stages.length ? V : null; }
// the view shown: the user's, the host's or the generator's; at opening the one a link asks for (`#settings`, `#results`: README (24)); else Results when a step has a result, else Settings. That is
// settled once: a run that ends, or a result that arrives, never changes the view
_phase() { if (!this._vw()) return null; var self = this, s = this._st().phase, p = this.props.phase; if (s === 'settings' || s === 'results') return s; if (p === 'settings' || p === 'results') return p;
  if (!this._phase0) { p = /^#(settings|results)$/.exec((typeof location !== 'undefined' && location && location.hash) || ''); if (p) return this._phase0 = p[1]; this._phase0 = 'settings'; if (this._steps().some(function (q) { return self._has(q.id); })) this._phase0 = 'results'; } return this._phase0; }
// kit.setPhase(p, {stage, param, preset}): in Settings to a stage or a parameter's row, which takes the focus
kitSetPhase(p, o) { var self = this, sel; if (!this._vw() || (p !== 'settings' && p !== 'results')) return; o = o || {};
  if (p === 'results' || this._phase() === 'results') this._lookAt(p === 'results' && o.preset && this._presetObj(o.preset) ? o.preset : this._curPreset());
  if (o.preset && this._presetObj(o.preset)) this._applyPreset(o.preset); this.setState({ phase: p, pop: null, barPop: null, lp: [], rp: false, tipP: null });
  if (p === 'settings') { if (o.param && this._rowsOf().at[o.param]) this._bdOpen(this._rowsOf().at[o.param], o.param); else this._bdSet({ pop: null }); }
  sel = p === 'results' ? '' : o.param ? (this._fixed(this._par(o.param)) ? '#kt-row-' + this._rowsOf().at[o.param] : '#kt-par-' + o.param) : o.stage ? '#stage-' + o.stage : ''; if (!sel) { if (o.focus !== false) this._refocus('#phase-' + p); return; }
  this._host().timer.set(function () { var r = self._root, el = r && r.querySelector ? r.querySelector(sel) : null, f; if (!el) return; if (el.scrollIntoView) { try { el.scrollIntoView({ block: o.param ? 'nearest' : 'start' }); } catch (e) {} }
    if (o.focus === false) return; f = o.param ? el.querySelector('input:not([disabled]), [aria-pressed="true"]:not([disabled])') || el.querySelector('.kt-bdgb:not([disabled])') || el.querySelector('[data-tour="i-par-' + o.param + '"]') || el : el.querySelector('h2') || el; if (f.focus) { try { f.focus({ preventScroll: true }); } catch (e) { f.focus(); } } }, 0); }
_phaseKey(e) { var k = e.key, to = k === 'Home' ? 'settings' : k === 'End' ? 'results' : k === 'ArrowRight' || k === 'ArrowDown' || k === 'ArrowLeft' || k === 'ArrowUp' ? (this._phase() === 'settings' ? 'results' : 'settings') : null; if (!to) return; this.kitSetPhase(to); if (e.preventDefault) e.preventDefault(); }
_routeName(r) { return r !== 'hpc' ? 'This computer' : 'A job for the cluster'; }
_top() { return this._G().top + (this._bar ? this._bar.h : 0); }
// ---- the stages
// a stage whose steps all need the cluster is a job, whatever is chosen for the others (block 107)
_sRoute(g) { var self = this; return this._route() === 'hpc' || g.steps.every(function (x) { return self._step(x).route === 'hpc'; }) ? 'hpc' : 'local'; }
// a step that has no result and cannot get one by a run now
_off(sid) { return !this._has(sid) && !!this._unav(sid); }
// a stage that no run fills: its first step without a result that gives a card (`step.card`), whose first button is then the stage's
_stageCard(g) { var self = this, C = (this._L().cards || []), st; if (!g.steps.every(function (x) { return self._has(x) || self._unav(x); })) return null; st = g.steps.map(function (x) { return self._step(x); }).filter(function (x) { return x.card && !self._has(x.id); })[0]; return st ? C.filter(function (c) { return c.id === st.card; })[0] || null : null; }
// computed: every step that can run where the stage runs is done; a stage none of whose steps is available counts as passed
_stageFull(g) { var self = this, here = this._sRoute(g), can = g.steps.filter(function (x) { return !self._off(x); }), run = can.filter(function (x) { return self._has(x) || !(self._step(x).route === 'hpc' && here === 'local'); }); return can.length ? run.length > 0 && run.every(this._done, this) : !this._stageCard(g); }
// a stage can run when what its steps need outside it is done (block 107b): by need, not by place
_stageNeeds(g) { var self = this, can = g.steps.filter(function (x) { return !self._off(x); }); return this._waits(g, can.length ? can : g.steps); }
// the stages whose results were looked at: {'<recording>|<stage>': the mark of those results}; computing a step of it again forgets it. Part of the view's state
_seenKey(g) { return this._skey() + '|' + g.id; }
// when a result was made [ms]: `when`, which the page writes for a run of its own, else a record's `at` where that is a time and not the order of the runs (README (28), 32)
_madeAt(w) { return w ? w.when || (w.at > 1e11 ? w.at : 0) : 0; }
// the newest result of a stage, as one number: looked at then, the stage is seen while nothing newer is there. A run of this page and its record read after a reload differ by the time the
// answer took, the record being the earlier, so the stage stays seen
_seenMark(g) { var W = this._ranWith(), self = this; return g.steps.reduce(function (a, x) { var w = W[x]; return Math.max(a, w ? self._madeAt(w) || w.at || 1 : 0); }, 0); }
_seen(g) { return !g.check || Number((this._st().opened || {})[this._seenKey(g)]) >= this._seenMark(g); }
_look(gs) { var self = this, add = {}; gs.forEach(function (g) { if (self._stageFull(g) && g.steps.some(self._has, self) && !self._seen(g)) add[self._seenKey(g)] = self._seenMark(g); }); if (Object.keys(add).length) this.setState(function (z) { return { opened: Object.assign({}, (z || {}).opened || {}, add) }; }); }
_lookAt(preset) { this._look(this._vw().stages.filter(function (g) { return g.check && g.check === preset; })); }
_stage(id) { return this._vw().stages.filter(function (g) { return g.id === id; })[0]; }
_stageOf(sid) { return this._vw().stages.filter(function (g) { return g.steps.indexOf(sid) >= 0; })[0] || null; }
// where each parameter has its row: the first step that uses it; the later ones name it. A parameter that only a panel names
// belongs to the panel's first step
_rowsOf() { if (this._ROWS) return this._ROWS; var self = this, own = {}, also = {}, at = {}, order = []; this._vw().stages.forEach(function (g) { g.steps.forEach(function (sid) { order.push(sid); own[sid] = []; also[sid] = []; }); });
  order.forEach(function (sid) { ((self._step(sid) || {}).params || []).forEach(function (p) { if (at[p]) { if (at[p] !== sid) also[sid].push(p); } else { at[p] = sid; own[sid].push(p); } }); });
  this._L().panels.forEach(function (p) { var st = self._pSteps(p).filter(function (q) { return own[q]; })[0]; if (st) (p.params || []).forEach(function (x) { if (!at[x]) { at[x] = st; own[st].push(x); } }); });
  this._ROWS = { own: own, also: also, at: at }; return this._ROWS; }
// what the host's group of these steps is of (K-g)
_stageNote(g) { var st = this._step(g.steps[0]), q = (this._L().stepGroups || []).filter(function (x) { return st && x.id === st.group; })[0]; return q ? this._groupNote(q) : ''; }
_stageParams(g) { var R = this._rowsOf(); return g.steps.reduce(function (a, sid) { return a.concat(R.own[sid] || []); }, []); }
_quote(sid) { return '\u201c' + this._step(sid).name + '\u201d'; }
// why results are out of date: the settings that changed; without one, what the host says, or which earlier part changed
_staleText(sids) { var self = this, W = this._ranWith(), ch = [], why = [], up = [];
  sids.forEach(function (q) { if (!self._stale(q)) return; self._staleParams(q).forEach(function (p) { var n = self._par(p).name; if (!self._fixed(self._par(p)) && ch.indexOf(n) < 0) ch.push(n); }); self._shownOff(q).forEach(function (x) { if (ch.indexOf(x.name) < 0) ch.push(x.name); }); });
  if (ch.length) return ch.join(', ') + ' changed since the run';
  sids.forEach(function (q) { var a = self._answer(q); if (a && self._stale(q)) a.reasons.forEach(function (t) { t = String(t).replace(/\.$/, ''); if (why.indexOf(t) < 0) why.push(t); }); if ((W[q] || {}).ex !== undefined && W[q].ex !== self._ex() && why.indexOf('the example changed') < 0) why.push('the example changed'); });
  if (why.length) return why.join('; ');
  sids.forEach(function (q) { self._needsAll(q).forEach(function (n) { if (sids.indexOf(n) >= 0 || !(self._stale(n) || !self._has(n) || (W[n] && W[q] && W[n].at > W[q].at))) return; var g = self._stageOf(n), mine = self._stageOf(q), nm = g && g !== mine ? g.name : self._quote(n), t = nm + (self._done(n) ? ' ran again after it' : ' is out of date'); if (up.indexOf(t) < 0) up.push(t); }); });
  return up.length ? up[up.length - 1] : 'an earlier step ran again'; }
_stepState(sid) { var run = this._running(), i = run ? run.steps.indexOf(sid) : -1, st = this._step(sid), f = (this._st().runFail || {})[sid], un;
  if (i >= 0 && i >= run.i) return i === run.i || run.host ? { k: 'running', t: 'Computing' } : { k: 'waiting', t: 'Waiting' };
  if (f) return { k: 'failed', t: 'Failed: ' + f.name + (f.line ? ': ' + f.line : ''), more: f.what && f.what !== f.line ? f.what : '' };
  un = this._unav(sid); if (un && !this._has(sid)) return { k: 'blocked', off: true, t: un };
  if (this._reading(sid)) return { k: 'waiting', t: 'The saved result is being read' };
  if (this._has(sid)) return this._stale(sid) ? { k: 'stale', t: 'Out of date: ' + this._staleText([sid]) } : { k: 'done', t: 'Done' };
  return { k: 'notrun', t: st.route === 'hpc' && this._route() === 'local' ? 'Not run. It runs only in a job for the cluster: needs ' + (st.needsWhat || 'the cluster') : 'Not run' }; }
_whenText(ms) { var d = new Date(ms), n = new Date(this._host().now()), two = function (x) { return (x < 10 ? '0' : '') + x; }, hm = two(d.getHours()) + ':' + two(d.getMinutes());
  return (d.toDateString() === n.toDateString() ? 'today' : d.getDate() + ' ' + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getMonth()] + (d.getFullYear() === n.getFullYear() ? '' : ' ' + d.getFullYear())) + ' at ' + hm; }
// the time of a stage's last result, short: 17:26, or 27 Dec 17:26
_stageWhen(g) { var self = this, W = this._ranWith(), t = g.steps.filter(function (x) { return self._has(x); }).reduce(function (a, x) { return Math.max(a, self._madeAt(W[x])); }, 0); return t ? this._whenText(t).replace('today at ', '').replace(' at ', ' ') : ''; }
// the earlier stages (or steps) that some steps wait for
// the words of a stage's Run button: its own (`run`, README (21)), else "Run " and its name; `runs(list)`: several in a sentence
_runWords(g) { return g.run || 'Run ' + kitLowerFirst(g.name); }
_runs(L) { return L.map(function (x, i) { var t = x.run || 'Run ' + x.name; return i ? kitLowerFirst(t) : t; }).join(', then '); }
_waits(g, sids) { var self = this, out = [], acts = [], bad = false; sids.forEach(function (sid) { self._needsAll(sid).forEach(function (n) { if (self._done(n)) return; var h = self._stageOf(n), nm; if (h === g) { if (!(self._step(n).route === 'hpc' && self._sRoute(g) === 'local') || sids.indexOf(n) >= 0) return; nm = self._quote(n); } else nm = h ? h.name : self._quote(n); if (self._has(n)) bad = true; if (out.indexOf(nm) < 0) { out.push(nm); acts.push(h && h !== g && h.run ? { run: h.run } : { name: nm }); } }); });
  return out.length ? { names: out.join(' and '), stale: bad, first: acts.some(function (x) { return x.run; }) ? this._runs(acts) : 'Run ' + out.join(' and ') } : null; }
_stageState(g) { var self = this, W = this._ranWith(), L = g.steps.map(function (sid) { return { id: sid, s: self._stepState(sid) }; }), of = function (k) { return L.filter(function (q) { return q.s.k === k; }); }, can = L.filter(function (q) { return !q.s.off; }), done = of('done'), w, last, t;
  if (of('running').length) return { k: 'computing', t: 'Computing ' + this._quote(of('running')[0].id) };
  if (of('failed').length) return { k: 'failed', t: this._quote(of('failed')[0].id) + ': ' + of('failed')[0].s.t };
  if (of('stale').length) return { k: 'stale', t: 'Out of date: ' + this._staleText(of('stale').map(function (q) { return q.id; })) };
  if (!done.length) { if (!can.length) return { k: 'off', t: L[0].s.t }; w = this._waits(g, can.map(function (q) { return q.id; })); return w ? { k: 'off', t: 'Cannot run yet: needs ' + w.names } : { k: 'notrun', t: 'Not run' }; }
  last = done.reduce(function (a, q) { var r = W[q.id] || {}; return !a || (r.at || 0) > (a.at || 0) ? r : a; }, null) || {};
  t = (last.route === 'hpc' ? 'loaded' : 'computed') + (this._madeAt(last) ? ' ' + this._whenText(this._madeAt(last)) : '') + (last.route === 'hpc' ? ', from a job on the cluster' : ', on this computer');
  if (done.length < can.length) return { k: 'part', t: done.length + ' of ' + can.length + ' steps ' + t };
  return { k: 'done', t: t.charAt(0).toUpperCase() + t.slice(1) }; }
// a stage that waits, or whose steps cannot run, is not run: the hollow mark, its reason in the tooltip; a warning is for what went wrong (block 107b)
_stageMark(k) { var C = this._C(), m = { done: 'ok', part: 'ok', computing: 'computing', failed: 'failed', stale: 'stale', off: 'notrun', notrun: 'notrun' }[k]; return { icon: KIT_STATES[m].icon, col: k === 'off' ? C.muted : k === 'part' ? C.muted : this._stCol(m) }; }
// what a stage's run performs: the ticked steps; by default those not run or out of date. A step of the same stage that a ticked
// one needs is ticked with it; a step of an earlier stage is waited for
_stagePlan(g) { var self = this, s = this._st(), here = this._sRoute(g), ch = {}, forced = {}, on;
  g.steps.forEach(function (sid) { var st = self._step(sid); on = s.runSel && s.runSel[sid] !== undefined ? s.runSel[sid] : !self._done(sid); if ((st.route === 'hpc' && here === 'local') || self._unav(sid)) on = false; ch[sid] = on; });
  g.steps.forEach(function (sid) { if (ch[sid]) self._needsAll(sid).forEach(function (n) { if (n in ch && !ch[n] && !self._done(n) && !(self._step(n).route === 'hpc' && here === 'local')) { ch[n] = true; forced[n] = sid; } }); });
  on = g.steps.filter(function (sid) { return ch[sid]; }); return { on: ch, forced: forced, list: on, wait: this._waits(g, on) }; }
_stageProbs(g, probs) { var self = this, own = this._stageParams(g), at = this._rowsOf().at; return probs.filter(function (q) { return self._probStep(q) ? g.steps.indexOf(q.step) >= 0 : q.cause && at[q.cause] ? own.indexOf(q.cause) >= 0 : true; }); }
_stageWhy(g, P, probs) { var run = this._running(); if (run) return 'A run is in progress.'; if (this._stageProbs(g, probs).some(function (q) { return q.severity === 'refuse'; })) return 'A problem prevents the run: see Problems.';
  if (!P.list.length && g.steps.every(this._off, this)) { var w = this._waits(g, g.steps); return w ? w.first + ' first.' : this._unav(g.steps[0]); }
  if (!P.list.length) return g.steps.every(this._done, this) ? 'Every step is done: nothing to run.' : 'No step is chosen.'; if (P.wait) return P.wait.stale ? 'Run ' + P.wait.names + ' again first: its results are out of date.' : P.wait.first + ' first.'; return ''; }
_runStage(id, load) { var self = this, g = this._stage(id), P = this._stagePlan(g), list = P.list, H = this._hs(), sel = Object.assign({}, this._st().runSel || {}), j, steps; if (this._stageWhy(g, P, this._problems())) return; list.forEach(function (q) { delete sel[q]; });
  if (load) { this.setState({ jobStage: id, runSel: sel }); this._loadResults(list); return; }
  if (this._sRoute(g) === 'hpc') { if (H && H.writeJob) { this.setState({ jobStage: id }); this._hostRun('write', list); return; } j = this._jobText(list); this.setState({ jobStage: id, simJob: { text: j.text, file: j.file, sig: this._jobSig(list) } }); return; }
  steps = list.map(function (q) { return { id: q, ms: self._step(q).ms || 1400 }; }); this._runSubj = this._skey(); this.setState({ running: { steps: list, i: 0, frac: 0 }, pop: null, runFail: this._failKeep(list), runSel: sel }, function () { self._tick(steps, 0, 0); });
  this._host().timer.set(function () { var el = self._root && self._root.querySelector ? self._root.querySelector('[data-tour="stage-foot-' + id + '"]') : null; if (el && el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) {} } }, 0); }   // the eye goes to the steps that run
// the time a run takes here: a step's `expected` [s] (a number, or a function of S0; null: not known), else its simulated `ms`
_stageCost(list, route) { var self = this, sum = 0, ok = list.length > 0; if (route === 'hpc') return ''; list.forEach(function (sid) { var st = self._step(sid), e = typeof st.expected === 'function' ? self._cb(st.expected, [self._tS()], null, sid + '.expected') : st.expected; if (e === undefined && !st.run) e = (st.ms || 1400) / 1000; if (e >= 0 && e !== null) sum += +e; else ok = false; }); return ok ? 'About ' + kitStepperFmt(sum) : ''; }
// ---- a parameter's full row in Settings: the controls of _parRows, with the range and the explanation written out
_rangeText(q) { if (q.kind !== 'int' && q.kind !== 'float') return ''; var self = this, D = this._lib().D, lo = this._end(q, 0), hi = this._end(q, 1), U = this._dsp(q).unit, u = U ? ' ' + D.fmtx.unit(U) : '', n = function (v) { v = self._toD(q, v); return D.fmtx.num(v, D.decimals(v)); };
  return (lo > -Infinity && hi < Infinity ? n(lo) + ' \u2013 ' + n(hi) + u : lo > -Infinity ? 'from ' + n(lo) + u + ', ' + this._openNote(q) : hi < Infinity ? 'up to ' + n(hi) + u + ', ' + this._openNote(q) : this._openNote(q)) + (q.stepOnly && q.step ? ', in steps of ' + n(q.step) : ''); }
_explainAll(q) { var self = this, x = q.explain || q.id, out = []; function add(t, quiet) { out.push({ cls: quiet ? 'kt-dp kt-exf' : 'kt-dp', segs: self._segs(t) }); }
  if (typeof x === 'object') { if (x.plain) add(x.plain); if (this._li() >= 1 && x.formal) [].concat(x.formal).forEach(function (t) { add(t, true); }); }
  else if (KIT_EXPLAIN.params && KIT_EXPLAIN.params[x]) explainFor(KIT_EXPLAIN, x, 'expert').sections.forEach(function (z, i) { if (!i || (self._li() >= 1 && z.label === 'In formulas')) add(z.text, i > 0); });
  return out; }
_setRows(ids) { var self = this, P = this._params(), run = !!this._running(); return this._parRows(ids).map(function (r, i) { var q = self._par(ids[i]), v = P[q.id], same = self._eq(v, q.default), rg = self._rangeText(q), ex = self._explainAll(q);
  return Object.assign(r, { ownOn: false, sameOn: !r.isFixed && same, changedOn: !r.isFixed && !same, rangeOn: !!rg && !r.isFixed, range: rg, exAll: ex, keyOn: self._li() >= 2, fixedOn: r.isFixed, ctlOn: !r.isFixed, backOn: !r.isFixed && (!same || self._stored(q)), backTour: 'par-default-' + q.id, backAria: 'Reset to default: ' + q.name, backDis: run, back: function () { self._resetParams([q.id]); self._refocus('#kt-par-' + q.id + ' input, #kt-par-' + q.id + ' button'); },
    idsOn: q.kind === 'ids' && (v || []).length > 0, idsText: q.kind === 'ids' ? (v || []).slice(0, 60).join(', ') + ((v || []).length > 60 ? ', \u2026' : '') : '' }); }); }
// ---- the Results view
// the first stage that has to run before a step has a result
_goStage(sid) { var self = this, st = this._vw().stages, i, need = this._needsAll(sid).concat([sid]); for (i = 0; i < st.length; i++) if (st[i].steps.some(function (q) { return need.indexOf(q) >= 0 && !self._done(q); })) return st[i].id; return (this._stageOf(sid) || st[0]).id; }
_whyNot(sid) { var self = this, f = (this._st().runFail || {})[sid], need = this._needsAll(sid).concat([sid]), g = this._stageOf(sid), names, st = this._step(sid);
  if (f) return 'Failed: ' + f.name + (f.line ? ': ' + f.line.replace(/\.$/, '') : '') + '.'; if (!g) return 'Not computed yet.';
  names = this._vw().stages.filter(function (h) { return h.steps.some(function (q) { return need.indexOf(q) >= 0 && !self._done(q); }); }).map(function (h) { return h === g && g.steps.some(function (q) { return self._has(q); }) ? { name: self._quote(sid) } : h; });
  return 'Not computed yet: ' + (st.route === 'hpc' ? self._quote(sid) + ' runs in a job for the cluster.' : names.some(function (h) { return h.run; }) ? kitLowerFirst(this._runs(names)) + ' in Settings.' : 'run ' + names.map(function (h) { return h.name; }).join(', then ') + ' in Settings.'); }
// a tool that changes a setting says so (`sets`: a parameter's id or a list): only then may its action set it, only here
_setOk(id) { if (this._phase() !== 'results' || (this._mayset && this._mayset.sets.indexOf(id) >= 0)) { if (this._mayset) { this._notes = this._notes || {}; this._notes[id] = this._mayset.then || null; } return true; } (this._cbErr = this._cbErr || []).push('setParam(' + id + ') refused: in Results a tool must declare `sets`'); return false; }
_doTool(t) { var was = this._mayset; this._mayset = { sets: [].concat(t.sets || []), then: t.then }; try { t.do(this._kitApi()); } finally { this._mayset = was; } }
_acts(p) { return this._vw() ? (p.tools || []).filter(function (t) { return t.sets || t.proposed; }) : []; }
_actVals(p) { var self = this, S = this._acts(p).length ? this._S(p.id) : null, run = !!this._running(); return this._acts(p).map(function (t) { var dis = !!t.proposed || run || !!(t.dis && self._cb(t.dis, [S], false, 'tool ' + t.id + '.dis')); return { tour: 'tool-' + p.id + '-' + t.id, label: t.label, title: t.title || t.label, dis: dis, proposed: !!t.proposed, run: function () { if (!dis) self._doTool(t); } }; }); }
// the settings that differ from those the results shown were computed with: {id: the value they were computed with}
_changed() { var self = this, W = this._ranWith(), P = this._params(), out = {}, at = {}; this._steps().forEach(function (st) { var w = W[st.id]; if (!w || !w.params || !self._has(st.id)) return; self._staleParams(st.id).forEach(function (p) { if (self._fixed(self._par(p)) || !(p in w.params) || (at[p] || 0) > (w.at || 0)) return; at[p] = w.at || 0; out[p] = w.params[p]; }); });
  Object.keys(out).forEach(function (p) { if (self._eq(out[p], P[p])) delete out[p]; }); return out; }
// a setting that does not apply under another's value (`params[].off(S0) -> null | {why, value}`, README (26)): what is printed instead of its value. `P`: the parameters it is asked
// for, those of a run for what was computed with them. The value set, the key and what is out of date are untouched
_offOf(q, P) { if (!q || !q.off) return null; var S0 = this._tS(), t; if (P) S0.params = Object.assign({}, S0.params, P); t = this._cb(q.off, [S0], null, q.id + '.off'); return t && t.value !== undefined ? { why: String(t.why || ''), value: String(t.value) } : null; }
_changeText(id, was) { var q = this._par(id), v = this._params()[id], here = this._notes && id in this._notes ? ' here' : '', add, rem; if (q.kind !== 'ids' || q.empty) return q.name + ': ' + this._fmtVal(q, was) + ' \u2192 ' + this._fmtVal(q, v);
  add = v.filter(function (x) { return was.indexOf(x) < 0; }).length; rem = was.filter(function (x) { return v.indexOf(x) < 0; }).length; return q.name + ': ' + [add ? add + ' added' : '', rem ? rem + ' removed' : ''].filter(Boolean).join(', ') + here; }
// the bar under the top bar: results older than the settings; else what to look at before the next stage
_rbar() { if (this._phase() !== 'results') return null; var no = this._st().refused; if (no) return { kind: 'no', h: 40, text: no.name + (no.line ? ': ' + no.line : ''), list: [], stage: null, back: null }; var self = this, V = this._vw().stages, old = this._steps().filter(function (q) { return self._has(q.id) && self._stale(q.id); }).map(function (q) { return q.id; }), C, ids, g, n, t, then = '';
  if (old.length) { C = this._changed(); ids = Object.keys(C); g = this._stageOf(old[0]); var X = []; old.forEach(function (q) { self._shownOff(q).forEach(function (x) { X.push(Object.assign({ sid: q }, x)); }); }); n = ids.length + X.length;
    ids.forEach(function (id) { var f = (self._notes || {})[id]; if (f && !then) then = String(typeof f === 'function' ? self._cb(f, [self._S()], '', id + '.then') : f); });
    t = n ? n + (n > 1 ? ' settings' : ' setting') + ' changed' : 'Out of date';
    return { kind: 'old', h: 40, text: t, list: (n ? ids.map(function (id) { return self._changeText(id, C[id]); }).concat(X.map(function (x) { return x.name + ': ' + x.t + ' \u2192 ' + x.now; })) : [g.name + ': ' + this._staleText(g.steps.filter(function (q) { return old.indexOf(q) >= 0; }))]).concat(then ? [then] : []), stage: g.id, back: n > 0 ? C : null, backShown: X }; }
  g = V.filter(function (q) { return q.check && q.check === self._curPreset() && q.next; })[0];
  n = g && V.slice(V.indexOf(g) + 1).filter(function (q) { return !q.steps.every(self._off, self) || self._stageCard(q); })[0];   // a stage none of whose steps is available is passed over, as by the board's button
  if (!n || this._running() || !g.steps.some(function (q) { return self._has(q); }) || n.steps.some(function (q) { return self._has(q); })) return null;
  return { kind: 'guide', h: 40, text: g.guide || 'Look at these results.', list: [], stage: n.id, back: null, next: n.name }; }
// what a panel's picture was computed with
_withRows(pid) { var self = this, p = this._P(pid), W = this._ranWith(), P = this._params(), steps = this._pSteps(p), live = !steps.length, any = false;
  var rows = (p.params || []).map(function (id) { var q = self._par(id), no, nowNo, home = self._steps().filter(function (st) { return (st.params || []).indexOf(id) >= 0; }).map(function (st) { return st.id; }), from = home.concat(steps).filter(function (s) { return self._has(s) && W[s] && W[s].params && id in W[s].params; })[0], v = from ? W[from].params[id] : P[id], off = !!from && !self._fixed(q) && !self._eq(v, P[id]); if (from) any = true; no = self._offOf(q, from ? W[from].params : null); nowNo = self._offOf(q);
    return { tour: 'with-' + id, name: q.name, val: from || live ? (no ? no.value : self._fmtVal(q, v)) : '\u2014', keyOn: self._li() >= 2, key: q.key, nowOn: off, now: 'now ' + (nowNo && !(no && no.value === nowNo.value) ? nowNo.value : self._fmtVal(q, P[id])) + ' in Settings', isFixed: !!self._fixed(q), canGo: !self._fixed(q), goTour: 'change-' + id, goAria: 'Change in Settings: ' + q.name, go: function () { self.kitSetPhase('settings', { param: id }); } }; });
  return { rows: rows, note: live ? 'Drawn from the settings as they are now.' : any ? '' : 'Not computed yet.' }; }
// ---- the values the markup reads
_viewVals(rpProbs, probs, pop) { var self = this, V = this._vw(), ph = this._phase(), s = this._st(), run = this._running(), route = this._route(), B = this._bar, C = this._C(), out, st0;
  out = { viewsOn: !!V, notViews: !V, gearLabelOn: !V, gearTitle: V ? 'Layer, explanations, motion and palette' : '', gearAria: V ? 'Layer and look of the page' : 'Settings', runCardOn: !V, withOn: !!V, inSettings: ph === 'settings', notSettings: ph !== 'settings', arrNoteOn: ph === 'settings', phases: [], rbarOn: !!B, barPopOn: false, setStages: [], withStages: [], popWith: false, csw: this._cardSplit('with', 'Height of the card Computed with'), withCardH: (s.cardH || {}).with ? s.cardH.with + 'px' : 'auto', stGoOn: false, stGo: function () {}, stGoLabel: '' };
  if (!V) return out;
  out.phases = [['settings', 'Settings', 'Choose the parameters and run'], ['results', 'Results', 'Look at what was computed']].map(function (q) { var on = ph === q[0]; return { id: 'phase-' + q[0], label: q[1], title: q[2], on: on ? 'true' : 'false', tab: on ? '0' : '-1', pick: function () { if (!on) self.kitSetPhase(q[0]); } }; }); out.phaseKey = function (e) { self._phaseKey(e); };
  if (B) Object.assign(out, { barCls: 'kt-rbar kt-rb-' + B.kind, barH: B.h, barTour: B.kind === 'no' ? 'refused-bar' : B.kind === 'old' ? 'changed-bar' : 'guide-line', barText: B.text, barInfoOn: B.list.length > 0, barInfoExp: s.barPop && B.list.length ? 'true' : 'false', barInfo: function (e) { var el = e && e.currentTarget, b = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 200, bottom: 80 }; self.setState({ barPop: s.barPop ? null : { x: b.left - 14, y: b.bottom + 8 } }); if (!s.barPop) self._refocus('[data-tour="bar-list-close"]'); }, barPopOn: !!s.barPop && B.list.length > 0, barPopStyle: s.barPop ? 'left: ' + Math.round(s.barPop.x) + 'px; top: ' + Math.round(s.barPop.y) + 'px; width: 340px' : '', barList: B.list.map(function (t) { return { t: t }; }), barPopClose: function () { self.setState({ barPop: null }); self._refocus('[data-tour="bar-info"]'); }, barGo: B.kind === 'no' ? 'Close' : B.kind === 'old' ? 'Change settings' : 'Go to ' + B.next, barGoTour: B.kind === 'no' ? 'bar-close' : B.kind === 'old' ? 'bar-change' : 'bar-next', barGoTo: function () { if (B.kind === 'no') { self.setState({ refused: null }); self._refocus('#phase-results'); return; } self.kitSetPhase('settings', { stage: B.stage }); },
    barBackOn: !!B.back, barBackDis: !!run, barBack: function () { var Q = B.back; self._notes = {}; Object.keys(Q).forEach(function (id) { self._setParam(id, Array.isArray(Q[id]) ? Q[id].slice() : Q[id]); }); (B.backShown || []).forEach(function (x) { var r = self._shownVals(x.sid)[x.key]; if (r && !self._eq(r.v, x.was)) r.set(x.was); }); self._refocus('#phase-results'); } });
  if (pop && pop.kind === 'params') { st0 = this._withRows(pop.panel); Object.assign(out, { popWith: true, withRows: st0.rows, withNoteOn: !!st0.note, withNote: st0.note }); }
  if (pop && pop.kind === 'status') { st0 = this._pSteps(this._P(pop.panel)).filter(function (q) { return !self._done(q); })[0]; if (st0 && !this._unav(st0)) Object.assign(out, { stGoOn: true, stGoLabel: 'Go to Settings', stGo: function () { self.kitSetPhase('settings', { stage: self._goStage(st0) }); } }); }
  out.withStages = V.stages.map(function (g) { var q = self._stageState(g), m = self._stageMark(q.k); return { tour: 'with-stage-' + g.id, name: g.name, text: q.t, time: self._stageWhen(g), icon: m.icon, col: m.col, goTour: 'change-settings-' + g.id, goAria: g.name + ': ' + q.t + '. Change settings', go: function () { self.kitSetPhase('settings', { stage: g.id }); } }; });
  if (ph !== 'settings') return out;
  var dur = s.stepDur || {};
  out.setStages = V.stages.map(function (g, gi) { var route = self._sRoute(g), q = self._stageState(g), P = self._stagePlan(g), why = self._stageWhy(g, P, probs), mine = self._stageProbs(g, probs), here = !!run && g.steps.indexOf(run.steps[run.i]) >= 0, jt = route === 'hpc' && s.jobStage === g.id, job = null, cost = P.list.length && !why ? self._stageCost(P.list, route) : '';
    if (jt) { job = self._hs() && self._hs().writeJob ? self._jobText(P.list) : s.simJob ? { text: s.simJob.text, file: s.simJob.file, old: s.simJob.sig !== self._jobSig(P.list) } : null; if (job && !job.text) job = null; }
    return { id: 'stage-' + g.id, tour: 'stage-' + g.id, headTour: 'stage-head-' + g.id, num: String(gi + 1), name: g.name, noteOn: !!self._stageNote(g), note: self._stageNote(g), state: q.t,
      steps: g.steps.map(function (sid) { var z = self._stepState(sid); return { tour: 'set-step-' + sid, name: self._step(sid).name, state: z.t, stateTitle: z.more || z.t }; }),
      footTour: 'stage-foot-' + g.id, probOn: mine.length > 0, probs: mine.map(function (x) { return Object.assign({}, rpProbs[probs.indexOf(x)], { sev: kitSev(x, route) }); }),
      list: g.steps.map(function (sid) { var z = self._stepState(sid), st = self._step(sid), i = run ? run.steps.indexOf(sid) : -1, on = run ? i >= 0 : P.on[sid], un = self._unav(sid), forced = run ? null : P.forced[sid], dep = run ? null : g.steps.filter(function (o) { return o !== sid && P.on[o] && !self._done(sid) && self._needsAll(o).indexOf(sid) >= 0; })[0], dis = !!run || !!un || (st.route === 'hpc' && route === 'local') || !!forced || !!dep, ln = st.line ? self._cb(st.line, [self._tS()], null, sid + '.line') : null; if (typeof ln === 'string') ln = { text: ln };
        return { tour: 'step-' + sid, name: st.name, on: on ? 'true' : 'false', dis: dis, box: 'kt-box' + (on ? ' on' : ''), mark: on ? '\u2713' : '', stCls: 'kt-sst kt-st-' + z.k + (z.off ? ' kt-stoff' : ''), running: z.k === 'running', still: z.k !== 'running', setSpin: self._spRef('stdot-' + sid), noteCls: 'kt-sts' + (z.k === 'failed' ? ' kt-stfl' : ''), note: z.t + (dep && !run ? '. Needed by ' + self._quote(dep) : ''), title: z.more || z.t, time: z.k === 'running' && !run.host ? kitStepperFmt(run.async ? run.elapsed || 0 : run.frac * (st.ms || 1400) / 1000) : (z.k === 'done' || z.k === 'stale') && dur[sid] !== undefined ? kitStepperFmt(dur[sid]) : '',
          lineOn: !!ln, lineTour: 'step-line-' + sid, lineText: ln ? (ln.busy ? 'Computing' : ln.text || '') : '', lineBtns: ln ? (ln.buttons || []).map(function (b, bi) { return self._btn(ln.busy ? Object.assign({}, b, { dis: true }) : b, 'step-act-' + sid + '-' + (b.id || bi)); }) : [],
          pick: function () { var R0 = Object.assign({}, s.runSel || {}); R0[sid] = !on; self.setState({ runSel: R0 }); } }; }),
      costOn: !!cost, cost: cost, runName: g.run || 'Run ' + g.name, goTour: 'run-' + g.id, writeTour: 'write-' + g.id, loadTour: 'load-' + g.id, dis: !!why, why: why || (route === 'hpc' ? 'Writes the job that runs these steps' : 'Runs these steps on this computer'), go: function () { self._runStage(g.id); }, load: function () { self._runStage(g.id, true); },
      cancelOn: here && !run.host && (run.adopted ? run.canCancel : true), cancelTour: 'cancel-' + g.id, cancel: function () { self._runCancel(); }, cancelLineOn: !!self._cancelLine() && g.steps.indexOf(s.runCancelled) >= 0, cancelLine: self._cancelLine(),
      progOn: here, pct: here ? Math.round(100 * (run.i + run.frac) / run.steps.length) : 0, progText: here ? 'Computing' + (run.note ? ': ' + run.note : '') : '',
      openTour: 'open-results-' + g.id, open: function () { self._look([g]); self.kitSetPhase('results', { preset: g.check || undefined }); },
      jobOn: !!job, jobTour: 'job-' + g.id, jobText: job ? job.text : '', jobFile: job ? job.file || '' : '', jobNote: self._hs() && self._hs().writeJob ? 'Copy this folder to the cluster, submit the job there, then load the results.' : 'The file it would be written to. This page submits nothing: copy the job to the cluster, submit it there, then load the results.', jobOldOn: !!job && !!job.old, jobCopy: function () { self._copy(job ? job.text : '', 'jobCopied'); }, jobCopyLabel: s.jobCopied ? 'Copied' : 'Copy',
      failOn: jt && !!s.hostFail, fail: s.hostFail ? s.hostFail.name + (s.hostFail.line ? ': ' + s.hostFail.line : '') : '', hostLineOn: jt && !!s.hostLine, hostLine: s.hostLine || '' }; });
  out.setStages.forEach(function (S, gi) { self._bdStage(V.stages[gi], gi, S, probs); S.nodeCls = 'kt-bdnd ' + S.node; });
  out.bd = this._bdVals(out.setStages, probs);
  return out; }
// ------------------------------------------------------------------ (17) 2026-12-28: the Settings view is a board (D-333, SPEC 106.4). One path: the steps of a
// stage on a line, the stage's button at its end, and on to the next stage. At rest it shows names, values, units and buttons; an explanation
// opens from an info button. State `bd`: {open: {stage: step}, par: the parameter whose suggested values show, pop: {k, id, x, y, from}}
_bd() { return this._st().bd || {}; }
_bdSet(o) { var self = this; this.setState(function (s) { var was = ((s || {}).bd || {}).open || {}, shut = o.open ? Object.keys(was).filter(function (g) { return was[g] && was[g] !== o.open[g]; }) : [], u = { bd: Object.assign({}, (s || {}).bd || {}, o) }; if (shut.length) Object.assign(u, self._rowsClean(s, shut.reduce(function (a, g) { return a.concat(self._bdOwn(was[g])); }, []))); return u; });
  // once the row has opened: its stage with its button is in the view, the row in the rows' box where there is one (20), and the setting it opened on in the step
  if (o.open && this._bdTo) { var to = this._bdTo; this._bdTo = null; this._host().timer.set(function () { var r = self._root, el = r && r.querySelector ? r.querySelector('#stage-' + to[0]) : null, bx, st, t; if (!el || (self._bd().open || {})[to[0]] !== to[1]) return; if (el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) {} }
    bx = el.querySelector('.kt-bdrs.box'); st = bx && bx.querySelector('[data-step="' + to[1] + '"]'); if (st) { t = st.offsetTop; if (t < bx.scrollTop + 12 || t + st.offsetHeight > bx.scrollTop + bx.clientHeight - 12) bx.scrollTop = t - 12; } }, 250); }
  if (o.par) this._host().timer.set(function () { var el = self._bd().par === o.par && self._root && self._root.querySelector ? self._root.querySelector('#kt-par-' + o.par) : null; if (el && el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) {} } }, 260);
  if (this._st().tour) this._host().timer.set(function () { self._ringUpdate(); }, 320); }   // a tour's highlight, once the row has opened
_bdOwn(sid) { var self = this; return (this._rowsOf().own[sid] || []).filter(function (p) { return !self._fixed(self._par(p)); }); }
_bdOpen(sid, par) { var g = this._stageOf(sid), o = Object.assign({}, this._bd().open || {}); if (g) o[g.id] = this._bdOwn(sid).length || this._step(sid).card || this._step(sid).shows ? sid : o[g.id]; if (g && o[g.id] === sid) this._bdTo = [g.id, sid]; this._bdSet({ open: o, par: par || null, pop: null }); }
_bdToggle(sid) { var g = this._stageOf(sid), o = Object.assign({}, this._bd().open || {}); o[g.id] = o[g.id] === sid ? null : sid; if (o[g.id]) this._bdTo = [g.id, sid]; this._bdSet({ open: o, par: null }); }
// the arrows between the rows: up and down in a lane, left and right to the same place in the next lane
_bdKey(e, gi, i) { var V = this._vw().stages, k = e.key, to = null, h; if (k === 'ArrowDown') to = V[gi].steps[i + 1]; else if (k === 'ArrowUp') to = V[gi].steps[i - 1]; else if (k === 'ArrowRight' || k === 'ArrowLeft') { h = V[gi + (k === 'ArrowRight' ? 1 : -1)]; to = h ? h.steps[Math.min(i, h.steps.length - 1)] : null; } else return;
  if (to) this._refocus('#kt-row-' + to); if (e.preventDefault) e.preventDefault(); }
// Escape: the popover, then the open step; true when it was used
_bdEsc(e) { if (this._phase() !== 'settings') return false; if (this._bd().pop) { this._bdClose(); return true; } if (this._bdEsc0) { this._bdEsc0 = false; return true; }
  var t = e.target, el = t && t.closest ? t.closest('[data-step]') : null, sid = el ? el.getAttribute('data-step') : null, g = sid ? this._stageOf(sid) : null; if (!g || (this._bd().open || {})[g.id] !== sid) return false; this._bdToggle(sid); this._refocus('#kt-row-' + sid); return true; }
// one popover, beside the button that opens it and inside the window
_bdPop(k, id, at, from) { this._bdSet({ pop: { k: k, id: id, x: at.x, y: at.y, mid: !!at.mid, from: from } }); this._refocus('.kt-bdpp button'); }
_bdClose() { var p = this._bd().pop; this._bdSet({ pop: null }); if (p) this._refocus('[data-tour="' + p.from + '"]'); }
_bdOpener(k, id, from) { var self = this, P = this._bd().pop, on = !!P && P.from === from; return { tour: from, exp: on ? 'true' : 'false', open: function (e) { if (on) { self._bdClose(); return; } var el = e && e.currentTarget, b = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 300, bottom: 220 }; self._bdPop(k, id, { x: b.left - 14, y: b.bottom + 8 }, from); } }; }
_bdName(q) { return q.short || q.name.replace(/\s*\([^)]*\)$/, ''); }
_bdNone(q, v) { return (/\(0: none\)$/.test(q.name) && v === 0) || (q.none_at !== undefined && q.none_at !== null && v === q.none_at); }
_bdText(q, v) { var u = this._dsp(q).unit; return this._bdNone(q, v) ? this._noneWord(q) : q.kind === 'ids' && !(v || []).length ? q.empty || 'none' : (q.kind === 'int' || q.kind === 'float') && !this._optLabel(q, v) ? this._numText(q, v) + (u ? ' ' + this._lib().D.fmtx.unit(u) : '') : this._fmtVal(q, v); }
_optLabel(q, v) { var self = this, o = q.kind === 'choice' ? (q.options || []).filter(function (x) { return self._eq(x.v, v); })[0] : null; return o ? o.label : ''; }
// a parameter's row in the open step
_bdRow(id, probs) { var self = this, q = this._par(id), r = this._setRows([id])[0], v = this._params()[id], num = r.isNum && !q.list, lo = num ? this._end(q, 0) : 0, hi = num ? this._end(q, 1) : 0, run = !!this._running(), O = num ? (q.options || []).map(function (o) { return o.v; }) : [], typed = (this._st().numDraft || {})[id] !== undefined, none = !typed && this._bdNone(q, v), txt = none ? this._noneWord(q) : String(r.numText), u = this._dsp(q).unit, I = this._bdOpener('par', id, 'i-par-' + id), no = this._offOf(q), lane = this._bdView(0).w, uw = u ? 5 + 6.6 * this._lib().D.fmtx.unit(u).length : 0, X = probs.filter(function (x) { return x.cause === id; })[0];
  function to(d) { var x = O.filter(function (o) { return d > 0 ? o > v : o < v; }), n = x.length ? (d > 0 ? Math.min.apply(null, x) : Math.max.apply(null, x)) : self._clamp(q, +(v + d * (q.step || (q.kind === 'int' ? 1 : (hi - lo) / 100 || 0.1))).toPrecision(12)); self._setParam(id, n); }
  // the suggested values open under the setting that has the focus: a press moves nothing until the pointer is up, so that it lands where it aimed
  function at() { if (self._bd().par === id) return; if (self._bdHeld && self._host().now() - self._bdHeld < 1000) { self._bdNext = id; return; } self._bdSet({ par: id }); }
  return Object.assign(r, { label: this._bdName(q), unit: u ? this._lib().D.fmtx.unit(u) : '', unitOn: !!u && !none, stepper: r.isNum || r.isNumChips, dotCls: 'kt-bdd' + (r.changedOn ? ' on' : ''), inf: I, infAria: 'About ' + q.name, numShow: txt, numAria: r.numAria || q.name, numW: 'width: ' + (Math.max(2, txt.length) + 1) + 'ch', pick: function (e) { at(); if (e && e.target && e.target.select) e.target.select(); },
    numKey: function (e) { if (e.key === 'Escape' && (typed || r.hasErr)) self._bdEsc0 = true; r.onNumKey(e); }, plus: function () { to(1); }, minus: function () { to(-1); }, plusTour: 'plus-' + id, minusTour: 'minus-' + id, plusDis: run || !num || v >= hi, minusDis: run || !num || v <= lo, plusAria: q.name + ': higher', minusAria: q.name + ': lower',
    sug: r.opts.map(function (o, i) { return Object.assign({}, o, { label: self._bdNone(q, (q.options || [])[i].v) ? self._noneWord(q) : o.label, tour: 'opt-' + id + '-' + i }); }), sugOn: !r.isChoice && r.opts.length > 0, sugAria: q.name + ': suggested values', idsVal: (v || []).length ? this._fmtVal(q, v) : q.empty || 'none', idsSome: r.isIds && (v || []).length > 0, clearAria: 'Clear: ' + q.name,
    probOn: !!X, prob: X ? X.name : '', probCls: 'kt-bde' + (X && X.severity === 'refuse' ? ' hard' : ''), probTour: 'cause-' + id, probGo: function () { self._bdPop('probs', self._stageOf(self._rowsOf().at[id]).id, { x: 0, y: 0, mid: true }, 'cause-' + id); },
    focus: at, rowCls: 'kt-bdpar' + (this._bd().par === id && !no ? ' at' : '') + ((r.isNum || r.isNumChips) && !no && (lane <= 440 ? 90 : 7 * this._bdName(q).length + 34) + 46 + 56 + Math.max(92, 8.5 * (Math.max(2, txt.length) + 1) + 6 + uw) > lane - 84 || r.isChoice && !no && (q.options || []).reduce(function (b, o) { return b + 24 + 7 * String(o.label).length; }, 0) + 7 * this._bdName(q).length + 40 > lane - 80 ? ' long' : ''), offOn: !!no, offVal: no ? no.value : '', offWhy: no ? no.why : '' },
    no ? { stepper: false, isChoice: false, isBool: false, isIds: false, sugOn: false, hasErr: false, plusDis: true, minusDis: true } : {}); }
// a step's values in one line; in the accent those that differ from their defaults or from the values of the last run
_bdBrief(sid) { var self = this, st = this._step(sid), P = this._params(), own = this._bdOwn(sid).map(function (p) { return self._par(p); }), old = this._has(sid) ? this._staleParams(sid) : [], off = function (q) { return !self._eq(P[q.id], q.default) || old.indexOf(q.id) >= 0; };
  var X = st.shows ? this._shownVals(sid) : {}, Xo = this._shownOff(sid).map(function (x) { return x.key; }), B = st.brief ? this._cb(st.brief, [P], [], sid + '.brief') || [] : Object.keys(X).map(function (k) { return { t: X[k].t, on: Xo.indexOf(k) >= 0 }; }).concat(own).slice(0, 3).map(function (q) { return q.t !== undefined ? q : { t: (self._offOf(q) || {}).value || self._bdText(q, P[q.id]), ids: [q.id] }; }), seen = B.reduce(function (a, b) { return a.concat(b.ids || []); }, []), more = own.filter(function (q) { return off(q) && seen.indexOf(q.id) < 0; });
  if (more.length) B = B.concat([{ t: '+' + more.length, ids: more.map(function (q) { return q.id; }) }]); return B.map(function (b) { return { t: b.t, cls: b.on || (b.ids || []).some(function (i) { return off(self._par(i)); }) ? 'on' : '' }; }); }
// the one main button of the page, the next thing to do: {stage, do: 'run', 'open' or 'cancel'}. A stage out of date; a stage that failed or whose job is written; the results of the
// stage computed last, until they were looked at; the first stage not computed that can run
_bdNextDo() { var self = this, all = this._vw().stages, run = this._running(), s = this._st(), V, old, left, full, at = function (g) { return g.steps.reduce(function (a, x) { return Math.max(a, (self._ranWith()[x] || {}).at || 0); }, 0); }, g, last;
  if (run) return { stage: (all.filter(function (q) { return q.steps.indexOf(run.steps[run.i]) >= 0; })[0] || all[0]).id, do: 'cancel' };
  V = all.filter(function (q) { return !q.steps.every(self._off, self) || self._stageCard(q); }); if (!V.length) V = all;
  old = V.filter(function (q) { return q.steps.some(function (x) { return self._has(x) && self._stale(x); }); })[0]; if (old) return { stage: old.id, do: 'run' };
  full = V.filter(function (q) { return self._stageFull(q) && !self._stagePlan(q).list.length; }); left = V.filter(function (q) { return full.indexOf(q) < 0; }); last = full.reduce(function (a, q) { return !a || at(q) >= at(a) ? q : a; }, null); if (!left.length) { if (last && !this._seen(last)) return { stage: last.id, do: 'open' }; V = V.filter(function (q) { return q.check; }); return V.length ? { stage: V[V.length - 1].id, do: 'open' } : { stage: all[0].id, do: 'none' }; }
  g = left.filter(function (q) { return q.steps.some(function (x) { return (s.runFail || {})[x]; }) || (s.jobStage === q.id && self._sRoute(q) === 'hpc'); })[0]; if (g) return { stage: g.id, do: 'run' };
  if (last && !this._seen(last)) return { stage: last.id, do: 'open' };
  g = left.filter(function (q) { return !self._stageNeeds(q); })[0] || left[0]; return { stage: g.id, do: 'run' }; }
// (20) how the rows of a stage share the height, so that its button stands under them and in the view. Where the rows fit as they are, or the open step keeps the room of four
// settings, nothing changes; else the other rows give height, down to one line each; and only where the open step still has less than 110 px do the rows scroll in a box of their
// own above the button. {h: a row's height, own: the open row's, room: the open step's settings (null: all of them), box: the box's height (null: none)}
// how the stages stand (README (27)): {n: stages in a row, gut: the gap between two, w: a lane's width}. Four stand in one row where the board is 1320 px wide or more. As in kit.css
_bdCols() { var w = (typeof innerWidth === 'number' ? innerWidth : 1440) - 52, k = this._vw().stages.length, n, gut, W; if (w <= 900) return { n: 1, gut: 0, w: Math.min(560, w - 40) }; if (k === 1) return { n: 1, gut: 0, w: Math.min(560, w - 56) };
  if (k === 4 && w - 48 >= 1320) { n = 4; gut = 40; W = Math.min(1760, w - 48); } else if (k === 3) { n = 3; gut = 48; W = Math.min(1480, w - 48); } else { n = 2; gut = 64; W = Math.min(1136, w - 56); } return { n: n, gut: gut, w: (W - (n - 1) * gut) / n }; }
_bdView(gi) { var vh = typeof innerHeight === 'number' ? innerHeight : 900, C = this._bdCols(), clamp = function (a, x, b) { return Math.max(a, Math.min(b, x)); };
  return { w: C.w, h: vh - 30 - this._top() - (gi < C.n ? clamp(18, 0.04 * vh, 40) + 32 + clamp(20, 0.04 * vh, 36) : 0) - 48 - 60 - 18 }; }
// true for the time a stage's lock takes to open and fade, once the stage is free; at once without motion
_bdUnlock(id, locked) { var self = this, L = this._bdLk = this._bdLk || {}, was = L[id], now = this._host().now(); if (locked) L[id] = -1; else if (was === -1) { L[id] = this._motion() ? now + 460 : 0; if (L[id]) this._host().timer.set(function () { self.setState({}); }, 480); } return !locked && L[id] > now; }
_bdNeed(own, card, w) { var self = this, narrow = w <= 400; return own.reduce(function (a, p) { var q = self._par(p), wide = q.kind === 'choice' ? (q.options || []).reduce(function (b, o) { return b + 24 + 7 * String(o.label).length; }, 0) + 7 * self._bdName(q).length + 40 : 0; return a + (narrow ? (wide ? 72 : 62) : wide > w - 80 ? 66 : 36); }, 0) + (card ? card.rows.reduce(function (a, r) { return a + (r.isMany ? r.many.h : 50); }, 0) : 0) + 14 + 36 + 26; }
_bdFit(g, gi, sid, need, quiet) { var L = this._bdView(gi), n = g.steps.length, H = Math.floor(L.h - (quiet && L.w <= 440 ? 34 : 0)), T = [64, 56, 48, 36], i, own, room, h;
  if (!sid) { h = Math.min(64, Math.floor((H + 4) / n) - 4); return h >= 36 ? { h: h, own: h, room: null, box: null } : { h: 36, own: 36, room: null, box: Math.max(H, 120) }; }
  for (i = 0; i < 4; i++) { own = T[i] < 56 ? 48 : 64; room = H - (n - 1) * (T[i] + 4) - own; if (room >= need || room >= (T[i] === 36 ? 110 : 158)) return { h: T[i], own: own, room: room >= need ? null : room, box: null }; }
  return { h: 36, own: 48, room: null, box: Math.max(H, 120) }; }
// a step filled by the buttons of a card (`step.card`): the card's rows, shown in the open step; and the stage's own button where no run fills the stage
// a card that belongs to a panel (`panel`: its id, or a list) stands only while one of them is placed (README (19))
_cardOn(c) { if (!c.panel) return true; var on = this._layout().panels.map(function (q) { return q.id; }); return [].concat(c.panel).some(function (id) { return on.indexOf(id) >= 0; }); }
_bdCard(sid) { var st = this._step(sid), id = st.card || st.shows, c = id ? (this._lcards || []).filter(function (x) { return x.tour === 'card-' + id; })[0] || null : null; if (!c || st.card || !this._running()) return c;
  return Object.assign({}, c, { rows: this._readRows(c.rows) }); }   // while a run is on, its settings are read, not changed
// a card's rows to read: the values as text, without buttons; a view choice of a panel (`more`) stays one
_readRows(rows) { return rows.filter(function (r) { return !r.isBtns; }).map(function (r) { return r.isText || /^cardmore-/.test(r.tour) ? r : Object.assign({}, r, { cls: 'kt-crow', isMany: false, isPick: false, isChoice: false, isText: true, text: r.isMany ? r.many.text : r.isPick ? r.pk.label : r.opts.filter(function (o) { return o.on === 'true'; }).map(function (o) { return o.label; }).join() }); }); }
// a card that a step holds (`step.card`, `step.shows`) is set in Settings: in Results it is read, and leads there (README (23))
_cardSeen(c) { var self = this, id = c.tour.slice(5), st = this._phase() === 'results' ? this._steps().filter(function (q) { return q.card === id || q.shows === id; })[0] : null, t = 'change-card-' + id; if (!st) return c;
  return Object.assign({}, c, { rows: this._readRows(c.rows).concat([{ tour: 'card-change-' + id, cls: 'kt-crow', isMany: false, many: this._noMany(), name: '', hasName: false, isPick: false, hasPick: false, pk: this._noPick(), isChoice: false, opts: [], isText: false, text: '', isBtns: true, btns: [{ tour: t, label: 'Change in Settings', dis: false, title: 'Change in Settings: ' + st.name, cls: 'kt-lnk', run: function () { self._bdOpen(st.id); self.kitSetPhase('settings', { focus: false }); self._refocus('#kt-row-' + st.id); } }] }]) }); }
_bdAct(g) { var c = this._stageCard(g), v = c ? (this._lcards || []).filter(function (x) { return x.tour === 'card-' + c.id; })[0] : null, B = v ? v.rows.reduce(function (a, q) { return a.concat(q.btns); }, []) : []; return B.filter(function (b) { return !b.dis; })[0] || B[0] || null; }
// what the board adds to the values of a stage
_bdStage(g, gi, S, probs) { var self = this, V = this._vw().stages, run = this._running(), s = this._st(), B = this._bd(), hpc = this._sRoute(g) === 'hpc', next = this._bdNextDo(), mine = this._stageProbs(g, probs), P = this._stagePlan(g), before = !this._stageNeeds(g), act = this._bdAct(g), here = S.progOn, some = g.steps.some(function (x) { return self._has(x); }), stale = g.steps.some(function (x) { return self._has(x) && self._stale(x); }), failed = g.steps.some(function (x) { return (s.runFail || {})[x]; }),
    full = !P.list.length && g.steps.some(this._done, this), shut = full && !g.check, what = here ? 'cancel' : shut ? 'none' : full ? 'open' : 'run', main = next.stage === g.id && next.do === what, needs = this._stageNeeds(g), locked = !before && !here, opened = this._bdUnlock(g.id, locked), done = this._stageFull(g) && g.steps.some(this._done, this), base = gi * 2, hard = mine.some(function (x) { return x.severity === 'refuse'; }), jobNow = S.jobOn && !S.jobOldOn, whole = true;
  var openToo = !here && !full && some && !!g.check, loadOn = hpc && !here && !full && !act, sid0 = (B.open || {})[g.id], card0 = sid0 ? this._bdCard(sid0) : null, own0 = sid0 && g.steps.indexOf(sid0) >= 0 ? this._bdOwn(sid0) : []; if (!own0.length && !card0) sid0 = null;
  var fit = this._bdFit(g, gi, sid0, sid0 ? this._bdNeed(own0, card0, this._bdView(gi).w) : 0, openToo || loadOn || S.jobOn || this._bdSay(S).sayOn), hh = function (i) { return g.steps[i] === sid0 ? fit.own : fit.h; };
  var steps = S.steps.map(function (z, i) { var sid = g.steps[i], st = self._step(sid), q = self._stepState(sid), own = self._bdOwn(sid), card = self._bdCard(sid), can = own.length > 0 || !!card, op = sid0 === sid, room = op ? fit.room : null, h = hh(i), refused = mine.filter(function (x) { return x.severity === 'refuse' && (self._probStep(x) ? x.step === sid : x.cause && self._rowsOf().at[x.cause] === sid); })[0], warn = q.k === 'failed' || (!!refused && q.k !== 'running'), k = warn ? 'warn' : q.k === 'running' ? 'run' : q.k === 'done' ? 'done' : q.k === 'stale' ? 'stale' : 'rest', word = refused ? refused.name : q.t, br = self._bdBrief(sid), f = 0; whole = whole && q.k === 'done'; if (whole) f = 1; else if (q.k === 'running' && !run.host) f = Math.max(0, Math.min(1, run.frac || 0));
    var I = self._bdOpener('step', sid, 'i-step-' + sid);
    return Object.assign(z, { sid: sid, cls: 'kt-bdst' + (op ? ' open' : h < 48 ? ' mini' : '') + (h < 64 ? ' slim' : '') + (i === g.steps.length - 1 ? ' last' : ''), delay: '--i: ' + (base + i + 1) + (h < 64 ? '; --rh: ' + h + 'px' : '') + (i < g.steps.length - 1 && hh(i + 1) < 64 ? '; --nx: ' + (-4 - hh(i + 1) / 2) + 'px' : ''), fill: 'transform: scaleY(' + (f ? f.toFixed(3) : 0) + ')', can: can, flat: !can, cardOn: !!card, card: card ? card.rows.filter(function (y) { return !(act && y.btns.length === 1 && y.btns[0].tour === act.tour); }).map(function (y) { return y.isMany && room !== null ? Object.assign({}, y, { many: Object.assign({}, y.many, { boxS: 'max-height: ' + Math.max(98, Math.min(198, room - 60)) + 'px' }) }) : y; }) : [], exp: op ? 'true' : 'false', roomCls: 'kt-bdo' + (room !== null ? ' tall' : ''), room: room !== null ? 'max-height: ' + room + 'px' : '', hitId: 'kt-row-' + sid, hitTour: 'row-' + sid, aria: st.name + (br.length ? ', ' + br.map(function (b) { return b.t; }).join(', ') : '') + '. ' + word, toggle: function () { self._bdToggle(sid); }, key: function (e) { self._bdKey(e, gi, i); }, stateTitle: refused ? refused.name : z.stateTitle,
      cirCls: 'kt-bdci ' + k, isRun: k === 'run', icoOn: k === 'run' || k === 'rest', isDone: k === 'done', isStale: k === 'stale', isWarn: k === 'warn', spin: self._spRef('bd-' + sid), icon: st.icon || 'M10 4a6 6 0 1 0 .01 0z M10 9.9h.01', brief: br, inf: I, info: I.open, infAria: 'About ' + st.name, ctl: own.map(function (p) { return self._bdRow(p, mine); }) }); });
  return Object.assign(S, { steps: steps, fit: fit, rowsCls: 'kt-bdrs' + (fit.box ? ' box' : ''), rowsS: fit.box ? 'max-height: ' + (fit.box + 24) + 'px' : '', laneCls: 'kt-bdla' + (!before && !here ? ' dim' : '') + (steps.some(function (z) { return z.exp === 'true'; }) ? ' opn' : ''), node: here ? 'next' : failed ? 'warn' : stale ? 'stale' : done ? 'done' : next.stage === g.id && next.do !== 'none' ? 'next' : 'rest', nodeAria: 'Stage ' + (gi + 1) + ': ' + S.state,
    segOn: gi + 1 < V.length && (gi + 1) % this._bdCols().n > 0, seg: done, segCls: 'kt-bdsg' + (done ? ' on' : ''), segTour: 'track-' + g.id, locked: locked, lockOn: locked || opened, lockCls: 'kt-bdlk' + (locked ? '' : ' free'), lockTour: 'lock-' + (gi ? V[gi - 1].id : g.id), lockWord: locked ? 'Needs ' + needs.names : g.name + ' can run', delay: '--i: ' + base, delayF: '--i: ' + (base + g.steps.length + 1), inf: this._bdOpener('stage', g.id, 'i-stage-' + g.id), infAria: 'About ' + g.name,
    mainName: here ? (S.cancelOn ? 'Cancel' : 'Computing') : act ? act.label : shut ? KIT_STATES.done.name : full ? 'Open the results' : hpc ? 'Write the job' : stale || failed ? 'Run again' : this._runWords(g), mainTour: here ? S.cancelTour : act ? 'act-' + g.id : shut ? 'done-' + g.id : full ? S.openTour : hpc ? S.writeTour : S.goTour, mainCls: 'kt-bdgo' + (main && !here && !(act ? act.dis : !full && S.dis) && !(what === 'run' && hpc && jobNow) ? ' main' : ''), mainDis: (here ? !S.cancelOn : act ? act.dis : shut || (!full && S.dis)) ? 'true' : 'false', mainWhy: act && !here ? act.title : here || full ? '' : S.why, mainBar: 'transform: scaleX(' + (here ? S.pct / 100 : 0) + ')',
    mainAria: here ? 'Cancel: ' + g.name : act ? act.label + ': ' + g.name : shut ? KIT_STATES.done.name + ': ' + g.name : full ? 'Open the results: ' + g.name : hpc ? 'Write the job: ' + g.name : stale || failed ? 'Run again: ' + g.name : S.runName,
    main: function () { if (here) { if (S.cancelOn && self._host().now() - (self._bdAt || 0) > 400) S.cancel(); return; } if (act) { self._bdAt = self._host().now(); act.run(); return; } if (shut) return; if (full) { S.open(); return; } if (S.dis) { if (hard) self._bdPop('probs', g.id, { x: 0, y: 0, mid: true }, 'badge-' + g.id); return; } self._bdAt = self._host().now(); S.go(); if (hpc) self._bdPop('job', g.id, { x: 0, y: 0, mid: true }, S.writeTour); },
    openToo: openToo, openAria: 'Open the results: ' + g.name, loadOn: loadOn, loadCls: 'kt-bdgo' + (hpc && jobNow && next.stage === g.id && !S.dis ? ' main' : ' kt-bdqt'), jobO: this._bdOpener('job', g.id, 'job-open-' + g.id), stepsOn: !run && !act, stepsO: this._bdOpener('steps', g.id, 'stage-steps-' + g.id), stepsAria: 'Which steps run: ' + g.name, timeOn: S.costOn && !here, time: S.cost.replace(/^About /, '\u2248\u2009'),
    probOn: mine.length > 0, probO: this._bdOpener('probs', g.id, 'badge-' + g.id), probN: String(mine.length), probAria: mine.length + (mine.length > 1 ? ' problems' : ' problem'), probCls: 'kt-bdpb' + (hard ? ' hard' : '') }, this._bdSay(S)); }
// what a run has to say, beside the stage's button, only when there is something
_bdSay(S) { var f = S.failOn ? ['job-fail', S.fail, true] : S.cancelLineOn ? ['cancel-line', S.cancelLine] : S.hostLineOn ? ['job-line', S.hostLine] : S.progOn && S.progText !== 'Computing' ? ['run-note', S.progText.replace(/^Computing: /, '')] : null; return { sayOn: !!f, sayTour: f ? f[0] : '', say: f ? f[1] : '', sayCls: 'kt-bdsay' + (f && f[2] ? ' hard' : '') }; }
_bdVals(stages, probs) { var self = this, B = this._bd(), Pm = this._params(), run = !!this._running(), chg = this._L().params.filter(function (q) { return !self._fixed(q) && !self._eq(Pm[q.id], q.default); }), ic = ['M4 4.5h12v8H4z M2.5 15.5h15', 'M4 4h12v5H4z M4 11h12v5H4z M7 6.5h.01 M7 13.5h.01'];
  return Object.assign({ cls: 'kt-bdin n' + stages.length + (stages.length === 4 && this._bdCols().n === 4 ? ' row' : ''), where: ['local', 'hpc'].map(function (r, i) { return { tour: 'route-' + r, label: i ? 'The cluster' : 'This computer', title: self._whereTitle(r), icon: ic[i], on: self._route() === r ? 'true' : 'false', dis: run, pick: function () { self.setState({ route: r }); } }; }), chgOn: chg.length > 0, chg: chg.length + ' changed', chgO: this._bdOpener('changed', '', 'set-changed'),
    down: function () { self._bdHeld = self._host().now(); self._bdNext = null; }, up: function () { self._bdHeld = 0; var n = self._bdNext; self._bdNext = null; if (n) self._host().timer.set(function () { self._bdSet({ par: n }); }, 0); }, close: function () { self._bdClose(); } }, this._bdPopVals(B.pop, stages, chg)); }
_bdPopVals(p, stages, chg) { var self = this, out = { popOn: !!p, pInfo: false, pChanged: false, pSteps: false, pProbs: false, pJob: false, pTitle: '', pStyle: '', pParas: [], pFacts: [], pLinks: [], pLinksOn: false, pRows: [], pG: [], pLocked: !!this._running(), pAll: function () {} }, W, vw, vh, q, st, g, x, y, below, R = this._rowsOf(); if (!p) return out;
  function fact(k, v, t) { return { k: k, v: v, tour: 'fact-' + (t || k) }; } function plain(t) { return { cls: 'kt-dp', segs: self._segs(t) }; } function kept(ids) { self._resetParams(ids); if (ids.length === chg.length) { self._bdSet({ pop: null }); self._refocus('#phase-settings'); } else self._refocus('.kt-bdpp button'); }
  W = p.k === 'job' ? 480 : p.k === 'probs' ? 380 : 320; vw = typeof innerWidth === 'number' ? innerWidth : 1440; vh = typeof innerHeight === 'number' ? innerHeight : 900; x = p.mid ? (vw - W) / 2 : Math.max(60, Math.min(vw - W - 12, p.x)); y = p.mid ? 150 : p.y; below = vh - 42 - y;
  out.pStyle = 'left: ' + Math.round(x) + 'px; ' + (below >= 250 ? 'top: ' + Math.round(y) + 'px; max-height: ' + Math.round(below) + 'px' : 'bottom: ' + Math.round(vh - y + 42) + 'px; max-height: ' + Math.round(y - 100) + 'px') + '; width: ' + W + 'px';
  if (p.k === 'par') { q = this._par(p.id); Object.assign(out, { pInfo: true, pTitle: q.name, pParas: this._explainAll(q), pFacts: (this._offOf(q) ? [fact('now', this._offOf(q).value + (this._offOf(q).why ? ': ' + this._offOf(q).why : ''))] : []).concat([fact('default', this._bdText(q, q.default))].concat(this._rangeText(q) ? [fact('range', this._rangeText(q))] : [], this._li() >= 2 ? [fact('key', q.key)] : [])) }); }
  if (p.k === 'step') { st = this._step(p.id); q = this._stepState(p.id); out.pInfo = true; out.pTitle = st.name; out.pParas = st.about ? [plain(st.about)] : []; out.pFacts = [fact('state', q.t)].concat(q.more ? [fact('', q.more, 'more')] : [], (R.own[p.id] || []).map(function (i) { return self._par(i); }).filter(function (z) { return self._fixed(z); }).map(function (z) { return fact(kitLowerFirst(z.name), self._fmtVal(z, z.default) + ', fixed: ' + self._fixed(z), 'fixed-' + z.id); }));
    out.pLinks = (R.also[p.id] || []).map(function (i) { return { tour: 'also-' + p.id + '-' + i, label: self._bdName(self._par(i)), go: function () { self.kitSetPhase('settings', { param: i }); } }; }); out.pLinksOn = out.pLinks.length > 0; }
  if (p.k === 'changed') { Object.assign(out, { pChanged: true, pTitle: 'Changed', popOn: chg.length > 0, pRows: chg.map(function (z) { return { tour: 'changed-' + z.id, name: self._bdName(z), v: (self._offOf(z) || {}).value || self._bdText(z, self._params()[z.id]), go: function () { self.kitSetPhase('settings', { param: z.id }); }, aria: 'Reset to default: ' + z.name, dis: !!self._running(), back: function () { kept([z.id]); } }; }), pAll: function () { kept(chg.map(function (z) { return z.id; })); } }); }
  g = stages.filter(function (z) { return z.id === 'stage-' + p.id; })[0]; out.pG = g ? [g] : [];
  if (p.k === 'stage') { q = this._stage(p.id); out.pInfo = true; out.pTitle = q.name; out.pParas = q.intro ? [plain(q.intro)] : []; out.pFacts = [fact('state', g.state)]; }
  if (p.k === 'steps') { out.pSteps = true; out.pTitle = 'Steps to run'; } if (p.k === 'probs') { out.pProbs = true; out.pTitle = 'Problems'; out.popOn = g.probs.length > 0; } if (p.k === 'job') { out.pJob = true; out.pTitle = 'The job'; out.popOn = g.jobOn; }
  return out; }
}
