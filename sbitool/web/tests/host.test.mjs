/* host.test.mjs -- the host (web/host/kit_host.js) and the arrays' cache on a stand-in server, without a browser
 * (specs/SPEC.md block 96, T96c to T96h, T96j's calls; block 96b, H-a to H-i; block G0, points 1 to 7). Run: node host.test.mjs. One PASS or FAIL line per check.
 * Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { createKitHost, createStillHost, newStore, progressOf, kitProblem, recordingColours, kitProject, visiblePanels, SEND_AFTER_MS, LIVE_AFTER_MS, BUSY_AGAIN_MS, WATCH_MS, PICTURE } from '../host/kit_host.js';
import { readAddress, addressOf } from '../host/address.js';
import { ArrayCache, readRecord, typed } from '../host/records.js';
import { problemOf } from '../api.js';
import { unexpected } from './page_drive.mjs';

let failed = 0;
const real = console.error, said = [];
console.error = function (t) { said.push(String(t)); };
let info = []; console.info = function (t) { info.push(String(t)); };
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
  const patches = [], notices = [], kit = { patch: function (o) { patches.push(o); }, state: function () { return Object.assign({ params: W.kitParams || {} }, W.S); } };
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
  assert.deepEqual(kitProblem({ severity: 'refuse', name: 'N', line: '2 of 9', what: 'w', key: null, values: { made: 2, wanted: 9 } }, {}).values, { made: 2, wanted: 9 });
  assert.equal(kitProblem({ severity: 'refuse', name: 'N', line: 'l', what: 'w', key: null, step: 'b' }, {}).step, 'b');   // SPEC 107e, item 35
  assert.ok(!('step' in kitProblem({ severity: 'refuse', name: 'N', line: 'l', what: 'w', key: null }, {})));
  assert.deepEqual(problemOf({ status: 400, error: 'l', problem: { name: 'N', line: '2 of 9', what: 'w', key: 'k', values: { made: 2 } } }), { name: 'N', line: '2 of 9', what: 'w', key: 'k', values: { made: 2 } });
  assert.ok(!('values' in problemOf({ status: 400, error: 'l', problem: { name: 'N', line: 'l', what: 'w', key: null } })));
  return 'refuse, advise and report; a key without a row links nothing; the numbers of a line are kept';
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
  info = []; const W = world(), o = await open(W), q = function (id) { return o.L.params.filter(function (r) { return r.id === id; })[0]; };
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
  assert.deepEqual([o.h.errors, o.h.unlisted], [['the configuration has no key "t.zz"'], ['level', 't.quiet']]); assert.ok(L.params.filter(function (r) { return r.id === 'level'; })[0].fixed);
  assert.deepEqual(info, ['[sbitool] t: no control for t.quiet (read only on the Configuration page)']);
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
await check('T96h2, a run that makes a duration known: the kit is given the span\u2019s end as it now reads', async function () {
  const W = world({ T: null }), o = await open(W);
  assert.equal(o.h.initial().params.end, null);                 // no record yet: the duration is not known, the end reads as none
  const c = o.run('a', { level: 0.5, top: 0, end: null, 't.quiet': 3 });
  await tick();
  W.T = 60; W.states = { a: 'done', b: 'not_run' }; W.records.a = rec('a', { 't.level': 0.5, 't.end': null, 't.top': null });
  o.patches.length = 0; W.jobs[W.last].ok({ state: 'done' });
  await c.p; await tick();
  const told = o.patches.filter(function (q) { return q.params; }).map(function (q) { return q.params.end; });
  assert.ok(told.length > 0 && told[told.length - 1] === 60, 'the kit was told ' + JSON.stringify(told));
  return 'after the run the row reads 60, not none';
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
await check('H10 a run found when the page opens: the kit\u2019s own, with its Cancel', async function () {
  const job = function (o) { return Object.assign({ job: '77', lane: 'run', state: 'running', engine: 't', method: 'run', about: { layout: 't', subject: 'b/r1', step: 'a' }, started_utc: new Date(Date.now() - 5000).toISOString(), progress: { stage: 'cut', stage_index: 1, n_stages: 2, done: 1, total: 2, remaining_s: null } }, o); };
  const W = world({ active: [job()] }), o = await open(W), told = function () { return o.patches.filter(function (p) { return 'running' in p; }).map(function (p) { return p.running; }); };
  const first = o.h.initial().running; assert.deepEqual([first.step, first.subject, first.frac, first.note], ['a', 'b/r1', 0.25, 'cut: 1 of 2']); assert.ok(first.elapsed >= 5 && first.elapsed < 7);
  assert.deepEqual([o.L.problems({}).length, o.notices.length, o.h.state('a', 'b/r1'), o.h.data.host.actions], [0, 0, null, {}]);
  assert.deepEqual(o.h.data.host.running, { step: 'a', action: null, subject: 'b/r1', own: false });
  W.jobs['77'].on(job({ progress: { stage: 'cut', stage_index: 2, n_stages: 2, done: 1, total: 2, remaining_s: null } })); assert.equal(told().at(-1).frac, 0.75);
  // Cancel from this page: the server's, for that job; its line until the job has ended
  told().at(-1).cancel(); await tick(); assert.deepEqual([named(W, 'cancel'), o.h.cancelLine], [['77'], 'it stops at its next unit of work']);
  const n = told().length; W.jobs['77'].on(job()); assert.equal(told().length, n);
  W.active = []; W.jobs['77'].ok({ state: 'cancelled' }); await sleep(20); assert.equal(o.h.data.host.running, null); assert.deepEqual([o.h.cancelLine, o.patches.some(function (p) { return p.jobEnded; }), o.h.state('a').state], ['', true, 'not_run']);
  // done: its result ends it; failed: its failure; lost: said
  for (const how of ['done', 'failed', null]) {
    const V = world({ active: [job()] }), q = await open(V); V.states = { a: how === 'done' ? 'done' : 'not_run', b: 'not_run' }; V.records.a = how === 'done' ? rec('a', {}) : null; V.active = [];
    V.jobs['77'].ok(how && { state: how, error: 'x', problem: { name: 'No band', line: 'l', what: 'w', key: null } }); await sleep(20);
    const f = q.patches.filter(function (p) { return p.fail; }).map(function (p) { return p.fail.a.name; });
    assert.deepEqual([q.patches.some(function (p) { return p.results && p.results['b/r1'].a; }), f, q.h.other], [how === 'done', how === 'done' ? [] : [how ? 'No band' : 'The run was lost'], null]); q.h.dispose();
  }
  o.h.dispose(); return 'its progress and time from the server; cancelled, done, failed, lost';
});
await check('H10 a run that another page starts, one that was missed, one of another layout', async function () {
  const W = world(), o = await open(W); W.active = [{ job: '5', lane: 'run', state: 'queued', engine: 't', method: 'run', about: { layout: 't', subject: 'b/r2', step: 'b' }, progress: null }];
  await sleep(WATCH_MS + 60); const r = o.patches.filter(function (p) { return p.running; }).at(-1).running; assert.deepEqual([r.step, r.subject, r.note, r.elapsed], ['b', 'b/r2', 'It starts when the run before it has ended', 0]);
  W.active = []; W.states = { a: 'not_run', b: 'done' }; W.records.b = rec('b', {}); W.jobs['5'].ok({ state: 'done' }); await sleep(20); assert.ok(o.patches.some(function (p) { return p.results && p.results['b/r2'] && p.results['b/r2'].b; }));
  // begun and ended between two looks
  W.states.a = 'done'; W.records.a = rec('a', {}); W.active = [{ job: '6', lane: 'run', state: 'done', engine: 't', method: 'run', about: {} }]; o.patches.length = 0; await o.h._watch(); assert.ok(o.patches.some(function (p) { return p.results && p.results['b/r1'].a; }));
  o.patches.length = 0; await o.h._watch(); assert.equal(o.patches.length, 0);
  // the page's own is never taken for another's, though the list is read while it starts
  const gate = deferred(), start = W.api.start; W.api.start = async function (e, m, a) { const id = await start(e, m, a); await gate.p; return id; };
  const c = o.run('a'); await tick(); W.active = [{ job: W.last, lane: 'run', state: 'running', engine: 't', method: 'run', about: { layout: 't', subject: 'b/r1', step: 'a' } }]; await o.h._watch(); assert.equal(o.h.other, null); gate.ok(); await tick(); await o.h._watch(); assert.equal(o.h.other, null);
  W.active = []; W.jobs[W.last].ok({ state: 'done' }); await c.p; o.h.dispose(); const count = W.calls.length; await sleep(WATCH_MS + 60); assert.equal(W.calls.length, count);
  // of another layout: a Problem, as before
  const V = world({ active: [{ job: '9', lane: 'run', state: 'queued', engine: 'o', method: 'run', about: { layout: 'o', step: 'z' } }] }); V.answers['o.steps'] = function () { return [{ id: 'z', name: 'Last' }]; };
  const q = await open(V); assert.deepEqual([q.L.problems({})[0].severity, q.L.problems({})[0].line, q.notices[0], 'running' in q.h.initial()], ['refuse', 'Other, Last', 'A run is in progress: Other, Last', false]);
  V.active = []; V.jobs['9'].ok({ state: 'done' }); await sleep(20); assert.deepEqual([q.L.problems({}).length, q.notices.at(-1)], [0, null]); q.h.dispose();
  return 'seen within ' + WATCH_MS + ' ms; a missed one read; its own left alone';
});
await check('a layout sees an action that it did not start', async function () {
  const fill = { actions: { fill: { engine: 't', method: 'fill', step: 'a', args: function () { return {}; } } } }, W = world({ active: [{ job: '3', lane: 'run', state: 'running', engine: 't', method: 'fill', about: { layout: 't', subject: 'b/r1', step: null }, progress: null }] }), o = await open(W, fill), H = o.h.data.host;
  assert.deepEqual([H.running, H.actions.fill.running, o.h.initial().running.step], [{ step: 'a', action: 'fill', subject: 'b/r1', own: false }, false, 'a']);
  W.active = []; W.jobs['3'].ok({ state: 'done' }); await sleep(20); assert.equal(H.running, null);
  const p = H.start('fill'); await tick(); assert.deepEqual(H.running, { step: 'a', action: 'fill', subject: 'b/r1', own: true }); W.jobs[W.last].ok({ state: 'done' }); await p; assert.equal(H.running, null); o.h.dispose();
  const V = world({ active: [{ job: '9', lane: 'run', state: 'running', engine: 'export', method: 'write', about: { layout: null } }] }), q = await open(V, fill); assert.equal(q.h.data.host.running, null); q.h.dispose();
  return 'by its id, after a reload as before; null for another layout\u2019s';
});
await check('H11, H12 the routes\u2019 lines; the user\u2019s own values', async function () {
  const W = world({ stored: { 't.top': null } }), o = await open(W); assert.deepEqual(Object.keys(o.h.routeLines), ['local', 'hpc']); assert.match(o.h.routeLines.hpc, /never connects to the cluster/);
  assert.deepEqual(o.h.stored, { 't.top': null }); let p = o.h.setParam('level', 0.5); await o.h._flush(); await p; assert.ok('t.level' in o.h.stored);       // equal to the default, and the user's own
  p = o.h.setParam('level', 95); p.catch(function () {}); await o.h._flush(); assert.equal(o.h.stored['t.level'], 0.5);
  W.answers['config.reset'] = function () { throw refusal('Configuration', 'top: does not fit', 't.top'); }; await assert.rejects(o.h.reset(['top']), { line: 'top: does not fit', id: 'top' }); assert.ok('t.top' in o.h.stored);
  W.answers['config.reset'] = function (a) { delete W.stored[a.key]; return W.answers['config.values'](); }; await o.h.reset(['level']); assert.deepEqual(o.h.stored, { 't.top': null }); o.h.dispose();
  return 'kept current by a change, a refusal, a reset';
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
// ---------------------------------------------------------------- block 96b
const REST = LIVE_AFTER_MS + 120;       // a look, the pause, an answer
await check('H-a a record among the data, through the cache', async function () {
  const W = world(), ref = function (n) { return { __array_ref__: true, name: n, dtype: '<f8', shape: [2], bytes: 16, digest: 'dz' }; };
  let read = 0; W.api.array = async function (r, of) { read++; assert.deepEqual(of, { layout: 'u', subject: 'b/r1', step: 'z' }); return Float64Array.of(3, 4); };
  W.answers['u.read'] = function () { return rec('z', {}, { digest: 'dz', arrays: { x: ref('x'), y: ref('y') } }); }; W.answers['t.meta'] = function () { return 7; };
  const seen = [], A = { extra: [['t', 'meta', {}], { record: ['u', 'z'], arrays: ['x'] }, { record: ['u', 'z'], subject: function () { return null; } }, ['t', 'meta', function () { return null; }]],
    data: function (p, extra) { seen.push(extra); return { z: extra[1] }; } };
  W.store = newStore(W.api); await open(W, A); await open(W, A);
  assert.deepEqual([seen[0][0], Array.from(seen[0][1].arrays.x), Object.keys(seen[0][1].waiting), seen[0][2], seen[0][3]], [7, [3, 4], ['y'], null, null]);
  assert.deepEqual([read, named(W, 'u.read'), named(W, 't.meta').length], [1, [{ subject: 'b/r1', step: 'z' }, { subject: 'b/r1', step: 'z' }], 2]);
  W.answers['u.read'] = function () { return null; }; const o = await open(W, A); assert.equal(o.h.data.z, null);
  return 'only the arrays named; asked for once; null without a record or a subject';
});
await check('H-b live data: asked again after a rest, the outdated answer dropped', async function () {
  const W = world({ S: { time: { a: 0, b: 1 } } }), hold = {}; let n = 0;
  W.answers['t.over'] = function (a) { return { b: a.b, n: ++n }; };
  const o = await open(W, { live: { over: { engine: 't', method: 'over', args: function (c) { return c.S.time.b > 8 ? null : { b: c.S.time.b }; }, on: function (c) { return c.values['t.level']; } },
    held: { engine: 't', method: 'over', panels: ['q'], args: function () { return { b: 'q' }; } } } }), D = o.h.data;
  assert.deepEqual([D.over, D.host.live.over.args], [null, null]);
  await sleep(REST); assert.deepEqual([D.over, D.host.live.over], [{ b: 1, n: 1 }, { args: { b: 1 }, waiting: false, frac: 0, note: '', problem: null }]);
  for (const b of [2, 3, 4]) { W.S = { time: { b: b } }; o.h.changed('time', {}); await sleep(80); }                     // a drag: one question
  assert.deepEqual([D.over.b, D.host.live.over.waiting, D.host.live.over.args], [1, true, { b: 1 }]);
  await sleep(REST); assert.deepEqual([D.over, named(W, 't.over').length], [{ b: 4, n: 2 }, 2]);
  for (let i = 0; i < 5; i++) o.h.state('a', 'b/r1');                                                                          // drawings ask nothing
  await sleep(REST); assert.equal(named(W, 't.over').length, 2);
  // the answer to the older question comes last
  W.wait['t.over'] = hold.a = deferred(); W.S = { time: { b: 5 } }; o.h.state('a'); await sleep(REST);
  delete W.wait['t.over']; W.S = { time: { b: 6 } }; o.h.state('a'); await sleep(REST); assert.equal(D.over.b, 6);
  hold.a.ok(); await tick(); assert.equal(D.over.b, 6);
  o.h.setParam('level', 0.9).catch(function () {}); await sleep(SEND_AFTER_MS + REST + 60);                                    // the same arguments, another configuration
  assert.deepEqual([D.over.b, named(W, 't.over').at(-1), named(W, 't.over').length], [6, { b: 6 }, 5]);
  W.S = { time: { b: 9 } }; o.h.state('a'); await sleep(REST); assert.deepEqual([D.over, D.host.live.over.args], [null, null]);  // nothing to ask
  assert.ok(!named(W, 't.over').some(function (a) { return a.b === 'q'; }));
  o.h.changed('view', { arr: 'one', slots: { s1: 'q' } }); await sleep(REST); assert.equal(D.held.b, 'q');                      // its panel came
  o.h.changed('subj', 'b/r2'); assert.equal(D.held, null); await sleep(REST + 40); assert.equal(D.held.b, 'q'); o.h.dispose();
  return 'one question for a drag; by the arguments, by what else it depends on, by its panel';
});
await check('H-b a job of the lane "show"; Processing busy; a refusal', async function () {
  const W = world({ S: { b: 1 } }), o = await open(W, { live: { v: { engine: 't', method: 'view', job: true, args: function (c) { return { b: c.S.b }; } } } }), D = o.h.data, L = function () { return D.host.live.v; };
  await sleep(REST); let job = W.last; assert.deepEqual(named(W, 'start t.view'), [{ b: 1 }]);
  W.jobs[job].on({ state: 'running', progress: { stage: 'envelope', stage_index: 1, n_stages: 1, done: 1, total: 4, remaining_s: null } });
  assert.deepEqual([L().waiting, L().frac, L().note], [true, 0.25, 'envelope: 1 of 4']);
  W.jobs[job].ok({ state: 'done', result: { is: 1 } }); await tick(); assert.deepEqual([D.v, L().args, L().waiting], [{ is: 1 }, { b: 1 }, false]);
  W.S = { b: 2 }; o.h.state('a'); await sleep(REST); job = W.last; W.S = { b: 3 }; o.h.state('a'); await sleep(REST);              // passed over while it waits: cancelled
  assert.deepEqual(named(W, 'cancel'), [job]); W.jobs[job].ok({ state: 'done', result: { is: 2 } }); await tick(); assert.deepEqual(D.v, { is: 1 });
  W.jobs[W.last].ok({ state: 'done', result: { is: 3 } }); await tick(); assert.deepEqual(D.v, { is: 3 });
  W.active = [{ job: '50', lane: 'run', state: 'running', engine: 't', method: 'run', about: { layout: 't', step: 'a' } }];
  W.refuse = refusal('A run is in progress', 'The layout, First', null, 409, { busy: true }); W.S = { b: 4 }; o.h.state('a'); await sleep(REST);
  assert.deepEqual([D.v, L().args, L().problem.name, L().waiting], [{ is: 3 }, { b: 3 }, 'A run is in progress', false]);          // the last picture, and why
  const asked = named(W, 'start t.view').length; await sleep(REST); assert.equal(named(W, 'start t.view').length, asked);
  delete W.refuse; W.active = []; W.jobs['50'].ok({ state: 'done' }); await sleep(REST + 40);                                       // asked again when it has ended
  assert.deepEqual(named(W, 'start t.view').at(-1), { b: 4 }); W.jobs[W.last].ok({ state: 'done', result: { is: 4 } }); await tick(); assert.deepEqual([D.v, L().problem], [{ is: 4 }, null]);
  W.S = { b: 5 }; o.h.state('a'); await sleep(REST); W.jobs[W.last].ok({ state: 'failed', error: 'x', problem: { name: 'Raw view', line: 'no such stage', what: 'w', key: null } }); await tick();
  assert.deepEqual([D.v, L().args, L().problem.line], [null, null, 'no such stage']); assert.deepEqual(o.h.errors, []);
  const count = W.calls.length; o.h.dispose(); await sleep(REST); assert.equal(W.calls.length, count);
  return 'its progress; one passed over cancelled; busy keeps the last answer, another refusal does not';
});
await check('H-b behind a view: "busy" that is no run is waited for', async function () {
  const W = world({ S: { b: 1 }, problems: [] }), busy = function () { throw refusal('A run is in progress', 'Processing, view', null, 409, { busy: true }); }; let held = true;
  W.active = [{ job: '8', lane: 'show', state: 'running', engine: 't', method: 'view' }];
  W.answers['t.meta'] = W.answers['t.comp'] = function () { return held ? busy() : { ok: 1 }; }; W.answers['t.problems'] = function () { return held ? busy() : [{ severity: 'refuse', name: 'New', line: 'l', what: 'w', key: null }]; };
  const o = await open(W, { extra: [['t', 'meta', {}]], data: function (p, e) { return { meta: e[0] }; }, live: { c: { engine: 't', method: 'comp', args: function () { return {}; } } } }), D = o.h.data;
  await o.h._readData(); await o.h._refresh(); await sleep(REST);
  assert.deepEqual([D.meta, D.c, D.host.live.c.waiting, D.host.live.c.problem, o.L.problems({}).length], [null, null, true, null, 0]);
  held = false; W.active = []; await sleep(2 * BUSY_AGAIN_MS + 60);
  assert.deepEqual([D.meta, D.c, D.host.live.c.waiting, o.L.problems({})[0].name], [{ ok: 1 }, { ok: 1 }, false, 'New']); o.h.dispose();
  return 'never told as a run; the problems, the data and what is live come when the view is read';
});
await check('a live answer in the layout\u2019s form', async function () {
  const W = world({ S: { b: 1 } }); let bad = false; W.answers['t.over'] = function (a) { return a.b === 2 ? null : { raw: a.b }; };
  const o = await open(W, { live: { v: { engine: 't', method: 'over', args: function (c) { return { b: c.S.b }; }, form: function (v, q) { if (bad) throw new Error('no such field'); return { of: q.b, is: v.raw }; } } } }), D = o.h.data;
  await sleep(REST); assert.deepEqual(D.v, { of: 1, is: 1 }); W.S = { b: 2 }; o.h.state('a'); await sleep(REST); assert.equal(D.v, null);
  bad = true; W.S = { b: 3 }; o.h.state('a'); await sleep(REST); assert.deepEqual([D.v, D.host.live.v.problem.line, o.h.errors.length], [null, 'no such field', 1]); o.h.dispose();
  return 'not asked for null; an error of its own is told';
});
await check('H-b a size is the one a panel was drawn at', async function () {
  const W = world({ S: {} }); W.answers['t.over'] = function (a) { return a; };
  const layout = layoutOf(), had = []; layout.panels[0].draw = function (ctx, box, S) { had.push([box.w, S]); return [1]; };
  const h = await createKitHost({ api: W.api, layout: 't', store: newStore(W.api), names: {}, adapt: Object.assign({}, ADAPT, { live: { over: { engine: 't', method: 'over', args: function (c) { const z = c.size('p'); return z && { w: z.w }; } } } }) });
  const L = h.layout(layout, { patch: function () {}, state: function () { return { params: {} }; } });
  await sleep(REST); assert.equal(named(W, 't.over').length, 0);
  assert.deepEqual(L.panels[0].draw(null, { x: 0, y: 0, w: 700, h: 90 }, 's'), [1]); assert.deepEqual(had, [[700, 's']]);
  await sleep(REST); assert.deepEqual(h.data.over, { w: 700 }); h.dispose();
  return 'asked once it is known';
});
await check('H-c live data before a picture; H-g its arrays; H-i a node', async function () {
  const W = world(), R = function (n) { return { __array_ref__: true, name: n, dtype: '<f8', shape: [1], bytes: 8, digest: 'da' }; }, got = [];
  W.records.a = rec('a', {}, { arrays: { x: R('x'), big: R('big') } }); W.records.b = rec('b', {}); W.api.array = async function (r) { got.push(r.name); return Float64Array.of(1); };
  W.answers['t.over'] = function (a) { return a; };
  const adapt = Object.assign({}, ADAPT, { arrays: { a: function (p) { return p.indexOf('p') >= 0 ? ['x'] : []; } }, subject: function (c) { const node = c.subj.indexOf('node:') === 0; return c.step === null ? { subject: null, node: node ? c.subj : null } : (c.step === 'b') === node ? { subject: c.subj, node: null } : null; },
    live: { over: { engine: 't', method: 'over', panels: ['p'], args: function (c) { return { w: c.size('p').w, b: c.S.time.b }; } }, bad: { engine: 't', method: 'none', panels: ['q'], args: function () { return {}; } } } });
  const make = async function (subject, panels) { const h = await createStillHost({ api: W.api, layout: 't', adapt: adapt, store: newStore(W.api), names: {}, subject: subject, steps: ['a', 'b'], digests: {}, panels: panels });
    h.layout(layoutOf(), { patch: function () { throw new Error('drawn'); }, state: function () { return { params: {}, time: { b: 60 } }; } }); return h; };
  let h = await make('b/r1', ['p']); assert.deepEqual([got, h.lacking, Object.keys(h.drawnFrom), h.data.over], [['x'], [], ['t:a'], null]);
  await h.settle('p'); assert.deepEqual(h.data.over, { w: PICTURE.w, b: 60 }); await h.settle('p'); assert.equal(named(W, 't.over').length, 1);
  W.answers['t.none'] = function () { throw refusal('Raw view', 'not this one'); }; await assert.rejects(h.settle('q'), { line: 'not this one' });
  got.length = 0; await make('b/r1', ['q']); assert.deepEqual(got, []);
  W.calls.length = 0; h = await make('node:well:b/r1', ['q']);
  assert.deepEqual([named(W, 't.read'), Object.keys(h.drawnFrom), Object.keys(h.initial().results)], [[{ subject: 'node:well:b/r1', step: 'b' }], ['t:b'], ['node:well:b/r1']]);
  assert.equal(named(W, 'config.params')[0].node, 'node:well:b/r1');
  delete W.records.b; h = await make('node:well:b/r1', ['q']); assert.deepEqual(h.lacking, [{ step: 'b', name: 'Second' }]);
  return 'awaited once; a refusal stops the picture; a recording\u2019s steps not read for a node';
});
await check('H-d a second choice beside the recording', async function () {
  const W = world({ states: { a: 'done', b: 'done' } }), by = {}; W.store = newStore(W.api);
  W.answers['t.first'] = function (a) { if (a.level === 'gone') throw refusal('Node', 'no such level'); return a.level ? ['n1', 'n2'] : 'n0'; };
  W.answers['t.read'] = function (a) { return a.subject === 'n2' && a.step === 'b' ? null : rec(a.step, {}, { digest: a.subject, summary: a.subject }); };
  const A = { choice: { first: [['t', 'first', function (c) { return { subj: c.subj }; }], ['t', 'first', function (c) { return c.kept ? { level: c.kept.level } : null; }]], pick: function (c) { return c.kept || { node: c.answers[0] }; } },
    subject: function (c) { return c.step === 'b' ? { subject: c.choice.node, node: c.choice.node } : { subject: c.subj, node: c.step ? null : c.choice.node }; }, result: function (s, r, a, R, c) { return [r.summary, c.choice.node]; } };
  const o = await open(W, A), D = o.h.data, res = function (s) { return o.patches.filter(function (p) { return p.results && s in p.results['b/r1']; }).map(function (p) { return p.results['b/r1'][s]; }); };
  await sleep(20); const first = W.calls.map(function (c) { return c[0]; });
  assert.ok(first.lastIndexOf('t.first') < first.indexOf('config.params')); assert.deepEqual([named(W, 't.first'), D.host.choice, D.host.answers], [[{ subj: 'b/r1' }], { node: 'n0' }, ['n0', null]]);
  assert.deepEqual([res('a'), res('b'), named(W, 'config.params')[0].node], [[['b/r1', 'n0']], [['n0', 'n0']], 'n0']);
  W.calls.length = 0; o.patches.length = 0; await D.host.choose({ node: 'n1', level: 'l' });
  assert.deepEqual([D.host.answers, res('b'), res('a'), o.h.state('b').state], [['n0', ['n1', 'n2']], [null, ['n1', 'n1']], [], 'done']);          // the recording's step stands
  assert.deepEqual([named(W, 't.states').map(function (a) { return a.subject; }), named(W, 't.read')], [['b/r1', 'n1'], [{ subject: 'n1', step: 'b' }]]);
  o.patches.length = 0; await D.host.choose({ node: 'n2', level: 'l' }); assert.deepEqual(res('b'), [null]);
  await D.host.choose({ node: 'x', level: 'gone' }); assert.deepEqual([D.host.refused.line, D.host.choice.node], ['no such level', 'n2']);
  // not under a run of this page: its result would be another node's
  const c = o.run('b'); await tick(); await D.host.choose({ node: 'n1', level: 'l' }); assert.deepEqual([D.host.refused.name, D.host.choice.node], ['A run is in progress', 'n2']);
  W.jobs[W.last].ok({ state: 'failed', error: 'x', problem: { name: 'N', line: 'l', what: 'w', key: null } }); await c.p.catch(function () {}); await tick();
  // a run started while the choice changes is the new one's
  const p = D.host.choose({ node: 'n1', level: 'l' }), q = o.run('b'); await p; await tick(); assert.equal(named(W, 'start t.run').at(-1).subject, 'n1'); W.jobs[W.last].ok({ state: 'done' }); assert.deepEqual(await q.p, ['n1', 'n1']);
  // kept by recording, for the next page; one that is gone is let go
  o.h.changed('subj', 'b/r2'); await sleep(30); assert.deepEqual(D.host.choice, { node: 'n0' }); o.h.changed('subj', 'b/r1'); await sleep(30); assert.equal(D.host.choice.node, 'n1'); o.h.dispose();
  assert.equal((await open(W, A)).h.data.host.choice.node, 'n1');
  W.store.choice.t['b/r1'] = { node: 'x', level: 'gone' }; assert.deepEqual((await open(W, A)).h.data.host.choice, { node: 'n0' });
  return 'asked before subject(); only the node\u2019s steps read again; refused under a run';
});
await check('G4c an answer that is a set: what stands for it, its parts read on demand, its state, problems and words', async function () {
  const W = world({ states: { a: 'done', b: 'done' } }), part = function (n) { return { name: n, record: { digest: 'd' + n, params: { 't.level': 0.9 }, route: 'hpc', timing: { finished_utc: '2026-12-31T10:00:0' + n.slice(1) + 'Z' } } }; };
  W.answers['t.first'] = function (a) { return a.names.map(function (n) { return { spec: n }; }); };
  W.answers['t.states'] = function (a) { return a.subject === 'b/r1' ? { a: { state: 'done', reasons: [] } } : { b: { state: 'not_run', reasons: [], done: 1, line: '1 of 2' } }; };
  W.answers['t.read'] = function (a) { return a.step === 'a' ? rec('a', {}) : a.subject === 'set n1,n2' ? { nodes: [part('n1'), part('n2')], say: [{ name: 'Some', line: 'l', what: 'w', key: null, severity: 'report' }] } : rec('b', {}, { digest: 'd' + a.subject, summary: a.subject }); };
  const A = { choice: { first: [['t', 'first', function (c) { return { names: c.kept ? c.kept.names : ['n1'] }; }]], keep: function (v, host) { return { names: v, was: host.level }; }, pick: function (c) { return c.answers[0].map(function (n) { return n.spec; }); }, tell: function (c) { return { level: 'l' + c.choice.length }; } },
    subject: function (c) { const s = c.step === 'b' ? c.choice.length ? 'set ' + c.choice.join() : 'none of ' + c.tells.level : c.subj; return { subject: s, node: null }; },
    result: function (s, r, a, R, c) { return s === 'a' ? r.summary : { get two() { const q = c.record('n2', 'b', 'dn2'); return q && q.summary; }, get more() { return c.call('piece', { of: 'x' }, 'd'); } }; },
    about: function (s, r) { return r.nodes ? r.nodes[1].record : null; }, shown: function (s, r) { return r.nodes ? { nodes: { v: ['n1', 'n2'] } } : null; }, told: function (s, r) { return r.say || []; },
    state: function (s, a) { return a.done ? Object.assign({}, a, { state: 'stale', reasons: [a.line] }) : a; }, note: function (p, plain) { return p.detail ? p.detail.node + ': ' + plain : null; } };
  const kept = {}; globalThis.sessionStorage = { getItem: function (k) { return k in kept ? kept[k] : null; }, setItem: function (k, v) { kept[k] = v; } };
  W.store = newStore(W.api, '/x/p'); let o = await open(W, A), D = o.h.data.host; assert.deepEqual([D.choice, D.level], [['n1'], 'l1']);
  o.patches.length = 0; W.calls.length = 0; await D.choose(['n1', 'n2']); assert.deepEqual([D.choice, D.level, W.store.choice.t['b/r1']], [['n1', 'n2'], 'l2', { names: ['n1', 'n2'], was: 'l1' }]);
  // not done, but one part is: read and shown, out of date with the engine's line; the newest part stands for its parameters, place and end
  assert.deepEqual([o.h.state('b').state, o.h.state('b').reasons], ['stale', ['1 of 2']]); const p = o.patches.filter(function (q) { return q.results && q.results['b/r1'].b; })[0], R = p.results['b/r1'].b, w = p.ran['b/r1'].b;
  assert.deepEqual([w.params, w.route, w.at, w.shown], [{ level: 0.9 }, 'hpc', Date.parse('2026-12-31T10:00:02Z'), { nodes: { v: ['n1', 'n2'] } }]);
  assert.deepEqual(o.L.problems({}).map(function (q) { return [q.name, q.severity]; }), [['Some', 'advice']]);
  // a part: asked for once, when it is wanted; the page is drawn again when it is there
  const reads = function () { return named(W, 't.read').filter(function (a) { return a.subject === 'n2'; }).length; }; assert.equal(reads(), 0); o.patches.length = 0; assert.equal(R.two, null); assert.equal(R.two, null); await tick(); assert.deepEqual([R.two, reads(), o.patches.length], ['n2', 1, 1]);
  W.answers['t.piece'] = function (a) { return a.of + '!'; }; assert.equal(R.more, null); assert.equal(R.more, null); await tick(); assert.deepEqual([R.more, named(W, 't.piece').length], ['x!', 1]);
  // the run's words; one that fails leaves what was finished: read again
  const c = o.run('b'); await tick(); W.jobs[W.last].on({ state: 'running', progress: { stage: 'cut', detail: { node: 'S2' } } }); assert.equal(c.prog[0][1], 'S2: cut'); W.calls.length = 0; W.jobs[W.last].ok({ state: 'failed', error: 'x', problem: { name: 'N', line: 'l', what: 'w', key: null } }); await c.p.catch(function () {}); await tick(); assert.equal(named(W, 't.read').filter(function (a) { return a.subject === 'set n1,n2'; }).length, 1);
  // none chosen; the tab loaded again, and another project's
  await D.choose([]); assert.ok(named(W, 't.states').some(function (a) { return a.subject === 'none of l0'; })); await D.choose(['n1', 'n2']); o.h.dispose();
  W.store = newStore(W.api, '/x/p'); o = await open(W, A); assert.deepEqual(o.h.data.host.choice, ['n1', 'n2']); o.h.dispose(); W.store = newStore(W.api, '/x/q'); o = await open(W, A); assert.deepEqual(o.h.data.host.choice, ['n1']); o.h.dispose(); delete globalThis.sessionStorage;
  return 'a list of two, none, one';
});
await check('H-e actions, and more arguments of a job', async function () {
  const W = world({ states: { a: 'not_run', b: 'not_run' }, S: { params: {} } }), asked = [];
  W.pick = async function (q) { asked.push(q.title); return W.folder; };
  const o = await open(W, { actions: { fill: { engine: 't', method: 'fill', step: 'a', args: function (c, g) { return { label: g.label, params: c.params() }; } }, load: { engine: 't', method: 'load', step: 'a', folder: { title: 'The samples', button: 'Load' }, args: function (c, g) { return { path: g.folder }; } },
      cost: { engine: 't', method: 'cost', args: function (c) { return { subject: c.subject }; }, on: function (c) { return c.values; } } },
    job: function (c, steps) { return steps.indexOf('a') >= 0 ? { heldout: { simulations: c.kept.bank } } : {}; } }), H = o.h.data.host;
  let p = H.start('fill', { label: 's' }); await tick(); const id = W.last;
  assert.deepEqual(named(W, 'start t.fill'), [{ label: 's', params: { 't.level': 0.5, 't.top': 0, 't.end': null, 't.quiet': 3 } }]);
  W.jobs[id].on({ state: 'running', progress: { stage: 'sample', stage_index: 1, n_stages: 1, done: 1, total: 2, remaining_s: null } });
  const run = function () { return o.patches.filter(function (q) { return q.running; }).at(-1).running; };
  assert.deepEqual([H.actions.fill.running, H.actions.fill.frac, H.actions.fill.note, o.L.problems({}).length, run().step, run().frac, run().note, o.h.state('a')], [true, 0.5, 'sample: 1 of 2', 0, 'a', 0.5, 'sample: 1 of 2', null]);
  await H.start('fill', {}); assert.equal(named(W, 'start t.fill').length, 1); run().cancel(); await tick(); assert.deepEqual([named(W, 'cancel'), H.actions.fill.line, o.h.cancelLine], [[id], 'it stops at its next unit of work', 'it stops at its next unit of work']);
  W.jobs[id].ok({ state: 'cancelled' }); await p; assert.deepEqual([H.actions.fill.running, H.actions.fill.problem, H.actions.fill.line, o.h.cancelLine, o.patches.at(-1)], [false, null, '', '', { jobEnded: true }]);
  p = H.start('fill', { label: 's' }); await tick(); W.states.a = 'done'; W.records.a = rec('a', {}); W.jobs[W.last].ok({ state: 'done', result: {} }); await p;
  assert.ok(o.patches.some(function (q) { return q.results && q.results['b/r1'].a; })); assert.equal(o.h.state('a').state, 'done');
  p = H.start('fill', { label: 's' }); await tick(); W.jobs[W.last].ok({ state: 'failed', error: 'x', problem: { name: 'No bank', line: 'l', what: 'w', key: null } }); await p; assert.equal(H.actions.fill.problem.name, 'No bank'); assert.equal(o.patches.at(-1).fail.a.name, 'No bank');
  W.folder = null; await H.start('load'); assert.deepEqual([asked, named(W, 'start t.load').length, H.actions.load.running], [['The samples'], 0, false]);
  W.folder = '/s'; p = H.start('load'); await tick(); assert.deepEqual(named(W, 'start t.load'), [{ path: '/s' }]); W.jobs[W.last].ok({ state: 'done' }); await p;
  // an answer that is no record: kept until what it depends on changes
  p = H.start('cost'); await tick(); W.jobs[W.last].ok({ state: 'done', result: { seconds: 9 } }); await p; await sleep(80); assert.deepEqual([H.actions.cost.value, H.actions.cost.args], [{ seconds: 9 }, { subject: 'b/r1' }]);
  o.h.setParam('level', 0.9).catch(function () {}); await sleep(SEND_AFTER_MS + 120); assert.equal(H.actions.cost.value, null);
  W.refuse = refusal('A run is in progress', 'x', null, 409, { busy: true }); await H.start('cost'); assert.equal(H.actions.cost.problem.name, 'A run is in progress'); delete W.refuse;
  W.answers['jobs.write'] = function () { return { folder: '/j', text: '', problems: [] }; }; W.kitParams = {}; H.keep('bank', 'sims');
  await o.h.writeJob(['a']); await o.h.writeJob(['b']); assert.deepEqual(named(W, 'jobs.write').map(function (a) { return a.heldout; }), [{ simulations: 'sims' }, undefined]); o.h.dispose();
  return 'its progress, its Cancel, its record; a folder asked first; heldout';
});
await check('a layout\u2019s fixes read the numbers of the engine\u2019s line', async function () {
  const W = world({ problems: [{ severity: 'refuse', name: 'Level', line: '2 of 9', what: 'w', key: 't.level', values: { made: 2 } }] }), o = await open(W), L = layoutOf();
  L.problems = function (S, found) { return found.map(function (q) { return { id: q.id, fixes: [{ label: 'Use ' + q.values.made, patch: { level: q.values.made } }] }; }); };
  o.h.layout(L, o.kit); assert.deepEqual(L.problems({})[0].fixes, [{ label: 'Use 2', patch: { level: 2 } }]);
  return 'without reading the line';
});
// ---- block G0: two views
await check('G0-1 the address', function () {
  const R = [['', null, null], ['#/', null, null], ['#/t', 't', null], ['#/t/', 't', null], ['#/t/settings', 't', 'settings'], ['#/t/results', 't', 'results'], ['#/t/Results', 't', null], ['#/t/other', 't', null], ['#/t/results/x', 't', 'results'], ['#settings', null, null]];
  R.forEach(function (q) { assert.deepEqual(readAddress(q[0]), { route: q[1], view: q[2] }, q[0]); });
  assert.deepEqual([addressOf(null, 'results'), addressOf('t', null), addressOf('t', 'results')], ['#/', '#/t', '#/t/results']);
  return R.length + ' addresses; an unknown third part is no view';
});
await check('G0-1, G0-7 the view: the address\u2019s at opening, told when it is switched, kept with the page\u2019s state', async function () {
  const W = world(), o = await open(W); assert.ok(!('phase' in o.h.initial())); const told = []; o.h.onView = function (v) { told.push(v); };
  const view = { arr: 'one', slots: {}, phase: 'results', opened: { 'b/r1|s': '12' } };
  o.h.changed('view', { arr: 'one', slots: {} }); o.h.changed('view', view); o.h.changed('view', Object.assign({}, view, { more: {} })); o.h.changed('view', Object.assign({}, view, { phase: 'settings' })); o.h.changed('view', view);
  assert.deepEqual(told, ['results', 'settings', 'results']);
  // the address changed by hand while the page stands: it turns, once
  W.S = { phase: 'settings' }; o.patches.length = 0; o.h.showView('settings'); o.h.showView('results'); assert.deepEqual(o.patches, [{ phase: 'results' }]);
  // left: the last view is kept, the address is no longer this page's
  o.h.dispose(); o.h.changed('view', Object.assign({}, view, { phase: 'settings', opened: {} })); assert.equal(told.length, 3); assert.deepEqual(o.h.store.view.t.opened, {});
  o.h.store.view.t = view; W.store = o.h.store; const p = await open(W); p.h.view = 'settings';
  assert.deepEqual([p.h.initial().phase, p.h.initial().view], ['settings', view]); p.h.dispose();
  return 'what `opened` holds is the kit\u2019s; the host stores it';
});
await check('G0b what was looked at outlives a reload of the tab, by project', async function () {
  const had = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage'), kept = {}; Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, value: { getItem: function (k) { return k in kept ? kept[k] : null; }, setItem: function (k, v) { kept[k] = v; } } });
  try {
    const W = world(); W.store = newStore(W.api, '/x/p'); assert.deepEqual(W.store.view, {}); const o = await open(W); assert.ok(!('view' in o.h.initial()));
    o.h.changed('view', { arr: 'one', slots: {}, phase: 'results', opened: { 'b/r1|s': 12 } }); o.h.dispose();
    W.store = newStore(W.api, '/x/p'); const p = await open(W); assert.deepEqual(p.h.initial().view, { opened: { 'b/r1|s': 12 } }); p.h.changed('view', { opened: {} }); p.h.dispose();
    assert.deepEqual([newStore(W.api, '/x/p').view, newStore(W.api, '/x/other').view, newStore(W.api).view], [{ t: { opened: {} } }, {}, {}]);
  } finally { if (had) Object.defineProperty(globalThis, 'sessionStorage', had); else delete globalThis.sessionStorage; }
  return 'the arrangement does not; another project has its own';
});
await check('G0-2 the states are known before the kit asks', async function () {
  const W = world({ states: { a: 'stale', b: 'not_run' } }); W.records.a = rec('a', {});
  const h = await createKitHost({ api: W.api, layout: 't', adapt: ADAPT, store: newStore(W.api), names: {} });
  assert.deepEqual([h.state('a', 'b/r1'), h.state('b').state], [{ state: 'stale', reasons: [] }, 'not_run']); h.dispose();
  return 'createKitHost ends with them';
});
await check('G0-4 computed with: the record\u2019s values, place and end, whoever ran it', async function () {
  const end = '2026-12-30T10:00:07Z', later = '2026-12-30T10:00:09Z', W = world({ states: { a: 'done', b: 'done' } });
  W.records.a = rec('a', { 't.level': 0.9 }, { route: 'hpc', timing: { finished_utc: end } }); W.records.b = rec('b', {});
  const o = await open(W), ran = function (s) { return o.patches.filter(function (p) { return p.ran && p.ran['b/r1'][s]; }).at(-1).ran['b/r1'][s]; };
  assert.deepEqual([ran('a'), ran('b')], [{ params: { level: 0.9 }, route: 'hpc', at: Date.parse(end) }, { params: {}, route: 'local' }]);
  const c = o.run('a'); await tick(); W.records.a = rec('a', { 't.level': 0.5 }, { timing: { finished_utc: later } }); o.patches.length = 0; W.jobs[W.last].ok({ state: 'done' });
  await c.p; assert.ok(!o.patches.some(function (p) { return p.ran; })); await tick();
  assert.deepEqual(ran('a'), { params: { level: 0.5 }, route: 'local', at: Date.parse(later) }); o.h.dispose();
  return 'after a run of the page\u2019s own too, once the kit has its result; a record without a time gives none';
});
// a list kept for each recording: the server's own forms (server_project.ConfigEngine, block E1)
const LIST = 't.out_by_recording';
function listed(over) {
  const W = world(over), rows = W.rows, A = W.answers, held = function () { return W.stored[LIST] || {}; };
  W.rows = function (T) { return rows(T).concat([row('out', 't.out', { kind: 'ids', default: [], range: null, step: null }), row('out_here', LIST, { kind: 'ids', default: [], range: null, step: null })]); };
  const values = function (a) { const o = {}; W.rows(W.T).forEach(function (r) { o[r.key] = r.key === LIST ? (held()[a.subject] || []).slice() : r.key in W.stored ? W.stored[r.key] : r.default; }); return o; };
  A['config.params'] = function (a) { return W.rows(a.subject ? W.T : null); }; A['config.values'] = values;
  A['config.set_value'] = function (a) { if (a.key === LIST) { if (a.value.indexOf(99) >= 0) throw refusal('Configuration', '99 is no electrode', LIST); const m = Object.assign({}, held()); delete m[a.subject]; if (a.value.length) m[a.subject] = a.value; W.stored[LIST] = m; } else W.stored[a.key] = a.value; return values(a); };
  A['config.reset'] = function (a) { const m = Object.assign({}, held()); delete m[a.subject]; if (a.key === LIST && Object.keys(m).length) W.stored[LIST] = m; else delete W.stored[a.key]; return values(a); };
  return W;
}
const OUT = { perRecording: { out: LIST } };
const withOut = function () { const L = layoutOf(); L.params.push({ id: 'out', name: 'Left out', kind: 'ids', key: 't.out' }); return L; };
await check('G0-5 a list kept for each recording', async function () {
  const W = listed({ T: 60 }); W.stored[LIST] = { 'b/r1': [3, 1], 'b/r2': [7] }; const o = await open(W, OUT); o.h.errors.length = 0; const L = o.h.layout(withOut(), o.kit), q = L.params.filter(function (r) { return r.id === 'out'; })[0];
  assert.deepEqual([q.key, q.default, o.h.initial().params.out, o.h.stored[LIST]], [LIST, [], [3, 1], [3, 1]]);
  assert.deepEqual([o.h.errors, o.h.unlisted], [[], ['t.quiet', 'out_project']]);      // the project's own list gives way: listed by its key
  // its own entry alone; the others stay
  let p = o.h.setParam('out', [1]); await o.h._flush(); await p; assert.deepEqual([W.stored[LIST], named(W, 'config.set_value').at(-1)], [{ 'b/r2': [7], 'b/r1': [1] }, { key: LIST, subject: 'b/r1', node: null, value: [1] }]);
  // a tool's refusal goes back to the kit, which puts the last value in again
  p = o.h.setParam('out', [1, 99]); p.catch(function () {}); await o.h._flush(); await assert.rejects(p, { line: '99 is no electrode', id: 'out' }); assert.deepEqual([o.h.stored[LIST], o.h.initial().params.out], [[1], [1]]);
  // a run and a job take the file's list, whatever the page shows on its way to another recording
  const c = o.run('a', { level: 0.5, top: 0, end: 60, 't.quiet': 3, out: [55] }); await tick(); assert.deepEqual(named(W, 'start t.run')[0].params[LIST], [1]); W.jobs[W.last].ok({ state: 'cancelled' }); await c.p.catch(function () {});
  // emptied: no entry, and nothing of the user's own
  p = o.h.setParam('out', []); await o.h._flush(); await p; assert.deepEqual([W.stored[LIST], LIST in o.h.stored, o.h.initial().params.out], [{ 'b/r2': [7] }, false, []]);
  await o.h.reset(['out']); assert.deepEqual(W.stored[LIST], { 'b/r2': [7] });
  // what the record holds reads under the frame's name
  W.states.a = 'done'; W.records.a = rec('a', { [LIST]: [4] }); await o.h._load('a'); assert.deepEqual(o.h._ran('a').params, { out: [4] });
  o.h.dispose(); return 'shown, written, reset, sent with a run and read back as this recording\u2019s';
});
await check('G0-5 another recording: its own list at once; a change belongs to the one it was made for', async function () {
  const W = listed({ T: 60 }); W.stored[LIST] = { 'b/r1': [3], 'b/r2': [7] }; const o = await open(W, OUT); o.h.layout(withOut(), o.kit); o.patches.length = 0;
  const p = o.h.setParam('out', [3, 4]), prep = W.api.start; let ready; W.api.start = async function (e, m, a) { if (m === 'prepare') { await new Promise(function (r) { ready = r; }); } return prep(e, m, a); };
  o.h.changed('subj', 'b/r2');                       // before the change was sent
  await p; assert.deepEqual(W.stored[LIST], { 'b/r2': [7], 'b/r1': [3, 4] });
  await assert.rejects(o.h.setParam('out', [3, 4, 5]), { name: 'Another recording', id: 'out' });
  await sleep(20); assert.ok(ready); assert.deepEqual(o.patches.filter(function (q) { return q.params; }).map(function (q) { return q.params.out; }), [[7]]);      // its file is still being hashed
  ready(); await o.h._turning; assert.deepEqual([o.h.initial().params.out, o.h.stored[LIST]], [[7], [7]]);
  const r = o.h.setParam('out', [8]); await o.h._flush(); await r; assert.deepEqual(W.stored[LIST], { 'b/r1': [3, 4], 'b/r2': [8] });
  // two switches: the first one's answer does not land on the second
  W.api.start = prep; const slow = deferred(), call = W.api.call; let n = 0; W.api.call = async function (e, m, a) { const v = await call(e, m, a); if (m === 'values' && a.subject === 'b/r1' && !n++) await slow.p; return v; };
  o.h.changed('subj', 'b/r1'); await sleep(10); o.h.changed('subj', 'b/r2'); await sleep(20); slow.ok(); await o.h._turning; await tick(); assert.deepEqual(o.h.values[LIST], [8]);
  o.h.dispose(); return 'sent under the old name; refused on the way; the last switch wins';
});
await check('G0-5 what the adapter names must be there; the frame\u2019s word for none is kept', async function () {
  const W = listed(), o = await open(W, { perRecording: { gone: LIST } }); assert.ok(o.h.errors.some(function (e) { return e === 'the layout has no parameter "gone" to keep for each recording'; })); o.h.dispose();
  const V = world(), q = await open(V), L = layoutOf(); L.params[1].options = [{ v: 0, label: 'No limit' }, { v: 5, label: '5' }]; q.h.layout(L, q.kit); assert.deepEqual(L.params[1].options, [{ v: 0, label: 'No limit' }]); q.h.dispose();
  return 'told as an error of the page';
});
await check('nothing is asked for a picture while the page shows Settings', async function () {
  const W = world({ S: { phase: 'settings' } }); W.answers['t.look'] = function () { return 1; }; const o = await open(W, { live: { look: { engine: 't', method: 'look', args: function () { return {}; }, panels: ['p'], after: 0 }, all: { engine: 't', method: 'look', args: function () { return { all: 1 }; }, after: 0 } } });
  o.h._compare(); await sleep(20); assert.deepEqual(named(W, 't.look'), [{ all: 1 }]); W.S = { phase: 'results' }; o.h._compare(); await sleep(20); assert.deepEqual(named(W, 't.look').at(-1), {}); o.h.dispose();
  return 'asked when Results is shown; what belongs to no panel, always';
});
await check('the console\u2019s errors against the refusals a driver names', function () {
  const m = function (t, u, y) { return { type: y || 'error', text: t, url: 'http://127.0.0.1:1' + u }; }, F = 'Failed to load resource: the server responded with a status of ';
  const list = [m(F + '400 (BAD REQUEST)', '/api/call/x/y'), m(F + '404 (NOT FOUND)', '/web/pages/z.dc.html'), m('Failed to load resource: net::ERR_FAILED', '/api/info?a=1'), m('[sbitool] t: wrong', '/web/host/kit_host.js'), m('Error', '', 'pageerror'), m('hello', '', 'info')];
  const got = unexpected(list, [{ status: 400, path: '/api/call/x/y' }, { status: 'net::ERR_FAILED', path: /info$/ }, { status: 409, path: '/api/jobs' }]);
  assert.deepEqual([got.errors.map(function (q) { return q.text.slice(-15); }), got.unused], [['404 (NOT FOUND)', '[sbitool] t: wrong'.slice(-15), 'Error'], ['409 /api/jobs']]);
  return 'the page\u2019s own are never expected';
});
console.error = real;
process.exit(failed ? 1 : 0);
