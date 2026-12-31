// The Posteriors layout's computations (Posteriors.dc.html; contract V10). Pure functions; no double braces and no closing
// script tag (inlined by gen_post.py). The data are the frame's ILLUSTRATIVE model (post_data.py): the page draws its
// posterior samples from it with a seeded generator that post_data.py replays bit for bit in its integer part, and
// every number drawn is computed here from those draws with the estimator the note names:
//   quantiles                numpy.quantile's default (linear interpolation between order statistics)
//   contraction              1 - var(ddof 1) / (1/12) in block 35's unit box (hpc/pipeline/evaluation/ev_rec_metrics.py
//                            window_summary -> ev_metrics.recovery_arrays; the prior's variance on [0, 1] is 1/12)
//   the mixture              over the windows: their draws pooled, each window weighing the same
//                            (ev_rec_metrics.well_summary, R4; sbitool/infer.py mix_q05 .. mix_q95)
//   the node's posterior     pi_n, the product over the node's windows of each window's posterior (sbitool/poststruct.py
//                            NodeDensity). Here every window's is ONE Gaussian in u (windowGauss), so the product is a
//                            Gaussian too, cut to the unit box: its draws are independent, by rejection at the box
//   the best vector          the candidate (per window its K_h draws of highest density) of the highest product
//   correlation, covariance  Pearson's r and the covariance (ddof 1) of the node's draws in u (numpy.corrcoef, numpy.cov)
//   stiff and sloppy         the eigenvalues and eigenvectors (Jacobi rotations; numpy.linalg.eigh in the reference) of
//                            the covariance in log-parameters, each vector's largest component positive
//   the conditionals         the product's density on a grid of G points per axis over the range of the node's draws (at the best
//                            vector: of the candidates) widened by 5 %, both ends included (sbitool/conditionals.py, posteriors.py
//                            block E3), resolved when its width is 0.6 grid steps or more
//   the gate                 p = (1 + #{T_null >= T}) / (1 + N_null) (hpc/pipeline/evaluation/ev_gate.py gate, R8);
//                            flagged when p < alpha (sbitool/infer.py); k_gate and the size band (ev_rec_metrics.py
//                            gate_size, R9, R10: Beta(k, N_null + 1 - k), its central interval at the level)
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
  // the draws of window w: n_post rows of P values, member-major (member k's n_post / M draws from seed + k); its stream is that of its
  // row among the windows fed, as in the engine: with other windows fed a window gets other draws of the same posterior
  function windowDraws(ex, w, seed, nPost, row) {
    var win = ex.windows[w], L = ex.L[win.L], mu = win.mu, dm = ex.dm, per = Math.floor(nPost / M), rows = [], e = new Array(P);
    for (var m = 0; m < M; m++) { var r = rng(streamSeed(seed, m, row));
      for (var j = 0; j < per; j++) { normals(r, P, e); var u = new Array(P);
        for (var a = 0; a < P; a++) { var z = mu[a] + win.ms * dm[m][a], La = L[a]; for (var b = 0; b <= a; b++) z += La[b] * e[b]; u[a] = 1 / (1 + Math.exp(-z)); }
        rows.push(u); } }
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
  // ------------------------------------------------------------------ histograms (numpy.histogram on [lo, hi], the last bin closed)
  function hist(xs, bins, lo, hi, density) { var h = new Array(bins).fill(0), w = (hi - lo) / bins, n = 0;
    for (var i = 0; i < xs.length; i++) { var x = xs[i]; if (x < lo || x > hi) continue; var k = Math.floor((x - lo) / w); if (k >= bins) k = bins - 1; h[k]++; n++; }
    return density ? h.map(function (c) { return c / (n * w); }) : h; }
  function hist2(xs, ys, bins) { var H = [], i; for (i = 0; i < bins; i++) H.push(new Array(bins).fill(0));
    for (i = 0; i < xs.length; i++) { var a = Math.min(bins - 1, Math.floor(xs[i] * bins)), b = Math.min(bins - 1, Math.floor(ys[i] * bins)); if (a >= 0 && b >= 0) H[a][b]++; } return H; }
  // ------------------------------------------------------------------ one recording: the windows' own draws, their mixture, the networks
  function windowsIn(span) { var out = []; D.ex.well.windows.forEach(function (w, i) { if (w.t0 >= span[0] - 1e-9 && w.t0 + D.tw <= span[1] + 1e-9) out.push(i); }); return out; }
  function byContraction(S) { var o = []; for (var j = 0; j < P; j++) o.push(j); return o.sort(function (a, b) { return S.contraction[b] - S.contraction[a] || a - b; }); }
  function infer(exKey, seed, nPost, rows) {
    var ex = D.ex[exKey], per = Math.floor(nPost / M), pooled = [], byWin = [], perWin = [], mem = [], m;
    for (m = 0; m < M; m++) mem.push([]);
    rows.forEach(function (w, at) { var d = windowDraws(ex, w, seed, nPost, at); byWin.push(d); for (var i = 0; i < d.length; i++) { pooled.push(d[i]); mem[Math.floor(i / per)].push(d[i]); }
      var s = summary(d); perWin.push({ w: w, q05: s.q05, q50: s.q50, q95: s.q95, contraction: s.contraction }); });
    if (!pooled.length) return null;
    var S = summary(pooled), members = mem.map(function (rs) { var s = summary(rs); return { q05: s.q05, q50: s.q50, q95: s.q95 }; });
    return { ex: exKey, seed: seed, nPost: nPost, rows: rows, pooled: pooled, byWin: byWin, S: S, order: byContraction(S), perWin: perWin, members: members }; }
  // the structure of a set of draws: summary, Pearson's r in u, the eigen-decomposition in log-parameters (the value over its
  // range's width where the range is not positive), the two orders
  function structure(U) { var S = summary(U), R = corrOf(covariance(U)), E = eigh(covariance(U.map(function (r) { return r.map(logpar); })));
    return { S: S, r: R, lam: E.vals, vecs: E.vecs, order: byContraction(S), aoe: aoe(R) }; }
  function gateFlags(exKey, rows) { return rows.map(function (w) { return pValue(D.ex[exKey].gate_c[w], D.gate.null_c) < D.gate.alpha; }); }
  // ------------------------------------------------------------------ the model's coordinates
  function phys(u, j) { var m = D.model[j], lo = m.range[0], hi = m.range[1]; return m.log ? lo * Math.pow(hi / lo, u) : lo + u * (hi - lo); }
  function logpar(u, j) { var m = D.model[j], lo = m.range[0], hi = m.range[1]; return lo > 0 ? Math.log(phys(u, j)) : phys(u, j) / (hi - lo); }
  // ------------------------------------------------------------------ the node's posterior: a product of Gaussians in u
  function cholInv(L) { var n = L.length, I = [], i, j, k; for (i = 0; i < n; i++) { I.push(new Array(n).fill(0)); }
    for (j = 0; j < n; j++) { for (i = j; i < n; i++) { var s = i === j ? 1 : 0; for (k = j; k < i; k++) s -= L[i][k] * I[k][j]; I[i][j] = s / L[i][i]; } }   // I = L^{-1}
    var Lam = []; for (i = 0; i < n; i++) { Lam.push(new Array(n).fill(0)); for (j = 0; j < n; j++) { var t = 0; for (k = Math.max(i, j); k < n; k++) t += I[k][i] * I[k][j]; Lam[i][j] = t; } }
    var ld = 0; for (i = 0; i < n; i++) ld += 2 * Math.log(L[i][i]); return { Lam: Lam, ld: ld }; }
  // window w's posterior as ONE Gaussian IN u: its mean 1 / (1 + exp(-z)) at the centre z of its networks' centres, its covariance
  // that of the window's class in z carried to u by the slopes m (1 - m); A its inverse, ld the log determinant
  function windowGauss(exKey, w) { var ex = D.ex[exKey], win = ex.windows[w], inv = ex.L.map(cholInv)[win.L], m = [], d = [], ld = inv.ld, a, k;
    for (a = 0; a < P; a++) { var t = 0; for (k = 0; k < M; k++) t += ex.dm[k][a]; m.push(1 / (1 + Math.exp(-(win.mu[a] + win.ms * t / M)))); d.push(m[a] * (1 - m[a])); ld += 2 * Math.log(d[a]); }
    return { m: m, ld: ld, A: inv.Lam.map(function (row, i) { return row.map(function (v, j) { return v / (d[i] * d[j]); }); }) }; }
  function times(A, x) { return A.map(function (row) { var t = 0; for (var j = 0; j < P; j++) t += row[j] * x[j]; return t; }); }
  function chol(A) { var n = A.length, L = [], i, j, k; for (i = 0; i < n; i++) { L.push(new Array(n).fill(0)); for (j = 0; j <= i; j++) { var s = A[i][j]; for (k = 0; k < j; k++) s -= L[i][k] * L[j][k]; L[i][j] = i === j ? Math.sqrt(s) : s / L[j][j]; } } return L; }
  function foreSolve(L, e) { var n = L.length, y = []; for (var i = 0; i < n; i++) { var s = e[i]; for (var k = 0; k < i; k++) s -= L[i][k] * y[k]; y.push(s / L[i][i]); } return y; }        // L y = e
  function backSolve(L, e) { var n = L.length, x = new Array(n); for (var i = n - 1; i >= 0; i--) { var s = e[i]; for (var k = i + 1; k < n; k++) s -= L[k][i] * x[k]; x[i] = s / L[i][i]; } return x; }   // L^T x = e
  // the product over the windows `rows`: precision A = sum A_w, mean m, `top` the log of the product at its mean [nats]
  function nodeOf(exKey, rows) { var G = rows.map(function (w) { return windowGauss(exKey, w); }), A = [], b = new Array(P).fill(0), c = 0, i, j;
    for (i = 0; i < P; i++) A.push(new Array(P).fill(0));
    G.forEach(function (g) { var v = times(g.A, g.m); for (i = 0; i < P; i++) { b[i] += v[i]; c += g.m[i] * v[i]; for (j = 0; j < P; j++) A[i][j] += g.A[i][j]; } c += g.ld + P * Math.log(2 * Math.PI); });
    var L = chol(A), m = backSolve(L, foreSolve(L, b)), Am = times(A, m), mm = 0; for (i = 0; i < P; i++) mm += m[i] * Am[i];
    return { A: A, L: L, m: m, top: -0.5 * (c - mm), windows: G }; }
  function quad(A, m, u) { var t = 0; for (var i = 0; i < P; i++) { var s = 0; for (var j = 0; j < P; j++) s += A[i][j] * (u[j] - m[j]); t += (u[i] - m[i]) * s; } return t; }
  function logJoint(N, u) { return N.top - 0.5 * quad(N.A, N.m, u); }
  // the candidates: of every window its Kh draws of highest density under that window's posterior; the best vector: the one of the highest product
  function candidates(N, draws, Kh) { var out = []; draws.forEach(function (d, w) { var g = N.windows[w], l = d.map(function (u, i) { return { i: i, q: quad(g.A, g.m, u) }; }); l.sort(function (a, b) { return a.q - b.q || a.i - b.i; }); l.slice(0, Kh).forEach(function (o) { out.push(d[o.i]); }); }); return out; }
  function bestOf(N, cand) { var best = null; cand.forEach(function (u) { var J = logJoint(N, u); if (!best || J > best.J) best = { u: u.slice(), J: J }; }); return best; }
  // S draws of the node's posterior: the Gaussian's, those outside the unit box left out
  function nodeDraws(N, S, seed) { var r = rng(streamSeed(seed, 97, 0)), out = [], e = new Array(P), tried = 0;
    while (out.length < S) { normals(r, P, e); tried++; var x = backSolve(N.L, e), ok = true; for (var a = 0; a < P; a++) { x[a] += N.m[a]; if (!(x[a] > 0 && x[a] < 1)) ok = false; } if (ok) out.push(x); if (tried > 200 * S) throw new Error('the product lies outside the unit box'); }
    return out; }
  // the draws of a chain that started far away and still approaches the others (post_data.py slowed): displaced by shift exp(-t / tau)
  function slowed(U, keep, chain, shift, tau) { return U.map(function (u, s) { if (Math.floor(s / keep) !== chain) return u; var f = Math.exp(-(s % keep) / tau); return u.map(function (v, a) { return Math.min(0.999, Math.max(0.001, v + shift[a] * f)); }); }); }
  // each axis' range of a set of points widened by 5 % of it on each side, within the box (sbitool/poststruct.py limits)
  function limitsOf(U) { var out = []; for (var a = 0; a < P; a++) { var lo = Infinity, hi = -Infinity; for (var i = 0; i < U.length; i++) { if (U[i][a] < lo) lo = U[i][a]; if (U[i][a] > hi) hi = U[i][a]; } out.push([Math.max(0, lo - 0.05 * (hi - lo)), Math.min(1, hi + 0.05 * (hi - lo))]); } return out; }
  // the average over nodes (the user's definition, D-350): element by element, every node with the weight 1 / K; lo and hi the least and the
  // greatest, sd the sample standard deviation (K - 1). An element that is not a number in one node has none; n counts the nodes that lack it
  function average(vs) { var out = { mean: [], lo: [], hi: [], sd: [], n: [] }, K = vs.length, i, k; for (i = 0; i < vs[0].length; i++) { var t = 0, lo = Infinity, hi = -Infinity, q = 0, gone = 0; for (k = 0; k < K; k++) { var v = vs[k][i]; if (!isFinite(v)) { gone++; continue; } t += v; if (v < lo) lo = v; if (v > hi) hi = v; }
      var m = gone ? NaN : t / K; for (k = 0; k < K; k++) q += (vs[k][i] - m) * (vs[k][i] - m); out.mean.push(m); out.lo.push(gone ? NaN : lo); out.hi.push(gone ? NaN : hi); out.sd.push(gone || K < 2 ? NaN : Math.sqrt(q / (K - 1))); out.n.push(gone); } return out; }
  // a function known at the points g (rising), read as the lines through its values, zero outside them (numpy.interp, left = right = 0)
  function interp(x, g, f) { var out = new Array(x.length), k = 0, n = g.length; for (var i = 0; i < x.length; i++) { var u = x[i]; if (u < g[0] || u > g[n - 1]) { out[i] = 0; continue; } while (k < n - 2 && g[k + 1] < u) k++; while (k > 0 && g[k] > u) k--; out[i] = u === g[k + 1] ? f[k + 1] : u === g[k] ? f[k] : f[k] + (f[k + 1] - f[k]) / (g[k + 1] - g[k]) * (u - g[k]); } return out; }
  // the nodes' conditionals averaged (specs/SPEC.md, D-350, point 5 (iii) and (iv)). One parameter: on the union of the K grids, exact at every
  // point, with beside each end of a grid inside the union the next number outside it, where that node's density is 0 (sbitool/conditionals.py). Two: each table bilinear on the common grid xa x xb, scaled so that its sum times the cell is 1 (as each table is), then the mean
  function nextTo(x, up) { var f = new Float64Array([x]), w = new Uint32Array(f.buffer), lo = new Uint8Array(new Uint32Array([1]).buffer)[0] ? 0 : 1, hi = 1 - lo; if (up) { w[lo] = w[lo] + 1; if (w[lo] === 0) w[hi] = w[hi] + 1; } else { if (w[lo] === 0) w[hi] = w[hi] - 1; w[lo] = w[lo] - 1; } return f[0]; }   // numpy.nextafter of x > 0
  function unionGrid(gs) { var lo = Math.min.apply(null, gs.map(function (g) { return g[0]; })), hi = Math.max.apply(null, gs.map(function (g) { return g[g.length - 1]; })), out = [].concat.apply([], gs.map(function (g) { return [nextTo(g[0], false), nextTo(g[g.length - 1], true)]; })).filter(function (v) { return v > lo && v < hi; }), all = [].concat.apply(out, gs).sort(function (a, b) { return a - b; }); return all.filter(function (v, i) { return !i || v !== all[i - 1]; }); }
  function onGrid(T, ga, gb, xa, xb) { var rows = T.map(function (row) { return interp(xb, gb, row); }), cols = xb.map(function (x, j) { return interp(xa, ga, rows.map(function (row) { return row[j]; })); }), t = 0; cols.forEach(function (c) { c.forEach(function (v) { t += v; }); }); var sc = 1 / (t * (xa[1] - xa[0]) * (xb[1] - xb[0])); return xa.map(function (x, i) { return cols.map(function (c) { return c[i] * sc; }); }); }
  function logUniformVar(lo, hi) { var h = 0.5 * Math.log(hi / lo); return 1 - Math.pow(h / Math.sinh(h), 2); }   // Var[ln x], x uniform on [lo, hi]
  // ------------------------------------------------------------------ its conditionals on a grid (sbitool/conditionals.py)
  var EPS = 1e-6, NARROW_MIN = 0.6, MAX_G = 200;
  // the grid of an axis over L = [lo, hi]; `per` its points per unit of u
  function ends(L) { return [Math.max(L[0], EPS), Math.min(L[1], 1 - EPS)]; }
  function perU(G, L) { var e = ends(L); return (G - 1) / (e[1] - e[0]); }
  function gridAt(G, L) { var o = [], e = ends(L); for (var k = 0; k < G; k++) o.push(e[0] + k * (e[1] - e[0]) / (G - 1)); return o; }
  // one parameter's: the density at the grid's points (its sum times the step is 1), and its width in grid steps
  function condOne(N, us, a, G, lim) { var u = gridAt(G, lim[a]), g = times(N.A, us.map(function (v, i) { return v - N.m[i]; })), Aa = N.A[a][a], mu = us[a] - g[a] / Aa, l = u.map(function (x) { return -0.5 * Aa * (x - mu) * (x - mu); }), mx = Math.max.apply(null, l), t = 0, s1 = 0, s2 = 0;
    var w = l.map(function (v, k) { var q = Math.exp(v - mx); t += q; s1 += q * k; s2 += q * k * k; return q; }), sc = perU(G, lim[a]) / t;
    return { f: w.map(function (v) { return v * sc; }), narrow: Math.sqrt(Math.max(0, s2 / t - s1 * s1 / t / t)) }; }
  // two parameters', a's index first: its width (the square root of the covariance's smallest eigenvalue, in grid steps), its
  // correlation r (not a number when one of the two does not vary on the grid), and with `keep` the density
  function condPairAt(N, us, g, a, b, G, lim, keep) { var Aa = N.A[a][a], Ab = N.A[b][b], Ac = N.A[a][b], det = Aa * Ab - Ac * Ac, ma = us[a] - (Ab * g[a] - Ac * g[b]) / det, mb = us[b] - (Aa * g[b] - Ac * g[a]) / det, ua = gridAt(G, lim[a]), ub = gridAt(G, lim[b]), mx = -Infinity, L = [], i, j;
    for (i = 0; i < G; i++) { var da = ua[i] - ma, row = new Float64Array(G), q0 = Aa * da * da, q1 = 2 * Ac * da; for (j = 0; j < G; j++) { var db = ub[j] - mb, v = -0.5 * (q0 + q1 * db + Ab * db * db); row[j] = v; if (v > mx) mx = v; } L.push(row); }
    var t = 0, s1 = 0, s2 = 0, s11 = 0, s12 = 0, s22 = 0; for (i = 0; i < G; i++) for (j = 0; j < G; j++) { var w = L[i][j] - mx; if (w < -745) { L[i][j] = 0; continue; } w = Math.exp(w); L[i][j] = w; t += w; s1 += w * i; s2 += w * j; s11 += w * i * i; s12 += w * i * j; s22 += w * j * j; }
    s1 /= t; s2 /= t; var c11 = Math.max(0, s11 / t - s1 * s1), c22 = Math.max(0, s22 / t - s2 * s2), c12 = s12 / t - s1 * s2, half = (c11 + c22) / 2, out = { narrow: Math.sqrt(Math.max(0, half - Math.sqrt(Math.pow((c11 - c22) / 2, 2) + c12 * c12))), r: c11 > 0 && c22 > 0 ? c12 / Math.sqrt(c11 * c22) : NaN };
    if (keep) { var sc = perU(G, lim[a]) * perU(G, lim[b]) / t; out.f = L.map(function (row) { return Array.from(row, function (v) { return v * sc; }); }); } return out; }
  function resolved(q) { return q.narrow >= NARROW_MIN && !(typeof q.r === 'number' && isNaN(q.r)); }
  // the grid that would resolve the narrowest of the unresolved (conditionals.grid_needed, grid_exceeds): {need, exceeds}; need null when
  // nothing can be said or the largest grid that can be asked for is too small
  function gridNeeded(list, G) { var need = null; list.forEach(function (q) { if (resolved(q) || !(q.narrow > 0)) return; var g = 1 + (G - 1) * NARROW_MIN / q.narrow; if (need === null || g > need) need = g; }); return need === null ? { need: null, exceeds: false } : need > MAX_G ? { need: null, exceeds: true } : { need: Math.ceil(need), exceeds: false }; }
  function condDrawIndices(seed, n, S) { var r = rng((seed + 777) >>> 0), o = [], k; for (k = 0; k < S; k++) o.push(k); for (k = 0; k < Math.min(n, S); k++) { var j = k + Math.floor(r() * (S - k)), t = o[k]; o[k] = o[j]; o[j] = t; } return o.slice(0, n); }   // each draw once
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
  return { phys: phys, logpar: logpar, features: features, tailP: tailP, bandOf: bandOf, ppc: ppc, rng: rng, streamSeed: streamSeed, windowDraws: windowDraws, quantileS: quantileS, sorted: sorted, summary: summary, covariance: covariance, corrOf: corrOf, eigh: eigh, aoe: aoe,
    pValue: pValue, ibeta: ibeta, betaPpf: betaPpf, gateSize: gateSize, gateFlags: gateFlags, hist: hist, hist2: hist2, col: col, windowsIn: windowsIn, infer: infer, structure: structure,
    times: times, chol: chol, windowGauss: windowGauss, nodeOf: nodeOf, logJoint: logJoint, average: average, interp: interp, unionGrid: unionGrid, onGrid: onGrid, candidates: candidates, bestOf: bestOf, slowed: slowed, limitsOf: limitsOf, nodeDraws: nodeDraws, logUniformVar: logUniformVar, gridAt: gridAt, condOne: condOne, condPairAt: condPairAt, resolved: resolved, gridNeeded: gridNeeded, condDrawIndices: condDrawIndices };
}
// @end
if (typeof module !== 'undefined') module.exports = { postCore: postCore };
