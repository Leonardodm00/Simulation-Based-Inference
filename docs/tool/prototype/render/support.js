/* support.js -- a browser STAND-IN for the runtime of the .dc.html format (not the design canvas's own runtime).
 *
 * What it does, on DOMContentLoaded:
 *   1. reads the frame's raw source (fetch(location.href)); the browser's own parse of <x-dc> is discarded,
 *   2. moves the <helmet>'s children (link, style) into <head>,
 *   3. compiles the <script type="text/x-dc" data-dc-script> into `Component` (class Component extends DCLogic),
 *   4. props = the defaults of data-props (keys starting with "$" skipped), overlaid by window.__DC_PROPS__
 *      (set by render.js) or by ?props=<json> in the URL,
 *   5. renders the markup into real DOM: {{ dotted.holes }}, <sc-if value>, <sc-for list as>, onXxx="{{ fn }}"
 *      events, ref="{{ fn }}" callback refs (element on mount, null on unmount), then componentDidMount;
 *   6. setState is batched (microtask), re-renders by a positional diff that keeps DOM nodes (so focus, scroll,
 *      canvases and their drawings survive), calls refs and componentDidUpdate(prevProps, prevState).
 * window.__dc exposes the instance, idle information, the canvas text log and diagnostics to render.js.
 */
