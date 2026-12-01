class Component extends DCLogic {
// The Posteriors layout (contract V10, D-238 item 4): what the posterior of one recording says, the misspecification
// check first. The family of the Processing layout (frames/processing/): the top bar with the settings menu (V1), the
// left rail and its pages (Arrangement, Tutorials), panels as windows arranged by presets (G6, D-223 V1), a right menu
// in stacked cards ("Inference": the span with the compact time navigator, the draws, the seed, Run, the route of V8.2;
// "View"). What each panel shows is docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md, section 2, row by row. The data are
// ILLUSTRATIVE (post_data.py): the page samples them with its seeded generator and computes every number it draws
// (post_core.js); before a run the posterior panels show their empty state.
// ------------------------------------------------------------------ the inlined libraries
_core() { if (this._K) return this._K;
/*POST_CORE*/
  this._K = postCore(this._data()); return this._K; }
_drawLib() { if (this._DL) return this._DL;
/*POST_DRAW*/
/*LOGO_SPINNER*/
  this._DL = { pd: postDraw(), spin: logoSpinner }; return this._DL; }
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer); }
_data() { if (!this._DA) this._DA = /*DATA*/; return this._DA; }
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
_pals() { if (!this._PL) { var J = /*PALS*/, out = {}; J.order.forEach(function (k) { out[k] = Object.assign({ label: k.charAt(0).toUpperCase() + k.slice(1) }, J.palettes[k]); }); this._PL = out; } return this._PL; }
_ARRS() { if (!this._AR) this._AR = /*ARRS*/; return this._AR; }
_tourRt() { if (this._TRT) return this._TRT;
/*TOUR_RT*/
  this._TRT = { list: tourList, find: tourFind, step: tourStep, view: tourView, next: tourNext, prev: tourPrev }; return this._TRT; }
_tours() { if (!this._TR) this._TR = /*TOURS*/; return this._TR; }
// ------------------------------------------------------------------ the panels (the note's section 2, one row each)
// avail: 'here' (computed by the tool from the draws: "computed here", or "loaded from the cluster's results" when the
// run went to the cluster), 'cluster' (the pipeline computes it: loaded), 'none' (not available yet, with the reason).
// min: the first layer that shows it (Guided the verdict and the main pictures, Standard every main panel, Expert the
// per-member and the experimental ones; Author everything with the keys).
_PANELS() { return {
  misspec: { title: 'Misspecification check', min: 0, shape: 'free', avail: 'here', why: 'A posterior for data the simulator cannot produce can be silently wrong: check before reading it.',
    src: 'Deistler et al., practical guide, sec. 3.4 "Checking for model misspecification" (out-of-distribution detection in the embedding\u2019s space); Schmitt et al., sec. 3.4, Fig. 8a.',
    code: 'The gate of the tool\u2019s inference: each window\u2019s statistic T against N_null simulated windows, p = (1 + #{T_null \u2265 T}) / (1 + N_null), flagged when p < alpha; the share flagged read against the size band of a calibrated gate.',
    keys: 'infer(): gate.alpha, gate.n_flagged, gate.share_flagged, gate.flag, gate.p; window_posteriors(): gate_T, gate_p, flag; the evaluation\u2019s size_lo, size_hi' },
  marginals: { title: 'Marginals', min: 0, shape: 'free', avail: 'here', why: 'The first reading of what is constrained: each parameter over the prior\u2019s range, ordered by contraction.',
    src: 'Deistler et al., practical guide, sec. 3.5, Fig. 10g.', code: 'The pooled posterior (the mixture over the windows), its median and 90 % interval; contraction 1 \u2212 var / var_prior.',
    keys: 'infer(): parameters[j].pooled.q05, q50, q95; the contraction from the pooled draws' },
  pairs: { title: 'Pairs', min: 1, shape: 'free', avail: 'here', why: 'Interactions between parameters: the 2-D marginals of the chosen ones.',
    src: 'Gon\u00e7alves et al. 2020, Fig. 6a-b.', code: 'From the pooled draws: a histogram on the diagonal, the 2-D histogram below it, Pearson\u2019s r above.', keys: 'window_posterior(row).draws, pooled over the rows' },
  corr: { title: 'Correlation matrix', min: 1, shape: 'free', avail: 'here', why: 'Interactions between parameters, all pairs at once.',
    src: 'Gon\u00e7alves et al. 2020, Fig. 6a-b.', code: 'Pearson\u2019s r of the pooled draws, ordered; a diverging ramp around zero.', keys: 'window_posterior(row).draws, pooled over the rows' },
  cond: { title: 'Conditional distributions', min: 1, shape: 'free', avail: 'none', why: 'Broad marginals do not mean untuned parameters: compensation shows only conditionally.',
    src: 'Gon\u00e7alves et al. 2020, Fig. 6c-d and text; Deistler et al., practical guide, sec. 3.5, Fig. 10h.',
    need: 'Needs the flow\u2019s density evaluated on a grid, with all but one or two parameters fixed at a posterior draw; the tool returns draws only.', keys: 'none yet' },
  sloppy: { title: 'Stiff and sloppy directions', min: 1, shape: 'free', avail: 'here', why: 'Which combinations of parameters the data fix and which they leave free.',
    src: 'Transtrum et al., "Sloppiness and emergent theories ...", Fig. 7; the posterior\u2019s covariance in place of the Fisher matrix is this tool\u2019s own reasoning.',
    code: 'Eigenvalues and eigenvectors of the covariance of the pooled draws, in the networks\u2019 coordinates (the unit box, in which a log-scaled parameter is the logarithm of its value scaled to the prior\u2019s range).', keys: 'window_posterior(row).draws, pooled over the rows' },
  windows: { title: 'Windows along the recording', min: 0, shape: 'wide', avail: 'here', why: 'How the posterior varies across the recording\u2019s windows, with the pooled posterior beside them.',
    src: 'Deistler et al., practical guide, sec. 3.5; the tool\u2019s own pooling of the windows.', code: 'Each window\u2019s median and 90 % interval of the chosen parameter; the pooled posterior on the same axis.',
    keys: 'window_posteriors(): windows.subregion, windows.window_idx, windows.t_start_s, q05, q50, q95, flag' },
  members: { title: 'Ensemble members', min: 2, shape: 'free', avail: 'here', why: 'Member disagreement is honest extra width.',
    src: 'Deistler et al., practical guide, sec. 4.3; the pipeline\u2019s documentation, sec. 10.', code: 'Each network\u2019s draws pooled over the windows: its median and 90 % interval; the spread of the medians over the ensemble\u2019s 90 % width.',
    keys: 'window_posterior(row).members; the draws\u2019 draw_member' },
  ppc: { title: 'Posterior predictive check', min: 1, shape: 'free', avail: 'none', why: 'A failed check is a strong sign of trouble; a passed one is not proof.',
    src: 'Deistler et al., practical guide, sec. 3.4, Fig. 7b, 10f.', need: 'Needs simulations from posterior draws, compared with the recording\u2019s IFR and summary features beside prior predictives: the simulator runs on the cluster, not in the viewer.', keys: 'none yet' },
  local: { title: 'Local calibration', min: 2, shape: 'free', avail: 'cluster', experimental: true, why: 'Global checks average errors out; a local one says whether the posterior is calibrated here, and how it fails.',
    src: 'Zhao, Dalmasso et al., "Diagnostics for conditional density models" (local coverage test, P-P plots); Deistler et al., practical guide, sec. 3.4, Fig. 7d, 10e.',
    code: 'The coverage of the held-out simulations nearest to this recording at each credibility level, with the binomial band; the pipeline\u2019s local check is experimental (two of its checks are open).', keys: 'the local check\u2019s output (npe_local.py)' } }; }
_PIDS() { return ['misspec', 'marginals', 'pairs', 'corr', 'cond', 'sloppy', 'windows', 'members', 'ppc', 'local']; }
// the presets: per layer the arrangement and its slots (shared/arrangements.json); min: the first layer that offers it
_PRESETS() { return {
  verdict: { title: 'Verdict', min: 0, v: [[0, 'side2-two', { s1: 'misspec', s3: 'marginals', s4: 'windows' }]] },
  structure: { title: 'Structure', min: 1, v: [[1, 'side2-two', { s1: 'corr', s2: 'cond', s3: 'pairs', s4: 'sloppy' }]] },
  recording: { title: 'Along the recording', min: 1, v: [[1, 'two-rows', { s1: 'windows', s2: 'marginals' }], [2, 'two-rows', { s1: 'windows', s2: 'members' }]] },
  checks: { title: 'Checks', min: 1, v: [[1, 'two-columns', { s1: 'misspec', s2: 'ppc' }], [2, 'side-two', { s1: 'misspec', s2: 'local', s3: 'ppc' }]] } }; }
