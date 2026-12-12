// node post_check.js [frame] : the Posteriors layout checked by the kit's own check (kit_check.js: GD0-GD11, V1, V5.4,
// V8.1), then its own rules and numbers (V14): the steps and their dependencies (the predictive check HPC only), the
// numbers against post_ref.json (numpy / scipy: quantiles, contraction, correlations in z, the stiff and sloppy
// directions in log-parameters, per window and per network, the gate and its size band, the coverage and its band,
// the EXACT conditionals and the conditional correlation matrix of the posterior's own density, the predictive check's
// band, features and tail probabilities), the node's own recomputation of the gate, the conditionals' weights and the
// tail probabilities, the flags, the names from the model, colour only for the members, the pairs' choice, the
// sources pure ASCII. Usage: flock /tmp/heavy.lock node post_check.js [frame]
const K = require(__dirname + '/../shared/kit/kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/post/Posteriors.dc.html';
const DIR = '/home/claude/work/frames_d232/post/data/';
const F = K.load(FRAME);
K.all(F);
const need = F.need;
const D = JSON.parse(fs.readFileSync(DIR + 'post_data.json', 'utf8')), REF = JSON.parse(fs.readFileSync(DIR + 'post_ref.json', 'utf8'));
const close = (a, b, tol) => Math.abs(a - b) <= (tol || 1e-9) * Math.max(1, Math.abs(b));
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
  need(JSON.stringify(R.windows.rows) === JSON.stringify(cf.rows) && r.pooled.length === f.n_draws, tag + ': the windows in the span and the number of draws');
  ['q05', 'q50', 'q95', 'mean', 'sd', 'contraction'].forEach(q => f[q].forEach((v, j) => cmp(v, r.S[q][j])));
  f.corr.forEach((row, a) => row.forEach((v, b) => cmp(v, r.corr[a][b]))); f.eig.forEach((v, j) => cmp(v, r.eig.vals[j])); f.vec.forEach((row, a) => row.forEach((v, k) => cmp(v, r.eig.vecs[k][a])));
  ['wq05', 'wq50', 'wq95'].forEach((q, qi) => f[q].forEach((row, w) => row.forEach((v, j) => cmp(v, r.perWin[w][['q05', 'q50', 'q95'][qi]][j])))); f.wcontr.forEach((row, w) => row.forEach((v, j) => cmp(v, r.perWin[w].contraction[j])));
  f.mem.forEach((m, mi) => m.forEach((row, qi) => row.forEach((v, j) => cmp(v, r.members[mi][['q05', 'q50', 'q95'][qi]][j]))));
  need(worst < 1e-9, tag + ': quantiles, contraction, correlations in z, eigen-decomposition in log-parameters, per window, per network against numpy: ' + worst.toExponential(2));
  need(JSON.stringify(r.order) === JSON.stringify(f.order) && JSON.stringify(r.aoe) === JSON.stringify(f.aoe), tag + ': the order by contraction and the angular order');
  if (ci === 0) {
    const g = REF['gate_' + ex], G = R.gate; need(G.win.every((q, i) => close(q.p, g.p[i], 1e-12) && q.flag === g.flag[i]), tag + ': the gate\'s p-values and flags');
    const mine = D.ex[ex].gate_c.map(cc => (1 + D.gate.null_c.filter(x => x >= cc).length) / (1 + D.gate.null_c.length)); need(G.win.every((q, i) => q.p === mine[i]), tag + ': the p-values recomputed here');
    need(G.size.k_gate === REF.size.k_gate && close(G.size.size_lo, REF.size.size_lo, 1e-9) && close(G.size.size_hi, REF.size.size_hi, 1e-9), tag + ': the size band against scipy');
    need(G.flagged === (ex === 'mis'), tag + ': the recording flagged only in the misspecified example');
    const Sm = R.summaries; need(Sm.cov.every((v, i) => close(v, REF['cov_' + ex][i])) && Sm.band.lo.every((v, i) => close(v, REF.band.lo[i])) && Sm.band.hi.every((v, i) => close(v, REF.band.hi[i])), tag + ': the coverage and its binomial band against scipy');
    // the conditionals: exact from the mixture, against numpy; the node's own recomputation of one conditional's weights
    const Cd = R.cond, fc = f.cond; let w1 = 0; fc.one.forEach((q, j) => { w1 = Math.max(w1, Math.abs(q.lo - Cd.one[j].lo)); q.f.forEach((v, gq) => { w1 = Math.max(w1, Math.abs(v - Cd.one[j].f[gq]) / Math.max(1, Math.abs(v))); }); });
    let w2 = 0; fc.ccorr.forEach((row, a) => row.forEach((v, b) => { w2 = Math.max(w2, Math.abs(v - Cd.ccorr[a][b])); }));
    need(Cd.point === fc.point && JSON.stringify(Cd.draws) === JSON.stringify(fc.draws) && w1 < 1e-9 && w2 < 1e-9, tag + ': the conditionals (1-D on their grids) and the conditional correlation matrix against numpy: ' + w1.toExponential(2) + ', ' + w2.toExponential(2));
    { // an independent conditional: parameter 0 given the others at the point, by direct quadrature of the mixture's density along z_0
      const X = D.ex[ex], zs = Cd.zs, G1 = Cd.grids[0], comps = []; R.windows.rows.forEach(w => { const win = X.windows[w]; for (let m = 0; m < D.M; m++) comps.push({ m: win.mu.map((v, a) => v + win.ms * X.dm[m][a]), L: X.L[win.L] }); });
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
  run(cc); need(cc._results().cond.point === 123, 'V14.5: a chosen conditioning draw');
  // the span: the navigator offers its range as the span (a fix, never applied silently)
  const cs = F.mk({}); F.render(cs); cs.kitSetTime(5.12, 20.48); const pr = cs._problems().filter(q => q.id === 'nav-span')[0]; need(pr && pr.severity === 'advice' && pr.fixes[0].patch.span_a === 5.12, 'the navigator\'s range offered as the span');
  need(cs._params().span_a === 0, 'the span is not changed silently'); cs._setParam('span_a', 28); cs._setParam('span_b', 29.5); need(cs._problems().some(q => q.severity === 'refuse' && q.id === 'no-window'), 'a span with no whole window refuses the run');
  // GD7: the keys of the inference section
  need(L.params.every(q => /^inference\./.test(q.key)), 'GD7: every key in the inference section');
  // file size, ASCII
  need(F.html.length < 2.5e6, 'the built file is at most 2.5 MB: ' + F.html.length);
  const src = ['post_layout.js', 'post_core.js', 'post_data.py', 'gen_post.py', 'post_check.js', 'make_tours.py', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
  need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF'); }
process.exit(K.report(F));
