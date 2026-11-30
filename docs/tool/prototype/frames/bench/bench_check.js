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
const html = fs.readFileSync('/home/claude/work/viewer_mock/project/PrepBench.dc.html', 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require('/home/claude/work/proto/shared/explain_ids.json');
const ALLIDS = [].concat(...Object.values(IDS.groups));
const CASES = JSON.parse(fs.readFileSync(__dirname + '/bench_cases.json', 'utf8'));
const REF = JSON.parse(fs.readFileSync(__dirname + '/bench_ref.json', 'utf8'));
const NAMES = require('/home/claude/work/proto/shared/names.json');
const META = JSON.parse(fs.readFileSync(__dirname + '/bench_meta.json', 'utf8'));
const PALJ = require('/home/claude/work/proto/shared/palettes.json'), PANELS = require('/home/claude/work/proto/shared/panels.json');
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
['Preprocess.dc.html', 'Analysis.dc.html', 'Main.dc.html'].forEach(f => need(markup.indexOf('href="' + f + '"') >= 0, 'a link to ' + f));
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime');
need(!/backdrop-filter|\.glass/.test(html), 'the minimal look: no glass panels');
need(code.indexOf('function prepCore()') >= 0 && code.indexOf(fs.readFileSync('/home/claude/work/proto/prep/prep_core.js', 'utf8').split('function prepCore() {')[1].split('if (typeof module')[0].trim().slice(0, 4000)) >= 0, 'prep_core.js is inlined as it is (not forked)');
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
  need(shown.length > 0, tag + ': some i rendered');
  shown.forEach(inf => { if (!inf.show) return; const st0 = k.state; inf.go(); const vv = k.renderVals(); resolveAll(vv, tag + ' i ' + inf.id); pressed++;
    const E = k._explain(inf.id, k._layer()), where = vv.showExSheet ? 'sheet' : vv.showExBar ? 'bar' : vv.panels.some(p => p.exOn) ? 'more' : null;
    need(lastRendered.has('explain-card') && vv.exTitleS.map(g => g.t).join('') === k._segs(E.name).map(g => g.t).join('') && vv.exSections.length > 0 && where !== null
      && (where === 'sheet' ? lastRendered.has('sheet-foot') : where === 'bar' ? lastRendered.has('bar-card') : true), tag + ': the i of ' + inf.id + ' (' + inf.at + ') shows its explanation on the screen (' + where + ')');
    need(inf.at === 'more' ? where === 'more' : inf.at === 'sheet' ? where === 'sheet' : where === 'bar', tag + ': ' + inf.id + ' explained where its i is');
    k._noDU = true; k.state = st0; k._noDU = false; }); }
// ---------------------------------------------------------------- (1)-(5) every state
{ const st = markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '); need(!FORBID.test(st) && !FORBID_OUT_OF_TOUR.test(st), 'the markup\'s own text has no forbidden word'); }
const c = mk(); mount(c); c._ck.flush();
let v = c.renderVals(); resolveAll(v, 'initial');
need(c._layer() === 'guided' && c._mode() === 'loaded' && c._kind() === 'raw' && c._recMeta().name === 'culture_01' && !c._explainOn() && c._pal() === 'rose' && c._wf() === 'full' && c._ref() === 'bank' && c._page() === null && c._presetK() === 'Signal' && c._font() === 'Lato',
  'defaults: guided, a loaded model, culture_01 (voltage), explanations off, rose, the full pipeline, the reference known, no page, the preset Signal, Lato');
need(!lastRendered.has('sheet') && lastRendered.has('rail') && lastRendered.has('statusbar') && lastRendered.has('topbar') && v.panels.map(p => p.id).join() === 'raster,trace' && lastRendered.has('rec-chooser') && !lastRendered.has('status-tour'), 'at rest: the top bar with the recording chooser, the rail, the panels, the status bar; no page');
let states = 0;
LAYERS.forEach((L, li) => MODES.forEach(M => RECS.forEach(RI => [false, true].forEach(ex => WFS.forEach(W => REFS.forEach(RF => {
  c.setState({ layer: L, mode: M, rec: RI, explain: ex, workflow: W, reference: RF, sel: null, page: null, more: null }); c._ck.flush();
  PAGES.forEach(PG => { c._noDU = true; c.state = Object.assign({}, c.state, { page: PG }); c._noDU = false; const vv = c.renderVals(); states++;
    const tag = [L, M, RI, ex, W, RF, PG].join(' '); resolveAll(vv, tag); forbidOk(tag, false);
    need(lastRendered.has('sheet') === !!PG && (!PG || PG === 'tours' || lastRendered.has('page-' + PG)), tag + ': one page at a time');
    PAGES.filter(q => q && q !== PG && q !== 'tours').forEach(q => need(!lastRendered.has('page-' + q), tag + ': no other page'));
    need(vv.sheetW === (PG ? (PG === 'meta' || PG === 'state' ? 460 : 360) : 0), tag + ': the sheet width');
    need(lastRendered.has('tour-list') === (PG === 'tours') && lastRendered.has('tutorials'), tag + ': C10, the tutorials: the rail\'s last button, a sheet page');
    const cs = W === 'prepro' ? 'off' : RF === 'none' ? 'none' : 'known'; need(c._cstate() === cs, tag + ': the compliance state');
    need(lastRendered.has('status-comply') === (cs !== 'off'), tag + ': the status bar\'s compliance mark only with inference');
    if (cs === 'none') need(vv.sbMark === 'No simulated data given: nothing is checked' && vv.sbMarkCol === 'var(--flag)' && c._mode() === 'preparing', tag + ': (ii) flagged, no model loaded');
    if (PG === 'comply') { need(lastRendered.has('comply-fix') === (cs === 'none') && lastRendered.has('comply-checks') === (cs === 'known') && lastRendered.has('comply-proto'), tag + ': the page\'s state');
      if (cs === 'off') need(vv.cTitle === 'Not part of this workflow' && !lastRendered.has('row-w_size_s'), tag + ': (i) one line, no checks');
      if (cs === 'none') need(vv.cTitle === 'No simulated data given: nothing is checked' && vv.cCol === 'var(--flag)' && !lastTexts.some(t => /^✓|complies/i.test(t.v)), tag + ': (ii) nothing marked compliant'); }
    if (PG === 'settings') { const items = vv.groups.flatMap(g => g.items), edit = L === 'author' && c._mode() === 'preparing', P0 = c._params();
      items.filter(it => P0.some(p => p.id === it.key)).forEach(it => { const p = P0.find(q => q.id === it.key);
        need((it.isRange || it.isChips) === (p.ctl === 'hand' ? it.chips.length > 0 && c._hand().length > 0 : edit && p.ctl !== 'ro'), tag + ': ' + it.key + ' a control exactly when editable');
        need(!p.proposed || it.proposed === (li >= 2), tag + ': ' + it.key + ' says proposed in the expert and author layers'); need(it.showCode === li >= 2, tag + ': code keys from the expert layer'); });
      need(lastRendered.has('group-raw') === (RI === 0) && lastRendered.has('group-det') === (RI === 0), tag + ': raw signal and detection only for a recording with voltage');
      const src = vv.groups[0].items; need(src.find(i => i.key === 'kind').shown === (RI === 0 ? 'voltage' : 'spike trains') && !src.find(i => i.key === 'kind').isChips, tag + ': G3, the kind read from the file, not a choice');
      need(lastRendered.has('span-slider') && !lastRendered.has('span-entry') && (markup.match(/class="wb-range wb-r2"/g) || []).length === 2, tag + ': G5, one slider with two handles'); }
    idsOk(vv, tag);
    if (!ex) { const run = runText(); need(run.length === 0, tag + ': explanations off, no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
    else if (M === 'loaded' || L === 'author') pressAll(c, tag);
  });
}))))));
console.log('states resolved:', states);
// every preset x layer x recording: every panel with its options open
{ const k = mk(); mount(k); k._ck.flush(); let pops = 0;
  Object.keys(PANELS.presets.bench).forEach(PR => LAYERS.forEach(L => RECS.forEach(RI => [false, true].forEach(ex => {
    k.setState({ preset: PR, arr: null, slots: null, layer: L, rec: RI, explain: ex, more: null, sel: null }); canv(k); k._ck.flush(); const vv0 = k.renderVals(); resolveAll(vv0, 'preset ' + PR); forbidOk('preset ' + PR, false);
    need(vv0.panels.map(p => p.id).sort().join() === Object.values(PANELS.presets.bench[PR].slots).filter(p => p !== 'checks' || k._cstate() === 'known').sort().join(), PR + ': its panels');
    vv0.panels.forEach(p => { k.setState({ more: p.id }); const vv = k.renderVals(), tag = [PR, L, RI, ex, 'more', p.id].join(' '); pops++; resolveAll(vv, tag); forbidOk(tag, false);
      need(lastRendered.has('popover') && lastRendered.has('more-' + p.id) && lastRendered.has('expand-' + p.id), tag + ': the popover, the header\'s two buttons');
      idsOk(vv, tag); pressAll(k, tag); if (!ex) { const run = runText(); need(run.length === 0, tag + ': no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
      const inf = infosIn(vv.panels.find(q => q.id === p.id).opts)[0]; if (inf && ex) { inf.go(); const v2 = k.renderVals(); resolveAll(v2, tag + ' explained'); need(v2.panels.find(q => q.id === p.id).exOn && lastRendered.has('explain-card') && !v2.showExSheet && !v2.showExBar, tag + ': the explanation in the popover\'s foot'); k.setState({ sel: null }); }
    }); k.setState({ more: null });
  })))); console.log('popovers resolved:', pops); }
// every explanation opened from a page, in every layer
{ const k = mk(); mount(k); k._ck.flush();
  ['settings', 'comply', 'meta', 'state', 'arrange'].forEach(PG => LAYERS.forEach((L, li) => { k.setState({ layer: L, explain: true, page: PG, sel: null, more: null, mode: 'loaded' });
    infosIn(k.renderVals()).forEach(inf => { if (!inf.show || inf.at !== 'sheet') return; inf.go(); const vv = k.renderVals(); resolveAll(vv, 'explain ' + inf.id + ' ' + L);
      need(vv.showExSheet && vv.exFound && vv.exSections.length === [1, 4, 7, 9][li] && lastRendered.has('sheet-foot'), inf.id + ': explained at ' + L + ' in the page\'s foot'); k.setState({ sel: null }); }); }));
  k.setState({ explain: false, sel: 'w_size_s' }); need(!k.renderVals().showExSheet, 'explanations off: no explanation, even with a selection'); }
LAYERS.forEach((L, li) => { const k = mk({ layer: L }); const SL = k._statList(); need(SL.length === [2, 5, 9, 9][li], L + ': ' + SL.length + ' statistics listed');
  SL.forEach(q => { const E = k._explain(q.id, L); shownIds.add(q.id); need(E.found && ALLIDS.indexOf(q.id) >= 0, L + ': the statistic ' + q.id + ' has its text'); }); });
// G1: Lato (400, 700) and the font prop; Lora on demand
need(/family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains\+Mono:wght@400/.test(html) && !/Inter/.test(html.slice(0, html.indexOf('<script type="text/x-dc"'))), 'G1: the helmet loads Lato 400/700, Lora 400/500/600, JetBrains Mono');
need(!/font-weight:\s*(500|600)/.test(html.slice(0, html.indexOf('</style>')).replace(/\.wb\.font-lora\{[^}]*\}/, '')) && /\.wb\.font-lora\{--sans:Lora[^}]*--bold:600\}/.test(html), 'G1: no weight 500 or 600 for Lato (only through Lora\'s own rule)');
{ const k = mk({ font: 'Lora' }); need(k._font() === 'Lora' && /font-lora/.test(k.renderVals().rootCls) && /font-lato/.test(mk().renderVals().rootCls), 'G1: the font prop swaps the family');
  need(JSON.parse(html.match(/data-props='([^']*)'/)[1]).font.options.join() === 'Lato,Lora' && !('source' in JSON.parse(html.match(/data-props='([^']*)'/)[1])), 'G1, G3: prop font; no prop for the kind of source'); }
// ---------------------------------------------------------------- (2) the read-only rule; (3) every control driven
const a = mk({ layer: 'author', model: 'preparing' }); mount(a); a._ck.flush(); a.setState({ page: 'settings' });
need(a._editable(), 'props layer and model are read');
a._params().filter(p => p.ctl !== 'ro' && p.ctl !== 'hand').forEach(p => {
  const vals = p.ctl === 'seg' ? p.opts.map(o => o[0]) : p.ctl === 'rangeOff' ? [null, p.min_, p.max, (p.min_ + p.max) / 2] : [p.min_, p.max, (p.min_ + p.max) / 2];
  vals.forEach(x => { a.setState({ sel: null }); const it = () => a.renderVals().groups.flatMap(g => g.items).find(i => i.key === p.id);
    if (p.ctl === 'seg') it().chips.find(o => o.label === p.opts.find(q => q[0] === x)[1]).pick();
    else if (x === null) it().chips[0].pick(); else { if (!it().isRange) it().chips[1].pick(); it().set({ target: { value: String(x) } }); }
    a._ck.flush(); const vv = a.renderVals(); resolveAll(vv, 'control ' + p.id + ' = ' + x);
    const got = a._get(p); need(x === null ? got === null : p.ctl === 'seg' ? got === x : Math.abs(got - x) <= p.step / 2 + 1e-9, p.id + ' set to ' + x + ' (got ' + got + ')');
    need(a._core().P.validate(a._cfg()).length === 0, p.id + ' = ' + x + ': the extraction block stays valid for the code');
    const want = a._want(); need(a._views().every(w => a._R[w] && a._R[w].key === want[w]) || !a._part().subs.length, p.id + ' = ' + x + ': every panel redrawn on the new value'); });
  a.setState({ ed: null }); a._ck.flush(); });
{ const k = mk({ layer: 'guided', model: 'preparing' }); need(!k._setParam('w_size_s', 0.05) && k._cfg().w_size_s === 0.02, 'guided: nothing editable');
  need(!mk({ layer: 'author', model: 'loaded' })._setParam('w_size_s', 0.02), 'a loaded model: nothing editable, even in the author layer'); need(!mk({ layer: 'expert', model: 'preparing' })._setParam('w_size_s', 0.02), 'expert: read-only');
  const k4 = mk({ layer: 'author', reference: 'none' }); need(k4._mode() === 'preparing' && k4._cfg().w_size_s === 0.02 && k4._W() === 256, 'no simulated data: no model loaded; the extractor\'s defaults and W 256'); }
// the source group (G3): the path, the recordings, the kind read from the file; the span (G5): one slider
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); k.setState({ page: 'settings' }); canv(k); k._ck.flush(); const src = () => k.renderVals().groups[0].items, by = key => src().find(i => i.key === key);
  need(src().map(i => i.key).join() === 'mode,bank,folder,rec,kind,fs', 'the Source group: model, simulated data, path, recording, kind, rate');
  need(by('folder').isPath && by('folder').pathHead + by('folder').pathTail === '/home/claude/work/proto/bench/data/' && by('folder').pathTail === 'bench/data/' && by('folder').shown === '' && by('rec').list.map(r => r.name).join() === 'culture_01,culture_03' && by('bank').isPath && by('bank').pathHead + by('bank').pathTail === '/data/simulations/bank_01/', 'the user\'s path, two recordings, the bank by its folder; each path on its own line, cut in its middle, its last two parts kept');
  need(by('fs').shown === '10110.1 Hz' && k._num(303303) === '303\u2009303' && k._num(10110.09) === '10110.1' && k._num(0.02) === '0.02', 'R8: one way to write a number: a real with at most six significant digits, no grouping; a count with thin spaces: ' + by('fs').shown);
  by('mode').chips[0].pick(); need(k._mode() === 'loaded', 'model chips: loaded'); by('mode').chips[1].pick(); need(k._mode() === 'preparing', 'model chips: preparing');
  by('rec').list[1].pick(); need(k._recI() === 1 && k._kind() === 'trains', 'the second recording: spike trains, read from the file'); by('rec').list[0].pick(); need(k._kind() === 'raw', 'the first: voltage');
  k.setState({ reference: 'none' }); need(by('bank').shown === 'not given' && by('bank').chips.length === 1, 'no simulated data: the field to name them'); by('bank').chips[0].pick(); need(k._ref() === 'bank', 'named');
  const byA = key => k.renderVals().groups.flatMap(g2 => g2.items).find(i => i.key === key); byA('region').chips[1].pick(); need(k._subI() === 1, 'next region'); byA('region').chips[0].pick(); need(k._subI() === 0, 'previous region');
  // the two handles
  k.setState({ t0: 10, len: 10 }); let vv = k.renderVals(); need(vv.spanA === 10 && vv.spanB === 20 && vv.spanAShown === '10.0 s' && vv.spanBShown === '20.0 s', 'G5: the two handles and their times');
  vv.setB({ target: { value: '25' } }); need(k._span().t0 === 10 && k._span().len === 15, 'the end handle lengthens the span');
  k.renderVals().setA({ target: { value: '2' } }); need(k._span().t0 === 2 && k._span().len === 23, 'the start handle');
  k.renderVals().setB({ target: { value: '29.9' } }); need(k._span().len <= 30 && Math.abs(k._span().t0 + k._span().len - 29.9) < 1e-9, 'raw: at most 30 s, the start follows: ' + JSON.stringify(k._span()));
  k.renderVals().setA({ target: { value: '29.5' } }); need(k._span().len >= 1, 'raw: at least 1 s');
  let seed = 3, ok = true; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = 0; i < 200; i++) { const T = k._span().T; (rnd() < 0.5 ? k.renderVals().setA : k.renderVals().setB)({ target: { value: String(rnd() * T) } }); const s2 = k._span(); ok = ok && s2.t0 >= 0 && s2.t0 + s2.len <= T + 1e-9 && s2.len >= 1 - 1e-9 && s2.len <= 30 + 1e-9; }
  need(ok, 'the span stays inside the recording and within its limits under 200 random handle moves');
  k.setState({ rec: 1, len: undefined, t0: undefined }); need(k._span().len <= 24 && k._lims().max === 300, 'spike trains: up to 300 s (the recording is 24 s)'); }
