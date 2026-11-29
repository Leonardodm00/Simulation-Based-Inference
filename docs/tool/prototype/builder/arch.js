// The joint model's architecture, computed from its hyper-parameters exactly as the code builds it
// (hpc/dsn/backbone.py; hpc/joint/stage2/joint_model.py with sbi 0.27's zuko_nsf).  Pure function, no DOM.
// Inlined into Builder.dc.html as the body of Component._arch(hp); checked in node against Python (arch_check.py).
// hp: d (depth exponent), wm (width multiplier), fam (0 ResNet, 1 ResNeXt), E (embedding size), fus (0 last stage,
//     1 every stage), pool (0 mean, 1 mean,max,std), drop (dropout), K (transforms), hf (hidden features),
//     hl (hidden layers; 0 = sbi 0.27's default, as many as transforms), bins, M (members).
// Fixed by the code or the prototype: W = 256 bins, stem width 16, group width 16, kernels 5 and 3, strides 4 and 2,
// GroupNorm target 16 channels per group and at most 32 groups, D = 4 parameters.
function builderArch(hp) {
  var W = hp.W || 256, W0 = hp.W0 || 16, GW = hp.GW || 16, D = hp.D || 4;
  var bins = hp.bins || 10, M = hp.M || 1;
  function pyround(x) {                       // Python's round(): half to even
    var f = Math.floor(x), r = x - f;
    if (r > 0.5) return f + 1;
    if (r < 0.5) return f;
    return (f % 2 === 0) ? f : f + 1;
  }
  function pickG(c) {                         // backbone.pick_G(c, 16, 32)
    var upper = Math.min(Math.max(1, Math.floor(c / 16)), 32);
    for (var G = upper; G > 0; G--) if (c % G === 0) return G;
    return 1;
  }
  function adjust(width) {                    // backbone.adjust_width_to_group(width, GW)
    var g = Math.min(GW, width);
    if (g <= 0) return width;
    return Math.max(g, pyround(width / g) * g);
  }
  // backbone.compute_block_widths + allocate_stages
  var nb = Math.pow(2, hp.d), lw = Math.log(hp.wm), snapped = [];
  for (var j = 0; j < nb; j++) {
    var k = pyround(Math.log(j + 1) / lw);
    snapped.push(adjust(pyround(W0 * Math.pow(hp.wm, k))));
  }
  var sw = [], sd = [];
  snapped.forEach(function (w) {
    if (sw.length && w === sw[sw.length - 1]) sd[sd.length - 1] += 1; else { sw.push(w); sd.push(1); }
  });
  var nops = hp.pool ? 3 : 1, ops = hp.pool ? ['mean', 'max', 'std'] : ['mean'];
  // stem: same padding, stride 4 -> ceil(W / 4)
  var L0 = Math.ceil(W / 4);
  var stem = { cin: 1, cout: W0, k: 5, s: 4, Lin: W, Lout: L0, G: pickG(W0), params: 5 * W0 + 2 * W0,
               conv: 5 * W0, gn: 2 * W0 };
  var rf = 5, jump = 4, L = L0, cin = W0, gidx = 0, stages = [], encBody = 0;
  for (var s = 0; s < sw.length; s++) {
    var w = sw[s], st = { index: s, width: w, depth: sd[s], Lin: L, G: pickG(w), blocks: [], params: 0 };
    for (var b = 0; b < sd[s]; b++) {
      var stride = b === 0 ? 2 : 1, Lin = L, Lout = stride === 2 ? Math.ceil(L / 2) : L;
      var proj = stride !== 1 || cin !== w, g = Math.min(GW, w), parts, n;
      if (hp.fam === 0) {
        parts = { conv1: 3 * cin * w, gn1: 2 * w, conv2: 3 * w * w, gn2: 2 * w };
        rf += 2 * jump; jump *= stride; rf += 2 * jump;
      } else {
        parts = { c1: cin * w, gn1: 2 * w, c2: 3 * w * g, gn2: 2 * w, c3: w * w, gn3: 2 * w };
        rf += 2 * jump; jump *= stride;
      }
      if (proj) { parts.proj = cin * w; parts.projgn = 2 * w; }
      n = 0; for (var key in parts) n += parts[key];
      st.blocks.push({ gi: gidx, b: b, cin: cin, cout: w, s: stride, Lin: Lin, Lout: Lout, proj: proj,
                       groups: hp.fam === 1 ? w / g : 1, gwidth: g, G: pickG(w), parts: parts, params: n, rf: rf });
      st.params += n; gidx += 1; cin = w; L = Lout;
    }
    st.Lout = L; st.rf = rf; encBody += st.params; stages.push(st);
  }
  var fw = hp.fus ? sw.slice() : [sw[sw.length - 1]];
  var hin = 0; fw.forEach(function (x) { hin += nops * x; });
  var ln = 0; if (hp.fus) fw.forEach(function (x) { ln += 2 * nops * x; });
  var head = { fus: !!hp.fus, ops: ops, nops: nops, fw: fw, hin: hin, E: hp.E, ln: ln, lin: hin * hp.E + hp.E,
               params: ln + hin * hp.E + hp.E };
  var hlEff = hp.hl > 0 ? hp.hl : hp.K, out = D * (3 * bins - 1);
  var per = (D + hp.E) * hp.hf + hp.hf + (hlEff - 1) * (hp.hf * hp.hf + hp.hf) + hp.hf * out + out;
  var flow = { K: hp.K, hf: hp.hf, hl: hp.hl, hlEff: hlEff, bins: bins, D: D, E: hp.E, out: out, per: per,
               params: hp.K * per, inMLP: D + hp.E };
  var enc = stem.params + encBody + head.params;
  var lengths = [W, L0].concat(stages.map(function (x) { return x.Lout; }));
  var warn = [], info = [];
  var one = -1; for (s = 0; s < stages.length; s++) if (stages[s].Lout === 1) { one = s; break; }
  if (one >= 0 && one < stages.length - 1)
    warn.push({ key: 'len1', text: 'From stage ' + (one + 1) + ' on the signal is one step long: the 3-wide ' +
      'convolutions of ' + (stages.length - 1 - one) + ' later stage' + (stages.length - 1 - one > 1 ? 's' : '') +
      ' see one step and zero padding, so they only mix channels.' });
  if (enc > 5e7)
    warn.push({ key: 'big', text: (enc / 1e6).toFixed(0) + ' million parameters in the encoder: ' +
      (enc * 4 / 1048576).toFixed(0) + ' MB of float32 per member, ' + (enc * 4 * M / 1073741824).toFixed(1) +
      ' GB for ' + M + ' member' + (M > 1 ? 's' : '') + ', before the optimiser’s state.' });
  if (hp.fam === 1 && sw[0] <= GW)
    info.push({ key: 'g1', text: 'In stage 1 (' + sw[0] + ' channels) the grouped convolution has a single ' +
      'group: it is an ordinary convolution there.' });
  if (!(hp.hl > 0))
    info.push({ key: 'hl', text: 'Hidden layers left to sbi 0.27’s default: each conditioner gets as many ' +
      'hidden layers as there are transforms (' + hp.K + ').' });
  if (rf >= W)
    info.push({ key: 'rf', text: 'Receptive field ' + rf + ' bins: from stage ' +
      (stages.findIndex(function (x) { return x.rf >= W; }) + 1) + ' on, each step of a feature map sees ' +
      'the whole window of ' + W + ' (kernel sizes and strides; padding not counted).' });
  if (!(hp.drop > 0))
    info.push({ key: 'drop', text: 'Dropout 0: the dropout layer is an identity.' });
  return { hp: hp, W: W, W0: W0, GW: GW, D: D, bins: bins, M: M, nb: nb, snapped: snapped, sw: sw, sd: sd,
           stem: stem, stages: stages, head: head, flow: flow, enc: enc, total: enc + flow.params,
           totalM: M * (enc + flow.params), lengths: lengths, rf: rf, warn: warn, info: info };
}
if (typeof module !== 'undefined') module.exports = builderArch;
