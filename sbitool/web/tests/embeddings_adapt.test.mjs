/* embeddings_adapt.test.mjs -- the Embeddings page's adapter on a real server's records, without a browser (specs/SPEC.md
 * block 102, T102c to T102f). Started by test_smoke_tool_page_embeddings.py, which writes the project and compares the values.
 *
 * Run: node embeddings_adapt.test.mjs CONFIG.json   CONFIG {mode, port, token, page, kitCheck, subject, other, more, problems, out}
 *   mode "values"    opens the page's host on the server, reads every saved record through it and asks what is live, with the
 *                    recording `other` chosen on the map; writes to `out` the values the layout is given (typed arrays as hex of
 *                    their little-endian float64), the rows, the steps, the host's errors, what the panels say
 *   mode "panels"    every panel of the page drawn on a stand-in canvas in the four layers, as the project stands, and once
 *                    more with each array of the records away; `more`: the view options set first
 *   mode "problems"  each entry of `problems` {name, set, fix, back}: the values set through the page, the engine's problem
 *                    with the layout's fixes, the fix taken; fix null: a problem that the page cannot fix
 *   mode "stages"    the two stages, their settings, checks and states as the page has them; `run`: the stage run then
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
  try { const m = await f(); console.log('PASS embeddings/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL embeddings/' + name + ': ' + String(e && (e.stack || JSON.stringify(e)) || e).split('\n').slice(0, 6).join(' | ')); }
}
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
async function until(f, what) { for (let i = 0; i < 1200; i++) { if (f()) return; await sleep(25); } throw new Error('timed out: ' + what); }

const adapt = adapterOf(readFileSync(cfg.page, 'utf8')), store = newStore(api);
const host = await createKitHost({ api: api, layout: 'embeddings', adapt: adapt, store: store, names: { embeddings: 'Embeddings' }, pick: async function (o) { return o.start; } });
const F = K.load(cfg.page, { host: host }), c = F.mk(cfg.mode === 'stages' ? { phase: null } : {}), KEY = cfg.subject;
F.render(c);
await sleep(50);                                                       // the host reads the saved results after the page stands
const saved = Object.keys(host.states[KEY]).filter(function (s) { return host.states[KEY][s] && host.states[KEY][s].state !== 'not_run'; });
await until(function () { return saved.every(function (s) { return s in c._results(); }); }, 'the saved results');
// what is live, whichever panels stand on the page
async function live() {
  for (const id of Object.keys(adapt.live)) { const w = host._wanted(id, host._context()), q = host._live[id]; clearTimeout(q.timer); q.want = w && w.key; if (w) await host._askLive(id, w); else host.data[id] = null; }
}
if (cfg.more) c.setState({ more: cfg.more });
await live();

const BAD = /\bNaN\b|undefined|Infinity/;
function recorder() {
  const log = [], t = { kitAxes: [] };
  const ctx = new Proxy(t, { get: function (o, k) { if (k in o) return o[k]; if (k === 'measureText') return function (s) { return { width: 6 * String(s).length }; };
    return function (...a) { log.push(k + '(' + a.join(',') + ')'); }; }, set: function (o, k, v) { o[k] = v; return true; } });
  return { ctx: ctx, log: log };
}
/** What the page shows of a panel: its picture's calls, and either the reason of an empty one or its words. */
function shown(p) {
  const r = recorder(), n = (c._cbErr || []).length, drawn = c._paint(r.ctx, p.id, { w: 520, h: 420 }, c._S(p.id)), none = c._none(p.id), st = c._status(p.id);
  const info = c._infoParts(p.id)[0], words = JSON.stringify([c._legendOf(p.id), p.view ? null : c._hits[p.id], info.tour === 'info-result' ? info.paras : null, st]);
  assert.equal((c._cbErr || []).length, n, p.id + ': ' + (c._cbErr || [])[n]);
  const at = BAD.exec(r.log.join() + words);
  assert.ok(!at, p.id + ': a missing value is drawn: ' + (at && at.input.slice(Math.max(0, at.index - 80), at.index + 40)));
  return { drawn: drawn && r.log.length > 10, none: none && none.reason, status: st && st.kind, says: st && st.reason, info: info.tour === 'info-result' ? info.paras.map(function (q) { return q.segs.map(function (s) { return s.t === undefined ? '' : s.t; }).join(''); }) : null, all: r.log.join('\n') + words };
}
const panels = function () { return c._L().panels; };
// every number of a value in a form that keeps its bits: typed arrays as hex, a number that JSON has not as text
function whole(v) {
  if (ArrayBuffer.isView(v)) { const b = Float64Array.from(v); return { hex: Buffer.from(b.buffer).toString('hex'), n: v.length }; }
  if (Array.isArray(v)) return v.map(whole);
  if (v && typeof v === 'object') { const o = {}; Object.keys(v).forEach(function (k) { o[k] = whole(v[k]); }); return o; }
  return typeof v === 'number' && !Number.isFinite(v) ? String(v) : v === undefined ? null : v;
}