// ------------------------------------------------------------------ state
_layer() { var s = this.state || {}, L = s.layer || this.props.layer || 'guided'; return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_li() { return ['guided', 'standard', 'expert', 'author'].indexOf(this._layer()); }
_pal() { var s = this.state || {}, p = s.pal || this.props.palette || 'rose'; return this._pals()[p] ? p : 'rose'; }
_font() { var s = this.state || {}, f = s.font || this.props.font || 'Lato'; return f === 'Lora' ? 'Lora' : 'Lato'; }
_explainOn() { var s = this.state || {}; return s.explain === undefined ? !!this.props.explanations : !!s.explain; }
_motionOn() { var s = this.state || {}; return s.motion !== false; }
_ex() { var s = this.state || {}, e = s.ex || this.props.example || 'well'; return e === 'mis' ? 'mis' : 'well'; }
_route() { return (this.state || {}).route === 'hpc' ? 'hpc' : 'local'; }
_page() { var s = this.state || {}, p = s.page === undefined ? this.props.page : s.page; return p === 'arrange' || p === 'tours' ? p : null; }
_GEO() { return { topH: 48, barH: 34, railW: 52, hdrH: 40, subH: 20, inset: 6, pad: 3, rmW: 288, rmStrip: 52, sheetW: 340, navH: 34 }; }
_rm() { var r = (this.state || {}).rm || {}; return { open: r.open !== false, inf: r.inf !== false, view: r.view !== false }; }
_rmShown() { return this._rm().open && !this._page(); }
_rmW() { var g = this._GEO(); return this._rmShown() ? g.rmW : g.rmStrip; }
_T() { return this._data().T_rec; }
_tw() { return this._data().tw; }
_span() { var s = (this.state || {}).span; return s && s.length === 2 ? s : [0, this._T()]; }
_nPost() { var n = +(this.state || {}).nPost; return [50, 100, 200].indexOf(n) >= 0 ? n : this._data().defaults.n_post; }
_seed() { var v = (this.state || {}).seed; return v === undefined || v === null ? this._data().defaults.seed : v; }
_res() { return this._R || null; }
_resKind() { var r = this._res(); return r ? r.from : null; }
// ------------------------------------------------------------------ the arrangement (G6; D-223 V1: a wide panel only in a wide slot)
_avail(p) { var R = this._PANELS()[p]; return !!R && this._li() >= R.min; }
_presetList() { var li = this._li(), P = this._PRESETS(); return Object.keys(P).filter(function (k) { return li >= P[k].min; }); }
_presetK() { var s = this.state || {}, k = s.preset || this.props.preset || 'verdict'; if (k === 'mine' && s.mine) return 'mine'; return this._presetList().indexOf(k) >= 0 ? k : 'verdict'; }
_presetDef(k) { var P = this._PRESETS()[k], li = this._li(), v = P.v[0]; P.v.forEach(function (q) { if (li >= q[0]) v = q; }); return { arr: v[1], slots: v[2] }; }
_wideSlot(arr, slot) { return this._ARRS().arrangements[arr].wide_slots.indexOf(slot) >= 0; }
_fits(arr, slot, p) { return this._PANELS()[p].shape !== 'wide' || this._wideSlot(arr, slot); }
_arrNow() { var s = this.state || {}, A = this._ARRS().arrangements, k = this._presetK(), base = k === 'mine' ? s.mine : this._presetDef(k), self = this;
  var arr = s.arr && A[s.arr] ? s.arr : base.arr, slots = s.slots || base.slots, n = A[arr].n_slots, out = {};
  Object.keys(slots || {}).forEach(function (q) { var i = +q.slice(1), p = slots[q]; if (/^s\d+$/.test(q) && i >= 1 && i <= n && self._avail(p) && self._fits(arr, q, p)) out[q] = p; });
  return { arr: arr, slots: out }; }
_rects(arrId, W, H) { var A = this._ARRS().arrangements[arrId], out = [], n = 0;
  if (A.columns) { var x = 0; A.columns.forEach(function (c) { var y = 0, cw = c[0] * W; c[1].forEach(function (f) { n++; out.push({ slot: 's' + n, x: x, y: y, w: cw, h: f * H }); y += f * H; }); x += cw; }); }
  else { var y2 = 0; A.bands.forEach(function (b) { var x2 = 0, bh = b[0] * H; b[1].forEach(function (f) { n++; out.push({ slot: 's' + n, x: x2, y: y2, w: f * W, h: bh }); x2 += f * W; }); y2 += bh; }); }
  return out; }
_centreBox(vw, vh) { var g = this._GEO(), x = g.railW + (this._page() ? g.sheetW : 0); return { w: vw - x - this._rmW() - 2 * g.inset, h: vh - g.topH - 1 - g.barH - 1 - 2 * g.inset }; }
_cbox() { var g = this._GEO(), m = this._cmeas; return m && m.w > 0 && m.h > 0 ? { w: m.w - 2 * g.inset, h: m.h - 2 * g.inset } : this._centreBox(1440, 900); }
_layout() { var s = this.state || {}, B = this._cbox(), a = this._arrNow(), self = this;
  if (s.zoom && this._avail(s.zoom)) return [{ slot: 'zoom', panel: s.zoom, x: 0, y: 0, w: B.w, h: B.h }];
  // G7 in a column: the height an empty slot leaves goes to the panel above it in the same column
  var R = this._rects(a.arr, B.w, B.h), byCol = this._ARRS().arrangements[a.arr].columns;
  if (byCol) R.forEach(function (r, i) { if (!a.slots[r.slot]) return; for (var j = i + 1; j < R.length && Math.abs(R[j].x - r.x) < 0.5 && !a.slots[R[j].slot]; j++) r.h += R[j].h; });
  return R.filter(function (r) { return a.slots[r.slot]; }).map(function (r) { return Object.assign({ panel: a.slots[r.slot] }, r); }); }
_assign(slot, panel) { var a = this._arrNow(), z = Object.assign({}, a.slots); if (panel && !this._fits(a.arr, slot, panel)) return;
  Object.keys(z).forEach(function (k) { if (z[k] === panel) delete z[k]; }); if (panel) z[slot] = panel; else delete z[slot];
  this.setState({ preset: 'mine', mine: { arr: a.arr, slots: z }, arr: a.arr, slots: z, slotSel: null, zoom: null }); }
_pickArr(id) { var a = this._arrNow(), A = this._ARRS().arrangements[id], self = this, placed = Object.keys(a.slots).sort(function (p, q) { return +p.slice(1) - +q.slice(1); }).map(function (k) { return a.slots[k]; }), z = {}, free = [];
  for (var i = 1; i <= A.n_slots; i++) free.push('s' + i);
  placed.filter(function (p) { return self._PANELS()[p].shape === 'wide'; }).concat(placed.filter(function (p) { return self._PANELS()[p].shape !== 'wide'; })).forEach(function (p) {
    var k = free.filter(function (q) { return self._fits(id, q, p); })[0]; if (k) { z[k] = p; free.splice(free.indexOf(k), 1); } });
  this.setState({ preset: 'mine', mine: { arr: id, slots: z }, arr: id, slots: z, slotSel: null, zoom: null }); }
_pickPreset(k) { this.setState({ preset: k, arr: null, slots: null, slotSel: null, zoom: null, more: null, info: null }); }
// ------------------------------------------------------------------ running the inference (V10.1; the route of V8.2)
_timer() { var h = this._hostExtra || {}; if (h.timer) return h.timer; return { set: function (f, ms) { return setTimeout(f, ms); }, clear: function (i) { clearTimeout(i); } }; }
_compute(from) { var K = this._core(), r = K.infer(this._ex(), this._seed(), this._nPost(), this._span()); if (r) r.from = from; this._R = r; this._sig = {}; return r; }
// the progress of a run (simulated here; the stages, weights and words of the front page's former Inference window):
// Windows 0.08, Sampling 0.80, Pooling 0.04, Checks 0.08 of the time; RUN_MS the whole run
_STAGES() { return [['Windows', 0.08, 'Cutting the recording into windows'], ['Sampling', 0.8, 'Asking the model about each window'], ['Pooling', 0.04, 'Putting the windows together'], ['Checks', 0.08, 'Checking each window against the model']]; }
_RUN_MS() { return 3000; }
_run() { var self = this, T = this._timer(), dur = this._RUN_MS(), tick = 150, k = 0; if (this._job) T.clear(this._job); if (!this._K) this._core();
  if (!this._core().windowsIn(this._span()).length) { this.setState({ runMsg: 'The span holds no whole window of ' + this._tw().toFixed(2) + ' s.' }); return; }
  this.setState({ busy: true, runMsg: null, prog: 0, progDone: null }); this._loop();
  var step = function () { k++; var f = Math.min(1, k * tick / dur); if (f < 1) { self.setState({ prog: f }); self._job = T.set(step, tick); return; }
    self._job = null; self._compute('local'); self.setState({ busy: false, prog: null, progDone: { ms: dur, n: self._res().rows.length }, ranKey: self._wantKey(), runPanel: false, view: null, winSel: null }); };
  this._job = T.set(step, tick); }
_progView() { var s = this.state || {}, li = this._li(), D = this._data(), st = this._STAGES(), nWin = this._core().windowsIn(this._span()).length;
  if (s.prog === null || s.prog === undefined) { var d = s.progDone; return d ? { on: true, running: false, stages: st.map(function (q, i) { return { label: (i + 1) + ' ' + q[0], weight: '400', op: '1' }; }), text: 'Done', eta: 'finished in ' + (d.ms / 1000).toFixed(0) + ' s',
    counts: li >= 1 ? 'all ' + st.length + ' steps \u00b7 ' + d.n + ' windows \u00b7 ' + D.M + ' networks' : '', hasCounts: li >= 1, log: li >= 2 ? '[infer] written: the draws, the summaries, the gate' : '', hasLog: li >= 2 } : { on: false }; }
  var pf = s.prog, acc = 0, pi = st.length - 1, pin = 1, dur = this._RUN_MS(), i;
  for (i = 0; i < st.length; i++) { if (pf < acc + st[i][1]) { pi = i; pin = (pf - acc) / st[i][1]; break; } acc += st[i][1]; }
  var left = Math.max(1, Math.ceil((1 - pf) * dur / 1000)), el = Math.floor(pf * dur / 1000), total = pi === 1 ? nWin * D.M : nWin, done = Math.min(total, Math.floor(pin * total)), net = Math.min(D.M, Math.floor(pin * D.M) + 1);
  var detail = (pi === 1 ? 'network ' + net + ' of ' + D.M : 'networks: ' + D.M) + ' \u00b7 ' + this._nPost() + ' draws per window\n[infer] ' + st[pi][0].toLowerCase() + ': ' + done + '/' + total;
  return { on: true, running: true, stages: st.map(function (q, k2) { return { label: (k2 + 1) + ' ' + q[0], weight: k2 === pi ? '700' : '400', op: k2 > pi ? '0.55' : '1' }; }), text: st[pi][2], eta: pf < 0.04 ? 'estimating the time left' : 'about ' + left + ' s left',
    counts: 'step ' + (pi + 1) + ' of ' + st.length + ' \u00b7 ' + done + ' of ' + total + (pi === 1 ? ' window\u2013network pairs' : ' windows') + ' \u00b7 ' + el + ' s elapsed', hasCounts: li >= 1, log: detail, hasLog: li >= 2 }; }
_load() { var self = this, T = this._timer(); if (this._job) T.clear(this._job);
  this.setState({ busy: true, runMsg: null }); this._loop();
  this._job = T.set(function () { self._job = null; self._compute('hpc'); self.setState({ busy: false, ranKey: self._wantKey(), runPanel: false, view: null, winSel: null, progDone: null }); }, 900); }
_wantKey() { var s = this._span(); return [this._ex(), this._seed(), this._nPost(), s[0].toFixed(3), s[1].toFixed(3)].join('|'); }
_resKey() { var r = this._res(); return r ? [r.ex, r.seed, r.nPost, r.span[0].toFixed(3), r.span[1].toFixed(3)].join('|') : null; }
// the example switch changes the illustrative data: a result already shown is recomputed at once with the same settings
_setEx(e) { var had = this._res(); this.setState({ ex: e }); if (had) { this.state = Object.assign({}, this.state, { ex: e }); this._R = null; var r = this._core().infer(e, had.seed, had.nPost, had.span); r.from = had.from; this._R = r; this._sig = {}; this.setState({ ranKey: this._resKey() }); } }
// ------------------------------------------------------------------ the gate's reading
_gateView() { var r = this._res(); if (!r) return null; var D = this._data(), g = D.gate, K = this._core(), SZ = K.gateSize(g.alpha, g.n_null, g.level), share = r.nFlag / r.gate.length, crit = null, sc = M_ = D.M * g.n_rank;
  for (var c = 0; c <= sc; c++) if (K.pValue(c, g.null_c) < g.alpha) { crit = c / sc; break; }
  var M_; return { share: share, n: r.gate.length, nFlag: r.nFlag, size: SZ, flagged: share > SZ.size_hi, below: share < SZ.size_lo, tCrit: crit === null ? 1 : crit, level: g.level, alpha: g.alpha }; }
_pct(v) { return (100 * v).toFixed(1) + ' %'; }
_misVerdict(G) { var band = this._pct(G.size.size_lo) + ' to ' + this._pct(G.size.size_hi);
  if (G.flagged) return 'Flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + this._pct(G.share) + ') lie beyond the null, above the ' + band + ' that a calibrated gate flags on simulated windows. The simulator may not produce these data: read every posterior below with caution.';
  if (G.below) return 'Not flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + this._pct(G.share) + '), below the ' + band + ' that a calibrated gate flags on simulated windows.';
  return 'Not flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + this._pct(G.share) + ') lie beyond the null, within the ' + band + ' that a calibrated gate flags on simulated windows.'; }
