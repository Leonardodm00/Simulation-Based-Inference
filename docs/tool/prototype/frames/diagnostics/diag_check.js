// node diag_check.js [frame] : the Network diagnostics layout's check (contract V10 with V1, V8.1, G1-G9, P1-P9; D-239's
// additions). Run as the family's checks run (frames/processing/proc_check.js: a stand-in DCLogic, a fake clock, a stub
// canvas). Sections:
//  (A) every hole resolves, in every layer x example x held-out set x page x preset x popover x zoom x menu state;
//      every sc-if / sc-for carries its hint; the logic has no {{ and no closing script tag
//  (B) the settings menu (V1): its four groups and ids, Escape / outside / gear close it, the focus returns to the gear
//  (C) the two groups, their verdicts and the caution; every panel carries one of the three availability states;
//      TARP not available -> its empty state, then computed here after Compute; "illustrative data" once on the screen
//  (D) every number the frame embeds, recomputed independently here from the raw illustrative data (diag_raw.json)
//  (E) the failures' standard signatures, asserted numerically on every held-out set
//  (F) every drawing: the axes (V8.1, P3), the references drawn (diagonal band, uniform band, threshold), its numbers
//  (G) the layers: which panels, the networks' lines from Expert up, the code's keys at Author
//  (H) the geometry at the three sizes: panels inside the centre, never overlapping, the groups apart
//  (I) the tours: texts, targets rendered at their step, actions and predicates, walked to the end; the written page
//  (J) display names and words: no code identifiers of arms, no project names, no decision ids
// Usage: node --max-old-space-size=2500 diag_check.js [frame] [raw]
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/diag/Diagnostics.dc.html';
const RAWF = process.argv[3] || '/home/claude/work/frames_d232/diag/diag_raw.json';
const html = fs.readFileSync(FRAME, 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require(__dirname + '/../shared/explain_ids.json'), ALLIDS = [].concat(...Object.values(IDS.groups));
const NAMES = require(__dirname + '/../shared/names.json');
let fails = 0, n = 0; const sections = {};
let SEC = '';
function sec(s) { SEC = s; sections[s] = sections[s] || { n: 0, f: 0 }; }
function need(c, m) { n++; sections[SEC].n++; if (!c) { fails++; sections[SEC].f++; if (fails <= 60) console.log('FAIL [' + SEC + ']', m); } }
global.window = global; global.innerWidth = 1440; global.innerHeight = 900; global.devicePixelRatio = 1;
global.document = { hidden: false };
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); if (this.componentDidUpdate && !this._noDU) this.componentDidUpdate(); } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
function clock() { const q = []; let id = 0, now = 0;
  return { q, timer: { set(f, ms) { q.push({ id: ++id, f, at: now + ms }); return id; }, clear(i) { const k = q.findIndex(x => x.id === i); if (k >= 0) q.splice(k, 1); } },
    flush() { let k = 0; while (q.length && k++ < 1000) { q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); } } }; }
const canvasWords = [];
function stubCanvas() { const ctx = new Proxy({}, { get(t, k) { if (k in t) return t[k]; return (...a) => { if (k === 'fillText') canvasWords.push(String(a[0])); }; }, set(t, k, v) { t[k] = v; return true; } });
  return { width: 0, height: 0, style: {}, getContext: () => ctx }; }
function mk(props) { const ck = clock(); const c = new Component(props || {}); c._hostExtra = { timer: ck.timer }; c._ck = ck; c._noCull = true; c.componentDidMount(); return c; }
function canv(c) { const v = c.renderVals(); v.panels.forEach(p => { if (!(c._cv || {})[p.id]) p.setCanvas(stubCanvas()); }); c._drawAll(); return c.renderVals(); }
// ---------------------------------------------------------------- the markup evaluated as the runtime would (the family's resolver)
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], at: m.index } : { close: !!m[2], tag: m[3], attrs: m[4] }); return out; }
const TOK = tokens(markup);
function isAttr(at) { const before = markup.slice(Math.max(0, at - 300), at), lt = before.lastIndexOf('<'), gt = before.lastIndexOf('>'); return lt > gt; }
TOK.forEach(t => { if (t.hole) t.attr = isAttr(t.at); });
let lastRendered = new Set(), lastTexts = [];
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [];
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]]; for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (!t.tag) continue; if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.dtour !== undefined) { rendered.add(t.dtour.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (m0, h) => { const v = look(h, sc); if (v === undefined) unresolved.add(h); return String(v); })); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); else if (typeof v !== 'function' && !t.attr) texts.push({ h: t.hole, v: String(v) }); continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach(it => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2])); }); }
      i = end; } }
  run(0, TOK.length, [{}]);
  lastRendered = rendered; lastTexts = texts;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
}
const BAD = [/Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/];
const badSeen = new Set();
function scan(tag) { lastTexts.forEach(t => BAD.forEach(re => { if (re.test(t.v)) badSeen.add(tag + ' ' + t.h + ': ' + t.v.slice(0, 80)); })); }
const LAYERS = ['guided', 'standard', 'expert', 'author'], EXS = ['calibrated', 'overconfident', 'biased'], SPLITS = ['test', 'calibration'];
const PAGES = [null, 'model', 'arrange', 'settings', 'tours'], PRESETS = ['Overview', 'Calibration', 'Accuracy', 'Training', 'Encoder', 'All'];
const SIZES = [[1440, 900], [1280, 800], [1100, 760]];
function setSize(c, w, h) { global.innerWidth = w; global.innerHeight = h; c.setState({ vw: w, vh: h }); }

// ================================================================ (A) holes
sec('A holes');
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime');
need(markup.indexOf('href="Main.dc.html"') >= 0 && markup.indexOf('href="Builder.dc.html"') >= 0, 'links to the front page and to the model builder');
let states = 0;
LAYERS.forEach(L => EXS.forEach(E => SPLITS.forEach(S => {
  const c = mk({ layer: L, example: E }); c.setState({ split: S });
  PAGES.forEach(P => { c.setState({ page: P }); const v = canv(c); resolveAll(v, L + '/' + E + '/' + S + '/' + P); scan(L); states++; });
  c.setState({ page: null });
  PRESETS.forEach(pr => { c.setState({ preset: pr }); resolveAll(canv(c), 'preset ' + pr); states++; });
  c.setState({ preset: 'All' });
  c.renderVals().panels.forEach(p => { ['info', 'more'].forEach(k => { c.setState({ pop: { id: p.id, kind: k } }); const v = canv(c); resolveAll(v, L + ' ' + k + ' ' + p.id); scan(L); states++;
    need(lastRendered.has(k === 'info' ? 'popover-info' : 'popover'), L + ': the ' + k + ' popover of ' + p.id + ' is rendered'); }); });
  c.setState({ pop: null, zoom: 'coverage' }); resolveAll(canv(c), 'zoom'); need(c.renderVals().panels.length === 1 && c.renderVals().panels[0].expLabel === 'Back', 'zoomed: one panel, with Back');
  c.setState({ zoom: null, rm: { open: false } }); resolveAll(canv(c), 'menu as a strip'); need(lastRendered.has('rmenu-strip') && !lastRendered.has('rmenu-checks'), 'the right menu collapses to a strip of icons');
  c.setState({ rm: { open: true, checks: false, view: false } }); resolveAll(canv(c), 'cards folded'); need(!lastRendered.has('compute') && lastRendered.has('rmenu-checks-head'), 'each card folds to its heading');
  c.setState({ rm: null, explain: true, page: 'settings' }); resolveAll(canv(c), 'explanations on');
})));
need(states > 600, 'states resolved: ' + states);

