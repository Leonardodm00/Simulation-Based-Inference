_space() {
/*SPACE*/
if (!this._S) this._S = builderSpace();
return this._S;
}
_presets() {
  var ov = { depth_exponent: [3, 5], embedding_size: [16, 64], head_pool_ops: [0, 1] };
  var ovG = Object.assign({}, ov, { embedding_size: [16, 128] });   // giulia.json (D-332)
  var gp = { n_initial_points: 50, gp_rounds: 20, trials_per_round: 10 };
  // the configuration's own keys behind the training information (V7.3; D-237), as each project file sets them on
  // sci/pipeline: search.max_concurrent_trials, gp_seed, train_seed, gp_noise_sigma, max_total_walltime_h,
  // search.trial.epochs / passes, best_fit.member_seeds / epochs / patience_epochs / passes
  var train = function (wall, seeds) { return { max_concurrent_trials: 25, gp_seed: 1, train_seed: 0, gp_noise_sigma: null, max_total_walltime_h: wall,
    trial: { epochs: 20, passes: 6.0 }, best_fit: { member_seeds: seeds, epochs: 40, patience_epochs: 10, passes: 40.0 } }; };
  var ten = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
  // the two project files (hpc/pipeline/projects/*/*.json); display names from shared/names.json (D-203), never the file names
  var N = this._names(), L = function (c) { return N.campaigns[c].label; };
  return {
    giulia: { label: N.presets.giulia, shape: { p: 23, d_theta: 23, embedding_dim: 64 }, searches: ['S-A1'], ov: ovG, hl: 2, bins: 10, gp: gp, train: train(400, ten),
      note: 'One search, ' + L('S-A1') + '; depth 3–5 and embedding 16–128 instead of the code’s ranges; both poolings searched.' },
    linddup: { label: N.presets.linddup, shape: { p: 14, d_theta: 14, embedding_dim: 64 }, searches: ['S-A1', 'S-A2-only', 'S-A5-only'], ov: ov,
      cores: { 'S-A1': 440, 'S-A2-only': 148, 'S-A5-only': 148 }, train: train(null, ten),
      hl: 2, bins: 10, gp: gp, note: 'Three searches, ' + ['S-A1', 'S-A2-only', 'S-A5-only'].map(L).join(', ') + ', over one space; depth 3–5 and embedding 16–64, both poolings searched.' },
    // hpc/pipeline/projects/synth/synth.json, key "search" and "synthetic.searches" (config v11): the bench generator's ten
    // parameters (p = d_theta = 10), the same three overrides, the small budget 20 + 4 x 10; five searches: A1 once, scored
    // on R0, and the two term arms once per synthetic cohort, R0 (pi = 0) and R3 (pi = 0.3) (synthetic.real)
    synth: { label: N.presets.synth, shape: { p: 10, d_theta: 10, embedding_dim: 64 }, searches: ['S-A1', 'S-A2-only', 'S-A5-only'], ov: ov, hl: 2, bins: 10,
      gp: { n_initial_points: 20, gp_rounds: 4, trials_per_round: 10 }, train: train(400, [1, 2, 3, 4, 5]),
      synth: { real: [{ name: 'R0', pi: 0.0 }, { name: 'R3', pi: 0.3 }],
               runs: [{ name: 'S-A1', campaign: 'S-A1', real: 'R0' }, { name: 'S-A2-R0', campaign: 'S-A2-only', real: 'R0' },
                      { name: 'S-A5-R0', campaign: 'S-A5-only', real: 'R0' }, { name: 'S-A2-R3', campaign: 'S-A2-only', real: 'R3' },
                      { name: 'S-A5-R3', campaign: 'S-A5-only', real: 'R3' }] },
      note: 'The data the pipeline was tested on, made by the bench generator, so every window’s true parameters are known. Ten parameters (p = d_θ = 10), the E anchor 64; depth 3–5, embedding 16–64, both poolings; 20 + 4 × 10 = 60 trials per search. Five searches: ' +
            L('S-A1') + ' once, and ' + L('S-A2-only') + ' and ' + L('S-A5-only') + ' once per synthetic cohort, R0 (π = 0, no gap) and R3 (π = 0.3).' }
  };
}
_spFrom(name, keepShape) {
  var S = this._space(), P = this._presets()[name], shape = keepShape || P.shape, def = S.defaults(shape).ranges, ax = {};
  S.AXES.forEach(function (a) {
    if (a.kind === 'switch') return;
    if (a.key === 'head_pool_ops' && !(P.ov && P.ov[a.key])) { ax[a.key] = { mode: 'hold', value: 1, levels: def[a.key].slice() }; return; }
    var r = (P.ov && P.ov[a.key]) || def[a.key];
    if (a.kind === 'cat') ax[a.key] = r.length === 1 ? { mode: 'hold', value: r[0], levels: def[a.key].slice() }
                                                        : { mode: 'search', levels: r.slice(), value: a.key === 'head_pool_ops' ? 1 : r[0] };
    else ax[a.key] = r[0] === r[1] ? { mode: 'hold', value: r[0], lo: def[a.key][0], hi: def[a.key][1] }
                                   : { mode: 'search', lo: r[0], hi: r[1], value: r[0] };
  });
  var out = { preset: name, shape: Object.assign({}, shape), searches: P.searches.slice(), ax: ax, gp: Object.assign({}, P.gp),
           open: { encoder: true } };
  if (P.synth) out.synth = JSON.parse(JSON.stringify(P.synth));
  return out;
}
_synthRuns(searches, real) {
  // the synthetic searches after a change of the searched campaigns: the rule synth.json follows (synthetic.searches):
  // the NPE-only search once, on the first cohort (its best fit is scored on the others at the evaluation); a search
  // with a term once per cohort; names as synth.json's (the campaign without "-only", then the cohort), unique
  var names = {}, base = function (c) { return c.replace(/-only$/, ''); }, out = [];
  searches.forEach(function (c) { names[base(c)] = (names[base(c)] || 0) + 1; });
  real.forEach(function (r, k) { searches.forEach(function (c) {
    if (c === 'S-A1' && k > 0) return;
    var b = names[base(c)] > 1 ? c : base(c);
    out.push({ name: c === 'S-A1' ? b : b + '-' + r.name, campaign: c, real: r.name }); }); });
  return out;
}
_sp() { var s = this.state || {}; return s.sp || this._spStart(); }
_spStart() {                 // V7.1: the frame starts from the code's default ranges for the example's shape (the example project's
  // shape anchors, search and budget; its own overrides are not applied)
  if (!this._SP0) this._SP0 = this._toDefaults(this._spFrom('giulia'));
  return JSON.parse(JSON.stringify(this._SP0));
}
_collapseFrac(d0, d1, w0, w1, hp) {   // the share of the (depth, multiplier) grid whose signal is one step long before the last stage
  var nC = 0, nAll = 0;
  for (var d = d0; d <= d1; d++) for (var w = w0; w <= w1 + 1e-9; w += 0.05) {
    var A = this._arch(Object.assign({}, hp, { d: d, wm: Math.round(w * 100) / 100 })), k = A.stages.findIndex(function (s) { return s.Lout === 1; });
    nAll++; if (k >= 0 && k < A.stages.length - 1) nC++;
  }
  return nAll ? nC / nAll : 0;
}
_axDef(a, def) {             // an axis at the code's default: searched over default_joint_space's range, the pooling held at the campaigns' 1
  if (a.key === 'head_pool_ops') return { mode: 'hold', value: 1, levels: def.slice() };
  if (a.kind === 'cat') return { mode: 'search', levels: def.slice(), value: def[0] };
  return { mode: 'search', lo: def[0], hi: def[1], value: def[0] };
}
_toDefaults(sp) {            // V7.2: every range, held value and "search this" switch back to space.js defaults (the shape kept)
  var self = this, S = this._space(), def = S.defaults(sp.shape).ranges;
  S.AXES.forEach(function (a) { if (a.kind !== 'switch') sp.ax[a.key] = self._axDef(a, def[a.key]); });
  return sp;
}
_axDiffers(a, st, def) {     // whether a row differs from its default (the mark beside its name)
  var d = this._axDef(a, def); st = st || {};
  if (st.mode !== d.mode) return true;
  if (d.mode === 'hold') return st.value !== d.value;
  if (a.kind === 'cat') return JSON.stringify((st.levels || []).slice().sort()) !== JSON.stringify(d.levels.slice().sort());
  var close = function (x, y) { return Math.abs(x - y) <= 1e-9 * Math.max(1, Math.abs(y)); };
  return !(close(st.lo, d.lo) && close(st.hi, d.hi));
}
_setSp(sp, rebuildModel) {
  if (this._purpose() === 'loaded') return;   // a loaded model is inspected, never changed (D-205)
  this.setState({ sp: sp });
  var self = this;
  clearTimeout(this._spT);
  this._spT = setTimeout(function () { self._syncSpace(sp); }, 60);   // the range drawing follows a moving head
}
_syncSpace(sp) {
  if (!this._eng) return;
  var R = this._rangeEnds(sp);
  this._eng.setRangeBox({ lo: R.patchLo, hi: R.patchHi, loText: R.loText, hiText: R.hiText, loFlowText: R.loFlowText, hiFlowText: R.hiFlowText });
}
_rangeEnds(sp) {             // the two ends of the current ranges, drawn as the builder always drew the search's range (D-234:
  // the previous drawing): the encoders of the lowest and the highest depth and multiplier, as outlines, with these labels
  var D = this._spDerived(sp), b = D.box, n = this._n.bind(this), hp = this._hp();
  // the flow's ends (D-235): transforms and hidden features at the low and the high end of their ranges, as the side panel
  // shows them ("held" when not searched); the conditioners' hidden layers and the spline bins are values of the
  // configuration, not axes of the space: held by every search, the same at both ends
  var hold = function (k) { return (sp.ax[k] || {}).mode !== 'search' ? ' (held)' : ''; };
  var flowTxt = function (w, h, F) { return w + ' of the space · ' + h.K + ' transforms' + hold('num_transforms') + ', ' + h.hf + ' hidden features' + hold('hidden_features') +
    ', ' + (hp.hl > 0 ? hp.hl : 'sbi default') + ' hidden layers (held), ' + hp.bins + ' bins (held) · flow ' + n(F); };
  var patch = function (h) { return { d: h.d, wm: h.wm, K: h.K, hf: h.hf, hl: hp.hl, bins: hp.bins }; };
  return { lo: b.lo, hi: b.hi, patchLo: patch(b.lo), patchHi: patch(b.hi), loFlowText: flowTxt('smallest', b.lo, b.fLo), hiFlowText: flowTxt('largest', b.hi, b.fHi),
           fLo: b.fLo, fHi: b.fHi, loText: 'smallest of the space · depth ' + b.dLo + ', ×' + b.wmLo.toFixed(2) + ' · ' + n(b.pLo),
           hiText: 'largest of the space · depth ' + b.dHi + ', ×' + b.wmHi.toFixed(2) + ' · ' + n(b.pHi), tLo: b.tLo, tHi: b.tHi, pLo: b.pLo, pHi: b.pHi, D: D };
}
_round(a, v) {
  if (a.kind === 'int') return Math.round(v);
  if (a.logUI) return Number(Number(v).toPrecision(3));
  var st = a.ui[2], dec = Math.max(0, Math.ceil(-Math.log10(st) - 1e-9));
  return Number((Math.round(v / st) * st).toFixed(dec));
}
_dom(a) { return a.logUI ? [Math.pow(10, a.ui[0]), Math.pow(10, a.ui[1])] : [a.ui[0], a.ui[1]]; }   // the allowed interval
_fmtV(a, v) {
  if (typeof v === 'string') return v;
  if (a.kind === 'cat') { var l = (a.levels || []).filter(function (x) { return x[0] === v; })[0]; return l ? l[1] : String(v); }
  if (a.kind === 'int') return String(Math.round(v));
  if (a.logUI) return v < 1e-3 ? v.toExponential(0).replace('e-', 'e−') : String(Number(v.toPrecision(2)));
  return String(Number(v.toFixed(3)));
}
_fmtIn(a, v) {               // a value as it is typed in a number field: plain ASCII, enough digits to round-trip
  if (a.kind === 'int') return String(Math.round(v));
  if (a.logUI) return v < 1e-3 ? Number(v.toPrecision(3)).toExponential() : String(Number(v.toPrecision(3)));
  return String(Number(v.toFixed(3)));
}
_fmtR(a, r) {
  var self = this;
  if (a.kind === 'cat') return r.map(function (v) { return self._fmtV(a, v); }).join(' · ');
  return r[0] === r[1] ? this._fmtV(a, r[0]) : this._fmtV(a, r[0]) + ' – ' + this._fmtV(a, r[1]);
}
_spDerived(sp) {
  var self = this, S = this._space(), dd = S.defaults(sp.shape), def = dd.ranges, cur = {}, ov = {};
  S.AXES.forEach(function (a) {
    if (a.kind === 'switch') return;
    var st = sp.ax[a.key], r;
    if (a.kind === 'cat') r = st.mode === 'hold' ? [st.value] : a.levels.map(function (l) { return l[0]; }).filter(function (v) { return st.levels.indexOf(v) >= 0; });
    else r = st.mode === 'hold' ? [st.value, st.value] : [st.lo, st.hi];
    cur[a.key] = r;
    if (a.key === 'head_pool_ops') {   // every campaign pins it at 1 unless an override of two levels frees it (D-086); one level holds it
      if (st.mode === 'search' || st.value !== 1) ov[a.key] = r.slice();
      return;
    }
    var dr = def[a.key], same;
    if (a.kind === 'cat') same = r.length === dr.length && r.every(function (v) { return dr.indexOf(v) >= 0; });
    else same = Math.abs(r[0] - dr[0]) <= 1e-12 * Math.max(1, Math.abs(dr[0])) && Math.abs(r[1] - dr[1]) <= 1e-12 * Math.max(1, Math.abs(dr[1]));
    if (!same) ov[a.key] = r.slice();
  });
  var schemaErr = S.schema(ov), ap = S.applyOverrides(def, ov, S.campaigns());
  var inv = ap.errors.length ? [] : S.invariants(ap.ranges, ap.camps, sp.searches, sp.shape);
  var probs = [];
  // every message is the code's own (sci/pipeline, block 62; D-237): config.py's schema, apply_overrides, default_joint_space
  // and the tuner's refusal (override_problems, per campaign)
  if (schemaErr) probs.push({ text: schemaErr, axis: null, sev: 'err', src: 'config' });
  ap.errors.forEach(function (e) { probs.push({ text: e, axis: null, sev: 'err', src: 'apply' }); });
  inv.forEach(function (x) { probs.push({ text: x.text, axis: x.axis, sev: 'err', fix: x, src: 'tuner', campaign: x.campaign, rule: x.rule }); });
  dd.problems.forEach(function (t) { probs.push({ text: t, axis: 'n_posterior_draws', sev: 'err', src: 'space' }); });
  var hpb = this._hp();
  if (hpb.bins !== 10) probs.push({ text: 'search.flow.num_bins: must be 10, the value the joint space holds fixed (plan S5.1; D-038 F-a: the tuner passes the space\'s value to the runner whatever the configuration says), got ' + hpb.bins, axis: 'num_bins', sev: 'err', src: 'config' });
  if (!(hpb.hl >= 1)) probs.push({ text: 'search.flow.conditioner_hidden_layers: must be an integer >= 1, got ' + hpb.hl, axis: 'conditioner_hidden_layers', sev: 'err', src: 'config' });
  var camps = ap.errors.length ? S.campaigns() : ap.camps;
  var free = sp.searches.map(function (n) { return { name: n, arm: camps[n].arm, free: S.free(camps[n]).length }; });
  // the two ends of the ranges (D-232 V4.3): every searched axis that shapes the drawing at its low end and at its high
  // end; for the categorical ones the level with fewer parameters at the low end (ResNeXt's grouped convolutions, the last
  // stage only, the mean alone) and the other at the high end
  var hp = this._hp(), cd = cur.depth_exponent, cw = cur.width_multiplier, fams = cur.block_family, Es = cur.embedding_size;
  var fus = cur.head_fusion, pools = cur.head_pool_ops, Ks = cur.num_transforms, hfs = cur.hidden_features;
  var lo = { d: cd[0], wm: cw[0], fam: fams.indexOf(1) >= 0 ? 1 : fams[0], E: Es[0], fus: fus.indexOf(0) >= 0 ? 0 : fus[0], pool: pools.indexOf(0) >= 0 ? 0 : pools[0], K: Ks[0], hf: hfs[0] };
  var hi = { d: cd[cd.length - 1], wm: cw[cw.length - 1], fam: fams.indexOf(0) >= 0 ? 0 : fams[0], E: Es[Es.length - 1], fus: fus.indexOf(1) >= 0 ? 1 : fus[0], pool: pools.indexOf(1) >= 0 ? 1 : pools[0], K: Ks[Ks.length - 1], hf: hfs[hfs.length - 1] };
  var aLo = this._arch(Object.assign({}, hp, lo)), aHi = this._arch(Object.assign({}, hp, hi));
  var nC = this._collapseFrac(lo.d, hi.d, lo.wm, hi.wm, hp), nAll = 1;
  return { S: S, def: def, rule: dd.rule, cur: cur, ov: ov, probs: probs, free: free, camps: camps, ap: ap,
           box: { dLo: lo.d, dHi: hi.d, wmLo: lo.wm, wmHi: hi.wm, pLo: aLo.enc, pHi: aHi.enc, fLo: aLo.flow.params, fHi: aHi.flow.params, tLo: aLo.total, tHi: aHi.total, lo: lo, hi: hi, collapse: nAll ? nC / nAll : 0 },
           valid: !probs.length };
}
_spSugg(a, sp, D) {
  var self = this, S = D.S, out = [], cur = D.cur[a.key], def = D.def[a.key], P = this._presets()[sp.preset], hp = this._hp();
  function same(r1, r2) { return JSON.stringify(r1) === JSON.stringify(r2); }
  function setRange(r) { return function () { var n = JSON.parse(JSON.stringify(sp)), st = n.ax[a.key];
    if (a.kind === 'cat') { if (r.length === 1) { st.mode = 'hold'; st.value = r[0]; } else { st.mode = 'search'; st.levels = r.slice(); } }
    else if (r[0] === r[1]) { st.mode = 'hold'; st.value = r[0]; } else { st.mode = 'search'; st.lo = r[0]; st.hi = r[1]; }
    self._setSp(n, a.key === 'depth_exponent' || a.key === 'width_multiplier'); }; }
  var code = a.key === 'head_pool_ops' ? [1] : def;
  if (!same(cur, code)) out.push({ kind: 'Code', label: a.key === 'head_pool_ops' ? 'held at ' + this._fmtV(a, 1) : this._fmtR(a, def), why: this._visText(S.PROV[a.key]), apply: setRange(code) });
  if (P && P.ov[a.key] && !same(cur, P.ov[a.key])) out.push({ kind: P.label, label: this._fmtR(a, P.ov[a.key]), why: 'The project’s configuration.', apply: setRange(P.ov[a.key]) });
  if (a.key === 'depth_exponent' && cur.length === 2) {
    var best = null;
    for (var d = cur[1]; d >= cur[0]; d--) {
      var ok = true;
      for (var w = D.cur.width_multiplier[0]; w <= D.cur.width_multiplier[D.cur.width_multiplier.length - 1] + 1e-9 && ok; w += 0.05) {
        var A = this._arch(Object.assign({}, hp, D.box.hi, { d: d, wm: Math.round(w * 100) / 100 })), k = A.stages.findIndex(function (s) { return s.Lout === 1; });
        if ((k >= 0 && k < A.stages.length - 1) || A.enc > 1e8) ok = false;
      }
      if (ok) { best = d; break; }
    }
    if (best !== null && best < cur[1]) out.push({ kind: 'Cost', label: cur[0] + ' – ' + best, why: 'Over your multiplier range, depth up to ' + best + ' keeps the signal longer than one step until the last stage, and the encoder under 100 M parameters, at the space’s largest family, E and head (computed from the architecture).', apply: setRange([cur[0], best]) });
  }
  if (a.key === 'width_multiplier' && cur.length === 2) {
    var top = null;
    for (var m = cur[1]; m >= cur[0] - 1e-9; m -= 0.05) { var mm = Math.round(m * 100) / 100;
      if (this._arch(Object.assign({}, hp, D.box.hi, { wm: mm })).enc <= 1e8) { top = mm; break; } }
    if (top !== null && top < cur[1] - 1e-9) out.push({ kind: 'Cost', label: cur[0].toFixed(2) + ' – ' + top.toFixed(2), why: 'At depth ' + D.box.dHi + ', multipliers up to ' + top.toFixed(2) + ' keep the encoder under 100 M parameters.', apply: setRange([cur[0], top]) });
  }
  if (a.key === 'embedding_size' && cur[cur.length - 1] > sp.shape.embedding_dim)
    out.push({ kind: 'Rule', label: 'anchor E = ' + cur[cur.length - 1], why: 'The flow’s width rule is resolved at the anchor embedding_dim (' + sp.shape.embedding_dim + '), below your largest E.', apply: function () {
      var n = JSON.parse(JSON.stringify(sp)); n.shape.embedding_dim = cur[cur.length - 1]; self._setSp(n, false); } });
  if (a.key === 'hidden_features') out.push({ kind: 'Rule', label: this._fmtR(a, def), why: 'About [2, 8] × max(p, E), widened to contain [64, 256] (default_joint_space), at p = ' + sp.shape.p + ' and the anchor E = ' + sp.shape.embedding_dim + '.', apply: setRange(def) });
  D.probs.forEach(function (pr) {
    if (pr.axis !== a.key || !pr.fix || a.key === 'n_posterior_draws') return;   // the draws' bound has its own fix, below
    var v = pr.fix.values[0], r = a.kind === 'cat' ? a.levels.map(function (l) { return l[0]; }).filter(function (x) { return cur.indexOf(x) >= 0 || x === v; })
                                                : [Math.min(cur[0], v), Math.max(cur[cur.length - 1], v)];
    if (!out.some(function (o) { return o.kind === 'Fix'; })) out.push({ kind: 'Fix', label: self._fmtR(a, r), why: 'Contains ' + JSON.stringify(v) + ', the value canonicalisation writes into this axis.', apply: setRange(r) });
  });
  if (a.key === 'n_posterior_draws' && cur[0] < 4 * sp.shape.d_theta)
    out.push({ kind: 'Fix', label: (4 * sp.shape.d_theta) + ' – ' + Math.max(cur[1], 4 * sp.shape.d_theta), why: 'The hard lower bound 4 d_theta.', apply: setRange([4 * sp.shape.d_theta, Math.max(cur[1], 4 * sp.shape.d_theta)]) });
  return out;
}
_spJson(sp, D) {
  var hp = this._hp(), blk = {}, top = {};
  var P = this._presets()[sp.preset] || {}, coreOf = function (n) { return P.cores && P.cores[n] !== undefined ? P.cores[n] : null; };
  var names = {}, searches = sp.searches.map(function (n) { var a = D.camps[n].arm, nm = names[a] ? a + '-' + n.replace(/^S-/, '') : a; names[a] = 1; return { name: nm, campaign: n, max_cores: coreOf(n) }; });
  if (searches.length === 1) { blk.campaign = searches[0].campaign; blk.arm = D.camps[searches[0].campaign].arm; }
  blk.shape_anchors = { p: sp.shape.p, d_theta: sp.shape.d_theta, embedding_dim: sp.shape.embedding_dim };
  blk.space_overrides = D.ov;
  blk.flow = { conditioner_hidden_layers: hp.hl, num_bins: hp.bins };
  blk.n_initial_points = sp.gp.n_initial_points; blk.gp_rounds = sp.gp.gp_rounds; blk.trials_per_round = sp.gp.trials_per_round;
  if (sp.synth) {   // a synthetic configuration: every search names its campaign and its cohort (config.py SCHEMA_SYNTHETIC)
    delete blk.campaign; delete blk.arm;
    top.synthetic = { searches: sp.synth.runs.map(function (r) { return { name: r.name, campaign: r.campaign, real: r.real, alt_best_fit: false }; }) };
  } else top.searches = searches.length > 1 ? searches : null;
  top.search = blk;
  function pp(v, ind) {
    if (Array.isArray(v)) return '[' + v.map(function (x) { return JSON.stringify(x); }).join(', ') + ']';
    if (v && typeof v === 'object') {
      var ks = Object.keys(v); if (!ks.length) return '{}';
      var inner = ks.map(function (k) { return ind + '  ' + JSON.stringify(k) + ': ' + pp(v[k], ind + '  '); });
      return '{\n' + inner.join(',\n') + '\n' + ind + '}';
    }
    return JSON.stringify(v);
  }
  return pp(top, '');
}
_numField(id, shown, aria, commit) {
  // a number typed beside a slider or as a held value: the text is kept as typed (state draft) and committed on Enter or
  // on leaving the field; Escape drops it. commit(number) applies the space's rules; a text that is not a number is dropped.
  var self = this, s = this.state || {}, dr = s.draft && s.draft.id === id ? s.draft : null;
  var go = function (txt) { var t = String(txt).replace(/−/g, '-').replace(/,/g, '.').trim(), v = Number(t);
    self.setState({ draft: null }); if (t !== '' && isFinite(v)) commit(v); };
  return { id: id, t: dr ? dr.t : shown, aria: aria, editing: !!dr,
    input: function (e) { self.setState({ draft: { id: id, t: String(e.target.value) } }); },
    commit: function (e) { var d2 = (self.state || {}).draft; if (d2 && d2.id === id) go(d2.t); else if (e && e.target && String(e.target.value) !== shown) go(e.target.value); },
    key: function (e) { if (e.key === 'Enter') { if (e.preventDefault) e.preventDefault(); var d2 = (self.state || {}).draft; go(d2 && d2.id === id ? d2.t : e.target.value); }
      else if (e.key === 'Escape') self.setState({ draft: null }); } };
}
_spVals() {
  var self = this, s = this.state || {}, sp = this._sp(), D = this._spDerived(sp), S = D.S, hp = this._hp(), segs = this._segs.bind(this);
  var dark = this._pal() === 'rose' || this._pal() === 'olive', exOn = this._explainOn();
  var N = this._names(), lab = function (n) { return N.campaigns[n] ? N.campaigns[n].label : n; }, vis = this._visText.bind(this);
  // who changes what (D-184, D-205): only while a search is set up; guided: the starting point and the main searches;
  // standard: also the encoder's and the flow's ranges; expert and author: everything, and the GP's and the tuner's groups
  var ly = this._layer(), setup = this._purpose() === 'setup', ex = this._exB.bind(this);
  var edit = setup && (ly === 'expert' || ly === 'author'), std = setup && ly === 'standard', deep = ly === 'expert' || ly === 'author';
  var blockEdit = function (b) { return edit || (std && (b === 'encoder' || b === 'flow')); };
  function chipC(on) { return { bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--hair2)' }; }
  function upd(fn) { return function (e) { var n = JSON.parse(JSON.stringify(self._sp())); fn(n, e); self._setSp(n); }; }
  var campNames = Object.keys(D.camps);
  // the three main searches in every layer; the variants only in the expert and author layers (D-203)
  var campChips = campNames.filter(function (n) { return deep || (N.campaigns[n] && N.campaigns[n].main); }).map(function (n) { var on = sp.searches.indexOf(n) >= 0, c = chipC(on);
    return { label: lab(n), on: on, bg: c.bg, fg: c.fg, bd: c.bd, pick: upd(function (x) {
      var i = x.searches.indexOf(n); if (i >= 0) { if (x.searches.length > 1) x.searches.splice(i, 1); } else x.searches.push(n);
      x.searches.sort(function (a, b) { return campNames.indexOf(a) - campNames.indexOf(b); });
      if (x.synth) x.synth.runs = self._synthRuns(x.searches, x.synth.real); }) }; });
  var runsText = sp.synth ? sp.synth.runs.map(function (r) { return lab(r.campaign) + ' on ' + r.real; }).join(', ') : '';
  var campNote = sp.searches.map(function (n) { return lab(n) + ': ' + (N.campaigns[n] ? N.campaigns[n].note : ''); }).join(' ') +
    (sp.synth ? ' On the synthetic cohorts: ' + runsText + '. R0 has no simulation gap (π = 0), R3 a gap of severity π = 0.3.' : '');
  var D2 = this._dom.bind(this);
  // one row per parameter (D-232 V4.2): a searched number has ONE slider with two heads and its two ends as numbers; a held
  // one its single value and the switch "Search this"; a categorical one its levels; a row that cannot be changed here
  // (the layer, a campaign's pin, a switch the campaign sets) reads as text
  function axisRow(a) {
    var st = sp.ax[a.key] || {}, cur = D.cur[a.key], def = D.def[a.key], X = ex(a.key, a.label);
    var pinnedAll = a.kind !== 'switch' && a.key !== 'head_pool_ops' && sp.searches.every(function (n) { return D.camps[n].pinned[a.key] !== undefined && !(a.key in D.ov); });
    var pins = sp.searches.map(function (n) { var pin = D.camps[n].pinned[a.key]; return pin === undefined ? null : lab(n) + ' ' + (a.kind === 'switch' ? (pin ? 'on' : 'off') : 'at ' + self._fmtV(a, pin === null ? def[0] : pin)); }).filter(Boolean);
    var differs = a.kind !== 'switch' && self._axDiffers(a, st, def);
    var row = { key: a.key, tour: 'ax-' + a.key, labelS: segs(a.label), plain: a.label.replace(/[_^]\{([^}]*)\}/g, '$1'), pid: a.key, ex: X.ex, exAria: X.exAria,
      differs: differs, differsAria: 'differs from the code\'s default', codeId: 'cr-' + a.key,
      codeDesc: a.kind === 'switch' ? '' : 'The thin bar marks the code\'s own range: ' + self._fmtR(a, a.key === 'head_pool_ops' ? [1] : def) + '.',
      scale: a.logUI ? 'log scale' : '', hasScale: !!a.logUI, isRO: false, roText: '', swOn: false, swChecked: false, rangeOn: false, valOn: false, catOn: false,
      searched: a.kind !== 'switch' && st.mode === 'search', status: '', hasStatus: false, probs: [], hasProb: false, sugg: [], hasSugg: false };
    if (a.kind === 'switch') {
      var swTxt = sp.searches.map(function (n) { var pin = D.camps[n].pinned[a.key]; return (sp.searches.length > 1 ? lab(n) + ' ' : '') + (pin === undefined ? 'searched' : (pin ? 'on' : 'off')); });
      return Object.assign(row, { isRO: true, roText: swTxt.join(' · '), searched: false });
    }
    if (pinnedAll) return Object.assign(row, { isRO: true, roText: 'held by the searches: ' + self._fmtV(a, D.camps[sp.searches[0]].pinned[a.key] === null ? def[0] : D.camps[sp.searches[0]].pinned[a.key]), searched: false });
    if (pins.length && deep) { row.status = 'Held by ' + pins.join(', ') + '; searched by the others.'; row.hasStatus = sp.searches.length > pins.length; }
    row.probs = D.probs.filter(function (p) { return p.axis === a.key; }).map(function (p) { return { text: vis(p.text), col: p.sev === 'gap' ? 'var(--muted)' : 'var(--flag)' }; });
    row.hasProb = row.probs.length > 0;
    if (!blockEdit(a.block)) return Object.assign(row, { isRO: true, roText: (st.mode === 'search' ? '' : 'one value: ') + self._fmtR(a, cur) });
    var swap = a.key === 'depth_exponent' || a.key === 'width_multiplier';
    Object.assign(row, { swOn: true, swChecked: st.mode === 'search', swAria: 'Search ' + row.plain,
      swToggle: upd(function (x) { var y = x.ax[a.key];
        if (y.mode === 'search') { y.mode = 'hold'; if (y.value === undefined || y.value === null || (a.kind !== 'cat' && !(y.value >= y.lo - 1e-12 && y.value <= y.hi + 1e-12))) y.value = a.kind === 'cat' ? (y.levels && y.levels.length ? y.levels[0] : def[0]) : y.lo; }
        else { y.mode = 'search'; if (a.kind === 'cat') { if (!y.levels || y.levels.length < 2) y.levels = def.slice(); }
               else if (!(y.lo < y.hi)) { y.lo = Math.min(def[0], y.value == null ? def[0] : y.value); y.hi = Math.max(def[1], y.value == null ? def[1] : y.value); } } }),
      toSearch: upd(function (x) { var y = x.ax[a.key]; y.mode = 'search'; if (a.kind !== 'cat' && !(y.lo < y.hi)) { y.lo = def[0]; y.hi = def[1]; } }),
      toHold: upd(function (x) { var y = x.ax[a.key]; y.mode = 'hold'; if (y.value === undefined || y.value === null) y.value = def[0]; }) });
    if (a.kind === 'cat') {
      row.catOn = true;
      row.levels = a.levels.map(function (l) {
        var on = st.mode === 'hold' ? st.value === l[0] : (st.levels || []).indexOf(l[0]) >= 0, c = chipC(on);
        return { label: l[1], on: on, bg: c.bg, fg: c.fg, bd: c.bd, pick: upd(function (x) { var y = x.ax[a.key];
          if (y.mode === 'hold') y.value = l[0];
          else { var i = y.levels.indexOf(l[0]); if (i >= 0) { if (y.levels.length > 1) y.levels.splice(i, 1); } else y.levels.push(l[0]); } }) }; });
      row.catAria = row.plain + (st.mode === 'search' ? ': the levels searched' : ': its one level');
    } else {
      var ui = a.ui, dom = D2(a), toU = function (v) { return a.logUI ? Math.log10(v) : v; };
      var fromU = function (u) { return self._round(a, a.logUI ? Math.pow(10, Number(u)) : Number(u)); };
      var clampV = function (v) { return Math.min(dom[1], Math.max(dom[0], self._round(a, v))); };
      var pct = function (v) { return Math.max(0, Math.min(100, (toU(v) - ui[0]) / (ui[1] - ui[0]) * 100)); };
      row.min = ui[0]; row.max = ui[1]; row.step = ui[2];
      row.codeL = pct(def[0]).toFixed(2); row.codeW = (pct(def[1]) - pct(def[0])).toFixed(2);
      var dom2 = ' (allowed ' + self._fmtV(a, dom[0]) + ' to ' + self._fmtV(a, dom[1]) + ')';
      if (st.mode === 'search') {
        row.rangeOn = true;
        row.uLo = toU(st.lo); row.uHi = toU(st.hi); row.bandL = pct(st.lo).toFixed(2); row.bandW = (pct(st.hi) - pct(st.lo)).toFixed(2);
        // the head nearer the end it could be trapped at lies on top, so two heads at one place can always be separated
        row.zLo = pct(st.lo) > 50 ? '3' : '2'; row.zHi = pct(st.lo) > 50 ? '2' : '3';
        row.vtLo = self._fmtV(a, st.lo); row.vtHi = self._fmtV(a, st.hi);
        row.ariaLo = row.plain + ', minimum'; row.ariaHi = row.plain + ', maximum';
        row.setLo = upd(function (x, e) { var y = x.ax[a.key]; y.lo = Math.min(fromU(e.target.value), y.hi); });
        row.setHi = upd(function (x, e) { var y = x.ax[a.key]; y.hi = Math.max(fromU(e.target.value), y.lo); });
        row.fLo = self._numField(a.key + '/lo', self._fmtIn(a, st.lo), row.plain + ', minimum' + dom2, upd(function (x, v) { var y = x.ax[a.key]; y.lo = Math.min(clampV(v), y.hi); }));
        row.fHi = self._numField(a.key + '/hi', self._fmtIn(a, st.hi), row.plain + ', maximum' + dom2, upd(function (x, v) { var y = x.ax[a.key]; y.hi = Math.max(clampV(v), y.lo); }));
        // the commits receive the typed number in place of an event: upd passes it on as its second argument
      } else {
        row.valOn = true; row.valNote = 'one value, not searched';
        row.fV = self._numField(a.key + '/v', self._fmtIn(a, st.value), row.plain + ', its one value' + dom2, upd(function (x, v) { x.ax[a.key].value = clampV(v); }));
        row.setV = upd(function (x, e) { x.ax[a.key].value = clampV(Number(e.target.value)); });
      }
      if (swap) { /* depth and multiplier also move the map's outline */ }
    }
    row.sugg = []; row.hasSugg = false;   // V7.1: no chips of proposed ranges; the problems section offers the fixes
    return row;
  }
  // a value of the configuration that is not an axis of the space: one number, or text where the layer cannot change it
  function valRow(id, label, v, canEdit, lim, apply, unit, tour) {
    var X = ex(id, label);
    var row = { key: id, tour: tour || 'val-' + id, labelS: segs(label), plain: label.replace(/[_^]\{([^}]*)\}/g, '$1'), pid: id, ex: X.ex, exAria: X.exAria,
      scale: unit || '', hasScale: !!unit, isRO: !canEdit, roText: String(v), swOn: false, swChecked: false, rangeOn: false, valOn: !!canEdit, catOn: false, searched: false,
      status: '', hasStatus: false, sugg: [], hasSugg: false, valNote: 'not an axis of the space', differs: false, differsAria: '', codeId: '', codeDesc: '' };
    row.probs = D.probs.filter(function (p) { return p.axis === id; }).map(function (p) { return { text: vis(p.text), col: 'var(--flag)' }; }); row.hasProb = row.probs.length > 0;
    if (canEdit) row.fV = self._numField('val/' + id, String(v), label.replace(/[_^]\{([^}]*)\}/g, '$1') + ' (' + lim[0] + ' to ' + lim[1] + ')', function (x) {
      apply(Math.min(lim[1], Math.max(lim[0], Math.round(x)))); });
    return row;
  }
  function setAnchor(k, v) {   // a shape anchor; a range left at the code's follows the new shape
    var x = JSON.parse(JSON.stringify(self._sp())), was = S.defaults(x.shape).ranges; x.shape[k] = v; var now = S.defaults(x.shape).ranges;
    S.AXES.forEach(function (a) { var st = x.ax[a.key]; if (a.kind === 'switch' || !st || st.mode !== 'search') return;
      if (a.kind === 'cat') { if (JSON.stringify(st.levels) === JSON.stringify(was[a.key])) st.levels = now[a.key].slice(); }
      else if (st.lo === was[a.key][0] && st.hi === was[a.key][1]) { st.lo = now[a.key][0]; st.hi = now[a.key][1]; } });
    self._setSp(x);
  }
  var byBlock = function (b) { return S.AXES.filter(function (a) { return a.block === b; }).map(axisRow); };
  var gp = sp.gp, total = gp.n_initial_points + gp.gp_rounds * gp.trials_per_round, maxFree = Math.max.apply(null, D.free.map(function (f) { return f.free; }).concat([1]));
  var GROUPS = [
    { key: 'encoder', title: 'Encoder', subs: [{ title: '', rows: byBlock('encoder') }], map: deep },
    { key: 'flow', title: 'Flow', subs: [{ title: '', rows: byBlock('flow').concat([
        valRow('conditioner_hidden_layers', 'Hidden layers per conditioner', hp.hl, blockEdit('flow'), [1, 4], function (v) { self._setHP('hl', v); }, '', 'val-hl'),
        valRow('num_bins', 'Spline bins', hp.bins, false, [10, 10], null, '', 'val-bins')]) }] },
    { key: 'training', title: 'Training', subs: [{ title: 'Metric term', rows: byBlock('dsn_loss') }, { title: 'Replicate term', rows: byBlock('replicate') }, { title: 'Optimiser', rows: byBlock('optimiser') }] }
  ];
  if (deep) {
    GROUPS.push({ key: 'gp', title: 'The GP’s budget', subs: [{ title: '', rows: [['n_initial_points', 'Initial random points', [5, 200]], ['gp_rounds', 'GP rounds', [1, 60]], ['trials_per_round', 'Trials per round', [1, 40]]].map(function (q) {
      return valRow(q[0], q[1], gp[q[0]], edit, q[2], function (v) { var n = JSON.parse(JSON.stringify(self._sp())); n.gp[q[0]] = v; self._setSp(n); }, '', 'gp-' + q[0]); }) }], gpNote: true });
    GROUPS.push({ key: 'tuner', title: 'The tuner', subs: [{ title: 'Shape anchors', rows: [['p', 'p', 'shape_anchor_p'], ['d_theta', 'd_{θ}', 'shape_anchor_d_theta'], ['embedding_dim', 'E anchor', 'shape_anchor_embedding_dim']].map(function (q) {
      return valRow(q[2], q[1], sp.shape[q[0]], edit, [1, 512], function (v) { setAnchor(q[0], v); }, '', 'anc-' + q[0]); }) }], fixed: true });
  }
  var open = Object.assign({ encoder: true, flow: true, training: false, gp: false, tuner: false }, sp.open || {});
  var groups = GROUPS.map(function (G) {
    var rows = [].concat.apply([], G.subs.map(function (q) { return q.rows; })), axes = rows.filter(function (r) { return S.BY[r.key]; });
    var nS = axes.filter(function (r) { return r.searched; }).length, isOpen = !!open[G.key];
    return { key: G.key, tour: 'grp-' + G.key, title: G.title, count: axes.length ? nS + ' of ' + axes.length + ' searched' : rows.length + ' values', open: isOpen,
      chev: isOpen ? 'rotate(90deg)' : 'rotate(0deg)', toggle: function () { var n = JSON.parse(JSON.stringify(self._sp())); n.open = Object.assign({}, open); n.open[G.key] = !isOpen;
        self.setState({ sp: n }); },
      subs: G.subs.map(function (q) { return { title: q.title, hasTitle: !!q.title, rows: q.rows }; }),
      hasMap: !!G.map && isOpen, hasGpNote: !!G.gpNote && isOpen, hasFixed: !!G.fixed && isOpen };
  });
  // the encoder's size over depth x multiplier (expert and author): outlined, the current ranges; read only
  var key = [hp.fam, hp.E, hp.fus, hp.pool, hp.D, this._pal()].join('/');
  if (this._mapKey !== key) {
    this._mapKey = key; this._map = [];
    for (var d = 7; d >= 2; d--) { var row = []; for (var j = 0; j <= 24; j++) { var wm = Math.round((1.2 + 0.1 * j) * 10) / 10;
      var A = this._arch(Object.assign({}, hp, { d: d, wm: wm })), k = A.stages.findIndex(function (s2) { return s2.Lout === 1; });
      row.push({ d: d, wm: wm, enc: A.enc, collapse: k >= 0 && k < A.stages.length - 1 }); } this._map.push(row); }
  }
  var lowC = dark ? [28, 28, 28] : [236, 227, 219], acc = this._hex(this._palAccent()), flag = this._palFlag();
  var mapRows = this._map.map(function (row) { return { d: String(row[0].d), cells: row.map(function (c) {
    var t = Math.max(0, Math.min(1, (Math.log10(c.enc) - 5) / 4)), rgb = lowC.map(function (v, i) { return Math.round(v + (acc[i] - v) * t); });
    var inBox = c.d >= D.box.dLo && c.d <= D.box.dHi && c.wm >= D.box.wmLo - 1e-9 && c.wm <= D.box.wmHi + 1e-9;
    return { bg: 'rgb(' + rgb.join(',') + ')', dot: c.collapse, dotC: flag, ring: inBox ? 'inset 0 0 0 1.5px var(--ink)' : 'none', op: inBox ? '1' : '0.55' }; }) }; });
  var mapNote = 'Encoder parameters (colour, 0.1 M to 1 G) over depth × multiplier, at the smallest end’s family, E and head; outlined: your ranges; dot: the signal reaches one step before the last stage (' + Math.round(D.box.collapse * 100) + ' % of your ranges).';
  var gpSugg = Math.round(3.8 * maxFree);
  var gpNote = 'About ' + total + ' trials per search: ' + gp.n_initial_points + ' random, then ' + gp.gp_rounds + ' × ' + gp.trials_per_round + ' proposed by the GP. Initial points per free axis: ' +
    D.free.map(function (f) { return lab(f.name) + ' ' + (gp.n_initial_points / Math.max(1, f.free)).toFixed(1) + ' (' + f.free + ' free)'; }).join(', ') + '. Reference ratio: 50 initial points over 13 free axes, about 3.8 per free axis.';
  // ids of the fixed settings (shared/explain_ids.json, group "fixed"), keyed by space.js FIXED's labels
  var FIXID = { stem_width: 'stem_width', group_width: 'group_width', GroupNorm: 'groupnorm', 'kernels, strides': 'kernels_strides', num_bins: 'num_bins',
                strict_semihard: 'strict_semihard', sep_warmup_frac: 'sep_warmup_frac', one_minus_beta2: 'one_minus_beta2' };
  var spAuthor = S.FIXED.map(function (f) { var id = FIXID[f[0]], X = self._explain(id, 'author'), b = X.sections.filter(function (q) { return q.label === 'In the bundle'; })[0];
    return Object.assign(ex(id, f[0]), { k: f[0], tS: segs(b ? b.text : '') }); });
  // ---- V7.2: reset to the code's defaults (space.js defaults), with one confirmation; the layer's own scope
  var resetScope = function (a) { return a.kind !== 'switch' && blockEdit(a.block); };
  var differing = S.AXES.filter(function (a) { return resetScope(a) && self._axDiffers(a, sp.ax[a.key], D.def[a.key]); });
  var resetAll = edit;
  var doReset = function () { var n = JSON.parse(JSON.stringify(self._sp())), def = S.defaults(n.shape).ranges;
    S.AXES.forEach(function (a) { if (resetScope(a)) n.ax[a.key] = self._axDef(a, def[a.key]); });
    var s2 = self.state || {}; self.setState({ resetAsk: false, resetN: (s2.resetN || 0) + 1 }); self._setSp(n); };
  // ---- V7.4: the problems section -- every refusal of the code, then the advice
  var canEditAxis = function (k) { if (S.BY[k]) return S.BY[k].kind !== 'switch' && blockEdit(S.BY[k].block);
    if (k === 'num_bins' || k === 'conditioner_hidden_layers') return blockEdit('flow');
    if (k === 'n_initial_points' || /^shape_anchor_/.test(k)) return edit; return false; };
  var GRP = function (k) { if (S.BY[k]) { var b = S.BY[k].block; return b === 'encoder' ? 'encoder' : b === 'flow' ? 'flow' : 'training'; }
    if (k === 'num_bins' || k === 'conditioner_hidden_layers') return 'flow'; if (k === 'n_initial_points') return 'gp'; if (/^shape_anchor_/.test(k)) return 'tuner'; return null; };
  var TOUR = function (k) { if (S.BY[k]) return 'ax-' + k; return { num_bins: 'val-bins', conditioner_hidden_layers: 'val-hl', n_initial_points: 'gp-n_initial_points',
    shape_anchor_d_theta: 'anc-d_theta', shape_anchor_embedding_dim: 'anc-embedding_dim', searches: 'sp-searches' }[k] || null; };
  var nameOf = function (k) { if (S.BY[k]) return S.BY[k].label.replace(/[_^]\{([^}]*)\}/g, '$1');
    return { num_bins: 'Spline bins', conditioner_hidden_layers: 'Hidden layers per conditioner', n_initial_points: 'Initial random points',
      shape_anchor_d_theta: 'd_θ', shape_anchor_embedding_dim: 'E anchor', searches: 'Searches' }[k] || k; };
  var setAx = function (k, fn) { return function () { var n = JSON.parse(JSON.stringify(self._sp())); fn(n.ax[k], n); self._setSp(n); }; };
  var fv = function (k, v) { return S.BY[k] ? self._fmtV(S.BY[k], v) : String(v); };
  var probRows = [], seenIds = {};
  function addRow(cat, o) {
    var key = cat ? cat.id : 'generic', id = key + '|' + (o.axis || '') + '|' + (o.campaign ? 's' + sp.searches.indexOf(o.campaign) : '') + '|' + probRows.length, isOpen = !!(s.probOpen && s.probOpen[id]);
    var axis = o.axis, ctlTour = axis ? TOUR(axis) : null, ctlOk = !!ctlTour && (!GRP(axis) || GRP(axis) === 'encoder' || GRP(axis) === 'flow' || GRP(axis) === 'training' || deep);
    var hows = (o.hows || []).map(function (h, i) { var can = !!h.apply && (h.can === undefined ? (axis ? canEditAxis(axis) : setup) : h.can);
      return { text: h.text, hasBtn: can, btnLabel: h.btn || '', apply: can ? function () { h.apply(); var s2 = self.state || {}; self.setState({ fixN: (s2.fixN || 0) + 1 }); } : function () {},
        noBtnNote: !!h.apply && !can ? ' (open Expert to change it here)' : '' }; });
    probRows.push({ id: id, cat: key, sevRefusal: !cat || cat.sev === 'refusal', sevAdvice: !!cat && cat.sev === 'advice',
      markLabel: !cat || cat.sev === 'refusal' ? 'cannot be written' : 'advice', name: cat ? cat.name : 'The code refuses this configuration',
      line: o.line, open: isOpen, expanded: isOpen ? 'true' : 'false', tour: 'prob-' + key,
      toggle: function () { var s2 = self.state || {}, m = Object.assign({}, s2.probOpen || {}); m[id] = !isOpen; self.setState({ probOpen: m, probN: (s2.probN || 0) + (isOpen ? 0 : 1) }); },
      means: cat ? cat.means : 'The code refused the configuration with the message below; this page has no description for it.',
      why: cat ? cat.why : '', hasWhy: !!(cat && cat.why), code: o.code ? vis(o.code) : '', hasCode: !!o.code, src: cat ? cat.src : '', hasSrc: !!cat && deep,
      hasCtl: ctlOk, ctlLabel: axis ? 'Go to ' + nameOf(axis) : '', ctlGo: function () { var n = JSON.parse(JSON.stringify(self._sp())), g = GRP(axis);
        if (g) { n.open = Object.assign({}, n.open || {}); n.open[g] = true; } var s2 = self.state || {};
        self._focusReq = ctlTour; self.setState({ sp: n, focusN: s2.focusN, ctlN: (s2.ctlN || 0) + 1 }); },
      hows: hows, hasHows: hows.length > 0 });
  }
  var campLab = function (c) { return c ? lab(c) : ''; };
  D.probs.forEach(function (p) {
    var cat = self._catOf(p.text), a = p.axis, A1 = a && S.BY[a], line, hows = [];
    if (cat && cat.id === 'tu-replay') {
      var v = p.fix.values[0], cur = D.cur[a], r = A1.kind === 'cat' ? A1.levels.map(function (l) { return l[0]; }).filter(function (x) { return cur.indexOf(x) >= 0 || p.fix.values.indexOf(x) >= 0; })
                                                         : [Math.min(cur[0], Math.min.apply(null, p.fix.values)), Math.max(cur[cur.length - 1], Math.max.apply(null, p.fix.values))];
      line = nameOf(a) + ' must contain ' + fv(a, v) + ' (search ' + campLab(p.campaign) + ')';
      hows.push({ text: 'Widen the range to ' + self._fmtR(A1, r) + ', so that it contains the value the code writes.', btn: 'Widen to ' + self._fmtR(A1, r),
        apply: setAx(a, function (y) { if (A1.kind === 'cat') { y.mode = 'search'; y.levels = r.slice(); } else { y.mode = 'search'; y.lo = r[0]; y.hi = r[1]; } }) });
      hows.push({ text: 'Hold it at ' + fv(a, v) + ': a held axis is pinned in every search, so nothing is written into it.', btn: 'Hold at ' + fv(a, v),
        apply: setAx(a, function (y) { y.mode = 'hold'; y.value = v; }) });
      hows.push({ text: 'Or leave out the search ' + campLab(p.campaign) + ', where the term or the loss type that writes the value can occur.' });
    } else if (cat && cat.id === 'tu-draws') {
      var N4 = p.fix.values[0], cd = D.cur.n_posterior_draws;
      line = 'Draws start at ' + cd[0] + ', below 4 d_θ = ' + N4 + ' (search ' + campLab(p.campaign) + ')';
      hows.push({ text: 'Start the draws at ' + N4 + ', the bound.', btn: 'Start the draws at ' + N4,
        apply: setAx('n_posterior_draws', function (y) { if (y.mode === 'hold') y.value = Math.max(y.value, N4); else { y.lo = N4; y.hi = Math.max(y.hi, N4); } }) });
      hows.push({ text: 'Or leave out the searches where the replicate term can be on.' });
    } else if (cat && cat.id === 'sp-draws-upper') {
      line = 'd_θ = ' + sp.shape.d_theta + ' needs ' + 4 * sp.shape.d_theta + ' draws or more; the code allows 400';
      hows.push({ text: 'Only a d_θ of 100 or less fits the code\'s 400 draws; the 400 has no configuration key, so a larger problem needs a change of the tuner (default_joint_space\'s n_posterior_draws_max).' });
    } else if (cat && cat.id === 'cfg-num-bins') {
      line = 'The spline bins are ' + hp.bins + '; only 10 can be written';
      hows.push({ text: 'Set them to 10, the space\'s fixed value.', btn: 'Set the spline bins to 10', apply: function () { self._setHP('bins', 10); } });
    } else if (cat && cat.id === 'cfg-hidden-layers') {
      line = 'The hidden layers are ' + hp.hl + '; the configuration needs 1 or more';
      hows.push({ text: 'Set them to 2, the example project\'s value.', btn: 'Set the hidden layers to 2', apply: function () { self._setHP('hl', 2); } });
    } else line = vis(p.text).length > 96 ? vis(p.text).slice(0, 95) + '…' : vis(p.text);
    addRow(cat, { axis: a === 'num_bins' ? 'num_bins' : a, campaign: p.campaign, line: line, code: p.text, hows: hows });
  });
  var C = {}; this._catalogue().forEach(function (c) { C[c.id] = c; });
  var sg = function (k, kind) { return self._spSugg(S.BY[k], sp, D).filter(function (g) { return g.kind === kind; })[0]; };
  this._advice(sp, D).forEach(function (q) {
    var a = q.axis, A1 = a && S.BY[a], line = '', hows = [];
    if (q.id === 'adv-heads-coincide') { line = nameOf(a) + ': both heads at ' + fv(a, q.value);
      hows.push({ text: 'Hold it at ' + fv(a, q.value) + ', which is what the code does.', btn: 'Hold at ' + fv(a, q.value), apply: setAx(a, function (y) { y.mode = 'hold'; y.value = q.value; }) });
      hows.push({ text: 'Or search the code\'s range, ' + self._fmtR(A1, D.def[a]) + '.', btn: 'Search ' + self._fmtR(A1, D.def[a]), apply: setAx(a, function (y) { y.lo = D.def[a][0]; y.hi = D.def[a][1]; }) }); }
    else if (q.id === 'adv-one-level') { line = nameOf(a) + ': only ' + fv(a, q.value) + ' is searched';
      hows.push({ text: 'Hold it at ' + fv(a, q.value) + ', which is what the code does.', btn: 'Hold at ' + fv(a, q.value), apply: setAx(a, function (y) { y.mode = 'hold'; y.value = q.value; }) });
      hows.push({ text: 'Or search every level.', btn: 'Search every level', apply: setAx(a, function (y) { y.levels = D.def[a].slice(); }) }); }
    else if (q.id === 'adv-outside-code') { line = nameOf(a) + ': ' + self._fmtR(A1, q.range) + ', the code\'s is ' + self._fmtR(A1, q.code);
      hows.push({ text: 'Return to the code\'s range.', btn: 'Search ' + self._fmtR(A1, q.code), apply: setAx(a, function (y) { y.lo = q.code[0]; y.hi = q.code[1]; }) });
      hows.push({ text: 'Or keep it, knowing that the code was not designed for it.' }); }
    else if (q.id === 'adv-initial-points') { var nI = Math.round(3.8 * q.free); line = sp.gp.n_initial_points + ' random points for up to ' + q.free + ' free axes';
      hows.push({ text: 'Raise them to ' + nI + ', about 3.8 per free axis.', btn: 'Raise to ' + nI, can: edit, apply: upd(function (x) { x.gp.n_initial_points = nI; }) });
      hows.push({ text: 'Or search fewer axes: hold the ones you know.' }); }
    else if (q.id === 'adv-collapse' || q.id === 'adv-big-encoder') {
      line = q.id === 'adv-collapse' ? Math.round(q.frac * 100) + '% of the depths and multipliers run out of time steps before the last stage; the code\'s ranges, ' + Math.round(q.frac0 * 100) + '%'
        : 'The largest encoder has ' + self._n(q.enc) + ' parameters; at the code\'s ranges, ' + self._n(q.enc0);
      var gd = sg('depth_exponent', 'Cost'), gw = sg('width_multiplier', 'Cost');
      if (gd) hows.push({ text: 'Lower the depth\'s maximum: ' + gd.label + ' keeps the signal longer than one step and the encoder under 100 M parameters.', btn: 'Depth ' + gd.label, apply: gd.apply });
      if (gw) hows.push({ text: 'Lower the multiplier\'s maximum: ' + gw.label + ' keeps the encoder under 100 M parameters.', btn: 'Multiplier ' + gw.label, apply: gw.apply, can: canEditAxis('width_multiplier') });
      hows.push({ text: 'Or keep it, if the budget allows these trials.' }); }
    else if (q.id === 'adv-flow-narrow') { var dom = self._dom(S.BY.hidden_features), N2 = Math.min(dom[1], q.need), hfr = D.cur.hidden_features;
      line = 'Hidden features from ' + q.hf + ', the conditioners read ' + q.need + ' inputs';
      hows.push({ text: 'Start the hidden features at ' + N2 + '.', btn: 'Start at ' + N2, apply: setAx('hidden_features', function (y) { if (y.mode === 'hold') y.value = Math.max(y.value, N2); else { y.lo = N2; y.hi = Math.max(y.hi, N2); } }) }); }
    else if (q.id === 'adv-e-anchor') { line = 'Embedding up to ' + q.E + ', the anchor is ' + sp.shape.embedding_dim;
      hows.push({ text: 'Raise the E anchor to ' + q.E + '.', btn: 'E anchor ' + q.E, can: edit, apply: function () { setAnchor('embedding_dim', q.E); } });
      hows.push({ text: 'Or lower the embedding\'s maximum to ' + sp.shape.embedding_dim + '.', btn: 'Embedding up to ' + sp.shape.embedding_dim,
        apply: setAx('embedding_size', function (y) { if (y.mode === 'hold') y.value = Math.min(y.value, sp.shape.embedding_dim); else { y.hi = sp.shape.embedding_dim; y.lo = Math.min(y.lo, y.hi); } }), can: canEditAxis('embedding_size') }); }
    else if (q.id === 'adv-variant-twice') { line = lab(q.main) + ' and ' + lab(q.variant) + ' are both searched';
      hows.push({ text: 'Leave out ' + lab(q.variant) + '.', btn: 'Leave out ' + lab(q.variant), can: setup, apply: upd(function (x) { x.searches = x.searches.filter(function (n) { return n !== q.variant; });
        if (x.synth) x.synth.runs = self._synthRuns(x.searches, x.synth.real); }) });
      a = 'searches'; }
    addRow(C[q.id], { axis: a, line: line, hows: hows });
  });
  var nRef = probRows.filter(function (r) { return r.sevRefusal; }).length, nAdv = probRows.length - nRef;
  // ---- V7.3 (and V6.5): the GP's search and the training, from the configuration's own keys (the example project's
  // values; sci/pipeline hpc/pipeline/config.py declares every key named here); each formula on hover and focus
  var Pt = (this._presets()[sp.preset] || this._presets().giulia).train, bf = Pt.best_fit, nSearch = sp.synth ? sp.synth.runs.length : sp.searches.length;
  var perSearch = gp.n_initial_points + gp.gp_rounds * gp.trials_per_round, members = bf.member_seeds.length;
  var bsA = S.BY.batch_size_npe, bsCur = D.cur.batch_size_npe;
  var TR = function (id, label, value, keys, formula) { var on = s.trTip === id;
    return { id: id, label: label, value: String(value), keys: keys, formula: formula || '', hasFormula: !!formula, tip: on, tipText: (formula ? formula + ' · ' : '') + keys,
      enter: function () { if ((self.state || {}).trTip !== id) self.setState({ trTip: id }); }, leave: function () { if ((self.state || {}).trTip === id) self.setState({ trTip: null }); } }; };
  var notSet = function (v, unit) { return v === null || v === undefined ? 'not set' : String(v) + (unit || ''); };
  var gpRows = [TR('t-init', 'Initial points', gp.n_initial_points, 'search.n_initial_points'), TR('t-rounds', 'Rounds', gp.gp_rounds, 'search.gp_rounds'),
    TR('t-per', 'Trials per round', gp.trials_per_round, 'search.trials_per_round')];
  if (deep) gpRows = gpRows.concat([TR('t-conc', 'Trials at once', Pt.max_concurrent_trials, 'search.max_concurrent_trials'), TR('t-gpseed', 'GP seed', Pt.gp_seed, 'search.gp_seed'),
    TR('t-trseed', 'Training seed', Pt.train_seed, 'search.train_seed'), TR('t-noise', 'GP noise σ', notSet(Pt.gp_noise_sigma), 'search.gp_noise_sigma'),
    TR('t-wall', 'Wall-time cap', notSet(Pt.max_total_walltime_h, ' h'), 'search.max_total_walltime_h')]);
  var trainRows = [
    TR('t-trials', 'Trials per search', perSearch, 'search.n_initial_points, search.gp_rounds, search.trials_per_round', 'initial points + rounds × trials per round = ' + gp.n_initial_points + ' + ' + gp.gp_rounds + ' × ' + gp.trials_per_round),
    TR('t-searches', 'Searches', nSearch, sp.synth ? 'synthetic.searches' : 'searches (null: the one search of search.campaign)', sp.synth ? 'the entries of synthetic.searches' : 'the entries of searches, or 1'),
    TR('t-total', 'Total trials', perSearch * nSearch, 'as above', 'trials per search × searches = ' + perSearch + ' × ' + nSearch),
    TR('t-members', 'Ensemble members', members, 'best_fit.member_seeds', 'the number of member seeds'),
    TR('t-final', 'Final trainings', members * nSearch, 'best_fit.member_seeds, searches', 'members × searches = ' + members + ' × ' + nSearch),
    TR('t-ep-trial', 'Epochs per trial, at most', Pt.trial.epochs, 'search.trial.epochs'),
    TR('t-ep-member', 'Epochs per member, at most', bf.epochs, 'best_fit.epochs'),
    TR('t-patience', 'Early-stopping patience', bf.patience_epochs + ' epochs', 'best_fit.patience_epochs'),
    TR('t-batch', 'Batch size', (sp.ax.batch_size_npe || {}).mode === 'hold' ? self._fmtV(bsA, bsCur[0]) : 'searched: ' + self._fmtR(bsA, bsCur), 'search.space_overrides.batch_size_npe (the space\'s axis)')];
  var json = this._spJson(sp, D), V = D.valid, R = this._rangeEnds(sp);
  var cfgProbs = D.probs.map(function (p) { return { text: vis(p.text), col: p.sev === 'gap' ? 'var(--muted)' : 'var(--flag)' }; });
  return {
    spCamps: campChips, spCampNote: campNote,
    resetOn: setup && (edit || std), resetDis: differing.length === 0, resetAsk: !!s.resetAsk && differing.length > 0,
    resetLabel: 'Reset to the defaults', resetNote: differing.length ? differing.length + ' of the rows you can change differ from the code\'s defaults (marked •)' : 'Every range is at the code\'s default',
    resetAskText: (resetAll ? 'Put every range, held value and switch back to the code\'s defaults?' : 'Put the encoder\'s and the flow\'s ranges back to the code\'s defaults?') + ' ' + differing.length + ' row' + (differing.length > 1 ? 's' : '') + ' change.',
    resetGo: function () { if (!differing.length) return; self.setState({ resetAsk: true }); }, resetYes: doReset, resetNo: function () { self.setState({ resetAsk: false }); },
    rgIntro: (self._layer && self._layer() === 'guided') || !(edit || std)
      ? 'Each searched value is a range, shown here as its two ends; a held one, as its one value.' + (setup ? ' The Standard layer and above can change them.' : '')
      : 'Each searched value is a range: drag either head, or type its number and press Enter. The thin line under a slider is the code\u2019s own range.',
    probRows: probRows, probCount: probRows.length, probNone: probRows.length === 0,
    probHead: 'Problems', probSub: nRef + ' cannot be written · ' + nAdv + ' advice',
    probNoneText: 'Valid: the configuration\'s schema, apply_overrides and the tuner\'s own check of the space all pass, and no advice applies.',
    gpRows: gpRows, trainRows: trainRows, trainNote: 'Values of the example project\'s configuration; point at a row for its key and formula.',
    spCampI: ex('campaign', 'the searches'), rgGroups: groups, mapRows: mapRows, mapNote: mapNote,
    spFixed: S.FIXED.map(function (f) { return Object.assign(ex(FIXID[f[0]], f[0]), { k: f[0], v: f[1] }); }),
    gpNote: gpNote, gpSuggLabel: 'Suggest: 3.8 initial points per free axis (' + gpSugg + ')', gpEdit: edit,
    gpSugg: upd(function (x) { x.gp.n_initial_points = gpSugg; }),
    spEdit: edit, spStd: std, whyOn: exOn && ly === 'author', cfgJsonOn: edit, spAuthorOn: setup && ly === 'author', spAuthor: spAuthor,
    spSearchesText: sp.searches.map(lab).join(', '),
    cfgValid: V, cfgValidText: V ? 'Valid: config.py’s schema, apply_overrides, the canonical values and the draws’ bound all pass.' : D.probs.length + ' problem' + (D.probs.length > 1 ? 's' : '') + ' before this can go into a configuration:',
    cfgValidCol: V ? 'var(--accent)' : 'var(--flag)', cfgProbs: cfgProbs, cfgJson: json,
    cfgMergeNote: 'Replace these keys in the project’s file and keep the others (the trial, the seeds, the budget gate).' + (sp.synth
      ? ' A synthetic project: replace synthetic.searches and keep the rest of synthetic (the generator, the banks); search.campaign and search.arm do not exist there.'
      : sp.searches.length > 1
      ? ' With several searches, delete search.campaign and search.arm: each search names its campaign. max_cores null means no cap of its own.'
      : ' searches null: the one search of search.campaign.'),
    cfgNums: [['Searches', sp.synth ? runsText : D.free.map(function (f) { return lab(f.name); }).join(', ')], ['Free axes', D.free.map(function (f) { return lab(f.name) + ' ' + f.free; }).join(' · ')],
              ['Overrides', String(Object.keys(D.ov).length)],
              ['Parameters', this._n(D.box.tLo) + ' – ' + this._n(D.box.tHi)], ['Signal at one step', Math.round(D.box.collapse * 100) + ' % of the ranges']]
      .map(function (r) { return { k: segs(r[0]), v: segs(r[1]) }; }),
    copyLabel: s.copied ? 'Copied' : (s.copyFail ? 'Select the text to copy' : 'Copy the block'),
    copyCfg: function () { self._copyCfg(); },
    rgLoText: R.loText, rgHiText: R.hiText, rgLoN: 'encoder ' + this._n(R.pLo) + ' · flow ' + this._n(R.fLo), rgHiN: 'encoder ' + this._n(R.pHi) + ' · flow ' + this._n(R.fHi),
    hudSpace: [['Searched axes', D.free.map(function (f) { return lab(f.name) + ' ' + f.free; }).join(' · ')], ['Trials per search', String(total)],
               ['Encoder', this._n(R.pLo) + ' – ' + this._n(R.pHi)], ['Flow', this._n(R.fLo) + ' – ' + this._n(R.fHi)]].map(function (r) { return { k: r[0], v: r[1] }; }),
    hudProb: D.probs.length ? D.probs.length + ' problem' + (D.probs.length > 1 ? 's' : '') : '', hasHudProb: D.probs.length > 0
  };
}
_drawInstance(sp, seed) {
  // one model drawn at random from the current ranges (D-232 V4.4): each searched axis uniformly over its range (on a
  // log scale where its prior is log), a held axis at its value, an axis a campaign pins at the pin; for the first of the
  // searches chosen. Mapped onto the drawing's settings (arch.js hp); the configuration's own flow values are kept.
  var S = this._space(), D = this._spDerived(sp), c = D.camps[sp.searches[0]], hp = this._hp(), self = this;
  var a = seed | 0, rnd = function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  var v = {};
  S.AXES.forEach(function (x) {
    var pin = c.pinned[x.key];
    if (pin !== undefined) { v[x.key] = pin === null ? D.def[x.key][0] : pin; return; }
    if (x.kind === 'switch') { v[x.key] = rnd() < 0.5 ? 0 : 1; return; }
    var r = D.cur[x.key];
    if (x.kind === 'cat') { v[x.key] = r[Math.min(r.length - 1, Math.floor(rnd() * r.length))]; return; }
    var u = rnd(), lg = x.prior === 'log' || x.logUI;
    var val = lg ? Math.pow(10, Math.log10(r[0]) + u * (Math.log10(r[1]) - Math.log10(r[0]))) : r[0] + u * (r[1] - r[0]);
    v[x.key] = Math.min(r[1], Math.max(r[0], self._round(x, val)));
  });
  var lv = function (k, val) { return S.BY[k].levels.map(function (l) { return l[0]; }).indexOf(val); };
  return Object.assign({}, hp, { d: v.depth_exponent, wm: v.width_multiplier, fam: v.block_family, E: v.embedding_size, fus: v.head_fusion,
    pool: v.head_pool_ops, drop: v.dropout, K: v.num_transforms, hf: v.hidden_features, dsnOn: v.dsn_on, lamDsn: v.log10_lambda_dsn,
    margin: v.margin, mining: Math.max(0, lv('mining_strategy', v.mining_strategy)), ltype: Math.max(0, lv('loss_type', v.loss_type)),
    alpha: v.angular_alpha_deg, lsep: v.lambda_sep, repOn: v.rep_on, lamRep: v.log10_lambda_rep, draws: v.n_posterior_draws, warm: v.warmup_frac_rep,
    lr: Math.log10(v.lr), b1: Math.log10(v.one_minus_beta1), wd: Math.log10(v.weight_decay), bs: v.batch_size_npe,
    D: sp.shape.d_theta, _search: sp.searches[0], _seed: seed });
}
_pickPreset(k) {           // a starting point: the preset's space, and the flow's settings it fixes
  if (this._purpose() === 'loaded') return;
  var P = this._presets()[k], s = this.state || {}, n = this._spFrom(k);
  var hpn = Object.assign({}, s.hp || {}, { hl: P.hl, bins: P.bins });
  this.setState({ hp: hpn, presetN: (s.presetN || 0) + 1 }); this._setSp(n);
}
_copyCfg() {
  var self = this, sp = this._sp(), json = this._spJson(sp, this._spDerived(sp));
  var done = function (ok) { var s = self.state || {}; self.setState({ copied: ok, copyFail: !ok, copyN: (s.copyN || 0) + 1 });
    if (ok) { clearTimeout(self._cpT); self._cpT = setTimeout(function () { self.setState({ copied: false }); }, 1600); } };
  try { navigator.clipboard.writeText(json).then(function () { done(true); }, function () { done(false); }); } catch (e) { done(false); }
}
_hex(h) { h = h.replace('#', ''); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; }
_palAccent() { return { forest: '#0F4454', teal: '#1A6B67', rose: '#E9BCB9', olive: '#8A9A5B' }[this._pal()] || '#E9BCB9'; }
_palFlag() { return { forest: '#A6461C', teal: '#AE3F2C', rose: '#ED9E59', olive: '#E27D60' }[this._pal()] || '#ED9E59'; }
_catalogue() {
  // V7.4: one entry per refusal the code that runs can raise for a search configuration (sci/pipeline, block 62; D-237),
  // keyed by the code's own message, then the advice the code does not enforce (sev 'advice', with its reasoning).
  // src: where the refusal is raised; reach: whether this page's controls can produce it (the others come from a file
  // written by hand, a preset or the command line, and are listed so that their message has its row too).
  if (this._CAT) return this._CAT;
  var R = function (id, src, re, reach, name, means, why) { return { id: id, sev: 'refusal', src: src, re: re, reach: reach, name: name, means: means, why: why }; };
  var A = function (id, name, means, why) { return { id: id, sev: 'advice', src: 'advice', name: name, means: means, why: why }; };
  this._CAT = [
    R('ov-object', 'hpc/pipeline/config.py, _check_value (kind space_overrides)', /^search\.space_overrides: must be an object axis/, false,
      'Overrides are not an object', 'search.space_overrides is not a JSON object of axis → range.',
      'The configuration\'s schema reads the overrides as a mapping from an axis to its range or levels; anything else is refused when the file is loaded.'),
    R('ov-axis-name', 'hpc/pipeline/config.py, _check_value (kind space_overrides)', /^search\.space_overrides: axis name .* is not \[a-z0-9_\]\+/, false,
      'Badly formed axis name', 'An axis name in the overrides has characters other than lower-case letters, digits and underscores.',
      'The schema checks the form of every name before the space reads it.'),
    R('ov-empty', 'hpc/pipeline/config.py, _check_value (kind space_overrides)', /^search\.space_overrides: \w+ must be a non-empty list of values/, false,
      'Empty or malformed range', 'An axis is given no value, or something that is not a list of numbers or names.',
      'Every override is a list: [lo, hi] for a range, the levels for a categorical axis, or one value to hold the axis.'),
    R('ov-lohi-schema', 'hpc/pipeline/config.py, _check_value (kind space_overrides)', /^search\.space_overrides: \w+: lo > hi in /, false,
      'Lower end above the upper end', 'A numeric range is written with its lower end above its upper end.',
      'A range [lo, hi] needs lo ≤ hi; the schema refuses the reverse before the space reads it.'),
    R('ap-no-axis', 'hpc/joint/stage4/joint_space.py, apply_overrides', /^space override names no axis of the joint space: /, false,
      'Unknown axis', 'The overrides name an axis the joint space does not have.',
      'An override that silently did nothing would make the ledger say the search covered a range it never did, so an unknown axis is an error.'),
    R('ap-switch', 'hpc/joint/stage4/joint_space.py, apply_overrides', /^\w+ is a campaign switch, not a range$/, false,
      'A term switch given a range', 'dsn_on or rep_on is overridden; they are set by the search (the campaign), not by a range.',
      'Which terms are on is what makes one arm\'s search differ from another\'s; it is chosen with the searches, not in the overrides.'),
    R('ap-levels', 'hpc/joint/stage4/joint_space.py, apply_overrides', /^\w+: levels must be distinct and non-empty, got /, false,
      'Repeated or missing levels', 'A categorical axis is given a level twice, or none.',
      'The levels become the optimiser\'s categories; a repeat would weigh one level twice.'),
    R('ap-level-unknown', 'hpc/joint/stage4/joint_space.py, apply_overrides', /^\w+: level .* is not one the space knows /, false,
      'Unknown level', 'A categorical axis is given a level the space does not have (the batch size is the one axis that may take new levels).',
      'The trainer only knows the levels the space lists.'),
    R('ap-numeric-two', 'hpc/joint/stage4/joint_space.py, apply_overrides', /^\w+: a numeric override is \[lo, hi\], got /, false,
      'A numeric axis not given two ends', 'A numeric axis is given one value, or more than two. A held number is written [v, v].',
      'The schema accepts one value as a hold, but apply_overrides reads a numeric override as exactly [lo, hi]: a number is held by giving both ends the same value.'),
    R('ap-lohi', 'hpc/joint/stage4/joint_space.py, apply_overrides', /^\w+: lo > hi in /, false,
      'Lower end above the upper end', 'A numeric range has its lower end above its upper end.',
      'The space refuses a reversed range, as the schema does.'),
    R('sp-dtheta', 'hpc/joint/stage4/joint_space.py, default_joint_space', /^d_theta must be positive, got /, false,
      'No parameters to infer', 'The shape anchor d_θ is below 1.',
      'The space is built for the number of simulator parameters; there must be at least one.'),
    R('sp-draws-upper', 'hpc/joint/stage4/joint_space.py, default_joint_space', /^n_posterior_draws upper bound \d+ is below the hard lower bound/, true,
      'Too many parameters for the draws', 'With this d_θ the draws\' lower bound, 4 d_θ, is above the code\'s upper bound of 400 draws.',
      'Below 4 d_θ the per-culture covariance of the replicate term is rank-deficient and its Cholesky solve fails; the upper bound 400 is the tuner\'s own (default_joint_space\'s n_posterior_draws_max), which the configuration has no key for.'),
    R('tu-replay', 'hpc/joint/stage4/joint_space.py, override_problems (rule i), raised by space_dimensions', /the replay writes .* outside its .* in this space/, true,
      'A range leaves out the value the code writes', 'When a term is off, or the loss type does not read a setting, the code writes a fixed value into that setting; this range does not contain it.',
      'The tuner replays every trial of its ledger into the optimiser; a written value outside the axis\'s range is a point the optimiser refuses, so the tuner refuses this space before it starts.'),
    R('tu-draws', 'hpc/joint/stage4/joint_space.py, override_problems (rule ii), raised by space_dimensions', /lower end \d+ is below 4 \* d_theta = \d+ \(d_theta = \d+\) while rep_on can be 1/, true,
      'Too few posterior draws', 'The replicate term can be on in this search and its draws can go below 4 d_θ.',
      'Below 4 d_θ draws the per-culture covariance C_hat_g is singular or poorly conditioned: it is the plan\'s hard bound, and the tuner refuses the space before it starts.'),
    R('cfg-hidden-layers', 'hpc/pipeline/config.py, _check_value (search.flow.conditioner_hidden_layers, int>=1)', /^search\.flow\.conditioner_hidden_layers: must be an integer >= 1/, false,
      'Hidden layers below 1', 'The conditioners\' hidden layers are 0 (sbi\'s own default: as many as the transforms).',
      'The configuration states the hidden layers explicitly; 0 cannot be written there.'),
    R('cfg-num-bins', 'hpc/pipeline/config.py, _check_value (search.flow.num_bins, flow_num_bins)', /^search\.flow\.num_bins: must be 10/, false,
      'Spline bins other than 10', 'The configuration states a number of spline bins other than the space\'s fixed 10.',
      'The tuner passes the space\'s 10 bins to the trainer whatever the configuration says, so the configuration may only state that value.'),
    R('cfg-budget', 'hpc/pipeline/config.py, _check_value (search.n_initial_points, gp_rounds, trials_per_round: int>=1)', /^search\.(n_initial_points|gp_rounds|trials_per_round): must be an integer >= 1/, false,
      'A budget number below 1', 'The initial points, the rounds or the trials per round are below 1.', 'The GP\'s budget counts trials; each count is a positive integer.'),
    R('cfg-anchors', 'hpc/pipeline/config.py, _check_value (search.shape_anchors.*: int>=1)', /^search\.shape_anchors\.\w+: must be an integer >= 1/, false,
      'A shape anchor below 1', 'p, d_θ or the E anchor is below 1.', 'The space\'s widths and the draws\' bound are computed from these numbers.'),
    R('cfg-campaign', 'hpc/pipeline/config.py, _check_value (search.campaign, campaign) and _check_recorded_search_item', /campaign:? must be one of /, false,
      'Unknown search', 'A search names a campaign the tuner does not have.', 'The campaigns are the code\'s table of searches (which terms are on).'),
    R('cfg-searches-names', 'hpc/pipeline/config.py, _recorded_cross_checks / _synthetic_cross_checks', /searches: the names must be unique/, false,
      'Two searches with one name', 'Two entries of the searches list have the same name.', 'Each search keeps its results under its name.'),
    R('cfg-searches-campaign', 'hpc/pipeline/config.py, _recorded_cross_checks', /two searches of one campaign on one set of banks/, false,
      'One search twice', 'Two entries of the searches list name the same campaign.', 'They would search the same space twice on the same banks.'),
    R('cfg-searches-cores', 'hpc/pipeline/config.py, _recorded_cross_checks', /max_cores \d+ (cannot hold its largest job|exceeds what the project's jobs share)/, false,
      'A search\'s core cap does not fit', 'A search\'s max_cores is smaller than its largest job, or larger than what the project\'s jobs share.',
      'Checked against search.trial.ncpus, best_fit.ncpus and resources.max_cores, which this page does not set.'),
    R('cfg-synthetic', 'hpc/pipeline/config.py, _check_search_item / _synthetic_cross_checks', /synthetic\.searches: |alt_best_fit true needs a campaign of two arms/, false,
      'A synthetic search badly named', 'An entry of synthetic.searches names a cohort that does not exist, repeats another, or asks for the other arm\'s best fit where there is none.',
      'Each synthetic search is one campaign on one cohort.'),
    R('cli-object', 'hpc/joint/stage4/npe_tune_joint.py, load_space_overrides', /--space-overrides must be a JSON object/, false,
      'Command-line overrides not an object', 'The tuner\'s --space-overrides is given something other than a JSON object (or a path to one).',
      'The command line takes the same mapping as the configuration\'s search.space_overrides.'),
    A('adv-heads-coincide', 'Searched with no width', 'A number is switched to "Search this" but its two heads sit on one value.',
      'The code accepts it and holds the axis at that value (apply_overrides pins a one-point range), so the search does not explore it: the switch says searched, the search does not.'),
    A('adv-one-level', 'Searched with one level', 'A categorical setting is switched to "Search this" but only one of its levels is chosen.',
      'The code accepts it and holds the axis at that level (a one-value override is a hold), so the search does not explore it.'),
    A('adv-initial-points', 'Fewer random points than free axes', 'The GP starts from fewer random trials than the search has free axes.',
      'The GP\'s model is fitted on these first trials; with fewer points than dimensions its first proposals rest on an underdetermined fit. The project\'s configurations use 50 points over 13 free axes, about 3.8 per axis (this is a reasoned rule of thumb, not the code\'s).'),
    A('adv-collapse', 'More encoders run out of time steps', 'More of the depths and multipliers in the ranges than in the code\'s own make a signal one step long before the last stage.',
      'From that stage on the 3-wide convolutions see one step and zero padding, so they only mix channels: depth that costs parameters without seeing time (computed from the architecture, arch.js).'),
    A('adv-big-encoder', 'A larger encoder than the code\'s ranges allow', 'The largest end of the ranges has an encoder above 50 million parameters, and above the largest of the code\'s own ranges.',
      'Every trial of the search may train it: 200 MB of float32 weights per member before the optimiser\'s state, and its time per epoch (computed from the architecture, arch.js).'),
    A('adv-flow-narrow', 'Conditioners narrower than their input', 'The smallest hidden features are fewer than the inputs each conditioner reads (the parameters plus the embedding).',
      'The conditioner\'s first layer then compresses its inputs; the code\'s own range for the hidden features starts at about twice max(p, E) (default_joint_space\'s width rule).'),
    A('adv-e-anchor', 'Embedding above its anchor', 'The largest embedding size is above the E anchor the space\'s widths are computed from.',
      'default_joint_space sizes the flow\'s hidden features from max(p, E anchor); an embedding above the anchor gets a flow sized for a smaller one.'),
    A('adv-outside-code', 'A range outside the code\'s own', 'A searched range goes beyond the range the code ships for this axis.',
      'The code\'s ranges (the thin bar under the slider) are those its searches were designed and tested with; outside them the trials may diverge or cost more, and nothing in the code checks it.'),
    A('adv-variant-twice', 'One arm searched twice', 'An arm\'s main search and its variant with the term searched on or off are both chosen.',
      'The variant\'s space contains the main search\'s (the term on); both budgets then spend trials on the same models.')
  ];
  return this._CAT;
}
_catOf(text) {               // the catalogue entry of a code message; null when none (the generic row)
  var C = this._catalogue();
  for (var i = 0; i < C.length; i++) if (C[i].re && C[i].re.test(text)) return C[i];
  return null;
}
_advice(sp, D) {             // the advice the code does not enforce (V7.4): rows on the current state
  var self = this, S = D.S, out = [], hp = this._hp();
  S.AXES.forEach(function (a) {
    var st = sp.ax[a.key] || {}; if (a.kind === 'switch' || st.mode !== 'search') return;
    if (a.kind === 'cat') { if ((st.levels || []).length === 1) out.push({ id: 'adv-one-level', axis: a.key, value: st.levels[0] }); return; }
    if (st.lo === st.hi) { out.push({ id: 'adv-heads-coincide', axis: a.key, value: st.lo }); return; }
    var def = D.def[a.key], eps = 1e-9 * Math.max(1, Math.abs(def[1]));
    if (st.lo < def[0] - eps || st.hi > def[1] + eps) out.push({ id: 'adv-outside-code', axis: a.key, range: [st.lo, st.hi], code: def });
  });
  var maxFree = Math.max.apply(null, D.free.map(function (f) { return f.free; }).concat([0]));
  if (sp.gp.n_initial_points < maxFree) out.push({ id: 'adv-initial-points', axis: 'n_initial_points', free: maxFree });
  // the encoder's two advices weigh the ranges against the code's own: the code's default ranges already hold some encoders
  // that run out of time steps and, at their largest corner, one above 50 M parameters; the frame advises only on ranges
  // that reach further than the code's in that respect
  var aHi = this._arch(Object.assign({}, hp, D.box.hi)), dd0 = D.def.depth_exponent, dw0 = D.def.width_multiplier;
  var c0 = this._collapseFrac(dd0[0], dd0[1], dw0[0], dw0[1], hp), c1 = D.box.collapse;
  var e0 = this._arch(Object.assign({}, hp, D.box.hi, { d: dd0[1], wm: dw0[1] })).enc;
  if (c1 > c0 + 1e-9) out.push({ id: 'adv-collapse', axis: 'depth_exponent', frac: c1, frac0: c0 });
  if (aHi.enc > Math.max(5e7, e0 * (1 + 1e-9))) out.push({ id: 'adv-big-encoder', axis: 'depth_exponent', enc: aHi.enc, enc0: e0 });
  var hfLo = D.cur.hidden_features[0], Ehi = D.cur.embedding_size[D.cur.embedding_size.length - 1], need = sp.shape.d_theta + Ehi;
  // the flow's two advices weigh the ranges against the code's own too: its embedding sizes go up to 128, above the anchor of 64
  // the frame opens with, and its flows start at 64 hidden features (D-331)
  var E0 = D.def.embedding_size[1], A = sp.shape.embedding_dim, further = Ehi > E0;
  if (hfLo < need && (further || hfLo < D.def.hidden_features[0])) out.push({ id: 'adv-flow-narrow', axis: 'hidden_features', need: need, hf: hfLo });
  if (Ehi > A && (further || A < this._spStart().shape.embedding_dim)) out.push({ id: 'adv-e-anchor', axis: 'embedding_size', E: Ehi });
  [['S-A2', 'S-A2-only'], ['S-A5', 'S-A5-only']].forEach(function (q) {
    if (sp.searches.indexOf(q[0]) >= 0 && sp.searches.indexOf(q[1]) >= 0) out.push({ id: 'adv-variant-twice', axis: null, variant: q[0], main: q[1] }); });
  return out;
}