// ------------------------------------------------------------------ what each panel draws, and its verdict
_names() { return this._data().names; }
_nm(j) { return this._data().names[j]; }
_focus() { var r = this._res(), f = (this.state || {}).focus; return f !== undefined && f !== null ? f : r ? r.order[0] : 0; }
_winParam() { var r = this._res(), f = (this.state || {}).winParam; return f !== undefined && f !== null ? f : r ? r.order[0] : 0; }
// the pairs shown by default: the two parameters of the strongest correlation, then, one at a time, the parameter most
// correlated with those already chosen, up to four; in the order of the marginals
_pairs() { var r = this._res(), p = (this.state || {}).pairs; if (p && p.length >= 2) return p; if (!r) return [0, 1, 2, 3]; var P = this._data().p, best = null, a, b;
  for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) if (!best || Math.abs(r.corr[a][b]) > Math.abs(r.corr[best[0]][best[1]])) best = [a, b];
  var sel = best.slice(); while (sel.length < 4) { var nx = null, nv = -1; for (a = 0; a < P; a++) { if (sel.indexOf(a) >= 0) continue; var v = Math.max.apply(null, sel.map(function (q) { return Math.abs(r.corr[a][q]); })); if (v > nv) { nv = v; nx = a; } } sel.push(nx); }
  return r.order.filter(function (q) { return sel.indexOf(q) >= 0; }); }
_corrOrder() { var r = this._res(), o = (this.state || {}).corrOrder || 'contr'; return !r ? [] : o === 'aoe' ? r.aoe : o === 'index' ? r.order.slice().sort(function (a, b) { return a - b; }) : r.order; }
_winSel() { var r = this._res(), w = (this.state || {}).winSel; if (!r || w === undefined || w === null) return null; var q = r.perWin.filter(function (x) { return x.w === w; })[0]; if (!q) return null;
  var g = r.gate.filter(function (x) { return x.w === w; })[0]; return Object.assign({ p: g.p, flag: g.flag }, q); }
_view() { var v = (this.state || {}).view, r = this._res(); return v && v.length === 2 ? v : r ? r.span.slice() : this._span(); }
_cols(C) { return [C.accent, C.accent2, C.accent3, C.ink, C.muted]; }
_panelData(id, C) {
  var r = this._res(), K = this._core(), D = this._data(), self = this, P = D.p, j, i;
  if (id === 'nav-span' || id === 'nav-win') { var flags = {}; if (r) r.gate.forEach(function (q) { if (q.flag) flags[q.k] = true; });
    var bands = []; for (i = 0; i < D.K; i++) bands.push({ i: i, t0: i * D.tw, flag: !!flags[i] });
    return { T: D.T_rec, tw: D.tw, profile: D.ifr, pdt: D.ifr_dt, windows: bands, sel: id === 'nav-span' ? this._span() : this._view(), focus: (this.state || {}).navFocus === id }; }
  if (!r) return null;
  if (id === 'misspec') { var G = this._gateView(); return { nullT: D.gate.null_c.map(function (c) { return c / (D.M * D.gate.n_rank); }), win: r.gate, tCrit: G.tCrit, alpha: G.alpha, share: G.share, n: G.n, nFlag: G.nFlag,
    size_lo: G.size.size_lo, size_hi: G.size.size_hi, size_mean: G.size.size_mean, flagged: G.flagged, level: G.level }; }
  if (id === 'marginals') { var ord = (this.state || {}).margOrder === 'index' ? r.order.slice().sort(function (a, b) { return a - b; }) : r.order, fj = this._focus();
    var rows = ord.map(function (q) { return { j: q, name: self._nm(q), hist: K.hist(K.col(r.pooled, q), 25, 0, 1, true), q05: r.S.q05[q], q50: r.S.q50[q], q95: r.S.q95[q], contr: r.S.contraction[q], focus: q === fj }; });
    return { scroll: (this.state || {}).scroll_marginals || 0, rows: rows, focus: { j: fj, name: this._nm(fj), hist: K.hist(K.col(r.pooled, fj), 25, 0, 1, true), q05: r.S.q05[fj], q50: r.S.q50[fj], q95: r.S.q95[fj], nDraws: r.pooled.length } }; }
  if (id === 'pairs') { var ps = this._pairs(), h1 = [], h2 = {}, hmax = 1, rr = [];
    // each axis over the draws' own range, padded by 5 % and kept inside the prior's [0, 1] (a corner plot's usual limits)
    var lim = ps.map(function (a) { var c = K.col(r.pooled, a), lo = Math.min.apply(null, c), hi = Math.max.apply(null, c), pad = 0.05 * (hi - lo || 0.01); return [Math.max(0, lo - pad), Math.min(1, hi + pad)]; });
    var sc = function (c, L) { return c.map(function (v) { return (v - L[0]) / (L[1] - L[0]); }); };
    ps.forEach(function (a, ia) { h1.push(K.hist(sc(K.col(r.pooled, a), lim[ia]), 20, 0, 1, false)); rr.push(ps.map(function (b) { return r.corr[a][b]; }));
      ps.forEach(function (b, ib) { if (ib >= ia) return; var H = K.hist2(sc(K.col(r.pooled, b), lim[ib]), sc(K.col(r.pooled, a), lim[ia]), 20); h2[ia + ',' + ib] = H; H.forEach(function (row) { row.forEach(function (v) { if (v > hmax) hmax = v; }); }); }); });
    return { n: r.pooled.length, params: ps, names: ps.map(function (q) { return self._nm(q); }), h1: h1, h2: h2, h2max: hmax, r: rr, lim: lim }; }
  if (id === 'corr') return { order: this._corrOrder(), names: D.names, r: r.corr };
  if (id === 'sloppy') { var s = this.state || {}; return { vals: r.eig.vals, vecs: r.eig.vecs, names: D.names, stiffK: s.stiffK || 0, sloppyK: P - 1 - (s.sloppyK || 0) }; }
  if (id === 'windows') { var jw = this._winParam(), sub = (this.state || {}).winSub, fl = {}, bands2 = [];
    r.gate.forEach(function (q) { fl[q.w] = q.flag; }); var anyFlag = {}; r.gate.forEach(function (q) { if (q.flag) anyFlag[q.k] = true; });
    for (i = 0; i < D.K; i++) bands2.push({ i: i, t0: i * D.tw, flag: !!anyFlag[i] });
    var pts = r.perWin.filter(function (q) { return sub === undefined || sub === null || sub === q.c; }).map(function (q) { return { w: q.w, c: q.c, k: q.k, t0: q.t0, q05: q.q05[jw], q50: q.q50[jw], q95: q.q95[jw], flag: !!fl[q.w] }; });
    return { name: this._nm(jw), selW: (this.state || {}).winSel, view: this._view(), tw: D.tw, bands: bands2, pts: pts, cols: this._cols(C).slice(0, 4), pooledHist: K.hist(K.col(r.pooled, jw), 25, 0, 1, false), pooled: { q05: r.S.q05[jw], q50: r.S.q50[jw], q95: r.S.q95[jw] } }; }
  if (id === 'members') { var mo = (this.state || {}).memOrder === 'spread';
    var mr = r.order.map(function (q) { var med = r.members.map(function (m) { return m.q50[q]; }), wd = Math.max(1e-12, r.S.q95[q] - r.S.q05[q]);
      return { j: q, name: self._nm(q), pooled: { q05: r.S.q05[q], q50: r.S.q50[q], q95: r.S.q95[q] }, mem: r.members.map(function (m) { return { q05: m.q05[q], q50: m.q50[q], q95: m.q95[q] }; }), spread: (Math.max.apply(null, med) - Math.min.apply(null, med)) / wd }; });
    if (mo) mr.sort(function (a, b) { return b.spread - a.spread || a.j - b.j; });
    return { scroll: (this.state || {}).scroll_members || 0, rows: mr, M: D.M, cols: this._cols(C), spreadHi: 0.5 }; }
  if (id === 'wtrace' || id === 'wmarg') { var ws = this._winSel(); if (!ws) return null;
    if (id === 'wtrace') { var b0 = Math.round(ws.t0 / D.dt); return { x: D.traces[ws.c].slice(b0, b0 + D.W), t0: ws.t0, tw: D.tw, flag: ws.flag }; }
    return { rows: r.order.map(function (q) { return { name: self._nm(q), q05: ws.q05[q], q50: ws.q50[q], q95: ws.q95[q] }; }) }; }
  if (id === 'local') { var B = K.band(); return { betas: D.betas, cov: K.coverage(this._ex()), lo: B.lo, hi: B.hi }; }
  return null; }
