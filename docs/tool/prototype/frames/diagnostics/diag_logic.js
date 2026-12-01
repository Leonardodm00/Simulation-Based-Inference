class Component extends DCLogic {
// The Network diagnostics layout (Diagnostics.dc.html; contract V10, D-238 item 4): the checks of the encoder and of
// the NPE, which need only the model. Two groups, "NPE" and "Encoder", each with a verdict computed from the data at
// its head; every panel a window with a head (title, availability, "i", options, Expand) and a verdict at its foot.
// The data are ILLUSTRATIVE (diag_data.py, seeded): three examples (well calibrated, overconfident, biased) on two
// held-out sets, every number computed there with the pipeline's own estimators; this file only chooses, words and
// draws them. The shell (top bar, settings menu, rail and its pages, right menu, status bar, tours) is the family's
// (frames/processing), written anew here. Since D-239 the rail's first page holds the model's card (the front page's
// Model step was removed), with the per-network table and the search's trials.
// ------------------------------------------------------------------ the inlined parts
_draw() { if (this._DR) return this._DR;
/*DIAG_DRAW*/
/*LOGO_SPINNER*/
  this._DR = { d: diagDraw(), spin: logoSpinner }; return this._DR; }
_explain(id, layer) {
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer);
}
_names() { if (!this._NM) this._NM = /*NAMES*/; return this._NM; }
_palsJ() { if (!this._PJ) this._PJ = /*PALS*/; return this._PJ; }
_data() { if (!this._DD) this._DD = /*DATA*/; return this._DD; }
_tours() { if (!this._TT) this._TT = /*TOURS*/; return this._TT; }
_tr() {
/*TOUR_RT*/
  return { tourList: tourList, tourFind: tourFind, tourView: tourView, tourNext: tourNext, tourPrev: tourPrev };
}
// ------------------------------------------------------------------ fixed tables
_L() { return ['guided', 'standard', 'expert', 'author']; }
_LN() { return { guided: 'Guided', standard: 'Standard', expert: 'Expert', author: 'Author' }; }
_EX() { return [['calibrated', 'well calibrated'], ['overconfident', 'overconfident'], ['biased', 'biased']]; }
_SPL() { return [['test', 'Test split'], ['calibration', 'Calibration split']]; }
// the panels: what each shows is a row of docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md, section 1 ("why", "source" and
// "code" are that row's columns, verbatim or nearly); layer = the lowest layer that shows it; span in columns;
// avail = the note's last column read as a state; check = the check that computes it here (none: run records only)
_PANELS() {
  var COV = { why: 'Says whether the joint posterior is on average too narrow or too broad; cannot say which parameter.', src: 'Deistler et al., practical guide, sec. 3.4, Fig. 7c, App. A5; Hermans et al., "A trust crisis" (coverage as the criterion; ensembles more reliable).', code: 'npe_diagnostics.py (SBC / expected coverage).' };
  var SBC = { why: 'Says which marginal is too narrow, too broad or skewed; passes when only correlations are wrong.', src: 'Practical guide Fig. 7c, A5. The choice of test quantities changes what SBC can detect, and the prior passes plain SBC: Modrak et al. 2025, doi:10.1214/23-ba1404 (abstract only).', code: 'npe_diagnostics.py (SBC / expected coverage).' };
  var RUN = { why: 'The search\'s objective is the held-out NLL; the curves are what the removed Training step showed.', src: 'The project\'s deck pack, G.6.', code: 'Run records.' };
  var INF = { why: 'How many directions of the parameters the embedding carries; culture-invariance.', src: 'SBI_PIPELINE.md sec. 10; the deck pack, sec. D.', code: 'npe_diagnostics.py, replicate_statistic.py.' };
  return [
    { id: 'coverage', g: 'npe', title: 'Expected coverage', layer: 0, span: 1, avail: 'loaded', check: 'coverage', t: COV, key: 'npe_diagnostics.expected_coverage; npe_local.hpd_values' },
    { id: 'sbcgrid', g: 'npe', title: 'SBC, every parameter', layer: 0, span: 2, avail: 'loaded', check: 'sbc', t: SBC, key: 'npe_diagnostics.simulation_based_calibration' },
    { id: 'sbc', g: 'npe', title: 'SBC, one parameter', layer: 1, span: 2, avail: 'loaded', check: 'sbc', t: SBC, param: true, key: 'npe_diagnostics.simulation_based_calibration' },
    { id: 'tarp', g: 'npe', title: 'TARP coverage', layer: 1, span: 1, avail: 'na', check: 'tarp', key: 'npe_diagnostics.tarp (reference_points given)',
      t: { why: 'Coverage from samples alone with random reference points; with data-dependent reference points it detects an uninformative estimator, which HPD coverage does not.', src: 'Lemos et al. (TARP), sec. 3, 4.3, Fig. 4-5.', code: 'Not verified that the pipeline computes it.' } },
    { id: 'recovery', g: 'npe', title: 'Parameter recovery', layer: 1, span: 1, avail: 'loaded', check: 'recovery', param: true, key: 'sim_metrics (the bundle); numpy.quantile, linear',
      t: { why: 'The plain reading of accuracy next to calibration.', src: 'Practical guide Fig. 8-10 (worked examples); the layout is our own reasoning.', code: 'The bundle\'s simulated metrics (sim_metrics).' } },
    { id: 'contraction', g: 'npe', title: 'Contraction per parameter', layer: 1, span: 1, avail: 'loaded', check: 'contraction', key: 'npe_diagnostics.posterior_contraction',
      t: { why: 'Which parameters the data inform at all.', src: 'SBI_PIPELINE.md sec. 10; practical guide Fig. 10g orders marginals by spread relative to the prior.', code: 'npe_diagnostics.py; per window in the tool.' } },
    { id: 'logprob', g: 'npe', title: 'Held-out log-probability', layer: 2, span: 1, avail: 'loaded', check: 'logprob', t: RUN, key: 'log q(theta* | x) per network; the ensemble mixture' },
    { id: 'local', g: 'npe', title: 'Local calibration', layer: 2, span: 2, avail: 'loaded', check: 'local', exp: true, key: 'npe_local.local_coverage_test (k-NN estimate, n_neighbors 50)',
      t: { why: 'Global checks average errors out; local ones say where and how.', src: 'Zhao, Dalmasso et al., "Diagnostics for conditional density models" (GCT, LCT, P-P plots); practical guide sec. 3.4, Fig. 7d, 10e.', code: 'npe_local.py, with two of its checks still open: shown as experimental.' } },
    { id: 'curves', g: 'npe', title: 'Training and validation', layer: 2, span: 1, avail: 'loaded', check: null, t: RUN, key: 'run records: per epoch, train and validation loss' },
    { id: 'trials', g: 'npe', title: 'The search\'s trials', layer: 2, span: 1, avail: 'loaded', check: null, t: RUN, key: 'run records: the search ledger, the refitted trial' },
    { id: 'spectrum', g: 'enc', title: 'Effective rank', layer: 0, span: 1, avail: 'loaded', check: 'spectrum', key: 'joint_diagnostics.effective_rank',
      t: { why: 'A collapsed embedding passes other diagnostics vacuously.', src: 'Schmitt et al., Fig. 8b (cumulative explained variance of the summary space); witness_usage.md sec. 10.', code: 'joint_diagnostics.py (effective_rank).' } },
    { id: 'embedding', g: 'enc', title: 'Embedding', layer: 1, span: 1, avail: 'loaded', check: 'embedding', param: true, key: 'joint_diagnostics.cluster_scores (ARI, silhouette)',
      t: { why: 'Whether the embedding orders the simulations by what is inferred. ARI and silhouette are logged, never optimised.', src: 'The project\'s deck pack, G.6.', code: 'Logged.' } },
    { id: 'info', g: 'enc', title: 'Information spectrum', layer: 2, span: 1, avail: 'loaded', check: 'info', t: INF, key: 'npe_diagnostics.information_spectrum' },
    { id: 'replicate', g: 'enc', title: 'Replicate consistency', layer: 2, span: 1, avail: 'loaded', check: 'replicate', t: INF, key: 'replicate_statistic.replicate_statistic (correct_mc), p_eff_from_trace' }];
}
_CHECKS() { return [['coverage', 'Expected coverage'], ['sbc', 'SBC'], ['tarp', 'TARP'], ['recovery', 'Recovery'], ['contraction', 'Contraction'], ['local', 'Local calibration'],
  ['logprob', 'Held-out log-probability'], ['spectrum', 'Effective rank'], ['embedding', 'Embedding'], ['info', 'Information spectrum'], ['replicate', 'Replicate consistency']]; }
_PRESETS() { return [['Overview', ['coverage', 'sbcgrid', 'spectrum']], ['Calibration', ['coverage', 'sbcgrid', 'sbc', 'tarp', 'local']], ['Accuracy', ['recovery', 'contraction', 'logprob']],
  ['Training', ['curves', 'trials', 'logprob']], ['Encoder', ['spectrum', 'embedding', 'info', 'replicate']], ['All', null]]; }
// the model's card and file (D-239: from the front page's old Model window, docs/tool/prototype/viewer/gen3.py at 76e8c0d,
// its example values; "Infers" names this layout's 23 parameters). The card's fields still "TODO" are shown as written.
_CARD() { return { title: 'Cortical culture, 9-electrode subregions', question: 'Which synaptic parameters explain the bursting of mature cortical cultures?',
  trained: 'simulated spiking networks, 5 neural networks, arm ' + (this._names().arms.A2 || 'A2'), reads: '4 regions of 9 electrodes, 10-ms bins, windows of 2.56 s',
  authors: 'to fill \u00b7 CC BY 4.0', fields: 13, todo: ['Parameters held fixed', 'References', 'Limitations'],
  file: 'cortical_9el_v2', sha: '9f2c41d0\u2026c8d9e0f', check: 'passed', software: 'torch 2.10 \u00b7 sbi 0.27', cfg: 'projects/cortical/cortical.json',
  gate: [0.27, 0.35, 0.22, 0.41, 0.30] }; }
