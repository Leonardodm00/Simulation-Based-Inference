// node emb_check.js [frame] : the Embeddings layout's check (contract V10, with V1, V5.4, V8.1 and the rules they keep).
// The harness is the Processing check's (frames/processing/proc_check.js): a stand-in for the canvas runtime's DCLogic,
// the markup evaluated as the runtime would, a stub canvas. Sections:
//  (A) the markup's form; (B) every hole in every state; (C) the settings menu (V1); (D) the numbers: every number the
//  frame draws recomputed here, independently, from the raw arrays (emb_raw.json) with the estimators the note and the
//  pipeline name; (E) the verdicts follow from the recomputed numbers; (F) availability, the encoder line, the
//  "illustrative data" label once; (G) the selection: navigator and rectangle, in step; the navigator's gestures and
//  keys; (H) arrangements and the wide rule; (I) axes on every drawing; identity never by colour alone; (J) the tours
//  and the written page; (K) display names; the shared ids; every "i" shows its text (C14).
// Usage: node --max-old-space-size=3000 emb_check.js [frame]
const fs = require('fs');
const OUTD = '/home/claude/work/frames_d232/emb';
const FRAME = process.argv[2] || OUTD + '/Embeddings.dc.html';
const html = fs.readFileSync(FRAME, 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require(__dirname + '/../shared/explain_ids.json');
const ALLIDS = [].concat(...Object.values(IDS.groups));
const RAW = JSON.parse(fs.readFileSync(OUTD + '/emb_raw.json', 'utf8'));
const TOURS = require(__dirname + '/embeddings.tours.json');
let fails = 0, n = 0; const failSeen = {};
function need(c, m) { n++; if (!c) { fails++; const k = String(m).slice(0, 60); failSeen[k] = (failSeen[k] || 0) + 1; if (failSeen[k] <= 3 && fails <= 120) console.log('FAIL', m); } }
global.window = global; global.innerWidth = 1440; global.innerHeight = 900; global.devicePixelRatio = 1;
global.document = { hidden: false, addEventListener() {}, removeEventListener() {} };
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); if (this.componentDidUpdate && !this._noDU) this.componentDidUpdate(); } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
// ---------------------------------------------------------------- (A) the markup's form
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
need(markup.indexOf('href="Main.dc.html"') >= 0, 'A: the Viewer link to Main.dc.html');
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'A: the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'A: no script loaded besides the runtime');
need(!/backdrop-filter/.test(html), 'A: the minimal look (no glass)');
need(/family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains\+Mono/.test(html), 'A: G1 the fonts link');
['emb_logic.js', 'emb_draw.js', 'gen_emb.py', 'emb_data.py', 'make_tours.py', 'emb_check.js', 'embeddings.tours.json', 'embeddings.md', 'README.md'].forEach(f => {
  const p = __dirname + '/' + f; if (!fs.existsSync(p)) { need(false, 'A: missing source ' + f); return; } const b = fs.readFileSync(p); need(b.every(x => x < 128), 'A: ASCII only: ' + f); need(b.indexOf(13) < 0, 'A: LF only: ' + f); });
// ---------------------------------------------------------------- the markup evaluated as the runtime would
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], at: m.index } : { close: !!m[2], tag: m[3], attrs: m[4] }); return out; }
const TOK = tokens(markup);
function isAttr(at) { const before = markup.slice(Math.max(0, at - 300), at), lt = before.lastIndexOf('<'), gt = before.lastIndexOf('>'); return lt > gt; }
TOK.forEach(t => { if (t.hole) t.attr = isAttr(t.at); });
const BAD = [/Giulia|LindDUP/i, /\bD-\d{2,3}\b/, /S-A\d/];
const badSeen = new Set();
function scanText(s, where) { if (typeof s !== 'string') return; BAD.forEach(re => { if (re.test(s)) badSeen.add(where + ': ' + s.slice(0, 90)); }); }
let lastRendered = new Set(), lastTexts = [];
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [];
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]]; for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (!t.tag) continue; if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) { for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.dtour !== undefined) { rendered.add(t.dtour.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (m0, h) => { const v = look(h, sc); if (v === undefined) unresolved.add(h); return String(v); })); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); if (typeof v !== 'function') { scanText(String(v), 'hole ' + t.hole); if (!t.attr) texts.push({ h: t.hole, v: String(v) }); } continue; }
      if (t.close) continue; const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach(it => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2])); }); }
      i = end; } }
  run(0, TOK.length, [{}]); lastRendered = rendered; lastTexts = texts;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
  return { rendered, texts };
}
// ---------------------------------------------------------------- the stub canvas (it records the drawing's words)
function stubCanvas(log) { const ctx = new Proxy({}, { get(t, k) { if (k in t) return t[k];
      if (k === 'measureText') return s => ({ width: 6.5 * String(s).length });
      return (...a) => { if (log && k === 'fillText') log.push(String(a[0])); }; }, set(t, k, v) { t[k] = v; return true; } });
  return { width: 0, height: 0, style: {}, getContext: () => ctx, getAttribute: () => '100', parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 640, height: 420 }) }, addEventListener() {}, removeEventListener() {}, getBoundingClientRect: () => ({ left: 0, top: 0, width: 640, height: 420 }) }; }
