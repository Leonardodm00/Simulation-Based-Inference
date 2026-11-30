/* runtime.test.mjs -- unit checks of runtime.js on the DOM stand-in (specs/SPEC.md block 51, test part 1):
 * the holes, sc-if, sc-for, the positional diff that keeps DOM nodes, events, batched setState, refs, the
 * lifecycle, setProps, a page given as source text (helmet, data-props), two mounts on one document.
 * Run: node sbitool/web/tests/runtime.test.mjs   (prints PASS / FAIL lines; exit 1 on a failure)
 * Pure ASCII, LF only. */

import { Document, Event, serialize } from './dom_stub.mjs';
import { mount, DCLogic, app, parsePage, decodeEntities } from '../runtime.js';

const results = [];
async function check(name, fn) {
  try { const detail = await fn(); results.push(['PASS', name, detail || '']); }
  catch (err) { results.push(['FAIL', name, err && err.stack ? err.stack.split('\n').slice(0, 4).join(' | ') : String(err)]); }
}
function eq(a, b, what) { if (a !== b) throw new Error((what || 'value') + ': expected ' + JSON.stringify(b) + ', got ' + JSON.stringify(a)); }
function ok(c, what) { if (!c) throw new Error(what); }
const tick = function () { return new Promise(function (r) { setTimeout(r, 0); }); };
function text(n) { return n.textContent; }

function host() { const d = new Document(); const el = d.createElement('div'); d.body.appendChild(el); return { doc: d, el: el }; }

await check('holes', async function () {
  const h = host();
  const missing0 = app.missing['nope.deep'] || 0;
  class C extends DCLogic { renderVals() { return { a: { b: { c: 'deep' } }, n: 3, t: true, cls: 'x y' }; } }
  mount({ markup: '<p class="{{ cls }}" data-n="{{ n }}">{{ a.b.c }}|{{ n }}|{{ t }}|{{ 7 }}|{{ nope.deep }}|&amp;&#x3bc;&middot;</p>', Component: C }, h.el, {});
  const p = h.el.find(function (e) { return e.localName === 'p'; });
  eq(p.getAttribute('class'), 'x y', 'class hole');
  eq(p.getAttribute('data-n'), '3', 'a number in an attribute');
  eq(text(p), 'deep|3||7||&\u03bc\u00b7', 'text holes (true renders as nothing; entities decoded)');
  eq(app.missing['nope.deep'], missing0 + 1, 'missing hole counted');
  eq(decodeEntities('a&lt;b&#65;&unknownentity;'), 'a<bA&unknownentity;', 'decodeEntities without a DOM');
  return 'dotted, number, literal, missing (counted), entities';
});

await check('sc-if and sc-for with the diff keeping nodes', async function () {
  const h = host();
  let inst;
  class C extends DCLogic {
    constructor(p) { super(p); this.state = { show: true, items: ['a', 'b', 'c'] }; inst = this; }
    renderVals() { return { show: this.state.show, items: this.state.items.map(function (s) { return { s: s }; }) }; }
  }
  mount({ markup: '<div><b>head</b><sc-if value="{{ show }}" hint-placeholder-val="{{ true }}"><i>shown</i></sc-if><ul><sc-for list="{{ items }}" as="it" hint-placeholder-count="3"><li>{{ it.s }}</li></sc-for></ul><u>tail</u></div>', Component: C }, h.el, {});
  const div = h.el.find(function (e) { return e.localName === 'div'; });
  eq(text(div), 'headshownabctail', 'first render');
  const ul = div.find(function (e) { return e.localName === 'ul'; });
  const li0 = ul.find(function (e) { return e.localName === 'li'; }), b = div.find(function (e) { return e.localName === 'b'; });
  inst.setState({ show: false, items: ['a', 'b', 'c', 'd', 'e'] });
  await tick();
  eq(text(div), 'headabcdetail', 'sc-if off, list grown');
  ok(ul.find(function (e) { return e.localName === 'li'; }) === li0, 'the first li is the same node after the update');
  ok(div.find(function (e) { return e.localName === 'b'; }) === b, 'a sibling is the same node');
  inst.setState({ show: true, items: ['z', 'y'] });
  await tick();
  eq(text(div), 'headshownzytail', 'sc-if on again, list shrunk, order kept');
  ok(ul.find(function (e) { return e.localName === 'li'; }) === li0, 'still the same first li (text patched)');
  eq(ul.findAll(function (e) { return e.localName === 'li'; }).length, 2, 'two items');
  const u = div.childNodes.filter(function (c) { return c.nodeType === 1; }).map(function (c) { return c.localName; }).join(',');
  eq(u, 'b,i,ul,u', 'element order');
  return '3 -> 5 -> 2 items, sc-if off/on, nodes kept, order kept';
});

