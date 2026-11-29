// The preprocessing's transforms, ported from the code, and the frame's illustrative signal.
// Every rule below is the code's; each function names the file and function it follows. The SIGNAL is synthetic
// (seeded, illustrative); the TRANSFORMS applied to it are the real ones (checked against NumPy / SciPy, the
// real extractor and SpikeInterface by prep_ref.py and prep_check.js).
// No "{{" and no closing script tag may appear in this file (it is inlined into the frame).
function prepCore() {
  // ------------------------------------------------------------------ the defaults
  // sbitool/schema.py: DETECTION_DEFAULT. The extraction's values are the extractor's defaults
  // (Sbi-extractor extractor/channel_subset_extraction.py: partition_subregions n_subsets=9,
  // electrodes_per_subset=9, mfr_threshold=0.1; DEFAULT_W_SIZE 0.02; DEFAULT_GAUSSIAN_WINDOW 0.04;
  // GRID_WIDTH 48; PITCH_UM 60.0; DEFAULT_FS_RAW 10110.09; index_base 0 is load_ptrain_folder's default).
  var DEFAULTS = { electrodes_per_subset: 9, n_subsets: 9, mfr_threshold_hz: 0.1, w_size_s: 0.02,
    gaussian_window_s: 0.04, grid_width: 48, index_base: 0, pitch_um: 60.0, fs_raw_hz: 10110.09,
    detection: { method: 'by_channel', peak_sign: 'neg', detect_threshold: 5.0, exclude_sweep_ms: 1.0 } };
  // sbitool/schema.py: EXTRACTION_KEYS, DETECTION_KEYS (the order the configuration block is written in)
  var EXTRACTION_KEYS = ['electrodes_per_subset', 'n_subsets', 'mfr_threshold_hz', 'w_size_s', 'gaussian_window_s',
    'grid_width', 'index_base', 'pitch_um', 'fs_raw_hz', 'detection'];
  var DETECTION_KEYS = ['method', 'peak_sign', 'detect_threshold', 'exclude_sweep_ms'];
  // Illustrative only: the drawn patch, the recording's length, the window length W. W is the bundle's manifest
  // "W" (the encoder's input length), not an extraction key; 256 is the model builder's value (builder/arch.js).
  var PATCH = 12, T_DEFAULT_S = 30, W_DEFAULT = 256, SEED = 20261129;

  // ------------------------------------------------------------------ seeded generator (illustrative)
  function rng(seed) {                           // mulberry32
    var a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function normal(u) { return function () { var a = u(), b = u(); if (a < 1e-12) a = 1e-12;
    return Math.sqrt(-2 * Math.log(a)) * Math.cos(2 * Math.PI * b); }; }
  function poisson(u, lam) { var L = Math.exp(-lam), k = 0, p = 1; do { k++; p *= u(); } while (p > L && k < 1000); return k - 1; }

  // The spike TIMES do not depend on any setting; only their sample indices depend on fs_raw_hz (as a device's
  // spikes would). The rates follow a smooth hot spot so that regions look spatial; a few electrodes are near-silent.
  // Each recording of the illustrative folder has its own seed; the first is SEED and keeps the values of the
  // first wave (hot spot (4, 7), one electrode in ten near-silent, rate scale 0.7). The others draw their hot spot,
  // their share of near-silent electrodes and their rate scale from a second stream of their seed.
  var _times = {};
  function recParams(seed) {
    if (seed === SEED) return { r0: 4, c0: 7, silent: 0.1, scale: 0.7 };
    var v = rng(seed + 1);
    return { r0: 1 + Math.floor(v() * 10), c0: 1 + Math.floor(v() * 10), silent: 0.05 + 0.25 * v(), scale: 0.45 + 0.6 * v() };
  }
  function spikeTimes(TT, seed) {
    var T_TARGET_S = TT || T_DEFAULT_S, sd = seed || SEED, key = T_TARGET_S + ':' + sd;
    if (_times[key]) return _times[key];
    var u = rng(sd), N = normal(u), bursts = [], t = 1.0, RP = recParams(sd);
    while (t < T_TARGET_S - 1) { bursts.push(t); t += 2.2 + 1.6 * u(); }
    var el = [];
    for (var r = 0; r < PATCH; r++) for (var c = 0; c < PATCH; c++) {
      var hot = 0.35 + 1.9 * Math.exp(-((r - RP.r0) * (r - RP.r0) + (c - RP.c0) * (c - RP.c0)) / 26);
      var rate = Math.exp(Math.log(RP.scale) + 0.9 * N()) * hot;
      if (u() < RP.silent) rate = 0.03 * u();                        // near-silent electrodes
      var ts = [], x = 0;
      for (;;) { x += -Math.log(1 - u()) / (0.35 * rate); if (x >= T_TARGET_S) break; ts.push(x); }
      bursts.forEach(function (b) { var n = poisson(u, 0.65 * rate * 2.6);
        for (var j = 0; j < n; j++) { var y = b + Math.abs(N()) * 0.12; if (y < T_TARGET_S) ts.push(y); } });
      ts.sort(function (p, q) { return p - q; });
      el.push({ r: r, c: c, rate: rate, t: ts });
    }
    _times[key] = { bursts: bursts, el: el };
    return _times[key];
  }

  // The recording at a rate fs: sample indices floor(t fs), sorted, unique (a train of one electrode has at most
  // one spike per sample, as the extractor's raster does: channel_subset_extraction.py load_ptrain_file).
  function recording(fs, gridWidth, indexBase, TT, seed) {
    var sd = seed || SEED, T_TARGET_S = TT || T_DEFAULT_S, T = spikeTimes(T_TARGET_S, sd), n = Math.round(T_TARGET_S * fs), P = Math.min(PATCH, Math.max(1, gridWidth | 0));
    var spikes = {}, coords = {}, ids = [];
    T.el.forEach(function (e) {
      if (e.r >= P || e.c >= P) return;
      var id = indexBase + e.r * gridWidth + e.c;            // the linear index (electrode_coords' inverse)
      var s = [], last = -1;
      e.t.forEach(function (x) { var k = Math.floor(x * fs); if (k >= n) k = n - 1; if (k !== last) s.push(k); last = k; });
      spikes[id] = s; coords[id] = [e.r, e.c]; ids.push(id);
    });
    ids.sort(function (a, b) { return a - b; });
    return { seed: sd, fs: fs, n_samples: n, T_rec: n / fs, spikes: spikes, coords: coords, ids: ids, P: P, bursts: T.bursts };
  }

  // An excerpt of raw voltage on four electrodes around the first burst (illustrative): Gaussian noise of 10 uV and
  // a biphasic, mostly negative waveform at each spike of the train, of a seeded amplitude.
  function voltage(rec) {
    var fs = rec.fs, t0 = rec.bursts[0] - 0.03, L = Math.round(0.25 * fs), s0 = Math.floor(t0 * fs);
    var order = rec.ids.slice().sort(function (a, b) { return rec.spikes[b].length - rec.spikes[a].length || a - b; });
    var chans = order.slice(0, Math.min(4, order.length)).sort(function (a, b) { return a - b; });
    var un = normal(rng(rec.seed + 7)), out = [];
    chans.forEach(function (id, ci) {
      var v = new Float64Array(L), ua = rng(rec.seed + 100 + ci);
      for (var i = 0; i < L; i++) v[i] = 10 * un();
      var truth = [];
      rec.spikes[id].forEach(function (k) {
        var A = 25 + 95 * ua(); if (k < s0 - 40 || k >= s0 + L + 40) return;   // amplitude drawn only for the excerpt
        var c = k - s0; if (c >= 0 && c < L) truth.push({ i: c, a: A });
        var w = Math.ceil(0.0015 * fs);
        for (var d = -w; d <= 2 * w; d++) { var i2 = c + d; if (i2 < 0 || i2 >= L) continue;
          var ms = d / fs * 1000;
          v[i2] += A * (-Math.exp(-(ms / 0.18) * (ms / 0.18)) + 0.3 * Math.exp(-((ms - 0.55) / 0.35) * ((ms - 0.55) / 0.35))); }
      });
      out.push({ id: id, v: v, truth: truth });
    });
    return { s0: s0, L: L, fs: fs, chans: out };
  }

  // ------------------------------------------------------------------ the detection
  // spikeinterface sortingcomponents/peak_detection/by_channel.py: ByChannelPeakDetector (__init__ and compute),
  // with the noise level of core/recording_tools.py _noise_level_chunk (method "mad"): median(|v - median v|) /
  // 0.6744897501960817. The code (sbitool/recordings/si.py from_recording) passes method, peak_sign,
  // detect_threshold, exclude_sweep_ms; SpikeInterface estimates the noise on random chunks (seed 0) and averages
  // them; here the noise is the MAD of the whole excerpt (a simplification, named in the frame).
  function median(a) { var b = Array.prototype.slice.call(a).sort(function (p, q) { return p - q; }), n = b.length;
    if (!n) return NaN; return n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2; }
  function noiseMAD(v) { var m = median(v), d = new Float64Array(v.length);
    for (var i = 0; i < v.length; i++) d[i] = Math.abs(v[i] - m); return median(d) / 0.6744897501960817; }
  function sweepSamples(ms, fs) { return Math.trunc(ms * fs / 1000.0); }       // int(exclude_sweep_ms * fs / 1000.0)
  function detect(v, det, fs, noise) {
    var s = sweepSamples(det.exclude_sweep_ms, fs), thr = noise * det.detect_threshold, n = v.length, out = [];
    // compute() tests traces[s:-s] of a chunk that core/node_pipeline.py pads with s zeros at the recording's two
    // ends (get_chunk_with_margin, add_zeros=True): every sample is tested, its neighbours past an end are 0.
    // With s == 0 the slice [0:-0] is empty, so nothing is detected at all.
    if (s <= 0) return { peaks: out, sweep: s, thr: thr };
    var at = function (k) { return k < 0 || k >= n ? 0 : v[k]; };
    for (var i = 0; i < n; i++) {
      var x = v[i], ok;
      if (det.peak_sign === 'pos') ok = x > thr; else ok = x < -thr;
      for (var j = 1; ok && j <= s; j++) {
        if (det.peak_sign === 'pos') ok = x > at(i - j) && x >= at(i + j); else ok = x < at(i - j) && x <= at(i + j);
      }
      if (ok) out.push(i);
    }
    return { peaks: out, sweep: s, thr: thr };
  }

  // ------------------------------------------------------------------ rates, threshold, partition
  // channel_subset_extraction.py mean_firing_rates: MFR_e = N_spikes(e) / T_rec, T_rec = n_samples / fs_raw.
  function rates(rec) { var m = {}; rec.ids.forEach(function (e) { m[e] = rec.spikes[e].length / rec.T_rec; }); return m; }
  // channel_subset_extraction.py _nearest_indices: candidates by (squared distance on (row, col), index).
  function nearest(centre, cand, coords) {
    var r0 = coords[centre][0], c0 = coords[centre][1];
    return cand.filter(function (e) { return e !== centre; }).map(function (e) {
      var dr = coords[e][0] - r0, dc = coords[e][1] - c0; return [dr * dr + dc * dc, e]; })
      .sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).map(function (x) { return x[1]; });
  }
  // channel_subset_extraction.py partition_subregions: valid V = {e : MFR_e >= theta}; ranked by (MFR desc, index
  // asc); greedy disjoint; an assigned electrode is no new centre; fewer than n_subsets regions of n_e -> refused
  // (InsufficientElectrodesError). Returns the steps too, for the drawing's growth animation.
  function partition(coords, mfrs, C, E, theta) {
    var keys = Object.keys(mfrs).map(Number).sort(function (a, b) { return a - b; });
    var valid = keys.filter(function (e) { return mfrs[e] >= theta; });
    var discarded = keys.filter(function (e) { return mfrs[e] < theta; });
    var ranked = valid.slice().sort(function (a, b) { return (mfrs[b] - mfrs[a]) || (a - b); });
    var assigned = {}, subs = [], err = null;
    for (var i = 0; i < ranked.length; i++) {
      var e = ranked[i]; if (subs.length >= C) break; if (assigned[e]) continue;
      var pool = ranked.filter(function (v) { return !assigned[v]; });
      var nb = nearest(e, pool, coords).slice(0, E - 1);
      if (nb.length < E - 1) { err = 'cannot complete subregion #' + subs.length + ' (size ' + E + ') around centre ' + e +
        ': only ' + nb.length + ' unassigned valid neighbour(s), need ' + (E - 1) + '; |V| = ' + valid.length +
        ', required ' + C + ' x ' + E + ' = ' + C * E; break; }
      var mem = [e].concat(nb); mem.forEach(function (m) { assigned[m] = true; });
      subs.push({ center: e, members: mem, center_mfr: mfrs[e],
        mean_mfr: mem.reduce(function (t, m) { return t + mfrs[m]; }, 0) / mem.length });
    }
    if (!err && subs.length < C) err = 'formed only ' + subs.length + ' of ' + C + ' requested subregions (size ' + E +
      ') from |V| = ' + valid.length + ' valid electrodes; required ' + C + ' x ' + E + ' = ' + C * E;
    subs.sort(function (a, b) { return (b.center_mfr - a.center_mfr) || (a.center - b.center); });
    return { subs: err ? [] : subs, partial: subs, valid: valid, discarded: discarded, err: err };
  }

  // ------------------------------------------------------------------ binning, kernel, pooled trace, windows
  // hpc/dsn/generate_burst_data.py compute_ifr_trace: K = int(T / Dt); edges = arange(K + 1) * Dt; C[k] summed
  // numpy.histogram counts of the spike times in seconds (channel_subset_extraction.py _spike_seconds:
  // sample / fs_raw); numpy.histogram's bins are [e_k, e_{k+1}) with the last one closed.
  function nBins(T, dt) { return Math.trunc(T / dt); }
  function counts(rec, members, dt) {
    var K = nBins(rec.T_rec, dt), C = new Float64Array(Math.max(K, 0)); if (K < 1) return C;
    var edges = new Float64Array(K + 1); for (var k = 0; k <= K; k++) edges[k] = k * dt;
    members.forEach(function (e) { rec.spikes[e].forEach(function (smp) {
      var t = smp / rec.fs; if (t < edges[0] || t > edges[K]) return;
      if (t === edges[K]) { C[K - 1] += 1; return; }
      var lo = 0, hi = K;                                    // the k with edges[k] <= t < edges[k+1]
      while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (edges[mid] <= t) lo = mid; else hi = mid; }
      C[lo] += 1; }); });
    return C;
  }
  // scipy.ndimage gaussian_filter1d(C, sigma = gaussian_window / Dt), its defaults: truncate 4.0 (radius
  // int(4 sigma + 0.5)), mode "reflect" (d c b a | a b c d | d c b a); scipy _gaussian_kernel1d's weights.
  function kernel(sigma) {
    var r = Math.trunc(4.0 * sigma + 0.5), w = [], s = 0;
    for (var m = -r; m <= r; m++) { var g = Math.exp(-0.5 / (sigma * sigma) * m * m); w.push(g); s += g; }
    return { r: r, w: w.map(function (g) { return g / s; }) };
  }
  function reflectIdx(i, n) {
    if (n === 1) return 0;
    var p = 2 * n; i = ((i % p) + p) % p; return i < n ? i : p - 1 - i;
  }
  function smooth(C, sigma) {
    var n = C.length, out = new Float64Array(n), g = kernel(sigma);
    for (var k = 0; k < n; k++) { var acc = 0;
      for (var m = -g.r; m <= g.r; m++) acc += g.w[m + g.r] * C[reflectIdx(k + m, n)];
      out[k] = acc; }
    return out;
  }
  // compute_ifr_trace: clip at 0, float32; channel_subset_extraction.py subregion_ifr: / n_e, float32.
  function pooled(rec, sub, cfg) {
    var C = counts(rec, sub.members, cfg.w_size_s), R = smooth(C, cfg.gaussian_window_s / cfg.w_size_s);
    var x = new Float32Array(C.length), ne = sub.members.length;
    for (var k = 0; k < C.length; k++) x[k] = Math.fround(Math.fround(Math.max(R[k], 0)) / ne);
    return { C: C, R: R, x: x, K: C.length };
  }
  // export_windows/bank_real.py windows_of(K, W): starts 0, W, 2W, ... while they fit.
  function windowsOf(K, W) { var out = []; if (K < W) return out; for (var j = 0; j <= Math.floor((K - W) / W); j++) out.push(j * W); return out; }

  // ------------------------------------------------------------------ the extraction block's validation
  // sbitool/schema.py _extraction: ints >= 1; mfr_threshold_hz >= 0; w_size_s, gaussian_window_s, pitch_um,
  // fs_raw_hz > 0; index_base in {0, 1}; detection None or exactly DETECTION_KEYS with method "by_channel",
  // peak_sign "neg", detect_threshold and exclude_sweep_ms > 0.
  function validate(d) {
    var p = [], isInt = function (v) { return typeof v === 'number' && isFinite(v) && Math.floor(v) === v; },
      num = function (v) { return typeof v === 'number' && isFinite(v); };
    EXTRACTION_KEYS.forEach(function (k) { if (!(k in d)) p.push('missing key extraction.' + k); });
    ['electrodes_per_subset', 'n_subsets', 'grid_width'].forEach(function (k) { if (!(isInt(d[k]) && d[k] >= 1)) p.push('extraction.' + k + ' must be an integer >= 1'); });
    if (!(num(d.mfr_threshold_hz) && d.mfr_threshold_hz >= 0)) p.push('extraction.mfr_threshold_hz must be a finite number in [0, inf)');
    ['w_size_s', 'gaussian_window_s', 'pitch_um', 'fs_raw_hz'].forEach(function (k) { if (!(num(d[k]) && d[k] > 0)) p.push('extraction.' + k + ' must be a finite number in (0, inf)'); });
    if (d.index_base !== 0 && d.index_base !== 1) p.push('extraction.index_base must be one of 0, 1');
    var det = d.detection;
    if (det !== null && det !== undefined) {
      DETECTION_KEYS.forEach(function (k) { if (!(k in det)) p.push('missing key extraction.detection.' + k); });
      if (det.method !== 'by_channel') p.push("extraction.detection.method must be one of 'by_channel'");
      if (det.peak_sign !== 'neg') p.push("extraction.detection.peak_sign must be one of 'neg'");
      ['detect_threshold', 'exclude_sweep_ms'].forEach(function (k) { if (!(num(det[k]) && det[k] > 0)) p.push('extraction.detection.' + k + ' must be a finite number in (0, inf)'); });
    }
    return p;
  }

  // Problems the code's validation lets through (found by this frame's check against SpikeInterface): a sweep that
  // is 0 samples at fs_raw_hz. by_channel.py: exclude_sweep_size = int(exclude_sweep_ms * fs / 1000.0); compute()
  // slices traces[s:-s], empty for s = 0, so no spike is ever detected; sbitool/schema.py accepts any value > 0.
  function minSweepMs(fs) {               // the smallest sweep, rounded up to 0.001 ms, that gives one sample at fs
    var m = Math.ceil(1000 / fs * 1000) / 1000; while (sweepSamples(m, fs) < 1) m = Math.round((m + 0.001) * 1000) / 1000; return m;
  }
  function warnings(cfg) {
    var det = cfg.detection, out = [];
    if (det && typeof det.exclude_sweep_ms === 'number' && det.exclude_sweep_ms > 0 && cfg.fs_raw_hz > 0 && sweepSamples(det.exclude_sweep_ms, cfg.fs_raw_hz) === 0)
      out.push({ id: 'detect_exclude_sweep_ms', min: minSweepMs(cfg.fs_raw_hz), text: 'exclude_sweep_ms = ' + det.exclude_sweep_ms + ' ms is int(' + det.exclude_sweep_ms +
        ' · ' + cfg.fs_raw_hz + ' / 1000) = 0 samples at fs_raw_hz = ' + cfg.fs_raw_hz + ' Hz: SpikeInterface then detects no spike at all, though the code’s validation accepts the value. The smallest sweep that gives one sample is ' +
        minSweepMs(cfg.fs_raw_hz) + ' ms.' });
    return out;
  }
  // The folders' recordings (illustrative): six per source, each with its seed and length. The synthetic source's
  // are 360 to 440 s so that two windows of 180 s fit.
  function folder(kind) {
    var L = kind === 'synth' ? [400, 380, 420, 400, 440, 390] : [30, 36, 24, 42, 30, 27];
    return L.map(function (T, k) { var sd = SEED + 1000 * k, st = spikeTimes(T, sd), active = 0;
      st.el.forEach(function (e) { if (e.t.length) active++; });
      return { k: k, seed: sd, T: T, active: active,
        name: kind === 'synth' ? 'R0_donor' + (k + 1) + '_well' + (1 + k % 2) : 'culture_' + ('0' + (k + 1)).slice(-2) }; });
  }
  // ------------------------------------------------------------------ the whole chain for one configuration
  function run(cfg, opts) {
    opts = opts || {};
    var rec = recording(cfg.fs_raw_hz, cfg.grid_width, cfg.index_base, opts.T, opts.seed);
    var V = voltage(rec), det = cfg.detection;
    var chans = V.chans.map(function (ch) { var nz = noiseMAD(ch.v), d = detect(ch.v, det, V.fs, nz);
      return { id: ch.id, v: ch.v, truth: ch.truth, noise: nz, thr: d.thr, sweep: d.sweep, peaks: d.peaks }; });
    var mfr = rates(rec), part = partition(rec.coords, mfr, cfg.n_subsets, cfg.electrodes_per_subset, cfg.mfr_threshold_hz);
    var K = nBins(rec.T_rec, cfg.w_size_s), W = opts.W || W_DEFAULT, starts = windowsOf(K, W);
    var sel = Math.min(opts.sub || 0, Math.max(part.subs.length - 1, 0)), tr = part.subs.length ? pooled(rec, part.subs[sel], cfg) : null;
    var sigmaBins = cfg.gaussian_window_s / cfg.w_size_s, kr = Math.trunc(4.0 * sigmaBins + 0.5);
    return { rec: rec, volt: { s0: V.s0, L: V.L, chans: chans }, mfr: mfr, part: part, K: K, W: W, starts: starts,
      sel: sel, trace: tr, sigmaBins: sigmaBins, radius: kr, fsIfr: 1 / cfg.w_size_s, refused: part.err,
      nWin: part.subs.length * starts.length, probs: validate(cfg) };
  }
  return { DEFAULTS: DEFAULTS, EXTRACTION_KEYS: EXTRACTION_KEYS, DETECTION_KEYS: DETECTION_KEYS, PATCH: PATCH,
    W_DEFAULT: W_DEFAULT, T_DEFAULT_S: T_DEFAULT_S, recording: recording, voltage: voltage, noiseMAD: noiseMAD,
    detect: detect, sweepSamples: sweepSamples, rates: rates, partition: partition, counts: counts, kernel: kernel,
    smooth: smooth, pooled: pooled, windowsOf: windowsOf, nBins: nBins, validate: validate, folder: folder, SEED: SEED, warnings: warnings, minSweepMs: minSweepMs, run: run };
}
if (typeof module !== 'undefined') module.exports = prepCore;
