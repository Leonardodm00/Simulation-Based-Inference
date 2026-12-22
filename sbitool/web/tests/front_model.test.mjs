/* front_model.test.mjs -- unit checks of front_model.js on hand-made answers of the server (specs/SPEC.md block 97, T97h).
 * Run: node sbitool/web/tests/front_model.test.mjs   (prints PASS / FAIL lines; exit 1 on a failure)
 * Pure ASCII, LF only. */

import { frontModel, readRecent, addRecent, removeRecent, setRecentFound, LINES, RESULTS, RECENT_KEY } from '../front_model.js';

const results = [];
function check(name, fn) {
  try { const detail = fn(); results.push(['PASS', name, detail || '']); }
  catch (err) { results.push(['FAIL', name, err && err.stack ? err.stack.split('\n').slice(0, 4).join(' | ') : String(err)]); }
}
function eq(a, b, what) { const A = JSON.stringify(a), B = JSON.stringify(b); if (A !== B) throw new Error((what || 'value') + ': expected ' + B + ', got ' + A); }

const src = function (label, n) { return { label: label, path: '/d/' + label, adapter: 'ptrain', pattern: null, options: {}, found: true, n_recordings: n, problem: null }; };
const project = function (recs, sims, model) { return { name: 'p1', folder: '/x/p1', sources: { recordings: recs || [], simulations: sims || [] }, model: { path: model ? '/m.pt' : null, found: !!model } }; };
const recs = function (layout, steps, subjects) { return [].concat.apply([], steps.map(function (s) { return subjects.map(function (x) { return { layout: layout, subject: x, step: s, path: 'p', valid: true, damaged: false, reason: null }; }); })); };
const S3 = ['a/r1', 'a/r2', 'b/r3'], ALLP = ['filt', 'ref', 'det', 'win'];
const states = function (m) { return m.steps.map(function (s) { return s.state; }); };
const subs = function (m, i) { return m.steps[i].substeps.map(function (s) { return s.state; }); };
const line = function (m, i) { return m.steps[i].line; };
const B = 'blocked', D = 'done', N = 'notrun', F = 'flagged';

check('T97h no project', function () { eq(frontModel({ project: null }), { project: null, steps: [] }); });
check('T97h an empty project', function () {
  const m = frontModel({ project: project(), entries: [], model: null, states: {}, search: null, jobs: [] });
  eq(m.project, { name: 'p1', folder: '/x/p1' }); eq(m.steps.map(function (s) { return s.id; }), ['proc', 'sim', 'arch', 'run', 'results', 'summary']);
  eq(states(m), [N, N, F, N, B, B]); eq(subs(m, 0), [N, B, B, B]); eq([line(m, 0), line(m, 1), line(m, 3)], [LINES.procNone, LINES.simNone, LINES.run]);
  eq(m.steps.map(function (s) { return s.blockedBy; }), [null, null, null, null, 'run', 'results']); });
check('T97h one recording detected of three', function () {
  const m = frontModel({ project: project([src('a', 2), src('b', 1)]), entries: recs('processing', ['filt', 'ref', 'det'], ['a/r1']).concat(recs('processing', ['det'], ['gone/r9'])) });
  eq(m.steps[0].substeps, [{ id: 'Recording', state: D }, { id: 'Detection', state: N, done: 1, of: 3 }, { id: 'Regions', state: N, done: 0, of: 3 }, { id: 'Preprocessing', state: N, done: 1, of: 3 }]);
  eq([m.steps[0].state, line(m, 0)], [N, 'Detection: 1 of 3']);
  const bad = recs('processing', ['det'], ['a/r2']); bad[0].valid = false; eq(frontModel({ project: project([src('a', 2)]), entries: bad }).steps[0].substeps[1].done, 0, 'a damaged record does not count'); });
check('T97h stale', function () {
  const m = frontModel({ project: project([src('a', 2), src('b', 1)]), entries: recs('processing', ALLP, S3), states: { processing: { filt: { state: D }, ref: { state: 'stale', reasons: ['x'] }, det: { state: D }, win: { state: D } } } });
  eq([m.steps[0].state, subs(m, 0)], ['stale', [D, D, D, 'stale']]); });
