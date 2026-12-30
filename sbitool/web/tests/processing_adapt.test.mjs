/* processing_adapt.test.mjs -- the Processing page's adapter on a real server's records and answers, without a browser
 * (specs/SPEC.md block 98, T98c to T98f). Started by test_smoke_tool_page_processing.py, which writes the project and
 * compares the values.
 *
 * Run: node processing_adapt.test.mjs CONFIG.json    CONFIG {mode, port, token, page, kitCheck, subject, views, problems, out}
 *   mode "values"    opens the page's host on the server, reads every saved record through it and writes to `out` the values
 *                    that the layout is given (typed arrays as hex), the rows, the steps, the host's errors; then, for each
 *                    of `views` {time, stage, sel}, the voltage that the raster panel asked for and got
 *   mode "panels"    every panel in the four layers and their view options, as the project stands, and once more with each
 *                    array of the records away in turn
 *   mode "problems"  each of `problems` {name, set, fix, back}: set through the page, the engine's problem with the layout's
 *                    fixes, the fix taken
 *   mode "own"       what is left out of one recording (block G0, points 4 to 6): `subject` with every record, `other` with a list
 *                    of its own; the frame's tools press, the server writes and refuses, the stage runs again. The project's file is
 *                    read by the caller; `out` gets what the page showed at each point
 *   mode "cluster"   the job of `steps` written, its folder told to the caller, who runs it (`hold`/job, `hold`/job-done), its results loaded
 *   mode "record"    what the page holds after a whole run, for host_kit_check.mjs
 * One PASS or FAIL line per check. Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), K = createRequire(import.meta.url)(cfg.kitCheck);
globalThis.sessionStorage = { getItem: function () { return cfg.token; }, setItem: function () {} };
const real = globalThis.fetch;
globalThis.fetch = function (p, o) { return real('http://127.0.0.1:' + cfg.port + p, o); };
const api = await import('../api.js'), { createKitHost, newStore } = await import('../host/kit_host.js'), { readRecord } = await import('../host/records.js'), { adapterOf } = await import('../runtime.js');

let failed = 0;
async function check(name, f) {
  try { const m = await f(); console.log('PASS processing/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL processing/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 30).join(' | ')); }
}
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
async function until(f, what) { for (let i = 0; i < 1200; i++) { if (f()) return; await sleep(25); } throw new Error('timed out: ' + what); }
/** v with every typed array as [its class, the hex of its bytes]. */
function plain(v) {
  if (ArrayBuffer.isView(v)) return [v.constructor.name, Buffer.from(v.buffer, v.byteOffset, v.byteLength).toString('hex')];
  if (Array.isArray(v)) return v.map(plain);
  if (v !== null && typeof v === 'object') { const o = {}; Object.keys(v).forEach(function (k) { o[k] = plain(v[k]); }); return o; }
  return v;
}

const adapt = adapterOf(readFileSync(cfg.page, 'utf8')), store = newStore(api);
store.subj = cfg.subject;
const host = await createKitHost({ api: api, layout: 'processing', adapt: adapt, store: store, names: { processing: 'Processing' }, pick: async function (o) { return o.start; } });
const F = K.load(cfg.page, { host: host }), c = F.mk(cfg.mode === 'own' ? { phase: null } : {}), KEY = cfg.subject;
F.render(c);
await sleep(50);                                                       // the host reads the saved results after the page stands
const saved = Object.keys(host.states[KEY]).filter(function (s) { return host.states[KEY][s] && host.states[KEY][s].state !== 'not_run'; });
await until(function () { return saved.every(function (s) { return s in c._results(); }); }, 'the saved results');

