// The Neuronal dynamics layout (contract V13 on the kit, GD0 to GD11): the population's activity of one recording as a
// trajectory in the space of its principal components.
// Everything here is CONTENT: the two run steps (rates, PCA), the panels' drawings, their information and parameters,
// the presets, the time navigator's marks. The shell is the kit's.
//
// Drawing and data are apart (SPEC, blocks 98 to 102, C1 and C2). What computes, or stands in for data, stands between
// the two markers build_pages.py cuts; the rest reads ONLY the forms below, where it draws.
//   kit.data.rec[<recording>]   { name, T [s], ids: [e, ...] increasing, place: {e: [row, column]}, rows, cols, pitch_um,
//                                 active: {e: true} (analysed in Processing), mfr: {e: Hz}, mfr_threshold_hz, mfr_max_hz
//                                 (null: none), excluded: how many by hand, trains: {e: [s, ...] increasing},
//                                 activity: [spikes of the active electrodes per activity_dt s], windows: [[t0, t1]] [s],
//                                 W, w_size_s, subregions: [{members: [e, ...]}],
//                                 stale: {<Processing's step>: [reasons]} (absent: none is) }
//                                 place null: no regular grid; pitch_um null: not known
//   kit.data.order, .subject_options   fixed for the page's life
//   S.results.rates   { t: (K) the bins' centres [s], pop: (K) [Hz], ids: (E) the electrodes kept, dropped: how many were left
//                       out, K, E, dt, t0, t1 [s], bursts: [[a, b]] the recording's bursts [s], need: the electrodes that
//                       must be in a burst at once, nActive, minFraction, digest }
//   S.results.pca     { Y: (K) rows of nk scores [Hz, or sd], nk, held: (nk) fractions, lam: (q), F: (q), kstar, tot, q,
//                       V: (min(10, q)) columns of E loadings, cent: [{id: 'b<i>', name, t0, t1, c: (nk), n}] the bursts'
//                       mean states (a burst without a bin inside is not listed), inBurst, outBurst: PC1's means or null,
//                       nIn, E, digest, from: the digest of the rates it was made of }
// A row, a column or a list may be an array or a typed array. `digest` names the result: the view's key and what is kept
// between two drawings use it. A field that is missing leaves its panel empty, with the reason (lack(), the kit's `pending`).
// ASCII only.
// @illustrative
// The frame's own computation of the two steps; dyn_data.py computes the same with numpy / scipy, and dyn_check.js
// compares them (and recomputes them a third way). rec: a recording in the form above; own: each electrode's own bursts
// (Processing's, dyn_dump.js).
// chosen, spanEnd: the layout's reading of its parameters.
function dynCore(chosen, spanEnd) {
  var made = 0;   // counts the results: their digest
  // ---------------------------------------------------------------- step 1: the smoothed firing rates
  // counts c_e[k] in the bins [t0 + k dt, t0 + (k+1) dt), k < K = floor(L / dt), the last bin closed (numpy.histogram);
  // x_e = gaussian_filter1d(c_e, sigma / dt) / dt [Hz], scipy's rule (radius int(4 s + 0.5), mode 'reflect'), the same
  // smoothing Processing ports (prep_core.js smooth()). Electrodes with no variance over the span are left out.
  function kernel(sb) { var r = Math.trunc(4.0 * sb + 0.5), w = [], s = 0, m; for (m = -r; m <= r; m++) { var g = Math.exp(-0.5 / (sb * sb) * m * m); w.push(g); s += g; } return { r: r, w: w.map(function (g) { return g / s; }) }; }
  function reflect(i, n) { if (n === 1) return 0; var p = 2 * n; i = ((i % p) + p) % p; return i < n ? i : p - 1 - i; }
  // the recording's bursts (dynamics.py network_bursts): the maximal runs of the grid tau_i = 0.001 i s < T on which at least
  // need = ceil(phi |A|) of the active electrodes A are inside one of their own bursts [a, b] (closed)
  function networkBursts(rec, own, phi) { var G = 0.001, n = Math.ceil(rec.T / G), on = new Int32Array(n + 1), act = Object.keys(rec.active), need = Math.ceil(phi * act.length), out = [], from = -1, i, c = 0;
    while (n > 0 && (n - 1) * G >= rec.T) n--;
    act.forEach(function (e) { var end = -1; own[e].forEach(function (q) { var a = Math.max(0, Math.floor(q[0] / G) - 1), b; while (a * G < q[0]) a++; b = Math.max(a, Math.floor(q[1] / G) - 1); while (b < n && b * G <= q[1]) b++; a = Math.max(a, end); if (b > a) { on[a]++; on[b]--; end = b; } }); });
    for (i = 0; i <= n; i++) { c += i < n ? on[i] : 0; if (i < n && need > 0 && c >= need) { if (from < 0) from = i; } else if (from >= 0) { out.push([from * G, (i - 1) * G]); from = -1; } }
    return { bursts: out, need: need }; }
  function rates(P, rec, own) {
    var dt = P.bin_s, t0 = P.span_start, K = Math.max(0, Math.floor((spanEnd(P, rec.T) - t0) / dt + 1e-9)), list = chosen(rec, P.electrodes), g = kernel(P.smooth_s / dt), cols = [], ids = [], k, m;
    list.forEach(function (el) {
      var c = new Float64Array(K), tr = rec.trains[el];
      for (var q = 0; q < tr.length; q++) { var t = tr[q]; if (t < t0 || t > t0 + K * dt) continue; var b = Math.floor((t - t0) / dt);
        while (b > 0 && t < t0 + b * dt) b--; while (b < K && t >= t0 + (b + 1) * dt) b++; if (b >= K) { if (t === t0 + K * dt) b = K - 1; else continue; } c[b] += 1; }
      var x = new Float64Array(K), mu = 0, v = 0;
      for (k = 0; k < K; k++) { var a = 0; for (m = -g.r; m <= g.r; m++) a += g.w[m + g.r] * c[reflect(k + m, K)]; x[k] = a / dt; mu += x[k]; }
      mu /= K; for (k = 0; k < K; k++) v += (x[k] - mu) * (x[k] - mu);
      if (v > 0) { cols.push(x); ids.push(el); } });
    var t = new Float64Array(K), pop = new Float64Array(K), E = cols.length;
    for (k = 0; k < K; k++) { t[k] = t0 + (k + 0.5) * dt; var s = 0; for (var e = 0; e < E; e++) s += cols[e][k]; pop[k] = E ? s / E : NaN; }
    var nb = networkBursts(rec, own, P.burst_min_fraction);
    return { t: t, pop: pop, ids: ids, dropped: list.length - E, K: K, E: E, dt: dt, t0: t0, t1: t0 + K * dt,
      bursts: nb.bursts, need: nb.need, nActive: Object.keys(rec.active).length, minFraction: P.burst_min_fraction, digest: 'made ' + (++made),
      X: cols };   // X: for the PCA below and dyn_check.js; no drawing reads it
  }
  // ---------------------------------------------------------------- step 2: PCA
  // the covariance of the centred (standardised) columns, C = Z^T Z / (T - 1), diagonalised by the cyclic Jacobi
  // method: C = V diag(lambda) V^T, the same V and lambda_k = S_kk^2 / (T - 1) as the SVD Z = U S V^T; scores
  // y_k(t) = (Z V)_{tk} = (U S)_{tk}. Sign: the loading of largest absolute value of each component is positive.
  function jacobi(A, n) {
    var V = new Float64Array(n * n), i, p, q, k, sweep; for (i = 0; i < n; i++) V[i * n + i] = 1;
    var tot = 0; for (i = 0; i < n * n; i++) tot += A[i] * A[i];
    for (sweep = 0; sweep < 80; sweep++) {
      var off = 0; for (p = 0; p < n; p++) for (q = p + 1; q < n; q++) off += A[p * n + q] * A[p * n + q];
      if (off <= 1e-30 * tot) break;
      for (p = 0; p < n - 1; p++) for (q = p + 1; q < n; q++) {
        var apq = A[p * n + q]; if (Math.abs(apq) < 1e-300) continue;
        var th = (A[q * n + q] - A[p * n + p]) / (2 * apq), t = (th >= 0 ? 1 : -1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (k = 0; k < n; k++) { var akp = A[k * n + p], akq = A[k * n + q]; A[k * n + p] = c * akp - s * akq; A[k * n + q] = s * akp + c * akq; }
        for (k = 0; k < n; k++) { var apk = A[p * n + k], aqk = A[q * n + k]; A[p * n + k] = c * apk - s * aqk; A[q * n + k] = s * apk + c * aqk; }
        for (k = 0; k < n; k++) { var vkp = V[k * n + p], vkq = V[k * n + q]; V[k * n + p] = c * vkp - s * vkq; V[k * n + q] = s * vkp + c * vkq; } } }
    var lam = []; for (i = 0; i < n; i++) lam.push(A[i * n + i]);
    return { lam: lam, V: V, sweeps: sweep };
  }
  function pca(P, R) {
    var T = R.K, E = R.E, Z = [], e, f, k, t;
    for (e = 0; e < E; e++) { var x = R.X[e], mu = 0, v = 0; for (t = 0; t < T; t++) mu += x[t]; mu /= T; for (t = 0; t < T; t++) v += (x[t] - mu) * (x[t] - mu);
      var sd = P.standardise ? Math.sqrt(v / (T - 1)) : 1, z = new Float64Array(T); for (t = 0; t < T; t++) z[t] = (x[t] - mu) / sd; Z.push(z); }
    var A = new Float64Array(E * E);
    for (e = 0; e < E; e++) for (f = e; f < E; f++) { var s = 0, ze = Z[e], zf = Z[f]; for (t = 0; t < T; t++) s += ze[t] * zf[t]; A[e * E + f] = A[f * E + e] = s / (T - 1); }
    var J = jacobi(A, E), ord = J.lam.map(function (l, i) { return i; }).sort(function (a, b) { return J.lam[b] - J.lam[a]; });
    var lam = ord.map(function (i) { return Math.max(0, J.lam[i]); }), tot = lam.reduce(function (a, b) { return a + b; }, 0), F = [], acc = 0;
    lam.forEach(function (l) { acc += l; F.push(acc / tot); });
    var kstar = 1; while (kstar < E && F[kstar - 1] < P.frac - 1e-12) kstar++;
    var nV = Math.min(10, E), V = [];
    for (k = 0; k < nV; k++) { var col = ord[k], vk = [], big = 0, sg = 1; for (e = 0; e < E; e++) { var w = J.V[e * E + col]; vk.push(w); if (Math.abs(w) > Math.abs(big)) big = w; }
      if (big < 0) { sg = -1; vk = vk.map(function (w) { return -w; }); } V.push(vk); }
    var nk = Math.min(P.n_keep, E), Y = [];
    for (t = 0; t < T; t++) { var row = []; for (k = 0; k < nk; k++) { var y = 0; for (e = 0; e < E; e++) y += Z[e][t] * V[k][e]; row.push(y); } Y.push(row); }
    // the mean state over each burst (the points of the view, linked to the navigator's marks)
    var cent = [];
    R.bursts.forEach(function (q, i) { var s = Y.length ? Y[0].map(function () { return 0; }) : [], n = 0;
      for (t = 0; t < T; t++) { if (R.t[t] < q[0] || R.t[t] > q[1]) continue; for (k = 0; k < nk; k++) s[k] += Y[t][k]; n++; }
      if (n) cent.push({ id: 'b' + (i + 1), name: 'burst ' + (i + 1), t0: q[0], t1: q[1], c: s.map(function (v) { return v / n; }), n: n }); });
    var inB = function (tt) { return R.bursts.some(function (q) { return tt >= q[0] && tt <= q[1]; }); }, sIn = 0, nIn = 0, sOut = 0, nOut = 0;
    for (t = 0; t < T; t++) { if (inB(R.t[t])) { sIn += Y[t][0]; nIn++; } else { sOut += Y[t][0]; nOut++; } }
    return { Y: Y, nk: nk, held: lam.slice(0, nk).map(function (l) { return l / tot; }), lam: lam, F: F, kstar: kstar, tot: tot, q: Math.min(T, E), V: V, cent: cent,
      inBurst: nIn ? sIn / nIn : null, outBurst: nOut ? sOut / nOut : null, nIn: nIn, E: E, digest: 'made ' + (++made), from: R.digest,
      sweeps: J.sweeps };   // sweeps: for dyn_check.js
  }
  return { rates: rates, pca: pca };
}
// @end

function kitLayout(kit) {
  // ---------------------------------------------------------------- the recording shown
  // every function takes it from the state it is given (S.subject), and reads kit.data when it is called
  var NONE = { name: '', T: 0, ids: [], place: {}, active: {}, mfr: {}, trains: {}, activity: null, windows: [], subregions: [] };
  function loaded(S) { return (kit.data.rec || {})[S.subject] || null; }
  function rec(S) { var R = loaded(S) || {}, out = Object.assign({}, R); Object.keys(NONE).forEach(function (k) { if (out[k] === undefined || out[k] === null) out[k] = NONE[k]; }); return out; }
  // the electrodes in the computation, in the probe's order: the parameter's list; empty (its default) means the active ones
  function active(R) { return R.ids.filter(function (e) { return R.active[e]; }); }
  function chosen(R, list) { if (!list || !list.length) return active(R); var want = {}; list.forEach(function (e) { want[e] = true; }); return R.ids.filter(function (e) { return want[e]; }); }
  // the span's end: the recording's end (the default), or span_end when the user sets one, never past the recording
  function spanEnd(P, T) { return P.span_to_end ? T : Math.min(P.span_end, T); }
  function where(R, e) { var q = R.place[e]; return q ? ' (row ' + q[0] + ', column ' + q[1] + ')' : ''; }
  // the recording's bursts {list: [[a, b]], need} come with the step Smoothed rates; null before
  var sourceNote = function () { return ''; }, HERE_BURSTS = '', HERE_LOADINGS = '', HERE_SVD = '';
  function bursts(S) { var V = S.results.rates; return V ? { list: V.bursts || [], need: V.need } : null; }
  function burstList(S) { var B = bursts(S); return B ? B.list : []; }
  // @illustrative
  // what the frame says of its own recordings and of its own computation
  sourceNote = function (S) { return ' (planted, seed ' + kit.data.planted[S.subject].seed + ')'; };
  HERE_BURSTS = ' In this recording the first component is the synchronous bursts.';
  HERE_LOADINGS = ' (here, the bursts)';
  HERE_SVD = '. In this frame the page computes them by the Jacobi method on the covariance, which agrees with numpy.linalg.svd to 1e-8 (dyn_check.js)';
  // @end
  // ---------------------------------------------------------------- what is missing
  // what each panel reads. A field that is not there (or an empty one, but for the bursts) leaves the panel empty with a
  // reason: no picture, no legend, no sentence, no number is made of it. rec: of the recording; else of the step's result;
  // of: the two results are drawn together, so the PCA must be the one of these rates
  var READS = {
    path: { of: true, rates: ['digest', 'K', 'E', 'dt', 't0', 't1', 'dropped', 't', 'bursts'], pca: ['digest', 'nk', 'Y', 'held', 'kstar', 'cent'] },
    play: { of: true, rates: ['digest', 'K', 't0', 't1', 't'], pca: ['digest', 'nk', 'Y', 'held', 'cent'] },
    activity: { rec: ['ids', 'trains', 'active'], rates: ['ids', 'bursts'] },
    rate: { rates: ['E', 't', 'pop', 'bursts'] },
    decay: { pca: ['lam', 'F', 'kstar', 'tot', 'q', 'nk', 'held'] },
    loadings: { of: true, rec: ['ids', 'place', 'rows', 'cols'], rates: ['ids'], pca: ['V', 'lam', 'tot'] },
    comps: { of: true, rates: ['t0', 't1', 't', 'bursts'], pca: ['Y', 'nk', 'held'] } };
  var MAY_BE_EMPTY = { bursts: true, cent: true }, STEP_NAME = { rates: 'Smoothed rates', pca: 'PCA' };
  function gone(v, k) { return v === undefined || v === null || v !== v || (!MAY_BE_EMPTY[k] && v.length === 0); }
  var PROCESSING_FIRST = 'This recording has no spikes here yet: run Detection and Subregions and windows in Processing first.', TO_PROCESSING = { label: 'Open Processing', href: 'Processing.dc.html' };
  function held(R) { return !!R && !gone(R.ids, 'ids') && !gone(R.trains, 'trains') && R.ids.every(function (e) { return !gone(R.trains[e], 'bursts'); }); }   // every electrode has its spikes (perhaps none)
  // the reason why the panel (READS' entries named) has nothing to show, or null
  function lack(S, names) { var R = loaded(S), why = null;
    names.forEach(function (n) { var A = S.results.rates, B = S.results.pca;
      if (!why && READS[n].of && A && B && B.from !== A.digest) why = 'PCA was made from earlier rates: it has to run again before the two can be shown together.';
      Object.keys(READS[n]).forEach(function (of) { if (of === 'of') return; var V = of === 'rec' ? R : S.results[of]; if (n === 'activity' && of === 'rates' && !V) return;   // the raster is drawn before any run
      READS[n][of].forEach(function (k) { if (why) return;
        if (of === 'rec') { if (!held(V)) why = PROCESSING_FIRST;
          else if (gone(V[k], k)) why = k === 'active' ? PROCESSING_FIRST : 'The electrodes of this recording form no regular grid, so there is no picture of the probe.'; }
        else if (V && V.E === 0) why = 'No chosen electrode has activity over the span.';
        else if (!V || gone(V[k], k)) why = 'The result of \u201c' + STEP_NAME[of] + '\u201d does not hold what this picture needs (' + k + ').'; }); }); });
    return why; }
  // what the PCA of these rates is refused for (dynamics.py pca says it at the run, and the step has failed): {name, line,
  // what} in the engine's words, or null
  function refusal(P, A) { if (!A || !known(A.E) || !known(A.K)) return null; var q = Math.min(A.K, A.E);
    if (A.E < 2) return { name: 'Too few electrodes', line: A.E + ' electrode' + (A.E === 1 ? '' : 's') + ' with activity', what: 'PCA needs at least two electrodes with activity over the span.' };
    return P.n_keep > q ? { name: 'More components than electrodes', line: P.n_keep + ' components from ' + A.E + ' electrodes', what: 'PCA of ' + A.E + ' electrodes over ' + A.K + ' bins has at most ' + q + ' components; ' + P.n_keep + ' are asked for.' } : null; }
  // the kit asks a panel's `pending` before anything of the panel's own (K-b): the reason stands in the empty picture. Before
  // its step has run the kit says so itself; only a recording without Processing's records is told here
  function pending(p) { return function (S) { var w, A = S.results.rates, B = S.results.pca, no = p.step === 'pca' && A && !(B && B.from === A.digest) ? refusal(S.params, A) : null;
    if (no) return { none: A.E < 2 ? no.what.slice(0, -1) + '; there ' + (A.E === 1 ? 'is 1.' : 'are ' + A.E + '.') : no.what };
    if (p.step && !S.results[p.step]) w = held(loaded(S)) && loaded(S).active ? null : PROCESSING_FIRST;
    else w = lack(S, p.id === 'activity' && S.view.show === 'rate' && S.results.rates ? ['activity', 'rate'] : [p.id]);
    if (!w && p.view && S.results.pca) { var most = Math.max.apply(null, S.axes) + 1, nk = S.results.pca.nk;   // an axis for a component that was not kept
      if (most > nk) w = 'This picture asks for component ' + most + ' and the PCA kept ' + nk + ': choose ' + (nk > 1 ? '2D' : '1D') + ' above, other axes, or keep more components.'; }
    return w ? { none: w, link: w === PROCESSING_FIRST ? TO_PROCESSING : null } : null; }; }
  // the words written on the pictures, in ONE place (U7; the kit's formatter will take them over): units with the
  // micro sign, subscripts and powers as the information panels write them
  var FM = kit.fmt;   // U7: every displayed number, span, percentage and unit through the kit's formatter
  var TXT = { um: 'um', lam: 'eigenvalue \u03bb_{k}', hz2: 'Hz^{2}', score: 'score y_{k}', loading: 'loading V_{ek}', sub: function (k) { return 'S' + k; } };
  function f1(v) { return FM.num(v, 1); }
  function pct(v) { return FM.pct(v, 1); }
  function words(a, f) { return Array.prototype.map.call(a, f); }   // a typed array's own map would make numbers of the words
  // a set of electrodes in words: the whole probe's active electrodes, a subregion, or a count
  function elecName(S, list) { if (!list || !list.length) return 'the whole probe\'s active electrodes'; var D = rec(S), L = list.slice().sort(function (a, b) { return a - b; }), key = L.join(',');
    if (key === active(D).join(',')) return 'the whole probe\'s active electrodes';
    for (var k = 0; k < D.subregions.length; k++) if (D.subregions[k].members.slice().sort(function (a, b) { return a - b; }).join(',') === key) return TXT.sub(k + 1);
    return L.length === 1 ? 'one chosen electrode' : L.length + ' chosen electrodes'; }
  // ================================================================ THE PROBE PICKER: the kit's component (kit_probe.js)
  // Declared below as `probe` (electrodes, regions, status, kinds, actions, count, panels); the kit draws the picker,
  // the regions list, the tool "Choose electrodes" with its companions on Activity, Trajectories and Loadings, and the
  // one shared selection ('e<electrode>'). What stays here: the ids, the selected electrodes and their status.
  function eid(e) { return 'e' + e; }
  function selElec(S) { return rec(S).ids.filter(function (e) { return S.sel[eid(e)]; }); }
  function selIds(S) { return Object.keys(S.sel || {}).filter(function (k) { return /^e\d+$/.test(k); }); }
  function elecStatus(S) { var D = rec(S), on = {}, st = {}; chosen(D, S.params.electrodes).forEach(function (e) { on[e] = true; });
    D.ids.forEach(function (e) { st[e] = on[e] ? 'ok' : D.active[e] ? 'out' : 'below'; }); return st; }
  // what is left out ON the probe (D-328): the engine has one list, dynamics.electrodes, of the electrodes that ARE in; leaving some
  // out writes the others. `sets` tells the kit which setting a tool changes (shared/kit/README.md (16))
  function staying(S) { return chosen(rec(S), S.params.electrodes).filter(function (e) { return !S.sel[eid(e)]; }); }
  var OUT = { id: 'leave-out', sets: 'electrodes', label: 'Leave out the selected', title: 'Takes the selected electrodes out of the computation; at least two stay', dis: function (S) { var n = staying(S).length; return n < 2 || n === chosen(rec(S), S.params.electrodes).length; }, do: function (k) { k.setParam('electrodes', staying(k.state())); } },
    USE = { id: 'use', sets: 'electrodes', label: 'Use for the computation', title: 'Writes the selected electrodes to the parameter Electrodes (dynamics.electrodes)', dis: function (S) { return selElec(S).length < 2; }, do: function (k) { k.setParam('electrodes', selElec(k.state())); } },
    WHOLE = { id: 'whole', sets: 'electrodes', label: 'Whole probe', title: 'Every active electrode in the computation (the parameter\u2019s default, an empty list)', dis: function (S) { return !(S.params.electrodes || []).length; }, do: function (k) { k.setParam('electrodes', []); } };
  var PROBE = {
    electrodes: function (S) { var D = rec(S); return { rows: D.rows, cols: D.cols, list: D.ids.filter(function (e) { return D.place[e]; }).map(function (e) { return { id: e, row: D.place[e][0], col: D.place[e][1] }; }) }; },
    regions: function (S) { return rec(S).subregions.map(function (sb, j) { return { members: sb.members, name: TXT.sub(j + 1) }; }); },
    status: function (S) { return elecStatus(S); },
    kinds: { ok: { name: 'in the computation', color: 'ok' }, out: { name: 'active, left out', color: 'line' }, below: { name: 'not analysed in Processing', color: 'muted' } },
    actions: [OUT, USE, WHOLE],
    count: function (S) { var D = rec(S); return D.ids.length && loaded(S).active ? selIds(S).length + ' of ' + D.ids.length + ' electrodes \u00b7 ' + chosen(D, S.params.electrodes).length + ' in use' : 'The electrodes come with Detection, in Processing'; },
    panels: ['activity', 'path', 'loadings'] };
  // ================================================================ end of the probe picker
  function whole(Dd, n) { return Dd.ticks(0, Math.max(1, n - 1), 4).filter(function (v) { return v === Math.round(v) && v < n; }); }   // rows or columns by their number
  function known(v) { return typeof v === 'number' && isFinite(v); }
  function spanText(R) { return FM.span(R.t0, R.t1, 's'); }
  // the bins of a step's time grid (increasing) inside [a, b]: [the first, the one after the last]
  function first(t, i, is) { var j = t.length; while (i < j) { var m = (i + j) >> 1; if (is(t[m])) j = m; else i = m + 1; } return i; }
  function range(t, a, b) { var i0 = first(t, 0, function (v) { return v >= a; }); return [i0, first(t, i0, function (v) { return v > b; })]; }
  // the path's bins i0 <= k < i1, kept for as long as the two results stand: a drawing copies nothing long
  var CUTS = { of: null, n: 0, m: {} };
  function piece(Rr, Pc, i0, i1) { var of = Rr.digest + '|' + Pc.digest, k = i0 + ':' + i1; if (CUTS.of !== of || CUTS.n > 200) CUTS = { of: of, n: 0, m: {} };
    if (!CUTS.m[k]) { CUTS.n++; CUTS.m[k] = { c: Pc.Y.slice(i0, i1), t: Array.prototype.slice.call(Rr.t, i0, i1) }; } return CUTS.m[k]; }
  // a picture kept: `make` draws on a canvas of its own, which is put on the panel's as it is, pixel for pixel, for as long as
  // nothing it was made of has changed (`of`: values compared one by one). The panel's canvas is empty when it is asked.
  // Without a document (the node check) it draws directly. Returns the hits
  var KEPT = null;
  function keptPicture(ctx, of, make) { var cv = ctx.canvas; if (!cv || typeof document === 'undefined' || !document.createElement) return make(ctx);
    var F = typeof document.fonts === 'undefined' ? [] : Array.from(document.fonts).map(function (f) { return f.status; }); of = of.concat([cv.width, cv.height, F.join()]);
    if (!KEPT || KEPT.of.length !== of.length || of.some(function (v, i) { return v !== KEPT.of[i]; })) {
      var c = document.createElement('canvas'), x; c.width = cv.width; c.height = cv.height; x = c.getContext('2d'); x.setTransform(ctx.getTransform()); x.kitAxes = [];
      KEPT = null; var hits = make(x); KEPT = { of: of, canvas: c, hits: hits, axes: x.kitAxes }; }
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(KEPT.canvas, 0, 0); ctx.restore();
    ctx.kitAxes = (ctx.kitAxes || []).concat(KEPT.axes); return KEPT.hits.slice(); }
  // every colour of the palette and of the selection, as one text
  function inks(C) { return Object.keys(C).map(function (k) { return typeof C[k] === 'string' ? C[k] : ''; }).join() + JSON.stringify(C.role); }
  // shaded intervals (the bursts always; the windows when selected) behind a time plot, in the navigator's colours
  function shade(ctx, p, A, S, a, b) { var C = S.C; ctx.save();
    burstList(S).forEach(function (q, i) { if (q[1] < a || q[0] > b) return; var x0 = Math.max(p.x, A.sx(q[0])), x1 = Math.min(p.x + p.w, A.sx(q[1])); ctx.globalAlpha = S.sel['b' + (i + 1)] ? 0.5 : 0.35; ctx.fillStyle = C.role.bursts; ctx.fillRect(x0, p.y, Math.max(1, x1 - x0), p.h); });
    rec(S).windows.forEach(function (q, i) { if (!S.sel['w' + (i + 1)] || q[1] < a || q[0] > b) return; var x0 = Math.max(p.x, A.sx(q[0])), x1 = Math.min(p.x + p.w, A.sx(q[1])); ctx.globalAlpha = 0.14; ctx.fillStyle = C.role.window; ctx.fillRect(x0, p.y, Math.max(1, x1 - x0), p.h); });
    ctx.restore(); }
  function cursor(ctx, p, A, S) { if (typeof S.play !== 'number') return; var x = A.sx(S.play); if (x < p.x || x > p.x + p.w) return; ctx.save(); ctx.strokeStyle = S.C.ink; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(x, p.y); ctx.lineTo(x, p.y + p.h); ctx.stroke(); ctx.restore(); }
  function compNames(n) { var o = []; for (var k = 0; k < n; k++) o.push('PC' + (k + 1)); return o; }
  // the trajectory's spec for the view (GD10). The trajectory panel: the whole path over the span, coloured by time; the bursts'
  // stretches (and the selected windows') drawn again over it in their colours; its points are the mean state of
  // each burst (the navigator's marks, the same items); the kit's marker at the playback time, the highlighted
  // stretches with marker: false (no marker of their own, in 1D either).
  // The playback panel: the trajectory over the navigator's window only, one path coloured by time, the kit's tail and
  // marker at the playback time; its points the bursts and windows inside the window.
  var PATH_W = 2.2;   // D-244 point 3: about 1.4 times the kit's default weight (1.6)
  function pathSpec(S, key, opts) {
    var Rr = S.results.rates, Pc = S.results.pca, C = S.C, paths = [], pts;
    var groups = [{ name: 'bursts', color: C.role.bursts }], W = PATH_W;
    function stretch(a, b, col, name, times) { var r = range(Rr.t, a, b); if (r[1] - r[0] < 2) return; var q = piece(Rr, Pc, Math.max(0, r[0] - 1), Math.min(Rr.K, r[1] + 1)); for (var n = 0; n < 2; n++) paths.push({ c: q.c, t: q.t, name: name, color: col, width: times > 2 ? W * 1.4 : W, marker: false }); }
    function asPt(q) { return { c: q.c, g: 0, id: q.id, name: q.name + ', ' + f1(q.t0) + ' to ' + f1(q.t1) + ' s', t0: q.t0, t1: q.t1 }; }
    var base = { comps: compNames(Pc.nk), held: Pc.held, groups: groups, density: null, field: null };
    if (opts.window) {
      var a = S.time.a, b = S.time.b, r = range(Rr.t, a, b), i0 = Math.max(0, r[0] - 1), i1 = Math.min(Rr.K, r[1] + 1);
      if (i1 - i0 >= 2) paths.push({ c: piece(Rr, Pc, i0, i1).c, t: piece(Rr, Pc, i0, i1).t, name: 'path', color: 'time', width: W, reveal: opts.reveal || 'shadow' });
      pts = Pc.cent.filter(function (q) { return q.t1 >= a && q.t0 <= b; }).map(asPt);
      return Object.assign(base, { key: key + ':' + Rr.digest + ':' + Pc.digest + ':' + a.toFixed(3) + ':' + b.toFixed(3), pts: pts, paths: paths, tail: opts.tail });
    }
    paths.push({ c: Pc.Y, t: piece(Rr, Pc, 0, Rr.K).t, name: 'path', color: 'time', width: W });
    if (opts.hl !== 'none') {
      burstList(S).forEach(function (q, i2) { var on = S.sel['b' + (i2 + 1)]; if (opts.hl === 'all' || on) stretch(q[0], q[1], C.role.bursts, 'burst ' + (i2 + 1), on ? 4 : 2); });
      rec(S).windows.forEach(function (q, i2) { if (S.sel['w' + (i2 + 1)]) stretch(q[0], q[1], C.role.window, 'window ' + (i2 + 1), 3); });
    }
    pts = Pc.cent.map(asPt);
    return Object.assign(base, { key: key + ':' + Rr.digest + ':' + Pc.digest, pts: pts, paths: paths, tail: 0 });
  }
  var pathLegend = function (S) { return [{ name: 'trajectory, by time', color: S.C.seq(0.8), form: 'line' }, { name: 'bursts', color: S.C.role.bursts, form: 'line' }, { name: 'playback time', color: S.C.ink, form: 'dot' }]; };
  var READ_PATH_LIMITS = 'What the trajectory cannot tell: PCA is linear and keeps the directions of largest variance, which need not be those that matter for a mechanism; a component is a weighted sum of electrodes, not a neuron, a population or a mechanism; distances along an axis that holds little variance mean little; and the shape of the trajectory changes with the bin and smoothing widths, with standardising and with which electrodes are in.';
  var SRC_CY = { tag: 'abstract', doi: '10.1038/nn.3776', text: 'Cunningham and Yu 2014, Nature Neuroscience, doi:10.1038/nn.3776: dimensionality reduction of the activity of a population, of which the PCA of smoothed firing rates is the simplest form (read in its abstract only).' };
  var SRC_BURSTS = { tag: 'docs', text: 'The bursts of each electrode: Processing\'s MaxInterval detector (its step Bursts).' };
  var SRC_OWN_JOIN = { tag: 'own', text: 'The recording\'s bursts joined from the electrodes\' bursts (at least the share \u201cElectrodes in a burst at once\u201d of the active electrodes inside one of their own bursts at once): the tool\'s own rule.' };

  var L = {
    id: 'dynamics', name: 'Neuronal dynamics', section: 'dynamics', configPath: 'project/sbitool.json',
    topbar: { subject: { name: 'Recording', default: kit.data.order[0], options: kit.data.subject_options }, items: [] },
    model: null,   // this layout works on no model (K-h)
    params: [
      { id: 'bin_s', name: 'Bin width', unit: 's', kind: 'float', range: [0.005, 0.1], step: 0.005, default: 0.02, key: 'dynamics.rates.bin_s', explain: { plain: 'The length of the time bins in which each electrode\'s spikes are counted before smoothing: shorter bins follow faster changes but give more, noisier points.', formal: 'dt [s]: the counts c_{e}[k] = #{ spikes of electrode e in [t_{0} + k dt, t_{0} + (k + 1) dt) }, k = 0, ..., K - 1, K = floor(L / dt), L the span\'s length.' }, options: [{ v: 0.01, label: '0.01 s' }, { v: 0.02, label: '0.02 s' }, { v: 0.05, label: '0.05 s' }] },
      { id: 'smooth_s', name: 'Smoothing width (\u03c3)', unit: 's', kind: 'float', range: [0.01, 0.5], step: 0.01, default: 0.1, key: 'dynamics.rates.smoothing_s', explain: { plain: 'How widely each spike is spread in time to make a smooth firing rate: wider smoothing gives a calmer trajectory and fewer noisy directions, narrower keeps quick events sharp.', formal: 'sigma [s]: x_{e}(t_{k}) = (1 / dt) sum_{m} g_{m} c_{e}[k + m], g_{m} proportional to exp(-m^{2} dt^{2} / (2 sigma^{2})), |m| <= int(4 sigma / dt + 1/2), normalised to sum 1, the counts reflected at the span\'s ends.' }, options: [{ v: 0.05, label: '0.05 s' }, { v: 0.1, label: '0.1 s' }, { v: 0.2, label: '0.2 s' }] },
      { id: 'span_start', name: 'Span start', unit: 's', kind: 'float', range: [0, 299], step: 0.1, default: 0, key: 'dynamics.span.start_s', explain: { plain: 'Where in the recording the analysed stretch begins.', formal: 't_{0} [s]: the first bin starts at t_{0}; the span is [t_{0}, t_{end}), t_{end} the recording\'s end T or the span end, whichever applies.' }, options: [{ v: 0, label: '0 s' }, { v: 5, label: '5 s' }, { v: 10, label: '10 s' }] },
      { id: 'span_to_end', name: 'Span to the recording\'s end', unit: '', kind: 'bool', default: true, key: 'dynamics.span.to_end', explain: { plain: 'On: the analysed stretch runs to the end of the recording, whatever its length. Off: it ends at the span end you set.', formal: 't_{end} = T (on) or min(span end, T) (off); T the recording\'s duration.' } },
      { id: 'span_end', name: 'Span end (when not to the end)', unit: 's', kind: 'float', range: [1, 300], step: 0.1, default: 20, key: 'dynamics.span.end_s', off: function (S0) { return S0.params.span_to_end ? { value: 'the recording\'s end', why: 'Used when \u201cTo the recording\'s end\u201d is off.' } : null; }, explain: { plain: 'Where the analysed stretch ends when it does not run to the recording\'s end; it never goes past the recording.', formal: 't_{end} = min(span end, T) [s], used only when Span to the recording end is off; the span is [t_{0}, t_{end}).' }, options: [{ v: 10, label: '10 s' }, { v: 20, label: '20 s' }, { v: 30, label: '30 s' }] },
      { id: 'electrodes', name: 'Electrodes', unit: '', kind: 'ids', noun: 'electrodes', noun1: 'electrode', empty: 'every active electrode', default: [], key: 'dynamics.electrodes', explain: { plain: 'Which electrodes enter the computation: empty means every active electrode, that is every one that Processing analyses; leave some out, or choose others, on the probe in Results.', formal: 'The computation takes the listed electrodes, or the active ones A when the list is empty: A = { e : theta_{lo} <= MFR_{e} <= theta_{hi}, e not excluded by hand }, MFR_{e} the electrode\'s mean rate over the recording [Hz], theta_{lo} and theta_{hi} Processing\'s rate thresholds (theta_{hi} may be none). Electrodes with no variance over the span are left out.' } },
      { id: 'burst_min_fraction', name: 'Electrodes in a burst at once', unit: '', kind: 'float', range: [0.01, 0.5], step: 0.01, default: 0.05, key: 'dynamics.network_bursts.min_fraction', explain: { plain: 'How many of the active electrodes must be inside a burst of their own at the same moment for that moment to count as a burst of the whole recording: a smaller share marks more and longer bursts, a larger one only those that most of the probe takes part in. It changes the marks and the shaded stretches, not the trajectory.', formal: 'phi in (0, 1]: with n(t) the number of active electrodes inside one of their own bursts at time t (each electrode\'s bursts from Processing) and |A| the number of active electrodes, a burst of the recording is a longest stretch of the 1 ms grid on which n(t) >= ceil(phi |A|).' }, display: { factor: 100, unit: '%' } },
      { id: 'standardise', name: 'Standardise the rates', unit: '', kind: 'bool', default: false, key: 'dynamics.pca.standardise', explain: { plain: 'On: every electrode\'s rate is divided by its own spread before PCA, so quiet and busy electrodes weigh the same. Off: busy electrodes dominate.', formal: 'Z_{te} = (X_{te} - mean_{t} X_{te}) / s_{e} with s_{e} the standard deviation (ddof 1) when on; Z_{te} = X_{te} - mean_{t} X_{te} when off; PCA of Z.' } },
      { id: 'n_keep', name: 'Components kept', unit: '', kind: 'int', range: [1, 10], step: 1, default: 3, key: 'dynamics.pca.n_components', explain: { plain: 'How many principal components are kept: the axes the trajectory can be shown on, and the curves of \'Components in time\'.', formal: 'n: the scores y_{k}(t) = (U S)_{tk} are kept for k = 1, ..., n, n <= q = min(K, E), K the number of bins and E of electrodes.' }, options: [{ v: 2, label: '2' }, { v: 3, label: '3' }, { v: 5, label: '5' }] },
      { id: 'frac', name: 'Variance fraction', unit: '', kind: 'float', range: [0.5, 0.99], step: 0.01, default: 0.8, key: 'dynamics.pca.variance_fraction', explain: { plain: 'The share of variance that the eigenvalues panel marks: the number of components needed to reach it is shown there and in the trajectory\'s status.', formal: 'f in (0, 1): k^{*} = min { k : F_{k} >= f }, F_{k} = sum_{j <= k} lambda_{j} / sum_{j} lambda_{j}.' }, display: { factor: 100, unit: '%' }, options: [{ v: 0.7, label: '70 %' }, { v: 0.8, label: '80 %' }, { v: 0.9, label: '90 %' }] }],
    steps: [
      { id: 'rates', name: 'Smoothed rates', short: 'Smoothed rates', needs: [], params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'burst_min_fraction'], route: 'both', ms: 1400 },
      { id: 'pca', name: 'PCA', short: 'PCA', needs: ['rates'], params: ['standardise', 'n_keep', 'frac'], route: 'both', ms: 1600 }],
    probe: PROBE,
    views: { stages: [
      { id: 'rates', name: 'Rates', steps: ['rates'], check: 'rates', next: 'pca', guide: 'Check the rates, leave out electrodes, then go on.',
        intro: 'Turns the spikes of each electrode into a smooth firing rate, and finds the bursts of the recording.' },
      { id: 'pca', name: 'Trajectories', steps: ['pca'], check: 'overview', next: null,
        intro: 'Finds the directions along which the rates vary together, and follows the activity along them.' }] },
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side2-two', slots: { s1: 'decay', s2: 'loadings', s3: 'path', s4: 'comps' }, sizes: { root: [0.34, 0.66], g1: [0.66, 0.34] }, dims: { path: 3 } },
      { id: 'rates', title: 'Rates', arrangement: 'one', slots: { s1: 'activity' } },   // stage 1: nothing here waits for the PCA; the probe opens from Activity
      { id: 'playback', title: 'Playback', arrangement: 'two-columns', slots: { s1: 'play', s2: 'activity' }, dims: { play: 3 } },
      { id: 'playall', title: 'Playback and trajectories', min: 1, arrangement: 'side-two', slots: { s1: 'path', s2: 'play', s3: 'activity' }, sizes: { root: [0.4, 0.6], g1: [0.62, 0.38] }, dims: { path: 2, play: 3 } },
      { id: 'single', title: 'Trajectories alone', min: 1, arrangement: 'one', slots: { s1: 'path' }, dims: { path: 3 } }],
    example: null,
    time: { T: function (S) { return rec(S).T; }, unit: 's', speeds: [0.25, 0.5, 1, 2, 4, 'fit'], speed: 'fit', def: function (S) { return [0, rec(S).T]; }, minLen: 0.2, play: true,
      activity: function (S) { return rec(S).activity; },
      kinds: { window: { color: function (C) { return C.role.window; } }, burst: { color: function (C) { return C.role.bursts; } } },
      marks: function (S) { return rec(S).windows.map(function (w, i) { return { id: 'w' + (i + 1), t0: w[0], t1: w[1], kind: 'window', name: 'window ' + (i + 1) }; })
        .concat(burstList(S).map(function (b, i) { return { id: 'b' + (i + 1), t0: b[0], t1: b[1], kind: 'burst', name: 'burst ' + (i + 1) }; })); } },
    problems: function (S, found) { var out = (found || []).filter(function (q) { return q.name === 'Processing has not been run for this recording'; })   // the engine's, in the application: the way out of it
        .map(function (q) { return { id: q.id, severity: q.severity, name: q.name, line: q.line, what: q.what, why: '', fixes: [{ label: 'Open Processing (the Layouts menu), run these steps for this recording, then come back.', text: true }] }; }), P = S.params, D = rec(S), T = D.T, here = !!D.ids.length && T > 0 && !!loaded(S).active, nE = chosen(D, P.electrodes).length;   // before Processing nothing is said of electrodes or span
      if (here && nE < 2) out.push({ id: 'Too few electrodes:dynamics.electrodes', severity: 'refuse', name: 'Too few electrodes', line: nE + ' electrode' + (nE === 1 ? '' : 's') + ' chosen', cause: 'electrodes',
        what: 'PCA needs at least two electrodes; ' + nE + ' are chosen.', why: 'The rates step refuses it.', fixes: [{ label: 'Use the whole probe\'s active electrodes', patch: { electrodes: [] } }, { label: 'Or choose electrodes on the probe, in Results.', text: true }] });
      var E1 = spanEnd(P, T), L = E1 - P.span_start;
      if (here && L < 1) out.push({ id: 'Span too short:dynamics.span.start_s', severity: 'refuse', name: 'Span too short', line: P.span_start >= T ? 'it lies after the recording\'s end (' + f1(T) + ' s)' : L < 0 ? 'the span ends before it starts' : f1(L) + ' s of the recording', cause: 'span_start',
        what: 'The span runs from ' + f1(P.span_start) + ' s to ' + f1(E1) + ' s (' + (P.span_to_end ? 'the recording\'s end' : 'the span end you set, at most the recording\'s ' + FM.num(T, 2) + ' s') + '): ' + (L > 0 ? 'less than the 1 s the step needs.' : 'nothing of the recording.'),
        why: 'The rates step refuses it: a trajectory needs at least 1 s of bins.', fixes: [{ label: 'The whole recording', patch: { span_start: 0, span_to_end: true } }, { label: 'Start at ' + f1(Math.max(0, Math.floor((E1 - 5) * 10) / 10)) + ' s', patch: { span_start: Math.max(0, Math.floor((E1 - 5) * 10) / 10) } }] });
      if (nE >= 2 && P.n_keep > nE) out.push({ id: 'More components than electrodes:dynamics.pca.n_components', severity: 'refuse', name: 'More components than electrodes', line: P.n_keep + ' components from ' + nE + ' electrodes', cause: 'n_keep',
        what: 'PCA of ' + nE + ' electrodes (' + elecName(S, P.electrodes) + ') has at most ' + nE + ' components; ' + P.n_keep + ' are asked for.', why: 'The PCA step refuses it.', fixes: [{ label: 'Keep ' + Math.max(1, nE) + ' components', patch: { n_keep: Math.max(1, nE) } }, { label: 'Or choose more electrodes on the probe, in Results.', text: true }] });
      if (P.smooth_s < P.bin_s) out.push({ id: 'Smoothing narrower than a bin:dynamics.rates.smoothing_s', severity: 'advice', name: 'Smoothing narrower than a bin', line: f1(1000 * P.smooth_s) + ' ms against bins of ' + f1(1000 * P.bin_s) + ' ms', cause: 'smooth_s',
        what: 'With a smoothing width of ' + FM.num((1000 * P.smooth_s), 0) + ' ms and bins of ' + FM.num((1000 * P.bin_s), 0) + ' ms the kernel barely reaches the next bin: the rates are nearly the raw counts.', why: 'Advice: the trajectory becomes jagged and the eigenvalues\' floor rises; the run accepts it.',
        fixes: [{ label: 'Smooth over ' + FM.num((5 * P.bin_s), 2) + ' s', patch: { smooth_s: Math.min(0.5, 5 * P.bin_s) } }] });
      return out; },
    panels: [
      // ---------------------------------------------------------------- (a) the trajectory
      { id: 'path', title: 'Trajectories', shape: 'free', step: 'pca', params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'burst_min_fraction', 'standardise', 'n_keep'], dim: 3, selects: true,
        count: function (S) { var n = Object.keys(S.sel).filter(function (q) { return q[0] === 'b' || q[0] === 'w'; }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'hl', name: 'Highlighted stretches', options: [{ v: 'all', label: 'Bursts and selected windows' }, { v: 'sel', label: 'Selected only' }, { v: 'none', label: 'None' }], default: 'all' }],
        legend: pathLegend,
        status: function (S) { var Pc = S.results.pca, f = S.ran.pca.params.frac, h = Pc.held.reduce(function (a, b) { return a + b; }, 0);
          return { kind: 'ok', reason: 'The ' + Pc.nk + ' axes shown hold ' + pct(h) + ' of the variance (' + words(Pc.held, pct).join(', ') + '); ' + Pc.kstar + ' component' + (Pc.kstar === 1 ? '' : 's') + ' reach the chosen fraction of ' + pct(f) + ' (marked in Eigenvalues).' }; },
        view: function (S) { return pathSpec(S, 'path', { hl: S.view.hl }); },
        info: { result: function (S) { var R = S.results.rates, Pc = S.results.pca, h = Pc.held.reduce(function (a, b) { return a + b; }, 0), u = S.ran.pca.params.standardise ? ' sd' : ' Hz';
            var out = ['The trajectory crosses T = ' + R.K + ' bins of ' + FM.num((1000 * R.dt), 0) + ' ms over ' + spanText(R) + ' on E = ' + R.E + ' electrodes (' + elecName(S, S.ran.rates.params.electrodes) + (R.dropped ? ', ' + R.dropped + ' silent over the span left out' : '') + '); the ' + Pc.nk + ' components shown hold ' + pct(h) + ' of the variance (' + words(Pc.held, pct).join(', ') + ').'];
            if (known(Pc.inBurst) && known(Pc.outBurst)) out.push('Inside the bursts the first component averages ' + FM.num(Pc.inBurst, 1) + u + ', between them ' + FM.num(Pc.outBurst, 1) + u + ': ' + (Pc.inBurst - Pc.outBurst > 0 ? 'the excursions along PC1 are the bursts.' : 'the bursts do not stand out along PC1.'));
            return out; },
          what: { plain: 'Each electrode\'s firing rate, smoothed in time, is one coordinate: at every moment the electrodes together are one point in a space with as many axes as electrodes. PCA turns that space so that its first axes follow the directions along which the rates vary most, together; the trajectory is that point followed through time, seen on one, two or three of those axes, coloured from early (light) to late (dark); the dot in the ink colour is the playback time.',
            formal: ['x_{e}(t) is the smoothed firing rate of electrode e in time bin t (bin width dt, Gaussian smoothing of width sigma), e = 1, ..., E, t = 1, ..., T. X is the T x E matrix of the x_{e}(t) over the span, each column centred (and divided by its standard deviation when standardised). PCA is the singular value decomposition X = U S V^{T}.',
              'The trajectory is y(t) = (y_{1}(t), y_{2}(t), y_{3}(t)), y_{k}(t) = (U S)_{tk} = sum_{e} X_{te} V_{ek}; lambda_{k} = S_{kk}^{2} / (T - 1) is the variance along component k, and lambda_{k} / sum_{j} lambda_{j} the share written beside each axis. The dots are the mean of y(t) over each burst.'] },
          read: ['Excursions: the trajectory leaves the region where it rests and comes back. When the excursions fall on the highlighted bursts, the bursts are the largest coordinated change of the rates, and the first component is mostly their signature.',
            'Loops: a burst that rises along one direction and decays along another draws a loop. Loops that repeat with the same orientation mean the bursts recruit the electrodes in the same order each time; loops of changing shape or orientation mean they do not.',
            'A trajectory that stays in a blob: between bursts, or in a recording without coordinated events, the trajectory wanders in a small cloud. The rates then fluctuate without a common direction, and the components beyond the first hold mostly this noise (the eigenvalues\' decay shows how much).',
            'A slow drift: when the resting region itself moves along an axis over the recording (its colour changing along that axis), the rates change slowly, for example by a run-down or a change of state. A drift can take the first component away from the bursts.',
            READ_PATH_LIMITS],
          estimator: 'the scores U S of the singular value decomposition of the centred (or standardised) rates (numpy.linalg.svd)' + HERE_SVD, code: 'sbitool/dynamics.py rates(), pca(), interval_means()', keys: 'rates: t, electrodes, network_bursts; pca: scores, held, k_star, burst_mean',
          sources: [SRC_CY, SRC_BURSTS, SRC_OWN_JOIN, { tag: 'own', text: 'The reading of excursions, loops, blobs and drifts, and what the trajectory cannot tell.' }] } },
      // ---------------------------------------------------------------- (b) playback: the trajectory drawing itself, and the activity beside it
      { id: 'play', title: 'Playback', shape: 'free', step: 'pca', params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'standardise', 'n_keep'], dim: 3, nav: 'full', selects: true,
        more: [{ id: 'reveal', name: 'Path while playing', options: [{ v: 'shadow', label: 'Shadow' }, { v: 'trail', label: 'Trail' }], default: 'shadow' },
          { id: 'tail', name: 'Tail', options: [{ v: 0.5, label: '0.5 s' }, { v: 1, label: '1 s' }, { v: 2, label: '2 s' }, { v: 5, label: '5 s' }], default: 1 }],
        legend: function (S) { return [{ name: 'trajectory in the window, by time', color: S.C.seq(0.8), form: 'line' }, { name: 'bursts', color: S.C.role.bursts, form: 'dot' }]; },
        view: function (S) { return pathSpec(S, 'play', { window: true, tail: S.view.tail, reveal: S.view.reveal }); },
        info: { result: function (S) { var R = S.results.rates, a = S.time.a, b = S.time.b;
            var sp = S.speed === 'fit' || S.speed === undefined ? (b - a) / 8 : S.speed; return 'The window ' + f1(a) + ' to ' + f1(b) + ' s plays at ' + (S.speed === 'fit' || S.speed === undefined ? 'its fit (the window in 8 s, ' + FM.num(sp, 2) + ' s of the recording per second)' : sp + ' times real time') + ', shown as ' + (S.view.reveal === 'trail' ? 'a trail' : 'a shadow') + ' with a tail of ' + S.view.tail + ' s. The trajectory exists over ' + spanText(R) + ' (the span of the run); a window outside it shows nothing.'; },
          what: { plain: 'The trajectory as a film of the navigator\'s window: the stretch of the trajectory inside the window is drawn quietly, coloured from the window\'s start (light) to its end (dark), and the point moves along it as time advances, the last seconds behind it (the tail) drawn strong. The activity panel beside it shows the spikes, or the population rate, under a cursor at the same moment, so that each move of the point can be matched with what the electrodes do. Play and pause are on the navigator, which is the scrubber: a click inside its window moves the time there, and moving the window chooses the stretch that plays. Beside play, the speed: 0.25 to 4 times real time, or fit (the window in 8 s). Two ways to show it (Path while playing, in the more menu and on the Playback card): Shadow, the whole window\'s trajectory quiet and the recent part strong; Trail, the moving point and a trail that fades, nothing else.',
            formal: 'For the navigator\'s window [a, b] and the playback time tau in [a, b]: the stretch { y(t) : a <= t <= b } drawn quietly, the part tau - l <= t <= tau strong (l the tail), the marker at y(tau), interpolated linearly between bins; in the trail mode only the stretch tau - l <= t <= tau is drawn, fading. The axes\' range is the whole window\'s in both modes.' },
          read: ['Watch when the point leaves its resting region: if it leaves at the onset of the burst in the activity panel, the excursion is the burst. A lead or a lag between the two comes from the smoothing: a Gaussian of width sigma spreads every change over about plus or minus 2 sigma, so the trajectory starts to move before the spikes do.',
            'A short tail shows the direction of motion; a long one shows the whole loop a burst draws.',
            'With Motion off (the button at the top right), playback does not run: step it with [ and ] in the navigator, or click inside its window.',
            'What it cannot tell: each axis is stretched to its own range, so equal distances on the screen are not equal changes of rate along different axes; the speed of the point on the screen is not a speed of the rates.'],
          sources: [SRC_CY, { tag: 'own', text: 'The playback, its tail and its reading.' }] } },
      { id: 'activity', title: 'Activity', shape: 'wide', nav: 'alone', feeds: ['rates'], params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'burst_min_fraction'],
        more: [{ id: 'show', name: 'Show', options: [{ v: 'raster', label: 'Raster' }, { v: 'rate', label: 'Population rate', dis: function (S) { return !S.results.rates; }, title: 'The population rate comes with the step Smoothed rates: run it first' }], default: 'raster' }],
        tools: [OUT, WHOLE],
        legend: function (S) { var rate = S.view.show === 'rate' && S.results.rates; return [{ name: rate ? 'population rate' : 'spikes', color: rate ? S.C.accent : S.C.muted, form: 'line' }].concat(!rate && selIds(S).length ? [{ name: 'spikes of the selected electrodes', color: S.C.role.selection, form: 'line' }] : []).concat(bursts(S) ? [{ name: 'bursts', color: S.C.role.bursts, form: 'band' }] : [], [{ name: 'playback time', color: S.C.ink, form: 'line' }]); },
        draw: function (ctx, r, S, Dd) { var R = S.results.rates, D = rec(S), a = S.time.a, b = S.time.b, C = S.C, hits = [];
          // before the run: the raster of the electrodes chosen now, from the data (nothing computed); after it, the run's
          var rows = R ? R.ids : chosen(D, S.params.electrodes);
          if (R && S.view.show === 'rate') { var rg = range(R.t, a, b), i0 = rg[0], n = rg[1] - rg[0], mx = 0, k; for (k = rg[0]; k < rg[1]; k++) if (R.pop[k] > mx) mx = R.pop[k];
            var p = Dd.plot(r), A = Dd.axes(ctx, p, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: 0, hi: Math.max(1, mx * 1.08), name: 'population rate', unit: 'Hz' } }, S);
            shade(ctx, p, A, S, a, b); ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip(); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.6; ctx.beginPath(); for (k = rg[0]; k < rg[1]; k++) { if (k > i0) ctx.lineTo(A.sx(R.t[k]), A.sy(R.pop[k])); else ctx.moveTo(A.sx(R.t[k]), A.sy(R.pop[k])); } ctx.stroke(); ctx.restore();
            cursor(ctx, p, A, S); var st = Math.max(1, Math.floor(n / 80));
            for (k = 0; k < n; k += st) hits.push({ x0: A.sx(R.t[i0 + k]) - 2, x1: A.sx(R.t[i0 + Math.min(n - 1, k + st)]) + 2, y0: p.y, y1: p.y + p.h, id: 'r' + k, text: FM.num(R.t[i0 + k], 2) + ' s: ' + FM.num(R.pop[i0 + k], 2) + ' Hz' });
            return hits; }
          // the raster is the heaviest picture: it is kept, and the playback cursor is drawn over it
          var E = rows.length, p2 = Dd.plot(r), sx = null, of = [S.subject, D.trains, D.place, D.mfr, D.windows, R ? R.digest : rows.join(), a, b, r.x, r.y, r.w, r.h, S.dpr, S.font, inks(C), Object.keys(S.sel).filter(function (k) { return S.sel[k]; }).sort().join()];
          hits = keptPicture(ctx, of, function (ctx) { var hits = [], A2 = Dd.axes(ctx, p2, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: 0, hi: E, name: 'electrode, by index', unit: '' } }, S), rh = p2.h / Math.max(1, E);
          shade(ctx, p2, A2, S, a, b); ctx.save(); ctx.beginPath(); ctx.rect(p2.x, p2.y, p2.w, p2.h); ctx.clip(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.9;
          rows.forEach(function (e, row) { ctx.fillStyle = S.sel[eid(e)] ? C.role.selection : C.muted; var tr = D.trains[e], y = p2.y + p2.h - (row + 1) * rh, lo = 0, hi = tr.length; while (lo < hi) { var m = (lo + hi) >> 1; if (tr[m] < a) lo = m + 1; else hi = m; }
            for (var q = lo; q < tr.length && tr[q] <= b; q++) ctx.fillRect(A2.sx(tr[q]) - 0.5, y + Math.min(0.5, rh * 0.1), 1.1, Math.max(0.8, rh * 0.8));
            hits.push({ x0: p2.x, x1: p2.x + p2.w, y0: y, y1: y + rh, id: 'e' + e, text: 'electrode ' + e + where(D, e) + (known(D.mfr[e]) ? ', ' + FM.num(D.mfr[e], 2) + ' Hz over the recording' : '') + (S.sel[eid(e)] ? ' \u00b7 selected' : '') }); });
          ctx.restore(); return hits; });
          sx = function (t) { return p2.x + (t - a) / (b - a) * p2.w; }; cursor(ctx, p2, { sx: sx }, S); return hits; },
        info: { result: function (S) { if (lack(S, ['rate'])) return null; var R = S.results.rates, D = rec(S), a = S.time.a, b = S.time.b, n = 0, rg = range(R.t, a, b), mx = 0, tm = a;
            R.ids.forEach(function (e) { D.trains[e].forEach(function (t) { if (t >= a && t <= b) n++; }); }); for (var k = rg[0]; k < rg[1]; k++) if (R.pop[k] > mx) { mx = R.pop[k]; tm = R.t[k]; }
            return R.E + ' electrodes fire ' + n + ' spikes in ' + f1(a) + ' to ' + f1(b) + ' s; the population rate peaks at ' + FM.num(mx, 1) + ' Hz near ' + FM.num(tm, 2) + ' s.'; },
          what: { plain: 'What the electrodes in the computation do over the navigator\'s window: their spikes, one row per electrode (the raster), or their mean smoothed firing rate (the population rate), with the recording\'s bursts shaded (once Smoothed rates has run) and the playback time as a vertical line.',
            formal: 'Raster: the spike times of each chosen electrode e in [a, b]. Population rate: r(t) = (1 / E) sum_{e} x_{e}(t) [Hz], with x_{e}(t) the smoothed rate of the trajectory. Bursts: the longest stretches on which at least ceil(phi |A|) of the |A| active electrodes are inside one of their own bursts at once, phi the parameter Electrodes in a burst at once.' },
          read: ['Bursts are the shaded bands where most rows fire at once; the population rate rises with them, and the trajectory\'s excursions should follow.',
            'Rows that stay empty are electrodes with a low rate here; with standardising on, they weigh as much as the busy ones in the PCA.',
            'What it cannot tell: which electrodes drive a component (the loadings do), nor whether the bursts\' order of recruitment repeats (the trajectory\'s loops do).'],
          estimator: 'the trains as Processing holds them (sample / fs, s); the rate of the rates step; the bursts by the share of active electrodes in a burst at once', code: 'sbitool/dynamics.py rates(), network_bursts()', keys: 'rates: pop, electrodes, network_bursts',
          sources: [SRC_BURSTS, SRC_OWN_JOIN] } },
      // ---------------------------------------------------------------- (c) the eigenvalues' decay
      { id: 'decay', title: 'Eigenvalues', shape: 'free', step: 'pca', params: ['standardise', 'frac'],
        more: [{ id: 'kmax', name: 'Components shown', options: [{ v: 10, label: '10' }, { v: 30, label: '30' }, { v: 1000, label: 'All' }], default: 30 }],
        legend: function (S) { return [{ name: 'eigenvalue', color: S.C.accent, form: 'line' }, { name: 'cumulative fraction', color: S.C.accent2, form: 'line' }, { name: 'components reaching the fraction', color: S.C.ink, form: 'dot' }]; },
        draw: function (ctx, r, S, Dd) { var Pc = S.results.pca, f = S.ran.pca.params.frac, n = Math.min(Pc.lam.length, S.view.kmax), C = S.C, hits = [], k, std = S.ran.pca.params.standardise;
          var h1 = Math.round(r.h * 0.56), r1 = { x: r.x, y: r.y, w: r.w, h: h1 }, r2 = { x: r.x, y: r.y + h1, w: r.w, h: r.h - h1 };
          var lams = Pc.lam.slice(0, n).map(function (v) { return Math.max(v, Pc.lam[0] * 1e-9); }), lo = Math.pow(10, Math.floor(Math.log10(Math.min.apply(null, lams)))) / 1.6, hi = Math.pow(10, Math.ceil(Math.log10(lams[0] * 1.001))) * 1.6;
          var p1 = Dd.plot(r1, { bottom: 30 }), A1 = Dd.axes(ctx, p1, { x: { lo: 0.5, hi: n + 0.5, name: 'component k', unit: '', ticks: Dd.ticks(1, n, Math.max(3, Math.min(8, Math.floor(p1.w / 50)))).filter(function (v) { return v >= 1 && Math.round(v) === v; }) }, y: { lo: lo, hi: hi, log: true, name: TXT.lam, unit: std ? '' : TXT.hz2, fmt: function (v) { return v >= 1 ? String(Math.round(v)) : String(+v.toPrecision(1)); } } }, S);
          var p2 = Dd.plot(r2, { top: 18, bottom: 34 }), A2 = Dd.axes(ctx, p2, { x: { lo: 0.5, hi: n + 0.5, name: 'component k', unit: '', ticks: Dd.ticks(1, n, Math.max(3, Math.min(8, Math.floor(p2.w / 50)))).filter(function (v) { return v >= 1 && Math.round(v) === v; }) }, y: { lo: 0, hi: 1.06, name: 'cumulative fraction of variance', unit: '', ticks: [0, 0.5, 1] } }, S);
          ctx.save();
          ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(p2.x, A2.sy(f)); ctx.lineTo(p2.x + p2.w, A2.sy(f)); ctx.stroke();
          if (Pc.kstar <= n) { ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.7; ctx.lineWidth = 1.2; [[p1, A1], [p2, A2]].forEach(function (q) { var x = q[1].sx(Pc.kstar); ctx.beginPath(); ctx.moveTo(x, q[0].y); ctx.lineTo(x, q[0].y + q[0].h); ctx.stroke(); }); ctx.globalAlpha = 1; }
          var dot = n <= 40 ? 2.4 : 0;
          [[A1, lams, C.accent], [A2, Pc.F.slice(0, n), C.accent2]].forEach(function (q) { ctx.strokeStyle = q[2]; ctx.fillStyle = q[2]; ctx.lineWidth = 1.6; ctx.beginPath(); q[1].forEach(function (v, i) { var x = q[0].sx(i + 1), y = q[0].sy(v); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke();
            if (dot) q[1].forEach(function (v, i) { ctx.beginPath(); ctx.arc(q[0].sx(i + 1), q[0].sy(v), dot, 0, 6.2832); ctx.fill(); }); });
          if (Pc.kstar <= n) { ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(A2.sx(Pc.kstar), A2.sy(Pc.F[Pc.kstar - 1]), 4, 0, 6.2832); ctx.fill(); }
          ctx.restore();
          for (k = 0; k < n; k++) { var x0 = A1.sx(k + 0.5), x1 = A1.sx(k + 1.5);
            hits.push({ x0: x0, x1: x1, y0: r.y, y1: r.y + r.h, id: 'k' + (k + 1), text: 'PC' + (k + 1) + ': lambda = ' + Pc.lam[k].toPrecision(3) + (std ? '' : ' Hz\u00b2') + ', ' + pct(Pc.lam[k] / Pc.tot) + ' of the variance, ' + pct(Pc.F[k]) + ' with the ones before' + (k + 1 === Pc.kstar ? ' (reaches the fraction)' : '') }); }
          return hits; },
        info: { result: function (S) { var Pc = S.results.pca, f = S.ran.pca.params.frac, h = Pc.held.reduce(function (a, b) { return a + b; }, 0);
            return 'The first component holds ' + pct(Pc.lam[0] / Pc.tot) + ' of the variance; ' + Pc.kstar + ' of the ' + Pc.q + ' components are needed to reach the chosen ' + pct(f) + '; the ' + Pc.nk + ' kept hold ' + pct(h) + '.'; },
          what: { plain: 'How much of the rates\' variance each component holds, from the largest down (above, on a logarithmic axis), and how much the first k hold together (below), with the number of components that reach the chosen fraction marked.',
            formal: 'lambda_{k} = S_{kk}^{2} / (T - 1), k = 1, ..., q, in decreasing order, q = min(T, E) for T bins and E electrodes (the eigenvalues of the covariance of X); F_{k} = sum_{j <= k} lambda_{j} / sum_{j} lambda_{j}; the mark is k^{*} = min { k : F_{k} >= f }, f the chosen fraction (the horizontal line).' },
          read: ['A few components holding most of the variance (a steep drop, then a flat floor): the rates move together along few directions, and a trajectory on two or three axes shows most of what happens.' + HERE_BURSTS,
            'A flat decay (the eigenvalues fall slowly and k* is a large share of the number of components): the rates vary largely independently, a 3-D trajectory shows a small part of the variance, and its shape says little.',
            'The floor after the drop is mostly the counting noise of the spikes, smoothed: wider smoothing lowers it and narrower raises it, so k* depends on the smoothing and bin widths as much as on the activity.',
            'What it cannot tell: the variance a component holds is not its importance for a mechanism; standardising changes the decay (every electrode then weighs the same), and so does the choice of electrodes.'],
          estimator: 'eigenvalues of the covariance of the centred (or standardised) rates, ddof 1; cumulative sums over their total' + HERE_SVD, code: 'sbitool/dynamics.py pca()', keys: 'pca: lambda, cum, k_star, total',
          sources: [SRC_CY, { tag: 'own', text: 'The reading of the decay and of its floor.' }] } },
      // ---------------------------------------------------------------- (d) the loadings over the probe
      { id: 'loadings', title: 'Loadings', shape: 'square', step: 'pca', params: ['standardise', 'electrodes'],
        selects: true, tools: [OUT, WHOLE],
        // its own probe takes the picker's clicks and rectangle: the kit's selects (click sets, Shift toggles, Alt removes)
        more: [{ id: 'comp', name: 'Component', options: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(function (k) { return { v: k, label: 'PC' + k }; }), default: 1 }],
        legend: function (S) { return [{ name: 'positive loading', color: S.C.div(0.92), form: 'dot' }, { name: 'negative loading', color: S.C.div(0.08), form: 'dot' }, { name: 'not in the computation', color: S.C.hair2, form: 'dot' }]; },
        draw: function (ctx, r, S, Dd) { var Pc = S.results.pca, R = S.results.rates, k = Math.min(S.view.comp, Pc.V.length) - 1, V = Pc.V[k], C = S.C, D = rec(S), nr = D.rows, nc = D.cols, um = known(D.pitch_um), pitch = um ? D.pitch_um : 1, hits = [];
          var mx = 0; V.forEach(function (v) { if (Math.abs(v) > mx) mx = Math.abs(v); }); mx = mx || 1;
          var barW = 64, area = { x: r.x, y: r.y, w: Math.max(60, r.w - barW), h: r.h }, p = Dd.plot(area, { left: 50, bottom: 34, top: 20, right: 10 });
          var w = Math.min(p.w, p.h * nc / nr), h = w * nr / nc; p = { x: p.x + (p.w - w) / 2, y: p.y + (p.h - h) / 2, w: w, h: h };
          var bottom = (nr - 1) * pitch, ax = { lo: -0.5 * pitch, hi: (nc - 0.5) * pitch, name: um ? 'column position' : 'column', unit: um ? FM.unit(TXT.um) : '' };   // rows count downwards from the top
          if (!um) ax.ticks = whole(Dd, nc);
          var A = Dd.axes(ctx, p, { x: ax, y: { lo: -0.5 * pitch, hi: (nr - 0.5) * pitch, name: um ? 'row position' : 'row', unit: um ? FM.unit(TXT.um) : '', ticks: (um ? Dd.ticks(0, bottom, 4) : whole(Dd, nr)).map(function (u) { return bottom - u; }).reverse(), fmt: function (v) { return Dd.fmt(bottom - v, [0, 100]); } } }, S);
          var cell = w / nc, rad = Math.max(1.6, cell * 0.36), pos = {}; R.ids.forEach(function (e, j) { pos[e] = j; });
          ctx.save();
          D.ids.forEach(function (e) { var rc = D.place[e]; if (!rc) return; var x = A.sx(rc[1] * pitch), y = A.sy((nr - 1 - rc[0]) * pitch), j = pos[e];
            if (j === undefined) { ctx.fillStyle = C.hair2; ctx.beginPath(); ctx.arc(x, y, Math.max(1.2, rad * 0.45), 0, 6.2832); ctx.fill();
              if (S.sel[eid(e)]) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rad * 0.45 + 2.2, 0, 6.2832); ctx.stroke(); }
              hits.push({ x0: x - rad, x1: x + rad, y0: y - rad, y1: y + rad, id: 'e' + e, text: 'electrode ' + e + where(D, e) + ': not in the computation' }); return; }
            ctx.fillStyle = C.div(0.5 + 0.5 * V[j] / mx); ctx.beginPath(); ctx.arc(x, y, rad, 0, 6.2832); ctx.fill();
            if (S.sel[eid(e)]) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rad + 2.2, 0, 6.2832); ctx.stroke(); }
            hits.push({ x0: x - rad, x1: x + rad, y0: y - rad, y1: y + rad, id: 'e' + e, text: 'electrode ' + e + where(D, e) + ': loading on PC' + (k + 1) + ' ' + FM.num(V[j], 3) }); });
          // the colour bar: the diverging ramp from -max to +max, its quantity and its ticks
          var bp = { x: r.x + r.w - barW + 34, y: p.y + 26, w: 10, h: Math.max(40, Math.min(p.h - 30, 170)) }, n = 40;
          var ext2 = mx * 1.12;   // the bar reaches past +-max so that its end ticks sit inside it, clear of its name
          for (var s = 0; s < n; s++) { var vv = ext2 - (s + 0.5) / n * 2 * ext2; ctx.fillStyle = C.div(Math.max(0, Math.min(1, 0.5 + 0.5 * vv / mx))); ctx.fillRect(bp.x, bp.y + s * bp.h / n, bp.w, bp.h / n + 0.5); }
          ctx.restore();
          Dd.axes(ctx, { x: bp.x, y: bp.y, w: bp.w, h: bp.h }, { x: null, y: { lo: -ext2, hi: ext2, name: TXT.loading, unit: '', ticks: [-mx, 0, mx], fmt: function (v) { return v === 0 ? '0' : FM.num(v, 2); } } }, S);
          return hits; },
        info: { result: function (S) { var Pc = S.results.pca, R = S.results.rates, k = Math.min(S.view.comp, Pc.V.length) - 1, V = Pc.V[k], pos = 0, neg = 0, big = 0, at = 0;
            V.forEach(function (v, j) { if (v > 0) pos++; else if (v < 0) neg++; if (Math.abs(v) > Math.abs(big)) { big = v; at = j; } });
            return 'PC' + (k + 1) + ' (' + pct(Pc.lam[k] / Pc.tot) + ' of the variance): ' + pos + ' loadings positive, ' + neg + ' negative; the largest, ' + FM.num(big, 3) + ', on electrode ' + R.ids[at] + where(rec(S), R.ids[at]) + '.'; },
          what: { plain: 'How much each electrode weighs in the chosen component: each electrode on the probe coloured by its loading, from blue (negative) through neutral (zero) to brown (positive). Electrodes left out of the computation are small neutral dots.',
            formal: 'V_{ek}, the e-th entry of the k-th right singular vector of X (unit length: sum_{e} V_{ek}^{2} = 1), so that y_{k}(t) = sum_{e} X_{te} V_{ek}. The colour runs from -max_{e} |V_{ek}| to +max_{e} |V_{ek}|; the sign is fixed so that the loading of largest absolute value is positive.' },
          read: ['All of one sign and smooth across the probe: the electrodes move together along this component' + HERE_LOADINGS + '.',
            'Opposite signs in two areas: the rates of the two areas move against each other along this component.',
            'Weight on one or two electrodes only: the component is those electrodes\' own fluctuations. With standardising off, the electrodes with the highest rates dominate the loadings.',
            'What it cannot tell: the sign is a convention (flipping V and the scores together changes nothing); components with nearly equal eigenvalues can mix with each other when a parameter changes, so their maps are not stable; a loading is not a connection or a cause.'],
          estimator: 'the right singular vectors of the centred (or standardised) rates (numpy.linalg.svd), with the sign convention above' + HERE_SVD, code: 'sbitool/dynamics.py pca()', keys: 'pca: loadings (the first ten components); rates: electrodes',
          sources: [SRC_CY, { tag: 'own', text: 'The reading of the loadings over the probe.' }] } },
      // ---------------------------------------------------------------- (e) the components against time
      { id: 'comps', title: 'Components in time', shape: 'wide', step: 'pca', params: ['n_keep', 'standardise'], nav: 'full',
        legend: function (S) { var Pc = S.results.pca, c = S.C.cat(Math.max(2, Pc.nk)); return compNames(Pc.nk).map(function (n, k) { return { name: n + ' (' + pct(Pc.held[k]) + ')', color: c[k], form: 'line' }; }).concat([{ name: 'bursts', color: S.C.role.bursts, form: 'band' }]); },
        draw: function (ctx, r, S, Dd) { var R = S.results.rates, Pc = S.results.pca, a = S.time.a, b = S.time.b, rg = range(R.t, a, b), C = S.C, c = C.cat(Math.max(2, Pc.nk)), lo = 0, hi = 0, k, t, hits = [];
          for (t = rg[0]; t < rg[1]; t++) for (k = 0; k < Pc.nk; k++) { var v = Pc.Y[t][k]; if (v < lo) lo = v; if (v > hi) hi = v; }
          var pad = (hi - lo) * 0.06 || 1, p = Dd.plot(r), A = Dd.axes(ctx, p, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: lo - pad, hi: hi + pad, name: TXT.score, unit: S.ran.pca.params.standardise ? 'sd' : 'Hz' } }, S);
          shade(ctx, p, A, S, a, b);
          ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip(); ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(p.x, A.sy(0)); ctx.lineTo(p.x + p.w, A.sy(0)); ctx.stroke();
          for (k = Pc.nk - 1; k >= 0; k--) { ctx.strokeStyle = c[k]; ctx.lineWidth = k === 0 ? 1.7 : 1.3; ctx.beginPath(); for (t = rg[0]; t < rg[1]; t++) { var x = A.sx(R.t[t]), y = A.sy(Pc.Y[t][k]); if (t > rg[0]) ctx.lineTo(x, y); else ctx.moveTo(x, y); } ctx.stroke(); }
          ctx.restore(); cursor(ctx, p, A, S);
          var st = Math.max(1, Math.floor((rg[1] - rg[0]) / 80)); for (t = rg[0]; t < rg[1]; t += st) hits.push({ x0: A.sx(R.t[t]) - 2, x1: A.sx(R.t[Math.min(rg[1] - 1, t + st)]) + 2, y0: p.y, y1: p.y + p.h, id: 't' + t, text: FM.num(R.t[t], 2) + ' s: ' + words(Pc.Y[t], function (v, q) { return 'PC' + (q + 1) + ' ' + FM.num(v, 1); }).join(', ') });
          return hits; },
        info: { result: function (S) { var Pc = S.results.pca, R = S.results.rates, u = S.ran.pca.params.standardise ? ' sd' : ' Hz', lo = Infinity, hi = -Infinity; Pc.Y.forEach(function (y) { if (y[0] < lo) lo = y[0]; if (y[0] > hi) hi = y[0]; });
            return 'Over ' + spanText(R) + ' PC1 runs from ' + FM.num(lo, 1) + ' to ' + FM.num(hi, 1) + u + (known(Pc.inBurst) && known(Pc.outBurst) ? '; it averages ' + FM.num(Pc.inBurst, 1) + u + ' inside the bursts and ' + FM.num(Pc.outBurst, 1) + u + ' between them.' : '.'); },
          what: { plain: 'The coordinates of the trajectory, one curve per component kept, against time over the navigator\'s window, with the bursts shaded and the playback time as a vertical line.',
            formal: 'y_{k}(t_{j}) = (U S)_{jk}, k = 1, ..., n (n the components kept), at the bins\' centres t_{j} = t_{0} + (j + 1/2) dt.' },
          read: ['The trajectory unfolded in time: a component that rises at every shaded burst is a burst component; one that changes slowly across the span is a drift.',
            'The scores are in the rates\' unit (Hz) when the rates are not standardised, in standard deviations when they are.',
            'What it cannot tell: the components are uncorrelated over the span, not independent; the order of components with close eigenvalues is not stable when a parameter changes.'],
          estimator: 'the scores U S of the PCA step', code: 'sbitool/dynamics.py pca()', keys: 'pca: scores, held; rates: t',
          sources: [SRC_CY, SRC_BURSTS, { tag: 'own', text: 'The reading of the components in time.' }] } }],
    railPages: [{ kind: 'data', rows: function (S) { var D = rec(S), R0 = loaded(S), B = bursts(S), G = D.subregions, W = D.windows, none = 'not known', old = Object.keys(D.stale || {}); if (!held(R0)) return [{ head: true, k: 'The recording' }, { k: 'spikes', v: 'none here yet: run Detection and Subregions and windows in Processing first' }];
      return [{ head: true, k: 'The recording' }, { k: 'name', v: D.name || none }, { k: 'duration', v: D.T > 0 ? FM.num(D.T, 3) + ' s' : none }, { k: 'electrodes', v: D.ids.length + (R0.active ? ' (' + active(D).length + ' active: analysed in Processing' + (known(D.mfr_threshold_hz) ? ', MFR >= ' + D.mfr_threshold_hz + ' Hz' + (known(D.mfr_max_hz) ? ' and <= ' + D.mfr_max_hz + ' Hz' : '') : '') + (D.excluded ? ', ' + D.excluded + ' excluded by hand' : '') + ')' : '') },
        { k: 'spikes', v: D.ids.reduce(function (s, e) { return s + D.trains[e].length; }, 0) }, { k: 'source', v: 'the trains Processing holds' + sourceNote(S) },
        { head: true, k: 'From Processing' }].concat(old.map(function (s) { return { k: s, v: 'out of date: ' + D.stale[s].join('; ') + '. Run it again in Processing.' }; }), [{ k: 'subregions', v: G.length ? G.length + ' of ' + G[0].members.length + ' electrodes' : none }, { k: 'windows', v: W.length ? W.length + ' of ' + FM.num((W[0][1] - W[0][0]), 2) + ' s' + (known(D.W) && known(D.w_size_s) ? ' (W = ' + D.W + ' bins of ' + D.w_size_s + ' s)' : '') : none },
        { k: 'bursts', v: B ? B.list.length + ' (at least ' + B.need + ' electrodes in a burst at once)' : 'known after the step Smoothed rates' }]); } }],
    cards: [{ id: 'playback', panel: 'play', title: 'Playback', explain: { plain: 'How the playback shows the trajectory: Shadow keeps the whole window\'s trajectory quietly with the recent part strong; Trail shows only the moving point and a fading trail. The tail is how many seconds stay strong.', formal: 'At playback time tau: Shadow draws { y(t) : a <= t <= b } quietly and { y(t) : tau - l <= t <= tau } strongly; Trail draws only the latter, fading with tau - t; l the tail [s], [a, b] the navigator\'s window.' }, rows: function () { return [{ more: 'play.reveal' }, { more: 'play.tail' }]; } }],
    tourDo: { runRates: function (k, c) { c._runStage('rates'); }, runPca: function (k, c) { c._runStage('pca'); }, pickSome: function (k) { var D = rec(k.state()); if (D.subregions.length) k.select(D.subregions[0].members.map(eid), 'set'); } },
    tourOk: { rates: function (S) { return 'rates' in S.results; }, pca: function (S) { return 'pca' in S.results; }, some: function (S) { return selElec(S).length > 0; } }
  };
  // the steps' icons (20 x 20 line paths), one sentence each, their values in few words, and the settings' short names: read by the
  // kit's Settings view (the kit's README (17))
  // (what fits a lane at 1100 px: a changed setting that a `brief` does not name is counted by the kit, "+1")
  var STEP = {
    rates: { icon: 'M2.5 12.5c2.6 0 2.8-8 5-8s2.4 8 5 8 2.4-4 5-4 M4 15v2.5 M7 15v2.5 M9 15v2.5 M14 15v2.5', about: 'Smooths the spikes of each electrode into a firing rate, and finds the bursts of the recording.',
      brief: function (P) { var n = (P.electrodes || []).length; return [{ t: '\u03c3 ' + P.smooth_s + ' s', ids: ['smooth_s'] }, { t: P.span_start + (P.span_to_end ? ' s to the end' : ' to ' + P.span_end + ' s'), ids: P.span_to_end ? ['span_start', 'span_to_end'] : ['span_start', 'span_to_end', 'span_end'] }, { t: n ? n + ' electrodes' : 'active electrodes', ids: ['electrodes'] }]; } },
    pca: { icon: 'M4 3v13h13 M6.5 13c0-6 3-8.5 6-8 3 .6 2.6 5-.4 5.2-2.2.1-2.4-2.4-.6-3', about: 'Finds the few directions along which the rates vary most, together.',
      brief: function (P) { return [{ t: P.n_keep + (P.n_keep === 1 ? ' component' : ' components'), ids: ['n_keep'] }]; } } };
  var SHORT = { bin_s: 'Bin width', smooth_s: 'Smoothing (\u03c3)', span_start: 'Span start', span_to_end: 'To the recording\'s end', span_end: 'Span end', electrodes: 'Electrodes', burst_min_fraction: 'In a burst at once', standardise: 'Standardise', n_keep: 'Components kept', frac: 'Variance fraction' };
  L.steps.forEach(function (st) { Object.assign(st, STEP[st.id]); });
  L.params.forEach(function (q) { q.short = SHORT[q.id]; });
  // @illustrative
  // the steps' computation in the frame; in the application they are the engine's records
  var SIM = dynCore(chosen, spanEnd);
  var COMPUTE = { rates: function (P, data, res, ex, subject) { return SIM.rates(P, data.rec[subject], data.planted[subject].bursts); }, pca: function (P, data, res) { return refusal(P, res.rates) ? null : SIM.pca(P, res.rates); } };   // null: the cluster's job, refused the same way, brought nothing
  L.steps.forEach(function (st) { st.compute = COMPUTE[st.id]; });
  // a PCA that the engine refuses is a failed step: the kit fails a step whose `run` rejects (README (11)), and asks for `run`
  // when the step's turn comes. Only then is there one: every other run is simulated as before
  Object.defineProperty(L.steps[1], 'run', { configurable: true, enumerable: true, get: function () { var S = kit.state(), no = S && refusal(S.params, S.results.rates); return no ? function () { return Promise.reject(no); } : undefined; } });
  // @end
  L.panels.forEach(function (p) { p.pending = pending(p); });
  return L;
}
if (typeof module !== 'undefined') module.exports = { kitLayout: kitLayout };
