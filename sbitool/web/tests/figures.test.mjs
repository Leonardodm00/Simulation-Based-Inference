/* figures.test.mjs -- the pictures of an export without a browser (web/host/figures.js; specs/SPEC.md 96.6, T96i): a
 * small page in the pages' format, a stand-in server, a stub canvas; and what they need of the runtime (scope, adapter,
 * instantiate, a style sheet whose comment names a tag). Run: node figures.test.mjs. Pure ASCII, LF only. */

import assert from 'node:assert/strict';
import { drawFigures, panels, stepsOf, lackingLine, SIZE, SCALE } from '../host/figures.js';
import { instantiate, adapterOf, parsePage, mount } from '../runtime.js';
import { problemOf } from '../api.js';
import { Document } from './dom_stub.mjs';

let failed = 0;
async function check(name, f) {
  try { const m = await f(); console.log('PASS figures/' + name + (m ? ': ' + m : '')); }
  catch (e) { failed++; console.log('FAIL figures/' + name + ': ' + String(e && e.stack || e).split('\n').slice(0, 5).join(' | ')); }
}

const PAGE = '<x-dc><helmet><style>/* put in the <style> of the page */ .a > .b{color:red}</style></helmet><p>{{ n }}</p></x-dc>\n' +
  '<script type="text/plain" data-dc-adapt>\nvar kitAdapt = { engine: "t", layout: "t", section: "t", subject: function (c) { return { subject: c.subj }; }, data: function () { return {}; }, result: function (s, r) { return r.summary; } };\n</script>\n' +
  '<script type="text/x-dc" data-dc-script data-props=\'{"k":{"default":4}}\'>\nvar L = KIT_HOST.layout({ params: [], presets: [], steps: [{ id: "a", needs: [] }, { id: "b", needs: ["a"] }, { id: "c", needs: [] }],\n' +
  '  panels: [{ id: "one", title: "One", step: "b" }, { id: "fed", title: "Fed", feeds: ["c", "a"] }, { id: "none", title: "None" }, { id: "bad", title: "Bad", step: "a" }] }, { patch: function () {} });\n' +
  'class Component extends DCLogic { constructor(p) { super(p); this.state = { r: KIT_HOST.initial().results, n: 0 }; }\n' +
  '  renderVals() { this.drew = (this.drew || 0) + 1; return { n: this.state.n + this.props.k }; }\n' +
  '  kitFigure(id, o) { if (id === "bad") throw new Error("no such drawing"); var R = this.state.r["b/r"] || {}; if (id === "one" && !("b" in R)) return null; return { width: o.w * o.scale, height: o.h * o.scale, toBlob: function (f, t) { f({ type: t, of: id, read: Object.keys(R) }); } }; } }\n</script>\n';

function api(W) {
  const D = function (s) { return W.digests[s] || null; };
  const A = { 'project.recordings': [{ subject: 'b/r', name: 'r', label: 'b', adapter: 'x' }], 't.steps': ['a', 'b', 'c'].map(function (i) { return { id: i, name: i.toUpperCase(), subject: 'recording' }; }), 'config.params': [], 'config.values': {}, 'config.stored': {} };
  return { problemOf: problemOf, serverState: function () { return 'up'; }, onServer: function () { return function () {}; },
    project: async function () { return { project: { name: 'p', folder: '/p', route: 'local', settings: { layer: 'guided', explanations: false, motion: true, palette: 'rose' }, model: { path: null, found: false }, sources: { recordings: [], simulations: [] } } }; },
    call: async function (e, m, a) { if (m === 'read') return D(a.step) && { digest: D(a.step), params: {}, route: 'local', summary: { s: a.step }, arrays: {} }; if (!((e + '.' + m) in A)) throw new Error(e + '.' + m); return A[e + '.' + m]; },
    newUpload: async function () { return 'u1'; }, putUpload: async function (id, name, bytes, drawn) { W.sent.push([id, name, bytes, drawn]); } };
}
const fig = function (panel, digests, layout) { return { name: (layout || 't') + '/b/r/' + panel, layout: layout || 't', subject: 'b/r', panel: panel, digests: digests }; };
const source = async function (l) { return l === 'gone' ? null : PAGE; };