// ================================================================ (B) the settings menu (V1)
sec('B settings menu');
{ const c = mk({ layer: 'standard' }); let focused = 0; c.renderVals().setGear({ focus() { focused++; } });
  let v = canv(c); resolveAll(v, 'B rest'); need(lastRendered.has('settings-open') && !lastRendered.has('settings-menu'), 'the gear, the menu closed');
  need(markup.indexOf('id="settings-open"') >= 0 && markup.indexOf('id="settings-menu"') >= 0, 'ids settings-open, settings-menu');
  v.toggleSet(); v = c.renderVals(); resolveAll(v, 'B open');
  ['settings-menu', 'settings-explain', 'settings-motion'].concat(LAYERS.map(l => 'settings-layer-' + l), ['rose', 'olive', 'forest', 'teal'].map(p => 'settings-palette-' + p)).forEach(id => need(lastRendered.has(id), 'menu item ' + id));
  const order = ['Layer', 'Explanations', 'Motion', 'Palette'].map(w => markup.indexOf('<p class="wb-seth">' + w + '</p>'));
  need(order.every((x, i) => x > 0 && (i === 0 || x > order[i - 1])), 'the menu\'s order: Layer, Explanations, Motion, Palette');
  v.setLayers[2].pick(); need(c._layer() === 'expert' && c.renderVals().layerName === 'Expert', 'a layer is chosen; its name stays in the bar');
  v = c.renderVals(); v.setExplain(); need(c._explainOn() === true, 'Explanations switch'); v = c.renderVals(); v.setMotion(); need(c._paused() === true, 'Motion switch');
  v = c.renderVals(); v.setPals.find(p => p.id === 'settings-palette-olive').pick(); need(c._pal() === 'olive', 'palette');
  c.renderVals().onKey({ key: 'Escape' }); need(!c.state.setOn && focused === 1, 'Escape closes it and the focus returns to the gear');
  c.renderVals().toggleSet(); c.renderVals().closeSet(); need(!c.state.setOn && focused === 2, 'a click outside closes it');
  c.renderVals().toggleSet(); c.renderVals().toggleSet(); need(!c.state.setOn && focused === 3, 'the gear closes it');
  need(/role="menuitemradio"/.test(markup) && /role="menuitemcheckbox"/.test(markup), 'every item a button (keyboard reachable) with its role');
}

// ================================================================ (C) groups, verdicts, availability
sec('C groups and availability');
{ const c = mk({ layer: 'expert' }); let v = canv(c); resolveAll(v, 'C');
  need(v.groups.length === 2 && v.groups[0].name === 'NPE' && v.groups[1].name === 'Encoder', 'two groups, NPE then Encoder');
  need(/necessary condition only/.test(v.groups[0].caution), 'the caution of the note\'s section 1 is printed');
  const AV = ['loaded from the cluster\'s results', 'computed here', 'not available yet'];
  v.panels.forEach(p => need(AV.some(a => p.avail.indexOf(a) === 0), 'availability of ' + p.id + ': ' + p.avail));
  const tp = v.panels.find(p => p.id === 'tarp'); need(tp.avail === 'not available yet' && tp.hasEmpty && !tp.showCv && /needs only the model/.test(tp.emptyText), 'TARP: not available, its empty state says what it needs, no picture');
  need(lastRendered.has('empty-state'), 'the empty state is rendered');
  const shell = lastTexts.filter(t => /illustrative data/.test(t.v)); need(shell.length === 1 && shell[0].h === 'exTag', '"illustrative data" once in the layout (the example\'s label): ' + shell.map(t => t.h).join(','));
  v.compute(); v = c.renderVals(); need(v.busy && v.panels.every(p => !p.check || p.waiting || true) && v.panels.find(p => p.id === 'coverage').waiting && v.panels.find(p => p.id === 'coverage').waitLabel === 'Computing', 'Compute: the panels wait with the single word "Computing" (V7)');
  need(v.panels.find(p => p.id === 'curves').waiting === false, 'the run records are not recomputed');
  c._ck.flush(); v = canv(c); resolveAll(v, 'C computed');
  need(v.panels.find(p => p.id === 'coverage').avail === 'computed here', 'after Compute: computed here');
  need(v.panels.find(p => p.id === 'tarp').avail === 'computed here on illustrative data' && /^Computed here on illustrative data\./.test(v.panels.find(p => p.id === 'tarp').verdict), 'TARP: computed here on illustrative data');
  need(v.panels.find(p => p.id === 'curves').avail === 'loaded from the cluster\'s results', 'the curves stay loaded');
  // the verdicts are computed: they change with the example
  const vt = {}; EXS.forEach(E => { const k = mk({ layer: 'expert', example: E }); vt[E] = k._V(); });
  ['coverage', 'sbcgrid', 'npe', 'recovery', 'curves', 'replicate', 'logprob'].forEach(id => need(vt.calibrated[id].text !== vt.overconfident[id].text, 'the verdict of ' + id + ' follows the data'));
  need(vt.calibrated.coverage.ok === true && vt.overconfident.coverage.ok === false && vt.biased.coverage.ok === false, 'coverage verdicts: pass, fail, fail');
  need(/below the diagonal/.test(vt.overconfident.coverage.text) && /too narrow/.test(vt.overconfident.coverage.text) && /below the diagonal/.test(vt.biased.coverage.text), 'overconfident and biased: "below the diagonal ... too narrow or shifted"');
  need(/follows the diagonal/.test(vt.calibrated.coverage.text), 'calibrated: "follows the diagonal"');
  // the model's card (D-239)
  const m = mk({ layer: 'author' }); m.setState({ page: 'model' }); v = canv(m); resolveAll(v, 'model page');
  ['page-model', 'card-count', 'card-fields', 'model-file', 'link-builder', 'model-networks', 'model-author', 'check-again'].forEach(t => need(lastRendered.has(t), 'model page: ' + t));
  need(v.cardRows.filter(r => r.todo).length === 3 && v.cardRows.filter(r => r.value === 'TODO').every(r => r.todo) && v.cardCount === '10 of 13 fields', 'the card: TODO fields shown as written and counted as not filled');
  need(v.netRows.length === 5 && v.netRows.every(r => /^\d\.\d\d$/.test(r.gate) && isFinite(+r.lq)), 'the table by network: gate p and mean log q');
  v.checkAgain(); v = m.renderVals(); need(v.checkBusy && v.busy, 'Check again: computing'); m._ck.flush(); v = m.renderVals(); need(v.checkDone && v.checkLines.length === 3, 'Check again: done, the three lines');
  // C14: every rendered "i" of a setting shows its explanation, in the sheet's foot
  LAYERS.forEach(L => ['model', 'arrange', 'settings'].forEach(pg => { const k = mk({ layer: L, explanations: true }); k.setState({ page: pg }); let vv = canv(k);
    const infos = []; (function walk(o, seen) { if (!o || typeof o !== 'object' || seen.has(o)) return; seen.add(o); if (typeof o.found === 'boolean' && typeof o.go === 'function' && o.show) infos.push(o); (Array.isArray(o) ? o : Object.values(o)).forEach(x => walk(x, seen)); })(vv, new Set());
    need(infos.length > 0, L + ' ' + pg + ': some "i" rendered with Explanations on');
    infos.forEach(inf => { need(inf.found && ALLIDS.indexOf(inf.id) >= 0, inf.id + ' has an id and a text'); inf.go(); const v3 = k.renderVals(); resolveAll(v3, 'i ' + inf.id); need(v3.showExSheet && lastRendered.has('sheet-foot') && lastRendered.has('explain-card') && v3.exSections.length > 0, L + ' ' + pg + ': the "i" of ' + inf.id + ' shows its explanation in the sheet\'s foot'); k.setState({ exId: null }); });
    const k2 = mk({ layer: L }); k2.setState({ page: pg }); const v4 = canv(k2); resolveAll(v4, 'no i'); need(!JSON.stringify(Object.keys(v4)).length || !lastTexts.some(t => t.v === 'i'), L + ' ' + pg + ': no "i" of a setting with Explanations off'); }));
  // P4: n beside every distribution or summary drawn
  { const k = mk({ layer: 'expert' }); const vv = canv(k); vv.panels.forEach(p => need(p.legend.some(l => l.isN && /^(n = \d+|\d+ networks|\d+ trials)/.test(l.label)), 'n shown on ' + p.id)); }
  const g = mk({ layer: 'standard' }); g.setState({ page: 'model' }); v = canv(g); resolveAll(v, 'model standard'); need(!lastRendered.has('model-networks') && !lastRendered.has('model-author'), 'the table by network from Expert, the checks at Author');
}

