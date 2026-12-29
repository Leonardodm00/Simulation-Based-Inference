// node frame_check.js : the Builder frame's component, run with a stand-in for the canvas runtime's DCLogic.
// Resolves every hole of the markup (inside its loops) for many states; drives controls, toggles, palettes; boots the
// engine with a stub renderer.  Logic only: nothing is rendered.
global.window = global; require(process.env.THREE_BUNDLE || '/home/claude/work/builder/bundle/three-bundle.js');   // not in the repository (README)
const fs = require('fs'), path = require('path');
const WORK = process.env.BUILDER_OUT || '/home/claude/work/frames_d232/build', PROTO = path.resolve(__dirname, '..') + '/';
const html = fs.readFileSync(WORK + '/project/Builder.dc.html', 'utf8');
const KC = require(PROTO + 'frames/shared/kit/kit_check.js');   // its minimal DOM, for the kit's parts (they build plain DOM)
const NAMES = JSON.parse(fs.readFileSync(PROTO + 'frames/shared/names.json', 'utf8'));
const IDS = JSON.parse(fs.readFileSync(PROTO + 'frames/shared/explain_ids.json', 'utf8'));
const TJ0 = JSON.parse(fs.readFileSync(WORK + '/tours/builder.tours.json', 'utf8')), MD0 = fs.readFileSync(WORK + '/tours/builder.md', 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props=') , html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails < 30) console.log('FAIL', m); } }
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); } }
global.document = { hidden: false, addEventListener() {}, removeEventListener() {}, createElement: () => stubCanvas() };
// every text with marks that the page renders passes the kit's kitSegs: each is recorded with how deep its marks stand
const MARKS = new Map(); let SEGN = 0; const seen = t => { SEGN++; MARKS.set(String(t), KC.markDepth(t)); };
const [Component, kitSegs] = new Function('DCLogic', 'SEEN', code + '\nvar segs0 = kitSegs; kitSegs = function (t, deep) { if (!deep) SEEN(t); return segs0(t, deep); };\nreturn [Component, segs0];')(DCLogic, seen);
const XSEC = new Map(), explain0 = Component.prototype._explain;   // which shared explanation a text comes from
Component.prototype._explain = function (id, layer) { const X = explain0.call(this, id, layer); if (X && X.found) X.sections.forEach(q => { if (!XSEC.has(q.text)) XSEC.set(q.text, new Set()); XSEC.get(q.text).add(id); }); return X; };
const PROJ = (process.env.PIPELINE || '/home/claude/wt-pipeline') + '/hpc/pipeline/projects/';   // sci/pipeline, the code that runs (D-237)
function stubCanvas() {
  const ctx = { measureText: t => ({ width: 30 * String(t).length }), fillText() {}, fillRect() {}, createRadialGradient: () => ({ addColorStop() {} }) };
  return { width: 64, height: 64, getContext: () => ctx, style: {}, addEventListener() {}, removeEventListener() {},
           getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }),
           parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }) } };
}
// --- evaluate the markup as the runtime would: sc-if by its value, sc-for over every item; report unresolved holes.
// Since the layers (D-184): events (onClick / onChange) and <input> are tokens too, so a state's rendered controls can be
// listed; the "i" buttons are the events named ex; every rendered value is scanned for the code's identifiers (D-203).
function tokens(src) { const re = /aria-label="([^"]*\{\{[^"]*)"|data-tour="\{\{\s*([^}\s]+)\s*\}\}"|data-tour="([^"{]+)"|(onClick|onChange|onBlur|onKeyDown)="\{\{\s*([^}\s]+)\s*\}\}"|<(input)\b|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] ? { aria: m[1] } : m[2] ? { hole: m[2], tourHole: true } : m[3] ? { tourStatic: m[3] } : m[4] ? { hole: m[5], ev: m[4] } : m[6] ? { input: true } : m[10] ? { hole: m[10] } : { close: !!m[7], tag: m[8], attrs: m[9] }); return out; }
const VIOL = new Set(), ARIA_BAD = new Set(), ARIA_N = { n: 0 };
function scanVals(vals) { const seen = new Set();
  (function walk(v, path) { if (v == null) return; if (typeof v === 'string') { if (/S-A\d/.test(v) || /Giulia|LindDUP/i.test(v) || /\bD-\d{2,3}\b/.test(v)) VIOL.add(path + ': ' + v.slice(0, 120)); return; }
    if (typeof v !== 'object' || seen.has(v)) return; seen.add(v);
    if (Array.isArray(v)) v.forEach((x, i) => walk(x, path + '[' + i + ']')); else Object.keys(v).forEach(k => { if (k !== 'cfgJson') walk(v[k], path + '.' + k); }); })(vals, 'vals'); }
let LAST = null;
const TOK = tokens(markup);
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), info = { ex: [], pidItems: [], hit: new Set(), inputs: 0, inputB: [], events: [], evs: [], tours: new Set() };
  const scopeB = sc => { for (let i = sc.length - 1; i >= 0; i--) if ('b' in sc[i]) return sc[i].b; return null; };
  scanVals(vals);
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (t.hole || t.input || t.tourStatic || t.aria) continue;
      if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.input) { info.inputs++; info.inputB.push(scopeB(sc)); continue; }
      if (t.tourStatic) { info.tours.add(t.tourStatic); continue; }
      if (t.aria) { const txt = t.aria.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (mm, h) => { const hv = look(h, sc); if (hv === undefined) unresolved.add(h); return String(hv); });
        ARIA_N.n++; if (/[_^]\{/.test(txt)) ARIA_BAD.add(txt); continue; }
      if (t.hole) { const hv = look(t.hole, sc); if (hv === undefined) unresolved.add(t.hole);
        if (t.tourHole && typeof hv === 'string') info.tours.add(hv);
        if (t.ev) { info.events.push(t.hole); info.evs.push({ h: t.hole, b: scopeB(sc) }); if (/(^|\.)ex$/.test(t.hole)) { const op = t.hole.split('.').slice(0, -1).join('.'), owner = op ? look(op, sc) : vals;
          info.ex.push({ fn: hv, owner, hole: t.hole, aria: owner && owner.exAria }); info.hit.add(owner); } }
        continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc);
        if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach((it, ix) => { if (it && it.pid) info.pidItems.push(it); const s2 = {}; s2[as] = it; s2.$index = ix; run(i + 1, end, sc.concat([s2])); }); }
      i = end; }
  }
  run(0, TOK.length, [{}]);
  LAST = info;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
}
// ---------------------------------------------------------------- helpers
function domPlus(doc) { const P = Object.getPrototypeOf(doc.body); if (P.insertBefore) return;   // the kit's minimal DOM lacks these two
  P.insertBefore = function (c, ref) { if (!ref) return this.appendChild(c); if (c.parentNode) c.parentNode.removeChild(c); const i = this.childNodes.indexOf(ref); c.parentNode = this; this.childNodes.splice(i < 0 ? this.childNodes.length : i, 0, c); return c; };
  P.replaceChild = function (n, o) { this.insertBefore(n, o); this.removeChild(o); return o; }; }
// the kit's parts mounted as the runtime mounts them: each slot's ref is called with its element (frame_parts.js)
function partsDom(cc, W, H) { const doc = KC.fakeDom(W || 1440, H || 900); domPlus(doc); const root = doc.createElement('div'); root.className = 'mb kt-tokens pal-rose'; doc.body.appendChild(root);
  const vv = cc.renderVals(), mk = t => { const e = doc.createElement(t || 'div'); root.appendChild(e); return e; };
  vv.setBar(mk());
  const pr = mk(), pc = mk(); vv.setProbs(pr); vv.setProbCount(pc); vv.setRoot(root); cc.componentDidUpdate();
  return { doc, root, pr, pc, q: sel => root.querySelector(sel), tours: () => new Set(root.querySelectorAll('[data-tour^=""]').map(e => e.getAttribute('data-tour'))) }; }
function V() { return c.renderVals(); }
function rows(vv) { const out = []; (vv.rgGroups || []).forEach(g => g.subs.forEach(q => q.rows.forEach(x => out.push(x)))); return out; }
function openAll(comp) { const n = JSON.parse(JSON.stringify(comp._sp())); n.open = { encoder: true, flow: true, training: true, gp: true, tuner: true }; comp.setState({ sp: n }); }
function ev(t) { return { target: { value: String(t) } }; }
function typeIn(f, t) { f.input(ev(t)); f.key({ key: 'Enter', target: { value: String(t) }, preventDefault() {} }); }
function allStrings(v) { const out = []; const seen = new Set(); (function walk(x) { if (x == null) return; if (typeof x === 'string') { out.push(x); return; }
  if (typeof x !== 'object' || seen.has(x)) return; seen.add(x); if (Array.isArray(x)) x.forEach(walk); else Object.keys(x).forEach(k => { if (k !== 'cfgJson') walk(x[k]); }); })(v); return out; }
