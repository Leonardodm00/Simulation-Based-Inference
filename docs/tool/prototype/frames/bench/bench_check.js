// node bench_check.js : the workbench's component, run with a stand-in for the canvas runtime's DCLogic (setState
// merges and calls componentDidUpdate, as React does), a fake clock for the simulated waits and a stub canvas.
// The D-218 working layout:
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
const C13_TEXT = /^(cTitle|sbMark|metaNoSiText|cfgWhere|tg\.t|t\.|tT|tour)/;
const DATA_ONLY = /^(cfgJson|stPipe|arrJson|it\.(key|value)|ca\.(key|value)|td\.t|th\.t|cs\.full|c\.code|o\.code|fixItem\.code|applyWhere|cachePath|metaLib|ovAria|ts\.(where|when|what))/;
const DATA_HOLES = { test: h => C13_TEXT.test(h) || DATA_ONLY.test(h) };
const LAYERS = ['guided', 'standard', 'expert', 'author'], MODES = ['loaded', 'preparing'], KINDS = ['raw', 'trains'], BANKS = ['synth', 'illustrative'];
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
const c = mk(); mount(c); c._ck.flush();
let v = c.renderVals(); resolveAll(v, 'initial');
need(c._layer() === 'guided' && c._mode() === 'loaded' && c._kind() === 'raw' && c._bankK() === 'synth' && !c._explainOn() && c._pal() === 'rose' && c._wf() === 'full' && c._ref() === 'bank' && c._page() === null && c._presetK() === 'Signal',
  'defaults: guided, a loaded model, raw, the synthetic bank, explanations off, rose, the full pipeline, the reference known, no page open, the preset Signal');