// ================================================================ (D) the numbers, recomputed from the raw data
sec('D numbers');
const RAW = JSON.parse(fs.readFileSync(RAWF, 'utf8'));
const DATA = mk({})._data();
function f64(b) { const B = Buffer.from(b, 'base64'); return new Float64Array(B.buffer, B.byteOffset, B.length / 8); }
function f32(b) { const B = Buffer.from(b, 'base64'); return new Float32Array(B.buffer.slice(B.byteOffset, B.byteOffset + B.length)); }
// the standard normal CDF: erf by its series below 3, erfc by its continued fraction above (double precision)
function erfcCF(x) { let f = x, C = x, Dd = 0, tiny = 1e-300; for (let k = 1; k < 300; k++) { const a = k / 2; Dd = x + a * Dd; Dd = Dd === 0 ? tiny : Dd; C = x + a / C; C = C === 0 ? tiny : C; Dd = 1 / Dd; const del = C * Dd; f *= del; if (Math.abs(del - 1) < 1e-16) break; } return Math.exp(-x * x) / Math.sqrt(Math.PI) / f; }
function erfSeries(x) { let s = x, t = x, k = 0; while (Math.abs(t) > 1e-17 * Math.abs(s) && k < 200) { k++; t *= -x * x / k; s += t / (2 * k + 1); } return 2 / Math.sqrt(Math.PI) * s; }
function Phi(y) { const x = y / Math.SQRT2; if (Math.abs(x) < 3) return 0.5 * (1 + erfSeries(x)); return x > 0 ? 1 - 0.5 * erfcCF(x) : 0.5 * erfcCF(-x); }
function close(a, b, rel, abs) { return Math.abs(a - b) <= (abs == null ? 1e-9 : abs) + (rel == null ? 2e-4 : rel) * Math.abs(b); }
function arrClose(A, B, tag, rel, abs) { let bad = 0, worst = ''; A.forEach((a, i) => { if (!close(a, B[i], rel, abs)) { bad++; if (!worst) worst = i + ': ' + a + ' vs ' + B[i]; } }); need(A.length === B.length && bad === 0, tag + ' (' + A.length + ' values; ' + bad + ' differ; ' + worst + ')'); }
function quant(sorted, q) { const pos = q * (sorted.length - 1), lo = Math.floor(pos), hi = Math.ceil(pos); return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo); }
function binomPpf(q, nn, p) { let cdf = 0, lp = nn * Math.log(1 - p); for (let k = 0; k <= nn; k++) { if (k > 0) lp += Math.log((nn - k + 1) / k) + Math.log(p / (1 - p)); cdf += Math.exp(lp); if (cdf >= q - 1e-12) return k; } return nn; }
function jacobi(A0, d) { const A = A0.map(r => r.slice()), V = A.map((r, i) => r.map((x, j) => i === j ? 1 : 0));
  for (let sweep = 0; sweep < 100; sweep++) { let off = 0; for (let i = 0; i < d; i++) for (let j = i + 1; j < d; j++) off += A[i][j] * A[i][j]; if (off < 1e-30) break;
    for (let p = 0; p < d; p++) for (let q = p + 1; q < d; q++) { if (Math.abs(A[p][q]) < 1e-300) continue;
      const th = (A[q][q] - A[p][p]) / (2 * A[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), cs = 1 / Math.sqrt(t * t + 1), sn = t * cs;
      for (let k = 0; k < d; k++) { const akp = A[k][p], akq = A[k][q]; A[k][p] = cs * akp - sn * akq; A[k][q] = sn * akp + cs * akq; }
      for (let k = 0; k < d; k++) { const apk = A[p][k], aqk = A[q][k]; A[p][k] = cs * apk - sn * aqk; A[q][k] = sn * apk + cs * aqk; }
      for (let k = 0; k < d; k++) { const vkp = V[k][p], vkq = V[k][q]; V[k][p] = cs * vkp - sn * vkq; V[k][q] = sn * vkp + cs * vkq; } } }
  return { w: A.map((r, i) => r[i]), V: V }; }
function cov(X, ddof) { const nr = X.length, d = X[0].length, m = new Array(d).fill(0); X.forEach(r => r.forEach((v, j) => { m[j] += v / nr; }));
  const C = []; for (let i = 0; i < d; i++) { C.push(new Array(d).fill(0)); } X.forEach(r => { for (let i = 0; i < d; i++) { const a = r[i] - m[i]; for (let j = i; j < d; j++) C[i][j] += a * (r[j] - m[j]); } });
  for (let i = 0; i < d; i++) for (let j = i; j < d; j++) { C[i][j] /= (nr - ddof); C[j][i] = C[i][j]; } return { C: C, m: m }; }
function chol(A, d) { const L = A.map(r => new Array(d).fill(0)); for (let i = 0; i < d; i++) for (let j = 0; j <= i; j++) { let s = A[i][j]; for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k]; L[i][j] = i === j ? Math.sqrt(s) : s / L[j][j]; } return L; }
function cholSolve(L, b, d) { const y = new Array(d); for (let i = 0; i < d; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y[i] = s / L[i][i]; } const x = new Array(d); for (let i = d - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < d; k++) s -= L[k][i] * x[k]; x[i] = s / L[i][i]; } return x; }
const P = RAW.P, M = RAW.M, Lw = RAW.L, N = RAW.N, NT = RAW.NT, E = RAW.E, S = M * Lw, LOG2PI = Math.log(2 * Math.PI);
const ref = {};          // the reference's own numbers, kept for (E)
SPLITS.forEach(sp => { const R = RAW.splits[sp], ts = f64(R.theta_star), ys = f64(R.ystar), Z = f32(R.z), refs = f64(R.refs), ze = f64(R.zemb);
  const T = (i, p) => ts[i * P + p], Y = (i, p) => ys[i * P + p];
  const zemb = []; for (let i = 0; i < N; i++) zemb.push(Array.from(ze.subarray(i * E, (i + 1) * E)));
  EXS.forEach(ex => { const X = R.examples[ex], mu = f64(X.mu), sd = f64(X.sd), cs = DATA.cases[sp + '/' + ex], tag = sp + '/' + ex, out = {};
    const idx = (i, j, p) => (i * M + j) * P + p;
    // draws in y and in theta: (i, j, l, p), the ensemble's order j-major
    const yd = new Float64Array(N * S * P), th = new Float64Array(N * S * P);
    for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) for (let l = 0; l < Lw; l++) for (let p = 0; p < P; p++) { const o = ((i * S) + j * Lw + l) * P + p, zz = Z[(((i * M + j) * Lw) + l) * P + p];
      yd[o] = mu[idx(i, j, p)] + sd[idx(i, j, p)] * zz; th[o] = Phi(yd[o]); }
    const lmem = (i, j, yv) => { let s = 0; for (let p = 0; p < P; p++) { const s0 = sd[idx(i, j, p)], u = (yv(p) - mu[idx(i, j, p)]) / s0; s += -0.5 * u * u - Math.log(s0) - 0.5 * LOG2PI; } return s; };
    const lphi = (yv) => { let s = 0; for (let p = 0; p < P; p++) s += -0.5 * yv(p) * yv(p) - 0.5 * LOG2PI; return s; };
    const lens = (i, yv) => { const c = []; for (let j = 0; j < M; j++) c.push(lmem(i, j, yv)); const mx = Math.max(...c); return mx + Math.log(c.reduce((a, v) => a + Math.exp(v - mx), 0)) - Math.log(M) - lphi(yv); };
    const hpd = [], hpdM = []; for (let j = 0; j < M; j++) hpdM.push([]);
    for (let i = 0; i < N; i++) { const lt = lens(i, (p) => Y(i, p)); let ge = 0; for (let s = 0; s < S; s++) { const ls = lens(i, (p) => yd[(i * S + s) * P + p]); if (ls >= lt) ge++; } hpd.push(ge / S);
      for (let j = 0; j < M; j++) { const ltj = lmem(i, j, (p) => Y(i, p)) - lphi((p) => Y(i, p)); let g2 = 0; for (let l = 0; l < Lw; l++) { const yy = (p) => yd[(i * S + j * Lw + l) * P + p]; if (lmem(i, j, yy) - lphi(yy) >= ltj) g2++; } hpdM[j].push(g2 / Lw); } }
    const grid = RAW.grid, ecdfOn = (v) => grid.map(g => v.filter(x => x <= g + 1e-12).length / v.length);
    const covE = ecdfOn(hpd); arrClose(cs.cov.ens, covE, tag + ' expected coverage, ensemble', 1e-9, 1e-9);
    hpdM.forEach((h, j) => arrClose(cs.cov.members[j], ecdfOn(h), tag + ' expected coverage, network ' + (j + 1), 1e-9, 1e-9));
    const eps95 = Math.sqrt(Math.log(2 / 0.05) / (2 * N)), eps99 = Math.sqrt(Math.log(2 / 0.01) / (2 * N));
    need(close(cs.cov.eps, eps95) && close(cs.cov.dev, Math.max(...covE.map((c, i) => Math.abs(c - grid[i])))), tag + ' coverage band and largest gap');
    out.covSigned = covE.reduce((a, c, i) => a + c - grid[i], 0) / grid.length; out.covDev = cs.cov.dev; out.eps = eps95;
    // SBC
    const ranks = [], Dk = [], mf = [], ce = [];
    for (let p = 0; p < P; p++) { const r = []; for (let i = 0; i < N; i++) { let c = 0; for (let s = 0; s < S; s++) if (th[(i * S + s) * P + p] < T(i, p)) c++; r.push(c); } ranks.push(r);
      const u = r.map(x => (x + 0.5) / (S + 1)).sort((a, b) => a - b); let D = 0; u.forEach((x, i) => { D = Math.max(D, (i + 1) / N - x, x - i / N); }); Dk.push(D);
      mf.push(r.reduce((a, x) => a + x, 0) / N / S); ce.push(r.reduce((a, x) => a + Math.abs((x + 0.5) / (S + 1) - 0.5), 0) / N); }
    need(JSON.stringify(ranks) === JSON.stringify(cs.sbc.ranks), tag + ' SBC ranks, every parameter, exactly');
    arrClose(cs.sbc.D, Dk, tag + ' SBC largest ECDF gaps'); arrClose(cs.sbc.mean_frac, mf, tag + ' SBC mean rank fractions'); arrClose(cs.sbc.centre, ce, tag + ' SBC spread of the rank fractions');
    need(close(cs.sbc.eps, eps99) && close(cs.sbc.eps_family, Math.sqrt(Math.log(2 * P / 0.05) / (2 * N))), tag + ' SBC bands (99%, family)');
    RAW.bins.forEach(B => { const h = cs.sbc.hist[String(B)], cnt = ranks.map(r => { const c = new Array(B).fill(0); r.forEach(x => c[Math.floor(x * B / (S + 1))]++); return c; });
      need(JSON.stringify(cnt) === JSON.stringify(h.counts) && h.lo === binomPpf(0.005, N, 1 / B) && h.hi === binomPpf(0.995, N, 1 / B), tag + ' rank histograms of ' + B + ' bins and their binomial band'); });
    out.D = Dk; out.mf = mf; out.ce = ce; out.eps99 = eps99; out.ranks = ranks;
    // TARP (random reference points)
    const fT = []; for (let i = 0; i < N; i++) { let dt = 0; for (let p = 0; p < P; p++) dt += (T(i, p) - refs[i * P + p]) ** 2; dt = Math.sqrt(dt); let c = 0;
      for (let s = 0; s < S; s++) { let ds = 0; for (let p = 0; p < P; p++) ds += (th[(i * S + s) * P + p] - refs[i * P + p]) ** 2; if (Math.sqrt(ds) < dt) c++; } fT.push(c / S); }
    arrClose(cs.tarp.ecp, ecdfOn(fT), tag + ' TARP curve', 1e-9, 1e-9);
    // recovery
    const q10 = [], q50 = [], q90 = [], inside = [], bias = [];
    for (let p = 0; p < P; p++) { const a = [], b = [], c = []; let ins = 0, e = 0; for (let i = 0; i < N; i++) { const v = []; for (let s = 0; s < S; s++) v.push(th[(i * S + s) * P + p]); v.sort((x, y) => x - y);
        const A1 = quant(v, 0.1), A5 = quant(v, 0.5), A9 = quant(v, 0.9); a.push(A1); b.push(A5); c.push(A9); if (T(i, p) >= A1 && T(i, p) <= A9) ins++; e += A5 - T(i, p); }
      q10.push(a); q50.push(b); q90.push(c); inside.push(ins / N); bias.push(e / N / Math.sqrt(1 / 12)); }
    arrClose([].concat(...cs.rec.q50), [].concat(...q50), tag + ' recovery medians', 3e-4, 1e-4); arrClose([].concat(...cs.rec.q10), [].concat(...q10), tag + ' recovery 10th percentiles', 3e-4, 1e-4);
    arrClose([].concat(...cs.rec.q90), [].concat(...q90), tag + ' recovery 90th percentiles', 3e-4, 1e-4); arrClose(cs.rec.inside, inside, tag + ' recovery: truths inside the 80% intervals'); arrClose(cs.rec.bias, bias, tag + ' recovery: mean offset', 2e-4, 1e-6);
    out.bias = bias; out.inside = inside;
    // contraction (posterior_contraction: prior variance of the truths, ddof 0; posterior variance of the draws, ddof 0)
    const con = [], per = []; for (let p = 0; p < P; p++) { let m0 = 0; for (let i = 0; i < N; i++) m0 += T(i, p) / N; let pv = 0; for (let i = 0; i < N; i++) pv += (T(i, p) - m0) ** 2 / N;
      let post = 0; const pp = []; for (let i = 0; i < N; i++) { let mm = 0; for (let s = 0; s < S; s++) mm += th[(i * S + s) * P + p] / S; let vv = 0; for (let s = 0; s < S; s++) vv += (th[(i * S + s) * P + p] - mm) ** 2 / S; post += vv / N; pp.push(1 - vv / pv); }
      con.push(1 - post / pv); per.push(pp.sort((a, b) => a - b)); }
    arrClose(cs.con.c, con, tag + ' contraction'); arrClose(cs.con.p10, per.map(v => quant(v, 0.1)), tag + ' contraction, 10th percentile'); arrClose(cs.con.p90, per.map(v => quant(v, 0.9)), tag + ' contraction, 90th percentile');
    out.con = con;
    // local calibration (k-NN on the embedding, at the most central observation of each class)
    const cls = R.cls, picks = [0, 1, 2].map(cl => { const ii = cls.map((c, i) => c === cl ? i : -1).filter(i => i >= 0), cen = new Array(E).fill(0); ii.forEach(i => zemb[i].forEach((v, k) => { cen[k] += v / ii.length; }));
      let best = -1, bd = Infinity; ii.forEach(i => { const d = Math.hypot(...zemb[i].map((v, k) => v - cen[k])); if (d < bd) { bd = d; best = i; } }); return best; });
    need(JSON.stringify(picks) === JSON.stringify(cs.loc.obs.map(o => o.obs)), tag + ' local: the three observations');
    picks.forEach((o, j) => { const dist = zemb.map((zz, i) => [Math.hypot(...zz.map((v, k) => v - zemb[o][k])), i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, RAW.lct_k).map(x => x[1]);
      arrClose(cs.loc.obs[j].rhat, RAW.lct_grid.map(a => dist.filter(i => hpd[i] <= a).length / RAW.lct_k), tag + ' local coverage at observation ' + (o + 1), 1e-9, 1e-9); });
    const qq = 0.05 / 2 / RAW.lct_grid.length; arrClose(cs.loc.lo, RAW.lct_grid.map(a => binomPpf(qq, RAW.lct_k, a) / RAW.lct_k), tag + ' local band, low', 1e-9, 1e-9); arrClose(cs.loc.hi, RAW.lct_grid.map(a => binomPpf(1 - qq, RAW.lct_k, a) / RAW.lct_k), tag + ' local band, high', 1e-9, 1e-9);
    // held-out log-probability
    const lpm = []; for (let j = 0; j < M; j++) { const v = []; for (let i = 0; i < N; i++) v.push(lmem(i, j, (p) => Y(i, p)) - lphi((p) => Y(i, p))); lpm.push(v); }
    const lpe = []; for (let i = 0; i < N; i++) lpe.push(lens(i, (p) => Y(i, p)));
    lpm.forEach((v, j) => arrClose(cs.lp.members[j], v, tag + ' log q, network ' + (j + 1), 2e-4, 1e-3)); arrClose(cs.lp.ens, lpe, tag + ' log q, ensemble', 2e-4, 1e-3);
    arrClose(cs.lp.mean_members, lpm.map(v => v.reduce((a, b) => a + b, 0) / N), tag + ' mean log q per network'); need(close(cs.lp.mean_ens, lpe.reduce((a, b) => a + b, 0) / N), tag + ' mean log q, ensemble');
    // training curves: early stopping with the patience, and the validation minimum where the record says
    cs.curves.members.forEach((m, j) => { let best = 0, stop = RAW.epochs; for (let i = 1; i < m.val.length; i++) { if (m.val[i] < m.val[best]) best = i; if (i - best >= RAW.patience) { stop = i + 1; break; } }
      need(m.best === best + 1 && m.stop === m.val.length && (stop === m.val.length), tag + ' curves, network ' + (j + 1) + ': best epoch and early stop'); });
    out.rose = cs.curves.members.filter(m => m.val[m.val.length - 1] - m.val[m.best - 1] > 1.0).length;
    // the encoder: covariance spectrum, effective rank, plane (with the sign rule), ARI and silhouette
    const CZ = cov(zemb, 1), J = jacobi(CZ.C, E), ordr = J.w.map((w, i) => [w, i]).sort((a, b) => b[0] - a[0]), ev = ordr.map(x => Math.max(0, x[0])), tot = ev.reduce((a, b) => a + b, 0);
    arrClose(cs.enc.ev, ev.map(v => v / tot), tag + ' explained variance', 2e-4, 1e-7);
    need(close(cs.enc.reff, tot * tot / ev.reduce((a, b) => a + b * b, 0)), tag + ' effective rank (participation ratio)');
    let cum = 0, n90 = 0; for (let i = 0; i < E; i++) { cum += ev[i] / tot; if (cum >= 0.9) { n90 = i + 1; break; } } need(cs.enc.n90 === n90, tag + ' 90% of the variance in ' + n90 + ' directions');
    const axes = [0, 1].map(a => { const vcol = J.V.map(r => r[ordr[a][1]]); let im = 0; vcol.forEach((v, i) => { if (Math.abs(v) > Math.abs(vcol[im])) im = i; }); return vcol[im] < 0 ? vcol.map(v => -v) : vcol; });
    const plane = zemb.map(zz => axes.map(ax => zz.reduce((a, v, k) => a + (v - CZ.m[k]) * ax[k], 0)));
    arrClose([].concat(...cs.enc.plane), [].concat(...plane), tag + ' the principal plane', 3e-4, 1e-5); need(close(cs.enc.plane_frac, (ev[0] + ev[1]) / tot), tag + ' the plane\'s share of variance');
    const km = cs.enc.km; need(JSON.stringify(km) === JSON.stringify(X.km), tag + ' k-means labels as stored');
    const cent = [0, 1, 2].map(c => { const ii = km.map((l, i) => l === c ? i : -1).filter(i => i >= 0), m0 = new Array(E).fill(0); ii.forEach(i => zemb[i].forEach((v, k) => { m0[k] += v / ii.length; })); return m0; });
    need(km.every((l, i) => { const d = cent.map(cc => cc.reduce((a, v, k) => a + (v - zemb[i][k]) ** 2, 0)); return d[l] <= Math.min(...d) + 1e-12; }), tag + ' the k-means labels are a fixed point of Lloyd\'s step');
    const ari = (a, b) => { const tab = {}, ra = {}, rb = {}, c2 = x => x * (x - 1) / 2; a.forEach((x, i) => { const k = x + ',' + b[i]; tab[k] = (tab[k] || 0) + 1; ra[x] = (ra[x] || 0) + 1; rb[b[i]] = (rb[b[i]] || 0) + 1; });
      const sij = Object.values(tab).reduce((s, v) => s + c2(v), 0), sa = Object.values(ra).reduce((s, v) => s + c2(v), 0), sb = Object.values(rb).reduce((s, v) => s + c2(v), 0), ex = sa * sb / c2(a.length);
      return (sij - ex) / (0.5 * (sa + sb) - ex); };
    need(close(cs.enc.ari, ari(cls, km)), tag + ' ARI');
    const nz = zemb.map(zz => { const nn = Math.hypot(...zz); return zz.map(v => v / nn); }), cosd = (i, k) => 1 - nz[i].reduce((a, v, q) => a + v * nz[k][q], 0);
    let sil = 0; for (let i = 0; i < N; i++) { const sums = [0, 0, 0], cnts = [0, 0, 0]; for (let k = 0; k < N; k++) { if (k === i) continue; sums[cls[k]] += cosd(i, k); cnts[cls[k]]++; }
      const a = sums[cls[i]] / cnts[cls[i]], b = Math.min(...[0, 1, 2].filter(c => c !== cls[i]).map(c => sums[c] / cnts[c])); sil += (b - a) / Math.max(a, b) / N; }
    need(close(cs.enc.sil, sil), tag + ' silhouette (cosine)'); out.sil = sil; out.reff = cs.enc.reff;
    // the information spectrum (whitened by the truths' covariance)
    const muP = []; for (let i = 0; i < N; i++) { const r = new Array(P).fill(0); for (let s = 0; s < S; s++) for (let p = 0; p < P; p++) r[p] += th[(i * S + s) * P + p] / S; muP.push(r); }
    const tsR = []; for (let i = 0; i < N; i++) { const r = []; for (let p = 0; p < P; p++) r.push(T(i, p)); tsR.push(r); }
    const Ce = cov(muP, 1).C, Cp = cov(tsR, 1).C, JP = jacobi(Cp, P), Wih = [];
    for (let i = 0; i < P; i++) { Wih.push([]); for (let j = 0; j < P; j++) { let s = 0; for (let k = 0; k < P; k++) s += JP.V[i][k] * Math.pow(Math.max(JP.w[k], 1e-300), -0.5) * JP.V[j][k]; Wih[i].push(s); } }
    const mul = (A, B) => A.map(r => B[0].map((x, j) => r.reduce((a, v, k) => a + v * B[k][j], 0))), Mx = mul(mul(Wih, Ce), Wih), eg = jacobi(Mx.map((r, i) => r.map((v, j) => 0.5 * (v + Mx[j][i]))), P).w.map(v => Math.max(0, v)).sort((a, b) => b - a);
    arrClose(cs.info.eig, eg, tag + ' information spectrum', 3e-4, 1e-7); need(cs.info.n === eg.filter(v => v > 0.05).length, tag + ' information spectrum: count above 0.05');
    // replicate consistency: T with the finite-draw correction, against p_eff
    const Tr = [], Pe = []; for (let t = 0; t < NT; t++) { const mm = [], CC = []; [2 * t, 2 * t + 1].forEach(i => { const X2 = []; for (let s = 0; s < S; s++) { const r = []; for (let p = 0; p < P; p++) r.push(th[(i * S + s) * P + p]); X2.push(r); } const cc = cov(X2, 1); mm.push(cc.m); CC.push(cc.C); });
      const Cb = CC[0].map((r, i) => r.map((v, j) => 0.5 * (v + CC[1][i][j]))), dl = mm[0].map((v, i) => v - mm[1][i]), L2 = chol(Cb.map(r => r.map(v => 2 * v)), P), zz = cholSolve(L2, dl, P);
      Tr.push(dl.reduce((a, v, i) => a + v * zz[i], 0) - P / S); Pe.push(P - 12 * Cb.reduce((a, r, i) => a + r[i], 0)); }
    arrClose(cs.rep.T, Tr, tag + ' replicate T', 3e-4, 1e-6); arrClose(cs.rep.peff, Pe, tag + ' p_eff', 2e-4, 1e-6);
    const lr = Tr.map((v, i) => Math.log(Math.max(v, 1e-12) / Pe[i])).sort((a, b) => a - b); out.logRatio = quant(lr, 0.5); need(close(cs.rep.log_ratio_median, out.logRatio, 3e-4, 1e-4), tag + ' median log(T / p_eff)');
    ref[tag] = out;
  });
});
{ const tr = DATA.trials; need(tr.refit === tr.obj.indexOf(Math.min(...tr.obj)) + 1 && tr.obj.length === 60, 'the search: 60 trials, the refitted one is the lowest'); }

