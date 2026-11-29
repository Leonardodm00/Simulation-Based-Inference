// The workbench's computations. The chain's rules are prep_core.js's (inlined beside this file and passed in as P,
// never forked): recording, rates, partition, detect, noiseMAD, sweepSamples, smooth, windowsOf, nBins, validate,
// warnings, folder. This file adds only what the workbench needs on top of them: an illustrative raw voltage for any
// span, the PROPOSED band-pass and reference, the PROPOSED upper firing-rate threshold, the counts on a range of the
// code's bins, and the compliance with the simulated bank (the code's check ported, and the proposed ones).
// Checked against scipy.signal, SpikeInterface, numpy / scipy.ndimage and the real code by bench_ref.py and
// bench_check.js. No "{{" and no closing script tag may appear in this file.
function benchCore(P) {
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
    var steps = G.map(function (e) { return function () { F[e] = filt(voltageSpan(rec, e, A, Bm));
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
      return { noise: noise, trains: trains, peakV: peakV, proc: { a: a0, v: v }, sweep: s };
    }
    return { steps: steps, finish: finish };
  }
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
  // Electrodes whose rate is above mfr_max_hz are left out as sbitool/windows.py subregions leaves out an excluded
  // electrode: their rates are removed before the extractor's partition_subregions (prep_core partition). Checked
  // against the real subregions(recording, extraction, exclude = the same set).
  function highOut(mfr, mfrMax) { var out = []; if (mfrMax == null) return out;
    Object.keys(mfr).forEach(function (e) { if (mfr[e] > mfrMax) out.push(+e); }); return out.sort(function (a, b) { return a - b; }); }
  function partitionWith(rec, mfr, cfg, mfrMax) {
    var excl = highOut(mfr, mfrMax), m2 = {};
    Object.keys(mfr).forEach(function (e) { if (excl.indexOf(+e) < 0) m2[e] = mfr[e]; });
    var part = P.partition(rec.coords, m2, cfg.n_subsets, cfg.electrodes_per_subset, cfg.mfr_threshold_hz);
    part.excludedHigh = excl;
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
  // ------------------------------------------------------------------ simulated waiting (labelled in the frame)
  // A short delay per step, seeded by the request's key, that grows with the size of the request.
  function delayMs(key, base, perUnit, units) { var hsh = 0; for (var i = 0; i < key.length; i++) hsh = (Math.imul(hsh, 31) + key.charCodeAt(i)) | 0;
    return Math.round((base + perUnit * units) * (0.7 + 0.6 * h32(hsh, 77, 1))); }
  return { h32: h32, voltageSpan: voltageSpan, butterBandSOS: butterBandSOS, sosZi: sosZi, sosfilt: sosfilt, sosfiltfilt: sosfiltfilt, reference: reference,
    processSpan: processSpan, chunkStarts: chunkStarts, noiseLevels: noiseLevels, madFast: madFast, blockPlan: blockPlan, blockOf: blockOf, detectSpan: detectSpan, highOut: highOut, partitionWith: partitionWith,
    countsRange: countsRange, traceRange: traceRange, isclose: isclose, pyRepr: pyRepr, extractionVsBank: extractionVsBank, compliance: compliance,
    delayMs: delayMs, ORDER: ORDER };
}
if (typeof module !== 'undefined') module.exports = benchCore;
