// The search's space, as hpc/joint/stage4/joint_space.py and hpc/pipeline/config.py define it: the 24 axes, their
// ranges by problem shape (default_joint_space), the campaigns' pins (CAMPAIGNS), the override rules
// (apply_overrides, config._check_value "space_overrides"), and the invariants canonicalise_config needs.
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
    block_family: 'DSN config.SearchConfig.block_family_choices', embedding_size: 'DSN config.SearchConfig.embedding_size_range',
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
    if (drawsHi < 4 * dt) problems.push('n_posterior_draws upper bound ' + drawsHi + ' is below the hard lower bound 4 d_theta = ' + 4 * dt + '.');
    return { ranges: {
      depth_exponent: [3, 6], width_multiplier: [1.5, 3.0], block_family: [0, 1], embedding_size: [8, 16], head_fusion: [0, 1],
      dropout: [0.0, 0.3], head_pool_ops: [0, 1], dsn_on: [0, 1], log10_lambda_dsn: [-3.0, 1.0],
      loss_type: ['triplet', 'joint', 'joint_sep'], mining_strategy: ['hard', 'easy_positive', 'easy_pos_semihard_neg'],
      margin: [0.1, 1.0], angular_alpha_deg: [2.0, 20.0], lambda_sep: [1e-3, 1.0], rep_on: [0, 1], log10_lambda_rep: [-3.0, 1.0],
      warmup_frac_rep: [0.0, 0.5], n_posterior_draws: [4 * dt, drawsHi], hidden_features: [lo, hi], num_transforms: [4, 12],
      lr: [1e-4, 2e-3], one_minus_beta1: [1e-2, 1e-1], weight_decay: [1e-5, 1e-2], batch_size_npe: batches },
      problems: problems, rule: { hf: [lo, hi], scale: scale, draws: 4 * dt } };
  }
  // config._check_value(key, "space_overrides", v): the configuration's schema
  function schema(ov) {
    var bad = 'search.space_overrides ';
    if (ov === null || typeof ov !== 'object' || Array.isArray(ov)) return bad + 'must be an object axis -> [lo, hi] or [levels]';
    for (var axis in ov) {
      var r = ov[axis];
      if (!/^[a-z0-9_]+$/.test(axis)) return bad + 'axis name ' + JSON.stringify(axis) + ' is not [a-z0-9_]+';
      var okv = Array.isArray(r) && r.length >= 2 && r.every(function (x) { return typeof x === 'string' || (typeof x === 'number' && isFinite(x)); });
      if (!okv) return bad + axis + ' must be a list of at least two values, got ' + JSON.stringify(r);
      if (r.length === 2 && typeof r[0] === 'number' && typeof r[1] === 'number' && r[0] > r[1]) return bad + axis + ': lo > hi in ' + JSON.stringify(r);
    }
    return null;
  }
  // apply_overrides(spec, overrides): errors as the code raises them; pins and frees as it applies them
  function applyOverrides(ranges, ov, camps) {
    var r = JSON.parse(JSON.stringify(ranges)), C = JSON.parse(JSON.stringify(camps)), errors = [], k;
    for (var axis in ov) {
      var v = ov[axis];
      if (ORDER.indexOf(axis) < 0) { errors.push('space override names no axis of the joint space: ' + axis); continue; }
      if (axis === 'dsn_on' || axis === 'rep_on') { errors.push(axis + ' is a campaign switch, not a range'); continue; }
      if (CATOV[axis]) {
        var lv = v.map(function (x) { return cast(axis, x); }), uniq = lv.filter(function (x, i) { return lv.indexOf(x) === i; });
        if (lv.length < 1 || uniq.length !== lv.length) { errors.push(axis + ': levels must be distinct and non-empty, got ' + JSON.stringify(v)); continue; }
        var unknown = lv.filter(function (x) { return axis !== 'batch_size_npe' && ranges[axis].indexOf(x) < 0; });
        if (unknown.length) { errors.push(axis + ': level ' + JSON.stringify(unknown[0]) + ' is not one the space knows'); continue; }
        r[axis] = lv;
      } else {
        if (v.length !== 2) { errors.push(axis + ': a numeric override is [lo, hi], got ' + JSON.stringify(v)); continue; }
        var lo = cast(axis, v[0]), hi = cast(axis, v[1]);
        if (lo > hi) { errors.push(axis + ': lo > hi in ' + JSON.stringify(v)); continue; }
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
  // What canonicalise_config needs: a value it writes into a FREE axis must lie inside that axis's range, or the
  // ledger cannot be replayed into the GP (point_from_config; INACTIVE_CANONICAL's invariant, test J27).
  function inside(axis, v, ranges) {
    var r = ranges[axis];
    if (BY[axis].kind === 'cat') return r.indexOf(v) >= 0;
    return v >= r[0] - 1e-12 && v <= r[1] + 1e-12;
  }
  function invariants(ranges, camps, names, shape) {
    var out = [];
    names.forEach(function (n) {
      var c = camps[n], fr = free(c), isFree = function (a) { return fr.indexOf(a) >= 0; };
      var need = {};
      if (isFree('dsn_on')) DSN_OFF.forEach(function (a) { if (a !== 'dsn_on') need[a] = 'the metric term off (dsn_on = 0)'; });
      if (isFree('rep_on')) REP_OFF.forEach(function (a) { if (a !== 'rep_on' && a !== 'n_posterior_draws') need[a] = 'the replicate term off (rep_on = 0)'; });
      var dsnCanBeOn = isFree('dsn_on') || c.pinned.dsn_on === 1;
      if (dsnCanBeOn) {
        var lts = isFree('loss_type') ? ranges.loss_type : [c.pinned.loss_type];
        lts.forEach(function (l) { ['margin', 'angular_alpha_deg', 'lambda_sep'].forEach(function (a) {
          if ((ACTIVE[l] || []).indexOf(a) < 0 && !need[a]) need[a] = 'loss type ' + l + ', which does not read ' + a; }); });
      }
      for (var a in need) if (isFree(a) && !inside(a, CANON[a], ranges))
        out.push({ axis: a, campaign: n, value: CANON[a], why: need[a],
          text: n + ': ' + a + ' must contain ' + JSON.stringify(CANON[a]) + ', the value it takes under ' + need[a] + '; otherwise the search’s ledger cannot be replayed into the GP.' });
    });
    var dt = shape.d_theta | 0, repCanBeOn = names.some(function (n) { var c = camps[n]; return !('rep_on' in c.pinned) || c.pinned.rep_on === 1; });
    if (repCanBeOn && ranges.n_posterior_draws[0] < 4 * dt)
      out.push({ axis: 'n_posterior_draws', campaign: null, value: 4 * dt, text: 'n_posterior_draws must start at 4 d_theta = ' + 4 * dt + ' or above, the code’s hard lower bound (joint_space.py: below it the per-culture covariance C_hat_g of eq. 3h is rank-deficient and its Cholesky solve fails). apply_overrides does not check it.' });
    return out;
  }
  return { AXES: AXES, BY: BY, ORDER: ORDER, PROV: PROV, CANON: CANON, ACTIVE: ACTIVE, FIXED: FIXED, CATOV: CATOV,
           cast: cast, campaigns: campaigns, defaults: defaults, schema: schema, applyOverrides: applyOverrides, free: free,
           invariants: invariants, inside: inside };
}
if (typeof module !== 'undefined') module.exports = builderSpace;
