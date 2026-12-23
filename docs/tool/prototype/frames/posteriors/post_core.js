// The Posteriors layout's computations (Posteriors.dc.html; contract V10). Pure functions; no double braces and no closing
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
// All of it makes or stands in for data: the application's build cuts it, and post_layout.js calls it only between the same
// two marks. No drawing reads it.
// @illustrative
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
    // correlations in the unconstrained coordinates z = logit(u) (where the posterior is a Gaussian mixture); the stiff and
    // sloppy directions in log-parameters where the prior's range is positive (else the value over the prior's width)
    var Z = pooled.map(function (r) { return r.map(logit); }), LP = pooled.map(function (r) { return r.map(function (u, j) { return logpar(u, j); }); });
    var S = summary(pooled), R = corrOf(covariance(Z)), E = eigh(covariance(LP)), order = [];
    for (var j = 0; j < P; j++) order.push(j); order.sort(function (a, b) { return S.contraction[b] - S.contraction[a] || a - b; });
    var members = mem.map(function (rs) { var s = summary(rs); return { q05: s.q05, q50: s.q50, q95: s.q95 }; });
    var g = D.gate, gate = rows.map(function (w) { var c = ex.gate_c[w], p = pValue(c, g.null_c); return { w: w, c: ex.windows[w].c, k: ex.windows[w].k, t0: ex.windows[w].t0, T: c / (M * g.n_rank), p: p, flag: p < g.alpha }; });
    return { ex: exKey, seed: seed, nPost: nPost, span: span.slice(), rows: rows, pooled: pooled, S: S, corr: R, eig: E, order: order, aoe: aoe(R), perWin: perWin, members: members, gate: gate,
      nFlag: gate.filter(function (q) { return q.flag; }).length }; }
  function coverage(exKey) { var cal = D.ex[exKey].cal; return D.betas.map(function (b) { var k = 0; cal.forEach(function (a) { if (a <= b) k++; }); return k / cal.length; }); }
  function band() { var n = D.n_cal; return { lo: D.betas.map(function (b) { return binomPpf(0.025, n, b) / n; }), hi: D.betas.map(function (b) { return binomPpf(0.975, n, b) / n; }) }; }
  // ------------------------------------------------------------------ the model's coordinates
  function logit(u) { return Math.log(u / (1 - u)); }
  function phys(u, j) { var m = D.model[j], lo = m.range[0], hi = m.range[1]; return m.log ? lo * Math.pow(hi / lo, u) : lo + u * (hi - lo); }
  function logpar(u, j) { var m = D.model[j], lo = m.range[0], hi = m.range[1]; return lo > 0 ? Math.log(phys(u, j)) : phys(u, j) / (hi - lo); }
  // ------------------------------------------------------------------ the posterior's own density: a Gaussian mixture in z
  // the pooled posterior over the windows `rows` is exactly the mixture, equal weights, of the Gaussians of every window w
  // and network m: mean mu_w + ms_w dm_m, covariance L L^T of the window's class (post_data.py mixture)
  function cholInv(L) { var n = L.length, I = [], i, j, k; for (i = 0; i < n; i++) { I.push(new Array(n).fill(0)); }
    for (j = 0; j < n; j++) { for (i = j; i < n; i++) { var s = i === j ? 1 : 0; for (k = j; k < i; k++) s -= L[i][k] * I[k][j]; I[i][j] = s / L[i][i]; } }   // I = L^{-1}
    var Lam = []; for (i = 0; i < n; i++) { Lam.push(new Array(n).fill(0)); for (j = 0; j < n; j++) { var t = 0; for (k = Math.max(i, j); k < n; k++) t += I[k][i] * I[k][j]; Lam[i][j] = t; } }
    var ld = 0; for (i = 0; i < n; i++) ld += 2 * Math.log(L[i][i]); return { Lam: Lam, ld: ld }; }
  function mixture(ex, rows) { var X = D.ex[ex], cls = X.L.map(cholInv), comps = [];
    rows.forEach(function (w) { var win = X.windows[w]; for (var m = 0; m < M; m++) comps.push({ m: win.mu.map(function (v, a) { return v + win.ms * X.dm[m][a]; }), c: win.L }); });
    return { comps: comps, cls: cls }; }
  // per component: v = Lam (z* - m) and the full log density of z*
  function prep(Xm, zs) { var LOG2PI = Math.log(2 * Math.PI); return Xm.comps.map(function (q) { var Lam = Xm.cls[q.c].Lam, dz = zs.map(function (v, a) { return v - q.m[a]; }), v = [], quad = 0;
    for (var a = 0; a < P; a++) { var t = 0; for (var b = 0; b < P; b++) t += Lam[a][b] * dz[b]; v.push(t); quad += dz[a] * t; }
    return { dz: dz, v: v, Lam: Lam, m: q.m, full: -0.5 * (quad + Xm.cls[q.c].ld + P * LOG2PI) }; }); }
  // the conditional of one coordinate i: per component mean and variance, and the normalised weights
  function cond1(pp, zs, i) { var lw = [], out = [], mx = -Infinity;
    pp.forEach(function (q) { var s2 = 1 / q.Lam[i][i], mu = q.m[i] - s2 * (q.v[i] - q.Lam[i][i] * q.dz[i]), e = zs[i] - mu, part = -0.5 * (e * e / s2 + Math.log(2 * Math.PI * s2)), l = q.full - part;
      out.push({ mu: mu, s2: s2 }); lw.push(l); if (l > mx) mx = l; });
    var tot = 0; lw = lw.map(function (l) { var w = Math.exp(l - mx); tot += w; return w; }); out.forEach(function (o, k) { o.w = lw[k] / tot; }); return out; }
  // the conditional of the pair (i, j): per component the 2-D mean and covariance, and the weights
  function cond2(pp, zs, i, j) { var lw = [], out = [], mx = -Infinity;
    pp.forEach(function (q) { var a = q.Lam[i][i], b = q.Lam[i][j], d = q.Lam[j][j], det = a * d - b * b, c11 = d / det, c12 = -b / det, c22 = a / det;
      var ri = q.v[i] - (a * q.dz[i] + b * q.dz[j]), rj = q.v[j] - (b * q.dz[i] + d * q.dz[j]), mi = q.m[i] - (c11 * ri + c12 * rj), mj = q.m[j] - (c12 * ri + c22 * rj);
      var ei = zs[i] - mi, ej = zs[j] - mj, quad = a * ei * ei + 2 * b * ei * ej + d * ej * ej, part = -0.5 * (quad - Math.log(det) + 2 * Math.log(2 * Math.PI)), l = q.full - part;
      out.push({ mi: mi, mj: mj, c11: c11, c12: c12, c22: c22 }); lw.push(l); if (l > mx) mx = l; });
    var tot = 0; lw = lw.map(function (l) { var w = Math.exp(l - mx); tot += w; return w; }); out.forEach(function (o, k) { o.w = lw[k] / tot; }); return out; }
  function gridOf(pooled, j, G) { var lo = Infinity, hi = -Infinity; pooled.forEach(function (r) { if (r[j] < lo) lo = r[j]; if (r[j] > hi) hi = r[j]; });
    var pad = 0.05 * (hi > lo ? hi - lo : 0.01); lo = Math.max(1e-4, lo - pad); hi = Math.min(1 - 1e-4, hi + pad); var u = []; for (var g = 0; g < G; g++) u.push(lo + (hi - lo) * (g + 0.5) / G); return { u: u, lo: lo, hi: hi }; }
  function medianDraw(pooled) { var Z = pooled.map(function (r) { return r.map(logit); }), md = [], sd = [], j;
    for (j = 0; j < P; j++) { var c = col(Z, j); md.push(quantileS(sorted(c), 0.5)); sd.push(Math.sqrt(variance(c))); }
    var best = 0, bv = Infinity; Z.forEach(function (z, i) { var t = 0; for (var a = 0; a < P; a++) t += Math.pow((z[a] - md[a]) / sd[a], 2); if (t < bv) { bv = t; best = i; } }); return best; }
  function condDrawIndices(seed, n, npool) { var r = rng((seed + 777) >>> 0), out = []; for (var k = 0; k < n; k++) out.push(Math.floor(r() * npool)); return out; }
  // everything the conditional panels draw: the point, the 1-D conditionals of every parameter on its grid, the 2-D
  // conditionals of every pair (components below 1e-12 of weight dropped), and the conditional correlation matrix
  function conditional(res, ex, opts) { var pooled = res.pooled, Xm = mixture(ex, res.rows), G = opts.grid, i0 = opts.point === 'median' ? medianDraw(pooled) : Math.min(pooled.length - 1, Math.max(0, opts.draw | 0));
    var zs = pooled[i0].map(logit), pp = prep(Xm, zs), grids = [], one = [], two = {}, a, b, g, h;
    for (a = 0; a < P; a++) grids.push(gridOf(pooled, a, G));
    for (a = 0; a < P; a++) { var cs = cond1(pp, zs, a), U = grids[a].u, f = U.map(function (u) { var z = logit(u), t = 0; cs.forEach(function (c) { if (c.w > 1e-12) t += c.w * Math.exp(-0.5 * (z - c.mu) * (z - c.mu) / c.s2) / Math.sqrt(2 * Math.PI * c.s2); }); return t / (u * (1 - u)); });
      one.push({ lo: grids[a].lo, hi: grids[a].hi, f: f }); }
    for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) { var c2 = cond2(pp, zs, a, b).filter(function (c) { return c.w > 1e-12; }), Ua = grids[a].u, Ub = grids[b].u, H = [];
      for (g = 0; g < G; g++) { H.push([]); var za = logit(Ua[g]); for (h = 0; h < G; h++) { var zb = logit(Ub[h]), t = 0;
        c2.forEach(function (c) { var det = c.c11 * c.c22 - c.c12 * c.c12, ea = za - c.mi, eb = zb - c.mj; t += c.w * Math.exp(-0.5 * (c.c22 * ea * ea - 2 * c.c12 * ea * eb + c.c11 * eb * eb) / det) / (2 * Math.PI * Math.sqrt(det)); });
        H[g].push(t / (Ua[g] * (1 - Ua[g]) * Ub[h] * (1 - Ub[h]))); } }
      two[a + ',' + b] = H; }
    var idx = condDrawIndices(opts.seed, opts.n, pooled.length), Rc = []; for (a = 0; a < P; a++) Rc.push(new Array(P).fill(0));
    idx.forEach(function (i) { var z2 = pooled[i].map(logit), p2 = prep(Xm, z2);
      for (a = 0; a < P; a++) for (b = a + 1; b < P; b++) { var cc = cond2(p2, z2, a, b), m1 = 0, m2 = 0, s11 = 0, s12 = 0, s22 = 0;
        cc.forEach(function (c) { m1 += c.w * c.mi; m2 += c.w * c.mj; s11 += c.w * (c.c11 + c.mi * c.mi); s12 += c.w * (c.c12 + c.mi * c.mj); s22 += c.w * (c.c22 + c.mj * c.mj); });
        s11 -= m1 * m1; s12 -= m1 * m2; s22 -= m2 * m2; Rc[a][b] += s12 / Math.sqrt(s11 * s22); } });
    for (a = 0; a < P; a++) { Rc[a][a] = 1; for (b = a + 1; b < P; b++) { Rc[a][b] /= idx.length; Rc[b][a] = Rc[a][b]; } }
    return { point: i0, zs: zs, u: pooled[i0].slice(), draws: idx, grids: grids.map(function (q) { return { lo: q.lo, hi: q.hi }; }), one: one, two: two, ccorr: Rc, G: G }; }
  // ------------------------------------------------------------------ the posterior predictive check
  function features(x) { var thr = D.ppc.thr, armed = true, ups = [], i, s = 0, mx = -Infinity;
    for (i = 0; i < x.length; i++) { s += x[i]; if (x[i] > mx) mx = x[i]; if (i > 0) { if (armed && x[i] >= thr && x[i - 1] < thr) { ups.push(i); armed = false; } else if (!armed && x[i] < 0.5 * thr) armed = true; } }
    var iv = []; for (i = 1; i < ups.length; i++) iv.push((ups[i] - ups[i - 1]) * D.dt);
    var cv = null; if (iv.length >= 2) { var m = iv.reduce(function (a, b) { return a + b; }, 0) / iv.length; cv = Math.sqrt(iv.reduce(function (a, b) { return a + (b - m) * (b - m); }, 0) / (iv.length - 1)) / m; }
    return [s / x.length / D.dt, ups.length * 60 / D.tw, cv, mx]; }
  function tailP(sims, v) { var s = sims.filter(function (q) { return q !== null; }); if (v === null || !s.length) return null; var lo = 0, hi = 0; s.forEach(function (q) { if (q <= v) lo++; if (q >= v) hi++; });
    return Math.min(1, 2 * Math.min(1 + lo, 1 + hi) / (1 + s.length)); }
  function bandOf(X) { var W = X[0].length, q = [[], [], []]; for (var t = 0; t < W; t++) { var c = sorted(X.map(function (r) { return r[t]; })); q[0].push(quantileS(c, 0.05)); q[1].push(quantileS(c, 0.5)); q[2].push(quantileS(c, 0.95)); } return q; }
  function ppc(ex, n) { var Pd = D.ppc, sc = function (r) { return r.map(function (v) { return v / 1000; }); }, post = Pd[ex].post.slice(0, n).map(sc), prior = Pd.prior.slice(0, n).map(sc), rec = sc(Pd[ex].rec);
    var fp = post.map(features), fpr = prior.map(features), fr = features(rec);
    return { w: Pd.w, c: Pd.c, k: Pd.k, n: n, rec: rec, band: bandOf(post), pband: bandOf(prior), recF: fr, postF: fp, priorF: fpr, p: [0, 1, 2, 3].map(function (i) { return tailP(fp.map(function (f) { return f[i]; }), fr[i]); }) }; }
  return { logit: logit, phys: phys, logpar: logpar, mixture: mixture, prep: prep, cond1: cond1, cond2: cond2, medianDraw: medianDraw, condDrawIndices: condDrawIndices, conditional: conditional,
    features: features, tailP: tailP, bandOf: bandOf, ppc: ppc, rng: rng, streamSeed: streamSeed, windowDraws: windowDraws, quantileS: quantileS, sorted: sorted, summary: summary, covariance: covariance, corrOf: corrOf, eigh: eigh, aoe: aoe,
    pValue: pValue, ibeta: ibeta, betaPpf: betaPpf, gateSize: gateSize, binomPpf: binomPpf, hist: hist, hist2: hist2, col: col, windowsIn: windowsIn, infer: infer, coverage: coverage, band: band };
}
// @end
if (typeof module !== 'undefined') module.exports = { postCore: postCore };
