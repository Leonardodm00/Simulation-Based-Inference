// node post_check.js [frame] : the Posteriors layout checked by the kit's own check (kit_check.js: GD0-GD11, V1, V5.4,
// V8.1), then its own rules and numbers (V14): the steps and their dependencies (the predictive check HPC only), the
// numbers against post_ref.json (numpy / scipy: quantiles, contraction, correlations in z, the stiff and sloppy
// directions in log-parameters, per window and per network, the gate and its size band, the coverage and its band,
// the EXACT conditionals and the conditional correlation matrix of the posterior's own density, the predictive check's
// band, features and tail probabilities), the node's own recomputation of the gate, the conditionals' weights and the
// tail probabilities, the flags, the names from the model, colour only for the members, the pairs' choice, the
// sources pure ASCII; then (E) the drawings apart from the illustrative data (SPEC, blocks 98 to 102, C1 and C2): with the
// marked blocks cut as the application's build cuts them the layout has no computation and no example; given the frame's
// values alone it draws, says and lists exactly what the frame does; without a value every panel is empty with its reason;
// each value taken away in turn: no throw, no number made up. Usage: flock /tmp/heavy.lock node post_check.js [frame]
const K = require(__dirname + '/../shared/kit/kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/post/Posteriors.dc.html';
const DIR = require('path').dirname(require('path').resolve(FRAME)) + '/data/';
const F = K.load(FRAME);
K.all(F);
const need = F.need;
const D = JSON.parse(fs.readFileSync(DIR + 'post_data.json', 'utf8')), REF = JSON.parse(fs.readFileSync(DIR + 'post_ref.json', 'utf8'));
const close = (a, b, tol) => Math.abs(a - b) <= (tol || 1e-9) * Math.max(1, Math.abs(b));
const PAIR_DRAWS = R => R.draws.sim.pooled, PAIR_LIM = R => R.summaries.lim;
function run(c) { c._runGo(); c._flush(); return c._results(); }
// ---------------------------------------------------------------- the steps (GD6, V14.1)
{ const c = F.mk({}); F.render(c); const L = c._L(), ids = L.steps.map(s => s.id);
  need(ids.join() === 'windows,draws,summaries,cond,gate,ppc', 'V14.1: the steps: windows of the span, posterior draws, summaries, conditional distributions (Inference), then the misspecification check and the predictive check (Checks): ' + ids);
  need(L.steps.filter(s => s.id === 'ppc')[0].route === 'hpc' && /simulator/.test(L.steps.filter(s => s.id === 'ppc')[0].needsWhat), 'V14.6: the predictive check is a step of the HPC route only (needs the simulator)');
  const R = run(c); need(['windows', 'draws', 'gate', 'summaries', 'cond'].every(s => s in R) && !('ppc' in R), 'V14.1: a run here performs every step but the predictive check');
  F.render(c); const st = c._status('ppc'); need(st && /simulator|cluster|HPC/i.test(st.reason || ''), 'V14.6: the predictive check says what it needs: ' + (st && st.reason));
  c.setState({ route: 'hpc' }); c._loadResults(); need('ppc' in c._results(), 'V14.6: loading the results fills the predictive check');
  // the checklist is a choice: unchecking the conditionals leaves them out; the draws, needed by them, are forced
  const c2 = F.mk({}); F.render(c2); c2.setState({ runSel: { windows: false, draws: false, gate: false, summaries: false, cond: true, ppc: false } }); const sel = c2._runSel();
  need(sel.chosen.cond && sel.chosen.draws && sel.chosen.windows && sel.forced.draws === 'cond' && !sel.chosen.gate && !sel.chosen.summaries, 'GD6: the checklist is the user\'s choice; a needed step is forced with its reason'); }
// ---------------------------------------------------------------- the numbers
REF.configs.forEach((cf, ci) => ['well', 'mis'].forEach(ex => {
  const c = F.mk({ example: ex }); F.render(c); ['span_a', 'span_b', 'n_post', 'seed'].forEach((p, i) => c._setParam(p, [cf.cfg.span[0], cf.cfg.span[1], cf.cfg.n_post, cf.cfg.seed][i]));
  const R = run(c), r = R.draws, f = cf[ex], tag = 'numbers ' + ex + ' config ' + ci; let worst = 0; const cmp = (a, b) => { const d = Math.abs(a - b) / Math.max(1, Math.abs(b)); if (d > worst) worst = d; };
  need(JSON.stringify(R.windows.sim.rows) === JSON.stringify(cf.rows) && r.sim.pooled.length === f.n_draws && r.nDraws === f.n_draws, tag + ': the windows in the span and the number of draws');
  ['q05', 'q50', 'q95', 'mean', 'sd', 'contraction'].forEach(q => f[q].forEach((v, j) => cmp(v, r.S[q][j])));
  f.corr.forEach((row, a) => row.forEach((v, b) => cmp(v, r.r[a][b]))); f.eig.forEach((v, j) => cmp(v, r.lam[j])); f.vec.forEach((row, a) => row.forEach((v, k) => cmp(v, r.vec(k)[a])));
  ['wq05', 'wq50', 'wq95'].forEach((q, qi) => f[q].forEach((row, w) => row.forEach((v, j) => cmp(v, r.perWin[w][['q05', 'q50', 'q95'][qi]][j])))); f.wcontr.forEach((row, w) => row.forEach((v, j) => cmp(v, r.perWin[w].contraction[j])));
  f.mem.forEach((m, mi) => m.forEach((row, qi) => row.forEach((v, j) => cmp(v, r.members[mi][['q05', 'q50', 'q95'][qi]][j]))));
  need(worst < 1e-9, tag + ': quantiles, contraction, correlations in z, eigen-decomposition in log-parameters, per window, per network against numpy: ' + worst.toExponential(2));
  need(JSON.stringify(r.order) === JSON.stringify(f.order) && JSON.stringify(r.aoe) === JSON.stringify(f.aoe), tag + ': the order by contraction and the angular order');
  if (ci === 0) {
    const g = REF['gate_' + ex], G = R.gate; need(G.win.every((q, i) => close(q.p, g.p[i], 1e-12) && q.flag === g.flag[i]), tag + ': the gate\'s p-values and flags');
    const mine = D.ex[ex].gate_c.map(cc => (1 + D.gate.null_c.filter(x => x >= cc).length) / (1 + D.gate.null_c.length)); need(G.win.every((q, i) => q.p === mine[i]), tag + ': the p-values recomputed here');
    need(G.sim.size.k_gate === REF.size.k_gate && close(G.size.lo, REF.size.size_lo, 1e-9) && close(G.size.hi, REF.size.size_hi, 1e-9), tag + ': the size band against scipy');
    need((G.verdict === 'above') === (ex === 'mis'), tag + ': the recording flagged only in the misspecified example');
    const Sm = R.summaries.local; need(Sm.cov.every((v, i) => close(v, REF['cov_' + ex][i])) && Sm.lo.every((v, i) => close(v, REF.band.lo[i])) && Sm.hi.every((v, i) => close(v, REF.band.hi[i])), tag + ': the coverage and its binomial band against scipy');
    // the conditionals: exact from the mixture, against numpy; the node's own recomputation of one conditional's weights
    const Cd = R.cond.sim, fc = f.cond; let w1 = 0; fc.one.forEach((q, j) => { w1 = Math.max(w1, Math.abs(q.lo - Cd.one[j].lo)); q.f.forEach((v, gq) => { w1 = Math.max(w1, Math.abs(v - Cd.one[j].f[gq]) / Math.max(1, Math.abs(v))); }); });
    let w2 = 0; fc.ccorr.forEach((row, a) => row.forEach((v, b) => { w2 = Math.max(w2, Math.abs(v - Cd.ccorr[a][b])); }));
    need(Cd.point === fc.point && JSON.stringify(Cd.draws) === JSON.stringify(fc.draws) && w1 < 1e-9 && w2 < 1e-9, tag + ': the conditionals (1-D on their grids) and the conditional correlation matrix against numpy: ' + w1.toExponential(2) + ', ' + w2.toExponential(2));
    { // an independent conditional: parameter 0 given the others at the point, by direct quadrature of the mixture's density along z_0
      const X = D.ex[ex], zs = Cd.zs, G1 = Cd.grids[0], comps = []; R.windows.sim.rows.forEach(w => { const win = X.windows[w]; for (let m = 0; m < D.M; m++) comps.push({ m: win.mu.map((v, a) => v + win.ms * X.dm[m][a]), L: X.L[win.L] }); });
      function logN(z, q) { const L = q.L, n = z.length, y = []; let ld = 0; for (let i = 0; i < n; i++) { let s = z[i] - q.m[i]; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y.push(s / L[i][i]); ld += Math.log(L[i][i]); } return -0.5 * y.reduce((a, b) => a + b * b, 0) - ld - 0.5 * n * Math.log(2 * Math.PI); }
      const us = Cd.grids[0] ? Cd.one[0].f.map((v, gq) => G1.lo + (G1.hi - G1.lo) * (gq + 0.5) / Cd.G) : [], dens = us.map(u => { const z = zs.slice(); z[0] = Math.log(u / (1 - u)); const ls = comps.map(q => logN(z, q)), mx = Math.max(...ls); return Math.exp(mx) * ls.reduce((a, l) => a + Math.exp(l - mx), 0) / (u * (1 - u)); });
      // normalising constant along z_0 by quadrature over a wide range
      let Z = 0; for (let t = -40; t <= 40; t += 0.002) { const z = zs.slice(); z[0] = t; const ls = comps.map(q => logN(z, q)), mx = Math.max(...ls); Z += Math.exp(mx) * ls.reduce((a, l) => a + Math.exp(l - mx), 0) * 0.002; }
      const rel = Math.max(...dens.map((v, gq) => Math.abs(v / Z - Cd.one[0].f[gq]) / Math.max(1e-9, Math.max(...Cd.one[0].f))));
      need(rel < 1e-4, tag + ': the conditional of ' + D.model[0].name + ' recomputed here by quadrature of the mixture\'s density: ' + rel.toExponential(2)); }
    // the predictive check (loaded from the cluster): its band, features and tail probabilities against numpy
    c.setState({ route: 'hpc' }); c._loadResults(); const Q = c._results().ppc, fq = f.ppc[String(Q.n)]; let w3 = 0;
    fq.band.forEach((row, i) => row.forEach((v, t) => { w3 = Math.max(w3, Math.abs(v - Q.band[i][t])); })); fq.rec_f.forEach((v, i) => { if (v !== null) w3 = Math.max(w3, Math.abs(v - Q.recF[i]) / Math.max(1, Math.abs(v))); });
    need(w3 < 1e-9 && fq.p.every((v, i) => v === null ? Q.p[i] === null : close(v, Q.p[i])), tag + ': the predictive check\'s band, features and tail probabilities against numpy');
    const myP = Q.recF.map((v, i) => { const s = Q.postF.map(q => q[i]).filter(x => x !== null); if (v === null) return null; const lo = s.filter(x => x <= v).length, hi = s.filter(x => x >= v).length; return Math.min(1, 2 * Math.min(1 + lo, 1 + hi) / (1 + s.length)); });
    need(myP.every((v, i) => v === Q.p[i]), tag + ': the tail probabilities recomputed here');
    F.render(c); const sp = c._status('ppc'); need(ex === 'mis' ? sp.kind === 'flag' : sp.kind === 'ok', tag + ': the predictive check flagged only in the misspecified example: ' + sp.kind);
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
    cp.setState({ hov: null, more: { pairs: { pick: 'corr', n: 4 } } }); const S1 = cp._S('pairs'), hits = cp._P('pairs').draw(ctx, { x: 0, y: 0, w: 700, h: 640 }, S1, cp._lib().D), rows = PAIR_DRAWS(cp._results()), lim = PAIR_LIM(cp._results());
    let seen = 0, right = 0, turned = 0; hits.filter(h => /^cell:/.test(h.id)).forEach(h => { const [a, b] = h.id.slice(5).split(',').map(Number), s = h.x1 - h.x0, cw = s / 20; if (!/click to enlarge/.test(h.text)) return;
      const H = Array.from({ length: 20 }, () => new Array(20).fill(0)); rows.forEach(r => { const m = Math.floor((r[b] - lim[b][0]) / (lim[b][1] - lim[b][0]) * 20), n = Math.floor((r[a] - lim[a][0]) / (lim[a][1] - lim[a][0]) * 20); H[Math.min(19, m)][Math.min(19, n)]++; });
      log.filter(q => q[2] === Math.ceil(cw) && q[3] === Math.ceil(cw) && q[0] >= h.x0 - 1e-9 && q[0] < h.x1 - 1e-9 && q[1] >= h.y0 - 1e-9 && q[1] < h.y1 - 1e-9).forEach(q => { const m = Math.round((q[0] - h.x0) / cw), n = Math.round((h.y1 - q[1]) / cw) - 1; seen++; if (H[m][n] > 0) right++; if (H[n][m] > 0) turned++; }); });
    need(seen > 60 && right === seen && turned < seen, 'V14.2: every filled bin of the small cells holds draws of its two parameters, the column\'s to the right and the row\'s upwards: ' + right + ' of ' + seen + ' (with the axes exchanged ' + turned + ')'); }
  // the parameters' chooser (V14.2, kit popovers): after a run its list holds every parameter, ordered by contraction
  { const PP = cp._LP('pick-pairs'), api = cp._kitApi(), rows = () => PP.blocks[2].rows(cp._S()), btn = id => PP.blocks[1].buttons.filter(b => b.id === id)[0], cnt = () => cp._P('pairs').count(cp._S('pairs'));
    need(rows().length === 23 && rows().map(r => r.id).join() === cp._results().draws.order.map(j => D.model[j].id).join(), 'V14.2: the chooser lists the 23 parameters by contraction, names from the model');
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
    cr.setState({ subj: 'culture_02' }); const pr = cr._problems().filter(q => q.id === 'no-data')[0]; need(pr && pr.severity === 'refuse', 'U4: culture_02 has no data in this frame: the run refuses it'); }
  // the window's detail beside the windows panel, after a run: trace and posterior with hit regions (kit placement)
  { const cw = F.mk({ layer: 'standard' }); F.render(cw); run(cw); cw.kitSelect(['w7'], 'set'); F.render(cw); const v = cw.renderVals(), pv = v.panels.filter(x => x.id === 'windows')[0], tv = pv.tools.filter(x => x.tour === 'tool-windows-detail')[0];
    tv.toggle(); const R = F.render(cw, 'detail'); need(R.rendered.has('lpop-win-detail') && (cw._hits['pb-win-detail-1'] || []).length >= 5, 'V14.5: the window\'s detail draws its trace and posterior beside the windows panel');
    need(/window \d+ of S\d+, [\d.]+ s, gate p [\d.]+/.test(cw._LP('win-detail').blocks[0].text(cw._S())), 'the detail names the window and its gate p'); }
  // the marginals of 23 parameters scroll inside their box when it is short (kit contentHeight, after a run)
  { const cm = F.mk({ layer: 'standard' }); F.render(cm); run(cm); F.render(cm); const m = cm._scrollMax('marginals'), bh = cm._size('marginals').h;
    if (cm._size('marginals').w < 560 && bh < 20 + 36 + 23 * 12) { need(m > 0, 'marginals taller than their box scroll'); const h0 = cm._hits.marginals.length; cm._scrollBy('marginals', 1e9); F.render(cm); need(cm._tall.marginals.off === m, 'marginals scroll to their end');
      need(cm._hits.marginals.every(h => h.y1 >= 0 && h.y0 <= bh) && h0 > 0, 'marginals: hit regions only for the visible rows'); } else need(m === 0, 'marginals fit their box: no scrolling'); }
  // the conditional panels (V14.5)
  const cc = F.mk({ layer: 'standard', preset: 'conditional' }); F.render(cc); run(cc); F.render(cc); need(cc._status('cond').kind === 'ok' && /density on a grid/.test(cc._status('cond').reason), 'V14.5: the conditionals\' status says what they need and how they were computed');
  cc._setParam('cond_point', 'draw'); cc._setParam('cond_draw', 123); F.render(cc); need(cc._status('cond').kind === 'stale', 'GD4: a changed conditioning point marks the conditionals stale');
  run(cc); need(cc._results().cond.draw === 123, 'V14.5: a chosen conditioning draw');
  // the span: the navigator offers its range as the span (a fix, never applied silently)
  const cs = F.mk({}); F.render(cs); cs.kitSetTime(5.12, 20.48); const pr = cs._problems().filter(q => q.id === 'nav-span')[0]; need(pr && pr.severity === 'advice' && pr.fixes[0].patch.span_a === 5.12, 'the navigator\'s range offered as the span');
  need(cs._params().span_a === 0, 'the span is not changed silently'); cs._setParam('span_a', 28); cs._setParam('span_b', 29.5); need(cs._problems().some(q => q.severity === 'refuse' && /^No whole window in the span:/.test(q.id)), 'a span with no whole window refuses the run');
  // GD7: the keys of the inference section
  need(L.params.every(q => /^inference\./.test(q.key)), 'GD7: every key in the inference section');
  // file size, ASCII
  need(F.html.length < 2.5e6, 'the built file is at most 2.5 MB: ' + F.html.length);
  const src = ['post_layout.js', 'post_core.js', 'post_data.py', 'gen_post.py', 'post_check.js', 'make_tours.py', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
  need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF'); }
// ---------------------------------------------------------------- (E) the drawings apart from the illustrative data
{ const CUT = /^[ \t]*\/\/ @illustrative\b[\s\S]*?^[ \t]*\/\/ @end\b[^\n]*\n/gm, SRC = ['post_layout.js', 'post_core.js'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')), LEFT = SRC.map(t => t.replace(CUT, ''));   // build_pages.py's _CUT
  const bare = LEFT.map(t => t.replace(/^if \(typeof module.*$/m, '').replace(/^\s*\/\/.*$/gm, '')), quoted = bare.join('').replace(/'(\\.|[^'\\\n])*'|"(\\.|[^"\\\n])*"/g, "''").replace(/ \/\/ .*$/gm, '');   // without comments and texts
  need(SRC.map(t => t.match(CUT).length).join() === '6,1' && LEFT.every(t => !/@illustrative|\/\/ @end/.test(t)) && !bare[1].trim(), 'E: the marked blocks are whole; nothing of post_core.js is left');
  const words = quoted.match(/\b(postCore|K|D|SD|SIM|compute|gateFor|infer|mixture|windowDraws|conditional\(|summaries\(|quantileS|sorted|well)\b/g) || []; need(words.length === 0, 'E: no generator and no name of the frame\'s data outside the marked blocks (' + words.join(', ') + ')');
  need([...quoted.matchAll(/kit\.data\.(\w+)/g)].every(m => ['model', 'n_sub', 'window_s', 'batch_rows', 'gate', 'subject', 'subjects'].indexOf(m[1]) >= 0), 'E: of kit.data only the documented fields are read');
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
  function around(c) { const L = c._L(), S = c._S('windows'), r = recorder(), d = L.popovers.filter(q => q.id === 'win-detail')[0]; c._cb(d.blocks[1].draw, [r.ctx, { x: 0, y: 0, w: 330, h: 180 }, S, c._lib().D], [], 'detail');
    return JSON.stringify([c._time(), L.time.marks(S), L.time.activity(S), c._problems(), L.railPages[0].rows(S), L.popovers[0].blocks[2].rows(S).map(q => [q.id, q.name, q.value]), L.popovers[0].blocks[0].text(S), d.blocks[0].text(S), r.log]).replace(/culture_01\.h5/g, 'culture_01'); }
  function give(c, R, W) { c.setState({ results: { [c._skey()]: R }, ranWith: { [c._skey()]: Object.keys(R).reduce((o, k) => { o[k] = Object.assign({}, W[k], { ex: null }); return o; }, {}) } }); c._resLatest = null; c._ranLatest = null; return c; }
  const clean = v => { const o = Object.assign({}, v); delete o.sim; return o; }, KD = (() => { const c = F.mk({}); return Object.assign({}, c._S().data); })(), pageData = Object.assign({}, KD); delete pageData.sim;
  const VIEWS = [{}, { pairs: { pick: 'all', coord: 'unit' }, cond: { pick: 'all' }, corr: { order: 'model' }, members: { order: 'spread' }, windows: { param: 4, sub: 2 }, marginals: { order: 'model', coord: 'unit' }, ccorr: { side: 'cond' }, sloppy: { stiff: 1, sloppy: 2 } }];
  const kept = {};
  ['well', 'mis'].forEach(ex => { const a = F.mk({ example: ex, layer: 'author' }); F.render(a); a._runGo(); a._flush(); a.setState({ route: 'hpc' }); a._loadResults(); a.setState({ route: 'local' });
    const R = {}; Object.keys(a._results()).forEach(k => { R[k] = clean(a._results()[k]); }); const W = a._ranWith(); kept[ex] = { R, W };
    need(D.model.every((m, j) => R.cond.one(j) === a._results().cond.sim.one[j].f && R.cond.lim[j][0] === a._results().cond.sim.grids[j].lo), 'E: ' + ex + ': the conditionals drawn are those compared with numpy');
    need([[2, 7], [11, 5]].every(q => R.summaries.h2(q[0], q[1]).every((row, m) => row.every((v, n) => v === R.summaries.h2(q[1], q[0])[n][m])) && R.cond.two(q[0], q[1]).every((row, m) => row.every((v, n) => v === R.cond.two(q[1], q[0])[n][m]))), 'E: ' + ex + ': a pair\'s matrix has the first parameter\'s index first, in both orders');
    // 1. the values alone give the same picture and the same words
    const b = give(page(pageData, { layer: 'author' }, D.T_rec), R, W); need(b._L().steps.every(s => !s.compute) && !b._L().example && !b._L().tourDo.mis && !b._L().tourOk.mis, 'E: the cut layout has no computation and no example');
    // the server's numbers come in typed rows: the same again
    const f = v => Float64Array.from(v), rows = v => v.map(f), q3 = q => Object.assign({}, q, { q05: f(q.q05), q50: f(q.q50), q95: f(q.q95) }), T = Object.assign({}, R, {
      windows: Object.assign({}, R.windows, { x: rows(R.windows.x) }), draws: Object.assign({}, R.draws, { S: Object.keys(R.draws.S).reduce((o, k) => { o[k] = f(R.draws.S[k]); return o; }, {}), r: rows(R.draws.r), lam: f(R.draws.lam), vec: k => f(R.draws.vec(k)), perWin: R.draws.perWin.map(q3), members: R.draws.members.map(q3) }),
      summaries: Object.assign({}, R.summaries, { h2: (i, j) => rows(R.summaries.h2(i, j)), spread: f(R.summaries.spread), priorVar: f(R.summaries.priorVar) }), cond: Object.assign({}, R.cond, { u: f(R.cond.u), one: i => f(R.cond.one(i)), two: (i, j) => rows(R.cond.two(i, j)), R: rows(R.cond.R) }), ppc: Object.assign({}, R.ppc, { rec: f(R.ppc.rec), band: rows(R.ppc.band), pband: rows(R.ppc.pband) }) });
    const t = give(page(pageData, { layer: 'author' }, D.T_rec), T, W);
    VIEWS.forEach((more, vi) => [[], ['w18', D.model[2].id]].forEach(sel => { [a, b, t].forEach(c => { c.kitSelect(sel, 'set'); c.setState({ more: more, hov: vi ? 'cell:5,3' : null }); });
      [[b, 'the values alone'], [t, 'typed rows']].forEach(([c, how]) => { a._L().panels.forEach((p, i) => [[900, 500], [400, 320]].forEach(sz => { const x = shown(a, p, sz), y = shown(c, c._L().panels[i], sz); need(x.pic === y.pic && x.say === y.say && !x.err.length && !y.err.length && x.hits > 0 && x.axes > 0, 'E: ' + p.id + ', ' + ex + ', view ' + vi + ', ' + sz + ': the same from ' + how + ' (' + (x.pic === y.pic) + ', ' + (x.say === y.say) + ' ' + x.err.concat(y.err).join('; ') + ')'); }));
        need(around(a) === around(c), 'E: ' + ex + ', view ' + vi + ': the navigator, the problems, the Model page, the chooser and the window\'s detail the same from ' + how); }); })); });
  // 2. nothing given, before a run and after a run that returned no value (the kit keeps `true`)
  const NOTHING = /^Nothing to draw: missing or not defined: /;
  [{}, { model: KD.model }].forEach(data => { const c = page(data, { layer: 'author' }); F.render(c, 'no data'); const A = JSON.parse(around(c)), page0 = A[4].slice(A[4].findIndex(q => q.k === 'batch rows')).filter(q => !q.head && q.k !== 'file'), told = A[8].filter(q => q[0] === 'fillText').map(q => q[1]).join(' ');   // the card above these rows is the project's (kit.project)
    need(A[0].T === 0 && !A[1].length && A[2] === null && !A[3].length && page0.length === 7 && page0.every(q => /^not known here/.test(q.v)) && /ordered after a run/.test(A[6]) && A[7] === 'no results yet' && /^Nothing to draw yet: run /.test(told), 'E: without data the navigator, the problems, the Model page, the chooser and the detail give no number: ' + JSON.stringify([A.slice(0, 4), page0, A.slice(6, 8), told]));
    c._runGo(); c._flush(); c._L().steps.forEach(s => c._compute(s.id, 'local')); F.render(c, 'no data, run'); need(Object.keys(c._results()).length === 6 && Object.values(c._results()).every(v => v === true), 'E: a step without its computation gives no value');
    c._L().panels.forEach(p => { const s = shown(c, p); need(!s.err.length && !s.axes && !s.hits && !s.legend && s.st.kind === 'needs' && NOTHING.test(s.st.reason) && s.words === s.st.reason && s.info === s.st.reason, 'E: ' + p.id + ' without a value: empty, the reason in the picture, the status and the information: ' + s.st.reason + ' | ' + s.words + s.err); });
    around(c); need(!(c._cbErr || []).length, 'E: no data: nothing throws: ' + (c._cbErr || []).join('; ')); });
  // 3. each value taken away in turn (absent, null, NaN for every number of it): the panel is as it was, or it says what is missing
  let nSame = 0, nEmpty = 0, nMark = 0; const nan = v => typeof v === 'number' ? NaN : typeof v === 'function' ? (...a) => nan(v(...a)) : Array.isArray(v) ? v.map(nan) : v && typeof v === 'object' ? Object.keys(v).reduce((o, k) => { o[k] = nan(v[k]); return o; }, {}) : v;
  const one = v => Array.isArray(v) ? (v.length ? v.map((q, i) => i ? q : one(q)) : v) : typeof v === 'function' ? (...a) => one(v(...a)) : v && typeof v === 'object' ? nan(v) : nan(v);   // only the first entry of a list NaN
  Object.keys(kept).forEach(ex => { const { R, W } = kept[ex], b = page(pageData, { layer: 'author' }, D.T_rec); b.kitSelect(['w18'], 'set'); give(b, R, W); const base = {}; b._L().panels.forEach(p => { base[p.id] = shown(b, p); });
    Object.keys(R).forEach(step => { const paths = []; Object.keys(R[step]).forEach(k => { paths.push([k]); const v = R[step][k]; if (v && typeof v === 'object' && !Array.isArray(v)) Object.keys(v).forEach(q => paths.push([k, q])); });
      paths.forEach(path => [() => undefined, () => null, nan, one].forEach((fn, j) => { const o = Object.assign({}, R[step]); if (path[1]) { o[path[0]] = Object.assign({}, o[path[0]]); o[path[0]][path[1]] = fn(o[path[0]][path[1]]); } else o[path[0]] = fn(o[path[0]]); give(b, Object.assign({}, R, { [step]: o }), W);
        b._L().panels.forEach(p => { const s = shown(b, p), x = base[p.id], same = s.pic === x.pic && s.say === x.say, empty = !s.axes && !s.hits && !s.legend && NOTHING.test(s.st.reason) && s.st.kind === 'needs' && s.words === s.st.reason, bad = /\b(null|undefined|NaN|Infinity)\b/.test(s.text.replace(/the null|a null|null set|"info":null/g, ''));
          const mark = !same && !empty && s.pic === x.pic && !bad;   // the picture stands; the status says that the gate's word on it is missing, or the sentence leaves it out
          if (same) nSame++; else if (empty) nEmpty++; else if (mark) nMark++; need(!s.err.length && (same || empty || (mark && step === 'gate' && (s.st.kind === 'needs' || p.id === 'windows' || p.id === 'window1'))), 'E: ' + ex + ': ' + p.id + ' without ' + step + '.' + path.join('.') + ' (' + ['absent', 'null', 'NaN', 'one NaN'][j] + '): ' + s.err.join() + s.say.slice(0, 200)); });
        const w = around(b); need(!/NaN|undefined/.test(w), 'E: without ' + step + '.' + path.join('.') + ' beside the panels: ' + w.slice(0, 200)); })); }); });
  need(nEmpty > 400, 'E: empty panels seen'); console.log('(E) panels with a value taken away: ' + nSame + ' as they were, ' + nEmpty + ' empty with the reason, ' + nMark + ' with the gate\'s mark missing and said'); }
process.exit(K.report(F));