function mk(props) { const c = new Component(props || {}); c.componentDidMount(); return c; }
function attach(c) { const v = c.renderVals(); const words = {}; v.panels.forEach(p => { words[p.id] = []; p.setCanvas(stubCanvas(words[p.id])); }); if (v.panels.some(p => p.isPath)) { words.nav = []; v.navRef(stubCanvas(words.nav)); } c._sizeAll(); return words; }
// ---------------------------------------------------------------- (B) every hole in every state
const LAYERS = ['guided', 'standard', 'expert', 'author'], EXS = ['well', 'bulk', 'support', 'collapsed'];
let states = 0;
LAYERS.forEach(L => EXS.forEach(ex => ['pca', 'contrast', 'tsne'].forEach(pj => [0, 1].forEach(rec => [false, true].forEach(exOn => {
  const c = mk({ layer: L, example: ex, projection: pj, recording: rec ? 'culture_02' : 'culture_01', explanations: exOn }); attach(c);
  resolveAll(c.renderVals(), 'B ' + [L, ex, pj, rec, exOn].join('/')); states++;
  if (ex === 'bulk' && rec === 0) {
    [null, 'settings', 'arrange', 'tours'].forEach(pg => { c.setState({ page: pg }); resolveAll(c.renderVals(), 'B page ' + pg + ' ' + L); states++; });
    c.setState({ page: null });
    c._panelIds().forEach(p => { c.setState({ zoom: p, more: null, info: null }); attach(c); resolveAll(c.renderVals(), 'B zoom ' + p + ' ' + L); c.setState({ info: p }); resolveAll(c.renderVals(), 'B info ' + p); states += 2;
      if (c._PANELS()[p].opts) { c.setState({ more: p }); resolveAll(c.renderVals(), 'B more ' + p); states++; } });
    c.setState({ zoom: null, more: null, info: null });
    c._presetNames().forEach(k => { c._pickPreset(k); attach(c); resolveAll(c.renderVals(), 'B preset ' + k + ' ' + L); states++; });
    { const L = c._drawLib(); let seed2 = 3, bad = 0; const r2 = () => { seed2 = (seed2 * 16807) % 2147483647; return seed2 / 2147483647; };
    for (let t = 0; t < 2000; t++) { const lo = (r2() - 0.5) * Math.pow(10, Math.floor(r2() * 6) - 2), hi = lo + Math.pow(10, Math.floor(r2() * 6) - 3) * (0.1 + r2() * 9.9), T = L.ticks(lo, hi, 1 + Math.floor(r2() * 5)); if (T.length < 3 || T.some(v => v < lo - 1e-9 * Math.abs(hi - lo) || v > hi + 1e-6 * Math.abs(hi - lo))) bad++; }
    need(bad === 0, 'I: V8.1 every axis has at least three ticks inside its range (2000 random ranges): ' + bad + ' failed'); }
  ['time', 'culture', 'cond', 'flag'].forEach(cb => { c.setState({ colorBy: cb, other: cb !== 'cond' }); resolveAll(c.renderVals(), 'B colour ' + cb); states++; });
    c.setState({ rm: { open: false } }); resolveAll(c.renderVals(), 'B menu strip'); c.setState({ rm: { open: true, map: false, view: false } }); resolveAll(c.renderVals(), 'B cards folded');
    c.setState({ rm: null, setOn: true, recMenu: true, wView: 'z', ov: { path: true, nbrs: true } }); resolveAll(c.renderVals(), 'B menus open'); states += 3;
  } })))));
// ---------------------------------------------------------------- (C) the settings menu (V1)
{ const c = mk({}); let v = c.renderVals();
  need(/id="settings-open"/.test(markup) && /id="settings-menu"/.test(markup) && /id="settings-explain"/.test(markup) && /id="settings-motion"/.test(markup), 'C: the menu ids');
  need(markup.indexOf('data-tour="layer-name"') < markup.indexOf('id="settings-open"'), 'C: the layer\'s name beside the gear');
  need(!/Explanations<\/button>|Pause motion/.test(markup.slice(markup.indexOf('<header'), markup.indexOf('</header>'))), 'C: the top bar holds only the gear');
  v.toggleSet(); v = c.renderVals(); need(v.setOn, 'C: the gear opens the menu');
  resolveAll(v, 'C open'); ['settings-layer-guided', 'settings-layer-standard', 'settings-layer-expert', 'settings-layer-author', 'settings-explain', 'settings-motion', 'settings-palette-rose', 'settings-palette-olive', 'settings-palette-forest', 'settings-palette-teal'].forEach(id => need(lastRendered.has(id), 'C: item ' + id));
  const order = ['settings-layer-guided', 'settings-explain', 'settings-motion', 'settings-palette-rose'].map(id => markup.indexOf(id.indexOf('layer') > 0 ? '{{ sl.id }}' : id.indexOf('palette') > 0 ? '{{ sp.id }}' : id)); need(order[0] < order[1] && order[1] < order[2] && order[2] < order[3], 'C: Layer, Explanations, Motion, Palette in this order');
  v.onKey({ key: 'Escape' }); v = c.renderVals(); need(!v.setOn && c._focusReq === null || !v.setOn, 'C: Escape closes');
  v.toggleSet(); v = c.renderVals(); v.closeSet(); v = c.renderVals(); need(!v.setOn, 'C: a click outside closes');
  v.toggleSet(); v = c.renderVals(); v.toggleSet(); v = c.renderVals(); need(!v.setOn, 'C: the gear closes');
  v.setLayers[2].pick(); need(c._layer() === 'expert', 'C: a layer is chosen'); v = c.renderVals(); need(v.layerName === 'Expert', 'C: the layer\'s name in the bar');
  v.setExplain(); need(c._explainOn(), 'C: explanations on'); v = c.renderVals(); v.setMotion(); need(c._paused() && /wb-still/.test(c.renderVals().rootCls), 'C: motion off stills the page');
  v.setPals.filter(q => q.id === 'settings-palette-olive')[0].pick(); need(c._pal() === 'olive', 'C: a palette is chosen');
  need(v.setLayers.every(q => q.hint && q.hint.length > 10), 'C: each layer says what it adds'); }
// ---------------------------------------------------------------- (D) the numbers, recomputed from the raw arrays
const DATA = mk({})._D(), M = DATA.meta;
function close(a, b, rel, abs) { if (a === null || b === null) return a === b; return Math.abs(a - b) <= Math.max(abs || 0, (rel || 2e-3) * Math.max(Math.abs(a), Math.abs(b))); }
function sq(a, b) { let s = 0; for (let i = 0; i < a.length; i++) { const d = a[i] - b[i]; s += d * d; } return s; }
function norm(a) { return Math.sqrt(a.reduce((s, x) => s + x * x, 0)); }
function jacobi(A) { const n = A.length, a = A.map(r => r.slice()), V = a.map((r, i) => r.map((x, j) => i === j ? 1 : 0));
  for (let sweep = 0; sweep < 60; sweep++) { let off = 0; for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) off += a[p][q] * a[p][q]; if (off < 1e-22) break;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) { if (Math.abs(a[p][q]) < 1e-300) continue; const th = (a[q][q] - a[p][p]) / (2 * a[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
      for (let k = 0; k < n; k++) { const akp = a[k][p], akq = a[k][q]; a[k][p] = c * akp - s * akq; a[k][q] = s * akp + c * akq; }
      for (let k = 0; k < n; k++) { const apk = a[p][k], aqk = a[q][k]; a[p][k] = c * apk - s * aqk; a[q][k] = s * apk + c * aqk; }
      for (let k = 0; k < n; k++) { const vkp = V[k][p], vkq = V[k][q]; V[k][p] = c * vkp - s * vkq; V[k][q] = s * vkp + c * vkq; } } }
  const ev = a.map((r, i) => r[i]), idx = ev.map((x, i) => i).sort((i, j) => ev[j] - ev[i]); return { ev: idx.map(i => ev[i]), vec: idx.map(i => V.map(r => r[i])) }; }
