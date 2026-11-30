// node an_check.js : the data-analysis layout (Analysis.dc.html), run with a stand-in for the canvas runtime.
//  (1) every hole resolves in every layer x analysis x page x explanations on/off x panel options open, every palette;
//      explanations off renders no running text; at rest only panels are shown (no page, no popover);
//  (2) the shell: the top bar's contents, the rail and the sheet (one page at a time, widths, Escape, the close
//      button), the panels' headers, "more", the expand of a view, the status bar, the link and its hover text;
//  (3) the numbers against an_ref.json: Session.statistics' n, rate and CV; the mean ISI; the bursts burst for burst
//      against by_definition AND ref_port (the recording and the edge-case trains, five threshold sets); the ISI
//      histograms against numpy and against plot_isi_distribution's own bars; the pooled trace against the real
//      windows.traces; the map against RegularGridInterpolator and gaussian_filter (G[V], G[M], the ratio); the
//      whole well against numpy.quantile / np.histogram;
//  (4) the zones' geometry for every preset and for 300 seeded random arrangements;
//  (5) every control driven; every parameter shown has an explanation found; the layers' differences;
//  (6) the waits, the provenance, Recompute, Pause motion, the loop stopping; (7) the tutorials; (8) forbidden names.
// Logic only: nothing is rendered by a browser.
const fs = require('fs');
const html = fs.readFileSync('/home/claude/work/viewer_mock/project/Analysis.dc.html', 'utf8');
const markup = html.slice(html.indexOf('</helmet>') + 9, html.indexOf('</x-dc>'));
const css = html.slice(html.indexOf('<style>') + 7, html.indexOf('</style>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const PROPS = JSON.parse(/data-props='([^']*)'/.exec(html)[1]);
const IDS = require('/home/claude/work/proto/shared/explain_ids.json');
const PANELS = require('/home/claude/work/proto/shared/panels.json');
const PALS = require('/home/claude/work/proto/shared/palettes.json');
const NAMES = require('/home/claude/work/proto/shared/names.json');
const TEXTS = JSON.parse(fs.readFileSync('/home/claude/work/proto/texts/explain.json', 'utf8'));
const REF = JSON.parse(fs.readFileSync(__dirname + '/an_ref.json', 'utf8'));
const CASES = JSON.parse(fs.readFileSync(__dirname + '/an_cases.json', 'utf8'));
const DATA = JSON.parse(fs.readFileSync(__dirname + '/an_data.json', 'utf8'));
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/analysis.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/analysis.md', 'utf8');
let fails = 0, n = 0; const failLines = [];
function need(c, m) { n++; if (!c) { fails++; if (failLines.length < 80) { failLines.push(m); console.log('FAIL', m); } } }
global.window = global; global.devicePixelRatio = 1; global.innerWidth = 1440; global.innerHeight = 900;
let docL = 0; global.document = { hidden: false, addEventListener() { docL++; }, removeEventListener() { docL--; } };
let winL = 0; global.addEventListener = () => { winL++; }; global.removeEventListener = () => { winL--; };
// ---------------------------------------------------------------- the stand-in runtime
let depth = 0;
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u);
    depth++; if (depth > 60) throw new Error('update loop'); try { if (this.componentDidUpdate) this.componentDidUpdate(); } finally { depth--; } } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
function fakeHost() { const H = { t: 1764432000000, timers: [], rafs: [], id: 0 };
  H.extra = { now: () => H.t, setTimeout: (f, ms) => { const id = ++H.id; H.timers.push({ id, at: H.t + ms, f }); return id; }, clearTimeout: id => { H.timers = H.timers.filter(x => x.id !== id); },
    raf: f => { const id = ++H.id; H.rafs.push({ id, f }); return id; }, caf: id => { H.rafs = H.rafs.filter(x => x.id !== id); }, reduced: false };
  H.step = ms => { H.t += ms; const due = H.timers.filter(x => x.at <= H.t); H.timers = H.timers.filter(x => x.at > H.t); due.forEach(x => x.f()); };
  H.frame = () => { const r = H.rafs; H.rafs = []; r.forEach(x => x.f(H.t)); };
  return H; }
function mk(props, H) { const c = new Component(props || {}); c._hostExtra = (H || fakeHost()).extra; c.componentDidMount(); return c; }
function settle(c, H, limit) { for (let i = 0; i < (limit || 4000) && (Object.keys(c._jobs()).length || H.timers.length); i++) H.step(30); }
// ---------------------------------------------------------------- forbidden names
const BAD = [/Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/];
// G2, G3: no word of the implementation on the screen (the explanations' own texts excepted: R9, they are not scanned)
const WORDS = /illustrative|prototype|simulated|synthetic|library:/i; const wordSeen = new Set(); let touringNow = false;
function scanWords(s, where) { if (typeof s !== 'string') return; if (WORDS.test(s) && !(touringNow && /synthetic/i.test(s) && !/illustrative|prototype|simulated|library:/i.test(s))) wordSeen.add(where + ': ' + s.slice(0, 100)); }
const badSeen = new Set();
function scanText(s, where) { if (typeof s !== 'string') return; BAD.forEach(re => { if (re.test(s)) badSeen.add(where + ': ' + s.slice(0, 90)); }); }
scanText(markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '), 'markup text'); scanWords(markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '), 'markup text');
(markup.match(/(aria-label|title|placeholder)="[^"{]*"/g) || []).forEach(a => scanText(a, 'markup attribute'));
// ---------------------------------------------------------------- the markup evaluated as the runtime would
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) { const inTag = src.lastIndexOf('<', m.index) > src.lastIndexOf('>', m.index);
    out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], inTag } : { close: !!m[2], tag: m[3], attrs: m[4] }); } return out; }
