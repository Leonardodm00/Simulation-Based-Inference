// Independent harness: a stand-in DCLogic, a generic renderer of the <x-dc> markup into a tree
// (holes, sc-if, sc-for, refs called with stub elements), canvas stubs that log text and colours.
'use strict';
const fs = require('fs');
function loadFrame(path) {
  const html = fs.readFileSync(path, 'utf8');
  const css = html.slice(html.indexOf('<style>') + 7, html.indexOf('</style>'));
  const markup = html.slice(html.indexOf('</helmet>') + 9, html.indexOf('</x-dc>'));
  const sTag = html.indexOf('<script type="text/x-dc" data-dc-script');
  const sOpen = html.indexOf('>', sTag) + 1;
  const code = html.slice(sOpen, html.lastIndexOf('</script>'));
  const props = JSON.parse(/data-props='([^']*)'/.exec(html)[1]);
  return { html, css, markup, code, props };
}
// ---------------- stand-in runtime
function makeComponent(code) {
  class DCLogic {
    constructor(props) { this.props = props || {}; this.state = null; }
    setState(u) {
      const patch = typeof u === 'function' ? u(this.state || {}) : u;
      this.state = Object.assign({}, this.state || {}, patch || {});
      this.__renders = (this.__renders || 0) + 1;
      if (this.__depth > 50) throw new Error('setState loop');
      this.__depth = (this.__depth || 0) + 1;
      try { if (this.componentDidUpdate) this.componentDidUpdate(); } finally { this.__depth--; }
    }
  }
  return new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
}
// ---------------- canvas stub
const canvasLog = [];
function stubEl(tag, w, h) {
  const st = { fillStyle: '#000000', strokeStyle: '#000000', font: '', globalAlpha: 1 };
  const stack = [];
  const ctx = new Proxy(st, {
    get(t, k) {
      if (k in t) return t[k];
      if (k === 'measureText') return s => ({ width: 6 * String(s).length });
      if (k === 'save') return () => stack.push(Object.assign({}, t));
      if (k === 'restore') return () => { const o = stack.pop(); if (o) Object.assign(t, o); };
      if (k === 'createLinearGradient' || k === 'createRadialGradient') return () => ({ addColorStop() {} });
      if (k === 'getImageData' || k === 'createImageData') return (a, b, c, d) => ({ data: new Uint8ClampedArray(4 * (c || a || 1) * (d || b || 1)), width: c || a, height: d || b });
      return (...a) => { if (k === 'fillText' || k === 'strokeText') canvasLog.push({ el: el.__id, text: String(a[0]), fill: t.fillStyle, stroke: t.strokeStyle }); else if (k === 'fillRect' || k === 'fill') canvasLog.push({ el: el.__id, rect: true, fill: t.fillStyle }); };
    },
    set(t, k, v) { t[k] = v; return true; }
  });
  const L = {};
  const el = { __id: tag, tagName: 'CANVAS', width: w || 400, height: h || 300, style: {}, clientWidth: w || 400, clientHeight: h || 300, offsetWidth: w || 400, offsetHeight: h || 300,
    getContext: () => ctx, getBoundingClientRect: () => ({ left: 0, top: 0, x: 0, y: 0, width: w || 400, height: h || 300, right: w || 400, bottom: h || 300 }),
    addEventListener(t, f) { L[t] = f; }, removeEventListener(t) { delete L[t]; }, L,
    querySelector: () => null, querySelectorAll: () => [], scrollIntoView() {}, focus() {}, contains: () => false,
    setAttribute() {}, getAttribute: () => null, closest: () => null, parentElement: null };
  return el;
}
// ---------------- markup -> template tree
function parseTemplate(src) {
  const root = { tag: '#root', attrs: [], children: [] }, stack = [root];
  const re = /<!--[\s\S]*?-->|<(\/?)([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^\s=>\/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'))?)*)\s*(\/?)>|([^<]+)/g;
  const VOID = new Set(['input', 'br', 'img', 'hr', 'meta', 'link', 'source', 'col', 'wbr', 'path', 'rect', 'circle', 'line', 'polyline', 'polygon', 'stop', 'ellipse']);
  let m;
  while ((m = re.exec(src)) !== null) {
    if (m[0].startsWith('<!--')) continue;
    if (m[5] !== undefined) { stack[stack.length - 1].children.push({ text: m[5] }); continue; }
    const close = m[1] === '/', tag = m[2].toLowerCase();
    if (close) { for (let i = stack.length - 1; i > 0; i--) if (stack[i].tag === tag) { stack.length = i; break; } continue; }
    const attrs = []; const ar = /([^\s=>\/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?/g; let a;
    while ((a = ar.exec(m[3])) !== null) attrs.push([a[1], a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : '']);
    const node = { tag, attrs, children: [] };
    stack[stack.length - 1].children.push(node);
    if (!(m[4] === '/' || VOID.has(tag))) stack.push(node);
  }
  return root;
}
// ---------------- render
function makeRenderer(markup) {
  const T = parseTemplate(markup);
  const refSeen = new Map();
  function look(path, scopes, vals, miss) {
    const parts = path.split('.');
    if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false;
    for (let i = scopes.length - 1; i >= 0; i--) if (Object.prototype.hasOwnProperty.call(scopes[i], parts[0])) { v = scopes[i][parts[0]]; found = true; break; }
    if (!found) { if (!(parts[0] in vals)) { miss.add(path); return undefined; } v = vals[parts[0]]; }
    for (let i = 1; i < parts.length; i++) { if (v == null) { miss.add(path); return undefined; } if (!(parts[i] in Object(v))) { miss.add(path); return undefined; } v = v[parts[i]]; }
    return v;
  }
  function render(vals, opt) {
    opt = opt || {};
    const miss = new Set(), handlers = [];
    function sub(str, scopes) {
      const one = /^\s*\{\{\s*([^}\s]+)\s*\}\}\s*$/.exec(str);
      if (one) { const v = look(one[1], scopes, vals, miss); return { v, path: one[1] }; }
      return { v: str.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (_, p) => { const v = look(p, scopes, vals, miss); return v === undefined ? '' : String(v); }) };
    }
    function walk(node, scopes, out) {
      for (const ch of node.children) {
        if (ch.text !== undefined) {
          const t = ch.text.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (_, p) => { const v = look(p, scopes, vals, miss); return v === undefined || v === null ? '' : typeof v === 'function' ? '[fn]' : String(v); });
          out.children.push({ text: t, hole: /\{\{/.test(ch.text) }); continue;
        }
        const A = Object.fromEntries(ch.attrs);
        if (ch.tag === 'sc-if') { const c = sub(A.value || '', scopes).v; if (c) walk(ch, scopes, out); continue; }
        if (ch.tag === 'sc-for') {
          const L = sub(A.list || '', scopes).v; if (!Array.isArray(L)) { miss.add('LIST:' + A.list); continue; }
          L.forEach((it, i) => { const s2 = {}; s2[A.as] = it; walk(ch, scopes.concat([s2]), out); }); continue;
        }
        const n = { tag: ch.tag, attrs: {}, on: {}, children: [], parent: out };
        for (const [k, raw] of ch.attrs) {
          const r = sub(raw, scopes);
          if (typeof r.v === 'function') {
            if (k === 'ref') { n.ref = r.v; if (!refSeen.has(r.v)) { const el = stubEl((A['data-tour'] || ch.tag) + ':' + r.path, 520, 300); refSeen.set(r.v, el); if (opt.refs !== false) try { r.v(el); } catch (e) { n.refErr = String(e); } } n.el = refSeen.get(r.v); }
            else { n.on[k.toLowerCase()] = r.v; handlers.push(r.v); }
          } else n.attrs[k] = r.v === undefined ? '' : String(r.v);
        }
        out.children.push(n); walk(ch, scopes, n);
      }
    }
    const root = { tag: '#root', attrs: {}, on: {}, children: [] };
    walk(T, [{}], root);
    return { root, miss };
  }
  return { render, T, refSeen };
}
// ---------------- tree queries
function* nodes(n) { yield n; for (const c of n.children || []) if (c.tag) yield* nodes(c); }
function text(n) { if (n.text !== undefined) return n.text; return (n.children || []).map(text).join(n.tag === 'p' || n.tag === 'div' || n.tag === 'li' ? ' ' : ''); }
function vtext(n) { // visible text: skip aria-hidden and <style>
  if (n.text !== undefined) return n.text; if (n.attrs && (n.attrs['aria-hidden'] === 'true' || n.tag === 'style' || n.tag === 'script')) return '';
  return (n.children || []).map(c => vtext(c)).join(' '); }
function byTour(root, t) { const out = []; for (const n of nodes(root)) if (n.attrs && n.attrs['data-tour'] === t) out.push(n); return out; }
function tours(root) { const s = new Set(); for (const n of nodes(root)) if (n.attrs && n.attrs['data-tour']) s.add(n.attrs['data-tour']); return s; }
function find(root, pred) { const out = []; for (const n of nodes(root)) if (n.tag && pred(n)) out.push(n); return out; }
function norm(s) { return String(s).replace(/\s+/g, ' ').trim(); }
// ---------------- fake hosts
function benchHost() { const q = []; let id = 0, now = 0; const frames = [];
  const H = { q, frames, extra: { timer: { set(f, ms) { q.push({ id: ++id, f, at: now + ms }); return id; }, clear(i) { const k = q.findIndex(x => x.id === i); if (k >= 0) q.splice(k, 1); } },
      raf: f => { frames.push(f); return frames.length; }, caf: () => {}, now: () => '2026-11-29 12:00' } };
  H.flush = (limit) => { let k = 0; while (q.length && k++ < (limit || 20000)) { q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); } return k; };
  H.pending = () => q.length; return H; }
function anHost() { const H = { t: Date.UTC(2026, 10, 29, 12, 0), timers: [], rafs: [], id: 0 };
  H.extra = { now: () => H.t, setTimeout: (f, ms) => { const id = ++H.id; H.timers.push({ id, at: H.t + ms, f }); return id; }, clearTimeout: id => { H.timers = H.timers.filter(x => x.id !== id); },
    raf: f => { const id = ++H.id; H.rafs.push({ id, f }); return id; }, caf: id => { H.rafs = H.rafs.filter(x => x.id !== id); }, reduced: false };
  H.step = ms => { H.t += ms; const due = H.timers.filter(x => x.at <= H.t); H.timers = H.timers.filter(x => x.at > H.t); due.forEach(x => x.f()); };
  H.flush = (limit) => { let k = 0; while (H.timers.length && k++ < (limit || 5000)) H.step(30); return k; };
  H.pending = () => H.timers.length; return H; }
function setupGlobals() {
  global.window = global; global.devicePixelRatio = 1; global.innerWidth = 1440; global.innerHeight = 900;
  global.document = { hidden: false, addEventListener() {}, removeEventListener() {}, activeElement: null, querySelector: () => null };
  global.addEventListener = () => {}; global.removeEventListener = () => {};
  global.ResizeObserver = class { constructor(f) { this.f = f; } observe() {} unobserve() {} disconnect() {} };
  global.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
}
module.exports = { loadFrame, makeComponent, makeRenderer, stubEl, canvasLog, nodes, text, vtext, byTour, tours, find, norm, benchHost, anHost, setupGlobals };
