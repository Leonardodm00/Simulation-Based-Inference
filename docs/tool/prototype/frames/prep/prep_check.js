// node prep_check.js : the Preprocess frame's component, run with a stand-in for the canvas runtime's DCLogic.
//  (1) every hole of the markup resolves in every state: 4 layers x 2 model modes x 9 views (overview, 8 stages)
//      x 4 palettes, and every parameter opened in every layer and mode;
//  (2) the read-only rule: nothing is editable with an existing model, in any layer; only the author layer edits
//      while a model is prepared; the guided layer shows no control;
//  (3) every control driven to its ends and the middle (the block stays valid, the drawing renders every stage);
//  (4) every parameter shown has an explanation (found === true) and an id of explain_ids.json;
//  (5) the transforms against prep_ref.json (prep_ref.py: the real sbitool.windows / extractor, numpy.histogram and
//      scipy's gaussian_filter1d, SpikeInterface's detect_peaks) on the same seeded signal;
//  (6) display names: no rendered string (markup, holes, canvas text) matches /Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/;
//  (7) the animation loop: runs, stops when hidden, stops and detaches on unmount.
// Logic only: nothing is rendered by a browser.
const fs = require('fs');
const html = fs.readFileSync('/home/claude/work/viewer_mock/project/Preprocess.dc.html', 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require('/home/claude/work/proto/shared/explain_ids.json');
const REF = JSON.parse(fs.readFileSync(__dirname + '/prep_ref.json', 'utf8'));
const CASES = JSON.parse(fs.readFileSync(__dirname + '/prep_cases.json', 'utf8'));
let fails = 0, n = 0; const failLines = [];
function need(c, m) { n++; if (!c) { fails++; if (failLines.length < 40) { failLines.push(m); console.log('FAIL', m); } } }
global.window = global;
let docListeners = 0;
global.document = { hidden: false, addEventListener() { docListeners++; }, removeEventListener() { docListeners--; } };
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
// ---------------------------------------------------------------- display-name rule
const BAD = [/Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/];
const badSeen = new Set();
function scanText(s, where) { if (typeof s !== 'string') return; BAD.forEach(re => { if (re.test(s)) badSeen.add(where + ': ' + s.slice(0, 90)); }); }
const staticText = markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' ');
scanText(staticText, 'markup text');
(markup.match(/aria-label="[^"{]*"/g) || []).forEach(a => scanText(a, 'markup aria'));
// ---------------------------------------------------------------- the markup evaluated as the runtime would
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], attrName: attrNameAt(src, m.index) } : { close: !!m[2], tag: m[3], attrs: m[4] }); return out; }
// the attribute a hole sits in (null for text): the last name="... before it inside the tag
function attrNameAt(src, at) { const before = src.slice(Math.max(0, at - 400), at), lt = before.lastIndexOf('<'), gt = before.lastIndexOf('>'); if (lt <= gt) return null;
  const m = /([\w-]+)="[^"]*$/.exec(before.slice(lt)); return m ? m[1] : null; }
const ariaBad = new Set(); let ariaSeen = 0;
let lastRendered = new Set();
const TOK = tokens(markup);
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), rendered = new Set();
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (t.hole || t.dtour !== undefined) continue;
      if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.dtour !== undefined) { rendered.add(t.dtour.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (m0, h) => { const v = look(h, sc); if (v === undefined) unresolved.add(h); return String(v); })); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); else if (typeof v !== 'function') { scanText(String(v), 'hole ' + t.hole);
          if (t.attrName === 'aria-label') { ariaSeen++; if (/[_^]\{/.test(String(v))) ariaBad.add(t.hole + '=' + String(v)); } } continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc);
        if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach((it, ix) => { const s2 = {}; s2[as] = it; s2.$index = ix; run(i + 1, end, sc.concat([s2])); }); }
      i = end; }
  }
  run(0, TOK.length, [{}]);
  lastRendered = rendered;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
}
// every sc-if and sc-for carries its hint (the contract)
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
need(/href="Builder\.dc\.html"/.test(markup), 'a link back to Builder.dc.html');
need(/href="PrepBench\.dc\.html"/.test(markup) && /Preprocessing explained/.test(markup), 'the explainer: its title and the link to the workbench');
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime (Canvas 2-D, no library)');
// ---------------------------------------------------------------- a stub canvas
const canvasStrings = [];
function stubCtx() { const store = {};
  return new Proxy(store, { get(t, k) { if (k in t) return t[k];
      if (k === 'measureText') return s => ({ width: 7.5 * String(s).length });
      if (k === 'fillText') return (s) => { canvasStrings.push(String(s)); t._texts = (t._texts || 0) + 1; };
      return function () { t._calls = (t._calls || 0) + 1; }; },
    set(t, k, v) { t[k] = v; return true; } }); }
let listeners = 0;
function stubCanvas() { const ctx = stubCtx();
  return { width: 300, height: 150, getContext: () => ctx, _ctx: ctx, style: {},
    addEventListener() { listeners++; }, removeEventListener() { listeners--; },
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }),
    parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }) } }; }
