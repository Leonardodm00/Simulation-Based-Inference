/* host.test.mjs -- the host (web/host/kit_host.js) and the arrays' cache on a stand-in server, without a browser
 * (specs/SPEC.md block 96, T96c to T96h, T96j's calls). Run: node host.test.mjs. One PASS or FAIL line per check.
 * Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { createKitHost, createStillHost, newStore, progressOf, kitProblem, recordingColours, kitProject, visiblePanels, SEND_AFTER_MS } from '../host/kit_host.js';
import { ArrayCache, readRecord, typed } from '../host/records.js';
import { problemOf } from '../api.js';

let failed = 0;
const real = console.error, said = [];
console.error = function (t) { said.push(String(t)); };
async function check(name, f) {
  try { const m = await f(); console.log('PASS host/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL host/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 6).join(' | ')); }
}
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const tick = function () { return sleep(5); };
function deferred() { const d = {}; d.p = new Promise(function (ok, no) { d.ok = ok; d.no = no; }); return d; }
const refusal = function (name, line, key, status, more) { return Object.assign({ status: status || 400, error: line, busy: false, job: null, problem: { severity: 'refuse', name: name, line: line, what: 'Why.', key: key || null } }, more); };

const ROW = { kind: 'float', range: [0, 1], step: 0.1, stepOnly: false, options: null, default: 0, unit: '', display: null, fixed: null, none_at: null, context: null };
const row = function (id, key, o) { return Object.assign({ id: id, key: key }, ROW, o); };

/** A project of one layout, "t", with two steps, b after a; every answer from memory, every call recorded. */
function world(over) {
  const W = { calls: [], jobs: {}, n: 0, server: 'up', told: [], T: null, stored: {}, active: [], states: { a: 'not_run', b: 'not_run' }, problems: [], records: {}, wait: {} };
  const rows = function (T) { return [row('level', 't.level', { default: 0.5, options: [{ v: 0.5 }, { v: 0.9 }] }), row('top', 't.top', { range: [0, 20], none_at: 0, default: 0 }),
    row('end', 't.end', { range: [0, T], default: T, context: 'T_rec' }), row('t.quiet', 't.quiet', { default: 3, range: [0, 9] })]; };
  W.rows = rows;
  const value = function (r) { const v = r.key in W.stored ? W.stored[r.key] : r.none_at !== null && r.default === r.none_at ? null : r.default; return v; };
  const A = {
    'project.recordings': function () { return [{ subject: 'b/r1', name: 'r1', label: 'b', adapter: 'x' }, { subject: 'b/r2', name: 'r2', label: 'b', adapter: 'x' }]; },
    't.steps': function () { return [{ id: 'a', name: 'First', needs: [], subject: 'recording' }, { id: 'b', name: 'Second', needs: [], subject: 'recording' }]; },
    'config.params': function (a) { return rows(a.subject ? W.T : null); }, 'config.stored': function () { return Object.assign({}, W.stored); },
    'config.values': function () { const o = {}; rows(W.T).forEach(function (r) { o[r.key] = value(r); }); return o; },
    'config.set_value': function (a) { if (a.key === 't.level' && a.value > 1) throw refusal('Configuration', 'level: out of range', 't.level'); W.stored[a.key] = a.key === 't.top' && a.value === 0 ? null : a.value; return A['config.values'](); },
    'config.reset': function (a) { delete W.stored[a.key]; return A['config.values'](); },
    't.states': function () { const o = {}; Object.keys(W.states).forEach(function (k) { o[k] = { state: W.states[k], reasons: [] }; }); return o; },
    't.problems': function () { return W.problems; }, 't.read': function (a) { return W.records[a.step] || null; },
    'project.set_settings': function () { return {}; }, 'project.set_route': function () { return null; }
  };
  W.answers = A;
  W.api = { problemOf: problemOf, serverState: function () { return W.server; }, onServer: function (f) { W.tell = f; return function () { W.off = true; }; },
    project: async function () { return { epoch: 1, project: { name: 'p', folder: '/x/p', route: 'local', settings: { layer: 'expert', explanations: true, motion: false, palette: 'teal' }, model: { path: null, found: false }, sources: { recordings: [{ label: 'b', path: '/r', adapter: 'x' }], simulations: [] } } }; },
    call: async function (e, m, a) { W.calls.push([e + '.' + m, a]); if (W.wait[e + '.' + m]) await W.wait[e + '.' + m].p; const f = A[e + '.' + m]; if (!f) throw new Error('no answer for ' + e + '.' + m); return JSON.parse(JSON.stringify(f(a))); },
    start: async function (e, m, a) { W.calls.push(['start ' + e + '.' + m, a]); if (W.refuse) throw W.refuse; const id = String(++W.n); W.jobs[id] = deferred(); if (m === 'prepare') W.jobs[id].ok({ state: 'done' }); W.last = id; return id; },
    follow: function (id, on) { const d = W.jobs[id] = W.jobs[id] || deferred(); d.on = on; return d.p; },
    cancel: async function (id) { W.calls.push(['cancel', id]); return { job: id, state: 'running', cancelling: true, line: 'it stops at its next unit of work' }; },
    jobs: async function () { return W.active; }, folders: async function () { return { files: W.files || [] }; } };
  Object.assign(W, over);
  return W;
}
const ADAPT = { engine: 't', layout: 't', section: 't', subject: function (c) { return { subject: c.subj, node: null }; }, extra: [], data: function () { return { d: 1 }; }, arrays: { a: ['x'] },
  result: function (step, rec, arrays) { return { step: step, sum: rec.summary, x: arrays.x || null }; } };
