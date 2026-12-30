// node dyn_check.js [frame] : the Neuronal dynamics frame checked by the kit's own check (kit_check.js, GD0-GD11, V1,
// V5.4, V8.1), then its numbers and its own rules (V13):
//   A. the data are Processing's: the trains, the subregions, the windows recomputed here from prep_core.js / proc_core.js;
//   B. the frame's two steps (rates, PCA by Jacobi in the page) against dyn_data.py's numpy / scipy reference, every case;
//   C. a third, independent computation written here from the raw trains (histogram by binary search on the edges,
//      the Gaussian kernel by its definition, the covariance, eigenpairs by power iteration with deflation) against
//      the same reference;
//      and the recording's bursts of the first step against numpy, four shares, both recordings, exactly;
//   D. V13's panels, view, playback, decay, loadings, components, problems, flag, keys, texts;
//   E. drawing apart from data: the layout without its marked blocks makes no value, and a missing one empties the panel.
// Tolerances: frame vs numpy 1e-8 relative (rates, eigenvalues, fractions) and 1e-7 absolute on unit-norm loadings;
// power iteration vs numpy 1e-7 relative on eigenvalues, and loadings / scores only for components whose eigenvalue
// is separated from its neighbours by more than 5 % (else the eigenvector is ill-defined and only the eigenvalue is
// compared). Sign of each component: its loading of largest absolute value positive (the frame's and dyn_data.py's).
const K = require(__dirname + '/../shared/kit/kit_check.js');
const fs = require('fs'), path = require('path');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/dyn/Dynamics.dc.html', OUT = path.dirname(path.resolve(FRAME));   // its data are beside it, in data/
const F = K.load(FRAME);
// F, first: every step stands in exactly one stage, and every stage has a step. Asked before anything reads them: the rest would throw
{ const L = F.mk({})._L(), n0 = F.fails, at = id => L.views.stages.filter(g => (g.steps || []).indexOf(id) >= 0).map(g => g.id);
  L.steps.forEach(s => F.need(at(s.id).length === 1, 'F: the step ' + s.id + ' stands in exactly one stage: ' + (at(s.id).join(', ') || 'in none')));
  L.views.stages.forEach(g => F.need((g.steps || []).length > 0 && g.steps.every(id => L.steps.some(s => s.id === id)), 'F: the stage ' + g.id + ' has steps, all of the layout: ' + ((g.steps || []).join(', ') || 'none')));
  if (F.fails > n0) process.exit(K.report(F)); }
K.all(F);
const REFUSED = [];   // the checks that wait for a promise
const need = F.need;
const DATA = JSON.parse(fs.readFileSync(OUT + '/data/dyn_data.json', 'utf8')), D = DATA.recs.culture_01;
const REF = JSON.parse(fs.readFileSync(OUT + '/data/dyn_ref.json', 'utf8'));
const rel = (a, b) => Math.abs(a - b) / Math.max(1e-300, Math.abs(b));
const close = (a, b, tol) => Math.abs(a - b) <= tol * Math.max(1, Math.abs(b));

// ---------------------------------------------------------------- A. the data are Processing's (both recordings of its list)
[[0, 'culture_01'], [2, 'culture_03']].forEach(([fi, nm]) => { const D = DATA.recs[nm];
  const prepCore = require(path.join(__dirname, '..', 'prep', 'prep_core.js')), procCore = require(path.join(__dirname, '..', 'processing', 'proc_core.js'));
  const P = prepCore(), B = procCore(P), DF = P.DEFAULTS, f = P.folder('illustrative')[fi];
  const rec = P.recording(DF.fs_raw_hz, DF.grid_width, DF.index_base, f.T, f.seed);
  need(D.recording === nm && f.name === nm && D.seed === f.seed, 'A: ' + nm + ' is Processing\'s (seed ' + f.seed + ')');
  need(JSON.stringify(D.ids) === JSON.stringify(rec.ids), 'A: the same electrodes');
  let worst = 0; rec.ids.forEach((e, i) => { const s = rec.spikes[e]; if (s.length !== D.trains[i].length) worst = Infinity; else s.forEach((k, q) => { worst = Math.max(worst, Math.abs(k / rec.fs - D.trains[i][q])); }); });
  need(worst <= 1e-6, 'A: the trains are prep_core recording() (sample / fs), to 1e-6 s: ' + worst);
  const part = B.partitionWith(rec, P.rates(rec), DF, null, []);
  need(JSON.stringify(part.subs.map(s => s.members)) === JSON.stringify(D.subregions.map(s => s.members)), 'A: the subregions are Processing\'s partition at the defaults');
  const st = P.windowsOf(P.nBins(rec.T_rec, DF.w_size_s), 256).map(a => [a * DF.w_size_s, (a + 256) * DF.w_size_s]);
  need(st.length === D.windows.length && st.every((w, i) => Math.abs(w[0] - D.windows[i][0]) < 1e-9 && Math.abs(w[1] - D.windows[i][1]) < 1e-9), 'A: the windows are Processing\'s (W = 256 bins of 0.02 s)');
  // the recording's bursts: every one holds at least burst_need electrodes inside their own MaxInterval bursts
  const act = rec.ids.map((e, i) => D.active[i]), per = rec.ids.map(e => { const s2 = B.statsOf(rec.spikes[e], rec.fs, 0, rec.T_rec, B.BURST_DEFAULT); return s2.bursts.map(c => [s2.times[c[0]], s2.times[c[1]]]); });
  D.bursts.forEach((q, j) => { const m = (q[0] + q[1]) / 2; let n = 0; per.forEach((L, i) => { if (act[i] && L.some(b => m >= b[0] - 1e-6 && m <= b[1] + 1e-6)) n++; }); need(n >= D.burst_need, 'A: burst ' + (j + 1) + ' holds ' + n + ' electrodes in a burst (>= ' + D.burst_need + ')'); });
  need(D.bursts.length === rec.bursts.length && D.bursts.every((q, j) => Math.abs(q[0] - rec.bursts[j]) < 0.35), 'A: one recording burst per planted burst onset (' + D.bursts.length + ')');
});

// ---------------------------------------------------------------- B. the frame's steps against numpy / scipy
function runCase(cfg, props, rec) { const c = F.mk(props || {}); F.render(c); if (rec && rec !== 'culture_01') { c.renderVals().subjSet({ target: { value: rec } }); F.render(c); } Object.keys(cfg).forEach(k => c._setParam(k, cfg[k])); c._runGo(); c._flush(); return c; }
REF.cases.forEach((rc, ci) => {
  const tag = 'B case ' + (ci + 1) + ' (' + rc.rec + ', ' + (rc.cfg.electrodes.length || 'all active') + ' electrodes' + (rc.cfg.standardise ? ', standardised' : '') + ')';
  const c = runCase(rc.cfg, null, rc.rec), R = c._results().rates, P = c._results().pca;
  need(!!R && !!P, tag + ': both steps ran');
  if (!R || !P) return;
  need(R.K === rc.T && R.E === rc.E && JSON.stringify(R.ids) === JSON.stringify(rc.ids) && R.dropped === rc.dropped, tag + ': T, E, the electrodes (' + R.K + ' x ' + R.E + ')');
  need(close(R.t[0], rc.t_first, 1e-12) && close(R.t[R.K - 1], rc.t_last, 1e-12), tag + ': the bins\' centres');
  let s = 0; R.X.forEach(x => x.forEach(v => { s += v; })); need(rel(s, rc.X_sum) < 1e-9, tag + ': the sum of the rates ' + s + ' vs ' + rc.X_sum);
  const rows = [0, Math.floor(R.K / 2), R.K - 1]; let wr = 0; rows.forEach((t, q) => R.X.forEach((x, e) => { wr = Math.max(wr, Math.abs(x[t] - rc.X_rows[q][e]) / Math.max(1, Math.abs(rc.X_rows[q][e]))); }));
  need(wr < 1e-9, tag + ': x_e(t) on three rows (worst ' + wr.toExponential(2) + ')');
  let wl = 0; rc.lam.forEach((l, k) => { wl = Math.max(wl, Math.abs(P.lam[k] - l) / rc.lam[0]); }); need(wl < 1e-8, tag + ': the eigenvalues (worst ' + wl.toExponential(2) + ' of lambda_1)');
  let wf = 0; rc.F.forEach((v, k) => { wf = Math.max(wf, Math.abs(P.F[k] - v)); }); need(wf < 1e-8, tag + ': the cumulative fractions (worst ' + wf.toExponential(2) + ')');
  need(P.kstar === rc.kstar, tag + ': k* = ' + P.kstar + ' (numpy ' + rc.kstar + ')');
  // loadings: compared where the component is separated from its neighbours (gap > 5 %)
  const L = P.lam, sep = k => (k === 0 || (L[k - 1] - L[k]) / L[k - 1] > 0.05) && (k + 1 >= L.length || (L[k] - L[k + 1]) / L[k] > 0.05);
  let nv = 0, wv = 0; rc.V.forEach((v, k) => { if (!sep(k)) return; nv++; v.forEach((w, e) => { wv = Math.max(wv, Math.abs(P.V[k][e] - w)); }); });
  need(nv >= 1 && wv < 1e-7, tag + ': the loadings of the ' + nv + ' separated components, signs included (worst ' + wv.toExponential(2) + ')');
  let wy = 0; const yr = [0, Math.floor(R.K / 3), R.K - 1]; yr.forEach((t, q) => rc.Y_rows[q].forEach((y, k) => { if (sep(k)) wy = Math.max(wy, Math.abs(P.Y[t][k] - y) / Math.max(1, rc.Y_absmax[k])); }));
  need(wy < 1e-7, tag + ': the scores y_k(t) of the separated components (worst ' + wy.toExponential(2) + ' of their range)');
  need(P.V.every(v => { let b = 0; v.forEach(w => { if (Math.abs(w) > Math.abs(b)) b = w; }); return b > 0; }), tag + ': sign convention, the largest loading of each component positive');
  need(P.V.every(v => Math.abs(v.reduce((a, w) => a + w * w, 0) - 1) < 1e-9), tag + ': unit loadings');
});