check('T97h no model', function () {
  const a = { project: project([src('a', 2), src('b', 1)], [{ label: 's', path: '/s', found: true }]), entries: recs('processing', ALLP, S3), model: null };
  const m = frontModel(a); eq(states(m), [D, D, F, N, B, B]); eq(line(m, 0), '2 sources (a, b) processed with the same settings.'); eq(line(m, 1), 'The simulations are named and listed: 1 bank (s).'); eq(line(m, 4), LINES.resultsRun);
  const w = frontModel(Object.assign({ workflow: 'infer' }, a)); eq([line(w, 4), w.steps[4].blockedBy, w.steps[2].state, w.steps[2].blockedBy], [LINES.resultsModel, null, B, 'results'], 'without the Run step'); });
check('T97h model', function () {
  const m = frontModel({ project: project([src('a', 2)], [], true), entries: [] }); eq(states(m), [N, N, D, N, N, B]); eq(subs(m, 4), [N, B, B]); eq(m.steps[2].substeps.map(function (s) { return s.id; }), ['Encoder', 'Flow']);
  const k = frontModel({ project: project([src('a', 2)], [], true), entries: recs('processing', ALLP, ['a/r1']) }); eq(subs(k, 4), [N, N, N], 'one processed recording opens the posteriors and the embeddings'); });
check('T97h search saved', function () {
  const m = frontModel({ project: project(), search: { block: {}, saved_utc: 't', pipeline: null } }); eq([m.steps[2].state, m.steps[2].substeps.map(function (s) { return s.id; })], [D, ['Ranges', 'GP\u2019s search', 'Training']]); });
check('T97h all', function () {
  let e = recs('processing', ALLP, S3).concat(recs('posteriors', ['node', 'sample'], ['node:abc']));
  RESULTS.forEach(function (q) { e = e.concat(recs(q[1], q[2], q[1] === 'diagnostics' ? [null] : S3)); });
  const a = { project: project([src('a', 2), src('b', 1)], [{ label: 's', path: '/s', found: true }], true), entries: e, model: { name: 'm' }, search: { block: {} } };
  const m = frontModel(a); eq(states(m), [D, D, D, N, D, N]); eq(subs(m, 5), [D, D, N]);
  const r = frontModel(Object.assign({ jobs: { jobs: [{ state: 'running', about: { layout: 'processing', subject: 'a/r1', step: 'det' } }, { state: 'queued', about: null }] } }, a)); eq([r.steps[0].state, subs(r, 0)], ['running', [D, 'running', D, D]], 'a run in progress'); });
check('T97h sources that are not there', function () {
  const lost = Object.assign(src('a', null), { found: false, problem: 'no such folder' }), m = frontModel({ project: project([lost], [{ label: 's', path: '/s', found: false }]) });
  eq([line(m, 0), subs(m, 0), line(m, 1), subs(m, 1)], ['a: not found', [N, B, B, B], 's: not found', [N, B]]); });
check('T97h the recent projects', function () {
  const m = {}, s = { getItem: function (k) { return k in m ? m[k] : null; }, setItem: function (k, v) { m[k] = v; } };
  eq(readRecent(s), []); for (let i = 0; i < 10; i++) addRecent({ name: 'p' + i, folder: '/p' + i }, s); eq(readRecent(s).map(function (q) { return q.name; }), ['p9', 'p8', 'p7', 'p6', 'p5', 'p4', 'p3', 'p2']);
  addRecent({ name: 'p5', folder: '/p5' }, s); eq([readRecent(s).length, readRecent(s)[0].name], [8, 'p5'], 'opened again: first, once');
  setRecentFound('/p5', false, s); eq(readRecent(s)[0], { name: 'p5', folder: '/p5', found: false }, 'gone: it stays, marked'); removeRecent('/p5', s); eq(readRecent(s).length, 7);
  m[RECENT_KEY] = '{broken'; eq(readRecent(s), []); eq(readRecent(null), []); });

results.forEach(function (r) { console.log(r[0] + ' ' + r[1] + (r[2] ? ': ' + r[2] : '')); });
process.exit(results.some(function (r) { return r[0] === 'FAIL'; }) ? 1 : 0);
