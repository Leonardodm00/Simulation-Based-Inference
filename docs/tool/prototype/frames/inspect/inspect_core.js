// The data inspector's computations (Inspect.dc.html). Pure functions; no "{{" and no closing script tag (inlined).
// The recordings are the preprocessing frame's illustrative ones: prep/prep_core.js (folder, recording, rates,
// partition, noiseMAD, detect) is passed in as P, never copied. SL is the table of SpikeInterface's random chunks
// for the noise estimate, one entry per recording (seed -> {n_samples, L, starts}), computed by gen_inspect.py with
// numpy exactly as SpikeInterface draws them (see slices() below).
// What this file adds: which recordings of the folder are raw voltage and which are spike trains; an illustrative
// raw signal (seeded) built on the planted spike trains; the code's detection run on that signal; the statistics;
// which electrodes enter the regions; the selection on the probe; the simulated wait. Every rule is the code's,
// cited at its function; the SIGNAL is synthetic (illustrative).
function inspectCore(P, SL) {
  var FS = P.DEFAULTS.fs_raw_hz, GW = P.DEFAULTS.grid_width, BASE = P.DEFAULTS.index_base, PITCH = P.DEFAULTS.pitch_um;
  var C = P.DEFAULTS.n_subsets, E = P.DEFAULTS.electrodes_per_subset, THETA = P.DEFAULTS.mfr_threshold_hz;
  // sbitool/schema.py DETECTION_DEFAULT (prep_core DEFAULTS.detection): by_channel, neg, 5.0, 1.0 ms
  var DET = P.DEFAULTS.detection;
  // sbitool/session.py: CV_MIN_SPIKES = 4 (the CV of the inter-spike intervals needs n >= 4 spikes)
  var CV_MIN = 4, MAD_K = 0.6744897501960817;
  // spikeinterface 0.106 core/time_series_tools.py get_random_sample_slices: method "full_random",
  // num_chunks_per_segment 20, chunk_duration "500ms" -> chunk_size int(0.5 fs) (core/job_tools.py
  // chunk_duration_to_chunk_size); sbitool/recordings/si.py passes random_slices_kwargs {"seed": NOISE_SEED = 0}.
  var SI_CHUNKS = 20, SI_CHUNK_S = 0.5, NOISE_SEED = 0;
  var MAX_ROWS = 16, RAW_MAX_VIEW_S = 4;
  // The illustrative folder: prep_core folder('illustrative'); each recording given a kind here (illustrative).
  var KINDS = ['raw', 'spikes', 'raw', 'raw', 'spikes', 'spikes'];
  function folder() {
    return P.folder('illustrative').map(function (r, k) { var kind = KINDS[k % KINDS.length];
      return { k: k, seed: r.seed, T: r.T, name: r.name + (kind === 'raw' ? '.h5' : '_spikes'), kind: kind, n_el: P.PATCH * P.PATCH,
        n_samples: Math.round(r.T * FS) }; });
  }
  // prep_core recording: the spike trains planted in the signal (for a spike-train source: the trains themselves)
  function planted(item) { return P.recording(FS, GW, BASE, item.T, item.seed); }
  // ------------------------------------------------------------------ the illustrative raw signal
  // v_e[k] = sigma_e z(e, k) + sum_j A_{e,j} w((k - s_{e,j}) / fs): Gaussian noise from a counter-based hash (any sample
  // can be read alone, as a reader reads a chunk) and the biphasic waveform of prep_core voltage() at each planted spike.
  function h32(a, b, c) {
    var h = (a ^ 0x9E3779B9) >>> 0;
    h = Math.imul(h ^ ((b + 0x7F4A7C15) | 0), 0x85EBCA6B); h ^= h >>> 13;
    h = Math.imul(h ^ (Math.imul(c, 0x27D4EB2F) | 0), 0xC2B2AE35); h ^= h >>> 16;
    h = Math.imul(h ^ 0x165667B1, 0x846CA68B); h ^= h >>> 15; return h >>> 0;
  }
  function U(a, b, c) { return (h32(a, b, c) + 0.5) / 4294967296; }
  function z(seed, e, k) { var u1 = U(seed, e, 2 * k), u2 = U(seed, e, 2 * k + 1); return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2); }
  function sigmaOf(seed, e) { return 6 + 8 * U(seed + 11, e, 0x7ffffff0); }
  function ampOf(seed, e, j) { return (40 + 80 * U(seed + 13, e, 0x7ffffff1)) * (0.75 + 0.5 * U(seed + 17, e, j)); }
  var WSUP = Math.ceil(0.0015 * FS);
  function shape(ms) { return -Math.exp(-(ms / 0.18) * (ms / 0.18)) + 0.3 * Math.exp(-((ms - 0.55) / 0.35) * ((ms - 0.55) / 0.35)); }
  function lower(a, x) { var lo = 0, hi = a.length; while (lo < hi) { var m = (lo + hi) >> 1; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }
  // one sample (the trace view reads a few seconds this way); the same sum, in the same order, as signal()
  function v(R, e, k) {
    var s = R.planted[e], out = sigmaOf(R.seed, e) * z(R.seed, e, k);
    for (var j = lower(s, k - 2 * WSUP); j < s.length && s[j] <= k + WSUP; j++) out += ampOf(R.seed, e, j) * shape((k - s[j]) / FS * 1000);
    return out;
  }
  // a whole electrode (the detection reads the whole recording): noise first, then each spike in order
  function signal(R, e) {
    var n = R.n_samples, a = new Float64Array(n), sg = sigmaOf(R.seed, e), s = R.planted[e];
    for (var k = 0; k < n; k++) a[k] = sg * z(R.seed, e, k);
    for (var j = 0; j < s.length; j++) { var A = ampOf(R.seed, e, j), k0 = Math.max(0, s[j] - WSUP), k1 = Math.min(n - 1, s[j] + 2 * WSUP);
      for (k = k0; k <= k1; k++) a[k] += A * shape((k - s[j]) / FS * 1000); }
    return a;
  }
  // ------------------------------------------------------------------ the detection (raw sources)
  // The chunks of the noise estimate: get_random_sample_slices draws rng = numpy.random.default_rng(seed);
  // starts = rng.integers(low=0, high=n_samples - L, size=20, endpoint=True), sorted; L = int(0.5 fs). numpy's
  // generator is not ported: gen_inspect.py draws the starts with numpy for each recording and bakes them in (SL).
  function slices(R) { var t = SL && SL[String(R.seed)];
    if (!t || t.n_samples !== R.n_samples) throw new Error('no SpikeInterface chunk table for the recording of seed ' + R.seed);
    return t; }
  // spikeinterface core/recording_tools.py get_noise_levels (method "mad", return_in_uV False, as detect_peaks calls
  // it: sortingcomponents/peak_detection/main.py): per chunk _noise_level_chunk median(|x - median x|) /
  // 0.6744897501960817 (prep_core noiseMAD), then the mean over the chunks. On the whole recording, never a span.
  // mad(x): prep_core noiseMAD's formula with the medians taken on a sorted Float64Array (the same order statistics;
  // inspect_check.js proves the two equal bit for bit) -- noiseMAD's generic sort is too slow for whole recordings.
  function med64(b) { b.sort(); var n = b.length; return n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2; }
  function mad(x) { var b = Float64Array.from(x), m = med64(b), d = new Float64Array(x.length);
    for (var i = 0; i < x.length; i++) d[i] = Math.abs(x[i] - m); return med64(d) / MAD_K; }
  function noiseOf(a, sl) { var s = 0; for (var i = 0; i < sl.starts.length; i++) s += mad(a.subarray(sl.starts[i], sl.starts[i] + sl.L)); return s / sl.starts.length; }
  // The reading of one recording, in steps (the frame runs it under the waiting mark, a few electrodes per step):
  // raw voltage -> sbitool/recordings/si.py from_recording: detect_peaks(method by_channel, peak_sign, detect_threshold,
  // exclude_sweep_ms, random_slices_kwargs seed 0) per channel (prep_core detect, checked against SpikeInterface);
  // spikes[e] = the sorted sample indices of its peaks. The noise levels and the peaks' amplitudes (by_channel.py
  // compute: amplitude = traces[sample, channel]) are what the detector computes and from_recording discards:
  // kept here, PROPOSED for display. Spike trains -> used as they are (si.py from_sorting / ptrain.py read).
  function reader(item) {
    var pl = planted(item), raw = item.kind === 'raw';
    var R = { kind: item.kind, name: item.name, seed: pl.seed, fs: pl.fs, n_samples: pl.n_samples, T_rec: pl.T_rec, ids: pl.ids, coords: pl.coords, P: pl.P,
      planted: pl.spikes, spikes: {}, times: {}, noise: raw ? {} : null, amps: raw ? {} : null };
    var i = 0, sl = raw ? slices(R) : null;
    function one(e) {
      if (raw) { var a = signal(R, e), nz = noiseOf(a, sl), pk = P.detect(a, DET, FS, nz).peaks;
        R.noise[e] = nz; R.spikes[e] = pk; R.amps[e] = pk.map(function (q) { return a[q]; }); }
      else R.spikes[e] = pl.spikes[e];
      R.times[e] = R.spikes[e].map(function (q) { return q / FS; });   // session.py: t = sample / fs_raw_hz [s]
    }
    return { total: R.ids.length, done: function () { return i; }, finished: function () { return i >= R.ids.length; },
      step: function (k) { var stop = Math.min(R.ids.length, i + (k || 1)); for (; i < stop; i++) one(R.ids[i]); return i; },
      result: function () { return i >= R.ids.length ? R : null; } };
  }
  function read(item) { var r = reader(item); r.step(r.total); return r.result(); }
  // ------------------------------------------------------------------ the statistics
  // sbitool/session.py Session._in_span: spikes with t0 <= t < t1; Session.statistics: n, n / (t1 - t0) [Hz], and
  // scipy.stats.variation(np.diff(t)) (std ddof 0 over the mean) for n >= CV_MIN_SPIKES, None otherwise.
  function inSpan(R, e, t0, t1) { var t = R.times[e], out = []; for (var i = 0; i < t.length; i++) if (t[i] >= t0 && t[i] < t1) out.push(i); return out; }
  function cv(ts) {
    if (ts.length < CV_MIN) return null;
    var d = [], m = 0, q = 0, i; for (i = 1; i < ts.length; i++) d.push(ts[i] - ts[i - 1]);
    for (i = 0; i < d.length; i++) m += d[i]; m /= d.length;
    for (i = 0; i < d.length; i++) q += (d[i] - m) * (d[i] - m); return Math.sqrt(q / d.length) / m;
  }
  function median(a) { var b = a.slice().sort(function (p, q) { return p - q; }), n = b.length; if (!n) return null; return n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2; }
  // PROPOSED (not in the code): the noise level of the whole recording; the median amplitude of the electrode's
  // detected peaks in the span (null without a peak there). Raw sources only. The burst statistic is not defined.
  function statistics(R, t0, t1) {
    var out = {}, raw = R.kind === 'raw';
    R.ids.forEach(function (e) { var idx = inSpan(R, e, t0, t1), ts = idx.map(function (j) { return R.times[e][j]; });
      out[e] = { count: idx.length, rate: idx.length / (t1 - t0), cv: cv(ts), noise: raw ? R.noise[e] : null,
        amp: raw ? median(idx.map(function (j) { return R.amps[e][j]; })) : null, burst: null }; });
    return out;
  }
  // ------------------------------------------------------------------ which electrodes enter the regions
  // sbitool/windows.py subregions: mean_firing_rates(inv, inv.T_rec) (the WHOLE recording: MFR_e = N_e / T_rec,
  // T_rec = n_samples / fs_raw), the excluded electrodes' rates deleted, then the extractor's partition_subregions
  // (n_subsets, electrodes_per_subset, mfr_threshold_hz), which refuses with InsufficientElectrodesError.
  // PROPOSED, not in the code: an upper threshold; an electrode with MFR_e > mfr_max_hz is passed as excluded.
  function regions(R, theta, max, hand) {
    var mfr = P.rates(R), H = {}, below = [], above = [], left = {};
    (hand || []).forEach(function (e) { H[e] = true; });
    R.ids.forEach(function (e) { if (mfr[e] < theta) below.push(e); if (max !== null && max !== undefined && mfr[e] > max) { above.push(e); left[e] = true; } if (H[e]) left[e] = true; });
    var m2 = {}; R.ids.forEach(function (e) { if (!left[e]) m2[e] = mfr[e]; });
    var part = P.partition(R.coords, m2, C, E, theta), kept = R.ids.filter(function (e) { return !left[e] && mfr[e] >= theta; });
    return { mfr: mfr, below: below, above: above, hand: R.ids.filter(function (e) { return H[e]; }), kept: kept, exclude: R.ids.filter(function (e) { return left[e]; }),
      subs: part.subs, err: part.err, refusal: refusal(part.err), valid: part.valid.length, need: C * E, C: C, E: E };
  }
  // The refusal's numbers, read from prep_core partition's message, which follows the extractor's two
  // InsufficientElectrodesError messages (channel_subset_extraction.py partition_subregions): "cannot complete
  // subregion #i (size E) around centre c: only k unassigned valid neighbour(s), need E - 1; |V| = v, required C x E"
  // and "formed only f of C requested subregions (size E) from |V| = v valid electrodes; required C x E".
  // windows.subregions raises it as WindowsError("the recording ...: the extractor refuses the partition: ...").
  function refusal(err) {
    if (!err) return null; var m = /cannot complete subregion #(\d+) \(size (\d+)\) around centre (\d+): only (\d+) unassigned valid neighbour\(s\), need (\d+); \|V\| = (\d+), required \d+ x \d+ = (\d+)/.exec(err);
    if (m) return { kind: 'complete', index: +m[1], E: +m[2], centre: +m[3], have: +m[4], needNb: +m[5], V: +m[6], CE: +m[7] };
    m = /formed only (\d+) of (\d+) requested subregions \(size (\d+)\) from \|V\| = (\d+) valid electrodes; required \d+ x \d+ = (\d+)/.exec(err);
    if (m) return { kind: 'formed', formed: +m[1], C: +m[2], E: +m[3], V: +m[4], CE: +m[5] };
    return { kind: 'other', text: err };
  }
  // ------------------------------------------------------------------ selection on the probe
  function uniq(a) { var s = {}, o = []; a.forEach(function (x) { if (!s[x]) { s[x] = true; o.push(x); } }); return o.sort(function (p, q) { return p - q; }); }
  var sel = {
    click: function (cur, e, multi) { if (e === null) return multi ? cur.slice() : []; if (!multi) return [e];
      return cur.indexOf(e) >= 0 ? cur.filter(function (x) { return x !== e; }) : uniq(cur.concat([e])); },
    rect: function (cur, ids, add) { return add ? uniq(cur.concat(ids)) : uniq(ids); },
    all: function (R) { return R.ids.slice(); }, none: function () { return []; },
    invert: function (R, cur) { var s = {}; cur.forEach(function (x) { s[x] = true; }); return R.ids.filter(function (e) { return !s[e]; }); },
    // arrow keys move the focus on the grid (clamped at its edges); space toggles the focused electrode
    move: function (R, f, key) { var c = R.coords[f] || [0, 0], r = c[0], q = c[1];
      if (key === 'ArrowUp') r--; else if (key === 'ArrowDown') r++; else if (key === 'ArrowLeft') q--; else if (key === 'ArrowRight') q++;
      r = Math.max(0, Math.min(R.P - 1, r)); q = Math.max(0, Math.min(R.P - 1, q)); return BASE + r * GW + q; }
  };
  // the probe's geometry in a w x h box: the patch drawn to its pitch (one cell per pitch_um, square cells)
  function layout(R, w, h) { var pad = 26, cell = Math.max(4, Math.min((w - 2 * pad) / R.P, (h - 2 * pad - 14) / R.P));
    return { x0: (w - cell * R.P) / 2, y0: pad, cell: cell, P: R.P, umPerPx: PITCH / cell }; }
  function hit(R, L, x, y) { var c = Math.floor((x - L.x0) / L.cell), r = Math.floor((y - L.y0) / L.cell);
    if (c < 0 || r < 0 || c >= L.P || r >= L.P) return null;
    var cx = L.x0 + (c + 0.5) * L.cell, cy = L.y0 + (r + 0.5) * L.cell; if ((x - cx) * (x - cx) + (y - cy) * (y - cy) > 0.25 * L.cell * L.cell) return null;
    return BASE + r * GW + c; }
  function inRect(R, L, a, b) { var x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]), y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]);
    return R.ids.filter(function (e) { var rc = R.coords[e], cx = L.x0 + (rc[1] + 0.5) * L.cell, cy = L.y0 + (rc[0] + 0.5) * L.cell; return cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1; }); }
  // ------------------------------------------------------------------ the time view: zoom and pan (display only)
  // A view of the span sp = [t0, t1] is V = {z, v0}: its length is L = (t1 - t0) 2^(-z), its start v0. z is kept
  // on a grid of 1e-9 and v0 on a grid of 1 us, so that a zoom undone by the opposite zoom at the same point gives
  // back the same view exactly. Limits: 0 <= z <= log2((t1 - t0) / MIN_WIN_S) (a window of at least 5 ms) and
  // t0 <= v0 <= t1 - L (never beyond the span). Zoom at a time tA keeps tA at the same place in the view, except
  // where the span's edge stops the view (then the view is pushed back inside).
  var MIN_WIN_S = 0.005, WHEEL_STEP = 1.25, BUTTON_STEP = 2;
  function qz(z) { return Math.round(z * 1e9) / 1e9; }
  function qt(t) { return Math.round(t * 1e6) / 1e6 + 0; }
  var view = {
    fit: function (sp) { return { z: 0, v0: sp[0] }; },
    zmax: function (sp) { return Math.log2((sp[1] - sp[0]) / MIN_WIN_S); },
    len: function (sp, V) { return V.z === 0 ? sp[1] - sp[0] : (sp[1] - sp[0]) * Math.pow(2, -V.z); },
    norm: function (sp, V) {
      var z = Number(V && V.z), v0 = Number(V && V.v0); if (!isFinite(z)) z = 0; if (!isFinite(v0)) v0 = sp[0];
      z = qz(Math.max(0, Math.min(view.zmax(sp), z))); var W = { z: z, v0: 0 }, L = view.len(sp, W);
      v0 = qt(v0); if (v0 < sp[0]) v0 = sp[0]; if (v0 + L > sp[1]) v0 = sp[1] - L; if (v0 < sp[0]) v0 = sp[0];
      W.v0 = v0; return W; },
    win: function (sp, V) { var W = view.norm(sp, V); return W.z === 0 ? [sp[0], sp[1]] : [W.v0, W.v0 + view.len(sp, W)]; },
    // f > 1 zooms in, f < 1 out, around the time tA
    zoomAt: function (sp, V, f, tA) { var W = view.norm(sp, V), L = view.len(sp, W), u = (tA - W.v0) / L;
      var W2 = { z: qz(Math.max(0, Math.min(view.zmax(sp), W.z + Math.log2(f)))), v0: 0 }, L2 = view.len(sp, W2);
      W2.v0 = tA - u * L2; return view.norm(sp, W2); },
    pan: function (sp, V, dt) { var W = view.norm(sp, V); return view.norm(sp, { z: W.z, v0: W.v0 + dt }); },
    zoomOf: function (sp, V) { return Math.pow(2, view.norm(sp, V).z); },
    // the wheel: one notch (100 px, 3 lines) = WHEEL_STEP; pixel deltas of a trackpad in proportion, so a gesture is
    // smooth; a single event is capped at 3 notches
    wheelFactor: function (dy, mode) { var px = mode === 1 ? dy * 33.333 : mode === 2 ? dy * 800 : dy; px = Math.max(-300, Math.min(300, px)); return Math.pow(WHEEL_STEP, -px / 100); },
    wheelPx: function (d, mode) { return mode === 1 ? d * 33.333 : mode === 2 ? d * 800 : d; }
  };
  // ------------------------------------------------------------------ the probe view: zoom and pan (display only)
  // P = {k, ox, oy}: a point (x, y) of the fitted probe is drawn at (ox + k x, oy + k y); 1 <= k <= PROBE_MAX_ZOOM;
  // the zoomed probe always covers the box (ox <= 0, ox + k w >= w, the same for y), so it cannot be lost.
  var PROBE_MAX_ZOOM = 8;
  var pview = {
    fit: function () { return { k: 1, ox: 0, oy: 0 }; },
    norm: function (P, w, h) { var k = Math.max(1, Math.min(PROBE_MAX_ZOOM, Number(P && P.k) || 1)), ox = Number(P && P.ox) || 0, oy = Number(P && P.oy) || 0;
      ox = Math.min(0, Math.max(w - k * w, ox)); oy = Math.min(0, Math.max(h - k * h, oy)); if (k === 1) { ox = 0; oy = 0; } return { k: k, ox: ox, oy: oy }; },
    zoomAt: function (P, f, px, py, w, h) { var A = pview.norm(P, w, h), k2 = Math.max(1, Math.min(PROBE_MAX_ZOOM, A.k * f)), r = k2 / A.k;
      return pview.norm({ k: k2, ox: px - (px - A.ox) * r, oy: py - (py - A.oy) * r }, w, h); },
    pan: function (P, dx, dy, w, h) { var A = pview.norm(P, w, h); return pview.norm({ k: A.k, ox: A.ox + dx, oy: A.oy + dy }, w, h); },
    // the core layout seen through the view: hit() and inRect() work on it unchanged
    apply: function (L, P) { return { x0: P.ox + P.k * L.x0, y0: P.oy + P.k * L.y0, cell: P.k * L.cell, P: L.P, umPerPx: L.umPerPx / P.k }; }
  };
  // ------------------------------------------------------------------ the simulated wait (illustrative)
  // A seeded delay that grows with the size of the request: base + per unit of work, times a factor in [0.8, 1.2).
  function rng(seed) { var a = seed >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; var t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  var COST = { open: [400, 0.4], stats: [250, 0.02], traces: [120, 40] };
  function delay(op, size, seed) { var c = COST[op] || [200, 1], u = rng(seed >>> 0)(); return Math.round((c[0] + c[1] * size) * (0.8 + 0.4 * u)); }
  return { FS: FS, GW: GW, BASE: BASE, PITCH: PITCH, C: C, E: E, THETA: THETA, DET: DET, CV_MIN: CV_MIN, MAD_K: MAD_K, SI_CHUNKS: SI_CHUNKS,
    SI_CHUNK_S: SI_CHUNK_S, NOISE_SEED: NOISE_SEED, MAX_ROWS: MAX_ROWS, RAW_MAX_VIEW_S: RAW_MAX_VIEW_S, folder: folder, planted: planted,
    reader: reader, read: read, v: v, signal: signal, slices: slices, statistics: statistics, inSpan: inSpan, regions: regions, sel: sel,
    layout: layout, hit: hit, inRect: inRect, delay: delay, median: median, cv: cv, h32: h32, WSUP: WSUP, mad: mad, refusal: refusal, view: view, pview: pview, MIN_WIN_S: MIN_WIN_S, WHEEL_STEP: WHEEL_STEP, BUTTON_STEP: BUTTON_STEP, PROBE_MAX_ZOOM: PROBE_MAX_ZOOM };
}
if (typeof module !== 'undefined') module.exports = inspectCore;