(function () {
  'use strict';
  var DC = window.__dc = { mounted: false, renders: 0, lastRender: 0, errors: [], warnings: [], missing: {},
    pendingTimeouts: new Map(), intervals: new Set(), lastRaf: 0, inst: null, props: null, Component: null };

  // ------------------------------------------------------------------ hide the browser's own parse until mount
  document.head.insertAdjacentHTML('beforeend', '<style data-dc-support>x-dc{display:none!important}</style>');

  // ------------------------------------------------------------------ timers, tracked so that "idle" can be known
  var _st = window.setTimeout.bind(window), _ct = window.clearTimeout.bind(window);
  var _si = window.setInterval.bind(window), _ci = window.clearInterval.bind(window);
  var _raf = window.requestAnimationFrame.bind(window);
  window.setTimeout = function (f, ms) {
    var args = Array.prototype.slice.call(arguments, 2), id;
    id = _st(function () { DC.pendingTimeouts.delete(id); if (typeof f === 'function') f.apply(window, args); }, ms);
    DC.pendingTimeouts.set(id, { ms: +ms || 0, at: performance.now() });
    return id;
  };
  window.clearTimeout = function (id) { DC.pendingTimeouts.delete(id); _ct(id); };
  window.setInterval = function () { var id = _si.apply(window, arguments); DC.intervals.add(id); return id; };
  window.clearInterval = function (id) { DC.intervals.delete(id); _ci(id); };
  window.requestAnimationFrame = function (f) { return _raf(function (t) { DC.lastRaf = performance.now(); f(t); }); };
  DC.idle = function () {
    var now = performance.now(), longest = 0;
    DC.pendingTimeouts.forEach(function (v) { longest = Math.max(longest, v.at + v.ms - now); });
    return { mounted: DC.mounted, errors: DC.errors.length, pendingTimeouts: DC.pendingTimeouts.size, longestTimeoutMs: Math.round(longest),
      intervals: DC.intervals.size, msSinceRender: Math.round(now - DC.lastRender), rafActive: now - DC.lastRaf < 250,
      fonts: document.fonts ? document.fonts.status : 'n/a', renders: DC.renders };
  };

  // ------------------------------------------------------------------ canvas text log (for the audit's canvas checks)
  (function () {
    var P = window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype; if (!P) return;
    function log(cv) { return cv.__dcText || (cv.__dcText = []); }
    function covers(ctx, x, y, w, h) {
      var m = ctx.getTransform(), cv = ctx.canvas;
      var xs = [x, x + w].map(function (a) { return m.a * a + m.e; }), ys = [y, y + h].map(function (b) { return m.d * b + m.f; });
      return Math.min.apply(null, xs) <= 0 && Math.min.apply(null, ys) <= 0 && Math.max.apply(null, xs) >= cv.width && Math.max.apply(null, ys) >= cv.height;
    }
    ['clearRect', 'fillRect'].forEach(function (k) {
      var orig = P[k];
      P[k] = function (x, y, w, h) { if (this.canvas && covers(this, x, y, w, h)) this.canvas.__dcText = []; return orig.apply(this, arguments); };
    });
    ['fillText', 'strokeText'].forEach(function (k) {
      var orig = P[k];
      P[k] = function (s, x, y) {
        try {
          var mt = this.measureText(String(s)), m = this.getTransform(), cv = this.canvas;
          var x0 = x - mt.actualBoundingBoxLeft, x1 = x + mt.actualBoundingBoxRight, y0 = y - mt.actualBoundingBoxAscent, y1 = y + mt.actualBoundingBoxDescent;
          if (arguments.length > 3 && arguments[3] != null && x1 - x0 > arguments[3]) { var sc = arguments[3] / (x1 - x0); x0 = x - mt.actualBoundingBoxLeft * sc; x1 = x + mt.actualBoundingBoxRight * sc; }
          var px = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(function (p) { return [m.a * p[0] + m.c * p[1] + m.e, m.b * p[0] + m.d * p[1] + m.f]; });
          if (cv && String(s).trim()) log(cv).push({ text: String(s), font: this.font, alpha: this.globalAlpha,
            box: [Math.min.apply(null, px.map(function (p) { return p[0]; })), Math.min.apply(null, px.map(function (p) { return p[1]; })),
              Math.max.apply(null, px.map(function (p) { return p[0]; })), Math.max.apply(null, px.map(function (p) { return p[1]; }))] });
        } catch (e) { /* measuring must never break drawing */ }
        return orig.apply(this, arguments);
      };
    });
    var C = window.HTMLCanvasElement && HTMLCanvasElement.prototype;
    ['width', 'height'].forEach(function (k) {
      var d = Object.getOwnPropertyDescriptor(C, k); if (!d || !d.set) return;
      Object.defineProperty(C, k, { configurable: true, enumerable: d.enumerable, get: d.get,
        set: function (v) { this.__dcText = []; d.set.call(this, v); } });
    });
  })();

  // ------------------------------------------------------------------ the template: markup -> tree (no HTML-parser quirks)
  var VOID = { area: 1, base: 1, br: 1, col: 1, embed: 1, hr: 1, img: 1, input: 1, link: 1, meta: 1, source: 1, track: 1, wbr: 1 };
  var deco = document.createElement('textarea');
  function decode(s) { if (s.indexOf('&') < 0) return s; deco.innerHTML = s.replace(/</g, '&lt;'); return deco.value; }
  var TID = 0;
  function parseTemplate(src) {
    var root = { tag: '#root', attrs: [], children: [], id: TID++ }, stack = [root], m;
    var re = /<!--[\s\S]*?-->|<(\/?)([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^\s=>\/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'))?)*)\s*(\/?)>|([^<]+|<)/g;
    while ((m = re.exec(src)) !== null) {
      if (m[0].slice(0, 4) === '<!--') continue;
      var top = stack[stack.length - 1];
      if (m[5] !== undefined) { top.children.push({ text: decode(m[5]), id: TID++ }); continue; }
      var close = m[1] === '/', tag = m[2].toLowerCase();
      if (close) { for (var i = stack.length - 1; i > 0; i--) if (stack[i].tag === tag) { stack.length = i; break; } continue; }
      var attrs = [], ar = /([^\s=>\/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?/g, a;
      while ((a = ar.exec(m[3])) !== null) attrs.push([a[1], decode(a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : '')]);
      var node = { tag: tag, rawTag: m[2], attrs: attrs, children: [], id: TID++ };
      top.children.push(node);
      if (!(m[4] === '/' || VOID[tag])) stack.push(node);
    }
    return root;
  }

  // ------------------------------------------------------------------ holes
  var ONE = /^\s*\{\{\s*([^}\s]+)\s*\}\}\s*$/, MANY = /\{\{\s*([^}\s]+)\s*\}\}/g;
  function look(path, scopes, vals) {
    if (path === 'true') return true; if (path === 'false') return false; if (path === 'null') return null;
    if (/^-?\d+(\.\d+)?$/.test(path)) return +path;
    var parts = path.split('.'), v, found = false;
    for (var i = scopes.length - 1; i >= 0; i--) if (Object.prototype.hasOwnProperty.call(scopes[i], parts[0])) { v = scopes[i][parts[0]]; found = true; break; }
    if (!found) { if (vals == null || !(parts[0] in Object(vals))) { DC.missing[path] = (DC.missing[path] || 0) + 1; return undefined; } v = vals[parts[0]]; }
    for (var k = 1; k < parts.length; k++) {
      if (v == null || !(parts[k] in Object(v))) { DC.missing[path] = (DC.missing[path] || 0) + 1; return undefined; }
      v = v[parts[k]];
    }
    return v;
  }
  function str(v) { return v == null || v === false || v === true || typeof v === 'function' ? '' : String(v); }
  function sub(raw, scopes, vals) { var one = ONE.exec(raw); if (one) return look(one[1], scopes, vals); return raw.replace(MANY, function (_, p) { return str(look(p, scopes, vals)); }); }

  // ------------------------------------------------------------------ template + values -> virtual tree
  // vnode: {t: template node, kind: 'text'|'el'|'frag', text, tag, ns, attrs: {name: value}, on: {type: fn}, ref, children}
  var SVG = 'http://www.w3.org/2000/svg';
  function evType(name, tag) {
    var n = name.slice(2);
    if (n === 'DoubleClick') return 'dblclick';
    if (n === 'Change' && (tag === 'input' || tag === 'textarea' || tag === 'select')) return 'input'; // React's onChange fires on every input
    return n.toLowerCase();
  }
  function build(tn, scopes, vals, ns, out) {
    tn.children.forEach(function (ch) {
      if (ch.text !== undefined) { out.push({ t: ch, kind: 'text', text: ch.text.indexOf('{{') < 0 ? ch.text : ch.text.replace(MANY, function (_, p) { return str(look(p, scopes, vals)); }) }); return; }
      var A = {}; ch.attrs.forEach(function (kv) { A[kv[0]] = kv[1]; });
      if (ch.tag === 'sc-if') { var f = { t: ch, kind: 'frag', children: [] }; if (sub(A.value || '', scopes, vals)) build(ch, scopes, vals, ns, f.children); out.push(f); return; }
      if (ch.tag === 'sc-for') {
        var L = sub(A.list || '', scopes, vals), F = { t: ch, kind: 'frag', children: [] };
        if (!Array.isArray(L)) { if (L != null) DC.warnings.push('sc-for list is not an array: ' + A.list); L = []; }
        L.forEach(function (it, i) { var s2 = {}; s2[A.as || 'item'] = it; var itf = { t: ch, idx: i, kind: 'frag', children: [] }; build(ch, scopes.concat([s2]), vals, ns, itf.children); F.children.push(itf); });
        out.push(F); return;
      }
      var cns = ch.tag === 'svg' ? SVG : (ns === SVG && tn.tag === 'foreignobject' ? null : ns);
      var n = { t: ch, kind: 'el', tag: ch.tag, ns: cns, attrs: {}, on: {}, ref: null, children: [] };
      ch.attrs.forEach(function (kv) {
        var k = kv[0], raw = kv[1];
        if (/^hint-placeholder-/.test(k)) return;
        var v = raw.indexOf('{{') < 0 ? raw : sub(raw, scopes, vals);
        if (k === 'ref') { if (typeof v === 'function') n.ref = v; return; }
        if (/^on[A-Z]/.test(k)) { if (typeof v === 'function') n.on[evType(k, ch.tag)] = v; else if (v != null && v !== '') DC.warnings.push('event ' + k + ' is not a function on <' + ch.tag + '>'); return; }
        n.attrs[k] = v;
      });
      build(ch, scopes, vals, cns, n.children);
      out.push(n);
    });
    return out;
  }

  // ------------------------------------------------------------------ the diff: positional, by template node (sc-if / sc-for keep their slots)
  var BOOL = { disabled: 1, checked: 1, hidden: 1, readonly: 1, required: 1, selected: 1, multiple: 1, open: 1, autofocus: 1, novalidate: 1 };
  var refsOff = [], refsOn = [];
  function setAttr(el, k, v, tag) {
    var lk = k.toLowerCase();
    if ((lk === 'value' && (tag === 'input' || tag === 'select' || tag === 'textarea')) || (lk === 'checked' && tag === 'input')) {
      if (lk === 'checked') { el.checked = !!v; return; }
      var s = v == null ? '' : String(v);
      if (el.value !== s) el.value = s;
      if (tag === 'input') el.setAttribute('value', s);
      return;
    }
    if (BOOL[lk]) { if (v && v !== 'false') el.setAttribute(k, ''); else el.removeAttribute(k); return; }
    if (v == null || ((v === false || v === true) && !/^(aria|data)-/.test(lk))) {
      if (v === true) el.setAttribute(k, ''); else el.removeAttribute(k); return;
    }
    el.setAttribute(k, String(v));
  }
  function dispatcher(type) { return function (e) { var f = this.__dcOn && this.__dcOn[type]; if (!f) return;
    try { if (!('nativeEvent' in e)) e.nativeEvent = e; if (!e.persist) e.persist = function () {}; } catch (x) { /* read-only event */ }
    try { f(e); } catch (err) { report('event ' + type, err); } }; }
  function createDom(v) {
    if (v.kind === 'text') return (v.el = document.createTextNode(v.text));
    if (v.kind === 'frag') { v.el = document.createComment(v.idx === undefined ? 'dc:' + v.t.tag : 'dc:item'); return v.el; }
    var el = v.ns ? document.createElementNS(v.ns, v.t.rawTag) : document.createElement(v.tag);
    v.el = el; el.__dcOn = {}; el.__dcV = v;
    Object.keys(v.attrs).forEach(function (k) { if (!(v.tag === 'textarea' && k === 'value')) setAttr(el, k, v.attrs[k], v.tag); });
    Object.keys(v.on).forEach(function (t) { el.__dcOn[t] = v.on[t]; el.addEventListener(t, dispatcher(t)); });
    if (v.tag === 'textarea') el.value = textOf(v.children);
    else patchList(el, [], v.children, null);
    if (v.ref) refsOn.push([v.ref, el]);
    return el;
  }
  function textOf(list) { return list.map(function (c) { return c.kind === 'text' ? c.text : c.kind === 'frag' ? textOf(c.children) : ''; }).join(''); }
  function lastDom(v) { if (v.kind !== 'frag') return v.el; for (var i = v.children.length - 1; i >= 0; i--) { var d = lastDom(v.children[i]); if (d) return d; } return v.el; }
  function insertAfter(parent, node, prev) { parent.insertBefore(node, prev ? prev.nextSibling : parent.firstChild); }
  function mount(parent, v, prev) { insertAfter(parent, createDom(v), prev); if (v.kind === 'frag') patchList(parent, [], v.children, v.el); }
  function unmount(v) { if (v.kind === 'el' && v.ref) refsOff.push([v.ref, v.el]); (v.children || []).forEach(unmount); }
  function removeDom(v) { if (v.kind === 'frag') v.children.forEach(removeDom); if (v.el && v.el.parentNode) v.el.parentNode.removeChild(v.el); }
  function same(o, n) { return o && o.t === n.t && o.kind === n.kind && o.idx === n.idx; }
  function patchList(parent, oldL, newL, prev) {
    for (var i = 0; i < newL.length; i++) {
      var o = oldL[i], n = newL[i];
      if (same(o, n)) { patchNode(parent, o, n, prev); }
      else { if (o) { unmount(o); removeDom(o); } mount(parent, n, prev); }
      prev = lastDom(n);
    }
    for (var j = newL.length; j < oldL.length; j++) { unmount(oldL[j]); removeDom(oldL[j]); }
    return prev;
  }
  function patchNode(parent, o, n, prev) {
    n.el = o.el;
    if (n.kind === 'text') { if (o.text !== n.text) n.el.nodeValue = n.text; return; }
    if (n.kind === 'frag') { patchList(parent, o.children, n.children, n.el); return; }
    var el = n.el; el.__dcV = n;
    var keys = {}; Object.keys(o.attrs).concat(Object.keys(n.attrs)).forEach(function (k) { keys[k] = 1; });
    Object.keys(keys).forEach(function (k) {
      if (n.tag === 'textarea' && k === 'value') return;
      var isVal = (k === 'value' || k === 'checked') && (n.tag === 'input' || n.tag === 'select');
      if (isVal || o.attrs[k] !== n.attrs[k]) { if (k in n.attrs) setAttr(el, k, n.attrs[k], n.tag); else el.removeAttribute(k); }
    });
    Object.keys(n.on).forEach(function (t) { if (!(t in el.__dcOn)) el.addEventListener(t, dispatcher(t)); el.__dcOn[t] = n.on[t]; });
    Object.keys(el.__dcOn).forEach(function (t) { if (!(t in n.on)) el.__dcOn[t] = null; });
    if (o.ref !== n.ref) { if (o.ref) refsOff.push([o.ref, el]); if (n.ref) refsOn.push([n.ref, el]); }
    if (n.tag === 'textarea') { var s = textOf(n.children); if (textOf(o.children) !== s) el.value = s; }
    else patchList(el, o.children, n.children, null);
  }

  // ------------------------------------------------------------------ the component's life
  function report(where, err) {
    var msg = where + ': ' + (err && err.stack ? err.stack.split('\n').slice(0, 3).join(' | ') : String(err));
    DC.errors.push(msg); console.error('[dc] ' + msg);
  }
  var root = null, tree = [], template = null, queue = [], scheduled = false, flushesThisTask = 0;
  function DCLogic(props) { this.props = props || {}; this.state = null; }
  DCLogic.prototype.setState = function (u, cb) { queue.push([u, cb]); schedule(); };
  DCLogic.prototype.forceUpdate = function (cb) { queue.push([null, cb]); schedule(); };
  function schedule() { if (scheduled) return; scheduled = true; Promise.resolve().then(flush); }
  function render() {
    var inst = DC.inst, vals;
    try { vals = inst.renderVals(); } catch (err) { report('renderVals', err); return false; }
    var next = build(template, [{}], vals, null, []);
    refsOff = []; refsOn = [];
    patchList(root, tree, next, null); tree = next;
    refsOff.forEach(function (r) { try { r[0](null); } catch (err) { report('ref(null)', err); } });
    refsOn.forEach(function (r) { try { r[0](r[1]); } catch (err) { report('ref(el)', err); } });
    DC.renders++; DC.lastRender = performance.now();
    return true;
  }
  function flush() {
    scheduled = false; var inst = DC.inst; if (!inst || !DC.mounted) { queue = []; return; }
    if (++flushesThisTask === 1) _st(function () { flushesThisTask = 0; }, 0);
    if (flushesThisTask > 200) { report('setState', new Error('more than 200 re-renders in one task: update loop')); queue = []; return; }
    var q = queue; queue = []; var prevState = inst.state, prevProps = DC.prevProps || inst.props, st = inst.state, cbs = [];
    q.forEach(function (it) {
      var u = it[0];
      if (u != null) { var patch = typeof u === 'function' ? u(st || {}, inst.props) : u; if (patch != null) st = Object.assign({}, st || {}, patch); }
      if (it[1]) cbs.push(it[1]);
    });
    inst.state = st; DC.prevProps = null;
    if (!render()) return;
    if (inst.componentDidUpdate) { try { inst.componentDidUpdate(prevProps, prevState); } catch (err) { report('componentDidUpdate', err); } }
    cbs.forEach(function (f) { try { f.call(inst); } catch (err) { report('setState callback', err); } });
  }
  DC.setProps = function (p) { DC.prevProps = DC.inst.props; DC.inst.props = Object.assign({}, DC.inst.props, p); DC.props = DC.inst.props; queue.push([null, null]); schedule(); };
  DC.unmount = function () {
    var inst = DC.inst; if (!inst) return;
    if (inst.componentWillUnmount) { try { inst.componentWillUnmount(); } catch (err) { report('componentWillUnmount', err); } }
    refsOff = []; refsOn = []; tree.forEach(function (v) { unmount(v); removeDom(v); }); tree = [];
    refsOff.forEach(function (r) { try { r[0](null); } catch (err) { report('ref(null)', err); } });
    DC.mounted = false;
  };
  DC.hasHandler = function (el, type) { return !!(el && el.__dcOn && (type ? el.__dcOn[type] : Object.keys(el.__dcOn).some(function (t) { return el.__dcOn[t]; }))); };

  function extract(html) {
    var a = html.indexOf('<x-dc>'), b = html.lastIndexOf('</x-dc>');
    if (a < 0 || b < 0) throw new Error('no <x-dc> element in the source');
    var inner = html.slice(a + 6, b), h0 = inner.indexOf('<helmet>'), h1 = inner.indexOf('</helmet>');
    return { helmet: h0 >= 0 && h1 > h0 ? inner.slice(h0 + 8, h1) : '', markup: h1 >= 0 ? inner.slice(h1 + 9) : inner };
  }
  function queryProps() { try { var q = new URLSearchParams(location.search).get('props'); return q ? JSON.parse(q) : {}; } catch (e) { report('?props', e); return {}; } }
  async function boot() {
    var src;
    try { src = await (await fetch(location.href, { cache: 'no-store' })).text(); }
    catch (err) { report('fetch(location.href)', err); return; }
    var parts; try { parts = extract(src); } catch (err) { report('extract', err); return; }
    var sEl = document.querySelector('script[data-dc-script]');
    if (!sEl) { report('boot', new Error('no <script data-dc-script>')); return; }
    var schema = {}; try { schema = JSON.parse(sEl.getAttribute('data-props') || '{}'); } catch (err) { report('data-props', err); }
    var props = {}; Object.keys(schema).forEach(function (k) { if (k[0] !== '$' && schema[k] && 'default' in schema[k]) props[k] = schema[k].default; });
    Object.assign(props, window.__DC_PROPS__ || {}, queryProps());
    DC.schema = schema; DC.props = props;
    try { DC.Component = new Function('DCLogic', sEl.textContent + '\n;return Component;')(DCLogic); } catch (err) { report('compile', err); return; }
    document.head.insertAdjacentHTML('beforeend', parts.helmet);
    template = parseTemplate(parts.markup);
    var parsed = document.querySelector('x-dc'); if (parsed) parsed.remove();
    root = document.createElement('x-dc-root'); root.style.display = 'contents';
    document.body.insertBefore(root, document.body.firstChild);
    try { DC.inst = new DC.Component(props); if (!DC.inst.props) DC.inst.props = props; } catch (err) { report('constructor', err); return; }
    DC.mounted = true;
    render();
    if (DC.inst.componentDidMount) { try { DC.inst.componentDidMount(); } catch (err) { report('componentDidMount', err); } }
  }
  window.addEventListener('error', function (e) { report('window', e.error || e.message); });
  window.addEventListener('unhandledrejection', function (e) { report('promise', e.reason); });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
