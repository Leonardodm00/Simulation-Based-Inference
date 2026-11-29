// The data-analysis layout's computations (Analysis.dc.html). Pure functions; no "{{" and no closing script tag
// (inlined). D is an_data.json (an_build.py): the recording the analysis reads -- spike trains detected by the
// package (sbitool/recordings/si.py from_recording) on a SpikeInterface chain built from the illustrative seeded
// signal -- and what SpikeInterface returns about that recording (the Metadata and State pages).
// Every rule is cited at its function: the package's code, SpikeInterface 0.106's widgets, the burst definition
// (shared/bursts.md), probeinterface / SciPy for the map. Checked by an_check.js against an_ref.py.
function analysisCore(D) {
  var R0 = D.recording, FS = R0.fs, T_REC = R0.n_samples / R0.fs, GW = R0.grid_width, BASE = R0.index_base, PITCH = R0.pitch_um, P = R0.P;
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
  // ------------------------------------------------------------------ the map (contract C1, C2)
  // Per electrode: one cell per electrode. Interpolated: on this REGULAR grid the map is BILINEAR between the four
  // electrodes of a cell (reference scipy.interpolate.RegularGridInterpolator, method "linear"), at the pixel centres
  // (i + 0.5) ps, i = 0 .. N - 1, N ps = (P - 1) pitch. It is NOT SpikeInterface's computation: its activity map
  // (widgets/peak_activity.py) calls probeinterface Probe.to_image(method="linear"), scipy griddata, linear on a
  // Delaunay triangulation of the contacts, which on a square grid splits each cell by an arbitrary diagonal; the two
  // agree at the electrodes and along the grid's lines and differ inside a cell. A cell with a corner that has no
  // value (excluded, below or above a threshold, statistic undefined) is left empty: nothing is interpolated through a
  // hole. Smoothing: a normalised convolution, V the image (0 where empty), M its mask; the map is G[V] / G[M] where
  // G[M] >= 0.5 and M = 1, empty elsewhere; G = scipy.ndimage.gaussian_filter (mode reflect, truncate 4.0),
  // sigma = map_smooth_um / ps pixels.
  var PX_PER_PITCH = 8;
  function mapGrid(vals) {   // vals: {e: number | null} -> V[r][c] (NaN for a hole)
    var V = []; for (var r = 0; r < P; r++) { var row = []; for (var c = 0; c < P; c++) row.push(NaN); V.push(row); }
    R.ids.forEach(function (e) { var rc = R.coords[e], x = vals[e]; V[rc[0]][rc[1]] = x === null || x === undefined || !isFinite(x) ? NaN : x; });
    return V; }
  function interp(V) {
    var ps = PITCH / PX_PER_PITCH, N = (P - 1) * PX_PER_PITCH, img = [];
    for (var iy = 0; iy < N; iy++) { var row = new Float64Array(N), y = (iy + 0.5) * ps, ry = Math.min(P - 2, Math.floor(y / PITCH)), ty = (y - ry * PITCH) / PITCH;
      for (var ix = 0; ix < N; ix++) { var x = (ix + 0.5) * ps, cx = Math.min(P - 2, Math.floor(x / PITCH)), tx = (x - cx * PITCH) / PITCH;
        var a = V[ry][cx], b = V[ry][cx + 1], c = V[ry + 1][cx], d = V[ry + 1][cx + 1];
        row[ix] = (isNaN(a) || isNaN(b) || isNaN(c) || isNaN(d)) ? NaN : (1 - ty) * ((1 - tx) * a + tx * b) + ty * ((1 - tx) * c + tx * d); }
      img.push(row); }
    return { img: img, N: N, ps: ps }; }
  function corr1(A, N, M, g, axis) {   // scipy.ndimage.correlate1d with a symmetric kernel, mode reflect
    var out = []; for (var i = 0; i < N; i++) out.push(new Float64Array(M));
    for (i = 0; i < N; i++) for (var j = 0; j < M; j++) { var acc = 0;
      for (var k = -g.r; k <= g.r; k++) acc += g.w[k + g.r] * (axis === 0 ? A[reflectIdx(i + k, N)][j] : A[i][reflectIdx(j + k, M)]);
      out[i][j] = acc; }
    return out; }
  function gauss2(A, N, sigma) { var g = kernel(sigma); return corr1(corr1(A, N, N, g, 0), N, N, g, 1); }
  function smoothMap(I, smooth_um) {
    if (!(smooth_um > 0)) return I;
    var N = I.N, v = [], m = [], i, j;
    for (i = 0; i < N; i++) { var rv = new Float64Array(N), rm = new Float64Array(N); for (j = 0; j < N; j++) { var x = I.img[i][j]; rv[j] = isNaN(x) ? 0 : x; rm[j] = isNaN(x) ? 0 : 1; } v.push(rv); m.push(rm); }
    var sigma = smooth_um / I.ps, Gv = gauss2(v, N, sigma), Gm = gauss2(m, N, sigma), out = [];
    for (i = 0; i < N; i++) { var row = new Float64Array(N); for (j = 0; j < N; j++) row[j] = m[i][j] === 1 && Gm[i][j] >= 0.5 ? Gv[i][j] / Gm[i][j] : NaN; out.push(row); }
    return { img: out, N: N, ps: I.ps, sigma: sigma, Gv: Gv, Gm: Gm }; }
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
  // ------------------------------------------------------------------ the arrangement: eight zones, 2 rows of 4
  // SpikeInterface-GUI's scheme as the contract states it: a zone holding a panel stretches into free room below it
  // first (top row only), then to its right while every cell of the next column in its rows is free. z1..z4 the top
  // row, z5..z8 the bottom one. Returns {zone: {panel, c0, r0, cs, rs}} (columns 1..4, rows 1..2) for the occupied zones.
  var ZONES = ['z1', 'z2', 'z3', 'z4', 'z5', 'z6', 'z7', 'z8'];
  function zoneRC(z) { var k = ZONES.indexOf(z); return { r: k < 4 ? 0 : 1, c: k % 4 }; }
  function geometry(zones) {
    var claim = [[null, null, null, null], [null, null, null, null]], out = {};
    ZONES.forEach(function (z) { if (zones[z]) { var q = zoneRC(z); claim[q.r][q.c] = z; out[z] = { panel: zones[z], r0: q.r, c0: q.c, rs: 1, cs: 1 }; } });
    ZONES.forEach(function (z) { var g = out[z]; if (!g || g.r0 !== 0) return; if (claim[1][g.c0] === null) { claim[1][g.c0] = z; g.rs = 2; } });
    ZONES.forEach(function (z) { var g = out[z]; if (!g) return;
      for (;;) { var c = g.c0 + g.cs; if (c > 3) break; var free = true; for (var r = g.r0; r < g.r0 + g.rs; r++) if (claim[r][c] !== null) free = false;
        if (!free) break; for (r = g.r0; r < g.r0 + g.rs; r++) claim[r][c] = z; g.cs++; } });
    return { rects: out, claim: claim };
  }
  // assign a panel to a zone (a panel is in one zone at most: it leaves its old one)
  function assign(zones, z, panel) { var o = {}; ZONES.forEach(function (k) { if (zones[k] && zones[k] !== panel && k !== z) o[k] = zones[k]; }); if (panel) o[z] = panel; return o; }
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
  function layout(w, h) { var pad = 22, cell = Math.max(4, Math.min((w - 2 * pad) / P, (h - 2 * pad - 14) / P));
    return { x0: (w - cell * P) / 2, y0: pad, cell: cell, P: P, umPerPx: PITCH / cell }; }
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
  var COST = { stats: [300, 0.05], trace: [200, 2], isi: [150, 20], map: [150, 0.02] };
  function delay(op, size, seed) { var c = COST[op] || [200, 1], u = rng(seed >>> 0)(); return Math.round((c[0] + c[1] * size) * (0.8 + 0.4 * u)); }
  return { R: R, FS: FS, T_REC: T_REC, GW: GW, BASE: BASE, PITCH: PITCH, P: P, CV_MIN: CV_MIN, THETA: THETA, MAXHZ: MAXHZ, MFR: MFR,
    BURST_DEFAULT: BURST_DEFAULT, ISI_DEFAULT: ISI_DEFAULT, W_SIZE: W_SIZE, GAUSS_W: GAUSS_W, status: status, analysed: analysed,
    inSpan: inSpan, cv: cv, meanIsi: meanIsi, bursts: bursts, burstProblems: burstProblems, statsOf: statsOf, statistics: statistics,
    isiEdges: isiEdges, isiHist: isiHist, rasterOrder: rasterOrder, pooled: pooled, counts: counts, kernel: kernel, smooth1: smooth1,
    PX_PER_PITCH: PX_PER_PITCH, mapGrid: mapGrid, interp: interp, smoothMap: smoothMap, gauss2: gauss2, percentile: percentile, wellOf: wellOf,
    ZONES: ZONES, zoneRC: zoneRC, geometry: geometry, assign: assign, view: view, MIN_WIN_S: MIN_WIN_S, BUTTON_STEP: BUTTON_STEP,
    layout: layout, cellXY: cellXY, hit: hit, inRect: inRect, sel: sel, pview: pview, PROBE_MAX_ZOOM: PROBE_MAX_ZOOM, delay: delay, rng: rng };
}
if (typeof module !== 'undefined') module.exports = analysisCore;