function signFix(v) { let k = 0; v.forEach((x, i) => { if (Math.abs(x) > Math.abs(v[k])) k = i; }); return v[k] >= 0 ? v : v.map(x => -x); }
function meanRows(X) { const m = new Array(X[0].length).fill(0); X.forEach(r => r.forEach((x, i) => m[i] += x)); return m.map(x => x / X.length); }
function gram(C) { const E = C[0].length, G = []; for (let i = 0; i < E; i++) { G.push(new Array(E).fill(0)); } C.forEach(r => { for (let i = 0; i < E; i++) { const ri = r[i]; for (let j = i; j < E; j++) G[i][j] += ri * r[j]; } }); for (let i = 0; i < E; i++) for (let j = 0; j < i; j++) G[i][j] = G[j][i]; return G; }
function dot(a, b) { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s; }
function quantile(arr, q) { const a = arr.slice().sort((x, y) => x - y), h = (a.length - 1) * q, lo = Math.floor(h); return a[lo] + (h - lo) * ((a[Math.min(a.length - 1, lo + 1)]) - a[lo]); }
function median(a) { return quantile(a, 0.5); }
function binomPpf(q, n, p) { let c = 0, pk = Math.pow(1 - p, n); for (let k = 0; k <= n; k++) { c += pk; if (c >= q - 1e-12) return k; pk = pk * (n - k) / (k + 1) * p / (1 - p); } return n; }
function ksum(a, b, bw) { const d = sq(a, b); let s = 0; bw.forEach(w => { s += Math.exp(-d / (2 * w * w)); }); return s; }
function kmean(z, S, bw) { let s = 0; S.forEach(r => { s += ksum(z, r, bw); }); return s / S.length; }
function kde(Y, pts) { const n = Y.length, mx = Y.reduce((s, r) => s + r[0], 0) / n, my = Y.reduce((s, r) => s + r[1], 0) / n; let cxx = 0, cyy = 0, cxy = 0;
  Y.forEach(r => { cxx += (r[0] - mx) ** 2; cyy += (r[1] - my) ** 2; cxy += (r[0] - mx) * (r[1] - my); }); const f2 = Math.pow(n, -1 / 3); cxx *= f2 / (n - 1); cyy *= f2 / (n - 1); cxy *= f2 / (n - 1);
  const det = cxx * cyy - cxy * cxy, ixx = cyy / det, iyy = cxx / det, ixy = -cxy / det, nrm = 1 / (n * 2 * Math.PI * Math.sqrt(det));
  return pts.map(p => { let s = 0; Y.forEach(r => { const dx = p[0] - r[0], dy = p[1] - r[1]; s += Math.exp(-0.5 * (ixx * dx * dx + 2 * ixy * dx * dy + iyy * dy * dy)); }); return s * nrm; }); }
function grid(ext, n) { const out = []; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) out.push([ext[0] + (i + 0.5) * (ext[1] - ext[0]) / n, ext[2] + (j + 0.5) * (ext[3] - ext[2]) / n]); return out; }
function trust(Xh, Yl, k) { const n = Xh.length; let t = 0;
  for (let i = 0; i < n; i++) { const dh = Xh.map((r, j) => j === i ? Infinity : sq(Xh[i], r)), ordH = dh.map((d, j) => j).sort((a, b) => dh[a] - dh[b]), rank = new Array(n); ordH.forEach((j, r) => { rank[j] = r + 1; });
    const dl = Yl.map((r, j) => j === i ? Infinity : sq(Yl[i], r)), nnL = dl.map((d, j) => j).sort((a, b) => dl[a] - dl[b]).slice(0, k); nnL.forEach(j => { t += Math.max(0, rank[j] - k); }); }
  return 1 - 2 / (n * k * (2 * n - 3 * k - 1)) * t; }
function effRank(Z) { const m = meanRows(Z), C = Z.map(r => r.map((x, i) => x - m[i])), G = gram(C).map(r => r.map(x => x / (Z.length - 1))), J = jacobi(G), ev = J.ev.map(x => Math.max(0, x)), s = ev.reduce((a, b) => a + b, 0);
  return { r: s * s / ev.reduce((a, b) => a + b * b, 0), ratios: ev.map(x => x / s) }; }
function arrClose(a, b, tag, rel, absScale) { need(a.length === b.length, tag + ': length ' + a.length + ' vs ' + b.length); let worst = 0, wi = -1; const sc = absScale || 1e-3 * Math.max(...b.filter(x => x !== null).map(Math.abs));
  for (let i = 0; i < a.length; i++) { if ((a[i] === null) !== (b[i] === null)) { worst = Infinity; wi = i; break; } if (a[i] === null) continue; const e = Math.abs(a[i] - b[i]) / Math.max(sc, (rel || 2e-3) * Math.abs(b[i])); if (e > worst) { worst = e; wi = i; } }
  need(worst <= 1, tag + ': worst ' + worst.toFixed(2) + ' at ' + wi + ' (' + a[wi] + ' vs ' + b[wi] + ')'); return worst; }