const BAD = /NaN|undefined|Infinity/;
function recorder() {
  const log = [], t = { kitAxes: [] };
  const ctx = new Proxy(t, { get: function (o, k) { if (k in o) return o[k]; if (k === 'measureText') return function (s) { return { width: 6 * String(s).length }; }; if (k === 'createLinearGradient') return function () { return { addColorStop: function () {} }; };
    return function (...a) { log.push(k + '(' + a.join(',') + ')'); }; }, set: function (o, k, v) { o[k] = v; return true; } });
  return { ctx: ctx, log: log };
}
/** The values V in the place of the page's results: the kit reads its `_resLatest` first, which the host's patches set. */
function put(V) { const W = {}; W[KEY] = V; c._resLatest = W; c.setState({ results: W }); }
/** What the page shows of a panel: its picture's calls, and either the reason of an empty one or its words. */
function shown(p) {
  const r = recorder(), n = (c._cbErr || []).length, drawn = c._paint(r.ctx, p.id, { w: 520, h: 420 }, c._S(p.id)), q = c._pend(p.id), st = c._status(p.id);
  const info = c._infoParts(p.id)[0], words = JSON.stringify([c._legendOf(p.id), c._hits[p.id], info.tour === 'info-result' ? info.paras : null, st]);
  assert.equal((c._cbErr || []).length, n, p.id + ': ' + (c._cbErr || [])[n]);
  const at = BAD.exec(r.log.join() + words);
  assert.ok(!at, p.id + ': a missing value is drawn: ' + (at && at.input.slice(Math.max(0, at.index - 80), at.index + 40)));
  return { drawn: drawn && r.log.length > 10, none: q && q.none ? q.reason : null, wait: q && q.wait ? q.reason : null, status: st && st.kind, words: r.log.filter(function (l) { return l.indexOf('fillText(') === 0; }).map(function (l) { return l.slice(9).split(',')[0]; }), hits: (c._hits[p.id] || []).map(function (h) { return h.id; }), all: r.log.join('\n') + words };
}
const panels = function () { return c._L().panels; }, D = host.data;
const quietView = function () { return until(function () { const q = D.host.live.view; host._compare(); return !D.host.live.compliance.waiting && !q.waiting && (q.problem || q.args === null || c._pend('raster') === null || !c._pend('raster').wait); }, 'the voltage'); };
/** The raster as the page stands: the panel asks, the server answers. */
async function view(v) {
  c.kitSetView('raster', 'stage', v.stage); c.kitSelect((v.sel || []).map(function (e) { return 'e' + e; }), 'set'); c.kitSetTime(v.time[0], v.time[1]);
  const p = c._P('raster'); shown(p); const before = c._pend('raster');
  host._compare(); await quietView();
  const s = shown(p);
  return { waited: before && before.wait, args: D.host.live.view.args, value: plain(D.view), problem: D.host.live.view.problem, none: s.none, wait: s.wait, hits: s.hits, drawn: s.drawn, legend: c._legendOf('raster').map(function (g) { return g.name; }) };
}

if (cfg.mode === 'values') {
  const o = { errors: host.errors.slice(), steps: c._L().steps.map(function (s) { return { id: s.id, name: s.name, needs: s.needs }; }), rows: c._L().params.map(function (q) { return { id: q.id, key: q.key, name: q.name }; }), subjects: D.subjects, model: c._L().model };
  shown(c._P('raster')); host._compare(); await quietView();
  o.rec = plain(D.rec[KEY]); o.activity = D.activity[KEY] || null; o.meta = D.metaRows[KEY]; o.compliance = D.compliance; o.problems = host.L.problems(c._S()).map(function (q) { return [q.name, q.line, q.severity]; });
  o.results = plain(c._results()); o.state = {}; o.says = {};
  panels().forEach(function (p) { const q = shown(p), i = c._infoParts(p.id)[0]; o.state[p.id] = { drawn: q.drawn, none: q.none, wait: q.wait, status: q.status, hits: q.hits, words: q.words }; o.says[p.id] = i.tour === 'info-result' ? JSON.stringify(i.paras) : null; });
  o.views = []; for (const v of cfg.views || []) o.views.push(await view(v));
  writeFileSync(cfg.out, JSON.stringify(o));
  console.log('PASS processing/values: written');
}