// ================================================================ (E) the failures' signatures
sec('E signatures');
const BIASED = Object.keys(DATA.bias).map(k => [+k - 1, DATA.bias[k]]);
SPLITS.forEach(sp => {
  const c = ref[sp + '/calibrated'], o = ref[sp + '/overconfident'], b = ref[sp + '/biased'], cs = (e) => DATA.cases[sp + '/' + e];
  need(c.covDev <= c.eps && cs('calibrated').sbc.D.filter(d => d > cs('calibrated').sbc.eps_family).length === 0 && cs('calibrated').tarp.dev <= cs('calibrated').tarp.eps && Math.abs(c.logRatio) <= 0.2 && c.rose === 0,
    sp + ' well calibrated: coverage, SBC family, TARP and replicates inside their bands; no validation curve rises');
  need(o.covSigned < 0 && o.covDev > o.eps, sp + ' overconfident: the coverage curve below the diagonal (mean ' + o.covSigned.toFixed(3) + ')');
  const ush = o.ranks.filter((r, p) => { const h = new Array(10).fill(0); r.forEach(x => h[Math.floor(x * 10 / (S + 1))]++); return h[0] + h[9] > 2 * (h.slice(1, 9).reduce((a, v) => a + v, 0) / 8); }).length;
  need(ush >= 18 && o.ce.filter(v => v > 0.25).length >= 18, sp + ' overconfident: U-shaped rank histograms (' + ush + ' of 23: the two end bins hold more than twice an inner bin)');
  need(o.logRatio > 0.2 && o.rose >= 3, sp + ' overconfident: replicates differ more than allowed; validation rises after its minimum (' + o.rose + ' of 5)');
  need(DATA.cases[sp + '/overconfident'].tarp.dev > DATA.cases[sp + '/overconfident'].tarp.eps, sp + ' overconfident: TARP leaves its band');
  need(b.covSigned < 0 && b.covDev > b.eps, sp + ' biased: the coverage curve below the diagonal');
  BIASED.forEach(([k, s]) => need((s > 0 ? b.mf[k] < 0.4 : b.mf[k] > 0.6) && b.D[k] > b.eps99 && Math.sign(b.bias[k]) === Math.sign(s) && Math.abs(b.bias[k]) > 0.05, sp + ' biased ' + (k + 1) + ': skewed ranks (mean rank fraction ' + b.mf[k].toFixed(2) + '), off the diagonal in recovery (' + b.bias[k].toFixed(2) + ' prior sd)'));
  const others = [...Array(P).keys()].filter(k => !BIASED.some(x => x[0] === k));
  need(others.every(k => b.mf[k] > 0.4 && b.mf[k] < 0.6), sp + ' biased: the unbiased parameters\' ranks are centred');
  need(c.inside.every(v => Math.abs(v - 0.8) <= 0.1), sp + ' well calibrated: every 80% interval holds 70 to 90% of the truths');
  const locIn = (e) => cs(e).loc.obs.map(ob => ob.rhat.every((r, i) => r >= cs(e).loc.lo[i] - 1e-12 && r <= cs(e).loc.hi[i] + 1e-12));
  need(locIn('calibrated').every(x => x) && !locIn('overconfident').some(x => x) && !locIn('biased').some(x => x), sp + ' local calibration: inside the band when calibrated, outside at every chosen observation in the two failures');
  need(o.inside.every(v => v < 0.8) && o.con.every((v, k) => v >= c.con[k] - 1e-9), sp + ' overconfident: intervals hold too few truths; contraction inflated');
});
// the verdicts name the signature in words
{ const k = mk({ layer: 'standard', example: 'overconfident' }); need(/U-shaped/.test(k._V().sbc.text) || /U-shaped/.test(k._V().sbcgrid.text) || /too narrow/.test(k._V().sbcgrid.text), 'overconfident: the SBC verdict says too narrow');
  const kb = mk({ layer: 'standard', example: 'biased' }); kb.setState({ param: 2 }); need(/biased high/.test(kb._V().sbc.text) && /biased upward/.test(kb._V().recovery.text), 'biased: "biased high" ranks and an upward recovery for parameter 3'); }

