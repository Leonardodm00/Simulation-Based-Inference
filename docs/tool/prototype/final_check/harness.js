// Independent checker's harness: a stand-in for the canvas runtime (DCLogic), a markup tree resolver, a DOM/canvas stub
// that records every string drawn with fillText/strokeText, controllable timers and requestAnimationFrame.
'use strict';
const fs = require('fs');
const path = require('path');
const DIR = '/home/claude/work/viewer_mock/project/';

// ---------- stubs ----------
const CANVAS_TEXT = new Set();
let RAFQ = [], TIMERS = [], TID = 1;
function mkCtx() {
  const noop = () => {};
  const grad = { addColorStop: noop };
  const handler = {
    get(t, k) {
      if (k in t) return t[k];
      if (k === 'measureText') return (s) => ({ width: 7 * String(s).length, actualBoundingBoxAscent: 8, actualBoundingBoxDescent: 2 });
      if (k === 'fillText' || k === 'strokeText') return (s) => { CANVAS_TEXT.add(String(s)); };
      if (/^create(Linear|Radial|Conic)Gradient$/.test(k)) return () => grad;
      if (k === 'createPattern') return () => ({});
      if (k === 'getImageData' || k === 'createImageData') return (a, b, w, h) => ({ data: new Uint8ClampedArray(4 * (w || a || 1) * (h || b || 1)), width: w || 1, height: h || 1 });
      if (k === 'getLineDash') return () => [];
      if (k === 'getTransform') return () => ({ a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 });
      if (k === 'isPointInPath') return () => false;
      if (k === 'canvas') return t._canvas;
      return noop;
    },
    set(t, k, v) { t[k] = v; return true; }
  };
  return new Proxy({}, handler);
}
function mkEl(tag, w, h) {
  w = w || 1200; h = h || 800;
  const el = {
    tagName: (tag || 'div').toUpperCase(), width: w, height: h, clientWidth: w, clientHeight: h, offsetWidth: w, offsetHeight: h,
    style: {}, dataset: {}, children: [], childNodes: [], classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    scrollTop: 0, scrollLeft: 0, scrollHeight: h, scrollWidth: w,
    getBoundingClientRect: () => ({ left: 10, top: 10, right: 10 + w, bottom: 10 + h, width: w, height: h, x: 10, y: 10 }),
    getClientRects: () => [],
    addEventListener() {}, removeEventListener() {}, dispatchEvent() {}, setAttribute() {}, getAttribute() { return null }, removeAttribute() {},
    hasAttribute() { return false }, appendChild(c) { return c; }, removeChild(c) { return c; }, insertBefore(c) { return c; }, remove() {},
    querySelector: (q) => mkEl('div', 100, 40), querySelectorAll: () => [mkEl('div', 100, 40)], closest: () => mkEl('div', w, h),
    contains: () => true, focus() {}, blur() {}, scrollIntoView() {}, scrollTo() {}, scrollBy() {}, setPointerCapture() {}, releasePointerCapture() {},
    animate: () => ({ cancel() {}, finished: Promise.resolve() }), cloneNode() { return mkEl(tag, w, h); },
    ownerDocument: null, isConnected: true,
  };
  el.parentElement = el.parentNode = { getBoundingClientRect: el.getBoundingClientRect, clientWidth: w, clientHeight: h, style: {}, appendChild() {}, removeChild() {}, querySelector: el.querySelector, scrollTop: 0, scrollTo() {}, addEventListener() {}, removeEventListener() {} };
  el.offsetParent = el.parentElement;
  const ctx = mkCtx();
  el.getContext = (kind) => { if (kind === 'webgl' || kind === 'webgl2') return null; return ctx; };
  el.toDataURL = () => 'data:,';
  return el;
}
function installGlobals() {
  global.window = global;
  global.devicePixelRatio = 1; global.innerWidth = 1440; global.innerHeight = 900;
  global.requestAnimationFrame = (f) => { RAFQ.push(f); return RAFQ.length; };
  global.cancelAnimationFrame = () => {};
  global.matchMedia = (q) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
  global.addEventListener = () => {}; global.removeEventListener = () => {};
  global.getComputedStyle = () => new Proxy({}, { get: (t, k) => (k === 'getPropertyValue' ? () => '#888888' : '') });
  const doc = {
    hidden: false, visibilityState: 'visible', addEventListener() {}, removeEventListener() {},
    createElement: (t) => mkEl(t, 64, 64), createElementNS: (ns, t) => mkEl(t, 64, 64), createTextNode: () => ({}),
    body: mkEl('body'), documentElement: mkEl('html'), head: mkEl('head'),
    querySelector: () => mkEl('div', 200, 40), querySelectorAll: () => [], getElementById: () => mkEl('div', 200, 40),
    fonts: { ready: Promise.resolve(), load: () => Promise.resolve() }, activeElement: null,
  };
  global.document = doc;
  global.ResizeObserver = class { constructor(f) { this.f = f; } observe() {} unobserve() {} disconnect() {} };
  global.IntersectionObserver = class { constructor(f) { this.f = f; } observe() {} unobserve() {} disconnect() {} };
  global.MutationObserver = class { observe() {} disconnect() {} };
  global.Image = class { constructor() { this.onload = null; } set src(v) {} };
  global.setTimeout = (f, ms) => { const id = TID++; TIMERS.push({ id, f, ms: ms || 0, every: false }); return id; };
  global.clearTimeout = (id) => { TIMERS = TIMERS.filter(t => t.id !== id); };
  global.setInterval = (f, ms) => { const id = TID++; TIMERS.push({ id, f, ms: ms || 0, every: true }); return id; };
  global.clearInterval = global.clearTimeout;
  Object.defineProperty(global, 'navigator', { value: { clipboard: { writeText: () => Promise.resolve() }, userAgent: 'node' }, configurable: true, writable: true });
  global.location = { href: 'about:blank', hash: '' };
  global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
  
  global.HTMLCanvasElement = function () {};
  global.Blob = global.Blob || class {};
  global.URL = global.URL || {};
}
function flush(nFrames, maxTimers) {
  // run queued RAF callbacks and timers a bounded number of times
  let t = 1000;
  for (let k = 0; k < (nFrames || 3); k++) { const q = RAFQ; RAFQ = []; q.forEach(f => { try { f(t += 16); } catch (e) { flush.errors.push(String(e && e.stack || e).slice(0, 300)); } }); }
  for (let k = 0; k < (maxTimers || 30) && TIMERS.length; k++) {
    const tm = TIMERS.shift(); if (tm.every) TIMERS.push(tm);
    try { tm.f(); } catch (e) { flush.errors.push(String(e && e.stack || e).slice(0, 300)); }
  }
}
flush.errors = [];
function clearQueues() { RAFQ = []; TIMERS = []; }