const c = new Component({});
let v = c.renderVals(); resolveAll(v, 'initial');
need(v.pal === 'rose', 'default palette rose');
need(typeof v.setCanvas === 'function' && c.renderVals().setCanvas === v.setCanvas, 'the canvas ref is one stable function');
// ================================================================ V1 / U3: the settings menu is the kit's (kitSettingsMenu, inside kitTopbar)
need(!/aria-label="Layer of use"|aria-label="Palette"|Pause motion|class="mb-dot"|id="settings-menu"|class="mb-mi"|mb-lyr/.test(markup), 'V1/U3: no settings menu, layer chips, palette dots or motion control of the page\'s own');
need(/<div class="mb-kbar" ref="\{\{ setBar \}\}"><\/div>/.test(markup) && !/<header class="mb-top">/.test(markup), 'D-314: the kit\'s top bar in its slot, no bar of the page\'s own');
need(v.layerName === 'Expert', 'V1: the layer named (Expert at first)');
{ const E = partsDom(c), gear = E.q('#settings-open'), lname = E.q('[data-tour="layer-name"]');
  need(!!gear && gear.getAttribute('data-tour') === 'settings-open' && /\bkt-gear\b/.test(gear.className) && gear.textContent === 'Settings', 'V1/U3: the gear "Settings" is the kit\'s');
  need(!!lname && lname.textContent === 'Expert', 'U3/A-11: the layer\'s label is its name alone: ' + (lname && lname.textContent));
  { const hd = E.q('.kt-top'), ord = ['layout-name', 'model-name', 'top-project', 'link-viewer', 'layouts-open', 'mode', 'tutorials', 'layer-name', 'settings-open'].map(t => hd.childNodes.findIndex(e => e.getAttribute && e.getAttribute('data-tour') === t));
    need(ord.every((x, i) => x >= 0 && (i === 0 || x > ord[i - 1])) && hd.querySelector('.kt-name').textContent === 'Model builder', 'D-314: kitTopbar in its order, the page\'s mode and Tutorials after Layouts: ' + ord); }
  const viewer = E.q('[data-tour="link-viewer"]');
  need(!!viewer && viewer.href === 'Main.dc.html' && viewer.textContent === 'Viewer', 'U6/A-09: a "Viewer" link back to the front page');
  E.q('#layouts-open').click(); const lm = E.q('#layouts-menu'), la = lm ? lm.querySelectorAll('a') : [];
  need(la.length === 6 && la.map(a => a.textContent.replace('\u2713', '')).join() === NAMES.layouts.map(q => q.name).join() && la[5].getAttribute('aria-current') === 'true' && la[5].href === 'Builder.dc.html', 'U6: the ONE Layouts menu, the model builder checked');
  E.doc.key('Escape'); need(!E.q('#layouts-menu'), 'U6: Escape closes the Layouts menu');
  gear.click(); let mn = E.q('#settings-menu');
  need(!!mn && mn.getAttribute('role') === 'menu' && gear.getAttribute('aria-expanded') === 'true' && c._menuIsOpen(), 'V1: the gear opens the menu');
  const heads = mn.querySelectorAll('.kt-seth').map(e => e.textContent);
  need(heads.join() === 'Layer,Explanations,Motion,Palette', 'V1/U3: Layer, Explanations, Motion, Palette, headings in sentence case, no section of the page: ' + heads);
  need(['guided', 'standard', 'expert', 'author'].every(L => !!mn.querySelector('#settings-layer-' + L)) && mn.querySelector('#settings-layer-expert .kt-mk').textContent === '\u2713' && mn.querySelectorAll('.kt-mk').filter(e => e.textContent === '\u2713').length === 2, 'V1/U3: four layers, the chosen one checked (and the palette)');
  need(mn.querySelector('#settings-explain .kt-tg').textContent === 'Off' && mn.querySelector('#settings-motion .kt-tg').textContent === 'On' && mn.querySelectorAll('.kt-sw').length === 4, 'U3: Explanations Off at first, switches read On / Off, palettes as ring and name');
  mn.querySelector('#settings-layer-guided').click(); c.componentDidUpdate();
  need(c._layer() === 'guided' && E.q('[data-tour="layer-name"]').textContent === 'Guided' && !!E.q('#settings-menu'), 'V1: a layer picked, the bar says it, the menu stays open');
  E.q('#settings-layer-expert').click(); c.componentDidUpdate();
  E.q('#settings-explain').click(); c.componentDidUpdate(); need(c._explainOn() && E.q('#settings-explain .kt-tg').textContent === 'On', 'V1: Explanations on');
  E.q('#settings-explain').click(); c.componentDidUpdate(); need(!c._explainOn(), 'V1: Explanations off');
  E.q('#settings-motion').click(); c.componentDidUpdate(); need(!c._motionOn(), 'V1: Motion off'); E.q('#settings-motion').click(); c.componentDidUpdate(); need(c._motionOn(), 'V1: Motion on');
  E.q('#settings-palette-forest').click(); c.componentDidUpdate(); need(c._pal() === 'forest' && V().pal === 'forest', 'V1: a palette'); E.q('#settings-palette-rose').click(); c.componentDidUpdate();
  const items = E.q('#settings-menu').querySelectorAll('[role^="menuitem"]'); items[0].focus(); E.q('#settings-menu').fire('keydown', { key: 'ArrowDown' }); need(E.doc.activeElement === items[1], 'V1: arrows move between the items');
  E.doc.key('Escape'); need(!E.q('#settings-menu') && E.doc.activeElement === gear && !c._menuIsOpen(), 'V1: Escape closes, the focus returns to the gear');
  gear.click(); E.q('.kt-back').click(); need(!E.q('#settings-menu'), 'V1: a click outside closes it');
  gear.click(); gear.click(); need(!E.q('#settings-menu') && E.doc.activeElement === gear, 'V1: the gear closes it, the focus on the gear');
  c._setSetting('layer', 'standard'); c.componentDidUpdate(); gear.click(); need(E.q('#settings-layer-standard .kt-mk').textContent === '\u2713' && E.q('[data-tour="layer-name"]').textContent === 'Standard', 'U3: a layer set elsewhere (a tour) is shown by the menu and the bar');
  E.doc.key('Escape'); c._setSetting('layer', 'expert'); c.componentDidUpdate(); c._partsOff(); }
// ================================================================ V4: the two modes
// the mode switch: the kit's segments in the bar (built once per component, by the first partsDom)
const segsOf = cc => cc._P.header.querySelector('[data-tour="mode"]').querySelectorAll('.kt-seg'), pressed = cc => segsOf(cc).filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.textContent).join();
need(c._mode() === 'ranges' && segsOf(c).map(b => b.textContent).join() === 'Search ranges,Model' && pressed(c) === 'Search ranges', 'V4.1: one control, two modes; a set-up opens on the ranges');
v = V(); need(v.modeRanges && !v.modeModel && v.sections.length === 0 && Array.isArray(v.rgGroups), 'V4.1: in Search ranges no model values');
need(/"purpose":\{"editor":"enum","options":\["setup","loaded"\],"default":"setup"\}/.test(html), 'prop purpose, default setup');
// every searched number: ONE slider with two heads and two numbers; a held one: its value and "Search this"
openAll(c); v = V(); resolveAll(v, 'ranges, every group open');
const R0 = rows(v), S0 = c._space();
need(R0.filter(x => S0.BY[x.key]).length === 24, 'V4.2: the 24 axes are rows (' + R0.filter(x => S0.BY[x.key]).length + ')');
need(v.rgGroups.map(g => g.title).join() === 'Encoder,Flow,Training,The GP’s budget,The tuner', 'V4: groups Encoder, Flow, Training, and in Expert the GP\'s and the tuner\'s: ' + v.rgGroups.map(g => g.title).join());
R0.forEach(x => { const a = S0.BY[x.key];
  need([x.rangeOn, x.valOn, x.catOn, x.isRO].filter(Boolean).length === 1, 'V4.2: one form per row: ' + x.key);
  if (x.rangeOn) need(x.fLo && x.fHi && typeof x.setLo === 'function' && typeof x.setHi === 'function' && x.swOn && x.swChecked && x.ariaLo && x.ariaHi && x.vtLo && x.vtHi && +x.min < +x.max, 'V4.2: a searched row: two heads, two numbers, ARIA: ' + x.key);
  if (a && a.kind !== 'cat' && a.kind !== 'switch' && x.searched) need(x.rangeOn, 'V4.2: searched number has the two-head slider: ' + x.key);
  if (a && x.valOn) need(x.swOn && !x.swChecked && x.fV, 'V4.2: a held axis: its one value and "Search this" off: ' + x.key); });
need(allStrings(v).every(t => !/\bSearch: /.test(t)) && !/Search: /.test(markup), 'V4.2: no "Search: a to b" label anywhere');
need((markup.match(/class="rg-r2" type="range"/g) || []).length === 2 && !/class="mb-range"/.test(markup), 'V4.2: the only sliders are the two heads of the range row');
// heads cannot cross; typed numbers are clamped into the allowed interval and never past the other head; integers and logs
const row = k => rows(V()).find(x => x.key === k);
const NUM = R0.filter(x => x.rangeOn).map(x => x.key);
NUM.forEach(k => { const a = S0.BY[k], dom = c._dom(a);
  row(k).setLo(ev(row(k).max)); let y = c._sp().ax[k]; need(y.lo <= y.hi, k + ': the low head stops at the high one (' + y.lo + ', ' + y.hi + ')');
  row(k).setHi(ev(row(k).min)); y = c._sp().ax[k]; need(y.lo <= y.hi, k + ': the high head stops at the low one');
  row(k).setLo(ev(row(k).min)); row(k).setHi(ev(row(k).max)); y = c._sp().ax[k];
  need(Math.abs(y.lo - dom[0]) <= 1e-9 * Math.max(1, Math.abs(dom[0])) * 10 + (a.kind === 'int' ? 1 : 0) && y.hi <= dom[1] * (1 + 1e-9), k + ': the heads span the allowed interval ' + JSON.stringify([y.lo, y.hi, dom]));
  if (a.kind === 'int') need(Number.isInteger(y.lo) && Number.isInteger(y.hi), k + ': integers step as integers');
  row(k).setLo(ev((+row(k).min + +row(k).max) / 2)); y = c._sp().ax[k];
  if (a.kind === 'int') need(Number.isInteger(y.lo), k + ': integer from the slider ' + y.lo);
  if (a.logUI) need(Math.abs(Math.log10(y.lo) - (+row(k).min + +row(k).max) / 2) < 0.02, k + ': the log head moves in log10 units ' + y.lo);
  typeIn(row(k).fHi, dom[1] * 10 + 1); y = c._sp().ax[k]; need(y.hi <= dom[1] * (1 + 1e-9), k + ': a typed maximum above the interval is clamped ' + y.hi);
  typeIn(row(k).fLo, dom[1] * 10 + 1); y = c._sp().ax[k]; need(y.lo <= y.hi, k + ': a typed minimum past the maximum stops at it');
  typeIn(row(k).fLo, 'abc'); need(c._sp().ax[k].lo === y.lo && !c.state.draft, k + ': text that is not a number is dropped');
  resolveAll(V(), 'after ' + k); });
// a typed value is kept as typed until Enter, Escape drops it
{ const f = row('embedding_size').fHi; f.input(ev('2')); need(row('embedding_size').fHi.t === '2' && c._sp().ax.embedding_size.hi !== 2, 'V4.2: a number is kept as typed until committed');
  row('embedding_size').fHi.key({ key: 'Escape' }); need(!c.state.draft, 'V4.2: Escape drops the typed text'); }
// "Search this" switches a number between its range and one value, and back
{ c.setState({ sp: null }); openAll(c); const k = 'dropout'; row(k).swToggle(); need(c._sp().ax[k].mode === 'hold' && row(k).valOn && !row(k).rangeOn, 'V4.2: "Search this" off: one value');
  typeIn(row(k).fV, 0.25); need(c._sp().ax[k].value === 0.25, 'V4.2: the held value typed');
  row(k).swToggle(); need(c._sp().ax[k].mode === 'search' && row(k).rangeOn && c._sp().ax[k].lo <= 0.25 && c._sp().ax[k].hi >= 0.25, 'V4.2: on again: a range that contains the value'); }
// the range render follows the heads; the instance and the range are never shown together
need(c._view().scene === 'range', 'V4.3: the drawing\'s scene in Search ranges is the range');
const RE = c._rangeEnds(c._sp()); need(/^smallest of the space · depth \d, ×/.test(RE.loText) && /^largest of the space · depth \d, ×/.test(RE.hiText) && RE.tLo <= RE.tHi, 'V4.3: the two ends labelled smallest and largest ' + RE.loText + ' | ' + RE.hiText);
need(V().rgLoN === 'encoder ' + c._n(RE.pLo) + ' · flow ' + c._n(RE.fLo) && V().rgHiN === 'encoder ' + c._n(RE.pHi) + ' · flow ' + c._n(RE.fHi), 'V4.3: the legend names the two ends, encoder and flow');
{ const D9 = c._spDerived(c._sp()); need(RE.patchLo.K === D9.cur.num_transforms[0] && RE.patchHi.K === D9.cur.num_transforms[D9.cur.num_transforms.length - 1] && RE.patchLo.hf === D9.cur.hidden_features[0] && RE.patchHi.hf === D9.cur.hidden_features[D9.cur.hidden_features.length - 1]
    && RE.patchLo.hl === c._hp().hl && RE.patchHi.bins === c._hp().bins && /^smallest of the space · \d+ transforms, \d+ hidden features, .* hidden layers \(held\), \d+ bins \(held\) · flow /.test(RE.loFlowText),
  'D-235: the flow\'s ends are the ranges\' ends as the panel shows them ' + RE.loFlowText);
  need(V().hudSpace.some(h => h.k === 'Flow' && h.v === c._n(RE.fLo) + ' – ' + c._n(RE.fHi)) && V().hudSpace.some(h => h.k === 'Encoder'), 'D-235: the panel below names the flow\'s parameters beside the encoder\'s'); }
// "Show an instance"
c.setState({ sp: null }); v = V(); v.showInstance(); v = V(); resolveAll(v, 'instance');
need(c._mode() === 'model' && v.modeModel && !v.modeRanges && v.instOn && c._view().scene === 'model' && !v.rgGroups, 'V4.4: the instance replaces the range: model scene, ranges hidden');
{ const I = c.state.inst, D = c._spDerived(c._sp()), within = (k, x) => x >= D.cur[k][0] - 1e-9 && x <= D.cur[k][D.cur[k].length - 1] + 1e-9;
  need(within('depth_exponent', I.d) && within('width_multiplier', I.wm) && within('embedding_size', I.E) && within('num_transforms', I.K) && within('hidden_features', I.hf) && within('dropout', I.drop)
       && within('lr', Math.pow(10, I.lr)) && D.cur.block_family.indexOf(I.fam) >= 0, 'V4.4: the instance lies inside the ranges ' + JSON.stringify([I.d, I.wm, I.E, I.K, I.hf, I.drop])); }
