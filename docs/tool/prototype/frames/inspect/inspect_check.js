// node inspect_check.js : the data inspector's component (Inspect.dc.html), run with a stand-in for the canvas runtime.
//  (1) every hole resolves in every layer x model mode x source kind x statistic x panels hidden/shown x explanations
//      on/off (and every palette); explanations off renders no running text;
//  (2) the layers and the two model modes: what each shows, what is editable, the "proposed" labels;
//  (3) the statistics against inspect_ref.json (inspect_ref.py: the real si.from_recording / SpikeInterface on the same
//      signal, numpy / scipy.stats.variation with the n >= 4 rule, the MAD noise level, the median peak amplitude);
//  (4) the kept / excluded sets and the refusal against the real windows.subregions given the same exclusions;
//  (5) the selection operations (click, multi, rectangle, all, none, invert, keyboard);
//  (6) every explanation found with 1 / 4 / 7 / 9 sections per layer; every parameter shown has an id;
//  (7) paused renders no motion; the loop stops when paused, hidden or unmounted;
//  (8) a replaced request never lands; (9) saved results: a recording seen before is read with no wait;
//  (10) the tutorials; (11) the forbidden-name scan over rendered values, canvas text, tours and page.
// Logic only: nothing is rendered by a browser.
const fs = require('fs');
const html = fs.readFileSync('/home/claude/work/viewer_mock/project/Inspect.dc.html', 'utf8');
const markup = html.slice(html.indexOf('</helmet>') + 9, html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require('/home/claude/work/proto/shared/explain_ids.json');
const REF = JSON.parse(fs.readFileSync(__dirname + '/inspect_ref.json', 'utf8'));
const CASES = JSON.parse(fs.readFileSync(__dirname + '/inspect_cases.json', 'utf8'));
const SLF = JSON.parse(fs.readFileSync(__dirname + '/si_slices.json', 'utf8'));
const NAMES = require('/home/claude/work/proto/shared/names.json');
let fails = 0, n = 0; const failLines = [];
function need(c, m) { n++; if (!c) { fails++; if (failLines.length < 60) { failLines.push(m); console.log('FAIL', m); } } }
global.window = global; global.devicePixelRatio = 1;
let docL = 0; global.document = { hidden: false, addEventListener() { docL++; }, removeEventListener() { docL--; } };
// ---------------------------------------------------------------- the stand-in runtime: setState, then componentDidUpdate (as React)
let depth = 0;
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u);
    if (this._noUpdate) return; depth++; if (depth > 60) throw new Error('update loop'); try { if (this.componentDidUpdate) this.componentDidUpdate(); } finally { depth--; } } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
// a fake clock, timers and animation frames
function fakeHost() { const H = { t: 1764412800000, timers: [], rafs: [], id: 0 };
  H.extra = { now: () => H.t, setTimeout: (f, ms) => { const id = ++H.id; H.timers.push({ id, at: H.t + ms, f }); return id; }, clearTimeout: id => { H.timers = H.timers.filter(x => x.id !== id); },
    raf: f => { const id = ++H.id; H.rafs.push({ id, f }); return id; }, caf: id => { H.rafs = H.rafs.filter(x => x.id !== id); }, reduced: false };
  H.step = ms => { H.t += ms; const due = H.timers.filter(x => x.at <= H.t); H.timers = H.timers.filter(x => x.at > H.t); due.forEach(x => x.f()); };
  H.frame = () => { const r = H.rafs; H.rafs = []; r.forEach(x => x.f(H.t)); };
  return H; }
function mk(props, H) { const c = new Component(props || {}); c._hostExtra = (H || fakeHost()).extra; c.componentDidMount(); return c; }
function settle(c, H, limit) { for (let i = 0; i < (limit || 4000) && (Object.keys(c._jobs()).length || H.timers.length); i++) H.step(30); }
// ---------------------------------------------------------------- display-name rule
const BAD = [/Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/];
const badSeen = new Set();
function scanText(s, where) { if (typeof s !== 'string') return; BAD.forEach(re => { if (re.test(s)) badSeen.add(where + ': ' + s.slice(0, 90)); }); }
scanText(markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '), 'markup text');
(markup.match(/aria-label="[^"{]*"/g) || []).forEach(a => scanText(a, 'markup aria'));
// ---------------------------------------------------------------- the markup evaluated as the runtime would
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) { const inTag = src.lastIndexOf('<', m.index) > src.lastIndexOf('>', m.index);
    out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], inTag } : { close: !!m[2], tag: m[3], attrs: m[4] }); } return out; }
const TOK = tokens(markup), EXEMPT = new Set(['tourOn', 'tourMenuOn']);
let lastRendered = new Set(), lastTexts = []; const ariaMarks = new Set();
const words = s => (String(s).match(/[A-Za-z]+/g) || []).length;
function resolveAll(vals, tag, opts) {
  opts = opts || {}; const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [];
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]]; for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let d = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (t.hole || t.dtour !== undefined) continue; if (!t.close) d++; else { d--; if (d === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc, exempt) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.dtour !== undefined) { rendered.add(t.dtour); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); else if (typeof v !== 'function') { scanText(String(v), 'hole ' + t.hole); if (!t.inTag && !exempt) texts.push([t.hole, String(v)]); if (t.inTag && /[_^]\{/.test(String(v))) ariaMarks.add(t.hole + ': ' + String(v).slice(0, 60)); } continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc, exempt || EXEMPT.has(cond)); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach((it, ix) => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2]), exempt); }); }
      i = end; } }
  run(0, TOK.length, [{}], false); lastRendered = rendered; lastTexts = texts;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
  if (opts.noRunning) { const long = texts.filter(x => words(x[1]) > 8); need(long.length === 0, tag + ': explanations off, running text ' + JSON.stringify(long.slice(0, 2))); }
}
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
need(['PrepBench.dc.html', 'Preprocess.dc.html', 'Main.dc.html'].every(h => markup.indexOf('href="' + h + '"') >= 0), 'the three links');
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime');
// static text of the markup outside the tutorial blocks: labels only
{ const outside = markup.replace(/<sc-if value="\{\{ (tourOn|tourMenuOn) \}\}"[\s\S]*?<\/div><\/sc-if>/g, ' ');
  const st = outside.replace(/<[^>]*>/g, '\n').split('\n').map(x => x.replace(/\{\{[^}]*\}\}/g, '').trim()).filter(Boolean);
  need(st.every(x => words(x) <= 8), 'static labels only: ' + st.filter(x => words(x) > 8).slice(0, 2)); }
// ---------------------------------------------------------------- canvases
const canvasStrings = [];
function stubCanvas(w, h) { const log = [];
  const ctx = new Proxy({}, { get(t, k) { if (k in t) return t[k]; if (k === 'measureText') return s => ({ width: 7 * String(s).length });
      return (...a) => { if (k === 'fillText') canvasStrings.push(String(a[0])); log.push(String(k) + JSON.stringify(a)); }; },
    set(t, k, v) { log.push(String(k) + '=' + v); t[k] = v; return true; } });
  const L = {}; return { width: 0, height: 0, log, L, getContext: () => ctx, getBoundingClientRect: () => ({ left: 0, top: 0, width: w, height: h }),
    addEventListener(t, f) { L[t] = (L[t] || 0) + 1; }, removeEventListener(t) { L[t]--; } }; }