// ---------------------------------------------------------------- (1) every state
const LAYERS = ['guided', 'standard', 'expert', 'author'], MODES = ['existing', 'preparing'], PALS = ['rose', 'olive', 'forest', 'teal'];
const c = new Component({});
let v = c.renderVals(); resolveAll(v, 'initial');
need(v.pal === 'rose' && c._layer() === 'guided' && c._mode() === 'existing', 'defaults: rose, guided, existing model');
need(typeof v.setCanvas === 'function' && c.renderVals().setCanvas === v.setCanvas, 'the canvas ref is one stable function');
const PIDS = c._params().map(p => p.id), allowed = IDS.groups.extraction.concat(IDS.groups.detection, IDS.groups.window || []);
need(PIDS.every(id => allowed.indexOf(id) >= 0), 'every parameter id is an extraction or detection id of explain_ids.json');
need((IDS.groups.window || []).indexOf('window_bins') >= 0 && allowed.every(id => PIDS.indexOf(id) >= 0), 'every extraction, detection and window id is shown: missing ' + allowed.filter(id => PIDS.indexOf(id) < 0));
let states = 0;
LAYERS.forEach(L => MODES.forEach(M => PALS.forEach(P => [null, 0, 1, 2, 3, 4, 5, 6, 7].forEach(st => {
  c.setState({ layer: L, modelMode: M, pal: P, stage: st, sel: null }); const vv = c.renderVals(); states++;
  resolveAll(vv, [L, M, P, st].join(' '));
  if (st !== null) { need(vv.insStage && vv.sTitle.indexOf(String(st + 1)) === 0, 'stage ' + st + ' opens in the inspector'); need(vv.hasMath === (LAYERS.indexOf(L) >= 2), 'formulas only from the expert layer: ' + L); }
  else need(vv.insNone, 'overview in the inspector');
  need(vv.showCard === (L === 'author'), 'the configuration card only in the author layer');
  need(vv.editable === (L === 'author' && M === 'preparing'), 'editable only for author + preparing: ' + L + ' ' + M);
  const items = (vv.groups || []).flatMap(g => g.items).concat(vv.sReads || []);
  need(items.every(it => it.isFixed ? !(it.isRange || it.isSeg) : (it.isRange || it.isSeg) === vv.editable), 'controls exactly when editable, never for W: ' + L + ' ' + M + ' ' + st);
  if (L === 'guided') need(vv.isGuided && !vv.notGuided, 'guided: the stage list, no settings panel');
}))));
// every parameter opened, every layer and mode; explanations found, sections per layer as the shared runtime says
LAYERS.forEach((L, li) => MODES.forEach(M => PIDS.forEach(id => {
  c.setState({ layer: L, modelMode: M, stage: 3, sel: id }); const vv = c.renderVals(); states++;
  resolveAll(vv, 'param ' + id + ' ' + L + ' ' + M);
  need(vv.insParam && vv.pFound === true, id + ' found at ' + L);
  need(vv.pSections.length === [1, 4, 7, 9][li], id + ': sections at ' + L + ' ' + vv.pSections.length);
  vv.pStages.forEach(q => { q.go(); }); need(c.state.sel === null && typeof c.state.stage === 'number', id + ': its stage opens');
})));
// the HUD buttons, the stage list, previous / next, the region chips
c.setState({ layer: 'standard', modelMode: 'existing', stage: null, sel: null }); v = c.renderVals();
v.hud.forEach(h => { h.go(); resolveAll(c.renderVals(), 'hud ' + h.k); });
need(v.hud.length === 5 && v.hud.map(h => h.k).join('|') === 'Bins per window|Kernel width|Electrodes kept|Regions|The encoder receives', 'the five live numbers');
c.setState({ layer: 'guided', stage: null, sel: null }); c.renderVals().stageList.forEach((t, i) => { t.go(); need(c.state.stage === i, 'stage list opens ' + i); });
c.setState({ layer: 'expert', stage: 4 }); v = c.renderVals(); need(v.hasRegions && v.regions.length === 9, 'nine regions to draw');
v.regions[8].pick(); v = c.renderVals(); need(c._data().sel === 8 && v.regions[8].on, 'region 9 drawn'); resolveAll(v, 'region 9');
v.next(); need(c.state.stage === 5, 'next stage'); c.renderVals().prev(); need(c.state.stage === 4, 'previous stage');
c.setState({ sub: 0 });
// ---------------------------------------------------------------- (2) the read-only rule
LAYERS.forEach(L => MODES.forEach(M => { if (L === 'author' && M === 'preparing') return;
  c.setState({ layer: L, modelMode: M, cfg: null }); const before = JSON.stringify(c._cfg());
  PIDS.forEach(id => { const p = c._params().find(q => q.id === id); if (p.fixed) { need(c._setParam(id, 512) === false, 'W refused in ' + L + ' ' + M); return; } const val = p.ctl === 'range' ? p.max : p.opts[p.opts.length - 1][0];
    need(c._setParam(id, val) === false, 'refused: ' + id + ' in ' + L + ' ' + M); });
  need(JSON.stringify(c._cfg()) === before, 'nothing changed in ' + L + ' ' + M); }));
c.setState({ layer: 'author', modelMode: 'existing' }); v = c.renderVals();
need(/Preparing a model/.test(v.leftNote) && v.cardTitle.indexOf('read-only') > 0, 'author + existing: says how to edit, the block read-only');
c.setState({ layer: 'standard', modelMode: 'preparing' }); v = c.renderVals();
need(/author layer/.test(v.leftNote), 'standard + preparing: says the author layer edits');
// ---------------------------------------------------------------- (3) every control to its ends (author, preparing)
c.setState({ layer: 'author', modelMode: 'preparing', cfg: null, stage: null, sel: null });
const eng = (() => { const cv = stubCanvas(); c._hostExtra = { noLoop: true }; c.renderVals().setCanvas(cv); return cv; })();
need(!!c._eng && !(c.state && c.state.err), 'the drawing booted (' + (c.state && c.state.err) + ')');
function drawAll(tag) { const S = c._eng._t.S; const before = eng._ctx._texts || 0;
  for (let i = 0; i < 8; i++) { S.stage = i; c._eng._t.render(); } S.stage = null; c._eng._t.render();
  need((eng._ctx._texts || 0) > before, 'drew text: ' + tag); }
