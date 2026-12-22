/* runtime.js -- the page runtime of the viewer (specs/SPEC.md block 51).
 *
 * Made from the render harness's stand-in runtime (docs/tool/prototype/render/support.js) without its test
 * hooks (the timer tracking, the canvas text log, the idle report) and made re-entrant: every mount has its
 * own template, tree and update queue, so the shell and a page are two mounts on one document.
 *
 * A page is written in the format of the approved prototypes:
 *   <x-dc><helmet><style>..</style></helmet> markup </x-dc>
 *   <script type="text/x-dc" data-dc-script data-props='{...}'> class Component extends DCLogic { .. } </script>
 * - holes {{ a.b.c }}: dotted lookups through the sc-for scopes, then renderVals(); {{ true }}, {{ false }},
 *   {{ null }} and numbers are literals; a missing path gives undefined and is counted in __app.missing;
 * - <sc-if value="{{ x }}">, <sc-for list="{{ xs }}" as="it">; hint-placeholder-* attributes are ignored;
 * - onXxx="{{ fn }}" events (onDoubleClick -> dblclick; onChange on input, textarea, select -> input);
 * - ref="{{ fn }}" callback refs: fn(element) once it is in the document, fn(null) when it leaves or when
 *   the function's identity changes;
 * - setState(objectOrUpdater, callback) batched in a microtask; re-render by a positional diff that keeps DOM
 *   nodes (focus, scroll, canvases and their drawings survive); componentDidMount after the first render,
 *   componentDidUpdate(prevProps, prevState) after each update, componentWillUnmount at unmount.
 *
 * - scope: names given to the page's logic besides DCLogic (block 96: {KIT_HOST: host}); a page that was given
 *   none has none, and `typeof KIT_HOST === 'undefined'` is its test;
 * - a page may carry an adapter, <script type="text/plain" data-dc-adapt> (build_pages.py): not run by mount.
 *
 * Exports: mount(pageSource, element, props, scope), instantiate(pageSource, props, scope) (the component without
 * a document), adapterOf(pageSource), DCLogic (the base class), parsePage(source), decodeEntities(s).
 * Diagnostics for the checks: window.__app = {mounted, renders, errors, warnings, missing}.
 *
 * Pure ASCII, LF only.
 */

const G = typeof window !== 'undefined' ? window : globalThis;

/** The diagnostics object: mounted pages, renders made, errors and warnings reported, missing holes. */
export const app = G.__app || (G.__app = {});
app.mounted = app.mounted || 0;
app.renders = app.renders || 0;
app.errors = app.errors || [];
app.warnings = app.warnings || [];
app.missing = app.missing || {};

function report(where, err) {
  const msg = where + ': ' + (err && err.stack ? String(err.stack).split('\n').slice(0, 3).join(' | ') : String(err));
  app.errors.push(msg);
  if (G.console) G.console.error('[sbitool] ' + msg);
}
function warn(msg) { app.warnings.push(msg); }

if (typeof window !== 'undefined' && !G.__appListeners) {
  G.__appListeners = true;
  window.addEventListener('error', function (e) { report('window', e.error || e.message); });
  window.addEventListener('unhandledrejection', function (e) {
    const r = e.reason;
    report('promise', r && typeof r === 'object' && !(r instanceof Error) && 'error' in r ? r.error : r);
  });
}

// ------------------------------------------------------------------ entities (no DOM needed)
const NAMED = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0', middot: '\u00b7', times: '\u00d7',
  minus: '\u2212', ndash: '\u2013', mdash: '\u2014', hellip: '\u2026', deg: '\u00b0', micro: '\u00b5',
  plusmn: '\u00b1', le: '\u2264', ge: '\u2265', larr: '\u2190', rarr: '\u2192', uarr: '\u2191', darr: '\u2193',
  thinsp: '\u2009', copy: '\u00a9' };
let _deco = null;
/** `s` with its HTML character references decoded (numeric, and named ones; others through the DOM when
 *  there is one, else left as written). */
