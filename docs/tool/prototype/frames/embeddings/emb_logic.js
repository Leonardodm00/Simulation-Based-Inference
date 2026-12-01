class Component extends DCLogic {
// The Embeddings layout (contract V10, D-238 item 4): where the recording's windows sit in the cloud of simulated
// embeddings the networks were trained on, how far each picture can be trusted, and the test that turns "looks
// different" into a p-value. Same family as the Processing layout (frames/processing/): top bar with the settings menu
// (V1), the rail with its pages (Settings, Arrangement, the tutorials at its foot), panels as windows with a head
// (title, fidelity or verdict, availability, "i", options, Expand) in the arrangements of shared/arrangements.json, a
// right menu of two stacked cards ("Map", "View"). What each panel shows is section 3 of
// docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md; every number is the seeded script's (emb_data.py), drawn as stored and
// recomputed by the node check (emb_check.js). The data are ILLUSTRATIVE (said once, in the status bar).
// ------------------------------------------------------------------ the inlined sources
_drawLib() { if (this._DL) return this._DL;
/*EMB_DRAW*/
  this._DL = embDraw(); return this._DL; }
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer); }
_tourRt() { if (this._TR) return this._TR;
/*TOUR_RT*/
  this._TR = { list: tourList, find: tourFind, step: tourStep, view: tourView, next: tourNext, prev: tourPrev }; return this._TR; }
_tours() { if (!this._TO) this._TO = /*TOURS*/; return this._TO; }
_D() { if (!this._DD) this._DD = /*DATA*/; return this._DD; }
_pals() { if (!this._PL) { var J = /*PALS*/, out = {}; J.order.forEach(function (k) { out[k] = Object.assign({ label: k.charAt(0).toUpperCase() + k.slice(1) }, J.palettes[k]); }); this._PL = out; } return this._PL; }
_ARRS() { if (!this._AR) this._AR = /*ARRS*/; return this._AR; }
// ------------------------------------------------------------------ the model and the recordings (illustrative)
// The model file is a .sbibundle (sbitool/bundle.py EXTENSION); its members are members/member_<k>.safetensors
// (sbitool/schema.py MEMBER_FILE); the inference returns z of shape (M, n, d_z) (sbitool/infer.py ARRAYS). The layout
// shows ONE member's encoder: every embedding figure is conditional on it (the note, sec. 3; HPC_PATHS.md sec. 5b).
_MODEL() { return { file: 'cortical_9el_v2.sbibundle', member: 0, M: 5, results: '/data/results/' }; }
_ckpt() { return 'members/member_' + this._MODEL().member + '.safetensors'; }
_EXAMPLES() { return [['well', 'Well specified'], ['bulk', 'Displaced in bulk'], ['support', 'Outside the support'], ['collapsed', 'Collapsed embedding']]; }
_ex() { var s = this.state || {}, e = s.ex || this.props.example || 'well'; return this._D().ex[e] ? e : 'well'; }
_X() { return this._D().ex[this._ex()]; }
_recs() { return this._D().meta.recs; }
_recI() { var s = this.state || {}, r = s.rec !== undefined ? s.rec : (this.props.recording === 'culture_02' ? 1 : 0); return r === 1 ? 1 : 0; }
_off(r) { var R = this._recs(), o = 0; for (var i = 0; i < r; i++) o += R[i].n; return o; }
_R() { return this._X().recs[this._recI()]; }
_winS() { return this._D().meta.win_s; }
// ------------------------------------------------------------------ layers, settings
_LAYERS() { return [['guided', 'Guided', 'the map, its fidelity and the test\u2019s verdict'], ['standard', 'Standard', 'adds the pair plots, the effective rank, the path in time and the neighbours'],
  ['expert', 'Expert', 'adds t-SNE, the witness and the null-referenced map'], ['author', 'Author', 'adds the arrays\u2019 and the code\u2019s names']]; }