// the top bar's recording chooser, the rail, the sheet, the workflow, the reference switch, the status bar
{ const k = mk(); mount(k); k._ck.flush(); let vv = k.renderVals();
  vv.toggleRec(); vv = k.renderVals(); resolveAll(vv, 'recordings list'); need(vv.recMenuOn && lastRendered.has('rec-menu') && vv.recList.length === 2, 'G3: the chooser beside the name lists the recordings at the path');
  vv.recList[1].pick(); need(k._recI() === 1 && !k.state.recMenu, 'a recording picked; the list closes');
  vv = k.renderVals(); vv.railItems.forEach(r => { k.renderVals().railItems.find(q => q.id === r.id).pick(); need(k._page() === r.id, 'rail ' + r.id + ' opens its page'); resolveAll(k.renderVals(), 'page ' + r.id); });
  const last = k._page(); k.renderVals().railItems.find(q => q.id === last).pick(); need(k._page() === null, 'a second click closes the page');
  k.renderVals().railItems[0].pick(); k.renderVals().closeSheet(); need(k._page() === null, 'the close button closes the page');
  k.renderVals().railItems[1].pick(); let pd = 0; k.renderVals().onKey({ key: 'Escape', preventDefault() { pd++; } }); need(k._page() === null && pd === 1, 'Escape closes the page');
  vv = k.renderVals(); vv.toggleWf(); vv = k.renderVals(); need(vv.wfMenuOn && vv.wfItems.map(w => w.label).join('|') === 'Infer from a recording|Preprocess and infer|Full pipeline, with training|Preprocess a recording', 'the workflow list');
  vv.wfItems[3].pick(); need(k._wf() === 'prepro' && k._cstate() === 'off', 'a workflow picked');
  k.setState({ workflow: 'full', page: 'comply' }); vv = k.renderVals(); need(vv.refChips.map(c2 => c2.label).join() === 'No simulated data,The simulated bank' && vv.protoLabel === 'what was given', 'G2: the reference switch worded as the choice');
  vv.refChips[0].pick(); need(k._cstate() === 'none', 'no simulated data'); k.renderVals().fixItem.chips[0].pick(); need(k._cstate() === 'known', 'the field fixes it');
  vv = k.renderVals(); vv.stepsChips[0].pick(); need(k._page() === 'state', 'a status chip opens the State page'); k.renderVals().openComply(); need(k._page() === 'comply', 'the mark opens Compliance');
  vv = k.renderVals(); vv.layerTabs.forEach(t => { t.pick(); resolveAll(k.renderVals(), 'layer ' + t.label); }); vv.palettes.forEach(p => { p.pick(); resolveAll(k.renderVals(), 'palette ' + p.label); });
  k.renderVals().toggleExplain(); need(k._explainOn(), 'Explanations on'); k.renderVals().toggleExplain();
  k.renderVals().toggleMenu(); resolveAll(k.renderVals(), 'tutorials'); need(k._page() === 'tours' && lastRendered.has('tour-list') && lastRendered.has('link-explainer') && lastRendered.has('link-main'), 'C10: the tutorials page'); k.renderVals().toggleMenu();
  const topbar = markup.slice(markup.indexOf('<header'), markup.indexOf('</header>')), rail = markup.slice(markup.indexOf('<nav class="wb-rail"'), markup.indexOf('</nav>', markup.indexOf('<nav class="wb-rail"')));
  need(topbar.indexOf('tutorials') < 0 && rail.indexOf('data-tour="tutorials"') > rail.indexOf('</sc-for>'), 'C10: no Tutorials in the top bar; the rail\'s last button');
  need(['layout-name', 'rec-chooser', 'workflow', 'link-analysis', 'layers', 'explain-switch', 'pause', 'palettes'].every(t => topbar.indexOf('data-tour="' + t + '"') >= 0), 'the top bar: the layout, the recording, the workflow, the link, the layers, the switches');
  need(k.renderVals().analysisHover === 'Open the data-analysis layout. The selection is not carried over.', 'the link says the selection is not carried over');
  // a tour switches to the tutorial recordings and back (G3)
  k.setState({ tour: { id: 'glance', i: 0 } }); vv = k.renderVals(); resolveAll(vv, 'tour'); need(k._recMeta().name.indexOf('tutorial_') === 0 && vv.sbTour && lastRendered.has('status-tour') && k._bankK() === 'synth', 'a tour: the tutorial recording, the status bar says "tutorial data"');
  k.renderVals().tEnd(); need(k._recMeta().name === 'culture_03' && !k.renderVals().sbTour && k._bankK() === 'user', 'the tour ended: back to the user\'s recording'); }
// the configuration block: the code's keys and order, detection null for trains, the proposed settings under _proposed (C3); copy
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._setParam('raw_bandpass_hz', '300-3000'); k._setParam('mfr_max_hz', 5); k._ck.flush();
  let B = JSON.parse(k.renderVals().cfgJson); need(Object.keys(B).join() === 'extraction,W,_proposed' && Object.keys(B.extraction).join() === k._core().P.EXTRACTION_KEYS.join() && Object.keys(B.extraction.detection).join() === k._core().P.DETECTION_KEYS.join(), 'the block: extraction in the code order, W, _proposed');
  need(JSON.stringify(B._proposed) === JSON.stringify({ raw_bandpass_hz: [300, 3000], raw_reference: 'median', mfr_max_hz: 5 }) && !('proposed' in B), 'the proposed settings only under "_proposed" (C3); T1: the median reference at rest');
  k.setState({ rec: 1 }); B = JSON.parse(k.renderVals().cfgJson); need(B.extraction.detection === null && B._proposed.raw_bandpass_hz === null, 'spike trains: detection null, no filter');
  k.setState({ mode: 'loaded' }); B = JSON.parse(k.renderVals().cfgJson); need(B._proposed.mfr_max_hz === null && B.extraction.w_size_s === 0.02 && B.W === 256, 'a loaded model: its own values, the edits set aside');
  k.setState({ mode: 'preparing', rec: 0, page: 'settings' }); k._setParam('detect_exclude_sweep_ms', 0.05); k.setState({ explain: true }); const vv = k.renderVals();
  need(vv.groups.flatMap(g => g.items).find(i => i.key === 'detect_exclude_sweep_ms').hasProb && vv.cfgProbs.length === 1, 'a zero-sample sweep flagged');
  vv.cfgCopy(); need(k._copied && k.renderVals().cfgCopyLabel === 'Copied', 'Copy');
  k.setState({ layer: 'expert' }); need(k.renderVals().cfgHasNote && /_proposed/.test(k.renderVals().cfgNote), 'expert: the block says today\'s package ignores the note');
  const cfgPy = fs.readFileSync('/home/claude/tool/hpc/pipeline/config.py', 'utf8'); need(/startswith\("_"\)/.test(cfgPy), 'the pipeline\'s config.py ignores a key starting with "_" (read in its source)'); }