function mount(c) { const v = c.renderVals(), P = stubCanvas(700, 420), T = stubCanvas(700, 260), Hh = stubCanvas(330, 96); v.setProbe(P); v.setTraces(T); v.setHist(Hh); return { P, T, Hh }; }
// ---------------------------------------------------------------- (1) every state
const LAYERS = ['guided', 'standard', 'expert', 'author'], MODES = ['loaded', 'preparing'], STATS = ['count', 'rate', 'cv', 'noise', 'amp', 'burst'];
const H0 = fakeHost(), c = mk({}, H0); mount(c);
let v = c.renderVals(); resolveAll(v, 'initial', { noRunning: true });
need(v.pal === 'rose' && c._layer() === 'guided' && c._mode() === 'loaded' && !v.explOn, 'defaults: rose, guided, a loaded model, explanations off');
need(c._busy('rec') && v.probeBusy && /Detecting spikes/.test(v.probeWaitText), 'the first raw recording is read under the waiting mark');
settle(c, H0); v = c.renderVals(); need(!c._busy('rec') && !!c._R() && !!c._S() && /^computed now · saved /.test(v.provRec), 'read, computed now and saved: ' + v.provRec);
need(v.setProbe === c.renderVals().setProbe && v.setRoot === c.renderVals().setRoot, 'stable refs');
let states = 0;
const kinds = [0, 1];       // culture_01.h5 (raw) and culture_02_spikes (spike trains)
kinds.forEach(k => { c._openRec(k, false); settle(c, H0);
  LAYERS.forEach(L => MODES.forEach(M => STATS.forEach(st => [[true, true], [false, true], [true, false], [false, false]].forEach(([lo, ro]) => [false, true].forEach(ex => {
    c.setState({ layer: L, modelMode: M, stat: st, leftOpen: lo, rightOpen: ro, explOn: ex, xsel: ex ? 'stat_firing_rate' : null, sel: c._R().ids.slice(0, 20) });
    const vv = c.renderVals(); states++; const tag = [k, L, M, st, lo, ro, ex].join(' ');
    resolveAll(vv, tag, { noRunning: !ex });
    need(lastRendered.has('left-edge') && lastRendered.has('right-edge') && lastRendered.has('left-panel') === lo && lastRendered.has('right-panel') === ro && lastRendered.has('probe') && lastRendered.has('traces'), tag + ': panels and handles');
    if (lo !== ro) need(vv.gridCols.indexOf(lo ? '300px' : '40px') === 0, tag + ': the centre takes the room');
    if (!ex) need(!lastRendered.has('explain'), tag + ': no explanation card when off');
    else need(vv.xOn && vv.xSections.length === [1, 4, 7, 9][LAYERS.indexOf(L)], tag + ': the explanation at the layer');
  }))))); });
c.setState({ sel: [] });
['forest', 'teal', 'olive', 'rose'].forEach(p => { c.setState({ pal: p }); resolveAll(c.renderVals(), 'palette ' + p); c._redraw(); });
// ---------------------------------------------------------------- (2) layers and modes
LAYERS.forEach((L, li) => MODES.forEach(M => { c.setState({ layer: L, modelMode: M, stat: 'cv', explOn: false }); const vv = c.renderVals();
  need(vv.statChips.length === (li ? 6 : 1) && (li || vv.statChips[0].key === 'rate') && c._stat() === (li ? 'cv' : 'rate'), L + ': the statistics offered');
  need(vv.showExcl === li >= 1 && vv.showThr === li >= 2 && vv.isAuthor === (li === 3), L + ': exclusion from standard, thresholds from expert, the author line');
  need(vv.editThr === (M === 'preparing' && li >= 2) && c._setTheta(0.3) === vv.editThr, L + ' ' + M + ': thresholds editable only while preparing, expert and author');
  if (M === 'loaded') need(c._theta() === 0.1 && c._max() === null && /read-only/.test(vv.thrTag), L + ': the model\'s thresholds, read-only');
  const prop = [vv.maxTag, vv.cacheTag, vv.folderTag].concat(vv.legend.map(x => x.label), vv.statChips.map(x => x.tag)).join(' ');
  need(li < 2 || ((prop.match(/proposed/g) || []).length >= 5), L + ': the "proposed" labels (' + prop + ')');
  need(li < 2 || /listing proposed/.test(vv.folderTag) && vv.cacheTag === 'proposed', L + ': listing a folder and saved results labelled proposed');
  if (li === 3) need(/belong to the one configuration/.test(vv.authorLine) && /simulated data too/.test(vv.authorLine), 'author: the configuration line');
}));
c.setState({ layer: 'standard', modelMode: 'loaded', theta: null, max: null }); c._exclude([c._R().ids[0]]);
need(c._excl().length === 1 && /your choice/.test(c.renderVals().exclTag), 'a loaded model: exclusion by hand stays possible, recorded as your choice');
c._include([c._R().ids[0]]);
// ---------------------------------------------------------------- (3) statistics against the reference
const P = c._P(), C = c._core(), F = C.folder();
need(Object.keys(SLF).every(s => JSON.stringify(SLF[s].starts) === JSON.stringify(C.slices({ seed: +s, n_samples: SLF[s].n_samples }).starts)), 'the frame\'s chunk table is si_slices\' (numpy)');
need(F.every(it => SLF[String(it.seed)] && SLF[String(it.seed)].n_samples === it.n_samples && P.recording(C.FS, C.GW, C.BASE, it.T, it.seed).n_samples === it.n_samples), 'n_samples equal in numpy\'s table and the page');
need(F.every((it, k) => CASES.recordings[k].seed === it.seed && CASES.recordings[k].kind === it.kind), 'the reference\'s recordings are the frame\'s folder');
{ const R0 = { seed: F[0].seed, n_samples: F[0].n_samples, planted: P.recording(C.FS, C.GW, C.BASE, F[0].T, F[0].seed).spikes }, e = 7, a = C.signal(R0, e);
  let same = 0; for (let i = 0; i < 400; i++) { const k = Math.floor(i * 757.3) % R0.n_samples; if (a[k] === C.v(R0, e, k)) same++; }
  need(same === 400, 'signal() and v() give the same samples bit for bit (' + same + ')');
  const sl = SLF[String(F[0].seed)]; let eq = 0; sl.starts.forEach(s => { const x = a.subarray(s, s + sl.L); if (C.mad(x) === P.noiseMAD(x)) eq++; });
  need(eq === 20, 'the typed-array MAD equals prep_core noiseMAD bit for bit on the 20 chunks (' + eq + ')'); }
need(REF.max_abs_probe < 1e-9, 'the reference\'s port of the signal equals the page\'s at the probes: ' + REF.max_abs_probe);
const RR = F.map(it => C.read(it)); let maxRel = 0, nullMis = 0, spikesCmp = 0, spikeMis = 0, statsCmp = 0, noiseCmp = 0;
REF.recordings.forEach(r => { const R = RR[r.k]; R.ids.forEach(e => { spikesCmp += r.spikes[e].length; if (JSON.stringify(R.spikes[e]) !== JSON.stringify(r.spikes[e])) spikeMis++;
  if (r.noise) { noiseCmp++; maxRel = Math.max(maxRel, Math.abs(R.noise[e] - r.noise[e]) / r.noise[e]); } }); });
need(spikeMis === 0, 'the raw recordings\' spikes equal SpikeInterface\'s detection through si.from_recording, the trains equal the source: ' + spikeMis + ' electrodes differ');
REF.spans.forEach(sp => { const S = C.statistics(RR[sp.k], sp.t0, sp.t1); Object.keys(sp.stats).forEach(e => { const q = sp.stats[e], m = S[e]; statsCmp++;
  need(q[0] === m.count, 'count ' + sp.k + ' ' + e);
  [[q[1], m.rate], [q[2], m.cv], [q[3], m.noise], [q[4], m.amp]].forEach(([x, y], j) => { if ((x === null) !== (y === null)) nullMis++; else if (x !== null) maxRel = Math.max(maxRel, Math.abs(x - y) / Math.max(1e-300, Math.abs(x))); }); }); });