await check('the runtime: scope, adapter, a component without a document, raw style text', function () {
  const H = { layout: function (L) { this.L = L; return L; }, initial: function () { return { results: {} }; } }, c = instantiate(PAGE, {}, { KIT_HOST: H });
  assert.deepEqual([c.props.k, c.drew, H.L.steps.length, adapterOf(PAGE).engine], [4, 1, 3, 't']);
  let told = 0; c.setState({ n: 2 }, function () { told = this.state.n; }); c.setState(function (s) { return { n: s.n + 1 }; });
  assert.deepEqual([c.state.n, told, c.renderVals().n], [3, 2, 7]);
  assert.throws(function () { instantiate(PAGE, {}); }, ReferenceError);
  assert.equal(adapterOf(PAGE.replace('data-dc-adapt', 'data-x')), null); assert.ok(parsePage(PAGE).script.indexOf('kitAdapt') < 0);
  const doc = new Document(), h = mount(PAGE, doc.body, {}, { KIT_HOST: H });
  assert.equal(doc.head.find(function (e) { return e.localName === 'style'; }).textContent, '/* put in the <style> of the page */ .a > .b{color:red}');
  h.unmount();
  return 'KIT_HOST in the page\'s scope only; setState at once; the sheet whole';
});
await check('the panels and the steps they read', async function () {
  const L = { steps: [{ id: 'a' }, { id: 'b', needs: ['a'] }, { id: 'c', needs: [] }] };
  assert.deepEqual([stepsOf(L, { step: 'b' }), stepsOf(L, { feeds: ['c', 'b'] }), stepsOf(L, {})], [['a', 'b'], ['a', 'b', 'c'], []]);
  const got = await panels({ api: api({ digests: {} }), source: async function (l) { return l === 'embeddings' ? PAGE : null; } });
  assert.deepEqual(got, { embeddings: [{ id: 'one', title: 'One', step: 'b' }, { id: 'fed', title: 'Fed', step: 'c' }, { id: 'bad', title: 'Bad', step: 'a' }] });
  return 'fed by two: the later one; a panel of no step left out; a layout without a page left out';
});
await check('T96i names, sizes and digests', async function () {
  const W = { digests: { a: 'da', b: 'db' }, sent: [] }, told = [];
  const r = await drawFigures({ api: api(W), source: source, onProgress: function (p) { told.push([p.done, p.total]); }, plan: { figures: [fig('one', { 't:b': 'db' }), fig('fed', { 't:a': 'da' }), fig('bad', { 't:a': 'da' }), fig('zz', {}), fig('one', {}, 'gone')] } });
  assert.deepEqual(W.sent.map(function (s) { return [s[0], s[1], s[2].type, s[2].read, s[3]]; }), [['u1', 't/b/r/one', 'image/png', ['a', 'b'], { 't:a': 'da', 't:b': 'db' }], ['u1', 't/b/r/fed', 'image/png', ['a'], { 't:a': 'da' }]]);
  assert.deepEqual([r.upload, r.sent, r.missing.map(function (m) { return m.line; })], ['u1', 2, ['no such drawing', 'the layout has no panel "zz"', 'this layout has no page yet']]);
  assert.deepEqual([told[0], told.at(-1), SIZE.w * SCALE], [[0, 5], [5, 5], 1920]);
  W.sent = []; W.digests = { a: 'da' };
  assert.deepEqual((await drawFigures({ api: api(W), source: source, plan: { figures: [fig('one', {})] } })).missing, [{ name: 't/b/r/one', line: 'its step has no result' }]);
  return 'each picture says every record that was read for it';
});
await check('another digest, and a cancel', async function () {
  const W = { digests: { a: 'new', b: 'db' }, sent: [] };
  await assert.rejects(drawFigures({ api: api(W), source: source, plan: { figures: [fig('bad', { 't:a': 'old' })] } }), function (e) { return e.name === 'The result changed' && e.upload === 'u1'; });
  assert.equal(W.sent.length, 0);
  let n = 0; const r = await drawFigures({ api: api(W), source: source, cancelled: function () { return n++ > 0; }, plan: { figures: [fig('one', {}), fig('one', {})] } });
  assert.deepEqual([r.cancelled, r.sent], [true, 1]);
  return 'stops at "The result changed"; stops between two pictures';
});
await check('H-f what a panel also reads: read when it is there, said in the picture when not', async function () {
  const P = PAGE.replace('title: "One", step: "b" }', 'title: "One", step: "b", reads: ["c"] }').replace('{ patch: function () {} }', '{ patch: function () {}, state: function () { return { params: {}, C: { surface: "white", muted: "grey" } }; } }'), src = async function () { return P; };
  const drawn = [], W = { digests: { a: 'da', b: 'db', c: 'dc' }, sent: [] };
  await drawFigures({ api: api(W), source: src, plan: { figures: [fig('one', { 't:b': 'db' })] } });
  assert.deepEqual([W.sent[0][2].read, W.sent[0][3]], [['a', 'b', 'c'], { 't:a': 'da', 't:b': 'db', 't:c': 'dc' }]);
  globalThis.document = { createElement: function () { const c = { getContext: function () { return { fillRect: function () {}, drawImage: function () {}, setTransform: function () {}, fillText: function (t, x, y) { drawn.push([t, x, y]); } }; }, toBlob: function (f, t) { f({ type: t, w: c.width, h: c.height }); } }; return c; } };
  try { W.digests = { a: 'da', b: 'db' }; W.sent = []; const r = await drawFigures({ api: api(W), source: src, plan: { figures: [fig('one', { 't:b': 'db' })] } }); assert.deepEqual(r.missing, []); } finally { delete globalThis.document; }
  assert.deepEqual([drawn, W.sent[0][2], W.sent[0][3]], [[['Drawn without C: not run', 10, 611]], { type: 'image/png', w: 1920, h: 1244 }, { 't:a': 'da', 't:b': 'db' }]);
  assert.equal(lackingLine({}, [{ step: 'c', name: 'C' }]), '');
  return drawn[0][0];
});
await check('a panel without a step', async function () {
  const o = { api: api({ digests: {} }), source: async function (l) { asked.push(l); return l === 'embeddings' ? PAGE : null; } }, asked = [];
  assert.deepEqual((await panels(Object.assign({ stepless: true, layouts: ['embeddings'] }, o))).embeddings.filter(function (p) { return !p.step; }), [{ id: 'none', title: 'None', step: null }]); assert.deepEqual(asked, ['embeddings']);
  const W = { digests: { a: 'da' }, sent: [] }; assert.deepEqual((await drawFigures({ api: api(W), source: source, plan: { figures: [fig('none', {})] } })).missing, []);
  assert.deepEqual([W.sent[0][1], W.sent[0][2].read, W.sent[0][3]], ['t/b/r/none', [], {}]);
  const none = async function () { return PAGE.replace('if (id === "bad")', 'if (id === "none") return null; if (id === "bad")'); }; assert.equal((await drawFigures({ api: api(W), source: none, plan: { figures: [fig('none', {})] } })).missing[0].line, 'it has nothing to draw');
  return 'drawn from no record; listed on demand';
});
await check('the list of the panels: no layout\u2019s data, no recording', async function () {
  const o = { source: async function (l) { return l === 'embeddings' ? PAGE : null; } }, bare = api({ digests: {} }), call = bare.call; bare.call = async function (e, m, a) { return m === 'recordings' ? [] : call(e, m, a); };
  assert.deepEqual(await panels({ api: bare, source: o.source }), {});
  await assert.rejects(panels({ api: bare, source: async function () { return PAGE.replace('engine: "t"', 'engine: "x"'); } }));
  const P = PAGE.replace('data: function () { return {}; }', 'extra: [["t", "training", {}]], data: function (p, e) { return { got: e[0] }; }'), asks = [], quiet = api({ digests: { a: 'da' } }), ask = quiet.call; quiet.call = async function (e, m, a) { if (m === 'training') { asks.push(m); return 1; } return ask(e, m, a); };
  await panels({ api: quiet, source: async function () { return P; }, layouts: ['embeddings'] }); assert.equal(asks.length, 0);
  await drawFigures({ api: Object.assign({}, quiet, { newUpload: async function () { return 'u'; }, putUpload: async function () {} }), source: async function () { return P; }, plan: { figures: [fig('fed', { 't:a': 'da' })] } }); assert.equal(asks.length, 1);
  return 'left out without a recording; asked for when a picture is drawn, once';
});
await check('H-c a picture\u2019s live data; H-g the arrays its panels name', async function () {
  const P = PAGE.replace('data: function () { return {}; }', 'live: { v: { engine: "t", method: "v", panels: ["one"], args: function (c) { return c.S && { w: c.size("one").w }; } } }, arrays: { b: function (p) { asked.push(p); return []; } }, data: function () { return {}; }')
    .replace('{ patch: function () {} }', '{ patch: function () {}, state: function () { return { params: {} }; } }').replace('read: Object.keys(R)', 'read: KIT_HOST.data.v'), W = { digests: { a: 'da', b: 'db', c: 'dc' }, sent: [] }, A = api(W), plain = A.call, src = async function () { return P; };
  globalThis.asked = []; let refuse = false;
  A.call = async function (e, m, a) { if (m !== 'v') return plain(e, m, a); if (refuse) throw { status: 400, error: 'x', problem: { name: 'V', line: 'no view', what: 'w', key: null } }; return a; };
  await drawFigures({ api: A, source: src, plan: { figures: [fig('one', { 't:b': 'db' }), fig('fed', {})] } });
  assert.deepEqual([W.sent.map(function (s) { return s[2].read; }), globalThis.asked[0]], [[{ w: SIZE.w }, null], ['one', 'fed']]);
  refuse = true; const r = await drawFigures({ api: A, source: src, plan: { figures: [fig('one', { 't:b': 'db' }), fig('fed', {})] } }); delete globalThis.asked;
  assert.deepEqual([r.sent, r.missing], [1, [{ name: 't/b/r/one', line: 'no view' }]]);
  return 'awaited at the picture\u2019s width; refused: the picture is missing with that line';
});
process.exit(failed ? 1 : 0);