const recs = M.recs, fitIdx = RAW.fit_idx, poolIdx = RAW.pool_idx;
let numbersChecked = 0;
EXS.forEach(ex => { const R = RAW.ex[ex], S = DATA.ex[ex], zs = R.z_sim, zr = R.z_real, ZR = [].concat(...zr), P = zs.concat(ZR), nS = zs.length;
  const mean = meanRows(P), C = P.map(r => r.map((x, i) => x - mean[i])), tot = C.reduce((s, r) => s + dot(r, r), 0), J = jacobi(gram(C));
  const Bp = [signFix(J.vec[0]), signFix(J.vec[1])];
  const delta = meanRows(zs).map((x, i) => x - meanRows(ZR)[i]), a1 = delta.map(x => x / norm(delta)), Cp = C.map(r => { const t = dot(r, a1); return r.map((x, i) => x - t * a1[i]); }), J2 = jacobi(gram(Cp)), Bc = [a1, signFix(J2.vec[0])];
  const planes = { pca: Bp, contrast: Bc };
  // the planes, their var_frac, the coordinates, the extents and the densities
  ['pca', 'contrast', 'tsne'].forEach(pk => { const Y = pk === 'tsne' ? R.tsne : C.map(r => [dot(r, planes[pk][0]), dot(r, planes[pk][1])]), st = S.planes[pk];
    if (pk !== 'tsne') { const vf = Y.reduce((s, y) => s + y[0] * y[0] + y[1] * y[1], 0) / tot; need(close(vf, st.var_frac, 1e-3), 'D ' + ex + ' ' + pk + ' var_frac ' + vf + ' vs ' + st.var_frac); }
    else { const tr = trust(P, R.tsne, M.k_trust); need(close(tr, st.trust, 1e-3), 'D ' + ex + ' trustworthiness ' + tr + ' vs ' + st.trust); }
    arrClose([].concat(...Y.slice(nS)), [].concat(...st.real), 'D ' + ex + ' ' + pk + ' real coordinates', 2e-3); arrClose([].concat(...Y.slice(0, nS)), [].concat(...st.sim), 'D ' + ex + ' ' + pk + ' simulated coordinates', 2e-3);
    const lo0 = Math.min(...Y.map(y => y[0])), hi0 = Math.max(...Y.map(y => y[0])), lo1 = Math.min(...Y.map(y => y[1])), hi1 = Math.max(...Y.map(y => y[1])), ext = [lo0 - 0.06 * (hi0 - lo0), hi0 + 0.06 * (hi0 - lo0), lo1 - 0.06 * (hi1 - lo1), hi1 + 0.06 * (hi1 - lo1)];
    arrClose(ext, st.ext, 'D ' + ex + ' ' + pk + ' extent', 1e-3, 1e-3);
    arrClose(kde(Y.slice(0, nS), grid(ext, M.dens_grid)), st.dens, 'D ' + ex + ' ' + pk + ' density', 3e-3); numbersChecked += 4 + M.dens_grid * M.dens_grid; });
  // the leading four directions
  const pcs = [0, 1, 2, 3].map(i => signFix(J.vec[i])); arrClose(J.ev.slice(0, 4).map(x => x / tot), S.pcs.frac, 'D ' + ex + ' PC fractions', 1e-3);
  arrClose([].concat(...C.slice(0, nS).map(r => pcs.map(v => dot(r, v)))), [].concat(...S.pcs.sim), 'D ' + ex + ' PC scores, simulated', 3e-3);
  arrClose([].concat(...C.slice(nS).map(r => pcs.map(v => dot(r, v)))), [].concat(...S.pcs.real), 'D ' + ex + ' PC scores, real', 3e-3);
  // bandwidths (median pooled distance), the effective rank, the neighbours' reference
  const ds = []; for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) ds.push(Math.sqrt(sq(P[i], P[j]))); const med = median(ds), bw = M.factors.map(f => f * med);
  need(close(med, S.med, 1e-3), 'D ' + ex + ' median distance ' + med + ' vs ' + S.med); const er = effRank(zs); need(close(er.r, S.rank_sim, 1e-3), 'D ' + ex + ' effective rank ' + er.r + ' vs ' + S.rank_sim); arrClose(er.ratios, S.ev_sim, 'D ' + ex + ' spectrum', 2e-3, 1e-6);
  const nnr = median(zs.map((r, i) => Math.sqrt(Math.min(...zs.map((q, j) => j === i ? Infinity : sq(r, q)))))); need(close(nnr, S.nn_ref, 1e-3), 'D ' + ex + ' nearest-simulation reference');
  const fit = fitIdx.map(i => zs[i]), pool = poolIdx.map(i => zs[i]), Sbw = bw.length;
  let kaa = 0; fit.forEach(a => fit.forEach(b => { kaa += ksum(a, b, bw); })); kaa /= fit.length * fit.length;
  const tNull = pool.map(z => kaa + Sbw - 2 * kmean(z, fit, bw));
  recs.forEach((rc, r) => { const st = S.recs[r], zz = zr[r], tag = 'D ' + ex + ' ' + rc.name;
    arrClose(tNull, st.null, tag + ' null', 1e-3);
    const t = zz.map(z => kaa + Sbw - 2 * kmean(z, fit, bw)), p = t.map(v => (tNull.filter(u => u >= v).length + 1) / (tNull.length + 1)), flag = p.map(x => x < M.alpha);
    arrClose(t, st.t, tag + ' window statistics', 1e-3); arrClose(p, st.p, tag + ' window p', 1e-3, 1e-4); need(JSON.stringify(flag) === JSON.stringify(st.flag), tag + ' flags');
    need(close(median(t), st.T, 1e-3) && close(median(p), st.p_group, 1e-3), tag + ' the recording\'s statistic and p'); need(flag.filter(x => x).length === st.k_flag, tag + ' flag count');
    need(binomPpf(1 - M.alpha, rc.n, M.alpha) === st.k_crit, tag + ' the binomial quantile ' + binomPpf(1 - M.alpha, rc.n, M.alpha) + ' vs ' + st.k_crit); need(close(quantile(tNull, 1 - M.alpha), st.crit, 1e-3), tag + ' the 95 % of the null');
    const err = effRank(zz); need(close(err.r, st.rank_real, 1e-3), tag + ' real effective rank'); arrClose(err.ratios, st.ev_real, tag + ' real spectrum', 2e-3, 1e-6);
    // the nearest neighbours (all 32 dimensions)
    zz.forEach((z, j) => { const d = zs.map((q, i) => [i, Math.sqrt(sq(z, q))]).sort((a, b) => a[1] - b[1] || a[0] - b[0]).slice(0, M.k_nn); need(JSON.stringify(d.map(q => q[0])) === JSON.stringify(st.nn[j].map(q => q[0])), tag + ' neighbours of window ' + (j + 1)); arrClose(d.map(q => q[1]), st.nn[j].map(q => q[1]), tag + ' neighbour distances', 1e-3); });
    // the witness on each linear plane, its slice fidelity and scope, and the null-referenced map
    ['pca', 'contrast'].forEach(pk => { const B = planes[pk], W = st.witness[pk], ext = S.planes[pk].ext, G = grid(ext, M.grid);
      const lift = y => { const v = mean.map((m, i) => m + y[0] * B[0][i] + y[1] * B[1][i]), nn = norm(v); return v.map(x => x / nn); }, Ql = G.map(lift), muFit = Ql.map(q => kmean(q, fit, bw));
      arrClose(Ql.map((q, i) => muFit[i] - kmean(q, zz, bw)), W.g, tag + ' ' + pk + ' witness', 2e-3);
      const Pw = pool.concat(zz), gpts = Pw.map(z => kmean(z, fit, bw) - kmean(z, zz, bw)), Lw = Pw.map(z => { const c0 = z.map((x, i) => x - mean[i]); return [dot(c0, B[0]), dot(c0, B[1])]; }), res = Pw.map((z, i) => { const y = Lw[i], L0 = mean.map((m, k) => m + y[0] * B[0][k] + y[1] * B[1][k]); return Math.sqrt(sq(z, L0)); });
      const glift = Lw.map(y => { const q = lift(y); return kmean(q, fit, bw) - kmean(q, zz, bw); }), mg = gpts.reduce((a, b) => a + b, 0) / gpts.length, ml = glift.reduce((a, b) => a + b, 0) / glift.length;
      const rho = gpts.reduce((s, g, i) => s + (g - mg) * (glift[i] - ml), 0) / Math.sqrt(gpts.reduce((s, g) => s + (g - mg) ** 2, 0) * glift.reduce((s, g) => s + (g - ml) ** 2, 0));
      need(close(rho, W.rho, 2e-3, 2e-3), tag + ' ' + pk + ' slice fidelity ' + rho + ' vs ' + W.rho); const mr = median(res); arrClose(bw.map(b => mr / b), W.scope, tag + ' ' + pk + ' scope', 1e-3);
      need((rho >= 0.9 && Math.min(...bw.map(b => mr / b)) <= 1) === W.faithful, tag + ' ' + pk + ' the faithfulness rule');
      const Bn = RAW.null_draws[r].length, sSum = new Array(G.length).fill(0), sSq = new Array(G.length).fill(0), Mneg = [], Mpos = [], ptn = [];
      RAW.null_draws[r].forEach(b => { const zb = pool[b], gb = Ql.map((q, i) => muFit[i] - ksum(q, zb, bw)); gb.forEach((g, i) => { sSum[i] += g; sSq[i] += g * g; }); Mneg.push(Math.max(...gb.map(x => -x))); Mpos.push(Math.max(...gb)); ptn.push(Sbw - kmean(zb, fit, bw)); });
      const nm = sSum.map(x => x / Bn), nsd = sSq.map((x, i) => Math.sqrt(Math.max(x / Bn - nm[i] * nm[i], 0))), picks = RAW.picks[r];
      const obs = Ql.map((q, i) => median(picks.map(j => muFit[i] - ksum(q, zz[j], bw)))), gv = picks.reduce((s, j) => s + kmean(zz[j], fit, bw) - Sbw, 0) / picks.length;
      const floor = Math.max(quantile(nsd, 0.05), 1e-12), Z = obs.map((o, i) => nsd[i] < floor ? null : (o - nm[i]) / Math.max(nsd[i], floor)), tn = quantile(Mneg, 0.95), tp = quantile(Mpos, 0.95), pt = quantile(ptn, 0.95);
      arrClose(obs, W.obs, tag + ' ' + pk + ' observed field', 2e-3); arrClose(Z, W.Z, tag + ' ' + pk + ' Z', 3e-3, 2e-3);
      need(close(tn, W.t_neg, 1e-3) && close(tp, W.t_pos, 1e-3), tag + ' ' + pk + ' the family-wise thresholds'); need(close(gv, W.gv, 1e-3) && close(pt, W.pt_neg, 1e-3) && (gv < -pt) === W.flag, tag + ' ' + pk + ' the point level');
      need(obs.filter(o => o < -tn).length === W.n_neg && obs.filter(o => o > tp).length === W.n_pos, tag + ' ' + pk + ' cells beyond the thresholds');
      numbersChecked += 3 * G.length + 12; });
    numbersChecked += 3 * rc.n + tNull.length + 6; }); });