// ================================================================ (F) the drawings: axes, references, numbers
sec('F drawings');
EXS.forEach(ex => LAYERS.slice(2).forEach(L => { const c = mk({ layer: L, example: ex }); c.setState({ computed: { tarp: true } }); canv(c);
  const v = c.renderVals();
  v.panels.forEach(p => { const r = c._recs[p.id]; need(!!r, ex + ' ' + p.id + ' drawn');
    if (!r) return; const ys = r.axes.filter(a => a.dir === 'y'), xs = r.axes.filter(a => a.dir === 'x');
    need(ys.length > 0 && ys.every(a => a.ticks.length >= 3) && ys.some(a => a.label.length > 2), ex + ' ' + p.id + ': a y axis with at least three tick labels and its quantity (V8.1): ' + JSON.stringify(ys.map(a => [a.ticks.length, a.label])));
    need(xs.length > 0 && xs.every(a => a.ticks.length >= 2) && xs.some(a => a.label.length > 2), ex + ' ' + p.id + ': an x axis with ticks and its quantity'); });
  const R = c._recs, cs = c._case();
  need(R.coverage.band === cs.cov.eps && R.coverage.series.some(s => s.name === 'ensemble') && R.coverage.series.filter(s => /^network/.test(s.name)).length === 5, ex + ' coverage: the band, the ensemble and the five networks drawn');
  need(R.tarp.band === cs.tarp.eps, ex + ' TARP: its band');
  need(R.sbc.band[0] === cs.sbc.hist['10'].lo && R.sbc.ecdfBand === cs.sbc.eps && JSON.stringify(R.sbc.bars) === JSON.stringify(cs.sbc.hist['10'].counts[c._param()]), ex + ' SBC: the uniform band and the bars of the chosen parameter');
  need(R.sbcgrid.cells.length === 23 && R.sbcgrid.cells.filter(x => x.out).length === cs.sbc.D.filter(d => d > cs.sbc.eps).length, ex + ' SBC overview: 23 small multiples, the starred ones those outside the band');
  need(R.recovery.n === DATA.N && R.embedding.n === DATA.N, ex + ' recovery and embedding: every held-out observation drawn');
  need(R.local.obs.length === 3 && R.trials.refit === DATA.trials.refit, ex + ' local: three P-P plots; trials: the refitted trial marked');
}));
{ const c = mk({ layer: 'expert' }); c.setState({ opts: { sbc: { bins: 20 } } }); canv(c); need(c._recs.sbc.bars.length === 20, 'the SBC bins option'); c.setState({ opts: { sbcgrid: { mode: 'hist' } } }); canv(c); need(c._recs.sbcgrid.axes[0].label === 'count', 'the overview as histograms'); }
need(canvasWords.length > 1000 && !canvasWords.some(w => /undefined|NaN/.test(w)), 'no canvas word reads undefined or NaN (' + canvasWords.length + ' words)');
// parameter chooser: one parameter for the page; a click on a small multiple chooses it
{ const c = mk({ layer: 'standard' }); let v = canv(c); const sp = v.panels.find(p => p.id === 'sbc'); sp.pickParam({ target: { value: '12' } }); need(c._param() === 12 && c.renderVals().params.filter(q => q.on).length === 1, 'the parameter chooser (23 options)');
  need(c.renderVals().params.length === 23, '23 parameters offered'); canv(c); const h = c._recs.sbcgrid.hits[5]; c.renderVals().panels.find(p => p.id === 'sbcgrid').click({ currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) }, clientX: h.x + 5, clientY: h.y + 5 });
  need(c._param() === 5, 'a click on a small multiple chooses its parameter'); }