c.renderVals().groups.flatMap(g => g.items).forEach(it0 => {
  const p = c._params().find(q => q.id === it0.id); if (p.fixed) return;
  const vals = p.ctl === 'range' ? [p.min, p.max, (p.min + p.max) / 2] : p.opts.map(o => o[0]);
  vals.forEach(val => {
    const it = c.renderVals().groups.flatMap(g => g.items).find(x => x.id === p.id);
    if (p.ctl === 'range') it.set({ target: { value: String(val) } }); else it.opts.find(o => o.label === p.opts.find(q => q[0] === val)[1]).pick();
    const got = c._get(c._cfg(), p.path), want = p.ctl === 'range' ? (p.int ? Math.round(val) : Number(val.toFixed(6))) : val;
    need(Math.abs(got - want) < 1e-9 || got === want, p.id + ' set to ' + val + ' -> ' + got);
    const vv = c.renderVals(); resolveAll(vv, 'after ' + p.id + '=' + val);
    need(vv.cfgValid && JSON.parse(vv.cfgJson).extraction[p.path[0]] !== undefined, p.id + '=' + val + ': the block valid');
    need(Object.keys(JSON.parse(vv.cfgJson).extraction).join(',') === c._core().EXTRACTION_KEYS.join(','), 'the block has EXTRACTION_KEYS in order');
    drawAll(p.id + '=' + val);
  });
  c.setState({ cfg: null });
});
// W: read-only even here, with its note and its explanation
c.setState({ cfg: null }); v = c.renderVals(); const wIt = v.groups.flatMap(g => g.items).find(x => x.id === 'window_bins');
need(!!wIt && wIt.isFixed && !wIt.isRange && !wIt.isSeg && /every layer and mode/.test(wIt.fixedNote) && /256/.test(wIt.fixedNote) && /illustrative/.test(wIt.shown), 'W shown read-only while preparing, 256 illustrative');
need(c._setParam('window_bins', 512) === false && c._data().W === 256, 'W cannot be set while preparing');
v.hud[0].go(); v = c.renderVals(); need(c.state.sel === 'window_bins' && v.insParam && v.pFound && /every layer and mode/.test(v.pStatus), 'the HUD opens W in the inspector');
c.setState({ sel: null, stage: 7 }); v = c.renderVals(); need(v.sReads.some(r => r.id === 'window_bins'), 'the window stage reads W');
// the zero-sample sweep: a problem on the control and on the card, while preparing in the author layer
const fsx = c._core().DEFAULTS.fs_raw_hz, mins = c._core().minSweepMs(fsx);
need(Math.trunc(mins * fsx / 1000) === 1 && Math.trunc((mins - 0.001) * fsx / 1000) === 0, 'the smallest sweep at ' + fsx + ' Hz: ' + mins + ' ms');
[10000, 20000, 30000].forEach(f => { const m = c._core().minSweepMs(f); need(Math.trunc(m * f / 1000) >= 1 && Math.trunc((m - 0.001) * f / 1000) === 0, 'the smallest sweep at ' + f + ' Hz: ' + m); });
c.setState({ cfg: null, stage: null }); v = c.renderVals();
v.groups.flatMap(g => g.items).find(x => x.id === 'detect_exclude_sweep_ms').set({ target: { value: '0.05' } });
v = c.renderVals(); let sw = v.groups.flatMap(g => g.items).find(x => x.id === 'detect_exclude_sweep_ms');
need(sw.hasProb && sw.probText.indexOf(String(mins) + ' ms') >= 0 && /0 samples/.test(sw.probText), 'the control flags the zero-sample sweep: ' + sw.probText);
need(v.cfgValid && v.cfgWarnN === 1 && v.cfgValidCol === 'var(--flag)' && v.cfgProbs.some(q => q.text === sw.probText), 'the card flags it, the code\'s validation still passes');
need(c._data().volt.chans.every(ch => ch.peaks.length === 0), 'and indeed nothing is detected');
resolveAll(v, 'zero-sample sweep, preparing');
const zc = CASES.findIndex(cs => cs.cfg.detection.exclude_sweep_ms === 0.05);
need(zc >= 0 && REF[zc].detection.every(d => d.peaks.length === 0) && c._core().warnings(CASES[zc].cfg).length === 1, 'the reference case of 0.05 ms: SpikeInterface finds 0 peaks, the frame warns');
v.groups.flatMap(g => g.items).find(x => x.id === 'fs_raw_hz').opts.find(o => o.label === '30 000').pick();
v = c.renderVals(); sw = v.groups.flatMap(g => g.items).find(x => x.id === 'detect_exclude_sweep_ms');
need(!sw.hasProb && v.cfgWarnN === 0 && /^Valid/.test(v.cfgValidText), '0.05 ms at 30 kHz is 1 sample: no problem');
v.groups.flatMap(g => g.items).find(x => x.id === 'fs_raw_hz').opts.find(o => o.label === '10 110.09').pick();
c.setState({ modelMode: 'existing' }); v = c.renderVals();
need(v.cfgWarnN === 0 && v.groups.flatMap(g => g.items).every(x => !x.hasProb), 'with an existing model the problem is not shown on controls (none exist)');
c.setState({ modelMode: 'preparing', cfg: null });
need(c._setParam('w_size_s', 5) && c._cfg().w_size_s === 0.1, 'a value past the end is clamped to it');
need(!c._setParam('detect_peak_sign', 'pos') && !c._setParam('detect_method', 'locally_exclusive'), 'values the schema refuses cannot be picked');
c.setState({ cfg: null });
// the validator port against the code's refusals (sbitool/schema.py _extraction)
const V0 = c._core().validate, D0 = JSON.parse(JSON.stringify(c._core().DEFAULTS));
const bad = [['n_subsets', 0], ['electrodes_per_subset', 1.5], ['mfr_threshold_hz', -0.1], ['w_size_s', 0], ['gaussian_window_s', -1], ['pitch_um', 0], ['fs_raw_hz', Infinity], ['index_base', 2], ['grid_width', 0]];
bad.forEach(b => { const d = Object.assign({}, D0); d[b[0]] = b[1]; need(V0(d).length === 1, 'validator refuses ' + b.join('=')); });
[['method', 'locally_exclusive'], ['peak_sign', 'both'], ['detect_threshold', 0], ['exclude_sweep_ms', -1]].forEach(b => {
  const d = JSON.parse(JSON.stringify(D0)); d.detection[b[0]] = b[1]; need(V0(d).length === 1, 'validator refuses detection.' + b.join('=')); });