const TOK = tokens(markup), EXEMPT = new Set(['tourOn', 'isTours']);
let lastRendered = new Set(), lastTexts = [], lastFns = [], lastIbs = []; const ariaMarks = new Set();
const words = s => (String(s).match(/[A-Za-z]+/g) || []).length;
function resolveAll(vals, tag, opts) {
  opts = opts || {}; const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [], fns = [], ibs = [];
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]]; for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let d = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (t.hole || t.dtour !== undefined) continue; if (!t.close) d++; else { d--; if (d === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc, exempt) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.dtour !== undefined) { rendered.add(t.dtour); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); else if (typeof v === 'function') { fns.push([t.hole, v]); if (/\.go$/.test(t.hole)) { const par = look(t.hole.slice(0, -3), sc); if (par && 'aria' in par && 'show' in par) ibs.push([t.hole, par]); } } else { scanText(String(v), 'hole ' + t.hole);
          if (!t.inTag && !exempt) texts.push([t.hole, String(v)]); if (!/^(g|x)\.t$/.test(t.hole) && !/textS|nameS/.test(t.hole)) scanWords(String(v), 'hole ' + t.hole); if (t.inTag && /[_^]\{/.test(String(v))) ariaMarks.add(t.hole + ': ' + String(v).slice(0, 60)); } continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc, exempt || EXEMPT.has(cond)); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach(it => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2]), exempt); }); }
      i = end; } }
  run(0, TOK.length, [{}], false); lastRendered = rendered; lastTexts = texts; lastFns = fns; lastIbs = ibs;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved].slice(0, 6)) + ' not lists ' + JSON.stringify([...notList]));
  if (opts.noRunning) { const long = texts.filter(x => words(x[1]) > 8 && !/^(tTextS|tourDataS|r\.v|r\.k|c\.v|pipeJson|arrJson|recPath|cachePath|recFile)$/.test(x[0])); need(long.length === 0, tag + ': explanations off, running text ' + JSON.stringify(long.slice(0, 2))); }
}
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime');
need(/^<x-dc>/m.test(html) && html.indexOf('<script type="text/x-dc" data-dc-script data-props=') > 0 && /class Component extends DCLogic/.test(code), 'the .dc.html shape');
{ const outside = markup.replace(/<sc-if value="\{\{ (tourOn) \}\}"[\s\S]*?<\/div><\/sc-if>/g, ' ');
  const st = outside.replace(/<[^>]*>/g, '\n').split('\n').map(x => x.replace(/\{\{[^}]*\}\}/g, '').trim()).filter(Boolean);
  need(st.every(x => words(x) <= 8), 'static labels only: ' + st.filter(x => words(x) > 8).slice(0, 2)); }
// palettes: every token of every palette is a CSS variable
PALS.order.forEach(k => { const m = new RegExp('\\.pal-' + k + '\\{([^}]*)\\}').exec(css), body = m ? m[1] : '';
  const want = ['ground', 'surface', 'line', 'ink', 'muted', 'accent', 'on-accent', 'flag', 'glass', 'hair', 'hair2', 'sel', 'shadow', 'accent2', 'accent3', 'ok'].concat([1, 2, 3].flatMap(r => [1, 2, 3, 4, 5, 6, 7].map(i => 'seq' + r + '-' + i)));
  need(want.every(t => body.indexOf('--' + t + ':') >= 0), 'palette ' + k + ': every token a CSS variable');
  need(body.indexOf('--seq2-7:' + PALS.palettes[k].seq2[6]) >= 0 && body.indexOf('--accent2:' + PALS.palettes[k].accent2) >= 0, 'palette ' + k + ': read from palettes.json'); });