_layer() { var s = this.state || {}, L = s.layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
_pal() { var s = this.state || {}, p = s.pal || this.props.palette || 'rose'; return this._pals()[p] ? p : 'rose'; }
_explainOn() { var s = this.state || {}; return s.explain === undefined ? !!this.props.explanations : !!s.explain; }
_paused() { return !!(this.state || {}).paused; }
_font() { var f = (this.state || {}).font || this.props.font; return f === 'Lora' ? 'Lora' : 'Lato'; }
// ------------------------------------------------------------------ the panels (this layout's registry: shared/panels.json has none of them)
// min: the first layer that shows the panel. shape: 'wide' (a time axis: only in a wide slot) or 'free'.
_PANELS() { return {
  map: { title: 'Map', min: 0, shape: 'free', avail: 'cluster', opts: true },
  test: { title: 'Discrepancy test', min: 0, shape: 'free', avail: 'cluster', opts: false },
  pairs: { title: 'Pair plots', min: 1, shape: 'free', avail: 'here', opts: false },
  rank: { title: 'Effective rank', min: 1, shape: 'free', avail: 'cluster', opts: false },
  path: { title: 'Path in time', min: 1, shape: 'wide', avail: 'here', opts: false },
  nbrs: { title: 'Nearest simulations', min: 1, shape: 'free', avail: 'none', opts: false },
  witness: { title: 'Witness', min: 2, shape: 'free', avail: 'cluster', opts: true } }; }
_AVAIL() { return { here: 'computed here', cluster: 'loaded from the cluster\u2019s results', none: 'not available yet' }; }
_panelIds() { var li = this._li(), P = this._PANELS(); return Object.keys(P).filter(function (k) { return li >= P[k].min; }); }
_presets() { return {
  'Map and test': { arrangement: 'side-main', slots: { s1: 'test', s2: 'map' }, min: 0 },
  Overview: { arrangement: 'side-two', slots: { s1: 'test', s2: 'map', s3: 'path' }, min: 1 },
  Structure: { arrangement: 'two-columns', slots: { s1: 'pairs', s2: 'rank' }, min: 1 },
  Neighbours: { arrangement: 'side-main', slots: { s1: 'nbrs', s2: 'map' }, min: 1 },
  Witness: { arrangement: 'two-columns', slots: { s1: 'map', s2: 'witness' }, min: 2 } }; }
_presetNames() { var li = this._li(), P = this._presets(); return Object.keys(P).filter(function (k) { return li >= P[k].min; }); }
_defPreset() { return this._li() === 0 ? 'Map and test' : 'Overview'; }
_presetK() { var s = this.state || {}, p = s.preset !== undefined && s.preset !== null ? s.preset : this.props.preset;
  if (p === 'mine' && s.mine) return 'mine'; return this._presetNames().indexOf(p) >= 0 ? p : this._defPreset(); }
_shape(p) { var R = this._PANELS()[p]; return R ? R.shape : 'free'; }
_wideSlot(arr, slot) { return this._ARRS().arrangements[arr].wide_slots.indexOf(slot) >= 0; }
_fits(arr, slot, p) { return this._shape(p) !== 'wide' || this._wideSlot(arr, slot); }
_arrNow() { var s = this.state || {}, A = this._ARRS().arrangements, P = this._presetK(), base = P === 'mine' ? s.mine : this._presets()[P];
  var arr = s.arr && A[s.arr] ? s.arr : base.arrangement, slots = s.slots || base.slots || {}, n = A[arr].n_slots, ok = this._panelIds(), out = {}, self = this;
  Object.keys(slots).forEach(function (k) { var i = +k.slice(1); if (/^s\d+$/.test(k) && i >= 1 && i <= n && ok.indexOf(slots[k]) >= 0 && self._fits(arr, k, slots[k])) out[k] = slots[k]; });
  return { arr: arr, slots: out }; }
_zoomP() { var z = (this.state || {}).zoom; return z && this._panelIds().indexOf(z) >= 0 ? z : null; }
_vis() { var Z = this._zoomP(); if (Z) return [Z]; var a = this._arrNow().slots; return Object.keys(a).map(function (k) { return a[k]; }); }
_slotFracs(def) { var out = [], k = 0;
  if (def.bands) { var y = 0; def.bands.forEach(function (b) { var x = 0; b[1].forEach(function (wf) { k++; out.push({ slot: 's' + k, x: x, y: y, w: wf, h: b[0] }); x += wf; }); y += b[0]; }); return out; }
  var x = 0; def.columns.forEach(function (c) { var y = 0; c[1].forEach(function (hf) { k++; out.push({ slot: 's' + k, x: x, y: y, w: c[0], h: hf }); y += hf; }); x += c[0]; }); return out; }
// G7: a panel is as large as its content. The test's histogram and the spectrum have a natural height (a statistics
// graph needs no more); in a column the height a panel does not use goes to the slot below it, and under the last
// panel it is ground. The other panels take their slot (the map keeps equal scales INSIDE its drawing).
_natural(p) { return p === 'test' ? 430 : p === 'rank' ? 400 : null; }
_rects(W, H) { var Z = this._zoomP(), self = this; if (Z) return [{ panel: Z, slot: 's1', x: 0, y: 0, w: W, h: H }];
  var a = this._arrNow(), def = this._ARRS().arrangements[a.arr], F = this._slotFracs(def), out = [];
  if (def.bands) return F.filter(function (q) { return a.slots[q.slot]; }).map(function (q) { return { panel: a.slots[q.slot], slot: q.slot, x: q.x * W, y: q.y * H, w: q.w * W, h: q.h * H }; });
  var carry = 0, lastX = null, y = 0;
  F.forEach(function (q) { if (q.x !== lastX) { carry = 0; y = q.y * H; lastX = q.x; } var avail = q.h * H + carry, p = a.slots[q.slot], nat = p ? self._natural(p) : null, used = p ? (nat === null ? avail : Math.min(nat, avail)) : avail;
    if (p) out.push({ panel: p, slot: q.slot, x: q.x * W, y: y, w: q.w * W, h: used }); y += used; carry = avail - used; });
  return out; }
_assign(slot, panel) { var a = this._arrNow(), z = Object.assign({}, a.slots); if (panel && !this._fits(a.arr, slot, panel)) return;
  Object.keys(z).forEach(function (k) { if (z[k] === panel) delete z[k]; }); if (panel) z[slot] = panel; else delete z[slot];
  this.setState({ arr: a.arr, slots: z, mine: { arrangement: a.arr, slots: z }, preset: 'mine', slotSel: null }); }
// another arrangement keeps the panels placed: the wide ones take the wide slots in slot order, the others the rest (D-223 V1)
_pickArr(id) { var a = this._arrNow(), self = this, placed = Object.keys(a.slots).sort(function (p, q) { return +p.slice(1) - +q.slice(1); }).map(function (k) { return a.slots[k]; });
  var def = this._ARRS().arrangements[id], all = this._slotFracs(def).map(function (q) { return q.slot; }), z = {}, used = {};
  placed.filter(function (p) { return self._shape(p) === 'wide'; }).forEach(function (p) { var s = def.wide_slots.filter(function (q) { return !used[q]; })[0]; if (s) { z[s] = p; used[s] = 1; } });
  placed.filter(function (p) { return self._shape(p) !== 'wide'; }).forEach(function (p) { var s = all.filter(function (q) { return !used[q]; })[0]; if (s) { z[s] = p; used[s] = 1; } });
  this.setState({ arr: id, slots: z, mine: { arrangement: id, slots: z }, preset: 'mine', slotSel: null }); }
_pickPreset(name) { this.setState({ preset: name, arr: null, slots: null, slotSel: null, zoom: null, more: null }); }
_togglePanel(p) { var a = this._arrNow(), self = this, at = Object.keys(a.slots).filter(function (k) { return a.slots[k] === p; })[0];
  if (at) { this._assign(at, null); return; }
  var free = this._slotFracs(this._ARRS().arrangements[a.arr]).map(function (q) { return q.slot; }).filter(function (k) { return !a.slots[k] && self._fits(a.arr, k, p); })[0];
  if (free) this._assign(free, p); }
// ------------------------------------------------------------------ geometry
_GEO() { return { topH: 48, barH: 36, railW: 52, hdrH: 40, inset: 6, pad: 3, rmW: 284, rmStrip: 52, lineH: 17, footRow: 22, navH: 46 }; }
_PAGES() { return [['settings', 'Settings', 360], ['arrange', 'Arrangement', 360]]; }
_page() { var s = this.state || {}, p = s.page === undefined ? this.props.page : s.page; return p === 'tours' || this._PAGES().some(function (q) { return q[0] === p; }) ? p : null; }
_sheetW() { var p = this._page(); return !p ? 0 : 360; }
_rm() { var r = (this.state || {}).rm || {}; return { open: r.open !== false, map: r.map !== false, view: r.view !== false }; }
_rmShown() { return this._rm().open && !this._page(); }
_rmW() { var g = this._GEO(); return this._rmShown() ? g.rmW : g.rmStrip; }
_centreBox(vw, vh) { var g = this._GEO(), x = g.railW + this._sheetW(); return { w: vw - x - this._rmW(), h: vh - g.topH - 1 - g.barH - 1 }; }
_cbox() { var g = this._GEO(), m = this._cmeas, vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, vh = (typeof window !== 'undefined' && window.innerHeight) || 900, C = m && m.w > 0 && m.h > 0 ? m : this._centreBox(vw, vh);
  return { w: C.w - 2 * g.inset, h: C.h - 2 * g.inset }; }
// the lines a text of n characters takes at width w (Lato 11.5 px: about 6.1 px a character, generous)
_lines(text, w) { var per = Math.max(10, Math.floor((w - 18) / 6.1)), words = String(text).split(' '), L = 1, x = 0;
  words.forEach(function (wd) { var n = wd.length; if (x && x + 1 + n > per) { L++; x = n; } else x += (x ? 1 : 0) + n; }); return L; }
// ------------------------------------------------------------------ formatting
_f(v, d) { if (v === null || v === undefined || !isFinite(v)) return '\u2013'; return Number(v).toFixed(d); }
_sig(v, n) { if (v === null || v === undefined || !isFinite(v)) return '\u2013'; var s = Number(Number(v).toPrecision(n || 3)); return String(s); }
_pct(v) { return Math.round(100 * v) + '\u00a0%'; }
_pv(p) { return p < 0.001 ? '< 0.001' : this._f(p, 3); }
_tw(j) { var W = this._winS(); return this._f(j * W, 1) + '\u2013' + this._f((j + 1) * W, 1) + '\u00a0s'; }
// runs of consecutive indices: "21\u201328" (1-based, as the windows are numbered on the screen)
_runs(idx) { var out = [], a = null, b = null; idx.slice().sort(function (p, q) { return p - q; }).forEach(function (j) { if (a === null) { a = b = j; } else if (j === b + 1) b = j; else { out.push([a, b]); a = b = j; } }); if (a !== null) out.push([a, b]);
  return out.map(function (r) { return r[0] === r[1] ? String(r[0] + 1) : (r[0] + 1) + '\u2013' + (r[1] + 1); }).join(', '); }
// ------------------------------------------------------------------ the projection and the colouring (the Map card)
_PROJ() { return [['pca', 'PCA plane'], ['contrast', 'Contrast plane'], ['tsne', 't-SNE']]; }
_proj() { var s = this.state || {}, p = s.proj || this.props.projection || 'pca'; if (p === 'tsne' && this._li() < 2) p = 'pca'; return ['pca', 'contrast', 'tsne'].indexOf(p) >= 0 ? p : 'pca'; }
_plane() { return this._X().planes[this._proj()]; }
_axNames(p) { return p === 'pca' ? ['PCA 1', 'PCA 2'] : p === 'contrast' ? ['contrast 1 (mean difference)', 'contrast 2'] : ['t-SNE 1', 't-SNE 2']; }
_COLOR() { return [['time', 'Time'], ['culture', 'Culture'], ['cond', 'Condition'], ['flag', 'Flagged']]; }
_colorBy() { var c = (this.state || {}).colorBy; return ['time', 'culture', 'cond', 'flag'].indexOf(c) >= 0 ? c : 'time'; }
_showRec(r) { var s = this.state || {}; if (r === this._recI()) return true; return s.other !== false; }
_ov(k) { var o = (this.state || {}).ov || {}; if (this._li() < 1) return false; return !!o[k]; }   // both off by default: the map stays calm
// the mark of real window j of recording r: identity by form AND colour (V10.6)
_markOf(r, j) { var C = this._pals()[this._pal()], by = this._colorBy(), R = this._X().recs[r], shape = r === 0 ? 'circle' : 'square', rec = this._recs()[r];
  if (by === 'time') return { col: this._drawLib().rgb(this._drawLib().rampRGB(C.seq3.slice(1), (j + 0.5) * this._winS(), 0, rec.T)), shape: shape, hollow: false };
  if (by === 'culture') return { col: r === 0 ? C.accent : C.accent2, shape: shape, hollow: false };
  if (by === 'cond') return { col: r === 0 ? C.accent : C.accent3, shape: r === 0 ? 'circle' : 'triangle', hollow: false };
  return R.flag[j] ? { col: C.flag, shape: 'diamond', hollow: false } : { col: C.ink, shape: shape, hollow: true }; }
// ------------------------------------------------------------------ the selection: a time range of the navigator, or a rectangle on the map
_navRange() { var s = this.state || {}, T = this._recs()[this._recI()].T, n = s.nav && s.nav.rec === this._recI() ? s.nav : null; return n ? { a: Math.max(0, n.a), b: Math.min(T, n.b) } : { a: 0, b: T }; }
_minNav() { return this._winS(); }
// the selected windows as global rows of the pooled real array; null when nothing is selected
_selRows() { var s = this.state || {}, r = this._recI(), o = this._off(r), W = this._winS(), n = this._recs()[r].n;
  if (s.sel && s.sel.kind === 'rect' && s.sel.ex === this._ex() && s.sel.proj === this._proj()) return s.sel.ids.slice();
  var N = this._navRange(), T = this._recs()[r].T; if (N.a <= 1e-9 && N.b >= T - 1e-9) return null;
  var out = []; for (var j = 0; j < n; j++) { var c = (j + 0.5) * W; if (c >= N.a && c <= N.b) out.push(o + j); } return out; }
_selOf(row) { var S = this._selRows(); return S ? S.indexOf(row) >= 0 : false; }
_chosen() { var s = this.state || {}, r = this._recI(), R = this._R(); if (s.chosen && s.chosen.rec === r && s.chosen.ex === this._ex()) return s.chosen.j;
  var best = 0; R.t.forEach(function (v, j) { if (v > R.t[best]) best = j; }); return best; }
// ------------------------------------------------------------------ the verdicts, computed from the stored numbers
_collapsed() { return this._X().rank_sim < 2; }
_planeFid(p) { var P = this._X().planes[p]; return p === 'tsne' ? { chip: 't-SNE, non-linear \u00b7 trustworthiness ' + this._f(P.trust, 2), v: P.trust } : { chip: (p === 'pca' ? 'PCA' : 'contrast') + ' \u00b7 ' + this._pct(P.var_frac) + ' of variance', v: P.var_frac }; }
_trustLine(p) { var X = this._X(), P = X.planes[p];
  if (this._collapsed()) return 'Collapsed onto about one direction (effective rank ' + this._f(X.rank_sim, 1) + ' of ' + this._D().meta.E + '): every map shows the same line, and their agreement is no evidence.';
  if (p === 'tsne') return P.trust >= 0.9 ? 'Neighbourhoods are kept: read which windows group together, not distances or the sizes of groups.' : 'Neighbourhoods are partly invented: read only the tightest groups, and check them on a linear plane.';
  var v = P.var_frac, base = v >= 0.7 ? 'Holds most of the spread: far apart here is far apart in the embedding; close here may still differ in the directions left out.'
    : v >= 0.4 ? 'Holds part of the spread: windows close here may be far apart in the directions left out.'
    : 'Holds little of the spread: do not read closeness here.';
  return p === 'contrast' ? base + ' Axis 1 is the difference of the means: a shift shows by construction.' : base; }
_testVerdict(r) { var R = this._X().recs[r], a = this._D().meta.alpha, n = R.t.length, self = this, fl = []; R.flag.forEach(function (f, j) { if (f) fl.push(j); });
  var s; if (R.p_group < a) s = 'Discrepant: p\u00a0=\u00a0' + this._pv(R.p_group) + ' < ' + a + '. The recording as a whole sits away from the simulations (a displacement in bulk); ' + R.k_flag + ' of ' + n + ' windows flagged.';
  else if (R.k_flag > R.k_crit) s = 'Passes as a whole (p\u00a0=\u00a0' + this._pv(R.p_group) + '), but ' + R.k_flag + ' of ' + n + ' windows are flagged, more than the ' + R.k_crit + ' that chance allows at ' + a + ': a support failure, in windows ' + this._runs(fl) + ' (' + this._f(fl[0] * this._winS(), 1) + '\u2013' + this._f((fl[fl.length - 1] + 1) * this._winS(), 1) + '\u00a0s).';
  else s = 'Consistent with the simulations: p\u00a0=\u00a0' + this._pv(R.p_group) + '; ' + R.k_flag + ' of ' + n + ' windows flagged (chance allows up to ' + R.k_crit + ').';
  if (this._collapsed()) s += ' The embedding has collapsed (effective rank ' + this._f(this._X().rank_sim, 1) + '): a pass is weak evidence.';
  return s; }
_rankVerdict() { var X = this._X(), R = this._R(), E = this._D().meta.E;
  if (X.rank_sim < 2) return 'Collapsed: the simulations\u2019 embedding uses about ' + this._f(X.rank_sim, 1) + ' of ' + E + ' directions, so every map and every test sees one direction, and their agreement is no evidence.';
  return 'Not collapsed: the simulations use about ' + this._f(X.rank_sim, 1) + ' of ' + E + ' directions, this recording\u2019s windows about ' + this._f(R.rank_real, 1) + '.'; }
// pair plots: per leading direction, the windows of the open recording beyond every simulation
_pairsOut() { var X = this._X(), r = this._recI(), o = this._off(r), n = this._recs()[r].n, out = [];
  for (var c = 0; c < 4; c++) { var vs = X.pcs.sim.map(function (q) { return q[c]; }), lo = Math.min.apply(null, vs), hi = Math.max.apply(null, vs), k = 0; for (var j = 0; j < n; j++) { var v = X.pcs.real[o + j][c]; if (v < lo || v > hi) k++; } out.push(k); } return out; }
_pairsVerdict() { var O = this._pairsOut(), n = this._recs()[this._recI()].n, worst = 0; O.forEach(function (k, c) { if (k > O[worst]) worst = c; });
  if (!O[worst]) return 'On the four leading directions every window lies within the simulations\u2019 range; a difference may lie in the ' + (this._D().meta.E - 4) + ' others.';
  return 'On direction ' + (worst + 1) + ', ' + O[worst] + ' of ' + n + ' windows lie beyond every simulation.'; }
_wit() { var p = this._proj(); return p === 'tsne' ? null : this._R().witness[p]; }
_witVerdict() { var W = this._wit(), F = this._D().meta.factors; if (!W) return '';
  var k = W.scope.filter(function (q) { return q <= 1; }).length;
  if (this._wView() === 'z') { var nm = this._recs()[this._recI()].name, cells = W.n_neg ? W.n_neg + ' cells lie beyond the real-dense threshold: the recording occupies ground the simulator\u2019s own variability does not reach on this plane.' : 'No cell lies beyond the family-wise thresholds on this plane.';
    return cells + ' Point level: ' + nm + (W.flag ? ' lies deeper than single simulated windows reach at 95\u00a0%.' : ' lies within what single simulated windows reach.'); }
  return W.faithful ? 'This plane may be read: slice fidelity ' + this._f(W.rho, 2) + ' \u2265 0.9, and it resolves the data at ' + k + ' of ' + F.length + ' bandwidths.' : 'Do not read this plane alone: slice fidelity ' + this._f(W.rho, 2) + (W.rho < 0.9 ? ' < 0.9' : '') + (k ? '' : ', and no bandwidth resolves the data') + '; check the other plane and the test.'; }
_wView() { return (this.state || {}).wView === 'z' ? 'z' : 'g'; }
_nbrVerdict() { var j = this._chosen(), R = this._R(), d = R.nn[j][0][1], ref = this._X().nn_ref, q = d / ref;
  if (q > 2) return 'Its nearest simulation is ' + this._f(q, 1) + ' times farther than simulations are from their own nearest neighbour: nothing simulated looks like this window.';
  if (q > 1.4) return 'Its nearest simulation is ' + this._f(q, 1) + ' times the simulations\u2019 own nearest distance: close to the edge of what was simulated.';
  return 'Its nearest simulations are as close as simulations are to each other (' + this._f(q, 1) + ' times): the encoder has seen windows like it.'; }
_pathVerdict() { var R = this._R(), fl = [], self = this; R.flag.forEach(function (f, j) { if (f) fl.push(j); }); var S = this._selRows(), o = this._off(this._recI()), n = this._recs()[this._recI()].n;
  var N = this._navRange(), T = this._recs()[this._recI()].T, whole = N.a <= 1e-9 && N.b >= T - 1e-9, lim = (this.state || {}).navLimit;
  var s = this._f(N.a, 1) + '\u2013' + this._f(N.b, 1) + '\u00a0s' + (whole ? ', the whole recording' : '') + (lim ? ' (' + lim + ')' : '');
  if (S) { var mine = S.filter(function (q) { return q >= o && q < o + n; }).map(function (q) { return q - o; }); s += '; selected ' + (mine.length ? this._runs(mine) : 'none'); }
  return s + '; ' + (fl.length ? 'flagged ' + this._runs(fl) : 'no window flagged') + '.'; }
// ------------------------------------------------------------------ the panels' information ("i"): the note's "Why" and source
_INFO() { var M = this._D().meta; return {
  map: { why: 'Where the recording sits in what the networks were trained on.', src: 'Schmitt et al., Fig. 1 and Fig. 3 (knowledge base, full text); the project\u2019s witness guide. Fidelity: non-linear maps can create false neighbourhoods, and a map without its fidelity invites over-reading: Zhao et al. 2024, doi:10.1016/j.compbiomed.2024.109105 (PubMed, abstract only); the witness guide, sec. 10.',
    how: 'The pooled cloud (the ' + M.n_sim + ' held-out simulations and every real window) projected on a plane: PCA (the plane of largest variance), contrast (first axis the normalised difference of the two means, second the leading direction orthogonal to it) or t-SNE (perplexity ' + M.perplexity + ', non-linear, computed offline, no inverse map). The simulations as a Gaussian kernel density (Scott\u2019s rule) in one ramp, the windows as marks. Fidelity: the share of the pooled variance the plane holds; for t-SNE the trustworthiness at k = ' + M.k_trust + ' neighbours (1 = every map neighbour is a true neighbour).',
    code: 'hpc/npe_misspec.py _project_2d ("pca", "contrast", "tsne"); hpc/witness_run.py (the maps); sklearn.manifold.trustworthiness.', keys: 'z (M, n, d_z) in posterior.npz (sbitool/infer.py ARRAYS); the simulated reference in the bundle\u2019s evaluation/gate.safetensors; var_frac in the witness run\u2019s arrays.' },
  test: { why: 'Turns \u201clooks different\u201d into a test.', src: 'Schmitt et al., sec. 3.4 and Fig. 8a (knowledge base, full text).',
    how: 'For each window, the squared maximum mean discrepancy (biased, a sum of Gaussian kernels at 0.25, 0.5, 1, 2 and 4 times the median pooled distance) between the window and the ' + M.n_fit + ' reference simulations; its null: the same statistic for each of ' + M.n_pool + ' other simulations against the same reference (simulated against simulated). p = (#null \u2265 t + 1) / (B + 1). The recording\u2019s statistic and p-value are the medians over its windows; a window is flagged when its own p < ' + M.alpha + '; the count of flagged windows is compared with the binomial 95 % quantile of chance.',
    code: 'hpc/npe_misspec.py mmd2_multiscale, bandwidth_grid, _pvalue, _one_gate (one recording: the median over window choices).', keys: 'gate_T, gate_p, gate_flag in posterior.npz (the tool\u2019s per-window gate, sbitool/infer.py); the cluster\u2019s gate JSON.' },
  pairs: { why: 'Anomalies invisible in one plane.', src: 'Schmitt et al., Fig. G.2 (knowledge base, full text).',
    how: 'The four leading principal directions of the pooled cloud, pair by pair: simulations as small dots, windows as marks; on the diagonal each direction\u2019s two densities (simulated filled, real as a line), each normalised to its own area.',
    code: 'Computed here from the arrays (numpy.linalg.svd of the centred pooled cloud).', keys: 'z (M, n, d_z); the bundle\u2019s simulated reference.' },
  rank: { why: 'A collapsed space makes every picture agree for no reason.', src: 'Schmitt et al., Fig. 8b (knowledge base, full text); the project\u2019s pipeline documents.',
    how: 'The eigenvalues of the covariance of the embeddings, sorted, as cumulative shares; effective rank (sum of the eigenvalues)\u00b2 / (sum of their squares), the participation ratio: 1 when every point lies on one direction, ' + M.E + ' when the cloud is isotropic. The dashed diagonal is an isotropic embedding.',
    code: 'hpc/gate_data.py effective_rank; hpc/joint (joint_diagnostics, effective_rank).', keys: 'z (M, n, d_z); the gate run\u2019s effective-rank record.' },
  path: { why: 'Drift within a recording; replicate structure.', src: 'Reasoning (no source); replicate consistency in the project\u2019s pipeline documents.',
    how: 'Each window\u2019s two coordinates on the map\u2019s plane against the time of its centre. The navigator under it spans the whole recording: its profile is each window\u2019s discrepancy statistic, its shades the extraction\u2019s windows, its red ticks the flagged windows. Selecting a time range there highlights those windows on the map; a rectangle dragged on the map highlights their times here.',
    code: 'Computed here from the arrays.', keys: 'window_idx, t_start_s of the windows (sbitool/infer.py ids).' },
  nbrs: { why: 'Makes \u201csimilar to the encoder\u201d inspectable.', src: 'Reasoning (no source).',
    how: 'The ' + M.k_nn + ' simulations nearest to the chosen window by Euclidean distance in all ' + M.E + ' dimensions of the embedding; their distances against the simulations\u2019 median distance to their own nearest simulation; their parameters in the prior\u2019s box (0 = lower bound, 1 = upper bound). Their traces are not available yet: the model file does not hold the simulated windows.',
    code: 'Not computed by the pipeline; the positions and parameters shown are illustrative.', keys: 'The simulated bank\u2019s windows and parameters (on the cluster).' },
  witness: { why: 'Where the disagreement lives (a displacement in bulk or a support failure).', src: 'The project\u2019s pipeline documents (SBI_PIPELINE.md sec. 9, the witness guide); the kernel two-sample witness is Gretton et al. 2012 as cited by Schmitt et al. (knowledge base, full text, for the citation only).',
    how: 'Witness: g(z) = mean kernel to the ' + M.n_fit + ' reference simulations minus mean kernel to this recording\u2019s windows, summed over the five bandwidths, evaluated on the plane lifted back into the embedding (a slice, not a marginal) and re-normalised onto the sphere. Positive (simulation-dense) and negative (real-dense) on a diverging ramp; the line is g = 0. Slice fidelity: the correlation, over the plotted rows, of g at a row\u2019s shadow on the plane and at the row itself. Against the null: the observed field (one window per pick, median over ' + M.picks + ' picks) in units of the null\u2019s standard deviation, from ' + M.B + ' draws of single simulated windows; the lines are the family-wise 95 % thresholds (solid: real-dense, dashed: simulation-dense) from the maximum over the plane.',
    code: 'hpc/npe_misspec.py witness_function, witness_maps (field "lift"), witness_null_map; hpc/witness_run.py (the verdict rule).', keys: 'witness_null_<space>_<method>.npz: obs, null_mean, null_sd, zmap, t_neg, t_pos, group_v, group_flag.' } }; }
_info(id) { var I = this._INFO()[id], li = this._li(), P = this._PANELS()[id], A = this._AVAIL()[P.avail];
  var s = [{ label: 'Why', text: I.why }, { label: 'Source', text: I.src }, { label: 'Availability', text: A + (P.avail === 'none' ? ': ' + (id === 'nbrs' ? 'the traces need the simulated bank\u2019s windows, which the model file does not hold.' : '') : '.') }];
  if (li >= 1) s.push({ label: 'How it is computed', text: I.how }); if (li >= 2) s.push({ label: 'In the code', text: I.code }); if (li >= 3) s.push({ label: 'Arrays and keys', text: I.keys });
  return { name: P.title, sections: s }; }
// ------------------------------------------------------------------ what each panel draws (the data handed to the drawing library)
_mapData() { var X = this._X(), p = this._proj(), P = X.planes[p], self = this, real = [], M = this._D().meta, r0 = this._recI(), S = this._selRows();
  this._recs().forEach(function (rec, r) { if (!self._showRec(r)) return; var o = self._off(r); for (var j = 0; j < rec.n; j++) { var m = self._markOf(r, j), row = o + j; real.push({ x: P.real[row][0], y: P.real[row][1], col: m.col, shape: m.shape, hollow: m.hollow, sel: S ? S.indexOf(row) >= 0 : false, dim: S ? S.indexOf(row) < 0 : false, rec: r, j: j, r: r === r0 ? 3.6 : 3.2 }); } });
  var o0 = this._off(r0), n0 = this._recs()[r0].n, path = null, ch = null, nb = null;
  if (this._ov('path')) { path = []; for (var j = 0; j < n0; j++) path.push(P.real[o0 + j]); }
  if (this._ov('nbrs')) { var c = this._chosen(); ch = { x: P.real[o0 + c][0], y: P.real[o0 + c][1] }; nb = this._R().nn[c].map(function (q) { return P.sim[q[0]]; }); }
  var hi = Math.max.apply(null, P.dens), rect = (this.state || {}).rect || null;
  return { ext: P.ext, dens: P.dens, dn: M.dens_grid, dHi: hi, real: real, path: path, ends: path ? ['0 s', this._f(this._recs()[r0].T, 0) + ' s'] : null, chosen: ch, nbrs: nb, rect: rect, ax: this._axNames(p), equal: p !== 'tsne', noTicks: p === 'tsne' }; }
_testData() { var R = this._R(), S = this._selRows(), o = this._off(this._recI());
  return { nul: R.null, T: R.T, crit: R.crit, rug: R.t.map(function (t, j) { return { t: t, flag: R.flag[j], sel: S ? S.indexOf(o + j) >= 0 : false }; }), nBins: 32,
    lab: { x: 'squared MMD (no unit)', T: 'this recording (median)', crit: '95\u00a0% of the null (n\u00a0' + R.null.length + ')', rug: 'ticks: its windows, red: flagged' } }; }
_rankData() { var X = this._X(), R = this._R(); return { sim: X.ev_sim, real: R.ev_real, E: this._D().meta.E, lab: { sim: 'simulations (n\u00a0' + this._D().meta.n_sim + ')', real: this._recs()[this._recI()].name + ' (n\u00a0' + this._recs()[this._recI()].n + ')', iso: 'isotropic' } }; }
_pairsData() { var X = this._X(), self = this, real = [], S = this._selRows(); this._recs().forEach(function (rec, r) { if (!self._showRec(r)) return; var o = self._off(r); for (var j = 0; j < rec.n; j++) { var m = self._markOf(r, j); real.push({ v: X.pcs.real[o + j], col: m.col, shape: m.shape, hollow: m.hollow, dim: S ? S.indexOf(o + j) < 0 : false }); } });
  return { sim: X.pcs.sim, real: real, k: 4, names: X.pcs.frac.map(function (f, i) { return 'PC ' + (i + 1) + ' (' + Math.round(100 * f) + '\u00a0%)'; }) }; }
_pathData() { var p = this._proj(), P = this._X().planes[p], r = this._recI(), o = this._off(r), n = this._recs()[r].n, W = this._winS(), N = this._navRange(), self = this, S = this._selRows(), nm = this._axNames(p);
  var rows = [0, 1].map(function (c) { var pts = []; for (var j = 0; j < n; j++) { var m = self._markOf(r, j); pts.push({ t: (j + 0.5) * W, v: P.real[o + j][c], col: m.col, shape: m.shape, hollow: m.hollow, sel: S ? S.indexOf(o + j) >= 0 : false, dim: S ? S.indexOf(o + j) < 0 : false }); }
    return { name: nm[c].replace(' (mean difference)', ''), pts: pts }; });
  return { a: N.a, b: N.b, rows: rows }; }
_navData() { var R = this._R(), r = this._recI(), n = this._recs()[r].n, W = this._winS(), N = this._navRange(), S = this._selRows(), o = this._off(r), T = this._recs()[r].T, sel = (this.state || {}).sel;
  var rectSel = sel && sel.kind === 'rect' && S; var vmax = Math.max.apply(null, R.t.concat([R.crit]));
  return { T: T, vmax: vmax, prof: R.t.map(function (v, j) { return { a: j * W, b: (j + 1) * W, v: v }; }), wins: R.t.map(function (v, j) { return { a: j * W, b: (j + 1) * W, flag: R.flag[j], sel: rectSel ? S.indexOf(o + j) >= 0 : false }; }),
    sel: N, focus: !!(this.state || {}).navFocus }; }
_witData() { var W = this._wit(); if (!W) return null; var P = this._plane(), M = this._D().meta, L = this._drawLib(), r = this._recI(), o = this._off(r), n = this._recs()[r].n, real = [];
  for (var j = 0; j < n; j++) real.push(P.real[o + j]);
  if (this._wView() === 'z') { var Zs = W.Z.filter(function (v) { return v !== null && isFinite(v); }), mz = Math.max(1e-9, Math.max.apply(null, Zs.map(Math.abs)));
    return { ext: P.ext, F: W.Z, n: M.grid, m: mz, real: real, ax: this._axNames(this._proj()), levels: [{ segs: L.contour(W.obs, M.grid, P.ext, -W.t_neg), dash: [] }, { segs: L.contour(W.obs, M.grid, P.ext, W.t_pos), dash: [5, 3] }] }; }
  var mg = Math.max(1e-9, Math.max.apply(null, W.g.map(Math.abs)));
  return { ext: P.ext, F: W.g, n: M.grid, m: mg, real: real, ax: this._axNames(this._proj()), levels: [{ segs: L.contour(W.g, M.grid, P.ext, 0), dash: [] }] }; }
_nbrData() { var j = this._chosen(), R = this._R(), th = this._D().theta, p = this._D().meta.p, rows = [];
  for (var k = 0; k < p; k++) rows.push(R.nn[j].map(function (q) { return th[q[0]][k]; }));
  var names = []; for (var i = 0; i < p; i++) names.push(String(i + 1));
  return { dist: R.nn[j].map(function (q) { return q[1]; }), ref: this._X().nn_ref, params: rows, names: names,
    lab: { x: 'distance in the embedding (no unit)', ref: 'simulations\u2019 nearest distance (median)', params: 'their parameters (illustrative)', u: 'parameter index; position in the prior\u2019s range' } }; }
// ------------------------------------------------------------------ legends (the panels' feet: what each mark means, where it is drawn: P9)
_legendItems(withDens) { var C = this._pals()[this._pal()], by = this._colorBy(), self = this, out = [], R = this._recs(), r0 = this._recI(), L = this._drawLib();
  var shown = [0, 1].filter(function (r) { return self._showRec(r); });
  if (by === 'time') { var st = []; for (var i = 0; i < 6; i++) st.push(L.rgb(L.rampRGB(C.seq3.slice(1), i / 5, 0, 1)));
    out.push({ ramp: true, name: 'window start', lo: '0', hi: this._f(R[r0].T, 0) + '\u00a0s', steps: st.map(function (c) { return { c: c }; }) });
    shown.forEach(function (r) { out.push({ ramp: false, label: R[r].name, d: self._shapePath(r === 0 ? 'circle' : 'square'), fill: C.muted, stroke: 'none' }); }); }
  else if (by === 'culture') shown.forEach(function (r) { out.push({ ramp: false, label: R[r].name, d: self._shapePath(r === 0 ? 'circle' : 'square'), fill: r === 0 ? C.accent : C.accent2, stroke: 'none' }); });
  else if (by === 'cond') shown.forEach(function (r) { out.push({ ramp: false, label: R[r].cond, d: self._shapePath(r === 0 ? 'circle' : 'triangle'), fill: r === 0 ? C.accent : C.accent3, stroke: 'none' }); });
  else { var X = this._X(), kf = 0, kn = 0; shown.forEach(function (r) { X.recs[r].flag.forEach(function (f) { if (f) kf++; else kn++; }); });
    out.push({ ramp: false, label: kf + ' flagged', d: self._shapePath('diamond'), fill: C.flag, stroke: 'none' }); out.push({ ramp: false, label: kn + ' not flagged', d: self._shapePath('circle'), fill: 'none', stroke: C.ink }); }
  if (withDens) { var ds = [C.surface].concat(C.seq1).map(function (c) { return { c: c }; }), P = this._plane(), hi = Math.max.apply(null, P.dens);
    out.push({ ramp: true, name: this._D().meta.n_sim + ' simulations', lo: '0', hi: this._sig(hi, 3) + '\u00a0per unit area', steps: ds }); }
  if (withDens && this._ov('nbrs')) out.push({ ramp: false, label: 'nearest simulations', d: self._shapePath('diamond'), fill: 'none', stroke: C.accent3 });
  return out; }
_shapePath(s) { return s === 'square' ? 'M3 3h8v8h-8z' : s === 'triangle' ? 'M7 2l5.5 9.5h-11z' : s === 'diamond' ? 'M7 1.5l5 5.5-5 5.5-5-5.5z' : 'M7 3a4 4 0 1 0 0.01 0z'; }
_witLegend() { var C = this._pals()[this._pal()], W = this._wit(), F = this._D().meta.factors, X = this._X(); if (!W) return [];
  var st = C.div.map(function (c) { return { c: c }; }), d = this._witData();
  if (this._wView() === 'z') return [{ ramp: true, name: 'observed, null sd units', lo: '\u2212' + this._sig(d.m, 3), hi: '+' + this._sig(d.m, 3), steps: st },
    { ramp: false, label: 'beyond the real-dense threshold', line: true, dash: '' }, { ramp: false, label: 'beyond the simulation-dense threshold', line: true, dash: '4 3' },
    { ramp: false, label: 'no colour: null sd below its 5\u00a0% quantile', text: true }];
  return [{ ramp: true, name: 'witness g (no unit)', lo: '\u2212' + this._sig(d.m, 3), hi: '+' + this._sig(d.m, 3), steps: st }, { ramp: false, label: '\u2212 real-dense, + simulation-dense', text: true, plain: true }, { ramp: false, label: 'g = 0', line: true, dash: '' },
    { ramp: false, label: 'bandwidths ' + F.join(', ') + ' \u00d7 ' + this._f(X.med, 3), text: true }]; }
// the rows a foot needs at width w (items packed as the CSS packs them: about 6.2 px a character, 22 px a mark, 110 px a ramp)
_footRows(items, w) { var x = 0, L = items.length ? 1 : 0, inner = w - 24; items.forEach(function (it) { var wd = it.ramp ? (it.name.length + it.lo.length + it.hi.length) * 6.3 + 90 : 24 + (it.label || '').length * 6.3; if (x && x + 14 + wd > inner) { L++; x = wd; } else x += (x ? 14 : 0) + wd; }); return L; }
// ------------------------------------------------------------------ lifecycle
componentDidMount() { this._sizeAll(); this._mounted = true; }
componentDidUpdate() { this._sizeAll(); this._measure(false); this._focusNow(); }
componentWillUnmount() { if (this._ro) { this._ro.disconnect(); this._ro = null; } if (this._cro) { this._cro.disconnect(); this._cro = null; } if (this._rootL && typeof window !== 'undefined') { window.removeEventListener('resize', this._rootL); window.removeEventListener('scroll', this._rootL, true); } this._mounted = false; }
_bump() { this.setState(function (st) { return { v: ((st && st.v) || 0) + 1 }; }); }
_cvRef(view) { var self = this; this._cvR = this._cvR || {};
  if (!this._cvR[view]) this._cvR[view] = function (el) { self._cv = self._cv || {}; var old = self._cv[view];
    if (old && old !== el && old.removeEventListener && view === 'nav') old.removeEventListener('wheel', self._wheel());
    if (el) { self._cv[view] = el; if (view === 'nav' && el.addEventListener) el.addEventListener('wheel', self._wheel(), { passive: false });
      if (typeof window !== 'undefined' && window.ResizeObserver) { if (!self._ro) self._ro = new ResizeObserver(function () { self._sizeAll(); }); self._ro.observe(el.parentElement || el); }
      self._sizeAll(); } else delete self._cv[view]; };
  return this._cvR[view]; }
_centreRef() { var self = this; if (this._ccb) return this._ccb;
  this._ccb = function (el) { if (self._cro) { self._cro.disconnect(); self._cro = null; } if (!el || typeof window === 'undefined' || !window.ResizeObserver) return;
    var m = function () { var r = el.getBoundingClientRect(), o = self._cmeas; if (!o || Math.abs(o.w - r.width) > 0.5 || Math.abs(o.h - r.height) > 0.5) { self._cmeas = { w: r.width, h: r.height }; self._bump(); } };
    self._cro = new ResizeObserver(m); self._cro.observe(el); m(); }; return this._ccb; }
_rootRef() { var self = this; if (!this._rref) this._rref = function (el) { self._root = el; if (el && !self._rootL && typeof window !== 'undefined' && window.addEventListener) { self._rootL = function () { self._measure(true); }; window.addEventListener('resize', self._rootL); window.addEventListener('scroll', self._rootL, true); } }; return this._rref; }
_gearRef() { var self = this; if (!this._gref) this._gref = function (el) { self._gear = el; }; return this._gref; }
_C() { return Object.assign({}, this._pals()[this._pal()], { sans: this._font() + ', system-ui, sans-serif' }); }
// draw every canvas at its box's size (x devicePixelRatio); each drawing returns its geometry for the pointer
_sizeAll() { var cv = this._cv || {}, self = this, L = this._drawLib(), C = this._C(), dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1; this._geo = this._geo || {};
  Object.keys(cv).forEach(function (view) { var el = cv[view], par = el.parentElement || el, r = par.getBoundingClientRect ? par.getBoundingClientRect() : { width: 600, height: 300 };
    var w = Math.max(60, Math.floor(r.width || 600)), h = Math.max(40, Math.floor(r.height || 300));
    if (el.width !== Math.round(w * dpr) || el.height !== Math.round(h * dpr)) { el.width = Math.round(w * dpr); el.height = Math.round(h * dpr); }
    if (el.style) { el.style.width = w + 'px'; el.style.height = h + 'px'; }
    var ctx = el.getContext && el.getContext('2d'); if (!ctx) return; ctx._dpr = dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var g = null;
    if (view === 'map') g = L.map(ctx, w, h, C, self._mapData());
    else if (view === 'test') g = L.test(ctx, w, h, C, self._testData());
    else if (view === 'rank') g = L.rank(ctx, w, h, C, self._rankData());
    else if (view === 'pairs') g = L.pairs(ctx, w, h, C, self._pairsData());
    else if (view === 'path') g = L.path(ctx, w, h, C, self._pathData());
    else if (view === 'nav') g = L.nav(ctx, w, h, C, self._navData());
    else if (view === 'nbrs') g = L.nbrs(ctx, w, h, C, self._nbrData());
    else if (view === 'witness') { var wd = self._witData(); if (wd) g = L.witness(ctx, w, h, C, wd); else { ctx.fillStyle = C.surface; ctx.fillRect(0, 0, w, h); ctx.strokeStyle = C.line; if (ctx.setLineDash) ctx.setLineDash([4, 4]); ctx.strokeRect(46.5, 18.5, Math.max(10, w - 60), Math.max(10, h - 54)); if (ctx.setLineDash) ctx.setLineDash([]); } }   // no plane to lift: the empty frame
    self._geo[view] = g; }); }
// ------------------------------------------------------------------ the map's pointer: hover, click (choose a window), drag (a rectangle)
_xy(ev) { var el = ev && ev.currentTarget, r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: 0, top: 0 }; return [(ev.clientX || 0) - r.left, (ev.clientY || 0) - r.top]; }
_hit(px, py) { var g = (this._geo || {}).map; if (!g) return null; var D = this._mapData(), best = null, bd = 9;
  D.real.forEach(function (m) { var d = Math.hypot(g.Fr.X(m.x) - px, g.Fr.Y(m.y) - py); if (d < bd) { bd = d; best = m; } }); return best; }
