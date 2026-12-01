// The Posteriors layout's computations (Posteriors.dc.html; contract V10). Pure functions; no "{{" and no closing
// script tag (inlined by gen_post.py). The data are the frame's ILLUSTRATIVE model (post_data.py): the page draws its
// posterior samples from it with a seeded generator that post_data.py replays bit for bit in its integer part, and
// every number drawn is computed here from those draws with the estimator the note names:
//   quantiles                numpy.quantile's default (linear interpolation between order statistics)
//   contraction              1 - var(ddof 1) / (1/12) in block 35's unit box (hpc/pipeline/evaluation/ev_rec_metrics.py
//                            window_summary -> ev_metrics.recovery_arrays; the prior's variance on [0, 1] is 1/12)
//   the pooled posterior     the mixture over the windows: their draws pooled, each window weighing the same
//                            (ev_rec_metrics.well_summary, R4; sbitool/infer.py mix_q05 .. mix_q95)
//   correlation, covariance  Pearson's r and the covariance (ddof 1) of the pooled draws (numpy.corrcoef, numpy.cov)
//   stiff and sloppy         the covariance's eigenvalues and eigenvectors (Jacobi rotations; numpy.linalg.eigh in
//                            the reference), each eigenvector's sign fixed so that its largest component is positive
//   the gate                 p = (1 + #{T_null >= T}) / (1 + N_null) (hpc/pipeline/evaluation/ev_gate.py gate, R8);
//                            flagged when p < alpha (sbitool/infer.py); k_gate and the size band (ev_rec_metrics.py
//                            gate_size, R9, R10: Beta(k, N_null + 1 - k), its central interval at the level)
//   local calibration        the empirical coverage at each credibility level with the binomial band (ev_metrics
//                            binomial_band's form: the 2.5 % and 97.5 % quantiles of Binomial(n, beta) over n)
function postCore(D) {
  var P = D.p, M = D.M;
  // ------------------------------------------------------------------ the generator (post_data.py replays it)
  function rng(a) { a = a >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; var t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = ((t + Math.imul(t ^ (t >>> 7), 61 | t)) >>> 0) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function streamSeed(seed, m, w) { return ((Math.imul((seed + m) | 0, 2654435761 | 0) >>> 0) + (Math.imul(w + 1, 40503) >>> 0)) >>> 0; }
  function normals(r, k, out) { var i = 0; while (i < k) { var u1 = 1 - r(), u2 = r(), rad = Math.sqrt(-2 * Math.log(u1));
      out[i++] = rad * Math.cos(2 * Math.PI * u2); if (i < k) out[i++] = rad * Math.sin(2 * Math.PI * u2); else { /* the pair's second value is drawn and dropped, as post_data.py does */ } } return out; }
  // the draws of window w: n_post rows of P values, member-major (member k's n_post / M draws from seed + k)
  function windowDraws(ex, w, seed, nPost) {
    var win = ex.windows[w], L = ex.L[win.L], mu = win.mu, dm = ex.dm, per = Math.floor(nPost / M), rows = [], e = new Array(P);
    for (var m = 0; m < M; m++) { var r = rng(streamSeed(seed, m, w));
      for (var j = 0; j < per; j++) { normals(r, P, e); var row = new Array(P);
        for (var a = 0; a < P; a++) { var z = mu[a] + win.ms * dm[m][a], La = L[a]; for (var b = 0; b <= a; b++) z += La[b] * e[b]; row[a] = 1 / (1 + Math.exp(-z)); }
        rows.push(row); } }
    return rows; }
  // ------------------------------------------------------------------ order statistics and moments
  function sorted(xs) { return xs.slice().sort(function (a, b) { return a - b; }); }
  function quantileS(s, q) { var n = s.length; if (!n) return NaN; var h = (n - 1) * q, f = Math.floor(h), c = Math.min(n - 1, f + 1); return s[f] + (h - f) * (s[c] - s[f]); }
  function mean(xs) { var t = 0; for (var i = 0; i < xs.length; i++) t += xs[i]; return t / xs.length; }
  function variance(xs) { var m = mean(xs), t = 0; for (var i = 0; i < xs.length; i++) t += (xs[i] - m) * (xs[i] - m); return t / (xs.length - 1); }
  function col(rows, j) { var o = new Array(rows.length); for (var i = 0; i < rows.length; i++) o[i] = rows[i][j]; return o; }
  function summary(rows) { var out = { q05: [], q50: [], q95: [], mean: [], sd: [], contraction: [] };
    for (var j = 0; j < P; j++) { var c = col(rows, j), s = sorted(c), v = variance(c);
      out.q05.push(quantileS(s, 0.05)); out.q50.push(quantileS(s, 0.5)); out.q95.push(quantileS(s, 0.95)); out.mean.push(mean(c)); out.sd.push(Math.sqrt(v)); out.contraction.push(1 - v * 12); }
    return out; }
  function covariance(rows) { var n = rows.length, mu = new Array(P).fill(0), C = [], i, a, b;
    for (i = 0; i < n; i++) for (a = 0; a < P; a++) mu[a] += rows[i][a]; for (a = 0; a < P; a++) mu[a] /= n;
    for (a = 0; a < P; a++) C.push(new Array(P).fill(0));
    for (i = 0; i < n; i++) { var r = rows[i]; for (a = 0; a < P; a++) { var da = r[a] - mu[a]; for (b = a; b < P; b++) C[a][b] += da * (r[b] - mu[b]); } }
    for (a = 0; a < P; a++) for (b = a; b < P; b++) { C[a][b] /= (n - 1); C[b][a] = C[a][b]; } return C; }
  function corrOf(C) { var R = []; for (var a = 0; a < P; a++) { R.push([]); for (var b = 0; b < P; b++) R[a].push(C[a][b] / Math.sqrt(C[a][a] * C[b][b])); } return R; }
  // ------------------------------------------------------------------ a symmetric matrix's eigen-decomposition (cyclic Jacobi)
  function eigh(A0) { var n = A0.length, A = A0.map(function (r) { return r.slice(); }), V = [], i, j, k, sweep;
    for (i = 0; i < n; i++) { V.push(new Array(n).fill(0)); V[i][i] = 1; }
    for (sweep = 0; sweep < 100; sweep++) { var off = 0; for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) off += A[i][j] * A[i][j];
      var scale = 0; for (i = 0; i < n; i++) scale += A[i][i] * A[i][i]; if (off <= 1e-30 * scale) break;
      for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) { if (Math.abs(A[i][j]) < 1e-300) continue;
        var th = (A[j][j] - A[i][i]) / (2 * A[i][j]), t = (th >= 0 ? 1 : -1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (k = 0; k < n; k++) { var aki = A[k][i], akj = A[k][j]; A[k][i] = c * aki - s * akj; A[k][j] = s * aki + c * akj; }
        for (k = 0; k < n; k++) { var aik = A[i][k], ajk = A[j][k]; A[i][k] = c * aik - s * ajk; A[j][k] = s * aik + c * ajk; }
        for (k = 0; k < n; k++) { var vki = V[k][i], vkj = V[k][j]; V[k][i] = c * vki - s * vkj; V[k][j] = s * vki + c * vkj; } } }
    var idx = []; for (i = 0; i < n; i++) idx.push(i); idx.sort(function (p, q) { return A[p][p] - A[q][q]; });
    var vals = idx.map(function (q) { return A[q][q]; }), vecs = idx.map(function (q) { var v = V.map(function (r) { return r[q]; }), big = 0;
      for (var a = 1; a < n; a++) if (Math.abs(v[a]) > Math.abs(v[big])) big = a; return v[big] < 0 ? v.map(function (x) { return -x; }) : v; });
    return { vals: vals, vecs: vecs }; }   // vals ascending (stiff first); vecs[k] the k-th eigenvector (length n)
  // the angular order of the eigenvectors (Friendly 2002): each variable's angle in the plane of the correlation
  // matrix's two leading eigenvectors, the circle cut at its widest gap
  function aoe(R) { var E = eigh(R), n = R.length, e1 = E.vecs[n - 1], e2 = E.vecs[n - 2], ang = [], i;
    // the reference (numpy.linalg.eigh) does not fix the signs; a sign flip of e1 or e2 reflects the circle, which
    // reverses or rotates the order: the check compares the order up to that reflection
    for (i = 0; i < n; i++) ang.push(Math.atan2(e2[i], e1[i]));
    var o = []; for (i = 0; i < n; i++) o.push(i); o.sort(function (p, q) { return ang[p] - ang[q] || p - q; });
    var best = -1, cut = 0; for (i = 0; i < n; i++) { var g = i < n - 1 ? ang[o[i + 1]] - ang[o[i]] : ang[o[0]] + 2 * Math.PI - ang[o[n - 1]]; if (g > best) { best = g; cut = i; } }
    return o.slice(cut + 1).concat(o.slice(0, cut + 1)); }
  // ------------------------------------------------------------------ the gate
  function pValue(c, nullC) { var k = 0; for (var i = 0; i < nullC.length; i++) if (nullC[i] >= c) k++; return (1 + k) / (1 + nullC.length); }
  // the regularized incomplete beta I_x(a, b) (continued fraction, Lentz) and its inverse by bisection
  function lgamma(x) { var g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5], y = x, t = x + 5.5, s = 1.000000000190015;
    t -= (x + 0.5) * Math.log(t); for (var j = 0; j < 6; j++) s += g[j] / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
  function betacf(a, b, x) { var qab = a + b, qap = a + 1, qam = a - 1, c = 1, d = 1 - qab * x / qap, m, m2, aa, del, h;
    if (Math.abs(d) < 1e-300) d = 1e-300; d = 1 / d; h = d;
    for (m = 1; m <= 300; m++) { m2 = 2 * m; aa = m * (b - m) * x / ((qam + m2) * (a + m2)); d = 1 + aa * d; if (Math.abs(d) < 1e-300) d = 1e-300; c = 1 + aa / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2)); d = 1 + aa * d; if (Math.abs(d) < 1e-300) d = 1e-300; c = 1 + aa / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; del = d * c; h *= del; if (Math.abs(del - 1) < 3e-16) break; }
    return h; }
  function ibeta(x, a, b) { if (x <= 0) return 0; if (x >= 1) return 1; var bt = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x));
    return x < (a + 1) / (a + b + 2) ? bt * betacf(a, b, x) / a : 1 - bt * betacf(b, a, 1 - x) / b; }
  function betaPpf(q, a, b) { var lo = 0, hi = 1; for (var i = 0; i < 200; i++) { var mid = (lo + hi) / 2; if (ibeta(mid, a, b) < q) lo = mid; else hi = mid; } return (lo + hi) / 2; }
  function gateSize(alpha, nNull, level) { var k = Math.max(Math.ceil(alpha * (nNull + 1) - 1e-9) - 1, 0), out = { k_gate: k, size_mean: null, size_lo: null, size_hi: null };
    if (k >= 1) { var a = (1 - level) / 2; out.size_mean = k / (nNull + 1); out.size_lo = betaPpf(a, k, nNull + 1 - k); out.size_hi = betaPpf(1 - a, k, nNull + 1 - k); } return out; }
  // ------------------------------------------------------------------ the binomial band (scipy.stats.binom.ppf: the least k with cdf(k) >= q)
  function binomPpf(q, n, p) { if (p <= 0) return 0; if (p >= 1) return n; var lp = Math.log(p), lq = Math.log(1 - p), cdf = 0, lc = 0;
    for (var k = 0; k <= n; k++) { if (k > 0) lc += Math.log(n - k + 1) - Math.log(k); cdf += Math.exp(lc + k * lp + (n - k) * lq); if (cdf >= q * (1 - 1e-12)) return k; } return n; }
  // ------------------------------------------------------------------ histograms (numpy.histogram on [lo, hi], the last bin closed)
  function hist(xs, bins, lo, hi, density) { var h = new Array(bins).fill(0), w = (hi - lo) / bins, n = 0;
    for (var i = 0; i < xs.length; i++) { var x = xs[i]; if (x < lo || x > hi) continue; var k = Math.floor((x - lo) / w); if (k >= bins) k = bins - 1; h[k]++; n++; }
    return density ? h.map(function (c) { return c / (n * w); }) : h; }
  function hist2(xs, ys, bins) { var H = [], i; for (i = 0; i < bins; i++) H.push(new Array(bins).fill(0));
    for (i = 0; i < xs.length; i++) { var a = Math.min(bins - 1, Math.floor(xs[i] * bins)), b = Math.min(bins - 1, Math.floor(ys[i] * bins)); if (a >= 0 && b >= 0) H[a][b]++; } return H; }
  // ------------------------------------------------------------------ one inference: everything the panels draw
  function windowsIn(span) { var out = []; D.ex.well.windows.forEach(function (w, i) { if (w.t0 >= span[0] - 1e-9 && w.t0 + D.tw <= span[1] + 1e-9) out.push(i); }); return out; }
  function infer(exKey, seed, nPost, span) {
    var ex = D.ex[exKey], rows = windowsIn(span), per = Math.floor(nPost / M), pooled = [], perWin = [], mem = [], m;
    for (m = 0; m < M; m++) mem.push([]);
    rows.forEach(function (w) { var d = windowDraws(ex, w, seed, nPost); for (var i = 0; i < d.length; i++) { pooled.push(d[i]); mem[Math.floor(i / per)].push(d[i]); }
      var s = summary(d); perWin.push({ w: w, c: ex.windows[w].c, k: ex.windows[w].k, t0: ex.windows[w].t0, q05: s.q05, q50: s.q50, q95: s.q95, contraction: s.contraction }); });
    if (!pooled.length) return null;
    var S = summary(pooled), Cv = covariance(pooled), R = corrOf(Cv), E = eigh(Cv), order = [];
    for (var j = 0; j < P; j++) order.push(j); order.sort(function (a, b) { return S.contraction[b] - S.contraction[a] || a - b; });
    var members = mem.map(function (rs) { var s = summary(rs); return { q05: s.q05, q50: s.q50, q95: s.q95 }; });
    var g = D.gate, gate = rows.map(function (w) { var c = ex.gate_c[w], p = pValue(c, g.null_c); return { w: w, c: ex.windows[w].c, k: ex.windows[w].k, t0: ex.windows[w].t0, T: c / (M * g.n_rank), p: p, flag: p < g.alpha }; });
    return { ex: exKey, seed: seed, nPost: nPost, span: span.slice(), rows: rows, pooled: pooled, S: S, cov: Cv, corr: R, eig: E, order: order, aoe: aoe(R), perWin: perWin, members: members, gate: gate,
      nFlag: gate.filter(function (q) { return q.flag; }).length }; }
  function coverage(exKey) { var cal = D.ex[exKey].cal; return D.betas.map(function (b) { var k = 0; cal.forEach(function (a) { if (a <= b) k++; }); return k / cal.length; }); }
  function band() { var n = D.n_cal; return { lo: D.betas.map(function (b) { return binomPpf(0.025, n, b) / n; }), hi: D.betas.map(function (b) { return binomPpf(0.975, n, b) / n; }) }; }
  return { rng: rng, streamSeed: streamSeed, windowDraws: windowDraws, quantileS: quantileS, sorted: sorted, summary: summary, covariance: covariance, corrOf: corrOf, eigh: eigh, aoe: aoe,
    pValue: pValue, ibeta: ibeta, betaPpf: betaPpf, gateSize: gateSize, binomPpf: binomPpf, hist: hist, hist2: hist2, col: col, windowsIn: windowsIn, infer: infer, coverage: coverage, band: band };
}
if (typeof module !== 'undefined') module.exports = { postCore: postCore };
