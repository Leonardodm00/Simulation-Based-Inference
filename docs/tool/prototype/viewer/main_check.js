// node main_check.js : the viewer (Main.dc.html) and the logo (Logo.dc.html), run with a stand-in for the canvas runtime's DCLogic.
// Resolves every hole of the markup (inside its loops and conditions, with what display:none hides) in every layer, workflow, step,
// route and panel, and at every step of every tour; drives the controls; checks the brief's items A-H. Logic only: nothing is rendered.
'use strict';
const fs = require('fs'), cp = require('child_process'), path = require('path');
const DIR = '/home/claude/work/viewer_mock', PROTO = '/home/claude/work/proto', TOOL = '/home/claude/tool';
let fails = 0, n = 0;
const FL = [];
function need(c, m) { n++; if (!c) { fails++; if (FL.length < 60) FL.push(m); } return !!c; }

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
    archEvents: [], archInputs: 0, hrefs: [], archTexts: [], params: [], noExplain: [], displays: new Set() };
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
      if (t.tag === 'a' && !hid) info.hrefs.push({ href: at.href, tour, arch });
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
const M = load(DIR + '/project/Main.dc.html'), TOK = parse(M.markup);
const NAMES = JSON.parse(fs.readFileSync(PROTO + '/shared/names.json', 'utf8'));
const TOURS = JSON.parse(fs.readFileSync(PROTO + '/tours/main.tours.json', 'utf8'));
const IDS = JSON.parse(fs.readFileSync(PROTO + '/shared/explain_ids.json', 'utf8'));
const EXIDS = IDS.groups.run.concat(IDS.groups.viewer);
const explainFor = require(PROTO + '/shared/explain_rt.js');
const STUB = JSON.parse(fs.readFileSync(PROTO + '/shared/explain_stub.json', 'utf8'));
const PAGE = fs.readFileSync(PROTO + '/tours/main.md', 'utf8');
const nm = (x) => String(x || '').replace(/@synth@/g, NAMES.presets.synth).replace(/@(A1|A2|A5)@/g, (q, k) => NAMES.arms[k]);
const VIOL = new Set();
function scan(where, s) { if (/\bS-[A-Z0-9]/.test(s) || /Giulia|LindDUP|ldellamea|davinci/i.test(s) || /\bD-\d{2,3}\b/.test(s)) VIOL.add(where + ': ' + s.slice(0, 140)); }
function scanVals(vals) { const seen = new Set();
  (function walk(v, p) { if (v == null) return; if (typeof v === 'string') { scan(p, v); return; } if (typeof v !== 'object' || seen.has(v)) return; seen.add(v);
    if (Array.isArray(v)) v.forEach((x, i) => walk(x, p + '[' + i + ']')); else Object.keys(v).forEach((k) => { if (k !== 'clJson') walk(v[k], p + '.' + k); }); })(vals, 'vals'); }
