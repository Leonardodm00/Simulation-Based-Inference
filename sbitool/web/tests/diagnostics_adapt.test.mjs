/* diagnostics_adapt.test.mjs -- the Network diagnostics page's adapter and panels without a browser (specs/SPEC.md block 100,
 * T100c to T100f), against a real server that holds records written by the real engine. The Python suite
 * (sbitool/tests/test_smoke_tool_page_diagnostics.py) starts the server, runs this and compares what it writes with the records.
 *
 * Run: node diagnostics_adapt.test.mjs CONFIG.json
 *   CONFIG {base, token, page (the built page), out}
 * Writes {values, data, layout, errors, drawn, recorded}: the value of every step as the drawings get it, its numbers as JSON has
 * them (NaN and the infinities as text); a typed array as {shape, v}; recorded: what diagnostics_kit_check.mjs reads.
 * Prints PASS / FAIL lines.
 * Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
globalThis.sessionStorage = { getItem: function () { return cfg.token; }, setItem: function () {} };
const real = fetch; let refs = 0;
globalThis.fetch = function (p, o) { if (String(p).indexOf('/api/array') === 0) refs++; return real(cfg.base + p, o); };
const api = await import('../api.js'), { createStillHost, newStore, kitProblem } = await import('../host/kit_host.js'), { instantiate, adapterOf } = await import('../runtime.js');

const text = readFileSync(cfg.page, 'utf8'), adapt = adapterOf(text), out = { values: {}, drawn: {}, asks: [null, {}].map(function (m) { return adapt.extra[0][2]({ model: m }); }) };
let failed = 0;
async function check(name, f) {
  try { const m = await f(); console.log('PASS diagnostics/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL diagnostics/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 6).join(' | ')); }
}
function plain(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : String(v);
  if (ArrayBuffer.isView(v)) return { shape: v.shape, v: Array.from(v, plain) };
  if (Array.isArray(v)) return v.map(plain);
  if (v && typeof v === 'object') { const o = {}; Object.keys(v).forEach(function (k) { o[k] = plain(v[k]); }); return o; }
  return v;
}
const STEPS = ['heldout', 'coverage', 'sbc', 'tarp', 'recovery', 'contraction', 'local', 'logprob', 'spectrum', 'embedding', 'info', 'replicate'];
const PANELS = ['coverage', 'sbcgrid', 'sbc', 'tarp', 'recovery', 'contraction', 'logprob', 'local', 'curves', 'trials', 'spectrum', 'embedding', 'info', 'replicate'];
const open = function (steps, ad) { return createStillHost({ api: api, layout: 'diagnostics', adapt: ad || adapt, store: newStore(api), names: {}, subject: null, steps: steps, digests: {}, panels: PANELS }); };
// what a panel puts on a canvas, and what it says
function look(c, pid) {
  const log = [], said = [], t = { kitAxes: [], font: '10px x' };
  const ctx = new Proxy(t, { get: function (o, k) { if (k in o) return o[k]; if (k === 'measureText') return function (s) { return { width: 6 * String(s).length }; }; if (k === 'createLinearGradient') return function () { return { addColorStop: function () {} }; };
    return function () { log.push(k); if (k === 'fillText') said.push(String(arguments[0])); }; }, set: function (o, k, v) { o[k] = v; return true; } });
  const was = (c._cbErr || []).length, ok = c._paint(ctx, pid, { w: 640, h: 360 }, c._S(pid)), st = c._status(pid);
  return { ok: ok, calls: log.length, said: said.join(' '), axes: t.kitAxes.length, status: st && [st.kind, st.reason], legend: c._legendOf(pid).map(function (q) { return q.name; }), info: JSON.stringify(c._infoParts(pid)), err: (c._cbErr || []).slice(was) };
}
const page = function (host) { return instantiate(text, {}, { KIT_HOST: host }); };

let H = null;
await check('T100c, T100d the page opens on the records; every step in the layout\'s form', async function () {
  H = await open(STEPS);
  const c = page(H), L = H.L;
  STEPS.forEach(function (s) { if (H.results._[s]) out.values[s] = plain(H.results._[s]); });
  out.data = plain({ model: H.data.model, embeddingDim: H.data.embeddingDim, training: H.data.training, search: H.data.search, card: H.data.card, simulations: H.data.simulations });
  out.layout = { steps: L.steps.map(function (s) { return [s.id, s.name, s.needs]; }), params: L.params.map(function (q) { return [q.id, q.key, q.default, q.fixed || null]; }) };
  out.errors = H.errors; out.refs = refs;
  out.recorded = { data: out.data, project: plain(H.project), results: out.values, params: L.params.map(function (q) { const r = { id: q.id }; ['kind', 'range', 'step', 'stepOnly', 'default', 'unit', 'none_at', 'fixed', 'options', 'key', 'display'].forEach(function (k) { if (q[k] !== undefined) r[k] = q[k]; }); return r; }) };
  out.layout.stages = L.views.stages.map(function (g) { return [g.id, g.name, g.steps, g.check || null, g.next]; }); out.layout.held = L.steps.map(function (s) { return [s.id, s.params, s.card || null]; });
  assert.equal(c._phase(), 'results');
  L.steps.forEach(function (s) { assert.ok(!s.compute && typeof s.run === 'function', s.id); });
  assert.ok(!L.example && !L.tourDo.exOver && !L.opened);
  ['guided', 'standard', 'expert', 'author'].forEach(function (layer) { c.setState({ layer: layer });
    ['class', 'param'].forEach(function (by) { c.setState({ more: { embedding: { by: by } } }); PANELS.forEach(function (p) { const q = look(c, p); assert.deepEqual(q.err, [], p); assert.ok(!/\b(null|undefined|NaN)\b/.test((q.status || []).join(' ') + q.legend.join(' ') + q.info.replace(/null replicates/g, '')), p + ' ' + layer + ': ' + q.info); if (layer === 'author') out.drawn[p + '/' + by] = q; }); }); });
  out.rows = c._L().railPages[0].rows(c._S()); out.cardRows = plain(c._L().cards[0].rows(c._S()).filter(function (r) { return r.text; }));
  return STEPS.filter(function (s) { return out.values[s]; }).length + ' records, ' + refs + ' arrays by reference';
});
await check('T100d what Run would do when only the held-out set is there', async function () {
  out.runList = page(await open(['heldout']))._runList();
  return out.runList.length + ' steps';
});
await check('T100e every panel before anything and after each step: no throw', async function () {
  let n = 0;
  for (let k = 0; k <= STEPS.length; k++) { const c = page(await open(STEPS.slice(0, k))); c.setState({ layer: 'author' });
    PANELS.forEach(function (p) { const q = look(c, p), step = c._P(p).step; n++; assert.deepEqual(q.err, [], p); if (step && STEPS.indexOf(step) >= k) assert.ok(!q.ok && q.axes === 0 && !q.legend.length, p + ' drawn without its record'); }); }
  return n + ' drawings';
});
await check('T100e a record without its arrays: empty, with the reason, never a number', async function () {
  const bare = Object.assign({}, adapt, { result: function (step, record) { return adapt.result(step, record, {}); } }), c = page(await open(STEPS, bare)), told = [];
  c.setState({ layer: 'author' });
  PANELS.filter(function (p) { return c._P(p).step && c._P(p).step in c._results(); }).forEach(function (p) { const q = look(c, p); assert.deepEqual(q.err, [], p); assert.ok(!q.ok && q.axes === 0 && /^Nothing to draw: missing or not defined: /.test(q.said) && q.said === q.status[1] && q.status[0] === 'notrun', p + ': ' + q.said + ' / ' + q.status); told.push(p); });
  return told.length + ' panels';
});
await check('an older record: no bin_prob, no class_parameter', async function () {
  const old = Object.assign({}, adapt, { result: function (step, record, a) { const s = Object.assign({}, record.summary); delete s.bin_prob; delete s.class_parameter; return adapt.result(step, Object.assign({}, record, { summary: s }), a); } }), c = page(await open(STEPS, old));
  c.setState({ layer: 'author' });
  const have = ['sbc', 'local', 'embedding'].filter(function (p) { return p in c._results(); });
  have.forEach(function (p) { const q = look(c, p); assert.deepEqual(q.err, []); assert.ok(q.ok, p); });
  if (have.indexOf('embedding') >= 0) assert.ok(look(c, 'embedding').legend.every(function (t) { return /^class \d+$/.test(t); }));
  return have.join(', ') + ' drawn; the classes by their numbers, no expected count';
});
await check('T100f the engine\'s problems get the layout\'s fixes', async function () {
  const got = await api.call('diagnostics', 'problems', { subject: null }), ids = H.rowIds(), found = got.map(function (p) { return kitProblem(p, ids); });
  // the layout's own function, which the host asks for `why` and `fixes`: a page whose host leaves the layout as it is
  const bare = { data: H.data, project: H.project, colors: function () {}, layout: function (L) { return L; } }, c = page(bare), S = Object.assign({}, c._S(), { params: H._shownAll() }), own = c._L().problems(S, found);
  out.problems = got; out.fixes = own.map(function (q) { return { id: q.id, why: q.why, fixes: q.fixes }; });
  own.forEach(function (q) { assert.ok(found.some(function (p) { return p.id === q.id; }), q.id); });
  return found.map(function (q) { return q.id; }).join(', ') || 'no problem here';
});
writeFileSync(cfg.out, JSON.stringify(out));
process.exit(failed ? 1 : 0);