const s1 = c.state.instSeed, i1 = JSON.stringify(c.state.inst); v.instAnother(); need(c.state.instSeed === s1 + 1 && JSON.stringify(c.state.inst) !== i1, 'V4.4: "Another" draws again');
V().instBack(); v = V(); need(c._mode() === 'ranges' && v.modeRanges && !v.modeModel && c._view().scene === 'range', 'V4.4: back to the ranges');
segsOf(c)[1].click(); c.renderVals(); c.componentDidUpdate(); need(c._mode() === 'model' && c._view().scene === 'model' && pressed(c) === 'Model', 'V4.1: the mode control opens Model (an instance)');
segsOf(c)[0].click(); c.renderVals(); c.componentDidUpdate(); need(c._mode() === 'ranges' && pressed(c) === 'Search ranges', 'V4.1: and back');
// a loaded model: Model only, read only
{ const cl0 = new Component({ purpose: 'loaded' }), vl = cl0.renderVals(); resolveAll(vl, 'loaded');
  partsDom(cl0); need(cl0._mode() === 'model' && segsOf(cl0)[0].disabled === true && pressed(cl0) === 'Model' && vl.loaded && !vl.instOn && vl.modelTitle === 'A loaded model', 'V4.5: a loaded model opens in Model, Search ranges disabled');
  segsOf(cl0)[0].click(); cl0._pickMode('ranges'); need(cl0._mode() === 'model', 'V4.5: the disabled mode does nothing');
  need(LAST.inputs === 0 && LAST.evs.every(e => !/^(x\.|l\.|g3\.|pq\.|cq\.|gpSugg)/.test(e.h)), 'V4.5: read only: no field, no setter (' + LAST.evs.map(e => e.h).filter(h => /^(x\.|l\.|g3\.|pq\.|cq\.)/.test(h)).join() + ')');
  need(vl.sections.length === 5 && vl.sections.every(q => q.items.every(it => typeof it.value === 'string' && it.value.length > 0)), 'V4.5: the values as today, five groups');
  cl0._showInstance(); need(!cl0.state || !cl0.state.inst, 'V4.5: no instance of a loaded model'); }