export function decodeEntities(s) {
  if (s.indexOf('&') < 0) return s;
  return s.replace(/&(#[xX][0-9a-fA-F]+|#[0-9]+|[a-zA-Z][a-zA-Z0-9]*);/g, function (m, e) {
    if (e[0] === '#') {
      const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
      return n >= 0 && n <= 0x10FFFF ? String.fromCodePoint(n) : m;
    }
    if (Object.prototype.hasOwnProperty.call(NAMED, e)) return NAMED[e];
    if (typeof document !== 'undefined' && document.createElement) {
      if (!_deco) _deco = document.createElement('textarea');
      _deco.innerHTML = m;
      return _deco.value;
    }
    return m;
  });
}

// ------------------------------------------------------------------ the template: markup -> tree (no HTML-parser quirks)
const VOID = { area: 1, base: 1, br: 1, col: 1, embed: 1, hr: 1, img: 1, input: 1, link: 1, meta: 1, source: 1, track: 1, wbr: 1 };
let TID = 0;
const TAG_RE = /<!--[\s\S]*?-->|<(\/?)([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^\s=>\/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'))?)*)\s*(\/?)>|([^<]+|<)/g;
const ATTR_RE = /([^\s=>\/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?/g;

function parseAttrs(text) {
  const attrs = [], re = new RegExp(ATTR_RE.source, 'g');
  let a;
  while ((a = re.exec(text)) !== null) attrs.push([a[1], decodeEntities(a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : '')]);
  return attrs;
}

function parseTemplate(src) {
  const root = { tag: '#root', attrs: [], children: [], id: TID++ }, stack = [root], re = new RegExp(TAG_RE.source, 'g');
  let m;
  while ((m = re.exec(src)) !== null) {
    if (m[0].slice(0, 4) === '<!--') continue;
    const top = stack[stack.length - 1];
    if (m[5] !== undefined) { top.children.push({ text: decodeEntities(m[5]), id: TID++ }); continue; }
    const close = m[1] === '/', tag = m[2].toLowerCase();
    if (close) { for (let i = stack.length - 1; i > 0; i--) if (stack[i].tag === tag) { stack.length = i; break; } continue; }
    const node = { tag: tag, rawTag: m[2], attrs: parseAttrs(m[3]), children: [], id: TID++ };
    top.children.push(node);
    if (tag === 'style' && m[4] !== '/') {             // raw text up to its end tag, as in HTML: a comment of the sheet may name a tag
      const end = src.indexOf('</style>', re.lastIndex), to = end < 0 ? src.length : end;
      node.children.push({ text: src.slice(re.lastIndex, to), id: TID++ });
      re.lastIndex = end < 0 ? to : to + 8;
      continue;
    }
    if (!(m[4] === '/' || VOID[tag])) stack.push(node);
  }
  return root;
}

const ADAPT_RE = /<script\b[^>]*\bdata-dc-adapt\b[^>]*>([\s\S]*?)<\/script>/;
/** The parts of a page's source: {helmet, markup, script, schema, adapt (its adapter's code or null)}. Throws on
 *  a source without <x-dc>. */
export function parsePage(source) {
  const a = source.indexOf('<x-dc>'), b = source.lastIndexOf('</x-dc>');
  if (a < 0 || b < 0) throw new Error('no <x-dc> element in the page source');
  const inner = source.slice(a + 6, b), h0 = inner.indexOf('<helmet>'), h1 = inner.indexOf('</helmet>');
  const helmet = h0 >= 0 && h1 > h0 ? inner.slice(h0 + 8, h1) : '';
  const markup = h0 >= 0 && h1 > h0 ? inner.slice(0, h0) + inner.slice(h1 + 9) : inner;
  const rest = source.slice(b + 7);
  const sm = /<script\b([^>]*\bdata-dc-script\b[^>]*)>([\s\S]*?)<\/script>/.exec(rest);
  if (!sm) throw new Error('no <script data-dc-script> after </x-dc>');
  let schema = {};
  const dp = parseAttrs(sm[1]).filter(function (kv) { return kv[0] === 'data-props'; })[0];
  if (dp && dp[1]) schema = JSON.parse(dp[1]);
  const am = ADAPT_RE.exec(rest);
  return { helmet: helmet, markup: markup, script: sm[2], schema: schema, adapt: am ? am[1] : null };
}

// ------------------------------------------------------------------ holes
const ONE = /^\s*\{\{\s*([^}\s]+)\s*\}\}\s*$/, MANY = /\{\{\s*([^}\s]+)\s*\}\}/g;
function look(path, scopes, vals) {
  if (path === 'true') return true;
  if (path === 'false') return false;
  if (path === 'null') return null;
  if (/^-?\d+(\.\d+)?$/.test(path)) return +path;
  const parts = path.split('.');
  let v, found = false;
  for (let i = scopes.length - 1; i >= 0; i--) {
    if (Object.prototype.hasOwnProperty.call(scopes[i], parts[0])) { v = scopes[i][parts[0]]; found = true; break; }
  }
  if (!found) {
    if (vals == null || !(parts[0] in Object(vals))) { app.missing[path] = (app.missing[path] || 0) + 1; return undefined; }
    v = vals[parts[0]];
  }
  for (let k = 1; k < parts.length; k++) {
    if (v == null || !(parts[k] in Object(v))) { app.missing[path] = (app.missing[path] || 0) + 1; return undefined; }
    v = v[parts[k]];
  }
  return v;
}
function str(v) { return v == null || v === false || v === true || typeof v === 'function' ? '' : String(v); }
function sub(raw, scopes, vals) {
  const one = ONE.exec(raw);
  if (one) return look(one[1], scopes, vals);
  return raw.replace(MANY, function (_, p) { return str(look(p, scopes, vals)); });
}

// ------------------------------------------------------------------ template + values -> virtual tree
// vnode: {t: template node, kind: 'text'|'el'|'frag', text, tag, ns, attrs: {name: value}, on: {type: fn}, ref, children}
const SVG = 'http://www.w3.org/2000/svg';   // a namespace name, not a request
function evType(name, tag) {
  const n = name.slice(2);
  if (n === 'DoubleClick') return 'dblclick';
  if (n === 'Change' && (tag === 'input' || tag === 'textarea' || tag === 'select')) return 'input';
  return n.toLowerCase();
}
function build(tn, scopes, vals, ns, out) {
  tn.children.forEach(function (ch) {
    if (ch.text !== undefined) {
      out.push({ t: ch, kind: 'text', text: ch.text.indexOf('{{') < 0 ? ch.text : ch.text.replace(MANY, function (_, p) { return str(look(p, scopes, vals)); }) });
      return;
    }
    const A = {};
    ch.attrs.forEach(function (kv) { A[kv[0]] = kv[1]; });
    if (ch.tag === 'sc-if') {
      const f = { t: ch, kind: 'frag', children: [] };
      if (sub(A.value || '', scopes, vals)) build(ch, scopes, vals, ns, f.children);
      out.push(f);
      return;
    }
    if (ch.tag === 'sc-for') {
      let L = sub(A.list || '', scopes, vals);
      const F = { t: ch, kind: 'frag', children: [] };
      if (!Array.isArray(L)) { if (L != null) warn('sc-for list is not an array: ' + A.list); L = []; }
      L.forEach(function (it, i) {
        const s2 = {};
        s2[A.as || 'item'] = it;
        const itf = { t: ch, idx: i, kind: 'frag', children: [] };
        build(ch, scopes.concat([s2]), vals, ns, itf.children);
        F.children.push(itf);
      });
      out.push(F);
      return;
    }
    const cns = ch.tag === 'svg' ? SVG : (ns === SVG && tn.tag === 'foreignobject' ? null : ns);
    const n = { t: ch, kind: 'el', tag: ch.tag, ns: cns, attrs: {}, on: {}, ref: null, children: [] };
    ch.attrs.forEach(function (kv) {
      const k = kv[0], raw = kv[1];
      if (/^hint-placeholder-/.test(k)) return;
      const v = raw.indexOf('{{') < 0 ? raw : sub(raw, scopes, vals);
      if (k === 'ref') { if (typeof v === 'function') n.ref = v; return; }
      if (/^on[A-Z]/.test(k)) {
        if (typeof v === 'function') n.on[evType(k, ch.tag)] = v;
        else if (v != null && v !== '') warn('event ' + k + ' is not a function on <' + ch.tag + '>');
        return;
      }
      n.attrs[k] = v;
    });
    build(ch, scopes, vals, cns, n.children);
    out.push(n);
  });
  return out;
}

// ------------------------------------------------------------------ the diff: positional, by template node
const BOOL = { disabled: 1, checked: 1, hidden: 1, readonly: 1, required: 1, selected: 1, multiple: 1, open: 1, autofocus: 1, novalidate: 1 };
function setAttr(el, k, v, tag) {
  const lk = k.toLowerCase();
  if ((lk === 'value' && (tag === 'input' || tag === 'select' || tag === 'textarea')) || (lk === 'checked' && tag === 'input')) {
    if (lk === 'checked') { el.checked = !!v; return; }
    const s = v == null ? '' : String(v);
    if (el.value !== s) el.value = s;
    if (tag === 'input') el.setAttribute('value', s);
    return;
  }
  if (BOOL[lk]) { if (v && v !== 'false') el.setAttribute(k, ''); else el.removeAttribute(k); return; }
  if (v == null || ((v === false || v === true) && !/^(aria|data)-/.test(lk))) {
    if (v === true) el.setAttribute(k, ''); else el.removeAttribute(k);
    return;
  }
  el.setAttribute(k, String(v));
}
function dispatcher(type) {
  return function (e) {
    const f = this.__dcOn && this.__dcOn[type];
    if (!f) return;
    try { if (!('nativeEvent' in e)) e.nativeEvent = e; if (!e.persist) e.persist = function () {}; } catch (x) { /* a read-only event */ }
    try { f(e); } catch (err) { report('event ' + type, err); }
  };
}
function textOf(list) { return list.map(function (c) { return c.kind === 'text' ? c.text : c.kind === 'frag' ? textOf(c.children) : ''; }).join(''); }
function lastDom(v) {
  if (v.kind !== 'frag') return v.el;
  for (let i = v.children.length - 1; i >= 0; i--) { const d = lastDom(v.children[i]); if (d) return d; }
  return v.el;
}
function insertAfter(parent, node, prev) { parent.insertBefore(node, prev ? prev.nextSibling : parent.firstChild); }
function same(o, n) { return o && o.t === n.t && o.kind === n.kind && o.idx === n.idx; }
function removeDom(v) {
  if (v.kind === 'frag') v.children.forEach(removeDom);
  if (v.el && v.el.parentNode) v.el.parentNode.removeChild(v.el);
}

/** One mounted page: its template, tree, instance and update queue. */
class Context {
  constructor(doc, root, template, Component, props) {
    this.doc = doc; this.root = root; this.template = template; this.Component = Component;
    this.props = props; this.inst = null; this.tree = []; this.queue = []; this.scheduled = false;
    this.flushes = 0; this.mounted = false; this.prevProps = null; this.refsOn = []; this.refsOff = [];
    this.helmetNodes = [];
  }
  createDom(v) {
    const doc = this.doc;
    if (v.kind === 'text') return (v.el = doc.createTextNode(v.text));
    if (v.kind === 'frag') { v.el = doc.createComment(v.idx === undefined ? 'dc:' + v.t.tag : 'dc:item'); return v.el; }
    const el = v.ns ? doc.createElementNS(v.ns, v.t.rawTag) : doc.createElement(v.tag);
    v.el = el; el.__dcOn = {}; el.__dcV = v;
    Object.keys(v.attrs).forEach(function (k) { if (!(v.tag === 'textarea' && k === 'value')) setAttr(el, k, v.attrs[k], v.tag); });
    Object.keys(v.on).forEach(function (t) { el.__dcOn[t] = v.on[t]; el.addEventListener(t, dispatcher(t)); });
    if (v.tag === 'textarea') el.value = textOf(v.children);
    else this.patchList(el, [], v.children, null);
    if (v.ref) this.refsOn.push([v.ref, el]);
    return el;
  }
  mountNode(parent, v, prev) { insertAfter(parent, this.createDom(v), prev); if (v.kind === 'frag') this.patchList(parent, [], v.children, v.el); }
  unmountNode(v) {
    const self = this;
    if (v.kind === 'el' && v.ref) this.refsOff.push([v.ref, v.el]);
    (v.children || []).forEach(function (c) { self.unmountNode(c); });
  }
  patchList(parent, oldL, newL, prev) {
    for (let i = 0; i < newL.length; i++) {
      const o = oldL[i], n = newL[i];
      if (same(o, n)) this.patchNode(parent, o, n, prev);
      else { if (o) { this.unmountNode(o); removeDom(o); } this.mountNode(parent, n, prev); }
      prev = lastDom(n);
    }
    for (let j = newL.length; j < oldL.length; j++) { this.unmountNode(oldL[j]); removeDom(oldL[j]); }
    return prev;
  }
  patchNode(parent, o, n, prev) {
    n.el = o.el;
    if (n.kind === 'text') { if (o.text !== n.text) n.el.nodeValue = n.text; return; }
    if (n.kind === 'frag') { this.patchList(parent, o.children, n.children, n.el); return; }
    const el = n.el;
    el.__dcV = n;
    const keys = {};
    Object.keys(o.attrs).concat(Object.keys(n.attrs)).forEach(function (k) { keys[k] = 1; });
    Object.keys(keys).forEach(function (k) {
      if (n.tag === 'textarea' && k === 'value') return;
      const isVal = (k === 'value' || k === 'checked') && (n.tag === 'input' || n.tag === 'select');
      if (isVal || o.attrs[k] !== n.attrs[k]) { if (k in n.attrs) setAttr(el, k, n.attrs[k], n.tag); else el.removeAttribute(k); }
    });
    Object.keys(n.on).forEach(function (t) { if (!(t in el.__dcOn)) el.addEventListener(t, dispatcher(t)); el.__dcOn[t] = n.on[t]; });
    Object.keys(el.__dcOn).forEach(function (t) { if (!(t in n.on)) el.__dcOn[t] = null; });
    if (o.ref !== n.ref) { if (o.ref) this.refsOff.push([o.ref, el]); if (n.ref) this.refsOn.push([n.ref, el]); }
    if (n.tag === 'textarea') { const s = textOf(n.children); if (textOf(o.children) !== s) el.value = s; }
    else this.patchList(el, o.children, n.children, null);
  }
  runRefs() {
    const off = this.refsOff, on = this.refsOn;
    this.refsOff = []; this.refsOn = [];
    off.forEach(function (r) { try { r[0](null); } catch (err) { report('ref(null)', err); } });
    on.forEach(function (r) { try { r[0](r[1]); } catch (err) { report('ref(el)', err); } });
  }
  render() {
    let vals;
    try { vals = this.inst.renderVals(); } catch (err) { report('renderVals', err); return false; }
    const next = build(this.template, [{}], vals, null, []);
    this.refsOff = []; this.refsOn = [];
    this.patchList(this.root, this.tree, next, null);
    this.tree = next;
    this.runRefs();
    app.renders++;
    return true;
  }
  enqueue(u, cb) { this.queue.push([u, cb]); this.schedule(); }
  schedule() {
    if (this.scheduled) return;
    this.scheduled = true;
    const self = this;
    Promise.resolve().then(function () { self.flush(); });
  }
  flush() {
    this.scheduled = false;
    const inst = this.inst;
    if (!inst || !this.mounted) { this.queue = []; return; }
    const self = this;
    if (++this.flushes === 1) G.setTimeout(function () { self.flushes = 0; }, 0);
    if (this.flushes > 200) { report('setState', new Error('more than 200 re-renders in one task: an update loop')); this.queue = []; return; }
    const q = this.queue, prevState = inst.state, prevProps = this.prevProps || inst.props, cbs = [];
    this.queue = [];
    let st = inst.state;
    q.forEach(function (it) {
      const u = it[0];
      if (u != null) {
        const patch = typeof u === 'function' ? u(st || {}, inst.props) : u;
        if (patch != null) st = Object.assign({}, st || {}, patch);
      }
      if (it[1]) cbs.push(it[1]);
    });
    inst.state = st;
    this.prevProps = null;
    if (!this.render()) return;
    if (inst.componentDidUpdate) { try { inst.componentDidUpdate(prevProps, prevState); } catch (err) { report('componentDidUpdate', err); } }
    cbs.forEach(function (f) { try { f.call(inst); } catch (err) { report('setState callback', err); } });
  }
}

let CONSTRUCTING = null;   // the context whose component is being constructed (DCLogic reads it)

/** The base class of a page's logic (React-18-like: props, state, setState, forceUpdate). */
export class DCLogic {
  constructor(props) {
    this.props = props || {};
    this.state = null;
    Object.defineProperty(this, '__ctx', { value: CONSTRUCTING, enumerable: false, writable: true });
  }
  setState(u, cb) { if (this.__ctx) this.__ctx.enqueue(u, cb); else report('setState', new Error('setState on a component that is not mounted')); }
  forceUpdate(cb) { if (this.__ctx) this.__ctx.enqueue(null, cb); }
}

function compileLogic(code, scope) {
  if (code.indexOf('{{') >= 0) warn('the page logic contains "{{"');
  // the format's logic is plain classic JS whose last statement defines `class Component extends DCLogic`
  const names = Object.keys(scope || {}), values = names.map(function (n) { return scope[n]; });
  return new Function('DCLogic', ...names, code + '\n;return Component;')(DCLogic, ...values);   // eslint-disable-line no-new-func
}

/** The object `kitAdapt` that a page's adapter defines (specs/SPEC.md 96.3), or null. */
export function adapterOf(pageSource) {
  const code = parsePage(pageSource).adapt;
  return code === null ? null : new Function(code + '\n;return kitAdapt;')();   // eslint-disable-line no-new-func
}

function propsOf(schema, props) {
  const merged = {};
  Object.keys(schema).forEach(function (k) { if (k[0] !== '$' && schema[k] && 'default' in schema[k]) merged[k] = schema[k].default; });
  return Object.assign(merged, props || {});
}

/** The page's component without a document (specs/SPEC.md 96.6): nothing is rendered, no lifecycle method is
 *  called, setState applies at once. renderVals() has been called once, as after a first render. A throw is the
 *  caller's. */
export function instantiate(pageSource, props, scope) {
  const parts = parsePage(pageSource), Component = compileLogic(parts.script, scope), merged = propsOf(parts.schema || {}, props);
  const ctx = { inst: null, enqueue: function (u, cb) {
    const it = this.inst, patch = typeof u === 'function' ? u(it.state || {}, it.props) : u;
    if (patch != null) it.state = Object.assign({}, it.state || {}, patch);
    if (cb) cb.call(it);
  } };
  CONSTRUCTING = ctx;
  try { ctx.inst = new Component(merged); } finally { CONSTRUCTING = null; }
  ctx.inst.renderVals();
  return ctx.inst;
}

function isForeign(url) {
  if (!/^([a-zA-Z][a-zA-Z0-9+.-]*:)?\/\//.test(url)) return false;            // a relative URL
  try { return typeof location === 'undefined' || new URL(url, location.href).origin !== location.origin; }
  catch (e) { return true; }
}

function insertHelmet(ctx, helmet) {
  if (!helmet || !ctx.doc.head) return;
  const t = parseTemplate(helmet);
  t.children.forEach(function (ch) {
    if (ch.text !== undefined) return;
    const A = {};
    ch.attrs.forEach(function (kv) { A[kv[0]] = kv[1]; });
    if (ch.tag === 'style') {
      const el = ctx.doc.createElement('style');
      el.textContent = textOf(ch.children.map(function (c) { return { kind: 'text', text: c.text || '' }; }));
      ctx.doc.head.appendChild(el); ctx.helmetNodes.push(el);
    } else if (ch.tag === 'link') {
      if (isForeign(A.href || '')) { warn('helmet link to another host not loaded: ' + A.href); return; }
      const el = ctx.doc.createElement('link');
      Object.keys(A).forEach(function (k) { el.setAttribute(k, A[k]); });
      ctx.doc.head.appendChild(el); ctx.helmetNodes.push(el);
    } else warn('helmet element <' + ch.tag + '> ignored (style and link only)');
  });
}

/**
 * Mounts a page into `element` and returns its handle {instance, root, setProps(p), forceUpdate(cb),
 * unmount()}.
 *   pageSource: the text of a page in the format (see the header), or {markup, Component, helmet?, schema?}
 *               for a page whose logic is a class already (the shell).
 *   props:      over the defaults of data-props (keys starting with "$" skipped).
 *   scope:      {name: value}, further names of the page's logic (see the header).
 * The page's root is an <x-dc-root style="display: contents"> appended to `element`.
 */
export function mount(pageSource, element, props, scope) {
  let parts;
  if (typeof pageSource === 'string') {
    parts = parsePage(pageSource);
    parts.Component = compileLogic(parts.script, scope);
  } else parts = Object.assign({ helmet: '', schema: {} }, pageSource);
  const merged = propsOf(parts.schema || {}, props);
  const doc = element.ownerDocument;
  const root = doc.createElement('x-dc-root');
  root.style.display = 'contents';
  element.appendChild(root);
  const ctx = new Context(doc, root, parseTemplate(parts.markup), parts.Component, merged);
  insertHelmet(ctx, parts.helmet);
  CONSTRUCTING = ctx;
  try { ctx.inst = new parts.Component(merged); }
  catch (err) { report('constructor', err); CONSTRUCTING = null; root.remove(); throw err; }
  CONSTRUCTING = null;
  if (!ctx.inst.__ctx) Object.defineProperty(ctx.inst, '__ctx', { value: ctx, enumerable: false, writable: true });
  if (!ctx.inst.props) ctx.inst.props = merged;
  ctx.mounted = true;
  app.mounted++;
  ctx.render();
  if (ctx.inst.componentDidMount) { try { ctx.inst.componentDidMount(); } catch (err) { report('componentDidMount', err); } }
  return {
    instance: ctx.inst,
    root: root,
    setProps: function (p) {
      if (!ctx.mounted) return;
      if (!ctx.prevProps) ctx.prevProps = ctx.inst.props;
      ctx.inst.props = Object.assign({}, ctx.inst.props, p);
      ctx.enqueue(null, null);
    },
    forceUpdate: function (cb) { if (ctx.mounted) ctx.enqueue(null, cb); },
    unmount: function () {
      if (!ctx.mounted) return;
      const inst = ctx.inst;
      if (inst.componentWillUnmount) { try { inst.componentWillUnmount(); } catch (err) { report('componentWillUnmount', err); } }
      ctx.refsOff = []; ctx.refsOn = [];
      ctx.tree.forEach(function (v) { ctx.unmountNode(v); removeDom(v); });
      ctx.tree = [];
      ctx.runRefs();
      ctx.mounted = false;
      ctx.queue = [];
      app.mounted--;
      if (root.parentNode) root.parentNode.removeChild(root);
      ctx.helmetNodes.forEach(function (el) { if (el.parentNode) el.parentNode.removeChild(el); });
    }
  };
}