_verdict(id) { var r = this._res(), self = this, D = this._data(); if (!r) return '';
  var f2 = function (v) { return v.toFixed(2); }, sg = function (v) { return (v < 0 ? '\u2212' : '+') + Math.abs(v).toFixed(2); };
  if (id === 'misspec') return this._misVerdict(this._gateView());
  if (id === 'marginals') { var narrow = r.order.filter(function (q) { return r.S.q95[q] - r.S.q05[q] < 0.25; }), loose = r.order.filter(function (q) { return r.S.contraction[q] < 0.4; });
    return narrow.length + ' of ' + D.p + ' parameters have a 90 % interval narrower than a quarter of the prior\u2019s range' + (loose.length ? '; ' + loose.map(function (q) { return self._nm(q); }).join(', ') + (loose.length === 1 ? ' stays' : ' stay') + ' close to the prior (contraction below 0.4).' : '; none stays close to the prior.'); }
  if (id === 'pairs') { var ps = this._pairs(), best = null; ps.forEach(function (a, i) { ps.forEach(function (b, k) { if (k <= i) return; var v = r.corr[a][b]; if (!best || Math.abs(v) > Math.abs(best.v)) best = { a: a, b: b, v: v }; }); });
    return Math.abs(best.v) >= 0.5 ? 'Strongest among those shown: ' + this._nm(best.a) + ' and ' + this._nm(best.b) + ', r = ' + sg(best.v) + (best.v < 0 ? ': they compensate each other.' : ': they move together.') : 'No strong pair among those shown: |r| at most ' + f2(Math.abs(best.v)) + '.'; }
  if (id === 'corr') { var n = 0, tot = 0, best2 = null; for (var a = 0; a < D.p; a++) for (var b = a + 1; b < D.p; b++) { tot++; var v = r.corr[a][b]; if (Math.abs(v) >= 0.5) n++; if (!best2 || Math.abs(v) > Math.abs(best2.v)) best2 = { a: a, b: b, v: v }; }
    return n + ' of ' + tot + ' pairs have |r| of 0.5 or more; the strongest: ' + this._nm(best2.a) + ' and ' + this._nm(best2.b) + ', r = ' + sg(best2.v) + '.'; }
  if (id === 'sloppy') { var E = r.eig, lo = E.vals[0], hi = E.vals[E.vals.length - 1], tight = E.vals.filter(function (v) { return v < 0.01 / 12; }).length, v0 = E.vecs[0];
    var top = v0.map(function (c, q) { return { q: q, c: c }; }).sort(function (x, y) { return Math.abs(y.c) - Math.abs(x.c); }).slice(0, 2);
    return 'The variances span ' + (Math.log(hi / lo) / Math.LN10).toFixed(1) + ' decades, ' + lo.toExponential(1) + ' to ' + hi.toExponential(1) + '; ' + tight + ' of ' + D.p + ' directions are narrower than 1 % of the prior\u2019s variance. The stiffest combines ' + top.map(function (t) { return self._nm(t.q) + ' (' + sg(t.c) + ')'; }).join(' and ') + '.'; }
  if (id === 'windows') { var jw = this._winParam(), med = r.perWin.map(function (q) { return q.q50[jw]; }), m = med.reduce(function (s, x) { return s + x; }, 0) / med.length, sd = Math.sqrt(med.reduce(function (s, x) { return s + (x - m) * (x - m); }, 0) / Math.max(1, med.length - 1));
    return this._nm(jw) + ': the windows\u2019 medians spread by ' + sd.toFixed(3) + ' (their standard deviation, unit box); the pooled 90 % interval is ' + r.S.q05[jw].toFixed(3) + ' to ' + r.S.q95[jw].toFixed(3) + '; ' + r.nFlag + ' of ' + r.gate.length + ' windows flagged.'; }
  if (id === 'members') { var d = this._panelData('members', this._colors()), mx = d.rows.slice().sort(function (x, y) { return y.spread - x.spread; })[0];
    return mx.spread < 0.5 ? 'The members agree: their medians differ by at most ' + f2(mx.spread) + ' of the ensemble\u2019s 90 % width (' + mx.name + ').' : 'The members disagree on ' + d.rows.filter(function (q) { return q.spread >= 0.5; }).length + ' parameters; most on ' + mx.name + ': their medians differ by ' + f2(mx.spread) + ' of the ensemble\u2019s 90 % width.'; }
  if (id === 'local') { var L = this._panelData('local'), below = 0, above = 0; L.cov.forEach(function (c, k) { if (c < L.lo[k] - 1e-12) below++; if (c > L.hi[k] + 1e-12) above++; }); var nb = L.betas.length;
    if (!below && !above) return 'Within the band at ' + nb + ' of ' + nb + ' levels: here, neither too narrow nor too broad.';
    return below >= above ? 'Below the band at ' + below + ' of ' + nb + ' levels: here the posterior is too narrow (overconfident).' : 'Above the band at ' + above + ' of ' + nb + ' levels: here the posterior is too broad.'; }
  return ''; }
_availLabel(id) { var R = this._PANELS()[id]; if (R.avail === 'none') return 'not available yet'; if (R.avail === 'cluster') return 'loaded from the cluster\u2019s results'; return this._resKind() === 'hpc' ? 'loaded from the cluster\u2019s results' : 'computed here'; }
// ------------------------------------------------------------------ drawing
_colors() { var p = this._pals()[this._pal()]; return { ink: p.ink, muted: p.muted, line: p.line, hair: p.hair, hair2: p.hair2, surface: p.surface, ground: p.ground, sel: p.sel, accent: p.accent, accent2: p.accent2, accent3: p.accent3, flag: p.flag, ok: p.ok, seq: p.seq1, div: p.div,
  sans: this._font() === 'Lora' ? 'Lora, Georgia, serif' : 'Lato, system-ui, sans-serif' }; }
_canvasRef(id) { var self = this; this._cvRef = this._cvRef || {};
  if (!this._cvRef[id]) this._cvRef[id] = function (el) { self._cv = self._cv || {}; if (el) { self._cv[id] = el; self._obs(el); self._sig = self._sig || {}; if (el.addEventListener && (id === 'nav-span' || id === 'nav-win')) el.addEventListener('wheel', self._navWheel(id), { passive: false }); if (el.addEventListener && (id === 'marginals' || id === 'members')) el.addEventListener('wheel', self._listWheel(id), { passive: false }); self._sig[id] = null; self._drawAll(); } else delete self._cv[id]; };
  return this._cvRef[id]; }
_obs(el) { var self = this; if (typeof window === 'undefined' || !window.ResizeObserver) return; if (!this._ro) this._ro = new ResizeObserver(function () { self._sig = {}; self._drawAll(); }); this._ro.observe(el.parentElement || el); }
_drawAll() { var self = this, L = this._drawLib(), C = this._colors(), dpr = typeof window !== 'undefined' && window.devicePixelRatio ? window.devicePixelRatio : 1; this._sig = this._sig || {}; this._hits = this._hits || {}; this._axes = this._axes || {};
  Object.keys(this._cv || {}).forEach(function (id) { var el = self._cv[id]; if (!el) return; var box = el.parentElement && el.parentElement.getBoundingClientRect ? el.parentElement.getBoundingClientRect() : { width: 400, height: 200 };
    if (id === 'spin') { self._drawSpin(el, C, dpr); return; }
    var w = Math.max(40, Math.floor(id.indexOf('nav') === 0 ? box.width : box.width)), h = Math.max(20, Math.floor(id.indexOf('nav') === 0 ? self._GEO().navH : box.height));
    var d = self._panelData(id, C), sg = JSON.stringify([w, h, dpr, self._pal(), self._font(), self._resKey(), self._wantKey(), id.indexOf('nav') === 0 || id === 'windows' ? [self._view(), self._span(), (self.state || {}).navFocus] : 0, (self.state || {}).focus, (self.state || {}).winParam, (self.state || {}).winSub, (self.state || {}).pairs, (self.state || {}).corrOrder, (self.state || {}).stiffK, (self.state || {}).sloppyK, (self.state || {}).memOrder, (self.state || {}).margOrder, (self.state || {}).winSel, (self.state || {}).scroll_marginals, (self.state || {}).scroll_members]);
    if (self._sig[id] === sg) return; self._sig[id] = sg;
    if (el.width !== Math.round(w * dpr)) el.width = Math.round(w * dpr); if (el.height !== Math.round(h * dpr)) el.height = Math.round(h * dpr);
    var ctx = el.getContext && el.getContext('2d'); if (!ctx) return;
    var out = L.pd.draw(ctx, id === 'nav-span' || id === 'nav-win' ? 'nav' : id, w, h, dpr, d, C); self._hits[id] = out.hits; self._axes[id] = out.axes; self._scrollGeo = self._scrollGeo || {}; if (out.extra && out.extra.scroll) self._scrollGeo[id] = out.extra.scroll; self._navGeo = self._navGeo || {}; if (id.indexOf('nav') === 0) self._navGeo[id] = { L: out.extra.L, R: out.extra.R, w: w }; });
}
_drawSpin(el, C, dpr) { var ctx = el.getContext && el.getContext('2d'); if (!ctx) return; if (el.width !== Math.round(18 * dpr)) { el.width = Math.round(18 * dpr); el.height = Math.round(18 * dpr); }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, 18, 18); if (!(this.state || {}).busy) return; this._drawLib().spin(ctx, 9, 9, 8, this._t || 0, C.accent, !this._motionOn() || this._reduced()); }
_reduced() { return typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : false; }
_raf() { var h = this._hostExtra || {}; return h.raf || (typeof window !== 'undefined' && window.requestAnimationFrame ? window.requestAnimationFrame.bind(window) : null); }
_caf() { var h = this._hostExtra || {}; return h.caf || (typeof window !== 'undefined' && window.cancelAnimationFrame ? window.cancelAnimationFrame.bind(window) : function () {}); }
// the waiting mark's loop runs only while something computes, the motion is on and the page is visible
_loop() { var self = this, raf = this._raf(); if (this._fr || !raf || !this._motionOn() || (typeof document !== 'undefined' && document.hidden) || !(this.state || {}).busy) return;
  this._fr = raf(function (ts) { self._fr = null; self._t = ts / 1000; if (self._cv && self._cv.spin) self._drawSpin(self._cv.spin, self._colors(), typeof window !== 'undefined' && window.devicePixelRatio ? window.devicePixelRatio : 1); self._loop(); }); }
_loopOff() { if (this._fr) { this._caf()(this._fr); this._fr = null; } }
componentDidMount() { this._sig = {}; this._drawAll(); this._ring(); }
componentDidUpdate() { this._drawAll(); this._focusNow(); this._ring(); if ((this.state || {}).busy) this._loop(); }
componentWillUnmount() { if (this._job) this._timer().clear(this._job); this._loopOff(); if (this._ro) { this._ro.disconnect(); this._ro = null; } if (this._cro) { this._cro.disconnect(); this._cro = null; } }
_centreCb() { var self = this; if (this._ccb) return this._ccb;
  this._ccb = function (el) { if (self._cro) { self._cro.disconnect(); self._cro = null; } if (!el || typeof window === 'undefined' || !window.ResizeObserver) return;
    var m = function () { var r = el.getBoundingClientRect(), o = self._cmeas; if (!o || Math.abs(o.w - r.width) > 0.5 || Math.abs(o.h - r.height) > 0.5) { self._cmeas = { w: r.width, h: r.height }; self.setState({ cv: (self.state && self.state.cv || 0) + 1 }); } };
    self._cro = new ResizeObserver(m); self._cro.observe(el); m(); }; return this._ccb; }
_rootRef() { var self = this; if (!this._RR) this._RR = function (el) { self._root = el || null; }; return this._RR; }
// ------------------------------------------------------------------ pointing at a drawing: hover texts, a row picked
_hitAt(id, ev) { var el = this._cv && this._cv[id], H = (this._hits || {})[id]; if (!el || !H || !ev) return null; var r = el.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  for (var i = H.length - 1; i >= 0; i--) { var q = H[i]; if (x >= q.x0 && x <= q.x1 && y >= q.y0 && y <= q.y1) return { hit: q, x: x, y: y }; } return { hit: null, x: x, y: y }; }
_cvH(id) { var self = this; this._CH = this._CH || {}; if (this._CH[id]) return this._CH[id];
  this._CH[id] = { move: function (ev) { var h = self._hitAt(id, ev), s = self.state || {}, cur = s.hover; if (!h || !h.hit) { if (cur && cur.id === id) self.setState({ hover: null }); return; }
      var t = h.hit.text + (self._li() >= 3 && self._PANELS()[id] ? ' \u00b7 ' + self._PANELS()[id].keys : ''); if (!cur || cur.id !== id || cur.text !== t) self.setState({ hover: { id: id, x: h.x, y: h.y, text: t } }); },
    leave: function () { var cur = (self.state || {}).hover; if (cur && cur.id === id) self.setState({ hover: null }); },
    click: function (ev) { var h = self._hitAt(id, ev); if (!h || !h.hit) return; if (id === 'marginals' && h.hit.j !== undefined) self.setState({ focus: h.hit.j }); if (id === 'windows' && h.hit.w !== undefined) { var z0 = (self.state || {}).zoom; self.setState({ winSel: h.hit.w, hover: null, zoom: 'windows', zoomByWin: z0 !== 'windows' }); } } };
  return this._CH[id]; }