need(/@media \(max-width:1099px\)/.test(css) && /prefers-reduced-motion/.test(css), 'the stacking below 1100 px and the reduced motion');
// ---------------------------------------------------------------- canvases
const canvasStrings = new Set(); let LOGON = false; const logOn = v => { LOGON = v; };
function stubCanvas(w, h) { const log = [];
  const ctx = new Proxy({}, { get(t, k) { if (k in t) return t[k]; if (k === 'measureText') return s => ({ width: 7 * String(s).length });
      return (...a) => { if (k === 'fillText') canvasStrings.add(String(a[0])); if (LOGON) log.push(String(k) + JSON.stringify(a)); }; },
    set(t, k, v) { if (LOGON) log.push(String(k) + '=' + v); t[k] = v; return true; } });
  const L = {}; const el = { width: 0, height: 0, log, L, fns: {}, getContext: () => ctx, getBoundingClientRect: () => ({ left: 0, top: 0, width: w, height: h }),
    addEventListener(t, f) { L[t] = (L[t] || 0) + 1; el.fns[t] = f; }, removeEventListener(t) { L[t]--; } }; return el; }
const CVK = ['probe', 'map', 'well', 'stats', 'train', 'raster', 'trace', 'isi', 'status'];
function mount(c) { const v = c.renderVals(), out = {}; CVK.forEach(k => { out[k] = stubCanvas(k === 'status' ? 16 : 520, k === 'status' ? 16 : 300); v.setCv[k](out[k]); });
  c._panelIds().forEach(p => { out['mark_' + p] = stubCanvas(16, 16); v.pn[p].setMark(out['mark_' + p]); }); return out; }
// contract C14: press every "i" rendered in the state; its explanation must be on the screen. The first press of each
// (hole, layer, page, popover) is verified on the resolved markup (the explanation's text among the rendered texts);
// every press is verified in the logic (the card it lands in is rendered and holds that explanation).
const pressedFull = new Set(); let pressN = 0, pressFullN = 0;
function joinSegs(c, t) { return c._segs(t).map(g => g.t).join(''); }
function pressAll(c, tag) {
  const ibs = lastIbs.slice(), s0 = Object.assign({}, c.state), rd = c._redraw; c._redraw = () => {};
  ibs.forEach(([hole, par]) => { par.go(); pressN++; const vv = c.renderVals(), s = c.state, E = c._explain(s.xsel, c._layer()), want = joinSegs(c, E.sections[0].text);
    const card = vv.hasSheetX ? vv.sheetX : vv.hasBarX ? vv.barX : (Object.values(vv.pn).find(p => p.hasX) || {}).x;
    const inPop = Object.keys(vv.pn).find(p => vv.pn[p].hasX);
    need(!!card && card.sections.length && card.sections[0].textS.map(g => g.t).join('') === want && (!inPop || vv.pn[inPop].moreOn) && (!vv.hasSheetX || vv.sheetOn), tag + ': the "i" ' + hole + ' (' + s.xsel + ') shows its explanation');
    const key = hole + '|' + c._layer() + '|' + c._page() + '|' + s.more;
    if (!pressedFull.has(key)) { pressedFull.add(key); pressFullN++; resolveAll(vv, tag + ' pressed ' + hole); need(lastTexts.map(x => x[1]).join('').indexOf(want) >= 0, tag + ': the text of ' + s.xsel + ' is on the screen after pressing ' + hole); }
    c.setState({ xsel: s0.xsel === undefined ? null : s0.xsel, xat: s0.xat }); });
  c._redraw = rd; resolveAll(c.renderVals(), tag + ' after the presses'); }