if (cfg.mode === 'values') {
  const D = host.data, o = { errors: host.errors, steps: c._L().steps.map(function (s) { return { id: s.id, name: s.name, needs: s.needs }; }), rows: c._L().params.map(function (q) { return { id: q.id, key: q.key }; }), waiting: {}, results: whole(c._results()),
    data: whole({ subjects: D.subjects, model: D.model, windowS: D.windowS, duration: D.duration, other: D.other, otherTest: D.otherTest, otherVerdict: D.otherVerdict, verdict: D.verdict, theta: D.theta }), live: {}, state: {}, problems: host.L.problems(c._S()).map(function (q) { return [q.name, q.line, q.severity]; }), T: c._time().T, bar: c._L().topbar.items.map(function (q) { return q.text; }) };
  Object.keys(host.records[KEY] || {}).forEach(function (s) { o.waiting[s] = Object.keys(host.records[KEY][s].waiting); });
  Object.keys(adapt.live).forEach(function (id) { const q = D.host.live[id]; o.live[id] = [q.args, q.problem && q.problem.line]; });
  panels().forEach(function (p) { const q = shown(p); o.state[p.id] = [q.drawn, q.none, q.status, q.says, q.info]; });
  { const sp = c._viewSpec('witness'); o.field = sp && whole({ x0: sp.field.x0, x1: sp.field.x1, y0: sp.field.y0, y1: sp.field.y1, nx: sp.field.nx, ny: sp.field.ny, v: sp.field.v, pts: sp.pts.map(function (q) { return [q.id, q.name, q.c[0], q.c[1]]; }) }); }
  { const sp = c._viewSpec('map'); o.map = sp && { names: sp.pts.map(function (q) { return [q.id, q.name]; }), groups: sp.groups.map(function (g) { return g.name; }) }; }
  // the subregions as the page names and colours them, on the path (cfg.more) and in the list beside the map; what it says of those set aside
  { const S = c._S(), near = c._L().popovers[0].blocks.filter(function (b) { return b.kind === 'list'; })[0]; o.path = c._viewSpec('path') ? c._viewSpec('path').paths.map(function (q) { return [q.name, q.color, q.c.length]; }) : null; o.pathLegend = o.path && c._legendOf('path').map(function (q) { return q.name; });
    o.colours = []; for (let k = 0; k < 9; k++) o.colours.push(S.C.subregion(k + 1)); o.near = near.rows(S).map(function (q) { return q.name; });
    o.card = c._L().cards[0].rows(S).filter(function (q) { return q.name; }).map(function (q) { return [q.name, q.text]; }); o.options = c._L().panels.filter(function (q) { return q.id === 'path'; })[0].more.filter(function (q) { return q.id === 'sub'; })[0].options(S).map(function (q) { return [q.v, q.label]; }); }
  writeFileSync(cfg.out, JSON.stringify(o));
  console.log('PASS embeddings/values: written');
}