console.log('D: numbers recomputed independently: ' + numbersChecked);
// ---------------------------------------------------------------- (E) the verdicts follow from the numbers
EXS.forEach(ex => [0, 1].forEach(r => { const c = mk({ layer: 'expert', example: ex, recording: r ? 'culture_02' : 'culture_01' }), st = DATA.ex[ex].recs[r], v = c._testVerdict(r);
  const want = st.p_group < M.alpha ? 'Discrepant' : st.k_flag > st.k_crit ? 'support failure' : 'Consistent'; need(v.indexOf(want) >= 0, 'E ' + ex + ' r' + r + ' test verdict says ' + want + ': ' + v);
  need(v.indexOf(c._pv(st.p_group)) >= 0, 'E the verdict prints the p-value');
  need((ex === 'collapsed') === (v.indexOf('weak evidence') >= 0), 'E ' + ex + ': a collapsed embedding makes a pass weak evidence');
  ['pca', 'contrast', 'tsne'].forEach(pk => { const tl = c._trustLine(pk); need((ex === 'collapsed') === /ollapsed/.test(tl), 'E ' + ex + ' ' + pk + ': the trust line names the collapse'); }); }));
need(mk({ example: 'bulk' })._testVerdict(0).indexOf('Discrepant') === 0, 'E: the bulk example fails the test');
need(/support failure/.test(mk({ example: 'support' })._testVerdict(0)), 'E: the support example is a support failure');
need(/Consistent/.test(mk({ example: 'well' })._testVerdict(0)), 'E: the well-specified example passes');
need(DATA.ex.collapsed.rank_sim < 2 && DATA.ex.well.rank_sim > 2, 'E: the collapsed example has effective rank below 2');
{ const c = mk({ example: 'collapsed', layer: 'expert' }); const lines = ['pca', 'contrast', 'tsne'].map(p => c._trustLine(p)); need(lines.every(l => l === lines[0]) && /no evidence/.test(lines[0]), 'E: all maps agree and the layout says it is no evidence'); }
// ---------------------------------------------------------------- (F) availability, the encoder, the illustrative label
{ const c = mk({ layer: 'author', preset: 'Overview' }); const A = c._AVAIL(); const P = c._PANELS(); need(Object.keys(P).every(k => A[P[k].avail]), 'F: every panel carries an availability');
  need(['computed here', 'loaded from the cluster\u2019s results', 'not available yet'].every(x => Object.values(A).indexOf(x) >= 0), 'F: the three states');
  need(P.nbrs.avail === 'none' && P.pairs.avail === 'here' && P.path.avail === 'here' && P.map.avail === 'cluster', 'F: availability from the note\'s last column');
  c._pickPreset('Neighbours'); attach(c); const v = c.renderVals(), nb = v.panels.filter(p => p.id === 'nbrs')[0]; need(nb && nb.prov === 'not available yet' && /Traces: not available yet/.test(nb.line), 'F: the neighbours\' traces are not available yet, with the reason');
  need(/conditional on the encoder members\/member_0\.safetensors/.test(v.ckptLine), 'F: the top bar prints the encoder');
  resolveAll(v, 'F'); const ill = lastTexts.filter(t => /illustrative data/.test(t.v)); need(ill.length === 1 && ill[0].h === 'sbData', 'F: "illustrative data" once in the layout (the status bar)');
  c.setState({ tour: { id: 'read', i: 1 } }); need(c.renderVals().sbData === 'tutorial data', 'F: the status bar says tutorial data while a tour runs'); }