need(nullMis === 0 && maxRel < 1e-12, 'rate, CV (n >= 4), noise and median amplitude vs numpy / scipy / SpikeInterface: max rel ' + maxRel.toExponential(2) + ', None mismatches ' + nullMis);
need(REF.spans.some(sp => Object.values(sp.stats).some(q => q[0] > 0 && q[0] < 4 && q[2] === null)) && REF.spans.some(sp => Object.values(sp.stats).some(q => q[0] === 4 && q[2] !== null)), 'the CV rule is exercised at n = 3 and n = 4');
need(REF.spans.some(sp => Object.values(sp.stats).some(q => q[3] !== null && q[4] === null)), 'a raw electrode without a peak in the span has no amplitude');
need(REF.spans.every(sp => Object.values(sp.stats).every(q => q[4] === null || Math.abs(q[4]) > 5 * q[3])), 'every median peak amplitude is beyond 5 times the noise level (the detection threshold)');
// the values the frame shows: the table at whole span of culture_01 and culture_02_spikes
[0, 1].forEach(k => { c._openRec(k, false); settle(c, H0); c.setState({ layer: 'standard', sel: c._R().ids.slice(30, 40) }); const vv = c.renderVals(), sp = REF.spans.find(s => s.k === k && s.t0 === 0);
  vv.tRows.forEach(row => { const q = sp.stats[row.id], want = [c._fmt('count', q[0]), c._fmt('rate', q[1]), c._fmt('cv', q[2]), c._fmt('noise', q[3]), c._fmt('amp', q[4])];
    need(JSON.stringify(row.cells.map(x => x.v)) === JSON.stringify(want), 'table row ' + k + ':' + row.id + ' shows the reference ' + want); }); });
// ---------------------------------------------------------------- (4) regions against the real partition
let regCmp = 0, refusedN = 0;
REF.regions.forEach(g => { const G = C.regions(RR[g.k], g.theta, g.max, g.hand), tag = 'region case ' + g.k + ' theta ' + g.theta + ' max ' + g.max + ' hand ' + g.hand.length; regCmp++;
  need(JSON.stringify(G.kept) === JSON.stringify(g.kept) && JSON.stringify(G.below) === JSON.stringify(g.below) && JSON.stringify(G.above) === JSON.stringify(g.above), tag + ': kept, below, above');
  need(!!G.err === !!g.err, tag + ': refused by both or neither (' + g.err + ')');
  need(JSON.stringify(G.subs.map(s => [s.center, s.members])) === JSON.stringify(g.subs), tag + ': the regions');
  if (g.refusal) { refusedN++; const a = G.refusal, b = g.refusal;
    need(a.kind === b.kind && ['index', 'have', 'needNb', 'V', 'CE', 'formed', 'E'].every(q => a[q] === b[q]), tag + ': the refusal\'s numbers ' + JSON.stringify(a) + ' / ' + JSON.stringify(b));
    const txt = c._refusalText(G); need(txt.indexOf(String(b.V)) >= 0 && txt.indexOf(String(b.CE)) >= 0, tag + ': the refusal in words: ' + txt); } });
need(refusedN >= 10 && refusedN < regCmp, 'refusals and partitions both exercised: ' + refusedN + ' of ' + regCmp);
// through the page: an expert preparing a model, the same exclusions and thresholds as a reference case
{ const g = REF.regions.find(x => x.k === 1 && x.err && x.max !== null && x.hand.length) || REF.regions.find(x => x.k === 1 && x.err);
  c._openRec(1, false); settle(c, H0); c.setState({ layer: 'expert', modelMode: 'preparing' }); c._setTheta(g.theta); if (g.max !== null) c._setMax(g.max); c._include(c._excl()); c._exclude(g.hand);
  const vv = c.renderVals(); resolveAll(vv, 'page region case');
  need(vv.keptText === g.kept.length + ' of 144 kept' && vv.regRefused === !!g.err && vv.regLine === (g.err ? 'refused' : '9 regions of 9 can be formed'), 'the page shows the code\'s verdict: ' + vv.keptText + ' / ' + vv.regLine);
  need(vv.legend.find(x => x.key === 'below').count === String(g.below.length) && vv.legend.find(x => x.key === 'hand').count === String(g.hand.length), 'the legend counts the code\'s sets');
  c.setState({ modelMode: 'loaded' }); c._include(c._excl()); }
// ---------------------------------------------------------------- (5) selection
{ c._openRec(0, false); settle(c, H0); c.setState({ sel: [], layer: 'standard' }); const R = c._R(), L = c._probeLayout(), at = e => [L.x0 + (R.coords[e][1] + 0.5) * L.cell, L.y0 + (R.coords[e][0] + 0.5) * L.cell];
  const e1 = R.ids[14], e2 = R.ids[77]; let p = at(e1);
  c._pDown(p[0], p[1], false); c._pUp(p[0], p[1]); need(JSON.stringify(c._sel()) === JSON.stringify([e1]) && c.state.focus === e1, 'click selects one');
  p = at(e2); c._pDown(p[0], p[1], true); c._pUp(p[0], p[1]); need(JSON.stringify(c._sel()) === JSON.stringify([e1, e2].sort((a, b) => a - b)), 'shift-click adds');
  c._pDown(p[0], p[1], true); c._pUp(p[0], p[1]); need(JSON.stringify(c._sel()) === JSON.stringify([e1]), 'shift-click again removes');
  c._pDown(p[0], p[1], false); c._pUp(p[0], p[1]); need(JSON.stringify(c._sel()) === JSON.stringify([e2]), 'a plain click replaces');
  c._pDown(L.x0 + 1, L.y0 + 1, false); c._pUp(L.x0 + 1, L.y0 + 1); need(c._sel().length === 0, 'a click off any electrode selects none');
  const a = [L.x0 + 3 * L.cell + 1, L.y0 + 1 * L.cell + 1], b = [L.x0 + 7 * L.cell - 1, L.y0 + 4 * L.cell - 1];
  c._pDown(a[0], a[1], false); c._pMove(b[0], b[1]); need(!!c.state.rect, 'dragging draws the rectangle'); c._pUp(b[0], b[1]);
  const want = R.ids.filter(e => R.coords[e][1] >= 3 && R.coords[e][1] <= 6 && R.coords[e][0] >= 1 && R.coords[e][0] <= 3);
  need(JSON.stringify(c._sel()) === JSON.stringify(want) && want.length === 12 && !c.state.rect, 'the rectangle selects the 4 x 3 electrodes inside it');
  p = at(e1); c._pDown(p[0] - 30, p[1] - 30, true); c._pMove(p[0] + 2, p[1] + 2); c._pUp(p[0] + 2, p[1] + 2); need(c._sel().indexOf(e1) >= 0 && want.every(e => c._sel().indexOf(e) >= 0), 'shift-rectangle adds');
  v = c.renderVals(); v.selAll(); need(c._sel().length === 144, 'All'); v = c.renderVals(); c.setState({ sel: want }); c.renderVals().selInvert(); need(c._sel().length === 132 && want.every(e => c._sel().indexOf(e) < 0), 'Invert');
  c.renderVals().selNone(); need(c._sel().length === 0, 'None'); c.setState({ focus: null });
  need(c._pKey('ArrowRight', false) && c.state.focus === R.ids[0], 'the first arrow puts the focus on the first electrode');
  c._pKey('ArrowRight', false); c._pKey('ArrowDown', false); need(c.state.focus === C.BASE + 1 * C.GW + 1, 'arrows move the focus on the grid: ' + c.state.focus);
  c._pKey('ArrowUp', false); c._pKey('ArrowUp', false); c._pKey('ArrowLeft', false); c._pKey('ArrowLeft', false); need(c.state.focus === R.ids[0], 'the focus stops at the edges');
  c._pKey(' ', false); need(JSON.stringify(c._sel()) === JSON.stringify([R.ids[0]]), 'space selects the focus'); c._pKey(' ', false); need(c._sel().length === 0, 'space again deselects');
  c._pKey('a', true); need(c._sel().length === 144, 'ctrl or cmd + A selects all'); c._pKey('Escape', false); need(c._sel().length === 0, 'Escape selects none');
  need(!c._pKey('x', false), 'other keys are left alone');
  // the listeners are on the canvases; a pointer event goes through them
  const cv = c._cv().probe; need(cv && cv.L.pointerdown && cv.L.pointerup && cv.L.keydown, 'the probe listens to the pointer and the keys');
  p = at(e1); cv.L.pointerdown({ clientX: p[0], clientY: p[1] }); cv.L.pointerup({ clientX: p[0], clientY: p[1] }); need(JSON.stringify(c._sel()) === JSON.stringify([e1]), 'a pointer click on the canvas selects');
  // the trace view: rows, at most 16, zoom and scroll, keys
  c.setState({ sel: R.ids.slice(0, 40) }); v = c.renderVals(); need(c._rows().length === 16 && /16 of 40 drawn/.test(v.rowNote), 'at most 16 rows, with a note: ' + v.rowNote);
  const w0 = c._win(); need(Math.abs(w0[1] - w0[0] - 2) < 1e-6 && c._traceOk(), 'raw: 2 s of voltage by default');
  v.zoomOut(); v = c.renderVals(); need(Math.abs(c._win()[1] - c._win()[0] - 4) < 1e-6, 'zoom out'); v.zoomOut(); need(!c._traceOk() && /4 s or less/.test(c.renderVals().trNote), 'past 4 s the voltage is not read, with a note');
  c.renderVals().zoomIn(); c.renderVals().zoomIn(); const w1 = c._win(); c.renderVals().scrollR(); need(Math.abs(c._win()[0] - w1[0] - (w1[1] - w1[0]) / 2) < 1e-9, 'scroll on by half a view');
  c._cv().traces.L.keydown({ key: 'ArrowLeft', preventDefault() {} }); need(c._win()[0] < w1[0] + (w1[1] - w1[0]) / 2, 'the left key scrolls back');
  c.renderVals().winSpan(); need(c._win()[0] === 0 && Math.abs(c._win()[1] - c._Trec(c._item())) < 1e-9, '"Span" shows the whole span');
  for (let i = 0; i < 20; i++) c._scroll(-1); need(c._win()[0] >= 0, 'the view never leaves the span');
  settle(c, H0); c.setState({ win: null }); settle(c, H0); c._redraw(); need(!!c._env && c._env.key === c._trKey() && c._env.rows.length === 16, 'the voltage of the 16 rows is read for the view');
  { const e = c._rows()[3], k0 = Math.floor(c._win()[0] * C.FS), k1 = Math.ceil(c._win()[1] * C.FS); let mn = Infinity, mx = -Infinity; for (let k = k0; k < k1; k++) { const x = C.v(R, e, k); mn = Math.min(mn, x); mx = Math.max(mx, x); }
    need(Math.min(...c._env.rows[3].mins) === mn && Math.max(...c._env.rows[3].maxs) === mx, 'the envelope holds the signal\'s extremes in the view'); }
  c._openRec(1, false); settle(c, H0); c.setState({ sel: [c._R().ids[5]], view: 'traces' }); v = c.renderVals();
  need(!c._traceOk() && v.viewChips[0].dis && v.viewChips[2].dis && !v.viewChips[1].dis && /no voltage/.test(v.trNote), 'spike trains: no voltage, spikes only'); c.setState({ view: 'both' }); }
