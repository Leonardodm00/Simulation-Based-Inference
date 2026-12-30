/* adapt.js -- the Network diagnostics page's adapter (specs/SPEC.md block 100, 100.4; the host's side: kit_host.js, whose
 * header gives the form): the records of sbitool/diagnostics.py in the value forms of the frame's layout, which the head of
 * docs/tool/prototype/frames/diagnostics/diag_layout.js lists.
 *
 * Nothing is computed here but the epoch of a network's lowest validation loss and its last epoch (the record holds the
 * curves only). A statistic that does not exist stays null, a list keeps its NaN; what a record does not hold (an array not
 * asked for, a summary field of a later version) is null, and the layout says what is missing.
 *
 * The two views (block G3) ask nothing more of it. The first stage has no run: its step names the card, the stage's button is the
 * card's first ("Load the evaluation") while the step is empty, and "Done" once it is filled; both buttons are the `actions` below,
 * which the host shows as that step's run, with its Cancel. They run on this computer whatever route is chosen: the step cannot
 * be part of a job, so there is no `job` here. In Results the card is read from the step's record (source, label, N, nDrawn, pairs).
 *
 * Pure ASCII, LF only. */
var kitAdapt = (function () {
  var OLD = null;                                     // in the place of a field that an older record does not have
  function list(a) { return a ? Array.prototype.slice.call(a) : null; }
  function rows(a) { if (!a) return null; var n = a.shape[0], m = a.shape[1], out = []; for (var i = 0; i < n; i++) out.push(list(a.subarray(i * m, (i + 1) * m))); return out; }
  function cols(a) { if (!a) return null; var n = a.shape[0], m = a.shape[1], out = []; for (var j = 0; j < m; j++) { var c = new Array(n); for (var i = 0; i < n; i++) c[i] = a[i * m + j]; out.push(c); } return out; }
  function had(v) { return v === undefined ? OLD : v; }
  function flat(a) { return a || null; }              // a matrix goes on as it came: a typed array with its shape
  // the rows of `a` that `keep` names, in their order
  function chosen(a, keep) { var p = a.shape[1], at = [], out, i; for (i = 0; i < a.shape[0]; i++) if (keep(i)) at.push(i);
    out = new Float64Array(at.length * p); at.forEach(function (r, k) { out.set(a.subarray(r * p, (r + 1) * p), k * p); }); out.shape = [at.length, p]; return out; }
  function seen(panel, names) { return function (panels) { return panels.indexOf(panel) >= 0 ? names : []; }; }

  // ---- what is not a step's: the model, its training, its search, its card
  function modelOf(man) { var q = man.parameters, b = q.bounds;
    return { name: man.name, placeholder: false, parameters: q.names.map(function (n, k) { return { id: 'par' + k, name: n, symbol: n, unit: b ? (q.units[k] === '1' ? '' : q.units[k]) : '0 to 1 scale', range: b ? [b[k][0], b[k][1]] : [0, 1] }; }) }; }
  function trainingOf(t) { return t && { members: t.members.map(function (m) { var at = -1;
    m.val_npe.forEach(function (v, i) { if (typeof v === 'number' && (at < 0 || v < m.val_npe[at])) at = i; });
    return { epoch: m.epoch, train: m.npe, val: m.val_npe, best: at < 0 ? null : m.epoch[at], stop: m.epoch.length ? m.epoch[m.epoch.length - 1] : null }; }) }; }
  function searchOf(t) { var s = t && t.search; return s ? { rows: s.trials.map(function (q) { return { id: q.trial_id, nll: q.nll, status: q.status }; }), chosen: s.chosen } : null; }
  var FIELDS = { title: 'Title', scientific_question: 'Scientific question', simulator: 'Simulator', training: 'Training', extraction: 'Extraction', references: 'References', authors: 'Authors', licence: 'Licence', cite: 'How to cite', data: 'Data', software: 'Software', limitations: 'Limitations' };
  function unfilled(v) { return v === 'TODO' || (!!v && typeof v === 'object' && Object.keys(v).some(function (k) { return unfilled(v[k]); })); }
  function said(v) { return v === null || v === undefined ? '' : Array.isArray(v) ? v.map(said).filter(Boolean).join('; ') : typeof v === 'object' ? Object.keys(v).map(function (k) { return said(v[k]); }).filter(Boolean).join(', ') : String(v); }
  function versions(o) { return Object.keys(o || {}).map(function (k) { return k + ' ' + o[k]; }).join(' \u00b7 '); }
  function cardOf(m, project) {
    var h = m.card.header, man = m.manifest, out = [{ head: true, k: 'Card' }], keys = h ? Object.keys(FIELDS).filter(function (k) { return k in h; }) : [], todo = keys.filter(function (k) { return unfilled(h[k]); });
    function add(rows, min) { rows.forEach(function (q) { q.min = min || 0; out.push(q); }); }
    if (!h) add([{ k: 'Card', v: 'The model file\u2019s card cannot be read' }]);
    else add([{ k: 'Fields filled', v: (keys.length - todo.length) + ' of ' + keys.length + (todo.length ? '; to fill: ' + todo.map(function (k) { return FIELDS[k]; }).join(', ') : '') }]
      .concat(['title', 'scientific_question', 'references', 'authors', 'licence', 'cite', 'limitations'].filter(function (k) { return k in h; }).map(function (k) { return { k: FIELDS[k], v: unfilled(h[k]) ? 'TODO' : said(h[k]) || 'none' }; })));
    add([{ k: 'Infers', v: man.p + ' parameters' }, { k: 'Trained on', v: 'simulations, ' + man.M + ' networks, arm ' + man.arm }, { k: 'Reads', v: 'windows of ' + man.W + ' bins' },
      { head: true, k: 'Model file' }, { k: 'Name', v: man.name }, { k: 'File', v: m.bundle.path }, { k: 'sha256', v: m.bundle.sha256 }, { k: 'Check', v: m.check.length ? m.check.join('; ') : 'passed' }, { k: 'Software', v: versions(man.software) }]);
    add([{ head: true, k: 'Project' }, { k: 'Name', v: project.name }, { k: 'Folder', v: project.folder }], 3);
    return { rows: out }; }

  // ---- the steps' records
  var FORM = {
    heldout: function (s, a) { return { source: s.source, label: s.label, heldoutBy: s.heldout_by, N: s.N, nDrawn: s.n_d, n: s.n, nPost: s.n_post, M: s.M, pairs: s.n_pairs, refused: had(s.refused_steps),
      theta: a.theta && a.calib && a.in_box ? chosen(a.theta, function (i) { return a.calib[i] && a.in_box[i]; }) : null }; },
    coverage: function (s, a) { return { ens: list(a.curve), mem: rows(a.curve_members), eps: s.eps, level: s.level, dev: s.dev, signed: s.signed, inside: s.inside, N: s.N, S: s.S }; },
    sbc: function (s, a) { var D = rows(a.diff), C = rows(a.counts);
      return { per: s.per.map(function (q, k) { return { D: q.D, out: q.out, fam: q.fam, shape: q.shape, verdict: q.verdict, steps: D && D[k].map(function (v, i) { return [i / 100, v]; }), counts: C && C[k] }; }),
        lo: list(a.lo), hi: list(a.hi), binProb: had(s.bin_prob), eps: s.eps, epsFam: s.eps_family, level: s.level, famLevel: s.family_level, nOut: s.n_out, nFam: s.n_family, N: s.N, S: s.S, B: s.bins }; },
    tarp: function (s, a) { function one(q, c) { return { ecp: list(c), dev: q.dev, signed: q.signed, inside: q.inside, mode: q.reference_mode, notes: q.notes }; }
      return { random: one(s.random, a.curve_random), x: one(s.x, a.curve_x), eps: s.eps, level: s.level, N: s.N }; },
    recovery: function (s, a) { return { q10: flat(a.q10), q50: flat(a.q50), q90: flat(a.q90), theta: flat(a.theta), inside: s.inside, bias: s.bias, rmse: s.rmse, N: s.N }; },
    contraction: function (s, a) { return { c: list(a.c), p10: list(a.p10), p90: list(a.p90), thr: s.thr, n: s.n_informed }; },
    local: function (s, a) { var C = rows(a.curves); return { grid: list(a.alpha_grid), lo: list(a.lo), hi: list(a.hi), k: s.k, level: s.level, classParameter: had(s.class_parameter), from: s.class_from,
      obs: C && a.picks ? C.map(function (r, j) { return { obs: a.picks[j], cls: j, rhat: r, inside: s.inside[j], p: a.p_value ? a.p_value[j] : null }; }) : null }; },
    logprob: function (s, a) { return { ens: list(a.ens), members: cols(a.members), meanEns: s.mean_ens, meanMem: s.mean_members, nOut: s.n_out_of_box, nBad: s.n_nonfinite }; },
    spectrum: function (s, a) { return { ev: list(a.share), reff: s.r_eff, n: s.n, frac: s.variance_fraction, E: s.d_z }; },
    embedding: function (s, a, record) { return { scores: rows(a.scores), held: s.held, cls: a.cls ? list(a.cls).map(function (c) { return s.classes.indexOf(c); }) : null, classes: s.classes, from: s.class_from, classParameter: had(s.class_parameter), ari: s.ari, sil: s.silhouette, heldout: record.needs['diagnostics:heldout'] || null }; },
    info: function (s, a) { return { eig: list(a.eig), thr: s.thr, n: s.n_above }; },
    replicate: function (s, a) { return { counts: list(a.counts), edges: list(a.edges), median: s.median, pairs: s.n_pairs, nNonpositive: s.n_nonpositive, corrected: s.corrected }; } };

  return { engine: 'diagnostics', layout: 'diagnostics',
    subject: function () { return { subject: null, node: null }; },
    extra: [['diagnostics', 'training', function (c) { return c.model ? {} : null; }]],       // null: without a model it is not asked
    data: function (project, extra, c) { var m = c.model, t = extra[0];
      return { model: m ? modelOf(m.manifest) : null, embeddingDim: m ? m.manifest.d_z : null, training: trainingOf(t), search: searchOf(t), card: m ? cardOf(m, project) : null,
        simulations: project.sources.simulations.map(function (s) { return { v: s.label, label: s.label }; }) }; },
    // the two ways to fill the first step (the card's buttons); each names it, so that the page shows it as that step's run
    actions: {
      load: { engine: 'diagnostics', method: 'load_evaluation', step: 'heldout', folder: { title: 'The evaluation\u2019s folder \u201csamples\u201d', button: 'Load' }, args: function (c, given) { return { path: given.folder }; } },
      compute: { engine: 'diagnostics', method: 'compute_heldout', step: 'heldout', args: function (c, given) { return { simulations: given.bank, rows_per_network: given.rows }; } } },
    // never the draws, the ranks or the HPD levels: nothing draws them
    arrays: { heldout: seen('embedding', ['theta', 'calib', 'in_box']), coverage: ['curve', 'curve_members'], sbc: ['diff', 'counts', 'lo', 'hi'], tarp: ['curve_random', 'curve_x'],
      recovery: seen('recovery', ['q10', 'q50', 'q90', 'theta']), contraction: ['c', 'p10', 'p90'], local: ['alpha_grid', 'curves', 'lo', 'hi', 'p_value', 'picks'], logprob: seen('logprob', ['ens', 'members']),
      spectrum: ['share'], embedding: seen('embedding', ['scores', 'cls']), info: ['eig'], replicate: ['counts', 'edges'] },
    result: function (step, record, a) { var v = FORM[step](record.summary, a, record); v.digest = record.digest; return v; } };
})();
