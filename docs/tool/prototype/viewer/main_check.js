// node main_check.js : the viewer (Main.dc.html) and the logo (Logo.dc.html), run with a stand-in for the canvas runtime's DCLogic.
// Resolves every hole of the markup (inside its loops and conditions, with what display:none hides) in every layer, workflow, step,
// route and panel, and at every step of every tour; drives the controls; checks the brief's items A-H and, since D-232, the rules V1
// (the settings menu) and V3 (the front page: the steps' states, one Processing step, the merged workflow, the search's ranges read
// only, no arms, the layouts not built yet). Logic only: nothing is rendered.
// The frames are read from MAIN_DIR (default: the D-232 build folder); the shared sources from this repository.
'use strict';
const fs = require('fs'), cp = require('child_process'), path = require('path');
const HERE = __dirname, PROTO = path.join(HERE, '..', 'frames'), TOOL = process.env.SBITOOL_TOOL || '/home/claude/tool', PYTHON = process.env.SBITOOL_PYTHON || 'python3';
const TMP = require('os').tmpdir().replace(/\\/g, '/');   // '/tmp' on Linux
const DIR = process.env.MAIN_DIR || '/home/claude/work/frames_d232/main/build';
const SPACE = require(path.join(HERE, '..', 'builder', 'space.js'))();
let fails = 0, n = 0;
const FL = [];
function need(c, m) { n++; if (!c) { fails++; if (FL.length < (+process.env.MAXFAIL || 60)) FL.push(m); } return !!c; }

// ---------------------------------------------------------------- the stand-in runtime
let now = 1000000; Date.now = () => now;
const RAF = new Map(); let rafId = 0;
const INTERVALS = new Map(); let ivId = 0;
const LISTEN = { win: {}, doc: {} };
function on(t, k, f) { (t[k] = t[k] || new Set()).add(f); } function off(t, k, f) { if (t[k]) t[k].delete(f); }
global.window = { innerWidth: 1440, innerHeight: 900, devicePixelRatio: 1, calm: false,
  addEventListener: (k, f) => on(LISTEN.win, k, f), removeEventListener: (k, f) => off(LISTEN.win, k, f),
  matchMedia: (q) => ({ matches: /reduce/.test(q) ? global.window.calm : false }) };
global.document = { hidden: false, addEventListener: (k, f) => on(LISTEN.doc, k, f), removeEventListener: (k, f) => off(LISTEN.doc, k, f) };
global.requestAnimationFrame = (f) => { const id = ++rafId; RAF.set(id, f); return id; };
global.cancelAnimationFrame = (id) => { RAF.delete(id); };
global.setInterval = (f) => { const id = ++ivId; INTERVALS.set(id, f); return id; };
global.clearInterval = (id) => { INTERVALS.delete(id); };
global.setTimeout = () => 0; global.clearTimeout = () => {};
let CLIP = null; Object.defineProperty(global, 'navigator', { value: { clipboard: { writeText: (t) => { CLIP = t; } } }, configurable: true, writable: true });
global.getComputedStyle = () => ({ getPropertyValue: (k) => k === '--ink' ? '#111' : '#f0a' });
function stubCanvas() { const calls = { arc: 0 };
  const ctx = { clearRect() {}, beginPath() {}, arc() { calls.arc++; }, fill() {}, set fillStyle(v) {}, set globalAlpha(v) {} };
  return { width: 0, height: 0, clientWidth: 520, getContext: () => ctx, calls }; }
function runFrames(k) { for (let i = 0; i < k; i++) { now += 33; const e = [...RAF.entries()]; RAF.clear(); e.forEach(([id, f]) => f(now)); } }
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); } }
function load(file) {
  const html = fs.readFileSync(file, 'utf8');
  const markup = html.slice(html.indexOf('<x-dc>') + 6, html.indexOf('</x-dc>'));
  const script = html.slice(html.indexOf('data-dc-script'), html.lastIndexOf('</script>'));
  const code = script.slice(script.indexOf('>') + 1);
  const props = JSON.parse(/data-props='([^']*)'/.exec(html)[1]);
  return { html, markup: markup.replace(/<helmet>[\s\S]*<\/helmet>/, ''), code, props, Component: new Function('DCLogic', code + '\nreturn Component;')(DCLogic) };
}

// ---------------------------------------------------------------- the markup as the runtime evaluates it
const VOID = new Set(['input', 'br', 'img', 'meta', 'link', 'hr', 'path', 'circle', 'rect', 'line', 'source']);
function parse(markup) {
  const out = [], re = /<(\/?)([a-zA-Z][\w-]*)((?:[^>"']|"[^"]*"|'[^']*')*?)(\/?)>|([^<]+)/g; let m;
  while ((m = re.exec(markup)) !== null) {
    if (m[5] !== undefined) { const holes = []; let h; const r2 = /\{\{\s*([^}\s]+)\s*\}\}/g; while ((h = r2.exec(m[5])) !== null) holes.push(h[1]);
      out.push({ text: m[5], holes }); continue; }
    const attrs = {}; let a; const ra = /([\w:-]+)="([^"]*)"/g; while ((a = ra.exec(m[3])) !== null) attrs[a[1]] = a[2];
    out.push({ tag: m[2].toLowerCase(), close: !!m[1], self: !!m[4] || VOID.has(m[2].toLowerCase()), attrs });
  }
  return out;
}
function render(TOK, vals) {
  const info = { unresolved: new Set(), notList: new Set(), tours: new Set(), toursAll: new Set(), events: [], inputs: 0, holes: new Set(), texts: [], exIds: new Set(),
    archEvents: [], archInputs: 0, hrefs: [], archTexts: [], params: [], noExplain: [], displays: new Set(), dots: [], subRows: [], ids: new Set(), marks: [], blanks: 0, stubs: 0, breaks: 0, conns: 0, keys: [], steps: 0 };
  function look(p, sc) { const parts = p.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]]; for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  const hv = (s, sc) => s.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (q, h) => { info.holes.add(h); const v = look(h, sc); if (v === undefined) info.unresolved.add(h); return typeof v === 'function' ? '[fn]' : String(v); });
  function end(i) { let d = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (!t.tag || t.self) continue; if (!t.close) d++; else { d--; if (d === 0) return k; } } return TOK.length; }
  function run(a, b, sc, hidden, inArch, pscope) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.text !== undefined) { const s = hv(t.text, sc); if (!hidden && s.trim()) { info.texts.push(s.trim()); if (inArch) info.archTexts.push(s.trim()); } continue; }
      if (t.close) continue;
      if (t.tag === 'sc-if' || t.tag === 'sc-for') { const e = end(i);
        if (t.tag === 'sc-if') { need('hint-placeholder-val' in t.attrs, 'sc-if without hint'); const h = /\{\{\s*([^}\s]+)\s*\}\}/.exec(t.attrs.value)[1]; info.holes.add(h);
          const v = look(h, sc); if (v === undefined) info.unresolved.add(h); if (v) run(i + 1, e, sc, hidden, inArch, pscope); }
        else { need('hint-placeholder-count' in t.attrs, 'sc-for without hint'); const h = /\{\{\s*([^}\s]+)\s*\}\}/.exec(t.attrs.list)[1], as = t.attrs.as, arr = look(h, sc); info.holes.add(h);
          if (!Array.isArray(arr)) info.notList.add(h); else arr.forEach((it) => { const s2 = {}; s2[as] = it; run(i + 1, e, sc.concat([s2]), hidden, inArch, pscope); }); }
        i = e; continue; }
      let hid = hidden; const at = {}, e00 = info.events.length;
      Object.keys(t.attrs).forEach((k) => { at[k] = hv(t.attrs[k], sc); });
      if (/(^|;)\s*display:\s*none/.test(at.style || '')) hid = true;
      const tour = at['data-tour'], arch = inArch || tour === 'arch';
      if (tour) { info.toursAll.add(tour); if (!hid) info.tours.add(tour); }
      if (t.tag === 'input' || t.tag === 'textarea' || t.tag === 'select') { if (!hid) info.inputs++; if (arch) info.archInputs++;
        if (!hid && !pscope && !at['data-param'] && !at['data-display']) info.noExplain.push('input ' + (at.id || '?')); }
      if (at['data-display'] && !hid) info.displays.add(at['data-display']);
      if (at['data-dot'] && !hid) info.dots.push({ st: at['data-dot'], ang: +at['data-ang'], bg: /background: ([^;]+);/.exec(at.style || '')[1] });
      if (at['data-sub'] && !hid) info.subRows.push(at['data-sub']);
      if (at.id && !hid) info.ids.add(at.id);
      if (at['data-mark'] && !hid) info.marks.push(at['data-mark']);
      if (at['data-key'] && !hid) info.keys.push(at['data-key']); if (!hid && /^step-/.test(at['data-tour'] || '') && at['data-state']) info.steps++;
      if (!hid && at['data-role'] === 'row-blank') info.blanks++; if (!hid && at['data-role'] === 'conn') info.conns++; if (!hid && at['data-role'] === 'row-stub') info.stubs++; if (!hid && at['data-role'] === 'row-break') info.breaks++;
      if (t.tag === 'a' && !hid) info.hrefs.push({ href: at.href, tour, arch, text: (TOK[i + 1] && TOK[i + 1].text) || '' });
      Object.keys(t.attrs).forEach((k) => { if (/^on[A-Z]/.test(k)) { const h = /\{\{\s*([^}\s]+)\s*\}\}/.exec(t.attrs[k])[1], fn = look(h, sc);
        if (typeof fn !== 'function') info.unresolved.add(h + ' (not a function)');
        if (!hid) { info.events.push({ h, fn, k }); if (arch) info.archEvents.push(h); } } });
      if (at['data-ex'] && !hid) info.exIds.add(at['data-ex']);
      const pid = at['data-param'], ps = pscope || !!pid || !!at['data-display'];
      if (!t.self) { const e = end(i), e0 = e00; run(i + 1, e, sc, hid, arch, ps);
        if (pid && pid !== 'undefined' && !hid) { const evs = info.events.slice(e0); info.params.push(pid);
          if (!evs.some((q) => q.fn && q.fn.exId === pid)) info.noExplain.push('param ' + pid + ' without its i'); }
        if (pid === 'undefined' && !hid) info.noExplain.push('a data-param without an id'); i = e; }
    }
  }
  run(0, TOK.length, [{}], false, false);
  return info;
}
function resolve(info, tag) { return need(info.unresolved.size === 0 && info.notList.size === 0, tag + ': unresolved ' + JSON.stringify([...info.unresolved].slice(0, 8)) + ' not lists ' + JSON.stringify([...info.notList])); }

// ---------------------------------------------------------------- the frames and their data
const M = load(DIR + '/Main.dc.html'), TOK = parse(M.markup);
const NAMES = JSON.parse(fs.readFileSync(PROTO + '/shared/names.json', 'utf8'));
const TOURS = JSON.parse(fs.readFileSync(HERE + '/main.tours.json', 'utf8'));
const IDS = JSON.parse(fs.readFileSync(PROTO + '/shared/explain_ids.json', 'utf8'));
const EXIDS = IDS.groups.run.concat(IDS.groups.viewer);
const explainFor = require(PROTO + '/shared/explain_rt.js');
const STUB = JSON.parse(fs.readFileSync(PROTO + '/shared/explain_stub.json', 'utf8'));
const PAGE = fs.readFileSync(HERE + '/main.md', 'utf8');
const nm = (x) => String(x || '').replace(/@synth@/g, NAMES.presets.synth).replace(/@(A1|A2|A5)@/g, (q, k) => NAMES.arms[k]).replace(/\b\d{1,3}(?:,\d{3})+\b/g, (q) => q.replace(/,/g, '\u2009'));   // the page writes 20,000 with the kit's thin space
const VIOL = new Set();
function scan(where, s) { if (/\bS-[A-Z0-9]/.test(s) || /Giulia|LindDUP|ldellamea|davinci/i.test(s) || /\bD-\d{2,3}\b/.test(s)) VIOL.add(where + ': ' + s.slice(0, 140)); }
function scanVals(vals) { const seen = new Set();
  (function walk(v, p) { if (v == null) return; if (typeof v === 'string') { scan(p, v); return; } if (typeof v !== 'object' || seen.has(v)) return; seen.add(v);
    if (Array.isArray(v)) v.forEach((x, i) => walk(x, p + '[' + i + ']')); else Object.keys(v).forEach((k) => { if (k !== 'clJson') walk(v[k], p + '.' + k); }); })(vals, 'vals'); }
// D-314: the kit's parts of the page (the settings menu, the tutorials' list and runner, the Problems block, the status
// marks) build plain DOM: they run here on the kit's own small DOM (kit_check.js fakeDom). A root that answers for the page's
// markup (a data-tour target is there when the rendered state shows it), the settings' span in it
const { fakeDom, nested } = require(PROTO + '/shared/kit/kit_check.js'), { kitPlain } = require(PROTO + '/shared/kit/kit_parts.js');
function mountPage(cc) { const doc = fakeDom(1440, 900), root = doc.createElement('div'); root.className = 'viewer kt-tokens'; doc.body.appendChild(root);
  const own = root.querySelector.bind(root), tgt = doc.createElement('button'); tgt.rect = { left: 600, top: 300, width: 120, height: 40 };
  root.querySelector = (q) => { const e = own(q); if (e) return e; const m = /^\[data-(tour|ex)="([^"]+)"\]$/.exec(q); if (!m) return null; const f = render(TOK, cc.renderVals()); return (m[1] === 'tour' ? f.tours : f.exIds).has(m[2]) ? tgt : null; };
  const v = cc.renderVals(); v.setRoot(root); const pill = (id) => { const e = doc.createElement('button'); e.id = id; e.className = 'ib'; e.setAttribute('data-tour', id); root.appendChild(e); return e; }, set = pill('settings-open'), lay = pill('layouts-open'); v.setGear(set); v.setLayBtn(lay);
  return { doc, root, tgt, set, lay, layMenu: () => own('#layouts-menu'), ex: () => own('[data-tour="explain-panel"]'), sync: () => { cc.renderVals(); cc.componentDidUpdate(); }, menu: () => own('#settings-menu'), card: () => own('.kt-coach'), ring: () => own('.kt-ring'),
    off: () => { cc.renderVals().setGear(null); cc.renderVals().setLayBtn(null); cc.renderVals().setRoot(null); } }; }
