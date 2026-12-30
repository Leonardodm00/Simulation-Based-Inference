/* adapt.js -- the adapter of the Posteriors page (specs/SPEC.md block 101): the server's records in the forms the layout reads
 * (the head of docs/tool/prototype/frames/posteriors/post_layout.js). Its own form: web/host/kit_host.js.
 *
 * TWO SUBJECTS: the recording's steps are asked of the recording, the node's of the node chosen on its card. The choice is a
 * node's description; "node:<level>:" stands for that level's first node that holds the recording. The engine resolves every
 * choice (nodes.resolve): what it refuses is not chosen, and what an earlier page chose and is gone gives the default node. In a
 * picture off the page the subject may be the node itself.
 *
 * Computed here, because no record holds it: the order of the recording's own panels (by the mixture's spread `mix_sd`, which is
 * the order of its contraction 1 - 12 sd^2), the densities of the histograms from their counts, and the navigator's activity (the
 * mean of the subregions' IFR, in at most BINS bins). Every other number is a record's. A window is named by its subregion and
 * its index; `summaries`, `local` and `gate` are rows of the windows their own record was made from, so without that record their
 * windows have no name and the layout says what is missing. The embeddings and the draws are never asked for: nothing draws them.
 *
 * THE PROBE (kit.data.probe: each electrode's row and column, for the panel Subregions) is the one of the record `windows`
 * (block E7: `probe`, sbitool/panels.py grid of every electrode of the recording), its map of cells listed; when that is null
 * its reason, `probe_why_none`, stands in kit.data.probeWhy. A record made before that block has neither. Its places are then
 * those of Processing's Detection, when it has a record of the recording (its `grid`, the same function's); without one, a
 * recording whose file gives its grid (width, first index) has its electrodes placed by it, row and column the quotient and the
 * rest of (e - first index) / width, as panels.grid does, and the electrodes known are those that the record names: the members
 * of its subregions and those excluded. Otherwise the probe is null and the panel says that it is missing.
 *
 * LEFT OUT OF THE POSTERIOR: `left_out_here` is L_r, the list of THIS recording r (block E2; host/kit_host.js, perRecording).
 *
 * Pure ASCII, LF only. */