// ---------------------------------------------------------------- (G) the selection: navigator and rectangle in step
{ const c = mk({ layer: 'standard', example: 'support' }); attach(c); const W = M.win_s, T = M.recs[0].T;
  need(c._selRows() === null, 'G: nothing selected at rest');
  c._setNav(50, 100); let S = c._selRows(); const want = []; for (let j = 0; j < 40; j++) { const t = (j + 0.5) * W; if (t >= 50 && t <= 100) want.push(j); } need(JSON.stringify(S) === JSON.stringify(want), 'G: the time range selects its windows ' + JSON.stringify(S));
  let md = c._mapData(); need(md.real.filter(m => m.rec === 0 && m.sel).length === want.length && md.real.filter(m => m.dim).length === 64 - want.length, 'G: the map highlights them and dims the others');
  need(c._pathData().rows[0].pts.filter(p => p.sel).length === want.length, 'G: the path highlights them');
  // a rectangle on the map: through the pointer handlers, with the geometry the drawing returned
  attach(c); const g = c._geo.map, H = c._mapH(), pts = c._mapData().real.filter(m => m.rec === 0 && m.j >= 20 && m.j < 28).map(m => [g.Fr.X(m.x), g.Fr.Y(m.y)]);
  const x0 = Math.min(...pts.map(p => p[0])) - 2, x1 = Math.max(...pts.map(p => p[0])) + 2, y0 = Math.min(...pts.map(p => p[1])) - 2, y1 = Math.max(...pts.map(p => p[1])) + 2;
  const ev = (x, y) => ({ clientX: x, clientY: y, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  H.down(ev(x0, y0)); H.move(ev(x1, y1)); need(!!(c.state || {}).rect, 'G: dragging draws the rectangle'); H.up(ev(x1, y1)); S = c._selRows();
  const inside = c._mapData().real.filter(m => { const X = g.Fr.X(m.x), Y = g.Fr.Y(m.y); return X >= x0 && X <= x1 && Y >= y0 && Y <= y1; }).map(m => c._off(m.rec) + m.j).sort((a, b) => a - b);
  need(S && JSON.stringify(S.slice().sort((a, b) => a - b)) === JSON.stringify(inside), 'G: the rectangle selects the windows inside it');
  const nd = c._navData(); need(nd.wins.filter(q => q.sel).length === S.filter(q => q < 40).length && nd.wins.every((q, j) => q.sel === (S.indexOf(j) >= 0)), 'G: their times are highlighted on the navigator');
  need(c._testData().rug.filter(r => r.sel).length === S.filter(q => q < 40).length, 'G: and on the test\'s ticks');
  H.down(ev(2, 2)); H.up(ev(2, 2)); need(c._selRows() === null, 'G: a click on empty ground clears the selection');
  // a click on a window chooses it for the neighbours
  const m5 = c._mapData().real.filter(m => m.rec === 0 && m.j === 5)[0]; H.down(ev(g.Fr.X(m5.x), g.Fr.Y(m5.y))); H.up(ev(g.Fr.X(m5.x), g.Fr.Y(m5.y))); need(c._chosen() === 5 || c._hit(g.Fr.X(m5.x), g.Fr.Y(m5.y)).j !== 5, 'G: a click chooses a window');
  // the navigator's gestures (V5.4): move, edges, new, wheel, double-click, keys, the shortest window, ARIA in seconds
  c._setNav(20, 60); attach(c); const ng = c._geo.nav, NH = c._navH(), nev = t => ({ clientX: ng.sx(t), clientY: 10, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } });
  NH.down(nev(40)); NH.move(nev(50)); NH.up(); let N = c._navRange(); need(close(N.a, 30, 1e-6, 1e-6) && close(N.b, 70, 1e-6, 1e-6), 'G: dragging the window moves it ' + JSON.stringify(N));
  NH.down(nev(70)); NH.move(nev(90)); NH.up(); N = c._navRange(); need(close(N.a, 30, 0, 1e-6) && close(N.b, 90, 0, 1e-6), 'G: dragging an edge resizes it');
  NH.down(nev(120)); NH.move(nev(160)); NH.up(); N = c._navRange(); need(close(N.a, 120, 0, 1e-6) && close(N.b, 160, 0, 1e-6), 'G: dragging on the empty strip draws a new one');
  c._wheel()({ deltaY: -1, clientX: ng.sx(140), currentTarget: { getBoundingClientRect: () => ({ left: 0 }) }, preventDefault() {} }); N = c._navRange(); need(N.b - N.a < 40 && N.a <= 140 && N.b >= 140, 'G: the wheel zooms about the pointer');
  NH.key({ key: 'ArrowRight', preventDefault() {} }); const N2 = c._navRange(); need(close(N2.a - N.a, W, 0, 1e-6), 'G: an arrow moves it by one window');
  NH.key({ key: 'ArrowLeft', shiftKey: true, preventDefault() {} }); const N3 = c._navRange(); need(close((N2.b - N2.a) - (N3.b - N3.a), W, 0, 1e-6) || close(N3.b - N3.a, W, 0, 1e-6), 'G: Shift and an arrow resize it');
  NH.key({ key: 'Home', preventDefault() {} }); need(close(c._navRange().a, 0, 0, 1e-9), 'G: Home goes to the start'); NH.key({ key: 'End', preventDefault() {} }); need(close(c._navRange().b, T, 0, 1e-6), 'G: End goes to the end');
  c._setNav(10, 11); need(close(c._navRange().b - c._navRange().a, W, 0, 1e-9) && /shortest window/.test(c.state.navLimit), 'G: the shortest window is one window, and the limit is stated');
  NH.dbl(); need(close(c._navRange().a, 0, 0, 1e-9) && close(c._navRange().b, T, 0, 1e-9), 'G: a double-click fits the whole recording');
  const v = c.renderVals(); need(v.navMin === 0 && +v.navMax === +T.toFixed(2) && /s$/.test(v.navText.replace(/ \(.*\)$/, '').replace('\u00a0', ' ')), 'G: ARIA values in seconds');
  need(/role="slider"/.test(markup) && /aria-valuetext="\{\{ navText \}\}"/.test(markup) && /data-tour="timenav"/.test(markup) && /data-tour="timenav-window"/.test(markup), 'G: the navigator\'s ids and its slider');
  c.setState({ sel: { kind: 'rect', ids: [1, 2], ex: 'support', proj: 'pca' } }); c.renderVals().onKey({ key: 'Escape' }); need(c._selRows() === null, 'G: Escape clears the selection'); }
// ---------------------------------------------------------------- (H) arrangements and the wide rule
{ const c = mk({ layer: 'author' }), A = c._ARRS().arrangements; let bad = 0;
  c._presetNames().forEach(k => { c._pickPreset(k); const a = c._arrNow(); Object.keys(a.slots).forEach(s => { if (!c._fits(a.arr, s, a.slots[s])) bad++; }); need(Object.keys(a.slots).length === Object.keys(c._presets()[k].slots).length, 'H: preset ' + k + ' places all its panels'); });
  let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let t = 0; t < 300; t++) { const ids = Object.keys(A), id = ids[Math.floor(rnd() * ids.length)]; c._pickArr(id); const pan = c._panelIds(), sl = c._slotFracs(A[id]).map(q => q.slot);
    for (let k = 0; k < 4; k++) c._assign(sl[Math.floor(rnd() * sl.length)], pan[Math.floor(rnd() * pan.length)]);
    const a = c._arrNow(); Object.keys(a.slots).forEach(s => { if (!c._fits(a.arr, s, a.slots[s])) bad++; }); attach(c); resolveAll(c.renderVals(), 'H random ' + t); }
  need(bad === 0, 'H: no wide panel in a narrow slot, by any route (' + bad + ')');
  c._pickPreset('Overview'); c._togglePanel('map'); need(c._vis().indexOf('map') < 0, 'H: a panel is hidden from the View card'); c._togglePanel('map'); need(c._vis().indexOf('map') >= 0, 'H: and shown again');
  c.setState({ zoom: 'map' }); need(JSON.stringify(c._vis()) === '["map"]', 'H: Expand gives the panel the centre'); c.renderVals().onKey({ key: 'Escape' }); need(!c._zoomP(), 'H: Escape returns');
  const g = mk({ layer: 'guided' }); need(g._presetK() === 'Map and test' && JSON.stringify(g._vis().sort()) === '["map","test"]', 'H: Guided shows the map and the test');
  need(mk({ layer: 'guided' })._panelIds().indexOf('witness') < 0 && mk({ layer: 'expert' })._panelIds().indexOf('witness') >= 0, 'H: the witness from Expert up');
  need(mk({ layer: 'standard', projection: 'tsne' })._proj() === 'pca' && mk({ layer: 'expert', projection: 'tsne' })._proj() === 'tsne', 'H: t-SNE from Expert up'); }