// the text an information button of the page opens (by the name of its value, or by its ref function)
function infoText(cc, name, mount) { const pg = mountPage(cc), box = pg.doc.createElement('span'); pg.root.appendChild(box); (mount || cc.renderVals()[name].mount)(box); box.childNodes[0].click(); const P = pg.root.querySelector('.kt-pop'), x = P ? P.textContent : ''; if (P) pg.root.querySelector('[data-tour="pop-close"]').click(); pg.off(); return x; }
const ALLT = new Set();          // every data-tour target rendered visibly in some state
const EXSEEN = new Set();        // every explanation opened through a rendered "i"
const PARAMS = new Set(), NOEX = new Set(), DISPLAYS = new Set();   // parameters shown; shown without an explanation; display controls
function R(c, tag) { const v = c.renderVals(); const info = render(TOK, v); resolve(info, tag); scanVals(v); info.texts.forEach((t) => { if (t !== v.clJson.trim()) scan(tag + ' text', t); });
  info.tours.forEach((t) => ALLT.add(t)); info.exIds.forEach((x) => EXSEEN.add(x));
  info.params.forEach((x) => PARAMS.add(x)); info.noExplain.forEach((x) => NOEX.add(tag + ': ' + x)); info.displays.forEach((x) => DISPLAYS.add(x));
  info.texts.forEach((t) => { if (/[_^]\{/.test(t)) MARKS.add(tag + ': ' + t.slice(0, 80)); });
  Object.keys(v).forEach((k) => { if (/aria|Plain/i.test(k) && typeof v[k] === 'string' && /[_^]\{/.test(v[k])) MARKS.add(tag + ' ' + k + ': ' + v[k]); });
  if (v.appOn) { const has = (href, tr) => info.hrefs.some((h) => h.href === href && (!tr || h.tour === tr)), data = v.dInspect !== 'none';
    need(!data || info.hrefs.some((h) => h.href === 'Processing.dc.html' && !h.tour), tag + ': the Processing layout is linked where a data panel is shown');
    if (data) LINKS.inspect++;
    if (v.dProc !== 'none') { LINKS.prep++; need(has('Processing.dc.html', 'ent-proc-open') && has('Processing.dc.html#settings', 'ent-proc-settings') && !info.hrefs.some((h) => h.href === 'Preprocess.dc.html' && h.tour), tag + ': V5.1: the Processing step leads to Processing by its entry; How preprocessing works is no button of its own'); }
    checkEntries(v, info, tag); checkWords(v, info, tag);
    // V3.5 and the retired frames: no link to the arms, the workbench, the data analysis or the old layer frames, in any state
    const bad = info.hrefs.filter((h) => /^(Arms|PrepBench|Analysis|Inspect|Standard|Expert|Author)\.dc\.html$/.test(h.href));
    need(bad.length === 0, tag + ': no link to a retired frame (V3.5): ' + JSON.stringify(bad.slice(0, 3)));
    need(!info.texts.some((t) => /Compare the three arms/.test(t)), tag + ': no "Compare the three arms" (V3.5)');
    // V3.6: a layout not built yet is never a link
    NB.forEach((nb) => { if (info.texts.includes(nb)) NBSEEN.add(nb); }); }
  return { v, info }; }
// ---- wave V, block V5. Point 1: ONE kind of entry wherever the page leads to a layout: name, one mark, at most three words, one main
// button 'Open <name>', the two links to the views (Results off while nothing is computed), an information; never two primary
// buttons in a window; every link to a layout belongs to an entry
const LAYOUT = /^(Processing|Diagnostics|Posteriors|Embeddings|Builder)\.dc\.html/, WORDS = new Set(), ENTSEEN = {}, RESON = new Set(['Done', 'Out of date', 'Model loaded', 'Search under way']);
const FILES = { proc: ['Processing', 'Processing'], emb: ['Embeddings', 'Embeddings'], post: ['Posteriors', 'Posteriors'], diag: ['Network diagnostics', 'Diagnostics'], builder: ['Model builder', 'Builder'] };
function checkEntries(v, info, tag) {
  const L = [].concat(v.dProc !== 'none' ? v.entProc : [], v.dResults !== 'none' ? v.entRes : [], v.dArch !== 'none' ? v.entBuild : []), at = (h) => info.hrefs.filter((x) => x.href === h && /^ent-/.test(x.tour || ''));
  need(info.hrefs.filter((h) => LAYOUT.test(h.href)).every((h) => /^ent-/.test(h.tour || '')), tag + ': V5.1: every link to a layout is an entry\'s');
  need(info.hrefs.every((h) => !/\.dc\.html/.test(h.href) || LAYOUT.test(h.href) || h.href === 'Preprocess.dc.html'), tag + ': X1: the page links to the four analyses, the model builder and How preprocessing works, and to no other screen');
  if (v.dProc !== 'none') need(v.entProc.length === 1, tag + ': X1: the Processing window holds one entry');
  if (v.projOn) need(['proc', 'emb', 'post', 'diag', 'builder'].filter((id) => L.some((q) => q.id === id)).join() === L.map((q) => q.id).join(), tag + ': V5.1: Processing, Embeddings, Posteriors, Network diagnostics, in this order (D-328)');
  if (v.projOn && L.length) need(L.filter((q) => q.main).length === (L.some((q) => q.ok) ? 1 : 0), tag + ': V5.1: one main button in the window');
  if (v.projOn) L.forEach((q) => { const [name, file] = FILES[q.id], f = file + '.dc.html'; WORDS.add(q.word); (ENTSEEN[q.id] = ENTSEEN[q.id] || new Set()).add(q.word);
    need(q.name === name && q.word.length > 0 && q.word.split(' ').length <= 3 && q.why.length > 10 && info.tours.has('ent-' + q.id), tag + ': V5.1: ' + name + ': its state in at most three words (' + q.word + ')');
    need((at(f).length === 1) === q.ok && (at(f + '#settings').length === 1) === q.ok && (at(f + '#results').length === 1) === (q.ok && RESON.has(q.word)) && q.resOk === (q.ok && RESON.has(q.word)), tag + ': V5.1: ' + name + ' (' + q.word + '): Open and Settings when it can be opened, Results only when something is computed');
    need(info.texts.includes('Open {{ V.name }}'.replace('{{ V.name }}', name)) && info.texts.filter((x) => x === 'Results').length >= 1 && typeof q.info === 'function' && typeof q.setMark === 'function', tag + ': V5.1: ' + name + ': its button names it; its mark and its information'); }); }
// Point 4: no paragraph stands written in a step's window: outside the panels, the dialogs and the drawing's own texts, no text of the
// windows (Explanations off) is a sentence -- more than eight words, or a full stop after a word. A stage's detail and a Problem
// are the engine's own lines; a refusal of a label and the notice of a destination outside the project appear only when they apply
const MAIN0 = TOK.findIndex((q) => q.tag === 'main'), SENT = new Set();
function checkWords(v, info, tag) { if (!v.projOn || v.xpOn) return; const own = new Set(['This computer: ' + v.pl.est].concat(v.clFolders.map((q) => q.value), v.rangeRows.reduce((a, q) => a.concat([q.value, q.note]), []), (v.pl.lanes || []).reduce((a, l) => a.concat(l.rows.map((q) => q.detail)), []))), sc = render(TOK.slice(MAIN0), v).texts;
  sc.forEach((x) => { if (own.has(x) || v.srcRecs.rows.concat(v.srcSims.rows).some((q) => q.err === x) || /^Writes outside the project/.test(x) || x === v.clJson.trim() || x === v.partsShort || x === v.shortcut || /^[/<~]/.test(x) || v.partItems.some((q) => q.sub === x) || x === v.fxLine.trim()) return; if (x.split(/\s+/).length > 8 || /[a-z]{2}\.(\s|$)/.test(x)) SENT.add(tag + ': ' + x.slice(0, 90)); }); }
const LINKS = { inspect: 0, prep: 0 }, MARKS = new Set();
const NB = ['Network diagnostics', 'Posteriors', 'Embeddings'], NBSEEN = new Set();   // D-238 (V9.3): the results' three layouts

// ================================================================= H: the first page, the logo
let c = new M.Component({});
let r = R(c, 'first page');
// D-249 (V18.10): the opening is ONE root with ONE background canvas (page-bg) from the first frame; the page comes in under it
{ const allowed = new Set(['kitCommit', 'splashOn', 'palClass', 'setLogo', 'setWord', 'skip', 'appOn', 'setRoot', 'setPageBg', 'skipVis']);
  const extra = [...r.info.holes].filter((h) => !allowed.has(h));
  need(extra.length === 0, 'H: the first page renders only the logo over the background, extra holes ' + JSON.stringify(extra.slice(0, 10)));
  need(r.info.tours.size === 0 && r.info.texts.join('|') === 'sbitool|Skip', 'H: the first page shows the name and Skip only: ' + r.info.texts.join('|'));
  need(r.v.splashOn && !r.v.appOn && r.info.ids.has('page-bg'), 'H: the interface is not rendered with the logo; the background canvas is, from the first frame');
  const ev = r.info.events.map((q) => q.h); need(ev.length > 0 && ev.every((h) => h === 'skip'), 'H: the first page has no click-to-advance, only Skip: ' + JSON.stringify(ev));
  need(!('logoEnding' in M.props), 'H: Main.dc.html has no prop logoEnding'); }
// the logo's data: four forms of equal counts, each assignment a permutation
const LG = new Function('DCLogic', M.code + '\nreturn LOGO;')(DCLogic);
const isPerm = (p, N) => p.length === N && new Set(p).size === N && p.every((x) => Number.isInteger(x) && x >= 0 && x < N);
{ const D = LG, n = D.net;
  need(D.K === 4 && D.A.length === 4 && D.B.length === 4 && D.A.every((s) => s.length === 2 * D.N) && D.B.every((s) => s.length === 2 * D.N), 'H: four forms of ' + D.N + ' points each');
  need(D.perm.length === 4 && D.perm.every((p) => isPerm(p, D.N)), 'H: every assignment (the loop included) is a permutation');
  need(isPerm(n.map, D.N) && D.perm[3].every((j, i) => j === n.map[D.perm[2][i]]), 'H: the posterior\'s assignment is the network -> posterior map, itself a permutation');
  const sub = new Set(n.sub); need(n.sub.length === n.nt && n.map.slice(n.ns).every((j) => sub.has(j)) && n.sub.every((j, q) => j === q * (D.N / n.nt)), 'H: the travellers go to every ' + (D.N / n.nt) + 'th slot of the posterior\'s lattice');
  need(D.perm[0].every((x, i) => x === i), 'H: the first form keeps its order');
  need(D.cost.every((x, i) => i === 0 || x <= D.cost[i - 1] + 1e-6), 'H: the assignment cost never rises');
  need([0, 1, 3].every((k) => D.dly[k].every((x, i) => x >= -1e-9 && x + D.dur[k][i] <= D.move + 2e-3)), 'H: every point lands within its move');
  need(!('ending' in D) && !('w' in D) && D.hold.length === 4, 'H: no ending'); }
// the optimal assignments: no exchange of two points' slots lowers the cost each was optimised for (a necessary condition)
{ const c0 = new M.Component({}), Dd = c0._lgD(), K = Dd.K, N = Dd.N, n = Dd.net; let worse = 0, tried = 0;
  const pair = (d) => { for (let i = 0; i < N; i += 3) for (let j = i + 1; j < N; j += 5) { tried++; if (d(i, j) + d(j, i) < d(i, i) + d(j, j) - 0.05) worse++; } };
  const P0 = Dd._PB[0], A1 = Dd._PA[1], B1 = Dd._PB[1], A2 = Dd._PA[2], post = (j) => [Dd.A[3][2 * j], Dd.A[3][2 * j + 1]];
  const d2 = (ax, ay, bx, by) => (ax - bx) ** 2 + (ay - by) ** 2;
  pair((p, q) => d2(P0[2 * p], P0[2 * p + 1], A1[2 * q], A1[2 * q + 1]) + d2(B1[2 * q], B1[2 * q + 1], A2[2 * p], A2[2 * p + 1]));
  pair((p, q) => { const pq = post(n.map[Dd.perm[2][q]]); return d2(B1[2 * p], B1[2 * p + 1], A2[2 * q], A2[2 * q + 1]) + d2(pq[0], pq[1], Dd.A[0][2 * p], Dd.A[0][2 * p + 1]); });
  let wm = 0; const ex = (j) => j >= n.ns ? [n.q[j - n.ns][14] - n.X, n.q[j - n.ns][15]] : [Dd.A[2][2 * j] - n.X, Dd.A[2][2 * j + 1]];   // exits and nodes, shifted by the pan
  for (let i = n.ns; i < N; i++) for (let j = i + 1; j < N; j++) { const ei = ex(i), ej = ex(j), pi = post(n.map[i]), pj = post(n.map[j]);
    if (d2(...ei, ...pj) + d2(...ej, ...pi) < d2(...ei, ...pi) + d2(...ej, ...pj) - 0.05) wm++; }
  need(worse === 0 && wm === 0, 'H: no exchange of two points lowers an assignment\'s cost (' + worse + ' of ' + tried + ' pairs in the loop, ' + wm + ' among the travellers\' targets; the structure\'s slots follow the fill instead; tolerance 0.05, the rounding)'); }
// the motion
{ const D = c._lgD(), n = D.net, N = D.N, T = D._T;
  for (const k of [0, 1, 2, 3]) { const p = c._lgAt(D, D._t0[k] + 0.01); let dev = 0;
    for (let i = 0; i < N; i++) if (k !== 2 || D.perm[2][i] < n.ns) dev = Math.max(dev, Math.abs(p.x[i] - D._PA[k][2 * i]), Math.abs(p.y[i] - D._PA[k][2 * i + 1]));
    need(dev <= D.drift * 1.5 + 1e-6, 'H: form ' + k + (k === 2 ? ' (its structure)' : '') + ' complete at its start (offset ' + dev.toFixed(3) + ')'); }
  const a = c._lgAt(D, 0), b = c._lgAt(D, T - 1e-9); let dd = 0; for (let i = 0; i < N; i++) dd = Math.max(dd, Math.abs(a.x[i] - b.x[i]));
  need(dd < 1e-3, 'H: the last frame is the first');
  // (1) every VISIBLE point's position, velocity and acceleration continuous over the whole loop (the rule: continuity is
  // required wherever a point's opacity is > 0 at every sample of the stencil; a point may jump only while its opacity is
  // exactly 0); sampled every dt and every dt/2, each point's largest step of position, velocity and acceleration must
  // halve with the step (a jump would not); opacity continuous for every point
  const sweep = (dt) => { const mp = new Float64Array(N), mv = new Float64Array(N), ma = new Float64Array(N), mc = new Float64Array(N), mo = new Float64Array(N);
    let X = [], Y = [], V = [], Mc = null, vmax = 0, amax = 0, jmax = 0, jumpsVisible = 0, jumps = 0;
    for (let q = 0; q * dt <= T + 3 * dt; q++) { const p = c._lgAt(D, q * dt); X.push(p.x); Y.push(p.y); V.push(p.vis); if (X.length > 4) { X.shift(); Y.shift(); V.shift(); }
      if (Mc) for (let i = 0; i < N; i++) { if (p.vis[i] > 0 && V[V.length - 2][i] > 0) mc[i] = Math.max(mc[i], Math.abs(p.m[i] - Mc[i])); mo[i] = Math.max(mo[i], Math.abs(p.vis[i] - V[V.length - 2][i])); } Mc = p.m;
      if (X.length >= 2) { const L = X.length - 1; for (let i = 0; i < N; i++) if (Math.hypot(X[L][i] - X[L - 1][i], Y[L][i] - Y[L - 1][i]) > 500 * dt) { jumps++; if (V[L - 1][i] !== 0 || V[L][i] > 1e-6) jumpsVisible++; } }
      if (X.length === 4) for (let i = 0; i < N; i++) { if (!(V[0][i] > 0 && V[1][i] > 0 && V[2][i] > 0 && V[3][i] > 0)) continue;
        const dx1 = X[1][i] - X[0][i], dy1 = Y[1][i] - Y[0][i], dx2 = X[2][i] - X[1][i], dy2 = Y[2][i] - Y[1][i], dx3 = X[3][i] - X[2][i], dy3 = Y[3][i] - Y[2][i];
        const sp = Math.hypot(dx1, dy1), av = Math.hypot(dx2 - dx1, dy2 - dy1), aj = Math.hypot(dx3 - 2 * dx2 + dx1, dy3 - 2 * dy2 + dy1);
        mp[i] = Math.max(mp[i], sp); mv[i] = Math.max(mv[i], av / dt); ma[i] = Math.max(ma[i], aj / dt / dt);
        vmax = Math.max(vmax, sp / dt); amax = Math.max(amax, av / dt / dt); jmax = Math.max(jmax, aj / dt / dt / dt); } }
    return { mp, mv, ma, mc, mo, vmax, amax, jmax, jumps, jumpsVisible }; };
  const S1 = sweep(1e-3), S2 = sweep(5e-4); let rp = 9, rv = 9, ra = 9, mcm = 0;
  let mom = 0; for (let i = 0; i < N; i++) { rp = Math.min(rp, S1.mp[i] / S2.mp[i]); rv = Math.min(rv, S1.mv[i] / S2.mv[i]); ra = Math.min(ra, S1.ma[i] / S2.ma[i]); mcm = Math.max(mcm, S2.mc[i]); mom = Math.max(mom, S2.mo[i]); }
  need(mom < 0.02, 'H: every point\'s opacity is continuous: largest change in 0.5 ms ' + mom.toFixed(4) + ' (< 0.02)');
  need(S1.jumps > 0 && S2.jumps > 0 && S1.jumpsVisible === 0 && S2.jumpsVisible === 0, 'H: a point jumps only while invisible: ' + S2.jumps + ' jumps (steps faster than 500 units/s), ' + S2.jumpsVisible + ' of them not at opacity exactly 0 before (and < 1e-6 one step after)');
  need(rp > 1.8 && rv > 1.8 && ra > 1.8, 'H: position, velocity and acceleration continuous for every visible point (each one\'s largest step shrinks by at least ' + Math.min(rp, rv, ra).toFixed(2) + 'x when the step halves; required > 1.8)');
  need(S2.vmax < 160 && S2.amax < 2000, 'H: bounded speed ' + S2.vmax.toFixed(1) + ' units/s, acceleration ' + S2.amax.toFixed(0) + ' units/s^2, jerk ' + S2.jmax.toFixed(0) + ' units/s^3 (units of the 100-unit square)');
  need(mcm < 0.02, 'H: the colours change smoothly: largest change of a point\'s colour mix in 0.5 ms ' + mcm.toFixed(4) + ' (< 0.02)');
  // (2) at every phase boundary of every point, the one-sided velocities and accelerations agree
  const TB = new Set([n.tin, n.tout, n.pan0, n.pan1, D._t0[1], D._t0[3], D._t0[1] + D.hold[1], D._t0[3] + D.hold[3], D.hold[0]]);
  for (let i = 0; i < N; i++) { const j = D.perm[2][i];
    [0, 1, 3].forEach((k) => { if (k !== 1) TB.add(D._t0[k] + D.hold[k] + D.dly[k][i] + D.dur[k][i]); TB.add(D._t0[k] + D.hold[k] + D.dly[k][i]); });
    TB.add(n.tin + D.dly[1][i] + D.dur[1][i]);
    if (j >= n.ns) { const t = j - n.ns; for (let z = 0; z <= 7; z++) TB.add(n.ts[t] + z * n.H); TB.add(n._tl[t]); } else { TB.add(n.fin[i]); TB.add(n.fin[i] + n.fd); } }
  [n.ex0, n.ex0 + n.ta2].forEach((x) => TB.add(x));
  const h = 1e-5; let jv = 0, ja = 0, jp = 0, jm = 0, nb = 0;
  [...TB].filter((tb) => tb > 2 * h && tb < T - 2 * h).forEach((tb) => { nb++; const P = [-2, -1, 0, 1, 2].map((o) => c._lgAt(D, tb + o * h));
    for (let i = 0; i < N; i++) { if (!P.every((p) => p.vis[i] > 0)) continue; const X = P.map((p) => p.x[i]), Y = P.map((p) => p.y[i]);
      jp = Math.max(jp, Math.hypot(X[3] - X[2], Y[3] - Y[2]), Math.hypot(X[2] - X[1], Y[2] - Y[1]));
      jv = Math.max(jv, Math.hypot((X[4] - X[3]) - (X[1] - X[0]), (Y[4] - Y[3]) - (Y[1] - Y[0])) / h);
      ja = Math.max(ja, Math.hypot((X[4] - 2 * X[3] + X[2]) - (X[2] - 2 * X[1] + X[0]), (Y[4] - 2 * Y[3] + Y[2]) - (Y[2] - 2 * Y[1] + Y[0])) / h / h);
      jm = Math.max(jm, Math.abs(P[3].m[i] - P[1].m[i]), Math.abs(P[3].tint[i] - P[1].tint[i]), Math.abs(P[3].vis[i] - P[1].vis[i])); } });
  need(jp < 2e-3 && jv < 0.05 && ja < 2 && jm < 1e-3, 'H: at all ' + nb + ' phase boundaries, for every visible point: no jump in position (' + jp.toExponential(1) + ' units in 10 us; bound 2e-3), velocity (' + jv.toExponential(1) + ' units/s; bound 0.05), acceleration (' + ja.toExponential(1) + ' units/s^2; bound 2) or colour and opacity (' + jm.toExponential(1) + '; bound 1e-3)');
  // (3) the pass: in step, smooth, never at rest from the first pulse to the landing, onward to the right in the structure's frame
  const q = [0, 0], tP = Math.min(...n.ts), tE = n.p0 + 7 * n.H + n.Hp + 0.06; let spread = 0;
  for (let z = 0; z <= 400; z++) { const t = tP + (tE - tP) * z / 400; let lo = 9, hi = -1;
    for (let tt = 0; tt < n.nt; tt++) { const sg = t < n.ts[tt] ? 0 : c._lgSig(D, t - n.ts[tt]); lo = Math.min(lo, sg); hi = Math.max(hi, sg); } spread = Math.max(spread, hi - lo); }
  need(spread <= 1, 'H: the pass is in step: at every sampled time all travellers are within ' + spread.toFixed(3) + ' of a stage of each other (bound 1)');
  const wpos = (i, t) => { const p = c._lgAt(D, t); return [p.x[i], p.y[i], p.pan]; };
  let zero = 0, back = 0, vmin = 1e9, vdip = 1e9, exitR = 0;
  for (let i = 0; i < N; i++) { const j = D.perm[2][i]; if (j < n.ns) continue; const tt = j - n.ns, t1 = n.ts[tt], t2 = n._tl[tt]; let xp = -1e9;
    for (let u = t1 + 2e-3; u < t2 - 2e-3; u += 5e-3) { const pa = c._lgAt(D, u - 1e-5), pb = c._lgAt(D, u + 1e-5), v = Math.hypot(pb.x[i] - pa.x[i] - (pb.pan - pa.pan), pb.y[i] - pa.y[i]) / 2e-5;
      if (!(v > 0)) zero++; vmin = Math.min(vmin, v); if (u > t1 + n.H && u < t1 + 7 * n.H) vdip = Math.min(vdip, v);
      const xs = (pa.x[i] + pb.x[i]) / 2 - (pa.pan + pb.pan) / 2; if (xs < xp - 1e-9) back++; xp = xs; }
    if (D._PA[3][2 * i] + n.X > n.q[tt][14]) exitR++; }
  need(zero === 0 && back === 0 && exitR === n.nt, 'H: every traveller, from its first pulse to its landing, never at rest (' + zero + ') and never going back in x in the structure\'s frame (' + back + '); all ' + exitR + ' exit to the right of the output column');
  need(vdip > 2, 'H: inside the network the travellers\' speed (in the structure\'s frame) dips at each node but stays above ' + vdip.toFixed(2) + ' units/s (bound 2); over the whole trip, away from its two ends, above ' + vmin.toExponential(1));
  // (4) the structure: exactly still from its arrival to the pan; from the pan to its reappearance it moves, while visible,
  // only by the structure's one rigid, horizontal, monotone translation (_lgSlide); it vanishes off the left edge and is
  // invisible (opacity exactly 0) when it is put on its slot; then it fades in there, densest slots first
  let moved = 0, gap = 1e9, offR = 0, monoS = 0, notGone = 0, seenFade = 0;
  for (let i = 0; i < N; i++) { if (D.perm[2][i] >= n.ns) continue; const t1 = n.tin + D.dly[1][i] + D.dur[1][i]; gap = Math.min(gap, n.pan0 - t1);
    const p0 = c._lgAt(D, t1 + 1e-9); for (let z = 1; z <= 12; z++) { const p = c._lgAt(D, t1 + (n.pan0 - t1) * z / 12 - 1e-9); if (p.x[i] !== p0.x[i] || p.y[i] !== p0.y[i]) { moved++; break; } } }
  const nodeX = (i) => D._PA[2][2 * i], nodeY = (i) => D._PA[2][2 * i + 1];
  let lastS = 0;
  for (let z = 0; z <= 300; z++) { const t = n.pan0 + (n.F0 + n.Fs - n.pan0) * z / 300, p = c._lgAt(D, t), S = c._lgSlide(D, t);
    if (S > lastS + 1e-12) monoS++; lastS = S;
    for (let i = 0; i < N; i++) { if (D.perm[2][i] >= n.ns || t >= n.fin[i] || !(p.vis[i] > 0)) continue; seenFade++;
      if (Math.abs(p.x[i] - nodeX(i) - S) > 1e-9 || p.y[i] !== nodeY(i)) offR++; } }
  for (let i = 0; i < N; i++) { if (D.perm[2][i] >= n.ns) continue; const pb = c._lgAt(D, n.fin[i] - 1e-9), pa = c._lgAt(D, n.fin[i] + 1e-9);
    if (pb.vis[i] !== 0 || pa.vis[i] > 1e-6 || pb.x[i] > n.xf1 + 1e-9) notGone++; }
  need(moved === 0 && gap > 2, 'H: every structure point is exactly still from its arrival to the pan (shortest ' + gap.toFixed(2) + ' s; ' + moved + ' moved)');
  need(offR === 0 && monoS === 0 && seenFade > 0, 'H: from the pan to its reappearance, every visible structure point moves only by the one rigid, horizontal, monotone slide of the structure (' + offR + ' of ' + seenFade + ' samples off, ' + monoS + ' reversals)');
  const sEnd = c._lgSlide(D, n.F0 + n.Fs); need(Math.abs(c._lgSlide(D, n.pan1) - (-n.X - n.V2 * (n.pan1 - n.ex0 - n.ta2 / 2))) < 1e-9 && Math.abs(c._lgPan(D, n.pan1) + n.X) < 1e-12,
    'H: the pan is unchanged (' + n.X + ' units by ' + n.pan1 + ' s) and the structure slides on, ' + (-sEnd).toFixed(1) + ' units in all');
  need(notGone === 0, 'H: every structure point has left the square and is invisible (opacity exactly 0) at the instant it is put on its slot; it fades in from 0');
  const sp2 = []; for (let i = 0; i < N; i++) if (D.perm[2][i] < n.ns) sp2.push([n.r2[D.perm[3][i]], n.fin[i]]);
  sp2.sort((u, w) => u[0] - w[0]); let disorder = 0; for (let z = 1; z < sp2.length; z++) if (sp2[z][1] < sp2[z - 1][1]) disorder++;
  need(disorder === 0 && sp2.length === n.ns, 'H: the fill follows the posterior\'s density: fade-ins start in the order of a^2 + b^2 of the slots, densest first (' + disorder + ' out of order), from ' + n.F0 + ' to ' + (n.F0 + n.Fs).toFixed(2) + ' s, each over ' + n.fd + ' s');
  // (5) projected: at the end of the projection the coloured points form the posterior at its own place, the centre
  const tL = n.pan1, pL = c._lgAt(D, tL); const box = (xs, ys) => [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const tx = [], ty = [], ax = [], ay = []; let onSlot = 0;
  for (let i = 0; i < N; i++) if (D.perm[2][i] >= n.ns) { tx.push(pL.x[i]); ty.push(pL.y[i]); if (Math.abs(pL.x[i] - D._PA[3][2 * i]) < 1e-9 && Math.abs(pL.y[i] - D._PA[3][2 * i + 1]) < 1e-9) onSlot++; }
  for (let j = 0; j < N; j++) { ax.push(D.A[3][2 * j]); ay.push(D.A[3][2 * j + 1]); }
  const bt = box(tx, ty), bp = box(ax, ay), mean = (v) => v.reduce((u, w) => u + w, 0) / v.length;
  const db = Math.max(...bt.map((v, z) => Math.abs(v - bp[z]))), dm = Math.hypot(mean(tx) - mean(ax), mean(ty) - mean(ay));
  need(db < 3 && dm < 1.5 && onSlot === n.nt, 'H: at the projection\'s end (' + tL.toFixed(2) + ' s) the coloured points stand on their slots of the posterior form (' + onSlot + ' of ' + n.nt + '): bounding box within ' + db.toFixed(2) + ' units of the posterior\'s (bound 3), mean within ' + dm.toFixed(2) + ' (bound 1.5)');
  const pO = c._lgAt(D, n.tout - 1e-9); let offE = 0, dim = 0; for (let i = 0; i < N; i++) { offE = Math.max(offE, Math.hypot(pO.x[i] - D._PA[3][2 * i], pO.y[i] - D._PA[3][2 * i + 1])); if (pO.vis[i] !== 1 || pO.sz[i] !== 1) dim++; }
  need(dim === 0, 'H: at the posterior\'s moment all 512 points have full opacity and size (' + dim + ' not)');
  need(offE <= D.drift * Math.SQRT2 + 1e-6, 'H: at the posterior\'s moment every point is on its slot of the posterior form, up to the drift (' + offE.toFixed(3) + ' <= ' + (D.drift * Math.SQRT2).toFixed(3) + ')');
  let early = 0; for (let z = 0; z <= 200; z++) { const t = n.tin + (n.tout - n.tin) * z / 200, p = c._lgAt(D, t);
    for (let i = 0; i < N; i++) { const j = D.perm[2][i]; if (j >= n.ns && t >= n.ts[j - n.ns] && t < n._tl[j - n.ns] && p.m[i] !== 1) early++; } }
  need(early === 0, 'H: every traveller is in the accent from its start until it has landed (' + early + ' samples not)');
  let rest = 1e9, tRest = 0; for (let z = 0; z <= 600; z++) { const t = Math.min(...n.ts) + (n.tout - 1e-3 - Math.min(...n.ts)) * z / 600, p1 = c._lgAt(D, t), p2 = c._lgAt(D, t + 1e-3);
    let mx = 0; for (let i = 0; i < N; i++) { const vv = Math.max(p1.vis[i], p2.vis[i]); if (vv > 0) mx = Math.max(mx, Math.hypot(p2.x[i] - p1.x[i], p2.y[i] - p1.y[i]) / 1e-3, 20 * Math.abs(p2.vis[i] - p1.vis[i]) / 1e-3); }
    if (mx < rest) { rest = mx; tRest = t; } }
  need(rest > 1, 'H: from the start of the pass to the posterior something visible is always changing: max over visible points of speed and 20 x opacity rate never below ' + rest.toFixed(2) + ' (units/s; bound 1; slowest at ' + tRest.toFixed(2) + ' s)');
  // the still frame: the structure in place, the travellers each on one node, every node stage lit
  const k = n.k, st = c._lgStill(D), lit = new Set(); let off = 0;
  for (let i = 0; i < N; i++) { const j = D.perm[k][i];
    if (j >= n.ns) { const t = j - n.ns, s = n.still[t]; if (st.x[i] !== n.q[t][2 * s] || st.y[i] !== n.q[t][2 * s + 1] || s > 7) off++; lit.add(s); }
    else if (st.x[i] !== D._PA[k][2 * i] || st.y[i] !== D._PA[k][2 * i + 1]) off++; }
  need(off === 0 && lit.size === 8, 'H: the still frame: structure in place, travellers along the path on all ' + lit.size + ' stages');
  console.log('logo: loop ' + T.toFixed(2) + ' s; network phase ' + n.tin + '-' + n.tout + ' s; travellers start ' + Math.min(...n.ts).toFixed(2) + '-' + Math.max(...n.ts).toFixed(2)
    + ' s, land ' + Math.min(...n._tl).toFixed(2) + '-' + Math.max(...n._tl).toFixed(2) + ' s; pan ' + n.pan0 + '-' + n.pan1 + ' s by ' + n.X + ' units; structure slides on from ' + n.ex0 + ' s; fill ' + n.F0 + '-' + (n.F0 + n.Fs + n.fd).toFixed(2)
    + ' s; max speed ' + S2.vmax.toFixed(1) + ' units/s, min speed in the network ' + vdip.toFixed(1) + ' units/s'); }
// D-249 (V18.10): the sequence on one clock -- the logo until its points leave, the absorption into the wave, the page fading in
// while the background racks to blur, the page in use; ONE canvas throughout; Skip, a key; nothing left running; still frames
const noopCtx = () => new Proxy({ arcs: 0 }, { get: (o, k) => (k in o ? o[k] : k === 'arc' ? () => { o.arcs++; } : () => {}), set: (o, k, v2) => { o[k] = v2; return true; } });
const rectOf = (l, tp, w, h) => () => ({ left: l, top: tp, width: w, height: h, right: l + w, bottom: tp + h });
function openingRig() { const x = new M.Component({}); x.setState({}); const v = x.renderVals(), lctx = noopCtx();
  const bg = { clientWidth: 1440, clientHeight: 900, width: 0, height: 0, style: {}, getContext: noopCtx, getBoundingClientRect: rectOf(0, 0, 1440, 900) };
  const lg = { clientWidth: 520, width: 0, height: 0, style: {}, getContext: () => lctx, getBoundingClientRect: rectOf(460, 120, 520, 520) };
  const wd = { style: {}, getBoundingClientRect: rectOf(640, 660, 160, 48) };
  v.setPageBg(bg); v.setWord(wd); v.setLogo(lg); return { x, bg, lg, wd, lctx }; }
const runS = (sec) => runFrames(Math.round(sec * 30));
{ const { x, bg, lg, wd, lctx } = openingRig(); const h0 = x._bg; let quietAfter = 0;
  need(!!h0 && x._tPage > 12.2 && x._tDone === x._tPage + 1 && RAF.size === 1 && (LISTEN.win.keydown || new Set()).size === 1, 'V18.10: the sequence starts: the waves mounted on page-bg, the absorption planned (page at ' + (x._tPage || 0).toFixed(2) + ' s), one frame loop, a key listener');
  runS(10); need(lctx.arcs >= 512 * 250 && lg.style.visibility === 'visible' && wd.style.opacity === '1' && !x.state.seqPage && h0.options().hidden === true && !(h0.options().quiet || []).length && h0.plan().assemble === true && h0.plan().way === 'source' && h0.plan().limited === true && h0.plan().travelling + 512 === 8000,
    'D-282: stage 1: the logo plays plain on the page\'s ground (the waves hidden, no quiet zone); then 8000 dots travel, emitted from the logo\'s points, the rest with the blur (' + lctx.arcs + ' points drawn)');
  runS(2.6); need(lg.style.visibility === 'hidden' && +wd.style.opacity < 1, 'D-280: from the assembly\'s start the page hides its logo canvas (its points fly on in the waves\' canvas) and fades the word (' + wd.style.opacity + ')');
  const sq = h0.setQuiet; h0.setQuiet = (q) => { quietAfter++; sq(q); };
  document.hidden = true; runS(0.2); need(RAF.size === 0, 'V18.10: a hidden page stops the loop'); document.hidden = false; (LISTEN.doc.visibilitychange || new Set()).forEach((f) => f());
  runS(Math.max(0, x._tPage - x._seqS()) + 0.4); need(x.state.seqPage && x.state.pageU > 0 && x.state.pageU < 1 && render(TOK, x.renderVals()).ids.has('page-bg') && x.renderVals().skipVis === 'hidden', 'V18.4: the page fades in over the same background, Skip gone so that it covers nothing of the top bar (' + x.state.pageU + ')');
  runS(1.2); const rv = render(TOK, x.renderVals());
  need(x.state.entered && x._bg === h0 && rv.ids.has('page-bg') && !rv.ids.has('flow-bg') && RAF.size === 0 && !((LISTEN.win.keydown) || new Set()).size, 'V18.10: the page in use, on the SAME canvas and handle; the loop stopped; the key listener removed');
  need(h0.plan().end <= x._seqS() && quietAfter === 0, 'D-280: after the transition the assembly has ended (the whole pattern stands) and the page sets no quiet zone');
  x.componentWillUnmount(); }
{ const a = openingRig(); runS(2); [...LISTEN.win.keydown][0](); need(a.x.state.entered && RAF.size === 0 && a.x._seqS() > a.x._tDone, 'V18.10: any key ends the opening at once (the waves at the sequence\'s end)'); a.x.componentWillUnmount(); LISTEN.win.keydown = new Set();
  const b = openingRig(); runS(1); b.x.renderVals().skip({ stopPropagation() {} }); need(b.x.state.entered && RAF.size === 0, 'V18.10: Skip opens the page');
  const h1 = b.x._bg; b.x.renderVals().replay(); const lg2 = { clientWidth: 520, width: 0, height: 0, style: {}, getContext: noopCtx, getBoundingClientRect: rectOf(460, 120, 520, 520) };
  b.x.renderVals().setLogo(lg2); need(!b.x.state.entered && b.x._bg === h1 && b.x._seqS() < 0.1 && RAF.size === 1, 'V18.10: "Play the opening logo again" replays the whole sequence on the same canvas'); b.x.componentWillUnmount(); LISTEN.win.keydown = new Set();
  const c5 = openingRig(); runS(0.5); const stale = [...RAF.values()]; c5.x.componentWillUnmount(); need(RAF.size === 0, 'V18.10: unmount cancels the frame'); stale.forEach((f) => f(now + 40)); need(RAF.size === 0, 'V18.10: a stale frame after unmount schedules nothing');
  window.calm = true; const c7 = openingRig(); runS(1); const arcs1 = c7.lctx.arcs; runS(1);
  need(arcs1 > 0 && c7.lctx.arcs === arcs1 && c7.x._bg.options().motion !== undefined, 'V18.7: reduced motion: the logo one still frame (' + arcs1 + ' points), the module cross-fades'); c7.x.componentWillUnmount(); window.calm = false; LISTEN.win.keydown = new Set();
  const c8 = openingRig(); c8.x.setState({ motion: false }); c8.x.componentDidUpdate(); need(c8.x._bg.options().motion === false, 'V18.7: Motion off reaches the waves (a still instant, cross-fades)'); c8.x.componentWillUnmount(); LISTEN.win.keydown = new Set();
  const c9 = openingRig(); c9.x.setState({ wvar: 'B' }); c9.x.componentDidUpdate(); need(c9.x._bg.options().version === 'A' && !('wvars' in c9.x.renderVals()), 'D-280: variant A only: no choice of the opening\'s waves'); c9.x.componentWillUnmount(); LISTEN.win.keydown = new Set(); }
// the Logo frame itself: it just plays (no range input, no pause, no dots, no click), loops, stops on unmount
{ const LF = load(DIR + '/Logo.dc.html'), LT = parse(LF.markup);
  need(!('logoEnding' in LF.props), 'H: Logo.dc.html has no prop logoEnding');
  need(!/<input\b/i.test(LF.markup) && !/type="range"/i.test(LF.markup) && !/<button\b/i.test(LF.markup) && !/Pause|Play\b/.test(LF.markup) && !/\bon[A-Z]\w*=/.test(LF.markup), 'H: Logo.dc.html: no range input, no pause control, no click handler');
  const lc = new LF.Component({}); let lv = lc.renderVals(); const li = render(LT, lv); resolve(li, 'Logo');
  need(li.events.length === 0 && li.inputs === 0, 'H: Logo: no controls rendered');
  const LD = lc._lgD(); need(LD.K === 4 && LD.net && LD.net.nt === LG.net.nt, 'H: Logo: the same four forms');
  const cv = stubCanvas(); lv.setCv(cv); runFrames(120); need(lc._lgClock > 3.5 && cv.calls.arc >= 512 * 119, 'H: Logo plays (' + lc._lgClock.toFixed(2) + ' s)');
  for (let i = 0; i < 600; i++) runFrames(1); need(RAF.size === 1 && lc._lgClock < LD._T, 'H: Logo loops (' + lc._lgClock.toFixed(2) + ' s of ' + LD._T.toFixed(2) + ')');
  lc.componentWillUnmount(); need(RAF.size === 0, 'H: Logo stops on unmount'); RAF.clear();
  window.calm = true; const lc2 = new LF.Component({}); const cv2 = stubCanvas(); lc2.renderVals().setCv(cv2);
  need(RAF.size === 0 && cv2.calls.arc === 512, 'H: Logo: reduced motion renders one still frame'); window.calm = false; lc2.componentWillUnmount(); }

// ================================================================= every state: layers, workflows, steps, sources, routes, panels
c = new M.Component({}); c.setState({ entered: true });
// D-232 (V3.2, V3.3): four workflows; "Infer from a recording" and "Preprocess and infer" are one; Processing is one step
const WFS = ['infer', 'full', 'diag', 'prepro'], LAYERS = ['guided', 'standard', 'expert', 'author'];
const STEPS = { infer: 3, full: 6, diag: 3, prepro: 1 };   // D-236 (V6.4): the full pipeline without its search step
// D-240 (V11.1): the circles 1.8 times the former 60 px; the substeps' dots (12 px) with them; the growth on hover 1.16 to 1.2
// D-242 (V16.1): the dots are 28 px, large enough for their 17-px icons, on the GROWN circle's outline
const DIAM0 = 60, DIAMC = 1.8 * DIAM0, RADC = DIAMC / 2, DOTC = 28;
const GONE = ['Load', 'Recording', 'Regions', 'Preprocessing', 'Optimisation', 'Training', 'Model', 'Inference', 'Posterior'], CODES = ['done', 'attn', 'blocked', 'todo'];
let states = 0;
const UNION = {};
function checkStates(v, tag, wf) {
  const labels = v.flow.map((f) => f.label);
  need(!labels.some((l) => GONE.indexOf(l) >= 0), tag + ': no Load, Recording, Regions or Preprocessing step (V3.2): ' + labels.join(','));
  need(wf === 'diag' || labels[0] === 'Processing', tag + ': the workflow starts with the one Processing step (V3.2)');
  v.flow.forEach((f) => { UNION[wf] = UNION[wf] || new Set(); UNION[wf].add(f.st);
    need(CODES.indexOf(f.st) >= 0 && typeof f.stReason === 'string' && f.stReason.length > 8 && !/\n/.test(f.stReason), tag + ': step ' + f.label + ' has a state and a one-line reason');
    need(f.aria.indexOf(f.stReason) >= 0 && f.aria.toLowerCase().indexOf(f.stWord.toLowerCase()) >= 0 && f.tip.indexOf(f.stReason) >= 0, tag + ': ' + f.label + ': the state and its reason are in the name and the title');
    need(typeof f.enter === 'function' && typeof f.leave === 'function', tag + ': ' + f.label + ': hover and focus handlers');
    if (f.st === 'blocked') { const by = f.stWord.replace(/^Blocked by /, ''); need(labels.indexOf(by) >= 0 && by !== f.label, tag + ': ' + f.label + ' is blocked by a step of its workflow, named (' + f.stWord + ')'); }
    // D-242 (GD9): the mark tells the state by its colour alone: no glyph, no dash
    need(!('glyph' in f) && !('bBd' in f) && f.bBg === 'var(--st-' + f.st + ')', tag + ': ' + f.label + ': its mark is the state\'s colour alone (' + f.bBg + ')');
    // D-236 (V6.3): its substeps -- 2 to 6, equally spaced from the top clockwise, each in the steps' own code; the step's state by the rule
    const sb = f.subs, n = sb.length, lg = {}; v.stLegend.forEach((q, i) => { lg[CODES[i]] = q; });
    need(n >= 2 && n <= 6 && sb.every((q) => CODES.indexOf(q.st) >= 0 && q.name.length > 1 && q.name.length <= 20), tag + ': ' + f.label + ': 2 to 6 substeps with brief names (' + n + ')');
    need(sb.every((q, j) => Math.abs(q.ang - 360 * j / n) < 1e-9), tag + ': ' + f.label + ': the dots equally spaced from the top, clockwise');
    need(sb.every((q, j) => { const th = (q.ang - 90) * Math.PI / 180, R2 = RADC * f.sc; return Math.abs(parseFloat(q.x) - (RADC + R2 * Math.cos(th) - DOTC / 2)) < 0.01 && Math.abs(parseFloat(q.y) - (RADC + R2 * Math.sin(th) - DOTC / 2)) < 0.01; }),
      tag + ': ' + f.label + ': each dot on the (grown) circle\'s outline at its angle');
    need(sb.every((q) => q.bBg === lg[q.st].bBg && q.bFg === lg[q.st].bFg && !('glyph' in q)), tag + ': ' + f.label + ': each dot in its state\'s colour, as the steps\' own mark (GD9)');
    // D-242 (V16.1): every substep has its own icon; no two of one step share one
    need(sb.every((q) => q.iconOn && q.icon.length > 10) && new Set(sb.map((q) => q.icon)).size === n, tag + ': ' + f.label + ': every substep has an icon of its own (V16.1)');
    const rule = sb.every((q) => q.st === 'blocked') ? 'blocked' : sb.some((q) => q.st === 'attn') ? 'attn' : sb.every((q) => q.st === 'done') ? 'done' : 'todo';
    need(rule === f.st && f.st === f.stDef, tag + ': ' + f.label + ': the step\'s state follows from its substeps (' + f.st + ' / rule ' + rule + ' / reason\'s ' + f.stDef + ')');
    if (f.st === 'blocked') need(sb.every((q) => q.st === 'blocked'), tag + ': ' + f.label + ': a step that cannot start has its substeps blocked');
    SUBSEEN[f.label] = SUBSEEN[f.label] || new Set(); SUBSEEN[f.label].add(sb.map((q) => q.name).join(', ')); });
  need(!v.flow.some((f) => ['search', 'train', 'model', 'infer', 'post'].indexOf(f.key) >= 0), tag + ': no Optimisation, Training, Model, Inference or Posterior step (V6.4, V9.1)');
  const WANT = { infer: 'Processing,Results,Summary', full: 'Processing,Simulation,Architecture,Run,Results,Summary', diag: 'Architecture,Results,Summary', prepro: 'Processing' };
  need(labels.join() === WANT[wf], tag + ': the workflow\'s steps (V9.4): ' + labels.join());
  const rs = v.flow.filter((f) => f.key === 'results')[0];
  if (rs) { need(rs.subs.map((q) => q.name).join() === 'Embeddings,Posteriors,Network diagnostics' && rs.subs.every((q) => q.iconOn && q.icon.length > 10) && new Set(rs.subs.map((q) => q.icon)).size === 3,
      tag + ': Results has exactly three substeps, each with its own icon (V9.2)');
    const mr = wf === 'full' ? !!(c.state.pl || {}).model : !!(((c.state.loaded) || { model: true }).model || c.state.pfile);
    const pr = wf !== 'diag' && v.flow[0].st === 'done', B = (q) => q.st === 'blocked';
    need(B(rs.subs[2]) === !(mr || wf !== 'full') && B(rs.subs[1]) === !(mr && pr) && B(rs.subs[0]) === !(mr && pr), tag + ': the diagnostics need the networks, the posteriors and the embeddings a processed recording too (V9.2): ' + rs.subs.map((q) => q.st).join());
    need(rs.subs.every((q, j) => q.st === v.entRes[j].code && q.name === v.entRes[j].name), tag + ': V5.1: each dot tells the state of its entry'); }
}
const SUBSEEN = {};
for (const src of ['demo', 'synth']) for (const wf of WFS) for (const layer of LAYERS) {
  c.setState({ src, wf, layer, stage: 'flow', lay: {}, cfg: false, route: null, hov: null, xp: true });
  let v = R(c, [src, wf, layer, 'flow'].join('/')).v; states++;
  need(v.flow.length === STEPS[wf], 'workflow ' + wf + ' has ' + STEPS[wf] + ' steps (' + v.flow.length + ')');
  checkStates(v, [src, wf, layer].join('/'), wf);
  v.flow.forEach((f, i) => { c.renderVals().flow[i].enter(); const rh = R(c, [src, wf, layer, 'hover', f.label].join('/')); const g = rh.v.flow[i];
    need(g.subOn && rh.info.dots.length === f.subs.length && rh.info.dots.every((d, j) => d.st === f.subs[j].st && Math.abs(d.ang - f.subs[j].ang) < 1e-9)
      && rh.info.subRows.length === f.subs.length && f.subs.every((q) => rh.info.texts.includes(q.name)) && rh.v.flow.filter((h) => h.subOn).length === 1,
      [src, wf, layer].join('/') + ': hovering ' + f.label + ' draws its ' + f.subs.length + ' dots on the outline, in their states, and lists their names');
    need(g.sc >= 1.16 && g.sc <= 1.2 && g.markO === 0 && rh.info.texts.includes(f.stReason), [src, wf, layer].join('/') + ': ' + f.label + ' grows a little more than before (' + g.sc + '); its reason stays');
    need(g.size === DIAMC + 'px' && rh.v.geo.diam === DIAMC && parseFloat(g.bSize) === 24 && parseFloat(g.connW) === 1.8 * 24, [src, wf, layer].join('/') + ': ' + f.label + ': the circle 1.8 x 60 px, its mark and the connector with it (V11.1)');
    need(rh.info.ids.has('states-info') && rh.v.siBtnO === 0, [src, wf, layer].join('/') + ': while ' + f.label + ' is pointed at, the marks\' button keeps its place, transparent, under the reason');
    c.setState({ motion: false }); need(c.renderVals().flow[i].sc === 1, 'V6.3: no growth with Motion off'); c.setState({ motion: true });
    g.leave(); need(R(c, 'leave').info.dots.length === 0, [src, wf, layer].join('/') + ': leaving ' + f.label + ' hides the dots'); });
  v.flow.forEach((f, i) => { f.pick(); const tag = [src, wf, layer, i].join('/'); c.setState({ xp: false }); R(c, tag + ' explanations off'); states++; c.setState({ xp: true }); let rr = R(c, tag); states++;
    checkStates(rr.v, tag, wf);
    if (rr.v.dCfgBtn === 'block') { rr.v.openCfg(); rr = R(c, tag + ' settings'); rr.v.cfgItems.forEach((it) => { it.toggle(); R(c, tag + ' info'); }); rr.v.closeCfg(); }
    if (c.state.stage === 'run') for (const route of ['local', 'cluster']) for (const xp of [true, false]) for (const open of [false, true]) { c.setState({ route, xp, clOpen: open, fileOpen: open, evOpen: open }); R(c, tag + ' ' + route); states++; c.setState({ xp: true, clOpen: false, fileOpen: false, evOpen: false }); }
    // hover and focus show the step's reason: in the line under the flowchart (whole flow) or in the bubble under the dots
    rr.v.flow[i].enter(); const rh = R(c, tag + ' hover'); need(rh.v.hovOn && rh.v.hovReason === rh.v.flow[i].stReason && rh.v.hovCompact && rh.info.texts.includes(rh.v.flow[i].stReason),
      tag + ': hovering a dot shows its reason'); rh.v.flow[i].leave(); need(!c.renderVals().hovOn, tag + ': leaving it hides it');
    c.setState({ route: null }); });
}
// block V5: the entries follow the recording shown (the example's three; Explanations off, as at first)
for (const layer of LAYERS) for (const stage of ['proc', 'results']) for (const recSel of [0, 1, 2]) { const x = new M.Component({}); x.setState({ entered: true, src: 'demo', wf: 'infer', layer, stage, recSel }); checkStates(R(x, 'recording ' + recSel + ' ' + stage).v, 'recording ' + recSel, 'infer'); states++; }
// the workflows by name (V3.3): one "Infer from a recording", no "Preprocess and infer"
{ const wn = c.renderVals().workflows.map((w) => w.label); need(wn.filter((x) => x === 'Infer from a recording').length === 1 && wn.indexOf('Preprocess and infer') < 0 && wn.length === 4,
    'V3.3: the workflows are ' + wn.join(', ')); }
// the example states show all four (V3.1), in Infer from a recording and in the full pipeline
need(CODES.every((k) => UNION.full.has(k)), 'V3.1: the example states show done, needs attention, blocked and not started: ' + JSON.stringify(Object.keys(UNION).map((k) => k + ':' + [...UNION[k]].join('/'))));
// the states follow the frame: a folder taken back, the stages passed, the inference run
{ const cs = new M.Component({}); cs.setState({ entered: true, src: 'synth', wf: 'full', layer: 'guided', stage: 'flow' });
  const st = () => { const o = {}; cs.renderVals().flow.forEach((f) => { o[f.label] = f.stWord; }); return o; };
  let a = st(); // D-246 (U9): the states' names
  need(a.Run === 'Not run' && a.Results === 'Blocked by Run' && a.Summary === 'Blocked by Results', 'V3.1: before the run: ' + JSON.stringify(a));
  cs.setState({ route: 'local', pl: { f: 14, until: 'evaluation' } }); a = st(); need(a.Run === 'Flagged' && a.Results === 'Blocked by Run', 'V3.1, U9, V5.2: the run done, its results not loaded: Run Flagged (' + a.Run + ')');
  cs.setState({ pl: { f: 2.5, on: true, until: 'evaluation' } }); a = st(); need(a.Run === 'Running', 'V5.2: under way: Running (' + a.Run + ')');
  cs.setState({ pl: { f: 14, until: 'evaluation' } }); cs.renderVals().pl.load(); a = st();
  need(a.Run === 'Done' && a.Results === 'Not run' && a.Summary === 'Not run', 'V3.1, V9.1: after the run the results are available: ' + JSON.stringify(a));
  cs.setState({ loaded: { model: true }, srcs: { recs: [], sims: [] } }); a = st(); const sb = () => cs.renderVals().flow.filter((f) => f.key === 'results')[0].subs.map((q) => q.st).join();
  need(a.Processing === 'Not run' && a.Simulation === 'Not run' && sb() === 'blocked,blocked,todo', 'V3.1, V9.2: no recording processed: the posteriors and the embeddings wait (' + sb() + ')');
  cs.setState({ wf: 'infer', loaded: {}, srcs: null }); a = st(); need(a.Results === 'Not run' && sb() === 'blocked,blocked,todo' && a.Summary === 'Blocked by Results', 'V9: no model file: ' + JSON.stringify(a) + ' ' + sb());
  cs.setState({ wf: 'diag', loaded: { model: true } }); a = st(); need(sb() === 'blocked,blocked,todo' && a.Results === 'Not run', 'V9.4: Diagnose a model: the diagnostics available, the two others blocked (' + sb() + ')');
  const rv = cs.renderVals(); cs.setState({ stage: 'results' }); const rr = R(cs, 'results diag'); need(rr.v.entRes.map((q) => q.href).join() === 'Embeddings.dc.html,Posteriors.dc.html,Diagnostics.dc.html'
    && rr.info.hrefs.filter((h) => /Diagnostics|Posteriors|Embeddings/.test(h.href)).map((h) => h.href).join() === 'Diagnostics.dc.html#settings,Diagnostics.dc.html' && rr.v.entRes.slice(0, 2).every((q) => q.word === 'Needs a recording')
    && rr.info.tours.has('res-cards'), 'V9.2, V5.1: three entries; a blocked one says what it needs and opens nothing'); }
// D-242 (GD9 on the front page, overriding V3.1's "not colour alone"): the four marks differ by colour alone -- four colours of
// the palette, no glyph, no dash -- and carry four words in the steps' names and titles
{ const v = c.renderVals(), lg = v.stLegend; need(lg.length === 4 && new Set(lg.map((q) => q.bBg)).size === 4 && new Set(lg.map((q) => q.word)).size === 4 && lg.every((q) => !('glyph' in q) && !('bBd' in q))
    && !/dashed/.test(M.markup.slice(M.markup.indexOf('data-tour="flow"'), M.markup.indexOf('</nav>', M.markup.indexOf('data-tour="flow"')))), 'GD9: four marks of four colours and four words, no glyph and no dash in the flow');
  const tk = parse(M.markup), bi = tk.findIndex((t) => t.attrs && t.attrs['data-state'] === '{{ fl.st }}');
  need(bi >= 0 && /\{\{\s*fl\.enter\s*\}\}/.test(tk[bi].attrs.onMouseEnter || '') && /\{\{\s*fl\.enter\s*\}\}/.test(tk[bi].attrs.onFocus || '') && /fl\.leave/.test(tk[bi].attrs.onBlur || '')
    && /fl\.tip/.test(tk[bi].attrs.title || '') && /fl\.aria/.test(tk[bi].attrs['aria-label'] || ''), 'V3.1: the reason on hover and on focus (mouseenter, focus, blur, title, aria-label)'); }
// panels and windows: the settings menu, the tutorials, the project file, the inspector, the layouts
c.setState({ src: 'synth', wf: 'full', layer: 'guided', stage: 'flow' });
for (const st of [{ setOpen: true }, { tourList: true }, { pf: true }, { layoutOpen: true, layStage: 'proc' }]) { c.setState(st); R(c, 'panel ' + JSON.stringify(st)); c.setState({ setOpen: false, tourList: false, pf: false, layoutOpen: false }); }
// the layouts editor in every step of the full pipeline
{ let v = c.renderVals(); v.openLayout(); v = c.renderVals(); v.laySteps.forEach((ls) => { ls.pick(); let w = c.renderVals(); R(c, 'layouts ' + ls.label);
  need(GONE.indexOf(ls.label) < 0, 'V3.2: no Load, Regions or Preprocessing in the layouts editor (' + ls.label + ')');
  w.layPalette.forEach((p) => { need(['Probe', 'Single electrode', 'Regions', 'Preprocessing', 'Inputs to load'].indexOf(p.label) < 0, 'V3.2: no step window of the old steps can be placed (' + p.label + ')'); p.pick(); R(c, 'layout pick'); });
  c.renderVals().resetLay(); }); c.renderVals().closeLayout(); }
need(states > 150, 'states visited: ' + states);
need(LINKS.prep > 10, 'G: the links checked in ' + LINKS.inspect + ' states with data panels and ' + LINKS.prep + ' with the Processing step');
console.log('links: the Processing layout checked in ' + LINKS.inspect + ' states with the raster, the Processing step in ' + LINKS.prep);
// V3.2 and V3.5 in the markup itself: no window of the old steps, no arms
need(!/data-tour="(load|regions|prep|probe|single)"/.test(M.markup) && !/Arms\.dc\.html|PrepBench\.dc\.html|Analysis\.dc\.html/.test(M.markup) && !/Compare the three arms/.test(M.markup),
  'V3.2, V3.5: no Load, Regions or Preprocessing window, no link to the arms, the workbench or the data analysis in the markup');
// D-236 (V6.1, V6.2): the page's body holds the flow and its legend only; the title, the workflows and the destinations are in the
// workflows' menu of the top bar
{ const cv = new M.Component({}); cv.setState({ entered: true, src: 'synth', wf: 'infer', layer: 'guided', stage: 'flow', xp: true }); const r0 = R(cv, 'front page, menu closed');
  need(!r0.info.texts.some((t) => /From the recording to the posterior|Choose one to open it|example states|point at a step/.test(t)) && !r0.info.tours.has('workflows')
    && !NB.some((nb) => r0.info.texts.includes(nb)) && !r0.info.hrefs.some((h) => /Processing|Builder|Preprocess|Diagnostics|Posteriors|Embeddings/.test(h.href)),
    'V6.1, V6.2: nothing of the old title block, workflows\' tabs, destinations or legend phrase in the page\'s body');
  need(r0.v.flowMinH !== '0' && /center/.test(M.markup.slice(M.markup.indexOf('data-tour="flow"') - 400, M.markup.indexOf('data-tour="flow"') + 400)), 'V6.2: the flow is centred in the page');
  // D-240 (V11.2) supersedes V6.2's legend: no line of the four states at rest, only the information button
  need(!['Flagged', 'Blocked', 'Not run'].some((w) => r0.info.texts.includes(w)) && r0.info.texts.filter((w) => w === 'Done').length === 1 /* the layouts editor's Done */ && r0.info.ids.has('states-info') && !r0.info.ids.has('states-info-panel'),
    'V11.2: no legend line of the four states under the flow; the marks\' information button instead (' + r0.info.texts.filter((t) => /^(Done|Flagged|Blocked|Not run)$/.test(t)).join(',') + ')');
  const wb = { f: 0, focus() { this.f++; } }; r0.v.setWfBtn(wb); r0.v.toggleWf(); }
// ================================================================= D-240 (V11): the circles 1.8 times larger; the marks' information
// (1) the markup: no legend line -- the four marks are drawn ONLY inside the information panel (states-info-panel), and the old
// switch of the legend line is gone
{ const tk = parse(M.markup), lists = [];
  tk.forEach((t, i) => { if (t.tag === 'sc-for' && /stLegend/.test(t.attrs.list || '')) lists.push(i); });
  const p0 = tk.findIndex((t) => t.attrs && t.attrs.id === 'states-info-panel');
  const inPanel = (i) => { let d = 0; for (let k = p0; k < tk.length; k++) { const t = tk[k]; if (k === i) return d > 0; if (!t.tag || t.self) continue; d += t.close ? -1 : 1; if (d === 0) return false; } return false; };
  need(lists.length === 1 && p0 >= 0 && inPanel(lists[0]) && !/legendBig/.test(M.markup) && !/data-tour="flow-legend"/.test(M.markup),
    'V11.2: no legend line in the markup: the four marks are listed only in the information panel (' + lists.length + ' lists)'); }
// (2) the button iff Explanations is on, in the whole flow only; the panel shows the four marks with their names and one line
// each; it closes on Escape, on its button and on a click outside, the focus back on the button
{ for (const wf of WFS) for (const layer of LAYERS) for (const xp of [true, false]) {
    const cx = new M.Component({}); cx.setState({ entered: true, src: 'synth', wf, layer, stage: 'flow', xp }); const tag = 'V11.2 ' + wf + '/' + layer + '/xp ' + xp;
    let r = R(cx, tag); need(r.info.ids.has('states-info') === xp && !r.info.ids.has('states-info-panel'), tag + ': the marks\' button present iff Explanations is on');
    need(!['Flagged', 'Not run'].some((w) => r.info.texts.includes(w)), tag + ': no legend at rest');
    if (!xp) { continue; }
    const btn = { f: 0, focus() { this.f++; } }; r.v.setSiBtn(btn); r.v.toggleSi(); r = R(cx, tag + ' open');
    const lg = r.v.stLegend, words = ['Done', 'Flagged', 'Blocked', 'Not run'];
    need(r.info.ids.has('states-info-panel') && r.info.marks.join() === 'done,attn,blocked,todo' && words.every((w) => r.info.texts.includes(w))
      && lg.every((q) => q.line.length > 10 && q.line.length <= 64 && r.info.texts.includes(q.line) && !/\n/.test(q.line)) && new Set(lg.map((q) => q.bBg)).size === 4 && r.v.siExpanded === 'true',
      tag + ': the panel shows the four marks (four colours), their names and one line each');
    // Escape (the menus' key handler), the button, a click outside
    cx.componentDidUpdate(); const keys = [...(LISTEN.win.keydown || [])]; need(keys.length === 1, tag + ': open, the panel listens for Escape (' + keys.length + ')');
    keys[0]({ key: 'Escape', preventDefault() {} }); cx.componentDidUpdate(); r = R(cx, tag + ' esc');
    need(!r.info.ids.has('states-info-panel') && btn.f === 1 && !(LISTEN.win.keydown || new Set()).size, tag + ': Escape closes it, the focus back on the button');
    r.v.toggleSi(); r = R(cx, tag + ' reopen'); need(r.info.ids.has('states-info-panel'), tag + ': the button opens it again');
    r.v.toggleSi(); r = R(cx, tag + ' button'); need(!r.info.ids.has('states-info-panel') && btn.f === 2, tag + ': the button closes it');
    r.v.toggleSi(); r = R(cx, tag + ' reopen2'); const out = r.info.events.filter((e) => e.h === 'closeSi');
    need(out.length === 1, tag + ': a click outside reaches closeSi (' + out.length + ')'); out[0].fn(); r = R(cx, tag + ' outside');
    need(!r.info.ids.has('states-info-panel') && btn.f === 3, tag + ': a click outside closes it');
    r.v.toggleSi(); r = R(cx, tag + ' then settings'); { const pg = mountPage(cx); pg.set.click(); r = R(cx, tag + ' settings'); need(cx.state.setOpen && !r.info.ids.has('states-info-panel'), tag + ': the settings menu closes it'); pg.set.click(); pg.off(); r = R(cx, tag + ' settings closed'); }
    r.v.toggleSi(); r = R(cx, tag + ' then xp'); cx._setPick('explain', false); r = R(cx, tag + ' xp off');
    need(!r.info.ids.has('states-info-panel') && !r.info.ids.has('states-info'), tag + ': Explanations off: neither the panel nor the button');
    cx.componentWillUnmount(); }
  // in a step (the row of dots) there is no button
  const cs = new M.Component({}); cs.setState({ entered: true, src: 'synth', wf: 'full', layer: 'guided', stage: 'arch' });
  need(!R(cs, 'V11.2 in a step').info.ids.has('states-info'), 'V11.2: no marks\' button in the row of dots of an open step'); }
// (3) the flow's box inside the page at the three sizes in every workflow, by a model of the layout from the frame's own
// geometry (geo): the rows, the text under the circles (at most 3 lines of the description, estimated wide), the grown circle,
// the substeps' list above it, the line of the states and the button; the screenshots' measure in Chrome is the other half
// the user's report of 2026-12-02: also 1750 x 1245 and 1920 x 1080, where the six steps stand in ONE row
const SIZES = [[1440, 900], [1280, 800], [1100, 760], [1750, 1245], [1920, 1080]], HEAD = 62, CW = 0.56;   // CW: an upper bound of a character's width / font size
const MODEL = [];
for (const wf of WFS) for (const [W, H] of SIZES) {
  window.innerWidth = W; window.innerHeight = H;
  const cm = new M.Component({}); cm.setState({ entered: true, src: 'synth', wf, layer: 'guided', stage: 'flow', xp: true }); const v = cm.renderVals(), g = v.geo, fl = v.flow;
  const n = fl.length, two = n > 3 && W < g.oneRowMin, cols = two ? Math.ceil(n / 2) : n, rows = two ? 2 : 1, btnW = Math.max(g.textW, g.diam) + 4;
  const ri = render(TOK, v); need(ri.blanks === (two ? 4 : 0) && ri.stubs === 0 && ri.breaks === (two ? 1 : 0) && fl.filter((f) => f.row === 1).length === (two ? n - cols : 0),
    wf + ' ' + W + 'x' + H + ': ' + (two ? 'two balanced rows of ' + cols + ' (blanks, no line, at the rows\' ends)' : 'one row') + ' (V11.1)');
  // no connector without a step on each side in its row (the user's report): rows x (steps in a row - 1) lines
  need(ri.conns === (two ? 2 * (cols - 1) : n - 1), wf + ' ' + W + 'x' + H + ': ' + ri.conns + ' connectors, each between two steps of one row');
  if (n === 6 && W >= 1740) need(!two, wf + ' ' + W + 'x' + H + ': six steps in ONE row where they fit');
  if (two) need(n - cols === cols, wf + ': the two rows hold the same number of steps (no lone step)');
  const items = cols + (cols - 1) + (two ? 2 : 0), rowW = cols * btnW + (cols - 1 + (two ? 2 : 0)) * g.connW + (items - 1) * 2;
  const lines = (f) => Math.ceil(f.desc.length * CW * g.descFs / g.textW);
  fl.forEach((f) => need(lines(f) <= 3, wf + ': ' + f.label + ': its line fits the three lines the text block holds (' + lines(f) + ')'));
  const rowH = (r) => 2 * g.padY + g.diam + g.nodeGap + g.nameLh + Math.max(...fl.filter((f) => (f.row || 0) === r).map(lines)) * g.descLh;
  const stepsH = rowH(0) + (two ? g.rowGap + rowH(1) : 0), inner = stepsH + g.navGap + g.stateH, content = g.padTop + inner + g.padBot;
  const top = HEAD + g.padTop + Math.max(0, (H - HEAD - g.padTop - g.padBot - inner) / 2), left = (W - rowW) / 2, bad = [];
  if (HEAD + content > H) bad.push('the page scrolls (' + (HEAD + content) + ' > ' + H + ')');
  if (rowW > W - 80) bad.push('a row is wider than the page (' + rowW.toFixed(0) + ')');
  const grow = g.diam * (g.hov - 1) / 2; if (g.listOff < grow + 8) bad.push('the list would touch the grown circle');
  fl.forEach((f, i) => { const r = f.row || 0, c = two ? i - r * cols : i, rowTop = top + (r ? rowH(0) + g.rowGap : 0), cTop = rowTop + g.padY;
    const lh = 2 * g.listPad + 2 + Math.ceil(f.subs.length / 2) * g.listLh, lTop = cTop - g.listOff - lh;
    const colW = (k) => Math.max(...f.subs.filter((q, j) => j % 2 === k).map((q) => 16 + 8 + (q.iconOn ? 25 : 0) + q.name.length * CW * g.listFs));
    const lw = 32 + 2 + colW(0) + (f.subs.length > 1 ? 20 + colW(1) : 0), cx = left + (two ? g.connW + 2 : 0) + c * (btnW + g.connW + 4) + btnW / 2;
    if (lTop < HEAD + 2) bad.push(f.label + ': its list under the top bar (' + lTop.toFixed(0) + ')');
    if (r === 1 && lTop < top + rowH(0) - g.padY + 4) bad.push(f.label + ': its list meets the first row\'s text');
    if (cx - lw / 2 < 4 || cx + lw / 2 > W - 4) bad.push(f.label + ': its list leaves the page (' + (cx - lw / 2).toFixed(0) + '..' + (cx + lw / 2).toFixed(0) + ')'); });
  const bottom = top + inner; if (bottom > H) bad.push('the states\' line below the page');
  // the marks' panel (gate of V11.2): under its button, or in the band under the two rows; inside the page and over no
  // step's circle, name or line
  const boxes = []; fl.forEach((f, i) => { const r = f.row || 0, c = two ? i - r * cols : i, cTop = top + (r ? rowH(0) + g.rowGap : 0) + g.padY;
    const cx = left + (two ? g.connW + 2 : 0) + c * (btnW + g.connW + 4) + btnW / 2, tTop = cTop + g.diam + g.nodeGap;
    boxes.push([f.label + ' circle', cx - g.diam / 2, cTop, cx + g.diam / 2, cTop + g.diam], [f.label + ' name and line', cx - g.textW / 2, tTop, cx + g.textW / 2, tTop + g.nameLh + lines(f) * g.descLh]); });
  const cellW = Math.max(...v.stLegend.map((q) => 16 + 8 + q.word.length * CW * 13 + 8 + q.line.length * CW * 12)), pw = 2 * cellW + 28 + 32 + 2, ph = 2 * g.siRowH + 2 * g.siPad + 2;
  const sTop = top + stepsH + g.navGap, pTop = two ? sTop + g.siTopRow : sTop + g.stateH + g.siGapBelow, pBox = ['panel', W / 2 - pw / 2, pTop, W / 2 + pw / 2, pTop + ph];
  const meets = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
  boxes.forEach((b) => { if (meets(pBox, b)) bad.push('the marks\' panel over ' + b[0]); });
  if (pBox[1] < 4 || pBox[3] > W - 4 || pBox[4] > H) bad.push('the marks\' panel leaves the page (' + pBox.slice(1).map((x) => x.toFixed(0)).join(',') + ')');
  const ri2 = render(TOK, Object.assign({}, v)); need(ri2.ids.has('states-info'), wf + ': the marks\' button is drawn');
  if (two) { const bx = left + rowW + 8; if (bx + g.infoH > W - 4) bad.push('the marks\' button beside the last row leaves the page'); }
  need(v.siRow === two && v.siLine === !two, wf + ' ' + W + 'x' + H + ': the marks\' button ' + (two ? 'to the right of the last row' : 'under the flow'));
  MODEL.push(wf + ' ' + W + 'x' + H + ': ' + rows + ' row(s), box ' + left.toFixed(0) + '..' + (left + rowW).toFixed(0) + ' x ' + (top - g.padTop).toFixed(0) + '..' + (bottom + g.padBot).toFixed(0) + ', panel ' + pBox.slice(1).map((x) => x.toFixed(0)).join(',') + (bad.length ? ' BAD ' + bad.join('; ') : ''));
  need(!bad.length, 'V11.1: ' + wf + ' at ' + W + 'x' + H + ': the flow inside the page: ' + bad.join('; '));
  cm.componentWillUnmount(); }
window.innerWidth = 1440; window.innerHeight = 900;
console.log('the flow\'s box (model):\n  ' + MODEL.join('\n  '));
// V3.6: the four layouts not built yet appear in the workflows' menu, marked, never as a link or a control
{ const cv = new M.Component({}); cv.setState({ entered: true, src: 'synth', wf: 'infer', layer: 'guided', stage: 'flow', wfOpen: true }); const r = R(cv, 'workflows menu');
  const tk = parse(M.markup);
  need(!/data-dest=/.test(M.markup) && !/Posterior results|Encoder diagnostics|NPE diagnostics/.test(M.markup), 'V9.3: the four "not built yet" destinations are gone');
  need(r.info.hrefs.map((q) => q.href).join() === 'Preprocess.dc.html', 'U6 (D-314): the workflows\' menu says no layout twice: of the links only How preprocessing works, which the Layouts menu has no place for: ' + r.info.hrefs.map((q) => q.href).join());
  need(r.info.tours.has('workflows') && r.info.tours.has('flow-states') && r.info.texts.includes('From the recording to the posterior'),
    'V6.1: the title and the workflows in the menu');
  need(r.v.workflows.map((w) => w.label + ' ' + w.count).join(' | ') === 'Infer from a recording 3 steps | Full pipeline, with training 6 steps | Diagnose a model 3 steps | Process a recording 1 step'
    && r.v.workflows.filter((w) => w.current === 'true').length === 1, 'V6.1: every workflow with its steps, one selected');
  const tk2 = parse(M.markup), m0 = tk2.findIndex((t) => t.attrs && t.attrs.id === 'workflows-menu'), ids = tk2.map((t) => t.attrs && (t.attrs['data-tour'] || t.attrs['data-dest']));
  const iw = ids.indexOf('workflows', m0), idd = tk2.findIndex((t, i) => i > m0 && t.attrs && t.attrs.href === 'Preprocess.dc.html'); need(m0 > 0 && iw > m0 && idd > iw, 'V6.1: the workflows, then under a divider the page on preprocessing');
  // behaviour: as the settings menu (V1)
  const wb = { f: 0, focus() { this.f++; } }; r.v.setWfBtn(wb); const items = [0, 1].map(() => ({ focus() { document.activeElement = this; } }));
  r.v.setWfMenu({ querySelectorAll: () => items, querySelector: () => items[0] }); cv.componentDidUpdate(); const keys = [...(LISTEN.win.keydown || [])];
  need(keys.length === 1 && document.activeElement === items[0], 'V6.1: open, the menu listens for keys and the focus is in it');
  keys[0]({ key: 'ArrowDown', preventDefault() {} }); need(document.activeElement === items[1], 'V6.1: the arrow keys move through its items');
  keys[0]({ key: 'Escape', preventDefault() {} }); need(!cv.state.wfOpen && wb.f === 1, 'V6.1: Escape closes it, the focus to its control');
  cv.componentDidUpdate(); need(!(LISTEN.win.keydown || new Set()).size, 'V6.1: closed, no key listener');
  cv.setState({ wfOpen: true }); let r2 = R(cv, 'wf open again'); const out = r2.info.events.filter((e) => e.h === 'closeWf'); out[0].fn(); need(!cv.state.wfOpen && wb.f === 2, 'V6.1: a click outside closes it');
  cv.setState({ wfOpen: true }); cv.renderVals().toggleWf(); need(!cv.state.wfOpen && wb.f === 3, 'V6.1: its control closes it');
  cv.setState({ wfOpen: true }); r2 = R(cv, 'wf pick'); r2.v.workflows[1].pick(); need(cv.state.wf === 'full' && !cv.state.wfOpen && wb.f === 4, 'V6.1: choosing a workflow closes the menu');
  cv.setState({ wfOpen: true }); { const pg = mountPage(cv); pg.sync(); pg.set.click(); need(cv.state.setOpen && !cv.state.wfOpen && !!pg.menu(), 'V6.1: one menu open at a time'); cv.renderVals().toggleWf(); pg.sync(); need(cv.state.wfOpen && !cv.state.setOpen && !pg.menu(), 'V6.1: and the workflows\' menu closes the settings'); pg.off(); }
  cv.componentWillUnmount(); LISTEN.win.keydown = new Set();
  const hd = tk2.slice(tk2.findIndex((t) => t.tag === 'header'), tk2.findIndex((t) => t.tag === 'header' && t.close)); const wo = hd.findIndex((t) => t.attrs && t.attrs.id === 'workflows-open');
  need(wo >= 0 && hd.slice(wo, wo + 6).some((t) => t.tag === 'path') && hd.slice(wo, wo + 8).some((t) => /wfName/.test(t.text || '')), 'V6.1: the control has its own icon and the current workflow\'s name'); }

// ================================================================= V1: the settings menu
{ const cm = new M.Component({}); cm.setState({ entered: true, src: 'synth', wf: 'full', layer: 'guided', stage: 'flow' }); let r = R(cm, 'V1 closed');
  need(r.v.xpOn === false, 'U13: Explanations off at first'); cm.setState({ xp: true }); r = R(cm, 'V1 closed, explanations on');
  // the top bar: its last control is the gear "Settings"; no layer chips, no Explanations or Motion switch, no palette dots in it
  const tk = parse(M.markup), h0 = tk.findIndex((t) => t.tag === 'header' && !t.close), h1 = tk.findIndex((t, i) => i > h0 && t.tag === 'header' && t.close);
  const hdr = tk.slice(h0, h1), ctl = hdr.filter((t) => !t.close && (t.tag === 'button' || t.tag === 'a'));
  // D-242 (V16.5a): the project control first (where the workflow control stood), the workflow control immediately beside
  // "Project file" at the right, then Tutorials and the gear
  const gi = hdr.findIndex((t) => t.attrs && t.attrs.ref === '{{ setGear }}');
  need(ctl.length === 6 && ctl[5] === hdr[gi] && ctl[5].attrs.id === 'settings-open' && ctl[3].attrs.id === 'layouts-open' && ctl[3].attrs.ref === '{{ setLayBtn }}' && ctl[0].attrs.id === 'project-open' && ctl[1].attrs.id === 'workflows-open' && ctl[2].attrs['data-tour'] === 'pf-btn' && ctl[4].attrs['data-tour'] === 'tutorials',
    'V1: the top bar\'s right end holds one control, Settings; Layouts before Tutorials: ' + ctl.map((t) => t.attrs.id || t.attrs['data-tour']).join(','));
  need(!hdr.some((t) => t.text !== undefined && /Guided|Standard|Expert|Author|Explanations|Pause motion|Motion|Palette/.test(t.text)) && !hdr.some((t) => /palettes|layers/.test(JSON.stringify(t.attrs || {}))),
    'V1: no layer switch, Explanations, motion or palette in the top bar');
  const ln = hdr.findIndex((t) => t.attrs && t.attrs.id === 'settings-layer-name'); need(ln >= 0 && /layerName/.test((hdr[ln + 1] || {}).text || '') && gi > ln, 'V1: the current layer\'s name, text only, beside the gear');
  // U3 (D-314): the kit's settings menu (kitSettingsMenu) behind the page's own pill
  const pg = mountPage(cm), item = (id) => pg.menu().querySelector('#' + id), LK = [...LISTEN.win.keydown || []].length;
  need(r.v.layerName === 'Guided' && !pg.menu() && pg.set.className === 'ib' && pg.set.getAttribute('aria-haspopup') === 'menu' && pg.set.getAttribute('aria-expanded') === 'false', 'V1: the page\'s pill is the kit\'s Settings button as it is; the menu is closed at first');
  need(['settings-open', 'layouts-open'].every((id) => new RegExp('<button type="button" id="' + id + '"[^>]*class="ib" style="[^"]*min-height: 44px[^"]*border-radius: 22px').test(M.markup)) && !/#settings-open\{/.test(M.html) && !/MutationObserver|aria-expanded'\) ===/.test(M.code.slice(M.code.indexOf('class Component'))) && !/id="settings-menu"|toggleSettings|settings-outside/.test(M.markup) && !/toggleSettings|setPalettes/.test(M.code), 'V19.1: the two buttons are pills of the page\'s bar, with no CSS against the kit and no watcher; no settings menu of the page\'s own is left');
  pg.set.click(); pg.sync(); need(!!pg.menu() && cm.state.setOpen === true && pg.set.getAttribute('aria-expanded') === 'true' && pg.menu().parentNode === pg.root, 'V1: the gear opens the menu (id settings-menu), and the page knows it');
  const ids = pg.menu().querySelectorAll('.kt-seti').map((e) => e.id);
  need(ids.join() === 'settings-layer-guided,settings-layer-standard,settings-layer-expert,settings-layer-author,settings-explain,settings-motion,settings-palette-forest,settings-palette-teal,settings-palette-rose,settings-palette-olive'
    && pg.menu().querySelectorAll('.kt-seth').map((e) => e.textContent).join() === 'Layer,Explanations,Motion,Palette', 'V1: Layer, Explanations, Motion, Palette, in this order, no section of the page\'s own: ' + ids.join());
  need(pg.menu().querySelectorAll('[aria-checked="true"]').map((e) => e.id).join() === 'settings-layer-guided,settings-explain,settings-motion,settings-palette-forest', 'V1: the menu shows the page\'s layer, explanations, motion and palette');
  need(pg.menu().querySelectorAll('.kt-seti').every((e) => e.tagName === 'BUTTON'), 'V1: every item of the menu is a button, reachable by keyboard');
  // the switches and the choices act, and the menu stays open with the focus on the item
  item('settings-layer-expert').click(); pg.sync(); need(cm.state.layer === 'expert' && cm.renderVals().layerName === 'Expert' && cm.state.setOpen && pg.doc.activeElement === item('settings-layer-expert'), 'V1: a layer chosen in the menu; the bar\'s name follows');
  item('settings-palette-rose').click(); pg.sync(); need(cm.renderVals().palClass.indexOf('pal-rose') === 0 && item('settings-palette-rose').getAttribute('aria-checked') === 'true', 'V1: a palette chosen in the menu');
  cm.setState({ layer: 'standard' }); pg.sync(); need(item('settings-layer-standard').getAttribute('aria-checked') === 'true', 'V1: a layer set elsewhere (a tour) shows in the open menu'); cm.setState({ layer: 'expert' }); pg.sync();
  cm.setState({ stage: 'arch' }); let v = cm.renderVals(); const ri = R(cm, 'V1 arch xp on'); need(ri.info.holes.has('infoWhat') && !ri.info.holes.has('partInfo'), 'V1: Explanations on: the texts are shown');
  item('settings-explain').click(); pg.sync(); const ro = R(cm, 'V1 arch xp off'); need(cm.state.xp === false && !ro.info.holes.has('infoWhat') && ro.info.holes.has('partInfo') && ro.info.texts.includes(ro.v.infoTitle) && item('settings-explain').textContent === 'ExplanationsOff',
    'V1: Explanations off hides the running texts and keeps the titles, the values and the units');
  item('settings-explain').click(); pg.sync(); need(cm.state.xp === true, 'V1: Explanations on again'); cm.setState({ stage: 'results' }); v = cm.renderVals(); v.togglePlay(); need(cm.state.playing && INTERVALS.size >= 1, 'V1: Motion on: playback runs');
  item('settings-motion').click(); pg.sync(); v = cm.renderVals(); need(cm.state.motion === false && !cm.state.playing && v.palClass.indexOf('still') > 0 && v.playDis === 'true' && cm._lgCalm(), 'V1: Motion off stops the playback, the transitions and the logo');
  const nIv = INTERVALS.size; v.togglePlay(); need(!cm.state.playing && INTERVALS.size === nIv, 'V1: with Motion off nothing plays');
  need(/\.still,\.still \*\{transition:none !important;animation:none !important\}/.test(M.html), 'V1: the CSS that stops every transition and animation');
  item('settings-motion').click(); pg.sync(); need(cm.renderVals().motionOn, 'V1: Motion on again');
  // closing: Escape, a click outside, the gear; the focus returns to the gear; opened and closed by the page's state (a tour)
  const items = () => pg.menu().querySelectorAll('.kt-seti'); items()[0].focus(); pg.menu().fire('keydown', { key: 'ArrowDown' }); need(pg.doc.activeElement === items()[1], 'V1: the arrow keys move through the items');
  pg.menu().fire('keydown', { key: 'ArrowUp' }); pg.menu().fire('keydown', { key: 'ArrowUp' }); need(pg.doc.activeElement === items()[items().length - 1], 'V1: and wrap round');
  pg.doc.key('Escape'); pg.sync(); need(!cm.state.setOpen && !pg.menu() && pg.doc.activeElement === pg.set, 'V1: Escape closes the menu and the focus returns to the gear');
  need([...LISTEN.win.keydown || []].length === LK && !(pg.doc.ls.keydown || []).length, 'V1: closed, no key listener is left');
  pg.set.click(); pg.root.querySelector('.kt-back').click(); pg.sync(); need(!cm.state.setOpen && !pg.menu() && pg.doc.activeElement === pg.set, 'V1: a click outside closes it, the focus to the gear');
  pg.set.click(); pg.set.click(); pg.sync(); need(!cm.state.setOpen && !pg.menu() && pg.doc.activeElement === pg.set, 'V1: the gear closes it, the focus stays on the gear');
  cm.setState({ setOpen: true }); pg.sync(); need(!!pg.menu(), 'V1: the page\'s state opens the menu'); cm.setState({ setOpen: false }); pg.sync(); need(!pg.menu() && pg.set.getAttribute('aria-expanded') === 'false', 'V1: and closes it');
  // U6 (D-314): the kit's Layouts menu on the page's own pill
  need(!pg.layMenu() && pg.lay.getAttribute('aria-haspopup') === 'menu', 'U6: the Layouts menu closed at first'); pg.lay.click(); pg.sync();
  need(cm.state.lmOpen === true && pg.layMenu().querySelectorAll('a').map((e) => e.textContent + '=' + e.href).join() === NAMES.layouts.map((q) => q.name + '=' + q.file).join() && !pg.layMenu().querySelector('[aria-current="true"]'), 'U6, U11: it lists names.json\'s layouts in their order, none marked: ' + pg.layMenu().textContent);
  pg.doc.key('Escape'); pg.sync(); need(!cm.state.lmOpen && !pg.layMenu() && pg.doc.activeElement === pg.lay, 'U6: Escape closes it, the focus back on its button');
  pg.lay.click(); pg.root.querySelector('.kt-back').click(); pg.sync(); need(!cm.state.lmOpen && !pg.layMenu(), 'U6: a click outside closes it');
  cm.setState({ lmOpen: true }); pg.sync(); need(!!pg.layMenu(), 'U6: the page\'s state opens it (a tour)'); cm.setState({ setOpen: true }); pg.sync(); pg.sync(); need(!pg.layMenu() && !!pg.menu() && !cm.state.lmOpen, 'U6: one menu open at a time'); cm.setState({ setOpen: false }); pg.sync();
  pg.lay.click(); pg.off(); need(!pg.layMenu(), 'U6: the bar going away takes it with it'); pg.set.click();
  const pg2 = mountPage(cm); cm.setState({ setOpen: false }); pg2.sync(); pg2.set.click(); pg2.off(); need(!pg2.menu(), 'V1: the bar going away takes the open menu with it');
  cm.componentWillUnmount(); LISTEN.win.keydown = new Set(); INTERVALS.clear(); }

// ================================================================= D-242 (V16.6): the front page's new rules
{ const fresh = (st) => { const x = new M.Component({}); x.setState(Object.assign({ entered: true, src: 'demo', wf: 'full', layer: 'guided', stage: 'flow' }, st || {})); return x; };
  // (1) V16.1: every substep of every step has an icon; no step repeats one; no icon stands for two things
  const SUBT = fresh().renderVals().subTable.map((q) => [q.step, q.sub, q.icon]);
  const byIcon = {}; SUBT.forEach((q) => { (byIcon[q[2]] = byIcon[q[2]] || new Set()).add(q[1]); });
  need(Object.keys(byIcon).every((k) => byIcon[k].size === 1), 'V16.1: no icon is used for two substeps of different meaning: ' + JSON.stringify(Object.keys(byIcon).filter((k) => byIcon[k].size > 1)));
  const steps = {}; SUBT.forEach((q) => { (steps[q[0]] = steps[q[0]] || []).push(q[2]); });
  need(Object.keys(steps).every((k) => new Set(steps[k]).size === steps[k].length), 'V16.1: no step repeats an icon among its substeps');
  let seenSubs = 0; for (const src of ['demo', 'synth']) for (const wf of WFS) { const x = fresh({ src, wf }); x.renderVals().flow.forEach((f) => f.subs.forEach((q) => { seenSubs++;
      need(q.iconOn && SUBT.some((r) => r[0] === f.key && r[1] === q.name && r[2] === q.icon), 'V16.1: ' + f.key + '/' + q.name + ' has its icon in the table'); })); }
  const ic = (v) => v.flow.map((f) => f.icon); { const v = fresh().renderVals(); need(SUBT.every((q) => ic(v).indexOf(q[2]) < 0), 'V16.1: no substep icon is a step\'s icon'); }
  // the dots hold their icons on hover (large enough: 28 px, the icon 17 px), the list beside them too
  { const x = fresh(); x.renderVals().flow[0].enter(); const r = R(x, 'V16.1 hover'); need(r.v.geo.dot >= 26 && r.v.geo.ico >= 16 && r.v.geo.ico <= 18 && r.info.dots.length === 4,
      'V16.1: on hover the dots are ' + r.v.geo.dot + ' px with their ' + r.v.geo.ico + '-px icons'); }
  // the results' window lists its substeps with the same icons
  { const x = fresh({ wf: 'infer', stage: 'results' }); const v = x.renderVals(), rs = v.flow.filter((f) => f.key === 'results')[0].subs;
    need(v.entRes.every((c2, j) => c2.icon === rs[j].icon), 'V16.1: the Results window shows each substep with the icon of its dot'); }
  console.log('substep icons: ' + seenSubs + ' substeps seen with their icons; table of ' + SUBT.length);
  // (2) V16.2: the step icons' animations -- with Motion off (or reduced motion) none is started; a blocked step's never; the page's
  // opening plays them one after the other; each ends on the still icon
  const A = new Function('DCLogic', M.code + '\nreturn ANIMP;')(DCLogic);
  Object.keys(A).forEach((k) => need(A[k].ms >= 600 && A[k].ms <= 1000 && A[k].parts.length > 0 && Math.max(...A[k].parts.map((q) => q.t1)) === 1, 'V16.2: ' + k + ': one animation of 0.6 to 1.0 s'));
  const stubIcon = () => { const calls = []; const parts = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => ({ getAttribute: () => String(i), animate: (kf, o) => { calls.push({ i, kf, o }); return { cancel() {} }; } }));
    return { calls, el: { querySelectorAll: () => parts } }; };
  const playAll = (x) => { const v = x.renderVals(), out = {}; v.flow.forEach((f) => { const s2 = stubIcon(); f.icoRef(s2.el); out[f.key] = s2; }); return out; };
  { const x = fresh(); x._introDone = true; const S1 = playAll(x), v = x.renderVals(); let started = 0, blockedStarted = 0;
    v.flow.forEach((f) => { f.enter(); const n2 = S1[f.key].calls.length; if (f.st === 'blocked') blockedStarted += n2; else started += n2;
      if (f.st !== 'blocked') { const last = S1[f.key].calls; need(last.length === A[f.key].parts.filter((q) => q.i < 8).length && last.every((c2) => { const e = c2.kf[c2.kf.length - 1];
          return e.offset === 1 && (e.strokeDashoffset === 0 || e.strokeDashoffset === undefined) && (e.opacity === 1) && c2.o.duration === A[f.key].ms && c2.o.fill === 'backwards'; }),
        'V16.2: ' + f.key + ': every part animates once and ends on the still icon'); } });
    need(started > 0 && blockedStarted === 0, 'V16.2: entering a circle plays its icon (' + started + ' part animations); never a blocked step\'s (' + blockedStarted + ')'); }
  { const x = fresh({ motion: false }); x._introDone = true; const S1 = playAll(x); x.renderVals().flow.forEach((f) => f.enter());
    need(Object.keys(S1).every((k) => S1[k].calls.length === 0), 'V16.2: with Motion off nothing is started'); }
  { window.calm = true; const x = fresh(); x._introDone = true; const S1 = playAll(x); x.renderVals().flow.forEach((f) => f.enter()); window.calm = false;
    need(Object.keys(S1).every((k) => S1[k].calls.length === 0), 'V16.2: under reduced motion nothing is started'); }
  { const x = fresh(); const S1 = playAll(x), d = x.renderVals().flow.map((f) => (S1[f.key].calls[0] || { o: { delay: -1 } }).o.delay), sts = x.renderVals().flow.map((f) => f.st);
    const on = d.filter((q, i) => sts[i] !== 'blocked'); need(on.length > 1 && on.every((q, i) => q >= 0 && (i === 0 || q > on[i - 1])) && d.every((q, i) => sts[i] !== 'blocked' || q === -1),
      'V16.2: the page\'s opening plays the steps one after the other (delays ' + d.join(', ') + ' ms)');
    const S2 = playAll(x); need(Object.keys(S2).every((k) => S2[k].calls.length === 0), 'V16.2: the opening plays once'); }
  { const x = fresh({ motion: false }); const S1 = playAll(x); need(Object.keys(S1).every((k) => S1[k].calls.length === 0), 'V16.2: Motion off: the opening plays nothing'); }
  // (3) V16.3: sources -- three added, renamed (a duplicate refused), reordered, removed; the one-rule line; the example's batches
  { const x = fresh({ wf: 'infer', stage: 'proc', srcs: { recs: [], sims: [] } }); let v = x.renderVals();
    for (let j = 0; j < 3; j++) { v.srcRecs.openAdd(); v = x.renderVals(); v.srcRecs.picks[j].pick(); v = x.renderVals(); v.srcRecs.addGo(); v = x.renderVals(); }
    need(v.srcRecs.rows.length === 3 && v.srcRecs.rows.map((q) => q.label).join() === '2026-03-12_cortex,2026-04-02_cortex,2026-04-20_cortex_ttx', 'V16.3: three sources added, each labelled by its folder\'s name: ' + v.srcRecs.rows.map((q) => q.label).join());
    v.srcRecs.rows[0].focus(); v = x.renderVals(); v.srcRecs.rows[0].input({ target: { value: 'A' } }); v = x.renderVals(); v.srcRecs.rows[0].commit(); v = x.renderVals();
    need(v.srcRecs.rows[0].label === 'A', 'V16.3: a label renamed in place');
    v.srcRecs.rows[1].focus(); v = x.renderVals(); v.srcRecs.rows[1].input({ target: { value: 'a' } }); v = x.renderVals(); v.srcRecs.rows[1].key({ key: 'Enter', preventDefault() {} }); v = x.renderVals();
    const r2 = R(x, 'V16.3 dup'); need(v.srcRecs.rows[1].label === '2026-04-02_cortex' && v.srcRecs.rows[1].errOn && /already used/.test(v.srcRecs.rows[1].err) && r2.info.texts.includes(v.srcRecs.rows[1].err), 'V16.3: a duplicate label is refused, saying why');
    v.srcRecs.openAdd(); v = x.renderVals(); v.srcRecs.addPathIn({ target: { value: '/data/recordings/x' } }); v = x.renderVals(); v.srcRecs.addLabelIn({ target: { value: 'A' } }); v = x.renderVals(); v.srcRecs.addGo(); v = x.renderVals();
    need(v.srcRecs.rows.length === 3 && v.srcRecs.addErrOn, 'V16.3: a new source with a used label is refused'); v.srcRecs.cancelAdd(); v = x.renderVals();
    v.srcRecs.rows[2].up(); v = x.renderVals(); need(v.srcRecs.rows.map((q) => q.label).join() === 'A,2026-04-20_cortex_ttx,2026-04-02_cortex', 'V16.3: reordered');
    v.srcRecs.rows[0].up(); v = x.renderVals(); need(v.srcRecs.rows[0].label === 'A' && v.srcRecs.rows[0].upDis === 'true', 'V16.3: the first cannot go up');
    v.srcRecs.rows[1].remove(); v = x.renderVals(); need(v.srcRecs.rows.map((q) => q.label).join() === 'A,2026-04-02_cortex', 'V16.3: removed');
    const RULE = /All sources are processed with the same settings\./; const r = R(x, 'V16.3 rule'); need(!r.info.texts.some((q) => RULE.test(q)) && RULE.test(infoText(x, 'infoProc')), 'V16.3, V5.4: the step\'s information states the rule, the window does not');
    need(!/per-source|per source/i.test(M.markup.replace(/<!--[\s\S]*?-->/g, '')), 'V16.3: no per-source setting anywhere');
    const x2 = fresh({ wf: 'full', stage: 'sim' }); const r3 = R(x2, 'V16.3 sims'); need(r3.v.srcSims.rows.length === 2 && !r3.info.texts.some((q) => RULE.test(q)) && RULE.test(infoText(x2, 'infoSim')), 'V16.3: the same list where simulations are loaded');
    const x3 = fresh({ wf: 'infer', stage: 'proc' }); need(x3.renderVals().srcRecs.rows.length === 3 && x2.renderVals().srcSims.rows.length === 2, 'V16.3: the example shows three batches of recordings and two banks of simulations');
    need(x3.renderVals().flow.filter((f) => f.key === 'proc')[0].stReason.indexOf('DIV21, DIV28, TTX') >= 0, 'V16.3: the labels name the batches after (the step\'s line)'); }
  // (4) V16.4: an export set built from two labels lists both in its tree; the destination outside says so
  { const x = fresh({ wf: 'infer', stage: 'summary' }); let v = x.renderVals(); const e = v.setEd; need(!!e && x.renderVals().sumBatches.length === 4 && v.sumShow.length === 3 && v.sumRows.length === 5, 'V16.4: batches (all and three labels), three ways shown, five kinds of content');
    const tr = e.tree.map((q) => q.t); need(e.tree.length > 3 && tr.indexOf('DIV21/') > 0 && tr.indexOf('DIV28/') > 0 && tr.indexOf('TTX/') < 0 && /\/exports\/report_2026-06\/$/.test(tr[0]), 'V16.4: the set of two labels lists both as folders: ' + tr.join(' | '));
    v.sumShow[0].pick(); v = x.renderVals(); need(v.setEd.tree.some((q) => /^pooled\/  \(DIV21 \+ DIV28\)/.test(q.t)) && !v.setEd.tree.some((q) => q.t === 'DIV21/'), 'V16.4: pooled: one folder for both');
    v.setEd.formats[0].opts[2].pick(); v = x.renderVals(); need(v.setEd.tree.some((q) => /figures \(PDF\)/.test(q.t)), 'V16.4: the figures\' format follows the choice');
    let r = R(x, 'V16.4 in'); need(!r.info.texts.some((q) => /Writes outside the project/.test(q)), 'V16.4: inside the project, nothing said');
    v.setEd.pickOut(); r = R(x, 'V16.4 out'); need(r.info.texts.some((q) => /Writes outside the project/.test(q)) && r.v.setEd.tree[0].t.indexOf(r.v.projDir) < 0, 'V16.4: a destination outside the project\'s folder says so');
    v = x.renderVals(); v.addSet(); v = x.renderVals(); need(v.setTabs.length === 2 && v.setEd.name === 'set_2', 'V16.4: one or more named export sets');
    v.setEd.nameIn({ target: { value: 'report_2026-06' } }); v = x.renderVals(); need(v.setEd.nameErrOn, 'V16.4: two sets cannot share a name');
    need(!/Posterior, pooled over the windows|90% interval/.test(M.markup), 'V16.4: the old illustrative table is gone'); }
  // (5) V16.5b, c: New project -- Create by the name and the path alone; the three refusals; Open a project
  { const x = fresh(); let v = x.renderVals(); v.openNew(); v = x.renderVals(); let r = R(x, 'V16.5 new');
    need(r.info.ids.has('project-new') && r.v.nfDis === 'true' && r.info.texts.includes('optional, can be set later'), 'V16.5b: the dialog opens, Create disabled at first');
    need((r.info.texts.filter((q) => q === 'optional, can be set later').length) === 4, 'V16.5b: the four optional parts, each marked "optional, can be set later"');
    const set = (o) => { x.setState({ nf: Object.assign({}, x.state.nf, o) }); return x.renderVals(); };
    v = set({ name: 'slices_2026', parent: '/home/you/sbi-projects' }); need(v.nfDis === 'false' && v.nfWill === '/home/you/sbi-projects/slices_2026/', 'V16.5b: Create enabled by the name and the path alone; the folder shown');
    v = set({ name: '' , tried: true }); need(v.nfDis === 'true' && v.nfNameErrOn && /Name: empty/.test(v.nfNameErr) && /^Name/.test(v.nfFirst), 'V16.5b: an empty name refused, the field named');
    v = set({ name: 'a/b' }); need(v.nfDis === 'true' && /not a valid folder name/.test(v.nfNameErr), 'V16.5b: an invalid folder name refused');
    v = set({ name: 'notes' }); need(v.nfDis === 'true' && /exists and is not empty/.test(v.nfNameErr), 'V16.5b: an existing folder with something in it refused');
    v = set({ name: 'scratch' }); need(v.nfDis === 'false', 'V16.5b: an existing EMPTY folder is accepted');
    v = set({ name: 'slices_2026', parent: 'relative/path' }); need(v.nfDis === 'true' && /Path/.test(v.nfPathErr), 'V16.5b: a path that is not absolute refused');
    v = set({ parent: '/home/you/sbi-projects', recs: [], sims: [] }); const btn = { f: 0, focus() { this.f++; } }; v.setPjBtn(btn); v.createGo(); v = x.renderVals(); r = R(x, 'V16.5 created');
    need(!x.state.dlg && r.v.projName === 'slices_2026' && btn.f === 1 && r.v.recentRows[0].name === 'cortical', 'V16.5b: created; the focus back on the project control; the previous project among the recent');
    need(r.v.flow.filter((f) => f.key === 'proc' || f.key === 'sim').every((f) => f.st === 'todo' && /^Not set/.test(f.stReason)), 'V16.5d: the steps whose paths are missing are not started, "not set"');
    need(r.v.flow.filter((f) => f.key === 'arch')[0].st !== 'blocked', 'V16.5d: nothing is blocked by a missing optional path except the steps that need it');
    // the keyboard: focus trapped, Escape closes
    v.openNew(); v = x.renderVals(); const items = [0, 1, 2].map(() => ({ focus() { document.activeElement = this; }, getAttribute: () => null, disabled: false }));
    v.setDlg({ querySelectorAll: () => items, querySelector: () => items[0] }); x.componentDidUpdate(); const keys = [...(LISTEN.win.keydown || [])];
    need(keys.length === 1 && document.activeElement === items[0], 'V16.5b: open, the dialog has the focus and listens for keys');
    keys[0]({ key: 'Tab', preventDefault() {} }); keys[0]({ key: 'Tab', preventDefault() {} }); keys[0]({ key: 'Tab', preventDefault() {} });
    need(document.activeElement === items[0], 'V16.5b: Tab cycles inside the dialog (the focus trapped)');
    keys[0]({ key: 'Tab', shiftKey: true, preventDefault() {} }); need(document.activeElement === items[2], 'V16.5b: Shift+Tab cycles backwards');
    keys[0]({ key: 'Escape', preventDefault() {} }); need(!x.state.dlg && btn.f === 2, 'V16.5b: Escape closes it, the focus back on the project control');
    x.componentDidUpdate(); need(!(LISTEN.win.keydown || new Set()).size, 'V16.5b: closed, no key listener');
    v = x.renderVals(); v.openOpen(); x.setState({ of: { path: '/home/you/sbi-projects/scratch' } }); r = R(x, 'V16.5c refuse');
    need(r.info.ids.has('project-openexisting') && r.v.ofDis === 'true' && /no project\.json/.test(r.v.ofErr) && r.info.tours.has('po-offer'), 'V16.5c: a folder without a project file refused, and the offer to start from one');
    r.v.fromFile(); r = R(x, 'V16.5c from file'); need(r.v.dlgNew && r.v.nfFile && r.info.ids.has('pn-file'), 'V16.5c: a new project from a project file');
    x.setState({ dlg: 'open', of: { path: '/home/you/sbi-projects/hippocampal_slices' } }); v = x.renderVals(); need(v.ofDis === 'false', 'V16.5c: a project folder can be opened'); v.openGo(); v = x.renderVals();
    need(v.projName === 'hippocampal_slices' && !x.state.dlg, 'V16.5c: opened'); x.componentWillUnmount(); LISTEN.win.keydown = new Set(); }
  // (6) V16.5e: no project -- no step; the two actions and the recent projects
  { const x = fresh(); let v = x.renderVals(); v.togglePj(); let r = R(x, 'V16.5 menu'); need(r.info.ids.has('project-menu') && r.info.tours.has('pj-new') && r.info.tours.has('pj-open') && r.info.tours.has('pj-close') && r.v.recentRows.length === 2,
      'V16.5a: the menu: the current project, two recent ones, New, Open, Close');
    r.v.closeProject(); r = R(x, 'V16.5e none'); need(r.v.noProj && r.info.steps === 0 && !r.info.tours.has('flow') && r.info.tours.has('no-project') && r.info.tours.has('np-recent') && !r.info.ids.has('workflows-open'),
      'V16.5e: no project open: no step, the two actions and the recent projects (' + r.info.steps + ' steps)');
    r.v.recentRows.filter((q) => q.name === 'cortical')[0].pick(); r = R(x, 'V16.5e back'); need(r.v.projName === 'cortical' && r.info.steps > 0, 'V16.5a: a recent project chosen opens'); }
  // (8) D-249 (V18, replacing V16.7): ONE canvas page-bg behind everything of the interface, at the page's size; no quiet zone; the
  // palette and the Motion switch; paused only while a window covers the page whole; destroyed with the page. Against the stub
  // module (the full-page module does not exist yet): the canvas is hidden while the stub stands in
  { const i0 = M.markup.indexOf('value="{{ appOn }}"'), i1 = M.markup.indexOf('id="page-bg"'), i3 = M.markup.indexOf('value="{{ splashOn }}"');
    need(i1 > 0 && i1 < i0 && i1 < i3 && M.markup.split('<canvas id="page-bg"').length === 2, 'V18.1: ONE page-bg, the first thing of the root, outside the opening and the page');
    const has = (x) => !!x.renderVals().appOn;
    need(render(TOK, new M.Component({}).renderVals()).ids.has('page-bg') && has(fresh()) && has(fresh({ stage: 'proc' })) && has(fresh({ proj: null })), 'V18: page-bg from the opening\'s first frame and with the whole interface (the flow, a step\'s window, no project)');
    need(!/flow-bg|quiet/.test(M.markup) && !/quiet:/.test(M.code.slice(M.code.indexOf('_bgFn()'), M.code.indexOf('componentDidUpdate() {'))), 'V18.5: no band and no quiet zone on the page');
    need(/id="page-bg"[^>]*position: fixed; left: 0; top: 0; width: 100vw; height: 100vh; z-index: 0; pointer-events: none/.test(M.markup), 'V18.1: behind everything, at the page\'s size');
    const W = new Function('DCLogic', M.code + '\nreturn Waves;')(DCLogic);
    const x = fresh({ pal: 'rose' }); let v = x.renderVals(); need(!W.stub && typeof W.mount === 'function' && typeof W.focusFor === 'function', 'V18: the waves module inlined (frames/loading/waves.js)');
    const cv = { style: {}, getContext: () => null }; v.setPageBg(cv); const O = () => x._bg.options();
    need(cv.__waves === x._bg && O().ground === 'page' && O().palette === 'rose' && O().motion === true && !(O().quiet || []).length, 'V18: mounted on the page\'s ground with the palette, no quiet zone on the page in use');
    x.setState({ pal: 'olive' }); x.renderVals(); x.componentDidUpdate(); need(O().palette === 'olive', 'V18: the palette follows');
    x.setState({ motion: false }); x.componentDidUpdate(); need(O().motion === false, 'V18.7: Motion off: still'); x.setState({ motion: true }); x.componentDidUpdate();
    x.setState({ pf: true }); x.componentDidUpdate(); need(!x._bgPaused, 'V18.6: a side panel does not cover the page whole: the waves keep moving'); x.setState({ pf: false });
    for (const cover of [{ dlg: 'new' }, { layoutOpen: true }]) { x.setState(cover); x.componentDidUpdate(); need(x._bgPaused === true, 'V18.6: paused while ' + JSON.stringify(cover) + ' covers the page whole');
      x.setState({ dlg: null, layoutOpen: false }); x.componentDidUpdate(); need(x._bgPaused === false, 'V18.6: moving again'); }
    v.setPageBg(null); need(!x._bg && !cv.__waves, 'V18: destroyed with the page'); x.componentWillUnmount();
    // V18.5: the page's own elements opaque over the waves: the circles filled with the ground, the top bar opaque
    const fl = fresh().renderVals().flow; need(fl.every((f) => f.bg === 'var(--ground)' || f.bg === 'var(--accent)') && /<header style="[^"]*background: var\(--ground\)/.test(M.markup), 'V18.5: the circles and the top bar opaque'); }
  // (7) every key shown is in the frame's table of proposed keys
  { const shown = new Set(); const PK = new M.Component({}); PK.renderVals(); const TABLE = PK._proposed;
    { const g = R(fresh({ wf: 'infer', stage: 'summary', layer: 'standard' }), 'keys at standard'); need(g.info.keys.length === 0, 'V5.4: no configuration key is written in a window below Expert (' + g.info.keys.join() + ')'); }
    const states = [{ wf: 'infer', stage: 'proc', layer: 'expert' }, { wf: 'full', stage: 'sim', layer: 'expert' }, { wf: 'infer', stage: 'summary', layer: 'expert' }, { wf: 'infer', stage: 'flow', pf: true, layer: 'author' }, { wf: 'infer', stage: 'flow', dlg: 'new', nf: { name: '', parent: '' } }];
    for (const st of states) { const r = R(fresh(st), 'keys ' + JSON.stringify(st)); r.info.keys.forEach((k) => shown.add(k)); }
    need(shown.size >= 10 && [...shown].every((k) => TABLE.indexOf(k) >= 0), 'V16.6: every key shown is in the table of proposed keys: ' + [...shown].filter((k) => TABLE.indexOf(k) < 0).join(', '));
    console.log('proposed keys shown: ' + [...shown].join(', ')); }
}

// ================================================================= B: display names
need(NAMES.arms.A1 && NAMES.arms.A2 && NAMES.arms.A5, 'B: the arms named in names.json');
TOURS.tours.forEach((t) => { scan('tour ' + t.id, nm(t.title) + ' ' + nm(t.about)); t.steps.forEach((s) => { scan('tour ' + t.id, nm(s.title)); LAYERS.forEach((l) => scan('tour ' + t.id + '/' + l, nm(s.text[l]))); }); });
scan('tours data', nm(TOURS.data)); PAGE.split('\n').forEach((l, i) => scan('page line ' + (i + 1), l));
need(!/@(synth|A\d)@/.test(PAGE), 'B: the page has its names filled');

// ================================================================= C: the architecture layout (V3.4, V3.5)
const XR0 = new Function('DCLogic', M.code + '\nreturn XDB;')(DCLogic);
const ARCH_OK = new Set(['cr.pick', 'goUp', 'goEnc', 'goFlow', 'goStem', 'goHead', 'es.pick', 'ft.pick', 'pt.pick', 'hr.pick', 'rr.pick', 'fr.pick', 'fr.enter', 'fr.leave']);
// the search's ranges as the model builder's space.js gives them, independently of the frame: default_joint_space for the
// shape, the overrides through apply_overrides; the synthetic project's from synth.json
const SYNJ = JSON.parse(fs.readFileSync(TOOL + '/hpc/pipeline/projects/synth/synth.json', 'utf8'));
// the configuration keys of the pipeline that runs (sci/pipeline, D-237): SCHEMA and SCHEMA_SYNTHETIC of its config.py
const PCFG = fs.readFileSync((process.env.PIPELINE || '/home/claude/wt-pipeline') + '/hpc/pipeline/config.py', 'utf8');
const PKEYS = new Set([...PCFG.slice(PCFG.indexOf('SCHEMA = ('), PCFG.indexOf('_GAP_MODES =')).matchAll(/\("([a-z_.]+)", "/g)].map((m) => m[1]).concat(['synthetic.searches', 'searches', 'search.space_overrides']));
const fmtC = (a, v) => fmtC0(a, v).replace(/^-/, '\u2212').replace(/^(\d+)(\d{3})$/, '$1\u2009$2');   // U7: the kit's true minus
const fmtC0 = (a, v) => { if (a.kind === 'cat') { const l = (a.levels || []).filter((x) => x[0] === v)[0]; return l ? l[1] : String(v); }
  if (a.kind === 'int') return String(Math.round(v)); if (a.logUI) return v < 1e-3 ? v.toExponential(0).replace('e-', 'e\u2212') : String(Number(v.toPrecision(2)));
  return String(Number(Number(v).toFixed(3))); };
function expectRanges(src) {
  const shape = src === 'synth' ? SYNJ.search.shape_anchors : { p: 4, d_theta: 4, embedding_dim: 64 }, ov = src === 'synth' ? SYNJ.search.space_overrides : {};
  const ap = SPACE.applyOverrides(SPACE.defaults(shape).ranges, ov, SPACE.campaigns()); need(ap.errors.length === 0, 'C: the overrides apply (' + src + ')'); return ap; }
// the layout in the workflows that show it: the full pipeline (setting up a training), Diagnose a model, and Infer from a recording
// (there the layout is placed in the Model step through the layouts editor: that workflow has no Architecture step)
for (const src of ['synth', 'demo']) for (const [wf, stage, lay] of [['full', 'arch', {}], ['diag', 'arch', {}]]) for (const layer of LAYERS) for (const p of [[], ['enc'], ['enc', 'block', 0], ['enc', 'stem'], ['enc', 'head'], ['flow'], ['flow', 'tr', 2]]) {
  c.setState({ src, wf, layer, stage, lay, path: p, comp: null, archEx: null, xp: true, setOpen: false });
  const { v, info } = R(c, 'arch ' + src + '/' + wf + '/' + layer + '/' + p.join('.'));
  need(info.archInputs === 0, 'C: no input in the architecture layout (' + wf + ', ' + layer + ')');
  need(info.archEvents.every((h) => ARCH_OK.has(h)), 'C: only navigation and the explanations act in the layout: ' + info.archEvents.filter((h) => !ARCH_OK.has(h)).join(','));
  need(v.hpRows.every((h) => Object.keys(h).every((k) => typeof h[k] !== 'function' || k === 'pick')) && v.rangeRows.every((h) => Object.keys(h).every((k) => typeof h[k] !== 'function' || k === 'pick')),
    'C, V3.4: the values and the ranges are read only (no stepper, no slider)');
  const searched = wf === 'full';
  need(info.holes.has('rangeRows') === searched && info.holes.has('hpRows') === !searched && info.tours.has('arch-ranges') === searched,
    'V3.4: the ranges where the architecture is searched and trained, the values where a model is loaded (' + wf + ')');
  if (searched && !p.length) {
    // grouped Encoder, Flow, Training; Standard and below the main ones, Expert and Author also the GP's and the tuner's
    const heads = v.rangeRows.filter((r) => r.head).map((r) => r.head), subs = v.rangeRows.filter((r) => r.sub).map((r) => r.sub), hi = layer === 'expert' || layer === 'author';
    need(JSON.stringify(heads) === JSON.stringify(['Encoder', 'Flow', 'Training']), 'V3.4: the groups at ' + layer + ': ' + heads.join(', '));
    need(!hi || JSON.stringify(subs) === JSON.stringify(['Optimiser', 'Metric term', 'Replicate term']), 'V3.4: the training\'s loss terms at ' + layer + ': ' + subs.join(', '));
    const ap = expectRanges(src), ids = v.rangeRows.map((r) => r.id);
    const want = SPACE.AXES.filter((a) => a.kind !== 'switch' && (hi || ['encoder', 'flow', 'optimiser'].indexOf(a.block) >= 0)).map((a) => a.key);
    need(want.every((k) => ids.indexOf(k) >= 0) && ['conditioner_hidden_layers', 'num_bins'].every((k) => ids.indexOf(k) >= 0)
      && (hi || !ids.some((k) => /lambda|margin|loss_type|n_initial|shape_anchor|n_posterior/.test(k))), 'V3.4: the parameters shown at ' + layer + ' (' + ids.length + ')');
    v.rangeRows.forEach((r) => { const a = SPACE.BY[r.id], X = explainFor(XR0, r.id, layer);
      need(X.found, 'V3.4: ' + r.id + ' has its explanation');
      if (a) { const rr = ap.ranges[a.key], heldAll = (src === 'synth' ? ['S-A1', 'S-A2-only', 'S-A5-only'] : ['S-A1', 'S-A2-only', 'S-A5-only']).every((cn) => ap.camps[cn].pinned[a.key] !== undefined);
        const exp = heldAll ? 'held at ' + fmtC(a, ap.camps['S-A1'].pinned[a.key] == null ? rr[0] : ap.camps['S-A1'].pinned[a.key])
          : a.kind === 'cat' ? rr.map((x) => fmtC(a, x)).join(' or ') : rr[0] === rr[1] ? fmtC(a, rr[0]) : fmtC(a, rr[0]) + ' \u2013 ' + fmtC(a, rr[1]);   // U7: an en dash
        need(r.value === exp, 'V3.4: ' + a.key + ' "name: min to max" from space.js: ' + r.value + ' (expected ' + exp + ')');
        need(a.kind === 'cat' || heldAll || /log scale|integers|linear scale/.test(r.note), 'V3.4: ' + a.key + ' with its unit or scale (' + r.note + ')');
        if (X.unit && !heldAll) need(r.note.indexOf(X.unit) === 0, 'V3.4: ' + a.key + ' carries its unit ' + X.unit); } });
    // D-236 (V6.5): "The GP's search" and "Training", every number recomputed here from the configuration
    need(info.tours.has('arch-gp') && info.tours.has('arch-training'), 'V6.5: the GP\'s search and the training in the architecture window (' + layer + ')');
    need(v.gpRows.length === (hi ? 11 : 3) && v.gpRows.slice(0, 3).map((r) => r.fid).join() === 'n0,rounds,per', 'V6.5: the three budget numbers in every layer, the rest from Expert up (' + v.gpRows.length + ')');
    [...v.gpRows, ...v.trRows].forEach((r) => { need(r.key.split(', ').every((k) => PKEYS.has(k.replace(/: batch_size_npe$/, '').replace(/^search\.\*$/, 'search.n_initial_points'))) && r.tip.indexOf('key: ' + r.key) >= 0,
      'V6.5: ' + r.label + ' names its configuration key on hover, a key of sci/pipeline\'s config.py (' + r.key + ')'); });
    need(!v.trRows.some((r) => /step/i.test(r.label)), 'V6.5: no steps per epoch (no key holds the training rows)');
    if (src === 'synth') { const S_ = SYNJ.search, BF = SYNJ.best_fit, gv = (fid) => ([...v.gpRows, ...v.trRows].filter((r) => r.fid === fid)[0] || {}).value;
      const tps = S_.n_initial_points + S_.gp_rounds * S_.trials_per_round, ns = SYNJ.synthetic.searches.length, nm2 = BF.member_seeds.length;
      need(gv('n0') === String(S_.n_initial_points) && gv('rounds') === String(S_.gp_rounds) && gv('per') === String(S_.trials_per_round), 'V6.5: the budget is synth.json\'s');
      need(gv('tps') === String(tps) && gv('ns') === String(ns) && gv('tall') === String(tps * ns) && gv('mem') === String(nm2) && gv('fin') === String(nm2 * ns)
        && gv('tep') === String(S_.trial.epochs) && gv('tpa') === String(S_.trial.passes) && gv('mep') === String(BF.epochs) && gv('mpa') === String(BF.passes) && gv('pat') === String(BF.patience_epochs)
        && gv('bs') === SPACE.defaults(S_.shape_anchors).ranges.batch_size_npe.map((x) => String(x).replace(/^(\d+)(\d{3})$/, '$1\u2009$2')).join(', ').replace(/, ([^,]*)$/, ' or $1') + ' (searched)',
        'V6.5: the computed numbers equal the formulas recomputed from synth.json: ' + ['tps', 'ns', 'tall', 'mem', 'fin', 'tep', 'mep', 'pat', 'bs'].map((k) => k + '=' + gv(k)).join(' '));
      if (hi) need(gv('gpseed') === String(S_.gp_seed) && gv('trseed') === String(S_.train_seed) && gv('noise') === (S_.gp_noise_sigma == null ? 'not set' : String(S_.gp_noise_sigma))
        && gv('conc') === String(S_.max_concurrent_trials) && gv('totw') === String(S_.max_total_walltime_h) && gv('ap') === String(S_.shape_anchors.p), 'V6.5: the GP\'s other keys; an empty one reads not set');
      const tr = v.trRows.filter((r) => r.fid === 'tall')[0]; tr.enter(); const rf = R(c, 'formula'); need(rf.v.fxLine === 'Trials in all = trials per search \u00d7 searches = ' + tps + ' \u00d7 ' + ns + ' = ' + tps * ns && rf.v.fxKey.indexOf('synthetic.searches') > 0,
        'V6.5: the formula on hover and focus: ' + rf.v.fxLine); tr.leave(); }
    if (src === 'synth') { const g = (id) => (v.rangeRows.filter((r) => r.id === id)[0] || {}).value;
      need(g('depth_exponent') === '3 \u2013 5' && g('embedding_size') === '16 \u2013 64' && g('head_pool_ops') === 'mean or mean + max + std', 'V3.4: the synthetic project\'s overrides (depth 3 to 5, embedding 16 to 64, both poolings)'); }
    need(info.hrefs.some((h) => h.arch && h.href === 'Builder.dc.html#settings' && h.tour === 'ent-builder-settings') && /ranges are set there only/.test(infoText(c, null, v.entBuild[0].info)),
      'V3.4, V5.2: the entry of the model builder; ranges are set there only (its information)');
    // selecting a range shows its explanation and changes nothing
    const r0 = v.rangeRows.filter((r) => r.id === 'lr')[0]; r0.pick(); const rp = R(c, 'arch range lr'); need(rp.v.infoTitle === explainFor(XR0, 'lr', layer).name && rp.v.archSecs.length > 0 && rp.v.rangeRows.filter((r) => r.id === 'lr')[0].value === r0.value, 'V3.4: a range opens its explanation, unchanged');
    c.setState({ archEx: null }); }
  if (!searched && !p.length) { const hp0 = JSON.stringify(c.state.hp || null);
    v.hpRows.forEach((h) => { h.pick(); const rp = R(c, 'arch value ' + h.id); const X = explainFor(XR0, h.id, layer);
      need(JSON.stringify(c.state.hp || null) === hp0 && rp.v.infoTitle === X.name && rp.v.archSecs.length === X.sections.length && rp.info.holes.has('archSecs'),
        'C: selecting ' + h.id + ' shows its explanation in the layout\'s panel and changes nothing');
      c.setState({ xp: false }); const ro = R(c, 'arch value off'); need(!ro.info.holes.has('archSecs') && ro.v.infoTitle === X.name, 'C: Explanations off (settings) hides it'); c.setState({ xp: true }); });
    c.setState({ archEx: null }); }
  need(info.tours.has('arch'), 'C: the layout is shown in ' + wf);
  const loadedWf = wf !== 'full', txt = info.archTexts.join(' | ');
  need(loadedWf === /A loaded model can be looked at, not changed\./.test(infoText(c, 'infoArch')) && v.entBuild[0].word === (loadedWf ? 'Model loaded' : 'Default ranges'), 'C: a loaded model is read only, said in the step\'s information, in ' + wf + ' (' + v.entBuild[0].word + ')');
  need(info.hrefs.filter((h) => h.arch).map((h) => h.href).join() === (loadedWf ? 'Builder.dc.html#settings,Builder.dc.html#results,Builder.dc.html' : 'Builder.dc.html#settings,Builder.dc.html'), 'C, V5.2: the model builder by its entry in ' + wf);
  need(/its simple view, read only/.test(infoText(c, null, v.entBuild[0].info)), 'C: the simple view, in the entry\'s information');
  need(!info.hrefs.some((h) => h.arch && h.href === 'Arms.dc.html') && !/arch-arms/.test(M.markup), 'V3.5: no "Compare the three arms" in the architecture window');
  need(info.holes.has('infoWhat') && txt.includes(v.infoTitle), 'C: explanations on by default, with the title');
}
need(!/data-tour="arch-explain"/.test(M.markup), 'V1: the architecture window has no Explanations switch of its own: it is the settings menu\'s');
// D-238: the Model step and its links are gone; the Results step links to its three layouts (checked above)

// ================================================================= D: the sources, the model file, the project file and its panel
// D-232: no Load step; D-242 (V16.3): the recordings and the simulations are LISTS of labelled sources, named in the steps that
// use them; the model file in Results; the project file belongs to the project (its panel shows where it is and its folder)
c.setState({ src: 'synth', layer: 'guided', wf: 'infer', stage: 'proc', srcs: { recs: [], sims: [] }, loaded: {}, pfile: false, seen: {}, route: null });
{ let { v, info } = R(c, 'proc infer');
  need(info.tours.has('src-recs') && v.srcRecs.rows.length === 0 && v.srcRecs.key === 'data.recordings[]', 'D: the Processing step holds the list of the recordings\' sources, empty here');
  const p0 = v.flow.filter((f) => f.key === 'proc')[0]; need(p0.st === 'todo' && /^Not set/.test(p0.stReason), 'V16.5d: no source: Processing is not started, "not set" (' + p0.stReason + ')');
  need(v.pfParts.map((p) => p.label).join() === 'Data,Preprocessing,Architecture and search,Training,Where it runs' && v.pfParts.every((p) => p.state !== 'set'), 'D: five parts, none set');
  v.srcRecs.openAdd(); v = c.renderVals(); v.srcRecs.picks[0].pick(); v = c.renderVals(); need(v.srcRecs.addLabel === 'R0' || v.srcRecs.addLabel.length > 0, 'V16.3: the label defaults to the folder\'s name');
  v.srcRecs.addGo(); ({ v, info } = R(c, 'proc one source'));
  need(v.srcRecs.rows.length === 1 && v.srcRecs.rows[0].known && /windows/.test(v.srcRecs.rows[0].found), 'D: the source is listed with what was found in it: ' + v.srcRecs.rows[0].found);
  c.setState({ stage: 'results' }); ({ v, info } = R(c, 'model file')); need(info.tours.has('file-model') && v.fileModel[0].label === 'Model file', 'D: the Results step chooses the model file');
  v.fileModel[0].pick(); v = c.renderVals();
  need(v.pfParts.map((p) => p.state).join() === 'set,set,set,set,not needed', 'D: a loaded model sets data, preprocessing, architecture, training: ' + v.pfParts.map((p) => p.state).join());
  c.setState({ wf: 'full', srcs: { recs: [], sims: [] }, seen: {}, stage: 'sim' }); ({ v, info } = R(c, 'sim sources'));
  need(info.tours.has('src-sims') && v.srcSims.key === 'data.simulations[]' && info.tours.has('sim-nums'), 'D: the Simulation step holds the list of the simulations\' sources and the numbers');
  need(v.pfParts.every((p) => p.state === 'open'), 'D: full pipeline, every part open');
  v.srcSims.openAdd(); v = c.renderVals(); v.srcSims.picks[0].pick(); v = c.renderVals(); v.srcSims.addGo(); v = c.renderVals(); need(v.pfParts[0].state === 'open', 'D: data still open with the simulations only');
  v.srcRecs.openAdd(); v = c.renderVals(); v.srcRecs.picks[0].pick(); v = c.renderVals(); v.srcRecs.addGo(); v = c.renderVals(); need(v.pfParts[0].state === 'set', 'D: data set once both lists hold a source');
  ['Processing', 'Architecture'].forEach((l) => { c.renderVals().flow.filter((f) => f.label === l)[0].pick(); });
  c.setState({ route: 'cluster' }); v = c.renderVals(); need(v.pfParts.every((p) => p.state === 'set'), 'D: each step writes its part: ' + v.pfParts.map((p) => p.state).join());
  c.setState({ srcs: null, loaded: null, seen: {}, route: null, pfile: false, stage: 'flow', pf: true }); ({ v, info } = R(c, 'pf panel'));
  need(!info.tours.has('pf-switch') && !info.texts.includes('I already have a project file'), 'V16.5c: the switch "I already have a project file" has left the panel');
  need(info.tours.has('pf-where') && info.texts.includes(v.pfPath) && /\/project\.json$/.test(v.pfPath) && v.pfPath.indexOf(v.projDir) === 0, 'V16.5f: the panel shows where the file is: ' + v.pfPath);
  const tree = v.ptree.map((q) => q.name).join(' '); need(tree === 'project.json config/ processed/<label>/ analysis/<label>/ results/ exports/ jobs/ logs/' && v.ptree.every((q) => q.what.length > 8 && info.texts.includes(q.what)),
    'V16.5: the project folder\'s tree with what each folder holds: ' + tree);
  need(info.texts.includes('folder names proposed') && info.texts.includes(v.pfCount), 'V16.5: the folder names marked proposed; the file growing as before');
  c.setState({ pfile: false, pf: false });
  for (const wf of WFS) { c.setState({ wf, stage: 'flow' }); const vv = c.renderVals(); need(typeof vv.togglePf === 'function', 'D: the panel opens from ' + wf);
    vv.flow.forEach((f) => { f.pick(); const ii = R(c, 'pf-btn ' + wf).info; need(ii.tours.has('pf-btn'), 'D: the Project file button in every step'); }); }
  c.setState({ loaded: null, srcs: null }); }

// ================================================================= E: the Run step
// block V5 (point 2): the Model part's run in the forms block E5's engine returns; replaces the three stages (smoke tests, dry runs, the
// whole chain) and the kit's stepper, which are gone from the window
const ENG = fs.readFileSync(path.join(HERE, '..', '..', '..', '..', 'sbitool', 'pipeline_run.py'), 'utf8'), keysOf = (o) => Object.keys(o).sort().join();
const tick = (k) => { for (let i = 0; i < k; i++) { now += 150; [...INTERVALS.values()].forEach((f) => f()); } };
// the engine's own keys and words, read from its source
{ const dictAfter = (a) => { const i = ENG.indexOf(a), s0 = ENG.slice(i, ENG.indexOf('}\n', i)); return [...s0.matchAll(/"(\w+)":/g)].map((m) => m[1]).sort().join(); };
  for (const src of ['synth', 'demo']) { const x = new M.Component({}); x.setState({ entered: true, src, wf: 'full', stage: 'run', route: 'local', pl: { f: src === 'synth' ? 5.4 : 8.4, on: true, until: 'evaluation', started: '2026-12-30T10:00:00Z' } }); x.renderVals(); const E = x._plEng, D = E.describe;
    need(keysOf(D) === dictAfter('    out = {"config": cfg, "work_root"'), 'V5.2: describe\'s keys are the engine\'s: ' + keysOf(D) + ' / ' + dictAfter('    out = {"config": cfg, "work_root"'));
    need(D.stages.every((q) => keysOf(q) === 'detail,jobs_done,jobs_total,name,state' && ['not run', 'running', 'done', 'failed'].indexOf(q.state) >= 0) && /NOT_RUN, RUNNING, DONE, FAILED = "not run", "running", "done", "failed"/.test(ENG), 'V5.2: a stage\'s keys and its four states');
    need(keysOf(D.search) === 'best,trials_done,trials_total' && keysOf(D.running) === 'out_dir,pid,route,started_utc' && keysOf(D.model) === 'exported_utc,found,path' && D.models.every((q) => keysOf(q) === 'bundle,evaluated,name'), 'V5.2: search, running, model and models in the engine\'s keys');
    need(keysOf(E.estimate) === dictAfter('    return {"trials": trials,'), 'V5.2: estimate\'s keys: ' + keysOf(E.estimate));
    need(E.problems('local').every((q) => ['severity', 'name', 'line', 'what', 'key'].every((k) => k in q)) && E.problems('local').some((q) => q.name === /ADVICE = "([^"]+)"/.exec(ENG)[1] && q.severity === 'advise') && E.problems('cluster').some((q) => q.name === 'A run is in progress' && q.severity === 'advise'), 'V5.2: problems in the engine\'s form; D-336\'s advice is advice');
    x.setState({ pl: { f: 0.01, on: true, until: 'evaluation' } }); x.renderVals(); need(x._plEng.describe.stages[0].state === 'running' && x._plEng.describe.stages[0].detail === 'starting' && /STARTING = "starting"/.test(ENG), 'V5.2: a run that has begun no job: running, starting');
    const rs = R(x, 'V5 starting ' + src); need(rs.info.texts.includes('Starting'), 'V5.2: and the page says Starting'); } }
// the stages are the pipeline's own graph for synth.json (stages.default_graph), then the evaluation; the counts and the time as the engine
// counts them
{ const PY = `
import json, sys, math
sys.path.insert(0, '${TOOL}/hpc/pipeline')
import config as C, stages as S
c = C.load_config('${TOOL}/hpc/pipeline/projects/synth/synth.json', synthetic_ok=True)
s, b = c.data['search'], c.data['best_fit']
print(json.dumps({'stages': [g.name for g in S.topological_order(S.default_graph(c))]}))
`; let o = null; try { o = JSON.parse(cp.execFileSync(PYTHON, ['-c', PY], { encoding: 'utf8' })); } catch (e) { need(false, 'V5.2: the graph read: ' + String(e).slice(0, 200)); }
  const x = new M.Component({}); x.setState({ entered: true, src: 'synth', wf: 'full', stage: 'run' }); x.renderVals(); const E = x._plEng, S_ = JSON.parse(fs.readFileSync(TOOL + '/hpc/pipeline/projects/synth/synth.json', 'utf8')), per = S_.search.n_initial_points + S_.search.gp_rounds * S_.search.trials_per_round, nS = S_.synthetic.searches.length, M9 = S_.best_fit.member_seeds.length;
  need(o && E.describe.stages.map((q) => q.name).slice().sort().join() === o.stages.concat(['evaluation']).sort().join() && E.describe.stages[E.describe.stages.length - 1].name === 'evaluation', 'V5.2: the stages are the pipeline\'s graph and the evaluation: ' + E.describe.stages.map((q) => q.name).join());
  need(o && E.describe.stages.map((q) => q.name).join() === o.stages.concat(['evaluation']).join(), 'V5.2: in the pipeline\'s own order');
  need(E.estimate.trials === per * nS && E.estimate.epochs === per * nS * S_.search.trial.epochs + nS * M9 * S_.best_fit.epochs && E.estimate.simulations === S_.synthetic.sim.n_theta * S_.synthetic.sim.n_windows * S_.synthetic.builder.wells_per_donor && E.estimate.seconds === null && ENG.indexOf(E.estimate.why_none) > 0, 'V5.2: the estimate counted as the engine counts it; no time, with the engine\'s reason');
  x.setState({ src: 'demo' }); const v = x.renderVals(); need(x._plEng.estimate.seconds > 0 && /^about \d+ (d|h|min)/.test(v.pl.est), 'V5.2: a known time in the engine\'s words (' + v.pl.est + ')'); }
// the window: the choice, the one line, the estimate; nothing run
for (const src of ['synth', 'demo']) for (const L of LAYERS) { const x = new M.Component({}); x.setState({ entered: true, src, wf: 'full', layer: L, stage: 'run' }); const { v, info } = R(x, 'V5 none');
  need(v.routes.map((q) => q.label).join() === 'This computer,The cluster' && info.texts.filter((q) => /recommended/.test(q)).join() === 'The cluster is recommended' && info.texts.some((q) => q.indexOf('This computer: ' + v.pl.est) === 0) && !info.tours.has('pl-start') && !info.tours.has('pl-write'), 'V5.2: two places, ONE line, the estimate beside it (' + L + ')'); }
// on this computer: Start, a second start refused, the stages, Stop, going on, the end, Load results, the model with its date
{ const x = new M.Component({}); x.setState({ entered: true, src: 'synth', wf: 'full', layer: 'guided', stage: 'run', route: 'local' }); let { v, info } = R(x, 'V5 local');
  need(v.pl.lanes.map((q) => q.label).join() === 'Data,Search,Training,Evaluation' && v.pl.lanes.reduce((a, q) => a + q.rows.length, 0) === x._plEng.describe.stages.length && info.tours.has('pl-start') && !info.tours.has('pl-stop') && !info.tours.has('pl-load'), 'V5.2: every stage in its column; Start, no Stop');
  v.pl.dry(); need(x.state.pl.on && x.state.pl.until === 'dry', 'V5.2: the dry run'); v.pl.start(); need(x.state.pl.until === 'dry', 'V5.2: a second start is refused also before the page is drawn again'); v = R(x, 'V5 dry').v; need(x._plEng.describe.stages.every((q) => q.state === 'not run') && !v.pl.startOn, 'V5.2: a dry run changes no stage and blocks a start'); v.pl.start(); need(x.state.pl.until === 'dry', 'V5.2: a second start is refused');
  tick(12); v = R(x, 'V5 dry done').v; need(!x.state.pl.on && v.pl.dryLabel === 'Dry run: done' && x._plEng.describe.last_report.result === 'PASS' && INTERVALS.size === 0, 'V5.2: the dry run ends');
  v.pl.start(); need(x.state.pl.on && x.state.pl.until === 'evaluation' && INTERVALS.size === 1, 'V5.2: Start goes to the evaluation'); v.pl.start(); need(INTERVALS.size === 1, 'V5.2: one run at a time');
  tick(90); ({ v, info } = R(x, 'V5 running')); const D = x._plEng.describe; need(D.stages.filter((q) => q.state === 'running').length === 1 && D.stages.findIndex((q) => q.state === 'running') === D.stages.filter((q) => q.state === 'done').length && info.tours.has('pl-stop') && !info.tours.has('pl-start') && D.search && /^\d+ of 60 trials, best [\d.]+ nats per window\.$/.test(D.stages[3].detail), 'V5.2: one stage under way, those before it done, Stop shown, the search\'s line as the engine writes it (' + D.stages[3].detail + ')');
  const f0 = x.state.pl.f; v.pl.stop(); need(!x.state.pl.on && INTERVALS.size === 0, 'V5.2: Stop'); v = R(x, 'V5 stopped').v; need(v.pl.word === 'Stopped' && x._plEng.describe.running === null && ENG.indexOf('A new start goes on from here.') > 0 && x._plEng.describe.stages.some((q) => /A new start goes on from here\.$/.test(q.detail)), 'V5.2: stopped half way, in the engine\'s words');
  v.pl.start(); need(x.state.pl.f === f0, 'V5.2: a new start goes on from there'); tick(600); ({ v, info } = R(x, 'V5 done')); need(!x.state.pl.on && x._plEng.describe.stages.every((q) => q.state === 'done') && info.tours.has('pl-load') && !info.tours.has('pl-start') && !v.pl.modelOn, 'V5.2: every stage done: Load results');
  v.pl.load(); ({ v, info } = R(x, 'V5 model')); need(v.pl.modelOn && info.tours.has('pl-model') && v.pl.mName === 'synth ' + NAMES.arms.A1 && /^\d{4}-\d\d-\d\d \d\d:\d\d UTC$/.test(v.pl.mWhen) && /\.sbibundle$/.test(v.pl.mPath) && v.pl.others.length === 4 && x._plEng.describe.model.found, 'V5.2: the model comes back, named, with its date; the run\'s others can be loaded');
  if (v.pl.others[0]) v.pl.others[0].pick(); need(R(x, 'V5 other').v.pl.mName !== 'synth ' + NAMES.arms.A1, 'V5.2: another model of the run');
  x.setState({ stage: 'results' }); need(R(x, 'V5 results').v.entRes.every((q) => q.ok), 'V5.2: with the model the results open'); x.componentWillUnmount(); INTERVALS.clear(); }
// the tour of the run: however long its reader takes, the search is still under way when the tour says Stop, and a new start goes on
{ const x = new M.Component({}); x.setState({ entered: true }); x.renderVals(); x._tourDo.setup_runlocal(); x._tourDo.pickLocal(); x.renderVals(); x._tourDo.plStart(); tick(3000); const v = R(x, 'V5 tour hold').v; need(x.state.pl.on && x._plEng.describe.stages[3].state === 'running' && v.pl.on, 'V5.6: the tour\'s run waits in the first search'); v.pl.stop(); R(x, 'V5 tour stop').v.pl.start(); tick(600); need(!x.state.pl.on && x.state.pl.f === 14, 'V5.6: and goes to its end after the stop'); x.componentWillUnmount(); INTERVALS.clear(); }
// a failed stage; no configuration of the evaluation: it alone is prevented; no pipeline file: nothing can start
{ const x = new M.Component({}); x.setState({ entered: true, src: 'synth', wf: 'full', stage: 'run', route: 'local', pl: { f: 6.4, failed: '2 of 5 members ended without a result.' } }); let { v, info } = R(x, 'V5 failed');
  need(v.pl.word === 'Failed' && info.texts.includes('2 of 5 members ended without a result.') && x._plEng.problems('local').some((q) => q.name === 'A stage failed'), 'V5.2: a failed stage says so and why');
  x.setState({ pl: {}, evFile: false }); v = R(x, 'V5 no evaluation').v; need(x._plEng.problems('local').filter((q) => q.severity === 'refuse').map((q) => q.key).join() === 'evaluation' && v.pl.startB.dis === 'false', 'V5.2: without the evaluation\'s file the run can still start'); v.pl.start(); need(x.state.pl.until === 'chain', 'V5.2: up to the training'); tick(600); v = R(x, 'V5 chain').v;
  need(x._plEng.describe.stages.slice(-1)[0].state === 'not run' && x._plEng.describe.stages.slice(0, -1).every((q) => q.state === 'done') && !v.pl.loadOn, 'V5.2: and gives no model file');
  x.setState({ pl: {}, evFile: undefined, pipe: false }); v = R(x, 'V5 no file').v; v.pl.start(); need(v.pl.startB.dis === 'true' && !x.state.pl.on && x._plEng.describe.stages.length === 0 && x._plEng.estimate.trials === null, 'V5.2: no pipeline file: no stage, no start'); x.componentWillUnmount(); INTERVALS.clear(); }
// the cluster: Write the job, the three files, a job for the cluster, Load results
{ const x = new M.Component({}); x.setState({ entered: true, src: 'synth', wf: 'full', stage: 'run', route: 'cluster' }); let { v, info } = R(x, 'V5 cluster'); need(info.tours.has('pl-write') && !info.tours.has('pl-job') && !info.tours.has('pl-load') && info.texts.includes('Write the job'), 'V5.2: the cluster: Write the job');
  v.pl.destIn({ target: { value: 'relative' } }); v = R(x, 'V5 dest').v; v.pl.write(); need(v.pl.writeB.dis === 'true' && !x.state.pl.job && /absolute/.test(v.pl.destErr), 'V5.2: a folder that is not an absolute path is refused'); v.pl.destIn({ target: { value: '/home/you/job' } }); R(x, 'V5 dest 2').v.pl.write();
  ({ v, info } = R(x, 'V5 job')); need(x.state.pl.job.paths.join() === '/home/you/job/synth.json,/home/you/job/synth_rec_eval.json,/home/you/job/COMMANDS.txt' && /COMMANDS_FILE = "COMMANDS.txt"/.test(ENG) && /EVAL_SUFFIX = "_rec_eval.json"/.test(ENG) && info.tours.has('pl-job') && info.texts.includes('A job for the cluster') && info.tours.has('pl-load'), 'V5.2, V5.5: the job\'s three files; it reads A job for the cluster');
  need(v.flow.filter((f) => f.key === 'run')[0].st === 'attn', 'V5.2: the step waits for its results'); v.pl.load(); v = R(x, 'V5 job loaded').v; need(v.pl.modelOn && v.flow.filter((f) => f.key === 'run')[0].st === 'done', 'V5.2: Load results brings the model back'); x.componentWillUnmount(); }
// point 3: the evaluation's settings: exactly the keys the pipeline's reader requires (ev_rec_config.py KEYS, GATE_KEYS, JOB_KINDS), proposed,
// each with its explanation, none editable; the synthetic project's values are its file's
{ const PY = `
import json, sys
sys.path.insert(0, '${path.join(HERE, '..', '..', '..', '..')}/hpc/pipeline/evaluation')
import ev_rec_config as E
print(json.dumps([k for k in E.KEYS if k not in ('gate', 'jobs')] + ['gate.' + k for k in E.GATE_KEYS] + ['jobs.queue'] + ['jobs.' + k for k in E.JOB_KINDS]))
`; let K = null; try { K = JSON.parse(cp.execFileSync(PYTHON, ['-c', PY], { encoding: 'utf8' })); } catch (e) { need(false, 'V5.3: the reader\'s keys: ' + String(e).slice(0, 200)); }
  for (const src of ['synth', 'demo']) { const x = new M.Component({}); x.setState({ entered: true, src, wf: 'full', stage: 'run', layer: 'expert', evOpen: true }); const { v, info } = R(x, 'V5 eval'), rows = v.evGroups.reduce((a, g) => a.concat(g.rows), []);
    need(K && rows.map((q) => q.key).slice().sort().join() === K.slice().sort().join(), 'V5.3: the group holds the pipeline\'s required keys and no other: ' + rows.map((q) => q.key).join());
    need(info.texts.includes('proposed') && info.tours.has('ev-groups') && rows.every((q) => q.value.length && typeof q.mount === 'function' && infoText(x, null, q.mount).length > 20 && Object.keys(q).every((k) => k === 'mount' || typeof q[k] !== 'function')), 'V5.3: marked proposed; every key has a value and an explanation; none can be changed');
    if (src === 'synth') { const J = JSON.parse(fs.readFileSync(TOOL + '/hpc/pipeline/projects/synth/synth_rec_eval.json', 'utf8')), g = (k) => (rows.filter((q) => q.key === k)[0] || {}).value; need(g('oracle_tol') === String(J.oracle_tol) && g('gate.alpha') === String(J.gate.alpha) && g('level') === String(J.level) && g('edge_eps') === String(J.edge_eps) && g('gate.donor_fracs') === J.gate.donor_fracs.join(', ') && g('seed') === String(J.seed), 'V5.3: the synthetic project\'s values are its file\'s'); } } }
// the cluster: keys in config.py's schema, the cross rule on passing and failing values, against config.validate
const CFG = fs.readFileSync(TOOL + '/hpc/pipeline/config.py', 'utf8');
const block = (name) => { const a = CFG.indexOf(name + ' = ('); let d = 0, i = CFG.indexOf('(', a); for (let k = i; k < CFG.length; k++) { if (CFG[k] === '(') d++; if (CFG[k] === ')') { d--; if (!d) return CFG.slice(i, k); } } };
const SYN_SRC = CFG.slice(CFG.indexOf('SCHEMA_SYNTHETIC = tuple('), CFG.indexOf('_GAP_MODES ='));
const KEYS = new Set([...block('SCHEMA').matchAll(/\("([a-z_.]+)", "/g)].map((m) => m[1]).concat([...SYN_SRC.matchAll(/\("([a-z_.]+)", "/g)].map((m) => m[1])));
need(KEYS.has('resources.max_cores') && KEYS.has('search.trial.ncpus') && KEYS.size > 100, 'E: the schema parsed from config.py (' + KEYS.size + ' keys)');
function leaves(o, p, out) { Object.keys(o).forEach((k) => { const v = o[k], q = p ? p + '.' + k : k; if (v && typeof v === 'object' && !Array.isArray(v)) leaves(v, q, out); else out.push(q); }); return out; }
const CASES = [];
// V7.4, U9 (D-314): the kit's Problems block in the page: "Problems n", one row per problem; opened, it says what and why, its
// cause leads to the setting, and pressing the fix removes the problem
function probBlock(c, v) { const pg = mountPage(c), box = pg.doc.createElement('div'); pg.root.appendChild(box); v.setClProbs(box); const P = v.clProbs, keep = c.state.cl;
  need(box.querySelectorAll('.kt-prb').length === P.length && box.querySelector('.kt-dl').textContent === 'Problems ' + P.length + ' ' + P.length + ' cannot be written' && box.querySelectorAll('.kt-sev').every((e) => e.textContent === 'cannot be written'), 'V7.4: the kit\'s block: ' + box.textContent.slice(0, 120));
  P.forEach((p) => { c.setState({ cl: keep }); pg.sync(); if (!box.querySelector('.kt-prd')) box.querySelector('[data-tour="prob-' + p.id + '"] .kt-prh').click();
    const d = box.querySelector('.kt-prd'); need(!!d && d.textContent.indexOf(p.t) === 0 && d.textContent.indexOf(p.why) > 0 && c.renderVals().clRows.some((q) => q.tour === p.at), 'V7.4: opened, a problem says what, why and which setting: ' + p.id);
    box.querySelector('.kt-fix').click(); need(!c.renderVals().clProbs.some((q) => q.id === p.id), 'V7.4: its fix removes it: ' + p.id + ' ' + JSON.stringify(c.state.cl)); c.setState({ cl: keep }); pg.sync(); const h = box.querySelector('[data-tour="prob-' + p.id + '"] .kt-prh'); if (h && h.getAttribute('aria-expanded') === 'true') h.click(); });
  c.setState({ cl: keep }); c.renderVals().setClProbs(null); pg.off(); }
for (const src of ['synth', 'demo']) {
  c.setState({ src, wf: 'full', stage: 'run', route: 'cluster', cl: null, pl: null, copied: false, layer: 'guided', clOpen: true, fileOpen: true });
  let { v, info } = R(c, 'cluster ' + src);
  const keys = leaves(JSON.parse(v.clJson), '', []);
  need(keys.every((k) => KEYS.has(k)), 'E: every key of the block is in config.py SCHEMA: ' + keys.filter((k) => !KEYS.has(k)).join(','));
  ['paths.work_root', 'envs.train', 'resources.max_cores', 'driver.ncpus', 'search.trial.ncpus', 'search.max_concurrent_trials', 'best_fit.ncpus'].forEach((k) => need(keys.indexOf(k) >= 0, 'E: the block writes ' + k));
  need(v.clFolders.length === 4 && v.clFolders.every((q) => q.keys.length > 5) && info.tours.has('cl-folders'), 'E: the folders, each with its key of the schema (shown from Expert on)');
  need(v.clRows.length >= 10 && info.tours.has('cl-copy'), 'E: the submission settings and Copy');
  need(v.clOk, 'E: the source\'s values pass the rule (' + src + ')');
  v.copy(); need(c.state.copied && CLIP === v.clJson, 'E: Copy writes the block');
  CASES.push({ src, block: JSON.parse(v.clJson), frame: v.clProbs.map((p) => p.t) });
  const bad = [{ max_cores: 10 }, { max_cores: 12, driver: 4, tn: 8 }, { max_cores: 11, driver: 4, tn: 6, bfn: 8 }, { max_cores: 120, driver: 4, tn: 8, bfn: 8 },
    { max_cores: 13, driver: 4, tn: 8, bfn: 9 }, { max_cores: 64, driver: 4, tn: 60, bfn: 2 }, { max_cores: 64, driver: 4, tn: 61 }];
  if (src === 'demo') bad.push({ capA2: 16 }, { capA2: 256 }, { capA1: 64, tn: 64, bfn: 16, max_cores: 70 }, { capA5: 32, tn: 32, bfn: 16 }, { capA5: 16, tn: 32 });
  bad.forEach((b) => { c.setState({ cl: b }); const rr = R(c, 'cluster ' + src + ' ' + JSON.stringify(b)); CASES.push({ src, set: b, block: JSON.parse(rr.v.clJson), frame: rr.v.clProbs.map((p) => p.t) });
    if (rr.v.clProbs.length) { probBlock(c, rr.v); need(rr.info.tours.has('cl-problem') && rr.v.copyDis === 'true' && rr.v.pl.writeB.dis === 'true' && (rr.v.pl.write(), !(c.state.pl || {}).job) && rr.v.dCl.on, 'E: a failing rule shows the problem and its setting, blocks Copy and the job'); } });
  // the steppers move their values
  c.setState({ cl: null }); v = c.renderVals(); v.clRows.forEach((row) => { const before = row.value; row.plus(); const after = c.renderVals().clRows.filter((q) => q.id === row.id)[0].value;
    need(after !== before, 'E: + changes ' + row.id); c.renderVals().clRows.filter((q) => q.id === row.id)[0].minus(); }); c.setState({ cl: null });
}
fs.writeFileSync(TMP + '/main_check_cases.json', JSON.stringify(CASES));
const ORACLE = `
import json, sys, copy
sys.path.insert(0, '${TOOL}/hpc/pipeline')
import config as C
def deep(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): deep(a[k], v)
        else: a[k] = v
out = []
for case in json.load(open('${TMP}/main_check_cases.json')):
    base = json.load(open('${TOOL}/hpc/pipeline/projects/' + ('synth/synth.json' if case['src'] == 'synth' else 'giulia/giulia.json')))
    base = C._strip_docs(base)
    if case['src'] != 'synth':
        base['search'].pop('campaign', None); base['search'].pop('arm', None)
    deep(base, copy.deepcopy(case['block']))
    probs = C.validate(base)
    cross = [p for p in probs if p.startswith('resources.max_cores:') or p.startswith('searches:')]
    other = [p for p in probs if p not in cross]
    out.append({'cross': cross, 'other': other})
print(json.dumps(out))
`;
{ let res = null; try { res = JSON.parse(cp.execFileSync(PYTHON, ['-c', ORACLE], { encoding: 'utf8' })); } catch (e) { need(false, 'E: the oracle (config.validate) ran: ' + String(e).slice(0, 300)); }
  if (res) { let pass = 0, fail = 0; res.forEach((o, i) => { const cs = CASES[i];
      need(o.other.length === 0, 'E: the block merged into the project file is otherwise valid: ' + o.other.slice(0, 2).join(' / '));
      need((o.cross.length > 0) === (cs.frame.length > 0) && o.cross.length === cs.frame.length, 'E: the frame\'s rule agrees with config.validate on ' + cs.src + ' ' + JSON.stringify(cs.set || {}) + ': frame ' + JSON.stringify(cs.frame) + ' code ' + JSON.stringify(o.cross));
      if (cs.frame.length) fail++; else pass++; });
    need(pass >= 3 && fail >= 8, 'E: passing (' + pass + ') and failing (' + fail + ') cases'); console.log('cross rule vs config.validate: ' + res.length + ' cases, ' + pass + ' passing, ' + fail + ' failing'); } }

// ================================================================= F: every setting's explanation, through explainFor at the current layer
{ const STUBDIR = TMP + '/main_check_stub_d232'; cp.execFileSync(PYTHON, [HERE + '/gen3.py', PROTO + '/shared/explain_stub.json', STUBDIR], { cwd: HERE, encoding: 'utf8' });
  const MS = load(STUBDIR + '/Main.dc.html'); const XS = new Function('DCLogic', MS.code + '\nreturn XDB;')(DCLogic), XR = new Function('DCLogic', M.code + '\nreturn XDB;')(DCLogic);
  const TEXTS = JSON.parse(fs.readFileSync(PROTO + '/texts/explain.json', 'utf8'));
  EXIDS.forEach((id) => {
      LAYERS.forEach((L, k) => { const e = explainFor(XS, id, L); need(e.found && e.sections.length === [1, 4, 7, 9][k], 'F: ' + id + ' at ' + L + ': ' + e.sections.length + ' sections against the stub');
      const f = explainFor(XR, id, L); need(f.found, 'F: ' + id + ' found in the texts'); });
    need(TEXTS.params[id] ? JSON.stringify(XR.params[id]) === JSON.stringify(TEXTS.params[id]) : XR.params[id] === undefined || XR.params[id].guided.startsWith('STUB'), 'F: ' + id + ' from texts/explain.json where it has it'); });
  // every id has a rendered "i" whose handler opens it in the inspector, at every layer
  const OPENED = new Set(), DEEP = new Set(), kitPlainMarks = (t) => /[_^]\{[^{}]*[_^]\{/.test(t);
  const visit = [{ wf: 'full', stage: 'sim' }, { wf: 'infer', stage: 'proc' }, { wf: 'full', stage: 'run', route: 'local' }, { wf: 'full', stage: 'run', route: 'cluster', clOpen: true },
    { wf: 'full', stage: 'run', route: 'cluster', src: 'demo', clOpen: true }, { wf: 'infer', stage: 'proc', cfg: true },
    { wf: 'infer', stage: 'results' }, { wf: 'infer', stage: 'summary' },
    { wf: 'prepro', stage: 'proc' }, { wf: 'full', stage: 'arch', pf: true }, { wf: 'full', stage: 'arch' }, { wf: 'diag', stage: 'arch' }];
  for (const L of LAYERS) for (const st of visit) { c.setState(Object.assign({ src: 'synth', layer: L, ex: null, route: null, cl: null, pl: null, clOpen: false, cfg: false, pf: false, loaded: null }, st)); const rr = R(c, 'F ' + JSON.stringify(st)), pg = mountPage(c);
    rr.info.events.forEach((e) => { const id = Object.keys(c._exF || {}).filter((k) => c._exF[k] === e.fn)[0]; if (!id) return;
      e.fn({ currentTarget: pg.tgt }); R(c, 'F open ' + id + ' ' + L); pg.sync(); OPENED.add(id + '/' + L); const X = explainFor(XR, id, L), P = pg.ex(), tx = (q) => P.querySelectorAll(q).map((y) => y.textContent);
      need(!!P && P.querySelector('.kt-popt').textContent === kitPlain(X.name) && P.querySelector('.kt-popk').textContent === 'explanation' && tx('.kt-dl').join('|') === X.sections.map((q) => q.label).join('|')
        && tx('.kt-dp').join('|') === X.sections.map((q) => kitPlain(q.text)).join('|') && P.getAttribute('aria-label') === kitPlain(X.name), 'F: ' + id + ' shown at ' + L + ' in the kit\'s popover');
      X.sections.concat([{ text: X.name }]).forEach((q) => { need(!nested(q.text), 'B6: no mark three deep: ' + id + ' ' + L); const want = (kitPlainMarks(q.text)); if (want) DEEP.add(id); });
      c.setState({ ex: null, cfg: !!st.cfg, pf: !!st.pf }); pg.sync(); need(!pg.ex(), 'F: and closed with the state'); }); pg.off(); }
  // B6: the explanations with a mark in a mark are drawn with it (a sub or sup inside a sub or sup)
  { const pg = mountPage(c); let deep = 0; for (const id of DEEP) { c.setState({ wf: 'full', stage: 'run', route: 'cluster', layer: 'expert', ex: id }); pg.sync(); const n2 = pg.ex().querySelectorAll('sub sub, sub sup, sup sub, sup sup').length; deep += n2; need(n2 > 0, 'B6: ' + id + ' drawn with its nested marks (' + n2 + ')'); }
    console.log('explanations with a mark in a mark: ' + [...DEEP].join(', ') + ' (' + deep + ' marks at Expert)');
    // what closes the popover clears the state; the layer follows while it is open
    c.setState({ ex: 'max_cores', layer: 'guided' }); pg.sync(); const g0 = pg.ex().querySelectorAll('.kt-dl').length; c.setState({ layer: 'expert' }); pg.sync(); need(pg.ex().querySelectorAll('.kt-dl').length > g0, 'F: an open explanation follows the layer');
    pg.doc.key('Escape'); need(c.state.ex === null && !pg.ex(), 'F: Escape closes it and clears the state'); c.setState({ ex: 'max_cores' }); pg.sync(); pg.ex().querySelector('[data-tour="pop-close"]').click(); need(c.state.ex === null && !pg.ex(), 'F: its button too');
    c.setState({ ex: null, layer: 'guided', route: null }); pg.off(); }
  // D-238 (V9.4): the inference's own settings left the front page for the Posteriors layout: the coordinates and the batch rows
  // are shown nowhere here any more (the draws, the seed and the span stay in the Summary)
  // D-242 (V16.4): the Summary's old illustrative table, which showed the span, the draws and the seed, is replaced by the
  // choice of batches, contents and export sets: those three are now the Posteriors layout's alone
  // block V5: the package's smoke tests are not a user's run (block E5): their explanation left the window with them
  const MOVED = ['run_stage_smoke', 'display_coordinates', 'sample_batch_rows', 'n_post_draws', 'recording_span', 'sample_seed'];
  EXIDS.filter((id) => MOVED.indexOf(id) < 0).forEach((id) => LAYERS.forEach((L) => need(OPENED.has(id + '/' + L), 'F: an i opens ' + id + ' at ' + L)));
  MOVED.forEach((id) => need(![...OPENED].some((x) => x.startsWith(id + '/')), 'V9.4: ' + id + ' is no longer on the front page'));
  // B6 in the architecture window: the two expert formulas with a mark in a mark, and no text there three deep
  { let two = 0, n3 = 0; c.setState({ wf: 'full', stage: 'arch', src: 'synth', route: null, ex: null });
    for (const L of LAYERS) { c.setState({ layer: L }); c.renderVals().rangeRows.forEach((q) => { c.setState({ archEx: q.id }); const X = explainFor(XR, q.id, L); X.sections.forEach((y) => { if (nested(y.text)) n3++; });
      c.renderVals().archSecs.forEach((y) => { const t = y.segs.map((g) => g.t).join(''); if (/w0 mkj/.test(t) && y.segs.some((g) => g.sup && g.kids.some((z) => z.sub && z.t === 'j')) || /ℝ/.test(t) && y.segs.some((g) => g.sup && g.kids.filter((z) => z.sub).length === 2)) two |= /w0 mkj/.test(t) ? 1 : 2; }); }); }
    need(two === 3 && n3 === 0, 'B6: w_{0} m^{k_{j}} and the exponent n_{ops} \u03a3_{s} w_{s} keep their inner marks at Expert (' + two + '); three deep: ' + n3); c.setState({ archEx: null, layer: 'guided' }); }
  // sub- and superscripts rendered as segments
  const sg = c._segs('h_{psi}(x) and m^{k}'); need(sg.length === 4 && sg[1].sub && sg[3].sup, 'F: _{sub} and ^{sup} as segments');
  const s2 = c._segs('m^{k_{j}}'); need(s2[1].sup && !s2[1].h && s2[1].kids.map((q) => q.t).join() === 'k,j' && s2[1].kids[1].sub && /<sup>\{\{ sg\.h \}\}<sc-for list="\{\{ sg\.kids \}\}"/.test(M.markup), 'B6: a mark in a mark keeps its own segments, and the page\'s markup writes them'); }

// ================================================================= G: one recording at a time; the Processing step
c.setState({ src: 'synth', wf: 'infer', stage: 'proc', recSel: 0, layer: 'guided', loaded: null });
{ let { v, info } = R(c, 'proc'); need(v.recs.length === 2 && v.recs.filter((q) => q.pressed === 'true').length === 1, 'G: one of the cohorts selected');
  { const pg = mountPage(c), box = pg.doc.createElement('span'); pg.root.appendChild(box); v.entProc[0].info(box); box.childNodes[0].click(); const a = pg.root.querySelector('[data-tour="prep-link"]');
    need(!!a && a.getAttribute('href') === 'Preprocess.dc.html' && a.textContent === 'How preprocessing works', 'G, V5.1: How preprocessing works is reached from the information of Processing\'s entry'); pg.off();
    const e0 = v.entProc[0]; need(e0.href === 'Processing.dc.html' && e0.main && e0.name === 'Processing', 'V3.2: the Processing step opens Processing, its primary action'); }
  // D-238: the raster and its link left the front page with the inference
  need(c.renderVals().dCfgBtn === 'block', 'G: the Processing step has its settings window');
  v.openCfg(); v = c.renderVals(); need(v.cfgItems.map((q) => q.id).join() === 'detect_method,detect_peak_sign,detect_threshold,detect_exclude_sweep_ms,excluded_electrodes,mfr_threshold_hz,electrodes_per_subset,w_size_s,gaussian_window_s,window_bins',
    'G: the Processing step\'s settings: the detection, the regions and the preprocessing, read only (' + v.cfgItems.length + ')'); v.closeCfg();
  v.recs[1].pick(); v = c.renderVals(); need(v.recNow === 'cohort R3 (gap 0.3)' && v.recs[1].pressed === 'true' && v.recs[0].pressed === 'false', 'G: selecting R3');
  need(v.srcRec.indexOf('R3') >= 0, 'G: the selection changes the recording the screens describe');
  c.setState({ src: 'demo' }); need(/its preprocessing is the model’s and is read only/.test(infoText(c, 'infoProc')), 'G: with a loaded model the values are read only, said in the information'); c.setState({ wf: 'full' }); need(!/read only\./.test(infoText(c, 'infoProc')), 'G: when setting up, they are set on the selected recording');
  v = c.renderVals(); need(v.recs.length === 3, 'G: the illustrative folder has three recordings'); c.setState({ recSel: 0 }); }

// ================================================================= A: the tutorials
const T = TOURS; need(T.frame === 'Main' && typeof T.data === 'string' && T.data.length > 40, 'A: the tour file\'s frame and data');
const DO = (c._tourMaps(), c._tourDo), OKP = c._tourOk;
const ALLTARGETS = new Set([...M.markup.matchAll(/data-tour="([^"{]+)"/g)].map((m) => m[1]));
const VISITED = new Set();
// dynamic targets (data-tour="{{ ... }}") are the per-item ones: load-*, rs-*, cs-*, cl-*, clf-*, route-*
T.tours.forEach((t) => {
  need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length, 'A: tour ' + t.id + ' has its title, about and minutes');
  need(t.steps[0].action && t.steps[0].action.startsWith('setup_'), 'A: tour ' + t.id + ' sets what it needs at its start');
  const cc = new M.Component({}); cc.setState({ entered: true, pal: 'rose' }); const pg = mountPage(cc), D2 = cc._tourDo, O2 = cc._tourOk, K = () => cc._kr.state();
  cc._tourStart(t.id); pg.sync(); let v = cc.renderVals();
  const btn = (k) => pg.card() && pg.card().querySelector('[data-tour="tour-' + k + '"]'), bare = (x) => x.replace(/[_^]\{([^}]*)\}/g, '$1');
  const has = (tg) => !!pg.root.querySelector('[data-tour="' + tg + '"]');
  let stuck = false;   // a step that cannot be passed is one failure (above), not a crash of the check
  t.steps.forEach((s, i) => { if (stuck) return;
    need(s.title && LAYERS.every((L) => typeof s.text[L] === 'string' && s.text[L].length > 3), 'A: ' + t.id + ' step ' + (i + 1) + ' has a title and four texts');
    need(!s.action || typeof D2[s.action] === 'function', 'A: action ' + s.action + ' exists');
    need(!s.expect || typeof O2[s.expect] === 'function', 'A: predicate ' + s.expect + ' exists');
    for (const L of LAYERS) { const save = cc.state.layer; cc.setState({ layer: L }); pg.sync(); const rr = render(TOK, cc.renderVals()); resolve(rr, 'tour ' + t.id + ' step ' + (i + 1) + ' ' + L);
      need(pg.card().querySelector('.kt-dp').textContent === bare(nm(s.text[L])), 'A: the coach text is the layer\'s: ' + t.id + ' ' + (i + 1) + ' ' + L); cc.setState({ layer: save }); pg.sync(); }
    v = cc.renderVals(); const missing = !has(s.target);
    const after = () => { if (!s.action || i > 0) return false; const c9 = new M.Component({}); c9.setState(Object.assign({}, cc.state)); c9.renderVals(); const p9 = mountPage(c9); c9._tourDo[s.action](); p9.sync();
      return !!p9.root.querySelector('[data-tour="' + s.target + '"]'); };
    need(!missing || after(), 'A: ' + t.id + ' step ' + (i + 1) + ': the target ' + s.target + ' is rendered (visible) when the step is reached');
    need(K() && K().i === i && pg.card().querySelector('.kt-gt').textContent === nm(t.title) + ' \u00b7 ' + (i + 1) + ' of ' + t.steps.length && pg.card().querySelector('.kt-sht').textContent === nm(s.title), 'A: the coach card shows ' + t.id + ' step ' + (i + 1) + ': ' + pg.card().textContent.slice(0, 80));
    need((pg.ring().style.display === 'none') === missing, 'A: the ring is drawn when its target is there');
    VISITED.add(s.target);
    if (s.expect) { need(!O2[s.expect](cc.state), 'A: ' + t.id + ' step ' + (i + 1) + ' (' + s.expect + ') is not passed before its action');
      need(/Waiting for you/.test(pg.card().textContent) && !!btn('do') === !!s.action && !btn('next'), 'A: waiting for you, Do it for me, no Next'); }
    if (s.action) { btn('do').click(); pg.sync(); v = cc.renderVals(); }
    if (s.expect) need(O2[s.expect](cc.state), 'A: ' + t.id + ' step ' + (i + 1) + ': ' + s.expect + ' holds after ' + s.action);
    const last = i === t.steps.length - 1; need(!/Waiting for you/.test(pg.card().textContent) && !!btn('next') === !last && !!btn('end'), 'A: the step can be passed (the last one ends)');
    { const nb = btn(last ? 'end' : 'next'); if (nb) nb.click(); else stuck = true; } pg.sync(); v = cc.renderVals();
  });
  need(!K() && !pg.card() && !pg.ring(), 'A: tour ' + t.id + ' reaches its end');
  pg.off(); cc.componentWillUnmount(); INTERVALS.clear();
});
// ruling of 2026-12-12 (1): a standalone status mark (the results cards) is the kit's kitStatusIcon; the step and substep
// dots keep the state by colour alone
{ const rx = new M.Component({}); rx.setState({ entered: true }); const rc = rx.renderVals().entRes;
  need(/ref="\{\{ eres\.setMark \}\}"/.test(M.markup) && rc.length === 3 && rc.every((q) => typeof q.setMark === 'function') && /function kitStatusIcon\(/.test(M.code),
    'ruling 1: the entries carry the kit\'s status mark (kitStatusIcon), one each'); }
// the user's report of 2026-12-02: the tour never scrolls sideways; the root clips and does not scroll (the page's own code:
// the kit's runner scrolls its target inside its scroller and puts the document's scrollLeft back to 0)
need(!/\.scrollIntoView\(/.test(M.code.slice(M.code.indexOf('class Component'))) && /ref="\{\{ setRoot \}\}"[^>]*style="position: relative; overflow: clip/.test(M.markup), 'the page scrolls nothing for a tour; the root clips (overflow clip), it never scrolls sideways');
// D-314: the kit's runner and list, and nothing of the page's own coach left
need(!/class="tring"|class="coach"|tcNext|ringD/.test(M.markup) && !/_cardSpot|_tourMeasure|_tourLoop|_kitLook|setKitBar/.test(M.code), 'U13: the page\'s own coach card and ring are gone');
{ const cc = new M.Component({}); cc.setState({ entered: true, layer: 'author' }); const pg = mountPage(cc); let v = cc.renderVals();
  v.toggleTours(); v = cc.renderVals(); const box = pg.doc.createElement('div'); pg.root.appendChild(box); v.setKitTours(box);
  need(box.querySelectorAll('.kt-tour').length === T.tours.length && render(TOK, v).tours.has('tour-list') && box.querySelectorAll('.kt-tour').every((e, i) => e.textContent.indexOf(nm(T.tours[i].title)) === 0), 'A: the list of tours is the kit\'s, one row per tour');
  box.querySelector('[data-tour="tour-start-start"]').click(); pg.sync(); need(!cc.state.tourList && cc._kr.state().id === 'start' && cc._kr.state().i === 0, 'A: Start closes the list and starts the tour');
  const b = (x) => pg.card().querySelectorAll('.kt-btn').filter((e) => e.textContent === x)[0]; b('Do it for me').click(); pg.sync(); b('Next').click(); need(cc._kr.state().i === 1, 'A: Next'); b('Back').click(); need(cc._kr.state().i === 0, 'A: Back');
  // the ring round the target, 3 px out; the card clear of it; a target that is not there: no ring, the Author layer says so
  need(pg.ring().style.left === '597px' && pg.ring().style.width === '126px' && parseFloat(pg.card().style.left) >= 720, 'A: the ring round the target and the card beside it (' + pg.ring().style.left + ', ' + pg.card().style.left + ')');
  pg.tgt.rect = { left: 0, top: 0, width: 0, height: 0 }; pg.sync(); cc._setPick('layer', 'author'); pg.sync(); need(pg.ring().style.display === 'none' && !!pg.card().querySelector('[data-tour="coach-missing"]'), 'a target not shown: no empty frame; the Author layer says so');
  pg.tgt.rect = { left: 600, top: 300, width: 120, height: 40 }; pg.root.fire('transitionend'); need(pg.ring().style.display === '' && pg.ring().style.left === '597px', 'A: measured again when a transition ends');
  pg.doc.key('Escape'); need(!cc._kr.state() && !pg.card(), 'A: Escape ends the tour'); cc._tourStart('start'); need(!!pg.card(), 'A: and it starts again'); b('End').click(); need(!pg.card(), 'A: End');
  cc._tourStart('start'); pg.off(); need(!pg.root.querySelector('.kt-coach'), 'A: the page going away ends the tour'); cc.componentWillUnmount(); }
// coverage of the panels, tabs and control groups
need(!JSON.stringify(TOURS).match(/go_search|at_search|go_train|at_train|Optimisation|setup_model|setup_infer|setup_post|setup_raster/) && !/Optimisation/.test(PAGE.split('## Tour 1')[1] || ''), 'V6.4: the search step is gone from the tours and the page');
const MUST = ['header-source', 'workflows-open', 'arch-gp', 'arch-training', 'tutorials', 'tour-list', 'settings-open', 'settings-menu', 'settings-layer-standard', 'settings-explain', 'settings-motion', 'settings-palette-teal',
  'menu-data', 'pf-btn', 'pf-panel', 'pf-where', 'pf-tree', 'pf-close', 'flow', 'flow-home', 'flow-states', 'workflows', 'layouts-open', 'layouts-menu', 'step-nav', 'step-next', 'step-settings',
  'cfg-sheet', 'cfg-close', 'explain-panel', 'pop-close', 'proc', 'proc-recs', 'ent-proc', 'ent-proc-settings', 'i-ent-proc', 'src-recs', 'i-proc', 'src-sims', 'i-sim', 'file-model',
  'project-open', 'project-menu', 'pj-new', 'project-new', 'pn-name', 'pn-path', 'pn-will', 'pn-optional', 'pn-create', 'pj-open', 'project-openexisting', 'po-dirs', 'po-offer',
  'pj-close', 'no-project', 'np-recent', 'sum-batches', 'sum-show', 'sum-contents', 'save', 'set-editor', 'set-dest', 'set-tree', 'step-results', 'step-proc', 'job',
  'arch', 'arch-drawing', 'arch-hp', 'arch-ranges', 'arch-info', 'arch-crumbs', 'ent-builder', 'ent-builder-results', 'route', 'route-choice', 'route-local', 'route-cluster',
  'pl-advice', 'pl-dry', 'pl-start', 'pl-stop', 'pl-stages', 'pl-lane-search', 'pl-load', 'pl-model', 'pl-eval', 'ev-groups', 'cl-sub', 'cl-folders', 'cl-settings', 'cl-max_cores', 'cl-problem', 'cl-file', 'cl-copy', 'pl-dest', 'pl-write', 'pl-job', 'results', 'res-cards', 'ent-emb', 'ent-post', 'ent-diag', 'summary'];   // D-280: menu-logo, menu-layouts and the layouts editor's targets are no longer reached by a tour
const missing = MUST.filter((t) => !VISITED.has(t));
need(missing.length === 0, 'A: the tours cover every panel, tab and control group; missing ' + JSON.stringify(missing));
const HOLDERS = ['proc-entries', 'sim-nums', 'pl-nums', 'pl-local', 'pl-cluster', 'pl-others', 'pl-forget', 'cl-sub-open', 'cl-file-open', 'pl-eval-open'];   // block V5: named for the checks; each holds, or stands beside, a visited target
HOLDERS.push('i-est', 'i-res', 'i-sub', 'i-file', 'i-eval', 'i-run', 'i-arch', 'i-sum', 'i-exp', 'i-pj');
const UNREACHED = HOLDERS.concat(['lay-steps', 'lay-palette', 'lay-placed', 'lay-reset', 'lay-done']);   // D-280: the layouts editor, no longer opened from the settings (kept, unreachable)
const staticNotVisited = [...ALLTARGETS].filter((t) => !VISITED.has(t) && !MUST.includes(t) && !UNREACHED.includes(t));
need(staticNotVisited.length === 0, 'A: every static data-tour is listed and visited; not visited: ' + JSON.stringify(staticNotVisited));
const KITT = new Set(['layouts-menu', 'explain-panel', 'pop-close', 'settings-open', 'settings-menu', 'settings-layer-standard', 'settings-explain', 'settings-motion', 'settings-palette-teal']);   // built by the kit's menus and popover, found there above (mountPage)
MUST.forEach((t) => need(ALLTARGETS.has(t) || ALLT.has(t) || KITT.has(t), 'A: the target ' + t + ' exists in the markup'));
// the written page: one section per tour, one numbered step per step, the titles
{ const secs = PAGE.split(/^## Tour \d+: /m).slice(1); need(secs.length === T.tours.length, 'A: the page has ' + secs.length + ' tours of ' + T.tours.length);
  secs.forEach((sec, k) => { const t = T.tours[k], head = sec.split('\n')[0]; need(head === nm(t.title), 'A: page tour ' + (k + 1) + ' title');
    const steps = [...sec.matchAll(/^(\d+)\. \*\*(.+?)\.\*\* /gm)]; need(steps.length === t.steps.length, 'A: page tour ' + t.id + ': ' + steps.length + ' steps of ' + t.steps.length);
    steps.forEach((m, i) => need(t.steps[i] && m[2] === nm(t.steps[i].title) && +m[1] === i + 1, 'A: page step ' + t.id + '/' + (i + 1) + ' title'));
    need(/In more detail: /.test(sec), 'A: page tour ' + t.id + ' has its In more detail paragraph'); });
  need(/^[\x00-\x7f]*$/.test(PAGE), 'A: the page is ASCII'); need(/## The data the tutorials run on/.test(PAGE), 'A: the page says what the synthetic data are'); }
// the data source labels the screens with the name from names.json
c.setState({ src: 'synth', stage: 'flow', wf: 'infer' }); need(c.renderVals().srcLabel === NAMES.presets.synth, 'A: the source named from names.json');

// ================================================================= every parameter shown has its explanation
{ const XR1 = new Function('DCLogic', M.code + '\nreturn XDB;')(DCLogic);
  // the list items that show a parameter with a value: each must name a found id
  for (const src of ['synth', 'demo']) for (const wf of WFS) { c.setState({ src, wf, layer: 'author', route: 'cluster', stage: 'flow', cfg: false });
    c.renderVals().flow.forEach((f) => { f.pick(); const v = c.renderVals();
      [['cfgItems', 'name'], ['clRows', 'label'], ['fileRecs', 'label'], ['fileSims', 'label'], ['fileModel', 'label'], ['hpRows', 'label'], ['rangeRows', 'plain'], ['clFolders', 'label'], ['rsItems', 'label'], ['clStages', 'label'], ['jobEx', 'label']]
        .forEach(([k, lab]) => (v[k] || []).forEach((it) => { const id = it.pid || it.id; if (!id || !explainFor(XR1, id, 'guided').found) NOEX.add(k + ': ' + it[lab]); else PARAMS.add(id); })); }); }
  [...PARAMS].forEach((id) => { if (!explainFor(XR1, id, 'guided').found) NOEX.add('param ' + id + ' not in the texts'); });
  console.log('parameters shown with an explanation: ' + PARAMS.size + ' ids: ' + [...PARAMS].sort().join(', '));
  console.log('display controls (described in place, no id): ' + [...DISPLAYS].join(' | '));
  console.log('settings shown with a value and without an explanation: ' + (NOEX.size ? JSON.stringify([...NOEX].slice(0, 20)) : 'none'));
  need(NOEX.size === 0, 'every parameter shown has its explanation'); }

// ================================================================= the independent check's items: marks, the empty panel, dropout, the wheel
need(MARKS.size === 0, 'F: no rendered text or aria-label shows a raw mark _{..} / ^{..}: ' + JSON.stringify([...MARKS].slice(0, 4)));
{ const cc = new M.Component({}); cc.setState({ entered: true, src: 'synth', layer: 'standard', ex: 'electrodes_per_subset' }); let v = cc.renderVals();
  { const pg = mountPage(cc); pg.sync(); const T1 = pg.ex().querySelector('.kt-popt'); need(T1.textContent === 'Electrodes per subregion ne' && T1.querySelector('sub').textContent === 'e' && pg.ex().getAttribute('aria-label') === T1.textContent, 'F: the explanation\'s title sets its subscript (' + T1.textContent + ')'); pg.off(); }
  need(cc._plain('log_{10} λ_{dsn}') === 'log 10 λ dsn' && cc._plain('1 − β_{1}') === '1 − β 1' && cc._plain('q_{omega_{m}}') === 'q omega_m' && cc._plain('(x)_{i}') === '(x)i', 'F: the plain form of marks: ' + cc._plain('log_{10} λ_{dsn}') + ' | ' + cc._plain('q_{omega_{m}}'));
  { cc.setState({ ex: null }); const pg = mountPage(cc); pg.sync(); need(!pg.ex(), 'F: with nothing selected there is no explanation panel'); pg.off(); }
  cc.setState({ wf: 'full', stage: 'arch' }); v = cc.renderVals(); const dr = v.hpRows.find((q) => q.id === 'dropout');
  need(dr && dr.value === '0.1', 'C: the illustrative model\'s dropout is 0.1, as the model builder\'s default (' + (dr && dr.value) + ')'); }
// the mouse wheel (D-211)
{ const cc = new M.Component({}); cc.setState({ entered: true, src: 'synth', wf: 'infer', stage: 'results', layer: 'guided' }); let v = cc.renderVals(); const T = cc._T;
  const mk = () => { const L = []; return { L, addEventListener: (k, f, o) => L.push({ k, f, o }), removeEventListener: (k, f) => { const i = L.findIndex((q) => q.k === k && q.f === f); if (i >= 0) L.splice(i, 1); },
    getBoundingClientRect: () => ({ left: 100, top: 50, width: 600, height: 330 }) }; };
  const ras = mk(), sgl = mk(), prb = mk(); v.setRasterEl(ras); v.setSingleEl(sgl); v.setProbeEl(prb);
  need([ras, sgl, prb].every((e) => e.L.length === 1 && e.L[0].k === 'wheel' && e.L[0].o && e.L[0].o.passive === false) && !(LISTEN.win.wheel && LISTEN.win.wheel.size) && !(LISTEN.doc.wheel && LISTEN.doc.wheel.size),
    'W: one non-passive wheel listener on each view (raster, single electrode, probe) and none on the window or the document');
  let pd = 0; const wh = (el, o) => { const ev = Object.assign({ deltaX: 0, deltaY: 0, deltaMode: 0, clientX: 400, clientY: 200, shiftKey: false, preventDefault() { pd++; } }, o); el.L[0].f(ev); };
  const win = () => { const st = cc.state; return [st.v0 == null ? 0 : st.v0, st.v1 == null ? T : st.v1]; };
  cc.setState({ v0: 20, v1: 40 }); const w0 = win(); wh(ras, { deltaY: -100 }); const w1 = win(); wh(ras, { deltaY: 100 }); const w2 = win();
  need(Math.abs(w1[1] - w1[0] - 16) < 1e-9 && Math.abs(w2[0] - w0[0]) < 1e-9 && Math.abs(w2[1] - w0[1]) < 1e-9, 'W: one notch in zooms by 1.25 and one notch out returns to the same window (' + w1.map((x) => x.toFixed(3)) + ' -> ' + w2.map((x) => x.toFixed(3)) + ')');
  let worst = 0; for (const [cx, dy, mode] of [[160, -100, 0], [640, 100, 0], [400, -3, 1], [250, -7.5, 0], [550, 40, 0], [300, -1, 2]]) { cc.setState({ v0: 20, v1: 40 }); const [a0, a1] = win(), f = (cx - 100) / 600, tp = a0 + f * (a1 - a0);
    wh(ras, { deltaY: dy, deltaMode: mode, clientX: cx }); const [b0, b1] = win(); worst = Math.max(worst, Math.abs(b0 + f * (b1 - b0) - tp)); }
  need(worst < 1e-9, 'W: the instant under the pointer is unchanged by a wheel zoom (worst ' + worst.toExponential(1) + ' s; tolerance 1e-9 s), for pixel, line and page deltas');
  cc.setState({ v0: 20, v1: 40 }); wh(sgl, { deltaY: -100, clientX: 100 }); need(Math.abs(win()[0] - 20) < 1e-9 && Math.abs(win()[1] - 36) < 1e-9, 'W: the single-electrode view zooms the same window');
  cc.setState({ v0: 20, v1: 40 }); wh(ras, { deltaY: 60, shiftKey: true }); const sh = win(); cc.setState({ v0: 20, v1: 40 }); wh(ras, { deltaX: -60 }); const sx = win();
  need(Math.abs(sh[0] - 22) < 1e-9 && Math.abs(sh[1] - 42) < 1e-9 && Math.abs(sx[0] - 18) < 1e-9, 'W: shift + wheel and a horizontal wheel pan the window (' + sh + ' / ' + sx + ')');
  cc.setState({ v0: 20, v1: 40 }); wh(ras, { deltaY: -100 }); v = cc.renderVals(); v.zoomIn(); const zw = win(); need(Math.abs(zw[1] - zw[0] - 8) < 1e-9, 'W: the zoom buttons stay in step with the wheel (16 s -> ' + (zw[1] - zw[0]) + ' s)');
  let rs = 20260417; const rnd = () => { rs = (rs * 1664525 + 1013904223) >>> 0; return rs / 4294967296; }; let bad = 0; const pd0 = pd;
  for (let k = 0; k < 200; k++) { v = cc.renderVals(); const u = rnd();
    if (u < 0.6) wh(rnd() < 0.8 ? ras : sgl, { deltaY: (rnd() - 0.5) * 900, deltaX: rnd() < 0.2 ? (rnd() - 0.5) * 400 : 0, deltaMode: rnd() < 0.15 ? 1 : 0, clientX: 60 + rnd() * 700, shiftKey: rnd() < 0.15 });
    else if (u < 0.9) { const ct = { getBoundingClientRect: () => ({ left: 100, top: 50, width: 600, height: 330 }) }; v.down({ clientX: 100 + rnd() * 600, currentTarget: ct }); v = cc.renderVals();
      v.move({ clientX: 100 + rnd() * 600, currentTarget: ct }); v = cc.renderVals(); v.up({ clientX: 100 + rnd() * 600, currentTarget: ct }); v = cc.renderVals(); if (rnd() < 0.3) v.zoomSel(); }
    else (rnd() < 0.5 ? v.zoomIn : v.zoomOut)();
    const [a0, a1] = win(); if (!(a0 >= -1e-9 && a1 <= T + 1e-9 && a1 - a0 >= Math.min(1, T) - 1e-9 && a1 - a0 <= T + 1e-9)) bad++; }
  need(bad === 0, 'W: the window stays inside the recording and at least 1 s long (the shortest any control gives) under 200 random wheel, drag and zoom events (' + bad + ' off)');
  need(pd > pd0 && pd >= 1, 'W: the wheel prevents the page scroll over a view (preventDefault on ' + pd + ' events, all on the views\' own listeners)');
  const rT = render(TOK, cc.renderVals()); let dbl = 0; for (let i = 0; i < TOK.length; i++) { const t = TOK[i]; if (t.attrs && (t.attrs['data-tour'] === 'raster' || t.attrs['data-tour'] === 'single') && /\{\{\s*fit\s*\}\}/.test(t.attrs.onDoubleClick || '')) dbl++; }
  v = cc.renderVals(); cc.setState({ v0: 5, v1: 9 }); v = cc.renderVals(); v.fit(); need(dbl === 0 && win()[0] === 0 && win()[1] === T, 'W: the raster has left the front page (D-238: it went with the inference to the Posteriors layout); its zoom logic still fits the whole recording');
  // the probe
  cc.setState({ pzK: 1, pzX: 0, pzY: 0 }); let pw = 0, pbad = 0;
  for (let k = 0; k < 200; k++) { const st = cc.state, K = st.pzK || 1, ox = st.pzX || 0, oy = st.pzY || 0, cx = 100 + rnd() * 600, cy = 50 + rnd() * 330, fx = (cx - 100) / 600, fy = (cy - 50) / 330;
    const px = (fx - ox) / K, py = (fy - oy) / K; wh(prb, { deltaY: (rnd() - 0.5) * 300, clientX: cx, clientY: cy }); const s2 = cc.state, K2 = s2.pzK;
    if (!(K2 >= 1 - 1e-12 && K2 <= 4 + 1e-12 && s2.pzX <= 1e-12 && s2.pzX >= 1 - K2 - 1e-12 && s2.pzY <= 1e-12 && s2.pzY >= 1 - K2 - 1e-12)) pbad++;
    const clamped = Math.abs(fx - K2 * px - s2.pzX) > 1e-12 || Math.abs(fy - K2 * py - s2.pzY) > 1e-12 || K2 === 1 || K2 === 4;
    if (!clamped) pw = Math.max(pw, Math.abs(s2.pzX + K2 * px - fx), Math.abs(s2.pzY + K2 * py - fy)); }
  v = cc.renderVals(); v.probeFit(); const s3 = cc.state;
  need(pbad === 0 && pw < 1e-9 && s3.pzK === 1 && s3.pzX === 0 && s3.pzY === 0, 'W: the probe zooms around the pointer (point under it kept to ' + pw.toExponential(1) + '), stays within 1x-4x and covers its box under 200 random wheel events; Fit resets');
  cc.componentWillUnmount(); need([ras, sgl, prb].every((e) => e.L.length === 0), 'W: unmount removes the wheel listeners');
  v = new M.Component({}); v.setState({ entered: true }); const vv = v.renderVals(); vv.setRasterEl(ras); vv.setRasterEl(null); need(ras.L.length === 0, 'W: a view going away removes its listener'); }

// ================================================================= B: the rename test -- the arms renamed in the names table
// (A1 -> Alpha, A2 -> Beta, A5 -> Gamma, the campaigns' labels likewise): no rendered text or value, in any source,
// workflow, layer, step, panel, route or tour step, still shows A1 / A2 / A5 (the configuration JSON block excepted)
{ const nmJ = /const NAMES = (\{.*?\});\n/s.exec(M.code), N2 = JSON.parse(nmJ[1]), RN = { A1: 'Alpha', A2: 'Beta', A5: 'Gamma' };
  const ren = (x) => x.replace(/\bA(1|2|5)\b/g, (q) => RN[q]); N2.arms = RN; Object.values(N2.campaigns).forEach((q) => { q.label = ren(q.label); });
  const sens = (RNx) => { const N3 = JSON.parse(JSON.stringify(N2)); if (RNx) N3.arms = RNx;
    const C2 = new Function('DCLogic', M.code.replace(nmJ[0], 'const NAMES = ' + JSON.stringify(N3) + ';\n') + '\nreturn Component;')(DCLogic), hits = new Map(); let ns = 0;
    const sc = (w, str) => { if (/\bA(1|2|5)\b/.test(str) && !hits.has(str)) hits.set(str, w); };
    const look = (c, w) => { const vv = c.renderVals(), info = render(TOK, vv); ns++;
      info.texts.forEach((t) => { if (t !== vv.clJson.trim()) sc(w + ' text', t); });
      const seen = new Set(); (function walk(x, q) { if (x == null) return; if (typeof x === 'string') { sc(q, x); return; } if (typeof x !== 'object' || seen.has(x)) return; seen.add(x);
        if (Array.isArray(x)) x.forEach((y, i) => walk(y, q + '[' + i + ']')); else Object.keys(x).forEach((k) => { if (k !== 'clJson') walk(x[k], q + '.' + k); }); })(vv, w); };
    for (const src of ['demo', 'synth']) for (const wf of WFS) for (const layer of LAYERS) { const c = new C2({}); c.setState({ entered: true, src, wf, layer, stage: 'flow' });
      const picks = c.renderVals().flow.map((f) => f.pick);
      for (const pk of [null].concat(picks)) { if (pk) pk(); for (const ex of [{}, { cfg: true }, { setOpen: true }, { pf: true }, { route: 'local' }, { route: 'cluster' }]) { c.setState(ex); look(c, [src, wf, layer, c.state.stage].join('/')); c.setState({ cfg: false, setOpen: false, pf: false, route: null }); } } }
    for (const layer of LAYERS) T.tours.forEach((t) => t.steps.forEach((st, i) => { const c = new C2({}); c.setState({ entered: true, src: 'synth', layer }); c.renderVals(); const kt = c._kitTours().tours.filter((q) => q.id === t.id)[0], kv = kt.steps[i]; sc('tour ' + t.id + '/' + i, kt.title + ' ' + kv.title + ' ' + kv.text[layer]); look(c, 'tour ' + t.id + '/' + i + '/' + layer); }));
    return { hits, ns }; };
  const n0 = n, f0 = fails; const R1 = sens(null), R0 = sens({ A1: 'A1', A2: 'A2', A5: 'A5' }); if (fails === f0) n = n0;   // the markup's own checks were counted already
  need(R1.hits.size === 0 && R1.ns > 1000, 'B: rename test: with the arms renamed in the names table, no rendered text or value shows A1 / A2 / A5 (' + R1.ns + ' states; ' + JSON.stringify([...R1.hits].slice(0, 4)) + ')');
  need(R0.hits.size > 0, 'B: rename test is sensitive: with the table unchanged it finds the arms (' + R0.hits.size + ' strings)'); }

// ================================================================= B: the scan's result
need(VIOL.size === 0, 'B: no code identifier, project name or decision ID in visible text: ' + JSON.stringify([...VIOL].slice(0, 5)));
// no data-tour duplicated as a static target in two places that could both show
// V19.1 (own look), D-314: one frame, the page's own bar and pills with every shared part of the kit's
{ const G3 = fs.readFileSync(HERE + '/gen3.py', 'utf8'), head = cp.execSync('git -C ' + JSON.stringify(PROTO + '/shared/kit') + ' log -1 --format=%h -- .').toString().trim();
  need(!/KIT_LOOK|Main-Kit|KIT_SWAPS|KIT_BY_HANDLER|kit_controls/.test(G3) && !fs.existsSync(DIR + '/Main-Kit.dc.html'), 'D-314: no switch of looks in the generator, no Main-Kit.dc.html beside Main.dc.html');
  const k0 = new M.Component({}); k0.setState({ entered: true }); need(/<div class="viewer \{\{ palClass \}\} kt-tokens" ref="\{\{ setRoot \}\}" data-kit="\{\{ kitCommit \}\}"/.test(M.markup) && k0.renderVals().kitCommit === head, 'U2: the root carries the kit\'s tokens and data-kit, the kit folder\'s commit (' + k0.renderVals().kitCommit + ' vs ' + head + ')');
  const kc = (re) => (M.markup.match(re) || []).length;
  need(/<header style="[^"]*padding: 8px 40px/.test(M.markup) && kc(/min-height: 44px;[^"]*border-radius: 22px/g) >= 15 && kc(/class="kt-(btn|chip|seg|dim|top|text|card)\b/g) === 0, 'V19.1: the bar, the pills, the fields and the cards are the page\'s own');
  need(kc(/class="kt-ib"/g) >= 12 && kc(/ref="\{\{ info(Sum|Exp|Pj|Proc|Sim|Arch|Run|Est|Res|Sub|File|Eval)\.mount \}\}"/g) === 12 && kc(/class="kt-ex/g) === 0 && !/font-style: italic[^"]*">i</.test(M.markup), 'U8: every "i" is the kit\'s drawing (' + kc(/class="kt-ib"/g) + ' + 12 kitInfoButton)');
  { const doc = fakeDom(1440, 900), h = doc.createElement('span'), rt = doc.createElement('div'); rt.className = 'kt-tokens'; doc.body.appendChild(rt); rt.appendChild(h); k0.setState({ xp: true }); k0.renderVals().infoExp.mount(h); const b = h.childNodes[0]; b.click();
    need(b.className === 'kt-ib kt-exi' && b.id === 'info-export' && /^An export set is/.test(rt.querySelector('.kt-pop .kt-dp').textContent) && rt.querySelector('.kt-popt').textContent === 'Export sets', 'U13: the small "i" is kitInfoButton, its text in the kit\'s popover'); k0.setState({ xp: false }); }
  const INFO = /<path d="([^"]+)"/.exec(M.markup.slice(M.markup.indexOf('id="states-info"')))[1], KP = new Function(M.code.slice(0, M.code.indexOf('const TOURS =')) + '\nreturn KIT_PART_ICONS;')();
  need(INFO === KP.info, 'U12: the "i" is the kit\'s information icon');
  need(kc(/class="kt-pop"/g) === 2 && ['tour-list'].every((t) => new RegExp('class="kt-pop" data-tour="' + t).test(M.markup)) && /id="states-info-panel"[^>]*class="kt-pop"/.test(M.markup), 'the tutorials\' list and the marks\' panel in the kit\'s floating box');
  // ruling 1 of 2026-12-12: a status mark beside a name is kitStatusIcon -- the results cards, the sources' rows, the project file's parts
  need(kc(/ref="\{\{ (epr|ebu|eres|r|pp)\.setMark \}\}"/g) >= 7 && !/stFill|pp\.mark/.test(M.markup), 'U9: the status marks beside names are the kit\'s');
  { const doc = fakeDom(1440, 900), e = doc.createElement('span'), v = k0.renderVals(), lab = (f) => { f(e); return e.childNodes.length === 1 && e.childNodes[0].getAttribute('aria-label'); };
    const a = v.srcRecs.rows.map((q) => lab(q.setMark)), p = v.pfParts.map((q) => lab(q.setMark)), rc = v.entRes.concat(v.entProc).map((q) => lab(q.setMark));
    need(a.every((x) => x === NAMES.row_states.listed || x === NAMES.row_states.notlisted) && p.every((x) => x === NAMES.row_states.listed || x === NAMES.row_states.notlisted || x === NAMES.row_states.notlisted + ': not needed') && rc.every((x) => Object.values(NAMES.states).some((w) => x.indexOf(w) === 0)), 'U9: their names are names.json\'s: ' + [...new Set(a.concat(p, rc))].join(' | ')); }
  // U13: the kit's focus ring, the same declarations as kit.css, weaker than a kit part's own focus style
  const ring = /\.kt-chip:focus-visible\{([^}]*)\}/.exec(fs.readFileSync(PROTO + '/shared/kit/kit.css', 'utf8'))[1]; need(M.html.indexOf(':where(.viewer) :where(button,a,input,pre,[tabindex]):focus-visible{' + ring + '}') > 0 && !/outline: none/.test(M.markup), 'U13: the kit\'s focus ring on the page\'s own controls (' + ring + ')');
  // U7: the formatter
  need(/const KFMT = kitFormat\(\);/.test(M.code) && !/function kitDraw\(/.test(M.code) && /const nfmt = \(x\) => KFMT\.fmtx\.num/.test(M.code), 'U7: the kit\'s formatter from parts_js, kit_draw.js no longer inlined');
  // counts: the kit's thin space between thousands, no comma left in any text of the page or of the tours
  { const k = new M.Component({}); const seen = new Set(); let comma = null; const look = (t) => { if (/\d,\d{3}\b/.test(t)) comma = comma || t; (t.match(/\d{1,3}(?:\u2009\d{3})+/g) || []).forEach((q) => seen.add(q)); };
    for (const src of ['synth', 'demo']) for (const [wf, stage] of [['full', 'sim'], ['full', 'arch'], ['infer', 'proc'], ['full', 'run'], ['infer', 'summary']]) { k.setState({ entered: true, src, wf, stage, layer: 'author', xp: true }); const v = k.renderVals(); render(TOK, v).texts.forEach((t) => { if (t !== v.clJson.trim()) look(t); }); }
    k._kitTours().tours.forEach((t) => t.steps.forEach((s) => LAYERS.forEach((L) => look(s.text[L])))); need(!comma && seen.size >= 3, 'U7: thousands with the kit\'s thin space: ' + [...seen].join(' | ') + (comma ? '; a comma: ' + comma : '')); }
}
// D-280: the settings menu has no Front page section in either look (no opening logo again, no variants, no layouts editor)
need(!/Front page|menu-logo|menu-layouts|settings-opening|Play the opening logo again|Edit the layouts of the steps/.test(M.markup)
  && !/title: 'Front page'|Play the opening logo again|Edit the layouts of the steps|Opening: Paler/.test(M.code), 'D-280: the settings\' Front page section and its three items are removed');
need(!fs.existsSync(DIR + '/Opening-Concealed.dc.html') || fs.statSync(DIR + '/Opening-Concealed.dc.html').mtimeMs < fs.statSync(DIR + '/Main.dc.html').mtimeMs - 1000, 'D-282: the two ways\' boards are no longer written');
need(/class="fade" style="margin: 0; font-size: 14px; line-height: 1.55; overflow-wrap: anywhere"/.test(M.markup), 'the architecture\'s explanation texts break long code names (the 17.7 px clip at 1100)');
// the palette remembered (the user, 2026-12-13): written when chosen, read on a fresh mount from the first frame
{ const store = {}, mem = { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } };
  global.localStorage = mem;
  const a = new M.Component({}); a.setState({ entered: true }); a.renderVals(); a.setState({ pal: 'rose' }); a.renderVals();
  const keys = Object.keys(store); need(keys.length === 1 && store[keys[0]] === 'rose', 'palette kept: a chosen palette is written, one key, its id only (' + JSON.stringify(store) + ')');
  const b = new M.Component({}); b.setState({}); const v = b.renderVals();
  need(/pal-rose/.test(v.palClass) && b._bgState().palette === 'rose', 'palette kept: a fresh mount starts in it (' + v.palClass + ')');
  const lctx = noopCtx(); v.setPageBg({ clientWidth: 1440, clientHeight: 900, width: 0, height: 0, style: {}, getContext: noopCtx, getBoundingClientRect: rectOf(0, 0, 1440, 900) });
  v.setWord({ style: {}, getBoundingClientRect: rectOf(640, 660, 160, 48) });
  v.setLogo({ clientWidth: 520, width: 0, height: 0, style: {}, getContext: () => lctx, getBoundingClientRect: rectOf(460, 120, 520, 520) });
  need(b._bg && b._bg.options().palette === 'rose' && b._bg.options().ground === 'page', 'palette kept: the opening\'s waves use it from the first frame (' + (b._bg && b._bg.options().palette) + ')');
  b.componentWillUnmount(); LISTEN.win.keydown = new Set(); RAF.clear();
  store[keys[0]] = 'purple'; const c2 = new M.Component({}); c2.setState({}); need(/pal-forest/.test(c2.renderVals().palClass), 'palette kept: an unknown stored id is ignored (the default)');
  global.localStorage = { getItem() { throw new Error('denied'); }, setItem() { throw new Error('denied'); } };
  let err = null; try { const c3 = new M.Component({}); c3.setState({}); const v3 = c3.renderVals(); c3.setState({ pal: 'olive' }); c3.renderVals(); need(/pal-forest/.test(v3.palClass), 'palette kept: a throwing storage gives the default'); } catch (e) { err = e; }
  need(!err, 'palette kept: a throwing storage raises no error (' + err + ')');
  delete global.localStorage; err = null; try { const c4 = new M.Component({}); c4.setState({}); need(/pal-forest/.test(c4.renderVals().palClass), 'palette kept: no storage gives the default'); c4.setState({ pal: 'teal' }); c4.renderVals(); } catch (e) { err = e; }
  need(!err, 'palette kept: an absent storage raises no error'); }
// ---- block V5: what the walk above saw
// the stages an entry's information names are the layout's own (views.stages in its file; a layout still in one view has none)
{ const x = new M.Component({}); x.setState({ entered: true, src: 'demo', wf: 'infer', stage: 'results' }); const v = x.renderVals(), F = { proc: 'processing/proc', diag: 'diagnostics/diag', post: 'posteriors/post', emb: 'embeddings/emb' }, seen = [];
  v.entProc.concat(v.entRes).forEach((q) => { const src = fs.readFileSync(PROTO + '/' + F[q.id] + '_layout.js', 'utf8'), i = src.indexOf('views: { stages: ['), t = infoText(x, null, q.info); need(/Stages: [^.]+\./.test(t), 'V5.1: ' + q.name + ': its information names its stages');
    if (i < 0) return; const blk = src.slice(i, src.indexOf('presets:', i)), names = [...blk.matchAll(/\{ id: '\w+', name: '([^']+)', steps:/g)].map((m) => m[1]); seen.push(q.id); need(names.length > 0 && t.indexOf('Stages: ' + names.join(', ') + '.') >= 0, 'V5.1: ' + q.name + ': its stages are its layout\'s: ' + names.join(', ')); });
  console.log('stages of the entries checked against the layouts: ' + seen.join(', ')); }
need(SENT.size === 0, 'V5.4: no sentence stands written in a step\'s window: ' + JSON.stringify([...SENT].slice(0, 5)));
need(['Done', 'Not run', 'Out of date', 'On the cluster', 'Windows not checked', 'Needs a model', 'Needs a recording', 'Default ranges', 'Model loaded'].every((w) => WORDS.has(w)), 'V5.1: every state of an entry was seen: ' + [...WORDS].join(', '));
// point 5: the old words nowhere, in the page, its logic, its tours and its tutorial; the copies in frames/tours are this folder's files
{ const old = /\bHPC\b|\bStale\b|Progress of the job/, bad = []; const look = (w, x) => { if (old.test(x)) bad.push(w + ': ' + old.exec(x)[0]); };
  M.markup.replace(/<[^>]*>/g, '\n').split('\n').forEach((x) => look('markup', x)); JSON.stringify(TOURS).split('",').forEach((x) => look('tours', x)); PAGE.split('\n').forEach((x) => look('page', x));
  for (const src of ['demo', 'synth']) for (const st of [{ wf: 'full', stage: 'run', route: 'cluster' }, { wf: 'infer', stage: 'proc', recSel: 1 }, { wf: 'infer', stage: 'results', recSel: 1 }, { wf: 'full', stage: 'flow', pf: true }, { wf: 'infer', stage: 'flow', dlg: 'new', nf: { name: '', parent: '' } }]) { const k = new M.Component({}); k.setState(Object.assign({ entered: true, src, layer: 'author', xp: true }, st)); render(TOK, k.renderVals()).texts.forEach((x) => look('text', x)); }
  need(!bad.length, 'V5.5: Out of date, The cluster, A job for the cluster: no old word (' + bad.slice(0, 4).join(' | ') + ')');
  ['main.md', 'main.tours.json'].forEach((f) => need(fs.readFileSync(HERE + '/' + f, 'utf8') === fs.readFileSync(PROTO + '/tours/' + f, 'utf8'), 'V5.5: frames/tours/' + f + ' is this folder\'s file')); }
FL.forEach((m) => console.log('FAIL', m));
console.log((fails ? 'FAILED ' : 'PASS ') + (n - fails) + ' of ' + n + ' checks; ' + T.tours.length + ' tours, ' + T.tours.reduce((a, t) => a + t.steps.length, 0) + ' steps; ' + states + ' states; '
  + EXIDS.length + ' explanations x 4 layers; ' + VISITED.size + ' targets visited');
process.exit(fails ? 1 : 0);