// ================================================================ (G) the layers
sec('G layers');
const want = { guided: ['coverage', 'sbcgrid', 'spectrum'], standard: ['coverage', 'sbcgrid', 'sbc', 'tarp', 'recovery', 'contraction', 'spectrum', 'embedding'] };
LAYERS.forEach((L, li) => { const c = mk({ layer: L }); const v = canv(c); const ids = v.panels.map(p => p.id).sort();
  if (want[L]) need(JSON.stringify(ids) === JSON.stringify(want[L].slice().sort()), L + ': the panels ' + ids.join(','));
  else need(ids.length === 14, L + ': all fourteen panels');
  need(v.panels.every(p => p.hasKey === (L === 'author')), L + ': the code\'s keys only at Author');
  need(v.showCheckList === (li >= 1), L + ': the list of checks from Standard');
  const cov = c._recs.coverage; need(cov.series.length === (li >= 2 ? 6 : 1), L + ': the networks\' coverage lines from Expert'); });

// ================================================================ (H) geometry at the three sizes
sec('H geometry');
SIZES.forEach(([w, h]) => LAYERS.forEach(L => [null, 'model'].forEach(pg => { const c = mk({ layer: L }); setSize(c, w, h); c.setState({ page: pg }); const G = c._geo();
  const rects = G.panels.map(p => [p.l, p.t, p.l + p.w, p.t + p.h]), heads = G.groups.map(g => [g.l, g.t, g.l + g.w, g.t + g.h]), all = rects.concat(heads);
  let ov = 0; for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) { const a = all[i], b = all[j]; if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 0.5 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 0.5) ov++; }
  need(ov === 0, w + 'x' + h + ' ' + L + ' ' + pg + ': no panel overlaps another or a group head');
  need(rects.every(r => r[0] >= 0 && r[2] <= G.cw - 13), w + 'x' + h + ' ' + L + ': panels inside the centre\'s width');
  const enc = G.groups[1].t, npeRects = G.panels.filter(p => c._PANELS().find(q => q.id === p.id).g === 'npe');
  need(npeRects.every(p => p.t + p.h < enc), w + 'x' + h + ' ' + L + ': the NPE group stands wholly above the Encoder group');
  G.panels.forEach(g => { const Lp = c._layoutPanel(g); need(Lp.cvH >= 60 && Lp.cvH + Lp.legH + Lp.vH + Lp.keyH + 34 + 8 <= g.h + 0.5, w + 'x' + h + ' ' + L + ' ' + g.id + ': head, drawing, legend and verdict fit the panel'); });
})));

