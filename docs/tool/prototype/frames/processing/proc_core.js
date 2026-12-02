// The Processing layout's computations: a copy of frames/bench/bench_core.js (D-232: the Processing layout keeps the
// workbench's chain and its checks); added here, and nothing else changed: blockPlan also returns the stages of the chain
// (raw, band-passed, referenced) of the electrodes it processes, and envelope / rawEnvelope (the raw stage before any
// step is run). proc_check.js asserts that every other function is the workbench's, character for character.
// The workbench's computations. The chain's rules are prep_core.js's (inlined beside this file and passed in as P,
// never forked): recording, rates, partition, detect, noiseMAD, sweepSamples, smooth, windowsOf, nBins, validate,
// warnings, folder. This file adds only what the workbench needs on top of them: an illustrative raw voltage for any
// span, the PROPOSED band-pass and reference, the PROPOSED upper firing-rate threshold, the counts on a range of the
// code's bins, and the compliance with the simulated bank (the code's check ported, and the proposed ones).
// Checked against scipy.signal, SpikeInterface, numpy / scipy.ndimage and the real code by bench_ref.py and
// bench_check.js. No double opening brace and no closing script tag may appear in this file.
function procCore(P) {
  // ------------------------------------------------------------------ illustrative raw voltage, any span
  // Counter-based: the sample i of electrode e is the same whatever span is asked for, so a span, its neighbour and
  // the whole recording agree. 10 uV Gaussian noise and, at every spike of the illustrative recording's trains
  // (prep_core recording), the explainer's biphasic, mostly negative waveform of a seeded amplitude.
  function h32(a, b, c) {
    var x = (Math.imul(a | 0, 0x9E3779B1) ^ Math.imul(b | 0, 0x85EBCA77) ^ Math.imul(c | 0, 0xC2B2AE3D)) | 0;
    x = Math.imul(x ^ (x >>> 16), 0x7FEB352D); x = Math.imul(x ^ (x >>> 15), 0x846CA68B); x ^= x >>> 16;
    return ((x >>> 0) + 0.5) / 4294967296;
  }
  function gauss(seed, e, i) { var u = h32(seed, e + 7, 2 * i), v = h32(seed, e + 7, 2 * i + 1);
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(6.283185307179586 * v); }
  function lowerBound(a, x) { var lo = 0, hi = a.length; while (lo < hi) { var m = (lo + hi) >> 1; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }
  function voltageSpan(rec, e, a, b) {          // samples [a, b) of electrode e, in uV (illustrative)
    var fs = rec.fs, L = Math.max(0, b - a), v = new Float64Array(L), tr = rec.spikes[e] || [], w = Math.ceil(0.0015 * fs);
    for (var i = 0; i < L; i++) v[i] = 10 * gauss(rec.seed, e, a + i);
    for (var j = lowerBound(tr, a - 2 * w); j < tr.length && tr[j] < b + w; j++) {
      var A = 25 + 95 * h32(rec.seed, e + 100003, j), c = tr[j] - a;
      for (var d = -w; d <= 2 * w; d++) { var i2 = c + d; if (i2 < 0 || i2 >= L) continue; var ms = d / fs * 1000;
        v[i2] += A * (-Math.exp(-(ms / 0.18) * (ms / 0.18)) + 0.3 * Math.exp(-((ms - 0.55) / 0.35) * ((ms - 0.55) / 0.35))); }
    }
    return v;
  }
  // ------------------------------------------------------------------ PROPOSED: band-pass (not in today's code)
  // scipy.signal.butter(N, [lo, hi], btype="band", fs=fs, output="sos") ported for an even N: buttap's poles
  // -exp(i pi m / 2N), m = -N+1, -N+3, ..., N-1; prewarping 4 tan(pi Wn / 2), Wn = f / (fs / 2), at fs = 2;
  // lp2bp_zpk (p_lp bw / 2 +- sqrt((p_lp bw / 2)^2 - wo^2), gain bw^N); bilinear_zpk at fs = 2 (zeros N at +1 and N at
  // -1, poles (4 + p) / (4 - p), gain k Re(4^N / prod(4 - p))). One second-order section per conjugate pole pair with
  // the numerator 1 - z^-2, the gain on the first: the sections are paired differently from scipy's zpk2sos, the
  // cascade is the same transfer function (the check compares the product polynomials and the filtered signals).
  // Then scipy.signal.sosfiltfilt: padtype "odd", padlen 3 (2 n_sections + 1), the initial conditions of sosfilt_zi
  // times the first sample, forward then backward. The order is this page's choice: N = 2 (two sections), applied
  // forward and backward; SpikeInterface's bandpass_filter defaults to order 5.
  var ORDER = 2;
  function cmul(a, b) { return [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]]; }
  function cdiv(a, b) { var d = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d]; }
  function csqrt(a) { var r = Math.sqrt(Math.hypot(a[0], a[1])), t = Math.atan2(a[1], a[0]) / 2; return [r * Math.cos(t), r * Math.sin(t)]; }
  function butterBandSOS(N, lo, hi, fs) {
    var w1 = 4 * Math.tan(Math.PI * (lo / (fs / 2)) / 2), w2 = 4 * Math.tan(Math.PI * (hi / (fs / 2)) / 2), bw = w2 - w1, wo = Math.sqrt(w1 * w2);
    var pb = [];
    for (var m = -N + 1; m <= N - 1; m += 2) { var ang = Math.PI * m / (2 * N), p = [-Math.cos(ang), -Math.sin(ang)];
      var pl = [p[0] * bw / 2, p[1] * bw / 2], r = csqrt([pl[0] * pl[0] - pl[1] * pl[1] - wo * wo, 2 * pl[0] * pl[1]]);
      pb.push([pl[0] + r[0], pl[1] + r[1]], [pl[0] - r[0], pl[1] - r[1]]); }
    var num = [Math.pow(4, N), 0], den = [1, 0];
    pb.forEach(function (q) { den = cmul(den, [4 - q[0], -q[1]]); });
    var k = Math.pow(bw, N) * cdiv(num, den)[0];
    var pz = pb.map(function (q) { return cdiv([4 + q[0], q[1]], [4 - q[0], -q[1]]); });
    var up = pz.filter(function (q) { return q[1] > 0; });
    if (up.length * 2 !== pz.length) throw new Error('butterBandSOS: a real pole (this port is for complex pairs only)');
    return up.map(function (q, i) { var g = i === 0 ? k : 1;
      return { b0: g, b1: 0, b2: -g, a1: -2 * q[0], a2: q[0] * q[0] + q[1] * q[1] }; });
  }
  function sosZi(sos) {                         // scipy.signal.sosfilt_zi: lfilter_zi per section, scaled by the DC gains before it
    var scale = 1, out = [];
    sos.forEach(function (s) {
      var A = [[1 + s.a1, -1], [s.a2, 1]], B = [s.b1 - s.a1 * s.b0, s.b2 - s.a2 * s.b0], det = A[0][0] * A[1][1] - A[0][1] * A[1][0];
      var z0 = (B[0] * A[1][1] - A[0][1] * B[1]) / det, z1 = (A[0][0] * B[1] - B[0] * A[1][0]) / det;
      out.push([z0 * scale, z1 * scale]); scale *= (s.b0 + s.b1 + s.b2) / (1 + s.a1 + s.a2); });
    return out;
  }
  function sosfilt(sos, x, zi, x0) {            // direct form II transposed, as scipy.signal.sosfilt
    var y = new Float64Array(x.length), z = zi.map(function (q) { return [q[0] * x0, q[1] * x0]; });
    for (var n = 0; n < x.length; n++) { var v = x[n];
      for (var j = 0; j < sos.length; j++) { var s = sos[j], o = s.b0 * v + z[j][0];
        z[j][0] = s.b1 * v - s.a1 * o + z[j][1]; z[j][1] = s.b2 * v - s.a2 * o; v = o; }
      y[n] = v; }
    return y;
  }
  function sosfiltfilt(sos, x) {
    var pad = 3 * (2 * sos.length + 1), n = x.length;
    if (n <= pad) return Float64Array.from(x);   // scipy refuses so short a signal; never reached here (spans are long)
    var ext = new Float64Array(n + 2 * pad);
    for (var i = 0; i < pad; i++) { ext[i] = 2 * x[0] - x[pad - i]; ext[n + pad + i] = 2 * x[n - 1] - x[n - 2 - i]; }
    for (i = 0; i < n; i++) ext[pad + i] = x[i];
    var zi = sosZi(sos), y = sosfilt(sos, ext, zi, ext[0]);
    y.reverse(); y = sosfilt(sos, y, zi, y[0]); y.reverse();
    return y.slice(pad, pad + n);
  }
  // ------------------------------------------------------------------ PROPOSED: reference (not in today's code)
  // "median": each sample minus the median, at that sample, of the electrodes processed together; "average": minus
  // their mean. SpikeInterface's common_reference (reference "global") takes every channel of the recording; here the
  // electrodes processed together are those of the region shown (stated in the frame).
  function reference(chans, kind) {
    if (kind !== 'median' && kind !== 'average') return chans;
    var C = chans.length, n = C ? chans[0].length : 0, out = chans.map(function () { return new Float64Array(n); }), col = new Float64Array(C);
    for (var i = 0; i < n; i++) { var r, c;
      if (kind === 'average') { r = 0; for (c = 0; c < C; c++) r += chans[c][i]; r /= C; }
      else { for (c = 0; c < C; c++) { var x = chans[c][i], j = c - 1; while (j >= 0 && col[j] > x) { col[j + 1] = col[j]; j--; } col[j + 1] = x; }
        r = C % 2 ? col[(C - 1) / 2] : (col[C / 2 - 1] + col[C / 2]) / 2; }
      for (c = 0; c < C; c++) out[c][i] = chans[c][i] - r; }
    return out;
  }
  // The processed voltage of the electrodes `members` on samples [a, b): generated on [a - m, b + m) (m = 50 ms,
  // clipped to the recording), band-passed when asked, referenced across the members, cut to [a, b).
  function processSpan(rec, members, a, b, bp, ref) {
    a = Math.max(0, a); b = Math.min(rec.n_samples, b);
    var m = Math.ceil(0.05 * rec.fs), A = Math.max(0, a - m), B = Math.min(rec.n_samples, b + m), sos = bp ? butterBandSOS(ORDER, bp[0], bp[1], rec.fs) : null;
    var raw = members.map(function (e) { return voltageSpan(rec, e, A, B); });
    var f = sos ? raw.map(function (v) { return sosfiltfilt(sos, v); }) : raw, r = reference(f, ref);
    return { a: a, b: b, v: r.map(function (v) { return v.slice(a - A, b - A); }) };
  }
  // The noise level of each member: the mean, over 20 chunks of 0.5 s, of the MAD estimate of prep_core noiseMAD
  // (SpikeInterface get_noise_levels: 20 random chunks of 500 ms, method "mad", averaged; sbitool/recordings/si.py
  // from_recording seeds them with NOISE_SEED = 0). The chunks' places are drawn here with this page's generator from
  // the recording's seed (numpy's, which SpikeInterface uses, is not reproduced), each chunk processed as above.
  function chunkStarts(rec) {
    var L = Math.round(0.5 * rec.fs), out = [], n = Math.max(1, rec.n_samples - L);
    for (var k = 0; k < 20; k++) out.push(Math.floor(h32(rec.seed, 4242, k) * n));
    return { L: L, starts: out };
  }
  // madFast: prep_core noiseMAD's formula (median |v - median v| / 0.6744897501960817) with a typed-array sort,
  // several times faster; the check requires it to equal noiseMAD exactly.
  function median1(b) { var n = b.length; return n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2; }
  function madFast(v) { var n = v.length; if (!n) return NaN; var b = Float64Array.from(v).sort(), m = median1(b);
    for (var i = 0; i < n; i++) b[i] = Math.abs(v[i] - m); b.sort(); return median1(b) / 0.6744897501960817; }
  function noiseLevels(rec, members, bp, ref) {
    var cs = chunkStarts(rec), acc = members.map(function () { return 0; });
    cs.starts.forEach(function (s) { var pr = processSpan(rec, members, s, s + cs.L, bp, ref);
      pr.v.forEach(function (v, c) { acc[c] += madFast(v); }); });
    return acc.map(function (x) { return x / cs.starts.length; });
  }
  // The same detection as noiseLevels + detectSpan on the electrodes G processed together, cut in steps so that a
  // long span does not hold the page: one step per electrode (its voltage generated and band-passed on the span
  // with its margins, and on the 20 noise chunks), then finish() (the reference across G, the noise levels, the
  // detection). The check requires finish() to equal detectSpan(noiseLevels(...)) exactly.
  function blockPlan(rec, G, a, b, det, bp, ref, noiseIn) {
    var n = rec.n_samples, s = P.sweepSamples(det.exclude_sweep_ms, rec.fs), m = Math.ceil(0.05 * rec.fs);
    var a0 = Math.max(0, a - s), b0 = Math.min(n, b + s), A = Math.max(0, a0 - m), Bm = Math.min(n, b0 + m);
    var sos = bp ? butterBandSOS(ORDER, bp[0], bp[1], rec.fs) : null, F = {}, CH = {}, cs = chunkStarts(rec);
    var filt = function (x) { return sos ? sosfiltfilt(sos, x) : x; };
    var RAW = {};   // the Processing layout's stages (D-232 V2.4): the unfiltered voltage kept beside the filtered one
    var steps = G.map(function (e) { return function () { RAW[e] = voltageSpan(rec, e, A, Bm); F[e] = filt(RAW[e]);
      if (!noiseIn) CH[e] = cs.starts.map(function (st) { var a2 = Math.max(0, st), b2 = Math.min(n, st + cs.L), A2 = Math.max(0, a2 - m), B2 = Math.min(n, b2 + m);
        return { x: filt(voltageSpan(rec, e, A2, B2)), off: a2 - A2, len: b2 - a2 }; }); }; });
    function finish() {
      var noise = noiseIn;
      if (!noise) { noise = G.map(function () { return 0; });
        for (var k = 0; k < cs.starts.length; k++) { var r = reference(G.map(function (e) { return CH[e][k].x; }), ref), o = CH[G[0]][k];
          for (var c = 0; c < G.length; c++) noise[c] += madFast(r[c].slice(o.off, o.off + o.len)); }
        noise = noise.map(function (x) { return x / cs.starts.length; }); }
      var R = reference(G.map(function (e) { return F[e]; }), ref), v = R.map(function (x) { return x.slice(a0 - A, b0 - A); });
      var trains = v.map(function (x, c) { return P.detect(x, det, rec.fs, noise[c]).peaks.map(function (i) { return i + a0; }).filter(function (q) { return q >= a && q < b; }); });
      var peakV = trains.map(function (tr, c) { return tr.map(function (q) { return v[c][q - a0]; }); });   // the processed voltage at each peak's sample
      // the stages in the order the chain applies them (D-232 V2.4): raw, band-passed, referenced; each on [a0, b0)
      var stages = { raw: G.map(function (e) { return RAW[e].slice(a0 - A, b0 - A); }), filtered: sos ? G.map(function (e) { return F[e].slice(a0 - A, b0 - A); }) : null, referenced: (ref === 'median' || ref === 'average') ? v : null };
      return { noise: noise, trains: trains, peakV: peakV, proc: { a: a0, v: v }, sweep: s, stages: stages };
    }
    return { steps: steps, finish: finish };
  }
  // The 1-ms envelope the trace views draw (the bench logic's loop, moved here so that the stages share it): per bucket
  // of bk samples of [s0, s1), the minimum and the maximum of x, x[i] standing for sample i + off.
  function envelope(x, off, s0, s1, bk) { var nb = Math.ceil((s1 - s0) / bk), mn = new Float32Array(nb), mx = new Float32Array(nb);
    for (var j = 0; j < nb; j++) { var lo = Infinity, hi = -Infinity; for (var t = s0 + j * bk; t < Math.min(s1, s0 + (j + 1) * bk); t++) { var q = x[t - off]; if (q < lo) lo = q; if (q > hi) hi = q; } mn[j] = lo; mx[j] = hi; }
    return { min: mn, max: mx, s0: s0, bk: bk }; }
  // The raw stage before any step is run (D-232: the traces are there before the preprocessing): the unfiltered voltage
  // of electrode e on [s0, s1), as its envelope; nothing is detected.
  function rawEnvelope(rec, e, s0, s1, bk) { return envelope(voltageSpan(rec, e, s0, s1), s0, s0, s1, bk); }
  // The electrodes processed together with e: e alone without a reference; with one, the electrodes of e's row of
  // the probe (the drawn patch), so that a result does not depend on what else is shown.
  function blockOf(rec, e, ref) { if (ref !== 'median' && ref !== 'average') return [e];
    var r = rec.coords[e][0]; return rec.ids.filter(function (q) { return rec.coords[q][0] === r; }); }
  // The detection on samples [a, b) of the members: prep_core detect (SpikeInterface by_channel) on the processed
  // voltage of [a - s, b + s), s the sweep in samples, so that a peak near a or b sees its neighbours; the peaks kept
  // are those in [a, b), as absolute sample indices.
  function detectSpan(rec, members, a, b, det, bp, ref, noise) {
    var s = P.sweepSamples(det.exclude_sweep_ms, rec.fs), pr = processSpan(rec, members, a - s, b + s, bp, ref);
    var trains = pr.v.map(function (v, c) { var d = P.detect(v, det, rec.fs, noise[c]);
      return d.peaks.map(function (i) { return i + pr.a; }).filter(function (q) { return q >= a && q < b; }); });
    return { trains: trains, proc: pr, sweep: s };
  }
  // ------------------------------------------------------------------ PROPOSED: the upper firing-rate threshold
  // The electrodes excluded by hand (hand) and those whose rate is above mfr_max_hz are left out as sbitool/windows.py subregions leaves out an excluded
  // electrode: their rates are removed before the extractor's partition_subregions (prep_core partition). Checked
  // against the real subregions(recording, extraction, exclude = the same set).
  function highOut(mfr, mfrMax) { var out = []; if (mfrMax == null) return out;
    Object.keys(mfr).forEach(function (e) { if (mfr[e] > mfrMax) out.push(+e); }); return out.sort(function (a, b) { return a - b; }); }
  function partitionWith(rec, mfr, cfg, mfrMax, hand) {
    var excl = highOut(mfr, mfrMax), H = {}, m2 = {};
    (hand || []).forEach(function (e) { H[e] = true; });
    Object.keys(mfr).forEach(function (e) { if (excl.indexOf(+e) < 0 && !H[e]) m2[e] = mfr[e]; });
    var part = P.partition(rec.coords, m2, cfg.n_subsets, cfg.electrodes_per_subset, cfg.mfr_threshold_hz);
    part.excludedHigh = excl; part.excludedHand = Object.keys(H).map(Number).filter(function (e) { return e in mfr; }).sort(function (a, b) { return a - b; });
    return part;
  }
  // ------------------------------------------------------------------ counts on a range of the code's bins
  // hpc/dsn/generate_burst_data.py compute_ifr_trace's bins (edges k dt, k = 0 .. K, numpy.histogram: the last bin
  // closed), restricted to the bins [kA, kB): the same counts as prep_core counts on those bins.
  function countsRange(trains, fs, dt, K, kA, kB) {
    var C = new Float64Array(Math.max(0, kB - kA)); if (kB <= kA) return C;
    var edges = new Float64Array(K + 1); for (var k = 0; k <= K; k++) edges[k] = k * dt;
    trains.forEach(function (tr) { tr.forEach(function (smp) { var t = smp / fs, kk;
      if (t < edges[0] || t > edges[K]) return;
      if (t === edges[K]) kk = K - 1;
      else { var lo = 0, hi = K; while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (edges[mid] <= t) lo = mid; else hi = mid; } kk = lo; }
      if (kk >= kA && kk < kB) C[kk - kA] += 1; }); });
    return C;
  }
  // The smoothed trace of a region on bins [k0, k1): its counts on [kA, kB) = [k0 - r, k1 + r) clipped to [0, K)
  // (r = the kernel's radius), smoothed by prep_core smooth (scipy gaussian_filter1d, mode "reflect"), clipped at 0,
  // float32, / n_e (compute_ifr_trace, subregion_ifr). Away from the ends the reflected bins are never read by bins in
  // [k0, k1); at an end of the recording kA = 0 or kB = K, where the reflection is the code's own: the values on
  // [k0, k1) equal the whole trace's.
  function traceRange(trains, fs, cfg, K, k0, k1, ne) {
    var sig = cfg.gaussian_window_s / cfg.w_size_s, r = Math.trunc(4.0 * sig + 0.5), kA = Math.max(0, k0 - r), kB = Math.min(K, k1 + r);
    var C = countsRange(trains, fs, cfg.w_size_s, K, kA, kB), R = P.smooth(C, sig), x = new Float32Array(C.length);
    for (var k = 0; k < C.length; k++) x[k] = Math.fround(Math.fround(Math.max(R[k], 0)) / ne);
    return { kA: kA, kB: kB, k0: k0, k1: k1, C: C, x: x, sigmaBins: sig, radius: r };
  }
  // ------------------------------------------------------------------ compliance with the simulated data
  // CHECKED BY THE CODE: sbitool/export.py _EXTRACTION_VS_SIDECAR and _extraction_vs_bank, ported: w_size_s against
  // the sidecar's w_size (required: a sidecar without it is refused), electrodes_per_subset against latent_spec.n_e
  // only where the sidecar holds it; math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=0.0); the messages are
  // the code's ("%r" of the values: pyRepr). CHECKED HERE, PROPOSED (the code does not make these checks): W against
  // the bank's W, and W x w_size_s against the bank's T_win. The smoothing: no sidecar records it.
  var VS = [['w_size_s', ['w_size'], true], ['electrodes_per_subset', ['latent_spec', 'n_e'], false]];
  function isclose(a, b) { if (a === b) return true; if (!isFinite(a) || !isFinite(b)) return false;
    return Math.abs(a - b) <= Math.max(1e-12 * Math.max(Math.abs(a), Math.abs(b)), 0.0); }
  function pyRepr(v, isFloat) {                  // Python's repr of an int or a float
    if (typeof v !== 'number') return v === null || v === undefined ? 'None' : "'" + String(v) + "'";
    if (!isFloat && Number.isInteger(v)) return String(v);
    if (v !== v) return 'nan'; if (v === Infinity) return 'inf'; if (v === -Infinity) return '-inf';
    var a = Math.abs(v);
    if (v !== 0 && (a < 1e-4 || a >= 1e16)) { var s = v.toExponential(), q = s.split('e'), ex = parseInt(q[1], 10);
      return q[0] + 'e' + (ex < 0 ? '-' : '+') + (Math.abs(ex) < 10 ? '0' : '') + Math.abs(ex); }
    var t = String(v); return Number.isInteger(v) ? t + '.0' : t;
  }
  function extractionVsBank(ext, sidecar, where) {
    var side = sidecar || {}, bad = [], rows = [];
    VS.forEach(function (q) { var node = side, found = true;
      for (var i = 0; i < q[1].length; i++) { if (node && typeof node === 'object' && !Array.isArray(node) && q[1][i] in node) node = node[q[1][i]]; else { found = false; break; } }
      var sk = q[1].join('.');
      if (!found) { if (q[2]) { bad.push("the simulated bank's sidecar has no " + sk + ' to compare ' + q[0] + ' with'); rows.push({ key: q[0], bankKey: sk, ok: false, bank: null, mine: ext[q[0]], missing: true }); }
        else rows.push({ key: q[0], bankKey: sk, ok: null, bank: null, mine: ext[q[0]], missing: true }); return; }
      var same = typeof ext[q[0]] === 'number' && typeof node === 'number' && isclose(ext[q[0]], node);
      rows.push({ key: q[0], bankKey: sk, ok: same, bank: node, mine: ext[q[0]], missing: false });
      if (!same) bad.push(q[0] + ' is ' + pyRepr(ext[q[0]], q[0] === 'w_size_s') + " but the simulated bank's sidecar " + sk + ' is ' +
        pyRepr(node, typeof node === 'number' && !Number.isInteger(node) || q[0] === 'w_size_s') + ' (the value the networks were trained on)'); });
    return { ok: bad.length === 0, bad: bad, rows: rows,
      message: bad.length ? '--extraction ' + where + ' does not match the simulated bank: ' + bad.join('; ') : null };
  }
  function compliance(cfg, W, sidecar, where) {
    var v = extractionVsBank(cfg, sidecar, where || '<the configuration>'), side = sidecar || {};
    var bw = typeof side.W === 'number' ? side.W : null, bt = typeof side.T_win === 'number' ? side.T_win : null, dur = W * cfg.w_size_s;
    var prop = [{ key: 'window_bins', bankKey: 'W', ok: bw === null ? null : W === bw, bank: bw, mine: W, missing: bw === null },
                { key: 'window_s', bankKey: 'T_win', ok: bt === null ? null : Math.abs(dur - bt) <= 1e-9 * Math.max(1, Math.abs(bt)), bank: bt, mine: dur, missing: bt === null }];
    var none = [{ key: 'gaussian_window_s', bankKey: null, ok: null, bank: null, mine: cfg.gaussian_window_s, missing: true }];
    var propOk = prop.every(function (r) { return r.ok !== false; });
    return { codeOk: v.ok, codeRows: v.rows, codeBad: v.bad, codeMessage: v.message, propRows: prop, propOk: propOk, noneRows: none, ok: v.ok && propOk };
  }

  // ------------------------------------------------------------------ the statistics of the map and the whole well
  // Times in seconds as sbitool/session.py Session holds them (np.asarray(spikes) / fs); a spike is in the span when
  // t0 <= t < t1 (Session._in_span). Session.statistics: n, n / (t1 - t0) [Hz], scipy.stats.variation(np.diff(t))
  // (std with ddof 0 over the mean) for n >= CV_MIN_SPIKES = 4, None otherwise. Not in the package: the mean ISI
  // (contract C7: (s_n - s_1) / (n - 1), defined for n >= 2) and the three burst statistics of shared/bursts.md.
  var CV_MIN = 4;
  var BURST_DEFAULT = { a: 0.17, b: 0.3, g: 0.2, dmin: 0.01, m: 3 };
  // shared/bursts.md, the MaxInterval detector: (1) cut at d_i > b, the candidate of a piece starts at its first
  // d_i < a and runs to the piece's last spike; (2) a candidate merges into its predecessor iff its gap < g;
  // (3) kept iff q - p + 1 >= m and s_q - s_p >= D_min. Returns 0-based inclusive [p, q] spike indices.
  function bursts(s, par) {
    var n = s.length, out = [], cand = [], a = par.a, b = par.b, i;
    if (n < 2) return out;
    var u = 0;
    for (i = 0; i <= n - 1; i++) {
      if (i === n - 1 || s[i + 1] - s[i] > b) {             // the piece [u, i]
        if (i > u) { for (var j = u; j < i; j++) if (s[j + 1] - s[j] < a) { cand.push([j, i]); break; } }
        u = i + 1; }
    }
    var mg = [], prevQ = -1;
    cand.forEach(function (c) { if (mg.length && (s[c[0]] - s[prevQ]) < par.g) mg[mg.length - 1][1] = c[1]; else mg.push([c[0], c[1]]); prevQ = c[1]; });
    mg.forEach(function (c) { if (c[1] - c[0] + 1 >= par.m && s[c[1]] - s[c[0]] >= par.dmin) out.push(c); });
    return out;
  }
  function statsOf(samples, fs, t0, t1, par) {
    var t = [];
    for (var i = 0; i < samples.length; i++) { var x = samples[i] / fs; if (x >= t0 && x < t1) t.push(x); }
    var n = t.length, d = [], m = 0, q = 0;
    for (i = 1; i < n; i++) d.push(t[i] - t[i - 1]);
    for (i = 0; i < d.length; i++) m += d[i];
    var mean = d.length ? m / d.length : null;
    for (i = 0; i < d.length; i++) q += (d[i] - mean) * (d[i] - mean);
    var B = bursts(t, par || BURST_DEFAULT), inB = 0; B.forEach(function (c) { inB += c[1] - c[0] + 1; });
    return { n: n, rate: n / (t1 - t0), cv: n >= CV_MIN ? Math.sqrt(q / d.length) / mean : null, meanIsi: n >= 2 ? (t[n - 1] - t[0]) / (n - 1) : null,
      bursts: B, burstCount: B.length, burstRate: B.length / ((t1 - t0) / 60), burstFrac: n > 0 ? inB / n : null, times: t };
  }
  // numpy.quantile's default ("linear"): the value at the fractional rank q (n - 1).
  function quantile(sorted, q) { var n = sorted.length; if (!n) return null; var h = (n - 1) * q, lo = Math.floor(h), hi = Math.min(n - 1, lo + 1);
    return sorted[lo] + (h - lo) * (sorted[hi] - sorted[lo]); }
  function summary(vals) { var v = vals.filter(function (x) { return x !== null && x !== undefined && isFinite(x); }).sort(function (a, b) { return a - b; });
    return { n: v.length, min: v.length ? v[0] : null, max: v.length ? v[v.length - 1] : null, q1: quantile(v, 0.25), med: quantile(v, 0.5), q3: quantile(v, 0.75), sorted: v }; }
  // Contract C8: the colour of v on [lo, hi]: t = min(1, max(0, (v - lo) / (hi - lo))), the piecewise-linear
  // interpolation in sRGB between the ramp's seven steps at t = 0, 1/6, ..., 1; hi = lo gives step 4.
  // R6a (round 4): the raw-trace map's cell value, per pixel column of [ta, ta + tl) split in cols: the MID-RANGE of the
  // samples the column covers, (min + max) / 2, read from the stored 1-ms envelope: the smallest minimum and the
  // largest maximum of the envelope's buckets in the column (the same buckets the line view draws; at least one).
  // NaN where the column covers no bucket.
  function midrangeCells(env, fs, ta, tl, cols) { var out = new Float64Array(cols);
    for (var c = 0; c < cols; c++) { var ja = Math.floor(((ta + c / cols * tl) * fs - env.s0) / env.bk), jb = Math.max(ja + 1, Math.floor(((ta + (c + 1) / cols * tl) * fs - env.s0) / env.bk)), lo = Infinity, hi = -Infinity;
      for (var j = Math.max(0, ja); j < Math.min(env.min.length, jb); j++) { if (env.min[j] < lo) lo = env.min[j]; if (env.max[j] > hi) hi = env.max[j]; }
      out[c] = lo === Infinity ? NaN : (lo + hi) / 2; }
    return out; }
  // R6: SpikeInterface's rule (widgets/traces.py, mode "auto"): lines when len(channel_ids) <= 64, else a map
  function traceMode(n, choice) { return choice === 'line' || choice === 'map' ? choice : (n <= 64 ? 'line' : 'map'); }
  function rampColor(ramp, v, lo, hi) {
    var t = hi === lo ? 0.5 : Math.min(1, Math.max(0, (v - lo) / (hi - lo))), x = t * (ramp.length - 1), k = Math.min(ramp.length - 2, Math.floor(x)), f = x - k;
    var a = hex(ramp[k]), b = hex(ramp[k + 1]), c = [0, 1, 2].map(function (i) { return Math.round(a[i] + (b[i] - a[i]) * f); });
    return '#' + c.map(function (q) { return ('0' + q.toString(16)).slice(-2); }).join('').toUpperCase();
  }
  function hex(h) { return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
  // ------------------------------------------------------------------ the interpolated map
  // Contract C1: on a REGULAR grid the map is BILINEAR between the four electrodes of a cell (SpikeInterface's own
  // activity map, probeinterface Probe.to_image(method="linear"), triangulates the contacts instead: scipy
  // griddata on a Delaunay triangulation, which agrees at the electrodes and on the grid lines only), as
  // scipy.interpolate.RegularGridInterpolator
  // (method "linear") computes it: the cell of a point is j = clip(searchsorted(grid, x, side="right") - 1, 0,
  // n - 2) on each axis, and the value the weighted sum of its four corners. A hole (an electrode left out or
  // whose statistic is undefined) is NaN and makes every point whose cell touches it NaN: nothing is
  // interpolated through a hole. G: values [P][P] (row r, column c), NaN for a hole; sub: points per pitch.
  function cellOf(x, n) { return Math.max(0, Math.min(n - 2, Math.floor(x))); }   // searchsorted(0 .. n - 1, x, 'right') - 1, clipped
  function interpMap(G, P, sub) {
    var N = (P - 1) * sub + 1, img = [];
    for (var iy = 0; iy < N; iy++) { var row = new Float64Array(N), y = iy / sub, jy = cellOf(y, P), fy = y - jy;
      for (var ix = 0; ix < N; ix++) { var x = ix / sub, jx = cellOf(x, P), fx = x - jx;
        row[ix] = G[jy][jx] * (1 - fy) * (1 - fx) + G[jy][jx + 1] * (1 - fy) * fx + G[jy + 1][jx] * fy * (1 - fx) + G[jy + 1][jx + 1] * fy * fx; }
      img.push(row); }
    return img;
  }
  // The optional smoothing: a Gaussian of sigma = width / step pixels, scipy.ndimage.gaussian_filter (mode
  // "reflect", truncate 4.0: prep_core smooth along the rows, then the columns). Holes stay holes: the image's
  // valid values (holes set to 0) and its mask of valid points are filtered alike, and the value is their ratio on
  // the valid points (normalised convolution), so a hole never smooths in as a zero (contract C2): G[V] / G[M]
  // where G[M] >= 0.5 and M = 1, empty elsewhere. parts = true also returns G[V] and G[M] (for the check).
  function smooth2d(img, sigma, parts) {
    var N = img.length, M = img[0].length;
    function gf(A) { var R = A.map(function (r) { return P.smooth(r, sigma); }), out = [];
      for (var i = 0; i < N; i++) out.push(new Float64Array(M));
      for (var j = 0; j < M; j++) { var col = new Float64Array(N); for (i = 0; i < N; i++) col[i] = R[i][j]; var c2 = P.smooth(col, sigma); for (i = 0; i < N; i++) out[i][j] = c2[i]; }
      return out; }
    var V = img.map(function (r) { return Float64Array.from(r, function (x) { return isNaN(x) ? 0 : x; }); }),
      Mk = img.map(function (r) { return Float64Array.from(r, function (x) { return isNaN(x) ? 0 : 1; }); });
    var A = gf(V), B = gf(Mk);
    var out = img.map(function (r, i) { return Float64Array.from(r, function (x, j) { return isNaN(x) || !(B[i][j] >= 0.5) ? NaN : A[i][j] / B[i][j]; }); });
    return parts ? { out: out, GV: A, GM: B } : out;
  }
  // ------------------------------------------------------------------ the arrangement of the panels
  // Eight zones, 2 rows of 4 (SpikeInterface-GUI's scheme): z1..z4 the top row, z5..z8 the bottom one. In zone
  // order, a zone holding a panel stretches first downwards (top row only, when the zone below is empty), then to
  // the right while every cell of the column to its right, in its rows, is empty and not yet taken. Rows and
  // columns that no panel reaches give their room to the others.
  function zoneLayout(zones) {
    var taken = {}, rects = [], has = function (r, c) { return !!zones['z' + (r * 4 + c + 1)]; };
    for (var z = 0; z < 8; z++) { var id = zones['z' + (z + 1)]; if (!id) continue;
      var r = Math.floor(z / 4), c = z % 4, rs = 1, cs = 1;
      if (r === 0 && !has(1, c) && !taken['1,' + c]) rs = 2;
      for (;;) { var nc = c + cs; if (nc > 3) break; var free = true;
        for (var rr = r; rr < r + rs; rr++) if (has(rr, nc) || taken[rr + ',' + nc]) free = false;
        if (!free) break; cs++; }
      for (var a = r; a < r + rs; a++) for (var b = c; b < c + cs; b++) taken[a + ',' + b] = id;
      rects.push({ zone: 'z' + (z + 1), panel: id, row: r, col: c, rowSpan: rs, colSpan: cs }); }
    var colsUsed = [0, 1, 2, 3].filter(function (q) { return [0, 1].some(function (p) { return taken[p + ',' + q]; }); }),
      rowsUsed = [0, 1].filter(function (p) { return [0, 1, 2, 3].some(function (q) { return taken[p + ',' + q]; }); });
    var cw = 1 / Math.max(1, colsUsed.length), rh = 1 / Math.max(1, rowsUsed.length);
    rects.forEach(function (R) { var c0 = colsUsed.filter(function (q) { return q < R.col; }).length, cn = colsUsed.filter(function (q) { return q >= R.col && q < R.col + R.colSpan; }).length;
      var r0 = rowsUsed.filter(function (q) { return q < R.row; }).length, rn = rowsUsed.filter(function (q) { return q >= R.row && q < R.row + R.rowSpan; }).length;
      R.x = c0 * cw; R.y = r0 * rh; R.w = cn * cw; R.h = rn * rh; });
    return { rects: rects, taken: taken, cols: colsUsed, rows: rowsUsed };
  }

  // ------------------------------------------------------------------ the map across removed electrodes (D-221)
  // M_e = 1 on the electrodes analysed, 0 on the removed ones (excluded, outside the rate thresholds, statistic
  // undefined). The filled field V*: v_e where M_e = 1; on the removed electrodes the harmonic fill, each the mean of
  // V* over its grid neighbours (up, down, left, right, those that exist), all solved jointly (Gaussian elimination
  // with partial pivoting; the removed electrodes' own values never enter). G: [P][P] values (NaN = removed).
  // Returns null when no electrode is analysed.
  function harmonicFill(G, P) {
    var idx = {}, unk = [], r, c, known = 0;
    for (r = 0; r < P; r++) for (c = 0; c < P; c++) { if (isNaN(G[r][c])) { idx[r + ',' + c] = unk.length; unk.push([r, c]); } else known++; }
    if (!known) return null;
    var n = unk.length, A = [], b = new Float64Array(n);
    for (var i = 0; i < n; i++) { var row = new Float64Array(n), rr = unk[i][0], cc = unk[i][1], deg = 0;
      [[-1, 0], [1, 0], [0, -1], [0, 1]].forEach(function (d) { var y = rr + d[0], x = cc + d[1]; if (y < 0 || x < 0 || y >= P || x >= P) return; deg++;
        if (isNaN(G[y][x])) row[idx[y + ',' + x]] -= 1; else b[i] += G[y][x]; });
      row[i] += deg; A.push(row); }
    for (var k = 0; k < n; k++) { var p = k; for (i = k + 1; i < n; i++) if (Math.abs(A[i][k]) > Math.abs(A[p][k])) p = i;
      if (p !== k) { var t = A[k]; A[k] = A[p]; A[p] = t; var tb = b[k]; b[k] = b[p]; b[p] = tb; }
      for (i = k + 1; i < n; i++) { var f = A[i][k] / A[k][k]; if (f === 0) continue; for (var j = k; j < n; j++) A[i][j] -= f * A[k][j]; b[i] -= f * b[k]; } }
    var x = new Float64Array(n); for (i = n - 1; i >= 0; i--) { var sm = b[i]; for (j = i + 1; j < n; j++) sm -= A[i][j] * x[j]; x[i] = sm / A[i][i]; }
    var V = G.map(function (row) { return Float64Array.from(row); }), M = G.map(function (row) { return Float64Array.from(row, function (v) { return isNaN(v) ? 0 : 1; }); });
    unk.forEach(function (q, i2) { V[q[0]][q[1]] = x[i2]; });
    return { V: V, M: M };
  }
  // The colour field and the opacity field: the bilinear interpolation (interpMap) of V* and of M; with smoothing,
  // each passed through gaussian_filter (gf2d: prep_core smooth along the rows, then the columns).
  function gf2d(A, sigma) { var N = A.length, Mn = A[0].length, R = A.map(function (r) { return P.smooth(r, sigma); }), out = [], i;
    for (i = 0; i < N; i++) out.push(new Float64Array(Mn));
    for (var j = 0; j < Mn; j++) { var col = new Float64Array(N); for (i = 0; i < N; i++) col[i] = R[i][j]; var c2 = P.smooth(col, sigma); for (i = 0; i < N; i++) out[i][j] = c2[i]; }
    return out; }
  function mapFields(G, Pn, sub, sigma) { var F = harmonicFill(G, Pn); if (!F) return null;
    var V = interpMap(F.V, Pn, sub), A = interpMap(F.M, Pn, sub);
    if (sigma > 0) V = gf2d(V, sigma); // R1 (round 3): the opacity is never smoothed: bilinear M at every width
    return { fill: F, color: V, alpha: A }; }
  // ------------------------------------------------------------------ the whole well's smoothing (A4) and the box plots (A7)
  // A Gaussian kernel density estimate of x (scipy.stats.gaussian_kde with bw_method = c n^(-1/5)): the kernel's
  // standard deviation h = c n^(-1/5) sd(x), sd with n - 1; f(t) = (1 / (n h)) sum phi((t - x_i) / h). Fewer than two
  // distinct values: null.
  function kde(x, c, ts) { var n = x.length; if (n < 2) return null; var m = 0, i; for (i = 0; i < n; i++) m += x[i]; m /= n;
    var q = 0; for (i = 0; i < n; i++) q += (x[i] - m) * (x[i] - m); var sd = Math.sqrt(q / (n - 1)); if (!(sd > 0)) return null;
    var h = c * Math.pow(n, -0.2) * sd, k = 1 / (n * h * Math.sqrt(2 * Math.PI));
    return { h: h, f: ts.map(function (t) { var s = 0; for (var j = 0; j < n; j++) { var z = (t - x[j]) / h; s += Math.exp(-0.5 * z * z); } return k * s; }) }; }
  // numpy.histogram_bin_edges(x, 'sturges'): ceil(log2 n) + 1 equal bins over [min, max] (one bin of width 1 around
  // a single value).
  function histogram(x) { var n = x.length; if (!n) return null; var lo = Math.min.apply(null, x), hi = Math.max.apply(null, x);
    var one = lo === hi; if (one) { lo -= 0.5; hi += 0.5; } var nb = one ? 1 : Math.ceil(Math.log2(n)) + 1, w = (hi - lo) / nb, cnt = new Array(nb).fill(0);
    var ed = []; for (var e = 0; e <= nb; e++) ed.push(lo + e * w); ed[nb] = hi;
    x.forEach(function (v) { var k = Math.floor((v - lo) / w); if (k >= nb) k = nb - 1; if (k < 0) k = 0; while (k > 0 && v < ed[k]) k--; while (k < nb - 1 && v >= ed[k + 1]) k++; cnt[k]++; });
    return { lo: lo, hi: hi, nb: nb, w: w, edges: ed, counts: cnt }; }
  // A box plot (matplotlib.cbook.boxplot_stats, whis 1.5): quartiles by numpy.quantile (linear), the median, the
  // whiskers at the most extreme data within 1.5 IQR of the box, the values beyond.
  function boxStats(vals) { var v = vals.filter(function (x) { return x !== null && x !== undefined && isFinite(x); }).sort(function (a, b) { return a - b; }), n = v.length;
    if (!n) return null; var q1 = quantile(v, 0.25), med = quantile(v, 0.5), q3 = quantile(v, 0.75), iqr = q3 - q1, lo = q1 - 1.5 * iqr, hi = q3 + 1.5 * iqr;
    var inside = v.filter(function (x) { return x >= lo && x <= hi; });
    var wlo = inside.length ? inside[0] : q1, whi = inside.length ? inside[inside.length - 1] : q3;
    if (wlo > q1) wlo = q1; if (whi < q3) whi = q3;
    return { n: n, q1: q1, med: med, q3: q3, whislo: wlo, whishi: whi, fliers: v.filter(function (x) { return x < wlo || x > whi; }), min: v[0], max: v[n - 1] }; }
  // ------------------------------------------------------------------ the arrangements (D-221, G6, G7)
  // def.columns = [[width fraction, [row fractions]], ...]; slots s1, s2, ... column by column, top to bottom. W x H
  // the centre's content box [px]. natural(panel, w): the height a panel needs at width w (its header plus a
  // drawing of fixed aspect), or null when it takes its slot. In a column the height a panel does not use goes to
  // the slot below; under the last panel it is ground. A drawing taller than its slot is scaled to it (the panel
  // takes the whole slot).
  function arrLayout(def, slots, W, H, natural, gap) {
    gap = gap || 0; var out = [], x = 0, k = 0;
    if (def.bands) return bandLayout(def, slots, W, H, natural, gap);
    def.columns.forEach(function (col, ci) { var w = col[0] * W, carry = 0, y = 0;
      col[1].forEach(function (fr, ri) { k++; var sid = 's' + k, nom = fr * H, avail = nom + carry, p = slots[sid] || null, used = 0, nat = null;
        if (p) { nat = natural ? natural(p, w - gap) : null; used = nat === null ? avail : Math.min(nat, avail); }
        out.push({ slot: sid, col: ci, row: ri, panel: p, x: x, y: y, w: w, h: used, slotH: avail, natural: nat, scaled: nat !== null && nat > avail, wf: col[0] });
        y += used; carry = avail - used; });
      x += w; });
    return out; }
  // D-223 V1, G7 in a band: def.bands = [[height fraction, [column width fractions]], ...], slots band by band, left to
  // right. A band is as tall as its fraction (plus what the band above freed), except that when every slot of it holds
  // a panel of fixed aspect and they all need less, it is as tall as the tallest of them and the height freed goes to
  // the band below. A panel of fixed aspect takes its natural height (scaled to the band when taller); the others the band's.
  function bandLayout(def, slots, W, H, natural, gap) {
    var out = [], y = 0, carry = 0, k = 0;
    def.bands.forEach(function (band, bi) { var avail = band[0] * H + carry, cells = [], x = 0;
      band[1].forEach(function (wf, ci) { k++; var sid = 's' + k, p = slots[sid] || null, w = wf * W, nat = p && natural ? natural(p, w - gap) : null; cells.push({ sid: sid, p: p, x: x, w: w, nat: nat, wf: wf, ci: ci }); x += w; });
      var fixed = cells.every(function (c) { return c.p && c.nat !== null; }), need = fixed ? Math.max.apply(null, cells.map(function (c) { return c.nat; })) : avail, bh = fixed ? Math.min(avail, need) : avail;
      cells.forEach(function (c) { var used = c.p ? (c.nat === null ? bh : Math.min(c.nat, bh)) : bh;
        out.push({ slot: c.sid, col: c.ci, row: bi, band: bi, panel: c.p, x: c.x, y: y, w: c.w, h: c.p ? used : bh, slotH: bh, natural: c.nat, scaled: c.nat !== null && c.nat > bh, wf: c.wf }); });
      y += bh; carry = avail - bh; });
    return out; }
  // the slots of an arrangement as fractions of the centre: {slot, x, y, w, h, wf} (either form), for the miniature,
  // the thumbnails and the wide rule (a slot is wide when its width fraction >= wide_min)
  function slotFracs(def) { var out = [], k = 0;
    if (def.bands) { var y = 0; def.bands.forEach(function (b) { var x = 0; b[1].forEach(function (wf) { k++; out.push({ slot: 's' + k, x: x, y: y, w: wf, h: b[0], wf: wf }); x += wf; }); y += b[0]; }); return out; }
    var x = 0; def.columns.forEach(function (c) { var y = 0; c[1].forEach(function (hf) { k++; out.push({ slot: 's' + k, x: x, y: y, w: c[0], h: hf, wf: c[0] }); y += hf; }); x += c[0]; }); return out; }
  function wideSlotsOf(def, wideMin) { return slotFracs(def).filter(function (q) { return q.wf >= wideMin - 1e-9; }).map(function (q) { return q.slot; }); }
  // V1: keep the panels placed when the arrangement changes: the wide panels take the wide slots in slot order, the
  // others the remaining slots in slot order; returns {slots, unplaced}
  function placeKeep(def, panels, isWide, wideMin) { var F = slotFracs(def), wide = wideSlotsOf(def, wideMin), z = {}, used = {}, un = [];
    panels.filter(isWide).forEach(function (p) { var s2 = wide.filter(function (q) { return !used[q]; })[0]; if (s2) { z[s2] = p; used[s2] = 1; } else un.push(p); });
    panels.filter(function (p) { return !isWide(p); }).forEach(function (p) { var s2 = F.map(function (q) { return q.slot; }).filter(function (q) { return !used[q]; })[0]; if (s2) { z[s2] = p; used[s2] = 1; } else un.push(p); });
    return { slots: z, unplaced: un }; }
  // ------------------------------------------------------------------ simulated waiting (labelled in the frame)
  // A short delay per step, seeded by the request's key, that grows with the size of the request.
  function delayMs(key, base, perUnit, units) { var hsh = 0; for (var i = 0; i < key.length; i++) hsh = (Math.imul(hsh, 31) + key.charCodeAt(i)) | 0;
    return Math.round((base + perUnit * units) * (0.7 + 0.6 * h32(hsh, 77, 1))); }
  return { envelope: envelope, rawEnvelope: rawEnvelope, h32: h32, voltageSpan: voltageSpan, butterBandSOS: butterBandSOS, sosZi: sosZi, sosfilt: sosfilt, sosfiltfilt: sosfiltfilt, reference: reference,
    processSpan: processSpan, chunkStarts: chunkStarts, noiseLevels: noiseLevels, madFast: madFast, blockPlan: blockPlan, blockOf: blockOf, detectSpan: detectSpan, highOut: highOut, partitionWith: partitionWith,
    countsRange: countsRange, traceRange: traceRange, isclose: isclose, pyRepr: pyRepr, extractionVsBank: extractionVsBank, compliance: compliance,
    delayMs: delayMs, midrangeCells: midrangeCells, traceMode: traceMode, ORDER: ORDER, bursts: bursts, statsOf: statsOf, quantile: quantile, summary: summary, interpMap: interpMap, smooth2d: smooth2d, zoneLayout: zoneLayout, rampColor: rampColor, harmonicFill: harmonicFill, mapFields: mapFields, gf2d: gf2d, kde: kde, histogram: histogram, boxStats: boxStats, arrLayout: arrLayout, slotFracs: slotFracs, wideSlotsOf: wideSlotsOf, placeKeep: placeKeep, BURST_DEFAULT: BURST_DEFAULT, CV_MIN: CV_MIN };
}
if (typeof module !== 'undefined') module.exports = procCore;