module.exports.setTouring = v => { touringNow = v; };
module.exports = { Component, mk, fakeHost, settle, mount, resolveAll, need, stubCanvas };
// ---------------------------------------------------------------- (1) every state
const LAYERS = ['guided', 'standard', 'expert', 'author'], MODES = ['Culture', 'Spikes', 'Bursts'], PAGES = [null, 'meta', 'state', 'settings', 'params', 'arrange', 'tours'];
const H0 = fakeHost(), c = mk({}, H0); const CV0 = mount(c);
let v = c.renderVals(); resolveAll(v, 'initial', { noRunning: true });
need(v.pal === 'rose' && c._layer() === 'guided' && c._mode() === 'Culture' && !v.explOn && !v.sheetOn && c._preset() === 'Culture' && v.font === 'Lato', 'defaults: rose, guided, Culture, explanations off, no page, Lato');
{ const atRest = [...lastRendered]; need(!atRest.some(t => /^pop-|^page-|^sheet$/.test(t)) && ['p-map', 'p-raster', 'p-stats', 'p-trace', 'top', 'rail', 'status'].every(t => atRest.includes(t)), 'at rest: the top bar, the rail, the panels and the status bar only: ' + atRest.filter(t => /^pop-|^page-|^sheet/.test(t))); }
need(v.setCv.probe === c.renderVals().setCv.probe && v.setRoot === c.renderVals().setRoot && v.pn.map.setMark === c.renderVals().pn.map.setMark, 'stable refs');
need(c._busy('isi') === false && c._busy('trace') && !c._busy('stats'), 'at the start: the saved statistics are read with no wait, the trace is computed');
settle(c, H0); v = c.renderVals();
need(/^read from the saved results · 2026-11-29 16:40/.test(v.pn.map.prov) && /read from the saved results · 2026-11-29 16:40/.test(v.pn.map.provTitle) && v.pn.trace.prov === 'computed now · saved' && /^computed now · .* · saved$/.test(v.pn.trace.provTitle), 'provenance in the workbench\'s words: read from the saved results · date; computed now · saved');
let states = 0;
LAYERS.forEach(L => MODES.forEach(M => PAGES.forEach(P => [false, true].forEach(ex => {
  c.setState({ layer: L, mode: M, preset: M, page: P, explOn: ex, xsel: ex ? 'stat_burst' : null, xat: 'sheet', sel: c._core().R.ids.slice(20, 26), more: null, expand: null });
  settle(c, H0); const vv = c.renderVals(); states++; const tag = [L, M, P, ex].join(' ');
  resolveAll(vv, tag, { noRunning: !ex });
  need(vv.sheetOn === !!P && (P ? lastRendered.has('page-' + P) && lastRendered.has('sheet') : !lastRendered.has('sheet')), tag + ': one page at a time');
  if (P) need(vv.bodyCols === '52px ' + (P === 'meta' || P === 'state' ? 460 : 360) + 'px minmax(0, 1fr)', tag + ': the sheet width');
  const placed = Object.values(PANELS.presets.analysis[M].slots); need(placed.every(p => lastRendered.has('p-' + p)) && c._panelIds().filter(p => placed.indexOf(p) < 0).every(p => !lastRendered.has('p-' + p)), tag + ': the preset\'s panels exactly');
  if (ex && P) need(vv.hasSheetX && vv.sheetX.sections.length === [1, 4, 7, 9][LAYERS.indexOf(L)] && vv.sheetX.found, tag + ': the explanation at the layer');
  if (!ex) need(!vv.hasSheetX, tag + ': no explanation when off');
  if (ex) pressAll(c, tag);
  // every panel's own options
  placed.forEach(p => { c.setState({ more: p, xsel: ex ? c._shownIds()[0] : null, xat: p }); const v2 = c.renderVals(); resolveAll(v2, tag + ' more ' + p, { noRunning: !ex }); states++;
    need(lastRendered.has('pop-' + p) && v2.pn[p].moreOn, tag + ': the popover of ' + p); if (ex) pressAll(c, tag + ' more ' + p); });
}))));
c.setState({ more: null, page: null, explOn: false });
PALS.order.forEach(p => { c.setState({ pal: p }); resolveAll(c.renderVals(), 'palette ' + p); c._redraw(); });
c.setState({ pal: 'rose', layer: 'guided' });
module.exports.c = c; module.exports.H0 = H0; module.exports.CV0 = CV0;
logOn(true);
require(__dirname + '/an_check2.js')({ Component, c, H0, CV0, mk, fakeHost, settle, mount, resolveAll, need, stubCanvas, REF, CASES, DATA, PANELS, PALS, NAMES, IDS, TEXTS, TOURS, MD, markup, LAYERS, MODES, PAGES,
  last: () => ({ rendered: lastRendered, texts: lastTexts, fns: lastFns }), scanText, scanWords, setTouring: v => { touringNow = v; }, canvasStrings, PROPS, html });
c.componentWillUnmount();
need(docL === 0, 'every visibility listener removed (' + docL + ')');
need(wordSeen.size === 0, 'no word of the implementation on the screen (illustrative, prototype, simulated, synthetic outside a tour, library:): ' + [...wordSeen].slice(0, 4).join(' | '));
need(badSeen.size === 0, 'no project name, decision id or campaign identifier: ' + [...badSeen].slice(0, 4).join(' | '));
need(ariaMarks.size === 0, 'no attribute carries a raw mark: ' + [...ariaMarks].slice(0, 3));
console.log('"i" pressed:', pressN, '(on the resolved markup:', pressFullN + ')');
console.log('states resolved:', states, '; distinct canvas strings scanned:', canvasStrings.size);
{ const bytes = fs.statSync('/home/claude/work/viewer_mock/project/Analysis.dc.html').size; need(bytes <= 2.5e6, 'T10: the built file is at most 2.5 MB: ' + bytes + ' bytes'); console.log('frame size: ' + bytes + ' bytes'); }
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
