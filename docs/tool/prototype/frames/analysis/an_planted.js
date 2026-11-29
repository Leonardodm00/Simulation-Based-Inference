// node an_planted.js : the planted spike trains of the illustrative recording the analysis starts from (the first of
// the illustrative folder: culture_01, raw voltage, 30 s, seed 20261129), exactly as the data inspector and the
// workbench build it (prep/prep_core.js recording, inspect_core.js planted; read, not changed). an_build.py turns
// them into the raw signal, the SpikeInterface recording and the spike trains the analysis reads.
const fs = require('fs');
const P = require('/home/claude/work/proto/prep/prep_core.js')();
const I = require(__dirname + '/an_inspect_core.js')(P, null);
const it = I.folder()[0], pl = I.planted(it);
fs.writeFileSync(__dirname + '/data/planted.json', JSON.stringify({ name: it.name, kind: it.kind, seed: pl.seed, fs: I.FS, n_samples: pl.n_samples, T_rec: pl.T_rec,
  ids: pl.ids, coords: pl.ids.map(e => pl.coords[e]), planted: pl.ids.map(e => pl.spikes[e]), grid_width: I.GW, index_base: I.BASE, pitch_um: I.PITCH, P: pl.P }));
console.log('planted:', it.name, pl.ids.length, 'electrodes,', pl.ids.reduce((t, e) => t + pl.spikes[e].length, 0), 'spikes,', pl.n_samples, 'samples');
