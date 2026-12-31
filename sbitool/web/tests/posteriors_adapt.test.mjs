/* posteriors_adapt.test.mjs -- the Posteriors page's adapter on a real server's records, without a browser (specs/SPEC.md block
 * 101, T101c to T101f). Started by test_smoke_tool_page_posteriors.py, which writes the project and compares the values.
 *
 * Run: node posteriors_adapt.test.mjs CONFIG.json   CONFIG {mode, port, token, page, kitCheck, subject, node, picks, problems, out,
 *      other, leave, steps, hold}
 *   mode "values"    opens the page's host on the server, with the node `node` chosen (null: the page's own), reads every saved
 *                    record through it; writes to `out` the values the layout is given (typed arrays as hex of their
 *                    little-endian float64, functions as tables), the rows, the steps, the host's errors, what the panels say
 *   mode "panels"    every panel of the page drawn on a stand-in canvas in the four layers, as the project stands, and once
 *                    more with each array of the records away
 *   mode "choice"    each entry of `picks` chosen in turn: the node, its records on the page, what was refused, the card's words
 *   mode "problems"  each entry of `problems` {name, set, fix, back, node}: the values set through the page, the engine's
 *                    problem with the layout's fixes, the fix taken; fix null: a problem that the page cannot fix
 *   mode "own"       a subregion left out of ONE recording (blocks E2, G4): `subject` with every record of its own, `other` with a
 *                    list; the frame's tools press, the server writes, the stage runs again. `leave`: the index of the subregion
 *   mode "first"     the first stage of a project in which nothing has run, from its button
 *   mode "notice"    a tool of Results whose write the server refuses (kit item 33): the value put back, the notice, Close
 *   mode "set"       (block G4c) the nodes `specs` chosen: the averages as the layout reads them, the pictures of the average and
 *                    of one node, `shown`; the page opened again in the same tab
 *   mode "member"    one of the nodes of `specs` is out of date (the caller's doing): the average withdrawn, the stage run again
 *   mode "none"      no node chosen: the Problem, where it stands, a node ticked again
 *   mode "span"      the tool "Use the time shown as the span"
 *   mode "later"     the same tool with a stretch that begins after the span's present end
 *   mode "empty"     every subregion left out: the Problem before the run, the stage it stands at, its fix taken
 *   mode "refused"   the stage run although no record tells that nothing is left: what the run answers
 *   mode "cluster"   the job of `steps` written, its folder told to the caller, who runs it (`hold`/job, `hold`/job-done), loaded
 *   mode "record"    what the page holds after a whole run, for posteriors_kit_check.mjs
 * One PASS or FAIL line per check. Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), K = createRequire(import.meta.url)(cfg.kitCheck);
const tab = {}; globalThis.sessionStorage = { getItem: function (k) { return /^sbitool\.(choice|opened) /.test(k) ? (k in tab ? tab[k] : null) : cfg.token; }, setItem: function (k, v) { tab[k] = v; } };
const real = globalThis.fetch;
globalThis.fetch = function (p, o) { return real('http://127.0.0.1:' + cfg.port + p, o); };
const api = await import('../api.js'), { createKitHost, newStore } = await import('../host/kit_host.js'), { readRecord } = await import('../host/records.js'), { adapterOf } = await import('../runtime.js');

let failed = 0;
async function check(name, f) {
  try { const m = await f(); console.log('PASS posteriors/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL posteriors/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 6).join(' | ')); }
}
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
async function until(f, what) { for (let i = 0; i < 2400; i++) { if (f()) return; await sleep(25); } throw new Error('timed out: ' + what); }

const adapt = adapterOf(readFileSync(cfg.page, 'utf8')), store = newStore(api, 'the project');
const host = await createKitHost({ api: api, layout: 'posteriors', adapt: adapt, store: store, names: { posteriors: 'Posteriors' }, pick: async function (o) { return o.start; } });
const F = K.load(cfg.page, { host: host }), c = F.mk(cfg.mode === 'own' ? { phase: null } : {}), KEY = cfg.subject;
F.render(c);
await sleep(50);                                                       // the host reads the saved results after the page stands
const known = function () { return Object.keys(host.states[KEY]).filter(function (s) { return host.states[KEY][s] && host.states[KEY][s].state !== 'not_run'; }); };
const there = function () { return until(function () { return !host._turning && known().every(function (s) { return s in c._results(); }); }, 'the saved results'); };
const choose = async function (v) { host.data.host.choose(v); await until(function () { return !host._turning; }, 'the choice'); await there(); };
await there();
if (cfg.node) await choose(cfg.node);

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
  const info = c._infoParts(p.id)[0], words = JSON.stringify([c._legendOf(p.id), c._hits[p.id], info.tour === 'info-result' ? info.paras : null, st]);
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
  if (typeof v === 'boolean') return v;
  return typeof v === 'number' && !Number.isFinite(v) ? String(v) : v === undefined ? null : v;
}

const P = c._L().model.parameters.length, each = function (f) { return Array.from({ length: P }, function (x, i) { return f(i); }); };
const pairs = function (f) { const o = {}; each(function (a) { each(function (b) { if (a !== b) o[a + ',' + b] = f(a, b); }); }); return o; };
// a step's value with its functions as tables
function told(R) {
  const o = Object.assign({}, R);
  if (o.structure && !o.structure.members) o.structure = Object.assign({}, o.structure, { vec: each(o.structure.vec), h2: pairs(o.structure.h2) });
  if (o.cond && !o.cond.members) o.cond = Object.assign({}, o.cond, { grid: each(o.cond.grid), one: each(o.cond.one), two: pairs(o.cond.two), bad: each(function (a) { return o.cond.bad(a); }), badTwo: pairs(o.cond.bad) });
  return o;
}

if (cfg.mode === 'values') {
  const D = host.data, o = { errors: host.errors, steps: c._L().steps.map(function (s) { return { id: s.id, name: s.name, needs: s.needs, unavailable: c._unav(s.id) }; }), rows: c._L().params.map(function (q) { return { id: q.id, key: q.key, name: q.name, range: q.range, default: q.default }; }), waiting: {}, results: whole(told(c._results())),
    data: {}, choice: D.host.choice, answers: D.host.answers, state: {}, legends: {}, hits: {}, held: c._stageState(c._stage('ppc')), why: c._L().views.stages.reduce(function (r, g) { r[g.id] = c._stageWhy(g, c._stagePlan(g), c._problems()); return r; }, {}), T: c._time().T, marks: c._L().time.marks(c._S()).length, problems: c._problems().map(function (q) { return [q.severity, q.name, q.line, q.fixes.length]; }) };
  ['model', 'M', 'W', 'window_s', 'n_sub', 'batch_rows', 'gate', 'subject', 'subjects', 'T', 'localWhy', 'probe', 'probeWhy'].forEach(function (k) { o.data[k] = whole(D[k]); });
  Object.keys(host.records[KEY] || {}).forEach(function (s) { o.waiting[s] = Object.keys(host.records[KEY][s].waiting); });
  c.setState({ layer: 'author' }); F.render(c);
  panels().forEach(function (p) { const q = shown(p); o.state[p.id] = [q.drawn, q.none, q.status, q.says, q.info]; o.legends[p.id] = q.none ? [] : c._legendOf(p.id).map(function (g) { return g.name; }); o.hits[p.id] = (c._hits[p.id] || []).map(function (h) { return h.id; }); });
  writeFileSync(cfg.out, JSON.stringify(o));
  console.log('PASS posteriors/values: written');
}

if (cfg.mode === 'panels') {
  const out = {};
  await check('every panel in the four layers', function () {
    let n = 0;
    ['guided', 'standard', 'expert', 'author'].forEach(function (layer) { c.setState({ layer: layer }); F.render(c); panels().forEach(function (p) { const s = shown(p); out[p.id] = [s.drawn, s.none, s.status, s.says]; n++; }); });
    c.setState({ more: { marginals: { of: 'mix', coord: 'unit' }, pairs: { pick: 'all' }, cond: { pick: 'all' }, corr: { order: 'model' }, members: { order: 'spread' }, windows: { param: 2, sub: 1 }, ccorr: { side: 'cond' }, sloppy: { stiff: 1 } }, hov: 'cell:5,3' }); panels().forEach(function (p) { shown(p); n++; }); c.setState({ more: {}, hov: null });
    assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); assert.deepEqual(host.errors, []);
    return n + ' drawings';
  });
  await check('each array of the records away in turn', async function () {
    const done = known(); if (!done.length) return 'no record';
    let empty = 0, same = 0, less = 0; const full = {}; panels().forEach(function (p) { full[p.id] = shown(p); });
    const recs = {}; for (const s of done) recs[s] = await readRecord({ api: api, cache: store.cache, engine: 'posteriors', layout: 'posteriors', subject: host._ask(s).subject, step: s, names: adapt.arrays[s] });
    for (const s of done) for (const name of adapt.arrays[s]) {
      const cut = {}, V = {}, W = {}; done.forEach(function (q) { cut[q] = Object.assign({}, recs[q].arrays); }); assert.ok(name in cut[s], s + '.' + name); delete cut[s][name];
      host.steps.forEach(function (q) { if (recs[q.id]) V[q.id] = adapt.result(q.id, recs[q.id], cut[q.id], V, {}); }); W[KEY] = V; { const ran = {}; ran[KEY] = host._ranAll(); c.kitPatch({ results: W, ran: ran }); }
      panels().forEach(function (p) { const q = shown(p); if (q.none) { empty++; assert.ok(!q.drawn && q.none.length > 20); } else if (q.all === full[p.id].all) same++; else { less++; assert.ok(/missing or not defined|is not known/.test(q.says + (q.info || '')), p.id + ' without ' + s + '.' + name + ' changed: ' + JSON.stringify([q.status,q.says,q.info,full[p.id].status,full[p.id].says,full[p.id].info])); } });
    }
    return empty + ' empty with their reason, ' + same + ' unchanged, ' + less + ' that say what is missing';
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}

if (cfg.mode === 'choice') {
  const out = [];
  for (const v of cfg.picks) await check('choose ' + v, async function () {
    await choose(v); F.render(c);
    const rows = c._L().cards[0].rows(c._S()), row = function (id) { return rows.filter(function (q) { return q.id === id; })[0]; }, R = c._results();
    out.push({ pick: v, choice: host.data.host.choice, refused: host.data.host.refused && host.data.host.refused.line, level: row('level').value, which: row('nodes').options.map(function (o) { return [o.v, o.group ? o.group + ', ' + o.label : o.label]; }), ticked: row('nodes').value, of: c._L().stepGroups[2].note(), used: rows.filter(function (q) { return q.name === 'Windows'; })[0].text,
      digests: Object.keys(R).reduce(function (o, k) { o[k] = R[k].digest; return o; }, {}), info: c._L().panels.filter(function (p) { return p.id === 'marginals'; }).map(function (p) { return R.structure ? p.info.result(c._S('marginals')) : null; })[0], errors: host.errors.slice() });
    return host.data.host.choice;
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
    out.push({ name: p.name, id: p.id, line: p.line, what: p.what, why: p.why, severity: p.severity, cause: p.cause, fixes: p.fixes.map(function (f) { return f.label; }) });
    const back = {}; Object.keys(q.back).forEach(function (k) { back[rowOf[k]] = q.back[k]; });
    if (q.fix === null) { assert.ok(p.fixes.every(function (f) { return !f.patch; })); await put(back); return p.line; }
    const fix = p.fixes[q.fix]; assert.ok(fix && fix.patch, JSON.stringify(p.fixes)); await put(fix.patch); const at = {}; Object.keys(fix.patch).forEach(function (k) { at[k] = c._params()[k]; }); assert.deepEqual(at, Object.assign({}, fix.patch, 'span_b' in fix.patch ? { span_b: at.span_b } : {}));
    if (!q.stays) assert.ok(!now().some(function (x) { return x.name === q.name; }), 'the fix did not remove it: ' + JSON.stringify(now()));
    await put(back);
    return p.line + ' -> ' + fix.label;
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}
// ---- block G4: what is left out of one recording, the span, the cluster
const KEYL = 'inference.left_out_subregions_by_recording';
const out_ = function () { return c._params().left_out_here; }, tool = function (p, id) { return c._actVals(c._P(p)).filter(function (t) { return t.tour === 'tool-' + p + '-' + id; })[0]; };
const stored = function (k) { return api.call('config', 'stored', {}).then(function (v) { return v[k] === undefined ? null : v[k]; }); }, st = function (u) { const r = {}; host.steps.forEach(function (q) { const a = host.state(q.id, u); r[q.id] = a && a.state; }); return r; };
const settled = async function () { await host._flush(); await host._refresh(); F.render(c); }, rested = function () { return until(function () { return !c._running() && !host._turning && !Object.keys(host.runs).length; }, 'the page at rest'); };
const regions = function () { return c._results().windows.subregions.map(function (q) { return [q.index, q.center, q.state, q.n]; }); };
const sayOf = function (p) { const q = shown(c._P(p)); return { drawn: q.drawn, none: q.none, info: q.info, legend: c._legendOf(p).map(function (g) { return g.name; }), count: c._P(p).count(c._S(p)) }; };

if (cfg.mode === 'own') {
  const o = {}, at = c._results().windows.subregions[cfg.leave];
  await check('the view at opening is the records\u2019', function () { assert.equal(c._phase(), 'results'); return 'some step has a record'; });
  await check('computed with, from the records', function () { const w = c._ranWith(); o.ran = {}; known().forEach(function (q) { o.ran[q] = { at: w[q].at, route: w[q].route, params: w[q].params }; }); return known().length + ' steps'; });
  await check('a subregion left out on the probe', async function () {
    c.kitSetPhase('results', { preset: 'regions' }); F.render(c); assert.ok(tool('subs', 'leave-out').dis && tool('subs', 'put-back').dis, 'nothing is selected');
    shown(c._P('subs')); const hit = (c._hits.subs || []).filter(function (h) { return h.id === 'e' + at.members[0]; })[0]; assert.ok(hit, 'the electrode is on the picture'); c._P('subs').click(hit.id, c._kitApi(), {}); F.render(c);
    assert.ok(!tool('subs', 'leave-out').dis); tool('subs', 'leave-out').run(); assert.deepEqual(out_(), [at.center]); await settled(); o.file1 = await stored(KEYL); o.states1 = st(); const b = c._rbar(); assert.equal(b.kind, 'old'); o.bar = [b.text, b.list]; assert.deepEqual(Object.keys(b.back), ['left_out_here']); assert.equal(c._phase(), 'results'); return b.text;
  });
  await check('the stage run again', async function () {
    c._runStage('win'); assert.ok(c._running(), c._stageWhy(c._stage('win'), c._stagePlan(c._stage('win')), c._problems()) + ' ' + JSON.stringify(c._problems())); o.ranSteps = c._running().steps; await rested(); await settled(); await until(function () { return regions()[cfg.leave][2] === 'left_out'; }, 'the subregion left out'); o.fail = c._st().runFail || {}; o.regions = regions(); o.windows = c._results().windows.win.map(function (q) { return q.w; }); o.nSpan = c._results().windows.nSpan; o.subs = sayOf('subs'); o.strip = sayOf('strip'); return o.strip.count; });
  await check('another recording has its own', async function () {
    c.setState({ subj: cfg.other }); await rested(); await settled(); await until(function () { return !!c._results().windows; }, 'its windows'); o.other = { list: out_().slice(), states: st(cfg.other), probe: host.data.probe };
    const q = c._results().windows.subregions[0]; c._P('strip').click('r1', c._kitApi(), {}); F.render(c); assert.ok(!tool('strip', 'put-back').dis, 'S1 is left out there'); tool('strip', 'put-back').run(); await settled(); o.other.after = out_().slice(); o.other.center = q.center; o.file2 = await stored(KEYL);
    c.setState({ subj: KEY }); await rested(); await settled(); o.back = out_().slice(); o.backProbe = host.data.probe; return JSON.stringify(o.file2);
  });
  await check('put back', async function () {
    await until(function () { return !!c._results().windows; }, 'its windows'); c._P('strip').click('r' + (cfg.leave + 1), c._kitApi(), {}); F.render(c); tool('subs', 'put-back').run(); await settled(); o.file3 = await stored(KEYL); assert.deepEqual(out_(), []); assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); return 'its list is empty'; });
  writeFileSync(cfg.out, JSON.stringify(o));
}

if (cfg.mode === 'first') await check('the first stage of a new project', async function () {
  c.kitSetPhase('settings'); F.render(c); const why = c._stageWhy(c._stage('win'), c._stagePlan(c._stage('win')), c._problems()); assert.ok(!why, why + ' ' + JSON.stringify(c._problems().filter(function (q) { return q.severity === 'refuse'; })));
  c._runStage('win'); assert.ok(c._running()); await rested(); await settled(); await sleep(50); const o = { stage: c._stageState(c._stage('win')).t, stale: c._stale('windows'), next: c._stageWhy(c._stage('eval'), c._stagePlan(c._stage('eval')), c._problems()), span_b: c._params().span_b };
  writeFileSync(cfg.out, JSON.stringify(o)); return JSON.stringify(o);
});

if (cfg.mode === 'span') await check('the time shown as the span', async function () {
  const tw = c._results().windows.tw; c.kitSetPhase('results', { preset: 'regions' }); c.kitSetTime(0, tw + 0.01); F.render(c); const t = tool('strip', 'span'); assert.ok(!t.dis); t.run(); await settled();
  writeFileSync(cfg.out, JSON.stringify({ tw: tw, a: c._params().span_a, b: c._params().span_b, file: [await stored('inference.span.start_s'), await stored('inference.span.end_s')], states: st(), again: tool('strip', 'span').dis })); return String(c._params().span_b);
});

if (cfg.mode === 'empty') await check('every subregion left out', async function () {
  const NAME = 'No subregion is left', all = c._results().windows.subregions.map(function (q) { return q.center; }), o = { at: {}, tags: {} }; c.kitSetPhase('settings'); c._setParam('left_out_here', all); await settled();
  const found = function () { return c._problems().filter(function (q) { return q.name === NAME; }); }, p = found()[0]; assert.ok(p, JSON.stringify(c._problems().map(function (q) { return q.name; })));
  c._L().views.stages.forEach(function (g) { o.at[g.id] = c._stageProbs(g, c._problems()).filter(function (q) { return q.severity === 'refuse'; }).map(function (q) { return q.name; }); });
  o.problem = { line: p.line, what: p.what, step: p.step, cause: p.cause, severity: p.severity }; o.why = c._stageWhy(c._stage('win'), c._stagePlan(c._stage('win')), c._problems()); c._runStage('win'); o.ran = !!c._running();
  assert.deepEqual(p.fixes[0].patch, { left_out_here: [] }); c._setParam('left_out_here', p.fixes[0].patch.left_out_here); await settled(); o.after = [found().length, st().windows, await stored(KEYL)]; writeFileSync(cfg.out, JSON.stringify(o)); return p.line + ' -> ' + p.fixes[0].label;
});

if (cfg.mode === 'refused') await check('nothing left, known at the run alone', async function () {
  c.kitSetPhase('settings'); F.render(c); assert.ok(!c._problems().some(function (q) { return q.name === 'No subregion is left'; })); c._runStage('win'); assert.ok(c._running()); await rested(); await settled(); writeFileSync(cfg.out, JSON.stringify({ fail: c._st().runFail, has: !!c._results().windows })); return JSON.stringify(c._st().runFail);
});

if (cfg.mode === 'notice') await check('a refused write of a tool', async function () {
  c.kitSetPhase('results', { preset: 'regions' }); c._P('strip').click('r1', c._kitApi(), {}); F.render(c); tool('strip', 'leave-out').run(); const at = out_().slice(); await settled(); await sleep(30);
  let v = F.render(c); const o = { at: at, back: out_().slice(), file: await stored(KEYL), shown: v.rendered.has('refused-bar'), text: v.v.barText, go: v.v.barGo, phase: c._phase() }; v.v.barGoTo(); v = F.render(c); o.closed = !v.rendered.has('refused-bar'); writeFileSync(cfg.out, JSON.stringify(o)); return o.text;
});

if (cfg.mode === 'later') await check('a later stretch as the span', async function () {
  const tw = c._results().windows.tw, two = function (x) { return Math.round(x * 100) / 100; }, o = { asked: [two(tw + 0.1), two(2 * tw + 0.2)] }; c.kitSetPhase('results', { preset: 'regions' });
  for (const t of [[0, two(tw + 0.01)], o.asked]) { c.kitSetTime(t[0], t[1]); F.render(c); tool('strip', 'span').run(); await settled(); await sleep(30); }
  const b = c._rbar(); o.said = b && b.kind === 'no' ? b.text : null; o.page = [c._params().span_a, c._params().span_b]; o.file = [await stored('inference.span.start_s'), await stored('inference.span.end_s')]; writeFileSync(cfg.out, JSON.stringify(o)); return JSON.stringify(o);
});

// ---- block G4c: several nodes of a level
const nodesRow = function () { return c._L().cards[0].rows(c._S()).filter(function (q) { return q.id === 'nodes'; })[0]; };
const say = function () { const o = {}; c.setState({ layer: 'author' }); F.render(c); panels().forEach(function (p) { const q = shown(p), wait = c._pend(p.id); o[p.id] = { drawn: q.drawn, none: q.none, waits: !!(wait && wait.wait), status: q.status, says: q.says, info: q.info, legend: q.none || (wait && wait.wait) ? [] : c._legendOf(p.id).map(function (g) { return g.name; }), count: p.count ? p.count(c._S(p.id)) : null, hits: (c._hits[p.id] || []).map(function (h) { return [h.id, h.text]; }) }; }); return o; };
const OFN = ['marginals', 'pairs', 'corr', 'cond', 'ccorr', 'sloppy'];
const asleep = async function () { for (let i = 0; i < 40; i++) { const q = say(); if (!OFN.some(function (p) { return q[p].waits; })) return q; await sleep(50); } throw new Error('still reading'); };
const fnTable = function (f, two) { return two ? pairs(f) : each(function (a) { return f(a); }); };
function toldAvg(R) { const o = {}; Object.keys(R).forEach(function (s) { const A = R[s] && R[s].average; if (!A) return; const q = Object.assign({}, A); if (s === 'structure') q.h2 = pairs(A.h2); if (s === 'cond') ['grid', 'grid2', 'one', 'one_lo', 'one_hi', 'withheld', 'n_unresolved'].forEach(function (k) { q[k] = fnTable(function (a) { return A[k](a); }); if (k === 'withheld' || k === 'n_unresolved') q[k + '2'] = pairs(A[k]); }); if (s === 'cond') q.two = pairs(A.two); o[s] = q; }); return o; }

if (cfg.mode === 'set') {
  const o = {};
  await check('the nodes chosen in the step', async function () { nodesRow().set(cfg.specs); await until(function () { return !host._turning; }, 'the choice'); await there(); o.host = { choice: host.data.host.choice, level: host.data.host.level, refused: host.data.host.refused }; o.row = [nodesRow().value, nodesRow().options.map(function (q) { return [q.v, q.label, q.note]; })]; o.shown = c._ranWith().structure.shown; o.stale = c._stale('structure'); o.line = c._step('sample').line(c._S()).text; o.states = {}; host.steps.forEach(function (q) { o.states[q.id] = host.state(q.id); }); return cfg.specs.length + ' nodes'; });
  await check('the average', async function () { say(); o.avgView = await asleep(); c.setState({ more: Object.assign({}, c._st().more, { cond: { pick: 'all' }, pairs: { pick: 'all' } }) }); say(); o.avgAll = await asleep(); o.average = whole(toldAvg(c._results())); o.problems = c._problems().map(function (q) { return [q.name, q.line, q.severity, q.step || null, q.fixes.length]; }); return 'drawn'; });
  await check('one node', async function () { c.kitSetView('marginals', 'show', cfg.specs[1]); F.render(c); const first = say(); o.waits = OFN.map(function (p) { return [first[p].drawn, first[p].waits]; }); o.oneView = await asleep(); const R = c._results(), V = {}; ['node', 'sample', 'structure', 'cond', 'ccorr'].forEach(function (s) { V[s] = R[s].members[1].value; }); o.one = whole(told(V)); o.stale1 = c._stale('structure'); o.reads = o.oneView.structure; return cfg.specs[1]; });
  await check('the tab loaded again', async function () { const h2 = await createKitHost({ api: api, layout: 'posteriors', adapt: adapt, store: newStore(api, 'the project'), names: {} }), c2 = K.load(cfg.page, { host: h2 }); const e = c2.mk({}); c2.render(e); for (let i = 0; i < 400 && !(e._results() || {}).ccorr; i++) await sleep(25); o.again = { choice: h2.data.host.choice, level: h2.data.host.level, shown: e._ranWith().structure.shown, stale: e._stale('structure'), done: ['node', 'sample', 'structure', 'cond', 'ccorr'].map(function (s) { return e._done(s); }), avg: !!e._results().structure.average }; h2.dispose(); return JSON.stringify(o.again.choice); });
  await check('the averaged pairs are asked for in parts, each once', function () {
    const G = 700, p = 5, n = 10, none = function (k) { return Array(k).fill(false); }, zero = function (k) { return Array(k).fill(0); }, grid = new Float64Array(p * G), calls = [], there = {}; grid.shape = [p, G];      // two tables of 700 x 700 in 4 MB
    const node = function (d) { return { name: 'r:' + d, spec: 'node:region:r:' + d, state: 'done', record: { digest: d, params: {}, summary: { spec: 's', point: 'draw', G: G } } }; }, l = Array(p).fill([0, 1]);
    const rec1 = { spec: 'S', level: 'region', nodes: [node('0'), node('1')], average: { results: { one: { knots: l, mean: l, min: l, max: l, withheld: none(p), n_unresolved: zero(p) }, two: { grid: grid, shape: [n, G, G], withheld: none(n).fill(true, 9), n_unresolved: zero(n) } }, points: l.map(function () { return zero(p); }), problems: {} } };
    const call = function (method, args) { const k = JSON.stringify(args.pairs); if (!calls.includes(k)) calls.push(k); assert.deepEqual([method, args.subject], ['average_pairs', 'S']); if (!there[k]) return null; const m = new Float32Array(args.pairs.length * G * G); m.shape = [args.pairs.length, G, G]; args.pairs.forEach(function (q, i) { m[i * G * G + 1] = 10 * q[0] + q[1]; }); return { mean: m, digests: there[k] === 'other' ? ['0', 'x'] : ['0', '1'] }; };
    const two = adapt.result('cond', rec1, {}, {}, { call: call }).average.two; assert.equal(two(3, 1), null); assert.equal(two(3, 1), null); assert.equal(calls.length, 1); assert.deepEqual(JSON.parse(calls[0])[0], [1, 3]);
    there[calls[0]] = 'other'; assert.equal(two(1, 3), null); there[calls[0]] = true; assert.deepEqual([two(1, 3)[0][1], two(3, 1)[1][0], calls.length], [13, 13, 1]);        // of other records: not shown
    const seen = {}; for (let a = 0; a < p; a++) for (let b = a + 1; b < p; b++) { two(a, b); calls.forEach(function (k) { there[k] = true; }); const q = two(a, b); if (a === 3) assert.equal(q, null); else assert.equal(q[0][1], 10 * a + b); }
    calls.forEach(function (k) { const L = JSON.parse(k); assert.ok(L.length <= 2); L.forEach(function (q) { assert.ok(!seen[q], String(q)); seen[q] = 1; }); }); assert.equal(Object.keys(seen).length, 9); return calls.length + ' calls for 9 pairs, none for the one withheld';
  });
  assert.deepEqual(host.errors, []); assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); writeFileSync(cfg.out, JSON.stringify(o));
}

if (cfg.mode === 'member') {
  const o = {};
  await check('one node out of date', async function () { await choose(cfg.specs); o.state = host.state('structure'); o.refused = c._results().structure.refused; o.view = say(); c.kitSetView('marginals', 'show', cfg.specs[0]); say(); o.one = await asleep(); c.kitSetView('marginals', 'show', 'average'); o.bar = c._rbar() && c._rbar().text; c.kitSetPhase('settings'); F.render(c); o.main = c.renderVals().setStages[2].mainName; return o.state.reasons[0]; });
  await check('run again', async function () { c.kitSetPhase('settings'); F.render(c); const why = c._stageWhy(c._stage('node'), c._stagePlan(c._stage('node')), c._problems()); assert.ok(!why, why); c._runStage('node'); const said = {}; await until(function () { const q = c._running(); if (q && q.note) said[q.note] = 1; return !c._running() && !host._turning && !Object.keys(host.runs).length; }, 'the page at rest'); await settled(); await sleep(80); o.said = Object.keys(said); o.fail = c._st().runFail || {}; o.after = {}; host.steps.forEach(function (q) { o.after[q.id] = host.state(q.id); }); o.avg = !!c._results().structure.average; o.words = ['b/A1:1', 'b/A1:0:2', 'batch b', 'x/mine'].map(function (n) { return adapt.note({ detail: { node: n, index: 2, of: 3 } }, 'cut'); }); o.stale = c._stale('structure'); return o.said.join(' | '); });
  writeFileSync(cfg.out, JSON.stringify(o));
}

if (cfg.mode === 'none') await check('no node chosen', async function () {
  const o = { at: {} }; c.kitSetPhase('settings'); await choose(cfg.specs); nodesRow().set([]); await until(function () { return !host._turning; }, 'the choice'); await settled(); o.choice = host.data.host.choice; o.level = host.data.host.level; o.value = nodesRow().value; const p = c._problems().filter(function (q) { return q.name === 'No node is chosen'; }); o.problems = p.map(function (q) { return [q.line, q.severity, q.step || null, q.fixes.length]; });
  c._L().views.stages.forEach(function (g) { o.at[g.id] = c._stageProbs(g, c._problems()).filter(function (q) { return q.severity === 'refuse'; }).map(function (q) { return q.name; }); }); o.errors = host.errors.slice(); say(); nodesRow().set([cfg.specs[0]]); await until(function () { return !host._turning; }, 'the choice'); await settled(); await there(); o.back = [host.data.host.choice, c._problems().some(function (q) { return q.name === 'No node is chosen'; }), !!c._results().structure]; writeFileSync(cfg.out, JSON.stringify(o)); return JSON.stringify(o.at);
});

if (cfg.mode === 'cluster') await check('a stage for the cluster', async function () {
  if (cfg.specs) await choose(cfg.specs);
  const job = await host.writeJob(cfg.steps); writeFileSync(cfg.hold + '/job', job.folder); await until(function () { return existsSync(cfg.hold + '/job-done'); }, 'the job run');
  const got = await host.loadResults(cfg.steps); await sleep(20); const w = c._ranWith(), o = { job: job, line: got.line, states: st(), ran: {}, has: Object.keys(c._results()) }; host.steps.forEach(function (q) { o.ran[q.id] = w[q.id] ? [w[q.id].route, w[q.id].at] : null; });
  c.kitSetPhase('settings'); o.stage = c._stageState(c._stage('eval')).t; o.lineOf = (host.state(cfg.steps[0]) || {}).line || null; writeFileSync(cfg.out, JSON.stringify(o)); return job.id;
});

if (cfg.mode === 'record') {
  const D = host.data, KEEP = ['kind', 'range', 'step', 'stepOnly', 'default', 'unit', 'none_at', 'fixed', 'options', 'key'], data = {}, nodes = {};
  const flat = function (v) { return JSON.parse(JSON.stringify(v, function (k, x) { return ArrayBuffer.isView(x) ? Array.from(x) : x; })); };
  if (cfg.specs) await choose(cfg.specs);
  const R = c._results(), results = told(R), avg = toldAvg(R);
  for (const s of Object.keys(avg)) { const V = []; for (let k = 0; k < R[s].members.length; k++) { await until(function () { return R[s].members[k].value !== null; }, 'a node\u2019s record'); const one = {}; one[s] = R[s].members[k].value; V.push({ spec: R[s].members[k].spec, state: 'done', value: told(one)[s] }); } results[s] = { digest: R[s].digest, set: R[s].set, refused: null, members: V, average: avg[s] }; }
  for (const l of D.host.answers[1]) { try { nodes[l.name] = await api.call('nodes', 'nodes_of', { level: l.name }); } catch (e) { nodes[l.name] = []; } }
  Object.keys(D).forEach(function (k) { if (k !== 'host') data[k] = D[k]; });
  writeFileSync(cfg.out, JSON.stringify(flat({ subject: KEY, data: data, node: { choice: D.host.choice, answers: D.host.answers, of: nodes }, project: host.project, results: results,
    params: c._L().params.map(function (q) { const r = { id: q.id }; KEEP.forEach(function (k) { if (q[k] !== undefined) r[k] = q[k]; }); return r; }) })));
  console.log('PASS posteriors/record: written');
}
host.dispose();
process.exit(failed ? 1 : 0);