await check('events, batched setState, lifecycle', async function () {
  const h = host();
  const log = [];
  class C extends DCLogic {
    constructor(p) { super(p); this.state = { n: 0 }; const self = this; this.inc = function () { self.setState({ n: self.state.n + 1 }); self.setState(function (s) { return { n: s.n + 10 }; }, function () { log.push('cb ' + self.state.n); }); }; }
    componentDidMount() { log.push('mount'); }
    componentDidUpdate(pp, ps) { log.push('update ' + ps.n + '->' + this.state.n); }
    renderVals() { return { n: this.state.n, inc: this.inc }; }
  }
  mount({ markup: '<button type="button" onClick="{{ inc }}">{{ n }}</button>', Component: C }, h.el, {});
  const btn = h.el.find(function (e) { return e.localName === 'button'; });
  const r0 = app.renders;
  btn.dispatchEvent(new Event('click'));
  eq(text(btn), '0', 'not yet re-rendered (batched in a microtask)');
  await tick();
  eq(text(btn), '11', 'both updates applied');
  eq(app.renders - r0, 1, 'one render for two setState calls');
  eq(log.join(';'), 'mount;update 0->11;cb 11', 'lifecycle order');
  return 'click -> 2 setState -> 1 render; mount, update(prevState), callback';
});

await check('refs', async function () {
  const h = host();
  const calls = [];
  let inst;
  class C extends DCLogic {
    constructor(p) { super(p); inst = this; this.state = { on: true, k: 0 }; this.r = function (el) { calls.push(el ? el.localName : null); }; }
    renderVals() { return { on: this.state.on, k: this.state.k, r: this.r }; }
  }
  const hd = mount({ markup: '<div><sc-if value="{{ on }}" hint-placeholder-val="{{ true }}"><canvas ref="{{ r }}" data-k="{{ k }}"></canvas></sc-if></div>', Component: C }, h.el, {});
  eq(calls.join(','), 'canvas', 'called once with the element');
  inst.setState({ k: 1 }); await tick();
  eq(calls.join(','), 'canvas', 'not called again with a stable function');
  inst.setState({ on: false }); await tick();
  eq(calls.join(','), 'canvas,', 'called with null when the element leaves');
  inst.setState({ on: true }); await tick();
  hd.unmount();
  eq(calls.join(','), 'canvas,,canvas,', 'mounted again, then null at unmount');
  return 'ref(el) once, ref(null) on leaving and at unmount';
});

await check('page source: helmet, data-props, logic, setProps, unmount', async function () {
  const h = host();
  const src = '<x-dc><helmet><link rel="stylesheet" href="https://fonts.example.org/x.css"><style>.q{color:red}</style></helmet>' +
    '<div class="q" data-layer="{{ layer }}" data-pal="{{ palette }}">{{ seen }}</div></x-dc>\n' +
    "<script type=\"text/x-dc\" data-dc-script data-props='{\"layer\":{\"editor\":\"enum\",\"default\":\"guided\"},\"palette\":{\"default\":\"rose\"},\"$preview\":{\"default\":1}}'>\n" +
    'class Component extends DCLogic { constructor(p) { super(p); this.state = { seen: "" }; }\n' +
    '  componentDidUpdate(pp) { if (pp.layer !== this.props.layer) this.setState({ seen: pp.layer + ">" + this.props.layer }); }\n' +
    '  componentWillUnmount() { globalThis.__unmounted = true; }\n' +
    '  renderVals() { return { layer: this.props.layer, palette: this.props.palette, seen: this.state.seen }; } }\n</script>\n';
  const parts = parsePage(src);
  ok(parts.markup.indexOf('helmet') < 0 && parts.schema.layer.default === 'guided', 'parsePage');
  const w0 = app.warnings.length, m0 = app.mounted;
  const hd = mount(src, h.el, { palette: 'teal' });
  const div = h.el.find(function (e) { return e.localName === 'div'; });
  eq(div.getAttribute('data-layer'), 'guided', 'default from data-props');
  eq(div.getAttribute('data-pal'), 'teal', 'props over the defaults');
  ok(!('$preview' in hd.instance.props), '$ keys skipped');
  eq(h.doc.head.childNodes.length, 1, 'the style moved to the head, the foreign link not loaded');
  eq(h.doc.head.childNodes[0].textContent, '.q{color:red}', 'the style text');
  ok(app.warnings.slice(w0).some(function (w) { return w.indexOf('another host') >= 0; }), 'a warning names the foreign link');
  eq(app.mounted, m0 + 1, 'mounted counted');
  hd.setProps({ layer: 'expert' });
  await tick(); await tick();
  eq(text(div), 'guided>expert', 'componentDidUpdate saw the previous props');
  eq(div.getAttribute('data-layer'), 'expert', 'new prop rendered');
  hd.unmount();
  ok(globalThis.__unmounted === true, 'componentWillUnmount ran');
  eq(h.el.childNodes.length, 0, 'the root removed');
  eq(h.doc.head.childNodes.length, 0, 'the helmet removed');
  eq(app.mounted, m0, 'mounted back');
  return 'defaults + props, $ skipped, helmet style in head, foreign link refused, setProps -> didUpdate(prevProps), unmount clean';
});