// ------------------------------------------------------------------ state
_s() { return this.state || {}; }
_layer() { var l = this._s().layer || this.props.layer || 'guided'; return this._L().indexOf(l) >= 0 ? l : 'guided'; }
_li() { return this._L().indexOf(this._layer()); }
_pal() { return this._s().pal || this.props.palette || 'rose'; }
_explainOn() { var s = this._s(); return s.explain != null ? s.explain : !!this.props.explanations; }
_paused() { var s = this._s(); return s.paused != null ? s.paused : false; }
_ex() { return this._s().ex || this.props.example || 'calibrated'; }
_split() { return this._s().split || 'test'; }
_case() { return this._data().cases[this._split() + '/' + this._ex()]; }
_param() { var s = this._s(); return s.param != null ? s.param : this._data().k0; }
_preset() { var s = this._s(); if (s.preset) return s.preset; if (this.props.preset && this.props.preset !== 'auto') return this.props.preset; return this._li() === 0 ? 'Overview' : 'All'; }
_opt(id, k, def) { var o = (this._s().opts || {})[id] || {}; return o[k] == null ? def : o[k]; }
_setOpt(id, k, v) { var O = Object.assign({}, this._s().opts || {}); O[id] = Object.assign({}, O[id] || {}); O[id][k] = v; this.setState({ opts: O }); }
_page() { var s = this._s(); return s.page !== undefined ? s.page : (this.props.page && this.props.page !== 'none' ? this.props.page : null); }
_visible() {
  var li = this._li(), pr = this._PRESETS().filter((p) => p[0] === this._preset())[0], hid = this._s().hidden || {};
  return this._PANELS().filter((p) => p.layer <= li && (!pr || !pr[1] || pr[1].indexOf(p.id) >= 0) && !hid[p.id]);
}
_availOf(p) { var c = this._s().computed || {}; return p.check && c[p.check] ? 'here' : p.avail; }
_waiting(p) { var w = this._s().computing; return !!(w && p.check && w[p.check]); }
// ------------------------------------------------------------------ colours
_C() {
  var J = this._palsJ(), p = J.palettes[this._pal()] || J.palettes[J.order[0]];
  return { sans: this._s().font === 'Lora' ? 'Lora, Georgia, serif' : 'Lato, system-ui, sans-serif', ink: p.ink, muted: p.muted, accent: p.accent, accent2: p.accent2, accent3: p.accent3,
    flag: p.flag, ok: p.ok, line: p.line, hair2: p.hair2, surface: p.surface, seq: p.seq1 };
}
// the five networks: told apart by hue and by the line's form (contract V10.6)
_MST(C) { return [{ col: C.accent2, dash: [] }, { col: C.accent3, dash: [6, 3] }, { col: C.accent2, dash: [2, 3] }, { col: C.accent3, dash: [8, 3, 2, 3] }, { col: C.muted, dash: [1, 3] }]; }
_th(k) { return '\u03b8' + (k + 1); }
// ------------------------------------------------------------------ numbers into words (every verdict computed from the data)
_f(v, d) { return (Math.abs(v) < 0.5 * Math.pow(10, -d) ? 0 : v).toFixed(d); }
_pc(v) { return Math.round(v * 100) + '%'; }
_shape(cs, k) {             // the pipeline's naming of a failed rank test (npe_diagnostics._rank_uniformity), on the mid-rank fractions
  var mf = cs.sbc.mean_frac[k], ce = cs.sbc.centre[k];
  if (mf < 0.40) return 'biased high (the truth ranks low)';
  if (mf > 0.60) return 'biased low (the truth ranks high)';
  if (ce > 0.27) return 'too narrow (U-shaped ranks)';
  if (ce < 0.23) return 'too broad (ranks heap in the centre)';
  return 'not uniform';
}
_sbcOut(cs) { return cs.sbc.D.map((d, k) => d > cs.sbc.eps ? k : -1).filter((k) => k >= 0); }
_V() { if (this._Vc && this._Vc.s === this.state && this._Vc.pal === this.props) return this._Vc.v; var v = this._V0(); this._Vc = { s: this.state, pal: this.props, v: v }; return v; }
_V0() {
  var cs = this._case(), D = this._data(), k = this._param(), th = this._th(k), V = {};
  var cv = cs.cov, ok = cv.dev <= cv.eps;
  V.coverage = { ok: ok, text: ok ? 'Coverage follows the diagonal (largest gap ' + this._f(cv.dev, 2) + ', band \u00b1' + this._f(cv.eps, 2) + '): on average neither too narrow nor too broad.'
    : 'Coverage ' + (cv.mean_signed < 0 ? 'below' : 'above') + ' the diagonal (largest gap ' + this._f(cv.dev, 2) + ', band \u00b1' + this._f(cv.eps, 2) + '): the credible regions ' + (cv.mean_signed < 0 ? 'hold the true values less often than they claim: too narrow (overconfident) or shifted (biased); SBC says which parameters.' : 'hold the true values more often than they claim: too broad (conservative).') };
  var out = this._sbcOut(cs), fam = cs.sbc.D.filter((d) => d > cs.sbc.eps_family).length;
  var shapes = {}; out.forEach((q) => { var s = this._shape(cs, q).split(' (')[0]; shapes[s] = (shapes[s] || 0) + 1; });
  var shapeTxt = Object.keys(shapes).map((s) => shapes[s] + ' ' + s).join(', ');
  V.sbcgrid = { ok: fam === 0, text: out.length + ' of ' + D.P + ' marginals outside the 99% band' + (out.length ? ' (' + out.slice(0, 6).map((q) => this._th(q)).join(', ') + (out.length > 6 ? ', \u2026' : '') + '; ' + shapeTxt + ')' : '')
    + '; as a family, ' + (fam === 0 ? 'consistent with uniform ranks' : 'not uniform') + ' (corrected for ' + D.P + ' tests).' };
  var dk = cs.sbc.D[k], ok1 = dk <= cs.sbc.eps;
  V.sbc = { ok: ok1, text: th + ': ' + (ok1 ? 'ranks uniform within the 99% band (largest gap ' + this._f(dk, 3) + ', band \u00b1' + this._f(cs.sbc.eps, 3) + ').' : 'ranks outside the 99% band (largest gap ' + this._f(dk, 3) + '): ' + this._shape(cs, k) + '.') };
  var computedTarp = !!(this._s().computed || {}).tarp, tp = cs.tarp, okT = tp.dev <= tp.eps;
  V.tarp = computedTarp ? { ok: okT, text: 'Computed here on illustrative data. ' + (okT ? 'The curve follows the diagonal (largest gap ' + this._f(tp.dev, 2) + ', band \u00b1' + this._f(tp.eps, 2) + ').' : 'The curve leaves the band (largest gap ' + this._f(tp.dev, 2) + '): ' + (tp.mean_signed < 0 ? 'too narrow.' : 'too broad.')) }
    : { ok: null, text: 'To compute it here: check TARP in Checks and press Compute.' };
  var rc = cs.rec, ins = rc.inside[k], bi = rc.bias[k], okR = Math.abs(ins - 0.8) <= 0.06 && Math.abs(bi) < 0.15;
  V.recovery = { ok: okR, text: th + ': the 80% intervals hold ' + this._pc(ins) + ' of the true values (80% expected); the medians are off by ' + (bi >= 0 ? '+' : '') + this._f(bi, 2) + ' prior sd on average' + (Math.abs(bi) >= 0.15 ? ' (biased ' + (bi > 0 ? 'upward' : 'downward') + ').' : '.') };
  var con = cs.con, inf = con.c.filter((c) => c >= con.thr).length, kmin = con.c.indexOf(Math.min.apply(null, con.c));
  V.contraction = { ok: null, text: inf + ' of ' + D.P + ' parameters informed (contraction at least ' + con.thr + '); the least, ' + this._th(kmin) + ' (' + this._f(con.c[kmin], 2) + '). Not a calibration check.' };
  var mm = cs.lp.mean_members, best = Math.max.apply(null, mm);
  V.logprob = { ok: cs.lp.mean_ens >= best, text: 'Ensemble ' + this._f(cs.lp.mean_ens, 1) + ' nats; networks ' + this._f(Math.min.apply(null, mm), 1) + ' to ' + this._f(best, 1) + (cs.lp.mean_ens >= best ? ': the ensemble scores above every network.' : ': the ensemble scores below its best network.') };
  var lin = cs.loc.obs.map((o) => o.rhat.every((r, i) => r >= cs.loc.lo[i] - 1e-12 && r <= cs.loc.hi[i] + 1e-12)), nin = lin.filter((x) => x).length;
  V.local = { ok: nin === lin.length, text: 'Experimental. At ' + nin + ' of ' + lin.length + ' observations the local coverage stays inside the band of ' + cs.loc.k + ' neighbours.' };
  var cm = cs.curves.members, rose = cm.filter((m) => m.val[m.val.length - 1] - m.val[m.best - 1] > 1.0).length, bests = cm.map((m) => m.best);
  var gap = cm.reduce((a, m) => a + (m.val[m.best - 1] - m.train[m.best - 1]), 0) / cm.length;
  V.curves = { ok: rose === 0, text: 'Validation loss lowest at epochs ' + Math.min.apply(null, bests) + ' to ' + Math.max.apply(null, bests) + '; gap to training there ' + this._f(gap, 1) + ' nats; it rose after its minimum in ' + rose + ' of ' + cm.length + ' networks' + (rose ? ' (overfitting).' : '.') };
  var T = D.trials;
  V.trials = { ok: null, text: T.obj.length + ' trials; the networks were refitted from trial ' + T.refit + ' (lowest held-out loss, ' + this._f(T.obj[T.refit - 1], 1) + ' nats).' };
  var en = cs.enc, col = en.reff < 1.5;
  V.spectrum = { ok: !col, text: 'Effective rank ' + this._f(en.reff, 1) + ' of ' + D.E + ': ' + (col ? 'the embedding has collapsed.' : 'not collapsed; 90% of the variance in ' + en.n90 + ' directions.') };
  var sep = en.sil > 0.25 ? 'well separated' : en.sil > 0.1 ? 'partly separated' : 'not separated';
  V.embedding = { ok: null, text: 'ARI ' + this._f(en.ari, 2) + ', silhouette ' + this._f(en.sil, 2) + ' (logged, never optimised): the classes are ' + sep + '; the plane holds ' + this._pc(en.plane_frac) + ' of the variance.' };
  V.info = { ok: null, text: cs.info.n + ' of ' + D.P + ' directions carry more than ' + this._pc(cs.info.thr) + ' of the prior variance (descriptive: its linear rank, not a test).' };
  var rr = Math.pow(10, cs.rep.log_ratio_median / Math.LN10), okP = Math.abs(cs.rep.log_ratio_median) <= 0.2;
  V.replicate = { ok: okP, text: 'Median T / p_eff = ' + this._f(Math.exp(cs.rep.log_ratio_median), 2) + ': ' + (okP ? 'replicates differ as much as their posteriors allow.' : cs.rep.log_ratio_median > 0 ? 'replicates differ more than their posteriors allow (too narrow).' : 'replicates differ less than their posteriors allow (too broad).') };
  // the groups' heads
  var nOut = out.length;
  V.npe = { ok: ok && fam === 0, text: (ok ? 'Calibrated on average' : cv.mean_signed < 0 ? 'Coverage below the diagonal: the credible regions miss the truth too often' : 'Coverage above the diagonal: the credible regions are too broad')
    + '; ' + nOut + ' of ' + D.P + ' marginals outside their band' + (nOut ? ' (' + shapeTxt + ')' : '') + '.' };
  V.enc = { ok: !col, text: (col ? 'Collapsed' : 'Not collapsed') + ' (effective rank ' + this._f(en.reff, 1) + ' of ' + D.E + '); the classes are ' + sep + ' (silhouette ' + this._f(en.sil, 2) + ').' };
  return V;
}
// ------------------------------------------------------------------ geometry: the groups and their panels in the centre
_vw() { return this._s().vw || (typeof innerWidth !== 'undefined' ? innerWidth : 1440); }
_vh() { return this._s().vh || (typeof innerHeight !== 'undefined' ? innerHeight : 900); }
_rmOpen() { var r = this._s().rm; return !this._page() && (!r || r.open !== false); }   // while a page of the rail is open, the right menu stands as its strip (the family's rule)
_rmW() { return this._rmOpen() ? (this._vw() >= 1380 ? 288 : 260) : 48; }
_sheetW() { return this._page() === 'model' ? 420 : 360; }
_geo() {
  var vw = this._vw(), vh = this._vh(), top = 44, bar = 30, rail = 46, sheet = this._page() ? this._sheetW() : 0;
  var cw = Math.max(300, vw - rail - sheet - this._rmW()), ch = Math.max(400, vh - top - bar);
  var gap = 8, pad = 8, inner = cw - 2 * pad - 14, cols = (inner - 2 * gap) / 3 >= 330 ? 3 : (inner - gap) / 2 >= 330 ? 2 : 1, unit = Math.max(300, Math.min(380, Math.round((ch - 70) / 2.0)));
  var colW = (cw - 2 * pad - 14 - (cols - 1) * gap) / cols;      // 14: room for the scroll bar
  var vis = this._visible(), z = this._s().zoom, out = { cw: cw, ch: ch, cols: cols, top: top, bar: bar, rail: rail, panels: [], groups: [] };
  if (z && vis.some((p) => p.id === z)) { out.panels.push({ id: z, l: 0, t: 0, w: cw, h: ch, zoom: true }); out.total = ch; return out; }
  var y = pad, self = this;
  [['npe', 'NPE'], ['enc', 'Encoder']].forEach(function (g) {
    var ps = vis.filter((p) => p.g === g[0]), headH = self._li() >= 0 ? 52 : 52;
    out.groups.push({ id: g[0], name: g[1], l: pad, t: y, w: cw - 2 * pad - 14, h: headH }); y += headH + 4;
    var grid = [];                                                  // dense packing, row by row
    var free = function (r, c, sp) { for (var i = 0; i < sp; i++) { if (c + i >= cols || (grid[r] && grid[r][c + i])) return false; } return true; };
    ps.forEach(function (p) { var sp = Math.min(cols, p.span), r = 0, c;
      for (;; r++) { for (c = 0; c + sp <= cols; c++) if (free(r, c, sp)) break; if (c + sp <= cols) break; }
      grid[r] = grid[r] || []; for (var i = 0; i < sp; i++) grid[r][c + i] = p.id;
      out.panels.push({ id: p.id, l: pad + c * (colW + gap), t: y + r * (unit + gap), w: sp * colW + (sp - 1) * gap, h: unit }); });
    grid.forEach(function (row) {                                   // a row left with empty cells at its end: its last panel takes them
      var last = -1; for (var c2 = 0; c2 < cols; c2++) if (row[c2]) last = c2; if (last < 0 || last === cols - 1) return;
      var id = row[last], pg = out.panels.filter((q) => q.id === id)[0]; for (var c3 = last + 1; c3 < cols; c3++) row[c3] = id; var c0 = Math.round((pg.l - pad) / (colW + gap)); pg.w = (cols - c0) * colW + (cols - c0 - 1) * gap; });
    var rows = grid.length; if (!rows) { out.groups[out.groups.length - 1].empty = true; y += 24; }
    y += rows * (unit + gap) + 10;
  });
  out.total = y; return out;
}
// the parts of a panel's height: head, canvas, legend, verdict (and, at the author layer, the code's key)
_HEAD() { return 34; }
_legendOf(p) {
  var C = this._C(), li = this._li(), M = this._MST(C), out = [];
  if (p.id === 'coverage' || p.id === 'tarp') { out.push({ kind: 'line', col: C.accent, dash: '', label: 'ensemble' }); if (p.id === 'coverage' && li >= 2 && this._opt('coverage', 'members', true)) M.forEach((m, j) => out.push({ kind: 'line', col: m.col, dash: m.dash.join(' '), label: 'network ' + (j + 1) }));
    out.push({ kind: 'band', col: C.muted, dash: '', label: (p.id === 'tarp' ? '95%' : '95%') + ' band' }); }
  if (p.id === 'curves') { M.forEach((m, j) => out.push({ kind: 'line', col: m.col, dash: m.dash.join(' '), label: String(j + 1) })); out.push({ kind: 'line', col: C.muted, dash: '3 3', label: 'training' }); out.push({ kind: 'diamond', col: C.ink, dash: '', label: 'lowest' }); }
  if (p.id === 'embedding') {
    if (this._opt('embedding', 'by', 'class') === 'class') { var k0 = this._data().k0; [[C.accent, 0, '< 1/3'], [C.accent2, 1, '1/3 to 2/3'], [C.accent3, 2, '> 2/3']].forEach((q, i) => out.push({ kind: ['dot', 'square', 'tri'][i], col: q[0], dash: '', label: 'class ' + (i + 1) + ': ' + this._th(k0) + ' ' + q[2] })); }
    else out.push({ kind: 'ramp', col: '', dash: '', label: this._th(this._param()) + ' from 0 to 1' });
  }
  if (p.id === 'sbc' || p.id === 'sbcgrid') out.push({ kind: 'band', col: C.muted, dash: '', label: '99% band' });
  var D = this._data(), nOf = { coverage: 'n = ' + D.N, tarp: 'n = ' + D.N, sbc: 'n = ' + D.N, sbcgrid: 'n = ' + D.N + ' per parameter', recovery: 'n = ' + D.N, contraction: 'n = ' + D.N + ' per parameter',
    logprob: 'n = ' + D.N + ' per row', local: 'n = ' + this._case().loc.k + ' per plot', spectrum: 'n = ' + D.N, embedding: 'n = ' + D.N, info: 'n = ' + D.N, replicate: 'n = ' + D.NT + ' pairs', curves: D.M + ' networks', trials: D.trials.obj.length + ' trials' }[p.id];
  if (nOf) out.push({ kind: 'n', col: '', dash: '', label: nOf });     // P4: n wherever a distribution or a summary is drawn
  if (p.id === 'local') out.push({ kind: 'band', col: C.muted, dash: '', label: 'band: 95% of a calibrated estimate from ' + this._case().loc.k + ' neighbours, all levels together' });
  return out;
}
_layoutPanel(g) {
  var p = this._PANELS().filter((q) => q.id === g.id)[0], leg = this._legendOf(p), w = g.w - 8;
  var lines = 1, x = 0, avail = Math.max(100, w - 20);
  leg.forEach((l) => { var iw = (l.kind === 'n' ? 0 : 23) + l.label.length * 6.4 + (l.kind === 'ramp' ? 74 : 0); if (x > 0 && x + iw > avail) { lines++; x = 0; } x += iw + 12; });
  var legH = leg.length ? lines * 18 + 4 : 0;
  var vt = this._V()[p.id].text, vh = Math.min(6, Math.ceil((vt.length * 6.6 + 24) / Math.max(120, w - 30))) * 15 + 8, keyH = this._li() === 3 ? 16 : 0;
  var cvH = Math.max(60, g.h - 8 - this._HEAD() - legH - vh - keyH);
  return { p: p, legH: legH, vH: vh, keyH: keyH, cvW: Math.max(60, Math.floor(w)), cvH: Math.floor(cvH) };
}
// ------------------------------------------------------------------ what each panel draws
_drawSpec(id, W, H) {
  var cs = this._case(), D = this._data(), C = this._C(), k = this._param(), M = this._MST(C), li = this._li(), self = this;
  // the ECDF of the rank fractions (r + 0.5) / (M + 1) minus the uniform, evaluated on a grid of 201 points
  var steps = function (ranks, Mtot) { var u = ranks.map((r) => (r + 0.5) / (Mtot + 1)).sort((a, b) => a - b), n = u.length, pts = [], j = 0;
    for (var g = 0; g <= 200; g++) { var x = g / 200; while (j < n && u[j] <= x) j++; pts.push([x, j / n - x]); } return pts; };
  var lim = function () { var e = cs.sbc.eps, m = Math.max.apply(null, cs.sbc.D); var l = Math.max(e * 1.5, m * 1.12); return l; };
  var tickOf = function (l) { var c = [0.02, 0.05, 0.1, 0.2, 0.25, 0.5]; for (var i = c.length - 1; i >= 0; i--) if (c[i] <= l * 0.85) return c[i]; return c[0]; };
  if (id === 'coverage') { var se = [];
    if (li >= 2 && this._opt('coverage', 'members', true)) cs.cov.members.forEach((y, j) => se.push({ name: 'network ' + (j + 1), y: y, col: M[j].col, dash: M[j].dash, lw: 1, alpha: 0.9 }));
    se.push({ name: 'ensemble', y: cs.cov.ens, col: C.accent, lw: 2.2 });
    return ['curve', { grid: D.grid, series: se, eps: cs.cov.eps, xlab: 'credibility level', ylab: 'empirical coverage' }, { band: this._opt('coverage', 'band', true) }]; }
  if (id === 'tarp') return ['curve', { grid: D.grid, series: [{ name: 'ensemble', y: cs.tarp.ecp, col: C.accent, lw: 2.2 }], eps: cs.tarp.eps, xlab: 'credibility level', ylab: 'expected coverage (TARP)' }, { band: this._opt('tarp', 'band', true) }];
  if (id === 'sbc') { var B = String(this._opt('sbc', 'bins', 10)), h = cs.sbc.hist[B], l = lim();
    return ['sbcPair', { hist: { counts: h.counts[k], lo: h.lo, hi: h.hi, mean: h.mean, M: cs.sbc.M, xlab: 'rank of the true value' },
      ecdf: { steps: steps(cs.sbc.ranks[k], cs.sbc.M), eps: cs.sbc.eps, lim: l, tick: tickOf(l), out: cs.sbc.D[k] > cs.sbc.eps, maxAbs: cs.sbc.D[k], xlab: 'rank / (draws + 1)', ylab: 'ECDF minus uniform' } }, { band: this._opt('sbc', 'band', true) }]; }
  if (id === 'sbcgrid') { var mode = this._opt('sbcgrid', 'mode', 'ecdf'), l2 = lim(), h10 = cs.sbc.hist['10'], ym = Math.max(h10.hi, Math.max.apply(null, h10.counts.map((c) => Math.max.apply(null, c)))) * 1.08;
    return ['multiples', { mode: mode, lim: l2, tick: tickOf(l2), eps: cs.sbc.eps, lo: h10.lo, hi: h10.hi, mean: h10.mean, ymax: ym, ymaxTick: Math.floor(ym / 10) * 10,
      ylab: mode === 'hist' ? 'count' : 'ECDF minus uniform', xlab: mode === 'hist' ? 'rank, from 0 to ' + cs.sbc.M : 'rank / (draws + 1), from 0 to 1',
      cells: cs.sbc.D.map((d, q) => ({ k: q, label: this._th(q), out: d > cs.sbc.eps, sel: q === k, steps: mode === 'hist' ? null : steps(cs.sbc.ranks[q], cs.sbc.M), counts: h10.counts[q] })) }, {}]; }
  if (id === 'recovery') return ['recovery', { t: this._tsOf(k), med: cs.rec.q50[k], lo: cs.rec.q10[k], hi: cs.rec.q90[k], xlab: 'true value of ' + this._th(k) + ' (0 to 1)', ylab: 'posterior median, 80% interval' }, { intervals: this._opt('recovery', 'intervals', true) }];
  if (id === 'contraction') { var ord = cs.con.c.map((c, q) => q); if (this._opt('contraction', 'order', 'value') === 'value') ord.sort((a, b) => cs.con.c[b] - cs.con.c[a]);
    return ['contraction', { order: ord, c: cs.con.c, p10: cs.con.p10, p90: cs.con.p90, thr: cs.con.thr, xlab: 'parameter (\u03b8 index)' + (this._opt('contraction', 'order', 'value') === 'value' ? ', by contraction' : '') }, {}]; }
  if (id === 'local') { var inside = cs.loc.obs.map((o) => o.rhat.every((r, i) => r >= cs.loc.lo[i] - 1e-12 && r <= cs.loc.hi[i] + 1e-12));
    return ['local', { grid: cs.loc.grid, lo: cs.loc.lo, hi: cs.loc.hi, xlab: 'level', ylab: 'local coverage, against the level',
      obs: cs.loc.obs.map((o, j) => ({ rhat: o.rhat, inside: inside[j], title: 'observation ' + (o.obs + 1) + ', class ' + (j + 1) })) }, { band: this._opt('local', 'band', true) }]; }
  if (id === 'logprob') { var all = cs.lp.ens.concat.apply(cs.lp.ens, cs.lp.members).slice().sort((a, b) => a - b), lo = all[Math.floor(all.length * 0.01)], hi = all[all.length - 1];
    var rows = [{ label: 'ensemble', v: cs.lp.ens, mean: cs.lp.mean_ens, ens: true }].concat(cs.lp.members.map((v, j) => ({ label: 'network ' + (j + 1), v: v, mean: cs.lp.mean_members[j] })));
    rows.forEach((r) => { r.meanLabel = this._f(r.mean, 1); });
    return ['strips', { rows: rows, lo: lo, hi: hi, xlab: 'log q(\u03b8* | x), nats', ylab: 'network' }, { dots: this._opt('logprob', 'dots', true) }]; }
  if (id === 'curves') { var lo2 = Infinity, hi2 = -Infinity, showT = this._opt('curves', 'train', true);
    cs.curves.members.forEach((m) => { m.val.slice(7).concat(showT ? m.train.slice(7) : []).forEach((v) => { lo2 = Math.min(lo2, v); hi2 = Math.max(hi2, v); }); });
    return ['curves', { epochs: cs.curves.epochs, lo: lo2, hi: hi2, xlab: 'epoch', ylab: 'loss, nats per observation', members: cs.curves.members.map((m, j) => ({ train: m.train, val: m.val, best: m.best, col: M[j].col, dash: M[j].dash })) }, { train: showT }]; }
  if (id === 'trials') { var T = D.trials; return ['trials', { obj: T.obj, refit: T.refit, lo: Math.min.apply(null, T.obj), hi: Math.max.apply(null, T.obj), xlab: 'trial', ylab: 'held-out loss, nats per observation' }, {}]; }
  if (id === 'spectrum') return ['spectrum', { ev: cs.enc.ev, reff: cs.enc.reff, reffLabel: 'effective rank ' + this._f(cs.enc.reff, 1), xlab: 'principal direction', ylab: 'share of the variance' }, { cumulative: this._opt('spectrum', 'cumulative', true) }];
  if (id === 'embedding') { var by = this._opt('embedding', 'by', 'class'), ts = this._tsOf(k), pl = cs.enc.plane, xs = pl.map((q) => q[0]), ys = pl.map((q) => q[1]);
    var pad = function (a, b) { var m = (b - a) * 0.06; return [a - m, b + m]; }, X = pad(Math.min.apply(null, xs), Math.max.apply(null, xs)), Y = pad(Math.min.apply(null, ys), Math.max.apply(null, ys));
    var cols3 = [C.accent, C.accent2, C.accent3];
    return ['embedding', { pts: pl.map((q, i) => by === 'class' ? [q[0], q[1], cols3[cs.enc.cls[i]], cs.enc.cls[i]] : [q[0], q[1], C.seq[Math.min(6, Math.floor(ts[i] * 7))], 0]),
      xlo: X[0], xhi: X[1], ylo: Y[0], yhi: Y[1], xlab: 'first principal direction', ylab: 'second principal direction' }, {}]; }
  if (id === 'info') return ['eigen', { eig: cs.info.eig, thr: cs.info.thr, xlab: 'direction, sorted', ylab: 'share of the prior variance explained' }, { threshold: this._opt('info', 'threshold', true) }];
  if (id === 'replicate') { var lr = cs.rep.T.map((t, i) => Math.log(Math.max(t, 1e-12) / cs.rep.peff[i]) / Math.LN10), lo3 = -1.5, hi3 = 1.5, nb = 24, cnt = [];
    for (var i = 0; i < nb; i++) cnt.push(0); lr.forEach((v) => { var b = Math.floor((Math.max(lo3, Math.min(hi3 - 1e-9, v)) - lo3) / (hi3 - lo3) * nb); cnt[b]++; });
    var med = cs.rep.log_ratio_median / Math.LN10;
    return ['ratioHist', { counts: cnt, lo: lo3, hi: hi3, median: med, ok: Math.abs(cs.rep.log_ratio_median) <= 0.2, medianLabel: 'median ' + this._f(Math.exp(cs.rep.log_ratio_median), 2), xlab: 'log10(T / p_eff), one per pair of replicates' }, { median: this._opt('replicate', 'median', true) }]; }
  return null;
}
// the true values of parameter k over the held-out observations (stored with the recovery's numbers)
_tsOf(k) { var D = this._data(); return D.truth[this._split()][k]; }
_drawPanel(id, el, W, H) {
  var spec = this._drawSpec(id, W, H); if (!spec || !el) return null;
  var dpr = (typeof devicePixelRatio !== 'undefined' && devicePixelRatio) || 1, C = this._C(), DR = this._draw().d;
  el.width = Math.round(W * dpr); el.height = Math.round(H * dpr);
  var ctx = el.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
  var rec;
  if (spec[0] === 'sbcPair') {            // the rank histogram and the ECDF difference, side by side (stacked when narrow)
    var side = W >= 520, m = DR.MARGIN, b1, b2;
    if (side) { var hw = (W - 20) / 2; b1 = { x: m.l, y: m.t, w: hw - m.l - m.r, h: H - m.t - m.b }; b2 = { x: hw + 20 + m.l + 4, y: m.t, w: hw - m.l - m.r - 4, h: H - m.t - m.b }; }
    else { var hh = (H - 10) / 2; b1 = { x: m.l, y: m.t, w: W - m.l - m.r, h: hh - m.t - m.b }; b2 = { x: m.l, y: hh + 10 + m.t, w: W - m.l - m.r, h: hh - m.t - m.b }; }
    var r1 = DR.rankHist(ctx, W, H, spec[1].hist, C, spec[2], b1), r2 = DR.ecdfDiff(ctx, W, H, spec[1].ecdf, C, spec[2], b2);
    rec = { kind: 'sbcPair', axes: r1.axes.concat(r2.axes), bars: r1.bars, band: r1.band, ecdfBand: r2.band, max: r2.max };
  } else rec = DR[spec[0]](ctx, W, H, spec[1], C, spec[2]);
  this._recs = this._recs || {}; this._recs[id] = rec; return rec;
}
_onScroll(e) { this._scrollTop = e.currentTarget.scrollTop; var self = this; if (this._scrollRaf) return;
  var f = function () { self._scrollRaf = null; self._drawAll(); }; this._scrollRaf = typeof requestAnimationFrame !== 'undefined' ? requestAnimationFrame(f) : (f(), null); }