const layoutOf = function () { return { id: 't', name: 'T', params: [{ id: 'level', name: 'Level', key: 't.level', options: [{ v: 0.5, label: 'half' }, { v: 0.9, label: 'most' }] }, { id: 'top', name: 'Top', key: 't.top' }, { id: 'end', name: 'End', key: 't.end' }],
  steps: [{ id: 'a', name: 'First', needs: [], params: ['level'], compute: function () { throw new Error('computed here'); } }, { id: 'b', name: 'Second', needs: ['a'], params: [] }],
  panels: [{ id: 'p', step: 'a' }, { id: 'q', step: 'b' }], presets: [{ id: 'one', slots: { s1: 'p' } }, { id: 'two', min: 1, slots: { s1: 'q' } }], problems: function () { return [{ id: 'Level:t.level', severity: 'refuse', fixes: [{ label: 'Use 0.5' }] }, { id: 'mine', severity: 'refuse' }]; }, job: function () {} }; };
async function open(W, adapt) {
  const patches = [], notices = [], kit = { patch: function (o) { patches.push(o); }, state: function () { return { params: W.kitParams || {} }; } };
  const h = await createKitHost({ api: W.api, layout: 't', adapt: Object.assign({}, ADAPT, adapt), store: W.store || newStore(W.api), names: { t: 'The layout', o: 'Other' }, pick: W.pick, notice: function (t) { notices.push(t); } });
  const L = h.layout(layoutOf(), kit);
  await tick();
  return { h: h, L: L, patches: patches, notices: notices, kit: kit, run: function (step, params) {
    const c = { step: step, params: params || h.initial().params, subject: 'b/r1', results: {}, prog: [] };
    c.progress = function (f, n) { c.prog.push([f, n]); }; c.onCancel = function (f) { c.stop = f; };
    c.p = L.steps.filter(function (s) { return s.id === step; })[0].run(c);
    c.p.catch(function () {});
    return c; } };
}
const rec = function (step, params, more) { return Object.assign({ step: step, digest: 'd' + step, params: params, route: 'local', summary: { n: step }, arrays: {} }, more); };
const named = function (W, name) { return W.calls.filter(function (c) { return c[0] === name; }).map(function (c) { return c[1]; }); };