// ------------------------------------------------------------------ the time navigators (V5.4 in compact form): the span and the windows' view
// a list drawn taller than its place (the marginals' overview, the members) scrolls with the wheel, by whole rows
_listWheel(id) { var self = this; this._LW = this._LW || {}; if (this._LW[id]) return this._LW[id];
  this._LW[id] = function (ev) { var g = (self._scrollGeo || {})[id]; if (!g || g.need <= g.avail + 0.5) return; if (ev.preventDefault) ev.preventDefault(); var k = 'scroll_' + id, cur = (self.state || {})[k] || 0;
    var nx = Math.max(0, Math.min(g.need - g.avail, cur + (ev.deltaY > 0 ? 3 : -3) * g.rh)); if (nx !== cur) { var o = {}; o[k] = nx; self.setState(o); } }; return this._LW[id]; }
_navGet(id) { return id === 'nav-span' ? this._span() : this._view(); }
_navSet(id, a, b, why) { var T = this._T(), mn = this._tw(), msg = null, l = b - a;
  if (l < mn) { msg = 'The shortest is one window, ' + mn.toFixed(2) + ' s.'; if (why === 'a') a = b - mn; else b = a + mn; l = mn; }
  if (a < 0) { b -= a; a = 0; if (why !== 'move') msg = msg || 'The recording starts at 0 s.'; } if (b > T) { a -= b - T; b = T; if (why !== 'move') msg = msg || 'The recording ends at ' + T.toFixed(2) + ' s.'; }
  a = Math.max(0, a); b = Math.min(T, b); a = Math.round(a * 100) / 100; b = Math.round(b * 100) / 100;
  this.setState(id === 'nav-span' ? { span: [a, b], navMsg: msg ? { id: id, text: msg } : null } : { view: [a, b], navMsg: msg ? { id: id, text: msg } : null }); }
_navT(id, ev) { var el = this._cv && this._cv[id], g = (this._navGeo || {})[id]; if (!el || !g) return null; var r = el.getBoundingClientRect(); return Math.max(0, Math.min(this._T(), (ev.clientX - r.left - g.L) / (g.R - g.L) * this._T())); }
_navPx(id) { var g = (this._navGeo || {})[id]; return g ? (g.R - g.L) / this._T() : 30; }
_navH(id) { var self = this; this._NH = this._NH || {}; if (this._NH[id]) return this._NH[id];
  this._NH[id] = { down: function (ev) { var t = self._navT(id, ev); if (t === null) return; var s = self._navGet(id), px = self._navPx(id), tol = 6 / px, how;
      if (Math.abs(t - s[0]) <= tol) how = 'a'; else if (Math.abs(t - s[1]) <= tol) how = 'b'; else if (t > s[0] && t < s[1]) how = 'move'; else how = 'new';
      self._nd = { id: id, how: how, t0: t, s: s.slice() }; if (ev.currentTarget && ev.currentTarget.setPointerCapture && ev.pointerId !== undefined) { try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (e) { /* capture is optional */ } } if (ev.preventDefault) ev.preventDefault(); },
    move: function (ev) { var d = self._nd; if (!d || d.id !== id) return; var t = self._navT(id, ev); if (t === null) return; var dt = t - d.t0;
      if (d.how === 'move') self._navSet(id, d.s[0] + dt, d.s[1] + dt, 'move'); else if (d.how === 'a') self._navSet(id, Math.min(t, d.s[1] - self._tw()), d.s[1], 'a');
      else if (d.how === 'b') self._navSet(id, d.s[0], Math.max(t, d.s[0] + self._tw()), 'b'); else if (Math.abs(dt) * self._navPx(id) > 3) self._navSet(id, Math.min(d.t0, t), Math.max(d.t0, t), dt < 0 ? 'a' : 'b'); },
    up: function () { self._nd = null; },
    dbl: function () { self._navSet(id, 0, self._T(), 'fit'); },
    key: function (ev) { var k = ev && ev.key, s = self._navGet(id), st = 0.5; if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].indexOf(k) < 0) return; if (ev.preventDefault) ev.preventDefault();
      if (k === 'Home') self._navSet(id, 0, s[1] - s[0], 'move'); else if (k === 'End') self._navSet(id, self._T() - (s[1] - s[0]), self._T(), 'move');
      else if (ev.shiftKey) self._navSet(id, s[0], s[1] + (k === 'ArrowRight' ? st : -st), 'b'); else self._navSet(id, s[0] + (k === 'ArrowRight' ? st : -st), s[1] + (k === 'ArrowRight' ? st : -st), 'move'); },
    focus: function () { self.setState({ navFocus: id }); }, blur: function () { self.setState({ navFocus: null }); } };
  return this._NH[id]; }
_navWheel(id) { var self = this; this._NW = this._NW || {}; if (this._NW[id]) return this._NW[id];
  this._NW[id] = function (ev) { var t = self._navT(id, ev); if (t === null) return; if (ev.preventDefault) ev.preventDefault(); var s = self._navGet(id), f = ev.deltaY > 0 ? 1.25 : 0.8;
    self._navSet(id, t - (t - s[0]) * f, t + (s[1] - t) * f, 'zoom'); }; return this._NW[id]; }
// ------------------------------------------------------------------ the settings menu (V1) and focus
_setMenu(on) { this._focusAfter = on ? 'menu' : 'gear'; this.setState({ setMenu: !!on, runPanel: false, more: null, info: null }); }
_setKey(ev) { var k = ev && ev.key, root = this._root; if (!root || !root.querySelectorAll || ['ArrowDown', 'ArrowUp', 'Home', 'End'].indexOf(k) < 0) return;
  var L = Array.prototype.slice.call(root.querySelectorAll('#settings-menu [role^="menuitem"]')); if (!L.length) return;
  var cur = typeof document !== 'undefined' ? L.indexOf(document.activeElement) : -1, n = L.length, nx = k === 'Home' ? 0 : k === 'End' ? n - 1 : k === 'ArrowDown' ? (cur + 1) % n : (cur <= 0 ? n - 1 : cur - 1);
  if (ev.preventDefault) ev.preventDefault(); if (L[nx] && L[nx].focus) L[nx].focus(); }
_gearRef() { var self = this; if (!this._GR) this._GR = function (el) { self._gear = el || null; }; return this._GR; }
_routeRef() { var self = this; if (!this._RB) this._RB = function (el) { self._routeBtn = el || null; }; return this._RB; }
_focusNow() { var f = this._focusAfter; this._focusAfter = null; if (!f) return;
  if (f === 'gear' && this._gear && this._gear.focus) this._gear.focus();
  if (f === 'route' && this._routeBtn && this._routeBtn.focus) this._routeBtn.focus();
  if (f === 'menu' && this._root && this._root.querySelector) { var el = this._root.querySelector('#settings-layer-' + this._layer()); if (el && el.focus) el.focus(); }
  if (f === 'run' && this._root && this._root.querySelector) { var r = this._root.querySelector('#run-panel button'); if (r && r.focus) r.focus(); } }
// ------------------------------------------------------------------ the tutorials
_tourDo() { var self = this, set = function (o) { return function () { self.setState(o); }; };
  return { start: function () { self._R = null; self.setState({ layer: self.state && self.state.layer || 'guided', preset: 'verdict', arr: null, slots: null, page: null, zoom: null, ex: 'well', route: 'local', runPanel: false, span: null, nPost: null, seed: null, focus: null, winParam: null, rm: {}, ranKey: null }); },
    run: function () { self._run(); }, focusRow: function () { var r = self._res(); self.setState({ focus: r ? r.order[2] : 2 }); },
    zoomView: function () { self.setState({ view: [5.12, 17.92] }); }, mis: function () { self._setEx('mis'); }, well: function () { self._setEx('well'); },
    span: function () { self.setState({ span: [2.56, 25.6] }); }, draws: set({ nPost: 200 }), routeOpen: function () { self.setState({ runPanel: true, setMenu: false }); }, hpc: set({ route: 'hpc', runPanel: true }),
    load: function () { self._load(); }, local: set({ route: 'local', runPanel: false }), viewCard: set({ rm: { open: true, inf: true, view: true } }),
    collapse: function () { self.setState({ rm: { open: false } }); }, expand: function () { self.setState({ rm: {} }); },
    settings: function () { self._setMenu(true); }, standard: function () { self.setState({ layer: 'standard' }); }, expert: function () { self.setState({ layer: 'expert', setMenu: false }); },
    structure: function () { self.setState({ setMenu: false }); self._pickPreset('structure'); }, checks: function () { self._pickPreset('checks'); }, recording: function () { self._pickPreset('recording'); },
    arrange: set({ page: 'arrange' }), closePage: set({ page: null }), zoom: set({ zoom: 'sloppy' }), unzoom: set({ zoom: null }), corrAoe: set({ corrOrder: 'aoe' }), more: set({ more: 'corr' }), info: set({ info: 'misspec' }),
    verdict: function () { self._pickPreset('verdict'); } }; }
_tourOk() { var self = this, s = function () { return self.state || {}; };
  return { ran: function () { return !!self._res() && !s().busy; }, focused: function () { var r = self._res(); return !!r && s().focus !== undefined && s().focus !== null && s().focus !== r.order[0]; },
    zoomed: function () { var v = s().view; return !!v && (v[1] - v[0]) < self._T() - 0.01; }, mis: function () { return self._ex() === 'mis' && !!self._res(); }, well: function () { return self._ex() === 'well'; },
    span: function () { var v = self._span(); return v[0] > 0 || v[1] < self._T(); }, draws: function () { return self._nPost() !== self._data().defaults.n_post; }, routeOpen: function () { return !!s().runPanel; },
    hpc: function () { return self._route() === 'hpc'; }, loaded: function () { return self._resKind() === 'hpc' && !s().busy; }, local: function () { return self._route() === 'local'; },
    collapsed: function () { return !self._rm().open; }, expanded: function () { return self._rm().open; }, settings: function () { return !!s().setMenu; },
    standard: function () { return self._layer() === 'standard'; }, expert: function () { return self._layer() === 'expert'; },
    structure: function () { return self._presetK() === 'structure'; }, checks: function () { return self._presetK() === 'checks'; }, recording: function () { return self._presetK() === 'recording'; },
    arrange: function () { return self._page() === 'arrange'; }, closed: function () { return !self._page(); }, zoom: function () { return s().zoom === 'sloppy'; }, unzoom: function () { return !s().zoom; },
    corrAoe: function () { return s().corrOrder === 'aoe'; }, more: function () { return s().more === 'corr'; }, info: function () { return s().info === 'misspec'; }, verdict: function () { return self._presetK() === 'verdict'; } }; }
_tourOkNow() { var st = (this.state || {}).tour, R = this._tourRt(), step = st && R.step(this._tours(), st); if (!step || !step.expect) return true; var f = this._tourOk()[step.expect]; return f ? !!f() : false; }
_tourGo(st) { var R = this._tourRt(), step = st && R.step(this._tours(), st); this.setState({ tour: st, setMenu: false, more: null, info: null }); if (step && step.enter) { var a = this._tourDo()[step.enter]; if (a) a(); } }
// the ring round the tour's target, measured after each render that changes it
_ring() { var st = (this.state || {}).tour, R = this._tourRt(), step = st && R.step(this._tours(), st), want = null;
  if (step && this._root && this._root.querySelector) { var el = this._root.querySelector('[data-tour="' + step.target + '"]'); if (el && el.getBoundingClientRect) { var b = el.getBoundingClientRect(); want = { x: Math.round(b.left - 3), y: Math.round(b.top - 3), w: Math.round(b.width + 6), h: Math.round(b.height + 6) }; } }
  var cur = (this.state || {}).ringBox || null; if (JSON.stringify(cur) !== JSON.stringify(want)) this.setState({ ringBox: want }); }