_mapH() { if (this._mh) return this._mh; var self = this;
  this._mh = { down: function (ev) { var p = self._xy(ev); self._md = { x: p[0], y: p[1], moved: false }; if (ev.currentTarget && ev.currentTarget.setPointerCapture && ev.pointerId !== undefined) { try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (e) {} } },
    move: function (ev) { var p = self._xy(ev), d = self._md;
      if (d) { if (!d.moved && Math.hypot(p[0] - d.x, p[1] - d.y) > 4) d.moved = true; if (d.moved) { self.setState({ rect: [d.x, d.y, p[0], p[1]], hover: null }); return; } }
      var m = self._hit(p[0], p[1]), s = self.state || {};
      if (m) { var R = self._X().recs[m.rec], key = m.rec + ':' + m.j; if (!s.hover || s.hover.key !== key) self.setState({ hover: { key: key, panel: 'map', x: p[0] + 12, y: Math.max(4, p[1] - 24), text: self._recs()[m.rec].name + ' \u00b7 window ' + (m.j + 1) + ' \u00b7 ' + self._tw(m.j) + ' \u00b7 p ' + self._pv(R.p[m.j]) + (R.flag[m.j] ? ' \u00b7 flagged' : '') } }); }
      else if (s.hover) self.setState({ hover: null }); },
    up: function (ev) { var d = self._md, p = self._xy(ev); self._md = null;
      if (d && d.moved) { var g = (self._geo || {}).map, x0 = Math.min(d.x, p[0]), x1 = Math.max(d.x, p[0]), y0 = Math.min(d.y, p[1]), y1 = Math.max(d.y, p[1]), ids = [];
        if (g) self._mapData().real.forEach(function (m) { var X = g.Fr.X(m.x), Y = g.Fr.Y(m.y); if (X >= x0 && X <= x1 && Y >= y0 && Y <= y1) ids.push(self._off(m.rec) + m.j); });
        self.setState({ rect: null, sel: ids.length ? { kind: 'rect', ids: ids, ex: self._ex(), proj: self._proj() } : null }); return; }
      if (!d) return; var m = self._hit(p[0], p[1]);
      if (m && m.rec === self._recI()) self.setState({ chosen: { rec: m.rec, j: m.j, ex: self._ex() } });
      else if (!m) self.setState({ sel: null, nav: null }); },
    leave: function () { if (!self._md && (self.state || {}).hover) self.setState({ hover: null }); },
    key: function (ev) { var k = ev.key, n = self._recs()[self._recI()].n, j = self._chosen();
      if (k === 'ArrowRight' || k === 'ArrowLeft') { ev.preventDefault && ev.preventDefault(); var jj = Math.max(0, Math.min(n - 1, j + (k === 'ArrowRight' ? 1 : -1))); self.setState({ chosen: { rec: self._recI(), j: jj, ex: self._ex() } }); } } };
  return this._mh; }