await check('two mounts: a page inside the shell keeps its DOM', async function () {
  const h = host();
  let shell, slot = null;
  class S extends DCLogic {
    constructor(p) { super(p); shell = this; this.state = { t: 'a' }; const self = this; this.setSlot = function (el) { slot = el; }; }
    renderVals() { return { t: this.state.t, setSlot: this.setSlot }; }
  }
  class P extends DCLogic { renderVals() { return { x: 'page' }; } }
  mount({ markup: '<header>{{ t }}</header><main ref="{{ setSlot }}"></main><footer>{{ t }}</footer>', Component: S }, h.el, {});
  const page = mount({ markup: '<section>{{ x }}</section>', Component: P }, slot, {});
  const sec = slot.find(function (e) { return e.localName === 'section'; });
  shell.setState({ t: 'b' }); await tick();
  eq(serialize(h.el.childNodes[0]).replace(/ style="[^"]*"/g, ''), '<x-dc-root><header>b</header><main><x-dc-root><section>page</section></x-dc-root></main><footer>b</footer></x-dc-root>', 'tree');
  ok(slot.find(function (e) { return e.localName === 'section'; }) === sec, 'the page node survived the shell update');
  page.unmount();
  eq(slot.childNodes.length, 0, 'the page left its slot empty');
  return 'shell re-render leaves the page alone; the page unmounts cleanly';
});

await check('errors are reported, not thrown', async function () {
  const h = host();
  const e0 = app.errors.length;
  const saved = console.error; console.error = function () {};
  try {
    class C extends DCLogic { renderVals() { throw new Error('boom'); } }
    mount({ markup: '<p>{{ x }}</p>', Component: C }, h.el, {});
    class D extends DCLogic { constructor(p) { super(p); const s = this; this.go = function () { throw new Error('in a handler'); }; } renderVals() { return { go: this.go }; } }
    mount({ markup: '<button onClick="{{ go }}">x</button>', Component: D }, h.el, {});
    h.el.find(function (e) { return e.localName === 'button'; }).dispatchEvent(new Event('click'));
  } finally { console.error = saved; }
  eq(app.errors.length - e0, 2, 'two errors reported');
  ok(app.errors[e0].indexOf('renderVals') === 0 && app.errors[e0 + 1].indexOf('event click') === 0, 'where: ' + app.errors.slice(e0).join(' / '));
  return 'renderVals and an event handler';
});

await check('svg namespace, form values, boolean attributes', async function () {
  const h = host();
  let inst;
  class C extends DCLogic { constructor(p) { super(p); inst = this; this.state = { v: 'x', dis: true }; } renderVals() { return { v: this.state.v, dis: this.state.dis }; } }
  mount({ markup: '<svg viewBox="0 0 10 10"><path d="M0 0"></path></svg><input value="{{ v }}" disabled="{{ dis }}">', Component: C }, h.el, {});
  const svg = h.el.find(function (e) { return e.localName === 'svg'; }), path = h.el.find(function (e) { return e.localName === 'path'; });
  eq(svg.namespaceURI, 'http://www.w3.org/2000/svg', 'svg namespace');
  eq(path.namespaceURI, 'http://www.w3.org/2000/svg', 'child in the namespace');
  eq(svg.getAttribute('viewBox'), '0 0 10 10', 'case kept');
  const inp = h.el.find(function (e) { return e.localName === 'input'; });
  eq(inp.value, 'x', 'value property'); eq(inp.getAttribute('disabled'), '', 'disabled present');
  inst.setState({ v: 'y', dis: false }); await tick();
  eq(inp.value, 'y', 'value updated'); eq(inp.hasAttribute('disabled'), false, 'disabled removed');
  return 'svg in its namespace; value as a property; disabled toggled';
});

let bad = 0;
results.forEach(function (r) { if (r[0] !== 'PASS') bad++; console.log(r[0] + ' runtime/' + r[1] + (r[2] ? ': ' + r[2] : '')); });
process.exit(bad ? 1 : 0);