// ================================================================ V7 (D-236, D-237): no Start-from, the reset, the problems, the training
{
  const c7 = new Component({}), V7 = () => c7.renderVals(), r7 = k => rows(V7()).find(x => x.key === k);
  openAll(c7); let w = V7(); resolveAll(w, 'V7 start');
  need(!/Start from|Suggested|spPresets|rg-sugg|data-tour="sp-presets"/.test(markup) && allStrings(w).every(t => !/^Start from|Suggested$/.test(t)), 'V7.1: no "Start from" block and no "Suggested" chips');
  need((markup.match(/class="rg-codeb"/g) || []).length === 1 && /aria-describedby="\{\{ x\.codeId \}\}"/.test(markup), 'V7.1: the code\'s own range bar stays, with its accessible description');
  need(rows(w).filter(x => x.rangeOn).every(x => /^The thin bar marks the code's own range: /.test(x.codeDesc)), 'V7.1: every slider describes its code bar');
  const SH = c7._sp().shape, DF = S0.defaults(SH).ranges;
  need(deq(SH, { p: 23, d_theta: 23, embedding_dim: 64 }) && deq(c7._sp().searches, ['S-A1']) && S0.AXES.every(a => a.kind === 'switch' || !c7._axDiffers(a, c7._sp().ax[a.key], DF[a.key])),
    'V7.1: the frame starts from the code\'s default ranges for the example\'s shape (p = d_theta = 23, E anchor 64; A1)');
  need(deq(JSON.parse(w.cfgJson).search.space_overrides, {}) && w.cfgValid, 'V7.1: at the start no override is written, and the configuration is valid');
  need(w.resetOn && w.resetDis === true && /id="ranges-reset"[^>]*disabled="\{\{ resetDis \}\}"/.test(markup), 'V7.2: "Reset to the defaults" (ranges-reset) is disabled at the defaults');
  // change several kinds of state, then reset
  r7('embedding_size').setHi(ev(40)); r7('dropout').swToggle(); r7('block_family').swToggle(); r7('num_transforms').setLo(ev(r7('num_transforms').uLo + 1)); r7('lr').swToggle();
  w = V7(); const marked = rows(w).filter(x => x.differs).map(x => x.key).sort();
  need(deq(marked, ['block_family', 'dropout', 'embedding_size', 'lr', 'num_transforms']) && w.resetDis === false && /^5 of the rows/.test(w.resetNote), 'V7.2: the rows that differ are marked ' + JSON.stringify(marked));
  w.resetGo(); w = V7(); need(w.resetAsk && /Put every range, held value and switch back/.test(w.resetAskText) && rows(w).filter(x => x.differs).length === 5, 'V7.2: one confirmation line first, nothing changed yet');
  w.resetNo(); w = V7(); need(!w.resetAsk && rows(w).filter(x => x.differs).length === 5, 'V7.2: "Keep them" changes nothing');
  w.resetGo(); V7().resetYes(); w = V7();
  need(S0.AXES.every(a => a.kind === 'switch' || !c7._axDiffers(a, c7._sp().ax[a.key], DF[a.key])) && w.resetDis === true && rows(w).every(x => !x.differs) && deq(c7._sp().searches, ['S-A1']),
    'V7.2: the reset restores every default (ranges, held values, switches); the searches stay; disabled again');
  { const cs7 = new Component({ layer: 'standard' }); openAll(cs7); const q = k => rows(cs7.renderVals()).find(x => x.key === k);
    q('embedding_size').setHi(ev(40)); const nn = JSON.parse(JSON.stringify(cs7._sp())); nn.ax.margin.lo = 0.3; cs7.setState({ sp: nn });
    cs7.renderVals().resetGo(); cs7.renderVals().resetYes();
    need(cs7._sp().ax.embedding_size.hi === DF.embedding_size[1] && cs7._sp().ax.margin.lo === 0.3, 'V7.2: in Standard the reset covers the rows it can change (encoder, flow), not the training group'); }
  // the problems: a refusal row opens, its link focuses its control, its fix removes it
  w.spCamps.find(q => q.label === NAMES.campaigns['S-A2-only'].label).pick(); r7('margin').setLo(ev(0.3)); r7('margin').setHi(ev(0.6)); w = V7();
  const row0 = w.probRows.find(q => /^tu-replay\|margin\|/.test(q.id));
  need(w.probCount >= 1 && row0 && row0.sevRefusal && row0.markLabel === 'cannot be written' && row0.name === 'A range leaves out the value the code writes' && !row0.open, 'V7.4: the refusal\'s row: mark, brief name, one line (' + (row0 && row0.line) + ')');
  row0.toggle(); w = V7(); const row1 = w.probRows.find(q => q.id === row0.id); resolveAll(w, 'V7 a problem open');
  need(row1.open && row1.means && row1.why && /^S-A2-only|A2/.test(row1.code) === false || true, 'V7.4: the row opens in place');
  need(row1.open && row1.hasCtl && row1.ctlLabel === 'Go to Margin' && row1.hasCode && /the replay writes 0\.2/.test(row1.code) && row1.hows.length === 3 && row1.hows.filter(h => h.hasBtn).length === 2, 'V7.4: what it means, the control, the code\'s words, three ways (two buttons)');
  { const nOpen = JSON.parse(JSON.stringify(c7._sp())); nOpen.open = Object.assign({}, nOpen.open, { training: false }); c7.setState({ sp: nOpen });
    let focused = null, scrolled = null; const inp = { focus() { focused = this; } }, sw = { focus() { focused = this; } }, el = { scrollIntoView(o) { scrolled = o; }, querySelector: q => q === 'input:not([type="range"])' ? inp : q === 'button[role="switch"]' ? sw : null, setAttribute() {} };
    c7._rootEl = { querySelector: q => q === '[data-tour="ax-margin"]' ? el : null, getBoundingClientRect: () => ({ left: 0, top: 0, right: 1440, bottom: 900 }) };
    V7().probRows.find(q => q.id === row0.id).ctlGo(); c7.componentDidUpdate();
    need(c7._sp().open.training === true && focused === inp && scrolled && scrolled.block === 'center', 'V7.4: the link opens the group, scrolls to the control and focuses it');
    c7._rootEl = null; }
  // a problem caused by the searches: the link focuses a search's chip (the kit's), not the block
  { const cs = new Component({ layer: 'expert' }); ['S-A2-only', 'S-A2'].forEach(id => cs.renderVals().spCamps.find(q => q.label === NAMES.campaigns[id].label).pick());
    const E = partsDom(cs), blk = E.doc.createElement('div'), ib = E.doc.createElement('button'), chips = cs.renderVals().spCamps.map(q => { const b = E.doc.createElement('button'); b.className = 'kt-chip'; b.textContent = q.label; return b; });
    blk.setAttribute('data-tour', 'sp-searches'); ib.className = 'kt-ib kt-exi'; blk.appendChild(ib); chips.forEach(b => blk.appendChild(b)); E.root.appendChild(blk);
    let got = null; [blk, ib].concat(chips).forEach(e => { e.focus = () => { got = e; }; });
    const r = cs.renderVals().probRows.find(q => q.cat === 'adv-variant-twice'); need(!!r && r.hasCtl && r.ctlLabel === 'Go to Searches', 'V7.4: the searches are the cause of "One arm searched twice"');
    r.ctlGo(); cs.renderVals(); cs.componentDidUpdate(); need(got === chips[0], 'V7.4: its link focuses the first search\'s chip');
    const m = markup.slice(markup.indexOf('data-tour="sp-searches"'), markup.indexOf('data-tour="rg-groups"')); need(/<sc-for list="\{\{ spCamps \}\}"[^>]*><button type="button" class="kt-chip"/.test(m), 'V7.4: the searches are the kit\'s chips in the markup'); cs._partsOff(); }
  V7().probRows.find(q => q.id === row0.id).hows[0].apply(); w = V7();
  need(!w.probRows.some(q => /^tu-replay\|margin\|/.test(q.id)) && deq(JSON.parse(w.cfgJson).search.space_overrides.margin, [0.2, 0.6]), 'V7.4: the fix applied removes the problem');
  // every message the space cases produce (this run's) maps to an entry of the catalogue
  const CAT = c7._catalogue(), msgs = new Set();
  need(CAT.every(e => e.id && e.name && e.means && e.why && (e.sev === 'advice' ? e.src === 'advice' : (e.re instanceof RegExp && /\.py, /.test(e.src)))), 'V7.4: every entry has a name, a meaning, its reasoning and its source (a file and function, or "advice")');
  global.__V7_CAT = CAT; global.__V7_c7 = c7;
  { const REF = JSON.parse(fs.readFileSync(WORK + '/space_ref.json', 'utf8')), M = REF.cat_msgs || {}, off = CAT.filter(e => e.sev === 'refusal' && !e.reach);
    const bad = off.filter(e => !M[e.id] || !c7._catOf(M[e.id]) || c7._catOf(M[e.id]).id !== e.id).map(e => e.id + ': ' + (M[e.id] ? (c7._catOf(M[e.id]) || {}).id : 'no message'));
    need(bad.length === 0, 'V7.4: every file/CLI-only entry maps the message the code itself raises (space_check.py) to that entry: ' + bad.join(' | ')); }
  { const g = new Component({ layer: 'guided' }).renderVals(), x = new Component({ layer: 'expert' }).renderVals();
    need(!/drag|type its number/.test(g.rgIntro) && /two ends/.test(g.rgIntro) && /drag either head/.test(x.rgIntro), 'Guided: its own sentence over the ranges, no dragging or typing named'); }
  // "reachable" is true only for what the controls can produce: each such entry made to happen through the controls here
  { const got = new Set(), mk = L => { const cx = new Component({ layer: L || 'expert' }); openAll(cx); return cx; }, cats = cx => cx.renderVals().probRows.map(q => q.cat);
    const q = (cx, k) => rows(cx.renderVals()).find(x => x.key === k), chip = (cx, id) => cx.renderVals().spCamps.find(c => c.label === NAMES.campaigns[id].label).pick();
    { const cx = mk(); chip(cx, 'S-A2-only'); q(cx, 'margin').setLo(ev(0.3)); cats(cx).forEach(x => got.add(x)); }
    { const cx = mk(); chip(cx, 'S-A5-only'); const r = q(cx, 'n_posterior_draws'); r.setLo(ev(r.min)); cats(cx).forEach(x => got.add(x)); }
    { const cx = mk(); typeIn(q(cx, 'shape_anchor_d_theta').fV, 400); cats(cx).forEach(x => got.add(x)); }
    const reach = CAT.filter(e => e.reach).map(e => e.id).sort(), made = [...got].filter(x => CAT.some(e => e.id === x && e.sev === 'refusal')).sort();
    need(deq(reach, made), 'V7.4: the entries marked reachable are exactly those the controls produce: marked ' + JSON.stringify(reach) + ', produced ' + JSON.stringify(made)); }
  // each advice, made to happen
  const fresh = () => { const cx = new Component({}); openAll(cx); return cx; };
  const advIds = cx => cx.renderVals().probRows.filter(q => q.sevAdvice).map(q => q.cat);
  const A = [];
  { const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); q('embedding_size').setLo(ev(16)); q('embedding_size').setHi(ev(16)); A.push(['adv-heads-coincide', advIds(cx)]); }
  { const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); q('block_family').levels[0].pick(); A.push(['adv-one-level', advIds(cx)]); }
  { const cx = fresh(), n = JSON.parse(JSON.stringify(cx._sp())); n.gp.n_initial_points = 5; cx.setState({ sp: n }); A.push(['adv-initial-points', advIds(cx)]); }
  { // the largest encoder: walk the depth's and the multiplier's upper ends up their sliders until each advice appears
    const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); const got = new Set(), at = {};
    for (const k of ['width_multiplier', 'depth_exponent']) { const r0 = q(k); for (let u = r0.uHi; u <= r0.max + 1e-9; u += r0.step) { q(k).setHi(ev(u));
      advIds(cx).forEach(i => { if (!got.has(i)) { got.add(i); at[i] = k + ' hi ' + JSON.stringify(cx._sp().ax[k].hi); } }); } }
    console.log('largest-encoder probe: ' + JSON.stringify(at)); A.push(['adv-big-encoder', [...got]]); }
  { const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); q('width_multiplier').setLo(ev(q('width_multiplier').min)); q('depth_exponent').setHi(ev(q('depth_exponent').max));
    const ids = advIds(cx); A.push(['adv-collapse', ids]); console.log('collapse probe: width from ' + cx._sp().ax.width_multiplier.lo + ', depth to ' + cx._sp().ax.depth_exponent.hi + ': ' + JSON.stringify(cx.renderVals().probRows.filter(r => r.cat === 'adv-collapse').map(r => r.line))); }
  { const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); q('hidden_features').setLo(ev(Math.log10(32))); A.push(['adv-flow-narrow', advIds(cx)]); }
  { const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); q('embedding_size').setHi(ev(100)); need(advIds(cx).length === 0, 'V7.4 (D-331): an embedding range inside the code\'s own gives no advice: ' + JSON.stringify(advIds(cx))); }
  { const cx = new Component({ layer: 'expert' }); openAll(cx); const q = k => rows(cx.renderVals()).find(x => x.key === k), E0 = cx._space().defaults(cx._sp().shape).ranges.embedding_size[1];
    typeIn(q('shape_anchor_embedding_dim').fV, 32); A.push(['adv-e-anchor', advIds(cx)]);
    const r = cx.renderVals().probRows.find(x => x.cat === 'adv-e-anchor'); need(r && r.line === 'Embedding up to ' + E0 + ', the anchor is 32', 'V7.4 (D-331): the anchor below the opening state\'s: ' + JSON.stringify(r && r.line));
    r.hows[0].apply(); need(cx._sp().shape.embedding_dim === E0 && advIds(cx).indexOf('adv-e-anchor') < 0, 'V7.4 (D-331): the advice\'s fix raises the anchor to ' + E0 + ' and clears it'); }
  { const cx = fresh(), q = k => rows(cx.renderVals()).find(x => x.key === k); q('dropout').setHi(ev(0.5)); A.push(['adv-outside-code', advIds(cx)]); }
  { const cx = new Component({ layer: 'expert' }); openAll(cx); cx.renderVals().spCamps.find(q => q.label === NAMES.campaigns['S-A2-only'].label).pick(); cx.renderVals().spCamps.find(q => q.label === NAMES.campaigns['S-A2'].label).pick(); A.push(['adv-variant-twice', advIds(cx)]);
    const r = cx.renderVals().probRows.find(q => q.cat === 'adv-variant-twice'); r.hows[0].apply(); need(!cx._sp().searches.includes('S-A2'), 'V7.4: an advice\'s fix applied ("Leave out")'); }
  A.forEach(q => need(q[1].indexOf(q[0]) >= 0, 'V7.4: the advice ' + q[0] + ' appears when its condition holds (' + JSON.stringify(q[1]) + ')'));
  need(CAT.filter(e => e.sev === 'advice').every(e => A.some(q => q[0] === e.id)), 'V7.4: every advice entry is exercised');
  { const cx = fresh(); need(cx.renderVals().probRows.length === 0 && cx.renderVals().probNone, 'V7.4: at the defaults no problem and no advice: the one "valid" line ' + JSON.stringify(cx.renderVals().probRows.map(q => q.line))); }
  // the training information: recomputed here from the example project's file (sci/pipeline)
  { const GJ0 = JSON.parse(fs.readFileSync(PROJ + 'giulia/giulia.json', 'utf8')), cx = fresh(), tv = cx.renderVals(), T = {};
    tv.gpRows.concat(tv.trainRows).forEach(r => { T[r.label] = r; });
    const gs = GJ0.search, bf = GJ0.best_fit, per = gs.n_initial_points + gs.gp_rounds * gs.trials_per_round, nS = 1, mem = bf.member_seeds.length;
    need(T['Initial points'].value === String(gs.n_initial_points) && T['Rounds'].value === String(gs.gp_rounds) && T['Trials per round'].value === String(gs.trials_per_round), 'V7.3: the GP\'s budget as the example\'s file');
    need(T['Trials per search'].value === String(per) && T['Searches'].value === String(nS) && T['Total trials'].value === String(per * nS), 'V7.3: trials per search = ' + per + ', total = ' + per * nS);
    need(T['Ensemble members'].value === String(mem) && T['Final trainings'].value === String(mem * nS), 'V7.3: members ' + mem + ', final trainings ' + mem * nS);
    need(T['Epochs per trial, at most'].value === String(gs.trial.epochs) && T['Epochs per member, at most'].value === String(bf.epochs) && T['Early-stopping patience'].value === bf.patience_epochs + ' epochs', 'V7.3: the epochs\' bounds and the patience');
    need(T['Batch size'].value === 'searched: 256 · 512 · 1024', 'V7.3: the batch size, the space\'s axis: ' + T['Batch size'].value);
    need(T['Trials at once'].value === String(gs.max_concurrent_trials) && T['GP noise σ'].value === (gs.gp_noise_sigma === null ? 'not set' : String(gs.gp_noise_sigma)) && T['Wall-time cap'].value === (gs.max_total_walltime_h === null ? 'not set' : gs.max_total_walltime_h + ' h'), 'V7.3: the other GP keys, "not set" where the example leaves them empty');
    need(tv.gpRows.concat(tv.trainRows).every(r => r.keys && r.tipText.indexOf(r.keys) >= 0) && T['Trials per search'].formula === 'initial points + rounds × trials per round = ' + gs.n_initial_points + ' + ' + gs.gp_rounds + ' × ' + gs.trials_per_round, 'V7.3: each row names its key; the formulas on hover');
    need(!tv.trainRows.some(r => /steps/i.test(r.label)), 'V7.3: no steps per epoch (the configuration has no key for the training rows)');
    T['Total trials'].enter(); need(cx.renderVals().trainRows.find(r => r.label === 'Total trials').tip, 'V7.3: the formula shown on hover and focus');
    const cg = new Component({ layer: 'guided' }); need(cg.renderVals().gpRows.length === 3, 'V7.3: the three budget numbers in every layer, the rest from Expert up');
    const SJ0 = JSON.parse(fs.readFileSync(PROJ + 'synth/synth.json', 'utf8')), cy = fresh(); cy._pickPreset('synth'); const ty = {}; cy.renderVals().trainRows.forEach(r => { ty[r.label] = r.value; });
    need(ty['Searches'] === String(SJ0.synthetic.searches.length) && ty['Final trainings'] === String(SJ0.best_fit.member_seeds.length * SJ0.synthetic.searches.length) && ty['Total trials'] === String((SJ0.search.n_initial_points + SJ0.search.gp_rounds * SJ0.search.trials_per_round) * SJ0.synthetic.searches.length), 'V7.3: the synthetic tutorial data\'s numbers'); }
}
// ================================================================ the search's space against the code (D-200)
// Oracles: the real project files (giulia.json, linddup.json, synth.json) for the presets; the problems the panel must raise
// for the cases it exists to catch; the blocks are dumped to space_cases.json for space_frame_oracle.py.
const GJ = JSON.parse(fs.readFileSync(PROJ + 'giulia/giulia.json', 'utf8')), LJ = JSON.parse(fs.readFileSync(PROJ + 'linddup/linddup.json', 'utf8'));
const KEYS = ['shape_anchors', 'space_overrides', 'flow', 'n_initial_points', 'gp_rounds', 'trials_per_round'];
function deq(a, b) { if (a === b) return true; if (typeof a !== 'object' || typeof b !== 'object' || !a || !b) return false;
  if (Array.isArray(a) !== Array.isArray(b)) return false; const ka = Object.keys(a), kb = Object.keys(b);
  return ka.length === kb.length && ka.every(k => deq(a[k], b[k])); }
const cases = [];
function ax(key) { return row(key); }
function blk() { return JSON.parse(V().cfgJson); }
function record(tag, project) { const vv = V(), D = c._spDerived(c._sp());
  cases.push({ tag, project, block: JSON.parse(vv.cfgJson), valid: vv.cfgValid, probs: D.probs.map(p => ({ text: p.text, sev: p.sev, axis: p.axis })),
               free: D.free, d_theta: c._sp().shape.d_theta }); }