// ---------------------------------------------------------------- (6) explanations: every id shown, found, 1 / 4 / 7 / 9 sections
{ const ALL = [].concat(...Object.values(IDS.groups)), shown = c._shownIds(); need(shown.every(id => ALL.indexOf(id) >= 0), 'every parameter shown has an id of explain_ids.json');
  const must = ['stat_spike_count', 'stat_firing_rate', 'stat_cv_isi', 'stat_burst', 'stat_noise_level', 'stat_peak_amplitude', 'mfr_threshold_hz', 'mfr_max_hz', 'excluded_electrodes', 'selected_recording', 'data_folder_recordings', 'recording_span', 'cache_folder', 'source_kind', 'grid_width', 'pitch_um'];
  need(must.every(id => shown.indexOf(id) >= 0), 'the brief\'s 16 ids are all shown');
  const seen = new Set();
  LAYERS.forEach((L, li) => { c.setState({ layer: L, explOn: true, xsel: null, modelMode: 'preparing' }); const vv = c.renderVals();
    const btns = []; (function walk(o, d) { if (!o || typeof o !== 'object' || d > 4) return; if (Array.isArray(o)) { o.forEach(x => walk(x, d + 1)); return; }
      if (typeof o.go === 'function' && typeof o.aria === 'string' && 'show' in o) btns.push(o); Object.keys(o).forEach(k => { if (k !== 'tourItems') walk(o[k], d + 1); }); })(vv, 0);
    need(btns.length >= (li >= 2 ? 18 : li ? 15 : 12) && btns.every(b => b.show), L + ': the i buttons shown (' + btns.length + ')');
    btns.forEach(b => { b.go(); const x = c.renderVals(), id = c.state.xsel; seen.add(id); need(shown.indexOf(id) >= 0, 'an i button opens a shown id: ' + id);
      need(x.xOn && x.xFound === true && x.xSections.length === [1, 4, 7, 9][li], id + ' at ' + L + ': found, ' + x.xSections.length + ' sections'); });
    shown.forEach(id => { const E = c._explain(id, L); need(E.found && E.sections.length === [1, 4, 7, 9][li], id + ' explained at ' + L); }); });
  need(shown.every(id => seen.has(id)), 'every id shown has its i button: missing ' + shown.filter(id => !seen.has(id)));
  c.setState({ layer: 'expert', xsel: 'stat_cv_isi' }); need(c.renderVals().xSections.some(s => s.label === 'In formulas' && /ddof 0/.test(s.textS.map(g => g.t).join(''))), 'expert, explanations on: the formula');
  c.setState({ explOn: false, modelMode: 'loaded' }); }
// ---------------------------------------------------------------- (7) motion: paused renders no motion; the loop
{ const H = fakeHost(), k = mk({}, H), cv = mount(k); need(k._busy('rec') && H.rafs.length === 1, 'the waiting mark animates while reading');
  H.frame(); H.t += 500; const L1 = cv.P.log.length; k._redraw(); const a1 = cv.P.log.slice(L1).join('|'); H.t += 700; const L2 = cv.P.log.length; k._redraw(); const a2 = cv.P.log.slice(L2).join('|');
  need(a1 !== a2, 'not paused: two frames apart differ (the check bites)');
  k.renderVals().togglePause(); H.frame(); need(H.rafs.length === 0, 'paused: no frame is scheduled');
  H.t += 300; const L3 = cv.P.log.length; k._redraw(); const b1 = cv.P.log.slice(L3).join('|'); H.t += 900; const L4 = cv.P.log.length; k._redraw(); const b2 = cv.P.log.slice(L4).join('|');
  need(b1.length > 0 && b1 === b2, 'paused: two frames a second apart are identical, draw call for draw call');
  H.step(30); need(H.rafs.length === 0 && k._busy('rec'), 'paused: the computation goes on, the mark stays still');
  k.renderVals().togglePause(); need(H.rafs.length === 1, 'resumed: the mark moves again');
  settle(k, H); H.frame(); need(H.rafs.length === 0, 'nothing waiting: no animation at all');
  const rd = fakeHost(); rd.extra.reduced = true; const kr = mk({}, rd); mount(kr); rd.t += 400; const w = kr._wait('rec'); need(w.calm && w.t === 0, 'reduced motion: the mark is drawn still');
  kr.componentWillUnmount(); need(rd.timers.length === 0 && rd.rafs.length === 0 && Object.keys(kr._jobs()).length === 0, 'unmount stops the timers and the loop');
  { const Hv = fakeHost(), kv = mk({}, Hv); mount(kv); need(Hv.rafs.length === 1, 'reading: the mark animates'); document.hidden = true; kv._vis(); Hv.frame();
    need(Hv.rafs.length === 0 && kv._busy('rec'), 'page hidden: the loop stops, the computation goes on'); document.hidden = false; kv._vis(); need(Hv.rafs.length === 1, 'visible again: the loop resumes');
    settle(kv, Hv); kv.componentWillUnmount(); }
  const busyH = fakeHost(), kb = mk({}, busyH); mount(kb); const id0 = kb._jobs().rec.id; kb.renderVals().recompute(); need(kb._jobs().rec.id === id0, 'Recompute does nothing while the recording is still being read'); kb.componentWillUnmount();
  k.componentWillUnmount(); need(Object.values(cv).every(x => Object.values(x.L).every(q => q === 0)), 'unmount removes every listener'); }
