// node bench_signal.js <bank> <k> <out.f32> [proc.json] : writes the frame's illustrative raw voltage of recording k of the
// folder of <bank> (bench_core voltageSpan, the signal the frame draws), every electrode of the probe in id order, as
// float32 samples interleaved by sample (shape n_samples x n_channels), for bench_meta.py to wrap in a real
// SpikeInterface NumpyRecording. Prints the recording's description as JSON (ids, coords, fs, n_samples, spike
// trains). With proc.json: also the frame's processed voltage (benchCore processSpan) of the first probe row on a
// short span for each band-pass / reference setting, to compare with SpikeInterface's own preprocessing.
const fs = require('fs'), P = require('../prep/prep_core.js')(), B = require('./bench_core.js')(P);
const [bank, k, out, procOut] = process.argv.slice(2), D = P.DEFAULTS;
const m = P.folder(bank === 'synth' ? 'synth' : 'illustrative')[+k], rec = P.recording(D.fs_raw_hz, D.grid_width, D.index_base, m.T, m.seed);
const C = rec.ids.length, step = Math.round(rec.fs), fd = out === '-' ? null : fs.openSync(out, 'w');
for (let a = 0; fd !== null && a < rec.n_samples; a += step) {
  const b = Math.min(rec.n_samples, a + step), L = b - a, buf = new Float32Array(L * C);
  rec.ids.forEach((e, c) => { const v = B.voltageSpan(rec, e, a, b); for (let i = 0; i < L; i++) buf[i * C + c] = v[i]; });
  fs.writeSync(fd, Buffer.from(buf.buffer));
}
if (fd !== null) fs.closeSync(fd);
if (procOut) {
  const row = rec.ids.filter(e => rec.coords[e][0] === 0), a = Math.round(4.0 * rec.fs), b = a + Math.round(0.5 * rec.fs), res = [];
  [[null, 'none'], [[300, 3000], 'none'], [null, 'median'], [[300, 3000], 'median'], [[300, 5000], 'average']].forEach(([bp, ref]) => {
    const pr = B.processSpan(rec, row, a, b, bp, ref); res.push({ bp, ref, a, b, members: row, v: pr.v.map(x => Array.from(x)) }); });
  fs.writeFileSync(procOut, JSON.stringify(res));
}
process.stdout.write(JSON.stringify({ name: m.name, T: m.T, seed: m.seed, fs: rec.fs, n_samples: rec.n_samples, ids: rec.ids, coords: rec.ids.map(e => rec.coords[e]),
  spikes: rec.ids.map(e => rec.spikes[e]), order: B.ORDER }));
