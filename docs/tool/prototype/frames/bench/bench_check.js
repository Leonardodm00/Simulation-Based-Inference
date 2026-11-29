// node bench_check.js : the workbench's component, run with a stand-in for the canvas runtime's DCLogic (setState
// merges and calls componentDidUpdate, as React does), a fake clock for the simulated waits and a stub canvas.
//  (1) every hole resolves in every layer x mode x source kind x bank x left / right panel hidden or shown x
//      explanations on / off; every sc-if / sc-for carries its hint;
//  (2) the read-only rule; (3) every control driven; (4) every shown parameter has an id and an explanation;
//  (5) explanations off: no running text; (6) paused: no motion; (7) a replaced request never lands;
//  (8) the saved results; (9) the compliance port against the real _extraction_vs_bank; (10) the numeric references
//  (bench_ref.json); (11) the tours; (12) the display-name scan over rendered values, canvas text, tours and page.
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
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails <= 40) console.log('FAIL', m); } }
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
TOK.forEach(t => { if (t.hole) t.attr = isAttr(t.at); });
let lastRendered = new Set(), lastTexts = [];
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [];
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
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); else if (typeof v !== 'function') { scanText(String(v), 'hole ' + t.hole); if (!t.attr) texts.push({ h: t.hole, v: String(v) }); } continue; }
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
['Preprocess.dc.html', 'Inspect.dc.html', 'Main.dc.html'].forEach(f => need(markup.indexOf('href="' + f + '"') >= 0, 'a link to ' + f));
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
  return { width: 0, height: 0, getContext: () => ctx, getAttribute: () => '100', parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 100 }) } }; }
