// node bench_dump.js : the workbench's computations on its illustrative signal, for bench_ref.py (bench_cases.json).
// Everything comes from bench_core.js on top of ../prep/prep_core.js, the files the frame inlines.
const fs = require('fs'), P = require('../prep/prep_core.js')(), B = require('./bench_core.js')(P);
const D = P.DEFAULTS, FS = D.fs_raw_hz;
const cfgOf = o => Object.assign({}, D, o || {}, { detection: Object.assign({}, D.detection, (o || {}).detection || {}) });
const recOf = (bank, k) => { const r = P.folder(bank)[k]; return P.recording(FS, D.grid_width, D.index_base, r.T, r.seed); };
const out = { filters: [], refs: [], detect: [], traces: [], parts: [], windows: [], vs: [] };
// (1) the band-pass on raw voltage, against scipy.signal.butter + sosfiltfilt
[[0, 300, 3000, 0, 4.0], [0, 300, 5000, 2, 1.5], [1, 300, 3000, 4, 0.7], [0, 500, 3000, 3, 2.0]].forEach(([rk, lo, hi, ei, len]) => {
  const rec = recOf('illustrative', rk), e = rec.ids[ei * 17 % rec.ids.length], a = Math.round(3.3 * FS), x = B.voltageSpan(rec, e, a, a + Math.round(len * FS));
  const sos = B.butterBandSOS(B.ORDER, lo, hi, FS);
  out.filters.push({ lo, hi, fs: FS, N: B.ORDER, x: Array.from(x), y: Array.from(B.sosfiltfilt(sos, x)), sos: sos.map(s => [s.b0, s.b1, s.b2, 1, s.a1, s.a2]) });
});
// (2) the reference across the electrodes, against numpy
['median', 'average'].forEach(kind => [3, 4, 9].forEach(C => {
  const rec = recOf('illustrative', 0), ch = rec.ids.slice(0, C).map(e => B.voltageSpan(rec, e, 1000, 3000));
  out.refs.push({ kind, x: ch.map(v => Array.from(v)), y: B.reference(ch, kind).map(v => Array.from(v)) });
}));
// (3) the processing and the detection of a span, against scipy + numpy (processing) and SpikeInterface (detection)
const DC = [
  { tag: 'raw as given (the code today)', bank: 'illustrative', rk: 0, t0: 4.0, len: 3.0, bp: null, ref: 'none', det: {} },
  { tag: 'band-pass 300-3000 Hz', bank: 'illustrative', rk: 0, t0: 4.0, len: 3.0, bp: [300, 3000], ref: 'none', det: {} },
  { tag: 'band-pass and median reference', bank: 'illustrative', rk: 2, t0: 0.0, len: 2.0, bp: [300, 3000], ref: 'median', det: {} },
  { tag: 'average reference, threshold 4', bank: 'illustrative', rk: 3, t0: 10.0, len: 2.5, bp: null, ref: 'average', det: { detect_threshold: 4 } },
  { tag: 'band-pass 300-5000 Hz, sweep 0.5 ms', bank: 'illustrative', rk: 1, t0: 5.0, len: 2.0, bp: [300, 5000], ref: 'none', det: { exclude_sweep_ms: 0.5 } },
  { tag: 'threshold 8, at the recording end', bank: 'illustrative', rk: 5, t0: 25.0, len: 2.0, bp: null, ref: 'none', det: { detect_threshold: 8 } },
  { tag: 'synthetic recording, band-pass', bank: 'synth', rk: 1, t0: 100.0, len: 2.0, bp: [300, 3000], ref: 'median', det: {} },
  { tag: 'a long raw span: 30 s, band-pass', bank: 'synth', rk: 0, t0: 40.0, len: 30.0, bp: [300, 3000], ref: 'none', det: {} },
  { tag: 'a probe row processed together, median, 10 s', bank: 'illustrative', rk: 0, t0: 5.0, len: 10.0, bp: [300, 3000], ref: 'median', det: {}, row: true }];