_cvRef(id) { this._cvF = this._cvF || {}; if (!this._cvF[id]) { var self = this; this._cvF[id] = function (el) { self._cv = self._cv || {}; if (el) self._cv[id] = el; else delete self._cv[id]; self._dirty = true; }; } return this._cvF[id]; }
_drawAll() {
  var G = this._geo(), self = this, keyAll = JSON.stringify([this._ex(), this._split(), this._param(), this._pal(), this._s().opts || {}, this._li(), this._s().computed || {}, this._s().font || '']);
  G.panels.forEach(function (g) { var L = self._layoutPanel(g), el = (self._cv || {})[g.id]; if (!el) return;
    var top = g.t + 4 + self._HEAD() + 1, st = self._scrollTop || 0, all = g.zoom || self._noCull, v0 = all ? 0 : Math.round(st - top), v1 = all ? L.cvH : Math.round(st + G.ch - top);   // _noCull: the node check draws every panel
    var key = keyAll + '|' + L.cvW + 'x' + L.cvH + '|' + Math.max(-1, v0) + ':' + Math.min(L.cvH + 1, v1); if (el._dgKey === key && !self._dirty) return; el._dgKey = key;
    if (v1 <= 0 || v0 >= L.cvH) { el.style && (el.style.visibility = 'hidden'); return; }
    if (el.style) el.style.visibility = 'visible';
    if (v0 <= 0 && v1 >= L.cvH) self._draw().d.setVisible(null); else self._draw().d.setVisible(v0 > 0 ? v0 : -1e6, v1 < L.cvH ? v1 : 1e6);
    self._drawPanel(g.id, el, L.cvW, L.cvH); self._draw().d.setVisible(null); });
  this._dirty = false; this._spin();
}
// ------------------------------------------------------------------ the waiting mark
_spinRef(el) { this._spinEl = el; }
_spin() {
  var el = this._spinEl, busy = this._busy(); if (!el || !el.getContext) return;
  var dpr = (typeof devicePixelRatio !== 'undefined' && devicePixelRatio) || 1; el.width = 18 * dpr; el.height = 18 * dpr;
  var ctx = el.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, 18, 18);
  if (!busy) { this._loopOff(); return; }
  var t = this._t0 ? (Date.now() - this._t0) / 1000 : 0, calm = this._paused() || this._reduced();
  this._draw().spin(ctx, 9, 9, 8, t, this._C().accent, calm);
  if (!calm && !this._raf && typeof requestAnimationFrame !== 'undefined' && !(typeof document !== 'undefined' && document.hidden)) { var self = this; this._raf = requestAnimationFrame(function () { self._raf = null; self._spin(); }); }
}
_loopOff() { if (this._raf && typeof cancelAnimationFrame !== 'undefined') cancelAnimationFrame(this._raf); this._raf = null; }
_reduced() { return typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches; }
_busy() { var w = this._s().computing; return !!(w && Object.keys(w).length) || this._s().cardCheck === 'checking'; }
_timer() { return (this._hostExtra && this._hostExtra.timer) || { set: function (f, ms) { return setTimeout(f, ms); }, clear: function (i) { clearTimeout(i); } }; }
// ------------------------------------------------------------------ actions
_compute() {
  var sel = this._checksSel(), w = {}; Object.keys(sel).forEach((k) => { if (sel[k]) w[k] = true; });
  if (!Object.keys(w).length || this._busy()) return;
  this._t0 = Date.now(); var self = this;
  this.setState({ computing: w, pop: null });
  this._timer().set(function () { self.setState({ computed: Object.assign({}, self._s().computed || {}, w), computing: null }); }, 1100);
}
_checksSel() { var s = this._s().checks; if (s) return s; var o = {}; this._CHECKS().forEach((c) => { o[c[0]] = true; }); return o; }
_cardCheckAgain() { if (this._busy()) return; var self = this; this._t0 = Date.now(); this.setState({ cardCheck: 'checking' }); this._timer().set(function () { self.setState({ cardCheck: 'done' }); }, 900); }
_closeAll(focusGear) { var ch = {}; if (this._s().setOn) ch.setOn = false; if (this._s().pop) ch.pop = null; if (Object.keys(ch).length) this.setState(ch); if (focusGear && this._gear && this._gear.focus) this._gear.focus(); }
// ------------------------------------------------------------------ lifecycle
componentDidMount() {
  var self = this;
  this._onResize = function () { self.setState({ vw: innerWidth, vh: innerHeight }); };
  if (typeof addEventListener !== 'undefined') addEventListener('resize', this._onResize);
  if (!this.state) this.setState({ vw: this._vw(), vh: this._vh() }); else this._drawAll();
}
componentWillUnmount() { if (typeof removeEventListener !== 'undefined' && this._onResize) removeEventListener('resize', this._onResize); this._loopOff(); }
componentDidUpdate() { this._drawAll(); this._ringSync(); this._popSync(); }
_popSync() {                // an opened popover is brought into view with its panel
  var pop = this._s().pop, key = pop ? pop.id + pop.kind : ''; if (key === this._popKey) return; this._popKey = key;
  if (!pop || !this._root || !this._root.querySelector) return; var el = this._root.querySelector('[data-tour="panel-' + pop.id + '"]');
  if (el && el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) { /* older browsers */ } } }