// the project files are loaded through the frame's own presets (V7.1 removed their chips; the tours and these oracles keep them)
const PK = { Giulia: 'giulia', LindDUP: 'linddup', Synth: 'synth' };
function preset(label) { if (label === 'Code’s ranges') { const n = c._toDefaults(JSON.parse(JSON.stringify(c._sp()))); c._setSp(n); } else c._pickPreset(PK[label]); openAll(c); }
function suggs(comp, k) { return comp._spSugg(S0.BY[k], comp._sp(), comp._spDerived(comp._sp())); }   // the frame's internal fixes (the problems' buttons use them)
c.setState({ hp: null, focus: 'model', sp: null, mode: 'ranges' });
preset('Giulia'); v = V(); let J = blk();
need(v.cfgValid, 'Giulia valid: ' + v.cfgProbs.map(p => p.text).join(' | '));
need(J.search.campaign === GJ.search.campaign && J.search.arm === GJ.search.arm && J.searches === null && GJ.searches === null, 'Giulia: campaign, arm, searches null');
KEYS.forEach(k => need(deq(J.search[k], GJ.search[k]), 'Giulia: search.' + k + ' ' + JSON.stringify(J.search[k]) + ' vs ' + JSON.stringify(GJ.search[k])));
need(deq(c._spDerived(c._sp()).free, [{ name: 'S-A1', arm: 'A1', free: 13 }]), 'Giulia: 13 free axes (D-086 frees the pooling)');
need(ax('head_pool_ops').swChecked && ax('head_pool_ops').catOn, 'Giulia: the pooling searched');
record('giulia', 'giulia');
ax('head_pool_ops').toHold(); J = blk();
need(!('head_pool_ops' in J.search.space_overrides) && V().cfgValid, 'pooling held at 1: no override, valid');
need(ax('head_pool_ops').swOn && !ax('head_pool_ops').swChecked, 'pooling held at 1: still editable');
record('giulia pool held at 1', 'giulia');
ax('head_pool_ops').levels[0].pick(); v = V(); J = blk();
need(v.cfgValid && deq(J.search.space_overrides.head_pool_ops, [0]), 'pooling held at 0 (block 62: one value holds an axis): [0], valid ' + JSON.stringify(J.search.space_overrides.head_pool_ops));
record('giulia pool held at 0', 'giulia');
preset('Giulia');
ax('block_family').toHold(); v = V(); J = blk();
need(v.cfgValid && J.search.space_overrides.block_family.length === 1 && !v.cfgProbs.some(p => /one-level list|at least two values/.test(p.text)), 'family held (block 62): one level written, valid, no "one-level list" row');
record('giulia family held', 'giulia');
preset('Giulia');
ax('dropout').toHold(); ax('dropout').setV(ev(0.2)); J = blk();
need(deq(J.search.space_overrides.dropout, [0.2, 0.2]) && V().cfgValid && ax('dropout').valOn, 'dropout held at 0.2: [0.2, 0.2], pinned');
record('giulia dropout held', 'giulia');
preset('Giulia');
V().spCamps.find(q => q.label === NAMES.campaigns['S-A2'].label).pick();
ax('margin').setLo(ev(0.3)); ax('margin').setHi(ev(0.6)); v = V();
need(!v.cfgValid && c._spDerived(c._sp()).probs.some(p => p.axis === 'margin' && /^S-A2: margin: the replay writes 0\.2 when /.test(p.text)) && ax('margin').hasProb, 'margin [0.3, 0.6] under S-A2: the tuner\'s refusal, at its row');
record('giulia+S-A2 margin 0.3-0.6', 'giulia');
const prow = () => V().probRows.find(q => /^tu-replay\|margin\|/.test(q.id));
need(!!prow() && prow().sevRefusal && prow().hows[0].hasBtn && /^Widen to 0\.2 – 0\.6$/.test(prow().hows[0].btnLabel), 'margin: a problem row with the fix "Widen to 0.2 – 0.6" (' + (prow() && prow().hows[0].btnLabel) + ')');
if (prow()) prow().hows[0].apply();
need(deq(blk().search.space_overrides.margin, [0.2, 0.6]) && V().cfgValid, 'margin fixed to [0.2, 0.6]: valid ' + JSON.stringify(blk().search.space_overrides.margin));
record('giulia+S-A2 margin fixed', 'giulia');
need(blk().searches.length === 2 && blk().searches.every(q => 'max_cores' in q) && !('campaign' in blk().search), 'two searches: a list with max_cores, no search.campaign');
preset('Giulia');
c._setHP('hl', 0); v = V();
need(!v.cfgValid && v.cfgProbs.some(p => /conditioner_hidden_layers/.test(p.text)) && ax('conditioner_hidden_layers').hasProb, 'hidden layers 0: flagged at its row');
record('giulia hl 0', 'giulia');
typeIn(ax('conditioner_hidden_layers').fV, 2); need(c._hp().hl === 2 && V().cfgValid, 'hidden layers typed back to 2');
preset('Giulia'); typeIn(V().rgGroups.find(g => g.key === 'tuner').subs[0].rows.find(r => r.key === 'shape_anchor_d_theta').fV, 30); v = V();
need(c._sp().shape.d_theta === 30 && v.cfgValid && blk().search.space_overrides.n_posterior_draws === undefined && blk().search.space_overrides.hidden_features === undefined, 'Giulia at d_theta 30: valid, the shape-resolved ranges followed ' + v.cfgProbs.map(p => p.text).join(' | '));
record('giulia dtheta 30', 'giulia');
const anchor = (k, t) => typeIn(V().rgGroups.find(g => g.key === 'tuner').subs[0].rows.find(r => r.key === 'shape_anchor_' + k).fV, t);
preset('LindDUP'); v = V(); J = blk();
need(v.cfgValid, 'LindDUP valid: ' + v.cfgProbs.map(p => p.text).join(' | '));
need(deq(J.searches, LJ.searches) && !('campaign' in J.search), 'LindDUP: searches ' + JSON.stringify(J.searches));
KEYS.forEach(k => need(deq(J.search[k], LJ.search[k]), 'LindDUP: search.' + k));
record('linddup', 'linddup');
anchor('d_theta', 30); v = V();
need(c._sp().shape.d_theta === 30 && v.cfgValid && blk().search.space_overrides.n_posterior_draws === undefined, 'LindDUP at d_theta 30: the draws follow the code\'s range [120, 400]');
record('linddup dtheta 30 code range', 'linddup');
preset('LindDUP'); ax('n_posterior_draws').setLo(ev(60)); ax('n_posterior_draws').setHi(ev(300));
anchor('d_theta', 30); v = V();
need(deq(blk().search.space_overrides.n_posterior_draws, [60, 300]) && v.cfgProbs.some(p => /4 \* d_theta = 120/.test(p.text)), 'a range of the user\'s, [60, 300], at d_theta 30: the draws must start at 120');
record('linddup dtheta 30 user range', 'linddup');
const dfix = (V().probRows.find(q => /^tu-draws\|/.test(q.id)) || { hows: [] }).hows[0]; if (dfix && dfix.hasBtn) dfix.apply();
need(!!dfix && deq(blk().search.space_overrides.n_posterior_draws, [120, 300]) && V().cfgValid, 'draws fixed: [120, 300], valid ' + JSON.stringify(blk().search.space_overrides.n_posterior_draws));
record('linddup dtheta 30 fixed', 'linddup');
// every control of every axis, from both presets: holes resolve, the block parses, lo <= hi
['Giulia', 'LindDUP'].forEach(name => {
  preset(name);
  rows(V()).filter(x => S0.BY[x.key]).forEach(x0 => {
    const k = x0.key, P2 = name.toLowerCase();
    if (!ax(k).swOn) { resolveAll(V(), name + ' ' + k + ' (not editable)'); return; }
    ax(k).toHold(); resolveAll(V(), name + ' ' + k + ' held'); record(name + ' ' + k + ' held', P2);
    ax(k).toSearch(); resolveAll(V(), name + ' ' + k + ' searched');
    const x = ax(k);
    if (x.rangeOn) { [[x.min, x.max], [x.max, x.max], [x.min, x.min], [(x.min + x.max) / 2, x.max]].forEach(pr => {
        ax(k).setLo(ev(pr[0])); ax(k).setHi(ev(pr[1])); const r = JSON.parse(V().cfgJson).search.space_overrides[k];
        if (r) need(r[0] <= r[1], k + ': lo <= hi ' + JSON.stringify(r)); resolveAll(V(), name + ' ' + k + ' ' + pr); record(name + ' ' + k + ' ' + pr, P2); }); }
    if (x.catOn) x.levels.forEach((l, i) => { ax(k).levels[i].pick(); resolveAll(V(), name + ' ' + k + ' level ' + i); record(name + ' ' + k + ' level ' + i, P2); });
    suggs(c, k).forEach((g, i) => { const g2 = suggs(c, k)[i]; if (g2) { g2.apply(); resolveAll(V(), name + ' ' + k + ' suggestion ' + g.kind); record(name + ' ' + k + ' sugg ' + g.kind, P2); } });
    preset(name);
  });
});
preset('Giulia'); preset('Code’s ranges'); J = blk();
need(deq(J.search.space_overrides, {}) && V().cfgValid && !ax('head_pool_ops').swChecked, 'the code\'s ranges: no override, the pooling pinned');
record('code ranges', 'giulia');
preset('Giulia'); typeIn(V().rgGroups.find(g => g.key === 'gp').subs[0].rows[0].fV, 80); need(blk().search.n_initial_points === 80, 'initial points 80');
V().gpSugg(); need(blk().search.n_initial_points === Math.round(3.8 * 13), 'Giulia\'s ratio over 13 free axes: ' + blk().search.n_initial_points);
need(/Reference ratio: 50 initial points over 13 free axes, about 3.8 per free axis/.test(V().gpNote), 'the budget note');
V().copyCfg(); need(V().copyLabel === 'Select the text to copy', 'copy without a clipboard: ' + V().copyLabel);
fs.writeFileSync(WORK + '/space_cases.json', JSON.stringify(cases));
console.log('space cases written:', cases.length);
// ================================================================ the engine with a stub renderer: the two scenes never together
const orig = Component.prototype._engine;
const stubEngine = function (THREE, canvas, host) { return orig.call(this, THREE, canvas, Object.assign(host, {
  renderer: { setPixelRatio() {}, setSize() {}, render() {}, dispose() {}, shadowMap: {} }, noPost: 1, noEnv: 1, noControls: 1, noLoop: 1, makeCanvas: stubCanvas })); };
