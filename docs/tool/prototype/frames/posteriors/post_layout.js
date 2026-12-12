// The Posteriors layout on the kit (contract GD0-GD11, V14; D-240, D-241): what the model says about one recording, the
// misspecification check first. Everything here is CONTENT -- the panels' drawings and information, the parameters and
// their keys, the run steps and their computations (post_core.js), the presets, the model's names. The shell is the kit's.
// The data are ILLUSTRATIVE (post_data.py, seeded): a posterior that is a known Gaussian mixture in z = logit(u), so that
// its marginals, correlations and conditionals are consistent and the conditionals exact; an illustrative simulator for
// the predictive check. Pure ASCII.
function kitLayout(kit) {
  var D = kit.data, K = postCore(D), P = D.p, M = D.M, MOD = D.model;
  var FLAGCOL = function (S) { return S.C.role.flagged; };
  // ---------------------------------------------------------------- small helpers (formatting and coordinates only)
  function sig(v) { if (v === null || v === undefined || !isFinite(v)) return 'n/a'; var a = Math.abs(v); return a >= 100 ? FMT.num(v, 0) : a >= 10 ? FMT.num(v, 1) : a >= 1 ? FMT.num(v, 2) : a >= 0.01 ? FMT.num(v, 3) : v.toExponential(1); }
  var FMT = kit.fmt;   // U7: the kit's one formatter
  function unitOf(j) { return MOD[j].unit || ''; }
  function phys(S, j) { return !S.view || S.view.coord !== 'unit'; }
  function valStr(S, j, u) { return phys(S, j) ? sig(K.phys(u, j)) + (unitOf(j) ? ' ' + unitOf(j) : '') : FMT.num(u, 3); }
  function invPhys(v, j) { var m = MOD[j], lo = m.range[0], hi = m.range[1]; return m.log ? Math.log(v / lo) / Math.log(hi / lo) : (v - lo) / (hi - lo); }
  // an axis over [ua, ub] of the unit box of parameter j: in the unit box, or labelled in its physical values (on a log
  // scale for a log-scaled parameter, since u is then affine in the logarithm of the value)
  function axisOf(S, j, ua, ub, Dr, name) {
    if (!phys(S, j)) return { lo: ua, hi: ub, name: (name || S.pname(j)) + ' (0 to 1 scale)', unit: '' };
    var pa = K.phys(ua, j), pb = K.phys(ub, j), tk = MOD[j].log ? Dr.logTicks(pa, pb) : Dr.ticks(pa, pb, 4);
    if (MOD[j].log && tk.length < 3) tk = Dr.ticks(pa, pb, 4);
    var lab = tk.map(function (v) { return { v: invPhys(v, j), t: Dr.fmt(v, tk) }; }).filter(function (q) { return q.v >= ua - 1e-9 && q.v <= ub + 1e-9; });
    return { lo: ua, hi: ub, name: name || S.pname(j), unit: unitOf(j) + (MOD[j].log ? (unitOf(j) ? ', ' : '') + 'log scale' : ''), labels: lab, ticks: lab.map(function (q) { return q.v; }),
      fmt: function (u) { var best = lab[0]; lab.forEach(function (q) { if (Math.abs(q.v - u) < Math.abs(best.v - u)) best = q; }); return best.t; } }; }
  function text(ctx, s, x, y, o) { ctx.save(); ctx.font = o.font; ctx.fillStyle = o.col; ctx.textAlign = o.align || 'left'; ctx.textBaseline = o.base || 'middle'; ctx.fillText(s, x, y); ctx.restore(); }
  function res(S) { return S.results; }
  function dr(S) { return S.results.draws; }
  // ---------------------------------------------------------------- the steps' computations (never called by a drawing)
  function gateFor(ex, rows) { var g = D.gate, X = D.ex[ex], SZ = K.gateSize(g.alpha, g.n_null, g.level), sc = D.M * g.n_rank, crit = 1, c;
    for (c = 0; c <= sc; c++) if (K.pValue(c, g.null_c) < g.alpha) { crit = c / sc; break; }
    var win = rows.map(function (w) { var cc = X.gate_c[w], p = K.pValue(cc, g.null_c), q = X.windows[w]; return { w: w, c: q.c, k: q.k, t0: q.t0, T: cc / sc, p: p, flag: p < g.alpha }; });
    var nf = win.filter(function (q) { return q.flag; }).length, share = rows.length ? nf / rows.length : 0;
    return { win: win, nFlag: nf, n: rows.length, share: share, size: SZ, tCrit: crit, flagged: share > SZ.size_hi, below: share < SZ.size_lo, nullT: g.null_c.map(function (q) { return q / sc; }), alpha: g.alpha, level: g.level }; }
  function summaries(r, bins) { var hist = [], h2 = {}, lim = [], a, b;
    for (a = 0; a < P; a++) { var col = K.col(r.pooled, a), lo = Math.min.apply(null, col), hi = Math.max.apply(null, col), pad = 0.05 * (hi > lo ? hi - lo : 0.01);
      lim.push([Math.max(0, lo - pad), Math.min(1, hi + pad)]); hist.push(K.hist(col, bins, 0, 1, true)); }
    // the 2-D histograms of every pair over the draws' padded ranges (20 x 20 bins), for the pairs and the conditionals
    for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) { var A = lim[a], B = lim[b], xs = K.col(r.pooled, a).map(function (v) { return (v - A[0]) / (A[1] - A[0]); }), ys = K.col(r.pooled, b).map(function (v) { return (v - B[0]) / (B[1] - B[0]); });
      h2[a + ',' + b] = K.hist2(xs, ys, 20); }
    var spread = r.order.map(function (q) { var med = r.members.map(function (m) { return m.q50[q]; }); return (Math.max.apply(null, med) - Math.min.apply(null, med)) / Math.max(1e-12, r.S.q95[q] - r.S.q05[q]); });
    // the prior's variance of each stiff / sloppy coordinate: (ln(hi / lo))^2 / 12 on a log axis, Var(log u) of a
    // uniform u on a positive linear axis is not used -- the coordinate there is ln(value) too (positive range), else 1/12
    var pv = MOD.map(function (m) { var lo = m.range[0], hi = m.range[1]; if (lo <= 0) return 1 / 12; if (m.log) return Math.pow(Math.log(hi / lo), 2) / 12;
      var n = 400, s = 0, s2 = 0; for (var i = 0; i < n; i++) { var v = Math.log(lo + (i + 0.5) / n * (hi - lo)); s += v; s2 += v * v; } return s2 / n - (s / n) * (s / n); });
    return { bins: bins, hist: hist, lim: lim, h2: h2, spread: spread, priorVar: pv, cov: K.coverage(r.ex), band: K.band() }; }
  // ---------------------------------------------------------------- the parameters chosen for the pairs and the conditionals (a view choice)
  function chosen(S, v) { v = v || S.view || {}; var r = dr(S), mode = v.pick || 'corr', n = +(v.n || 6), sel = MOD.map(function (m, j) { return S.sel[m.id] ? j : -1; }).filter(function (j) { return j >= 0; });
    if (mode === 'all') return r.order.slice();
    if (mode === 'sel') return r.order.filter(function (j) { return sel.indexOf(j) >= 0; });
    // the most correlated n: the pair with the largest |r|, then, one at a time, the parameter most correlated with those chosen
    var best = null, a, b; for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) if (!best || Math.abs(r.corr[a][b]) > Math.abs(r.corr[best[0]][best[1]])) best = [a, b];
    var out = best.slice(); while (out.length < Math.min(n, P)) { var nx = -1, nv = -1; for (a = 0; a < P; a++) { if (out.indexOf(a) >= 0) continue; var v = Math.max.apply(null, out.map(function (q) { return Math.abs(r.corr[a][q]); })); if (v > nv) { nv = v; nx = a; } } out.push(nx); }
    return r.order.filter(function (j) { return out.indexOf(j) >= 0; }); }
  var PICK = [{ id: 'pick', name: 'Parameters', options: [{ v: 'corr', label: 'The most correlated n' }, { v: 'sel', label: 'Those chosen (the list, or Marginals)' }, { v: 'all', label: 'All' }], default: 'corr' },
    { id: 'n', name: 'n', options: [2, 3, 4, 6, 8, 12, 16].map(function (k) { return { v: k, label: String(k) }; }), default: 6 }];
  // the parameters' chooser of a grid panel (kit 2026-12-02 (2): a popover with a count, actions and a list, beside the panel)
  var NS = [2, 3, 4, 6, 8, 12, 16];
  function viewOf(S, pid) { return (S.views && S.views[pid]) || {}; }
  function pickPop(pid, title) { return { id: 'pick-' + pid, title: title, width: 260,
    blocks: [{ kind: 'text', text: function (S) { if (!S.results.draws) return P + ' parameters; the list is ordered after a run'; var v = viewOf(S, pid), k = chosen(S, v).length, m = v.pick || 'corr';
        return k + ' of ' + P + ' shown: ' + (m === 'all' ? 'all' : m === 'sel' ? 'those chosen here' : 'the most correlated ' + (+(v.n || 6))); } },
      { kind: 'actions', buttons: [
        { id: 'all', label: 'All', title: 'Show every parameter', do: function (k) { k.setView(pid, 'pick', 'all'); } },
        { id: 'none', label: 'None', title: 'Clear the choice, then pick parameters in the list', do: function (k) { k.select([], 'set'); k.setView(pid, 'pick', 'sel'); } },
        { id: 'corr', label: 'Most correlated', title: 'The most correlated n (n in the buttons beside)', do: function (k) { k.setView(pid, 'pick', 'corr'); } },
        { id: 'fewer', label: 'n \u2212 1', title: 'One step fewer in "the most correlated n"', dis: function (S) { return +(viewOf(S, pid).n || 6) <= NS[0]; }, do: function (k) { var n = +(viewOf(k.state(), pid).n || 6), i = NS.indexOf(n); k.setView(pid, 'n', NS[Math.max(0, i - 1)]); k.setView(pid, 'pick', 'corr'); } },
        { id: 'more', label: 'n + 1', title: 'One step more in "the most correlated n"', dis: function (S) { return +(viewOf(S, pid).n || 6) >= NS[NS.length - 1]; }, do: function (k) { var n = +(viewOf(k.state(), pid).n || 6), i = NS.indexOf(n); k.setView(pid, 'n', NS[Math.min(NS.length - 1, i + 1)]); k.setView(pid, 'pick', 'corr'); } }] },
      { kind: 'list', rows: function (S) { var ord = S.results.draws ? dr(S).order : MOD.map(function (m, j) { return j; }), on = S.results.draws ? chosen(S, viewOf(S, pid)) : [];
        return ord.map(function (j) { var sh = on.indexOf(j) >= 0; return { id: MOD[j].id, color: sh ? S.C.accent : S.C.hair2, name: S.pname(j), value: sh ? 'shown' : '',
          onClick: function (k, e) { var S2 = k.state(), v = viewOf(S2, pid); if ((v.pick || 'corr') !== 'sel') k.select(chosen(S2, v).map(function (q) { return MOD[q].id; }), 'set');
            k.select([MOD[j].id], e && e.altKey ? 'remove' : 'toggle'); k.setView(pid, 'pick', 'sel'); } }; }); } }] }; }
  var COORD = { id: 'coord', name: 'Coordinates', options: [{ v: 'phys', label: 'Physical units' }, { v: 'unit', label: '0 to 1 scale' }], default: 'phys' };
  // ---------------------------------------------------------------- a grid of cells (the pairs, the conditionals): cells scaled to fit
  function gridGeo(r, k, leg) { var L = 54, T = 8, B = 58, R = leg ? 70 : 10, cell = Math.max(6, Math.floor(Math.min((r.w - L - R) / k, (r.h - T - B) / k)));
    return { L: r.x + L, T: r.y + T, cell: cell, gap: cell >= 14 ? 3 : 1, k: k }; }
  function gridNames(ctx, g, js, S, Dr) { var every = Math.max(1, Math.ceil(14 / g.cell)), f = Dr.font(S, Math.max(8.5, Math.min(10.5, g.cell / 3))), shown = [];
    js.forEach(function (j, i) { if (i % every) return; var c = g.L + i * g.cell + (g.cell - g.gap) / 2, y = g.T + i * g.cell + (g.cell - g.gap) / 2;
      ctx.save(); ctx.font = f; ctx.fillStyle = S.C.ink; ctx.textBaseline = 'middle'; ctx.textAlign = 'right'; var s = S.pname(j); while (s.length > 3 && ctx.measureText(s).width > 50) s = s.slice(0, -1);
      ctx.fillText(s, g.L - 5, y); ctx.translate(c, g.T + g.k * g.cell + 4); ctx.rotate(-Math.PI / 2); ctx.textAlign = 'right'; ctx.fillText(s, 0, 0); ctx.restore(); shown.push(s); });
    // the grid's two axes: the parameters (each cell over the draws' range of its parameter, written on hover and in the inset)
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: { name: 'parameter (each cell over the draws\u2019 range)', unit: '', ticks: shown, line: true }, y: { name: 'parameter', unit: '', ticks: shown, line: true } });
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
  // ---------------------------------------------------------------- the layout
  return {
    id: 'posteriors', name: 'Posteriors', section: 'inference', configPath: 'project/sbitool.json',
    topbar: { subject: { name: 'Recording', default: D.subject, options: D.subjects } },
    // GD11, D-241: the names are data of the loaded model (here the placeholder model of the frame's data)
    model: { name: D.model_name, placeholder: true, parameters: MOD.map(function (m) { return { id: m.id, name: m.name, symbol: m.symbol, unit: m.unit, range: m.range.slice() }; }) },
    params: [
      { id: 'span_a', name: 'Span, start', unit: 's', kind: 'float', range: [0, D.T_rec], default: 0, step: 0.01, explain: { plain: "Where in the recording the inference starts: only windows that lie wholly after this time are used.", formal: "The span [t_a, t_b] in seconds selects the windows w with t_a <= t_{0,w} and t_{0,w} + T_w <= t_b, where t_{0,w} is a window's start and T_w = 2.56 s its length; t_a is this value." }, key: 'inference.span.start_s' },
      { id: 'span_b', name: 'Span, end', unit: 's', kind: 'float', range: [0, D.T_rec], default: D.T_rec, step: 0.01, explain: { plain: "Where in the recording the inference ends: only windows that end before this time are used.", formal: "t_b in the span [t_a, t_b] (seconds): a window w is used when t_{0,w} + T_w <= t_b, with t_{0,w} its start and T_w = 2.56 s its length." }, key: 'inference.span.end_s' },
      { id: 'n_post', name: 'Draws per window', unit: 'draws', kind: 'int', step: 10, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }, { v: 200, label: '200' }], default: 100, range: [50, 200], explain: { plain: "How many parameter sets are drawn from each window's posterior: more draws give smoother pictures and steadier numbers, and take longer.", formal: "n_{post} draws theta^{(s)} ~ q(theta | x_w), s = 1..n_{post}, for each window w, split equally over the M = 5 networks of the ensemble (n_{post} / M from each); every summary is computed from these draws." }, key: 'inference.n_post' },
      { id: 'seed', name: 'Seed of the draws', unit: '', kind: 'int', range: [0, 99999], default: 4242, step: 1, explain: { plain: "The starting point of the random draws: the same seed gives the same draws, so a result can be reproduced exactly.", formal: "The integer seed of the pseudo-random generator from which every draw theta^{(s)} is made; equal seeds and settings give identical draws." }, key: 'inference.seed' },
      { id: 'bins', name: 'Bins of the marginals', unit: '', kind: 'int', range: [10, 60], default: 25, step: 1, explain: { plain: "How finely the marginals are cut into bars: more bins show more detail, fewer bins are less noisy.", formal: "The number B of equal bins over each parameter's prior range [0, 1] (in the unit coordinate u) in which the histograms of the pooled draws are counted." }, key: 'inference.summaries.bins' },
      { id: 'cond_point', name: 'Conditioning point', unit: '', kind: 'choice', options: [{ v: 'median', label: 'The median draw' }, { v: 'draw', label: 'A chosen draw' }], default: 'median', explain: { plain: "Which posterior draw the other parameters are fixed at when the conditionals are drawn: the most typical draw, or one you choose.", formal: "The conditioning point theta* of q(theta_i | theta*_{-i}, x): either the median draw (the draw nearest, in standardised z = logit(u), to the componentwise median of the draws) or the draw of index d chosen below." }, key: 'inference.conditional.point' },
      { id: 'cond_draw', name: 'The chosen draw', unit: '', kind: 'int', range: [0, 8799], default: 0, step: 1, explain: { plain: "The number of the draw to condition on, when \"a chosen draw\" is the conditioning point.", formal: "The index d (0-based, over the pooled draws of the span) of theta* = theta^{(d)}; when d is at or beyond the number of draws the last draw is used." }, key: 'inference.conditional.draw' },
      { id: 'cond_n', name: 'Conditioning draws for the matrix', unit: 'draws', kind: 'int', range: [5, 60], default: 20, step: 1, explain: { plain: "How many posterior draws the conditional correlations are averaged over: more draws give a steadier average.", formal: "n in rho^{c}_{ij} = (1/n) sum_{s=1..n} corr(z_i, z_j | z^{(s)}_{-ij}), the conditional correlation in z = logit(u) averaged over n conditioning draws z^{(s)} taken at random (seeded) from the posterior." }, key: 'inference.conditional.n_draws' },
      { id: 'cond_grid', name: 'Grid of the conditionals', unit: 'points per axis', kind: 'int', range: [16, 48], default: 32, step: 1, explain: { plain: "How many points each conditional curve and picture is computed at: more points are smoother and slower.", formal: "G, the number of grid points per axis on which the conditional densities q(theta_i | theta*_{-i}, x) (G points) and q(theta_i, theta_j | theta*_{-ij}, x) (G x G points) are evaluated, over each parameter's range of the draws." }, key: 'inference.conditional.grid' },
      { id: 'ppc_n', name: 'Simulated windows', unit: 'windows', kind: 'int', step: 10, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }], default: 100, range: [10, 100], explain: { plain: "How many windows are simulated from posterior draws for the predictive check: more give a surer comparison and take longer on the cluster.", formal: "n simulations x^{(s)} ~ p_{sim}(x | theta^{(s)}), theta^{(s)} ~ q(theta | x_w), s = 1..n, at the reference window w; the band is their 5 %, 50 % and 95 % quantiles per bin and each feature's distribution is taken over them." }, key: 'inference.ppc_draws' },
      { id: 'ppc_alpha', name: 'Tail level of a feature', unit: '', kind: 'float', step: 0.01, options: [{ v: 0.01, label: '0.01' }, { v: 0.05, label: '0.05' }, { v: 0.1, label: '0.10' }], default: 0.05, range: [0.01, 0.2], explain: { plain: "How unusual a feature of the recording must be, compared with the simulations, to be flagged.", formal: "The level alpha of the two-sided empirical tail probability p = min(1, 2 min(1 + #{f(x^{(s)}) <= f(x_w)}, 1 + #{f(x^{(s)}) >= f(x_w)}) / (1 + n)), with f a feature, x_w the recording's window and n the number of simulations; a feature is flagged when p < alpha." }, key: 'inference.ppc.alpha' }],
    steps: [
      { id: 'windows', name: 'Windows of the span', short: 'Windows', group: 'inf', needs: [], params: ['span_a', 'span_b'], route: 'both', ms: 500,
        compute: function (Pv) { var span = [Pv.span_a, Pv.span_b]; return { span: span, rows: K.windowsIn(span) }; } },
      { id: 'draws', name: 'Posterior draws', short: 'Posterior draws', group: 'inf', needs: ['windows'], params: ['n_post', 'seed'], route: 'both', ms: 2000,
        compute: function (Pv, data, R, ex) { return K.infer(ex, Pv.seed, Pv.n_post, R.windows.span); } },
      { id: 'summaries', name: 'Summaries', short: 'Summaries', group: 'inf', needs: ['draws'], params: ['bins'], route: 'both', ms: 800,
        compute: function (Pv, data, R) { return summaries(R.draws, Pv.bins); } },
      { id: 'cond', name: 'Conditional distributions', short: 'Conditionals', group: 'inf', needs: ['draws'], params: ['cond_point', 'cond_draw', 'cond_n', 'cond_grid'], route: 'both', ms: 2200,
        compute: function (Pv, data, R, ex) { return K.conditional(R.draws, ex, { point: Pv.cond_point, draw: Pv.cond_draw, grid: Pv.cond_grid, n: Pv.cond_n, seed: R.draws.seed }); } },
      { id: 'gate', name: 'Misspecification check', short: 'Misspecification', group: 'chk', needs: ['windows'], params: [], route: 'both', ms: 700,
        compute: function (Pv, data, R, ex) { return gateFor(ex, R.windows.rows); } },
      { id: 'ppc', name: 'Posterior predictive check', short: 'Predictive check', group: 'chk', needs: ['draws'], params: ['ppc_n', 'ppc_alpha'], route: 'hpc', needsWhat: 'the simulator, which runs on the cluster: choose the HPC route, then load its results.', ms: 1500,
        compute: function (Pv, data, R, ex) { var q = K.ppc(ex, Pv.ppc_n); q.alpha = Pv.ppc_alpha; return q; } }],
    stepGroups: [{ id: 'inf', name: 'Inference', links: [] }, { id: 'chk', name: 'Checks', links: [] }],
    popovers: [pickPop('pairs', 'Parameters of the pairs'), pickPop('cond', 'Parameters of the conditionals'),
      { id: 'win-detail', title: 'The selected window', width: 340,
        blocks: [{ kind: 'text', text: function (S) { var w = selWin(S); if (!S.results.summaries) return 'no results yet'; if (w === null) return 'no window selected: the first of the span'; var q = D.ex.well.windows[w], G = S.results.gate, g = G ? G.win.filter(function (x) { return x.w === w; })[0] : null;
            return 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + ', ' + FMT.num(q.t0, 2) + ' s' + (g ? ', gate p ' + FMT.num(g.p, 3) + (g.flag ? ' (flagged)' : '') : ''); } },
          { kind: 'canvas', selects: false, height: function (S, w) { return Math.round(w * 0.55); }, draw: function (ctx, r, S, Dr) { return S.results.summaries ? drawWindow1(ctx, r, S, Dr) : drawTrace(ctx, r, S, Dr); } }] }],
    example: { name: 'Example', default: 'well', options: [{ id: 'well', label: 'Well specified' }, { id: 'mis', label: 'Misspecified' }] },
    presets: [
      { id: 'verdict', title: 'Overview', arrangement: 'side2-two', slots: { s1: 'misspec', s2: 'window1', s3: 'marginals', s4: 'windows' } },
      { id: 'structure', title: 'Structure', min: 1, arrangement: 'side-two', slots: { s1: 'corr', s2: 'pairs', s3: 'sloppy' } },
      { id: 'conditional', title: 'Conditionals', min: 1, arrangement: 'side-main', slots: { s1: 'ccorr', s2: 'cond' } },
      { id: 'predictive', title: 'Predictive check', min: 1, arrangement: 'main-strip', slots: { s1: 'ppc', s2: 'windows' } },
      { id: 'ensemble', title: 'Ensemble and calibration', min: 2, arrangement: 'two-columns', slots: { s1: 'members', s2: 'local' } }],
    time: { T: D.T_rec, unit: 's', def: [0, D.T_rec], minLen: D.tw, play: false,
      activity: function () { return D.ifr; },
      kinds: { window: { color: function (C) { return C.role.window; } }, flagged: { color: function (C) { return C.role.flagged; } } },
      marks: function (S) { var g = S.results.gate, fl = {}; if (g) g.win.forEach(function (q) { if (q.flag) fl[q.w] = true; });
        return D.ex.well.windows.map(function (q, w) { return { id: 'w' + w, t0: q.t0, t1: q.t0 + D.tw, kind: fl[w] ? 'flagged' : 'window', name: 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + (fl[w] ? ', flagged by the gate' : '') }; }); } },
    problems: function (S) { var out = [], Pv = S.params, rows = K.windowsIn([Pv.span_a, Pv.span_b]);
      // U4: the frame's data hold one recording of the illustrative project; the others are listed but have no data here
      if (S.subject && S.subject !== D.subject) out.push({ id: 'no-data', severity: 'refuse', name: 'No data in this frame', line: S.subject + ': this frame holds the posteriors of ' + D.subject + ' only', cause: 'span_a',
        what: 'The illustrative data of this frame were made for ' + D.subject + '; ' + S.subject + ' is a recording of the project without data here.', why: 'The run refuses it: there is nothing to infer from.', fixes: [{ label: 'Choose ' + D.subject + ' in the top bar.', text: true }] });
      if (Pv.span_b <= Pv.span_a) out.push({ id: 'span-order', severity: 'refuse', name: 'The span ends before it starts', line: 'end ' + FMT.num(Pv.span_b, 2) + ' s, start ' + FMT.num(Pv.span_a, 2) + ' s', cause: 'span_b',
        what: 'The span\u2019s end lies at or before its start.', why: 'The run refuses it: no window can lie inside.', fixes: [{ label: 'The whole recording', patch: { span_a: 0, span_b: D.T_rec } }] });
      else if (!rows.length) out.push({ id: 'no-window', severity: 'refuse', name: 'No whole window in the span', line: 'a window is ' + FMT.num(D.tw, 2) + ' s long', cause: 'span_a',
        what: 'The span ' + FMT.num(Pv.span_a, 2) + ' to ' + FMT.num(Pv.span_b, 2) + ' s holds no whole window of ' + FMT.num(D.tw, 2) + ' s; only windows that lie wholly inside the span are used.',
        why: 'The inference refuses it (the session\u2019s "no window" refusal).', fixes: [{ label: 'The whole recording', patch: { span_a: 0, span_b: D.T_rec } }, { label: 'Or widen the span to ' + FMT.num(D.tw, 2) + ' s or more in the Run panel.', text: true }] });
      var T = S.time; if (T && (Math.abs(T.a - Pv.span_a) > 0.005 || Math.abs(T.b - Pv.span_b) > 0.005)) out.push({ id: 'nav-span', severity: 'advice', name: 'The navigator shows another range', line: FMT.num(T.a, 2) + ' to ' + FMT.num(T.b, 2) + ' s; the span is ' + FMT.num(Pv.span_a, 2) + ' to ' + FMT.num(Pv.span_b, 2) + ' s', cause: 'span_a',
        what: 'The time navigator\u2019s window and the span of the inference differ.', why: 'Advice: the run uses the span; the navigator only chooses what the panels show.',
        fixes: [{ label: 'Use the navigator\u2019s range as the span', patch: { span_a: Math.round(T.a * 100) / 100, span_b: Math.round(T.b * 100) / 100 } }] });
      if (Pv.cond_point === 'draw') { var nd = rows.length * Pv.n_post; if (Pv.cond_draw >= nd && nd) out.push({ id: 'cond-draw', severity: 'advice', name: 'The chosen draw is beyond the draws', line: 'draw ' + Pv.cond_draw + ' of ' + nd, cause: 'cond_draw',
        what: 'The run will make ' + nd + ' draws; draw ' + Pv.cond_draw + ' does not exist.', why: 'Advice: the step takes the last draw instead.', fixes: [{ label: 'Take the first draw', patch: { cond_draw: 0 } }] }); }
      return out; },
    railPages: [{ kind: 'model', rows: function (S) { var cd = (kit.project && kit.project.model && kit.project.model.card) || { rows: [], networks: [] };   // U4: the model card is the kit's
      return [{ head: true, k: cd.title || 'The model' }].concat(cd.rows.map(function (r) { return { k: r[0], v: r[1] }; })).concat([{ head: true, k: 'The ensemble' }]).concat((cd.networks || []).map(function (n) { return { k: n.name, v: 'gate weight ' + FMT.num(n.gate, 2) }; })).concat([
      { k: 'batch rows', v: D.batch_rows + ' windows: the model\u2019s own value, not a setting (another split of the windows would change the draws, not the distribution they come from)' },
      { head: true, k: 'The gate' }, { k: 'alpha', v: String(D.gate.alpha) }, { k: 'null rows', v: String(D.gate.n_null) }, { k: 'rank rows', v: String(D.gate.n_rank) }, { k: 'size band level', v: String(D.gate.level) },
      { head: true, k: 'The recording' }, { k: 'file', v: D.subject + '.h5' }, { k: 'duration', v: FMT.num(D.T_rec, 2) + ' s' }, { k: 'windows', v: D.n + ' (' + D.C + ' subregions x ' + D.K + ', ' + FMT.num(D.tw, 2) + ' s each)' }]); } }],
    cards: [],
    panels: [
      // -------------------------------------------------------------- the misspecification check
      { id: 'misspec', title: 'Misspecification check', shape: 'free', step: 'gate', params: [],
        status: function (S) { var G = S.results.gate; if (!G) return null; var band = FMT.num(100 * G.size.size_lo, 1) + ' to ' + FMT.num(100 * G.size.size_hi, 1) + ' %';
          return G.flagged ? { kind: 'flag', reason: 'Flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + FMT.num(100 * G.share, 1) + ' %) lie beyond the null, above the ' + band + ' a calibrated gate flags. Every posterior panel carries the mark.' }
            : { kind: 'ok', reason: G.nFlag + ' of ' + G.n + ' windows flagged (' + FMT.num(100 * G.share, 1) + ' %), ' + (G.below ? 'below' : 'within') + ' the ' + band + ' a calibrated gate flags.' }; },
        legend: function (S) { return [{ name: 'simulated windows (the null)', color: S.C.role.simulations, form: 'band' }, { name: 'this recording\u2019s windows', color: S.C.role.chosen, form: 'dot' }, { name: 'flagged', color: S.C.role.flagged, form: 'dot' }, { name: 'a calibrated gate\u2019s share', color: S.C.accent2, form: 'band' }]; },
        draw: function (ctx, r, S, Dr) { var G = S.results.gate, C = S.C, hits = [], bins = 20, cnt = new Array(bins).fill(0);
          G.nullT.forEach(function (t) { cnt[Math.min(bins - 1, Math.floor(t * bins))]++; });
          var shareH = Math.min(96, r.h * 0.3), p1 = Dr.plot({ x: r.x, y: r.y, w: r.w, h: r.h - shareH }, { top: 22, bottom: 46 }), ymax = Math.max.apply(null, cnt) * 1.1;
          var A = Dr.axes(ctx, p1, { x: { lo: 0, hi: 1, name: 'gate statistic T', unit: '' }, y: { lo: 0, hi: ymax, name: 'simulated windows per bin', unit: 'count' } }, S);
          ctx.save(); ctx.fillStyle = C.sim(0.75); cnt.forEach(function (c, i) { var x0 = A.sx(i / bins), x1 = A.sx((i + 1) / bins), y = A.sy(c); ctx.fillRect(x0 + 0.5, y, x1 - x0 - 1, p1.y + p1.h - y); }); ctx.restore();
          ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(A.sx(G.tCrit), p1.y); ctx.lineTo(A.sx(G.tCrit), p1.y + p1.h); ctx.stroke(); ctx.restore();
          text(ctx, 'p < ' + G.alpha, A.sx(G.tCrit) - 4, p1.y + 8, { font: Dr.font(S, 10), col: C.ink, align: 'right' });
          var yr = p1.y + p1.h - 9; G.win.forEach(function (q) { var x = A.sx(q.T); ctx.save(); ctx.fillStyle = q.flag ? Dr.flagged(S) : C.role.chosen; ctx.beginPath(); ctx.arc(x, yr, 2.6, 0, 6.2832); ctx.fill(); ctx.restore();
            hits.push({ x0: x - 4, x1: x + 4, y0: yr - 16, y1: yr + 4, id: 'w' + q.w, text: 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + ': T ' + FMT.num(q.T, 3) + ', p ' + FMT.num(q.p, 3) + (q.flag ? ': flagged, p below ' + G.alpha : '') }); });
          // the share flagged against the size band of a calibrated gate
          var smax = Math.max(20, Math.ceil((Math.max(G.share, G.size.size_hi) * 100 + 5) / 10) * 10), p2 = { x: p1.x, y: r.y + r.h - shareH + 26, w: p1.w, h: 16 };
          var A2 = Dr.axes(ctx, p2, { x: { lo: 0, hi: smax, name: 'share of windows flagged', unit: '%' } }, S);
          ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.35; ctx.fillRect(A2.sx(100 * G.size.size_lo), p2.y, A2.sx(100 * G.size.size_hi) - A2.sx(100 * G.size.size_lo), p2.h); ctx.globalAlpha = 1;
          ctx.fillStyle = G.flagged ? Dr.flagged(S) : C.role.chosen; ctx.beginPath(); ctx.arc(A2.sx(100 * G.share), p2.y + p2.h / 2, 4, 0, 6.2832); ctx.fill(); ctx.restore();
          hits.push({ x0: A2.sx(100 * G.share) - 6, x1: A2.sx(100 * G.share) + 6, y0: p2.y - 12, y1: p2.y + p2.h, id: 'share', text: G.nFlag + ' of ' + G.n + ' windows flagged (' + FMT.num(100 * G.share, 1) + ' %); a calibrated gate: ' + FMT.num(100 * G.size.size_lo, 1) + ' to ' + FMT.num(100 * G.size.size_hi, 1) + ' %' });
          return hits; },
        info: { result: function (S) { var G = S.results.gate, band = FMT.num(100 * G.size.size_lo, 1) + ' to ' + FMT.num(100 * G.size.size_hi, 1) + ' %';
            return G.flagged ? 'Flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + FMT.num(100 * G.share, 1) + ' %) lie beyond the null, above the ' + band + ' that a calibrated gate flags on simulated windows. The simulator may not produce these data: read every posterior with caution.'
              : 'Not flagged: ' + G.nFlag + ' of ' + G.n + ' windows (' + FMT.num(100 * G.share, 1) + ' %) lie beyond the null, ' + (G.below ? 'below' : 'within') + ' the ' + band + ' that a calibrated gate flags on simulated windows.'; },
          what: { plain: 'Before reading a posterior, check that the recording looks like what the simulator produces. Each window gets a statistic T that measures how far its embedding lies from the simulated ones; the bars show T for simulated windows, where nothing is wrong by construction. A window whose T lies beyond almost all of them is flagged.',
            formal: 'T(x) = (1/M) sum_{m} r_{m}(x), r_{m} the rank of the member-m kernel statistic among N_{rank} reference rows; p(x) = (1 + #{T_{null} >= T(x)}) / (1 + N_{null}); flagged when p < alpha. The share flagged is read against the size band: Beta(k, N_{null} + 1 - k), k = ceil(alpha (N_{null} + 1)) - 1, its central interval at the band\u2019s level.' },
          read: ['A good result: a few windows flagged by chance, their share inside the band (a calibrated gate flags about alpha of simulated windows).', 'A share above the band means the recording, or a stretch of it, is unlike every simulation: the posteriors there can be silently wrong. The flagged windows are marked in the windows panel and on the time navigator.',
            'A pass does not prove the model right: it says only that the embedding sees nothing unusual. A share below the band is not a problem.'],
          estimator: 'the gate of the tool\u2019s inference (kernel two-sample statistic per member, ranked, averaged over the members)', code: 'hpc/pipeline/evaluation/ev_gate.py gate; ev_rec_metrics.py gate_size; post_layout.js gateFor', keys: 'infer(): gate.alpha, gate.n_flagged, gate.share_flagged, gate.flag, gate.p; window_posteriors(): gate_T, gate_p, flag',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.4 "Checking for model misspecification" (out-of-distribution detection in the embedding\u2019s space).' }, { tag: 'kb', text: 'Schmitt et al., sec. 3.4, Fig. 8a.' }, { tag: 'docs', text: 'The pipeline\u2019s gate (npe_misspec.py) and its size band (ev_rec_metrics.py, R9 and R10).' }] } },
      // -------------------------------------------------------------- the marginals
      { id: 'marginals', title: 'Marginals', shape: 'free', step: 'summaries', params: ['bins'], selects: true,
        contentHeight: function (S, w) { return w >= 560 ? 0 : 20 + 36 + P * 12; },   // the split view (rows and the focus) keeps its box; the rows alone scroll below 12 px a row
        count: function (S) { var n = MOD.filter(function (m) { return S.sel[m.id]; }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'order', name: 'Order', options: [{ v: 'contr', label: 'By contraction' }, { v: 'model', label: 'As the model lists them' }], default: 'contr' }, COORD],
        status: function (S) { return markOf(S); },
        draw: function (ctx, r, S, Dr) { var R = dr(S), Sm = S.results.summaries, C = S.C, hits = [], ord = S.view.order === 'model' ? R.order.slice().sort(function (a, b) { return a - b; }) : R.order;
          var split = r.w >= 560, ow = split ? Math.round(r.w * 0.52) : r.w, top = 20, bottom = 36, avail = r.h - top - bottom, rh = Math.min(22, avail / P), labW = 84, numW = 40;
          var p = { x: r.x + labW, y: r.y + top, w: ow - labW - numW - 8, h: rh * P };
          var A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } }, S);
          text(ctx, 'contraction', r.x + ow - 4, r.y + 13, { font: Dr.font(S, 10), col: C.muted, align: 'right' });
          var focus = MOD.map(function (m, j) { return S.sel[m.id] ? j : -1; }).filter(function (j) { return j >= 0; }), fj = focus.length ? focus[focus.length - 1] : R.order[0];
          ord.forEach(function (j, i) { var y = r.y + top + i * rh, h = Sm.hist[j], hm = Math.max.apply(null, h) || 1, bw = p.w / h.length, mid = y + rh / 2, on = !!S.sel[MOD[j].id];
            if (on) { ctx.fillStyle = C.role.selection; ctx.globalAlpha = 0.18; ctx.fillRect(r.x, y, ow, rh); ctx.globalAlpha = 1; }
            if (rh >= 9) text(ctx, S.pname(j), r.x + 4, mid, { font: Dr.font(S, Math.min(10.5, rh - 1)), col: C.ink });
            ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.35; h.forEach(function (c, k) { var hh = c / hm * (rh - 3); if (hh > 0) ctx.fillRect(p.x + k * bw, y + rh - 1 - hh, bw, hh); }); ctx.globalAlpha = 1;
            ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(A.sx(R.S.q05[j]), y + rh - 2); ctx.lineTo(A.sx(R.S.q95[j]), y + rh - 2); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(A.sx(R.S.q50[j]), y + 2); ctx.lineTo(A.sx(R.S.q50[j]), y + rh - 1); ctx.stroke(); ctx.restore();
            if (rh >= 9) text(ctx, FMT.num(R.S.contraction[j], 2), r.x + ow - 4, mid, { font: Dr.mono(Math.min(10, rh - 1)), col: C.ink, align: 'right' });
            hits.push({ x0: r.x, x1: r.x + ow, y0: y, y1: y + rh, id: MOD[j].id, text: S.pname(j) + ': median ' + valStr(S, j, R.S.q50[j]) + ', 90 % interval ' + valStr(S, j, R.S.q05[j]) + ' to ' + valStr(S, j, R.S.q95[j]) + ', contraction ' + FMT.num(R.S.contraction[j], 2) + ' (click to select)' }); });
          if (!split) return hits;
          // the focus: the last parameter selected (else the most constrained): its density over the prior's range, the prior, the median, the 90 % interval
          var hist = Sm.hist[fj], pf = Dr.plot({ x: r.x + ow + 4, y: r.y, w: r.w - ow - 4, h: r.h }, { top: 26, bottom: 36, left: 50 }), dmax = Math.max(1.3, Math.max.apply(null, hist)) * 1.08;
          var Af = Dr.axes(ctx, pf, { x: axisOf(S, fj, 0, 1, Dr, S.pname(fj) + ' (n = ' + R.pooled.length + ' draws)'), y: { lo: 0, hi: dmax, name: 'density', unit: 'per prior range' } }, S);
          ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.14; ctx.fillRect(Af.sx(R.S.q05[fj]), pf.y, Af.sx(R.S.q95[fj]) - Af.sx(R.S.q05[fj]), pf.h); ctx.globalAlpha = 0.75;
          var bw2 = pf.w / hist.length; hist.forEach(function (v, k) { var y = Af.sy(v); if (v > 0) ctx.fillRect(pf.x + k * bw2 + 0.5, y, bw2 - 1, pf.y + pf.h - y); }); ctx.globalAlpha = 1;
          ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(pf.x, Af.sy(1)); ctx.lineTo(pf.x + pf.w, Af.sy(1)); ctx.stroke();
          ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(Af.sx(R.S.q50[fj]), pf.y); ctx.lineTo(Af.sx(R.S.q50[fj]), pf.y + pf.h); ctx.stroke(); ctx.restore();
          text(ctx, 'prior', pf.x + pf.w - 2, Af.sy(1) - 7, { font: Dr.font(S, 10), col: C.muted, align: 'right' });
          return hits; },
        legend: function (S) { return [{ name: 'draws', color: S.C.accent, form: 'band' }, { name: '90 % interval and median', color: S.C.ink, form: 'line' }, { name: 'prior', color: S.C.muted, form: 'line' }]; },
        info: { result: function (S) { var R = dr(S), narrow = R.order.filter(function (q) { return R.S.q95[q] - R.S.q05[q] < 0.25; }), loose = R.order.filter(function (q) { return R.S.contraction[q] < 0.4; });
            return narrow.length + ' of ' + P + ' parameters have a 90 % interval narrower than a quarter of the prior\u2019s range' + (loose.length ? '; ' + loose.map(function (q) { return S.pname(q); }).join(', ') + (loose.length === 1 ? ' stays' : ' stay') + ' close to the prior (contraction below 0.4).' : '; none stays close to the prior.'); },
          what: { plain: 'For each parameter, where the posterior puts it within the range the prior allowed: a narrow histogram means the recording fixes the parameter, a flat one that it leaves it free. Rows are ordered by contraction; click rows to select parameters (the pairs and the conditionals can show the selection). The right side shows the last selected parameter in its own units.',
            formal: 'The pooled posterior is the mixture over the windows w of the span, q(theta | x_{1..n}) = (1/n) sum_{w} q(theta | x_{w}), each window weighing the same; its median and 90 % interval [q_{0.05}, q_{0.95}]; contraction c_{k} = 1 - Var_{q}[u_{k}] / Var_{prior}[u_{k}], u_{k} in the unit box, Var_{prior} = 1/12.' },
          read: ['A contraction near 1: the data fix the parameter; near 0: the posterior is as wide as the prior.', 'A broad marginal does not mean the parameter is unimportant: it may be tuned together with others (see the pairs and the conditionals).', 'The pooled posterior describes where the windows put their mass; its width does not shrink with the number of windows and it is not the posterior of the culture given all its windows.'],
          estimator: 'quantiles of the pooled draws (numpy.quantile, linear); contraction from their variance (ddof 1)', code: 'post_core.js infer, summary; ev_rec_metrics.py well_summary (R4), window_summary', keys: 'infer(): parameters[j].pooled.q05, q50, q95',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.5, Fig. 10g (marginals ordered by their spread relative to the prior).' }, { tag: 'docs', text: 'The pipeline\u2019s pooling of the windows (the mixture over the well\u2019s windows, R4) and its contraction (R3).' }] } },
      // -------------------------------------------------------------- the pairs
      { id: 'pairs', title: 'Pairs', shape: 'free', step: 'summaries', min: 1, more: PICK.concat([COORD]),
        tools: [{ id: 'pick', icon: 'list', label: 'Parameters: choose those shown', opens: 'pick-pairs' }],
        count: function (S) { return S.results.draws ? chosen(S).length + ' parameters' : null; },
        status: function (S) { return markOf(S); },
        click: function (id, k) { if (/^cell:/.test(id)) k.hover(id); },
        draw: function (ctx, r, S, Dr) { var R = dr(S), Sm = S.results.summaries, C = S.C, js = chosen(S), k = js.length, g = gridGeo(r, k, true), hits = [], hmax = 1, i, j;
          if (k < 2) { text(ctx, 'Choose two parameters or more: the list beside the panel (its tool in the head).', r.x + r.w / 2, r.y + r.h / 2, { font: Dr.font(S, 11), col: S.C.muted, align: 'center' }); return []; }
          js.forEach(function (a, ia) { js.forEach(function (b, ib) { if (ib >= ia) return; var key = Math.min(a, b) + ',' + Math.max(a, b); Sm.h2[key].forEach(function (row) { row.forEach(function (v) { if (v > hmax) hmax = v; }); }); }); });
          for (i = 0; i < k; i++) for (j = 0; j < k; j++) { var a = js[i], b = js[j], x = g.L + j * g.cell, y = g.T + i * g.cell, s = g.cell - g.gap;
            if (i === j) { var hs = Sm.hist[a], hm = Math.max.apply(null, hs) || 1, lo = Sm.lim[a][0], hi = Sm.lim[a][1], nb = hs.length; ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.7;
              for (var q = 0; q < nb; q++) { var u0 = q / nb, u1 = (q + 1) / nb; if (u1 < lo || u0 > hi) continue; var xa = x + Math.max(0, (u0 - lo) / (hi - lo)) * s, xb = x + Math.min(1, (u1 - lo) / (hi - lo)) * s, hh = hs[q] / hm * (s - 2); ctx.fillRect(xa, y + s - hh, Math.max(0.5, xb - xa), hh); }
              ctx.restore(); }
            else if (i > j) { var H = Sm.h2[Math.min(a, b) + ',' + Math.max(a, b)], nb2 = H.length, cw = s / nb2, xIsA = b < a;   // x: parameter b (column), y: parameter a (row)
              for (var m = 0; m < nb2; m++) for (var n = 0; n < nb2; n++) { var v = xIsA ? H[n][m] : H[m][n]; if (v < hmax * 0.02) continue; ctx.fillStyle = C.seq(v / hmax); ctx.fillRect(x + m * cw, y + s - (n + 1) * cw, Math.ceil(cw), Math.ceil(cw)); } }
            else { var rr = R.corr[a][b]; ctx.fillStyle = C.div((rr + 1) / 2); ctx.fillRect(x, y, s, s);
              if (g.cell >= 30) text(ctx, (rr < 0 ? '\u2212' : '') + FMT.num(Math.abs(rr), 2), x + s / 2, y + s / 2, { font: Dr.mono(Math.min(11, g.cell / 3.2)), col: Math.abs(rr) > 0.6 ? C.ground : C.ink, align: 'center' }); }
            ctx.save(); ctx.strokeStyle = C.hair; ctx.strokeRect(x + 0.5, y + 0.5, s - 1, s - 1); ctx.restore();
            hits.push({ x0: x, x1: x + s, y0: y, y1: y + s, id: 'cell:' + a + ',' + b, text: i === j ? S.pname(a) + ': ' + valStr(S, a, Sm.lim[a][0]) + ' to ' + valStr(S, a, Sm.lim[a][1]) : S.pname(b) + ' (across) and ' + S.pname(a) + ' (up): r = ' + FMT.num(R.corr[a][b], 2) + (i > j ? ' (click to enlarge)' : '') }); }
          gridNames(ctx, g, js, S, Dr);
          var bx = g.L + k * g.cell + 16; if (bx + 50 < r.x + r.w && !(typeof S.hov === 'string' && /^cell:\d+,\d+$/.test(S.hov) && S.hov.split(':')[1].split(',')[0] !== S.hov.split(',')[1])) { colorBar(ctx, bx, g.T + 18, Math.min(110, k * g.cell * 0.45), S, Dr, 0, hmax, C.seq, 'draws per cell'); colorBar(ctx, bx, g.T + 40 + Math.min(110, k * g.cell * 0.45) + 18, Math.min(90, k * g.cell * 0.35), S, Dr, -1, 1, function (t) { return C.div(t); }, 'r (in z)'); }
          var hv = typeof S.hov === 'string' && /^cell:/.test(S.hov) ? S.hov.slice(5).split(',').map(Number) : null;
          if (hv && hv[0] !== hv[1] && js.indexOf(hv[0]) >= 0 && js.indexOf(hv[1]) >= 0) { var A0 = hv[1], B0 = hv[0], key2 = Math.min(A0, B0) + ',' + Math.max(A0, B0), H2 = Sm.h2[key2], swap = A0 > B0;
            inset(ctx, r, S, Dr, A0, B0, { lim: Sm.lim, draw: function (c2, p, Ax) { var nb3 = H2.length, mx = 1; H2.forEach(function (row) { row.forEach(function (v) { if (v > mx) mx = v; }); });
              for (var m2 = 0; m2 < nb3; m2++) for (var n2 = 0; n2 < nb3; n2++) { var v2 = swap ? H2[n2][m2] : H2[m2][n2]; if (v2 < mx * 0.02) continue; c2.fillStyle = C.seq(v2 / mx);
                var ux0 = Sm.lim[A0][0] + (Sm.lim[A0][1] - Sm.lim[A0][0]) * m2 / nb3, ux1 = Sm.lim[A0][0] + (Sm.lim[A0][1] - Sm.lim[A0][0]) * (m2 + 1) / nb3, uy0 = Sm.lim[B0][0] + (Sm.lim[B0][1] - Sm.lim[B0][0]) * n2 / nb3, uy1 = Sm.lim[B0][0] + (Sm.lim[B0][1] - Sm.lim[B0][0]) * (n2 + 1) / nb3;
                c2.fillRect(Ax.sx(ux0), Ax.sy(uy1), Ax.sx(ux1) - Ax.sx(ux0) + 0.5, Ax.sy(uy0) - Ax.sy(uy1) + 0.5); } } }, S.pname(A0) + ' and ' + S.pname(B0) + ': r = ' + FMT.num(R.corr[A0][B0], 2)); }
          return hits; },
        info: { result: function (S) { var R = dr(S), js = chosen(S), best = null; if (js.length < 2) return js.length + ' parameter chosen: choose two or more.'; js.forEach(function (a, i) { js.forEach(function (b, k) { if (k <= i) return; var v = R.corr[a][b]; if (!best || Math.abs(v) > Math.abs(best.v)) best = { a: a, b: b, v: v }; }); });
            return js.length + ' parameters shown. ' + (Math.abs(best.v) >= 0.5 ? 'The strongest pair: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ', r = ' + FMT.num(best.v, 2) + (best.v < 0 ? ': they compensate each other.' : ': they move together.') : 'No strong pair among them: |r| at most ' + FMT.num(Math.abs(best.v), 2) + '.'); },
          what: { plain: 'Every pair of the chosen parameters: below the diagonal the 2-D marginal of the draws (darker where more draws fall), on the diagonal each parameter\u2019s own marginal, above it the correlation as a colour (blue negative, brown positive). Each cell spans the draws\u2019 range of its parameters. Click a cell below the diagonal to see it enlarged with its axes. Choose the parameters in the panel\u2019s view options: the most correlated n, those selected in Marginals, or all.',
            formal: 'Below the diagonal: the histogram of (theta_{j}, theta_{i}) over 20 x 20 bins of the draws\u2019 padded ranges; above: r_{ij} = cov(z_{i}, z_{j}) / (sd_{i} sd_{j}) with z = logit(u), the unconstrained coordinates in which the posterior is a Gaussian mixture.' },
          read: ['A diagonal ridge: the data fix a combination of the two parameters, not each alone (compensation).', 'A round blob: the two are not linearly related here; a curved or split shape is a non-linear relation that r misses.', 'Shown marginally, two parameters can look free and yet be tightly tuned together: the conditionals show it.'],
          estimator: 'numpy-style 2-D histograms of the pooled draws; Pearson\u2019s r of their logits', code: 'post_layout.js summaries; post_core.js infer (corr)', keys: 'window_posterior(row).draws, pooled over the rows',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6a-b (the posterior\u2019s pairwise marginals and correlations).' }] } },
      // -------------------------------------------------------------- the correlation matrix
      { id: 'corr', title: 'Correlation matrix', shape: 'free', step: 'summaries', min: 1,
        more: [{ id: 'order', name: 'Order', options: [{ v: 'contr', label: 'By contraction' }, { v: 'aoe', label: 'Clustered' }, { v: 'model', label: 'As the model lists them' }], default: 'aoe' }],
        status: function (S) { return markOf(S); },
        draw: function (ctx, r, S, Dr) { var R = dr(S), o = S.view.order === 'contr' ? R.order : S.view.order === 'model' ? R.order.slice().sort(function (a, b) { return a - b; }) : R.aoe, nm = o.map(function (j) { return S.pname(j); });
          return Dr.matrix(ctx, r, S, { m: o.map(function (a) { return o.map(function (b) { return R.corr[a][b]; }); }), rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: 'correlation r (in z)', unit: '' }); },
        info: { result: function (S) { var R = dr(S), n = 0, tot = 0, best = null; for (var a = 0; a < P; a++) for (var b = a + 1; b < P; b++) { tot++; var v = R.corr[a][b]; if (Math.abs(v) >= 0.5) n++; if (!best || Math.abs(v) > Math.abs(best.v)) best = { a: a, b: b, v: v }; }
            return n + ' of ' + tot + ' pairs have |r| of 0.5 or more; the strongest: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ', r = ' + FMT.num(best.v, 2) + '.'; },
          what: { plain: 'How strongly each pair of parameters moves together across the posterior\u2019s draws, all pairs at once. Clustered order puts parameters that correlate next to each other.',
            formal: 'r_{ij} = cov(z_{i}, z_{j}) / (sd_{i} sd_{j}) over the pooled draws, z = logit(u); the clustered order is the angular order of the matrix\u2019s two leading eigenvectors.' },
          read: ['Blocks along the diagonal: groups of parameters the data constrain jointly.', 'Weak correlations do not mean independence beyond the linear; and a strong marginal correlation can vanish conditionally (see the conditional correlation matrix).'],
          estimator: 'Pearson\u2019s r of the logits of the pooled draws; Friendly\u2019s angular order', code: 'post_core.js infer (corrOf, aoe)', keys: 'window_posterior(row).draws, pooled',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6a-b.' }, { tag: 'own', text: 'The angular order of the eigenvectors (Friendly 2002) is this layout\u2019s choice of ordering; it was not read here.' }] } },
      // -------------------------------------------------------------- the conditional distributions
      { id: 'cond', title: 'Conditional distributions', shape: 'free', step: 'cond', min: 1, params: ['cond_point', 'cond_draw', 'cond_grid'], more: PICK.concat([COORD]),
        tools: [{ id: 'pick', icon: 'list', label: 'Parameters: choose those shown', opens: 'pick-cond' }],
        count: function (S) { return S.results.draws ? chosen(S).length + ' parameters' : null; },
        status: function (S) { var m = markOf(S); if (m) return m; if (!S.results.cond) return null; return { kind: 'ok', reason: 'Needs the flow\u2019s density on a grid: computed with the run step "Conditional distributions" at draw ' + S.results.cond.point + '.' }; },
        click: function (id, k) { if (/^cell:/.test(id)) k.hover(id); },
        legend: function (S) { return [{ name: 'marginal', color: S.C.muted, form: 'band' }, { name: 'conditional', color: S.C.accent, form: 'line' }, { name: 'conditioning point', color: S.C.ink, form: 'dot' }]; },
        draw: function (ctx, r, S, Dr) { var R = dr(S), Cd = S.results.cond, Sm = S.results.summaries, C = S.C, js = chosen(S), k = js.length, g = gridGeo(r, k, true), hits = [], G = Cd.G, i, j;
          if (k < 2) { text(ctx, 'Choose two parameters or more: the list beside the panel (its tool in the head).', r.x + r.w / 2, r.y + r.h / 2, { font: Dr.font(S, 11), col: S.C.muted, align: 'center' }); return []; }
          var gl = function (a) { return Cd.grids[a]; };
          for (i = 0; i < k; i++) for (j = 0; j < k; j++) { var a = js[i], b = js[j], x = g.L + j * g.cell, y = g.T + i * g.cell, s = g.cell - g.gap;
            if (i === j) { var f = Cd.one[a].f, fm = Math.max.apply(null, f) || 1, G1 = gl(a), hs = Sm ? Sm.hist[a] : null;
              if (hs) { var hm = 0, nb = hs.length, q; for (q = 0; q < nb; q++) { var uc = (q + 0.5) / nb; if (uc >= G1.lo && uc <= G1.hi && hs[q] > hm) hm = hs[q]; } var top = Math.max(fm, hm) || 1;
                ctx.save(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.45; for (q = 0; q < nb; q++) { var u0 = q / nb, u1 = (q + 1) / nb; if (u1 < G1.lo || u0 > G1.hi) continue; var xa = x + Math.max(0, (u0 - G1.lo) / (G1.hi - G1.lo)) * s, xb = x + Math.min(1, (u1 - G1.lo) / (G1.hi - G1.lo)) * s, hh = hs[q] / top * (s - 2); ctx.fillRect(xa, y + s - hh, Math.max(0.5, xb - xa), hh); } ctx.restore(); fm = top; }
              ctx.save(); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.5; ctx.beginPath(); f.forEach(function (v, t) { var px = x + (t + 0.5) / G * s, py = y + s - v / fm * (s - 2); if (t) ctx.lineTo(px, py); else ctx.moveTo(px, py); }); ctx.stroke(); ctx.restore(); }
            else { var lo2 = Math.min(a, b), hi2 = Math.max(a, b), xP = b, yP = a, Gx = gl(xP), Gy = gl(yP);
              if (i > j) { var H = Cd.two[lo2 + ',' + hi2], mx = 0, m2, n2; H.forEach(function (row) { row.forEach(function (v) { if (v > mx) mx = v; }); }); var step = Math.max(1, Math.floor(G / Math.max(4, s / 2))), cw = s / G;
                for (m2 = 0; m2 < G; m2 += step) for (n2 = 0; n2 < G; n2 += step) { var v = xP < yP ? H[m2][n2] : H[n2][m2]; if (v < mx * 0.01) continue; ctx.fillStyle = C.seq(0.15 + 0.85 * v / mx); ctx.fillRect(x + m2 * cw, y + s - (n2 + step) * cw, Math.ceil(cw * step), Math.ceil(cw * step)); } }
              else { var Hm = Sm.h2[lo2 + ',' + hi2], nbm = Hm.length, cwm = s / nbm, mxm = 1; Hm.forEach(function (row) { row.forEach(function (v) { if (v > mxm) mxm = v; }); });
                ctx.save(); ctx.globalAlpha = 0.55; for (var m3 = 0; m3 < nbm; m3++) for (var n3 = 0; n3 < nbm; n3++) { var v3 = xP < yP ? Hm[m3][n3] : Hm[n3][m3]; if (v3 < mxm * 0.02) continue; ctx.fillStyle = C.muted; ctx.globalAlpha = 0.75 * v3 / mxm; ctx.fillRect(x + m3 * cwm, y + s - (n3 + 1) * cwm, Math.ceil(cwm), Math.ceil(cwm)); } ctx.restore(); }
              // the conditioning point
              var px2 = x + (Cd.u[xP] - Gx.lo) / (Gx.hi - Gx.lo) * s, py2 = y + s - (Cd.u[yP] - Gy.lo) / (Gy.hi - Gy.lo) * s; if (px2 >= x && px2 <= x + s && py2 >= y && py2 <= y + s) { ctx.save(); ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(px2, py2, Math.max(1.5, Math.min(3, s / 18)), 0, 6.2832); ctx.fill(); ctx.restore(); } }
            ctx.save(); ctx.strokeStyle = C.hair; ctx.strokeRect(x + 0.5, y + 0.5, s - 1, s - 1); ctx.restore();
            hits.push({ x0: x, x1: x + s, y0: y, y1: y + s, id: 'cell:' + a + ',' + b, text: i === j ? S.pname(a) + ': the conditional given every other parameter at the point, over the marginal' : i > j ? S.pname(b) + ' and ' + S.pname(a) + ': conditional on the others at the point (click to enlarge)' : S.pname(b) + ' and ' + S.pname(a) + ': the marginal 2-D' }); }
          gridNames(ctx, g, js, S, Dr);
          var bx = g.L + k * g.cell + 16; if (bx + 50 < r.x + r.w && !(typeof S.hov === 'string' && /^cell:\d+,\d+$/.test(S.hov) && S.hov.split(':')[1].split(',')[0] !== S.hov.split(',')[1])) colorBar(ctx, bx, g.T + 18, Math.min(110, k * g.cell * 0.45), S, Dr, 0, 1, C.seq, 'density (of max)');
          var hv = typeof S.hov === 'string' && /^cell:/.test(S.hov) ? S.hov.slice(5).split(',').map(Number) : null;
          if (hv && hv[0] !== hv[1] && js.indexOf(hv[0]) >= 0 && js.indexOf(hv[1]) >= 0 && js.indexOf(hv[0]) > js.indexOf(hv[1])) { var yA = hv[0], xA = hv[1], H4 = Cd.two[Math.min(xA, yA) + ',' + Math.max(xA, yA)], mx4 = 0; H4.forEach(function (row) { row.forEach(function (v) { if (v > mx4) mx4 = v; }); });
            var lim = []; lim[xA] = [gl(xA).lo, gl(xA).hi]; lim[yA] = [gl(yA).lo, gl(yA).hi];
            inset(ctx, r, S, Dr, xA, yA, { lim: lim, draw: function (c2, p, Ax) { var cw2 = p.w / G, ch2 = p.h / G; for (var m4 = 0; m4 < G; m4++) for (var n4 = 0; n4 < G; n4++) { var v4 = xA < yA ? H4[m4][n4] : H4[n4][m4]; if (v4 < mx4 * 0.01) continue; c2.fillStyle = C.seq(0.15 + 0.85 * v4 / mx4); c2.fillRect(p.x + m4 * cw2, p.y + p.h - (n4 + 1) * ch2, cw2 + 0.5, ch2 + 0.5); }
              c2.fillStyle = C.ink; c2.beginPath(); c2.arc(Ax.sx(Cd.u[xA]), Ax.sy(Cd.u[yA]), 3, 0, 6.2832); c2.fill(); } }, S.pname(xA) + ' and ' + S.pname(yA) + ', conditional'); }
          return hits; },
        info: { result: function (S) { var Cd = S.results.cond, R = dr(S), js = chosen(S); if (!js.length) return 'No parameter chosen: choose some in the list beside the panel.'; var shr = js.map(function (a) { var f = Cd.one[a].f, G1 = Cd.grids[a], du = (G1.hi - G1.lo) / Cd.G, m = 0, m2 = 0, t = 0; f.forEach(function (v, g) { var u = G1.lo + (g + 0.5) * du; t += v; m += v * u; m2 += v * u * u; }); m /= t; m2 /= t; return Math.sqrt(Math.max(0, m2 - m * m)) / Math.max(1e-12, R.S.sd[a]); });
            var lo = Math.min.apply(null, shr), hi = Math.max.apply(null, shr), ja = js[shr.indexOf(lo)];
            return 'At draw ' + Cd.point + (S.ran.cond.params.cond_point === 'median' ? ' (the median draw)' : '') + ': conditionally, the shown parameters are ' + FMT.num(1 / hi, 1) + ' to ' + FMT.num(1 / lo, 1) + ' times narrower than marginally; ' + S.pname(ja) + ' narrows most (to ' + FMT.num(100 * lo, 0) + ' % of its marginal spread).'; },
          what: { plain: 'Fix every parameter but one (or two) at a posterior draw, the conditioning point, and look at the distribution that remains: on the diagonal each parameter\u2019s conditional (the line) over its marginal (the bars); below the diagonal the 2-D conditionals, above them the 2-D marginals for comparison. A parameter that is broad marginally but narrow conditionally is tuned together with the others.',
            formal: 'q(theta_{i} | theta*_{-i}, x) and q(theta_{i}, theta_{j} | theta*_{-ij}, x) at theta* a posterior draw (the median draw: the draw nearest to the componentwise median of z = logit(u) in standardised units). The posterior here is a Gaussian mixture in z, so each conditional is the mixture of the components\u2019 Gaussian conditionals, reweighted by each component\u2019s density of theta*_{-i}; the density in the unit box carries the Jacobian 1 / (u (1 - u)).' },
          read: ['Conditionals much narrower than marginals: the parameter is constrained once the others are known (compensation); broad marginals do not mean an untuned parameter.', 'Conditionals as wide as marginals: the parameter is constrained on its own, or not at all.', 'They describe one point: try another conditioning draw (a parameter of the step) before concluding.'],
          estimator: 'exact conditionals of the illustrative posterior\u2019s own density (a Gaussian mixture in z), on a grid of the parameter\u2019s draw range; in the application the flow\u2019s density on a grid', code: 'post_core.js conditional, cond1, cond2; post_data.py conditional_ref', keys: 'the step "Conditional distributions": one, two, point',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6c-d and text (conditional distributions reveal compensation).' }, { tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.5, Fig. 10h.' }, { tag: 'own', text: 'The illustrative posterior is a known mixture, so its conditionals are exact; this is the frame\u2019s data, not a model\u2019s output.' }] } },
      // -------------------------------------------------------------- the conditional correlation matrix
      { id: 'ccorr', title: 'Conditional correlations', shape: 'free', step: 'cond', min: 1, params: ['cond_n'],
        more: [{ id: 'side', name: 'Shown', options: [{ v: 'both', label: 'Marginal and conditional' }, { v: 'cond', label: 'Conditional only' }], default: 'both' }],
        status: function (S) { return markOf(S); },
        draw: function (ctx, r, S, Dr) { var R = dr(S), Cd = S.results.cond, o = R.aoe, nm = o.map(function (j) { return S.pname(j); }), mC = o.map(function (a) { return o.map(function (b) { return Cd.ccorr[a][b]; }); });
          if (S.view.side === 'cond' || r.w < 520) return Dr.matrix(ctx, r, S, { m: mC, rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: 'conditional r (in z)', unit: '' });
          var h1 = Dr.matrix(ctx, { x: r.x, y: r.y, w: r.w / 2, h: r.h }, S, { m: o.map(function (a) { return o.map(function (b) { return R.corr[a][b]; }); }), rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: 'marginal r', unit: '' });
          var h2 = Dr.matrix(ctx, { x: r.x + r.w / 2, y: r.y, w: r.w / 2, h: r.h }, S, { m: mC, rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: 'conditional r', unit: '' }); return h1.concat(h2); },
        info: { result: function (S) { var R = dr(S), Cd = S.results.cond, mm = 0, cm = 0, n = 0, best = null; for (var a = 0; a < P; a++) for (var b = a + 1; b < P; b++) { n++; mm += Math.abs(R.corr[a][b]); cm += Math.abs(Cd.ccorr[a][b]); var d = Math.abs(R.corr[a][b]) - Math.abs(Cd.ccorr[a][b]); if (!best || d > best.d) best = { a: a, b: b, d: d }; }
            return 'Over ' + Cd.draws.length + ' conditioning draws the mean |r| is ' + FMT.num(cm / n, 3) + ' conditionally against ' + FMT.num(mm / n, 3) + ' marginally; the largest drop: ' + S.pname(best.a) + ' and ' + S.pname(best.b) + ' (' + FMT.num(R.corr[best.a][best.b], 2) + ' to ' + FMT.num(Cd.ccorr[best.a][best.b], 2) + ').'; },
          what: { plain: 'For each pair, the correlation that remains when all other parameters are fixed at a posterior draw, averaged over several draws, beside the marginal correlation. A pair whose marginal correlation disappears conditionally is correlated only through the others; a pair that stays correlated compensates directly.',
            formal: 'rho^{c}_{ij} = (1/n) sum_{s} corr(z_{i}, z_{j} | z^{(s)}_{-ij}), the correlation of each 2-D conditional in z = logit(u), exact from the mixture\u2019s moments (mean sum_{k} w_{k} mu_{k}, covariance sum_{k} w_{k} (C_{k} + mu_{k} mu_{k}^{T}) - mean mean^{T}), averaged over n conditioning draws taken at random (seeded) from the posterior.' },
          read: ['Strong conditional correlations: direct compensation between two parameters, which the data cannot separate even when everything else is known.', 'Marginal correlations that vanish conditionally: an indirect relation through other parameters.', 'The average hides differences between conditioning points; increase the number of draws to steady it.'],
          estimator: 'the mixture\u2019s conditional moments in z, averaged over the conditioning draws', code: 'post_core.js conditional (Rc); post_data.py conditional_ref', keys: 'the step "Conditional distributions": ccorr, draws',
          sources: [{ tag: 'kb', doi: '10.7554/eLife.56261', text: 'Goncalves et al. 2020, Fig. 6d (the conditional correlation matrix, averaged over conditioning samples).' }, { tag: 'own', text: 'The correlations are taken in the unconstrained coordinates z, where they are exact in closed form.' }] } },
      // -------------------------------------------------------------- the stiff and sloppy directions
      { id: 'sloppy', title: 'Stiff and sloppy directions', shape: 'free', step: 'summaries', min: 1,
        more: [{ id: 'stiff', name: 'Stiff direction', options: [{ v: 0, label: 'The first (v1)' }, { v: 1, label: 'The second (v2)' }, { v: 2, label: 'The third (v3)' }], default: 0 }, { id: 'sloppy', name: 'Sloppy direction', options: [{ v: 0, label: 'The last' }, { v: 1, label: 'The second last' }, { v: 2, label: 'The third last' }], default: 0 }],
        status: function (S) { return markOf(S); },
        legend: function (S) { return [{ name: 'variance along a direction', color: S.C.ink, form: 'dot' }, { name: 'the prior\u2019s variances', color: S.C.accent2, form: 'band' }, { name: 'components', color: S.C.accent, form: 'band' }]; },
        draw: function (ctx, r, S, Dr) { var R = dr(S), E = R.eig, C = S.C, hits = [], lw = Math.max(190, Math.round(r.w * 0.32)), vals = E.vals, pv = S.results.summaries.priorVar;
          var lo = Math.pow(10, Math.floor(Math.log10(Math.min.apply(null, vals)))), hi = Math.pow(10, Math.ceil(Math.log10(Math.max(Math.max.apply(null, vals), Math.max.apply(null, pv)))));
          var p = Dr.plot({ x: r.x, y: r.y, w: lw, h: r.h }, { left: 50, bottom: 36 }), A = Dr.axes(ctx, p, { x: { lo: 0.5, hi: P + 0.5, name: 'direction, stiff to sloppy', unit: '', ticks: [1, 6, 12, 18, 23] }, y: { lo: lo, hi: hi, log: true, name: 'variance along it', unit: '', fmt: function (v) { return '1e' + Math.round(Math.log10(v)); } } }, S);
          ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.25; ctx.fillRect(p.x, A.sy(Math.max.apply(null, pv)), p.w, A.sy(Math.min.apply(null, pv)) - A.sy(Math.max.apply(null, pv)) + 1); ctx.restore();
          var ks = S.view.stiff || 0, kl = P - 1 - (S.view.sloppy || 0);
          vals.forEach(function (v, k) { var x = A.sx(k + 1), y = A.sy(v), on = k === ks || k === kl; ctx.save(); ctx.fillStyle = on ? C.accent : C.ink; ctx.beginPath(); ctx.arc(x, y, on ? 3.6 : 2.6, 0, 6.2832); ctx.fill(); ctx.restore();
            hits.push({ x0: x - 5, x1: x + 5, y0: y - 5, y1: y + 5, id: 'v' + (k + 1), text: 'direction v' + (k + 1) + ': variance ' + v.toExponential(2) }); });
          var bx = r.x + lw + 6, bw = r.w - lw - 6, gh = r.h / 2;
          [[ks, 'stiffest direction v'], [kl, 'sloppiest direction v']].forEach(function (q, gi) { var v = E.vecs[q[0]], pb = Dr.plot({ x: bx, y: r.y + gi * gh, w: bw, h: gh }, { top: 22, bottom: 30, left: 38 }), every = Math.max(1, Math.ceil(56 / (pb.w / P)));
            var labels = []; for (var j = 0; j < P; j += every) labels.push({ v: j + 0.5, t: S.pname(j) });
            var Ab = Dr.axes(ctx, pb, { x: { lo: 0, hi: P, name: q[1] + (q[0] + 1) + ' (variance ' + vals[q[0]].toExponential(1) + '), by parameter', unit: '', labels: labels.length >= 3 ? labels : [{ v: 0.5, t: S.pname(0) }, { v: P / 2, t: S.pname(Math.floor(P / 2)) }, { v: P - 0.5, t: S.pname(P - 1) }] }, y: { lo: -1, hi: 1, name: 'component', unit: '', ticks: [-1, 0, 1] } }, S);
            v.forEach(function (c, j) { var x0 = Ab.sx(j) + 1, x1 = Ab.sx(j + 1) - 1, y0 = Ab.sy(0), y1 = Ab.sy(c); ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = Math.abs(c) >= 0.3 ? 0.9 : 0.4; ctx.fillRect(x0, Math.min(y0, y1), Math.max(1, x1 - x0), Math.abs(y1 - y0)); ctx.restore();
              hits.push({ x0: x0, x1: x1, y0: pb.y, y1: pb.y + pb.h, id: 'c' + gi + ':' + j, text: q[1] + (q[0] + 1) + ': ' + S.pname(j) + ' ' + (c < 0 ? '\u2212' : '+') + FMT.num(Math.abs(c), 2) }); }); });
          return hits; },
        info: { result: function (S) { var E = dr(S).eig, lo = E.vals[0], hi = E.vals[P - 1], v0 = E.vecs[0], top = v0.map(function (c, q) { return { q: q, c: c }; }).sort(function (x, y) { return Math.abs(y.c) - Math.abs(x.c); }).slice(0, 2);
            return 'The variances span ' + FMT.num(Math.log10(hi / lo), 1) + ' decades, ' + lo.toExponential(1) + ' to ' + hi.toExponential(1) + '. The stiffest direction combines ' + top.map(function (t) { return S.pname(t.q) + ' (' + (t.c < 0 ? '\u2212' : '+') + FMT.num(Math.abs(t.c), 2) + ')'; }).join(' and ') + '.'; },
          what: { plain: 'The combinations of parameters the data fix (stiff: little variance along them) and those they leave free (sloppy: as much variance as the prior). Left: the variance along each direction, on a log axis, with the band of the parameters\u2019 own prior variances; right: what the stiffest and the sloppiest direction are made of.',
            formal: 'The eigen-decomposition Sigma = V diag(lambda) V^{T} of the covariance of the pooled draws in log-parameters: ln(theta_{k}) where the prior\u2019s range of theta_{k} is positive, otherwise theta_{k} divided by the width of its range; lambda_{1} <= ... <= lambda_{p}; each eigenvector\u2019s sign is chosen so that its largest component is positive.' },
          read: ['Eigenvalues spread over several decades: a sloppy model, typical of mechanistic models; most of the information lies in a few stiff combinations.', 'A stiff direction that mixes several parameters: the data fix that combination, not the parameters one by one.', 'The posterior\u2019s covariance stands in for the Fisher matrix; it describes this posterior only, and linear directions miss curved relations.'],
          estimator: 'the covariance (ddof 1) of the pooled draws in log-parameters; Jacobi rotations (numpy.linalg.eigh in the reference)', code: 'post_core.js infer (logpar, eigh)', keys: 'window_posterior(row).draws, pooled',
          sources: [{ tag: 'kb', doi: '10.1063/1.4923066', text: 'Transtrum et al., "Sloppiness and emergent theories in physics, biology and beyond", Fig. 7.' }, { tag: 'own', text: 'Using the posterior\u2019s covariance in place of the Fisher matrix, and scaling the parameters with a non-positive range by their width, are this layout\u2019s own choices.' }] } },
      // -------------------------------------------------------------- the windows along the recording
      { id: 'windows', title: 'Windows along the recording', shape: 'wide', step: 'summaries', nav: 'compact', selects: true,
        tools: [{ id: 'detail', icon: 'focus', label: 'The selected window: its trace, posterior and gate p', opens: 'win-detail' }],
        count: function (S) { var n = Object.keys(S.sel).filter(function (q) { return /^w\d+$/.test(q); }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'param', name: 'Parameter', options: [{ v: -1, label: 'The most constrained' }].concat(MOD.map(function (m, j) { return { v: j, label: m.name }; })), default: -1 }, { id: 'sub', name: 'Subregions', options: [{ v: -1, label: 'All' }, { v: 0, label: 'S1' }, { v: 1, label: 'S2' }, { v: 2, label: 'S3' }, { v: 3, label: 'S4' }], default: -1 }, COORD],
        status: function (S) { return markOf(S); },
        legend: function (S) { return [0, 1, 2, 3].map(function (i) { return { name: 'S' + (i + 1), color: S.C.subregion(i + 1), form: 'dot' }; }).concat([{ name: 'flagged window', color: S.C.role.flagged, form: 'dot' }]).concat([{ name: 'pooled', color: S.C.ink, form: 'line' }]); },
        draw: function (ctx, r, S, Dr) { var R = dr(S), G = S.results.gate, C = S.C, hits = [], jw = S.view.param >= 0 ? S.view.param : R.order[0], T = S.time, cols = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(function (k) { return C.subregion(k); }), fl = {};
          if (G) G.win.forEach(function (q) { fl[q.w] = q.flag; });
          var p = Dr.plot({ x: r.x, y: r.y, w: r.w - 84, h: r.h }, { left: 64, top: 22, bottom: 34 }), A = Dr.axes(ctx, p, { x: { lo: T.a, hi: T.b, name: 'time', unit: 's' }, y: axisOf(S, jw, 0, 1, Dr) }, S);
          ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y - 14, p.w, p.h + 14); ctx.clip();
          for (var k = 0; k < D.K; k++) { var xa = A.sx(k * D.tw), xb = A.sx((k + 1) * D.tw); ctx.fillStyle = C.role.window; ctx.globalAlpha = k % 2 ? 0.06 : 0.12; ctx.fillRect(xa, p.y, xb - xa, p.h); } ctx.globalAlpha = 1;
          R.perWin.forEach(function (q) { if (S.view.sub >= 0 && q.c !== S.view.sub) return; var x = A.sx(q.t0 + D.tw * (0.2 + 0.2 * q.c)), col = fl[q.w] ? Dr.flagged(S) : cols[q.c], on = S.sel['w' + q.w];
            ctx.strokeStyle = col; ctx.lineWidth = on ? 3 : 1.6; ctx.beginPath(); ctx.moveTo(x, A.sy(q.q05[jw])); ctx.lineTo(x, A.sy(q.q95[jw])); ctx.stroke();
            ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, A.sy(q.q50[jw]), on ? 4.2 : 3, 0, 6.2832); ctx.fill();
            hits.push({ x0: x - 5, x1: x + 5, y0: A.sy(q.q95[jw]) - 16, y1: A.sy(q.q05[jw]) + 4, id: 'w' + q.w, text: 'window ' + (q.k + 1) + ' of S' + (q.c + 1) + ' (' + FMT.num(q.t0, 2) + ' s): median ' + valStr(S, jw, q.q50[jw]) + ', 90 % ' + valStr(S, jw, q.q05[jw]) + ' to ' + valStr(S, jw, q.q95[jw]) + (fl[q.w] ? '; flagged by the gate' : '') }); });
          ctx.restore();
          // the pooled posterior beside, on the same axis
          var hs = S.results.summaries.hist[jw], hm = Math.max.apply(null, hs) || 1, px0 = p.x + p.w + 14, px1 = r.x + r.w - 6, bh = p.h / hs.length;
          text(ctx, 'pooled', (px0 + px1) / 2, p.y - 10, { font: Dr.font(S, 10), col: C.muted, align: 'center' });
          ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.45; hs.forEach(function (c, k) { var ww = c / hm * (px1 - px0 - 8); if (ww > 0) ctx.fillRect(px0, p.y + p.h - (k + 1) * bh, ww, bh - 0.5); }); ctx.globalAlpha = 1;
          ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(px1 - 3, A.sy(R.S.q05[jw])); ctx.lineTo(px1 - 3, A.sy(R.S.q95[jw])); ctx.stroke(); ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(px0, A.sy(R.S.q50[jw])); ctx.lineTo(px1, A.sy(R.S.q50[jw])); ctx.stroke(); ctx.restore();
          return hits; },
        info: { result: function (S) { var R = dr(S), G = S.results.gate, jw = S.view.param >= 0 ? S.view.param : R.order[0], med = R.perWin.map(function (q) { return q.q50[jw]; }), m = med.reduce(function (a, b) { return a + b; }, 0) / med.length, sd = Math.sqrt(med.reduce(function (a, b) { return a + (b - m) * (b - m); }, 0) / Math.max(1, med.length - 1));
            return S.pname(jw) + ': the windows\u2019 medians spread by ' + FMT.num(sd, 3) + ' of the prior\u2019s range (their standard deviation); the pooled 90 % interval is ' + valStr(S, jw, R.S.q05[jw]) + ' to ' + valStr(S, jw, R.S.q95[jw]) + (G ? '; ' + G.nFlag + ' of ' + G.n + ' windows flagged.' : '.'); },
          what: { plain: 'Each window of each subregion has its own posterior: here its median (the dot) and its 90 % interval (the line) for one parameter, chosen in the view options, along the recording\u2019s time; the pooled posterior stands on the right on the same axis. Flagged windows are drawn in the flag colour. The navigator under the picture chooses the time shown; click a window to select it (its trace and posterior appear in "One window").',
            formal: 'For window w: q_{0.05}, q_{0.5}, q_{0.95} of q(theta_{j} | x_{w}) from its n_{post} draws; the pooled column is the mixture (1/n) sum_{w} q(theta_{j} | x_{w}).' },
          read: ['Windows that agree: the parameter is stable along the recording; the pooled posterior summarises them fairly.', 'A drift or a jump: the recording changes (or a stretch is unlike the simulations: look for flags); the pooled posterior then mixes two regimes.', 'The windows overlap in information only through the culture: their intervals are not independent measurements of one value.'],
          estimator: 'per-window quantiles of the draws (numpy.quantile, linear)', code: 'post_core.js infer (perWin); ev_rec_metrics.py window_summary', keys: 'window_posteriors(): windows.subregion, window_idx, t_start_s, q05, q50, q95, flag',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.5 (posteriors across observations).' }, { tag: 'docs', text: 'The tool\u2019s pooling of the windows.' }] } },
      // -------------------------------------------------------------- one window
      { id: 'window1', title: 'One window', shape: 'free', step: 'summaries', more: [COORD],
        count: function (S) { var w = selWin(S); if (w === null) return null; var q = D.ex.well.windows[w]; return FMT.num(q.t0, 2) + ' s'; },
        status: function (S) { var G = S.results.gate, w = selWin(S); if (!G || w === null) return markOf(S); var g = G.win.filter(function (q) { return q.w === w; })[0]; if (!g) return { kind: 'needs', reason: 'The window chosen is outside the span of the run.' };
          return g.flag ? { kind: 'flag', reason: 'Flagged by the gate: p = ' + FMT.num(g.p, 3) + ' (flagged below ' + G.alpha + ').' } : { kind: 'ok', reason: 'Not flagged: gate p = ' + FMT.num(g.p, 3) + ' (flagged below ' + G.alpha + ').' }; },
        legend: function (S) { return [{ name: 'the window\u2019s IFR', color: S.C.accent, form: 'line' }, { name: 'median and 90 % interval', color: S.C.ink, form: 'line' }]; },
        draw: function (ctx, r, S, Dr) { return drawWindow1(ctx, r, S, Dr); },
        info: { result: function (S) { var R = dr(S), w = selWin(S); if (w === null) w = R.rows[0]; var q = D.ex.well.windows[w], G = S.results.gate, g = G ? G.win.filter(function (x) { return x.w === w; })[0] : null;
            return 'Window ' + (q.k + 1) + ' of S' + (q.c + 1) + ', ' + FMT.num(q.t0, 2) + ' to ' + FMT.num(q.t0 + D.tw, 2) + ' s' + (g ? ': gate p = ' + FMT.num(g.p, 3) + (g.flag ? ', flagged.' : ', not flagged.') : '.'); },
          what: { plain: 'One window as the networks read it: its IFR (the subregion\u2019s smoothed spike counts over the window) and its own posterior, the most constrained parameters that fit the panel (every one when it is tall enough) with their median and 90 % interval, over each prior\u2019s range. Select a window in the windows panel or on the time navigator; without a selection the first window of the span is shown.',
            formal: 'x_{w} in R^{W}, W = 256 bins of 0.01 s; q(theta | x_{w}) from its n_{post} draws (n_{post} / M from each network); its gate p-value as in the misspecification check.' },
          read: ['A flagged window with a trace unlike its neighbours: an artefact or a regime the simulator does not produce; its posterior is not to be trusted.', 'A window whose intervals differ much from the pooled ones while not flagged: a real change along the recording, or noise; compare its neighbours.'],
          estimator: 'the window\u2019s quantiles', code: 'sbitool/session.py window_posterior', keys: 'window_posterior(row): window, q05, q50, q95, gate_p, flag',
          sources: [{ tag: 'docs', text: 'The session\u2019s window_posterior (the tool\u2019s per-window view).' }] } },
      // -------------------------------------------------------------- the ensemble's members
      { id: 'members', title: 'Ensemble members', shape: 'free', step: 'summaries', min: 2, more: [{ id: 'order', name: 'Order', options: [{ v: 'contr', label: 'By contraction' }, { v: 'spread', label: 'By disagreement' }], default: 'contr' }],
        status: function (S) { var m = markOf(S); if (m) return m; var Sm = S.results.summaries; if (!Sm) return null; var mx = Math.max.apply(null, Sm.spread); return mx >= 0.5 ? { kind: 'flag', reason: 'The networks disagree: on ' + S.pname(dr(S).order[Sm.spread.indexOf(mx)]) + ' their medians differ by ' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width (half or more is marked).' } : { kind: 'ok', reason: 'The networks agree: their medians differ by at most ' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width.' }; },
        legend: function (S) { var c = S.C.cat(M); return c.map(function (col, i) { return { name: 'network ' + (i + 1), color: col, form: 'line' }; }).concat([{ name: 'the ensemble', color: S.C.ink, form: 'line' }]); },
        draw: function (ctx, r, S, Dr) { var R = dr(S), Sm = S.results.summaries, C = S.C, cols = C.cat(M), ord = R.order.map(function (j, i) { return { j: j, s: Sm.spread[i] }; });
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
        info: { result: function (S) { var Sm = S.results.summaries, R = dr(S), mx = Math.max.apply(null, Sm.spread), j = R.order[Sm.spread.indexOf(mx)];
            return mx < 0.5 ? 'The networks agree: their medians differ by at most ' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width (' + S.pname(j) + ').' : 'The networks disagree on ' + Sm.spread.filter(function (s) { return s >= 0.5; }).length + ' parameters; most on ' + S.pname(j) + ' (' + FMT.num(mx, 2) + ' of the ensemble\u2019s 90 % width).'; },
          what: { plain: 'The ensemble\u2019s five networks side by side: for each parameter, each network\u2019s median and 90 % interval from its own draws (one colour each), and the ensemble\u2019s pooled interval in black. The spread compares how far apart the networks\u2019 medians lie with the width of the ensemble\u2019s interval.',
            formal: 'For network m: the quantiles of its draws over the windows of the span (draw_member = m); spread_{j} = (max_{m} q_{0.5,m} - min_{m} q_{0.5,m}) / (q_{0.95} - q_{0.05}) of the ensemble.' },
          read: ['Networks that agree: the ensemble\u2019s width is the posterior\u2019s own.', 'Networks that disagree: their disagreement is honest extra width, which the ensemble\u2019s interval includes; a single network would have been overconfident there.', 'Agreement does not prove calibration: all networks can share a bias.'],
          estimator: 'quantiles of each network\u2019s draws', code: 'post_core.js infer (members)', keys: 'window_posterior(row).members; draw_member',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 4.3 (ensembles).' }, { tag: 'docs', text: 'The pipeline\u2019s documentation, sec. 10 (the ensemble\u2019s members).' }, { tag: 'own', text: 'The mark at a spread of one half is this layout\u2019s own threshold.' }] } },
      // -------------------------------------------------------------- the posterior predictive check
      { id: 'ppc', title: 'Posterior predictive check', shape: 'wide', step: 'ppc', min: 1, params: ['ppc_n', 'ppc_alpha'],
        status: function (S) { var Q = S.results.ppc; if (!Q) return null; var names = ['firing rate', 'burst rate', 'variability of the intervals between bursts', 'peak'], bad = Q.p.map(function (p, i) { return p !== null && p < Q.alpha ? names[i] + ' (p ' + FMT.num(p, 3) + ')' : null; }).filter(Boolean);
          return bad.length ? { kind: 'flag', reason: 'Flagged: the recording lies in the tail of the simulated windows for ' + bad.join(', ') + '.' } : { kind: 'ok', reason: 'Every feature of the recording lies within the simulated windows (tail probabilities of ' + Q.alpha + ' or more).' }; },
        legend: function (S) { return [{ name: 'the recording', color: S.C.role.chosen, form: 'line' }, { name: 'posterior predictive, median and 5\u201395 %', color: S.C.role.simulations, form: 'band' }, { name: 'prior predictive, 5\u201395 %', color: S.C.role.simulations, form: 'band' }]; },
        draw: function (ctx, r, S, Dr) { var Q = S.results.ppc, C = S.C, hits = [], wl = r.w >= 640 ? r.w * 0.5 : r.w, ts = Q.rec.map(function (v, i) { return D.tw * Q.k + (i + 0.5) * D.dt; });
          var hiY = Math.max(Math.max.apply(null, Q.rec), Math.max.apply(null, Q.band[2]), Math.max.apply(null, Q.pband[2])) * 1.06, ph = r.w >= 640 ? r.h : r.h * 0.5;
          var p = Dr.plot({ x: r.x, y: r.y, w: wl, h: ph }, { left: 48 }), A = Dr.axes(ctx, p, { x: { lo: ts[0] - D.dt / 2, hi: ts[ts.length - 1] + D.dt / 2, name: 'time', unit: 's' }, y: { lo: 0, hi: hiY, name: 'IFR', unit: 'spikes per bin per electrode' } }, S);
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
            hits.push({ x0: c.x, x1: c.x + c.w, y0: c.y, y1: c.y + c.h, id: 'f' + fi, text: nmq[0] + ': the recording ' + (rv === null ? 'undefined (fewer than three bursts)' : sig(rv) + (nmq[1] ? ' ' + nmq[1] : '')) + '; simulated median ' + sig(K.quantileS(K.sorted(sim), 0.5)) + ' (n = ' + sim.length + '); tail probability ' + (pv === null ? 'n/a' : FMT.num(pv, 3)) + (flagged ? ': flagged, below ' + Q.alpha : '') }); });
          return hits; },
        info: { result: function (S) { var Q = S.results.ppc, names = ['firing rate', 'burst rate', 'variability of the intervals', 'peak IFR'], bad = Q.p.map(function (p, i) { return p !== null && p < Q.alpha ? names[i] : null; }).filter(Boolean);
            return 'At window ' + (Q.k + 1) + ' of S' + (Q.c + 1) + ', with ' + Q.n + ' simulated windows: ' + (bad.length ? 'the recording lies in the tail for ' + bad.join(', ') + ' (tail probability below ' + Q.alpha + '): the posterior does not reproduce it.' : 'every feature of the recording lies within the simulated windows.'); },
          what: { plain: 'Simulate the network with parameters drawn from the posterior and compare what comes out with the recording: left, the recording\u2019s IFR over the band the simulations fill (the prior\u2019s simulations in grey, for scale); right, summary features of every simulated window with the recording\u2019s value marked and its tail probability. In this frame the simulations come from an illustrative generator of the frame\u2019s script, not from the simulator, at one reference window (window 8 of subregion 2).',
            formal: 'x^{(s)} ~ p_{sim}(x | theta^{(s)}), theta^{(s)} ~ q(theta | x_{w}), s = 1..n; per bin the 5 %, 50 % and 95 % quantiles of x^{(s)}; for a feature f, the tail probability p = min(1, 2 min(1 + #{f(x^{(s)}) <= f(x_{w})}, 1 + #{f(x^{(s)}) >= f(x_{w})}) / (1 + n)); flagged when p < alpha.' },
          read: ['The recording inside the band and every feature in the bulk: the posterior can reproduce the data; this is necessary, not proof of a correct posterior.', 'The recording outside the band, or a feature in the tail: a strong sign of trouble -- the simulator, the posterior or the data window is wrong.', 'The posterior band much narrower than the prior band: the data inform the simulated activity; equal widths: they barely do.'],
          estimator: 'per-bin quantiles and empirical tail probabilities of the simulated windows; bursts counted with a threshold of 0.1 and hysteresis at half of it', code: 'post_core.js ppc, features, tailP; post_data.py ppc, simulate (illustrative)', keys: 'the step "Posterior predictive check": band, pband, recF, postF, p',
          sources: [{ tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.4, Fig. 7b, 10f (posterior predictive checks).' }, { tag: 'own', text: 'The simulated windows are illustrative (the frame\u2019s script); the features follow the names of the Processing layout\u2019s statistics; the burst detection here is the frame\u2019s own.' }] } },
      // -------------------------------------------------------------- local calibration
      { id: 'local', title: 'Local calibration', shape: 'free', step: 'summaries', min: 2,
        status: function (S) { var m = markOf(S); if (m) return m; var Sm = S.results.summaries; if (!Sm) return null; var below = 0, above = 0; Sm.cov.forEach(function (c, k) { if (c < Sm.band.lo[k] - 1e-12) below++; if (c > Sm.band.hi[k] + 1e-12) above++; });
          return below || above ? { kind: 'flag', reason: (below >= above ? 'Below the band at ' + below : 'Above the band at ' + above) + ' of ' + D.betas.length + ' levels (experimental; loaded from the cluster\u2019s results).' } : { kind: 'ok', reason: 'Within the band at every level (experimental; loaded from the cluster\u2019s results).' }; },
        legend: function (S) { return [{ name: 'coverage here', color: S.C.ink, form: 'line' }, { name: 'binomial band, 95 %', color: S.C.accent2, form: 'band' }, { name: 'diagonal', color: S.C.muted, form: 'line' }]; },
        draw: function (ctx, r, S, Dr) { var Sm = S.results.summaries, C = S.C, side = Math.min(r.w - 70, r.h - 60), p = { x: r.x + Math.max(52, (r.w - side) / 2), y: r.y + 22, w: side, h: side }, hits = [];
          var A = Dr.axes(ctx, p, { x: { lo: 0, hi: 1, name: 'credibility level', unit: '' }, y: { lo: 0, hi: 1, name: 'coverage at this recording', unit: '' } }, S), b = D.betas;
          ctx.save(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.28; ctx.beginPath(); b.forEach(function (v, k) { var x = A.sx(v), y = A.sy(Sm.band.hi[k]); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); for (var k = b.length - 1; k >= 0; k--) ctx.lineTo(A.sx(b[k]), A.sy(Sm.band.lo[k])); ctx.closePath(); ctx.fill(); ctx.globalAlpha = 1;
          ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(A.sx(0), A.sy(0)); ctx.lineTo(A.sx(1), A.sy(1)); ctx.stroke();
          ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath(); b.forEach(function (v, k) { var x = A.sx(v), y = A.sy(Sm.cov[k]); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke();
          b.forEach(function (v, k) { var out = Sm.cov[k] < Sm.band.lo[k] - 1e-12 || Sm.cov[k] > Sm.band.hi[k] + 1e-12; ctx.fillStyle = out ? C.role.flagged : C.ink; ctx.beginPath(); ctx.arc(A.sx(v), A.sy(Sm.cov[k]), 2.6, 0, 6.2832); ctx.fill();
            hits.push({ x0: A.sx(v) - 4, x1: A.sx(v) + 4, y0: A.sy(Sm.cov[k]) - 4, y1: A.sy(Sm.cov[k]) + 4, id: 'b' + k, text: 'level ' + FMT.num(v, 2) + ': coverage ' + FMT.num(Sm.cov[k], 3) + ' (band ' + FMT.num(Sm.band.lo[k], 3) + ' to ' + FMT.num(Sm.band.hi[k], 3) + ')' + (out ? ', outside the band' : '') }); });
          ctx.restore(); return hits; },
        info: { result: function (S) { var Sm = S.results.summaries, below = 0, above = 0, nb = D.betas.length; Sm.cov.forEach(function (c, k) { if (c < Sm.band.lo[k] - 1e-12) below++; if (c > Sm.band.hi[k] + 1e-12) above++; });
            if (!below && !above) return 'Within the band at ' + nb + ' of ' + nb + ' levels: here, neither too narrow nor too broad.';
            return below >= above ? 'Below the band at ' + below + ' of ' + nb + ' levels: here the posterior is too narrow (overconfident).' : 'Above the band at ' + above + ' of ' + nb + ' levels: here the posterior is too broad.'; },
          what: { plain: 'Whether the posterior is calibrated near this recording: for held-out simulations whose embeddings lie nearest the recording\u2019s, how often the true parameters fall inside the posterior\u2019s credible region at each level. A calibrated posterior follows the diagonal within the band. Experimental: the pipeline\u2019s local check has two open questions.',
            formal: 'For the n = 200 nearest held-out pairs (theta_{i}, x_{i}): alpha_{i} the credibility level of the smallest region that contains theta_{i}; coverage(beta) = (1/n) #{alpha_{i} <= beta}; the band: the 2.5 % and 97.5 % quantiles of Binomial(n, beta) / n.' },
          read: ['Below the diagonal: the true values fall outside more often than the level says -- the posterior is too narrow (overconfident) here.', 'Above: too broad (underconfident).', 'A nearest-neighbour stand-in for the local coverage test\u2019s regression; global checks average such local errors out.'],
          estimator: 'empirical coverage of the nearest held-out simulations with the binomial band (scipy.stats.binom.ppf in the reference)', code: 'post_core.js coverage, band; the pipeline\u2019s npe_local.py (experimental)', keys: 'the local check\u2019s output',
          sources: [{ tag: 'kb', text: 'Zhao, Dalmasso et al., "Diagnostics for conditional density models" (local coverage test, P-P plots).' }, { tag: 'kb', text: 'Deistler et al., practical guide, sec. 3.4, Fig. 7d, 10e.' }, { tag: 'own', text: 'The nearest-neighbour estimate is the frame\u2019s own stand-in; the levels are illustrative.' }] } }],
    tourDo: {
      runLocal: function (k, c) { c._runGo(); }, hpc: function (k, c) { c.setState({ route: 'hpc' }); }, local: function (k, c) { c.setState({ route: 'local' }); },
      load: function (k, c) { c._loadResults(); }, mis: function (k, c) { c.setState({ ex: 'mis' }); }, well: function (k, c) { c.setState({ ex: 'well' }); },
      runPanel: function (k, c) { c.setState({ rp: true }); }, closeRunPanel: function (k, c) { c.setState({ rp: false }); },
      infoMisspec: function (k, c) { c._openPop('info', 'misspec'); }, flagStatus: function (k, c) { c._openPop('status', 'misspec'); }, paramsCond: function (k, c) { c._openPop('params', 'cond'); }, closePop: function (k, c) { c._closePop(); },
      selectTwo: function (k) { k.select([MOD[3].id, MOD[7].id], 'set'); }, selectWin: function (k) { k.select(['w' + D.ppc.w], 'set'); },
      standard: function (k, c) { c.setState({ layer: 'standard' }); }, expert: function (k, c) { c.setState({ layer: 'expert' }); },
      structure: function (k, c) { c._applyPreset('structure'); }, conditional: function (k, c) { c._applyPreset('conditional'); }, predictive: function (k, c) { c._applyPreset('predictive'); }, ensemble: function (k, c) { c._applyPreset('ensemble'); }, verdict: function (k, c) { c._applyPreset('verdict'); },
      config: function (k, c) { c.setState({ page: 'config' }); }, closePage: function (k, c) { c.setState({ page: null }); } },
    tourOk: {
      ran: function (S) { return 'summaries' in S.results && 'gate' in S.results; }, hpc: function (S) { return S.route === 'hpc'; }, local: function (S) { return S.route === 'local'; },
      loaded: function (S) { return 'ppc' in S.results; }, mis: function (S) { return S.example === 'mis'; }, well: function (S) { return S.example === 'well'; }, cond: function (S) { return 'cond' in S.results; },
      selTwo: function (S) { return MOD.filter(function (m) { return S.sel[m.id]; }).length >= 2; }, selWin: function (S) { return Object.keys(S.sel).some(function (q) { return /^w\d+$/.test(q); }); },
      standard: function (S) { return S.layer >= 1; }, expert: function (S) { return S.layer >= 2; } } };
  // a flagged recording marks every posterior panel (V10.4): the status of a panel that has run, when the gate flags the recording
  function markOf(S) { var G = S.results.gate; if (!G || !G.flagged) return null; return { kind: 'flag', reason: 'The recording is flagged by the misspecification check (' + G.nFlag + ' of ' + G.n + ' windows): read this picture with caution.' }; }
  // the window shown in "One window": the last window selected
  function selWin(S) { var ws = Object.keys(S.sel).filter(function (q) { return /^w\d+$/.test(q); }); return ws.length ? +ws[ws.length - 1].slice(1) : null; }
  // before a run: the selected (else the first) window's trace only, from the recording
  function drawTrace(ctx, r, S, Dr) { var w = selWin(S); if (w === null) w = 0; var q = D.ex.well.windows[w], b0 = Math.round(q.t0 / D.dt), x = D.traces[q.c].slice(b0, b0 + D.W), ts = x.map(function (v, i) { return q.t0 + (i + 0.5) * D.dt; });
    var p = Dr.plot({ x: r.x, y: r.y, w: r.w, h: r.h * 0.6 }, { left: 48 }), mx = Math.max.apply(null, x) * 1.08, A = Dr.axes(ctx, p, { x: { lo: ts[0] - D.dt / 2, hi: ts[ts.length - 1] + D.dt / 2, name: 'time', unit: 's' }, y: { lo: 0, hi: mx, name: 'IFR', unit: 'spikes per bin per electrode' } }, S), hits = [];
    ctx.save(); ctx.strokeStyle = S.C.role.chosen; ctx.lineWidth = 1.3; ctx.beginPath(); x.forEach(function (v, i) { var X = A.sx(ts[i]), Y = A.sy(v); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.stroke(); ctx.restore();
    for (var i = 0; i < ts.length; i += 16) hits.push({ x0: A.sx(ts[i]), x1: A.sx(ts[Math.min(ts.length - 1, i + 15)]), y0: p.y, y1: p.y + p.h, id: 't' + i, text: FMT.num(ts[i], 2) + ' s: IFR ' + FMT.num(x[i], 3) });
    text(ctx, 'Its posterior and gate p appear after a run.', r.x + r.w / 2, r.y + r.h * 0.8, { font: Dr.font(S, 11), col: S.C.muted, align: 'center' }); return hits; }
  // one window: its trace and its posterior (the panel "One window" and the windows panel's detail popover)
  function drawWindow1(ctx, r, S, Dr) { var R = dr(S), w = selWin(S), C = S.C; if (w === null) w = R.rows[0]; var q = R.perWin.filter(function (x) { return x.w === w; })[0] || R.perWin[0]; w = q.w;
          var b0 = Math.round(q.t0 / D.dt), x = S.example === 'mis' && w === D.ppc.w ? D.ppc.mis.rec.map(function (v) { return v / 1000; }) : D.traces[q.c].slice(b0, b0 + D.W), ts = x.map(function (v, i) { return q.t0 + (i + 0.5) * D.dt; });
          var wide = r.w >= 520, rt = wide ? { x: r.x, y: r.y, w: r.w * 0.55, h: r.h } : { x: r.x, y: r.y, w: r.w, h: r.h * 0.45 }, rm = wide ? { x: r.x + r.w * 0.55, y: r.y, w: r.w * 0.45, h: r.h } : { x: r.x, y: r.y + r.h * 0.45, w: r.w, h: r.h * 0.55 };
          var p = Dr.plot(rt, { left: 48 }), mx = Math.max.apply(null, x) * 1.08, A = Dr.axes(ctx, p, { x: { lo: ts[0] - D.dt / 2, hi: ts[ts.length - 1] + D.dt / 2, name: 'time', unit: 's' }, y: { lo: 0, hi: mx, name: 'IFR', unit: 'spikes per bin per electrode' } }, S);
          ctx.save(); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.3; ctx.beginPath(); x.forEach(function (v, i) { var X = A.sx(ts[i]), Y = A.sy(v); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.stroke(); ctx.restore();
          var nfit = Math.max(3, Math.min(P, Math.floor((rm.h - 42) / 12))), rows = R.order.slice(0, nfit).map(function (j) { return { id: 'p' + j, name: S.pname(j), lo: q.q05[j], mid: q.q50[j], hi: q.q95[j], color: C.ink }; });
          var h2 = Dr.intervals(ctx, rm, S, { rows: rows, x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } });
          return h2.map(function (hh, i) { var j = R.order[i]; hh.text = S.pname(j) + ': median ' + valStr(S, j, q.q50[j]) + ', 90 % ' + valStr(S, j, q.q05[j]) + ' to ' + valStr(S, j, q.q95[j]); return hh; }); }
}
if (typeof module !== 'undefined') module.exports = { kitLayout: kitLayout };