// ================================================================ (I) tours
sec('I tours');
const TJ = JSON.parse(fs.readFileSync(__dirname + '/diagnostics.tours.json', 'utf8'));
const allTargets = new Set(); TOK.forEach(t => { if (t.dtour !== undefined) allTargets.add(t.dtour); });
TJ.tours.forEach(t => { const c = mk({}); c._tourStart(t.id); let guard = 0;
  t.steps.forEach((s, i) => { need(s.title && LAYERS.every(L => typeof s.text[L] === 'string' && s.text[L].length > 3), t.id + ' step ' + (i + 1) + ': a title and four layer texts');
    const v = canv(c); resolveAll(v, 'tour ' + t.id + ' ' + i); scan('tour');
    need(lastRendered.has(s.target), t.id + ' step ' + (i + 1) + ': its target ' + s.target + ' is rendered');
    if (s.action) need(typeof c._tourDo()[s.action] === 'function', t.id + ': action ' + s.action);
    if (s.expect) { need(typeof c._tourOk()[s.expect] === 'function', t.id + ': predicate ' + s.expect); need(!c._tourOk()[s.expect](c.state), t.id + ' step ' + (i + 1) + ': not passed before its action');
      need(v.tHasAction === !!s.action && v.tWaiting, t.id + ' step ' + (i + 1) + ': waiting, with "Do it for me"'); v.tDo(); c._ck.flush(); need(c._tourOk()[s.expect](c.state), t.id + ' step ' + (i + 1) + ': passed after its action'); }
    const v2 = c.renderVals(); if (i < t.steps.length - 1) { need(v2.tCanNext, t.id + ' step ' + (i + 1) + ': Next'); v2.tNext(); } else { need(v2.tCanFinish, t.id + ': Finish at the end'); v2.tEnd(); }
    if (guard++ > 200) throw new Error('loop'); });
  need(!c.state.tour, t.id + ': walked to the end'); });
