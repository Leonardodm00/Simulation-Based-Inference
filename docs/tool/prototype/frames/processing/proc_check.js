// node proc_check.js : the Processing layout's component (D-232), run as the workbench's check runs its own (the harness
// below is frames/bench/bench_check.js's, copied): a stand-in for the canvas runtime's DCLogic, a fake clock, a stub canvas.
// Its sections: (A) every hole in every state; (B) the settings menu (V1); (C) the right menu, the runs, the overlays
// absent before and present after their step (V2.2, V2.3); (D) the stage switch (V2.4); (E) the picker and the probe
// window in step (V2.5); (F) the shapes per subregion (V2.6); (G) the numbers: the workbench's references (V2.7);
// (H) the tours; (I) display names and words. Usage: node --max-old-space-size=3000 proc_check.js [frame]
// The workbench's header follows.
// node bench_check.js : the workbench's component, run with a stand-in for the canvas runtime's DCLogic (setState
// merges and calls componentDidUpdate, as React does), a fake clock for the simulated waits and a stub canvas.
// The working layout of D-218 as revised by D-221:
//  (1) every hole resolves in every layer x model mode x source kind x bank x explanations x workflow x reference x
//      page, and for every preset x panel options popover x layer; every sc-if / sc-for carries its hint;
//  (2) the read-only rule; (3) every control driven; (4) every parameter shown has an id and found === true;
//  (5) explanations off: no running text; (6) paused: no motion; (7) a replaced request never lands;
//  (8) the saved results; (9) the compliance port and its three states; (10) the numeric references (bench_ref.json:
//  band-pass, detection, traces, statistics against Session.statistics, bursts against burst_definition_check.py,
//  maps against SciPy, quartiles against numpy); (11) the tours; (12) the display-name scan; (13) the expanded views;
//  (14) the zones' geometry; (15) the Metadata and State pages against the dump of real SpikeInterface objects.
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/proc/Processing.dc.html';
const html = fs.readFileSync(FRAME, 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require(__dirname + '/../shared/explain_ids.json');
const ALLIDS = [].concat(...Object.values(IDS.groups));
const BENCH = '/home/claude/work/proto/bench/';   // the workbench's generated cases and references (bench_dump.js, bench_ref.py): read only
const REF = JSON.parse(fs.readFileSync(BENCH + 'bench_ref.json', 'utf8'));
const NAMES = require(__dirname + '/../shared/names.json');
const META = JSON.parse(fs.readFileSync(BENCH + 'bench_meta.json', 'utf8'));
const PALJ = require(__dirname + '/../shared/palettes.json'), PANELS = require(__dirname + '/../shared/panels.json');
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails <= 80) console.log('FAIL', m); } }
global.window = global; global.innerWidth = 1440; global.innerHeight = 900;
global.document = { hidden: false, addEventListener() {}, removeEventListener() {} };
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); if (this.componentDidUpdate && !this._noDU) this.componentDidUpdate(); } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
// ---------------------------------------------------------------- the fake clock and frames
function clock() { const q = []; let id = 0, now = 0;
  return { q, timer: { set(f, ms) { q.push({ id: ++id, f, at: now + ms }); return id; }, clear(i) { const k = q.findIndex(x => x.id === i); if (k >= 0) q.splice(k, 1); } },
    flush(limit) { let k = 0; while (q.length && k++ < (limit || 10000)) { q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); } return k; },
    step() { if (!q.length) return false; q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); return true; } }; }
function mk(extra) { const ck = clock(), frames = []; const c = new Component(extra || {});
  c._hostExtra = { timer: ck.timer, raf: f => { frames.push(f); return frames.length; }, caf: () => {}, now: () => '2026-11-29 12:00' }; c._ck = ck; c._frames = frames; return c; }
// ---------------------------------------------------------------- display names
const BAD = [/Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/];
const badSeen = new Set();
function scanText(s, where) { if (typeof s !== 'string') return; BAD.forEach(re => { if (re.test(s)) badSeen.add(where + ': ' + s.slice(0, 90)); }); }
scanText(markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '), 'markup text');
(markup.match(/aria-label="[^"]*"/g) || []).forEach(a => scanText(a, 'markup aria'));
// ---------------------------------------------------------------- the markup evaluated as the runtime would
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}|<(\/?)(p|span|b|button|a|h2|pre)\b/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], at: m.index } : m[3] ? { close: !!m[2], tag: m[3], attrs: m[4] } : { el: m[7] }); return out; }
const TOK = tokens(markup);
// a hole's value is TEXT when the hole is not inside an attribute
function isAttr(at) { const before = markup.slice(Math.max(0, at - 300), at), lt = before.lastIndexOf('<'), gt = before.lastIndexOf('>'); return lt > gt; }
function attrNameAt(at) { const before = markup.slice(Math.max(0, at - 400), at), lt = before.lastIndexOf('<'), gt = before.lastIndexOf('>'); if (lt <= gt) return null; const m = /([\w-]+)="[^"]*$/.exec(before.slice(lt)); return m ? m[1] : null; }
TOK.forEach(t => { if (t.hole) { t.attr = isAttr(t.at); t.attrName = attrNameAt(t.at); } });
const ariaBad = new Set(); let ariaSeen = 0;
let lastRendered = new Set(), lastTexts = [], renderedInfos = [];
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = []; renderedInfos = [];
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (!t.tag) continue;
      if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.el) continue;
      if (t.dtour !== undefined) { rendered.add(t.dtour.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (m0, h) => { const v = look(h, sc); if (v === undefined) unresolved.add(h); return String(v); })); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); if (/\.go$/.test(t.hole) && typeof v === 'function') renderedInfos.push(look(t.hole.slice(0, -3), sc)); else if (typeof v !== 'function') { scanText(String(v), 'hole ' + t.hole); if (!t.attr) texts.push({ h: t.hole, v: String(v) });
        if (t.attrName === 'aria-label') { ariaSeen++; if (/[_^]\{/.test(String(v))) ariaBad.add(t.hole + '=' + String(v)); } } continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach((it, ix) => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2])); }); }
      i = end; }
  }
  run(0, TOK.length, [{}]);
  lastRendered = rendered; lastTexts = texts;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
}
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
['Preprocess.dc.html', 'Main.dc.html'].forEach(f => need(markup.indexOf('href="' + f + '"') >= 0, 'a link to ' + f));
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime');
need(!/backdrop-filter|\.glass/.test(html), 'the minimal look: no glass panels');
need(code.indexOf('function prepCore()') >= 0 && code.indexOf(fs.readFileSync(__dirname + '/../prep/prep_core.js', 'utf8').split('function prepCore() {')[1].split('if (typeof module')[0].trim().slice(0, 4000)) >= 0, 'prep_core.js is inlined as it is (not forked)');
// ---------------------------------------------------------------- the stub canvas
const canvasStrings = [];
function stubCanvas(log) { const ctx = new Proxy({}, { get(t, k) { if (k in t) return t[k];
      if (k === 'measureText') return s => ({ width: 7 * String(s).length });
      return (...a) => { if (k === 'fillText') canvasStrings.push(String(a[0])); if (log) log.push(String(k) + JSON.stringify(a.map(x => typeof x === 'number' ? Math.round(x * 1000) / 1000 : x))); }; },
    set(t, k, v) { if (log) log.push(String(k) + '=' + v); t[k] = v; return true; } });
  const L = []; return { width: 0, height: 0, getContext: () => ctx, getAttribute: () => '100', parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 100 }) },
    _l: L, addEventListener(t, f, o) { L.push({ t, f, o }); }, removeEventListener(t, f) { const i = L.findIndex(x => x.t === t && x.f === f); if (i >= 0) L.splice(i, 1); } }; }
let winWheel = 0; const _wa = global.addEventListener; global.addEventListener = function (t) { if (t === 'wheel') winWheel++; };
function mount(c) { const v = c.renderVals(); v.panels.forEach(x => x.setCanvas && x.setCanvas(stubCanvas())); v.spinRef(stubCanvas()); c.componentDidMount(); }
// give every panel now shown a canvas (as the runtime does when the markup changes)
function canv(c) { const v = c.renderVals(); v.panels.forEach(x => { if (x.setCanvas && !(c._cv || {})[x.id]) x.setCanvas(stubCanvas()); }); if (v.pgSettings && !(c._cv || {}).overview) v.ovCanvas(stubCanvas()); }
// every explanation object in a rendered tree: { id, found, go }
function infosIn(o, out, seen) { out = out || []; seen = seen || new Set(); if (!o || typeof o !== 'object' || seen.has(o)) return out; seen.add(o);
  if (typeof o.found === 'boolean' && typeof o.id === 'string' && typeof o.go === 'function') out.push(o);
  (Array.isArray(o) ? o : Object.values(o)).forEach(x => infosIn(x, out, seen)); return out; }
