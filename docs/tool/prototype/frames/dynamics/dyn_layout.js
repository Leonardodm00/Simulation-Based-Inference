// The Neuronal dynamics layout (contract V13 on the kit, GD0 to GD11): the population's activity of the planted
// recording culture_01 (the one the Processing layout opens) as a trajectory in the space of its principal components.
// Everything here is CONTENT: the two run steps (rates, PCA) and their computations, the panels' drawings, their
// information and parameters, the presets, the time navigator's marks. The shell is the kit's.
// Data: KIT_DATA = dyn_data.json (dyn_data.py, from dyn_dump.js). The steps compute in the page; dyn_data.py computes
// the same with numpy / scipy, and dyn_check.js compares them (and recomputes them a third way). ASCII only.
function dynCore(D) {
  // ---------------------------------------------------------------- the electrodes chosen (Processing's selection)
  // the parameter is the list of the electrodes' indices on the probe (as Processing and the extractor number them);
  // empty (its default) means the whole probe's active electrodes (mean rate over the recording >= mfr_threshold_hz, Processing's
  // partition rule); the picker sets it to any set: a subregion, a rectangle, single electrodes. Positions in D.ids,
  // in the probe's order.
  function active() { var out = []; for (var i = 0; i < D.ids.length; i++) if (D.active[i]) out.push(D.ids[i]); return out; }
  function chosen(list) { if (!list || !list.length) return chosen(active()); var want = {}; (list || []).forEach(function (e) { want[e] = true; }); var out = []; for (var i = 0; i < D.ids.length; i++) if (want[D.ids[i]]) out.push(i); return out; }
  // ---------------------------------------------------------------- step 1: the smoothed firing rates
  // counts c_e[k] in the bins [t0 + k dt, t0 + (k+1) dt), k < K = floor(L / dt), the last bin closed (numpy.histogram);
  // x_e = gaussian_filter1d(c_e, sigma / dt) / dt [Hz], scipy's rule (radius int(4 s + 0.5), mode 'reflect'), the same
  // smoothing Processing ports (prep_core.js smooth()). Electrodes with no variance over the span are left out.
  // the span's end: the recording's end (the default), or span_end when the user sets one, never past the recording
  function spanEnd(P, TT) { return P.span_to_end ? TT : Math.min(P.span_end, TT); }
  function kernel(sb) { var r = Math.trunc(4.0 * sb + 0.5), w = [], s = 0, m; for (m = -r; m <= r; m++) { var g = Math.exp(-0.5 / (sb * sb) * m * m); w.push(g); s += g; } return { r: r, w: w.map(function (g) { return g / s; }) }; }
  function reflect(i, n) { if (n === 1) return 0; var p = 2 * n; i = ((i % p) + p) % p; return i < n ? i : p - 1 - i; }
  function rates(P) {
    var dt = P.bin_s, t0 = P.span_start, K = Math.max(0, Math.floor((spanEnd(P, D.T) - t0) / dt + 1e-9)), idx = chosen(P.electrodes), g = kernel(P.smooth_s / dt), cols = [], ids = [], keep = [], k, m;
    idx.forEach(function (i) {
      var c = new Float64Array(K), tr = D.trains[i];
      for (var q = 0; q < tr.length; q++) { var t = tr[q]; if (t < t0 || t > t0 + K * dt) continue; var b = Math.floor((t - t0) / dt);
        while (b > 0 && t < t0 + b * dt) b--; while (b < K && t >= t0 + (b + 1) * dt) b++; if (b >= K) { if (t === t0 + K * dt) b = K - 1; else continue; } c[b] += 1; }
      var x = new Float64Array(K), mu = 0, v = 0;
      for (k = 0; k < K; k++) { var a = 0; for (m = -g.r; m <= g.r; m++) a += g.w[m + g.r] * c[reflect(k + m, K)]; x[k] = a / dt; mu += x[k]; }
      mu /= K; for (k = 0; k < K; k++) v += (x[k] - mu) * (x[k] - mu);
      if (v > 0) { cols.push(x); ids.push(D.ids[i]); keep.push(i); } });
    var t = new Float64Array(K), pop = new Float64Array(K), E = cols.length;
    for (k = 0; k < K; k++) { t[k] = t0 + (k + 0.5) * dt; var s = 0; for (var e = 0; e < E; e++) s += cols[e][k]; pop[k] = E ? s / E : 0; }
    return { t: t, X: cols, ids: ids, idx: keep, dropped: idx.length - E, pop: pop, K: K, E: E, dt: dt, t0: t0, t1: t0 + K * dt };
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
    // the mean state over each burst and each window (the points of the view, linked to the navigator's marks)
    var cent = [];
    function mean(id, name, g, a, b) { var s = null, n = 0; for (t = 0; t < T; t++) { if (R.t[t] < a || R.t[t] > b) continue; if (!s) s = Y[t].map(function () { return 0; }); for (k = 0; k < nk; k++) s[k] += Y[t][k]; n++; }
      if (n) cent.push({ id: id, name: name, g: g, t0: a, t1: b, c: s.map(function (v) { return v / n; }), n: n }); }
    D.bursts.forEach(function (q, i) { mean('b' + (i + 1), 'burst ' + (i + 1), 0, q[0], q[1]); });
    D.windows.forEach(function (q, i) { mean('w' + (i + 1), 'window ' + (i + 1), 1, q[0], q[1]); });
    var inB = function (tt) { return D.bursts.some(function (q) { return tt >= q[0] && tt <= q[1]; }); }, sIn = 0, nIn = 0, sOut = 0, nOut = 0;
    for (t = 0; t < T; t++) { if (inB(R.t[t])) { sIn += Y[t][0]; nIn++; } else { sOut += Y[t][0]; nOut++; } }
    return { lam: lam, F: F, kstar: kstar, tot: tot, V: V, Y: Y, nk: nk, held: lam.slice(0, nk).map(function (l) { return l / tot; }), cent: cent, E: E, T: T, sweeps: J.sweeps,
      inBurst: nIn ? sIn / nIn : null, outBurst: nOut ? sOut / nOut : null, nIn: nIn };
  }
  return { spanEnd: spanEnd, chosen: chosen, active: active, rates: rates, pca: pca, kernel: kernel };
}