// ------------------------------------------------------------------ the time navigator (V5.4, compact form): drag the window, its edges, draw a new one, wheel, double-click
_setNav(a, b, why) { var T = this._recs()[this._recI()].T, m = this._minNav(), len = Math.max(m, Math.min(T, b - a)); a = Math.max(0, Math.min(T - len, a)); var hit = b - a < m - 1e-9 ? 'shortest window: one window, ' + this._f(m, 2) + '\u00a0s' : null;
  this.setState({ nav: { rec: this._recI(), a: a, b: a + len }, sel: null, navLimit: hit || (why || null) }); }
_navH() { if (this._nh) return this._nh; var self = this;
  this._nh = { down: function (ev) { var g = (self._geo || {}).nav; if (!g) return; var p = self._xy(ev), t = g.t(p[0]), N = self._navRange(), xa = g.sx(N.a), xb = g.sx(N.b), mode = Math.abs(p[0] - xa) <= 7 ? 'a' : Math.abs(p[0] - xb) <= 7 ? 'b' : (p[0] > xa && p[0] < xb) ? 'move' : 'new';
      self._nd = { mode: mode, t0: t, a: N.a, b: N.b }; if (ev.currentTarget && ev.currentTarget.setPointerCapture && ev.pointerId !== undefined) { try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (e) {} } },
    move: function (ev) { var d = self._nd, g = (self._geo || {}).nav; if (!d || !g) return; var t = g.t(self._xy(ev)[0]), T = self._recs()[self._recI()].T;
      if (d.mode === 'move') self._setNav(d.a + (t - d.t0), d.b + (t - d.t0));
      else if (d.mode === 'a') self._setNav(Math.min(t, d.b - self._minNav()), d.b);
      else if (d.mode === 'b') self._setNav(d.a, Math.max(t, d.a + self._minNav()));
      else { var a = Math.max(0, Math.min(d.t0, t)), b = Math.min(T, Math.max(d.t0, t)); if (b - a > 0.5) self._setNav(a, b); } },
    up: function () { self._nd = null; },
    dbl: function () { self.setState({ nav: null, sel: null, navLimit: null }); },
    key: function (ev) { var k = ev.key, N = self._navRange(), T = self._recs()[self._recI()].T, st = self._winS(), len = N.b - N.a, sh = !!ev.shiftKey;
      if (k === 'ArrowRight' || k === 'ArrowLeft' || k === 'Home' || k === 'End') { if (ev.preventDefault) ev.preventDefault(); } else return;
      if (k === 'Home') self._setNav(0, len); else if (k === 'End') self._setNav(T - len, T);
      else if (sh) self._setNav(N.a, N.b + (k === 'ArrowRight' ? st : -st)); else self._setNav(N.a + (k === 'ArrowRight' ? st : -st), N.b + (k === 'ArrowRight' ? st : -st)); },
    focus: function () { self.setState({ navFocus: true }); }, blur: function () { self.setState({ navFocus: false }); } };
  return this._nh; }