function mount(c) { const v = c.renderVals(); v.views.forEach(x => x.setCanvas(stubCanvas())); v.ovCanvas(stubCanvas()); c.componentDidMount(); }
// ---------------------------------------------------------------- (1)-(5) every state
const LAYERS = ['guided', 'standard', 'expert', 'author'], MODES = ['loaded', 'preparing'], KINDS = ['raw', 'trains'], BANKS = ['synth', 'illustrative'];
const c = mk(); mount(c); c._ck.flush();
let v = c.renderVals(); resolveAll(v, 'initial');
need(c._layer() === 'guided' && c._mode() === 'loaded' && c._kind() === 'raw' && c._bankK() === 'synth' && !c._explainOn() && c._pal() === 'rose', 'defaults: guided, a loaded model, raw, the synthetic bank, explanations off, rose');
need(v.views.map(x => x.key).join() === 'raw,raster,counts,ifr', 'raw source: four stacked views');
const shownIds = new Set();
const RUN = /[a-z]{2,}[.!?:] [A-Za-z]|[.!?]$/;
let states = 0;
LAYERS.forEach((L, li) => MODES.forEach(M => KINDS.forEach(K => BANKS.forEach(B => [[true, true], [false, true], [true, false], [false, false]].forEach(([lo, ro]) => [false, true].forEach(ex => {
  c.setState({ layer: L, mode: M, kind: K, bank: B, leftOpen: lo, rightOpen: ro, explain: ex, sel: null, rec: 0 }); c._ck.flush(); const vv = c.renderVals(); states++;
  const tag = [L, M, K, B, lo, ro, ex].join(' '); resolveAll(vv, tag);
  need(vv.views.map(x => x.key).join() === (K === 'raw' ? 'raw,raster,counts,ifr' : 'raster,counts,ifr'), tag + ': the views of the kind');
  need(lastRendered.has('left') && lastRendered.has('right') && lastRendered.has('left-handle') && lastRendered.has('right-handle'), tag + ': the panels and their handles');
  need(lastRendered.has('bank') === lo && lastRendered.has('group-bin') === ro, tag + ': a hidden panel shows only its handle');
  need(lastRendered.has('group-raw') === (ro && K === 'raw') && lastRendered.has('group-det') === (ro && K === 'raw'), tag + ': raw signal and detection only for a raw source');
  const items = vv.groups.flatMap(g => g.items), edit = L === 'author' && M === 'preparing';
  need(items.every(it => (it.isRange || it.isSeg) === (edit && it.id !== 'grid_width' && it.id !== 'index_base' && it.id !== 'pitch_um')), tag + ': controls exactly when editable (author, preparing)');
  need(items.every(it => !it.proposed || ['raw_bandpass_hz', 'raw_reference', 'mfr_max_hz'].indexOf(it.id) >= 0) && items.filter(it => it.proposed).every(it => it.propLabel === 'proposed'), tag + ': proposed settings labelled');
  need(items.every(it => it.showCode === li >= 2), tag + ': the code keys from the expert layer');
  items.forEach(it => { shownIds.add(it.id); need(it.info.found === true && ALLIDS.indexOf(it.id) >= 0, tag + ': ' + it.id + ' has an id and a text'); });
  ['bankInfo', 'folderInfo', 'recInfo', 'kindInfo', 'fsInfo', 'spanInfo', 'cacheInfo', 'regionInfo', 'elecInfo', 'applyInfo'].forEach(k => { shownIds.add(vv[k].id); need(vv[k].found && ALLIDS.indexOf(vv[k].id) >= 0 && vv[k].show === ex, tag + ': ' + k + ' explained, its i only with the switch on'); });
  vv.views.forEach(w => w.stats.forEach(x => { shownIds.add(x.info.id); need(x.info.found && ALLIDS.indexOf(x.info.id) >= 0, tag + ': a number of ' + w.key + ' explained by ' + x.info.id); }));
  vv.codeRows.concat(vv.propRows, vv.noneRows).forEach(r => { shownIds.add(r.info.id); need(r.info.found && ALLIDS.indexOf(r.info.id) >= 0, tag + ': a compliance row explained'); });
  need(vv.views.every(w => w.showMath === (ex && li >= 2)), tag + ': formulas only in expert and author with the explanations on');
  if (!ex) { const run = lastTexts.filter(t => !/^(tT|tour|t\.|ovAria)/.test(t.h) && (t.v.length > 70 || RUN.test(t.v)));
    need(run.length === 0, tag + ': explanations off, no running text: ' + run.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
  need(vv.status && /simulated data|refuse|proposed/.test(vv.status), tag + ': a status line');
}))))));
// every explanation opened with the switch on, in every layer
const L2 = ['guided', 'standard', 'expert', 'author'];
function infos(vv) { return vv.groups.flatMap(g => g.items.map(i => i.info)).concat(['bankInfo', 'folderInfo', 'recInfo', 'kindInfo', 'fsInfo', 'spanInfo', 'cacheInfo', 'regionInfo', 'elecInfo', 'applyInfo'].map(k => vv[k]),
  vv.views.flatMap(w => w.stats.map(x => x.info)), vv.codeRows.concat(vv.propRows, vv.noneRows).map(r => r.info)); }
[...shownIds].forEach(id => L2.forEach((L, li) => { c.setState({ layer: L, explain: true, sel: null, rightOpen: false, kind: 'raw', leftOpen: true });
  const inf = infos(c.renderVals()).find(x => x.id === id); if (!inf) return; need(inf.show, id + ': an i button at ' + L); inf.go(); const vv = c.renderVals();
  resolveAll(vv, 'explain ' + id + ' ' + L); need(vv.showEx && vv.exFound && vv.exSections.length === [1, 4, 7, 9][li] && lastRendered.has('explain-card') && c._open('right'), id + ': explained at ' + L + ' in the right panel'); }));
c.setState({ explain: false }); need(!c.renderVals().showEx, 'explanations off: no explanation, even with a selection');
need(['raw_bandpass_hz', 'raw_reference', 'mfr_max_hz', 'preview_span', 'cache_folder', 'source_kind', 'selected_recording', 'data_folder_recordings'].every(id => shownIds.has(id)), 'the workbench ids are all shown');
// ---------------------------------------------------------------- (3) every control driven (author, preparing)
const a = mk({ layer: 'author', model: 'preparing' }); mount(a); a._ck.flush();
need(a._editable(), 'props layer and model are read');
a._params().filter(p => p.ctl !== 'ro').forEach(p => {
  const vals = p.ctl === 'seg' ? p.opts.map(o => o[0]) : p.ctl === 'rangeOff' ? [null, p.min_, p.max, (p.min_ + p.max) / 2] : [p.min_, p.max, (p.min_ + p.max) / 2];
  vals.forEach(x => { a.setState({ sel: null }); const vv0 = a.renderVals(), it = vv0.groups.flatMap(g => g.items).find(i => i.id === p.id);
    if (p.ctl === 'seg') it.opts.find(o => o.label === p.opts.find(q => q[0] === x)[1]).pick();
    else if (x === null) it.opts[0].pick(); else { if (!it.isRange) it.opts[1].pick(); a.renderVals().groups.flatMap(g => g.items).find(i => i.id === p.id).set({ target: { value: String(x) } }); }
    a._ck.flush(); const vv = a.renderVals(); resolveAll(vv, 'control ' + p.id + ' = ' + x);
    const got = a._get(p); need(x === null ? got === null : p.ctl === 'seg' ? got === x : Math.abs(got - x) <= p.step / 2 + 1e-9, p.id + ' set to ' + x + ' (got ' + got + ')');
    need(a._core().P.validate(a._cfg()).length === 0, p.id + ' = ' + x + ': the extraction block stays valid for the code');
    const want = a._want(); need(a._views().every(w => a._R[w] && a._R[w].key === want[w]) || !a._part().subs.length, p.id + ' = ' + x + ': every view redrawn on the new value'); });
  a.setState({ ed: null }); a._ck.flush(); });
{ const vv = a.renderVals(); vv.spanOpts.forEach(o => { o.pick(); a._ck.flush(); resolveAll(a.renderVals(), 'span ' + o.label); }); need(a._span().len === 60, 'span chips: the last, 60 s, fits the 400-s recording');
  vv.spanNext(); a._ck.flush(); vv.spanPrev(); a._ck.flush();
  a.renderVals().ovClick({ clientX: 404, currentTarget: { getBoundingClientRect: () => ({ left: 0, width: 808 }) } }); need(Math.abs(a._span().t0 + a._span().len / 2 - a._span().T / 2) < 1, 'the overview strip moves the span where it is clicked');
  a.renderVals().ovKey({ key: 'ArrowRight' }); need(Math.abs(a._span().t0 + a._span().len / 2 - a._span().T / 2 - a._span().len / 2) < 1, 'arrow keys step the span');
  a.renderVals().regionNext(); need(a._subI() === 1, 'next region'); a.renderVals().regionPrev(); need(a._subI() === 0, 'previous region');
  a.renderVals().pageNext(); need(a._page() === 1, 'next electrodes'); a.renderVals().pagePrev(); need(a._page() === 0, 'previous electrodes');
  a.renderVals().recItems[3].pick(); need(a._recI() === 3, 'a recording picked'); a.renderVals().kindChips[1].pick(); need(a._kind() === 'trains', 'spike trains picked');
  a.renderVals().bankChips[1].pick(); need(a._bankK() === 'illustrative' && a._W() === 256 && a._cfg().w_size_s === 0.02, 'the illustrative bank: its values'); a._ck.flush(); resolveAll(a.renderVals(), 'illustrative bank');
  a.renderVals().toggleCfg(); resolveAll(a.renderVals(), 'configuration open'); need(lastRendered.has('config-block'), 'the configuration block opens'); a.renderVals().palettes.forEach(p => { p.pick(); resolveAll(a.renderVals(), 'palette ' + p.label); });
  a.renderVals().toggleMenu(); resolveAll(a.renderVals(), 'tutorials list'); a.renderVals().toggleMenu(); }
// the configuration block: the code's keys and order, detection null for trains, the proposed settings apart
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._setParam('raw_bandpass_hz', '300-3000'); k._setParam('mfr_max_hz', 5); k._ck.flush();
  let B = JSON.parse(k.renderVals().cfgJson); need(Object.keys(B).join() === 'extraction,W,proposed' && Object.keys(B.extraction).join() === k._core().P.EXTRACTION_KEYS.join() && Object.keys(B.extraction.detection).join() === k._core().P.DETECTION_KEYS.join(), 'the block: extraction in the code order, W, proposed');
  need(JSON.stringify(B.proposed) === JSON.stringify({ raw_bandpass_hz: [300, 3000], raw_reference: null, mfr_max_hz: 5 }) && !('raw_bandpass_hz' in B.extraction), 'the proposed settings only under "proposed"');
  k.setState({ kind: 'trains' }); B = JSON.parse(k.renderVals().cfgJson); need(B.extraction.detection === null && B.proposed.raw_bandpass_hz === null, 'spike trains: detection null, no filter');
  k.setState({ mode: 'loaded' }); B = JSON.parse(k.renderVals().cfgJson); need(B.proposed.mfr_max_hz === null && B.extraction.w_size_s === 0.01 && B.W === 18000, 'a loaded model: its own values, the edits set aside');
  k.setState({ mode: 'preparing', kind: 'raw' }); k._setParam('detect_exclude_sweep_ms', 0.05); k.setState({ explain: true }); const vv = k.renderVals();
  need(vv.groups.flatMap(g => g.items).find(i => i.id === 'detect_exclude_sweep_ms').hasProb && vv.cfgProbs.length === 1, 'a zero-sample sweep flagged (it detects nothing)'); }
// guided and loaded: nothing editable through _setParam either
{ const k = mk({ layer: 'guided', model: 'preparing' }); need(!k._setParam('w_size_s', 0.02) && k._cfg().w_size_s === 0.01, 'guided: nothing editable');
  const k2 = mk({ layer: 'author', model: 'loaded' }); need(!k2._setParam('w_size_s', 0.02), 'a loaded model: nothing editable, even in the author layer');
  const k3 = mk({ layer: 'expert', model: 'preparing' }); need(!k3._setParam('w_size_s', 0.02), 'expert: read-only'); }
// ---------------------------------------------------------------- (6) paused: no motion; the loop
{ const k = mk(); const logs = {}; const vv = k.renderVals(); vv.views.forEach(x => { logs[x.key] = []; x.setCanvas(stubCanvas(logs[x.key])); }); vv.ovCanvas(stubCanvas([]));
  k.componentDidMount(); need(!!k._job.preview && k._frames.length === 1, 'a request computing: the waiting mark, the loop scheduled');
  resolveAll(k.renderVals(), 'computing'); need(k.renderVals().views.some(x => x.waiting && /Computing .* %/.test(x.waitLabel) && x.simLabel === 'simulated wait'), 'the waiting label with what and the progress, labelled simulated');
  const snap = t => { Object.keys(logs).forEach(q => logs[q].length = 0); k._drawAll(t); return JSON.stringify(logs); };
  const m1 = snap(1.0), m2 = snap(2.0); need(m1 !== m2, 'not paused: two frames a second apart differ (the check bites)');
  k.renderVals().togglePause(); need(k._paused() && /wb-still/.test(k.renderVals().rootCls), 'paused: the still class on the root');
  const f0 = k._frames.length; k._loop(); need(k._frames.length === f0, 'paused: the loop is not scheduled');
  const p1 = snap(1.0), p2 = snap(2.0); need(p1 === p2 && p1.length > 20, 'paused: two frames a second apart are identical, draw call for draw call');
  need(/\.wb-still,\.wb-still \*\{animation:none!important;transition:none!important\}/.test(html), 'paused: no CSS animation or transition');
  k.renderVals().togglePause(); k._loop(); need(k._frames.length === f0 + 1 || k._fr, 'resumed: the loop runs again');
  k._ck.flush(); need(!k._anyWait(), 'all landed'); const fl = k._frames.length; k._fr = null; k._loop(); need(k._frames.length === fl, 'nothing computing: no loop');
  k._hidden = true; k._ck = k._ck; k.componentWillUnmount(); need(k._tid.preview === null && !k._job.preview, 'unmount cancels the jobs'); }
// ---------------------------------------------------------------- (7) a newer request replaces an older one
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); k._landLog = [];
  k._setParam('detect_threshold', 4); const old = k._want().raw; need(!!k._job.preview, 'request A computing');
  k._ck.step(); k._setParam('detect_threshold', 9); const nw = k._want().raw;
  need(k.renderVals().groups.length > 0, 'controls stay usable while computing'); k._ck.flush();
  need(k._landLog.indexOf(old) < 0 && k._landLog.indexOf(nw) >= 0 && k._R.raw.key === nw, 'the replaced request never lands; the newer one does');
  k._landLog = []; k._setParam('w_size_s', 0.02); k._ck.flush(); need(k._landLog.length === 2 && k._landLog.every(x => /^\["(counts|ifr)"/.test(x)), 'a bin change recomputes only the counts and the trace: ' + k._landLog.map(x => x.slice(2, 8))); }
