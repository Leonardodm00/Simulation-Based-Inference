/* posteriors_adapt.test.mjs -- the Posteriors page's adapter on a real server's records, without a browser (specs/SPEC.md block
 * 101, T101c to T101f). Started by test_smoke_tool_page_posteriors.py, which writes the project and compares the values.
 *
 * Run: node posteriors_adapt.test.mjs CONFIG.json   CONFIG {mode, port, token, page, kitCheck, subject, node, picks, problems, out}
 *   mode "values"    opens the page's host on the server, with the node `node` chosen (null: the page's own), reads every saved
 *                    record through it; writes to `out` the values the layout is given (typed arrays as hex of their
 *                    little-endian float64, functions as tables), the rows, the steps, the host's errors, what the panels say
 *   mode "panels"    every panel of the page drawn on a stand-in canvas in the four layers, as the project stands, and once
 *                    more with each array of the records away
 *   mode "choice"    each entry of `picks` chosen in turn: the node, its records on the page, what was refused, the card's words
 *   mode "problems"  each entry of `problems` {name, set, fix, back, node}: the values set through the page, the engine's
 *                    problem with the layout's fixes, the fix taken; fix null: a problem that the page cannot fix
 * One PASS or FAIL line per check. Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), K = createRequire(import.meta.url)(cfg.kitCheck);
globalThis.sessionStorage = { getItem: function () { return cfg.token; }, setItem: function () {} };
const real = globalThis.fetch;
globalThis.fetch = function (p, o) { return real('http://127.0.0.1:' + cfg.port + p, o); };
const api = await import('../api.js'), { createKitHost, newStore } = await import('../host/kit_host.js'), { readRecord } = await import('../host/records.js'), { adapterOf } = await import('../runtime.js');

let failed = 0;
async function check(name, f) {
  try { const m = await f(); console.log('PASS posteriors/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL posteriors/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 6).join(' | ')); }
}
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
async function until(f, what) { for (let i = 0; i < 400; i++) { if (f()) return; await sleep(25); } throw new Error('timed out: ' + what); }

const adapt = adapterOf(readFileSync(cfg.page, 'utf8')), store = newStore(api);
const host = await createKitHost({ api: api, layout: 'posteriors', adapt: adapt, store: store, names: { posteriors: 'Posteriors' } });
const F = K.load(cfg.page, { host: host }), c = F.mk({}), KEY = cfg.subject;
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
  if (o.structure) o.structure = Object.assign({}, o.structure, { vec: each(o.structure.vec), h2: pairs(o.structure.h2) });
  if (o.cond) o.cond = Object.assign({}, o.cond, { grid: each(o.cond.grid), one: each(o.cond.one), two: pairs(o.cond.two), bad: each(function (a) { return o.cond.bad(a); }), badTwo: pairs(o.cond.bad) });
  return o;
}

if (cfg.mode === 'values') {
  const D = host.data, o = { errors: host.errors, steps: c._L().steps.map(function (s) { return { id: s.id, name: s.name, needs: s.needs, unavailable: c._unav(s.id) }; }), rows: c._L().params.map(function (q) { return { id: q.id, key: q.key, range: q.range, default: q.default }; }), waiting: {}, results: whole(told(c._results())),
    data: {}, choice: D.host.choice, answers: D.host.answers, state: {}, T: c._time().T, marks: c._L().time.marks(c._S()).length, problems: c._problems().map(function (q) { return [q.severity, q.name, q.line, q.fixes.length]; }) };
  ['model', 'M', 'W', 'window_s', 'n_sub', 'batch_rows', 'gate', 'subject', 'subjects', 'T', 'localWhy'].forEach(function (k) { o.data[k] = whole(D[k]); });
  Object.keys(host.records[KEY] || {}).forEach(function (s) { o.waiting[s] = Object.keys(host.records[KEY][s].waiting); });
  c.setState({ layer: 'author' }); F.render(c);
  panels().forEach(function (p) { const q = shown(p); o.state[p.id] = [q.drawn, q.none, q.status, q.says, q.info]; });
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
    out.push({ pick: v, choice: host.data.host.choice, refused: host.data.host.refused && host.data.host.refused.line, level: row('level').value, which: row('which').options.map(function (o) { return [o.v, o.label]; }), of: c._L().stepGroups[1].note(), used: rows.filter(function (q) { return q.name === 'Its windows'; })[0].text,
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
host.dispose();
process.exit(failed ? 1 : 0);