// ---------------------------------------------------------------- (8) a replaced request never lands; (9) saved results
{ const H = fakeHost(), k = mk({}, H); mount(k); H.step(30); H.step(30); need(k._busy('rec') && k._jobs().rec.work.done() > 0, 'culture_01 is being read');
  k.renderVals().recItems[2].pick(); need(k._recIdx() === 2 && k._busy('rec'), 'a newer request (culture_03) replaces it'); settle(k, H);
  need(!k._cache().recs[k._key(F[0])] && !!k._cache().recs[k._key(F[2])] && k.state.prov.kind === 'computed', 'the replaced reading never lands');
  k._openRec(0, false); H.step(30); k._openRec(2, false); need(!k._busy('rec') && k.state.prov.kind === 'read' && /^read from the saved results · \d{4}-\d\d-\d\d \d\d:\d\d$/.test(k.renderVals().provRec), 'a recording seen before is read from the saved results, with no wait: ' + k.renderVals().provRec);
  settle(k, H); need(!k._cache().recs[k._key(F[0])], 'and the abandoned one did not land either');
  k._openRec(4, false); need(!k._busy('rec') && k.renderVals().provRec === 'read from the saved results · 2026-11-27 16:05', 'the result saved by an earlier session (illustrative) is read at once');
  k._openRec(2, false); k.renderVals().setT0 && k._setSpan(5, 15); need(k._busy('stats') && k.state.provS.kind === 'wait', 'a new span is computed under the mark'); k._setSpan(6, 16); need(k._jobs().stats && k._jobs().stats.id > 0, 'and replaced by a newer span');
  settle(k, H); const CA = k._cache(), key = k._key(F[2]); need(!CA.stats[key + '|5|15'] && !!CA.stats[key + '|6|16'] && k.state.provS.kind === 'computed', 'the replaced span never lands');
  k._setSpan(0, k._Trec(F[2])); need(!k._busy('stats') && k.state.provS.kind === 'read', 'the whole span: read, no wait'); k._setSpan(6, 16); need(!k._busy('stats') && k.state.provS.kind === 'read', 'a span seen before: read, no wait');
  k.setState({ sel: k._R().ids.slice(0, 3) }); need(k._busy('traces'), 'the voltage is read under the mark'); const firstKey = k._jobs().traces.key; k._zoom(0.5); need(k._jobs().traces.key !== firstKey, 'a zoom replaces the request');
  settle(k, H); need(k._env.key === k._trKey() && k._env.key !== firstKey, 'the replaced voltage never lands');
  k.renderVals().recompute(); need(k._busy('rec') && k.state.prov.kind === 'wait', 'Recompute ignores the saved result'); settle(k, H); need(k.state.prov.kind === 'computed', 'and computes it now');
  need(k._R().ids.every(e => JSON.stringify(k._R().spikes[e]) === JSON.stringify(REF.recordings[2].spikes[e])), 'the recomputed spikes are the same');
  need(k._isWhole(k._span()) || k.state.pendingSpan === null, 'the span after recomputing');
  const d1 = C.delay('open', 144 * 30, 1), d2 = C.delay('open', 144 * 60, 1), d3 = C.delay('open', 144 * 30, 1); need(d2 > d1 && d1 === d3, 'the simulated delay is seeded and grows with the request: ' + d1 + ', ' + d2);
  k.componentWillUnmount(); }