need(V0(D0).length === 0 && V0(Object.assign({}, D0, { detection: null })).length === 0, 'validator accepts the defaults and a null detection');
// ---------------------------------------------------------------- (5) the transforms against the reference
let maxRel = 0, maxRelIndep = 0, peaksCmp = 0;
CASES.forEach((cs, ci) => {
  const R = REF[ci]; need(R.tag === cs.tag, 'case order ' + cs.tag);
  c.setState({ cfg: JSON.parse(JSON.stringify(cs.cfg)), sub: 0, source: cs.source, rec: cs.rec, modelMode: 'preparing' }); const D = c._data(), tag = cs.tag;
  need(D.W === cs.W && Math.abs(D.rec.T_rec - cs.n_samples / cs.cfg.fs_raw_hz) < 1e-9, tag + ': W and length of the source');
  need(D.rec.seed === cs.seed, tag + ': the recording\'s own seed');
  need(R.probs.length === 0 && D.probs.length === 0, tag + ': the block valid for the code and the port');
  need(D.rec.n_samples === cs.n_samples, tag + ': the same signal');
  const rec = !!R.refused, mine = !!D.part.err;
  need(rec === mine, tag + ': refused by both or neither (code: ' + R.refused + '; frame: ' + D.part.err + ')');
  if (rec && mine) { const m = /subregion #(\d+)|formed only (\d+)/.exec(R.refused), m2 = /subregion #(\d+)|formed only (\d+)/.exec(D.part.err);
    need(m && m2 && m[0] === m2[0], tag + ': the same refusal ' + (m && m[0]) + ' / ' + (m2 && m2[0])); }
  Object.keys(R.mfr).forEach(e => need(Math.abs(R.mfr[e] - D.mfr[e]) <= 1e-12 * Math.max(1, R.mfr[e]), tag + ': MFR of ' + e));
  need(JSON.stringify(R.subs.map(s => [s.center, s.members])) === JSON.stringify(D.part.subs.map(s => [s.center, s.members])), tag + ': the partition');
  R.subs.forEach((s, k) => need(Math.abs(s.center_mfr - D.part.subs[k].center_mfr) < 1e-12 && Math.abs(s.mean_mfr - D.part.subs[k].mean_mfr) < 1e-12, tag + ': region ' + k + ' rates'));
  need(R.K === D.K, tag + ': K ' + R.K + ' vs ' + D.K);
  if (R.subs.length) {
    need(Math.abs(R.fs_ifr - D.fsIfr) < 1e-12 && R.n_windows === D.nWin && R.x_shape[1] === D.K && R.x_shape[0] === D.part.subs.length, tag + ': fs_ifr, windows, shape');
    Object.keys(R.traces).forEach(si => {
      c.setState({ sub: +si }); const Ds = c._data(), T = R.traces[si], x = Ds.trace.x;
      need(Ds.sel === +si && x.length === T.real.length, tag + ': trace length of region ' + si);
      need(T.counts.every((q, k) => q === Ds.trace.C[k]), tag + ': counts per bin of region ' + si + ' equal numpy.histogram');
      const mx = Math.max(1e-30, ...T.real.map(Math.abs)); let d1 = 0, d2 = 0;
      for (let k = 0; k < x.length; k++) { d1 = Math.max(d1, Math.abs(x[k] - T.real[k])); d2 = Math.max(d2, Math.abs(x[k] - T.indep[k])); }
      maxRel = Math.max(maxRel, d1 / mx); maxRelIndep = Math.max(maxRelIndep, d2 / mx);
      need(d1 / mx <= 1e-6 && d2 / mx <= 1e-6, tag + ': region ' + si + ' trace vs the code ' + (d1 / mx).toExponential(2) + ', vs numpy/scipy ' + (d2 / mx).toExponential(2));
      if (+si === 0 && R.window0.length) { let d3 = 0; for (let k = 0; k < D.W; k++) d3 = Math.max(d3, Math.abs(x[D.starts[0] + k] - R.window0[k])); need(d3 / mx <= 1e-6, tag + ': the first window'); }
    });
    c.setState({ sub: 0 });
  } else need(D.nWin === 0, tag + ': no window when refused');
  need(R.detection_error === null, tag + ': SpikeInterface ran (' + R.detection_error + ')');
  R.detection.forEach((d, k) => { const ch = c._data().volt.chans[k];
    need(ch && ch.id === d.id, tag + ': detection channel ' + d.id);
    need(ch && Math.abs(ch.noise - d.noise) <= 1e-12 * d.noise, tag + ': noise of ' + d.id + ' ' + (ch && ch.noise) + ' vs ' + d.noise);
    need(ch && JSON.stringify(ch.peaks) === JSON.stringify(d.peaks), tag + ': peaks of ' + d.id + ' (' + (ch && ch.peaks.length) + ' vs ' + d.peaks.length + ')'); peaksCmp += d.peaks.length; });
});
const PL = REF.find(r => r.tag === 'plateau'); need(!!PL, 'the planted tie is in the reference');
if (PL) { const got = c._core().detect(PL.v, { method: 'by_channel', peak_sign: 'neg', detect_threshold: 5, exclude_sweep_ms: 1 }, 1000, 1).peaks;
  need(JSON.stringify(got) === JSON.stringify(PL.peaks), 'a planted tie and a peak at the edge: ' + JSON.stringify(got) + ' vs SpikeInterface ' + JSON.stringify(PL.peaks)); }
