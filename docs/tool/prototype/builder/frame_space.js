_space() {
/*SPACE*/
if (!this._S) this._S = builderSpace();
return this._S;
}
_presets() {
  var ov = { depth_exponent: [3, 5], embedding_size: [16, 64], head_pool_ops: [0, 1] };
  var gp = { n_initial_points: 50, gp_rounds: 20, trials_per_round: 10 };
  // the two project files (hpc/pipeline/projects/*/*.json); display names from shared/names.json (D-203), never the file names
  var N = this._names(), L = function (c) { return N.campaigns[c].label; };
  return {
    giulia: { label: N.presets.giulia, shape: { p: 23, d_theta: 23, embedding_dim: 64 }, searches: ['S-A1'], ov: ov, hl: 2, bins: 10, gp: gp,
      note: 'One search, ' + L('S-A1') + '; depth 3–5 and embedding 16–64 instead of the code’s ranges; both poolings searched.' },
    linddup: { label: N.presets.linddup, shape: { p: 14, d_theta: 14, embedding_dim: 64 }, searches: ['S-A1', 'S-A2-only', 'S-A5-only'], ov: ov, cores: 148,
      hl: 2, bins: 10, gp: gp, note: 'Three searches, ' + ['S-A1', 'S-A2-only', 'S-A5-only'].map(L).join(', ') + ', over one space; the same narrowed depth, embedding and pooling.' },
    // hpc/pipeline/projects/synth/synth.json, key "search" and "synthetic.searches" (config v11): the bench generator's ten
    // parameters (p = d_theta = 10), the same three overrides, the small budget 20 + 4 x 10; five searches: A1 once, scored
    // on R0, and the two term arms once per synthetic cohort, R0 (pi = 0) and R3 (pi = 0.3) (synthetic.real)
    synth: { label: N.presets.synth, shape: { p: 10, d_theta: 10, embedding_dim: 64 }, searches: ['S-A1', 'S-A2-only', 'S-A5-only'], ov: ov, hl: 2, bins: 10,
      gp: { n_initial_points: 20, gp_rounds: 4, trials_per_round: 10 },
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
_sp() { var s = this.state || {}; return s.sp || this._spFrom('giulia'); }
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
  var self = this, S = this._space(), dd = S.defaults(sp.shape), def = dd.ranges, cur = {}, ov = {}, catHolds = [];
  S.AXES.forEach(function (a) {
    if (a.kind === 'switch') return;
    var st = sp.ax[a.key], r;
    if (a.kind === 'cat') r = st.mode === 'hold' ? [st.value] : a.levels.map(function (l) { return l[0]; }).filter(function (v) { return st.levels.indexOf(v) >= 0; });
    else r = st.mode === 'hold' ? [st.value, st.value] : [st.lo, st.hi];
    cur[a.key] = r;
    if (a.key === 'head_pool_ops') {   // every campaign pins it at 1 unless an override of two levels frees it (D-086)
      if (st.mode === 'search') ov[a.key] = r.slice();
      else if (st.value !== 1) { ov[a.key] = r.slice(); catHolds.push(a.key); }
      return;
    }
    var dr = def[a.key], same;
    if (a.kind === 'cat') same = r.length === dr.length && r.every(function (v) { return dr.indexOf(v) >= 0; });
    else same = Math.abs(r[0] - dr[0]) <= 1e-12 * Math.max(1, Math.abs(dr[0])) && Math.abs(r[1] - dr[1]) <= 1e-12 * Math.max(1, Math.abs(dr[1]));
    if (!same) ov[a.key] = r.slice();
    if (a.kind === 'cat' && st.mode === 'hold') catHolds.push(a.key);
  });
  var schemaErr = S.schema(ov), ap = S.applyOverrides(def, ov, S.campaigns());
  var inv = ap.errors.length ? [] : S.invariants(ap.ranges, ap.camps, sp.searches, sp.shape);
  var probs = [];
  if (schemaErr) probs.push({ text: 'Configuration schema (config.py): ' + schemaErr.replace(/^search\.space_overrides /, ''), axis: null, sev: 'err' });
  ap.errors.forEach(function (e) { probs.push({ text: 'apply_overrides: ' + e, axis: null, sev: 'err' }); });
  inv.forEach(function (x) { probs.push({ text: x.text, axis: x.axis, sev: 'err', fix: x }); });
  dd.problems.forEach(function (t) { probs.push({ text: t, axis: 'n_posterior_draws', sev: 'err' }); });
  catHolds.forEach(function (k) { probs.push({ axis: k, sev: 'gap', text: S.BY[k].label + ' held: the configuration cannot write a one-level list; only npe_tune_joint.py --space-overrides takes it.' }); });
  if (this._hp().bins !== 10) probs.push({ text: 'search.flow.num_bins is recorded but does not reach the trainer: every trial and best fit trains with 10 bins, the space’s fixed value (npe_tune_joint.py passes --num-bins from joint_space.py). Set the spline bins to 10, or the configuration would say ' + this._hp().bins + ' and train 10.', axis: 'num_bins', sev: 'err' });
  if (!(this._hp().hl >= 1)) probs.push({ text: 'search.flow.conditioner_hidden_layers must be an integer of 1 or more (config.py); 0 (sbi’s default: as many layers as transforms) cannot be written in the configuration.', axis: 'conditioner_hidden_layers', sev: 'err' });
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
  var nC = 0, nAll = 0;
  for (var d = lo.d; d <= hi.d; d++) for (var w = lo.wm; w <= hi.wm + 1e-9; w += 0.05) {
    var A = this._arch(Object.assign({}, hp, { d: d, wm: Math.round(w * 100) / 100 })), k = A.stages.findIndex(function (s) { return s.Lout === 1; });
    nAll++; if (k >= 0 && k < A.stages.length - 1) nC++;
  }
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
    var v = pr.fix.value, r = a.kind === 'cat' ? a.levels.map(function (l) { return l[0]; }).filter(function (x) { return cur.indexOf(x) >= 0 || x === v; })
                                                : [Math.min(cur[0], v), Math.max(cur[cur.length - 1], v)];
    if (!out.some(function (o) { return o.kind === 'Fix'; })) out.push({ kind: 'Fix', label: self._fmtR(a, r), why: 'Contains ' + JSON.stringify(v) + ', the value canonicalisation writes into this axis.', apply: setRange(r) });
  });
  if (a.key === 'n_posterior_draws' && cur[0] < 4 * sp.shape.d_theta)
    out.push({ kind: 'Fix', label: (4 * sp.shape.d_theta) + ' – ' + Math.max(cur[1], 4 * sp.shape.d_theta), why: 'The hard lower bound 4 d_theta.', apply: setRange([4 * sp.shape.d_theta, Math.max(cur[1], 4 * sp.shape.d_theta)]) });
  return out;
}
_spJson(sp, D) {
  var hp = this._hp(), blk = {}, top = {};
  var P = this._presets()[sp.preset] || {}, cores = P.cores === undefined ? null : P.cores;
  var names = {}, searches = sp.searches.map(function (n) { var a = D.camps[n].arm, nm = names[a] ? a + '-' + n.replace(/^S-/, '') : a; names[a] = 1; return { name: nm, campaign: n, max_cores: cores }; });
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
  var presets = Object.keys(this._presets()).map(function (k) { var c = chipC(sp.preset === k);
    return { label: self._presets()[k].label, on: sp.preset === k, bg: c.bg, fg: c.fg, bd: c.bd, pick: function () { self._pickPreset(k); } }; });
  presets.push({ label: N.presets.code, on: false, bg: 'transparent', fg: 'var(--ink)', bd: 'var(--hair2)', pick: function () {
    var n = JSON.parse(JSON.stringify(sp)), def = S.defaults(sp.shape).ranges;
    S.AXES.forEach(function (a) { if (a.kind === 'switch') return; var st = n.ax[a.key];
      if (a.key === 'head_pool_ops') { st.mode = 'hold'; st.value = 1; return; }
      if (a.kind === 'cat') { st.mode = 'search'; st.levels = def[a.key].slice(); } else { st.mode = 'search'; st.lo = def[a.key][0]; st.hi = def[a.key][1]; } });
    self._setSp(n); } });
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
    var row = { key: a.key, tour: 'ax-' + a.key, labelS: segs(a.label), plain: a.label.replace(/[_^]\{([^}]*)\}/g, '$1'), pid: a.key, ex: X.ex, exAria: X.exAria,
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
    var sg = self._spSugg(a, sp, D);
    row.sugg = sg.map(function (g) { return { kind: g.kind, label: g.label, why: g.why, apply: g.apply }; }); row.hasSugg = sg.length > 0; row.suggWhy = exOn;
    return row;
  }
  // a value of the configuration that is not an axis of the space: one number, or text where the layer cannot change it
  function valRow(id, label, v, canEdit, lim, apply, unit, tour) {
    var X = ex(id, label);
    var row = { key: id, tour: tour || 'val-' + id, labelS: segs(label), plain: label.replace(/[_^]\{([^}]*)\}/g, '$1'), pid: id, ex: X.ex, exAria: X.exAria,
      scale: unit || '', hasScale: !!unit, isRO: !canEdit, roText: String(v), swOn: false, swChecked: false, rangeOn: false, valOn: !!canEdit, catOn: false, searched: false,
      status: '', hasStatus: false, sugg: [], hasSugg: false, valNote: 'not an axis of the space' };
    row.probs = D.probs.filter(function (p) { return p.axis === id; }).map(function (p) { return { text: vis(p.text), col: 'var(--flag)' }; }); row.hasProb = row.probs.length > 0;
    if (canEdit) row.fV = self._numField('val/' + id, String(v), label.replace(/[_^]\{([^}]*)\}/g, '$1') + ' (' + lim[0] + ' to ' + lim[1] + ')', function (x) {
      apply(Math.min(lim[1], Math.max(lim[0], Math.round(x)))); });
    return row;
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
      return valRow(q[2], q[1], sp.shape[q[0]], edit, [1, 512], function (v) {
        var x = JSON.parse(JSON.stringify(self._sp())), was = S.defaults(x.shape).ranges; x.shape[q[0]] = v; var now = S.defaults(x.shape).ranges;
        S.AXES.forEach(function (a) { var st = x.ax[a.key]; if (a.kind === 'switch' || !st || st.mode !== 'search') return;   // left at the code's range: follow it
          if (a.kind === 'cat') { if (JSON.stringify(st.levels) === JSON.stringify(was[a.key])) st.levels = now[a.key].slice(); }
          else if (st.lo === was[a.key][0] && st.hi === was[a.key][1]) { st.lo = now[a.key][0]; st.hi = now[a.key][1]; } });
        self._setSp(x); }, '', 'anc-' + q[0]); }) }], fixed: true });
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
  var json = this._spJson(sp, D), V = D.valid, R = this._rangeEnds(sp);
  var cfgProbs = D.probs.map(function (p) { return { text: vis(p.text), col: p.sev === 'gap' ? 'var(--muted)' : 'var(--flag)' }; });
  return {
    spPresets: presets, spPresetNote: (this._presets()[sp.preset] || {}).note || '', spCamps: campChips, spCampNote: campNote,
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
              ['Overrides', String(Object.keys(D.ov).length)], ['Trials per search', String(total)],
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