// the holes whose text is data (keys, values, JSON, paths) or a line the contract asks for, not running text
// C13: with the explanations off, the only text that may be read: the states the user must not miss, the
// configuration's line of where it goes, the list of tours (and a running tour's own step); and data, which is not text
// (keys and values of the dumps, JSON, code keys, paths).
const C13_TEXT = /^(cTitle|sbMark|metaNoSiText|cfgWhere|tg\.t|t\.|tT|tour|p\.capText|p\.capSpan|tr2\.value|cs\.cls)/;   // cs.cls: a step's plain title (T1: "Reference: median per probe row")   // D-223 V6c: the box plots' caption is mandated (what a mark means, P9)
const DATA_ONLY = /^(cfgJson|stPipe|arrJson|it\.(key|value)|ca\.(key|value)|td\.t|th\.t|cs\.full|it\.libName|ca\.libName|th\.libName|c\.code|o\.code|fixItem\.code|applyWhere|cachePath|metaLib|ovAria|ts\.(where|when|what))/;
const DATA_HOLES = { test: h => C13_TEXT.test(h) || DATA_ONLY.test(h) };
// G2, G3: words that must not be on a working screen (outside a running tour, "synthetic" too); the plain names of
// shared/meta_labels.json for the library's module and version ("Library", "Library version") are the shared table's.
const FORBID = /illustrative|prototype|simulated wait|simulated delay|\blibrary\b|\blibrary's\b/i, FORBID_OUT_OF_TOUR = /synthetic/i, LABEL_OK = new Set(['Library', 'Library version']);
function forbidOk(tag, inTour) { const bad = lastTexts.filter(t => !LABEL_OK.has(t.v) && (FORBID.test(t.v) || (!inTour && FORBID_OUT_OF_TOUR.test(t.v)))); need(bad.length === 0, tag + ': no forbidden word on the screen: ' + bad.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
const LAYERS = ['guided', 'standard', 'expert', 'author'], MODES = ['loaded', 'preparing'], RECS = [0, 1];   // culture_01 (voltage), culture_03 (spike trains)
const WFS = ['infer', 'quick', 'full', 'prepro'], REFS = ['none', 'bank'], PAGES = [null, 'meta', 'state', 'settings', 'comply', 'arrange', 'tours'];
const RUN = /[a-z]{2,}[.!?:] [A-Za-z]|[.!?]$/;
const runText = () => lastTexts.filter(t => !DATA_HOLES.test(t.h) && (t.v.length > 70 || RUN.test(t.v)));
const shownIds = new Set();
function idsOk(vv, tag) { infosIn(vv).forEach(x => { shownIds.add(x.id); need(x.found === true && ALLIDS.indexOf(x.id) >= 0, tag + ': ' + x.id + ' has an id and a text'); need(x.show === undefined || x.show === vv.explainOn, tag + ': the i of ' + x.id + ' only with the explanations on'); }); }

// C14: press every rendered "i"; its explanation must be on the screen: in the sheet's foot, the popover's foot, or the
// card above the status bar
let pressed = 0;
function pressAll(k, tag) { const vv0 = k.renderVals(); if (!vv0.explainOn) return; resolveAll(vv0, tag); const shown = renderedInfos.slice();
  need(shown.length > 0 || k._page() === 'tours' || !!k._zoomP() || !k._rmShown() || !(k._rm().prep || k._rm().an || k._rm().view), tag + ': some i rendered');   // none where no parameter is in view: the tutorials' list, an expanded trace, the right menu as a strip or with every pane collapsed
  shown.forEach(inf => { if (!inf.show) return; const st0 = k.state; inf.go(); const vv = k.renderVals(); resolveAll(vv, tag + ' i ' + inf.id); pressed++;
    const E = k._explain(inf.id, k._layer()), where = vv.showExSheet ? 'sheet' : vv.showExBar ? 'bar' : vv.panels.some(p => p.exOn) ? 'more' : vv.pkExOn ? 'pick' : null;
    need(lastRendered.has('explain-card') && vv.exTitleS.map(g => g.t).join('') === k._segs(E.name).map(g => g.t).join('') && vv.exSections.length > 0 && where !== null
      && (where === 'sheet' ? lastRendered.has('sheet-foot') : where === 'bar' ? lastRendered.has('bar-card') : true), tag + ': the i of ' + inf.id + ' (' + inf.at + ') shows its explanation on the screen (' + where + ')');
    need(inf.at === 'more' ? where === 'more' : inf.at === 'sheet' ? where === 'sheet' : inf.at === 'pick' ? where === 'pick' : where === 'bar', tag + ': ' + inf.id + ' explained where its i is');
    k._noDU = true; k.state = st0; k._noDU = false; }); }
// ---------------------------------------------------------------- helpers of this check
const PRESETS = ['Traces', 'Activity', 'Summaries', 'Everything'];
function settle(k) { canv(k); k._ck.flush(); canv(k); k._ck.flush(); }
// a probe event at an electrode's centre on a canvas whose geometry the frame stored (this._geo[view])
function pev(k, view, e, extra) { const g = k._geo[view], C = k._rec().coords[e]; return Object.assign({ clientX: g.x0 + (C[1] + 0.5) * g.cs, clientY: g.y0 + (C[0] + 0.5) * g.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 300, height: 300 }) }, preventDefault() {} }, extra || {}); }
function runAll(k, list) { (list || ['rates', 'bursts', 'stats', 'hist']).forEach(a => { k._runAn(a); settle(k); }); }
(async () => {
// ---------------------------------------------------------------- (A) every hole in every state
{ const st = markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '); need(!FORBID.test(st) && !FORBID_OUT_OF_TOUR.test(st), 'the markup\'s own text has no forbidden word'); }
need(!/data-tour="(layers|palettes|pause|explain-switch|layer-menu-btn|pal-menu-btn|link-analysis)"/.test(markup), 'V1: the layer switch, Explanations, Pause motion and the palette are no longer in the top bar');
const c = mk(); mount(c); settle(c);
let v = c.renderVals(); resolveAll(v, 'initial');
need(c._layer() === 'guided' && c._kind() === 'raw' && c._recMeta().name === 'culture_01' && !c._explainOn() && c._pal() === 'rose' && c._presetK() === 'Traces' && c._page() === null && !c._preDone() && c._rView() === 'raw' && c._stage() === 'raw',
  'defaults: guided, culture_01 (voltage), explanations off, rose, the preset Traces, nothing run, the raw traces');
need(v.panels.map(p => p.id).join() === 'probe,raster,trace', 'the preset Traces: the probe, the raster panel (its traces) and the trace: ' + v.panels.map(p => p.id).join());
const states = { n: 0 };
function sweep(k, tag, extra) { LAYERS.forEach(L => [false, true].forEach(ex => { k.setState(Object.assign({ layer: L, explain: ex }, extra || {})); canv(k); const vv = k.renderVals(); resolveAll(vv, tag + ' ' + L + (ex ? ' ex' : '')); states.n++;
  idsOk(vv, tag + ' ' + L); forbidOk(tag + ' ' + L, false); if (!ex) { const rt = runText(); need(rt.length === 0, tag + ' ' + L + ': explanations off: no running text: ' + rt.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
  else pressAll(k, tag + ' ' + L); })); k.setState({ layer: 'guided', explain: false, sel: null }); }
const QUICK = !!process.env.QUICK;   // QUICK=1: skip the long sweep of every state (for a first look; the full check runs it)
const RECK = QUICK ? [] : [mk(), mk()]; RECK.forEach((k, ri) => { mount(k); k.setState({ rec: ri }); settle(k); });
for (const [ri, k] of RECK.entries()) {
  const nm = ri ? 'culture_03' : 'culture_01';
  [['nothing run', () => {}], ['preprocessed', () => { if (k._kind() === 'raw') { k._runPre(); settle(k); } }], ['every analysis', () => { runAll(k); }]].forEach(([lab, act]) => { act();
    PAGES.forEach(pg => sweep(k, nm + ' ' + lab + ' page ' + pg, { page: pg }));
    k.setState({ page: null });
    PRESETS.forEach(ps => { k._pickPreset(ps); settle(k); sweep(k, nm + ' ' + lab + ' ' + ps);
      k.renderVals().panels.forEach(p => { k.setState({ more: p.id }); canv(k); const vv = k.renderVals(); resolveAll(vv, nm + ' ' + lab + ' ' + ps + ' more ' + p.id); idsOk(vv, 'more ' + p.id); states.n++; }); k.setState({ more: null }); });
    k._pickPreset('Traces'); settle(k);
    [{ setMenu: true }, { picker: 'raster' }, { rm: { open: false } }, { rm: { prep: false, an: false, view: false } }, { zoom: 'raw' }, { zoom: 'raster' }, { zoom: 'trace' }, { rView: 'raster' }].forEach(o => { sweep(k, nm + ' ' + lab + ' ' + JSON.stringify(o), o); k.setState({ setMenu: false, picker: null, rm: null, zoom: null, rView: null }); settle(k); });
  });
}
// ---------------------------------------------------------------- (B) V1: the settings menu
{ const k = mk(); mount(k); settle(k); let vv = k.renderVals(); resolveAll(vv, 'V1 closed');
  need(markup.indexOf('id="settings-open"') >= 0 && /id="settings-open"[^>]*>[\s\S]{0,700}<span>Settings<\/span>/.test(markup), 'V1: the gear with the label "Settings", id settings-open');
  need(!vv.setOn && !lastRendered.has('settings-menu') && lastRendered.has('settings-open') && lastRendered.has('layer-name') && vv.layerName === 'Guided', 'V1: closed at rest; the current layer\'s name beside the gear');
  // the ONE control at the top bar's right end: after the grow, only the layer's name (text) and the gear
  const bar = markup.slice(markup.indexOf('<header class="wb-top"'), markup.indexOf('</header>')), right = bar.slice(bar.indexOf('wb-grow'));
  need((right.match(/<button/g) || []).length === 1 && (right.match(/<a /g) || []).length === 0, 'V1: one control at the right end of the top bar (the gear); the layer\'s name is text');
  need(!/data-tour="workflow"/.test(bar) && /<a class="wb-btn wb-quiet" data-tour="link-viewer" href="Main\.dc\.html"[^>]*>Viewer<\/a>/.test(bar), 'top bar: no workflow chip; a link "Viewer" back to Main.dc.html in its place');
  const order = ['settings-layer-', 'settings-explain', 'settings-motion', 'settings-palette-'].map(x => markup.indexOf(x === 'settings-explain' || x === 'settings-motion' ? 'id="' + x + '"' : 'id="{{ ' + (x === 'settings-layer-' ? 'sl' : 'sp') + '.id }}"'));
  need(order.every((x, i) => x > 0 && (i === 0 || x > order[i - 1])), 'V1: the menu in the order Layer, Explanations, Motion, Palette');
  let focused = 0; vv.setGear({ focus() { focused++; } });
  k._root = { querySelector: sel => ({ focus() { k._menuFocus = sel; } }) };
  vv.toggleSet(); vv = k.renderVals(); resolveAll(vv, 'V1 open');
  need(vv.setOn && lastRendered.has('settings-menu') && ['guided', 'standard', 'expert', 'author'].every(L => lastRendered.has('settings-layer-' + L)) && ['rose', 'olive', 'forest', 'teal'].every(P => lastRendered.has('settings-palette-' + P)) && lastRendered.has('settings-explain') && lastRendered.has('settings-motion'), 'V1: open, with every item and its id');
  need(vv.setLayers.filter(q => q.on).length === 1 && vv.setPals.filter(q => q.on).length === 1 && k._menuFocus === '#settings-layer-guided', 'V1: one layer and one palette selected; the focus moves into the menu (the layer selected)');
  vv.setLayers[2].pick(); vv = k.renderVals(); need(k._layer() === 'expert' && vv.layerName === 'Expert' && vv.setOn, 'V1: a layer chosen in the menu; the bar\'s text follows');
  vv.setExplain(); vv = k.renderVals(); need(k._explainOn() && vv.setExplainOn, 'V1: Explanations switched on'); vv.setExplain(); vv = k.renderVals(); need(!k._explainOn(), 'V1: and off');
  vv.setMotion(); vv = k.renderVals(); need(k._paused() && !vv.setMotionOn, 'V1: Motion switched off (paused)'); vv.setMotion(); need(!k._paused(), 'V1: and on');
  vv = k.renderVals(); vv.setPals.filter(q => q.id === 'settings-palette-olive')[0].pick(); need(k._pal() === 'olive', 'V1: a palette chosen in the menu');
  // the arrows, Home and End move through the items (V1: every item reachable by keyboard)
  { const items = Array.from({ length: 10 }, (x, i) => ({ i, focus() { global.document.activeElement = this; } })); const root0 = k._root; k._root = { querySelectorAll: () => items, querySelector: root0.querySelector };
    global.document.activeElement = items[0]; const kd = key => k.renderVals().setKey({ key, preventDefault() {} }), at = () => items.indexOf(global.document.activeElement);
    kd('ArrowDown'); const a1 = at(); kd('ArrowDown'); const a2 = at(); kd('End'); const a3 = at(); kd('ArrowDown'); const a4 = at(); kd('ArrowUp'); const a5 = at(); kd('Home'); const a6 = at(); kd('ArrowUp'); const a7 = at();
    need([a1, a2, a3, a4, a5, a6, a7].join() === '1,2,9,0,9,0,9', 'V1: ArrowDown, ArrowUp (wrapping), Home and End move through the menu\'s items: ' + [a1, a2, a3, a4, a5, a6, a7].join());
    need(/id="settings-menu"[^>]*onKeyDown="\{\{ setKey \}\}"/.test(markup), 'V1: the keys are handled on the menu'); k._root = root0; }
  const f0 = focused; k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); vv = k.renderVals(); need(!vv.setOn && focused === f0 + 1, 'V1: Escape closes the menu; the focus returns to the gear');
  vv.toggleSet(); vv = k.renderVals(); vv.closeSet(); vv = k.renderVals(); need(!vv.setOn && focused === f0 + 2, 'V1: a click outside (the backdrop) closes it; the focus returns to the gear');
  vv.toggleSet(); vv = k.renderVals(); vv.toggleSet(); vv = k.renderVals(); need(!vv.setOn && focused === f0 + 3, 'V1: the gear closes it; the focus returns to the gear');
  need(/class="wb-back"[^>]*onClick="\{\{ closeSet \}\}"/.test(markup) && /<button[^>]*id="settings-explain"/.test(markup) && /<button[^>]*id="settings-motion"/.test(markup) && /<button[^>]*id="\{\{ sl\.id \}\}"/.test(markup) && /<button[^>]*id="\{\{ sp\.id \}\}"/.test(markup), 'V1: every item a button (reachable by Tab); the backdrop closes on a click outside'); }
// ---------------------------------------------------------------- (C) V2.3 the right menu; V2.2 the overlays absent before and present after their step
{ const ia = ['id="rmenu"', 'id="rmenu-prep"', 'id="rmenu-analysis"', 'id="rmenu-view"'].map(x => markup.indexOf(x));
  need(ia.every((x, i) => x > 0 && (i === 0 || x > ia[i - 1])), 'V2.3: rmenu with its three sections stacked top to bottom: Preprocessing, Analysis, Visualization');
  need(markup.indexOf('id="rmenu"') > markup.indexOf('data-tour="centre"') && markup.indexOf('data-tour="rail"') < markup.indexOf('data-tour="centre"'), 'V2.3: the left rail before the centre, the right menu after it');
  const k = mk(); mount(k); settle(k); let vv = k.renderVals(); resolveAll(vv, 'C rest');
  ['rmenu', 'rmenu-prep', 'rmenu-analysis', 'rmenu-view', 'prep-run', 'an-icons', 'view-windows', 'view-stage', 'view-overlays'].forEach(t => need(lastRendered.has(t), 'V2.3: ' + t + ' rendered'));
  const P0 = JSON.stringify(vv.panels.map(p => [p.id, p.l, p.t, p.w, p.h]));
  need(vv.rmPrepFlex === '5 1 0px' && vv.rmAnFlex === '3 1 0px' && vv.rmViewFlex === '3 1 0px' && vv.rmPrepMin >= 150 && vv.rmAnMin >= 140 && vv.rmViewMin >= 130 && /\.wb-rms>\.wb-rmb\{[^}]*overflow-y:auto/.test(html) && /\.wb-rmc\{[^}]*overflow:hidden/.test(html), 'V2.3: three panes in view at once, shares 5:3:3, each scrolling on its own');
  { const avail = 760 - 48 - 1 - 40 - 1 - 40 - 6 - 2 * 6; need(150 + 140 + 130 <= avail, 'V2.3: at 1100 x 760 the three open panes\' least heights fit the menu: ' + avail); }
  vv.rmPrepT(); vv = k.renderVals(); resolveAll(vv, 'C prep closed'); need(!lastRendered.has('prep-run') && lastRendered.has('rmenu-prep-head') && lastRendered.has('an-icons') && vv.rmPrepFlex === '0 0 auto' && vv.rmPrepMin === 0, 'V2.3: a pane collapses to its heading and gives its height to the others'); vv.rmPrepT();
  vv = k.renderVals(); vv.rmToggle(); vv = k.renderVals(); resolveAll(vv, 'C strip'); need(lastRendered.has('rmenu-strip') && !lastRendered.has('rmenu-prep') && ['rmenu-strip-prep', 'rmenu-strip-an', 'rmenu-strip-view'].every(t => lastRendered.has(t)) && vv.rmW === 52, 'V2.3: the menu collapses to a strip of icons');
  vv.rmStrip[1].pick(); vv = k.renderVals(); need(vv.rmOpen && vv.rmAnOn && vv.rmW === 280, 'V2.3: an icon of the strip opens the menu at its section');
  need(vv.prepGroups.map(g => g.key).join() === 'raw,det,elec,trace,win' && vv.groups.map(g => g.key).join() === 'src', 'V2.3: every option of the workbench\'s chain in Preprocessing; Settings keeps the source');
  need(vv.anIcons.map(a => a.label).join() === 'Firing rates,Bursts,Statistics,Histograms' && vv.anIcons.every(a => a.dis), 'V2.3: one icon per analysis built; none before the detection');
  // before the detection: no spikes and no bursts, in the legend or in the drawing; the windows exist (the extraction's, off)
  let rp = vv.panels.find(p => p.id === 'raster'); need(rp.ovItems.map(o => o.k).join() === 'windows' && !rp.ovItems[0].on, 'V2.2: before any run the legend has no spike or burst entry (the windows: off)');
  k._sig = {}; k._drawAll(); let D = k._lastD.raster; need(D && D.as === 'raw' && D.peaks === null && (D.dotList || []).length === 0 && !D.bursts && D.stage === 'raw', 'V2.2: before the detection the traces carry no dot');
  need(rp.title === 'Raw traces · 9 of 144 electrodes', 'V2.4, V2.5: the title names the stage and counts the selection: ' + rp.title);
  k.setState({ rView: 'raster' }); settle(k); vv = k.renderVals(); rp = vv.panels.find(p => p.id === 'raster'); k._sig = {}; k._drawAll(); D = k._lastD.raster;
  need(rp.empty === 'No spikes yet · run Detection' && D.nDots === 0 && rp.title === 'Raster · 9 of 144 electrodes', 'V2.2: the raster before the detection: no mark, one line saying what to run');
  k.setState({ rView: null }); settle(k); vv = k.renderVals();
  vv.runGo(); settle(k); vv = k.renderVals(); resolveAll(vv, 'C after run'); rp = vv.panels.find(p => p.id === 'raster');
  need(k._preDone() && rp.ovItems.map(o => o.k).join() === 'spikes,windows' && rp.ovItems[0].on && /^Spikes \d+$/.test(rp.ovItems[0].label), 'V2.2: after the run the spikes are a layer with its entry and switch: ' + rp.ovItems.map(o => o.label).join());
  k._sig = {}; k._drawAll(); D = k._lastD.raster; need(D.peaks && D.dotList.length > 0 && D.dotList.length === +rp.ovItems[0].label.split(' ')[1] || D.dotList.length > 0, 'V2.2: the dots drawn on the traces: ' + D.dotList.length);
  need(JSON.stringify(vv.panels.map(p => [p.id, p.l, p.t, p.w, p.h])) === P0, 'V2.2: the overlay appears without the panel being redrawn elsewhere (same panels, same places)');
  { const E = k._eGet(D.members[0]); need(D.dotList.filter(q => q.row === 0).every(q => E.trains.indexOf(q.s) >= 0 && q.v === E.pv.raw[E.trains.indexOf(q.s)]), 'V2.2: a dot at (t_spike, v(t_spike)) of the stage shown (raw)'); }
  rp.ovItems[0].toggle(); k._sig = {}; k._drawAll(); vv = k.renderVals(); rp = vv.panels.find(p => p.id === 'raster'); need(!rp.ovItems[0].on && k._lastD.raster.peaks === null && rp.ovItems[0].label.indexOf('Spikes') === 0, 'V2.2: the switch hides the layer; its entry stays'); rp.ovItems[0].toggle();
  need(!vv.panels.find(p => p.id === 'raster').ovItems.some(o => o.k === 'bursts'), 'V2.2: no bursts entry before the bursts are run');
  vv = k.renderVals(); need(vv.anIcons.every(a => !a.dis), 'V2.3: the analyses are offered once the detection exists');
  need(!vv.anPHas, 'V2.3: no analysis chosen, no parameters under the icons');
  k.setState({ rView: 'raster' }); settle(k); vv = k.renderVals(); vv.anIcons.find(a => a.k === 'bursts').go(); settle(k); vv = k.renderVals(); resolveAll(vv, 'C bursts'); rp = vv.panels.find(p => p.id === 'raster');
  need(rp.ovItems.map(o => o.k).join() === 'spikes,bursts,windows' && /^Bursts \d+$/.test(rp.ovItems[1].label), 'V2.2: after the bursts are run: their entry: ' + rp.ovItems.map(o => o.label).join());
  k.setState({ layer: 'standard' }); vv = k.renderVals(); resolveAll(vv, 'C an params'); need(vv.anPHas && vv.anPTitle === 'Bursts' && vv.anPItems.length === 5 && lastRendered.has('an-params') && lastRendered.has('ctl-burst_min_spikes'), 'V2.3: the parameters of the analysis chosen open under the icons, in its pane');
  vv.anIcons.find(a => a.k === 'hist').go(); settle(k); vv = k.renderVals(); need(vv.anPTitle === 'Histograms' && vv.anPItems[0].tour === 'ctl-well_smooth', 'V2.3: another icon, its own parameters'); k.setState({ layer: 'guided', anSel: 'bursts' });
  k._sig = {}; k._drawAll(); D = k._lastD.raster; const SL = k._statsLanded(), B = k._core().B, rec = k._rec(), sp = k._span();
  need(D.bandList.length > 0 && D.bandList.every(b => { const iv = SL.data.per[D.members[b.row]].biv; return iv.some(q => q[0] === b.t0 && q[1] === b.t1); }), 'V2.2: every band drawn is a burst [t_start, t_end] of its own row\'s electrode: ' + D.bandList.length);
  need(D.members.every(e => { const tr = (k._eGet(e) || {}).trains || [], t = tr.map(q => q / rec.fs).filter(x => x >= sp.t0 && x < sp.t0 + sp.len), bb = B.bursts(t, k._burstPar()); return JSON.stringify(bb.map(c2 => [t[c2[0]], t[c2[1]]])) === JSON.stringify(SL.data.per[e].biv); }), 'V2.2: the burst intervals are MaxInterval\'s (shared/bursts.md) on the detected spikes, first to last spike');
  need(k._pals().rose.accent3 !== k._pals().rose.ink && k._pals().rose.accent3 !== k._pals().rose.accent2 && rp.ovItems[1].sw === 'var(--accent3)' && rp.ovItems[2].sw === 'var(--accent2)', 'V2.2: bursts in --accent3, never the marks\' colour, and not the windows\' --accent2');
  k.setState({ showWin: true }); settle(k); k._sig = {}; k._drawAll(); D = k._lastD.raster; need(D.winDrawn.length > 0 && D.bandList.length > 0, 'V2.2: windows and bursts together, told apart by hue and legend');
  // a run holds for its values: a changed threshold sets the detection aside
  k.setState({ ed: null }); const before = k._preDone(); k.setState({ mode: 'preparing', layer: 'author', ed: { cfg: { detection: { detect_threshold: 4 } } } }); vv = k.renderVals();
  need(before && !k._preDone() && k._preStale() && vv.runInfo === 'changed since the last run' && !vv.panels.find(p => p.id === 'raster').ovItems.some(o => o.k === 'spikes' || o.k === 'bursts'), 'V2.2: a changed value: the run no longer holds; its overlays are gone until it is run again'); }
// ---------------------------------------------------------------- (D) V2.4 the traces' stage
{ const k = mk(); mount(k); settle(k); let vv = k.renderVals();
  need(k._stages().join() === 'raw' && vv.stageChips.map(q => q.label).join() === 'Raw', 'V2.4: before the run only the raw stage exists');
  k._runPre(); settle(k); vv = k.renderVals(); resolveAll(vv, 'D after run');
  need(k._stages().join() === 'raw,filtered,referenced' && vv.stageChips.map(q => q.label).join() === 'Raw,Filtered,Referenced', 'V2.4: the stages in the order the chain applies them (band-pass, then the reference)');
  k.setState({ more: 'raster' }); vv = k.renderVals(); const so = vv.panels.find(p => p.id === 'raster').opts.find(o => o.tour === 'opt-stage'); need(!!so && so.chips.map(q => q.label).join() === 'Raw,Filtered,Referenced', 'V2.4: the stage control in the trace panel\'s own menu too'); k.setState({ more: null });
  const rec = k._rec(), B = k._core().B, sp = k._span(), fs = rec.fs, s0 = Math.floor(sp.t0 * fs), s1 = Math.min(rec.n_samples, Math.ceil((sp.t0 + sp.len) * fs)), bk = Math.max(1, Math.floor(fs / 1000));
  const same = (a, b) => a.min.length === b.min.length && Array.from(a.min).every((x, i) => x === b.min[i]) && Array.from(a.max).every((x, i) => x === b.max[i]);
  ['raw', 'filtered', 'referenced'].forEach(stg => { vv.stageChips.find(q => q.label.toLowerCase() === stg).pick(); settle(k); vv = k.renderVals(); k._sig = {}; k._drawAll(); const D = k._lastD.raster, rp = vv.panels.find(p => p.id === 'raster');
    need(rp.title.indexOf(k._STAGEN()[stg] + ' traces') === 0 && D.stage === stg, 'V2.4: the title names the stage shown: ' + rp.title);
    const e = D.members[0], E = k._eGet(e), det = E.trains;
    need(D.env[0] === E.envs[stg] && D.peaks[0] === det && D.peakV[0].every((x, i) => x === E.pv[stg][i]), 'V2.4: ' + stg + ': the spikes at the same times, their dots at the voltage of this stage');
    need(stg === 'referenced' ? D.thr !== null : D.thr === null, 'V2.4: the threshold line only on the stage the detection ran on (' + stg + ')');
    // each stage against an independent computation (the workbench's functions): raw = voltageSpan, filtered = processSpan
    // without a reference, referenced = the detection's processed voltage (blockPlan's, checked against SciPy and NumPy)
    if (stg === 'raw') need(same(E.envs.raw, B.envelope(B.voltageSpan(rec, e, s0, s1), s0, s0, s1, bk)), 'V2.4: the raw stage is the unfiltered voltage');
    if (stg === 'filtered') { const pr = B.processSpan(rec, [e], s0, s1, k._bp(), 'none'); need(same(E.envs.filtered, B.envelope(pr.v[0], s0, s0, s1, bk)), 'V2.4: the filtered stage is the band-pass alone (processSpan, no reference)'); } });
  vv.stageChips[1].pick(); vv = k.renderVals(); k.setState({ mode: 'preparing', layer: 'author', ed: { prop: { ref: 'none' } } }); vv = k.renderVals();
  need(!k._preDone() && k._stage() === 'raw', 'V2.4: with other values the stages wait for a new run');
  k._runPre(); settle(k); need(k._stages().join() === 'raw,filtered', 'V2.4: without a reference: raw, filtered'); }
// ---------------------------------------------------------------- (E) V2.5 the picker and the probe window, in step
{ const k = mk({ preset: 'Traces' }); mount(k); settle(k); k._runPre(); settle(k); let vv = k.renderVals(); resolveAll(vv, 'E');
  need(lastRendered.has('pick-traces') && !lastRendered.has('pick-raster'), 'V2.5: the traces carry the picker pick-traces'); k.setState({ rView: 'raster' }); vv = k.renderVals(); resolveAll(vv, 'E raster');
  need(lastRendered.has('pick-raster') && /id="\{\{ p\.pickId \}\}"/.test(markup) && markup.indexOf('data-tour="{{ p.pickId }}"') < markup.indexOf('data-tour="{{ p.moreTour }}"'), 'V2.5: the raster carries pick-raster, beside the three dots');
  vv.panels.find(p => p.id === 'raster').togglePick(); canv(k); vv = k.renderVals(); resolveAll(vv, 'E open'); need(vv.pkOn && lastRendered.has('picker') && lastRendered.has('pick-probe') && lastRendered.has('pick-all') && lastRendered.has('pick-clear') && lastRendered.has('regions-open-pick') && !lastRendered.has('regions-panel'), 'V2.5: the picker opens the probe in a popover');
  vv.pkRef(stubCanvas()); k._sig = {}; k._drawAll(); vv = k.renderVals(); need(!!k._geo.ppick && !!k._geo.probe, 'the picker and the probe window drawn');
  const ids = k._allIds(), C = k._rec().coords, at = (r, c2) => ids.find(e => C[e][0] === r && C[e][1] === c2), count = () => k._chosen().length;
  const title = () => k.renderVals().panels.find(p => p.id === 'raster').title;
  vv.pkAll(); need(k._pickS().mode === 'all' && /144 of 144 electrodes$/.test(title()), 'V2.5: All selects the whole probe; the title counts it: ' + title());
  vv = k.renderVals(); vv.pkClear(); settle(k); need(count() === 0 && /0 of 144 electrodes$/.test(title()) && k.renderVals().panels.find(p => p.id === 'raster').empty === 'No electrode selected', 'V2.5: Clear selects none');
  const G = k._pg('ppick'), click = (e, ex) => { G.down(pev(k, 'ppick', e, ex)); G.up(pev(k, 'ppick', e, ex)); }, drag = (e1, e2, ex) => { G.down(pev(k, 'ppick', e1, ex)); G.move(pev(k, 'ppick', e2, ex)); G.up(pev(k, 'ppick', e2, ex)); };
  click(at(2, 2)); need(k._chosen().join() === String(at(2, 2)), 'V2.5: a click toggles one electrode on'); click(at(2, 2)); need(count() === 0, 'V2.5: and off');
  G.down(pev(k, 'ppick', at(1, 1))); G.move(pev(k, 'ppick', at(3, 4))); need(JSON.stringify(k.state.pdrag) === JSON.stringify({ view: 'ppick', r0: 1, c0: 1, r1: 3, c1: 4 }), 'V2.5: the rectangle is drawn while dragging'); G.up(pev(k, 'ppick', at(3, 4)));
  need(count() === 12 && k._chosen().every(e => C[e][0] >= 1 && C[e][0] <= 3 && C[e][1] >= 1 && C[e][1] <= 4) && /12 of 144 electrodes$/.test(title()) && !k.state.pdrag, 'V2.5: a drag selects the electrodes inside the rectangle: ' + title());
  drag(at(5, 5), at(5, 6), { shiftKey: true }); need(count() === 14, 'V2.5: Shift adds a rectangle');
  drag(at(1, 1), at(1, 4), { altKey: true }); need(count() === 10 && !k._chosen().some(e => C[e][0] === 1), 'V2.5: Alt removes a rectangle');
  drag(at(0, 0), at(0, 1)); need(count() === 2, 'V2.5: a plain drag replaces the selection');
  vv = k.renderVals(); vv.pkRegToggle(); vv = k.renderVals(); resolveAll(vv, 'E picker regions'); const reg = vv.pkRegList;
  need(lastRendered.has('regions-panel') && reg.length === k._part().subs.length && reg[0].label === 'Subregion 1', 'V5.2: the picker\'s regions button opens the subregions\' panel');
  reg[3].pick({}); need(JSON.stringify(k._chosen().slice().sort((a, b) => a - b)) === JSON.stringify(k._part().subs[3].members.slice().sort((a, b) => a - b)), 'V5.2: a click on a subregion there selects it');
  k.setState({ regOpen: null });
  // keyboard: arrows move over the electrodes, Space toggles
  k.setState({ pf: at(4, 4) }); G.key({ key: 'ArrowRight', preventDefault() {} }); need(k.state.pf === at(4, 5), 'V2.5: an arrow moves over the electrodes'); G.key({ key: 'ArrowDown', preventDefault() {} }); need(k.state.pf === at(5, 5), 'V2.5: down');
  const had = k._chosen().indexOf(at(5, 5)) >= 0; G.key({ key: ' ', preventDefault() {} }); need((k._chosen().indexOf(at(5, 5)) >= 0) !== had, 'V2.5: Space toggles the electrode');
  // the probe window: the same gestures, the same selection, both drawn alike
  const W = k._pg('probe'); W.down(pev(k, 'probe', at(7, 7))); W.move(pev(k, 'probe', at(8, 9))); W.up(pev(k, 'probe', at(8, 9)));
  need(count() === 6 && k._chosen().every(e => C[e][0] >= 7 && C[e][1] >= 7), 'V2.5: a drag on the probe window sets the page\'s selection');
  k._sig = {}; k._drawAll(); const cw = k._lastD.probe.cells.filter(q => q.chosen).map(q => q.e).join(), cp = k._lastD.ppick.cells.filter(q => q.chosen).map(q => q.e).join();
  need(cw === cp && cw === k._chosen().join() && /6 of 144 electrodes$/.test(title()) && k.renderVals().pkCount === '6 of 144 electrodes', 'V2.5: the picker and the window stay in step (one selection)');
  W.down(pev(k, 'probe', at(0, 11))); W.up(pev(k, 'probe', at(0, 11))); need(count() === 7, 'V2.5: a click on the window toggles, as in the picker');
  k.setState({ probeTool: 'exclude' }); W.down(pev(k, 'probe', at(0, 11))); W.up(pev(k, 'probe', at(0, 11))); need(k._hand().indexOf(at(0, 11)) >= 0 && count() === 7, 'the window\'s tool "Excludes": a click excludes (the workbench\'s)'); k.setState({ probeTool: 'choose', hand: [] });
  k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); need(!k.state.picker, 'Escape closes the picker');
  settle(k); k._sig = {}; k._drawAll(); need(k._lastD.raster.members.join() === k._chosen().join(), 'V2.5: the raster shows exactly the selection');
  k.setState({ rView: 'raw' }); settle(k); k._sig = {}; k._drawAll(); need(k._lastD.raster.members.join() === k._chosen().join() && k._lastD.raster.mode === 'line', 'V2.5: the traces too (lines, at most 64)');
  k._pickAll(); settle(k); k._sig = {}; k._drawAll(); const D = k._lastD.raster; need(D.members.length === 144 && D.mode === 'map' && D.mapRows.length === 144 && !(D.dotList || []).length && /^−\d/.test(D.mapScale.lo), 'R6 in the panel: more than 64 electrodes are a map, with its scale'); }
// ---------------------------------------------------------------- (F) D-236 V5.1, V5.2: coloured dots, the concealed regions panel
{ const RC = JSON.parse(fs.readFileSync(__dirname + '/region_colors.json', 'utf8')), PD = fs.readFileSync(__dirname + '/proc_draw.js', 'utf8');
  need(!/SHAPES|regionMark|triangle|diamond|hexagon|star'|invtriangle/.test(PD) && !/_shapeSvg|_regLegend|SHAPES/.test(code) && !/data-tour="reg-legend"/.test(markup), 'V5.1: no marker shape is left anywhere (drawing, logic, legends)');
  // the nine colours per palette: one table, measured (OKLab distance x 100, normal and Machado protan and deutan)
  ['forest', 'teal', 'rose', 'olive'].forEach(pk => { const q = RC.palettes[pk]; need(q && q.colors.length === 9 && new Set(q.colors).size === 9 && q.colors.every(c => /^#[0-9A-F]{6}$/.test(c)), pk + ': nine distinct colours');
    need(q.minAdjacent >= 15 && q.minAdjacentCvd >= 13 && Math.min(...q.chroma) >= 0.1, pk + ': neighbours in the list apart (normal ' + q.minAdjacent + ', with colour-vision deficiency ' + q.minAdjacentCvd + '); chroma at least 0.10'); });
  const k = mk({ preset: 'Everything' }); mount(k); k.setState({ rec: 1 }); settle(k); k._sig = {}; k._drawAll(); const M = k._lastD.probe.marks, part = k._part(), RG = k._regOf();
  ['rose', 'forest'].forEach(pk => { k.setState({ pal: pk }); k._sig = {}; k._drawAll(); const M2 = k._lastD.probe.marks, cols = RC.palettes[pk].colors;
    need(M2.length === 144 && M2.every(m => m.kind === 'dot' && (RG[m.e] === undefined ? m.reg === -1 && m.col === k._pals()[pk].muted : m.col === cols[RG[m.e]] && m.r > 1.9)), pk + ': every electrode of subregion j a dot in colour j; the others the plain neutral dot'); });
  k.setState({ pal: 'rose' });
  need(k._lastD.probe.cells.filter(q => q.status !== 'ok').every(q => M.find(m => m.e === q.e)) && part.subs.length === 9, 'V5.1: the excluded and thresholded electrodes keep their outline (G9) and their dot');
  // the hover and focus text
  let vv = k.renderVals(); const G = k._pg('probe'), C = k._rec().coords, e0 = part.subs[2].members[0]; G.move(pev(k, 'probe', e0)); vv = k.renderVals(); resolveAll(vv, 'F hover');
  let pp = vv.panels.find(p => p.id === 'probe'); need(pp.hasHover && pp.hoverText === 'electrode ' + e0 + ' · subregion 3', 'V5.1: the hover text names the electrode and its subregion: ' + pp.hoverText);
  G.leave(); k.setState({ pf: e0 }); G.key({ key: 'ArrowRight', preventDefault() {} }); vv = k.renderVals(); pp = vv.panels.find(p => p.id === 'probe'); const e1 = k.state.pf;
  need(pp.hasHover && pp.hoverText === k._elecText(e1) && /^electrode \d+ · (subregion \d|no subregion)$/.test(pp.hoverText), 'V5.1: the focus text too: ' + pp.hoverText); G.blur(); need(!k.renderVals().panels.find(p => p.id === 'probe').hasHover, 'the focus text goes with the focus');
  // V5.2: the regions panel
  vv = k.renderVals(); resolveAll(vv, 'F closed'); pp = vv.panels.find(p => p.id === 'probe');
  need(pp.hasRegBtn && lastRendered.has('regions-open') && !lastRendered.has('regions-panel') && /id="regions-open"[^>]*aria-label="Regions" title="Regions"/.test(markup) && /<circle/.test(markup.slice(markup.indexOf('id="regions-open"'), markup.indexOf('id="regions-open"') + 900)), 'V5.2: an always-present button "Regions" with its own icon (overlapping dots); the list concealed');
  pp.regToggle(); vv = k.renderVals(); resolveAll(vv, 'F open'); pp = vv.panels.find(p => p.id === 'probe');
  need(lastRendered.has('regions-panel') && pp.regList.map(q => q.label + ' - ' + q.count).join() === part.subs.map((q, j) => 'Subregion ' + (j + 1) + ' - ' + q.members.length + (q.members.length === 1 ? ' electrode' : ' electrodes')).join() && pp.regHasNone && /^\d+ in no subregion$/.test(pp.regNone) && pp.regList.every((q, j) => q.col === RC.palettes.rose.colors[j]), 'V5.2: the subregions with their dots, numbers and counts, then those in none');
  pp.regList[4].pick({}); need(k._chosen().join() === k._allIds().filter(e => part.subs[4].members.indexOf(e) >= 0).join(), 'V5.2: a click selects the subregion');
  k.renderVals().panels.find(p => p.id === 'probe').regList[6].pick({ shiftKey: true }); need(k._chosen().length === part.subs[4].members.length + part.subs[6].members.length, 'V5.2: Shift adds');
  k.renderVals().panels.find(p => p.id === 'probe').regList[4].pick({ altKey: true }); need(k._chosen().join() === k._allIds().filter(e => part.subs[6].members.indexOf(e) >= 0).join(), 'V5.2: Alt removes');
  k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); need(!k.state.regOpen, 'V5.2: Escape closes it');
  k.renderVals().panels.find(p => p.id === 'probe').regToggle(); need(k.state.regOpen === 'probe', 'open again'); k.renderVals().panels.find(p => p.id === 'probe').regToggle(); need(!k.state.regOpen, 'V5.2: the button closes it');
  k.renderVals().panels.find(p => p.id === 'probe').regToggle(); const keep = { getAttribute: a => a === 'data-reg-keep' ? '1' : null, parentNode: null }; k._regOutside({ target: { getAttribute: () => null, parentNode: keep } }); need(k.state.regOpen === 'probe', 'a click inside the panel keeps it open');
  k._regOutside({ target: { getAttribute: () => null, parentNode: { getAttribute: () => null, parentNode: null } } }); need(!k.state.regOpen, 'V5.2: a click outside closes it');
  need(/id="regions-panel"/.test(markup) && markup.split('id="regions-panel"').length - 1 === 3, 'V5.2: one regions panel at each of its three places (probe window, picker, expanded probe), one shown at a time');
  // the counts line only on one line
  [400, 250, 160].forEach(w => need((k._legendRows(w) === 1) === (k._natural('probe', w) - (w - 2 * k._GEO().pad - 2) - k._GEO().hdrH - 1 - 2 * k._GEO().pad - 2 === k._GEO().legendH), 'V5.2: the counts line under the probe only when it fits one line (' + w + ' px)')); }
// ---------------------------------------------------------------- (F2) D-236 V5.3: the expanded view; V5.4: the time navigator
{ const k = mk(); mount(k); settle(k); k._runPre(); settle(k); k.setState({ zoom: 'raw' }); settle(k); let vv = k.renderVals(); resolveAll(vv, 'F2 zoom');
  const Z0 = markup.slice(markup.indexOf('data-tour="zoom"'), markup.indexOf('data-tour="timenav"'));
  need(!/class="wb-probe"/.test(Z0) && /class="wb-zwide"[^>]*>\s*<div class="wb-zs" data-tour="stack"/.test(Z0) && /\.wb-zwide\{position:relative;width:100%/.test(html) && !k._rmShown() && k._centreBox(1440, 900).w === 1440 - 52 - 52, 'V5.3: the panel as wide as the view: no probe column; the right menu stands as its strip while expanded');
  need(lastRendered.has('zpick') && !lastRendered.has('zprobe') && !vv.zv.zpOn, 'V5.3: the probe concealed, behind the probe icon');
  vv.zv.zpToggle(); vv = k.renderVals(); resolveAll(vv, 'F2 probe'); need(lastRendered.has('zprobe') && lastRendered.has('regions-open-zoom') && lastRendered.has('probe-ops'), 'V5.3: the probe over the panel, with All, Clear and its regions button');
  canv(k); const zc = stubCanvas(); vv.zv.probeRef(zc); k._sig = {}; k._drawAll(); need(!!k._geo.zprobe, 'the expanded probe drawn');
  const G = k._pg('zprobe'), ids = k._allIds(), C = k._rec().coords, at = (r, c2) => ids.find(e => C[e][0] === r && C[e][1] === c2);
  G.down(pev(k, 'zprobe', at(2, 2))); G.move(pev(k, 'zprobe', at(3, 4))); G.up(pev(k, 'zprobe', at(3, 4))); need(k._chosen().length === 6, 'V5.3: a rectangle on the expanded probe'); G.down(pev(k, 'zprobe', at(5, 5), { shiftKey: true })); G.move(pev(k, 'zprobe', at(5, 6), { shiftKey: true })); G.up(pev(k, 'zprobe', at(5, 6), { shiftKey: true })); need(k._chosen().length === 8, 'V5.3: Shift adds');
  vv = k.renderVals(); vv.zv.regToggle(); vv = k.renderVals(); resolveAll(vv, 'F2 regions'); need(lastRendered.has('regions-panel') && vv.zv.regList.length === 9, 'V5.3: the subregions\' panel inside the expanded probe'); vv.zv.regList[1].pick({}); need(k._chosen().length === k._part().subs[1].members.length, 'V5.3: a subregion chosen there');
  k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); need(!k.state.regOpen && k.state.zpick, 'Escape: the regions first'); k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); need(!k.state.zpick && k._zoomP(), 'then the probe; the view stays expanded');
  // V5.4: the navigator. A fake strip 600 px wide for the whole recording: x = t / T * 600
  need(!/data-tour="tzoom-z"/.test(markup) && ['timenav', 'timenav-window', 'timenav-start', 'timenav-end'].every(t => lastRendered.has(t)) && ['id="timenav"', 'id="timenav-window"', 'id="timenav-start"', 'id="timenav-end"'].every(x => markup.indexOf(x) > 0), 'V5.4: the navigator in place of the old row, with its ids');
  const T = k._rec().T_rec, sp = k._span(), W = 600, X = t => t / T * W, strip = { getBoundingClientRect: () => ({ left: 0, top: 0, width: W, height: 58 }) }; k._tnEl = strip;
  const H = k._tnH(), ev = (t, o) => Object.assign({ clientX: X(t), currentTarget: strip, preventDefault() {} }, o || {});
  const same = (tag) => { const v2 = k.renderVals().zv.tn, w = k._tw(); need(Math.abs(v2.winL - Math.round(w.a / T * 100000) / 1000) < 1e-9 && Math.abs(v2.winW - Math.max(0.2, Math.round(w.l / T * 100000) / 1000)) < 1e-9 && v2.startText === (Math.round(w.a * 1000) / 1000).toFixed(3) + ' s' && v2.endText === (Math.round((w.a + w.l) * 1000) / 1000).toFixed(3) + ' s' && v2.vnow === Math.round(w.a * 1000) / 1000 && Math.abs(w.a - k._ztime().ta) < 1e-12 && Math.abs(w.l - k._ztime().tl) < 1e-12, 'V5.4 ' + tag + ': the window IS the range shown (' + v2.startText + ' to ' + v2.endText + ')'); return w; };
  let w = same('at rest'); need(w.a === sp.t0 && w.l === sp.len, 'at rest: the whole span');
  k._tnApply(16, 1); H.down(ev(12)); H.move(ev(14)); H.up(ev(14)); w = same('a new window drawn'); need(Math.abs(w.a - 12) < 1e-9 && Math.abs(w.l - 2) < 1e-9, 'V5.4: drawing on the empty strip draws a new window: ' + w.a.toFixed(3) + ' + ' + w.l.toFixed(3));
  const a0 = w.a, l0 = w.l; H.down(ev(a0 + l0 / 2)); H.move(ev(a0 + l0 / 2 + 3)); H.up(ev(a0 + l0 / 2 + 3)); w = same('after a drag'); need(Math.abs(w.a - (a0 + 3)) < 1e-6 && Math.abs(w.l - l0) < 1e-9, 'V5.4: a drag moves it, its length kept');
  H.down(ev(w.a + w.l)); H.move(ev(w.a + w.l + 1)); H.up(ev(w.a + w.l + 1)); const w2 = same('after an edge drag'); need(Math.abs(w2.a - w.a) < 1e-9 && Math.abs(w2.l - (l0 + 1)) < 1e-6, 'V5.4: the right edge resizes it');
  H.down(ev(w2.a)); H.move(ev(w2.a - 0.5)); H.up(ev(w2.a - 0.5)); const w3 = same('after a left-edge drag'); need(Math.abs(w3.a - (w2.a - 0.5)) < 1e-6 && Math.abs(w3.a + w3.l - (w2.a + w2.l)) < 1e-6, 'V5.4: the left edge resizes it, the right end staying');
  H.down(ev(w3.a + w3.l / 2)); H.move(ev(w3.a + w3.l / 2 + 30)); H.up(ev(w3.a + w3.l / 2 + 30)); const w4 = same('dragged past the span'); need(Math.abs(w4.a + w4.l - (sp.t0 + sp.len)) < 1e-9 && /^Inside the preview span/.test(k.state.tnMsg), 'V5.4: the limit stated when hit: ' + k.state.tnMsg);
  k._tnType('start', '12.5 s'); let w5 = same('a typed start'); need(Math.abs(w5.a - 12.5) < 1e-9 && Math.abs(w5.a + w5.l - (w4.a + w4.l)) < 1e-9 && !k.state.tnMsg, 'V5.4: a typed start, the end kept');
  k._tnType('end', '13000 ms'); w5 = same('a typed end in ms'); need(Math.abs(w5.a + w5.l - 13) < 1e-9, 'V5.4: a typed end in milliseconds');
  k._tnType('end', '12.501'); w5 = same('too short'); need(Math.abs(w5.l - 0.005) < 1e-9 && k.state.tnMsg === 'At least 5 ms', 'V5.4: the shortest window is 5 ms, said when hit: ' + k.state.tnMsg);
  k._tnType('start', 'abc'); need(k.state.tnMsg === 'Type a time in s or ms, as 12.5 s', 'V5.4: a typed end that is not a time is refused, in words');
  k._tnApply(12, 2); const ww = k._tw(); H.wheel(ev(12.5, { deltaY: -100, deltaMode: 0 })); const w6 = same('after a wheel step'); need(Math.abs(w6.l - ww.l / 1.25) < 1e-9 && Math.abs((12.5 - w6.a) / w6.l - (12.5 - ww.a) / ww.l) < 1e-9, 'V5.4: the wheel zooms about the pointer (the pointer\'s place in the window kept)');
  const kk = key => H.key(Object.assign({ key: key.replace('S+', ''), shiftKey: key.indexOf('S+') === 0, preventDefault() {} }));
  const b0 = k._tw(); kk('ArrowRight'); let w7 = same('ArrowRight'); need(Math.abs(w7.a - (b0.a + 0.1 * b0.l)) < 1e-9 && Math.abs(w7.l - b0.l) < 1e-9, 'V5.4: an arrow moves it by a tenth of its length');
  kk('S+ArrowRight'); const w8 = same('Shift+ArrowRight'); need(Math.abs(w8.a - w7.a) < 1e-9 && Math.abs(w8.l - 1.1 * w7.l) < 1e-9, 'V5.4: Shift and an arrow resize it');
  kk('Home'); let w9 = same('Home'); need(Math.abs(w9.a - sp.t0) < 1e-9, 'V5.4: Home: the span\'s start'); kk('End'); w9 = same('End'); need(Math.abs(w9.a + w9.l - sp.t0 - sp.len) < 1e-9, 'V5.4: End: the span\'s end');
  H.dbl(); const w10 = same('after a double click'); need(w10.fit, 'V5.4: a double click fits the span');
  vv = k.renderVals(); need(vv.zv.tn.vmin === sp.t0 && vv.zv.tn.vmax === sp.t0 + sp.len && /from \d+\.\d{3} s to/.test(vv.zv.tn.aria) && /role="slider"[^>]*aria-valuemin="\{\{ zv\.tn\.vmin \}\}"[^>]*aria-valuetext/.test(markup) && /id="timenav-window"[^>]*tabindex="0"/.test(markup), 'V5.4: a focusable range with its ARIA values in seconds');
  // the strip's drawing: the whole recording, the activity profile already computed (the overview), the windows and, once detected, the bursts
  const tc = stubCanvas(); vv.zv.tn.canvas(tc); k._sig = {}; k._drawAll(); let TD = k._lastD.ztnav; const P = k._core().P, cfg = k._cfg(), K0 = P.nBins(T, cfg.w_size_s);
  need(TD && TD.T === T && TD.profile === k._R.overview.data.vals.length && TD.drawnWins === P.windowsOf(K0, k._W()).length && TD.drawnBursts === 0 && TD.span[0] === sp.t0, 'V5.4: the strip: the whole recording, its activity profile (the overview), the extraction\'s windows; no bursts before they are detected');
  k.setState({ zoom: null }); settle(k); k._runAn('bursts'); settle(k); k.setState({ zoom: 'raw' }); settle(k); k.renderVals().zv.tn.canvas(stubCanvas()); k._sig = {}; k._drawAll(); TD = k._lastD.ztnav; const SL = k._statsLanded(), nb = k._shown().reduce((t, e) => t + ((SL.data.per[e] || {}).biv || []).length, 0);
  need(nb > 0 && TD.drawnBursts === nb, 'V5.4: once detected, the bursts of the electrodes shown marked on the strip: ' + nb);
  k.setState({ tnHover: { t: 15, zone: 'new' } }); vv = k.renderVals(); need(vv.zv.tn.hoverOn && vv.zv.tn.hoverText === '15.000 s', 'V5.4: the hover state: the pointer\'s time');
  need(/\.wb-tnh\{/.test(html) && /prefers-reduced-motion:reduce\)\{\.wb-tnw/.test(html) && /@media \(prefers-reduced-motion:reduce\)\{\.wb-tnw,\.wb-tnh\{transition:none!important\}/.test(html), 'V5.4: handles drawn; no animated easing');
  // V5.5: the main page's panel has no span control of its own: the compact form is not placed there
  need(!/data-tour="timenav"/.test(markup.slice(markup.indexOf('PANELS_M'), markup.indexOf('data-tour="zoom"'))), 'V5.5: the main page left as it is'); }
// ---------------------------------------------------------------- (F3) the gate of D-236: the regions panel beside the probe, the highlight, the expanded probe whole
{ const k = mk(); mount(k); k.setState({ rec: 1 }); settle(k); const GG = k._GEO(), inter = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  [[1440, 900], [1280, 800], [1100, 760]].forEach(([W, H]) => { k._cmeas = null; const CBx = k._centreBox(W, H); k._cmeas = { w: CBx.w, h: CBx.h };
    PRESETS.concat(['side-main']).forEach(ps => { if (ps === 'side-main') k._assign && k.setState({ preset: 'mine', mine: { arrangement: 'side-main', slots: { s1: 'raster', s2: 'probe' } }, arr: 'side-main', slots: { s1: 'trace', s2: 'probe' } }); else k._pickPreset(ps);
      k.setState({ regOpen: 'probe' }); const vv = k.renderVals(); const pr = vv.panels.find(p => p.id === 'probe'); if (!pr) { k.setState({ regOpen: null }); return; }
      const R = vv.regMain, RH = Math.min(R.maxH, 28 + 32 * R.list.length + 22 + 10), CB2 = k._cbox();
      need(R.on && !inter({ x: R.x, y: R.y, w: R.w, h: RH }, { x: pr.l, y: pr.t, w: pr.w, h: pr.h }) && R.x >= 0 && R.x + R.w <= CB2.w + 1e-6, 'gate 1 ' + ps + ' at ' + W + ': the regions panel beside the probe (' + R.side + '), never over its drawing');
      if (ps === 'side-main') need(R.side === 'left', 'gate 1: the probe the rightmost window: the panel opens to its left');
      k.setState({ regOpen: null }); }); });
  k._cmeas = null; k._pickPreset('Traces'); k.setState({ regOpen: 'probe' }); settle(k); k._sig = {}; k._drawAll(); let vv = k.renderVals(), RL = vv.regMain.list;
  RL[2].hi(); k._sig = {}; k._drawAll(); let M = k._lastD.probe.marks, part = k._part(), inS = e => part.subs[2].members.indexOf(e) >= 0;
  need(k.state.regHi === 2 && M.every(m => inS(m.e) ? m.ring && !m.dim : m.dim && !m.ring), 'gate 1: hovering a row rings that subregion\'s electrodes and dims the others');
  RL[2].lo(); k._sig = {}; k._drawAll(); M = k._lastD.probe.marks; need(k.state.regHi === null && M.every(m => !m.ring && !m.dim), 'gate 1: leaving the row restores the drawing');
  need(/onPointerEnter="\{\{ rg\.hi \}\}" onPointerLeave="\{\{ rg\.lo \}\}" onFocus="\{\{ rg\.hi \}\}" onBlur="\{\{ rg\.lo \}\}"/.test(markup) && markup.split('onFocus="{{ rg.hi }}"').length - 1 === 3, 'gate 1: hover and focus on every row, at the three places');
  // the expanded view: the probe panel whole and unscrolled; the regions list its own panel to its left
  k.setState({ rec: 0 }); settle(k); k._runPre(); settle(k);
  [[1440, 900], [1280, 800], [1100, 760]].forEach(([W, H]) => { k._cmeas = null; k.setState({ zoom: 'raw', zpick: true, regOpen: 'zoom' }); const CBx = k._centreBox(W, H); k._cmeas = { w: CBx.w, h: CBx.h };
    const v2 = k.renderVals(), g = k._probeGeo(), ZH = k._ZH(), Wz = k._cbox().w - 24, zp = { x: Wz - 8 - v2.zv.zpW, y: 8, w: v2.zv.zpW, h: v2.zv.zpHeight }, rg = { x: Wz - v2.zv.regRight - 250, y: 8, w: 250, h: Math.min(v2.zv.regMaxH, 28 + 32 * 9 + 22 + 10) };
    const draw = { x: zp.x + 13 + 4, y: zp.y + 6 + 38 + 17 + 4, w: g.w, h: g.h };
    need(zp.h <= ZH - 16 && draw.y + draw.h <= zp.y + zp.h && draw.x + draw.w <= zp.x + zp.w, 'gate 2 at ' + W + ': the probe panel (' + zp.h + ' px) stands whole in the view (' + ZH + ' px), its drawing inside it, unscrolled');
    need(!inter(rg, zp) && rg.x >= 0, 'gate 2 at ' + W + ': the regions list its own panel, left of the probe panel'); });
  need(!/wb-rpk/.test(markup.slice(markup.indexOf('data-tour="zoom"'))) && /\.wb-zp\{[^}]*overflow:visible/.test(html), 'gate 2: the probe panel holds no list; it does not scroll');
  k._cmeas = null; vv = k.renderVals(); vv.zv.regList[4].hi(); k.renderVals().zv.probeRef(stubCanvas()); k._sig = {}; k._drawAll(); M = k._lastD.zprobe.marks;
  need(M.some(m => m.ring) && M.filter(m => m.ring).every(m => part.subs[4].members.indexOf(m.e) >= 0 || k._part().subs[4].members.indexOf(m.e) >= 0), 'gate 2: the highlight on the expanded probe too');
  // gate 3: the profile a monotone cubic through the same points: no segment leaves the range of its two points
  k.renderVals().zv.tn.canvas(stubCanvas()); k._sig = {}; k._drawAll(); const TD = k._lastD.ztnav;
  { const xs = [0, 1, 2, 3, 4, 5, 6], ys = [10, 10, 2, 9, 9, 30, 0], ms = k._drawLib().geo.monoSlopes(xs, ys); let bad = 0;
    for (let i = 0; i < 6; i++) { const hh = 1, p0 = ys[i], p3 = ys[i + 1], c1 = p0 + ms[i] * hh / 3, c2 = p3 - ms[i + 1] * hh / 3; for (let u = 0; u <= 1.0001; u += 0.02) { const y = Math.pow(1 - u, 3) * p0 + 3 * Math.pow(1 - u, 2) * u * c1 + 3 * (1 - u) * u * u * c2 + u * u * u * p3; if (y < Math.min(p0, p3) - 1e-9 || y > Math.max(p0, p3) + 1e-9) bad++; } }
    need(bad === 0 && TD.profile === k._R.overview.data.vals.length, 'gate 3: the profile\'s curve is monotone between its points (no overshoot, never below zero), through the same per-second points'); }
  need(/\.wb-tnw:hover \.wb-tnh,\.wb-tnw:focus-visible \.wb-tnh,\.wb-tnw\.on \.wb-tnh\{width:8px/.test(html) && /\.wb-tnh\{[^}]*cursor:ew-resize/.test(html), 'gate 3: the handles widen on hover and focus, with the resize cursor'); }
// ---------------------------------------------------------------- (F4) D-238 V8.1: every statistics graph has its axes
{ const k = mk({ preset: 'Summaries' }); mount(k); k.setState({ rec: 1 }); settle(k); runAll(k); k.setState({ wellSmooth: null }); settle(k); k._sig = {}; k._drawAll();
  const ok3 = a => a && a.label && a.ticks && a.ticks.filter(t => t !== '').length >= 3;
  let W = k._lastD.well; need(W && W.axes && ok3(W.axes.find(a => a.axis === 'y')) && /per bin/.test(W.axes.find(a => a.axis === 'y').label) && ok3(W.axes.find(a => a.axis === 'x')) && /\[/.test(W.axes.find(a => a.axis === 'x').label), 'V8.1: the whole-well histogram: a y axis (electrodes per bin) with three ticks or more, the x axis the statistic with its unit and three ticks');
  k.setState({ wellSmooth: 1 }); settle(k); k._sig = {}; k._drawAll(); W = k._lastD.well; need(W.kde && ok3(W.axes.find(a => a.axis === 'y')), 'V8.1: the density drawn at the histogram\'s scale keeps its y axis');
  const T3 = k._lastD.well.axes.find(a => a.axis === 'y').ticks.map(Number); need(T3[0] === 0 && T3.every((t, i) => !i || t > T3[i - 1]), 'V8.1: the ticks start at 0 and rise');
  const S = k._lastD.stats; need(S && S.axes.length === S.boxes.length && S.axes.every((a, i) => S.boxes[i].vlo === null || S.boxes[i].vlo === S.boxes[i].vhi || ok3(a) || (a.narrow && a.ticks.length === 2)) && S.axes.some(ok3), 'V8.1: the box plots: each statistic\'s value axis with three tick labels, its quantity and unit its name');
  const vv = k.renderVals(), mp = vv.panels.find(p => p.id === 'map'); need(mp && mp.hasScale && mp.scaleLo && mp.scaleMid && mp.scaleHi && /\[|rate|count/i.test(mp.scaleName) && /\{\{ p\.scaleMid \}\}/.test(markup), 'V8.1: the map\'s scale: three tick labels (low, middle, high) and the quantity with its unit');
  k._pickPreset('Everything'); settle(k); k._sig = {}; k._drawAll(); const BV = Object.values(k._lastD).filter(d => d && (d.as === 'counts' || d.as === 'ifr' || d.yName));
  BV.forEach(D => need(ok3(D.axes.find(a => a.axis === 'y')), 'V8.1: ' + (D.as || D.yName) + ': the y axis with three tick labels')); }
// ---------------------------------------------------------------- (F5) D-238 V8.2: the route and the Run panel
{ const k = mk(); mount(k); settle(k); let raw = -1, trn = -1; k._recs().forEach((r, i) => { k.setState({ rec: i }); if (k._kind() === 'raw' && raw < 0) raw = i; if (k._kind() !== 'raw' && trn < 0) trn = i; });
  k.setState({ rec: raw }); settle(k);
  need(/id="route-open"/.test(markup) && /id="route-open-an"/.test(markup) && /id="run-panel"/.test(markup) && markup.indexOf('id="route-open"') < markup.indexOf('id="rmenu-analysis"') && markup.indexOf('id="route-open-an"') > markup.indexOf('id="rmenu-analysis"'), 'V8.2: a "Run on ..." control in each card\'s head, one Run panel');
  let vv = k.renderVals(); need(vv.rp.routeLabel === 'Run on this computer' && !vv.rp.runOpen, 'V8.2: the control names the current route');
  vv.rp.routeOpen(); vv = k.renderVals(); resolveAll(vv, 'F5 run'); need(vv.rp.runOpen && lastRendered.has('run-panel') && lastRendered.has('run-steps') && lastRendered.has('run-params') && lastRendered.has('run-local'), 'V8.2: the Run panel opens with its route, steps, parameters and what will be run');
  need(vv.rp.runSteps.map(q => q.label).join('|') === 'Filtering|Referencing|Detection|Subregions and windows|Firing rates|Bursts|Statistics|Histograms', 'V8.2: the steps in the chain\'s order (the frame\'s chain: band-pass, then reference)');
  need(vv.rp.runSteps.every(q => q.on) && vv.rp.routeChips.length === 2 && vv.rp.routeChips.every(c => c.diff.length > 20), 'V8.2: by default every step not yet done is checked; each route says in one line what differs');
  k.setState({ runSteps: [] }); vv = k.renderVals(); vv.rp.runSteps.find(q => q.k === 'bursts').go(); need(JSON.stringify(k._runChecked()) === JSON.stringify(['filt', 'ref', 'det', 'win', 'bursts']), 'V8.2: a step checks what it needs: bursts -> ' + k._runChecked().join());
  vv = k.renderVals(); need(/needs subregions and windows \(checked with it\)/.test(vv.rp.runSteps.find(q => q.k === 'bursts').needs), 'V8.2: and says so');
  vv.rp.runSteps.find(q => q.k === 'det').go(); need(JSON.stringify(k._runChecked()) === JSON.stringify(['filt', 'ref']), 'V8.2: unchecking a step unchecks what needs it');
  k.setState({ runSteps: null }); vv = k.renderVals(); const PG = vv.rp.runParams; need(PG.length === 8 && PG.find(g => g.step === 'Detection').rows.some(r => /threshold/i.test(r.name) && /\d/.test(r.value)) && PG.find(g => g.step === 'Bursts').rows.length === 5 && PG.find(g => g.step === 'Bursts').rows.every(r => r.value !== ''), 'V8.2: the parameters of the checked steps, read from the cards, with their values and units');
  k.setState({ bpar: Object.assign({}, k._burstPar(), { a: 0.37 }) }); vv = k.renderVals(); need(vv.rp.runParams.find(g => g.step === 'Bursts').rows.some(r => /^0\.37/.test(r.value)), 'V8.2: a value edited in the card is the value summarised');
  // locally: Run, as today
  vv.rp.runGo2(); settle(k); vv = k.renderVals(); need(k._preDone() && ['rates', 'bursts', 'stats', 'hist'].every(a => k._anDone(a)), 'V8.2: on this computer the Run performs the checked steps and the overlays follow');
  // on the HPC: nothing runs; the job as text; the results loaded back
  const k2 = mk(); mount(k2); k2.setState({ rec: raw }); settle(k2); let v2 = k2.renderVals(); v2.rp.routeOpen(); v2 = k2.renderVals(); v2.rp.routeChips.find(c => c.k === 'hpc').pick(); v2 = k2.renderVals(); resolveAll(v2, 'F5 hpc');
  need(v2.rp.routeLabel === 'Run on the HPC' && lastRendered.has('run-hpc') && lastRendered.has('job-text') && lastRendered.has('load-results') && !lastRendered.has('run-local'), 'V8.2: the HPC route: the job and Load results in place of the Run button');
  const J = v2.rp.jobText; need(/pipeline\.py submit --config <project>\.json/.test(J) && /\/home\/you\/recordings\/cortex_div21/.test(J) && /sbi_export/.test(J) && /queue: cpu/.test(J) && /walltime: 24:00:00/.test(J) && /steps: \[filtering, referencing, detection, subregions and windows, firing rates, bursts, statistics, histograms\]/.test(J) && /submits nothing/.test(J) && /span_s: \[0, /.test(J) && /detect_threshold: /.test(J), 'V8.2: the job: command line, recordings folder, span, steps, parameters, resources; the frame submits nothing');
  need(v2.rp.jobFile.indexOf('<project>.json') === 0 && v2.rp.loadDis, 'V8.2: the file it would be written to; Load results waits for the job');
  k2.renderVals().runGo(); settle(k2); need(!k2._preDone() && k2.state.runOpen, 'V8.2: on the HPC the card\'s Run prepares the job and runs nothing');
  k2.renderVals().anIcons[0].go(); settle(k2); need(!k2._anDone('rates'), 'V8.2: nor does an analysis icon: no overlay at once');
  v2 = k2.renderVals(); v2.rp.jobCopy(); v2 = k2.renderVals(); need(v2.rp.jobCopyLabel === 'Copied' && !v2.rp.loadDis, 'V8.2: copied, the results can be loaded back');
  v2.rp.loadGo(); settle(k2); need(k2._preDone() && k2._anDone('rates') && k2._anDone('hist'), 'V8.2: the overlays appear when the results are loaded back');
  // spike trains: the preprocessing steps do not apply
  if (trn >= 0) { const k3 = mk(); mount(k3); k3.setState({ rec: trn }); settle(k3); const v3 = k3.renderVals(); need(v3.rp.runSteps.filter(q => q.dis).map(q => q.k).join() === 'filt,ref,det' && !/raw_bandpass_hz/.test(v3.rp.jobText), 'V8.2: for spike trains the filtering, the reference and the detection do not apply'); } }
// ---------------------------------------------------------------- (G) V2.7 the numbers: the workbench's computations and references
{ const BC = fs.readFileSync(__dirname + '/../bench/bench_core.js', 'utf8'), PC = fs.readFileSync(__dirname + '/proc_core.js', 'utf8');
  // every function of the workbench's core is in this core character for character, except blockPlan (which also returns
  // the stages) and the factory's name; the additions are envelope and rawEnvelope
  const fnsOf = src => { const out = {}, re = /\n  function (\w+)\(/g; let m; const idx = []; while ((m = re.exec(src)) !== null) idx.push([m[1], m.index]); idx.forEach((q, i) => { out[q[0]] = src.slice(q[1], i + 1 < idx.length ? idx[i + 1][1] : src.indexOf('\n  return {', q[1])); }); return out; };
  const fb = fnsOf(BC), fp = fnsOf(PC), diff = Object.keys(fb).filter(f => fb[f] !== fp[f]), added = Object.keys(fp).filter(f => !(f in fb));
  need(diff.join() === 'blockPlan' && added.join() === 'envelope,rawEnvelope' && Object.keys(fb).length > 40, 'V2.7: the core is the workbench\'s: only blockPlan differs (' + diff.join() + '); added: ' + added.join());
  const P = require(__dirname + '/../prep/prep_core.js')(), PB = require(__dirname + '/../bench/bench_core.js')(P), PR = require(__dirname + '/proc_core.js')(P), D0 = P.DEFAULTS, FS = D0.fs_raw_hz;
  const cfgOf = o => Object.assign({}, D0, o || {}, { detection: Object.assign({}, D0.detection, (o || {}).detection || {}) }), recOf = (bank, k) => { const r = P.folder(bank)[k]; return P.recording(FS, D0.grid_width, D0.index_base, r.T, r.seed); };
  // the workbench's detection cases (bench_dump.js DC, copied) run through THIS core's blockPlan: the peaks equal the
  // references' (SpikeInterface's detect_peaks, bench_ref.py), every dot's voltage equals SciPy's; the stages equal the
  // workbench's own processing (processSpan: SciPy's sosfiltfilt and NumPy's reference, as checked by bench_ref.py)
  const DC = [{ tag: 'raw as given (the code today)', bank: 'illustrative', rk: 0, t0: 4.0, len: 3.0, bp: null, ref: 'none', det: {} }, { tag: 'band-pass 300-3000 Hz', bank: 'illustrative', rk: 0, t0: 4.0, len: 3.0, bp: [300, 3000], ref: 'none', det: {} },
    { tag: 'band-pass and median reference', bank: 'illustrative', rk: 2, t0: 0.0, len: 2.0, bp: [300, 3000], ref: 'median', det: {} }, { tag: 'average reference, threshold 4', bank: 'illustrative', rk: 3, t0: 10.0, len: 2.5, bp: null, ref: 'average', det: { detect_threshold: 4 } },
    { tag: 'band-pass 300-5000 Hz, sweep 0.5 ms', bank: 'illustrative', rk: 1, t0: 5.0, len: 2.0, bp: [300, 5000], ref: 'none', det: { exclude_sweep_ms: 0.5 } }, { tag: 'threshold 8, at the recording end', bank: 'illustrative', rk: 5, t0: 25.0, len: 2.0, bp: null, ref: 'none', det: { detect_threshold: 8 } },
    { tag: 'synthetic recording, band-pass', bank: 'synth', rk: 1, t0: 100.0, len: 2.0, bp: [300, 3000], ref: 'median', det: {} }, { tag: 'a long raw span: 30 s, band-pass', bank: 'synth', rk: 0, t0: 40.0, len: 30.0, bp: [300, 3000], ref: 'none', det: {} },
    { tag: 'a probe row processed together, median, 10 s', bank: 'illustrative', rk: 0, t0: 5.0, len: 10.0, bp: [300, 3000], ref: 'median', det: {}, row: true }];
  DC.forEach((c2, i) => { const r = REF.detect[i]; need(r && r.tag === c2.tag, 'the case ' + c2.tag + ' is the reference\'s');
    const rec = recOf(c2.bank, c2.rk), cfg = cfgOf({ detection: c2.det }), part = PR.partitionWith(rec, P.rates(rec), cfg, null), mem = c2.row ? PR.blockOf(rec, part.subs[0].members[0], 'median') : part.subs[0].members.slice(0, 5);
    const a = Math.floor(c2.t0 * FS), b = Math.min(rec.n_samples, a + Math.round(c2.len * FS)), pl = PR.blockPlan(rec, mem, a, b, cfg.detection, c2.bp, c2.ref, null); pl.steps.forEach(f => f()); const res = pl.finish();
    need(JSON.stringify(res.trains) === JSON.stringify(r.peaks), 'V2.7 ' + c2.tag + ': this core\'s peaks equal SpikeInterface\'s');
    const pv = res.peakV.flat(), rv = r.peak_values.flat(), mx = Math.max(1, ...rv.map(Math.abs)); need(pv.length === rv.length && pv.every((x, j) => Math.abs(x - rv[j]) <= 1e-10 * mx), 'V2.7 ' + c2.tag + ': every dot\'s voltage equals SciPy\'s');
    const pb = PB.blockPlan(rec, mem, a, b, cfg.detection, c2.bp, c2.ref, null); pb.steps.forEach(f => f()); const rb = pb.finish();
    need(JSON.stringify(rb.trains) === JSON.stringify(res.trains) && rb.noise.every((x, j) => x === res.noise[j]) && rb.proc.v.every((v, j) => v.every((x, t) => x === res.proc.v[j][t])), 'V2.7 ' + c2.tag + ': equal to the workbench\'s blockPlan exactly');
    const s = P.sweepSamples(cfg.detection.exclude_sweep_ms, FS), a0 = Math.max(0, a - s), b0 = Math.min(rec.n_samples, b + s), flt = PB.processSpan(rec, mem, a0, b0, c2.bp, 'none');
    need(res.stages.raw.every((v, j) => { const x = PB.voltageSpan(rec, mem[j], a0, b0); return v.length === x.length && v.every((q, t) => q === x[t]); }), 'V2.4 ' + c2.tag + ': the raw stage is voltageSpan');
    need(c2.bp ? res.stages.filtered.every((v, j) => v.every((q, t) => q === flt.v[j][t])) : res.stages.filtered === null, 'V2.4 ' + c2.tag + ': the filtered stage is processSpan without a reference');
    need(c2.ref !== 'none' ? res.stages.referenced === res.proc.v : res.stages.referenced === null, 'V2.4 ' + c2.tag + ': the referenced stage is the detection\'s voltage'); });
  // the references themselves, as the workbench's check asserts them (bench_check.js section 10, the parts that need no case file)
  REF.filters.forEach((r, i) => need(r.rel <= 1e-10 && r.b_rel <= 1e-12 && r.a_rel <= 1e-12, 'band-pass ' + i + ' vs scipy.signal'));
  REF.detect.forEach(r => need(r.proc_rel <= 1e-10 && r.mad_rel <= 1e-12, r.tag + ': processing vs scipy and numpy, chunk MAD'));
  REF.stats.forEach(r => need(r.worst_rel <= 1e-12 && r.burst_mismatch === 0, r.tag + ': statistics equal Session.statistics; bursts equal burst_definition_check.py'));
  need(REF.maps.length >= 60 && REF.maps.every(m => m.interp_rel <= 1e-9) && REF.fills.length === 35 && REF.fills.every(f => f.fill_rel <= 1e-9 && f.color_rel <= 1e-9 && f.alpha_rel <= 1e-9), 'the maps against SciPy and NumPy');
  need(REF.kdes.length > 100 && REF.kdes.every(q => q.ok && q.hist_ok !== false) && REF.boxes.length > 30 && REF.boxes.every(b => b.ok) && REF.quant.every(q => q.rel <= 1e-12), 'the whole well\'s histogram and density, the box plots, the quartiles against NumPy, SciPy, matplotlib');
  // the frame's own path: what the windows show is these functions on the frame's state
  const k = mk({ preset: 'Summaries' }); mount(k); k.setState({ rec: 1 }); settle(k); runAll(k); settle(k);
  const M = k._mapCells(), sp = k._span(), rec = k._rec(), B = k._core().B, bp = k._burstPar();
  need(!!M && M.cells.every(q => q.why || q.v === B.statsOf(rec.spikes[q.e], rec.fs, sp.t0, sp.t0 + sp.len, bp).rate), 'V2.7: the map\'s values are the statistics of the preview span');
  k._sig = {}; k._drawAll(); const W = k._lastD.well, vals = M.cells.filter(q => !q.why).map(q => q.v), Hh = B.histogram(vals);
  need(W && JSON.stringify(W.hist.counts) === JSON.stringify(Hh.counts) && W.lab.n.indexOf('n ' + vals.length) > 0, 'V2.7: the whole well is the histogram (Sturges) of the counted electrodes, with n');
  k.setState({ wellSmooth: 1 }); k._sig = {}; k._drawAll(); const W2 = k._lastD.well, K2 = B.kde(vals, 1, W2.kde.t);
  need(W2.kde && W2.kde.f.every((x, i) => x === K2.f[i]) && W2.kde.scale === vals.length * Hh.w, 'V2.7: the density is benchCore kde (scipy gaussian_kde, Scott times c) at the histogram\'s scale');
  const Bx = k._boxes(); need(Bx && Bx.length === 7 && Bx.every(b => JSON.stringify(b.box) === JSON.stringify(B.boxStats(b.rows[0].pts.map(q => q.v)))), 'V2.7: the box plots: boxStats of every statistic computed');
  k.setState({ bpar: { a: 0.25 } }); need(!k._anDone('bursts') && k._anStale('bursts'), 'V2.7: a changed burst threshold: the bursts are to be run again'); }
// ---------------------------------------------------------------- (H) the tours
{ const TT = JSON.parse(fs.readFileSync(__dirname + '/processing.tours.json', 'utf8')), K0 = mk(), DO = K0._tourDo(), OK = K0._tourOk(), visited = new Set();
  TT.tours.forEach(t => t.steps.forEach((s2, i) => { need(s2.title && LAYERS.every(L => s2.text[L]), t.id + ' ' + i + ': a title and four texts'); if (s2.action) need(typeof DO[s2.action] === 'function', t.id + ' ' + i + ': action ' + s2.action); if (s2.expect) need(typeof OK[s2.expect] === 'function', t.id + ' ' + i + ': predicate ' + s2.expect);
    need(markup.indexOf('data-tour="' + s2.target + '"') >= 0 || /data-tour="\{\{/.test(markup), t.id + ' ' + i + ': target ' + s2.target + ' in the markup'); visited.add(s2.target); }));
  for (const t of TT.tours) { const k = mk(); mount(k); settle(k); k.setState({ tour: { id: t.id, i: 0 } }); let ok = true;
    for (let i = 0; i < t.steps.length; i++) { const s2 = t.steps[i]; k.setState({ tour: { id: t.id, i } }); settle(k);
      if (s2.expect && s2.action) need(!k._tourOk()[s2.expect]() || i === 0 && false, t.id + ' ' + i + ' (' + s2.title + '): not passed before its action');
      if (s2.action) { k._tourDo()[s2.action](); settle(k); settle(k); }
      if (s2.expect) { const pass = !!k._tourOk()[s2.expect](); need(pass, t.id + ' ' + i + ' (' + s2.title + '): the predicate ' + s2.expect + ' holds after the action'); ok = ok && pass; }
      canv(k); const vv = k.renderVals(); resolveAll(vv, 'tour ' + t.id + ' ' + i); need(lastRendered.has(s2.target), t.id + ' ' + i + ' (' + s2.title + '): the target ' + s2.target + ' is rendered at its step');
      LAYERS.forEach(L => { k.setState({ layer: L }); resolveAll(k.renderVals(), 'tour ' + t.id + ' ' + i + ' ' + L); forbidOk('tour ' + t.id, true); }); k.setState({ layer: k._layer() }); }
    need(ok, 'the tour ' + t.id + ' walks to its end'); k.renderVals().tEnd(); need(!k._tourOn(), t.id + ': ended, back to the user\'s recording'); }
  // the tours together cover every panel, section and control group of the page
  const GROUPS = ['topbar', 'layout-name', 'rec-chooser', 'link-viewer', 'an-params', 'layer-name', 'settings-open', 'settings-menu', 'settings-explain', 'settings-motion', 'rail', 'rail-meta', 'rail-state', 'rail-settings', 'rail-comply', 'rail-arrange', 'tutorials',
    'rmenu', 'rmenu-prep', 'rmenu-prep-head', 'rmenu-collapse', 'rmenu-strip', 'prep-run', 'group-raw', 'group-det', 'group-elec', 'group-trace', 'group-win', 'an-icons', 'an-rates', 'an-bursts', 'an-stats', 'an-hist', 'view-windows', 'view-stage', 'view-overlays',
    'panel-raster', 'panel-probe', 'panel-map', 'panel-stats', 'panel-well', 'raster-view', 'ov-legend', 'ov-spikes', 'ov-bursts', 'pick-raster', 'pick-probe', 'pick-all', 'more-raster', 'more-map', 'more-probe', 'popover',
    'meta-filter', 'state-tool', 'span-slider', 'config-block', 'arr-presets', 'expand-raster', 'timenav', 'timenav-window', 'timenav-start', 'timenav-fit', 'zpick', 'regions-open', 'regions-panel', 'regions-open-zoom', 'zoom-back', 'statusbar'];
  const miss = GROUPS.filter(g => !visited.has(g)); need(miss.length === 0, 'H: the tours visit every panel, section and control group; missing: ' + miss.join());
  const md = fs.readFileSync(__dirname + '/processing.md', 'utf8'); TT.tours.forEach(t => { need(md.indexOf('## ' + t.title) >= 0, 'the written page has the tour ' + t.title); t.steps.forEach((s2, i) => need(md.indexOf((i + 1) + '. **' + s2.title + '.**') >= 0, 'the page has ' + t.id + ' step ' + (i + 1))); });
  need(/^[\x00-\x7F]*$/.test(md) && md.indexOf('last button of the rail') >= 0, 'the written page: ASCII; it says where the tutorials open');
  scanText(md, 'tours page'); TT.tours.forEach(t => t.steps.forEach(s2 => LAYERS.forEach(L => scanText(s2.text[L], 'tour text')))); }
// ---------------------------------------------------------------- (I) display names, words, geometry
need(badSeen.size === 0, 'no forbidden name anywhere: ' + [...badSeen].slice(0, 3).join(' | '));
{ const k = mk(); mount(k); settle(k); [[1440, 900], [1280, 800], [1100, 760]].forEach(([W, H]) => { k._cmeas = null; global.innerWidth = W; const C = k._centreBox(W, H);
    need(C.w === W - 52 - 280, 'the centre between the rail and the right menu at ' + W + ': ' + C.w);
    PRESETS.forEach(ps => { k._pickPreset(ps); const R = k._panelBoxes(W, H); need(R.every(r => r.x >= C.x - 1e-6 && r.x + r.w <= C.x + C.w + 1e-6 && r.y >= C.y - 1e-6 && r.y + r.h <= C.y + C.h + 1e-6) && R.every((r, i) => R.every((q, j) => i === j || r.x + r.w <= q.x + 1e-6 || q.x + q.w <= r.x + 1e-6 || r.y + r.h <= q.y + 1e-6 || q.y + q.h <= r.y + 1e-6)), ps + ' at ' + W + ': the panels inside the centre, none over another'); }); }); }
need(code.indexOf('{{') < 0 && /^[\x00-\x7F]*$/.test(fs.readFileSync(__dirname + '/proc_core.js', 'utf8')), 'sources: no {{ in the logic; the core ASCII');
console.log('states', states.n, '; ids shown', shownIds.size, '; i pressed', pressed, '; canvas strings', canvasStrings.length);
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
})();
