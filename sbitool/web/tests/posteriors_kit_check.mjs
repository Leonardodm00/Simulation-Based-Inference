/* posteriors_kit_check.mjs -- the kit's own checks (host, pageNeeds, views) on the Posteriors page (specs/SPEC.md block G4):
 * host_kit_check.mjs as it is, with two things that a recorded page (JSON) cannot hold given back to it:
 *   - the functions of two steps' values (the head of post_layout.js): structure.vec, h2; cond.grid, one, two, bad. The mode
 *     "record" of posteriors_adapt.test.mjs writes them as tables;
 *   - kit.data.host: the node's choice, here among the nodes that the engine listed; start() answers a time at once. The results
 *     are those of a set of nodes (block G4c), its members and its average.
 * Run: node posteriors_kit_check.mjs PAGE.html RECORDED.json KIT_CHECK.js
 *
 * Pure ASCII, LF only. */

import { readFileSync } from 'node:fs';

const NODE = JSON.parse(readFileSync(process.argv[3], 'utf8')).node;
const at = function (t) { return function (i) { return t[i]; }; }, pair = function (t) { return function (i, j) { return t[i + ',' + j]; }; };

function alive(step, v) {
  if (v && v.members) return Object.assign({}, v, { members: v.members.map(function (m) { return Object.assign({}, m, { value: alive(step, m.value) }); }), average: mean(step, v.average) });
  if (step === 'structure') return Object.assign({}, v, { vec: at(v.vec), h2: pair(v.h2) });
  if (step === 'cond') return Object.assign({}, v, { grid: at(v.grid), one: at(v.one), two: pair(v.two), bad: function (i, j) { return j === undefined ? v.bad[i] : v.badTwo[i + ',' + j]; } });
  return v;
}
// the average over the nodes, its functions given back
function mean(step, v) {
  if (step === 'structure') return Object.assign({}, v, { h2: pair(v.h2) });
  if (step !== 'cond') return v;
  const o = Object.assign({}, v, { two: pair(v.two) }); ['grid', 'grid2', 'one', 'one_lo', 'one_hi'].forEach(function (k) { o[k] = at(v[k]); });
  ['withheld', 'n_unresolved'].forEach(function (k) { o[k] = function (i, j) { return j === undefined ? v[k][i] : v[k + '2'][i + ',' + j]; }; }); return o;
}
function hostOf() {
  const h = { choice: NODE.choice, answers: NODE.answers.slice(), actions: {}, live: {}, running: null, refused: null, kept: {}, keep: function () {}, stop: function () {} };
  h.level = [].concat(NODE.choice)[0].split(':')[1];
  h.choose = function (v) { const V = [].concat(v), level = V.length ? V[0].split(':')[1] : h.level, list = NODE.of[level], got = /^node:[^:]*:$/.test(V[0]) ? [list[0].spec] : list.map(function (n) { return n.spec; }).filter(function (q) { return V.indexOf(q) >= 0; }); h.answers[2] = list; h.level = level; h.choice = got.length === 1 ? got[0] : got; };
  h.start = function (id) { h.actions[id] = { running: false, problem: null, value: { seconds: 1, parts: 1, note: '' } }; };
  return h;
}

let R = null;
Object.defineProperty(globalThis, 'RECORDED', { configurable: true, get: function () { return R; }, set: function (r) {
  const layout = r.layout, data = r.data;
  R = Object.assign({}, r, {
    data: function () { return Object.assign(data(), { host: hostOf() }); },
    layout: function (L) { layout(L); L.steps.forEach(function (s) { const f = s.compute; s.compute = function () { return alive(s.id, f()); }; }); return L; } });
} });
await import('./host_kit_check.mjs');