_segs(t) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; t = String(t || ''); while ((m = re.exec(t)) !== null) { if (m.index > last) out.push({ t: t.slice(last, m.index), pl: true, sub: false, sup: false }); out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < t.length) out.push({ t: t.slice(last), pl: true, sub: false, sup: false }); return out.length ? out : [{ t: '', pl: true, sub: false, sup: false }]; }
// ------------------------------------------------------------------ the values the markup reads
renderVals() {
  var self = this, s = this.state || {}, g = this._GEO(), li = this._li(), layer = this._layer(), pal = this._pals()[this._pal()], REG = this._PANELS(), D = this._data(), r = this._res(), C = this._colors();
  var busy = !!s.busy, explainOn = this._explainOn(), route = this._route(), sp = this._span(), stale = !!r && this._resKey() !== this._wantKey();
  var ex = this._ex(), GV = this._gateView(), recFlag = !!GV && GV.flagged, cssVars = 'pal-' + this._pal();
  var exItem = function (id) { var X = self._explain(id, layer); return { found: X.found, name: X.name, unit: X.unit, sections: X.sections }; };
  var info = function (id) { var on = s.exSel === id; return { show: explainOn, on: on ? 'true' : 'false', aria: 'Explain: ' + self._explain(id, layer).name, go: function () { self.setState({ exSel: on ? null : id }); } }; };
  // ----- the panels
  var lay = this._layout(), more = s.more || null, inf = s.info || null, hov = s.hover || null;
  var panels = lay.map(function (q) { var id = q.panel, R = REG[id], has = !!r && R.avail !== 'none', needs = R.avail === 'none', empty = !needs && !r;
    var opts = self._optsOf(id), isZoom = s.zoom === id, verdict = has ? self._verdict(id) : '';
    var legend = has ? self._legendOf(id, C) : [], flagMark = has && recFlag && id !== 'misspec';
    return { id: id, tour: 'panel-' + id, title: R.title, l: q.x, t: q.y, w: q.w, h: q.h, hdrH: g.hdrH, subH: g.subH,
      avail: self._availLabel(id), availTour: 'avail-' + id, exp: !!R.experimental, expLabel: 'experimental',
      flagMark: flagMark, flagText: flagMark ? 'flagged recording: ' + GV.nFlag + ' of ' + GV.n + ' windows' : '', flagTour: 'flagmark-' + id,
      hasVerdict: !!verdict, verdict: verdict, verdictTour: 'verdict-' + id, verdictCol: id === 'misspec' && recFlag ? C.flag : C.ink,
      hasWhy: explainOn, why: R.why,
      showCv: has, setCanvas: has ? self._canvasRef(id) : null, cvAria: R.title + (verdict ? ': ' + verdict : ''), cvMove: self._cvH(id).move, cvLeave: self._cvH(id).leave, cvClick: self._cvH(id).click, cursor: id === 'marginals' || id === 'windows' ? 'pointer' : 'default',
      dim: busy && has ? '0.45' : '1', waiting: busy, waitLabel: 'Computing',
      hasEmpty: needs || empty, emptyTitle: needs ? 'Not available yet' : busy ? '' : 'Not run yet', emptyText: needs ? R.need : busy ? '' : 'Set the span, the draws and the seed in Inference, then Run.',
      hasHover: !!hov && hov.id === id, hoverText: hov && hov.id === id ? hov.text : '', hoverX: hov && hov.id === id ? Math.min(Math.max(4, q.w - 330), hov.x + 12) : 0, hoverY: hov && hov.id === id ? hov.y + 14 : 0,
      hasLegend: legend.length > 0, legend: legend, over: 'hidden', cvH: '100%', hasLegendOnly: legend.length > 0 && id !== 'windows', legendTour: 'legend-' + id, infoTour: 'info-' + id, emptyTour: 'empty-' + id, hasNav: id === 'windows' && has, navRef: id === 'windows' && has ? self._canvasRef('nav-win') : null, navH: g.navH,
      nav: self._navH('nav-win'), navAria: 'The windows\u2019 view: ' + self._view()[0].toFixed(2) + ' s to ' + self._view()[1].toFixed(2) + ' s of ' + self._T().toFixed(2) + ' s',
      navNow: self._view()[0].toFixed(2), navText: self._view()[0].toFixed(2) + ' s to ' + self._view()[1].toFixed(2) + ' s', navMax: self._T().toFixed(2),
      hasNavMsg: !!s.navMsg && s.navMsg.id === 'nav-win' && id === 'windows', navMsg: s.navMsg && s.navMsg.id === 'nav-win' ? s.navMsg.text : '',
      hasParamSel: (id === 'windows') && has, paramOpts: D.names.map(function (n, j) { return { v: String(j), label: n, sel: j === self._winParam() }; }), paramSet: function (ev) { self.setState({ winParam: +ev.target.value }); },
      hasList: id === 'misspec' && has && li >= 1 && r.nFlag > 0, list: id === 'misspec' && r ? r.gate.filter(function (q2) { return q2.flag; }).map(function (q2) { return { text: 'window ' + (q2.k + 1) + ' \u00b7 subregion ' + (q2.c + 1) + ' \u00b7 ' + q2.t0.toFixed(2) + '\u2013' + (q2.t0 + D.tw).toFixed(2) + ' s', p: 'p ' + q2.p.toFixed(3) }; }) : [],
      listTitle: 'Flagged windows',
      hasWin: id === 'windows' && has && !!self._winSel(), wc: id === 'windows' ? self._winCard() : { on: false }, pbDir: id === 'windows' && has && self._winSel() ? 'row' : 'column',       infoOn: inf === id, infoAria: 'About ' + R.title, toggleInfo: function () { self.setState({ info: inf === id ? null : id, more: null }); },
      infoRows: [{ k: 'Why', v: R.why }, { k: 'Source', v: R.src }, { k: 'Availability', v: self._availLabel(id) + (R.need ? ': ' + R.need : R.experimental ? '; experimental' : '') }].concat(R.code ? [{ k: 'What is drawn', v: R.code }] : []).concat(li >= 3 ? [{ k: 'Keys', v: R.keys }] : []),
      hasOpts: opts.length > 0, moreOn: more === id, moreAria: 'Options of ' + R.title, toggleMore: function () { self.setState({ more: more === id ? null : id, info: null }); }, opts: opts, moreTour: 'more-' + id,
      expandAria: isZoom ? 'Back to the panels' : 'Expand ' + R.title, expandTour: 'expand-' + id, isZoom: isZoom, notZoom: !isZoom, expand: function () { self.setState({ zoom: isZoom ? null : id, more: null, info: null, hover: null }); } }; });
  // ----- the arrangement page (G6)
  var AN = this._arrNow(), ADEF = this._ARRS(), slotSel = s.slotSel || null, B = this._cbox(), where = {};
  Object.keys(AN.slots).forEach(function (k) { where[AN.slots[k]] = k; });
  var miniSlots = this._rects(AN.arr, 100, 100).map(function (q) { var p = AN.slots[q.slot]; return { l: q.x, t: q.y, w: q.w, h: q.h, tour: 'mini-' + q.slot, aria: 'Slot ' + q.slot.slice(1) + (p ? ': ' + REG[p].title : ': empty'), on: slotSel === q.slot ? 'true' : 'false',
    label: p ? REG[p].title : '+', bd: slotSel === q.slot ? pal.accent : pal.line, pick: function () { self.setState({ slotSel: slotSel === q.slot ? null : q.slot }); }, hasX: !!p, clear: function () { self._assign(q.slot, null); } }; });
  var thumbs = Object.keys(ADEF.arrangements).map(function (k) { return { tour: 'thumb-' + k, aria: ADEF.arrangements[k].title, title: ADEF.arrangements[k].title, on: AN.arr === k ? 'true' : 'false', bd: AN.arr === k ? pal.accent : pal.line,
    cells: self._rects(k, 100, 100).map(function (q) { return { l: q.x + 3, t: q.y + 6, w: q.w - 6, h: q.h - 12 }; }), pick: function () { self._pickArr(k); } }; });
  var panelList = this._PIDS().filter(function (p) { return self._avail(p); }).map(function (p) { var fit = !slotSel || self._fits(AN.arr, slotSel, p);
    return { tour: 'plist-' + p, title: REG[p].title, at: where[p] ? 'slot ' + where[p].slice(1) : 'not placed', dis: !fit, tip: fit ? '' : 'needs a wide place', op: fit ? '1' : '0.45', pick: function () { if (slotSel) self._assign(slotSel, p); } }; });
  var presetChips = this._presetList().map(function (k) { var on = self._presetK() === k; return { label: self._PRESETS()[k].title, on: on ? 'true' : 'false', dis: false, pick: function () { self._pickPreset(k); }, bg: on ? pal.sel : 'transparent', fg: pal.ink, bd: on ? pal.accent : pal.line, tour: 'preset-' + k }; });
  presetChips.push({ label: 'My arrangement', on: this._presetK() === 'mine' ? 'true' : 'false', dis: !s.mine, pick: function () { if (s.mine) self.setState({ preset: 'mine', arr: s.mine.arr, slots: s.mine.slots }); }, bg: 'transparent', fg: pal.ink, bd: pal.line, tour: 'preset-mine' });
  // ----- the right menu: Inference and View
  var rm = this._rm(), rmShown = this._rmShown();
  var drawChips = [50, 100, 200].map(function (n) { var on = self._nPost() === n; return { label: String(n), on: on ? 'true' : 'false', dis: false, pick: function () { self.setState({ nPost: n }); }, bg: on ? pal.sel : 'transparent', fg: pal.ink, bd: on ? pal.accent : pal.line, tour: 'draws-' + n }; });
  var exChips = [['well', 'Well specified'], ['mis', 'Misspecified']].map(function (q) { var on = ex === q[0]; return { label: q[1], on: on ? 'true' : 'false', dis: false, pick: function () { self._setEx(q[0]); }, bg: on ? pal.sel : 'transparent', fg: pal.ink, bd: on ? pal.accent : pal.line, tour: 'example-' + q[0] }; });
  var nWin = this._core().windowsIn(sp).length, runState = busy ? 'Computing' : !r ? 'not run yet' : stale ? 'the settings changed: run again' : r.from === 'hpc' ? 'results loaded from the cluster' : 'run \u00b7 computed now';
  var routeLabel = route === 'hpc' ? 'the HPC' : 'this computer';
  // ----- the run panel (V8.2's route, for the inference)
  var P_ = { work: '/home/you/projects/cortical', recs: '/home/you/recordings/cortex_div21', env: 'sbi_env', queue: 'cpu', ncpus: 16, mem: '64gb', wall: '24:00:00' };
  var bundle = P_.work + '/cortical_9el_v2.sbibundle', outDir = P_.work + '/posteriors/culture_01';
  var job = ['# the job\u2019s settings', 'queue: ' + P_.queue, 'cores: ' + P_.ncpus, 'memory: ' + P_.mem, 'wall time: ' + P_.wall, 'environment: ' + P_.env, 'work folder: ' + P_.work, '',
    '# 1. the windows of the recording (all of them; the span ' + sp[0].toFixed(2) + '\u2013' + sp[1].toFixed(2) + ' s selects among them when the results are loaded)',
    'python3 -m sbitool windows --bundle ' + bundle + ' --recording ' + P_.recs + '/culture_01 --adapter spikeinterface --out ' + outDir + '/windows.npz',
    '# 2. the draws, the summaries and the gate', 'python3 -m sbitool infer --bundle ' + bundle + ' --windows ' + outDir + '/windows.npz --out ' + outDir + ' --n-post ' + this._nPost() + ' --seed ' + this._seed()].join('\n');
  var steps = [['Windows of the span', 'the recording\u2019s IFR cut into whole windows of ' + D.tw.toFixed(2) + ' s'], ['Posterior draws', this._nPost() + ' per window, ' + (this._nPost() / D.M) + ' from each of the ' + D.M + ' networks'], ['The misspecification gate', 'each window against the null set'], ['Summaries', 'quantiles, contraction, the pooled posterior']].map(function (q, i) { return { name: q[0], line: q[1], tour: 'run-step-' + i }; });
  var params = [{ k: 'Span', v: sp[0].toFixed(2) + '\u2013' + sp[1].toFixed(2) + ' s (' + nWin + ' windows)' }, { k: 'Draws per window', v: this._nPost() + ' draws' }, { k: 'Seed', v: String(this._seed()) }, { k: 'Networks', v: D.M + ' (the bundle\u2019s ensemble)' }];
  // ----- the settings menu (V1)
  var setOn = !!s.setMenu, closeSet = function () { self._setMenu(false); };
  var setLayers = ['guided', 'standard', 'expert', 'author'].map(function (L) { var on = layer === L; return { id: 'settings-layer-' + L, on: on ? 'true' : 'false', mark: on ? '\u25cf' : '', label: L.charAt(0).toUpperCase() + L.slice(1), pick: function () { self.setState({ layer: L, more: null, info: null, zoom: s.zoom && li >= REG[s.zoom].min ? s.zoom : null }); } }; });
  var setPals = Object.keys(this._pals()).map(function (k) { var on = self._pal() === k, P2 = self._pals()[k]; return { id: 'settings-palette-' + k, on: on ? 'true' : 'false', mark: on ? '\u25cf' : '', label: P2.label, ground: P2.ground, accent: P2.accent, pick: function () { self.setState({ pal: k }); } }; });
  // ----- the tour
  var TR = this._tourRt(), TT = this._tours(), tst = s.tour || null, tv = TR.view(TT, tst, layer, this._tourOkNow()), rb = s.ringBox, vw = typeof window !== 'undefined' ? window.innerWidth || 1440 : 1440, vh = typeof window !== 'undefined' ? window.innerHeight || 900 : 900;
  var coachW = 340, coachH = 260, cx = 70, cy = vh - g.barH - coachH - 12; if (rb && rb.x < cx + coachW + 20 && rb.y + rb.h > cy) { cx = Math.max(70, vw - this._rmW() - coachW - 16); if (rb.x + rb.w > cx - 10 && rb.y + rb.h > cy) cy = g.topH + 12; }
  var stepNow = tst && TR.step(TT, tst);
  // ----- the explanation card (the "i" of a setting)
  var X = s.exSel ? exItem(s.exSel) : null;
  var legendRow = function () { return []; };
  return {
    rootCls: 'wb ' + cssVars + (this._font() === 'Lora' ? ' font-lora' : '') + (this._motionOn() ? '' : ' wb-still'), setRoot: this._rootRef(), geo: g,
    onKey: function (ev) { if (!ev || ev.key !== 'Escape') return; var S0 = self.state || {};
      if (S0.setMenu) { self._setMenu(false); return; } if (S0.runPanel) { self._focusAfter = 'route'; self.setState({ runPanel: false }); return; }
      if (S0.more || S0.info) { self.setState({ more: null, info: null }); return; } if (S0.winSel !== undefined && S0.winSel !== null) { self.setState({ winSel: null, zoom: S0.zoomByWin ? null : S0.zoom, zoomByWin: false }); return; } if (S0.exSel) { self.setState({ exSel: null }); return; } if (S0.zoom) { self.setState({ zoom: null }); return; } if (S0.page) self.setState({ page: null }); },
    // the top bar
    layerName: layer.charAt(0).toUpperCase() + layer.slice(1), modelName: 'cortical_9el_v2', recName: 'culture_01', illus: 'illustrative data',
    setOn: setOn, toggleSet: function () { self._setMenu(!setOn); }, closeSet: closeSet, setGear: this._gearRef(), setKey: function (ev) { self._setKey(ev); },
    setLayers: setLayers, setPals: setPals, setExplainOn: explainOn ? 'true' : 'false', setExplainLabel: explainOn ? 'on' : 'off', setExplain: function () { self.setState({ explain: !explainOn }); },
    setMotionOn: this._motionOn() ? 'true' : 'false', setMotionLabel: this._motionOn() ? 'on' : 'off', setMotion: function () { var on = !self._motionOn(); if (!on) self._loopOff(); self.setState({ motion: on }); },
    // the rail and its pages
    railItems: [{ tour: 'rail-arrange', label: 'Arrangement', on: this._page() === 'arrange' ? 'true' : 'false', bar: this._page() === 'arrange' ? pal.accent : 'transparent', col: pal.muted, icon: 'M3 3h6v6H3z M11 3h6v6h-6z M3 11h6v6H3z M11 11h6v6h-6z', pick: function () { self.setState({ page: self._page() === 'arrange' ? null : 'arrange' }); } }],
    toursOn: this._page() === 'tours' ? 'true' : 'false', toursBar: this._page() === 'tours' ? pal.accent : 'transparent', toggleTours: function () { self.setState({ page: self._page() === 'tours' ? null : 'tours' }); },
    sheetOn: !!this._page(), sheetTitle: this._page() === 'tours' ? 'Tutorials' : 'Arrangement', sheetW: g.sheetW, closeSheet: function () { self.setState({ page: null }); },
    pgArrange: this._page() === 'arrange', pgTours: this._page() === 'tours',
    miniAspect: (B.h / Math.max(1, B.w) * 100).toFixed(2), miniSlots: miniSlots, thumbs: thumbs, panelList: panelList, presetChips: presetChips, slotSelLabel: slotSel ? 'slot ' + slotSel.slice(1) + ' picked: choose a panel' : 'pick a slot, then a panel',
    resetArr: function () { self._pickPreset('verdict'); }, showArrJson: li >= 2, arrJson: JSON.stringify({ layout: 'posteriors', arrangement: AN.arr, slots: AN.slots }),
    layerNote: ['Guided: the verdict of the check, the marginals, the windows. Standard adds the pairs, the correlation matrix, the stiff and sloppy directions and the two checks not available yet; Expert the members and the local calibration; Author the keys of every number.',
      'Standard: every main panel. Expert adds the members and the local calibration (experimental); Author the keys of every number.', 'Expert: every panel, the members and the local calibration (experimental) included. Author adds the keys of every number.', 'Author: every panel, with the keys of every number in its information and its hover texts.'][li],
    tourItems: TR.list(TT).map(function (t) { return { title: t.title, about: t.about, minutes: t.minutes, steps: t.steps, start: function () { self._tourGo({ id: t.id, i: 0 }); var f = self._tourDo().start; f(); }, tour: 'tour-' + t.id }; }),
    // the centre
    setCentre: this._centreCb(), panels: panels, noPanels: !panels.length, emptyText: 'No panel is placed', openArrange: function () { self.setState({ page: 'arrange' }); },
    // the right menu
    rmW: this._rmW(), rmOpen: rmShown, rmClosed: !rmShown, rmToggle: function () { self.setState({ rm: Object.assign({}, rm, { open: !rmShown }), page: null }); }, rmToggleAria: rmShown ? 'Collapse the menu' : 'Expand the menu',
    rmInfOn: rm.inf, rmInfChev: rm.inf ? '\u2212' : '+', rmInfT: function () { self.setState({ rm: Object.assign({}, rm, { inf: !rm.inf }) }); }, rmViewOn: rm.view, rmViewChev: rm.view ? '\u2212' : '+', rmViewT: function () { self.setState({ rm: Object.assign({}, rm, { view: !rm.view }) }); },
    rmInfFlex: rm.inf ? '1 1 auto' : '0 0 auto', rmViewFlex: rm.view ? '0 1 auto' : '0 0 auto',
    rmStrip: [{ id: 'strip-infer', label: 'Inference', icon: 'M3 15c3 0 4-10 7-10s4 10 7 10', pick: function () { self.setState({ rm: { open: true, inf: true, view: rm.view }, page: null }); } },
      { id: 'strip-view', label: 'View', icon: 'M2 10c2.5-4 5-6 8-6s5.5 2 8 6c-2.5 4-5 6-8 6s-5.5-2-8-6z M10 8a2 2 0 1 0 0.01 0z', pick: function () { self.setState({ rm: { open: true, inf: rm.inf, view: true }, page: null }); } }],
    routeLabel: 'Run on ' + routeLabel, routeAria: 'Where the inference runs: ' + routeLabel + '. Open the Run panel', routeRef: this._routeRef(), runPanelOn: !!s.runPanel, toggleRoute: function () { self._focusAfter = s.runPanel ? 'route' : 'run'; self.setState({ runPanel: !s.runPanel, setMenu: false }); },
    spanText: sp[0].toFixed(2) + '\u2013' + sp[1].toFixed(2) + ' s', spanWin: nWin + ' whole windows (' + D.C + ' subregions)', spanRef: this._canvasRef('nav-span'), spanNav: this._navH('nav-span'),
    spanAria: 'The span: ' + sp[0].toFixed(2) + ' s to ' + sp[1].toFixed(2) + ' s of ' + this._T().toFixed(2) + ' s; arrows move it, Shift and arrows resize it, Home and End go to the ends', spanNow: sp[0].toFixed(2), spanMax: this._T().toFixed(2),
    hasSpanMsg: !!s.navMsg && s.navMsg.id === 'nav-span', spanMsg: s.navMsg && s.navMsg.id === 'nav-span' ? s.navMsg.text : '', navH: g.navH,
    drawChips: drawChips, seedV: String(this._seed()), seedSet: function (ev) { var v = parseInt(ev.target.value, 10); self.setState({ seed: isFinite(v) && v >= 0 ? v : self._data().defaults.seed }); },
    infoSpan: info('recording_span'), infoDraws: info('n_post_draws'), infoSeed: info('sample_seed'), infoRoute: info('run_route'), infoCoord: info('display_coordinates'),
    showCoord: true, coordChips: [{ label: 'Physical units', on: 'false', dis: true, pick: function () {}, bg: 'transparent', fg: pal.ink, bd: pal.line, tour: 'coord-physical' }, { label: '0 to 1 scale', on: 'true', dis: false, pick: function () {}, bg: pal.sel, fg: pal.ink, bd: pal.accent, tour: 'coord-unit' }],
    coordNote: 'The model file declares no ranges for its parameters, so every panel shows them on the 0 to 1 scale the networks work in.',
    batchV: D.batch_rows + ' windows', batchNote: 'The model\u2019s own value, not a setting: another split of the windows would change the draws (not the distribution they come from).', infoBatch: info('sample_batch_rows'),
    showCmd: li >= 2, cmdText: 'python3 -m sbitool infer \\\n  --bundle cortical_9el_v2.sbibundle \\\n  --recording culture_01 --adapter spikeinterface \\\n  --n-post ' + this._nPost() + ' --seed ' + this._seed() + ' --out results/',
    cmdCopyLabel: s.cmdCopied ? 'Copied' : 'Copy', cmdCopy: function () { try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText('python3 -m sbitool infer --bundle cortical_9el_v2.sbibundle --recording culture_01 --adapter spikeinterface --n-post ' + self._nPost() + ' --seed ' + self._seed() + ' --out results/'); } catch (e) { /* the clipboard may be refused */ } self.setState({ cmdCopied: true }); },
    pv: this._progView(), runLabel: route === 'hpc' ? 'Prepare the job' : r ? 'Run again' : 'Run', runDis: busy, runGo: function () { if (route === 'hpc') { self._focusAfter = 'run'; self.setState({ runPanel: true }); } else self._run(); },
    runState: runState, runStateCol: stale ? pal.flag : pal.muted, isHpc: route === 'hpc', loadResults: function () { self._load(); }, hasRunMsg: !!s.runMsg, runMsg: s.runMsg || '',
    exChips: exChips, presetChipsV: presetChips.filter(function (q) { return q.tour !== 'preset-mine'; }), openArrange2: function () { self.setState({ page: 'arrange' }); },
    focusOpts: D.names.map(function (n, j) { return { v: String(j), label: n, sel: j === self._focus() }; }), focusSet: function (ev) { self.setState({ focus: +ev.target.value }); }, hasFocusSel: !!r,
    // the run panel
    rpRoutes: [['local', 'This computer', 'The tool samples the posterior here and draws the panels as soon as it is done.'], ['hpc', 'The HPC', 'The page writes the job; you submit it on the cluster, then load its results here.']].map(function (q) { var on = route === q[0];
      return { label: q[1], line: q[2], on: on ? 'true' : 'false', mark: on ? '\u25cf' : '\u25cb', tour: 'route-' + q[0], pick: function () { self.setState({ route: q[0] }); } }; }),
    rpSteps: steps, rpParams: params, rpLocal: route === 'local', rpHpc: route === 'hpc', rpJob: job, rpFile: outDir + '/infer.job', rpCopied: !!s.copied, rpCopyLabel: s.copied ? 'Copied' : 'Copy',
    rpCopy: function () { try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText(job); } catch (e) { /* the clipboard may be refused */ } self.setState({ copied: true }); },
    rpRight: this._rmW() + 8, rpTop: g.topH + 8, rpClose: function () { self._focusAfter = 'route'; self.setState({ runPanel: false }); }, rpTogether: 'One command performs the four together.',
    rpCfg: li >= 3, rpCfgJson: JSON.stringify({ span: [+sp[0].toFixed(2), +sp[1].toFixed(2)], n_post: this._nPost(), seed: this._seed(), route: route }),
    // the status bar
    sbRec: 'culture_01 \u00b7 ' + this._T().toFixed(0) + ' s', sbSpan: 'span ' + sp[0].toFixed(2) + '\u2013' + sp[1].toFixed(2) + ' s \u00b7 ' + this._nPost() + ' draws \u00b7 seed ' + this._seed(),
    sbHasGate: !!GV, sbGate: GV ? (GV.flagged ? '\u2691 ' : '\u2713 ') + GV.nFlag + ' of ' + GV.n + ' windows flagged' : '', sbGateCol: GV && GV.flagged ? pal.flag : pal.ok, sbTour: !!tst, sbTourText: 'tutorial',
    busy: busy, busyLabel: 'Computing', spinRef: this._canvasRef('spin'), spinVis: busy ? 'visible' : 'hidden',
    // explanations
    exOn: !!X, exTitleS: X ? this._segs(X.name) : [], exHasUnit: !!X && !!X.unit, exUnit: X ? X.unit : '', exSections: X ? X.sections.map(function (q) { return { label: q.label, textS: self._segs(q.text) }; }) : [], exClose: function () { self.setState({ exSel: null }); },
    // the tour
    tourOn: tv.on, tTitle: tv.title, tCount: tv.count, tStepTitle: tv.stepTitle, tTextS: this._segs(tv.text), tWaiting: tv.waiting, tHasAction: tv.hasAction, tCanBack: tv.on && !tv.isFirst, tCanNext: tv.on && tv.canNext && !tv.isLast, tCanFinish: tv.on && tv.isLast && tv.canNext,
    tDo: function () { var a = stepNow && stepNow.action && self._tourDo()[stepNow.action]; if (a) a(); }, tNext: function () { self._tourGo(TR.next(TT, tst)); }, tBack: function () { self._tourGo(TR.prev(TT, tst)); }, tEnd: function () { self.setState({ tour: null, ringBox: null }); },
    coachX: cx, coachY: cy, coachW: coachW, coachH: coachH, ringOn: !!tst && !!rb, ringX: rb ? rb.x : 0, ringY: rb ? rb.y : 0, ringW: rb ? rb.w : 0, ringH: rb ? rb.h : 0
  };
}
_winCard() { var self = this, D = this._data(), C = this._colors(), ws = this._winSel();
  if (!ws || !this._res()) return { on: false };
  return { on: true, winTitle: self._winSel() ? 'Subregion ' + (self._winSel().c + 1) + ' \u00b7 window ' + (self._winSel().k + 1) : '',
      winTime: self._winSel() ? self._winSel().t0.toFixed(2) + ' to ' + (self._winSel().t0 + D.tw).toFixed(2) + ' s' : '', winGate: self._winSel() ? 'Gate p = ' + self._winSel().p.toFixed(3) : '',
      winGateNote: self._winSel() ? (self._winSel().flag ? 'flagged (flagged below ' + D.gate.alpha + ')' : 'not flagged (flagged below ' + D.gate.alpha + ')') : '', winGateCol: self._winSel() && self._winSel().flag ? C.flag : C.muted,
      winTraceRef: self._canvasRef('wtrace'), winMargRef: self._canvasRef('wmarg'), winClose: function () { self.setState({ winSel: null, zoom: (self.state || {}).zoomByWin ? null : (self.state || {}).zoom, zoomByWin: false }); },
      winCap: 'The window\u2019s IFR: what the networks read. Right: its posterior, every parameter, median and 90 % interval.', }; }