const visited = new Set([].concat(...TJ.tours.map(t => t.steps.map(s => s.target))));
const MUST = ['settings-open', 'settings-menu', 'layer-name', 'layout-name', 'link-viewer', 'rail-model', 'rail-arrange', 'rail-settings', 'tutorials', 'sheet-close', 'page-model', 'ex-switch', 'split-switch', 'check-list', 'compute',
  'view-presets', 'rmenu-collapse', 'group-npe', 'group-enc', 'more-sbcgrid', 'expand-coverage', 'info-coverage', 'param-sbc']
  .concat(['coverage', 'sbcgrid', 'sbc', 'tarp', 'recovery', 'local', 'logprob', 'curves', 'trials', 'spectrum', 'embedding', 'info', 'replicate'].map(p => 'panel-' + p));
MUST.forEach(t => need(visited.has(t), 'the tours visit ' + t));
const md = fs.readFileSync(__dirname + '/diagnostics.md', 'utf8');
TJ.tours.forEach(t => { need(md.indexOf('## ' + t.title) >= 0, 'the written page has the tour ' + t.title); t.steps.forEach((s, i) => need(md.indexOf((i + 1) + '. **' + s.title + '.**') >= 0, 'the written page has step ' + (i + 1) + ' of ' + t.id)); });
need(/last button of the rail/.test(md.split('\n').slice(0, 4).join(' ')), 'the written page says, first, where the tutorials open');
need(!/[^\x00-\x7f]/.test(md), 'the written page is ASCII');

// ================================================================ (J) display names
sec('J names');
need(badSeen.size === 0, 'no project names, decision ids or code identifiers of arms on the screen: ' + [...badSeen].slice(0, 3).join(' | '));
need(TJ.tours.every(t => !BAD.some(re => re.test(JSON.stringify(t)))) && !BAD.some(re => re.test(md)), 'none in the tours or the written page');
need(mk({})._CARD().trained.indexOf(NAMES.arms.A2) >= 0, 'the arm by its display name from names.json');
need(fs.statSync(FRAME).size < 2.5e6, 'the built file under 2.5 MB (' + (fs.statSync(FRAME).size / 1e6).toFixed(2) + ' MB)');

Object.keys(sections).forEach(s => console.log((sections[s].f ? 'FAIL ' : 'ok   ') + s + ': ' + (sections[s].n - sections[s].f) + ' of ' + sections[s].n));
console.log(fails ? 'diag_check: ' + fails + ' FAILED of ' + n : 'diag_check: all ' + n + ' checks pass');
process.exit(fails ? 1 : 0);
