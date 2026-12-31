// The Posteriors layout on the kit (contract GD0-GD11, V14; D-240, D-241): what the model says about one recording, the
// misspecification check first, and about the NODE chosen in its step (a window, a region, a well, any level of the user's):
// pi_n, the product over the node's windows of their posteriors (D-305). Everything here is CONTENT -- the panels' drawings
// and information, the parameters and their keys, the run steps, the presets, the model's names. The shell is the kit's.
//
// ONE FORM PER STEP (SPEC, blocks 98 to 102, C1; block 101). A drawing, legend, status, count, text, mark or list reads
// S.results[step] in the form below, S.view, S.sel, S.time, S.params, and the fields of kit.data below, at the moment it draws.
// The frame's own computation and the application's adapter both return this form. p parameters, n windows, M networks; a
// parameter's value is u in its prior's range mapped onto [0, 1]; a parameter, a subregion c, a window k of its subregion count
// from 0; a window's id w is '<c>-<k>' (the selection holds 'w<c>-<k>'); a "list" is a plain array, a row may be a typed one.
//   every step   digest: a text that changes with the content
//   OF THE RECORDING
//   windows      span [a, b] s as used, clipped (the end asked lies beyond the recording's); win [n of {w, c, k, t0 s}]; x [n rows of W]
//                spikes per bin per electrode, dt s; tw (a window's length), T (the recording's) s; nSub; trace [nSub rows over the
//                recording, bins of dt]; activity: a list over [0, T], the mean over the subregions; subregions: the partition BEFORE any
//                removal, [nSub of {index, center, members [electrode numbers], state 'fed', 'left_out' (of the posterior, L_r) or
//                'discarded' (in Processing, D_r), n: its windows fed}]; nSpan: the windows whole in the span before the removal (those
//                fed are win); excluded: the electrodes left out of the partition (E_r), a list. A c is that index, whatever is removed
//   draws        nPost (per window), n windows; order (p) by the contraction of the mixture over the windows
//   gate         win [n of {w, c, k, t0, T, p, flag}]; nullT; tCrit or null (no value is flagged); size {lo, hi} shares or null (the
//                null set is too small for a band); nFlag, n, share; verdict 'above', 'below', 'within' the band, or null without one; alpha, level
//   summaries    bins; hist [p lists of bins], densities over [0, 1], and S {q05, q50, q95 (p)} of the mixture over the windows;
//                perWin [n of {w, q05, q50, q95 (p)}]; members [M of {q05, q50, q95 (p)}]; spread (p) by parameter
//   local        w [n ids]; grid (11 levels alpha), lo, hi: the band; curves [n rows of 11] shares; p, inside (n); k, N, level
//   OF THE NODE (each with spec, the engine's description of the node, 'node:<level>:<what>'). With ONE node chosen a step's value is that
//   node's, in the form below. With K >= 2 (D-350) it is
//                {set [K specs, the hierarchy's order], members [K of {spec, state 'done', 'stale', 'failed', 'not_run', value: that node's, in
//                the form below, or null}], average: as below or null, refused: {name, line} when there is no average, else null}
//                and `average` is the form below, each result being the mean over the K nodes (weight 1 / K), with these besides:
//                avg true; nodes [K specs]; unmixed [the specs whose draws are not usable]; no spec
//     sample     worst {rhat, ess}, each {value (p), node (p) an index into nodes}: per parameter the largest R-hat, the smallest effective
//                sample size and whose; rhat null when no node has one
//     structure  S {q05, q50, q95, sd, contraction} the means, S_lo, S_hi the least and greatest of each; hist (p lists), hist_lo, hist_hi;
//                mix {hist, hist_lo, hist_hi, q05, q50, q95}; lim the nodes' ranges together, h2(a, b) the mean DENSITY over it, every node's
//                draws binned anew; r, r_lo, r_hi, r_sd; order by the mean contraction, aoe of the mean matrix; no lam, vec, priorVar, nDraws
//     cond       us [K points]; grid(a) the union of the K grids, one(a), one_lo(a), one_hi(a) on it; grid2(a): G points over the nodes' ranges
//                together, two(a, b) on it; withheld(a), withheld(a, b): true where there is no average; n_unresolved(a),
//                n_unresolved(a, b): how many nodes' own grids do not resolve it (a pair withheld with 0 fails on the common grid); two: the mean
//                table alone, asked for the pairs drawn. No u, draw, gridNeeded
//     ccorr      R, R_lo, R_hi, R_sd (NaN where one node or more lacks the pair), unresolved the mean of the nodes' shares; lacks [p rows of p]: in how many
//   node         nUsed, nWindows, nFlagged; bestU (p), the best vector
//   sample       S draws; mixed (true, false), reasons [texts]; rhatMax, essMin (null: not defined, independent draws)
//   structure    nDraws; S {q05, q50, q95, sd, contraction (p)}; hist [p lists of bins]; mix {hist, q05, q50, q95}, the mixture over
//                the used windows; lim [p of [lo, hi]] the draws' padded ranges; h2(a, b): 20 rows of 20 counts over lim, the first
//                index is a's; r [p rows of p] in u; order (p) by contraction, aoe (p) the angular order, lists; lam (p)
//                ascending; vec(k): direction k (p); priorVar (p); mixed, reasons
//   cond         point 'best' or 'draw'; draw: its number, or null; u (p) the point; G; grid(a): G points over the range of the node's
//                draws (at 'best': of the windows' candidates), both ends included; one(a): G densities; two(a, b): G rows of G, the first index is a's; bad(a), bad(a, b): the grid does
//                not resolve this conditional; nBad of nPairs; gridNeeded or null; exceeds: more than the largest grid is needed;
//                usable (the engine's draws_usable: false when the node's draws do not mix; null: the point is no draw), reasons
//   ccorr        R [p rows of p], NaN where the grid resolves the pair at fewer than half of the N conditioning draws; unresolved,
//                the share of all conditionals left out; usable, reasons
//   ppc          (held: block 92) w, dt, c, k, t0 s: the reference window; n simulated windows; rec (W); band, pband [3 rows of W]
//                (5, 50, 95 %); recF, p, med (4; null: not defined), postF, priorF [rows of 4]; alpha
//   kit.data     model {name, placeholder, parameters [{id, name, symbol, unit, range, log}]}; M, W, window_s, n_sub, batch_rows;
//                gate {alpha, n_null, n_rank, level}; subject, subjects; T: the recording's length before the windows are cut, or
//                null; probe {rows, cols, list [{id, row, col}]}: the recording's electrodes, or null; probeWhy: why there is none, in one line, or null; localWhy: why the local calibration cannot run, or null; parts_sample, parts_ccorr {done, n} or null;
//                host {choice, a node's spec; answers: sbitool/nodes.py's default_node, levels and nodes_of (of the level shown) as they
//                come (a node may hold n_windows); choice: a spec, or the list of those chosen, [] when none is, level then the level;
//                choose(a list of specs of one level, a spec, or 'node:<level>:' for the level's first node with the recording), actions {cost_<step>
//                {running, value, problem}}, start(id), refused}: kit_host.js's, or the frame's own below
// A value that is missing leaves its panel empty, with the reason in the picture, the status and the information (`WANTS`).
//
// The blocks between the two marks of the application's build (_CUT in sbitool/web/pages/src/build_pages.py) make the frame's
// ILLUSTRATIVE data (post_core.js, post_data.py, seeded): every window's posterior a known density, so that the node's product and
// its conditionals have closed forms; an illustrative simulator for the predictive check. The build cuts them: there the steps
// have no computation and nothing here makes a number. Pure ASCII.
function kitLayout(kit) {
  var MODEL = kit.data.model || {}, MOD = MODEL.parameters || [], P = MOD.length, N_SUB = kit.data.n_sub || 0;
  // ---------------------------------------------------------------- small helpers (formatting and coordinates only)
  function sig(v) { if (v === null || v === undefined || !isFinite(v)) return 'n/a'; var a = Math.abs(v); return a >= 100 ? FMT.num(v, 0) : a >= 10 ? FMT.num(v, 1) : a >= 1 ? FMT.num(v, 2) : a >= 0.01 ? FMT.num(v, 3) : v.toExponential(1); }
  var FMT = kit.fmt;   // U7: the kit's one formatter
  function phys1(u, j) { var m = MOD[j], lo = m.range[0], hi = m.range[1]; return m.log ? lo * Math.pow(hi / lo, u) : lo + u * (hi - lo); }   // u in the parameter's unit
  function unitOf(j) { return MOD[j].unit || ''; }
  function phys(S, j) { return !S.view || S.view.coord !== 'unit'; }
  function valStr(S, j, u) { return phys(S, j) ? sig(phys1(u, j)) + (unitOf(j) ? ' ' + unitOf(j) : '') : FMT.num(u, 3); }
  function invPhys(v, j) { var m = MOD[j], lo = m.range[0], hi = m.range[1]; return m.log ? Math.log(v / lo) / Math.log(hi / lo) : (v - lo) / (hi - lo); }
  // an axis over [ua, ub] of the unit box of parameter j: in the unit box, or labelled in its physical values (on a log
  // scale for a log-scaled parameter, since u is then affine in the logarithm of the value)
  function axisOf(S, j, ua, ub, Dr, name) {
    if (!phys(S, j)) return { lo: ua, hi: ub, name: (name || S.pname(j)) + ' (0 to 1 scale)', unit: '' };
    var pa = phys1(ua, j), pb = phys1(ub, j), tk = MOD[j].log ? Dr.logTicks(pa, pb) : Dr.ticks(pa, pb, 4);
    if (MOD[j].log && tk.length < 3) tk = Dr.ticks(pa, pb, 4);
    var lab = tk.map(function (v) { return { v: invPhys(v, j), t: Dr.fmt(v, tk) }; }).filter(function (q) { return q.v >= ua - 1e-9 && q.v <= ub + 1e-9; });
    return { lo: ua, hi: ub, name: name || S.pname(j), unit: unitOf(j) + (MOD[j].log ? (unitOf(j) ? ', ' : '') + 'log scale' : ''), labels: lab, ticks: lab.map(function (q) { return q.v; }),
      fmt: function (u) { var best = lab[0]; lab.forEach(function (q) { if (Math.abs(q.v - u) < Math.abs(best.v - u)) best = q; }); return best.t; } }; }
  function text(ctx, s, x, y, o) { ctx.save(); ctx.font = o.font; ctx.fillStyle = o.col; ctx.textAlign = o.align || 'left'; ctx.textBaseline = o.base || 'middle'; ctx.fillText(s, x, y); ctx.restore(); }
  function upTo(n) { var o = []; for (var i = 0; i < n; i++) o.push(i); return o; }
  function num(v) { return typeof v === 'number' && isFinite(v); }
  // THE NODES SHOWN (D-350): one of those chosen, or the average over them. `Show` is a choice of the view, kept by the panel Marginals and shown
  // on the card too; the pictures of the node read their values through one()
  var opened = false;   // the tour has opened the step of the nodes
  var PER_NODE = 'Shown per node: directions are eigenvectors, which have no average.', OFF_GRID = 'not resolved on the common grid', MIN_COMMON_CELLS = 5;   // cells of the common grid that every node's own range must cover (the engine's constant)
  var AVG_PLAIN = ' With several nodes chosen, the average is the mean of the nodes\u2019 own results, each node counting the same; it is not the posterior of all their windows together.', AVG_FORMAL = ' The average over the K nodes chosen: s_{mean} = (1 / K) sum_{k} s_{k}, s_{k} the result of node k shown here.';   // behind the info of every averaged picture
  var AVG = 'average', NOT_KEPT = { spec: null, state: 'not_run', value: null };
  function chosenSpecs() { var c = host().choice; return c === null || c === undefined || c === '' ? [] : [].concat(c); }
  function showing(S) { var L0 = chosenSpecs(), v = ((S.views || {}).marginals || {}).show; return L0.indexOf(v) >= 0 ? v : L0.length > 1 ? AVG : L0[0] || null; }
  function membersOfSet(S, step) { var R = S.results && S.results[step]; return !R ? [] : R.members ? R.members : [{ spec: R.spec, state: 'done', value: R }]; }
  function one(S, step) { var R = S.results && S.results[step], sh; if (!R || !R.members) return R; sh = showing(S); return sh === AVG ? R.average || null : (R.members.filter(function (m) { return m.spec === sh; })[0] || NOT_KEPT).value || null; }
  function isAvg(S) { return showing(S) === AVG; }
  // why the nodes' pictures cannot show what is asked, or null
  function notice(S, step) { var R = S.results && S.results[step]; if (!R || !R.members) return null; if (!showing(S)) return 'Not computed yet: run Node in Settings'; if (waits(S, step)) return 'Being read'; if (one(S, step)) return null; var n = R.members.length; return isAvg(S) ? (R.refused || {}).line || R.members.filter(function (m) { return m.state === 'done'; }).length + ' of ' + n + ' nodes computed' : nodeWords(showing(S)).name + ': not computed yet'; }
  // what is shown is computed, and its value is not there yet: the host reads a node's record, or the average, when it is asked for
  function waits(S, step) { var R = S.results && S.results[step], V; if (!R || !R.members || !showing(S)) return false; V = one(S, step); if (V) return step === 'cond' && pairsLate(S, V); if (isAvg(S)) return !R.refused && R.members.every(function (m) { return m.state === 'done'; }); return R.members.some(function (m) { return m.spec === showing(S) && m.state === 'done'; }); }
  // the average's table of a pair that is drawn and not withheld: null while the host reads it
  function pairsLate(S, Cd) { if (!Cd.avg || typeof Cd.two !== 'function' || typeof Cd.withheld !== 'function') return false; var js = shownCond(S); return js.some(function (a, i) { return js.slice(0, i).some(function (b) { return Cd.withheld(b, a) === false && Cd.two(b, a) === null; }); }); }
  var PLURAL = { window: 'windows', region: 'regions', well: 'wells', batch: 'batches' };
  function levelNow() { var q = nodeWords(chosenSpecs()[0]); return q ? q.level : host().level || null; }
  function many(n, level) { level = level || levelNow(); return n + ' ' + (n === 1 ? (LEVELS[level] || level || 'node').toLowerCase() : PLURAL[level] || 'nodes of ' + level); }
  function shownName(S) { var sh = showing(S); return !sh ? null : sh === AVG ? 'average of ' + many(chosenSpecs().length) : nodeWords(sh).name; }
  function head(S, more) { return [chosenSpecs().length > 1 ? shownName(S) : null, more].filter(Boolean).join(', ') || null; }
  function names(specs) { var L0 = specs.map(function (s) { return nodeWords(s).name; }); return L0.length > 4 ? L0.slice(0, 3).join(', ') + ' and ' + (L0.length - 3) + ' more' : L0.join(', '); }
  // a value of the average, with its least and greatest over the nodes
  function span3(m, lo, hi) { return m + ' (' + lo + ' to ' + hi + ')'; }
  function st(S) { return one(S, 'structure'); }    // the posterior of the node shown
  function sm(S) { return S.results.summaries; }    // the recording's windows, one by one
  // a value that is all there: no null, no NaN anywhere in it, no empty list (each list is looked at once)
  var NOTHING = 'Nothing to draw: missing or not defined: ', seen = new WeakMap();
  function full(v) { if (v === null || v === undefined) return false; if (typeof v !== 'object') return typeof v !== 'number' || isFinite(v); if (seen.has(v)) return seen.get(v);
    var ok = true, i, k; if (v.length !== undefined) { ok = v.length > 0; for (i = 0; ok && i < v.length; i++) ok = full(v[i]); } else for (k in v) if (ok && !full(v[k])) ok = false; seen.set(v, ok); return ok; }
  function ranked(S) { var r = st(S); return !!r && full(r.order) && full(r.r); }   // the parameters can be ordered and chosen
  var IS_WINDOW = /^w\d+-\d+$/;   // a window's id in the selection
  function rowsOf(S) { var q = S.results.draws; return q && full(q.order) ? q.order : null; }   // the order of the recording's own panels
  function sameSet(a, b) { return a.length === b.length && a.every(function (v) { return b.indexOf(v) >= 0; }); }
  // ---------------------------------------------------------------- the recording: its windows come with the step "Windows of the span"
  function recording(S) { var W = S.results.windows, R = W && full(W.win) && num(W.T) && num(W.tw) && num(W.nSub) ? W : null;
    // @illustrative
    R = SIM.recordingOf(W);   // the frame knows every window of its recording before a run, and those outside the span
    // @end
    return R; }
  function lengthOf(S) { var R = recording(S); return R ? R.T : num(kit.data.T) ? kit.data.T : null; }   // s; the host knows it before the windows are cut
  function winOf(S, w) { var R = recording(S); return (R && R.win.filter(function (q) { return q.w === w; })[0]) || null; }
  // window w as the networks read it: {x (W), dt}, or null
  function traceOf(S, w) { var W = S.results.windows, i = W && full(W.win) && W.x ? W.win.map(function (q) { return q.w; }).indexOf(w) : -1, x = i < 0 ? null : W.x[i], dt = W ? W.dt : null;
    // @illustrative
    if (!x || !S.ran.windows || S.ran.windows.ex !== S.example) { x = SIM.trace(S.example, rawOf(w)); dt = SD.dt; }   // before a run, and at once for the example just chosen
    // @end
    return x && full(x) && num(dt) ? { x: x, dt: dt } : null; }
  // how many subregions have windows in a list of windows
  function subsOf(list) { return list.map(function (q) { return q.c; }).filter(function (c, i, all) { return all.indexOf(c) === i; }); }
  // the windows wholly inside [a, b], b the recording's end when none is set
  function inSpan(R, a, b) { if (!R) return []; if (!num(b) || b > R.T) b = R.T; return R.win.filter(function (q) { return q.t0 >= a - 1e-9 && q.t0 + R.tw <= b + 1e-9; }); }
  // the sentences the frame says of its own data
  var HERE = { node: '', ccorr: '', ppc: '', local: '' };
  // ---------------------------------------------------------------- the node: chosen in its step, from the hierarchy's levels
  var LEVELS = { window: 'Window', region: 'Region', well: 'Well', batch: 'Batch' }, FRAME_HOST = null;
  function host() { return kit.data.host || FRAME_HOST || {}; }
  function recName(s) { var q = (kit.data.subjects || []).filter(function (r) { return r.id === s; })[0]; return q && q.name ? q.name : s.slice(s.lastIndexOf('/') + 1); }
  // a node in words, from its description: node:window:<recording>:<subregion>:<window>, node:region:<recording>:<subregion>,
  // node:well:<recording>, node:batch:<batch>, node:<a level of the user's>:<its name>, both counted from 0
  function nodeWords(spec) { var q = /^node:([^:]*):(.*)$/.exec(spec || ''), m; if (!q) return null; var level = q[1], rest = q[2];
    if (level === 'window' && (m = /^(.*):(\d+):(\d+)$/.exec(rest))) return { level: level, name: 'S' + (+m[2] + 1) + ', window ' + (+m[3] + 1), title: 'window ' + (+m[3] + 1) + ' of S' + (+m[2] + 1) + ' of ' + recName(m[1]) };
    if (level === 'region' && (m = /^(.*):(\d+)$/.exec(rest))) return { level: level, name: 'S' + (+m[2] + 1), title: 'S' + (+m[2] + 1) + ' of ' + recName(m[1]) };
    return level === 'well' ? { level: level, name: recName(rest), title: recName(rest) } : { level: level, name: rest, title: level === 'batch' ? 'batch ' + rest : rest }; }
  function nodeTitle() { var L0 = chosenSpecs(), q = nodeWords(L0[0]); return L0.length > 1 ? many(L0.length) : q ? q.title : 'no node'; }
  function titleOf(V) { return V && V.avg ? 'the average of ' + many(V.nodes.length, nodeWords(V.nodes[0]).level) : nodeWords(V && V.spec).title; }
  function isNamed(V) { return V && (V.avg ? full(V.nodes) : nodeWords(V.spec)) ? 1 : null; }
  // @illustrative
  // ---------------------------------------------------------------- THE FRAME'S ILLUSTRATIVE DATA, in the forms above
  HERE = { node: ' In this frame each window\u2019s posterior is taken as one Gaussian in u, so the product is a Gaussian too and its draws are independent; in the application it is the product of the networks\u2019 densities, drawn by a slice sampler.',
    ccorr: ' In this frame the average is over the first four of the conditioning draws.',
    ppc: ' In this frame the simulations come from an illustrative generator of the frame\u2019s script, not from the simulator, at one reference window (window 8 of subregion 2).',
    local: ' In this frame the held-out simulations are illustrative levels.' };
  // SIM[step](parameters, data, results, example): a step's value. `sim` in a value is what the next steps and post_check.js
  // read of the computation; no drawing reads it.
  var SD = kit.data.sim, K = postCore(SD), made = 0, SIM = {
    windows: function (Pv, data, R, ex) { var b = num(Pv.span_b) ? Math.min(Pv.span_b, SD.T_rec) : SD.T_rec, span = [Pv.span_a, b], all = K.windowsIn(span), subs = subregionsOf(Pv), fed = subs.map(function (q) { return q.state === 'fed'; }), rows = all.filter(function (w) { return fed[SD.ex.well.windows[w].c]; }), per = all.filter(function (w) { return SD.ex.well.windows[w].c === 0; }).length;
      if (!fed.some(Boolean)) refuse('No subregion is left', 'all ' + subs.length + ' subregions are discarded or left out', 'No window of this recording would be given to the networks: keep at least one subregion.');
      return { digest: mark(), span: span, clipped: Pv.span_b > SD.T_rec, win: rows.map(placeOf), x: rows.map(function (w) { return SIM.trace(ex, w); }), dt: SD.dt, tw: SD.tw, T: SD.T_rec, nSub: subs.length, trace: SD.traces, activity: SD.ifr,
        subregions: subs.map(function (q, c) { return Object.assign({}, q, { n: fed[c] ? per : 0 }); }), nSpan: per * subs.length, excluded: SD.excluded, sim: { rows: rows } }; },
    draws: function (Pv, data, R, ex) { var q = K.infer(ex, Pv.seed, Pv.n_post, R.windows.sim.rows); if (!q) return null; return { digest: mark(), nPost: q.nPost, n: q.rows.length, order: q.order, sim: q }; },
    gate: function (Pv, data, R, ex) { return gateFor(ex, R.windows.sim.rows); },
    summaries: function (Pv, data, R) { var q = R.draws.sim, S = q.S;
      return { digest: mark(), bins: Pv.bins, hist: histsOf(q.pooled, Pv.bins), S: S, perWin: q.perWin.map(function (v) { return Object.assign({}, v, { w: idOf(v.w) }); }), members: q.members,
        spread: MOD.map(function (mo, j) { var med = q.members.map(function (m) { return m.q50[j]; }); return (Math.max.apply(null, med) - Math.min.apply(null, med)) / (S.q95[j] - S.q05[j]); }) }; },
    local: function (Pv, data, R, ex) { var q = SD.ex[ex].local, rows = R.draws.sim.rows, at = function (v) { return rows.map(function (w) { return v[w]; }); };
      return { digest: mark(), w: rows.map(idOf), grid: SD.local.grid, lo: SD.local.lo, hi: SD.local.hi, curves: at(q.curves), p: at(q.p), inside: at(q.inside), k: SD.local.k, N: SD.local.N, level: SD.local.level }; },
    // the node's windows among those drawn, the flagged ones left out if asked; the product over them; the best of their draws
    node: function (Pv, data, R, ex, spec) { var q = R.draws.sim, all = q.rows.filter(function (w) { return membersOf(spec, w); }), fl = K.gateFlags(ex, all), rows = all.filter(function (w, i) { return !(Pv.node_exclude_flagged && fl[i]); });
      if (!all.length) refuse('Node', nodeWords(spec).name + ': empty', 'None of its windows is among the windows drawn: check the span, the region and the window.');
      if (!rows.length) refuse('No window left in the node', 'all ' + all.length + ' windows are flagged by the gate', 'Include flagged windows, or choose another node.');
      var N = K.nodeOf(ex, rows), D = rows.map(function (w) { return q.byWin[q.rows.indexOf(w)]; }), C = K.candidates(N, D, Pv.node_candidates), B = K.bestOf(N, C);
      return { digest: mark(), spec: spec, nUsed: rows.length, nWindows: all.length, nFlagged: fl.filter(Boolean).length, bestU: B.u, sim: { N: N, rows: rows, J: B.J, cand: C, mix: [].concat.apply([], D) } }; },
    // the draws; one node's do not mix: its `reasons` are what the engine's own diagnostic says of these draws at the default settings
    sample: function (Pv, data, R, ex) { var S = Pv.node_chains * Pv.node_draws, N = R.node.sim.N, slow = R.node.spec === 'node:region:' + HOME + ':' + SD.slow.index ? SD.slow : null, U = K.nodeDraws(N, S, Pv.seed), few = S < 400, top = -Infinity;
      if (slow) U = K.slowed(U, Pv.node_draws, slow.chain, slow[ex].shift, slow.tau); U.forEach(function (u) { top = Math.max(top, K.logJoint(N, u)); });
      return { digest: mark(), spec: R.node.spec, S: S, mixed: !few && !slow, reasons: (few ? ['the least effective number of draws is ' + S + ', below 400'] : []).concat(slow ? slow[ex].reasons : []), rhatMax: slow ? slow[ex].rhat_max : null, essMin: slow ? slow[ex].ess_min : S, rhat: slow ? slow[ex].rhat : null, ess: slow ? slow[ex].ess : upTo(P).map(function () { return S; }), sim: { U: U, above: top - R.node.sim.J } }; },
    structure: function (Pv, data, R) { var U = R.sample.sim.U, q = K.structure(U), mix = R.node.sim.mix, m = K.summary(mix), lim = K.limitsOf(U), h2 = {}, a, b, cols = MOD.map(function (mo, j) { return K.col(U, j); });
      var to = cols.map(function (c, j) { return c.map(function (v) { return (v - lim[j][0]) / (lim[j][1] - lim[j][0]); }); });
      for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) h2[a + ',' + b] = K.hist2(to[a], to[b], 20);
      return { digest: mark(), spec: R.node.spec, nDraws: U.length, S: q.S, hist: histsOf(U, Pv.bins), mix: { hist: histsOf(mix, Pv.bins), q05: m.q05, q50: m.q50, q95: m.q95 }, lim: lim, h2: byPair(h2), r: q.r, order: q.order, aoe: q.aoe, lam: q.lam, vec: function (k) { return q.vecs[k]; },
        priorVar: MOD.map(function (mo) { return mo.range[0] > 0 ? K.logUniformVar(mo.range[0], mo.range[1]) : 1 / 12; }), mixed: R.sample.mixed, reasons: R.sample.reasons }; },
    cond: function (Pv, data, R) { var chosen = Pv.cond_point === 'draw', G = Pv.cond_grid, N = R.node.sim.N, u, one = [], two = {}, a, b, bad = 0, list = [];
      var smp = chosen ? R.sample : null, first = Pv.cond_draw === null || Pv.cond_draw < 0, d = !chosen ? null : first ? K.condDrawIndices(Pv.seed === undefined ? kit.state().params.seed : Pv.seed, 1, smp.S)[0] : Pv.cond_draw, lim = K.limitsOf(chosen ? smp.sim.U : R.node.sim.cand);   // none: the first of the conditioning draws of the averaged matrix
      if (chosen && d >= smp.S) refuse('Configuration', 'inference.conditional.draw: ' + Pv.cond_draw + ' is outside 0 to ' + (smp.S - 1), 'Choose one of the draws.');
      u = chosen ? smp.sim.U[d] : R.node.bestU; var g = K.times(N.A, u.map(function (v, i) { return v - N.m[i]; }));
      for (a = 0; a < P; a++) { one.push(K.condOne(N, u, a, G, lim)); list.push(one[a]); }
      for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) { var q = two[a + ',' + b] = K.condPairAt(N, u, g, a, b, G, lim, true); list.push(q); if (!K.resolved(q)) bad++; }
      var table = {}; Object.keys(two).forEach(function (k) { table[k] = two[k].f; }); var grid = lim.map(function (L) { return K.gridAt(G, L); }), need = K.gridNeeded(list, G);
      return { digest: mark(), spec: R.node.spec, point: Pv.cond_point, draw: d, u: u, G: G, grid: function (i) { return grid[i]; }, one: function (i) { return one[i].f; }, two: byPair(table),
        bad: function (i, j) { return !K.resolved(j === undefined ? one[i] : two[Math.min(i, j) + ',' + Math.max(i, j)]); }, nBad: bad, nPairs: P * (P - 1) / 2, gridNeeded: need.need, exceeds: need.exceeds, usable: chosen ? smp.mixed : null, reasons: chosen ? smp.reasons : [], sim: { one: one, two: two } }; },
    ccorr: function (Pv, data, R) { var U = R.sample.sim.U, lim = K.limitsOf(U), N = R.node.sim.N, nc = Math.min(SD.conditions, Pv.cond_n), idx, sum = [], cnt = [], a, b, left = 0, Rc;
      if (Pv.cond_n > U.length) refuse('More conditioning draws than draws', Pv.cond_n + ' conditioning draws of ' + U.length, 'Each draw is used once: ask for fewer, or draw more from the posterior first.');
      idx = K.condDrawIndices(Pv.seed, nc, U.length); for (a = 0; a < P; a++) { sum.push(new Array(P).fill(0)); cnt.push(new Array(P).fill(0)); }
      idx.forEach(function (i) { var g = K.times(N.A, U[i].map(function (v, j) { return v - N.m[j]; })); for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) { var q = K.condPairAt(N, U[i], g, a, b, Pv.cond_grid, lim, false); if (K.resolved(q)) { sum[a][b] += q.r; cnt[a][b]++; } else left++; } });
      Rc = sum.map(function (row, i) { return row.map(function (v, j) { var x = Math.min(i, j), y = Math.max(i, j); return x === y ? 1 : cnt[x][y] >= nc / 2 ? sum[x][y] / cnt[x][y] : NaN; }); });
      return { digest: mark(), spec: R.node.spec, R: Rc, N: nc, unresolved: left / (nc * P * (P - 1) / 2), usable: R.sample.mixed, reasons: R.sample.reasons, sim: { draws: idx } }; },
    ppc: function (Pv, data, R, ex) { var q = K.ppc(ex, Pv.ppc_n);
      return { digest: mark(), w: idOf(q.w), c: q.c, k: q.k, t0: SD.tw * q.k, dt: SD.dt, n: q.n, rec: q.rec, band: q.band, pband: q.pband, recF: q.recF, postF: q.postF, priorF: q.priorF, p: q.p, alpha: Pv.ppc_alpha,
        med: [0, 1, 2, 3].map(function (i) { var v = K.quantileS(K.sorted(q.postF.map(function (f) { return f[i]; }).filter(function (x) { return x !== null; })), 0.5); return isFinite(v) ? v : null; }) }; },
    trace: function (ex, w) { var q = SD.ex.well.windows[w], b0 = Math.round(q.t0 / SD.dt); return ex === 'mis' && w === SD.ppc.w ? SD.ppc.mis.rec.map(function (v) { return v / 1000; }) : SD.traces[q.c].slice(b0, b0 + SD.W); } };
  function mark() { return 'made ' + (++made); }
  function refuse(name, line, what) { var e = new Error(line); e.name = name; e.line = line; e.what = what; throw e; }   // a step the engine refuses at the run
  function idOf(w) { return Math.floor(w / SD.K) + '-' + w % SD.K; }                                       // the script counts the windows in rows: subregion by subregion
  function rawOf(id) { var q = id.split('-'); return +q[0] * SD.K + +q[1]; }
  function placeOf(w) { var q = SD.ex.well.windows[w]; return { w: idOf(w), c: q.c, k: q.k, t0: q.t0 }; }
  function histsOf(rows, bins) { return MOD.map(function (m, j) { return K.hist(K.col(rows, j), bins, 0, 1, true); }); }
  SIM.recording = { win: SD.ex.well.windows.map(function (q, w) { return placeOf(w); }), T: SD.T_rec, tw: SD.tw, nSub: SD.regions.length, activity: SD.ifr };   // without the subregion discarded in Processing
  // the recording's windows, without those of the subregions that the run W left out of the posterior
  SIM.recordingOf = function (W) { var out = W && W.subregions ? W.subregions.filter(function (q) { return q.state === 'left_out'; }).map(function (q) { return q.index; }) : []; return out.length ? Object.assign({}, SIM.recording, { win: SIM.recording.win.filter(function (q) { return out.indexOf(q.c) < 0; }) }) : SIM.recording; };
  // the partition with each subregion's state, as sbitool/posteriors.py `windows` says it: discarded wins over left out
  function subregionsOf(Pv) { return SD.regions.map(function (q) { return { index: q.index, center: q.center, members: q.members, state: SD.discarded.indexOf(q.center) >= 0 ? 'discarded' : (Pv.left_out_here || []).indexOf(q.center) >= 0 ? 'left_out' : 'fed' }; }); }
  // the matrix of the pair a, b with a's index first, from a table that holds each pair once, the smaller parameter first
  function byPair(table) { var turned = {}; return function (a, b) { if (a < b) return table[a + ',' + b]; var key = b + ',' + a, H = table[key];
    if (!turned[key]) turned[key] = H[0].map(function (v, n) { return H.map(function (row) { return row[n]; }); }); return turned[key]; }; }
  function gateFor(ex, rows) { var g = SD.gate, X = SD.ex[ex], SZ = K.gateSize(g.alpha, g.n_null, g.level), sc = SD.M * g.n_rank, crit = null, c;
    for (c = 0; c <= sc; c++) if (K.pValue(c, g.null_c) < g.alpha) { crit = c / sc; break; }
    var win = rows.map(function (w) { var cc = X.gate_c[w], p = K.pValue(cc, g.null_c); return Object.assign(placeOf(w), { T: cc / sc, p: p, flag: p < g.alpha }); });
    var nf = win.filter(function (q) { return q.flag; }).length, share = rows.length ? nf / rows.length : 0, band = SZ.size_lo === null ? null : { lo: SZ.size_lo, hi: SZ.size_hi };
    return { digest: mark(), win: win, nFlag: nf, n: rows.length, share: share, size: band, tCrit: crit, verdict: !band ? null : share > band.hi ? 'above' : share < band.lo ? 'below' : 'within', sim: { size: SZ }, nullT: g.null_c.map(function (q) { return q / sc; }), alpha: g.alpha, level: g.level }; }
  // the frame's own nodes, in place of the engine's (sbitool/nodes.py, its forms) and of the host: the levels of the hierarchy and,
  // of each level, the nodes of the one recording the frame has data of (the batch holds two more, which have none)
  function nodesOf(level) { var at = function (name, subs) { return { spec: 'node:' + level + ':' + name, name: name, subjects: subs || [HOME] }; };
    return level === 'window' ? SD.ex.well.windows.map(function (q) { return at(HOME + ':' + q.c + ':' + q.k); }) : level === 'region' ? upTo(SD.C).map(function (c) { return at(HOME + ':' + c); }) : level === 'well' ? [at(HOME)] : [at('DIV21', ['culture_01', 'culture_02', 'culture_03'])]; }
  function membersOf(spec, w) { var q = spec.split(':'), win = SD.ex.well.windows[w]; return (q[3] === undefined || +q[3] === win.c) && (q[4] === undefined || +q[4] === win.k); }
  var HOME = kit.data.subject, NODE_STEPS = ['node', 'sample', 'structure', 'cond', 'ccorr'], COSTS = { cost_node: 9, cost_sample: 412, cost_cond: 41, cost_ccorr: 5160 };
  // SEVERAL NODES (D-350): a node's step runs for each node chosen; a node computed in one set is kept and used again in every other, as the
  // application's records are; the average is made from the K values. KEPT[example|spec|step] = {key: what it was made from, v, r: its run}
  var KEPT = {}, OWN = {}; NODE_STEPS.forEach(function (id) { var own = SIM[id]; OWN[id] = own; SIM[id] = function (Pv, data, R, ex) { var L0 = chosenSpecs(), V = L0.map(function (spec) { return keptOr(id, spec, ex, Pv, data, R); }); return V.length === 1 ? V[0] : setValue(id, L0, V.map(function (v) { return { v: v, state: 'done' }; }), ex); }; });
  function stepOf(id) { return L.steps.filter(function (q) { return q.id === id; })[0]; }
  function valueIn(R, id, spec) { var V = R[id]; return !V || !V.members ? V : (V.members.filter(function (m) { return m.spec === spec; })[0] || NOT_KEPT).value; }
  function keyOf(id, spec, Pv, R) { return JSON.stringify([stepOf(id).params.map(function (p) { return Pv[p]; }), stepOf(id).needs.map(function (n) { var v = valueIn(R, n, spec); return v ? v.digest : null; })]); }
  function keptOr(id, spec, ex, Pv, data, R) { var at = ex + '|' + spec + '|' + id, key = keyOf(id, spec, Pv, R), R1 = Object.assign({}, R); if (KEPT[at] && KEPT[at].key === key) return KEPT[at].v;
    NODE_STEPS.forEach(function (n) { if (R[n]) R1[n] = valueIn(R, n, spec); }); KEPT[at] = { key: key, v: OWN[id](Pv, data, R1, ex, spec) }; return KEPT[at].v; }
  function setValue(id, specs, Q, ex) { var done = Q.every(function (q) { return q.state === 'done'; }), A = done ? AVERAGE[id](specs, Q.map(function (q) { return q.v; }), ex) : null, refused = done ? null : { name: 'The average needs every chosen node', line: Q.filter(function (q) { return q.state === 'done'; }).length + ' of ' + Q.length + ' nodes computed' };
    return { digest: mark(), set: specs, members: specs.map(function (spec, i) { return { spec: spec, state: Q[i].state, value: Q[i].v }; }), average: A, refused: refused }; }
  function over(V, get) { return K.average(V.map(get)); }
  function lists(V, get, n) { var out = { mean: [], lo: [], hi: [], sd: [], n: [] }; for (var j = 0; j < n; j++) { var q = over(V, function (v) { return get(v)[j]; }); Object.keys(out).forEach(function (k) { out[k].push(q[k]); }); } return out; }
  function averageOf(specs, V) { return { digest: mark(), avg: true, nodes: specs, unmixed: specs.filter(function (s, i) { return unmixed(V[i]); }) }; }
  // the sampler's diagnostics are not averaged: per parameter the worst over the nodes and whose it is, null when no node has one (node_sets._worst)
  function worstOf(V, k, sign) { if (!V.some(function (v) { return v[k]; })) return null; var out = { value: [], node: [] }; upTo(P).forEach(function (j) { var at = -1; V.forEach(function (v, i) { if (v[k] && (at < 0 || sign * (v[k][j] - V[at][k][j]) > 0)) at = i; }); out.value.push(V[at][k][j]); out.node.push(at); }); return out; }
  var AVERAGE = {
    node: function (specs, V) { return averageOf(specs, V); }, sample: function (specs, V) { return Object.assign(averageOf(specs, V), { worst: { rhat: worstOf(V, 'rhat', 1), ess: worstOf(V, 'ess', -1) } }); },
    structure: function (specs, V, ex) { var out = averageOf(specs, V), H = lists(V, function (v) { return v.hist; }, P), M = lists(V, function (v) { return v.mix.hist; }, P), r = lists(V, function (v) { return v.r; }, P), S = {}, lo = {}, hi = {}, made = {};
      ['q05', 'q50', 'q95', 'sd', 'contraction'].forEach(function (k) { var q = over(V, function (v) { return v.S[k]; }); S[k] = q.mean; lo[k] = q.lo; hi[k] = q.hi; });
      var lim = upTo(P).map(function (j) { return [Math.min.apply(null, V.map(function (v) { return v.lim[j][0]; })), Math.max.apply(null, V.map(function (v) { return v.lim[j][1]; }))]; }), U = specs.map(function (s) { return KEPT[ex + '|' + s + '|sample'].v.sim.U; });
      // the pairs over the nodes' ranges together: each node's draws binned anew, its counts over n times the cell's area, then the mean
      function pair(a, b) { var area = (lim[a][1] - lim[a][0]) * (lim[b][1] - lim[b][0]) / 400, T = U.map(function (u) { var to = function (j) { return K.col(u, j).map(function (v) { return (v - lim[j][0]) / (lim[j][1] - lim[j][0]); }); }; return K.hist2(to(a), to(b), 20).map(function (row) { return row.map(function (c) { return c / (u.length * area); }); }); }); return T[0].map(function (row, m) { return K.average(T.map(function (t) { return t[m]; })).mean; }); }
      return Object.assign(out, { S: S, S_lo: lo, S_hi: hi, hist: H.mean, hist_lo: H.lo, hist_hi: H.hi, mix: Object.assign({ hist: M.mean, hist_lo: M.lo, hist_hi: M.hi }, { q05: over(V, function (v) { return v.mix.q05; }).mean, q50: over(V, function (v) { return v.mix.q50; }).mean, q95: over(V, function (v) { return v.mix.q95; }).mean }), lim: lim,
        h2: function (a, b) { var x = Math.min(a, b), y = Math.max(a, b), key = x + ',' + y, H2 = made[key] = made[key] || pair(x, y); return a < b ? H2 : H2[0].map(function (v, n) { return H2.map(function (row) { return row[n]; }); }); },
        r: r.mean, r_lo: r.lo, r_hi: r.hi, r_sd: r.sd, order: upTo(P).sort(function (a, b) { return S.contraction[b] - S.contraction[a] || a - b; }), aoe: K.aoe(r.mean) }); },
    cond: function (specs, V) { var W = V[0], G = W.G, n = specs.length, g1 = [], g2 = [], O = { mean: [], lo: [], hi: [] }, wide = [], two = {};
      upTo(P).forEach(function (j) { var gs = V.map(function (v) { return v.grid(j); }), lo = Math.min.apply(null, gs.map(function (g) { return g[0]; })), hi = Math.max.apply(null, gs.map(function (g) { return g[G - 1]; })), x = K.unionGrid(gs), q = K.average(V.map(function (v, k) { return K.interp(x, gs[k], v.one(j)); }));
        g1.push(x); g2.push(upTo(G).map(function (k) { return lo + k * (hi - lo) / (G - 1); })); O.mean.push(q.mean); O.lo.push(q.lo); O.hi.push(q.hi); wide.push(gs.every(function (g) { return (g[G - 1] - g[0]) / ((hi - lo) / (G - 1)) >= MIN_COMMON_CELLS; })); });
      // a conditional that the grid of one node or more does not resolve is withheld, and so is a pair whose range is too narrow on the common grid
      function lack(i, j) { return V.filter(function (v) { return v.bad(i, j); }).length; }
      function withheld(i, j) { return lack(i, j) > 0 || (j !== undefined && !(wide[i] && wide[j])); }
      return Object.assign(averageOf(specs, V), { point: W.point, us: V.map(function (v) { return v.u; }), G: G, grid: function (j) { return g1[j]; }, grid2: function (j) { return g2[j]; }, one: function (j) { return O.mean[j]; }, one_lo: function (j) { return O.lo[j]; }, one_hi: function (j) { return O.hi[j]; },
        two: function (i, j) { var key = i + ',' + j; return two[key] = two[key] || lists(V.map(function (v) { return K.onGrid(v.two(i, j), v.grid(i), v.grid(j), g2[i], g2[j]); }), function (t) { return t; }, G).mean; }, withheld: withheld, n_unresolved: lack }); },
    ccorr: function (specs, V) { var q = lists(V, function (v) { return v.R; }, P); return Object.assign(averageOf(specs, V), { R: q.mean, R_lo: q.lo, R_hi: q.hi, R_sd: q.sd, lacks: q.n, N: V[0].N, unresolved: over(V, function (v) { return [v.unresolved]; }).mean[0] }); } };
  // the frame's own nodes, in place of the engine's: those chosen, as a list
  FRAME_HOST = { choice: ['node:region:' + HOME + ':0', 'node:region:' + HOME + ':1', 'node:region:' + HOME + ':3'], level: 'region', answers: ['node:well:' + HOME, ['window', 'region', 'well', 'batch'].map(function (v) { return { name: v, builtin: true, n_nodes: nodesOf(v).length }; }), nodesOf('region')], actions: {},
    choose: function (v) { var to = typeof v === 'string' ? [v] : v.slice(), lv = to.length ? to[0].split(':')[1] : FRAME_HOST.level, list = nodesOf(lv); if (/:$/.test(to[0] || '')) to = [list[0].spec]; to = list.map(function (n) { return n.spec; }).filter(function (s) { return to.indexOf(s) >= 0; });
      if (JSON.stringify(to) === JSON.stringify(FRAME_HOST.choice)) return; FRAME_HOST.answers[2] = list; FRAME_HOST.level = lv; FRAME_HOST.choice = to; FRAME_HOST.actions = {}; swap(to); },
    start: function (id) { var n = Math.max(1, chosenSpecs().length); FRAME_HOST.actions[id] = { running: false, problem: null, value: { seconds: COSTS[id] * n, parts: 1, note: '' } }; kit.patch({}); } };
  // the nodes chosen have changed: each step shows what is kept of them, in the parameters it last ran with
  var LAST = {};
  function swap(to) { var S = kit.state(), k = S.subject === undefined ? '_' : S.subject, ex = S.example, res = {}, ran = {}, now = Object.assign({}, S.results);
    NODE_STEPS.forEach(function (id) { if (S.ran[id]) LAST[id] = S.ran[id]; var r = LAST[id], Q = to.map(function (spec) { var q = KEPT[ex + '|' + spec + '|' + id]; return !q || !r ? { v: null, state: 'not_run' } : { v: q.v, state: q.key === keyOf(id, spec, r.params, now) ? 'done' : 'stale' }; }), some = r && r.ex === ex && Q.some(function (q) { return q.state === 'done'; });
      res[id] = now[id] = !some ? null : to.length === 1 ? Q[0].v : setValue(id, to, Q, ex); var ok = to.filter(function (s, i) { return Q[i].state === 'done'; }); if (some) ran[id] = Object.assign({}, r, { shown: { level: { v: levelNow(), t: LEVELS[levelNow()] }, nodes: { v: ok, t: names(ok), n: FRAME_HOST.answers[2].length } } }); });
    var R = {}, W = {}; R[k] = res; W[k] = ran; kit.patch({ results: R, ran: W }); }
  // @end
  // ---------------------------------------------------------------- the parameters chosen for the pairs and the conditionals (a view choice)
  function chosen(S, v) { v = v || S.view || {}; var r = st(S), mode = v.pick || 'corr', n = +(v.n || 6), sel = MOD.map(function (m, j) { return S.sel[m.id] ? j : -1; }).filter(function (j) { return j >= 0; });
    if (mode === 'all') return r.order.slice();
    if (mode === 'sel') return r.order.filter(function (j) { return sel.indexOf(j) >= 0; });
    // the most correlated n: the pair with the largest |r|, then, one at a time, the parameter most correlated with those chosen
    if (P < 2) return r.order.slice(); var best = null, a, b; for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) if (!best || Math.abs(r.r[a][b]) > Math.abs(r.r[best[0]][best[1]])) best = [a, b];
    var out = best.slice(); while (out.length < Math.min(n, P)) { var nx = -1, nv = -1; for (a = 0; a < P; a++) { if (out.indexOf(a) >= 0) continue; var v = Math.max.apply(null, out.map(function (q) { return Math.abs(r.r[a][q]); })); if (v > nv) { nv = v; nx = a; } } out.push(nx); }
    return r.order.filter(function (j) { return out.indexOf(j) >= 0; }); }
  var PICK = [{ id: 'pick', name: 'Parameters', options: [{ v: 'corr', label: 'The most correlated n' }, { v: 'sel', label: 'Those chosen (the list, or Marginals)' }, { v: 'all', label: 'All' }], default: 'corr' },
    { id: 'n', name: 'n', options: [2, 3, 4, 6, 8, 12, 16].map(function (k) { return { v: k, label: String(k) }; }), default: 6 }];
  // the parameters' chooser of a grid panel (kit 2026-12-02 (2): a popover with a count, actions and a list, beside the panel)
  var NS = [2, 3, 4, 6, 8, 12, 16];
  function viewOf(S, pid) { return (S.views && S.views[pid]) || {}; }
  function pickPop(pid, title) { return { id: 'pick-' + pid, title: title, width: 260,
    blocks: [{ kind: 'text', text: function (S) { if (!ranked(S)) return P + ' parameters'; var v = viewOf(S, pid), k = chosen(S, v).length, m = v.pick || 'corr';
        return k + ' of ' + P + ' shown: ' + (m === 'all' ? 'all' : m === 'sel' ? 'those chosen here' : 'the most correlated ' + (+(v.n || 6))); } },
      { kind: 'actions', buttons: [
        { id: 'all', label: 'All', title: 'Show every parameter', do: function (k) { k.setView(pid, 'pick', 'all'); } },
        { id: 'none', label: 'None', title: 'Clear the choice, then pick parameters in the list', do: function (k) { k.select([], 'set'); k.setView(pid, 'pick', 'sel'); } },
        { id: 'corr', label: 'Most correlated', title: 'The most correlated n (n in the buttons beside)', do: function (k) { k.setView(pid, 'pick', 'corr'); } },
        { id: 'fewer', label: 'n \u2212 1', title: 'One step fewer in "the most correlated n"', dis: function (S) { return +(viewOf(S, pid).n || 6) <= NS[0]; }, do: function (k) { var n = +(viewOf(k.state(), pid).n || 6), i = NS.indexOf(n); k.setView(pid, 'n', NS[Math.max(0, i - 1)]); k.setView(pid, 'pick', 'corr'); } },
        { id: 'more', label: 'n + 1', title: 'One step more in "the most correlated n"', dis: function (S) { return +(viewOf(S, pid).n || 6) >= NS[NS.length - 1]; }, do: function (k) { var n = +(viewOf(k.state(), pid).n || 6), i = NS.indexOf(n); k.setView(pid, 'n', NS[Math.min(NS.length - 1, i + 1)]); k.setView(pid, 'pick', 'corr'); } }] },
      { kind: 'list', rows: function (S) { var ord = ranked(S) ? st(S).order : MOD.map(function (m, j) { return j; }), on = ranked(S) ? chosen(S, viewOf(S, pid)) : [];
        return ord.map(function (j) { var sh = on.indexOf(j) >= 0; return { id: MOD[j].id, color: sh ? S.C.accent : S.C.hair2, name: S.pname(j), value: sh ? 'shown' : '',
          onClick: function (k, e) { var S2 = k.state(), v = viewOf(S2, pid); if (ranked(S2) && (v.pick || 'corr') !== 'sel') k.select(chosen(S2, v).map(function (q) { return MOD[q].id; }), 'set');
            k.select([MOD[j].id], e && e.altKey ? 'remove' : 'toggle'); k.setView(pid, 'pick', 'sel'); } }; }); } }] }; }
  // the node shown, for every picture of the nodes (the card Node carries the same choice), and each node's curve behind the average
  var SHOW = { id: 'show', name: 'Show', list: true, get default() { return showing({}); }, options: function () { var L0 = chosenSpecs(); return (L0.length > 1 ? [{ v: AVG, label: 'Average of ' + L0.length }] : []).concat(L0.map(function (q) { return { v: q, label: nodeWords(q).name }; })); } };
  var EACH = { id: 'each', name: 'Each node\u2019s curve', options: [{ v: 'off', label: 'Hidden' }, { v: 'on', label: 'Shown' }], default: 'off' };
  var COORD = { id: 'coord', name: 'Coordinates', options: [{ v: 'phys', label: 'Physical units' }, { v: 'unit', label: '0 to 1 scale' }], default: 'phys' };
  // ---------------------------------------------------------------- a grid of cells (the pairs, the conditionals): cells scaled to fit
  function gridGeo(r, k, leg) { var L = 54, T = 8, B = 58, R = leg ? 70 : 10, cell = Math.max(6, Math.floor(Math.min((r.w - L - R) / k, (r.h - T - B) / k)));
    return { L: r.x + L, T: r.y + T, cell: cell, gap: cell >= 14 ? 3 : 1, k: k }; }
  function gridNames(ctx, g, js, S, Dr) { var every = Math.max(1, Math.ceil(14 / g.cell)), f = Dr.font(S, Math.max(8.5, Math.min(10.5, g.cell / 3))), shown = [];
    js.forEach(function (j, i) { if (i % every) return; var c = g.L + i * g.cell + (g.cell - g.gap) / 2, y = g.T + i * g.cell + (g.cell - g.gap) / 2;
      ctx.save(); ctx.font = f; ctx.fillStyle = S.C.ink; ctx.textBaseline = 'middle'; ctx.textAlign = 'right'; var s = S.pname(j); while (s.length > 3 && ctx.measureText(s).width > 50) s = s.slice(0, -1);
      ctx.fillText(s, g.L - 5, y); ctx.translate(c, g.T + g.k * g.cell + 4); ctx.rotate(-Math.PI / 2); ctx.textAlign = 'right'; ctx.fillText(s, 0, 0); ctx.restore(); shown.push(s); });
    // the grid's two axes: the parameters (each cell over the draws' range of its parameter, written on hover and in the inset)
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: { name: 'parameter (each cell over its own range)', unit: '', ticks: shown, line: true }, y: { name: 'parameter', unit: '', ticks: shown, line: true } });
    ctx.save(); ctx.strokeStyle = S.C.line; ctx.beginPath(); ctx.moveTo(g.L - 0.5, g.T); ctx.lineTo(g.L - 0.5, g.T + g.k * g.cell); ctx.lineTo(g.L + g.k * g.cell, g.T + g.k * g.cell + 0.5); ctx.stroke(); ctx.restore(); }
  function colorBar(ctx, x, y, h, S, Dr, lo, hi, ramp, name) { var steps = 30; for (var s = 0; s < steps; s++) { ctx.fillStyle = ramp(1 - (s + 0.5) / steps); ctx.fillRect(x, y + s * h / steps, 9, h / steps + 0.5); }
    var tk = Dr.ticks(lo, hi, 3), shown = []; ctx.save(); ctx.fillStyle = S.C.muted; ctx.font = Dr.mono(10); ctx.textBaseline = 'middle'; tk.forEach(function (v) { var yy = y + (hi - v) / (hi - lo) * h; ctx.fillText(Dr.fmt(v, tk), x + 13, yy); shown.push(Dr.fmt(v, tk)); });
    ctx.font = Dr.font(S, 10); ctx.textBaseline = 'alphabetic'; ctx.fillText(name, Math.max(2, x - 20), y - 12); ctx.restore();
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: null, y: { name: name, unit: '', ticks: shown, line: true, colourBar: true } }); }
  // the hovered (clicked) cell enlarged: a 2-D picture with its two axes, drawn over the grid in the picture's corner
  function inset(ctx, r, S, Dr, a, b, paint, title) { var w = Math.min(260, r.w * 0.45), h = Math.min(230, r.h * 0.55), x = r.x + r.w - w - 6, y = r.y + 6;
    if (w < 150 || h < 130) return [];
    ctx.save(); ctx.fillStyle = S.C.surface; ctx.strokeStyle = S.C.hair2; ctx.fillRect(x, y, w, h); ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1); ctx.restore();
    text(ctx, title, x + 8, y + 11, { font: Dr.font(S, 10.5, true), col: S.C.ink });
    var p = { x: x + 48, y: y + 36, w: w - 60, h: h - 80 }, L = paint.lim;
    var A = Dr.axes(ctx, p, { x: axisOf(S, a, L[a][0], L[a][1], Dr), y: axisOf(S, b, L[b][0], L[b][1], Dr) }, S);
    paint.draw(ctx, p, A); return []; }
  // ---------------------------------------------------------------- the time a node's step would take, asked for by a button (posteriors.expected_cost)
  function secondsText(s) { return s < 90 ? 'about ' + Math.max(1, Math.round(s)) + ' s' : s < 5400 ? 'about ' + Math.round(s / 60) + ' minutes' : 'about ' + FMT.num(s / 3600, 1) + ' hours'; }
  // the sampler's reading: the node's own, or in the average the worst over the nodes, each with the node that has it
  function samplerText(S) { var V = one(S, 'sample'), W, r, e; if (!V) return null;
    function worst(q, sign) { if (!q || !full(q.value) || !full(q.node)) return null; var k = 0; q.value.forEach(function (v, j) { if (sign * (v - q.value[k]) > 0) k = j; }); return { v: q.value[k], who: ' (' + nodeWords(V.nodes[q.node[k]]).name + ')' }; }
    if (V.avg) { W = V.worst || {}; r = worst(W.rhat, 1); e = worst(W.ess, -1); } else { r = num(V.rhatMax) ? { v: V.rhatMax, who: '' } : null; e = num(V.essMin) ? { v: V.essMin, who: '' } : null; }
    var o = [r ? 'largest R-hat ' + FMT.num(r.v, 3) + r.who : null, e ? 'smallest effective sample size ' + FMT.num(Math.floor(e.v), 0) + e.who : null].filter(Boolean).join(', '); return o ? o.charAt(0).toUpperCase() + o.slice(1) + '.' : null; }
  function costLine(step) { return function (S0) { var id = 'cost_' + step, a = (host().actions || {})[id] || {}, v = a.value, pt = kit.data['parts_' + step], out = [], Mb = chosenSpecs().length > 1 ? membersOfSet(S0, step) : [];
    if (Mb.length) out.push(Mb.filter(function (m) { return m.state === 'done'; }).length + ' of ' + many(Mb.length) + ' computed.');
    if (step === 'sample') { var dg = samplerText(S0); if (dg) out.push(dg); }
    if (pt && num(pt.done) && pt.done > 0 && pt.done < pt.n) out.push(pt.done + ' of ' + pt.n + ' parts are kept: a run goes on from them.');
    if (a.running) out.push('Timing the node\u2019s density.'); else if (a.problem) out.push(a.problem.line + '.');
    else if (v) out.push(v.seconds === 0 ? 'Nothing is left to compute.' : num(v.seconds) ? 'Expected on this computer: ' + secondsText(v.seconds) + (v.parts > 1 ? ', in ' + v.parts + ' parts' : '') + (v.note ? ' (' + v.note + ')' : '') + '.' : 'Not estimated' + (v.note ? ': ' + v.note : '') + '.');
    return { text: out.join(' '), busy: !!a.running, buttons: [{ id: 'estimate', label: 'Estimate', title: 'How long this step would take on this computer, from a timing of the node\u2019s density', do: function () { host().start(id); } }] }; }; }
  var NO_BAND = 'The set of simulated windows is too small to say what share a calibrated gate flags.';
  var LENGTH = num(kit.data.T) ? kit.data.T : null, TW = num(kit.data.window_s) ? ' = ' + kit.data.window_s + ' s' : '', NOT_YET = 'Not available yet: it needs the simulator of recordings on the cluster, which is not built.';
  // ---------------------------------------------------------------- the engine's problems by name: why it matters, and what can be done
  function whole(END) { return { label: 'The whole recording', patch: { span_a: 0, span_b: num(END) ? END : null } }; }
  var FIXES = {
    'The span ends before it starts': function (q, Pv, END) { return { why: 'The run refuses it: no window can lie inside.', fixes: [whole(END)] }; },
    'The span starts after the recording\u2019s end': function (q, Pv, END) { return { why: 'The run refuses it: nothing of this recording lies in the span.', fixes: [whole(END)] }; },
    'No whole window in the span': function (q, Pv, END, tw) { return { why: 'The run refuses it: only windows that lie wholly inside the span are used.', fixes: [whole(END)].concat(num(tw) ? [{ label: 'Or widen the span to ' + FMT.num(tw, 2) + ' s or more in Settings.', text: true }] : []) }; },
    'Node': function (q, Pv, END, tw, subj) { var own = !!subj && q.line.indexOf(subj + ': ') === 0; return { why: 'The run refuses it: the node\u2019s posterior is the product over all its windows, so every recording of the node needs its draws.', fixes: [{ label: own ? 'Run \u201cPosterior draws\u201d of this recording first.' : 'Choose the other recording in the top bar and run its draws, or choose another node in its step.', text: true }] }; },
    'The local calibration cannot run': function () { return { why: 'Advice: this step is left out of the run, the others go on.', fixes: [{ label: 'Open Network diagnostics and run what is missing.', text: true }] }; },
    'Many windows are flagged': function () { return { why: 'Advice: the posteriors are drawn all the same, each with the mark of the check.', fixes: [{ label: 'Look at the flagged windows in \u201cWindows along the recording\u201d; a span without them can be chosen.', text: true }] }; },
    'No window left in the node': function () { return { why: 'The run refuses it: there is nothing to multiply.', fixes: [{ label: 'Include the flagged windows', patch: { node_exclude_flagged: false } }, { label: 'Or choose another node in its step.', text: true }] }; },
    'The draws cannot be used yet': function (q, Pv) { return { why: 'Advice: the node\u2019s panels are drawn from them, each with this mark.', fixes: Pv.node_draws * 2 <= 20000 ? [{ label: 'Double the draws per chain, to ' + 2 * Pv.node_draws, patch: { node_draws: 2 * Pv.node_draws } }] : [{ label: 'Whiten the coordinates', patch: { node_whiten: true } }] }; },
    'A draw is better than the best vector': function (q, Pv) { return { why: 'Advice: the best candidate is a point that a draw of the posterior beats.', fixes: (Pv.node_candidates * 2 <= 200 ? [{ label: 'Take ' + 2 * Pv.node_candidates + ' candidates per window', patch: { node_candidates: 2 * Pv.node_candidates } }] : []).concat([{ label: 'Condition on a draw instead', patch: { cond_point: 'draw' } }].filter(function () { return Pv.cond_point !== 'draw'; })).concat(Pv.cond_point === 'draw' && Pv.node_candidates * 2 > 200 ? [{ label: 'The conditionals are taken at a draw: nothing to change.', text: true }] : []) }; },
    'No node is chosen': function (q, Pv, END, tw, subj, S) { var L0 = nodesHere(S); return { why: 'The run refuses it: there is nothing to take the product over.', fixes: L0.length ? [{ label: 'Tick at least one node in the step Node.', text: true }] : [] }; },
    'The conditioning point may not be typical': function () { return { why: 'Advice: the conditionals are drawn all the same, each with this mark.', fixes: [{ label: 'Condition on the best candidate', patch: { cond_point: 'best' } }] }; },
    // the average's two (sbitool/node_sets.py): conditionals that one node or more does not resolve, or that the common grid does not
    'Some pairs have no average': function (q, Pv) { return emptyInAverage('these pairs', Pv); },
    'Not resolved in every node': function (q, Pv) { return emptyInAverage('they', Pv); },
    'No subregion is left': function () { return { why: 'The run refuses it: there would be nothing to draw a posterior from.', fixes: [{ label: 'Put back every subregion left out', patch: { left_out_here: [] } }] }; },
    'A subregion left out no longer exists': function (q, Pv, END, tw, subj, S) { var W = S.results.windows, here = W && full(W.subregions) ? W.subregions.map(function (x) { return x.center; }) : null; return { why: 'Advice: nothing is left out for it.', fixes: here ? [{ label: 'Remove it from the list', patch: { left_out_here: Pv.left_out_here.filter(function (c) { return here.indexOf(c) >= 0; }) } }] : [] }; },
    'A discarded subregion no longer exists': function () { return { why: 'Advice: nothing is discarded for it.', fixes: [{ label: 'Remove it from the list in Processing.', text: true }] }; },
    'More conditioning draws than draws': function (q) { var S = (q.values || {}).S; return { why: 'The run refuses it: each draw is used once.', fixes: num(S) ? [{ label: 'Use all ' + S + ' draws', patch: { cond_n: Math.min(2000, S) } }] : [] }; },
    'The grid is too coarse': function (q) { var g = (q.values || {}).grid_needed, now = (q.values || {}).grid; return { why: 'Advice: the conditionals that are not resolved are left empty.', fixes: num(g) && g <= 200 ? [{ label: 'Use ' + g + ' points per axis', patch: { cond_grid: g } }] : now === 200 ? [{ label: '200 points per axis are the most that can be asked for.', text: true }] : [{ label: 'Use 200 points per axis, the most that can be asked for', patch: { cond_grid: 200 } }] }; },
    'Processing differs from the model': function () { return { why: 'A report, nothing to correct here: the windows are cut with the model\u2019s value.', fixes: [] }; } };
  function emptyInAverage(what, Pv) { var g = Math.min(200, 2 * Pv.cond_grid); return { why: 'A report: ' + what + ' are left empty in the average and shown per node.', fixes: (g > Pv.cond_grid ? [{ label: 'Use a finer grid, ' + g + ' points per axis', patch: { cond_grid: g } }] : []).concat([{ label: 'Or choose fewer nodes in the step Node.', text: true }]) }; }
  // @illustrative
  // what sbitool/posteriors.py `problems` says of the values in force, for this frame's data
  function problemsHere(S) { var out = [], Pv = S.params, R = SIM.recording, B = num(Pv.span_b) ? Pv.span_b : R.T, subs = subregionsOf(Pv), absent = (Pv.left_out_here || []).filter(function (c) { return !subs.some(function (q) { return q.center === c; }); }), rows = inSpan(R, Pv.span_a, Pv.span_b).filter(function (q) { return subs[q.c].state === 'fed'; }), anyFed = subs.some(function (q) { return q.state === 'fed'; }), g = S.results.gate, specs = chosenSpecs(), level = levelNow(), several = specs.length > 1, nS = Pv.node_chains * Pv.node_draws;   // here the number of draws is known before they are made, so the run of this frame meets no refusal
    // the first node of which `when` holds: what it says, after its name and before the number of the others when several are chosen
    function first(step, when, tell) { var L0 = membersOfSet(S, step).filter(function (m) { return m.value && when(m.value); }); if (L0.length) tell(L0[0].value, several ? nodeWords(L0[0].spec).name + (L0.length > 1 ? ' and ' + (L0.length - 1) + ' more' : '') + ': ' : ''); return L0.length > 0; }
    function say(severity, name, key, cause, line, what, values) { var q = { id: name + ':' + key, severity: severity, name: name, line: line, what: what, why: '', fixes: [], values: values }; if (cause) q.cause = cause; out.push(q); }
    if (S.subject && S.subject !== HOME) say('refuse', 'No data in this frame', '', 'span_a', S.subject + ': this frame holds the posteriors of ' + HOME + ' only', 'The illustrative data of this frame were made for ' + HOME + '; ' + S.subject + ' is a recording of the project without data here. Choose ' + HOME + ' in the top bar.');
    if (level && !specs.length) { say('refuse', 'No node is chosen', '', '', '0 of ' + many(nodesHere(S).length), 'The posterior is asked of the nodes that are ticked in the step Node.'); out[out.length - 1].step = 'node'; }
    if (level === 'batch' && specs.length) say('refuse', 'Node', '', '', 'culture_02: Posterior draws not run', 'Run that step first. In this frame the batch\u2019s other two recordings have no data.');
    if (B <= Pv.span_a) say('refuse', 'The span ends before it starts', 'inference.span.end_s', 'span_b', 'end ' + FMT.num(B, 2) + ' s, start ' + FMT.num(Pv.span_a, 2) + ' s', 'The span\u2019s end lies at or before its start.');
    else if (Pv.span_a >= R.T) say('refuse', 'The span starts after the recording\u2019s end', 'inference.span.start_s', 'span_a', 'start ' + FMT.num(Pv.span_a, 2) + ' s, the recording lasts ' + FMT.num(R.T, 2) + ' s', 'Start the span earlier: nothing of this recording lies in it.');
    else if (!anyFed) say('refuse', 'No subregion is left', 'inference.left_out_subregions_by_recording', 'left_out_here', 'all ' + subs.length + ' subregions are discarded or left out', 'No window of this recording would be given to the networks: keep at least one subregion.');   // foreseen, as the engine does (block E7)
    else if (!rows.length) say('refuse', 'No whole window in the span', 'inference.span.start_s', 'span_a', 'a window is ' + FMT.num(R.tw, 2) + ' s long', 'Widen the span, or use a longer recording.');
    else if (level !== 'batch') specs.some(function (spec) { var mine = rows.filter(function (q) { return membersOf(spec, rawOf(q.w)); }), fl = K.gateFlags(S.example, mine.map(function (q) { return rawOf(q.w); }));
      if (!mine.length) say('refuse', 'Node', '', 'span_a', nodeWords(spec).name + ': empty', 'None of its windows is among the windows of the span: check the span, the region and the window.');
      else if (Pv.node_exclude_flagged && fl.every(Boolean)) say('refuse', 'No window left in the node', 'inference.node.exclude_flagged', 'node_exclude_flagged', (several ? nodeWords(spec).name + ': ' : '') + 'all ' + mine.length + ' windows are flagged by the gate', 'Include flagged windows, or choose another node.'); else return false; return true; });
    if (absent.length && S.results.windows) say('advice', 'A subregion left out no longer exists', 'inference.left_out_subregions_by_recording', 'left_out_here', 'no subregion has the centre ' + absent.join(', '), 'The partition has changed since it was left out: nothing is left out for it. Remove it from the list.');
    if (g && g.verdict === 'above') say('advice', 'Many windows are flagged', '', '', g.nFlag + ' of ' + g.n + ' windows', 'More than a calibrated gate flags by chance: the recording may differ from the simulations, and its posteriors may not be trusted.');
    first('sample', function (v) { return !v.mixed; }, function (s, who) { say('advice', 'The draws cannot be used yet', 'inference.node.draws_per_chain', 'node_draws', who + s.reasons[0], 'Draw more per chain, or run it on the cluster. Chains that agree would still not exclude a mode that none of them started near.');
      if (Pv.cond_point === 'draw') say('advice', 'The conditioning point may not be typical', 'inference.conditional.point', 'cond_point', who + s.reasons.join('; '), 'The conditionals are exact at their point, but the point is one of draws that do not mix yet: it may not be typical of the node\u2019s posterior, and the grid spans these draws. The best candidate needs no draws and can be chosen instead.'); });
    first('sample', function (v) { return v.sim.above > 1; }, function (s, who) { say('advice', 'A draw is better than the best vector', 'inference.node.candidates_per_window', 'node_candidates', who + FMT.num(s.sim.above, 1) + ' nats above it', 'The best vector is the best of the windows\u2019 candidates only: use more candidates per window.'); });
    if (Pv.cond_n > nS) say('refuse', 'More conditioning draws than draws', 'inference.conditional.n_draws', 'cond_n', Pv.cond_n + ' conditioning draws of ' + nS, 'Each draw is used once: ask for fewer, or draw more from the posterior first.', { N: Pv.cond_n, S: nS });
    if (Pv.cond_point === 'draw' && Pv.cond_draw >= nS) say('refuse', 'Configuration', 'inference.conditional.draw', 'cond_draw', 'inference.conditional.draw: ' + Pv.cond_draw + ' is outside 0 to ' + (nS - 1), 'Choose one of the draws of the node.');
    var coarse = first('cond', function (v) { return v.nBad > 0; }, function (c, who) { say('advice', 'The grid is too coarse', 'inference.conditional.grid', 'cond_grid', 'Conditional distributions: ' + who + c.nBad + ' of ' + c.nPairs + ' pairs not resolved', 'The posterior is narrower than the grid\u2019s steps there' + (c.exceeds ? ': more than the largest grid (200 points) is needed.' : c.gridNeeded ? ': a grid of at least about ' + c.gridNeeded + ' points is needed.' : '.'), { grid: c.G, grid_needed: c.gridNeeded }); });
    function told(name, step, line, what) { say('report', name, 'inference.conditional.grid', 'cond_grid', line, what); Object.assign(out[out.length - 1], { id: name + ':inference.conditional.grid:' + step, step: step }); }
    var Cm = several && S.results.cond ? S.results.cond.average : null, Qm = several && S.results.ccorr ? S.results.ccorr.average : null, no1 = Cm ? upTo(P).filter(function (a) { return Cm.withheld(a); }).length : 0, no2 = Cm ? outOf(Cm) : null, noR = Qm ? upTo(P).reduce(function (t, a) { return t + upTo(a).filter(function (b) { return Qm.lacks[a][b] > 0; }).length; }, 0) : 0;
    if (no1) told('Not resolved in every node', 'cond', no1 + ' of ' + P + ' parameters: not resolved in every node', 'At least one node\u2019s own grid does not resolve them, so they have no average: use a finer grid.');
    if (no2 && no2.n) told('Some pairs have no average', 'cond', 'of ' + no2.all + ' pairs ' + [[no2.n - no2.off, 'not resolved in every node'], [no2.off, OFF_GRID]].filter(function (q) { return q[0]; }).map(function (q) { return q.join(' '); }).join(' and '), 'At least one node\u2019s own grid does not resolve them, or the nodes lie so far apart that one covers fewer than ' + MIN_COMMON_CELLS + ' cells of a grid over all of them: these pairs are shown per node. Use a finer grid, or fewer nodes.');
    if (noR) told('Not resolved in every node', 'ccorr', noR + ' of ' + P * (P - 1) / 2 + ' pairs', 'At least one node\u2019s grid does not resolve them, so the average leaves them empty: use a finer grid.');
    if (!coarse) first('ccorr', function (v) { return v.unresolved > 0; }, function (cc, who) { say('advice', 'The grid is too coarse', 'inference.conditional.grid', 'cond_grid', 'Conditional correlations: ' + who + FMT.num(100 * cc.unresolved, 1) + ' % of the conditionals not resolved', 'The posterior is narrower than the grid\u2019s steps there.', { grid: S.ran.ccorr ? S.ran.ccorr.params.cond_grid : null, grid_needed: null }); });
    return out; }
  // @end
  // ---------------------------------------------------------------- the card of the node
  function levelRow(S) { var lv = (host().answers || [])[1] || []; return { id: 'level', name: 'Level', list: true, options: lv.map(function (v) { return { v: v.name, label: LEVELS[v.name] || v.name }; }), value: levelNow(), set: function (v) { choose('node:' + v + ':'); } }; }
  // other nodes: asked of the host, then the view goes back to what 'Show' has first, the average of several or the one node
  function choose(to) { host().choose(to); kit.setView('marginals', 'show', typeof to === 'string' || to.length !== 1 ? AVG : to[0]); }
  // the level's nodes that hold the recording, in the hierarchy's order; the chosen ones too when the answer does not hold them
  function nodesHere(S) { var L0 = ((host().answers || [])[2] || []).filter(function (n) { return !S.subject || n.subjects.indexOf(S.subject) >= 0; }); return chosenSpecs().filter(function (s) { return !L0.some(function (n) { return n.spec === s; }); }).map(function (s) { return { spec: s }; }).concat(L0); }
  // the windows fed that a node holds, or null when it cannot be known here
  function windowsOf(S, n) { var W = S.results.windows, q = n.spec.split(':'), level = q[1], m; if (num(n.n_windows)) return n.n_windows; if (!W || !full(W.win) || !S.subject) return null; m = n.spec.slice(('node:' + level + ':' + S.subject).length).split(':').slice(1);
    return level === 'well' ? W.win.length : level === 'region' || level === 'window' ? W.win.filter(function (w) { return w.c === +m[0] && (m[1] === undefined || w.k === +m[1]); }).length : null; }
  function nodesRow(S) { return { id: 'nodes', name: 'Nodes', many: true, value: chosenSpecs(), set: choose,
    options: nodesHere(S).map(function (n) { var q = nodeWords(n.spec), w = windowsOf(S, n), sub = q.level === 'window' ? q.name.split(', ') : null; return { v: n.spec, label: sub && sub[1] ? sub[1] : q.name, group: sub && sub[1] ? sub[0] : undefined, note: q.level === 'window' || w === null ? '' : w + (w === 1 ? ' window' : ' windows') }; }) }; }
  // the selected windows as nodes: offered by a button, never made by a click on a window
  function windowSpecs(S) { return !S.subject ? [] : Object.keys(S.sel).filter(function (q) { return IS_WINDOW.test(q) && S.sel[q]; }).map(function (q) { return winOf(S, q.slice(1)); }).filter(Boolean).map(function (q) { return 'node:window:' + S.subject + ':' + q.c + ':' + q.k; }); }
  function usedText(S) { var V = membersOfSet(S, 'node').map(function (m) { return m.value; }), sum = function (k) { return V.reduce(function (t, v) { return t + v[k]; }, 0); }, N; if (!V.length || !V.every(function (v) { return v && full(v.nUsed) && full(v.nWindows) && full(v.nFlagged); })) return 'not counted yet';
    N = { nUsed: sum('nUsed'), nWindows: sum('nWindows'), nFlagged: sum('nFlagged') }; return N.nUsed + (N.nWindows === 1 ? ' window' : ' windows of ' + N.nWindows) + (N.nUsed < N.nWindows ? ', ' + N.nFlagged + ' flagged left out' : N.nFlagged ? ', ' + N.nFlagged + ' flagged among them' : ''); }
  // ---------------------------------------------------------------- the regions: a subregion's state, and the tools that change what is fed
  // `sets` names the setting a tool changes (the kit's README (16)); D_r and E_r are Processing's settings: shown here, never changed
  var STATES = { fed: { name: 'fed', color: 'ok' }, left_out: { name: 'left out', color: 'accent3', dim: true }, discarded: { name: 'discarded in Processing', color: 'muted', dim: true }, excluded: { name: 'excluded in Processing', color: 'flag' } };
  function subs(S) { var W = S.results && S.results.windows; return (W && full(W.subregions) && W.subregions) || []; }
  function inState(S, v) { return subs(S).filter(function (q) { return q.state === v; }); }
  function subName(q) { return 'S' + (q.index + 1); }
  function electrodeStates(S) { var out = {}, W = S.results && S.results.windows; subs(S).forEach(function (q) { q.members.forEach(function (e) { out[e] = q.state; }); }); [].forEach.call((W && W.excluded) || [], function (e) { out[e] = 'excluded'; }); return out; }
  // the subregions whose electrodes are all selected
  function picked(S) { return subs(S).filter(function (q) { return [].every.call(q.members, function (e) { return !!(S.sel || {})['e' + e]; }); }); }
  function pickedText(S) { var g = picked(S); return g.length ? g.map(subName).join(', ') : null; }
  function pick(k, q, e) { k.select(q ? [].map.call(q.members, function (m) { return 'e' + m; }) : [], e && e.shiftKey ? 'add' : e && e.altKey ? 'remove' : 'set'); }
  function outNow(S) { return S.params.left_out_here || []; }
  function canLeave(S) { return picked(S).filter(function (q) { return q.state !== 'discarded' && outNow(S).indexOf(q.center) < 0; }); }
  function canPut(S) { return picked(S).filter(function (q) { return outNow(S).indexOf(q.center) >= 0; }); }
  function setOut(k, list) { k.setParam('left_out_here', list.sort(function (a, b) { return a - b; })); }
  var LEAVE_OUT = { id: 'leave-out', sets: 'left_out_here', label: 'Leave out the selected', title: 'The windows of the selected subregions are not given to the networks. Only the posterior changes. A subregion discarded in Processing is changed there.', dis: function (S) { return !canLeave(S).length; }, do: function (k) { var S = k.state(); setOut(k, outNow(S).concat(canLeave(S).map(function (q) { return q.center; }))); }, then: 'The next run draws the posteriors from the windows that are left.' },
    PUT_BACK = { id: 'put-back', sets: 'left_out_here', label: 'Put back the selected', title: 'The windows of the selected subregions are given to the networks again', dis: function (S) { return !canPut(S).length; }, do: function (k) { var S = k.state(), back = canPut(S).map(function (q) { return q.center; }); setOut(k, outNow(S).filter(function (c) { return back.indexOf(c) < 0; })); }, then: 'The next run draws the posteriors with their windows again.' };
  // the stretch of time shown, as the span: never applied silently
  function shownSpan(S) { var T = S.time; return T && num(T.a) && num(T.b) && T.b > T.a ? [Math.round(T.a * 100) / 100, Math.round(T.b * 100) / 100] : null; }
  var SPAN_HERE = { id: 'span', sets: ['span_a', 'span_b'], label: 'Use the time shown as the span', title: 'Only the windows whole in the span are fed', dis: function (S) { var q = shownSpan(S), Pv = S.params, END = lengthOf(S), e = num(Pv.span_b) ? Pv.span_b : END; return !q || (Math.abs(q[0] - Pv.span_a) <= 0.005 && num(e) && Math.abs(q[1] - e) <= 0.005); }, do: function (k) { var S = k.state(), q = shownSpan(S), end = num(S.params.span_b) ? S.params.span_b : lengthOf(S);
    // the kit writes one setting at a time, and the engine refuses a start that is not before the end: the end goes first when the new start is not before the present end
    (num(end) && q[0] >= end ? ['span_b', 'span_a'] : ['span_a', 'span_b']).forEach(function (id) { k.setParam(id, q[id === 'span_a' ? 0 : 1]); }); }, then: 'The next run cuts the windows of that stretch.' };
  // ---------------------------------------------------------------- the layout
  var L = {
    id: 'posteriors', name: 'Posteriors', section: 'inference', configPath: 'project/sbitool.json',
    topbar: { subject: { name: 'Recording', default: kit.data.subject, options: kit.data.subjects || [] } },
    // GD11, D-241: the names are data of the loaded model (in the frame, the placeholder model)
    model: { name: MODEL.name, placeholder: MODEL.placeholder, parameters: MOD.map(function (m) { return { id: m.id, name: m.name, symbol: m.symbol, unit: m.unit, range: m.range.slice() }; }) },
    params: [
      { id: 'span_a', name: 'Span, start', unit: 's', kind: 'float', range: [0, LENGTH], default: 0, step: 0.01, explain: { plain: "Where in the recording the inference starts: only windows that lie wholly after this time are used.", formal: "The span [t_a, t_b] in seconds selects the windows w with t_a <= t_{0,w} and t_{0,w} + T_w <= t_b, where t_{0,w} is a window's start and T_w its length" + TW + "; t_a is this value." }, key: 'inference.span.start_s' },
      { id: 'span_b', name: 'Span, end', unit: 's', kind: 'float', range: [0, LENGTH], default: LENGTH, step: 0.01, explain: { plain: "Where in the recording the inference ends: only windows that end before this time are used. An end beyond the recording's is the recording's end.", formal: "t_b in the span [t_a, t_b] (seconds), at most the recording's length: a window w is used when t_{0,w} + T_w <= t_b, with t_{0,w} its start and T_w its length" + TW + "." }, key: 'inference.span.end_s' },
      { id: 'left_out_here', name: 'Subregions left out', unit: '', kind: 'ids', noun: 'subregions', noun1: 'subregion', default: [], explain: { plain: "The subregions of this recording whose windows are not given to the networks. Processing and Embeddings keep them. They are chosen on the probe in Results.", formal: "L_{r}, a list of centre electrodes of the recording r: a window is fed when it lies whole in the span and the centre of its subregion is in neither L_{r} nor D_{r}, the subregions discarded in Processing. The partition is formed before the removal, so the others keep their members and their numbers." }, key: 'inference.left_out_subregions_by_recording' },
      { id: 'n_post', name: 'Draws per window', unit: 'draws', kind: 'int', step: 10, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }, { v: 200, label: '200' }], default: 100, range: [50, 200], explain: { plain: "How many parameter sets are drawn from each window's posterior: more draws give smoother pictures and steadier numbers, and take longer.", formal: "n_{post} draws theta^{(s)} ~ q(theta | x_w), s = 1..n_{post}, for each window w, split equally over the M networks of the ensemble (n_{post} / M from each)." }, key: 'inference.n_post' },
      { id: 'seed', name: 'Seed of the draws', unit: '', kind: 'int', range: [0, 99999], default: 4242, step: 1, explain: { plain: "The starting point of the random draws: the same seed gives the same draws, so a result can be reproduced exactly.", formal: "The integer seed of the pseudo-random generators of the windows' draws, of the node's draws and of the choice of the conditioning draws; equal seeds and settings give identical draws." }, key: 'inference.seed' },
      { id: 'bins', name: 'Bins of the marginals', unit: '', kind: 'int', range: [10, 60], default: 25, step: 1, explain: { plain: "How finely the marginals are cut into bars: more bins show more detail, fewer bins are less noisy.", formal: "The number B of equal bins over each parameter's prior range [0, 1] (in the unit coordinate u) in which the draws are counted: those of the node's posterior and those of the windows." }, key: 'inference.summaries.bins' },
      { id: 'node_exclude_flagged', name: 'Leave out the flagged windows', unit: '', kind: 'bool', default: true, explain: { plain: "Whether the windows that the misspecification check flags are left out of the node's posterior.", formal: "I_n, the windows of the node n that enter the product pi_n(u): all of them, or those whose gate p-value is not below the level alpha." }, key: 'inference.node.exclude_flagged' },
      { id: 'node_candidates', name: 'Candidates per window', unit: 'draws', kind: 'int', range: [1, 200], default: 20, step: 1, explain: { plain: "How many of each window's own draws are tried as the best parameter set of the whole node: more give a better one and take longer.", formal: "K_h: for each window i of the node its K_h draws of highest density q(u | x_i) are candidates; the best vector u_n is the candidate of the largest J_n(u) = sum_{i in I_n} ln q(u | x_i)." }, key: 'inference.node.candidates_per_window' },
      { id: 'node_chains', name: 'Chains', unit: 'chains', kind: 'int', range: [4, 200], default: 10, step: 1, explain: { plain: "How many independent walks the sampler makes through the node's posterior: several that agree are the evidence that it was explored.", formal: "C, the number of chains of the slice sampler of pi_n; they start at different candidates, and the potential scale reduction compares them." }, key: 'inference.node.chains' },
      { id: 'node_warmup', name: 'Warm-up', unit: 'iterations', kind: 'int', range: [25, 5000], default: 300, step: 25, stepOnly: true, explain: { plain: "How many steps each walk makes before its draws are kept: it has to forget where it started.", formal: "The number of iterations of each chain that are run and left out before the kept ones; one iteration updates every coordinate once." }, key: 'inference.node.warmup' },
      { id: 'node_draws', name: 'Draws per chain', unit: 'draws', kind: 'int', range: [50, 20000], default: 400, step: 25, stepOnly: true, explain: { plain: "How many draws each walk keeps: more give steadier pictures of the node's posterior and take longer.", formal: "S_c, the kept iterations of each chain: the node has S = C S_c draws of pi_n, C the number of chains." }, key: 'inference.node.draws_per_chain' },
      { id: 'node_whiten', name: 'Whiten the coordinates', unit: '', kind: 'bool', default: false, explain: { plain: "Whether the sampler moves along the posterior's own directions, found in the warm-up: it helps when parameters are tightly tied to one another.", formal: "The chains run in y with u = c + L y, c the mean and L the Cholesky factor of the covariance of the warm-up's draws, so that the coordinates are nearly uncorrelated; pi_n is unchanged." }, key: 'inference.node.whiten' },
      { id: 'cond_point', name: 'Conditioning point', unit: '', kind: 'choice', options: [{ v: 'best', label: 'The best candidate' }, { v: 'draw', label: 'A draw' }], default: 'draw', explain: { plain: "Which parameter set the other parameters are fixed at when the conditionals are drawn: one draw of the node's posterior, or the best of the windows' own candidates.", formal: "The conditioning point u* of pi_n(u_i | u*_{-i}): the draw of index d chosen below, or the best vector u_n (the candidate of the largest J_n). The grid spans the points it comes from: the node's draws, or the candidates." }, key: 'inference.conditional.point' },
      { id: 'cond_draw', name: 'Draw to condition on', unit: '', kind: 'int', range: [0, 3999999], options: [{ v: -1, label: 'The first' }], none_at: -1, default: -1, step: 1, explain: { plain: "The number of the draw to condition on, when the conditioning point is a draw. Without a number: the first of the draws that the averaged matrix conditions on.", formal: "The index d (0-based, over the S draws of the node's posterior) of u* = u^{(d)}, 0 <= d <= S - 1. None (-1): the first of the conditioning draws of the conditional correlations, which depends on S and on the seed only." }, key: 'inference.conditional.draw' },
      { id: 'cond_n', name: 'Conditioning draws for the matrix', unit: 'draws', kind: 'int', range: [2, 2000], default: 500, step: 1, explain: { plain: "How many draws of the node's posterior the conditional correlations are averaged over: more draws give a steadier average.", formal: "N in rho^{c}_{ij} = (1 / N) sum_{s=1..N} corr(u_i, u_j | u^{(s)}_{-ij}), the conditional correlation in u averaged over N conditioning draws u^{(s)} taken at random (seeded), each once, from the draws of pi_n." }, key: 'inference.conditional.n_draws' },
      { id: 'cond_grid', name: 'Grid of the conditionals', unit: 'points per axis', kind: 'int', range: [16, 200], default: 50, step: 1, explain: { plain: "How many points each conditional curve and picture is computed at: a narrow posterior needs many, and the time grows with their square.", formal: "G, the number of grid points per axis, over the range of the node's draws (at the best candidate: of the windows' candidates) widened by 5 % on each side, both ends included, on which pi_n(u_i | u*_{-i}) (G points) and pi_n(u_i, u_j | u*_{-ij}) (G x G points) are evaluated. A conditional narrower than 0.6 grid steps is not resolved." }, key: 'inference.conditional.grid' },
      { id: 'ppc_n', name: 'Simulated windows', unit: 'windows', kind: 'int', step: 10, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }], default: 100, range: [10, 100], explain: { plain: "How many windows are simulated from posterior draws for the predictive check: more give a surer comparison and take longer on the cluster.", formal: "n simulations x^{(s)} ~ p_{sim}(x | theta^{(s)}), theta^{(s)} ~ q(theta | x_w), s = 1..n, at the reference window w; the band is their 5 %, 50 % and 95 % quantiles per bin and each feature's distribution is taken over them." }, key: 'inference.ppc_draws' },
      { id: 'ppc_alpha', name: 'Tail level of a feature', unit: '', kind: 'float', step: 0.01, options: [{ v: 0.01, label: '0.01' }, { v: 0.05, label: '0.05' }, { v: 0.1, label: '0.10' }], default: 0.05, range: [0.01, 0.2], explain: { plain: "How unusual a feature of the recording must be, compared with the simulations, to be flagged.", formal: "The level alpha of the two-sided empirical tail probability p = min(1, 2 min(1 + #{f(x^{(s)}) <= f(x_w)}, 1 + #{f(x^{(s)}) >= f(x_w)}) / (1 + n)), with f a feature, x_w the recording's window and n the number of simulations; a feature is flagged when p < alpha." }, key: 'inference.ppc.alpha' }],
    // the engine's steps; the check comes before the draws because it is read before them (the engine's order of the two is free: neither needs
    // the other). `cond` needs the draws of the node, whatever its point: the engine asks for them only when the point is a draw
    steps: [
      { id: 'windows', name: 'Windows of the span', short: 'Windows', group: 'win', needs: [], params: ['span_a', 'span_b', 'left_out_here'], route: 'both', ms: 500 },
      { id: 'gate', name: 'Misspecification check', short: 'Misspecification', group: 'eval', needs: ['windows'], params: [], route: 'both', ms: 700 },
      { id: 'draws', name: 'Posterior draws', short: 'Draws', group: 'eval', needs: ['windows'], params: ['n_post', 'seed'], route: 'both', ms: 2000 },
      { id: 'summaries', name: 'Summaries', short: 'Summaries', group: 'eval', needs: ['draws'], params: ['bins'], route: 'both', ms: 800 },
      { id: 'local', name: 'Local calibration', short: 'Local calibration', group: 'eval', needs: ['draws'], params: [], route: 'both', unavailable: function () { return kit.data.localWhy || null; }, ms: 900 },
      { id: 'node', name: 'Node', short: 'Node', group: 'node', needs: ['draws'], params: ['node_exclude_flagged', 'node_candidates'], route: 'both', shows: 'node', line: costLine('node'), ms: 900 },
      { id: 'sample', name: 'Draws of the node', short: 'Draws of the node', group: 'node', needs: ['node'], params: ['node_chains', 'node_warmup', 'node_draws', 'node_whiten', 'seed'], route: 'both', line: costLine('sample'), ms: 2400 },
      { id: 'structure', name: 'Structure of the node\'s posterior', short: 'Structure', group: 'node', needs: ['sample'], params: ['bins'], route: 'both', ms: 800 },
      { id: 'cond', name: 'Conditional distributions', short: 'Conditionals', group: 'node', needs: ['node', 'sample'], params: ['cond_point', 'cond_draw', 'cond_grid'], route: 'both', line: costLine('cond'), ms: 1400 },
      { id: 'ccorr', name: 'Conditional correlations', short: 'Conditional correlations', group: 'node', needs: ['sample'], params: ['cond_n', 'cond_grid', 'seed'], route: 'both', line: costLine('ccorr'), ms: 2200 },
      { id: 'ppc', name: 'Posterior predictive check', short: 'Predictive check', group: 'ppc', needs: ['draws'], params: ['ppc_n', 'ppc_alpha'], route: 'hpc', needsWhat: 'the simulator of recordings, which is not built yet.', unavailable: NOT_YET, ms: 1500 }],
    stepGroups: [{ id: 'win', name: 'Regions and windows', note: 'of this recording', links: [] }, { id: 'eval', name: 'Evaluation', note: 'of this recording', links: [] }, { id: 'node', name: 'Node', note: function () { return 'of ' + nodeTitle(); }, links: [] }, { id: 'ppc', name: 'Predictive check', links: [] }],
    // the two views (SPEC, wave V, block V3): Settings is the kit's Board over these stages
    views: { stages: [
      { id: 'win', name: 'Regions and windows', steps: ['windows'], run: 'Form the windows', check: 'regions', next: 'eval', guide: 'Check the regions and windows, then go on.',
        intro: 'Cuts the recording into windows and keeps those given to the networks. Leaving a subregion out gives the windows that stay other draws of the same posteriors.' },
      { id: 'eval', name: 'Evaluation', steps: ['gate', 'draws', 'summaries', 'local'], check: 'evaluation', next: 'node', guide: 'Read the check before any posterior.',
        intro: 'Checks that the windows look like the simulations, then draws the posterior of each window and summarises it.' },
      { id: 'node', name: 'Node', steps: ['node', 'sample', 'structure', 'cond', 'ccorr'], check: 'structure', next: 'ppc',
        intro: 'Takes a group of windows as recordings of one parameter set and draws their joint posterior, its structure and its conditionals. The group is chosen in its first step.' },
      { id: 'ppc', name: 'Predictive check', steps: ['ppc'], check: 'predictive', next: null,
        intro: 'Simulates recordings from the posterior and compares them with this one. It is not available yet.' }] },
    popovers: [pickPop('pairs', 'Parameters of the pairs'), pickPop('cond', 'Parameters of the conditionals'),
      { id: 'win-detail', title: 'The selected window', width: 340,
        blocks: [{ kind: 'text', text: function (S) { var w = selWin(S); if (!S.results.summaries) return 'no results yet'; if (w === null) return 'the first window'; var q = winOf(S, w), G = S.results.gate, g = G && full(G.win) ? G.win.filter(function (x) { return x.w === w; })[0] : null;
            if (!q) return 'this window is not in the recording'; return 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + ', ' + FMT.num(q.t0, 2) + ' s' + (g ? ', gate p ' + FMT.num(g.p, 3) + (g.flag ? ' (flagged)' : '') : ''); } },
          { kind: 'canvas', selects: false, height: function (S, w) { return Math.round(w * 0.55); }, draw: function (ctx, r, S, Dr) { var why = S.results.summaries ? lack('window1', S) : null; return why ? sayWhy(ctx, r, S, Dr, why) : S.results.summaries ? drawWindow1(ctx, r, S, Dr) : drawTrace(ctx, r, S, Dr); } }] }],
    presets: [
      { id: 'verdict', title: 'Overview', arrangement: 'side2-two', slots: { s1: 'misspec', s2: 'window1', s3: 'marginals', s4: 'windows' } },
      { id: 'regions', title: 'Regions and windows', arrangement: 'side-main', slots: { s1: 'subs', s2: 'strip' } },
      { id: 'evaluation', title: 'Evaluation', arrangement: 'side2-two', slots: { s1: 'misspec', s2: 'local', s3: 'windows', s4: 'window1' }, sizes: { g0: [0.56, 0.44] } },
      { id: 'structure', title: 'Structure', arrangement: 'side-two', slots: { s1: 'corr', s2: 'pairs', s3: 'sloppy' }, sizes: { g1: [0.6, 0.4] } },
      { id: 'conditional', title: 'Conditionals', min: 1, arrangement: 'side-main', slots: { s1: 'ccorr', s2: 'cond' } },
      { id: 'predictive', title: 'Predictive check', arrangement: 'main-strip', slots: { s1: 'ppc', s2: 'windows' } },
      { id: 'ensemble', title: 'Ensemble and calibration', min: 2, arrangement: 'two-columns', slots: { s1: 'members', s2: 'local' } }],
    time: { T: function (S) { return lengthOf(S) || 0; }, unit: 's', def: function (S) { return [0, lengthOf(S) || 0]; }, minLen: kit.data.window_s || 0, play: false,
      activity: function (S) { var R = recording(S); return R && full(R.activity) ? R.activity : null; },
      kinds: { window: { color: function (C) { return C.role.window; } }, flagged: { color: function (C) { return C.role.flagged; } } },
      marks: function (S) { var g = S.results.gate, fl = {}, R = recording(S); if (!R) return []; if (g && full(g.win)) g.win.forEach(function (q) { if (q.flag) fl[q.w] = true; });
        return R.win.map(function (q) { var w = q.w; return { id: 'w' + w, t0: q.t0, t1: q.t0 + R.tw, kind: fl[w] ? 'flagged' : 'window', name: 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + (fl[w] ? ', flagged by the gate' : '') }; }); } },
    // the problems: the engine's when the host gives them (sbitool/posteriors.py `problems`), each with its why and its fixes; and
    // what only the page can see. A fix that needs the recording's length is there once the length is known
    problems: function (S, found) { var Pv = S.params, END = lengthOf(S), R = recording(S), tw = R ? R.tw : kit.data.window_s, out = [], list = (found || []).slice();
      // @illustrative
      list = problemsHere(S);
      // @end
      list.forEach(function (q) { var f = FIXES[q.name], more = f ? f(q, Pv, END, tw, S.subject, S) : {}; out.push(Object.assign({}, q, { why: more.why || q.why || '', fixes: (more.fixes || []).concat(q.fixes || []) })); });
      return out; },
    railPages: [{ kind: 'model', rows: function (S) { var G = kit.data.gate || {}, R = recording(S), file = S.subject, known = function (v) { return v === null || v === undefined ? 'not known here' : String(v); };
      // @illustrative
      file = kit.data.subject + '.h5';
      // @end
      var cd = (kit.project && kit.project.model && kit.project.model.card) || { rows: [], networks: [] };   // U4: the model card is the kit's
      return [{ head: true, k: cd.title || 'The model' }].concat(cd.rows.map(function (r) { return { k: r[0], v: r[1] }; })).concat([{ head: true, k: 'The ensemble' }]).concat((cd.networks || []).map(function (n) { return { k: n.name, v: 'gate weight ' + FMT.num(n.gate, 2) }; })).concat([
      { k: 'batch rows', v: num(kit.data.batch_rows) ? kit.data.batch_rows + ' windows: the model\u2019s own value, not a setting (another split of the windows would change the draws, not the distribution they come from)' : known(null) },
      { head: true, k: 'The gate' }, { k: 'alpha', v: known(G.alpha) }, { k: 'null rows', v: known(G.n_null) }, { k: 'rank rows', v: known(G.n_rank) }, { k: 'size band level', v: known(G.level) },
      { head: true, k: 'The recording' }, { k: 'file', v: known(file) }, { k: 'duration', v: num(lengthOf(S)) ? FMT.num(lengthOf(S), 2) + ' s' : known(null) }, { k: 'windows', v: R ? R.win.length + ' (' + subsOf(R.win).length + ' subregions x ' + R.win.length / subsOf(R.win).length + ', ' + FMT.num(R.tw, 2) + ' s each)' : known(null) }]); } }],
    cards: [
      { id: 'node', title: 'Node', explain: { plain: 'The groups of windows whose posterior is asked for: windows, regions, wells, batches or a level of your own, one or several of a level. The panels of the group \u201cNode\u201d show the parameter set that all the windows of a node share, for one node or as the average over those chosen: the mean of the nodes\u2019 own results, each node counting the same. It is not the posterior of all their windows together, which takes one parameter set for all of them and is the node of the level above, nor the correlation of their draws pooled, which also holds the differences between the nodes.',
          formal: 'The node n is the set of windows I_{n}; its posterior is the product pi_{n}(u) = (1 / Z) prod_{i in I_{n}} q(u | x_{i}), u the parameters in the unit box, x_{i} window i, q the ensemble\u2019s density, Z the constant that makes it integrate to 1. The average of a result s_{k} (a density, a matrix, a number) over the K nodes chosen: s_{mean} = (1 / K) sum_{k} s_{k}, s_{k} the result of node k, K the number of nodes; its spread is the least and the greatest s_{k}, and for a cell of a matrix the standard deviation with K \u2212 1.' },
        rows: function (S) { if (!levelNow()) return [{ name: 'Node', text: (host().refused || {}).line || 'not known here' }]; var specs = windowSpecs(S), now = chosenSpecs(), same = specs.length === now.length && specs.every(function (q) { return now.indexOf(q) >= 0; });
          return [levelRow(S), nodesRow(S), { buttons: [{ id: 'window', label: specs.length > 1 ? 'Use the selected windows' : 'Use the selected window', title: specs.length ? 'The nodes become the windows selected in the pictures' : 'Select a window first, in Results: in \u201cWindows along the recording\u201d or on the time navigator', dis: function () { return !specs.length || same; }, do: function () { choose(specs); } }] }, { name: 'Windows', text: usedText(S) }]
            .concat(S.phase === 'results' && now.length > 1 ? [{ more: 'marginals.show' }] : [])
            .concat(host().refused ? [{ name: 'Refused', text: host().refused.line }] : []); } }],
    probe: { electrodes: function () { return kit.data.probe || { rows: 1, cols: 1, list: [] }; }, title: 'Electrodes',
      regions: function (S) { return subs(S).map(function (q) { return { members: q.members, name: 'S' + (q.index + 1) }; }); },
      status: function (S) { return electrodeStates(S); }, kinds: STATES, panels: [] },
    panels: [
      // -------------------------------------------------------------- the subregions on the probe, each in its state (the record `windows`)
      { id: 'subs', title: 'Subregions', shape: 'free', step: 'windows', params: ['left_out_here'],
        tools: [{ id: 'regions', icon: 'regions', label: 'Regions', opens: 'regions' }, LEAVE_OUT, PUT_BACK],
        count: function (S) { return pickedText(S); },   // the states are counted in the legend
        // a click selects the subregion of the electrode under the pointer (Shift adds, Alt removes, beside the subregions clears)
        selects: true, click: function (id, k, e) { var j = subs(k.state()).filter(function (q) { return q.members.indexOf(+String(id).slice(1)) >= 0; })[0]; pick(k, j, e); },
        legend: function (S) { return ['fed', 'left_out', 'discarded'].map(function (v) { return { name: inState(S, v).length + ' ' + STATES[v].name, color: S.C[STATES[v].color], form: 'line', n: inState(S, v).length }; }).filter(function (q) { return q.n; }).concat(S.results.windows.excluded.length ? [{ name: S.results.windows.excluded.length + ' ' + (S.results.windows.excluded.length === 1 ? 'electrode' : 'electrodes') + ' excluded', color: S.C[STATES.excluded.color], form: 'line' }] : []); },
        draw: function (ctx, r, S) { var hits = kit.probe().draw(ctx, r, S); (ctx.kitAxes = ctx.kitAxes || []).push({ x: { name: 'column of the probe', unit: '', ticks: [], line: false }, y: { name: 'row of the probe', unit: '', ticks: [], line: false } }); return hits; },
        info: { result: function (S) { var W = S.results.windows, names = function (v) { return inState(S, v).map(subName).join(', '); };
            return inState(S, 'fed').length + ' of ' + subs(S).length + ' subregions are fed: ' + (names('fed') || 'none') + '.' + (names('left_out') ? ' Left out of the posterior: ' + names('left_out') + '.' : '') + (names('discarded') ? ' Discarded in Processing: ' + names('discarded') + '.' : '') + ' Excluded electrodes: ' + (W.excluded.length ? W.excluded.join(', ') : 'none') + '.'; },
          what: { plain: 'The subregions of the probe, each dot in its subregion\u2019s colour. The outline says whether its windows are given to the networks. A subregion left out here is left out of the posterior only; Processing and Embeddings keep it. One discarded in Processing, and an excluded electrode, are changed there.',
            formal: 'The partition of the electrodes into C subregions, those excluded, E_{r}, left out of it. Subregion j, with the centre c_{j}, is fed iff c_{j} is in neither D_{r} (discarded in Processing) nor L_{r} (left out here). The removal comes after the partition: the others keep their members and their numbers.' },
          read: ['Click an electrode to select its subregion, then leave it out or put it back.', 'Leave out a subregion whose activity the simulator does not describe. The windows that stay keep their posteriors; their draws are made anew.'],
          estimator: 'the partition of the extractor, the removal on its windows', code: 'sbitool/posteriors.py, step windows; sbitool/windows.py subregions, kept_subregions', keys: 'step windows: subregions (index, center, members, state, n_windows), excluded, partition_of', sources: [{ tag: 'docs', text: 'specs/SPEC.md, block E2.' }] } },
      // -------------------------------------------------------------- the windows fed, on a time strip per subregion
      { id: 'strip', title: 'Windows fed', shape: 'wide', step: 'windows', nav: 'compact', params: ['span_a', 'span_b', 'left_out_here'],
        tools: [Object.assign({}, LEAVE_OUT), Object.assign({}, PUT_BACK), SPAN_HERE],
        count: function (S) { var W = S.results.windows; return W && full(W.win) && num(W.nSpan) ? W.win.length + ' of ' + W.nSpan + ' windows' : null; },
        selects: true, click: function (id, k, e) { pick(k, /^r\d+$/.test(String(id)) ? subs(k.state())[+String(id).slice(1) - 1] : null, e); },
        legend: function (S) { return [{ name: 'windows fed', color: S.C.role.window, form: 'band' }, { name: 'limits of the span', color: S.C.accent, form: 'line' }]; },
        draw: function (ctx, r, S, Dr) { return drawStrip(ctx, r, S, Dr); },
        info: { result: function (S) { var W = S.results.windows; return W.win.length + ' windows of ' + FMT.num(W.tw, 2) + ' s are fed, of the ' + W.nSpan + ' whole in the span from ' + FMT.num(W.span[0], 2) + ' to ' + FMT.num(W.span[1], 2) + ' s' + (W.clipped === true ? ' (the end asked lies beyond the recording\u2019s)' : '') + '.'; },
          what: { plain: 'One strip for each subregion: its IFR, and as bands the windows given to the networks. A window is fed when it lies whole between the two limits of the span and its subregion is fed. A strip without bands gives nothing to the posterior. Whether a window is unlike the simulations is known only after the misspecification check: that choice is made at the node.',
            formal: 'A window (j, k) is the slice [k T_{w}, (k + 1) T_{w}] of the IFR of subregion j, W bins long. It is fed iff t_{a} <= k T_{w} and (k + 1) T_{w} <= t_{b}, [t_{a}, t_{b}] the span, and subregion j is fed. All strips have one scale, from 0 to the largest value of the recording.' },
          read: ['The bands should cover the stretch you want the posterior to describe.', 'Drag the navigator to a stretch and make it the span with the button under the picture.'],
          estimator: 'none: the windows are cut, not computed', code: 'sbitool/posteriors.py, step windows; sbitool/windows.py cut', keys: 'step windows: trace, subregion, window_idx, t_start_s; n, n_span, span_s, per_subregion', sources: [{ tag: 'docs', text: 'specs/SPEC.md, block E2.' }] } },
      // -------------------------------------------------------------- the misspecification check
      { id: 'misspec', title: 'Misspecification check', shape: 'free', step: 'gate', params: [],
        status: function (S) { var G = S.results.gate; if (!G) return null; var of = G.nFlag + ' of ' + G.n + ' windows', pc = FMT.num(100 * G.share, 1) + ' %', band = bandText(G);
          return !band ? { kind: 'ok', reason: of + ' flagged (' + pc + '). ' + NO_BAND } : G.verdict === 'above' ? { kind: 'flag', reason: 'Flagged: ' + of + ' (' + pc + ') lie beyond the null, above the ' + band + ' a calibrated gate flags. Every posterior panel carries the mark.' }
            : { kind: 'ok', reason: of + ' flagged (' + pc + '), ' + (G.verdict === 'below' ? 'below' : 'within') + ' the ' + band + ' a calibrated gate flags.' }; },
        legend: function (S) { return [{ name: 'simulated windows (the null)', color: S.C.role.simulations, form: 'band' }, { name: 'this recording\u2019s windows', color: S.C.role.chosen, form: 'dot' }, { name: 'flagged', color: S.C.role.flagged, form: 'dot' }].concat(bandText(S.results.gate) ? [{ name: 'a calibrated gate\u2019s share', color: S.C.accent2, form: 'band' }] : []); },
        draw: function (ctx, r, S, Dr) { var G = S.results.gate, C = S.C, hits = [], bins = 20, cnt = new Array(bins).fill(0);
          G.nullT.forEach(function (t) { cnt[Math.min(bins - 1, Math.floor(t * bins))]++; });
          var shareH = Math.min(96, r.h * 0.3), p1 = Dr.plot({ x: r.x, y: r.y, w: r.w, h: r.h - shareH }, { top: 22, bottom: 46 }), ymax = Math.max.apply(null, cnt) * 1.1;
          var A = Dr.axes(ctx, p1, { x: { lo: 0, hi: 1, name: 'gate statistic T', unit: '' }, y: { lo: 0, hi: ymax, name: 'simulated windows per bin', unit: 'count' } }, S);
          ctx.save(); ctx.fillStyle = C.sim(0.75); cnt.forEach(function (c, i) { var x0 = A.sx(i / bins), x1 = A.sx((i + 1) / bins), y = A.sy(c); ctx.fillRect(x0 + 0.5, y, x1 - x0 - 1, p1.y + p1.h - y); }); ctx.restore();
          if (num(G.tCrit)) { ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(A.sx(G.tCrit), p1.y); ctx.lineTo(A.sx(G.tCrit), p1.y + p1.h); ctx.stroke(); ctx.restore();
            text(ctx, 'p < ' + G.alpha, A.sx(G.tCrit) - 4, p1.y + 8, { font: Dr.font(S, 10), col: C.ink, align: 'right' }); }
          var yr = p1.y + p1.h - 9; G.win.forEach(function (q) { var x = A.sx(q.T); ctx.save(); ctx.fillStyle = q.flag ? Dr.flagged(S) : C.role.chosen; ctx.beginPath(); ctx.arc(x, yr, 2.6, 0, 6.2832); ctx.fill(); ctx.restore();
            hits.push({ x0: x - 4, x1: x + 4, y0: yr - 16, y1: yr + 4, id: 'w' + q.w, text: 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + ': T ' + FMT.num(q.T, 3) + ', p ' + FMT.num(q.p, 3) + (q.flag ? ': flagged, p below ' + G.alpha : '') }); });
          // the share flagged against the size band of a calibrated gate
          var Z = bandText(G) ? G.size : null, smax = Math.min(100, Math.max(20, Math.ceil((Math.max(G.share, Z ? Z.hi : 0) * 100 + 5) / 10) * 10)), p2 = { x: p1.x, y: r.y + r.h - shareH + 26, w: p1.w, h: 16 };
          var A2 = Dr.axes(ctx, p2, { x: { lo: 0, hi: smax, name: 'share of windows flagged', unit: '%' } }, S);
          ctx.save(); if (Z) { ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.35; ctx.fillRect(A2.sx(100 * Z.lo), p2.y, A2.sx(100 * Z.hi) - A2.sx(100 * Z.lo), p2.h); ctx.globalAlpha = 1; }
          ctx.fillStyle = G.verdict === 'above' ? Dr.flagged(S) : C.role.chosen; ctx.beginPath(); ctx.arc(A2.sx(100 * G.share), p2.y + p2.h / 2, 4, 0, 6.2832); ctx.fill(); ctx.restore();
          hits.push({ x0: A2.sx(100 * G.share) - 6, x1: A2.sx(100 * G.share) + 6, y0: p2.y - 12, y1: p2.y + p2.h, id: 'share', text: G.nFlag + ' of ' + G.n + ' windows flagged (' + FMT.num(100 * G.share, 1) + ' %)' + (Z ? '; a calibrated gate: ' + bandText(G) : '') });
          return hits; },
        info: { result: function (S) { var G = S.results.gate, band = bandText(G);
            return !band ? G.nFlag + ' of ' + G.n + ' windows (' + FMT.num(100 * G.share, 1) + ' %) lie beyond the null. ' + NO_BAND : G.verdict === 'above' ? 'Flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + FMT.num(100 * G.share, 1) + ' %) lie beyond the null, above the ' + band + ' that a calibrated gate flags on simulated windows. The simulator may not produce these data: read every posterior with caution.'
              : 'Not flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + FMT.num(100 * G.share, 1) + ' %) lie beyond the null, ' + (G.verdict === 'below' ? 'below' : 'within') + ' the ' + band + ' that a calibrated gate flags on simulated windows.'; },
          what: { plain: 'Before reading a posterior, check that the recording looks like what the simulator produces. Each window gets a statistic T that measures how far its embedding lies from the simulated ones; the bars show T for simulated windows, where nothing is wrong by construction. A window whose T lies beyond almost all of them is flagged.',
            formal: 'T(x) = (1/M) sum_{m} r_{m}(x), r_{m} the rank of the member-m kernel statistic among N_{rank} reference rows; p(x) = (1 + #{T_{null} >= T(x)}) / (1 + N_{null}); flagged when p < alpha. The share flagged is read against the size band: Beta(k, N_{null} + 1 - k), k = ceil(alpha (N_{null} + 1)) - 1, its central interval at the band\u2019s level.' },
          read: ['A good result: a few windows flagged by chance, their share inside the band (a calibrated gate flags about alpha of simulated windows).', 'A share above the band means the recording, or a stretch of it, is unlike every simulation: the posteriors there can be silently wrong. The flagged windows are marked in the windows panel and on the time navigator.',
            'A pass does not prove the model right: it says only that the embedding sees nothing unusual. A share below the band is not a problem.'],
          estimator: 'the gate of the tool\u2019s inference (kernel two-sample statistic per member, ranked, averaged over the members)', code: 'hpc/pipeline/evaluation/ev_gate.py gate; ev_rec_metrics.py gate_size; sbitool/posteriors.py, step gate', keys: 'step gate: gate_T, gate_p, gate_flag, T_null; T_crit, alpha, size_lo, size_hi, n_flagged, share_flagged, verdict',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.4 "Checking for model misspecification" (out-of-distribution detection in the embedding\u2019s space).' }, { tag: 'kb', text: 'Schmitt et al., sec. 3.4, Fig. 8a.' }, { tag: 'docs', text: 'The pipeline\u2019s gate (npe_misspec.py) and its size band (ev_rec_metrics.py, R9 and R10).' }] } },
      // -------------------------------------------------------------- the marginals
      { id: 'marginals', title: 'Marginals', shape: 'free', step: 'structure', params: ['bins'], selects: true,
        contentHeight: function (S, w) { return w >= 560 ? 0 : 20 + 36 + P * 12; },   // the split view (rows and the focus) keeps its box; the rows alone scroll below 12 px a row
        count: function (S) { var n = MOD.filter(function (m) { return S.sel[m.id]; }).length; return head(S, n ? n + ' selected' : null); },
        more: [SHOW, EACH, { id: 'of', name: 'Shown', options: [{ v: 'node', label: 'Posterior of the node' }, { v: 'mix', label: 'Mixture over the windows' }], default: 'node' }, { id: 'order', name: 'Order', options: [{ v: 'contr', label: 'By contraction' }, { v: 'model', label: 'As the model lists them' }], default: 'contr' }, COORD],
        status: function (S) { return markNode(S, st(S)); },
        draw: function (ctx, r, S, Dr) { var R = st(S), Q = shownMarg(S), mix = isMix(S), C = S.C, hits = [], ord = S.view.order === 'model' ? R.order.slice().sort(function (a, b) { return a - b; }) : R.order;
          var split = r.w >= 560, ow = split ? Math.round(r.w * 0.52) : r.w, top = 20, bottom = 36, avail = r.h - top - bottom, rh = Math.min(22, avail / P), labW = 84, numW = 40;
          var p = { x: r.x + labW, y: r.y + top, w: ow - labW - numW - 8, h: rh * P };
          var A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } }, S);
          if (!mix) text(ctx, 'contraction', r.x + ow - 4, r.y + 13, { font: Dr.font(S, 10), col: C.muted, align: 'right' });
          var focus = MOD.map(function (m, j) { return S.sel[m.id] ? j : -1; }).filter(function (j) { return j >= 0; }), fj = focus.length ? focus[focus.length - 1] : R.order[0];
          ord.forEach(function (j, i) { var y = r.y + top + i * rh, h = Q.hist[j], hm = Math.max.apply(null, Q.hi ? Q.hi[j] : h) || 1, bw = p.w / h.length, mid = y + rh / 2, on = !!S.sel[MOD[j].id];
            if (on) { ctx.fillStyle = C.role.selection; ctx.globalAlpha = 0.18; ctx.fillRect(r.x, y, ow, rh); ctx.globalAlpha = 1; }
            if (rh >= 9) text(ctx, S.pname(j), r.x + 4, mid, { font: Dr.font(S, Math.min(10.5, rh - 1)), col: C.ink });
            if (Q.lo) { var up = function (v) { return y + rh - 1 - v / hm * (rh - 3); }; ctx.save(); envelope(ctx, C, h.length, function (k) { return p.x + k * bw; }, function (k) { return up(Q.lo[j][k]); }, function (k) { return up(Q.hi[j][k]); }); if (each(S)) eachNode(S, function (v) { return isMix(S) ? v.mix.hist[j] : v.hist[j]; }, ctx, C, function (k) { return p.x + k * bw; }, up); ctx.restore(); }
            ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.35; h.forEach(function (c, k) { var hh = c / hm * (rh - 3); if (hh > 0) ctx.fillRect(p.x + k * bw, y + rh - 1 - hh, bw, hh); }); ctx.globalAlpha = 1;
            ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(A.sx(Q.q05[j]), y + rh - 2); ctx.lineTo(A.sx(Q.q95[j]), y + rh - 2); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(A.sx(Q.q50[j]), y + 2); ctx.lineTo(A.sx(Q.q50[j]), y + rh - 1); ctx.stroke(); ctx.restore();
            if (rh >= 9 && !mix) text(ctx, FMT.num(R.S.contraction[j], 2), r.x + ow - 4, mid, { font: Dr.mono(Math.min(10, rh - 1)), col: C.ink, align: 'right' });
            hits.push({ x0: r.x, x1: r.x + ow, y0: y, y1: y + rh, id: MOD[j].id, text: R.avg && !mix ? S.pname(j) + ', mean of the ' + R.nodes.length + ' medians ' + ofNodes(S, R, 'q50', j) + '; of the 90 % intervals\u2019 ends ' + ofNodes(S, R, 'q05', j) + ' and ' + ofNodes(S, R, 'q95', j) + '; of the contractions ' + span3(FMT.num(R.S.contraction[j], 2), FMT.num(R.S_lo.contraction[j], 2), FMT.num(R.S_hi.contraction[j], 2)) + ' (click to select)' : S.pname(j) + ': median ' + valStr(S, j, Q.q50[j]) + ', 90 % interval ' + valStr(S, j, Q.q05[j]) + ' to ' + valStr(S, j, Q.q95[j]) + (mix ? '' : ', contraction ' + FMT.num(R.S.contraction[j], 2)) + ' (click to select)' }); });
          if (!split) return hits;
          // the focus: the last parameter selected (else the most constrained): its density over the prior's range, the prior, the median, the 90 % interval
          var hist = Q.hist[fj], pf = Dr.plot({ x: r.x + ow + 4, y: r.y, w: r.w - ow - 4, h: r.h }, { top: 26, bottom: 36, left: 50 }), dmax = Math.max(1.3, Math.max.apply(null, Q.hi ? Q.hi[fj] : hist)) * 1.08;
          var Af = Dr.axes(ctx, pf, { x: axisOf(S, fj, 0, 1, Dr, S.pname(fj) + (R.avg ? ' (mean of ' + R.nodes.length + (mix ? ' mixtures)' : ' densities)') : mix ? ' (the windows\u2019 draws, pooled)' : ' (n = ' + R.nDraws + ' draws)')), y: { lo: 0, hi: dmax, name: 'density', unit: 'per prior range' } }, S);
          ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.14; ctx.fillRect(Af.sx(Q.q05[fj]), pf.y, Af.sx(Q.q95[fj]) - Af.sx(Q.q05[fj]), pf.h); ctx.globalAlpha = 0.75;
          var bw2 = pf.w / hist.length; if (Q.lo) { ctx.globalAlpha = 1; envelope(ctx, C, hist.length, function (k) { return pf.x + k * bw2; }, function (k) { return Af.sy(Q.lo[fj][k]); }, function (k) { return Af.sy(Q.hi[fj][k]); }); if (each(S)) eachNode(S, function (v) { return mix ? v.mix.hist[fj] : v.hist[fj]; }, ctx, C, function (k) { return pf.x + k * bw2; }, Af.sy); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.6; }
          hist.forEach(function (v, k) { var y = Af.sy(v); if (v > 0) ctx.fillRect(pf.x + k * bw2 + 0.5, y, bw2 - 1, pf.y + pf.h - y); }); ctx.globalAlpha = 1;
          ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(pf.x, Af.sy(1)); ctx.lineTo(pf.x + pf.w, Af.sy(1)); ctx.stroke();
          ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(Af.sx(Q.q50[fj]), pf.y); ctx.lineTo(Af.sx(Q.q50[fj]), pf.y + pf.h); ctx.stroke(); ctx.restore();
          text(ctx, 'prior', pf.x + pf.w - 2, Af.sy(1) - 7, { font: Dr.font(S, 10), col: C.muted, align: 'right' });
          return hits; },
        legend: function (S) { return [{ name: isMix(S) ? 'mixture over the windows' : isAvg(S) ? 'mean density' : 'posterior of ' + titleOf(st(S)), color: S.C.accent, form: 'band' }].concat(isAvg(S) ? [NODES_BAND(S)] : [], [{ name: isAvg(S) ? 'means of the intervals and medians' : '90 % interval and median', color: S.C.ink, form: 'line' }, { name: 'prior', color: S.C.muted, form: 'line' }], avgMark(S, st(S))); },
        info: { result: function (S) { if (isAvg(S)) return avgMarginals(S);
            var R = st(S), Q = shownMarg(S), narrow = R.order.filter(function (q) { return Q.q95[q] - Q.q05[q] < 0.25; }), loose = R.order.filter(function (q) { return R.S.contraction[q] < 0.4; });
            if (isMix(S)) return 'The mixture over the windows of ' + titleOf(R) + ': ' + narrow.length + ' of ' + P + ' parameters have a 90 % interval narrower than a quarter of the prior\u2019s range. This is where the windows put their mass one by one, not the posterior of the node.';
            return 'Of ' + titleOf(R) + ': ' + narrow.length + ' of ' + P + ' parameters have a 90 % interval narrower than a quarter of the prior\u2019s range' + (loose.length ? '; ' + loose.map(function (q) { return S.pname(q); }).join(', ') + (loose.length === 1 ? ' stays' : ' stay') + ' close to the prior (contraction below 0.4).' : '; none stays close to the prior.'); },
          what: { plain: 'For each parameter, where the posterior of the node puts it within the range the prior allowed: a narrow histogram means the node\u2019s windows together fix the parameter, a flat one that they leave it free. The node (a window, a region, a well, a level of your own) is chosen in its step, in Settings. Rows are ordered by contraction; click rows to select parameters (the pairs and the conditionals can show the selection). The right side shows the last selected parameter in its own units. The view options also show the mixture over the windows, for comparison.' + AVG_PLAIN + HERE.node,
            formal: 'The posterior of the node n: pi_{n}(u) = (1 / Z) prod_{i in I_{n}} q(u | x_{i}), I_{n} the node\u2019s windows, x_{i} window i, q(u | x) = (1 / M) sum_{m} q_{m}(u | x) the ensemble\u2019s density, u the parameters in the unit box, Z the constant that makes it integrate to 1; from its S draws the median and the 90 % interval [q_{0.05}, q_{0.95}]; contraction c_{k} = 1 - Var_{pi_{n}}[u_{k}] / Var_{prior}[u_{k}], Var_{prior} = 1/12. The mixture over the windows: (1 / |I_{n}|) sum_{i in I_{n}} q(u | x_{i}).' + AVG_FORMAL },
          read: ['A contraction near 1: the data fix the parameter; near 0: the posterior is as wide as the prior.', 'A broad marginal does not mean the parameter is unimportant: it may be tuned together with others (see the pairs and the conditionals).', 'The product takes the windows as independent recordings of ONE parameter set, so it narrows as windows are added; the mixture does not narrow, and shows how far the windows agree. Windows that disagree make a product that no single window supports.'],
          estimator: 'quantiles of the draws (numpy.quantile, linear); contraction from their variance (ddof 1)', code: 'sbitool/poststruct.py quantiles, marginals; sbitool/posteriors.py, step structure', keys: 'step structure: counts, q05, q50, q95, contraction; mix_counts, mix_q05, mix_q50, mix_q95',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.5, Fig. 10g (marginals ordered by their spread relative to the prior).' }, { tag: 'docs', text: 'The product over the windows of a node (decision D-305); the pipeline\u2019s contraction (R3) and its mixture over the well\u2019s windows (R4).' }] } },
      // -------------------------------------------------------------- the pairs
      { id: 'pairs', title: 'Pairs', shape: 'free', step: 'structure', more: PICK.concat([COORD]),
        tools: [{ id: 'pick', icon: 'list', label: 'Parameters: choose those shown', opens: 'pick-pairs' }],
        count: function (S) { return head(S, ranked(S) ? chosen(S).length + ' parameters' : null); },
        legend: function (S) { return avgMark(S, st(S)); },
        status: function (S) { return markNode(S, st(S)); },
        click: function (id, k) { if (/^cell:/.test(id)) k.hover(id); },
        draw: function (ctx, r, S, Dr) { var R = st(S), Sm = R, C = S.C, js = chosen(S), k = js.length, g = gridGeo(r, k, true), hits = [], hmax = R.avg ? 0 : 1, i, j;
          if (k < 2) { text(ctx, 'Choose two parameters or more', r.x + r.w / 2, r.y + r.h / 2, { font: Dr.font(S, 11), col: S.C.muted, align: 'center' }); return []; }
          js.forEach(function (a, ia) { js.forEach(function (b, ib) { if (ib >= ia) return; Sm.h2(a, b).forEach(function (row) { row.forEach(function (v) { if (v > hmax) hmax = v; }); }); }); });
          for (i = 0; i < k; i++) for (j = 0; j < k; j++) { var a = js[i], b = js[j], x = g.L + j * g.cell, y = g.T + i * g.cell, s = g.cell - g.gap;
            if (i === j) { var hs = Sm.hist[a], hm = Math.max.apply(null, hs) || 1, lo = Sm.lim[a][0], hi = Sm.lim[a][1], nb = hs.length; ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.7;
              for (var q = 0; q < nb; q++) { var u0 = q / nb, u1 = (q + 1) / nb; if (u1 < lo || u0 > hi) continue; var xa = x + Math.max(0, (u0 - lo) / (hi - lo)) * s, xb = x + Math.min(1, (u1 - lo) / (hi - lo)) * s, hh = hs[q] / hm * (s - 2); ctx.fillRect(xa, y + s - hh, Math.max(0.5, xb - xa), hh); }
              ctx.restore(); }
            else if (i > j) { var H = Sm.h2(b, a), nb2 = H.length, cw = s / nb2;   // x: parameter b (column), y: parameter a (row): H[m][n], b's bin m first
              for (var m = 0; m < nb2; m++) for (var n = 0; n < nb2; n++) { var v = H[m][n]; if (v < hmax * 0.02) continue; ctx.fillStyle = C.seq(v / hmax); ctx.fillRect(x + m * cw, y + s - (n + 1) * cw, Math.ceil(cw), Math.ceil(cw)); } }
            else { var rr = R.r[a][b]; ctx.fillStyle = C.div((rr + 1) / 2); ctx.fillRect(x, y, s, s);
              if (g.cell >= 30) text(ctx, (rr < 0 ? '\u2212' : '') + FMT.num(Math.abs(rr), 2), x + s / 2, y + s / 2, { font: Dr.mono(Math.min(11, g.cell / 3.2)), col: Math.abs(rr) > 0.6 ? C.ground : C.ink, align: 'center' }); }
            ctx.save(); ctx.strokeStyle = C.hair; ctx.strokeRect(x + 0.5, y + 0.5, s - 1, s - 1); ctx.restore();
            hits.push({ x0: x, x1: x + s, y0: y, y1: y + s, id: 'cell:' + a + ',' + b, text: i === j ? S.pname(a) + ': ' + valStr(S, a, Sm.lim[a][0]) + ' to ' + valStr(S, a, Sm.lim[a][1]) : S.pname(b) + ' (across) and ' + S.pname(a) + ' (up): ' + rText(R, a, b) + (i > j ? ' (click to enlarge)' : '') }); }
          gridNames(ctx, g, js, S, Dr);
          var bx = g.L + k * g.cell + 16; if (bx + 50 < r.x + r.w && !(typeof S.hov === 'string' && /^cell:\d+,\d+$/.test(S.hov) && S.hov.split(':')[1].split(',')[0] !== S.hov.split(',')[1])) { colorBar(ctx, bx, g.T + 18, Math.min(110, k * g.cell * 0.45), S, Dr, 0, hmax, C.seq, R.avg ? 'mean density' : 'draws per cell'); colorBar(ctx, bx, g.T + 40 + Math.min(110, k * g.cell * 0.45) + 18, Math.min(90, k * g.cell * 0.35), S, Dr, -1, 1, function (t) { return C.div(t); }, 'correlation r'); }
          var hv = typeof S.hov === 'string' && /^cell:/.test(S.hov) ? S.hov.slice(5).split(',').map(Number) : null;
          if (hv && hv[0] !== hv[1] && js.indexOf(hv[0]) >= 0 && js.indexOf(hv[1]) >= 0) { var A0 = hv[1], B0 = hv[0], H2 = Sm.h2(A0, B0);
            inset(ctx, r, S, Dr, A0, B0, { lim: Sm.lim, draw: function (c2, p, Ax) { var nb3 = H2.length, mx = R.avg ? 0 : 1; H2.forEach(function (row) { row.forEach(function (v) { if (v > mx) mx = v; }); });
              for (var m2 = 0; m2 < nb3; m2++) for (var n2 = 0; n2 < nb3; n2++) { var v2 = H2[m2][n2]; if (v2 < mx * 0.02) continue; c2.fillStyle = C.seq(v2 / mx);
                var ux0 = Sm.lim[A0][0] + (Sm.lim[A0][1] - Sm.lim[A0][0]) * m2 / nb3, ux1 = Sm.lim[A0][0] + (Sm.lim[A0][1] - Sm.lim[A0][0]) * (m2 + 1) / nb3, uy0 = Sm.lim[B0][0] + (Sm.lim[B0][1] - Sm.lim[B0][0]) * n2 / nb3, uy1 = Sm.lim[B0][0] + (Sm.lim[B0][1] - Sm.lim[B0][0]) * (n2 + 1) / nb3;
                c2.fillRect(Ax.sx(ux0), Ax.sy(uy1), Ax.sx(ux1) - Ax.sx(ux0) + 0.5, Ax.sy(uy0) - Ax.sy(uy1) + 0.5); } } }, S.pname(A0) + ' and ' + S.pname(B0) + ': ' + (R.avg ? 'mean r = ' : 'r = ') + FMT.num(R.r[A0][B0], 2)); }
          return hits; },
        info: { result: function (S) { var R = st(S), js = chosen(S), best = null; if (js.length < 2) return js.length + ' parameter chosen: choose two or more.'; js.forEach(function (a, i) { js.forEach(function (b, k) { if (k <= i) return; var v = R.r[a][b]; if (!best || Math.abs(v) > Math.abs(best.v)) best = { a: a, b: b, v: v }; }); });
            return js.length + ' parameters of ' + titleOf(R) + ' shown. ' + (R.avg ? 'The strongest mean correlation: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ', ' + rText(R, best.a, best.b) + '.' : Math.abs(best.v) >= 0.5 ? 'The strongest pair: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ', r = ' + FMT.num(best.v, 2) + (best.v < 0 ? ': they compensate each other.' : ': they move together.') : 'No strong pair among them: |r| at most ' + FMT.num(Math.abs(best.v), 2) + '.'); },
          what: { plain: 'Every pair of the chosen parameters: below the diagonal the 2-D marginal of the draws (darker where more draws fall), on the diagonal each parameter\u2019s own marginal, above it the correlation as a colour (blue negative, brown positive). Each cell spans the draws\u2019 range of its parameters. Click a cell below the diagonal to see it enlarged with its axes. Choose the parameters in the panel\u2019s view options: the most correlated n, those selected in Marginals, or all.' + AVG_PLAIN,
            formal: 'From the S draws of the node\u2019s posterior pi_{n}(u). Below the diagonal: the histogram of (u_{j}, u_{i}) over 20 x 20 bins of the draws\u2019 padded ranges; above: r_{ij} = cov(u_{i}, u_{j}) / (sd_{i} sd_{j}), the correlation in u, the parameters in the unit box; it is the same in their own units, which differ from u by a factor and a shift.' + AVG_FORMAL + ' There the draws of each node are counted again over limits common to the nodes.' },
          read: ['A diagonal ridge: the data fix a combination of the two parameters, not each alone (compensation).', 'A round blob: the two are not linearly related here; a curved or split shape is a non-linear relation that r misses.', 'Shown marginally, two parameters can look free and yet be tightly tuned together: the conditionals show it.'],
          estimator: '2-D histograms (numpy.histogram2d) and Pearson\u2019s r of the node\u2019s draws', code: 'sbitool/poststruct.py limits, pair_hists, correlation', keys: 'step structure: lim, pair_hist, r, r_se, counts',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6a-b (the posterior\u2019s pairwise marginals and correlations).' }] } },
      // -------------------------------------------------------------- the correlation matrix
      { id: 'corr', title: 'Correlation matrix', shape: 'free', step: 'structure',
        more: [{ id: 'order', name: 'Order', options: [{ v: 'contr', label: 'By contraction' }, { v: 'aoe', label: 'Clustered' }, { v: 'model', label: 'As the model lists them' }], default: 'aoe' }],
        count: function (S) { return head(S); }, legend: function (S) { return avgMark(S, st(S)); },
        status: function (S) { return markNode(S, st(S)); },
        draw: function (ctx, r, S, Dr) { var R = st(S), o = S.view.order === 'contr' ? R.order : S.view.order === 'model' ? R.order.slice().sort(function (a, b) { return a - b; }) : R.aoe, nm = o.map(function (j) { return S.pname(j); });
          return cellsOf(Dr.matrix(ctx, r, S, { m: o.map(function (a) { return o.map(function (b) { return R.r[a][b]; }); }), rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: R.avg ? 'mean r' : 'correlation r', unit: '' }), o, R.avg ? function (a, b) { return S.pname(a) + ' / ' + S.pname(b) + ': ' + rText(R, a, b); } : null); },
        info: { result: function (S) { var R = st(S), n = 0, tot = 0, best = null; for (var a = 0; a < P; a++) for (var b = a + 1; b < P; b++) { tot++; var v = R.r[a][b]; if (Math.abs(v) >= 0.5) n++; if (!best || Math.abs(v) > Math.abs(best.v)) best = { a: a, b: b, v: v }; }
            return 'Of ' + titleOf(R) + ': ' + n + ' of ' + tot + ' pairs have ' + (R.avg ? 'a mean r' : '|r|') + ' of 0.5 or more' + (R.avg ? ' in size' : '') + '; the strongest: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ', ' + rText(R, best.a, best.b) + '.'; },
          what: { plain: 'How strongly each pair of parameters moves together across the draws of the node\u2019s posterior, all pairs at once. Clustered order puts parameters that correlate next to each other.' + AVG_PLAIN,
            formal: 'r_{ij} = cov(u_{i}, u_{j}) / (sd_{i} sd_{j}) over the S draws of the node\u2019s posterior pi_{n}(u), u the parameters in the unit box; the clustered order is the angular order of the matrix\u2019s two leading eigenvectors.' + AVG_FORMAL },
          read: ['Blocks along the diagonal: groups of parameters the data constrain jointly.', 'Weak correlations do not mean independence beyond the linear; and a strong marginal correlation can vanish conditionally (see the conditional correlation matrix).'],
          estimator: 'Pearson\u2019s r of the node\u2019s draws (numpy.corrcoef); Friendly\u2019s angular order', code: 'sbitool/poststruct.py correlation, order_angular, order_contraction', keys: 'step structure: r, r_se, order_angular, order_contraction',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6a-b.' }, { tag: 'own', text: 'The angular order of the eigenvectors (Friendly 2002) is this layout\u2019s choice of ordering; it was not read here.' }] } },
      // -------------------------------------------------------------- the conditional distributions
      { id: 'cond', title: 'Conditional distributions', shape: 'free', step: 'cond', min: 1, params: ['cond_point', 'cond_draw', 'cond_grid'], more: PICK.concat([COORD]),
        tools: [{ id: 'pick', icon: 'list', label: 'Parameters: choose those shown', opens: 'pick-cond' }],
        count: function (S) { return head(S, one(S, 'cond') ? shownCond(S).length + ' parameters' : null); },
        status: function (S) { var Cd = one(S, 'cond'); if (!Cd) return null; var m = markNode(S, Cd); if (m) return m; if (Cd.avg) { var no = outOf(Cd); return { kind: 'ok', reason: 'The mean of ' + Cd.nodes.length + ' nodes\u2019 conditionals, each at its own point.' + (no.n ? ' ' + no.n + ' of ' + no.all + ' pairs are left empty.' : '') }; } return { kind: 'ok', reason: 'The density of ' + titleOf(Cd) + ' on a grid of ' + Cd.G + ' points per axis over the range of ' + (Cd.point === 'draw' ? 'its draws' : 'the candidates') + ', ' + pointText(Cd) + (Cd.nBad ? '. ' + Cd.nBad + ' of ' + Cd.nPairs + (Cd.nBad === 1 ? ' pairs is' : ' pairs are') + ' not resolved by it and left empty' : '') + '.' }; },
        click: function (id, k) { if (/^cell:/.test(id)) k.hover(id); },
        legend: function (S) { return (withSt(S) ? [{ name: 'marginal', color: S.C.muted, form: 'band' }] : []).concat([{ name: isAvg(S) ? 'mean conditional' : 'conditional', color: S.C.accent, form: 'line' }].concat(isAvg(S) ? [NODES_BAND(S)] : [], [ { name: isAvg(S) ? 'conditioning points' : 'conditioning point', color: S.C.ink, form: 'dot' }]), unmixedMark(S, one(S, 'cond'))); },
        draw: function (ctx, r, S, Dr) { var Cd = one(S, 'cond'), V = withSt(S), C = S.C, js = shownCond(S), k = js.length, g = gridGeo(r, k, true), hits = [], G = Cd.G, i, j;
          if (k < 2) { text(ctx, 'Choose two parameters or more', r.x + r.w / 2, r.y + r.h / 2, { font: Dr.font(S, 11), col: S.C.muted, align: 'center' }); return []; }
          var lim = condRange(S, js);
          // a table of counts or densities over a cell: rows of the first index to the right, the second upwards, clipped to the ranges shown
          function table(H, xs, ys, L1, L2, x, y, s, colour) { var w = L1[1] - L1[0], h = L2[1] - L2[0], m, n; ctx.save(); ctx.beginPath(); ctx.rect(x, y, s, s); ctx.clip();
            for (m = 0; m < H.length; m++) { if (xs[m + 1] < L1[0] || xs[m] > L1[1]) continue; for (n = 0; n < H[m].length; n++) { if (ys[n + 1] < L2[0] || ys[n] > L2[1]) continue; var c = colour(H[m][n]); if (!c) continue; ctx.fillStyle = c;
              var x0 = x + (xs[m] - L1[0]) / w * s, x1 = x + (xs[m + 1] - L1[0]) / w * s, y0 = y + s - (ys[n + 1] - L2[0]) / h * s, y1 = y + s - (ys[n] - L2[0]) / h * s; ctx.fillRect(x0, y0, Math.max(0.6, x1 - x0 + 0.3), Math.max(0.6, y1 - y0 + 0.3)); } } ctx.restore(); }
          for (i = 0; i < k; i++) for (j = 0; j < k; j++) { var a = js[i], b = js[j], x = g.L + j * g.cell, y = g.T + i * g.cell, s = g.cell - g.gap, La = lim[a], Lb = lim[b], none = i === j ? noCond(Cd, a) : i > j && noCond(Cd, b, a);
            if (i === j) { if (V) { var hs = V.hist[a], nb = hs.length, hm = Math.max.apply(null, hs) || 1; ctx.save(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.45; for (var q = 0; q < nb; q++) { var u0 = Math.max(La[0], q / nb), u1 = Math.min(La[1], (q + 1) / nb); if (u1 <= u0 || !hs[q]) continue; var hh = hs[q] / hm * (s - 2); ctx.fillRect(x + (u0 - La[0]) / (La[1] - La[0]) * s, y + s - hh, Math.max(0.5, (u1 - u0) / (La[1] - La[0]) * s), hh); } ctx.restore(); }
              if (!none) { var f = Cd.one(a), gr = Cd.grid(a), fm = maxOf(Cd.avg ? Cd.one_hi(a) : f) || 1; ctx.save(); ctx.beginPath(); ctx.rect(x, y, s, s); ctx.clip(); if (Cd.avg) curveBand(ctx, C, gr, Cd.one_lo(a), Cd.one_hi(a), function (u) { return x + (u - La[0]) / (La[1] - La[0]) * s; }, function (v) { return y + s - v / fm * (s - 2); }); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.5; ctx.beginPath(); [].forEach.call(f, function (v, q2) { var px = x + (gr[q2] - La[0]) / (La[1] - La[0]) * s, py = y + s - v / fm * (s - 2); if (q2) ctx.lineTo(px, py); else ctx.moveTo(px, py); }); ctx.stroke(); ctx.restore(); } }
            else { if (i > j) { if (!none) { var H = Cd.two(b, a), mx = maxOf2(H); table(H, cells(gridOf2(Cd, b)), cells(gridOf2(Cd, a)), Lb, La, x, y, s, function (v) { return v < mx * 0.01 ? null : C.seq(0.15 + 0.85 * v / mx); }); } }
              else if (V) { var Hm = V.h2(b, a), mm = maxOf2(Hm) || 1; ctx.save(); table(Hm, edges(V.lim[b], Hm.length), edges(V.lim[a], Hm.length), Lb, La, x, y, s, function (v) { if (v < mm * 0.02) return null; ctx.globalAlpha = 0.75 * v / mm; return C.muted; }); ctx.restore(); }
              points(Cd).forEach(function (u) { var px2 = x + (u[b] - Lb[0]) / (Lb[1] - Lb[0]) * s, py2 = y + s - (u[a] - La[0]) / (La[1] - La[0]) * s; ctx.save(); ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(px2, py2, Math.max(1.5, Math.min(Cd.avg ? 2 : 3, s / 18)), 0, 6.2832); ctx.fill(); ctx.restore(); }); }
            ctx.save(); ctx.strokeStyle = C.hair; ctx.strokeRect(x + 0.5, y + 0.5, s - 1, s - 1); ctx.restore();
            var two = S.pname(b) + ' and ' + S.pname(a);
            hits.push({ x0: x, x1: x + s, y0: y, y1: y + s, id: 'cell:' + a + ',' + b, text: none ? (i === j ? S.pname(a) + ': ' + (Cd.avg ? whyNot(Cd, a) : 'the grid does not resolve this conditional') : two + ': ' + (Cd.avg ? whyNot(Cd, b, a) : 'the grid does not resolve this pair')) : i === j ? S.pname(a) + (Cd.avg ? ': the mean of the nodes\u2019 conditionals, each at its own point' : ': the conditional given every other parameter at the point') + (V ? ', over the marginal' : '') : i > j ? two + (Cd.avg ? ': the mean of the nodes\u2019 conditionals (click to enlarge)' : ': conditional on the others at the point (click to enlarge)') : V ? two + ': the marginal 2-D' : two + ': the marginal, once \u201cStructure of the node\'s posterior\u201d has run' }); }
          gridNames(ctx, g, js, S, Dr);
          var bx = g.L + k * g.cell + 16; if (bx + 50 < r.x + r.w && !(typeof S.hov === 'string' && /^cell:\d+,\d+$/.test(S.hov) && S.hov.split(':')[1].split(',')[0] !== S.hov.split(',')[1])) colorBar(ctx, bx, g.T + 18, Math.min(110, k * g.cell * 0.45), S, Dr, 0, 1, C.seq, 'density (of max)');
          var hv = typeof S.hov === 'string' && /^cell:/.test(S.hov) ? S.hov.slice(5).split(',').map(Number) : null;
          if (hv && js.indexOf(hv[0]) > js.indexOf(hv[1]) && js.indexOf(hv[1]) >= 0 && !noCond(Cd, hv[1], hv[0])) { var yA = hv[0], xA = hv[1], H4 = Cd.two(xA, yA), mx4 = maxOf2(H4);
            inset(ctx, r, S, Dr, xA, yA, { lim: lim, draw: function (c2, p, Ax) { var ex = cells(gridOf2(Cd, xA)), ey = cells(gridOf2(Cd, yA)); c2.save(); c2.beginPath(); c2.rect(p.x, p.y, p.w, p.h); c2.clip();
              for (var m4 = 0; m4 < G; m4++) for (var n4 = 0; n4 < G; n4++) { var v4 = H4[m4][n4]; if (v4 < mx4 * 0.01) continue; c2.fillStyle = C.seq(0.15 + 0.85 * v4 / mx4); c2.fillRect(Ax.sx(ex[m4]), Ax.sy(ey[n4 + 1]), Ax.sx(ex[m4 + 1]) - Ax.sx(ex[m4]) + 0.5, Ax.sy(ey[n4]) - Ax.sy(ey[n4 + 1]) + 0.5); }
              c2.restore(); c2.fillStyle = C.ink; points(Cd).forEach(function (u) { c2.beginPath(); c2.arc(Ax.sx(u[xA]), Ax.sy(u[yA]), 3, 0, 6.2832); c2.fill(); }); } }, S.pname(xA) + ' and ' + S.pname(yA) + ', conditional'); }
          return hits; },
        info: { result: function (S) { if (isAvg(S)) return avgCond(S);
            var Cd = one(S, 'cond'), V = st(S), js = shownCond(S), here = unmixedText(Cd, 'the conditioning point may not be typical and the grid spans these draws') + 'Of ' + titleOf(Cd) + ', ' + pointText(Cd) + ': ', un = Cd.nBad ? ' ' + Cd.nBad + ' of ' + Cd.nPairs + (Cd.nBad === 1 ? ' pairs is' : ' pairs are') + ' narrower than ' + Cd.G + ' points per axis can show, and left empty' + (Cd.exceeds === true ? '; more would be needed than the 200 points that can be asked for' : num(Cd.gridNeeded) ? '; at least about ' + Cd.gridNeeded + ' points would be needed' : '') + '.' : '';
            if (!js.length) return 'No parameter chosen: choose some in the list beside the panel.'; if (!V) return here + 'the marginals beside them come with the step \u201cStructure of the node\'s posterior\u201d.' + un;
            var ok = js.filter(function (a) { return !noCond(Cd, a); }); if (!ok.length) return here + 'the grid resolves none of the conditionals of the parameters shown.' + un;
            var shr = ok.map(function (a) { return sdOn(Cd.grid(a), Cd.one(a)) / Math.max(1e-12, V.S.sd[a]); }), lo = Math.min.apply(null, shr), hi = Math.max.apply(null, shr), ja = ok[shr.indexOf(lo)];
            return here + (ok.length === 1 ? S.pname(ja) + ' keeps ' + FMT.num(100 * lo, 0) + ' % of its marginal spread' : 'the ' + ok.length + ' conditionals resolved keep ' + FMT.num(100 * lo, 0) + ' to ' + FMT.num(100 * hi, 0) + ' % of the marginal spread; ' + S.pname(ja) + ' narrows most') + ' (standard deviations, computed on the page from the values shown).' + un; },
          what: { plain: 'Fix every parameter but one (or two) at one parameter set, the conditioning point, and look at the distribution that remains: on the diagonal each parameter\u2019s conditional (the line) over its marginal (the bars), each to its own height; below the diagonal the 2-D conditionals, above them the 2-D marginals for comparison. A parameter that is broad marginally but narrow conditionally is tuned together with the others. A cell left empty is narrower than the grid can show.' + AVG_PLAIN,
            formal: 'pi_{n}(u_{i} | u*_{-i}) and pi_{n}(u_{i}, u_{j} | u*_{-ij}), the node\u2019s posterior with every other coordinate held at u*, a draw or the best vector u_{n}; evaluated at G points per axis over the range of the node\u2019s draws (at u_{n}: of the windows\u2019 candidates), widened by 5 % on each side, both ends included, and scaled so that their sum over the grid times its step (for a pair, times the cell\u2019s area) is 1. A conditional is resolved when its standard deviation, for a pair the smallest over all directions, is at least 0.6 grid steps.' + AVG_FORMAL + ' Each node has its own conditioning point; its values are interpolated linearly on a common grid, zero outside its own range.' },
          read: ['Conditionals much narrower than marginals: the parameter is constrained once the others are known (compensation); broad marginals do not mean an untuned parameter.', 'Conditionals as wide as marginals: the parameter is constrained on its own, or not at all.', 'They describe one point: try another conditioning draw (a parameter of the step) before concluding. When the draws do not mix, the point may not be typical of the posterior.'],
          estimator: 'the node\u2019s density on a grid (sbi.analysis.eval_conditional_density)', code: 'sbitool/conditionals.py distributions, resolved', keys: 'step cond: grid, limits, one, two, u_star, narrow_one, narrow_two; point, draw, limits_from, draws_usable, n_unresolved, grid_needed, grid_exceeds',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6c-d and text (conditional distributions reveal compensation).' }, { tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.5, Fig. 10h.' }, { tag: 'own', text: 'The rule of 0.6 grid steps is this tool\u2019s own (specs/SPEC.md, block 85).' }] } },
      // -------------------------------------------------------------- the conditional correlation matrix
      { id: 'ccorr', title: 'Conditional correlations', shape: 'free', step: 'ccorr', min: 1, params: ['cond_n', 'cond_grid'],
        count: function (S) { return head(S); }, legend: function (S) { return unmixedMark(S, one(S, 'ccorr')); },
        more: [{ id: 'side', name: 'Shown', options: [{ v: 'both', label: 'Marginal and conditional' }, { v: 'cond', label: 'Conditional only' }], default: 'both' }],
        status: function (S) { var Q = one(S, 'ccorr'), m = markNode(S, Q); return m || (Q && Q.unresolved > 0 ? { kind: 'ok', reason: Q.avg ? 'The mean of ' + Q.nodes.length + ' nodes\u2019 matrices; a pair that one of them does not resolve is left empty.' : FMT.num(100 * Q.unresolved, 1) + ' % of the conditionals are not resolved by the grid and left out of the averages; a pair resolved at fewer than half of the draws is left empty.' } : null); },
        draw: function (ctx, r, S, Dr) { var Q = one(S, 'ccorr'), V = ranked(S) && full(st(S).aoe) ? st(S) : null, o = V ? V.aoe : upTo(P), nm = o.map(function (j) { return S.pname(j); }), mC = o.map(function (a) { return o.map(function (b) { return Q.R[a][b]; }); }), un = 'the grid does not resolve this pair', say = Q.avg ? function (a, b) { var n = Q.lacks[a][b]; return S.pname(a) + ' / ' + S.pname(b) + ': ' + (n ? 'not resolved in ' + n + ' of ' + Q.nodes.length + ' nodes' : 'mean ' + span3(FMT.num(Q.R[a][b], 2), FMT.num(Q.R_lo[a][b], 2), FMT.num(Q.R_hi[a][b], 2)) + ', standard deviation ' + FMT.num(Q.R_sd[a][b], 2)); } : null, nmC = Q.avg ? 'mean conditional r' : 'conditional r';
          if (S.view.side === 'cond' || r.w < 520 || !V) return cellsOf(Dr.matrix(ctx, r, S, { m: mC, rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: nmC, unit: '', undefinedText: un }), o, say);
          var h1 = Dr.matrix(ctx, { x: r.x, y: r.y, w: r.w / 2, h: r.h }, S, { m: o.map(function (a) { return o.map(function (b) { return V.r[a][b]; }); }), rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: V.avg ? 'mean marginal r' : 'marginal r', unit: '' });
          var h2 = Dr.matrix(ctx, { x: r.x + r.w / 2, y: r.y, w: r.w / 2, h: r.h }, S, { m: mC, rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: nmC, unit: '', undefinedText: un }); return cellsOf(h1, o, V.avg ? function (a, b) { return S.pname(a) + ' / ' + S.pname(b) + ': ' + rText(V, a, b); } : null).concat(cellsOf(h2, o, say)); },
        info: { result: function (S) { var Q = one(S, 'ccorr'), V = ranked(S) ? st(S) : null, mm = 0, cm = 0, n = 0, tot = P * (P - 1) / 2, best = null, here = unmixedText(Q, 'the draws averaged over may not be typical') + 'Of ' + titleOf(Q) + ', over ' + Q.N + ' conditioning draws' + (Q.avg ? ' of each' : '') + ': '; for (var a = 0; a < P; a++) for (var b = a + 1; b < P; b++) { var v = Q.R[a][b]; if (!num(v)) continue; n++; cm += Math.abs(v); if (V) { mm += Math.abs(V.r[a][b]); var d = Math.abs(V.r[a][b]) - Math.abs(v); if (!best || d > best.d) best = { a: a, b: b, d: d }; } }
            if (!n) return here + 'the grid resolves none of the ' + tot + ' pairs; ask for more points per axis.';
            return here + n + ' of ' + tot + ' pairs are resolved; their mean |r| is ' + FMT.num(cm / n, 3) + ' conditionally' + (best ? ' against ' + FMT.num(mm / n, 3) + ' marginally; the largest drop: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ' (' + FMT.num(V.r[best.a][best.b], 2) + ' to ' + FMT.num(Q.R[best.a][best.b], 2) + ').' : '.'); },
          what: { plain: 'For each pair, the correlation that remains when all other parameters are fixed at a draw of the node\u2019s posterior, averaged over several draws, beside the marginal correlation. A pair whose marginal correlation disappears conditionally is correlated only through the others; a pair that stays correlated compensates directly. A cell without a colour is a pair the grid does not resolve.' + AVG_PLAIN + HERE.ccorr,
            formal: 'rho^{c}_{ij} = (1 / N_{ij}) sum_{s} corr(u_{i}, u_{j} | u^{(s)}_{-ij}), the correlation of the 2-D conditional pi_{n}(u_{i}, u_{j} | u^{(s)}_{-ij}) on its grid, over the N_{ij} of the N conditioning draws u^{(s)} (taken at random from the draws of pi_{n}, each once, seeded) at which the grid resolves it; not defined when N_{ij} < N / 2.' + AVG_FORMAL + ' A cell is averaged only where every node has it.' },
          read: ['Strong conditional correlations: direct compensation between two parameters, which the data cannot separate even when everything else is known.', 'Marginal correlations that vanish conditionally: an indirect relation through other parameters.', 'The average hides differences between conditioning points; increase the number of draws to steady it. Where a pair is resolved at some draws only, the average is over the wider conditionals.'],
          estimator: 'the correlation of each conditional\u2019s density on its grid (sbi\u2019s compute_corrcoeff), averaged over the conditioning draws', code: 'sbitool/conditionals.py condition_indices, correlations_at, average', keys: 'step ccorr: Rc, se, n_resolved, limits; N, G, limits_from, draws_usable, unresolved_share, grid_needed',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6d (the conditional correlation matrix, averaged over conditioning samples).' }, { tag: 'own', text: 'The correlations are taken in u (decision D-307), as the marginal ones are.' }] } },
      // -------------------------------------------------------------- the stiff and sloppy directions
      { id: 'sloppy', title: 'Stiff and sloppy directions', shape: 'free', step: 'structure',
        more: [{ id: 'stiff', name: 'Stiff direction', options: [{ v: 0, label: 'The first (v1)' }, { v: 1, label: 'The second (v2)' }, { v: 2, label: 'The third (v3)' }], default: 0 }, { id: 'sloppy', name: 'Sloppy direction', options: [{ v: 0, label: 'The last' }, { v: 1, label: 'The second last' }, { v: 2, label: 'The third last' }], default: 0 }],
        count: function (S) { return head(S); }, click: function (id, k) { if (/^show:/.test(id || '')) k.setView('marginals', 'show', id.slice(5)); },
        status: function (S) { return isAvg(S) ? { kind: 'ok', reason: PER_NODE } : markNode(S, st(S)); },
        legend: function (S) { return isAvg(S) ? [] : [{ name: 'variance along a direction', color: S.C.ink, form: 'dot' }, { name: 'the prior\u2019s variances', color: S.C.accent2, form: 'band' }, { name: 'components', color: S.C.accent, form: 'band' }]; },
        draw: function (ctx, r, S, Dr) { if (isAvg(S)) return perNode(ctx, r, S, Dr);
          var R = st(S), C = S.C, hits = [], lw = Math.max(190, Math.round(r.w * 0.32)), vals = R.lam, pv = R.priorVar;
          var lo = Math.pow(10, Math.floor(Math.log10(Math.min.apply(null, vals)))), hi = Math.pow(10, Math.ceil(Math.log10(Math.max(Math.max.apply(null, vals), Math.max.apply(null, pv)))));
          var p = Dr.plot({ x: r.x, y: r.y, w: lw, h: r.h }, { left: 50, bottom: 36 }), A = Dr.axes(ctx, p, { x: { lo: 0.5, hi: P + 0.5, name: 'direction, stiff to sloppy', unit: '', ticks: directionTicks() }, y: { lo: lo, hi: hi, log: true, name: 'variance along it', unit: '', fmt: function (v) { return '1e' + Math.round(Math.log10(v)); } } }, S);
          ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.25; ctx.fillRect(p.x, A.sy(Math.max.apply(null, pv)), p.w, A.sy(Math.min.apply(null, pv)) - A.sy(Math.max.apply(null, pv)) + 1); ctx.restore();
          var ks = S.view.stiff || 0, kl = P - 1 - (S.view.sloppy || 0);
          vals.forEach(function (v, k) { var x = A.sx(k + 1), y = A.sy(v), on = k === ks || k === kl; ctx.save(); ctx.fillStyle = on ? C.accent : C.ink; ctx.beginPath(); ctx.arc(x, y, on ? 3.6 : 2.6, 0, 6.2832); ctx.fill(); ctx.restore();
            hits.push({ x0: x - 5, x1: x + 5, y0: y - 5, y1: y + 5, id: 'v' + (k + 1), text: 'direction v' + (k + 1) + ': variance ' + v.toExponential(2) }); });
          var bx = r.x + lw + 6, bw = r.w - lw - 6, gh = r.h / 2;
          [[ks, 'stiffest direction v'], [kl, 'sloppiest direction v']].forEach(function (q, gi) { var v = R.vec(q[0]), pb = Dr.plot({ x: bx, y: r.y + gi * gh, w: bw, h: gh }, { top: 22, bottom: 30, left: 38 }), every = Math.max(1, Math.ceil(56 / (pb.w / P)));
            var labels = []; for (var j = 0; j < P; j += every) labels.push({ v: j + 0.5, t: S.pname(j) });
            var Ab = Dr.axes(ctx, pb, { x: { lo: 0, hi: P, name: q[1].replace(' direction', '') + (q[0] + 1) + ', variance ' + vals[q[0]].toExponential(1), unit: '', labels: labels.length >= 3 ? labels : [{ v: 0.5, t: S.pname(0) }, { v: P / 2, t: S.pname(Math.floor(P / 2)) }, { v: P - 0.5, t: S.pname(P - 1) }] }, y: { lo: -1, hi: 1, name: 'component', unit: '', ticks: [-1, 0, 1] } }, S);
            v.forEach(function (c, j) { var x0 = Ab.sx(j) + 1, x1 = Ab.sx(j + 1) - 1, y0 = Ab.sy(0), y1 = Ab.sy(c); ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = Math.abs(c) >= 0.3 ? 0.9 : 0.4; ctx.fillRect(x0, Math.min(y0, y1), Math.max(1, x1 - x0), Math.abs(y1 - y0)); ctx.restore();
              hits.push({ x0: x0, x1: x1, y0: pb.y, y1: pb.y + pb.h, id: 'c' + gi + ':' + j, text: q[1] + (q[0] + 1) + ': ' + S.pname(j) + ' ' + (c < 0 ? '\u2212' : '+') + FMT.num(Math.abs(c), 2) }); }); });
          return hits; },
        info: { result: function (S) { if (isAvg(S)) return PER_NODE;
            var E = st(S), lo = E.lam[0], hi = E.lam[P - 1], v0 = E.vec(0), top = [].map.call(v0, function (c, q) { return { q: q, c: c }; }).sort(function (x, y) { return Math.abs(y.c) - Math.abs(x.c); }).slice(0, 2);
            return 'Of ' + titleOf(E) + ': the variances span ' + FMT.num(Math.log10(hi / lo), 1) + ' decades, ' + lo.toExponential(1) + ' to ' + hi.toExponential(1) + '. The stiffest direction combines ' + top.map(function (t) { return S.pname(t.q) + ' (' + (t.c < 0 ? '\u2212' : '+') + FMT.num(Math.abs(t.c), 2) + ')'; }).join(' and ') + '.'; },
          what: { plain: 'The combinations of parameters the data fix (stiff: little variance along them) and those they leave free (sloppy: as much variance as the prior). Left: the variance along each direction, on a log axis, with the band of the parameters\u2019 own prior variances; right: what the stiffest and the sloppiest direction are made of.',
            formal: 'The eigen-decomposition Sigma = V diag(lambda) V^{T} of the covariance of the draws of the node\u2019s posterior pi_{n} in log-parameters: ln(theta_{k}) where the prior\u2019s range of theta_{k} is positive, otherwise theta_{k} divided by the width of its range; V\u2019s columns the directions, lambda_{1} <= ... <= lambda_{p} their variances; each eigenvector\u2019s sign is chosen so that its largest component is positive.' },
          read: ['Eigenvalues spread over several decades: a sloppy model, typical of mechanistic models; most of the information lies in a few stiff combinations.', 'A stiff direction that mixes several parameters: the data fix that combination, not the parameters one by one.', 'The posterior\u2019s covariance stands in for the Fisher matrix; it describes this posterior only, and linear directions miss curved relations.'],
          estimator: 'the covariance (ddof 1) of the node\u2019s draws in log-parameters and its eigen-decomposition (numpy.linalg.eigh); the prior\u2019s variances are exact', code: 'sbitool/poststruct.py stiff_sloppy', keys: 'step structure: lambda, V, prior_var; y_kind, stiff_note',
          sources: [{ tag: 'kb', doi: '10.1063/1.4923066', text: 'Transtrum et al., "Sloppiness and emergent theories in physics, biology and beyond", Fig. 7.' }, { tag: 'own', text: 'Using the posterior\u2019s covariance in place of the Fisher matrix, and scaling the parameters with a non-positive range by their width, are this layout\u2019s own choices.' }] } },
      // -------------------------------------------------------------- the windows along the recording
      { id: 'windows', title: 'Windows along the recording', shape: 'wide', step: 'summaries', nav: 'compact', selects: true,
        tools: [{ id: 'detail', icon: 'focus', label: 'The selected window: its trace, posterior and gate p', opens: 'win-detail' }],
        count: function (S) { var n = Object.keys(S.sel).filter(function (q) { return IS_WINDOW.test(q); }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'param', name: 'Parameter', options: [{ v: -1, label: 'The most constrained' }].concat(MOD.map(function (m, j) { return { v: j, label: m.name }; })), default: -1 }, { id: 'sub', name: 'Subregions', options: [{ v: -1, label: 'All' }].concat(upTo(N_SUB).map(function (c) { return { v: c, label: 'S' + (c + 1) }; })), default: -1 }, COORD],
        status: function (S) { return markOf(S); },
        legend: function (S) { return subsOf(sm(S).perWin.map(function (q) { return winOf(S, q.w); }).filter(Boolean)).map(function (i) { return { name: 'S' + (i + 1), color: S.C.subregion(i + 1), form: 'dot' }; }).concat([{ name: 'flagged window', color: S.C.role.flagged, form: 'dot' }]).concat([{ name: 'mixture over the windows', color: S.C.ink, form: 'line' }]); },
        draw: function (ctx, r, S, Dr) { var R = sm(S), G = S.results.gate, B = recording(S), C = S.C, hits = [], jw = S.view.param >= 0 ? S.view.param : rowsOf(S)[0], at = {}, T = S.time, cols = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(function (k) { return C.subregion(k); }), fl = {};
          if (G) G.win.forEach(function (q) { fl[q.w] = q.flag; }); B.win.forEach(function (q) { at[q.w] = q; });
          var p = Dr.plot({ x: r.x, y: r.y, w: r.w - 84, h: r.h }, { left: 64, top: 22, bottom: 34 }), A = Dr.axes(ctx, p, { x: { lo: T.a, hi: T.b, name: 'time', unit: 's' }, y: axisOf(S, jw, 0, 1, Dr) }, S);
          ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y - 14, p.w, p.h + 14); ctx.clip();
          for (var k = 0; k < Math.floor(B.T / B.tw + 1e-9); k++) { var xa = A.sx(k * B.tw), xb = A.sx((k + 1) * B.tw); ctx.fillStyle = C.role.window; ctx.globalAlpha = k % 2 ? 0.06 : 0.12; ctx.fillRect(xa, p.y, xb - xa, p.h); } ctx.globalAlpha = 1;
          R.perWin.forEach(function (v) { var q = Object.assign({}, at[v.w], v); if (!at[v.w] || (S.view.sub >= 0 && q.c !== S.view.sub)) return; var x = A.sx(q.t0 + B.tw * (q.c + 1) / (B.nSub + 1)), col = fl[q.w] ? Dr.flagged(S) : cols[q.c % 9], on = S.sel['w' + q.w];
            ctx.strokeStyle = col; ctx.lineWidth = on ? 3 : 1.6; ctx.beginPath(); ctx.moveTo(x, A.sy(q.q05[jw])); ctx.lineTo(x, A.sy(q.q95[jw])); ctx.stroke();
            ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, A.sy(q.q50[jw]), on ? 4.2 : 3, 0, 6.2832); ctx.fill();
            hits.push({ x0: x - 5, x1: x + 5, y0: A.sy(q.q95[jw]) - 16, y1: A.sy(q.q05[jw]) + 4, id: 'w' + q.w, text: 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + ' (' + FMT.num(q.t0, 2) + ' s): median ' + valStr(S, jw, q.q50[jw]) + ', 90 % ' + valStr(S, jw, q.q05[jw]) + ' to ' + valStr(S, jw, q.q95[jw]) + (fl[q.w] ? '; flagged by the gate' : '') }); });
          ctx.restore();
          // the mixture over the windows beside, on the same axis
          var hs = R.hist[jw], hm = Math.max.apply(null, hs) || 1, px0 = p.x + p.w + 14, px1 = r.x + r.w - 6, bh = p.h / hs.length;
          text(ctx, 'mixture', (px0 + px1) / 2, p.y - 10, { font: Dr.font(S, 10), col: C.muted, align: 'center' });
          ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.45; hs.forEach(function (c, k) { var ww = c / hm * (px1 - px0 - 8); if (ww > 0) ctx.fillRect(px0, p.y + p.h - (k + 1) * bh, ww, bh - 0.5); }); ctx.globalAlpha = 1;
          ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(px1 - 3, A.sy(R.S.q05[jw])); ctx.lineTo(px1 - 3, A.sy(R.S.q95[jw])); ctx.stroke(); ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(px0, A.sy(R.S.q50[jw])); ctx.lineTo(px1, A.sy(R.S.q50[jw])); ctx.stroke(); ctx.restore();
          return hits; },
        info: { result: function (S) { var R = sm(S), G = S.results.gate, jw = S.view.param >= 0 ? S.view.param : rowsOf(S)[0], med = R.perWin.map(function (q) { return q.q50[jw]; }), m = med.reduce(function (a, b) { return a + b; }, 0) / med.length, sd = Math.sqrt(med.reduce(function (a, b) { return a + (b - m) * (b - m); }, 0) / Math.max(1, med.length - 1));
            return S.pname(jw) + ': the windows\u2019 medians spread by ' + FMT.num(sd, 3) + ' of the prior\u2019s range (their standard deviation, computed on the page); the 90 % interval of their mixture is ' + valStr(S, jw, R.S.q05[jw]) + ' to ' + valStr(S, jw, R.S.q95[jw]) + (G && full(G.nFlag) && full(G.n) ? '; ' + G.nFlag + ' of ' + G.n + ' windows flagged.' : '.'); },
          what: { plain: 'Each window of each subregion has its own posterior: here its median (the dot) and its 90 % interval (the line) for one parameter, chosen in the view options, along the recording\u2019s time; the mixture over the windows (each window weighing the same) stands on the right on the same axis; it is not the posterior of a node, which Marginals shows. Flagged windows are drawn in the flag colour. The navigator under the picture chooses the time shown; click a window to select it (its trace and posterior appear in "One window").',
            formal: 'For window w: q_{0.05}, q_{0.5}, q_{0.95} of q(theta_{j} | x_{w}) from its n_{post} draws; the column on the right is the mixture (1/n) sum_{w} q(theta_{j} | x_{w}) over the n windows of the span.' },
          read: ['Windows that agree: the parameter is stable along the recording; one parameter set may describe them all (the posterior of a node assumes it).', 'A drift or a jump: the recording changes (or a stretch is unlike the simulations: look for flags); the mixture then holds two regimes, and a product over all the windows forces them into one.', 'The windows overlap in information only through the culture: their intervals are not independent measurements of one value.'],
          estimator: 'per-window quantiles of the draws (numpy.quantile, linear)', code: 'sbitool/infer.py; ev_rec_metrics.py window_summary', keys: 'step summaries: q05, q50, q95, mix_counts, mix_q05, mix_q50, mix_q95; step windows: subregion, window_idx, t_start_s',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.5 (posteriors across observations).' }, { tag: 'docs', text: 'The tool\u2019s pooling of the windows.' }] } },
      // -------------------------------------------------------------- one window
      { id: 'window1', title: 'One window', shape: 'free', step: 'summaries', more: [COORD],
        count: function (S) { var w = selWin(S); if (w === null) return null; var q = winOf(S, w); return q && FMT.num(q.t0, 2) + ' s'; },
        status: function (S) { var G = S.results.gate, w = selWin(S); if (!G || w === null) return markOf(S); var g = full(G.win) ? G.win.filter(function (q) { return q.w === w; })[0] : null; if (!full(G.win) || !full(G.alpha)) return { kind: 'needs', reason: NOTHING + 'the gate\u2019s values of the windows, or its level.' }; if (!g) return { kind: 'needs', reason: 'The window chosen is outside the span of the run.' };
          return g.flag ? { kind: 'flag', reason: 'Flagged by the gate: p = ' + FMT.num(g.p, 3) + ' (flagged below ' + G.alpha + ').' } : { kind: 'ok', reason: 'Not flagged: gate p = ' + FMT.num(g.p, 3) + ' (flagged below ' + G.alpha + ').' }; },
        legend: function (S) { return [{ name: 'the window\u2019s IFR', color: S.C.accent, form: 'line' }, { name: 'median and 90 % interval', color: S.C.ink, form: 'line' }]; },
        draw: function (ctx, r, S, Dr) { return drawWindow1(ctx, r, S, Dr); },
        info: { result: function (S) { var w = shownWin(S), q = winOf(S, w), tw = recording(S).tw, G = S.results.gate, g = G && full(G.win) ? G.win.filter(function (x) { return x.w === w; })[0] : null;
            return 'Window ' + (q.k + 1) + ' of S' + (q.c + 1) + ', ' + FMT.num(q.t0, 2) + ' to ' + FMT.num(q.t0 + tw, 2) + ' s' + (g ? ': gate p = ' + FMT.num(g.p, 3) + (g.flag ? ', flagged.' : ', not flagged.') : G && !full(G.win) ? ': its gate p is missing or not defined.' : '.'); },
          what: { plain: 'One window as the networks read it: its IFR (the subregion\u2019s smoothed spike counts over the window) and its own posterior, the most constrained parameters that fit the panel (every one when it is tall enough) with their median and 90 % interval, over each prior\u2019s range. Select a window in the windows panel or on the time navigator; without a selection the first window of the span is shown.',
            formal: 'x_{w} in R^{W}, the IFR in W' + (num(kit.data.W) ? ' = ' + kit.data.W : '') + ' bins' + (num(kit.data.window_s) ? ' over T_{w} = ' + kit.data.window_s + ' s' : '') + '; q(theta | x_{w}) from its n_{post} draws (n_{post} / M from each network); its gate p-value as in the misspecification check.' },
          read: ['A flagged window with a trace unlike its neighbours: an artefact or a regime the simulator does not produce; its posterior is not to be trusted.', 'A window whose intervals differ much from its neighbours\u2019 while not flagged: a real change along the recording, or noise; compare its neighbours.'],
          estimator: 'the window\u2019s quantiles', code: 'sbitool/posteriors.py, steps windows, summaries, gate', keys: 'step windows: x; step summaries: q05, q50, q95; step gate: gate_p, gate_flag',
          sources: [{ tag: 'docs', text: 'The session\u2019s window_posterior (the tool\u2019s per-window view).' }] } },
      // -------------------------------------------------------------- the ensemble's members
      { id: 'members', title: 'Ensemble members', shape: 'free', step: 'summaries', min: 2, more: [{ id: 'order', name: 'Order', options: [{ v: 'contr', label: 'By contraction' }, { v: 'spread', label: 'By disagreement' }], default: 'contr' }],
        status: function (S) { var m = markOf(S); if (m) return m; var Sm = S.results.summaries; if (!Sm) return null; var mx = Math.max.apply(null, Sm.spread); return mx >= 0.5 ? { kind: 'flag', reason: 'The networks disagree: on ' + S.pname(widest(S, mx)) + ' their medians differ by ' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width (half or more is marked).' } : { kind: 'ok', reason: 'The networks agree: their medians differ by at most ' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width.' }; },
        legend: function (S) { var c = S.C.cat(sm(S).members.length); return c.map(function (col, i) { return { name: 'network ' + (i + 1), color: col, form: 'line' }; }).concat([{ name: 'the ensemble', color: S.C.ink, form: 'line' }]); },
        draw: function (ctx, r, S, Dr) { var R = sm(S), Sm = R, C = S.C, M = R.members.length, cols = C.cat(M), ord = rowsOf(S).map(function (j) { return { j: j, s: Sm.spread[j] }; });
          if (S.view.order === 'spread') ord.sort(function (a, b) { return b.s - a.s || a.j - b.j; });
          var p = { x: r.x + 92, y: r.y + 8, w: Math.max(10, r.w - 92 - 54), h: Math.max(10, r.h - 8 - 34) }, A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } }, S), rh = p.h / P, hits = [];
          text(ctx, 'spread', r.x + r.w - 4, r.y + 4, { font: Dr.font(S, 10), col: C.muted, align: 'right' });
          ord.forEach(function (o, i) { var j = o.j, y = p.y + i * rh, sub = (rh - 3) / (M + 1);
            if (rh >= 9) text(ctx, S.pname(j), p.x - 8, y + rh / 2, { font: Dr.font(S, Math.min(10.5, rh - 1)), col: o.s >= 0.5 ? C.role.flagged : C.ink, align: 'right' });
            ctx.save(); R.members.forEach(function (m, k) { var yy = y + 1.5 + sub * (k + 0.5); ctx.strokeStyle = cols[k]; ctx.lineWidth = Math.max(1, Math.min(2, sub * 0.6)); ctx.beginPath(); ctx.moveTo(A.sx(m.q05[j]), yy); ctx.lineTo(A.sx(m.q95[j]), yy); ctx.stroke();
              ctx.fillStyle = cols[k]; ctx.beginPath(); ctx.arc(A.sx(m.q50[j]), yy, Math.max(1.3, Math.min(2.6, sub * 0.7)), 0, 6.2832); ctx.fill(); });
            var ye = y + rh - 1.5; ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(A.sx(R.S.q05[j]), ye); ctx.lineTo(A.sx(R.S.q95[j]), ye); ctx.stroke(); ctx.restore();
            if (rh >= 9) text(ctx, FMT.num(o.s, 2), r.x + r.w - 4, y + rh / 2, { font: Dr.mono(Math.min(10, rh - 1)), col: o.s >= 0.5 ? C.role.flagged : C.ink, align: 'right' });
            hits.push({ x0: r.x, x1: r.x + r.w, y0: y, y1: y + rh, id: 'm' + j, text: S.pname(j) + ': the networks\u2019 medians ' + R.members.map(function (m) { return valStr(S, j, m.q50[j]); }).join(', ') + '; spread ' + FMT.num(o.s, 2) + ' of the ensemble\u2019s 90 % width' + (o.s >= 0.5 ? ' (marked: half or more)' : '') }); });
          return hits; },
        info: { result: function (S) { var Sm = sm(S), mx = Math.max.apply(null, Sm.spread), j = widest(S, mx);
            return mx < 0.5 ? 'The networks agree: their medians differ by at most ' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width (' + S.pname(j) + ').' : 'The networks disagree on ' + Sm.spread.filter(function (s) { return s >= 0.5; }).length + ' parameters; most on ' + S.pname(j) + ' (' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width).'; },
          what: { plain: 'The ensemble\u2019s networks side by side: for each parameter, each network\u2019s median and 90 % interval from its own draws (one colour each), and the interval of the mixture over the windows and the networks in black. This is about the windows\u2019 own posteriors: a draw of the node\u2019s product belongs to no one network. The spread compares how far apart the networks\u2019 medians lie with the width of the ensemble\u2019s interval.',
            formal: 'For network m: the quantiles of its own draws over the windows of the span; spread_{j} = (max_{m} q_{0.5,m} - min_{m} q_{0.5,m}) / (q_{0.95} - q_{0.05}) of the ensemble.' },
          read: ['Networks that agree: the ensemble\u2019s width is the posterior\u2019s own.', 'Networks that disagree: their disagreement is honest extra width, which the ensemble\u2019s interval includes; a single network would have been overconfident there.', 'Agreement does not prove calibration: all networks can share a bias.'],
          estimator: 'quantiles of each network\u2019s draws', code: 'sbitool/poststruct.py members', keys: 'step summaries: member_q05, member_q50, member_q95, member_spread, mix_q05, mix_q95',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 4.3 (ensembles).' }, { tag: 'docs', text: 'The pipeline\u2019s documentation, sec. 10 (the ensemble\u2019s members).' }, { tag: 'own', text: 'The mark at a spread of one half is this layout\u2019s own threshold.' }] } },
      // -------------------------------------------------------------- the posterior predictive check
      { id: 'ppc', title: 'Posterior predictive check', shape: 'wide', step: 'ppc', params: ['ppc_n', 'ppc_alpha'],
        status: function (S) { var Q = S.results.ppc; if (!Q) return null; var names = ['firing rate', 'burst rate', 'variability of the intervals between bursts', 'peak'], bad = Q.p.map(function (p, i) { return p !== null && p < Q.alpha ? names[i] + ' (p ' + FMT.num(p, 3) + ')' : null; }).filter(Boolean);
          return bad.length ? { kind: 'flag', reason: 'Flagged: the recording lies in the tail of the simulated windows for ' + bad.join(', ') + '.' } : { kind: 'ok', reason: 'Every feature of the recording lies within the simulated windows (tail probabilities of ' + Q.alpha + ' or more).' }; },
        legend: function (S) { return [{ name: 'the recording', color: S.C.role.chosen, form: 'line' }, { name: 'posterior predictive, median and 5\u201395 %', color: S.C.role.simulations, form: 'band' }, { name: 'prior predictive, 5\u201395 %', color: S.C.role.simulations, form: 'band' }]; },
        draw: function (ctx, r, S, Dr) { var Q = S.results.ppc, C = S.C, hits = [], wl = r.w >= 640 ? r.w * 0.5 : r.w, ts = Q.rec.map(function (v, i) { return Q.t0 + (i + 0.5) * Q.dt; });
          var hiY = Math.max(Math.max.apply(null, Q.rec), Math.max.apply(null, Q.band[2]), Math.max.apply(null, Q.pband[2])) * 1.06, ph = r.w >= 640 ? r.h : r.h * 0.5;
          var p = Dr.plot({ x: r.x, y: r.y, w: wl, h: ph }, { left: 48 }), A = Dr.axes(ctx, p, { x: { lo: ts[0] - Q.dt / 2, hi: ts[ts.length - 1] + Q.dt / 2, name: 'time', unit: 's' }, y: { lo: 0, hi: hiY, name: 'IFR', unit: 'spikes per bin per electrode' } }, S);
          function band(lo, hi, col, al) { ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = al; ctx.beginPath(); ts.forEach(function (t, i) { var x = A.sx(t), y = A.sy(hi[i]); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); for (var i = ts.length - 1; i >= 0; i--) ctx.lineTo(A.sx(ts[i]), A.sy(lo[i])); ctx.closePath(); ctx.fill(); ctx.restore(); }
          function line(ys, col, wd) { ctx.save(); ctx.strokeStyle = col; ctx.lineWidth = wd; ctx.beginPath(); ts.forEach(function (t, i) { var x = A.sx(t), y = A.sy(ys[i]); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke(); ctx.restore(); }
          band(Q.pband[0], Q.pband[2], C.sim(0.3), 1); band(Q.band[0], Q.band[2], C.sim(0.65), 1); line(Q.band[1], C.role.simulations, 1.2); line(Q.rec, C.role.chosen, 1.5);
          for (var i = 0; i < ts.length; i += 8) hits.push({ x0: A.sx(ts[i]) - 3, x1: A.sx(ts[Math.min(ts.length - 1, i + 7)]) + 3, y0: p.y, y1: p.y + p.h, id: 't' + i, text: FMT.num(ts[i], 2) + ' s: the recording ' + FMT.num(Q.rec[i], 3) + '; simulated ' + FMT.num(Q.band[0][i], 3) + ' to ' + FMT.num(Q.band[2][i], 3) + ' (median ' + FMT.num(Q.band[1][i], 3) + ')' });
          // the summary features: the simulated distribution (posterior predictive), the prior predictive, the recording's value
          var names = [['firing rate', 'Hz'], ['burst rate', 'bursts per minute'], ['variability of the intervals (CV)', ''], ['peak IFR', 'spikes per bin per electrode']];
          var area = r.w >= 640 ? { x: r.x + wl + 8, y: r.y, w: r.w - wl - 8, h: r.h } : { x: r.x, y: r.y + ph, w: r.w, h: r.h - ph }, cells = Dr.multiples(area, 4, 200, Math.min(110, Math.floor(area.h / 4)));
          names.forEach(function (nmq, fi) { var c = cells[fi], sim = Q.postF.map(function (f) { return f[fi]; }).filter(function (v) { return v !== null; }), pri = Q.priorF.map(function (f) { return f[fi]; }).filter(function (v) { return v !== null; }), rv = Q.recF[fi];
            var all = sim.concat(pri).concat(rv === null ? [] : [rv]), lo = Math.min.apply(null, all), hi = Math.max.apply(null, all); if (!(hi > lo)) hi = lo + 1; var nb = 16, w0 = (hi - lo) / nb;
            function hist(v) { var h = new Array(nb).fill(0); v.forEach(function (x) { h[Math.min(nb - 1, Math.floor((x - lo) / w0))]++; }); return h; }
            var hs = hist(sim), hp = hist(pri), pc = Dr.plot(c, { left: 40, top: 26, bottom: 34, right: 10 }), ym = Math.max(Math.max.apply(null, hs), Math.max.apply(null, hp)) * 1.1 || 1;
            var Ac = Dr.axes(ctx, pc, { x: { lo: lo, hi: hi, name: nmq[0], unit: nmq[1] }, y: { lo: 0, hi: ym, name: 'windows', unit: 'count' } }, S);
            ctx.save(); for (var b = 0; b < nb; b++) { var x0 = Ac.sx(lo + b * w0), x1 = Ac.sx(lo + (b + 1) * w0); ctx.fillStyle = C.sim(0.3); ctx.fillRect(x0 + 0.5, Ac.sy(hp[b]), x1 - x0 - 1, pc.y + pc.h - Ac.sy(hp[b])); ctx.fillStyle = C.sim(0.75); ctx.fillRect(x0 + 2, Ac.sy(hs[b]), Math.max(0.5, x1 - x0 - 4), pc.y + pc.h - Ac.sy(hs[b])); } ctx.restore();
            var pv = Q.p[fi], flagged = pv !== null && pv < Q.alpha;
            if (rv !== null) { ctx.save(); ctx.strokeStyle = flagged ? Dr.flagged(S) : C.role.chosen; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(Ac.sx(rv), pc.y); ctx.lineTo(Ac.sx(rv), pc.y + pc.h); ctx.stroke(); ctx.restore(); }
            text(ctx, 'tail p ' + (pv === null ? 'n/a' : FMT.num(pv, 3)), pc.x + pc.w, c.y + 9, { font: Dr.mono(10), col: flagged ? C.role.flagged : C.muted, align: 'right' });
            hits.push({ x0: c.x, x1: c.x + c.w, y0: c.y, y1: c.y + c.h, id: 'f' + fi, text: nmq[0] + ': the recording ' + (rv === null ? 'undefined (fewer than three bursts)' : sig(rv) + (nmq[1] ? ' ' + nmq[1] : '')) + '; simulated median ' + sig(Q.med[fi]) + ' (n = ' + sim.length + '); tail probability ' + (pv === null ? 'n/a' : FMT.num(pv, 3)) + (flagged ? ': flagged, below ' + Q.alpha : '') }); });
          return hits; },
        info: { result: function (S) { var Q = S.results.ppc, names = ['firing rate', 'burst rate', 'variability of the intervals', 'peak IFR'], bad = Q.p.map(function (p, i) { return p !== null && p < Q.alpha ? names[i] : null; }).filter(Boolean);
            return 'At window ' + (Q.k + 1) + ' of S' + (Q.c + 1) + ', with ' + Q.n + ' simulated windows: ' + (bad.length ? 'the recording lies in the tail for ' + bad.join(', ') + ' (tail probability below ' + Q.alpha + '): the posterior does not reproduce it.' : 'every feature of the recording lies within the simulated windows.'); },
          what: { plain: 'Simulate the network with parameters drawn from the posterior and compare what comes out with the recording: left, the recording\u2019s IFR over the band the simulations fill (the prior\u2019s simulations in grey, for scale); right, summary features of every simulated window with the recording\u2019s value marked and its tail probability.' + HERE.ppc,
            formal: 'x^{(s)} ~ p_{sim}(x | theta^{(s)}), theta^{(s)} ~ q(theta | x_{w}), s = 1..n; per bin the 5 %, 50 % and 95 % quantiles of x^{(s)}; for a feature f, the tail probability p = min(1, 2 min(1 + #{f(x^{(s)}) <= f(x_{w})}, 1 + #{f(x^{(s)}) >= f(x_{w})}) / (1 + n)); flagged when p < alpha.' },
          read: ['The recording inside the band and every feature in the bulk: the posterior can reproduce the data; this is necessary, not proof of a correct posterior.', 'The recording outside the band, or a feature in the tail: a strong sign of trouble -- the simulator, the posterior or the data window is wrong.', 'The posterior band much narrower than the prior band: the data inform the simulated activity; equal widths: they barely do.'],
          estimator: 'per-bin quantiles and empirical tail probabilities of the simulated windows; bursts counted with a threshold of 0.1 and hysteresis at half of it', code: 'not built yet (block 92)', keys: 'the step "Posterior predictive check": band, pband, recF, postF, p',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.4, Fig. 7b, 10f (posterior predictive checks).' }, { tag: 'own', text: 'The simulated windows are illustrative (the frame\u2019s script); the features follow the names of the Processing layout\u2019s statistics; the burst detection here is the frame\u2019s own.' }] } },
      // -------------------------------------------------------------- local calibration
      { id: 'local', title: 'Local calibration', shape: 'free', step: 'local', selects: true,
        count: function (S) { return selWin(S) === null ? null : '1 window in evidence'; },
        status: function (S) { var m = markOf(S); if (m) return m; var Q = S.results.local; if (!Q) return null; var n = Q.w.length, nin = insideOf(Q);
          return nin < n ? { kind: 'flag', reason: (n - nin) + ' of ' + n + ' windows leave the band at some level (experimental).' } : { kind: 'ok', reason: 'All ' + n + ' windows stay within the band at every level (experimental).' }; },
        legend: function (S) { return [{ name: 'one window', color: S.C.muted, form: 'line' }, { name: selWin(S) === null ? 'the first window' : 'the selected window', color: S.C.accent, form: 'line' }, { name: 'band, ' + FMT.num(100 * S.results.local.level, 0) + ' %', color: S.C.accent2, form: 'band' }, { name: 'diagonal', color: S.C.ink, form: 'line' }]; },
        draw: function (ctx, r, S, Dr) { var Q = S.results.local, C = S.C, side = Math.min(r.w - 70, r.h - 60), p = { x: r.x + Math.max(52, (r.w - side) / 2), y: r.y + 22, w: side, h: side }, hits = [], b = Q.grid, i0 = localRow(S), k;
          var A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'credibility level alpha', unit: '' }, y: { lo: 0, hi: 1, name: 'coverage near the window', unit: '' } }, S);
          ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.28; ctx.beginPath(); b.forEach(function (v, i) { var x = A.sx(v), y = A.sy(Q.hi[i]); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); for (k = b.length - 1; k >= 0; k--) ctx.lineTo(A.sx(b[k]), A.sy(Q.lo[k])); ctx.closePath(); ctx.fill(); ctx.globalAlpha = 1;
          ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(A.sx(0), A.sy(0)); ctx.lineTo(A.sx(1), A.sy(1)); ctx.stroke();
          function curve(i) { ctx.beginPath(); b.forEach(function (v, q) { var x = A.sx(v), y = A.sy(Q.curves[i][q]); if (q) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke(); }
          Q.w.forEach(function (w, i) { if (i === i0) return; ctx.strokeStyle = Q.inside[i] ? C.muted : Dr.flagged(S); ctx.globalAlpha = Q.inside[i] ? 0.45 : 0.8; ctx.lineWidth = 0.8; curve(i); });
          ctx.globalAlpha = 1; ctx.strokeStyle = C.accent; ctx.lineWidth = 2.4; curve(i0); ctx.restore();
          b.forEach(function (v, q) { var y = A.sy(Q.curves[i0][q]), out = Q.curves[i0][q] < Q.lo[q] - 1e-9 || Q.curves[i0][q] > Q.hi[q] + 1e-9; ctx.save(); ctx.fillStyle = out ? C.role.flagged : C.accent; ctx.beginPath(); ctx.arc(A.sx(v), y, 2.8, 0, 6.2832); ctx.fill(); ctx.restore();
            hits.push({ x0: A.sx(v) - 5, x1: A.sx(v) + 5, y0: y - 5, y1: y + 5, id: 'w' + Q.w[i0], text: windowName(Q.w[i0]) + ', level ' + FMT.num(v, 2) + ': coverage ' + FMT.num(Q.curves[i0][q], 2) + ' (band ' + FMT.num(Q.lo[q], 2) + ' to ' + FMT.num(Q.hi[q], 2) + ')' + (out ? ', outside the band' : '') }); });
          return hits; },
        info: { result: function (S) { var Q = S.results.local, n = Q.w.length, i = localRow(S);
            return insideOf(Q) + ' of ' + n + ' windows stay within the band at every level. ' + windowName(Q.w[i]).replace(/^w/, 'W') + (selWin(S) === null ? ' (the first; select another in \u201cWindows along the recording\u201d)' : '') + ': ' + (Q.inside[i] ? 'inside' : 'outside at some level') + ', p = ' + FMT.num(Q.p[i], 3) + '.'; },
          what: { plain: 'Whether the posterior is calibrated near each window of this recording. For the held-out simulations whose embeddings lie nearest the window\u2019s, how often the true parameters fall inside the posterior\u2019s credible region at each level: for a calibrated posterior the curve follows the diagonal within the band. One thin line per window, the selected window in evidence. Experimental.' + HERE.local,
            formal: 'For window w and the K of the N held-out pairs (theta_{i}, x_{i}) whose embeddings lie nearest the window\u2019s, i in B_{w}: h_{i} is the credibility level of the smallest region of q(theta | x_{i}) that contains theta_{i}, uniform on [0, 1] when q is calibrated; the curve is (1 / K) #{i in B_{w}: h_{i} < alpha} at 11 levels alpha. The band holds a calibrated window\u2019s 11 shares together with probability at least the band\u2019s level (binomial, the tails shared over the levels); p tests all levels together against simulated null sets.' },
          read: ['Every line within the band: no sign of a wrong width near these windows.', 'A line below the band: near that window the true values fall outside more often than the level says, the posterior is too narrow (overconfident); above it: too broad.', 'The windows share held-out simulations, so their lines are not independent, and with many windows a few leave the band by chance.'],
          estimator: 'the share of the K nearest held-out simulations below each level; binomial band, shared over the levels', code: 'sbitool/diagnostics.py local_calibration (experimental)', keys: 'step local: alpha_grid, curves, lo, hi, p_value, inside; k, N, level',
          sources: [{ tag: 'kb', text: 'Zhao, Dalmasso et al., "Diagnostics for conditional density models" (local coverage test, P-P plots).' }, { tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.4, Fig. 7d, 10e.' }, { tag: 'own', text: 'The nearest-neighbour estimate stands in for the paper\u2019s regression; it is this tool\u2019s own.' }] } }],
    tourDo: {
      runWin: function (k, c) { c._runStage('win'); }, runEval: function (k, c) { c._runStage('eval'); }, runNode: function (k, c) { opened = false; c._runStage('node'); }, openNode: function (k, c) { opened = true; c._bdOpen('node'); },
      pickRegion: function (k) { var q = inState(k.state(), 'fed'); if (q.length) pick(k, q[q.length - 1]); }, hpc: function (k, c) { c.setState({ route: 'hpc' }); }, local: function (k, c) { c.setState({ route: 'local' }); },
      infoMisspec: function (k, c) { c._openPop('info', 'misspec'); }, flagStatus: function (k, c) { c._openPop('status', 'misspec'); }, paramsCond: function (k, c) { c._openPop('params', 'cond'); }, closePop: function (k, c) { c._closePop(); },
      selectTwo: function (k) { k.select(MOD.filter(function (m, j) { return j === 3 || j === 7; }).map(function (m) { return m.id; }), 'set'); }, selectWin: function (k) { var R = recording(k.state()); if (R) k.select(['w' + R.win[0].w], 'set'); },
      mixture: function (k) { k.setView('marginals', 'of', 'mix'); }, nodeAgain: function (k) { k.setView('marginals', 'of', 'node'); },
      standard: function (k, c) { c.setState({ layer: 'standard' }); }, expert: function (k, c) { c.setState({ layer: 'expert' }); },
      structure: function (k, c) { c._applyPreset('structure'); }, conditional: function (k, c) { c._applyPreset('conditional'); }, predictive: function (k, c) { c._applyPreset('predictive'); }, ensemble: function (k, c) { c._applyPreset('ensemble'); }, verdict: function (k, c) { c._applyPreset('verdict'); },
      config: function (k, c) { c.setState({ page: 'config' }); }, closePage: function (k, c) { c.setState({ page: null }); } },
    tourOk: {
      win: function (S) { return 'windows' in S.results; }, eval: function (S) { return 'summaries' in S.results && 'gate' in S.results; }, node: function (S) { return 'structure' in S.results; }, nodeOpen: function () { return opened; }, region: function (S) { return picked(S).length > 0; }, hpc: function (S) { return S.route === 'hpc'; }, local: function (S) { return S.route === 'local'; },
      cond: function (S) { return 'cond' in S.results; },
      selTwo: function (S) { return MOD.filter(function (m) { return S.sel[m.id]; }).length >= 2; }, selWin: function (S) { return Object.keys(S.sel).some(function (q) { return IS_WINDOW.test(q); }); },
      standard: function (S) { return S.layer >= 1; }, expert: function (S) { return S.layer >= 2; } } };
  // ---------------------------------------------------------------- what the Board shows of a step: an icon (20 x 20), one sentence, its values in few words
  var STEP_ICON = { windows: 'M2.8 5h14.4v10H2.8z M7.6 5v10 M12.4 5v10', gate: 'M10 2.8l6 2.4v4.4c0 3.8-2.5 6.3-6 7.6-3.5-1.3-6-3.8-6-7.6V5.2z M7.4 9.8l1.9 1.9 3.4-3.6',
    draws: 'M5 6.2a1 1 0 1 0 .01 0z M9.6 4a1 1 0 1 0 .01 0z M14 7a1 1 0 1 0 .01 0z M7.6 9.6a1 1 0 1 0 .01 0z M12 11a1 1 0 1 0 .01 0z M5.6 13.6a1 1 0 1 0 .01 0z M10 15a1 1 0 1 0 .01 0z M15 14a1 1 0 1 0 .01 0z',
    summaries: 'M2.8 16h14.4 M4.4 16v-3h2.6v3 M8.7 16V5h2.6v11 M13 16V9.4h2.6V16', local: 'M3.5 3.5v13h13 M3.5 16.5l13-13 M5 13.6c3-.4 6.4-4 9.6-9',
    node: 'M10 7.6a2.4 2.4 0 1 0 .01 0z M4 3.4a1.4 1.4 0 1 0 .01 0z M16 3.4a1.4 1.4 0 1 0 .01 0z M4 13.8a1.4 1.4 0 1 0 .01 0z M16 13.8a1.4 1.4 0 1 0 .01 0z M5.1 5.7l3 2.7 M14.9 5.7l-3 2.7 M5.1 14.2l3-2.6 M14.9 14.2l-3-2.6',
    sample: 'M2.8 13l2.4-5 2.2 3 2.3-7 2.4 9 2.2-4 2.9 3', structure: 'M10 3.6c4 0 6.6 2 6.6 6.4S14 16.4 10 16.4 3.4 14.4 3.4 10 6 3.6 10 3.6z M5.4 14.6l9.2-9.2 M8.2 8.2l3.6 3.6',
    cond: 'M2.8 16.2c3.4 0 4-9.6 7.2-9.6s3.8 9.6 7.2 9.6 M10 3v13.2', ccorr: 'M3.5 3.5h13v13h-13z M7.8 3.5v13 M12.2 3.5v13 M3.5 7.8h13 M3.5 12.2h13', ppc: 'M2.8 12c2-6 3.4-6 4.8 0s2.8 6 4.8 0 3-6 4.8 0 M2.8 16.6h14.4' };
  var STEP_ABOUT = { windows: 'Cuts the recording into windows and keeps those of the span and of the subregions that are fed.', gate: 'Compares each window with the simulations the networks were trained on.', draws: 'Draws parameter sets from the posterior of each window.', summaries: 'Medians and intervals of each window, each network and all of them together.',
    local: 'Checks the calibration on the held-out simulations nearest to each window.', node: 'Gathers the windows of the node and finds their best candidate.', sample: 'Draws from the posterior that the windows of the node share.', structure: 'Marginals, correlations, and the stiff and sloppy directions of these draws.',
    cond: 'What remains of each parameter, and of each pair, when the others are fixed at one point.', ccorr: 'The correlations that remain when the others are fixed, averaged over draws.', ppc: 'Simulates from the posterior and compares with the recording.' };
  var SHORT = { span_a: 'Start', span_b: 'End', left_out_here: 'Left out', n_post: 'Draws per window', seed: 'Seed', bins: 'Bins', node_exclude_flagged: 'Leave out flagged', node_candidates: 'Candidates', node_chains: 'Chains', node_warmup: 'Warm-up', node_draws: 'Draws per chain', node_whiten: 'Whiten', cond_point: 'Point', cond_draw: 'Draw', cond_n: 'Draws averaged', cond_grid: 'Grid', ppc_n: 'Windows', ppc_alpha: 'Tail level' };
  function nothing() { return []; }
  var BRIEF = { gate: nothing, local: nothing, structure: function (Pv) { return [{ t: Pv.bins + ' bins', ids: ['bins'] }]; }, windows: function (Pv) { var out = Pv.left_out_here || []; return [{ t: num(Pv.span_b) ? FMT.span(Pv.span_a, Pv.span_b, 's') : 'from ' + FMT.num(Pv.span_a, 2) + ' s', ids: ['span_a', 'span_b'] }].concat(out.length ? [{ t: out.length + ' left out', ids: ['left_out_here'] }] : []); },
    draws: function (Pv) { return [{ t: Pv.n_post + ' per window', ids: ['n_post'] }]; }, summaries: function (Pv) { return [{ t: Pv.bins + ' bins', ids: ['bins'] }]; },
    node: function (Pv) { var L0 = chosenSpecs(), n = nodesHere(kit.state()).length; return (levelNow() ? [{ t: L0.length === 1 ? nodeWords(L0[0]).name : L0.length + ' of ' + many(n), ids: [] }] : []).concat([{ t: Pv.node_exclude_flagged ? 'unflagged' : 'with flagged', ids: ['node_exclude_flagged'] }]); }, sample: function (Pv) { return [{ t: Pv.node_chains + ' \u00d7 ' + Pv.node_draws + ' draws', ids: ['node_chains', 'node_draws'] }]; },
    cond: function (Pv) { return [{ t: Pv.cond_point === 'best' ? 'at the best candidate' : Pv.cond_draw === null || Pv.cond_draw < 0 ? 'at a draw' : 'at draw ' + Pv.cond_draw, ids: ['cond_point', 'cond_draw'] }]; }, ccorr: function (Pv) { return [{ t: Pv.cond_n + ' draws', ids: ['cond_n'] }]; }, ppc: function (Pv) { return [{ t: Pv.ppc_n + ' windows', ids: ['ppc_n'] }]; } };
  L.steps.forEach(function (q) { q.icon = STEP_ICON[q.id]; q.about = STEP_ABOUT[q.id]; if (BRIEF[q.id]) q.brief = BRIEF[q.id]; });
  L.params.forEach(function (q) { q.short = SHORT[q.id]; });
  // ---------------------------------------------------------------- a missing value: an empty panel with its reason
  // what each panel cannot be drawn without: [[what it is, the value]]. A value counts as missing when it is absent, null or
  // NaN, or a list with such an entry (full), except where null means "not defined for this recording" (orNull)
  function orNull(v) { return v && v.length ? [].slice.call(v).map(function (q) { return q === null ? 0 : q && q.length ? orNull(q) : q; }) : null; }
  function listed(v) { return v && v.length !== undefined && (v.length === 0 || full(v)) ? 1 : null; }   // a list that may be empty
  function call(o, name, a, b) { return o && typeof o[name] === 'function' ? o[name](a, b) : null; }
  function eachPair(S, fn) { var js = chosen(S), ok = true; js.forEach(function (a, i) { js.forEach(function (b, k) { if (k < i && ok) ok = full(fn(b, a)); }); }); return ok ? 1 : null; }
  function eachIn(js, fn) { return js.every(function (a, i) { return js.every(function (b, k) { return k >= i || full(fn(b, a)); }); }) ? 1 : null; }
  function common(S) { var R = st(S) || {}; return [['the parameters\u2019 order', R.order]]; }
  function flags(S) { return S.results.gate ? [['the gate\u2019s flags of the windows', S.results.gate.win]] : []; }
  function length(S) { return ['the windows of the recording', recording(S) && 1]; }
  function order(S) { return ['the parameters\u2019 order (the step \u201cPosterior draws\u201d)', rowsOf(S)]; }
  function mixOf(S) { var Q = (sm(S) || {}).S || {}; return [['the 90 % intervals of the mixture', full(Q.q05) && full(Q.q95) ? 1 : null], ['its medians', Q.q50]]; }
  var WANTS = {
    // a critical value, a band and a verdict may be null: the picture is then without them; NaN or absent is a missing value
    misspec: function (S) { var G = S.results.gate || {}, Z = G.size; return [['the gate\u2019s statistic of the windows', G.win], ['its values on simulated windows', G.nullT], ['its critical value', G.tCrit === null ? 1 : G.tCrit], ['the band of a calibrated gate', Z === null || (Z && full(Z.lo) && full(Z.hi)) ? 1 : null], ['the share flagged', full(G.nFlag) && full(G.n) && full(G.share) ? 1 : null], ['the verdict', G.verdict === null && Z === null ? 1 : G.verdict], ['the level alpha', G.alpha]]; },
    marginals: function (S) { var R = st(S) || {}, Q = shownMarg(S); return common(S).concat([['the marginals', Q.hist], ['the 90 % intervals', full(Q.q05) && full(Q.q95) ? 1 : null], ['the medians', Q.q50], ['the contractions', (R.S || {}).contraction], ['the number of draws', R.avg ? 1 : R.nDraws], ['the least and the greatest over the nodes', R.avg ? (full(Q.lo) && full(Q.hi) && full(R.S_lo) && full(R.S_hi) ? 1 : null) : 1], ['the node', isNamed(R)]]); },
    pairs: function (S) { var R = st(S) || {}; return common(S).concat([['the correlations', R.r], ['the marginals', R.hist], ['the draws\u2019 ranges', R.lim], ['the pairs\u2019 histograms', ranked(S) ? eachPair(S, function (a, b) { return call(R, 'h2', a, b); }) : 1], ['the correlations\u2019 spread over the nodes', spreadOf(R)], ['the node', isNamed(R)]]); },
    corr: function (S) { var R = st(S) || {}; return common(S).concat([['the correlations', R.r], ['the clustered order', R.aoe], ['the correlations\u2019 spread over the nodes', spreadOf(R)], ['the node', isNamed(R)]]); },
    cond: function (S) { var Cd = one(S, 'cond') || {}, js = shownCond(S), V = st(S), ok = Cd.avg ? typeof Cd.withheld === 'function' && typeof Cd.n_unresolved === 'function' : typeof Cd.bad === 'function', pairOk = ok && js.every(function (a, i) { return js.every(function (b, k) { return k >= i || typeof noCond(Cd, b, a) !== 'boolean' || noCond(Cd, b, a) || full(call(Cd, 'two', b, a)); }); });
      return [['the conditioning point', Cd.avg ? (full(Cd.us) ? 1 : null) : full(Cd.u) && full(Cd.point) && Cd.draw !== undefined && (Cd.point === 'draw' ? num(Cd.draw) : Cd.draw === null || num(Cd.draw)) ? 1 : null], ['the grid', full(Cd.G) && js.every(function (a) { return full(call(Cd, 'grid', a)) && (!Cd.avg || full(call(Cd, 'grid2', a))); }) ? 1 : null], ['which conditionals the grid resolves', ok && js.every(function (a, i) { return typeof noCond(Cd, a) === 'boolean' && js.every(function (b, k) { return k >= i || typeof noCond(Cd, b, a) === 'boolean'; }); }) && (Cd.avg || (full(Cd.nBad) && full(Cd.nPairs))) ? 1 : null],
        ['the conditionals of one parameter', !ok || js.every(function (a) { return noCond(Cd, a) === true || (full(call(Cd, 'one', a)) && (!Cd.avg || (full(call(Cd, 'one_lo', a)) && full(call(Cd, 'one_hi', a))))); }) ? 1 : null], ['the conditionals of the pairs', !ok || pairOk ? 1 : null], ['the node', isNamed(Cd)]].concat(V ? [['the parameters\u2019 order', V.order], ['the correlations', V.r], ['the marginals beside', V.hist], ['the draws\u2019 ranges', V.lim], ['the marginal spreads', (V.S || {}).sd], ['the pairs\u2019 marginal histograms', eachIn(js, function (a, b) { return call(V, 'h2', a, b); })]] : []); },
    ccorr: function (S) { var Q = one(S, 'ccorr') || {}, sq = full(Q.R && Q.R.length) && [].every.call(Q.R, function (row) { return !!row && row.length === P && [].every.call(row, function (v) { return typeof v === 'number'; }); }) && num(Q.R[0][0]); return [['the conditional correlations', sq ? 1 : null], ['the number of conditioning draws', Q.N], ['the share not resolved', Q.unresolved], ['the pairs\u2019 spread over the nodes', Q.avg ? (Q.R_sd && Q.R_lo && Q.R_hi && full(Q.lacks) ? 1 : null) : 1], ['the node', isNamed(Q)]].concat(st(S) ? [['the clustered order', st(S).aoe], ['the marginal correlations', st(S).r], ['the marginal correlations\u2019 spread over the nodes', spreadOf(st(S))], ['the parameters\u2019 order', st(S).order]] : []); },
    sloppy: function (S) { if (isAvg(S)) return []; var R = st(S) || {}; return [['the variances along the directions', R.lam], ['the directions', upTo(P).every(function (k) { return full(call(R, 'vec', k)); }) || null], ['the prior\u2019s variances', R.priorVar], ['the node', isNamed(R)]]; },
    subs: function (S) { var W = S.results.windows || {}; return [['the probe' + (kit.data.probeWhy ? ' (' + String(kit.data.probeWhy).replace(/\.$/, '') + ')' : ''), kit.data.probe], ['the subregions', W.subregions], ['the excluded electrodes', listed(W.excluded)]]; },
    strip: function (S) { var W = S.results.windows || {}; return [['the subregions', W.subregions], ['the subregions\u2019 IFR', W.trace], ['the width of its bins', W.dt], ['the windows', W.win], ['a window\u2019s length', W.tw], ['the span', W.span], ['the windows in the span', W.nSpan]]; },
    windows: function (S) { var Q = sm(S) || {}; return [order(S)].concat(mixOf(S), [['the windows\u2019 posteriors', Q.perWin], ['the mixture\u2019s marginals', Q.hist], length(S)], flags(S)); },
    window1: function (S) { var Q = sm(S) || {}, w = full(Q.perWin) && recording(S) ? shownWin(S) : null; return [order(S), ['the windows\u2019 posteriors', Q.perWin], length(S), ['the window\u2019s IFR', w === null ? 1 : traceOf(S, w)]]; },
    members: function (S) { var Q = sm(S) || {}; return [order(S)].concat(mixOf(S), [['the networks\u2019 intervals', Q.members], ['the networks\u2019 spread', Q.spread]]); },
    ppc: function (S) { var Q = S.results.ppc || {}; return [['the recording\u2019s window', Q.rec], ['its place', full(Q.c) && full(Q.k) && full(Q.t0) && full(Q.dt) ? 1 : null], ['the simulated windows\u2019 band', Q.band], ['the prior\u2019s band', Q.pband], ['the features of the simulated windows', full(orNull(Q.postF)) && full(orNull(Q.priorF)) && full(orNull(Q.med)) ? 1 : null], ['the recording\u2019s features', orNull(Q.recF)], ['the tail probabilities', orNull(Q.p)], ['their level', Q.alpha], ['the number of simulated windows', Q.n]]; },
    local: function (S) { var Q = S.results.local || {}; return [['the levels', Q.grid], ['the windows\u2019 curves', full(Q.w) ? Q.curves : null], ['the band', full(Q.lo) && full(Q.hi) && full(Q.level) ? 1 : null], ['whether each window stays within it', Q.inside], ['the p-values', Q.p]]; } };
  var OF_NODE = { marginals: 1, pairs: 1, corr: 1, cond: 1, ccorr: 1, sloppy: 1 };
  function lack(pid, S) { var P1 = L.panels.filter(function (q) { return q.id === pid; })[0], said = OF_NODE[pid] && !(pid === 'sloppy' && isAvg(S)) ? notice(S, P1.step) : null; if (said) return said + '.'; var out = WANTS[pid](S).filter(function (w) { return !full(w[1]); }).map(function (w) { return w[0]; }).filter(function (w, i, a) { return a.indexOf(w) === i; });
    return out.length ? NOTHING + out.join('; ') + '.' : null; }
  L.panels.forEach(function (p) {
    p.pending = function (S) { if (OF_NODE[p.id] && !(p.id === 'sloppy' && isAvg(S)) && waits(S, p.step)) return { wait: true }; var why = S.results && p.step in S.results && S.results[p.step] !== null ? lack(p.id, S) : null; return why ? { none: why } : null; };
    function guard(o, key, empty) { var own = o[key]; if (own) o[key] = function () { var S = key === 'draw' ? arguments[2] : arguments[0], why = lack(p.id, S); return why ? empty(why, arguments) : own.apply(o, arguments); }; }
    guard(p, 'draw', function (why, a) { return sayWhy(a[0], a[1], a[2], a[3], why); });
    guard(p, 'legend', function () { return []; });
    var tall = p.contentHeight; if (tall) p.contentHeight = function (S, w) { return p.step in S.results && lack(p.id, S) ? 0 : tall(S, w); };
    guard(p, 'status', function (why) { return { kind: 'needs', reason: why }; });
    guard(p.info, 'result', function (why) { return why; });
  });
  // @illustrative
  // the steps' computations, the example switch, and the tour's actions on them
  L.steps.forEach(function (st) { st.compute = SIM[st.id]; });
  L.time.T = SD.T_rec; L.time.def = [0, SD.T_rec];   // one recording's data, so one length for every recording listed
  L.example = { name: 'Example', default: 'well', options: [{ id: 'well', label: 'Well specified' }, { id: 'mis', label: 'Misspecified' }] };
  Object.assign(L.tourDo, { mis: function (k, c) { c.setState({ ex: 'mis' }); }, well: function (k, c) { c.setState({ ex: 'well' }); }, selectWin: function (k) { k.select(['w' + idOf(SD.ppc.w)], 'set'); } });
  Object.assign(L.tourOk, { mis: function (S) { return S.example === 'mis'; }, ranMisWin: function (S) { return S.example === 'mis' && !!S.ran.windows && S.ran.windows.ex === 'mis'; }, ranMis: function (S) { return S.example === 'mis' && !!S.ran.summaries && S.ran.summaries.ex === 'mis'; }, well: function (S) { return S.example === 'well'; } });
  // @end
  return L;
  function sayWhy(ctx, r, S, Dr, t) { ctx.save(); ctx.font = Dr.font(S, 11); ctx.fillStyle = S.C.muted; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; var lines = [''];
    t.split(' ').forEach(function (w) { var l = lines[lines.length - 1], q = l ? l + ' ' + w : w; if (l && ctx.measureText(q).width > r.w - 24) lines.push(w); else lines[lines.length - 1] = q; });
    lines.forEach(function (l, i) { ctx.fillText(l, r.x + r.w / 2, r.y + r.h / 2 + (i - (lines.length - 1) / 2) * 15); }); ctx.restore(); return []; }
  // the parameter on which the networks differ most: the first of the recording's order whose spread is mx
  function widest(S, mx) { return rowsOf(S).filter(function (j) { return sm(S).spread[j] === mx; })[0]; }
  // the band of a calibrated gate in words, or null: the null set may be too small for one
  function bandText(G) { return G && G.size && num(G.size.lo) && num(G.size.hi) ? FMT.num(100 * G.size.lo, 1) + ' to ' + FMT.num(100 * G.size.hi, 1) + ' %' : null; }
  // the marginals shown: the node's posterior, or the mixture over its windows
  function isMix(S) { return !!S.view && S.view.of === 'mix'; }
  function shownMarg(S) { var R = st(S) || {}, Q = R.S || {}; return isMix(S) ? (R.mix && R.avg ? Object.assign({ lo: R.mix.hist_lo, hi: R.mix.hist_hi }, R.mix) : R.mix || {}) : { hist: R.hist, lo: R.hist_lo, hi: R.hist_hi, q05: Q.q05, q50: Q.q50, q95: Q.q95 }; }
  // a node's panel says first that its draws cannot be used yet (posteriors.py `mixed`, with its first reason), then the gate's mark
  function unmixed(V) { return !!V && (V.mixed === false || V.usable === false); }
  // the short mark a picture of the conditionals carries in its legend, and the reason its information begins with
  function unmixedNames(V) { return 'draws of ' + V.unmixed.length + ' of ' + V.nodes.length + ' nodes do not mix: ' + names(V.unmixed); }
  function avgMark(S, V) { return V && V.avg && (V.unmixed || []).length ? [{ name: 'the ' + unmixedNames(V), color: S.C.role.flagged, form: 'dot' }] : []; }
  function unmixedMark(S, V) { if (V && V.avg) return avgMark(S, V); return unmixed(V) ? [{ name: 'draws do not mix', color: S.C.role.flagged, form: 'dot' }] : []; }
  function unmixedText(V, so) { if (V && V.avg) return V.unmixed.length ? 'The ' + unmixedNames(V) + ': ' + so + '. ' : ''; return unmixed(V) ? 'The node\u2019s draws do not mix' + (full(V.reasons) ? ' (' + V.reasons.join('; ') + ')' : '') + ': ' + so + '. ' : ''; }
  function markNode(S, V) { if (V && V.avg && (V.unmixed || []).length) return { kind: 'flag', reason: 'The ' + unmixedNames(V) + '.' }; if (unmixed(V)) return { kind: 'flag', reason: 'The draws cannot be used yet' + (full(V.reasons) ? ': ' + V.reasons[0] : '') + '.' }; return markOf(S); }
  // a flagged recording marks every posterior panel (V10.4): the status of a panel that has run, when the gate flags the recording
  function markOf(S) { var G = S.results.gate; if (!G) return null; if (!(full(G.verdict) || (G.verdict === null && G.size === null)) || !full(G.nFlag) || !full(G.n)) return { kind: 'needs', reason: 'Whether the recording is flagged is not known: the misspecification check\u2019s verdict is missing or not defined.' }; if (G.verdict !== 'above') return null; return { kind: 'flag', reason: 'The recording is flagged by the misspecification check (' + G.nFlag + ' of ' + G.n + ' windows): read this picture with caution.' }; }
  // the window shown in "One window": the last window selected
  function selWin(S) { var ws = Object.keys(S.sel).filter(function (q) { return IS_WINDOW.test(q); }); return ws.length ? ws[ws.length - 1].slice(1) : null; }
  // before a run: the selected (else the first) window's trace only, from the recording
  function drawTrace(ctx, r, S, Dr) { var B = recording(S), w = selWin(S); if (w === null && B) w = B.win[0].w; var q = winOf(S, w), tr = q && traceOf(S, w); if (!tr) return sayWhy(ctx, r, S, Dr, 'Nothing to draw yet: run \u201cWindows of the span\u201d.'); var x = tr.x, dt = tr.dt, ts = [].map.call(x, function (v, i) { return q.t0 + (i + 0.5) * dt; });
    var p = Dr.plot({ x: r.x, y: r.y, w: r.w, h: r.h }, { left: 48 }), mx = Math.max.apply(null, x) * 1.08, A = Dr.axes(ctx, p, { x: { lo: ts[0] - dt / 2, hi: ts[ts.length - 1] + dt / 2, name: 'time', unit: 's' }, y: { lo: 0, hi: mx, name: 'IFR', unit: 'spikes per bin per electrode' } }, S), hits = [];
    ctx.save(); ctx.strokeStyle = S.C.role.chosen; ctx.lineWidth = 1.3; ctx.beginPath(); x.forEach(function (v, i) { var X = A.sx(ts[i]), Y = A.sy(v); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.stroke(); ctx.restore();
    for (var i = 0; i < ts.length; i += 16) hits.push({ x0: A.sx(ts[i]), x1: A.sx(ts[Math.min(ts.length - 1, i + 15)]), y0: p.y, y1: p.y + p.h, id: 't' + i, text: FMT.num(ts[i], 2) + ' s: IFR ' + FMT.num(x[i], 3) });
    return hits; }
  // the window the pictures of one window show: the selected one, else the first of the span
  function shownWin(S) { var w = selWin(S), Q = sm(S); return w !== null && Q.perWin.some(function (q) { return q.w === w; }) ? w : Q.perWin[0].w; }
  function windowName(w) { var q = w.split('-'); return 'window ' + (+q[1] + 1) + ' of S' + (+q[0] + 1); }
  // ---------------------------------------------------------------- local calibration: the row in evidence, the windows within the band
  function localRow(S) { var i = S.results.local.w.indexOf(selWin(S)); return i < 0 ? 0 : i; }
  function insideOf(Q) { return [].filter.call(Q.inside, Boolean).length; }
  // ---------------------------------------------------------------- the average over the nodes, drawn: its band, each node's curve, its words
  function NODES_BAND(S) { return { name: 'least and greatest of the nodes', color: S.C.accent2, form: 'band' }; }
  function each(S) { return ((S.views || {}).marginals || {}).each === 'on'; }
  // a band between two step lines of n bins: x(k) a bin's left edge, k from 0 to n
  function envelope(ctx, C, n, x, lo, hi) { ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.35; ctx.beginPath(); for (var k = 0; k < n; k++) { if (k) ctx.lineTo(x(k), hi(k)); else ctx.moveTo(x(0), hi(0)); ctx.lineTo(x(k + 1), hi(k)); } for (k = n - 1; k >= 0; k--) { ctx.lineTo(x(k + 1), lo(k)); ctx.lineTo(x(k), lo(k)); } ctx.closePath(); ctx.fill(); ctx.restore(); }
  function curveBand(ctx, C, g, lo, hi, X, Y) { ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.35; ctx.beginPath(); for (var k = 0; k < g.length; k++) { if (k) ctx.lineTo(X(g[k]), Y(hi[k])); else ctx.moveTo(X(g[0]), Y(hi[0])); } for (k = g.length - 1; k >= 0; k--) ctx.lineTo(X(g[k]), Y(lo[k])); ctx.closePath(); ctx.fill(); ctx.restore(); }
  function eachNode(S, get, ctx, C, x, Y) { membersOfSet(S, 'structure').forEach(function (m) { if (!m.value) return; var h = get(m.value); ctx.save(); ctx.strokeStyle = C.muted; ctx.globalAlpha = 0.55; ctx.lineWidth = 1; ctx.beginPath(); for (var k = 0; k < h.length; k++) { if (k) ctx.lineTo(x(k), Y(h[k])); else ctx.moveTo(x(0), Y(h[0])); ctx.lineTo(x(k + 1), Y(h[k])); } ctx.stroke(); ctx.restore(); }); }
  function ofNodes(S, R, key, j) { return span3(valStr(S, j, R.S[key][j]), valStr(S, j, R.S_lo[key][j]), valStr(S, j, R.S_hi[key][j])); }
  function rText(R, a, b) { return R.avg ? 'mean r ' + span3(FMT.num(R.r[a][b], 2), FMT.num(R.r_lo[a][b], 2), FMT.num(R.r_hi[a][b], 2)) + ', standard deviation ' + FMT.num(R.r_sd[a][b], 2) : 'r = ' + FMT.num(R.r[a][b], 2); }
  function spreadOf(R) { return !R.avg || (full(R.r_lo) && full(R.r_hi) && full(R.r_sd)) ? 1 : null; }
  function cellsOf(hits, o, say) { if (say) hits.forEach(function (h) { var q = /^(\d+),(\d+)$/.exec(h.id); if (q) h.text = say(o[+q[1]], o[+q[2]]); }); return hits; }
  function points(Cd) { return Cd.avg ? Cd.us : [Cd.u]; }
  function gridOf2(Cd, a) { return Cd.grid2 ? Cd.grid2(a) : Cd.grid(a); }   // of the pairs' tables
  function avgMarginals(S) { var R = st(S), Q = shownMarg(S), what = isMix(S) ? 'mixtures over the windows' : 'posteriors', gap = R.order.map(function (j) { return { j: j, d: R.S_hi.q50[j] - R.S_lo.q50[j] }; }).sort(function (x, y) { return y.d - x.d; })[0];
    return unmixedText(R, 'read the mean with caution') + 'The mean of the ' + R.nodes.length + ' ' + what + ' of ' + names(R.nodes) + '. Mean of the ' + R.nodes.length + ' contractions: at least ' + FMT.num(Math.min.apply(null, R.S.contraction), 2) + '. The nodes\u2019 medians differ most on ' + S.pname(gap.j) + ': ' + valStr(S, gap.j, R.S_lo.q50[gap.j]) + ' to ' + valStr(S, gap.j, R.S_hi.q50[gap.j]) + (Q.q50 && !isMix(S) ? ', their mean ' + valStr(S, gap.j, R.S.q50[gap.j]) : '') + '.'; }
  function avgCond(S) { var Cd = one(S, 'cond'), no = outOf(Cd), js = shownCond(S), ok = js.filter(function (a) { return !noCond(Cd, a); }); return unmixedText(Cd, 'their conditioning points may not be typical') + 'The mean of the conditionals of ' + names(Cd.nodes) + ', each at its own conditioning point. ' + ok.length + ' of the ' + js.length + ' parameters shown are resolved in every node' + (no.n ? '; ' + no.n + ' of ' + no.all + ' pairs are left empty' + (no.off ? ', ' + no.off + ' of them ' + OFF_GRID : '') : '') + '.'; }
  // the stiff and sloppy directions have no average: the nodes, each a word to press
  // whether a conditional has no picture, for one node or in the average, and in the average why, in words
  function noCond(Cd, i, j) { return Cd.avg ? Cd.withheld(i, j) : Cd.bad(i, j); }
  // the pairs without an average: n, of them off on the common grid alone, of all
  function outOf(Cd) { var n = 0, off = 0; for (var a = 0; a < P; a++) for (var b = a + 1; b < P; b++) if (Cd.withheld(a, b)) { n++; if (!Cd.n_unresolved(a, b)) off++; } return { n: n, off: off, all: P * (P - 1) / 2 }; }
  function whyNot(Cd, i, j) { var m = Cd.n_unresolved(i, j); return !Cd.withheld(i, j) ? null : m ? 'not resolved in ' + m + ' of ' + Cd.nodes.length + ' nodes' : OFF_GRID; }
  function perNode(ctx, r, S, Dr) { var L0 = chosenSpecs(), f = Dr.font(S, 11.5), hits = [], x, y = r.y + r.h / 2 + 6, rows = [[]], w = 0; text(ctx, 'Shown per node', r.x + r.w / 2, r.y + r.h / 2 - 22, { font: Dr.font(S, 12), col: S.C.muted, align: 'center' });
    ctx.save(); ctx.font = f; L0.forEach(function (s) { var t = nodeWords(s).name, tw = ctx.measureText(t).width + 20; if (w + tw > r.w - 40 && rows[rows.length - 1].length) { rows.push([]); w = 0; } rows[rows.length - 1].push({ s: s, t: t, w: tw }); w += tw + 8; }); ctx.restore();
    rows.forEach(function (row, i) { if (y + i * 32 + 12 > r.y + r.h) return; var all = row.reduce(function (t, q) { return t + q.w + 8; }, -8); x = r.x + (r.w - all) / 2; row.forEach(function (q) { var yy = y + i * 32; ctx.save(); ctx.strokeStyle = S.C.hair2; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, yy - 12.5, q.w, 26); ctx.restore(); text(ctx, q.t, x + q.w / 2, yy + 1, { font: f, col: S.C.ink, align: 'center' }); hits.push({ x0: x, x1: x + q.w, y0: yy - 12, y1: yy + 14, id: 'show:' + q.s, text: 'Show ' + nodeWords(q.s).title }); x += q.w + 8; }); }); return hits; }
  // ---------------------------------------------------------------- the conditionals' picture
  function pointText(Cd) { return Cd.point === 'draw' ? 'at draw ' + Cd.draw : 'at the best candidate'; }
  function shownCond(S) { if (ranked(S)) return chosen(S); var v = S.view || {}, sel = upTo(P).filter(function (j) { return S.sel[MOD[j].id]; }); return v.pick === 'all' ? upTo(P) : v.pick === 'sel' ? sel : upTo(Math.min(P, +(v.n || 6))); }   // without the structure's record the model's first n
  function withSt(S) { var V = st(S); return V && full(V.hist) && full(V.lim) && typeof V.h2 === 'function' ? V : null; }   // the node's marginals, when the structure has run
  function maxOf(f) { var m = 0; for (var i = 0; i < f.length; i++) if (f[i] > m) m = f[i]; return m; }
  function maxOf2(H) { var m = 0; for (var i = 0; i < H.length; i++) { var v = maxOf(H[i]); if (v > m) m = v; } return m; }
  function cells(g) { var o = [g[0]], i; for (i = 1; i < g.length; i++) o.push((g[i - 1] + g[i]) / 2); o.push(g[g.length - 1]); return o; }   // the edges of the grid points' cells
  function edges(L, n) { var o = []; for (var i = 0; i <= n; i++) o.push(L[0] + (L[1] - L[0]) * i / n); return o; }
  function sdOn(g, f) { var t = 0, m = 0, s = 0, i; for (i = 0; i < f.length; i++) { t += f[i]; m += f[i] * g[i]; } m /= t; for (i = 0; i < f.length; i++) s += f[i] * (g[i] - m) * (g[i] - m); return Math.sqrt(s / t); }
  // the range shown of each parameter: where its conditionals shown exceed 1 % of their largest value, the point, and the draws' range when
  // the structure has run; at least four grid steps wide
  function condRange(S, js) { var Cd = one(S, 'cond'), V = withSt(S), lim = [], lo = {}, hi = {};
    function take(a, u) { if (!(lo[a] <= u)) lo[a] = u; if (!(hi[a] >= u)) hi[a] = u; }
    js.forEach(function (a) { var g = Cd.grid(a), f = Cd.one(a), m = maxOf(f); points(Cd).forEach(function (u) { take(a, u[a]); }); if (V) { take(a, V.lim[a][0]); take(a, V.lim[a][1]); } if (!noCond(Cd, a)) for (var i = 0; i < g.length; i++) if (f[i] >= 0.01 * m) take(a, g[i]); });
    js.forEach(function (a, i) { js.forEach(function (b, k) { if (k >= i || noCond(Cd, b, a)) return; var H = Cd.two(b, a), m = 0.01 * maxOf2(H), gb = gridOf2(Cd, b), ga = gridOf2(Cd, a); for (var p = 0; p < H.length; p++) for (var q = 0; q < H[p].length; q++) if (H[p][q] >= m) { take(b, gb[p]); take(a, ga[q]); } }); });
    js.forEach(function (a) { var g = gridOf2(Cd, a), h = g[1] - g[0], c = (lo[a] + hi[a]) / 2, half = Math.max((hi[a] - lo[a]) / 2 + h / 2, V ? 0 : 2 * h); lim[a] = [Math.max(0, c - half), Math.min(1, c + half)]; }); return lim; }
  // ---------------------------------------------------------------- the ticks of the directions: about five of the p
  function directionTicks() { if (P <= 6) return upTo(P).map(function (k) { return k + 1; }); return [0, 1, 2, 3, 4].map(function (i) { return Math.round(1 + i * (P - 1) / 4); }); }
  // the strips of the regions' check: per subregion its IFR over the time shown, the windows fed as bands, the span's limits
  function drawStrip(ctx, r, S, Dr) { var W = S.results.windows, C = S.C, T = S.time, n = W.subregions.length, hits = [], top = 0;
    var p = Dr.plot({ x: r.x, y: r.y, w: r.w, h: r.h }, { left: 34, right: 78, top: 8, bottom: 36 }), A = Dr.axes(ctx, p, { x: { lo: T.a, hi: T.b, name: 'time', unit: 's' } }, S), rh = p.h / n;
    [].forEach.call(W.trace, function (x) { top = Math.max(top, maxOf(x)); }); top = top || 1;
    W.subregions.forEach(function (q, j) { var y = p.y + j * rh, h = rh - 6, col = q.state === 'fed' ? C.subregion(j + 1) : C.muted, x = W.trace[j], i0 = Math.max(0, Math.floor(T.a / W.dt)), i1 = Math.min(x.length, Math.ceil(T.b / W.dt)), per = Math.max(1, Math.floor((i1 - i0) / Math.max(1, p.w))), i, k, m;
      var say = subName(q) + (q.state === 'fed' ? '' : ': ' + STATES[q.state].name), on = picked(S).indexOf(q) >= 0;
      hits.push({ x0: r.x, x1: r.x + r.w, y0: y, y1: y + rh, id: 'r' + (j + 1), text: say + (q.state === 'fed' ? ': ' + q.n + ' windows fed' : '') + ' (click to select)' });
      ctx.save(); ctx.beginPath(); ctx.rect(p.x, y, p.w, rh); ctx.clip();
      if (on) { ctx.fillStyle = C.role.selection; ctx.globalAlpha = 0.18; ctx.fillRect(p.x, y, p.w, rh); ctx.globalAlpha = 1; }
      W.win.forEach(function (w) { if (w.c !== q.index || w.t0 > T.b || w.t0 + W.tw < T.a) return; var a = A.sx(w.t0), b = A.sx(w.t0 + W.tw); ctx.fillStyle = C.role.window; ctx.globalAlpha = 0.22; ctx.fillRect(a + 1, y + 2, b - a - 2, h); ctx.globalAlpha = 1; ctx.strokeStyle = C.role.window; ctx.lineWidth = 1; ctx.strokeRect(a + 1.5, y + 2.5, b - a - 3, h - 1);
        hits.push({ x0: Math.max(p.x, a), x1: Math.min(p.x + p.w, b), y0: y, y1: y + rh, id: 'r' + (j + 1), text: 'window ' + (w.k + 1) + ' of ' + subName(q) + ', ' + FMT.span(w.t0, w.t0 + W.tw, 's') + ': fed' }); });
      ctx.strokeStyle = col; ctx.globalAlpha = q.state === 'fed' ? 1 : 0.6; ctx.lineWidth = 1.1; ctx.beginPath();
      for (i = i0, m = 0; i < i1; i += per, m++) { var v = 0; for (k = i; k < Math.min(i1, i + per); k++) v = Math.max(v, x[k]); var X = A.sx((i + 0.5) * W.dt), Y = y + 2 + h - v / top * (h - 4); if (m) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }
      ctx.stroke(); ctx.restore();
      text(ctx, subName(q), p.x - 8, y + rh / 2, { font: Dr.font(S, 11, true), col: q.state === 'fed' ? C.ink : C.muted, align: 'right' });
      text(ctx, q.state === 'fed' ? q.n + (q.n === 1 ? ' window' : ' windows') : q.state === 'left_out' ? 'left out' : 'discarded', p.x + p.w + 8, y + rh / 2, { font: Dr.font(S, 10.5), col: q.state === 'fed' ? C.ink : C.muted }); });
    [].forEach.call(W.span, function (t, i) { if (t < T.a - 1e-9 || t > T.b + 1e-9) return; var X = A.sx(t); ctx.save(); ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(X, p.y); ctx.lineTo(X, p.y + p.h); ctx.stroke(); ctx.restore();
      hits.push({ x0: X - 3, x1: X + 3, y0: p.y, y1: p.y + p.h, id: 'span' + i, text: (i ? 'end' : 'start') + ' of the span: ' + FMT.num(t, 2) + ' s' }); });
    return hits; }
  // one window: its trace and its posterior (the panel "One window" and the windows panel's detail popover)
  function drawWindow1(ctx, r, S, Dr) { var C = S.C, w = shownWin(S), ord = rowsOf(S), q = Object.assign({}, winOf(S, w), sm(S).perWin.filter(function (x) { return x.w === w; })[0]);
          var tr = traceOf(S, w), x = tr.x, dt = tr.dt, ts = [].map.call(x, function (v, i) { return q.t0 + (i + 0.5) * dt; });
          var wide = r.w >= 520, rt = wide ? { x: r.x, y: r.y, w: r.w * 0.55, h: r.h } : { x: r.x, y: r.y, w: r.w, h: r.h * 0.45 }, rm = wide ? { x: r.x + r.w * 0.55, y: r.y, w: r.w * 0.45, h: r.h } : { x: r.x, y: r.y + r.h * 0.45, w: r.w, h: r.h * 0.55 };
          var p = Dr.plot(rt, { left: 48 }), mx = Math.max.apply(null, x) * 1.08, A = Dr.axes(ctx, p, { x: { lo: ts[0] - dt / 2, hi: ts[ts.length - 1] + dt / 2, name: 'time', unit: 's' }, y: { lo: 0, hi: mx, name: 'IFR', unit: 'spikes per bin per electrode' } }, S);
          ctx.save(); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.3; ctx.beginPath(); x.forEach(function (v, i) { var X = A.sx(ts[i]), Y = A.sy(v); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.stroke(); ctx.restore();
          var nfit = Math.max(3, Math.min(P, Math.floor((rm.h - 42) / 12))), rows = ord.slice(0, nfit).map(function (j) { return { id: 'p' + j, name: S.pname(j), lo: q.q05[j], mid: q.q50[j], hi: q.q95[j], color: C.ink }; });
          var h2 = Dr.intervals(ctx, rm, S, { rows: rows, x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } });
          return h2.map(function (hh, i) { var j = ord[i]; hh.text = S.pname(j) + ': median ' + valStr(S, j, q.q50[j]) + ', 90 % ' + valStr(S, j, q.q05[j]) + ' to ' + valStr(S, j, q.q95[j]); return hh; }); }
}
if (typeof module !== 'undefined') module.exports = { kitLayout: kitLayout };