if (cfg.mode === 'panels') {
  const out = {};
  await check('every panel in the four layers', function () {
    let n = 0;
    ['guided', 'standard', 'expert', 'author'].forEach(function (layer) { c.setState({ layer: layer }); F.render(c); panels().forEach(function (p) { (p.view ? p.dims || [1, 2, 3] : [0]).forEach(function (d) { if (d) { const q = Object.assign({}, c._st().dims); q[p.id] = d; c.setState({ dims: q }); } const s = shown(p); out[p.id] = [s.drawn, s.none, s.status, s.says]; n++; }); }); });
    ['tsne', 'contrast'].forEach(function (k) { c.setState({ more: { map: { space: k, by: 'flag', nbrs: true }, path: { space: k, sub: 'all' }, witness: { space: 'contrast' }, nullmap: { space: 'contrast' } } }); panels().forEach(function (p) { shown(p); n++; }); }); c.setState({ more: cfg.more || {} });
    assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); assert.deepEqual(host.errors, []);
    return n + ' drawings';
  });
  await check('each array of the records away in turn', async function () {
    if (!saved.length) return 'no record';
    let empty = 0, same = 0, less = 0; const full = {}; panels().forEach(function (p) { full[p.id] = shown(p); });
    const recs = {}; for (const s of saved) recs[s] = await readRecord({ api: api, cache: store.cache, engine: 'embeddings', layout: 'embeddings', subject: KEY, step: s, names: adapt.arrays[s] });
    for (const s of saved) for (const name of adapt.arrays[s]) {
      const cut = {}, V = {}, W = {}; saved.forEach(function (q) { cut[q] = Object.assign({}, recs[q].arrays); }); assert.ok(name in cut[s], s + '.' + name); delete cut[s][name];
      saved.forEach(function (q) { V[q] = adapt.result(q, recs[q], cut[q], V, {}); }); W[KEY] = V; { const ran = {}; ran[KEY] = host._ranAll(); c.kitPatch({ results: W, ran: ran }); }
      panels().forEach(function (p) { const q = shown(p); if (q.none) { empty++; assert.ok(!q.drawn && q.none.length > 20); } else if (q.all === full[p.id].all) same++; else { less++; assert.ok(/flag not known|missing from the result|is not defined|windows? \d+ of \d+/.test(q.all), p.id + ' without ' + s + '.' + name + ' changed and does not say so'); } });
    }
    return empty + ' empty with their reason, ' + same + ' unchanged, ' + less + ' that say what is missing';
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}

if (cfg.mode === 'problems') {
  const out = [], rowOf = host.rowIds();
  const now = function () { return host.L.problems(c._S()); };
  const put = async function (patch) { for (const id of Object.keys(patch)) c._setParam(id, patch[id]); await host._flush(); await host._refresh(); };
  for (const q of cfg.problems) await check('problem ' + q.name, async function () {
    const set = {}; Object.keys(q.set).forEach(function (k) { set[rowOf[k]] = q.set[k]; }); await put(set);
    const p = now().filter(function (x) { return x.name === q.name; })[0]; assert.ok(p, JSON.stringify(now()));
    out.push({ name: p.name, id: p.id, line: p.line, what: p.what, severity: p.severity, cause: p.cause, fixes: p.fixes.map(function (f) { return f.label; }) });
    if (q.fix === null) { assert.deepEqual(p.fixes, []); return p.line; }
    const fix = p.fixes[q.fix]; assert.ok(fix && fix.patch, JSON.stringify(p.fixes)); await put(fix.patch);
    assert.ok(!now().some(function (x) { return x.name === q.name; }), 'the fix did not remove it: ' + JSON.stringify(now()));
    const back = {}; Object.keys(q.back).forEach(function (k) { back[rowOf[k]] = q.back[k]; }); await put(back);
    return p.line + ' -> ' + fix.label;
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}
if (cfg.mode === 'stages') await check('stages', async function () {
  const L = c._L(), o = { opens: c._phase(), stages: L.views.stages.map(function (g) { return { id: g.id, name: g.name, steps: g.steps, check: g.check, next: g.next }; }), params: {}, presets: {}, routes: {}, absent: [], fail: {} };
  L.steps.forEach(function (s) { o.params[s.id] = s.params; o.routes[s.id] = [s.route, s.unavailable || null]; }); L.presets.forEach(function (q) { o.presets[q.id] = Object.keys(q.slots).map(function (k) { return q.slots[k]; }); });
  const say = function () { return L.views.stages.map(function (g) { return c._stageState(c._stage(g.id)).t; }); }; o.before = say();
  if (cfg.run) { c.kitSetPhase('settings'); c._runStage(cfg.run); assert.ok(c._running(), 'the stage did not start'); await until(function () { return !c._running() && !Object.keys(host.runs).length; }, 'the page at rest'); await host._refresh(); F.render(c); o.after = say(); const Q = c._st().runFail || {}; Object.keys(Q).forEach(function (k) { o.fail[k] = JSON.stringify(Q[k]); }); }
  assert.deepEqual(host.errors, []); assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); writeFileSync(cfg.out, JSON.stringify(o)); return o.before.concat(o.after || []).join('; ');
});

if (cfg.mode === 'cluster') await check('a stage for the cluster', async function () {
  const job = await host.writeJob(cfg.steps); writeFileSync(cfg.hold + '/job', job.folder); await until(function () { return existsSync(cfg.hold + '/job-done'); }, 'the job run');
  const got = await host.loadResults(cfg.steps); await sleep(20); const w = c._ranWith(), o = { job: job, line: got.line, states: {}, ran: {}, has: Object.keys(c._results()) }; host.steps.forEach(function (q) { o.states[q.id] = host.state(q.id).state; o.ran[q.id] = w[q.id] ? [w[q.id].route, w[q.id].at] : null; });
  c.kitSetPhase('settings'); o.stage = c._stageState(c._stage('cmp')).t; o.withs = c.renderVals().withStages.map(function (x) { return x.text; }); writeFileSync(cfg.out, JSON.stringify(o)); return job.id;
});

if (cfg.mode === 'record') {
  const flat = function (v) { return JSON.parse(JSON.stringify(v, function (k, x) { return ArrayBuffer.isView(x) ? Array.from(x) : x; })); }, KEEP = ['kind', 'range', 'step', 'stepOnly', 'default', 'unit', 'none_at', 'fixed', 'options', 'key'], D = host.data;
  writeFileSync(cfg.out, JSON.stringify(flat({ subject: KEY, data: { subjects: D.subjects, model: D.model, windowS: D.windowS, duration: D.duration, verdict: D.verdict, theta: D.theta }, project: host.project, results: c._results(),
    params: c._L().params.map(function (q) { const r = { id: q.id }; KEEP.forEach(function (k) { if (q[k] !== undefined) r[k] = q[k]; }); return r; }) })));
  console.log('PASS embeddings/record: written');
}
host.dispose();
process.exit(failed ? 1 : 0);
