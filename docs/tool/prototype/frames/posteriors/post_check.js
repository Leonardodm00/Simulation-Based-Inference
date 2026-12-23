// node post_check.js [frame] : the Posteriors layout checked by the kit's own check (kit_check.js: GD0-GD11, V1, V5.4,
// V8.1), then its own rules and numbers (V14): the steps and their dependencies (three groups, the predictive check
// unavailable), the numbers against post_ref.json: of the recording, by numpy and scipy (quantiles, contraction, per window
// and per network, the gate and its size band); of the NODE, by the engine's own functions (sbitool/poststruct.py and
// conditionals.py: the best vector, the structure of its draws, the pairs' counts, the stiff directions with the exact
// prior variances, the conditionals at the best vector and at a draw, which of them the grid resolves, the conditional
// correlations); the predictive check's; the node's own recomputation of a few; the card, the problems and their fixes, the
// flags, the names from the model, colour only for the members, the pairs' choice, the sources pure ASCII; then (E) the
// drawings apart from the illustrative data (SPEC, blocks 98 to 102, C1 and C2): with the marked blocks cut as the
// application's build cuts them the layout has no computation and no example; given the frame's values alone it draws, says
// and lists exactly what the frame does; without a value every panel is empty with its reason; each value taken away in turn:
// no throw, no number made up. The numbers are read from the folder data/ beside the frame.
// Usage: flock /tmp/heavy.lock node post_check.js [frame]
const K = require(__dirname + '/../shared/kit/kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/post/Posteriors.dc.html';
const DIR = require('path').dirname(require('path').resolve(FRAME)) + '/data/';
const F = K.load(FRAME);
K.all(F);
const need = F.need;
const D = JSON.parse(fs.readFileSync(DIR + 'post_data.json', 'utf8')), REF = JSON.parse(fs.readFileSync(DIR + 'post_ref.json', 'utf8'));
const close = (a, b, tol) => Math.abs(a - b) <= (tol || 1e-9) * Math.max(1, Math.abs(b));
function run(c) { c._runGo(); c._flush(); return c._results(); }
// ---------------------------------------------------------------- the steps (GD6, V14.1)
const RUNS = ['windows', 'draws', 'gate', 'summaries', 'local', 'node', 'sample', 'structure', 'cond', 'ccorr'];
{ const c = F.mk({}); F.render(c); const L = c._L(), ids = L.steps.map(s => s.id), of = g => L.steps.filter(s => s.group === g).map(s => s.short).join(', ');
  need(ids.join() === RUNS.concat('ppc').join() && L.stepGroups.map(g => g.name).join() === 'Recording,Node,Checks', 'the engine\'s eleven steps in three groups: ' + ids);
  need(of('rec') === 'Windows, Draws, Misspecification, Summaries, Local calibration' && of('node') === 'Node, Draws of the node, Structure, Conditionals, Conditional correlations' && of('chk') === 'Predictive check', 'the names in the stepper: ' + [of('rec'), of('node'), of('chk')].join(' | '));
  need(L.stepGroups[1].note(c._S()) === 'of culture_01', 'the group Node says whose');
  const pp = L.steps.filter(s => s.id === 'ppc')[0]; need(/^Not available yet/.test(pp.unavailable), 'the predictive check is unavailable, on both routes');
  const R = run(c); need(RUNS.every(s => s in R) && !('ppc' in R), 'a run here performs every step but the predictive check');
  F.render(c); const st = c._status('ppc'); need(st && /^Not available yet/.test(st.reason || ''), 'the predictive check says why: ' + (st && st.reason));
  c.setState({ route: 'hpc' }); c._loadResults(); need(!('ppc' in c._results()), 'loading the results leaves the predictive check out'); need(!c._runList().length, 'nothing is left to run');
  const c2 = F.mk({}); F.render(c2); const pick = {}; RUNS.forEach(s => { pick[s] = s === 'cond'; }); c2.setState({ runSel: pick }); const sel = c2._runSel();
  need(sel.chosen.cond && sel.chosen.node && sel.chosen.draws && sel.chosen.windows && sel.forced.node === 'cond' && !sel.chosen.gate && !sel.chosen.summaries && !sel.chosen.structure, 'GD6: the checklist is the user\'s choice; a needed step is forced with its reason');
  // the conditionals are drawn from their own record: neither the summaries nor the structure has run
  const R2 = run(c2); need('cond' in R2 && !('structure' in R2) && !('summaries' in R2), 'the conditionals alone'); c2.setState({ layer: 'standard' }); c2._applyPreset('conditional'); F.render(c2); const sc = c2._status('cond');
  need(sc.kind === 'ok' && (c2._hits.cond || []).length === 36 && !(c2._cbErr || []).length && /come with the step/.test(c2._P('cond').info.result(c2._S('cond'))), 'the conditionals are drawn without the marginals, and say where those come from: ' + JSON.stringify(sc) + (c2._cbErr || [])); }
// ---------------------------------------------------------------- the numbers
REF.configs.forEach((cf, ci) => ['well', 'mis'].forEach(ex => {
  const c = F.mk({ example: ex }); F.render(c); ['span_a', 'span_b', 'n_post', 'seed'].forEach((p, i) => c._setParam(p, [cf.cfg.span[0], cf.cfg.span[1], cf.cfg.n_post, cf.cfg.seed][i]));
  const R = run(c), r = R.draws.sim, Sm = R.summaries, f = cf[ex], tag = 'numbers ' + ex + ' config ' + ci; let worst = 0; const cmp = (a, b) => { const d = Math.abs(a - b) / Math.max(1, Math.abs(b)); if (!(d <= worst)) worst = d; };
  need(JSON.stringify(R.windows.sim.rows) === JSON.stringify(cf.rows) && r.pooled.length === f.n_draws && R.draws.n === cf.rows.length, tag + ': the windows in the span and the number of draws');
  need(R.windows.win.every((q, i) => q.w === q.c + '-' + q.k && D.ex.well.windows[cf.rows[i]].c === q.c && D.ex.well.windows[cf.rows[i]].k === q.k), tag + ': a window\'s id names its subregion and its place in it');
  ['q05', 'q50', 'q95', 'mean', 'sd', 'contraction'].forEach(q => f[q].forEach((v, j) => cmp(v, Sm.S[q][j])));
  ['wq05', 'wq50', 'wq95'].forEach((q, qi) => f[q].forEach((row, w) => row.forEach((v, j) => cmp(v, Sm.perWin[w][['q05', 'q50', 'q95'][qi]][j])))); f.wcontr.forEach((row, w) => row.forEach((v, j) => cmp(v, Sm.perWin[w].contraction[j])));
  f.mem.forEach((m, mi) => m.forEach((row, qi) => row.forEach((v, j) => cmp(v, Sm.members[mi][['q05', 'q50', 'q95'][qi]][j]))));
  need(worst < 1e-9, tag + ': the mixture\'s quantiles and contraction, per window, per network against numpy: ' + worst.toExponential(2));
  need(JSON.stringify(R.draws.order) === JSON.stringify(f.order), tag + ': the recording\'s order by contraction');
  if (ci === 0) {
    const g = REF['gate_' + ex], G = R.gate; need(G.win.every((q, i) => close(q.p, g.p[i], 1e-12) && q.flag === g.flag[i]), tag + ': the gate\'s p-values and flags');
    const mine = D.ex[ex].gate_c.map(cc => (1 + D.gate.null_c.filter(x => x >= cc).length) / (1 + D.gate.null_c.length)); need(G.win.every((q, i) => q.p === mine[i]), tag + ': the p-values recomputed here');
    need(G.sim.size.k_gate === REF.size.k_gate && close(G.size.lo, REF.size.size_lo, 1e-9) && close(G.size.hi, REF.size.size_hi, 1e-9), tag + ': the size band against scipy');
    need((G.verdict === 'above') === (ex === 'mis'), tag + ': the recording flagged only in the misspecified example');
    // the node (the well, the flagged windows left out), against the engine's functions
    const n = f.node, V = R.structure, S = n.structure; worst = 0;
    need(JSON.stringify(R.node.sim.rows) === JSON.stringify(n.rows) && R.node.nWindows === 44 && R.node.nUsed === n.rows.length && R.node.nFlagged === 44 - n.rows.length, tag + ': the node\'s windows, the flagged ones left out');
    n.best.forEach((v, j) => cmp(v, R.node.bestU[j])); need(worst < 1e-12 && close(R.node.sim.J, n.J_best, 1e-8), tag + ': the best vector and its density'); need(close(R.sample.sim.above, n.J_draws - n.J_best, 1e-6), tag + ': how far a draw lies above it');
    const U = R.sample.sim.U; n.first.forEach((v, j) => cmp(v, U[0][j])); n.last.forEach((v, j) => cmp(v, U[U.length - 1][j])); need(U.length === 4000 && worst < 1e-9, tag + ': the node\'s draws replayed: ' + worst.toExponential(2));
    ['q05', 'q50', 'q95', 'sd', 'contraction'].forEach(q => S[q].forEach((v, j) => cmp(v, V.S[q][j]))); S.r.forEach((row, a) => row.forEach((v, b) => cmp(v, V.r[a][b]))); S.lam.forEach((v, j) => cmp(v, V.lam[j])); S.V.forEach((row, a) => row.forEach((v, k) => cmp(v, V.vec(k)[a])));
    S.prior_var.forEach((v, j) => cmp(v, V.priorVar[j])); S.lim.forEach((q, j) => q.forEach((v, i) => cmp(v, V.lim[j][i]))); S.density.forEach((row, j) => row.forEach((v, i) => cmp(v, V.hist[j][i])));
    need(worst < 1e-8, tag + ': the structure against the engine (quantiles, r in u, directions in the columns of V, exact prior variances, limits, marginals): ' + worst.toExponential(2));
    need(JSON.stringify(V.order) === JSON.stringify(S.order) && (JSON.stringify(V.aoe) === JSON.stringify(S.aoe) || V.aoe.slice().sort((a, b) => a - b).join() === S.aoe.slice().sort((a, b) => a - b).join() && [V.aoe.concat(V.aoe).join(), V.aoe.slice().reverse().concat(V.aoe.slice().reverse()).join()].some(s => s.indexOf(S.aoe.join()) >= 0)), tag + ': the order by contraction, and the angular order up to the circle\'s direction');
    S.pairs.forEach(([a, b, H]) => need(JSON.stringify(V.h2(a, b)) === JSON.stringify(H) && V.h2(b, a).every((row, m) => row.every((v, q) => v === H[q][m])), tag + ': the counts of the pair ' + a + ', ' + b + ', in both orders'));
    const Cd = R.cond, C0 = n.cond, iu = []; for (let a = 0; a < 23; a++) for (let b = a + 1; b < 23; b++) iu.push([a, b]);
    const near = (q, ref) => { const top = Math.max(...ref); let w = 0; ref.forEach((v, i) => { w = Math.max(w, Math.abs(v - q[i]) / top); }); return w; };
    let w1 = 0, w2 = 0; C0.one.forEach((row, a) => { w1 = Math.max(w1, near(Cd.one(a), row)); }); C0.pairs.forEach(([a, b, H]) => H.forEach((row, m) => { const top = Math.max(...H.map(q => Math.max(...q))); row.forEach((v, q) => { w2 = Math.max(w2, Math.abs(v - Cd.two(a, b)[m][q]) / top); }); }));
    need(Cd.point === 'best' && Cd.draw === null && w1 < 1e-3 && w2 < 1e-3, tag + ': the conditionals at the best vector against the engine\'s (single precision there): ' + w1.toExponential(2) + ', ' + w2.toExponential(2));
    const edge = v => Math.abs(v - 0.6) < 2e-3; need(C0.narrow_one.every((v, a) => edge(v) || Cd.bad(a) === v < 0.6) && iu.every(([a, b], i) => edge(C0.narrow_two[i]) || (Cd.bad(a, b) === C0.narrow_two[i] < 0.6 && Cd.bad(b, a) === Cd.bad(a, b))) && Math.abs(Cd.nBad - C0.narrow_two.filter(v => v < 0.6).length) <= C0.narrow_two.filter(edge).length, tag + ': the pairs that the grid does not resolve: ' + Cd.nBad);
    need(Cd.G === 50 && Math.abs(Cd.grid(3)[0]) < 2e-6 && Math.abs(Cd.grid(3)[49] - 1) < 2e-6, tag + ': the grid covers the prior\'s range, both ends included');
    const Q = R.ccorr, Cc = n.ccorr; let w3 = 0, un = 0; Cc.R.forEach((row, a) => row.forEach((v, b) => { if ((v === null) !== !(typeof Q.R[a][b] === 'number' && isFinite(Q.R[a][b]))) un++; else if (v !== null) w3 = Math.max(w3, Math.abs(v - Q.R[a][b])); }));
    need(JSON.stringify(Q.sim.draws) === JSON.stringify(Cc.draws) && un === 0 && w3 < 2e-3 && close(Q.unresolved, Cc.unresolved_share, 2e-3), tag + ': the conditional correlations, and the pairs left empty, against the engine: ' + w3.toExponential(2) + ', ' + un + ' differ');
    { // the conditional of one parameter by the definition: the product of the windows' densities, itself recomputed here, along that axis
      const dens = u => { let t = 0; n.rows.forEach(w => { const win = D.ex[ex].windows[w], L = D.ex[ex].L[win.L], y = []; const z = win.mu.map((v, a) => v + win.ms * D.ex[ex].dm.reduce((s, q) => s + q[a], 0) / D.M), m = z.map(v => 1 / (1 + Math.exp(-v)));
          for (let i = 0; i < 23; i++) { let s = (u[i] - m[i]) / (m[i] * (1 - m[i])); for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y.push(s / L[i][i]); } t -= 0.5 * y.reduce((a, b) => a + b * b, 0); }); return t; };
      const a = C0.narrow_one.indexOf(Math.max(...C0.narrow_one)), ls = Array.from(Cd.grid(a), v => { const u = Array.from(Cd.u); u[a] = v; return dens(u); }), mx = Math.max(...ls), e = ls.map(v => Math.exp(v - mx)), top = Math.max(...Cd.one(a)); need(e.every((v, i) => Math.abs(v - Cd.one(a)[i] / top) < 1e-6), tag + ': the conditional of ' + D.model[a].name + ' recomputed here from the windows\' densities'); }
    // at a chosen draw, on the finest grid
    c._setParam('cond_point', 'draw'); c._setParam('cond_draw', n.cond_draw.draw); c._setParam('cond_grid', 200); const Cf = run(c).cond, sub = n.cond_draw.subset; let w4 = 0; n.cond_draw.one.forEach((row, i) => { w4 = Math.max(w4, near(Cf.one(sub[i]), row)); });
    need(Cf.draw === n.cond_draw.draw && Cf.G === 200 && w4 < 2e-3 && n.cond_draw.narrow_one.every((v, i) => edge(v) || Cf.bad(sub[i]) === v < 0.6), tag + ': the conditionals at a chosen draw, 200 points: ' + w4.toExponential(2));
    // the local calibration: the shares and the band as the script made them
    const Lc = R.local; need(Lc.w.length === 44 && Lc.curves.every(row => row.length === 11) && Lc.inside.every((v, i) => v === Lc.curves[i].every((q, k) => q >= Lc.lo[k] - 1e-9 && q <= Lc.hi[k] + 1e-9)), tag + ': the local calibration: one curve per window, inside the band or not, recomputed here');
    need((c._status('local').kind === 'flag') === (ex === 'mis' || Lc.inside.some(v => !v)), tag + ': its status');
    // the predictive check (held): its illustrative computation against numpy
    const Pk = c._L().steps.filter(s => s.id === 'ppc')[0].compute(c._params(), null, {}, ex), fq = f.ppc[String(Pk.n)]; let w5 = 0;
    fq.band.forEach((row, i) => row.forEach((v, t) => { w5 = Math.max(w5, Math.abs(v - Pk.band[i][t])); })); fq.rec_f.forEach((v, i) => { if (v !== null) w5 = Math.max(w5, Math.abs(v - Pk.recF[i]) / Math.max(1, Math.abs(v))); });
    need(w5 < 1e-9 && fq.p.every((v, i) => v === null ? Pk.p[i] === null : close(v, Pk.p[i])), tag + ': the predictive check\'s band, features and tail probabilities against numpy');
  } }));
// ---------------------------------------------------------------- the rules of V14 and GD on this layout
{ const c = F.mk({ example: 'mis', layer: 'expert' }); F.render(c); run(c); F.render(c);
  const L = c._L(); need(L.model.parameters.length === 23 && L.model.placeholder === true && L.model.parameters.every(q => q.name && /^[A-Za-z_]+$/.test(q.name) && q.range.length === 2 && 'unit' in q), 'V14.3, GD11: 23 parameters named in the model object, with units and prior ranges');
  { const PM = JSON.parse(fs.readFileSync(__dirname + '/../shared/kit/placeholder_model.json', 'utf8')), LM = c._L().model;
    need(LM.parameters.length === 23 && LM.parameters.every((q, j) => q.id === PM.parameters[j].id && q.name === PM.parameters[j].name && q.unit === PM.parameters[j].unit && q.range[0] === PM.parameters[j].range[0] && q.range[1] === PM.parameters[j].range[1]) && LM.name === PM.name,
      'D-241: the names, units and ranges shown are the shared placeholder model\'s (kit placeholder_model.json)');
    need(LM.parameters.every((q, j) => c._pname(j) === PM.parameters[j].name), 'D-241: every name drawn is the shared file\'s'); }
  need(c._pname(0) === D.model[0].name && !/\u03b8\d/.test(F.code), 'V14.3: names everywhere from the model; no theta-numbered names left');
  // a flagged recording marks every posterior panel
  ['marginals', 'pairs', 'corr', 'sloppy', 'windows', 'members', 'local', 'cond', 'ccorr'].forEach(p => { const st = c._status(p); need(st && st.kind === 'flag', 'V10.4: the flagged recording marks ' + p + ': ' + (st && st.kind)); });
  // draws that cannot be used yet come first in a node panel's status
  { const cu = F.mk({ example: 'mis' }); F.render(cu); cu._setParam('node_draws', 50); cu._setParam('node_chains', 4); cu._setParam('cond_n', 100); run(cu); F.render(cu); ['marginals', 'pairs', 'corr', 'sloppy', 'ccorr'].forEach(p => need(/^The draws cannot be used yet: the least effective/.test(cu._status(p).reason), 'unmixed draws first: ' + p));
    need(/flagged by the misspecification/.test(cu._status('cond').reason), 'at the best vector the draws do not matter'); need(cu._problems().some(q => q.name === 'The draws cannot be used yet' && q.fixes[0].patch.node_draws === 100), 'and a problem doubles the draws'); }
  // coordinates both ways (V14.3): a physical axis and the unit box
  const cx = F.mk({ layer: 'expert' }); F.render(cx); run(cx); F.render(cx); const ax0 = JSON.stringify(cx._axRec.marginals || {}); cx.setState({ more: { marginals: { coord: 'unit' } } }); F.render(cx); const ax1 = JSON.stringify(cx._axRec.marginals || {});
  need(ax0 !== ax1 && /0 to 1 scale/.test(ax1) && !/0 to 1 scale/.test(ax0), 'V14.3: the coordinates switch between physical units and the 0 to 1 scale');
  // members by colour only (V14.4, GD9): five colours from the kit's set, no marker shapes
  const lg = L.panels.filter(p => p.id === 'members')[0].legend(c._S('members')); need(new Set(lg.slice(0, 5).map(q => q.color)).size === 5 && lg.every(q => ['dot', 'line', 'band'].indexOf(q.form) >= 0), 'V14.4: the networks by colour alone');
  // the pairs (V14.2): any number from 2 to all; the most correlated n; the selection
  const cp = F.mk({ layer: 'standard', preset: 'structure' }); F.render(cp); run(cp); [2, 4, 16].forEach(n => { cp.setState({ more: { pairs: { pick: 'corr', n: n } } }); F.render(cp, 'pairs ' + n); need(cp._P('pairs').count(cp._S('pairs')) === n + ' parameters', 'V14.2: the most correlated ' + n); });
  cp.setState({ more: { pairs: { pick: 'all' } } }); F.render(cp, 'pairs all'); need(cp._P('pairs').count(cp._S('pairs')) === '23 parameters', 'V14.2: all 23 parameters');
  cp.kitSelect([D.model[2].id, D.model[5].id, D.model[9].id], 'set'); cp.setState({ more: { pairs: { pick: 'sel' } } }); F.render(cp, 'pairs sel'); need(cp._P('pairs').count(cp._S('pairs')) === '3 parameters', 'V14.2: those selected in the marginals');
  cp.setState({ more: { pairs: { pick: 'all' } }, hov: 'cell:5,3' }); F.render(cp, 'pairs inset'); need((cp._axRec.pairs.axes || []).some(a => a.x && a.y && D.model.some(m => m.id === a.x.name || m.name === a.x.name) && D.model.some(m => m.id === a.y.name || m.name === a.y.name) && a.x.ticks.length >= 2), 'V14.2: the enlarged cell drawn with its axes (its two parameters\' physical axes)');
  // the small cells below the diagonal: the column's parameter runs to the right and the row's upwards, against a count of the draws made here
  { const log = [], ctx = new Proxy({ kitAxes: [] }, { get(o, k) { return k in o ? o[k] : k === 'measureText' ? s => ({ width: 6 * String(s).length }) : k === 'fillRect' ? (...a) => { log.push(a); } : () => {}; }, set(o, k, v) { o[k] = v; return true; } });
    cp.setState({ hov: null, more: { pairs: { pick: 'corr', n: 4 } } }); const S1 = cp._S('pairs'), hits = cp._P('pairs').draw(ctx, { x: 0, y: 0, w: 700, h: 640 }, S1, cp._lib().D), rows = cp._results().sample.sim.U, lim = cp._results().structure.lim;
    let seen = 0, right = 0, turned = 0; hits.filter(h => /^cell:/.test(h.id)).forEach(h => { const [a, b] = h.id.slice(5).split(',').map(Number), s = h.x1 - h.x0, cw = s / 20; if (!/click to enlarge/.test(h.text)) return;
      const H = Array.from({ length: 20 }, () => new Array(20).fill(0)); rows.forEach(r => { const m = Math.floor((r[b] - lim[b][0]) / (lim[b][1] - lim[b][0]) * 20), n = Math.floor((r[a] - lim[a][0]) / (lim[a][1] - lim[a][0]) * 20); H[Math.min(19, m)][Math.min(19, n)]++; });
      log.filter(q => q[2] === Math.ceil(cw) && q[3] === Math.ceil(cw) && q[0] >= h.x0 - 1e-9 && q[0] < h.x1 - 1e-9 && q[1] >= h.y0 - 1e-9 && q[1] < h.y1 - 1e-9).forEach(q => { const m = Math.round((q[0] - h.x0) / cw), n = Math.round((h.y1 - q[1]) / cw) - 1; seen++; if (H[m][n] > 0) right++; if (H[n][m] > 0) turned++; }); });
    need(seen > 60 && right === seen && turned < seen, 'V14.2: every filled bin of the small cells holds draws of its two parameters, the column\'s to the right and the row\'s upwards: ' + right + ' of ' + seen + ' (with the axes exchanged ' + turned + ')'); }
  // the parameters' chooser (V14.2, kit popovers): after a run its list holds every parameter, ordered by contraction
  { const PP = cp._LP('pick-pairs'), api = cp._kitApi(), rows = () => PP.blocks[2].rows(cp._S()), btn = id => PP.blocks[1].buttons.filter(b => b.id === id)[0], cnt = () => cp._P('pairs').count(cp._S('pairs'));
    need(rows().length === 23 && rows().map(r => r.id).join() === cp._results().structure.order.map(j => D.model[j].id).join(), 'V14.2: the chooser lists the 23 parameters by contraction, names from the model');
    btn('all').do(api); F.render(cp); need(cnt() === '23 parameters' && rows().every(r => r.value === 'shown'), 'V14.2: All');
    btn('none').do(api); F.render(cp); need(cnt() === '0 parameters' && /0 of 23/.test(PP.blocks[0].text(cp._S())), 'V14.2: None');
    need(/Choose two/.test(cp._P('pairs').info.result(cp._S('pairs')) + '') || /parameter chosen/.test(cp._P('pairs').info.result(cp._S('pairs')) + ''), 'V14.2: with fewer than two the panel asks for two');
    rows()[0].onClick(api, {}); rows()[3].onClick(api, {}); F.render(cp); need(cnt() === '2 parameters', 'V14.2: a click in the list toggles a parameter');
    btn('corr').do(api); F.render(cp); const n0 = +cnt().split(' ')[0]; btn('more').do(api); F.render(cp); need(+cnt().split(' ')[0] > n0, 'V14.2: the most correlated n, n up');
    btn('fewer').do(api); btn('fewer').do(api); F.render(cp); need(+cnt().split(' ')[0] < n0, 'V14.2: n down');
    const nPrev = +cnt().split(' ')[0]; rows()[5].onClick(api, {}); F.render(cp); need(Math.abs(+cnt().split(' ')[0] - nPrev) === 1, 'V14.2: a click from "the most correlated" starts from those shown and toggles one');
    need(cp._S().views.pairs.pick === 'sel', 'V14.2: the choice is then "those chosen"'); }
  // U4: the recording chooser from the illustrative project; a recording without data refuses the run
  { const cr = F.mk({}); F.render(cr); const L = cr._L(); need(L.topbar.subject.options.map(o => o.id).join() === 'culture_01,culture_02,culture_03' && L.topbar.subject.options.every(o => o.batch === 'DIV21') && !L.topbar.links && !(L.topbar.items || []).length, 'U4/U6: the recordings of DIV21 from the kit\'s project; no links or recording/model items of the layout\'s own');
    cr.setState({ subj: 'culture_02' }); const pr = cr._problems().filter(q => q.name === 'No data in this frame')[0]; need(pr && pr.severity === 'refuse', 'U4: culture_02 has no data in this frame: the run refuses it'); }
  // the window's detail beside the windows panel, after a run: trace and posterior with hit regions (kit placement)
  { const cw = F.mk({ layer: 'standard' }); F.render(cw); run(cw); cw.kitSelect(['w0-7'], 'set'); F.render(cw); const v = cw.renderVals(), pv = v.panels.filter(x => x.id === 'windows')[0], tv = pv.tools.filter(x => x.tour === 'tool-windows-detail')[0];
    tv.toggle(); const R = F.render(cw, 'detail'); need(R.rendered.has('lpop-win-detail') && (cw._hits['pb-win-detail-1'] || []).length >= 5, 'V14.5: the window\'s detail draws its trace and posterior beside the windows panel');
    need(/window \d+ of S\d+, [\d.]+ s, gate p [\d.]+/.test(cw._LP('win-detail').blocks[0].text(cw._S())), 'the detail names the window and its gate p'); }
  // the marginals of 23 parameters scroll inside their box when it is short (kit contentHeight, after a run)
  { const cm = F.mk({ layer: 'standard' }); F.render(cm); run(cm); F.render(cm); const m = cm._scrollMax('marginals'), bh = cm._size('marginals').h;
    if (cm._size('marginals').w < 560 && bh < 20 + 36 + 23 * 12) { need(m > 0, 'marginals taller than their box scroll'); const h0 = cm._hits.marginals.length; cm._scrollBy('marginals', 1e9); F.render(cm); need(cm._tall.marginals.off === m, 'marginals scroll to their end');
      need(cm._hits.marginals.every(h => h.y1 >= 0 && h.y0 <= bh) && h0 > 0, 'marginals: hit regions only for the visible rows'); } else need(m === 0, 'marginals fit their box: no scrolling'); }
  // the conditional panels (V14.5)
  const cc = F.mk({ layer: 'standard', preset: 'conditional' }); F.render(cc); run(cc); F.render(cc); need(cc._status('cond').kind === 'ok' && /density of culture_01 on a grid/.test(cc._status('cond').reason), 'V14.5: the conditionals\' status says what they need and how they were computed');
  { const hits = cc._hits.cond, Cd = cc._results().cond; need(hits.every(h => { const [a, b] = h.id.slice(5).split(',').map(Number); return /does not resolve/.test(h.text) === (a === b ? Cd.bad(a) : cc._results().structure.order.indexOf(a) > cc._results().structure.order.indexOf(b) && Cd.bad(b, a)); }) && hits.some(h => /does not resolve this pair/.test(h.text)), 'a cell the grid does not resolve is empty and says so'); }
  cc._setParam('cond_point', 'draw'); cc._setParam('cond_draw', 123); F.render(cc); need(cc._status('cond').kind === 'stale', 'GD4: a changed conditioning point marks the conditionals stale');
  run(cc); need(cc._results().cond.draw === 123 && /at draw 123/.test(cc._status('cond').reason), 'V14.5: a chosen conditioning draw');
  cc._setParam('cond_draw', 4000); need(cc._problems().some(q => q.severity === 'refuse' && q.name === 'Configuration' && /outside 0 to 3999/.test(q.line)), 'a draw beyond the draws refuses the run');
  // the span: a button on its card, never applied silently; an end beyond the recording's is clipped
  const cs = F.mk({}); F.render(cs); const card = id => cs._L().cards.filter(q => q.id === id)[0].rows(cs._S()), btn = (id, b) => card(id).map(q => (q.buttons || []).filter(x => x.id === b)[0]).filter(Boolean)[0];
  need(btn('span', 'nav').dis() === true, 'the span card: nothing to take over at rest'); cs.kitSetTime(5.12, 20.48); need(!cs._problems().some(q => q.id === 'nav-span') && btn('span', 'nav').dis() === false && cs._params().span_a === 0, 'the navigator\'s range is offered by a button, and the span not changed silently');
  btn('span', 'nav').do(cs._kitApi()); need(cs._params().span_a === 5.12 && cs._params().span_b === 20.48 && run(cs).windows.win.length === 24, 'the button makes it the span');
  cs._setParam('span_a', 28); cs._setParam('span_b', 29.5); need(cs._problems().some(q => q.severity === 'refuse' && q.name === 'No whole window in the span' && q.fixes[0].patch.span_b === 30), 'a span with no whole window refuses the run');
  // the node's card: the levels, the nodes, the selected window by a button; each node keeps its own results; the recording's stay
  { const cn = F.mk({ layer: 'expert' }); F.render(cn); run(cn); F.render(cn); const rows = () => cn._L().cards.filter(q => q.id === 'node')[0].rows(cn._S()), row = id => rows().filter(q => q.id === id)[0], use = () => rows().map(q => (q.buttons || [])[0]).filter(Boolean)[0], used = () => rows().filter(q => q.name === 'Its windows')[0].text, wellRun = cn._results().structure, one = cn._results().windows;
    need(row('level').value === 'well' && row('level').options.map(o => o.label).join() === 'Window,Region,Well,Batch' && row('which').options.length === 1 && used() === '41 windows of 44, 3 flagged left out', 'the card at rest: the well that holds the recording: ' + used());
    row('level').set('region'); need(row('level').value === 'region' && row('which').options.map(o => o.label).join() === 'S1,S2,S3,S4' && row('which').value === 'node:region:culture_01:0', 'the level Region offers its nodes and takes the first');
    need(cn._runList().join() === 'node,sample,structure,cond,ccorr' && cn._results().windows === one && !cn._results().structure, 'another node: its five steps are to run, the recording\'s stay done: ' + cn._runList());
    row('which').set('node:region:culture_01:1'); const RN = run(cn); F.render(cn); need(RN.node.nWindows === 11 && cn._L().stepGroups[1].note() === 'of S2 of culture_01' && RN.node.sim.rows.every(w => w >= 11 && w < 22) && /^Of S2 of culture_01:/.test(cn._P('marginals').info.result(cn._S('marginals'))), 'the region S2 and its words');
    need(RN.structure.S.sd.filter((v, j) => v > wellRun.S.sd[j]).length > 18, 'a product over fewer windows is wider');
    need(use().dis() === true, 'without a selection the button waits'); cn.kitSelect(['w1-7'], 'set'); need(use().dis() === false && row('level').value === 'region', 'a click on a window does not change the node'); use().do(cn._kitApi()); need(row('level').value === 'window' && row('which').value === 'node:window:culture_01:1:7' && row('which').options.length === 44, 'the button does');
    const RW = run(cn); need(RW.node.nWindows === 1 && RW.node.nUsed === 1 && RW.sample.rhatMax === null, 'a node of one window'); row('level').set('batch'); need(cn._problems().some(q => q.severity === 'refuse' && q.line === 'culture_02: Posterior draws not run'), 'the batch needs the draws of its other recordings');
    row('level').set('well'); need(cn._results().structure === wellRun && !cn._runList().length, 'back to the well: its results without a run');
    // the time a step would take, only when asked
    const ln = s => cn._L().steps.filter(q => q.id === s)[0].line(cn._S()); need(['node', 'sample', 'cond', 'ccorr'].every(s => ln(s).text === '' && ln(s).buttons[0].label === 'Estimate') && !cn._L().steps.filter(q => q.id === 'structure')[0].line, 'an Estimate button on the four steps that evaluate the density, no number before');
    ln('ccorr').buttons[0].do(cn._kitApi()); need(ln('ccorr').text === 'Expected on this computer: about 86 minutes.' && ln('node').text === '', 'the time in words, for the step asked: ' + ln('ccorr').text);
    // Marginals: the node's posterior, or the mixture over its windows
    const pic = () => { F.render(cn); return cn._P('marginals').info.result(cn._S('marginals')); }, a = pic(); cn.setState({ more: { marginals: { of: 'mix' } } }); need(/^Of culture_01/.test(a) && /^The mixture over the windows of culture_01/.test(pic()) && cn._legendOf('marginals')[0].name === 'mixture over the windows', 'Marginals open with the node\'s posterior and switch to the mixture');
    // all of its windows flagged: refused, with the fix
    cn._setParam('node_exclude_flagged', false); need(cn._runList().indexOf('node') >= 0, 'the flagged windows are a parameter of the node'); }
  // the problems of the engine, each with its way out
  { const cq = F.mk({ layer: 'expert' }); F.render(cq); run(cq); const P1 = cq._problems(), by = n => P1.filter(q => q.name === n)[0]; need(by('A draw is better than the best vector').fixes[0].patch.node_candidates === 40 && by('The grid is too coarse').fixes[0].patch.cond_grid === 200 && P1.every(q => q.severity === 'advice' && q.why && q.fixes.length), 'the advice after a run, with its fixes: ' + P1.map(q => q.name));
    cq._setParam('cond_n', 1500); cq._setParam('node_draws', 100); need(cq._problems().some(q => q.name === 'More conditioning draws than draws' && q.severity === 'refuse' && q.fixes[0].patch.cond_n === 1000), 'more conditioning draws than draws: refused, all of them offered');
 }
  // a gate without a band, a critical value or a verdict draws what there is
  { const cg = F.mk({}); F.render(cg); run(cg); const G = cg._results().gate, RR = Object.assign({}, cg._results(), { gate: Object.assign({}, G, { tCrit: null, size: null, verdict: null }) }); cg.kitPatch({ results: { [cg._skey()]: RR }, ran: { [cg._skey()]: cg._ranWith() } }); F.render(cg); const s = cg._status('misspec');
    need(s.kind === 'ok' && /too small to say/.test(s.reason) && cg._hits.misspec.length === 45 && !(cg._cbErr || []).length && cg._legendOf('misspec').length === 3 && cg._status('marginals').kind === 'ok', 'a gate without a band: the picture without it, no verdict: ' + s.reason); }
  // GD7: the keys of the inference section
  need(L.params.every(q => /^inference\./.test(q.key)), 'GD7: every key in the inference section');
  // file size, ASCII
  need(F.html.length < 2.5e6, 'the built file is at most 2.5 MB: ' + F.html.length);
  const src = ['post_layout.js', 'post_core.js', 'post_data.py', 'gen_post.py', 'post_check.js', 'make_tours.py', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
  need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF'); }
// ---------------------------------------------------------------- (E) the drawings apart from the illustrative data
{ const CUT = /^[ \t]*\/\/ @illustrative\b[\s\S]*?^[ \t]*\/\/ @end\b[^\n]*\n/gm, SRC = ['post_layout.js', 'post_core.js'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')), LEFT = SRC.map(t => t.replace(CUT, ''));   // build_pages.py's _CUT
  const bare = LEFT.map(t => t.replace(/^if \(typeof module.*$/m, '').replace(/^\s*\/\/.*$/gm, '')), quoted = bare.join('').replace(/'(\\.|[^'\\\n])*'|"(\\.|[^"\\\n])*"/g, "''").replace(/ \/\/ .*$/gm, '');   // without comments and texts
  need(SRC.map(t => t.match(CUT).length).join() === '7,1' && LEFT.every(t => !/@illustrative|\/\/ @end/.test(t)) && !bare[1].trim(), 'E: the marked blocks are whole; nothing of post_core.js is left');
  const words = quoted.match(/\b(postCore|K|D|SD|SIM|compute|gateFor|infer|windowDraws|nodeDraws|bestOf|problemsHere|membersOf|KEPT|COSTS|quantileS|sorted|HOME|WELL|swap)\b/g) || []; need(words.length === 0, 'E: no generator and no name of the frame\'s data outside the marked blocks (' + words.join(', ') + ')');
  need([...quoted.matchAll(/kit\.data\.(\w+)/g)].every(m => ['model', 'n_sub', 'W', 'window_s', 'batch_rows', 'gate', 'subject', 'subjects', 'T', 'localWhy', 'host'].indexOf(m[1]) >= 0), 'E: of kit.data only the documented fields are read');
  const code = F.code.replace(CUT, '').replace(/^var KIT_DATA = .*;$/m, 'var KIT_DATA = PAGE_DATA;'), DCL = Object.getPrototypeOf(F.Component), own = F.Component;
  // the layout as the application's build leaves it, on the data given; the host gives the two rows of the span their range
  function page(data, props, T) { F.Component = new Function('DCLogic', 'PAGE_DATA', code + '\nreturn Component;')(DCL, data); let c; try { c = F.mk(props); } finally { F.Component = own; }
    if (T) c._L().params.slice(0, 2).forEach((q, i) => { q.range = [0, T]; q.default = i ? T : 0; }); return c; }
  const recorder = () => { const log = [], t = { kitAxes: [] }; return { log, t, ctx: new Proxy(t, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return s => ({ width: 6 * String(s).length }); return (...a) => { log.push([k].concat(a)); }; }, set(o, k, v) { o[k] = v; log.push([k, v]); return true; } }) }; };
  // everything a panel shows: the canvas calls, the hit regions, the axes, the legend, the status, the count, the result's words
  function shown(c, p, sz) { const r = recorder(), S = c._S(p.id), n = (c._cbErr || []).length, hits = c._cb(p.draw, [r.ctx, { x: 0, y: 0, w: sz ? sz[0] : 700, h: sz ? sz[1] : 420 }, S, c._lib().D], [], p.id + '.draw'), st = c._status(p.id), info = c._cb(p.info.result, [S], null, p.id + '.result'), legend = c._legendOf(p.id), count = p.count ? c._cb(p.count, [S], null, p.id + '.count') : null;
    const o = { pic: JSON.stringify([r.log, hits, r.t.kitAxes, legend]), say: JSON.stringify([st, info, count]), st, info, hits: hits.length, axes: r.t.kitAxes.length, legend: legend.length, words: r.log.filter(q => q[0] === 'fillText').map(q => q[1]).join(' '), err: (c._cbErr || []).slice(n) };
    o.text = JSON.stringify([o.words, hits, legend, st, info, count]).replace(/null\]$/, ']'); return o; }
  // what is beside the panels: the navigator, the problems, the Model page, the chooser, the selected window's detail
  const text = v => JSON.stringify(v, (k, q) => typeof q === 'function' ? undefined : q);
  function around(c, from) { const L = c._L(), S = c._S('windows'), r = recorder(), d = L.popovers.filter(q => q.id === 'win-detail')[0]; c._cb(d.blocks[1].draw, [r.ctx, { x: 0, y: 0, w: 330, h: 180 }, S, c._lib().D], [], 'detail');
    const probs = from ? L.problems(S, from._problems().map(q => Object.assign({}, q, { why: '', fixes: [] }))) : c._problems();   // the engine's problems: from the host in the application, from the frame's own check here
    return text([c._time(), L.time.marks(S), L.time.activity(S), probs, L.railPages[0].rows(S), L.popovers[0].blocks[2].rows(S).map(q => [q.id, q.name, q.value]), L.popovers[0].blocks[0].text(S), d.blocks[0].text(S), r.log, L.cards.map(q => q.rows(S)), L.stepGroups.map(g => typeof g.note === 'function' ? g.note(S) : g.note), L.steps.map(s => s.line ? s.line(S) : null)]).replace(/culture_01\.h5/g, 'culture_01'); }
  function give(c, R, W) { c.setState({ results: { [c._skey()]: R }, ranWith: { [c._skey()]: Object.keys(R).reduce((o, k) => { o[k] = Object.assign({}, W[k], { ex: null }); return o; }, {}) } }); c._resLatest = null; c._ranLatest = null; return c; }
  const clean = v => { const o = Object.assign({}, v); delete o.sim; return o; }, KD = (() => { const c = F.mk({}); return Object.assign({}, c._S().data); })(), pageData = Object.assign({}, KD); delete pageData.sim;
  { const n = { spec: 'node:well:culture_01', name: 'culture_01', subjects: ['culture_01'] }; pageData.host = { choice: n.spec, answers: [n.spec, ['window', 'region', 'well', 'batch'].map((v, i) => ({ name: v, builtin: true, n_nodes: [44, 4, 1, 1][i] })), [n]], actions: {}, choose: () => {}, start: () => {} }; }
  const VIEWS = [{}, { pairs: { pick: 'all', coord: 'unit' }, cond: { pick: 'all' }, corr: { order: 'model' }, members: { order: 'spread' }, windows: { param: 4, sub: 2 }, marginals: { order: 'model', coord: 'unit', of: 'mix' }, ccorr: { side: 'cond' }, sloppy: { stiff: 1, sloppy: 2 } }];
  const kept = {};
  ['well', 'mis'].forEach(ex => { const a = F.mk({ example: ex, layer: 'author' }); F.render(a); a._runGo(); a._flush();
    const R = {}; Object.keys(a._results()).forEach(k => { R[k] = clean(a._results()[k]); }); const W = a._ranWith(); kept[ex] = { R, W };
    need(D.model.every((m, j) => R.cond.one(j) === a._results().cond.sim.one[j].f), 'E: ' + ex + ': the conditionals drawn are those compared with the engine');
    need([[2, 7], [11, 5]].every(q => R.structure.h2(q[0], q[1]).every((row, m) => row.every((v, n) => v === R.structure.h2(q[1], q[0])[n][m])) && R.cond.two(q[0], q[1]).every((row, m) => row.every((v, n) => v === R.cond.two(q[1], q[0])[n][m]))), 'E: ' + ex + ': a pair\'s matrix has the first parameter\'s index first, in both orders');
    // 1. the values alone give the same picture and the same words
    const b = give(page(pageData, { layer: 'author' }, D.T_rec), R, W); need(b._L().steps.every(s => !s.compute) && !b._L().example && !b._L().tourDo.mis && !b._L().tourOk.mis && !b._problems().length, 'E: the cut layout has no computation and no example');
    // the server's numbers come in typed rows: the same again
    const f = v => Float64Array.from(v), rows = v => v.map(f), q3 = q => Object.assign({}, q, { q05: f(q.q05), q50: f(q.q50), q95: f(q.q95) }), fs2 = o => Object.keys(o).reduce((q, k) => { q[k] = f(o[k]); return q; }, {}), T = Object.assign({}, R, {
      windows: Object.assign({}, R.windows, { x: rows(R.windows.x) }), summaries: Object.assign({}, R.summaries, { S: fs2(R.summaries.S), perWin: R.summaries.perWin.map(q3), members: R.summaries.members.map(q3), spread: f(R.summaries.spread) }), local: Object.assign({}, R.local, { curves: rows(R.local.curves), p: f(R.local.p) }),
      node: Object.assign({}, R.node, { bestU: f(R.node.bestU) }), structure: Object.assign({}, R.structure, { S: fs2(R.structure.S), r: rows(R.structure.r), lam: f(R.structure.lam), vec: k => f(R.structure.vec(k)), h2: (i, j) => rows(R.structure.h2(i, j)), priorVar: f(R.structure.priorVar) }),
      cond: Object.assign({}, R.cond, { u: f(R.cond.u), grid: i => f(R.cond.grid(i)), one: i => f(R.cond.one(i)), two: (i, j) => rows(R.cond.two(i, j)) }), ccorr: Object.assign({}, R.ccorr, { R: rows(R.ccorr.R) }) });
    const t = give(page(pageData, { layer: 'author' }, D.T_rec), T, W);
    VIEWS.forEach((more, vi) => [[], ['w1-7', D.model[2].id]].forEach(sel => { const [xa, ya] = [R.structure.order[4], R.structure.order[2]]; [a, b, t].forEach(c => { c.kitSelect(sel, 'set'); c.setState({ more: more, hov: vi === 1 ? 'cell:' + xa + ',' + ya : null }); });
      [[b, 'the values alone'], [t, 'typed rows']].forEach(([c, how]) => { a._L().panels.forEach((p, i) => p.id !== 'ppc' && [[900, 500], [400, 320]].forEach(sz => { const x = shown(a, p, sz), y = shown(c, c._L().panels[i], sz); need(x.pic === y.pic && x.say === y.say && !x.err.length && !y.err.length && x.hits > 0 && x.axes > 0, 'E: ' + p.id + ', ' + ex + ', view ' + vi + ', ' + sz + ': the same from ' + how + ' (' + (x.pic === y.pic) + ', ' + (x.say === y.say) + ' ' + x.err.concat(y.err).join('; ') + ')'); }));
        need(around(a) === around(c, a), 'E: ' + ex + ', view ' + vi + ': the navigator, the problems, the Model page, the chooser and the window\'s detail the same from ' + how); }); })); });
  // 2. nothing given, before a run and after a run that returned no value (the kit keeps `true`)
  const EMPTY = st => st.kind === 'needs' || (st.kind === 'notrun' && (st.word === 'Nothing yet' || st.off));   // the kit's status of a panel with nothing to draw (K-b)
  const NOTHING = /^Nothing to draw: missing or not defined: /;
  [{}, { model: KD.model }].forEach(data => { const c = page(data, { layer: 'author' }); F.render(c, 'no data'); const A = JSON.parse(around(c)), page0 = A[4].slice(A[4].findIndex(q => q.k === 'batch rows')).filter(q => !q.head && q.k !== 'file'), told = A[8].filter(q => q[0] === 'fillText').map(q => q[1]).join(' ');   // the card above these rows is the project's (kit.project)
    need(A[0].T === 0 && !A[1].length && A[2] === null && !A[3].length && page0.length === 7 && page0.every(q => /^not known here/.test(q.v)) && /ordered once /.test(A[6]) && A[7] === 'no results yet' && /^Nothing to draw yet: run /.test(told), 'E: without data the navigator, the problems, the Model page, the chooser and the detail give no number: ' + JSON.stringify([A.slice(0, 4), page0, A.slice(6, 8), told]));
    c._runGo(); c._flush(); c._L().steps.forEach(s => c._compute(s.id, 'local')); F.render(c, 'no data, run'); need(Object.keys(c._results()).length === 11 && Object.values(c._results()).every(v => v === true), 'E: a step without its computation gives no value');
    c._L().panels.forEach(p => { const s = shown(c, p); need(!s.err.length && !s.axes && !s.hits && !s.legend && EMPTY(s.st) && NOTHING.test(s.st.reason) && s.words === s.st.reason && s.info === s.st.reason, 'E: ' + p.id + ' without a value: empty, the reason in the picture, the status and the information: ' + s.st.reason + ' | ' + s.words + s.err); });
    around(c); need(!(c._cbErr || []).length, 'E: no data: nothing throws: ' + (c._cbErr || []).join('; ')); });
  // 3. each value taken away in turn (absent, null, NaN for every number of it): the panel is as it was, or it says what is missing
  let nSame = 0, nEmpty = 0, nMark = 0; const nan = v => typeof v === 'number' ? NaN : typeof v === 'function' ? (...a) => nan(v(...a)) : Array.isArray(v) ? v.map(nan) : v && typeof v === 'object' ? Object.keys(v).reduce((o, k) => { o[k] = nan(v[k]); return o; }, {}) : v;
  const MAY = ['gate.tCrit', 'gate.size'], SAID = ['cond.gridNeeded'];   // null means: no critical value, no band; a number the sentence leaves out
  const one = v => Array.isArray(v) ? (v.length ? v.map((q, i) => i ? q : one(q)) : v) : typeof v === 'function' ? (...a) => one(v(...a)) : v && typeof v === 'object' ? nan(v) : nan(v);   // only the first entry of a list NaN
  Object.keys(kept).forEach(ex => { const { R, W } = kept[ex], b = page(pageData, { layer: 'author' }, D.T_rec); b.kitSelect(['w1-7'], 'set'); give(b, R, W); const base = {}; b._L().panels.forEach(p => { base[p.id] = shown(b, p); });
    Object.keys(R).forEach(step => { const paths = []; Object.keys(R[step]).forEach(k => { paths.push([k]); const v = R[step][k]; if (v && typeof v === 'object' && !Array.isArray(v)) Object.keys(v).forEach(q => paths.push([k, q])); });
      paths.forEach(path => [() => undefined, () => null, nan, one].forEach((fn, j) => { const o = Object.assign({}, R[step]); if (path[1]) { o[path[0]] = Object.assign({}, o[path[0]]); o[path[0]][path[1]] = fn(o[path[0]][path[1]]); } else o[path[0]] = fn(o[path[0]]); give(b, Object.assign({}, R, { [step]: o }), W);
        b._L().panels.forEach(p => { if (p.id === 'ppc') return; const s = shown(b, p), x = base[p.id], same = s.pic === x.pic && s.say === x.say, empty = !s.axes && !s.hits && !s.legend && NOTHING.test(s.st.reason) && EMPTY(s.st) && s.words === s.st.reason, bad = /\b(null|undefined|NaN|Infinity)\b/.test(s.text.replace(/the null|a null|null set|"info":null/g, ''));
          const mark = !same && !empty && s.pic === x.pic && !bad;   // the picture stands; the status says that the gate's word on it is missing, or the sentence leaves it out
          const may = !bad && !empty && ((j === 1 && MAY.indexOf(step + '.' + path.join('.')) >= 0) || (s.pic === x.pic && SAID.indexOf(step + '.' + path.join('.')) >= 0));
          if (same) nSame++; else if (empty) nEmpty++; else if (mark || may) nMark++; need(!s.err.length && (same || empty || may || (mark && step === 'gate' && (s.st.kind === 'needs' || p.id === 'windows' || p.id === 'window1'))), 'E: ' + ex + ': ' + p.id + ' without ' + step + '.' + path.join('.') + ' (' + ['absent', 'null', 'NaN', 'one NaN'][j] + '): ' + s.err.join() + s.say.slice(0, 200)); });
        const w = around(b); need(!/\bNaN\b|undefined/.test(w), 'E: without ' + step + '.' + path.join('.') + ' beside the panels: ' + w.slice(0, 200)); })); }); });
  need(nEmpty > 400, 'E: empty panels seen'); console.log('(E) panels with a value taken away: ' + nSame + ' as they were, ' + nEmpty + ' empty with the reason, ' + nMark + ' with a part left out as its value says, or the gate\'s mark missing and said'); }
process.exit(K.report(F));
