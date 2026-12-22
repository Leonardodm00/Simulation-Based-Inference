// The Network diagnostics layout on the kit (contract V15 with GD0-GD11; D-238 item 4, D-239, D-240, D-241). The checks
// of the two networks of a model, the encoder and the NPE, on simulations held out from training; it needs only the
// model. Everything here is CONTENT: what each panel draws, its information, its parameters, the run's steps and the
// presets; the shell is the kit's. The NPE / Encoder grouping is the panels' order and the presets (GD2: no heading with
// text).
//
// ONE FORM PER STEP (SPEC, blocks 98 to 102, C1). A drawing, legend, status, count, text or list reads S.results[step], in
// the form below, S.view, S.sel, S.params, and the fields of kit.data below, at the moment it draws. The frame's own
// computation and the application's adapter both return this form. Shares and levels are fractions, parameters are in the
// unit box, N independent observations, S draws of each, M networks, p parameters. "matrix": a flat array, row after row,
// with .shape = [rows, columns]; every other list is a plain array. A value that does not exist is null (NaN in a list).
//   every step   digest: a text that changes with the content (the view's cache key uses it)
//   coverage     ens (51), mem [M lists of 51], on the levels GRID; eps, dev, signed, inside; level, N, S
//   sbc          per [p of {D, out, fam, shape, verdict, steps [[u, F(u) - u]], counts (B)}]; lo, hi (B, counts),
//                binProb (B; the line N binProb is not drawn without it); eps, epsFam, level, famLevel, nOut, nFam, N, S, B
//   tarp         random and x (null: not computed), each {ecp (51), dev, signed, inside, notes}; eps, level, N
//   recovery     q10, q50, q90, theta: matrices (rows drawn, p); inside, bias, rmse (p; the last two in prior sd) over N
//   contraction  c, p10, p90 (p); thr, n (how many c >= thr)
//   local        grid, lo, hi (levels); obs [{obs, cls (place in the classes), rhat, inside, p}]; k, level, classParameter
//   logprob      ens (rows), members [M lists] in nats; meanEns, meanMem (M), nOut
//   spectrum     ev (E, shares), reff, n, frac, E
//   embedding    scores [[3]], held (3), cls (places in classes), classes, from, classParameter; ari, sil; theta: matrix
//                (points, p) or null (colour by a parameter)
//   info         eig (p), thr, n
//   replicate    counts, edges, median (of log10 T / p_eff), pairs, nNonpositive, corrected; T, peff, log10 (no drawing)
//   kit.data     model {name, placeholder, parameters [{id, name, symbol, unit, range}]}; classParameter (the parameter whose
//                thirds are the classes, or null); embeddingDim; heldout {N}; training {members [{epoch, train, val, best,
//                stop}], epochs, patience (null: unknown)} or null; search {rows [{id, nll, status}], chosen} or null; card
//                {rows [{head, k, v, min (the first layer that shows it)}]} or null
// A value that is missing leaves its panel empty, with the reason in the picture, the status and the information (`WANTS`).
//
// The blocks between the two marks of the application's build (_CUT in sbitool/web/pages/src/build_pages.py) make the frame's
// illustrative data, and the build cuts them: there the steps have no computation and nothing here makes a number.
function kitLayout(kit) {
  var GRID = [];                                          // the levels of the coverage curves
  for (var gi = 0; gi <= 50; gi++) GRID.push(gi / 50);
  var FM = kit.fmt, DR = kit.draw();
  function num(v) { return typeof v === 'number' && isFinite(v); }
  var UNDEF = 'not defined';                              // a statistic that does not exist is never written as 0
  function pct(v) { return num(v) ? FM.level(v) : UNDEF; }     // a level, a share: "95 %", "97.5 %"
  function pct1(v) { return num(v) ? FM.pct(v, 1) : UNDEF; }   // a held variance: one decimal (U7)
  function f(v, d) { return num(v) ? FM.num(v, d) : UNDEF; }
  // the model's parameters, none before a model is set
  function pars() { return (kit.data.model && kit.data.model.parameters) || []; }
  function rangeOf(k) { return (pars()[k] && pars()[k].range) || [0, 1]; }
  function phys(k, u) { var r = rangeOf(k); return r[0] + u * (r[1] - r[0]); }
  function unitOf(k) { return (pars()[k] && pars()[k].unit) || ''; }
  function at(m, i, k) { return m[i * m.shape[1] + k]; }       // row i, column k of a matrix
  function countWord(n) { return ['no', 'one', 'two', 'three', 'four', 'five', 'six'][n] || String(n); }
  // the training and the search as the model file holds them, the model's card
  function modelPart(name, S) {
    var v = kit.data[name];
    // @illustrative
    if (v && v.byExample) return v.byExample[S.example || 'calibrated'];
    // @end
    return v || null;
  }
  // the parameter in focus: the selected one (a click on the SBC overview or a row of the list "Parameters"), else the
  // parameter the classes are made of, else the first
  function classParameter() { var k = kit.data.classParameter; return num(k) ? k : null; }
  function chosen(S) { var ids = Object.keys(S.sel || {}).filter(function (i) { return /^par:/.test(i); }); return ids.length ? +ids[ids.length - 1].slice(4) : classParameter() || 0; }
  var LIST_TOOL = { id: 'params', icon: 'focus', label: 'Parameter in focus', opens: 'paramlist' };
  var WHY_RUN = { tag: 'docs', text: 'The project\u2019s deck pack, G.6: the search\u2019s objective is the held-out NLL; the curves are what the removed Training step showed (RESULTS_LAYOUTS_WHAT_TO_SHOW.md, section 1).' };
  var SRC_COV = [{ tag: 'kb', text: 'Deistler et al. 2025, Simulation-based inference: a practical guide (preprint), sec. 3.4, Fig. 7c, App. A5.', doi: '10.48550/arXiv.2508.12939' }, { tag: 'kb', text: 'Hermans et al. 2022, A trust crisis in simulation-based inference? Your posterior approximations can be unfaithful, TMLR.' }, { tag: 'docs', text: 'hpc/npe_diagnostics.py expected_coverage; hpc/npe_local.py hpd_values.' }];
  var SRC_SBC = [{ tag: 'kb', text: 'Deistler et al. 2025, Simulation-based inference: a practical guide (preprint), Fig. 7c, App. A5.', doi: '10.48550/arXiv.2508.12939' }, { tag: 'abstract', text: 'Modr\u00e1k et al. 2025, Simulation-based calibration checking for Bayesian computation: the choice of test quantities shapes the power of the test, Bayesian Analysis.', doi: '10.1214/23-BA1404' }, { tag: 'docs', text: 'hpc/npe_diagnostics.py simulation_based_calibration and _rank_uniformity (the names of the shapes).' }];
  var nets = function (S, n) { return S.C.cat(n); };       // the colours of n networks
  // LEVELS AND SHARES ([orchestrator] convention): a FRACTION in the configuration file (0.95), shown and typed as a
  // percentage. The ONE place of the conversion: until the kit's `display: {factor: 100, unit: '%'}` lands the
  // parameter held the percentage (LEVEL_PCT = true); since kit 7cf31e2 it holds the fraction with that display.
  var LEVEL_PCT = false;
  function frac(v) { return LEVEL_PCT ? v / 100 : v; }
  function levelParam(id, name, key, def, opts, range, step) { var k = LEVEL_PCT ? 100 : 1, r6 = function (x) { return +(x * k).toFixed(6); };
    var q = { id: id, name: name, unit: LEVEL_PCT ? '%' : '', kind: 'float', range: [r6(range[0]), r6(range[1])], step: r6(step), options: opts.map(function (v) { return { v: r6(v), label: FM.level(v) }; }), default: r6(def), key: key };
    if (!LEVEL_PCT) q.display = { factor: 100, unit: '%' }; return q; }
  var LV = [0.9, 0.95, 0.99], LR = [0.5, 0.999];
  // The explanation of each parameter (U13, `params[].explain`): `plain` for every layer, `formal` from Standard, every
  // symbol introduced. Which texts rest on a source and which on own reasoning: README.md, "Explanations of the parameters".
  var PARAM_EXPLAIN = {
    split: { plain: 'Which held-out simulations every check is computed on: the test split or the calibration split. Both were kept out of training, so their true parameters are known and were never seen by the networks.',
      formal: ['The held-out set {(\u03b8*_{n}, x_{n})}, n = 1, ..., N: \u03b8*_{n} the true parameter vector of simulation n, x_{n} its simulated data, N the number of observations (here N/2 true vectors, two replicates each).'] },
    draws: { plain: 'How many posterior samples are drawn for each held-out observation, shared equally among the networks. More samples make the ranks and the coverage finer and the checks less noisy, and take longer.',
      formal: ['S draws \u03b8^{(s)} ~ q(\u03b8 | x_{n}), s = 1, ..., S, for each observation x_{n}; q is the ensemble\u2019s posterior, the equal-weight mixture of its M networks, each contributing S/M draws.'] },
    cov_level: { plain: 'How wide the grey band around the diagonal of the coverage curve is. At 95 %, a well-calibrated posterior stays inside the band 95 times in 100; a higher level widens the band and flags less.',
      formal: ['Band: C(\u03b3) = \u03b3 \u00b1 \u03b5, with \u03b5 = sqrt(ln(2 / (1 - L)) / (2N)) the Dvoretzky-Kiefer-Wolfowitz half-width; L the level, N the number of observations, C(\u03b3) the share of observations whose truth lies in the credible region of level \u03b3.'] },
    sbc_bins: { plain: 'How many bars the rank histogram of one parameter has. Fewer bars hold more observations each and show less noise; the curve beside the histogram does not depend on this choice.',
      formal: ['B equal bins over the ranks {0, ..., S}; the rank r_{nk} counts the draws of parameter k below its true value \u03b8*_{nk}. Under calibration each bin\u2019s count is Bin(N, 1/B): N trials of probability 1/B.'] },
    sbc_level: { plain: 'How wide the band of each parameter\u2019s rank check is: a curve or bar outside it is flagged. A higher level flags less often.',
      formal: ['For the curve F_{k}(u) - u: the half-width \u03b5 = sqrt(ln(2 / (1 - L)) / (2N)); F_{k} is the empirical distribution of the rank fractions u_{nk} = (r_{nk} + 0.5) / (S + 1), L the level.', 'For the histogram: the (1 - L)/2 and (1 + L)/2 quantiles of Bin(N, 1/B).'] },
    sbc_family: { plain: 'How sure the verdict on all parameters together is. With many parameters a few fall outside their band by chance, so the family is judged with a wider band.',
      formal: ['The half-width sqrt(ln(2P / (1 - L)) / (2N)): the DKW band at the level L corrected by Bonferroni over the P parameters; the family passes when every F_{k}(u) - u stays inside it.'] },
    tarp_level: { plain: 'How wide the grey band around the TARP curve is, read as for expected coverage.',
      formal: ['The DKW band \u00b1 sqrt(ln(2 / (1 - L)) / (2N)) around the diagonal for the empirical distribution of the TARP fractions f_{n}: the share of draws closer to a reference point \u03b8^{r}_{n} than the truth \u03b8*_{n} is; L the level.'] },
    con_thr: { plain: 'From which contraction on a parameter counts as informed by the data: 0 means the posterior is as wide as the prior, 1 that the data pin the parameter down.',
      formal: ['Parameter k is informed when c_{k} \u2265 t, with c_{k} = 1 - E_{n}[Var(\u03b8_{k} | x_{n})] / Var(\u03b8*_{k}): the posterior variance averaged over the observations against the prior variance of the true values; t this threshold.'] },
    lct_k: { plain: 'How many neighbouring held-out simulations (nearest in the encoder\u2019s summary) the local check averages over. Few: truly local but noisy; many: smooth but no longer local.',
      formal: ['The k nearest observations kNN(z_{o}) to the observation o in the embedding, z the encoder\u2019s output, by Euclidean distance; the local coverage r_{\u03b1}(z_{o}) = (1/k) \u03a3 over n \u2208 kNN(z_{o}) of 1[h_{n} \u2264 \u03b1], h_{n} the HPD level of the truth of n.'] },
    lct_level: { plain: 'How wide the band of the local check is, over all its credibility levels together. A higher level flags less often.',
      formal: ['At each level \u03b1 of the grid, the binomial quantiles of Bin(k, \u03b1) / k, at the level L corrected by Bonferroni over the G levels of the grid: (1 - L) / (2G) in each tail.'] },
    var_frac: { plain: 'The share of the summary\u2019s variance the effective-rank panel counts directions up to: how many directions of the encoder\u2019s output are needed to hold that share.',
      formal: ['The smallest n with \u03a3_{i \u2264 n} \u03bb_{i} / \u03a3_{i} \u03bb_{i} \u2265 v: \u03bb_{1} \u2265 ... \u2265 \u03bb_{E} the eigenvalues of Cov(z), z \u2208 R^{E} the encoder\u2019s output, v this share.'] },
    info_thr: { plain: 'From which value a combination of the parameters counts as informed by the summary in the information spectrum.',
      formal: ['The count of generalised eigenvalues \u03bc_{i} of Cov_{n}(E[\u03b8 | x_{n}]) against Cov(\u03b8*) with \u03bc_{i} > t: the spread of the posterior means over the observations against the prior spread of the truths; t this threshold.'] },
    rep_correct: { plain: 'Whether the replicate statistic removes the part that comes only from estimating each posterior with a finite number of draws. On: the target is reached by a calibrated posterior whatever the number of draws.',
      formal: ['On: T = \u0394^{T} (2 C)^{-1} \u0394 - d / S; off: T = \u0394^{T} (2 C)^{-1} \u0394. \u0394 the difference of the two replicates\u2019 posterior means, C the mean of their posterior covariances, d the number of parameters, S the draws per observation.'] } };
  function withExplain(ps) { ps.forEach(function (q) { q.explain = PARAM_EXPLAIN[q.id]; }); return ps; }

  var L = {
    id: 'diagnostics', name: 'Network diagnostics', section: 'diagnostics', configPath: 'project/sbitool.json',
    topbar: { items: [] },
    get model() { return kit.data.model || { name: '', parameters: [] }; },
    // GD4 / GD7: every parameter of a computation, with its key (all proposed: the pipeline's schema has no diagnostics section)
    params: withExplain([
      { id: 'split', name: 'Held-out set', unit: '', kind: 'choice', options: [{ v: 'test', label: 'Test split' }, { v: 'calibration', label: 'Calibration split' }], default: 'test', key: 'diagnostics.heldout.set' },
      { id: 'draws', name: 'Posterior draws per observation', unit: 'draws', kind: 'int', range: [50, 100], step: 50, stepOnly: true, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }], default: 100, key: 'diagnostics.draws.per_observation' },
      levelParam('cov_level', 'Coverage band level', 'diagnostics.coverage.band_level', 0.95, LV, LR, 0.001),
      { id: 'sbc_bins', name: 'Rank histogram bins', unit: '', kind: 'int', range: [5, 40], step: 1, options: [{ v: 10, label: '10' }, { v: 20, label: '20' }], default: 10, key: 'diagnostics.sbc.bins' },
      levelParam('sbc_level', 'SBC band level', 'diagnostics.sbc.band_level', 0.99, LV, LR, 0.001),
      levelParam('sbc_family', 'Family level (all parameters)', 'diagnostics.sbc.family_level', 0.95, LV, LR, 0.001),
      levelParam('tarp_level', 'TARP band level', 'diagnostics.tarp.band_level', 0.95, LV, LR, 0.001),
      { id: 'con_thr', name: 'Informed above', unit: '', kind: 'float', range: [0, 0.5], step: 0.01, options: [{ v: 0.05, label: '0.05' }, { v: 0.1, label: '0.10' }, { v: 0.2, label: '0.20' }], default: 0.05, key: 'diagnostics.contraction.threshold' },
      { id: 'lct_k', name: 'Neighbours of the local check', unit: '', kind: 'int', range: [10, 100], step: 1, options: [{ v: 25, label: '25' }, { v: 50, label: '50' }, { v: 100, label: '100' }], default: 50, key: 'diagnostics.local.n_neighbors' },
      levelParam('lct_level', 'Local band level', 'diagnostics.local.band_level', 0.95, LV, LR, 0.001),
      levelParam('var_frac', 'Share of variance to reach', 'diagnostics.embedding.variance_fraction', 0.9, [0.8, 0.9, 0.95], [0.5, 0.99], 0.01),
      { id: 'info_thr', name: 'Direction informed above', unit: '', kind: 'float', range: [0.01, 0.5], step: 0.01, options: [{ v: 0.05, label: '0.05' }, { v: 0.1, label: '0.10' }, { v: 0.2, label: '0.20' }], default: 0.05, key: 'diagnostics.information.threshold' },
      { id: 'rep_correct', name: 'Finite-draw correction', unit: '', kind: 'bool', default: true, key: 'diagnostics.replicate.correct_mc' }]),
    // GD6: the run's checklist, in the chain's order (what a step returns: the form at the top)
    steps: [
      { id: 'coverage', group: 'npe', name: 'Expected coverage', short: 'Expected coverage', needs: [], params: ['split', 'draws', 'cov_level'], route: 'both', ms: 900 },
      { id: 'sbc', group: 'npe', name: 'SBC', short: 'SBC', needs: [], params: ['split', 'draws', 'sbc_bins', 'sbc_level', 'sbc_family'], route: 'both', ms: 1100 },
      { id: 'tarp', group: 'npe', name: 'TARP coverage', short: 'TARP coverage', needs: [], params: ['split', 'draws', 'tarp_level'], route: 'both', ms: 900 },
      { id: 'recovery', group: 'npe', name: 'Parameter recovery', short: 'Recovery', needs: [], params: ['split', 'draws'], route: 'both', ms: 700 },
      { id: 'contraction', group: 'npe', name: 'Contraction per parameter', short: 'Contraction', needs: [], params: ['split', 'draws', 'con_thr'], route: 'both', ms: 600 },
      { id: 'local', group: 'npe', name: 'Local calibration', short: 'Local calibration', needs: ['coverage'], params: ['lct_k', 'lct_level'], route: 'both', ms: 800 },
      { id: 'logprob', group: 'npe', name: 'Held-out log-probability', short: 'Log-probability', needs: [], params: ['split'], route: 'both', ms: 500 },
      { id: 'spectrum', group: 'encoder', name: 'Effective rank', short: 'Effective rank', needs: [], params: ['split', 'var_frac'], route: 'both', ms: 500 },
      { id: 'embedding', group: 'encoder', name: 'Embedding of held-out simulations', short: 'Embedding', needs: [], params: ['split'], route: 'both', ms: 700 },
      { id: 'info', group: 'encoder', name: 'Information spectrum', short: 'Information', needs: [], params: ['split', 'draws', 'info_thr'], route: 'both', ms: 600 },
      { id: 'replicate', group: 'encoder', name: 'Replicate consistency', short: 'Replicates', needs: [], params: ['split', 'draws', 'rep_correct'], route: 'both', ms: 700 }],
    stepGroups: [{ id: 'npe', name: 'NPE', links: [] }, { id: 'encoder', name: 'Encoder', links: [] }],
    // the list "Parameters": the model's parameters, the one in focus selected (a row's click); its value the SBC gap
    popovers: [{ id: 'paramlist', title: 'Parameter in focus', width: 280, blocks: [{ kind: 'text', text: function (S) { return S.pname(chosen(S)) + ' in focus'; } },
      { kind: 'list', rows: function (S) { var R = S.results.sbc; return pars().map(function (q, k) { var one = R && R.per && R.per[k], out = one && one.out;
        return { id: 'par:' + k, color: out ? DR.flagged(S) : k === chosen(S) ? S.C.ink : S.C.muted, name: q.name, value: one ? 'gap ' + f(one.D, 3) + (out ? ', ' + (one.shape || UNDEF) : '') : (q.unit || ''), selectIds: ['par:' + k] }; }); } }] }],
    // the NPE / Encoder grouping: presets and the panels' order (GD2: no heading with text)
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side2-two', slots: { s1: 'coverage', s2: 'spectrum', s3: 'sbcgrid', s4: 'recovery' } },
      { id: 'calibration', title: 'NPE: calibration', min: 1, arrangement: 'side2-two', slots: { s1: 'coverage', s2: 'tarp', s3: 'sbcgrid', s4: 'sbc' } },
      { id: 'accuracy', title: 'NPE: accuracy', min: 1, arrangement: 'two-columns', slots: { s1: 'recovery', s2: 'contraction' } },
      { id: 'networks', title: 'NPE: networks and local', min: 2, arrangement: 'side2-two', slots: { s1: 'logprob', s2: 'trials', s3: 'curves', s4: 'local' } },
      { id: 'encoder', title: 'Encoder', min: 1, arrangement: 'two-columns', slots: { s1: 'spectrum', s2: 'embedding' }, dims: { embedding: 2 } },
      { id: 'encoder-all', title: 'Encoder in full', min: 2, arrangement: 'side2-two', slots: { s1: 'spectrum', s2: 'info', s3: 'embedding', s4: 'replicate' }, dims: { embedding: 3 } }],
    // the application takes from these only `why` and `fixes`, for the engine's problem of the same id ("<name>:<key>")
    problems: function (S) { var out = [], P = S.params, N = (kit.data.heldout || {}).N; if (!num(N)) return out;
      if (N / P.sbc_bins < 20) out.push({ id: 'Few observations per bin:diagnostics.sbc.bins', severity: 'advice', name: 'Few observations per bin', line: 'about ' + Math.round(N / P.sbc_bins) + ' per rank bin', cause: 'sbc_bins',
        what: 'With ' + P.sbc_bins + ' bins the ' + N + ' held-out observations give about ' + Math.round(N / P.sbc_bins) + ' per bin.', why: 'Advice (own reasoning, following the common rule of about twenty per bin): the band widens and the histogram shows noise; the run accepts it. The ECDF beside it does not depend on the bins.',
        fixes: [{ label: 'Use 10 bins', patch: { sbc_bins: 10 } }] });
      if (P.lct_k > N / 4) out.push({ id: 'A wide neighbourhood:diagnostics.local.n_neighbors', severity: 'advice', name: 'A wide neighbourhood', line: P.lct_k + ' of ' + N + ' observations per local estimate', cause: 'lct_k',
        what: 'The local check averages over the ' + P.lct_k + ' nearest held-out observations in the embedding.', why: 'Advice (own reasoning): a neighbourhood of more than a quarter of the set is no longer local; the run accepts it.', fixes: [{ label: 'Use 50 neighbours', patch: { lct_k: 50 } }] });
      return out; },
    panels: [
      // ---------------------------------------------------------------- NPE
      { id: 'coverage', title: 'Expected coverage', shape: 'free', step: 'coverage', params: ['split', 'draws', 'cov_level'],
        more: [{ id: 'members', name: 'Networks', options: [{ v: true, label: 'Shown' }, { v: false, label: 'Hidden' }], default: true, min: 2 }],
        legend: function (S) { var L = [{ name: 'ensemble', color: S.C.ink, form: 'line' }]; if (S.layer >= 2 && S.view.members) nets(S, S.results.coverage.mem.length).forEach(function (c, j) { L.push({ name: 'network ' + (j + 1), color: c, form: 'line' }); });
          L.push({ name: pct(S.results.coverage.level) + ' band', color: S.C.muted, form: 'band' }); return L; },
        status: function (S) { var R = S.results.coverage; return R.inside ? { kind: 'ok', reason: 'Coverage follows the diagonal: largest gap ' + f(R.dev, 2) + ', inside the band of \u00b1' + f(R.eps, 2) + '.' } : { kind: 'flag', reason: 'Flagged: coverage ' + (R.signed < 0 ? 'below' : 'above') + ' the diagonal (largest gap ' + f(R.dev, 2) + ', band \u00b1' + f(R.eps, 2) + ').' }; },
        draw: function (ctx, r, S, Dr) { var R = S.results.coverage; return curvePlot(ctx, r, S, Dr, R.ens, R.eps, 'empirical coverage', S.layer >= 2 && S.view.members ? R.mem : null); },
        info: { result: function (S) { var R = S.results.coverage; return R.inside ? 'Coverage follows the diagonal (largest gap ' + f(R.dev, 2) + ', band \u00b1' + f(R.eps, 2) + '): on average the credible regions are neither too narrow nor too broad.'
            : 'Coverage ' + (R.signed < 0 ? 'below' : 'above') + ' the diagonal (largest gap ' + f(R.dev, 2) + ', band \u00b1' + f(R.eps, 2) + '): the credible regions hold the true values ' + (R.signed < 0 ? 'less often than they claim: too narrow (overconfident) or shifted (biased); SBC says which parameters.' : 'more often than they claim: too broad (conservative).'); },
          what: { plain: 'For every held-out simulation the true parameters are known. For each credibility level, the share of simulations whose true parameters lie inside the posterior\u2019s highest-density region of that level. A calibrated posterior holds the truth exactly as often as it claims.',
            formal: 'For observation n, the HPD level of the truth is h_{n} = (1/S) sum_{s} 1[q(\u03b8^{(s)} | x_{n}) >= q(\u03b8*_{n} | x_{n})] over S posterior draws; the curve is C(gamma) = (1/N) sum_{n} 1[h_{n} <= gamma], against the diagonal C = gamma. Band: the DKW half-width sqrt(ln(2 / (1 - level)) / (2N)).' },
          read: ['Good: the curve stays inside the grey band around the diagonal.', 'Below the diagonal: the credible regions are too small for how often they miss: overconfident, or shifted. Above: too broad, conservative.',
            'It is one number per level for the whole posterior: it cannot say which parameter is wrong (SBC can), and it passes a posterior that ignores the data altogether (contraction and TARP with data-dependent references can tell).',
            'Every global check is a necessary condition only: passing all of them does not prove the posterior right.'],
          estimator: 'The ensemble\u2019s density is the equal-weight mixture of the networks\u2019; each network\u2019s curve uses its own draws and density.', code: 'hpc/npe_diagnostics.py expected_coverage; hpc/npe_local.py hpd_values', keys: 'coverage.ens, mem, eps, dev, signed',
          sources: SRC_COV } },
      { id: 'sbcgrid', title: 'SBC, every parameter', shape: 'wide', step: 'sbc', params: ['split', 'draws', 'sbc_level', 'sbc_family'], selects: true,
        count: function (S) { var k = Object.keys(S.sel || {}).filter(function (i) { return /^par:/.test(i); }); return k.length ? S.pname(+k[k.length - 1].slice(4)) + ' selected' : null; },
        legend: function (S) { return [{ name: 'within the band', color: S.C.accent, form: 'line' }, { name: 'outside the band', color: DR.flagged(S), form: 'line' }, { name: pct(S.results.sbc.level) + ' band', color: S.C.muted, form: 'band' }]; },
        status: function (S) { var R = S.results.sbc; return R.nFam === 0 ? { kind: 'ok', reason: f(R.nOut, 0) + ' of ' + R.per.length + ' marginals outside their band; as a family consistent with uniform ranks.' } : { kind: 'flag', reason: 'Flagged: ' + f(R.nOut, 0) + ' of ' + R.per.length + ' marginals outside their band; as a family, not uniform.' }; },
        draw: function (ctx, r, S, Dr) { return gridPlot(ctx, r, S, Dr, S.results.sbc); },
        info: { result: function (S) { var R = S.results.sbc, out = [], sh = {}; R.per.forEach(function (q, k) { if (q.out) { var w = q.shape || UNDEF; out.push(S.pname(k)); sh[w] = (sh[w] || 0) + 1; } });
            return f(R.nOut, 0) + ' of ' + R.per.length + ' marginals outside the ' + pct(R.level) + ' band' + (out.length ? ' (' + out.slice(0, 6).join(', ') + (out.length > 6 ? ', \u2026' : '') + '; ' + Object.keys(sh).map(function (s) { return sh[s] + ' ' + s; }).join(', ') + ')' : '') + '; as a family ' + (R.nFam ? 'not uniform' : 'consistent with uniform ranks') + ' (corrected for ' + R.per.length + ' tests at ' + pct(R.famLevel) + ').'; },
          what: { plain: 'For each parameter, where its true value falls among the posterior\u2019s draws (its rank), over all held-out simulations. If the posterior is right, every rank is equally likely: the ranks\u2019 cumulative distribution follows the uniform one. Each small plot shows the difference from the uniform, with the band of chance.',
            formal: 'r_{nk} = sum_{s} 1[\u03b8^{(s)}_{k} < \u03b8*_{nk}] in {0, ..., S}; u_{nk} = (r_{nk} + 0.5) / (S + 1); each plot is F_{k}(u) - u, F_{k} the ECDF of the u_{nk}; band +- sqrt(ln(2 / (1 - level)) / (2N)); the family uses the level corrected by Bonferroni over the parameters.' },
          read: ['Good: every curve inside its band.', 'An S-shaped curve (down then up) means the truth often falls at the extremes of the draws: that marginal is too narrow. The reverse: too broad. A curve that stays on one side: the marginal is shifted (biased).',
            'Click a plot to select its parameter: the one-parameter SBC and the recovery panels follow it.', 'It checks each parameter alone: wrong correlations pass, and so does a posterior that ignores the data (it equals the prior and is calibrated).'],
          estimator: 'Mid-rank fractions (the pipeline jitters them for its KS test); the shape is named by the pipeline\u2019s rule on their mean and spread.', code: 'hpc/npe_diagnostics.py simulation_based_calibration', keys: 'sbc.per[k].D, steps, shape; sbc.eps, epsFam',
          sources: SRC_SBC } },
      { id: 'sbc', title: 'SBC, one parameter', shape: 'wide', min: 1, step: 'sbc', params: ['sbc_bins', 'sbc_level'],
        tools: [LIST_TOOL],
        legend: function (S) { return [{ name: 'counts within the band', color: S.C.accent, form: 'band' }, { name: 'outside', color: DR.flagged(S), form: 'band' }, { name: pct(S.results.sbc.level) + ' band', color: S.C.muted, form: 'band' }]; },
        status: function (S) { var q = S.results.sbc.per[chosen(S)]; return q.out ? { kind: 'flag', reason: 'Flagged: ' + S.pname(chosen(S)) + '\u2019s ranks leave the band: ' + (q.shape || UNDEF) + '.' } : { kind: 'ok', reason: S.pname(chosen(S)) + '\u2019s ranks stay inside the band.' }; },
        draw: function (ctx, r, S, Dr) { return sbcPair(ctx, r, S, Dr, S.results.sbc, chosen(S)); },
        info: { result: function (S) { var R = S.results.sbc, k = chosen(S), q = R.per[k]; return S.pname(k) + ': ' + (q.out ? 'ranks outside the ' + pct(R.level) + ' band (largest gap ' + f(q.D, 3) + '): ' + (q.shape || UNDEF) + '.' : 'ranks uniform within the ' + pct(R.level) + ' band (largest gap ' + f(q.D, 3) + ', band \u00b1' + f(R.eps, 3) + ').'); },
          what: { plain: 'The ranks of one parameter\u2019s true value among the draws, as a histogram (left) and as the cumulative distribution minus the uniform one (right).', formal: 'Histogram: counts of r_{nk} in B equal bins over {0, ..., S}; band: the binomial (1 - level)/2 and (1 + level)/2 quantiles of Bin(N, 1/B). Right: F_{k}(u) - u with the DKW band.' },
          read: ['Good: bars within the grey band, the curve within its band.', 'U-shaped bars: too narrow. Bars heaped in the middle: too broad. Bars rising to one side: biased (heaped at the low ranks, the posterior sits above the truth).', 'The bins change the histogram\u2019s noise, not the test on the right.'],
          estimator: 'Counts per bin of r * B / (S + 1); binomial quantiles of Bin(N, 1/B).', code: 'hpc/npe_diagnostics.py simulation_based_calibration', keys: 'sbc.per[k].counts, steps; sbc.lo, hi, eps',
          sources: SRC_SBC } },
      { id: 'tarp', title: 'TARP coverage', shape: 'free', min: 1, step: 'tarp', params: ['split', 'draws', 'tarp_level'],
        legend: function (S) { return [{ name: 'ensemble', color: S.C.ink, form: 'line' }, { name: pct(S.results.tarp.level) + ' band', color: S.C.muted, form: 'band' }]; },
        status: function (S) { var T = S.results.tarp, R = T.random, base = ' The pipeline has the function, npe_diagnostics.tarp; whether its runs record the curve is not verified, so the run computes it.';
          return R.inside ? { kind: 'ok', reason: 'The curve follows the diagonal (largest gap ' + f(R.dev, 2) + ', band \u00b1' + f(T.eps, 2) + ').' + base } : { kind: 'flag', reason: 'Flagged: the curve leaves the band (largest gap ' + f(R.dev, 2) + ').' + base }; },
        draw: function (ctx, r, S, Dr) { var T = S.results.tarp; return curvePlot(ctx, r, S, Dr, T.random.ecp, T.eps, 'expected coverage (TARP)', null); },
        info: { result: function (S) { var T = S.results.tarp, R = T.random; return R.inside ? 'The TARP curve follows the diagonal (largest gap ' + f(R.dev, 2) + ', band \u00b1' + f(T.eps, 2) + ').' : 'The TARP curve leaves the band (largest gap ' + f(R.dev, 2) + '): ' + (R.signed < 0 ? 'too narrow or shifted.' : 'too broad.'); },
          what: { plain: 'A coverage check that needs only the draws, not the posterior\u2019s density: for each simulation, how many draws lie closer to a reference point than the true value does.', formal: 'f_{n} = (1/S) sum_{s} 1[||\u03b8^{(s)} - \u03b8^{r}_{n}|| < ||\u03b8*_{n} - \u03b8^{r}_{n}||]; the curve is the ECDF of the f_{n} against the diagonal, with the DKW band.' },
          read: ['Good: the curve inside the band around the diagonal; it reads like expected coverage.', 'With reference points drawn at random, as here, TARP cannot see a posterior that ignores the data; with references that depend on the observation it can, which HPD coverage cannot.',
            'Whether the pipeline\u2019s runs record this curve is not verified: the run computes it here.'],
          estimator: 'Random reference points, uniform on the unit box (the pipeline\u2019s random mode, the points given).', code: 'hpc/npe_diagnostics.py tarp', keys: 'tarp.ecp, eps, dev',
          sources: [{ tag: 'kb', text: 'Lemos et al. 2023, Sampling-based accuracy testing of posterior estimators for general inference, ICML, sec. 3, 4.3, Fig. 4-5.' }, { tag: 'docs', text: 'hpc/npe_diagnostics.py tarp (its docstring on reference points that depend on the observation).' }] } },
      { id: 'recovery', title: 'Parameter recovery', shape: 'square', step: 'recovery', params: ['split', 'draws'],
        tools: [LIST_TOOL],
        legend: function (S) { return [{ name: 'posterior median', color: S.C.accent, form: 'dot' }, { name: '80 % interval', color: S.C.muted, form: 'line' }, { name: 'median equal to the truth', color: S.C.ink, form: 'line' }]; },
        status: function (S) { var R = S.results.recovery, k = chosen(S), b = R.bias[k]; return Math.abs(b) >= 0.15 ? { kind: 'flag', reason: 'Flagged: ' + S.pname(k) + '\u2019s medians are off by ' + f(b, 2) + ' prior sd on average.' } : { kind: 'ok', reason: S.pname(k) + ': medians off by ' + f(b, 2) + ' prior sd on average.' }; },
        draw: function (ctx, r, S, Dr) { return recoveryPlot(ctx, r, S, Dr, S.results.recovery, chosen(S)); },
        info: { result: function (S) { var R = S.results.recovery, k = chosen(S), b = R.bias[k]; return S.pname(k) + ': the 80 % intervals hold ' + pct((R.inside || [])[k]) + ' of the true values (80 % expected); the medians are off by ' + (b >= 0 ? '+' : '') + f(b, 2) + ' prior sd on average' + (Math.abs(b) >= 0.15 ? ' (biased ' + (b > 0 ? 'upward' : 'downward') + ').' : '.'); },
          what: { plain: 'For one parameter, each held-out simulation is a dot: the posterior\u2019s median against the true value, with its 80 % interval. Good inference puts the dots on the diagonal with short intervals.', formal: 'median and 10th to 90th percentiles of the S draws of \u03b8_{k} (linear quantiles), against \u03b8*_{nk}; offset = mean(median - \u03b8*) / sd_{prior}, sd_{prior} = 1 / sqrt(12) of the range.' },
          read: ['On the diagonal with short intervals: the parameter is recovered. Flat across the range: the data do not inform it (see contraction).', 'Dots shifted off the diagonal: bias. Intervals that miss the diagonal more than one time in five: too narrow.', 'One dot per true parameter vector (the first of its two replicates); the shares are over all observations.'],
          estimator: 'numpy.quantile, linear, of the ensemble\u2019s draws; the values shown in the parameter\u2019s range.', code: 'the bundle\u2019s simulated metrics (sim_metrics)', keys: 'recovery.q10, q50, q90, t, inside, bias, rmse',
          sources: [{ tag: 'kb', text: 'Deistler et al. 2025, Simulation-based inference: a practical guide (preprint), Fig. 8-10.', doi: '10.48550/arXiv.2508.12939' }, { tag: 'own', text: 'The layout of this panel.' }] } },
      { id: 'contraction', title: 'Contraction per parameter', shape: 'free', min: 1, step: 'contraction', params: ['con_thr'],
        legend: function (S) { return [{ name: 'informed', color: S.C.accent, form: 'dot' }, { name: 'below ' + f(S.results.contraction.thr, 2), color: S.C.muted, form: 'dot' }, { name: '10th to 90th percentile over the observations', color: S.C.accent, form: 'line' }]; },
        status: function (S) { var R = S.results.contraction; return { kind: 'ok', reason: f(R.n, 0) + ' of ' + R.c.length + ' parameters informed (contraction at least ' + f(R.thr, 2) + ').' }; },
        draw: function (ctx, r, S, Dr) { var R = S.results.contraction, ord = R.c.map(function (c, k) { return k; }).sort(function (a, b) { return R.c[b] - R.c[a]; });
          return Dr.intervals(ctx, r, S, { rows: ord.map(function (k) { return { id: 'par:' + k, name: S.pname(k), lo: Math.max(-0.2, R.p10[k]), mid: R.c[k], hi: Math.min(1, R.p90[k]), color: R.c[k] >= R.thr ? S.C.accent : S.C.muted }; }), x: { lo: -0.2, hi: 1, name: 'contraction', unit: '' }, ref: { v: R.thr } }); },
        info: { result: function (S) { var R = S.results.contraction, kmin = R.c.indexOf(Math.min.apply(null, R.c)); return f(R.n, 0) + ' of ' + R.c.length + ' parameters informed (contraction at least ' + f(R.thr, 2) + '); the least, ' + S.pname(kmin) + ' (' + f(R.c[kmin], 2) + ').'; },
          what: { plain: 'How much narrower the posterior is than the prior, parameter by parameter: 0 when the data say nothing about it, 1 when they fix it.', formal: 'c_{k} = 1 - E_{n}[Var(\u03b8_{k} | x_{n})] / Var(\u03b8*_{k}), the posterior variance from the draws, the prior variance from the true values.' },
          read: ['High: the data inform the parameter. Near 0: the posterior is the prior.', 'It is not a calibration check: an overconfident posterior has a high contraction too. Read it with coverage and SBC.', 'Rows are ordered by contraction; the line spans the 10th to 90th percentile over the observations.'],
          estimator: 'Per axis, as the pipeline computes it.', code: 'hpc/npe_diagnostics.py posterior_contraction', keys: 'contraction.c, p10, p90, thr',
          sources: [{ tag: 'docs', text: 'SBI_PIPELINE.md sec. 10.' }, { tag: 'kb', text: 'Deistler et al. 2025, Simulation-based inference: a practical guide (preprint), Fig. 10g.', doi: '10.48550/arXiv.2508.12939' }] } },
      { id: 'logprob', title: 'Held-out log-probability', shape: 'free', min: 2, step: 'logprob', params: ['split'],
        legend: function (S) { var L = [{ name: 'ensemble', color: S.C.ink, form: 'line' }]; nets(S, S.results.logprob.members.length).forEach(function (c, j) { L.push({ name: 'network ' + (j + 1), color: c, form: 'line' }); }); return L; },
        status: function (S) { var R = S.results.logprob, best = Math.max.apply(null, R.meanMem); return { kind: 'ok', reason: 'Ensemble ' + f(R.meanEns, 1) + ' nats; networks ' + f(Math.min.apply(null, R.meanMem), 1) + ' to ' + f(best, 1) + '.' }; },
        draw: function (ctx, r, S, Dr) { var R = S.results.logprob, c = nets(S, R.members.length); return Dr.ecdf(ctx, r, S, { series: [{ v: R.ens, color: S.C.ink, name: 'ensemble' }].concat(R.members.map(function (v, j) { return { v: v, color: c[j], name: 'network ' + (j + 1) }; })), x: { name: 'log q(\u03b8* | x)', unit: 'nats' } }); },
        info: { result: function (S) { var R = S.results.logprob, best = Math.max.apply(null, R.meanMem); return 'Ensemble ' + f(R.meanEns, 1) + ' nats; networks ' + f(Math.min.apply(null, R.meanMem), 1) + ' to ' + f(best, 1) + (R.meanEns >= best ? ': the ensemble scores above every network.' : ': the ensemble scores below its best network.'); },
          what: { plain: 'How much probability each network, and the ensemble, gives to the true parameters of the held-out simulations, as a cumulative distribution over the simulations. Higher is better; the search chose its architecture by this number.', formal: 'log q_{j}(\u03b8*_{n} | x_{n}) for network j and log((1/M) sum_{j} q_{j}(\u03b8*_{n} | x_{n})) for the ensemble; the panel shows their ECDFs over n.' },
          read: ['Curves to the right are better. An ensemble at or right of its best network is the usual case.', 'A network far to the left of the others is a poor member.', 'A high value does not mean calibrated: an overconfident posterior can score well on most simulations and badly on a few (the curve\u2019s left tail).'],
          estimator: 'The density of each network (and of the equal-weight mixture) at the truth.', code: 'run records; the flow\u2019s log_prob', keys: 'logprob.ens, members, meanEns, meanMem', sources: [WHY_RUN] } },
      { id: 'local', title: 'Local calibration', shape: 'wide', min: 2, step: 'local', params: ['lct_k', 'lct_level'],
        legend: function (S) { var O = S.results.local.obs, c = S.C.cat(O.length); return O.map(function (o) { return { name: 'observation ' + (o.obs + 1) + ', class ' + (o.cls + 1), color: c[o.cls], form: 'line' }; }).concat([{ name: pct(S.results.local.level) + ' band, ' + f(S.results.local.k, 0) + ' neighbours', color: S.C.muted, form: 'band' }]); },
        status: function (S) { var R = S.results.local, n = R.obs.filter(function (o) { return o.inside; }).length; return n === R.obs.length ? { kind: 'ok', reason: 'Experimental. The local coverage stays inside the band at all ' + countWord(n) + ' observations.' } : { kind: 'flag', reason: 'Experimental. Flagged: the local coverage leaves the band at ' + (R.obs.length - n) + ' of ' + R.obs.length + ' observations.' }; },
        draw: function (ctx, r, S, Dr) { return localPlot(ctx, r, S, Dr, S.results.local); },
        info: { result: function (S) { var R = S.results.local, n = R.obs.filter(function (o) { return o.inside; }).length; return 'Experimental. At ' + n + ' of ' + R.obs.length + ' observations the local coverage stays inside the band of ' + f(R.k, 0) + ' neighbours.'; },
          what: { plain: 'Calibration near one observation instead of on average: the HPD levels of its nearest held-out simulations (in the encoder\u2019s embedding) should be spread evenly. Three observations are shown, the most central of each class.',
            formal: 'r_{alpha}(z_{o}) = (1/k) sum over n in kNN(z_{o}) of 1[h_{n} <= alpha] at the levels alpha of the grid, against alpha; band: the binomial quantiles of Bin(k, alpha) / k, Bonferroni over the levels.' },
          read: ['Good: each curve inside the band.', 'A curve below the diagonal: near that observation the posterior is too narrow or shifted; above: too broad.', 'Experimental: the pipeline\u2019s null test is not run here, and two of the pipeline\u2019s checks of this method are open.'],
          estimator: 'k-nearest neighbours in the embedding (Euclidean), the fast path of the pipeline\u2019s local coverage test.', code: 'hpc/npe_local.py local_coverage_test', keys: 'local.obs[j].rhat, lo, hi, k',
          sources: [{ tag: 'kb', text: 'Zhao, Dalmasso, Izbicki, Lee 2021, Diagnostics for conditional density models and Bayesian inference algorithms, UAI.' }, { tag: 'kb', text: 'Deistler et al. 2025, Simulation-based inference: a practical guide (preprint), sec. 3.4, Fig. 7d, 10e.', doi: '10.48550/arXiv.2508.12939' }, { tag: 'docs', text: 'hpc/npe_local.py, with two of its checks still open.' }] } },
      { id: 'curves', title: 'Training and validation', shape: 'wide', min: 2,
        availText: 'Loaded from the cluster\u2019s results (the run records of the training); not recomputed here.',
        legend: function (S) { var L = nets(S, modelPart('training', S).members.length).map(function (c, j) { return { name: 'network ' + (j + 1) + ', validation', color: c, form: 'line' }; }); L.push({ name: 'training, every network', color: S.C.muted, form: 'line' }); return L; },
        status: function (S) { var cm = modelPart('training', S).members, rose = cm.filter(roseAfter).length;
          return rose ? { kind: 'flag', reason: 'Flagged: the validation loss rose after its minimum in ' + rose + ' of ' + cm.length + ' networks (overfitting).' } : { kind: 'ok', reason: 'No validation loss rose after its minimum.' }; },
        draw: function (ctx, r, S, Dr) { return curvesPlot(ctx, r, S, Dr, modelPart('training', S)); },
        info: { result: function (S) { var cm = modelPart('training', S).members, withBest = cm.filter(function (m) { return num(m.best); }), bests = withBest.map(function (m) { return m.best; }), rose = cm.filter(roseAfter).length,
            gap = withBest.reduce(function (a, m) { return a + atBest(m, 'val') - atBest(m, 'train'); }, 0) / withBest.length;
            return 'Validation loss lowest at epochs ' + Math.min.apply(null, bests) + ' to ' + Math.max.apply(null, bests) + '; gap to training there ' + f(gap, 1) + ' nats; it rose after its minimum in ' + rose + ' of ' + cm.length + ' networks' + (rose ? ' (overfitting).' : '.'); },
          what: { get plain() { var T = modelPart('training', {}); return 'The loss of each network on its training data and on the validation data, epoch by epoch, as recorded when the model was trained.' + (T && num(T.patience) ? ' Training stops when the validation loss has not improved for ' + T.patience + ' epochs.' : ''); },
            get formal() { var T = modelPart('training', {}); return 'L(epoch) = -(1/n) sum log q(\u03b8 | x) over the training or the validation rows' + (T && num(T.patience) && num(T.epochs) ? '; early stopping with patience ' + T.patience + ' of at most ' + T.epochs + ' epochs' : '') + '; the dot marks each network\u2019s lowest validation loss.'; } },
          read: ['Good: both curves fall and level off together, with a small gap.', 'A validation curve that turns up while the training curve keeps falling: overfitting, which tends to give overconfident posteriors.', 'A large gap at the end with both flat: the network cannot fit the validation data as well (capacity, or a shift between the sets).'],
          estimator: 'Read from the run records; nothing is recomputed.', code: 'the run records (per epoch: train and validation loss)', keys: 'run records: epoch, train_loss, val_loss', sources: [WHY_RUN] } },
      { id: 'trials', title: 'Search trials', shape: 'free', min: 2,
        availText: 'Loaded from the cluster\u2019s results (the search\u2019s ledger); not recomputed here.',
        legend: function (S) { return [{ name: 'trial', color: S.C.muted, form: 'dot' }, { name: 'the trial the networks were refitted from', color: S.C.accent, form: 'dot' }]; },
        status: function (S) { var T = modelPart('search', S); return { kind: 'ok', reason: T.chosen == null ? T.rows.length + ' trials; the file does not say which one was refitted.' : 'Trial ' + T.chosen + ' of ' + T.rows.length + ' was refitted.' }; },
        draw: function (ctx, r, S, Dr) { return trialsPlot(ctx, r, S, Dr, modelPart('search', S)); },
        info: { result: function (S) { var T = modelPart('search', S), c = T.rows.filter(function (q) { return q.id === T.chosen; })[0]; return T.rows.length + ' trials; ' + (c ? 'the networks were refitted from trial ' + c.id + ' (the lowest held-out loss, ' + f(c.nll, 1) + ' nats per observation).' : 'the file does not say which one the networks were refitted from.'); },
          what: { plain: 'Each trial of the architecture search is one dot: its held-out loss against its order. The search refits the best trial as the ensemble.', formal: 'objective_{i} = held-out NLL of trial i; the refitted trial is argmin_{i} objective_{i}.' },
          read: ['Good: the dots fall over the first trials and settle; the refitted one at the bottom.', 'A best trial among the very last ones: the search may not have converged.'],
          estimator: 'Read from the search\u2019s ledger.', code: 'the search ledger (npe_tune_joint)', keys: 'ledger: trial, objective, refit', sources: [WHY_RUN] } },
      // ---------------------------------------------------------------- Encoder
      { id: 'spectrum', title: 'Effective rank', shape: 'free', step: 'spectrum', params: ['split', 'var_frac'],
        legend: function (S) { return [{ name: 'share of each direction', color: S.C.accent, form: 'dot' }, { name: 'cumulative share', color: S.C.ink, form: 'line' }, { name: 'effective rank', color: S.C.muted, form: 'line' }]; },
        status: function (S) { var R = S.results.spectrum; return R.reff < 1.5 ? { kind: 'flag', reason: 'Flagged: effective rank ' + f(R.reff, 1) + ': the embedding has collapsed.' } : { kind: 'ok', reason: 'Effective rank ' + f(R.reff, 1) + ' of ' + f(R.E, 0) + ': not collapsed.' }; },
        draw: function (ctx, r, S, Dr) { return spectrumPlot(ctx, r, S, Dr, S.results.spectrum); },
        info: { result: function (S) { var R = S.results.spectrum; return 'Effective rank ' + f(R.reff, 1) + ' of ' + f(R.E, 0) + ': ' + (R.reff < 1.5 ? 'the embedding has collapsed.' : 'not collapsed; ' + pct(R.frac) + ' of the variance in ' + f(R.n, 0) + ' directions.'); },
          what: { get plain() { return 'The encoder turns each window into ' + (num(kit.data.embeddingDim) ? kit.data.embeddingDim + ' ' : '') + 'numbers. This shows how their variance over the held-out simulations is shared among directions: many directions in use means the summary is not collapsed.'; }, formal: '\u03bb_{1} >= ... >= \u03bb_{E} the eigenvalues of Cov(z); the share of each, \u03bb_{i} / sum \u03bb, and its cumulative sum; the effective rank (sum \u03bb)^{2} / sum \u03bb^{2}.' },
          read: ['Good: several directions carry variance; the effective rank well above 1.', 'An effective rank near 1: the embedding has collapsed onto a line, and every other check can pass for nothing.', 'A high rank does not mean the directions carry the parameters (the information spectrum and the embedding tell).'],
          estimator: 'The participation ratio of the covariance\u2019s eigenvalues.', code: 'hpc/joint/stage3/joint_diagnostics.py effective_rank', keys: 'spectrum.ev, reff, n',
          sources: [{ tag: 'kb', text: 'Schmitt et al. 2024, Detecting model misspecification in amortized Bayesian inference with neural networks: an extended investigation (preprint), Fig. 8b.', doi: '10.48550/arXiv.2406.03154' }, { tag: 'docs', text: 'witness_usage.md sec. 10.' }] } },
      { id: 'embedding', title: 'Embedding of held-out simulations', shape: 'free', step: 'embedding', params: ['split'], dim: 2,
        tools: [LIST_TOOL], more: [{ id: 'by', name: 'Colour by', options: [{ v: 'class', label: 'Class' }, { v: 'param', label: 'Parameter in focus' }], default: 'class' }],
        legend: function (S) { if (S.view.by === 'param') { var k = chosen(S); return [0, 0.5, 1].map(function (t) { return { name: S.pname(k) + ' ' + f(phys(k, t), 2) + (unitOf(k) ? ' ' + unitOf(k) : ''), color: S.C.seq(t), form: 'dot' }; }); }
          var R = embOf(S), c = S.C.cat(R.classes.length), k0 = R.classParameter; return R.classes.map(function (v, i) { return { name: num(k0) ? 'class ' + (i + 1) + ': ' + S.pname(k0) + ' in its ' + ['lowest third', 'middle third', 'highest third'][v] : 'class ' + v, color: c[i], form: 'dot' }; }); },
        status: function (S) { var R = embOf(S); return { kind: 'ok', reason: 'ARI ' + f(R.ari, 2) + ', silhouette ' + f(R.sil, 2) + ' (logged, never optimised). The three components shown hold ' + pct1(R.held[0] + R.held[1] + R.held[2]) + ' of the variance.' }; },
        view: function (S) { var R = embOf(S), byP = S.view.by === 'param', k = chosen(S), T = R.theta, nc = R.classes.length, cc = S.C.cat(nc), NB = 7;
          var groups = byP ? Array.apply(null, Array(NB)).map(function (x, i) { return { name: S.pname(k) + ' in its ' + (i + 1) + '/' + NB + ' of the range', color: S.C.seq((i + 0.5) / NB) }; }) : R.classes.map(function (v, i) { return { name: classWord(R, i), color: cc[i] }; });
          return { key: 'emb:' + R.digest + ':' + (byP ? 'p' + k : 'c'), comps: ['PC1', 'PC2', 'PC3'], held: R.held,
            pts: R.scores.map(function (q, i) { var g = byP ? Math.min(NB - 1, Math.floor(at(T, i, k) * NB)) : R.cls[i]; return { c: q, g: g, id: 'sim:' + i, name: 'held-out simulation ' + (i + 1) + ', ' + (byP ? S.pname(k) + ' ' + f(phys(k, at(T, i, k)), 2) + (unitOf(k) ? ' ' + unitOf(k) : '') : classWord(R, R.cls[i])) }; }),
            groups: groups, density: null, field: null, paths: [], tail: 0 }; },
        info: { result: function (S) { var R = embOf(S), sep = !num(R.sil) ? 'of unknown separation' : R.sil > 0.25 ? 'well separated' : R.sil > 0.1 ? 'partly separated' : 'not separated';
            return 'ARI ' + f(R.ari, 2) + ', silhouette ' + f(R.sil, 2) + ' (logged, never optimised): the classes are ' + sep + '. The first three components hold ' + R.held.map(pct1).join(', ') + ' of the variance.'; },
          what: { get plain() { var k0 = classParameter(); return 'Each held-out simulation is one point: its embedding reduced to its main directions. Coloured by class' + (k0 !== null && pars()[k0] ? ' (the thirds of the parameter ' + pars()[k0].name + ')' : '') + ' or by one parameter\u2019s true value; points that are close were summarised alike.'; }, formal: 'z_{n} in R^{E} the encoder\u2019s output; the scores on the first principal components of the centred z; ARI of k-means (3 clusters) against the classes; silhouette with the cosine distance.' },
          read: ['Good: the colours change smoothly along the cloud: the embedding orders the simulations by what is inferred.', 'Classes mixed together: the embedding does not separate them (it may still carry other parameters).', 'A projection shows only part of the variance (the axes say how much): distances along a weak component mean little. ARI and silhouette are logged, never optimised: optimising them rewards codes that hold only the labels.'],
          estimator: 'Principal components (numpy eigh of the covariance); k-means (scikit-learn) and the silhouette, as the pipeline logs them.', code: 'hpc/joint/stage3/joint_diagnostics.py cluster_scores', keys: 'embedding.scores, held, cls, ari, sil',
          sources: [{ tag: 'docs', text: 'The project\u2019s deck pack, G.6 (ARI and silhouette as logged, never optimised).' }] } },
      { id: 'info', title: 'Information spectrum', shape: 'free', min: 2, step: 'info', params: ['split', 'draws', 'info_thr'],
        legend: function (S) { return [{ name: 'informed direction', color: S.C.accent, form: 'dot' }, { name: 'below ' + f(S.results.info.thr, 2), color: S.C.muted, form: 'dot' }]; },
        status: function (S) { var R = S.results.info; return { kind: 'ok', reason: f(R.n, 0) + ' of ' + R.eig.length + ' directions above ' + f(R.thr, 2) + '.' }; },
        draw: function (ctx, r, S, Dr) { return eigenPlot(ctx, r, S, Dr, S.results.info); },
        info: { result: function (S) { var R = S.results.info; return f(R.n, 0) + ' of ' + R.eig.length + ' directions carry more than ' + f(R.thr, 2) + ' of the prior variance (descriptive: a linear rank, not a test).'; },
          what: { plain: 'How many independent combinations of the parameters the embedding informs: how much of the prior\u2019s spread the posterior means follow, direction by direction.', formal: 'the generalised eigenvalues of Cov_{n}(E[\u03b8 | x_{n}]) against Cov(\u03b8*), sorted; the count above the threshold.' },
          get read() { var N = (kit.data.heldout || {}).N; return ['Many directions above the line: the summary carries many combinations of the parameters.', 'Few: the embedding informs only a few combinations.', 'Descriptive only: a nonlinear flow can spread the same information over more linear directions; values above 1 come from estimating the covariances on ' + (num(N) ? N + ' ' : 'the held-out ') + 'observations.']; },
          estimator: 'Whitened by the true values\u2019 covariance, as the pipeline does.', code: 'hpc/npe_diagnostics.py information_spectrum', keys: 'info.eig, n, thr',
          sources: [{ tag: 'docs', text: 'SBI_PIPELINE.md sec. 10; the deck pack, sec. D.' }, { tag: 'docs', text: 'hpc/npe_diagnostics.py information_spectrum (its docstring on reading the rank).' }] } },
      { id: 'replicate', title: 'Replicate consistency', shape: 'free', min: 2, step: 'replicate', params: ['split', 'draws', 'rep_correct'],
        status: function (S) { var R = S.results.replicate, m = R.median * Math.LN10; return Math.abs(m) <= 0.2 ? { kind: 'ok', reason: 'Median ratio of T to its target: ' + f(Math.pow(10, R.median), 2) + '.' } : { kind: 'flag', reason: 'Flagged: median ratio of T to its target ' + f(Math.pow(10, R.median), 2) + '.' }; },
        draw: function (ctx, r, S, Dr) { var R = S.results.replicate; return Dr.hist(ctx, r, S, { counts: R.counts, edges: R.edges, color: S.C.accent, x: { name: 'log_{10}(T / p_{eff})', unit: '' }, y: { name: 'pairs', unit: '' }, ref: { v: 0 } }); },
        legend: function (S) { return [{ name: 'pairs of replicates', color: S.C.accent, form: 'band' }, { name: 'target T = p_{eff}', color: S.C.ink, form: 'line' }]; },
        info: { result: function (S) { var R = S.results.replicate, m = R.median * Math.LN10; return 'Median T / p_{eff} = ' + f(Math.pow(10, R.median), 2) + ' over ' + f(R.pairs, 0) + ' pairs: ' + (Math.abs(m) <= 0.2 ? 'the replicates differ as much as their posteriors allow.' : m > 0 ? 'the replicates differ more than their posteriors allow (too narrow).' : 'the replicates differ less than their posteriors allow (too broad).'); },
          what: { plain: 'Two simulations of the same true parameters (two replicates, like two wells of one culture) should give posteriors that differ only as much as their widths allow.', formal: 'T = Delta^{T} (2 C_{bar})^{-1} Delta - d / S (with the finite-draw correction), Delta the difference of the two posterior means, C_{bar} the mean of their covariances; p_{eff} = d - tr(Sigma_{0}^{-1} C_{bar}), Sigma_{0} the box prior\u2019s covariance.' },
          read: ['Good: the histogram centred on 0 (T close to p_{eff}).', 'To the right: the replicates disagree more than the posteriors\u2019 widths allow: too narrow, or the encoder separates replicates of one truth.', 'To the left: too broad.'],
          estimator: 'Posterior moments from the draws of each replicate.', code: 'hpc/joint/replicate_statistic.py replicate_statistic, p_eff_from_trace', keys: 'replicate.T, peff, log10, median',
          sources: [{ tag: 'docs', text: 'SBI_PIPELINE.md sec. 10; the deck pack, sec. D (replicate consistency).' }, { tag: 'docs', text: 'hpc/joint/replicate_statistic.py (eq. 3, 9).' }] } }],
    // D-239: the model's card, its file, the networks, the project (the front page's Model step moved here)
    railPages: [{ kind: 'model', rows: function (S) { var C = modelPart('card', S); if (!C) return [{ k: 'Model', v: 'No description of the model is loaded.' }];
      return C.rows.filter(function (q) { return S.layer >= (q.min || 0); }).map(function (q) { return q.head ? { head: true, k: q.k } : { k: q.k, v: q.v }; }); } }],
    cards: [],
    tourDo: { runLocal: function (k, c) { c._runGo(); },
      pickBiased: function (k) { k.select(['par:2'], 'set'); } },
    tourOk: { ran: function (S) { return 'coverage' in S.results && !!S.ran.coverage && S.ran.coverage.ex === S.example; }, /* run on the example now shown */
      par2: function (S) { return !!(S.sel && S.sel['par:2']); } }
  };
  // ---------------------------------------------------------------- a missing value: an empty panel with its reason
  // what each panel cannot be drawn without: [[what it is, the value]]; a list counts when it holds a number
  function there(v) { if (v == null) return false; if (typeof v !== 'object') return typeof v !== 'number' || isFinite(v); if (v.length === undefined) return true;
    for (var i = 0; i < v.length; i++) if (there(v[i])) return true; return false; }
  function val(o, path) { path.split('.').forEach(function (q) { o = o == null ? undefined : o[q]; }); return o; }
  function every(list, key) { return there(list) && list.every(function (q) { return there(q[key]); }) ? list : null; }
  function step(id, wants) { return function (S) { return wants.map(function (w) { return [w[0], val(S.results[id], w[1])]; }); }; }
  var WANTS = {
    coverage: step('coverage', [['the coverage curve', 'ens'], ['the networks\u2019 curves', 'mem'], ['the band', 'eps'], ['the verdict', 'inside'], ['the side of the gap', 'signed']]),
    sbcgrid: function (S) { var R = S.results.sbc || {}; return [['the parameters\u2019 rank curves', every(R.per, 'steps')], ['their largest gaps', every(R.per, 'D')], ['their verdicts', every(R.per, 'out')], ['the band', R.eps], ['the family\u2019s verdict', R.nFam]]; },
    sbc: function (S) { var R = S.results.sbc || {}, q = (R.per || [])[chosen(S)] || {}; return [['the parameter\u2019s rank counts', q.counts], ['its rank curve', q.steps], ['its largest gap', q.D], ['its verdict', q.out], ['the histogram\u2019s band', there(R.lo) && there(R.hi) ? R.hi : null], ['the curve\u2019s band', R.eps], ['the number of draws', R.S]]; },
    tarp: step('tarp', [['the TARP curve', 'random.ecp'], ['the band', 'eps'], ['the verdict', 'random.inside'], ['the side of the gap', 'random.signed']]),
    recovery: function (S) { var R = S.results.recovery || {}, k = chosen(S); return [['the medians', R.q50], ['the 80 % intervals', there(R.q10) && there(R.q90) ? R.q10 : null], ['the true values', R.theta], ['the parameter\u2019s mean offset', (R.bias || [])[k]]]; },
    contraction: step('contraction', [['the contraction', 'c'], ['its spread', 'p10'], ['its spread', 'p90'], ['the threshold', 'thr']]),
    logprob: step('logprob', [['the ensemble\u2019s log-probabilities', 'ens'], ['the networks\u2019 log-probabilities', 'members']]),
    local: function (S) { var R = S.results.local || {}; return [['the local estimates', every(R.obs, 'rhat')], ['their verdicts', every(R.obs, 'inside')], ['the observations', every(R.obs, 'obs')], ['their classes', every(R.obs, 'cls')], ['the levels', R.grid], ['the band', there(R.lo) && there(R.hi) ? R.lo : null]]; },
    curves: function (S) { var T = modelPart('training', S); return [['the training record (not in this model file)', T && T.members && T.members.some(function (m) { return there(m.val) || there(m.train); }) ? 1 : null]]; },
    trials: function (S) { var T = modelPart('search', S); return [['the search record (not in this model file)', T && T.rows && T.rows.some(function (q) { return num(q.nll); }) ? 1 : null]]; },
    spectrum: step('spectrum', [['the shares of the variance (all embeddings may be equal)', 'ev'], ['the effective rank', 'reff']]),
    embedding: function (S) { var R = S.results.embedding || {}, W = [['the principal components', R.scores], ['the classes', there(R.classes) ? R.cls : null], ['the variance held', R.held]]; if (S.view.by === 'param') W.push(['the true parameter values', R.theta]); return W; },
    info: step('info', [['the information spectrum', 'eig'], ['the threshold', 'thr']]),
    replicate: step('replicate', [['the histogram of the pairs', 'counts'], ['its edges', 'edges'], ['the median ratio', 'median']]) };
  function lack(pid, S) { var out = WANTS[pid](S).filter(function (w) { return !there(w[1]); }).map(function (w) { return w[0]; }).filter(function (w, i, a) { return a.indexOf(w) === i; });
    return out.length ? 'Nothing to draw: missing or not defined: ' + out.join('; ') + '.' : null; }
  function wrapText(ctx, r, S, Dr, t) { ctx.save(); ctx.font = Dr.font(S, 11); ctx.fillStyle = S.C.muted; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; var lines = [''];
    t.split(' ').forEach(function (w) { var l = lines[lines.length - 1], q = l ? l + ' ' + w : w; if (l && ctx.measureText(q).width > r.w - 24) lines.push(w); else lines[lines.length - 1] = q; });
    lines.forEach(function (l, i) { ctx.fillText(l, r.x + r.w / 2, r.y + r.h / 2 + (i - (lines.length - 1) / 2) * 15); }); ctx.restore(); return []; }
  L.panels.forEach(function (p) {
    function guard(o, key, empty) { var own = o[key]; if (own) o[key] = function () { var S = key === 'draw' ? arguments[2] : arguments[0], why = lack(p.id, S); return why ? empty(why, arguments) : own.apply(o, arguments); }; }
    guard(p, 'draw', function (why, a) { return wrapText(a[0], a[1], a[2], a[3], why); });
    guard(p, 'view', function () { return null; });       // the kit leaves the picture empty; the status and the information say why
    guard(p, 'legend', function () { return []; });
    guard(p, 'status', function (why) { return { kind: 'needs', reason: why }; });
    guard(p.info, 'result', function (why) { return why; });
  });
  // @illustrative
  // ---------------------------------------------------------------- THE FRAME'S ILLUSTRATIVE DATA, in the forms above
  // The file diag_data.json (diag_data.py, seeded) holds the pipeline estimators' primary outputs (HPD levels, ranks, TARP
  // fractions, quantiles, contraction, eigenvalues, the replicate statistic, the encoder's spectrum and components) for each
  // held-out set, example and number of draws; SIM[step] turns them into the step's form with the parameters' values. `sim`
  // in a value is the generator's own (the next step's input, the check's): no drawing reads it.
  var D = kit.data, SIM = {};
  function dkw(n, level) { return Math.sqrt(Math.log(2 / (1 - level)) / (2 * n)); }          // simultaneous ECDF band (DKW)
  function binomPpf(q, n, p) { var cdf = 0, lp = n * Math.log(1 - p); for (var k = 0; k <= n; k++) { if (k > 0) lp += Math.log((n - k + 1) / k) + Math.log(p / (1 - p)); cdf += Math.exp(lp); if (cdf >= q - 1e-12) return k; } return n; }
  function ecdfOn(v) { var s = v.slice().sort(function (a, b) { return a - b; }), j = 0, out = []; GRID.forEach(function (g) { while (j < s.length && s[j] <= g + 1e-12) j++; out.push(j / s.length); }); return out; }
  function maxDev(curve) { var m = 0; curve.forEach(function (c, i) { m = Math.max(m, Math.abs(c - GRID[i])); }); return m; }
  function meanDev(curve) { var s = 0; curve.forEach(function (c, i) { s += c - GRID[i]; }); return s / curve.length; }
  function median(v) { var s = v.slice().sort(function (a, b) { return a - b; }), n = s.length; return n % 2 ? s[(n - 1) / 2] : 0.5 * (s[n / 2 - 1] + s[n / 2]); }
  function caseOf(P, ex) { return D.cases[P.split + '/' + ex + '/' + P.draws]; }
  function same(n, v) { var out = []; for (var i = 0; i < n; i++) out.push(v); return out; }
  function matrix(n, p, get) { var m = new Float64Array(n * p); m.shape = [n, p]; for (var i = 0; i < n; i++) for (var k = 0; k < p; k++) m[i * p + k] = get(i, k); return m; }
  function mean(v) { return v.reduce(function (s, x) { return s + x; }, 0) / v.length; }
  function curveOf(e, eps, o) { var dev = maxDev(e); return Object.assign({ dev: dev, signed: meanDev(e), inside: dev <= eps }, o); }
  // the shape of a failed rank test, named by the pipeline's rule (npe_diagnostics._rank_uniformity) on mid-rank fractions
  function shapeOf(mf, ce) { return mf < 0.40 ? 'biased high' : mf > 0.60 ? 'biased low' : ce > 0.27 ? 'too narrow' : ce < 0.23 ? 'too broad' : 'not uniform'; }
  function sbcOf(c, P) {
    var N = c.ranks[0].length, S = c.S, B = P.sbc_bins, lv = frac(P.sbc_level), out = { S: S, N: N, B: B, level: lv, eps: dkw(N, lv), lo: same(B, binomPpf((1 - lv) / 2, N, 1 / B)), hi: same(B, binomPpf(1 - (1 - lv) / 2, N, 1 / B)), binProb: same(B, 1 / B),
      epsFam: Math.sqrt(Math.log(2 * D.P / (1 - frac(P.sbc_family))) / (2 * N)), famLevel: frac(P.sbc_family), per: [] };
    c.ranks.forEach(function (r) {
      var u = r.map(function (x) { return (x + 0.5) / (S + 1); }).sort(function (a, b) { return a - b; }), Dm = 0, pts = [], j = 0, mf = 0, ce = 0, h = [];
      u.forEach(function (x, i) { Dm = Math.max(Dm, (i + 1) / N - x, x - i / N); ce += Math.abs(x - 0.5) / N; });
      r.forEach(function (x) { mf += x / N / S; });
      for (var g = 0; g <= 100; g++) { var x = g / 100; while (j < N && u[j] <= x) j++; pts.push([x, j / N - x]); }
      for (var b = 0; b < B; b++) h.push(0); r.forEach(function (x) { h[Math.floor(x * B / (S + 1))]++; });
      out.per.push({ D: Dm, out: Dm > out.eps, fam: Dm > out.epsFam, shape: shapeOf(mf, ce), verdict: null, steps: pts, counts: h, sim: { mf: mf, ce: ce } });
    });
    out.nOut = out.per.filter(function (q) { return q.out; }).length; out.nFam = out.per.filter(function (q) { return q.fam; }).length;
    return out;
  }
  SIM.coverage = function (P, ex) { var c = caseOf(P, ex), N = c.hpd.length, ens = ecdfOn(c.hpd.map(function (g) { return g / c.S; })), eps = dkw(N, frac(P.cov_level));
    return curveOf(ens, eps, { ens: ens, mem: c.hpd_mem.map(function (a) { return ecdfOn(a.map(function (g) { return g / c.Lm; })); }), eps: eps, level: frac(P.cov_level), N: N, S: c.S, sim: { hpd: c.hpd.map(function (g) { return g / c.S; }), split: P.split } }); };
  SIM.sbc = function (P, ex) { return sbcOf(caseOf(P, ex), P); };
  SIM.tarp = function (P, ex) { var c = caseOf(P, ex), e = ecdfOn(c.tarp.map(function (g) { return g / c.S; })), eps = dkw(c.tarp.length, frac(P.tarp_level));
    return { random: curveOf(e, eps, { ecp: e, notes: [] }), x: null, eps: eps, level: frac(P.tarp_level), N: c.tarp.length }; };
  // drawn: the first of the two replicates of each true vector; the shares are over all observations
  SIM.recovery = function (P, ex) { var c = caseOf(P, ex), T = D.truth[P.split], n = D.N / D.R; function q(name) { return matrix(n, D.P, function (i, k) { return c.rec[name][k][i]; }); }
    return { q10: q('q10'), q50: q('q50'), q90: q('q90'), theta: matrix(n, D.P, function (i, k) { return T[k][i * D.R]; }), N: D.N, inside: c.rec.inside, bias: c.rec.bias, rmse: c.rec.rmse }; };
  SIM.contraction = function (P, ex) { var c = caseOf(P, ex); return { c: c.con.c, p10: c.con.p10, p90: c.con.p90, thr: P.con_thr, n: c.con.c.filter(function (v) { return v >= P.con_thr; }).length }; };
  SIM.local = function (P, ex, R) { var hpd = R.coverage.sim.hpd, E = D.enc[R.coverage.sim.split], k = P.lct_k, q = (1 - frac(P.lct_level)) / 2 / D.lct_grid.length;
    var lo = D.lct_grid.map(function (a) { return binomPpf(q, k, a) / k; }), hi = D.lct_grid.map(function (a) { return binomPpf(1 - q, k, a) / k; });
    var obs = E.picks.map(function (o, j) { var nn = E.nn[j].slice(0, k), rh = D.lct_grid.map(function (a) { return nn.filter(function (i) { return hpd[i] <= a + 1e-12; }).length / k; });
      return { obs: o, cls: j, rhat: rh, inside: rh.every(function (v, i) { return v >= lo[i] - 1e-12 && v <= hi[i] + 1e-12; }), p: null }; });
    return { grid: D.lct_grid, lo: lo, hi: hi, k: k, level: frac(P.lct_level), obs: obs, classParameter: D.k0 }; };
  SIM.logprob = function (P, ex) { var Q = D.lp[P.split + '/' + ex]; return { ens: Q.ens, members: Q.members, meanEns: mean(Q.ens), meanMem: Q.members.map(mean), nOut: 0 }; };
  SIM.spectrum = function (P) { var E = D.enc[P.split], cum = 0, n = 0; for (var i = 0; i < E.ev.length; i++) { cum += E.ev[i]; if (cum >= frac(P.var_frac) - 1e-12) { n = i + 1; break; } }
    return { ev: E.ev, reff: E.reff, frac: frac(P.var_frac), n: n, E: D.E }; };
  SIM.embedding = function (P) { var E = D.enc[P.split], T = D.truth[P.split];
    return { scores: E.scores, held: E.held, cls: E.cls, classes: [0, 1, 2], from: 'thirds of ' + D.model.parameters[D.k0].name, classParameter: D.k0, ari: E.ari, sil: E.sil, theta: matrix(D.N, D.P, function (i, k) { return T[k][i]; }) }; };
  SIM.info = function (P, ex) { var e = caseOf(P, ex).eig; return { eig: e, thr: P.info_thr, n: e.filter(function (v) { return v > P.info_thr; }).length }; };
  SIM.replicate = function (P, ex) { var c = caseOf(P, ex), T = c.rep.T.map(function (t) { return P.rep_correct ? t - D.P / c.S : t; }),
    lr = T.map(function (t, i) { return Math.log(Math.max(t, 1e-12) / c.rep.peff[i]) / Math.LN10; }), B = 24, lo = -1.5, hi = 1.5, cnt = same(B, 0), ed = [];
    for (var b = 0; b <= B; b++) ed.push(lo + (hi - lo) * b / B);
    lr.forEach(function (v) { cnt[Math.floor((Math.max(lo, Math.min(hi - 1e-9, v)) - lo) / (hi - lo) * B)]++; });
    return { counts: cnt, edges: ed, median: median(lr), pairs: T.length, nNonpositive: T.filter(function (t) { return t <= 0; }).length, corrected: P.rep_correct, T: T, peff: c.rep.peff, log10: lr }; };
  L.steps.forEach(function (s) { s.compute = function (P, data, R, ex) { var v = SIM[s.id](P, ex, R); v.digest = JSON.stringify([s.id, ex].concat(s.params.map(function (q) { return P[q]; }), (s.needs || []).map(function (q) { return R[q].digest; }))); return v; }; });
  // what a page takes from the model file and the held-out set
  function cardOf(ex) { var PJ = kit.project, C = PJ.model.card, rows = [], layer = 0, push = function () { Array.prototype.forEach.call(arguments, function (q) { q.min = layer; rows.push(q); }); };
      push({ head: true, k: 'Card' }, { k: 'Fields filled', v: (C.fields - C.todo.length) + ' of ' + C.fields + '; to fill: ' + C.todo.join(', ') });
      C.rows.forEach(function (q) { push({ k: q[0], v: q[1] }); }); C.todo.forEach(function (t) { push({ k: t, v: 'TODO' }); });
      push({ head: true, k: 'Model file' }, { k: 'Name', v: PJ.model.name }, { k: 'File', v: PJ.model.file }, { k: 'sha256', v: C.sha256 }, { k: 'Check', v: C.check }, { k: 'Software', v: C.software }, { k: 'Model builder', v: 'Builder.dc.html' });
      layer = 2; push({ head: true, k: 'By network' }); C.networks.forEach(function (q, j) { var lp = D.lp['test/' + ex].members[j], m = lp ? lp.reduce(function (s, x) { return s + x; }, 0) / lp.length : null; push({ k: q.name, v: 'gate p ' + f(q.gate, 2) + (m == null ? '' : ', mean log q ' + f(m, 2) + ' nats') }); });
      layer = 3; push({ head: true, k: 'Project' }, { k: 'Name', v: PJ.project.name }, { k: 'Folder', v: PJ.project.parent + '/' + PJ.project.name }, { k: 'Configuration', v: C.configuration }, { k: 'Ensemble', v: 'arm ' + C.arm + ' \u00b7 ' + C.networks.length + ' networks' }); C.checks.forEach(function (t, i) { push({ k: 'Check ' + (i + 1), v: t }); });
      return { rows: rows }; }
  function byExample(make) { var o = {}; D.examples.forEach(function (ex) { o[ex] = make(ex); }); return { byExample: o }; }
  D.classParameter = D.k0; D.embeddingDim = D.E; D.heldout = { N: D.N };
  D.training = byExample(function (ex) { return { epochs: D.epochs, patience: D.patience, members: D.curves[ex].map(function (m) { return { epoch: m.val.map(function (v, i) { return i + 1; }), train: m.train, val: m.val, best: m.best, stop: m.stop }; }) }; });
  D.search = { chosen: D.trials.refit, rows: D.trials.obj.map(function (v, i) { return { id: i + 1, nll: v, status: 'complete' }; }) };
  D.card = byExample(cardOf);
  // the example switch and its tour
  L.example = { name: 'Example', default: 'calibrated', options: [{ id: 'calibrated', label: 'Well calibrated' }, { id: 'overconfident', label: 'Overconfident' }, { id: 'biased', label: 'Biased' }] };
  Object.assign(L.tourDo, { exOver: function (k, c) { c.setState({ ex: 'overconfident' }); }, exBiased: function (k, c) { c.setState({ ex: 'biased' }); }, exCal: function (k, c) { c.setState({ ex: 'calibrated' }); } });
  Object.assign(L.tourOk, { over: function (S) { return S.example === 'overconfident'; }, biased: function (S) { return S.example === 'biased'; }, cal: function (S) { return S.example === 'calibrated'; } });
  // @end
  return L;
  // ---------------------------------------------------------------- drawings (they place what the steps computed)
  // the runs of equal values of v: [[first, one past the last]]
  function runsOf(n, same) { var out = [], a = 0; for (var i = 1; i <= n; i++) if (i === n || !same(i - 1, i)) { out.push([a, i]); a = i; } return out; }
  // a line through the points that have a value, broken where one is missing
  function gapLine(ctx, A, xs, ys, col, lw, alpha) { var pts = []; for (var i = 0; i <= xs.length; i++) { if (i < xs.length && num(ys[i])) pts.push([A.sx(xs[i]), A.sy(ys[i])]); else { line(ctx, pts, col, lw, alpha); pts = []; } } }
  function classWord(R, i) { return 'class ' + (num(R.classParameter) ? i + 1 : R.classes[i]); }
  // a network's training record: a loss at its best epoch, and whether the validation loss rose by more than 1 nat after it
  function atBest(m, what) { return m[what][m.epoch.indexOf(m.best)]; }
  function roseAfter(m) { var v = m.val.filter(num); return num(m.best) && v[v.length - 1] - atBest(m, 'val') > 1; }
  function square(Dr, r) { var p = Dr.plot(r), s = Math.max(40, Math.min(p.w, p.h)); return { x: p.x + Math.floor((p.w - s) / 2), y: p.y, w: s, h: s }; }
  function line(ctx, pts, col, lw, alpha) { if (pts.length < 2) return; ctx.save(); ctx.strokeStyle = col; ctx.lineWidth = lw || 1; ctx.globalAlpha = alpha == null ? 1 : alpha; ctx.beginPath(); pts.forEach(function (q, i) { if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); }); ctx.stroke(); ctx.restore(); }
  function fillPoly(ctx, pts, col, alpha) { ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = alpha; ctx.beginPath(); pts.forEach(function (q, i) { if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); }); ctx.closePath(); ctx.fill(); ctx.restore(); }
  function dot(ctx, x, y, rad, col, alpha) { ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = alpha == null ? 1 : alpha; ctx.beginPath(); ctx.arc(x, y, rad, 0, 6.2832); ctx.fill(); ctx.restore(); }
  function clip(ctx, p) { ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y - 1, p.w + 1, p.h + 2); ctx.clip(); }
  // a coverage-type curve: the diagonal, its band, the ensemble (and the networks)
  function curvePlot(ctx, r, S, Dr, y, eps, ylab, mem) {
    var p = square(Dr, r), A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'credibility level', unit: '', ticks: [0, 0.25, 0.5, 0.75, 1] }, y: { lo: 0, hi: 1, name: ylab, unit: '', ticks: [0, 0.25, 0.5, 0.75, 1] } }, S);
    clip(ctx, p); fillPoly(ctx, [[A.sx(0), A.sy(eps)], [A.sx(1 - eps), A.sy(1)], [A.sx(1), A.sy(1)], [A.sx(1), A.sy(1 - eps)], [A.sx(eps), A.sy(0)], [A.sx(0), A.sy(0)]], S.C.muted, 0.16);
    line(ctx, [[A.sx(0), A.sy(0)], [A.sx(1), A.sy(1)]], S.C.muted, 1);
    if (mem) { var c = nets(S, mem.length); mem.forEach(function (m, j) { line(ctx, GRID.map(function (g, i) { return [A.sx(g), A.sy(m[i])]; }), c[j], 1.1, 0.9); }); }
    line(ctx, GRID.map(function (g, i) { return [A.sx(g), A.sy(y[i])]; }), S.C.ink, 2); ctx.restore();
    return GRID.filter(function (g, i) { return i % 5 === 0; }).map(function (g, i) { var x = A.sx(g); return { x0: x - 8, x1: x + 8, y0: p.y, y1: p.y + p.h, id: 'lvl' + i, text: 'level ' + f(g, 1) + ': ' + f(y[i * 5], 2) }; });
  }
  // the overview's cells: rows of at least 56 px, as many columns as that needs (at least those that fit at 78 px)
  function embOf(S) { return S.results.embedding; }
  function gridGeo(w, n, h) { var Lm = 52, Bm = 36, Tm = 6, rowsMax = Math.max(1, Math.floor((h - Tm - Bm) / 56)), cols = Math.max(Math.ceil(n / rowsMax), Math.min(12, Math.floor((w - Lm - 8) / 78))), rows = Math.ceil(n / cols); return { Lm: Lm, Bm: Bm, Tm: Tm, cols: cols, rows: rows }; }
  // the SBC overview: one small plot per parameter, the axes once (on the lower left plot), the band and the reference
  function gridPlot(ctx, r, S, Dr, R) {
    var n = R.per.length, Gg = gridGeo(r.w, n, r.h), Lm = Gg.Lm, Tm = Gg.Tm, Bm = Gg.Bm, cols = Gg.cols, rows = Gg.rows;
    var cw = (r.w - Lm - 8) / cols, ch = (r.h - Tm - Bm) / rows, lim = Math.max(R.eps * 1.5, Math.max.apply(null, R.per.map(function (q) { return q.D; })) * 1.12), tick = [0.02, 0.05, 0.1, 0.2, 0.25].filter(function (t) { return t <= lim * 0.85; }).pop() || 0.02, hits = [];
    var sel = chosen(S);
    R.per.forEach(function (q, k) {
      var row = Math.floor(k / cols), col = k % cols, p = { x: r.x + Lm + col * cw + 4, y: r.y + Tm + row * ch + 4, w: cw - 10, h: ch - 18 };
      var sx = function (u) { return p.x + u * p.w; }, sy = function (v) { return p.y + p.h / 2 - v / lim * p.h / 2; };
      if (row === rows - 1 && col === 0) Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'rank fraction', unit: '', ticks: [0, 0.5, 1] }, y: { lo: -lim, hi: lim, name: 'ECDF minus uniform', unit: '', ticks: [-tick, 0, tick] } }, S);
      else { ctx.save(); ctx.strokeStyle = S.C.hair2 || S.C.line; ctx.lineWidth = 1; ctx.strokeRect(p.x + 0.5, p.y + 0.5, p.w, p.h); ctx.restore(); }
      ctx.save(); ctx.fillStyle = S.C.muted; ctx.globalAlpha = 0.16; ctx.fillRect(p.x + 1, sy(R.eps), p.w - 1, sy(-R.eps) - sy(R.eps)); ctx.restore();
      line(ctx, [[p.x, sy(0)], [p.x + p.w, sy(0)]], S.C.line, 1);
      clip(ctx, p); line(ctx, q.steps.map(function (s) { return [sx(s[0]), sy(s[1])]; }), q.out ? DR.flagged(S) : S.C.accent, q.out ? 1.6 : 1.2); ctx.restore();
      if (k === sel) { ctx.save(); ctx.strokeStyle = S.C.ink; ctx.lineWidth = 1.5; ctx.strokeRect(p.x - 2.5, p.y - 2.5, p.w + 5, p.h + 5); ctx.restore(); }
      ctx.save(); ctx.font = Dr.font(S, 10, q.out || k === sel); ctx.textAlign = 'left'; ctx.textBaseline = 'top'; var lw = ctx.measureText(S.pname(k)).width; ctx.fillStyle = S.C.surface; ctx.globalAlpha = 0.85; ctx.fillRect(p.x + 1, p.y + 1, lw + 4, 13); ctx.globalAlpha = 1; ctx.fillStyle = q.out ? DR.flagged(S) : S.C.ink; ctx.fillText(S.pname(k), p.x + 3, p.y + 2); ctx.restore();   // the name stays readable over its curve
      hits.push({ x0: p.x - 3, y0: p.y - 3, x1: p.x + p.w + 3, y1: p.y + p.h + 3, id: 'par:' + k, text: S.pname(k) + ': largest gap ' + f(q.D, 3) + (q.out ? ', outside the band (' + (q.shape || UNDEF) + ')' : ', inside the band') + '; click to select' });
    });
    return hits;
  }
  // SBC of one parameter: the rank histogram with the binomial band, and the ECDF difference with its band
  function sbcPair(ctx, r, S, Dr, R, k) {
    var q = R.per[k], side = r.w >= 520, half = side ? { a: { x: r.x, y: r.y, w: r.w / 2 - 6, h: r.h }, b: { x: r.x + r.w / 2 + 6, y: r.y, w: r.w / 2 - 6, h: r.h } } : { a: { x: r.x, y: r.y, w: r.w, h: r.h / 2 - 4 }, b: { x: r.x, y: r.y + r.h / 2 + 4, w: r.w, h: r.h / 2 - 4 } };
    var p = Dr.plot(half.a), hmax = Math.max(Math.max.apply(null, R.hi) * 1.15, Math.max.apply(null, q.counts) * 1.08), A = Dr.axes(ctx, p, { x: { lo: 0, hi: R.S + 1, name: 'rank of the true ' + S.pname(k), unit: '', ticks: [0, Math.round(R.S / 2), R.S] }, y: { lo: 0, hi: hmax, name: 'count', unit: '' } }, S), hits = [];
    var bw = (R.S + 1) / q.counts.length, nb = q.counts.length;
    function ends(g) { return [g[0] === 0 ? p.x : A.sx(g[0] * bw), g[1] === nb ? p.x + p.w : A.sx(g[1] * bw)]; }      // from bin to bin, the whole axis at its ends
    ctx.save(); ctx.fillStyle = S.C.muted; ctx.globalAlpha = 0.16; runsOf(nb, function (i, j) { return R.lo[i] === R.lo[j] && R.hi[i] === R.hi[j]; }).forEach(function (g) { var e = ends(g), x0 = e[0] + (g[0] === 0 ? 1 : 0); ctx.fillRect(x0, A.sy(R.hi[g[0]]), e[1] - x0, A.sy(R.lo[g[0]]) - A.sy(R.hi[g[0]])); }); ctx.restore();
    q.counts.forEach(function (c, i) { var x0 = A.sx(i * bw), x1 = A.sx((i + 1) * bw), out = c < R.lo[i] || c > R.hi[i]; ctx.save(); ctx.fillStyle = out ? DR.flagged(S) : S.C.accent; ctx.globalAlpha = 0.7; ctx.fillRect(x0 + 1, A.sy(c), Math.max(1, x1 - x0 - 2), A.sy(0) - A.sy(c)); ctx.restore();
      hits.push({ x0: x0, x1: x1, y0: p.y, y1: p.y + p.h, id: 'bin' + i, text: 'ranks ' + Math.ceil(i * bw) + ' to ' + Math.min(R.S, Math.ceil((i + 1) * bw) - 1) + ': ' + c + (out ? ' (outside the band ' + R.lo[i] + ' to ' + R.hi[i] + ')' : '') }); });
    if (there(R.binProb)) runsOf(nb, function (i, j) { return R.binProb[i] === R.binProb[j]; }).forEach(function (g) { var e = ends(g), y = A.sy(R.N * R.binProb[g[0]]); line(ctx, [[e[0], y], [e[1], y]], S.C.muted, 1); });
    var lim = Math.max(R.eps * 1.5, q.D * 1.15), tick = [0.02, 0.05, 0.1, 0.2, 0.25].filter(function (t) { return t <= lim * 0.85; }).pop() || 0.02, p2 = Dr.plot(half.b);
    var B2 = Dr.axes(ctx, p2, { x: { lo: 0, hi: 1, name: 'rank fraction', unit: '', ticks: [0, 0.5, 1] }, y: { lo: -lim, hi: lim, name: 'ECDF minus uniform', unit: '', ticks: [-tick, 0, tick] } }, S);
    ctx.save(); ctx.fillStyle = S.C.muted; ctx.globalAlpha = 0.16; ctx.fillRect(p2.x + 1, B2.sy(R.eps), p2.w - 1, B2.sy(-R.eps) - B2.sy(R.eps)); ctx.restore();
    line(ctx, [[p2.x, B2.sy(0)], [p2.x + p2.w, B2.sy(0)]], S.C.line, 1);
    clip(ctx, p2); line(ctx, q.steps.map(function (s) { return [B2.sx(s[0]), B2.sy(s[1])]; }), q.out ? DR.flagged(S) : S.C.accent, 1.6); ctx.restore();
    return hits;
  }
  function recoveryPlot(ctx, r, S, Dr, R, k) {
    var p = square(Dr, r), rg = rangeOf(k), n = R.q50.shape[0], i, t, x, y, u = unitOf(k), A = Dr.axes(ctx, p, { x: { lo: rg[0], hi: rg[1], name: 'true ' + S.pname(k), unit: u }, y: { lo: rg[0], hi: rg[1], name: 'posterior median, 80 % interval', unit: u } }, S), hits = [];
    clip(ctx, p); line(ctx, [[A.sx(rg[0]), A.sy(rg[0])], [A.sx(rg[1]), A.sy(rg[1])]], S.C.ink, 1, 0.7);
    for (i = 0; i < n; i++) { x = A.sx(phys(k, at(R.theta, i, k))); line(ctx, [[x, A.sy(phys(k, at(R.q10, i, k)))], [x, A.sy(phys(k, at(R.q90, i, k)))]], S.C.muted, 1, 0.35); }
    for (i = 0; i < n; i++) { t = at(R.theta, i, k); x = A.sx(phys(k, t)); y = A.sy(phys(k, at(R.q50, i, k))); dot(ctx, x, y, 2, S.C.accent, 0.85);
      if (i % 2 === 0) hits.push({ x0: x - 3, x1: x + 3, y0: y - 3, y1: y + 3, id: 'rec' + i, text: 'truth ' + f(phys(k, t), 3) + ', median ' + f(phys(k, at(R.q50, i, k)), 3) + ' [' + f(phys(k, at(R.q10, i, k)), 3) + ', ' + f(phys(k, at(R.q90, i, k)), 3) + ']' }); }
    ctx.restore(); return hits;
  }
  function localPlot(ctx, r, S, Dr, R) {
    var n = R.obs.length, cw = r.w / n, c = S.C.cat(n), hits = [];
    R.obs.forEach(function (o, j) { var cell = { x: r.x + j * cw, y: r.y, w: cw - 6, h: r.h }, p = square(Dr, cell);
      var A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'level', unit: '', ticks: [0, 0.5, 1] }, y: { lo: 0, hi: 1, name: 'local coverage', unit: '', ticks: [0, 0.5, 1] } }, S);
      fillPoly(ctx, R.grid.map(function (g, i) { return [A.sx(g), A.sy(R.hi[i])]; }).concat(R.grid.slice().reverse().map(function (g, i) { return [A.sx(g), A.sy(R.lo[R.grid.length - 1 - i])]; })), S.C.muted, 0.16);
      line(ctx, [[A.sx(0), A.sy(0)], [A.sx(1), A.sy(1)]], S.C.muted, 1);
      line(ctx, R.grid.map(function (g, i) { return [A.sx(g), A.sy(o.rhat[i])]; }), c[o.cls], 1.6);
      R.grid.forEach(function (g, i) { dot(ctx, A.sx(g), A.sy(o.rhat[i]), 2.2, c[o.cls]); });
      hits.push({ x0: p.x, x1: p.x + p.w, y0: p.y, y1: p.y + p.h, id: 'obs' + j, text: 'observation ' + (o.obs + 1) + ', class ' + (o.cls + 1) + (o.inside ? ': inside the band' : ': outside the band') }); });
    return hits;
  }
  function curvesPlot(ctx, r, S, Dr, T) {
    var cm = T.members, lo = Infinity, hi = -Infinity, last = 1, c = nets(S, cm.length);
    cm.forEach(function (m) { var a = m.epoch.length > 7 ? 7 : 0; last = Math.max(last, m.epoch[m.epoch.length - 1]); m.val.slice(a).concat(m.train.slice(a)).forEach(function (v) { if (num(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }); });   // the first seven epochs do not set the axis
    var pad = (hi - lo) * 0.08, p = Dr.plot(r), A = Dr.axes(ctx, p, { x: { lo: 1, hi: num(T.epochs) ? T.epochs : last, name: 'epoch', unit: '' }, y: { lo: lo - pad, hi: hi + pad, name: 'loss', unit: 'nats per observation' } }, S), hits = [];
    clip(ctx, p);
    cm.forEach(function (m) { gapLine(ctx, A, m.epoch, m.train, S.C.muted, 1, 0.7); });
    cm.forEach(function (m, j) { gapLine(ctx, A, m.epoch, m.val, c[j], 1.5); if (!num(m.best)) return; var x = A.sx(m.best), y = A.sy(atBest(m, 'val')); dot(ctx, x, y, 3.2, c[j]);
      hits.push({ x0: x - 4, x1: x + 4, y0: y - 4, y1: y + 4, id: 'net' + j, text: 'network ' + (j + 1) + ': lowest validation loss ' + f(atBest(m, 'val'), 2) + ' at epoch ' + m.best + '; stopped at ' + m.stop }); });
    ctx.restore(); return hits;
  }
  function trialsPlot(ctx, r, S, Dr, T) {
    var known = T.rows.map(function (q) { return q.nll; }).filter(num), lo = Math.min.apply(null, known), hi = Math.max.apply(null, known), pad = (hi - lo) * 0.06, p = Dr.plot(r), n = T.rows.length;
    var A = Dr.axes(ctx, p, { x: { lo: 0.5, hi: n + 0.5, name: 'trial', unit: '' }, y: { lo: lo - pad, hi: hi + pad, name: 'held-out loss', unit: 'nats per observation' } }, S), hits = [];
    T.rows.forEach(function (q, i) { if (!num(q.nll)) return; var v = q.nll, x = A.sx(i + 1), y = A.sy(v), refit = q.id === T.chosen; dot(ctx, x, y, refit ? 4.2 : 2.4, refit ? S.C.accent : S.C.muted, refit ? 1 : 0.8); hits.push({ x0: x - 4, x1: x + 4, y0: y - 4, y1: y + 4, id: 'trial' + q.id, text: 'trial ' + q.id + ': ' + f(v, 2) + (refit ? ' (refitted)' : '') }); });
    return hits;
  }
  function spectrumPlot(ctx, r, S, Dr, R) {
    var p = Dr.plot(r), n = R.ev.length, A = Dr.axes(ctx, p, { x: { lo: 0.5, hi: n + 0.5, name: 'principal direction', unit: '', ticks: [1, 10, 20, 30].filter(function (v) { return v <= n; }) }, y: { lo: 0, hi: 1, name: 'share of the variance', unit: '', ticks: [0, 0.25, 0.5, 0.75, 1] } }, S), cum = 0, hits = [];
    line(ctx, R.ev.map(function (v, i) { cum += v; return [A.sx(i + 1), A.sy(cum)]; }), S.C.ink, 1.4);
    R.ev.forEach(function (v, i) { line(ctx, [[A.sx(i + 1), A.sy(0)], [A.sx(i + 1), A.sy(v)]], S.C.accent, 1.6); dot(ctx, A.sx(i + 1), A.sy(v), 2, S.C.accent); hits.push({ x0: A.sx(i + 1) - 4, x1: A.sx(i + 1) + 4, y0: p.y, y1: p.y + p.h, id: 'pc' + (i + 1), text: 'direction ' + (i + 1) + ': ' + f((100 * v), 1) + ' % of the variance' }); });
    var xr = A.sx(R.reff); line(ctx, [[xr, p.y], [xr, p.y + p.h]], S.C.muted, 1);
    ctx.save(); ctx.font = Dr.font(S, 10); ctx.fillStyle = S.C.ink; ctx.textBaseline = 'middle'; var right = xr > p.x + p.w * 0.6; ctx.textAlign = right ? 'right' : 'left'; Dr.rich(ctx, 'r_{eff} ' + f(R.reff, 1), right ? xr - 4 : xr + 4, p.y + p.h * 0.55, right ? 'right' : 'left'); ctx.restore();
    return hits;
  }
  function eigenPlot(ctx, r, S, Dr, R) {
    var p = Dr.plot(r), n = R.eig.length, top = Math.max(1, Math.ceil(Math.max.apply(null, R.eig) * 4) / 4), A = Dr.axes(ctx, p, { x: { lo: 0.5, hi: n + 0.5, name: 'direction, sorted', unit: '', ticks: [1, 5, 10, 15, 20].filter(function (v) { return v <= n; }) }, y: { lo: 0, hi: top, name: 'share of the prior variance', unit: '' } }, S), hits = [];
    line(ctx, [[p.x, A.sy(R.thr)], [p.x + p.w, A.sy(R.thr)]], S.C.muted, 1);
    R.eig.forEach(function (v, i) { var lo = v <= R.thr, col = lo ? S.C.muted : S.C.accent; line(ctx, [[A.sx(i + 1), A.sy(0)], [A.sx(i + 1), A.sy(v)]], col, 1.4); dot(ctx, A.sx(i + 1), A.sy(v), 2.2, col); hits.push({ x0: A.sx(i + 1) - 4, x1: A.sx(i + 1) + 4, y0: p.y, y1: p.y + p.h, id: 'dir' + (i + 1), text: 'direction ' + (i + 1) + ': ' + f(v, 3) }); });
    return hits;
  }
}
if (typeof module !== 'undefined') module.exports = { kitLayout: kitLayout };
