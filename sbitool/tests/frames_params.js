// Block 81's contract test, node side (specs/SPEC.md block 81, T81g): loads each built layout page with the kit's
// own harness (kit_check.js `load`: it instantiates the page's Component in node, no network, no browser), reads the
// layout's `params` and prints them as JSON on stdout:
//   {"<layout>": {"section": str, "params": [{id, key, kind, range, step, stepOnly, options: [v...] | null, default,
//                 unit, display, fixed}]}}
// A field that is a function (evaluated at run time) is printed as the string "context".
// Usage: node frames_params.js <build dir> [<layout>=<page relative to the build dir> ...]
// ASCII only.
'use strict';
const path = require('path');
const KIT = path.join(__dirname, '..', '..', 'docs', 'tool', 'prototype', 'frames', 'shared', 'kit', 'kit_check.js');
const PAGES = {
  processing: 'proc/Processing.dc.html', dynamics: 'dyn/Dynamics.dc.html', diagnostics: 'diag/Diagnostics.dc.html',
  posteriors: 'post/Posteriors.dc.html', embeddings: 'emb/Embeddings.dc.html' };
const FIELDS = ['id', 'key', 'kind', 'range', 'step', 'stepOnly', 'options', 'default', 'unit', 'display', 'fixed'];

function field(q, f) {
  const v = q[f];
  if (typeof v === 'function') return 'context';
  if (v === undefined) return null;
  if (f === 'options') return Array.isArray(v) ? v.map(o => (typeof o === 'object' && o !== null ? o.v : o)) : 'context';
  return v;
}

function main(argv) {
  const build = argv[0];
  if (!build) { console.error('usage: node frames_params.js <build dir> [layout=page ...]'); return 2; }
  const pages = Object.assign({}, PAGES);
  argv.slice(1).forEach(a => { const i = a.indexOf('='); if (i > 0) pages[a.slice(0, i)] = a.slice(i + 1); });
  const K = require(KIT);
  const out = {};
  for (const name of Object.keys(pages)) {
    const F = K.load(path.join(build, pages[name]));
    const L = F.mk()._L();
    out[name] = { section: L.section, params: (L.params || []).map(q => { const r = {}; FIELDS.forEach(f => { r[f] = field(q, f); }); return r; }) };
  }
  process.stdout.write(JSON.stringify(out) + '\n');
  return 0;
}

process.exitCode = main(process.argv.slice(2));