// ---------------------------------------------------------------- (8) the saved results
{ const k = mk({ layer: 'author', model: 'preparing' }); mount(k); k._ck.flush(); let vv = k.renderVals();
  need(vv.views.every(x => x.how === 'computed now · saved'), 'first time: computed now, saved');
  k._setParam('gaussian_window_s', 0.1); k._ck.flush(); k._setParam('gaussian_window_s', 0.04);
  need(k._ck.q.length === 0 && k._R.ifr.how === 'read' && k.renderVals().views.find(x => x.key === 'ifr').how === 'read from the saved results · 2026-11-29 12:00', 'back to a value already computed: read from the saved results, no wait');
  k.setState({ rec: 1 }); need(k._ck.q.length === 0 && k._views().every(w => k._R[w].how === 'read' && k._R[w].date === '2026-11-27 16:42') && k._R.overview.how === 'read', 'a recording processed before: read from the saved results without a wait');
  vv = k.renderVals(); need(vv.recItems[1].saved && vv.recItems[4].saved && !vv.recItems[0].saved, 'the folder list marks the processed recordings');
  vv.views[0].recompute(); need(k._ck.q.length > 0 && k._job.preview, 'Recompute: a new computation with the waiting mark'); k._ck.flush(); need(k._R.raw.how === 'computed', 'Recompute computes it again');
  vv = k.renderVals(); vv.applyNow(); need(!k._job.apply && k.renderVals().applyHow === 'read from the saved results · 2026-11-27 16:42', 'Apply on a processed recording: read, no wait');
  k.setState({ rec: 0 }); k._ck.flush(); k.renderVals().applyNow(); need(!!k._job.apply && k.renderVals().applyWaiting && /Computing regions, part 1 of/.test(k.renderVals().applyWait), 'Apply: the waiting mark and its progress');
  resolveAll(k.renderVals(), 'applying'); k._ck.flush(); vv = k.renderVals(); resolveAll(vv, 'applied');
  need(vv.applyDone && vv.applyHow === 'computed now · saved' && /^9 regions × 2 windows = \(18, 1, 18 000\)$/.test(vv.applySummary) && /sbitool_cache\/R0_donor1_well1\/extraction\/$/.test(vv.applyWhere), 'Apply: computed now, saved, its summary: ' + vv.applySummary);
  k.setState({ rec: 2 }); k._ck.flush(); k.setState({ rec: 0 }); k._ck.flush(); vv = k.renderVals(); need(k._views().every(w => k._R[w].how === 'read'), 'after Apply the recording reads back');
  vv.applyNow(); need(k.renderVals().applyHow.indexOf('read from the saved results') === 0, 'Apply again: read back'); vv.applyRecompute(); need(!!k._job.apply, 'Recompute the whole recording'); k._ck.flush();
  k.renderVals().ovStatus.recompute(); need(!!k._job.overview, 'the overview recomputed'); k._ck.flush(); need(k._R.overview.how === 'computed', 'overview computed'); }