// the recording's bursts, which the first step makes with the share of the active electrodes
REF.bursts.forEach(q => { const V = runCase({ burst_min_fraction: q.share }, null, q.rec)._results().rates, tag = 'B bursts (' + q.rec + ', ' + 100 * q.share + ' %)';
  need(JSON.stringify(V.bursts) === JSON.stringify(q.list) && V.need === q.need && V.minFraction === q.share, tag + ': ' + V.bursts.length + ' bursts, at least ' + V.need + ' electrodes (numpy ' + q.list.length + ', ' + q.need + ')'); });
// fewer than two electrodes with activity, or fewer than the components asked for: refused by the engine, no value here
{ const c = runCase({}), E = c._results().rates, run = (n, more) => { const L = c._L(), R = Object.assign({}, E, { X: E.X.slice(0, n), ids: E.ids.slice(0, n), E: n }); return L.steps[1].compute(Object.assign({}, c._params(), more || {}), null, { rates: R }); };
  [0, 1].forEach(n => need(run(n) === null, 'B: ' + n + ' electrodes: no PCA'));
  need(run(2) === null && run(2, { n_keep: 2 }).Y.length === E.K, 'B: more components than electrodes: refused; as many: computed'); need(!c._step('pca').run, 'B: a PCA that is not refused is simulated as before'); }

// ---------------------------------------------------------------- C. an independent computation from the raw trains
function indep(cfg, D) {
  const dt = cfg.bin_s, t0 = cfg.span_start, Kb = Math.floor(((cfg.span_to_end ? D.T : Math.min(cfg.span_end, D.T)) - t0) / dt + 1e-9), edges = []; for (let k = 0; k <= Kb; k++) edges.push(t0 + k * dt);
  const want = new Set(cfg.electrodes), idx = D.ids.map((e, i) => i).filter(i => cfg.electrodes.length ? want.has(D.ids[i]) : D.active[i]);
  const sb = cfg.smooth_s / dt, rad = Math.trunc(4 * sb + 0.5), w = []; for (let m = -rad; m <= rad; m++) w.push(Math.exp(-m * m / (2 * sb * sb))); const ws = w.reduce((a, b) => a + b, 0);
  const refl = i => { const n = Kb, p = 2 * n; let j = ((i % p) + p) % p; return j < n ? j : p - 1 - j; };
  const cols = [];
  idx.forEach(i => { const c = new Array(Kb).fill(0); D.trains[i].forEach(t => { if (t < edges[0] || t > edges[Kb]) return; let lo = 0, hi = Kb; while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (edges[mid] <= t) lo = mid; else hi = mid; } c[t === edges[Kb] ? Kb - 1 : lo]++; });
    const x = c.map((v, k) => { let a = 0; for (let m = -rad; m <= rad; m++) a += w[m + rad] / ws * c[refl(k + m)]; return a / dt; });
    const mu = x.reduce((a, b) => a + b, 0) / Kb, va = x.reduce((a, b) => a + (b - mu) * (b - mu), 0); if (va > 0) cols.push({ x, mu, sd: Math.sqrt(va / (Kb - 1)) }); });
  const E = cols.length, Z = cols.map(q => q.x.map(v => (v - q.mu) / (cfg.standardise ? q.sd : 1)));
  const C = []; for (let e = 0; e < E; e++) { C.push(new Float64Array(E)); } for (let e = 0; e < E; e++) for (let f = e; f < E; f++) { let s = 0; for (let t = 0; t < Kb; t++) s += Z[e][t] * Z[f][t]; C[e][f] = C[f][e] = s / (Kb - 1); }
  let tr = 0; for (let e = 0; e < E; e++) tr += C[e][e];
  const m = Math.min(10, E), lam = [], vec = [];
  for (let k = 0; k < m; k++) { let v = new Float64Array(E).map((_, e) => 1 + 0.37 * Math.sin(1.7 * e + k)), l = 0;
    for (let it = 0; it < 40000; it++) { const u = new Float64Array(E); for (let e = 0; e < E; e++) { let s = 0; for (let f = 0; f < E; f++) s += C[e][f] * v[f]; u[e] = s; }
      for (let q = 0; q < k; q++) { let d = 0; for (let e = 0; e < E; e++) d += vec[q][e] * u[e]; for (let e = 0; e < E; e++) u[e] -= d * vec[q][e]; }
      let nn = 0; for (let e = 0; e < E; e++) nn += u[e] * u[e]; nn = Math.sqrt(nn); let l2 = 0; for (let e = 0; e < E; e++) l2 += v[e] * u[e];
      for (let e = 0; e < E; e++) v[e] = u[e] / nn; if (it > 50 && Math.abs(l2 - l) <= 1e-15 * Math.abs(l2)) { l = l2; break; } l = l2; }
    let b = 0; for (let e = 0; e < E; e++) if (Math.abs(v[e]) > Math.abs(b)) b = v[e]; if (b < 0) v = v.map(x => -x);
    lam.push(l); vec.push(v); }
  const F = []; let acc = 0; lam.forEach(l => { acc += l; F.push(acc / tr); });
  const Y = t => vec.map(v => { let s = 0; for (let e = 0; e < E; e++) s += Z[e][t] * v[e]; return s; });
  return { K: Kb, E, lam, F, tr, vec, Y };
}
REF.cases.forEach((rc, ci) => {
  const tag = 'C case ' + (ci + 1) + ' (' + rc.rec + ', independent)', I = indep(rc.cfg, DATA.recs[rc.rec]);
  need(I.K === rc.T && I.E === rc.E, tag + ': T and E');
  let wl = 0; I.lam.forEach((l, k) => { wl = Math.max(wl, rel(l, rc.lam[k])); }); need(wl < 1e-7, tag + ': ' + I.lam.length + ' eigenvalues by power iteration (worst relative ' + wl.toExponential(2) + ')');
  need(rel(I.tr, rc.lam_sum) < 1e-9, tag + ': the total variance (trace) ' + I.tr.toFixed(4));
  let wf = 0; I.F.forEach((v, k) => { wf = Math.max(wf, Math.abs(v - rc.F[k])); }); need(wf < 1e-8, tag + ': the cumulative fractions');
  const ks = I.F.findIndex(v => v >= rc.cfg.frac - 1e-12) + 1; if (ks > 0) need(ks === rc.kstar, tag + ': k* = ' + ks);
  const L = rc.lam, sep = k => (k === 0 || (L[k - 1] - L[k]) / L[k - 1] > 0.05) && (k + 1 >= L.length || (L[k] - L[k + 1]) / L[k] > 0.05);
  let wv = 0, nv = 0; I.vec.forEach((v, k) => { if (!sep(k) || !rc.V[k]) return; nv++; v.forEach((w, e) => { wv = Math.max(wv, Math.abs(w - rc.V[k][e])); }); });
  need(nv >= 1 && wv < 1e-5, tag + ': loadings of ' + nv + ' separated components (worst ' + wv.toExponential(2) + ')');
  const y0 = I.Y(0); let wy = 0; rc.Y_rows[0].forEach((y, k) => { if (sep(k)) wy = Math.max(wy, Math.abs(y0[k] - y) / Math.max(1, rc.Y_absmax[k])); }); need(wy < 1e-5, tag + ': first scores (worst ' + wy.toExponential(2) + ')');
});

