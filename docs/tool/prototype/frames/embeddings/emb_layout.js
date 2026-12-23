// The Embeddings layout on the kit (contract V15 with GD0-GD11; what it shows: section 3 of
// docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md). Everything here is CONTENT: the panels, their information, their
// parameters, the run's steps, the presets, the model (read from the data: GD11). The shell is the kit's.
//
// ONE FORM PER STEP (SPEC, blocks 98 to 102, C1). A drawing, legend, status, count, text, mark or list reads
// S.results[step], in the form below, S.ran, S.view, S.sel, S.params, and the fields of kit.data below, at the moment it
// draws. The frame's own computation and the application's adapter both return this form. n: the recording's windows, d the
// embedding's dimensions, N_sim simulations; a row is a plain list of coordinates; v and rel are flat lists (or typed
// arrays), row after row, the row the SECOND axis. A value that does not exist is null (NaN in a list).
//   every step   digest: a text that changes with the content (the views' cache keys use it)
//   load         win [n of {w (the row), c (its subregion, null: one stream), k (its place in time), t0, t1 (s)}]; T (s); n, d,
//                nSim; spaces {pca (4 axes), contrast (3), tsne (3): each {sim [N_sim rows], real [n rows], held (the share of
//                the variance per axis, null for t-SNE)} or null}; trust {'0', '1', '2', '01', '02', '12', '012'}; rankSim,
//                rankReal; evSim, evReal (d shares, decreasing)
//   test         t, p, flag (n); nullT (the null's values); T (the median of t); crit; kFlag, kCrit, share (of the windows);
//                size ([lo, hi], the band of the share a calibrated gate flags, or null); alpha; discrepant (the verdict);
//                differs (a text or null). THE TWO FORMS OF THE TEST, never to be mapped by a name's likeness:
//                  pOneGroup         the recording as ONE group: the median of its windows' p (the engine's `p_one`)
//                  pSubregionGroups  its SUBREGIONS as groups (the engine's `p_group`); null in this frame, which has one stream
//                The verdict is the engine's `verdict`, read from pOneGroup today; no drawing compares a p with alpha.
//   witness      sp {pca, contrast: {v (n n), x0, x1, y0, y1 (the EDGES of the field), n (cells a side), rho (or null), scope
//                (per bandwidth), faithful; real [n rows] on the field's own plane, varFrac: that plane's share of the variance}}
//   nullmap      sp {pca, contrast: {rel (n n), x0, x1, y0, y1, n, tNeg, tPos, nNeg, nPos (cells beyond), pointTNeg, subregions
//                [{subregion (null: the recording as one group), value, flag}]}}; groups ('one' or 'subregions')
//   nbrs         nn [n of [[row of the simulations, distance]]]; ref; theta [n of [per neighbour, the parameters in the unit
//                box]] or null
//   kit.data     subjects [{id, name, batch}] (the recordings, in the project's order); model {name, placeholder, member, M,
//                parameters [{id, name, symbol, unit, range}]}; windowS (one window's length, s); other: another recording on
//                the axes of this one, or null: {id, name, digest, win (or null), pca, contrast, tsne [rows] (or null), test (the form
//                above, or null)}
// Not read by a drawing yet (they come with the design changes of block 102's commit B): win.c, share, size, differs,
// pSubregionGroups; witness real and varFrac (in this frame the field's plane IS the map's first two axes, so the points,
// the axes' names and their shares come from `load`).
// A value that is missing leaves its panel empty, with the reason in the picture, the status and the information (`WANTS`).
//
// The blocks between the two marks of the application's build (_CUT in sbitool/web/pages/src/build_pages.py) make the frame's
// illustrative data, and the build cuts them: there the steps have no computation and nothing here makes a number.
function kitLayout(kit) {
  // the recordings (the kit's chooser): results, parameters and the time window are kept per recording
  function recs() { return kit.data.subjects || []; }
  function placeOf(id) { for (var i = 0; i < recs().length; i++) if (recs()[i].id === id) return i; return -1; }
  function nameOf(id) { var q = recs()[placeOf(id)]; return q ? q.name : String(id); }
  function pars() { return (kit.data.model && kit.data.model.parameters) || []; }
  // the recording's windows and pictures: the step's value; before it the frame draws the linear projections of its own data
  function loaded(S) {
    var E = S.results.load;
    // @illustrative
    if (!E) E = REST(S);
    // @end
    return E && E.win ? E : null;
  }
  // another recording on the same axes, or null
  function otherOf(S) {
    var o = kit.data.other;
    // @illustrative
    o = OTHER(S);
    // @end
    return o || null;
  }
  // ---------------------------------------------------------------- reading helpers (from the results; no computation)
  function num(v) { return typeof v === 'number' && isFinite(v); }
  var UNDEF = 'not defined';                              // a statistic that does not exist is never written as a number
  var FM = kit.fmt; // U7: every displayed number through the kit's one formatter
  function f(v, d) { return num(v) ? FM.num(v, d) : UNDEF; }
  function pv(p) { return num(p) && p < 0.001 ? '< 0.001' : f(p, 3); }
  function pct(v) { return num(v) ? FM.pct(v) : UNDEF; }
  function runs(idx) { var out = [], a = null, b = null; idx.forEach(function (j) { if (a === null) { a = b = j; } else if (j === b + 1) b = j; else { out.push([a, b]); a = b = j; } }); if (a !== null) out.push([a, b]);
    return out.map(function (r) { return r[0] === r[1] ? String(r[0] + 1) : (r[0] + 1) + '\u2013' + (r[1] + 1); }).join(', '); }
  function pre(id) { return 'w' + (placeOf(id) + 1) + '_'; }   // a window's id: its recording's place in the project, its row
  function wid(id, j) { return pre(id) + (j + 1); }
  // t-SNE and the trustworthiness come with the step "Embeddings and projections"
  function byOf(S) { return S.view.by === 'flag' && !S.results.test ? 'rec' : S.view.by; } // colour by flag needs the test
  function kOf(S, k) { return k === 'tsne' && !S.results.load ? 'pca' : k; }
  function spaceOf(S, k) { var E = loaded(S); return (E && E.spaces && E.spaces[kOf(S, k)]) || {}; }
  var TSNE_DIS = function (S) { return !S.results.load; }, TSNE_WHY = 't-SNE comes with the step \u201cEmbeddings and projections\u201d';
  function wname(id, win, j) { var w = win && win[j]; return nameOf(id) + ', window ' + (j + 1) + (w && num(w.t0) && num(w.t1) ? ' (' + FM.span(w.t0, w.t1, 's') + ')' : ''); }
  function SPACES(withT) { var o = [{ v: 'pca', label: 'PCA' }, { v: 'contrast', label: 'Contrast' }]; if (withT) o.push({ v: 'tsne', label: 't-SNE', dis: TSNE_DIS, title: TSNE_WHY }); return o; }
  function compsOf(k) { return k === 'pca' ? ['PC1', 'PC2', 'PC3', 'PC4'] : k === 'contrast' ? ['contrast 1', 'contrast 2', 'contrast 3'] : ['t-SNE 1', 't-SNE 2', 't-SNE 3']; }
  var COLLAPSED = 2;                                      // the page's own mark on the effective rank, not a published threshold
  function low(rank) { return num(rank) && rank < COLLAPSED; }
  function collapsed(S) { return !!S.results.load && low(S.results.load.rankSim); }
  function noRank(S) { return S.results.load && !num(S.results.load.rankSim) ? ' The effective rank is ' + UNDEF + ': whether the embedding has collapsed is not known.' : ''; }
  function shownText(S, k) { var vs = S.viewState, E = S.results.load; if (!vs || !vs.axes) return ''; var ax = vs.axes.slice(0, vs.dim), names = compsOf(k), nm = ax.map(function (i) { return names[i]; });
    var who = nm.length === 1 ? nm[0] : nm.slice(0, -1).join(', ') + ' and ' + nm[nm.length - 1];
    if (k === 'tsne') { var key = ax.slice().sort().join(''); return E && E.trust && num(E.trust[key]) ? 'Shown (' + vs.dim + 'D): ' + who + ', trustworthiness ' + f(E.trust[key], 2) + '. ' : ''; }
    var h = spaceOf(S, k).held; if (!h || !ax.every(function (i) { return num(h[i]); })) return ''; var sh = ax.reduce(function (a, i) { return a + h[i]; }, 0); return 'Shown (' + vs.dim + 'D): ' + who + ' hold' + (nm.length === 1 ? 's ' : ' ') + pct(sh) + ' of the variance. '; }
  function fidelityText(S, k) { var E = S.results.load; k = kOf(S, k); var sp = spaceOf(S, k), lead = shownText(S, k);
    if (k === 'tsne') { var t = (E && E.trust) || {}; return lead + 't-SNE (perplexity ' + S.ran.load.params.perplexity + ') keeps neighbourhoods with trustworthiness ' + f(t['0'], 2) + ' on its first axis, ' + f(t['01'], 2) + ' on its first two, ' + f(t['012'], 2) + ' on all three (k = ' + S.ran.load.params.trust_k + ').'; }
    var h = sp.held; if (!h || !num(h[0]) || !num(h[1]) || !num(h[2])) return lead + 'The share of the variance on these axes is ' + UNDEF + '.'; return lead + 'The ' + (k === 'pca' ? 'principal' : 'contrast') + ' axes hold ' + pct(h[0]) + ', ' + pct(h[0] + h[1]) + ' and ' + pct(h[0] + h[1] + h[2]) + ' of the variance in 1, 2 and 3 dimensions (the first one, two, three axes).'; }
  function testVerdict(S, R) { var a = R.alpha, n = R.t.length, fl = []; R.flag.forEach(function (x, j) { if (x) fl.push(j); });
    var s = R.discrepant ? 'Discrepant: p = ' + pv(R.pOneGroup) + ' < ' + a + '; the recording as a whole sits away from the simulations (a displacement in bulk); ' + R.kFlag + ' of ' + n + ' windows flagged.'
      : R.kFlag > R.kCrit ? 'Passes as a whole (p = ' + pv(R.pOneGroup) + '), but ' + R.kFlag + ' of ' + n + ' windows are flagged, more than the ' + R.kCrit + ' chance allows at ' + a + ': a support failure, in windows ' + runs(fl) + '.'
      : 'Consistent with the simulations: p = ' + pv(R.pOneGroup) + '; ' + R.kFlag + ' of ' + n + ' windows flagged (chance allows up to ' + R.kCrit + ').';
    if (collapsed(S)) s += ' The embedding has collapsed (effective rank ' + f(S.results.load.rankSim, 1) + '): a pass is weak evidence.';
    return s + noRank(S); }
  function flagsOf(S) { var T = S.results.test; return T ? full(T.flag) : null; }   // this recording's; null before the test, or without them
  function flagWord(S, j) { return flagOf(S, j) ? ', flagged' : S.results.test && !flagsOf(S) ? ', flag not known' : ''; }
  function flagOf(S, j) { var q = flagsOf(S); return !!(q && q[j]); }
  function chosen(S) { var p = pre(S.subject), ids = Object.keys(S.sel).filter(function (q) { return q.indexOf(p) === 0; }); if (ids.length === 1) return +ids[0].split('_')[1] - 1;
    var nn = S.results.nbrs.nn, best = 0; nn.forEach(function (q, j) { if (q[0][1] > nn[best][0][1]) best = j; }); return best; }
  // a recording's windows as points; q = {id, rows, win, flag}, g(j) the group of window j
  function points(S, q, g) { return q.rows.map(function (c, j) { var me = q.id === S.subject, w = me ? q.win[j] : {};
    return { c: c, g: g(j), id: wid(q.id, j), name: wname(q.id, q.win, j) + (me ? flagWord(S, j) : q.flag && q.flag[j] ? ', flagged' : ''), t0: w.t0, t1: w.t1 }; }); }
  function own(S, k) { return { id: S.subject, rows: spaceOf(S, k).real, win: loaded(S).win, flag: flagsOf(S) }; }
  // the recordings on the map, in the project's order, and their points and groups by recording or by flag (colour only, GD9)
  function onMap(S, k) { var o = otherOf(S), out = [own(S, k)]; k = kOf(S, k); if (o && o[k]) out.push({ id: o.id, rows: o[k], win: o.win, flag: o.test ? o.test.flag : null });
    return out.sort(function (a, b) { return placeOf(a.id) - placeOf(b.id); }); }
  function mapGroups(S, list, by) { var one = function (q) { return { name: nameOf(q.id), color: S.C.recording(q.id) }; }; if (by !== 'flag') return list.map(one);
    return flagGroups(S).concat(list.filter(function (q) { return !q.flag; }).map(function (q) { q = one(q); q.name += ', not tested'; return q; })); }
  function mapPoints(S, list, by) { var bare = by === 'flag' ? list.filter(function (q) { return !q.flag; }) : list, first = by === 'flag' ? 2 : 0, out = [];
    list.forEach(function (q) { out = out.concat(points(S, q, function (j) { return by === 'flag' && q.flag ? (q.flag[j] ? 1 : 0) : first + bare.indexOf(q); })); }); return out; }
  // colours by role (U10, the kit's S.C.role): simulations (the null, the reference, the nearest ones) in the
  // simulations' colour; the chosen recording drawn alone against simulations in 'chosen'; recordings shown together in
  // their identity colours (S.C.recording(id)); flagged items in 'flagged'
  function SIM(S) { return S.C.role.simulations; }
  function NEAR(S) { return S.C.role.simulations; }
  function flagGroups(S) { return [{ name: 'windows not flagged', color: S.C.role.chosen }, { name: 'flagged windows', color: S.C.role.flagged }]; }
  // a field's scale and its clipped values, made once for each value (no drawing copies a grid)
  var kept = typeof WeakMap === 'function' ? new WeakMap() : null;
  function once(w, make) { var v = kept && kept.get(w); if (!v) { v = make(w); if (kept) kept.set(w, v); } return v; }
  function fieldEnd(w) { return once(w, function () { var m0 = 0, i; for (i = 0; i < w.v.length; i++) if (num(w.v[i])) m0 = Math.max(m0, Math.abs(w.v[i])); if (!(m0 > 0)) return { m: 1 };
    var e10 = Math.pow(10, Math.floor(Math.log10(m0)) - 1); return { m: Math.ceil(m0 / e10) * e10 }; }).m; } // the scale's ends rounded up to two significant digits
  function clipped(w) { return once(w, function () { var out = []; for (var i = 0; i < w.rel.length; i++) out.push(Math.max(-2, Math.min(2, w.rel[i]))); return out; }); }
  function beyondPoint(w) { return w.subregions.some(function (q) { return q.flag; }); }
  // the sentences that are true of the frame only stand on marked lines
  var SAY = { nbrsStatus: '', nbrsRead: '', nbrsCode: 'sbitool/embeddings.py, step nbrs', pathCode: 'sbitool/embeddings.py, step load' };
  // @illustrative
  SAY = { nbrsStatus: 'Positions and parameters of the neighbours: illustrative. ', nbrsRead: '; the parameters shown here are illustrative', nbrsCode: 'emb_layout.js computeNbrs (not in the pipeline)', pathCode: 'emb_layout.js (this panel)' };
  // @end
  var SRC = {
    map: { tag: 'kb', text: 'Schmitt et al., Detecting model misspecification in amortized Bayesian inference, Fig. 1 and Fig. 3 (the real windows on the simulated cloud).' },
    fid: { tag: 'abstract', doi: '10.1016/j.compbiomed.2024.109105', text: 'Zhao et al. 2024, Comput Biol Med, doi:10.1016/j.compbiomed.2024.109105 (non-linear maps can create false neighbourhoods; abstract only).' },
    guide: { tag: 'docs', text: 'The project\u2019s witness interpretation guide (docs/witness_interpretation.md, secs. 4 to 7) and witness_usage.md sec. 10.' },
    test: { tag: 'kb', text: 'Schmitt et al., sec. 3.4 and Fig. 8a (the misspecification test on the summary space with a null of simulations).' },
    gate: { tag: 'docs', text: 'The pipeline\u2019s gate: hpc/npe_misspec.py (mmd2_multiscale, bandwidth_grid, _pvalue, _one_gate) and SBI_PIPELINE.md sec. 9.' },
    gretton: { tag: 'kb', text: 'The kernel two-sample witness: Gretton et al. 2012, as cited by Schmitt et al. (the citation only).' },
    rank: { tag: 'kb', text: 'Schmitt et al., Fig. 8b (the cumulative explained variance of the summary space).' },
    rankdoc: { tag: 'docs', text: 'hpc/gate_data.py effective_rank and the witness guide, sec. 8 (a collapsed embedding makes a pass weak evidence).' },
    own: { tag: 'own', text: 'Own reasoning (the note lists this panel without a source).' } };
  // ---------------------------------------------------------------- the layout
  var L = {
    id: 'embeddings', name: 'Embeddings', section: 'embeddings', configPath: 'project/sbitool.json',
    topbar: { get subject() { return { name: 'Recording', default: (recs()[0] || {}).id, options: recs() }; },
      get items() { var m = kit.data.model; return !m || !num(m.member) ? [] : [{ text: 'conditional on the encoder', title: 'Every embedding figure is conditional on the encoder that produced it', tour: 'encoder' },
        { text: 'member_' + m.member + '.safetensors', title: 'The encoder\u2019s checkpoint: members/member_' + m.member + '.safetensors, member ' + (m.member + 1) + ' of ' + m.M + ' of the model file', tour: 'checkpoint' }]; } },
    get model() { var m = kit.data.model || { name: '', parameters: [] }; return { name: m.name, placeholder: m.placeholder, parameters: m.parameters }; },
    params: [
      { id: 'perplexity', name: 't-SNE perplexity', unit: '', kind: 'int', range: [10, 50], step: 10, stepOnly: true, options: [{ v: 10, label: '10' }, { v: 20, label: '20' }, { v: 30, label: '30' }, { v: 40, label: '40' }, { v: 50, label: '50' }], default: 30, explain: { plain: 'How many neighbours t-SNE tries to keep around each window when it bends the embedding into three axes: small values keep tight local groups, large values keep the broader layout. It changes only the t-SNE picture, never the test.', formal: 't-SNE sets for each point i a Gaussian width sigma_{i} such that the perplexity, 2 raised to the entropy H(P_{i}), of the conditional distribution P_{i} = (p_{j|i})_{j} equals this value, with p_{j|i} proportional to exp(-|z_{i} - z_{j}|^{2} / (2 sigma_{i}^{2})) and H the Shannon entropy in bits; z_{i} are the 32-dimensional embeddings of the pooled simulated and real windows.' }, key: 'embeddings.tsne.perplexity' },
      { id: 'trust_k', name: 'Trustworthiness neighbours', unit: '', kind: 'int', range: [2, 50], step: 1, options: [{ v: 5, label: '5' }, { v: 10, label: '10' }, { v: 20, label: '20' }], default: 10, explain: { plain: 'How many nearest neighbours are compared when the map reports how faithful t-SNE is: the score says whether windows that look close on the picture are also close in the full embedding.', formal: 'T(k) = 1 - 2 / (n k (2n - 3k - 1)) sum over i and over j in N_{k}(i) of max(0, r(i, j) - k), where n is the number of points, N_{k}(i) the k nearest neighbours of i on the map, and r(i, j) the rank of j among the neighbours of i in the full embedding; k is this value.' }, key: 'embeddings.tsne.trustworthiness_k' },
      { id: 'factors', name: 'Kernel bandwidths', unit: '\u00d7 median distance', kind: 'choice', options: [{ v: '0.25,0.5,1,2,4', label: '0.25 to 4' }, { v: '0.5,1,2', label: '0.5 to 2' }, { v: '1', label: '1' }], default: '0.25,0.5,1,2,4', explain: { plain: 'The widths of the kernels that compare the recording with the simulations, as multiples of the typical distance between windows: several widths at once catch both small and large differences.', formal: 'The kernel k(z, z\') = sum_{s} exp(-|z - z\'|^{2} / (2 sigma_{s}^{2})) with sigma_{s} = c_{s} m, where c_{s} are these factors and m is the median Euclidean distance between all pairs of the pooled simulated and real embeddings.' }, key: 'embeddings.gate.factors' },
      { id: 'n_ref', name: 'Reference simulations', unit: '', kind: 'int', range: [50, 400], step: 1, options: [{ v: 100, label: '100' }, { v: 200, label: '200' }, { v: 400, label: '400' }], default: 400, explain: { plain: 'How many held-out simulated windows form the reference that the recording is compared with: more makes the test and the witness steadier.', formal: 'The reference set {z^{ref}_{i}}, i = 1 .. n_{ref}, is the first n_{ref} entries of a fixed random order of the held-out simulated embeddings; it enters every MMD^{2} and the witness through the mean kernel (1/n_{ref}) sum_{i} k(z^{ref}_{i}, z).' }, key: 'embeddings.gate.n_reference' },
      { id: 'n_null', name: 'Null size', unit: 'windows', kind: 'int', range: [50, 400], step: 1, options: [{ v: 100, label: '100' }, { v: 200, label: '200' }, { v: 400, label: '400' }], default: 400, explain: { plain: 'How many single simulated windows, never in the reference, give the null: how unlike the simulations a simulation can look. More null windows make p-values finer.', formal: 'The null values t_{b} = MMD^{2}({z_{b}}, {z^{ref}_{i}}) for B = n_{null} single windows z_{b} of a pool disjoint from the reference; a window\'s p-value is p_{j} = (#{b : t_{b} >= t_{j}} + 1) / (B + 1).' }, key: 'embeddings.gate.n_null' },
      { id: 'alpha', name: 'Test level', unit: '', kind: 'float', range: [0.001, 0.2], step: 0.001, options: [{ v: 0.01, label: '0.01' }, { v: 0.05, label: '0.05' }, { v: 0.1, label: '0.10' }], default: 0.05, explain: { plain: 'The test\'s level: a window is flagged when fewer than this share of simulated windows lie as far from the reference; the recording is discrepant when its typical window is.', formal: 'A window j is flagged when p_{j} < alpha; the recording when p = median_{j} p_{j} < alpha; the number of flagged windows is compared with the 1 - alpha quantile of Binomial(n, alpha), n the number of windows.' }, key: 'embeddings.gate.alpha' },
      { id: 'grid', name: 'Witness grid', unit: 'cells a side', kind: 'int', range: [12, 64], step: 1, options: [{ v: 24, label: '24' }, { v: 36, label: '36' }, { v: 48, label: '48' }], default: 36, explain: { plain: 'How finely the witness and the null-referenced map are computed on the plane: more cells give a smoother picture and take longer.', formal: 'The plane of the first two axes is covered by an N x N grid of cell centres y over the extent of the pooled projections plus 6 % on each side, N this value; the witness and the null map are evaluated at L(y), the lift of each centre back into the embedding.' }, key: 'embeddings.witness.grid' },
      { id: 'B', name: 'Null draws of the map', unit: '', kind: 'int', range: [20, 400], step: 1, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }, { v: 200, label: '200' }, { v: 400, label: '400' }], default: 200, explain: { plain: 'How many times the witness is recomputed with a simulated window in place of the recording to learn how large it gets by chance; more draws make the map\'s thresholds steadier.', formal: 'For b = 1 .. B a single simulated window z_{b} of the pool replaces the recording, giving g_{b}(y); the thresholds are t_{neg} = q_{level}(max_{y} -g_{b}(y)) and t_{pos} = q_{level}(max_{y} g_{b}(y)) over the B draws, B this value.' }, key: 'embeddings.witness.n_null_draws' },
      { id: 'level', name: 'Family-wise level', unit: '', kind: 'float', range: [0.8, 0.999], step: 0.001, options: [{ v: 0.9, label: '90 %' }, { v: 0.95, label: '95 %' }, { v: 0.99, label: '99 %' }], default: 0.95, explain: { plain: 'How sure the map must be before a region counts: at 95 %, a region beyond the lines would appear by chance in only one simulated draw out of twenty, anywhere on the plane.', formal: 'The family-wise level of the thresholds: t_{neg} and t_{pos} are the level-quantiles of the maxima over the grid of -g_{b} and g_{b}; a cell is beyond a threshold when obs(y) < -t_{neg} or obs(y) > t_{pos}.' }, key: 'embeddings.witness.level' },
      { id: 'k_nn', name: 'Neighbours', unit: '', kind: 'int', range: [1, 10], step: 1, options: [{ v: 3, label: '3' }, { v: 5, label: '5' }, { v: 10, label: '10' }], default: 5, explain: { plain: 'How many of the closest simulated windows are listed for the chosen window, with where their parameters lie in the prior\'s range.', formal: 'N_{k}(j) is the set of the k simulated embeddings z^{sim}_{i} with the smallest Euclidean distance |z^{real}_{j} - z^{sim}_{i}| over all 32 dimensions, k this value; each listed parameter is shown as (theta - a) / (b - a) for its prior range [a, b].' }, key: 'embeddings.neighbours.k' }],
    steps: [ // what each returns: the form at the top
      { id: 'load', name: 'Embeddings and projections', short: 'Projections', needs: [], params: ['perplexity', 'trust_k'], route: 'both', ms: 1400 },
      { id: 'test', name: 'Discrepancy test', short: 'Discrepancy test', needs: ['load'], params: ['factors', 'n_ref', 'n_null', 'alpha'], route: 'both', ms: 1600 },
      { id: 'witness', name: 'Witness', short: 'Witness', needs: ['load'], params: ['factors', 'n_ref', 'grid'], route: 'both', ms: 1800 },
      { id: 'nullmap', name: 'Null-referenced map', short: 'Null map', needs: ['witness'], params: ['B', 'level'], route: 'both', ms: 1800 },
      { id: 'nbrs', name: 'Nearest simulations', short: 'Neighbours', needs: ['load'], params: ['k_nn'], route: 'both', ms: 900 }],
    // one view value, two places: the map's projection and colour in its "more" and in this card (kit.setView, S.views)
    cards: [{ id: 'mapview', title: 'Map', explain: { plain: 'The projection the map, the path, the witness and the null map are drawn on, and what the map colours its windows by: the same two choices as in the map\u2019s own view options.', formal: 'Projection: PCA (the right singular vectors of the centred pooled matrix P - P_{bar}), the contrast axes (a_{1} = Delta / |Delta| with Delta = mean(z^{sim}) - mean(z^{real}), then the leading directions of P - P_{bar} orthogonal to a_{1}) or t-SNE with three components; colour: the recording of each window, or whether the discrepancy test flagged it (p_{j} < alpha).' }, rows: function () { return [{ more: 'map.space' }, { more: 'map.by' }]; } }],
    // the recording's windows as a list beside the map (the map's tool "list"): hovering a row lights its point, a click
    // selects the window (one selection with the map, the path and the navigator); above it, the chosen window's nearest
    // simulations (after the step "Nearest simulations") and a button that draws them on the map
    popovers: [{ id: 'near', title: 'Windows and their nearest simulations', width: 300, blocks: [
      { kind: 'text', text: function (S) { if (!hasNear(S)) return 'nearest simulations: run \u201cNearest simulations\u201d'; var N = S.results.nbrs, j = chosen(S);
          return 'window ' + (j + 1) + ': simulations ' + N.nn[j].map(function (q) { return q[0] + 1; }).join(', ') + '; nearest ' + f(N.nn[j][0][1] / N.ref, 2) + ' \u00d7 the reference'; } },
      { kind: 'actions', buttons: [{ id: 'show', label: 'Show them on the map', do: function (kit) { kit.setView('map', 'nbrs', true); }, dis: function (S) { return !hasNear(S) || !!(S.views.map && S.views.map.nbrs); }, title: 'Draw the nearest simulations of the chosen window on the map' }] },
      { kind: 'list', rows: function (S) { var E = loaded(S), T = S.results.test; return !E ? [] : E.win.map(function (w, j) { var id = wid(S.subject, j);
          return { id: id, color: flagOf(S, j) ? S.C.role.flagged : flagWord(S, j) ? S.C.muted : S.C.role.chosen, name: 'window ' + (j + 1) + ', ' + f(w.t0, 1) + ' s', value: T && T.p ? 'p ' + pv(T.p[j]) : '', hoverId: id, selectIds: [id] }; }); } }] }],
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side-two', slots: { s1: 'test', s2: 'map', s3: 'path' } },
      { id: 'map-test', title: 'Map and test', arrangement: 'side-main', slots: { s1: 'test', s2: 'map' } },
      { id: 'space', title: 'The space', min: 1, arrangement: 'side-main', slots: { s1: 'rank', s2: 'map' }, dims: { map: 3 } },
      { id: 'neighbours', title: 'Neighbours', min: 1, arrangement: 'side-main', slots: { s1: 'nbrs', s2: 'map' } },
      { id: 'witness', title: 'Witness', min: 2, arrangement: 'two-columns', slots: { s1: 'witness', s2: 'nullmap' } }],
    time: { T: function (S0) { var E = loaded(S0); return E && num(E.T) ? E.T : 0; }, unit: 's', def: function (S0) { var E = loaded(S0); return [0, E && num(E.T) ? E.T : 0]; }, get minLen() { return kit.data.windowS; }, play: true,
      activity: function (S) { var E = loaded(S), T = S.results.test; return !E ? null : E.win.map(function (w, j) { return T && T.t ? T.t[j] : 1; }); },
      kinds: { window: { color: function (C) { return C.accent2; } }, flagged: { color: function (C) { return C.flag; } } },
      marks: function (S) { var E = loaded(S); return !E ? [] : E.win.map(function (w, j) { return { id: wid(S.subject, j), t0: w.t0, t1: w.t1, kind: flagOf(S, j) ? 'flagged' : 'window', name: wname(S.subject, E.win, j) + flagWord(S, j) }; }); } },
    // the application takes from these only `why` and `fixes`, for the engine's problem of the same id ("<name>:<key>")
    problems: function (S) { var P = S.params, out = [];
      if ((P.n_null + 1) * P.alpha < 5) out.push({ id: 'Small null for the level:embeddings.gate.n_null', severity: 'advice', name: 'Small null for the level', line: 'fewer than 5 null values beyond the level', cause: 'n_null',
        what: 'With a null of ' + P.n_null + ' simulated windows and a level of ' + P.alpha + ', about ' + f((P.n_null + 1) * P.alpha, 1) + ' null values lie beyond the level, so a window\u2019s p-value near the level is coarse.',
        why: 'Advice: the run accepts it; the smallest p-value is 1 / (null size + 1).', fixes: [{ label: 'Use a null of 400', patch: { n_null: 400 } }] });
      if (P.B * (1 - P.level) < 5) out.push({ id: 'Few draws for the threshold:embeddings.witness.n_null_draws', severity: 'advice', name: 'Few draws for the threshold', line: 'fewer than 5 draws beyond the family-wise level', cause: 'B',
        what: P.B + ' null draws at the ' + FM.level(P.level) + ' level leave ' + f(P.B * (1 - P.level), 1) + ' draws beyond the threshold, which is then set by very few maxima.',
        why: 'Advice: the run accepts it; the threshold is noisy.', fixes: [{ label: 'Use 400 draws', patch: { B: 400 } }] });
      return out; },
    panels: [
      // ------------------------------------------------------------ the map
      { id: 'map', title: 'Map', shape: 'free', feeds: ['load', 'test'], params: ['perplexity', 'trust_k'], dim: 2, selects: true,
        tools: [{ id: 'near', icon: 'neighbours', label: 'Windows and their nearest simulations', opens: 'near' }],
        count: function (S) { var n = Object.keys(S.sel).length; return n ? n + ' selected' : null; },
        more: [{ id: 'space', name: 'Projection', options: SPACES(true), default: 'pca' }, { id: 'by', name: 'Colour', options: [{ v: 'rec', label: 'Recording' }, { v: 'flag', label: 'Flagged', dis: function (S) { return !S.results.test; }, title: 'The flags come with the discrepancy test' }], default: 'rec' },
          { id: 'sim', name: 'Simulations', options: [{ v: true, label: 'Shown' }, { v: false, label: 'Hidden' }], default: true }, { id: 'nbrs', name: 'Nearest simulations', options: [{ v: false, label: 'Hidden' }, { v: true, label: 'Shown' }], default: false }],
        legend: function (S) { var L = mapGroups(S, onMap(S, S.view.space), byOf(S)); if (S.view.sim) L.push({ name: f(loaded(S).nSim, 0) + ' simulations', color: SIM(S), form: 'band' }); if (S.view.nbrs && hasNear(S)) L.push({ name: 'nearest simulations', color: NEAR(S) }); return L; },
        status: function (S) { var k = S.view.space; if (!S.results.load) return null; if (collapsed(S)) return { kind: 'flag', reason: 'Flagged: the embedding has collapsed onto about one direction (effective rank ' + f(S.results.load.rankSim, 1) + ' of ' + f(S.results.load.d, 0) + '); every projection shows the same line and their agreement is no evidence. ' + fidelityText(S, k) };
          return { kind: 'ok', reason: fidelityText(S, k) + noRank(S) }; },
        view: function (S) { var k = kOf(S, S.view.space), E = loaded(S), sp = spaceOf(S, k), by = byOf(S), list = onMap(S, k), pts = mapPoints(S, list, by), groups = mapGroups(S, list, by), T = S.results.test, N = S.view.nbrs && hasNear(S) ? S.results.nbrs : null, o = otherOf(S);
          if (N) { var j = chosen(S); groups = groups.concat([{ name: 'nearest simulations', color: NEAR(S) }]); N.nn[j].forEach(function (q, i) { pts.push({ c: sp.sim[q[0]], g: groups.length - 1, id: 'n' + (i + 1), name: 'simulation ' + (q[0] + 1) + ', neighbour ' + (i + 1) + ' of ' + wname(S.subject, E.win, j) }); }); }
          return { key: ['map', S.subject, E.digest, k, by, N ? N.digest : '', T ? T.digest : '', o ? o.digest : ''].join(':'), comps: compsOf(k), held: full(sp.held), pts: pts, groups: groups, density: S.view.sim ? { c: sp.sim, name: 'simulations' } : null, paths: [] }; },
        info: { result: function (S) { var k = S.view.space; return (collapsed(S) ? 'The embedding has collapsed: every projection shows the same line, and their agreement is no evidence. ' : '') + fidelityText(S, k) + noRank(S); },
          what: { plain: 'Every window of the recording passed through the trained encoder is a point; so is every held-out simulated window, drawn as a density. The picture is a projection of the embedding (32 numbers per window) onto one, two or three axes: PCA keeps the largest spread, the contrast axes put the difference between simulations and recordings on the first axis, t-SNE bends the space to keep neighbours together.',
            formal: 'P the pooled matrix of the simulated rows z^{sim}_{i} and the real rows z^{real}_{j}, centred at its mean P_{bar}; PCA: P - P_{bar} = U S V^{T}, the axes the rows of V, the share of axis k s_{k}^{2} / sum s^{2}; contrast: a_{1} = Delta / |Delta| with Delta = mean(z^{sim}) - mean(z^{real}), a_{2}, a_{3} the leading directions of P - P_{bar} with a_{1} projected out; t-SNE: a non-linear embedding with three components; trustworthiness T(k) = 1 - 2 / (n k (2n - 3k - 1)) sum over i and over j in N_{k}(i) of max(0, r(i, j) - k), r the rank in the embedding.' },
          read: ['Good: the real windows lie inside the dense part of the simulated cloud, on every projection.', 'Displaced in bulk: the windows sit together away from the density; the contrast axes show it first, since their first axis is the difference of the means.', 'Outside the support: most windows are inside, a few lie where no simulation goes; on a linear projection they may still look inside (they can be off the shown axes): the test and t-SNE catch them.', 'Collapsed: every projection shows a line and holds nearly all of the variance in one axis; agreement between the maps then means nothing (the Effective rank panel says so).', 'What it cannot tell: closeness on a linear projection is a shadow (points far apart in the 32 dimensions can overlap); on t-SNE, distances between groups and the sizes of groups mean nothing. The fidelity (status icon) says how much each view keeps.'],
          sources: [SRC.map, SRC.fid, SRC.guide], estimator: 'PCA and contrast from the pooled cloud by SVD; t-SNE from scikit-learn (three components, perplexity from the parameters); trustworthiness at k neighbours.', code: 'hpc/npe_misspec.py _project_2d ("pca", "contrast", "tsne"); hpc/witness_run.py; sklearn.manifold.trustworthiness', keys: 'z (M, n, d_z) of posterior.npz (sbitool/infer.py ARRAYS); the bundle\u2019s evaluation/gate.safetensors; load.spaces, load.trust' } },
      // ------------------------------------------------------------ the discrepancy test
      { id: 'test', title: 'Discrepancy test', shape: 'free', step: 'test', params: ['factors', 'n_ref', 'n_null', 'alpha'],
        legend: function (S) { return [{ name: 'null, ' + S.results.test.nullT.length + ' simulated windows', color: SIM(S), form: 'band' }, { name: FM.level(1 - S.results.test.alpha) + ' of the null', color: S.C.muted, form: 'line' }, { name: 'this recording, median', color: S.C.role.chosen, form: 'line' }, { name: 'its windows', color: S.C.role.chosen }, { name: 'flagged windows', color: S.C.role.flagged }]; },
        status: function (S) { var R = S.results.test; return { kind: R.discrepant || R.kFlag > R.kCrit ? 'flag' : 'ok', reason: testVerdict(S, R) }; },
        draw: function (ctx, r, S, Dd) { var R = S.results.test, win = (loaded(S) || {}).win, nul = R.nullT, all = nul.concat(R.t), lo = Math.min.apply(null, all), hi = Math.max.apply(null, all), pad = (hi - lo) * 0.04, nb = 30, edges = [], counts = [], i;
          lo -= pad; hi += pad; for (i = 0; i <= nb; i++) edges.push(lo + (hi - lo) * i / nb); for (i = 0; i < nb; i++) counts.push(0);
          nul.forEach(function (v) { counts[Math.min(nb - 1, Math.floor((v - lo) / (hi - lo) * nb))]++; });
          var hits = Dd.hist(ctx, r, S, { counts: counts, edges: edges, color: SIM(S), x: { name: 'squared MMD, one window', unit: '' }, y: { name: 'count', unit: '' } });
          var p = Dd.plot(r), sx = function (v) { return p.x + (v - lo) / (hi - lo) * p.w; };
          ctx.save(); ctx.lineWidth = 1.3; ctx.strokeStyle = S.C.muted; ctx.beginPath(); ctx.moveTo(sx(R.crit), p.y); ctx.lineTo(sx(R.crit), p.y + p.h); ctx.stroke();
          ctx.strokeStyle = S.C.role.chosen; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(sx(R.T), p.y); ctx.lineTo(sx(R.T), p.y + p.h); ctx.stroke();
          R.t.forEach(function (v, j) { var x = Math.round(sx(v)) + 0.5; ctx.strokeStyle = R.flag[j] ? Dd.flagged(S) : S.C.role.chosen; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(x, p.y); ctx.lineTo(x, p.y + 9); ctx.stroke();
            hits.push({ x0: x - 2, x1: x + 2, y0: p.y, y1: p.y + 10, id: wid(S.subject, j), text: wname(S.subject, win, j) + ': ' + f(v, 3) + ', p ' + pv(R.p[j]) + (R.flag[j] ? ', flagged' : '') }); });
          ctx.restore(); hits.push({ x0: sx(R.T) - 3, x1: sx(R.T) + 3, y0: p.y, y1: p.y + p.h, id: 'T', text: 'this recording (median of its windows): ' + f(R.T, 3) + ', p ' + pv(R.pOneGroup) });
          return hits; },
        info: { result: function (S) { var o = otherOf(S); return testVerdict(S, S.results.test) + (o && o.test ? ' ' + o.name + ': ' + testVerdict(S, o.test).split(/[:;] /)[0] + '.' : ''); },
          what: { plain: 'Each window of the recording is compared with the reference simulations by a kernel distance (how unlike the simulations it is); the same distance computed for simulated windows that the networks never saw gives the null: how unlike the simulations a simulation can look. A window is flagged when few simulated windows are as far; the recording is discrepant when its typical window is.',
            formal: 't_{j} = MMD^{2}({z^{real}_{j}}, {z^{ref}_{i}}) with the kernel k(z, z\u2032) = sum_{s} exp(-|z - z\u2032|^{2} / (2 sigma_{s}^{2})), sigma_{s} = c_{s} times the median pooled distance; the null t_{b} the same for single simulated windows of a disjoint pool; p_{j} = (#{t_{b} >= t_{j}} + 1) / (B + 1); flagged when p_{j} < alpha; the recording: T = median_{j} t_{j}, p = median_{j} p_{j} (the gate for one recording); the count of flags against the 1 - alpha quantile of Binomial(n, alpha).' },
          read: ['Good: the black line (the recording) inside the grey null, p well above the level, and no more flagged ticks than chance allows.', 'Displaced in bulk: the line beyond the null\u2019s ' + '95 % mark, p below the level, most ticks red.', 'Support failure: p passes, but a run of windows is flagged, more than chance allows; the Path in time shows where they are in the recording.', 'Collapsed embedding: a pass is weak evidence, because the test sees only the directions the encoder kept.', 'What it cannot tell: in which direction the recording differs (the witness does), nor whether the posterior is wrong; a failed test says the simulator does not produce windows like these.'],
          sources: [SRC.test, SRC.gate, SRC.guide], estimator: 'biased squared MMD with a sum of Gaussian kernels; a null of single simulated windows from a pool disjoint from the reference; medians over the windows; the binomial quantile from the exact distribution.', code: 'hpc/npe_misspec.py mmd2_multiscale, bandwidth_grid, _pvalue, _one_gate', keys: 'gate_T, gate_p, gate_flag of posterior.npz (the tool\u2019s per-window gate); test.recs[r].t, p, flag, T, p_group, null, crit' } },
      // ------------------------------------------------------------ the effective rank
      { id: 'rank', title: 'Effective rank', shape: 'free', step: 'load', min: 1,
        legend: function (S) { return [{ name: f(S.results.load.nSim, 0) + ' simulations', color: SIM(S), form: 'line' }, { name: nameOf(S.subject) + ', ' + f(S.results.load.n, 0) + ' windows', color: S.C.role.chosen, form: 'line' }, { name: 'isotropic', color: S.C.muted, form: 'line' }]; },
        status: function (S) { var E = S.results.load; return low(E.rankSim) ? { kind: 'flag', reason: 'Flagged: collapsed; the simulations\u2019 embedding uses about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions.' } : { kind: 'ok', reason: 'Not collapsed: about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions.' }; },
        draw: function (ctx, r, S, Dd) { var E = S.results.load, p = Dd.plot(r), n = E.d, A = Dd.axes(ctx, p, { x: { lo: 1, hi: n, name: 'number of directions', unit: '' }, y: { lo: 0, hi: 1, name: 'cumulative share of variance', unit: '' } }, S), hits = [];
          function cum(a) { var s = 0; return a.map(function (v) { s += v; return s; }); }
          ctx.save(); ctx.lineWidth = 1; ctx.strokeStyle = S.C.muted; ctx.beginPath(); ctx.moveTo(A.sx(1), A.sy(1 / n)); ctx.lineTo(A.sx(n), A.sy(1)); ctx.stroke();
          [[cum(E.evSim), SIM(S), 'simulations'], [cum(E.evReal), S.C.role.chosen, nameOf(S.subject)]].forEach(function (q) { ctx.strokeStyle = q[1]; ctx.lineWidth = 1.7; ctx.beginPath(); q[0].forEach(function (v, i) { if (i) ctx.lineTo(A.sx(i + 1), A.sy(v)); else ctx.moveTo(A.sx(1), A.sy(v)); }); ctx.stroke();
            q[0].forEach(function (v, i) { hits.push({ x0: A.sx(i + 1) - 3, x1: A.sx(i + 1) + 3, y0: A.sy(v) - 4, y1: A.sy(v) + 4, id: q[2] + i, text: q[2] + ': ' + (i + 1) + ' directions hold ' + pct(v) }); }); });
          ctx.restore(); return hits; },
        info: { result: function (S) { var E = S.results.load; return (low(E.rankSim) ? 'Collapsed: the simulations\u2019 embedding uses about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions, so every map and every test sees one direction.' : 'Not collapsed: the simulations use about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions') + '; ' + nameOf(S.subject) + '\u2019s windows about ' + f(E.rankReal, 1) + '.'; },
          what: { plain: 'How many independent directions the embedding really uses: the curve adds up the variance direction by direction. A curve that reaches the top at once means everything lies on one line.', formal: 'lambda_{1} >= ... >= lambda_{E} the eigenvalues of the covariance of the embeddings; the curve sum_{k <= m} lambda_{k} / sum lambda; the effective rank r_{eff} = (sum lambda_{k})^{2} / sum lambda_{k}^{2}, 1 for a line, E for an isotropic cloud.' },
          read: ['Good: the simulations\u2019 curve rises over several directions (an effective rank well above 1).', 'Collapsed: the curve jumps to nearly 1 at the first direction; then a passed test is weak evidence and all maps agree for no reason.', 'One recording\u2019s windows come from one culture: a lower rank for them than for the simulations is expected.', 'What it cannot tell: whether the directions kept are the ones that carry the parameters.'],
          sources: [SRC.rank, SRC.rankdoc], estimator: 'eigenvalues of the sample covariance (n - 1); the participation ratio.', code: 'hpc/gate_data.py effective_rank', keys: 'load.rank_sim, load.ev_sim, load.recs[r].rank_real, ev_real' } },
      // ------------------------------------------------------------ the path in time
      { id: 'path', title: 'Path in time', shape: 'wide', feeds: ['load', 'test'], dim: 2, nav: 'full', selects: true,
        count: function (S) { var p = pre(S.subject), n = Object.keys(S.sel).filter(function (q) { return q.indexOf(p) === 0; }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'space', name: 'Projection', options: SPACES(true), default: 'pca' }],
        legend: function (S) { return [{ name: 'windows not flagged', color: S.C.role.chosen }, { name: 'flagged windows', color: S.C.role.flagged }, { name: 'path, in time order', color: S.C.role.chosen, form: 'line' }]; },
        view: function (S) { var k = kOf(S, S.view.space), E = loaded(S), sp = spaceOf(S, k), T = S.results.test, pts = points(S, own(S, k), function (j) { return flagOf(S, j) ? 1 : 0; });
          return { key: ['path', S.subject, E.digest, k, T ? T.digest : ''].join(':'), comps: compsOf(k), held: full(sp.held), pts: pts, groups: flagGroups(S), density: null, paths: [{ c: sp.real, t: E.win.map(function (w) { return (w.t0 + w.t1) / 2; }), name: 'path', color: S.C.role.chosen }], tail: 30 }; },
        info: { result: function (S) { var R0 = loaded(S), fl = []; for (var j = 0; j < R0.win.length; j++) if (flagOf(S, j)) fl.push(j); return nameOf(S.subject) + ': ' + R0.win.length + ' windows over ' + f(R0.T, 1) + ' s; ' + (S.results.test ? (fl.length ? 'flagged windows ' + runs(fl) + '.' : 'no window flagged.') : 'the flags come with the discrepancy test.'); },
          what: { plain: 'The windows of the recording joined in their order in time, on the same projection as the map; the strip under it is the whole recording, its height each window\u2019s distance from the simulations, its red marks the flagged windows. Choosing a stretch there highlights those windows here and on the map; selecting windows here marks their times on the strip.', formal: 'For windows j = 1 .. n with centres t_{j} = (j - 1/2) W dt, the path joins y(t_{j}) in the projection; the strip shows t_{j} of the test.' },
          read: ['Good: the path wanders inside the cloud without a lasting excursion.', 'Drift: the path moves steadily in one direction over the recording; the recording\u2019s state changes during it.', 'Support failure in time: a stretch of consecutive flagged windows (red) leaves and returns; the rest of the recording fits.', 'What it cannot tell: why the windows move; the posterior of each window does.'],
          sources: [SRC.own, { tag: 'docs', text: 'Replicate consistency in the project\u2019s pipeline documents (the deck pack, sec. D).' }], estimator: 'the windows\u2019 coordinates on the chosen projection, in time order.', code: SAY.pathCode, keys: 'window_idx, t_start_s of the windows (sbitool/infer.py ids); load.spaces[k].real' } },
      // ------------------------------------------------------------ nearest simulations
      { id: 'nbrs', title: 'Nearest simulations', shape: 'free', step: 'nbrs', params: ['k_nn'], min: 1,
        count: function (S) { return hasNear(S) ? 'window ' + (chosen(S) + 1) : null; },
        legend: function (S) { return [{ name: 'neighbours\u2019 range', color: NEAR(S), form: 'line' }, { name: 'their median', color: NEAR(S) }, { name: 'simulations\u2019 own nearest distance', color: S.C.muted, form: 'line' }]; },
        status: function (S) { return { kind: 'ok', reason: SAY.nbrsStatus + 'Their traces are not available yet: they need the simulated bank\u2019s windows, which the model file does not hold.' }; },
        draw: function (ctx, r, S, Dd) { var N = S.results.nbrs, j = chosen(S), nn = N.nn[j], th = N.theta && N.theta[j], top = { x: r.x, y: r.y, w: r.w, h: 86 }, bot = { x: r.x, y: r.y + 96, w: r.w, h: r.h - 96 }, hits = [];
          var dmax = Math.max(N.ref, nn[nn.length - 1][1]) * 1.15, p = Dd.plot(top, { top: 14, bottom: 34 }), A = Dd.axes(ctx, p, { x: { lo: 0, hi: dmax, name: 'distance in the embedding', unit: '' }, y: null }, S);
          ctx.save(); ctx.strokeStyle = S.C.muted; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.moveTo(A.sx(N.ref), p.y); ctx.lineTo(A.sx(N.ref), p.y + p.h); ctx.stroke();
          ctx.fillStyle = NEAR(S); nn.forEach(function (q, i) { var x = A.sx(q[1]), y = p.y + p.h / 2; ctx.beginPath(); ctx.arc(x, y, 3.4, 0, 6.2832); ctx.fill(); hits.push({ x0: x - 4, x1: x + 4, y0: y - 5, y1: y + 5, id: 'n' + (i + 1), text: 'simulation ' + (q[0] + 1) + ': distance ' + f(q[1], 3) }); });
          ctx.restore();
          if (!whole(th) || !pars().length) { wrapText(ctx, bot, S, Dd, NO_THETA); return hits; }
          var rows = pars().map(function (pm, k) { var v = th.map(function (q) { return q[k]; }).sort(function (a, b) { return a - b; }); return { name: S.pname(k), lo: v[0], mid: v[Math.floor(v.length / 2)], hi: v[v.length - 1], color: NEAR(S), id: 'p' + k }; });
          return hits.concat(Dd.intervals(ctx, bot, S, { rows: rows, x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } })); },
        info: { result: function (S) { var N = S.results.nbrs, j = chosen(S), q = N.nn[j][0][1] / N.ref; return wname(S.subject, (loaded(S) || {}).win, j) + ': its nearest simulation is ' + f(q, 1) + ' times the simulations\u2019 own nearest distance' + (q > 2 ? ': nothing simulated looks like this window.' : q > 1.4 ? ': near the edge of what was simulated.' : ': the encoder has seen windows like it.'); },
          what: { plain: 'For one window (the one selected, else the one farthest from every simulation), the simulated windows the encoder places nearest to it, how near they are compared with how near simulations are to each other, and where their parameters lie in the prior\u2019s range.', formal: 'N_{k}(j) the k simulations with the smallest |z^{real}_{j} - z^{sim}_{i}| over all 32 dimensions; the reference median_{i} min_{i\u2032 != i} |z^{sim}_{i} - z^{sim}_{i\u2032}|; each parameter as (theta - lower bound) / (upper bound - lower bound).' },
          read: ['Near and agreeing: the neighbours are as close as simulations are to each other and their parameters cluster; the encoder knows windows like this one.', 'Far: the nearest simulation is several times the reference distance; no simulated window resembles it (a support failure for this window).', 'Near but scattered parameters: the encoder does not separate those parameters for windows like this; it cannot tell them apart.', 'What it cannot tell: the neighbours\u2019 traces, which are not available yet' + SAY.nbrsRead + '.'],
          sources: [SRC.own], estimator: 'Euclidean nearest neighbours in the full embedding.', code: SAY.nbrsCode, keys: 'nbrs.nn[j] = [simulation index, distance]; nbrs.ref' } },
      // ------------------------------------------------------------ the witness
      { id: 'witness', title: 'Witness', shape: 'free', feeds: ['witness'], params: ['factors', 'n_ref', 'grid'], dim: 2,
        more: [{ id: 'space', name: 'Projection', options: SPACES(false), default: 'pca' }],
        legend: function (S) { return [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }]; },
        status: function (S) { var w = S.results.witness.sp[S.view.space], k = w.scope.filter(function (x) { return x <= 1; }).length;
          return { kind: w.faithful ? 'ok' : 'flag', reason: (w.faithful ? 'This plane may be read: slice fidelity ' + f(w.rho, 2) + ' (at least 0.9), and it resolves the data at ' + k + ' of ' + w.scope.length + ' bandwidths.' : 'Flagged: do not read this plane alone; slice fidelity ' + f(w.rho, 2) + (num(w.rho) && w.rho < 0.9 ? ' is below 0.9' : '') + (k ? '' : ' and no bandwidth resolves the data') + '.') + ' The field is drawn on the plane of the first two axes (in 3D on the floor, in 1D as its profile).' }; },
        view: function (S) { var k = S.view.space, E = loaded(S), Wt = S.results.witness, sp = spaceOf(S, k), key = ['witness', S.subject, E.digest, k, Wt ? Wt.digest : ''].join(':'),
            out = { key: key, comps: compsOf(k), held: full(sp.held), pts: points(S, own(S, k), function () { return 0; }), groups: [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }], density: null, paths: [] };
          if (!Wt) return out;
          var w = Wt.sp[k], m = fieldEnd(w);
          out.field = { comps: [0, 1], x0: w.x0, x1: w.x1, y0: w.y0, y1: w.y1, nx: w.n, ny: w.n, v: w.v, ramp: 'div', lo: -m, hi: m, center: 0, name: 'witness g', unit: '', label: 'witness g' }; return out; },
        info: { result: function (S) { var w = S.results.witness.sp[S.view.space]; return (w.faithful ? 'The plane may be read' : 'The plane should not be read alone') + ': slice fidelity ' + f(w.rho, 2) + '; the bandwidths ' + S.ran.witness.params.factors.replace(/,/g, ', ') + ' times the median distance.'; },
          what: { plain: 'Where on the plane simulations crowd and the recording does not (one colour), and where the recording lies and simulations do not (the other colour). The plane is lifted back into the 32 dimensions, so the field is a slice through the cloud, not a shadow of it.', formal: 'g(z) = (1/n_{ref}) sum_{i} k(z^{ref}_{i}, z) - (1/n) sum_{j} k(z^{real}_{j}, z), k = sum_{s} exp(-|z - z\u2032|^{2} / (2 sigma_{s}^{2})); evaluated at L(y) = P_{bar} + y B, re-normalised onto the sphere; slice fidelity rho = corr_{i}(g(L(y_{i})), g(P_{i})); faithful iff rho >= 0.9 and median_{i} |P_{i} - L(y_{i})| / sigma_{s} <= 1 for some s.' },
          read: ['Good: no strong real-dense region; the windows sit where the field is near zero or simulation-dense.', 'Displaced in bulk: a large real-dense region around the windows, with the simulation-dense region on the other side.', 'Support failure: a small real-dense spot around a few windows; it may be missing from the plane when those windows lie off it.', 'What it cannot tell: whether a region matters statistically (the null-referenced map says), nor anything when the slice fidelity is low (the status icon).'],
          sources: [SRC.guide, SRC.gate, SRC.gretton], estimator: 'the unnormalised witness of the summed Gaussian kernel, field "lift"; the slice fidelity and the off-plane residual per bandwidth.', code: 'hpc/npe_misspec.py witness_function, witness_maps; hpc/witness_run.py (the verdict rule)', keys: 'witness.sp[k].g, rho, scope, faithful, ext; witness_<space>_<method>.npz' } },
      // ------------------------------------------------------------ the null-referenced map
      { id: 'nullmap', title: 'Null-referenced map', shape: 'free', feeds: ['nullmap'], params: ['B', 'level'], dim: 2,
        more: [{ id: 'space', name: 'Projection', options: SPACES(false), default: 'pca' }],
        legend: function (S) { return [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }]; },
        status: function (S) { var w = S.results.nullmap.sp[S.view.space]; return { kind: w.nNeg || beyondPoint(w) ? 'flag' : 'ok', reason: (w.nNeg ? 'Flagged: ' + w.nNeg + ' cells lie beyond the real-dense threshold.' : 'No cell beyond the real-dense threshold.') + (w.nPos ? ' ' + w.nPos + ' beyond the simulation-dense one.' : '') + ' Point level: ' + nameOf(S.subject) + (beyondPoint(w) ? ' lies deeper than single simulated windows reach.' : ' lies within what single simulated windows reach.') }; },
        view: function (S) { var k = S.view.space, E = loaded(S), Nm = S.results.nullmap, sp = spaceOf(S, k), key = ['nullmap', S.subject, E.digest, k, Nm ? Nm.digest : ''].join(':'),
            out = { key: key, comps: compsOf(k), held: full(sp.held), pts: points(S, own(S, k), function () { return 0; }), groups: [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }], density: null, paths: [] };
          if (!Nm) return out;
          var w = Nm.sp[k];
          out.field = { comps: [0, 1], x0: w.x0, x1: w.x1, y0: w.y0, y1: w.y1, nx: w.n, ny: w.n, v: clipped(w), ramp: 'div', lo: -2, hi: 2, center: 0, name: 'observed / threshold', unit: '', label: 'obs. / ' + FM.level(S.ran.nullmap.params.level) + ' threshold', contours: [-1, 1] }; return out; },
        info: { result: function (S) { var w = S.results.nullmap.sp[S.view.space]; return (w.nNeg ? w.nNeg + ' cells lie beyond the real-dense threshold: the recording occupies ground the simulator\u2019s own variability does not reach on this plane.' : 'No cell lies beyond the family-wise thresholds on this plane.') + ' Point level: ' + nameOf(S.subject) + (beyondPoint(w) ? ' lies deeper than single simulated windows reach.' : ' lies within what single simulated windows reach.'); },
          what: { plain: 'The witness measured against what simulations alone produce: the same field is computed many times with a simulated window in place of the recording, and the largest values over the whole plane set a threshold. The two lines mark \u00b11: inside them, what simulations alone produce; beyond them, beyond that threshold.', formal: 'obs(y) = median over picks of g with one window of the recording; g_{b}(y) the same with one simulated window of the pool, b = 1 .. B; t_{neg} = q_{level}(max_{y} -g_{b}(y)), t_{pos} = q_{level}(max_{y} g_{b}(y)); drawn: obs / t_{neg} where obs < 0, obs / t_{pos} elsewhere, so |value| > 1 is beyond the family-wise threshold; the point level: mean over picks of (mean kernel to the reference - S) against q_{level} of the same for simulated windows.' },
          read: ['Good: no region crosses the lines at \u00b11: nothing the simulator\u2019s own sampling could not produce.', 'Real-dense beyond the threshold: a region the recording occupies that simulations do not reach: a real discrepancy, located.', 'Simulation-dense beyond the threshold: simulations crowd where the recording is absent; with tens of windows this can be sampling.', 'What it cannot tell: anything off this plane; the threshold controls the error over the whole plane, not per cell.'],
          sources: [SRC.guide, SRC.gate], estimator: 'witness_null_map with the open recording as the one group: B null draws of one simulated window each, 8 window picks, the maximum statistic over the grid for the family-wise thresholds.', code: 'hpc/npe_misspec.py witness_null_map', keys: 'nullmap[k].obs, rel, t_neg, t_pos, gv, pt_neg, flag; witness_null_<space>_<method>.npz' } }],
    tourDo: {
      runAll: function (k, c) { c._runGo(); },
      dim3: function (k, c) { c.setState({ dims: Object.assign({}, (c.state || {}).dims, { map: 3 }) }); },
      mapTest: function (k, c) { c.renderVals().arrPresets.filter(function (p) { return p.title === 'Map and test'; })[0].pick(); },
      overview: function (k, c) { c.renderVals().arrPresets.filter(function (p) { return p.title === 'Overview'; })[0].pick(); } },
    tourOk: { ran: function (S) { return 'load' in S.results && 'test' in S.results; }, selected: function (S) { return Object.keys(S.sel).length > 0; } }
  };
  // ---------------------------------------------------------------- a missing value: an empty panel with its reason
  // there: a list counts when it holds a number; whole: a list whose every entry, at every depth, is there
  function there(v) { if (v == null) return false; if (typeof v !== 'object') return typeof v !== 'number' || isFinite(v); if (v.length === undefined) return true;
    for (var i = 0; i < v.length; i++) if (there(v[i])) return true; return false; }
  function whole(v) { if (v == null) return false; if (typeof v !== 'object') return there(v); if (!v.length) return false; for (var i = 0; i < v.length; i++) if (!whole(v[i])) return false; return true; }
  var wholeOf = typeof WeakMap === 'function' ? new WeakMap() : null;     // `whole` of a list, looked at once
  function full(v) { if (!v || typeof v !== 'object' || !wholeOf) return whole(v) ? v : null; if (!wholeOf.has(v)) wholeOf.set(v, whole(v)); return wholeOf.get(v) ? v : null; }
  function hasNear(S) { var N = S.results.nbrs; return !!(N && full(N.nn)); }
  var NO_THETA = 'The parameters of these neighbours are missing: only their distances are shown.';
  var LOAD_FIRST = 'Nothing to draw yet: run \u201cEmbeddings and projections\u201d.';
  function box(w) { return [w.x0, w.x1, w.y0, w.y1, w.n].every(num) && w.x1 > w.x0 && w.y1 > w.y0 ? 1 : null; }
  function grid(v, w) { return v && v.length === w.n * w.n && there(v) ? 1 : null; }
  // the recording's own points on a space, what every view needs
  function rows(S, k) { var E = loaded(S), sp = spaceOf(S, k); if (!E) return [['the recording\u2019s windows', null]];
    return [['the windows\u2019 times', E.win.every(function (w) { return num(w.t0) && num(w.t1); }) ? 1 : null], ['the windows on this projection', sp.real && sp.real.length === E.win.length ? full(sp.real) : null]]; }
  function flags(S) { return S.results.test ? [['the windows\u2019 flags', full(flagsOf(S))]] : []; }
  // what each panel cannot be drawn without: [[what it is, the value]]
  var WANTS = {
    map: function (S) { var W = rows(S, S.view.space), N = S.view.nbrs && S.results.nbrs; if (!loaded(S)) return W; if (S.view.sim || N) W.push(['the simulations on this projection', full(spaceOf(S, S.view.space).sim)]); if (N) W.push(['the nearest simulations', full(N.nn)]);
      return byOf(S) === 'flag' ? W.concat(flags(S)) : W; },
    test: function (S) { var R = S.results.test || {}; return [['the windows\u2019 statistics', full(R.t)], ['their p-values', full(R.p)], ['their flags', full(R.flag)], ['the null', full(R.nullT)], ['the recording\u2019s statistic', R.T], ['its p-value', R.pOneGroup], ['the verdict', R.discrepant], ['the null\u2019s quantile', R.crit], ['the number of flagged windows', R.kFlag], ['the number that chance allows', R.kCrit], ['the level', R.alpha]]; },
    rank: function (S) { var E = S.results.load || {}; return [['the simulations\u2019 spectrum', full(E.evSim)], ['the recording\u2019s spectrum (fewer than two windows have none)', full(E.evReal)], ['the simulations\u2019 effective rank', E.rankSim], ['the number of dimensions', E.d]]; },
    path: function (S) { return rows(S, S.view.space).concat(loaded(S) ? flags(S) : []); },
    nbrs: function (S) { var N = S.results.nbrs || {}; return [['the nearest simulations', full(N.nn)], ['the simulations\u2019 own nearest distance', N.ref]]; },
    witness: function (S) { var W = rows(S, S.view.space), Wt = S.results.witness, w; if (!Wt) return W; w = (Wt.sp || {})[S.view.space] || {};
      return W.concat([['the witness', grid(w.v, w)], ['its place on the plane', box(w)], ['the verdict on the plane', w.faithful], ['the distances off the plane', full(w.scope)]]); },
    nullmap: function (S) { var W = rows(S, S.view.space), Nm = S.results.nullmap, w; if (!Nm) return W; w = (Nm.sp || {})[S.view.space] || {};
      return W.concat([['the null-referenced field', grid(w.rel, w)], ['its place on the plane', box(w)], ['the cells beyond the thresholds', num(w.nNeg) && num(w.nPos) ? 1 : null], ['the point level', w.subregions && w.subregions.length && w.subregions.every(function (q) { return there(q.flag); }) ? 1 : null]]); } };
  function lack(pid, S) { if (!loaded(S) && !('load' in S.results) && pid !== 'test' && pid !== 'nbrs' && pid !== 'rank') return LOAD_FIRST;
    var out = WANTS[pid](S).filter(function (w) { return !there(w[1]); }).map(function (w) { return w[0]; }).filter(function (w, i, a) { return a.indexOf(w) === i; });
    return out.length ? 'Nothing to draw: missing or not defined: ' + out.join('; ') + '.' : null; }
  function wrapText(ctx, r, S, Dr, t) { ctx.save(); ctx.font = Dr.font(S, 11); ctx.fillStyle = S.C.muted; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; var lines = [''];
    t.split(' ').forEach(function (w) { var l = lines[lines.length - 1], q = l ? l + ' ' + w : w; if (l && ctx.measureText(q).width > r.w - 24) lines.push(w); else lines[lines.length - 1] = q; });
    lines.forEach(function (l, i) { ctx.fillText(l, r.x + r.w / 2, r.y + r.h / 2 + (i - (lines.length - 1) / 2) * 15); }); ctx.restore(); return []; }
  L.panels.forEach(function (p) {
    function guard(o, key, empty) { var was = o[key]; if (was) o[key] = function () { var S = key === 'draw' ? arguments[2] : arguments[0], why = lack(p.id, S); return why ? empty(why, arguments) : was.apply(o, arguments); }; }
    guard(p, 'draw', function (why, a) { return wrapText(a[0], a[1], a[2], a[3], why); });
    guard(p, 'view', function () { return null; });       // the kit leaves the picture empty; the status and the information say why
    guard(p, 'legend', function () { return []; });
    guard(p, 'status', function (why) { return { kind: 'needs', reason: why }; });
    guard(p.info, 'result', function (why) { return why; });
  });
  ['path'].forEach(function (id) { var p = L.panels.filter(function (q) { return q.id === id; })[0]; p.status = function (S) { var why = lack(id, S); return why ? { kind: 'needs', reason: why } : null; }; });
  // @illustrative
  // ---------------------------------------------------------------- THE FRAME'S ILLUSTRATIVE DATA, in the forms above
  // emb_data.py (seeded) makes the embeddings and the projections; SIM[step] computes from them with the pipeline's estimators
  // (hpc/npe_misspec.py, hpc/gate_data.py), and emb_check.js compares every number with the script's own Python computation
  // (emb_ref.json). `sim` in a value is the generator's own (both recordings, the check's fields): no drawing reads it.
  var D = kit.data, M = D.meta, SIMS = {};
  D.subjects = M.subjects; D.windowS = M.win_s;
  function ri(id) { return Math.max(0, placeOf(id)); }
  function sq(a, b) { var s = 0; for (var i = 0; i < a.length; i++) { var d = a[i] - b[i]; s += d * d; } return s; }
  function kmean(z, Sset, bw) { var s = 0; for (var i = 0; i < Sset.length; i++) { var d = sq(z, Sset[i]); for (var k = 0; k < bw.length; k++) s += Math.exp(-d / (2 * bw[k] * bw[k])); } return s / Sset.length; }
  function k1(z, y, bw) { var d = sq(z, y), s = 0; for (var k = 0; k < bw.length; k++) s += Math.exp(-d / (2 * bw[k] * bw[k])); return s; }
  function quantile(a, q) { var b = a.slice().sort(function (x, y) { return x - y; }), h = (b.length - 1) * q, lo = Math.floor(h); return b[lo] + (h - lo) * (b[Math.min(b.length - 1, lo + 1)] - b[lo]); }
  function median(a) { return quantile(a, 0.5); }
  function binomPpf(q, n, p) { var c = 0, pk = Math.pow(1 - p, n); for (var k = 0; k <= n; k++) { c += pk; if (c >= q - 1e-12) return k; pk = pk * (n - k) / (k + 1) * p / (1 - p); } return n; }
  function norm(v) { var s = 0; for (var i = 0; i < v.length; i++) s += v[i] * v[i]; return Math.sqrt(s); }
  function jacobiEig(A) { var n = A.length, a = A.map(function (r) { return r.slice(); });
    for (var sw = 0; sw < 60; sw++) { var off = 0, p, q; for (p = 0; p < n; p++) for (q = p + 1; q < n; q++) off += a[p][q] * a[p][q]; if (off < 1e-24) break;
      for (p = 0; p < n; p++) for (q = p + 1; q < n; q++) { if (Math.abs(a[p][q]) < 1e-300) continue; var th = (a[q][q] - a[p][p]) / (2 * a[p][q]), t = (th >= 0 ? 1 : -1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c, k;
        for (k = 0; k < n; k++) { var akp = a[k][p], akq = a[k][q]; a[k][p] = c * akp - s * akq; a[k][q] = s * akp + c * akq; }
        for (k = 0; k < n; k++) { var apk = a[p][k], aqk = a[q][k]; a[p][k] = c * apk - s * aqk; a[q][k] = s * apk + c * aqk; } } }
    return a.map(function (r, i) { return r[i]; }).sort(function (x, y) { return y - x; }); }
  // gate_data.effective_rank: the participation ratio of the covariance's eigenvalues, and the explained-variance ratios
  function effRank(Z) { var n = Z.length, E = Z[0].length, m = [], i, j, k; for (j = 0; j < E; j++) { var s = 0; for (i = 0; i < n; i++) s += Z[i][j]; m.push(s / n); }
    var C = []; for (j = 0; j < E; j++) { C.push([]); for (k = 0; k < E; k++) C[j].push(0); }
    for (i = 0; i < n; i++) for (j = 0; j < E; j++) { var dj = Z[i][j] - m[j]; for (k = j; k < E; k++) C[j][k] += dj * (Z[i][k] - m[k]); }
    for (j = 0; j < E; j++) for (k = j; k < E; k++) { C[j][k] /= (n - 1); C[k][j] = C[j][k]; }
    var ev = jacobiEig(C).map(function (v) { return Math.max(0, v); }), S = ev.reduce(function (a, b) { return a + b; }, 0), S2 = ev.reduce(function (a, b) { return a + b * b; }, 0);
    return { r: S * S / S2, ratios: ev.map(function (v) { return v / S; }) }; }
  // sklearn.manifold.trustworthiness: 1 - 2 / (n k (2n - 3k - 1)) sum_i sum_{j in N_k(i) on the map} max(0, r(i, j) - k)
  function rankTable(X) { var n = X.length, R = []; for (var i = 0; i < n; i++) { var d = []; for (var j = 0; j < n; j++) d.push(j === i ? Infinity : sq(X[i], X[j]));
      var ord = d.map(function (v, j) { return j; }).sort(function (a, b) { return d[a] - d[b] || a - b; }), r = new Int32Array(n); ord.forEach(function (j, q) { r[j] = q + 1; }); R.push(r); } return R; }
  function trust(R, Y, k) { var n = Y.length, t = 0; for (var i = 0; i < n; i++) { var d = []; for (var j = 0; j < n; j++) d.push(j === i ? Infinity : sq(Y[i], Y[j]));
      var nn = d.map(function (v, j) { return j; }).sort(function (a, b) { return d[a] - d[b] || a - b; }).slice(0, k); for (var q = 0; q < k; q++) t += Math.max(0, R[i][nn[q]] - k); }
    return 1 - 2 / (n * k * (2 * n - 3 * k - 1)) * t; }
  function bandwidths(zs, zr, factors) { var P = zs.concat(zr), ds = []; for (var i = 0; i < P.length; i++) for (var j = i + 1; j < P.length; j++) ds.push(Math.sqrt(sq(P[i], P[j])));
    var med = median(ds); return { med: med, bw: factors.map(function (f) { return f * med; }) }; }
  function ext2(sp) { var all = sp.sim.concat(sp.real), lo0 = Infinity, hi0 = -Infinity, lo1 = Infinity, hi1 = -Infinity;
    all.forEach(function (c) { if (c[0] < lo0) lo0 = c[0]; if (c[0] > hi0) hi0 = c[0]; if (c[1] < lo1) lo1 = c[1]; if (c[1] > hi1) hi1 = c[1]; });
    return [lo0 - 0.06 * (hi0 - lo0), hi0 + 0.06 * (hi0 - lo0), lo1 - 0.06 * (hi1 - lo1), hi1 + 0.06 * (hi1 - lo1)]; }
  function lift(sp, y) { var v = sp.mean.map(function (m, i) { return m + y[0] * sp.basis[0][i] + y[1] * sp.basis[1][i]; }), n = norm(v); return v.map(function (x) { return x / n; }); }
  function factorsOf(s) { return String(s).split(',').map(Number); }
  var memo = {}; function cached(key, f) { if (!(key in memo)) memo[key] = f(); return memo[key]; }
  function zSim(ex) { return D.enc[D.ex[ex].enc]; }
  function zReal(ex, r) { return D.ex[ex].real[r]; }
  // the steps' computations, as before the forms
  function computeLoad(P, ex) { return cached('load|' + ex + '|' + P.perplexity + '|' + P.trust_k, function () {
    var X = D.ex[ex], zs = zSim(ex), sp = { pca: X.space.pca, contrast: X.space.contrast, tsne: X.space['tsne' + P.perplexity] };
    var pooled = zs.concat(X.real[0], X.real[1]), R = cached('ranks|' + X.enc + '|' + ex, function () { return rankTable(pooled); }), Y = sp.tsne.sim.concat(sp.tsne.real), tr = {};
    [[0], [1], [2], [0, 1], [0, 2], [1, 2], [0, 1, 2]].forEach(function (c) { tr[c.join('')] = trust(R, Y.map(function (y) { return c.map(function (q) { return y[q]; }); }), P.trust_k); });
    var rs = effRank(zs); return { ex: ex, spaces: sp, trust: tr, rank_sim: rs.r, ev_sim: rs.ratios, recs: [0, 1].map(function (r) { var q = effRank(zReal(ex, r)); return { rank_real: q.r, ev_real: q.ratios }; }) }; }); }
  function computeTest(P, ex) { return cached('test|' + ex + '|' + P.factors + '|' + P.n_ref + '|' + P.n_null + '|' + P.alpha, function () {
    var zs = zSim(ex), fit = D.fit_idx.slice(0, P.n_ref).map(function (i) { return zs[i]; }), pool = D.pool_idx.slice(0, P.n_null).map(function (i) { return zs[i]; });
    var B = bandwidths(zs, zReal(ex, 0).concat(zReal(ex, 1)), factorsOf(P.factors)), bw = B.bw, S = bw.length, kaa = 0;
    fit.forEach(function (a) { fit.forEach(function (b) { kaa += k1(a, b, bw); }); }); kaa /= fit.length * fit.length;
    var nul = pool.map(function (z) { return kaa + S - 2 * kmean(z, fit, bw); });
    var recs = [0, 1].map(function (r) { var zr = zReal(ex, r), t = zr.map(function (z) { return kaa + S - 2 * kmean(z, fit, bw); }),
        p = t.map(function (v) { return (nul.filter(function (u) { return u >= v; }).length + 1) / (nul.length + 1); }), flag = p.map(function (x) { return x < P.alpha; });
      var p1 = median(p), k = flag.filter(Boolean).length;
      return { t: t, p: p, flag: flag, nullT: nul, T: median(t), pOneGroup: p1, pSubregionGroups: null, crit: quantile(nul, 1 - P.alpha), kFlag: k, kCrit: binomPpf(1 - P.alpha, zr.length, P.alpha), share: k / zr.length, size: null, alpha: P.alpha, discrepant: p1 < P.alpha, differs: null }; });
    return { med: B.med, bw: bw, recs: recs }; }); }
  function computeWitness(P, ex, r) { return cached('wit|' + ex + '|' + r + '|' + P.factors + '|' + P.n_ref + '|' + P.grid, function () {
    var zs = zSim(ex), fit = D.fit_idx.slice(0, P.n_ref).map(function (i) { return zs[i]; }), pool = D.pool_idx.map(function (i) { return zs[i]; });
    var bw = bandwidths(zs, zReal(ex, 0).concat(zReal(ex, 1)), factorsOf(P.factors)).bw, out = { bw: bw, n: P.grid, sp: {} };
    ['pca', 'contrast'].forEach(function (k) { var sp = D.ex[ex].space[k], ext = ext2(sp), n = P.grid, G = [], Ql, muFit;
      for (var j = 0; j < n; j++) for (var i = 0; i < n; i++) G.push([ext[0] + (i + 0.5) * (ext[1] - ext[0]) / n, ext[2] + (j + 0.5) * (ext[3] - ext[2]) / n]);
      Ql = G.map(function (y) { return lift(sp, y); }); muFit = Ql.map(function (q) { return kmean(q, fit, bw); });
      var zr = zReal(ex, r), g = Ql.map(function (q, i) { return muFit[i] - kmean(q, zr, bw); });
      // slice fidelity rho and the off-plane residual in units of each bandwidth (witness guide, eqs. 5, 6)
      var Pw = pool.concat(zr), Yw = Pw.map(function (z) { var c = z.map(function (x, q) { return x - sp.mean[q]; }); return [c.reduce(function (s, x, q) { return s + x * sp.basis[0][q]; }, 0), c.reduce(function (s, x, q) { return s + x * sp.basis[1][q]; }, 0)]; });
      var res = Pw.map(function (z, i) { var y = Yw[i], L0 = sp.mean.map(function (m, q) { return m + y[0] * sp.basis[0][q] + y[1] * sp.basis[1][q]; }); return Math.sqrt(sq(z, L0)); });
      var gp = Pw.map(function (z) { return kmean(z, fit, bw) - kmean(z, zr, bw); }), gl = Yw.map(function (y) { var q = lift(sp, y); return kmean(q, fit, bw) - kmean(q, zr, bw); });
      var ma = gp.reduce(function (a, b) { return a + b; }, 0) / gp.length, mb = gl.reduce(function (a, b) { return a + b; }, 0) / gl.length, sab = 0, saa = 0, sbb = 0;
      gp.forEach(function (x, i) { sab += (x - ma) * (gl[i] - mb); saa += (x - ma) * (x - ma); sbb += (gl[i] - mb) * (gl[i] - mb); });
      var rho = sab / Math.sqrt(saa * sbb), mr = median(res), scope = bw.map(function (b) { return mr / b; });
      out.sp[k] = { ext: ext, g: g, muFit: muFit, Ql: Ql, rho: rho, scope: scope, faithful: rho >= 0.9 && Math.min.apply(null, scope) <= 1 }; });
    return out; }); }
  function computeNull(P, ex, r, Wt) { return cached('null|' + ex + '|' + r + '|' + P.factors + '|' + P.n_ref + '|' + P.grid + '|' + P.B + '|' + P.level, function () {
    var zs = zSim(ex), fit = D.fit_idx.slice(0, P.n_ref).map(function (i) { return zs[i]; }), pool = D.pool_idx.map(function (i) { return zs[i]; }), bw = Wt.bw, S = bw.length, zr = zReal(ex, r), picks = D.picks[r], out = {};
    ['pca', 'contrast'].forEach(function (k) { var w = Wt.sp[k], Mneg = [], Mpos = [], ptn = [];
      D.null_draws[r].slice(0, P.B).forEach(function (b) { var zb = pool[b], mn = -Infinity, mp = -Infinity;
        for (var i = 0; i < w.Ql.length; i++) { var gb = w.muFit[i] - k1(w.Ql[i], zb, bw); if (-gb > mn) mn = -gb; if (gb > mp) mp = gb; }
        Mneg.push(mn); Mpos.push(mp); ptn.push(S - kmean(zb, fit, bw)); });
      var obs = w.Ql.map(function (q, i) { return median(picks.map(function (j) { return w.muFit[i] - k1(q, zr[j], bw); })); });
      var gv = picks.reduce(function (s, j) { return s + kmean(zr[j], fit, bw) - S; }, 0) / picks.length, tn = quantile(Mneg, P.level), tp = quantile(Mpos, P.level), pt = quantile(ptn, P.level);
      out[k] = { obs: obs, rel: obs.map(function (o) { return o < 0 ? o / tn : o / tp; }), t_neg: tn, t_pos: tp, gv: gv, pt_neg: pt, flag: gv < -pt,
        n_neg: obs.filter(function (o) { return o < -tn; }).length, n_pos: obs.filter(function (o) { return o > tp; }).length, ext: w.ext, n: Wt.n }; });
    return out; }); }
  function computeNbrs(P, ex, r) { return cached('nn|' + ex + '|' + r + '|' + P.k_nn, function () {
    var zs = zSim(ex), ref = cached('nnref|' + D.ex[ex].enc, function () { return median(zs.map(function (z, i) { var m = Infinity; zs.forEach(function (y, j) { if (j !== i) { var d = sq(z, y); if (d < m) m = d; } }); return Math.sqrt(m); })); });
    var nn = zReal(ex, r).map(function (z) { return zs.map(function (y, i) { return [i, Math.sqrt(sq(z, y))]; }).sort(function (a, b) { return a[1] - b[1] || a[0] - b[0]; }).slice(0, P.k_nn); });
    return { ref: ref, nn: nn }; }); }
  // the forms: both recordings' windows on every space, one of them the value's own
  function windowsOf(r) { return cached('win|' + r, function () { var out = []; for (var j = 0; j < M.recs[r].n; j++) out.push({ w: j, c: null, k: j, t0: j * M.win_s, t1: (j + 1) * M.win_s }); return out; }); }
  function realOf(sp, r) { var o = r ? M.recs[0].n : 0; return sp.real.slice(o, o + M.recs[r].n); }
  function pictureOf(ex, r, spaces) { var out = {}; ['pca', 'contrast', 'tsne'].forEach(function (k) { var q = spaces[k]; out[k] = q ? { sim: q.sim, real: realOf(q, r), held: q.held } : null; });
    return { win: windowsOf(r), T: M.recs[r].T, n: M.recs[r].n, d: M.E, nSim: M.n_sim, spaces: out, trust: null, rankSim: null, rankReal: null, evSim: null, evReal: null, sim: { ex: ex, spaces: spaces } }; }
  // before the run: the linear projections of the example's data; the second recording on the axes of the first
  function REST(S) { var r = ri(S.subject), ex = S.example; return cached('rest|' + ex + '|' + r, function () { return Object.assign(pictureOf(ex, r, { pca: D.ex[ex].space.pca, contrast: D.ex[ex].space.contrast }), { digest: 'rest ' + ex + ' ' + r }); }); }
  function OTHER(S) { var E = loaded(S), r = 1 - ri(S.subject), T = S.results.test, q = cached('other|' + E.digest + '|' + r, function () { var s = E.sim.spaces;
      return { id: M.recs[r].name, name: M.recs[r].name, win: windowsOf(r), pca: realOf(s.pca, r), contrast: realOf(s.contrast, r), tsne: s.tsne ? realOf(s.tsne, r) : null }; });
    return Object.assign({ digest: E.digest + (T ? T.digest : ''), test: T ? T.sim.recs[r] : null }, q); }
  SIMS.load = function (P, ex, r) { var q = computeLoad(P, ex), v = pictureOf(ex, r, q.spaces); v.sim.recs = q.recs;
    return Object.assign(v, { trust: q.trust, rankSim: q.rank_sim, evSim: q.ev_sim, rankReal: q.recs[r].rank_real, evReal: q.recs[r].ev_real }); };
  SIMS.test = function (P, ex, r) { var q = computeTest(P, ex); return Object.assign({}, q.recs[r], { sim: q }); };
  function edges(e, n) { return { x0: e[0], x1: e[1], y0: e[2], y1: e[3], n: n }; }
  SIMS.witness = function (P, ex, r) { var q = computeWitness(P, ex, r), sp = {}; ['pca', 'contrast'].forEach(function (k) { var w = q.sp[k], s = D.ex[ex].space[k];
      sp[k] = Object.assign(edges(w.ext, q.n), { v: w.g, rho: w.rho, scope: w.scope, faithful: w.faithful, real: realOf(s, r), varFrac: s.held[0] + s.held[1] }); }); return { sp: sp }; };
  SIMS.nullmap = function (P, ex, r) { var q = computeNull(P, ex, r, computeWitness(P, ex, r)), sp = {}; ['pca', 'contrast'].forEach(function (k) { var w = q[k];
      sp[k] = Object.assign(edges(w.ext, w.n), { rel: w.rel, tNeg: w.t_neg, tPos: w.t_pos, nNeg: w.n_neg, nPos: w.n_pos, pointTNeg: w.pt_neg, subregions: [{ subregion: null, value: w.gv, flag: w.flag }], sim: { obs: w.obs } }); }); return { sp: sp, groups: 'one' }; };
  SIMS.nbrs = function (P, ex, r) { var q = computeNbrs(P, ex, r); return { nn: q.nn, ref: q.ref, theta: q.nn.map(function (w) { return w.map(function (z) { return D.theta[z[0]]; }); }) }; };
  L.steps.forEach(function (s) { s.compute = function (P, data, R, ex, subj) { var v = SIMS[s.id](P, ex, ri(subj));
    v.digest = JSON.stringify([s.id, ex, subj].concat(s.params.map(function (q) { return P[q]; }), s.needs.map(function (q) { return R[q].digest; }))); return v; }; });
  // the example switch and its tours
  L.example = { name: 'Example', default: 'well', options: [{ id: 'well', label: 'Well specified' }, { id: 'bulk', label: 'Displaced in bulk' }, { id: 'support', label: 'Outside the support' }, { id: 'collapsed', label: 'Collapsed embedding' }] };
  Object.assign(L.tourDo, { bulk: function (k, c) { c.setState({ ex: 'bulk' }); }, support: function (k, c) { c.setState({ ex: 'support' }); }, collapsed: function (k, c) { c.setState({ ex: 'collapsed' }); },
    selectRun: function (k) { var ids = []; for (var j = 20; j < 28; j++) ids.push(wid(M.recs[0].name, j)); k.select(ids, 'set'); } });
  Object.assign(L.tourOk, { isBulk: function (S) { return S.example === 'bulk'; }, isSupport: function (S) { return S.example === 'support'; }, isCollapsed: function (S) { return S.example === 'collapsed'; } });
  // @end
  return L;
}