// ---------- frame loading ----------
function loadFrame(name) {
  const html = fs.readFileSync(DIR + name + '.dc.html', 'utf8');
  const markup = html.slice(html.indexOf('<x-dc>') + 6, html.indexOf('</x-dc>'));
  const k = html.lastIndexOf('data-dc-script');
  const tagEnd = html.indexOf('>', k);
  const openTag = html.slice(html.lastIndexOf('<script', k), tagEnd + 1);
  const code = html.slice(tagEnd + 1, html.indexOf('</script>', k));
  const pm = /data-props='([^']*)'/.exec(openTag);
  const propsSpec = pm ? JSON.parse(pm[1]) : {};
  return { html, markup, code, propsSpec, tree: parse(markup) };
}
class DCLogic {
  constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { const prev = this.state || {}; const add = typeof u === 'function' ? u(prev, this.props) : u; this.state = Object.assign({}, prev, add || {}); this._dirty = true; }
  forceUpdate() { this._dirty = true; }
}
function makeComponent(fr, props) {
  installGlobals();
  if (fr.needsThree && !global.THREE) require('/home/claude/work/builder/bundle/three-bundle.js');
  let code = fr.code;
  if (fr.patch) code = fr.patch(code);
  global.__EX = global.__EX || [];
  code = code.replace('function explainFor(DB, id, layer) {', 'function explainFor(DB, id, layer) { var __r = explainFor__o(DB, id, layer); global.__EX.push({ id: id, layer: layer, found: __r.found, labels: __r.sections.map(function (x) { return x.label; }), DB: DB, r: __r }); return __r; }\nfunction explainFor__o(DB, id, layer) {');
  const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
  const defaults = {};
  Object.keys(fr.propsSpec).forEach(k => { if (k[0] !== '$' && fr.propsSpec[k] && 'default' in fr.propsSpec[k]) defaults[k] = fr.propsSpec[k].default; });
  const c = new Component(Object.assign({}, defaults, props || {}));
  return c;
}