_optsOf(id) { var self = this, s = this.state || {}, pal = this._pals()[this._pal()], r = this._res(); if (!r) return [];
  var chip = function (label, on, pick, tour) { return { label: label, on: on ? 'true' : 'false', dis: false, pick: pick, bg: on ? pal.sel : 'transparent', fg: pal.ink, bd: on ? pal.accent : pal.line, tour: tour || '' }; };
  var row = function (name, chips) { return { name: name, chips: chips }; };
  if (id === 'marginals') return [row('Order', [chip('By contraction', s.margOrder !== 'index', function () { self.setState({ margOrder: 'contr' }); }), chip('By number', s.margOrder === 'index', function () { self.setState({ margOrder: 'index' }); })])];
  if (id === 'corr') return [row('Order', [chip('By contraction', !s.corrOrder || s.corrOrder === 'contr', function () { self.setState({ corrOrder: 'contr' }); }), chip('Clustered', s.corrOrder === 'aoe', function () { self.setState({ corrOrder: 'aoe' }); }, 'corr-aoe'), chip('By number', s.corrOrder === 'index', function () { self.setState({ corrOrder: 'index' }); })])];
  if (id === 'sloppy') return [row('Stiff direction', [0, 1, 2].map(function (k) { return chip('v' + (k + 1), (s.stiffK || 0) === k, function () { self.setState({ stiffK: k }); }); })),
    row('Sloppy direction', [0, 1, 2].map(function (k) { return chip('v' + (self._data().p - k), (s.sloppyK || 0) === k, function () { self.setState({ sloppyK: k }); }); }))];
  if (id === 'windows') return [row('Subregions', [chip('All', s.winSub === undefined || s.winSub === null, function () { self.setState({ winSub: null }); })].concat([0, 1, 2, 3].map(function (c) { return chip(String(c + 1), s.winSub === c, function () { self.setState({ winSub: c }); }); })))];
  if (id === 'members') return [row('Order', [chip('By contraction', s.memOrder !== 'spread', function () { self.setState({ memOrder: 'contr' }); }), chip('By disagreement', s.memOrder === 'spread', function () { self.setState({ memOrder: 'spread' }); })])];
  if (id === 'pairs') { var cur = this._pairs(); return [row('Parameters (2 to 5)', r.order.map(function (j) { var on = cur.indexOf(j) >= 0; return chip(self._nm(j), on, function () { var n = on ? cur.filter(function (q) { return q !== j; }) : cur.concat([j]);
    if (n.length >= 2 && n.length <= 5) self.setState({ pairs: r.order.filter(function (q) { return n.indexOf(q) >= 0; }) }); }); }))]; }
  return []; }
