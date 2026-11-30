const { loadComponent } = require('./lib.js'); const fs = require('fs');
const { Component, props } = loadComponent(process.argv[2]);
const c = new Component(props); const D = c._data();
fs.writeFileSync(process.argv[3], JSON.stringify(D));
console.log(Object.keys(D), D.recordings.map(r => [r.recording.name, r.recording.kind, r.recording.ids.length, r.recording.n_samples, r.recording.fs, Object.keys(r), Object.keys(r.recording)]));
