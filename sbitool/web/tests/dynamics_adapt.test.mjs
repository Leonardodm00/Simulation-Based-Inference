/* dynamics_adapt.test.mjs -- the Neuronal dynamics page's adapter on a real server's records, without a browser (specs/SPEC.md
 * block 99, T99c to T99f). Started by test_smoke_tool_page_dynamics.py, which writes the project and compares the values.
 *
 * Run: node dynamics_adapt.test.mjs CONFIG.json     CONFIG {mode, port, token, page, kitCheck, subject, problems, out}
 *   mode "values"    opens the page's host on the server, reads every saved record through it, writes to `out` the values the
 *                    layout is given (arrays as hex of their little-endian float64), the rows, the steps, the host's errors
 *   mode "panels"    every panel of the page drawn on a stand-in canvas in the four layers, as the project stands (before
 *                    Processing, after Detection, without or with results), and once more with each array of the records away
 *   mode "problems"  each entry of `problems` {name, set, fix, gone}: the values set through the page, the engine's problem
 *                    with the layout's fixes, the fix taken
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
  try { const m = await f(); console.log('PASS dynamics/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL dynamics/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 6).join(' | ')); }
}
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
async function until(f, what) { for (let i = 0; i < 400; i++) { if (f()) return; await sleep(25); } throw new Error('timed out: ' + what); }
const hex = function (a) { const b = Float64Array.from(a); return Buffer.from(b.buffer).toString('hex'); };

const adapt = adapterOf(readFileSync(cfg.page, 'utf8')), store = newStore(api);
const host = await createKitHost({ api: api, layout: 'dynamics', adapt: adapt, store: store, names: { dynamics: 'Neuronal dynamics' } });
const F = K.load(cfg.page, { host: host }), c = F.mk({}), KEY = cfg.subject;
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
/** What the page shows of a panel: its picture's calls, and either the reason of an empty one or its words. */
function shown(p) {
  const r = recorder(), n = (c._cbErr || []).length, drawn = c._paint(r.ctx, p.id, { w: 520, h: 420 }, c._S(p.id)), none = c._none(p.id), st = c._status(p.id);
  const info = c._infoParts(p.id)[0], words = JSON.stringify([c._legendOf(p.id), c._hits[p.id], info.tour === 'info-result' ? info.paras : null, st]);
  assert.equal((c._cbErr || []).length, n, p.id + ': ' + (c._cbErr || [])[n]);
  const at = BAD.exec(r.log.join() + words);
  assert.ok(!at, p.id + ': a missing value is drawn: ' + (at && at.input.slice(Math.max(0, at.index - 80), at.index + 40)));
  return { drawn: drawn && r.log.length > 10, none: none && none.reason, status: st && st.kind, pic: r.log.join('\n'), all: r.log.join('\n') + words };
}
const panels = function () { return c._L().panels; };

if (cfg.mode === 'values') {
  const D = host.data.rec[KEY], R = c._results(), o = { errors: host.errors, steps: c._L().steps.map(function (s) { return { id: s.id, name: s.name, needs: s.needs }; }), rows: c._L().params.map(function (q) { return { id: q.id, key: q.key, kind: q.kind, range: q.range, step: q.step, default: q.default, unit: q.unit, name: q.name }; }),
    waiting: {}, subjects: c._L().topbar.subject.options };
  Object.keys(host.records[KEY] || {}).forEach(function (s) { o.waiting[s] = Object.keys(host.records[KEY][s].waiting); });
  o.rec = Object.assign({}, D, { trains: null, activity: D.activity && hex(D.activity) }); o.trains = {}; Object.keys(D.trains || {}).forEach(function (e) { o.trains[e] = hex(D.trains[e]); });
  if (R.rates) o.rates = Object.assign({}, R.rates, { t: hex(R.rates.t), pop: hex(R.rates.pop), kinds: [R.rates.t.constructor.name, Array.isArray(R.rates.ids)] });
  if (R.pca) { const P = R.pca; o.pca = Object.assign({}, P, { Y: P.Y.map(hex), V: P.V.map(hex), lam: hex(P.lam), F: hex(P.F), views: P.Y[0].buffer === P.Y[P.Y.length - 1].buffer }); }
  o.state = {}; panels().forEach(function (p) { const q = shown(p); o.state[p.id] = [q.drawn, q.none, q.status]; });
  const show = function (id) { return (c._infoParts(id)[0].paras || []).map(function (p) { return p.segs.map(function (s) { return s.t === undefined ? (s.kids || []).map(function (x) { return x.t; }).join('') : s.t; }).join(''); }).join(' '); };
  o.says = {}; panels().forEach(function (p) { o.says[p.id] = c._infoParts(p.id)[0].tour === 'info-result' ? show(p.id) : null; });
  o.data = c._L().railPages[0].rows(c._S());
  writeFileSync(cfg.out, JSON.stringify(o));
  console.log('PASS dynamics/values: written');
}