// ---------------------------------------------------------------- (9) the compliance port, against the real code
{ const k = mk(); const B = k._core().B;
  CASES.vs.forEach((cs, i) => { const js = B.extractionVsBank(cs.ext, cs.sidecar, 'x.json').message, py = REF.vs[i].py;
    need(js === py, 'bank comparison ' + i + ' equals sbitool/export.py _extraction_vs_bank: ' + JSON.stringify(js) + ' vs ' + JSON.stringify(py)); });
  need(REF.vs.some(r => r.py === null) && REF.vs.filter(r => r.py !== null).length >= 6, 'passing and failing values compared');
  let CP = k._compliance(); need(CP.ok && CP.codeRows[1].ok === null && CP.codeRows[1].missing, 'synthetic bank: complies; the electrodes per region not recorded');
  k.setState({ layer: 'author', mode: 'preparing' }); k._setParam('w_size_s', 0.02); CP = k._compliance(); need(!CP.codeOk && /w_size_s is 0.02 but the simulated bank's sidecar w_size is 0.01/.test(CP.codeMessage) && !CP.propRows[1].ok && CP.propRows[0].ok, 'bin 0.02 s: refused by the code; W equal but 360 s differs from 180 s');
  k.setState({ ed: null }); k._setParam('window_bins', 256); CP = k._compliance(); need(CP.codeOk && !CP.propOk && k.renderVals().status === 'Does not match the simulated windows (proposed check)', 'W 256: the code passes, the proposed check fails');
  k.setState({ explain: false }); k._setParam('mfr_threshold_hz', 2); k._ck.flush(); { const vr = k.renderVals(); resolveAll(vr, 'refused partition'); need(vr.noRegions && !lastTexts.some(t => t.v.length > 70 || RUN.test(t.v)) && vr.refusedText === 'Refused · too few electrodes for the regions', 'a refused partition: a short label with the explanations off ' + vr.noRegions + ' ' + vr.refusedText + ' ' + lastTexts.filter(t => t.v.length > 70 || RUN.test(t.v)).map(t => t.h + '=' + t.v.slice(0, 50)).join('|')); }
  k.setState({ bank: 'illustrative', ed: null }); k._setParam('electrodes_per_subset', 4); CP = k._compliance(); need(!CP.codeOk && CP.codeRows[1].ok === false && /electrodes_per_subset is 4/.test(CP.codeMessage), 'illustrative bank: n_e compared by the code');
  k.setState({ explain: true }); const vv = k.renderVals(); resolveAll(vv, 'compliance reasons'); need(vv.hasReasons && vv.reasons.length >= 1, 'the reasons, with the explanations on');
  need(vv.codeClass === 'checked by the code' && vv.propClass === 'checked here, proposed' && vv.noneRows[0].note === 'the bank does not record it; cannot be compared' && /wb-cls wb-cls-p/.test(markup), 'two visibly distinct classes, and the smoothing not comparable'); }
// ---------------------------------------------------------------- (10) the numeric references
{ const tol = 1e-10;
  REF.filters.forEach((r, i) => need(r.rel <= tol && r.b_rel <= 1e-12 && r.a_rel <= 1e-12, 'band-pass ' + i + ' vs scipy.signal sosfiltfilt(butter): ' + r.rel.toExponential(2)));
  REF.refs.forEach((r, i) => need(r.rel <= 1e-12, 'reference ' + i + ' vs numpy'));
  REF.detect.forEach((r, i) => { const d = CASES.detect[i]; need(r.proc_rel <= tol, r.tag + ': processing vs scipy + numpy ' + r.proc_rel.toExponential(2));
    need(JSON.stringify(r.peaks) === JSON.stringify(d.peaks), r.tag + ': peaks equal SpikeInterface detect_peaks'); need(r.mad_rel <= 1e-12, r.tag + ': chunk MAD');
    need(d.peaks.some(p => p.length > 0), r.tag + ': some peaks'); });
  REF.parts.forEach((r, i) => { const d = CASES.parts[i]; need(JSON.stringify(r.subs) === JSON.stringify(d.subs) && (r.refused === null) === (d.refused === null), d.tag + ': the partition with the upper threshold equals windows.subregions(exclude=...)'); });
  need(CASES.parts.some(p => p.excluded.length > 0 && p.subs.length) && CASES.parts.some(p => p.refused), 'the upper threshold excludes electrodes; and refuses');
  let mx = 0; REF.traces.forEach((r, i) => { const d = CASES.traces[i];
    need(JSON.stringify(r.indep_counts) === JSON.stringify(d.counts), d.tag + ': counts equal numpy.histogram');
    const e1 = Math.max(...d.x.map((x, j) => Math.abs(x - r.indep_x[j]) / Math.max(1e-30, Math.abs(r.indep_x[j]) || 1))); mx = Math.max(mx, e1);
    need(d.x.length === r.indep_x.length && d.x.every((x, j) => x === r.indep_x[j]), d.tag + ': trace equals gaussian_filter1d, float32, exactly');
    if (r.real_x) need(d.x.every((x, j) => x === r.real_x[j]), d.tag + ': trace equals sbitool.windows.traces exactly'); });
  need(REF.traces.filter(r => r.real_x).length >= 5, 'the real traces compared on several cases');
  REF.windows.forEach((r, i) => need(JSON.stringify(r.starts) === JSON.stringify(CASES.windows[i].starts), 'windows_of(' + r.K + ', ' + r.W + ') equals the real bank\'s'));
  // the frame's own path against the same functions: a view's data are benchCore's on the frame's state
  const k = mk({ source: 'trains', bank: 'illustrative' }); mount(k); k.setState({ t0: 4, len: 6 }); k._ck.flush();
  const R = k._R.ifr.data, bn = k._bins(), tr = k._core().B.traceRange(k._members().map(e => k._rec().spikes[e]), k._rec().fs, k._cfg(), bn.K, bn.k0, bn.k1, 9);
  need(R.x.length === bn.k1 - bn.k0 && Array.from(R.x).every((x, j) => x === tr.x[bn.k0 - tr.kA + j]), 'the frame\'s trace view is traceRange on the whole recording\'s spikes');
  const P = k._core().P, whole = P.pooled(k._rec(), k._part().subs[0], k._cfg()).x; need(Array.from(R.x).every((x, j) => x === whole[bn.k0 + j]), 'the span\'s trace equals the whole trace on the same bins (prep_core pooled)'); }
// ---------------------------------------------------------------- (11) the tutorials
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/bench.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/bench.md', 'utf8');
need(TOURS.frame === 'PrepBench.dc.html' && TOURS.data.indexOf(NAMES.presets.synth) >= 0, 'the tour file names its frame and its data');
const staticTargets = new Set((markup.match(/data-tour="[^"{]*"/g) || []).map(x => x.slice(11, -1)));
const cT = mk(), DO = cT._tourDo(), OK = cT._tourOk(), PIDS = cT._params().map(p => p.id), GK = cT._groups().map(g => g[0]);
function targetExists(t) { if (staticTargets.has(t)) return true; let m = /^ctl-(.+)$/.exec(t); if (m) return PIDS.indexOf(m[1]) >= 0; m = /^group-(.+)$/.exec(t); if (m) return GK.indexOf(m[1]) >= 0;
  m = /^view-(raw|raster|counts|ifr)$/.exec(t); if (m) return true; return /^row-(w_size_s|electrodes_per_subset|window_bins|window_s|gaussian_window_s)$/.test(t); }
TOURS.tours.forEach(t => { need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length > 0, 'tour ' + t.id);
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1);
    need(typeof st.title === 'string' && st.title.length > 2 && LAYERS.every(L => typeof st.text[L] === 'string' && st.text[L].length >= 8), w + ': a title and four layer texts');
    need(targetExists(st.target), w + ': target ' + st.target + ' in the markup');
    if (st.action) need(typeof DO[st.action] === 'function', w + ': action ' + st.action);
    if (st.expect) need(typeof OK[st.expect] === 'function' && !!st.action, w + ': predicate ' + st.expect + ' with an action'); }); });