DC.forEach(c => {
  const rec = recOf(c.bank, c.rk), cfg = cfgOf({ detection: c.det }), part = B.partitionWith(rec, P.rates(rec), cfg, null), mem = c.row ? B.blockOf(rec, part.subs[0].members[0], 'median') : part.subs[0].members.slice(0, 5);
  const a = Math.floor(c.t0 * FS), b = Math.min(rec.n_samples, a + Math.round(c.len * FS)), s = P.sweepSamples(cfg.detection.exclude_sweep_ms, FS);
  const noise = B.noiseLevels(rec, mem, c.bp, c.ref), pr = B.processSpan(rec, mem, a - s, b + s, c.bp, c.ref);
  const m = Math.ceil(0.05 * FS), A = Math.max(0, pr.a - m), Bb = Math.min(rec.n_samples, pr.b + m);
  const cs = B.chunkStarts(rec), ch0 = B.processSpan(rec, mem, cs.starts[0], cs.starts[0] + cs.L, c.bp, c.ref);
  out.detect.push({ tag: c.tag, fs: FS, det: cfg.detection, bp: c.bp, ref: c.ref, N: B.ORDER, a, b, members: mem, noise,
    rawA: A, raw: mem.map(e => Array.from(B.voltageSpan(rec, e, A, Bb))), procA: pr.a, proc: pr.v.map(v => Array.from(v)),
    peaks: B.detectSpan(rec, mem, a, b, cfg.detection, c.bp, c.ref, noise).trains,
    chunk0: { a: cs.starts[0], L: cs.L, v: ch0.v.map(v => Array.from(v)) }, chunkMAD: ch0.v.map(v => P.noiseMAD(v)),
    plan: (() => { const pl = B.blockPlan(rec, mem, a, b, cfg.detection, c.bp, c.ref, null); pl.steps.forEach(f => f()); const r = pl.finish(); return { trains: r.trains, peakV: r.peakV, noise: r.noise }; })() });
});
// (4) the traces of a span: trains as given, and the spikes detected in a span; (5) the partition with the upper threshold
const TC = [
  { tag: 'trains, defaults', bank: 'illustrative', rk: 0, o: {}, mfrMax: null, k0: 200, k1: 500, sub: 0 },
  { tag: 'trains, at the start, wide smoothing', bank: 'illustrative', rk: 1, o: { gaussian_window_s: 0.2 }, mfrMax: null, k0: 0, k1: 300, sub: 2 },
  { tag: 'trains, at the end, fine bins', bank: 'illustrative', rk: 2, o: { w_size_s: 0.005, gaussian_window_s: 0.01 }, mfrMax: null, k0: 4500, k1: 4799, sub: 1 },
  { tag: 'trains, upper threshold 3 Hz', bank: 'illustrative', rk: 0, o: {}, mfrMax: 3, k0: 100, k1: 400, sub: 0 },
  { tag: 'trains, upper threshold 1.5 Hz, 4 regions of 9', bank: 'illustrative', rk: 3, o: { n_subsets: 4 }, mfrMax: 1.5, k0: 0, k1: 2100, sub: 3 },
  { tag: 'trains, upper threshold refuses', bank: 'illustrative', rk: 4, o: {}, mfrMax: 0.3, k0: 0, k1: 100, sub: 0 },
  { tag: 'trains, six excluded by hand and upper 4 Hz', bank: 'illustrative', rk: 0, o: {}, mfrMax: 4, hand: [0, 1, 50, 100, 290, 531], k0: 50, k1: 400, sub: 1 },
  { tag: 'synthetic: bin 0.01 s, smoothing 0.04 s', bank: 'synth', rk: 0, o: { w_size_s: 0.01, gaussian_window_s: 0.04 }, mfrMax: null, k0: 17900, k1: 18300, sub: 0 },
  { tag: 'a long spike-train span: 300 s of the synthetic recording', bank: 'synth', rk: 0, o: { w_size_s: 0.01, gaussian_window_s: 0.04 }, mfrMax: null, k0: 5000, k1: 35000, sub: 2 },
  { tag: 'synthetic, upper threshold 4 Hz', bank: 'synth', rk: 3, o: { w_size_s: 0.01, gaussian_window_s: 0.04 }, mfrMax: 4, k0: 39500, k1: 39999, sub: 4 },
  { tag: 'raw: detected in the span', bank: 'illustrative', rk: 0, o: {}, mfrMax: null, k0: 200, k1: 350, sub: 0, raw: { bp: [300, 3000], ref: 'median' } },
  { tag: 'raw: detected, threshold 4, at the start', bank: 'illustrative', rk: 2, o: { detection: { detect_threshold: 4 } }, mfrMax: 2, k0: 0, k1: 120, sub: 1, raw: { bp: null, ref: 'none' } }];