_ringSync() {
  var tv = this._tourView(); if (!tv.on || !this._root || !this._root.querySelector) return;
  var el = this._root.querySelector('[data-tour="' + tv.target + '"]'), r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : null;
  var ring = r && r.width ? { x: Math.round(r.left - 4), y: Math.round(r.top - 4), w: Math.round(r.width + 8), h: Math.round(r.height + 8) } : null;
  if (el && el.scrollIntoView && JSON.stringify(ring) !== this._ringKey) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) { /* older browsers */ } r = el.getBoundingClientRect(); ring = { x: Math.round(r.left - 4), y: Math.round(r.top - 4), w: Math.round(r.width + 8), h: Math.round(r.height + 8) }; }
  var key = JSON.stringify(ring); if (key !== this._ringKey) { this._ringKey = key; this.setState({ ring: ring }); }
}
// ------------------------------------------------------------------ tours
_tourView() { var T = this._tours(), st = this._s().tour, R = this._tr(), s = st && R.tourFind(T, st.id) ? R.tourFind(T, st.id).steps[st.i] : null;
  var ok = s && s.expect ? !!(this._tourOk()[s.expect] || function () { return false; })(this._s()) : true; return R.tourView(T, st, this._layer(), ok); }
_tourDo() { var self = this; return {
  layerStandard: () => self.setState({ layer: 'standard', preset: null }), layerExpert: () => self.setState({ layer: 'expert', preset: null }), layerAuthor: () => self.setState({ layer: 'author', preset: null }),
  exOver: () => self.setState({ ex: 'overconfident' }), exBiased: () => self.setState({ ex: 'biased' }), exCal: () => self.setState({ ex: 'calibrated' }),
  pickBiased: () => self.setState({ param: 2 }), openInfo: () => self.setState({ pop: { id: 'coverage', kind: 'info' } }), closePop: () => self.setState({ pop: null }),
  compute: () => self._compute(), openModel: () => self.setState({ page: 'model' }), openArrange: () => self.setState({ page: 'arrange' }), closePage: () => self.setState({ page: null }),
  presetEncoder: () => self.setState({ preset: 'Encoder' }), presetAll: () => self.setState({ preset: 'All' }), openSettings: () => self.setState({ setOn: true }), closeSettings: () => self.setState({ setOn: false }),
  expandCoverage: () => self.setState({ zoom: 'coverage', pop: null }), back: () => self.setState({ zoom: null }), splitCal: () => self.setState({ split: 'calibration' }), byParam: () => self._setOpt('embedding', 'by', 'param'),
  optsSbc: () => self.setState({ pop: { id: 'sbcgrid', kind: 'more' } }) }; }