need(!lastRendered.has('sheet') && lastRendered.has('rail') && lastRendered.has('statusbar') && lastRendered.has('topbar') && v.panels.map(p => p.id).join() === 'raw,raster,trace', 'at rest: the top bar, the rail, the panels, the status bar; no page');
let states = 0;
LAYERS.forEach((L, li) => MODES.forEach(M => KINDS.forEach(K => BANKS.forEach(B => [false, true].forEach(ex => WFS.forEach(W => REFS.forEach(RF => {
  c.setState({ layer: L, mode: M, kind: K, bank: B, explain: ex, workflow: W, reference: RF, sel: null, rec: 0, page: null, more: null }); c._ck.flush();
  PAGES.forEach(PG => { c._noDU = true; c.state = Object.assign({}, c.state, { page: PG }); c._noDU = false; const vv = c.renderVals(); states++;
    const tag = [L, M, K, B, ex, W, RF, PG].join(' '); resolveAll(vv, tag);
    need(lastRendered.has('sheet') === !!PG && (!PG || PG === 'tours' || lastRendered.has('page-' + PG)), tag + ': one page at a time');
    PAGES.filter(q => q && q !== PG).forEach(q => need(!lastRendered.has('page-' + q), tag + ': no other page'));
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
      need(lastRendered.has('group-raw') === (K === 'raw') && lastRendered.has('group-det') === (K === 'raw'), tag + ': raw signal and detection only for raw voltage'); }
    idsOk(vv, tag);
    if (!ex) { const run = runText(); need(run.length === 0, tag + ': explanations off, no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
    else if (B === 'synth' && M === 'loaded' || L === 'author') pressAll(c, tag);
  });
})))))));
console.log('states resolved:', states);
// every preset x layer x kind: every panel with its options open
{ const k = mk(); mount(k); k._ck.flush(); let pops = 0;
  Object.keys(PANELS.presets.bench).forEach(PR => LAYERS.forEach(L => KINDS.forEach(K => [false, true].forEach(ex => {
    k.setState({ preset: PR, zones: null, layer: L, kind: K, explain: ex, more: null, sel: null }); canv(k); k._ck.flush(); const vv0 = k.renderVals(); resolveAll(vv0, 'preset ' + PR);
    need(vv0.panels.map(p => p.id).sort().join() === Object.values(PANELS.presets.bench[PR]).filter(p => p !== 'checks' || k._cstate() === 'known').sort().join(), PR + ': its panels');
    vv0.panels.forEach(p => { k.setState({ more: p.id }); const vv = k.renderVals(), tag = [PR, L, K, ex, 'more', p.id].join(' '); pops++; resolveAll(vv, tag);
      need(lastRendered.has('popover') && lastRendered.has('more-' + p.id) && lastRendered.has('expand-' + p.id), tag + ': the popover, the header\'s two buttons');
      idsOk(vv, tag); pressAll(k, tag); if (!ex) { const run = runText(); need(run.length === 0, tag + ': no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
      // the explanation in the popover's foot
      const inf = infosIn(vv.panels.find(q => q.id === p.id).opts)[0]; if (inf && ex) { inf.go(); const v2 = k.renderVals(); resolveAll(v2, tag + ' explained'); need(v2.panels.find(q => q.id === p.id).exOn && lastRendered.has('explain-card') && !v2.showExSheet && !v2.showExBar, tag + ': the explanation in the popover\'s foot'); k.setState({ sel: null }); }
    }); k.setState({ more: null });
  })))); console.log('popovers resolved:', pops); }
// every explanation opened with the switch on, in every layer, from a page
{ const k = mk(); mount(k); k._ck.flush(); const L2 = LAYERS;
  ['settings', 'comply', 'meta', 'state', 'arrange'].forEach(PG => L2.forEach((L, li) => { k.setState({ layer: L, explain: true, page: PG, sel: null, more: null, mode: 'loaded' });
    infosIn(k.renderVals()).forEach(inf => { if (!inf.show || inf.at !== 'sheet') return; inf.go(); const vv = k.renderVals(); resolveAll(vv, 'explain ' + inf.id + ' ' + L);
      need(vv.showExSheet && vv.exFound && vv.exSections.length === [1, 4, 7, 9][li] && lastRendered.has('sheet-foot'), inf.id + ': explained at ' + L + ' in the page\'s foot'); k.setState({ sel: null }); }); }));
  k.setState({ explain: false, sel: 'w_size_s' }); need(!k.renderVals().showExSheet, 'explanations off: no explanation, even with a selection'); }
// every statistic listed has its id and text, in every layer; the layer decides how many
LAYERS.forEach((L, li) => { const k = mk({ layer: L }); const SL = k._statList(); need(SL.length === [2, 5, 9, 9][li], L + ': ' + SL.length + ' statistics listed');
  SL.forEach(q => { const E = k._explain(q.id, L); shownIds.add(q.id); need(E.found && ALLIDS.indexOf(q.id) >= 0, L + ': the statistic ' + q.id + ' has its text'); });
  need(SL.filter(q => q.proposed).map(q => q.id).join() === (li >= 2 ? 'stat_noise_level,stat_peak_amplitude' : ''), L + ': noise level and peak amplitude listed as proposed in the expert and author layers only'); });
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
{ const k = mk({ layer: 'guided', model: 'preparing' }); need(!k._setParam('w_size_s', 0.02) && k._cfg().w_size_s === 0.01, 'guided: nothing editable');
  need(!mk({ layer: 'author', model: 'loaded' })._setParam('w_size_s', 0.02), 'a loaded model: nothing editable, even in the author layer'); need(!mk({ layer: 'expert', model: 'preparing' })._setParam('w_size_s', 0.02), 'expert: read-only');
  const k4 = mk({ layer: 'author', reference: 'none' }); need(k4._mode() === 'preparing' && k4._cfg().w_size_s === 0.02 && k4._W() === 256, 'no simulated data: no model loaded; the extractor\'s defaults and W 256'); }
// the source group, the span, the overview, the recordings, the kind, the bank, the model mode
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); k.setState({ page: 'settings' }); canv(k); k._ck.flush(); const src = () => k.renderVals().groups[0].items, by = key => src().find(i => i.key === key);
  need(src().map(i => i.key).join() === 'mode,bank,folder,rec,kind,fs', 'the Source group: model, simulated data, folder, recording, kind, rate');
  by('mode').chips[0].pick(); need(k._mode() === 'loaded', 'model chips: loaded'); by('mode').chips[1].pick(); need(k._mode() === 'preparing', 'model chips: preparing');
  by('rec').list[3].pick(); need(k._recI() === 3, 'a recording picked'); by('kind').chips[1].pick(); need(k._kind() === 'trains', 'spike trains picked'); by('kind').chips[0].pick();
  by('bank').chips[1].pick(); need(k._bankK() === 'illustrative' && k._W() === 256 && k._cfg().w_size_s === 0.02, 'the illustrative bank: its values'); k._ck.flush(); resolveAll(k.renderVals(), 'illustrative bank');
  by('bank').chips[0].pick(); k._ck.flush(); let vv = k.renderVals();
  vv.spanOpts.forEach(o => { o.pick(); k._ck.flush(); resolveAll(k.renderVals(), 'span ' + o.label); }); need(k._span().len === 30, 'span chips: the last raw one, 30 s');
  k.renderVals().spanNext(); k._ck.flush(); k.renderVals().spanPrev(); k._ck.flush();
  k.renderVals().ovClick({ clientX: 404, currentTarget: { getBoundingClientRect: () => ({ left: 0, width: 808 }) } }); need(Math.abs(k._span().t0 + k._span().len / 2 - k._span().T / 2) < 1, 'the overview strip moves the span where it is clicked');
  k.renderVals().ovKey({ key: 'ArrowRight' }); need(Math.abs(k._span().t0 + k._span().len / 2 - k._span().T / 2 - k._span().len / 2) < 1, 'arrow keys step the span');
  const byA = key => k.renderVals().groups.flatMap(g2 => g2.items).find(i => i.key === key); byA('region').chips[1].pick(); need(k._subI() === 1, 'next region'); byA('region').chips[0].pick(); need(k._subI() === 0, 'previous region');
  k.renderVals().setLen({ target: { value: '999' } }); need(k._span().len === 30, 'raw: at most 30 s'); k.renderVals().setLen({ target: { value: '0.2' } }); need(k._span().len === 1, 'raw: at least 1 s');
  k.renderVals().setStart({ target: { value: '50' } }); need(k._span().t0 === 50, 'the start typed in');
  k.setState({ kind: 'trains', len: undefined }); need(k._span().len === 60, 'spike trains: the default span 60 s'); k.renderVals().setLen({ target: { value: '999' } }); need(k._span().len === 300, 'spike trains: up to 300 s');
  k.setState({ kind: 'raw', len: undefined }); need(k._span().len === 10, 'raw: the default span 10 s'); }
// the top bar, the rail, the sheet, the workflow, the reference switch, the status bar
{ const k = mk(); mount(k); k._ck.flush(); let vv = k.renderVals();
  vv.railItems.forEach(r => { k.renderVals().railItems.find(q => q.id === r.id).pick(); need(k._page() === r.id, 'rail ' + r.id + ' opens its page'); resolveAll(k.renderVals(), 'page ' + r.id);
    need(k.renderVals().railItems.find(q => q.id === r.id).on && k.renderVals().sheetTitle === r.label, 'the rail marks the page; the sheet\'s title'); });
  const last = k._page(); k.renderVals().railItems.find(q => q.id === last).pick(); need(k._page() === null, 'a second click closes the page');
  k.renderVals().railItems[0].pick(); k.renderVals().closeSheet(); need(k._page() === null, 'the close button closes the page');
  k.renderVals().railItems[1].pick(); let pd = 0; k.renderVals().onKey({ key: 'Escape', preventDefault() { pd++; } }); need(k._page() === null && pd === 1, 'Escape closes the page');
  k.setState({ more: 'raw', page: 'meta' }); k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); need(!k.state.more && k._page() === 'meta', 'Escape closes the popover first');
  k.setState({ page: null }); k.renderVals().onKey({ key: 'Escape', preventDefault() { pd++; } }); need(pd === 1, 'Escape does nothing at rest');
  need(mk({ page: 'state' })._page() === 'state' && mk({ page: 'none' })._page() === null, 'prop page');
  vv = k.renderVals(); vv.toggleWf(); vv = k.renderVals(); resolveAll(vv, 'workflow list'); need(vv.wfMenuOn && lastRendered.has('workflow-menu') && vv.wfItems.map(w => w.label).join('|') === 'Infer from a recording|Preprocess and infer|Full pipeline, with training|Preprocess a recording', 'the workflow list: four, no diagnosis');
  vv.wfItems[3].pick(); need(k._wf() === 'prepro' && !k.state.wfMenu && k._cstate() === 'off', 'a workflow picked; the list closes');
  ['infer', 'quick', 'full', 'prepro', 'diag'].forEach(w => need(mk({ workflow: w })._wf() === (w === 'diag' ? 'full' : w), 'prop workflow ' + w));
  k.setState({ workflow: 'full', page: 'comply' }); vv = k.renderVals(); vv.refChips[0].pick(); need(k._ref() === 'none' && k._cstate() === 'none', 'the prototype switch: no simulated data');
  resolveAll(k.renderVals(), 'state (ii)'); need(lastRendered.has('comply-fix'), 'state (ii): the one field that fixes it'); k.renderVals().fixItem.chips[0].pick(); need(k._ref() === 'bank' && k._cstate() === 'known', 'the field fixes it: the reference known');
  k.renderVals().refChips[0].pick(); k.renderVals().refChips[1].pick(); need(k._ref() === 'bank', 'the prototype switch back');
  vv = k.renderVals(); vv.stepsChips[0].pick(); need(k._page() === 'state', 'a status chip opens the State page'); k.renderVals().openComply(); need(k._page() === 'comply', 'the compliance mark opens the Compliance page');
  vv = k.renderVals(); vv.layerTabs.forEach(t => { t.pick(); resolveAll(k.renderVals(), 'layer ' + t.label); }); vv.palettes.forEach(p => { p.pick(); resolveAll(k.renderVals(), 'palette ' + p.label); });
  k.renderVals().toggleExplain(); need(k._explainOn(), 'Explanations on'); k.renderVals().toggleExplain(); need(!k._explainOn(), 'Explanations off');
  k.renderVals().toggleMenu(); resolveAll(k.renderVals(), 'tutorials list'); need(k._page() === 'tours' && lastRendered.has('sheet') && lastRendered.has('tour-list') && lastRendered.has('link-explainer') && lastRendered.has('link-main'), 'C10: the tutorials open as the sheet page tours, with the explainer and the main view'); k.renderVals().toggleMenu(); need(k._page() === null, 'and close');
  const topbar = markup.slice(markup.indexOf('<header'), markup.indexOf('</header>')), rail = markup.slice(markup.indexOf('<nav class="wb-rail"'), markup.indexOf('</nav>', markup.indexOf('<nav class="wb-rail"')));
  need(topbar.indexOf('tutorials') < 0 && /data-tour="tutorials"/.test(rail) && rail.indexOf('data-tour="tutorials"') > rail.indexOf('</sc-for>') && /wb-grow/.test(rail.slice(rail.indexOf('</sc-for>'))), 'C10: no Tutorials in the top bar; the rail\'s last button, at its foot, apart from the pages');
  need(['layout-name', 'workflow', 'link-analysis', 'layers', 'explain-switch', 'pause', 'palettes'].every(t => topbar.indexOf('data-tour="' + t + '"') >= 0) && (topbar.match(/data-tour="/g) || []).length === 8, 'the top bar holds only what D-218 lists (and the workflow\'s i)');
  need(/title="\{\{ analysisHover \}\}"/.test(markup) && /selection is not carried over here/.test(k.renderVals().analysisHover), 'the link to the analysis says once, in its hover text, that the selection is not carried over'); }
// the configuration block: the code's keys and order, detection null for trains, the proposed settings under _proposed (C3); copy
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._setParam('raw_bandpass_hz', '300-3000'); k._setParam('mfr_max_hz', 5); k._ck.flush();
  let B = JSON.parse(k.renderVals().cfgJson); need(Object.keys(B).join() === 'extraction,W,_proposed' && Object.keys(B.extraction).join() === k._core().P.EXTRACTION_KEYS.join() && Object.keys(B.extraction.detection).join() === k._core().P.DETECTION_KEYS.join(), 'the block: extraction in the code order, W, _proposed');
  need(JSON.stringify(B._proposed) === JSON.stringify({ raw_bandpass_hz: [300, 3000], raw_reference: null, mfr_max_hz: 5 }) && !('proposed' in B), 'the proposed settings only under "_proposed" (C3)');
  k.setState({ kind: 'trains' }); B = JSON.parse(k.renderVals().cfgJson); need(B.extraction.detection === null && B._proposed.raw_bandpass_hz === null, 'spike trains: detection null, no filter');
  k.setState({ mode: 'loaded' }); B = JSON.parse(k.renderVals().cfgJson); need(B._proposed.mfr_max_hz === null && B.extraction.w_size_s === 0.01 && B.W === 18000, 'a loaded model: its own values, the edits set aside');
  k.setState({ mode: 'preparing', kind: 'raw', page: 'settings' }); k._setParam('detect_exclude_sweep_ms', 0.05); k.setState({ explain: true }); const vv = k.renderVals();
  need(vv.groups.flatMap(g => g.items).find(i => i.key === 'detect_exclude_sweep_ms').hasProb && vv.cfgProbs.length === 1, 'a zero-sample sweep flagged');
  vv.cfgCopy(); need(k._copied && k.renderVals().cfgCopyLabel === 'Copied', 'Copy');
  k.setState({ layer: 'expert' }); need(k.renderVals().cfgHasNote && /_proposed/.test(k.renderVals().cfgNote), 'expert: the block says today\'s package ignores the note');
  const cfgPy = fs.readFileSync('/home/claude/tool/hpc/pipeline/config.py', 'utf8'); need(/startswith\("_"\)/.test(cfgPy), 'the pipeline\'s config.py ignores a key starting with "_" (read in its source)'); }
// the panels' own options: every chip and slider of every popover, driven
{ const k = mk({ layer: 'author', source: 'trains' }); mount(k); k._ck.flush(); k.setState({ preset: 'Everything', zones: null }); canv(k); k._ck.flush(); let driven = 0;
  const pop = id => { k.setState({ more: id }); return k.renderVals().panels.find(p => p.id === id).opts; };
  ['raw', 'raster', 'trace', 'map', 'well', 'probe', 'windows', 'checks'].forEach(id => { pop(id).forEach((o, oi) => {
    (o.chips || []).forEach((ch, ci) => { if (!ch.pick || ch.dis) return; const o2 = pop(id)[oi]; if (!o2 || !o2.chips[ci]) return; o2.chips[ci].pick(); driven++; k._ck.flush(); canv(k); k._ck.flush(); resolveAll(k.renderVals(), 'option ' + id + ' ' + o.key + ' ' + ch.label); });
    if (o.isRange) { [o.min, o.max, (o.min + o.max) / 2].forEach(x => { const o2 = pop(id)[oi]; if (o2 && o2.set) { o2.set({ target: { value: String(x) } }); driven++; k._ck.flush(); resolveAll(k.renderVals(), 'range ' + id + ' ' + x); } }); } }); });
  console.log('panel options driven:', driven);
  // the statistic, the mode, the smoothing, the range, in every layer (map_smooth_um and the burst thresholds shown)
  k.setState({ more: 'map', mapMode: 'interp', mapSmooth: 60, mapStat: 'stat_burst', page: null }); LAYERS.forEach(L => { k.setState({ layer: L, explain: true }); const vv = k.renderVals(); resolveAll(vv, 'map options ' + L); idsOk(vv, 'map options ' + L);
    need(lastRendered.has('opt-msmooth') && (L === 'expert' || L === 'author' ? vv.panels.find(p => p.id === 'map').opts.some(o => o.info && o.info.id === 'burst_max_begin_isi_s') : true), L + ': the smoothing; the burst thresholds at the expert layer'); });
  need(k.renderVals().panels.find(p => p.id === 'map').opts.find(o => o.key === 'mmode').note === 'bilinear on the grid · SpikeInterface’s map triangulates', 'C1: the map says it is bilinear and that SpikeInterface triangulates (expert, author)');
  k.setState({ layer: 'standard', mapStat: 'stat_noise_level' }); need(k._stat().id !== 'stat_noise_level', 'a proposed statistic is never drawn');
  k.setState({ mapStat: 'stat_firing_rate', mapMode: 'cells', more: null }); k._ck.flush(); canv(k); k._sig = {}; k._drawAll();
  // the map's hover: the electrode and its value, or why it is a hole
  const g = k._geo.map, M = k._mapCells(), cell = M.cells.find(q => !q.why), hole = M.cells.find(q => q.why);
  const at = q => ({ clientX: g.x0 + (q.c + 0.5) * g.cs, clientY: g.y0 + (q.r + 0.5) * g.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  let mp = k.renderVals().panels.find(p => p.id === 'map'); mp.th.move(at(cell)); mp = k.renderVals().panels.find(p => p.id === 'map'); resolveAll(k.renderVals(), 'map hover');
  need(mp.hasHover && mp.hoverText === 'e ' + cell.e + ' · row ' + cell.r + ', column ' + cell.c + ' · ' + k._fmtStat(k._stat(), cell.v), 'the hover gives the electrode and its value: ' + mp.hoverText);
  mp.th.move(at(hole)); mp = k.renderVals().panels.find(p => p.id === 'map'); need(/below the lower threshold|excluded by hand|undefined here|above the upper/.test(mp.hoverText), 'a hole\'s hover says why: ' + mp.hoverText);
  mp.leave(); need(!k.renderVals().panels.find(p => p.id === 'map').hasHover, 'the hover goes when the pointer leaves');
  // the probe panel: a click chooses or excludes
  const gp = k._geo.probe, ids = k._rec().ids, C0 = k._rec().coords, pat = e => ({ clientX: gp.x0 + (C0[e][1] + 0.5) * gp.cs, clientY: gp.y0 + (C0[e][0] + 0.5) * gp.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  k.setState({ pick: null, probeTool: 'choose', hand: [] }); let pp = k.renderVals().panels.find(p => p.id === 'probe'); pp.th.down(pat(ids[20])); need(k._chosen().indexOf(ids[20]) >= 0 && k._pickS().mode === 'some', 'a click on the probe chooses');
  k.setState({ probeTool: 'exclude' }); const m0 = k._members()[0], before = JSON.stringify(k._part().subs); pp = k.renderVals().panels.find(p => p.id === 'probe'); pp.th.down(pat(m0)); k._ck.flush();
  need(k._hand().indexOf(m0) >= 0 && JSON.stringify(k._part().subs) !== before && k._part().subs.every(s2 => s2.members.indexOf(m0) < 0), 'a click with Excludes rules the electrode out of the regions');
  k._sig = {}; k._drawAll(); need(k._mapCells().cells.find(q => q.e === m0).why === 'hand' && k._lastD.probe.cells.find(q => q.e === m0).hand, 'the excluded electrode: a hole on the map, a cross on the probe');
  need(k._mapCells().summary.n === k._mapCells().cells.filter(q => !q.why).length, 'C8: the whole well counts only the electrodes defined, not excluded, within the thresholds');
  pp.th.down(pat(m0)); need(k._hand().indexOf(m0) < 0, 'a second click brings it back'); }
// the Arrangement page: zones, panels, removing, presets, my arrangement, reset, the JSON
{ const k = mk({ layer: 'expert', source: 'trains' }); mount(k); k._ck.flush(); k.setState({ page: 'arrange' }); let vv = k.renderVals(); resolveAll(vv, 'arrange');
  need(vv.zoneCells.length === 8 && vv.panelList.map(p => p.id).join() === 'probe,map,well,raw,raster,trace,windows,checks' && vv.presetChips.map(p => p.label).join() === 'Signal,Activity,Window,Everything', 'the zones, the registry\'s panels, the presets');
  need(vv.showArrJson && JSON.parse(vv.arrJson).z1 === 'raw', 'the arrangement as its JSON at the expert layer');
  vv.zoneCells[2].pick(); vv = k.renderVals(); need(k.state.zoneSel === 'z3' && vv.panelList.every(p => !p.dis), 'a zone chosen: the panels can be placed'); vv.panelList.find(p => p.id === 'map').pick();
  need(k._zones().z3 === 'map' && k._presetK() === 'mine' && !k.state.zoneSel, 'a panel placed: my arrangement'); canv(k); k._ck.flush(); resolveAll(k.renderVals(), 'mine');
  k.renderVals().zoneCells[3].pick(); k.renderVals().panelList.find(p => p.id === 'map').pick(); need(k._zones().z4 === 'map' && !k._zones().z3, 'placing a panel again moves it');
  k.renderVals().zoneCells.find(z => z.z === 'z4').remove(); need(!k._zones().z4, 'removed with one click');
  k.renderVals().presetChips[1].pick(); need(k._presetK() === 'Activity' && k._zones().z1 === 'map', 'a preset'); vv = k.renderVals(); need(vv.presetChips.some(p => p.label === 'My arrangement'), 'my arrangement kept among the presets');
  vv.presetChips.find(p => p.label === 'My arrangement').pick(); need(k._presetK() === 'mine' && k._zones().z5 === 'raster' && !k._zones().z4, 'my arrangement back'); k.renderVals().resetArr(); need(k._presetK() === 'Signal', 'Reset: the default');
  Object.keys(PANELS.presets.bench).forEach(P => need(mk({ preset: P })._presetK() === P, 'prop preset ' + P));
  k.setState({ zones: {}, preset: 'mine', mine: {} }); vv = k.renderVals(); resolveAll(vv, 'no panel'); need(vv.noPanels && vv.panels.length === 0 && k._views().length === 0, 'no panel placed: nothing computed'); vv.openArrange(); }
// the Metadata page's filter
{ const k = mk(); mount(k); k._ck.flush(); k.setState({ page: 'meta' }); k.renderVals().setMetaQ({ target: { value: 'gain' } }); const vv = k.renderVals(); resolveAll(vv, 'meta filter');
  need(vv.metaGroups.every(g => g.items.every(it => /gain/i.test(it.key + it.value))) && vv.chTable.columns.map(c2 => c2.t).join() === "get_channel_ids(),get_property('gain_to_uV')", 'the filter narrows the keys and the columns');
  k.renderVals().setMetaQ({ target: { value: '' } }); need(k.renderVals().metaGroups.reduce((t, g) => t + g.items.length, 0) > 40, 'an empty filter: every key'); }
// ---------------------------------------------------------------- (6) paused: no motion; the loop
{ const k = mk(); const logs = {}; const vv = k.renderVals(); vv.panels.forEach(x => { logs[x.id] = []; x.setCanvas(stubCanvas(logs[x.id])); }); logs.spin = []; vv.spinRef(stubCanvas(logs.spin));
  k.componentDidMount(); need(!!k._job.preview && k._frames.length === 1, 'a request computing: the waiting mark, the loop scheduled');
  resolveAll(k.renderVals(), 'computing'); const vc = k.renderVals(); need(vc.panels.some(x => x.waiting && /Computing .* %/.test(x.waitLabel) && x.simLabel === 'simulated wait') && vc.busy && /simulated wait/.test(vc.busySim) && lastRendered.has('status-busy'), 'the waiting label with what and the progress, labelled simulated; the status bar too');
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
  k._landLog = []; k._setParam('w_size_s', 0.02); k._ck.flush(); need(k._landLog.length === 2 && k._landLog.every(x => /^\["(counts|ifr)"/.test(x)), 'a bin change recomputes only the counts and the trace');
  need(k._views().join() === 'raw,raster,counts,ifr' && !k._R.stats && !k._R.windows, 'the preset Signal: no statistics, no windows computed');
  k.setState({ preset: 'Activity', zones: null }); canv(k); k._ck.flush(); need(k._views().join() === 'raw,raster,counts,ifr,stats' && k._R.stats && k._R.stats.key === k._want().stats, 'the preset Activity: the statistics of every electrode on the span');
  need(Object.keys(k._E).filter(q => q.indexOf(k._rawKey()) === 0).length === k._rec().ids.length, 'raw: the map\'s statistics from the detection of every electrode on the span');
  k.setState({ preset: 'Window', zones: null }); canv(k); k._ck.flush(); need(k._views().join() === 'raw,raster,counts,ifr,windows' && k._R.windows.key === k._want().windows, 'the preset Window: the windows over the whole recording'); }
// ---------------------------------------------------------------- (8) the saved results
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); let vv = k.renderVals();
  need(vv.panels.every(x => x.how === 'computed now · saved' && x.hasProv), 'first time: computed now, saved');
  k._setParam('gaussian_window_s', 0.1); k._ck.flush(); k._setParam('gaussian_window_s', 0.04);
  need(k._ck.q.length === 0 && k._R.ifr.how === 'read' && k.renderVals().panels.find(x => x.id === 'trace').how === 'read from the saved results · 2026-11-29 12:00', 'back to a value already computed: read from the saved results, no wait');
  k.setState({ rec: 1 }); need(k._ck.q.length === 0 && k._views().every(w => k._R[w].how === 'read' && k._R[w].date === '2026-11-27 16:42'), 'a recording processed before: read from the saved results without a wait');
  k.setState({ page: 'settings' }); vv = k.renderVals(); const rl = vv.groups[0].items.find(i => i.key === 'rec').list; need(rl[1].saved && rl[4].saved && !rl[0].saved, 'the folder list marks the processed recordings');
  vv.panels[0].recompute(); need(k._ck.q.length > 0 && k._job.preview, 'Recompute: a new computation with the waiting mark'); k._ck.flush(); need(k._R.raw.how === 'computed', 'Recompute computes it again');
  vv = k.renderVals(); vv.applyNow(); need(!k._job.apply && k.renderVals().applyHow === 'read from the saved results · 2026-11-27 16:42', 'Apply on a processed recording: read, no wait');
  k.setState({ rec: 0 }); k._ck.flush(); k.renderVals().applyNow(); need(!!k._job.apply && k.renderVals().applyWaiting && /Computing regions, part 1 of/.test(k.renderVals().applyWait) && k.renderVals().busy, 'Apply: the waiting mark and its progress, in the status bar too');
  resolveAll(k.renderVals(), 'applying'); k._ck.flush(); vv = k.renderVals(); resolveAll(vv, 'applied');
  need(vv.applyDone && vv.applyHow === 'computed now · saved' && /^9 regions × 2 windows = \(18, 1, 18 000\)$/.test(vv.applySummary) && /sbitool_cache\/R0_donor1_well1\/extraction\/$/.test(vv.applyWhere), 'Apply: computed now, saved, its summary: ' + vv.applySummary);
  need(vv.stepsChips.some(s2 => s2.label === 'applied') && vv.toolSteps.find(t => t.name === 'Windows').where.indexOf('whole recording') === 0, 'the status bar and the State page say it was applied');
  k.setState({ rec: 2 }); k._ck.flush(); k.setState({ rec: 0 }); k._ck.flush(); need(k._views().every(w => k._R[w].how === 'read'), 'after Apply the recording reads back');
  k.renderVals().applyRecompute(); need(!!k._job.apply, 'Recompute the whole recording'); k._ck.flush();
  k.renderVals().ovStatus.recompute(); need(!!k._job.overview, 'the overview recomputed'); k._ck.flush(); need(k._R.overview.how === 'computed', 'overview computed'); }
// ---------------------------------------------------------------- (9) the compliance port, against the real code; the three states
{ const k = mk(); const B = k._core().B;
  CASES.vs.forEach((cs, i) => { const js = B.extractionVsBank(cs.ext, cs.sidecar, 'x.json').message, py = REF.vs[i].py; need(js === py, 'bank comparison ' + i + ' equals sbitool/export.py _extraction_vs_bank'); });
  need(REF.vs.some(r => r.py === null) && REF.vs.filter(r => r.py !== null).length >= 6, 'passing and failing values compared');
  let CP = k._compliance(); need(CP.ok && CP.codeRows[1].ok === null && CP.codeRows[1].missing, 'synthetic bank: complies; the electrodes per region not recorded');
  k.setState({ layer: 'author', mode: 'preparing' }); k._setParam('w_size_s', 0.02); CP = k._compliance(); need(!CP.codeOk && /w_size_s is 0.02 but the simulated bank's sidecar w_size is 0.01/.test(CP.codeMessage), 'bin 0.02 s: refused by the code');
  need(k.renderVals().sbMark === '✗ refused by the code' && k.renderVals().sbMarkCol === 'var(--flag)', 'the status bar: refused, in the flag colour');
  k.setState({ ed: null }); k._setParam('window_bins', 256); CP = k._compliance(); need(CP.codeOk && !CP.propOk && k.renderVals().cTitle === 'Differs from the simulated windows', 'W 256: the code passes, the proposed check fails');
  k.setState({ ed: null }); need(k.renderVals().sbMark === '✓ complies' && k.renderVals().sbMarkCol === 'var(--ok)', 'in order: the reserved ok colour');
  k.setState({ explain: false }); k._setParam('mfr_threshold_hz', 2); mount(k); k._ck.flush(); { const vr = k.renderVals(); resolveAll(vr, 'refused partition'); need(vr.panels.every(p => p.hasEmpty && p.empty === 'No region · too few electrodes') && runText().length === 0, 'a refused partition: a short label in each panel'); }
  k.setState({ bank: 'illustrative', ed: null }); k._setParam('electrodes_per_subset', 4); CP = k._compliance(); need(!CP.codeOk && CP.codeRows[1].ok === false, 'illustrative bank: n_e compared by the code');
  k.setState({ explain: true, page: 'comply' }); const vv = k.renderVals(); resolveAll(vv, 'compliance reasons'); need(vv.hasReasons && vv.reasons.length >= 1 && lastRendered.has('checks-code') && lastRendered.has('checks-proposed') && lastRendered.has('checks-none'), 'state (iii): the three classes and the reasons');
  // the three states, by the workflow and the reference
  WFS.forEach(W => REFS.forEach(RF => { k.setState({ workflow: W, reference: RF, page: 'comply', preset: 'Everything', zones: null }); const v2 = k.renderVals(), cs = k._cstate(); resolveAll(v2, 'state ' + W + ' ' + RF);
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
  // the maps against SciPy: RegularGridInterpolator (linear), gaussian_filter for G[V] and G[M], the ratio where G[M] >= 0.5 (C1, C2)
  need(REF.maps.length >= 100 && REF.maps.every(m => m.interp_rel <= 1e-9 && m.smooth_rel <= 1e-9 && m.gvgm_rel <= 1e-9 && m.holes), 'maps: ' + REF.maps.length + ' cases, interpolation, G[V], G[M] and the ratio within 1e-9 relative of SciPy, holes identical');
  need(REF.maps.some(m => m.n_holes > 0), 'holes present in the map cases');
  need(REF.quant.every(q => q.rel <= 1e-12), 'the whole well\'s quartiles equal numpy.quantile');
  // the colour rule (C8)
  const B = mk()._core().B, ramp = PALJ.palettes.rose.seq1; need(B.rampColor(ramp, 0, 0, 6) === ramp[0] && B.rampColor(ramp, 6, 0, 6) === ramp[6] && B.rampColor(ramp, 3, 0, 6) === ramp[3] && B.rampColor(ramp, 5, 5, 5) === ramp[3] && B.rampColor(ramp, -1, 0, 6) === ramp[0] && B.rampColor(ramp, 9, 0, 6) === ramp[6], 'C8: the steps at t = 0, 1/6 .. 1; step 4 when hi = lo; clipped');
  const hx = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), mid = hx(B.rampColor(ramp, 0.5, 0, 6)), e0 = hx(ramp[0]), e1 = hx(ramp[1]); need(mid.every((x, i) => Math.abs(x - (e0[i] + e1[i]) / 2) <= 0.5), 'C8: linear in sRGB between the steps');
  // the frame's own path: the map's cells are statsOf on the frame's state
  const k = mk({ source: 'trains', preset: 'Activity' }); mount(k); k._ck.flush(); canv(k); k._ck.flush(); const M = k._mapCells(), sp = k._span(), rec = k._rec();
  need(M.cells.every(q => q.why || q.v === B.statsOf(rec.spikes[q.e], rec.fs, sp.t0, sp.t0 + sp.len, B.BURST_DEFAULT).rate), 'the map\'s values are the statistics of the preview span');
  k.setState({ mapStat: 'stat_mean_isi', layer: 'standard' }); const M2 = k._mapCells(); need(M2.cells.filter(q => !q.why).every(q => { const t = rec.spikes[q.e].map(x => x / rec.fs).filter(x => x >= sp.t0 && x < sp.t0 + sp.len); return t.length >= 2 && q.v === (t[t.length - 1] - t[0]) / (t.length - 1); }) && M2.cells.some(q => q.why === 'undefined' || q.why), 'C7: the mean ISI (s_n - s_1) / (n - 1), undefined below 2 spikes');
  k.setState({ mapMode: 'interp', mapSmooth: 60 }); k._sig = {}; k._drawAll(); const D = k._lastD.map; need(D.img && D.img.sigmaPx === 60 / (60 / 8) && D.drawnHoles === M2.cells.filter(q => q.why).length, 'the smoothed map: sigma = 60 um / 7.5 um per pixel; every hole drawn as a hole'); }
// ---------------------------------------------------------------- (14) the zones' geometry: every preset and 300 seeded random arrangements
{ const k = mk(), B = k._core().B; let n2 = 0;
  const verify = (Z, tag) => { const L = B.zoneLayout(Z), cells = {}; let ok = true, why = '';
    const occ = Object.keys(Z).filter(z => Z[z]); if (L.rects.length !== occ.length) { ok = false; why = 'one rect per panel'; }
    L.rects.forEach(r => { const z = +r.zone.slice(1) - 1; if (r.row !== Math.floor(z / 4) || r.col !== z % 4) { ok = false; why = 'a rect starts at its zone'; }
      if (r.row + r.rowSpan > 2 || r.col + r.colSpan > 4) { ok = false; why = 'inside the grid'; }
      for (let a2 = r.row; a2 < r.row + r.rowSpan; a2++) for (let b2 = r.col; b2 < r.col + r.colSpan; b2++) { const key = a2 + ',' + b2; if (cells[key]) { ok = false; why = 'disjoint'; } cells[key] = r.zone;
        if ((a2 !== r.row || b2 !== r.col) && Z['z' + (a2 * 4 + b2 + 1)]) { ok = false; why = 'stretches only into empty zones'; } } });
    // downwards first: a top zone with an empty, untaken zone below spans both rows; maximal to the right
    L.rects.forEach(r => { if (r.row === 0 && !Z['z' + (r.col + 5)] && r.rowSpan !== 2) { const taker = cells['1,' + r.col]; if (!taker || taker === r.zone) { ok = false; why = 'downwards first'; } }
      const nc = r.col + r.colSpan; if (nc <= 3) { let free = true; for (let a2 = r.row; a2 < r.row + r.rowSpan; a2++) if (Z['z' + (a2 * 4 + nc + 1)] || cells[a2 + ',' + nc]) free = false; if (free) { ok = false; why = 'stretches to the right as far as it can'; } } });
    // the room: the columns and rows no panel reaches collapse; the rectangles, in fractions, tile without overlap
    let area = 0; L.rects.forEach(r => { area += r.w * r.h; if (r.x < -1e-12 || r.y < -1e-12 || r.x + r.w > 1 + 1e-12 || r.y + r.h > 1 + 1e-12) { ok = false; why = 'in [0, 1]'; } });
    const holes = []; [0, 1].forEach(a2 => [0, 1, 2, 3].forEach(b2 => { if (L.rows.indexOf(a2) >= 0 && L.cols.indexOf(b2) >= 0 && !cells[a2 + ',' + b2]) holes.push(a2 + ',' + b2); }));
    if (occ.length && Math.abs(area + holes.length / (L.rows.length * L.cols.length) - 1) > 1e-9) { ok = false; why = 'the room is shared: area ' + area; }
    for (let i = 0; i < L.rects.length; i++) for (let j = i + 1; j < L.rects.length; j++) { const p = L.rects[i], q = L.rects[j]; if (p.x < q.x + q.w - 1e-9 && q.x < p.x + p.w - 1e-9 && p.y < q.y + q.h - 1e-9 && q.y < p.y + p.h - 1e-9) { ok = false; why = 'overlap'; } }
    n2++; need(ok, tag + ': ' + why + ' ' + JSON.stringify(Z)); return L; };
  Object.keys(PANELS.presets.bench).forEach(P => verify(PANELS.presets.bench[P], 'preset ' + P));
  const S = verify(PANELS.presets.bench.Signal, 'Signal'); need(JSON.stringify(S.rects.map(r => [r.panel, r.x, r.y, r.w, r.h])) === JSON.stringify([['raw', 0, 0, 1, 0.5], ['raster', 0, 0.5, 0.25, 0.5], ['trace', 0.25, 0.5, 0.75, 0.5]]), 'Signal: raw across the top, raster and trace below');
  const Wd = verify(PANELS.presets.bench.Window, 'Window'); need(Wd.rects.find(r => r.panel === 'probe').rowSpan === 2 && Wd.rects.find(r => r.panel === 'trace').w === 0.75, 'Window: the probe takes its column downwards, the trace the room to its right');
  need(verify({ z6: 'map' }, 'one panel').rects[0].w === 1 && verify({ z6: 'map' }, 'one panel').rects[0].h === 1, 'one panel alone takes the whole centre');
  let seed = 20261129; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }, PIDS2 = k._benchPanels();
  for (let i = 0; i < 300; i++) { const Z = {}, pool = PIDS2.slice(); for (let z = 1; z <= 8; z++) if (rnd() < 0.45 && pool.length) Z['z' + z] = pool.splice(Math.floor(rnd() * pool.length), 1)[0]; verify(Z, 'random ' + i); }
  // pixels: the centre's box beside the rail and the open page; every panel's body below its one-row header, inside the centre
  const G = k._GEO(); need(/style="height: \{\{ geo\.topH \}\}px"/.test(markup) && /style="height: \{\{ geo\.barH \}\}px"/.test(markup) && /style="width: \{\{ geo\.railW \}\}px"/.test(markup) && /style="width: \{\{ sheetW \}\}px"/.test(markup) && /style="height: \{\{ geo\.hdrH \}\}px"/.test(markup), 'the markup takes the bars, the rail, the sheet and the header from the logic');
  need(html.indexOf('.wb-zones{position:absolute;inset:' + G.inset + 'px}') >= 0 && html.indexOf('.wb-panel{position:absolute;box-sizing:border-box;padding:' + G.pad + 'px;') >= 0 && /\.wb-rail\{[^}]*box-sizing:border-box/.test(html) && /\.wb-sheet\{[^}]*box-sizing:border-box/.test(html), 'the CSS insets the logic assumes');
  [[1440, 900], [1280, 800], [1920, 1080], [1100, 700]].forEach(([vw, vh]) => PAGES.forEach(PG => Object.keys(PANELS.presets.bench).forEach(P => { k._noDU = true; k.state = Object.assign({}, k.state || {}, { page: PG, preset: P, zones: null }); k._noDU = false;
    const C = k._centreBox(vw, vh), bx = k._panelBoxes(vw, vh); n2++;
    need(C.x === G.railW + (PG ? (PG === 'meta' || PG === 'state' ? 460 : 360) : 0) && C.y === G.topH + 1 && C.h === vh - G.topH - G.barH - 2, vw + 'x' + vh + ' ' + PG + ': the centre takes the room the rail and the page leave');
    need(bx.every(b => b.x >= C.x - 1e-9 && b.x + b.w <= C.x + C.w + 1e-9 && b.y >= C.y - 1e-9 && b.y + b.h <= C.y + C.h + 1e-9 && b.body.h > 60 && b.body.w > 120), vw + 'x' + vh + ' ' + PG + ' ' + P + ': every panel inside the centre, its body below its header: ' + bx.map(b => b.panel + ' ' + Math.round(b.body.w) + 'x' + Math.round(b.body.h)).join(', ')); })));
  console.log('zone layouts verified:', n2); }
// ---------------------------------------------------------------- (15) the Metadata and State pages show exactly the dump of the real objects
{ const k = mk({ layer: 'expert' }); let nrec = 0;
  ['synth', 'illustrative'].forEach(bk => [0, 1, 2, 3, 4, 5].forEach(ri => KINDS.forEach(K => {
    k.setState({ bank: bk, rec: ri, kind: K, page: 'meta', metaQ: '' }); const vv = k.renderVals(), D = META.recs[bk + ':' + ri], tag = bk + ':' + ri + ' ' + K; resolveAll(vv, 'meta ' + tag); nrec++;
    need(D.name === k._recMeta().name, tag + ': the dump is of this recording');
    if (K === 'raw') { const want = [['recording', D.raw.recording], ['channels', D.raw.channels.calls], ['annotations', D.raw.annotations], ['probe', D.raw.probe], ['provenance', D.raw.provenance]];
      need(JSON.stringify(vv.metaGroups.map(g => [g.key, g.items.map(it => [it.key, it.value])])) === JSON.stringify(want.map(w => [w[0], w[1].map(it => [it.key, it.value])])), tag + ': the five groups are the dump, item for item');
      need(JSON.stringify(vv.chTable.columns.map(c2 => c2.t)) === JSON.stringify(D.raw.channels.columns) && JSON.stringify(vv.chTable.rows.map(r => r.cells.map(c2 => c2.t))) === JSON.stringify(D.raw.channels.rows), tag + ': the channel table is the dump, cell for cell');
      need(!lastRendered.has('meta-nosi') && lastRendered.has('meta-table'), tag + ': a SpikeInterface object');
      need(D.raw.channels.property_keys.indexOf('location') < 0 && D.raw.recording.some(it => it.key === 'get_property_keys()'), tag + ': C5, no location property in 0.106; what the dump holds is shown');
      // State: the chain for every band-pass and reference setting
      const kk = mk({ layer: 'author', model: 'preparing', bank: bk }); kk.setState({ rec: ri, page: 'state' });
      [[null, 'off'], ['300-3000', '300-3000'], ['300-5000', '300-5000']].forEach(([bp, bk2]) => ['none', 'median', 'average'].forEach(ref => { kk._setParam('raw_bandpass_hz', bp); kk._setParam('raw_reference', ref);
        const sv = kk.renderVals(), ch = D.chains[bk2 + '|' + ref]; resolveAll(sv, 'state ' + tag + ' ' + bk2 + ' ' + ref);
        need(JSON.stringify(sv.stSteps.map(s2 => [s2.full, s2.filt, s2.args.map(a2 => [a2.key, a2.value])])) === JSON.stringify(ch.steps.map(s2 => [s2['class'], s2.is_filtered, s2.args.map(a2 => [a2.key, a2.value])])) && sv.stPipe === ch.pipeline && sv.stFiltered === ch.is_filtered,
          tag + ' ' + bk2 + ' ' + ref + ': the chain, its arguments, is_filtered and the pipeline list are the dump\'s');
        need(ch.steps.length === 1 + (bp ? 1 : 0) + (ref !== 'none' ? 1 : 0) && lastRendered.has('state-pipeline') && (ch.steps.length === 1 || sv.stProposed), tag + ' ' + bk2 + ' ' + ref + ': the steps the settings stand for; proposed said'); })); }
    else { need(JSON.stringify(vv.metaGroups.map(g => g.items.map(it => [it.key, it.value]))) === JSON.stringify([D.trains.map(it => [it.key, it.value])]) && lastRendered.has('meta-nosi') && /No SpikeInterface object exists/.test(vv.metaNoSiText), tag + ': spike trains: the tool\'s Recording, and the page says no SpikeInterface object exists');
      k.setState({ page: 'state' }); const sv = k.renderVals(); resolveAll(sv, 'state trains'); need(sv.stSteps.length === 0 && sv.stNoSi, tag + ': no chain for spike trains'); }
  })));
  const V = JSON.parse(fs.readFileSync(__dirname + '/bench_meta.json', 'utf8')).verify;
  need(V.length === 8 && V.every(x => x.list_form_max_abs_diff === 0), 'apply_preprocessing_pipeline(raw, the list) gives the chained calls\' traces exactly, in all 8 settings');
  need(V.every(x => x.dict_form_warning.length === 1) && V.filter(x => /^raises|max \|difference\| [1-9]/.test(x.docstring_form)).length === 8, 'the dict form warns (deprecated); the docstring\'s "kwargs" form fails or differs: neither is shown (C4)');
  const FS2 = JSON.parse(fs.readFileSync(__dirname + '/bench_meta.json', 'utf8')).frame_vs_si; need(FS2.every(x => x.max_abs_diff_uV <= 0.05), 'the frame\'s processed voltage against SpikeInterface\'s chain: ' + FS2.map(x => x.setting + ' ' + x.max_abs_diff_uV.toExponential(1) + ' uV').join(', '));
  console.log('metadata pages compared:', nrec); }
// ---------------------------------------------------------------- (13) the expanded views, the probe, the shared window
function zmount(k) { const v = k.renderVals(); if (!v.zoomOn) return; const z = v.zv; z.stackRef && z.stackRef(stubCanvas()); z.bigRef && z.bigRef(stubCanvas()); if (z.showProbe) z.probeRef(stubCanvas()); k._sig = {}; k._drawAll(); }
{ const k = mk(); mount(k); k._ck.flush(); let zstates = 0;
  ['raw', 'raster', 'trace', 'map', 'well', 'probe', 'windows'].forEach(Z => LAYERS.forEach(L => KINDS.forEach(K => [false, true].forEach(ex => ['all', 'some'].forEach(pm => [null, 'settings'].forEach(PG => {
    if (K === 'trains' && Z === 'raw') return;
    k.setState({ zoom: Z, layer: L, kind: K, explain: ex, page: PG, pick: { mode: pm, ids: pm === 'some' ? k._members() : [] } }); zmount(k); canv(k); k._ck.flush(); const vv = k.renderVals(); zstates++;
    const tag = 'expanded ' + [Z, L, K, ex, pm, PG].join(' '); resolveAll(vv, tag); const stack = Z === 'raw' || Z === 'raster' || Z === 'trace';
    need(stack ? (vv.zoomOn && !lastRendered.has('zones') && lastRendered.has('zoom-back') && lastRendered.has('tzoom-z')) : (vv.panels.length === 1 && vv.panels[0].id === Z && vv.panels[0].w === 100 && vv.panels[0].h === 100), tag + ': the panel takes the centre');
    need(lastRendered.has('rail') && lastRendered.has('statusbar') && lastRendered.has('sheet') === !!PG, tag + ': the rail, the pages and the status bar stay');
    if (Z === 'raw' || Z === 'raster') need(lastRendered.has('probe') === (pm === 'some') && lastRendered.has('stack'), tag + ': the probe only for Some');
    if (!ex) { const run = runText(); need(run.length === 0, tag + ': no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 50)).join(' | ')); } else pressAll(k, tag);
  })))))); console.log('expanded states resolved:', zstates, '; i pressed so far:', pressed); k.setState({ zoom: null, page: null }); }
{ const k = mk(); mount(k); k._ck.flush(); k.setState({ sub: 1, t0: 12, explain: false });
  const snap = () => JSON.stringify(Object.keys(k.state).filter(q => ['zoom', 'v', 'ring', 'hover', 'more'].indexOf(q) < 0).sort().map(q => [q, k.state[q]]));
  const before = snap(), d0 = Object.assign({}, k._drawn); const args = []; let depth = 0; const so = k.setState; k.setState = function (u) { if (depth === 0) args.push(u); depth++; try { return so.call(this, u); } finally { depth--; } };
  k.renderVals().panels[0].expand(); k.setState = so; need(args.length === 1 && JSON.stringify(Object.keys(args[0]).sort()) === '["more","zoom"]' && k.state.zoom === 'raw', 'expanding is one setState');
  zmount(k); k._ck.flush(); k._sig = {}; k._drawAll(); const d1 = k._drawn;
  need(['raw', 'raster', 'trace'].every(v2 => (d1[v2] || 0) === (d0[v2] || 0)) && d1.zstack > 0, 'expanded: only the expanded view is drawn'); need(!k._job.preview, 'expanded: the other panels are not computed');
  k.renderVals().zv.zBack(); need(!k.state.zoom && snap() === before, 'Back returns to the same state');
  k.renderVals().panels[2].expand(); zmount(k); k._ck.flush(); let pd = 0; k.renderVals().onKey({ key: 'Escape', preventDefault() { pd++; } }); need(!k.state.zoom && pd === 1 && snap() === before, 'Escape returns to the same state');
  const th = k.renderVals().panels[1].th, ev = x => ({ clientX: x, currentTarget: { getBoundingClientRect: () => ({ left: 0, width: 800 }) } });
  th.down(ev(300)); th.up(ev(300)); need(!k.state.zoom, 'not yet: a double click may follow'); k._ck.flush(); need(k.state.zoom === 'raster', 'a click on a time panel expands it');
  k.renderVals().zv.zBack(); k.renderVals().tz.tzIn(); const a0 = k._tw().a; th.down(ev(300)); th.move(ev(200)); th.up(ev(200)); k._ck.flush(); need(!k.state.zoom && k._tw().a > a0, 'a drag pans the window and does not expand');
  th.down(ev(300)); th.up(ev(300)); th.dbl(); k._ck.flush(); need(!k.state.zoom && k._tw().fit, 'a double click fits and does not expand');
  const pm = k.renderVals().panels.find(p => p.id === 'raw'); pm.expand(); need(k.state.zoom === 'raw', 'the expand button'); k.renderVals().onKey({ key: 'Escape', preventDefault() {} }); }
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
  const leg = k.renderVals().zv.legend; need(leg.map(l => l.key).join() === 'chosen,region,below,above,hand' && new Set(leg.map(l => l.svg)).size === 5, 'the legend: five marks of different shapes');
  const pcv = stubCanvas(); k.renderVals().zv.probeRef(pcv); const wl = pcv._l.find(x => x.t === 'wheel'); let pdn = 0; wl.f({ deltaY: -100, deltaMode: 0, preventDefault() { pdn++; } }); need(k.state.pz > 1 && pdn === 1 && wl.o.passive === false, 'the wheel over the probe zooms the probe');
  k.renderVals().zv.setRowH({ target: { value: '48' } }); need(k._rowH() === 48, 'row height'); k.renderVals().zv.zScroll({ currentTarget: { scrollTop: 200 } }); need(k._zTop() === 200 || k._zTop() === 0, 'scroll');
  k.renderVals().zv.pickChips[0].pick(); need(k._pickS().mode === 'all', 'All chip'); k.renderVals().zv.pickChips[1].pick(); need(k._pickS().mode === 'some', 'Some chip'); }
{ const k = mk({ source: 'trains' }); mount(k); k._ck.flush(); k.setState({ zoom: 'trace' }); zmount(k); k._ck.flush(); let z = k.renderVals().zv; z.ovlChips[2].pick(); k._ck.flush(); k._sig = {}; k._drawAll();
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
  let allOk = true; for (let i = 0; i < 200; i++) { const r = rnd(), x = rnd() * 800, thx = k.renderVals().panels[i % 3].th;
    if (r < 0.5) wl.f(W(x, (rnd() - 0.5) * 2000)); else if (r < 0.7) wl.f(W(x, (rnd() - 0.5) * 900, { shiftKey: true })); else thx.key({ key: ['+', '-', '0', 'ArrowLeft', 'ArrowRight'][Math.floor(rnd() * 5)], preventDefault() {} }); allOk = allOk && ok(); }
  need(allOk, 'the window stays inside the span under 200 random events');
  k._sig = {}; k._drawAll(); need(['raw', 'raster', 'trace'].every(v2 => k._lastD[v2] && k._lastD[v2].t0 === k._tw().a && k._lastD[v2].len === k._tw().l), 'the time panels share one window');
  k._twFit(); k._sig = {}; k._drawAll(); const R0 = k._lastD.raw; need(R0.dotList.length > 0 && R0.dotList.every(p => R0.shown.some(ci => { const i = R0.peaks[ci].indexOf(p.s); return i >= 0 && R0.peakV[ci][i] === p.v; })), 'the raw panel: every dot on a detected peak, at its voltage'); }
// ---------------------------------------------------------------- (11) the tutorials
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/bench.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/bench.md', 'utf8');
need(TOURS.frame === 'PrepBench.dc.html' && TOURS.data.indexOf(NAMES.presets.synth) >= 0, 'the tour file names its frame and its data');
const staticTargets = new Set((markup.match(/data-tour="[^"{]*"/g) || []).map(x => x.slice(11, -1)));
const cT = mk(), DO = cT._tourDo(), OK = cT._tourOk(), PIDS = cT._params().map(p => p.id), BP = cT._benchPanels();
function targetExists(t) { if (staticTargets.has(t)) return true; let m;
  if ((m = /^ctl-(.+)$/.exec(t))) return PIDS.indexOf(m[1]) >= 0 || ['model', 'bank', 'folder', 'recording', 'kind', 'fs', 'region'].indexOf(m[1]) >= 0;
  if ((m = /^(panel|more|expand)-(.+)$/.exec(t))) return BP.indexOf(m[2]) >= 0; if ((m = /^rail-(.+)$/.exec(t))) return cT._PAGES().some(q => q[0] === m[1]);
  if ((m = /^plist-(.+)$/.exec(t))) return BP.indexOf(m[1]) >= 0; if (/^(zone|remove)-z[1-8]$/.test(t)) return true;
  if (/^meta-(recording|channels|annotations|probe|provenance)$/.test(t)) return true;
  return /^opt-(epage|proc|rsrc|tshow|mstat|mmode|msmooth|mrange|wstat|ptool|psel|phand|wsrc|copen)$|^dot-legend$|^group-(src|raw|det|elec|trace|win)$/.test(t); }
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
  ['group-src', 'group-raw', 'group-det', 'group-elec', 'group-trace', 'group-win', 'opt-tshow', 'opt-mstat', 'opt-mmode', 'opt-msmooth', 'opt-mrange', 'opt-ptool', 'opt-phand', 'meta-recording', 'meta-probe', 'zone-z3', 'plist-map']);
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
canvasStrings.forEach(s => scanText(s, 'canvas'));
need(canvasStrings.length > 100, 'canvas text was drawn and scanned: ' + canvasStrings.length);
need(badSeen.size === 0, 'no project name, decision id or campaign identifier in visible text: ' + [...badSeen].slice(0, 5).join(' | '));
need(['raw_bandpass_hz', 'raw_reference', 'mfr_max_hz', 'preview_span', 'cache_folder', 'source_kind', 'selected_recording', 'data_folder_recordings', 'excluded_electrodes',
  'map_statistic', 'map_mode', 'map_smooth_um', 'map_color_range', 'stat_well_summary', 'workflow_kind', 'panel_arrangement', 'arrangement_preset', 'compliance_status', 'reference_simulated_data',
  'state_chain', 'state_is_filtered', 'config_block', 'meta_recording', 'meta_channels', 'meta_annotations', 'meta_probe', 'meta_provenance', 'stat_spike_count', 'stat_firing_rate', 'stat_cv_isi',
  'stat_mean_isi', 'stat_burst', 'stat_burst_count', 'stat_burst_spike_fraction', 'stat_noise_level', 'stat_peak_amplitude', 'burst_max_begin_isi_s', 'burst_min_spikes'].every(id => shownIds.has(id)),
  'the layout\'s ids are all shown: missing ' + ['map_smooth_um', 'stat_burst_count', 'burst_max_begin_isi_s', 'stat_noise_level', 'meta_probe', 'state_is_filtered', 'excluded_electrodes'].filter(id => !shownIds.has(id)));

// C12: what the block is, said truthfully everywhere; C15: the order beside the band; C16: waiting mark, zone names, the page's first lines
{ const k = mk({ layer: 'author', model: 'preparing' }); k.setState({ page: 'settings', explain: true }); let vv = k.renderVals(); resolveAll(vv, 'C12');
  const all = [vv.cfgNote, vv.cfgWhere].concat(JSON.stringify(TOURS), MD).join(' ');
  need(!/package reads|(?<!No code )reads the block|ignores that note|pipeline'?s? schema|schema's keys/i.test(all) && /exactly the bundle’s extraction block/.test(vv.cfgNote) && /No code reads the block as a whole today/.test(vv.cfgNote) && /is proposed/.test(vv.cfgWhere), 'C12: the block described as it is; no sentence says the package reads it');
  k.setState({ explain: false }); need(k.renderVals().cfgNote === 'extraction = the bundle’s block · W and “_proposed” beside it', 'C12: the short form with the explanations off');
  k._setParam('raw_bandpass_hz', '300-3000'); vv = k.renderVals(); const bp = vv.groups.flatMap(g => g.items).find(i => i.key === 'raw_bandpass_hz'); need(bp.hasNote && /order 2/.test(bp.note) && /default order is 5/.test(bp.note), 'C15: the order beside the band in Settings');
  k.setState({ more: 'raw' }); need(k.renderVals().panels.find(p => p.id === 'raw').opts.find(o => o.key === 'proc').note.indexOf('order 2') === 0, 'C15: and in the raw panel\'s options');
  k.setState({ page: 'state', more: null }); vv = k.renderVals(); need(vv.stSteps.some(s2 => s2.args.some(a2 => a2.key === 'filter_order' && a2.value === '2')), 'C15: the State page shows filter_order 2');
  const w = mk({ layer: 'author', model: 'preparing' }); const logs = []; const v0 = w.renderVals(); v0.panels.forEach(x => x.setCanvas(stubCanvas(x.id === 'raw' ? logs : null))); w.componentDidMount(); w._ck.flush();
  w._setParam('detect_threshold', 4); w.setState({ more: 'raw' }); logs.length = 0; w._sig = {}; w._drawAll(1); const vw = w.renderVals(), pr = vw.panels.find(p => p.id === 'raw');
  need(pr.waiting && !pr.hasProv && pr.opts.every(o => o.tour.indexOf('ro-') !== 0) && !logs.some(l => /^fillText/.test(l) && !/^fillText\[""/.test(l)), 'C16: while a panel computes, no number of the previous request (no read-out, no drawn text)');
  w._ck.flush(); need(w.renderVals().panels.find(p => p.id === 'raw').opts.some(o => o.tour === 'ro-stat_noise_level'), 'C16: the numbers come back with the new result');
  w.setState({ page: 'arrange' }); vv = w.renderVals(); need(vv.zoneCells.every(z => /^Zone \d, /.test(z.aria)) && vv.zoneCells[0].aria === 'Zone 1, Raw voltage' && vv.zoneCells[1].aria === 'Zone 2, empty' && /aria-label="\{\{ zc\.aria \}\}"/.test(markup), 'C16: every zone button has its accessible name');
  need(/last button of the rail/.test(MD.split('\n').slice(0, 4).join(' ')), 'C16: the page says in its first lines that the tutorials open from the last button of the rail');
  const M2 = JSON.parse(fs.readFileSync(__dirname + '/bench_meta.json', 'utf8')).recs['illustrative:0'].chains['300-3000|median'].steps[2].args; need(M2.find(a2 => a2.key === 'local_radius').value === '(30.0, 55.0)' && M2.find(a2 => a2.key === 'ref_channel_ids').value === 'None', 'C16: values as Python prints them');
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
    'partitions', REF.parts.length, 'bank comparisons', REF.vs.length, 'statistics', REF.stats.length, 'maps', REF.maps.length, 'quartiles', REF.quant.length);
  console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
  process.exit(fails ? 1 : 0);
})();