TC.forEach(c => {
  const rec = recOf(c.bank, c.rk), cfg = cfgOf(c.o), mfr = P.rates(rec), part = B.partitionWith(rec, mfr, cfg, c.mfrMax, c.hand);
  const pc = { tag: c.tag, cfg, mfrMax: c.mfrMax, n_samples: rec.n_samples, spikes: rec.ids.map(e => [e, rec.spikes[e]]),
    excluded: [...new Set(part.excludedHigh.concat(part.excludedHand))].sort((a, b) => a - b), hand: part.excludedHand, refused: part.err, subs: part.subs.map(s => ({ center: s.center, members: s.members })) };
  out.parts.push(pc);
  if (!part.subs.length) return;
  const K = P.nBins(rec.T_rec, cfg.w_size_s), sub = part.subs[Math.min(c.sub, part.subs.length - 1)], ne = sub.members.length;
  let trains = sub.members.map(e => rec.spikes[e]);
  if (c.raw) { const sig = cfg.gaussian_window_s / cfg.w_size_s, r = Math.trunc(4 * sig + 0.5), kA = Math.max(0, c.k0 - r), kB = Math.min(K, c.k1 + r);
    const a = Math.floor(kA * cfg.w_size_s * FS), b = Math.min(rec.n_samples, Math.ceil(kB * cfg.w_size_s * FS) + 1), noise = B.noiseLevels(rec, sub.members, c.raw.bp, c.raw.ref);
    trains = B.detectSpan(rec, sub.members, a, b, cfg.detection, c.raw.bp, c.raw.ref, noise).trains; }
  const tr = B.traceRange(trains, FS, cfg, K, c.k0, c.k1, ne);
  out.traces.push({ tag: c.tag, part: out.parts.length - 1, sub: part.subs.indexOf(sub), K, k0: c.k0, k1: c.k1, trains, ne, raw: !!c.raw,
    x: Array.from(tr.x.subarray(c.k0 - tr.kA, c.k1 - tr.kA)), counts: Array.from(tr.C.subarray(c.k0 - tr.kA, c.k1 - tr.kA)) });
});
// (6) the windows' starts, against the real bank's windows_of
[[40000, 18000], [39999, 18000], [17999, 18000], [18000, 18000], [1500, 256], [1499, 256], [256, 256], [255, 256], [1, 1], [7, 3]].forEach(([K, W]) =>
  out.windows.push({ K, W, starts: P.windowsOf(K, W) }));
// (7) the code's comparison with the bank's sidecar, ported (sbitool/export.py _extraction_vs_bank)
const SYN = { w_size: 0.01, W: 18000, T_win: 180.0, fs: 100.0, latent_spec: { n_latent: 10, n_neurons: 100, T_win: 180.0, fs: 100.0 } };
const ILL = { w_size: 0.02, W: 256, T_win: 5.12, latent_spec: { n_e: 9 } };
const ext = o => Object.assign(cfgOf(), o);
[[ext({ w_size_s: 0.01 }), SYN], [ext({ w_size_s: 0.02 }), SYN], [ext({ w_size_s: 0.01 * (1 + 1e-14) }), SYN], [ext({ w_size_s: 0.01 * (1 + 1e-11) }), SYN],
 [ext({ w_size_s: 0.02 }), ILL], [ext({ w_size_s: 0.02, electrodes_per_subset: 4 }), ILL], [ext({ w_size_s: 0.005, electrodes_per_subset: 16 }), ILL],
 [ext({ w_size_s: 0.00005 }), ILL], [ext({ w_size_s: 0.01 }), { W: 18000 }], [ext({ w_size_s: 0.01, electrodes_per_subset: 3 }), { w_size: 0.01, latent_spec: { n_e: 9 } }],
 [ext({ w_size_s: 0.01 }), { w_size: 0.01, latent_spec: [] }], [ext({ w_size_s: 0.003 }), null], [ext({ w_size_s: 0.1 }), { w_size: 1e-05 }], [ext({ w_size_s: 0.037 }), { w_size: 0.037, latent_spec: { n_e: 9 } }]]
  .forEach(([e, s], i) => out.vs.push({ i, ext: e, sidecar: s, js: B.extractionVsBank(e, s, 'x.json').message }));