_wheel() { var self = this; if (!this._wh) this._wh = function (ev) { var g = (self._geo || {}).nav; if (!g) return; if (ev.preventDefault) ev.preventDefault(); var t = g.t(self._xy(ev)[0]), N = self._navRange(), f = ev.deltaY > 0 ? 1.25 : 0.8;
    self._setNav(t - (t - N.a) * f, t + (N.b - t) * f); }; return this._wh; }
// ------------------------------------------------------------------ the tutorials
_tourDo() { var self = this; return {
  setGuided: function () { self.setState({ layer: 'guided', page: null, zoom: null, preset: null }); },
  setStandard: function () { self.setState({ layer: 'standard', preset: 'Overview', arr: null, slots: null }); },
  setExpert: function () { self.setState({ layer: 'expert' }); },
  projContrast: function () { self.setState({ proj: 'contrast' }); },
  projTsne: function () { self.setState({ layer: self._li() < 2 ? 'expert' : self._layer(), proj: 'tsne' }); },
  projPca: function () { self.setState({ proj: 'pca' }); },
  exBulk: function () { self.setState({ ex: 'bulk' }); }, exSupport: function () { self.setState({ ex: 'support' }); },
  exCollapsed: function () { self.setState({ ex: 'collapsed' }); }, exWell: function () { self.setState({ ex: 'well' }); },
  colorFlag: function () { self.setState({ colorBy: 'flag' }); },
  presetStructure: function () { self.setState({ preset: 'Structure', arr: null, slots: null }); },
  presetWitness: function () { self.setState({ layer: self._li() < 2 ? 'expert' : self._layer(), preset: 'Witness', arr: null, slots: null }); },
  presetOverview: function () { self.setState({ preset: 'Overview', arr: null, slots: null }); },
  presetStructureR: function () { self.setState({ preset: 'Structure', arr: null, slots: null }); },
  moreMap: function () { self.setState({ more: 'map' }); }, moreClose: function () { self.setState({ more: null }); },
  presetNeighbours: function () { self.setState({ preset: 'Neighbours', arr: null, slots: null }); },
  witnessNull: function () { self.setState({ wView: 'z' }); },
  navSome: function () { self._setNav(102.4, 143.36); },
  rectSome: function () { var r = self._recI(), o = self._off(r), ids = []; for (var j = 20; j < 28; j++) ids.push(o + j); self.setState({ sel: { kind: 'rect', ids: ids, ex: self._ex(), proj: self._proj() } }); },
  chooseFar: function () { var R = self._R(), b = 0; R.t.forEach(function (v, j) { if (v > R.t[b]) b = j; }); self.setState({ chosen: { rec: self._recI(), j: b, ex: self._ex() }, ov: Object.assign({}, (self.state || {}).ov, { nbrs: true }) }); },
  openSettings: function () { self.setState({ setOn: true }); }, closeSettings: function () { self.setState({ setOn: false }); },
  openPage: function () { self.setState({ page: 'settings' }); }, openArrange: function () { self.setState({ page: 'arrange' }); }, closePage: function () { self.setState({ page: null }); },
  collapseMap: function () { self.setState({ rm: Object.assign({}, self._rm(), { map: false }) }); }, openMap: function () { self.setState({ rm: Object.assign({}, self._rm(), { map: true, open: true }), page: null }); },
  expandMap: function () { self.setState({ zoom: 'map' }); }, back: function () { self.setState({ zoom: null }); },
  infoMap: function () { self.setState({ info: 'map' }); }, infoTest: function () { self.setState({ info: 'test' }); } }; }