// ---------------------------------------------------------------- (I) axes on every drawing; identity never by colour alone
{ const c = mk({ layer: 'author' }); const want = { map: 2, test: 2, rank: 2, pairs: 5, path: 3, nbrs: 2, witness: 2, nav: 1 };
  ['Overview', 'Structure', 'Neighbours', 'Witness'].forEach(k => { c._pickPreset(k); attach(c); Object.keys(c._geo).forEach(view => { const g = c._geo[view]; if (!g) return; need(g.axes && g.axes.length >= want[view], 'I: ' + view + ' declares its axes');
      (g.axes || []).forEach(a => need(a.q && a.q.length > 1, 'I: ' + view + ' axis named')); }); });
  const words = Object.assign((function () { c._pickPreset('Structure'); return attach(c); })(), (function () { c._pickPreset('Overview'); return attach(c); })());
  need(words.test.indexOf('count, simulated windows') >= 0 && words.test.some(w => /^\d/.test(w)), 'I: the test has its y axis (count) with tick labels');
  need(words.rank.indexOf('cumulative share of variance') >= 0 && words.rank.filter(w => /^[0-9.]+$/.test(w)).length >= 3, 'I: the spectrum has its y axis and at least three ticks');
  need(words.path.some(w => / s$/.test(w)), 'I: a time axis carries its unit after its last tick');
  { const L = c._drawLib(); let seed2 = 3, bad = 0; const r2 = () => { seed2 = (seed2 * 16807) % 2147483647; return seed2 / 2147483647; };
    for (let t = 0; t < 2000; t++) { const lo = (r2() - 0.5) * Math.pow(10, Math.floor(r2() * 6) - 2), hi = lo + Math.pow(10, Math.floor(r2() * 6) - 3) * (0.1 + r2() * 9.9), T = L.ticks(lo, hi, 1 + Math.floor(r2() * 5)); if (T.length < 3 || T.some(v => v < lo - 1e-9 * Math.abs(hi - lo) || v > hi + 1e-6 * Math.abs(hi - lo))) bad++; }
    need(bad === 0, 'I: V8.1 every axis has at least three ticks inside its range (2000 random ranges): ' + bad + ' failed'); }
  ['time', 'culture', 'cond', 'flag'].forEach(cb => { c.setState({ colorBy: cb }); const a = c._markOf(0, 0), b = c._markOf(1, 0); need(cb === 'flag' || a.shape !== b.shape, 'I: ' + cb + ': the recordings differ by form');
    if (cb === 'flag') { const ex = mk({ example: 'bulk' }); ex.setState({ colorBy: 'flag' }); const wl = mk({ example: 'well' }); wl.setState({ colorBy: 'flag' }); need(ex._markOf(0, 0).shape === 'diamond' && wl._markOf(0, 0).hollow && wl._markOf(0, 0).col !== ex._markOf(0, 0).col, 'I: flagged and not flagged differ by form'); } }); }