_tourOk() { return {
  standard: (s) => s.layer === 'standard' || s.layer === 'expert' || s.layer === 'author', expert: (s) => s.layer === 'expert' || s.layer === 'author', author: (s) => s.layer === 'author',
  over: (s) => s.ex === 'overconfident', biased: (s) => s.ex === 'biased', cal: (s) => (s.ex || 'calibrated') === 'calibrated', param2: (s) => s.param === 2,
  infoOpen: (s) => !!(s.pop && s.pop.kind === 'info'), popClosed: (s) => !s.pop, computed: (s) => !!(s.computed && s.computed.tarp), model: (s) => s.page === 'model', arrange: (s) => s.page === 'arrange',
  pageClosed: (s) => !s.page, encoder: (s) => s.preset === 'Encoder', all: (s) => s.preset === 'All', setOn: (s) => !!s.setOn, setOff: (s) => !s.setOn, zoomed: (s) => s.zoom === 'coverage', unzoomed: (s) => !s.zoom,
  cal2: (s) => s.split === 'calibration', byParam: (s) => !!(s.opts && s.opts.embedding && s.opts.embedding.by === 'param'), sbcPop: (s) => !!(s.pop && s.pop.id === 'sbcgrid' && s.pop.kind === 'more') }; }
_tourStart(id) { this.setState({ tour: { id: id, i: 0 }, page: null, setOn: false, pop: null, zoom: null }); }
// ------------------------------------------------------------------ text with _{sub} and ^{sup} marks (the builder's pattern)
_segs(t) { var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m; t = String(t == null ? '' : t);
  while ((m = re.exec(t))) { if (m.index > last) out.push({ t: t.slice(last, m.index), pl: true, sub: false, sup: false }); out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < t.length) out.push({ t: t.slice(last), pl: true, sub: false, sup: false }); return out; }