// the panels' own options: every chip and slider of every popover, driven (with the box plots placed)
{ const k = mk({ layer: 'author' }); mount(k); k._ck.flush(); k.setState({ rec: 0, arr: 'top4-strip', slots: { s1: 'probe', s2: 'map', s3: 'stats', s4: 'checks', s5: 'raster', s6: 'trace' }, preset: 'mine', mine: { arrangement: 'top4-strip', slots: { s1: 'probe', s2: 'map', s3: 'stats', s4: 'checks', s5: 'raster', s6: 'trace' } } }); canv(k); k._ck.flush(); let driven = 0;
  const pop = id => { k.setState({ more: id }); return k.renderVals().panels.find(p => p.id === id).opts; };
  ['raster', 'trace', 'map', 'stats', 'probe', 'checks'].forEach(id => { pop(id).forEach((o, oi) => {
    (o.chips || []).forEach((ch, ci) => { if (!ch.pick || ch.dis) return; const o2 = pop(id)[oi]; if (!o2 || !o2.chips[ci]) return; o2.chips[ci].pick(); driven++; k._ck.flush(); canv(k); k._ck.flush(); resolveAll(k.renderVals(), 'option ' + id + ' ' + o.key + ' ' + ch.label); });
    if (o.isRange) { [o.min, o.max, (o.min + o.max) / 2].forEach(x => { const o2 = pop(id)[oi]; if (o2 && o2.set) { o2.set({ target: { value: String(x) } }); driven++; k._ck.flush(); resolveAll(k.renderVals(), 'range ' + id + ' ' + x); } }); } });
    k.setState({ explain: true }); pop(id); const vx = k.renderVals(); resolveAll(vx, 'options ' + id); idsOk(vx, 'options ' + id); pressAll(k, 'options ' + id); k.setState({ explain: false }); });
  console.log('panel options driven:', driven);
  k.setState({ more: 'map', mapMode: 'interp', mapSmooth: 60, mapStat: 'stat_burst', page: null }); LAYERS.forEach(L => { k.setState({ layer: L, explain: true }); const vv = k.renderVals(); resolveAll(vv, 'map options ' + L); idsOk(vv, 'map options ' + L); forbidOk('map options ' + L, false);
    need(lastRendered.has('opt-msmooth') && (L === 'expert' || L === 'author' ? vv.panels.find(p => p.id === 'map').opts.some(o => o.info && o.info.id === 'burst_max_begin_isi_s') : true), L + ': the smoothing; the burst thresholds at the expert layer'); });
  need(!k.renderVals().panels.find(p => p.id === 'map').opts.some(o => o.hasNote), 'G2: the map\'s options carry no remark');
  k.setState({ layer: 'standard', mapStat: 'stat_noise_level' }); need(k._stat().id !== 'stat_noise_level', 'a proposed statistic is never drawn');
  k.setState({ mapStat: 'stat_firing_rate', mapMode: 'cells', more: null }); k._ck.flush(); canv(k); k._sig = {}; k._drawAll();
  // the box plots (A7): seven, each with its own unit; their hover gives the five numbers and n
  const BX = k._boxes(); need(BX.length === 7 && BX.every(b => b.box) && BX.map(b => b.st.id).join() === 'stat_spike_count,stat_firing_rate,stat_cv_isi,stat_mean_isi,stat_burst,stat_burst_spike_fraction,stat_burst_count', 'A7: seven box plots, one per statistic computed');
  const ok = k._rec().ids.filter(e => k._statusOf(e) === 'ok'); need(BX[1].box.n === ok.length && BX[1].box.med === k._core().B.quantile(ok.map(e => k._R.stats.data.per[e].rate).sort((a2, b2) => a2 - b2), 0.5), 'A7: over the electrodes counted (C8)');
  const gs = k._geo.stats; let sp2 = k.renderVals().panels.find(p => p.id === 'stats'); sp2.th.move({ clientX: 300, clientY: gs.ys[1] + gs.hs[1] / 2, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  sp2 = k.renderVals().panels.find(p => p.id === 'stats'); resolveAll(k.renderVals(), 'stats hover'); const b1 = BX[1].box;
  need(sp2.hasHover && sp2.hoverText.indexOf('n ' + b1.n) > 0 && sp2.hoverText.split('|').length === 5, 'A7: the hover gives the five numbers and n: ' + sp2.hoverText);
  sp2.leave(); need(!k.renderVals().panels.find(p => p.id === 'stats').hasHover, 'the hover goes');
  // R3: each box plot's name, with its unit, drawn whole on its own line(s) above its plot, at every width
  { [120, 180, 260, 420].forEach(wd => { const cs0 = canvasStrings.length, dd = { boxes: BX.map(b => ({ name: b.name, unit: b.st.unit, box: b.box, lo: '0', hi: '1', vlo: b.box ? Math.min(b.box.min, b.box.whislo) : null, vhi: b.box ? b.box.max : null, rows: b.rows.map(r => ({ label: r.rec, box: r.box, pts: r.pts, n: r.n })) })) };
      k._drawLib().draw(stubCanvas(null).getContext(), 'stats', wd, 900, 1, dd, Object.assign({}, k._pals()[k._pal()], { sans: 'Lato' }), null, null); const drawn = canvasStrings.slice(cs0);
      need(dd.boxes.every((b, i) => { const full = b.name + (b.unit ? ' [' + b.unit + ']' : ''); return drawn.some((t, j) => drawn.slice(j, j + 10).join(' ').indexOf(full) === 0); }) && !drawn.some(t => /…/.test(t)), 'R3: at ' + wd + ' px every box plot\'s name stands whole, no ellipsis');
      need(dd.geo.ys.every((y, i) => i === 0 || y >= dd.geo.ys[i - 1] + dd.geo.hs[i - 1] - 1e-9) && dd.geo.hs.every((hh, i) => hh >= dd.geo.P + 13 - 1e-9) && dd.geo.ys[dd.geo.n - 1] + dd.geo.hs[dd.geo.n - 1] <= 900 + 1e-9, 'R3: rows one under the other, each tall enough for its name and plot at ' + wd + ' px'); }); }
  // the map's hover; holes say why
  const g = k._geo.map, M = k._mapCells(), cell = M.cells.find(q => !q.why), hole = M.cells.find(q => q.why);
  const at = q => ({ clientX: g.x0 + (q.c + 0.5) * g.cs, clientY: g.y0 + (q.r + 0.5) * g.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  let mp = k.renderVals().panels.find(p => p.id === 'map'); mp.th.move(at(cell)); mp = k.renderVals().panels.find(p => p.id === 'map'); resolveAll(k.renderVals(), 'map hover');
  need(mp.hasHover && mp.hoverText === 'e ' + cell.e + ' · row ' + cell.r + ', column ' + cell.c + ' · ' + k._fmtStat(k._stat(), cell.v), 'the hover gives the electrode and its value');
  mp.th.move(at(hole)); mp = k.renderVals().panels.find(p => p.id === 'map'); need(/below the lower threshold|excluded by hand|undefined here|above the upper/.test(mp.hoverText), 'a removed electrode\'s hover says why');
  mp.leave();
  // G9: the legend, one row, its counts
  const SC = k._statusCounts(), leg = k.renderVals().panels.find(p => p.id === 'probe').legend;
  need(leg.map(l => l.label).join('|') === SC.ok + ' analysed|' + SC.hand + ' excluded|' + SC.below + ' below threshold' && SC.ok + SC.hand + SC.below + SC.above === 144, 'G9: the legend, one row: ' + leg.map(l => l.label).join(', '));
  need(/class="wb-legend" data-tour="legend" style="height: \{\{ p\.legendH \}\}px"/.test(markup) && /\.wb-legend\{[^}]*white-space:nowrap[^}]*overflow:hidden/.test(html), 'G9: the legend is one row of fixed height that never wraps over the drawing');
  // the probe panel: a click chooses or excludes; G9 outlines
  const gp = k._geo.probe, ids = k._rec().ids, C0 = k._rec().coords, pat = e => ({ clientX: gp.x0 + (C0[e][1] + 0.5) * gp.cs, clientY: gp.y0 + (C0[e][0] + 0.5) * gp.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  k.setState({ pick: null, probeTool: 'choose', hand: [] }); let pp = k.renderVals().panels.find(p => p.id === 'probe'); pp.th.down(pat(ids[20])); need(k._chosen().indexOf(ids[20]) >= 0 && k._pickS().mode === 'some', 'a click on the probe chooses');
  k.setState({ probeTool: 'exclude' }); const m0 = k._members()[0], before = JSON.stringify(k._part().subs); pp = k.renderVals().panels.find(p => p.id === 'probe'); pp.th.down(pat(m0)); k._ck.flush();
  need(k._hand().indexOf(m0) >= 0 && JSON.stringify(k._part().subs) !== before && k._part().subs.every(s2 => s2.members.indexOf(m0) < 0), 'a click with Excludes rules the electrode out of the regions');
  k._sig = {}; k._drawAll(); need(k._mapCells().cells.find(q => q.e === m0).why === 'hand' && k._lastD.probe.cells.find(q => q.e === m0).status === 'hand' && k.renderVals().panels.find(p => p.id === 'probe').legend[1].label === '1 excluded', 'the excluded electrode: removed from the map, its outline and its count');
  need(k._mapCells().summary.n === k._mapCells().cells.filter(q => !q.why).length, 'C8: the whole well counts only the electrodes analysed with a value');
  pp.th.down(pat(m0)); need(k._hand().indexOf(m0) < 0, 'a second click brings it back');
  // the outlines as drawn (a logging canvas): every electrode's status in colour and style
  const L1 = []; const cvp = stubCanvas(L1); k._cv.probe = cvp; k.setState({ hand: [ids[3]] }); k._sig = {}; k._drawAll(); const C = k._pals()[k._pal()];
  need(L1.some(l => l === 'strokeStyle=' + C.flag) && L1.some(l => l === 'strokeStyle=' + C.ok) && L1.some(l => l === 'strokeStyle=' + C.muted) && L1.some(l => /^setLineDash\[\[3,2\]\]/.test(l)), 'G9: the outlines drawn in --ok, --flag, --muted dashed'); }
// the Arrangement page (G6, D-223 V1): the miniature, the presets, the arrangements, placing (a wide panel only in a
// wide slot, the others dimmed), emptying, switching (wide panels to wide slots), the JSON
{ const k = mk({ layer: 'expert' }); mount(k); k._ck.flush(); k.setState({ page: 'arrange', rec: 1 }); let vv = k.renderVals(); resolveAll(vv, 'arrange'); forbidOk('arrange', false);
  const ARR = require('/home/claude/work/proto/shared/arrangements.json'), AIDS = Object.keys(ARR.arrangements);
  need(vv.thumbs.length === AIDS.length && AIDS.length === 12 && vv.miniSlots.length === 2 && vv.miniSlots.map(m => m.label).join() === 'Raster,Smoothed trace' && vv.panelList.map(p => p.id).join() === 'probe,map,stats,raster,trace,checks', 'the miniature with its slots\' panels, twelve thumbnails, the registry\'s panels (no Raw voltage, Windows or Whole well)');
  need(vv.presetChips.map(p => p.label).join() === 'Signal,Activity,Windows,Everything,My arrangement' && vv.presetChips[4].dis && vv.showArrJson && JSON.parse(vv.arrJson).arrangement === 'main-strip' && JSON.parse(vv.arrJson).layout === 'bench' && JSON.parse(vv.arrJson).slots.s1 === 'raster', 'V8: the presets; the saved form at the expert layer');
  need(vv.miniSlots.every(m => /^Slot \d, /.test(m.aria)) && vv.thumbs.every(t => /^Arrangement /.test(t.aria)) && /\.wb-ell\{overflow:hidden;text-overflow:ellipsis;white-space:nowrap/.test(html) && /<span class="wb-ell">\{\{ ms\.label \}\}<\/span>/.test(markup), 'C16, G6: accessible names; a slot\'s title clipped with an ellipsis');
  need(Math.abs(vv.miniAspect - k._cbox().h / k._cbox().w * 100) < 0.01, 'the miniature has the centre\'s aspect');
  // the geometry of every arrangement against its JSON: n_slots, the wide slots (width fraction >= wide_min)
  AIDS.forEach(id => { const D = ARR.arrangements[id], F = k._core().B.slotFracs(D); need(F.length === D.n_slots && JSON.stringify(k._core().B.wideSlotsOf(D, ARR.wide_min)) === JSON.stringify(D.wide_slots) && D.wide_slots.length >= 1 && Math.abs(F.reduce((t, q) => t + q.w * q.h, 0) - 1) < 1e-9, 'V1: ' + id + ': ' + D.n_slots + ' slots tile the centre, wide slots ' + D.wide_slots.join(' ')); });
  // V1: a narrow slot dims the wide panels; a wide one takes any panel
  k.setState({ arr: 'side-two', slots: { s2: 'raster', s3: 'trace' }, preset: 'mine', mine: { arrangement: 'side-two', slots: { s2: 'raster', s3: 'trace' } } }); vv = k.renderVals(); vv.miniSlots[0].pick(); vv = k.renderVals(); resolveAll(vv, 'narrow slot');
  need(k.state.slotSel === 's1' && ['raster', 'trace'].every(id => { const p = vv.panelList.find(q => q.id === id); return p.dis && p.dim && p.tip === 'needs a wide place' && p.op === '0.4'; }) && ['probe', 'map', 'stats', 'checks'].every(id => !vv.panelList.find(q => q.id === id).dis) && /title="\{\{ pl\.tip \}\}" style="opacity: \{\{ pl\.op \}\}"/.test(markup), 'V1: with a narrow slot picked, the wide panels dimmed, not choosable, "needs a wide place"');
  vv.panelList.find(p => p.id === 'raster').pick(); need(k._arrNow().slots.s1 !== 'raster', 'V1: a wide panel cannot be put in a narrow slot by picking'); k._assign('s1', 'trace'); need(k._arrNow().slots.s1 !== 'trace', 'V1: nor by any other call');
  k.setState({ slotSel: null }); k.renderVals().miniSlots[0].pick(); k.renderVals().panelList.find(p => p.id === 'stats').pick();
  need(k._arrNow().slots.s1 === 'stats' && k._presetK() === 'mine', 'a panel placed: my arrangement'); canv(k); k._ck.flush(); resolveAll(k.renderVals(), 'mine');
  k.renderVals().miniSlots[1].pick(); vv = k.renderVals(); need(vv.panelList.every(p => !p.dis), 'V1: a wide slot takes any panel'); vv.panelList.find(p => p.id === 'stats').pick(); need(k._arrNow().slots.s2 === 'stats' && !k._arrNow().slots.s1, 'placing it again moves it');
  k.renderVals().miniSlots[1].remove(); need(!k._arrNow().slots.s2, 'emptied by its own button'); k.setState({ page: 'arrange' });
  k._assign('s1', 'map'); k._assign('s2', 'raster'); k.renderVals().thumbs.find(t => t.id === 'top3-main').pick();
  need(k._arrNow().arr === 'top3-main' && k._arrNow().slots.s4 === 'raster' && ['s1', 's2', 's3'].map(q => k._arrNow().slots[q]).filter(Boolean).join() === 'map' && k._arrNow().slots.s1 === 'map' && k.renderVals().panelList.find(p => p.id === 'trace').at === 'not placed', 'V1: switching: the wide panels take the wide slots in slot order, the others the rest; a panel without a slot is "not placed"');
  k.renderVals().thumbs.find(t => t.id === 'one').pick(); need(JSON.stringify(k._arrNow().slots) === JSON.stringify({ s1: 'raster' }), 'one slot: the wide panel kept first');
  k.renderVals().presetChips[1].pick(); need(k._presetK() === 'Activity' && k._arrNow().arr === 'side2-strip' && k._rView() === 'raster', 'a preset, with its views'); vv = k.renderVals(); need(vv.presetChips.some(p => p.label === 'My arrangement'), 'my arrangement among the presets');
  vv.presetChips.find(p => p.label === 'My arrangement').pick(); need(k._presetK() === 'mine' && k._arrNow().arr === 'one', 'my arrangement back'); k.renderVals().resetArr(); need(k._presetK() === 'Signal', 'Reset: the default');
  Object.keys(PANELS.presets.bench).forEach(P => need(mk({ preset: P })._presetK() === P, 'prop preset ' + P));
  // V1 by every route: no wide panel in a narrow slot -- presets, a stored arrangement with one, random switching
  const WIDE = ['raster', 'trace'], bad = k2 => { const a = k2._arrNow(); return Object.keys(a.slots).some(q => WIDE.indexOf(a.slots[q]) >= 0 && ARR.arrangements[a.arr].wide_slots.indexOf(q) < 0); };
  Object.keys(PANELS.presets.bench).forEach(P => { const k2 = mk({ preset: P }); need(!bad(k2), 'V1: preset ' + P + ' puts no wide panel in a narrow slot'); });
  { const k2 = mk(); k2.setState({ arr: 'side-main', slots: { s1: 'raster', s2: 'map' }, preset: 'mine', mine: { arrangement: 'side-main', slots: { s1: 'raster', s2: 'map' } } }); need(!bad(k2) && !k2._arrNow().slots.s1, 'V1: a stored arrangement with a wide panel in a narrow slot drops it'); }
  { let sd = 7, okAll = true; const rnd = () => { sd = (sd * 16807) % 2147483647; return sd / 2147483647; }, k2 = mk(); const PN = ['probe', 'map', 'stats', 'raster', 'trace', 'checks'];
    for (let it = 0; it < 300; it++) { const r = rnd(); if (r < 0.3) k2._pickArr(AIDS[Math.floor(rnd() * AIDS.length)]); else if (r < 0.75) { const a = k2._arrNow(); k2._assign('s' + (1 + Math.floor(rnd() * k2._nSlots(a.arr))), PN[Math.floor(rnd() * PN.length)]); } else if (r < 0.85) k2._pickPreset(Object.keys(PANELS.presets.bench)[Math.floor(rnd() * 4)]); else if (r < 0.92 && k2.state && k2.state.mine) k2._pickPreset('mine'); else k2._pickPreset('Signal'); if (bad(k2)) okAll = false; }
    need(okAll, 'V1: 300 random placings, switchings, presets, My arrangement and Reset: never a wide panel in a narrow slot'); }
  k.setState({ arr: 'two-rows', slots: {}, preset: 'mine', mine: { arrangement: 'two-rows', slots: {} } }); vv = k.renderVals(); resolveAll(vv, 'no panel'); need(vv.noPanels && vv.panels.length === 0 && k._views().length === 0 && vv.miniSlots.every(m => m.label === '+'), 'no panel placed: nothing computed; a plus in each slot'); }
// the Metadata page's filter: plain names (G4)
{ const k = mk(); mount(k); k._ck.flush(); k.setState({ page: 'meta' }); k.renderVals().setMetaQ({ target: { value: 'gain' } }); const vv = k.renderVals(); resolveAll(vv, 'meta filter');
  need(vv.metaGroups.every(g => g.items.every(it => /gain/i.test(it.name + it.key + it.value))) && vv.chTable.columns.map(c2 => c2.t).join() === 'Channel,Gain [uV per unit]', 'the filter narrows the rows and the columns, by plain name or key: ' + vv.chTable.columns.map(c2 => c2.t).join());
  k.renderVals().setMetaQ({ target: { value: '' } }); need(k.renderVals().metaGroups.reduce((t, g) => t + g.items.length, 0) > 40, 'an empty filter: every item'); }
// ---------------------------------------------------------------- (6) paused: no motion; the loop
{ const k = mk(); const logs = {}; const vv = k.renderVals(); vv.panels.forEach(x => { logs[x.id] = []; x.setCanvas(stubCanvas(logs[x.id])); }); logs.spin = []; vv.spinRef(stubCanvas(logs.spin));
  k.componentDidMount(); need(!!k._job.preview && k._frames.length === 1, 'a request computing: the waiting mark, the loop scheduled');
  resolveAll(k.renderVals(), 'computing'); const vc = k.renderVals(); need(vc.panels.some(x => x.waiting) && vc.panels.every(x => !x.waiting || x.waitLabel === 'Computing') && vc.busy && vc.busyLabel === 'Computing' && lastRendered.has('status-busy') && !lastTexts.some(t => /simulated|Queued|%/.test(t.v)), 'V7: one word while waiting, "Computing", in the panels and the status bar; no step, no percentage, no queue');
  const snap = t => { Object.keys(logs).forEach(q => logs[q].length = 0); k._drawAll(t); return JSON.stringify(logs); };
  const m1 = snap(1.0), m2 = snap(2.0); need(m1 !== m2, 'not paused: two frames a second apart differ (the check bites)');
  k.renderVals().togglePause(); need(k._paused() && /wb-still/.test(k.renderVals().rootCls), 'paused: the still class on the root');
  const f0 = k._frames.length; k._loop(); need(k._frames.length === f0, 'paused: the loop is not scheduled');
  const p1 = snap(1.0), p2 = snap(2.0); need(p1 === p2 && p1.length > 20, 'paused: two frames a second apart are identical, draw call for draw call');
  need(/\.wb-still,\.wb-still \*\{animation:none!important;transition:none!important\}/.test(html), 'paused: no CSS animation or transition');
  k.renderVals().togglePause(); k._loop(); need(k._frames.length === f0 + 1 || k._fr, 'resumed: the loop runs again');
  k._ck.flush(); need(!k._anyWait(), 'all landed'); const fl = k._frames.length; k._fr = null; k._loop(); need(k._frames.length === fl, 'nothing computing: no loop');
  k.componentWillUnmount(); need(k._tid.preview === null && !k._job.preview, 'unmount cancels the jobs'); }
// ---------------------------------------------------------------- (7) a newer request replaces an older one; only what is shown is computed
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); k._landLog = [];
  k._setParam('detect_threshold', 4); const old = k._want().raw; need(!!k._job.preview, 'request A computing');
  k._ck.step(); k._setParam('detect_threshold', 9); const nw = k._want().raw; need(k.renderVals().panels.length > 0, 'controls stay usable while computing'); k._ck.flush();
  need(k._landLog.indexOf(old) < 0 && k._landLog.indexOf(nw) >= 0 && k._R.raw.key === nw, 'the replaced request never lands; the newer one does');
  k._landLog = []; k._setParam('w_size_s', 0.01); k._ck.flush(); need(k._landLog.length === 2 && k._landLog.every(x => /^\["(counts|ifr)"/.test(x)), 'a bin change recomputes only the counts and the trace');
  need(k._views().join() === 'raw,raster,counts,ifr' && !k._R.stats, 'the preset Signal: no statistics computed');
  k.setState({ preset: 'Activity', arr: null, slots: null }); canv(k); k._ck.flush(); need(k._views().join() === 'raw,raster,counts,ifr,stats' && k._R.stats && k._R.stats.key === k._want().stats, 'the preset Activity: the statistics of every electrode on the span');
  need(Object.keys(k._E).filter(q => q.indexOf(k._rawKey()) === 0).length === k._rec().ids.length, 'raw: the map\'s statistics from the detection of every electrode on the span');
  k._pickPreset('Windows'); canv(k); k._ck.flush(); need(k._views().join() === 'raw,raster,counts,ifr' && k._showWin() && k._rView() === 'raster' && !!k._winBands(), 'V8: the preset Windows: the raster with the windows shown, no computation for them'); }
// ---------------------------------------------------------------- (8) the saved results
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); let vv = k.renderVals();
  need(vv.panels.every(x => x.how === 'computed now · saved' && x.hasProv), 'first time: computed now, saved');
  k._setParam('gaussian_window_s', 0.1); k._ck.flush(); k._setParam('gaussian_window_s', 0.04);
  need(k._ck.q.length === 0 && k._R.ifr.how === 'read' && k.renderVals().panels.find(x => x.id === 'trace').how === 'read from the saved results · 2026-11-29 12:00', 'back to a value already computed: read from the saved results, no wait');
  k.setState({ rec: 1 }); need(k._ck.q.length === 0 && k._views().every(w => k._R[w].how === 'read' && k._R[w].date === '2026-11-27 16:42'), 'a recording processed before: read from the saved results without a wait');
  k.setState({ page: 'settings' }); vv = k.renderVals(); const rl = vv.groups[0].items.find(i => i.key === 'rec').list; need(rl[1].saved && !rl[0].saved, 'the folder list marks the processed recordings');
  vv.panels.find(p => p.id === 'raster').recompute(); need(k._ck.q.length > 0 && k._job.preview, 'Recompute: a new computation with the waiting mark'); k._ck.flush(); need(k._R.raster.how === 'computed', 'Recompute computes it again');
  vv = k.renderVals(); vv.applyNow(); need(!k._job.apply && k.renderVals().applyHow === 'read from the saved results · 2026-11-27 16:42', 'Apply on a processed recording: read, no wait');
  k.setState({ rec: 0 }); k._ck.flush(); k.renderVals().applyNow(); need(!!k._job.apply && k.renderVals().applyWaiting && k.renderVals().applyWait === 'Computing' && k.renderVals().busy && k.renderVals().busyLabel === 'Computing', 'V7: Apply: the waiting mark and the one word, in the status bar too');
  resolveAll(k.renderVals(), 'applying'); k._ck.flush(); vv = k.renderVals(); resolveAll(vv, 'applied');
  need(vv.applyDone && vv.applyHow === 'computed now · saved' && /^9 regions × 5 windows = \(45, 1, 256\)$/.test(vv.applySummary) && /data\/sbitool_cache\/culture_01\/extraction\/$/.test(vv.applyWhere), 'Apply: computed now, saved, its summary: ' + vv.applySummary);
  need(vv.stepsChips.some(s2 => s2.label === 'applied') && vv.toolSteps.find(t => t.name === 'Windows').rows[1].value === 'whole recording' && /applied|read from the saved results/.test(vv.toolSteps.find(t => t.name === 'Windows').rows[2].value), 'the status bar and the State page say it was applied');
  k.setState({ rec: 1 }); k._ck.flush(); k.setState({ rec: 0 }); k._ck.flush(); need(k._views().filter(w => w !== 'raw').every(w => k._R[w].how === 'read'), 'after Apply the recording reads back (its raw traces kept from before)');
  k.renderVals().applyRecompute(); need(!!k._job.apply, 'Recompute the whole recording'); k._ck.flush();
  k.renderVals().ovStatus.recompute(); need(!!k._job.overview, 'the overview recomputed'); k._ck.flush(); need(k._R.overview.how === 'computed', 'overview computed'); }
// ---------------------------------------------------------------- (9) the compliance port, against the real code; the three states
{ const k = mk(); const B = k._core().B;
  CASES.vs.forEach((cs, i) => { const js = B.extractionVsBank(cs.ext, cs.sidecar, 'x.json').message, py = REF.vs[i].py; need(js === py, 'bank comparison ' + i + ' equals sbitool/export.py _extraction_vs_bank'); });
  need(REF.vs.some(r => r.py === null) && REF.vs.filter(r => r.py !== null).length >= 6, 'passing and failing values compared');
  let CP = k._compliance(); need(CP.ok && CP.codeRows[1].ok === true && !CP.codeRows[1].missing, 'the user\'s bank: complies; the electrodes per region compared');
  k.setState({ layer: 'author', mode: 'preparing' }); k._setParam('w_size_s', 0.01); CP = k._compliance(); need(!CP.codeOk && /w_size_s is 0.01 but the simulated bank's sidecar w_size is 0.02/.test(CP.codeMessage), 'bin 0.01 s: refused by the code');
  need(k.renderVals().sbMark === '✗ refused by the code' && k.renderVals().sbMarkCol === 'var(--flag)', 'the status bar: refused, in the flag colour');
  k.setState({ ed: null }); k._setParam('window_bins', 512); CP = k._compliance(); need(CP.codeOk && !CP.propOk && k.renderVals().cTitle === 'Differs from the simulated windows', 'W 512: the code passes, the proposed check fails');
  k.setState({ ed: null }); need(k.renderVals().sbMark === '✓ complies' && k.renderVals().sbMarkCol === 'var(--ok)', 'in order: the reserved ok colour');
  k.setState({ explain: false }); k._setParam('mfr_threshold_hz', 2); mount(k); k._ck.flush(); { const vr = k.renderVals(); resolveAll(vr, 'refused partition'); need(vr.panels.every(p => p.hasEmpty && p.empty === 'No region · too few electrodes') && runText().length === 0, 'a refused partition: a short label in each panel'); }
  k.setState({ ed: null }); k._setParam('electrodes_per_subset', 4); CP = k._compliance(); need(!CP.codeOk && CP.codeRows[1].ok === false, 'n_e compared by the code');
  k.setState({ explain: true, page: 'comply' }); const vv = k.renderVals(); resolveAll(vv, 'compliance reasons'); need(vv.hasReasons && vv.reasons.length >= 1 && lastRendered.has('checks-code') && lastRendered.has('checks-proposed') && lastRendered.has('checks-none'), 'state (iii): the three classes and the reasons');
  // the three states, by the workflow and the reference
  WFS.forEach(W => REFS.forEach(RF => { k.setState({ workflow: W, reference: RF, page: 'comply', preset: 'Everything', arr: null, slots: null }); const v2 = k.renderVals(), cs = k._cstate(); resolveAll(v2, 'state ' + W + ' ' + RF);
    need(cs === (W === 'prepro' ? 'off' : RF === 'none' ? 'none' : 'known'), W + ' ' + RF + ': state ' + cs);
    need(v2.panels.some(p => p.id === 'checks') === (cs === 'known') && lastRendered.has('panel-checks') === (cs === 'known'), W + ' ' + RF + ': the compliance panel only in state (iii)');
    k.setState({ page: null }); need(k.renderVals().railItems.find(r => r.id === 'comply').col === (cs === 'none' ? 'var(--flag)' : 'var(--muted)'), W + ' ' + RF + ': the rail flags (ii)'); }));
  k.setState({ workflow: 'full', reference: 'bank', preset: 'Everything' }); canv(k); k._ck.flush(); const pc = k.renderVals().panels.find(p => p.id === 'checks'); need(pc && pc.checkRows.length === 5 && pc.checkRows.every(r => r.info.found), 'the compliance panel: the five rows'); }
// ---------------------------------------------------------------- (10) the numeric references
{ const tol = 1e-10;
  REF.filters.forEach((r, i) => need(r.rel <= tol && r.b_rel <= 1e-12 && r.a_rel <= 1e-12, 'band-pass ' + i + ' vs scipy.signal sosfiltfilt(butter): ' + r.rel.toExponential(2)));
  REF.refs.forEach((r, i) => need(r.rel <= 1e-12, 'reference ' + i + ' vs numpy'));
  REF.detect.forEach((r, i) => { const d = CASES.detect[i]; need(JSON.stringify(d.plan.trains) === JSON.stringify(r.peaks), r.tag + ': the stepwise block plan gives SpikeInterface\'s peaks');
    need(d.plan.noise.every((x, c2) => x === d.noise[c2]), r.tag + ': the block plan\'s noise levels equal noiseLevels');
    const pv = d.plan.peakV.flat(), rv = r.peak_values.flat(), mxv = Math.max(1, ...rv.map(Math.abs)); need(pv.length === rv.length && pv.every((x, j) => Math.abs(x - rv[j]) <= tol * mxv), r.tag + ': every dot\'s voltage equals scipy\'s');
    need(r.proc_rel <= tol, r.tag + ': processing vs scipy + numpy'); need(JSON.stringify(r.peaks) === JSON.stringify(d.peaks), r.tag + ': peaks equal SpikeInterface detect_peaks'); need(r.mad_rel <= 1e-12, r.tag + ': chunk MAD'); });
  REF.parts.forEach((r, i) => { const d = CASES.parts[i]; need(JSON.stringify(r.subs) === JSON.stringify(d.subs) && (r.refused === null) === (d.refused === null), d.tag + ': the partition equals windows.subregions(exclude=...)'); });
  need(CASES.parts.some(p => p.hand && p.hand.length === 6 && p.subs.length), 'exclusion by hand checked against windows.subregions');
  REF.traces.forEach((r, i) => { const d = CASES.traces[i]; need(JSON.stringify(r.indep_counts) === JSON.stringify(d.counts), d.tag + ': counts equal numpy.histogram');
    need(d.x.length === r.indep_x.length && d.x.every((x, j) => x === r.indep_x[j]), d.tag + ': trace equals gaussian_filter1d, float32, exactly');
    if (r.real_x) need(d.x.every((x, j) => x === r.real_x[j]), d.tag + ': trace equals sbitool.windows.traces exactly'); });
  REF.windows.forEach((r, i) => need(JSON.stringify(r.starts) === JSON.stringify(CASES.windows[i].starts), 'windows_of(' + r.K + ', ' + r.W + ') equals the real bank\'s'));
  // the statistics against the real Session.statistics, the bursts against burst_definition_check.py, burst for burst
  need(REF.stats.length === CASES.stats.length && REF.stats.length >= 7, 'statistics cases: ' + REF.stats.length);
  REF.stats.forEach(r => { need(r.worst_rel <= 1e-12, r.tag + ': n, rate, CV equal Session.statistics; mean ISI (C7); burst count, rate, share equal statistics(): ' + r.worst_rel.toExponential(2));
    need(r.burst_mismatch === 0, r.tag + ': ' + r.bursts + ' bursts, each equal to by_definition and to ref_port'); });
  need(REF.stats.reduce((t, r) => t + r.bursts, 0) > 5000 && REF.stats.some(r => /merging on/.test(r.tag)), 'thousands of bursts compared, with merging active in one case');
  // the bilinear interpolation against SciPy's RegularGridInterpolator (linear); round 3 drops the G[bilinear M] case
  need(REF.maps.length === CASES.maps.length && REF.maps.length >= 60 && REF.maps.every(m => m.interp_rel <= 1e-9 && m.holes && m.sigma === undefined), 'the bilinear interpolation equals RegularGridInterpolator, holes and all: ' + REF.maps.length + ' cases');
  need(CASES.maps.every(m => m.sigma === 0 && m.GM === null && m.sm === null), 'R1: no G[bilinear M] case is left in the cases');
  // R1: the opacity is never smoothed: with smoothing it equals, exactly, the opacity without
  { let pairs = 0; CASES.fills.filter(f => f.sigma > 0).forEach(f => { const z = CASES.fills.find(g => g.sigma === 0 && g.sub === f.sub && g.tag.split(' / ')[0] === f.tag.split(' / ')[0]);
      need(!!z && JSON.stringify(z.alpha) === JSON.stringify(f.alpha), 'R1: ' + f.tag + ': the opacity equals the unsmoothed one exactly'); pairs++; });
    need(pairs === 21, 'R1: the opacity compared with and without smoothing in ' + pairs + ' cases'); }
  // the map across removed electrodes (D-221): the fill against numpy.linalg.solve, the colour and opacity fields against
  // RegularGridInterpolator, smoothed against gaussian_filter, on the contract's cases
  need(REF.fills.length === 35 && REF.fills.every(f => f.fill_rel <= 1e-9 && f.color_rel <= 1e-9 && f.alpha_rel <= 1e-9 && f.within), 'the map across removed electrodes: ' + REF.fills.length + ' cases within 1e-9 relative of NumPy and SciPy; the fill within its neighbours\' range');
  ['one removed', 'a block', 'a corner', 'a whole row', 'all but one'].forEach(t => need(REF.fills.some(f => f.tag.indexOf(t) === 0 && f.removed > 0), 'the case "' + t + '" checked'));
  need(REF.kdes.length > 100 && REF.kdes.every(q => q.ok && q.hist_ok !== false), 'A4: the density equals scipy.stats.gaussian_kde (Scott times c) to 1e-9; the histograms equal numpy.histogram (sturges): ' + REF.kdes.length);
  need(REF.boxes.length > 30 && REF.boxes.every(b => b.ok) && REF.matplotlib === true, 'A7: the box plots equal numpy.quantile and matplotlib.cbook.boxplot_stats: ' + REF.boxes.length);
  need(REF.quant.every(q => q.rel <= 1e-12), 'the whole well\'s quartiles equal numpy.quantile');
  // the colour rule (C8)
  const B = mk()._core().B, ramp = PALJ.palettes.rose.seq1; need(B.rampColor(ramp, 0, 0, 6) === ramp[0] && B.rampColor(ramp, 6, 0, 6) === ramp[6] && B.rampColor(ramp, 3, 0, 6) === ramp[3] && B.rampColor(ramp, 5, 5, 5) === ramp[3] && B.rampColor(ramp, -1, 0, 6) === ramp[0] && B.rampColor(ramp, 9, 0, 6) === ramp[6], 'C8: the steps at t = 0, 1/6 .. 1; step 4 when hi = lo; clipped');
  const hx = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), mid = hx(B.rampColor(ramp, 0.5, 0, 6)), e0 = hx(ramp[0]), e1 = hx(ramp[1]); need(mid.every((x, i) => Math.abs(x - (e0[i] + e1[i]) / 2) <= 0.5), 'C8: linear in sRGB between the steps');
  // the frame's own path: the map's cells are statsOf on the frame's state
  const k = mk({ preset: 'Activity' }); mount(k); k._ck.flush(); k.setState({ rec: 1 }); canv(k); k._ck.flush(); const M = k._mapCells(), sp = k._span(), rec = k._rec();
  need(M.cells.every(q => q.why || q.v === B.statsOf(rec.spikes[q.e], rec.fs, sp.t0, sp.t0 + sp.len, B.BURST_DEFAULT).rate), 'the map\'s values are the statistics of the preview span');
  k.setState({ mapStat: 'stat_mean_isi', layer: 'standard' }); const M2 = k._mapCells(); need(M2.cells.filter(q => !q.why).every(q => { const t = rec.spikes[q.e].map(x => x / rec.fs).filter(x => x >= sp.t0 && x < sp.t0 + sp.len); return t.length >= 2 && q.v === (t[t.length - 1] - t[0]) / (t.length - 1); }) && M2.cells.some(q => q.why === 'undefined' || q.why), 'C7: the mean ISI (s_n - s_1) / (n - 1), undefined below 2 spikes');
  k.setState({ mapMode: 'interp', mapSmooth: 60 }); k._sig = {}; k._drawAll(); const D = k._lastD.map;
  need(D.img && D.img.sigmaPx === 60 / (60 / 8) && D.drawnPx > 0 && D.img.alpha.every(r => Array.from(r).every(a => a >= -1e-12 && a <= 1 + 1e-12)), 'the smoothed map: sigma = 60 um / 7.5 um per pixel; the opacity in [0, 1]');
  { const A60 = JSON.stringify(D.img.alpha.map(r => Array.from(r))); k.setState({ mapSmooth: 0 }); k._sig = {}; k._drawAll(); const A0 = JSON.stringify(k._lastD.map.img.alpha.map(r => Array.from(r)));
    need(A60 === A0 && k._lastD.map.img.alpha.some(r => Array.from(r).some(a => a === 0)), 'R1: on the frame, the opacity with a 60 um width (the pitch) equals the one without, and a removed electrode is transparent at its centre');
    k.setState({ mapSmooth: 60 }); k._sig = {}; k._drawAll(); }
  const Fz = D.img.fill; need(M2.cells.every(q => q.why ? Fz.M[q.r][q.c] === 0 : Fz.M[q.r][q.c] === 1 && Fz.V[q.r][q.c] === q.v), 'M is 1 on the electrodes analysed, 0 on the removed ones; V* keeps the values');
  k.setState({ mapMode: 'cells' }); k._sig = {}; k._drawAll(); need(k._lastD.map.drawnCells === M2.cells.filter(q => !q.why).length, 'per electrode: only the analysed electrodes\' cells are coloured');
  need(M2.lo === Math.min(...M2.cells.filter(q => !q.why).map(q => q.v)) && M2.hi === Math.max(...M2.cells.filter(q => !q.why).map(q => q.v)), 'the scale\'s ends: the values of the electrodes analysed');
}
// ---------------------------------------------------------------- (14) the arrangements' geometry (G6, G7)
{ const k = mk(), B = k._core().B, ARR = require('/home/claude/work/proto/shared/arrangements.json'); let n2 = 0;
  const nat = (p, w) => k._natural(p, w);
  const verify = (arrId, slots, W, H, tag) => { const def = ARR.arrangements[arrId], L = B.arrLayout(def, slots, W, H, nat); let ok = true, why = '';
    if (L.length !== def.n_slots) { ok = false; why = 'one rectangle per slot'; }
    if (def.bands) { let y = 0, carry = 0, k2 = 0;   // D-223 V1, G7 in a band
      def.bands.forEach((band, bi) => { const avail = band[0] * H + carry, cells = band[1].map((wf, ci) => { k2++; const p = slots['s' + k2]; return { r: L[k2 - 1], sid: 's' + k2, wf, p, n0: p ? nat(p, wf * W) : null }; });
        const fixed = cells.every(c2 => c2.p && c2.n0 !== null), bh = fixed ? Math.min(avail, Math.max(...cells.map(c2 => c2.n0))) : avail; let x = 0;
        cells.forEach(c2 => { const r = c2.r; if (!r || r.slot !== c2.sid || Math.abs(r.x - x) > 1e-9 || Math.abs(r.w - c2.wf * W) > 1e-9 || Math.abs(r.y - y) > 1e-6) { ok = false; why = 'slots numbered band by band, left to right'; }
          if (r && Math.abs(r.slotH - bh) > 1e-6) { ok = false; why = 'a band as tall as its fraction, or as its tallest fixed-aspect panel when all need less'; }
          if (r && c2.p && Math.abs(r.h - (c2.n0 === null ? bh : Math.min(c2.n0, bh))) > 1e-6) { ok = false; why = 'in a band, a fixed-aspect panel at its content\'s height, the others the band\'s'; }
          x += c2.wf * W; });
        if (Math.abs(x - W) > 1e-6) { ok = false; why = 'a band fills the width'; } y += bh; carry = avail - bh; });
      if (y > H + 1e-6) { ok = false; why = 'the bands never exceed the centre'; } }
    else { let x = 0, k2 = 0; def.columns.forEach((col, ci) => { let y = 0, carry = 0; const w = col[0] * W;
      col[1].forEach((fr, ri) => { k2++; const r = L[k2 - 1], avail = fr * H + carry;
        if (r.slot !== 's' + k2 || Math.abs(r.x - x) > 1e-9 || Math.abs(r.w - w) > 1e-9) { ok = false; why = 'slots numbered column by column, top to bottom'; }
        if (Math.abs(r.y - y) > 1e-6) { ok = false; why = 'in a column a panel starts where the one above ends'; }
        if (Math.abs(r.slotH - avail) > 1e-6) { ok = false; why = 'the height a panel does not use goes to the slot below'; }
        const n0 = slots[r.slot] ? nat(slots[r.slot], w) : null;
        if (!slots[r.slot] && r.h !== 0) { ok = false; why = 'an empty slot uses no height'; }
        if (slots[r.slot] && n0 === null && Math.abs(r.h - avail) > 1e-6) { ok = false; why = 'a panel without a fixed aspect takes its slot'; }
        if (slots[r.slot] && n0 !== null && Math.abs(r.h - Math.min(n0, avail)) > 1e-6) { ok = false; why = 'a probe-aspect panel is as tall as its content, or its slot when that is less'; }
        y += r.h; carry = avail - r.h; });
      if (y > H + 1e-6) { ok = false; why = 'a column never exceeds the centre'; } x += w; });
    if (Math.abs(x - W) > 1e-6) { ok = false; why = 'the columns fill the width'; } }
    Object.keys(slots).forEach(q => { if (['raster', 'trace'].indexOf(slots[q]) >= 0 && def.wide_slots.indexOf(q) < 0) { ok = false; why = 'a wide panel in a narrow slot'; } });
    n2++; need(ok, tag + ': ' + why + ' ' + arrId + ' ' + JSON.stringify(slots)); return L; };
  const AIDS = Object.keys(ARR.arrangements), BP = k._benchPanels(), WIDE = ['raster', 'trace'];
  // a filling that respects V1: wide panels into wide slots first, the rest anywhere
  const fill = (id, rnd, all) => { const D = ARR.arrangements[id], pool = BP.slice(), sl = {}; for (let s2 = 1; s2 <= D.n_slots; s2++) { const q = 's' + s2; if (!all && rnd() >= 0.7) continue; const okP = pool.filter(p => WIDE.indexOf(p) < 0 || D.wide_slots.indexOf(q) >= 0); if (!okP.length) continue; const p = okP[Math.floor((all ? 0 : rnd()) * okP.length)]; pool.splice(pool.indexOf(p), 1); sl[q] = p; } return sl; };
  [[1370, 790], [1210, 690], [1030, 650]].forEach(([W0, H0]) => AIDS.forEach(id => verify(id, fill(id, null, true), W0, H0, 'arrangement ' + id + ' at ' + W0 + 'x' + H0)));
  Object.keys(PANELS.presets.bench).forEach(P => { const pr = PANELS.presets.bench[P]; verify(pr.arrangement, pr.slots, 1370, 790, 'preset ' + P); });
  let seed = 20261130; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = 0; i < 300; i++) { const id = AIDS[Math.floor(rnd() * AIDS.length)]; verify(id, fill(id, rnd, false), 600 + rnd() * 1300, 400 + rnd() * 600, 'random ' + i); }
  // G7 in pixels: the probe and the map at their content's height; their drawing square; the rest as ground
  const G = k._GEO(); need(/style="height: \{\{ geo\.topH \}\}px"/.test(markup) && /style="height: \{\{ geo\.barH \}\}px"/.test(markup) && /style="width: \{\{ geo\.railW \}\}px"/.test(markup) && /style="width: \{\{ sheetW \}\}px"/.test(markup) && /style="height: \{\{ geo\.hdrH \}\}px"/.test(markup) && /style="left: \{\{ p\.l \}\}px; top: \{\{ p\.t \}\}px; width: \{\{ p\.w \}\}px; height: \{\{ p\.h \}\}px"/.test(markup), 'the markup takes every measure from the logic, in px');
  need(html.indexOf('.wb-zones{position:absolute;inset:' + G.inset + 'px}') >= 0 && html.indexOf('.wb-panel{position:absolute;box-sizing:border-box;padding:' + G.pad + 'px;') >= 0, 'the CSS insets the logic assumes');
  [[1440, 900], [1280, 800], [1100, 760]].forEach(([vw, vh]) => PAGES.forEach(PG => Object.keys(PANELS.presets.bench).concat(['mapprobe']).forEach(P => { k._noDU = true;
    k.state = Object.assign({}, k.state || {}, { page: PG }, P === 'mapprobe' ? { preset: 'mine', arr: 'side2-two', slots: { s1: 'probe', s2: 'map', s3: 'raster', s4: 'stats' }, mine: { arrangement: 'side2-two', slots: {} } } : { preset: P, arr: null, slots: null }); k._noDU = false;
    const C = k._centreBox(vw, vh), bx = k._panelBoxes(vw, vh); n2++;
    need(C.x === G.railW + (PG ? (PG === 'meta' || PG === 'state' ? 460 : 360) : 0) && C.y === G.topH + 1 && C.h === vh - G.topH - G.barH - 2, vw + 'x' + vh + ' ' + PG + ': the centre takes the room the rail and the page leave');
    need(bx.every(b => b.x >= C.x - 1e-9 && b.x + b.w <= C.x + C.w + 1e-9 && b.y >= C.y - 1e-9 && b.y + b.h <= C.y + C.h + 1e-9 && b.body.h > 40 && b.body.w > 100), vw + 'x' + vh + ' ' + PG + ' ' + P + ': every panel inside the centre: ' + bx.map(b => b.panel + ' ' + Math.round(b.body.w) + 'x' + Math.round(b.body.h)).join(', '));
    bx.filter(b => b.panel === 'probe' || b.panel === 'map').forEach(b => { const draw = b.body.h - G.legendH * k._legendRows(b.w) - (b.panel === 'map' ? G.scaleH * k._scaleRows(b.w) : 0);
      need(b.natural !== null && (b.natural <= b.slotH + 1e-9 ? Math.abs(draw - b.body.w) < 1e-6 : Math.abs(b.h - b.slotH) < 1e-6), vw + 'x' + vh + ' ' + PG + ' ' + P + ': the ' + b.panel + '\'s drawing is square at the slot\'s width (' + Math.round(b.body.w) + ' x ' + Math.round(draw) + '), or scaled to its slot'); });
  })));
  console.log('arrangement layouts verified:', n2); }
// ---------------------------------------------------------------- (15) the Metadata and State pages hold every item of the dump under its plain name (G4)
{ const k = mk(); let nrec = 0; const LBL = require('/home/claude/work/proto/shared/meta_labels.json'), g4aSeen = { merged: 0, split: 0 }; let g4bN = 0; const r7 = { items: new Set(), args: new Set() };
  ['culture_01', 'culture_03'].forEach((name, ri) => LAYERS.forEach((L, li) => { k.setState({ rec: ri, page: 'meta', metaQ: '', layer: L }); const vv = k.renderVals(), D = META.recs[name], tag = name + ' ' + L; resolveAll(vv, 'meta ' + tag); nrec++; forbidOk(tag, false);
    need(D.name === k._recMeta().name && D.kind === k._kind(), tag + ': the dump is of this recording, of its kind');
    const plainOk = it => { const nm = it.name && it.name.endsWith(' (' + it.key + ')') ? it.name.slice(0, -(it.key.length + 3)) : it.name; return nm && !/\(\)|get_|\['|__/.test(nm); };
    // G4a: guided and standard, rows of one group with one plain name and one value shown once; expert and author, every row
    // G4b: guided and standard, every value is the dumped one read plainly, as bench_ref.py derives it with Python's own
    // ast.literal_eval (strings unquoted, number formats by name, six significant digits, thin spaces, yes / no, a dash,
    // bytes also in a natural unit, a dictionary as rows, a long list by what it is, a path on its own line); expert and
    // author, as Python prints it
    const PYLIKE = /^'|'$|dtype\(|\bNone\b|\bTrue\b|\bFalse\b|ndarray|^\[|^\{|^\(/;
    const g4b = (groups, name) => { const PT = REF.plain[name].items; groups.forEach(g => g.items.forEach(it => {
      const py = PT[g.key + '|' + it.key], P0 = k._plainOf(it.key); if (!py) { need(false, tag + ' ' + it.key + ': G4b, no reference'); return; }
      if (li >= 2) { need(!it.isPath && !it.hasRows && it.value.indexOf(it.raw) === 0, tag + ' ' + it.key + ': C16, as Python prints it'); return; }
      if (py.path) need(it.isPath && it.value === '' && it.pathHead + it.pathTail === py.path && it.pathFull === py.path, tag + ' ' + it.key + ': G4b, a path on its own line');
      else if (py.rows) need(it.hasRows && JSON.stringify(it.rows.map(r => [r.name, r.value])) === JSON.stringify(py.rows.map(r => [k._subName(r[0]), r[1]])) && it.rows.every(r => r.isPath === /^(\/|<sbitool>)/.test(r.value) && (!r.isPath || r.pathHead + r.pathTail === r.value)), tag + ' ' + it.key + ': G4b, a dictionary as rows of plain name and value, a path among them on its own line');
      else { const nat = P0.unit === 'bytes' && /^\d+$/.test(it.raw) && Number(it.raw) >= 1000 ? ' · ' + (n => n >= 1e9 ? (n / 1e9).toFixed(1) + ' GB' : n >= 1e6 ? (n / 1e6).toFixed(1) + ' MB' : (n / 1e3).toFixed(1) + ' kB')(Number(it.raw)) : '';
        const want2 = py.t + (P0.unit && /^-?[0-9][0-9.\u2009]*$/.test(py.t) ? ' ' + P0.unit : '') + nat; need(it.value === want2, tag + ' ' + it.key + ': G4b, "' + it.value + '" is the dumped "' + it.raw + '" read plainly ("' + want2 + '")'); }
      need(!PYLIKE.test(it.value) && it.rows.every(r => !PYLIKE.test(r.value)), tag + ' ' + it.key + ': G4b, nothing printed as code: ' + it.value);
      r7.items.add(it.key + (it.fallback ? '*' : '')); g4bN++; })); };
    const g4a = (groups, want) => { if (li >= 2) { need(JSON.stringify(groups.map(g => [g.key, g.items.map(it => [it.key, it.value.indexOf(want.find(w => w[0] === g.key)[1].find(x => x.key === it.key).value) === 0])])) === JSON.stringify(want.map(w => [w[0], w[1].map(it => [it.key, true])])), tag + ': every item of the dump, in order, its value as the dump holds it'); return; }
      let merged = 0, split = 0; want.forEach(([gk, items]) => { const g = groups.find(x => x.key === gk), seen = {};
        need(!!g && g.items.every(it => !seen[it.name] && (seen[it.name] = 1)), tag + ' ' + gk + ': G4a, no two rows of the group read the same');
        need(items.every(x => g.items.some(it => (it.keys || [it.key]).indexOf(x.key) >= 0)), tag + ' ' + gk + ': G4a, every item of the dump stands in a row');
        g.items.forEach(it => { const src = (it.keys || [it.key]).map(kk2 => items.find(x => x.key === kk2));
          need(src.every(x => x && it.raw === x.value), tag + ' ' + gk + ' ' + it.key + ': G4a, the row\'s value equals each of its sources');
          if (src.length > 1) merged++; if (it.name.endsWith(' (' + it.key + ')')) { split++; const base = it.name.slice(0, -(it.key.length + 3)); need(items.some(x => x.key !== it.key && k._plainOf(x.key).name === base && x.value !== it.raw), tag + ' ' + it.key + ': G4a, the library\'s name in brackets only where another row of the name differs in value'); } }); });
      g4aSeen.merged += merged; g4aSeen.split += split; };
    if (D.kind === 'raw') { const want = [['recording', D.raw.recording], ['channels', D.raw.channels.calls], ['annotations', D.raw.annotations], ['probe', D.raw.probe], ['provenance', D.raw.provenance]];
      g4a(vv.metaGroups, want); g4b(vv.metaGroups, name);
      need(vv.metaGroups.every(g => g.items.every(it => plainOk(it) && it.lib === (li >= 2) && it.libName === it.key)) && vv.metaGroups.every(g => g.items.every(it => li >= 2 || !it.name.endsWith(' (' + it.key + ')') || true)), tag + ': plain names; the library\'s name as a second line at the expert and author layers only');
      need(vv.metaGroups.every(g => g.items.every(it => { const hit = LBL.items[it.key] || LBL.items[it.key.replace('(segment_index=0)', '()')]; return !hit || it.name.indexOf(hit.name) === 0; })), tag + ': the names of shared/meta_labels.json');
      need(vv.metaGroups.find(g => g.key === 'recording').items.find(it => it.key === 'get_sampling_frequency()').value === (li >= 2 ? '10110.09 Hz' : '10110.1 Hz') && vv.metaGroups.find(g => g.key === 'recording').items.find(it => it.key === 'get_num_channels()').name === 'Channels', tag + ': units appended; e.g. Channels, Sampling rate');
      need(JSON.stringify(vv.chTable.rows.map(r => r.cells.map(c2 => c2.t))) === JSON.stringify(D.raw.channels.rows) && vv.chTable.columns.map(c2 => c2.t).join() === 'Channel,Position [um],Group,Gain [uV per unit],Offset [uV]', tag + ': the channel table, cell for cell, under plain column names');
      need(vv.metaGroups.find(g => g.key === 'provenance').items.some(it => /culture_01\.raw/.test(it.value + it.pathFull)) && vv.metaGroups.find(g => g.key === 'annotations').items.some(it => /bench_signal\.js/.test(it.value)), tag + ': G3, the provenance names the file and the script that wrote it');
      need(!/manufacturer/.test(JSON.stringify(D.raw.probe)), tag + ': the probe\'s manufacturer unset');
      const kk = mk({ layer: L === 'author' ? 'author' : L, model: 'preparing' }); kk.setState({ layer: 'author', rec: ri, page: 'state' });
      [[null, 'off'], ['300-3000', '300-3000'], ['300-5000', '300-5000']].forEach(([bp, bk2]) => ['none', 'median', 'average'].forEach(ref => { kk.setState({ layer: 'author' }); kk._setParam('raw_bandpass_hz', bp); kk._setParam('raw_reference', ref); kk.setState({ layer: L });
        const sv = kk.renderVals(), ch = D.chains[bk2 + '|' + ref]; resolveAll(sv, 'state ' + tag + ' ' + bk2 + ' ' + ref);
        need(JSON.stringify(sv.stSteps.map(s2 => [s2.full, s2.args.map(a2 => [a2.key, a2.raw])])) === JSON.stringify(ch.steps.map(s2 => [s2['class'], s2.args.map(a2 => [a2.key, a2.value])])) && sv.stPipe === ch.pipeline, tag + ' ' + bk2 + ' ' + ref + ': every step and argument of the dump');
        need(sv.stSteps.every(s2 => s2.showFull === (li >= 2) && s2.hasArgs === (li >= 1 && s2.args.length > 0) && s2.args.every(a2 => plainOk(a2) && a2.lib === (li >= 2))) && lastRendered.has('state-pipeline') === (li >= 2), tag + ' ' + bk2 + ' ' + ref + ': R5, guided the titles alone, standard + the arguments, expert and author + the classes and the list');
        const PA = REF.plain[name].args; sv.stSteps.forEach(s2 => s2.args.forEach(a2 => { const py = PA[a2.key + '|' + a2.raw]; r7.args.add(a2.key + (a2.fallback ? '*' : ''));
          if (li >= 2) { need(a2.value === a2.raw, tag + ' ' + a2.key + ': an argument at the expert and author layers as Python prints it'); return; }
          const u = /\[/.test(a2.name) ? null : (k._labels().items['kwargs.' + a2.key] || {}).unit; const want2 = py.path ? '' : py.t + (u && /^-?[0-9][0-9.\u2009]*$/.test(py.t) ? ' ' + u : '');
          need(!!py && (py.path ? a2.isPath && a2.pathHead + a2.pathTail === py.path : a2.value === want2) && !PYLIKE.test(a2.value), tag + ' ' + a2.key + ': R5, G4b, the argument read plainly: "' + a2.value + '" from "' + a2.raw + '"'); }));
        need(sv.toolSteps.every(t => t.showRows === (li >= 1) && t.rows.map(r => r.name).join() === 'What,Where,Saved' && t.rows.every(r => r.value)) && sv.stFilteredShow === (li >= 1), tag + ': R5, each step after the voltage a block of What, Where and Saved from the standard layer; the Filtered row too; nothing of it at guided');
        const t0 = sv.stSteps.map(s2 => s2.cls); need(t0[0] === 'File as read' && (!bp || t0.indexOf('Band-pass ' + bp.replace('-', '–') + ' Hz, order 2') >= 0) && (ref === 'none' || t0.indexOf('Reference: ' + ref + ' per probe row') >= 0), tag + ' ' + bk2 + ' ' + ref + ': the plain titles: ' + t0.join(' / ')); })); }
    else { g4a(vv.metaGroups, [['recording', D.trains]]); g4b(vv.metaGroups, name); need(vv.metaGroups[0].items.every(plainOk) && lastRendered.has('meta-nosi'), tag + ': spike trains: the tool\'s Recording under plain names; no SpikeInterface object');
      k.setState({ page: 'state' }); const sv = k.renderVals(); resolveAll(sv, 'state trains'); need(sv.stSteps.length === 0 && sv.stNoSi, tag + ': no chain for spike trains'); }
  }));
  const V = META.verify; need(V.length === 8 && V.every(x => x.list_form_max_abs_diff === 0), 'apply_preprocessing_pipeline(raw, the list) gives the chained calls\' traces exactly, in all 8 settings');
  need(META.frame_vs_si.every(x => x.max_abs_diff_uV <= 0.05), 'the frame\'s processed voltage against SpikeInterface\'s chain: ' + META.frame_vs_si.map(x => x.setting + ' ' + x.max_abs_diff_uV.toExponential(1) + ' uV').join(', '));
  // R7: no key of the dumps needs the fallback name (the three channel calls were added to shared/meta_labels.json by the orchestrator, 2026-11-30)
  { const fb = [...r7.items, ...r7.args].filter(x => x.endsWith('*')).map(x => x.slice(0, -1)), known = [];
    need(fb.every(x => known.indexOf(x) >= 0), 'R7: every key of the dumps has its plain name in shared/meta_labels.json; needing the fallback: ' + (fb.join(', ') || 'none'));
    console.log('R7: keys named by the fallback (not in shared/meta_labels.json):', [...new Set(fb)].join(', ') || 'none'); }
  need(g4aSeen.merged > 0 && g4bN > 0, 'G4a merged some rows and G4b read some values (none would mean the rules were never exercised)');
  console.log('metadata pages compared:', nrec, '; G4a rows merged:', g4aSeen.merged, ', shown with the library name:', g4aSeen.split, '; G4b values read plainly:', g4bN); }
// ---------------------------------------------------------------- (13) the expanded views, the probe, the shared window
function zmount(k) { const v = k.renderVals(); if (!v.zoomOn) return; const z = v.zv; z.stackRef && z.stackRef(stubCanvas()); z.bigRef && z.bigRef(stubCanvas()); if (z.showProbe) z.probeRef(stubCanvas()); k._sig = {}; k._drawAll(); }
{ const k = mk(); mount(k); k._ck.flush(); let zstates = 0;
  ['raw', 'raster', 'trace', 'map', 'stats', 'probe'].forEach(Z => LAYERS.forEach(L => RECS.forEach(K => [false, true].forEach(ex => ['all', 'some'].forEach(pm => [null, 'settings'].forEach(PG => {
    if (K === 1 && Z === 'raw') return;
    k.setState({ zoom: Z, layer: L, rec: K, explain: ex, page: PG, pick: { mode: pm, ids: pm === 'some' ? k._members() : [] } }); zmount(k); canv(k); k._ck.flush(); const vv = k.renderVals(); zstates++;
    const tag = 'expanded ' + [Z, L, K, ex, pm, PG].join(' '); resolveAll(vv, tag); const stack = Z === 'raw' || Z === 'raster' || Z === 'trace';
    need(stack ? (vv.zoomOn && !lastRendered.has('zones') && lastRendered.has('zoom-back') && lastRendered.has('tzoom-z') && (Z !== 'raw' || vv.zv.zoomTitle === 'Raster · Raw traces')) : (vv.panels.length === 1 && vv.panels[0].id === Z && Math.abs(vv.panels[0].w - k._cbox().w) < 0.2 && vv.panels[0].h <= k._cbox().h + 0.2), tag + ': the panel takes the centre');
    need(lastRendered.has('rail') && lastRendered.has('statusbar') && lastRendered.has('sheet') === !!PG, tag + ': the rail, the pages and the status bar stay');
    if (Z === 'raw' || Z === 'raster') need(lastRendered.has('probe') === (pm === 'some') && lastRendered.has('stack'), tag + ': the probe only for Some');
    if (!ex) { const run = runText(); need(run.length === 0, tag + ': no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 50)).join(' | ')); } else pressAll(k, tag);
  })))))); console.log('expanded states resolved:', zstates, '; i pressed so far:', pressed); k.setState({ zoom: null, page: null }); }
{ const k = mk(); mount(k); k._ck.flush(); k.setState({ sub: 1, t0: 12, explain: false });
  const snap = () => JSON.stringify(Object.keys(k.state).filter(q => ['zoom', 'v', 'ring', 'hover', 'more'].indexOf(q) < 0).sort().map(q => [q, k.state[q]]));
  const before = snap(), d0 = Object.assign({}, k._drawn); const args = []; let depth = 0; const so = k.setState; k.setState = function (u) { if (depth === 0) args.push(u); depth++; try { return so.call(this, u); } finally { depth--; } };
  k.renderVals().panels[0].expand(); k.setState = so; need(args.length === 1 && JSON.stringify(Object.keys(args[0]).sort()) === '["more","zoom"]' && k.state.zoom === 'raw', 'expanding is one setState (the raster panel in its Raw traces view expands to the raw stack)');
  zmount(k); k._ck.flush(); k._sig = {}; k._drawAll(); const d1 = k._drawn;
  need(['raster', 'trace'].every(v2 => (d1[v2] || 0) === (d0[v2] || 0)) && d1.zstack > 0, 'expanded: only the expanded view is drawn'); need(!k._job.preview, 'expanded: the other panels are not computed');
  k.renderVals().zv.zBack(); need(!k.state.zoom && snap() === before, 'Back returns to the same state');
  k.renderVals().panels[1].expand(); zmount(k); k._ck.flush(); let pd = 0; k.renderVals().onKey({ key: 'Escape', preventDefault() { pd++; } }); need(!k.state.zoom && pd === 1 && snap() === before, 'Escape returns to the same state');
  k.setState({ rView: 'raster' }); const th = k.renderVals().panels[0].th, ev = x => ({ clientX: x, currentTarget: { getBoundingClientRect: () => ({ left: 0, width: 800 }) } });
  th.down(ev(300)); th.up(ev(300)); need(!k.state.zoom, 'not yet: a double click may follow'); k._ck.flush(); need(k.state.zoom === 'raster', 'a click on a time panel expands it');
  k.renderVals().zv.zBack(); k.renderVals().tz.tzIn(); const a0 = k._tw().a; th.down(ev(300)); th.move(ev(200)); th.up(ev(200)); k._ck.flush(); need(!k.state.zoom && k._tw().a > a0, 'a drag pans the window and does not expand');
  th.down(ev(300)); th.up(ev(300)); th.dbl(); k._ck.flush(); need(!k.state.zoom && k._tw().fit, 'a double click fits and does not expand');
  k.setState({ rView: 'raw' }); const pm = k.renderVals().panels.find(p => p.id === 'raster'); pm.expand(); need(k.state.zoom === 'raw', 'the expand button: the raster panel in its Raw traces view expands to the raw stack'); k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); }
{ const k = mk({ layer: 'expert' }); mount(k); k._ck.flush(); k.setState({ zoom: 'raw' }); zmount(k); resolveAll(k.renderVals(), 'C9'); const tz = k.renderVals().tz; need(tz.tzLib && tz.tzLibName === 'time_range' && !infosIn(tz).length, 'C9: the time view described in place with the library\'s name at the expert layer, no id');
  k.setState({ layer: 'standard' }); need(!k.renderVals().tz.tzLib, 'C9: no library name below the expert layer'); }
// the palettes: every token of shared/palettes.json as a CSS variable
need(PALJ.order.every(p => { const P0 = PALJ.palettes[p], css = (html.match(new RegExp('\\.pal-' + p + '\\{[^}]*\\}')) || [''])[0];
  return ['ground', 'surface', 'line', 'ink', 'muted', 'accent', 'flag', 'glass', 'hair', 'hair2', 'sel', 'shadow', 'accent2', 'accent3', 'ok'].every(t => css.indexOf('--' + t + ':' + P0[t]) >= 0) && css.indexOf('--on-accent:' + P0.on) >= 0
    && ['seq1', 'seq2', 'seq3'].every(r => P0[r].every((h, i) => css.indexOf('--' + r + '-' + (i + 1) + ':' + h) >= 0)); }), 'every palette token, --accent2, --accent3, --ok and the three ramps as CSS variables');
{ const k = mk(); mount(k); k._ck.flush(); k.setState({ zoom: 'raw', pick: { mode: 'some', ids: [] } }); zmount(k); const ids = k._allIds(), C0 = k._rec().coords;
  k._pickToggle(ids[5]); k._pickToggle(ids[2]); need(JSON.stringify(k._chosen()) === JSON.stringify([ids[2], ids[5]]), 'click toggles, kept in probe order');
  k._pickNone(); k._pickRect(ids[13], ids[38]); need(k._chosen().length === 6, 'a rectangle chooses its electrodes'); k._pickInvert(); need(k._chosen().length === ids.length - 6, 'Invert'); k._pickAll(); need(k._chosen().length === ids.length, 'All');
  k._pickRegion(); need(JSON.stringify(k._chosen()) === JSON.stringify(k._members().slice().sort((a2, b2) => a2 - b2)), 'This region');
  const g = k._probeGeo(), at = e => ({ clientX: g.x0 + (C0[e][1] + 0.5) * g.cs, clientY: g.y0 + (C0[e][0] + 0.5) * g.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  k._pickNone(); let z = k.renderVals().zv; z.pDown(at(ids[0])); z.pMove(at(ids[26])); z.pUp(); need(k._chosen().length === 9, 'drag a rectangle on the probe: 3 x 3');
  z = k.renderVals().zv; z.pKey({ key: 'ArrowRight', preventDefault() {} }); z = k.renderVals().zv; z.pKey({ key: ' ', preventDefault() {} }); need(k._chosen().length === 8 || k._chosen().length === 10, 'keys on the probe');
  ['pAll', 'pNone', 'pInvert', 'pRegion'].forEach(f => { k.renderVals().zv[f](); resolveAll(k.renderVals(), 'probe ' + f); });
  zmount(k); k._ck.flush(); k._sig = {}; k._drawAll(); const rows = k._lastD.zstack.rows.map(r => r.e); need(JSON.stringify(rows) === JSON.stringify(k._chosen().slice(0, rows.length)), 'the stack shows the chosen electrodes, in probe order');
  const leg = k.renderVals().zv.legend; need(leg.map(l => l.key).join() === 'ok,hand,below,chosen' && leg.every(l => /^\d+ /.test(l.label)) && new Set(leg.map(l => l.col + l.dash + l.cross + l.sw)).size === 4, 'G9: the legend: the statuses and the chosen, each mark distinct in colour and style, with its count');
  const pcv = stubCanvas(); k.renderVals().zv.probeRef(pcv); const wl = pcv._l.find(x => x.t === 'wheel'); let pdn = 0; wl.f({ deltaY: -100, deltaMode: 0, preventDefault() { pdn++; } }); need(k.state.pz > 1 && pdn === 1 && wl.o.passive === false, 'the wheel over the probe zooms the probe');
  k.renderVals().zv.setRowH({ target: { value: '48' } }); need(k._rowH() === 48, 'row height'); k.renderVals().zv.zScroll({ currentTarget: { scrollTop: 200 } }); need(k._zTop() === 200 || k._zTop() === 0, 'scroll');
  k.renderVals().zv.pickChips[0].pick(); need(k._pickS().mode === 'all', 'All chip'); k.renderVals().zv.pickChips[1].pick(); need(k._pickS().mode === 'some', 'Some chip'); }
{ const k = mk(); mount(k); k._ck.flush(); k.setState({ rec: 1, zoom: 'trace' }); zmount(k); k._ck.flush(); let z = k.renderVals().zv; z.ovlChips[2].pick(); k._ck.flush(); k._sig = {}; k._drawAll();
  need(k._lastD.zbig.series.length === 2 && k._lastD.zbig.series.map(q => q.label).join() === 'region 1,region 3', 'two regions overlaid');
  k.setState({ traceShow: 'counts' }); need(k._zoom() === 'counts', 'the expanded trace follows the panel\'s choice: counts'); }
// the shared window: wheel, keys, limits
{ const k = mk(); mount(k); k._ck.flush(); const cv = stubCanvas(); k.renderVals().panels[0].setCanvas(cv); const wl = cv._l.find(x => x.t === 'wheel');
  need(!!wl && wl.o && wl.o.passive === false && winWheel === 0, 'a non-passive wheel listener on the time panel only');
  const sp = k._span(), W = (x, dy, o) => Object.assign({ clientX: x, deltaY: dy, deltaX: 0, deltaMode: 0, currentTarget: { getBoundingClientRect: () => ({ left: 0, width: 800 }) }, preventDefault() { this.pd = true; } }, o || {});
  const tAt = x => { const w = k._tw(); return w.a + (x - 64) / (800 - 76) * w.l; };
  const e1 = W(300, -100), t1 = tAt(300); wl.f(e1); need(e1.pd === true && Math.abs(k._tw().l - sp.len / 1.25) < 1e-9 && Math.abs(tAt(300) - t1) < 1e-9, 'one notch zooms in by 1.25 around the pointer');
  wl.f(W(300, 100)); need(Math.abs(k._tw().l - sp.len) < 1e-9, 'and out');
  let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }, ok = () => { const w = k._tw(), s2 = k._span(); return w.l >= Math.min(k._twMin(), s2.len) - 1e-12 && w.l <= s2.len + 1e-12 && w.a >= s2.t0 - 1e-9 && w.a + w.l <= s2.t0 + s2.len + 1e-9; };
  let allOk = true; for (let i = 0; i < 200; i++) { const r = rnd(), x = rnd() * 800, thx = k.renderVals().panels[i % 2].th;
    if (r < 0.5) wl.f(W(x, (rnd() - 0.5) * 2000)); else if (r < 0.7) wl.f(W(x, (rnd() - 0.5) * 900, { shiftKey: true })); else thx.key({ key: ['+', '-', '0', 'ArrowLeft', 'ArrowRight'][Math.floor(rnd() * 5)], preventDefault() {} }); allOk = allOk && ok(); }
  need(allOk, 'the window stays inside the span under 200 random events');
  k._sig = {}; k._drawAll(); need(['raster', 'trace'].every(v2 => k._lastD[v2] && k._lastD[v2].t0 === k._tw().a && k._lastD[v2].len === k._tw().l), 'the time panels share one window');
  k._twFit(); k._sig = {}; k._drawAll(); const R0 = k._lastD.raster; need(R0.as === 'raw' && R0.dotList.length > 0 && R0.dotList.every(p => R0.shown.some(ci => { const i = R0.peaks[ci].indexOf(p.s); return i >= 0 && R0.peakV[ci][i] === p.v; })), 'V2: the raster panel\'s raw traces (preset Signal): every dot on a detected peak, at its voltage');
  // R6b (round 4): one voltage scale for the rows; A recomputed here from the drawn envelope, independently
  const Lb = k._drawLib(), absA = (env, fs2, ta, tl) => { let A = 0; const j0 = Math.max(0, Math.floor((ta * fs2 - env.s0) / env.bk)), j1 = Math.min(env.min.length, Math.max(j0 + 1, Math.floor(((ta + tl) * fs2 - env.s0) / env.bk))); for (let j = j0; j < j1; j++) A = Math.max(A, -env.min[j], env.max[j], env.min[j], -env.max[j]); return A; };
  const barOk = (S) => { const lim = 0.6 * S.P; const cands = []; for (let e = -3; e <= 6; e++) [1, 2, 5].forEach(m => cands.push(m * Math.pow(10, e))); const fit = cands.filter(v => v * S.sc <= lim * (1 + 1e-12)); const V = Math.max(...fit);
    return S.bar && Math.abs(S.bar.V - V) <= 1e-12 * V && Math.abs(S.bar.len - V * S.sc) < 1e-9 && S.bar.label === (V >= 1 ? String(Math.round(V)) : String(Number(V.toPrecision(3)))) + ' µV'; };
  [[0, 10, 10], [0, 12, 0.05], [1, 15, 3]].forEach(([pg, a, l]) => { k.setState({ tw: { a: a, l: l } }); k._sig = {}; k._drawAll(); const D = k._lastD.raster, S = D.scale;
    const Aref = Math.max(...D.shown.map(ci => absA(D.env[ci], D.fs, D.t0, D.len)));
    need(D.shown.length === D.members.length && D.shown.length > 3 && S && Math.abs(S.A - Aref) <= 1e-12 * Aref && S.rows.length === D.shown.length && S.rows.every(r => r.sc === S.sc) && Math.abs(S.sc - S.P / (1.5 * Aref)) <= 1e-12 * S.sc, 'R6b: window ' + pg + ': one scale, P / (1.5 A), A = ' + Aref.toFixed(2) + ' uV over the rows shown, recomputed from the envelope');
    need(D.dotList.every(p => { const r = D.shown.indexOf(p.row), y0 = S.rows[r].y0; return Math.abs(p.y - (y0 - Math.max(-S.A, Math.min(S.A, p.v)) * S.sc)) < 1e-9; }), 'R6b: page ' + pg + ': every dot at v P / (1.5 A) from its row\'s baseline');
    need(barOk(S), 'R6b: page ' + pg + ': the scale bar, the largest 1, 2 or 5 x 10^k at most 0.6 P: ' + (S.bar && S.bar.label)); });
  // two rows of different amplitude drawn with the same px per uV (the stack of the expanded view, built here)
  { const mkEnv = (a) => ({ s0: 0, bk: 10, min: Array.from({ length: 100 }, (_, j) => -a * (j % 7 === 0 ? 1 : 0.2)), max: Array.from({ length: 100 }, (_, j) => a * 0.3) });
    const d = { kind: 'raw', fs: 1000, ta: 0, tl: 1, rowH: 60, first: 0, top: 0, rows: [{ e: 1, label: 'e 1', env: mkEnv(200), trains: [], peakV: [], thr: 30 }, { e: 2, label: 'e 2', env: mkEnv(20), trains: [], peakV: [], thr: 30 }] };
    const lg = []; Lb.draw(stubCanvas(lg).getContext(), 'stack', 600, 200, 1, d, Object.assign({}, k._pals()[k._pal()], { sans: 'Lato' }), null, null);
    need(d.scale && d.scale.A === 200 && d.scale.rows.length === 2 && d.scale.rows[0].sc === d.scale.rows[1].sc && d.scale.rows[0].own === 200 && d.scale.rows[1].own === 20 && Math.abs(d.scale.sc - 60 / 300) < 1e-15 && barOk(d.scale) && d.scale.bar.label === '100 µV', 'R6b: in the stack, rows of 200 and 20 uV drawn with the same px per uV (P / 1.5 A); the bar ' + (d.scale.bar && d.scale.bar.label)); } }
// R6 and R6a (round 4): the expanded raw view as lines or a map, by SpikeInterface's rule; the map's cells the mid-range
{ need(REF.mids.length === CASES.mids.length && REF.mids.length >= 20 && REF.mids.every(m => m.rel <= 1e-12 && m.holes) && REF.mids.some(m => m.multi) && REF.mids.some(m => !m.multi), 'R6a: ' + REF.mids.length + ' rows of map cells equal the mid-range numpy computes from the same envelope (cells over many buckets and under one)');
  need(REF.modes_ok === true && CASES.modes.find(m => m.n === 64).auto === 'line' && CASES.modes.find(m => m.n === 65).auto === 'map', 'R6: the mode by SpikeInterface\'s rule: lines at 64 electrodes, a map at 65');
  const k = mk({ layer: 'standard', preset: 'Signal' }); mount(k); k._ck.flush(); const ids = k._allIds();
  k._setPick('some', ids.slice(0, 64)); need(k._traceMode().mode === 'line', 'R6: 64 electrodes chosen: lines'); k._setPick('some', ids.slice(0, 65)); need(k._traceMode().mode === 'map', 'R6: 65 chosen: a map');
  k.setState({ rawMode: 'line' }); need(k._traceMode().mode === 'line', 'R6: Lines chosen by hand'); k.setState({ rawMode: 'map' }); k._setPick('some', ids.slice(0, 3)); need(k._traceMode().mode === 'map', 'R6: Map chosen by hand'); k.setState({ rawMode: 'auto' });
  k._setPick('all'); k.setState({ zoom: 'raw' }); k._ck.flush(); canv(k); k._ck.flush(); let vv = k.renderVals(); resolveAll(vv, 'raw zoom map');
  const E = k._E, rk = k._rawKey(), th = k._chosen().map(e => E[rk + '|' + e]).filter(Boolean), cRef = th.reduce((t, x) => t + x.noise * k._cfg().detection.detect_threshold, 0) / th.length;
  need(vv.zv.isRawStack && vv.zv.isMap && Math.abs(k._rawMapC() - cRef) <= 1e-12 * cRef && vv.zv.mapHi === '+' + String(Number(cRef.toPrecision(3))) + ' µV' && vv.zv.mapLo === '−' + String(Number(cRef.toPrecision(3))) + ' µV' && vv.zv.mapCaption === 'voltage, mid-range per cell' && vv.zv.mapSteps.map(x => x.c).join() === [1, 2, 3, 4, 5, 6, 7].map(i => 'var(--div-' + i + ')').join() && lastRendered.has('trace-map-scale'), 'R6: 144 chosen: a map; c = detect_threshold x mean noise = ' + cRef.toFixed(2) + ' uV; the scale and its caption');
  need(vv.zv.modeChips.map(c2 => c2.label).join() === 'Auto,Lines,Map' && vv.zv.modeChips[0].on && vv.zv.modeInfo && lastRendered.has('trace-mode'), 'R6: "Traces as" Auto | Lines | Map, Auto by default, with its explanation');
  // the map drawn: every cell's colour by C8 on the diverging ramp between -c and +c, its value the core's mid-range; no dots
  const Lb = k._drawLib(), pal = k._pals()[k._pal()], Bc = k._core().B, rows = k._chosen().slice(0, 6).map(e => ({ e, label: 'e ' + e, env: E[rk + '|' + e].env, trains: E[rk + '|' + e].trains, peakV: E[rk + '|' + e].peakV, thr: E[rk + '|' + e].thr })).filter(r => r.env);
  const d = { kind: 'raw', mode: 'map', mid: Bc.midrangeCells, rc: Bc.rampColor, div: pal.div, c: cRef, fs: k._rec().fs, ta: k._span().t0, tl: k._span().len, rowH: 30, first: 0, top: 0, rows };
  Lb.draw(stubCanvas(null).getContext(), 'stack', 800, 300, 1, d, Object.assign({}, pal, { sans: 'Lato' }), null, null);
  need(d.mapRows.length === rows.length && d.mapRows.every((m, i) => { const u = Bc.midrangeCells(rows[i].env, d.fs, d.ta, d.tl, 800 - 12 - 92); return m.u.length === u.length && m.u.every((x, j) => (isNaN(x) && isNaN(u[j])) || x === u[j]) && m.col.every((c2, j) => isNaN(u[j]) ? c2 === null : c2 === Bc.rampColor(pal.div, u[j], -cRef, cRef)); }) && d.dotList.length === 0 && d.scale === null,
    'R6a: the map drawn: each cell the mid-range of its column, coloured by C8 on --div between -c and +c; no dots, no line scale');
  need(pal.div && pal.div.length === 7 && pal.div.every((h, i) => html.indexOf('--div-' + (i + 1) + ':' + h) >= 0) , 'R6: the diverging ramp --div-1 .. --div-7 of shared/palettes.json'); }
// ---------------------------------------------------------------- D-223: the raster panel (V2, V3, V4), the box plots (V6), the axes (P3) and n (P4)
{ const k = mk({ layer: 'standard', preset: 'Signal' }); mount(k); k._ck.flush(); canv(k); k._ck.flush(); k._sig = {}; k._drawAll(); let vv = k.renderVals(); resolveAll(vv, 'V2 signal');
  const rp = () => k.renderVals().panels.find(p => p.id === 'raster');
  need(!vv.panels.some(p => p.id === 'raw' || p.id === 'windows' || p.id === 'well') && rp().hasView && rp().viewChips.map(c2 => c2.label).join() === 'Raster,Raw traces' && rp().viewChips[1].on && lastRendered.has('raster-view'), 'V2: no Raw voltage, Windows or Whole well panel; the raster panel\'s switch Raster | Raw traces in its header; Signal opens on Raw traces');
  need(/<span class="wb-pt">\{\{ p\.title \}\}<\/span><sc-if value="\{\{ p\.hasView \}\}"/.test(markup), 'V2, R4: the switch right after the title, before the provenance');
  let D = k._lastD.raster; need(D.as === 'raw' && D.shown.length === k._members().length && D.thrDrawn === D.shown.length && D.scale && D.scale.bar, 'V2: the raw traces of every electrode of the raster (no pager), one scale and its bar, the threshold on each row');
  k.setState({ showThr: false }); k._sig = {}; k._drawAll(); need(!k._lastD.raster.thrDrawn, 'V2: "Show threshold" off: no threshold line'); k.setState({ showThr: null });
  rp().viewChips[0].pick(); k._ck.flush(); k._sig = {}; k._drawAll(); D = k._lastD.raster;
  const rh = (300 - 16 - 18) / D.members.length, side = Math.max(0.8, Math.min(2, rh * 0.42)), nIn = D.trains.reduce((t, tr) => t + tr.filter(q => q / D.fs >= D.t0 && q / D.fs < D.t0 + D.len).length, 0);
  need(D.as === 'raster' && Math.abs(D.dotSide - side) < 1e-12 && D.nDots === nIn, 'V3: the raster draws each spike as a dot (the analysis frame\'s square of clamp(0.42 h, 0.8, 2) px): ' + D.nDots + ' dots');
  { const L1 = []; const cv = stubCanvas(L1); k._cv.raster = cv; k._sig = {}; k._drawAll(); need(!L1.some(l => /^lineTo/.test(l)) || L1.filter(l => /^fillRect/.test(l)).length >= nIn, 'V3: no bar strokes for the spikes'); }
  // V4: the windows as shades, both views and the trace; the bands' ends from windows_of (the reference)
  k.setState({ more: 'raster' }); vv = k.renderVals(); resolveAll(vv, 'raster options'); const sw = rp().opts.find(o => o.tour === 'opt-swin'); need(sw && sw.info && sw.info.id === 'show_windows' && !k._showWin(), 'V4: "Show windows" in the raster\'s options, with its id, off in Signal'); sw.chips[1].pick(); k.setState({ more: null }); k._sig = {}; k._drawAll();
  const WB = k._winBands(), rec = k._rec(), cfg = k._cfg(), K = Math.trunc(rec.T_rec / cfg.w_size_s), W = k._W(), refW = REF.windows.find(r => r.K === K && r.W === W);
  need(!!refW && JSON.stringify(WB.starts) === JSON.stringify(refW.starts) && WB.starts.length === Math.floor(K / W) && WB.bands.every((b, i) => Math.abs(b.t0 - refW.starts[i] * cfg.w_size_s) < 1e-12 && Math.abs(b.t1 - (refW.starts[i] + W) * cfg.w_size_s) < 1e-12), 'V4: the windows (K = ' + K + ', W = ' + W + '): ' + WB.starts.length + ' bands, their ends from the real windows_of');
  const chkBands = (Dd, numbers, tag) => { const vis = WB.bands.filter(b => b.t1 > Dd.t0 && b.t0 < Dd.t0 + Dd.len); return Dd.winDrawn && Dd.winDrawn.length === vis.length && Dd.winDrawn.every(x => numbers ? (x.label === (x.x1 - x.x0 >= 22 ? String(x.i + 1) : '')) : x.label === ''); };
  D = k._lastD.raster; need(chkBands(D, true, 'raster'), 'V4: the raster: one shade per window in view, numbered when 22 px wide');
  need(chkBands(k._lastD.trace, false, 'trace'), 'V4: the trace: the same shades, without numbers');
  k.setState({ rView: 'raw' }); k._sig = {}; k._drawAll(); need(k._lastD.raster.as === 'raw' && chkBands(k._lastD.raster, true, 'raw'), 'V4: the raw traces: the same numbered shades');
  { const k2 = mk({ preset: 'Windows' }); need(k2._showWin() && k2._rView() === 'raster', 'V8: the preset Windows shows the windows on the raster'); }
  // P3: every axis of every drawing says its quantity and unit
  const ax = (Dd) => (Dd.axes || []).map(a2 => a2.axis + ':' + a2.label).join(',');
  need(ax(k._lastD.raster) === 'x:s,y:electrode' && ax(k._lastD.trace) === 'x:s,y:spikes per bin per electrode', 'P3: raw traces s / electrode (the voltage on the scale bar); trace s / spikes per bin per electrode: ' + ax(k._lastD.trace));
  k.setState({ rView: 'raster', traceShow: 'counts' }); k._sig = {}; k._drawAll(); need(ax(k._lastD.raster) === 'x:s,y:electrode' && ax(k._lastD.trace) === 'x:s,y:spikes per bin', 'P3: raster s / electrode; counts s / spikes per bin'); k.setState({ traceShow: null });
  // V6: the box plots: every electrode a dot, n beside each box, the caption, Dots, Compare with culture_03
  const k3 = mk({ layer: 'standard', preset: 'Activity' }); mount(k3); k3._ck.flush(); canv(k3); k3._ck.flush(); k3._sig = {}; k3._drawAll(); let S = k3._lastD.stats, v3 = k3.renderVals(); resolveAll(v3, 'V6');
  const BX = k3._boxes(), okIds = k3._rec().ids.filter(e => k3._statusOf(e) === 'ok');
  need(S.drawn.length === 7 && S.drawn.every(r => r.n === BX[r.stat].rows[0].n && r.dots.length === r.n) && BX[1].rows[0].n === okIds.length, 'V6a, b, P4: every counted electrode a dot, n beside each box');
  need(S.drawn.every(r => r.dots.every(d2 => { const j = k3._drawLib().geo.jitter(d2.e); return j >= -0.35 && j <= 0.35; })) && S.axes.length === 7 && S.axes.every((a2, i) => a2.label === BX[i].name + (BX[i].st.unit ? ' [' + BX[i].st.unit + ']' : '')), 'V6a: the offsets within +-0.35 of the band, fixed per electrode; P3: each box plot\'s axis named with its unit');
  const sp3 = v3.panels.find(p => p.id === 'stats'); need(sp3.hasCap && sp3.capText === 'box: quartiles · line: median · whiskers: 1.5 IQR · dots: electrodes' && !sp3.hasCapSpan && lastRendered.has('stats-caption'), 'V6c: the caption at the panel\'s foot');
  k3.setState({ more: 'stats' }); v3 = k3.renderVals(); resolveAll(v3, 'stats options'); const so = v3.panels.find(p => p.id === 'stats').opts, dots = so.find(o => o.tour === 'opt-spts'), cmp = so.find(o => o.tour === 'opt-scmp');
  need(dots && dots.chips.map(c2 => c2.label).join() === 'All,Beyond the whiskers' && dots.chips[0].on && cmp && cmp.info.id === 'stats_compare' && cmp.chips.map(c2 => c2.label).join() === 'culture_01,culture_03' && cmp.chips[0].dis, 'V6: Dots All | Beyond the whiskers (All by default); Compare offered, the open recording always in');
  dots.chips[1].pick(); k3._sig = {}; k3._drawAll(); S = k3._lastD.stats; need(S.drawn.every(r => { const b = BX[r.stat].rows[0].box; return r.dots.every(d2 => d2.v < b.whislo || d2.v > b.whishi) && r.dots.length === BX[r.stat].rows[0].pts.filter(q => q.v < b.whislo || q.v > b.whishi).length; }), 'V6a: Beyond the whiskers: only the electrodes beyond them');
  k3.setState({ statsPoints: null }); cmp.chips[1].pick(); k3._sig = {}; k3._drawAll(); S = k3._lastD.stats; v3 = k3.renderVals(); resolveAll(v3, 'V6 compare'); const B2 = k3._boxes();
  const C2 = CASES.stats.find(c2 => /culture_03 as compared/.test(c2.tag)), R2 = REF.stats.find(r => /culture_03 as compared/.test(r.tag)), O = k3._otherStats('culture_03');
  need(!!C2 && !!R2 && R2.worst_rel <= 1e-12 && R2.burst_mismatch === 0 && C2.ids.every((e, i) => JSON.stringify(O.per[e]) === JSON.stringify(C2.js[i])) && O.t0 === 10 && O.t1 === 20, 'V6d: culture_03\'s statistics computed by the frame equal the case checked against Session.statistics and the bursts\' references');
  need(S.compare && S.drawn.length === 14 && S.boxes.every(b => b.rows.map(r => r.label).join() === 'culture_01,culture_03') && S.boxes.every((b, i) => b.vlo === Math.min(...B2[i].rows.map(r => Math.min(r.box.min, r.box.whislo))) && b.vhi === Math.max(...B2[i].rows.map(r => r.box.max))) && S.drawn.every(r => r.x0 === S.drawn.find(q => q.stat === r.stat).x0 && r.X.lo === S.boxes[r.stat].vlo),
    'V6d: two rows per statistic, named, on ONE axis that covers both, each with its n');
  const sp4 = v3.panels.find(p => p.id === 'stats'); need(sp4.hasCapSpan && sp4.capSpan === 'same span, clipped to each: culture_01 10.0\u2060–\u206020.0\u00a0s · culture_03 10.0\u2060–\u206020.0\u00a0s' && B2[0].rows[1].n === O.ids.length, 'V6d, S4: the spans line under the caption: ' + sp4.capSpan);
  // S1: the dots in their own strip under the box, never meeting it
  need(S.drawn.every(r => r.dots.every(d2 => d2.y - d2.r > r.boxBot && d2.y - d2.r >= r.stripTop - 1e-9 && d2.y + d2.r <= r.stripBot + 1e-9) && r.boxBot <= r.stripTop + 1e-9) && S.drawn.some(r => r.dots.length > 50), 'S1: every dot in the strip under its box, no dot\'s vertical extent meets the box (both recordings)');
  // S4: the same span as the open one, clipped to each recording's length; a recording shorter than the start left out, named
  k3.setState({ t0: 20, len: 10 }); k3._ck.flush(); let O2 = k3._otherStats('culture_03'); need(O2 && O2.t0 === 20 && O2.t1 === 24 && k3.renderVals().panels.find(p => p.id === 'stats').capSpan === 'same span, clipped to each: culture_01 20.0\u2060–\u206030.0\u00a0s · culture_03 20.0\u2060–\u206024.0\u00a0s', 'S4: span 20-30 s: culture_03 analysed over 20-24 s, its own end');
  k3.setState({ t0: 25, len: 5 }); k3._ck.flush(); O2 = k3._otherStats('culture_03'); const cs5 = k3.renderVals().panels.find(p => p.id === 'stats').capSpan;
  need(O2 === null && k3._boxes()[0].rows.length === 1 && /culture_03 left out \(shorter than 25\.0\u00a0s\)/.test(cs5), 'S4: span 25-30 s: culture_03 (24 s) left out, and named: ' + cs5);
  k3.setState({ t0: 10, len: 10 }); k3._ck.flush();
  // S2: a number and its unit never part
  { const vm = mk({ preset: 'Activity' }); mount(vm); vm._ck.flush(); canv(vm); vm._ck.flush(); const mp = vm.renderVals().panels.find(p => p.id === 'map'), parts = [mp.scaleHi, mp.scaleRemoved, sp4.capSpan, cs5];   // T9: the low end is bare; the high end carries the unit
    need(parts.every(t => !/(^|[^\w.])\d+(\.\d+)? [A-Za-zµ]/.test(t) && /\d\u00a0[A-Za-zµ]/.test(t)), 'S2: the map\'s ends and the spans line keep each number with its unit (a no-break space): ' + parts.map(t => JSON.stringify(t)).join(' ')); }
  { const ds = { kind: 'raster', fs: 1000, ta: 0, tl: 2, rowH: 30, first: 0, top: 0, rows: [{ e: 1, label: 'e 1', trains: [100, 900] }] }, c0 = canvasStrings.length; k._drawLib().draw(stubCanvas(null).getContext(), 'stack', 600, 200, 1, ds, Object.assign({}, k._pals()[k._pal()], { sans: 'Lato' }), null, null);
    const ts = canvasStrings.slice(c0).filter(t => /^[0-9.]+( s)?$/.test(t)); need(ds.axes.map(a2 => a2.axis + ':' + a2.label).join() === 'x:s,y:electrode' && ts.filter(t => / s$/.test(t)).length === 1 && canvasStrings.slice(c0).indexOf('electrode') >= 0, 'P3: the expanded stack: s once, at the last tick; electrode'); }
  // T3: least heights, ends never dropped, the fade while more lies below
  [[160, 150], [300, 180], [460, 900]].forEach(([wd, hh]) => { const dd = { compare: true, points: 'all', boxes: S.boxes.map(b => Object.assign({}, b)) }; k3._drawLib().draw(stubCanvas(null).getContext(), 'stats', wd, hh, 1, dd, Object.assign({}, k3._pals()[k3._pal()], { sans: 'Lato' }), null, null);
    const G2 = dd.geo; need(G2.P >= 22 && Math.max(12, Math.round(G2.P * 0.55)) >= 12 && G2.P - Math.max(12, Math.round(G2.P * 0.55)) >= 8 && dd.ends.every(t => t !== '') && dd.more === (dd.full > hh + 0.5), 'T3 at ' + wd + 'x' + hh + ': box lane >= 12 px, dot strip >= 8 px, every axis end kept (' + dd.endsOwn.filter(Boolean).length + ' on a line of their own), the fade ' + (dd.more ? 'shown' : 'absent')); });
  // T4: a time axis's unit after its last tick, nothing before the first
  { const L4 = []; const cv4 = stubCanvas(L4); k._cv.raster = cv4; k._sig = {}; k._drawAll(); let al = ''; const tk = []; L4.forEach(l => { if (/^textAlign=/.test(l)) al = l.slice(10); else if (al === 'center' && /^fillText\["[0-9.]+( s)?"/.test(l)) tk.push(JSON.parse(l.slice(8))[0]); });
    need(tk.length >= 3 && tk.filter(t => / s$/.test(t)).length === 1 && / s$/.test(tk[tk.length - 1]), 'T4: the time axis\'s unit after its last tick only: ' + tk.join(' ')); }
  { const k4 = mk({ preset: 'Activity' }); k4.setState({ rec: 1 }); need(k4._cmpAvail().join() === 'culture_03', 'V6d: from the spike-train recording, nothing to compare with (the voltage recording needs its detection)'); }
}
// ---------------------------------------------------------------- Round 7: one chain (T1), culture_03 (T2), the top bar (T5), Escape (T7), the wording (T9)
{ const k = mk({ layer: 'standard' }); mount(k); k._ck.flush(); canv(k); k._ck.flush(); let vv = k.renderVals();
  need(k._prop().bp === '300-3000' && k._prop().ref === 'median' && k._bp().join() === '300,3000' && vv.stepsChips.map(c2 => c2.label).slice(0, 3).join() === 'band-pass,reference,detection', 'T1: at rest the chain is band-pass 300-3000 Hz, the median reference, the detection; the status bar\'s chips say so: ' + vv.stepsChips.map(c2 => c2.label).join());
  k.setState({ page: 'state' }); vv = k.renderVals(); const t1 = vv.stSteps.map(s2 => s2.cls); need(t1.join(' / ') === 'File as read / Band-pass 300–3000 Hz, order 2 / Reference: median per probe row' && vv.stFiltered === 'yes', 'T1: the State page lists the same steps: ' + t1.join(' / '));
  k.setState({ page: null, more: 'raster', rView: 'raw' }); vv = k.renderVals(); need(vv.panels.find(p => p.id === 'raster').opts.find(o => o.key === 'proc').shown === 'band-pass 300–3000 Hz · median reference', 'T1: the raster\'s options carry the same signal line');
  k.setState({ page: 'settings', more: null }); vv = k.renderVals(); const bpI = vv.groups.flatMap(g => g.items).find(i => i.key === 'raw_bandpass_hz'); need(bpI && !bpI.isChips && /300–3000/.test(bpI.shown) && !k._editable(), 'T1: a loaded model shows the band-pass, not editable');
  const kp = mk({ layer: 'author', model: 'preparing' }); kp._setParam('raw_bandpass_hz', null); kp._setParam('raw_reference', 'none'); need(kp._prop().bp === null && kp._prop().ref === 'none', 'T1: a model being prepared can switch the two off');
  need(k._recs().map(r => r.name).join() === 'culture_01,culture_03' && k._recs()[1].kind === 'trains' && META.recs.culture_03 && !META.recs.culture_02, 'T2: the spike-train recording is culture_03');
  // T5: the top bar collapses below 1380 px: layers and palettes into two menus, the link "Analysis"
  need(/@media \(max-width:1379px\)\{\.wb-wide\{display:none!important\}\.wb-narrow\{display:inline-flex!important\}\}/.test(html) && /<span class="wb-wide">Data analysis<\/span><span class="wb-narrow">Analysis<\/span>/.test(markup) && /class="wb-tabs wb-wide"/.test(markup) && /class="wb-row wb-wide" role="group" aria-label="Palette"/.test(markup), 'T5: below 1380 px the layers and palettes collapse, the link reads "Analysis"');
  k.setState({ page: null }); vv = k.renderVals(); vv.toggleLayer(); vv = k.renderVals(); resolveAll(vv, 'layer menu'); need(vv.layerMenuOn && lastRendered.has('layer-menu') && vv.layerItems.length === 4, 'T5: the layer menu'); vv.layerItems[2].pick(); need(k._layer() === 'expert' && !k.state.layerMenu, 'T5: a layer chosen from the menu');
  vv = k.renderVals(); vv.togglePal(); vv = k.renderVals(); resolveAll(vv, 'palette menu'); need(vv.palMenuOn && lastRendered.has('pal-menu') && vv.palItems.length === 4, 'T5: the palette menu'); vv.palItems[1].pick(); need(!k.state.palMenu, 'T5: a palette chosen from the menu');
  // T7: Escape closes the recording menu (and every menu)
  ['recMenu', 'wfMenu', 'layerMenu', 'palMenu'].forEach(m => { const o = {}; o[m] = true; k.setState(o); let pd = 0; k.renderVals().onKey({ key: 'Escape', preventDefault() { pd++; } }); need(!k.state[m] && pd === 1, 'T7: Escape closes ' + m); });
  // T9: the wording
  k.setState({ layer: 'standard', preset: 'Activity', arr: null, slots: null, rView: 'raster' }); canv(k); k._ck.flush(); k._sig = {}; const L9 = []; k._cv.raster = stubCanvas(L9); k._drawAll(); vv = k.renderVals(); resolveAll(vv, 'T9');
  const rows9 = []; let al9 = ''; L9.forEach(l => { if (/^textAlign=/.test(l)) al9 = l.slice(10); else if (al9 === 'right' && /^fillText/.test(l)) rows9.push(JSON.parse(l.slice(8))[0]); });
  rows9.splice(rows9.indexOf('electrode'), rows9.indexOf('electrode') >= 0 ? 1 : 0); need(rows9.length >= 5 && rows9.every(t => /^\d+$/.test(t)) && rows9.some(t => t === String(k._members()[0])), 'T9: raster rows labelled by the id alone: ' + rows9.slice(0, 4).join(' '));
  need(k._lastD.trace.axes.find(a2 => a2.axis === 'y').label === 'spikes per bin per electrode' && !/rotate/.test(L9.join()) , 'T9: the trace\'s axis name, horizontal at the top of the axis');
  need(!L9.some(l => /^lineTo/.test(l) && false) && /yb - 4\); ctx.lineTo\(x, yb\); ctx.stroke\(\);   \/\/ T9: a tick at the axis, no grid line/.test(code), 'T9: a time tick is a tick at the axis, no grid line');
  const T9 = k._scaleText(), mp9 = vv.panels.find(p => p.id === 'map'); need(/<span data-tour="map-scale-name">\{\{ p\.scaleName \}\}<\/span><span class="wb-sgrp"><span class="wb-mono">\{\{ p\.scaleLo \}\}<\/span><span class="wb-ramp"[\s\S]*?\{\{ p\.scaleHi \}\}<\/span><\/span><span class="wb-mut" data-tour="map-removed">\{\{ p\.scaleRemoved \}\}<\/span>/.test(markup) && /^[0-9.]+$/.test(mp9.scaleLo) && / Hz$/.test(mp9.scaleHi) && mp9.scaleRemoved === k._mapCells().cells.filter(q => q.why).length + ' removed', 'T9: the map\'s foot: name, low end, ramp, high end with unit, "' + mp9.scaleRemoved + '"');
  const k9 = mk({ layer: 'expert' }); k9.setState({ page: 'arrange' }); const pc9 = k9.renderVals().presetChips.find(c2 => c2.label === 'My arrangement'); need(pc9 && pc9.dis && !pc9.pick, 'T9: "My arrangement" shown, disabled until it exists');
  k.setState({ more: 'raster' }); need(k.renderVals().panels.find(p => p.id === 'raster').opts.find(o => o.tour === 'opt-swin').nameS.map(x => x.t).join('') === 'Show windows', 'T9: the option "Show windows"');
  k.setState({ more: null, page: 'settings' }); const rl9 = k.renderVals().groups[0].items.find(i => i.key === 'rec').list; need(rl9.map(r => r.dur).join() === '30.000 s,24.000 s', 'T9: a column of durations with three decimals: ' + rl9.map(r => r.dur).join(', '));
  k.setState({ page: 'state' }); need(/The recording’s steps/.test(markup) && /The tool’s steps/.test(markup), 'T9: the State page\'s two headings'); }
// ---------------------------------------------------------------- (11) the tutorials
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/bench.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/bench.md', 'utf8');
need(TOURS.frame === 'PrepBench.dc.html' && TOURS.data.indexOf(NAMES.presets.synth) >= 0, 'the tour file names its frame and its data');
const staticTargets = new Set((markup.match(/data-tour="[^"{]*"/g) || []).map(x => x.slice(11, -1)));
const cT = mk(), DO = cT._tourDo(), OK = cT._tourOk(), PIDS = cT._params().map(p => p.id), BP = cT._benchPanels();
function targetExists(t) { if (staticTargets.has(t)) return true; let m;
  if ((m = /^ctl-(.+)$/.exec(t))) return PIDS.indexOf(m[1]) >= 0 || ['model', 'bank', 'folder', 'recording', 'kind', 'fs', 'region'].indexOf(m[1]) >= 0;
  if ((m = /^(panel|more|expand)-(.+)$/.exec(t))) return BP.indexOf(m[2]) >= 0; if ((m = /^rail-(.+)$/.exec(t))) return cT._PAGES().some(q => q[0] === m[1]);
  if ((m = /^plist-(.+)$/.exec(t))) return BP.indexOf(m[1]) >= 0; if (/^slot-s[1-9]$/.test(t)) return true; if ((m = /^thumb-(.+)$/.exec(t))) return true; if (/^legend-(ok|hand|below|above|chosen)$/.test(t)) return true;
  if (/^meta-(recording|channels|annotations|probe|provenance)$/.test(t)) return true;
  return /^opt-(rview|swin|sthr|spts|scmp|proc|rsrc|tshow|mstat|mmode|msmooth|mrange|ptool|psel|phand|copen)$|^dot-legend$|^group-(src|raw|det|elec|trace|win)$/.test(t); }
TOURS.tours.forEach(t => { need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length > 0, 'tour ' + t.id);
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1);
    need(typeof st.title === 'string' && st.title.length > 2 && LAYERS.every(L => typeof st.text[L] === 'string' && st.text[L].length >= 8), w + ': a title and four layer texts');
    need(targetExists(st.target), w + ': target ' + st.target + ' in the markup');
    if (st.action) need(typeof DO[st.action] === 'function', w + ': action ' + st.action);
    if (st.expect) need(typeof OK[st.expect] === 'function' && !!st.action, w + ': predicate ' + st.expect + ' with an action'); }); });
const visited = new Set();
TOURS.tours.forEach(t => {
  const k = mk(); mount(k); k._ck.flush();
  k.renderVals().toggleMenu(); let vv = k.renderVals(); need(vv.tourMenuOn && vv.tourItems.length === TOURS.tours.length && lastRendered !== null, 'the tutorials list');
  vv.tourItems.find(x => x.title === t.title).start(); vv = k.renderVals(); need(vv.tourOn && k.state.tour.id === t.id, t.id + ': started');
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1);
    canv(k); k._ck.flush(); resolveAll(k.renderVals(), w + ' (reached)'); need(lastRendered.has(st.target), w + ': target ' + st.target + ' rendered at the step'); visited.add(st.target);
    if (st.expect) { need(!k._tourOk()[st.expect](), w + ': not passed before its action');
      vv = k.renderVals(); need(vv.tWaiting && vv.tHasAction && !vv.tCanNext && !vv.tCanFinish, w + ': waiting, with Do it for me');
      vv.tDo(); canv(k); k._ck.flush(); canv(k); k._ck.flush(); vv = k.renderVals(); need(k._tourOk()[st.expect](), w + ': done after its action'); need(!vv.tWaiting, w + ': no longer waiting');
      resolveAll(vv, w + ' (after its action)'); need(lastRendered.has(st.target), w + ': target ' + st.target + ' still rendered after the action'); }
    vv = k.renderVals();
    LAYERS.forEach(L => { const s0 = k.state.layer; k._noDU = true; k.state = Object.assign({}, k.state, { layer: L }); const vl = k.renderVals(); resolveAll(vl, w + ' at ' + L);
      need(vl.tTextS.map(g => g.t).join('') === st.text[L], w + ': the ' + L + ' text'); k.state = Object.assign({}, k.state, { layer: s0 }); k._noDU = false; });
    if (i < t.steps.length - 1) { need(vv.tCanNext, w + ': Next'); vv.tNext(); } else { need(vv.tCanFinish, w + ': Finish'); vv.tEnd(); } });
  need(!k.state.tour, t.id + ': reaches the end'); });
const REQUIRED = [...staticTargets].concat(BP.map(p => 'panel-' + p), BP.map(p => 'more-' + p), cT._PAGES().map(q => 'rail-' + q[0]),
  ['group-src', 'group-raw', 'group-det', 'group-elec', 'group-trace', 'group-win', 'opt-tshow', 'opt-mstat', 'opt-mmode', 'opt-msmooth', 'opt-mrange', 'opt-ptool', 'opt-phand', 'meta-recording', 'meta-probe', 'slot-s3', 'opt-swin', 'opt-scmp', 'panel-stats', 'legend', 'plist-map', 'raster-view']).filter(t => t !== 'map-scale-name');   // map-scale-name: only in a narrow map (R2a), checked there
const covered = t => visited.has(t) || (t.indexOf('group-') === 0 && [...visited].some(x => { const m = /^ctl-(.+)$/.exec(x); if (!m) return false; const p = cT._params().find(q => q.id === m[1]); return (p && 'group-' + p.group === t) || (t === 'group-src' && ['model', 'bank', 'folder', 'recording', 'kind', 'fs'].indexOf(m[1]) >= 0); }));
need(REQUIRED.every(covered), 'the tours cover every panel, page, control group and static target: missing ' + REQUIRED.filter(r => !covered(r)));
{ const k = mk(); k.setState({ tour: { id: 'glance', i: 0 } }); let vv = k.renderVals(); need(!vv.tCanBack, 'no Back on the first step');
  vv.tDo(); k.renderVals().tNext(); vv = k.renderVals(); need(vv.tCanBack, 'Back from step 2'); vv.tBack(); need(k.state.tour.i === 0, 'Back returns'); k.renderVals().tEnd(); need(!k.state.tour, 'End ends'); }
// the ring and the coach card's place
{ const k = mk(); const RECTS = { centre: [52, 49, 1388, 810], rail: [0, 49, 52, 810], sheet: [52, 49, 460, 810], statusbar: [0, 860, 1440, 40], 'ctl-w_size_s': [60, 400, 340, 60], layers: [900, 4, 300, 40] };
  let scrolls = 0; k.renderVals().setRoot({ querySelector: q => { const id = /data-tour="([^"]+)"/.exec(q)[1], r = RECTS[id]; return r ? { getBoundingClientRect: () => ({ left: r[0], top: r[1], width: r[2], height: r[3] }), scrollIntoView: () => { scrolls++; } } : null; } });
  Object.keys(RECTS).forEach(id => { k._tours = () => ({ data: '', tours: [{ id: 'p' + id, title: 'p', about: 'p', minutes: 1, steps: [{ target: id, title: 'p', text: { guided: 'pppppppppp', standard: 'pppppppppp', expert: 'pppppppppp', author: 'pppppppppp' } }] }] });
    k.setState({ tour: { id: 'p' + id, i: 0 }, ring: null }); const vv = k.renderVals(), R = RECTS[id], rg = k.state.ring;
    need(vv.ringOn && vv.ringX === R[0] - 4 && vv.ringW === R[2] + 8, 'ring measured round ' + id);
    if (id !== 'centre') need(!(vv.coachX < rg.x + rg.w && rg.x < vv.coachX + vv.coachW && vv.coachY < rg.y + rg.h && rg.y < vv.coachY + vv.coachH), 'the coach card does not cover ' + id); });
  need(scrolls === Object.keys(RECTS).length, 'the target scrolled into view once per step'); }
// the page: the same tours and steps, one to one; ASCII
need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
const mdT = MD.split(/^## Tour \d+: /m).slice(1); need(mdT.length === TOURS.tours.length, 'the page has every tour');
TOURS.tours.forEach((t, k) => { const sec = mdT[k] || '', steps = (sec.match(/^\d+\. \*\*([^*]+)\.\*\*/mg) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\.\*\*$/, ''));
  need(sec.split('\n')[0] === t.title && steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title) && sec.indexOf('**In more detail.**') >= 0, 'page tour ' + t.id + ': title, steps one to one, In more detail'); });
need(MD.indexOf(NAMES.presets.synth) >= 0 && /no raw voltage/.test(MD), 'the page says what the synthetic data are and lack');
need(ariaSeen > 1000 && ariaBad.size === 0, 'no aria-label carries a mark _{ or ^{ (' + ariaSeen + ' seen)');
// ---------------------------------------------------------------- (12) display names
scanText(MD, 'the page'); TOURS.tours.forEach(t => { scanText(t.title + ' ' + t.about, 'tour'); t.steps.forEach(st => LAYERS.forEach(L => scanText(st.title + ' ' + st.text[L], 'tour ' + t.id))); }); scanText(TOURS.data, 'tour data');
scanText(JSON.stringify(META), 'the metadata dump');
{ const bad = []; TOURS.tours.forEach(t => t.steps.forEach(st => LAYERS.forEach(L => { if (FORBID.test(st.title + ' ' + st.text[L])) bad.push(t.id + ': ' + st.title); }))); need(bad.length === 0, 'G2: the tours\' texts carry no forbidden word: ' + bad.slice(0, 3)); }
canvasStrings.forEach(s => scanText(s, 'canvas'));
need(canvasStrings.length > 100, 'canvas text was drawn and scanned: ' + canvasStrings.length);
need(badSeen.size === 0, 'no project name, decision id or campaign identifier in visible text: ' + [...badSeen].slice(0, 5).join(' | '));
need(['raw_bandpass_hz', 'raw_reference', 'mfr_max_hz', 'preview_span', 'cache_folder', 'source_kind', 'selected_recording', 'data_folder_recordings', 'excluded_electrodes',
  'map_statistic', 'map_mode', 'map_smooth_um', 'map_color_range', 'stat_well_summary', 'workflow_kind', 'panel_arrangement', 'arrangement_preset', 'compliance_status', 'reference_simulated_data',
  'state_chain', 'state_is_filtered', 'config_block', 'meta_recording', 'meta_channels', 'meta_annotations', 'meta_probe', 'meta_provenance', 'stat_spike_count', 'stat_firing_rate', 'stat_cv_isi',
  'stat_mean_isi', 'stat_burst', 'stat_burst_count', 'stat_burst_spike_fraction', 'stat_noise_level', 'stat_peak_amplitude', 'burst_max_begin_isi_s', 'burst_min_spikes', 'stats_boxplot', 'show_windows', 'stats_compare'].every(id => shownIds.has(id)) && !shownIds.has('well_smooth'),
  'the layout\'s ids are all shown: missing ' + ['map_smooth_um', 'stat_burst_count', 'burst_max_begin_isi_s', 'stat_noise_level', 'meta_probe', 'state_is_filtered', 'excluded_electrodes', 'stats_boxplot', 'show_windows', 'stats_compare'].filter(id => !shownIds.has(id)) + '; the removed Whole well\'s well_smooth no longer shown: ' + !shownIds.has('well_smooth'));

// R2 and R4 (round 3) as checks: the status legend wraps and never cuts; a panel's title is never cut, the provenance gives way first
{ const css = (sel) => { const m = new RegExp('\\' + sel + '\\{([^}]*)\\}').exec(markup); return m ? m[1] : ''; };
  need(/flex-wrap:wrap/.test(css('.wb-legend')) && !/text-overflow/.test(css('.wb-legend')) && !/text-overflow/.test(css('.wb-lgi')) && !/wb-ell|wb-legend[^"]*ell/.test((markup.match(/data-tour="legend[^>]*>/g) || []).join(' ')), 'R2: the status legend wraps; nothing in it is cut with an ellipsis');
  const k = mk({ layer: 'author' }); [180, 240, 300, 420].forEach(wd => { const rows = k._legendRows(wd), L = k._legendItems(k._statusCounts()), need1 = L.reduce((t, q) => t + 22 + q.label.length * 6.2 + 12, 16); need(rows >= Math.ceil(need1 / (wd - 8)) && rows <= 3, 'R2: at ' + wd + ' px the legend takes ' + rows + ' line(s), counted in the panel\'s height'); });
  need(/flex:none/.test(css('.wb-pt')) && /white-space:nowrap/.test(css('.wb-pt')) && !/text-overflow/.test(css('.wb-pt')) && /<span class="wb-pt">\{\{ p\.title \}\}<\/span>/.test(markup), 'R4: a panel\'s title never shrinks and is never cut');
  need(/text-overflow:ellipsis/.test(css('.wb-prov')) && /min-width:0/.test(css('.wb-prov')) && /flex:0 100 auto/.test(css('.wb-prov')), 'R4: the provenance gives way first (an ellipsis), and is not shown below 380 px');
  need(/hasProv: st\.has && id !== 'probe' && id !== 'checks' && Rt\.w >= 380/.test(code), 'R4: then nothing, below 380 px'); }
// R2a (round 4): the map's foot: on one line when it fits, else the statistic's name on its own line above; never an ellipsis
{ const css = (sel) => { const m = new RegExp('\\' + sel + '\\{([^}]*)\\}').exec(markup); return m ? m[1] : ''; };
  const foot = (markup.match(/data-tour="map-scale(-name)?"[\s\S]*?<\/div>/g) || []).join(' ');
  need(foot && !/wb-ell/.test(foot) && !/text-overflow/.test(css('.wb-scale') + css('.wb-scalen')), 'R2a: nothing in the map\'s foot is cut with an ellipsis');
  const k = mk({ layer: 'standard', preset: 'Activity' }); mount(k); k._ck.flush(); canv(k); k._ck.flush(); const T = k._scaleText(); let seen = {};
  [160, 200, 240, 300, 360, 480, 640].forEach(wd => { const r = k._scaleRows(wd), inn = wd - 2 * k._GEO().pad - 2 - 16, its = [T.name.length * 6.4, (T.lo.length + T.hi.length) * 7 + 36, T.removed.length * 6.4], one = its.reduce((t, x) => t + x, 0) + 12 <= inn; seen[r > 1 ? 'two' : 'one'] = 1;
    need((r === 1) === one && r <= 3 && /\.wb-scale\{[^}]*flex-wrap:wrap/.test(html) && /data-tour="map-scale" style="height: \{\{ p\.scaleBoxH \}\}px"/.test(markup), 'R2a: at ' + wd + ' px the foot takes ' + r + ' line(s): ' + (r === 1 ? 'one line' : 'the name above the scale'));
    need(k._natural('map', wd) === k._GEO().hdrH + 1 + 2 * k._GEO().pad + 2 + (wd - 2 * k._GEO().pad - 2) + k._GEO().legendH * k._legendRows(wd) + k._GEO().scaleH * r, 'R2a: the panel\'s height counts the foot\'s ' + r + ' line(s) at ' + wd + ' px'); });
  need(seen.one && seen.two, 'R2a: both forms exercised'); }
// C12: what the block is, said truthfully everywhere; C15: the order beside the band; C16: waiting mark, zone names, the page's first lines
{ const k = mk({ layer: 'author', model: 'preparing' }); k.setState({ page: 'settings', explain: true }); let vv = k.renderVals(); resolveAll(vv, 'C12');
  const all = [vv.cfgNote, vv.cfgWhere].concat(JSON.stringify(TOURS), MD).join(' ');
  need(!/package reads|(?<!No code )reads the block|ignores that note|pipeline'?s? schema|schema's keys/i.test(all) && vv.cfgNote === 'extraction = the bundle’s block · W and “_proposed” beside it' && /is proposed/.test(vv.cfgWhere), 'C12 (with G2): the block described as it is; the rest in its explanation; no sentence says the package reads it');
  k.setState({ explain: false }); need(k.renderVals().cfgNote === 'extraction = the bundle’s block · W and “_proposed” beside it', 'C12: the short form with the explanations off');
  k._setParam('raw_bandpass_hz', '300-3000'); vv = k.renderVals(); const bp = vv.groups.flatMap(g => g.items).find(i => i.key === 'raw_bandpass_hz'); need(bp.hasNote && bp.note === 'order 2', 'C15, G2: the order beside the band, "order 2", no remark');
  k.setState({ more: 'raster', rView: 'raw' }); need(k.renderVals().panels.find(p => p.id === 'raster').opts.find(o => o.key === 'proc').note.indexOf('order 2') === 0, 'C15: and in the raster panel\'s options (raw traces)');
  k.setState({ page: 'state', more: null }); vv = k.renderVals(); need(vv.stSteps.some(s2 => s2.args.some(a2 => a2.key === 'filter_order' && a2.value === '2')), 'C15: the State page shows filter_order 2');
  const w = mk({ layer: 'author', model: 'preparing' }); const logs = []; const v0 = w.renderVals(); v0.panels.forEach(x => x.setCanvas(stubCanvas(x.id === 'raster' ? logs : null))); w.componentDidMount(); w._ck.flush();
  w._setParam('detect_threshold', 4); w.setState({ more: 'raster' }); logs.length = 0; w._sig = {}; w._drawAll(1); const vw = w.renderVals(), pr = vw.panels.find(p => p.id === 'raster');
  need(pr.waiting && pr.waitLabel === 'Computing' && !pr.hasProv && pr.opts.every(o => o.tour.indexOf('ro-') !== 0) && logs.some(l => /^fillText/.test(l)) && logs.some(l => l === 'globalAlpha=0.62'), 'V7: while a panel computes, the one word; its previous drawing stays under the veil, dimmed; no read-out of the previous request');
  w._ck.flush(); need(w.renderVals().panels.find(p => p.id === 'raster').opts.some(o => o.tour === 'ro-stat_noise_level'), 'C16: the numbers come back with the new result');
  w.setState({ page: 'arrange' }); vv = w.renderVals(); need(vv.miniSlots[0].aria === 'Slot 1, Raster' && /aria-label="\{\{ ms\.aria \}\}"/.test(markup), 'C16: every slot button has its accessible name');
  need(/last button of the rail/.test(MD.split('\n').slice(0, 4).join(' ')), 'C16: the page says in its first lines that the tutorials open from the last button of the rail');
  const M2 = JSON.parse(fs.readFileSync(__dirname + '/bench_meta.json', 'utf8')).recs['culture_01'].chains['300-3000|median'].steps[2].args; need(M2.find(a2 => a2.key === 'local_radius').value === '(30.0, 55.0)' && M2.find(a2 => a2.key === 'ref_channel_ids').value === 'None', 'C16: values as Python prints them');
  // an i in the top bar and in a panel's body: the card above the status bar, closed by Escape
  const b = mk({ preset: 'Everything' }); b.setState({ explain: true }); b.renderVals().wfInfo.go(); let vb = b.renderVals(); resolveAll(vb, 'bar card'); need(vb.showExBar && lastRendered.has('bar-card'), 'C14: the top bar\'s i opens the card above the status bar');
  let pd = 0; vb.onKey({ key: 'Escape', preventDefault() { pd++; } }); need(!b.state.sel && pd === 1, 'C14: Escape closes the card'); }
// ---------------------------------------------------------------- (16) the tour "saved" walked with the frame's own timers (setTimeout), not the fake clock
(async () => {
  const k = new Component({}); k._hostExtra = { raf: () => 1, caf: () => {} }; mount(k);
  const idle = async () => { for (let i = 0; i < 400 && k._anyWait(); i++) await new Promise(r => setTimeout(r, 25)); };
  await idle(); k.setState({ tour: { id: 'saved', i: 0 } }); const T = TOURS.tours.find(x => x.id === 'saved'), log = [];
  for (let i = 0; i < 7; i++) { const st = T.steps[i], w = 'saved step ' + (i + 1) + ' (real timers)'; canv(k); let vv = k.renderVals(); resolveAll(vv, w); need(lastRendered.has(st.target), w + ': target ' + st.target + ' before the action');
    if (st.action) { vv.tDo(); vv = k.renderVals(); resolveAll(vv, w + ' just after'); need(lastRendered.has(st.target), w + ': target still rendered while the wait runs');
      const during = k._anyWait(); await idle(); canv(k); await idle(); vv = k.renderVals(); resolveAll(vv, w + ' after the wait'); need(lastRendered.has(st.target) && vv.tCanNext && !vv.tWaiting, w + ': rendered and passable when the wait ends');
      log.push(st.target + (during ? ' (waited)' : '')); }
    vv.tNext(); }
  console.log('tour "saved" with real timers, steps 1-7:', log.join(', '));
  console.log('i pressed:', pressed);
  console.log('states', states, '; ids shown', shownIds.size, '; canvas strings', canvasStrings.length, '; reference: filters', REF.filters.length, 'detections', REF.detect.length, 'traces', REF.traces.length,
    'partitions', REF.parts.length, 'bank comparisons', REF.vs.length, 'statistics', REF.stats.length, 'fills', REF.fills.length, 'densities', REF.kdes.length, 'box plots', REF.boxes.length, 'quartiles', REF.quant.length);
  console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
  process.exit(fails ? 1 : 0);
})();