need(REF.some(r => r.detection && r.detection.every(d => d.peaks.length === 0)) && CASES.some(cs => cs.cfg.detection.exclude_sweep_ms === 0.05), 'the zero-sample sweep detects nothing, in SpikeInterface too');
c.setState({ cfg: null, sub: 0, source: 'illustrative', rec: 0 });
// ---------------------------------------------------------------- (7) the drawing's loop
c._teardown(); need(!c._eng && listeners === 0 && docListeners === 0, 'teardown detaches every listener (' + listeners + ', ' + docListeners + ')');
const q = []; let qid = 0;
c._hostExtra = { raf: f => { q.push({ id: ++qid, f }); return qid; }, caf: id => { const i = q.findIndex(x => x.id === id); if (i >= 0) q.splice(i, 1); } };
const cv2 = stubCanvas(); c.renderVals().setCanvas(cv2);
need(q.length === 1 && c._eng.running(), 'the loop is scheduled at boot');
function pump(k, dt) { let t = 0; for (let i = 0; i < k; i++) { const it = q.shift(); if (!it) return; t += dt * 1000; it.f(t + 1000 * i); } }
pump(10, 0.016); need(q.length === 1, 'the loop keeps one frame pending');
c.renderVals().play(); need(c.state.playing === true && c.state.stage === 0, 'run through starts at stage 1');
const seen = new Set(); for (let i = 0; i < 2000 && c.state.playing; i++) { const it = q.shift(); if (!it) break; it.f(16 * i + 50000); seen.add(c.state.stage); }
need(!c.state.playing && seen.size >= 8 && c.state.stage === null, 'run through visits all stages and returns to the overview (' + [...seen] + ')');
c._eng.setVisible(false); need(q.length === 0 && !c._eng.running(), 'hidden: the loop stops');
c._eng.setVisible(true); need(q.length === 1, 'visible again: the loop resumes');
c._eng.focus(5); need(c.state.stage === 5, 'focus from the panel reaches the drawing and comes back');
c.renderVals().togglePause(); need(c.state.paused && q.length === 0 && !c._eng.running(), 'paused: the loop stops');
c.renderVals().play(); need(!c.state.playing && c.renderVals().playDisabled, 'paused: run through is off');
{ const vp = c.renderVals(); need(/mb-still/.test(vp.rootCls) && /off while motion is paused/.test(vp.playNote), 'paused: the root stops every CSS animation and transition, and the note is shown'); }
need(/\.mb-still,\.mb-still \*\{animation:none!important;transition:none!important\}/.test(html) && /data-tour="pause-note"/.test(html) && />Open the workbench</.test(html) && /<p class="mb-h1">Preprocessing explained</.test(html) && /href="PrepBench.dc.html"/.test(html), 'the page: the still rule, the note, the title and the workbench link');
{ const mk = () => { const log = []; const ctx = new Proxy({}, { get: (t, k) => (k === 'measureText' ? (x => ({ width: 7 * String(x).length })) : (...args) => { log.push(String(k) + JSON.stringify(args)); }),
      set: (t, k, v) => { log.push(String(k) + '=' + v); return true; } });
    return { log, cv: Object.assign(stubCanvas(), { getContext: () => ctx }) }; };
  const kp = new Component({}); kp._hostExtra = { noLoop: true }; const L1 = mk(); kp.renderVals().setCanvas(L1.cv); kp._eng.focus(2);
  for (let z = 0; z < 60; z++) kp._eng._t.tick(0.05);
  L1.log.length = 0; kp._eng._t.tick(1.0); const a1 = L1.log.join('|'); L1.log.length = 0; kp._eng._t.tick(1.0); const a2 = L1.log.join('|');
  need(a1 !== a2, 'not paused: two frames a second apart differ (the check bites)');
  kp.renderVals().togglePause(); L1.log.length = 0; kp._eng._t.tick(1.0); const b1 = L1.log.join('|'); L1.log.length = 0; kp._eng._t.tick(1.0); const b2 = L1.log.join('|');
  need(b1.length > 0 && b1 === b2, 'paused: two frames a second apart are identical, draw call for draw call');
  kp.renderVals().togglePause(); kp._teardown(); }