// ---------------------------------------------------------------- (12) zoom, wheel, pan; the probe's zoom; spikes as dots
{ const H = fakeHost(), k = mk({}, H), cv = mount(k); settle(k, H); const R = k._R(), D = k._dr(), sp = k._span(), PW = 700 - D.TL - D.TR;
  k.setState({ sel: R.ids.slice(60, 76), layer: 'standard' }); settle(k, H);
  const tUnder = x => k._tAt(x), same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  // the old faults, now gone: a stored window outside a new span cannot invert; the default is 2 s at the start
  k.setState({ win: { z: 3, v0: 1e9 } }); let ww = k._win(); need(ww[0] < ww[1] && ww[1] <= sp[1] && ww[0] >= sp[0], 'a stale window is pushed back inside the span: ' + ww);
  k.setState({ win: null }); const w0 = k._win(); need(w0[0] === 0 && Math.abs(w0[1] - 2) < 1e-6, 'raw: the default view is the first 2 s');
  // + then - returns exactly; the wheel in then out at one pointer returns exactly; from Fit and back
  let v1 = k.renderVals(); v1.zoomIn(); v1 = k.renderVals(); v1.zoomOut(); need(same(k._win(), w0), '+ then - returns exactly to the starting window ' + JSON.stringify(k._win()));
  k._tWheel(D.TL + 0.37 * PW, 0, -100, 0, false); k._tWheel(D.TL + 0.37 * PW, 0, -100, 0, false); k._tWheel(D.TL + 0.37 * PW, 0, 100, 0, false); k._tWheel(D.TL + 0.37 * PW, 0, 100, 0, false);
  need(same(k._win(), w0), 'two wheel notches in and two out at the same pointer return exactly: ' + JSON.stringify(k._win()));
  for (let i = 0; i < 9; i++) k._tWheel(D.TL + 0.61 * PW, 0, -3, 0, false); for (let i = 0; i < 9; i++) k._tWheel(D.TL + 0.61 * PW, 0, 3, 0, false);
  need(same(k._win(), w0), 'nine trackpad steps of 3 px in and out return exactly');
  k.renderVals().winSpan(); const wf = k._win(); need(wf[0] === sp[0] && wf[1] === sp[1] && /×1\.0 zoom/.test(k.renderVals().winText), 'Fit is the whole span, "(×1.0 zoom)": ' + k.renderVals().winText);
  for (let i = 0; i < 5; i++) k._tWheel(D.TL + 0.2 * PW, 0, -100, 0, false); for (let i = 0; i < 5; i++) k._tWheel(D.TL + 0.2 * PW, 0, 100, 0, false); need(same(k._win(), wf), 'from Fit, in and out again: the whole span exactly');
  need(Math.abs(k._core().view.wheelFactor(-100, 0) - 1.25) < 1e-12 && Math.abs(k._core().view.wheelFactor(-3, 1) - 1.25) < 1e-4 && Math.abs(Math.pow(k._core().view.wheelFactor(-10, 0), 10) - 1.25) < 1e-12, 'one notch (100 px or 3 lines) = 1.25; ten 10 px steps = one notch');
  // the instant under the pointer stays under it (tolerance 1e-6 s: the start is kept on a 1 us grid)
  let maxDrift = 0; for (let i = 0; i < 60; i++) { k.setState({ win: { z: 2 + (i % 5) * 0.7, v0: 3 + i * 0.2 } }); const x = D.TL + PW * (0.1 + 0.8 * ((i * 0.618) % 1)), t0 = tUnder(x);
    k._tWheel(x, 0, (i % 2 ? 1 : -1) * (20 + i * 3), 0, false); const t1 = tUnder(x), ws = k._win(); if (ws[0] > sp[0] + 1e-9 && ws[1] < sp[1] - 1e-9) maxDrift = Math.max(maxDrift, Math.abs(t1 - t0)); }
  need(maxDrift <= 1e-6, 'the instant under the pointer is unchanged by a wheel zoom, within 1e-6 s: max ' + maxDrift.toExponential(2));
  // shift + wheel and a sideways wheel pan; drag pans; double-click fits; keys
  k.setState({ win: { z: 4, v0: 10 } }); let a0 = k._win(); k._tWheel(D.TL + 100, 0, 100, 0, true); let a1 = k._win();
  need(Math.abs((a1[1] - a1[0]) - (a0[1] - a0[0])) < 1e-9 && a1[0] > a0[0], 'shift + wheel pans, keeping the length'); k._tWheel(D.TL + 100, -50, 2, 0, false); need(k._win()[0] < a1[0], 'a sideways wheel pans back');
  a0 = k._win(); const tc = cv.T.L; need(tc.pointerdown && tc.pointermove && tc.pointerup && tc.dblclick && tc.wheel && tc.keydown, 'the trace view listens to the wheel, the pointer, double-click and keys');
  const TLs = k._cv().traces.L; TLs.pointerdown({ clientX: 400, clientY: 50 }); TLs.pointermove({ clientX: 300, clientY: 50 }); TLs.pointerup({});
  a1 = k._win(); need(Math.abs((a1[0] - a0[0]) - 100 / PW * (a0[1] - a0[0])) < 2e-6, 'dragging 100 px to the left pans on by 100 px of time');
  TLs.dblclick({}); need(same(k._win(), [sp[0], sp[1]]), 'double-click fits');
  ['+', '+', '+'].forEach(q => TLs.keydown({ key: q, preventDefault() {} })); need(Math.abs((k._win()[1] - k._win()[0]) * 8 - (sp[1] - sp[0])) < 1e-6, '+ from the keyboard zooms by 2');
  TLs.keydown({ key: 'ArrowRight', preventDefault() {} }); TLs.keydown({ key: '-', preventDefault() {} }); TLs.keydown({ key: '0', preventDefault() {} }); need(same(k._win(), [sp[0], sp[1]]), '- and 0 from the keyboard');
  // limits: a 5 ms floor, never beyond the span, never inverted, never NaN, under 200 random events
  for (let i = 0; i < 40; i++) k._tWheel(D.TL + 10, 0, -300, 0, false); need(Math.abs((k._win()[1] - k._win()[0]) - 0.005) < 1e-9 && k.renderVals().tMinOn, 'the smallest window is 5 ms: ' + (k._win()[1] - k._win()[0]));
  let rs = 12345; const rnd = () => (rs = (rs * 1103515245 + 12345) % 2147483648) / 2147483648; let bad = 0, badP = 0;
  const PLs = k._cv().probe.L;
  for (let i = 0; i < 200; i++) { const r = rnd(), x = -50 + rnd() * 800, y = rnd() * 420, ev = { clientX: x, clientY: y, deltaX: (rnd() - 0.5) * 400, deltaY: (rnd() - 0.5) * 900, deltaMode: Math.floor(rnd() * 3), shiftKey: rnd() < 0.2, preventDefault() {} };
    if (r < 0.3) TLs.wheel(ev); else if (r < 0.45) { TLs.pointerdown(ev); TLs.pointermove({ clientX: x + (rnd() - 0.5) * 2000, clientY: y }); TLs.pointerup({}); }
    else if (r < 0.55) TLs.keydown({ key: ['+', '-', '0', 'ArrowLeft', 'ArrowRight', '='][Math.floor(rnd() * 6)], preventDefault() {} });
    else if (r < 0.7) PLs.wheel(ev); else if (r < 0.8) { PLs.pointerdown(ev); PLs.pointermove({ clientX: x + (rnd() - 0.5) * 900, clientY: y + (rnd() - 0.5) * 900 }); PLs.pointerup({ clientX: x, clientY: y }); }
    else if (r < 0.85) PLs.keydown({ key: ['+', '-', '0'][Math.floor(rnd() * 3)], preventDefault() {} }); else if (r < 0.9) k.renderVals().zoomOut(); else if (r < 0.95) k.renderVals().scrollR(); else k.renderVals().pZoomIn();
    const q = k._win(), L = q[1] - q[0]; if (!(isFinite(q[0]) && isFinite(q[1]) && q[0] >= sp[0] && q[1] <= sp[1] && L >= 0.005 - 1e-9 && L <= sp[1] - sp[0] + 1e-12)) bad++;
    const P2 = k._PV(); if (!(isFinite(P2.k) && P2.k >= 1 && P2.k <= 8 && P2.ox <= 0 && P2.ox + P2.k * 700 >= 700 - 1e-9 && P2.oy <= 0 && P2.oy + P2.k * 420 >= 420 - 1e-9)) badP++; }
  need(bad === 0 && badP === 0, '200 random wheel / drag / key events: the window always inside the span, never inverted or NaN (' + bad + '), the probe never lost (' + badP + ')');
  resolveAll(k.renderVals(), 'after 200 random events', { noRunning: true });
  // preventDefault: on the two views only
  let pd = 0; TLs.wheel({ clientX: 200, clientY: 30, deltaY: 100, preventDefault() { pd++; } }); PLs.wheel({ clientX: 200, clientY: 30, deltaY: 100, preventDefault() { pd++; } });
  need(pd === 2 && !cv.Hh.L.wheel, 'the wheel over the trace view and the probe calls preventDefault; no wheel listener elsewhere (the histogram, the page): the page scrolls there');
  need(markup.indexOf('onWheel') < 0, 'no wheel handler in the markup');
  // the probe: zoom at the pointer keeps the electrode under it; drag pans when zoomed; shift-drag still selects; Fit; double-click; keys
  PLs.keydown({ key: '0', preventDefault() {} }); need(k._PV().k === 1, '0 fits the probe'); let L0 = k._probeLayout(); const e9 = R.ids[50], at9 = [L0.x0 + (R.coords[e9][1] + 0.5) * L0.cell, L0.y0 + (R.coords[e9][0] + 0.5) * L0.cell];
  PLs.wheel({ clientX: at9[0], clientY: at9[1], deltaY: -300, deltaMode: 0, preventDefault() {} }); let L1 = k._probeLayout();
  need(k._PV().k > 1.9 && k._core().hit(R, L1, at9[0], at9[1]) === e9, 'the wheel zooms the probe around the pointer: the electrode under it stays under it (×' + k._PV().k.toFixed(2) + ')');
  need(Math.abs(L1.cell / L0.cell - k._PV().k) < 1e-9 && /^×/.test(k.renderVals().pZoomText), 'the cells grow by the zoom; the zoom is shown');
  const before = k._PV(); PLs.pointerdown({ clientX: 300, clientY: 200 }); PLs.pointermove({ clientX: 260, clientY: 170 }); PLs.pointerup({ clientX: 260, clientY: 170 });
  const after = k._PV(); need(after.k === before.k && (after.ox !== before.ox || after.oy !== before.oy) && !k.state.rect, 'zoomed: a drag pans the probe');
  const sel0 = k._sel().length; PLs.pointerdown({ clientX: 100, clientY: 100, shiftKey: true }); PLs.pointermove({ clientX: 420, clientY: 330 }); PLs.pointerup({ clientX: 420, clientY: 330 }); need(k._sel().length > sel0, 'zoomed: shift-drag still adds a rectangle');
  k.renderVals().pFit(); need(k._PV().k === 1 && k.renderVals().pFitOn, 'Fit returns the whole probe'); k.renderVals().pZoomIn(); need(k._PV().k === 2, '+ zooms the probe by 2'); PLs.dblclick({}); need(k._PV().k === 1, 'double-click fits the probe');
  for (let i = 0; i < 30; i++) k.renderVals().pZoomIn(); need(k._PV().k === 8 && k.renderVals().pZoomMaxOn, 'the probe zooms at most 8 times');
  resolveAll(k.renderVals(), 'probe zoomed', { noRunning: true }); k.renderVals().pFit();
  // spikes as dots: every dot at a detected spike's time and at the trace's value there; the count when zoomed in
  const REFR = REF.recordings[0], FS = C.FS;
  function dotsNow(tag) { settle(k, H); k._redraw(); const vv = k.renderVals(); resolveAll(vv, tag, { noRunning: true }); return k._lastDots; }
  function checkDots(dots, tag) { let bad2 = 0; const env = k._env; const w = k._win();
    dots.forEach(d => { const ok = REFR.spikes[d.e].indexOf(d.s) >= 0 && d.t === d.s / FS && d.t >= w[0] && d.t < w[1] && Math.abs(d.v - REFR.amps[d.e][REFR.spikes[d.e].indexOf(d.s)]) <= 1e-9 * Math.abs(d.v) && d.v === k._core().v(R, d.e, d.s);
      // the dot's y is the trace's value mapped as the row's line is drawn
      const er = env.rows[d.row]; let lo = Infinity, hi = -Infinity; const A = er.samples ? er.samples.vals : er.mins, B = er.samples ? er.samples.vals : er.maxs; for (let q = 0; q < A.length; q++) { lo = Math.min(lo, A[q]); hi = Math.max(hi, B[q]); }
      const rh = (260 - D.TT - D.TB) / k._rows().length, ym = D.TT + d.row * rh + rh / 2, yy = ym - (d.v - (hi + lo) / 2) * (rh * 0.8) / (hi - lo);
      const xx = D.TL + (d.t - w[0]) / (w[1] - w[0]) * PW; if (!ok || Math.abs(yy - d.y) > 1e-9 || Math.abs(xx - d.x) > 1e-9 || d.v < lo - 1e-9 || d.v > hi + 1e-9) bad2++; });
    need(bad2 === 0 && dots.length > 0, tag + ': ' + dots.length + ' dots, each at a detected spike (the reference\'s peak), its time s / fs and the trace\'s value at that sample, on the line (' + bad2 + ' wrong)'); }
  const inView = w => k._rows().reduce((t, e) => t + REFR.spikes[e].filter(s2 => s2 / FS >= w[0] && s2 / FS < w[1]).length, 0);
  k.setState({ view: 'both', sel: R.ids.slice(0, 144).filter(e => REFR.spikes[e].length > 150).slice(0, 16) }); settle(k, H);
  // find a 20 ms window with several spikes in the rows: zoomed in, each spike is its own dot
  const allT = [].concat(...k._rows().map(e => REFR.spikes[e].map(s2 => s2 / FS))).sort((a2, b2) => a2 - b2); const tq = allT[Math.floor(allT.length / 3)];
  k.setState({ win: { z: Math.log2((sp[1] - sp[0]) / 0.02), v0: tq - 0.005 } }); let dots = dotsNow('zoomed in, dots'); checkDots(dots, '20 ms window');
  need(k._env.rows[0].samples && dots.length === inView(k._win()) && dots.every(d => d.n === 1), 'zoomed in: one dot per spike in view (' + dots.length + ' of ' + inView(k._win()) + '), the line through every sample');
  k.setState({ win: { z: Math.log2((sp[1] - sp[0]) / 4), v0: 1 } }); dots = dotsNow('4 s window, dots'); checkDots(dots, '4 s window');
  const merged = dots.filter(d => d.n > 1); need(merged.length > 0 && dots.reduce((t, d) => t + d.n, 0) === inView(k._win()) && new Set(dots.map(d => d.row + ':' + Math.floor(d.x))).size === dots.length, 'zoomed out: one dot per pixel column and row, ' + merged.length + ' standing for several; they count every spike in view');
  need(merged.every(d => { const col = Math.floor(d.x); const mine = REFR.spikes[d.e].map((s2, j) => ({ s2, v: REFR.amps[d.e][j], x: D.TL + (s2 / FS - k._win()[0]) / (k._win()[1] - k._win()[0]) * PW })).filter(q => Math.floor(q.x) === col && q.s2 / FS >= k._win()[0] && q.s2 / FS < k._win()[1]); return mine.length === d.n && Math.min(...mine.map(q => q.v)) === d.v; }), 'a merged dot is the column\'s most negative spike, and its count is right');
  const m0 = merged[0]; k._cv().traces.L.pointermove({ clientX: m0.x + 1, clientY: m0.y }); need(k.state.hover && k.state.hover.text === m0.n + ' spikes', 'pointing at it says "' + m0.n + ' spikes"'); k._redraw();
  need(canvasStrings.indexOf(m0.n + ' spikes') >= 0, 'the hover text is drawn'); resolveAll(k.renderVals(), 'hover', { noRunning: true }); k._cv().traces.L.pointerleave({}); need(!k.state.hover, 'leaving clears it');
  let vv = k.renderVals(); need(vv.hasSpikeLegend && vv.spikeLegend === 'detected spike' && lastRendered.has('dot-legend'), 'the legend entry "detected spike"');
  k.setState({ view: 'traces' }); dots = dotsNow('voltage only'); need(dots.length === 0 && !k.renderVals().hasSpikeLegend, '"Traces": the voltage alone');
  k.setState({ view: 'spikes' }); dots = dotsNow('spikes only'); need(dots.length === 0 && cv.T.log.some(x => /^lineTo/.test(x)), '"Spikes": raster ticks, no dots');
  k.setState({ view: 'both', win: null }); k._fitT(); dots = dotsNow('both, whole span'); need(dots.length === 0 && /tick/.test(k.renderVals().spikeLegend), 'past 4 s no voltage is drawn: the spikes become ticks, and the legend says so');
  // a newer window is read while the older one stays drawn, under a small waiting mark; paused: no motion
  k.setState({ win: { z: Math.log2((sp[1] - sp[0]) / 1), v0: 2 } }); settle(k, H); k._scroll(0.3); need(k._busy('traces'), 'panning reads the new window');
  const L5 = cv.T.log.length; k._redraw(); const logA = cv.T.log.slice(L5).join('|'); need(/arc/.test(logA), 'meanwhile the older window\'s voltage and dots stay drawn');
  k.setState({ paused: true }); H.t += 50; let L6 = cv.T.log.length; k._redraw(); const p1 = cv.T.log.slice(L6).join('|'); H.t += 900; L6 = cv.T.log.length; k._redraw(); const p2 = cv.T.log.slice(L6).join('|');
  need(p1 === p2 && p1.length > 0, 'paused: the trace view with its dots and mark is identical a second later'); H.frame(); need(H.rafs.length === 0, 'paused: nothing scheduled');
  k.setState({ paused: false }); settle(k, H);
  // a spike-train source: dots on a baseline
  k._openRec(1, false); settle(k, H); k.setState({ sel: k._R().ids.slice(0, 5), view: 'both' }); k.setState({ win: { z: 3, v0: 4 } }); dots = dotsNow('spike trains');
  const R1 = k._R(), wv = k._win(); need(dots.length > 0 && dots.every(d => d.v === null && R1.spikes[d.e].indexOf(d.s) >= 0) && dots.reduce((t, d) => t + d.n, 0) === k._rows().reduce((t, e) => t + R1.times[e].filter(t2 => t2 >= wv[0] && t2 < wv[1]).length, 0) && k.renderVals().spikeLegend === 'spike', 'spike trains: rows of dots on a baseline, every spike counted');
  LAYERS.forEach(L => [true, false].forEach(ex => { k.setState({ layer: L, explOn: ex }); resolveAll(k.renderVals(), 'new states ' + L + ' ' + ex, { noRunning: !ex }); }));
  k.componentWillUnmount(); }