// an explanation "i" of a setting (only with Explanations on: the family's rule); its text shows in the sheet's foot
_info(id) { var self = this, on = this._s().exId === id; return { id: id, found: this._explain(id, this._layer()).found, show: this._explainOn(), on: on, aria: 'Explain: ' + this._explain(id, this._layer()).name,
  go: function () { self.setState({ exId: on ? null : id }); } }; }
// ------------------------------------------------------------------ render
renderVals() {
  var s = this._s(), self = this, li = this._li(), L = this._L(), D = this._data(), V = this._V(), G = this._geo(), C = this._C(), cs = this._case(), k = this._param();
  var pop = s.pop || null, page = this._page(), pals = this._palsJ();
  var chip = function (label, on, pick, dis) { return { label: label, on: !!on, pick: pick, dis: !!dis, bg: on ? 'var(--sel)' : 'transparent', fg: 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--line)' }; };
  var mark = function (ok) { return ok === true ? '\u2713' : ok === false ? '!' : '\u00b7'; };
  var markCol = function (ok) { return ok === true ? 'var(--ok)' : ok === false ? 'var(--flag)' : 'var(--muted)'; };
  var AV = { loaded: ['loaded from the cluster\'s results', 'M8 2v8M4.5 7L8 10.5 11.5 7M3 13.5h10'], here: ['computed here', 'M8 2.5a5.5 5.5 0 1 0 .01 0z M5.5 8l2 2 3.5-4'], na: ['not available yet', 'M8 2.5a5.5 5.5 0 1 0 .01 0z M4.5 11.5l7-7'] };
  // ---- the panels
  var paramList = []; for (var q = 0; q < D.P; q++) paramList.push({ v: String(q), label: this._th(q), on: q === k });
  var panels = G.panels.map(function (g) {
    var Lp = self._layoutPanel(g), p = Lp.p, v = V[p.id], av = self._availOf(p), wait = self._waiting(p), na = av === 'na' && !wait;
    var isPop = pop && pop.id === p.id, avTxt = AV[av][0] + (p.id === 'tarp' && av === 'here' ? ' on illustrative data' : '');
    var opts = self._optsOf(p.id).map(function (o) { return { label: o.label, tour: 'opt-' + p.id + '-' + o.key, chips: o.chips.map((c) => chip(c[0], self._opt(p.id, o.key, o.def) === c[1], function () { self._setOpt(p.id, o.key, c[1]); })) }; });
    return { id: p.id, tour: 'panel-' + p.id, title: p.title, l: g.l, t: g.t, w: g.w, h: g.h, hasTag: !!p.exp, tag: 'experimental',
      hasParam: !!p.param && !(p.id === 'embedding' && self._opt('embedding', 'by', 'class') === 'class'), paramTour: 'param-' + p.id, pickParam: function (e) { self.setState({ param: +e.target.value }); },
      avail: avTxt, availFull: avTxt, availIcon: AV[av][1], availTour: 'avail-' + p.id, availCol: av === 'na' ? 'var(--flag)' : 'var(--muted)',
      infoOn: !!(isPop && pop.kind === 'info'), moreOn: !!(isPop && pop.kind === 'more'), infoTour: 'info-' + p.id, moreTour: 'more-' + p.id, expTour: 'expand-' + p.id,
      infoAria: 'About: ' + p.title, moreAria: 'Options: ' + p.title, expandAria: g.zoom ? 'Back to the panels' : 'Expand: ' + p.title, expLabel: g.zoom ? 'Back' : g.w < 420 ? '\u2922' : 'Expand',
      info: function () { self.setState({ pop: isPop && pop.kind === 'info' ? null : { id: p.id, kind: 'info' } }); },
      more: function () { self.setState({ pop: isPop && pop.kind === 'more' ? null : { id: p.id, kind: 'more' } }); },
      expand: function () { self.setState({ zoom: g.zoom ? null : p.id, pop: null }); },
      setCanvas: self._cvRef(p.id), cvW: Lp.cvW, cvH: Lp.cvH, aria: p.title + '. ' + v.text, showCv: !na, canClick: p.id === 'sbcgrid' ? 'pointer' : 'default',
      click: function (e) { if (p.id !== 'sbcgrid') return; var r = (self._recs || {}).sbcgrid, bb = e.currentTarget.getBoundingClientRect(), x = e.clientX - bb.left, y = e.clientY - bb.top;
        ((r && r.hits) || []).forEach(function (h) { if (x >= h.x && x <= h.x + h.w && y >= h.y && y <= h.y + h.h) self.setState({ param: h.k }); }); },
      hasEmpty: na, emptyTitle: 'Not available yet', emptyText: 'TARP is not among the cluster\'s results loaded here (the pipeline has the function, npe_diagnostics.tarp; whether its runs record the curve is not verified). It needs only the model and the held-out simulations.',
      waiting: wait, waitLabel: 'Computing',
      hasLegend: Lp.legH > 0 && !na, legH: Lp.legH, legend: self._legendOf(p).map(function (l) { return { label: l.label, hasSvg: l.kind !== 'n' && l.kind !== 'ramp', isN: l.kind === 'n', notN: l.kind !== 'n', isLine: l.kind === 'line', isBand: l.kind === 'band', isDot: l.kind === 'dot', isSquare: l.kind === 'square', isTri: l.kind === 'tri', isDiamond: l.kind === 'diamond', isRamp: l.kind === 'ramp', col: l.col, dash: l.dash }; }),
      ramp: C.seq.map((c) => ({ c: c })),
      vH: Lp.vH, verdict: v.text, vMark: na ? '\u00b7' : mark(v.ok), vCol: na ? 'var(--muted)' : markCol(v.ok), vTour: 'verdict-' + p.id,
      hasKey: li === 3, key: 'In the code: ' + p.key,
      popTop: (self._HEAD() + 2) + 'px', popMax: Math.max(120, g.h - self._HEAD() - 12),
      why: p.t.why, src: p.t.src, code: p.t.code, stateLine: 'State: ' + avTxt + (p.exp ? '; experimental.' : '.'),
      hasDetail: li >= 2, detail: self._detailOf(p.id), opts: opts, hasOpts: opts.length > 0, noOpts: opts.length === 0 };
  });
  var groups = G.groups.map(function (g) { var v = V[g.id]; return { tour: 'group-' + g.id, name: g.name, l: g.l, t: g.t, w: g.w, h: g.h, verdict: v.text, vMark: mark(v.ok), vCol: markCol(v.ok),
    caution: g.id === 'npe' ? 'Every global check is a necessary condition only: passing all of them does not prove the posterior right.' : 'Conditional on the encoder of this model file; computed on the held-out simulations.',
    isEmpty: !!g.empty, emptyText: 'No panel of this group in the preset ' + self._preset() + '.', emptyT: g.t + g.h + 4 }; });
  // ---- the settings menu (V1)
  var setLayers = L.map((l) => ({ id: 'settings-layer-' + l, label: this._LN()[l], on: l === this._layer(), mark: l === this._layer() ? '\u25cf' : '', pick: function () { self.setState({ layer: l, preset: null, pop: null }); } }));
  var setPals = pals.order.map((n) => { var P = pals.palettes[n]; return { id: 'settings-palette-' + n, label: n.charAt(0).toUpperCase() + n.slice(1), on: n === this._pal(), mark: n === this._pal() ? '\u25cf' : '', ground: P.ground, line: P.line, accent: P.accent, pick: function () { self.setState({ pal: n }); } }; });
  // ---- the rail and its pages
  var RAIL = [['model', 'Model', 'M4 3.5h12v13H4z M7 7h6 M7 10h6 M7 13h3'], ['arrange', 'Arrangement', 'M3 4h6v5H3z M11 4h6v12h-6z M3 11h6v5H3z'], ['settings', 'Settings', 'M4 6h12 M4 10h12 M4 14h12 M7 4.5v3 M13 8.5v3 M9 12.5v3']];
  var railItems = RAIL.map((r) => ({ tour: 'rail-' + r[0], label: r[1], icon: r[2], on: page === r[0], col: page === r[0] ? 'var(--accent)' : 'var(--muted)', bar: page === r[0] ? 'var(--accent)' : 'transparent',
    pick: function () { self.setState({ page: page === r[0] ? null : r[0], exId: null }); } }));
  var titles = { model: 'Model', arrange: 'Arrangement', settings: 'Settings', tours: 'Tutorials' };
  // the model's card (D-239)
  var CD = this._CARD(), filled = CD.fields - CD.todo.length, check = s.cardCheck;
  var cardRows = [['Title', CD.title], ['Scientific question', CD.question], ['Infers', D.P + ' parameters, ' + this._th(0) + ' to ' + this._th(D.P - 1) + ', each from 0 to 1 across its range'], ['Trained on', CD.trained], ['Reads', CD.reads], ['Authors, licence', CD.authors]]
    .concat(CD.todo.map((t) => [t, 'TODO'])).map((r) => ({ name: r[0], value: r[1], todo: r[1] === 'TODO', notTodo: r[1] !== 'TODO' }));
  var fileRows = [['Name', CD.file], ['sha256', CD.sha], ['Check', CD.check], ['Software', CD.software]].map((r) => ({ name: r[0], value: r[1] }));
  var netRows = cs.lp.mean_members.map((m, j) => ({ net: String(j + 1), gate: CD.gate[j].toFixed(2), lq: this._f(m, 2) }));
  var authRows = [['Project configuration', CD.cfg], ['Ensemble', (this._names().arms.A2 || 'A2') + ' \u00b7 ' + D.M + ' networks']].map((r) => ({ name: r[0], value: r[1] }));
  var checks = ['Every digest holds; the manifest agrees with its contents.', 'Bin width and electrodes per region match the training data.', 'Verified against the evaluation: 512 windows, identical.'];
  // the settings page: what the checks are computed on, read only
  var setRows = [['Model file', CD.file, 'model_file'], ['Networks', String(D.M), 'members'], ['Embedding size E', String(D.E), 'embedding_size'], ['Coordinates of the parameters', '0 to 1 across each range', 'display_coordinates']]
    .map((r) => ({ name: r[0], value: r[1], info: this._info(r[2]) }));
  var spl = this._split(), facts = [['Held-out set', this._SPL().filter((x) => x[0] === spl)[0][1]], ['Observations', String(D.N) + ' (' + D.NT + ' true parameter vectors, two replicates each)'],
    ['Draws per observation', String(D.M * D.L) + ' (' + D.L + ' per network)'], ['Bands', 'rank histograms 99% (binomial); curves 95% (simultaneous, DKW); the family corrected for ' + D.P + ' tests']].map((r) => ({ name: r[0], value: r[1] }));
  // the arrangement page
  var presetChips = this._PRESETS().map((p) => chip(p[0], p[0] === this._preset(), function () { self.setState({ preset: p[0], zoom: null }); }));
  var hid = s.hidden || {}, prs = this._PRESETS().filter((x) => x[0] === this._preset())[0];
  var panelList = this._PANELS().filter((p) => p.layer <= li).map((p) => { var inPreset = !prs[1] || prs[1].indexOf(p.id) >= 0, on = inPreset && !hid[p.id];
    return { tour: 'arr-' + p.id, title: p.title, group: p.g === 'npe' ? 'NPE' : 'Encoder', on: on, tick: on ? '\u2713' : '', cls: on ? 'on' : '', dis: !inPreset, tip: inPreset ? '' : 'not in the preset ' + this._preset(),
      pick: function () { var h = Object.assign({}, self._s().hidden || {}); h[p.id] = !h[p.id]; self.setState({ hidden: h }); } }; });
  var arrJson = JSON.stringify({ layout: 'diagnostics', preset: this._preset(), panels: this._visible().map((p) => p.id), columns: G.cols });
  // ---- the right menu
  var rm = s.rm || {}, rmOpen = this._rmOpen(), chOn = rm.checks !== false, viewOn = rm.view !== false;
  var exChips = this._EX().map((e) => Object.assign(chip(e[1], e[0] === this._ex(), function () { self.setState({ ex: e[0] }); }), { tour: 'ex-' + e[0] }));
  var splitChips = this._SPL().map((e) => Object.assign(chip(e[1], e[0] === spl, function () { self.setState({ split: e[0] }); }), { tour: 'split-' + e[0] }));
  var sel = this._checksSel(), comp = s.computed || {}, cmp = s.computing || {}, visIds = this._visible().map((p) => p.check);
  var checkList = this._CHECKS().filter((c) => this._PANELS().some((p) => p.check === c[0] && p.layer <= li)).map((c) => {
    var st = cmp[c[0]] ? 'Computing' : comp[c[0]] ? 'computed here' : c[0] === 'tarp' ? 'not available yet' : 'loaded';
    return { tour: 'check-' + c[0], label: c[1], state: st, on: !!sel[c[0]], tick: sel[c[0]] ? '\u2713' : '', cls: sel[c[0]] ? 'on' : '', dis: this._busy(),
      go: function () { var o = Object.assign({}, self._checksSel()); o[c[0]] = !o[c[0]]; self.setState({ checks: o }); } }; });
  var nSel = checkList.filter((c) => c.on).length;
  var rmStrip = [['rmstrip-checks', 'Checks', 'M4 10l3 3 7-7'], ['rmstrip-view', 'View', 'M2.5 10s3-5 7.5-5 7.5 5 7.5 5-3 5-7.5 5-7.5-5-7.5-5z M10 8a2 2 0 1 0 .01 0z']]
    .map((r) => ({ id: r[0], label: r[1], icon: r[2], pick: function () { self.setState({ rm: Object.assign({}, self._s().rm || {}, { open: true }) }); } }));
  // ---- explanation card (the sheet's foot)
  var exId = s.exId, E = exId ? this._explain(exId, this._layer()) : null;
  // ---- tours
  var tv = this._tourView(), R = this._tr(), T = this._tours();
  var busy = this._busy();
  var vh = this._vh(), vw = this._vw();
  return {
    rootCls: 'wb dg pal-' + this._pal() + (s.font === 'Lora' ? ' font-lora' : '') + (this._paused() ? ' wb-still' : ''),
    setRoot: this._rootF || (this._rootF = function (el) { self._root = el; }), onKey: this._keyF || (this._keyF = function (e) { if (e.key === 'Escape') { if (self._s().setOn) self._closeAll(true); else if (self._s().pop) self.setState({ pop: null }); else if (self._s().zoom) self.setState({ zoom: null }); else if (self._page()) self.setState({ page: null }); } }),
    geo: { topH: G.top, barH: G.bar, railW: G.rail }, modelName: CD.file, layerName: this._LN()[this._layer()],
    // the settings menu
    setOn: !!s.setOn, toggleSet: function () { if (self._s().setOn) self._closeAll(true); else self.setState({ setOn: true }); }, closeSet: function () { self._closeAll(true); },
    setGear: this._gearF || (this._gearF = function (el) { self._gear = el; }), setLayers: setLayers, setPals: setPals,
    setExplainOn: this._explainOn(), setExplainLabel: this._explainOn() ? 'on' : 'off', setExplain: function () { self.setState({ explain: !self._explainOn(), exId: null }); },
    setMotionOn: !this._paused(), setMotionLabel: this._paused() ? 'paused' : 'on', setMotion: function () { self.setState({ paused: !self._paused() }); },
    // the rail, the sheet
    railItems: railItems, toursOn: page === 'tours', toursBar: page === 'tours' ? 'var(--accent)' : 'transparent', toggleTours: function () { self.setState({ page: page === 'tours' ? null : 'tours' }); },
    sheetOn: !!page, sheetTitle: titles[page] || '', sheetW: this._sheetW(), closeSheet: function () { self.setState({ page: null, exId: null }); },
    pgModel: page === 'model', pgArrange: page === 'arrange', pgSettings: page === 'settings', pgTours: page === 'tours',
    cardRows: cardRows, cardCount: filled + ' of ' + CD.fields + ' fields', cardMissing: CD.todo.length + ' to fill: ' + CD.todo.join(', ') + '. Until then the model file is a draft.',
    fileRows: fileRows, showNets: li >= 2, netRows: netRows, netNote: 'Mean log q over the ' + D.N + ' held-out observations of the ' + this._SPL().filter((x) => x[0] === spl)[0][1].toLowerCase() + '; gate p as the model file records it.',
    showAuthor: li === 3, authRows: authRows, authStatus: 'The ensemble\'s evaluation is current.', checkLines: check === 'checking' ? [] : checks.map((c) => ({ t: c })), checkBusy: check === 'checking', checkWait: 'Computing',
    checkDone: check === 'done', checkDoneText: 'Checked again: every line holds.', checkAgain: function () { self._cardCheckAgain(); }, checkDis: busy,
    modelInfo: this._info('model_file'), membersInfo: this._info('members'),
    setRows: setRows, facts: facts,
    presetChips: presetChips, presetInfo: this._info('arrangement_preset'), panelList: panelList, showArrJson: li >= 2, arrJson: arrJson, arrNote: G.cols + (G.cols === 1 ? ' column' : ' columns') + ' at this width; the panels follow in their order.',
    resetArr: function () { self.setState({ preset: null, hidden: {}, zoom: null }); },
    tourItems: R.tourList(T).map((t) => Object.assign(t, { start: function () { self._tourStart(t.id); } })),
    showExSheet: !!E && !!page, exTitleS: E ? this._segs(E.name) : [], exHasUnit: !!(E && E.unit), exUnit: E ? E.unit : '',
    exSections: E ? E.sections.map((x) => ({ label: x.label, textS: this._segs(x.text) })) : [], exClose: function () { self.setState({ exId: null }); },
    // the centre
    scrollH: G.total, onScroll: this._scrollF || (this._scrollF = function (e) { self._onScroll(e); }), groups: groups, panels: panels, params: paramList,
    // the right menu
    rmW: this._rmW(), rmOpen: rmOpen, rmClosed: !rmOpen, rmToggleAria: rmOpen ? 'Collapse the menu' : 'Expand the menu', rmToggle: function () { self.setState({ rm: Object.assign({}, rm, { open: !rmOpen }) }); },
    rmChecksOn: chOn, rmViewOn: viewOn, rmChecksChev: chOn ? '\u2212' : '+', rmViewChev: viewOn ? '\u2212' : '+',
    rmChecksT: function () { self.setState({ rm: Object.assign({}, rm, { checks: !chOn }) }); }, rmViewT: function () { self.setState({ rm: Object.assign({}, rm, { view: !viewOn }) }); },
    exChips: exChips, exLabel: 'Example', exTag: 'illustrative data', splitChips: splitChips, splitNote: D.N + ' simulations, ' + D.NT + ' pairs of replicates',
    showCheckList: li >= 1, checkList: checkList, computeLabel: busy ? 'Computing' : 'Compute' + (li >= 1 ? ' ' + nSel + ' checks' : ''), computeDis: busy || nSel === 0, compute: function () { self._compute(); },
    computeNote: 'The training curves and the search\'s trials come from the run records only.', showComputeNote: li >= 2,
    viewPresets: presetChips, openArrange: function () { self.setState({ page: 'arrange' }); }, rmStrip: rmStrip,
    // the status bar
    sbModel: CD.file, sbSet: this._SPL().filter((x) => x[0] === spl)[0][1].toLowerCase() + ' \u00b7 ' + D.N + ' simulations', sbEx: 'example: ' + this._EX().filter((e) => e[0] === this._ex())[0][1],
    sbTour: !!s.tour, sbTourText: 'tutorial', busy: busy, busyLabel: busy ? 'Computing' : '', spinRef: this._spinF || (this._spinF = function (el) { self._spinRef(el); }), spinVis: busy ? 'visible' : 'hidden',
    // tours
    tourOn: tv.on, tTitle: tv.title, tCount: tv.count, tStepTitle: tv.stepTitle, tTextS: this._segs(tv.text), tWaiting: tv.waiting, tHasAction: tv.hasAction, tCanBack: tv.on && !tv.isFirst,
    tCanNext: tv.canNext && !tv.isLast, tCanFinish: tv.canNext && tv.isLast,
    tDo: function () { var st = self._tourStepObj(); if (st && st.action) self._tourDo()[st.action](); },
    tNext: function () { var n = R.tourNext(T, self._s().tour); self.setState({ tour: n }); }, tBack: function () { self.setState({ tour: R.tourPrev(T, self._s().tour) }); }, tEnd: function () { self.setState({ tour: null, ring: null }); },
    ringOn: tv.on && !!s.ring, ringX: s.ring ? s.ring.x : 0, ringY: s.ring ? s.ring.y : 0, ringW: s.ring ? s.ring.w : 0, ringH: s.ring ? s.ring.h : 0,
    coachX: s.ring && s.ring.x < vw / 2 ? vw - 400 : 70, coachY: Math.max(56, vh - 300), coachW: 360, coachH: 260
  };
}
_tourStepObj() { var st = this._s().tour, t = st && this._tr().tourFind(this._tours(), st.id); return t ? t.steps[st.i] : null; }
// a panel's own options (its "more" popover): only what concerns that panel
_optsOf(id) {
  var li = this._li(), O = [];
  if (id === 'coverage') { if (li >= 2) O.push({ key: 'members', label: 'Networks', def: true, chips: [['shown', true], ['hidden', false]] }); O.push({ key: 'band', label: 'Band', def: true, chips: [['shown', true], ['hidden', false]] }); }
  if (id === 'tarp' || id === 'local') O.push({ key: 'band', label: 'Band', def: true, chips: [['shown', true], ['hidden', false]] });
  if (id === 'sbc') { O.push({ key: 'bins', label: 'Bins', def: 10, chips: [['10', 10], ['20', 20]] }); O.push({ key: 'band', label: 'Band', def: true, chips: [['shown', true], ['hidden', false]] }); }
  if (id === 'sbcgrid') O.push({ key: 'mode', label: 'Each parameter as', def: 'ecdf', chips: [['ECDF', 'ecdf'], ['histogram', 'hist']] });
  if (id === 'recovery') O.push({ key: 'intervals', label: '80% intervals', def: true, chips: [['shown', true], ['hidden', false]] });
  if (id === 'contraction') O.push({ key: 'order', label: 'Order', def: 'value', chips: [['by contraction', 'value'], ['by index', 'index']] });
  if (id === 'logprob') O.push({ key: 'dots', label: 'Observations', def: true, chips: [['shown', true], ['hidden', false]] });
  if (id === 'curves') O.push({ key: 'train', label: 'Training loss', def: true, chips: [['shown', true], ['hidden', false]] });
  if (id === 'spectrum') O.push({ key: 'cumulative', label: 'Cumulative share', def: true, chips: [['shown', true], ['hidden', false]] });
  if (id === 'embedding') O.push({ key: 'by', label: 'Colour by', def: 'class', chips: [['class', 'class'], ['a parameter', 'param']] });
  if (id === 'info') O.push({ key: 'threshold', label: 'Threshold line', def: true, chips: [['shown', true], ['hidden', false]] });
  if (id === 'replicate') O.push({ key: 'median', label: 'Median', def: true, chips: [['shown', true], ['hidden', false]] });
  return O;
}
// what each panel's numbers are, for the expert and author layers (the panel's "i")
_detailOf(id) {
  var D = this._data(), cs = this._case();
  return ({
    coverage: 'Each observation\'s HPD level is the share of its ' + (D.M * D.L) + ' draws with a higher density than the truth (1 - rank / draws); the curve is the share of observations whose level is at most the credibility level. Band: DKW, 95%, n = ' + D.N + '. Networks: each from its own ' + D.L + ' draws.',
    sbcgrid: 'Rank of the true value among ' + (D.M * D.L) + ' draws, per parameter; ECDF of (rank + 0.5) / (draws + 1) minus the uniform. Band: DKW, 99%. Family: Bonferroni over ' + D.P + ' parameters at 95%. Starred: outside the band.',
    sbc: 'Histogram: binomial 0.5% and 99.5% quantiles of a bin\'s count under uniform ranks (n = ' + D.N + '). ECDF: DKW band at 99%. The shape is named by the pipeline\'s rule (mean rank and spread of the rank fractions).',
    tarp: 'Random reference points, uniform on the unit box; f = share of draws closer to the reference than the truth; the curve is the ECDF of f. With these references TARP cannot see an estimator that ignores the data.',
    recovery: 'Median and 10th to 90th percentile of the ' + (D.M * D.L) + ' draws (linear quantiles), one dot per held-out observation.',
    contraction: '1 - mean posterior variance / variance of the true values, per parameter; the line spans the 10th to 90th percentile over the observations. A square: below ' + cs.con.thr + '.',
    logprob: 'log q(\u03b8* | x) of each observation under each network and under the ensemble mixture; the bar is the mean.',
    local: 'k-NN estimate (k = ' + cs.loc.k + ') of the share of neighbours whose HPD level is at most the level, at three observations chosen as the most central of each class in the embedding. The band holds 95% of a calibrated estimate at all eleven levels together (binomial, Bonferroni); the null test of the pipeline is not run here.',
    curves: 'Loss per epoch of each network; early stopping with patience ' + cs.curves.patience + ' of at most ' + cs.curves.epochs + ' epochs. The diamond: the lowest validation loss.',
    trials: 'Objective of each trial of the search (held-out loss); the diamond: the trial the networks were refitted from.',
    spectrum: 'Eigenvalues of the covariance of the ' + D.E + '-dimensional embedding, as shares; effective rank = (sum of eigenvalues)^2 / sum of squares.',
    embedding: 'The held-out embeddings projected on their two leading principal directions. Classes: thirds of ' + this._th(D.k0) + '\'s true value. ARI: k-means with 3 clusters against the classes; silhouette with the cosine distance.',
    info: 'Generalised eigenvalues of the covariance of the posterior means against the covariance of the true values.',
    replicate: 'T = \u0394\u1d40 (2 C\u0304)\u207b\u00b9 \u0394 for the two replicate observations of one truth, less d / draws; p_eff = d - tr(\u03a3\u2080\u207b\u00b9 C\u0304), \u03a3\u2080 the box prior\'s covariance.' })[id] || '';
}
}
