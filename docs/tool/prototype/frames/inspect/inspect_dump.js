// node inspect_dump.js : the inputs of the reference (inspect_cases.json) for inspect_ref.py: the illustrative
// folder's recordings (their seeds, lengths, grid places and planted spike trains), probes of the raw signal for the
// reference's port of it, the spans of the statistics and the cases of the regions. Everything comes from
// inspect_core.js over prep_core.js (the files the frame inlines) and si_slices.json (the table the frame bakes in).
// The OUTPUTS (detected spikes, noise, statistics, regions) are computed independently by inspect_ref.py.
const fs = require('fs');
const P = require('/home/claude/work/proto/prep/prep_core.js')(), SL = require(__dirname + '/si_slices.json');
const I = require(__dirname + '/inspect_core.js')(P, SL);
const F = I.folder(), out = { fs: I.FS, det: I.DET, extraction: null, recordings: [], spans: [], regions: [] };
const D = P.DEFAULTS; out.extraction = {}; P.EXTRACTION_KEYS.forEach(k => { out.extraction[k] = D[k]; });
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
F.forEach(item => {
  const pl = I.planted(item), raw = item.kind === 'raw';
  const r = { k: item.k, name: item.name, kind: item.kind, seed: pl.seed, n_samples: pl.n_samples, T_rec: pl.T_rec, ids: pl.ids,
    coords: pl.ids.map(e => pl.coords[e]), planted: pl.ids.map(e => pl.spikes[e]) };
  if (raw) {   // the signal at 600 seeded samples of 4 electrodes, and around 30 planted spikes, for the port's check
    const u = rng(pl.seed + 5), R = { seed: pl.seed, n_samples: pl.n_samples, planted: pl.spikes }, pick = [pl.ids[3], pl.ids[50], pl.ids[77], pl.ids[140]];
    r.probe = pick.map(e => { const ks = []; for (let i = 0; i < 600; i++) ks.push(Math.floor(u() * pl.n_samples));
      pl.spikes[e].slice(0, 30).forEach(s => { ks.push(s); ks.push(Math.min(pl.n_samples - 1, s + 3)); });
      return { e, ks, v: ks.map(k => I.v(R, e, k)) }; });
  }
  out.recordings.push(r);
  [[0, pl.T_rec], [5, 15.5], [0, 3], [pl.T_rec / 2, pl.T_rec], [12.25, 12.75]].forEach(sp => out.spans.push({ k: item.k, t0: sp[0], t1: sp[1] }));
  const mfr = P.rates(pl), hot = pl.ids.slice().sort((a, b) => mfr[b] - mfr[a] || a - b);   // planted rates: the cases only
  [[0.1, null, []], [0, null, []], [0.5, null, []], [0.1, 3, []], [0.1, null, hot.slice(0, 10)], [0.1, 4, hot.slice(20, 25)],
   [2.0, null, []], [0.1, null, hot.slice(0, 60)], [0.1, 0.8, []], [0.3, 2.5, hot.slice(40, 52)]].forEach(c => out.regions.push({ k: item.k, theta: c[0], max: c[1], hand: c[2] }));
});
fs.writeFileSync(__dirname + '/inspect_cases.json', JSON.stringify(out));
console.log('cases written:', out.recordings.length, 'recordings,', out.spans.length, 'spans,', out.regions.length, 'region cases');