if (cfg.mode === 'panels') {
  const out = {};
  await check('every panel in the four layers', function () {
    let n = 0;
    ['guided', 'standard', 'expert', 'author'].forEach(function (layer) { c.setState({ layer: layer }); F.render(c); panels().forEach(function (p) { const dims = p.view ? [1, 2, 3] : [0]; dims.forEach(function (d) { if (d > ((c._results().pca || {}).nk || 3)) return; if (d) { const q = Object.assign({}, c._st().dims); q[p.id] = d; c.setState({ dims: q }); } const s = shown(p); out[p.id] = [s.drawn, s.none, s.status]; n++; }); }); });
    c.setState({ more: { activity: { show: 'rate' } } }); out.rate = (function (s) { return [s.drawn, s.none, s.status]; })(shown(c._P('activity'))); c.setState({ more: {} });
    assert.equal((c._cbErr || []).length, 0, String((c._cbErr || [])[0])); assert.deepEqual(host.errors, []);
    return n + ' drawings';
  });
  // the raster stands without the arrays of the rates' curve; only its sentence goes
  await check('each array of the records away in turn', async function () {
    if (!saved.length) return 'no record';
    let empty = 0, same = 0; const full = {}; panels().forEach(function (p) { full[p.id] = shown(p); });
    const recs = {}; for (const s of saved) recs[s] = await readRecord({ api: api, cache: store.cache, engine: 'dynamics', layout: 'dynamics', subject: KEY, step: s, names: adapt.arrays[s] });
    for (const s of saved) for (const name of adapt.arrays[s]) {
      const cut = {}, V = {}, W = {}; saved.forEach(function (q) { cut[q] = Object.assign({}, recs[q].arrays); }); delete cut[s][name];
      saved.forEach(function (q) { V[q] = adapt.result(q, recs[q], cut[q], V, {}); }); W[KEY] = V; { const ran = {}; ran[KEY] = host._ranAll(); c.kitPatch({ results: W, ran: ran }); }
      panels().forEach(function (p) { const q = shown(p); if (q.none) { empty++; assert.ok(!q.drawn && q.none.length > 20); } else { same++; const k = p.id === 'activity' ? 'pic' : 'all'; assert.ok(q[k] === full[p.id][k], p.id + ' without ' + s + '.' + name); } });
    }
    assert.ok(saved.length < 2 || empty > 10, String(empty)); return empty + ' empty with their reason, ' + same + ' unchanged';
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
    const fix = p.fixes[q.fix]; assert.ok(fix && fix.patch, JSON.stringify(p.fixes)); await put(fix.patch);
    assert.ok(!now().some(function (x) { return x.name === q.name; }), 'the fix did not remove it: ' + JSON.stringify(now()));
    const back = {}; Object.keys(q.back).forEach(function (k) { back[rowOf[k]] = q.back[k]; }); await put(back); assert.deepEqual(now(), []);
    return p.line + ' -> ' + fix.label;
  });
  writeFileSync(cfg.out, JSON.stringify(out));
}
host.dispose();
process.exit(failed ? 1 : 0);
