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
//   load         win [n of {w (the row), c (its subregion: the engine's `subregion`, the index in the recording's partition BEFORE any
//                removal, from 0, shown as S1, S2, ... and coloured by it), k (its place in time, from 0), t0, t1 (s)}]; T (s); n, d,
//                nSim; spaces {pca (4 axes), contrast (3), tsne (3): each {sim [N_sim rows], real [n rows], held (the share of
//                the variance per axis, null for t-SNE)} or null}; trust {'0', '1', '2', '01', '02', '12', '012'}; rankSim,
//                rankReal; evSim, evReal (d shares, decreasing);
//                and what Processing has set aside of the recording, lists of electrodes: centres (the centre of each subregion that
//                is left, in the order of the indices), dropped (the centres of those discarded), excluded (the electrodes left out)
//   test         t, p, flag (n); nullT (the null's values); T (the median of t); crit; kFlag; size ([lo, hi], the band of the share of
//                windows that a calibrated check flags, or null); alpha; nRef, nNull (the simulations used); nSub (the
//                subregions that are left); discrepant (the verdict; null: it stands in kit.data.verdict). THE TWO FORMS OF THE TEST, never to
//                be mapped by a name's likeness:
//                  pOneGroup         the recording as ONE group: the median of its windows' p (the engine's `p_one`)
//                  pSubregionGroups  its SUBREGIONS as groups (the engine's `p_group`)
//                The verdict is the engine's `verdict`, read from pOneGroup today; no drawing compares a p with alpha.
//   witness      sp {pca, contrast: {v (n n), x0, x1, y0, y1 (the EDGES of the field), n (cells a side), rho (or null), scope
//                (per bandwidth), faithful; real [n rows of 2] the windows ON THIS PLANE, varFrac: its share of the variance}}
//   nullmap      sp {pca, contrast: {rel (n n), x0, x1, y0, y1, n, tNeg, tPos, nNeg, nPos (cells beyond)}}; from: the digest of the
//                witness it was made with, whose plane and places it has
//   nbrs         nn [n of [[row of the simulations, distance]]]; ref; theta [n of [per neighbour, the parameters in the unit
//                box]] or null
//   kit.data     subjects [{id, name, batch}] (the recordings, in the project's order); model {name, placeholder, member, M,
//                parameters [{id, name, symbol, unit, range}]}; windowS (one window's length, s), duration (s, before `load`)
//   and, each or null: other, the recording chosen under "Another recording" on the axes of this one: {id, pca, contrast [rows]}, with
//                otherTest {id, flag} and otherVerdict {id, discrepant, p}; verdict {form ('pOneGroup' or 'pSubregionGroups'), p, alpha,
//                discrepant}; theta [n of [per neighbour, the parameters in the unit box]], where a value does not hold them
// A value that is missing leaves its panel empty, with the reason in the picture, the status and the information (`WANTS`, the
// kit's `pending`).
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
  // the recording chosen under "Another recording" on the axes of this one: {id, pca, contrast, flag, verdict}, or null
  function otherId(S) { var id = ((S.views || {}).map || {}).other; return id && id !== S.subject && placeOf(id) >= 0 ? id : ''; }
  function otherOf(S) {
    var id = otherId(S), D0 = kit.data, of = function (q) { return q && q.id === id ? q : null; }, o, q;
    if (!id) return null;
    // @illustrative
    return OTHER(S, id);
    // @end
    o = of(D0.other); q = of(D0.otherTest);
    return o && { id: id, pca: o.pca, contrast: o.contrast, flag: q && full(q.flag), verdict: of(D0.otherVerdict) };
  }
  // what the application says of a question it asks for the page: {waiting, problem} (nothing in a frame)
  function asked(id) { var h = kit.data.host; return (h && h.live && h.live[id]) || {}; }
  // ---------------------------------------------------------------- reading helpers (from the results; no computation)
  function num(v) { return typeof v === 'number' && isFinite(v); }
  var UNDEF = 'not defined';                              // a statistic that does not exist is never written as a number
  var FM = kit.fmt; // U7: every displayed number through the kit's one formatter
  function f(v, d) { return num(v) ? FM.num(v, d) : UNDEF; }
  function pv(p) { return num(p) && p < 0.001 ? '< 0.001' : f(p, 3); }
  function pct(v) { return num(v) ? FM.pct(v) : UNDEF; }
  // windows by subregion: [the rows] -> "S1: 2-4, 7; S3: 1"
  function runs(win, idx) { var out = [], by = {}, order = []; idx.forEach(function (j) { var c = win[j].c; if (!by[c]) { by[c] = []; order.push(c); } by[c].push(win[j].k); });
    order.forEach(function (c) { var a = null, b = null, seg = [], end = function () { if (a !== null) seg.push(a === b ? String(a + 1) : (a + 1) + '\u2013' + (b + 1)); }; by[c].forEach(function (k) { if (a !== null && k === b + 1) b = k; else { end(); a = b = k; } }); end(); out.push(sub(c) + ': ' + seg.join(', ')); });
    return out.join('; '); }
  function sub(c) { return 'S' + (c + 1); }
  function many(n, one) { return n + ' ' + one + (n === 1 ? '' : 's'); }
  // what Processing has set aside of the recording, by count: '3 of 4 subregions, 1 electrode left out'; '' when nothing is
  function count(v) { return v && v.length ? v.length : 0; }
  function aside(E) { var g = count(E && E.dropped), x = count(E && E.excluded), k = count(E && E.centres);
    return (g ? [k ? k + ' of ' + many(k + g, 'subregion') : many(g, 'subregion') + ' discarded'] : []).concat(x ? [many(x, 'electrode') + ' left out'] : []).join(', '); }
  // the same by name, for the information: the discarded are the indices that no window and no centre has
  function asideNames(E) { var g = count(E.dropped), k = count(E.centres), x = count(E.excluded), left = subs(E), gone = [], i;
    if (g && k === left.length) for (i = 0; i < k + g; i++) if (left.indexOf(i) < 0) gone.push(sub(i));
    // a record written before the engine gave the centres (block E7) numbers the subregions that were LEFT: nothing is said of numbers then
    return (g ? ' Discarded in Processing: ' + (gone.length === g ? gone.join(', ') : many(g, 'subregion')) + (k ? '; the others keep their numbers.' : '; run Projections again to see the others under their own numbers.') : '') + (x ? ' Left out in Processing: ' + many(x, 'electrode') + '.' : ''); }
  function wshort(w) { return 'window ' + (w.k + 1) + ' of ' + sub(w.c); }
  function pre(id) { return 'w' + (placeOf(id) + 1) + '_'; }   // a window's id: its recording's place in the project, its row
  function wid(id, j) { return pre(id) + (j + 1); }
  // t-SNE and the trustworthiness come with the step "Embeddings and projections"
  function byOf(S) { return S.view.by === 'flag' && !S.results.test ? 'rec' : S.view.by; } // colour by flag needs the test
  function kOf(S, k) { return k === 'tsne' && !S.results.load ? 'pca' : k; }
  function spaceOf(S, k) { var E = loaded(S); return (E && E.spaces && E.spaces[kOf(S, k)]) || {}; }
  var TSNE_DIS = function (S) { return !S.results.load; }, TSNE_WHY = 't-SNE comes with the step \u201cEmbeddings and projections\u201d';
  function wname(id, win, j, n) { var w = win && win[j]; return nameOf(id) + ', ' + (w && num(w.k) && num(w.c) ? wshort(w) : 'window ' + (j + 1) + (n ? ' of ' + n : '')) + (w && num(w.t0) && num(w.t1) ? ' (' + FM.span(w.t0, w.t1, 's') + ')' : ''); }
  function SPACES(withT) { var o = [{ v: 'pca', label: 'PCA' }, { v: 'contrast', label: 'Contrast' }]; if (withT) o.push({ v: 'tsne', label: 't-SNE', dis: TSNE_DIS, title: TSNE_WHY }); return o; }
  function compsOf(k) { return k === 'pca' ? ['PC1', 'PC2', 'PC3', 'PC4'] : k === 'contrast' ? ['contrast 1', 'contrast 2', 'contrast 3'] : ['t-SNE 1', 't-SNE 2', 't-SNE 3']; }
  var COLLAPSED = 1.5;                                    // the page's own mark on the effective rank, not a published threshold
  function low(rank) { return num(rank) && rank < COLLAPSED; }
  function collapsed(S) { return !!S.results.load && low(S.results.load.rankSim); }
  function noRank(S) { return S.results.load && !num(S.results.load.rankSim) ? ' The effective rank is ' + UNDEF + ': whether the embedding has collapsed is not known.' : ''; }
  function shownText(S, k) { var vs = S.viewState, E = S.results.load; if (!vs || !vs.axes) return ''; var ax = vs.axes.slice(0, vs.dim), names = compsOf(k), nm = ax.map(function (i) { return names[i]; });
    var who = nm.length === 1 ? nm[0] : nm.slice(0, -1).join(', ') + ' and ' + nm[nm.length - 1];
    if (k === 'tsne') { var key = ax.slice().sort().join(''); return E && E.trust && num(E.trust[key]) ? 'Shown (' + vs.dim + 'D): ' + who + ', trustworthiness ' + f(E.trust[key], 2) + '. ' : ''; }
    var h = spaceOf(S, k).held; if (!h || !ax.every(function (i) { return num(h[i]); })) return ''; var sh = ax.reduce(function (a, i) { return a + h[i]; }, 0); return 'Shown (' + vs.dim + 'D): ' + who + ' hold' + (nm.length === 1 ? 's ' : ' ') + pct(sh) + ' of the variance. '; }
  function fidelityText(S, k) { var E = S.results.load; k = kOf(S, k); var sp = spaceOf(S, k), lead = shownText(S, k);
    if (k === 'tsne') { var t = (E && E.trust) || {}; return lead + 't-SNE (perplexity ' + S.ran.load.params.perplexity + ') keeps neighbourhoods with trustworthiness ' + f(t['0'], 2) + ' on its first axis, ' + f(t['01'], 2) + ' on its first two, ' + f(t['012'], 2) + ' on all three (k = ' + S.ran.load.params.trust_k + ').' + (otherId(S) ? ' ' + nameOf(otherId(S)) + ' is not shown: t-SNE cannot place new windows.' : ''); }
    var h = sp.held; if (!h || !num(h[0]) || !num(h[1]) || !num(h[2])) return lead + 'The share of the variance on these axes is ' + UNDEF + '.'; return lead + 'The ' + (k === 'pca' ? 'principal' : 'contrast') + ' axes hold ' + pct(h[0]) + ', ' + pct(h[0] + h[1]) + ' and ' + pct(h[0] + h[1] + h[2]) + ' of the variance in 1, 2 and 3 dimensions (the first one, two, three axes).'; }
  // the verdict is the engine's: with the value, or asked for the page; it must be the one of this result
  function verdictOf(R) { var v = kit.data.verdict; if (R.discrepant === true || R.discrepant === false) return R.discrepant; return v && v.p === R[v.form] && v.alpha === R.alpha ? v.discrepant : null; }
  function flagLine(R) { var n = R.t.length; return R.kFlag + ' of ' + n + ' windows flagged (' + pct(R.kFlag / n) + '); ' + (R.size ? 'a calibrated check would flag ' + pct(R.size[0]) + ' to ' + pct(R.size[1]) + ' of them.' : 'the null is too small to say how many a calibrated check would flag.'); }
  function testVerdict(S, R) { var s = verdictOf(R) ? 'Discrepant: p = ' + pv(R.pOneGroup) + ' at the level ' + R.alpha + '; the recording as a whole sits away from the simulations. '
      : 'No discrepancy found: p = ' + pv(R.pOneGroup) + ' at the level ' + R.alpha + '; this is weak evidence that the recording is like the simulations. ';
    s += flagLine(R); if (collapsed(S)) s += ' The embedding has collapsed (effective rank ' + f(S.results.load.rankSim, 1) + '): a pass says even less.';
    return s + noRank(S); }
  function secondForm(R) { return 'Second form, its ' + (num(R.nSub) ? many(R.nSub, 'subregion') : 'subregions (their number is not defined)') + ' as groups: p = ' + pv(R.pSubregionGroups) + '. It takes the subregions for independent recordings; those of one culture are not, so it also rejects cultures that the simulator could have made. The verdict does not use it.'; }
  function flagsOf(S) { var T = S.results.test; return T ? full(T.flag) : null; }   // this recording's; null before the test, or without them
  function flagWord(S, j) { return flagOf(S, j) ? ', flagged' : S.results.test && !flagsOf(S) ? ', flag not known' : ''; }
  function flagOf(S, j) { var q = flagsOf(S); return !!(q && q[j]); }
  function chosen(S) { var p = pre(S.subject), ids = Object.keys(S.sel).filter(function (q) { return q.indexOf(p) === 0; }); if (ids.length === 1) return +ids[0].split('_')[1] - 1;
    var nn = S.results.nbrs.nn, best = 0; nn.forEach(function (q, j) { if (q[0][1] > nn[best][0][1]) best = j; }); return best; }
  // a recording's windows as points; q = {id, rows, win, flag, test}, g(j) the group of window j
  function points(S, q, g) { return q.rows.map(function (c, j) { var me = q.id === S.subject, w = me ? q.win[j] : {};
    return { c: c, g: g(j), id: wid(q.id, j), name: wname(q.id, q.win, j, q.rows.length) + (me ? flagWord(S, j) : q.flag && q.flag[j] ? ', flagged' : ''), t0: w.t0, t1: w.t1 }; }); }
  function own(S, k) { return { id: S.subject, rows: spaceOf(S, k).real, win: loaded(S).win, flag: flagsOf(S) }; }
  // the recordings on the map, in the project's order, and their points and groups by recording or by flag (colour only, GD9)
  function onMap(S, k) { var o = otherOf(S), out = [own(S, k)]; k = kOf(S, k); if (o && o[k]) out.push({ id: o.id, rows: o[k], win: null, flag: o.flag && o.flag.length === o[k].length ? o.flag : null });
    return out.sort(function (a, b) { return placeOf(a.id) - placeOf(b.id); }); }
  // the subregions of the recording that the path shows: the chosen one (the first at rest), or every one
  function subs(E) { var out = []; E.win.forEach(function (w) { if (out.indexOf(w.c) < 0) out.push(w.c); }); return out; }
  function pathSubs(S) { var E = loaded(S), a = E ? subs(E) : []; return S.view.sub === 'all' ? a : [a.indexOf(S.view.sub) >= 0 ? S.view.sub : a[0]]; }
  // the list of them; where the subregion chosen is not in this recording (discarded) the first one stands in for it, in the list as on the path
  function subOptions(S0) { var E = loaded(S0), a = E ? subs(E) : [], v = ((kit.state().views || {}).path || {}).sub, in0 = v === 'all' || a.indexOf(v) >= 0;
    return !E ? [] : [{ v: 'all', label: 'All' }].concat(a.map(function (c, i) { return { v: i || in0 ? c : v, label: sub(c) }; })); }
  function mapGroups(S, list, by) { var one = function (q) { return { name: nameOf(q.id), color: S.C.recording(q.id) }; }; if (by !== 'flag') return list.map(one);
    return flagGroups(S).concat(list.filter(function (q) { return !q.flag; }).map(function (q) { q = one(q); q.name += ', not tested'; return q; })); }
  function mapPoints(S, list, by) { var bare = by === 'flag' ? list.filter(function (q) { return !q.flag; }) : list, first = by === 'flag' ? 2 : 0, out = [];
    list.forEach(function (q) { out = out.concat(points(S, q, function (j) { return by === 'flag' && q.flag ? (q.flag[j] ? 1 : 0) : first + bare.indexOf(q); })); }); return out; }
  // colours by role (U10, the kit's S.C.role): simulations (the null, the reference, the nearest ones) in the
  // simulations' colour; the chosen recording drawn alone against simulations in 'chosen'; recordings shown together in
  // their identity colours (S.C.recording(id)); flagged items in 'flagged'
  function SIM(S) { return S.C.role.simulations; }
  function NEAR(S) { return S.C.role.simulations; }
  // why the other recording that was asked for is not on the map
  function otherWhy(S) { var id = otherId(S), q = asked('other'); if (!id || otherOf(S)) return ''; return ' ' + nameOf(id) + ' is not shown: ' + (q.problem ? q.problem.line : q.waiting ? 'its windows are being read' : 'its windows are missing') + '.'; }
  function hasRank(S) { var E = S.results.load; return num(E.rankReal) && !!full(E.evReal); }     // a recording of one window has no covariance
  function holds(w) { return num(w.varFrac) ? 'It holds ' + pct(w.varFrac) + ' of the variance. ' : 'The share of the variance it holds is ' + UNDEF + '. '; }
  // a field on the witness's own plane with the windows' places there
  function onPlane(S, key, w, field) { return { key: key.concat(S.subject, S.view.space).join(':'), comps: ['plane axis 1', 'plane axis 2'], held: null, pts: points(S, { id: S.subject, rows: w.real, win: loaded(S).win, flag: flagsOf(S) }, function () { return 0; }), groups: [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }], density: null, paths: [], field: field }; }
  function beyond(S) { var w = S.results.nullmap.sp[S.view.space], c = function (n) { return n === 1 ? '1 cell' : n + ' cells'; };
    return c(w.nNeg) + ' beyond the real-dense threshold, ' + c(w.nPos) + ' beyond the simulation-dense one, of ' + w.n * w.n + '. No verdict is read from them: the plane is fitted on this recording too, so recordings that the simulator could have made have marked cells more often than the level says.'; }
  function flagGroups(S) { return [{ name: 'windows not flagged', color: S.C.role.chosen }, { name: 'flagged windows', color: S.C.role.flagged }]; }
  // a field's scale and its clipped values, made once for each value (no drawing copies a grid)
  var kept = typeof WeakMap === 'function' ? new WeakMap() : null;
  function once(w, make) { var v = kept && kept.get(w); if (!v) { v = make(w); if (kept) kept.set(w, v); } return v; }
  function fieldEnd(w) { return once(w, function () { var m0 = 0, i; for (i = 0; i < w.v.length; i++) if (num(w.v[i])) m0 = Math.max(m0, Math.abs(w.v[i])); if (!(m0 > 0)) return { m: 1 };
    var e10 = Math.pow(10, Math.floor(Math.log10(m0)) - 1); return { m: Math.ceil(m0 / e10) * e10 }; }).m; } // the scale's ends rounded up to two significant digits
  function clipped(w) { return once(w, function () { var out = []; for (var i = 0; i < w.rel.length; i++) out.push(Math.max(-2, Math.min(2, w.rel[i]))); return out; }); }
  // the sentences that are true of the frame only stand on marked lines
  var SAY = { nbrsStatus: '', nbrsRead: '' };
  // @illustrative
  SAY = { nbrsStatus: 'Positions and parameters of the neighbours: illustrative. ', nbrsRead: '; the parameters shown here are illustrative' };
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
  var PLANE = 'The field and the windows are drawn on a plane of their own, fitted on half of the simulations it uses and this recording: a window\u2019s place here differs from its place on the map, and the plane can be the map\u2019s mirror image.';
  // the steps have run, on the example shown (the application has no example: `ex` is null there)
  function fresh(S, ids) { return ids.every(function (id) { var w = S.ran[id]; return id in S.results && !(w && w.ex && w.ex !== S.example); }); }
  // ---------------------------------------------------------------- the layout
  var L = {
    id: 'embeddings', name: 'Embeddings', section: 'embeddings', configPath: 'project/sbitool.json',
    topbar: { get subject() { return { name: 'Recording', default: (recs()[0] || {}).id, options: recs() }; },
      get items() { var m = kit.data.model; return !m || !num(m.member) ? [] : [{ text: 'conditional on the encoder of network ' + (m.member + 1) + (num(m.M) ? ' of ' + m.M : ''), title: 'The model file holds an ensemble of networks; every figure here uses the encoder of this one', tour: 'encoder' }]; } },
    get model() { var m = kit.data.model || { name: '', parameters: [] }; return { name: m.name, placeholder: m.placeholder, parameters: m.parameters }; },
    params: [
      { id: 'perplexity', name: 't-SNE perplexity', unit: '', kind: 'int', range: [10, 50], step: 10, stepOnly: true, options: [{ v: 10, label: '10' }, { v: 20, label: '20' }, { v: 30, label: '30' }, { v: 40, label: '40' }, { v: 50, label: '50' }], default: 30, explain: { plain: 'How many neighbours t-SNE tries to keep around each window when it bends the embedding into three axes: small values keep tight local groups, large values keep the broader layout. It changes only the t-SNE picture, never the test.', formal: 't-SNE sets for each point i a Gaussian width sigma_{i} such that the perplexity, 2 raised to the entropy H(P_{i}), of the conditional distribution P_{i} = (p_{j|i})_{j} equals this value, with p_{j|i} proportional to exp(-|z_{i} - z_{j}|^{2} / (2 sigma_{i}^{2})) and H the Shannon entropy in bits; z_{i} are the embeddings of the simulated windows and of this recording\u2019s.' }, key: 'embeddings.tsne.perplexity' },
      { id: 'trust_k', name: 'Trustworthiness neighbours', unit: '', kind: 'int', range: [2, 50], step: 1, options: [{ v: 5, label: '5' }, { v: 10, label: '10' }, { v: 20, label: '20' }], default: 10, explain: { plain: 'How many nearest neighbours are compared when the map reports how faithful t-SNE is: the score says whether windows that look close on the picture are also close in the full embedding.', formal: 'T(k) = 1 - 2 / (n k (2n - 3k - 1)) sum over i and over j in N_{k}(i) of max(0, r(i, j) - k), where n is the number of points, N_{k}(i) the k nearest neighbours of i on the map, and r(i, j) the rank of j among the neighbours of i in the full embedding; k is this value.' }, key: 'embeddings.tsne.trustworthiness_k' },
      { id: 'factors', name: 'Kernel bandwidths', unit: '\u00d7 median distance', kind: 'choice', options: [{ v: '0.25,0.5,1,2,4', label: '0.25 to 4' }, { v: '0.5,1,2', label: '0.5 to 2' }, { v: '1', label: '1' }], default: '0.25,0.5,1,2,4', explain: { plain: 'The widths of the kernels that compare the recording with the simulations, as multiples of the typical distance between two reference simulations: several widths at once catch both small and large differences.', formal: 'The kernel k(z, z\') = sum_{s} exp(-|z - z\'|^{2} / (2 sigma_{s}^{2})) with sigma_{s} = c_{s} m, where c_{s} are these factors and m is the median Euclidean distance between all pairs of the reference embeddings z^{ref}_{i}, i = 1 .. n_{ref}; the recording does not enter m.' }, key: 'embeddings.gate.factors' },
      { id: 'n_ref', name: 'Reference simulations', unit: '', kind: 'int', range: [50, 400], step: 1, options: [{ v: 100, label: '100' }, { v: 200, label: '200' }, { v: 400, label: '400' }], default: 400, explain: { plain: 'How many held-out simulated windows form the reference that the recording is compared with: more makes the test and the witness steadier.', formal: 'The reference set {z^{ref}_{i}}, i = 1 .. n_{ref}, is the first n_{ref} rows of the model file\u2019s reference embeddings, all of them when it holds fewer; it enters every MMD^{2} through the mean kernel (1/n_{ref}) sum_{i} k(z^{ref}_{i}, z) and sets the bandwidths. The witness estimates its simulated mean on at most n_{ref} rows of its own half (see Witness).' }, key: 'embeddings.gate.n_reference' },
      { id: 'n_null', name: 'Null size', unit: 'windows', kind: 'int', range: [50, 400], step: 1, options: [{ v: 100, label: '100' }, { v: 200, label: '200' }, { v: 400, label: '400' }], default: 400, explain: { plain: 'How many single simulated windows, never in the reference, give the null: how unlike the simulations a simulation can look. More null windows make p-values finer.', formal: 'The null values t_{b} = MMD^{2}({z_{b}}, {z^{ref}_{i}}) for B = n_{null} single windows z_{b} of the model file\u2019s null embeddings (all of them when it holds fewer), from networks disjoint from the reference\u2019s; a window\'s p-value is p_{j} = (#{b : t_{b} >= t_{j}} + 1) / (B + 1).' }, key: 'embeddings.gate.n_null' },
      { id: 'alpha', name: 'Test level', unit: '', kind: 'float', range: [0.001, 0.2], step: 0.001, options: [{ v: 0.01, label: '0.01' }, { v: 0.05, label: '0.05' }, { v: 0.1, label: '0.10' }], default: 0.05, explain: { plain: 'The test\'s level: a window is flagged when fewer than this share of simulated windows lie as far from the reference; the recording is discrepant when its typical window is.', formal: 'A window j is flagged when p_{j} < alpha; the recording when p = median_{j} p_{j} < alpha; a calibrated check flags a share of windows between the 2.5 % and 97.5 % quantiles of Beta(r, B + 1 - r), r = ceil(alpha (B + 1)) - 1, B the null size: shown beside the share flagged, without a verdict.' }, key: 'embeddings.gate.alpha' },
      { id: 'grid', name: 'Witness grid', unit: 'cells a side', kind: 'int', range: [12, 64], step: 1, options: [{ v: 24, label: '24' }, { v: 36, label: '36' }, { v: 48, label: '48' }], default: 36, explain: { plain: 'How finely the witness and the null-referenced map are computed on the plane: more cells give a smoother picture and take longer.', formal: 'The witness\u2019s plane is covered by an N x N grid of points y over the 0.5 % to 99.5 % quantile range of the points it was fitted on plus 6 % on each side, N this value; a window can lie outside it. The witness and the null map are evaluated at L(y), the lift of each point back into the embedding.' }, key: 'embeddings.witness.grid' },
      { id: 'B', name: 'Null draws of the map', unit: '', kind: 'int', range: [20, 400], step: 1, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }, { v: 200, label: '200' }, { v: 400, label: '400' }], default: 200, explain: { plain: 'How many times the witness is recomputed with a simulated window in place of the recording to learn how large it gets by chance; more draws make the map\'s thresholds steadier.', formal: 'For b = 1 .. B a single simulated window z_{b}, not among those that estimate the simulated mean, replaces the recording, giving g_{b}(y); the thresholds are t_{neg} = q_{level}(max_{y} -g_{b}(y)) and t_{pos} = q_{level}(max_{y} g_{b}(y)) over the B draws, B this value.' }, key: 'embeddings.witness.n_null_draws' },
      { id: 'level', name: 'Family-wise level', unit: '', kind: 'float', range: [0.8, 0.999], step: 0.001, options: [{ v: 0.9, label: '90 %' }, { v: 0.95, label: '95 %' }, { v: 0.99, label: '99 %' }], default: 0.95, explain: { plain: 'How sure the map must be before a region counts: at 95 %, a region beyond the lines would appear by chance in only one simulated draw out of twenty, anywhere on the plane.', formal: 'The family-wise level of the thresholds: t_{neg} and t_{pos} are the level-quantiles of the maxima over the grid of -g_{b} and g_{b}; a cell is beyond a threshold when obs(y) < -t_{neg} or obs(y) > t_{pos}.' }, key: 'embeddings.witness.level' },
      { id: 'k_nn', name: 'Neighbours', unit: '', kind: 'int', range: [1, 10], step: 1, options: [{ v: 3, label: '3' }, { v: 5, label: '5' }, { v: 10, label: '10' }], default: 5, explain: { plain: 'How many of the closest simulated windows are listed for the chosen window, with where their parameters lie in the prior\'s range.', formal: 'N_{k}(j) is the set of the k simulated embeddings z^{sim}_{i} with the smallest Euclidean distance |z^{real}_{j} - z^{sim}_{i}| in the full embedding, k this value; each listed parameter is shown as (theta - a) / (b - a) for its prior range [a, b].' }, key: 'embeddings.neighbours.k' }],
    steps: [ // what each returns: the form at the top
      { id: 'load', name: 'Embeddings and projections', short: 'Projections', needs: [], params: ['perplexity', 'trust_k'], route: 'both', ms: 1400 },
      { id: 'test', name: 'Discrepancy test', short: 'Discrepancy test', needs: ['load'], params: ['factors', 'n_ref', 'n_null', 'alpha'], route: 'both', ms: 1600 },
      { id: 'witness', name: 'Witness', short: 'Witness', needs: ['load'], params: ['factors', 'n_ref', 'grid'], route: 'both', ms: 1800 },
      { id: 'nullmap', name: 'Null-referenced map', short: 'Null map', needs: ['witness'], params: ['B', 'level'], route: 'both', ms: 1800 },
      { id: 'nbrs', name: 'Nearest simulations', short: 'Neighbours', needs: ['load'], params: ['k_nn'], route: 'both', ms: 900 }],
    // the two views (SPEC, wave V, block V4; the kit's README (16) to (18)): Settings is the kit's board, Results holds the panels
    views: { stages: [
      { id: 'load', name: 'Projections', steps: ['load'], check: 'space', next: 'cmp',
        intro: 'Passes the recording\u2019s windows through the trained encoder and draws them among the simulations, in one, two or three dimensions.' },
      { id: 'cmp', name: 'Comparison', steps: ['test', 'witness', 'nullmap', 'nbrs'], check: 'witness', next: null,
        intro: 'Compares the recording with the simulations the networks were trained on: tests whether its windows look like them, and shows where they differ and which simulations are nearest.' }] },
    // one view value, two places: the map's projection and colour in its "more" and in this card (kit.setView, S.views)
    cards: [{ id: 'mapview', title: 'Map', explain: { plain: 'The projection the map is drawn on, what it colours its windows by, and another recording to draw beside this one: the same choices as in the map\u2019s own view options. Where part of the recording was set aside in Processing, \u201cWindows\u201d says what is left; it is changed there.', formal: 'Projection: PCA (the right singular vectors of the centred matrix P - P_{bar} of the simulated rows and this recording\u2019s), the contrast axes (a_{1} = Delta / |Delta| with Delta = mean(z^{sim}) - mean(z^{real}), then the leading directions of P - P_{bar} orthogonal to a_{1}) or t-SNE with three components; another recording is projected on these axes, (z - P_{bar}) A^{T} with A the axes as rows, which t-SNE does not have; colour: the recording of each window, or whether the discrepancy test flagged it (p_{j} < alpha).' }, rows: function (S) { var t = aside(loaded(S)); return (t ? [{ name: 'Windows', text: t }] : []).concat([{ more: 'map.space' }, { more: 'map.by' }, { more: 'map.other' }]); } }],
    // the recording's windows as a list beside the map (the map's tool "list"): hovering a row lights its point, a click
    // selects the window (one selection with the map, the path and the navigator); above it, the chosen window's nearest
    // simulations (after the step "Nearest simulations") and a button that draws them on the map
    popovers: [{ id: 'near', title: 'Windows and their nearest simulations', width: 300, blocks: [
      { kind: 'text', text: function (S) { if (!hasNear(S) || !loaded(S)) return 'nearest simulations: not computed yet'; var N = S.results.nbrs, j = chosen(S);
          return wshort(loaded(S).win[j]) + ': simulations ' + N.nn[j].map(function (q) { return q[0] + 1; }).join(', ') + '; nearest ' + f(N.nn[j][0][1] / N.ref, 2) + ' \u00d7 the reference'; } },
      { kind: 'actions', buttons: [{ id: 'show', label: 'Show them on the map', do: function (kit) { kit.setView('map', 'nbrs', true); }, dis: function (S) { return !hasNear(S) || !!(S.views.map && S.views.map.nbrs); }, title: 'Draw the nearest simulations of the chosen window on the map' }] },
      { kind: 'list', rows: function (S) { var E = loaded(S), T = S.results.test; return !E ? [] : E.win.map(function (w, j) { var id = wid(S.subject, j);
          return { id: id, color: flagOf(S, j) ? S.C.role.flagged : flagWord(S, j) ? S.C.muted : S.C.role.chosen, name: sub(w.c) + ' window ' + (w.k + 1) + ', ' + f(w.t0, 1) + ' s', value: T && T.p ? 'p ' + pv(T.p[j]) : '', hoverId: id, selectIds: [id] }; }); } }] }],
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side-two', slots: { s1: 'test', s2: 'map', s3: 'path' } },
      { id: 'map-test', title: 'Map and test', arrangement: 'side-main', slots: { s1: 'test', s2: 'map' } },
      { id: 'space', title: 'The space', arrangement: 'side-main', slots: { s1: 'rank', s2: 'map' }, dims: { map: 3 } },
      { id: 'neighbours', title: 'Neighbours', min: 1, arrangement: 'side-main', slots: { s1: 'nbrs', s2: 'map' } },
      { id: 'witness', title: 'Witness', arrangement: 'two-columns', slots: { s1: 'witness', s2: 'nullmap' } }],
    time: { T: function (S0) { return lasts(S0); }, unit: 's', def: function (S0) { return [0, lasts(S0)]; }, get minLen() { return kit.data.windowS; }, play: true,
      // the largest distance over the subregions at each time
      activity: function (S) { var E = loaded(S), T = S.results.test, out = []; if (!E) return null; E.win.forEach(function (w, j) { var v = T && T.t ? T.t[j] : 1; out[w.k] = out[w.k] === undefined ? v : Math.max(out[w.k], v); }); return out; },
      kinds: { window: { color: function (C) { return C.accent2; } }, flagged: { color: function (C) { return C.flag; } } },
      marks: function (S) { var E = loaded(S); return !E ? [] : E.win.map(function (w, j) { return { id: wid(S.subject, j), t0: w.t0, t1: w.t1, kind: flagOf(S, j) ? 'flagged' : 'window', name: wname(S.subject, E.win, j) + flagWord(S, j) }; }); } },
    // the application takes from these only `why` and `fixes`, for the engine's problem of the same id ("<name>:<key>")
    problems: function (S, found) { var P = S.params, out = [], level5 = function (n) { var a = Math.ceil(5000 / (n + 1) - 1e-9) / 1000; return a <= 0.2 ? [{ label: 'Use a level of ' + a, patch: { alpha: a } }] : []; };
      function small(n) { return { id: 'Small null for the level:embeddings.gate.n_null', why: 'Advice: the run accepts it; the smallest p-value is 1 / (null size + 1).', fixes: (P.n_null < 400 && n === P.n_null && 401 * P.alpha >= 5 ? [{ label: 'Use a null of 400', patch: { n_null: 400 } }] : []).concat(level5(n)) }; }
      function few() { return { id: 'Few draws for the threshold:embeddings.witness.n_null_draws', why: 'Advice: the run accepts it; the threshold is noisy.', fixes: (P.B < 400 && 400 * (1 - P.level) >= 5 - 1e-9 ? [{ label: 'Use 400 draws', patch: { B: 400 } }] : []).concat([{ label: 'Use a level of ' + FM.level(Math.floor(1000 - 5000 / P.B + 1e-9) / 1000), patch: { level: Math.floor(1000 - 5000 / P.B + 1e-9) / 1000 } }].filter(function (q) { return q.patch.level >= 0.8; })) }; }
      // the engine's problems, the numbers of their lines beside them
      (found || []).forEach(function (q) { var v = q.values || {}, name = q.id.split(':')[0];
        if (name === 'Small null for the level') out.push(small(v.n_null));
        else if (name === 'Few draws for the threshold') out.push(few());
        else if (name === 'Perplexity too large' && num(v.points)) out.push({ id: q.id, why: 't-SNE compares each point with about that many others.', fixes: [50, 40, 30, 20, 10].filter(function (x) { return x < v.points; }).slice(0, 1).map(function (x) { return { label: 'Use ' + x, patch: { perplexity: x } }; }) });
        else if (name === 'Too many neighbours' && num(v.points)) out.push({ id: q.id, why: 'Its formula is not defined beyond half the points.', fixes: [Math.ceil(v.points / 2) - 1].filter(function (x) { return x >= 2; }).map(function (x) { return { label: 'Use ' + x, patch: { trust_k: x } }; }) }); });
      if (found) return out;
      if ((P.n_null + 1) * P.alpha < 5 - 1e-9) out.push(Object.assign({ severity: 'advice', name: 'Small null for the level', line: 'fewer than 5 null values beyond the level', cause: 'n_null',
        what: 'With a null of ' + P.n_null + ' simulated windows and a level of ' + P.alpha + ', about ' + f((P.n_null + 1) * P.alpha, 1) + ' null values lie beyond the level, so a window\u2019s p-value near the level is coarse.' }, small(P.n_null)));
      if (P.B * (1 - P.level) < 5 - 1e-9) out.push(Object.assign({ severity: 'advice', name: 'Few draws for the threshold', line: 'fewer than 5 draws beyond the family-wise level', cause: 'B',
        what: P.B + ' null draws at the ' + FM.level(P.level) + ' level leave ' + f(P.B * (1 - P.level), 1) + ' draws beyond the threshold, which is then set by very few maxima.' }, few()));
      return out; },
    panels: [
      // ------------------------------------------------------------ the map
      { id: 'map', title: 'Map', shape: 'free', feeds: ['load', 'test'], params: ['perplexity', 'trust_k'], dim: 2, selects: true,
        tools: [{ id: 'near', icon: 'neighbours', label: 'Windows and their nearest simulations', opens: 'near' }],
        count: function (S) { var n = Object.keys(S.sel).length; return n ? n + ' selected' : null; },
        more: [{ id: 'space', name: 'Projection', options: SPACES(true), default: 'pca' }, { id: 'by', name: 'Colour', options: [{ v: 'rec', label: 'Recording' }, { v: 'flag', label: 'Flagged', dis: function (S) { return !S.results.test; }, title: 'The flags come with the discrepancy test' }], default: 'rec' },
          { id: 'sim', name: 'Simulations', options: [{ v: true, label: 'Shown' }, { v: false, label: 'Hidden' }], default: true }, { id: 'nbrs', name: 'Nearest simulations', options: [{ v: false, label: 'Hidden' }, { v: true, label: 'Shown' }], default: false },
          { id: 'other', name: 'Another recording', list: true, default: '', options: function (S0) { return [{ v: '', label: 'None' }].concat(recs().filter(function (q) { return q.id !== S0.subject; }).map(function (q) { return { v: q.id, label: q.name, group: q.batch }; })); } }],
        legend: function (S) { var L = mapGroups(S, onMap(S, S.view.space), byOf(S)); if (S.view.sim) L.push({ name: f(loaded(S).nSim, 0) + ' simulations', color: SIM(S), form: 'band' }); if (S.view.nbrs && hasNear(S)) L.push({ name: 'nearest simulations', color: NEAR(S) }); return L; },
        status: function (S) { var k = S.view.space; if (!S.results.load) return null; if (collapsed(S)) return { kind: 'flag', reason: 'Flagged: the embedding has collapsed onto about one direction (effective rank ' + f(S.results.load.rankSim, 1) + ' of ' + f(S.results.load.d, 0) + '); every projection shows the same line and their agreement is no evidence. ' + fidelityText(S, k) + otherWhy(S) };
          return { kind: 'ok', reason: fidelityText(S, k) + noRank(S) + otherWhy(S) }; },
        view: function (S) { var k = kOf(S, S.view.space), E = loaded(S), sp = spaceOf(S, k), by = byOf(S), list = onMap(S, k), pts = mapPoints(S, list, by), groups = mapGroups(S, list, by), T = S.results.test, N = S.view.nbrs && hasNear(S) ? S.results.nbrs : null, o = otherOf(S), j = N ? chosen(S) : 0;
          if (N) { groups = groups.concat([{ name: 'nearest simulations', color: NEAR(S) }]); N.nn[j].forEach(function (q, i) { pts.push({ c: sp.sim[q[0]], g: groups.length - 1, id: 'n' + (i + 1), name: 'simulation ' + (q[0] + 1) + ', neighbour ' + (i + 1) + ' of ' + wname(S.subject, E.win, j) }); }); }
          return { key: ['map', S.subject, E.digest, k, by, N ? N.digest + ':' + j : '', T ? T.digest : '', o ? o.id + (o.flag ? 'f' : '') : ''].join(':'), comps: compsOf(k), held: full(sp.held), pts: pts, groups: groups, density: S.view.sim ? { c: sp.sim, name: 'simulations' } : null, paths: [] }; },
        info: { result: function (S) { var k = S.view.space; return (collapsed(S) ? 'The embedding has collapsed: every projection shows the same line, and their agreement is no evidence. ' : '') + fidelityText(S, k) + noRank(S) + otherWhy(S) + (loaded(S) ? asideNames(loaded(S)) : ''); },
          what: { plain: 'Every window of the recording passed through the trained encoder is a point; so is every held-out simulated window, drawn as a density. The picture is a projection of the embedding (a list of numbers for each window) onto one, two or three axes: PCA keeps the largest spread, the contrast axes put the difference between simulations and recordings on the first axis, t-SNE bends the space to keep neighbours together.',
            formal: 'P the matrix of the simulated rows z^{sim}_{i} and this recording\u2019s rows z^{real}_{j}, P_{bar} its mean; PCA: P - P_{bar} = U S V^{T}, the axes the rows of V, the share of axis k s_{k}^{2} / sum s^{2}; contrast: a_{1} = Delta / |Delta| with Delta = mean(z^{sim}) - mean(z^{real}), a_{2}, a_{3} the leading directions of P - P_{bar} with a_{1} projected out; t-SNE: a non-linear embedding with three components; trustworthiness T(k) = 1 - 2 / (n k (2n - 3k - 1)) sum over i and over j in N_{k}(i) of max(0, r(i, j) - k), r the rank in the embedding, n the number of rows of P; another recording\u2019s windows are placed on the linear axes, (z - P_{bar}) A^{T} with A the axes as rows, and do not change them.' },
          read: ['Good: the real windows lie inside the dense part of the simulated cloud, on every projection.', 'Displaced in bulk: the windows sit together away from the density; the contrast axes show it first, since their first axis is the difference of the means.', 'Outside the support: most windows are inside, a few lie where no simulation goes; on a linear projection they may still look inside (they can be off the shown axes): the test and t-SNE catch them.', 'Collapsed: every projection shows a line and holds nearly all of the variance in one axis; agreement between the maps then means nothing (the Effective rank panel says so).', 'What it cannot tell: closeness on a linear projection is a shadow (points far apart in the full embedding can overlap); on t-SNE, distances between groups and the sizes of groups mean nothing. The fidelity (status icon) says how much each view keeps.'],
          sources: [SRC.map, SRC.fid, SRC.guide], estimator: 'PCA and contrast axes by SVD of the simulations with this recording; t-SNE from scikit-learn (three components, perplexity from the parameters); trustworthiness at k neighbours.', code: 'sbitool/embeddings.py linear_axes, overlay (hpc/npe_misspec.py _project_2d); sklearn.manifold.TSNE, trustworthiness', keys: 'load: pca_sim, pca_real, contrast_sim, contrast_real, tsne_sim, tsne_real, held_pca, held_contrast, trust' } },
      // ------------------------------------------------------------ the discrepancy test
      { id: 'test', title: 'Discrepancy test', shape: 'free', step: 'test', params: ['factors', 'n_ref', 'n_null', 'alpha'],
        legend: function (S) { return [{ name: 'null, ' + S.results.test.nullT.length + ' simulated windows', color: SIM(S), form: 'band' }, { name: FM.level(1 - S.results.test.alpha) + ' of the null', color: S.C.muted, form: 'line' }, { name: 'this recording, median', color: S.C.role.chosen, form: 'line' }, { name: 'its windows', color: S.C.role.chosen }, { name: 'flagged windows', color: S.C.role.flagged }]; },
        status: function (S) { var R = S.results.test; return { kind: verdictOf(R) ? 'flag' : 'ok', reason: testVerdict(S, R) }; },
        draw: function (ctx, r, S, Dd) { var R = S.results.test, win = (loaded(S) || {}).win, nul = R.nullT, all = nul.concat(R.t), lo = Math.min.apply(null, all), hi = Math.max.apply(null, all), pad = (hi - lo) * 0.04, nb = 30, edges = [], counts = [], i;
          lo -= pad; hi += pad; for (i = 0; i <= nb; i++) edges.push(lo + (hi - lo) * i / nb); for (i = 0; i < nb; i++) counts.push(0);
          nul.forEach(function (v) { counts[Math.min(nb - 1, Math.floor((v - lo) / (hi - lo) * nb))]++; });
          var hits = Dd.hist(ctx, r, S, { counts: counts, edges: edges, color: SIM(S), x: { name: 'squared MMD, one window', unit: '' }, y: { name: 'count', unit: '' } });
          var p = Dd.plot(r), sx = function (v) { return p.x + (v - lo) / (hi - lo) * p.w; };
          ctx.save(); ctx.lineWidth = 1.3; ctx.strokeStyle = S.C.muted; ctx.beginPath(); ctx.moveTo(sx(R.crit), p.y); ctx.lineTo(sx(R.crit), p.y + p.h); ctx.stroke();
          ctx.strokeStyle = S.C.role.chosen; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(sx(R.T), p.y); ctx.lineTo(sx(R.T), p.y + p.h); ctx.stroke();
          R.t.forEach(function (v, j) { var x = Math.round(sx(v)) + 0.5; ctx.strokeStyle = R.flag[j] ? Dd.flagged(S) : S.C.role.chosen; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(x, p.y); ctx.lineTo(x, p.y + 9); ctx.stroke();
            hits.push({ x0: x - 2, x1: x + 2, y0: p.y, y1: p.y + 10, id: wid(S.subject, j), text: wname(S.subject, win, j, R.t.length) + ': ' + f(v, 3) + ', p ' + pv(R.p[j]) + (R.flag[j] ? ', flagged' : '') }); });
          ctx.restore(); hits.push({ x0: sx(R.T) - 3, x1: sx(R.T) + 3, y0: p.y, y1: p.y + p.h, id: 'T', text: 'this recording (median of its windows): ' + f(R.T, 3) + ', p ' + pv(R.pOneGroup) });
          return hits; },
        info: { result: function (S) { var o = otherOf(S), v = o && o.verdict, out = [testVerdict(S, S.results.test) + (v ? ' ' + nameOf(o.id) + ': ' + (v.discrepant ? 'discrepant' : 'no discrepancy found') + ', p = ' + pv(v.p) + '.' : '')]; if (S.layer >= 2) out.push(secondForm(S.results.test)); return out; },
          what: { plain: 'Each window of the recording is compared with the reference simulations by a kernel distance (how unlike the simulations it is); the same distance computed for simulated windows that the networks never saw gives the null: how unlike the simulations a simulation can look. A window is flagged when few simulated windows are as far; the recording is discrepant when its typical window is. How many windows are flagged is shown beside how many a calibrated check would flag, without a verdict: windows of one culture are not independent.',
            formal: 't_{j} = MMD^{2}({z^{real}_{j}}, {z^{ref}_{i}}) with the kernel k(z, z\u2032) = sum_{s} exp(-|z - z\u2032|^{2} / (2 sigma_{s}^{2})), sigma_{s} = c_{s} m with m the median distance between all pairs of the reference embeddings z^{ref}_{i}; the null t_{b}, b = 1 .. B, the same for single simulated windows of networks disjoint from the reference\u2019s; p_{j} = (#{t_{b} >= t_{j}} + 1) / (B + 1); flagged when p_{j} < alpha; the recording as one group: T = median_{j} t_{j}, p = median_{j} p_{j}, discrepant when p < alpha; the share a calibrated check flags: the central 95 % interval of Beta(r, B + 1 - r), r = ceil(alpha (B + 1)) - 1.' },
          read: ['Good: the recording\u2019s line inside the null, p well above the level, and a share of flagged windows near what a calibrated check would flag.', 'A pass is weak evidence: the verdict reads the typical window, and a displacement smaller than the spread between windows can pass.', 'Displaced in bulk: the line beyond the null\u2019s ' + '95 % mark, p below the level, most of its windows flagged.', 'Many windows flagged although the recording passes: some stretches may lie where no simulation goes; the Path in time shows where they are. The count alone is no verdict.', 'Collapsed embedding: a pass is weak evidence, because the test sees only the directions the encoder kept.', 'What it cannot tell: in which direction the recording differs (the witness does), nor whether the posterior is wrong; a failed test says the simulator does not produce windows like these.'],
          sources: [SRC.test, SRC.gate, SRC.guide], estimator: 'biased squared MMD with a sum of Gaussian kernels; a null of single simulated windows from a pool disjoint from the reference; medians over the windows; the second form draws one window of each subregion and compares it with as many simulated windows (500 null draws, 20 choices, the median p).', get code() { return 'sbitool/embeddings.py discrepancy, group_test, verdict (hpc/npe_misspec.py mmd2_multiscale, bandwidth_grid, _pvalue; hpc/pipeline/evaluation/ev_gate.py member_statistic; ev_rec_metrics.py gate_size)'; }, keys: 'test: t, p, flag, t_null, T, crit, p_one, p_group, k_flag, size_lo, size_hi, n_reference_used, n_null_used' } },
      // ------------------------------------------------------------ the effective rank
      { id: 'rank', title: 'Effective rank', shape: 'free', step: 'load',
        legend: function (S) { return [{ name: f(S.results.load.nSim, 0) + ' simulations', color: SIM(S), form: 'line' }].concat(hasRank(S) ? [{ name: nameOf(S.subject) + ', ' + f(S.results.load.n, 0) + ' windows', color: S.C.role.chosen, form: 'line' }] : [], [{ name: 'isotropic', color: S.C.muted, form: 'line' }]); },
        status: function (S) { var E = S.results.load; return low(E.rankSim) ? { kind: 'flag', reason: 'Flagged: collapsed; the simulations\u2019 embedding uses about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions.' } : { kind: 'ok', reason: 'Not collapsed: about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions.' }; },
        draw: function (ctx, r, S, Dd) { var E = S.results.load, p = Dd.plot(r), n = E.d, A = Dd.axes(ctx, p, { x: { lo: 1, hi: n, name: 'number of directions', unit: '' }, y: { lo: 0, hi: 1, name: 'cumulative share of variance', unit: '' } }, S), hits = [];
          function cum(a) { var s = 0; return a.map(function (v) { s += v; return s; }); }
          ctx.save(); ctx.lineWidth = 1; ctx.strokeStyle = S.C.muted; ctx.beginPath(); ctx.moveTo(A.sx(1), A.sy(1 / n)); ctx.lineTo(A.sx(n), A.sy(1)); ctx.stroke();
          [[cum(E.evSim), SIM(S), 'simulations'], [cum(hasRank(S) ? E.evReal : []), S.C.role.chosen, nameOf(S.subject)]].forEach(function (q) { ctx.strokeStyle = q[1]; ctx.lineWidth = 1.7; ctx.beginPath(); q[0].forEach(function (v, i) { if (i) ctx.lineTo(A.sx(i + 1), A.sy(v)); else ctx.moveTo(A.sx(1), A.sy(v)); }); ctx.stroke();
            q[0].forEach(function (v, i) { hits.push({ x0: A.sx(i + 1) - 3, x1: A.sx(i + 1) + 3, y0: A.sy(v) - 4, y1: A.sy(v) + 4, id: q[2] + i, text: q[2] + ': ' + (i + 1) + ' directions hold ' + pct(v) }); }); });
          ctx.restore(); return hits; },
        info: { result: function (S) { var E = S.results.load; return (low(E.rankSim) ? 'Collapsed: the simulations\u2019 embedding uses about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions, so every map and every test sees one direction.' : 'Not collapsed: the simulations use about ' + f(E.rankSim, 1) + ' of ' + E.d + ' directions') + '; ' + nameOf(S.subject) + (hasRank(S) ? '\u2019s windows about ' + f(E.rankReal, 1) + '.' : ' has no curve: ' + (E.n === 1 ? 'one window has no covariance.' : 'its own spectrum is missing from the result.')); },
          what: { plain: 'How many independent directions the embedding really uses: the curve adds up the variance direction by direction. A curve that reaches the top at once means everything lies on one line.', formal: 'lambda_{1} >= ... >= lambda_{d} the eigenvalues of the covariance of the embeddings, d their dimension; the curve sum_{k <= m} lambda_{k} / sum lambda; the effective rank r_{eff} = (sum lambda_{k})^{2} / sum lambda_{k}^{2}, 1 for a line, d for an isotropic cloud.' },
          read: ['Good: the simulations\u2019 curve rises over several directions (an effective rank well above 1).', 'Collapsed: the curve jumps to nearly 1 at the first direction; then a passed test is weak evidence and all maps agree for no reason.', 'One recording\u2019s windows come from one culture: a lower rank for them than for the simulations is expected.', 'The flag below an effective rank of 1.5 is this page\u2019s own mark, not a published threshold: with two directions, 1.5 means that one of them holds about 79 % of the variance.', 'What it cannot tell: whether the directions kept are the ones that carry the parameters.'],
          sources: [SRC.rank, SRC.rankdoc], estimator: 'eigenvalues of the sample covariance (n - 1); the participation ratio.', code: 'hpc/joint/stage3/joint_diagnostics.py effective_rank', keys: 'load: share_sim, share_real, rank_sim, rank_real, d' } },
      // ------------------------------------------------------------ the path in time
      { id: 'path', title: 'Path in time', shape: 'wide', feeds: ['load', 'test'], dim: 2, nav: 'full', selects: true,
        count: function (S) { var p = pre(S.subject), n = Object.keys(S.sel).filter(function (q) { return q.indexOf(p) === 0; }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'space', name: 'Projection', options: SPACES(true), default: 'pca' }, { id: 'sub', name: 'Subregion', list: true, default: 0, options: subOptions }],
        legend: function (S) { return flagGroups(S).concat(pathSubs(S).map(function (c) { return { name: sub(c), color: S.C.subregion(c + 1), form: 'line' }; })); },
        view: function (S) { var k = kOf(S, S.view.space), E = loaded(S), sp = spaceOf(S, k), T = S.results.test, shown = pathSubs(S), pts = points(S, own(S, k), function (j) { return flagOf(S, j) ? 1 : 0; }).filter(function (q, j) { return shown.indexOf(E.win[j].c) >= 0; });
          return { key: ['path', S.subject, E.digest, k, T ? T.digest : '', shown.join()].join(':'), comps: compsOf(k), held: full(sp.held), pts: pts, groups: flagGroups(S), density: null, tail: 3 * (kit.data.windowS || 0),
            paths: shown.map(function (c) { var js = E.win.filter(function (w) { return w.c === c; }).sort(function (a, b) { return a.k - b.k; }); return { c: js.map(function (w) { return sp.real[w.w]; }), t: js.map(function (w) { return (w.t0 + w.t1) / 2; }), name: sub(c), color: S.C.subregion(c + 1), marker: js.length > 1 }; }) }; },
        info: { result: function (S) { var R0 = loaded(S), fl = []; for (var j = 0; j < R0.win.length; j++) if (flagOf(S, j)) fl.push(j); return nameOf(S.subject) + ': ' + many(R0.win.length, 'window') + ' in ' + many(subs(R0).length, 'subregion') + ' over ' + f(R0.T, 1) + ' s; ' + (S.results.test ? (fl.length ? 'flagged windows, by subregion: ' + runs(R0.win, fl) + '.' : 'no window flagged.') : 'the flags come with the discrepancy test.') + asideNames(R0); },
          what: { plain: 'The windows of one subregion joined in their order in time, on the same projections as the map; \u201cSubregion\u201d in the view options chooses it, or all of them, one line each. The strip under it is the whole recording, its height the largest distance from the simulations over the subregions at each time, with the flagged windows marked. Choosing a stretch there highlights those windows here and on the map; selecting windows here marks their times on the strip.', formal: 'For subregion c and its windows k = 1 .. K with centres (k - 1/2) W dt (W bins of dt seconds a window), the path joins y_{ck} in the projection; the strip shows max_{c} t_{ck}, t_{ck} the test\u2019s MMD^{2} of that window.' },
          read: ['Good: the path wanders inside the cloud without a lasting excursion.', 'Drift: the path moves steadily in one direction over the recording; the recording\u2019s state changes during it.', 'A stretch of consecutive flagged windows that leaves and returns: something happened there that the simulations do not produce; the rest of the subregion fits.', 'What it cannot tell: why the windows move; the posterior of each window does.'],
          sources: [SRC.own, { tag: 'docs', text: 'Replicate consistency in the project\u2019s pipeline documents (the deck pack, sec. D).' }], estimator: 'the windows\u2019 coordinates on the chosen projection, in time order.', code: 'sbitool/embeddings.py, step load', keys: 'load: pca_real, contrast_real, tsne_real, subregion, window_idx, t_start_s; test: t, flag' } },
      // ------------------------------------------------------------ nearest simulations
      { id: 'nbrs', title: 'Nearest simulations', shape: 'free', step: 'nbrs', params: ['k_nn'], min: 1,
        count: function (S) { return hasNear(S) && loaded(S) ? wshort(loaded(S).win[chosen(S)]) : null; },
        legend: function (S) { return (thetaOf(S) && pars().length ? [{ name: 'neighbours\u2019 range', color: NEAR(S), form: 'line' }, { name: 'their median', color: NEAR(S) }] : [{ name: 'nearest simulations', color: NEAR(S) }]).concat([{ name: 'simulations\u2019 own nearest distance', color: S.C.muted, form: 'line' }]); },
        status: function (S) { return { kind: 'ok', reason: SAY.nbrsStatus + noTheta(S) + 'Their traces are not available yet: they need the simulated bank\u2019s windows, which the model file does not hold.' }; },
        draw: function (ctx, r, S, Dd) { var N = S.results.nbrs, j = chosen(S), nn = N.nn[j], th = thetaOf(S), top = { x: r.x, y: r.y, w: r.w, h: 86 }, bot = { x: r.x, y: r.y + 96, w: r.w, h: r.h - 96 }, hits = [];
          var dmax = Math.max(N.ref, nn[nn.length - 1][1]) * 1.15, p = Dd.plot(top, { top: 14, bottom: 34 }), A = Dd.axes(ctx, p, { x: { lo: 0, hi: dmax, name: 'distance in the embedding', unit: '' }, y: null }, S);
          ctx.save(); ctx.strokeStyle = S.C.muted; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.moveTo(A.sx(N.ref), p.y); ctx.lineTo(A.sx(N.ref), p.y + p.h); ctx.stroke();
          ctx.fillStyle = NEAR(S); nn.forEach(function (q, i) { var x = A.sx(q[1]), y = p.y + p.h / 2; ctx.beginPath(); ctx.arc(x, y, 3.4, 0, 6.2832); ctx.fill(); hits.push({ x0: x - 4, x1: x + 4, y0: y - 5, y1: y + 5, id: 'n' + (i + 1), text: 'simulation ' + (q[0] + 1) + ': distance ' + f(q[1], 3) }); });
          ctx.restore();
          if (!th || !pars().length) return hits;
          var rows = pars().map(function (pm, k) { var v = th.map(function (q) { return q[k]; }).sort(function (a, b) { return a - b; }); return { name: S.pname(k), lo: v[0], mid: v[Math.floor(v.length / 2)], hi: v[v.length - 1], color: NEAR(S), id: 'p' + k }; });
          return hits.concat(Dd.intervals(ctx, bot, S, { rows: rows, x: { lo: 0, hi: 1, name: 'position in the prior\u2019s range', unit: '' } })); },
        info: { result: function (S) { var N = S.results.nbrs, j = chosen(S), q = N.nn[j][0][1] / N.ref; return wname(S.subject, (loaded(S) || {}).win, j, N.nn.length) + ': its nearest simulation is ' + f(q, 1) + ' times the simulations\u2019 own nearest distance' + (q > 2 ? ': nothing simulated looks like this window.' : q > 1.4 ? ': near the edge of what was simulated.' : ': the encoder has seen windows like it.') + (noTheta(S) ? ' ' + noTheta(S).trim() : ''); },
          what: { plain: 'For one window (the one selected, else the one farthest from every simulation), the simulated windows the encoder places nearest to it, how near they are compared with how near simulations are to each other, and where their parameters lie in the prior\u2019s range.', formal: 'N_{k}(j) the k simulations with the smallest |z^{real}_{j} - z^{sim}_{i}| in the full embedding; the reference median_{i} min_{i\u2032 != i} |z^{sim}_{i} - z^{sim}_{i\u2032}|; each parameter as (theta - lower bound) / (upper bound - lower bound).' },
          read: ['Near and agreeing: the neighbours are as close as simulations are to each other and their parameters cluster; the encoder knows windows like this one.', 'Far: the nearest simulation is several times the reference distance; no simulated window resembles it.', 'Near but scattered parameters: the encoder does not separate those parameters for windows like this; it cannot tell them apart.', 'What it cannot tell: the neighbours\u2019 traces, which are not available yet' + SAY.nbrsRead + '.'],
          sources: [SRC.own], estimator: 'Euclidean nearest neighbours in the full embedding.', code: 'sbitool/embeddings.py, step nbrs, neighbour_parameters (sklearn.neighbors.NearestNeighbors)', keys: 'nbrs: index, distance, ref' } },
      // ------------------------------------------------------------ the witness
      { id: 'witness', title: 'Witness', shape: 'free', step: 'witness', params: ['factors', 'n_ref', 'grid'], dim: 2, dims: [1, 2], selects: true,
        more: [{ id: 'space', name: 'Projection', options: SPACES(false), default: 'pca' }],
        legend: function (S) { return [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }]; },
        status: function (S) { var w = S.results.witness.sp[S.view.space], k = w.scope.filter(function (x) { return x <= 1; }).length;
          return { kind: w.faithful ? 'ok' : 'flag', reason: (w.faithful ? 'This plane may be read: slice fidelity ' + f(w.rho, 2) + ' (at least 0.9), and it resolves the data at ' + k + ' of ' + w.scope.length + ' bandwidths.' : 'Flagged: do not read this plane alone; slice fidelity ' + f(w.rho, 2) + (num(w.rho) && w.rho < 0.9 ? ' is below 0.9' : '') + (k ? '' : ' and no bandwidth resolves the data') + '.') + ' ' + holds(w) + PLANE }; },
        view: function (S) { var Wt = S.results.witness, w = Wt.sp[S.view.space], m = fieldEnd(w);
          return onPlane(S, ['witness', Wt.digest], w, { comps: [0, 1], x0: w.x0, x1: w.x1, y0: w.y0, y1: w.y1, nx: w.n, ny: w.n, v: w.v, ramp: 'div', lo: -m, hi: m, center: 0, name: 'witness g', unit: '', label: 'witness g' }); },
        info: { result: function (S) { var w = S.results.witness.sp[S.view.space]; return (w.faithful ? 'The plane may be read' : 'The plane should not be read alone') + ': slice fidelity ' + f(w.rho, 2) + '; the bandwidths ' + S.ran.witness.params.factors.replace(/,/g, ', ') + ' times the median distance between the reference simulations. ' + holds(w) + PLANE; },
          what: { plain: 'Where on the plane simulations crowd and the recording does not (one colour), and where the recording lies and simulations do not (the other colour). The plane is lifted back into the full embedding, so the field is a slice through the cloud, not a shadow of it. The windows are drawn where they fall on this plane, which is not the map\u2019s; a few can lie outside the field.', formal: 'The model file\u2019s simulated embeddings other than the test\u2019s reference are split at random into two halves: at most n_{ref} rows z^{fit}_{i}, i = 1 .. n_{fit}, of the first estimate the simulated mean, the second half and the recording are the rows P_{i} the plane is fitted on (PCA or contrast, B its two axes as rows, P_{bar} their mean, y_{i} = (P_{i} - P_{bar}) B^{T}; the axes\u2019 signs are not fixed). g(z) = (1/n_{fit}) sum_{i} k(z^{fit}_{i}, z) - (1/n) sum_{j} k(z^{real}_{j}, z), k = sum_{s} exp(-|z - z\u2032|^{2} / (2 sigma_{s}^{2})) with the test\u2019s sigma_{s}; evaluated at L(y) = P_{bar} + y B, put back on the unit sphere where the embeddings lie on it, over the 0.5 % to 99.5 % quantile range of the y_{i} plus 6 % on each side; slice fidelity rho = corr_{i}(g(L(y_{i})), g(P_{i})); faithful iff rho >= 0.9 and median_{i} |P_{i} - (P_{bar} + y_{i} B)| / sigma_{s} <= 1 for some s.' },
          read: ['Good: no strong real-dense region; the windows sit where the field is near zero or simulation-dense.', 'Displaced in bulk: a large real-dense region around the windows, with the simulation-dense region on the other side.', 'A small real-dense spot around a few windows: a stretch of the recording where simulations are rare; it may be missing from the plane when those windows lie off it.', 'What it cannot tell: whether a region matters statistically (the null-referenced map says), nor anything when the slice fidelity is low (the status icon).'],
          sources: [SRC.guide, SRC.gate, SRC.gretton], estimator: 'the unnormalised witness of the summed Gaussian kernel, field "lift"; the slice fidelity and the off-plane residual per bandwidth.', code: 'hpc/npe_misspec.py witness_function, witness_heatmaps; hpc/witness_run.py (the verdict rule)', keys: 'witness.sp[k].g, rho, scope, faithful, ext; witness_<space>_<method>.npz' } },
      // ------------------------------------------------------------ the null-referenced map
      { id: 'nullmap', title: 'Null-referenced map', shape: 'free', step: 'nullmap', reads: ['witness'], params: ['B', 'level'], dim: 2, dims: [1, 2], selects: true,
        more: [{ id: 'space', name: 'Projection', options: SPACES(false), default: 'pca' }],
        legend: function (S) { return [{ name: nameOf(S.subject) + ' windows', color: S.C.role.chosen }]; },
        status: function (S) { return { kind: 'ok', reason: beyond(S) + ' ' + PLANE }; },
        view: function (S) { var Nm = S.results.nullmap, k = S.view.space, w = Nm.sp[k];
          return onPlane(S, ['nullmap', Nm.digest], S.results.witness.sp[k], { comps: [0, 1], x0: w.x0, x1: w.x1, y0: w.y0, y1: w.y1, nx: w.n, ny: w.n, v: clipped(w), ramp: 'div', lo: -2, hi: 2, center: 0, name: 'observed / threshold', unit: '', label: 'obs. / ' + FM.level(S.ran.nullmap.params.level) + ' threshold', contours: [-1, 1] }); },
        info: { result: function (S) { return beyond(S) + ' ' + PLANE; },
          what: { plain: 'The witness measured against what simulations alone produce: the same field, on the Witness\u2019s plane, is computed many times with a simulated window in place of the recording, and the largest values over the whole plane set a threshold. The two lines mark \u00b11: inside them, what simulations alone produce; beyond them, beyond that threshold.', formal: 'obs(y) = median over 8 picks of g (see Witness) with one window of the recording, drawn at random, in place of all; g_{b}(y) the same with one simulated window that is not among the z^{fit}_{i}, b = 1 .. B; t_{neg} = q_{level}(max_{y} -g_{b}(y)), t_{pos} = q_{level}(max_{y} g_{b}(y)); drawn: obs / t_{neg} where obs < 0, obs / t_{pos} elsewhere, so |value| > 1 is beyond the family-wise threshold; the drawn values stop at \u00b12.' },
          read: ['Good: no region crosses the lines at \u00b11: nothing beyond what the simulator\u2019s own sampling produces on this plane.', 'Real-dense beyond the threshold: a region the recording occupies and simulations seldom reach. Read it with the Discrepancy test: marked cells alone are no verdict, because the plane is fitted on the recording too.', 'Simulation-dense beyond the threshold: simulations crowd where the recording is absent; with tens of windows this can be sampling.', 'What it cannot tell: anything off this plane; the threshold controls the error over the whole plane, not per cell.'],
          sources: [SRC.guide, SRC.gate], estimator: 'witness_null_map with the open recording as one group: B null draws of one simulated window each, 8 window picks, the maximum statistic over the grid for the family-wise thresholds.', code: 'hpc/npe_misspec.py witness_null_map', keys: 'nullmap: <space>_rel, <space>_x, <space>_y, t_neg, t_pos, n_neg, n_pos; witness: <space>_real' } }],
    tourDo: {
      runLoad: function (k, c) { c._runStage('load'); }, runCmp: function (k, c) { c._runStage('cmp'); } },
    tourOk: { loaded: function (S) { return fresh(S, ['load']); }, compared: function (S) { return fresh(S, ['test', 'witness', 'nullmap', 'nbrs']); }, selected: function (S) { return Object.keys(S.sel).length > 0; } }
  };
  // ---------------------------------------------------------------- Settings: what the kit's board reads of a step and a parameter
  // (README (17)): an icon (a line path on 20 x 20), one sentence, the values in few words, a short name
  var BOARD = {
    load: { icon: 'M3.5 3v13.5H17 M7.6 11.6a1.1 1.1 0 1 0 .01 0z M10.4 7.6a1.1 1.1 0 1 0 .01 0z M13.4 9.6a1.1 1.1 0 1 0 .01 0z M14.6 4.4a1.1 1.1 0 1 0 .01 0z', about: 'Encodes the windows and places them among the simulations.',
      brief: function (P) { return [{ t: 'perplexity ' + P.perplexity, ids: ['perplexity'] }, { t: P.trust_k + ' neighbours', ids: ['trust_k'] }]; } },
    test: { icon: 'M2.5 15.5c3.6 0 3.4-10.5 6-10.5s2.4 10.5 6 10.5h3 M14 4v11.5', about: 'Tests whether each window is as near the reference simulations as a new simulation is.',
      brief: function (P) { return [{ t: 'level ' + P.alpha, ids: ['alpha'] }, { t: P.n_null + ' null', ids: ['n_null'] }, { t: P.n_ref + ' reference', ids: ['n_ref'] }]; } },
    witness: { icon: 'M7.4 5a5 5 0 1 0 .01 0z M12.6 5a5 5 0 1 0 .01 0z', about: 'Shows where simulations crowd and the recording does not, and the reverse.',
      brief: function (P) { return [{ t: P.grid + ' \u00d7 ' + P.grid + ' cells', ids: ['grid'] }]; } },
    nullmap: { icon: 'M3 3h14v14H3z M10 5.8a4.2 4.2 0 1 0 .01 0z M10 8.5a1.5 1.5 0 1 0 .01 0z', about: 'Measures the witness against what simulations alone produce.',
      brief: function (P) { return [{ t: P.B + ' draws', ids: ['B'] }, { t: FM.level(P.level), ids: ['level'] }]; } },
    nbrs: { icon: 'M10 8.2a1.8 1.8 0 1 0 .01 0z M8.7 8.8L5.8 6 M11.4 8.8l3-3.2 M10.3 11.8l.9 3 M4.8 3.9a1.1 1.1 0 1 0 .01 0z M15.4 3.5a1.1 1.1 0 1 0 .01 0z M11.6 14.9a1.1 1.1 0 1 0 .01 0z', about: 'Finds the simulations closest to each window.',
      brief: function (P) { return [{ t: P.k_nn + ' per window', ids: ['k_nn'] }]; } } };
  var SHORT = { perplexity: 'Perplexity', trust_k: 'Trust neighbours', factors: 'Bandwidths', n_ref: 'Reference', n_null: 'Null size', alpha: 'Test level', grid: 'Grid', B: 'Null draws', level: 'Family-wise level', k_nn: 'Neighbours' };
  L.steps.forEach(function (s) { Object.assign(s, BOARD[s.id]); });
  L.params.forEach(function (q) { q.short = SHORT[q.id]; });
  // ---------------------------------------------------------------- a missing value: an empty panel with its reason
  // there: a list counts when it holds a number; whole: a list whose every entry, at every depth, is there
  function there(v) { if (v == null) return false; if (typeof v !== 'object') return typeof v !== 'number' || isFinite(v); if (v.length === undefined) return true;
    for (var i = 0; i < v.length; i++) if (there(v[i])) return true; return false; }
  function whole(v) { if (v == null) return false; if (typeof v !== 'object') return there(v); if (!v.length) return false; for (var i = 0; i < v.length; i++) if (!whole(v[i])) return false; return true; }
  var wholeOf = typeof WeakMap === 'function' ? new WeakMap() : null;     // `whole` of a list, looked at once
  function full(v) { if (!v || typeof v !== 'object' || !wholeOf) return whole(v) ? v : null; if (!wholeOf.has(v)) wholeOf.set(v, whole(v)); return wholeOf.get(v) ? v : null; }
  function lasts(S0) { var E = loaded(S0); return E && num(E.T) ? E.T : num(kit.data.duration) ? kit.data.duration : 0; }     // the recording's length (s)
  function hasNear(S) { var N = S.results.nbrs; return !!(N && full(N.nn)); }
  // the chosen window's neighbours' parameters: with the value, or asked for the page
  function thetaOf(S) { var N = S.results.nbrs, th = N.theta || (asked('theta').waiting ? null : kit.data.theta), j = chosen(S); th = th && th.length === N.nn.length ? th[j] : null; return full(th) && th.length === N.nn[j].length ? th : null; }
  function noTheta(S) { return thetaOf(S) && pars().length ? '' : asked('theta').waiting ? 'The neighbours\u2019 parameters are being read. ' : asked('theta').problem ? 'No parameters: ' + asked('theta').problem.line + '. ' : 'The neighbours\u2019 parameters are missing: they need the model\u2019s evaluation (Network diagnostics, Load results); only the distances are shown. '; }
  var LOAD_FIRST = 'Nothing to draw yet: run \u201cEmbeddings and projections\u201d.';
  function box(w) { return [w.x0, w.x1, w.y0, w.y1, w.n].every(num) && w.x1 > w.x0 && w.y1 > w.y0 ? 1 : null; }
  function grid(v, w) { return v && v.length === w.n * w.n && there(v) ? 1 : null; }
  // the recording's own points on a space, what every view needs
  function rows(S, k) { var E = loaded(S), sp = spaceOf(S, k); if (!E) return [['the recording\u2019s windows', null]];
    return [['the windows\u2019 times', E.win.every(function (w) { return num(w.t0) && num(w.t1); }) ? 1 : null], ['their subregions', E.win.every(function (w) { return num(w.c) && num(w.k); }) ? 1 : null], ['the windows on this projection', sp.real && sp.real.length === E.win.length ? full(sp.real) : null]]; }
  function flags(S) { return S.results.test ? [['the windows\u2019 flags', full(flagsOf(S))]] : []; }
  // what each panel cannot be drawn without: [[what it is, the value]]
  var WANTS = {
    map: function (S) { var W = rows(S, S.view.space), N = S.view.nbrs && S.results.nbrs; if (!loaded(S)) return W; if (S.view.sim || N) W.push(['the simulations on this projection', full(spaceOf(S, S.view.space).sim)]); if (N) W.push(['the nearest simulations', full(N.nn)]);
      return byOf(S) === 'flag' ? W.concat(flags(S)) : W; },
    test: function (S) { var R = S.results.test || {}; return [['the windows\u2019 statistics', full(R.t)], ['their p-values', full(R.p)], ['their flags', full(R.flag)], ['the null', full(R.nullT)], ['the recording\u2019s statistic', R.T], ['its p-value', R.pOneGroup], ['the verdict' + (asked('verdict').problem ? ' (' + asked('verdict').problem.line + ')' : ''), verdictOf(R)], ['the null\u2019s quantile', R.crit], ['the number of flagged windows', R.kFlag], ['the level', R.alpha]]; },
    rank: function (S) { var E = S.results.load || {}; return [['the simulations\u2019 spectrum', full(E.evSim)], ['the simulations\u2019 effective rank', E.rankSim], ['the number of dimensions', E.d]]; },
    path: function (S) { return rows(S, S.view.space).concat(loaded(S) ? flags(S) : []); },
    nbrs: function (S) { var N = S.results.nbrs || {}; return [['the nearest simulations', full(N.nn)], ['the simulations\u2019 own nearest distance', N.ref]]; },
    witness: function (S) { var w = plane(S); return places(S).concat([['the witness', grid(w.v, w)], ['its place on the plane', box(w)], ['the verdict on the plane', w.faithful], ['the distances off the plane', full(w.scope)]]); },
    nullmap: function (S) { var Nm = S.results.nullmap || {}, w = (Nm.sp || {})[S.view.space] || {}, Wt = S.results.witness;
      return (Wt && Nm.from && Wt.digest !== Nm.from ? [['the windows\u2019 places (\u201cWitness\u201d has run again since: run \u201cNull-referenced map\u201d again)', null]] : places(S)).concat([['the null-referenced field', grid(w.rel, w)], ['its place on the plane', box(w)], ['the cells beyond the thresholds', num(w.nNeg) && num(w.nPos) ? 1 : null]]); } };
  function plane(S) { return (((S.results.witness || {}).sp || {})[S.view.space]) || {}; }
  function places(S) { var E = loaded(S), w = plane(S); return [['the windows\u2019 times', E && E.win.every(function (q) { return num(q.t0) && num(q.t1) && num(q.c) && num(q.k); }) ? 1 : null], ['the windows\u2019 places on the witness\u2019s plane', E && w.real && w.real.length === E.win.length ? full(w.real) : null]]; }
  function lack(p, S) { if (!p.step && !loaded(S) && !('load' in S.results)) return LOAD_FIRST;
    var out = WANTS[p.id](S).filter(function (w) { return !there(w[1]); }).map(function (w) { return w[0]; }).filter(function (w, i, a) { return a.indexOf(w) === i; });
    return out.length ? 'Nothing to draw: missing or not defined: ' + out.join('; ') + '.' : null; }
  // the kit asks a panel's `pending` before anything of the panel's own (K-b): the reason stands in the empty picture. Before its
  // step has run the kit says so itself; a verdict that is still being asked is waited for
  L.panels.forEach(function (p) { p.pending = function (S) { if (p.step && !(p.step in S.results)) return null; var why = lack(p, S); if (!why) return null;
    return p.id === 'test' && asked('verdict').waiting && WANTS.test(S).every(function (w) { return w[0] === 'the verdict' || there(w[1]); }) ? { wait: true } : { none: why }; }; });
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
  function bandwidths(P, factors) { var ds = []; for (var i = 0; i < P.length; i++) for (var j = i + 1; j < P.length; j++) ds.push(Math.sqrt(sq(P[i], P[j])));
    var med = median(ds); return { med: med, bw: factors.map(function (f) { return f * med; }) }; }
  // the band of the per-window share a calibrated gate flags (ev_rec_metrics.gate_size): quantiles of Beta(m, B + 1 - m), through
  // P(Beta(m, B + 1 - m) <= x) = P(Bin(B, x) >= m)
  function sizeBand(alpha, B) { var m = Math.max(Math.ceil(alpha * (B + 1) - 1e-9) - 1, 0); if (!m) return null;
    function below(x) { var c = 0, lp = B * Math.log(1 - x); for (var k = 0; k < m; k++) { c += Math.exp(lp); lp += Math.log((B - k) / (k + 1)) + Math.log(x / (1 - x)); } return 1 - c; }
    return [0.025, 0.975].map(function (q) { var lo = 1e-12, hi = 1 - 1e-12; for (var i = 0; i < 80; i++) { var x = (lo + hi) / 2; if (below(x) < q) lo = x; else hi = x; } return (lo + hi) / 2; }); }
  function lift(sp, y) { var v = sp.mean.map(function (m, i) { return m + y[0] * sp.basis[0][i] + y[1] * sp.basis[1][i]; }), n = norm(v); return v.map(function (x) { return x / n; }); }
  function factorsOf(s) { return String(s).split(',').map(Number); }
  var memo = {}; function cached(key, f) { if (!(key in memo)) memo[key] = f(); return memo[key]; }
  function zSim(ex) { return D.enc[D.ex[ex].enc]; }
  function zReal(ex, r) { return D.ex[ex].real[r]; }
  // the steps' computations, as before the forms
  function refSet(P, ex) { var zs = zSim(ex); return D.fit_idx.slice(0, P.n_ref).map(function (i) { return zs[i]; }); }
  function nullSet(ex) { var zs = zSim(ex); return D.pool_idx.map(function (i) { return zs[i]; }); }
  function bwOf(P, ex) { return cached('bw|' + D.ex[ex].enc + '|' + P.factors + '|' + P.n_ref, function () { return bandwidths(refSet(P, ex), factorsOf(P.factors)); }); }
  function computeLoad(P, ex, r) { return cached('load|' + ex + '|' + r + '|' + P.perplexity + '|' + P.trust_k, function () {
    var by = D.ex[ex].by[r], zs = zSim(ex), sp = { pca: by.pca, contrast: by.contrast, tsne: by['tsne' + P.perplexity] };
    var R = cached('ranks|' + ex + '|' + r, function () { return rankTable(zs.concat(zReal(ex, r))); }), Y = sp.tsne.sim.concat(sp.tsne.real), tr = {};
    [[0], [1], [2], [0, 1], [0, 2], [1, 2], [0, 1, 2]].forEach(function (c) { tr[c.join('')] = trust(R, Y.map(function (y) { return c.map(function (q) { return y[q]; }); }), P.trust_k); });
    var rs = cached('rank|' + D.ex[ex].enc, function () { return effRank(zs); }), q = effRank(zReal(ex, r)); return { spaces: sp, trust: tr, rankSim: rs.r, evSim: rs.ratios, rankReal: q.r, evReal: q.ratios }; }); }
  // embeddings.discrepancy: per window, the recording as one group, and its subregions as groups (group_test)
  function computeTest(P, ex, r) { return cached('test|' + ex + '|' + r + '|' + P.factors + '|' + P.n_ref + '|' + P.n_null + '|' + P.alpha, function () {
    var fit = refSet(P, ex), pool = nullSet(ex).slice(0, P.n_null), B = bwOf(P, ex), bw = B.bw, S = bw.length, zr = zReal(ex, r), G = M.recs[r].centres.length, K = zr.length / G;
    var base = cached('null|' + D.ex[ex].enc + '|' + P.factors + '|' + P.n_ref + '|' + P.n_null, function () { var kaa = 0; fit.forEach(function (a) { fit.forEach(function (b) { kaa += k1(a, b, bw); }); }); return { kaa: kaa / (fit.length * fit.length), m: pool.map(function (z) { return kmean(z, fit, bw); }) }; });
    var nul = base.m.map(function (m) { return base.kaa + S - 2 * m; }), mr = zr.map(function (z) { return kmean(z, fit, bw); }), t = mr.map(function (m) { return base.kaa + S - 2 * m; });
    var p = t.map(function (v) { return (nul.filter(function (u) { return u >= v; }).length + 1) / (nul.length + 1); }), flag = p.map(function (x) { return x < P.alpha; }), p1 = median(p);
    function group(rows, m, js) { var kbb = 0, s = 0; js.forEach(function (a) { s += m[a]; js.forEach(function (b) { kbb += k1(rows[a], rows[b], bw); }); }); return base.kaa + kbb / (js.length * js.length) - 2 * s / js.length; }
    var gn = D.group_null[r].map(function (js) { var used = {}; return group(pool, base.m, js.map(function (q) { q = q % pool.length; while (used[q]) q = (q + 1) % pool.length; used[q] = 1; return q; })); });
    var gm = D.group_picks[r].map(function (js) { return group(zr, mr, js.map(function (q, c) { return c * K + q; })); }), gp = gm.map(function (v) { return (1 + gn.filter(function (u) { return u >= v; }).length) / (1 + gn.length); });
    return { t: t, p: p, flag: flag, nullT: nul, T: median(t), pOneGroup: p1, pSubregionGroups: median(gp), crit: quantile(nul, 1 - P.alpha), kFlag: flag.filter(Boolean).length, size: sizeBand(P.alpha, pool.length), alpha: P.alpha,
      nRef: fit.length, nNull: pool.length, nSub: G, discrepant: p1 < P.alpha, med: B.med }; }); }
  // the witness's sets: the null set split at random into halves (D.split), the first for the simulated mean, the second for the plane
  function halves(P, ex) { var z = nullSet(ex), h = z.length / 2, take = function (idx) { return idx.map(function (i) { return z[i]; }); }, n = Math.min(h, P.n_ref), up = function (a, b) { return a - b; };
    return { fit: take(D.split.slice(0, n).sort(up)), plane: take(D.split.slice(h).sort(up)), rest: take(D.split.slice(n)) }; }
  function computeWitness(P, ex, r) { return cached('wit|' + ex + '|' + r + '|' + P.factors + '|' + P.n_ref + '|' + P.grid, function () {
    var H = halves(P, ex), fit = H.fit, bw = bwOf(P, ex).bw, zr = zReal(ex, r), n = P.grid, out = { bw: bw, n: n, sp: {} };
    ['pca', 'contrast'].forEach(function (k) { var sp = D.ex[ex].by[r].plane[k], e = sp.ext, G = [], Ql, muFit;
      for (var j = 0; j < n; j++) for (var i = 0; i < n; i++) G.push([e[0] + i * (e[1] - e[0]) / (n - 1), e[2] + j * (e[3] - e[2]) / (n - 1)]);
      Ql = G.map(function (y) { return lift(sp, y); }); muFit = Ql.map(function (q) { return kmean(q, fit, bw); });
      var g = Ql.map(function (q, i) { return muFit[i] - kmean(q, zr, bw); });
      // slice fidelity rho and the off-plane residual in units of each bandwidth (witness guide, eqs. 5, 6)
      var Pw = H.plane.concat(zr), Yw = Pw.map(function (z) { return sp.basis.map(function (b) { return z.reduce(function (s, x, q) { return s + (x - sp.mean[q]) * b[q]; }, 0); }); });
      var res = Pw.map(function (z, i) { var y = Yw[i], L0 = sp.mean.map(function (m, q) { return m + y[0] * sp.basis[0][q] + y[1] * sp.basis[1][q]; }); return Math.sqrt(sq(z, L0)); });
      var gp = Pw.map(function (z) { return kmean(z, fit, bw) - kmean(z, zr, bw); }), gl = Yw.map(function (y) { var q = lift(sp, y); return kmean(q, fit, bw) - kmean(q, zr, bw); });
      var ma = gp.reduce(function (a, b) { return a + b; }, 0) / gp.length, mb = gl.reduce(function (a, b) { return a + b; }, 0) / gl.length, sab = 0, saa = 0, sbb = 0;
      gp.forEach(function (x, i) { sab += (x - ma) * (gl[i] - mb); saa += (x - ma) * (x - ma); sbb += (gl[i] - mb) * (gl[i] - mb); });
      var rho = sab / Math.sqrt(saa * sbb), md = median(res), scope = bw.map(function (b) { return md / b; });
      out.sp[k] = { ext: e, g: g, muFit: muFit, Ql: Ql, rho: rho, scope: scope, faithful: rho >= 0.9 && Math.min.apply(null, scope) <= 1, real: sp.real, varFrac: sp.var_frac }; });
    return out; }); }
  function computeNull(P, ex, r, Wt) { return cached('nullmap|' + ex + '|' + r + '|' + P.factors + '|' + P.n_ref + '|' + P.grid + '|' + P.B + '|' + P.level, function () {
    var rest = halves(P, ex).rest, bw = Wt.bw, zr = zReal(ex, r), picks = D.picks[r], out = {};
    ['pca', 'contrast'].forEach(function (k) { var w = Wt.sp[k], Mneg = [], Mpos = [];
      D.null_draws[r].slice(0, P.B).forEach(function (b) { var zb = rest[b % rest.length], mn = -Infinity, mp = -Infinity;
        for (var i = 0; i < w.Ql.length; i++) { var gb = w.muFit[i] - k1(w.Ql[i], zb, bw); if (-gb > mn) mn = -gb; if (gb > mp) mp = gb; }
        Mneg.push(mn); Mpos.push(mp); });
      var obs = w.Ql.map(function (q, i) { return median(picks.map(function (j) { return w.muFit[i] - k1(q, zr[j], bw); })); });
      var tn = quantile(Mneg, P.level), tp = quantile(Mpos, P.level);
      out[k] = { obs: obs, rel: obs.map(function (o) { return o < 0 ? o / tn : o / tp; }), t_neg: tn, t_pos: tp,
        n_neg: obs.filter(function (o) { return o < -tn; }).length, n_pos: obs.filter(function (o) { return o > tp; }).length }; });
    return out; }); }
  function computeNbrs(P, ex, r) { return cached('nn|' + ex + '|' + r + '|' + P.k_nn, function () {
    var zs = zSim(ex), ref = cached('nnref|' + D.ex[ex].enc, function () { return median(zs.map(function (z, i) { var m = Infinity; zs.forEach(function (y, j) { if (j !== i) { var d = sq(z, y); if (d < m) m = d; } }); return Math.sqrt(m); })); });
    var nn = zReal(ex, r).map(function (z) { return zs.map(function (y, i) { return [i, Math.sqrt(sq(z, y))]; }).sort(function (a, b) { return a[1] - b[1] || a[0] - b[0]; }).slice(0, P.k_nn); });
    return { ref: ref, nn: nn }; }); }
  // the forms
  function windowsOf(r) { return cached('win|' + r, function () { var at = {}; return M.recs[r].subregion.map(function (c, j) { var k = at[c] = c in at ? at[c] + 1 : 0; return { w: j, c: c, k: k, t0: k * M.win_s, t1: (k + 1) * M.win_s }; }); }); }
  function pictureOf(r, spaces) { var out = {}; ['pca', 'contrast', 'tsne'].forEach(function (k) { var q = spaces[k]; out[k] = q ? { sim: q.sim, real: q.real, held: q.held } : null; });
    return { win: windowsOf(r), centres: M.recs[r].centres, dropped: M.recs[r].dropped, excluded: M.recs[r].excluded, T: M.recs[r].T, n: M.recs[r].n, d: M.E, nSim: M.n_sim, spaces: out, trust: null, rankSim: null, rankReal: null, evSim: null, evReal: null }; }
  // before the run: the linear projections of the example's data; the second recording on the axes of the first
  function REST(S) { var r = ri(S.subject), ex = S.example; return cached('rest|' + ex + '|' + r, function () { var by = D.ex[ex].by[r]; return Object.assign(pictureOf(r, { pca: by.pca, contrast: by.contrast }), { digest: 'rest ' + ex + ' ' + r, sim: { ex: ex } }); }); }
  function OTHER(S, id) { var o = ri(id), E = loaded(S), T = S.results.test, by; if (M.recs[o].name !== id || !E) return null; by = D.ex[E.sim.ex].by[1 - o]; T = T && computeTest(S.ran.test.params, T.sim.ex, o);
    return { id: id, pca: by.pca.over, contrast: by.contrast.over, flag: T && T.flag, verdict: T && { id: id, discrepant: T.discrepant, p: T.pOneGroup } }; }
  SIMS.load = function (P, ex, r) { var q = computeLoad(P, ex, r); return Object.assign(pictureOf(r, q.spaces), { trust: q.trust, rankSim: q.rankSim, evSim: q.evSim, rankReal: q.rankReal, evReal: q.evReal }); };
  SIMS.test = function (P, ex, r) { return Object.assign({}, computeTest(P, ex, r)); };
  // the field's edges: the grid's points are the centres of its cells
  function edges(e, n) { var hx = (e[1] - e[0]) / (n - 1) / 2, hy = (e[3] - e[2]) / (n - 1) / 2; return { x0: e[0] - hx, x1: e[1] + hx, y0: e[2] - hy, y1: e[3] + hy, n: n }; }
  SIMS.witness = function (P, ex, r) { var q = computeWitness(P, ex, r), sp = {}; ['pca', 'contrast'].forEach(function (k) { var w = q.sp[k];
      sp[k] = Object.assign(edges(w.ext, q.n), { v: w.g, rho: w.rho, scope: w.scope, faithful: w.faithful, real: w.real, varFrac: w.varFrac }); }); return { sp: sp }; };
  SIMS.nullmap = function (P, ex, r, R) { var W = computeWitness(P, ex, r), q = computeNull(P, ex, r, W), sp = {}; ['pca', 'contrast'].forEach(function (k) { var w = q[k];
      sp[k] = Object.assign(edges(W.sp[k].ext, W.n), { rel: w.rel, tNeg: w.t_neg, tPos: w.t_pos, nNeg: w.n_neg, nPos: w.n_pos, sim: { obs: w.obs } }); }); return { sp: sp, from: R.witness.digest }; };
  SIMS.nbrs = function (P, ex, r) { var q = computeNbrs(P, ex, r); return { nn: q.nn, ref: q.ref, theta: q.nn.map(function (w) { return w.map(function (z) { return D.theta[z[0]]; }); }) }; };
  L.steps.forEach(function (s) { s.compute = function (P, data, R, ex, subj) { var v = SIMS[s.id](P, ex, ri(subj), R); v.sim = { ex: ex, med: v.med }; delete v.med;
    v.digest = JSON.stringify([s.id, ex, subj].concat(s.params.map(function (q) { return P[q]; }), s.needs.map(function (q) { return R[q].digest; }))); return v; }; });
  // the first subregion with a flagged window
  function flaggedSub(S) { var E = loaded(S), j = (flagsOf(S) || []).indexOf(true); return E && j >= 0 ? E.win[j].c : null; }
  // the example switch and its tours
  L.example = { name: 'Example', default: 'well', options: [{ id: 'well', label: 'Well specified' }, { id: 'bulk', label: 'Displaced in bulk' }, { id: 'support', label: 'Outside the support' }, { id: 'collapsed', label: 'Collapsed embedding' }] };
  Object.assign(L.tourDo, { bulk: function (k, c) { c.setState({ ex: 'bulk' }); }, support: function (k, c) { c.setState({ ex: 'support' }); }, collapsed: function (k, c) { c.setState({ ex: 'collapsed' }); },
    showFlagged: function (k) { k.setView('path', 'sub', flaggedSub(k.state())); },
    selectRun: function (k) { var ids = []; for (var j = 20; j < 28; j++) ids.push(wid(M.recs[0].name, j)); k.select(ids, 'set'); } });
  Object.assign(L.tourOk, { isBulk: function (S) { return S.example === 'bulk'; }, isSupport: function (S) { return S.example === 'support'; }, flaggedShown: function (S) { var c = flaggedSub(S), v = (S.views.path || {}).sub; return c !== null && (v === c || v === 'all'); }, isCollapsed: function (S) { return S.example === 'collapsed'; } });
  // @end
  return L;
}