// ---------------------------------------------------------------- (10) the tutorials
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/inspect.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/inspect.md', 'utf8');
need(TOURS.frame === 'Inspect.dc.html' && TOURS.data.indexOf(NAMES.presets.synth) >= 0 && /no electrodes/.test(TOURS.data) && /illustrative/.test(TOURS.data), 'the tour file names its frame, its data, and says the synthetic data have no electrodes');
const staticTargets = new Set((markup.match(/data-tour="[^"{]*"/g) || []).map(a => a.slice(11, -1)));
need(!/data-tour="[^"]*\{\{/.test(markup), 'no templated targets');
const kT = new Component({}), DO = kT._tourDo(), OK = kT._tourOk();
TOURS.tours.forEach(t => { need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length > 0, 'tour ' + t.id);
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1); need(typeof st.title === 'string' && st.title.length > 2, w + ': a title');
    need(LAYERS.every(L => typeof st.text[L] === 'string' && st.text[L].length >= 10), w + ': four layer texts'); need(staticTargets.has(st.target), w + ': target ' + st.target);
    if (st.action) need(typeof DO[st.action] === 'function', w + ': action ' + st.action); if (st.expect) need(typeof OK[st.expect] === 'function', w + ': predicate ' + st.expect);
    need(!st.expect || !!st.action, w + ': a step that waits has a "Do it for me"'); }); });