const ALLT = new Set();          // every data-tour target rendered visibly in some state
const EXSEEN = new Set();        // every explanation opened through a rendered "i"
const PARAMS = new Set(), NOEX = new Set(), DISPLAYS = new Set();   // parameters shown; shown without an explanation; display controls
function R(c, tag) { const v = c.renderVals(); const info = render(TOK, v); resolve(info, tag); scanVals(v); info.texts.forEach((t) => { if (t !== v.clJson.trim()) scan(tag + ' text', t); });
  info.tours.forEach((t) => ALLT.add(t)); info.exIds.forEach((x) => EXSEEN.add(x));
  info.params.forEach((x) => PARAMS.add(x)); info.noExplain.forEach((x) => NOEX.add(tag + ': ' + x)); info.displays.forEach((x) => DISPLAYS.add(x));
  info.texts.forEach((t) => { if (/[_^]\{/.test(t)) MARKS.add(tag + ': ' + t.slice(0, 80)); });
  Object.keys(v).forEach((k) => { if (/aria|Plain/i.test(k) && typeof v[k] === 'string' && /[_^]\{/.test(v[k])) MARKS.add(tag + ' ' + k + ': ' + v[k]); });
  if (v.appOn) { const has = (href, tr) => info.hrefs.some((h) => h.href === href && (!tr || h.tour === tr)), data = v.dInspect !== 'none';
    need(data === has('Inspect.dc.html'), tag + ': the data inspector is linked exactly where a data panel is shown');
    if (data) LINKS.inspect++;
    if (v.dPrep !== 'none') { LINKS.prep++; need(has('PrepBench.dc.html', 'prepbench-link') && has('Preprocess.dc.html', 'prep-link'), tag + ': the preprocessing step links to the workbench and to How preprocessing works'); } }
  return { v, info }; }
const LINKS = { inspect: 0, prep: 0 }, MARKS = new Set();

// ================================================================= H: the first page, the logo
let c = new M.Component({});
let r = R(c, 'first page');
{ const allowed = new Set(['splashOn', 'palClass', 'setLogo', 'skip', 'skipD', 'startD', 'appOn']);
  const extra = [...r.info.holes].filter((h) => !allowed.has(h));
  need(extra.length === 0, 'H: the first page renders only the logo, extra holes ' + JSON.stringify(extra.slice(0, 10)));
  need(r.info.tours.size === 0 && r.info.texts.join('|') === 'sbitool|Skip|Start' || r.info.texts.join('|') === 'sbitool|Skip', 'H: the first page shows the name and Skip only: ' + r.info.texts.join('|'));
  need(r.v.splashOn && !r.v.appOn, 'H: the interface is not rendered with the logo');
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
// playing once, then the interface; Skip; a key; the animation stops on unmount and when hidden
{ const cv = stubCanvas(); r.v.setLogo(cv); need(RAF.size === 1 && (LISTEN.win.keydown || new Set()).size === 1, 'H: the logo plays and listens for a key');
  runFrames(10); need(cv.calls.arc >= 512 * 9, 'H: 512 points drawn per frame');
  document.hidden = true; runFrames(2); need(RAF.size === 0, 'H: a hidden page stops the loop');
  document.hidden = false; (LISTEN.doc.visibilitychange || new Set()).forEach((f) => f()); need(RAF.size === 1, 'H: the loop resumes when the page shows again');
  for (let i = 0; i < 600 && RAF.size; i++) runFrames(1);
  need(c.state.entered === true && RAF.size === 0, 'H: at the end of the loop the interface appears and the animation stops');
  need(((LISTEN.win.keydown) || new Set()).size === 0, 'H: the key listener is removed'); }
{ const c3 = new M.Component({}); const v3 = c3.renderVals(); const cv = stubCanvas(); v3.setLogo(cv); runFrames(3);
  [...LISTEN.win.keydown][0](); need(c3.state.entered && RAF.size === 0, 'H: any key opens the interface');
  const c4 = new M.Component({}); const v4 = c4.renderVals(); v4.setLogo(stubCanvas()); runFrames(2); v4.skip({ stopPropagation() {} });
  need(c4.state.entered && RAF.size === 0, 'H: Skip opens the interface');
  const c5 = new M.Component({}); const v5 = c5.renderVals(); v5.setLogo(stubCanvas()); runFrames(2); const stale = [...RAF.values()];
  c5.componentWillUnmount(); need(RAF.size === 0, 'H: unmount cancels the frame'); stale.forEach((f) => f(now + 40)); need(RAF.size === 0, 'H: a stale frame after unmount schedules nothing');
  const c6 = new M.Component({}); const v6 = c6.renderVals(); v6.setLogo(stubCanvas()); runFrames(1); v6.setLogo(null); need(RAF.size === 0, 'H: the canvas going away stops the loop');
  window.calm = true; const c7 = new M.Component({}); const cv7 = stubCanvas(); c7.renderVals().setLogo(cv7); const v7 = c7.renderVals();
  need(RAF.size === 0 && c7.state.lgCalm && v7.startD === 'inline-flex' && v7.skipD === 'none' && !c7.state.entered && cv7.calls.arc === 512, 'H: reduced motion: one still frame drawn, no animation, Start');
  v7.skip({ stopPropagation() {} }); need(c7.state.entered, 'H: Start opens the interface'); window.calm = false; LISTEN.win.keydown = new Set(); }
// the Logo frame itself: it just plays (no range input, no pause, no dots, no click), loops, stops on unmount
{ const LF = load(DIR + '/project/Logo.dc.html'), LT = parse(LF.markup);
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
const WFS = ['infer', 'quick', 'full', 'diag', 'prepro'], LAYERS = ['guided', 'standard', 'expert', 'author'];
const STEPS = { infer: 8, quick: 4, full: 13, diag: 4, prepro: 4 };
let states = 0;
for (const src of ['demo', 'synth']) for (const wf of WFS) for (const layer of LAYERS) {
  c.setState({ src, wf, layer, stage: 'flow', lay: {}, cfg: false, route: null });
  let v = R(c, [src, wf, layer, 'flow'].join('/')).v; states++;
  need(v.flow.length === STEPS[wf], 'workflow ' + wf + ' has ' + STEPS[wf] + ' steps (' + v.flow.length + ')');
  v.flow.forEach((f, i) => { f.pick(); const tag = [src, wf, layer, i].join('/'); let rr = R(c, tag); states++;
    if (rr.v.dCfgBtn === 'block') { rr.v.openCfg(); rr = R(c, tag + ' settings'); rr.v.cfgItems.forEach((it) => { it.toggle(); R(c, tag + ' info'); }); rr.v.closeCfg(); }
    if (c.state.stage === 'run') for (const route of ['local', 'cluster']) { c.setState({ route }); R(c, tag + ' ' + route); states++; }
    c.setState({ route: null }); });
}
// panels and windows: the general settings, the tutorials, the project file, the inspector, the layouts
c.setState({ src: 'synth', wf: 'full', layer: 'guided', stage: 'flow' });
for (const st of [{ menu: true }, { tourList: true }, { pf: true }, { layoutOpen: true, layStage: 'load' }]) { c.setState(st); R(c, 'panel ' + JSON.stringify(st)); c.setState({ menu: false, tourList: false, pf: false, layoutOpen: false }); }
// the layouts editor in every step of the full pipeline
{ let v = c.renderVals(); v.openLayout(); v = c.renderVals(); v.laySteps.forEach((ls) => { ls.pick(); let w = c.renderVals(); R(c, 'layouts ' + ls.label);
  w.layPalette.forEach((p) => { p.pick(); R(c, 'layout pick'); }); c.renderVals().resetLay(); }); c.renderVals().closeLayout(); }
need(states > 300, 'states visited: ' + states);
need(LINKS.inspect > 50 && LINKS.prep > 10, 'G: the links checked in ' + LINKS.inspect + ' states with data panels and ' + LINKS.prep + ' with the preprocessing step');
console.log('links: inspector checked in ' + LINKS.inspect + ' states, preprocessing step in ' + LINKS.prep);

// ================================================================= B: display names
need(NAMES.arms.A1 && NAMES.arms.A2 && NAMES.arms.A5, 'B: the arms named in names.json');
TOURS.tours.forEach((t) => { scan('tour ' + t.id, nm(t.title) + ' ' + nm(t.about)); t.steps.forEach((s) => { scan('tour ' + t.id, nm(s.title)); LAYERS.forEach((l) => scan('tour ' + t.id + '/' + l, nm(s.text[l]))); }); });
scan('tours data', nm(TOURS.data)); PAGE.split('\n').forEach((l, i) => scan('page line ' + (i + 1), l));
need(!/@(synth|A\d)@/.test(PAGE), 'B: the page has its names filled');

// ================================================================= C: the architecture layout
const XR0 = new Function('DCLogic', M.code + '\nreturn XDB;')(DCLogic);
const ARCH_OK = new Set(['cr.pick', 'goUp', 'goEnc', 'goFlow', 'goStem', 'goHead', 'es.pick', 'ft.pick', 'pt.pick', 'toggleExp', 'hr.pick']);
// the layout in the workflows that show it: the full pipeline (setting up a training), Diagnose a model, and Infer from a recording
// (there the layout is placed in the Model step through the layouts editor: that workflow has no Architecture step)
for (const [wf, stage, lay] of [['full', 'arch', {}], ['diag', 'arch', {}], ['infer', 'model', { model: ['model', 'arch'] }]]) for (const layer of LAYERS) for (const p of [[], ['enc'], ['enc', 'block', 0], ['enc', 'stem'], ['enc', 'head'], ['flow'], ['flow', 'tr', 2]]) {
  c.setState({ wf, layer, stage, lay, path: p, comp: null, archExpOff: false, menu: false });
  const { v, info } = R(c, 'arch ' + wf + '/' + layer + '/' + p.join('.'));
  need(info.archInputs === 0, 'C: no input in the architecture layout (' + wf + ', ' + layer + ')');
  need(info.archEvents.every((h) => ARCH_OK.has(h)), 'C: only navigation and the switch act in the layout: ' + info.archEvents.filter((h) => !ARCH_OK.has(h)).join(','));
  need(v.hpRows.every((h) => Object.keys(h).every((k) => typeof h[k] !== 'function' || k === 'pick')), 'C: the values are read only (no stepper)');
  if (!p.length) { const hp0 = JSON.stringify(c.state.hp || null);
    v.hpRows.forEach((h) => { h.pick(); const rp = R(c, 'arch value ' + h.id); const X = explainFor(XR0, h.id, layer);
      need(JSON.stringify(c.state.hp || null) === hp0 && rp.v.infoTitle === X.name && rp.v.archSecs.length === X.sections.length && rp.info.holes.has('archSecs'),
        'C: selecting ' + h.id + ' shows its explanation in the layout\'s panel and changes nothing');
      rp.v.toggleExp(); const ro = R(c, 'arch value off'); need(!ro.info.holes.has('archSecs') && ro.v.infoTitle === X.name, 'C: the Explanations switch hides it'); ro.v.toggleExp(); });
    c.setState({ archEx: null }); }
  need(info.tours.has('arch'), 'C: the layout is shown in ' + wf);
  const loadedWf = wf !== 'full', txt = info.archTexts.join(' | ');
  need(loadedWf === txt.includes('This model is loaded: it can be inspected, not changed.'), 'C: the loaded-model line in ' + wf);
  need(loadedWf === info.hrefs.some((h) => h.arch && h.href === 'Builder.dc.html' && h.tour === 'arch-builder'), 'C: Open the model builder (expert) in ' + wf);
  need(!loadedWf === info.hrefs.some((h) => h.arch && h.href === 'Builder.dc.html' && h.tour === 'arch-tune'), 'C: Tune the search in the model builder in ' + wf);
  need(txt.includes('This layout is the simple view of the model; the builder is the full, explorable one.'), 'C: the simple-view line');
  need(info.hrefs.some((h) => h.arch && h.href === 'Arms.dc.html'), 'C/G: the architecture links to the arms');
  need(info.holes.has('infoWhat') && txt.includes(v.infoTitle), 'C: explanations on by default, with the title');
  v.toggleExp(); const off = R(c, 'arch explanations off');
  need(!off.info.archTexts.includes(v.infoWhat) && off.info.archTexts.includes(v.infoTitle) && !off.info.holes.has('infoWhy') && off.v.archExpChecked === 'false',
    'C: Explanations off hides the three texts and keeps the title');
  off.v.toggleExp(); need(c.renderVals().archExpOn === true, 'C: on again');
}
need(/>Explanations<span/.test(M.markup) || M.markup.includes('Explanations<span'), 'C: the switch is labelled Explanations');
{ c.setState({ wf: 'infer', stage: 'model' }); const ri = R(c, 'model links').info; need(ri.hrefs.some((h) => h.href === 'Arms.dc.html') && ri.hrefs.some((h) => h.href === 'Builder.dc.html'), 'G: the Model step links to the arms and the builder'); }

// ================================================================= D: folders, the optional project file, the project-file panel
c.setState({ src: 'synth', layer: 'guided', wf: 'infer', stage: 'load', loaded: {}, pfile: false, seen: {}, route: null });
{ let { v, info } = R(c, 'load infer');
  need(v.loadItems.map((x) => x.label).join() === 'Model file,Folder of the recordings', 'D: infer starts from a model file and a folder');
  need(info.texts.some((t) => t.startsWith('No file needed: it is built as you go through the steps')), 'D: the line on the project file being built');
  need(v.pfParts.map((p) => p.label).join() === 'Data,Preprocessing,Architecture and search,Training,Where it runs' && v.pfParts.every((p) => p.state !== 'set'), 'D: five parts, none set');
  v.loadItems[1].pick(); ({ v, info } = R(c, 'load listing'));
  need(info.texts.some((t) => /synth_real_R0\/: one shard, 324 windows/.test(t)) && info.texts.some((t) => /illustrative listing/.test(t)), 'D: the folder is listed, labelled illustrative');
  v.loadItems[0].pick(); v = c.renderVals();
  need(v.pfParts.map((p) => p.state).join() === 'set,set,set,set,not needed', 'D: a loaded model sets data, preprocessing, architecture, training: ' + v.pfParts.map((p) => p.state).join());
  c.setState({ wf: 'full', loaded: {}, seen: {} }); v = c.renderVals();
  need(v.loadItems.map((x) => x.label + ':' + x.kind).join() === 'Folder of the simulations:Folder,Folder of the recordings:Folder', 'D: the full pipeline starts from two folders');
  need(v.pfParts.every((p) => p.state === 'open'), 'D: full pipeline, every part open');
  v.loadItems.forEach((x) => x.pick()); v = c.renderVals(); need(v.pfParts[0].state === 'set', 'D: data set once both folders are named');
  ['prep', 'arch', 'train'].forEach((st) => { c.renderVals().flow.filter((f) => f.label === { prep: 'Preprocessing', arch: 'Architecture', train: 'Training' }[st])[0].pick(); });
  c.setState({ route: 'cluster' }); v = c.renderVals(); need(v.pfParts.every((p) => p.state === 'set'), 'D: each step writes its part: ' + v.pfParts.map((p) => p.state).join());
  c.setState({ loaded: {}, seen: {}, route: null, pfile: false, stage: 'load' }); v = c.renderVals(); v.togglePfile(); v = c.renderVals();
  need(v.pfile && v.pfParts.every((p) => p.state === 'set' && p.from === 'from your project file'), 'D: a project file sets every part');
  c.setState({ pfile: false });
  for (const wf of WFS) { c.setState({ wf, stage: 'flow' }); const vv = c.renderVals(); need(typeof vv.togglePf === 'function', 'D: the panel opens from ' + wf);
    vv.flow.forEach((f) => { f.pick(); const ii = R(c, 'pf-btn ' + wf).info; need(ii.tours.has('pf-btn'), 'D: the Project file button in every step'); }); } }

// ================================================================= E: the Run step
c.setState({ src: 'synth', wf: 'full', layer: 'guided', stage: 'run', route: 'local', rsDone: {}, rsRun: null });
{ let v = c.renderVals();
  need(v.rsItems.map((x) => x.label).join() === 'Smoke tests,Dry runs,The whole chain', 'E: three stages in order');
  v.rsItems[1].start(); v.rsItems[2].start(); need(!c.state.rsRun, 'E: the dry runs and the whole chain are locked before the smoke tests');
  need(v.rsItems[1].dis === 'true' && v.rsItems[2].dis === 'true' && /locked/.test(v.rsItems[1].state), 'E: the locked stages say so');
  function finish(k) { v = c.renderVals(); v.rsItems.filter((x) => x.tour === 'rs-' + k)[0].start(); need(c.state.rsRun && c.state.rsRun.key === k, 'E: ' + k + ' starts');
    for (const L of LAYERS) { c.setState({ layer: L }); now += 300; [...INTERVALS.values()].forEach((f) => f()); const rr = R(c, 'run ' + k + ' ' + L);
      need(rr.info.tours.has('rs-progress'), 'E: progress shown');
      need((rr.info.holes.has('rpCount') && rr.v.dRpStd === (L === 'guided' ? 'none' : 'flex')) && rr.v.dRpExp === (L === 'guided' || L === 'standard' ? 'none' : 'block'), 'E: three levels of progress at ' + L); }
    c.setState({ layer: 'guided' }); now += 20000; [...INTERVALS.values()].forEach((f) => f()); need(c.state.rsDone[k] && !c.state.rsRun && INTERVALS.size === 0, 'E: ' + k + ' passes'); }
  finish('smoke'); v = c.renderVals(); v.rsItems[2].start(); need(!c.state.rsRun, 'E: the whole chain is locked before the dry runs');
  finish('dry'); finish('full'); need(c.renderVals().rsAll, 'E: all three passed');
  for (const L of LAYERS) { c.setState({ layer: L }); const t = c.renderVals().localNote; need(L === 'expert' || L === 'author' ? /proposed/.test(t) : !/proposed/.test(t), 'E: the local route is proposed in the expert and author texts only (' + L + ')'); } }
// the cluster: keys in config.py's schema, the cross rule on passing and failing values, against config.validate
const CFG = fs.readFileSync(TOOL + '/hpc/pipeline/config.py', 'utf8');
const block = (name) => { const a = CFG.indexOf(name + ' = ('); let d = 0, i = CFG.indexOf('(', a); for (let k = i; k < CFG.length; k++) { if (CFG[k] === '(') d++; if (CFG[k] === ')') { d--; if (!d) return CFG.slice(i, k); } } };
const SYN_SRC = CFG.slice(CFG.indexOf('SCHEMA_SYNTHETIC = tuple('), CFG.indexOf('_GAP_MODES ='));
const KEYS = new Set([...block('SCHEMA').matchAll(/\("([a-z_.]+)", "/g)].map((m) => m[1]).concat([...SYN_SRC.matchAll(/\("([a-z_.]+)", "/g)].map((m) => m[1])));
need(KEYS.has('resources.max_cores') && KEYS.has('search.trial.ncpus') && KEYS.size > 100, 'E: the schema parsed from config.py (' + KEYS.size + ' keys)');
function leaves(o, p, out) { Object.keys(o).forEach((k) => { const v = o[k], q = p ? p + '.' + k : k; if (v && typeof v === 'object' && !Array.isArray(v)) leaves(v, q, out); else out.push(q); }); return out; }
const CASES = [];
for (const src of ['synth', 'demo']) {
  c.setState({ src, wf: 'full', stage: 'run', route: 'cluster', cl: null, clDone: {}, copied: false, layer: 'guided' });
  let { v, info } = R(c, 'cluster ' + src);
  const keys = leaves(JSON.parse(v.clJson), '', []);
  need(keys.every((k) => KEYS.has(k)), 'E: every key of the block is in config.py SCHEMA: ' + keys.filter((k) => !KEYS.has(k)).join(','));
  ['paths.work_root', 'envs.train', 'resources.max_cores', 'driver.ncpus', 'search.trial.ncpus', 'search.max_concurrent_trials', 'best_fit.ncpus'].forEach((k) => need(keys.indexOf(k) >= 0, 'E: the block writes ' + k));
  need(info.texts.some((t) => /proposed/.test(t)) && info.texts.includes('python -m sbitool run &lt;project&gt;.json'), 'E: the one call, labelled proposed');
  need(info.texts.some((t) => /mapped onto the file/.test(t)), 'E: the folders are mapped onto the schema keys, said in one line');
  need(v.clRows.length >= 10 && info.tours.has('cl-copy'), 'E: the submission settings and Copy');
  need(v.clOk, 'E: the source\'s values pass the rule (' + src + ')');
  v.copy(); need(c.state.copied && CLIP === v.clJson, 'E: Copy writes the block');
  v.clStages[1].mark2(); need(!(c.state.clDone || {}).dry, 'E: on the cluster too the dry run waits for the smoke tests');
  v.clStages[0].mark2(); c.renderVals().clStages[1].mark2(); c.renderVals().clStages[2].mark2(); need(c.state.clDone.full, 'E: the three stages, in order');
  CASES.push({ src, block: JSON.parse(v.clJson), frame: v.clProbs.map((p) => p.t) });
  const bad = [{ max_cores: 10 }, { max_cores: 12, driver: 4, tn: 8 }, { max_cores: 11, driver: 4, tn: 6, bfn: 8 }, { max_cores: 120, driver: 4, tn: 8, bfn: 8 },
    { max_cores: 13, driver: 4, tn: 8, bfn: 9 }, { max_cores: 64, driver: 4, tn: 60, bfn: 2 }, { max_cores: 64, driver: 4, tn: 61 }];
  if (src === 'demo') bad.push({ capA2: 16 }, { capA2: 256 }, { capA1: 64, tn: 64, bfn: 16, max_cores: 70 }, { capA5: 32, tn: 32, bfn: 16 }, { capA5: 16, tn: 32 });
  bad.forEach((b) => { c.setState({ cl: b }); const rr = R(c, 'cluster ' + src + ' ' + JSON.stringify(b)); CASES.push({ src, set: b, block: JSON.parse(rr.v.clJson), frame: rr.v.clProbs.map((p) => p.t) });
    if (rr.v.clProbs.length) { need(rr.info.tours.has('cl-problem') && rr.v.copyDis === 'true' && rr.v.clStages.every((q) => q.dis === 'true' || q.state === 'passed'), 'E: a failing rule shows the problem, blocks Copy and the stages'); } });
  // the steppers move their values
  c.setState({ cl: null }); v = c.renderVals(); v.clRows.forEach((row) => { const before = row.value; row.plus(); const after = c.renderVals().clRows.filter((q) => q.id === row.id)[0].value;
    need(after !== before, 'E: + changes ' + row.id); c.renderVals().clRows.filter((q) => q.id === row.id)[0].minus(); }); c.setState({ cl: null });
}
fs.writeFileSync('/tmp/main_check_cases.json', JSON.stringify(CASES));
const ORACLE = `
import json, sys, copy
sys.path.insert(0, '${TOOL}/hpc/pipeline')
import config as C
def deep(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): deep(a[k], v)
        else: a[k] = v
out = []
for case in json.load(open('/tmp/main_check_cases.json')):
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
{ let res = null; try { res = JSON.parse(cp.execFileSync('python3', ['-c', ORACLE], { encoding: 'utf8' })); } catch (e) { need(false, 'E: the oracle (config.validate) ran: ' + String(e).slice(0, 300)); }
  if (res) { let pass = 0, fail = 0; res.forEach((o, i) => { const cs = CASES[i];
      need(o.other.length === 0, 'E: the block merged into the project file is otherwise valid: ' + o.other.slice(0, 2).join(' / '));
      need((o.cross.length > 0) === (cs.frame.length > 0) && o.cross.length === cs.frame.length, 'E: the frame\'s rule agrees with config.validate on ' + cs.src + ' ' + JSON.stringify(cs.set || {}) + ': frame ' + JSON.stringify(cs.frame) + ' code ' + JSON.stringify(o.cross));
      if (cs.frame.length) fail++; else pass++; });
    need(pass >= 3 && fail >= 8, 'E: passing (' + pass + ') and failing (' + fail + ') cases'); console.log('cross rule vs config.validate: ' + res.length + ' cases, ' + pass + ' passing, ' + fail + ' failing'); } }

// ================================================================= F: every setting's explanation, through explainFor at the current layer
{ const STUBDIR = '/tmp/main_check_stub'; cp.execFileSync('python3', [DIR + '/gen3.py', PROTO + '/shared/explain_stub.json', STUBDIR], { cwd: DIR, encoding: 'utf8' });
  const MS = load(STUBDIR + '/Main.dc.html'); const XS = new Function('DCLogic', MS.code + '\nreturn XDB;')(DCLogic), XR = new Function('DCLogic', M.code + '\nreturn XDB;')(DCLogic);
  const TEXTS = JSON.parse(fs.readFileSync(PROTO + '/texts/explain.json', 'utf8'));
  EXIDS.forEach((id) => {
      LAYERS.forEach((L, k) => { const e = explainFor(XS, id, L); need(e.found && e.sections.length === [1, 4, 7, 9][k], 'F: ' + id + ' at ' + L + ': ' + e.sections.length + ' sections against the stub');
      const f = explainFor(XR, id, L); need(f.found, 'F: ' + id + ' found in the texts'); });
    need(TEXTS.params[id] ? JSON.stringify(XR.params[id]) === JSON.stringify(TEXTS.params[id]) : XR.params[id] === undefined || XR.params[id].guided.startsWith('STUB'), 'F: ' + id + ' from texts/explain.json where it has it'); });
  // every id has a rendered "i" whose handler opens it in the inspector, at every layer
  const OPENED = new Set();
  const visit = [{ wf: 'full', stage: 'load' }, { wf: 'infer', stage: 'load' }, { wf: 'full', stage: 'run', route: 'local' }, { wf: 'full', stage: 'run', route: 'cluster' },
    { wf: 'infer', stage: 'infer' }, { wf: 'infer', stage: 'regions' }, { wf: 'infer', stage: 'prep' }, { wf: 'full', stage: 'run', route: 'cluster', src: 'demo' },
    { wf: 'infer', stage: 'post', cfg: true }, { wf: 'infer', stage: 'infer', cfg: true }, { wf: 'infer', stage: 'data', cfg: true }, { wf: 'infer', stage: 'prep', cfg: true },
    { wf: 'infer', stage: 'regions', cfg: true }, { wf: 'infer', stage: 'model' }, { wf: 'infer', stage: 'summary' }, { wf: 'full', stage: 'search' }, { wf: 'full', stage: 'train' },
    { wf: 'full', stage: 'sim' }, { wf: 'prepro', stage: 'load' }];
  for (const L of LAYERS) for (const st of visit) { c.setState(Object.assign({ src: 'synth', layer: L, ex: null, route: null, cl: null, cfg: false }, st)); const rr = R(c, 'F ' + JSON.stringify(st));
    rr.info.events.forEach((e) => { const id = Object.keys(c._exF || {}).filter((k) => c._exF[k] === e.fn)[0]; if (!id) return;
      e.fn(); const r2 = R(c, 'F open ' + id + ' ' + L); OPENED.add(id + '/' + L);
      need(r2.v.exOn && r2.info.tours.has('explain-panel') && r2.v.exSecs.length === explainFor(XR, id, L).sections.length && r2.v.exName === explainFor(XR, id, L).name, 'F: ' + id + ' shown at ' + L);
      c.setState({ ex: null, cfg: !!st.cfg }); }); }
  EXIDS.forEach((id) => LAYERS.forEach((L) => need(OPENED.has(id + '/' + L), 'F: an i opens ' + id + ' at ' + L)));
  // sub- and superscripts rendered as segments
  const sg = c._segs('h_{psi}(x) and m^{k}'); need(sg.length === 4 && sg[1].sub && sg[3].sup, 'F: _{sub} and ^{sup} as segments'); }

// ================================================================= G: one recording at a time; the preprocessing window
c.setState({ src: 'synth', wf: 'infer', stage: 'prep', recSel: 0, layer: 'guided' });
{ let { v, info } = R(c, 'prep'); need(v.recs.length === 2 && v.recs.filter((q) => q.pressed === 'true').length === 1, 'G: one of the cohorts selected');
  need(info.hrefs.some((h) => h.href === 'Preprocess.dc.html'), 'G: the link to How preprocessing works');
  { const tk = parse(M.markup), i0 = tk.findIndex((t) => t.attrs && t.attrs['data-tour'] === 'prepbench-link'), i1 = tk.findIndex((t) => t.attrs && t.attrs['data-tour'] === 'prep-link');
    need(i0 >= 0 && i1 > i0 && /var\(--accent\)/.test(tk[i0].attrs.style) && tk[i0].attrs.href === 'PrepBench.dc.html' && tk[i0 + 1].text === 'Open the preprocessing workbench' && tk[i1 + 1].text === 'How preprocessing works',
      'G: the workbench is the primary action of the preprocessing step, before How preprocessing works'); }
  { const tk = parse(M.markup), k = tk.findIndex((t) => t.attrs && t.attrs.href === 'Inspect.dc.html'); need(k >= 0 && tk[k + 1].text === 'Open the data inspector', 'G: Open the data inspector'); }
  v.recs[1].pick(); v = c.renderVals(); need(v.recNow === 'cohort R3 (gap 0.3)' && v.recs[1].pressed === 'true' && v.recs[0].pressed === 'false', 'G: selecting R3');
  need(v.srcRec.indexOf('R3') >= 0, 'G: the selection changes the recording the screens describe');
  need(v.prepLoaded && !v.prepSetup, 'G: with a loaded model the values are read only'); c.setState({ wf: 'full' }); v = c.renderVals(); need(v.prepSetup, 'G: when setting up, they are set on the selected recording');
  c.setState({ src: 'demo' }); v = c.renderVals(); need(v.recs.length === 3, 'G: the illustrative folder has three recordings'); c.setState({ recSel: 0 }); }

// ================================================================= A: the tutorials
const T = TOURS; need(T.frame === 'Main' && typeof T.data === 'string' && T.data.length > 40, 'A: the tour file\'s frame and data');
const DO = (c._tourMaps(), c._tourDo), OKP = c._tourOk;
const ALLTARGETS = new Set([...M.markup.matchAll(/data-tour="([^"{]+)"/g)].map((m) => m[1]));
const VISITED = new Set();
// dynamic targets (data-tour="{{ ... }}") are the per-item ones: load-*, rs-*, cs-*, cl-*, clf-*, route-*
T.tours.forEach((t) => {
  need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length, 'A: tour ' + t.id + ' has its title, about and minutes');
  need(t.steps[0].action && t.steps[0].action.startsWith('setup_'), 'A: tour ' + t.id + ' sets what it needs at its start');
  const cc = new M.Component({}); cc.setState({ entered: true, pal: 'rose' }); cc.renderVals(); const D2 = cc._tourDo, O2 = cc._tourOk;
  cc._tourStart(t.id); let v = cc.renderVals();
  t.steps.forEach((s, i) => {
    need(s.title && LAYERS.every((L) => typeof s.text[L] === 'string' && s.text[L].length > 3), 'A: ' + t.id + ' step ' + (i + 1) + ' has a title and four texts');
    need(!s.action || typeof D2[s.action] === 'function', 'A: action ' + s.action + ' exists');
    need(!s.expect || typeof O2[s.expect] === 'function', 'A: predicate ' + s.expect + ' exists');
    for (const L of LAYERS) { const save = cc.state.layer; cc.setState({ layer: L }); const rr = render(TOK, cc.renderVals()); resolve(rr, 'tour ' + t.id + ' step ' + (i + 1) + ' ' + L);
      cc.setState({ layer: save }); }
    const rr = render(TOK, v = cc.renderVals());
    const after = () => { if (!s.action || i > 0) return false; const c9 = new M.Component({}); c9.setState(Object.assign({}, cc.state)); c9.renderVals(); c9._tourDo[s.action]();
      return render(TOK, c9.renderVals()).tours.has(s.target); };
    need(rr.tours.has(s.target) || after(), 'A: ' + t.id + ' step ' + (i + 1) + ': the target ' + s.target + ' is rendered (visible) when the step is reached');
    need(v.tcD === 'flex' && v.tcCount === (i + 1) + ' of ' + t.steps.length && v.tcStep === nm(s.title), 'A: the coach card shows ' + t.id + ' step ' + (i + 1));
    need(v.tcText === nm(s.text[cc.state.layer || 'guided']), 'A: the coach text is the current layer\'s');
    VISITED.add(s.target);
    if (s.expect) { need(!O2[s.expect](cc.state), 'A: ' + t.id + ' step ' + (i + 1) + ' (' + s.expect + ') is not passed before its action');
      need(v.tcWaitD === 'block' && v.tcDoD === (s.action ? 'block' : 'none') && v.tcNextDis === 'true', 'A: waiting for you, Do it for me, Next disabled');
      v.tcNext(); need(cc.state.tour.i === i, 'A: Next does not pass a waiting step'); }
    if (s.action) { v.tcDo(); v = cc.renderVals(); }
    if (s.expect) need(O2[s.expect](cc.state), 'A: ' + t.id + ' step ' + (i + 1) + ': ' + s.expect + ' holds after ' + s.action);
    v = cc.renderVals(); need(v.tcNextDis === 'false' && v.tcWaitD === 'none', 'A: the step can be passed');
    if (i === t.steps.length - 1) need(v.tcNextLabel === 'Finish', 'A: the last step says Finish');
    v.tcNext(); v = cc.renderVals();
  });
  need(cc.state.tour === null, 'A: tour ' + t.id + ' reaches its end');
  cc.componentWillUnmount(); INTERVALS.clear();
});
// Back, End, the list
{ const cc = new M.Component({}); cc.setState({ entered: true }); let v = cc.renderVals(); v.toggleTours(); v = cc.renderVals(); need(v.tourItems.length === T.tours.length && render(TOK, v).tours.has('tour-list'), 'A: the list of tours');
  v.tourItems[0].pick(); v = cc.renderVals(); v.tcDo(); v = cc.renderVals(); v.tcNext(); v = cc.renderVals(); v.tcBack(); need(cc.state.tour.i === 0, 'A: Back'); v.tcEnd(); need(cc.state.tour === null, 'A: End'); }
// the ring is measured from the target (the DOM stand-in)
{ const cc = new M.Component({}); cc.setState({ entered: true }); let v = cc.renderVals(); const el = { getBoundingClientRect: () => ({ left: 100, top: 200, right: 300, bottom: 260, width: 200, height: 60 }), scrollIntoView() {} };
  const root = { querySelector: (q) => /data-tour="tutorials"/.test(q) ? el : null, getBoundingClientRect: () => ({ left: 0, top: 0 }) };
  v.setRoot(root); cc.setState({ tour: { id: 'start', i: 10 } }); cc.componentDidUpdate(); v = cc.renderVals();
  need(v.ringD === 'block' && v.ringL === 94 && v.ringW === 212, 'A: the ring round the target (' + v.ringL + ',' + v.ringW + ')'); v.setRoot(null); }
// coverage of the panels, tabs and control groups
const MUST = ['header-source', 'tutorials', 'tour-list', 'settings-btn', 'pf-btn', 'pf-panel', 'pf-close', 'flow', 'flow-home', 'step-nav', 'step-next', 'step-settings',
  'cfg-sheet', 'cfg-close', 'explain-panel', 'explain-close', 'load', 'load-status', 'load-pfile', 'load-pfile-switch', 'load-model', 'load-recs', 'probe', 'synth-note-rec', 'probe-stat',
  'legend', 'sel-electrode', 'raster', 'raster-controls', 'single', 'regions', 'regions-exclude', 'regions-excl', 'probe-fit', 'inspect-link', 'prep', 'prep-recs', 'prepbench-link', 'prep-link', 'job', 'job-link',
  'arch', 'arch-drawing', 'arch-hp', 'arch-info', 'arch-explain', 'arch-crumbs', 'arch-tune', 'arch-builder', 'arch-arms', 'route', 'route-choice', 'route-local', 'route-cluster',
  'rs-list', 'rs-smoke', 'rs-dry', 'rs-full', 'rs-progress', 'cl-folders', 'cl-settings', 'cl-max_cores', 'cl-problem', 'cl-file', 'cl-copy', 'cs-list', 'cs-smoke', 'cs-dry', 'cs-full',
  'cl-call', 'model', 'model-calib', 'model-links', 'expert', 'author', 'run-row', 'run-draws', 'run-btn', 'progress', 'result', 'result-gate', 'windows', 'summary',
  'menu-style', 'menu-logo', 'menu-layer', 'menu-workflow', 'menu-data', 'menu-close', 'menu-layouts', 'lay-steps', 'lay-palette', 'lay-placed', 'lay-reset', 'lay-done'];
const missing = MUST.filter((t) => !VISITED.has(t));
need(missing.length === 0, 'A: the tours cover every panel, tab and control group; missing ' + JSON.stringify(missing));
const staticNotVisited = [...ALLTARGETS].filter((t) => !VISITED.has(t) && !MUST.includes(t));
need(staticNotVisited.length === 0, 'A: every static data-tour is listed and visited; not visited: ' + JSON.stringify(staticNotVisited));
MUST.forEach((t) => need(ALLTARGETS.has(t) || ALLT.has(t), 'A: the target ' + t + ' exists in the markup'));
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
      [['cfgItems', 'name'], ['clRows', 'label'], ['loadItems', 'label'], ['hpRows', 'label'], ['clFolders', 'label'], ['rsItems', 'label'], ['clStages', 'label'], ['jobEx', 'label']]
        .forEach(([k, lab]) => (v[k] || []).forEach((it) => { const id = it.pid || it.id; if (!id || !explainFor(XR1, id, 'guided').found) NOEX.add(k + ': ' + it[lab]); else PARAMS.add(id); })); }); }
  [...PARAMS].forEach((id) => { if (!explainFor(XR1, id, 'guided').found) NOEX.add('param ' + id + ' not in the texts'); });
  console.log('parameters shown with an explanation: ' + PARAMS.size + ' ids: ' + [...PARAMS].sort().join(', '));
  console.log('display controls (described in place, no id): ' + [...DISPLAYS].join(' | '));
  console.log('settings shown with a value and without an explanation: ' + (NOEX.size ? JSON.stringify([...NOEX].slice(0, 20)) : 'none'));
  need(NOEX.size === 0, 'every parameter shown has its explanation'); }

// ================================================================= the independent check's items: marks, the empty panel, dropout, the wheel
need(MARKS.size === 0, 'F: no rendered text or aria-label shows a raw mark _{..} / ^{..}: ' + JSON.stringify([...MARKS].slice(0, 4)));
{ const cc = new M.Component({}); cc.setState({ entered: true, src: 'synth', layer: 'standard', ex: 'electrodes_per_subset' }); let v = cc.renderVals();
  need(v.exNamePlain === 'Electrodes per subregion n e' && v.exNameSegs.some((q) => q.sub && q.t === 'e') && !v.exNameSegs.some((q) => /[_{}]/.test(q.t)), 'F: the explanation heading renders its marks as segments (' + JSON.stringify(v.exNameSegs) + '), its aria-label plain: ' + v.exNamePlain);
  need(cc._plain('log_{10} λ_{dsn}') === 'log 10 λ dsn' && cc._plain('1 − β_{1}') === '1 − β 1' && cc._plain('q_{omega_{m}}') === 'q omega_m' && cc._plain('(x)_{i}') === '(x)i', 'F: the plain form of marks: ' + cc._plain('log_{10} λ_{dsn}') + ' | ' + cc._plain('q_{omega_{m}}'));
  cc.setState({ ex: null }); v = cc.renderVals(); const ti = render(TOK, v).texts.join(' | ');
  need(v.exSecs.length === 0 && v.exName === '' && !/No explanation is written/.test(ti), 'F: with nothing selected the closed explanation panel holds nothing');
  cc.setState({ wf: 'full', stage: 'arch' }); v = cc.renderVals(); const dr = v.hpRows.find((q) => q.id === 'dropout');
  need(dr && dr.value === '0.1', 'C: the illustrative model\'s dropout is 0.1, as the model builder\'s default (' + (dr && dr.value) + ')'); }
// the mouse wheel (D-211)
{ const cc = new M.Component({}); cc.setState({ entered: true, src: 'synth', wf: 'infer', stage: 'data', layer: 'guided' }); let v = cc.renderVals(); const T = cc._T;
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
  v = cc.renderVals(); cc.setState({ v0: 5, v1: 9 }); v = cc.renderVals(); v.fit(); need(dbl === 2 && win()[0] === 0 && win()[1] === T, 'W: double-click on the raster or the single electrode fits the whole recording');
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
      for (const pk of [null].concat(picks)) { if (pk) pk(); for (const ex of [{}, { cfg: true }, { menu: true }, { pf: true }, { route: 'local' }, { route: 'cluster' }]) { c.setState(ex); look(c, [src, wf, layer, c.state.stage].join('/')); c.setState({ cfg: false, menu: false, pf: false, route: null }); } } }
    for (const layer of LAYERS) T.tours.forEach((t) => t.steps.forEach((st, i) => { const c = new C2({}); c.setState({ entered: true, src: 'synth', layer, tour: { id: t.id, i } }); look(c, 'tour ' + t.id + '/' + i + '/' + layer); }));
    return { hits, ns }; };
  const n0 = n, f0 = fails; const R1 = sens(null), R0 = sens({ A1: 'A1', A2: 'A2', A5: 'A5' }); if (fails === f0) n = n0;   // the markup's own checks were counted already
  need(R1.hits.size === 0 && R1.ns > 1000, 'B: rename test: with the arms renamed in the names table, no rendered text or value shows A1 / A2 / A5 (' + R1.ns + ' states; ' + JSON.stringify([...R1.hits].slice(0, 4)) + ')');
  need(R0.hits.size > 0, 'B: rename test is sensitive: with the table unchanged it finds the arms (' + R0.hits.size + ' strings)'); }

// ================================================================= B: the scan's result
need(VIOL.size === 0, 'B: no code identifier, project name or decision ID in visible text: ' + JSON.stringify([...VIOL].slice(0, 5)));
// no data-tour duplicated as a static target in two places that could both show
FL.forEach((m) => console.log('FAIL', m));
console.log((fails ? 'FAILED ' : 'PASS ') + (n - fails) + ' of ' + n + ' checks; ' + T.tours.length + ' tours, ' + T.tours.reduce((a, t) => a + t.steps.length, 0) + ' steps; ' + states + ' states; '
  + EXIDS.length + ' explanations x 4 layers; ' + VISITED.size + ' targets visited');
process.exit(fails ? 1 : 0);
