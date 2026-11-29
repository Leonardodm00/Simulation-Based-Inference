// node explore.js <Frame> [propsJSON] : default render, then every event of the default state, then a seeded random walk;
// records unresolved holes, forbidden names in rendered text / canvas text, links, tour targets, inputs.
'use strict';
const H = require('./harness.js');
const name = process.argv[2]; const props = process.argv[3] ? JSON.parse(process.argv[3]) : {};
const fr = H.loadFrame(name); fr.needsThree = name === 'Builder';
const RENAME = !!process.env.RENAME;
if (RENAME) fr.patch = (code) => code.replace(/"(A[125])":(\s*)"A[125]"/g, '"$1":$2"Zq$1"').replace(/"label":(\s*)"A([125])/g, '"label":$1"ZqA$2').replace(/"synth":(\s*)"Synthetic tutorial data"/g, '"synth":$1"ZqSynth"');
const LEFT = /[_^]\{|\}\(|\b[a-z]+_\{/;
const ARMTOK = /(^|[^\w@-])A[125](?![\w])/;
const FORBID = /S-A\d|Giulia|LindDUP|\bD-\d{2,3}\b/i;
const out = { frame: name, props, renders: 0, unresolved: {}, notList: {}, forbidden: {}, links: new Set(), tours: new Set(), errors: {}, eventsFired: 0, leftMarks: {}, armLeft: {}, canvasForbidden: new Set() };
function rec(R, tag) {
  out.renders++;
  R.unresolved.forEach(u => { out.unresolved[u] = out.unresolved[u] || tag; });
  R.notList.forEach(u => { out.notList[u] = out.notList[u] || tag; });
  R.texts.forEach(x => { if (LEFT.test(x.t)) { out.leftMarks[x.t.slice(0, 80)] = tag; }
    const isCfg = /^\s*[\{\[]/.test(x.t) || x.anc.some(a => /^(pre|code|textarea)/.test(a));
    if (RENAME && !isCfg && ARMTOK.test(x.t)) out.armLeft[x.t.slice(0, 100)] = tag + ' ' + x.anc.slice(-2).join('>');
  });
  R.texts.forEach(x => { const m = FORBID.exec(x.t); if (m) { const inCfg = /^\s*\{/.test(x.t) && x.anc.some(a => /pre/.test(a)); out.forbidden[(inCfg ? '[config block] ' : '') + x.t.slice(Math.max(0, m.index - 70), m.index + 50)] = tag + ' ' + x.anc.slice(-2).join('>'); } });
  R.links.forEach(l => out.links.add(l)); R.tours.forEach(t => out.tours.add(t));
}
function err(e, tag) { const k = String(e && e.message || e).slice(0, 200); out.errors[k] = out.errors[k] || tag; }
function rv(c, tag) { let v; try { v = c.renderVals(); } catch (e) { err(e, tag + ' renderVals'); return null; } const R = H.render(fr.tree, v); rec(R, tag); return { v, R }; }
function attachRefs(R) { R.events.forEach(() => {}); }
let rnd = 12345; const rand = () => (rnd = (rnd * 1103515245 + 12345) % 2147483648) / 2147483648;
function fire(c, e, tag) {
  if (typeof e.fn !== 'function') return;
  let extra = {};
  if (e.type === 'onChange' || e.type === 'onInput') {
    const a = e.el.attrs; let val = a.value;
    if (a.type === 'range' || a.type === 'number') { const lo = +a.min || 0, hi = +(a.max === undefined ? 1 : a.max); val = String(lo + (hi - lo) * rand()); }
    else if (a.type === 'checkbox') { extra.checked = !a.checked; }
    else if (e.el.tag === 'textarea' || a.type === 'text' || !a.type) val = (a.value || '') + '';
    const ev = H.fakeEvent(e.el); ev.target.value = val; if ('checked' in extra) ev.target.checked = extra.checked;
    try { e.fn(ev); } catch (x) { err(x, tag + ' ' + e.raw); }
  } else if (/^on(Click|PointerDown|MouseDown|KeyDown|PointerUp|MouseEnter|PointerEnter|Focus)$/.test(e.type)) {
    try { e.fn(H.fakeEvent(e.el)); } catch (x) { err(x, tag + ' ' + e.raw); }
  } else return;
  out.eventsFired++;
  H.flush(2, 10);
}
function refsAll(R) { // call ref callbacks with element stubs so drawing runs
  R.events.length; // refs are 'ref' attrs
}
function callRefs(c, v, R) {
  const seen = new Set();
  (function walkTree(R) {})(R);
}
// ref attributes: find attrs named ref
function refsOf(tree, v) {
  const R = H.render(tree, v), fns = [];
  return fns;
}
const c = H.makeComponent(fr, props);
let r = rv(c, 'default');
// mount refs
function mount(c, R) {
  // find all ref= attributes resolved in R: re-walk with a collector
}
const allRefs = (v) => { const fns = []; Object.keys(v).forEach(k => { if (/^(set|ref)[A-Z]/.test(k) && typeof v[k] === 'function') fns.push(v[k]); }); return fns; };
try { allRefs(r.v).forEach(f => { try { f(H.mkEl('canvas', 1200, 700)); } catch (e) { err(e, 'ref'); } }); if (c.componentDidMount) c.componentDidMount(); } catch (e) { err(e, 'mount'); }
H.flush(4, 20);
if (c.componentDidUpdate) try { c.componentDidUpdate({}, {}); } catch (e) { err(e, 'didUpdate'); }
r = rv(c, 'after mount');
// every event of the default state, each from a fresh component
const evCount = r.R.events.length;
for (let i = 0; i < evCount; i++) {
  const c2 = H.makeComponent(fr, props); let r2 = rv(c2, 'fresh'); if (!r2) continue;
  allRefs(r2.v).forEach(f => { try { f(H.mkEl('canvas', 1200, 700)); } catch (e) {} });
  const e = r2.R.events[i]; if (!e) continue;
  fire(c2, e, 'ev#' + i + ' ' + e.raw + ' ' + e.el.anc.slice(-1));
  const r3 = rv(c2, 'after ev#' + i + ' ' + e.raw + ' (' + e.el.anc.slice(-2).join('>') + ')');
  if (c2.componentDidUpdate) try { c2.componentDidUpdate({}, {}); } catch (x) { err(x, 'didUpdate ev#' + i); }
  // one more level: every event of that state
  if (r3) r3.R.events.forEach((e2, j) => { if (j % 3 === i % 3) { fire(c2, e2, 'ev#' + i + '/' + j + ' ' + e2.raw); rv(c2, 'after ev#' + i + '/' + j + ' ' + e2.raw); } });
}
// random walk
const STEPS = +(process.env.STEPS || 400);
const c3 = H.makeComponent(fr, props); let r4 = rv(c3, 'walk0');
allRefs(r4.v).forEach(f => { try { f(H.mkEl('canvas', 1200, 700)); } catch (e) {} });
for (let s = 0; s < STEPS && r4; s++) {
  const evs = r4.R.events.filter(e => typeof e.fn === 'function'); if (!evs.length) break;
  const e = evs[Math.floor(rand() * evs.length)];
  fire(c3, e, 'walk' + s);
  if (c3.componentDidUpdate) try { c3.componentDidUpdate({}, {}); } catch (x) { err(x, 'didUpdate walk' + s); }
  r4 = rv(c3, 'walk step ' + s + ' after ' + e.raw + ' (' + e.el.anc.slice(-2).join('>') + ')') || r4;
}
H.CANVAS_TEXT.forEach(t => { if (FORBID.test(t)) out.canvasForbidden.add(t); if (RENAME && ARMTOK.test(t)) out.armLeft['[canvas] ' + t] = 'canvas'; });
const exs = {}; (global.__EX || []).forEach(e => { if (!e.id) return; const k = e.id; exs[k] = exs[k] || { found: e.found, layers: new Set() }; exs[k].layers.add(e.layer); if (!e.found) exs[k].found = false; });
out.explained = Object.fromEntries(Object.entries(exs).map(([k, x]) => [k, { found: x.found, layers: [...x.layers] }]));
out.flushErrors = [...new Set(H.flush.errors)].slice(0, 10);
out.links = [...out.links]; out.tours = [...out.tours]; out.canvasForbidden = [...out.canvasForbidden]; out.canvasTextCount = H.CANVAS_TEXT.size;
require('fs').writeFileSync('/home/claude/work/final_check/out_explore_' + name + (RENAME ? '_RENAME' : '') + (process.argv[3] ? '_' + Object.values(props).join('_') : '') + '.json', JSON.stringify(out, null, 1));
require('fs').writeFileSync('/home/claude/work/final_check/canvas_text_' + name + '.txt', [...H.CANVAS_TEXT].join('\n'));
console.log(JSON.stringify({ frame: name, props, rename: RENAME, leftMarks: Object.keys(out.leftMarks).length, armLeft: Object.keys(out.armLeft).length, explained: Object.keys(out.explained).length, notFound: Object.entries(out.explained).filter(([k, x]) => !x.found).map(([k]) => k), renders: out.renders, events: out.eventsFired, unresolved: Object.keys(out.unresolved).length, notList: Object.keys(out.notList).length, forbidden: Object.keys(out.forbidden).length, canvasForbidden: out.canvasForbidden.length, errors: Object.keys(out.errors).length, flushErrors: out.flushErrors.length, links: out.links }));