const visited = new Set();
TOURS.tours.forEach(t => {
  const k = mk(); mount(k); k._ck.flush();
  k.renderVals().toggleMenu(); let vv = k.renderVals(); need(vv.tourMenuOn && vv.tourItems.length === TOURS.tours.length, 'the tutorials list');
  vv.tourItems.find(x => x.title === t.title).start(); vv = k.renderVals(); need(vv.tourOn && k.state.tour.id === t.id, t.id + ': started');
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1);
    if (st.expect) { need(!OK[st.expect].call ? true : !k._tourOk()[st.expect](), w + ': not passed before its action');
      vv = k.renderVals(); need(vv.tWaiting && vv.tHasAction && !vv.tCanNext && !vv.tCanFinish, w + ': waiting, with Do it for me');
      vv.tDo(); k._ck.flush(); vv = k.renderVals(); need(k._tourOk()[st.expect](), w + ': done after its action'); need(!vv.tWaiting, w + ': no longer waiting'); }
    vv = k.renderVals();
    LAYERS.forEach(L => { const s0 = k.state.layer; k._noDU = true; k.state = Object.assign({}, k.state, { layer: L }); const vl = k.renderVals(); resolveAll(vl, w + ' at ' + L);
      need(vl.tTextS.map(g => g.t).join('') === st.text[L], w + ': the ' + L + ' text'); k.state = Object.assign({}, k.state, { layer: s0 }); k._noDU = false; });
    resolveAll(k.renderVals(), w); need(lastRendered.has(st.target), w + ': target ' + st.target + ' rendered at the step'); visited.add(st.target);
    if (i < t.steps.length - 1) { need(vv.tCanNext, w + ': Next'); vv.tNext(); } else { need(vv.tCanFinish, w + ': Finish'); vv.tEnd(); } });
  need(!k.state.tour, t.id + ': reaches the end'); });
