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
_mode() {                    // D-232 V4.1: "ranges" (a search is set up) or "model" (a loaded model, or one instance of the ranges)
  var s = this.state || {};
  if (this._purpose() === 'loaded') return 'model';
  return s.mode === 'model' ? 'model' : 'ranges';
}
_drawHp() {                  // the model the drawing shows in the model scene: the loaded one, or the instance drawn from the ranges
  var s = this.state || {};
  if (this._purpose() === 'setup' && s.inst) return s.inst;
  return this._hp();
}
_explainOn() { var s = this.state || {}; return s.explain !== false; }   // D-232 V1 "Explanations": on by default here (not a working screen)
_motionOn() {                // D-232 V1 "Motion": on unless the user turned it off or the system asks for reduced motion
  var s = this.state || {};
  if (s.motion === true || s.motion === false) return s.motion;
  return !(typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
}
_showInstance(again) {       // D-232 V4.4: one model drawn from the current ranges; the range drawing is hidden while it is shown
  if (this._purpose() === 'loaded') return;
  var s = this.state || {}, seed = again || !s.inst ? (s.instSeed || 0) + 1 : s.instSeed, inst = again || !s.inst ? this._drawInstance(this._sp(), 7919 * seed + 17) : s.inst;
  var v = Object.assign({}, this._view(), { scene: 'model' });
  this.setState({ mode: 'model', inst: inst, instSeed: seed, instN: (s.instN || 0) + 1, view: v, focus: 'model', ops: [], draft: null });
  if (this._eng) { this._eng.setArch(this._arch(inst)); this._eng.setView(v); }
}
_showRanges() {
  if (this._purpose() === 'loaded') return;
  var s = this.state || {}, v = Object.assign({}, this._view(), { scene: 'range' });
  this.setState({ mode: 'ranges', view: v, focus: 'model', ops: [], rangesN: (s.rangesN || 0) + 1, hov: null });
  if (this._eng) { this._eng.setView(v); this._syncSpace(this._sp()); }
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
  this._canvasEl = el;
  var self = this;
  if (this._eng || !el) return;
  if (typeof window === 'undefined' || !window.THREE || !window.THREE.OrbitControls) {
    this._tries = (this._tries || 0) + 1;
    if (this._tries > 150) { this.setState({ err: 'The 3-D library did not load.' }); return; }
    this._bootT = setTimeout(function () { self._boot(el); }, 100); return;
  }
  var host = {
    palette: this._pal(), motion: this._motionOn(),
    arch: function (hp) { return self._arch(hp); },
    onFocus: function (path, info) { var s = self.state || {}; self.setState({ focus: path, ops: info.comps, focusN: (s.focusN || 0) + 1 }); },
    onHover: function (path, x, y) { self.setState({ hov: path ? { path: path, x: x, y: y } : null }); },
    onPlay: function (v) { var s = self.state || {}; self.setState({ playing: v, playN: (s.playN || 0) + (v ? 1 : 0) }); }
  };
  try { this._eng = this._engine(window.THREE, el, host); }
  catch (e) { this.setState({ err: 'The 3-D view could not start: ' + (e && e.message ? e.message : e) }); return; }
  this._eng.setArch(this._arch(this._drawHp()));
  this._syncSpace(this._sp());
  this._eng.setView(this._view());
  var par = el.parentElement;
  this._fit = function () {
    if (!self._eng || !par) return;
    var r = par.getBoundingClientRect(), wide = r.width >= 1100;
    self._eng.resize(r.width, r.height);
    var lw = r.width >= 1280 ? 404 : 384, rw = r.width >= 1280 ? 368 : 334;   // the side panels' widths, as the CSS sets them
    if (wide) self._eng.setInsets(lw, rw, 84, 104); else self._eng.setInsets(0, 0, 0, 0);   // as before D-234, for the side panels' widths
    self._rangeFree();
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
  clearTimeout(this._bootT); clearTimeout(this._hpT); clearTimeout(this._spT); clearTimeout(this._cpT); this._menuListen(false);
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
  if (!redraw || (this.state || {}).inst) return;   // the drawing shows the instance, which keeps its own values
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
_pickPal(p) { var s = this.state || {}; this.setState({ pal: p, palN: (s.palN || 0) + 1 }); if (this._eng) this._eng.setPalette(p); }
_setMotion(on) { var s = this.state || {}; this.setState({ motion: !!on, motionN: (s.motionN || 0) + 1 }); if (this._eng) this._eng.setMotion(!!on); }
// ---------------------------------------------------------------- the settings menu (D-232 V1): the gear opens it; Escape,
// a click outside and the gear close it; the focus returns to the gear; arrows move between its items
_menuSet(open, refocus) {
  var s = this.state || {};
  this.setState({ menu: !!open, menuN: (s.menuN || 0) + (open ? 1 : 0) });
  this._menuFocus = open ? 'first' : (refocus ? 'gear' : null);
  this._menuListen(!!open);
}
_menuListen(on) {
  var self = this;
  if (typeof document === 'undefined' || !document.addEventListener) return;
  if (on && !this._menuDoc) {
    this._menuDoc = function (e) { var t = e.target, inside = function (el) { return !!(el && el.contains && el.contains(t)); };
      if (inside(self._menuEl) || inside(self._gearEl) || inside(self._cardEl)) return;   // the tutorial's card is not "outside"
      self._menuSet(false, false); };
    document.addEventListener('pointerdown', this._menuDoc, true);
  } else if (!on && this._menuDoc) { document.removeEventListener('pointerdown', this._menuDoc, true); this._menuDoc = null; }
}
_menuKey(e) {
  if (e.key === 'Escape') { if (e.preventDefault) e.preventDefault(); this._menuSet(false, true); return; }
  if (['ArrowDown', 'ArrowUp', 'Home', 'End'].indexOf(e.key) < 0 || !this._menuEl || !this._menuEl.querySelectorAll) return;
  var items = Array.prototype.slice.call(this._menuEl.querySelectorAll('[data-mi]')), i = items.indexOf(document.activeElement);
  if (!items.length) return;
  if (e.preventDefault) e.preventDefault();
  var j = e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : e.key === 'ArrowDown' ? (i + 1) % items.length : (i - 1 + items.length) % items.length;
  items[j].focus();
}
_menuAfter() {                // after a render: move the focus as the last open or close asked
  var f = this._menuFocus; if (!f) return; this._menuFocus = null;
  if (f === 'gear' && this._gearEl && this._gearEl.focus) this._gearEl.focus();
  if (f === 'first' && this._menuEl && this._menuEl.querySelector) { var el = this._menuEl.querySelector('[aria-checked="true"][data-mi]') || this._menuEl.querySelector('[data-mi]'); if (el && el.focus) el.focus(); }
}
_refs() {
  var self = this;
  if (!this._refFns) this._refFns = {
    gear: function (el) { self._gearEl = el || null; },
    left: function (el) { self._leftEl = el || null; },
    menu: function (el) { self._menuEl = el || null; },
    menuKey: function (e) { self._menuKey(e); },
    gearKey: function (e) {           // on the gear: Escape closes an open menu; ArrowDown opens it (or enters it)
      var open = !!(self.state || {}).menu;
      if (e.key === 'Escape' && open) { if (e.preventDefault) e.preventDefault(); self._menuSet(false, true); }
      else if (e.key === 'ArrowDown') { if (e.preventDefault) e.preventDefault(); if (!open) self._menuSet(true); else self._menuKey({ key: 'Home', preventDefault: function () {} }); } },
    gearClick: function () { self._menuSet(!(self.state || {}).menu, true); }
  };
  return this._refFns;
}
_view() { var s = this.state || {}, v = s.view || { loss: false, ghosts: true, labels: true };
  return Object.assign({}, v, { scene: this._mode() === 'ranges' ? 'range' : 'model' }); }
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
           layer: this._layer(), lyN: s.lyN || 0, rangesN: s.rangesN || 0, instN: s.instN || 0, instSeed: s.instSeed || 0, menuN: s.menuN || 0,
           presetN: s.presetN || 0, paramN: s.paramN || 0, probN: s.probN || 0, resetN: s.resetN || 0, copyN: s.copyN || 0, palN: s.palN || 0, motionN: s.motionN || 0,
           explain: this._explainOn(), motion: this._motionOn(), pal: this._pal(), sp: JSON.parse(JSON.stringify(this._sp())) };
}
_tourAx(sp, k) { return sp.ax[k] || {}; }
_tourOk() {                  // the steps' predicates: (state, the snapshot at the step's start) -> done?
  var self = this, J = JSON.stringify;
  var deep = function () { var L = self._layer(); return L === 'expert' || L === 'author'; };
  var axCh = function (k) { return function (s, at) { return J(self._tourAx(self._sp(), k)) !== J(self._tourAx(at.sp, k)); }; };
  var view = function (k) { return function (s, at) { return self._view()[k] !== at.view[k]; }; };
  var lay = function (L) { return function (s, at) { return self._layer() === L && (s.lyN || 0) > at.lyN; }; };
  var model = function () { return self._mode() === 'model'; };
  return {
    rangesSetup: function (s, at) { return self._mode() === 'ranges' && deep() && (s.rangesN || 0) > at.rangesN; },
    rangesOpen: function (s, at) { return self._mode() === 'ranges' && (s.rangesN || 0) > at.rangesN; },
    modelOpen: function (s, at) { return model() && (s.instN || 0) > at.instN; },
    instOn: function (s, at) { return model() && !!s.inst && (s.instN || 0) > at.instN; },
    instAgain: function (s, at) { return model() && !!s.inst && (s.instSeed || 0) > at.instSeed; },
    rangesBack: function (s, at) { return self._mode() === 'ranges' && (s.rangesN || 0) > at.rangesN; },
    partOpen: function (s, at) { return (s.focusN || 0) > at.focusN && !!s.focus && s.focus !== 'model' && s.focus.indexOf('/c') < 0; },
    opOpen: function (s, at) { return (s.focusN || 0) > at.focusN && !!s.focus && s.focus.indexOf('/c') > 0; },
    upDone: function (s, at) { return (s.focusN || 0) > at.focusN && !!s.focus && s.focus.indexOf('/c') < 0; },
    played: function (s, at) { return (s.playN || 0) > at.playN; },
    viewLoss: view('loss'), viewGhosts: view('ghosts'), viewLabels: view('labels'),
    menuOpen: function (s, at) { return !!s.menu && (s.menuN || 0) > at.menuN; },
    layerGuided: lay('guided'), layerStandard: lay('standard'), layerExpert: lay('expert'), layerAuthor: lay('author'),
    explainOff: function (s, at) { return !self._explainOn() && at.explain; },
    explainOn: function (s, at) { return self._explainOn() && !at.explain; },
    motionCh: function (s, at) { return self._motionOn() !== at.motion; },
    palCh: function (s, at) { return self._pal() !== at.pal; },
    paramEmb: function (s, at) { return s.param === 'embedding_size' && (s.paramN || 0) > at.paramN; },
    paramClosed: function (s, at) { return !s.param && (s.paramN || 0) > at.paramN; },
    presetSynth: function (s, at) { return self._sp().preset === 'synth' && (s.presetN || 0) > at.presetN; },
    searchesCh: function (s, at) { return J(self._sp().searches) !== J(at.sp.searches); },
    embHi: function (s, at) { var y = self._tourAx(self._sp(), 'embedding_size'), z = self._tourAx(at.sp, 'embedding_size'); return y.mode === 'search' && y.hi !== z.hi; },
    depthHi: function (s, at) { var y = self._tourAx(self._sp(), 'depth_exponent'), z = self._tourAx(at.sp, 'depth_exponent'); return y.mode === 'search' && (y.hi !== z.hi || y.lo !== z.lo); },
    dropHeld: function (s, at) { return self._tourAx(self._sp(), 'dropout').mode === 'hold' && axCh('dropout')(s, at); },
    dropSearched: function (s, at) { return self._tourAx(self._sp(), 'dropout').mode === 'search' && axCh('dropout')(s, at); },
    marginCh: axCh('margin'),
    marginFixed: function (s, at) { var D = self._spDerived(self._sp());
      return axCh('margin')(s, at) && !D.probs.some(function (p) { return p.axis === 'margin'; }); },
    anchorsCh: function (s, at) { return J(self._sp().shape) !== J(at.sp.shape); },
    gpCh: function (s, at) { return J(self._sp().gp) !== J(at.sp.gp); },
    copied: function (s, at) { return (s.copyN || 0) > at.copyN; },
    probOpened: function (s, at) { return (s.probN || 0) > at.probN && !!s.probOpen && Object.keys(s.probOpen).some(function (k) { return s.probOpen[k] && /^tu-replay\|margin\|/.test(k); }); },
    resetDone: function (s, at) { return (s.resetN || 0) > at.resetN; }
  };
}
_tourDo() {                  // "Do it for me": each performs its step as the user would, through the frame's own handlers
  var self = this, V = function () { return self.renderVals(); };
  var row = function (k) { var r = null; (V().rgGroups || []).forEach(function (g) { g.subs.forEach(function (q) { q.rows.forEach(function (x) { if (x.key === k) r = x; }); }); }); return r; };
  var openGrp = function (k) { var n = JSON.parse(JSON.stringify(self._sp())); n.open = Object.assign({}, n.open || {}); n.open[k] = true; self.setState({ sp: n }); };
  var spEdit = function (fn) { var n = JSON.parse(JSON.stringify(self._sp())); fn(n); self._setSp(n); };
  var sugg = function (key, kind) { var sp = self._sp(), D = self._spDerived(sp), S = D.S;
    var g = self._spSugg(S.BY[key], sp, D).filter(function (x) { return x.kind === kind; })[0]; if (g) g.apply(); };
  var ranges = function (needDeep) { var s = self.state || {}, L = self._layer(), up = { purpose: 'setup' };
    if (needDeep && L !== 'expert' && L !== 'author') { up.layer = 'expert'; up.lyN = (s.lyN || 0) + 1; }
    if (!self._explainOn()) up.explain = true;
    self.setState(up); self._showRanges(); };
  var model = function () { var s = self.state || {}; self.setState({ purpose: s.purpose === 'loaded' || self.props.purpose === 'loaded' ? 'loaded' : 'setup' });
    if (self._purpose() === 'loaded') { self.setState({ instN: (s.instN || 0) + 1 }); return; } self._showInstance(false); };
  return {
    rangesSetup: function () { ranges(true); }, rangesOpen: function () { ranges(false); }, rangesBack: function () { V().instBack(); },
    modelOpen: model, instOn: function () { var s = self.state || {}; self.setState({ purpose: 'setup' }); self._showInstance(!s.inst); }, instAgain: function () { V().instAnother(); },
    partOpen: function () { self._go('enc'); },
    opOpen: function () { self._go('block:0/c1'); },
    upDone: function () { V().up(); },
    played: function () { if (!self._motionOn()) self._setMotion(true); if (self._eng && !(self.state || {}).playing) self._eng.play(); else { var s = self.state || {}; if (!self._eng) self.setState({ playN: (s.playN || 0) + 1 }); } },
    viewLoss: function () { V().tLoss(); }, viewGhosts: function () { V().tGhosts(); }, viewLabels: function () { V().tLabels(); },
    menuOpen: function () { var s = self.state || {}; if (self._mode() !== 'ranges') { self.setState({ purpose: 'setup' }); self._showRanges(); } if (s.menu) self.setState({ menuN: (s.menuN || 0) + 1 }); else self._menuSet(true); },
    layerGuided: function () { V().setLayers[0].pick(); }, layerStandard: function () { V().setLayers[1].pick(); },
    layerExpert: function () { V().setLayers[2].pick(); }, layerAuthor: function () { V().setLayers[3].pick(); },
    explainOff: function () { V().setExplain(); }, explainOn: function () { V().setExplain(); },
    motionCh: function () { V().setMotionT(); },
    palCh: function () { var P = ['forest', 'teal', 'rose', 'olive']; V().setPals[(P.indexOf(self._pal()) + 1) % 4].pick(); },
    paramEmb: function () { openGrp('encoder'); var s = self.state || {}; self.setState({ param: 'embedding_size', paramN: (s.paramN || 0) + 1, explain: true }); },
    paramClosed: function () { V().exClose(); },
    presetSynth: function () { self._pickPreset('synth'); },
    searchesCh: function () { var c = V().spCamps.filter(function (q) { return q.label === self._names().campaigns['S-A2-only'].label; })[0]; if (c) c.pick(); },
    embHi: function () { openGrp('encoder'); var x = row('embedding_size'); if (x && !x.searched) x.swToggle(); x = row('embedding_size');
      var y = self._tourAx(self._sp(), 'embedding_size'); if (x && x.fHi) x.fHi.key({ key: 'Enter', target: { value: String(y.hi === 32 ? 24 : 32) } }); },
    depthHi: function () { openGrp('encoder'); var y = self._tourAx(self._sp(), 'depth_exponent'); var x = row('depth_exponent'); if (x && !x.searched) { x.swToggle(); x = row('depth_exponent'); y = self._tourAx(self._sp(), 'depth_exponent'); }
      if (x && x.setHi) x.setHi({ target: { value: String(y.hi > y.lo + 1 ? y.hi - 1 : y.hi + 1) } }); },
    dropHeld: function () { openGrp('encoder'); spEdit(function (x) { var y = x.ax.dropout; y.mode = 'hold'; if (y.value === undefined || y.value === null) y.value = 0; }); },
    dropSearched: function () { sugg('dropout', 'Code'); },
    marginCh: function () { spEdit(function (x) { x.open = Object.assign({}, x.open, { training: true }); x.ax.margin.mode = 'search'; x.ax.margin.lo = 0.3; x.ax.margin.hi = 0.6; }); },
    marginFixed: function () { var r = (V().probRows || []).filter(function (q) { return /^tu-replay\|margin\|/.test(q.id); })[0];
      if (r && r.hows[0] && r.hows[0].hasBtn) r.hows[0].apply(); else sugg('margin', 'Fix'); },
    probOpened: function () { var r = (V().probRows || []).filter(function (q) { return /^tu-replay\|margin\|/.test(q.id); })[0];
      if (r && !r.open) r.toggle(); else if (r) { var s2 = self.state || {}; self.setState({ probN: (s2.probN || 0) + 1 }); } },
    resetDone: function () { var v = V(); if (!v.resetDis) { v.resetGo(); V().resetYes(); } else { var s2 = self.state || {}; self.setState({ resetN: (s2.resetN || 0) + 1 }); } },
    anchorsCh: function () { spEdit(function (x) { x.open = Object.assign({}, x.open, { tuner: true }); x.shape.p = x.shape.p === 12 ? 10 : 12; }); },
    gpCh: function () { openGrp('gp'); var n = JSON.parse(JSON.stringify(self._sp())); var b = V().gpSugg; if (b) b(); if (J2(self._sp().gp) === J2(n.gp)) spEdit(function (x) { x.gp.n_initial_points += 1; }); },
    copied: function () { self._copyCfg(); }
  };
  function J2(o) { return JSON.stringify(o); }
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
componentDidUpdate() {
  this._tourMeasure(); this._menuAfter();
  var m = this._mode();   // a new mode starts the left panel at its top (its header: the title, Another, Back to the ranges)
  if (this._seenMode !== m) { if (this._seenMode && this._leftEl) this._leftEl.scrollTop = 0; this._seenMode = m; }
  this._focusAfter(); this._rangeFree();
}
_rangeFree() {               // the free view of Search ranges (contract, "V4 framing in Search ranges"): the canvas less the side
  // panels, the bars at the top and the panel at the bottom, as they lie over it; sent to the engine when it changes
  var eng = this._eng, root = this._rootEl, cv = this._canvasEl;
  if (!eng || !eng.setRangeFree || !root || !root.querySelector || !cv || !cv.getBoundingClientRect) return;
  var C = cv.getBoundingClientRect(); if (!(C.width > 0 && C.height > 0)) return;
  var f = { l: 0, r: 0, t: 0, b: 0 }, over = function (R) { return R && R.width > 0 && R.height > 0 && R.right > C.left && R.left < C.right && R.bottom > C.top && R.top < C.bottom; };
  var rect = function (q) { var e = root.querySelector(q); return e && e.getBoundingClientRect ? e.getBoundingClientRect() : null; };
  var L = rect('.mb-left'), Rr = rect('.mb-right'), H = rect('.mb-hud');
  if (over(L) && L.right < C.left + C.width / 2) f.l = Math.round(L.right - C.left);
  if (over(Rr) && Rr.left > C.left + C.width / 2) f.r = Math.round(C.right - Rr.left);
  ['[data-tour="render-legend"]', '[data-tour="mode"]', '[data-tour="links"]', '[data-tour="settings"]'].forEach(function (q) {
    var R = rect(q); if (over(R) && R.top < C.top + C.height / 2) f.t = Math.max(f.t, Math.round(R.bottom - C.top)); });
  if (over(H) && H.top > C.top + C.height / 2) f.b = Math.round(C.bottom - H.top);
  eng.setRangeFree(f);
}
_focusAfter() {              // V7.4: a problem's "which control" link scrolls to the control and gives it the focus
  var t = this._focusReq, root = this._rootEl; if (!t || !root || !root.querySelector) return;
  this._focusReq = null;
  var el = root.querySelector('[data-tour="' + t + '"]'); if (!el) return;
  if (el.scrollIntoView) el.scrollIntoView({ block: 'center', inline: 'nearest' });
  var f = null;   // the value itself first (a typed field, a slider's head, a level), the switch last
  if (el.querySelector) ['input:not([type="range"])', 'input', '.rg-chips button', 'button.mb-seg', 'button[role="switch"]'].some(function (q) { f = el.querySelector(q); return !!f; });
  if (!f) { if (el.setAttribute) el.setAttribute('tabindex', '-1'); f = el; }
  if (f && f.focus) f.focus();
  this._focused = t;
}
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
_controls(hp) {               // the model's values, read only (D-232 V4.5): a loaded model, or the instance drawn from the ranges
  var self = this, lam = function (v) { return self._w(v); }, L = function (lv, v) { var q = lv.filter(function (x) { return x[0] === v; })[0]; return q ? q[1] : String(v); };
  var MIN = [[0, 'hard'], [1, 'easy positive'], [2, 'easy pos., semi-hard neg.']];
  return [
    { key: 'enc', title: 'Encoder · DSN', sub: 'h_{ψ}', items: [
      ['d', 'Depth exponent d (2^{d} blocks)', hp.d + '  (' + Math.pow(2, hp.d) + ' blocks)'],
      ['wm', 'Width multiplier m', Number(hp.wm).toFixed(2)],
      ['fam', 'Block family', L([[0, 'ResNet'], [1, 'ResNeXt']], hp.fam)],
      ['E', 'Embedding size E', String(hp.E)],
      ['fus', 'The head reads', L([[0, 'last stage'], [1, 'every stage']], hp.fus)],
      ['pool', 'Pooling over time', L([[0, 'mean'], [1, 'mean + max + std']], hp.pool)],
      ['drop', 'Dropout', String(Number(Number(hp.drop).toFixed(3)))] ] },
    { key: 'flow', title: 'Flow · NPE', sub: 'q_{ω}', items: [
      ['K', 'Transforms', String(hp.K)], ['hf', 'Hidden features', String(hp.hf)],
      ['hl', 'Hidden layers per conditioner', hp.hl > 0 ? String(hp.hl) : 'sbi default'], ['bins', 'Spline bins', String(hp.bins)] ] },
    { key: 'ens', title: 'Ensemble', sub: '', items: [['M', 'Members', String(hp.M)]] },
    { key: 'loss', title: 'Training objective', sub: '', items: [
      ['dsnOn', 'Metric term', hp.dsnOn ? 'on' : 'off'], ['lamDsn', 'λ_{dsn}', lam(hp.lamDsn)], ['margin', 'Margin', String(Number(Number(hp.margin).toFixed(3)))],
      ['mining', 'Mining', L(MIN, hp.mining)], ['repOn', 'Replicate term', hp.repOn ? 'on' : 'off'], ['lamRep', 'λ_{rep}', lam(hp.lamRep)],
      ['draws', 'Posterior draws', String(hp.draws)], ['warm', 'Warm-up (share of training)', String(Number(Number(hp.warm).toFixed(3)))] ] },
    { key: 'opt', title: 'Optimiser', sub: '', items: [
      ['lr', 'Learning rate', lam(hp.lr)], ['b1', '1 − β_{1}', lam(hp.b1)], ['wd', 'Weight decay', lam(hp.wd)], ['bs', 'Batch size (NPE)', String(hp.bs)] ] }
  ];
}
/*SPACEMETHODS*/
renderVals() {
  var self = this, s = this.state || {}, pal = this._pal(), layer = this._layer(), deep = layer === 'expert' || layer === 'author';
  var purpose = this._purpose(), setup = purpose === 'setup', mode = this._mode(), ranges = mode === 'ranges', exOn = this._explainOn(), motion = this._motionOn();
  var dhp = this._drawHp(), A = this._arch(dhp);
  // the ranges' values are computed only while the ranges are shown (they cost a few hundred architectures)
  var spKey = ranges ? JSON.stringify([s.sp || null, s.hp || null, pal, !!s.copied, !!s.copyFail, layer, purpose, exOn, s.draft || null,
    s.probOpen || null, !!s.resetAsk, s.trTip || null]) : 'model';
  if (this._spKey !== spKey) { this._spKey = spKey; this._spV = ranges ? this._spVals() : {}; }
  var SV = this._spV;
  if (!this._refCb) this._refCb = function (el) { if (el) self._boot(el); else self._teardown(); };
  var path = s.focus || 'model', base = path.split('/')[0], open = s.open || { enc: true, flow: true, ens: true, loss: false, opt: false };
  var view = this._view(), R = this._refs();
  var setView = function (k) { return function () { var v = Object.assign({}, self._view()); v[k] = !v[k]; self.setState({ view: v });
    if (self._eng) self._eng.setView(v); }; };
  var D = this._desc(path, A, dhp), title = this._titleOf(path, A);
  var segs = this._segs.bind(this);
  // the controls' explanation ids (shared/explain_ids.json)
  var CID = { d: 'depth_exponent', wm: 'width_multiplier', fam: 'block_family', E: 'embedding_size', fus: 'head_fusion', pool: 'head_pool_ops',
    drop: 'dropout', K: 'num_transforms', hf: 'hidden_features', hl: 'conditioner_hidden_layers', bins: 'num_bins', M: 'members',
    dsnOn: 'dsn_on', lamDsn: 'log10_lambda_dsn', margin: 'margin', mining: 'mining_strategy', ltype: 'loss_type', repOn: 'rep_on',
    lamRep: 'log10_lambda_rep', draws: 'n_posterior_draws', warm: 'warmup_frac_rep', lr: 'lr', b1: 'one_minus_beta1', wd: 'weight_decay', bs: 'batch_size_npe' };
  var sections = mode === 'model' ? this._controls(dhp).map(function (sec) {
    var isOpen = open[sec.key] !== false && open[sec.key] !== undefined ? open[sec.key] : false;
    return { title: sec.title, tour: 'sec-' + sec.key, subS: segs(sec.sub), open: isOpen, chev: isOpen ? 'rotate(90deg)' : 'rotate(0deg)',
      toggle: function () { var o = Object.assign({}, open); o[sec.key] = !isOpen; self.setState({ open: o }); },
      items: sec.items.map(function (c) { var gt = exOn && layer === 'guided' ? self._explain(CID[c[0]], 'guided').sections[0].text : '';
        return Object.assign({ id: 'c-' + c[0], nameS: segs(c[1]), value: c[2], hasGt: !!gt, gtS: segs(gt) }, self._exB(CID[c[0]], c[1])); }) };
  }) : [];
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
    last: i === trail.length - 1, sep: i === 0 ? 'none' : 'inline', weight: i === trail.length - 1 ? 700 : 400 }; });
  // what can be opened from here
  var kids = [];
  if (base === 'model') kids = [['win', 'The window x'], ['enc', 'The encoder h_{ψ}'], ['emb', 'The embedding z'], ['flow', 'The flow q_{ω}'], ['post', 'The posterior']];
  else if (base === 'enc') kids = [['stem', 'Stem']].concat(A.stages.map(function (st, i) { return ['stage:' + i, 'Stage ' + (i + 1) + ' · ' + st.width + ' ch × ' + st.Lout]; })).concat([['head', 'Head'], ['emb', 'Embedding']]);
  else if (base.indexOf('stage:') === 0 && A.stages[+base.slice(6)]) kids = A.stages[+base.slice(6)].blocks.map(function (b) { return ['block:' + b.gi, 'Block ' + (b.gi + 1) + ' · ' + b.cin + ' → ' + b.cout + (b.s > 1 ? ', stride 2' : '')]; });
  else if (base === 'flow') kids = [['base', 'Noise u']].concat(A.flow.K ? Array.apply(null, Array(A.flow.K)).map(function (_, i) { return ['tr:' + (i + 1), 'Transform ' + (i + 1)]; }) : []).concat([['box', 'Back to the box'], ['post', 'Posterior']]);
  var ops = (s.ops || []).map(function (o, i) { var q = base + '/c' + i; return { name: o.name, subS: segs(o.sub), lane: o.lane === 'short' ? 'shortcut' : '',
    params: o.params == null ? '' : self._n(o.params), on: path === q, go: function () { self._go(q); },
    bg: path === q ? 'var(--sel)' : 'transparent' }; });
  var notes = exOn && (base === 'model' || base === 'enc' || base.indexOf('stage:') === 0 || base === 'flow') ?
    A.warn.map(function (w) { return { text: w.text, col: 'var(--flag)', mark: 'Warning.' }; }).concat(A.info.map(function (w) { return { text: w.text, col: 'var(--muted)', mark: 'Note.' }; })) : [];
  var hov = mode === 'model' ? s.hov : null, tip = hov ? this._titleOf(hov.path, A) : '';
  var chip = function (on) { return { bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--hair2)' }; };
  var cv = chip(view.loss), cg = chip(view.ghosts), cl = chip(view.labels), cp = chip(!!s.playing);
  // the mode switch (D-232 V4.1): one control, two modes; with a loaded model there is no search to set
  var MODES = [['ranges', 'Search ranges'], ['model', 'Model']];
  var modes = MODES.map(function (q) { var on = mode === q[0], c = chip(on), dis = q[0] === 'ranges' && !setup;
    return { label: q[1], on: on, bg: dis ? 'transparent' : c.bg, fg: dis ? 'var(--muted)' : c.fg, bd: c.bd, dis: dis, id: 'mode-' + q[0],
      pick: function () { if (dis) return; if (q[0] === 'ranges') self._showRanges(); else if (mode !== 'model') self._showInstance(false); } }; });
  // the settings menu (D-232 V1)
  var LN = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']];
  var setLayers = LN.map(function (q) { return { id: 'settings-layer-' + q[0], label: q[1], on: layer === q[0],
    pick: function () { var s2 = self.state || {}; self.setState({ layer: q[0], lyN: (s2.lyN || 0) + 1 }); } }; });
  var PL = [['forest', 'Forest', '#F5EFEA', '#0F4454'], ['teal', 'Teal', '#F5EFEA', '#1A6B67'], ['rose', 'Rose', '#000000', '#E9BCB9'], ['olive', 'Olive', '#000000', '#8A9A5B']];
  var setPals = PL.map(function (q) { return { id: 'settings-palette-' + q[0], label: q[1], on: pal === q[0], ground: q[2], accent: q[3],
    pick: function () { self._pickPal(q[0]); } }; });
  var TV = this._tourVals(segs);
  // the explanation of the selected parameter, at this layer's detail (shown only with explanations on)
  var X = s.param && exOn ? this._explain(s.param, layer) : null;
  var inst = setup && !!s.inst && mode === 'model';
  var instFrom = inst && s.inst._search ? (this._names().campaigns[s.inst._search] || {}).label || '' : '';
  return Object.assign({}, SV, TV, {
    layer: layer, layerName: LN.filter(function (q) { return q[0] === layer; })[0][1],
    // the settings menu
    menuOn: !!s.menu, menuAria: s.menu ? 'true' : 'false', setGear: R.gear, setLeft: R.left, setMenu: R.menu, menuKey: R.menuKey, gearKey: R.gearKey, gearClick: R.gearClick,
    setLayers: setLayers, setPals: setPals, explainOn: exOn, motionOn: motion,
    setExplain: function () { var s2 = self.state || {}; self.setState({ explain: !self._explainOn(), explainN: (s2.explainN || 0) + 1 }); },
    setMotionT: function () { self._setMotion(!self._motionOn()); },
    stillCls: motion ? '' : ' mb-still',
    // the two modes
    modes: modes, modeRanges: ranges, modeModel: mode === 'model', loaded: !setup, instOn: inst,
    modelTitle: !setup ? 'A loaded model' : 'An instance of the ranges',
    instNote: inst ? 'Drawn at random from the current ranges' + (instFrom ? ', for the search ' + instFrom : '') + '. Each draw is one model the search could train.' : '',
    instAnother: function () { self._showInstance(true); }, instBack: function () { self._showRanges(); },
    showInstance: function () { self._showInstance(false); },
    loadedNote: 'This model is loaded: its values are read here, not changed. The search’s ranges are set when a training is set up.',
    exOn: !!X, exFound: !!(X && X.found), exNameS: segs(X ? X.name : ''), exUnit: X ? X.unit : '', exHasUnit: !!(X && X.unit),
    exSecs: X ? X.sections.map(function (q) { return { label: q.label, textS: segs(q.text) }; }) : [], exN: X ? X.sections.length : 0,
    exClose: function () { var s2 = self.state || {}; self.setState({ param: null, paramN: (s2.paramN || 0) + 1 }); },
    purpose: purpose, showNums: deep && (D.nums || []).length > 0,
    pal: pal, setCanvas: this._refCb, err: s.err || '', hasErr: !!s.err,
    sections: sections, crumbs: crumbs,
    titleS: segs(title), whatS: segs(D.what), hereS: segs(D.here), whyS: segs(D.why), hasWhat: exOn && !!D.what, hasWhy: exOn && !!D.why, hasHere: exOn && !!D.here && layer !== 'guided',
    nums: (D.nums || []).map(function (r) { return { k: segs(r[0]), v: segs(r[1]) }; }),
    kids: kids.map(function (q) { return { titleS: segs(q[1]), go: function () { self._go(q[0]); } }; }), hasKids: kids.length > 0,
    ops: ops, hasOps: ops.length > 0 && deep, notes: notes, hasNotes: notes.length > 0,
    canUp: path !== 'model', up: function () { if (self._eng) self._eng.back(); else self._go(parentOf(path)); },
    tipOn: !!hov, tipX: hov ? Math.round(hov.x + 16) : 0, tipY: hov ? Math.round(hov.y + 14) : 0, tipS: segs(tip),
    playLabel: s.playing ? 'Stop' : 'Forward pass', playDis: !motion, playTitle: motion ? 'Run one window through the model' : 'Motion is off in the settings',
    play: function () { if (!self._eng || !self._motionOn()) return; if (s.playing) self._eng.stop(); else self._eng.play(); },
    cpBg: cp.bg, cpFg: cp.fg, cpBd: cp.bd, playing: !!s.playing,
    vLoss: view.loss, vGhosts: view.ghosts, vLabels: view.labels,
    tLoss: setView('loss'), tGhosts: setView('ghosts'), tLabels: setView('labels'),
    cvBg: cv.bg, cvFg: cv.fg, cvBd: cv.bd, cgBg: cg.bg, cgFg: cg.fg, cgBd: cg.bd, clBg: cl.bg, clFg: cl.fg, clBd: cl.bd,
    reset: function () { self._go('model'); },
    hudEnc: this._n(A.enc), hudFlow: this._n(A.flow.params), hudTot: this._n(A.total), hudAll: this._n(A.totalM), hudM: String(A.M),
    hudLen: A.lengths.join(' → '), hudRf: this._int(A.rf), hudWarn: A.warn.length ? A.warn.length + ' warning' + (A.warn.length > 1 ? 's' : '') : '',
    hasWarn: mode === 'model' && A.warn.length > 0, showWarn: function () { self._go('model'); }
  });
}
}