var kitAdapt = (function () {
  var RECORDING = ['windows', 'draws', 'gate', 'summaries', 'local', 'ppc'], NO_LOCAL = 'The local calibration cannot run', BINS = 600, COSTED = ['node', 'sample', 'cond', 'ccorr'];
  function plain(a) { return a ? Array.prototype.slice.call(a) : null; }
  function given(v) { return v === undefined ? null : v; }
  function flags(a) { return a ? plain(a).map(function (v) { return !!v; }) : null; }
  // an array of the server as its rows: views of a typed array, or the nested lists a small one comes as; null without it
  function rows(a) { if (!a) return null; if (!a.shape) return a; var n = a.shape[0], m = a.shape[1], out = []; for (var i = 0; i < n; i++) out.push(a.subarray(i * m, (i + 1) * m)); return out; }
  function isNode(s) { return typeof s === 'string' && s.indexOf('node:') === 0; }
  function levelOf(spec) { return spec.split(':')[1]; }

  // ---- the page's own data
  function model(man) { var p = man && man.parameters; if (!p) return null;
    return { name: man.name, placeholder: false, parameters: p.names.map(function (q, k) { return { id: 'par' + k, name: q, symbol: q, unit: p.bounds ? (p.units && p.units[k] !== '1' && p.units[k]) || '' : '0 to 1 scale', range: p.bounds ? p.bounds[k].slice() : [0, 1], log: false }; }) }; }
  function gateOf(man) { var g = man && man.gate; return g ? { alpha: g.alpha, n_null: given(g.n_null), n_rank: given(g.n_rank), level: given(g.level) } : null; }

  // ---- the probe
  function listed(grid) { return grid ? { rows: grid.rows, cols: grid.cols, list: Object.keys(grid.cell).map(function (e) { return { id: +e, row: grid.cell[e][0], col: grid.cell[e][1] }; }) } : null; }
  // lattice: {width, base}, the grid that the recording's own file gives; s: the summary of the record `windows`
  function placed(lattice, s) { var ids = [].concat.apply(s.excluded || [], (s.subregions || []).map(function (q) { return q.members; })).sort(function (a, b) { return a - b; });
    if (!ids.length || ids[0] < lattice.base) return null;
    var list = ids.map(function (e) { var i = e - lattice.base; return { id: e, row: Math.floor(i / lattice.width), col: i % lattice.width }; }); return { rows: 1 + list[list.length - 1].row, cols: lattice.width, list: list }; }

  // the probe as the record `windows` tells it, kept for its recording; nothing where neither it nor the file's grid does
  function told(D, subj, s) { var q = 'probe' in s ? { probe: listed(s.probe), why: given(s.probe_why_none) } : D.lattice ? { probe: placed(D.lattice, s), why: null } : null;
    if (q) { (D.probes = D.probes || {})[subj] = q; D.probe = q.probe; D.probeWhy = q.why; } }

  // ---- the records
  // the partition before any removal; without a state (a record made before block E2) the layout says that it is missing
  function regions(s) { return s.subregions ? s.subregions.map(function (q) { return { index: q.index, center: q.center, members: q.members, state: given(q.state), n: given(q.n_windows) }; }) : null; }
  function places(a) { return a.subregion && a.window_idx && a.t_start_s ? plain(a.subregion).map(function (c, i) { return { w: c + '-' + a.window_idx[i], c: c, k: a.window_idx[i], t0: a.t_start_s[i] }; }) : null; }
  // the windows a record's rows stand for: those of the value it was made from, when that is the one on the page
  function rowsOf(record, need, v) { return v && v.win && record.needs['posteriors:' + need] === v.digest ? v.win : null; }
  function activity(tr) { if (!tr || !tr.length) return null; var K = tr[0].length, n = Math.min(BINS, K), out = []; for (var b = 0; b < n; b++) { var i0 = Math.floor(b * K / n), i1 = Math.floor((b + 1) * K / n), t = 0; tr.forEach(function (r) { for (var i = i0; i < i1; i++) t += r[i]; }); out.push(t / (tr.length * (i1 - i0))); } return out; }
  function density(counts) { var C = rows(counts); return C ? C.map(function (r) { var n = 0, i; for (i = 0; i < r.length; i++) n += r[i]; return Array.prototype.map.call(r, function (c) { return c * r.length / n; }); }) : null; }
  function q3(a, pre) { return a[pre + 'q05'] && a[pre + 'q50'] && a[pre + 'q95'] ? { q05: plain(a[pre + 'q05']), q50: plain(a[pre + 'q50']), q95: plain(a[pre + 'q95']) } : null; }
  function q3rows(a, pre) { var l = rows(a[pre + 'q05']), m = rows(a[pre + 'q50']), h = rows(a[pre + 'q95']); return l && m && h ? l.map(function (r, i) { return { q05: r, q50: m[i], q95: h[i] }; }) : null; }
  // a table (pairs, G, G) whose pair a < b has a's index first, as a function of either order: the first argument's index first
  function byPair(a, p) { if (!a || !a.shape || !p) return null; var G = a.shape[1], H = a.shape[2], made = {};
    return function (i, j) { var x = Math.min(i, j), y = Math.max(i, j), key = i + ',' + j, at = (x * (2 * p - x - 1) / 2 + (y - x - 1)) * G * H, out = made[key], m, n; if (out) return out; out = [];
      if (i < j) for (m = 0; m < G; m++) out.push(a.subarray(at + m * H, at + (m + 1) * H)); else for (n = 0; n < H; n++) { var r = new Float64Array(G); for (m = 0; m < G; m++) r[m] = a[at + m * H + n]; out.push(r); }
      made[key] = out; return out; }; }
  var MAKE = {
    windows: function (s, a) { var tr = rows(a.trace); return { span: s.span_s, clipped: s.span_clipped, win: places(a), x: rows(a.x), dt: 1 / s.fs_ifr_hz, tw: s.window_s, T: s.T_rec, nSub: s.n_sub, trace: tr, activity: activity(tr), subregions: regions(s), nSpan: given(s.n_span), excluded: given(s.excluded) }; },
    draws: function (s, a, record) { var sd = plain(a.mix_sd); return { from: record.needs['posteriors:windows'], nPost: s.n_post, n: s.n, win: places(a), order: sd && sd.map(function (v, j) { return j; }).sort(function (i, j) { return sd[i] - sd[j] || i - j; }) }; },
    gate: function (s, a, record, R) { var w = rowsOf(record, 'windows', R.windows), D = R.draws; if (!w && D && D.win && D.from === record.needs['posteriors:windows']) w = D.win;   // cut again since: the draws of the same windows still name them
      return { win: w && a.gate_T && a.gate_p && a.gate_flag ? w.map(function (q, i) { return Object.assign({}, q, { T: a.gate_T[i], p: a.gate_p[i], flag: !!a.gate_flag[i] }); }) : null, nullT: plain(a.T_null), tCrit: given(s.T_crit), size: s.size_lo === null || s.size_hi === null ? null : { lo: s.size_lo, hi: s.size_hi },
        nFlag: s.n_flagged, n: s.n, share: s.share_flagged, verdict: s.verdict, alpha: s.alpha, level: given(s.level) }; },
    summaries: function (s, a, record, R) { var w = rowsOf(record, 'draws', R.draws), q = q3rows(a, '');
      return { bins: s.bins, hist: density(a.mix_counts), S: q3(a, 'mix_'), perWin: w && q ? q.map(function (v, i) { v.w = w[i].w; return v; }) : null, members: q3rows(a, 'member_'), spread: plain(a.member_spread) }; },
    local: function (s, a, record, R) { var w = rowsOf(record, 'draws', R.draws); return { w: w && w.map(function (q) { return q.w; }), grid: plain(a.alpha_grid), lo: plain(a.lo), hi: plain(a.hi), curves: rows(a.curves), p: plain(a.p_value), inside: flags(a.inside), k: s.k, N: s.N, level: s.level }; },
    node: function (s, a) { return { spec: s.spec, nUsed: s.n_used, nWindows: s.n_windows, nFlagged: s.n_flagged, bestU: plain(a.best_u) }; },
    sample: function (s) { return { spec: s.spec, S: s.S, mixed: s.mixed, reasons: s.reasons, rhatMax: s.rhat_max, essMin: s.ess_min }; },
    structure: function (s, a) { var S = q3(a, ''), V = rows(a.V), M = q3(a, 'mix_'), hist = density(a.mix_counts), r = rows(a.r);
      if (S) Object.assign(S, { sd: plain(a.sd), contraction: plain(a.contraction) }); if (M) M.hist = hist;
      return { spec: s.spec, nDraws: s.S, S: S, hist: density(a.counts), mix: M, lim: a.lim ? rows(a.lim).map(plain) : null, h2: byPair(a.pair_hist, a.r ? r.length : 0), r: r, order: plain(a.order_contraction), aoe: plain(a.order_angular), lam: plain(a.lambda), vec: V && function (k) { return V.map(function (row) { return row[k]; }); }, priorVar: plain(a.prior_var), mixed: s.mixed, reasons: s.reasons }; },
    cond: function (s, a) { var g = rows(a.grid), one = rows(a.one), p = a.u_star ? a.u_star.length : 0, n1 = a.narrow_one, n2 = a.narrow_two;
      return { spec: s.spec, point: s.point, draw: given(s.draw), u: plain(a.u_star), G: s.G, grid: g && function (i) { return g[i]; }, one: one && function (i) { return one[i]; }, two: byPair(a.two, p),
        bad: n1 && n2 ? function (i, j) { if (j === undefined) return !(n1[i] >= s.narrow_min); var x = Math.min(i, j), y = Math.max(i, j); return !(n2[x * (2 * p - x - 1) / 2 + (y - x - 1)] >= s.narrow_min); } : null, nBad: s.n_unresolved, nPairs: s.n_pairs, gridNeeded: given(s.grid_needed), exceeds: given(s.grid_exceeds),
        usable: given(s.draws_usable), mixed: given(s.mixed), reasons: s.reasons }; },   // draws_usable false: the node's draws do not mix; null at the best candidate. A record made before block E3 has `mixed` alone
    ccorr: function (s, a) { return { spec: s.spec, R: rows(a.Rc), N: s.N, unresolved: s.unresolved_share, usable: given(s.draws_usable), mixed: given(s.mixed), reasons: s.reasons }; } };

  // a line of the steps, which a picture off the page (its subject the node itself) does not show: not asked there, where it
  // would be refused for a node whose recordings' draws are stale and the picture with it
  function parts(step, need) { return { engine: 'posteriors', method: 'parts', on: function (c) { return [c.digests.node, c.digests[need], c.digests[step]]; },
    args: function (c) { return !isNode(c.subj) && c.choice && c.S && c.digests[need] ? { subject: c.choice, step: step, params: c.params() } : null; }, form: function (v) { return { done: v.done, n: v.n_units }; } }; }
  var actions = {};
  COSTED.forEach(function (step) { actions['cost_' + step] = { engine: 'posteriors', method: 'expected_cost', on: function (c) { return [c.choice, c.S && c.params(), c.digests.node, c.digests.sample]; }, args: function (c) { return { subject: c.choice, step: step, params: c.params() }; } }; });

  return {
    engine: 'posteriors', layout: 'posteriors', section: 'inference',
    perRecording: { left_out_here: 'inference.left_out_subregions_by_recording' },
    subject: function (c) { var node = c.choice || null, mine = isNode(c.subj);
      if (!c.step) return { subject: mine ? node : c.subj, node: node };
      return RECORDING.indexOf(c.step) >= 0 ? (mine ? null : { subject: c.subj, node: null }) : node ? { subject: node, node: node } : null; },
    choice: { first: [
      ['nodes', 'default_node', function (c) { return isNode(c.subj) ? null : { subject: c.subj }; }],
      ['nodes', 'levels', function (c) { return isNode(c.subj) ? null : {}; }],
      ['nodes', 'nodes_of', function (c) { return isNode(c.subj) ? null : { level: levelOf(c.kept || c.answers[0]) }; }],
      ['nodes', 'resolve', function (c) { if (isNode(c.subj)) return { spec: c.subj }; var spec = c.kept || c.answers[0]; if (!/^node:[^:]*:$/.test(spec)) return { spec: spec };
        var first = c.answers[2].filter(function (n) { return n.subjects.indexOf(c.subj) >= 0; })[0]; return { spec: first ? first.spec : spec }; }]],
      pick: function (c) { return c.answers[3].spec; } },
    extra: [['processing', 'metadata', function (c) { return isNode(c.subj) ? null : { subject: c.subj }; }], ['posteriors', 'problems', function (c) { return isNode(c.subj) ? null : { subject: c.subj }; }],
      { record: ['processing', 'det'], arrays: [], subject: function (c) { return isNode(c.subj) ? null : c.subj; } }],
    data: function (project, extra, c) { var man = c.model && c.model.manifest, x = man && man.extraction, rec = extra[0] && extra[0].recording, own = rec && rec.grid, probe = extra[2] ? listed(extra[2].summary.grid) : null, told = (c.data && c.data.probes || {})[c.subj], no = (extra[1] || []).filter(function (q) { return q.name === NO_LOCAL; })[0];
      return { model: model(man), M: man ? given(man.M) : null, W: man ? given(man.W) : null, window_s: x && man.W ? man.W * x.w_size_s : null, n_sub: x ? given(x.n_subsets) : null, batch_rows: man && man.sample ? given(man.sample.batch_rows) : null, gate: gateOf(man),
        subject: c.recordings.length ? c.recordings[0].subject : null, subjects: c.recordings.map(function (r) { return { id: r.subject, name: r.name, batch: r.label }; }).concat(isNode(c.subj) ? [{ id: c.subj, name: c.answers[3].name, batch: '' }] : []),   // the kit shows no subject that is not listed
        lattice: !probe && own ? { width: own[0], base: own[1] } : null, probe: told ? told.probe : probe, probeWhy: told ? told.why : null,   // told: by the record of the windows, for each recording
        T: rec ? given(rec.duration_s) : null, localWhy: no ? no.line + '. ' + no.what : null }; },
    arrays: { windows: ['subregion', 'window_idx', 't_start_s', 'x', 'trace'], draws: ['subregion', 'window_idx', 't_start_s', 'mix_sd'], gate: ['gate_T', 'gate_p', 'gate_flag', 'T_null'],
      summaries: ['q05', 'q50', 'q95', 'mix_counts', 'mix_q05', 'mix_q50', 'mix_q95', 'member_q05', 'member_q50', 'member_q95', 'member_spread'], local: ['alpha_grid', 'curves', 'lo', 'hi', 'p_value', 'inside'], node: ['best_u'], sample: [],
      structure: ['q05', 'q50', 'q95', 'sd', 'contraction', 'counts', 'mix_counts', 'mix_q05', 'mix_q50', 'mix_q95', 'lim', 'pair_hist', 'r', 'order_contraction', 'order_angular', 'lambda', 'V', 'prior_var'], cond: ['grid', 'one', 'two', 'u_star', 'narrow_one', 'narrow_two'], ccorr: ['Rc'] },
    result: function (step, record, arrays, results, c) { var D = c && c.data; if (step === 'windows' && D) told(D, c.subj, record.summary);
      return Object.assign(MAKE[step](record.summary, arrays, record, results || {}), { digest: record.digest }); },
    live: { parts_sample: parts('sample', 'node'), parts_ccorr: parts('ccorr', 'sample') },
    actions: actions };
})();