_legendOf(id, C) { var it = this._legendItems(id, C), PATH = { circle: 'M7 3.5a3.5 3.5 0 1 0 0.01 0z', square: 'M3.8 3.8h6.4v6.4H3.8z', triangle: 'M7 3l4 7H3z', diamond: 'M7 2.5l4 4.5-4 4.5-4-4.5z', 'tri-down': 'M7 11l4-7H3z', cross: 'M3.5 3.5l7 7M3.5 10.5l7-7', band: 'M1 4h12v6H1z', dash: 'M1 7h3M6 7h3M11 7h2' };
  return it.map(function (q) { var line = q.shape === 'cross' || q.shape === 'dash'; return { d: PATH[q.shape], fill: line ? 'none' : q.col, stroke: line ? q.col : 'none', op: q.shape === 'band' ? '0.35' : '1', label: q.label }; }); }
_legendItems(id, C) { var D = this._data();
  if (id === 'windows') return [0, 1, 2, 3].map(function (c) { return { shape: ['circle', 'square', 'triangle', 'diamond'][c], col: [C.accent, C.accent2, C.accent3, C.ink][c], label: String(c + 1), fill: true }; }).concat([{ shape: 'cross', col: C.flag, label: 'flagged', fill: false }]);
  if (id === 'members') return [0, 1, 2, 3, 4].map(function (k) { return { shape: ['circle', 'square', 'triangle', 'diamond', 'tri-down'][k], col: [C.accent, C.accent2, C.accent3, C.ink, C.muted][k], label: 'network ' + (k + 1), fill: true }; });
  if (id === 'local') return [{ shape: 'band', col: C.accent2, label: 'binomial band, 95 %, n = ' + D.n_cal, fill: true }, { shape: 'dash', col: C.muted, label: 'diagonal', fill: false }];
  return []; }
}