await check('T96f progress', function () {
  assert.equal(progressOf({ stage: 'cut', stage_index: 2, n_stages: 3, done: 5, total: 10, remaining_s: 7.2 }).frac, 0.5);
  assert.equal(progressOf({ stage: 'cut', stage_index: 2, n_stages: 3, done: 5, total: 10, remaining_s: 7.2 }).note, 'cut: 5 of 10, about 8 s left in this stage');
  assert.equal(progressOf({ stage: 'cut', stage_index: 2, n_stages: 3, done: 5, total: null, remaining_s: null }).frac, 1 / 3);
  assert.equal(progressOf({ stage: 'cut', stage_index: 2, n_stages: 3, done: 5, total: null, remaining_s: null }).note, 'cut');
  assert.deepEqual(progressOf({ stage: null, stage_index: 0, n_stages: 3, done: 0, total: null }), { frac: 0, note: '' });
  assert.ok(progressOf({ stage: 'z', stage_index: 3, n_stages: 3, done: 4, total: 4 }).frac < 1);
  assert.deepEqual(progressOf(null), { frac: 0, note: '' });
  return '2 of 3, 5 of 10 -> 0.5; without a total 1/3; below 1 until the job is done';
});
await check('problems', function () {
  assert.deepEqual(kitProblem({ severity: 'advise', name: 'N', line: 'l', what: 'w', key: 't.level' }, { 't.level': 'level' }), { id: 'N:t.level', severity: 'advice', name: 'N', line: 'l', what: 'w', why: '', fixes: [], cause: 'level' });
  assert.equal(kitProblem({ severity: 'report', name: 'N', line: 'l', what: 'w', key: null }, {}).severity, 'advice');
  assert.ok(!('cause' in kitProblem({ severity: 'refuse', name: 'N', line: 'l', what: 'w', key: 'no.row' }, {})));
  return 'refuse, advise and report; a key without a row links nothing';
});
await check('colours and project', function () {
  const K = { palettes: { x: { roles: { recording: { culture_01: 1, culture_02: 2 } } } } };
  recordingColours(K, ['a', 'b', 'c']);
  assert.deepEqual(K.palettes.x.roles.recording, { a: 1, b: 2, c: 1 });
  const P = kitProject({ name: 'p', folder: '/x/p', model: { path: '/m/one.sbibundle', found: true }, sources: { recordings: [{ label: 'b', path: '/r', adapter: 'x' }], simulations: [{ label: 's', path: '/s' }] } }, [{ label: 'b', subject: 'b/r', name: 'r', adapter: 'x' }], null);
  assert.deepEqual([P.project, P.batches[0].recordings[0].id, P.banks[0].label, P.model.name], [{ name: 'p', parent: '/x' }, 'b/r', 's', 'one']);
  const L = layoutOf();
  assert.deepEqual([visiblePanels(L, null, 'guided'), visiblePanels(L, { arr: 'x', slots: { s1: 'q' } }, 'guided')], [['p'], ['q']]);
  return 'the third recording takes the first colour again';
});
await check('the first state, the rows, null values (T96c, T96d)', async function () {
  const W = world(), o = await open(W), q = function (id) { return o.L.params.filter(function (r) { return r.id === id; })[0]; };
  assert.deepEqual(o.h.initial(), { params: { level: 0.5, top: 0, end: null, 't.quiet': 3 }, layer: 'expert', explain: true, pal: 'teal', subj: 'b/r1', motion: false, route: 'local', time: {} });
  assert.deepEqual(q('level').options, [{ v: 0.5, label: 'half' }, { v: 0.9, label: 'most' }]);
  assert.deepEqual([q('end').range, q('top').none_at, 'none_at' in q('level')], [[0, null], 0, false]);
  assert.equal(o.h.openEnd(q('end')), 'up to the recording\u2019s end (known after Detection)');
  assert.ok(q('t.quiet').fixed && q('t.quiet').name === 't.quiet' && !o.L.job && !o.L.steps[0].compute);
  assert.deepEqual(o.h.errors, []);
  W.T = 60; await o.h._readConfig();
  assert.deepEqual([q('end').range, q('end').default, o.h.initial().params.end, o.h.openEnd(q('end'))], [[0, 60], 60, 60, 'up to the recording\u2019s end']);
  assert.equal(o.L.params.length, 4);
  // a key of one side only is told
  const L = layoutOf(); L.params.push({ id: 'zz', name: 'Z', key: 't.zz' }); L.params.shift(); o.h.L = null; o.h.layout(L, o.kit);
  assert.deepEqual(o.h.errors.length, 2); assert.match(o.h.errors.join(), /no key "t.zz".*no parameter "level"/);
  return 'none_at, an open end, a row listed by key, a key of one side only told';
});
await check('a parameter: one queue, the last value, a refusal, reset', async function () {
  const W = world(), o = await open(W), got = [];
  const p1 = o.h.setParam('level', 0.6).catch(function (e) { got.push(e.superseded); }), p2 = o.h.setParam('level', 0.9).then(function () { got.push('taken'); });
  assert.equal(named(W, 'config.set_value').length, 0);
  await sleep(SEND_AFTER_MS + 40); await Promise.all([p1, p2]);
  assert.deepEqual(got, [true, 'taken']);
  assert.deepEqual(named(W, 'config.set_value'), [{ key: 't.level', subject: 'b/r1', node: null, value: 0.9 }]);
  assert.equal(named(W, 't.states').length, 2);
  W.wait['config.set_value'] = deferred();                          // one request at a time
  const bad = o.h.setParam('level', 95), other = o.h.setParam('top', 0);
  bad.catch(function () {}); o.h._flush(); await tick();
  assert.equal(named(W, 'config.set_value').length, 2);
  W.wait['config.set_value'].ok(); delete W.wait['config.set_value'];
  await assert.rejects(bad, function (e) { return e.line === 'level: out of range' && e.id === 'level'; }); await other;
  assert.deepEqual(W.stored, { 't.level': 0.9, 't.top': null });
  assert.deepEqual([o.h.initial().params.level, o.h.initial().params.top], [0.9, 0]);
  await o.h.reset(['level', 'top']);
  assert.deepEqual([W.stored, o.h.initial().params.level], [{}, 0.5]);
  // two defaults that fit only one after the other
  W.stored = { 't.level': 1, 't.top': 1 }; o.h.stored = Object.assign({}, W.stored); const plain = W.answers['config.reset'];
  W.answers['config.reset'] = function (a) { if (a.key === 't.level' && 't.top' in W.stored) throw refusal('Configuration', 'not yet', 't.level'); return plain(a); };
  await o.h.reset(['level', 'top']);
  assert.deepEqual(W.stored, {});
  return 'an unsent value refused, not accepted; 95 refused; two resets in the order that fits';
});
await check('T96h, a run: parameters, progress, result', async function () {
  const W = world({ T: 60 }), o = await open(W), c = o.run('a', { level: 0.9, top: 0, end: 60, 't.quiet': 3 });
  assert.equal(o.h.state('a', 'b/r1'), null);
  await tick();
  assert.deepEqual(named(W, 'start t.run'), [{ subject: 'b/r1', step: 'a', params: { 't.level': 0.9, 't.top': 0, 't.end': null, 't.quiet': 3 } }]);
  W.jobs[W.last].on({ state: 'running', progress: { stage: 'cut', stage_index: 2, n_stages: 3, done: 5, total: 10, remaining_s: null } });
  assert.deepEqual(c.prog, [[0.5, 'cut: 5 of 10']]);
  W.states = { a: 'done', b: 'not_run' }; W.records.a = rec('a', { 't.level': 0.9, 't.end': null, 't.top': null });
  W.jobs[W.last].ok({ state: 'done' });
  assert.deepEqual(await c.p, { step: 'a', sum: { n: 'a' }, x: null });
  assert.equal(o.h.state('a', 'b/r1').state, 'done');
  assert.deepEqual(o.h._ran('a'), { params: { level: 0.9, end: 60, top: 0 }, route: 'local' });
  return 'the span\u2019s end left alone goes as null and reads as the duration in the record';
});
await check('a run that is refused, fails, or is lost; a value refused before it', async function () {
  const W = world(), o = await open(W);
  let c = o.run('a'); await tick(); W.jobs[W.last].ok({ state: 'failed', error: 'x', problem: { name: 'No band', line: 'l', what: 'w', key: null } });
  await assert.rejects(c.p, function (e) { return e.name === 'No band' && e.line === 'l' && e.what === 'w'; });
  c = o.run('a'); await tick(); W.jobs[W.last].ok(null);
  await assert.rejects(c.p, { name: 'The run was lost' });
  W.refuse = refusal('First step needed', 'First: not run', null); c = o.run('b');
  await assert.rejects(c.p, { name: 'First step needed' }); delete W.refuse;
  o.h.setParam('level', 95).catch(function () {}); const n = named(W, 'start t.run').length; c = o.run('a');
  await assert.rejects(c.p, { line: 'level: out of range' });
  assert.equal(named(W, 'start t.run').length, n);
  assert.equal(o.h.state('a', 'b/r1').state, 'not_run');
  return 'each as {name, line, what}; no run with a value the file refused';
});
await check('T96g cancel; the job done all the same', async function () {
  const W = world(), o = await open(W); let c = o.run('a'); await tick(); const first = W.last;
  c.stop(); await tick();
  assert.equal(o.h.cancelLine, 'it stops at its next unit of work'); assert.deepEqual(named(W, 'cancel'), [first]);
  W.states = { a: 'done', b: 'not_run' }; W.records.a = rec('a', {}); o.patches.length = 0;
  W.jobs[first].ok({ state: 'done' }); await c.p; await tick();
  assert.equal(o.h.cancelLine, ''); assert.equal(o.h.state('a', 'b/r1').state, 'done');
  assert.ok(o.patches.some(function (p) { return p.results && p.results['b/r1'].a; }) && o.patches.some(function (p) { return p.jobEnded; }));
  // cancelled, then run again before it has ended: the first's end does not answer for the second
  c = o.run('a'); await tick(); const old = W.last; c.stop(); await tick(); const d = o.run('a'); await tick();
  assert.notEqual(W.last, old); W.jobs[old].ok({ state: 'cancelled' }); await c.p; await tick();
  assert.equal(o.h.state('a', 'b/r1'), null);
  W.jobs[W.last].ok({ state: 'done' }); await d.p; assert.equal(o.h.state('a', 'b/r1').state, 'done');
  return 'Done, not Not run; a second run is not answered for by the first';
});
await check('a run found again, and another layout\u2019s', async function () {
  const W = world({ active: [{ job: '77', lane: 'run', state: 'running', engine: 't', method: 'run', about: { layout: 't', subject: 'b/r1', step: 'a' } }] }), o = await open(W);
  let P = o.L.problems({});
  assert.deepEqual([P[0].severity, P[0].name, P[0].line], ['refuse', 'A run is in progress', 'The layout, First']);
  assert.equal(o.notices[0], 'A run is in progress: The layout, First');
  W.states = { a: 'done', b: 'not_run' }; W.records.a = rec('a', {}); o.patches.length = 0; W.active = [];
  W.jobs['77'].ok({ state: 'done' }); await sleep(20);
  assert.deepEqual([o.L.problems({}).length, o.notices.at(-1)], [0, null]);
  assert.ok(o.patches.some(function (p) { return p.results && p.results['b/r1'].a; }));
  const V = world({ active: [{ job: '9', lane: 'run', state: 'queued', engine: 'o', method: 'run', about: { layout: 'o', step: 'z' } }] }); V.answers['o.steps'] = function () { return [{ id: 'z', name: 'Last' }]; };
  assert.equal((await open(V)).L.problems({})[0].line, 'Other, Last');
  return 'named, followed, its result read';
});
await check('problems of the engine, its own fixes, a busy answer', async function () {
  const W = world({ problems: [{ severity: 'refuse', name: 'Level', line: 'l', what: 'w', key: 't.level' }, { severity: 'report', name: 'R', line: 'l', what: 'w', key: null }] }), o = await open(W);
  const P = o.L.problems({});
  assert.deepEqual(P.map(function (q) { return [q.id, q.severity, q.cause, q.fixes.length]; }), [['Level:t.level', 'refuse', 'level', 1], ['R:', 'advice', undefined, 0]]);
  W.answers['t.problems'] = function () { throw refusal('A run is in progress', 'x', null, 409, { busy: true }); }; W.states.a = 'done';
  await o.h._refresh();
  assert.deepEqual([o.L.problems({}).length, o.h.state('a', 'b/r1').state], [2, 'done']);
  W.server = 'down'; assert.equal(o.L.problems({})[0].name, 'The server does not answer');
  return 'the layout\u2019s own refusals are not shown; while busy the last list stands';
});
await check('saved results, arrays by the panels on the page', async function () {
  const W = world({ states: { a: 'stale', b: 'done' } }), ref = { __array_ref__: true, name: 'x', dtype: '<f8', shape: [2], bytes: 16, digest: 'da' };
  W.records.a = rec('a', { 't.level': 0.9 }, { arrays: { x: ref } }); W.records.b = rec('b', {}); W.api.array = async function () { W.asked = (W.asked || 0) + 1; return Float64Array.of(1, 2); };
  const o = await open(W, { arrays: { a: function (v) { return v.indexOf('q') >= 0 ? ['x'] : []; } } });
  const res = function (s) { const p = o.patches.filter(function (q) { return q.results && s in q.results['b/r1']; }); return p.map(function (q) { return q.results['b/r1'][s]; }); };
  assert.deepEqual([res('a').length, res('a')[0].x, res('b').length, W.asked], [1, null, 1, undefined]);
  assert.deepEqual(o.patches.filter(function (q) { return q.ran && q.ran['b/r1'].a; })[0].ran['b/r1'].a, { params: { level: 0.9 }, route: 'local' });
  o.h.changed('view', { arr: 'one', slots: { s1: 'q' } }); await tick();
  assert.deepEqual([res('a').length, res('a')[1], Array.from(res('a')[2].x), W.asked], [3, null, [1, 2], 1]);
  const st = await createStillHost({ api: W.api, layout: 't', adapt: ADAPT, store: newStore(W.api), names: {}, subject: 'b/r1', steps: ['a'], digests: { a: 'da' } });
  assert.deepEqual([st.drawnFrom, Object.keys(st.initial().results['b/r1']), st.setParam], [{ 't:a': 'da' }, ['a'], undefined]);
  await assert.rejects(createStillHost({ api: W.api, layout: 't', adapt: ADAPT, store: newStore(W.api), names: {}, subject: 'b/r1', steps: ['a'], digests: { a: 'zz' } }), { name: 'The result changed' });
  return 'a stale result is shown; "Computing" while an array is fetched; a picture\u2019s host refuses another digest';
});
await check('the cache: the least recently used out first; a changed record read again, once', async function () {
  let n = 0; const api = { array: async function (r) { n++; const a = new Float64Array(10); a[0] = +r.name; return a; } }, C = new ArrayCache(api, 200), of = { layout: 't', subject: 's', step: 'a' }, r = function (k) { return { name: String(k), digest: 'd' }; };
  await C.get(of, r(1)); await C.get(of, r(2)); await C.get(of, r(1)); await C.get(of, r(3)); assert.equal(C.bytes, 160);
  await C.get(of, r(1)); assert.equal(n, 3); await C.get(of, r(2)); assert.equal(n, 4);
  await Promise.all([C.get(of, r(9)), C.get(of, r(9))]); assert.equal(n, 5);
  let reads = 0, bad = 1; const ref = function (d) { return { __array_ref__: true, name: 'x', dtype: '<f8', shape: [1], digest: d }; };
  const api2 = { call: async function () { reads++; return { digest: 'r' + reads, arrays: { x: ref('r' + reads), draws: ref('r') } }; }, array: async function () { if (bad-- > 0) throw refusal('The result changed', 't:a', null, 409); return new Float64Array(1); } };
  const o = { api: api2, cache: new ArrayCache(api2), engine: 'diagnostics', layout: 'diagnostics', subject: null, step: 'heldout', names: 'all' };
  const got = await readRecord(o); assert.deepEqual([reads, got.digest, Object.keys(got.arrays), Object.keys(got.waiting)], [2, 'r2', ['x'], ['draws']]);
  bad = 2; await assert.rejects(readRecord(Object.assign({}, o, { cache: new ArrayCache(api2) }))); assert.equal(reads, 4);
  const t = typed([[1, null], [true, 4]]); assert.deepEqual([t.shape, Array.from(t)], [[2, 2], [1, NaN, 1, 4]]);
  return 'the held-out draws never asked for';
});
await check('the cluster: a job written at Run, results loaded', async function () {
  const W = world({ files: ['plan.json'] }); W.kitParams = { level: 0.5, top: 0, end: null, 't.quiet': 3 }; let shown = null; W.pick = async function (q) { shown = q; return W.folder; };
  W.answers['jobs.write'] = function () { return { folder: '/x/p/jobs/t-1', file: '/x/p/jobs/t-1/submit.sh', text: '#!/bin/bash', stages: [], problems: [{ severity: 'advise', name: 'Long', line: 'l', what: 'w', key: null }] }; };
  const o = await open(W); assert.deepEqual(await o.h.writeJob(['a', 'b']), { text: '#!/bin/bash', folder: '/x/p/jobs/t-1', id: 't-1' });
  assert.deepEqual(named(W, 'jobs.write'), [{ layout: 't', subjects: ['b/r1'], steps: ['a', 'b'], params: { 't.level': 0.5, 't.top': 0, 't.end': null, 't.quiet': 3 } }]);
  assert.equal(o.L.problems({})[0].name, 'Long');
  W.folder = null; assert.equal(await o.h.loadResults(['a']), null); assert.equal(shown.start, '/x/p/jobs/t-1');
  W.folder = '/back'; let p = o.h.loadResults(['a']); await tick(); assert.deepEqual(named(W, 'start jobs.load'), [{ folder: '/back' }]);
  W.jobs[W.last].ok({ state: 'done', result: { loaded: [], refused: [{ line: 'bad' }], kept: ['results/a.json'] } });
  assert.deepEqual(await p, { line: 'Kept, not replaced: results/a.json. Not loaded: bad.' });
  W.files = []; p = o.h.loadResults(['a']); await tick(); assert.deepEqual(named(W, 'start results.load_folder'), [{ path: '/back' }]);
  W.jobs[W.last].ok({ state: 'failed', problem: { name: 'Load results', line: 'nothing', what: 'w' } }); await assert.rejects(p, { line: 'nothing' });
  return 'jobs.write only at Run; a folder with a plan and one without';
});
await check('settings, another recording, leaving the page', async function () {
  const W = world({ states: { a: 'done', b: 'not_run' } }); W.records.a = rec('a', {}); W.store = newStore(W.api); const o = await open(W);
  o.h.changed('pal', 'rose'); o.h.changed('explain', false); o.h.changed('route', 'hpc'); await W.store.saving;
  assert.deepEqual(named(W, 'project.set_settings'), [{ changes: { palette: 'rose' } }, { changes: { explanations: false } }]); assert.deepEqual(named(W, 'project.set_route'), [{ route: 'hpc' }]);
  o.h.changed('time', { 'b/r1': [1, 2] }); o.h.changed('subj', 'b/r2'); await sleep(20);
  assert.equal(named(W, 't.states').at(-1).subject, 'b/r2'); assert.ok(o.patches.some(function (p) { return p.results && p.results['b/r2']; }));
  o.h.setParam('level', 0.9); o.h.dispose(); await W.store.saving; assert.deepEqual([W.stored['t.level'], W.off], [0.9, true]);
  const again = await open(W); assert.deepEqual([again.h.initial().subj, again.h.initial().time], ['b/r2', { 'b/r1': [1, 2] }]);
  return 'kept for the next page; a value not yet sent is sent when the page is left';
});
console.error = real;
process.exit(failed ? 1 : 0);