const visited = new Set();
TOURS.tours.forEach(t => { const H = fakeHost(), k = mk({}, H); mount(k);
  k.renderVals().toggleMenu(); let vv = k.renderVals(); need(vv.tourMenuOn && vv.tourItems.length === TOURS.tours.length, 'the tutorials list'); resolveAll(vv, 'the tutorials list');
  vv.tourItems.find(x => x.title === t.title).start(); vv = k.renderVals(); need(vv.tourOn && !vv.tourMenuOn && k.state.tour.id === t.id, t.id + ': started');
  t.steps.forEach((st, i) => { const w = t.id + ' step ' + (i + 1); vv = k.renderVals(); need(k.state.tour && k.state.tour.i === i, w + ': reached');
    resolveAll(vv, w, { noRunning: !k.state.explOn }); need(lastRendered.has(st.target), w + ': target ' + st.target + ' rendered'); visited.add(st.target);
    need(vv.tStepTitle === st.title && vv.tCount === 'Step ' + (i + 1) + ' of ' + t.steps.length, w + ': the coach card');
    const lay = k.state.layer; LAYERS.forEach(L => { k._noUpdate = true; k.state = Object.assign({}, k.state, { layer: L }); k._noUpdate = false; const vl = k.renderVals(); resolveAll(vl, w + ' at ' + L);
      need(vl.tTextS.map(g => g.t).join('') === st.text[L], w + ': the ' + L + ' text'); }); k.state = Object.assign({}, k.state, { layer: lay });
    if (st.expect) { need(!k._tourOk()[st.expect](), w + ': not passed before its action'); vv = k.renderVals(); need(vv.tWaiting && vv.tHasAction && !vv.tCanNext && !vv.tCanFinish, w + ': waiting, with Do it for me');
      vv.tDo(); settle(k, H); vv = k.renderVals(); need(k._tourOk()[st.expect](), w + ': done after its action'); need(!vv.tWaiting && !vv.tHasAction, w + ': no longer waiting');
      resolveAll(vv, w + ' after its action'); need(lastRendered.has(st.target), w + ': target ' + st.target + ' still rendered after the action'); }
    else { need(lastRendered.has(st.target), w + ': target rendered (a reading step)'); need(vv.tCanNext || vv.tCanFinish, w + ': a reading step can be passed at once'); }
    if (i < t.steps.length - 1) vv.tNext(); else { need(vv.tCanFinish, w + ': Finish'); vv.tEnd(); } });
  need(!k.state.tour, t.id + ': reaches the end'); k.componentWillUnmount(); });
const REQUIRED = ['time-zoom', 'probe-zoom', 'dot-legend', 'layers', 'modes', 'explain-switch', 'pause', 'tutorials', 'links', 'palettes', 'left-panel', 'left-edge', 'source', 'folder', 'recordings', 'span', 'saved', 'recompute',
  'probe-facts', 'stat-chips', 'scale', 'probe', 'legend', 'sel-tools', 'trace-tools', 'traces', 'explain', 'right-panel', 'right-edge', 'table', 'thresholds', 'hist', 'exclusion', 'regions', 'author-line'];
need(REQUIRED.every(r => visited.has(r)), 'the tours cover every panel, view and control group: missing ' + REQUIRED.filter(r => !visited.has(r)));
need([...staticTargets].every(r => REQUIRED.indexOf(r) >= 0), 'every target is in the coverage list: ' + [...staticTargets].filter(r => REQUIRED.indexOf(r) < 0));
// Back and End; the ring and the coach card
{ const k = mk({}, fakeHost()); k.setState({ tour: { id: 'first', i: 0 } }); let vv = k.renderVals(); need(!vv.tCanBack, 'no Back on the first step'); vv.tDo(); k.renderVals().tNext(); vv = k.renderVals();
  need(vv.tCanBack, 'Back from step 2'); vv.tBack(); need(k.state.tour.i === 0, 'Back returns'); k.renderVals().tEnd(); need(!k.state.tour, 'End ends');
  global.window.innerWidth = 1440; global.window.innerHeight = 900; let wl = 0; global.window.addEventListener = () => { wl++; }; global.window.removeEventListener = () => { wl--; };
  const RECTS = { probe: [320, 130, 740, 400], traces: [320, 600, 740, 260], recordings: [14, 200, 280, 300], thresholds: [1080, 300, 340, 260], layers: [200, 8, 300, 40] };
  const root = { querySelector: sel => { const id = /data-tour="([^"]+)"/.exec(sel)[1], r = RECTS[id]; return r ? { getBoundingClientRect: () => ({ left: r[0], top: r[1], width: r[2], height: r[3] }), scrollIntoView() {} } : null; } };
  k.renderVals().setRoot(root); need(wl === 2, 'resize and scroll listeners');
  Object.keys(RECTS).forEach(id => { k._tours = () => ({ data: '', tours: [{ id: 'p', title: 'p', about: 'p', minutes: 1, steps: [{ target: id, title: 'p', text: { guided: 'pppppppppp', standard: 'pppppppppp', expert: 'pppppppppp', author: 'pppppppppp' } }] }] });
    k.setState({ tour: { id: 'p', i: 0 }, ring: null }); const x = k.renderVals(), g = k.state.ring; need(x.ringOn && x.ringX === RECTS[id][0] - 4, 'ring round ' + id);
    need(!(x.coachX < g.x + g.w && g.x < x.coachX + x.coachW && x.coachY < g.y + g.h && g.y < x.coachY + x.coachH), 'the coach card does not cover ' + id); });
  k.renderVals().setRoot(null); need(wl === 0, 'listeners removed'); k.componentWillUnmount(); }
// the page
need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
const mdT = MD.split(/^## Tour \d+: /m).slice(1); need(mdT.length === TOURS.tours.length, 'the page has every tour');
TOURS.tours.forEach((t, k) => { const sec = mdT[k] || '', title = sec.split('\n')[0], steps = (sec.match(/^\d+\. \*\*([^*]+)\.\*\*/mg) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\.\*\*$/, ''));
  need(title === t.title, 'page tour title ' + title); need(steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title), 'page tour ' + t.id + ': the steps one to one');
  need(sec.indexOf('**In more detail.**') >= 0, 'page tour ' + t.id + ': In more detail'); });
need(MD.indexOf(NAMES.presets.synth) >= 0 && /no electrodes, no probe and no spike detection/.test(MD), 'the page says what the synthetic data are and what they lack');
// the synthetic source: says so, shows the illustrative recordings
{ const k = mk({ source: 'synth' }, fakeHost()); k.setState({ explOn: true }); const x = k.renderVals(); resolveAll(x, 'synthetic source');
  need(x.isSynth && x.sourceChips[1].label === NAMES.presets.synth && x.sourceChips[1].on && /no electrodes/.test(x.synthLabel) && /100 simulated neurons/.test(x.synthNote) && x.recItems.length === 6, 'synthetic: named from names.json, says it has no electrodes, the illustrative recordings shown');
  k.componentWillUnmount(); }
// ---------------------------------------------------------------- (11) the forbidden names
scanText(MD, 'the page'); scanText(TOURS.data, 'tour data'); TOURS.tours.forEach(t => { scanText(t.title + ' ' + t.about, 'tour'); t.steps.forEach(st => LAYERS.forEach(L => scanText(st.title + ' ' + st.text[L], 'tour ' + t.id))); });
c._redraw(); canvasStrings.forEach(s => scanText(s, 'canvas'));
need(canvasStrings.length > 100, 'canvas text was drawn and scanned: ' + canvasStrings.length);
need(badSeen.size === 0, 'no project name, decision id or campaign identifier: ' + [...badSeen].slice(0, 4).join(' | '));
need(ariaMarks.size === 0 && !/aria-label="[^"]*[_^]\{/.test(markup), 'no attribute (aria-label and the rest) carries a raw mark, in any state resolved: ' + [...ariaMarks].slice(0, 3));
{ const q = new Component({}); need(q._plain('Mean rate N_{e} / T_{rec}') === 'Mean rate N e / T rec' && q._plain('q_{omega_{m}}') === 'q omega m', 'the plain form: ' + q._plain('q_{omega_{m}}')); }
c.componentWillUnmount(); need(docL === 0, 'every visibility listener removed (' + docL + ')');
console.log('states resolved:', states, '; canvas strings scanned:', canvasStrings.length, '; spikes compared:', spikesCmp, '(electrodes:', REF.recordings.length * 144, ')',
  '; noise levels:', noiseCmp, '; statistics cases:', statsCmp, '; max relative difference:', maxRel.toExponential(2), '; region cases:', regCmp, '(' + refusedN + ' refused)');
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