c.renderVals().togglePause(); need(!c.state.paused && q.length === 1, 'resumed: the loop runs again');
const S = c._eng._t.S; S.cam = null; c._eng._t.render(); const hitI = c._eng.hit(348 + 30, 84 + 30); need(hitI === null || typeof hitI === 'number', 'hit test');
c.renderVals().setCanvas(null); need(!c._eng && q.length === 0 && listeners === 0 && docListeners === 0, 'unmount stops the loop and detaches (' + q.length + ' pending)');
// reduced motion: the camera jumps, no phase
c._hostExtra = { noLoop: true, reduced: true }; c.renderVals().setCanvas(stubCanvas()); c._eng.focus(2);
need(Math.abs(c._eng._t.S.cam.x - c._eng._t.S.target.x) < 1e-9, 'reduced motion: the camera jumps to the stage'); c.componentWillUnmount(); need(!c._eng, 'componentWillUnmount disposes');
// batching: a parameter change is one state update
class Batched extends Component { setState(u) { (this._q = this._q || []).push(u); } flush() { const qq = this._q || []; this._q = []; qq.forEach(u => DCLogic.prototype.setState.call(this, u)); } }
const bz = new Batched({ layer: 'author', model: 'preparing' }); bz._setParam('detect_threshold', 7); bz._setParam('w_size_s', 0.01); bz.flush();
need(bz._cfg().detection.detect_threshold === 7 && bz._cfg().w_size_s === 0.01, 'batched: two changes in one batch both survive');
need(bz._layer() === 'author' && bz._mode() === 'preparing' && bz._editable(), 'props layer and model are read');
// ---------------------------------------------------------------- (8) the tutorials
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/preprocess.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/preprocess.md', 'utf8');
const NAMES = require('/home/claude/work/proto/shared/names.json');
need(TOURS.frame === 'Preprocess.dc.html' && typeof TOURS.data === 'string' && TOURS.data.indexOf(NAMES.presets.synth) >= 0, 'the tour file names its frame and its data');
const staticTargets = new Set((markup.match(/data-tour="[^"{]*"/g) || []).map(a => a.slice(11, -1)));
const tmplTargets = (markup.match(/data-tour="[^"]*\{\{[^"]*"/g) || []).map(a => a.slice(11, -1));
need(tmplTargets.length === 3, 'three templated target families (ctl-, read-, group-): ' + tmplTargets);
const cT = new Component({}), DO = cT._tourDo(), OK = cT._tourOk(), GK = cT._groups().map(g => g[0]);
function targetExists(t) { if (staticTargets.has(t)) return true; let m = /^(ctl|read)-(.+)$/.exec(t); if (m) return PIDS.indexOf(m[2]) >= 0; m = /^group-(.+)$/.exec(t); return !!m && GK.indexOf(m[1]) >= 0; }
TOURS.tours.forEach(t => { need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length > 0, 'tour ' + t.id + ': title, about, minutes, steps');
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1);
    need(typeof st.title === 'string' && st.title.length > 2, w + ': a title');
    need(LAYERS.every(L => typeof st.text[L] === 'string' && st.text[L].length >= 10), w + ': four layer texts');
    need(targetExists(st.target), w + ': target ' + st.target + ' is a data-tour of the markup');
    if (st.action) need(typeof DO[st.action] === 'function', w + ': action ' + st.action);
    if (st.expect) need(typeof OK[st.expect] === 'function', w + ': predicate ' + st.expect);
    need(!st.expect || !!st.action, w + ': a step that waits has a "Do it for me"'); }); });
// walk every tour from a fresh page, with its actions
const visited = new Set();
TOURS.tours.forEach(t => {
  const k = new Component({}); k._hostExtra = { noLoop: true }; k.renderVals().setCanvas(stubCanvas());
  k.renderVals().toggleMenu(); let vv = k.renderVals(); need(vv.tourMenuOn && vv.tourItems.length === TOURS.tours.length, 'the tutorials list');
  resolveAll(vv, 'the tutorials list'); vv.tourItems.find(x => x.title === t.title).start(); vv = k.renderVals();
  need(vv.tourOn && !vv.tourMenuOn && k.state.tour.id === t.id && k.state.tour.i === 0, t.id + ': started from the list');
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1);
    vv = k.renderVals(); need(k.state.tour && k.state.tour.i === i, w + ': reached');
    resolveAll(vv, w); need(lastRendered.has(st.target), w + ': target ' + st.target + ' rendered at the step'); visited.add(st.target);
    need(vv.tStepTitle === st.title && vv.tCount === 'Step ' + (i + 1) + ' of ' + t.steps.length, w + ': the coach card');
    const lay = k.state.layer;
    LAYERS.forEach(L => { k.state = Object.assign({}, k.state, { layer: L }); const vl = k.renderVals(); resolveAll(vl, w + ' at ' + L);
      need(vl.tTextS.map(g => g.t).join('') === st.text[L], w + ': the ' + L + ' text'); });
    k.state = Object.assign({}, k.state, { layer: lay });
    if (st.expect) { need(!k._tourOk()[st.expect](), w + ': not passed before its action');
      vv = k.renderVals(); need(vv.tWaiting && vv.tHasAction && !vv.tCanNext && !vv.tCanFinish, w + ': waiting, with Do it for me');
      vv.tDo(); for (let z = 0; z < 3 && k._eng; z++) k._eng._t.tick(0.05);
      vv = k.renderVals(); need(k._tourOk()[st.expect](), w + ': done after its action'); need(!vv.tWaiting && !vv.tHasAction, w + ': no longer waiting');
      resolveAll(vv, w + ' (after its action)'); need(lastRendered.has(st.target), w + ': target ' + st.target + ' still rendered after the action');
      resolveAll(vv, w + ' after its action'); }
    else need(vv.tCanNext || vv.tCanFinish, w + ': a reading step can be passed at once');
    if (i < t.steps.length - 1) { need(vv.tCanNext, w + ': Next'); vv.tNext(); }
    else { need(vv.tCanFinish, w + ': Finish'); vv.tEnd(); }
  });
  need(!k.state.tour && !k.renderVals().tourOn, t.id + ': reaches the end');
  if (k._eng && k.state.playing) k._eng.stop(); k._teardown();
});
// Back, End
{ const k = new Component({}); k.setState({ tour: { id: 'chain', i: 0 } }); let vv = k.renderVals(); need(!vv.tCanBack, 'no Back on the first step');
  vv.tDo(); k.renderVals().tNext(); vv = k.renderVals(); need(vv.tCanBack, 'Back from step 2'); vv.tBack(); need(k.state.tour.i === 0, 'Back returns');
  k.renderVals().tEnd(); need(!k.state.tour, 'End ends'); }
