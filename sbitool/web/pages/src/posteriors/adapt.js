/* adapt.js -- the adapter of the Posteriors page (specs/SPEC.md block 101): the server's records in the forms the layout reads
 * (the head of docs/tool/prototype/frames/posteriors/post_layout.js). Its own form: web/host/kit_host.js.
 *
 * TWO SUBJECTS: the recording's steps are asked of the recording, the node's of the node chosen on its card. The choice is a
 * node's description; "node:<level>:" stands for that level's first node that holds the recording. The engine resolves every
 * choice (nodes.resolve): what it refuses is not chosen, and what an earlier page chose and is gone gives the default node. In a
 * picture off the page the subject may be the node itself.
 *
 * SEVERAL NODES OF ONE LEVEL (SPEC blocks E8, G4c; D-350). The choice kept is {level, names}: names, those of the nodes in the
 * hierarchy; null, the level's first node that holds the recording. The engine resolves it (nodes.resolve_set) and is asked about
 * the text that it gives for the set. With ONE node everything is that node's, as before, and the page's choice is its description.
 * With K >= 2 the choice is the list of the K descriptions, in the hierarchy's order, and a step's value is
 *   {set: them, members: [{spec, state, value}], average or null, refused {name, line} or null}.
 * Every number of `average` is the engine's (sbitool/node_sets.py `average`: s_bar = (1/K) sum_k s_k, each node with the weight
 * 1/K, its least and greatest value over the nodes and, of a matrix, its standard deviation): nothing is averaged here. A member's
 * value is read, by its own description, when a picture asks for it; so are the averaged tables of the pairs of the conditionals
 * (posteriors.average_pairs), at most ASK_BYTES at a time. With none chosen the engine is asked about the empty set,
 * which it refuses ('No node is chosen').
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
  var RECORDING = ['windows', 'draws', 'gate', 'summaries', 'local', 'ppc'], NO_LOCAL = 'The local calibration cannot run', BINS = 600, COSTED = ['node', 'sample', 'cond', 'ccorr'], ASK_BYTES = 4e6;
  function plain(a) { return a ? Array.prototype.slice.call(a) : null; }
  function given(v) { return v === undefined ? null : v; }
  function flags(a) { return a ? plain(a).map(function (v) { return !!v; }) : null; }
  // an array of the server as its rows: views of a typed array, or the nested lists a small one comes as; null without it
  function rows(a) { if (!a) return null; if (!a.shape) return a; var n = a.shape[0], m = a.shape[1], out = []; for (var i = 0; i < n; i++) out.push(a.subarray(i * m, (i + 1) * m)); return out; }
  function isNode(s) { return typeof s === 'string' && s.indexOf('node:') === 0; }
  function levelOf(spec) { return spec.split(':')[1]; }
  function nameOf(spec) { return spec.slice(6 + levelOf(spec).length); }      // after "node:<level>:"
  // answers: [default_node, levels, nodes_of the level, resolve_set, resolve of a picture's own node] (choice.first)
  function levelNow(c) { var q = c.answers[3]; return q ? q.level : c.kept ? c.kept.level : null; }
  // the node, or the set, that a node's step is asked about, in the engine's own text; with none chosen the empty set
  function asked(c) { var q = (c.answers || [])[3], one = (c.answers || [])[4]; return one ? one.spec : q ? (q.nodes.length === 1 ? q.nodes[0].spec : q.spec) : null; }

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
  // an array that came inside an answer: typed, with its shape; the nested lists of a small one hold null for NaN
  function typed(a) { if (!a || a.shape) return a || null; var shape = [], x = a, out; for (; Array.isArray(x); x = x[0]) shape.push(x.length); out = Float64Array.from([].concat(a).flat(Infinity), function (v) { return v === null ? NaN : Number(v); }); out.shape = shape; return out; }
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

  // ---- a set of nodes: the engine's average in the forms above, each result a mean over the K nodes with lo and hi beside it
  function mean3(o, name, q, form) { if (!q) return; o[name] = form(typed(q.mean)); o[name + '_lo'] = form(typed(q.min)); o[name + '_hi'] = form(typed(q.max)); if (q.sd) o[name + '_sd'] = form(typed(q.sd)); }
  function pairAt(i, j, p) { var x = Math.min(i, j), y = Math.max(i, j); return x * (2 * p - x - 1) / 2 + (y - x - 1); }
  var AVERAGE = {
    node: function () { return {}; },
    sample: function (A) { var w = function (q) { return q ? { value: plain(typed(q.value)), node: plain(typed(q.node)) } : null; }; return { worst: A.worst ? { rhat: w(A.worst.rhat), ess: w(A.worst.ess) } : null }; },     // the worst over the nodes, never a mean
    structure: function (A) { var q = A.results, o = {}, m = {}, S = { S: {}, S_lo: {}, S_hi: {} }, r = typed(q.r && q.r.mean);
      ['q05', 'q50', 'q95', 'sd', 'contraction'].forEach(function (k) { var v = q[k]; S.S[k] = v ? plain(typed(v.mean)) : null; S.S_lo[k] = v ? plain(typed(v.min)) : null; S.S_hi[k] = v ? plain(typed(v.max)) : null; });
      mean3(o, 'hist', q.marginals, function (a) { return rows(a).map(plain); }); mean3(m, 'hist', q.mix_marginals, function (a) { return rows(a).map(plain); }); mean3(o, 'r', q.r, rows);
      ['q05', 'q50', 'q95'].forEach(function (k) { m[k] = q['mix_' + k] ? plain(typed(q['mix_' + k].mean)) : null; });
      return Object.assign(o, S, { mix: m, lim: q.pairs ? rows(typed(q.pairs.lim)).map(plain) : null, h2: q.pairs ? byPair(typed(q.pairs.mean), r ? r.shape[0] : 0) : null, order: plain(A.order_contraction), aoe: plain(A.order_angular) }); },
    // grid(a): the union of the nodes' grids, where one(a) is exact; grid2(a): the common grid of the pairs
    cond: function (A, s, ask) { var one = A.results.one, two = A.results.two, p = one.knots.length, w1 = typed(one.withheld), w2 = typed(two.withheld), n1 = typed(one.n_unresolved), n2 = typed(two.n_unresolved), g2 = rows(typed(two.grid)), at = function (list) { var L = list.map(typed); return function (a) { return L[a]; }; }, us = A.points ? rows(typed(A.points)).map(plain) : null, off = 0, bad = 0;
      w2.forEach(function (w, i) { if (w) { bad++; if (!n2[i]) off++; } });
      return { point: s.point, G: s.G, us: us, grid: at(one.knots), one: at(one.mean), one_lo: at(one.min), one_hi: at(one.max), grid2: function (a) { return g2[a]; }, two: tables(p, two.shape[2], w2, ask),
        withheld: function (i, j) { return !!(j === undefined ? w1[i] : w2[pairAt(i, j, p)]); }, n_unresolved: function (i, j) { return j === undefined ? n1[i] : n2[pairAt(i, j, p)]; }, nBad: bad, nOff: off, nPairs: w2.length }; },
    ccorr: function (A, s) { var q = A.results, o = {}; mean3(o, 'R', q.Rc, rows); return Object.assign(o, { lacks: rows(typed(q.Rc.n_missing)), N: s.N, unresolved: q.unresolved_share ? given(q.unresolved_share.mean) : null }); } };
  // the averaged tables of the pairs, asked for when one is wanted: that pair, those among the parameters wanted so far, then
  // others up to ASK_BYTES. ask(pairs) -> the engine's answer, or null while it is on its way
  function tables(p, G, withheld, ask) {
    var got = {}, wanted = {}, asked = null, left = {}, name = function (a, b) { return a + ',' + b; }, most = Math.max(1, Math.floor(ASK_BYTES / (4 * G * G)));
    for (var a = 0; a < p; a++) for (var b = a + 1; b < p; b++) if (!withheld[pairAt(a, b, p)]) left[name(a, b)] = [a, b];
    function take() { var q = asked && ask(asked), m; if (!q) return; m = typed(q.mean); asked.forEach(function (ab, k) { var one = m.subarray(k * G * G, (k + 1) * G * G); one.shape = [1, G, G]; got[name(ab[0], ab[1])] = byPair(one, 2); }); asked = null; }
    return function (i, j) { var x = Math.min(i, j), y = Math.max(i, j), k = name(x, y), L; take();
      if (!got[k] && !asked && left[k]) { wanted[x] = wanted[y] = true; L = Object.keys(left).filter(function (n) { return n !== k; }).map(function (n) { return left[n]; }); L = L.filter(function (q) { return wanted[q[0]] && wanted[q[1]]; }).concat(L.filter(function (q) { return !(wanted[q[0]] && wanted[q[1]]); }));
        asked = [[x, y]].concat(L).slice(0, most); asked.forEach(function (q) { delete left[name(q[0], q[1])]; }); take(); }
      return got[k] ? got[k](i < j ? 0 : 1, i < j ? 1 : 0) : null; }; }
  var LIGHT = ['node', 'sample'];       // their value needs a member's summary alone, which comes with the set
  function several(step, rec, c) {
    var N = rec.nodes, A = rec.average, any = N.filter(function (n) { return n.record; })[0], names = A && A.not_mixed ? A.not_mixed.names : [];
    var members = N.map(function (n) { var m = { spec: n.spec, state: n.state }, light = n.record && LIGHT.indexOf(step) >= 0 ? MAKE[step](n.record.summary, {}) : null, made = null, from = null;
      Object.defineProperty(m, 'value', { enumerable: false, get: function () { if (!n.record || light) return light; var q = c.record(n.spec, step, n.record.digest); if (q && q !== from) { from = q; made = Object.assign(MAKE[step](q.summary, q.arrays, q, {}), { digest: q.digest }); } return q ? made : null; } }); return m; });
    return { set: N.map(function (n) { return n.spec; }), members: members, refused: rec.refused ? { name: rec.refused.name, line: rec.refused.line } : null,
      average: A ? Object.assign(AVERAGE[step](A, any.record.summary, function (pairs) {
        var q = c.call('average_pairs', { subject: rec.spec, pairs: pairs }, about(step, rec).digest); return q && q.digests.every(function (d, k) { return N[k].record && N[k].record.digest === d; }) ? q : null; }), { avg: true, digest: about(step, rec).digest, nodes: N.map(function (n) { return n.spec; }), unmixed: N.filter(function (n) { return names.indexOf(n.name) >= 0; }).map(function (n) { return n.spec; }) }) : null };
  }
  // what stands for a set's answer: the newest record among its nodes', and the digests of all
  function about(step, rec) { if (!rec.nodes) return null; var R = rec.nodes.filter(function (n) { return n.record; }), last = R.reduce(function (a, n) { return !a || String((n.record.timing || {}).finished_utc) > String((a.record.timing || {}).finished_utc) ? n : a; }, null).record;
    return { digest: rec.nodes.map(function (n) { return n.record ? n.state + ' ' + n.record.digest : ''; }).join(','), params: last.params, route: last.route, timing: last.timing }; }
  // the card's rows as the result was made with them: the nodes that are computed and up to date
  function shown(step, rec) { if (RECORDING.indexOf(step) >= 0) return null; var N = rec.nodes ? rec.nodes.filter(function (n) { return n.state === 'done'; }).map(function (n) { return n.spec; }) : [rec.summary.spec]; return { level: { v: rec.nodes ? rec.level : levelOf(rec.summary.spec) }, nodes: { v: N } }; }
  // a node in the page's words, from its name in the hierarchy: S2; S1, window 3; else the last part of it
  function words(name) { var m = /:(\d+)(?::(\d+))?$/.exec(name); return m ? 'S' + (+m[1] + 1) + (m[2] === undefined ? '' : ', window ' + (+m[2] + 1)) : name.slice(name.lastIndexOf('/') + 1); }

  // a line of the steps, which a picture off the page (its subject the node itself) does not show: not asked there, where it
  // would be refused for a node whose recordings' draws are stale and the picture with it
  function parts(step, need) { return { engine: 'posteriors', method: 'parts', on: function (c) { return [c.digests.node, c.digests[need], c.digests[step]]; },
    args: function (c) { return !isNode(c.subj) && c.node && c.S && c.digests[need] ? { subject: c.node, step: step, params: c.params() } : null; }, form: function (v) { return { done: v.done, n: v.n_units }; } }; }
  var actions = {};
  COSTED.forEach(function (step) { actions['cost_' + step] = { engine: 'posteriors', method: 'expected_cost', on: function (c) { return [c.choice, c.S && c.params(), c.digests.node, c.digests.sample]; }, args: function (c) { return { subject: c.node, step: step, params: c.params() }; } }; });

  return {
    engine: 'posteriors', layout: 'posteriors', section: 'inference',
    perRecording: { left_out_here: 'inference.left_out_subregions_by_recording' },
    // with no node chosen `node` is null for the settings, which then know no draws, and the steps are asked of the empty set
    subject: function (c) { var none = !!c.choice && !c.choice.length, node = asked(c), spec = none ? 'nodes:' + c.tells.level + ':[]' : node, mine = isNode(c.subj);
      if (!c.step) return { subject: mine ? node : c.subj, node: node };
      return RECORDING.indexOf(c.step) >= 0 ? (mine ? null : { subject: c.subj, node: null }) : spec ? { subject: spec, node: node } : null; },
    choice: { first: [
      ['nodes', 'default_node', function (c) { return isNode(c.subj) ? null : { subject: c.subj }; }],
      ['nodes', 'levels', function (c) { return isNode(c.subj) ? null : {}; }],
      ['nodes', 'nodes_of', function (c) { return isNode(c.subj) ? null : { level: c.kept ? c.kept.level : levelOf(c.answers[0]) }; }],
      ['nodes', 'resolve_set', function (c) { if (isNode(c.subj)) return null;
        var k = c.kept || { level: levelOf(c.answers[0]), names: [nameOf(c.answers[0])] }; if (k.names) return k.names.length ? k : null;
        var first = c.answers[2].filter(function (n) { return n.subjects.indexOf(c.subj) >= 0; })[0]; return { level: k.level, names: [first ? first.name : ''] }; }],
      ['nodes', 'resolve', function (c) { return isNode(c.subj) ? { spec: c.subj } : null; }]],
      // choose(a list of descriptions of one level, one description, or "node:<level>:" for the level's first node with the recording)
      keep: function (v, host) { var L = [].concat(v); return { level: L.length ? levelOf(L[0]) : host.level, names: L.length === 1 && nameOf(L[0]) === '' ? null : L.map(nameOf) }; },
      pick: function (c) { var q = c.answers[3]; return c.answers[4] ? c.answers[4].spec : !q ? [] : q.nodes.length === 1 ? q.nodes[0].spec : q.nodes.map(function (n) { return n.spec; }); },
      tell: function (c) { return { level: levelNow(c) }; } },
    extra: [['processing', 'metadata', function (c) { return isNode(c.subj) ? null : { subject: c.subj }; }], ['posteriors', 'problems', function (c) { return isNode(c.subj) ? null : { subject: c.subj }; }],
      { record: ['processing', 'det'], arrays: [], subject: function (c) { return isNode(c.subj) ? null : c.subj; } }],
    data: function (project, extra, c) { var man = c.model && c.model.manifest, x = man && man.extraction, rec = extra[0] && extra[0].recording, own = rec && rec.grid, probe = extra[2] ? listed(extra[2].summary.grid) : null, told = (c.data && c.data.probes || {})[c.subj], no = (extra[1] || []).filter(function (q) { return q.name === NO_LOCAL; })[0];
      return { model: model(man), M: man ? given(man.M) : null, W: man ? given(man.W) : null, window_s: x && man.W ? man.W * x.w_size_s : null, n_sub: x ? given(x.n_subsets) : null, batch_rows: man && man.sample ? given(man.sample.batch_rows) : null, gate: gateOf(man),
        subject: c.recordings.length ? c.recordings[0].subject : null, subjects: c.recordings.map(function (r) { return { id: r.subject, name: r.name, batch: r.label }; }).concat(isNode(c.subj) ? [{ id: c.subj, name: c.answers[4].name, batch: '' }] : []),   // the kit shows no subject that is not listed
        lattice: !probe && own ? { width: own[0], base: own[1] } : null, probe: told ? told.probe : probe, probeWhy: told ? told.why : null,   // told: by the record of the windows, for each recording
        T: rec ? given(rec.duration_s) : null, localWhy: no ? no.line + '. ' + no.what : null }; },
    arrays: { windows: ['subregion', 'window_idx', 't_start_s', 'x', 'trace'], draws: ['subregion', 'window_idx', 't_start_s', 'mix_sd'], gate: ['gate_T', 'gate_p', 'gate_flag', 'T_null'],
      summaries: ['q05', 'q50', 'q95', 'mix_counts', 'mix_q05', 'mix_q50', 'mix_q95', 'member_q05', 'member_q50', 'member_q95', 'member_spread'], local: ['alpha_grid', 'curves', 'lo', 'hi', 'p_value', 'inside'], node: ['best_u'], sample: [],
      structure: ['q05', 'q50', 'q95', 'sd', 'contraction', 'counts', 'mix_counts', 'mix_q05', 'mix_q50', 'mix_q95', 'lim', 'pair_hist', 'r', 'order_contraction', 'order_angular', 'lambda', 'V', 'prior_var'], cond: ['grid', 'one', 'two', 'u_star', 'narrow_one', 'narrow_two'], ccorr: ['Rc'] },
    result: function (step, record, arrays, results, c) { var D = c && c.data; if (step === 'windows' && D) told(D, c.subj, record.summary);
      if (record.nodes) return Object.assign(several(step, record, c), { digest: about(step, record).digest });
      return Object.assign(MAKE[step](record.summary, arrays, record, results || {}), { digest: record.digest }); },
    about: about, shown: shown,
    told: function (step, rec) { var P = (rec.average || {}).problems || {}; return Object.keys(P).map(function (k) { return P[k]; }); },
    // a set of which some nodes only are computed has a result to show, and is run again for the others
    state: function (step, a) { return a.nodes && a.state === 'not_run' && a.done ? Object.assign({}, a, { state: 'stale', reasons: [a.line] }) : a; },
    note: function (p, plain) { var d = p.detail; return d && d.node ? words(d.node) + ', ' + d.index + ' of ' + d.of + (plain ? ': ' + plain : '') : null; },
    live: { parts_sample: parts('sample', 'node'), parts_ccorr: parts('ccorr', 'sample') },
    actions: actions };
})();