const REQUIRED = ['layers', 'modes', 'explain-switch', 'pause', 'tutorials', 'link-explainer', 'link-inspect', 'link-main', 'palettes', 'left', 'left-handle', 'right', 'right-handle', 'centre',
  'bank', 'folder', 'recordings', 'kind', 'fs', 'span', 'overview', 'cache', 'region', 'electrodes', 'view-raw', 'view-raster', 'view-counts', 'view-ifr', 'view-status', 'recompute',
  'group-raw', 'group-det', 'group-elec', 'group-reg', 'group-bin', 'group-smooth', 'group-win', 'explain-card', 'compliance', 'checks-code', 'checks-proposed', 'checks-none', 'config', 'config-block', 'apply', 'saved'];
const covered = t => visited.has(t) || (t.indexOf('group-') === 0 && [...visited].some(x => x.indexOf('ctl-') === 0 && cT._params().find(p => 'ctl-' + p.id === x && 'group-' + p.group === t)));
need(REQUIRED.every(covered), 'the tours cover every panel, view and control group: missing ' + REQUIRED.filter(r => !covered(r)));
need([...staticTargets].every(r => REQUIRED.indexOf(r) >= 0), 'every static target is in the coverage list: ' + [...staticTargets].filter(r => REQUIRED.indexOf(r) < 0));
{ const k = mk(); k.setState({ tour: { id: 'glance', i: 0 } }); let vv = k.renderVals(); need(!vv.tCanBack, 'no Back on the first step');
  vv.tDo(); k.renderVals().tNext(); vv = k.renderVals(); need(vv.tCanBack, 'Back from step 2'); vv.tBack(); need(k.state.tour.i === 0, 'Back returns'); k.renderVals().tEnd(); need(!k.state.tour, 'End ends'); }