// ---------------------------------------------------------------- (J) the tours and the written page
{ const T = TOURS; let steps = 0; const visited = new Set(); const allTargets = new Set((markup.match(/data-tour="([^"{]+)"/g) || []).map(s => s.slice(11, -1)));
  T.tours.forEach(t => { need(t.title && t.about && t.minutes, 'J: tour ' + t.id + ' described');
    const c = mk({}); const do0 = c._tourDo(), ok = c._tourOk(); c.setState({ tour: { id: t.id, i: 0 } });
    t.steps.forEach((s, i) => { steps++; need(s.title && ['guided', 'standard', 'expert', 'author'].every(L => s.text[L] && s.text[L].length > 5), 'J: ' + t.id + ' step ' + i + ' has four texts');
      if (s.action) need(typeof do0[s.action] === 'function', 'J: action ' + s.action); if (s.expect) need(typeof ok[s.expect] === 'function', 'J: predicate ' + s.expect);
      if (s.expect && s.action) need(!c._tourOk()[s.expect]() || i === 0 || ['openMap', 'back', 'closeSettings', 'closePage', 'moreClose', 'projPca'].indexOf(s.action) >= 0, 'J: ' + t.id + ' step ' + i + ' is not passed before its action');
      attach(c); resolveAll(c.renderVals(), 'J ' + t.id + ' ' + i); need(allTargets.has(s.target) || /data-tour="\{\{/.test(markup), 'J: target in the markup: ' + s.target);
      need(lastRendered.has(s.target), 'J: ' + t.id + ' step ' + i + ' target rendered: ' + s.target); visited.add(s.target);
      if (s.action) c._tourDo()[s.action](); if (s.expect) need(c._tourOk()[s.expect](), 'J: ' + t.id + ' step ' + i + ' (' + s.expect + ') holds after its action');
      const v = c.renderVals(); need(v.tourOn && v.tStepTitle === s.title, 'J: the coach shows the step'); c.setState({ tour: { id: t.id, i: i + 1 } }); });
    c.setState({ tour: null }); });
  ['panel-map', 'panel-test', 'panel-pairs', 'panel-rank', 'panel-path', 'panel-nbrs', 'panel-witness', 'map-proj', 'map-color', 'map-arrays', 'ov-nbrs', 'view-example', 'view-panels', 'view-presets', 'settings-open', 'settings-menu',
   'rail-settings', 'rail-arrange', 'tutorials', 'rec-chooser', 'link-viewer', 'timenav', 'wview', 'info-map', 'expand-map', 'more-map', 'fid-map', 'verdict-map', 'verdict-test', 'encoder', 'status-test', 'rmenu-map-head', 'arr-thumbs', 'page-settings', 'sheet-close', 'cv-map']
    .forEach(k => need(visited.has(k), 'J: the tours visit ' + k));
  const md = fs.readFileSync(__dirname + '/embeddings.md', 'utf8'); const mdSteps = md.split('\n').filter(l => /^\d+\. \*\*/.test(l)).map(l => /\*\*(.*)\.\*\*/.exec(l)[1]);
  const tSteps = [].concat(...T.tours.map(t => t.steps.map(s => s.title))); need(JSON.stringify(mdSteps) === JSON.stringify(tSteps), 'J: the page\'s steps match the tours\' (' + mdSteps.length + ' vs ' + tSteps.length + ')');
  need(/last button of the rail/.test(md.split('\n').slice(0, 4).join(' ')), 'J: the page says where the tutorials open'); scanText(md, 'page'); T.tours.forEach(t => t.steps.forEach(s => Object.values(s.text).forEach(x => scanText(x, 'tour')))); console.log('J: ' + T.tours.length + ' tours, ' + steps + ' steps'); }
// ---------------------------------------------------------------- (K) names, ids, every "i"
scanText(markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '), 'markup');
need(badSeen.size === 0, 'K: no project names, decision ids or code identifiers: ' + JSON.stringify([...badSeen].slice(0, 4)));
{ const c = mk({ layer: 'author', explanations: true, page: 'settings' }); ['embedding_size', 'members', 'model_file', 'selected_recording'].forEach(id => { need(ALLIDS.indexOf(id) >= 0, 'K: id in explain_ids: ' + id); need(c._explain(id, 'author').found, 'K: explanation found: ' + id); });
  let v = c.renderVals(); const rows = [].concat(...v.setGroups.map(g => g.rows)).filter(r => r.hasInfo); need(rows.length >= 6, 'K: the Settings page\'s values have their "i"');
  rows.forEach(r => { r.info.go(); v = c.renderVals(); need(v.showExSheet && v.cardSections.length > 0, 'K: an "i" in the sheet shows its text in the sheet\'s foot (C14): ' + r.name); resolveAll(v, 'K sheet'); need(lastTexts.some(t => t.h === 'cardTitle' && t.v.length), 'K: the text is on the screen'); r.info.go(); });
  c.setState({ page: null }); c._panelIds().forEach(p => { c._pickPreset(p === 'witness' ? 'Witness' : p === 'nbrs' ? 'Neighbours' : (p === 'pairs' || p === 'rank') ? 'Structure' : 'Overview'); attach(c); v = c.renderVals(); const pp = v.panels.filter(q => q.id === p)[0]; if (!pp) { need(false, 'K: panel shown ' + p); return; }
    pp.info(); v = c.renderVals(); need(v.showExBar && v.cardTitle === c._PANELS()[p].title && v.cardSections.some(s => s.label === 'Why') && v.cardSections.some(s => s.label === 'Source') && v.cardSections.some(s => s.label === 'Arrays and keys'), 'K: the "i" of ' + p + ' shows its Why, Source and keys'); v.cardClose(); }); }
console.log(states + ' states resolved; ' + n + ' checks, ' + fails + ' failed');
process.exit(fails ? 1 : 0);