function kitLayout(kit) {
  // the subject (topbar.subject): the recording chosen in the top bar. Every function of the layout object is called
  // through use(), which points D, DC, T, ACTIVE and SUBOF at the subject found in its arguments (S.subject, the
  // fifth argument of a step's compute, or kit.state().subject), so that the content below reads one recording.
  var D0 = kit.data, RECS = D0.recs, CORES = {}, cur = null, D, DC, T, ACTIVE, SUBOF;
  function use(name) { if (!RECS[name]) name = D0.order[0]; if (name === cur) return; cur = name; D = RECS[name]; DC = CORES[name] || (CORES[name] = dynCore(D)); T = D.T;
    ACTIVE = DC.active(); SUBOF = {}; D.subregions.forEach(function (sb, k) { sb.members.forEach(function (e) { SUBOF[e] = k + 1; }); }); }
  use(D0.order[0]);
  function pick(args) { for (var i = 0; i < args.length; i++) { var a = args[i]; if (typeof a === 'string' && RECS[a]) return a;
    if (a && typeof a === 'object' && typeof a.subject === 'string') return a.subject; if (a && typeof a.state === 'function' && !a.setState) { var st = a.state(); if (st && st.subject) return st.subject; } } return null; }
  function wrap(o, depth) { if (depth > 6 || !o || typeof o !== 'object') return o;
    Object.keys(o).forEach(function (k) { var v = o[k]; if (typeof v === 'function') o[k] = (function (f) { return function () { var sj = pick(arguments); if (sj) use(sj); return f.apply(this, arguments); }; })(v); else if (v && typeof v === 'object' && k !== 'model') wrap(v, depth + 1); });
    return o; }
  // the words written on the pictures, in ONE place (U7; the kit's formatter will take them over): units with the
  // micro sign, subscripts and powers as the information panels write them
  var TXT = { um: '\u00b5m', lam: 'eigenvalue \u03bb\u2096', hz2: 'Hz\u00b2', score: 'score y\u2096', loading: 'loading V\u2091\u2096', sub: function (k) { return 'S' + k; } };
  function f1(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function pct(v) { return (100 * v).toFixed(1) + '\u00a0%'; }
  // a set of electrodes in words: the whole probe's active electrodes, a subregion, or a count
  function elecName(list) { if (!list || !list.length) return 'the whole probe\'s active electrodes'; var L = (list || []).slice().sort(function (a, b) { return a - b; }), key = L.join(',');
    if (key === ACTIVE.join(',')) return 'the whole probe\'s active electrodes';
    for (var k = 0; k < D.subregions.length; k++) if (D.subregions[k].members.slice().sort(function (a, b) { return a - b; }).join(',') === key) return TXT.sub(k + 1);
    return L.length === 1 ? 'one chosen electrode' : L.length + ' chosen electrodes'; }
  // ================================================================ THE PROBE PICKER (D-244 point 6)
  // ONE place, to be replaced by the kit's kit_probe.js when it exists: Processing's picker (proc_layout.js drawProbe,
  // PICK_ACTIONS, the popovers "picker" and "regions"), matched in look and behaviour. Every electrode a cell; ONE
  // solid outline whose colour is its status (in the computation --ok, active but left out --line, below the rate
  // threshold --muted); the selected ones with the thicker ink square; an electrode of subregion j a filled dot in
  // the j-th colour of the kit's set, one in no subregion the small neutral dot; while a subregion is hovered (its row
  // in the regions list) its dots are ringed in ink and the others dimmed. The selection is the kit's ONE selection
  // (ids 'e<electrode>'), so the picker of Activity, of Trajectories and of Loadings, and Loadings' own probe, are
  // one state. "Use for the computation" writes it to the parameter dynamics.electrodes.
  function eid(e) { return 'e' + e; }
  function selElec(S) { var out = []; D.ids.forEach(function (e) { if (S.sel[eid(e)]) out.push(e); }); return out; }
  function selIds(S) { return Object.keys(S.sel || {}).filter(function (k) { return /^e\d+$/.test(k); }); }
  function allIds() { return D.ids.map(eid); }
  function regColors(S, n) { return S.C.cat(Math.max(2, n || 9)); }
  function hovReg(S) { var h = S.hov; return typeof h === 'string' && /^r\d+$/.test(h) ? +h.slice(1) - 1 : null; }
  function probeGeo(r, Pn) { var cs = Math.max(4, Math.floor(Math.min((r.w - 8) / Pn, (r.h - 8) / Pn))); return { cs: cs, x0: r.x + Math.floor((r.w - cs * Pn) / 2), y0: r.y + Math.floor((r.h - cs * Pn) / 2) }; }
  var PSTATUS = { ok: 'in the computation', out: 'active, left out', below: 'below the rate threshold' };
  function elecStatus(S) { var on = {}, st = {}; DC.chosen(S.params.electrodes).forEach(function (i) { on[D.ids[i]] = true; });
    D.ids.forEach(function (e, i) { st[e] = on[e] ? 'ok' : D.active[i] ? 'out' : 'below'; }); return st; }
  function drawPicker(ctx, r, S) {
    var g = probeGeo(r, D.patch), cs = g.cs, C = S.C, cols = regColors(S, D.subregions.length), hr = hovReg(S), st = elecStatus(S), hits = [];
    D.ids.forEach(function (e, i) { var rc = D.coords[i], x = g.x0 + rc[1] * cs, y = g.y0 + rc[0] * cs, j = SUBOF[e] ? SUBOF[e] - 1 : -1;
      ctx.save(); ctx.strokeStyle = { ok: C.ok, out: C.line, below: C.muted }[st[e]]; ctx.lineWidth = 1.2; ctx.strokeRect(x + 1.5, y + 1.5, cs - 3, cs - 3); ctx.restore();
      if (S.sel[eid(e)]) { ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 2.5; ctx.strokeRect(x - 0.5, y - 0.5, cs + 1, cs + 1); ctx.restore(); }
      var on = hr !== null && j === hr, dim = hr !== null && !on, rad = j < 0 ? Math.max(1.1, cs * 0.08) : Math.max(1.6, cs * 0.168);
      ctx.save(); ctx.globalAlpha = dim ? 0.28 : 1; ctx.fillStyle = j < 0 ? C.muted : cols[j % cols.length]; ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, rad, 0, 6.283185307); ctx.fill();
      if (on) { ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, rad + 2.2, 0, 6.283185307); ctx.stroke(); }
      ctx.restore();
      hits.push({ x0: x, y0: y, x1: x + cs, y1: y + cs, id: eid(e), text: 'electrode ' + e + (j >= 0 ? ' \u00b7 ' + TXT.sub(j + 1) : '') + ' \u00b7 ' + PSTATUS[st[e]] + (S.sel[eid(e)] ? ' \u00b7 selected' : '') }); });
    return hits; }
  function regionRows(S) { var cols = regColors(S, D.subregions.length);
    return D.subregions.map(function (sb, j) { return { id: 'r' + (j + 1), color: cols[j % cols.length], name: TXT.sub(j + 1), value: String(sb.members.length), hoverId: 'r' + (j + 1), selectIds: sb.members.map(eid) }; }); }
  var PICK_TOOL = { id: 'pick', icon: 'probe', label: 'Choose electrodes', opens: 'picker' };
  var PICK_ACTIONS = [
    { id: 'all', label: 'All', do: function (k) { k.select(allIds(), 'set'); } },
    { id: 'clear', label: 'Clear', do: function (k) { k.select(selIds(k.state()), 'remove'); } },
    { id: 'invert', label: 'Invert', do: function (k) { var S = k.state(), cur = selIds(S); k.select(allIds().filter(function (q) { return cur.indexOf(q) < 0; }), 'set'); } },
    { id: 'use', label: 'Use for the computation', title: 'Writes the selected electrodes to the parameter Electrodes (dynamics.electrodes)', dis: function (S) { return selElec(S).length < 2; }, do: function (k) { k.setParam('electrodes', selElec(k.state())); } },
    { id: 'whole', label: 'Whole probe', title: 'Every active electrode in the computation (the parameter\u2019s default, an empty list)', dis: function (S) { return !(S.params.electrodes || []).length; }, do: function (k) { k.setParam('electrodes', []); } }];
  var PICK_POPOVERS = [
    { id: 'picker', title: 'Electrodes', width: 212, tools: [{ id: 'regions', icon: 'regions', label: 'Regions', opens: 'regions' }],
      blocks: [{ kind: 'text', text: function (S) { return selIds(S).length + ' of ' + D.ids.length + ' electrodes \u00b7 ' + DC.chosen(S.params.electrodes).length + ' in use'; } },
        { kind: 'canvas', height: function (S, w) { return Math.min(188, w); }, selects: true, draw: function (ctx, r, S) { return drawPicker(ctx, r, S); }, click: function (id, k) { if (id && /^e\d+$/.test(id)) k.select([id], 'toggle'); } },
        { kind: 'actions', buttons: PICK_ACTIONS }] },
    { id: 'regions', title: 'Regions', width: 176,
      blocks: [{ kind: 'list', rows: function (S) { return regionRows(S); } },
        { kind: 'text', text: function () { return D.ids.filter(function (e) { return !SUBOF[e]; }).length + ' in no subregion'; } }] }];
  // ================================================================ end of the probe picker
  function spanText(R) { return f1(R.t0) + ' to ' + f1(R.t1) + ' s'; }
  // the bins of a step's time grid inside [a, b]
  function range(t, a, b) { var i0 = 0, i1 = t.length; while (i0 < t.length && t[i0] < a) i0++; while (i1 > i0 && t[i1 - 1] > b) i1--; return [i0, i1]; }
  function inBursts(tt) { for (var i = 0; i < D.bursts.length; i++) if (tt >= D.bursts[i][0] && tt <= D.bursts[i][1]) return true; return false; }
  // shaded intervals (the bursts always; the windows when selected) behind a time plot, in the navigator's colours
  function shade(ctx, p, A, S, a, b) { var C = S.C; ctx.save();
    D.bursts.forEach(function (q, i) { if (q[1] < a || q[0] > b) return; var x0 = Math.max(p.x, A.sx(q[0])), x1 = Math.min(p.x + p.w, A.sx(q[1])); ctx.globalAlpha = S.sel['b' + (i + 1)] ? 0.32 : 0.16; ctx.fillStyle = C.accent3; ctx.fillRect(x0, p.y, Math.max(1, x1 - x0), p.h); });
    D.windows.forEach(function (q, i) { if (!S.sel['w' + (i + 1)] || q[1] < a || q[0] > b) return; var x0 = Math.max(p.x, A.sx(q[0])), x1 = Math.min(p.x + p.w, A.sx(q[1])); ctx.globalAlpha = 0.14; ctx.fillStyle = C.muted; ctx.fillRect(x0, p.y, Math.max(1, x1 - x0), p.h); });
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
    var Rr = S.results.rates, Pc = S.results.pca, C = S.C, paths = [], pts, i;
    var groups = [{ name: 'bursts', color: C.accent3 }], W = PATH_W;
    function stretch(a, b, col, name, times) { var r = range(Rr.t, a, b); if (r[1] - r[0] < 2) return; var c = [], t = []; for (var k = Math.max(0, r[0] - 1); k < Math.min(Rr.K, r[1] + 1); k++) { c.push(Pc.Y[k]); t.push(Rr.t[k]); } for (var n = 0; n < 2; n++) paths.push({ c: c, t: t, name: name, color: col, width: times > 2 ? W * 1.4 : W, marker: false }); }
    function asPt(q) { return { c: q.c, g: q.g, id: q.id, name: q.name + ', ' + f1(q.t0) + ' to ' + f1(q.t1) + ' s', t0: q.t0, t1: q.t1 }; }
    var base = { comps: compNames(Pc.nk).map(function (n, k) { return n + ' \u00b7 ' + pct(Pc.held[k]); }), held: null, groups: groups, density: null, field: null };
    if (opts.window) {
      var a = S.time.a, b = S.time.b, r = range(Rr.t, a, b), i0 = Math.max(0, r[0] - 1), i1 = Math.min(Rr.K, r[1] + 1);
      if (i1 - i0 >= 2) paths.push({ c: Pc.Y.slice(i0, i1), t: Array.prototype.slice.call(Rr.t, i0, i1), name: 'path', color: 'time', width: W, reveal: opts.reveal || 'shadow' });
      pts = Pc.cent.filter(function (q) { return q.g === 0 && q.t1 >= a && q.t0 <= b; }).map(asPt);
      return Object.assign(base, { key: key + ':' + S.ran.rates.at + ':' + S.ran.pca.at + ':' + a.toFixed(3) + ':' + b.toFixed(3), pts: pts, paths: paths, tail: opts.tail });
    }
    paths.push({ c: Pc.Y, t: Array.prototype.slice.call(Rr.t), name: 'path', color: 'time', width: W });
    if (opts.hl !== 'none') {
      D.bursts.forEach(function (q, i2) { var on = S.sel['b' + (i2 + 1)]; if (opts.hl === 'all' || on) stretch(q[0], q[1], C.accent3, 'burst ' + (i2 + 1), on ? 4 : 2); });
      D.windows.forEach(function (q, i2) { if (S.sel['w' + (i2 + 1)]) stretch(q[0], q[1], C.muted, 'window ' + (i2 + 1), 3); });
    }
    pts = Pc.cent.filter(function (q) { return q.g === 0; }).map(asPt);
    return Object.assign(base, { key: key + ':' + S.ran.rates.at + ':' + S.ran.pca.at, pts: pts, paths: paths, tail: 0 });
  }
  var pathLegend = function (S) { return [{ name: 'trajectory, by time', color: S.C.seq(0.8), form: 'line' }, { name: 'bursts', color: S.C.accent3, form: 'line' }, { name: 'playback time', color: S.C.ink, form: 'dot' }]; };
  var READ_PATH_LIMITS = 'What the trajectory cannot tell: PCA is linear and keeps the directions of largest variance, which need not be those that matter for a mechanism; a component is a weighted sum of electrodes, not a neuron, a population or a mechanism; distances along an axis that holds little variance mean little; and the shape of the trajectory changes with the bin and smoothing widths, with standardising and with which electrodes are in.';
  var SRC_CY = { tag: 'abstract', doi: '10.1038/nn.3776', text: 'Cunningham and Yu 2014, Nature Neuroscience, doi:10.1038/nn.3776: dimensionality reduction of the activity of a population, of which the PCA of smoothed firing rates is the simplest form (read in its abstract only).' };
  var SRC_BURSTS = { tag: 'docs', text: 'The bursts of each electrode: Processing\'s MaxInterval detector at its defaults (frames/shared/bursts.md).' };
  var SRC_OWN_JOIN = { tag: 'own', text: 'The recording\'s bursts joined from the electrodes\' bursts (an interval in which at least ' + Math.round(100 * D.burst_share) + ' % of the active electrodes are inside one of their own bursts at once): the frame\'s own rule.' };

  return wrap({
    id: 'dynamics', name: 'Neuronal dynamics', section: 'dynamics', configPath: 'project/sbitool.json',
    topbar: { subject: { name: 'Recording', default: D0.order[0], options: D0.order.map(function (n) { return { id: n, name: n }; }) }, items: [], links: [{ label: 'Processing', href: 'Processing.dc.html', title: 'Back to the Processing layout' }] },
    model: D0.model,
    params: [
      { id: 'bin_s', name: 'Bin width', unit: 's', kind: 'float', range: [0.005, 0.1], step: 0.005, default: 0.02, key: 'dynamics.rates.bin_s', options: [{ v: 0.01, label: '0.01 s' }, { v: 0.02, label: '0.02 s' }, { v: 0.05, label: '0.05 s' }] },
      { id: 'smooth_s', name: 'Smoothing width (\u03c3)', unit: 's', kind: 'float', range: [0.01, 0.5], step: 0.01, default: 0.1, key: 'dynamics.rates.smoothing_s', options: [{ v: 0.05, label: '0.05 s' }, { v: 0.1, label: '0.1 s' }, { v: 0.2, label: '0.2 s' }] },
      { id: 'span_start', name: 'Span start', unit: 's', kind: 'float', range: [0, 299], step: 0.1, default: 0, key: 'dynamics.span.start_s', options: [{ v: 0, label: '0 s' }, { v: 5, label: '5 s' }, { v: 10, label: '10 s' }] },
      { id: 'span_to_end', name: 'Span to the recording\'s end', unit: '', kind: 'bool', default: true, key: 'dynamics.span.to_end' },
      { id: 'span_end', name: 'Span end (when not to the end)', unit: 's', kind: 'float', range: [1, 300], step: 0.1, default: 20, key: 'dynamics.span.end_s', options: [{ v: 10, label: '10 s' }, { v: 20, label: '20 s' }, { v: 30, label: '30 s' }] },
      { id: 'electrodes', name: 'Electrodes', unit: '', kind: 'ids', noun: 'electrodes', noun1: 'electrode', default: [], key: 'dynamics.electrodes' },
      { id: 'standardise', name: 'Standardise the rates', unit: '', kind: 'bool', default: false, key: 'dynamics.pca.standardise' },
      { id: 'n_keep', name: 'Components kept', unit: '', kind: 'int', range: [1, 10], step: 1, default: 3, key: 'dynamics.pca.n_components', options: [{ v: 2, label: '2' }, { v: 3, label: '3' }, { v: 5, label: '5' }] },
      { id: 'frac', name: 'Variance fraction', unit: '', kind: 'float', range: [0.5, 0.99], step: 0.01, default: 0.8, key: 'dynamics.pca.variance_fraction', options: [{ v: 0.7, label: '0.7' }, { v: 0.8, label: '0.8' }, { v: 0.9, label: '0.9' }] }],
    steps: [
      { id: 'rates', name: 'Smoothed rates', short: 'Smoothed rates', needs: [], params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes'], route: 'both', ms: 1400,
        compute: function (P) { return DC.rates(P); } },
      { id: 'pca', name: 'PCA', short: 'PCA', needs: ['rates'], params: ['standardise', 'n_keep', 'frac'], route: 'both', ms: 1600,
        compute: function (P, data, res) { return DC.pca(P, res.rates); } }],
    popovers: PICK_POPOVERS,
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side2-two', slots: { s1: 'decay', s2: 'loadings', s3: 'path', s4: 'comps' }, sizes: { root: [0.34, 0.66], g1: [0.66, 0.34] }, dims: { path: 3 } },
      { id: 'playback', title: 'Playback', arrangement: 'two-columns', slots: { s1: 'play', s2: 'activity' }, dims: { play: 3 } },
      { id: 'playall', title: 'Playback and trajectories', min: 1, arrangement: 'side-two', slots: { s1: 'path', s2: 'play', s3: 'activity' }, sizes: { root: [0.4, 0.6], g1: [0.62, 0.38] }, dims: { path: 2, play: 3 } },
      { id: 'single', title: 'Trajectories alone', min: 1, arrangement: 'one', slots: { s1: 'path' }, dims: { path: 3 } }],
    example: null,
    time: { T: function () { return T; }, unit: 's', speeds: [0.25, 0.5, 1, 2, 4, 'fit'], speed: 'fit', def: function () { return [0, T]; }, minLen: 0.2, play: true,
      activity: function () { return D.act; },
      kinds: { window: { color: function (C) { return C.muted; } }, burst: { color: function (C) { return C.accent3; } } },
      marks: function () { return D.windows.map(function (w, i) { return { id: 'w' + (i + 1), t0: w[0], t1: w[1], kind: 'window', name: 'window ' + (i + 1) }; })
        .concat(D.bursts.map(function (b, i) { return { id: 'b' + (i + 1), t0: b[0], t1: b[1], kind: 'burst', name: 'burst ' + (i + 1) }; })); } },
    problems: function (S) { var out = [], P = S.params, nE = DC.chosen(P.electrodes).length;
      if (nE < 2) out.push({ id: 'no-electrodes', severity: 'refuse', name: 'Too few electrodes', line: nE + ' electrode' + (nE === 1 ? '' : 's') + ' chosen', cause: 'electrodes',
        what: 'PCA needs at least two electrodes; ' + nE + ' are chosen.', why: 'The rates step refuses it.', fixes: [{ label: 'Use the whole probe\'s active electrodes', patch: { electrodes: [] } }, { label: 'Or choose electrodes with the probe tool of the trajectory or of the loadings.', text: true }] });
      var E1 = DC.spanEnd(P, T), L = E1 - P.span_start;
      if (L < 1) out.push({ id: 'span-empty', severity: 'refuse', name: 'Span too short', line: L > 0 ? f1(L) + ' s of the recording' : 'it lies after the recording\'s end (' + f1(T) + ' s)', cause: 'span_start',
        what: 'The span runs from ' + f1(P.span_start) + ' s to ' + f1(E1) + ' s (' + (P.span_to_end ? 'the recording\'s end' : 'the span end you set, at most the recording\'s ' + T.toFixed(2) + ' s') + '): ' + (L > 0 ? 'less than the 1 s the step needs.' : 'nothing of the recording.'),
        why: 'The rates step refuses it: a trajectory needs at least 1 s of bins.', fixes: [{ label: 'The whole recording', patch: { span_start: 0, span_to_end: true } }, { label: 'Start at ' + f1(Math.max(0, Math.floor((E1 - 5) * 10) / 10)) + ' s', patch: { span_start: Math.max(0, Math.floor((E1 - 5) * 10) / 10) } }] });
      if (nE >= 2 && P.n_keep > nE) out.push({ id: 'too-few-electrodes', severity: 'refuse', name: 'More components than electrodes', line: P.n_keep + ' components from ' + nE + ' electrodes', cause: 'n_keep',
        what: 'PCA of ' + nE + ' electrodes (' + elecName(P.electrodes) + ') has at most ' + nE + ' components; ' + P.n_keep + ' are asked for.', why: 'The PCA step refuses it.', fixes: [{ label: 'Keep ' + Math.max(1, nE) + ' components', patch: { n_keep: Math.max(1, nE) } }, { label: 'Or choose more electrodes with the probe tool.', text: true }] });
      if (P.smooth_s < P.bin_s) out.push({ id: 'smooth-below-bin', severity: 'advice', name: 'Smoothing narrower than a bin', line: f1(1000 * P.smooth_s) + ' ms against bins of ' + f1(1000 * P.bin_s) + ' ms', cause: 'smooth_s',
        what: 'With a smoothing width of ' + (1000 * P.smooth_s).toFixed(0) + ' ms and bins of ' + (1000 * P.bin_s).toFixed(0) + ' ms the kernel barely reaches the next bin: the rates are nearly the raw counts.', why: 'Advice: the trajectory becomes jagged and the eigenvalues\' floor rises; the run accepts it.',
        fixes: [{ label: 'Smooth over ' + (5 * P.bin_s).toFixed(2) + ' s', patch: { smooth_s: Math.min(0.5, 5 * P.bin_s) } }] });
      return out; },
    panels: [
      // ---------------------------------------------------------------- (a) the trajectory
      { id: 'path', title: 'Trajectories', shape: 'free', step: 'pca', params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'standardise', 'n_keep'], dim: 3, selects: true,
        tools: [PICK_TOOL], companions: ['picker', 'regions'],
        count: function (S) { var n = Object.keys(S.sel).filter(function (q) { return q[0] === 'b' || q[0] === 'w'; }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'hl', name: 'Highlighted stretches', options: [{ v: 'all', label: 'Bursts and selected windows' }, { v: 'sel', label: 'Selected only' }, { v: 'none', label: 'None' }], default: 'all' }],
        legend: pathLegend,
        status: function (S) { var Pc = S.results.pca, f = S.ran.pca.params.frac, h = Pc.held.reduce(function (a, b) { return a + b; }, 0);
          return { kind: 'ok', reason: 'The ' + Pc.nk + ' axes shown hold ' + pct(h) + ' of the variance (' + Pc.held.map(pct).join(', ') + '); ' + Pc.kstar + ' component' + (Pc.kstar === 1 ? '' : 's') + ' reach the chosen fraction of ' + pct(f) + ' (marked in Eigenvalues).' }; },
        view: function (S) { return pathSpec(S, 'path', { hl: S.view.hl }); },
        info: { result: function (S) { var R = S.results.rates, Pc = S.results.pca, h = Pc.held.reduce(function (a, b) { return a + b; }, 0), u = S.ran.pca.params.standardise ? ' sd' : ' Hz';
            var out = ['The trajectory crosses T = ' + R.K + ' bins of ' + (1000 * R.dt).toFixed(0) + ' ms over ' + spanText(R) + ' on E = ' + R.E + ' electrodes (' + elecName(S.ran.rates.params.electrodes) + (R.dropped ? ', ' + R.dropped + ' silent over the span left out' : '') + '); the ' + Pc.nk + ' components shown hold ' + pct(h) + ' of the variance (' + Pc.held.map(pct).join(', ') + ').'];
            if (Pc.nIn) out.push('Inside the bursts the first component averages ' + Pc.inBurst.toFixed(1) + u + ', between them ' + Pc.outBurst.toFixed(1) + u + ': ' + (Pc.inBurst - Pc.outBurst > 0 ? 'the excursions along PC1 are the bursts.' : 'the bursts do not stand out along PC1.'));
            return out; },
          what: { plain: 'Each electrode\'s firing rate, smoothed in time, is one coordinate: at every moment the electrodes together are one point in a space with as many axes as electrodes. PCA turns that space so that its first axes follow the directions along which the rates vary most, together; the trajectory is that point followed through time, seen on one, two or three of those axes, coloured from early (light) to late (dark); the dot in the ink colour is the playback time.',
            formal: ['x_{e}(t) is the smoothed firing rate of electrode e in time bin t (bin width dt, Gaussian smoothing of width sigma), e = 1, ..., E, t = 1, ..., T. X is the T x E matrix of the x_{e}(t) over the span, each column centred (and divided by its standard deviation when standardised). PCA is the singular value decomposition X = U S V^{T}.',
              'The trajectory is y(t) = (y_{1}(t), y_{2}(t), y_{3}(t)), y_{k}(t) = (U S)_{tk} = sum_{e} X_{te} V_{ek}; lambda_{k} = S_{kk}^{2} / (T - 1) is the variance along component k, and lambda_{k} / sum_{j} lambda_{j} the share written beside each axis. The dots are the mean of y(t) over each burst and each window.'] },
          read: ['Excursions: the trajectory leaves the region where it rests and comes back. When the excursions fall on the highlighted bursts, the bursts are the largest coordinated change of the rates, and the first component is mostly their signature.',
            'Loops: a burst that rises along one direction and decays along another draws a loop. Loops that repeat with the same orientation mean the bursts recruit the electrodes in the same order each time; loops of changing shape or orientation mean they do not.',
            'A trajectory that stays in a blob: between bursts, or in a recording without coordinated events, the trajectory wanders in a small cloud. The rates then fluctuate without a common direction, and the components beyond the first hold mostly this noise (the eigenvalues\' decay shows how much).',
            'A slow drift: when the resting region itself moves along an axis over the recording (its colour changing along that axis), the rates change slowly, for example by a run-down or a change of state. A drift can take the first component away from the bursts.',
            READ_PATH_LIMITS],
          estimator: 'the scores of the centred (or standardised) rates on the eigenvectors of their covariance, diagonalised by the cyclic Jacobi method in the page; the reference, numpy.linalg.svd in dyn_data.py, agrees to 1e-8', code: 'dyn_layout.js dynCore().rates(), dynCore().pca()', keys: 'rates.t, X, ids, K, E; pca.Y, held, lam, F, kstar, V, cent',
          sources: [SRC_CY, SRC_BURSTS, SRC_OWN_JOIN, { tag: 'own', text: 'The reading of excursions, loops, blobs and drifts, and what the trajectory cannot tell.' }] } },
      // ---------------------------------------------------------------- (b) playback: the trajectory drawing itself, and the activity beside it
      { id: 'play', title: 'Playback', shape: 'free', step: 'pca', params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes', 'standardise', 'n_keep'], dim: 3, nav: 'full', selects: true,
        more: [{ id: 'reveal', name: 'Path while playing', options: [{ v: 'shadow', label: 'Shadow' }, { v: 'trail', label: 'Trail' }], default: 'shadow' },
          { id: 'tail', name: 'Tail', options: [{ v: 0.5, label: '0.5 s' }, { v: 1, label: '1 s' }, { v: 2, label: '2 s' }, { v: 5, label: '5 s' }], default: 1 }],
        legend: function (S) { return [{ name: 'trajectory in the window, by time', color: S.C.seq(0.8), form: 'line' }, { name: 'bursts', color: S.C.accent3, form: 'dot' }]; },
        view: function (S) { return pathSpec(S, 'play', { window: true, tail: S.view.tail, reveal: S.view.reveal }); },
        info: { result: function (S) { var R = S.results.rates, a = S.time.a, b = S.time.b;
            var sp = S.speed === 'fit' || S.speed === undefined ? (b - a) / 8 : S.speed; return 'The window ' + f1(a) + ' to ' + f1(b) + ' s plays at ' + (S.speed === 'fit' || S.speed === undefined ? 'its fit (the window in 8 s, ' + sp.toFixed(2) + ' s of the recording per second)' : sp + ' times real time') + ', shown as ' + (S.view.reveal === 'trail' ? 'a trail' : 'a shadow') + ' with a tail of ' + S.view.tail + ' s. The trajectory exists over ' + spanText(R) + ' (the span of the run); a window outside it shows nothing.'; },
          what: { plain: 'The trajectory as a film of the navigator\'s window: the stretch of the trajectory inside the window is drawn quietly, coloured from the window\'s start (light) to its end (dark), and the point moves along it as time advances, the last seconds behind it (the tail) drawn strong. The activity panel beside it shows the spikes, or the population rate, under a cursor at the same moment, so that each move of the point can be matched with what the electrodes do. Play and pause are on the navigator, which is the scrubber: a click inside its window moves the time there, and moving the window chooses the stretch that plays. Beside play, the speed: 0.25 to 4 times real time, or fit (the window in 8 s). Two ways to show it (Path while playing, in the more menu and on the Playback card): Shadow, the whole window\'s trajectory quiet and the recent part strong; Trail, the moving point and a trail that fades, nothing else.',
            formal: 'For the navigator\'s window [a, b] and the playback time tau in [a, b]: the stretch { y(t) : a <= t <= b } drawn quietly, the part tau - l <= t <= tau strong (l the tail), the marker at y(tau), interpolated linearly between bins; in the trail mode only the stretch tau - l <= t <= tau is drawn, fading. The axes\' range is the whole window\'s in both modes.' },
          read: ['Watch when the point leaves its resting region: if it leaves at the onset of the burst in the activity panel, the excursion is the burst. A lead or a lag between the two comes from the smoothing: a Gaussian of width sigma spreads every change over about plus or minus 2 sigma, so the trajectory starts to move before the spikes do.',
            'A short tail shows the direction of motion; a long one shows the whole loop a burst draws.',
            'With Motion off (Settings), playback does not run: step it with [ and ] in the navigator, or click inside its window.',
            'What it cannot tell: each axis is stretched to its own range, so equal distances on the screen are not equal changes of rate along different axes; the speed of the point on the screen is not a speed of the rates.'],
          sources: [SRC_CY, { tag: 'own', text: 'The playback, its tail and its reading.' }] } },
      { id: 'activity', title: 'Activity', shape: 'wide', feeds: ['rates'], params: ['bin_s', 'smooth_s', 'span_start', 'span_to_end', 'span_end', 'electrodes'],
        tools: [PICK_TOOL], companions: ['picker', 'regions'],
        more: [{ id: 'show', name: 'Show', options: [{ v: 'raster', label: 'Raster' }, { v: 'rate', label: 'Population rate', dis: function (S) { return !S.results.rates; }, title: 'The population rate comes with the step Smoothed rates: run it first' }], default: 'raster' }],
        legend: function (S) { var rate = S.view.show === 'rate' && S.results.rates; return [{ name: rate ? 'population rate' : 'spikes', color: rate ? S.C.accent : S.C.muted, form: 'line' }].concat(!rate && selIds(S).length ? [{ name: 'spikes of the selected electrodes', color: S.C.accent, form: 'line' }] : []).concat([{ name: 'bursts', color: S.C.accent3, form: 'band' }, { name: 'playback time', color: S.C.ink, form: 'line' }]); },
        draw: function (ctx, r, S, Dd) { var R = S.results.rates, a = S.time.a, b = S.time.b, C = S.C, hits = [];
          // before the run: the raster of the electrodes chosen now, from the data (nothing computed); after it, the run's
          var rows = R ? R.idx : DC.chosen(S.params.electrodes);
          if (R && S.view.show === 'rate') { var rg = range(R.t, a, b), xs = [], ys = [], mx = 0, k; for (k = rg[0]; k < rg[1]; k++) { xs.push(R.t[k]); ys.push(R.pop[k]); if (R.pop[k] > mx) mx = R.pop[k]; }
            var p = Dd.plot(r), A = Dd.axes(ctx, p, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: 0, hi: Math.max(1, mx * 1.08), name: 'population rate', unit: 'Hz' } }, S);
            shade(ctx, p, A, S, a, b); ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip(); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.6; ctx.beginPath(); xs.forEach(function (x, i) { if (i) ctx.lineTo(A.sx(x), A.sy(ys[i])); else ctx.moveTo(A.sx(x), A.sy(ys[i])); }); ctx.stroke(); ctx.restore();
            cursor(ctx, p, A, S); var st = Math.max(1, Math.floor(xs.length / 80));
            for (k = 0; k < xs.length; k += st) hits.push({ x0: A.sx(xs[k]) - 2, x1: A.sx(xs[Math.min(xs.length - 1, k + st)]) + 2, y0: p.y, y1: p.y + p.h, id: 'r' + k, text: xs[k].toFixed(2) + ' s: ' + ys[k].toFixed(2) + ' Hz' });
            return hits; }
          var E = rows.length, p2 = Dd.plot(r), A2 = Dd.axes(ctx, p2, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: 0, hi: E, name: 'electrode, by index', unit: '' } }, S), rh = p2.h / Math.max(1, E);
          shade(ctx, p2, A2, S, a, b); ctx.save(); ctx.beginPath(); ctx.rect(p2.x, p2.y, p2.w, p2.h); ctx.clip(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.9;
          rows.forEach(function (i, row) { ctx.fillStyle = S.sel[eid(D.ids[i])] ? C.accent : C.muted; var tr = D.trains[i], y = p2.y + p2.h - (row + 1) * rh, lo = 0, hi = tr.length; while (lo < hi) { var m = (lo + hi) >> 1; if (tr[m] < a) lo = m + 1; else hi = m; }
            for (var q = lo; q < tr.length && tr[q] <= b; q++) ctx.fillRect(A2.sx(tr[q]) - 0.5, y + Math.min(0.5, rh * 0.1), 1.1, Math.max(0.8, rh * 0.8));
            hits.push({ x0: p2.x, x1: p2.x + p2.w, y0: y, y1: y + rh, id: 'e' + D.ids[i], text: 'electrode ' + D.ids[i] + ' (row ' + D.coords[i][0] + ', column ' + D.coords[i][1] + '), ' + D.mfr[i].toFixed(2) + ' Hz over the recording' + (S.sel[eid(D.ids[i])] ? ' \u00b7 selected' : '') }); });
          ctx.restore(); cursor(ctx, p2, A2, S); return hits; },
        info: { result: function (S) { var R = S.results.rates, a = S.time.a, b = S.time.b, n = 0, rg = range(R.t, a, b), mx = 0, tm = a;
            R.idx.forEach(function (i) { D.trains[i].forEach(function (t) { if (t >= a && t <= b) n++; }); }); for (var k = rg[0]; k < rg[1]; k++) if (R.pop[k] > mx) { mx = R.pop[k]; tm = R.t[k]; }
            return R.E + ' electrodes fire ' + n + ' spikes in ' + f1(a) + ' to ' + f1(b) + ' s; the population rate peaks at ' + mx.toFixed(1) + ' Hz near ' + tm.toFixed(2) + ' s.'; },
          what: { plain: 'What the electrodes in the computation do over the navigator\'s window: their spikes, one row per electrode (the raster), or their mean smoothed firing rate (the population rate), with the recording\'s bursts shaded and the playback time as a vertical line.',
            formal: 'Raster: the spike times of each chosen electrode e in [a, b]. Population rate: r(t) = (1 / E) sum_{e} x_{e}(t) [Hz], with x_{e}(t) the smoothed rate of the trajectory.' },
          read: ['Bursts are the shaded bands where most rows fire at once; the population rate rises with them, and the trajectory\'s excursions should follow.',
            'Rows that stay empty are electrodes with a low rate here; with standardising on, they weigh as much as the busy ones in the PCA.',
            'What it cannot tell: which electrodes drive a component (the loadings do), nor whether the bursts\' order of recruitment repeats (the trajectory\'s loops do).'],
          estimator: 'the trains as Processing holds them (sample / fs, s); the rate of the rates step', code: 'dyn_layout.js dynCore().rates()', keys: 'rates.pop, idx',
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
            hits.push({ x0: x0, x1: x1, y0: r.y, y1: r.y + r.h, id: 'k' + (k + 1), text: 'PC' + (k + 1) + ': lambda = ' + Pc.lam[k].toPrecision(3) + (std ? '' : ' ' + TXT.hz2) + ', ' + pct(Pc.lam[k] / Pc.tot) + ' of the variance, ' + pct(Pc.F[k]) + ' with the ones before' + (k + 1 === Pc.kstar ? ' (reaches the fraction)' : '') }); }
          return hits; },
        info: { result: function (S) { var Pc = S.results.pca, f = S.ran.pca.params.frac, h = Pc.held.reduce(function (a, b) { return a + b; }, 0);
            return 'The first component holds ' + pct(Pc.lam[0] / Pc.tot) + ' of the variance; ' + Pc.kstar + ' of the ' + Pc.E + ' components are needed to reach the chosen ' + pct(f) + '; the ' + Pc.nk + ' kept hold ' + pct(h) + '.'; },
          what: { plain: 'How much of the rates\' variance each component holds, from the largest down (above, on a logarithmic axis), and how much the first k hold together (below), with the number of components that reach the chosen fraction marked.',
            formal: 'lambda_{k} = S_{kk}^{2} / (T - 1), k = 1, ..., E, in decreasing order (the eigenvalues of the covariance of X); F_{k} = sum_{j <= k} lambda_{j} / sum_{j} lambda_{j}; the mark is k^{*} = min { k : F_{k} >= f }, f the chosen fraction (the horizontal line).' },
          read: ['A few components holding most of the variance (a steep drop, then a flat floor): the rates move together along few directions, and a trajectory on two or three axes shows most of what happens. In this recording the first component is the synchronous bursts.',
            'A flat decay (the eigenvalues fall slowly and k* is a large share of E): the rates vary largely independently, a 3-D trajectory shows a small part of the variance, and its shape says little.',
            'The floor after the drop is mostly the counting noise of the spikes, smoothed: wider smoothing lowers it and narrower raises it, so k* depends on the smoothing and bin widths as much as on the activity.',
            'What it cannot tell: the variance a component holds is not its importance for a mechanism; standardising changes the decay (every electrode then weighs the same), and so does the choice of electrodes.'],
          estimator: 'eigenvalues of the covariance of the centred (or standardised) rates, ddof 1; cumulative sums over their total', code: 'dyn_layout.js dynCore().pca()', keys: 'pca.lam, F, kstar, tot',
          sources: [SRC_CY, { tag: 'own', text: 'The reading of the decay and of its floor.' }] } },
      // ---------------------------------------------------------------- (d) the loadings over the probe
      { id: 'loadings', title: 'Loadings', shape: 'square', step: 'pca', params: ['standardise', 'electrodes'],
        tools: [PICK_TOOL], companions: ['picker', 'regions'], selects: true,
        // its own probe takes the picker's clicks and rectangle (the kit's selection of the hit ids 'e<electrode>')
        click: function (id, k) { if (id && /^e\d+$/.test(id)) k.select([id], 'toggle'); },
        count: function (S) { var n = selIds(S).length; return n ? n + ' selected' : null; },
        more: [{ id: 'comp', name: 'Component', options: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(function (k) { return { v: k, label: 'PC' + k }; }), default: 1 }],
        legend: function (S) { return [{ name: 'positive loading', color: S.C.div(0.92), form: 'dot' }, { name: 'negative loading', color: S.C.div(0.08), form: 'dot' }, { name: 'not in the computation', color: S.C.hair2, form: 'dot' }]; },
        draw: function (ctx, r, S, Dd) { var Pc = S.results.pca, R = S.results.rates, k = Math.min(S.view.comp, Pc.V.length) - 1, V = Pc.V[k], C = S.C, Pn = D.patch, pitch = D.pitch_um, hits = [];
          var mx = 0; V.forEach(function (v) { if (Math.abs(v) > mx) mx = Math.abs(v); }); mx = mx || 1;
          var barW = 64, area = { x: r.x, y: r.y, w: Math.max(60, r.w - barW), h: r.h }, p = Dd.plot(area, { left: 50, bottom: 34, top: 20, right: 10 });
          var side = Math.min(p.w, p.h); p = { x: p.x + (p.w - side) / 2, y: p.y + (p.h - side) / 2, w: side, h: side };
          var ext = (Pn - 0.5) * pitch, A = Dd.axes(ctx, p, { x: { lo: -0.5 * pitch, hi: ext, name: 'column position', unit: TXT.um }, y: { lo: -0.5 * pitch, hi: ext, name: 'row position', unit: TXT.um, ticks: Dd.ticks(0, (Pn - 1) * pitch, 4).map(function (u) { return (Pn - 1) * pitch - u; }).reverse(), fmt: function (v) { return Dd.fmt((Pn - 1) * pitch - v, [0, 100]); } } }, S);
          var cell = side / Pn, rad = Math.max(1.6, cell * 0.36), pos = {}; R.ids.forEach(function (e, j) { pos[e] = j; });
          ctx.save();
          D.ids.forEach(function (e, i) { var rc = D.coords[i], x = A.sx(rc[1] * pitch), y = A.sy((Pn - 1 - rc[0]) * pitch), j = pos[e];
            if (j === undefined) { ctx.fillStyle = C.hair2; ctx.beginPath(); ctx.arc(x, y, Math.max(1.2, rad * 0.45), 0, 6.2832); ctx.fill();
              if (S.sel[eid(e)]) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rad * 0.45 + 2.2, 0, 6.2832); ctx.stroke(); }
              hits.push({ x0: x - rad, x1: x + rad, y0: y - rad, y1: y + rad, id: 'e' + e, text: 'electrode ' + e + ' (row ' + rc[0] + ', column ' + rc[1] + '): not in the computation' }); return; }
            ctx.fillStyle = C.div(0.5 + 0.5 * V[j] / mx); ctx.beginPath(); ctx.arc(x, y, rad, 0, 6.2832); ctx.fill();
            if (S.sel[eid(e)]) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rad + 2.2, 0, 6.2832); ctx.stroke(); }
            hits.push({ x0: x - rad, x1: x + rad, y0: y - rad, y1: y + rad, id: 'e' + e, text: 'electrode ' + e + ' (row ' + rc[0] + ', column ' + rc[1] + '): loading on PC' + (k + 1) + ' ' + V[j].toFixed(3) }); });
          // the colour bar: the diverging ramp from -max to +max, its quantity and its ticks
          var bp = { x: r.x + r.w - barW + 34, y: p.y + 26, w: 10, h: Math.max(40, Math.min(p.h - 30, 170)) }, n = 40;
          var ext2 = mx * 1.12;   // the bar reaches past +-max so that its end ticks sit inside it, clear of its name
          for (var s = 0; s < n; s++) { var vv = ext2 - (s + 0.5) / n * 2 * ext2; ctx.fillStyle = C.div(Math.max(0, Math.min(1, 0.5 + 0.5 * vv / mx))); ctx.fillRect(bp.x, bp.y + s * bp.h / n, bp.w, bp.h / n + 0.5); }
          ctx.restore();
          Dd.axes(ctx, { x: bp.x, y: bp.y, w: bp.w, h: bp.h }, { x: null, y: { lo: -ext2, hi: ext2, name: TXT.loading, unit: '', ticks: [-mx, 0, mx], fmt: function (v) { return v === 0 ? '0' : v.toFixed(2); } } }, S);
          return hits; },
        info: { result: function (S) { var Pc = S.results.pca, R = S.results.rates, k = Math.min(S.view.comp, Pc.V.length) - 1, V = Pc.V[k], pos = 0, neg = 0, big = 0, at = 0;
            V.forEach(function (v, j) { if (v > 0) pos++; else if (v < 0) neg++; if (Math.abs(v) > Math.abs(big)) { big = v; at = j; } });
            var i = D.ids.indexOf(R.ids[at]);
            return 'PC' + (k + 1) + ' (' + pct(Pc.lam[k] / Pc.tot) + ' of the variance): ' + pos + ' loadings positive, ' + neg + ' negative; the largest, ' + big.toFixed(3) + ', on electrode ' + R.ids[at] + ' (row ' + D.coords[i][0] + ', column ' + D.coords[i][1] + ').'; },
          what: { plain: 'How much each electrode weighs in the chosen component: each electrode on the probe coloured by its loading, from blue (negative) through neutral (zero) to brown (positive). Electrodes left out of the computation are small neutral dots.',
            formal: 'V_{ek}, the e-th entry of the k-th right singular vector of X (unit length: sum_{e} V_{ek}^{2} = 1), so that y_{k}(t) = sum_{e} X_{te} V_{ek}. The colour runs from -max_{e} |V_{ek}| to +max_{e} |V_{ek}|; the sign is fixed so that the loading of largest absolute value is positive.' },
          read: ['All of one sign and smooth across the probe: the electrodes move together along this component (here, the bursts).',
            'Opposite signs in two areas: the rates of the two areas move against each other along this component.',
            'Weight on one or two electrodes only: the component is those electrodes\' own fluctuations. With standardising off, the electrodes with the highest rates dominate the loadings.',
            'What it cannot tell: the sign is a convention (flipping V and the scores together changes nothing); components with nearly equal eigenvalues can mix with each other when a parameter changes, so their maps are not stable; a loading is not a connection or a cause.'],
          estimator: 'the eigenvectors of the covariance (Jacobi), with the sign convention above', code: 'dyn_layout.js dynCore().pca()', keys: 'pca.V (the first ten components), rates.ids',
          sources: [SRC_CY, { tag: 'own', text: 'The reading of the loadings over the probe.' }] } },
      // ---------------------------------------------------------------- (e) the components against time
      { id: 'comps', title: 'Components in time', shape: 'wide', step: 'pca', params: ['n_keep', 'standardise'], nav: 'full',
        legend: function (S) { var Pc = S.results.pca, c = S.C.cat(Math.max(2, Pc.nk)); return compNames(Pc.nk).map(function (n, k) { return { name: n + ' (' + pct(Pc.held[k]) + ')', color: c[k], form: 'line' }; }).concat([{ name: 'bursts', color: S.C.accent3, form: 'band' }]); },
        draw: function (ctx, r, S, Dd) { var R = S.results.rates, Pc = S.results.pca, a = S.time.a, b = S.time.b, rg = range(R.t, a, b), C = S.C, c = C.cat(Math.max(2, Pc.nk)), lo = 0, hi = 0, k, t, hits = [];
          for (t = rg[0]; t < rg[1]; t++) for (k = 0; k < Pc.nk; k++) { var v = Pc.Y[t][k]; if (v < lo) lo = v; if (v > hi) hi = v; }
          var pad = (hi - lo) * 0.06 || 1, p = Dd.plot(r), A = Dd.axes(ctx, p, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: lo - pad, hi: hi + pad, name: TXT.score, unit: S.ran.pca.params.standardise ? 'sd' : 'Hz' } }, S);
          shade(ctx, p, A, S, a, b);
          ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip(); ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(p.x, A.sy(0)); ctx.lineTo(p.x + p.w, A.sy(0)); ctx.stroke();
          for (k = Pc.nk - 1; k >= 0; k--) { ctx.strokeStyle = c[k]; ctx.lineWidth = k === 0 ? 1.7 : 1.3; ctx.beginPath(); for (t = rg[0]; t < rg[1]; t++) { var x = A.sx(R.t[t]), y = A.sy(Pc.Y[t][k]); if (t > rg[0]) ctx.lineTo(x, y); else ctx.moveTo(x, y); } ctx.stroke(); }
          ctx.restore(); cursor(ctx, p, A, S);
          var st = Math.max(1, Math.floor((rg[1] - rg[0]) / 80)); for (t = rg[0]; t < rg[1]; t += st) hits.push({ x0: A.sx(R.t[t]) - 2, x1: A.sx(R.t[Math.min(rg[1] - 1, t + st)]) + 2, y0: p.y, y1: p.y + p.h, id: 't' + t, text: R.t[t].toFixed(2) + ' s: ' + Pc.Y[t].map(function (v, q) { return 'PC' + (q + 1) + ' ' + v.toFixed(1); }).join(', ') });
          return hits; },
        info: { result: function (S) { var Pc = S.results.pca, R = S.results.rates, u = S.ran.pca.params.standardise ? ' sd' : ' Hz', lo = Infinity, hi = -Infinity; Pc.Y.forEach(function (y) { if (y[0] < lo) lo = y[0]; if (y[0] > hi) hi = y[0]; });
            return 'Over ' + spanText(R) + ' PC1 runs from ' + lo.toFixed(1) + ' to ' + hi.toFixed(1) + u + (Pc.nIn ? '; it averages ' + Pc.inBurst.toFixed(1) + u + ' inside the bursts and ' + Pc.outBurst.toFixed(1) + u + ' between them.' : '.'); },
          what: { plain: 'The coordinates of the trajectory, one curve per component kept, against time over the navigator\'s window, with the bursts shaded and the playback time as a vertical line.',
            formal: 'y_{k}(t_{j}) = (U S)_{jk}, k = 1, ..., n (n the components kept), at the bins\' centres t_{j} = t_{0} + (j + 1/2) dt.' },
          read: ['The trajectory unfolded in time: a component that rises at every shaded burst is a burst component; one that changes slowly across the span is a drift.',
            'The scores are in the rates\' unit (Hz) when the rates are not standardised, in standard deviations when they are.',
            'What it cannot tell: the components are uncorrelated over the span, not independent; the order of components with close eigenvalues is not stable when a parameter changes.'],
          estimator: 'the scores Z V of the PCA step', code: 'dyn_layout.js dynCore().pca()', keys: 'pca.Y, held; rates.t',
          sources: [SRC_CY, SRC_BURSTS, { tag: 'own', text: 'The reading of the components in time.' }] } }],
    railPages: [{ id: 'data', title: 'Data', rows: function () { var nAct = D.active.filter(Boolean).length;
      return [{ head: true, k: 'The recording' }, { k: 'name', v: D.recording }, { k: 'duration', v: T.toFixed(3) + ' s' }, { k: 'electrodes', v: D.ids.length + ' (' + nAct + ' active, MFR >= ' + D.mfr_threshold_hz + ' Hz)' },
        { k: 'spikes', v: D.trains.reduce(function (s, t) { return s + t.length; }, 0) }, { k: 'source', v: 'the trains Processing holds (planted, seed ' + D.seed + ')' },
        { head: true, k: 'From Processing' }, { k: 'subregions', v: D.subregions.length + ' of ' + D.subregions[0].members.length + ' electrodes' }, { k: 'windows', v: D.windows.length + ' of ' + (D.windows[0][1] - D.windows[0][0]).toFixed(2) + ' s (W = ' + D.W + ' bins of ' + D.w_size_s + ' s)' },
        { k: 'bursts', v: D.bursts.length + ' (at least ' + D.burst_need + ' electrodes in a burst at once)' }]; } }],
    cards: [{ id: 'playback', title: 'Playback', rows: function () { return [{ more: 'play.reveal' }, { more: 'play.tail' }]; } }],
    tourDo: { runLocal: function (k, c) { c._runGo(); }, show3d: function (k, c) { c._applyPreset('overview'); }, showPlayback: function (k, c) { c._applyPreset('playback'); } }, tourOk: { ran: function (S) { return 'pca' in S.results; } }
  }, 0);
}
if (typeof module !== 'undefined') module.exports = { kitLayout: kitLayout, dynCore: dynCore };
