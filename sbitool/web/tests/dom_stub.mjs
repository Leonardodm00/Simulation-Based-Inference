/* dom_stub.mjs -- a minimal DOM stand-in for the runtime's unit checks in node (no package installed).
 * It implements what runtime.js uses and nothing else: documents, elements (HTML and SVG namespaces),
 * text and comment nodes, insertBefore / appendChild / removeChild / remove, attributes, value and checked
 * properties, style, textContent, event listeners with dispatchEvent. Not a browser: no layout, no parsing.
 * Pure ASCII, LF only. */

class Node {
  constructor(doc) { this.ownerDocument = doc; this.parentNode = null; this.childNodes = []; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  get nextSibling() {
    if (!this.parentNode) return null;
    const s = this.parentNode.childNodes, i = s.indexOf(this);
    return s[i + 1] || null;
  }
  insertBefore(node, ref) {
    if (node.parentNode) node.parentNode.removeChild(node);
    const i = ref == null ? this.childNodes.length : this.childNodes.indexOf(ref);
    if (i < 0) throw new Error('insertBefore: the reference node is not a child');
    this.childNodes.splice(i, 0, node);
    node.parentNode = this;
    return node;
  }
  appendChild(node) { return this.insertBefore(node, null); }
  removeChild(node) {
    const i = this.childNodes.indexOf(node);
    if (i < 0) throw new Error('removeChild: not a child');
    this.childNodes.splice(i, 1);
    node.parentNode = null;
    return node;
  }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  get textContent() { return this.childNodes.map(function (c) { return c.textContent; }).join(''); }
  set textContent(v) {
    this.childNodes.forEach(function (c) { c.parentNode = null; });
    this.childNodes = [];
    if (v !== '' && v != null) this.appendChild(new Text(this.ownerDocument, String(v)));
  }
}

class Text extends Node {
  constructor(doc, s) { super(doc); this.nodeType = 3; this.nodeValue = s; }
  get textContent() { return this.nodeValue; }
  set textContent(v) { this.nodeValue = String(v); }
}

class Comment extends Node {
  constructor(doc, s) { super(doc); this.nodeType = 8; this.nodeValue = s; }
  get textContent() { return ''; }
}

class Element extends Node {
  constructor(doc, tag, ns) {
    super(doc);
    this.nodeType = 1; this.namespaceURI = ns || null; this.localName = tag;
    this.tagName = ns ? tag : tag.toUpperCase();
    this._attrs = new Map(); this._listeners = {}; this.style = {};
    this.value = ''; this.checked = false;
  }
  setAttribute(k, v) { this._attrs.set(k, String(v)); }
  getAttribute(k) { return this._attrs.has(k) ? this._attrs.get(k) : null; }
  hasAttribute(k) { return this._attrs.has(k); }
  removeAttribute(k) { this._attrs.delete(k); }
  get attributes() { return Array.from(this._attrs, function (kv) { return { name: kv[0], value: kv[1] }; }); }
  addEventListener(type, fn) { (this._listeners[type] = this._listeners[type] || []).push(fn); }
  removeEventListener(type, fn) { const l = this._listeners[type] || []; const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); }
  dispatchEvent(ev) {
    ev.target = ev.target || this;
    let el = this;
    while (el && !ev._stopped) {
      (el._listeners && el._listeners[ev.type] || []).slice().forEach(function (fn) { fn.call(el, ev); });
      el = el.parentNode;
    }
    return true;
  }
  /** the descendants (depth first) for which pred is true */
  findAll(pred) {
    const out = [];
    (function walk(n) { n.childNodes.forEach(function (c) { if (c.nodeType === 1 && pred(c)) out.push(c); if (c.nodeType === 1) walk(c); }); })(this);
    return out;
  }
  find(pred) { return this.findAll(pred)[0] || null; }
}

export class Event {
  constructor(type) { this.type = type; this.target = null; this._stopped = false; }
  stopPropagation() { this._stopped = true; }
}

export class Document {
  constructor() {
    this.documentElement = new Element(this, 'html');
    this.head = new Element(this, 'head');
    this.body = new Element(this, 'body');
    this.documentElement.appendChild(this.head);
    this.documentElement.appendChild(this.body);
  }
  createElement(tag) { return new Element(this, String(tag).toLowerCase()); }
  createElementNS(ns, tag) { return new Element(this, tag, ns); }
  createTextNode(s) { return new Text(this, s); }
  createComment(s) { return new Comment(this, s); }
}

/** A rendering of the element tree as text: <tag a="v">children</tag>, comments left out. */
export function serialize(n) {
  if (n.nodeType === 3) return n.nodeValue;
  if (n.nodeType === 8) return '';
  const attrs = n.attributes.map(function (a) { return ' ' + a.name + '="' + a.value + '"'; }).join('');
  return '<' + n.localName + attrs + '>' + n.childNodes.map(serialize).join('') + '</' + n.localName + '>';
}