_tourOk() { var self = this, s = function () { return self.state || {}; }; return {
  isGuided: function () { return self._layer() === 'guided'; }, isStandard: function () { return self._li() >= 1; }, isExpert: function () { return self._li() >= 2; },
  isContrast: function () { return self._proj() === 'contrast'; }, isTsne: function () { return self._proj() === 'tsne'; }, isPca: function () { return self._proj() === 'pca'; },
  isBulk: function () { return self._ex() === 'bulk'; }, isSupport: function () { return self._ex() === 'support'; }, isCollapsed: function () { return self._ex() === 'collapsed'; }, isWell: function () { return self._ex() === 'well'; },
  isFlag: function () { return self._colorBy() === 'flag'; }, hasPairs: function () { return self._vis().indexOf('pairs') >= 0; }, hasWitness: function () { return self._vis().indexOf('witness') >= 0; },
  hasRank: function () { return self._vis().indexOf('rank') >= 0; }, moreOpen: function () { return s().more === 'map'; }, moreClosed: function () { return !s().more; },
  hasNbrs: function () { return self._vis().indexOf('nbrs') >= 0; }, isNull: function () { return self._wView() === 'z'; },
  navSet: function () { var S = self._selRows(); return !!S && (s().sel || {}).kind !== 'rect'; }, rectSet: function () { return (s().sel || {}).kind === 'rect'; },
  nbrsOn: function () { return self._ov('nbrs'); }, setOpen: function () { return !!s().setOn; }, setClosed: function () { return !s().setOn; },
  pageOpen: function () { return self._page() === 'settings'; }, arrOpen: function () { return self._page() === 'arrange'; }, pageClosed: function () { return !self._page(); },
  mapCollapsed: function () { return !self._rm().map; }, mapOpen: function () { return self._rm().map && self._rmShown(); },
  zoomed: function () { return self._zoomP() === 'map'; }, notZoomed: function () { return !self._zoomP(); }, infoMap: function () { return s().info === 'map'; }, infoTest: function () { return s().info === 'test'; } }; }
_measure() { var s = this.state || {}, st = s.tour, R = this._tourRt(), step = st && R.step(this._tours(), st), root = this._root;
  if (!step || !root || !root.querySelector) { if (s.ring) this.setState({ ring: null }); return; }
  var key = st.id + ':' + st.i, el = root.querySelector('[data-tour="' + step.target + '"]'); if (!el) { if (s.ring) this.setState({ ring: null }); return; }
  if (this._scrolled !== key && el.scrollIntoView) { this._scrolled = key; try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} }
  var r = el.getBoundingClientRect(), vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, vh = (typeof window !== 'undefined' && window.innerHeight) || 900;
  var ring = { x: Math.round(r.left) - 4, y: Math.round(r.top) - 4, w: Math.round(r.width) + 8, h: Math.round(r.height) + 8, vw: vw, vh: vh, key: key }, o = s.ring;
  if (!o || o.key !== key || Math.abs(o.x - ring.x) > 0.5 || Math.abs(o.y - ring.y) > 0.5 || Math.abs(o.w - ring.w) > 0.5 || Math.abs(o.h - ring.h) > 0.5 || o.vw !== vw || o.vh !== vh) this.setState({ ring: ring }); }
_coachSlot(ring) { var vw = ring ? ring.vw : 1440, vh = ring ? ring.vh : 900, slots = [{ x: Math.round((vw - 500) / 2), y: vh - 290, w: 500, h: 250 }, { x: Math.round((vw - 500) / 2), y: 64, w: 500, h: 250 }, { x: 64, y: 64, w: 360, h: 290 }, { x: vw - 376, y: 64, w: 360, h: 290 }, { x: 64, y: vh - 330, w: 360, h: 290 }];
  var hit = function (a) { return ring && a.x < ring.x + ring.w && ring.x < a.x + a.w && a.y < ring.y + ring.h && ring.y < a.y + a.h; };
  for (var i = 0; i < slots.length; i++) if (!hit(slots[i])) return slots[i]; return slots[slots.length - 1]; }
_focusNow() { var f = this._focusReq; if (!f) return; this._focusReq = null; var root = this._root; if (!root || !root.querySelector) return; var el = root.querySelector(f); if (el && el.focus) { try { el.focus(); } catch (e) {} } }
// ------------------------------------------------------------------ keyboard: Escape closes the innermost thing open
_onKey() { var self = this; if (!this._ok) this._ok = function (ev) { if (ev.key !== 'Escape') return; var s = self.state || {};
    if (s.setOn) { self._focusReq = '#settings-open'; self.setState({ setOn: false }); return; }
    if (s.recMenu) { self.setState({ recMenu: false }); return; } if (s.more) { self.setState({ more: null }); return; } if (s.info) { self.setState({ info: null }); return; }
    if (self._page()) { self.setState({ page: null }); return; } if (s.zoom) { self.setState({ zoom: null }); return; } if (s.sel || s.nav) self.setState({ sel: null, nav: null }); };
  return this._ok; }