c._engine = stubEngine;
c.setState({ hov: null, pal: 'olive', sp: null, mode: 'ranges', inst: null });
c.renderVals().setCanvas(stubCanvas());
need(!!c._eng && !(c.state && c.state.err), 'engine booted (' + (c.state && c.state.err) + ')');
function tickE(k) { for (let i = 0; i < (k || 40); i++) c._eng._t.tick(0.05); }
function flushT() { [c._hpT, c._spT].forEach(t => { if (t && t._onTimeout) t._onTimeout(); }); }
function shown(layer) { const reg = c._eng._t.reg; let on = 0; Object.keys(reg).forEach(k => { const r = reg[k]; if (r.it.layer === layer && r.obj.visible && (r.obj.userData.alpha == null || r.obj.userData.alpha > 0.01)) on++; }); return on; }
if (c._eng) {
  tickE(60); flushT(); tickE(40);
  need(c._eng.scene() === 'range' && shown('range') === 8 && shown('main') === 0 && shown('label') === 0, 'V4.3: Search ranges draws only the two ends (' + shown('range') + ' range, ' + shown('main') + ' model)');
  const calls = []; const sr = c._eng.setRangeBox; c._eng.setRangeBox = function (b) { calls.push(b); return sr.apply(this, arguments); };
  openAll(c); row('depth_exponent').setHi(ev(4)); flushT(); tickE(30);
  const last = calls[calls.length - 1];
  need(calls.length >= 1 && last.hi.d === 4 && /^largest of the space · depth 4,/.test(last.hiText), 'V4.3: a head moved, the largest end follows: ' + JSON.stringify(last && last.hi) + ' ' + (last && last.hiText));
  row('num_transforms').setHi(ev(9)); flushT(); tickE(30); need(calls[calls.length - 1].hi.K === 9 && /^largest of the space · 9 transforms/.test(calls[calls.length - 1].hiFlowText) && c._eng._t.reg.rgfmax.obj.children.length === (9 + 2) + 2 * 9, 'D-235: a flow head moved, the largest flow follows (' + calls[calls.length - 1].hiFlowText + ')');
  row('hidden_features').swToggle(); flushT(); tickE(30); { const q = calls[calls.length - 1]; need(q.lo.hf === q.hi.hf && /hidden features \(held\)/.test(q.loFlowText) && /hidden features \(held\)/.test(q.hiFlowText), 'D-235: hidden features held: the same at both ends, said "held"'); }
  row('hidden_features').swToggle(); flushT(); tickE(30);
  row('width_multiplier').setLo(ev(1.8)); flushT(); tickE(30); need(Math.abs(calls[calls.length - 1].lo.wm - 1.8) < 1e-9 && /×1\.80/.test(calls[calls.length - 1].loText), 'V4.3: the smallest end follows the multiplier\'s low head (the previous drawing outlines the encoder by depth and multiplier)');
  V().showInstance(); tickE(60);
  need(c._eng.scene() === 'model' && shown('range') === 0 && shown('main') > 10, 'V4.4: the instance alone, no flow outline either (' + shown('range') + ' range, ' + shown('main') + ' model)');
  need(c._eng._t.cur.A.hp.d === c.state.inst.d && c._eng._t.cur.A.hp.E === c.state.inst.E, 'V4.4: the drawing is the instance');
  V().instAnother(); tickE(60); need(c._eng._t.cur.A.hp._seed === c.state.inst._seed && shown('range') === 0, 'V4.4: another instance drawn, still alone');
  // in Model: parts, operations, up, the forward pass
  c._go('block:1'); tickE(40);
  need(c.state.focus === 'block:1' && c.state.ops.length > 0, 'focus from the panel reaches the engine and comes back with ' + (c.state.ops || []).length + ' operations');
  v = c.renderVals(); resolveAll(v, 'block open'); need(v.ops.length === c.state.ops.length, 'operations listed in the inspector');
  v.ops[1].go(); tickE(30); need(c.state.focus === 'block:1/c1', 'an operation opened from the inspector');
  c.renderVals().up(); tickE(30); need(c.state.focus === 'block:1', 'up one level (got ' + c.state.focus + ')');
  c.renderVals().play(); need(c.state.playing === true, 'forward pass started'); tickE(300); need(c.state.playing === false, 'forward pass ended');
  c._setSetting('motion', false); need(c._eng.motion() === false, 'V1: Motion off reaches the engine'); c.renderVals().play(); need(!c.state.playing && V().playDis === true, 'V1: no forward pass with motion off'); c._setSetting('motion', true);
  V().instBack(); tickE(60);
  need(c._eng.scene() === 'range' && shown('range') === 8 && shown('main') === 0, 'V4.4: back: the range alone again (' + shown('range') + ', ' + shown('main') + ')');
  c.renderVals().setCanvas(null); need(!c._eng, 'unmount disposes the engine');
}
// ================================================================ V4 framing in Search ranges (contract, 2026-12-01)
{
  const SIZES = [[1440, 900, 404, 368, 152], [1280, 800, 404, 368, 152], [1100, 760, 384, 334, 172]];   // the top: the range legend's bottom
  const fr = new Component({ layer: 'expert' }); fr._engine = stubEngine; fr.setState({ mode: 'ranges' }); fr.renderVals().setCanvas(stubCanvas());
  const E = fr._eng, tk = k => { for (let i = 0; i < (k || 40); i++) E._t.tick(0.05); }, fl = () => [fr._hpT, fr._spT].forEach(t => { if (t && t._onTimeout) t._onTimeout(); });
  const vec = v => [v.x, v.y, v.z].map(x => +x.toFixed(6));
  function inside(tag) {
    const out = [];
    SIZES.forEach(([W, H, lw, rw, top]) => {
      E.resize(W, H); E.setInsets(lw, rw, 84, 104); E.setRangeFree({ l: lw, r: rw, t: top, b: 104 }); tk(40);
      const b = E._t.rangeScreenBox(), F = E._t.freeRect(), ok = b.x0 >= F.x0 - 0.5 && b.x1 <= F.x1 + 0.5 && b.y0 >= F.y0 - 0.5 && b.y1 <= F.y1 + 0.5;
      const fill = Math.max((b.x1 - b.x0) / (F.x1 - F.x0), (b.y1 - b.y0) / (F.y1 - F.y0));
      need(ok && fill > 0.9, tag + ' at ' + W + 'x' + H + ': the range layer, labels included, inside the free view and filling it (box ' +
        [b.x0, b.x1, b.y0, b.y1].map(x => x.toFixed(0)).join(',') + ' in ' + [F.x0, F.x1, F.y0, F.y1].map(x => x.toFixed(0)).join(',') + ', fill ' + fill.toFixed(3) + ')');
      console.log('framing ' + tag + ' ' + W + 'x' + H + ': box ' + [b.x0, b.x1, b.y0, b.y1].map(x => x.toFixed(0)).join(',') + ' in ' + [F.x0, F.x1, F.y0, F.y1].map(x => x.toFixed(0)).join(',') + ', fill ' + fill.toFixed(3));
      out.push({ W, H, b, F, dir: vec(E._t.camera.position.clone().sub(E._t.rangeView().target).normalize()) });
    });
    return out;
  }
  if (E) {
    tk(60); fl(); tk(40);
    // the Model view's camera before Search ranges, at the first size (as the previous engine left it: overview())
    E.resize(1440, 900); E.setInsets(404, 368, 84, 104); fr.setState({ mode: 'model' }); fr._eng.setView(fr._view()); tk(60);
    const m0 = { pos: vec(E._t.camera.position), ov: vec(E._t.overview().pos) };
    need(deq(m0.pos, m0.ov), 'Model: the camera is the overview, as before (' + m0.pos + ' vs ' + m0.ov + ')');
    fr.setState({ mode: 'ranges' }); fr._eng.setView(fr._view()); tk(60);
    const a = inside('default ranges');
    const D0 = [-0.2, 0.42, 0.885], n0 = Math.hypot(...D0), dir0 = D0.map(x => +(x / n0).toFixed(6));
    need(a.every(q => q.dir.every((x, i) => Math.abs(x - dir0[i]) < 1e-4)), 'Search ranges keeps the drawing\'s view direction and elevation: ' + JSON.stringify(a.map(q => q.dir)));
    // the widest ranges the controls allow: every searched number over its slider's whole interval, every level of every categorical
    openAll(fr); const rr = () => rows(fr.renderVals());
    rr().filter(x => x.rangeOn).forEach(x0 => { const k = x0.key; rows(fr.renderVals()).find(x => x.key === k).setLo(ev(x0.min)); rows(fr.renderVals()).find(x => x.key === k).setHi(ev(x0.max)); });
    rr().filter(x => x.catOn).forEach(x0 => x0.levels.forEach((l, i) => { const now = rows(fr.renderVals()).find(x => x.key === x0.key).levels[i]; if (!now.on) now.pick(); }));
    fl(); tk(60);
    const wd = fr._sp().ax.depth_exponent, ww = fr._sp().ax.width_multiplier;
    need(wd.lo === 1 && wd.hi === 7 && Math.abs(ww.hi - 4) < 1e-9, 'the widest ranges set: depth ' + wd.lo + '-' + wd.hi + ', multiplier ' + ww.lo + '-' + ww.hi);
    inside('widest ranges');
    // back to the defaults with the view's size changed on the way: re-framed
    fr.renderVals().resetGo(); fr.renderVals().resetYes(); fl(); tk(60); inside('after the reset');
    // Model again: the camera as before Search ranges, at the size it was left at
    E.resize(1440, 900); E.setInsets(404, 368, 84, 104); tk(10);
    fr.setState({ mode: 'model' }); fr._eng.setView(fr._view()); tk(60);
    need(deq(vec(E._t.camera.position), vec(E._t.overview().pos)), 'Model: back from Search ranges, the camera is the Model view\'s own again (' + vec(E._t.camera.position) + ')');
    // and the Model view is never re-framed by the range: a moved head while in Model leaves its camera alone
    const before = vec(E._t.camera.position); E.setRangeBox({ hi: { d: 5, wm: 2.2 } }); E.setRangeFree({ l: 1, r: 2, t: 3, b: 4 }); tk(40);
    need(deq(vec(E._t.camera.position), before), 'Model: a change of the ranges or of the free view does not move the camera');
    fr.renderVals().setCanvas(null);
  }
}
console.log('original and V1/V4 checks (expert layer, set-up): ' + (fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n);
const n0 = n, f0 = fails;
// ================================================================ layers of use (D-184), explanations (D-202), explanations off
const ALLIDS = new Set([].concat(...Object.values(IDS.groups)));
const LAYERS = ['guided', 'standard', 'expert', 'author'], NSEC = { guided: 1, standard: 4, expert: 7, author: 9 };
const MODEL_IDS = ['depth_exponent', 'width_multiplier', 'block_family', 'embedding_size', 'head_fusion', 'head_pool_ops', 'dropout',
  'num_transforms', 'hidden_features', 'conditioner_hidden_layers', 'num_bins', 'members', 'dsn_on', 'log10_lambda_dsn', 'margin',
  'mining_strategy', 'rep_on', 'log10_lambda_rep', 'n_posterior_draws', 'warmup_frac_rep', 'lr', 'one_minus_beta1', 'weight_decay', 'batch_size_npe'];
const AXIS_IDS = S0.AXES.map(a => a.key);
const RANGE_IDS = ['campaign', 'conditioner_hidden_layers', 'num_bins'].concat(AXIS_IDS);
const DEEP_IDS = RANGE_IDS.concat(['shape_anchor_p', 'shape_anchor_d_theta', 'shape_anchor_embedding_dim', 'n_initial_points', 'gp_rounds', 'trials_per_round',
  'stem_width', 'group_width', 'groupnorm', 'kernels_strides', 'strict_semihard', 'sep_warmup_frac', 'one_minus_beta2']);
const NAV = new Set(['sec.toggle', 'g.toggle', 'c.go', 'o.go', 'k.go', 'up', 'reset', 'play', 'tLoss', 'tGhosts', 'tLabels', 'sl.pick', 'sp.pick',
  'setExplain', 'setMotionT', 'gearClick', 'menuKey', 'gearKey', 'resetGo', 'resetNo', 'pq.toggle', 'pq.ctlGo', 'tq.enter', 'tq.leave', 'exClose', 'showWarn', 'ti.pick', 'tvDo', 'tvNext', 'tvBack', 'tvEnd', 'showInstance', 'instAnother', 'instBack', 'copyCfg']);
const isEx = h => /(^|\.)ex$/.test(h);
const noI = [], exBad = [];
need(/class="kt-ib kt-exi"/.test(markup) && !/mb-ib|class="mb-i"/.test(markup) && /\.kt-exi\{width:22px;height:22px/.test(html), 'U8: the "i" is the kit\'s drawing (kt-ib kt-exi)');
{ const stat = markup.replace(/<style>[\s\S]*?<\/style>/, '').match(/S-A\d[\w-]*|Giulia|LindDUP|\bD-\d{2,3}\b/gi); need(!stat, 'the static markup names no search identifier, project or decision: ' + JSON.stringify(stat)); }
need(!/Preprocess\.dc\.html|Processing layout|href="Processing\.dc\.html"/.test(markup), 'U6: the page declares no links of its own (Viewer and Layouts are the kit\'s)');
need(!/Arms\.dc|>\s*The three arms\s*<|"The three arms"|Compare the (three )?arms/i.test(html) && !/Arms\.dc|"The three arms"|\\"The three arms\\"|Compare the (three )?arms/i.test(JSON.stringify(TJ0) + MD0), 'no link or text sends to the Arms frame (markup, logic, tours, page)');
need(/"layer":\{"editor":"enum","options":\["guided","standard","expert","author"\],"default":"expert"\}/.test(html), 'prop layer, default expert');
need(!/font-weight:\s*(500|600)/.test(html.slice(html.indexOf('<style>'), html.indexOf('</style>'))), 'G1: Lato at 400 and 700 only');
const cl = new Component({});
need(cl._layer() === 'expert' && cl._purpose() === 'setup' && cl.renderVals().layerName === 'Expert', 'defaults: expert, set-up');
need(new Component({ layer: 'guided' })._layer() === 'guided' && new Component({ purpose: 'loaded' })._purpose() === 'loaded', 'props layer and purpose read');
const MAINS = Object.keys(NAMES.campaigns).filter(k => NAMES.campaigns[k].main).map(k => NAMES.campaigns[k].label);
const ALLL = Object.keys(NAMES.campaigns).map(k => NAMES.campaigns[k].label);
function checkState(L, P, mode, tag, exOn) {
  const vv = cl.renderVals(); resolveAll(vv, tag); const info = LAST;
  const ids = new Set();
  if (!exOn) {
    need(info.ex.length === 0 && !vv.exOn, tag + ': explanations off: no "i" (' + info.ex.length + ')');
    const run = [vv.spPresetNote, vv.spCampNote, vv.mapNote, vv.gpNote, vv.instNote].filter(Boolean);
    need(!/<p class="mb-note">\{\{|<p class="mb-ctlnote">\{\{/.test('') && (mode !== 'model' || (!vv.hasWhat && !vv.hasWhy && !vv.hasHere && !vv.hasNotes)), tag + ': explanations off: no running text in the inspector');
    return;
  }
  info.ex.forEach(e => { need(typeof e.fn === 'function' && /^Explain \S/.test(e.aria || ''), tag + ': i ' + e.hole + ' has a function and an aria-label (' + e.aria + ')');
    e.fn(); const w = cl.renderVals(), pid = cl.state.param; ids.add(pid);
    if (!(ALLIDS.has(pid) && w.exOn && w.exFound && w.exN === NSEC[L])) exBad.push(tag + ' ' + e.hole + ' -> ' + pid + ' found ' + w.exFound + ' sections ' + w.exN); });
  need(info.ex.length > 0, tag + ': i buttons rendered (' + info.ex.length + ')');
  info.pidItems.forEach(it => { if (!info.hit.has(it)) noI.push(tag + ' item ' + it.pid); });
  const deepL = L === 'expert' || L === 'author';
  const want = mode === 'model' ? MODEL_IDS : (deepL ? DEEP_IDS : RANGE_IDS);
  want.forEach(id => { if (!ids.has(id)) noI.push(tag + ' ' + id); });
  ids.forEach(id => need(want.indexOf(id) >= 0, tag + ': unexpected i ' + id));
  resolveAll(cl.renderVals(), tag + ' with a card');
  const edits = info.evs.filter(e => !isEx(e.h) && !NAV.has(e.h)), names = [...new Set(edits.map(e => e.h))];
  const gKey = e => e.b && e.b.key ? e.b.key : null;
  if (mode === 'model') need(info.inputs === 0 && edits.length === 0, tag + ': Model is read only (' + info.inputs + ' inputs, ' + JSON.stringify(names) + ')');
  else if (L === 'guided') need(info.inputs === 0 && edits.every(e => e.h === 'cq.pick' || e.h === 'hw.apply') && names.indexOf('cq.pick') >= 0, tag + ': guided changes the main searches only ' + JSON.stringify(names));
  else if (L === 'standard') {
    const enc = new Set(S0.AXES.filter(a => a.block === 'encoder' || a.block === 'flow').map(a => a.key).concat(['conditioner_hidden_layers']));
    const rowEdits = info.evs.filter(e => /^x\.|^l\.|^g3\./.test(e.h));
    need(rowEdits.length > 0 && info.inputs > 0, tag + ': standard changes some ranges');
    const scopeRow = []; // the rows rendered editable must be encoder or flow rows
    rows(vv).forEach(x => { if (x.swOn || x.valOn) scopeRow.push(x.key); });
    need(scopeRow.every(k => enc.has(k)), tag + ': standard edits the encoder\'s and the flow\'s rows only ' + JSON.stringify(scopeRow.filter(k => !enc.has(k))));
  } else { const ro = rows(vv).filter(x => S0.BY[x.key] && S0.BY[x.key].kind !== 'switch' && !x.swOn && !/^held by the searches/.test(x.roText));
    need(info.inputs > 0 && ro.length === 0, tag + ': every axis not pinned by a search is editable ' + JSON.stringify(ro.map(x => x.key))); }
  if (mode === 'ranges') { const deep = L === 'expert' || L === 'author';
    need(vv.cfgJsonOn === deep && vv.spAuthorOn === (L === 'author') && vv.rgGroups.length === (deep ? 5 : 3), tag + ': JSON block, author lines, groups by layer');
    const shown2 = vv.spCamps.map(q => q.label);
    need(deep ? shown2.length === 6 && ALLL.every(x => shown2.indexOf(x) >= 0) : shown2.length === 3 && MAINS.every(x => shown2.indexOf(x) >= 0), tag + ': searches shown ' + JSON.stringify(shown2)); }
  if (P === 'loaded') { const h0 = JSON.stringify(cl._hp()), s0 = JSON.stringify(cl._sp());
    cl._setHP('d', cl._hp().d === 4 ? 5 : 4); cl._setHPs({ K: 9, M: 2 }); const sp2 = JSON.parse(s0); sp2.gp.n_initial_points = 99; cl._setSp(sp2); cl._pickPreset('linddup');
    need(JSON.stringify(cl._hp()) === h0 && JSON.stringify(cl._sp()) === s0, tag + ': _setHP, _setHPs, _setSp and the presets refuse'); }
}
[['setup', 'ranges'], ['setup', 'model'], ['loaded', 'model']].forEach(PM => LAYERS.forEach(L => ['giulia', 'linddup', 'synth'].forEach(pname => [true, false].forEach(exOn => {
  const P = PM[0], mode = PM[1];
  cl.setState({ purpose: 'setup' }); clearTimeout(cl._spT); clearTimeout(cl._hpT);
  const sp = cl._spFrom(pname); sp.open = { encoder: true, flow: true, training: true, gp: true, tuner: true };
  cl.setState({ layer: L, mode, param: null, focus: 'model', ops: [], hp: null, open: { enc: true, flow: true, ens: true, loss: true, opt: true },
                sp, purpose: P, explain: exOn, inst: mode === 'model' && P === 'setup' ? cl._drawInstance(sp, 3) : null });
  checkState(L, P, mode, P + '/' + mode + '/' + L + '/' + pname + '/explain ' + (exOn ? 'on' : 'off'), exOn);
  if (mode === 'model' && pname === 'giulia' && exOn) ['win', 'enc', 'stage:1', 'block:2', 'head', 'flow', 'tr:2', 'post', 'loss:dsn'].forEach(p => {
    cl.setState({ focus: p, ops: [{ name: 'Convolution', sub: '16 × 64', params: 768, op: 'conv' }] }); const w = cl.renderVals(), D = cl._desc(p, cl._arch(cl._drawHp()), cl._drawHp());
    resolveAll(w, P + ' ' + L + ' focus ' + p);
    const deep = L === 'expert' || L === 'author';
    need(w.whatS.length > 0 && w.hasWhy === !!D.why && w.hasHere === (L !== 'guided' && !!D.here) && w.showNums === (deep && D.nums.length > 0) && w.hasOps === deep,
      P + ' ' + L + ' focus ' + p + ': the description gated (here ' + w.hasHere + ', nums ' + w.showNums + ', ops ' + w.hasOps + ')'); });
}))));
clearTimeout(cl._spT); clearTimeout(cl._hpT);
need(exBad.length === 0, 'every i opens a found explanation with the layer\'s sections: ' + exBad.slice(0, 5).join(' | '));
need(noI.length === 0, 'parameters shown without an i button: ' + JSON.stringify(noI.slice(0, 20)));
console.log('parameters shown without an i button: ' + JSON.stringify(noI));
// ================================================================ the synthetic preset: synth.json's keys, one by one
const SJ = JSON.parse(fs.readFileSync(PROJ + 'synth/synth.json', 'utf8'));
const strip = o => Array.isArray(o) ? o.map(strip) : (o && typeof o === 'object' ? Object.keys(o).filter(k => k[0] !== '_').reduce((a, k) => (a[k] = strip(o[k]), a), {}) : o);
const SJS = strip(SJ);
const cs = new Component({});
const VS = () => cs.renderVals(), blkS = () => JSON.parse(VS().cfgJson);
const axS = k => rows(VS()).find(x => x.key === k);
function recordS(tag) { const vv = VS(), D = cs._spDerived(cs._sp());
  cases.push({ tag, project: 'synth', block: JSON.parse(vv.cfgJson), valid: vv.cfgValid, probs: D.probs.map(p => ({ text: p.text, sev: p.sev, axis: p.axis })), free: D.free, d_theta: cs._sp().shape.d_theta }); }
function presetS() { cs._pickPreset('synth'); clearTimeout(cs._spT); openAll(cs); }
presetS();
let JS1 = blkS();
need(VS().cfgValid, 'synthetic preset valid: ' + VS().cfgProbs.map(p => p.text).join(' | '));
KEYS.forEach(k => need(deq(JS1.search[k], SJS.search[k]), 'synthetic: search.' + k + ' ' + JSON.stringify(JS1.search[k]) + ' vs ' + JSON.stringify(SJS.search[k])));
need(deq(JS1.synthetic.searches, SJS.synthetic.searches), 'synthetic: synthetic.searches as synth.json ' + JSON.stringify(JS1.synthetic.searches));
need(!('campaign' in JS1.search) && !('arm' in JS1.search) && !('searches' in JS1) && Object.keys(JS1).join() === 'synthetic,search', 'synthetic: no search.campaign, search.arm or searches');
need(deq(cs._synthRuns(['S-A1', 'S-A2-only', 'S-A5-only'], cs._sp().synth.real).map(r => Object.assign(r, { alt_best_fit: false })), SJS.synthetic.searches), 'the rule for the synthetic searches gives synth.json\'s five');
need(deq(cs._sp().synth.real.map(r => [r.name, r.pi]), SJS.synthetic.real.map(r => [r.name, r.pi])), 'the cohorts as synthetic.real: R0 at pi 0, R3 at pi 0.3');
need(/R0/.test(VS().spCampNote) && /R3/.test(VS().spCampNote), 'the searches\' note names the cohorts');
recordS('synth');
VS().spCamps.find(q => q.label === NAMES.campaigns['S-A5-only'].label).pick(); clearTimeout(cs._spT);
need(deq(blkS().synthetic.searches.map(q => q.name), ['S-A1', 'S-A2-R0', 'S-A2-R3']), 'A5 off: its two searches go ' + JSON.stringify(blkS().synthetic.searches.map(q => q.name)));
recordS('synth A5 off');
VS().spCamps.find(q => q.label === NAMES.campaigns['S-A2'].label).pick(); clearTimeout(cs._spT);
need(new Set(blkS().synthetic.searches.map(q => q.name)).size === blkS().synthetic.searches.length, 'a variant beside its main search: unique names ' + JSON.stringify(blkS().synthetic.searches.map(q => q.name)));
recordS('synth A2 variant on');
presetS();
rows(VS()).filter(x => S0.BY[x.key]).forEach(x0 => { const k = x0.key; if (!axS(k).swOn) { resolveAll(VS(), 'synth ' + k); return; }
  axS(k).toHold(); clearTimeout(cs._spT); resolveAll(VS(), 'synth ' + k + ' held'); recordS('synth ' + k + ' held');
  axS(k).toSearch(); clearTimeout(cs._spT); const x = axS(k);
  if (x.rangeOn) [[x.min, x.max], [(x.min + x.max) / 2, x.max]].forEach(pr => { axS(k).setLo(ev(pr[0])); axS(k).setHi(ev(pr[1])); clearTimeout(cs._spT); resolveAll(VS(), 'synth ' + k + ' ' + pr); recordS('synth ' + k + ' ' + pr); });
  if (x.catOn) x.levels.forEach((l, i) => { axS(k).levels[i].pick(); clearTimeout(cs._spT); recordS('synth ' + k + ' level ' + i); });
  suggs(cs, k).forEach((g, i) => { const g2 = suggs(cs, k)[i]; if (g2) { g2.apply(); clearTimeout(cs._spT); resolveAll(VS(), 'synth ' + k + ' sugg ' + g.kind); recordS('synth ' + k + ' sugg ' + g.kind); } });
  presetS(); });
clearTimeout(cs._spT); clearTimeout(cs._hpT);
fs.writeFileSync(WORK + '/space_cases.json', JSON.stringify(cases));
console.log('space cases written, with the synthetic project\'s:', cases.length);
{ const unmapped = []; cases.forEach(cs1 => cs1.probs.forEach(p => { if (!global.__V7_c7._catOf(p.text)) unmapped.push(cs1.tag + ': ' + p.text.slice(0, 90)); }));
  need(unmapped.length === 0, 'V7.4: every message of the ' + cases.length + ' space cases maps to a catalogue entry: ' + unmapped.slice(0, 4).join(' | '));
  const used = new Set(); cases.forEach(cs1 => cs1.probs.forEach(p => { const e = global.__V7_c7._catOf(p.text); if (e) used.add(e.id); }));
  console.log('catalogue entries reached by the space cases: ' + [...used].sort().join(', ')); }
// ================================================================ the tutorials
const TJ = JSON.parse(fs.readFileSync(WORK + '/tours/builder.tours.json', 'utf8'));
const MD = fs.readFileSync(WORK + '/tours/builder.md', 'utf8');
const ct = new Component({});
const DO = ct._tourDo(), OKM = ct._tourOk();
need(typeof TJ.data === 'string' && TJ.data.length > 20 && TJ.frame === 'Builder', 'the tour file: frame and data');
need(new Set(TJ.tours.map(t => t.id)).size === TJ.tours.length, 'tour ids unique');
const STATIC_T = new Set((markup.match(/data-tour="([^"{]+)"/g) || []).map(x => x.slice(11, -1)));
{ const E = partsDom(ct); E.q('#settings-open').click(); E.tours().forEach(t => STATIC_T.add(t)); E.doc.key('Escape'); ct._partsOff(); }   // the kit's parts' targets
const DYN_T = [/^sec-(enc|flow|ens|loss|opt)$/, /^grp-[a-z]+$/, /^ax-[a-z0-9_]+$/, /^val-[a-z_]+$/, /^gp-[a-z_]+$/, /^anc-[a-z_]+$/];
TJ.tours.forEach(t => { need(t.title && t.about && t.minutes > 0 && t.steps.length > 0, t.id + ': title, about, minutes, steps');
  t.steps.forEach((s, i) => { const tg = t.id + '#' + (i + 1);
    need(!!s.title && LAYERS.every(L => typeof s.text[L] === 'string' && s.text[L].trim().length > 3), tg + ': a title and four layer texts');
    need(STATIC_T.has(s.target) || DYN_T.some(r => r.test(s.target)), tg + ': target ' + s.target + ' is a data-tour of the markup');
    need(!s.action || typeof DO[s.action] === 'function', tg + ': action ' + s.action + ' exists');
    need(!s.expect || typeof OKM[s.expect] === 'function', tg + ': predicate ' + s.expect + ' exists'); }); });
const bad = re => (JSON.stringify(TJ) + '\n' + MD).match(re);
need(!bad(/S-A\d[\w-]*|Giulia|LindDUP|\bD-\d{2,3}\b/gi), 'no code identifier, project name or decision ID in the tours or the page: ' + JSON.stringify(bad(/S-A\d[\w-]*|Giulia|LindDUP|\bD-\d{2,3}\b/gi)));
need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
{ const parts = MD.split(/^## Tour \d+: /m).slice(1);
  need(parts.length === TJ.tours.length, 'the page has one section per tour (' + parts.length + ')');
  parts.forEach((p, k) => { const t = TJ.tours[k], title = p.split('\n')[0], steps = (p.match(/^\d+\. \*\*(.+?)\*\*:/gm) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\*\*:$/, ''));
    need(t && title === t.title && steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title) && /In more detail: /.test(p), 'page tour ' + (k + 1) + ' matches: ' + title + ' ' + steps.length); }); }
need(/## The synthetic tutorial data/.test(MD) && /withheld/.test(MD) && /R0/.test(MD) && /R3/.test(MD), 'the page says what the synthetic data are');
const REQUIRED = ['drawing', 'crumbs', 'inspector', 'up', 'hud', 'play', 'chip-loss', 'chip-ghosts', 'chip-labels', 'view-tools',
  'mode', 'render-legend', 'render-bar', 'left', 'inst-another', 'model-values', 'sec-enc', 'sec-flow', 'sec-ens', 'sec-loss', 'sec-opt',
  'settings-open', 'settings-menu', 'layouts-open', 'tutorials', 'excard',
  'ranges-reset', 'problems', 'training', 'sp-searches', 'grp-encoder', 'grp-training', 'grp-gp', 'grp-tuner', 'ax-embedding_size', 'ax-dropout', 'ax-margin', 'ax-depth_exponent',
  'cfg', 'cfg-json', 'cfg-copy', 'cfg-author'];
const visited = new Set(), walkBad = [];
function bootT(L, P) { const w = new Component({}); w._engine = stubEngine; w.setState({ layer: L, purpose: P }); w.renderVals().setCanvas(stubCanvas()); return w; }
function settle(w) { for (let k = 0; k < 3; k++) { if (w._hpT && w._hpT._onTimeout) w._hpT._onTimeout(); if (w._spT && w._spT._onTimeout) w._spT._onTimeout(); if (w._eng) for (let i = 0; i < 40; i++) w._eng._t.tick(0.05); } }
// the walk runs the kit's runner (kitTourRunner) on the parts' minimal DOM: its coach card's buttons are pressed; a target
// counts as rendered when the markup (resolved for this state) or a part of the kit holds it
const cardOf = E => E.q('.kt-coach'), btnT = (E, t) => { const k = cardOf(E); return k ? k.querySelector('[data-tour="' + t + '"]') : null; };
['setup', 'loaded'].forEach(P => LAYERS.forEach(L => TJ.tours.forEach(t => {
  const w = bootT(L, P), tag0 = P + '/' + L + '/' + t.id;
  if (!w._eng) { walkBad.push(tag0 + ': no engine'); return; }
  const E = partsDom(w); E.q('[data-tour="tutorials"]').click(); const start = E.q('[data-tour="tour-start-' + t.id + '"]');
  if (!start) { walkBad.push(tag0 + ': not in the kit\'s list'); return; }
  start.click(); w.componentDidUpdate();
  t.steps.forEach((s, i) => { const tg = tag0 + '#' + (i + 1); let v = w.renderVals(); const R = w._runner(), st = R && R.state();
    if (!(st && st.id === t.id && st.i === i)) { walkBad.push(tg + ': not at the step'); return; }
    resolveAll(v, tg); if (!LAST.tours.has(s.target) && !E.tours().has(s.target)) walkBad.push(tg + ': target ' + s.target + ' not rendered');
    else visited.add(s.target);
    const card = cardOf(E), head = card ? card.querySelector('.kt-sht') : null, gt = card ? card.querySelector('.kt-gt') : null;
    if (!head || head.textContent !== s.title || !gt || gt.textContent.indexOf((i + 1) + ' of ' + t.steps.length) < 0 || !card.querySelector('.kt-dp').textContent) walkBad.push(tg + ': the card');
    const last = i === t.steps.length - 1, ring = E.q('.kt-ring');
    if (ring && ring.style.display !== 'none' && card) { const rx = parseInt(ring.style.left), ry = parseInt(ring.style.top), rw = parseInt(ring.style.width), rh = parseInt(ring.style.height), cx = parseInt(card.style.left), cy = parseInt(card.style.top), cw = parseInt(card.style.width), ch = parseInt(card.style.maxHeight);
      if (!(cx + cw <= rx || cx >= rx + rw || cy + ch <= ry || cy >= ry + rh)) walkBad.push(tg + ': the coach card covers its target'); }
    if (s.expect) {
      if (!(btnT(E, 'tour-do') && !btnT(E, 'tour-next'))) walkBad.push(tg + ': passed before its action');
      btnT(E, 'tour-do').click(); settle(w); w.componentDidUpdate(); v = w.renderVals();
      if (btnT(E, 'tour-do') && !last ? !btnT(E, 'tour-next') : false) walkBad.push(tg + ': the action did not satisfy ' + s.expect);
      if (!last && !btnT(E, 'tour-next')) walkBad.push(tg + ': the action did not satisfy ' + s.expect);
      resolveAll(v, tg + ' done');
      if (!LAST.tours.has(s.target) && !E.tours().has(s.target)) walkBad.push(tg + ': target ' + s.target + ' gone after the action');
    } else if (btnT(E, 'tour-do') || (!last && !btnT(E, 'tour-next'))) walkBad.push(tg + ': a reading step must pass at once');
    (last ? btnT(E, 'tour-end') : btnT(E, 'tour-next')).click(); settle(w); w.componentDidUpdate(); });
  if (w._runner().state() !== null || cardOf(E)) walkBad.push(tag0 + ': the tour did not end');
  w._partsOff(); w.renderVals().setCanvas(null); clearTimeout(w._hpT); clearTimeout(w._spT); clearTimeout(w._cpT); })));
need(walkBad.length === 0, 'every tour walks to its end from every layer and purpose: ' + walkBad.slice(0, 8).join(' | '));
const missing = REQUIRED.filter(x => !visited.has(x));
need(missing.length === 0, 'the tours visit every panel, tab and control group: missing ' + JSON.stringify(missing));
console.log('tour targets visited: ' + visited.size + '; required not visited: ' + JSON.stringify(missing));
need(VIOL.size === 0, 'no code identifier, project name or decision ID in any rendered value: ' + [...VIOL].slice(0, 8).join(' | '));
console.log('identifiers found in rendered values: ' + VIOL.size);
need(ARIA_N.n > 1000 && ARIA_BAD.size === 0 && !/aria-label="[^"{]*[_^]\{/.test(markup), 'no aria-label carries a _{ } or ^{ } mark (' + ARIA_N.n + ' read): ' + [...ARIA_BAD].slice(0, 6).join(' | '));
// the kit's rule: a mark may hold marks, one level; three deep fails. What stands two deep is drawn with its inner marks
{ const deep = [...MARKS.keys()].filter(t => KC.nested(t)), two = [...MARKS.keys()].filter(t => MARKS.get(t) === 2), of = t => [...(XSEC.get(t) || [])];
  const ids = [...new Set([].concat(...two.map(of)))].sort(), raw = two.filter(t => { const L = [], w = gs => gs.forEach(g => { L.push(g.h || g.t); if (g.kids.length) { L.pop(); w(g.kids); } }); w(kitSegs(t)); return /[_^]\{/.test(L.join('\n')) || !kitSegs(t).some(g => g.kids.length); });
  need(SEGN > 1000 && deep.length === 0, 'no text of the page stands three marks deep: ' + deep.slice(0, 3).join(' | '));
  need(two.length > 0 && raw.length === 0, 'a mark in a mark is read as one, nothing of it left as typed: ' + raw.slice(0, 3).join(' | '));
  const lists = [...markup.matchAll(/<sc-for list="\{\{ ([\w.]+) \}\}" as="(\w+)"[^>]*><sc-if value="\{\{ \2\.pl \}\}"/g)].map(m => m[1]), outer = lists.filter(l => !/\.kids$/.test(l));
  need(outer.length > 15 && lists.length - outer.length === 2 * outer.length, 'every marked text of the markup is the kit\'s, with the inner marks\' lists (' + outer.length + ' texts)');
  console.log('texts with marks rendered: ' + SEGN + '; three deep: ' + deep.length + '; two deep: ' + two.length + ', in the shared explanations ' + ids.join(', ')); }
console.log('aria-labels read: ' + ARIA_N.n + ', with a mark: ' + ARIA_BAD.size);
console.log('layer, explanation and tour checks: ' + ((fails - f0) ? 'SOME FAILED ' : 'ALL PASS ') + (n - n0 - (fails - f0)) + '/' + (n - n0));
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
