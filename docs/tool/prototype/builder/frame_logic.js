class Component extends DCLogic {
_arch(hp) {
/*ARCH*/
return builderArch(hp);
}
_engine(THREE, canvas, host) {
/*ENGINE*/
}
_defaults() {
  return { d: 4, wm: 2.0, fam: 0, E: 16, fus: 0, pool: 1, drop: 0.1, K: 6, hf: 128, hl: 2, bins: 10, M: 5,
           dsnOn: 1, lamDsn: -1, repOn: 1, lamRep: -1.3, margin: 0.2, mining: 0, ltype: 0, draws: 128, warm: 0.3,   // the runner's defaults (run_joint_arms.py build_parser)
          
           lr: -3.3, b1: -1.0, wd: -4, bs: 512 };
}
_hp() { var s = this.state || {}; return Object.assign(this._defaults(), { D: this._sp().shape.d_theta }, s.hp || {}); }
_pal() { var s = this.state || {}; return s.pal || this.props.palette || 'rose'; }
_layer() {                   // the layer of use (D-184): guided < standard < expert < author; the builder opens at expert
  var s = this.state || {}, L = ['guided', 'standard', 'expert', 'author'];
  if (L.indexOf(s.layer) >= 0) return s.layer;
  return L.indexOf(this.props.layer) >= 0 ? this.props.layer : 'expert';
}
_purpose() {                 // D-205: "setup" (a training is set up: the space is tuned) or "loaded" (a model is inspected)
  var s = this.state || {};
  if (s.purpose === 'setup' || s.purpose === 'loaded') return s.purpose;
  return this.props.purpose === 'loaded' ? 'loaded' : 'setup';
}
_names() {                   // shared/names.json (D-203): the only source of the arms', searches' and presets' display names
  if (!this._NM) this._NM = /*NAMES*/;
  return this._NM;
}
_visText(t) {                 // a text of space.js made visible: searches by their display names, no decision IDs, no project names
  var N = this._names();
  return String(t).replace(/S-A\d+(?:-only)?/g, function (m) { return N.campaigns[m] ? N.campaigns[m].label : 'a search'; })
    .replace(/\s*\(D-\d{2,3}\)/g, '').replace(/\bD-\d{2,3}\b:?\s*/g, '').replace(/Giulia|LindDUP/gi, 'the project');
}
_explain(id, layer) {        // shared/explain_rt.js on the inlined texts (texts/explain.json, or the stub until they exist)
/*EXPLAIN_RT*/
  if (!this._DB) this._DB = /*EXPLAIN_DB*/;
  return explainFor(this._DB, id, layer);
}
_exB(id, label) {            // an "i" button: selects the parameter; the inspector shows its explanation
  var self = this;
  return { pid: id, exAria: 'Explain ' + String(label).replace(/[_^]\{([^}]*)\}/g, '$1'), ex: function () { var s = self.state || {}; self.setState({ param: id, paramN: (s.paramN || 0) + 1 }); } };
}
_boot(el) {
  var self = this;
  if (this._eng || !el) return;
  if (typeof window === 'undefined' || !window.THREE || !window.THREE.OrbitControls) {
    this._tries = (this._tries || 0) + 1;
    if (this._tries > 150) { this.setState({ err: 'The 3-D library did not load.' }); return; }
    this._bootT = setTimeout(function () { self._boot(el); }, 100); return;
  }
  var host = {
    palette: this._pal(),
    arch: function (hp) { return self._arch(hp); },
    onFocus: function (path, info) { var s = self.state || {}; self.setState({ focus: path, ops: info.comps, focusN: (s.focusN || 0) + 1 }); },
    onHover: function (path, x, y) { self.setState({ hov: path ? { path: path, x: x, y: y } : null }); },
    onPlay: function (v) { var s = self.state || {}; self.setState({ playing: v, playN: (s.playN || 0) + (v ? 1 : 0) }); }
  };
  try { this._eng = this._engine(window.THREE, el, host); }
  catch (e) { this.setState({ err: 'The 3-D view could not start: ' + (e && e.message ? e.message : e) }); return; }
  var s = this.state || {};
  this._eng.setArch(this._arch(this._hp()));
  if (s.view) this._eng.setView(s.view);
  this._syncSpace(this._sp(), false);
  var par = el.parentElement;
  this._fit = function () {
    if (!self._eng || !par) return;
    var r = par.getBoundingClientRect(), wide = r.width >= 1100;
    self._eng.resize(r.width, r.height);
    if (wide) self._eng.setInsets(348, 388, 84, 104); else self._eng.setInsets(0, 0, 0, 0);
  };
  this._fit();
  if (window.ResizeObserver) { this._ro = new ResizeObserver(this._fit); this._ro.observe(par); }
  if (window.IntersectionObserver) {
    this._io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (self._eng) self._eng.setVisible(e.isIntersecting); }); });
    this._io.observe(el);
  }
  this._vis = function () { if (self._eng) self._eng.setVisible(!document.hidden); };
  document.addEventListener('visibilitychange', this._vis);
}
_teardown() {
  clearTimeout(this._bootT); clearTimeout(this._hpT); clearTimeout(this._spT); clearTimeout(this._cpT);
  if (this._ro) this._ro.disconnect(); if (this._io) this._io.disconnect();
  if (this._vis) document.removeEventListener('visibilitychange', this._vis);
  if (this._eng) { this._eng.dispose(); this._eng = null; }
}
componentWillUnmount() { this._teardown(); if (this._rootFn) this._rootFn(null); }
_setHP(key, val) { var kv = {}; kv[key] = val; this._setHPs(kv); }
_setHPs(kv) {                 // several settings in one state update: two calls in a row would read a stale state
  if (this._purpose() === 'loaded') return;   // a loaded model is inspected, never changed (D-205)
  var INT = { d: [3, 6], E: [1, 64], K: [1, 16], hf: [16, 512], hl: [0, 4], bins: [2, 32], M: [1, 10], draws: [10, 1000], bs: [16, 4096] };
  var opt = { lr: 1, b1: 1, wd: 1, bs: 1, margin: 1, mining: 1, ltype: 1, draws: 1, warm: 1 };   // change no drawing
  var hp = Object.assign(this._hp(), {}), redraw = false, any = false, self = this;
  Object.keys(kv).forEach(function (key) {
    var val = Number(kv[key]); if (!isFinite(val)) return;
    if (INT[key]) val = Math.min(INT[key][1], Math.max(INT[key][0], Math.round(val)));
    if (key === 'wm') val = Math.min(3.0, Math.max(1.05, val));
    hp[key] = val; any = true; if (!opt[key]) redraw = true;
  });
  if (!any) return;
  this.setState({ hp: hp });
  if (!redraw) return;
  clearTimeout(this._hpT);
  this._hpT = setTimeout(function () { if (self._eng) self._eng.setArch(self._arch(hp)); }, 140);
}
_go(path) { if (this._eng) this._eng.focus(path); else { var s = this.state || {}; this.setState({ focus: path, focusN: (s.focusN || 0) + 1 }); } }
_segs(text) {                // "h_{psi}" and "m^{k}" -> segments with sub / sup flags
  var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m;
  text = String(text); for (var _k = 0; _k < 4; _k++) { var _f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (_f === text) break; text = _f; }   // a mark inside a mark is flattened: q_{omega_{m}} -> q_{omega_m}
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex;
  }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false });
  return out;
}
_n(x) {                      // 2573088 -> "2.57 M"
  if (x >= 1e9) return (x / 1e9).toFixed(2) + ' G';
  if (x >= 1e6) return (x / 1e6).toFixed(x >= 1e8 ? 0 : (x >= 1e7 ? 1 : 2)) + ' M';
  if (x >= 1e4) return (x / 1e3).toFixed(0) + ' k';
  if (x >= 1e3) return (x / 1e3).toFixed(1) + ' k';
  return String(x);
}
_int(x) { return String(x).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
_w(v) { return Number(Math.pow(10, v).toPrecision(2)).toString(); }
_titleOf(path, A) {
  if (!A) return path;
  var base = path.split('/')[0], op = path.indexOf('/c') > 0 ? +path.split('/c')[1] : -1;
  var s = this.state || {}, ops = s.ops || [];
  if (op >= 0 && ops[op]) return ops[op].name;
  if (base === 'model') return 'The joint model';
  if (base === 'win') return 'The window x';
  if (base === 'enc') return 'The encoder h_{ψ}';
  if (base === 'stem') return 'The stem';
  if (base.indexOf('stage:') === 0) return 'Stage ' + (+base.slice(6) + 1);
  if (base.indexOf('block:') === 0) { var gi = +base.slice(6), si = 0, bi = 0, dep = 1;
    A.stages.forEach(function (st, i) { st.blocks.forEach(function (b, j) { if (b.gi === gi) { si = i; bi = j; dep = st.depth; } }); });
    return 'Block ' + (gi + 1) + ' · stage ' + (si + 1) + ', ' + (bi + 1) + ' of ' + dep; }
  if (base === 'head') return 'The head';
  if (base === 'emb') return 'The embedding z';
  if (base === 'flow') return 'The flow q_{ω}';
  if (base === 'base') return 'The noise u';
  if (base.indexOf('tr:') === 0) return 'Transform ' + base.slice(3);
  if (base === 'box') return 'Back to the box';
  if (base === 'post') return 'The posterior';
  if (base === 'loss:npe') return 'The NPE term';
  if (base === 'loss:dsn') return 'The encoder’s metric term';
  if (base === 'loss:rep') return 'The replicate term';
  return base;
}
_desc(path, A, hp) {
  // [what it is, what it is in this model, why it is there] -- drafts written from the code; checked against the
  // literature when the model builder's block is specified (D-195).
  var base = path.split('/')[0], s = this.state || {}, ops = s.ops || [], self = this, n = this._n.bind(this);
  var op = path.indexOf('/c') > 0 ? ops[+path.split('/c')[1]] : null, F = A.flow, H = A.head;
  var wmax = A.sw[A.sw.length - 1], lens = A.lengths.join(' → ');
  var OPS = {
    pad: ['Zeros added before a strided convolution.', 'Chosen so that the output length is the input length divided by the stride, rounded up; the main path and the shortcut end with the same length.', 'Without it the two paths of a block could not be added.'],
    conv: ['Each output step is a weighted sum of a few neighbouring input steps across all input channels; the weights are learned and shared along time.', 'No bias: the GroupNorm that follows has its own offset.', 'It detects a local temporal pattern wherever it occurs in the window.'],
    gconv: ['A convolution whose channels are split into groups, each convolved on its own.', 'Groups of ' + A.GW + ' channels (fewer when a stage is narrower).', 'Several narrow convolutions cost fewer weights than one wide one of the same total width.'],
    conv1: ['A convolution of width 1: at each step, a learned linear mix of the channels.', 'It changes or mixes channels without looking at neighbouring steps.', 'It lets the grouped convolution between the two work at the stage’s width.'],
    gn: ['The channels are split into groups; within each group the activations of one window are brought to zero mean and unit variance, then given a learned scale and offset.', 'About 16 channels per group, at most 32 groups.', 'It uses only the window itself, never the rest of the batch, so training and use behave the same.'],
    gn0: ['The same GroupNorm, but its learned scale starts at 0.', 'The last normalisation of the main path.', 'At the start the main path outputs zero, so the block passes its input through unchanged and the deep network begins as a shallow one.'],
    relu: ['Keeps positive values and sets negative ones to zero.', '', 'It is the non-linearity: without it the convolutions would collapse into a single linear filter.'],
    proj: ['The shortcut when the length or the width changes: a 1×1 convolution with the block’s stride, then GroupNorm.', '', 'The sum needs both paths with the same shape.'],
    id: ['The shortcut when nothing changes: the input itself.', 'No parameters.', 'The gradient reaches earlier layers directly through the sum.'],
    add: ['The main path and the shortcut are summed step by step.', '', 'A block only has to learn a correction to its input.'],
    drop: ['During training a random share of the activations is set to zero; switched off in use.', hp.drop > 0 ? 'p = ' + hp.drop.toFixed(2) + '.' : 'p = 0: the layer is an identity.', 'It discourages the network from relying on any single feature.'],
    pool: ['Each channel is reduced to one number per statistic along time: its mean, and optionally its maximum and standard deviation.', H.ops.join(', ') + ' of ' + (H.fus ? 'every stage' : 'the last stage') + '.', 'The mean says how much of a pattern there is, the maximum whether it ever occurs strongly, the standard deviation how unevenly.'],
    ln: ['The pooled numbers of one stage are brought to zero mean and unit variance, with a learned scale and offset.', 'One per stage, only when the head reads every stage.', 'It balances stages of different widths, so the wide late stages do not drown the fine early ones.'],
    cat: ['The pooled numbers put side by side in one vector.', H.hin + ' numbers.', ''],
    lin: ['A learned linear map with an offset and no non-linearity after it.', H.hin + ' → ' + H.E + ' numbers.', 'It decides which combinations of features form the embedding.'],
    l2: ['The embedding is divided by its length.', 'Every z lies on the unit sphere.', 'Distances between embeddings then depend on direction only, which the encoder’s own loss compares.'],
    order: ['The order in which this transform reads the parameters.', 'Reversed from one transform to the next.', 'Every parameter comes to depend on every other across the chain.'],
    mlp: ['A small fully connected network with masked weights: the conditioner.', 'Inputs: the parameters earlier in this transform’s order and the ' + F.E + ' numbers of z; ' + F.hlEff + ' hidden layer' + (F.hlEff > 1 ? 's' : '') + ' of ' + F.hf + '.', 'The mask makes the spline of a parameter depend only on the parameters before it, never on itself or later ones.'],
    sp: ['The numbers that define each spline: the widths and heights of its bins and the slopes at the knots between them.', F.bins + ' widths, ' + F.bins + ' heights and ' + (F.bins - 1) + ' slopes per parameter.', ''],
    rqs: ['A smooth, strictly increasing curve made of ' + F.bins + ' pieces, each a ratio of two quadratics (Durkan et al. 2019).', 'It acts on [−5, 5]; outside, values pass unchanged.', 'It can bend a distribution into almost any shape while staying exactly invertible.']
  };
  if (op) { var t = OPS[op.op] || ['', '', '']; return { what: t[0], here: [op.sub, t[1]].filter(Boolean).join('. '), why: t[2],
    nums: [['Shape', op.sub], ['Parameters', op.params == null ? '–' : this._int(op.params)]] }; }
  var blockOf = function (gi) { var r = null; A.stages.forEach(function (st, i) { st.blocks.forEach(function (b, j) { if (b.gi === gi) r = { b: b, s: i, j: j, st: st }; }); }); return r; };
  if (base === 'model') return {
    what: 'Two networks trained together. The encoder h_{ψ} turns a window x of activity into an embedding z on the unit sphere; the flow q_{ω} turns z into a distribution over the simulator’s parameters θ.',
    here: A.W + ' bins → ' + H.E + ' numbers → a distribution over ' + A.D + ' parameters. ' + A.M + ' member' + (A.M > 1 ? 's' : '') + ', trained from different seeds, averaged with equal weight.',
    why: 'Trained jointly, the encoder learns the summary the flow needs instead of one fixed in advance.',
    nums: [['Encoder ψ', this._int(A.enc)], ['Flow ω', this._int(F.params)], ['Per member', this._int(A.total)], ['All ' + A.M + ' members', this._int(A.totalM)], ['Window', A.W + ' bins'], ['Embedding', H.E + ' numbers'], ['Parameters θ', String(A.D)]] };
  if (base === 'win') return { what: 'The input: one window of the pooled activity of a subregion, in spikes per bin per electrode.', here: A.W + ' bins. The trace drawn is illustrative: four network bursts on a baseline.', why: 'A window of fixed length lets one network read any recording cut the same way.', nums: [['Length', A.W + ' bins'], ['Channels', '1']] };
  if (base === 'enc') return { what: 'A 1-D convolutional network: a stem, residual blocks in stages whose widths follow RegNet’s quantised rule, GroupNorm throughout, and a head.', here: A.nb + ' blocks in ' + A.stages.length + ' stages, ' + A.W0 + ' to ' + wmax + ' channels; length ' + lens + '.', why: 'Each stage halves the length and widens the channels: early stages see fine timing, late stages the whole window.',
    nums: [['Blocks', A.nb + ' = 2^{' + hp.d + '}'], ['Stage widths', A.sw.join(', ')], ['Blocks per stage', A.sd.join(', ')], ['Length', lens], ['Receptive field', this._int(A.rf) + ' bins'], ['Parameters', this._int(A.enc)]] };
  if (base === 'stem') return { what: 'The first layer: one strided convolution that turns the trace into feature channels and shortens it, then GroupNorm and ReLU.', here: '1 → ' + A.W0 + ' channels, kernel 5, stride 4: ' + A.W + ' → ' + A.stem.Lout + ' steps.', why: 'The body then works on a shorter, richer signal, which costs less than convolving the raw trace many times.', nums: [['Channels', '1 → ' + A.W0], ['Length', A.W + ' → ' + A.stem.Lout], ['GroupNorm groups', String(A.stem.G)], ['Parameters', this._int(A.stem.params)]] };
  if (base.indexOf('stage:') === 0) { var st = A.stages[+base.slice(6)]; if (!st) return { what: '', here: '', why: '', nums: [] };
    return { what: 'Consecutive blocks of the same width. The first halves the length (stride 2) and has a projection shortcut; the others keep length and width.', here: st.depth + ' block' + (st.depth > 1 ? 's' : '') + ' of ' + st.width + ' channels; length ' + st.Lin + ' → ' + st.Lout + '.', why: 'Block j gets width w_{j} = w_{0} m^{k_{j}}, with k_{j} the rounded log(j + 1) / log m: the number of stages follows from the depth and the multiplier m.',
      nums: [['Width', st.width + ' channels'], ['Blocks', String(st.depth)], ['Length', st.Lin + ' → ' + st.Lout], ['GroupNorm groups', String(st.G)], ['Receptive field after', this._int(st.rf) + ' bins'], ['Parameters', this._int(st.params)]] }; }
  if (base.indexOf('block:') === 0) { var bo = blockOf(+base.slice(6)); if (!bo) return { what: '', here: '', why: '', nums: [] }; var b = bo.b;
    var nums = [['Channels', b.cin + ' → ' + b.cout], ['Length', b.Lin + ' → ' + b.Lout], ['Stride', String(b.s)], ['Shortcut', b.proj ? '1×1 convolution + GroupNorm' : 'identity'], ['GroupNorm groups', String(b.G)]];
    if (hp.fam === 1) nums.push(['Convolution groups', b.groups + ' of ' + b.gwidth]);
    nums.push(['Parameters', this._int(b.params)]);
    return { what: hp.fam === 0 ? 'A ResNet block: two 3-wide convolutions, each followed by GroupNorm, with a ReLU between; the result is added to the shortcut, then a ReLU and dropout.' : 'A ResNeXt block: a 1×1 convolution, a grouped 3-wide convolution and a 1×1 convolution, each followed by GroupNorm (ReLU after the first two); then the sum with the shortcut, a ReLU and dropout.',
      here: b.cin + ' → ' + b.cout + ' channels, ' + b.Lin + ' → ' + b.Lout + ' steps' + (b.s > 1 ? ', stride 2' : '') + '. Open its operations below or in the drawing.', why: 'A block only has to learn a correction to its input; its last GroupNorm starts at scale 0, so each block begins as the identity.', nums: nums }; }
  if (base === 'head') return { what: 'Turns feature maps into the embedding: each channel is pooled over time, the pooled numbers are concatenated and mixed by one linear layer, then normalised to length 1.', here: H.ops.join(', ') + ' of ' + (H.fus ? 'every stage, each with its LayerNorm' : 'the last stage') + ': ' + H.hin + ' → ' + H.E + ' numbers.', why: 'Pooling over time makes z independent of where in the window a pattern occurs.', nums: [['Reads', H.fus ? 'every stage' : 'the last stage'], ['Statistics', H.ops.join(', ')], ['Into the linear layer', String(H.hin)], ['Embedding', String(H.E)], ['Parameters', this._int(H.params)]] };
  if (base === 'emb') return { what: 'The encoder’s output z = h_{ψ}(x): ' + H.E + ' numbers of length 1, a point on the unit sphere of ℝ^{' + H.E + '} (drawn in 3-D).', here: 'E = ' + H.E + '. The flow reads z as its context in every transform.', why: 'On the sphere, distances depend on direction only, which is what the encoder’s metric loss (cosine distance) compares.', nums: [['Size', String(H.E)], ['Norm', '1']] };
  if (base === 'flow') return { what: 'A neural spline flow (zuko’s NSF, built by sbi): invertible transforms between standard normal noise and the parameters, each conditioned on z. Drawn in the direction of sampling; the density is computed the other way.', here: F.K + ' transforms; conditioners of ' + F.hlEff + ' hidden layer' + (F.hlEff > 1 ? 's' : '') + ' of ' + F.hf + '; splines of ' + F.bins + ' bins.', why: 'Each transform is invertible with a cheap change of volume, so one network both evaluates the density of any θ and draws samples.',
    nums: [['Transforms', String(F.K)], ['Hidden layers', F.hlEff + (hp.hl > 0 ? '' : ' (sbi default)')], ['Hidden features', String(F.hf)], ['Bins', String(F.bins)], ['Per transform', this._int(F.per)], ['Parameters', this._int(F.params)]] };
  if (base === 'base') return { what: 'The flow’s base distribution: standard normal noise.', here: 'u ~ N(0, I_{' + A.D + '}); two of the ' + A.D + ' dimensions are drawn.', why: 'Easy to sample and to evaluate; the transforms carry all the shape.', nums: [['Dimensions', String(A.D)]] };
  if (base.indexOf('tr:') === 0) { var k = +base.slice(3);
    return { what: 'A masked autoregressive transform: each parameter passes through its own monotonic rational-quadratic spline, shaped by a conditioner that sees the parameters before it in this transform’s order, and z.', here: (k % 2 === 1 ? 'Order θ_{1} … θ_{' + A.D + '}' : 'Order reversed, θ_{' + A.D + '} … θ_{1}') + '; conditioner ' + F.inMLP + ' → ' + F.hlEff + ' × ' + F.hf + ' → ' + F.out + '.', why: 'Reading only earlier parameters makes the Jacobian triangular: its determinant is the product of the splines’ slopes.',
      nums: [['Order', k % 2 === 1 ? 'as given' : 'reversed'], ['Conditioner in', String(F.inMLP)], ['Hidden', F.hlEff + ' × ' + F.hf], ['Out', F.out + ' = ' + A.D + ' × ' + (3 * F.bins - 1)], ['Parameters', this._int(F.per)]] }; }
  if (base === 'box') return { what: 'sbi trains the flow on an unbounded copy of the parameters (z_score_theta = "transform_to_unconstrained"); samples come back into the prior’s box through a logistic map.', here: 'θ = a + (b − a) σ(y) per parameter; the unit box is drawn.', why: 'The flow then never puts mass outside the prior’s support.', nums: [['Map', 'logistic, per parameter']] };
  if (base === 'post') return { what: 'The distribution of the parameters given the window; with an ensemble, the equal-weight mixture of the members’ posteriors.', here: A.M + ' member' + (A.M > 1 ? 's' : '') + '; ' + A.D + ' parameters, three drawn with the marginals of θ_{1} and θ_{2}. The cloud is illustrative.', why: 'Members trained from different seeds disagree where the data leave a parameter uncertain; the mixture keeps that spread.', nums: [['Members', String(A.M)], ['Weights', 'equal, 1/' + A.M]] };
  if (base === 'loss:npe') return { what: '−log q_{ω}(θ | h_{ψ}(x)) on simulated pairs (θ, x): the flow learns to put density where the simulator’s parameters are.', here: 'Weight 1, averaged over a batch of simulations.', why: 'Its gradient reaches both ω and ψ: the encoder learns what the flow needs.', nums: [['Weight', '1'], ['Gradient to', 'ω and ψ']] };
  if (base === 'loss:dsn') return { what: 'λ_{dsn} ℓ_{DSN}: a metric loss on the sphere with cosine distance — windows that belong together closer than windows that do not, by a margin.', here: hp.dsnOn ? 'λ_{dsn} = ' + this._w(hp.lamDsn) + ', margin ' + hp.margin.toFixed(2) + '.' : 'Switched off.', why: 'It shapes z with labels; only ψ receives its gradient.', nums: [['Weight', hp.dsnOn ? this._w(hp.lamDsn) : 'off'], ['Gradient to', 'ψ']] };
  if (base === 'loss:rep') return { what: 'λ_{rep} L_{rep}: posteriors of replicate windows should agree; computed from reparameterised posterior draws.', here: hp.repOn ? 'λ_{rep} = ' + this._w(hp.lamRep) + '; ' + hp.draws + ' draws; warm-up over ' + Math.round(hp.warm * 100) + ' % of training.' : 'Switched off.', why: 'With a stop-gradient on ω, agreement can only improve by moving z (ψ), not by flattening the flow.', nums: [['Weight', hp.repOn ? this._w(hp.lamRep) : 'off'], ['Gradient to', 'ψ only']] };
  return { what: '', here: '', why: '', nums: [] };
}
_pickPal(p) { this.setState({ pal: p }); if (this._eng) this._eng.setPalette(p); }
_view() { var s = this.state || {}; return s.view || { loss: false, range: false, ghosts: true, labels: true }; }
// ---------------------------------------------------------------- the tutorials (D-202, wave 2): shared/tour_rt.js and
// tours/builder.tours.json; state key tour = null | { id, i, at }, at = what the frame was when the step began, so a step's
// predicate asks whether the user did the step since then (never true before it is done)
_tr() {
/*TOUR_RT*/
  return { tourList: tourList, tourFind: tourFind, tourStep: tourStep, tourView: tourView, tourNext: tourNext, tourPrev: tourPrev };
}
_tours() {                   // the tours, the arms' names filled in from names.json (@A1@ -> its display name)
  if (this._TT) return this._TT;
  var A = this._names().arms, fill = function (v) {
    if (typeof v === 'string') return v.replace(/@(A\d+)@/g, function (m, a) { return A[a] || a; });
    if (Array.isArray(v)) return v.map(fill);
    if (v && typeof v === 'object') { var o = {}; Object.keys(v).forEach(function (k) { o[k] = fill(v[k]); }); return o; }
    return v; };
  this._TT = fill(/*TOURS*/);
  return this._TT;
}
_tourSnap() {
  var s = this.state || {};
  return { focus: s.focus || 'model', focusN: s.focusN || 0, playN: s.playN || 0, view: Object.assign({}, this._view()), hp: this._hp(),
           layer: this._layer(), lyN: s.lyN || 0, tabN: s.tabN || 0, presetN: s.presetN || 0, paramN: s.paramN || 0, copyN: s.copyN || 0,
           purN: s.purN || 0, pal: this._pal(), sp: JSON.parse(JSON.stringify(this._sp())) };
}
_tourAx(sp, k) { return sp.ax[k] || {}; }
_tourOk() {                  // the steps' predicates: (state, the snapshot at the step's start) -> done?
  var self = this, deep = function () { var L = self._layer(); return L === 'expert' || L === 'author'; };
  var mode = function (s) { return s.mode || 'model'; }, J = JSON.stringify;
  var hpCh = function (k) { return function (s, at) { return self._hp()[k] !== at.hp[k]; }; };
  var axCh = function (k) { return function (s, at) { return J(self._tourAx(self._sp(), k)) !== J(self._tourAx(at.sp, k)); }; };
  var view = function (k) { return function (s, at) { return self._view()[k] !== at.view[k]; }; };
  var lay = function (L) { return function (s, at) { return self._layer() === L && (s.lyN || 0) > at.lyN; }; };
  return {
    spaceSetup: function (s, at) { return mode(s) === 'space' && deep() && self._purpose() === 'setup' && (s.tabN || 0) > at.tabN; },
    spaceOpen: function (s, at) { return mode(s) === 'space' && self._purpose() === 'setup' && (s.tabN || 0) > at.tabN; },
    modelOpen: function (s, at) { return mode(s) === 'model' && self._purpose() === 'setup' && (s.tabN || 0) > at.tabN; },
    partOpen: function (s, at) { return (s.focusN || 0) > at.focusN && !!s.focus && s.focus !== 'model' && s.focus.indexOf('/c') < 0; },
    opOpen: function (s, at) { return (s.focusN || 0) > at.focusN && !!s.focus && s.focus.indexOf('/c') > 0; },
    upDone: function (s, at) { return (s.focusN || 0) > at.focusN && !!s.focus && s.focus.indexOf('/c') < 0; },
    played: function (s, at) { return (s.playN || 0) > at.playN; },
    viewLoss: view('loss'), viewRange: view('range'), viewGhosts: view('ghosts'), viewLabels: view('labels'),
    depthCh: hpCh('d'), transformsCh: hpCh('K'), membersCh: hpCh('M'), lamRepCh: hpCh('lamRep'), lrCh: hpCh('lr'),
    layerGuided: lay('guided'), layerStandard: lay('standard'), layerExpert: lay('expert'), layerAuthor: lay('author'),
    paramEmb: function (s, at) { return s.param === 'embedding_size' && (s.paramN || 0) > at.paramN; },
    paramClosed: function (s, at) { return !s.param && (s.paramN || 0) > at.paramN; },
    presetSynth: function (s, at) { return self._sp().preset === 'synth' && (s.presetN || 0) > at.presetN; },
    searchesCh: function (s, at) { return J(self._sp().searches) !== J(at.sp.searches); },
    anchorsCh: function (s, at) { return J(self._sp().shape) !== J(at.sp.shape); },
    dropHeld: function (s, at) { return self._tourAx(self._sp(), 'dropout').mode === 'hold' && axCh('dropout')(s, at); },
    dropSearched: function (s, at) { return self._tourAx(self._sp(), 'dropout').mode === 'search' && axCh('dropout')(s, at); },
    marginCh: axCh('margin'),
    marginFixed: function (s, at) { var D = self._spDerived(self._sp());
      return axCh('margin')(s, at) && !D.probs.some(function (p) { return p.axis === 'margin'; }); },
    mapPicked: function (s, at) { var h = self._hp(); return h.d !== at.hp.d || h.wm !== at.hp.wm; },
    gpCh: function (s, at) { return J(self._sp().gp) !== J(at.sp.gp); },
    copied: function (s, at) { return (s.copyN || 0) > at.copyN; },
    palCh: function (s, at) { return self._pal() !== at.pal; },
    loadedOn: function (s, at) { return self._purpose() === 'loaded' && (s.purN || 0) > at.purN; },
    setupOn: function (s, at) { return self._purpose() === 'setup' && (s.purN || 0) > at.purN; }
  };
}
_tourDo() {                  // "Do it for me": each performs its step as the user would, through the frame's own handlers
  var self = this, V = function () { return self.renderVals(); };
  var openSec = function (k) { var s = self.state || {}, o = Object.assign({ enc: true, flow: true, ens: true, loss: false, opt: false }, s.open || {}); o[k] = true; self.setState({ open: o }); };
  var spEdit = function (fn, rebuild) { var n = JSON.parse(JSON.stringify(self._sp())); fn(n); self._setSp(n, rebuild); };
  var sugg = function (key, kind) { var sp = self._sp(), D = self._spDerived(sp), S = D.S;
    var g = self._spSugg(S.BY[key], sp, D).filter(function (x) { return x.kind === kind; })[0]; if (g) g.apply(); };
  var setupSpace = function (needDeep) { var s = self.state || {}, L = self._layer(), deep = L === 'expert' || L === 'author';
    var v = Object.assign({}, self._view(), { range: true }), up = { mode: 'space', view: v, purpose: 'setup', tabN: (s.tabN || 0) + 1 };
    if (needDeep && !deep) { up.layer = 'expert'; up.lyN = (s.lyN || 0) + 1; }
    self.setState(up); if (self._eng) { self._eng.setView(v); self._syncSpace(self._sp(), false); } };
  return {
    spaceSetup: function () { setupSpace(true); },
    spaceOpen: function () { setupSpace(false); },
    modelOpen: function () { var s = self.state || {}; self.setState({ mode: 'model', purpose: 'setup', tabN: (s.tabN || 0) + 1 }); if (self._eng) self._syncSpace(self._sp(), false); },
    partOpen: function () { self._go('enc'); },
    opOpen: function () { self._go('block:0/c1'); },
    upDone: function () { V().up(); },
    played: function () { if (self._eng && !(self.state || {}).playing) self._eng.play(); },
    viewLoss: function () { V().tLoss(); }, viewRange: function () { V().tRange(); }, viewGhosts: function () { V().tGhosts(); }, viewLabels: function () { V().tLabels(); },
    depthCh: function () { openSec('enc'); self._setHP('d', self._hp().d === 4 ? 5 : 4); },
    transformsCh: function () { openSec('flow'); self._setHP('K', self._hp().K === 8 ? 6 : 8); },
    membersCh: function () { openSec('ens'); self._setHP('M', self._hp().M === 3 ? 5 : 3); },
    lamRepCh: function () { openSec('loss'); self._setHP('lamRep', self._hp().lamRep === -1 ? -2 : -1); },
    lrCh: function () { openSec('opt'); self._setHP('lr', self._hp().lr === -3 ? -3.5 : -3); },
    layerGuided: function () { V().layers[0].pick(); }, layerStandard: function () { V().layers[1].pick(); },
    layerExpert: function () { V().layers[2].pick(); }, layerAuthor: function () { V().layers[3].pick(); },
    paramEmb: function () { openSec('enc'); var s = self.state || {}; self.setState({ param: 'embedding_size', paramN: (s.paramN || 0) + 1 }); },
    paramClosed: function () { V().exClose(); },
    presetSynth: function () { self._pickPreset('synth'); },
    searchesCh: function () { var c = V().spCamps.filter(function (q) { return q.label === self._names().campaigns['S-A5-only'].label; })[0]; if (c) c.pick(); },
    anchorsCh: function () { spEdit(function (x) { x.shape.p = x.shape.p === 12 ? 10 : 12; }, false); },
    dropHeld: function () { spEdit(function (x) { x.open = Object.assign({}, x.open, { encoder: true }); var y = x.ax.dropout; y.mode = 'hold'; if (y.value === undefined || y.value === null) y.value = 0; }, false); },
    dropSearched: function () { sugg('dropout', 'Code'); },
    marginCh: function () { spEdit(function (x) { x.open = Object.assign({}, x.open, { dsn_loss: true }); x.ax.margin.mode = 'search'; x.ax.margin.lo = 0.3; x.ax.margin.hi = 0.6; }, false); },
    marginFixed: function () { sugg('margin', 'Fix'); },
    mapPicked: function () { var h = self._hp(); self._setHPs({ d: h.d === 5 ? 4 : 5, wm: 2.5 }); },
    gpCh: function () { V().gpSugg(); },
    copied: function () { self._copyCfg(); },
    palCh: function () { var P = ['forest', 'teal', 'rose', 'olive']; self._pickPal(P[(P.indexOf(self._pal()) + 1) % 4]); },
    loadedOn: function () { V().purposes[1].pick(); },
    setupOn: function () { V().purposes[0].pick(); }
  };
}
_tourVals(segs) {
  var self = this, s = this.state || {}, T = this._tours(), R = this._tr(), st = s.tour || null;
  var step = st ? R.tourStep(T, st) : null, OK = this._tourOk();
  var ok = step && step.expect ? !!(OK[step.expect] && OK[step.expect](s, st.at || this._tourSnap())) : true;
  var tv = R.tourView(T, st, this._layer(), ok), ring = s.ring && st ? s.ring : null, card = s.card || { x: 362, y: 96 };
  var go = function (next) { var t = next(T, s.tour); self.setState({ tour: t ? Object.assign(t, { at: self._tourSnap() }) : null, ring: null }); };
  return {
    tourMenuOn: !!s.tourMenu, tourMenu: function () { self.setState({ tourMenu: !(self.state || {}).tourMenu }); },
    tourItems: R.tourList(T).map(function (t) { return Object.assign({}, t, { pick: function () {
      self.setState({ tour: { id: t.id, i: 0, at: self._tourSnap() }, tourMenu: false, ring: null }); } }); }),
    tourData: T.data, tourOn: tv.on, tvTitle: tv.title, tvStepTitle: tv.stepTitle, tvTextS: segs(tv.text), tvCount: tv.count,
    tvHasAction: tv.hasAction, tvWaiting: tv.waiting, tvCanNext: tv.canNext, tvNotFirst: !tv.isFirst, tvLast: tv.isLast, tvTarget: tv.target,
    tvNextLabel: tv.isLast ? 'Finish' : 'Next', tvNextOp: tv.canNext ? '1' : '0.45',
    tvDo: function () { var f = step && step.action && self._tourDo()[step.action]; if (f) f(); },
    tvNext: function () { if (!tv.canNext) return; go(R.tourNext); },
    tvBack: function () { if (s.tour) go(R.tourPrev); },
    tvEnd: function () { self.setState({ tour: null, ring: null }); },
    ringOn: !!ring, ringX: ring ? ring.x : 0, ringY: ring ? ring.y : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0,
    cardX: card.x, cardY: card.y, setRoot: this._rootCb(), setCard: this._cardCb()
  };
}
_rootCb() {                  // the frame's root: the ring and the card are placed in its coordinates
  var self = this;
  if (!this._rootFn) this._rootFn = function (el) {
    if (self._rootEl && self._onTourResize) { window.removeEventListener('resize', self._onTourResize); self._rootEl.removeEventListener('scroll', self._onTourResize, true); }
    self._rootEl = el || null;
    if (el && typeof window !== 'undefined' && window.addEventListener) {
      self._onTourResize = function () { self._tourMeasure(); };
      window.addEventListener('resize', self._onTourResize); el.addEventListener('scroll', self._onTourResize, true);
    }
  };
  return this._rootFn;
}
_cardCb() { var self = this; if (!this._cardFn) this._cardFn = function (el) { self._cardEl = el || null; }; return this._cardFn; }
componentDidUpdate() { this._tourMeasure(); }
_cardPlace(t, c, v) {
  // where the coach card goes (viewport coordinates): the first corner of the visible frame v whose card rectangle does
  // not meet the target t (both padded by 10 px); else the one that covers least of it
  var m = 14, cands = [[v.r - c.w - m, v.b - c.h - m], [v.l + m, v.b - c.h - m], [v.r - c.w - m, v.t + m + 72], [v.l + m, v.t + m + 72],
    [(v.l + v.r - c.w) / 2, v.b - c.h - m], [(v.l + v.r - c.w) / 2, v.t + m + 72]], best = null, bestA = Infinity;
  for (var i = 0; i < cands.length; i++) {
    var x = cands[i][0], y = cands[i][1];
    var ox = Math.max(0, Math.min(x + c.w, t.right + 10) - Math.max(x, t.left - 10)), oy = Math.max(0, Math.min(y + c.h, t.bottom + 10) - Math.max(y, t.top - 10));
    if (ox * oy === 0) return { x: x, y: y };
    if (ox * oy < bestA) { bestA = ox * oy; best = { x: x, y: y }; }
  }
  return best;
}
_tourMeasure() {             // the ring round the step's target and the card's place, from the rendered DOM; state only if changed
  var s = this.state || {}, root = this._rootEl;
  if (!s.tour || !root || !root.querySelector || typeof window === 'undefined') { if (s.ring) this.setState({ ring: null }); return; }
  var step = this._tr().tourStep(this._tours(), s.tour), el = step && root.querySelector('[data-tour="' + step.target + '"]');
  if (!el) { if (s.ring) this.setState({ ring: null }); return; }
  var key = s.tour.id + '/' + s.tour.i;
  if (this._scrolledKey !== key) { this._scrolledKey = key; if (el.scrollIntoView) el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
  var r = el.getBoundingClientRect(), R = root.getBoundingClientRect(), cr = this._cardEl ? this._cardEl.getBoundingClientRect() : { width: 340, height: 230 };
  var vw = window.innerWidth || R.right, vh = window.innerHeight || R.bottom;
  var v = { l: Math.max(0, R.left), t: Math.max(0, R.top), r: Math.min(vw, R.right), b: Math.min(vh, R.bottom) };
  var pos = this._cardPlace(r, { w: cr.width, h: cr.height }, v);
  var ring = { x: Math.round(r.left - R.left - 5), y: Math.round(r.top - R.top - 5), w: Math.round(r.width + 10), h: Math.round(r.height + 10) };
  var card = { x: Math.round(pos.x - R.left), y: Math.round(pos.y - R.top) }, o = s.ring, oc = s.card || {};
  if (!o || o.x !== ring.x || o.y !== ring.y || o.w !== ring.w || o.h !== ring.h || oc.x !== card.x || oc.y !== card.y) this.setState({ ring: ring, card: card });
}
_controls(hp) {
  var self = this, P = this._pal(), dark = P === 'rose' || P === 'olive';
  function seg(key, name, opts, note) {
    return { isSeg: true, isRange: false, id: 'c-' + key, name: name, note: note || '', shown: '',
      opts: opts.map(function (o) { var on = hp[key] === o[0]; return { label: o[1], on: on,
        bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--hair2)',
        pick: function () { self._setHP(key, o[0]); } }; }) };
  }
  function rng(key, name, min, max, step, band, shown, note) {
    var b0 = band ? (band[0] - min) / (max - min) * 100 : 0, b1 = band ? (band[1] - min) / (max - min) * 100 : 0;
    return { isSeg: false, isRange: true, id: 'c-' + key, name: name, min: min, max: max, step: step, v: hp[key],
      shown: shown, note: note || '', bandL: b0.toFixed(2), bandW: (b1 - b0).toFixed(2), bandOn: !!band,
      set: function (e) { self._setHP(key, Number(e.target.value)); } };
  }
  var lam = function (v) { return self._w(v); };
  return [
    { key: 'enc', title: 'Encoder · DSN', sub: 'h_{ψ}', items: [
      seg('d', 'Depth: blocks = 2^{d}', [[3, '8'], [4, '16'], [5, '32'], [6, '64']], 'Search: 3 to 6.'),
      rng('wm', 'Width multiplier m', 1.5, 3.0, 0.05, [1.5, 3.0], hp.wm.toFixed(2), 'Widths grow by m from stage to stage.'),
      seg('fam', 'Block family', [[0, 'ResNet'], [1, 'ResNeXt']], 'Search: both.'),
      rng('E', 'Embedding size E', 4, 32, 1, [8, 16], String(hp.E), 'Search: 8 to 16.'),
      seg('fus', 'The head reads', [[0, 'last stage'], [1, 'every stage']], 'Search: both.'),
      seg('pool', 'Pooling over time', [[0, 'mean'], [1, 'mean, max, std']], 'Pinned to mean, max, std by every campaign unless the space frees it.'),
      rng('drop', 'Dropout', 0, 0.5, 0.01, [0, 0.3], hp.drop.toFixed(2), 'Search: 0 to 0.3.') ] },
    { key: 'flow', title: 'Flow · NPE', sub: 'q_{ω}', items: [
      rng('K', 'Transforms', 1, 16, 1, [4, 12], String(hp.K), 'Search: 4 to 12.'),
      rng('hf', 'Hidden features', 32, 512, 16, [64, 256], String(hp.hf), 'Search: 64 to 256.'),
      seg('hl', 'Hidden layers', [[0, 'sbi default'], [1, '1'], [2, '2'], [3, '3'], [4, '4']], 'Not searched. sbi’s default gives each conditioner as many layers as there are transforms.'),
      rng('bins', 'Spline bins', 4, 16, 1, null, String(hp.bins), 'Fixed at 10 by the code; not searched.') ] },
    { key: 'ens', title: 'Ensemble', sub: '', items: [
      rng('M', 'Members', 1, 10, 1, null, String(hp.M), 'Trained from different seeds; equal weights.') ] },
    { key: 'loss', title: 'Training objective', sub: '', items: [
      seg('dsnOn', 'Encoder’s metric term', [[1, 'on'], [0, 'off']], ''),
      rng('lamDsn', 'λ_{dsn} (log_{10})', -3, 1, 0.1, [-3, 1], lam(hp.lamDsn), 'Search: 0.001 to 10.'),
      rng('margin', 'Margin', 0.1, 1.0, 0.01, [0.1, 1.0], hp.margin.toFixed(2), ''),
      seg('mining', 'Mining', [[0, 'hard'], [1, 'easy positive'], [2, 'easy pos., semi-hard neg.']], ''),
      seg('repOn', 'Replicate term', [[1, 'on'], [0, 'off']], ''),
      rng('lamRep', 'λ_{rep} (log_{10})', -3, 1, 0.1, [-3, 1], lam(hp.lamRep), 'Search: 0.001 to 10.'),
      rng('draws', 'Posterior draws', 100, 400, 10, [100, 400], String(hp.draws), ''),
      rng('warm', 'Warm-up (share of training)', 0, 0.5, 0.01, [0, 0.5], hp.warm.toFixed(2), '') ] },
    { key: 'opt', title: 'Optimiser', sub: '', items: [
      rng('lr', 'Learning rate (log_{10})', -4, -2.7, 0.05, [-4, -2.7], lam(hp.lr), 'Search: 1e-4 to 2e-3.'),
      rng('b1', '1 − β_{1} (log_{10})', -2, -1, 0.05, [-2, -1], lam(hp.b1), 'Search: 0.01 to 0.1.'),
      rng('wd', 'Weight decay (log_{10})', -5, -2, 0.1, [-5, -2], lam(hp.wd), 'Search: 1e-5 to 1e-2.'),
      seg('bs', 'Batch size (NPE)', [[256, '256'], [512, '512'], [1024, '1024']], 'Search: all three.') ] }
  ];
}
/*SPACEMETHODS*/
renderVals() {
  var self = this, s = this.state || {}, hp = this._hp(), A = this._arch(hp), pal = this._pal();
  var mode = s.mode || 'model';   // the space's values are computed only while its tab is open (they cost a few hundred architectures)
  var layer = this._layer(), deep = layer === 'expert' || layer === 'author';
  var purpose = this._purpose(), setup = purpose === 'setup';
  var spKey = mode === 'space' ? JSON.stringify([s.sp || null, s.hp || null, pal, !!s.copied, !!s.copyFail, layer, purpose]) : 'model';
  if (this._spKey !== spKey) { this._spKey = spKey; this._spV = mode === 'space' ? this._spVals() : {}; }
  var SV = this._spV;
  if (!this._refCb) this._refCb = function (el) { if (el) self._boot(el); else self._teardown(); };
  var path = s.focus || 'model', base = path.split('/')[0], open = s.open || { enc: true, flow: true, ens: true, loss: false, opt: false };
  var view = s.view || { loss: false, range: false, ghosts: true, labels: true };
  var setView = function (k) { return function () { var v = Object.assign({}, view); v[k] = !v[k]; self.setState({ view: v });
    if (self._eng) self._eng.setView(v); }; };
  var D = this._desc(path, A, hp), title = this._titleOf(path, A);
  var segs = this._segs.bind(this);
  // the controls' explanation ids (shared/explain_ids.json)
  var CID = { d: 'depth_exponent', wm: 'width_multiplier', fam: 'block_family', E: 'embedding_size', fus: 'head_fusion', pool: 'head_pool_ops',
    drop: 'dropout', K: 'num_transforms', hf: 'hidden_features', hl: 'conditioner_hidden_layers', bins: 'num_bins', M: 'members',
    dsnOn: 'dsn_on', lamDsn: 'log10_lambda_dsn', margin: 'margin', mining: 'mining_strategy', ltype: 'loss_type', repOn: 'rep_on',
    lamRep: 'log10_lambda_rep', draws: 'n_posterior_draws', warm: 'warmup_frac_rep', lr: 'lr', b1: 'one_minus_beta1', wd: 'weight_decay', bs: 'batch_size_npe' };
  // which sections can be edited: standard edits the encoder, the flow and the ensemble; guided edits nothing
  var EDIT = { guided: {}, standard: { enc: 1, flow: 1, ens: 1 } };   // and nothing at all for a loaded model (D-205)
  var sections = this._controls(hp).map(function (sec) {
    var isOpen = open[sec.key] !== false && open[sec.key] !== undefined ? open[sec.key] : false;
    var ed = setup && (deep || !!(EDIT[layer] || {})[sec.key]);
    return { title: sec.title, tour: 'sec-' + sec.key, subS: segs(sec.sub), open: isOpen, chev: isOpen ? 'rotate(90deg)' : 'rotate(0deg)',
      toggle: function () { var o = Object.assign({}, open); o[sec.key] = !isOpen; self.setState({ open: o }); },
      items: sec.items.map(function (c) { var key = c.id.slice(2), sel = c.isSeg ? c.opts.filter(function (o) { return o.on; })[0] : null;
        var gt = layer === 'guided' || !setup ? self._explain(CID[key], 'guided').sections[0].text : '';
        return Object.assign({}, c, self._exB(CID[key], c.name), { nameS: segs(c.name), hasNote: !!c.note, edit: ed,
        editRange: c.isRange && ed, editSeg: c.isSeg && ed, shownAll: c.isSeg ? (ed ? '' : (sel ? sel.label : '')) : c.shown,
        hasGt: !!gt, gtS: segs(gt), plain: c.name.replace(/[_^]\{([^}]*)\}/g, '$1') }); }) };
  });
  // breadcrumbs
  var trail = [], p = path, guard = 0, parentOf = function (q) {
    if (q.indexOf('/c') > 0) return q.split('/')[0];
    if (q.indexOf('block:') === 0) { var gi = +q.slice(6), si = 0; A.stages.forEach(function (st, i) { st.blocks.forEach(function (b) { if (b.gi === gi) si = i; }); }); return 'stage:' + si; }
    if (q.indexOf('stage:') === 0 || q === 'stem' || q === 'head' || q === 'emb') return 'enc';
    if (q.indexOf('tr:') === 0 || q === 'base' || q === 'box') return 'flow';
    return 'model';
  };
  while (guard++ < 8) { trail.unshift(p); if (p === 'model') break; p = parentOf(p); }
  var crumbs = trail.map(function (q, i) { return { titleS: segs(self._titleOf(q, A)), go: function () { self._go(q); },
    last: i === trail.length - 1, sep: i === 0 ? 'none' : 'inline', weight: i === trail.length - 1 ? 600 : 400 }; });
  // what can be opened from here
  var kids = [];
  if (base === 'model') kids = [['win', 'The window x'], ['enc', 'The encoder h_{ψ}'], ['emb', 'The embedding z'], ['flow', 'The flow q_{ω}'], ['post', 'The posterior']];
  else if (base === 'enc') kids = [['stem', 'Stem']].concat(A.stages.map(function (st, i) { return ['stage:' + i, 'Stage ' + (i + 1) + ' · ' + st.width + ' ch × ' + st.Lout]; })).concat([['head', 'Head'], ['emb', 'Embedding']]);
  else if (base.indexOf('stage:') === 0 && A.stages[+base.slice(6)]) kids = A.stages[+base.slice(6)].blocks.map(function (b) { return ['block:' + b.gi, 'Block ' + (b.gi + 1) + ' · ' + b.cin + ' → ' + b.cout + (b.s > 1 ? ', stride 2' : '')]; });
  else if (base === 'flow') kids = [['base', 'Noise u']].concat(A.flow.K ? Array.apply(null, Array(A.flow.K)).map(function (_, i) { return ['tr:' + (i + 1), 'Transform ' + (i + 1)]; }) : []).concat([['box', 'Back to the box'], ['post', 'Posterior']]);
  var ops = (s.ops || []).map(function (o, i) { var q = base + '/c' + i; return { name: o.name, subS: segs(o.sub), lane: o.lane === 'short' ? 'shortcut' : '',
    params: o.params == null ? '' : self._n(o.params), on: path === q, go: function () { self._go(q); },
    bg: path === q ? 'var(--sel)' : 'transparent' }; });
  var notes = (base === 'model' || base === 'enc' || base.indexOf('stage:') === 0 || base === 'flow') ?
    A.warn.map(function (w) { return { text: w.text, col: 'var(--flag)', mark: 'Warning.' }; }).concat(A.info.map(function (w) { return { text: w.text, col: 'var(--muted)', mark: 'Note.' }; })) : [];
  var hov = s.hov, tip = hov ? this._titleOf(hov.path, A) : '';
  var palettes = [['forest', 'Forest', '#F5EFEA', '#0F4454'], ['teal', 'Teal', '#F5EFEA', '#1A6B67'], ['rose', 'Rose', '#000000', '#E9BCB9'], ['olive', 'Olive', '#000000', '#8A9A5B']]
    .map(function (q) { return { name: q[1], ground: q[2], accent: q[3], ring: pal === q[0] ? 'var(--ink)' : 'transparent', on: pal === q[0],
      pick: function () { self._pickPal(q[0]); } }; });
  var chip = function (on) { return { bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--hair2)' }; };
  var cv = chip(view.loss), cr = chip(view.range), cg = chip(view.ghosts), cl = chip(view.labels), cp = chip(!!s.playing);
  var toMode = function (m) { return function () {
    var v = Object.assign({}, view, m === 'space' ? { range: true } : {});
    self.setState({ mode: m, view: v, tabN: (s.tabN || 0) + 1 }); if (self._eng) { self._eng.setView(v); self._syncSpace(self._sp(), false); } }; };
  var tabC = function (on) { return on ? 'var(--accent)' : 'transparent'; };
  var LN = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']];
  var layers = LN.map(function (q) { var c = chip(layer === q[0]); return { label: q[1], on: layer === q[0], bg: c.bg, fg: c.fg, bd: c.bd,
    pick: function () { var s2 = self.state || {}; self.setState({ layer: q[0], lyN: (s2.lyN || 0) + 1 }); } }; });
  var PN = [['setup', 'Setting up a training'], ['loaded', 'A loaded model']];
  var purposes = PN.map(function (q) { var c = chip(purpose === q[0]); return { label: q[1], on: purpose === q[0], bg: c.bg, fg: c.fg, bd: c.bd,
    pick: function () { var s2 = self.state || {}; self.setState({ purpose: q[0], purN: (s2.purN || 0) + 1 }); } }; });
  var TV = this._tourVals(segs);
  // the explanation of the selected parameter, at this layer's detail
  var X = s.param ? this._explain(s.param, layer) : null;
  return Object.assign({}, SV, TV, {
    layers: layers, layerSub: LN.filter(function (q) { return q[0] === layer; })[0][1] + ' layer', layer: layer,
    exOn: !!X, exFound: !!(X && X.found), exNameS: segs(X ? X.name : ''), exUnit: X ? X.unit : '', exHasUnit: !!(X && X.unit),
    exSecs: X ? X.sections.map(function (q) { return { label: q.label, textS: segs(q.text) }; }) : [], exN: X ? X.sections.length : 0,
    exClose: function () { var s2 = self.state || {}; self.setState({ param: null, paramN: (s2.paramN || 0) + 1 }); },
    purposes: purposes, purpose: purpose, showNums: deep && (D.nums || []).length > 0,
    tabModel: mode === 'model', tabSpace: mode === 'space', toModel: toMode('model'), toSpace: toMode('space'),
    tmLine: tabC(mode === 'model'), tsLine: tabC(mode === 'space'),
    pal: pal, setCanvas: this._refCb, err: s.err || '', hasErr: !!s.err,
    sections: sections, crumbs: crumbs,
    titleS: segs(title), whatS: segs(D.what), hereS: segs(D.here), whyS: segs(D.why), hasWhy: !!D.why, hasHere: !!D.here && layer !== 'guided',
    nums: (D.nums || []).map(function (r) { return { k: segs(r[0]), v: segs(r[1]) }; }),
    kids: kids.map(function (q) { return { titleS: segs(q[1]), go: function () { self._go(q[0]); } }; }), hasKids: kids.length > 0,
    ops: ops, hasOps: ops.length > 0 && deep, notes: notes, hasNotes: notes.length > 0,
    canUp: path !== 'model', up: function () { if (self._eng) self._eng.back(); else self._go(parentOf(path)); },
    tipOn: !!hov, tipX: hov ? Math.round(hov.x + 16) : 0, tipY: hov ? Math.round(hov.y + 14) : 0, tipS: segs(tip),
    playLabel: s.playing ? 'Stop' : 'Forward pass', play: function () { if (!self._eng) return; if (s.playing) self._eng.stop(); else self._eng.play(); },
    cpBg: cp.bg, cpFg: cp.fg, cpBd: cp.bd, playing: !!s.playing,
    vLoss: view.loss, vRange: view.range, vGhosts: view.ghosts, vLabels: view.labels,
    tLoss: setView('loss'), tRange: setView('range'), tGhosts: setView('ghosts'), tLabels: setView('labels'),
    cvBg: cv.bg, cvFg: cv.fg, cvBd: cv.bd, crBg: cr.bg, crFg: cr.fg, crBd: cr.bd, cgBg: cg.bg, cgFg: cg.fg, cgBd: cg.bd, clBg: cl.bg, clFg: cl.fg, clBd: cl.bd,
    reset: function () { self._go('model'); },
    palettes: palettes,
    hudEnc: this._n(A.enc), hudFlow: this._n(A.flow.params), hudTot: this._n(A.total), hudAll: this._n(A.totalM), hudM: String(A.M),
    hudLen: A.lengths.join(' → '), hudRf: this._int(A.rf), hudWarn: A.warn.length ? A.warn.length + ' warning' + (A.warn.length > 1 ? 's' : '') : '',
    hasWarn: A.warn.length > 0, showWarn: function () { self._go('model'); }
  });
}
}