const REQUIRED = ['recording', 'recording-list', 'stage-view', 'stage-nav', 'inspector', 'explain', 'card', 'hud', 'stagelist', 'group-det', 'group-rate', 'group-reg', 'group-bin', 'group-win',
  'layers', 'modes', 'source', 'run', 'overview', 'tutorials', 'builder-link', 'pause', 'pause-note', 'bench-link', 'palettes', 'ctl-w_size_s', 'ctl-detect_exclude_sweep_ms', 'ctl-window_bins'];
need(REQUIRED.every(r => visited.has(r)), 'the tours cover every panel, view and control group: missing ' + REQUIRED.filter(r => !visited.has(r)));
need([...staticTargets].every(r => REQUIRED.indexOf(r) >= 0), 'every static target is in the coverage list: ' + [...staticTargets].filter(r => REQUIRED.indexOf(r) < 0));
// the ring and the coach card's place, with measured rectangles of a 1440 x 900 page
const RECTS = { 'stage-view': [348, 84, 704, 712], 'inspector': [1052, 86, 374, 702], 'card': [1070, 100, 340, 400], 'explain': [1070, 120, 340, 500],
  'stage-nav': [1070, 700, 340, 44], 'hud': [348, 802, 704, 84], 'stagelist': [30, 230, 290, 500], 'group-det': [30, 230, 290, 400], 'group-win': [30, 600, 290, 120],
  'layers': [330, 14, 360, 50], 'modes': [700, 14, 380, 50], 'source': [30, 100, 290, 120], 'run': [1100, 14, 120, 40], 'palettes': [1260, 14, 170, 50],
  'ctl-detect_exclude_sweep_ms': [30, 420, 290, 90], 'ctl-window_bins': [30, 640, 290, 80] };
let scrolls = 0, wl = 0;
global.window.innerWidth = 1440; global.window.innerHeight = 900;
global.window.addEventListener = () => { wl++; }; global.window.removeEventListener = () => { wl--; };
const kr = new Component({});
const fakeRoot = { querySelector: sel => { const id = /data-tour="([^"]+)"/.exec(sel)[1], r = RECTS[id]; return r ? { getBoundingClientRect: () => ({ left: r[0], top: r[1], width: r[2], height: r[3] }), scrollIntoView: () => { scrolls++; } } : null; } };
kr.renderVals().setRoot(fakeRoot); need(wl === 2, 'resize and scroll listeners on mount');
Object.keys(RECTS).forEach(id => { kr.setState({ tour: { id: '_probe_' + id, i: 0 }, ring: null }); kr._tours = () => ({ data: '', tours: [{ id: '_probe_' + id, title: 'p', about: 'p', minutes: 1, steps: [{ target: id, title: 'p', text: { guided: 'pppppppppp', standard: 'pppppppppp', expert: 'pppppppppp', author: 'pppppppppp' } }] }] });
  kr.componentDidUpdate(); const vv = kr.renderVals(), R = RECTS[id];
  need(vv.ringOn && vv.ringX === R[0] - 4 && vv.ringW === R[2] + 8, 'ring measured round ' + id);
  const cx = vv.coachX, cy = vv.coachY, cw = vv.coachW, ch = vv.coachH, rg = kr.state.ring;
  need(!(cx < rg.x + rg.w && rg.x < cx + cw && cy < rg.y + rg.h && rg.y < cy + ch), 'the coach card does not cover ' + id + ' (' + [cx, cy, cw] + ')');
  kr.componentDidUpdate(); need(kr.state.ring === rg, 'no re-measure loop for ' + id); });
need(scrolls === Object.keys(RECTS).length, 'the target scrolled into view once per step (' + scrolls + ')');
kr.renderVals().setRoot(null); need(wl === 0, 'listeners removed on unmount');
// the page: the same tours and steps, one to one; ASCII; no forbidden names
need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
const mdT = MD.split(/^## Tour \d+: /m).slice(1);
need(mdT.length === TOURS.tours.length, 'the page has every tour: ' + mdT.length);
TOURS.tours.forEach((t, k) => { const sec = mdT[k] || '', title = sec.split('\n')[0], steps = (sec.match(/^\d+\. \*\*([^*]+)\.\*\*/mg) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\.\*\*$/, ''));
  need(title === t.title, 'page tour ' + (k + 1) + ' title: ' + title);
  need(steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title), 'page tour ' + t.id + ': the steps one to one');
  need(sec.indexOf('**In more detail.**') >= 0, 'page tour ' + t.id + ': In more detail'); });
need(MD.indexOf(NAMES.presets.synth) >= 0 && /no raw voltage|do not have: raw voltage/.test(MD), 'the page says what the synthetic data are and what they lack');
scanText(MD, 'the page'); TOURS.tours.forEach(t => { scanText(t.title + ' ' + t.about, 'tour ' + t.id); t.steps.forEach(st => LAYERS.forEach(L => scanText(st.title + ' ' + st.text[L], 'tour ' + t.id))); }); scanText(TOURS.data, 'tour data');
// the synthetic source: exactly the values the synthetic project fixes
{ const k = new Component({}); k.setState({ source: 'synth' }); const cf = k._cfg(), B = k._core().DEFAULTS;
  need(cf.w_size_s === 0.01 && cf.gaussian_window_s === 0.04 && k._data().W === 18000 && k._data().starts.length === 2, 'synthetic: bin 0.01 s, smoothing 0.04 s, W 18000, two windows');
  need(['electrodes_per_subset', 'n_subsets', 'mfr_threshold_hz', 'grid_width', 'index_base', 'pitch_um', 'fs_raw_hz'].every(q => cf[q] === B[q]) && JSON.stringify(cf.detection) === JSON.stringify(B.detection), 'synthetic: the rest is the extractor\'s defaults');
  const v2 = k.renderVals(); need(v2.sourceChips[1].label === NAMES.presets.synth && v2.sourceChips[1].on && /no raw voltage, no spike detection, no electrodes and no grid/.test(v2.sourceNote), 'synthetic: named from names.json, the note says what it lacks');
  resolveAll(v2, 'synthetic source'); }