// the ring and the coach card's place
{ const k = mk(); const RECTS = { centre: [300, 58, 820, 600], left: [0, 58, 300, 700], right: [1120, 58, 320, 700], compliance: [0, 700, 1440, 200], 'ctl-w_size_s': [1130, 400, 300, 60], layers: [300, 10, 300, 44] };
  let scrolls = 0; k.renderVals().setRoot({ querySelector: q => { const id = /data-tour="([^"]+)"/.exec(q)[1], r = RECTS[id]; return r ? { getBoundingClientRect: () => ({ left: r[0], top: r[1], width: r[2], height: r[3] }), scrollIntoView: () => { scrolls++; } } : null; } });
  Object.keys(RECTS).forEach(id => { k._tours = () => ({ data: '', tours: [{ id: 'p' + id, title: 'p', about: 'p', minutes: 1, steps: [{ target: id, title: 'p', text: { guided: 'pppppppppp', standard: 'pppppppppp', expert: 'pppppppppp', author: 'pppppppppp' } }] }] });
    k.setState({ tour: { id: 'p' + id, i: 0 }, ring: null }); const vv = k.renderVals(), R = RECTS[id], rg = k.state.ring;
    need(vv.ringOn && vv.ringX === R[0] - 4 && vv.ringW === R[2] + 8, 'ring measured round ' + id);
    need(!(vv.coachX < rg.x + rg.w && rg.x < vv.coachX + vv.coachW && vv.coachY < rg.y + rg.h && rg.y < vv.coachY + vv.coachH), 'the coach card does not cover ' + id); });
  need(scrolls === Object.keys(RECTS).length, 'the target scrolled into view once per step'); }
// the page: the same tours and steps, one to one; ASCII
need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
const mdT = MD.split(/^## Tour \d+: /m).slice(1); need(mdT.length === TOURS.tours.length, 'the page has every tour');
TOURS.tours.forEach((t, k) => { const sec = mdT[k] || '', steps = (sec.match(/^\d+\. \*\*([^*]+)\.\*\*/mg) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\.\*\*$/, ''));
  need(sec.split('\n')[0] === t.title && steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title) && sec.indexOf('**In more detail.**') >= 0, 'page tour ' + t.id + ': title, steps one to one, In more detail'); });
need(MD.indexOf(NAMES.presets.synth) >= 0 && /no raw voltage/.test(MD), 'the page says what the synthetic data are and lack');
// ---------------------------------------------------------------- (12) display names
scanText(MD, 'the page'); TOURS.tours.forEach(t => { scanText(t.title + ' ' + t.about, 'tour'); t.steps.forEach(st => LAYERS.forEach(L => scanText(st.title + ' ' + st.text[L], 'tour ' + t.id))); }); scanText(TOURS.data, 'tour data');
canvasStrings.forEach(s => scanText(s, 'canvas'));
need(canvasStrings.length > 100, 'canvas text was drawn and scanned: ' + canvasStrings.length);
need(badSeen.size === 0, 'no project name, decision id or campaign identifier in visible text: ' + [...badSeen].slice(0, 5).join(' | '));
console.log('states resolved:', states, '; explanations opened:', shownIds.size * 4, '; canvas strings scanned:', canvasStrings.length, '; reference: filters', REF.filters.length,
  'detections', REF.detect.length, 'traces', REF.traces.length, 'partitions', REF.parts.length, 'bank comparisons', REF.vs.length, '; max band-pass difference vs scipy', Math.max(...REF.filters.map(r => r.rel)).toExponential(2));
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
