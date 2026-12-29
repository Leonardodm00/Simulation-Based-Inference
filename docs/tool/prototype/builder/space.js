// The search's space, as hpc/joint/stage4/joint_space.py and hpc/pipeline/config.py define it on sci/pipeline (block 62,
// D-216 / D-219; brought up to it by D-237): the 24 axes, their ranges by problem shape (default_joint_space), the
// campaigns' pins (CAMPAIGNS), the override rules (apply_overrides, config._check_value "space_overrides": one value
// holds an axis), and the tuner's refusal of a space it cannot replay (override_problems). Messages as the code words
// them (Python's %r rendered by pyr).
// Pure functions; inlined into Builder.dc.html as the body of Component._space(); checked against the Python code
// (space_check.py / space_check.js).
function builderSpace() {
  var AXES = [
    // key, block, kind (int | real | cat | switch), prior, label, levels (cat), UI domain [min, max, step], log10 UI
    ['depth_exponent', 'encoder', 'int', 'uniform', 'Depth exponent d (2^{d} blocks)', null, [1, 7, 1], false],
    ['width_multiplier', 'encoder', 'real', 'uniform', 'Width multiplier m', null, [1.1, 4.0, 0.05], false],
    ['block_family', 'encoder', 'cat', 'uniform', 'Block family', [[0, 'ResNet'], [1, 'ResNeXt']], null, false],
    ['embedding_size', 'encoder', 'int', 'uniform', 'Embedding size E', null, [2, 128, 1], false],
    ['head_fusion', 'encoder', 'cat', 'uniform', 'The head reads', [[0, 'last stage'], [1, 'every stage']], null, false],
    ['dropout', 'encoder', 'real', 'uniform', 'Dropout', null, [0, 0.6, 0.01], false],
    ['head_pool_ops', 'encoder', 'cat', 'uniform', 'Pooling over time', [[0, 'mean'], [1, 'mean + max + std']], null, false],
    ['dsn_on', 'dsn_loss', 'switch', 'uniform', 'Metric term on', [[0, 'off'], [1, 'on']], null, false],
    ['log10_lambda_dsn', 'dsn_loss', 'real', 'uniform', 'log_{10} λ_{dsn}', null, [-5, 2, 0.1], false],
    ['loss_type', 'dsn_loss', 'cat', 'uniform', 'Loss type', [['triplet', 'triplet'], ['joint', 'joint'], ['joint_sep', 'joint_sep']], null, false],
    ['mining_strategy', 'dsn_loss', 'cat', 'uniform', 'Mining', [['hard', 'hard'], ['easy_positive', 'easy positive'], ['easy_pos_semihard_neg', 'easy pos., semi-hard neg.']], null, false],
    ['margin', 'dsn_loss', 'real', 'uniform', 'Margin', null, [0, 2, 0.01], false],
    ['angular_alpha_deg', 'dsn_loss', 'real', 'uniform', 'Angular α (degrees)', null, [0, 45, 0.5], false],
    ['lambda_sep', 'dsn_loss', 'real', 'log', 'λ_{sep}', null, [-4, 1, 0.05], true],
    ['rep_on', 'replicate', 'switch', 'uniform', 'Replicate term on', [[0, 'off'], [1, 'on']], null, false],
    ['log10_lambda_rep', 'replicate', 'real', 'uniform', 'log_{10} λ_{rep}', null, [-5, 2, 0.1], false],
    ['warmup_frac_rep', 'replicate', 'real', 'uniform', 'Warm-up (share of training)', null, [0, 0.9, 0.01], false],
    ['n_posterior_draws', 'replicate', 'int', 'uniform', 'Posterior draws', null, [4, 1000, 1], false],
    ['hidden_features', 'flow', 'int', 'log', 'Hidden features', null, [1.2041, 3.0103, 0.005], true],
    ['num_transforms', 'flow', 'int', 'uniform', 'Transforms', null, [1, 20, 1], false],
    ['lr', 'optimiser', 'real', 'log', 'Learning rate', null, [-5, -1, 0.05], true],
    ['one_minus_beta1', 'optimiser', 'real', 'log', '1 − β_{1}', null, [-3, -0.3, 0.05], true],
    ['weight_decay', 'optimiser', 'real', 'log', 'Weight decay', null, [-7, -1, 0.1], true],
    ['batch_size_npe', 'optimiser', 'cat', 'uniform', 'Batch size (NPE)', [[128, '128'], [256, '256'], [512, '512'], [1024, '1024'], [2048, '2048']], null, false]
  ].map(function (a) { return { key: a[0], block: a[1], kind: a[2], prior: a[3], label: a[4], levels: a[5], ui: a[6], logUI: a[7] }; });
  var BY = {}; AXES.forEach(function (a) { BY[a.key] = a; });
  var ORDER = AXES.map(function (a) { return a.key; });
  var STR = { loss_type: 1, mining_strategy: 1 };
  var INT = { depth_exponent: 1, block_family: 1, embedding_size: 1, head_fusion: 1, head_pool_ops: 1, dsn_on: 1, rep_on: 1,
              n_posterior_draws: 1, hidden_features: 1, num_transforms: 1, batch_size_npe: 1 };
  var CATOV = { loss_type: 1, mining_strategy: 1, block_family: 1, head_fusion: 1, head_pool_ops: 1, batch_size_npe: 1 };
  var PROV = {
    depth_exponent: 'DSN config.SearchConfig.depth_exponent_range', width_multiplier: 'DSN config.SearchConfig.width_multiplier_range',
    block_family: 'DSN config.SearchConfig.block_family_choices',
    embedding_size: 'DSN config.SearchConfig.embedding_size_range, its upper limit 16 raised to 128 (D-331)',
    head_fusion: 'DSN config.SearchConfig.head_fusion_choices', dropout: 'DSN config.SearchConfig.dropout_range',
    head_pool_ops: 'DSN condition_space.HEAD_POOL_OPS_LEVELS (D-086); pinned at 1 by every campaign unless an override frees it',
    dsn_on: 'campaign switch (plan S5.2)', log10_lambda_dsn: 'plan S5.1, [-3, 1]', loss_type: 'DSN condition_space.LOSS_TYPES',
    mining_strategy: 'DSN condition_space.MINING_STRATEGIES', margin: 'DSN config.SearchConfig.margin_range',
    angular_alpha_deg: 'DSN config.SearchConfig.angular_alpha_deg_range', lambda_sep: 'DSN config.SearchConfig.lambda_sep_range',
    rep_on: 'campaign switch (plan S5.2)', log10_lambda_rep: 'plan S5.1, as lambda_dsn',
    warmup_frac_rep: 'DSN config.SearchConfig.sep_warmup_frac_range', n_posterior_draws: 'plan S5.1: lower bound 4 d_theta',
    hidden_features: 'npe_tune_search.default_space, shape-resolved', num_transforms: 'npe_tune_search.default_space',
    lr: 'npe_tune_search.default_space.learning_rate', one_minus_beta1: 'DSN config.SearchConfig.one_minus_beta1_range',
    weight_decay: 'DSN config.SearchConfig.weight_decay_range', batch_size_npe: 'npe_tune_search.default_space.batch_sizes' };
  var CANON = { log10_lambda_dsn: 0.0, loss_type: 'triplet', mining_strategy: 'hard', margin: 0.2, angular_alpha_deg: 18.0,
                lambda_sep: 0.1, log10_lambda_rep: 0.0, warmup_frac_rep: 0.0, n_posterior_draws: null };
  var ACTIVE = { triplet: ['margin'], joint: ['angular_alpha_deg'], joint_sep: ['angular_alpha_deg', 'lambda_sep'] };
  var DSN_OFF = ['dsn_on', 'log10_lambda_dsn', 'loss_type', 'mining_strategy', 'margin', 'angular_alpha_deg', 'lambda_sep'];
  var REP_OFF = ['rep_on', 'log10_lambda_rep', 'warmup_frac_rep', 'n_posterior_draws'];
  var FIXED = [['stem_width', '16'], ['group_width', '16'], ['GroupNorm', '16 channels per group, at most 32 groups'],
               ['kernels, strides', 'stem 5 / 4, blocks 3 / 2'], ['num_bins', '10'], ['strict_semihard', '1'],
               ['sep_warmup_frac', '0.0'], ['one_minus_beta2', '0.001']];
  function cast(axis, v) { if (STR[axis]) return String(v); if (INT[axis]) return Math.trunc(Number(v)); return Number(v); }
  // Python's repr of a value of an axis (or of a list of them): '0.2', '18.0', 'triplet' quoted, [0, 1]
  function pyr(v, axis) {
    if (Array.isArray(v)) return '[' + v.map(function (x) { return pyr(x, axis); }).join(', ') + ']';
    if (typeof v === 'string') return "'" + v + "'";
    if (typeof v === 'number') { if (axis && (INT[axis] || STR[axis])) return String(Math.trunc(v));
      return Number.isInteger(v) && axis ? v.toFixed(1) : String(v); }
    return JSON.stringify(v);
  }
  function pyrRaw(v) { return Array.isArray(v) ? '[' + v.map(pyrRaw).join(', ') + ']' : (typeof v === 'string' ? "'" + v + "'" : String(v)); }
  function campaigns() {
    function pins(dsn, rep) {
      var p = {};
      if (dsn === 0) DSN_OFF.forEach(function (k) { p[k] = k === 'dsn_on' ? 0 : CANON[k]; });
      if (dsn === 1) p.dsn_on = 1;
      if (rep === 0) REP_OFF.forEach(function (k) { p[k] = k === 'rep_on' ? 0 : CANON[k]; });
      if (rep === 1) p.rep_on = 1;
      p.head_pool_ops = 1;
      return p;
    }
    return {
      'S-A1': { pinned: pins(0, 0), arm: 'A1', note: 'NPE only: both terms off.' },
      'S-A2': { pinned: pins(null, 0), arm: 'A2', note: 'Metric term searched on or off; replicate term off.' },
      'S-A5': { pinned: pins(0, null), arm: 'A5', note: 'Replicate term searched on or off; metric term off.' },
      'S-A2-only': { pinned: pins(1, 0), arm: 'A2', note: 'Arm A2 alone (D-132): the metric term always on.' },
      'S-A5-only': { pinned: pins(0, 1), arm: 'A5', note: 'Arm A5 alone (D-132): the replicate term always on.' },
      'S-A25': { pinned: pins(null, null), arm: 'A25', note: 'Both terms free; budget it separately.' }
    };
  }
  // default_joint_space(p, embedding_dim, d_theta, n_train): the ranges for a problem of this shape
  function defaults(shape) {
    var p = shape.p | 0, E = shape.embedding_dim | 0, dt = shape.d_theta | 0, scale = Math.max(p, E);
    var lo = Math.max(32, 2 * scale), hi = Math.max(lo * 2, 8 * scale);
    lo = Math.min(lo, 64); hi = Math.max(hi, 256);
    var batches = [256, 512, 1024];
    if (shape.n_train) { batches = batches.filter(function (b) { return shape.n_train >= 20 * b; }); if (!batches.length) batches = [256]; }
    var drawsHi = shape.draws_max || 400, problems = [];
    if (dt < 1) problems.push('d_theta must be positive, got ' + dt);
    else if (drawsHi < 4 * dt) problems.push('n_posterior_draws upper bound ' + drawsHi + ' is below the hard lower bound 4 * d_theta = ' + 4 * dt +
      '. Below that bound C_hat_g is rank-deficient and the Cholesky solve fails, so this is not a range to widen downwards -- raise the upper bound instead.');
    return { ranges: {
      depth_exponent: [3, 6], width_multiplier: [1.5, 3.0], block_family: [0, 1], embedding_size: [8, 128], head_fusion: [0, 1],
      dropout: [0.0, 0.3], head_pool_ops: [0, 1], dsn_on: [0, 1], log10_lambda_dsn: [-3.0, 1.0],
      loss_type: ['triplet', 'joint', 'joint_sep'], mining_strategy: ['hard', 'easy_positive', 'easy_pos_semihard_neg'],
      margin: [0.1, 1.0], angular_alpha_deg: [2.0, 20.0], lambda_sep: [1e-3, 1.0], rep_on: [0, 1], log10_lambda_rep: [-3.0, 1.0],
      warmup_frac_rep: [0.0, 0.5], n_posterior_draws: [4 * dt, drawsHi], hidden_features: [lo, hi], num_transforms: [4, 12],
      lr: [1e-4, 2e-3], one_minus_beta1: [1e-2, 1e-1], weight_decay: [1e-5, 1e-2], batch_size_npe: batches },
      problems: problems, rule: { hf: [lo, hi], scale: scale, draws: 4 * dt } };
  }
  // config._check_value("search.space_overrides", "space_overrides", v) on sci/pipeline (block 62c): one value is a hold
  function schema(ov) {
    var bad = 'search.space_overrides: ';
    if (ov === null || typeof ov !== 'object' || Array.isArray(ov)) return bad + 'must be an object axis -> [lo, hi] or [levels]';
    for (var axis in ov) {
      var r = ov[axis];
      if (!/^[a-z0-9_]+$/.test(axis)) return bad + 'axis name ' + pyrRaw(axis) + ' is not [a-z0-9_]+';
      var okv = Array.isArray(r) && r.length >= 1 && r.every(function (x) { return typeof x === 'string' || (typeof x === 'number' && isFinite(x)); });
      if (!okv) return bad + axis + ' must be a non-empty list of values ([lo, hi], [levels], or one value to hold the axis), got ' + pyrRaw(r);
      if (r.length === 2 && typeof r[0] === 'number' && typeof r[1] === 'number' && r[0] > r[1]) return bad + axis + ': lo > hi in ' + pyrRaw(r);
    }
    return null;
  }
  // apply_overrides(spec, overrides): errors as the code raises them; pins and frees as it applies them
  function applyOverrides(ranges, ov, camps) {
    var r = JSON.parse(JSON.stringify(ranges)), C = JSON.parse(JSON.stringify(camps)), errors = [], k;
    for (var axis in ov) {
      var v = ov[axis];
      if (ORDER.indexOf(axis) < 0) { errors.push('space override names no axis of the joint space: ' + pyrRaw(axis)); continue; }
      if (axis === 'dsn_on' || axis === 'rep_on') { errors.push(axis + ' is a campaign switch, not a range'); continue; }
      if (CATOV[axis]) {
        var lv = v.map(function (x) { return cast(axis, x); }), uniq = lv.filter(function (x, i) { return lv.indexOf(x) === i; });
        if (lv.length < 1 || uniq.length !== lv.length) { errors.push(axis + ': levels must be distinct and non-empty, got ' + pyrRaw(v)); continue; }
        var unknown = lv.filter(function (x) { return axis !== 'batch_size_npe' && ranges[axis].indexOf(x) < 0; });
        if (unknown.length) { errors.push(axis + ': level ' + pyr(unknown[0], axis) + ' is not one the space knows (' + pyr(ranges[axis], axis).replace(/^\[/, '(').replace(/\]$/, ')') + ')'); continue; }
        r[axis] = lv;
      } else {
        if (v.length !== 2) { errors.push(axis + ': a numeric override is [lo, hi], got ' + pyrRaw(v)); continue; }
        var lo = cast(axis, v[0]), hi = cast(axis, v[1]);
        if (lo > hi) { errors.push(axis + ': lo > hi in ' + pyrRaw(v)); continue; }
        r[axis] = [lo, hi];
      }
    }
    if (ov.head_pool_ops && ov.head_pool_ops.length >= 2 && !errors.length)
      for (k in C) delete C[k].pinned.head_pool_ops;
    if (!errors.length) for (axis in ov) {
      var one = CATOV[axis] ? r[axis].length === 1 : r[axis][0] === r[axis][1];
      if (one) for (k in C) C[k].pinned[axis] = cast(axis, r[axis][0]);
    }
    return { ranges: r, camps: C, errors: errors };
  }
  function free(camp) { return ORDER.filter(function (a) { return !(a in camp.pinned); }); }
  // joint_space.override_problems(spec, campaign) (block 62a): what makes a campaign's space unusable, as the tuner
  // refuses it before it starts (space_dimensions). Rule (i), the replay: every combination of the campaign's free
  // categorical and switch axes (numeric axes at their lower ends) is canonicalised as canonicalise_config does --
  // dsn_on = 0: the DSN-loss axes take INACTIVE_CANONICAL; dsn_on = 1: the loss hyper-parameters not read by the loss
  // type take theirs (the legality projection moves only strict_semihard); rep_on = 0: the replicate axes take theirs,
  // the draws the spec's lower end -- and a written value outside the axis's range or levels is reported, with the
  // clause that wrote it. Rule (ii), the draws: rep_on can be 1 and the draws' lower end is below 4 d_theta.
  function inside(axis, v, ranges) {
    var r = ranges[axis];
    if (BY[axis].kind === 'cat' || BY[axis].kind === 'switch') return r.map(function (x) { return cast(axis, x); }).indexOf(cast(axis, v)) >= 0;
    return v >= r[0] - 1e-12 && v <= r[1] + 1e-12;
  }
  var CAT_ORDER = ORDER.filter(function (a) { return BY[a].kind === 'cat' || BY[a].kind === 'switch'; });
  function overrideProblems(ranges, camps, name, shape) {
    var c = camps[name], fr = free(c), out = [], written = {}, order = [];
    var cats = fr.filter(function (a) { return CAT_ORDER.indexOf(a) >= 0; });
    var levels = cats.map(function (a) { return a === 'dsn_on' || a === 'rep_on' ? [0, 1] : ranges[a].slice(); });
    var combo = cats.map(function () { return 0; }), n = levels.reduce(function (t, l) { return t * l.length; }, 1);
    var val = function (a, chosen) { if (a in chosen) return chosen[a]; if (a in c.pinned) return c.pinned[a];
      return BY[a].kind === 'cat' ? ranges[a][0] : ranges[a][0]; };
    for (var it = 0; it < n; it++) {
      var chosen = {}; cats.forEach(function (a, i) { chosen[a] = cast(a, levels[i][combo[i]]); });
      var dsn = Number(val('dsn_on', chosen)), rep = Number(val('rep_on', chosen)), lt = String(val('loss_type', chosen));
      var wr = {};
      if (dsn === 0) DSN_OFF.forEach(function (a) { if (a !== 'dsn_on') wr[a] = { v: CANON[a], when: 'dsn_on = 0' }; });
      else ['margin', 'angular_alpha_deg', 'lambda_sep'].forEach(function (a) { if ((ACTIVE[lt] || []).indexOf(a) < 0)
        wr[a] = { v: CANON[a], when: 'loss_type = ' + pyr(lt) + ' (A(' + lt + ') does not read it)' }; });
      if (rep === 0) REP_OFF.forEach(function (a) { if (a !== 'rep_on') wr[a] = { v: a === 'n_posterior_draws' ? ranges[a][0] : CANON[a], when: 'rep_on = 0' }; });
      fr.forEach(function (a) {
        if (!(a in wr)) return;
        var before = a in chosen ? chosen[a] : ranges[a][0], after = cast(a, wr[a].v);
        if (after === before || inside(a, after, ranges)) return;
        var key = pyr(after, a);
        if (!written[a]) { written[a] = { vals: [], by: {} }; order.push(a); }
        if (!written[a].by[key]) { written[a].by[key] = []; written[a].vals.push({ key: key, v: after }); }
        if (written[a].by[key].indexOf(wr[a].when) < 0) written[a].by[key].push(wr[a].when);
      });
      for (var k = combo.length - 1; k >= 0; k--) { combo[k]++; if (combo[k] < levels[k].length) break; combo[k] = 0; }
    }
    var probs = {};
    order.forEach(function (a) {
      var w = written[a], bits = w.vals.map(function (q) { return q.key + ' when ' + w.by[q.key].join(' or '); });
      var desc = BY[a].kind === 'cat' ? 'levels ' + pyr(ranges[a], a) : 'range [' + pyr(ranges[a][0], a) + ', ' + pyr(ranges[a][1], a) + ']';
      (probs[a] = probs[a] || []).push({ rule: 'replay', values: w.vals.map(function (q) { return q.v; }),
        msg: 'the replay writes ' + bits.join('; ') + ', outside its ' + desc + " in this space; the ledger's point would be refused by the optimiser (point_from_config(config_from_point(x)) leaves the space)" });
    });
    var dt = shape.d_theta | 0, repCan = fr.indexOf('rep_on') >= 0 || Number(c.pinned.rep_on) === 1;
    if (repCan && dt >= 1) {
      var lo = 'n_posterior_draws' in c.pinned ? Math.trunc(c.pinned.n_posterior_draws) : Math.trunc(ranges.n_posterior_draws[0]);
      if (lo < 4 * dt) (probs.n_posterior_draws = probs.n_posterior_draws || []).push({ rule: 'draws', values: [4 * dt],
        msg: 'its lower end ' + lo + ' is below 4 * d_theta = ' + 4 * dt + ' (d_theta = ' + dt + ') while rep_on can be 1 in campaign ' + name +
             ": it is the plan's hard bound (S5.1) -- the per-culture covariance C_hat_g of eq. (3h) is singular for S_mc <= d_theta and poorly conditioned close to it" });
    }
    ORDER.forEach(function (a) { (probs[a] || []).forEach(function (q) { out.push({ axis: a, campaign: name, rule: q.rule, values: q.values, msg: q.msg,
      text: name + ': ' + a + ': ' + q.msg }); }); });
    return out;
  }
  function invariants(ranges, camps, names, shape) {
    var out = []; names.forEach(function (n) { out = out.concat(overrideProblems(ranges, camps, n, shape)); }); return out;
  }
  return { AXES: AXES, BY: BY, ORDER: ORDER, PROV: PROV, CANON: CANON, ACTIVE: ACTIVE, FIXED: FIXED, CATOV: CATOV,
           cast: cast, campaigns: campaigns, defaults: defaults, schema: schema, applyOverrides: applyOverrides, free: free,
           invariants: invariants, overrideProblems: overrideProblems, inside: inside, pyr: pyr, pyrRaw: pyrRaw };
}
if (typeof module !== 'undefined') module.exports = builderSpace;
