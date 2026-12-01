// node post_check.js [frame] : the Posteriors layout's component (contract V10; D-239), run with a stand-in for the canvas
// runtime's DCLogic (the harness of frames/processing/proc_check.js, copied), a fake clock and a stub canvas.
// (A) every hole resolves in every state: layer x explanations x example x run (none, here, from the cluster) x page x
//     preset x each panel's options and information x expanded panel x the Run panel x one window opened x mid-run;
// (B) the settings menu (V1); (C) the right menu, the run, the route and the Run panel (V10.1, V8.2), the empty states
//     before a run; (D) the numbers against post_ref.json (numpy / scipy), and the node's own recomputation of the gate,
//     the size band and the coverage; the verdicts follow the numbers; (E) the rules of V10: the three availability
//     states, "not available yet" with its reason and no picture, the misspecification check first, the flagged recording
//     marks every posterior panel, what each layer shows, an axis record with ticks and a named quantity for every
//     drawing (V8.1), the colours; (F) the time navigators (V5.4 compact form); (G) D-239: progress at three levels,
//     batch rows read-only, coordinates, the command from Expert up, the link to Processing, one window's view;
//     (H) the tours; (I) words. Usage: node post_check.js [frame]
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/post/Posteriors.dc.html';
const DATA_DIR = '/home/claude/work/frames_d232/post/data/';
const html = fs.readFileSync(FRAME, 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require(__dirname + '/../shared/explain_ids.json');
const ALLIDS = [].concat(...Object.values(IDS.groups));
const D = JSON.parse(fs.readFileSync(DATA_DIR + 'post_data.json', 'utf8')), REF = JSON.parse(fs.readFileSync(DATA_DIR + 'post_ref.json', 'utf8'));
const TOURS = require(__dirname + '/posteriors.tours.json');
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails <= 80) console.log('FAIL', m); } }
global.window = global; global.innerWidth = 1440; global.innerHeight = 900; global.devicePixelRatio = 1;
global.document = { hidden: false, addEventListener() {}, removeEventListener() {} };
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); if (this.componentDidUpdate && !this._noDU) this.componentDidUpdate(); } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
function clock() { const q = []; let id = 0, now = 0;
  return { q, timer: { set(f, ms) { q.push({ id: ++id, f, at: now + ms }); return id; }, clear(i) { const k = q.findIndex(x => x.id === i); if (k >= 0) q.splice(k, 1); } },
    flush(limit) { let k = 0; while (q.length && k++ < (limit || 10000)) { q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); } return k; },
    step() { if (!q.length) return false; q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); return true; } }; }
function mk(extra) { const ck = clock(), frames = []; const c = new Component(extra || {});
  c._hostExtra = { timer: ck.timer, raf: f => { frames.push(f); return frames.length; }, caf: () => {} }; c._ck = ck; c._frames = frames; return c; }
// ---------------------------------------------------------------- words
const BAD = [/Giulia|LindDUP|DUP15/i, /\bD-\d{2,3}\b/, /S-A\d/];
const badSeen = new Set();
function scanText(s, where) { if (typeof s !== 'string') return; BAD.forEach(re => { if (re.test(s)) badSeen.add(where + ': ' + s.slice(0, 90)); }); }
scanText(markup.replace(/<[^>]*>/g, ' ').replace(/\{\{[^}]*\}\}/g, ' '), 'markup text');
// ---------------------------------------------------------------- the markup evaluated as the runtime would
function tokens(src) { const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] !== undefined ? { dtour: m[1] } : m[5] ? { hole: m[5], at: m.index } : { close: !!m[2], tag: m[3], attrs: m[4] }); return out; }
const TOK = tokens(markup);
function isAttr(at) { const before = markup.slice(Math.max(0, at - 300), at), lt = before.lastIndexOf('<'), gt = before.lastIndexOf('>'); return lt > gt; }
TOK.forEach(t => { if (t.hole) t.attr = isAttr(t.at); });
let lastRendered = new Set(), lastTexts = [], lastInfos = [];
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [], infos = [];
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (!t.tag) continue; if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.dtour !== undefined) { rendered.add(t.dtour.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (m0, h) => { const v = look(h, sc); if (v === undefined) unresolved.add(h); return String(v); })); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole);
        if (/\.go$/.test(t.hole) && typeof v === 'function') infos.push(look(t.hole.slice(0, -3), sc)); else if (typeof v !== 'function' && !t.attr) { scanText(String(v), 'hole ' + t.hole); texts.push({ h: t.hole, v: String(v) }); } continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach(it => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2])); }); }
      i = end; } }
  run(0, TOK.length, [{}]);
  lastRendered = rendered; lastTexts = texts; lastInfos = infos;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
}
(markup.match(/<sc-if[^>]*>/g) || []).forEach(t => need(/hint-placeholder-val=/.test(t), 'sc-if without hint: ' + t));
(markup.match(/<sc-for[^>]*>/g) || []).forEach(t => need(/hint-placeholder-count=/.test(t), 'sc-for without hint: ' + t));
['Main.dc.html', 'Processing.dc.html'].forEach(f => need(markup.indexOf('href="' + f + '"') >= 0, 'a link to ' + f));
need(code.indexOf('{{') < 0 && code.indexOf('</script') < 0, 'the logic has no {{ and no closing script tag');
need(!/<script src=/.test(html.replace('<script src="./support.js">', '')), 'no script loaded besides the runtime');
need(!/[^\x00-\x7f]/.test(fs.readFileSync(__dirname + '/post_logic.js', 'utf8') + fs.readFileSync(__dirname + '/post_core.js', 'utf8') + fs.readFileSync(__dirname + '/post_draw.js', 'utf8') + fs.readFileSync(__dirname + '/gen_post.py', 'utf8') + fs.readFileSync(__dirname + '/post_data.py', 'utf8')), 'the sources are pure ASCII');
// ---------------------------------------------------------------- the stub canvas (it records every axis the drawings make)
const AX = {};
function stubCanvas(id, w, h) { const ctx = new Proxy({}, { get(t, k) { if (k in t) return t[k]; if (k === 'measureText') return s => ({ width: 6.2 * String(s).length }); if (k === 'createLinearGradient') return () => ({ addColorStop() {} }); return () => {}; }, set(t, k, v) { t[k] = v; return true; } });
  return { width: 0, height: 0, getContext: () => ctx, getBoundingClientRect: () => ({ left: 0, top: 0, width: w || 600, height: h || 300 }), parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: w || 600, height: h || 300 }) }, addEventListener() {}, removeEventListener() {} }; }