_setKey() { var self = this; if (!this._sk) this._sk = function (ev) { if (ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp') return; var root = self._root; if (!root || !root.querySelectorAll) return;
    var items = Array.prototype.slice.call(root.querySelectorAll('#settings-menu .wb-seti')), i = items.indexOf(typeof document !== 'undefined' ? document.activeElement : null);
    if (ev.preventDefault) ev.preventDefault(); var n = items.length; if (!n) return; var k = i < 0 ? 0 : (i + (ev.key === 'ArrowDown' ? 1 : -1) + n) % n; items[k].focus(); };
  return this._sk; }
// ------------------------------------------------------------------ the render values
_chips(list, cur, set, extra) { return list.map(function (q) { var on = q[0] === cur; return Object.assign({ label: q[1], on: on, dis: false, tour: 'chip-' + q[0], pick: function () { set(q[0]); }, bg: on ? 'var(--sel)' : 'transparent', fg: 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)' }, extra ? extra(q) : {}); }); }
_icon(k) { return { settings: 'M3 5h14 M3 10h14 M3 15h14 M7 3v4 M13 8v4 M9 13v4', arrange: 'M3 3h6v6h-6z M11 3h6v6h-6z M3 11h6v6h-6z M11 11h6v6h-6z', map: 'M4 15c2-6 5-9 12-10 M6 7a1 1 0 1 0 0.01 0z M12 12a1 1 0 1 0 0.01 0z M15 15a1 1 0 1 0 0.01 0z', view: 'M2 10c3-5 13-5 16 0c-3 5-13 5-16 0z M10 8a2 2 0 1 0 0.01 0z' }[k]; }
renderVals() {
  var self = this, s = this.state || {}, g = this._GEO(), li = this._li(), L = this._layer(), pals = this._pals(), pk = this._pal(), D = this._D(), M = D.meta, X = this._X(), r0 = this._recI(), rec = this._recs()[r0];
  var exOn = this._explainOn(), C = this._cbox(), page = this._page(), P = this._PANELS(), AV = this._AVAIL(), zoom = this._zoomP();
  // ---- the top bar and the settings menu (V1)
  var setLayers = this._LAYERS().map(function (q) { return { id: 'settings-layer-' + q[0], label: q[1], hint: q[2], on: q[0] === L, mark: q[0] === L ? '\u25cf' : '', pick: function () { self.setState({ layer: q[0], preset: null, arr: null, slots: null, zoom: null, more: null }); } }; });
  var setPals = Object.keys(pals).map(function (k) { var p = pals[k]; return { id: 'settings-palette-' + k, label: p.label, on: k === pk, mark: k === pk ? '\u25cf' : '', ground: p.ground, accent: p.accent, pick: function () { self.setState({ pal: k }); } }; });
  // ---- the rail
  var railItems = this._PAGES().map(function (q) { var on = page === q[0]; return { tour: 'rail-' + q[0], label: q[1], on: on, icon: self._icon(q[0]), col: on ? 'var(--accent)' : 'var(--muted)', bar: on ? 'var(--accent)' : 'transparent', pick: function () { self.setState({ page: on ? null : q[0], more: null }); } }; });
  // ---- the panels
  var rects = this._rects(C.w, C.h), selR = this._selRows(), hov = s.hover || null;
  var panels = rects.map(function (r) { var id = r.panel, R0 = P[id], w = r.w - 2 * g.pad - 2, line = '', chip = '', items = [], view = null, empty = '', avail = R0.avail;
    if (id === 'map') { var fd = self._planeFid(self._proj()); chip = fd.chip; line = self._trustLine(self._proj()); items = self._legendItems(true); }
    else if (id === 'test') { var RR = self._R(); chip = 'p\u00a0' + self._pv(RR.p_group) + ' \u00b7 ' + RR.k_flag + ' of ' + RR.t.length + ' flagged'; line = self._testVerdict(r0); }
    else if (id === 'rank') { chip = 'effective rank ' + self._f(X.rank_sim, 1) + ' / ' + self._f(self._R().rank_real, 1) + ' of ' + M.E; line = self._rankVerdict(); }
    else if (id === 'pairs') { var fr = X.pcs.frac.reduce(function (a, b) { return a + b; }, 0); chip = 'four leading directions \u00b7 ' + self._pct(fr); line = self._pairsVerdict(); items = [{ ramp: false, label: M.n_sim + ' simulations', d: 'M7 5.5a1.5 1.5 0 1 0 0.01 0z', fill: 'var(--muted)', stroke: 'none' }].concat(self._legendItems(false)); }
    else if (id === 'path') { var pp0 = self._proj(), PP0 = X.planes[pp0]; chip = pp0 === 'tsne' ? 't-SNE, non-linear' : (pp0 === 'pca' ? 'PCA' : 'contrast') + ' \u00b7 ' + self._pct(PP0.var_frac); line = self._pathVerdict(); items = self._vis().indexOf('map') < 0 ? self._legendItems(false) : []; }
    else if (id === 'nbrs') { var jj = self._chosen(); chip = 'window ' + (jj + 1) + ' \u00b7 ' + self._tw(jj); line = self._nbrVerdict() + ' Traces: not available yet: they need the simulated bank\u2019s windows, which the model file does not hold.'; }
    else if (id === 'witness') { var W = self._wit(); if (W) { chip = 'slice fidelity ' + self._f(W.rho, 2); line = self._witVerdict(); items = self._witLegend(); } else { chip = 't-SNE has no inverse map'; empty = 'The witness is evaluated on a linear plane lifted back into the embedding; t-SNE has none. Choose the PCA or the contrast plane.'; }
      view = [['g', 'Witness'], ['z', 'Against the null']].map(function (q) { var on = self._wView() === q[0]; return { label: q[1], on: on, dis: !W, tour: 'wview-' + q[0], pick: function () { self.setState({ wView: q[0] }); }, bg: on ? 'var(--sel)' : 'transparent', fg: 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)' }; }); }
    items = items.map(function (it) { return Object.assign({ isRamp: !!it.ramp, isMark: !it.ramp && !it.line && !it.text, isLine: !!it.line, isText: !!it.text, d: '', fill: 'none', stroke: 'none', dash: '', label: '', name: '', lo: '', hi: '', steps: [] }, it); });
    var lineH0 = 0, footH = items.length ? g.footRow * self._footRows(items, w) + 2 : 0, navH = id === 'path' ? g.navH : 0;
    // the head (R4, V10.2): the title in full, the view switch, "i", the options and Expand always; the availability
    // always, in its short form when the head is narrow; the number (fidelity or verdict) in full when it fits, else cut
    // with an ellipsis on the panels whose fidelity belongs in the head (the maps), else left to the verdict line
    var narrow = w < 470, moreOn = s.more === id, room = w - (14 + R0.title.length * 7.4 + (view ? 178 : 0) + 32 + (R0.opts ? 32 : 0) + 62 + 6 * (narrow ? 4 : 8));
    var SHORT = { here: 'computed here', cluster: 'from the cluster', none: 'not available yet' }, needChip = chip.length * 6.65 + 8;
    var hasProv = room >= needChip + AV[avail].length * 5.8 + 8;
    if (!hasProv && room < needChip + SHORT[avail].length * 5.8 + 8) { if (chip && id !== 'test' && id !== 'rank' && id !== 'nbrs' && id !== 'pairs') line = chip + '. ' + line; chip = ''; }   // the number moves to the line under the head
    var lineH = g.lineH * self._lines(line, w) + 6;
    var opts = [];
    if (moreOn && id === 'map') opts = [{ title: 'Projection', chips: self._chips(self._PROJ().filter(function (q) { return q[0] !== 'tsne' || li >= 2; }), self._proj(), function (v) { self.setState({ proj: v }); }) }, { title: 'Colour by', chips: self._chips(self._COLOR(), self._colorBy(), function (v) { self.setState({ colorBy: v }); }) }];
    if (moreOn && id === 'witness') opts = [{ title: 'Field', chips: self._chips([['g', 'Witness'], ['z', 'Against the null']], self._wView(), function (v) { self.setState({ wView: v }); }) }, { title: 'Projection', chips: self._chips(self._PROJ().filter(function (q) { return q[0] !== 'tsne'; }), self._proj(), function (v) { self.setState({ proj: v }); }) }];
    return { id: id, tour: 'panel-' + id, title: R0.title, l: r.x + g.inset, t: r.y + g.inset, w: r.w, h: r.h, hdrCls: narrow ? 'wb-ph wb-phn' : 'wb-ph', chip: chip, hasChip: !!chip, prov: hasProv ? AV[avail] : SHORT[avail], provFull: AV[avail], hasProv: true, provTour: 'avail-' + id, availCol: avail === 'none' ? 'var(--flag)' : 'var(--muted)',
      line: line, lineH: lineH, lineTour: 'verdict-' + id, hasView: !!view, viewChips: view || [], items: items, hasFoot: items.length > 0, footH: footH, footTour: 'foot-' + id,
      isPath: id === 'path', navH: navH, hasEmpty: !!empty, empty: empty, setCanvas: self._cvRef(id), cvTour: 'cv-' + id, cvAria: R0.title + '. ' + line,
      hasOpts: R0.opts, moreOn: moreOn, moreTour: 'more-' + id, moreAria: 'Options of ' + R0.title, more: function () { self.setState({ more: moreOn ? null : id, info: null }); }, opts: opts,
      infoTour: 'info-' + id, infoAria: 'About ' + R0.title, infoOn: s.info === id, info: function () { self.setState({ info: s.info === id ? null : id, more: null, exId: null }); },
      expTour: 'expand-' + id, expLabel: zoom === id ? 'Back' : 'Expand', expandAria: zoom === id ? 'Back to the panels' : 'Expand ' + R0.title, expand: function () { self.setState({ zoom: zoom === id ? null : id, more: null }); },
      isMap: id === 'map', notMap: id !== 'map', mapH: self._mapH(), cursor: id === 'map' ? 'crosshair' : 'default', hasHover: !!(hov && hov.panel === id), hoverX: hov ? hov.x : 0, hoverY: hov ? hov.y : 0, hoverText: hov ? hov.text : '',
      popTop: (g.hdrH + 2) + 'px' }; });
  var notPlaced = this._panelIds().filter(function (p) { return self._vis().indexOf(p) < 0; });
  // ---- the navigator's overlay (the window as a focusable two-thumb range, ARIA values in seconds)
  var N = this._navRange(), T = rec.T;
  // ---- the right menu
  var rm = this._rm(), rmShown = this._rmShown();
  var recToggles = this._recs().map(function (q, r) { var on = self._showRec(r), dis = r === r0; return { label: q.name + (r === r0 ? ' (open)' : ''), sub: q.n + ' windows \u00b7 ' + q.cond, on: on, dis: dis, tour: 'arr-rec-' + (r + 1), cls: on ? 'on' : '', tick: on ? '\u2713' : '', go: function () { if (!dis) self.setState({ other: !on }); } }; });
  var ovToggles = li >= 1 ? [['path', 'Path in time (the open recording)'], ['nbrs', 'Nearest simulations of the chosen window']].map(function (q) { var on = self._ov(q[0]); return { label: q[1], on: on, dis: false, tour: 'ov-' + q[0], cls: on ? 'on' : '', tick: on ? '\u2713' : '', go: function () { var o = Object.assign({}, (self.state || {}).ov || {}); o[q[0]] = !on; self.setState({ ov: o }); } }; }) : [];
  var panelToggles = this._panelIds().map(function (p) { var on = self._vis().indexOf(p) >= 0; return { label: P[p].title, on: on, dis: !!zoom, tour: 'show-' + p, cls: on ? 'on' : '', tick: on ? '\u2713' : '', go: function () { self._togglePanel(p); } }; });
  var presetChips = this._presetNames().map(function (k) { var on = self._presetK() === k; return { label: k, tour: 'preset-' + k.toLowerCase().replace(/ /g, '-'), on: on, dis: false, pick: function () { self._pickPreset(k); }, bg: on ? 'var(--sel)' : 'transparent', fg: 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)' }; });
  var exChips = this._chips(this._EXAMPLES(), this._ex(), function (v) { self.setState({ ex: v, sel: null, chosen: null, rect: null }); });
  var projChips = this._chips(this._PROJ().filter(function (q) { return q[0] !== 'tsne' || li >= 2; }), this._proj(), function (v) { self.setState({ proj: v, sel: null }); }, function (q) { return q[0] === 'tsne' ? { label: 't-SNE (non-linear)' } : {}; });
  var colChips = this._chips(this._COLOR(), this._colorBy(), function (v) { self.setState({ colorBy: v }); });
  var rmStrip = [['rmenu-map-icon', 'Map', 'map'], ['rmenu-view-icon', 'View', 'view']].map(function (q) { return { id: q[0], label: q[1], icon: self._icon(q[2]), pick: function () { var o = {}; o[q[2]] = true; self.setState({ rm: Object.assign({}, self._rm(), o, { open: true }), page: null }); } }; });
  // ---- the arrangement page (G6)
  var A = this._ARRS().arrangements, an = this._arrNow(), slotSel = s.slotSel || null, cw = C.w || 1, ch = C.h || 1;
  var miniSlots = this._slotFracs(A[an.arr]).map(function (q) { var p = an.slots[q.slot] || null, on = slotSel === q.slot; return { l: q.x * 100, t: q.y * 100, w: q.w * 100, h: q.h * 100, label: p ? P[p].title : '+', full: !!p, tour: 'mini-' + q.slot,
    aria: 'Slot ' + q.slot.slice(1) + (p ? ', ' + P[p].title : ', empty') + (A[an.arr].wide_slots.indexOf(q.slot) >= 0 ? ', wide' : ''), on: on, bd: on ? 'var(--accent)' : 'var(--line)', pick: function () { self.setState({ slotSel: on ? null : q.slot }); }, clear: function () { self._assign(q.slot, null); } }; });
  var thumbs = Object.keys(A).map(function (k) { var on = an.arr === k; return { tour: 'thumb-' + k, aria: A[k].title, title: A[k].title, on: on, bd: on ? 'var(--accent)' : 'var(--line)', pick: function () { self._pickArr(k); },
    cells: self._slotFracs(A[k]).map(function (q) { return { l: q.x * 100, t: q.y * 100, w: q.w * 100, h: q.h * 100 }; }) }; });
  var panelList = this._panelIds().map(function (p) { var fits = !slotSel || self._fits(an.arr, slotSel, p), placed = self._vis().indexOf(p) >= 0; return { title: P[p].title, tour: 'arr-panel-' + p, dis: !slotSel || !fits, op: slotSel && !fits ? 0.4 : 1, tip: fits ? '' : 'needs a wide place', note: placed ? 'placed' : 'not placed', hasNote: true, pick: function () { if (slotSel) self._assign(slotSel, p); } }; });
  // ---- Settings page (rail): the recording, the model, the computation's fixed values (read-only)
  var ro = function (name, value, info, key) { return { name: name, value: value, hasInfo: exOn && !!info, info: info || { aria: '', on: false, go: function () {} }, showKey: li >= 3 && !!key, key: key || '' }; };
  var infoBtn = function (id, panel) { var on = s.info === (panel || id); return { aria: 'About ' + id, on: on, go: function () { self.setState({ info: on ? null : (panel || id), exId: null }); } }; };
  var exBtn = function (id) { var on = s.exId === id; return { aria: 'Explain: ' + self._explain(id, L).name, on: on, go: function () { self.setState({ exId: on ? null : id, info: null }); } }; };
  var setGroups = [{ title: 'Recording', tour: 'set-recording', rows: [ro('Open recording', rec.name, exBtn('selected_recording'), 'windows.npz ids'), ro('Windows', rec.n + ' of ' + this._f(M.win_s, 2) + '\u00a0s (' + M.W + ' bins of ' + M.w_size + '\u00a0s)', null, 'W, w_size_s'), ro('Duration', this._f(rec.T, 1) + '\u00a0s', null, ''), ro('Results folder', this._MODEL().results, null, 'out_dir of the run')] },
    { title: 'Model', tour: 'set-model', rows: [ro('Model file', this._MODEL().file, exBtn('model_file'), 'bundle.EXTENSION'), ro('Encoder shown', this._ckpt() + ' (member 1 of ' + this._MODEL().M + ')', exBtn('members'), 'MEMBER_FILE'), ro('Embedding size', String(M.E), exBtn('embedding_size'), 'd_z'), ro('Simulations', M.n_sim + ' held out (' + M.n_fit + ' reference, ' + M.n_pool + ' for the null)', null, 'evaluation/gate.safetensors')] }];
  if (li >= 1) setGroups.push({ title: 'Computation', tour: 'set-computation', rows: [ro('Kernel bandwidths', M.factors.join(', ') + ' \u00d7 ' + this._f(X.med, 3) + ' (median distance)', infoBtn('the test', 'test'), 'bandwidth_grid factors'), ro('Test level', String(M.alpha), infoBtn('the test', 'test'), 'alpha'),
    ro('Null draws (witness)', String(M.B) + ', ' + M.picks + ' window picks', infoBtn('the witness', 'witness'), 'n_null, n_window_choices'), ro('Trustworthiness', 'k = ' + M.k_trust + ' neighbours', infoBtn('the map', 'map'), 'n_neighbors'), ro('t-SNE', 'perplexity ' + M.perplexity + ', seed ' + M.seed, infoBtn('the map', 'map'), 'perplexity, random_state'), ro('Neighbours', 'k = ' + M.k_nn + ', Euclidean', infoBtn('the neighbours', 'nbrs'), '')] });
  // ---- the explanation card: a panel's "i" (its information) or a shared id's explanation; in the open sheet's foot
  // when a sheet is open, else above the status bar (C14)
  var card = s.info ? this._info(s.info) : s.exId ? this._explain(s.exId, L) : null;
  // ---- the status bar
  var RR0 = this._R(), sbVerdict = RR0.p_group < M.alpha ? 'discrepant' : RR0.k_flag > RR0.k_crit ? 'windows flagged' : 'consistent';
  // ---- the tours
  var TR = this._tourRt(), TT = this._tours(), tv = TR.view(TT, s.tour, L, s.tour ? !!(function () { var st = TR.step(TT, s.tour); return !st || !st.expect || (self._tourOk()[st.expect] || function () { return false; })(); })() : false);
  var ring = s.ring, cs = this._coachSlot(ring), tourItems = TR.list(TT).map(function (t) { return Object.assign({}, t, { start: function () { var T0 = TR.find(TT, t.id), st0 = T0.steps[0]; self.setState({ info: null, more: null, setOn: false, exId: null }); if (st0.action) self._tourDo()[st0.action](); self.setState({ tour: { id: t.id, i: 0 }, page: null }); } }); });
  return {
    rootCls: 'wb pal-' + pk + (this._font() === 'Lora' ? ' font-lora' : '') + (this._paused() ? ' wb-still' : ''), setRoot: this._rootRef(), onKey: this._onKey(), geo: g,
    modelName: this._MODEL().file, ckptLine: 'conditional on the encoder ' + this._ckpt(), recName: rec.name, recMenuOn: !!s.recMenu, toggleRec: function () { self.setState({ recMenu: !s.recMenu }); },
    recList: this._recs().map(function (q, r) { return { name: q.name, info: q.n + ' windows \u00b7 ' + self._f(q.T, 1) + '\u00a0s', on: r === r0, bg: r === r0 ? 'var(--sel)' : 'transparent', pick: function () { self.setState({ rec: r, recMenu: false, sel: null, nav: null, chosen: null }); } }; }),
    layerName: this._LAYERS()[li][1], setOn: !!s.setOn, setGear: this._gearRef(), toggleSet: function () { if (s.setOn) self._focusReq = '#settings-open'; self.setState({ setOn: !s.setOn }); }, closeSet: function () { self._focusReq = '#settings-open'; self.setState({ setOn: false }); },
    setKey: this._setKey(), setLayers: setLayers, setPals: setPals, setExplainOn: exOn, setExplainLabel: exOn ? 'on' : 'off', setExplain: function () { self.setState({ explain: !exOn }); },
    setMotionOn: !this._paused(), setMotionLabel: this._paused() ? 'off' : 'on', setMotion: function () { self.setState({ paused: !self._paused() }); },
    railItems: railItems, toursOn: page === 'tours', toursBar: page === 'tours' ? 'var(--accent)' : 'transparent', toggleTours: function () { self.setState({ page: page === 'tours' ? null : 'tours' }); },
    sheetOn: !!page, sheetW: this._sheetW(), sheetTitle: page === 'tours' ? 'Tutorials' : page ? this._PAGES().filter(function (q) { return q[0] === page; })[0][1] : '', closeSheet: function () { self.setState({ page: null }); },
    pgSettings: page === 'settings', pgArrange: page === 'arrange', pgTours: page === 'tours', setGroups: setGroups,
    showExSheet: !!(card && page), showExBar: !!(card && !page), barBottom: g.barH + 6, cardTitle: card ? card.name : '', cardSections: card ? card.sections.map(function (q) { return { label: q.label, textS: self._segs(q.text) }; }) : [],
    cardClose: function () { self.setState({ info: null, exId: null }); },
    miniSlots: miniSlots, miniAspect: Math.round(100 * ch / cw), thumbs: thumbs, panelList: panelList, presetChips: presetChips, slotSelLabel: slotSel ? 'slot ' + slotSel.slice(1) + ' chosen: pick a panel' : 'pick a slot',
    resetArr: function () { self.setState({ preset: null, arr: null, slots: null, slotSel: null }); }, mineDis: !s.mine, pickMine: function () { if (s.mine) self.setState({ preset: 'mine', arr: null, slots: null }); }, mineBd: this._presetK() === 'mine' ? 'var(--accent)' : 'var(--line)',
    showArrJson: li >= 2, arrJson: JSON.stringify({ layout: 'embeddings', arrangement: an.arr, slots: an.slots }, null, 1),
    tourItems: tourItems, setCentre: this._centreRef(), panels: panels, noPanels: panels.length === 0, openArrange: function () { self.setState({ page: 'arrange' }); },
    hasNotPlaced: notPlaced.length > 0 && li >= 1 && !zoom, notPlacedText: notPlaced.length ? 'Not placed: ' + notPlaced.map(function (p) { return P[p].title; }).join(', ') : '',
    navRef: this._cvRef('nav'), navH: this._navH(), navAria: 'Time window of ' + rec.name + ': from ' + this._f(N.a, 2) + ' s to ' + this._f(N.b, 2) + ' s', navMin: 0, navMax: this._f(T, 2), navA: this._f(N.a, 2), navB: this._f(N.b, 2),
    navText: this._f(N.a, 1) + '\u2013' + this._f(N.b, 1) + '\u00a0s' + (N.a <= 1e-9 && N.b >= T - 1e-9 ? ' (the whole recording)' : ''), navLimit: s.navLimit || '', hasNavLimit: !!s.navLimit,
    rmOpen: rm.open && rmShown, rmClosed: !(rm.open && rmShown), rmW: this._rmW(), rmToggle: function () { self.setState({ rm: Object.assign({}, rm, { open: !rm.open }), page: rm.open ? page : null }); }, rmToggleAria: rm.open && rmShown ? 'Collapse the menu' : 'Open the menu',
    rmMapOn: rm.map, rmMapT: function () { self.setState({ rm: Object.assign({}, rm, { map: !rm.map }) }); }, rmMapChev: rm.map ? '\u2212' : '+', rmViewOn: rm.view, rmViewT: function () { self.setState({ rm: Object.assign({}, rm, { view: !rm.view }) }); }, rmViewChev: rm.view ? '\u2212' : '+',
    rmMapFlex: rm.map ? '1 1 auto' : '0 0 auto', rmViewFlex: rm.view ? '1 1 auto' : '0 0 auto', rmIcon: { map: this._icon('map'), view: this._icon('view') }, rmStrip: rmStrip,
    projChips: projChips, colChips: colChips, recToggles: recToggles, simLine: M.n_sim + ' held-out simulations', hasOv: ovToggles.length > 0, ovToggles: ovToggles,
    exChips: exChips, panelToggles: panelToggles, presetChipsV: presetChips, openArrange2: function () { self.setState({ page: 'arrange' }); },
    projNote: exOn ? (this._proj() === 'tsne' ? 't-SNE is non-linear: computed on the cluster, stored, with no inverse map.' : 'A linear plane through the pooled cloud.') : '', hasProjNote: exOn,
    sbRec: rec.name + ' \u00b7 ' + rec.n + ' windows \u00b7 ' + this._f(rec.T, 1) + '\u00a0s', sbEx: 'example: ' + this._EXAMPLES().filter(function (q) { return q[0] === self._ex(); })[0][1].toLowerCase(), sbData: s.tour ? 'tutorial data' : 'illustrative data',
    sbVerdict: 'test: ' + sbVerdict, sbVerdictCol: sbVerdict === 'consistent' ? 'var(--ok)' : 'var(--flag)', openTest: function () { self.setState({ info: 'test' }); },
    ringOn: !!(tv.on && ring), ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0,
    tourOn: tv.on, coachX: cs.x, coachY: cs.y, coachW: cs.w, coachH: cs.h, tTitle: tv.title, tCount: tv.count, tStepTitle: tv.stepTitle, tTextS: this._segs(tv.text), tWaiting: tv.waiting, tHasAction: tv.hasAction, tCanBack: tv.on && !tv.isFirst, tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast,
    tDo: function () { var st = TR.step(TT, s.tour); if (st && st.action) self._tourDo()[st.action](); }, tBack: function () { self.setState({ tour: TR.prev(TT, s.tour) }); }, tNext: function () { self.setState({ tour: TR.next(TT, s.tour) }); }, tEnd: function () { self.setState({ tour: null, ring: null, info: null, more: null }); }
  }; }
_exView(e) { var self = this; if (!e) return { title: '', titleS: [], sections: [] }; return { title: e.name, titleS: this._segs(e.name), sections: e.sections.map(function (q) { return { label: q.label, textS: self._segs(q.text) }; }) }; }
_segs(text) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; text = String(text == null ? '' : text);
  while ((m = re.exec(text)) !== null) { if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false }); out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false }); return out; }
}