// ---------------------------------------------------------------- (9) the recording: one of the folder's, at a time
{ const k = new Component({}); let vv = k.renderVals(); resolveAll(vv, 'recording group');
  need(vv.recItems.length === 6 && vv.recItems[0].on && /illustrative/i.test(vv.recFolderNote) && vv.recFolder === '/data/recordings/', 'six recordings, the first selected, illustrative folder');
  const seeds = new Set(k._recs().map(r => r.seed)); need(seeds.size === 6, 'each recording its own seed');
  const mfr0 = JSON.stringify(k._data().mfr), act = k._recs().map(r => r.active);
  class B2 extends Component { setState(u) { (this._q = this._q || []).push(u); } flush() { const q = this._q || []; this._q = []; q.forEach(u => DCLogic.prototype.setState.call(this, u)); } }
  const b2 = new B2({}); b2.renderVals().recItems[3].pick(); need(b2._q.length === 1, 'choosing a recording is one state update'); b2.flush(); need(b2._rec().k === 3, 'recording 4 chosen');
  vv.recItems[2].pick(); vv = k.renderVals(); need(vv.recItems[2].on && vv.recName === k._recs()[2].name, 'recording 3 selected');
  need(JSON.stringify(k._data().mfr) !== mfr0 && k._data().rec.seed === k._recs()[2].seed && Math.abs(k._data().rec.T_rec - k._recs()[2].T) < 1 / k._cfg().fs_raw_hz, 'the chain is redrawn on it: other rates, its length');
  need(new Set(act).size > 1, 'the recordings differ in active electrodes: ' + act);
  LAYERS.forEach((L, li) => ['selected_recording', 'data_folder_recordings'].forEach(id => { k.setState({ layer: L, sel: id }); const v3 = k.renderVals(); resolveAll(v3, id + ' at ' + L);
    need(v3.pFound === true && v3.pSections.length === [1, 4, 7, 9][li] && /illustrative/.test(v3.pValue), id + ': explained at ' + L + ' (' + v3.pValue + ')'); }));
  k.setState({ sel: null, layer: 'author', modelMode: 'existing' }); need(!k.renderVals().recShowOneSet, 'the one-set line only while preparing');
  k.setState({ modelMode: 'preparing' }); vv = k.renderVals(); need(vv.recShowOneSet && /one set for all the recordings and the simulated data, not one per recording/.test(vv.recOneSet), 'the one-set line while preparing');
  k._setParam('w_size_s', 0.02); const K1 = k._data().K; k.renderVals().recItems[4].pick(); need(k._cfg().w_size_s === 0.02 && k._data().K !== K1 && k._data().rec.seed === k._recs()[4].seed, 'a value set on one recording holds on another');
  resolveAll(k.renderVals(), 'preparing on recording 5');
  k.setState({ source: 'synth', cfg: null }); vv = k.renderVals(); need(/synth_real_R0/.test(vv.recFolder) && /already traces/.test(vv.recFolderNote) && vv.recItems.length === 6, 'synthetic: the cohort folder, windows already traces');
  need(k._data().starts.length === 2, 'synthetic recording 5: two windows'); resolveAll(vv, 'synthetic recordings');
  need(CASES.filter(cs => cs.rec > 0).length >= 2 && new Set(CASES.map(cs => cs.seed)).size >= 4, 'the reference covers several recordings of the folder'); }
// ---------------------------------------------------------------- the derived numbers of the HUD: an i each, to the parameter they derive from
{ const k = new Component({}); LAYERS.forEach((L, li) => { k.setState({ layer: L, sel: null, derived: null, stage: null }); const hv = k.renderVals().hud;
    [['Kernel width', 'gaussian_window_s', /σ_\{b\} = σ_\{sm\} \/ Δt/], ['Electrodes kept', 'mfr_threshold_hz', /MFR_\{e\}/], ['The encoder receives', 'window_bins', /\(n, 1, W\)/]].forEach(([key, id, re]) => {
      const h = hv.find(x => x.k === key); need(h && h.hasInfo && h.infoId === id && !/[_^]\{/.test(h.infoAria), key + ': an i to ' + id + ' at ' + L);
      h.info(); const vv = k.renderVals(); resolveAll(vv, key + ' i at ' + L); need(vv.insParam && k.state.sel === id && vv.pFound && vv.pSections.length === [1, 4, 7, 9][li] && vv.hasDerived && re.test(vv.derivedS.map(g => (g.sub ? '_{' + g.t + '}' : g.t)).join('')), key + ': explained, with how it is derived, at ' + L);
      k.setState({ sel: id, derived: null }); need(!k.renderVals().hasDerived, key + ': the derivation line only when opened from the derived number'); }); });
  need(k.renderVals().hud.filter(h => h.hasInfo).length === 3, 'exactly the three derived numbers carry an i'); }
need(ariaSeen > 1000 && ariaBad.size === 0, 'no aria-label carries a mark _{ or ^{ (' + ariaSeen + ' seen): ' + [...ariaBad].slice(0, 3).join(' | '));
// ---------------------------------------------------------------- (6) display names, over every string seen
canvasStrings.forEach(s => scanText(s, 'canvas'));
need(badSeen.size === 0, 'no project name, decision id or campaign identifier in visible text: ' + [...badSeen].slice(0, 5).join(' | '));
console.log('states resolved:', states, '; canvas strings scanned:', canvasStrings.length, '; reference cases:', CASES.length,
  '; max relative difference of the traces: vs the code', maxRel.toExponential(2), ', vs numpy/scipy', maxRelIndep.toExponential(2), '; peaks compared:', peaksCmp);
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