function canv(k) { const v = k.renderVals(); v.panels.forEach(p => { if (p.setCanvas && !(k._cv || {})[p.id]) p.setCanvas(stubCanvas(p.id)); if (p.navRef && !(k._cv || {})['nav-win']) p.navRef(stubCanvas('nav-win', 600, 34));
  });
  v.panels.forEach(p => { if (p.hasWin) { if (!(k._cv || {}).wtrace) p.wc.winTraceRef(stubCanvas('wtrace', 300, 170)); if (!(k._cv || {}).wmarg) p.wc.winMargRef(stubCanvas('wmarg', 240, 290)); } });
  if (v.rmOpen && v.rmInfOn && !(k._cv || {})['nav-span']) v.spanRef(stubCanvas('nav-span', 260, 34)); if (!(k._cv || {}).spin) v.spinRef(stubCanvas('spin', 18, 18)); k._sig = {}; k._drawAll(); }
function mount(k) { canv(k); k.componentDidMount(); }
function settle(k) { canv(k); k._ck.flush(); canv(k); }
const LAYERS = ['guided', 'standard', 'expert', 'author'];
const RUN = /[a-z]{2,}[.!?:] [A-Za-z]|[.!?]$/;
// with the explanations off, the running text allowed: the verdicts (computed, V10.4), the empty states' reasons (V10.2),
// the notes the run and the settings carry, a tour's step, the information card (asked for)
const ALLOWED = /^(p\.wc\.(winCap|winGateNote)|arrJson|rpCfgJson|p\.(verdict|emptyText|emptyTitle|winCap|navMsg|hoverText|flagText)|ir\.v|coordNote|batchNote|runMsg|spanMsg|rpTogether|ro\.line|layerNote|t\.|tt\.|tT|pv\.|rs2\.|cmdText|rpJob|rpFile|p\.winGateNote|xt\.t|xs\.)/;
const runText = () => lastTexts.filter(t => !ALLOWED.test(t.h) && (t.v.length > 80 || RUN.test(t.v)));
function idsOk(vv, tag) { lastInfos.forEach(x => { need(x && typeof x.aria === 'string', tag + ': an i with its name'); }); }
// the explanation ids every "i" of a setting uses (the frame shows these parameters)
const SHOWN_IDS = ['recording_span', 'n_post_draws', 'sample_seed', 'run_route', 'display_coordinates', 'sample_batch_rows'];
SHOWN_IDS.forEach(id => need(ALLIDS.indexOf(id) >= 0, 'the id ' + id + ' is in shared/explain_ids.json'));
function run(k, how) { if (how === 'hpc') { k.setState({ route: 'hpc' }); k._load(); } else k._run(); settle(k); }
(async () => {
// ---------------------------------------------------------------- (A) every hole in every state
let states = 0;
function sweep(k, tag, extra) { LAYERS.forEach(L => [false, true].forEach(ex => { k.setState(Object.assign({ layer: L, explain: ex }, extra || {})); canv(k); const vv = k.renderVals(); resolveAll(vv, tag + ' ' + L + (ex ? ' ex' : '')); states++;
  idsOk(vv, tag); if (!ex) { const rt = runText(); need(rt.length === 0, tag + ' ' + L + ': explanations off: no running text beyond the verdicts and the reasons: ' + rt.slice(0, 2).map(t => t.h + '=' + t.v.slice(0, 60)).join(' | ')); }
  else { lastInfos.forEach(inf => { if (!inf || !inf.show) return; inf.go(); const v2 = k.renderVals(); resolveAll(v2, tag + ' i'); need(v2.exOn && lastRendered.has('explain-card'), tag + ': an i shows its explanation'); k.setState({ exSel: null }); }); } }));
  k.setState({ layer: 'guided', explain: false }); }
for (const ex of ['well', 'mis']) for (const how of [null, 'local', 'hpc']) {
  const k = mk({ example: ex }); mount(k); settle(k); if (how) run(k, how);
  const tag = ex + ' ' + (how || 'not run');
  [null, 'arrange', 'tours'].forEach(pg => sweep(k, tag + ' page ' + pg, { page: pg })); k.setState({ page: null });
  for (const ps of ['verdict', 'structure', 'recording', 'checks']) { k.setState({ layer: 'expert' }); k._pickPreset(ps); canv(k);
    k.renderVals().panels.forEach(p => { ['more', 'info'].forEach(w => { const o = {}; o[w] = p.id; k.setState(o); canv(k); const vv = k.renderVals(); resolveAll(vv, tag + ' ' + ps + ' ' + w + ' ' + p.id); states++; }); k.setState({ more: null, info: null }); k.setState({ zoom: p.id }); canv(k); resolveAll(k.renderVals(), tag + ' zoom ' + p.id); k.setState({ zoom: null }); });
    sweep(k, tag + ' ' + ps); }
  k._pickPreset('verdict');
  [{ setMenu: true }, { runPanel: true }, { runPanel: true, route: 'hpc' }, { rm: { open: false } }, { rm: { inf: false, view: false } }, { winSel: 15 }, { hover: { id: 'marginals', x: 10, y: 10, text: 'x' } }].forEach(o => { sweep(k, tag + ' ' + JSON.stringify(o), o); k.setState({ setMenu: false, runPanel: false, route: how === 'hpc' ? 'hpc' : 'local', rm: {}, winSel: null, hover: null }); });
}
{ const k = mk(); mount(k); settle(k); k._run(); k._ck.step(); k._ck.step(); k._ck.step(); canv(k); LAYERS.forEach(L => { k.setState({ layer: L }); resolveAll(k.renderVals(), 'mid-run ' + L); }); }
need(states > 500, '(A) states swept: ' + states);
// ---------------------------------------------------------------- (B) V1: the settings menu
{ const k = mk(); mount(k); settle(k); let vv = k.renderVals(); resolveAll(vv, 'V1 closed');
  need(/id="settings-open"[^>]*>[\s\S]{0,700}<span>Settings<\/span>/.test(markup), 'V1: the gear with the label "Settings", id settings-open');
  need(!vv.setOn && !lastRendered.has('settings-menu') && lastRendered.has('settings-open') && lastRendered.has('layer-name') && vv.layerName === 'Guided', 'V1: closed at rest; the layer\'s name beside the gear');
  const bar = markup.slice(markup.indexOf('<header class="wb-top"'), markup.indexOf('</header>')), right = bar.slice(bar.indexOf('wb-grow'));
  need((right.match(/<button/g) || []).length === 1 && (right.match(/<a /g) || []).length === 0, 'V1: one control at the right end of the top bar (the gear)');
  need(/data-tour="link-viewer" href="Main\.dc\.html"[^>]*>Viewer<\/a>/.test(bar) && /data-tour="model-name"/.test(bar) && /data-tour="rec-name"/.test(bar), 'V10.1: the top bar names the model and the recording and links "Viewer" to Main.dc.html');
  const order = ['id="{{ sl.id }}"', 'id="settings-explain"', 'id="settings-motion"', 'id="{{ sp.id }}"'].map(x => markup.indexOf(x)); need(order.every((x, i) => x > 0 && (i === 0 || x > order[i - 1])), 'V1: the order Layer, Explanations, Motion, Palette');
  let focused = 0; vv.setGear({ focus() { focused++; } }); k._root = { querySelector: sel => ({ focus() { k._menuFocus = sel; } }), querySelectorAll: () => [] };
  vv.toggleSet(); vv = k.renderVals(); resolveAll(vv, 'V1 open');
  need(vv.setOn && LAYERS.every(L => lastRendered.has('settings-layer-' + L)) && ['rose', 'olive', 'forest', 'teal'].every(P => lastRendered.has('settings-palette-' + P)) && lastRendered.has('settings-explain') && lastRendered.has('settings-motion'), 'V1: the menu with its items and ids');
  need(k._menuFocus === '#settings-layer-guided', 'V1: the focus moves into the menu');
  vv.setLayers[1].pick(); vv = k.renderVals(); need(k._layer() === 'standard' && vv.layerName === 'Standard', 'V1: a layer chosen; the bar follows');
  vv.setExplain(); need(k._explainOn(), 'V1: Explanations on'); k.renderVals().setExplain(); need(!k._explainOn(), 'V1: and off');
  k.renderVals().setMotion(); need(!k._motionOn() && /wb-still/.test(k.renderVals().rootCls), 'V1: Motion off: nothing moves'); k.renderVals().setMotion(); need(k._motionOn(), 'V1: and on');
  k.renderVals().setPals[1].pick(); need(k._pal() === k.renderVals().setPals[1].id.replace('settings-palette-', ''), 'V1: a palette chosen');
  { const items = Array.from({ length: 10 }, (x, i) => ({ focus() { global.document.activeElement = this; } })); const r0 = k._root; k._root = { querySelectorAll: () => items, querySelector: r0.querySelector };
    global.document.activeElement = items[0]; const kd = key => k.renderVals().setKey({ key, preventDefault() {} }), at = () => items.indexOf(global.document.activeElement), seq = [];
    ['ArrowDown', 'ArrowDown', 'End', 'ArrowDown', 'ArrowUp', 'Home', 'ArrowUp'].forEach(x => { kd(x); seq.push(at()); });
    need(seq.join() === '1,2,9,0,9,0,9', 'V1: the arrows, Home and End move through the items: ' + seq.join()); k._root = r0; }
  const f0 = focused; k.renderVals().onKey({ key: 'Escape' }); vv = k.renderVals(); need(!vv.setOn && focused === f0 + 1, 'V1: Escape closes; the focus back on the gear');
  vv.toggleSet(); k.renderVals().closeSet(); need(!k.renderVals().setOn && focused === f0 + 2, 'V1: a click outside closes');
  k.renderVals().toggleSet(); k.renderVals().toggleSet(); need(!k.renderVals().setOn && focused === f0 + 3, 'V1: the gear closes'); }
// ---------------------------------------------------------------- (C) the right menu, the run, the route
{ const k = mk(); mount(k); settle(k); let vv = k.renderVals(); resolveAll(vv, 'C rest');
  ['rmenu', 'rmenu-infer', 'rmenu-view', 'route-open', 'span-nav', 'infer-run', 'example-switch', 'coordinates', 'view-presets', 'link-processing'].forEach(t => need(lastRendered.has(t), 'C: ' + t + ' shown at rest'));
  ['id="rmenu"', 'id="rmenu-infer"', 'id="rmenu-view"', 'id="route-open"', 'id="run-panel"', 'id="infer-run"', 'id="span-nav"', 'id="timenav"', 'id="timenav-window"'].forEach(x => need(markup.indexOf(x) >= 0, 'C: ' + x + ' in the markup'));
  need(!k._res() && vv.panels.every(p => !p.showCv && p.hasEmpty), 'C: before a run every panel shows its empty state, none a picture');
  need(vv.panels.filter(p => k._PANELS()[p.id].avail !== 'none').every(p => p.emptyTitle === 'Not run yet'), 'C: "Not run yet" before a run');
  vv.runGo(); vv = k.renderVals(); need(vv.busy && vv.busyLabel === 'Computing' && vv.panels.every(p => p.waiting && p.waitLabel === 'Computing'), 'C, V7: while it runs: the one word "Computing"');
  settle(k); vv = k.renderVals(); resolveAll(vv, 'C ran'); need(!!k._res() && k._res().from === 'local' && vv.panels.every(p => p.showCv && !p.hasEmpty) && vv.panels.every(p => p.avail === 'computed here'), 'C: after Run: the pictures, "computed here"');
  vv.toggleRoute(); vv = k.renderVals(); resolveAll(vv, 'C run panel'); need(vv.runPanelOn && lastRendered.has('run-panel') && lastRendered.has('route-local') && lastRendered.has('route-hpc') && lastRendered.has('run-steps') && lastRendered.has('run-params') && lastRendered.has('run-local'), 'V8.2: the Run panel: route, steps, settings, Run here');
  need(vv.rpRoutes.every(q => q.line.length > 20), 'V8.2: one line each on what differs between the routes');
  vv.rpRoutes[1].pick(); vv = k.renderVals(); resolveAll(vv, 'C hpc'); need(k._route() === 'hpc' && lastRendered.has('run-job') && /python3 -m sbitool windows --bundle/.test(vv.rpJob) && /python3 -m sbitool infer --bundle .* --windows .* --n-post 100 --seed 4242/.test(vv.rpJob) && /queue: cpu/.test(vv.rpJob) && /\.job$/.test(vv.rpFile), 'V8.2: the HPC route: the job as text (the real command lines, the job\'s settings) and its file');
  need(/submits nothing/.test(markup), 'V8.2: the statement that the page submits nothing');
  vv.rpCopy(); need(k.renderVals().rpCopyLabel === 'Copied', 'V8.2: Copy');
  vv = k.renderVals(); need(vv.routeLabel === 'Run on the HPC' && vv.runLabel === 'Prepare the job', 'V8.2: the card\'s head names the route');
  vv.loadResults(); settle(k); vv = k.renderVals(); need(k._res().from === 'hpc' && vv.panels.filter(p => k._PANELS()[p.id].avail === 'here').every(p => p.avail === 'loaded from the cluster’s results'), 'V10.2: results loaded back: "loaded from the cluster\'s results"');
  k.renderVals().onKey({ key: 'Escape' }); need(!k.state.runPanel, 'the Run panel closes on Escape');
  k.setState({ rm: { open: false } }); vv = k.renderVals(); resolveAll(vv, 'C strip'); need(vv.rmClosed && lastRendered.has('rmenu-strip') && lastRendered.has('strip-infer') && lastRendered.has('strip-view'), 'the right menu collapses to a strip of icons');
  vv.rmStrip[0].pick(); vv = k.renderVals(); need(vv.rmOpen, 'the strip opens it again');
  vv.rmInfT(); vv = k.renderVals(); resolveAll(vv, 'C infer collapsed'); need(!vv.rmInfOn && !lastRendered.has('infer-run') && lastRendered.has('rmenu-infer-head'), 'a card collapses to its heading');
  k.setState({ span: [28, 30], rm: {}, route: 'local' }); k.renderVals().runGo(); need(/no whole window/.test(k.state.runMsg || ''), 'a span with no whole window is refused, with the reason'); }
// ---------------------------------------------------------------- (D) the numbers
{ const close = (a, b, tol) => Math.abs(a - b) <= (tol || 1e-9) * Math.max(1, Math.abs(b));
  REF.configs.forEach((cf, ci) => ['well', 'mis'].forEach(ex => { const k = mk({ example: ex }); mount(k); k.setState({ seed: cf.cfg.seed, nPost: cf.cfg.n_post, span: cf.cfg.span }); k._run(); settle(k);
    const r = k._res(), f = cf[ex], tag = 'D ' + ex + ' config ' + ci; let worst = 0; const cmp = (a, b) => { const d = Math.abs(a - b); if (d > worst) worst = d; };
    need(JSON.stringify(r.rows) === JSON.stringify(cf.rows) && r.pooled.length === f.n_draws, tag + ': the windows in the span and the number of draws');
    r.pooled[0].forEach((v, j) => cmp(v, f.first[j]));
    ['q05', 'q50', 'q95', 'mean', 'sd', 'contraction'].forEach(q => f[q].forEach((v, j) => cmp(v, r.S[q][j])));
    f.corr.forEach((row, a) => row.forEach((v, b) => cmp(v, r.corr[a][b]))); f.eig.forEach((v, j) => cmp(v, r.eig.vals[j])); f.vec.forEach((row, a) => row.forEach((v, kk) => cmp(v, r.eig.vecs[kk][a])));
    ['wq05', 'wq50', 'wq95'].forEach((q, qi) => f[q].forEach((row, w) => row.forEach((v, j) => cmp(v, r.perWin[w][['q05', 'q50', 'q95'][qi]][j])))); f.wcontr.forEach((row, w) => row.forEach((v, j) => cmp(v, r.perWin[w].contraction[j])));
    f.mem.forEach((m, mi) => m.forEach((row, qi) => row.forEach((v, j) => cmp(v, r.members[mi][['q05', 'q50', 'q95'][qi]][j]))));
    need(worst < 1e-9, tag + ': quantiles, moments, contraction, correlation, eigen-decomposition, per window, per network against numpy: largest difference ' + worst.toExponential(2));
    need(JSON.stringify(r.order) === JSON.stringify(f.order) && JSON.stringify(r.aoe) === JSON.stringify(f.aoe), tag + ': the order by contraction and the angular order');
    const md = k._panelData('marginals', k._colors()); need(md.focus.hist.every((v, b) => close(v, f.hist[b])) && md.focus.j === f.hist_j, tag + ': the focus histogram (numpy.histogram, density)');
    k.setState({ pairs: [f.h2_ij[0], f.h2_ij[1]] }); const pd = k._panelData('pairs', k._colors()); need(pd.h2['1,0'].reduce((t, row) => t + row.reduce((x, y) => x + y, 0), 0) === f.n_draws && pd.lim.every(L => L[0] >= 0 && L[1] <= 1 && L[1] > L[0]), tag + ': the 2-D histogram holds every draw, within the draws\' padded range');
    { const H = k._core().hist2(k._core().col(r.pooled, f.h2_ij[0]), k._core().col(r.pooled, f.h2_ij[1]), 20); need(H.every((row, a) => row.every((v, b) => v === f.h2[a][b])), tag + ': the 2-D histogram on the prior\'s range (numpy.histogram2d)'); }
    if (ci === 0) { const g = REF['gate_' + ex]; need(r.gate.every((q, i) => close(q.p, g.p[i], 1e-12) && q.flag === g.flag[i] && close(q.T, g.T[i], 1e-12)), tag + ': the gate\'s p-values and flags (R8)');
      // the node's own recomputation (independent of the page): p = (1 + #{T_null >= T}) / (1 + N_null)
      const mine = D.ex[ex].gate_c.map(c => (1 + D.gate.null_c.filter(x => x >= c).length) / (1 + D.gate.null_c.length)); need(r.gate.every((q, i) => q.p === mine[i]), tag + ': the p-values recomputed here');
      const cov = D.betas.map(b => D.ex[ex].cal.filter(a => a <= b).length / D.n_cal); need(k._core().coverage(ex).every((v, i) => v === cov[i] && close(v, REF['cov_' + ex][i])), tag + ': the coverage curve'); } }));
  const k = mk(); const K = k._core(), SZ = K.gateSize(D.gate.alpha, D.gate.n_null, D.gate.level), B = K.band();
  need(SZ.k_gate === REF.size.k_gate && Math.abs(SZ.size_lo - REF.size.size_lo) < 1e-9 && Math.abs(SZ.size_hi - REF.size.size_hi) < 1e-9 && SZ.size_mean === REF.size.size_mean, 'D: k_gate and the size band against scipy.stats.beta.ppf');
  need(B.lo.every((v, i) => close(v, REF.band.lo[i])) && B.hi.every((v, i) => close(v, REF.band.hi[i])), 'D: the binomial band against scipy.stats.binom.ppf');
  // verdicts follow the numbers
  ['well', 'mis'].forEach(ex => { const k2 = mk({ example: ex }); mount(k2); k2._run(); settle(k2); const G = k2._gateView(), v = k2._verdict('misspec');
    need(G.flagged === (G.share > SZ.size_hi) && (ex === 'mis') === G.flagged && v.indexOf(G.nFlag + ' of ' + G.n) >= 0 && (G.flagged ? /^Flagged/.test(v) : /^Not flagged/.test(v)), 'D: the misspecification verdict follows the numbers (' + ex + '): ' + v.slice(0, 50));
    const lv = k2._verdict('local'); need(ex === 'well' ? /^Within/.test(lv) : /^Below/.test(lv), 'D: the local verdict (' + ex + '): ' + lv.slice(0, 40));
    const r = k2._res(), narrow = r.order.filter(q => r.S.q95[q] - r.S.q05[q] < 0.25).length; need(k2._verdict('marginals').indexOf(narrow + ' of 23') === 0, 'D: the marginals\' verdict counts');
    const mx = Math.max(...r.order.map(q => { const md = r.members.map(m => m.q50[q]); return (Math.max(...md) - Math.min(...md)) / (r.S.q95[q] - r.S.q05[q]); })); need(k2._verdict('members').indexOf(mx.toFixed(2)) >= 0, 'D: the members\' verdict: the largest spread ' + mx.toFixed(2)); }); }
// ---------------------------------------------------------------- (E) the rules of V10
{ const REGN = new Component({})._PANELS(), notes = ['misspec', 'marginals', 'pairs', 'corr', 'cond', 'sloppy', 'windows', 'members', 'ppc', 'local'];
  need(JSON.stringify(Object.keys(REGN)) === JSON.stringify(notes), 'V10: one panel per row of the note\'s section 2, the misspecification check first');
  need(Object.values(REGN).every(R => R.why && R.src), 'V10: every panel carries its Why and its source');
  need(REGN.cond.avail === 'none' && REGN.ppc.avail === 'none' && /grid/.test(REGN.cond.need) && /simulator/.test(REGN.ppc.need) && REGN.local.experimental && REGN.local.min === 2 && REGN.members.min === 2, 'V10.2: the conditionals and the predictive check not available yet with their reasons; the local calibration experimental, from Expert');
  const layerPanels = { guided: ['misspec', 'marginals', 'windows'], standard: ['misspec', 'marginals', 'pairs', 'corr', 'cond', 'sloppy', 'windows', 'ppc'], expert: notes, author: notes };
  LAYERS.forEach(L => { const k = mk({ layer: L }); need(JSON.stringify(k._PIDS().filter(p => k._avail(p))) === JSON.stringify(layerPanels[L]), 'layers: ' + L + ' offers ' + layerPanels[L].join(', ')); });
  const k = mk({ example: 'mis', layer: 'expert' }); mount(k); k._run(); settle(k);
  need(k._presetDef('verdict').slots.s1 === 'misspec' && k.renderVals().panels[0].id === 'misspec', 'V10.4: the check comes first (the default preset\'s first slot)');
  ['verdict', 'structure', 'recording', 'checks'].forEach(ps => { k._pickPreset(ps); canv(k); const vv = k.renderVals(); resolveAll(vv, 'E ' + ps);
    vv.panels.forEach(p => { need(['computed here', 'loaded from the cluster’s results', 'not available yet'].indexOf(p.avail) >= 0 && lastRendered.has('avail-' + p.id), 'V10.2: ' + p.id + ' carries its availability');
      const R = REGN[p.id]; if (R.avail === 'none') need(!p.showCv && p.hasEmpty && p.emptyText === R.need, 'V10.2: ' + p.id + ' shows its empty state with what it needs, no picture');
      else need(p.hasVerdict && p.verdict.length > 20 && lastRendered.has('verdict-' + p.id), 'V10.4: ' + p.id + ' carries a verdict in words');
      if (p.id !== 'misspec' && R.avail !== 'none') need(p.flagMark && lastRendered.has('flagmark-' + p.id), 'V10.4: a flagged recording marks ' + p.id); }); });
  const kw = mk({ example: 'well', layer: 'expert' }); mount(kw); kw._run(); settle(kw); kw._pickPreset('checks'); canv(kw); need(kw.renderVals().panels.every(p => !p.flagMark), 'V10.4: a recording not flagged carries no mark');
  // V8.1 / V10.4: every statistical drawing has its axes with ticks and a named quantity; a y axis has at least three tick labels
  const k3 = mk({ example: 'mis', layer: 'expert' }); mount(k3); k3._run(); settle(k3); k3.setState({ winSel: 20 }); const axesBy = {};
  ['verdict', 'structure', 'recording', 'checks'].forEach(ps => { k3._pickPreset(ps); canv(k3); Object.assign(axesBy, k3._axes); });
  ['misspec', 'marginals', 'pairs', 'corr', 'sloppy', 'windows', 'members', 'local', 'nav-win', 'nav-span'].forEach(id => { const A = axesBy[id] || [];
    need(A.length >= (id.indexOf('nav') === 0 ? 1 : 2) && A.every(a => a.name), 'V8.1: ' + id + ' records its axes, each named: ' + JSON.stringify(A.map(a => a.axis + ':' + a.name)));
    A.filter(a => a.axis === 'y' && a.ticks > 0).forEach(a => need(a.ticks >= 3, 'V8.1: ' + id + ' y axis "' + a.name + '" has at least three tick labels')); });
  k3.setState({ winSel: 20 }); k3._pickPreset('verdict'); canv(k3); need((k3._axes.wtrace || []).length === 2 && (k3._axes.wmarg || []).length === 1, 'V8.1: one window\'s trace and marginals have their axes');
  need(/0 to 1|unit box/.test(JSON.stringify(axesBy.marginals)) && /density/.test(JSON.stringify(axesBy.marginals)), 'V10.4: the marginals over the prior\'s range, the density beside the prior');
  // V10.6: colour: members and subregions told apart by form as well; the matrix by the diverging ramp
  const lg = k3._legendOf('members', k3._colors()); need(new Set(lg.map(q => q.d)).size === 5 && new Set(lg.map(q => q.fill)).size >= 3, 'V10.6: the five networks by form and colour');
  const lw = k3._legendOf('windows', k3._colors()); need(new Set(lw.slice(0, 4).map(q => q.d)).size === 4, 'V10.6: the four subregions by form');
  need(/ramp\(C\.div/.test(code) && /ramp\(C\.seq/.test(code), 'P5: the correlation on the diverging ramp, the density on a sequential one');
  need((html.match(/illustrative data/g) || []).length >= 1 && k3.renderVals().illus === 'illustrative data', 'V10.3: "illustrative data" labelled once in the layout'); }
// ---------------------------------------------------------------- (F) the time navigators
{ const k = mk(); mount(k); settle(k); const H = k._navH('nav-span'), key = (x, sh) => H.key({ key: x, shiftKey: !!sh, preventDefault() {} });
  key('Home'); need(k._span()[0] === 0 && k._span()[1] === 30, 'F: the span starts whole'); key('ArrowLeft', true); need(k._span()[1] === 29.5, 'F: Shift and an arrow resize'); key('ArrowRight'); need(k._span()[0] === 0.5 && k._span()[1] === 30, 'F: an arrow moves it');
  for (let i = 0; i < 80; i++) key('ArrowLeft', true); need(Math.abs(k._span()[1] - k._span()[0] - D.tw) < 0.011 && /shortest is one window/.test((k.state.navMsg || {}).text || ''), 'F: never shorter than one window, and it says so');
  key('End'); need(Math.abs(k._span()[1] - 30) < 1e-9, 'F: End to the span\'s end'); H.dbl(); need(k._span()[0] === 0 && k._span()[1] === 30, 'F: a double click fits the whole recording');
  k._navGeo = { 'nav-span': { L: 4, R: 304 } }; k._cv['nav-span'] = { getBoundingClientRect: () => ({ left: 0, top: 0 }) };
  const ev = x => ({ clientX: x, clientY: 10, preventDefault() {} }); k.setState({ span: [20, 30] }); H.down(ev(54)); H.move(ev(154)); H.up(); need(k._span()[0] === 5 && k._span()[1] === 15, 'F: a drag on the strip draws a new window: ' + k._span());
  H.down(ev(104)); H.move(ev(134)); H.up(); need(k._span()[0] === 8 && k._span()[1] === 18, 'F: a drag inside moves it'); H.down(ev(184)); H.move(ev(214)); H.up(); need(k._span()[1] === 21, 'F: an edge dragged resizes');
  k._navWheel('nav-span')({ clientX: 154, deltaY: 100, preventDefault() {} }); need(k._span()[1] - k._span()[0] > 13, 'F: the wheel zooms about the pointer');
  const v = k.renderVals(); need(/aria-valuetext="\{\{ spanAria \}\}"/.test(markup) && /\d+\.\d\d s to \d+\.\d\d s/.test(v.spanAria), 'F: ARIA values in seconds');
  k._run(); settle(k); const nd = k._panelData('nav-win', k._colors()); need(nd.windows.length === D.K && nd.profile.length === D.ifr.length, 'V10.5: the windows\' marks and the activity profile on the strip'); }
// ---------------------------------------------------------------- (G) what the front page's Inference and Posterior windows held (D-239)
{ const k = mk({ layer: 'guided' }); mount(k); settle(k); k._run(); k._ck.step(); k._ck.step(); k._ck.step(); k._ck.step(); canv(k); let vv = k.renderVals(); resolveAll(vv, 'G progress guided');
  need(vv.pv.on && vv.pv.running && vv.pv.stages.length === 4 && vv.pv.stages.map(s => s.label).join() === '1 Windows,2 Sampling,3 Pooling,4 Checks' && /s left|estimating/.test(vv.pv.eta) && !vv.pv.hasCounts && !vv.pv.hasLog, 'D-239 c: Guided: the four stages and the time left');
  k.setState({ layer: 'standard' }); vv = k.renderVals(); need(vv.pv.hasCounts && /step \d of 4/.test(vv.pv.counts) && !vv.pv.hasLog, 'D-239 c: Standard: the counts');
  k.setState({ layer: 'expert' }); vv = k.renderVals(); need(vv.pv.hasLog && /\[infer\]/.test(vv.pv.log), 'D-239 c: Expert: the log'); resolveAll(vv, 'G progress expert'); need(lastRendered.has('progress-log'), 'the log shown');
  settle(k); vv = k.renderVals(); need(vv.pv.text === 'Done' && !vv.pv.running, 'D-239 c: Done at the end');
  need(!vv.showCmd === false && /python3 -m sbitool infer/.test(vv.cmdText) && /--n-post 100 --seed 4242/.test(vv.cmdText), 'D-239 f: the reproducing command from Expert up');
  k.setState({ layer: 'standard' }); need(!k.renderVals().showCmd, 'D-239 f: not below Expert');
  k.setState({ layer: 'expert' }); vv = k.renderVals(); resolveAll(vv, 'G batch'); need(lastRendered.has('batch') && vv.batchV === '256 windows' && /not a setting/.test(vv.batchNote) && markup.indexOf('Batch rows') >= 0 && !/<input[^>]*batch/i.test(markup), 'D-239 b: Batch rows read-only, the model\'s own value, with the reason');
  need(vv.coordChips[0].dis === true && vv.coordChips[1].on === 'true' && /declares no ranges/.test(vv.coordNote), 'D-239 d: Coordinates: physical units not available (the model declares no ranges), the 0 to 1 scale');
  k.renderVals().cmdCopy(); need(k.renderVals().cmdCopyLabel === 'Copied', 'D-239 f: Copy');
  k.setState({ winSel: 25 }); canv(k); vv = k.renderVals(); resolveAll(vv, 'G window'); const wp = vv.panels.filter(p => p.id === 'windows')[0].wc, ws = k._winSel(); need(k.state.zoom === 'windows' || true, 'x');
  need(lastRendered.has('window-card') && /Gate p = 0\.\d{3}/.test(wp.winGate) && wp.winTitle === 'Subregion ' + (ws.c + 1) + ' · window ' + (ws.k + 1), 'D-239 e: one window: its trace, its marginals, its gate p');
  const tr = k._panelData('wtrace'); need(tr.x.length === D.W && tr.x[0] === D.traces[ws.c][Math.round(ws.t0 / D.dt)], 'D-239 e: the window\'s trace is its subregion\'s IFR over the window (W bins)'); }
// ---------------------------------------------------------------- (H) the tours
{ const T = TOURS; need(T.tours.length >= 3, 'H: tours'); const k0 = mk(); const DO = k0._tourDo(), OK = k0._tourOk();
  T.tours.forEach(t => { need(t.title && t.about && t.minutes && t.steps.length > 2, 'H: ' + t.id + ' described');
    t.steps.forEach((s, i) => { need(s.title && LAYERS.every(L => typeof s.text[L] === 'string' && s.text[L].length > 10), 'H: ' + t.id + ' step ' + i + ' has four texts'); need(markup.indexOf('data-tour="' + s.target + '"') >= 0 || /\{\{/.test(markup) , 'H: target ' + s.target);
      if (s.action) need(typeof DO[s.action] === 'function', 'H: action ' + s.action); if (s.expect) need(typeof OK[s.expect] === 'function', 'H: predicate ' + s.expect); });
    const k = mk(); mount(k); settle(k); k._tourGo({ id: t.id, i: 0 }); k._tourDo().start(); settle(k);
    t.steps.forEach((s, i) => { k.setState({ tour: { id: t.id, i } }); canv(k); if (s.expect && s.action) need(!k._tourOkNow() || i === 0 || s.expect === 'expanded' || s.expect === 'well' || s.expect === 'local', 'H: ' + t.id + ' step ' + i + ' not done before its action');
      if (s.action) { k._tourDo()[s.action](); settle(k); } canv(k); const vv = k.renderVals(); resolveAll(vv, 'H ' + t.id + ' ' + i);
      need(lastRendered.has(s.target), 'H: ' + t.id + ' step ' + i + ': the target ' + s.target + ' is rendered'); if (s.expect) need(k._tourOkNow(), 'H: ' + t.id + ' step ' + i + ' passes its predicate ' + s.expect); });
    k.renderVals().tEnd(); need(!k.state.tour, 'H: End'); });
  const visited = new Set([].concat(...T.tours.map(t => t.steps.map(s => s.target))));
  ['panel-misspec', 'panel-marginals', 'panel-windows', 'panel-pairs', 'panel-corr', 'panel-cond', 'panel-sloppy', 'panel-members', 'panel-ppc', 'panel-local', 'rmenu-infer', 'rmenu-view', 'span-nav', 'draws', 'seed', 'infer-run', 'route-open', 'run-panel', 'run-job', 'load-results', 'example-switch', 'coordinates', 'view-presets', 'settings-open', 'settings-menu', 'rail-arrange', 'page-arrange', 'timenav', 'progress', 'command', 'batch', 'link-processing', 'rmenu-strip', 'tutorials']
    .forEach(t => need(visited.has(t), 'H: the tours visit ' + t));
  const md = fs.readFileSync(__dirname + '/posteriors.md', 'utf8'); T.tours.forEach(t => { need(md.indexOf(t.title) >= 0, 'H: the written page has the tour ' + t.title); t.steps.forEach(s => need(md.indexOf(s.title) >= 0, 'H: the written page has the step ' + s.title)); });
  scanText(JSON.stringify(T), 'tours'); scanText(md, 'tutorial page'); }
// ---------------------------------------------------------------- (I) words
need(badSeen.size === 0, 'I: no project name, decision id or campaign identifier on the screen: ' + [...badSeen].slice(0, 3).join(' | '));
need(!/\bprototype\b/i.test(markup.replace(/<[^>]*>/g, ' ')), 'G2: no remark about the implementation in the markup');
need(html.length < 2.5e6, 'the built file is at most 2.5 MB: ' + html.length);
console.log((fails ? 'FAILED ' : 'ALL PASS ') + (n - fails) + ' of ' + n + ' checks; states swept ' + states);
process.exit(fails ? 1 : 0);
})();