if (cfg.mode === 'panels') {
  const out = {};
  const MORE = [{}, { raster: { view: 'raster', windows: 'shown' }, map: { mode: 'interp', stat: 'burstRate' }, stats: { dots: 'beyond' }, well: { stat: 'cv' } }, { raster: { as: 'map', stage: 'referenced' }, map: { mode: 'interp', smooth: 60, stat: 'cv' }, well: { stat: 'burstCount' } }, { map: { stat: 'meanIsi' }, well: { stat: 'meanIsi' } }];
  await check('every panel in the four layers', async function () {
    let n = 0;
    for (const more of MORE) for (const layer of ['guided', 'standard', 'expert', 'author']) { c.setState({ layer: layer, more: more }); F.render(c); host._compare(); await quietView(); panels().forEach(function (p) { const s = shown(p); if (more === MORE[0]) out[p.id] = [s.drawn, s.none || s.wait, s.status]; n++; }); }
    c.setState({ more: {} }); assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); assert.deepEqual(host.errors, []);
    return n + ' drawings';
  });
  await check('each array of the records away in turn', async function () {
    if (!saved.length) return 'no record';
    host._compare(); await quietView();
    let empty = 0, same = 0; const full = {}, recs = {}, namesOf = function (s) { const a = adapt.arrays[s]; return typeof a === 'function' ? a(['trace']) : a; }, keep = Object.assign({}, D.rec[KEY]);
    for (const s of saved) recs[s] = await readRecord({ api: api, cache: store.cache, engine: 'processing', layout: 'processing', subject: KEY, step: s, names: namesOf(s) });
    const lay = function (cut) { const V = {}; D.rec[KEY] = Object.assign({}, keep); saved.forEach(function (q) { V[q] = adapt.result(q, recs[q], cut(q), V, { data: D, subj: KEY }); }); put(V); };
    lay(function (q) { return recs[q].arrays; }); panels().forEach(function (p) { full[p.id] = shown(p); });
    for (const s of saved) for (const name of namesOf(s)) {
      if (!(name in recs[s].arrays) || /electrodes$/.test(name) || (s === 'det' && name === 'counts') || /^(status|rate_hz|window_start|sub_center|burst_counts|n|kde_[xy]_.*)$/.test(name) && s !== 'rates') continue;      // an inline array is never away without the record
      lay(function (q) { const a = Object.assign({}, recs[q].arrays); if (q === s) delete a[name]; return a; });
      panels().forEach(function (p) { const q = shown(p); if (q.none) { empty++; assert.ok(!q.drawn && q.none.length > 15); assert.equal(q.status, 'notrun', p.id + ' without ' + s + '.' + name); } else if (q.all === full[p.id].all) same++; else assert.ok(s === 'bursts' || s === 'win' || s === 'det', p.id + ' without ' + s + '.' + name + ' is drawn otherwise'); });
    }
    D.rec[KEY] = keep; assert.ok(empty >= (saved.length === 8 ? 6 : 1), String(empty)); return empty + ' empty with their reason, ' + same + ' unchanged';
  });
  await check('Detection without a regular grid', async function () {
    if (saved.indexOf('det') < 0) return 'no record';
    const rec = await readRecord({ api: api, cache: store.cache, engine: 'processing', layout: 'processing', subject: KEY, step: 'det', names: adapt.arrays.det }), V = {}, keep = D.rec[KEY];
    V.det = adapt.result('det', Object.assign({}, rec, { summary: Object.assign({}, rec.summary, { grid: null }) }), rec.arrays, V, { data: D, subj: KEY }); put(V); c.setState({ sel: [], more: { raster: { view: 'raster' } } });
    const q = shown(c._P('probe')), s = shown(c._P('raster')), all = D.rec[KEY].ids.map(function (e) { return 'e' + e; });
    assert.equal(q.none, 'The electrode positions form no regular grid.'); assert.deepEqual(s.hits, all); assert.ok(c._P('raster').selects); D.rec[KEY] = keep; assert.ok(!c._P('raster').selects); return 'the raster shows its ' + all.length + ' electrodes, to choose from';
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}

if (cfg.mode === 'problems') {
  const out = [], rowOf = host.rowIds();
  const now = function () { return host.L.problems(c._S()); };
  const change = async function (patch) { for (const id of Object.keys(patch)) c._setParam(id, patch[id]); await host._flush(); await host._refresh(); host._compare(); await until(function () { return !D.host.live.compliance.waiting; }, 'the compliance'); };
  for (const q of cfg.problems) await check('problem ' + q.name, async function () {
    const set = {}; Object.keys(q.set).forEach(function (k) { set[rowOf[k]] = q.set[k]; }); await change(set);
    const p = now().filter(function (x) { return x.name === q.name; })[0]; assert.ok(p, JSON.stringify(now()));
    out.push({ name: p.name, id: p.id, line: p.line, what: p.what, why: p.why, severity: p.severity, cause: p.cause, fixes: p.fixes.map(function (f) { return f.label; }), compliance: D.compliance, checks: c._L().panels.filter(function (x) { return x.id === 'checks'; }).map(function (x) { const s = shown(x); return [s.drawn, s.hits, s.status]; })[0] });
    const fix = p.fixes[0]; assert.ok(fix && fix.patch, JSON.stringify(p.fixes)); await change(fix.patch);
    assert.ok(!now().some(function (x) { return x.name === q.name; }), 'the fix did not remove it: ' + JSON.stringify(now()));
    const back = {}; Object.keys(q.back).forEach(function (k) { back[rowOf[k]] = q.back[k]; }); await change(back);
    return p.line + ' -> ' + fix.label;
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}
if (cfg.mode === 'own') {
  const o = {}, P = function () { return c._params().excluded_here; }, tool = function (p, id) { const a = c._actVals(c._P(p)).filter(function (t) { return t.tour === 'tool-' + p + '-' + id; })[0]; assert.ok(a && !a.dis, p + ' ' + id); a.run(); };
  const stored = function () { return api.call('config', 'stored', {}).then(function (v) { return v['processing.excluded_electrodes_by_recording'] || {}; }); }, st = function (u) { const r = {}; host.steps.forEach(function (q) { const a = host.state(q.id, u); r[q.id] = a && a.state; }); return r; };
  const settled = async function () { await host._flush(); await host._refresh(); F.render(c); }, rested = function () { return until(function () { return !c._running() && !host._turning && !Object.keys(host.runs).length; }, 'the page at rest'); };
  await check('the view at opening is the records\u2019', function () { assert.deepEqual([c._phase(), c._st().phase], ['results', undefined]); return 'every step has a record'; });
  await check('computed with, from the records', async function () { const w = c._ranWith(); o.ran = {}; saved.forEach(function (q) { o.ran[q] = { at: w[q].at, route: w[q].route, params: w[q].params }; }); o.opened = P().slice(); return saved.length + ' steps'; });
  await check('an electrode left out on the probe', async function () {
    c.kitSetPhase('results'); c.kitSelect(['e' + cfg.electrode], 'set'); F.render(c); tool('probe', 'exclude'); assert.deepEqual(P(), [cfg.electrode]);      // at once
    await settled(); o.file1 = await stored(); o.states1 = st(); const b = c._rbar(); assert.equal(b.kind, 'old'); o.bar = [b.text, b.list]; o.reasons = host.state('win').reasons; assert.deepEqual(Object.keys(b.back), ['excluded_here']);
    return b.text + ': ' + b.list[0];
  });
  await check('a value that the server refuses goes back, with its line', async function () {
    const before = P().slice(); c._mayset = { sets: ['excluded_here'] }; c._setParam('excluded_here', [cfg.electrode, -1]); c._mayset = null; assert.deepEqual(P(), [cfg.electrode, -1]); await settled(); await sleep(20);
    assert.deepEqual(P(), before); assert.deepEqual(await stored(), o.file1);
    let R = F.render(c); assert.ok(R.rendered.has('refused-bar') && R.rendered.has('bar-close') && !R.rendered.has('changed-bar')); o.line = R.v.barText;      // in Results, in the bar's place (the kit's item 33)
    c.renderVals().barGoTo(); R = F.render(c); assert.ok(!R.rendered.has('refused-bar') && R.rendered.has('changed-bar')); return o.line;
  });
  await check('the subregion under the pointer, run again', async function () {
    c._runStage('pre'); assert.ok(c._running(), c._stageWhy(c._stage('pre'), c._stagePlan(c._stage('pre')), c._problems())); o.ranSteps = c._running().steps; await rested(); await settled(); await sleep(50); o.states2 = st(); o.fail = c._st().runFail || {};
    const W = c._results().win; o.status = W.status; o.subs = W.subs.map(function (q) { return [q.center, q.members]; }); o.given = [W.dropped, W.dropAbsent]; assert.ok(!c._rbar() || c._rbar().stage === 'an');
    c.kitSetPhase('results'); c.kitSelect(W.subs[0].members.slice(0).map(function (e) { return 'e' + e; }), 'set'); F.render(c); tool('trace', 'exclude-region'); await settled(); o.file2 = await stored(); o.list2 = P().slice(); return 'the steps ' + o.ranSteps;
  });
  await check('a subregion discarded, run again, taken back', async function () {
    const D1 = function () { return c._params().dropped_here; }, file = async function () { return (await api.call('config', 'stored', {}))['processing.excluded_subregions_by_recording'] || {}; }, legend = function () { return c._legendOf('trace').filter(function (g) { return g.form === 'line'; }).map(function (g) { return [g.name, g.color]; }); };
    const again = async function () { c.kitSetPhase('settings'); c._runStage('pre'); assert.ok(c._running()); await rested(); await settled(); await sleep(50); c.kitSetPhase('results'); F.render(c); }, regions = function () { return c._L().probe.regions(c._S()).map(function (g) { return [g.members, g.note || null]; }); };
    c.kitSelect([], 'set'); c.kitSetPhase('settings'); c._setParam('excluded_here', o.file1[KEY]); await settled(); c.kitSetPhase('results');      // the partition of the last run
    const first = c._results().win.subs[0]; o.drop = { legend: legend(), regions: regions() }; c.kitSelect(first.members.map(function (e) { return 'e' + e; }), 'set'); F.render(c); tool('trace', 'drop-region'); assert.deepEqual(D1(), [first.center]); await settled();
    o.drop.file = await file(); o.drop.states = st(); o.drop.bar = c._rbar().text; await again();
    const W = c._results().win; o.drop.after = { subs: W.subs.map(function (q) { return [q.center, q.members]; }), n: W.traces.length, traces: plain(W.traces), dropped: W.dropped, legend: legend(), regions: regions(), hits: Array.from(new Set(shown(c._P('trace')).hits)).filter(function (h) { return /^r/.test(h); }) };
    c.kitSelect(first.members.map(function (e) { return 'e' + e; }), 'set'); F.render(c); tool('trace', 'take-back'); assert.deepEqual(D1(), []); await settled(); assert.deepEqual(await file(), {}); assert.equal(c._rbar().kind, 'old'); await again();
    o.at = c._ranWith().win.at; o.drop.back = { legend: legend(), subs: c._results().win.subs.map(function (q) { return [q.center, q.members]; }) }; c.kitSetPhase('settings'); c._setParam('excluded_here', o.list2); await settled(); return o.drop.after.legend[0][0] + ' is left';
  });
  await check('another recording has its own', async function () {
    c.setState({ subj: cfg.other }); await rested(); await settled(); o.other = { list: P().slice(), states: st(cfg.other), own: host.stored['processing.excluded_electrodes_by_recording'] };
    c.kitSetPhase('results'); tool('probe', 'unexclude'); await settled(); o.file3 = await stored(); o.other.after = [P().slice(), c._stored(c._par('excluded_here'))];
    c.setState({ subj: KEY }); await rested(); await settled(); o.back = P().slice(); return JSON.stringify(o.file3);
  });
  await check('reset', async function () { c.kitSetPhase('settings'); c._resetParams(['excluded_here']); await until(function () { return !('processing.excluded_electrodes_by_recording' in host.stored); }, 'the reset'); await settled(); o.file4 = await stored(); assert.deepEqual(P(), []); assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); return 'its list is empty'; });
  writeFileSync(cfg.out, JSON.stringify(o));
}

if (cfg.mode === 'cluster') await check('a stage for the cluster', async function () {
  const job = await host.writeJob(cfg.steps); writeFileSync(cfg.hold + '/job', job.folder); await until(function () { return existsSync(cfg.hold + '/job-done'); }, 'the job run');
  const got = await host.loadResults(cfg.steps); await sleep(20); const w = c._ranWith(), o = { job: job, line: got.line, states: {}, ran: {}, has: Object.keys(c._results()) }; host.steps.forEach(function (q) { o.states[q.id] = host.state(q.id).state; o.ran[q.id] = w[q.id] ? [w[q.id].route, w[q.id].at] : null; });
  c.kitSetPhase('settings'); o.stage = c._stageState(c._stage('an')).t; o.withs = c.renderVals().withStages.map(function (x) { return x.text; }); writeFileSync(cfg.out, JSON.stringify(o)); return job.id;
});

if (cfg.mode === 'record') {
  shown(c._P('raster')); host._compare(); await quietView();
  const flat = function (v) { return JSON.parse(JSON.stringify(v, function (k, x) { return ArrayBuffer.isView(x) ? Array.from(x) : x; })); }, KEEP = ['kind', 'range', 'step', 'stepOnly', 'default', 'unit', 'none_at', 'fixed', 'options', 'key'];
  writeFileSync(cfg.out, JSON.stringify(flat({ subject: KEY, data: { subjects: D.subjects, rec: D.rec, activity: D.activity, metaRows: D.metaRows, view: D.view, compliance: D.compliance }, project: host.project, results: c._results(),
    params: c._L().params.map(function (q) { const r = { id: q.id }; KEEP.forEach(function (k) { if (q[k] !== undefined) r[k] = q[k]; }); return r; }) })));
  console.log('PASS processing/record: written');
}
host.dispose();
process.exit(failed ? 1 : 0);