// (8) the statistics of the map (sbitool Session.statistics, the mean ISI) and the bursts (shared/bursts.md), per electrode
out.stats = []; out.maps = []; out.quant = [];
const PAR2 = { a: 0.1, b: 0.25, g: 0.4, dmin: 0.05, m: 4 }, PAR3 = { a: 0.2, b: 0.2, g: 0.0, dmin: 0.0, m: 2 };
[{ tag: 'trains, whole recording', bank: 'illustrative', rk: 0, t0: 0, t1: null, par: B.BURST_DEFAULT },
 { tag: 'trains, a span', bank: 'illustrative', rk: 1, t0: 5.5, t1: 17.25, par: B.BURST_DEFAULT },
 { tag: 'trains, other thresholds (merging on)', bank: 'illustrative', rk: 2, t0: 0, t1: 24, par: PAR2 },
 { tag: 'trains, a = b, g = 0, m = 2', bank: 'illustrative', rk: 3, t0: 3, t1: 33, par: PAR3 },
 { tag: 'synthetic folder, 60 s', bank: 'synth', rk: 0, t0: 10, t1: 70, par: B.BURST_DEFAULT },
 { tag: 'synthetic folder, 300 s', bank: 'synth', rk: 2, t0: 50, t1: 350, par: B.BURST_DEFAULT }].forEach(c => {
  const rec = recOf(c.bank, c.rk), t1 = c.t1 === null ? rec.T_rec : Math.min(c.t1, rec.T_rec);
  out.stats.push({ tag: c.tag, fs: FS, T: rec.T_rec, t0: c.t0, t1, par: c.par, ids: rec.ids, trains: rec.ids.map(e => rec.spikes[e]),
    js: rec.ids.map(e => { const s = B.statsOf(rec.spikes[e], FS, c.t0, t1, c.par); delete s.times; return s; }) });
});
{ // the spikes detected in a raw span, on one probe row with a reference
  const rec = recOf('illustrative', 0), cfg = cfgOf(), G = rec.ids.filter(e => rec.coords[e][0] === 3), a = Math.floor(6 * FS), b = Math.floor(16 * FS);
  const noise = B.noiseLevels(rec, G, [300, 3000], 'median'), tr = B.detectSpan(rec, G, a, b, cfg.detection, [300, 3000], 'median', noise).trains;
  out.stats.push({ tag: 'raw, detected in 6-16 s, band-pass and median reference', fs: FS, T: rec.T_rec, t0: 6, t1: 16, par: B.BURST_DEFAULT, ids: G, trains: tr,
    js: G.map((e, i) => { const s = B.statsOf(tr[i], FS, 6, 16, B.BURST_DEFAULT); delete s.times; return s; }) });
}
// (9) the maps: per electrode, interpolated (RegularGridInterpolator), smoothed (gaussian_filter); (10) the well's quartiles
out.stats.forEach((S, si) => { if (S.ids.length < 100) return;
  const rec = recOf(S.tag.indexOf('synthetic') >= 0 ? 'synth' : 'illustrative', 0), Pn = 12;
  [['rate', null], ['cv', null], ['burstRate', 'thr'], ['burstFrac', 'thr'], ['meanIsi', 'hand']].forEach(([key, holes], j) => {
    const G = []; for (let r = 0; r < Pn; r++) { const row = []; for (let c = 0; c < Pn; c++) row.push(NaN); G.push(row); }
    S.ids.forEach((e, i) => { const r = Math.floor(e / 48), c = e % 48; let v = S.js[i][key]; if (v === null) v = NaN;
      if (holes === 'thr' && S.js[i].rate < 0.3) v = NaN; if (holes === 'hand' && (e % 7 === 0)) v = NaN; G[r][c] = v; });
    [[8, 0], [8, 1.5], [6, 4.0], [4, 0.7]].forEach(([sub, sig]) => { const img = B.interpMap(G, Pn, sub), smp = sig > 0 ? B.smooth2d(img, sig, true) : null, sm = smp ? smp.out : null;
      const enc = A => A.map(r => Array.from(r, x => isNaN(x) ? null : x));
      out.maps.push({ tag: S.tag + ' / ' + key + ' / sub ' + sub + ' / sigma ' + sig, P: Pn, sub, sigma: sig, G: enc(G), img: enc(img), sm: sm ? enc(sm) : null, GV: smp ? enc(smp.GV) : null, GM: smp ? enc(smp.GM) : null }); });
    const vals = S.js.map(x => x[key]); const sm = B.summary(vals); out.quant.push({ vals: vals.map(x => x === null || !isFinite(x) ? null : x), q1: sm.q1, med: sm.med, q3: sm.q3, n: sm.n });
  }); });
fs.writeFileSync(__dirname + '/bench_cases.json', JSON.stringify(out));
console.log('cases written: filters', out.filters.length, 'refs', out.refs.length, 'detect', out.detect.length, 'traces', out.traces.length, 'partitions', out.parts.length,
  'windows', out.windows.length, 'bank comparisons', out.vs.length, 'statistics', out.stats.length, 'maps', out.maps.length, 'quartiles', out.quant.length);