// ---------------------------------------------------------------- D. V13: the panels and their behaviour
{
  const c = runCase({}), Lay = c._L(), ids = Lay.panels.map(p => p.id);
  need(['path', 'play', 'activity', 'decay', 'loadings', 'comps'].every(x => ids.indexOf(x) >= 0), 'D: the panels (a) path, (b) playback and activity, (c) eigenvalues, (d) loadings, (e) components in time');
  need(Lay.steps.map(s => s.id).join() === 'rates,pca' && Lay.steps[1].needs.join() === 'rates', 'D: run steps rates, then PCA (which needs the rates)');
  need(Lay.params.every(q => /^dynamics\./.test(q.key)), 'D: every key under dynamics');
  ['bin_s', 'smooth_s', 'standardise', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'burst_min_fraction', 'n_keep', 'frac'].forEach(k => need(Lay.params.some(q => q.id === k), 'D: parameter ' + k));
  need(!Lay.topbar.links && !(Lay.topbar.items || []).length, 'U6: no links or recording / model items of the layout in the top bar (the kit\'s Layouts menu)');
  need(Lay.topbar.subject.options.every(o => o.batch === 'DIV21'), 'U4: the recordings from the illustrative project, batch DIV21');
  need((Lay.railPages || []).length === 1 && Lay.railPages[0].kind === 'data' && !Lay.railPages[0].title, 'U5: the rail page by its kind');
  need(Lay.topbar.subject && Lay.topbar.subject.options.map(o => o.id).join() === 'culture_01,culture_03', 'D: the recording chooser holds Processing\'s two recordings');
  { const c3b = runCase({}, null, 'culture_03'); need(c3b._S().subject === 'culture_03' && Math.abs(c3b._time().T - DATA.recs.culture_03.T) < 1e-9 && c3b._results().rates.ids.length === REF.cases.filter(q => q.rec === 'culture_03')[0].E, 'D: culture_03 computed on its own trains (T ' + c3b._time().T.toFixed(2) + ' s)');
    need(c3b._L().time.marks(c3b._S()).filter(m => m.kind === 'burst').length === DATA.recs.culture_03.bursts.length, 'D: the marks follow the subject'); }
  { const c0 = F.mk({}); F.render(c0); const kinds = () => c0._L().time.marks(c0._S()).map(m => m.kind), leg = () => c0._legendOf('activity').map(g => g.name), row = () => c0._L().railPages[0].rows(c0._S()).filter(r => r.k === 'bursts')[0].v;
    need(kinds().every(k => k === 'window') && leg().indexOf('bursts') < 0 && /after the step Smoothed rates/.test(row()), 'U3: no bursts before the first step has run'); c0._runGo(); c0._flush(); need(kinds().filter(k => k === 'burst').length === D.bursts.length && leg().indexOf('bursts') >= 0 && /^9 \(at least 6/.test(row()), 'U3: they come with it: ' + row());
    c0._setParam('burst_min_fraction', 0.2); need(c0._stale('rates') && c0._stale('pca'), 'U3: another share makes both steps stale'); need(c0._L().model === null && !('model' in c0._L().topbar), 'K-h: a layout without a model');
    }
  need(F.markup.indexOf('href="Main.dc.html"') >= 0, 'D: "Viewer" in the top bar');
  // (a) the path: GD10 view in 1D 2D 3D, coloured by time, bursts' stretches, points linked with the marks, a marker
  const sp = c._viewSpec('path'), P = c._results().pca, R = c._results().rates;
  need(sp.paths[0].color === 'time' && sp.paths[0].c.length === R.K, 'D(a): the path over the span, coloured by time');
  need(new Set(sp.paths.filter(q => /^burst/.test(q.name)).map(q => q.name)).size === D.bursts.length, 'D(a): the ' + D.bursts.length + ' bursts as highlighted stretches');
  c.kitSelect(['w2'], 'set'); const sp2 = c._viewSpec('path'); need(sp2.paths.filter(q => q.name === 'window 2').length >= 1, 'D(a): a selected window highlighted as a stretch');
  const marks = Lay.time.marks(c._S()); need(sp.pts.filter(q => q.id !== 'now').length === D.bursts.length && sp.pts.every(q => !/^w/.test(q.id)) && sp.pts.every(q => q.id === 'now' || marks.some(m => m.id === q.id)), 'D(a): every point is a navigator mark (the same item)');
  need(sp.held && sp.held.length === 3 && Math.abs(sp.held[0] - REF.cases[0].lam[0] / REF.cases[0].lam_sum) < 1e-9, 'D(a): the variance held on the axes (the kit writes it with one decimal)');
  c.setState({ play: 5 }); [1, 2, 3].forEach(d => { c.setState({ dims: { path: d } }); F.render(c); const o = c._proj.path; need(o && o.dim === d && o.marker && Math.abs(o.marker.t - 5) < 1e-9, 'D(a): ' + d + 'D drawn with the kit\'s moving marker at the playback time'); });
  { const sp5 = c._viewSpec('path'); need(sp5.paths[0].width === 2.2 && sp5.paths.slice(1).every(q => q.marker === false && q.width >= 2.2), 'D-244 3: trajectories at 2.2 (1.4 x 1.6), the highlighted stretches with no marker of their own'); }
  const st = c._status('path'); need(st.kind !== 'flag' && /77\.8\s%/.test(st.reason) && /4 components reach/.test(st.reason), 'D(a) / D-244 2a: at the defaults the status is information, not a flag: ' + st.reason);
  // (b) playback: the path grows with the playback time, the tail is a view choice, the marker is y(tau)
  const cp = runCase({}, { preset: 'playback' }); cp.setState({ dims: { play: 3 }, sel: [] }); cp.kitSetTime(10, 17.5, 'move'); cp.setState({ play: 14.3 }); const g = cp._viewSpec('play');
  need(g.paths.length === 1 && g.paths[0].color === 'time' && g.paths[0].t[0] >= 10 - R.dt - 1e-9 && g.paths[0].t[g.paths[0].t.length - 1] <= 17.5 + R.dt + 1e-9, 'D(b): the path of the navigator\'s window, coloured by time');
  need(g.tail === 1 && g.play === 14.3 && g.paths[0].reveal === 'shadow' && g.paths[0].width === 2.2 && g.pts.every(q => q.t1 >= 10 && q.t0 <= 17.5 && /^b/.test(q.id)), 'D(b): tail 1 s, the playback time, shadow by default, the bursts of the window');
  cp.setState({ more: { play: { reveal: 'trail' } } }); need(cp._viewSpec('play').paths[0].reveal === 'trail' && cp._viewSpec('play').revealMode === 'trail', 'D-244 5: the trail mode from the more option');
  need(JSON.stringify(cp._L().time.speeds) === JSON.stringify([0.25, 0.5, 1, 2, 4, 'fit']) && cp._L().time.speed === 'fit', 'D-244 4: the speeds 0.25x to 4x and fit (default)');
  need(cp._L().cards.some(cd => cd.rows(cp._S()).some(r => r.more === 'play.reveal')), 'D-244 5: Path while playing on the Playback card');
  cp.setState({ more: { play: { tail: 5 } } }); need(cp._viewSpec('play').tail === 5, 'D(b): the tail is a view choice');
  [1, 2, 3].forEach(d => { cp.setState({ dims: { play: d } }); F.render(cp); const mk = cp._proj.play && cp._proj.play.marker; need(!!mk && Math.abs(mk.t - 14.3) < 1e-9, 'D(b): ' + d + 'D: the marker at the playback time'); });
  const a0 = cp._S('activity'); need(typeof a0.play === 'number', 'D(b): the activity panel has the playback time for its cursor');
  need(cp._L().panels.filter(p => p.id === 'play')[0].nav === 'full', 'D(b): the scrubber is the time navigator, with play');
  const c2 = F.mk({}); F.render(c2); c2.setState({ motion: false }); c2._togglePlay(); need(!c2._st().playing, 'D(b): with motion off playback does not run');
  const w = c2._time(); c2.setState({ play: w.a }); const nid = Object.keys(c2._NE || {})[0]; need(!!nid, 'D(b): the navigator is there to step'); if (nid) { c2._navEv(nid).key({ key: ']', preventDefault() {} }); need(c2._playT() > w.a, 'D(b): ] steps the playback with motion off'); }
  cp.setState({ more: { activity: { show: 'rate' } } }); F.render(cp); need(cp._axRec.activity.axes[0].y.name === 'population rate', 'D(b): the population rate instead of the raster');
  // (c) the decay: log axis, cumulative, k* marked
  F.render(c); const ax = c._axRec.decay.axes; need(ax.length === 2 && ax[0].y.name === 'eigenvalue \u03bb_{k}' && ax[1].y.name === 'cumulative fraction of variance', 'D(c): lambda_k on a log axis and the cumulative fraction');
  need(c._hits.decay.some(h => /reaches the fraction/.test(h.text) && h.id === 'k' + REF.cases[0].kstar), 'D(c): k* = ' + REF.cases[0].kstar + ' marked');
  // (d) the loadings over the probe, diverging ramp
  need(c._hits.loadings.length === D.ids.length && c._hits.loadings.filter(h => /not in the computation/.test(h.text)).length === D.ids.length - R.E, 'D(d): every electrode of the probe; those left out said so');
  c.setState({ more: { loadings: { comp: 2 } } }); F.render(c); need(c._hits.loadings.some(h => /PC2/.test(h.text)), 'D(d): the chosen component');
  // (e) the components against time
  need(c._axRec.comps.axes[0].y.name === 'score y_{k}' && c._axRec.comps.axes[0].y.unit === 'Hz', 'D(e): y_k(t) in Hz');
  // problems and their fixes
  c._setParam('span_start', 29.5); let pr = c._problems().filter(q => q.id === 'Span too short:dynamics.span.start_s')[0]; need(pr && pr.severity === 'refuse' && c.renderVals().runDis, 'D: a span shorter than 1 s refuses the run');
  c.renderVals().rpProbs.filter(q => q.tour === 'prob-Span too short:dynamics.span.start_s')[0].fixes[0].apply(); need(c._params().span_start === 0 && !c._problems().some(q => /^Span too short/.test(q.id)), 'D: its fix applies');
  { const line = o => { Object.keys(o).forEach(k => c._setParam(k, o[k])); const q = c._problems().filter(x => /^Span too short/.test(x.id))[0]; return q && q.line; };
    need(line({ span_to_end: false, span_start: 12, span_end: 8 }) === 'the span ends before it starts', 'P99-1: an end before the start'); need(line({ span_end: 12 }) === '0.0 s of the recording', 'P99-1: an end at the start'); need(line({ span_start: 40, span_end: 50 }) === 'it lies after the recording\'s end (30.0 s)', 'P99-1: a start after the end'); line({ span_to_end: true, span_start: 0, span_end: 20 }); }
  c._setParam('electrodes', D.subregions[1].members.slice()); c._setParam('n_keep', 10); need(c._problems().some(q => q.id === 'More components than electrodes:dynamics.pca.n_components' && q.severity === 'refuse'), 'D: more components than electrodes refuses');
  c._setParam('smooth_s', 0.01); c._setParam('bin_s', 0.05); need(c._problems().some(q => q.id === 'Smoothing narrower than a bin:dynamics.rates.smoothing_s' && q.severity === 'advice'), 'D: smoothing narrower than a bin is advice');
  const c3 = runCase({ frac: 0.5 }); need(c3._status('path').kind !== 'flag', 'D: never flagged for the fraction');
  // texts: every panel's information, the source tags, Cunningham and Yu abstract-only
  Lay.panels.forEach(p => { need(p.info.read.length >= 3 && p.info.read.some(t => /cannot tell/.test(t)), 'D: ' + p.id + ' says what the picture cannot tell'); need(p.info.sources.every(s => ['kb', 'abstract', 'docs', 'own'].indexOf(s.tag) >= 0), 'D: ' + p.id + ' sources tagged'); });
  need(Lay.panels.filter(p => p.info.sources.some(s => /nn\.3776/.test(s.text) && s.tag === 'abstract')).length >= 4, 'D: Cunningham and Yu 2014 cited, abstract only');
  const rp = Lay.panels.filter(p => p.id === 'path')[0].info.read.join(' '); ['Excursions', 'Loops', 'blob', 'drift', 'linear', 'not a neuron', 'bin and smoothing widths', 'electrodes are in'].forEach(w2 => need(rp.indexOf(w2) >= 0, 'D: the path\'s reading names "' + w2 + '"'));
  const dp = Lay.panels.filter(p => p.id === 'decay')[0].info.read.join(' '); need(/few components/i.test(dp) && /flat decay/i.test(dp), 'D: the decay\'s reading: few components, a flat decay');
  const pf = Lay.panels.filter(p => p.id === 'path')[0].info.what.formal.join(' '); ['x_{e}(t)', 'X = U S V^{T}', 'y_{k}(t) = (U S)_{tk}', 'lambda_{k} = S_{kk}^{2} / (T - 1)'].forEach(w2 => need(pf.indexOf(w2) >= 0, 'D: the formal definition has ' + w2));
  // the electrodes' picker (D-244 point 6): the same tool in Activity, Trajectories and Loadings; ONE selection
  { const ck = F.mk({}); F.render(ck); const Lk = ck._L(), pops = Lk.popovers, pk = pops.filter(q => q.id === 'picker')[0];
    need(['path', 'activity', 'loadings'].every(id => { const t = (Lk.panels.filter(p => p.id === id)[0].tools || [])[0]; return t && t.icon === 'probe' && t.opens === 'picker' && t.label === 'Choose electrodes'; }), 'D-244 6: the same probe tool in Activity, Trajectories and Loadings');
    need(pk.width === 212 && pops.filter(q => q.id === 'regions')[0].width === 176 && pk.blocks.map(b => b.kind).join() === 'text,canvas,actions', 'D-244 6: the picker\'s form is Processing\'s (212 / 176 px; count, probe, actions)');
    const reg = pops.filter(q => q.id === 'regions')[0].blocks[0].rows(ck._S()); need(reg.length === D.subregions.length && reg[1].selectIds.length === D.subregions[1].members.length, 'D: the regions list: the nine subregions');
    ck.kitSelect(reg[1].selectIds, 'set'); const btn = pk.blocks[2].buttons, use = btn.filter(b => b.id === 'use')[0];
    need(!use.dis(ck._S()), 'D: Use is offered for 9 selected'); ck._doTool(use); need(JSON.stringify(ck._params().electrodes.map(Number).sort((a, b) => a - b)) === JSON.stringify(D.subregions[1].members.slice().sort((a, b) => a - b)), 'D: Use writes the selection to dynamics.electrodes');
    need(/^\[/.test(ck._config().filter(r => r.id === 'electrodes')[0].text), 'D: the configuration holds the list');
    const hits = pk.blocks[1].draw(F.canvas(300, 300).ctx, { x: 0, y: 0, w: 212, h: 188 }, ck._S()); need(hits.length === D.ids.length && hits.filter(h => / in the computation/.test(h.text)).length === 9 && hits.filter(h => /selected/.test(h.text)).length === 9, 'D: the picker draws every electrode, 9 in the computation and 9 selected');
    // one selection: Loadings' own probe selects the same ids, and the picker and Activity see it at once
    ck._runGo(); ck._flush(); ck.setState({ zoom: null }); F.render(ck); const Pl = Lk.panels.filter(p => p.id === 'loadings')[0];
    need(!Pl.click && Pl.selects === true && (ck._hits.loadings || []).filter(h => /^e\d+$/.test(h.id)).length === D.ids.length, 'D-244 6: Loadings\' probe picks through the kit (selects, no click of its own; one hit per electrode, ids e<n>)');
    ck.kitSelect(['e' + D.subregions[0].members[0]], 'add'); const S1 = ck._S(); need(pk.blocks[1].draw(F.canvas(300, 300).ctx, { x: 0, y: 0, w: 212, h: 188 }, S1).filter(h => /selected/.test(h.text)).length === 10, 'D-244 6: what Loadings picks the picker shows at once');
    ck._doTool(btn.filter(b => b.id === 'whole')[0]); need(ck._params().electrodes.length === 0, 'D: Whole probe resets to the empty list (every active electrode)');
    btn.filter(b => b.id === 'invert')[0].do(ck._kitApi()); need(Object.keys(ck._S().sel).filter(k => /^e/.test(k)).length === D.ids.length - 10, 'D: Invert');
    btn.filter(b => b.id === 'clear')[0].do(ck._kitApi()); need(Object.keys(ck._S().sel).filter(k => /^e/.test(k)).length === 0, 'D: Clear'); }
  // D-243 3: every view is its own -- panning, zooming and rotating one leaves the other unchanged (both ways)
  { const cv = runCase({}, { preset: 'playall' }); F.render(cv); const V = cv._lib().V, views = cv._L().panels.filter(p => p.view).map(p => p.id);
    need(views.join() === 'path,play', 'D-243: the view panels: ' + views);
    [['path', 'play'], ['play', 'path']].forEach(([a, b]) => { [1, 2, 3].forEach(d => { cv.setState({ dims: { path: d, play: d } }); F.render(cv);
      const before = JSON.stringify(cv._cam(b)), projB = JSON.stringify((cv._proj[b] || {}).proj);
      cv._camLive = {}; cv._camLive[a] = V.wheel(V.drag(V.drag(cv._cam(a), 'pan', 30, -12), d === 3 ? 'orbit' : 'pan', 25, 9), 80, 60, -300, { w: 500, h: 400 }); cv._commitCam(a); F.render(cv);
      need(JSON.stringify(cv._cam(a)) !== JSON.stringify(V.defCam(d, [0, 1, 2])) && JSON.stringify(cv._cam(b)) === before && JSON.stringify((cv._proj[b] || {}).proj) === projB, 'D-243: ' + d + 'D: moving ' + a + ' leaves ' + b + ' as it was'); cv._resetCam(a); }); }); }
  { const L2 = F.mk({})._L(); need(L2.params.filter(q => q.kind === 'int' || q.kind === 'float').every(q => Array.isArray(q.range) && q.range.length === 2), 'D-243 2: every numeric parameter has a range'); }
  // fewer components kept than the picture has axes: said in the picture, and drawn in the dimension that they allow
  { const c1 = runCase({ n_keep: 2 }); c1.setState({ dims: { path: 3 } }); F.render(c1); need(/component 3 and the PCA kept 2/.test(c1._status('path').reason) && c1._axRec.path.empty, 'three axes for two components: ' + c1._status('path').reason); c1.setState({ dims: { path: 2 } }); F.render(c1); need(!c1._none('path') && !c1._axRec.path.empty, 'and drawn in 2D'); }
  // a PCA the engine refuses: the step has failed, the rates stand (electrode 0 is silent)
  need(Lay.problems(c._S()).length === c._problems().length && Lay.problems(c._S(), [{ id: 'x:', name: 'Processing has not been run for this recording', severity: 'refuse' }])[0].fixes[0].text === true, 'the engine\'s word that Processing has not run gets its way out');
  REFUSED.push((async () => { const c1 = F.mk({}); F.render(c1); c1._setParam('electrodes', [0, 104]); c1._setParam('n_keep', 1); need(c1._stepperSteps().length === 2, 'refused: two steps to run'); c1._runGo(); c1._flush(); for (let i = 0; i < 5; i++) await null; F.render(c1);
    const st = c1._stepperSteps(), pca = st.filter(q => q.id === 'pca')[0]; need(!c1._running() && 'rates' in c1._results() && !('pca' in c1._results()), 'refused: the rates are there, no PCA'); need(st[0].state === 'done' && pca.state === 'failed' && pca.reason === 'Too few electrodes: 1 electrode with activity', 'refused: the step is failed: ' + pca.state + ', ' + pca.reason); need(c1._stepperVals().stMiniText === '1 of 2', 'refused: 1 of 2');
    c1._L().panels.filter(p => p.step === 'pca').forEach(p => need(c1._status(p.id).kind === 'failed' && /at least two electrodes/.test(c1._none(p.id).reason), 'refused: ' + p.id + ' failed, its reason in the picture'));
    c1._setParam('electrodes', []); c1._setParam('n_keep', 3); c1._runGo(); c1._flush(); need('pca' in c1._results() && c1._stepperSteps().every(q => q.state === 'done'), 'refused: run again once it is fixed'); })());
  // the tours (every target is on the page: the kit's U13): each one walked, its actions done, what it waits for reached
  { const TJ = JSON.parse(fs.readFileSync(path.join(__dirname, 'dynamics.tours.json'), 'utf8')), L0 = c._L();
    need(fs.readFileSync(path.join(__dirname, 'dynamics.tours.json'), 'utf8') === fs.readFileSync(path.join(__dirname, '..', 'tours', 'dynamics.tours.json'), 'utf8'), 'D: the tours\' copy is the same file');
    TJ.tours.forEach(t => { const w = F.mk({ phase: null }); F.render(w); t.steps.forEach((st, i) => { w.setState({ pop: null, lp: [], zoom: null }); w._tourOpen(st.open); const R2 = F.render(w, 'tour walked ' + t.id + ' ' + i); need(R2.rendered.has(st.target), 'D: tour ' + t.id + ' walked, step ' + (i + 1) + ': ' + st.target + ' is there');
      if (st.action) { need(typeof (L0.tourDo || {})[st.action] === 'function' && typeof (L0.tourOk || {})[st.expect] === 'function', 'D: tour action ' + st.action + ', expectation ' + st.expect); w._L().tourDo[st.action](w._kitApi(), w); w._flush(); need(w._L().tourOk[st.expect](w._S()), 'D: tour ' + t.id + ': ' + st.action + ' does what the step waits for'); } }); need(!(w._cbErr || []).length, 'D: tour ' + t.id + ': no callback error ' + (w._cbErr || [])[0]); }); }
  // sources pure ASCII, LF
  const src = ['dyn_layout.js', 'dyn_data.py', 'dyn_dump.js', 'gen_dyn.py', 'dyn_check.js', 'dynamics.tours.json', 'render/make_scenarios.py', 'README.md'].filter(f => fs.existsSync(path.join(__dirname, f))).map(f => fs.readFileSync(path.join(__dirname, f), 'utf8')).join('');
  need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
  console.log('Jacobi sweeps at the defaults:', P.sweeps, '| E', R.E, 'T', R.K, '| F1..4', P.F.slice(0, 4).map(v => v.toFixed(4)).join(' '), '| k*', P.kstar);
}

// ---------------------------------------------------------------- E. drawing apart from data (SPEC, blocks 98 to 102, C1 and C2)
// what build_pages.py cuts computes or stands in for data; without it, or with a value missing, a panel is empty and says why
{
  const SRC = fs.readFileSync(path.join(__dirname, 'dyn_layout.js'), 'utf8'), CUT = /^[ \t]*\/\/ @illustrative\b[\s\S]*?^[ \t]*\/\/ @end\b[^\n]*\n/gm, REST = SRC.replace(CUT, '');   // build_pages.py's _CUT
  need((SRC.match(CUT) || []).length === 3 && !/@illustrative|\/\/ @end/.test(REST), 'E: the marked blocks are whole');
  ['dynCore', 'jacobi', 'gaussian', 'compute', 'planted\\[', 'planted\\.', 'seed', 'networkBursts', 'Jacobi', 'dyn_data', 'synchronous bursts\\.\''].forEach(w => need(!new RegExp(w).test(REST.replace(/^\s*\/\/.*$/gm, '')), 'E: outside the marked blocks no "' + w + '"'));
  need([...REST.replace(/^\s*\/\/.*$/gm, '').matchAll(/kit\.data\.(\w+)/g)].every(m => ['rec', 'order', 'subject_options'].indexOf(m[1]) >= 0), 'E: of kit.data only the documented fields are read');
  // a canvas that writes down everything asked of it
  const recorder = () => { const log = [], t = { kitAxes: [] }; const ctx = new Proxy(t, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return s => ({ width: 6 * String(s).length }); if (k === 'createLinearGradient') return () => ({ addColorStop() {} });
    return (...a) => { log.push(k + '(' + a.join(',') + ')'); }; }, set(o, k, v) { o[k] = v; log.push(k + '=' + v); return true; } }); return { ctx, log }; };
  const BAD = /NaN|undefined|null|Infinity/, words = log => log.map(q => (/^fillText\((.*),[^,]*,[^,]*\)$/.exec(q) || [])[1] || '').join(' ').trim();
  // what panel p shows in the state S: everything drawn, its hits, legend, status and result sentence
  // (the kit asks `pending` first, and then nothing of the panel's own: its reason stands in the picture)
  function shown(c, p, S) { const pd = p.pending(S); if (pd) return { none: pd.none, link: pd.link, drawn: false, hits: 0, all: JSON.stringify(pd), pic: '', res: [], legend: [], words: pd.none };
    const r = recorder(), D = c._lib().D; let hits = [], drawn = true;
    if (p.view) { const sp = p.view(S); drawn = !!sp; if (sp) { sp.sel = S.sel; sp.hov = null; sp.play = S.play; sp.win = [S.time.a, S.time.b]; const V = c._lib().V.draw(r.ctx, { w: 500, h: 400 }, sp, c._cam(p.id), S); hits = V.proj; } }
    else hits = p.draw(r.ctx, { x: 0, y: 0, w: 500, h: 400 }, S, D);
    const st = p.status ? p.status(S) : null, lg = p.legend(S).map(g => g.name), res = [].concat(p.info.result(S) || []);
    return { drawn, hits: hits.length, legend: lg, st, res, words: words(r.log), pic: r.log.join('\n') + JSON.stringify([hits, lg, st]), all: r.log.join('\n') + JSON.stringify([hits, lg, st, res]) }; }
  const empty = q => typeof q.none === 'string' && q.none.length > 20 && !/\d/.test(q.none.replace(/ \(\w+\)\.$/, '')) && !BAD.test(q.none);
  const swap = (S, step, k, v) => { const R = Object.assign({}, S.results); R[step] = Object.assign({}, R[step]); R[step][k] = v; return Object.assign({}, S, { results: R }); };

  // 1. the layout as the application has it, without a host and without a recording: it cannot make a value
  const html = fs.readFileSync(FRAME, 'utf8'), body = SRC.slice(0, SRC.lastIndexOf('if (typeof module')).trimEnd(), at = html.indexOf(body); need(at > 0, 'E: the frame holds this layout file');
  const page = path.join(fs.mkdtempSync(path.join(require('os').tmpdir(), 'dyn_check_')), 'cut.html'), bare = JSON.stringify({ order: DATA.order, subject_options: [{ id: 'culture_01', name: 'culture_01' }] });
  fs.writeFileSync(page, (html.slice(0, at) + body.replace(CUT, '') + html.slice(at + body.length)).replace(/^var KIT_DATA = .*;$/m, () => 'var KIT_DATA = ' + bare + ';'));
  const F2 = K.load(page); fs.rmSync(path.dirname(page), { recursive: true });
  ['guided', 'standard', 'expert', 'author'].forEach(layer => ['overview', 'playback', 'playall'].forEach(preset => { const c = F2.mk({ layer, preset }); F2.render(c); const S0 = c._S('activity'), act = shown(c, c._P('activity'), S0);
    need(empty(act) && /run Detection/.test(act.none) && act.link.href === 'Processing.dc.html', 'E: ' + layer + ', ' + preset + ': before Processing the activity is empty, with its reason'); need(!c._problems().some(q => /lectrodes|Span/.test(q.id)), 'E: nothing is said of electrodes or a span that are not known');
    const rows = c._L().railPages[0].rows(c._S()); need(rows.length === 2 && !/\d/.test(rows[1].v), 'E: the Data page says that nothing is here'); need(!/\d/.test(c._L().probe.count(c._S())), 'E: the picker counts nothing');
    need(c._L().time.marks(c._S()).length === 0 && c._L().time.activity(c._S()) === null, 'E: the navigator has no marks and no activity');
    c._L().panels.forEach(p => { c.setState({ zoom: p.id }); F2.render(c); need(c._status(p.id).kind === 'notrun' && /run Detection/.test(c._status(p.id).reason) && (c._axRec[p.id] || {}).empty, 'E: ' + p.id + ' says in its picture and its status to run Detection first'); }); c.setState({ zoom: null });
    c._compute('rates', 'local'); c._compute('pca', 'local'); F2.render(c); need(c._results().rates === true, 'E: a step without its computation gives no value');
    c._L().panels.forEach(p => { const q = shown(c, p, c._S(p.id)); need(empty(q), 'E: ' + layer + ', ' + preset + ': ' + p.id + ' is empty, with its reason: ' + JSON.stringify(q.none)); });
    need(!(c._cbErr || []).length, 'E: no drawing threw: ' + (c._cbErr || [])[0]); }));
  need(F2.fails === 0, 'E: the cut page renders: ' + F2.failed[0]);

  // 2. the frame's results with one field away at a time: a panel that reads it is empty, the others are as they were
  const c = runCase({}); F.render(c); const PN = c._L().panels, KD = c._S().data; let nEmpty = 0, nSame = 0, nWord = 0; const R0 = KD.rec.culture_01;
  const views = PN.flatMap(p => p.id === 'activity' ? [[p, { show: 'raster' }], [p, { show: 'rate' }]] : [[p, null]]).map(([p, v]) => { const S = Object.assign({}, c._S(p.id), v ? { view: v } : {}); return { p, S, full: shown(c, p, S) }; });
  views.forEach(({ p, full }) => need(full.drawn && full.hits > 0 && full.legend.length > 0 && full.res.length > 0 && !BAD.test(full.all.replace(/null/g, '')), 'E: ' + p.id + ' whole: drawn, no missing value in it'));
  { const R1 = Object.assign({}, R0, { trains: Object.assign({}, R0.trains) }); delete R1.trains[R0.ids[3]]; KD.rec.culture_01 = R1; views.filter(q => q.p.id === 'activity').forEach(({ p, S }) => need(empty(shown(c, p, S)), 'E: one electrode without its spikes: no raster')); KD.rec.culture_01 = R0; }
  ['rates', 'pca'].forEach(step => Object.keys(c._results()[step]).forEach(k => [undefined, null, NaN].forEach(v => views.forEach(({ p, S, full }) => { let q = null, err = ''; try { q = shown(c, p, swap(S, step, k, v)); } catch (e) { err = e.message; }
    const same = !!q && q.all === full.all, none = !!q && empty(q), fewer = !!q && q.pic === full.pic && (/^(in|out)Burst$/.test(k) || p.id === 'activity') && !BAD.test(q.res.join()) && q.res.join().length < full.res.join().length;   // the picture stands, the sentence that needs the value is left out: PC1's means; the peak of the rate beside the raster
    if (same) nSame++; else if (none) nEmpty++; else if (fewer) nWord++; need(same || none || fewer, 'E: ' + p.id + ' without ' + step + '.' + k + ' (' + v + '): ' + (err || q.res.join(' ').slice(0, 160))); }))));
  need(nEmpty > 100, 'E: ' + nEmpty + ' empty panels, ' + nSame + ' unchanged, ' + nWord + ' with a sentence less');
  // the recording's fields, one away at a time: never a number made of nothing
  Object.keys(R0).forEach(k => [undefined, null].forEach(v0 => { const R1 = Object.assign({}, R0); R1[k] = v0; KD.rec.culture_01 = R1; views.forEach(({ p, S }) => { let q = null, err = ''; try { q = shown(c, p, S); } catch (e) { err = e.message; } need(!!q && !BAD.test(q.all.replace(/null/g, '')) && !/undefined/.test(q.all), 'E: ' + p.id + ' without the recording\'s ' + k + ': ' + err); });
    [c._L().probe.electrodes, c._L().probe.regions, c._L().probe.status, c._L().time.marks, c._L().probe.count, c._L().railPages[0].rows].forEach(fn => { let t = ''; try { t = JSON.stringify(fn(c._S())); } catch (e) { t = 'undefined ' + e.message; } need(!/NaN|undefined|"v":null|"v":"?0\b/.test(t), 'E: without the recording\'s ' + k + ': ' + t.slice(0, 120)); });
    KD.rec.culture_01 = R0; }));
  // 3. no electrode with activity: the engine's population rate is then NaN
  { const v = views.filter(q => q.p.id === 'activity')[1], q = shown(c, v.p, swap(swap(swap(v.S, 'rates', 'pop', new Float64Array(5).fill(NaN)), 'rates', 'E', 0), 'rates', 'ids', [])); need(empty(q) && /^No chosen electrode/.test(q.none), 'E: no electrode with activity: empty, not 0 Hz'); }
  // rates that a PCA is refused for: every panel of the PCA says so, whether there is none or one of earlier rates
  views.filter(v => v.p.step === 'pca').forEach(v => { const A = Object.assign({}, c._results().rates, { E: 1, digest: 'one' }), B = c._results().pca, at = (P, R) => v.p.pending(Object.assign({}, v.S, { params: Object.assign({}, v.S.params, P), results: R }));
    [{ rates: A }, { rates: A, pca: B }].forEach(R => need(/^PCA needs at least two electrodes with activity over the span; there is 1\.$/.test((at({}, R) || {}).none), 'E: ' + v.p.id + ' says why the PCA is refused'));
    need(/at most 2 components; 3 are asked for/.test(at({}, { rates: Object.assign({}, A, { E: 2 }) }).none) && at({ n_keep: 2 }, { rates: Object.assign({}, A, { E: 2 }) }) === null, 'E: ' + v.p.id + ': more components than electrodes'); });
  // the raster is kept: put on the panel as it is, made anew when anything it is made of has changed
  { const doc = global.document, made = [], put = [], P = c._P('activity'), canvas = () => { const r = recorder(), cv = { width: 0, height: 0, getContext: () => r.ctx, log: r.log }; r.ctx.setTransform = r.ctx.drawImage = () => {}; made.push(cv); return cv; };
    global.document = Object.assign({}, doc, { createElement: canvas }); const S0 = Object.assign({}, c._S('activity'), { view: { show: 'raster' } });
    const draw = (o, w) => { const r = recorder(), n = made.length; r.ctx.canvas = { width: w || 500, height: 400 }; r.ctx.getTransform = () => null; r.ctx.setTransform = () => {}; r.ctx.drawImage = q => put.push(q); const hits = P.draw(r.ctx, { x: 0, y: 0, w: w || 500, h: 400 }, Object.assign({}, S0, o), c._lib().D); return { anew: made.length - n, hits, axes: r.ctx.kitAxes.length, log: r.log }; };
    const A = draw({}), A2 = draw({}), A3 = draw({ play: 7 }), direct = (() => { global.document = doc; const r = recorder(); const h = P.draw(r.ctx, { x: 0, y: 0, w: 500, h: 400 }, S0, c._lib().D); global.document = Object.assign({}, doc, { createElement: canvas }); return { h, axes: r.ctx.kitAxes.length }; })();
    need(A.anew === 1 && A2.anew === 0 && A3.anew === 0 && put.length === 3 && put.every(q => q === made[0]), 'E: the raster is made once, whatever the playback time'); need(JSON.stringify(A2.hits) === JSON.stringify(direct.h) && A2.axes === direct.axes, 'E: a kept raster gives the same hits and axes');
    need(A3.log.filter(q => /^moveTo/.test(q)).length === 1 && A3.log.join() !== A2.log.join(), 'E: the cursor is drawn over it'); const Re = KD.rec.culture_01, C2 = Object.assign({}, S0.C, { muted: '#123456' }), R2 = Object.assign({}, S0.results, { rates: Object.assign({}, S0.results.rates, { digest: 'other' }) });
    [['the span', { time: { a: 1, b: 9, T: 30 } }], ['the selection', { sel: { e104: true } }], ['a selected burst', { sel: { b2: true } }], ['the palette', { C: C2 }], ['the scale', { dpr: 2 }], ['the font', { font: 'Lora' }], ['the rates', { results: R2 }], ['no rates', { results: {} }], ['the recording', { subject: 'culture_03', results: {} }]].forEach(q => { draw({}); need(draw(q[1]).anew === 1, 'E: the raster is made anew for ' + q[0]); });
    draw({}); need(draw({}, 640).anew === 1, 'E: the raster is made anew for the size'); draw({}); KD.rec.culture_01 = Object.assign({}, Re, { trains: Object.assign({}, Re.trains) }); need(draw({}).anew === 1, 'E: and for other spikes'); KD.rec.culture_01 = Re;
    draw({ results: {} }); need(draw({ results: {}, params: Object.assign({}, S0.params, { electrodes: [104, 151] }) }).anew === 1, 'E: and for other electrodes before a run'); global.document = doc; }
  views.forEach(v => { const q = shown(c, v.p, swap(v.S, 'rates', 'digest', 'another')), two = ['path', 'play', 'loadings', 'comps'].indexOf(v.p.id) >= 0; need(two ? empty(q) && /earlier rates/.test(q.none) : q.all === v.full.all, 'E: ' + v.p.id + ' with a PCA of earlier rates'); });
  // a probe that is not square, and one whose pitch is not known
  { const v = views.filter(q => q.p.id === 'loadings')[0], put = o => { KD.rec.culture_01 = Object.assign({}, R0, o); const q = shown(c, v.p, v.S), r = recorder(); v.p.draw(r.ctx, { x: 0, y: 0, w: 500, h: 400 }, v.S, c._lib().D); KD.rec.culture_01 = R0; return { q, ax: r.ctx.kitAxes }; };
    const a = put({ pitch_um: null }), b = put({ rows: 20 }), n = put({ place: null }); need(a.q.hits === R0.ids.length && a.ax[0].x.name === 'column' && a.ax[0].y.name === 'row' && !/m$/.test(a.ax[0].x.unit || '') && !BAD.test(a.q.all.replace(/null/g, '')), 'E: no pitch: rows and columns by number'); need(b.q.hits === R0.ids.length && b.q.all !== v.full.all, 'E: 20 rows of 12'); need(empty(n.q = shown(c, v.p, (KD.rec.culture_01 = Object.assign({}, R0, { place: null }), v.S))) && /no regular grid/.test(n.q.none), 'E: no grid: no picture of the probe'); KD.rec.culture_01 = R0; }
  // 4. a recording without bursts is drawn
  views.forEach(({ p, S }) => { let S2 = S; [['rates', 'bursts', []], ['pca', 'cent', []], ['pca', 'inBurst', null], ['pca', 'nIn', 0]].forEach(q => { S2 = swap(S2, q[0], q[1], q[2]); }); const q = shown(c, p, S2); need(q.drawn && q.hits >= (p.view ? 0 : 1) && q.res.length > 0 && !BAD.test(q.all.replace(/null/g, '')), 'E: ' + p.id + ' of a recording without bursts'); });
  // 5. the server's arrays are typed: the same picture, to the last call
  { const f = a => Float64Array.from(a), V = c._results(), T = { rates: Object.assign({}, V.rates, { ids: Int32Array.from(V.rates.ids) }), pca: Object.assign({}, V.pca, { Y: V.pca.Y.map(f), V: V.pca.V.map(f), lam: f(V.pca.lam), F: f(V.pca.F), held: f(V.pca.held), cent: V.pca.cent.map(q => Object.assign({}, q, { c: f(q.c) })) }) };
    T.rates.digest = 'typed'; T.pca.digest = 'typed'; T.pca.from = 'typed'; const R1 = Object.assign({}, R0, { trains: {} }); Object.keys(R0.trains).forEach(e => { R1.trains[e] = f(R0.trains[e]); }); KD.rec.culture_01 = R1;
    views.forEach(({ p, S, full }) => need(shown(c, p, Object.assign({}, S, { results: T })).all === full.all, 'E: ' + p.id + ' from typed arrays is the same')); KD.rec.culture_01 = R0; }
}
// ---------------------------------------------------------------- F. the two views (SPEC, wave V, block V1)
async function two() { const X = F.mk({ phase: null, layer: 'guided' }), LY = X._L(), P = () => X._params(), n = l => l.length; let R = F.render(X, 'F: opened'); const end = () => { X._flush(); };
  need(X._phase() === 'settings' && LY.views.stages.map(g => g.id + ':' + g.name + ':' + g.steps.join() + ':' + g.check).join('|') === 'rates:Rates:rates:rates|pca:Trajectories:pca:overview' && LY.presets.find(p => p.id === 'rates').title === 'Rates', 'F: with nothing computed it opens in Settings, on two stages');
  { const Y = F.compile({ initial: () => ({ results: { [X._skey()]: { rates: {} } }, ran: { [X._skey()]: { rates: { params: {}, route: 'local' } } } }) }), y = new Y({}); need(y._phase() === 'results', 'F: with a result it opens in Results'); }
  LY.views.stages.forEach(g => need(!LY.presets.find(p => p.id === g.check).min, 'F: the preset ' + g.check + ' is in every layer')); LY.steps.forEach(s => need(/^M/.test(s.icon) && /\.$/.test(s.about) && s.brief(P()).length > 0, 'F: ' + s.id + ' has its icon, its sentence and its values')); LY.params.forEach(q => need(!!q.short && q.short.length <= 22, 'F: ' + q.id + ' has a short name'));
  need(LY.params.map(q => q.id + '=' + JSON.stringify(q.default) + '@' + q.key).join(' ') === 'bin_s=0.02@dynamics.rates.bin_s smooth_s=0.1@dynamics.rates.smoothing_s span_start=0@dynamics.span.start_s span_to_end=true@dynamics.span.to_end span_end=20@dynamics.span.end_s electrodes=[]@dynamics.electrodes burst_min_fraction=0.05@dynamics.network_bursts.min_fraction standardise=false@dynamics.pca.standardise n_keep=3@dynamics.pca.n_components frac=0.8@dynamics.pca.variance_fraction', 'F: the parameters, their defaults and their keys are those of the one-view layout');
  X._runStage('rates'); end(); need('rates' in X._results() && !('pca' in X._results()), 'F: the rates run without the PCA'); X.renderVals().setStages[0].open(); R = F.render(X, 'F: rates looked at'); need(X._phase() === 'results' && X._curPreset() === 'rates' && R.v.barText === LY.views.stages[0].guide && /leave out electrodes/.test(R.v.barText), 'F: the guide line: ' + R.v.barText);
  need(X._layout().panels.length > 0 && X._layout().panels.every(q => !X._none(q.id)), 'F: every panel of that screen is filled by the rates alone'); need(X._layout().panels.some(q => { const t = X._P(q.id).tools || []; return t.some(z => z.id === 'pick') && t.some(z => z.id === 'leave-out'); }), 'F: and electrodes can be chosen and left out on it');
  // what stands on each preset: the navigator (under Activity only where no other panel has it) and the card Playback (only beside its panel)
  { const Y = F.mk({ layer: 'author' }), at = {}; F.render(Y); LY.presets.forEach(p => { Y._applyPreset(p.id); const r = F.render(Y, 'F: preset ' + p.id); at[p.id] = r.v.panels.filter(q => q.hasNav).map(q => q.id).join() + '/' + r.v.lcards.map(q => q.title).join(); });
    need(JSON.stringify(at) === JSON.stringify({ overview: 'comps/', rates: 'activity/', playback: 'play/Playback', playall: 'play/Playback', single: '/' }), 'F: the navigator and the card Playback, preset by preset: ' + JSON.stringify(at)); }
  { const e = F.mk({ phase: 'settings' }), r = F.render(e, 'F: every electrode'); need(r.v.setStages[0].steps[0].ctl.find(q => q.tour === 'par-electrodes').idsVal === 'every active electrode', 'F: an empty list reads "every active electrode" in Settings'); }
  // Span end applies only while "To the recording's end" is off
  { const e = F.mk({ phase: 'settings', layer: 'author' }), END = 'the recording\'s end'; F.render(e); e._bdOpen('rates'); const step = w => F.render(e, 'F: span end, ' + w).v.setStages[0].steps[0], row = w => step(w).ctl.find(q => q.tour === 'par-span_end'), span = w => step(w).brief[1].t, val = () => e._withRows('activity').rows.find(q => q.tour === 'with-span_end').val;
    let r = row('on'); need(r.offOn && r.offVal === END && /is off\.$/.test(r.offWhy) && !r.stepper && !r.sugOn && span('on') === '0 s to the end', 'F: Span end while the span runs to the end: ' + r.offVal + ', nothing to press; the step says ' + span('on'));
    e._runStage('rates'); e._flush(); need(val() === END, 'F: Computed with says it too: ' + val());
    e._setParam('span_to_end', false); r = row('off'); need(!r.offOn && r.stepper && r.numShow === '20' && span('off') === '0 to 20 s', 'F: with it off Span end is set again: ' + r.numShow + '; the step says ' + span('off')); need(val() === END, 'F: Computed with keeps to the run: ' + val());
    e._runStage('rates'); e._flush(); need(val() === '20.0 s' && Math.abs(e._results().rates.t1 - 20) < 1e-9, 'F: and gives the value once a run used it: ' + val()); need(!(e._cbErr || []).length, 'F: no callback error ' + (e._cbErr || [])[0]); }
  // the electrodes left out on the probe
  const all = X._results().rates.ids.slice(), act = id => F.render(X, 'F: ' + id).v.panels.find(p => p.id === id).acts, tool = (id, t) => act(id).find(a => a.tour === 'tool-' + id + '-' + t), out = D.subregions[2].members, S3 = out.map(e => 'e' + e);
  need(n(act('activity')) === 2 && act('activity').map(a => a.label).join('|') === 'Leave out the selected|Whole probe' && act('activity').every(a => a.dis), 'F: the two tools under Activity, in words; nothing to do yet'); ['activity', 'loadings'].forEach(id => LY.panels.find(p => p.id === id).tools.filter(t => !t.opens).forEach(t => need(t.sets === 'electrodes', 'F: ' + id + '.' + t.id + ' declares what it sets'))); need(LY.probe.actions.map(t => t.id + ':' + t.sets).join() === 'leave-out:electrodes,use:electrodes,whole:electrodes', 'F: and the picker\'s');
  X.kitSelect(S3, 'set'); need(!tool('activity', 'leave-out').dis, 'F: with a selection it can be pressed'); tool('activity', 'leave-out').run(); need(P().electrodes.map(Number).join() === D.ids.filter((e, i) => D.active[i] && out.indexOf(e) < 0).join(), 'F: the selected leave dynamics.electrodes, the other active ones stay (' + n(P().electrodes) + ')'); need(tool('activity', 'leave-out').dis, 'F: what is out cannot be left out again');
  R = F.render(X, 'F: left out'); need(n(X._results().rates.ids) === n(all) && X._stale('rates') && R.rendered.has('changed-bar') && R.v.barText === '1 setting changed', 'F: nothing is computed by itself; the bar counts it'); X.renderVals().barInfo({ currentTarget: null }); { const L = X.renderVals().barList.map(q => q.t); need(L.join('|') === 'Electrodes: every active electrode \u2192 ' + (n(all) - n(out)) + ' electrodes', 'F: its list says what was in and what is now: ' + L.join(' | ')); }
  X.kitSetPhase('settings'); X._runStage('rates'); end(); need(n(X._results().rates.ids) === n(all) - n(out) && out.every(e => X._results().rates.ids.indexOf(e) < 0), 'F: run again: they are in no rate'); X._runStage('pca'); end(); need(X._results().pca.E === n(all) - n(out), 'F: nor in the PCA');
  X.renderVals().setStages[1].open(); F.render(X, 'F: trajectories'); need(X._curPreset() === 'overview', 'F: the trajectories open on Overview'); X.setState({ zoom: 'loadings' }); tool('loadings', 'whole').run(); need(!n(P().electrodes), 'F: Whole probe, under Loadings'); X.kitSelect(all.slice(1).map(e => 'e' + e), 'set'); need(tool('loadings', 'leave-out').dis, 'F: at least two electrodes stay'); X.setState({ zoom: null });
  need(!(X._cbErr || []).length, 'F: no callback error ' + (X._cbErr || [])[0]);
  const words = fs.readFileSync(path.join(__dirname, 'dyn_layout.js'), 'utf8') + fs.readFileSync(path.join(__dirname, 'dynamics.tours.json'), 'utf8'); need(!/\bStale\b|\bThe HPC\b|Run card|Run panel/.test(words), 'F: none of the old words (D7)');
  const n0 = F.n, nv = await K.views(F); await K.host(F); K.pageNeeds(F); await K.pageFaults(F); console.log('views ' + nv + ', host, pageNeeds and pageFaults ' + (F.n - n0 - nv) + ' checks'); }
Promise.all(REFUSED).then(two).then(() => process.exit(K.report(F)), e => { console.log('FAIL ' + (e && e.stack || e)); process.exit(1); });
