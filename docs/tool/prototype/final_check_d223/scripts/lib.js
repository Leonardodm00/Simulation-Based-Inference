// My own stand-in for the canvas runtime (not the frames' checks). Loads a frame's component from the BUILT file.
const fs = require('fs');
function loadComponent(dir) {
  const src = fs.readFileSync(dir + '/script.js', 'utf8');
  function DCLogic(props) { this.props = props || {}; this.state = null; }
  DCLogic.prototype.setState = function (u) { const cur = this.state || {}; const add = typeof u === 'function' ? u(cur) : u; this.state = Object.assign({}, cur, add || {}); this._dirty = true; };
  DCLogic.prototype.forceUpdate = function () { this._dirty = true; };
  const Component = new Function('DCLogic', src + '\n;return Component;')(DCLogic);
  const pj = JSON.parse(fs.readFileSync(dir + '/props.json', 'utf8')); const props = {};
  Object.keys(pj).forEach(k => { if (k[0] !== '$') props[k] = pj[k].default; });
  return { Component, props };
}
// a recording 2-D context
function fakeCtx(log) {
  const st = { fillStyle: '#000', strokeStyle: '#000', globalAlpha: 1, lineWidth: 1, font: '10px x', textAlign: 'left', textBaseline: 'alphabetic' }; const stack = [];
  const ctx = new Proxy({}, { get(t, k) {
    if (k in st) return st[k];
    if (k === 'measureText') return s => ({ width: String(s).length * 6 });
    if (k === 'save') return () => stack.push(Object.assign({}, st));
    if (k === 'restore') return () => { const p = stack.pop(); if (p) Object.assign(st, p); };
    if (k === 'createLinearGradient' || k === 'createRadialGradient') return () => ({ addColorStop() {} });
    if (k === 'getImageData') return (x, y, w, h) => ({ data: new Uint8ClampedArray(w * h * 4) });
    if (k === 'createImageData') return (w, h) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h });
    if (k === 'canvas') return { width: 100, height: 100 };
    return (...a) => { if (log) log.push([k, a, st.fillStyle, st.strokeStyle, st.globalAlpha, st.font]); };
  }, set(t, k, v) { st[k] = v; return true; } });
  return ctx;
}
function fakeCanvas(w, h, log) { const ctx = fakeCtx(log); return { width: w, height: h, getBoundingClientRect: () => ({ left: 0, top: 0, width: w, height: h, right: w, bottom: h }), getContext: () => ctx, addEventListener() {}, removeEventListener() {}, setPointerCapture() {}, style: {} }; }
module.exports = { loadComponent, fakeCtx, fakeCanvas };