// ---------- markup parsing ----------
const VOID = new Set(['br', 'input', 'link', 'meta', 'img', 'hr', 'source', 'area', 'col', 'wbr']);
function parse(src) {
  src = src.replace(/<helmet>[\s\S]*?<\/helmet>/, '').replace(/<!--[\s\S]*?-->/g, '');
  const root = { tag: '#root', attrs: {}, children: [] }, stack = [root];
  const re = /<(\/?)([a-zA-Z][\w-]*)((?:[^>"']|"[^"]*"|'[^']*')*?)(\/?)>|([^<]+)/g; let m;
  while ((m = re.exec(src)) !== null) {
    const top = stack[stack.length - 1];
    if (m[5] !== undefined) { if (m[5].trim()) top.children.push({ text: m[5] }); continue; }
    const tag = m[2].toLowerCase();
    if (m[1]) { // close
      for (let i = stack.length - 1; i > 0; i--) if (stack[i].tag === tag) { stack.length = i; break; }
      continue;
    }
    const attrs = {}; const are = /([^\s=\/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g; let a;
    while ((a = are.exec(m[3])) !== null) attrs[a[1]] = a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : a[4] !== undefined ? a[4] : true;
    const node = { tag, attrs, children: [] };
    top.children.push(node);
    if (!m[4] && !VOID.has(tag)) stack.push(node);
    if (tag === 'style' || tag === 'script') { const end = src.indexOf('</' + tag, re.lastIndex); re.lastIndex = end < 0 ? src.length : end; }
  }
  return root;
}
const HOLE = /\{\{\s*([^}]*?)\s*\}\}/g;
function holesOf(s) { const out = []; let m; HOLE.lastIndex = 0; while ((m = HOLE.exec(s)) !== null) out.push(m[1]); return out; }

// ---------- resolving ----------
function render(tree, vals) {
  const R = { unresolved: new Set(), notList: new Set(), texts: [], tours: new Set(), tourEls: [], events: [], inputs: [], links: [], nodes: 0 };
  function look(p, sc) {
    if (p === 'true') return true; if (p === 'false') return false; if (/^-?\d+(\.\d+)?$/.test(p)) return Number(p);
    const parts = p.split('.'); let v, found = false;
    for (let i = sc.length - 1; i >= 0; i--) if (Object.prototype.hasOwnProperty.call(sc[i], parts[0])) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]];
    return v;
  }
  function sub(s, sc, where) {
    if (typeof s !== 'string') return s;
    const hs = holesOf(s);
    if (hs.length === 1 && s.trim() === '{{ ' + hs[0] + ' }}' || (hs.length === 1 && /^\s*\{\{[^}]*\}\}\s*$/.test(s))) {
      const v = look(hs[0], sc); if (v === undefined) R.unresolved.add(hs[0] + (where ? ' @' + where : '')); return v;
    }
    return s.replace(HOLE, (mm, p) => { const v = look(p, sc); if (v === undefined) R.unresolved.add(p + (where ? ' @' + where : '')); return v == null ? '' : String(v); });
  }
  const TEXT_ATTRS = ['title', 'aria-label', 'placeholder', 'alt', 'value', 'label'];
  function walk(node, sc, anc) {
    R.nodes++;
    if (node.text !== undefined) { const t = sub(node.text, sc, 'text'); if (t != null && String(t).trim()) R.texts.push({ t: String(t), anc }); return; }
    const tag = node.tag;
    if (tag === 'sc-if') {
      const hv = node.attrs.value; const hs = holesOf(hv || '');
      const v = hs.length ? look(hs[0], sc) : undefined; if (v === undefined) R.unresolved.add((hs[0] || '?') + ' @sc-if');
      if (v) node.children.forEach(ch => walk(ch, sc, anc)); return;
    }
    if (tag === 'sc-for') {
      const hs = holesOf(node.attrs.list || ''); const arr = hs.length ? look(hs[0], sc) : undefined; const as = node.attrs.as;
      if (!Array.isArray(arr)) { R.notList.add(hs[0]); return; }
      arr.forEach((it, ix) => { const s2 = {}; s2[as] = it; s2.$index = ix; node.children.forEach(ch => walk(ch, sc.concat([s2]), anc)); }); return;
    }
    const ra = {};
    Object.keys(node.attrs).forEach(k => { ra[k] = sub(node.attrs[k], sc, tag + '[' + k + ']'); });
    const label = tag + (ra['data-tour'] ? '#' + ra['data-tour'] : '');
    const el = { tag, attrs: ra, raw: node.attrs, anc: anc.concat([label]), sc };
    if (ra['data-tour']) { R.tours.add(String(ra['data-tour'])); R.tourEls.push(el); }
    TEXT_ATTRS.forEach(k => { if (typeof ra[k] === 'string' && ra[k].trim() && !(k === 'value' && tag !== 'button')) R.texts.push({ t: ra[k], anc: el.anc, attr: k }); });
    Object.keys(ra).forEach(k => { if (/^on[A-Z]/.test(k)) R.events.push({ type: k, fn: ra[k], el, raw: node.attrs[k] }); });
    if (tag === 'input' || tag === 'textarea' || tag === 'select') R.inputs.push(el);
    if (tag === 'a' && ra.href) R.links.push(ra.href);
    const t0 = R.texts.length;
    node.children.forEach(ch => walk(ch, sc, el.anc));
    el.text = R.texts.slice(t0).filter(x => !x.attr).map(x => x.t).join(' ').replace(/\s+/g, ' ').trim();
  }
  walk(tree, [{}], []);
  return R;
}
function fakeEvent(el, extra) {
  const tgt = mkEl(el ? el.tag : 'div', 200, 40);
  tgt.value = el && el.attrs && el.attrs.value !== undefined ? el.attrs.value : '';
  tgt.checked = el && el.attrs && !!el.attrs.checked;
  tgt.dataset = {};
  Object.keys((el && el.attrs) || {}).forEach(k => { if (k.startsWith('data-')) tgt.dataset[k.slice(5).replace(/-(\w)/g, (m, c) => c.toUpperCase())] = el.attrs[k]; });
  tgt.getAttribute = (k) => (el && el.attrs ? (el.attrs[k] === undefined ? null : el.attrs[k]) : null);
  const ev = { target: tgt, currentTarget: tgt, preventDefault() {}, stopPropagation() {}, key: 'Enter', clientX: 100, clientY: 100, offsetX: 100, offsetY: 100, button: 0, pointerId: 1, deltaY: 0, shiftKey: false, nativeEvent: {} };
  return Object.assign(ev, extra || {});
}
module.exports = { loadFrame, makeComponent, render, flush, clearQueues, CANVAS_TEXT, mkEl, fakeEvent, parse, holesOf, DIR };
