// The data-analysis layout's computations (Analysis.dc.html, D-221). Pure functions; no "{{" and no closing script tag
// (inlined). D is ONE recording of an_data.json (an_build.py): the spike trains the package detected on the
// SpikeInterface chain, the envelope of the preprocessed voltage, and what SpikeInterface returns about it (the
// Metadata and State pages). Every rule is cited at its function: the package's code, SpikeInterface 0.106's widgets,
// the burst definition (shared/bursts.md), the contract's map rule, SciPy / NumPy / matplotlib for the references.
// Checked by an_check.js against an_ref.py.
function analysisCore(D) {
  var R0 = D.recording, KIND = R0.kind || 'voltage', FS = R0.fs, T_REC = R0.n_samples / R0.fs, GW = R0.grid_width, BASE = R0.index_base, PITCH = R0.pitch_um, P = R0.P;
  // sbitool/session.py CV_MIN_SPIKES = 4
  var CV_MIN = 4;
  // the workbench's thresholds (the extractor's default mfr_threshold_hz 0.1 Hz; the upper one PROPOSED, off)
  var THETA = 0.1, MAXHZ = null;
  // shared/bursts.md: the five thresholds and their defaults
  var BURST_DEFAULT = { a: 0.17, b: 0.3, g: 0.2, dmin: 0.01, m: 3 };
  // spikeinterface 0.106 widgets/isi_distribution.py ISIDistributionWidget: window_ms 100.0, bin_ms 1.0
  var ISI_DEFAULT = { window_ms: 100.0, bin_ms: 1.0 };
  // the code's extraction defaults used by the pooled trace (prep_core DEFAULTS = the extractor's)
  var W_SIZE = 0.02, GAUSS_W = 0.04;
  function rec() {
    var ids = R0.ids.slice(), coords = {}, spikes = {}, times = {};
    ids.forEach(function (e, i) { coords[e] = R0.coords[i]; spikes[e] = R0.spikes[i];
      times[e] = R0.spikes[i].map(function (q) { return q / FS; }); });      // session.py: t = sample / fs_raw_hz [s]
    return { name: R0.name, file: R0.file, fs: FS, n_samples: R0.n_samples, T_rec: T_REC, ids: ids, coords: coords, spikes: spikes, times: times, P: P };
  }
  var R = rec();
  // ------------------------------------------------------------------ which electrodes are analysed
  // sbitool/windows.py subregions: MFR_e = N_e / T_rec over the WHOLE recording (mean_firing_rates); an electrode
  // below mfr_threshold_hz is not valid; the excluded ones are removed. The upper threshold is PROPOSED (mfr_max_hz).
  function mfr() { var m = {}; R.ids.forEach(function (e) { m[e] = R.spikes[e].length / T_REC; }); return m; }
  var MFR = mfr();
  function status(hand, theta, max) {
    var H = {}, out = {}; (hand || []).forEach(function (e) { H[e] = true; });
    R.ids.forEach(function (e) { out[e] = H[e] ? 'hand' : MFR[e] < theta ? 'below' : (max !== null && max !== undefined && MFR[e] > max) ? 'above' : 'ok'; });
    return out;
  }
  function analysed(st) { return R.ids.filter(function (e) { return st[e] === 'ok'; }); }
  // ------------------------------------------------------------------ the statistics of a span
  // sbitool/session.py Session._in_span: t0 <= t < t1; Session.statistics: n, n / (t1 - t0) [Hz] and
  // scipy.stats.variation(np.diff(t)) (std ddof 0 over the mean) for n >= CV_MIN_SPIKES, None otherwise.
  function inSpan(e, t0, t1) { var t = R.times[e], out = []; for (var i = 0; i < t.length; i++) if (t[i] >= t0 && t[i] < t1) out.push(i); return out; }
  function diffs(ts) { var d = []; for (var i = 1; i < ts.length; i++) d.push(ts[i] - ts[i - 1]); return d; }
  function mean(a) { var s = 0; for (var i = 0; i < a.length; i++) s += a[i]; return s / a.length; }
  function cv(ts) { if (ts.length < CV_MIN) return null; var d = diffs(ts), m = mean(d), q = 0;
    for (var i = 0; i < d.length; i++) q += (d[i] - m) * (d[i] - m); return Math.sqrt(q / d.length) / m; }
  // the mean inter-spike interval [s] (contract C7): (s_n - s_1) / (n - 1) over the span, defined for n >= 2; computed
  // by the frame, not yet in the package (Session.statistics returns n, rate_hz, isi_cv)
  function meanIsi(ts) { return ts.length < 2 ? null : (ts[ts.length - 1] - ts[0]) / (ts.length - 1); }
  // ------------------------------------------------------------------ the bursts (shared/bursts.md, MaxInterval)
  // s: the spike times [s] in the span, sorted; th = {a, b, g, dmin, m}. Returns [[p, q], ...], 0-based inclusive.
  // Phase 1: cut at every d_i > b; in a piece [u, v] with v > u, p = the first i in [u, v - 1] with d_i < a, the
  // candidate is (p, v). Phase 2: candidate k merges into its predecessor iff s_{p_k} - s_{q_{k-1}} < g (q_{k-1} the
  // predecessor candidate's own last spike; chains merge). Phase 3: kept iff q - p + 1 >= m and s_q - s_p >= D_min.
  function bursts(s, th) {
    var n = s.length, out = [], cand = [], i; if (n < 2) return out;
    var d = []; for (i = 0; i + 1 < n; i++) d.push(s[i + 1] - s[i]);
    var u = 0;
    function piece(u, v) { if (v === u) return; for (var j = u; j < v; j++) if (d[j] < th.a) { cand.push([j, v]); return; } }
    for (i = 0; i + 1 < n; i++) if (d[i] > th.b) { piece(u, i); u = i + 1; }
    piece(u, n - 1);
    var merged = [], prevQ = -1;
    cand.forEach(function (c) { if (merged.length && s[c[0]] - s[prevQ] < th.g) merged[merged.length - 1][1] = c[1]; else merged.push([c[0], c[1]]); prevQ = c[1]; });
    merged.forEach(function (b) { if (b[1] - b[0] + 1 >= th.m && s[b[1]] - s[b[0]] >= th.dmin) out.push(b); });
    return out;
  }
  // the thresholds' constraints (shared/bursts.md): 0 < a <= b, g >= 0, D_min >= 0, m an integer >= 2
  function burstProblems(th) { var p = [], f = function (x) { return typeof x === 'number' && isFinite(x); };
    if (!(f(th.a) && th.a > 0)) p.push('a > 0'); if (!(f(th.b) && f(th.a) && th.b >= th.a)) p.push('b >= a');
    if (!(f(th.g) && th.g >= 0)) p.push('g >= 0'); if (!(f(th.dmin) && th.dmin >= 0)) p.push('D_min >= 0');
    if (!(f(th.m) && Math.floor(th.m) === th.m && th.m >= 2)) p.push('m an integer >= 2'); return p; }
  // per electrode: everything the analysis shows over [t0, t1) with the thresholds th
  function statsOf(e, t0, t1, th) {
    var idx = inSpan(e, t0, t1), ts = idx.map(function (j) { return R.times[e][j]; }), B = bursts(ts, th), inB = 0;
    var list = B.map(function (b) { inB += b[1] - b[0] + 1; return { e: e, p: idx[b[0]], q: idx[b[1]], start: ts[b[0]], end: ts[b[1]], duration: ts[b[1]] - ts[b[0]], size: b[1] - b[0] + 1 }; });
    var n = idx.length;
    return { count: n, rate: n / (t1 - t0), cv: cv(ts), misi: meanIsi(ts), bcount: B.length, brate: B.length / ((t1 - t0) / 60),
      bshare: n ? inB / n : null, bursts: list, first: idx.length ? idx[0] : 0 };
  }
  function statistics(t0, t1, th) { var out = {}; R.ids.forEach(function (e) { out[e] = statsOf(e, t0, t1, th); }); return out; }
  // ------------------------------------------------------------------ the ISI view (spikeinterface plot_isi_distribution)
  // widgets/isi_distribution.py: bins = np.arange(0, window_ms, bin_ms); times_ms = spike_train / fs * 1000.0;
  // isi = np.diff(times_ms); np.histogram(isi, bins=bins, density=True). Here the sorting is the electrode's spikes in
  // the span. np.arange: ceil(window / bin) values start + i * bin; np.histogram: bins [e_j, e_{j+1}), the last
  // closed, values outside [e_0, e_last] dropped; density: counts / diff(edges) / counts.sum() (NaN when nothing
  // falls in the bins: null here).
  function isiEdges(window_ms, bin_ms) { var L = Math.ceil(window_ms / bin_ms), e = []; for (var i = 0; i < L; i++) e.push(0 + i * bin_ms); return e; }
  function isiHist(e, t0, t1, window_ms, bin_ms) {
    var edges = isiEdges(window_ms, bin_ms), nb = edges.length - 1, cnt = [], i;
    for (i = 0; i < nb; i++) cnt.push(0);
    var idx = inSpan(e, t0, t1), ms = idx.map(function (j) { return R.spikes[e][j] / FS * 1000.0; }), tot = 0;
    if (nb < 1) return { edges: edges, counts: cnt, density: [], n: 0, nIsi: Math.max(0, ms.length - 1) };
    var lo = edges[0], hi = edges[nb];
    for (i = 1; i < ms.length; i++) { var x = ms[i] - ms[i - 1]; if (x < lo || x > hi) continue;
      var a = 0, b = nb; while (b - a > 1) { var m = (a + b) >> 1; if (edges[m] <= x) a = m; else b = m; }   // edges[a] <= x < edges[a+1], last closed
      cnt[a]++; tot++; }
    var dens = cnt.map(function (c, j) { return tot ? c / (edges[j + 1] - edges[j]) / tot : null; });
    return { edges: edges, counts: cnt, density: dens, n: tot, nIsi: Math.max(0, ms.length - 1) };
  }
  // ------------------------------------------------------------------ the raster (spikeinterface plot_rasters)
  // widgets/rasters.py RasterWidget: one row per unit of unit_ids, at y = its index in unit_ids (matplotlib: index 0
  // at the bottom), x = the spike times [s], x_lim = time_range. sort_by_depth (a SortingAnalyzer with unit_locations
  // only): y = the rank of the unit's location y (np.argsort of depths[:, 1]). Here a unit is an electrode with a
  // known contact position, so "by position" ranks by y, then x (a stable order); on this grid ids are row-major, so
  // both orders coincide.
  function rasterOrder(units, order) { var u = units.slice();
    if (order === 'position') u.sort(function (a, b) { var A = R.coords[a], B = R.coords[b]; return (A[0] - B[0]) || (A[1] - B[1]) || (a - b); });
    else u.sort(function (a, b) { return a - b; });
    return u; }
  // ------------------------------------------------------------------ the pooled trace (the code's region trace)
  // sbitool/windows.py traces -> the extractor's subregion_ifrs (hpc/dsn/generate_burst_data.py compute_ifr_trace):
  // K = int(T / Dt) bins, edges k Dt, numpy.histogram counts of t = sample / fs summed over the members,
  // gaussian_filter1d(C, sigma = gaussian_window / Dt) (truncate 4.0, mode reflect), clipped at 0, float32, / n_e,
  // float32 [spikes per bin per electrode]. Here the members are the raster's electrodes.
  function counts(members, dt) {
    var K = Math.trunc(T_REC / dt), C = new Float64Array(Math.max(K, 0)); if (K < 1) return C;
    var edges = new Float64Array(K + 1); for (var k = 0; k <= K; k++) edges[k] = k * dt;
    members.forEach(function (e) { R.spikes[e].forEach(function (smp) { var t = smp / FS; if (t < edges[0] || t > edges[K]) return;
      if (t === edges[K]) { C[K - 1] += 1; return; } var lo = 0, hi = K; while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (edges[mid] <= t) lo = mid; else hi = mid; } C[lo] += 1; }); });
    return C; }
  function kernel(sigma) { var r = Math.trunc(4.0 * sigma + 0.5), w = [], s = 0;
    for (var m = -r; m <= r; m++) { var g = Math.exp(-0.5 / (sigma * sigma) * m * m); w.push(g); s += g; }
    return { r: r, w: w.map(function (g) { return g / s; }) }; }
  function reflectIdx(i, n) { if (n === 1) return 0; var p = 2 * n; i = ((i % p) + p) % p; return i < n ? i : p - 1 - i; }
  function smooth1(C, sigma) { var n = C.length, out = new Float64Array(n), g = kernel(sigma);
    for (var k = 0; k < n; k++) { var acc = 0; for (var m = -g.r; m <= g.r; m++) acc += g.w[m + g.r] * C[reflectIdx(k + m, n)]; out[k] = acc; } return out; }
  function pooled(members) {
    var C = counts(members, W_SIZE), Rs = smooth1(C, GAUSS_W / W_SIZE), x = new Float32Array(C.length), ne = members.length;
    for (var k = 0; k < C.length; k++) x[k] = ne ? Math.fround(Math.fround(Math.max(Rs[k], 0)) / ne) : 0;
    return { x: x, K: C.length, dt: W_SIZE, n_e: ne };
  }
  // ------------------------------------------------------------------ the map (D-221, "The map across removed electrodes")
  // An electrode is REMOVED when it is excluded, outside the rate thresholds, or the statistic is undefined on it;
  // M_e = 1 on the others. The filled field V*: v_e where M_e = 1; on the removed electrodes the harmonic fill -- each
  // takes the mean of V* over its grid neighbours (up, down, left, right, those that exist), all solved jointly
  // (a linear system, Gaussian elimination with partial pivoting; checked against numpy.linalg.solve). Interpolated
  // mode: colour from the bilinear interpolation of V* (scipy RegularGridInterpolator, "linear"), opacity from the
  // bilinear interpolation of M, at the pixel centres (i + 0.5) ps, i = 0 .. N - 1, N ps = (P - 1) pitch. Smoothing:
  // G[bilinear V*] and G[bilinear M], G = scipy.ndimage.gaussian_filter (mode reflect, truncate 4.0), sigma =
  // map_smooth_um / ps pixels. SpikeInterface's own activity map (Probe.to_image) triangulates instead: said in the
  // explanation only.
  var PX_PER_PITCH = 8;
  function grid(vals) { var V = [], M = []; for (var r = 0; r < P; r++) { V.push(new Float64Array(P)); M.push(new Float64Array(P)); }
    R.ids.forEach(function (e) { var rc = R.coords[e], x = vals[e]; if (x !== null && x !== undefined && isFinite(x)) { V[rc[0]][rc[1]] = x; M[rc[0]][rc[1]] = 1; } });
    return { V: V, M: M }; }
  function solve(A, b) {   // Gaussian elimination with partial pivoting, A x = b (A square, dense)
    var n = b.length, i, j, k; A = A.map(function (r) { return Float64Array.from(r); }); b = Float64Array.from(b);
    for (k = 0; k < n; k++) { var p = k, mx = Math.abs(A[k][k]); for (i = k + 1; i < n; i++) if (Math.abs(A[i][k]) > mx) { mx = Math.abs(A[i][k]); p = i; }
      if (p !== k) { var t = A[k]; A[k] = A[p]; A[p] = t; var tb = b[k]; b[k] = b[p]; b[p] = tb; }
      for (i = k + 1; i < n; i++) { var f = A[i][k] / A[k][k]; if (f === 0) continue; for (j = k; j < n; j++) A[i][j] -= f * A[k][j]; b[i] -= f * b[k]; } }
    var x = new Float64Array(n); for (i = n - 1; i >= 0; i--) { var s = b[i]; for (j = i + 1; j < n; j++) s -= A[i][j] * x[j]; x[i] = s / A[i][i]; } return x; }
  function fill(G) {
    var V = G.V.map(function (r) { return Float64Array.from(r); }), M = G.M, idx = {}, unk = [], r, c, any = false;
    for (r = 0; r < P; r++) for (c = 0; c < P; c++) { if (M[r][c] === 1) any = true; else { idx[r + ',' + c] = unk.length; unk.push([r, c]); } }
    if (!any) return null;
    if (!unk.length) return V;
    var n = unk.length, A = [], b = new Float64Array(n);
    unk.forEach(function (q, i) { var row = new Float64Array(n), deg = 0;
      [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(function (d) { var rr = q[0] + d[0], cc = q[1] + d[1]; if (rr < 0 || cc < 0 || rr >= P || cc >= P) return; deg++;
        if (M[rr][cc] === 1) b[i] += V[rr][cc]; else row[idx[rr + ',' + cc]] -= 1; });
      row[i] += deg; A.push(row); });
    var x = solve(A, b); unk.forEach(function (q, i) { V[q[0]][q[1]] = x[i]; }); return V; }
  function bilinear(F) {
    var ps = PITCH / PX_PER_PITCH, N = (P - 1) * PX_PER_PITCH, img = [];
    for (var iy = 0; iy < N; iy++) { var row = new Float64Array(N), y = (iy + 0.5) * ps, ry = Math.min(P - 2, Math.floor(y / PITCH)), ty = (y - ry * PITCH) / PITCH;
      for (var ix = 0; ix < N; ix++) { var x = (ix + 0.5) * ps, cx = Math.min(P - 2, Math.floor(x / PITCH)), tx = (x - cx * PITCH) / PITCH;
        row[ix] = (1 - ty) * ((1 - tx) * F[ry][cx] + tx * F[ry][cx + 1]) + ty * ((1 - tx) * F[ry + 1][cx] + tx * F[ry + 1][cx + 1]); }
      img.push(row); }
    return img; }
  function corr1(A, N, M, g, axis) {   // scipy.ndimage.correlate1d with a symmetric kernel, mode reflect
    var out = []; for (var i = 0; i < N; i++) out.push(new Float64Array(M));
    for (i = 0; i < N; i++) for (var j = 0; j < M; j++) { var acc = 0;
      for (var k = -g.r; k <= g.r; k++) acc += g.w[k + g.r] * (axis === 0 ? A[reflectIdx(i + k, N)][j] : A[i][reflectIdx(j + k, M)]);
      out[i][j] = acc; }
    return out; }
  function gauss2(A, N, sigma) { var g = kernel(sigma); return corr1(corr1(A, N, N, g, 0), N, N, g, 1); }
  // the whole map: {Vs (filled), col (colour field), op (opacity field), N, ps, lo, hi} or null when nothing has a value
  function mapField(vals, smooth_um) {
    var G = grid(vals), Vs = fill(G); if (!Vs) return null;
    var lo = Infinity, hi = -Infinity; R.ids.forEach(function (e) { var rc = R.coords[e]; if (G.M[rc[0]][rc[1]] === 1) { lo = Math.min(lo, G.V[rc[0]][rc[1]]); hi = Math.max(hi, G.V[rc[0]][rc[1]]); } });
    var N = (P - 1) * PX_PER_PITCH, ps = PITCH / PX_PER_PITCH, col = bilinear(Vs), op = bilinear(G.M), bV = col, bM = op;
    if (smooth_um > 0) { var sg = smooth_um / ps; col = gauss2(bV, N, sg); }   // Round 3, R1: the opacity is never smoothed (bilinear M at every width)
    return { Vs: Vs, M: G.M, bV: bV, bM: bM, col: col, op: op, N: N, ps: ps, lo: lo, hi: hi }; }
  // ------------------------------------------------------------------ the whole well
  // the whole-well summary (contract C8): over the analysed electrodes on which the statistic is defined; quartiles
  // numpy.quantile's default (linear), here as numpy.percentile (method "linear"): for p, the position h = (n - 1) p / 100 between the sorted values; numpy's
  // _lerp(a, b, t) = a + (b - a) t, written b - (b - a)(1 - t) where t >= 0.5. Histogram: np.histogram(values,
  // bins=20) over [min, max] (a range of 0 widened to [v - 0.5, v + 0.5], as numpy does).
  function percentile(sorted, p) { var n = sorted.length; if (!n) return null; var h = (n - 1) * (p / 100), lo = Math.floor(h), hi = Math.min(n - 1, lo + 1), t = h - lo;
    var a = sorted[lo], b = sorted[hi], df = b - a; return t >= 0.5 ? b - df * (1 - t) : a + df * t; }
  function wellOf(values, nbins) {
    var v = values.filter(function (x) { return x !== null && x !== undefined && isFinite(x); }).sort(function (a, b) { return a - b; }), n = v.length;
    if (!n) return { n: 0, values: v, q1: null, med: null, q3: null, edges: [], counts: [] };
    var lo = v[0], hi = v[n - 1]; if (lo === hi) { lo -= 0.5; hi += 0.5; }
    var step = (hi - lo) / nbins, edges = []; for (var i = 0; i <= nbins; i++) edges.push(i * step + lo);   // np.linspace(lo, hi, nbins + 1): arange * step + start, the last = stop
    edges[nbins] = hi;
    var cnt = []; for (i = 0; i < nbins; i++) cnt.push(0);
    v.forEach(function (x) { var a = 0, b = nbins; while (b - a > 1) { var m = (a + b) >> 1; if (edges[m] <= x) a = m; else b = m; } cnt[a]++; });
    return { n: n, values: v, q1: percentile(v, 25), med: percentile(v, 50), q3: percentile(v, 75), edges: edges, counts: cnt, min: v[0], max: v[n - 1] };
  }
  // ------------------------------------------------------------------ the whole well's smoothing and the box plots
  // A4: Gaussian kernel density, f(x) = (1 / (n h)) sum_i phi((x - x_i) / h), h = c n^(-1/5) sd (ddof 1) -- scipy.stats.
  // gaussian_kde(x, bw_method=c n^(-1/5)); drawn at the histogram's scale f(x) n w. Fewer than two distinct values: none.
  function kde(values, c, xs) { var v = values.filter(function (x) { return x !== null && x !== undefined && isFinite(x); }), n = v.length;
    if (n < 2) return null; var m = 0, i; for (i = 0; i < n; i++) m += v[i]; m /= n; var q = 0; for (i = 0; i < n; i++) q += (v[i] - m) * (v[i] - m);
    var sd = Math.sqrt(q / (n - 1)); if (!(sd > 0)) return null; var h = c * Math.pow(n, -1 / 5) * sd, k = 1 / (n * h * Math.sqrt(2 * Math.PI));
    return { h: h, f: xs.map(function (x) { var s2 = 0; for (var j = 0; j < n; j++) { var z = (x - v[j]) / h; s2 += Math.exp(-0.5 * z * z); } return k * s2; }) }; }
  // A7: the box plot of one statistic: quartiles numpy.quantile (linear), whiskers the most extreme values within
  // 1.5 IQR of the box (matplotlib.cbook.boxplot_stats, whis 1.5: a whisker never inside the box), points beyond.
  function boxStats(values) { var v = values.filter(function (x) { return x !== null && x !== undefined && isFinite(x); }).sort(function (a, b) { return a - b; }), n = v.length;
    if (!n) return null; var q1 = percentile(v, 25), med = percentile(v, 50), q3 = percentile(v, 75), iqr = q3 - q1, lo = q1 - 1.5 * iqr, hi = q3 + 1.5 * iqr;
    var inLo = v.filter(function (x) { return x >= lo; }), inHi = v.filter(function (x) { return x <= hi; });
    var whislo = !inLo.length || inLo[0] > q1 ? q1 : inLo[0], whishi = !inHi.length || inHi[inHi.length - 1] < q3 ? q3 : inHi[inHi.length - 1];
    return { n: n, q1: q1, med: med, q3: q3, iqr: iqr, whislo: whislo, whishi: whishi, fliers: v.filter(function (x) { return x < whislo || x > whishi; }), min: v[0], max: v[n - 1] }; }
  // ------------------------------------------------------------------ the arrangements (D-221 G6, G7)
  // An arrangement: columns [[width fraction, [row fractions]], ...]; slots s1.. column by column, top to bottom.
  // slotRects: the slots in pixels inside a centre of W x H with a gap between them.
  // D-223 V1: two forms. 'columns' = [[width, [heights]]]: slots column by column, top to bottom; 'bands' =
  // [[height, [widths]]]: slots band by band, left to right. A slot is wide when its width fraction is at least
  // wide_min (the arrangement lists them in wide_slots); a 'wide' panel (a time axis) goes only into a wide slot.
  function slotRects(A, W, H, gap) { var out = [], k = 0;
    if (A.bands) { var y = 0, th = H - gap * (A.bands.length - 1);
      A.bands.forEach(function (b, bi) { var h = b[0] * th, x = 0, tw = W - gap * (b[1].length - 1);
        b[1].forEach(function (f) { k++; out.push({ id: 's' + k, x: x, y: y, w: f * tw, h: h, band: bi, frac: f }); x += f * tw + gap; }); y += h + gap; }); return out; }
    var x0 = 0, cols = A.columns, tw2 = W - gap * (cols.length - 1);
    cols.forEach(function (col, ci) { var w = col[0] * tw2, yy = 0, th2 = H - gap * (col[1].length - 1);
      col[1].forEach(function (f) { k++; out.push({ id: 's' + k, x: x0, y: yy, w: w, h: f * th2, col: ci, frac: col[0] }); yy += f * th2 + gap; });
      x0 += w + gap; }); return out; }
  function isWide(A, sid) { return (A.wide_slots || []).indexOf(sid) >= 0; }
  // G7: a panel whose drawing keeps the probe's aspect is as tall as its header, its drawing at the slot's width and
  // its foot; taller than the slot, the drawing is scaled to the slot's height. In a column the height a panel leaves
  // unused goes to the slot below it; in the bands form a band is as tall as its fraction, except that when every panel
  // in it has a fixed aspect and they need less, the band is as tall as the tallest of them and the height freed goes to
  // the band below. Under the last panel (band) it is ground.
  function layoutPanels(A, slots, W, H, gap, need) {
    var rects = slotRects(A, W, H, gap), out = {};
    if (A.bands) { var byB = {}; rects.forEach(function (r) { (byB[r.band] = byB[r.band] || []).push(r); });
      var carry = 0, y = 0; Object.keys(byB).sort(function (a, b) { return a - b; }).forEach(function (bi) { var R0b = byB[bi], bh = R0b[0].h + carry, fixed = true, tallest = 0, any = false;
        R0b.forEach(function (r) { var p = slots[r.id] || null; if (!p) return; any = true; var want = need(p, r.w); if (want === null) fixed = false; else tallest = Math.max(tallest, Math.min(want, bh)); });
        var use = !any ? 0 : fixed && tallest < bh ? tallest : bh;
        R0b.forEach(function (r) { var p = slots[r.id] || null, want = p ? need(p, r.w) : null, ph = p ? (want !== null && want < use ? want : use) : 0;
          out[r.id] = { slot: r.id, panel: p, x: r.x, y: y, w: r.w, h: ph, room: bh }; });
        carry = bh - use; y += use + (any ? gap : 0); }); return out; }
    var byCol = {};
    rects.forEach(function (r) { (byCol[r.col] = byCol[r.col] || []).push(r); });
    Object.keys(byCol).forEach(function (ci) { var carry2 = 0, y2 = byCol[ci][0].y;
      byCol[ci].forEach(function (r) { var h = r.h + carry2, p = slots[r.id] || null, ph = h;
        if (p) { var want = need(p, r.w); if (want !== null && want < h) ph = want; }
        else ph = 0;
        out[r.id] = { slot: r.id, panel: p, x: r.x, y: y2, w: r.w, h: ph, room: h };
        carry2 = h - ph; y2 += ph + (p ? gap : 0); }); });
    return out; }
  // assign a panel to a slot (a panel is in one slot at most)
  function assign(slots, sid, panel) { var o = {}; Object.keys(slots).forEach(function (k) { if (slots[k] && slots[k] !== panel && k !== sid) o[k] = slots[k]; }); if (panel) o[sid] = panel; return o; }
  function nSlots(A) { return A.n_slots; }
  // V1: a new arrangement keeps the panels placed -- the wide panels take the wide slots in slot order, the others the
  // remaining slots in slot order; a panel that finds no slot is not placed
  function reflow(slots, A, shapeOf) { var ord = Object.keys(slots).sort(function (a, b) { return +a.slice(1) - +b.slice(1); }).map(function (k) { return slots[k]; }).filter(Boolean), o = {};
    var ids = []; for (var i = 1; i <= A.n_slots; i++) ids.push('s' + i);
    var wideS = ids.filter(function (k) { return isWide(A, k); }), wp = ord.filter(function (p) { return shapeOf(p) === 'wide'; }), op = ord.filter(function (p) { return shapeOf(p) !== 'wide'; });
    wp.forEach(function (p, j) { if (j < wideS.length) o[wideS[j]] = p; });
    var rest = ids.filter(function (k) { return !o[k]; }); op.forEach(function (p, j) { if (j < rest.length) o[rest[j]] = p; }); return o; }
  // the rule enforced on any filling: a wide panel in a narrow slot is not placed
  function fit(slots, A, shapeOf) { var o = {}; Object.keys(slots).forEach(function (k) { var p = slots[k]; if (!p || +k.slice(1) > A.n_slots) return; if (shapeOf(p) === 'wide' && !isWide(A, k)) return; o[k] = p; }); return o; }
  // ------------------------------------------------------------------ the raw traces (D-221 A2)
  // What an_build.py embeds of the preprocessed recording SpikeInterface saved: per electrode the minimum and the maximum
  // of C columns over the whole span (column j = samples [floor(j n / C), floor((j + 1) n / C))), and, for some
  // recordings, one window of samples at full resolution (the deepest zoom); all as 16-bit integers times one scale per
  // electrode (value = q scale; the quantisation step is the scale). A view draws, per pixel column, the minimum and the
  // maximum of the window's samples it covers when the whole column lies in the window, else of the envelope's columns
  // it covers (a zoom finer than the envelope repeats one column: the frame says where the full resolution is).
  var ENV = null;
  function dec16(b64) { var bin = typeof atob === 'function' ? atob(b64) : Buffer.from(b64, 'base64').toString('binary'), u8 = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i); return new Int16Array(u8.buffer); }
  function envelope() { if (ENV || !D.env) return ENV; var E = D.env, W = E.win;
    ENV = { q: dec16(E.b64), C: E.cols, sc: E.scale, win: W ? { k0: W.k0, L: W.L, sc: W.scale, q: dec16(W.b64) } : null, noise: E.noise, thr: E.thr };
    ENV.bnd = []; for (var j = 0; j <= ENV.C; j++) ENV.bnd.push(Math.floor(j * R0.n_samples / ENV.C)); return ENV; }
  function envAt(e, j) { var E = envelope(), ci = R.ids.indexOf(e), o = (ci * E.C + j) * 2; return [E.q[o] * E.sc[ci], E.q[o + 1] * E.sc[ci]]; }
  function winAt(e, k) { var E = envelope(), ci = R.ids.indexOf(e), W = E.win; return W.q[ci * W.L + (k - W.k0)] * W.sc[ci]; }
  function fullRes() { var E = envelope(); return E && E.win ? [E.win.k0 / FS, (E.win.k0 + E.win.L) / FS] : null; }
  function columns(e, v0, v1, ncol) { var E = envelope(); if (!E) return null; var ci = R.ids.indexOf(e), out = [], n = R0.n_samples, W = E.win;
    for (var j = 0; j < ncol; j++) { var sa = Math.floor((v0 + (v1 - v0) * j / ncol) * FS), sb = Math.max(sa + 1, Math.floor((v0 + (v1 - v0) * (j + 1) / ncol) * FS)), mn = Infinity, mx = -Infinity, k;
      sa = Math.max(0, Math.min(n - 1, sa)); sb = Math.max(sa + 1, Math.min(n, sb));
      if (W && sa >= W.k0 && sb <= W.k0 + W.L) { for (k = sa; k < sb; k++) { var v = W.q[ci * W.L + (k - W.k0)] * W.sc[ci]; if (v < mn) mn = v; if (v > mx) mx = v; } out.push([mn, mx, 'w', sa, sb]); continue; }
      var c0 = 0, c1; while (c0 + 1 < E.C && E.bnd[c0 + 1] <= sa) c0++; c1 = c0; while (c1 + 1 < E.C && E.bnd[c1 + 1] < sb) c1++;
      for (k = c0; k <= c1; k++) { var o = (ci * E.C + k) * 2; if (E.q[o] * E.sc[ci] < mn) mn = E.q[o] * E.sc[ci]; if (E.q[o + 1] * E.sc[ci] > mx) mx = E.q[o + 1] * E.sc[ci]; }
      out.push([mn, mx, 'c', c0, c1]); }
    return out; }
  // R6: raw traces as lines or as a map, by SpikeInterface's rule (widgets/traces.py, mode "auto": "line" when
  // len(channel_ids) <= 64, else "map"); the map's cell: inside the stored full-resolution window (the whole view in
  // it), the sample nearest the pixel column's centre; otherwise, per pixel column, the mid-range (min + max) / 2 of
  // the envelope columns the pixel covers (R6a); c = detect_threshold x the
  // mean noise level (noise_level_mad_raw, uV) of the electrodes shown
  function rawMode(n, pref) { return pref === 'line' || pref === 'map' ? pref : n <= 64 ? 'line' : 'map'; }
  function clim(units) { var E = envelope(); if (!E || !units.length) return null; var sum = 0; units.forEach(function (e) { sum += E.noise[R.ids.indexOf(e)]; }); return E.thr * (sum / units.length); }
  function mapInside(v0, v1) { var E = envelope(), W = E && E.win; return !!W && v0 * FS >= W.k0 - 0.5 && v1 * FS <= W.k0 + W.L + 0.5; }   // within half a sample (the view's ends are rounded to 1e-6 s)
  function mapCells(e, v0, v1, ncol) { var E = envelope(); if (!E) return null; var ci = R.ids.indexOf(e), out = new Array(ncol), n = R0.n_samples, W = E.win, j, k;
    if (mapInside(v0, v1)) { for (j = 0; j < ncol; j++) { k = Math.floor((v0 + (v1 - v0) * (j + 0.5) / ncol) * FS + 0.5); k = Math.max(W.k0, Math.min(W.k0 + W.L - 1, k)); out[j] = W.q[ci * W.L + (k - W.k0)] * W.sc[ci]; } return out; }
    for (j = 0; j < ncol; j++) { var sa = Math.floor((v0 + (v1 - v0) * j / ncol) * FS), sb = Math.max(sa + 1, Math.floor((v0 + (v1 - v0) * (j + 1) / ncol) * FS)), mn = Infinity, mx = -Infinity;
      sa = Math.max(0, Math.min(n - 1, sa)); sb = Math.max(sa + 1, Math.min(n, sb));
      var c0 = 0, c1; while (c0 + 1 < E.C && E.bnd[c0 + 1] <= sa) c0++; c1 = c0; while (c1 + 1 < E.C && E.bnd[c1 + 1] < sb) c1++;
      for (k = c0; k <= c1; k++) { var o = (ci * E.C + k) * 2, a = E.q[o] * E.sc[ci], b = E.q[o + 1] * E.sc[ci]; if (a < mn) mn = a; if (b > mx) mx = b; }
      out[j] = (mn + mx) / 2; }   // R6a: the mid-range of the cell's samples (the smallest minimum and the largest maximum of the columns it covers)
    return out; }
  // ------------------------------------------------------------------ the time view (inspect_core view, unchanged)
  var MIN_WIN_S = 0.005, WHEEL_STEP = 1.25, BUTTON_STEP = 2;
  function qz(z) { return Math.round(z * 1e9) / 1e9; }
  function qt(t) { return Math.round(t * 1e6) / 1e6 + 0; }
  var view = {
    fit: function (sp) { return { z: 0, v0: sp[0] }; },
    zmax: function (sp) { return Math.log2((sp[1] - sp[0]) / MIN_WIN_S); },
    len: function (sp, V) { return V.z === 0 ? sp[1] - sp[0] : (sp[1] - sp[0]) * Math.pow(2, -V.z); },
    norm: function (sp, V) { var z = Number(V && V.z), v0 = Number(V && V.v0); if (!isFinite(z)) z = 0; if (!isFinite(v0)) v0 = sp[0];
      z = qz(Math.max(0, Math.min(view.zmax(sp), z))); var W = { z: z, v0: 0 }, L = view.len(sp, W);
      v0 = qt(v0); if (v0 < sp[0]) v0 = sp[0]; if (v0 + L > sp[1]) v0 = sp[1] - L; if (v0 < sp[0]) v0 = sp[0]; W.v0 = v0; return W; },
    win: function (sp, V) { var W = view.norm(sp, V); return W.z === 0 ? [sp[0], sp[1]] : [W.v0, W.v0 + view.len(sp, W)]; },
    zoomAt: function (sp, V, f, tA) { var W = view.norm(sp, V), L = view.len(sp, W), u = (tA - W.v0) / L;
      var W2 = { z: qz(Math.max(0, Math.min(view.zmax(sp), W.z + Math.log2(f)))), v0: 0 }, L2 = view.len(sp, W2); W2.v0 = tA - u * L2; return view.norm(sp, W2); },
    pan: function (sp, V, dt) { var W = view.norm(sp, V); return view.norm(sp, { z: W.z, v0: W.v0 + dt }); },
    zoomOf: function (sp, V) { return Math.pow(2, view.norm(sp, V).z); },
    wheelFactor: function (dy, mode) { var px = mode === 1 ? dy * 33.333 : mode === 2 ? dy * 800 : dy; px = Math.max(-300, Math.min(300, px)); return Math.pow(WHEEL_STEP, -px / 100); },
    wheelPx: function (d, mode) { return mode === 1 ? d * 33.333 : mode === 2 ? d * 800 : d; }
  };
  // ------------------------------------------------------------------ the probe: geometry, selection, zoom
  // drawn as probeinterface draws a probe: x to the right, y UP (row 0 at the bottom); one square cell per pitch
  // fitted to the probe (G7): a square drawing with a margin of 6 px, centred in the box
  function layout(w, h) { var pad = 6, cell = Math.max(2, Math.min((w - 2 * pad) / P, (h - 2 * pad) / P));
    return { x0: (w - cell * P) / 2, y0: (h - cell * P) / 2, cell: cell, P: P, umPerPx: PITCH / cell }; }
  function cellXY(L, e) { var rc = R.coords[e]; return { x: L.x0 + rc[1] * L.cell, y: L.y0 + (P - 1 - rc[0]) * L.cell }; }   // top-left of the cell
  function hit(L, x, y) { var c = Math.floor((x - L.x0) / L.cell), rr = Math.floor((y - L.y0) / L.cell); if (c < 0 || rr < 0 || c >= P || rr >= P) return null;
    var r = P - 1 - rr, e = BASE + r * GW + c; return R.coords[e] ? e : null; }
  function inRect(L, a, b) { var x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]), y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]);
    return R.ids.filter(function (e) { var q = cellXY(L, e), cx = q.x + L.cell / 2, cy = q.y + L.cell / 2; return cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1; }); }
  function uniq(a) { var s = {}, o = []; a.forEach(function (x) { if (!s[x]) { s[x] = true; o.push(x); } }); return o.sort(function (p, q) { return p - q; }); }
  var sel = {
    click: function (cur, e, multi) { if (e === null) return multi ? cur.slice() : []; if (!multi) return [e];
      return cur.indexOf(e) >= 0 ? cur.filter(function (x) { return x !== e; }) : uniq(cur.concat([e])); },
    rect: function (cur, ids, add) { return add ? uniq(cur.concat(ids)) : uniq(ids); },
    all: function () { return R.ids.slice(); }, none: function () { return []; },
    invert: function (cur) { var s = {}; cur.forEach(function (x) { s[x] = true; }); return R.ids.filter(function (e) { return !s[e]; }); },
    move: function (f, key) { var c = R.coords[f] || [0, 0], r = c[0], q = c[1];
      if (key === 'ArrowUp') r++; else if (key === 'ArrowDown') r--; else if (key === 'ArrowLeft') q--; else if (key === 'ArrowRight') q++;
      r = Math.max(0, Math.min(P - 1, r)); q = Math.max(0, Math.min(P - 1, q)); return BASE + r * GW + q; }
  };
  var PROBE_MAX_ZOOM = 8;
  var pview = {
    fit: function () { return { k: 1, ox: 0, oy: 0 }; },
    norm: function (Q, w, h) { var k = Math.max(1, Math.min(PROBE_MAX_ZOOM, Number(Q && Q.k) || 1)), ox = Number(Q && Q.ox) || 0, oy = Number(Q && Q.oy) || 0;
      ox = Math.min(0, Math.max(w - k * w, ox)); oy = Math.min(0, Math.max(h - k * h, oy)); if (k === 1) { ox = 0; oy = 0; } return { k: k, ox: ox, oy: oy }; },
    zoomAt: function (Q, f, px, py, w, h) { var A = pview.norm(Q, w, h), k2 = Math.max(1, Math.min(PROBE_MAX_ZOOM, A.k * f)), r = k2 / A.k;
      return pview.norm({ k: k2, ox: px - (px - A.ox) * r, oy: py - (py - A.oy) * r }, w, h); },
    pan: function (Q, dx, dy, w, h) { var A = pview.norm(Q, w, h); return pview.norm({ k: A.k, ox: A.ox + dx, oy: A.oy + dy }, w, h); },
    apply: function (L, Q) { return { x0: Q.ox + Q.k * L.x0, y0: Q.oy + Q.k * L.y0, cell: Q.k * L.cell, P: L.P, umPerPx: L.umPerPx / Q.k }; }
  };
  // ------------------------------------------------------------------ the simulated wait (illustrative)
  function rng(seed) { var a = seed >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; var t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  var COST = { stats: [300, 0.05], trace: [200, 2], isi: [150, 20], map: [150, 0.02], raw: [150, 3] };
  function delay(op, size, seed) { var c = COST[op] || [200, 1], u = rng(seed >>> 0)(); return Math.round((c[0] + c[1] * size) * (0.8 + 0.4 * u)); }
  return { R: R, KIND: KIND, FS: FS, T_REC: T_REC, GW: GW, BASE: BASE, PITCH: PITCH, P: P, CV_MIN: CV_MIN, THETA: THETA, MAXHZ: MAXHZ, MFR: MFR,
    BURST_DEFAULT: BURST_DEFAULT, ISI_DEFAULT: ISI_DEFAULT, W_SIZE: W_SIZE, GAUSS_W: GAUSS_W, status: status, analysed: analysed,
    inSpan: inSpan, cv: cv, meanIsi: meanIsi, bursts: bursts, burstProblems: burstProblems, statsOf: statsOf, statistics: statistics,
    isiEdges: isiEdges, isiHist: isiHist, rasterOrder: rasterOrder, pooled: pooled, counts: counts, kernel: kernel, smooth1: smooth1,
    PX_PER_PITCH: PX_PER_PITCH, grid: grid, fill: fill, solve: solve, bilinear: bilinear, mapField: mapField, gauss2: gauss2, percentile: percentile, wellOf: wellOf,
    kde: kde, boxStats: boxStats, slotRects: slotRects, layoutPanels: layoutPanels, assign: assign, reflow: reflow, nSlots: nSlots, isWide: isWide, fit: fit, envelope: envelope, envAt: envAt, winAt: winAt, fullRes: fullRes, columns: columns, rawMode: rawMode, clim: clim, mapCells: mapCells, mapInside: mapInside, D: D, view: view, MIN_WIN_S: MIN_WIN_S, BUTTON_STEP: BUTTON_STEP,
    layout: layout, cellXY: cellXY, hit: hit, inRect: inRect, sel: sel, pview: pview, PROBE_MAX_ZOOM: PROBE_MAX_ZOOM, delay: delay, rng: rng };
}
if (typeof module !== 'undefined') module.exports = analysisCore;
