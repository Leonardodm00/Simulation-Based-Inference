// node an_planted.js : the planted spike trains of the recordings the analysis layout works on (D-221, G3): two user
// recordings, culture_01 (30 s, seed 20261129: the first of the illustrative folder, the recording the workbench
// starts from) and culture_02 (24 s, seed 20263129: the third, another seed and shorter), and the tutorial recording
// bundled with the tool (12 s, seed 20270129). The trains come from prep/prep_core.js recording() (read, not
// changed), the generator the inspector and the workbench use. an_build.py turns them into voltage files.
const fs = require('fs');
const P = require('/home/claude/work/proto/prep/prep_core.js')();
const I = require(__dirname + '/an_inspect_core.js')(P, null);
const SPECS = [{ name: 'culture_01', T: 30, seed: 20261129 }, { name: 'culture_02', T: 24, seed: 20263129 }, { name: 'tutorial', T: 12, seed: 20270129 }];
const out = SPECS.map(sp => { const pl = P.recording(I.FS, I.GW, I.BASE, sp.T, sp.seed);
  return { name: sp.name, seed: pl.seed !== undefined ? pl.seed : sp.seed, fs: I.FS, n_samples: pl.n_samples, T_rec: pl.T_rec, ids: pl.ids, coords: pl.ids.map(e => pl.coords[e]),
    planted: pl.ids.map(e => pl.spikes[e]), grid_width: I.GW, index_base: I.BASE, pitch_um: I.PITCH, P: pl.P }; });
fs.writeFileSync(__dirname + '/data/planted.json', JSON.stringify(out));
out.forEach(r => console.log('planted:', r.name, r.ids.length, 'electrodes,', r.planted.reduce((t, s) => t + s.length, 0), 'spikes,', r.n_samples, 'samples, seed', r.seed));
