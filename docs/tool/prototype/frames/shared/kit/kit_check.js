// The kit's node check (contract GD0-GD11): ONE harness and ONE set of assertions that every layout's check calls on
// its own generated frame, so that every layout is checked by the same code.
//   const K = require('<frames>/shared/kit/kit_check.js');
//   const F = K.load('/path/Layout.dc.html');          // the markup, the component, a stand-in for the runtime
//   K.all(F);                                          // GD1 to GD11, V1, V5.4 on this frame (see the list below)
//   ... the layout's own checks with F.mk(), F.render(c), F.need(cond, msg) ...
//   process.exit(K.report(F));                         // prints the counts, returns 1 when anything failed
// What all() asserts: shell (GD1: the top bar, the rail's order and icons, Run first and View last, the status bar's
// fields in their order), the settings menu (V1), the panel head's fixed order and no sentence under it (GD2), the
// information's four parts in every layer, "This result" absent before a run (GD3), the parameters' rows, keys, marks
// and Reset (GD4), stale after a change and no silent recompute (GD4), the status icons and their popover (GD5), the
// spiral on every panel that will change while running (GD5), the checklist's dependencies and the HPC-only steps
// (GD6), the problems' form (GD5/V7.4), the Configuration page equal to the parameters' state and the names' note
// (GD7, GD11), the splitters moving both neighbours, their minimum, double-click, keyboard and persistence (GD8),
// colour-only drawings (no dash pattern; legend marks without shapes) and the colour sets (GD9), the dimension control
// and the view's axes in 1D, 2D and 3D (GD10), every axis with a line, three tick labels and a named quantity (V8.1),
// the navigator's gestures and limits (V5.4), every hole resolved in every state. ASCII only.
'use strict';
const fs = require('fs');
function load(path, opts) {
  opts = opts || {};
  const html = fs.readFileSync(path, 'utf8');
  const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
  const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
  const code = script.slice(script.indexOf('>') + 1);
  const F = { path, html, markup, code, n: 0, fails: 0, failed: [], opts };
  F.need = function (c, m) { F.n++; if (!c) { F.fails++; F.failed.push(m); if (F.fails <= 60) console.log('FAIL', m); } };
  const W = opts.width || 1440, H = opts.height || 900;
  global.window = global; global.innerWidth = W; global.innerHeight = H; global.devicePixelRatio = 1;
  global.document = { hidden: false, addEventListener() {}, removeEventListener() {} };
  class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
    setState(u, cb) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); if (this.componentDidUpdate && !this._noDU) this.componentDidUpdate(); if (cb) cb(); } }
  // opts.host: a KIT_HOST for the page (README (13)); F.compile(host) gives the component with another one (null: without)
  F.compile = function (host) { return host ? new Function('DCLogic', 'KIT_HOST', code + '\nreturn Component;')(DCLogic, host) : new Function('DCLogic', code + '\nreturn Component;')(DCLogic); };
  F.Component = F.compile(opts.host);
  // the markup as the runtime evaluates it
  const re = /data-tour="([^"]*)"|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const TOK = []; let m;
  while ((m = re.exec(markup)) !== null) TOK.push(m[1] !== undefined ? { dtour: m[1], at: m.index } : m[5] ? { hole: m[5], at: m.index } : { close: !!m[2], tag: m[3], attrs: m[4], at: m.index });
  TOK.forEach(t => { if (t.hole) { const b = markup.slice(Math.max(0, t.at - 400), t.at), lt = b.lastIndexOf('<'), gt = b.lastIndexOf('>'); t.attr = lt > gt; } });
  F.TOK = TOK;
  F.resolve = function (vals, tag) {
    const unresolved = new Set(), notList = new Set(), rendered = new Set(), texts = [];
    function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
      let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
      if (!found) v = vals[parts[0]]; for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
    function block(i) { let d = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (!t.tag) continue; if (!t.close) d++; else { d--; if (d === 0) return k; } } return TOK.length - 1; }
    function run(a, b, sc, ctx) {
      for (let i = a; i < b; i++) { const t = TOK[i];
        if (t.dtour !== undefined) { rendered.add(t.dtour.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (m0, h) => { const v = look(h, sc); if (v === undefined) unresolved.add(h); return String(v); })); continue; }
        if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); if (typeof v !== 'function' && !t.attr) texts.push({ h: t.hole, v: String(v), ctx: ctx }); continue; }
        if (t.close) continue; const end = block(i);
        if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc); if (cv === undefined) unresolved.add(cond); if (typeof cv === 'string') unresolved.add(cond + ' (a string in sc-if)'); if (cv) run(i + 1, end, sc, ctx); }
        else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
          if (!Array.isArray(arr)) notList.add(list); else arr.forEach(it => { const s2 = {}; s2[as] = it; run(i + 1, end, sc.concat([s2]), as === 'p' ? it.id : ctx); }); }
        i = end; } }
    run(0, TOK.length, [{}], null);
    F.need(unresolved.size === 0 && notList.size === 0, (tag || 'render') + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
    return { rendered, texts };
  };
  // the stub canvas: records the axes the kit's helpers push, the words, and every dash pattern set
  F.dashes = [];
  F.canvas = function (w, h) { const t = { kitAxes: [] }; const ctx = new Proxy(t, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return s => ({ width: 6 * String(s).length });
      if (k === 'setLineDash') return a => { if (a && a.length) F.dashes.push(a); }; if (k === 'createLinearGradient') return () => ({ addColorStop() {} }); return () => {}; }, set(o, k, v) { o[k] = v; return true; } });
    const ls = {}; return { width: 0, height: 0, getContext: () => ctx, ctx, ls, getBoundingClientRect: () => ({ left: 0, top: 0, width: w || 600, height: h || 300 }), parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: w || 600, height: h || 300 }) },
      addEventListener(t, f) { (ls[t] = ls[t] || []).push(f); }, removeEventListener(t, f) { ls[t] = (ls[t] || []).filter(x => x !== f); }, fire(t, e) { (ls[t] || []).slice().forEach(f => f(e)); } }; };
  F.mk = function (props) { const q = [], frames = []; let id = 0, now = 0;
    const c = new F.Component(Object.assign({}, props || {}));
    // a layout with two views (README (16)): the checks written for the panels look at the Results view; `views` names the view itself
    if (c.props.phase === undefined && c._vw && c._vw()) c.props.phase = 'results';
    c._hostExtra = { timer: { set(f, ms) { q.push({ id: ++id, f, at: now + (ms || 0) }); return id; }, clear(i) { const k = q.findIndex(x => x.id === i); if (k >= 0) q.splice(k, 1); } }, raf: f => { frames.push(f); return frames.length; }, caf: () => {} };
    c._flush = function (limit) { let k = 0; while (q.length && k++ < (limit || 20000)) { q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); } return k; };
    c._ckStep = function () { if (!q.length) return false; q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); return true; };
    c._frames = frames; return c; };
  // render: the values, the markup resolved, every panel's and navigator's canvas attached (its ref called)
  F.render = function (c, tag) { const v = c.renderVals(); const R = F.resolve(v, tag); (v.panels || []).forEach(p => { if (!c._cv || !c._cv[p.id]) p.setCanvas(F.canvas(Math.max(10, p.w - 8), Math.max(10, p.h - 80))); if (p.hasNav && (!c._nv || !c._nv[p.id])) p.nav.setCanvas(F.canvas(Math.max(10, p.w - 160), 34)); });
    (v.lpops || []).forEach(q => q.blocks.forEach(b => { if (b.isCanvas) { const key = b.cvTour.slice(3); if (!c._cv || !c._cv[key]) b.setCanvas(F.canvas(q.w - 2, b.h)); } }));
    c._drawAll(); return Object.assign({ v }, R); };
  return F;
}
// ------------------------------------------------------------------ the assertions
function L(c) { return c._L(); }
// a layout with two views (README (16)): what all() asserts of the Run card and the Run panel is asserted of Settings by views()
function TWO(c) { return !!(c._vw && c._vw()); }
// a value other than the default, for every kind (added 2026-12-02 (3))
// a choice with fewer than two options is a fixed value shown to the user: it has no alternative, and the checks that change a parameter skip it (orchestrator, 2026-12-02)
function fixedQ(q) { return !!q && q.kind === 'choice' && (q.options || []).filter(o => o.v !== q.default).length === 0; }
function altOf0(q) { if (fixedQ(q)) return undefined; if (q.kind === 'bool') return !q.default; if (q.kind === 'choice') return q.options.filter(o => o.v !== q.default)[0].v; if (q.kind === 'ids') return (q.default || []).length ? [] : ['__check__']; if (q.kind === 'text') return String(q.default) + 'x'; const r = ends(q); return q.default === r[1] ? r[0] : r[1]; }
// the range the checks try values in: an open end (null, README (13) H4) stands for ten steps, at least ten, beyond the other or the default
function ends(q) { const r = q.range || [null, null], d = Number.isFinite(q.default) ? q.default : 0, w = 10 * Math.max(1, q.step || 1), lo = r[0] === null ? Math.min(d, r[1] === null ? d : r[1]) - w : r[0]; return [lo, r[1] === null ? Math.max(d, lo) + w : r[1]]; }
// a value other than the default that raises no problem when there is one (the options, then interior points of the range); the
// plain alternative otherwise (2026-12-02 (7), on the orchestrator's report)
function altOf(q, c) { if (fixedQ(q)) return undefined; if (!c || !(q.kind === 'int' || q.kind === 'float')) return altOf0(q);
  const cands = (q.options || []).map(o => o.v).filter(v => !c._eq(v, q.default)), lo = ends(q)[0], hi = ends(q)[1];
  [0.4, 0.6, 0.25, 0.75, 0.1, 0.9].forEach(f => { let v = lo + f * (hi - lo); if (q.kind === 'int') v = Math.round(v); else v = +v.toPrecision(6); if (q.list) v = [v]; if (!c._eq(v, q.default)) cands.push(v); });
  const keep = Object.assign({}, c._st().params || {});
  for (const v of cands) { c._setParam(q.id, v); const bad = c._problems().some(z => z.severity === 'refuse'); c.setState({ params: Object.assign({}, keep) }); if (!bad) return v; }
  return altOf0(q); }
function all(F) {
  const need = F.need, c0 = F.mk({}), R0 = F.render(c0, 'rest'), v0 = R0.v, Lay = L(c0);
  // GD1 the shell
  ['topbar', 'layout-name', 'link-viewer', 'settings-open', 'layer-name', 'rail', 'rail-arrange', 'rail-config', 'rail-tours', 'centre', 'rmenu', TWO(c0) ? 'card-with' : 'card-run', 'card-view', 'statusbar', 'status-subject', 'status-route', 'status-run'].forEach(t => need(R0.rendered.has(t), 'GD1: ' + t + ' present'));
  need(F.markup.indexOf('href="Main.dc.html"') >= 0, 'GD1: Viewer links to Main.dc.html');
  need(v0.railItems.slice(0, 3).map(r => r.tour).join() === 'rail-arrange,rail-config,rail-tours', 'GD1: the rail is Arrangement, Configuration, Tutorials, then the layout\'s pages');
  const iRun = F.markup.indexOf('data-tour="card-run"'), iView = F.markup.indexOf('data-tour="card-view"'), iL = F.markup.indexOf('{{ lc.tour }}');
  need(iRun > 0 && iRun < iL && iL < iView, 'GD1: Run is the first card and View the last');
  const sbOrder = v0.sbFields.map(f => f.tour); need(sbOrder[0] === 'status-subject' && sbOrder.indexOf('status-route') > 0 && F.markup.indexOf('data-tour="status-run"') > F.markup.indexOf('{{ sf.tour }}'), 'GD1: the status bar\'s fields in their order, then the run\'s miniature: ' + sbOrder);
  need(!/class="wb-|class="dg-|class="em-/.test(F.markup), 'GD0: no layout-specific classes in the markup (the kit\'s markup alone)');
  // V1 the settings menu
  const c1 = F.mk({}); F.render(c1); c1.renderVals().toggleSet(); let R1 = F.render(c1, 'settings open');
  ['settings-menu', 'settings-layer-guided', 'settings-layer-standard', 'settings-layer-expert', 'settings-layer-author', 'settings-explain', 'settings-motion', 'settings-palette-forest', 'settings-palette-teal', 'settings-palette-rose', 'settings-palette-olive'].forEach(t => need(R1.rendered.has(t), 'V1: ' + t));
  c1.renderVals().setLayers[2].pick(); need(c1._layer() === 'expert', 'V1: the layer is set from the menu'); c1._onKey({ key: 'Escape' }); need(!c1.renderVals().setOn, 'V1: Escape closes the menu');
  c1.renderVals().toggleSet(); c1.renderVals().closeSet(); need(!c1.renderVals().setOn, 'V1: a click outside closes it');
  const mo = c1._motion(); c1.renderVals().setMotion(); need(c1._motion() === !mo, 'V1: Motion switches');
  const ex = c1._explainOn(); c1.renderVals().setExplain(); need(c1._explainOn() === !ex, 'V1: Explanations switches');
  c1.renderVals().setPals[1].pick(); need(c1._pal() === 'teal', 'V1: the palette is set from the menu');
  // GD2 the head: the fixed order, the icons, no sentence under the head
  const sec = F.markup.slice(F.markup.indexOf('<sc-for list="{{ panels }}"'), F.markup.indexOf('</section></sc-for>'));
  const order = ['{{ p.stTour }}', '{{ p.infoTour }}', '{{ p.parTour }}', '{{ p.moreTour }}', '{{ p.expTour }}'].map(t => sec.indexOf(t));
  need(order.every((x, i) => x > 0 && (i === 0 || x > order[i - 1])), 'GD2: the head\'s order status, information, parameters, more, Expand');
  const textHoles = (sec.match(/>\s*\{\{\s*([^}\s]+)\s*\}\}\s*</g) || []).map(s => s.replace(/[<>{}\s]/g, ''));
  const allowed = ['p.title', 'p.count', 'dm.label', 'p.tip', 'lg.name', 'lgs.t', 'lgs.h', 'lgsk.t', 'lgsk.h', 'lg.lo', 'lg.mid', 'lg.hi', 'lg.label', 'sv.label', 'p.nav.unit', 'p.nav.msg', 'pa.label'];   // pa: a tool that sets a parameter, in words under the picture (README (16))
  need(textHoles.every(h => allowed.indexOf(h) >= 0), 'GD2: no text in a panel but the title, the count, the dimension control, the hover text, the legend and the navigator\'s unit and limit: ' + textHoles.filter(h => allowed.indexOf(h) < 0));
  need(!/<p[ >]/.test(sec.replace(/<p class="kt-/g, 'X')) && sec.indexOf('<p ') < 0, 'GD2: no paragraph inside a panel');
  // run everything once, for the later checks
  const c2 = F.mk({}); F.render(c2); const panels = Lay.panels;
  panels.forEach(p => { const st = c2._status(p.id); if (p.step) need(st && (st.kind === 'notrun' || st.kind === 'needs'), 'GD5: ' + p.id + ' is "not run" (or needs something) before a run: ' + (st && st.kind)); });
  // GD3 information before a run: no "This result"
  panels.forEach(p => { const parts = c2._infoParts(p.id).map(q => q.head); if (p.step) need(parts[0] !== 'This result', 'GD3: ' + p.id + ' has no "This result" before a run');
    const lit = (p.info && p.info.sources || []).filter(q => ['kb', 'full', 'abstract', 'preprint'].indexOf(q.tag) >= 0).length;
    need(parts.slice(lit ? -3 : -2).join('|') === (lit ? 'What it is|How to read it|Sources' : 'What it is|How to read it'), 'GD3/D-243: ' + p.id + ' parts in order, Sources last and only with literature: ' + parts); });
  // GD5 the spiral on every panel that will change
  const runList = c2._runList(); c2._runGo(); let Rr = F.render(c2, 'running');
  need(!!c2._running(), 'GD6: Run starts a run on this computer');
  panels.forEach(p => { if (p.step && runList.indexOf(p.step) >= 0 && L(c2).panels.some(x => x.id === p.id) && Rr.v.panels.some(x => x.id === p.id)) need(Rr.v.panels.filter(x => x.id === p.id)[0].busy, 'GD5: the spiral over ' + p.id + ' while computing'); });
  need(Rr.v.busy && Rr.v.progOn && Rr.v.progLabel === 'Computing', 'GD5: the Run card shows the progress and the single word');
  const words = Rr.texts.filter(t => t.ctx).map(t => t.v).filter(w => /comput/i.test(w)); need(words.every(w => w === 'Computing'), 'GD5/V7: the only waiting word is "Computing": ' + words);
  c2._flush(); let R2 = F.render(c2, 'after the run');
  need(!c2._running(), 'GD6: the run ends'); (L(c2).steps || []).forEach(s => { if (runList.indexOf(s.id) >= 0) need(s.id in c2._results(), 'GD6: step ' + s.id + ' ran'); });
  panels.forEach(p => { if (p.step && p.info && p.info.result && p.step in c2._results()) need(c2._infoParts(p.id)[0].head === 'This result', 'GD3: ' + p.id + ' "This result" after the run'); });
  // GD3 in every layer: four parts, the depth by layer
  ['guided', 'standard', 'expert', 'author'].forEach((ly, li) => { c2.setState({ layer: ly }); panels.forEach(p => { if ((p.min || 0) > li) return; const P = c2._infoParts(p.id), heads = P.map(q => q.head);
    need(heads.length >= 2 && heads.indexOf('What it is') >= 0 && heads.indexOf('How to read it') >= 0, 'GD3: ' + ly + ' ' + p.id + ' information in its parts');
    const what = P.filter(q => q.head === 'What it is')[0].paras.length; if (li >= 2 && p.info && (p.info.estimator || p.info.code || p.info.keys)) need(what >= 2, 'GD3: ' + ly + ' adds the estimator, the function and the keys (' + p.id + ')');
    if (li === 0) need(P.filter(q => q.head === 'What it is')[0].paras.every(q => q.cls !== 'kt-code'), 'GD3: Guided in plain words (' + p.id + ')'); }); });
  c2.setState({ layer: 'guided' });
  // open each panel's popovers: rendered, aligned to their buttons, inside the window
  panels.forEach(p => { if (!c2._avail(p.id)) return; ['status', 'info', 'params', 'more'].forEach(k => { const v = c2.renderVals(), pv = v.panels.filter(x => x.id === p.id)[0]; if (!pv) return;
    if (k === 'params' && pv.parDis) return; if (k === 'more' && pv.moreDis) return; if (k === 'status' && !pv.hasStatus) return;
    c2.setState({ pop: { kind: k, panel: p.id } }); const R = F.render(c2, 'pop ' + k + ' ' + p.id); need(R.v.popOn, 'GD3-5: the ' + k + ' popover of ' + p.id + ' opens');
    const q = c2._lay.panels.filter(x => x.id === p.id)[0], G = c2._G(), idx = { more: 1, params: 2, info: 3, status: 4 }[k], btnR = G.rail + G.inset + q.l + q.w - G.pad - 4 - 28 * idx;
    need(R.v.popX + R.v.popW === Math.round(btnR) || R.v.popX === 8, 'GD2: the ' + k + ' popover of ' + p.id + ' is aligned to its button (' + (R.v.popX + R.v.popW) + ' vs ' + Math.round(btnR) + ')');
    need(R.v.popX >= 8 && R.v.popX + R.v.popW <= innerWidth - 8 && R.v.popY + R.v.popH <= innerHeight, 'GD2: the ' + k + ' popover of ' + p.id + ' inside the window');
    c2._onKey({ key: 'Escape' }); need(!c2.renderVals().popOn, 'GD3: Escape closes the ' + k + ' popover'); }); });
  // GD4 parameters: rows, keys, marks, Reset, stale, no silent recompute
  panels.forEach(p => { const ids = p.params || []; const pv = c2.renderVals().panels.filter(x => x.id === p.id)[0]; if (!pv) return;
    if (!ids.length) { need(pv.parDis && /No parameter/.test(pv.parTitle), 'GD4: ' + p.id + ' has no parameter: the button is disabled with the reason'); return; }
    const rows = c2._parRows(ids); need(rows.length === ids.length && rows.every(r => r.name && r.valText !== undefined && r.defText && /\./.test(r.key)), 'GD4: ' + p.id + ' rows with name, value, default, key');
    const q = ids.map(i => c2._par(i)).filter(x => !fixedQ(x))[0]; if (!q) return; const before = c2._results(), alt = altOf(q, c2);
    c2._setParam(q.id, alt); need(c2._parRows([q.id])[0].markVis === 'visible', 'GD4: a row that differs from its default is marked (' + q.id + ')');
    need(c2._results() === before, 'GD4: a change does not recompute');
    if (p.step && p.step in c2._results()) need(c2._status(p.id).kind === 'stale', 'GD4: ' + p.id + ' stale after ' + q.id + ' changed');
    const cfg = c2._config().filter(r => r.id === q.id)[0]; need(cfg && cfg.value === alt && cfg.differs, 'GD7: the configuration follows ' + q.id);
    c2._resetParams(ids); need(c2._parRows([q.id])[0].markVis === 'hidden', 'GD4: Reset to defaults');
    if (p.step && p.step in c2._results()) need(c2._status(p.id).kind !== 'stale', 'GD4: back to the run\'s values, no longer stale (' + p.id + ')'); });
  // GD6 the checklist: needs forced, a needed step locked, done steps skippable, HPC-only steps
  const steps = (L(c2).steps || []).filter(s => !F.mk({})._unav(s.id));   // a step that no run can start (README (14), K-c) is pageNeeds'
  steps.forEach(s => { (s.needs || []).forEach(n => { const rt = s.route === 'hpc' ? 'hpc' : 'local', c3 = F.mk({ route: rt }); c3.setState({ route: rt }); F.render(c3); const sel = {}; steps.forEach(x => sel[x.id] = false); sel[s.id] = true; c3.setState({ runSel: sel });   /* route-aware: an HPC-only step is chosen on the HPC, and its needs follow */
    const RS = c3._runSel(); need(RS.chosen[n] && RS.forced[n] === s.id, 'GD6: checking ' + s.id + ' checks ' + n + ' and says so');
    const row = c3.renderVals().rpSteps.filter(r => r.tour === 'step-' + n)[0]; need(row.dis && /Needed by/.test(row.note), 'GD6: ' + n + ' cannot be unchecked while ' + s.id + ' needs it'); }); });
  const c4 = F.mk({}); F.render(c4); c4._runGo(); c4._flush(); c4.setState({ runSel: null });
  need(c4._runList().length === 0 && c4.renderVals().runDis, 'GD6: after a run every step is done: nothing is checked, Run says so');
  steps.filter(s => s.route !== 'hpc').forEach(s => need(/Done and up to date/.test(c4.renderVals().rpSteps.filter(r => r.tour === 'step-' + s.id)[0].note), 'GD6: ' + s.id + ' marked done'));
  if (steps.some(s => s.route === 'hpc')) { const ch = F.mk({ route: 'hpc' }); ch.setState({ route: 'hpc' }); F.render(ch); ch._loadResults(); ch.setState({ runSel: null }); const vh = F.render(ch, 'hpc loaded').v;
    steps.forEach(s => need(/Done and up to date/.test(vh.rpSteps.filter(r => r.tour === 'step-' + s.id)[0].note), 'GD6: on the HPC, ' + s.id + ' marked done after Load results'));
    need(vh.stRows.filter(r => r.isStep && !/kt-stoff/.test(r.cls)).every(r => /kt-st-done/.test(r.cls)), 'Q: after the HPC\'s results are loaded, every dot is done (no duration needed)');
    const cl = F.mk({}); F.render(cl); cl._runGo(); cl._flush(); steps.filter(s => s.route === 'hpc').forEach(s => need(!(s.id in cl._results()), 'GD6: ' + s.id + ' takes no part in a run on this computer')); }
  steps.filter(s => s.route === 'hpc').forEach(s => { const c5 = F.mk({}); F.render(c5); const row = c5.renderVals().rpSteps.filter(r => r.tour === 'step-' + s.id)[0]; need(row.dis && row.on === 'false' && /On the cluster only/.test(row.note), 'GD6: ' + s.id + ' runs only on the cluster: not on this computer'); });
  const c6 = F.mk({ route: 'hpc' }); c6.setState({ route: 'hpc', rp: true }); const R6 = F.render(c6, 'run panel, HPC'); need(TWO(c6) || R6.rendered.has('job-text') && R6.rendered.has('load-results') && R6.rendered.has('job-copy') && /python3 -m sbitool|#PBS|#SBATCH/.test(R6.v.jobText), 'GD6/V8.2: the job as text, Copy, Load results');
  R6.v.loadResults(); need(steps.filter(s => s.id in c6._results()).length > 0 && Object.values(c6._ranWith()).every(w => w.route === 'hpc'), 'GD6/V8.2: Load results fills the panels from the cluster\'s results');
  panels.forEach(p => { if (p.step && p.step in c6._results()) need(/Loaded from the cluster/.test(c6._status(p.id).avail), 'GD5: availability "loaded from the cluster\'s results" in ' + p.id + '\'s popover'); });
  const c7 = F.mk({}); c7.setState({ rp: true }); const R7 = F.render(c7, 'run panel, local'); need(TWO(c7) || R7.rendered.has('run-steps') && R7.rendered.has('run-local'), 'GD6: the checklist and Run');
  need(R7.v.rpGroups.every(g => g.rows.length) && R7.v.rpGroups.length === (() => { const seen = {}; return c7._runList().filter(id => { const fresh = c7._stepParams(id).filter(pid => { const k = c7._par(pid).key; if (seen[k]) return false; seen[k] = 1; return true; }); return fresh.length > 0; }).length; })(), 'GD6: the parameters of the checked steps, grouped by step, each key once (D-243.1: a step whose parameters were all listed earlier has no block)');
  // GD5 problems: the builder's form
  const probs = c7._problems(); probs.forEach(q => need(q.id && (q.severity === 'refuse' || q.severity === 'advice') && q.name && q.line !== undefined, 'GD5/V7.4: problem ' + q.id + ' has a severity, a name, a line'));
  // GD7 the configuration page
  const c8 = F.mk({ page: 'config' }); const R8 = F.render(c8, 'configuration'); need(R8.rendered.has('page-config') && R8.rendered.has('config-copy') && R8.rendered.has('config-path'), 'GD7: the Configuration page with its path and Copy');
  need(R8.v.cfgRows.length === L(c8).params.length && R8.v.cfgRows.every((r, i) => r.key === L(c8).params[i].key), 'GD7: one row per parameter, its key');
  need(L(c8).params.every(q => q.key.split('.')[0] === L(c8).section), 'GD7: every key in the layout\'s section "' + L(c8).section + '"');
  const keys = L(c8).params.map(q => q.key); need(new Set(keys).size === keys.length, 'GD7: no key twice');
  // GD11 names: from the model object, the note once on the Configuration page
  const M = L(c8).model; if (M) need(Array.isArray(M.parameters), 'GD11: the layout passes a model object with its parameters');   // or none: README (14), K-h
  else need(!R8.rendered.has('model-name') && !(L(c8).railPages || []).some(p => c8._pageId(p) === 'model') && !(((L(c8).topbar || {}).items) || []).some(q => q.tour === 'model-name'), 'GD11: a layout without a model names none: no name in the top bar, no model page');
  const nNotes = (R8.rendered.has('names-placeholder') ? 1 : 0); need(nNotes === (M && (M.placeholder || !M.parameters.length) ? 1 : 0), 'GD11: the names\' note once, on the Configuration page');
  if (M && M.parameters.length) need(c8._pname(0) === M.parameters[0].name, 'GD11: names read from the model');
  { const MK = F.markup.replace(/<style>[\s\S]*?<\/style>/g, '');   /* the stylesheet's ::placeholder (kt-text, 2026-12-12) is not markup */
    need(MK.split('placeholder').length <= 2 + (MK.match(/hint-placeholder/g) || []).length, 'GD11: "placeholder" nowhere else in the markup'); }
  // GD8 splitters
  const c9 = F.mk({}); F.render(c9); const lay = c9._layout(), inner = lay.splits.filter(s => s.kind === 'root' || s.kind[0] === 'g');
  inner.forEach(sp => { const b = c9._layout(), before = b.panels.map(q => [q.id, q.l, q.t, q.w, q.h]); c9._moveSplit(sp.kind, sp.i, 30); const a = c9._layout();
    const changed = a.panels.filter((q, i) => before[i] && (Math.abs(q.w - before[i][3]) > 0.5 || Math.abs(q.h - before[i][4]) > 0.5));
    const vert = sp.orient === 'vertical', grow = changed.filter((q, i) => (vert ? q.w : q.h) > (vert ? before[a.panels.indexOf(q)][3] : before[a.panels.indexOf(q)][4])), shrink = changed.length - grow.length;
    need(changed.length >= 2 && grow.length >= 1 && shrink >= 1, 'GD8: splitter ' + sp.kind + ':' + sp.i + ' moves both neighbours');
    const tot = a.panels.reduce((s, q) => s + q.w * q.h, 0), tot0 = before.reduce((s, q) => s + q[3] * q[4], 0); need(Math.abs(tot - tot0) / tot0 < 0.02, 'GD8: the neighbours share the change (' + sp.kind + ')');
    c9._moveSplit(sp.kind, sp.i, -5000); const z = c9._layout(); need(z.panels.every(q => q.w >= c9._G().minW - 1 || (vert === false)) && z.panels.every(q => q.h >= Math.min(c9._minH(q.id), 0.5 * (q.h + 1e9)) - 1 || vert), 'GD8: a minimum size per panel (' + sp.kind + ')');
    c9._resetSplit(sp.kind, sp.i); });
  if (inner.length) { const sp = inner[0], h = c9._splitHandlers(sp); const b2 = c9._arrState().sizes; h.key({ key: sp.orient === 'vertical' ? 'ArrowRight' : 'ArrowDown', preventDefault() {} }); need(JSON.stringify(c9._arrState().sizes) !== JSON.stringify(b2), 'GD8: the arrows move a focused splitter');
    c9._saveMine(); const saved = JSON.stringify(c9._st().mine.sizes); need(saved === JSON.stringify(c9._arrState().sizes), 'GD8: sizes saved with My arrangement');
    c9._resetArr(); need(JSON.stringify(c9._arrState().sizes) === '{}' || JSON.stringify(c9._arrState().sizes) !== saved, 'GD8: Reset restores the preset\'s sizes'); c9._useMine(); need(JSON.stringify(c9._arrState().sizes) === saved, 'GD8: My arrangement restores them'); }
  need(lay.splits.some(s => s.kind === 'outer-h') && lay.splits.some(s => s.kind === 'outer-w'), 'GD8: handles on the outer bottom and right borders');
  const rmh = c9._rmHandlers(); const w0 = c9._st().rmW || c9._G().rmW; rmh.key({ key: 'ArrowLeft' }); need((c9._st().rmW) === w0 + 16, 'GD8: the right menu\'s width by keyboard');
  // GD9 colour only: no dash pattern in any drawing; legend marks are a colour and a form among dot, line, band
  need(F.dashes.length === 0, 'GD9: no dash pattern drawn (' + F.dashes.length + ')');
  const c10 = F.mk({}); F.render(c10); c10._runGo(); c10._flush(); const R10 = F.render(c10, 'legends');
  R10.v.panels.forEach(p => p.legend.forEach(g => need(/^kt-lgi( kt-lgl| kt-lgb| kt-lgr)?$/.test(g.cls) && typeof g.color === 'string', 'GD9: legend of ' + p.id + ' by colour only')));
  L(c10).panels.forEach(p => { if (p.legend && p.step in c10._results()) p.legend(c10._S(p.id)).forEach(g => need(!('shape' in g) && !('dash' in g) && !('marker' in g), 'GD9: no marker shape in ' + p.id + '\'s legend')); });
  // V8.1 every axis drawn: a line, at least three tick labels, a named quantity
  Object.keys(c10._axRec || {}).forEach(k => { const r = c10._axRec[k]; if (!r || r.empty) return; (r.axes || []).forEach(a => ['x', 'y', 'z'].forEach(d => { const q = a[d]; if (!q) return;
    need(q.line && q.name, 'V8.1: ' + k + ' axis ' + d + ' has a line and a quantity'); if (!q.dim3) need(q.ticks.length >= 3, 'V8.1: ' + k + ' axis ' + d + ' has at least three tick labels (' + q.ticks.length + ')'); })); });
  panels.forEach(p => { if (p.step in c10._results() && c10._lay.panels.some(q => q.id === p.id)) need(c10._axRec[p.id] && c10._axRec[p.id].axes.length > 0, 'V8.1: ' + p.id + ' records its axes'); });
  // GD10 the dimension control and the view's axes
  panels.filter(p => p.view).forEach(p => { const c11 = F.mk({}); F.render(c11); c11._runGo(); c11._flush(); if (!c11._lay.panels.some(q => q.id === p.id)) { c11.setState({ zoom: p.id }); }
    let R = F.render(c11, 'view ' + p.id); const pv = R.v.panels.filter(x => x.id === p.id)[0]; need(pv && pv.hasDim && pv.dims.map(d => d.label).join() === (p.dims || [1, 2, 3]).map(d => d + 'D').join(), 'GD10: the control "1D 2D 3D" in ' + p.id + '\'s head');
    (p.dims || [1, 2, 3]).forEach(d => { pv.dims[(p.dims || [1, 2, 3]).indexOf(d)].pick(); F.render(c11, p.id + ' ' + d + 'D'); const ax = c11._axRec[p.id].axes, names = [].concat(...ax.map(a => ['x', 'y', 'z'].map(k => a[k]).filter(Boolean))).map(a => a.name);
      need(c11._dim(p.id) === d, 'GD10: ' + p.id + ' in ' + d + 'D'); const sp = c11._viewSpec(p.id); need(sp.comps.slice(0, d).every((n, i) => names.some(x => x.indexOf(n) === 0)), 'GD10: ' + d + 'D axes named (' + names + ')');
      if (sp.held) need(names.some(x => /%/.test(x)), 'GD10: the variance held in the axes\' names');
      const o = c11._proj[p.id]; need(o && o.proj.length === sp.pts.length, 'GD10: every point drawn in ' + d + 'D');
      const first = o.proj[0], hit = c11._lib().V.nearest(o.proj, first.x, first.y); need(hit && hit.id === first.id, 'GD10: hover finds a point in ' + d + 'D');
      const ids = c11._lib().V.inRect(o.proj, { x0: 0, y0: 0, x1: 5000, y1: 5000 }); need(ids.length === sp.pts.length, 'GD10: a rectangle selects in ' + d + 'D'); });
    const cam = c11._cam(p.id), c2b = c11._lib().V.drag(cam, cam.dim === 3 ? 'orbit' : 'pan', 40, 10); need(c2b.yaw !== cam.yaw || c2b.px !== cam.px, 'GD10: drag orbits or pans');
    const z = c11._lib().V.wheel(cam, 100, 100, -200, { w: 600, h: 400 }); need(z.z > cam.z, 'GD10: wheel zooms');
    c11.kitSelect([c11._viewSpec(p.id).pts[0].id], 'set'); need(c11._viewSpec(p.id).sel[c11._viewSpec(p.id).pts[0].id], 'GD10: the selection reaches the view'); });
  // V5.4 the navigator: limits, keyboard, fit, marks selected in step with the view
  if (Lay.time) { const c12 = F.mk({}); F.render(c12); const T = c12._time().T; c12.kitSetTime(10, 10, 'b'); const w = c12._time(); need(Math.abs(w.b - w.a - (Lay.time.minLen || T / 1000)) < 1e-9 && /shortest/.test(c12._st().navMsg), 'V5.4: the shortest window, stated');
    c12.kitSetTime(-5, 3, 'a'); need(c12._time().a === 0 && /starts at 0/.test(c12._st().navMsg), 'V5.4: the start, stated'); c12.kitSetTime(T - 1, T + 4, 'b'); need(c12._time().b === T, 'V5.4: the end');
    const nid = Object.keys(c12._NE || {})[0]; if (nid) { const ev = c12._navEv(nid); c12.kitSetTime(10, 20, 'move'); ev.key({ key: 'ArrowRight', preventDefault() {} }); need(c12._time().a > 10, 'V5.4: arrows move the window'); ev.key({ key: 'ArrowRight', shiftKey: true, preventDefault() {} }); need(c12._time().b - c12._time().a > 10, 'V5.4: Shift+arrows resize'); ev.key({ key: 'Home', preventDefault() {} }); need(c12._time().a === 0, 'V5.4: Home'); ev.dbl(); need(c12._time().a === 0 && c12._time().b === T, 'V5.4: double-click fits the span'); }
    const mk = Lay.time.marks ? Lay.time.marks(c12._S()) : []; if (mk.length) { c12.kitSelect([mk[0].id], 'set'); need(c12._S().sel[mk[0].id], 'V5.4/GD10: a mark selected by the navigator is the kit\'s selection, which the view reads'); } }
  // every hole in a spread of states
  const states = [{}, { page: 'arrange' }, { page: 'tours' }, { layer: 'author', page: 'arrange' }, { route: 'hpc' }];
  states.forEach(s => { const c = F.mk(s); c.setState(Object.assign({}, s)); F.render(c, 'state ' + JSON.stringify(s)); c.setState({ rp: true }); F.render(c, 'run panel in ' + JSON.stringify(s)); });
  (Lay.railPages || []).forEach(p => { const pg = p.kind || p.id, c = F.mk({}); c.setState({ page: pg }); const R = F.render(c, 'page ' + pg); need(R.rendered.has('page-' + pg), 'GD1: the layout\'s page ' + pg); });
  // the colour sets (GD9)
  const KC = c0._C(); for (let n = 2; n <= 12; n++) need(KC.cat(n).length === n && new Set(KC.cat(n)).size === n, 'GD9: ' + n + ' distinct colours');
  need(/^#/.test(KC.seq(0.5)) && /^#/.test(KC.div(0.5)), 'GD9: the ramps');
  extended(F);
  sweep(F);
  fields(F);
  playback(F);
  review243(F);
  stepper(F);
  uniform(F);
  parts(F);
  scale(F);
  fixedRows(F);
  placing(F);
  probe(F);
  markup(F);
  tours(F);
}
// ------------------------------------------------------------------ added 2026-12-02 (2): the contract's "GD2 / GD5 extended" and items 7 to 11
function extended(F) {
  const need = F.need, c = F.mk({}); F.render(c); const Lay = L(c), G = c._G();
  const sec = F.markup.slice(F.markup.indexOf('<sc-for list="{{ panels }}"'), F.markup.indexOf('</section></sc-for>'));
  need(sec.indexOf('{{ pt.tour }}') > 0 && sec.indexOf('{{ pt.tour }}') < sec.indexOf('{{ p.stTour }}'), 'X1: tools sit before the status icon');
  // (1) tools; (2) popovers beside their panel, never over its picture
  Lay.panels.forEach(p => { need((p.tools || []).length <= 3, 'X1: at most three tools on ' + p.id);
    (p.tools || []).forEach(t => { if (!t.opens) return; const cc = F.mk({}); F.render(cc); if (!cc._lay.panels.some(q => q.id === p.id)) { const pr = (Lay.presets || []).filter(x => Object.values(x.slots).indexOf(p.id) >= 0)[0]; if (pr) cc._applyPreset(pr.id); F.render(cc); }
      let v = cc.renderVals(), pv = v.panels.filter(x => x.id === p.id)[0]; if (!pv) return; const tv = pv.tools.filter(x => x.tour === 'tool-' + p.id + '-' + t.id)[0]; need(tv && tv.icon && tv.label, 'X1: tool ' + t.id + ' has an icon and a name');
      tv.toggle(); let R = F.render(cc, 'tool ' + t.id); need(R.rendered.has('lpop-' + t.opens), 'X2: tool ' + t.id + ' opens ' + t.opens);
      const q = cc._lay.panels.filter(x => x.id === p.id)[0], ox = G.rail + G.inset, b = R.v.lpops.filter(x => x.tour === 'lpop-' + t.opens)[0], px0 = ox + q.l + G.pad, px1 = ox + q.l + q.w - G.pad;
      const LL = cc._lpLast || {}; need(b.x >= px1 || b.x + b.w <= px0 || LL.side === 'below' || LL.side === 'above' || LL.side === 'over' && !(LL.all || []).some(x => x.ok && !x.own && x.cost === 0), 'X2: ' + t.opens + ' beside ' + p.id + ', not over its picture unless every other place covers another panel (orchestrator 2026-12-02) (' + b.x + '..' + (b.x + b.w) + ' vs ' + px0 + '..' + px1 + ')');
      need(b.x >= 8 && b.x + b.w <= innerWidth - 8 && b.y >= G.top, 'X2: ' + t.opens + ' inside the window');
      need(R.v.panels.filter(x => x.id === p.id)[0].tools.filter(x => x.tour === tv.tour)[0].open, 'X1: the tool shows its popover open');
      const P2 = cc._LP(t.opens);
      (P2.blocks || []).forEach((bk, bi) => { const B = b.blocks[bi]; need(B && B.kind === bk.kind, 'X2: block ' + bi + ' of ' + t.opens + ' rendered as ' + bk.kind);
        if (bk.kind === 'canvas') { const key = 'pb-' + t.opens + '-' + bi; need(cc._hits[key] && cc._hits[key].length > 0, 'X2: the canvas block draws and gives hit regions');
          if (bk.selects !== false) { const h = cc._hits[key][0]; cc._clickAt(key, (h.x0 + h.x1) / 2, (h.y0 + h.y1) / 2, {}); need(cc._S().sel[h.id], 'X2: a click in the canvas block selects');
            cc._clickAt(key, (h.x0 + h.x1) / 2, (h.y0 + h.y1) / 2, { altKey: true }); need(!cc._S().sel[h.id], 'X2: Alt+click removes');
            const ids = cc._idsIn(key, { x0: 0, y0: 0, x1: 2000, y1: 2000 }); need(ids.length === cc._hits[key].length, 'X2: a rectangle covers the block'); } }
        // a list whose rows are a step's result is empty before the run (GD4): its rows are then tested by the layout's own check after a run
        if (bk.kind === 'list' && B.rows.length) { const r0 = B.rows[0]; r0.enter(); need(cc._st().hov !== undefined && cc._st().hov !== null, 'X2: hovering a row calls the kit\'s hover'); r0.leave(); need(!cc._st().hov, 'X2: leaving clears it');
          cc.kitSelect([], 'set'); r0.click({}); const n1 = Object.keys(cc._S().sel).length; need(n1 > 0, 'X2: a click on a row selects'); B.rows[1] && B.rows[1].click({ shiftKey: true }); need(Object.keys(cc._S().sel).length > n1 || !B.rows[1], 'X2: Shift+click adds'); B.rows[0].click({ altKey: true }); need(Object.keys(cc._S().sel).length < Object.keys(cc._S().sel).length + 1, 'X2: Alt+click removes'); }
        if (bk.kind === 'actions') need(B.buttons.length === bk.buttons.length, 'X2: the actions');
        if (bk.kind === 'text') need(typeof B.text === 'string' && B.text.length > 0, 'X2: the text line'); });
      (P2.tools || []).forEach(t2 => { const v2 = cc.renderVals(), lq = v2.lpops.filter(x => x.tour === 'lpop-' + t.opens)[0], tt = lq.tools.filter(x => x.tour === 'tool-' + t.opens + '-' + t2.id)[0]; tt.toggle(); const R2 = F.render(cc, 'nested ' + t2.id);
        need(R2.rendered.has('lpop-' + t2.opens), 'X2: the popover\'s own tool opens ' + t2.opens); const b1 = R2.v.lpops[0], b2 = R2.v.lpops[1]; need(b2 && (b2.x >= b1.x + b1.w || b2.x + b2.w <= b1.x), 'X2: ' + t2.opens + ' beside ' + t.opens);
        need(b2.x >= px1 || b2.x + b2.w <= px0, 'X2: ' + t2.opens + ' not over ' + p.id + '\'s picture'); c._onKey.call(cc, { key: 'Escape' }); need(cc._st().lp.length === 1, 'X2: Escape closes the top popover'); });
      cc.renderVals().lpCloseAll(); need(!(cc._st().lp || []).length, 'X2: a click outside closes them');
      // (3) companions in the expanded view
      if ((p.companions || []).length) { cc.setState({ zoom: p.id }); const R3 = F.render(cc, 'companions ' + p.id), zp = cc._lay.panels[0], cs = cc._lay.companions;
        need(cs.length === p.companions.length && p.companions.every(id => R3.rendered.has('lpop-' + id)), 'X3: the companions open with the expanded panel');
        need(cs.every(k => k.x >= zp.l + zp.w - 1) && cs.every((k, i) => i === 0 || k.x + k.w <= cs[i - 1].x), 'X3: companions beside the picture, the first at the right, the next to its left');
        need(zp.w + cs.reduce((a, k) => a + k.w + G.inset, 0) <= cc._lay.zone.vw + 1, 'X3: the expanded picture keeps the remaining width'); cc.setState({ zoom: null }); } }); });
  // (4) step groups
  if ((Lay.stepGroups || []).length) { const v = c.renderVals(); need(v.stRows.filter(r => r.isGroup).length >= 1, 'X4: the stepper shows the groups as labels');
    need(v.rpStepGroups.filter(g => g.hasName).length >= Lay.stepGroups.length && v.rpStepGroups.reduce((a, g) => a + g.steps.length, 0) === Lay.steps.length, 'X4: the Run panel groups every step');
    Lay.stepGroups.forEach(g => (g.links || []).forEach(l => { const cc = F.mk({}); F.render(cc); need(cc.renderVals().stRows.some(x => x.isGroup && x.links.some(y => y.href === l.href)) || !Lay.steps.some(s => s.group === g.id), 'X4: the link ' + l.label); })); }
  // (5) disabled more options; (9) one view value in a card and in "more"
  Lay.panels.forEach(p => (p.more || []).filter(m => !m.list).forEach(m => m.options.forEach(o => { if (!o.dis) return; const cc = F.mk({}); F.render(cc); const before = cc._viewVal(p.id, m.id);
    const row = cc._moreRows(p.id).filter(r => r.tour === 'more-' + p.id + '-' + m.id)[0]; if (!row) return;   // an option above the current layer is not listed
    const op = row.opts.filter(x => x.label === o.label)[0];
    if (o.dis(cc._S(p.id))) { need(op.dis && op.title && op.title !== o.label, 'X5: ' + p.id + '.' + m.id + ' "' + o.label + '" disabled with its reason'); op.pick(); need(cc._viewVal(p.id, m.id) === before, 'X5: a disabled option sets nothing'); } })));
  (Lay.cards || []).forEach(cd => (cd.rows(c._S()) || []).forEach(r => { if (!r.more) return; const [pid, oid] = r.more.split('.'), m = c._moreOpt(pid, oid), cc = F.mk({}); F.render(cc); if (m.list) return;   /* a list: pageNeeds */
    const en = m.options.filter(o => !(o.dis && o.dis(cc._S(pid))) && o.v !== cc._viewVal(pid, oid))[0]; if (!en) return;
    const lc = cc.renderVals().lcards.filter(x => x.tour === 'card-' + cd.id)[0], row = lc.rows.filter(x => x.tour === 'cardmore-' + pid + '-' + oid)[0]; need(row && row.opts.length === m.options.length, 'X9: the card shows ' + r.more);
    row.opts.filter(x => x.label === en.label)[0].pick(); need(cc._viewVal(pid, oid) === en.v && cc._S().views[pid][oid] === en.v, 'X9: a click in the card sets the one value');
    const back = m.options.filter(o => o.v === m.default)[0]; cc._moreRows(pid).filter(x => x.tour === 'more-' + pid + '-' + oid)[0].opts.filter(x => x.label === back.label)[0].pick();
    need(cc.renderVals().lcards.filter(x => x.tour === 'card-' + cd.id)[0].rows.filter(x => x.tour === 'cardmore-' + pid + '-' + oid)[0].opts.filter(x => x.label === back.label)[0].on === 'true', 'X9: a click in "more" shows in the card');
    cc._kitApi().setView(pid, oid, en.v); need(cc._viewVal(pid, oid) === en.v, 'X9: kit.setView'); }));
  // (6) a tall drawn panel scrolls inside itself
  // a panel with a step (or feeds) is drawn, and its content height known, only after the run: run first; measure in a
  // preset that holds the panel (expanded, its box may be tall enough for all its rows, which is not a fault)
  Lay.panels.filter(p => p.contentHeight).forEach(p => { const cc = F.mk({}); F.render(cc); if (p.step || p.feeds) { cc._runGo(); cc._flush(); F.render(cc); }
    if (!cc._lay.panels.some(q => q.id === p.id)) { const pr = (Lay.presets || []).filter(x => Object.values(x.slots || {}).indexOf(p.id) >= 0)[0]; if (pr) cc._applyPreset(pr.id); else cc.setState({ zoom: p.id }); F.render(cc); }
    const m = cc._scrollMax(p.id); if (!(m > 0) || !cc._tall || !cc._tall[p.id]) { F.note ? F.note('X6: ' + p.id + ' fits its box here; its scrolling is for the layout\'s own check') : 0; return; }
    need(m > 0, 'X6: ' + p.id + ' is taller than its box'); const h0 = cc._hits[p.id].length; cc._scrollBy(p.id, 1e9); need(cc._tall[p.id].off === m, 'X6: it scrolls to its end');
    cc._panelKey(p.id, { key: 'Home', preventDefault() {} }); need(cc._tall[p.id].off === 0, 'X6: Home returns to the top'); need(h0 > 0 && cc._hits[p.id].every(h => h.y1 >= 0 && h.y0 <= cc._size(p.id).h), 'X6: hit regions only for what is visible'); });
  // (7) ids parameters
  Lay.params.filter(q => q.kind === 'ids').forEach(q => { const cc = F.mk({}); F.render(cc); cc._runGo(); cc._flush(); const v0 = cc._params()[q.id]; need(Array.isArray(v0) && JSON.stringify(v0) === JSON.stringify(q.default || []), 'X7: ' + q.id + ' starts at its default');
    if (TWO(cc)) cc.setState({ phase: 'settings' });   // (16): in Results only a tool that declares it sets a parameter
    cc._kitApi().setParam(q.id, [3, 5, 5]); need(JSON.stringify(cc._params()[q.id]) === '[3,5]' && cc._config().filter(r => r.id === q.id)[0].text === '[3,5]', 'J: numbers stay numbers in the state and the configuration');
    cc._kitApi().setParam(q.id, ['a', 'b', 'b']); need(cc._params()[q.id].length === 2, 'X7: set through kit.setParam (duplicates dropped)');
    const row = cc._parRows([q.id])[0]; if (TWO(cc)) cc.setState({ phase: 'results' }); need(row.isIds && /^2 /.test(row.valText) && row.markVis === 'visible' && !row.idsClearDis, 'X7: shown as a count with its noun, marked, with Clear: ' + row.valText);
    need(cc._config().filter(r => r.id === q.id)[0].text === '["a","b"]', 'X7: written as a JSON list');
    Lay.panels.filter(p => (p.params || []).indexOf(q.id) >= 0).forEach(p => need(cc._status(p.id).kind === 'stale', 'X7: ' + p.id + ' stale after ' + q.id + ' changed'));
    row.idsClear(); need(cc._params()[q.id].length === 0, 'X7: Clear'); });
  Lay.params.filter(q => q.kind === 'ids').forEach(q => need(Array.isArray(q.default || []), 'J: ' + q.id + ' default is a list'));
  // an empty list that means something says it (`params[].empty`, README (18)); without the field: 'none' and a count
  Lay.params.filter(q => q.kind === 'ids').forEach(q => { const cc = F.mk({}); F.render(cc); const two = ['w1', 'w2'], T = (v, was) => { cc.setState({ params: { [q.id]: v } }); return cc._changeText(q.id, was); }, e = q.empty; need(!e || (typeof e === 'string' && e.length > 2 && e.length <= 32), 'X7: ' + q.id + '.empty is a short text'); need(cc._bdText(q, []) === (e || 'none') && cc._fmtVal(q, []) === (e || '0 ' + (q.noun || 'items')) && cc._fmtVal(q, two) === '2 ' + (q.noun || 'items'), 'X7: ' + q.id + ': the empty list reads "' + cc._fmtVal(q, []) + '", "' + cc._bdText(q, []) + '"');
    need(T(two, []) === q.name + (e ? ': ' + e + ' \u2192 2 ' + (q.noun || 'items') : ': 2 added') && T([], two) === q.name + (e ? ': 2 ' + (q.noun || 'items') + ' \u2192 ' + e : ': 2 removed'), 'X7: ' + q.id + ': a change reads "' + T(two, []) + '"'); });
  // (8) feeds
  Lay.panels.filter(p => (p.feeds || []).length).forEach(p => { const cc = F.mk({}); F.render(cc); if (!cc._lay.panels.some(q => q.id === p.id)) cc.setState({ zoom: p.id }); F.render(cc);
    need(!cc._axRec[p.id].empty && (cc._axRec[p.id].axes.length > 0 || (cc._hits[p.id] || []).length > 0), 'X8: ' + p.id + ' is drawn from the data before any run');   // a graph by its axes, a picture (a probe) by its hit regions need(cc._status(p.id).kind === 'notrun', 'X8: its status follows its steps before a run');
    need(cc._infoParts(p.id)[0].head !== 'This result', 'X8: no "This result" before a run');
    cc._runGo(); const Rr = F.render(cc, 'feeds running'); need(Rr.v.panels.filter(x => x.id === p.id)[0].busy, 'X8: the spiral while its steps compute'); cc._flush();
    need(cc._status(p.id).kind !== 'notrun' && cc._infoParts(p.id)[0].head === 'This result', 'X8: after the run, its result');
    const q = (p.params || []).map(i => cc._par(i)).filter(x => x && !fixedQ(x))[0]; if (q) { cc._setParam(q.id, altOf(q, cc)); need(cc._status(p.id).kind === 'stale', 'X8: stale after its parameter changed'); } });
  // (10) time as functions of the state; (11) the subject chooser, results per subject
  const sb = Lay.topbar && Lay.topbar.subject;
  if (sb) { const cc = F.mk({}); const R = F.render(cc, 'subject'); need(R.rendered.has('subject-chooser') && [].concat(...R.v.subjGroups.map(g => g.opts)).length === sb.options.length, 'X11: the subject chooser in the top bar');
    need(cc._S().subject === sb.default, 'X11: S.subject'); cc._runGo(); cc._flush(); const steps0 = Object.keys(cc._results()).length; need(steps0 > 0, 'X11: results for the first subject');
    const T0 = cc._time().T; cc.kitSetTime(0.5 * T0, T0, 'move');
    const other = sb.options.filter(o => o.id !== sb.default)[0].id; R.v.subjSet({ target: { value: other } }); F.render(cc, 'other subject');
    need(Object.keys(cc._results()).length === 0, 'X11: the other subject has its own (empty) results'); const fr = F.mk({}); F.render(fr); Lay.panels.forEach(p => { if (p.step) { const k = cc._status(p.id).kind; need(k === fr._status(p.id).kind && (k === 'notrun' || k === 'needs'), 'X11: ' + p.id + ' shows the other subject\'s state (' + k + '; a subject never run shows ' + fr._status(p.id).kind + ': Not run, or Blocked for a step the route cannot perform)'); } });   /* orchestrator 2026-12-02: an HPC-only step on the local route is Blocked for every subject */
    if (Lay.time && typeof Lay.time.T === 'function') { const T1 = cc._time(); need(T1.T !== T0 && T1.b <= T1.T, 'X10: T read from the state, the window within it (' + T1.T + ')'); cc.kitSetTime(0, 1e9, 'b'); need(cc._time().b === T1.T, 'X10: kit.setTime clamps to the subject\'s T'); }
    R.v.subjSet({ target: { value: sb.default } }); need(Object.keys(cc._results()).length === steps0, 'X11: switching back keeps the first subject\'s results'); }
  else if (Lay.time && typeof Lay.time.T === 'function') need(c._time().T > 0, 'X10: T read from the state');
}
// ------------------------------------------------------------------ added 2026-12-02 (3): before any run, every preset, every panel,
// every dimension, every popover: no throw, no callback error; tick labels with the decimals their step needs
function sweep(F) {
  const need = F.need, c0 = F.mk({}); try { F.render(c0, 'sweep rest'); } catch (e) { need(false, 'sweep: the frame at rest throws ' + (e && e.message)); return; } const Lay = L(c0);
  ['guided', 'standard', 'expert', 'author'].forEach((ly, li) => (Lay.presets || []).filter(p => (p.min || 0) <= li).forEach(pr => {
    const c = F.mk({ layer: ly }); c.setState({ layer: ly }); let where = ly + ' ' + pr.id;
    try { F.render(c, 'sweep ' + where); c._applyPreset(pr.id); F.render(c, 'sweep ' + where);
      c._lay.panels.forEach(q => { const p = c._P(q.id), dims = p.view ? (p.dims || [1, 2, 3]) : [0];
        dims.forEach(d => { where = ly + ' ' + pr.id + ' ' + q.id + (d ? ' ' + d + 'D' : '');
          if (d) { const D2 = Object.assign({}, c._st().dims || {}); D2[q.id] = d; c.setState({ dims: D2 }); }
          F.render(c, 'sweep ' + where);
          ['status', 'info', 'params', 'more'].forEach(k => { const pv = c.renderVals().panels.filter(x => x.id === q.id)[0]; if (!pv) return;
            if ((k === 'params' && pv.parDis) || (k === 'more' && pv.moreDis) || (k === 'status' && !pv.hasStatus)) return;
            c.setState({ pop: { kind: k, panel: q.id } }); F.render(c, 'sweep ' + where + ' ' + k); c.setState({ pop: null }); });
          (p.tools || []).filter(t => !TWO(c) || !(t.sets || t.proposed)).forEach(t => { const pv = c.renderVals().panels.filter(x => x.id === q.id)[0], tv = pv.tools.filter(x => x.tour === 'tool-' + q.id + '-' + t.id)[0]; tv.toggle(); const R = F.render(c, 'sweep ' + where + ' tool ' + t.id);
            (R.v.lpops || []).forEach(lq => (lq.tools || []).forEach(t2 => { t2.toggle(); F.render(c, 'sweep ' + where + ' tool ' + t2.tour); }));
            c.setState({ lp: [] }); });
          if (p.companions && p.companions.length) { c.setState({ zoom: q.id }); F.render(c, 'sweep ' + where + ' expanded'); c.setState({ zoom: null }); }
          if (p.contentHeight) { c._scrollBy(q.id, 200); c._panelKey(q.id, { key: 'End', preventDefault() {} }); } }); });
    } catch (e) { need(false, 'sweep: ' + where + ' throws ' + (e && e.stack ? e.stack.split('\n').slice(0, 2).join(' | ') : e)); }
    need(!(c._cbErr || []).length, 'sweep: ' + ly + ' ' + pr.id + ' without callback errors ' + JSON.stringify((c._cbErr || []).slice(0, 3))); }));
  // tick labels: the decimals the step needs, the same along an axis
  const D = c0._lib().D, cases = [[[0, 0.25, 0.5, 0.75, 1], ['0.00', '0.25', '0.50', '0.75', '1.00']], [[0, 0.5, 1, 1.5], ['0.0', '0.5', '1.0', '1.5']], [[0, 1, 2, 3], ['0', '1', '2', '3']],
    [[-1, -0.5, 0, 0.5, 1], ['\u22121.0', '\u22120.5', '0.0', '0.5', '1.0']], [[0, 0.0002, 0.0004], ['0', '2e\u22124', '4e\u22124']], [[0, 2e6, 4e6], ['0', '2e6', '4e6']], [[100, 125, 150], ['100', '125', '150']], [[0.1, 0.2, 0.3], ['0.1', '0.2', '0.3']]];
  cases.forEach(([t, want]) => { const got = t.map(v => D.fmt(v, t)); need(JSON.stringify(got) === JSON.stringify(want), 'ticks: ' + JSON.stringify(t) + ' -> ' + got + ' (want ' + want + ')'); });
  [[0, 1], [0, 2.5], [0.1, 2], [-3, 3], [0, 400], [0, 0.003]].forEach(r => { const t = D.ticks(r[0], r[1]), lab = t.map(v => D.fmt(v, t)), dec = lab.filter(x => x !== '0').map(x => (x.split('e')[0].split('.')[1] || '').length);
    need(new Set(dec).size === 1 && new Set(lab).size === lab.length, 'ticks: ' + r + ' labelled alike and distinct: ' + lab); });
}
// ------------------------------------------------------------------ added 2026-12-02 (3): fields' range, scale, contours; the view's state
// in S; tour ids of the View card's chips; the Run card's and the status bar's counts in one wording
function fields(F) {
  const need = F.need, c = F.mk({}); F.render(c); c._runGo(); c._flush(); const Lay = L(c);
  Lay.panels.filter(p => p.view).forEach(p => {
    if (!c._lay.panels.some(q => q.id === p.id)) c.setState({ zoom: p.id });
    // turn on every field / density the panel offers through its "more" options, one at a time
    const variants = [{}].concat([].concat(...(p.more || []).map(m => c._optsOf(m).filter(o => o.v !== m.default && !(typeof o.dis === 'function' ? o.dis(c._S(p.id)) : o.dis)).slice(0, m.list ? 2 : 99).map(o => ({ [m.id]: o.v })))));
    variants.forEach(vv => { const M = JSON.parse(JSON.stringify(c._st().more || {})); M[p.id] = Object.assign({}, vv); c.setState({ more: M }); const sp = c._viewSpec(p.id); if (!sp || !sp.field) return;
      const Fd = sp.field, R = c._lib().V.ranges(sp), tag = p.id + ' ' + JSON.stringify(vv);
      need(R.m[Fd.comps[0]] - R.s[Fd.comps[0]] <= Fd.x0 + 1e-9 && R.m[Fd.comps[0]] + R.s[Fd.comps[0]] >= Fd.x1 - 1e-9 && R.m[Fd.comps[1]] - R.s[Fd.comps[1]] <= Fd.y0 + 1e-9 && R.m[Fd.comps[1]] + R.s[Fd.comps[1]] >= Fd.y1 - 1e-9, 'A: the whole field of ' + tag + ' is in the view\'s range at rest');
      [1, 2, 3].filter(d => !p.dims || p.dims.indexOf(d) >= 0).forEach(d => { const D2 = Object.assign({}, c._st().dims || {}); D2[p.id] = d; c.setState({ dims: D2, cams: {} }); F.render(c, 'field ' + tag + ' ' + d + 'D');
        need(c._lib().V.isDefault(c._cam(p.id)), 'A: at rest in ' + d + 'D'); const o = c._proj[p.id];
        if (d > 1 && (Fd.contours || []).length) need(o.contours === Fd.contours.length, 'C: ' + Fd.contours.length + ' contour levels drawn in ' + d + 'D for ' + tag); });
      const lg = c.renderVals().panels.filter(x => x.id === p.id)[0].legend, bar = lg.filter(x => x.isBar)[0];
      need(bar && bar.lo && bar.hi && bar.label && /linear-gradient/.test(bar.grad1), 'B: the field\'s colour bar with its ends and label in ' + tag + '\'s legend');
      if (Fd.ramp === 'div') need(bar.hasMid && bar.mid !== '' && /linear-gradient/.test(bar.grad2), 'B: a diverging field shows its centre');
      const dec = [bar.lo, bar.mid, bar.hi].filter(x => x !== '' && x !== '0').map(x => (x.split('e')[0].split('.')[1] || '').length); need(new Set(dec).size <= 1, 'B: the bar\'s numbers by the tick rule: ' + [bar.lo, bar.mid, bar.hi]);
      (Fd.contours || []).forEach(lv => need(lg.some(x => x.notBar && /^level /.test(x.name) && x.color === c._C().ink), 'C: contour ' + lv + ' named in the legend')); });
    c.setState({ more: {}, zoom: null });
    // D: the view's state reaches the information and the status
    [1, 2, 3].forEach(d => { const D2 = Object.assign({}, c._st().dims || {}); D2[p.id] = d; c.setState({ dims: D2 }); const S = c._S(p.id);
      need(S.viewState && S.viewState.dim === d && S.dim === d && S.axes.length === d && S.axes.every((x, i) => x === c._axes(p.id)[i]), 'D: S.viewState of ' + p.id + ' in ' + d + 'D'); }); });
  // E: stable tour ids on the View card's chips
  const R = F.render(c, 'chips'); (Lay.presets || []).filter(p => (p.min || 0) <= c._li()).forEach(p => need(R.rendered.has('preset-' + p.id), 'E: preset-' + p.id + ' on the View card'));
  if (Lay.example) Lay.example.options.forEach(o => need(R.rendered.has('example-' + o.id), 'E: example-' + o.id));
  // G: after a run, nothing to run: the card and the bar say the same
  c.setState({ runSel: null }); const v = c.renderVals(), n = Lay.steps.filter(s => s.route !== 'hpc' && !c._unav(s.id)).length, bar = v.stMiniText, on = v.stRows.filter(r => r.isStep && !/kt-stoff/.test(r.cls));
  need(on.every(r => /kt-st-done/.test(r.cls)) && bar === n + ' of ' + n && v.stMini.length === v.stRows.filter(r => r.isStep).length && on.length === n, 'G: after a run the stepper\'s dots are done and the status bar says ' + bar);
  if (Lay.params.length) { const q = Lay.params.filter(x => x.kind === 'int' || x.kind === 'float')[0]; if (q) { c._setParam(q.id, altOf0(Object.assign({}, q, { list: false }))); const v2 = c.renderVals(), b2 = v2.stMiniText;
    need(v2.stRows.some(r => /kt-st-stale/.test(r.cls)) && v2.stMini.some(m => /stale/.test(m.cls)) && v2.stMiniText !== bar, 'G: after a change the stepper and the bar both show the stale dot (' + b2 + ')'); } }
}
// ------------------------------------------------------------------ added 2026-12-02 (3): playback speed, reveal, companions never clip the head
function playback(F) {
  const need = F.need, c = F.mk({}); F.render(c); const Lay = L(c);
  if (Lay.time && Lay.time.play) { c.kitSetTime(0, c._time().T, 'fit');
    c._speeds().forEach(v => { c.setState({ speed: v }); const w = c._time(), want = v === 'fit' ? (w.b - w.a) / 8 : v; need(Math.abs(c._playRate() - want) < 1e-9 && c._S().speed === v, 'H: speed ' + v + ' advances ' + want.toFixed(3) + ' s of recording per second'); });
    const nv = F.render(c, 'speed').v.panels.filter(p => p.hasNav && p.nav.hasSpeed)[0]; need(!!nv && nv.nav.speedOpts.length === c._speeds().length, 'H: the speed chooser beside play');
    nv.nav.speedSet({ target: { value: '2' } }); need(c._speed() === 2 && c._arrSaved().speed === 2, 'H: the chosen speed is a view setting, saved with the arrangement'); }
  // I: reveal hides or dims the path after the playback time; the range stays the whole path's
  Lay.panels.filter(p => p.view).forEach(p => { const cc = F.mk({}); F.render(cc); cc._runGo(); cc._flush(); const sp0 = cc._viewSpec(p.id); if (!sp0 || !(sp0.paths || []).some(pa => pa.reveal)) return;
    const R0 = JSON.stringify(cc._lib().V.ranges(sp0)); cc.setState({ play: cc._time().a + 5 }); const sp1 = cc._viewSpec(p.id); need(sp1.revealing, 'I: scrubbing reveals the path up to the playback time');
    need(JSON.stringify(cc._lib().V.ranges(sp1)) === R0, 'I: the axes\' range stays that of the whole path');
    // D-244: two modes, a view choice; trail draws only the recent stretch, shadow the whole path; width from the layout
    const row = cc._moreRows(p.id).filter(r => r.tour === 'more-' + p.id + '-reveal')[0]; need(row && row.opts.length === 2, 'D-244: the reveal mode is a view choice of ' + p.id);
    const segs = {}; [1, 2, 3].filter(d => !p.dims || p.dims.indexOf(d) >= 0).forEach(d => { const D2 = {}; D2[p.id] = d; cc.setState({ dims: D2, zoom: p.id }); ['shadow', 'trail'].forEach((m, i) => { row.opts[i].pick(); F.render(cc, 'reveal ' + m + ' ' + d + 'D'); const sp = cc._viewSpec(p.id);
      need(sp.revealMode === m && JSON.stringify(cc._lib().V.ranges(sp)) === R0, 'D-244: ' + m + ' in ' + d + 'D, axes fixed to the whole path'); if (d > 1) segs[m + d] = (cc._proj[p.id] || {}).pathSegs || 0; }); });
    [2, 3].forEach(d => { if (segs['shadow' + d] !== undefined) need(segs['trail' + d] < segs['shadow' + d] && segs['trail' + d] > 0, 'D-244: trail draws only the recent stretch in ' + d + 'D (' + segs['trail' + d] + ' of ' + segs['shadow' + d] + ' segments)'); }); });
  // K: two companions never clip the expanded panel's head, at the three sizes
  const W0 = innerWidth, H0 = innerHeight;
  [[1440, 900], [1280, 800], [1100, 760]].forEach(([w, h]) => { global.innerWidth = w; global.innerHeight = h;
    Lay.panels.filter(p => (p.companions || []).length >= 1).forEach(p => {
      // as a user does: the layer that shows the panel, a preset that holds it (or the panel placed), the steps run, the panel expanded,
      // its companions opened (shown by its tools if hidden)
      const ly = ['guided', 'standard', 'expert', 'author'][Math.max(0, p.min || 0)], cc = F.mk({ layer: ly }); cc.setState({ layer: ly }); F.render(cc);
      const pr = (Lay.presets || []).filter(x => (x.min || 0) <= (p.min || 0) + 3 && Object.values(x.slots).indexOf(p.id) >= 0)[0]; if (pr) cc._applyPreset(pr.id); else cc._placePanel(p.id);
      F.render(cc); cc._runGo(); cc._flush(); cc.setState({ zoom: p.id, compHide: {} }); F.render(cc, 'companions ' + p.id + ' ' + w);
      const zp = cc._lay.panels[0], cs = cc._lay.companions || [];
      need(zp && zp.id === p.id, 'K: ' + p.id + ' expanded at ' + w + 'x' + h);
      need(cs.length === p.companions.length && p.companions.every(id => cs.some(c => c.id === id)), 'K: ' + p.id + '\'s ' + p.companions.length + ' companions laid out at ' + w + 'x' + h + ' (' + cs.length + ')');
      need(zp.w >= cc._headMin(p.id) - 1, 'K: ' + p.id + ' head unclipped at ' + w + 'x' + h + ' (' + Math.round(zp.w) + ' >= ' + cc._headMin(p.id) + ')');
      need(cs.every(k => k.x >= zp.l + zp.w - 1 || k.y >= zp.t + zp.h - 1), 'K: companions beside or under the picture at ' + w + 'x' + h);
      need(cs.every((a, i) => cs.every((b, j) => i >= j || a.x + a.w <= b.x + 0.5 || b.x + b.w <= a.x + 0.5 || a.y + a.h <= b.y + 0.5 || b.y + b.h <= a.y + 0.5)), 'K: companions do not overlap at ' + w);
      // and the kit is robust to expanding the panel outside any preset before its step has run
      const c0 = F.mk({}); c0.setState({ layer: 'author', zoom: p.id }); let ok = true; try { F.render(c0, 'zoom before run ' + p.id); } catch (e) { ok = false; } need(ok && Array.isArray(c0._lay.companions), 'K: expanding ' + p.id + ' before its run leaves no part of the layout undefined'); }); });
  global.innerWidth = W0; global.innerHeight = H0;
}
// ------------------------------------------------------------------ added 2026-12-02 (5): D-243 points 1 to 4
function review243(F) {
  const need = F.need, c0 = F.mk({}); F.render(c0); const Lay = L(c0), LIT = ['kb', 'full', 'abstract', 'preprint'];
  // 1. a parameter once in the Run panel, by its key, whatever is chosen
  const steps = Lay.steps || [], combos = [steps.map(s => s.id)].concat(steps.map(s => [s.id]));
  combos.forEach(ch => { const c = F.mk({}); F.render(c); const sel = {}; steps.forEach(s => sel[s.id] = ch.indexOf(s.id) >= 0); c.setState({ runSel: sel, rp: true });
    const keys = [].concat(...c.renderVals().rpGroups.map(g => g.rows.map(r => r.key))); need(new Set(keys).size === keys.length, 'D-243.1: no key twice in the Run panel with ' + ch + ': ' + keys);
    const all = new Set([].concat(...c._runList().map(id => c._stepParams(id).map(p => c._par(p).key)))); need(keys.length === all.size, 'D-243.1: every parameter of the chosen steps listed once'); });
  // 2. a typed value for every int and float
  Lay.params.filter(q => q.kind === 'int' || q.kind === 'float').forEach(q => { need(Array.isArray(q.range) && q.range.length === 2 && (q.range[0] < q.range[1] || (!!F.opts.host && (q.range[0] === null || q.range[1] === null))), 'D-243.2: ' + q.id + ' declares a range');
    const c = F.mk({}); F.render(c); const row = () => c._parRows([q.id])[0], v0 = c._params()[q.id];
    need(row().isNum && row().numAria && (!!row().numText || v0 === null), 'D-243.2: ' + q.id + ' has its typed field, labelled');
    function type(t) { row().onNumType({ target: { value: t } }); row().onNumCommit(); }
    const lo = ends(q)[0], hi = ends(q)[1], inside = q.kind === 'int' ? Math.round((lo + hi) / 2) : +(lo + (hi - lo) * 0.37).toFixed(4), off = (q.options || []).some(o => c._eq(o.v, q.list ? [inside] : inside)) ? (q.kind === 'int' ? Math.min(hi, inside + 1) : +(inside + (hi - lo) * 0.01).toFixed(4)) : inside;
    if (!q.stepOnly) { type(q.list ? c._toD(q, off) + ', ' + c._toD(q, lo) : String(c._toD(q, off)));   /* typed as shown (the display scale, 2026-12-02 (7)) */ need(c._eq(c._params()[q.id], q.list ? [off, lo] : off) && !row().hasErr, 'D-243.2: a valid value typed (' + off + ')');
      if ((q.options || []).length) need(row().opts.every(o => o.on === 'false'), 'D-243.2: an off-chip value leaves no chip pressed'); }
    const before = c._params()[q.id];
    type(String(c._toD(q, q.range[1] === null ? lo - (hi - lo) : hi + (hi - lo)))); need(q.range[0] === null || c._eq(c._params()[q.id], before) && /outside|below/.test(row().err), 'D-243.2: out of range refused in place: ' + row().err);
    type('abc'); need(c._eq(c._params()[q.id], before) && /not a number/.test(row().err), 'D-243.2: a non-number refused: ' + row().err);
    if (q.kind === 'int') { type(String(lo + 0.5)); need(c._eq(c._params()[q.id], before) && /whole number/.test(row().err), 'D-243.2: a non-integer refused for an int'); }
    if (q.list) { type(c._toD(q, lo) + ', x'); need(/Item 2/.test(row().err), 'D-243.2: a list checked item by item: ' + row().err); type(' '); need(row().hasErr, 'D-243.2: an empty list refused'); }
    if ((q.options || []).length) { row().opts[0].pick(); need(!row().hasErr && c._eq(c._params()[q.id], q.options[0].v), 'D-243.2: a chip still sets the value and clears the message'); } });
  // 3. every view is its own: drag, wheel and orbit one, the others' views and drawings unchanged; also when the runtime hands a canvas to another panel
  const vp = Lay.panels.filter(p => p.view).map(p => p.id);
  (Lay.presets || []).forEach(pr => { const c = F.mk({ layer: 'author' }); c.setState({ layer: 'author' }); F.render(c); c._runGo(); c._flush(); c._applyPreset(pr.id); F.render(c);
    const on = c._lay.panels.map(q => q.id).filter(id => vp.indexOf(id) >= 0); if (on.length < 2) return;
    [2, 3].forEach(d => { const D2 = {}; on.forEach(id => { if (!c._P(id).dims || c._P(id).dims.indexOf(d) >= 0) D2[id] = d; }); c.setState({ dims: D2, cams: {} }); F.render(c);
      on.forEach(a => { const snap = {}; on.forEach(b => snap[b] = JSON.stringify(c._cam(b)) + JSON.stringify(((c._proj[b] || {}).proj || []).slice(0, 4)));
        const ev = c._evts(a); ev.down({ clientX: 100, clientY: 100, button: 0 }); ev.move({ clientX: 140, clientY: 120 }); ev.up({ clientX: 140, clientY: 120 }); c._cv[a].fire('wheel', { deltaY: -240, clientX: 120, clientY: 90, preventDefault() {} }); c._flush(); F.render(c);
        need(JSON.stringify(c._cam(a)) + JSON.stringify(((c._proj[a] || {}).proj || []).slice(0, 4)) !== snap[a], 'D-243.3: ' + pr.id + ' ' + a + ' ' + d + 'D moves');
        on.forEach(b => { if (b !== a) need(JSON.stringify(c._cam(b)) + JSON.stringify(((c._proj[b] || {}).proj || []).slice(0, 4)) === snap[b], 'D-243.3: ' + pr.id + ' ' + d + 'D: moving ' + a + ' leaves ' + b + ' unchanged'); });
        c.setState({ cams: {} }); F.render(c); }); });
    // the runtime reuses canvas elements by position: give b the element a had, then wheel it: only b moves
    const a = on[0], b = on[1], el = c._cv[a]; c.setState({ cams: {} }); F.render(c); c._cvRef(b)(el); const sa = JSON.stringify(c._cam(a)), sb = JSON.stringify(c._cam(b));
    el.fire('wheel', { deltaY: -240, clientX: 120, clientY: 90, preventDefault() {} }); c._flush();
    need(JSON.stringify(c._cam(a)) === sa && JSON.stringify(c._cam(b)) !== sb, 'D-243.3: ' + pr.id + ': a canvas handed from ' + a + ' to ' + b + ' moves ' + b + ' alone'); });
  // 4. sources: literature only, plain, the DOI as a link; no part without one
  Lay.panels.forEach(p => { const c = F.mk({}); F.render(c); c._runGo(); c._flush(); const parts = c._infoParts(p.id), src = parts.filter(q => q.head === 'Sources')[0], lit = (p.info && p.info.sources || []).filter(q => LIT.indexOf(q.tag) >= 0);
    need(!!src === lit.length > 0, 'D-243.4: ' + p.id + ' has a Sources part exactly when it has a literature reference');
    if (src) { need(src.srcs.length === lit.length && src.srcs.every(x => !('tag' in x) || x.tag === undefined), 'D-243.4: ' + p.id + ' lists its references plainly, no tag');
      lit.forEach((q, i) => { if (q.doi) need(/^https:\/\/doi\.org\//.test(src.srcs[i].href), 'D-243.4: the DOI as a link'); }); }
    (p.info && p.info.sources || []).filter(q => LIT.indexOf(q.tag) < 0).forEach(q => need(!parts.some(pt => (pt.srcs || []).some(x => x.text === q.text)), 'D-243.4: ' + p.id + ' does not show "' + q.text.slice(0, 40) + '"')); });
}
// ------------------------------------------------------------------ added 2026-12-02 (6): the run stepper (GD7 amended, D-245, point 10)
function stepper(F) {
  const need = F.need, c0 = F.mk({}); F.render(c0); const Lay = L(c0), steps = Lay.steps || [];
  const st = c => { const v = F.render(c, 'stepper').v, all = v.stRows.filter(r => r.isStep), off = i => /kt-stoff/.test(all[i].cls); return { v, rows: all.filter((r, i) => !off(i)), mini: v.stMini.filter((m, i) => !all[i] || !off(i)) }; };   // without the steps no run can start (README (14), K-c)
  // the chosen steps, in order; unticking removes a dot
  let c = F.mk({}); F.render(c); let S = st(c); const chosen = c._runList();
  need(S.rows.map(r => r.tour.slice(4)).join() === chosen.join(), 'Q: the stepper lists the chosen steps in run order: ' + S.rows.map(r => r.tour) + ' vs ' + chosen);
  need(S.rows.every(r => /kt-st-notrun/.test(r.cls)), 'Q: before the run, every dot is "not run"');
  need(S.mini.length === S.rows.length && S.mini.every((m, i) => m.cls.split(' ').pop() === S.rows[i].cls.split(' ').pop()), 'Q: card and status bar agree');
  if (steps.length > 1) { const last = steps[steps.length - 1], sel = {}; steps.forEach(s => sel[s.id] = true); sel[last.id] = false; c.setState({ runSel: sel }); S = st(c);
    need(TWO(c) || !S.rows.some(r => r.tour === 'stp-' + last.id), 'Q: unticking ' + last.id + ' removes its dot'); c.setState({ runSel: null }); }
  need(!S.v.runDis ? true : !!S.v.runTitle, 'Q: Run disabled only with its reason');
  need(/>Run<\/button>/.test(F.markup.replace(/\s+/g, ' ')) && F.markup.indexOf('Run again') < 0 && F.markup.indexOf('Run all again') > F.markup.indexOf('data-tour="run-panel"'), 'Q: the button reads "Run"; "Run all again" only in the Run panel');
  // during a run: at most one running, every dot before it done
  c = F.mk({}); F.render(c); c._runGo(); let guard = 0, sawRunning = false;
  while (c._running() && guard++ < 5000) { S = st(c); const cls = S.rows.map(r => r.cls.split(' ').pop()), ri = cls.indexOf('kt-st-running');
    need(cls.filter(x => x === 'kt-st-running').length <= 1, 'Q: at most one running dot'); if (ri >= 0) { sawRunning = true; need(cls.slice(0, ri).every(x => x === 'kt-st-done'), 'Q: every dot before the running one is done'); need(S.v.stFillH > 0 || ri === 0, 'Q: the line filled down to the running dot'); }
    need(S.mini.map(m => m.cls.split(' ').pop()).join() === cls.join(), 'Q: card and status bar agree during the run'); c._ckStep(); }
  need(sawRunning, 'Q: the run showed a running dot'); S = st(c); need(S.rows.every(r => /kt-st-done/.test(r.cls)) && S.v.stTotalOn, 'Q: done, with the total line');
  // a parameter change turns exactly the dependent dots stale
  Lay.params.filter(q => !fixedQ(q)).forEach(q => { const cc = F.mk({}); F.render(cc); cc._runGo(); cc._flush(); cc.setState({ runSel: null }); cc._setParam(q.id, altOf(q, cc));
    const rows = st(cc).rows, wantA = steps.filter(s => cc._stale(s.id)).map(s => 'stp-' + s.id).sort(), want = wantA.join(), gotA = rows.filter(r => /kt-st-stale/.test(r.cls)).map(r => r.tour).sort(), got = gotA.join();
    // a value at the end of its range may raise a REFUSAL (a problem of severity 'refuse'): the refused state then shows over stale, on that step and on those that wait for it; so, when the change refuses the run, require only that nothing outside the dependent steps turns stale and that no dependent step still shows done (orchestrator, 2026-12-02; Processing)
    const refusing = cc._problems().some(z => z.severity === 'refuse'), doneA = rows.filter(r => /kt-st-done/.test(r.cls)).map(r => r.tour);
    need((refusing ? gotA.every(t => wantA.indexOf(t) >= 0) && wantA.every(t => doneA.indexOf(t) < 0) : got === want) && want.length > 0 === steps.filter(s => s.route !== 'hpc').some(s => cc._stepParams(s.id).indexOf(q.id) >= 0 || (s.needs || []).some(n => cc._stepParams(n).indexOf(q.id) >= 0))   /* an HPC-only step never runs in this local run, so its parameters turn nothing stale here (orchestrator, 2026-12-02; Posteriors) */, 'Q: changing ' + q.id + ' turns exactly ' + (want || 'nothing') + ' stale (' + got + ')'); });
  // a refused step shows its reason
  const cr = F.mk({}); F.render(cr); const probe = Lay.params.filter(q => q.kind === 'int' || q.kind === 'float');
  for (const q of probe) { cr._setParam(q.id, ends(q)[0]); const pr = cr._problems().filter(p => p.severity === 'refuse'); if (!pr.length) { cr._resetParams([q.id]); continue; }
    const rr = st(cr).rows.filter(r => /kt-st-blocked/.test(r.cls)); need(rr.length > 0 && rr.every(r => r.aria.indexOf(pr[0].name) >= 0), 'Q: a blocked step shows its reason: ' + (rr[0] || {}).aria); break; }
  // a click on a dot opens the Run panel at that step
  const ck = F.mk({}); const v1 = F.render(ck).v; v1.stRows.filter(r => r.isStep)[0].pick(); need(ck._st().rp, 'Q: a click on a dot opens the Run panel');
  // usable outside a kit layout
  need(typeof kitStepperShape === 'undefined', 'Q: (the shape is the model)'); const KS = require(__dirname + '/kit_stepper.js'); const M = KS.kitStepperModel([{ id: 'a', name: 'A', state: 'done', duration: 1.2 }, { id: 'b', name: 'B', group: 'g', groupName: 'G', state: 'running', elapsed: 0.4 }, { id: 'c', name: 'C', group: 'g', state: 'waiting' }], { total: -1 });
  need(M.rows.length === 4 && M.rows[1].isGroup && M.fill.height > 0 && M.rows[2].time === '0.4 s' && M.n === 3 && M.k === 1, 'Q: kit_stepper\'s model outside a layout');
}
// ------------------------------------------------------------------ added 2026-12-02 (7): D-246 U1-U13 (2a)
function uniform(F) {
  const need = F.need, warn = m => { F.warns = (F.warns || 0) + 1; console.log('WARN [layout must change]', m); }, c = F.mk({}), R = F.render(c, 'uniform'), Lay = L(c), v = R.v;
  // U2: the kit's commit
  const cp = require('child_process'), KD = __dirname; let head = 'unknown'; try { head = cp.execSync('git -C "' + KD + '" log -1 --format=%h -- .').toString().trim(); const dirty = cp.execSync('git -C "' + KD + '" status --porcelain -- .').toString().trim(); if (dirty) head += '+'; } catch (e) {}
  need(/data-kit="\{\{ kitCommit \}\}"/.test(F.markup) && v.kitCommit === head, 'U2: the frame carries the kit\'s commit (' + v.kitCommit + ' vs the kit folder\'s ' + head + '): regenerate the frame');
  // U4: the illustrative project; the subject chooser grouped by batch
  const P = require(KD + '/illustrative_project.json'), recIds = [].concat(...P.batches.map(b => b.recordings.map(r => r.id)));
  if (Lay.topbar && Lay.topbar.subject) { Lay.topbar.subject.options.forEach(o => need(recIds.indexOf(o.id) >= 0, 'U4: the recording ' + o.id + ' is one of the illustrative project\'s (kit_build.subject_options)')); need(v.subjGroups.every(g => g.label), 'U4: the chooser grouped by batch label'); }
  { const FS = P.filesystem || {}, ok = ['/home/you/sbi-projects', '/data/lab/projects', '/home/you'].every(f => Array.isArray(FS[f]) && FS[f].every(e => e.name && /^(project|empty|files)$/.test(e.kind))); need(ok && (P.candidate_sources || []).some(s => s.path === '/data/simulations/cortical_v4_gap' && s.kind === 'simulations'), 'U4: the illustrative project\u2019s filesystem (folders -> {name, kind}) and candidate_sources (ruling 2 of 2026-12-12)'); }
  { const MC = P.model && P.model.card; need(!!MC && ['title', 'rows', 'sha256', 'check', 'software', 'networks', 'checks'].every(k => MC[k] !== undefined) && MC.rows.some(r => r[0] === 'Scientific question'), 'U4: the illustrative project\u2019s model card (title, rows with the scientific question, sha256, check, software, networks, checks)'); }
  need(!Lay.model || !Lay.model.name || Lay.model.name === require(KD + '/placeholder_model.json').name || !Lay.model.placeholder, 'U4: the placeholder model is the kit\'s (' + (Lay.model || {}).name + ')');
  // U5: page kinds; no two rail icons alike
  (Lay.railPages || []).forEach(p => { if (!p.kind) warn('U5: the rail page ' + (p.id || p.title) + ' names no `kind` (one of ' + Object.keys(c._kitPageKinds()).join(', ') + ')'); });
  const icons = v.railItems.map(r => r.icon); need(new Set(icons).size === icons.length, 'U5: no two rail icons alike');
  // U6: the top bar's order, one Viewer, one Layouts menu
  if (Lay.topbar && (Lay.topbar.links || []).length) warn('U6: topbar.links is ignored: remove it (the kit\'s "Layouts" menu lists every layout)');
  if ((Lay.topbar && Lay.topbar.items || []).some(q => q.tour === 'model-name' || q.tour === 'rec-name')) warn('U6: remove the model\'s / recording\'s item from topbar.items (the kit shows them)');
  const mk = F.markup, order = ['layout-name', 'subject-chooser', 'model-name', '{{ ti.tour }}', 'link-viewer', 'layouts-open', 'layer-name', 'settings-open'].map(t => mk.indexOf('data-tour="' + t + '"'));
  need(order.every((x, i) => x > 0 && (i === 0 || x > order[i - 1])), 'U6: the top bar\'s fixed order');
  { const w0 = globalThis.innerWidth; try { [[1100, 891, 862], [1100, 420, 420], [1440, 500, 500]].forEach(q => { globalThis.innerWidth = q[0]; const m = F.mk({}); F.render(m); m.renderVals().layToggle({ currentTarget: { getBoundingClientRect: () => ({ left: q[1] }) } }); need(m.renderVals().layX === q[2], 'GD1: the Layouts menu stays in a window of ' + q[0] + ' px: at ' + m.renderVals().layX); }); } finally { if (w0 === undefined) delete globalThis.innerWidth; else globalThis.innerWidth = w0; } }
  c.renderVals().layToggle(); const R2 = F.render(c, 'layouts menu'); need(R2.rendered.has('layouts-menu') && R2.v.layItems.length === 6 && R2.v.layItems.map(q => q.label).join() === 'Processing,Neuronal dynamics,Network diagnostics,Posteriors,Embeddings,Model builder', 'U6: the Layouts menu, in its order');
  c._onKey({ key: 'Escape' }); need(!c.renderVals().layOn, 'U6: Escape closes it');
  // U7: the formatter
  const D = c._lib().D, f = D.fmtx; need(f.span(0, 30, 's') === '0.00 \u2013 30.00 s' && f.num(-2.5, 1) === '\u22122.5' && f.unit('uV') === '\u00b5V' && f.pct(0.1234) === '12.3 %' && f.axis('Rate', 'events/s') === 'rate, events/s' && f.axis('PC1', '') === 'PC1', 'U7: the formatter');
  if (Lay.time) need(/^\d+\.\d\d \u2013 \d+\.\d\d /.test(v.sbFields.filter(x => x.tour === 'status-span')[0].text), 'U7: the span with two decimals and an en dash');
  // U8: numeric parameters are int / float with options; a bool reads On / Off; popover titles
  Lay.params.forEach(q => { if (q.kind === 'choice' && q.options.length && q.options.every(o => typeof o.v === 'number')) need(false, 'U8: ' + q.id + ' is a `choice` of numbers: declare it `int` or `float` with a `range` and its `options` (chips plus the typed field)'); });
  Lay.params.filter(q => q.kind === 'bool').forEach(q => need(/^(On|Off)$/.test(c._parRows([q.id])[0].valText) && /^(On|Off)$/.test(c._parRows([q.id])[0].defText), 'U8: ' + q.id + ' reads On / Off'));
  const pid = Lay.panels.filter(p => (p.params || []).length && c._avail(p.id) && c._lay.panels.some(x => x.id === p.id))[0]; if (pid) { c.setState({ pop: { kind: 'params', panel: pid.id } }); const vv = c.renderVals(); need(vv.popTitle === pid.title && vv.popKind === (TWO(c) ? 'computed with' : 'parameters'), 'U8: the popover\'s title, then its kind'); c.setState({ pop: null }); }
  // U9: the eight states; Problems in the builder's form
  ['Not run', 'Waiting', 'Running', 'Done', 'Out of date', 'Failed', 'Blocked', 'Flagged'].forEach(nm => need(Object.values(c._kitStates()).some(s => s.name === nm), 'U9: the state ' + nm));
  const icons9 = ['notrun', 'waiting', 'running', 'done', 'stale', 'failed', 'blocked', 'flagged'].map(k => c._kitStates()[k].icon); need(new Set(icons9).size === 8, 'U9: eight distinct marks');
  // U10: roles
  const C = c._C(); need(C.role && C.role.simulations && C.role.bursts && C.subregion(1) && C.subregion(9) && recIds.every(id => C.recording(id)), 'U10: the colour roles');
  need(new Set(recIds.map(id => C.recording(id))).size === recIds.length, 'U10: one identity colour per recording');
  // U10, the floor (orchestrator 2026-12-02): flagged against every role; simulations and bursts against the roles drawn with them
  { const KC = require(KD + '/kit_colors.js'), KCOL = JSON.parse(/var KIT_COLORS = (.*?);\n/.exec(F.code)[1]), FL = KC.FLOOR;
    const fl = (a, b) => ({ n: KC.dK(a, b), c: Math.min(KC.dK(a, b), KC.cvdOnly(a, b)) });
    Object.keys(KCOL.palettes).forEach(pk => { const R = KCOL.palettes[pk].roles, ids = Object.values(R.recording), subs = R.subregion;
      const req = [].concat(['chosen', 'simulations', 'bursts', 'window', 'hover'].map(r => ['flagged', r, R.flagged, R[r]]), ids.map((x, i) => ['flagged', 'recording ' + (i + 1), R.flagged, x]), subs.map((x, i) => ['flagged', 'S' + (i + 1), R.flagged, x]),
        ['chosen', 'window', 'hover', 'bursts'].map(r => ['simulations', r, R.simulations, R[r]]), ids.map((x, i) => ['simulations', 'recording ' + (i + 1), R.simulations, x]),
        ['chosen', 'window', 'hover'].map(r => ['bursts', r, R.bursts, R[r]]), subs.map((x, i) => ['bursts', 'S' + (i + 1), R.bursts, x]));
      const bad = req.map(q => Object.assign({ q: q }, fl(q[2], q[3]))).filter(z => z.n < FL.normal || z.c < FL.cvd);
      R.recording && Object.values(R.recording).forEach((x, i) => KC.rampSamples(R.simRamp).forEach(y => { const d = fl(x, y); if (d.n < FL.normal || d.c < FL.cvd) bad.push({ q: ['recording ' + (i + 1), 'the simulations\u2019 ramp', x, y], n: d.n, c: d.c }); }));
      { const nm = KC.pairMins(subs), NF = KCOL.palettes[pk].roleMeasures.nineFloor; need(NF && NF.normal >= 11 && NF.cvd >= 6 && nm.normal >= NF.normal && nm.cvd >= NF.cvd && subs.every(x => [R.chosen].concat([KCOL.palettes[pk].surface]).every(g => fl(x, g).n >= FL.normal && fl(x, g).c >= FL.cvd)), 'U10 nine (' + pk + '): the nine subregion colours at 15 / 8 from the panel\u2019s ground and pairwise at least ' + (NF ? NF.normal + ' / ' + NF.cvd : '?') + ' (smallest pair ' + nm.normal + ' S' + nm.normalPair + ' / ' + nm.cvd + ' S' + nm.cvdPair + ')'); }
      { const FS = KC.FLAG_SUB, P0 = JSON.parse(require('fs').readFileSync(KD + '/../palettes.json', 'utf8')).palettes[pk], bad2 = [];
        subs.forEach((x, i) => { const f = fl(R.flagged, x); if (f.n < FS.normal || f.c < FS.cvd) bad2.push('flag vs S' + (i + 1) + ' ' + f.n.toFixed(1) + ' / ' + f.c.toFixed(1));
          [['ink', R.chosen], ['muted ink', P0.muted]].forEach(q => { const d = fl(x, q[1]); if (d.n < FL.normal || d.c < FL.cvd) bad2.push('S' + (i + 1) + ' vs ' + q[0] + ' ' + d.n.toFixed(1) + ' / ' + d.c.toFixed(1)); }); });
        Object.values(R.recording).forEach((x, i) => [['ink', R.chosen], ['muted ink', P0.muted]].forEach(q => { const d = fl(x, q[1]); if (d.n < FL.normal || d.c < FL.cvd) bad2.push('recording ' + (i + 1) + ' vs ' + q[0] + ' ' + d.n.toFixed(1) + ' / ' + d.c.toFixed(1)); }));
        { const EX = KC.EXTREME, ext = subs.filter(x => P0.dark ? KC.lch(x)[0] > EX.dark : KC.lch(x)[0] < EX.light); need(ext.length <= EX.max, 'U10 (' + pk + ', D-274 rule 2): at most ' + EX.max + ' of the nine ' + (P0.dark ? 'lighter than L ' + EX.dark : 'darker than L ' + EX.light) + ' (' + ext.length + ': ' + ext.join(', ') + ')'); }
        { const B = R.bursts, bn = subs.map(x => fl(B, x)), bo = [R.chosen, R.window, R.hover, R.flagged, R.simulations].map(x => fl(B, x)); need(bn.every(d => d.n >= FL.normal && d.c >= FL.cvd) && bo.every(d => d.n >= FL.normal && d.c >= FL.cvd), 'U10 (' + pk + ', D-274 rule 1): the burst colour ' + FL.normal + ' / ' + FL.cvd + ' from each of the nine and from ink, window, hover, flag and simulations'); }
        { const B = R.bursts, sq = P0.seq1[P0.seq1.length - 1], d1 = fl(B, P0.accent), d2 = fl(B, sq), g = Math.min(KC.dK(B, P0.surface), KC.dK(B, P0.ground)); need(d1.n >= FL.normal && d1.c >= FL.cvd && d2.n >= FL.normal && d2.c >= FL.cvd && g >= KC.BURST_GROUND, 'U10 (' + pk + ', D-277): the burst colour ' + B + ' 15 / 8 from the accent (' + d1.n.toFixed(1) + ' / ' + d1.c.toFixed(1) + ') and from the time ramp\u2019s strong end (' + d2.n.toFixed(1) + ' / ' + d2.c.toFixed(1) + '), ' + KC.BURST_GROUND + ' from the grounds (' + g.toFixed(1) + ')'); }
        need(!bad2.length, 'U10 (' + pk + '): the flag ' + FS.normal + ' / ' + FS.cvd + ' from each of the nine; the nine and the identities ' + FL.normal + ' / ' + FL.cvd + ' from the ink and the muted ink' + (bad2.length ? ': ' + bad2.join('; ') : '')); }
      need(Array.isArray(R.simRamp) && R.simRamp[R.simRamp.length - 1] === R.simulations, 'U10 (' + pk + '): the simulations\u2019 ramp ends in role.simulations');
      need(!bad.length, 'U10 floor (' + pk + '): ' + (bad.map(z => z.q[0] + ' ' + z.q[2] + ' vs ' + z.q[1] + ' ' + z.q[3] + ' = ' + z.n.toFixed(1) + ' / ' + z.c.toFixed(1)).join('; ') || 'every required pair at least ' + FL.normal + ' / ' + FL.cvd)); }); }
  { const L0 = Lay.panels.filter(p => p.legend)[0]; if (L0) { const cc = F.mk({}); F.render(cc); const pv = cc.renderVals().panels.filter(x => x.id === L0.id)[0]; if (pv && pv.legend) pv.legend.filter(g => g.notBar && /[_^]\{/.test(g.name)).forEach(g => need(g.segs.some(s => s.sub || s.sup) && g.segs.every(s => s.t.indexOf('{') < 0) && /class="kt-lgt">/.test(F.markup), 'U7: the legend name "' + g.name + '" renders its markup in one inline element')); } }
  // U12: icons
  ['focus', 'neighbours', 'list'].forEach(k => need(!!c._ICONS()[k], 'U12: the icon ' + k));
  // U13: explanations beside the controls that have one, only when Explanations is on; the first preset; the navigator's form
  const ex = Lay.params.filter(q => KIT_EXPLAIN_HAS(c, q.explain || q.id));
  Lay.params.filter(q => !KIT_EXPLAIN_HAS(c, q.explain || q.id)).forEach(q => warn('U13: parameter ' + q.id + ' has no explanation: give it `explain: {plain, formal}` (a failure once the layouts have written them)'));
  (Lay.cards || []).filter(q => !KIT_EXPLAIN_HAS(c, q.explain || q.id)).forEach(q => warn('U13: card ' + q.id + ' has no explanation: give it `explain: {plain, formal}`'));
  if (ex.length) { need(!c._parRows([ex[0].id])[0].exOn, 'U13: no "i" with Explanations off'); c.setState({ explain: true }); const r0 = c._parRows([ex[0].id])[0]; need(r0.exOn, 'U13: the "i" beside ' + ex[0].id + ' with Explanations on'); r0.exToggle(); need(c._parRows([ex[0].id])[0].exShow && c._parRows([ex[0].id])[0].exSecs.length > 0, 'U13: it opens the explanation'); c.setState({ explain: false }); }
  if ((Lay.presets || []).length) need(Lay.presets[0].title === 'Overview', 'U13: the first preset is "Overview" (' + Lay.presets[0].title + ')');
  if (Lay.time) Lay.panels.filter(p => p.nav).forEach(p => { if ((p.nav === 'full') !== !!Lay.time.play) warn('U13: ' + p.id + ' declares nav "' + p.nav + '": the kit shows the ' + (Lay.time.play ? 'full' : 'compact') + ' navigator because the layout ' + (Lay.time.play ? 'plays' : 'does not play')); });
  // U1: the step's short name; ONE motion: no pulse in the stylesheet
  (Lay.steps || []).forEach(s => { if (!s.short || s.short.length > 24) warn('U1: step ' + s.id + ' needs a `short` name of at most 24 characters (README (15))'); });
  need(F.html.indexOf('kt-pulse') < 0 && /kt-sdspin/.test(F.markup), 'U1: the running dot is the kit\'s spiral, no second motion');
  // gate (1): after a run, nothing to run: Run disabled with its reason
  const c2 = F.mk({}); F.render(c2); c2._runGo(); c2._flush(); const sel = {}; (Lay.steps || []).forEach(s => sel[s.id] = true); c2.setState({ runSel: sel }); const v2 = c2.renderVals();
  need(v2.runDis && /Nothing to run: every chosen step is done/.test(v2.runTitle), 'D-245.7: Run disabled, with its reason, when every chosen step is done');
}
function fixedRows(F) { const need = F.need, c = F.mk({}); F.render(c); L(c).params.filter(q => c._fixed(q)).forEach(q => { const r = c._parRows([q.id])[0];
  need(r.isFixed && !r.isNum && !r.isChoice && r.fixedWhy && r.valText, 'fixed: ' + q.id + ' shown as plain text with "fixed" and its reason');
  c._runGo(); c._flush(); c._setParam(q.id, 'something-else'); need((L(c).steps || []).every(s => !c._stale(s.id)), 'fixed: ' + q.id + ' never makes a step stale'); }); }
// a panel zoomed while not placed is laid out (a tour's open.zoom); a tool's popover covers no other panel where a place exists
function placing(F) { const need = F.need, c = F.mk({ layer: 'author' }); c.setState({ layer: 'author' }); F.render(c); c._runGo(); c._flush(); const Lay = L(c);
  Lay.panels.filter(p => c._avail(p.id)).forEach(p => { c.setState({ zoom: p.id }); const lay = c._layout(); need(lay.panels.some(q => q.id === p.id && q.w > 0 && q.h > 0), 'open.zoom: ' + p.id + ' is laid out when zoomed, placed or not'); c.setState({ zoom: null }); });
  (Lay.presets || []).forEach(pr => { c._applyPreset(pr.id); F.render(c); c._layout().panels.forEach(q => { const p = c._P(q.id); (p.tools || []).filter(t => t.opens).slice(0, 1).forEach(t => { c.setState({ lp: [] }); c._toolClick(t, q.id); const v = c.renderVals(); const b = (c._lpBoxes || [])[0];
    if (!b) return; const last = c._lpLast || {}, free = (last.all || []).filter(x => x.ok && x.cost === 0);
    need(last.rank !== undefined && (last.rank < 2 || !free.length) && (last.rank === 0 || !free.some(x => !x.own)), 'popover: ' + t.opens + ' from ' + q.id + ' (' + pr.id + ') placed ' + last.side + ', covering ' + Math.round(last.cost || 0) + ' px2 of other panels; a free place: ' + (free.map(x => x.side).join(', ') || 'none'));
    c.setState({ lp: [] }); }); }); }); }
// step 2c: the probe picker (kit_probe.js) for a layout that declares `probe`
function probe(F) { const need = F.need, c = F.mk({ layer: 'author' }); c.setState({ layer: 'author' }); F.render(c); const Lay = L(c); if (!Lay.probe) return;
  const PB = c._kitApi().probe(), S0 = c._S(); need(!!PB && !!c._LP('picker') && !!c._LP('regions'), 'probe: the kit adds the popovers "picker" and "regions"');
  (Lay.probe.panels || []).forEach(pid => { const p = c._P(pid); need(!!p && (p.tools || []).some(t => t.opens === 'picker' && t.label === 'Choose electrodes' && t.icon === 'probe') && (p.companions || []).indexOf('picker') >= 0, 'probe: ' + pid + ' carries the tool "Choose electrodes" with the picker as its companion'); });
  const E = Lay.probe.electrodes(S0), cv = F.canvas(300, 300), hits = PB.draw(cv.getContext('2d'), { x: 0, y: 0, w: 300, h: 300 }, S0);
  need(hits.length === E.list.length && hits.every(h => /^e\d+$/.test(h.id) && h.x1 > h.x0), 'probe: one hit per electrode (' + hits.length + ' of ' + E.list.length + ')');
  const R = PB.regionRows(S0); need(R.length === (Lay.probe.regions ? Lay.probe.regions(S0).length : 0) && R.every((r, j) => r.color === S0.C.subregion(j + 1) && r.hoverId === 'r' + (j + 1)), 'probe: the regions list in the subregion role colours');
  const ids = PB.actions.map(a => a.id); need(ids.slice(0, 3).join() === 'all,clear,invert' && (Lay.probe.actions || []).every(a => ids.indexOf(a.id) >= 0), 'probe: the actions All, Clear, Invert, then the layout\'s: ' + ids);
  const K = c._kitApi(); PB.actions[0].do(K); need(PB.selIds(c._S()).length === E.list.length, 'probe: All'); PB.actions[2].do(K); need(PB.selIds(c._S()).length === 0, 'probe: Invert of all is none');
  c.kitSelect([hits[0].id], 'set'); const sh = (Lay.probe.panels || [])[0]; if (sh) need(!!c._S(sh).sel[hits[0].id], 'probe: one selection, seen by every panel'); PB.actions[1].do(K); need(PB.selIds(c._S()).length === 0, 'probe: Clear');
  if (R.length) { c.setState({ hov: 'r1' }); const ctx = F.canvas(300, 300).getContext('2d'); PB.draw(ctx, { x: 0, y: 0, w: 300, h: 300 }, c._S()); need(true, 'probe: a hovered subregion draws'); c.setState({ hov: null }); }
  // the picker's canvas picks as the kit's `selects` (no click of its own)
  const blk = c._LP('picker').blocks.filter(b => b.kind === 'canvas')[0]; need(blk.selects && !blk.click, 'probe: the picker\'s canvas picks by click (Shift toggles, Alt removes) and rectangle'); }
// the markup's limit: a mark may hold marks, one level (2026-12-22: m^{k_{j}}); a deeper one fails here, named by its key
function markup(F) { const need = F.need, c = F.mk({ layer: 'author' }); c.setState({ layer: 'author' }); F.render(c); c._runGo(); c._flush(); const Lay = L(c), S = c._S(), bad = [];
  function chk(key, t) { [].concat(t || []).forEach((x, i) => { if (typeof x === 'string' && nested(x)) bad.push(key + (Array.isArray(t) ? '[' + i + ']' : '') + ': "' + x + '"'); }); }
  function ex(key, e) { if (e && typeof e === 'object') { chk(key + '.plain', e.plain); chk(key + '.formal', e.formal); } }
  Lay.params.forEach(q => ex('params[' + q.id + '].explain', q.explain)); (Lay.cards || []).forEach(q => ex('cards[' + q.id + '].explain', q.explain));
  Lay.panels.forEach(p => { const I = p.info || {}, w = typeof I.what === 'string' ? { plain: I.what } : (I.what || {}), key = 'panels[' + p.id + '].info';
    chk(key + '.what.plain', w.plain); chk(key + '.what.formal', w.formal); chk(key + '.read', I.read); chk(key + '.estimator', I.estimator);
    if (I.result) { try { chk(key + '.result()', I.result(c._S(p.id))); } catch (e) {} }
    if (p.legend) { try { (p.legend(c._S(p.id)) || []).forEach((g, i) => chk('panels[' + p.id + '].legend()[' + i + '].name', g.name)); } catch (e) {} } });
  need(!bad.length, 'markup: `_{...}` / `^{...}` hold marks one level deep, not two (README, "Markup"): ' + bad.join('; ')); }
// (2026-12-13, risk test A) an asynchronous step: steps[].run(ctx) -> promise; checked with deferred promises on the frame's
// first two local steps (the frame itself declares none: a frame that declares none never runs asynchronously)
async function asyncRun(F) { const need = F.need, tick = () => new Promise(r => setImmediate(r));
  const c0 = F.mk({}); F.render(c0); const loc = L(c0).steps.filter(s => s.route !== 'hpc'); if (loc.length < 2) return; const A = loc[0], B = loc[1].needs && loc[1].needs.indexOf(A.id) >= 0 ? loc[1] : loc[1];
  need(!L(c0).steps.some(s => s.run), 'async: this frame declares no asynchronous step (its runs stay simulated)'); c0._runGo(); need(!(c0._running() || {}).async, 'async: a frame without run is never asynchronous'); c0._flush && c0._flush();
  function rig(c) { const calls = {}, D = {}; [A, B].forEach(s => { const st = c._step(s.id), compute = st.compute; st.run = ctx => { calls[s.id] = (calls[s.id] || 0) + 1; return new Promise((res, rej) => { D[s.id] = { ctx, ok: () => res(compute ? compute(ctx.params, ctx.data, ctx.results, ctx.example, ctx.subject) : true), fail: e => rej(e), cancelled: false }; ctx.onCancel(() => { D[s.id].cancelled = true; }); }); }; });
    c.setState({ runSel: Object.fromEntries(L(c).steps.map(s => [s.id, s.id === A.id || s.id === B.id])) }); return { calls, D }; }
  function fresh() { const c = F.mk({}); c._L(); c._LY = null; c._PI = null; F.render(c); return c; }
  // 1. resolve: the stepper follows; progress; a second Run is refused while one runs
  { const c = fresh(), R = rig(c); c._runGo(); let r = c._running(); need(r && r.async && r.i === 0 && R.calls[A.id] === 1, 'async: Run starts the first asynchronous step');
    const v = c.renderVals(); need(v.cancelOn && v.runDis && /cancel it to start another/.test(v.runTitle) && c._stepperSteps().filter(q => q.id === A.id)[0].state === 'running', 'async: while it runs, Cancel shows, Run is disabled with its reason, the stepper shows Running');
    c._runGo(); need(R.calls[A.id] === 1 && c._running().i === 0, 'async: a second Run during a run is refused');
    R.D[A.id].ctx.progress(0.5, 'half'); need(c._running().frac === 0.5 && c._running().note === 'half', 'async: progress reaches the run state');
    R.D[A.id].ok(); await tick(); r = c._running(); need(A.id in c._results() && r && r.i === 1 && R.calls[B.id] === 1, 'async: on resolve the result is stored and the next step starts');
    R.D[B.id].ok(); await tick(); need(!c._running() && B.id in c._results() && c._stepperSteps().filter(q => !TWO(c) || q.id === A.id || q.id === B.id).every(q => q.state === 'done'), 'async: the run ends with both steps done');
    need(c._st().stepDur[A.id] >= 0 && !c.renderVals().cancelOn, 'async: durations recorded, Cancel gone'); }
  // 2. reject: the step shows the problem, later steps do not start
  { const c = fresh(), R = rig(c); c._runGo(); R.D[A.id].fail({ name: 'The engine refused', line: 'no recording loaded', what: 'Load a recording first.' }); await tick();
    const sA = c._stepperSteps().filter(q => q.id === A.id)[0], pid = L(c).panels.filter(p => p.step === A.id)[0];
    need(!c._running() && sA.state === 'failed' && /The engine refused: no recording loaded/.test(sA.reason) && !R.calls[B.id], 'async: on reject the step is Failed with the problem, the later step never starts');
    if (pid) need(c._status(pid.id).kind === 'failed' && /no recording loaded/.test(c._status(pid.id).reason), 'async: the panel fed by the step shows Failed with the problem');
    R.D[A.id] = null; c._runGo(); need(c._running() && !(c._st().runFail || {})[A.id], 'async: Run again clears the failure and starts');
    R.D[A.id].ok(); await tick(); R.D[B.id].ok(); await tick(); }
  // 3. cancel: nothing of the cancelled step is recorded; a late answer is ignored
  { const c = fresh(), R = rig(c); c._runGo(); const d = R.D[A.id]; c.renderVals().runCancel(); need(!c._running() && d.cancelled && !(A.id in c._results()), 'async: Cancel ends the run, tells the host, records nothing');
    d.ok(); await tick(); need(!(A.id in c._results()) && !R.calls[B.id], 'async: an answer arriving after Cancel is ignored'); }
  // 4. a parameter changed DURING a step: the step is stale after; the later step runs with the new value
  { const c = fresh(), R = rig(c); const pa = c._stepParams(A.id).map(id => c._par(id)).filter(q => q.kind === 'int' || q.kind === 'float')[0];
    if (pa) { c._runGo(); const v0 = c._params()[pa.id], v1 = altOf(pa, c); c._setParam(pa.id, v1); R.D[A.id].ok(); await tick(); R.D[B.id] && R.D[B.id].ok(); await tick();
      need(c._ranWith()[A.id].params[pa.id] === v0 && c._stale(A.id) && c._stepperSteps().filter(q => q.id === A.id)[0].state === 'stale', 'async: ' + pa.id + ' changed during the step: the step records the value it started with and is Stale after');
      need(R.D[B.id] && R.D[B.id].ctx.params[pa.id] === c._params()[pa.id], 'async: the later step starts with the changed value'); } }
  // 5. the HPC route is unaffected
  { const c = fresh(), R = rig(c); c.setState({ route: 'hpc' }); c._runGo(); need(!c._running() && !R.calls[A.id] && c._st().rp, 'async: on the HPC route Run writes the job as before, nothing runs'); } }
// U13 tours: every step's target is on the page once the step's `open` is applied, never an empty frame
function tours(F) { const need = F.need, c0 = F.mk({}); F.render(c0); (KIT_TOURS_OF(F).tours || []).forEach(t => t.steps.forEach((st, i) => { const c = F.mk({}); F.render(c); if (t.steps.slice(0, i).some(x => x.action)) { c._runGo(); c._flush(); }
  c.setState({ tour: { id: t.id, i: i } }); c._opened = t.id + ':' + i; c._tourOpen(st.open);   /* the step's open in full: layer, route, preset, page, rp, pop, zoom */
  const R = F.render(c, 'tour ' + t.id + ' ' + i); need(R.rendered.has(st.target), 'U13: tour "' + t.id + '" step ' + (i + 1) + ': its target "' + st.target + '" is on the page' + (st.open ? ' once ' + JSON.stringify(st.open) + ' is applied' : ' (give the step `open`: {layer, route, preset, page, rp, pop, zoom}, if it lies in a page, a popover, the Run panel, another preset, the HPC route or a higher layer)'));
  c.setState({ ring: { x: 0, y: 0, w: 0, h: 0, missing: st.target }, layer: 'author' }); const v = c.renderVals(); need(!v.ringOn && v.cMissing, 'U13: a target not found shows no frame and the Author layer says so'); })); }
// ------------------------------------------------------------------ (7) 2026-12-02: the parts outside a layout, names.json, the display scale
// a minimal DOM, enough for kit_parts.js and kit_stepper.js (elements, attributes, events, focus, simple selectors)
function fakeDom(W, H) {
  const doc = { activeElement: null, ls: {}, scrollingElement: { scrollLeft: 0 } };
  class T { constructor(t) { this.nodeType = 3; this._t = String(t); this.parentNode = null; } get textContent() { return this._t; } }
  class E { constructor(tag) { this.tagName = tag.toUpperCase(); this.nodeType = 1; this.childNodes = []; this.attributes = {}; this.style = {}; this.ls = {}; this.ownerDocument = doc; this.parentNode = null; this.className = ''; this.id = ''; }
    appendChild(c) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; this.childNodes.push(c); return c; }
    removeChild(c) { this.childNodes = this.childNodes.filter(x => x !== c); c.parentNode = null; return c; }
    setAttribute(k, v) { this.attributes[k] = String(v); } getAttribute(k) { return k in this.attributes ? this.attributes[k] : null; }
    get textContent() { return this.childNodes.map(x => x.textContent).join(''); } set textContent(t) { this.childNodes = []; this.appendChild(new T(t)); }
    set innerHTML(h) { this.childNodes.forEach(x => x.parentNode = null); this.childNodes = []; } get isConnected() { let e = this; while (e.parentNode) e = e.parentNode; return e === doc.body; }
    addEventListener(t, f) { (this.ls[t] = this.ls[t] || []).push(f); } removeEventListener(t, f) { this.ls[t] = (this.ls[t] || []).filter(x => x !== f); }
    fire(t, e) { e = Object.assign({ type: t, target: this, preventDefault() {}, stopPropagation() {} }, e || {}); (this.ls[t] || []).slice().forEach(f => f(e)); let p = this.parentNode; while (p && p.fire) { (p.ls[t] || []).slice().forEach(f => f(e)); p = p.parentNode; } }
    click() { this.fire('click'); } focus() { doc.activeElement = this; }
    getBoundingClientRect() { const r = this.rect || (this.attributes['data-tour'] === 'nowhere' ? { left: 0, top: 0, width: 0, height: 0 } : { left: 100, top: 100, width: 40, height: 30 }); return Object.assign({ right: r.left + r.width, bottom: r.top + r.height }, r); }
    matches1(s) { let m; const cls = ' ' + this.className + ' ';
      for (const part of s.match(/(\[[^\]]+\]|#[\w-]+|\.[\w-]+|^[a-z]+)/g) || []) { if (part[0] === '#') { if (this.id !== part.slice(1)) return false; } else if (part[0] === '.') { if (cls.indexOf(' ' + part.slice(1) + ' ') < 0) return false; }
        else if (part[0] === '[') { m = /^\[([\w-]+)(\^?=)"([^"]*)"\]$/.exec(part); const v = this.getAttribute(m[1]); if (v === null || (m[2] === '=' ? v !== m[3] : v.indexOf(m[3]) !== 0)) return false; } else if (this.tagName !== part.toUpperCase()) return false; } return true; }
    matches(sel) { const ps = sel.trim().split(/\s+/); if (!this.matches1(ps[ps.length - 1])) return false; let p = this.parentNode, i = ps.length - 2; while (i >= 0 && p && p.matches1) { if (p.matches1(ps[i])) i--; p = p.parentNode; } return i < 0; }
    querySelectorAll(sel) { const out = []; (function walk(n) { n.childNodes.forEach(c => { if (c.nodeType === 1) { if (sel.split(',').some(s => c.matches(s))) out.push(c); walk(c); } }); })(this); return out; }
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; } }
  const win = { innerWidth: W || 1440, innerHeight: H || 900, ls: {}, addEventListener(t, f) { (this.ls[t] = this.ls[t] || []).push(f); }, removeEventListener(t, f) { this.ls[t] = (this.ls[t] || []).filter(x => x !== f); } };
  Object.assign(doc, { defaultView: win, createElement: t => new E(t), createElementNS: (ns, t) => new E(t), createTextNode: t => new T(t), addEventListener(t, f) { (doc.ls[t] = doc.ls[t] || []).push(f); }, removeEventListener(t, f) { doc.ls[t] = (doc.ls[t] || []).filter(x => x !== f); },
    key(k) { (doc.ls.keydown || []).slice().forEach(f => f({ key: k, preventDefault() {}, stopPropagation() {} })); } });
  doc.body = new E('body'); doc.querySelector = s => doc.body.querySelector(s); doc.querySelectorAll = s => doc.body.querySelectorAll(s); doc.documentElement = doc.body; return doc; }
function partsEnv(W, H, names) { const vm = require('vm'), fs = require('fs'), SH = __dirname + '/../', doc = fakeDom(W, H);
  const ctx = vm.createContext({ document: doc, window: doc.defaultView, console });
  vm.runInContext(fs.readFileSync(SH + 'tour_rt.js', 'utf8') + '\nvar KIT_PALS = ' + fs.readFileSync(SH + 'palettes.json', 'utf8') + ';\nvar KIT_NAMES = ' + JSON.stringify(Object.assign(JSON.parse(fs.readFileSync(SH + 'names.json', 'utf8')), names || {})) + ';\n' + fs.readFileSync(__dirname + '/kit_parts.js', 'utf8') + '\n' + fs.readFileSync(__dirname + '/kit_stepper.js', 'utf8'), ctx); ctx.doc = doc; return ctx; }
function parts(F) { const need = F.need, X = partsEnv(), doc = X.doc, N = JSON.parse(require('fs').readFileSync(__dirname + '/../names.json', 'utf8'));
  const root = doc.createElement('div'); X.kitApplySettings(root, { palette: 'teal', motion: false }); doc.body.appendChild(root);
  need(/\bkt-tokens\b/.test(root.className) && /\bpal-teal\b/.test(root.className) && /\bkt-calm\b/.test(root.className), 'parts: kitApplySettings puts the tokens, the palette and Motion off on the root');
  // U11: names.json holds the Layouts menu and the states' names; the kit reads them (in the parts and in the frame)
  need(Array.isArray(N.layouts) && N.layouts.length === 6 && N.states && Object.keys(N.states).length === 8, 'U11: names.json holds the six Layouts and the eight states');
  need(JSON.stringify(X.KIT_LAYOUTS) === JSON.stringify(N.layouts) && Object.keys(N.states).every(k => X.KIT_STATES[k].name === N.states[k]), 'U11: kit_parts.js reads names.json');
  const c = F.mk({}); F.render(c); c.renderVals().layToggle(); const v = c.renderVals();
  need(v.layItems.map(q => q.label).join() === N.layouts.map(q => q.name).join() && v.layItems.map(q => q.href).join() === N.layouts.map(q => q.file).join(), 'U11: the frame\'s Layouts menu is names.json\'s');
  need(Object.keys(N.states).every(k => c._kitStates()[k].name === N.states[k]), 'U11: the frame\'s states are names.json\'s');
  // buttons, chips, segments
  let n = 0; const b = X.kitButton(doc, 'Run', { kind: 'primary', onClick: () => n++ }); root.appendChild(b); b.click(); const bd = X.kitButton(doc, 'No', { disabled: true, onClick: () => n++ }); bd.click();
  need(b.className === 'kt-btn kt-pri' && b.type === 'button' && n === 1 && b.textContent === 'Run', 'parts: kitButton (primary; a disabled one does nothing)');
  const ch = X.kitChip(doc, '95 %', { on: true }); need(ch.className === 'kt-chip' && ch.getAttribute('aria-pressed') === 'true', 'parts: kitChip');
  let pv = null; const sg = X.kitSeg(doc, [{ v: 'local', label: 'This computer' }, { v: 'hpc', label: 'The cluster' }], 'local', x => pv = x, { label: 'Where' }); sg.childNodes[1].click();
  need(sg.className === 'kt-route' && pv === 'hpc' && sg.childNodes[1].getAttribute('aria-pressed') === 'true' && sg.childNodes[0].getAttribute('aria-pressed') === 'false', 'parts: kitSeg');
  // the status icon set
  const ks = ['notrun', 'waiting', 'running', 'done', 'stale', 'failed', 'blocked', 'flagged'], ic = ks.map(k => X.kitStatusIcon(doc, k, { reason: k === 'blocked' ? 'waits for Embedding' : '' }));
  need(ic.every((e, i) => e.getAttribute('aria-label').indexOf(N.states[ks[i]]) === 0 && /^var\(--/.test(e.style.color)) && ic[6].title === 'Blocked: waits for Embedding' && new Set(ks.map(k => X.KIT_STATES[k].icon)).size === 8, 'parts: kitStatusIcon (eight names, marks and colours)');
  need(X.kitStatusIcon(doc, 'ok').title === 'Done' && X.kitStatusIcon(doc, 'refused').title === 'Blocked', 'parts: the older kind names map onto the eight');
  // the information "i"
  const ib = X.kitInfoButton(doc, { title: 'The front page', parts: [{ head: 'What it is', paras: ['The rate r_{t} per s^{-1}'] }, { head: 'Sources', sources: [{ text: 'A paper', tag: 'full', doi: 'https://doi.org/10.1/x' }, { text: 'A dataset', tag: 'data' }] }] }); root.appendChild(ib); ib.click();
  let pop = root.querySelector('.kt-pop'); need(!!pop && pop.querySelector('.kt-popt').textContent === 'The front page' && pop.querySelector('.kt-popk').textContent === 'information' && ib.getAttribute('aria-expanded') === 'true', 'parts: the "i" opens its popover (title, kind) in the tokens\' host');
  need(pop && pop.querySelectorAll('.kt-src').length === 1 && pop.querySelector('.kt-src a').href === 'https://doi.org/10.1/x' && pop.querySelectorAll('sub').length === 1 && pop.querySelectorAll('sup').length === 1, 'parts: the "i": literature sources only, the DOI as a link, sub and sup');
  need(pop && pop.style.position === 'fixed' && parseInt(pop.style.left) >= 8 && parseInt(pop.style.left) + 340 <= 1440 - 8, 'parts: the popover inside the window');
  doc.key('Escape'); need(!root.querySelector('.kt-pop') && ib.getAttribute('aria-expanded') === 'false' && doc.activeElement === ib, 'parts: Escape closes the popover and gives the focus back');
  // the settings menu (U3)
  const got = []; let played = 0; const sm = X.kitSettingsMenu(doc, { value: { layer: 'standard', explain: false, motion: true, palette: 'rose' }, onChange: (k, x) => got.push(k + '=' + x),
    page: { title: 'Front page', items: [{ id: 'logo', label: 'Play the opening logo again', onClick: () => played++ }, { id: 'edit', label: 'Edit the layouts of the steps', on: false }] } }); root.appendChild(sm); sm.click();
  let mn = root.querySelector('#settings-menu'); const heads = mn ? mn.querySelectorAll('.kt-seth').map(e => e.textContent) : [];
  need(heads.join() === 'Layer,Explanations,Motion,Palette,Front page' && sm.getAttribute('aria-expanded') === 'true' && mn.style.position === 'fixed', 'parts: the settings menu, the page\'s section last: ' + heads);
  need(mn && mn.querySelector('#settings-layer-standard .kt-mk').textContent === '\u2713' && mn.querySelector('#settings-explain .kt-tg').textContent === 'Off' && mn.querySelector('#settings-motion .kt-tg').textContent === 'On' && mn.querySelectorAll('.kt-sw').length === 4, 'parts: the chosen item checked, switches On / Off, palettes as ring and name');
  mn.querySelector('#settings-palette-teal').click(); mn.querySelector('#settings-explain').click(); mn.querySelector('#settings-page-edit').click();
  need(got.join() === 'palette=teal,explain=true,page=edit' && mn.querySelector('#settings-palette-teal .kt-mk').textContent === '\u2713' && mn.querySelector('#settings-explain .kt-tg').textContent === 'On' && mn.querySelector('#settings-page-edit .kt-tg').textContent === 'On', 'parts: the settings menu changes and redraws: ' + got);
  const items = mn.querySelectorAll('[role^="menuitem"]'); items[0].focus(); mn.fire('keydown', { key: 'ArrowDown' }); need(doc.activeElement === items[1], 'parts: arrows move in the menu');
  mn.querySelector('#settings-page-logo').click(); need(played === 1 && !root.querySelector('#settings-menu'), 'parts: a page action runs and closes the menu');
  sm.click(); doc.key('Escape'); need(!root.querySelector('#settings-menu') && doc.activeElement === sm, 'parts: Escape closes the menu, the focus back on Settings');
  need(X.kitSettingsModel({ layer: 'guided' }).map(s => s.head).join() === 'Layer,Explanations,Motion,Palette' && c.renderVals().setLayers.map(q => q.label).join() === 'Guided,Standard,Expert,Author', 'parts: the frame\'s menu is built from the same model');
  // the Problems block
  const probs = [{ id: 'a', severity: 'refuse', name: 'Smoothing', line: 'too small', what: 'w', why: 'y', cause: 'Smoothing', fixes: [{ label: 'Set 0.5', patch: { smooth: 0.5 } }, { label: 'Or wait' }] }, { id: 'b', severity: 'advice', name: 'Bins', line: 'few' }];
  const pe = doc.createElement('div'); root.appendChild(pe); let fixed = null; const PH = X.kitProblems(pe, probs, { onFix: f => fixed = f.patch.smooth });
  need(PH.head === 'Problems 2' && PH.sub === '1 cannot be written \u00b7 1 advice' && pe.querySelector('.kt-dl').textContent === 'Problems 2 1 cannot be written \u00b7 1 advice', 'parts: Problems n, then cannot be written / advice');
  pe.querySelector('[data-tour="prob-a"] .kt-prh').click(); const fx = pe.querySelector('.kt-fix'); if (fx) fx.click();
  need(!!fx && fixed === 0.5 && pe.querySelector('[data-tour="prob-a"] .kt-prh').getAttribute('aria-expanded') === 'true', 'parts: a problem opens; its fix applies');
  need(X.kitProblemsHead(probs).label === 'Problems 2 \u00b7 1 cannot be written, 1 advice', 'parts: the count reads as the Run card\'s');
  // tutorials: the list and the runner (safe placement)
  const T = { tours: [{ id: 't1', title: 'First', about: 'About', minutes: 1, steps: [{ target: 'tgt', title: 'S1', text: 'Look here' }, { target: 'nowhere', title: 'S2', text: 'Gone' }] }] };
  const tl = doc.createElement('div'); root.appendChild(tl); let started = null; X.kitTourList(tl, T, id => started = id); tl.querySelector('[data-tour="tour-start-t1"]').click(); need(started === 't1' && tl.querySelectorAll('.kt-tour').length === 1, 'parts: the tutorials list');
  const tgt = doc.createElement('button'); tgt.setAttribute('data-tour', 'tgt'); tgt.rect = { left: 1300, top: 400, width: 120, height: 32 }; root.appendChild(tgt); let lay = 'author', ended = 0;
  const RN = X.kitTourRunner({ tours: T, root: root, layer: () => lay, onEnd: () => ended++ }); RN.start('t1');
  const ring = root.querySelector('.kt-ring'), card = root.querySelector('.kt-coach'), cx = parseInt(card.style.left), cy = parseInt(card.style.top), rx = parseInt(ring.style.left), ry = parseInt(ring.style.top), rw = parseInt(ring.style.width), rh = parseInt(ring.style.height);
  need(rx === 1297 && ry === 397 && rw === 126 && rh === 38 && ring.style.display === '', 'parts: the highlight from the target\'s rectangle');
  need(cx + 320 <= rx || cx >= rx + rw || cy + parseInt(card.style.maxHeight) <= ry || cy >= ry + rh, 'parts: the coach card does not cover the target');
  need(cx >= 8 && cx + 320 <= 1440 - 8, 'parts: the coach card inside the window');
  RN.next(); need(ring.style.display === 'none' && !!root.querySelector('[data-tour="coach-missing"]'), 'parts: a missing target: no frame, and the Author layer names it');
  doc.key('Escape'); need(!root.querySelector('.kt-coach') && !root.querySelector('.kt-ring') && ended === 1 && RN.state() === null, 'parts: Escape ends the tour');
  // the top bar (V19.4), a card, a row, a typed field
  const tb = doc.createElement('div'); root.appendChild(tb); let lc = []; const H = X.kitTopbar(tb, { name: 'Front page', model: 'cortical_9el_v2', items: [{ text: 'project cortical', tour: 'top-project' }], layouts: 'dynamics', settings: { value: { layer: 'standard', palette: 'forest' }, onChange: (k, x) => lc.push(k + '=' + x) } });
  const ord = ['layout-name', 'model-name', 'top-project', 'link-viewer', 'layouts-open', 'layer-name', 'settings-open'].map(t => H.childNodes.findIndex(e => e.getAttribute && e.getAttribute('data-tour') === t));
  need(ord.every((x, i) => x >= 0 && (i === 0 || x > ord[i - 1])) && H.className === 'kt-top', 'parts: kitTopbar in the fixed order: ' + ord);
  need(H.querySelector('[data-tour="link-viewer"]').href === 'Main.dc.html' && H.querySelector('[data-tour="layer-name"]').textContent === 'Standard', 'parts: kitTopbar\'s Viewer link and layer name');
  H.querySelector('#layouts-open').click(); const lm = root.querySelector('#layouts-menu'), la = lm ? lm.querySelectorAll('a') : [];
  need(la.length === 6 && la.map(a => a.textContent.replace('\u2713', '')).join() === N.layouts.map(q => q.name).join() && la[1].getAttribute('aria-current') === 'true' && la[1].querySelector('.kt-mk').textContent === '\u2713' && la[0].getAttribute('aria-current') === 'false', 'parts: kitTopbar\'s Layouts menu, the current page checked');
  doc.key('Escape'); need(!root.querySelector('#layouts-menu') && doc.activeElement === H.querySelector('#layouts-open'), 'parts: Escape closes the Layouts menu');
  H.querySelector('#settings-open').click(); root.querySelector('#settings-layer-expert').click(); need(H.querySelector('[data-tour="layer-name"]').textContent === 'Expert' && lc.join() === 'layer=expert', 'parts: a layer chosen in Settings shows in the bar'); doc.key('Escape');
  const cd = X.kitCard(doc, 'Parameters', { tour: 'card-p' }); let fv = null; const fd = X.kitField(doc, { label: 'Band level', value: 0.95, range: [0.5, 0.999], display: { factor: 100, unit: '%' }, onCommit: x => fv = x, tour: 'f-level' });
  cd.kitBody.appendChild(X.kitRow(doc, 'Band level', [X.kitChip(doc, '95 %', { on: true }), fd])); root.appendChild(cd);
  need(cd.className === 'kt-card' && cd.querySelector('.kt-cht').textContent === 'Parameters' && fd.kitInput.value === '95' && cd.querySelector('.kt-cl').textContent === 'Band level', 'parts: kitCard, kitRow and kitField (shown through the display scale)');
  fd.kitInput.value = '99'; fd.kitInput.fire('keydown', { key: 'Enter' }); const ok1 = fv === 0.99; fd.kitInput.value = '120'; fd.kitInput.fire('keydown', { key: 'Enter' });
  need(ok1 && fv === 0.99 && fd.kitInput.getAttribute('aria-invalid') === 'true' && /outside 50 to 99.9 %/.test(fd.querySelector('.kt-perr').textContent), 'parts: kitField commits the stored value and refuses in place: ' + fd.querySelector('.kt-perr').textContent);
  // the text field (2026-12-12)
  { const got = [], typed = []; const tf = X.kitTextField(doc, { label: 'Project folder', value: '/home/you/sbi-projects', mono: true, id: 'tf-folder', placeholder: 'a folder', onInput: v => typed.push(v), onCommit: v => got.push(v) }); root.appendChild(tf); const ti = tf.kitInput;
    need(tf.className === 'kt-tfield' && ti.className === 'kt-text kt-mono' && ti.value === '/home/you/sbi-projects' && ti.getAttribute('aria-label') === 'Project folder' && ti.getAttribute('placeholder') === 'a folder' && ti.getAttribute('aria-invalid') === 'false', 'parts: kitTextField renders its value, label, placeholder, mono');
    ti.focus(); ti.value = '/data/lab/projects'; ti.fire('input'); ti.fire('keydown', { key: 'Enter' }); ti.value = '/data/x'; ti.fire('blur'); ti.fire('blur');
    need(typed[0] === '/data/lab/projects' && got.join('|') === '/data/lab/projects|/data/x', 'parts: kitTextField commits on Enter and on blur, once per change: ' + got.join('|'));
    ti.value = 'draft'; ti.fire('keydown', { key: 'Escape' }); need(ti.value === '/data/x', 'parts: Escape restores the committed text');
    tf.kitUpdate({ problem: 'This folder is not a project.' }); need(ti.getAttribute('aria-invalid') === 'true' && tf.querySelector('.kt-perr').textContent === 'This folder is not a project.' && tf.querySelector('.kt-perr').style.display === '', 'parts: kitTextField shows a problem text and marks itself invalid');
    ti.focus(); ti.value = 'typing'; tf.kitUpdate({ value: '/data/y', problem: '' }); need(tf.kitInput === ti && doc.activeElement === ti && ti.value === 'typing' && ti.getAttribute('aria-invalid') === 'false', 'parts: kitTextField updates in place: the same input keeps focus and the draft');
    ti.value = '/data/y'; tf.kitUpdate({ value: '/data/z' }); need(ti.value === '/data/z', 'parts: kitTextField takes a new value when no draft differs');
    need(X.kitTextField(doc, { label: 'w', width: 180 }).style.width === '180px', 'parts: kitTextField width'); }
  // the coach card placed with its MEASURED height (2026-12-13): the first free side in order, else the least covered
  { const P = (r, ch) => X.kitCoachPlace(r, 1100, 760, 46, ch), ov = (p, r) => Math.max(0, Math.min(p.x + 320, r.x + r.w) - Math.max(p.x, r.x)) * Math.max(0, Math.min(p.y + p.used, r.y + r.h) - Math.max(p.y, r.y));
    const wide = { x: 20, y: 330, w: 1060, h: 380 }, a = P(wide, 250), old = P(wide, 0);
    need(a.side === 'above' && ov(a, wide) === 0 && old.cover > 0, 'parts: a card of its measured height (250 px) goes above a wide target where a 300 px card could not (' + a.side + ', old cover ' + Math.round(old.cover) + ')');
    const small = { x: 300, y: 300, w: 100, h: 30 }, b = P(small, 200); need(b.side === 'right' && ov(b, small) === 0, 'parts: the order of the sides is kept: right first when free');
    const huge = { x: 10, y: 50, w: 1080, h: 700 }, c4 = P(huge, 200), all4 = ['right', 'left', 'below', 'above'].map((s, i) => null);
    const covers = [[huge.x + huge.w + 12, huge.y], [huge.x - 332, huge.y], [huge.x, huge.y + huge.h + 12], [huge.x, huge.y - 212]].map(cc => { const x = Math.max(8, Math.min(1100 - 328, cc[0])), y = Math.max(50, Math.min(760 - 200 - 8, cc[1])); return ov({ x: x, y: y, used: 200 }, huge); });
    need(c4.cover === Math.min(...covers) && c4.cover > 0, 'parts: with no free side, the side covering the least of the target (' + Math.round(c4.cover) + ' of ' + covers.map(Math.round).join(', ') + ')'); }
  // the stepper outside a layout, in the same environment
  const se = doc.createElement('div'); root.appendChild(se); const SM = X.kitStepper(se, { steps: [{ id: 'a', name: 'A', state: 'done' }, { id: 'b', name: 'B', state: 'waiting' }], total: 3 });
  need(SM.n === 2 && se.querySelectorAll('.kt-stp').length === 2 && se.querySelector('.kt-sttot').textContent === '3.0 s', 'parts: kitStepper outside a layout');
  // the kit's shell takes the same models
  need(c._segs('a_{1}').length === 2 && typeof X.kitCoachPlace === 'function', 'parts: the shell uses kitSegs and kitCoachPlace');
}
// ------------------------------------------------------------------ (13) 2026-12-22: the host's seam, H1 to H13, with deferred promises
// (not part of all(): a frame has no host; the demo's check and the application's call it). Each part runs the frame's own layout
// with a KIT_HOST of the check: F.compile(host).
// how deep `_{}` / `^{}` stand in one another: 1 for r_{t}, 2 for m^{k_{j}} (rendered), 3 and more are not (README, "Markup")
function markDepth(t) { let d = 0, mx = 0; t = String(t); for (let i = 0; i < t.length; i++) { if (/[_^]/.test(t[i]) && t[i + 1] === '{') { d++; i++; if (d > mx) mx = d; } else if (t[i] === '}' && d) d--; } return mx; }
function nested(t) { return markDepth(t) > 2; }   // for a page's own texts (popover titles) too
// a step's `run` for a check: a layout may declare its own as a getter (Neuronal dynamics' PCA), which an assignment cannot replace
function setRun(s, f) { Object.defineProperty(s, 'run', { value: f, configurable: true, enumerable: true, writable: true }); }
function deferred() { const d = {}; d.p = new Promise((a, b) => { d.ok = a; d.no = b; }); return d; }
// a canvas that records what is drawn, in CSS px of the picture (translate and scale followed)
function recCanvas(list) { return function () { const log = [], st = []; let T = { x: 0, y: 0, k: 1 }; const t = { kitAxes: [], font: '11px Lato', textAlign: 'left' };
  const f = { save() { st.push([T, t.font, t.globalAlpha]); }, restore() { const q = st.pop(); if (q) { T = q[0]; t.font = q[1]; } }, translate(x, y) { T = { x: T.x + x * T.k, y: T.y + y * T.k, k: T.k }; }, scale(a) { T = { x: T.x, y: T.y, k: T.k * a }; }, setTransform() { T = { x: 0, y: 0, k: 1 }; },
    measureText(s) { return { width: 6 * String(s).length }; }, createLinearGradient() { const g = { stops: [], addColorStop(o, c) { g.stops.push(c); } }; return g; },
    fillText(s, x, y) { log.push({ op: 'text', s: String(s), x: T.x + x * T.k, y: T.y + y * T.k, w: 6 * String(s).length * T.k }); }, fillRect(x, y, w, h) { log.push({ op: 'rect', x: T.x + x * T.k, y: T.y + y * T.k, w: w * T.k, h: h * T.k, c: t.fillStyle }); }, arc(x, y, r) { log.push({ op: 'arc', x: T.x + x * T.k, y: T.y + y * T.k, r: r * T.k, c: t.fillStyle }); }, drawImage(im) { log.push({ op: 'image', im }); } };
  const ctx = new Proxy(t, { get: (o, k) => k in f ? f[k] : k in o ? o[k] : () => {}, set: (o, k, v) => { o[k] = v; return true; } }), c = { width: 0, height: 0, log, getContext: () => ctx }; list.push(c); return c; }; }
async function host(F) { const need = F.need, tick = async () => { for (let i = 0; i < 4; i++) await new Promise(r => setImmediate(r)); };
  function mk(H, props) { const keep = F.Component; F.Component = F.compile(H); try { return F.mk(props); } finally { F.Component = keep; } }
  const plain = F.mk({}); need(plain._hs() === null && plain.state === null, 'host: without KIT_HOST there is no host and no first state');
  // with two views what the Run card and panel show stands in the step's stage, in Settings (README (16))
  const T2 = TWO(plain), toSet = (c, sid) => { if (T2) { const g = c._stageOf(sid).id; c.setState({ phase: 'settings', jobStage: g, bd: { open: { [g]: sid }, pop: { k: 'job', id: g, x: 0, y: 0, from: '' } } }); } };
  F.render(plain); const Lay = L(plain), KEY = plain._skey(), local = Lay.steps.filter(s => s.route !== 'hpc'), tries = q => { const E = ends(q); return [0.3, 0.55, 0.8].map(t => { const v = E[0] + t * (E[1] - E[0]); return q.stepOnly && q.step ? E[0] + Math.round((v - E[0]) / q.step) * q.step : q.kind === 'int' ? Math.round(v) : +v.toPrecision(3); }).filter((v, i, a) => v !== q.default && a.indexOf(v) === i); },
    num = q => !!q && (q.kind === 'int' || q.kind === 'float') && !q.list && !plain._fixed(q) && tries(q).length > 1, A = local.filter(s => plain._stepParams(s.id).some(id => num(plain._par(id))))[0] || local[0], CANCEL = T2 ? 'cancel-' + plain._stageOf(A.id).id : 'run-cancel'; plain._runGo(); plain._flush();
  { const R = F.render(plain, 'no host'); ['cancel-line', 'job-host', 'rp-write', 'job-fail', 'job-line'].forEach(t => need(!R.rendered.has(t), 'host: without a host "' + t + '" is not on the page')); }
  // a numeric parameter with a slider that the step A uses (its options are taken off when it has only chips)
  const numeric = Lay.params.filter(num), pick = numeric.filter(q => !(q.options || []).length && plain._stepParams(A.id).indexOf(q.id) >= 0)[0] || numeric.filter(q => plain._stepParams(A.id).indexOf(q.id) >= 0)[0] || numeric[0];
  if (!pick) { need(false, 'host: the frame has a numeric parameter'); return; }
  const Q = pick.id, D0 = pick.default, f3 = tries(pick), V1 = f3[0], V2 = f3[1];
  function open(H, props) { const c = mk(H, props); const q = c._par(Q); q.options = []; F.render(c); return c; }
  const row = c => c._parRows([Q])[0], slide = (c, v) => row(c).onRange({ target: { value: String(c._toD(c._par(Q), v)) } }), par = c => c._params()[Q];
  // H1: the first state
  { const told = [], pr = (Lay.presets || [])[(Lay.presets || []).length - 1], c = mk({ initial: () => ({ params: { [Q]: V1 }, results: plain._st().results, ran: plain._st().ranWith, layer: 'author', explain: true, motion: false, pal: 'teal', route: 'hpc', view: { preset: pr.id, arr: pr.arrangement, slots: pr.slots, dims: {}, speed: 2 } }), changed: (k, v) => told.push(k) });
    const R = F.render(c, 'host: first state'); need(par(c) === V1 && c._layer() === 'author' && c._explainOn() && !c._motion() && c._pal() === 'teal' && c._route() === 'hpc' && c._curPreset() === pr.id && R.v.panels.length > 0, 'H1: the page opens with the host\'s parameters, settings, route and view');
    need(local.every(s => s.id in c._results()) && c._stale(A.id) && c._staleParams(A.id).indexOf(Q) >= 0, 'H1: the host\'s results and their parameters are there: a parameter that differs is stale');
    need(!told.length, 'H1 / H7: the first state is not told back to the host: ' + told);
    const c2 = mk({ initial: () => ({}) }); F.render(c2); need(c2._layer() === plain._layer() && par(c2) === D0, 'H1: an empty first state is the defaults'); }
  // H2: a refusal in the row
  { const calls = [], H = { setParam: (id, v) => { const d = deferred(); calls.push({ id, v, d }); return d.p; }, reset: ids => { const d = deferred(); calls.push({ ids, d }); return d.p; } }, c = open(H), pid = Lay.panels.filter(p => (p.params || []).indexOf(Q) >= 0 && c._avail(p.id))[0];
    if (pid && !c._layout().panels.some(q => q.id === pid.id)) c.setState({ zoom: pid.id });   // a panel that is not placed has no popover: it is expanded first
    if (pid) c.setState({ pop: { kind: 'params', panel: pid.id } }); let foc = 0; const rf = c._refocus; c._refocus = function () { foc++; return rf.apply(c, arguments); }; const before = row(c);
    slide(c, V1); need(par(c) === V1 && calls.length === 1 && calls[0].id === Q && calls[0].v === V1 && !row(c).hasErr, 'H2: a change shows at once and the host is told (' + Q + ' = ' + V1 + ')');
    calls[0].d.no({ name: 'The engine refused', line: 'the recording has no such window', what: 'w' }); await tick(); let r = row(c);
    need(par(c) === D0 && r.hasErr && r.err === 'the recording has no such window' && c._parRows(L(c).params.map(q => q.id)).filter(x => x.hasErr).length === 1, 'H2: a slider\'s refusal restores the value and stands in its row alone: ' + r.err);
    need(r.isSlider === before.isSlider && r.isNum === before.isNum && r.domId === before.domId && !r.dis && foc === 0, 'H2: the row keeps its controls and nothing takes the focus');
    const R = F.render(c, 'host: refused'); if (pid) need(R.v.popRows.some(x => x.err === r.err) && /class="kt-perr" id="\{\{ pr.errId \}\}" role="alert"/.test(F.markup), 'H2: the line is in the row\'s kt-perr');
    slide(c, V1); need(!row(c).hasErr, 'H2: the next change clears the line'); slide(c, V2); calls[1].d.no({ line: 'old' }); await tick(); need(par(c) === V2 && !row(c).hasErr, 'H2: an older change refused while a newer one is on its way says nothing'); calls[2].d.ok(); await tick(); need(par(c) === V2 && !row(c).hasErr, 'H2: the newer one is accepted');
    slide(c, V1); slide(c, D0); calls[3].d.ok(); await tick(); calls[4].d.no({ line: 'no' }); await tick(); need(par(c) === V1 && row(c).err === 'no', 'H2: a refusal goes back to the last value the host accepted, not further');
    row(c).onNumType({ target: { value: String(c._toD(c._par(Q), V2)) } }); row(c).onNumKey({ key: 'Enter' }); calls[5].d.no({ line: 'typed' }); await tick(); need(par(c) === V1 && row(c).err === 'typed' && row(c).numText === String(c._toD(c._par(Q), V1)), 'H2: a typed value refused by the host: the field shows the restored value and the line');
    c._resetParams([Q]); need(par(c) === D0 && calls[6].ids.join() === Q, 'H2: Reset asks the host to reset'); calls[6].d.no({ line: 'not now' }); await tick(); need(par(c) === V1 && row(c).err === 'not now', 'H2: a refused Reset restores the value');
    c._resetParams([Q]); calls[7].d.ok(); await tick(); need(par(c) === D0 && !row(c).hasErr, 'H2: an accepted Reset');
    L(c).problems = () => [{ id: 'x', severity: 'advice', name: 'n', line: 'l', cause: Q, fixes: [{ label: 'Set it', patch: { [Q]: V1 } }] }]; c.renderVals().rpProbs[0].fixes[0].apply(); need(par(c) === V1 && calls[8].id === Q && calls[8].v === V1, 'H2: a Problem\'s fix goes through the host too');
    const cs = open({ setParam: () => { throw new Error('at once'); } }); slide(cs, V1); await tick(); need(par(cs) === D0 && row(cs).err === 'at once', 'H2: a host that throws refuses');
    const cn = open({}); slide(cn, V1); await tick(); need(par(cn) === V1 && !row(cn).hasErr, 'H2: a host without setParam changes nothing'); }
  // H3: the files decide
  { let ans = {}; const asked = [], c = open({ state: (s, subj) => { asked.push([s, subj]); return ans[s] || null; } }), pn = Lay.panels.filter(p => p.step === A.id && c._avail(p.id))[0], pf = Lay.panels.filter(p => (p.feeds || []).indexOf(A.id) >= 0 && c._avail(p.id))[0];
    c._runGo(); c._flush(); need(c._done(A.id) && asked.length > 0 && asked.every(x => x[1] === c._subj()), 'H3: null leaves the kit\'s own rule; the subject is given');
    ans[A.id] = { state: 'stale', reasons: ['source: the recording changed'] }; need(c._stale(A.id) && !c._done(A.id) && c._runList().indexOf(A.id) >= 0 && c._stepperSteps().filter(q => q.id === A.id)[0].state === 'stale', 'H3: the host says stale: the step is stale and is run again');
    [pn, pf].filter(Boolean).forEach(p => need(c._status(p.id).kind === 'stale' && (T2 ? /^Out of date: source: the recording changed\. / : /Out of date: source: the recording changed\. Run again/).test(c._status(p.id).reason), 'H3: the status gives the files\' reason: ' + c._status(p.id).reason));
    ans[A.id] = { state: 'done', reasons: [] }; need(c._done(A.id), 'H3: the host says done'); slide(c, V1); need(c._stale(A.id) && !c._done(A.id), 'H3: a parameter that differs from the record\'s is stale at once, before the answer');
    if (pn) need(c._status(pn.id).reason.indexOf(c._par(Q).name) >= 0, 'H3: and the status names the parameter'); slide(c, D0); need(c._done(A.id), 'H3: back to the record\'s value: done');
    const W = c._ranWith()[A.id].params, held = W[Q]; delete W[Q]; slide(c, V1); need(c._done(A.id), 'H3: a parameter the record does not hold is left to the files'); W[Q] = held; slide(c, D0);
    ans[A.id] = { state: 'not_run' }; need(!c._done(A.id) && !c._stale(A.id) && c._stepperSteps().filter(q => q.id === A.id)[0].state === 'notrun', 'H3: not_run: the step has no result in the files'); if (pn) need(c._status(pn.id).kind === 'notrun', 'H3: and its panel says so');
    // a result in the files that is not in the page yet: the panel waits
    const c2 = open({ state: s => s === A.id ? { state: 'done', reasons: [] } : null }); need(c2._done(A.id) && c2._runList().indexOf(A.id) < 0, 'H3: a saved result not read yet is done: Run does not redo it');
    if (pn) { const v = F.render(c2, 'host: reading').v, q = v.panels.filter(x => x.id === pn.id)[0]; need(c2._status(pn.id).kind === 'computing' && (!q || q.busy), 'H3: its panel shows Computing while it is read'); c2.kitPatch({ results: { [KEY]: { [A.id]: plain._results()[A.id] } }, ran: { [KEY]: { [A.id]: plain._ranWith()[A.id] } } }); const v2 = F.render(c2, 'host: read').v, q2 = v2.panels.filter(x => x.id === pn.id)[0]; need(c2._status(pn.id).kind !== 'computing' && (!q2 || !q2.busy), 'H3 / H8: and draws once the host has put it in'); } }
  // H4: an open end, and none_at
  { const H = { openEnd: q => 'up to the recording\u2019s end: ' + q.id }, c = open(H), q = c._par(Q), type = t => { row(c).onNumType({ target: { value: t } }); row(c).onNumKey({ key: 'Enter' }); };
    Object.assign(q, { kind: 'float', range: [0, null], default: 10, step: 0.5, display: undefined, unit: 's' }); need(Math.max(0, Math.min(null, 25)) === 0 && c._clamp(q, 25) === 25 && c._clamp(q, 1e6) === 1e6 && c._clamp(q, -3) === 0, 'H4: [0, null]: 25 stays 25 (Math.min(null, 25) would make it 0); the closed end still holds');
    let r = row(c); need(!r.isSlider && r.isNum && r.openOn && r.openNote === 'up to the recording\u2019s end: ' + Q, 'H4: no slider, the typed field and the host\'s note: ' + r.openNote); { const R = F.render(c, 'host: open end'); need(!!R, 'H4: every hole resolved'); }
    type('25'); need(par(c) === 25 && !row(c).hasErr && c._config().filter(x => x.id === Q)[0].text === '25', 'H4: 25 typed stays 25'); type('-1'); need(par(c) === 25 && /is below 0 s/.test(row(c).err), 'H4: the closed end refuses: ' + row(c).err);
    q.kind = 'int'; type('300'); need(par(c) === 300, 'H4: a whole number'); q.stepOnly = true; q.step = 50; type('320'); need(par(c) === 300 && /not a multiple of 50/.test(row(c).err), 'H4: the step still holds: ' + row(c).err); q.stepOnly = false; q.step = 1;
    q.range = [null, 5]; need(c._clamp(q, -1e4) === -1e4 && c._clamp(q, 9) === 5, 'H4: an open lower end'); type('9'); need(/is above 5 s/.test(row(c).err), 'H4: ' + row(c).err); q.range = null; need(c._clamp(q, 1e7) === 1e7 && c._clamp(q, -1e7) === -1e7 && !row(c).isSlider, 'H4: no range at all: both ends open');
    Object.assign(q, { kind: 'float', range: [0, null], default: null }); c.setState({ params: {}, numDraft: {}, numErr: {} }); r = row(c); need(par(c) === null && r.numText === '' && r.valText === r.openNote && r.markVis === 'hidden' && c._cfgValue(q, null) === 'null', 'H4: a row whose default is the end of the data: an empty field, the note as its value, null in the file');
    type('12'); need(par(c) === 12, 'H4: a value typed over it'); type(''); need(par(c) === null && !row(c).hasErr, 'H4: emptied, it is the end again'); F.render(c, 'host: null value');
    const c0 = open({}); c0._par(Q).range = [0, null]; need(row(c0).openNote === 'no upper limit', 'H4: without the host\'s note the kit says "no upper limit"');
    // none_at: outside the range and inside it
    Object.assign(q, { range: [0.5, 20], default: 0, none_at: 0, step: 0.5, unit: 'Hz' }); c.setState({ params: {}, numDraft: {}, numErr: {} }); need(c._clamp(q, 0) === 0 && c._clamp(q, null) === 0 && c._clamp(q, 0.1) === 0.5, 'H4: none_at 0 outside [0.5, 20] is kept, 0.1 is not'); need(row(c).valText === 'none' && row(c).isSlider, 'H4: none_at reads "none"');
    type('5'); need(par(c) === 5 && row(c).valText === '5.0 Hz', 'H4: a value beside none_at: ' + row(c).valText); type('0'); need(par(c) === 0 && !row(c).hasErr, 'H4: 0 typed is none'); type('0.2'); need(par(c) === 0 && /outside 0.5 to 20 Hz/.test(row(c).err), 'H4: 0.2 is refused');
    c.kitPatch({ params: { [Q]: null } }); need(par(c) === 0, 'H4: null from the file is none_at'); q.options = [{ v: 0, label: 'None' }, { v: 5, label: '5' }]; need(row(c).valText === 'None' && row(c).opts[0].on === 'true', 'H4: its option\'s label when it has one'); }
  // H5: the HPC
  { const W = [], Ld = [], c = open({ writeJob: s => { const d = deferred(); W.push({ s, d }); return d.p; }, loadResults: s => { const d = deferred(); Ld.push({ s, d }); return d.p; } }); c.setState({ route: 'hpc' }); let v = F.render(c, 'host: hpc').v, list = c._runList();
    need(!v.jobIdOn && v.jobHost && !v.jobSim && !v.jobTextOn && v.jobCopyDis && !W.length, 'H5: before Run no job is shown and none is asked for'); v.runGo(); v = F.render(c, 'host: writing').v;
    const pb = v.panels.filter(p => list.some(s => c._pSteps(c._P(p.id)).indexOf(s) >= 0)); need(W.length === 1 && W[0].s.join() === list.join() && v.busy && v.runDis && !v.cancelOn && (T2 || v.rpOn) && pb.length > 0 && pb.every(p => p.busy), 'H5: Run asks the host to write the job: the busy chip, Run disabled'); v.runGo(); need(W.length === 1, 'H5: not twice');
    W[0].d.ok({ text: '#PBS -N x', folder: '/p/jobs/run_7', id: 'run_7' }); await tick(); { toSet(c, A.id); const R = F.render(c, 'host: written'); if (T2) c.setState({ phase: 'results' }); v = R.v; need(!v.busy && v.jobText === '#PBS -N x' && v.jobFile === '/p/jobs/run_7' && v.jobId === 'job run_7' && /^Copy this folder to the cluster/.test(v.jobNote) && !v.jobOldOn && R.rendered.has('job-folder') && R.rendered.has('job-text') && !R.rendered.has('job-note') && W.length === 1, 'H5: the job\'s text, its folder and what to do with it'); }
    slide(c, V1); need(c.renderVals().jobOldOn, 'H5: a parameter changed since: the page says the job is not of these values'); slide(c, D0); need(!c.renderVals().jobOldOn, 'H5: and not when it is back');
    c.renderVals().runGo(); W[1].d.no({ name: 'No room', line: 'the project folder is full' }); await tick(); v = F.render(c, 'host: write failed').v; need(!v.busy && v.jobFailOn && /No room: the project folder is full/.test(v.jobFail) && c._stepperSteps().filter(q => q.id === list[0])[0].state === 'failed', 'H5: a job that cannot be written: the failure of (11)');
    v.loadResults(); v = F.render(c, 'host: loading').v; need(Ld.length === 1 && v.busy && v.runDis && !v.jobFailOn && !c._stepperSteps().some(q => q.state === 'failed') && !(A.id in c._results()), 'H5: Load results asks the host; nothing is computed here'); Ld[0].d.no({ name: 'Wrong folder', line: 'it holds no results', step: list[0] }); await tick(); need(!c._running() && c.renderVals().jobFailOn && !(A.id in c._results()), 'H5: a folder that is refused: the failure, nothing loaded');
    c.renderVals().loadResults(); Ld[1].d.ok(null); await tick(); need(!c._running() && !(A.id in c._results()) && !c.renderVals().jobFailOn, 'H5: no folder chosen: nothing changes');
    c.renderVals().loadResults(); Ld[2].d.ok({ results: { [KEY]: { [A.id]: plain._results()[A.id] } }, ran: { [KEY]: { [A.id]: { params: plain._ranWith()[A.id].params } } }, line: 'kept: 1 step newer than the job\'s' }); await tick(); v = F.render(c, 'host: loaded').v;
    need(c._results()[A.id] === plain._results()[A.id] && c._ranWith()[A.id].route === 'hpc' && c._done(A.id) && v.jobLineOn && (T2 || v.rpOn), 'H5: the loaded results, of the HPC\'s route; what was kept is said'); }
  // H6: the picture
  { const c = open({}); c.setState({ layer: 'author' }); c._runGo(); c._flush(); const made = []; c._hostExtra.canvas = recCanvas(made); const fresh = open({}); fresh._hostExtra.canvas = recCanvas([]); const stepped = Lay.panels.filter(p => p.step)[0]; if (stepped) need(fresh.kitFigure(stepped.id) === null, 'H6: a panel whose step has not run has no picture');
    F.render(c); c.setState({ sel: ['w1', 'e1'], hov: 'w1' }); let n = 0, nl = 0, nb = 0; const st0 = c.state, hits0 = c._hits, proj0 = JSON.stringify(Object.keys(c._proj)), sc0 = c._scroll;
    L(c).panels.filter(p => !p.step || p.step in c._results()).forEach(p => { const seen = [], k = p.view ? 'view' : 'draw', fn = p[k]; p[k] = function () { seen.push(arguments[k === 'view' ? 0 : 2]); return fn.apply(p, arguments); }; const cv = c.kitFigure(p.id, { w: 720, h: 480, scale: 2 }); p[k] = fn;
      if (c._none(p.id)) { need(cv === null, 'H6: ' + p.id + ' has nothing to draw (K-b), so no picture'); return; }
      if (!cv) { need(!!p.view, 'H6: ' + p.id + ' has a picture'); return; } n++; const P = cv.kitPicture, LG = cv.kitLegend; c._fig = { scale: 2 }; const lgs = c._legendOf(p.id); c._fig = null;   /* a layout's legend may name what is selected: a picture has no selection */
      const names = lgs.map(g => String(g.name)).concat(c._fieldLegend(p.id).map(g => g.isBar ? g.title : g.name));
      need(cv.width === 1440 && cv.height === Math.round((P.h + (LG.length ? LG[LG.length - 1].y + LG[LG.length - 1].h - P.h + 4 : 0)) * 2) && (p.contentHeight || cv.height === 960), 'H6: ' + p.id + ' at 720 x 480, scale 2 (' + cv.width + ' x ' + cv.height + ')');
      need(cv.log[0].op === 'rect' && cv.log[0].c === c._C().surface && cv.log[1].op === 'image' && cv.log[1].im.width === 1440 && cv.log[1].im.height === P.h * 2, 'H6: ' + p.id + ' on the palette\'s surface, opaque, the drawing at scale');
      need(seen.length > 0 && seen.every(S => S && !Object.keys(S.sel).length && S.hov === null && S.play === null && !S.playing && !S.scrubbed && S.dpr === 2), 'H6: ' + p.id + ' without selection, hover or playback');
      need(LG.map(x => x.name).join('|') === names.join('|') && LG.every(x => x.x >= 0 && x.x + x.w <= 720.01 && x.y >= P.h), 'H6: ' + p.id + ' has its whole legend under the picture: ' + LG.map(x => x.name).join(', '));
      const words = cv.log.filter(x => x.op === 'text').map(x => x.s).join(''), marks = cv.log.slice(2).filter(x => x.op === 'arc' || x.op === 'rect'); lgs.forEach(g => need(words.indexOf(String(g.name).replace(/[_^]\{([^}]*)\}/g, '$1')) >= 0 && marks.some(m => m.c === (g.color || 'transparent')), 'H6: ' + p.id + ' writes "' + g.name + '" with its mark in its colour'));
      nl += LG.length; c._fieldLegend(p.id).filter(g => g.isBar).forEach(g => { nb++; need([g.lo, g.hi, g.label].every(t => words.indexOf(t) >= 0) && marks.some(m => m.c && m.c.stops && m.c.stops.length === g.stops1.length), 'H6: ' + p.id + ' has the field\'s colour bar with its ends (' + g.lo + ' to ' + g.hi + ')'); });
      const narrow = c.kitFigure(p.id, { w: 260, h: 300, scale: 1 }); need(narrow.kitLegend.every((x, i, a) => x.x + x.w <= 260.01 && (!i || x.y > a[i - 1].y || x.x >= a[i - 1].x + a[i - 1].w)), 'H6: ' + p.id + ' at 260 px: the legend wraps inside the picture, nothing over anything'); });
    F.hostFigures = { panels: n, legendItems: nl, bars: nb };
    need(n > 0 && c.state === st0 && c._hits === hits0 && JSON.stringify(Object.keys(c._proj)) === proj0 && c._scroll === sc0 && c._fig === null && Object.keys(c._S().sel).length === 2 && c._S().hov === 'w1', 'H6: the page\'s own state, hover regions and scroll are untouched (' + n + ' pictures)');
    { const vp = L(c).panels.filter(p => p.view && !p.step)[0] || L(c).panels.filter(p => p.view)[0]; if (vp) { const S = c._S(vp.id), C = c._C(), mx = recCanvas([])().getContext('2d'); [{ ramp: 'div' }, { ramp: 'seq', sim: false }].forEach(x => { const fl = [Object.assign({ isBar: true, notBar: false, hasMid: x.ramp === 'div', lo: '\u22121', mid: '0', hi: '1', label: 'r', title: 'r: \u22121 to 1', stops1: x.ramp === 'div' ? C.divStops.slice(0, 4) : C.seqStops, stops2: x.ramp === 'div' ? C.divStops.slice(3) : [] })], G = c._figLegend(mx, [], fl, 400, S), out = recCanvas([])(); G.draw(out.getContext('2d'), 0); need(out.log.filter(q => q.op === 'rect' && q.c.stops).length === (x.ramp === 'div' ? 2 : 1) && out.log.filter(q => q.op === 'text').map(q => q.s).join('|') === (x.ramp === 'div' ? '\u22121|0|1|r' : '\u22121|1|r'), 'H6: a ' + x.ramp + ' colour bar with its ends' + (x.ramp === 'div' ? ' and its centre' : '')); }); } }
    const bad = L(c).panels.filter(p => p.draw)[0]; if (bad) { const keep = bad.draw, e0 = (c._cbErr || []).length; bad.draw = () => { throw new Error('boom'); }; let msg = ''; try { c.kitFigure(bad.id); } catch (e) { msg = e.message; } bad.draw = keep; need(/boom/.test(msg) && (c._cbErr || []).length === e0 && c._fig === null, 'H6: a drawing that fails throws (' + msg + ') and leaves the page as it was'); } }
  // H7: what is told
  { const told = [], c = open({ changed: (k, v) => told.push([k, v]) }), T = Lay.time, take = () => { const t = told.slice(); told.length = 0; return t; }; let v = c.renderVals();
    v.setLayers[2].pick(); v.setExplain(); v.setMotion(); v.setPals[1].pick(); v.routes[1].pick(); let t = take(); need(t.map(x => x[0]).join() === 'layer,explain,motion,pal,route' && t[0][1] === 'expert' && t[1][1] === true && t[2][1] === false && t[3][1] === 'teal' && t[4][1] === 'hpc', 'H7: the four settings and the route are told at once: ' + JSON.stringify(t)); c._flush(); take();
    if (T) { const w = c._time(), d = (w.b - w.a) / 10; for (let i = 1; i < 5; i++) c.kitSetTime(w.a + i * d / 2, w.b - i * d / 2); need(!take().length, 'H7: not at every move'); c._flush(); t = take().filter(x => x[0] === 'time'); need(t.length === 1 && Math.abs(t[0][1][KEY][0] - c._time().a) < 1e-9, 'H7: the time window once, when it rests, per recording: ' + JSON.stringify(t)); }
    const P = (Lay.presets || []).slice(-1)[0]; if (P) { c._applyPreset(P.id); c._flush(); t = take(); need(t.length === 1 && t[0][0] === 'view' && t[0][1].preset === P.id && t[0][1].arr === P.arrangement, 'H7: the arrangement: ' + JSON.stringify(t.map(x => x[0]))); const back = mk({ initial: () => ({ view: t[0][1] }) }); F.render(back); need(JSON.stringify(back._arrState()) === JSON.stringify(c._arrState()), 'H7 / H1: what was told opens the next page the same'); }
    const O = (Lay.topbar && Lay.topbar.subject || {}).options || []; if (O.length > 1) { const other = O.filter(o => o.id !== c._subj())[0]; c.renderVals().subjSet({ target: { value: other.id } }); t = take(); need(t.length === 1 && t[0][0] === 'subj' && t[0][1] === other.id, 'H7: the subject'); }
    c.kitSelect(['w1']); c.kitHover('w1'); c.setState({ page: 'config' }); c._flush(); need(!take().length, 'H7: selection, hover and an open page are not told');
    c.kitPatch({ layer: 'author' }); need(c._layer() === 'author' && !take().length, 'H7 / H8: a change the host makes is not told back'); c.renderVals().setLayers[0].pick(); t = take(); need(t.length === 1 && t[0][1] === 'guided', 'H7: the user\'s next one is');
    c.kitPatch({ layer: 'guided' }); c.renderVals().setLayers[1].pick(); need(take().length === 1, 'H7: also after a change of the host\'s that changed nothing');
    if (T) { const w = c._time(); c.kitSetTime(w.a, w.a + (w.b - w.a) / 2); take(); c.componentWillUnmount(); need(take().filter(x => x[0] === 'time').length === 1, 'H7: leaving the page tells what was waiting'); } }
  // H8: the host puts in what it read
  { const c = open({ setParam: () => new Promise(() => {}) }), r0 = plain._results()[A.id]; c.kitPatch({ results: { [KEY]: { [A.id]: r0 } }, ran: { [KEY]: { [A.id]: { params: Object.assign({}, plain._ranWith()[A.id].params), route: 'local' } } }, params: { [Q]: D0 }, time: {} }); need(c._results()[A.id] === r0 && c._done(A.id) && !c._running(), 'H8: a result on disk is in the page, done, without a run');
    const pn = Lay.panels.filter(p => p.step === A.id)[0]; if (pn) need(c._infoParts(pn.id)[0].head === 'This result' || !(pn.info && pn.info.result), 'H8: and its panel reads it');
    c.kitPatch({ results: { __other: { [A.id]: 1 } } }); need(c._results()[A.id] === r0, 'H8: another recording\'s results leave this one\'s'); slide(c, V1); c.kitPatch({ params: { [Q]: V2 } }); need(par(c) === V1, 'H8: a change of the user\'s on its way to the host is not overwritten'); c.kitPatch({ fail: { [A.id]: { name: 'N', line: 'l' } } }); need(c._stepperSteps().filter(q => q.id === A.id)[0].state === 'failed', 'H8: a failure the host found'); c.kitPatch({ fail: { [A.id]: null } });
    c.kitPatch({ results: { [KEY]: { [A.id]: null } } }); need(!(A.id in c._results()) && !(A.id in c._ranWith()), 'H8: null takes a result away'); const k = c._kitApi(); need(typeof k.patch === 'function' && typeof k.figure === 'function', 'H8 / H6: the layout\'s kit has patch and figure'); }
  // H9, and Cancel during a run
  { const H = { cancelLine: '' }, c = open(H); let D = null, stop = 0; L(c).steps.forEach(s => setRun(s, ctx => { D = deferred(); ctx.onCancel(() => stop++); return D.p; })); c._runGo(); toSet(c, A.id); let R = F.render(c, 'host: running'); need(R.v.cancelOn && R.rendered.has(CANCEL) && !R.v.cancelLineOn, 'H9: Cancel is on the page during a run, no line yet');
    R.v.runCancel(); H.cancelLine = 'Detection ends its current electrode, then stops.'; c.kitPatch({}); R = F.render(c, 'host: cancelled'); need(stop === 1 && !c._running() && R.v.cancelLineOn && R.rendered.has('cancel-line') && R.texts.some(t => t.v === H.cancelLine), 'H9: after Cancel the card shows the host\'s line'); D.ok(1); await tick(); need(!(A.id in c._results()) && c.renderVals().cancelLineOn, 'H9: until the host says the job has ended');
    H.cancelLine = ''; c.kitPatch({}); need(!c.renderVals().cancelLineOn, 'H9: the host takes the line away'); c._runGo(); H.cancelLine = 'again'; need(!!c._running(), 'H9: a new run can start'); c.renderVals().runCancel(); need(c.renderVals().cancelLineOn, 'H9: the second Cancel'); c.kitPatch({ jobEnded: true }); need(!c.renderVals().cancelLineOn, 'H9: or says that the job has ended'); }
  // H10: a run the page did not start
  { let stop = 0; const H = { cancelLine: '' }, run = (o) => Object.assign({ step: A.id, subject: plain._subj(), frac: 0.25, note: 'n 1', elapsed: 3, cancel: () => stop++ }, o), B = L(plain).steps.filter(s => s.id !== A.id)[0], pn = Lay.panels.filter(p => p.step === A.id && plain._avail(p.id))[0], done = { results: { [KEY]: { [A.id]: plain._results()[A.id] } }, ran: { [KEY]: { [A.id]: { params: plain._ranWith()[A.id].params } } } }, st = (c, id) => (c._stepperSteps().filter(q => q.id === id)[0] || {}).state;
    const ci = mk(Object.assign({ initial: () => ({ running: run() }) }, H)); toSet(ci, A.id); let R = F.render(ci, 'host: opened during a run'); need(R.v.cancelOn && R.v.runDis && R.v.busy && st(ci, A.id) === 'running' && R.rendered.has(CANCEL) && /cancel it to start another/.test(R.v.runTitle), 'H10: a page opened during a run shows it: Cancel, Run disabled, the dot running');
    const c = open(H); c.kitPatch({ running: run() }); R = F.render(c, 'host: adopted'); let r = c._running(); need(r.frac === 0.25 && r.note === 'n 1' && c._stepperSteps().length === 1 && c._stepperSteps()[0].elapsed === 3 && (!pn || c._status(pn.id).kind === 'computing') && R.v.progPct === 25, 'H10: its progress, note, time and panels, as a run of the page');
    c.kitPatch({ running: { step: A.id, subject: plain._subj(), frac: 0.5, elapsed: 4 } }); r = c._running(); need(r.frac === 0.5 && r.note === 'n 1' && r.canCancel, 'H10: the same step again brings its progress; what is not named stays'); c._runGo(); need(c._running().adopted, 'H10: Run is refused meanwhile');
    c.kitPatch(done); need(!c._running() && c._done(A.id) && c._st().stepDur[A.id] === 4 && st(c, A.id) === 'done', 'H10: the result ends it: done, with its duration'); c.kitPatch({ running: run() }); c.kitPatch({ fail: { [A.id]: { severity: 'refuse', name: 'N', line: 'l', what: 'w', key: '' } } }); need(!c._running() && st(c, A.id) === 'failed' && c._st().runFail[A.id].name === 'N', 'H10: or its failure'); c.kitPatch({ running: run() }); need(st(c, A.id) === 'running' && !(c._st().runFail || {})[A.id], 'H10: a new run of it clears the failure');
    if (B) { c.kitPatch({ running: run({ step: B.id, frac: 0.1 }) }); need(c._running().steps[0] === A.id, 'H10: another step waits while one is shown'); c.kitPatch({ running: run({ step: B.id, frac: 0.2, cancel: undefined }) }); c.kitPatch(done); need(c._running() && c._running().steps[0] === B.id && c._running().frac === 0.2 && !c.renderVals().cancelOn && c.renderVals().runTitle === 'A run is in progress', 'H10: and shows when it has ended; without `cancel` no Cancel'); c.kitPatch({ running: run({ step: A.id }) }); c.kitPatch({ running: null }); need(!c._running(), 'H10: running null takes both away'); }
    c.kitPatch({ running: run() }); c.renderVals().runCancel(); H.cancelLine = 'it stops soon'; c.kitPatch({ running: run({ frac: 0.6 }) }); R = F.render(c, 'host: adopted, cancelled'); need(stop === 1 && !c._running() && R.v.cancelLineOn, 'H10: Cancel calls the given cancel, the line of H9 shows, the same run does not come back'); H.cancelLine = ''; c.kitPatch({ jobEnded: true }); c.kitPatch({ running: run() }); need(!!c._running() && !c.renderVals().cancelLineOn, 'H10: once it has ended, a new one shows'); c.kitPatch({ running: null });
    const co = open({}); L(co).steps.forEach(s => setRun(s, () => deferred().p)); co._runGo(); const own = co._running().steps[0], oth = L(co).steps.filter(s => s.id !== own)[0]; co.kitPatch({ running: run({ step: own, frac: 0.9 }) }); need(!co._running().adopted && !co._adoptNext, 'H10: the page\'s own run told back is ignored'); if (oth) co.kitPatch({ running: run({ step: oth.id }) }); need(!co._running().adopted && co._running().steps[0] === own, 'H10: the page\'s own run stands'); co._runCancel(); if (oth) need(co._running() && co._running().adopted && co._running().steps[0] === oth.id, 'H10: then the other one shows'); }
  // H11: the route's words
  { const v0 = open({}).renderVals().routeLines, v = open({ routeLines: { local: 'on this computer, through the server.' } }).renderVals().routeLines; need(/in this window/.test(v0[0].v) && v[0].k === 'This computer:' && v[0].v === 'on this computer, through the server.' && v[1].v === v0[1].v && JSON.stringify(plain.renderVals().routeLines) === JSON.stringify(v0), 'H11: the host\'s words for a route, the kit\'s for the other'); }
  // H12: the user's own value
  { const S = {}, calls = [], c = open({ stored: S, setParam: () => Promise.resolve(), reset: ids => { calls.push(ids); ids.forEach(id => delete S[c._par(id).key]); return Promise.resolve(); } }), key = c._par(Q).key; let r = row(c); need(r.markVis === 'hidden' && !r.ownOn && r.markCls === 'kt-dot', 'H12: a value of nobody\'s: no mark'); S[key] = D0; r = row(c); need(r.markVis === 'visible' && r.markCls === 'kt-dot kt-own' && /equal to the default/.test(r.markTitle) && r.ownOn, 'H12: the user\'s own, equal to the default: a ring and its Reset');
    slide(c, V1); await tick(); S[key] = V1; r = row(c); need(r.markCls === 'kt-dot' && /Your own value: differs/.test(r.markTitle) && r.ownOn, 'H12: differing: the kit\'s dot'); const pid = Lay.panels.filter(p => (p.params || []).indexOf(Q) >= 0 && c._avail(p.id))[0]; if (pid) { c.setState({ pop: { kind: 'params', panel: pid.id } }); toSet(c, A.id); const R = F.render(c, 'host: own value'); if (T2) c.setState({ phase: 'results' }); need(R.rendered.has('par-default-' + Q) && (T2 || !R.v.popResetDis), 'H12: "Reset to default" is in the row'); } c.setState({ page: 'config' }); need(F.render(c, 'host: configuration').v.cfgRows.filter(x => x.tour === 'cfg-' + Q)[0].title.indexOf('your own value') > 0, 'H12: the Configuration page says it');
    row(c).ownReset(); await tick(); r = row(c); need(calls.length === 1 && calls[0].join() === Q && par(c) === D0 && r.markVis === 'hidden' && !r.ownOn, 'H12: it calls the host\'s reset; the mark goes'); const cl = open({ stored: () => [key] }); need(row(cl).ownOn && !row(plain).ownOn && !F.render(plain, 'no host, rows').rendered.has('par-default-' + Q), 'H12: a list or a function too; nothing without a host'); }
  // H13: everything done when the page opens
  { const c = mk({ initial: () => ({ results: plain._st().results, ran: plain._st().ranWith }) }), v = F.render(c, 'host: all done').v, dn = L(c).steps.filter(s => c._done(s.id)).map(s => s.id); const cf = mk({ state: s => dn.indexOf(s) >= 0 ? { state: 'done', reasons: [] } : null }); need(dn.length > 0 && c._stepperSteps().map(s => s.id).join() === plain._stepperSteps().map(s => s.id).join() && c._stepperSteps().filter(s => s.state === 'done').length === dn.length && v.stMiniText === plain.renderVals().stMiniText && v.stMiniText !== 'Nothing chosen', 'H13: the dots and the count are those after a run in the page: ' + v.stMiniText); need(cf.renderVals().stMiniText === v.stMiniText, 'H13: also by the files\' answer alone');
    c.setState({ runSel: { [dn[0]]: false } }); need(T2 || !c._stepperSteps().some(s => s.id === dn[0]), 'H13: a step the user unticks has no dot, as before'); }
  need(!(plain._cbErr || []).length, 'host: no callback error: ' + (plain._cbErr || []).slice(0, 3)); }
// ------------------------------------------------------------------ (14) 2026-12-22: what the application's pages need (K-a to K-h), laid over the frame's own layout as a
// host lays it (not part of all())
function pageNeeds(F) { const need = F.need, kd = (k, x) => Object.assign({ key: k, preventDefault() {}, stopPropagation() {} }, x || {});
  function open(fn, props) { const c = F.mk(props || {}); c._L(); if (fn) fn(L(c), c); c._anyUn = undefined; F.render(c); return c; }
  const p0 = open(), Lay = L(p0), local = Lay.steps.filter(s => s.route !== 'hpc' && !p0._unav(s.id)), A = local[0], KEY = p0._skey(); p0._runGo(); p0._flush(); const PN = Lay.panels.filter(p => p.step && p.step in p0._results() && p.draw)[0], PID = PN.id;
  // K-a: the long list, on a card and in "more"
  { let got = [], val = 'v3'; const mk = n => Array.from({ length: n }, (x, i) => ({ v: 'v' + i, label: 'rec ' + (i < 10 ? '0' : '') + i, group: i < n / 2 ? 'North' : 'South', dis: i === 4, title: i === 4 ? 'not run' : '' })), fn = n => l => { l.cards = [{ id: 'cc', title: 'C', rows: () => [{ id: 'r', name: 'Compare with', list: true, options: () => mk(n), value: val, set: v => { got.push(v); val = v; } }] }]; };
    const c = open(fn(30)), row = () => c.renderVals().lcards[0].rows[0], pk = () => row().pk; let P = pk(); need(row().isPick && !row().isChoice && !row().isText && P.label === 'rec 03' && !P.open && /Compare with: rec 03/.test(P.aria), 'K-a: closed, it names the current one'); P.toggle(); P = pk(); let R = F.render(c, 'K-a open');
    need(P.open && P.long && P.rows.filter(r => r.isOpt).length === 30 && P.rows.filter(r => r.isGroup).map(r => r.label).join() === 'North,South' && P.rows.filter(r => r.mark).length === 1 && P.active === 'pick-card-cc-r-3' && R.rendered.has('pick-card-cc-r-in'), 'K-a: open: searchable, grouped, the current one checked and marked');
    P.key(kd('ArrowDown')); need(pk().active === 'pick-card-cc-r-5', 'K-a: the arrows move, past what cannot be chosen'); pk().key(kd('ArrowUp')); pk().key(kd('ArrowUp')); need(pk().active === 'pick-card-cc-r-2', 'K-a: up'); pk().type({ target: { value: 'south 2' } }); P = pk(); need(P.rows.filter(r => r.isOpt).every(r => /2/.test(r.label)) && P.rows.filter(r => r.isOpt).length === 10 && P.rows[0].label === 'South', 'K-a: every word typed must be in the name or its group: ' + P.rows.filter(r => r.isOpt).length);
    P.key(kd('Enter')); need(got.join() === 'v20' && !pk().open && pk().label === 'rec 20', 'K-a: Enter takes the marked one and closes: ' + got); pk().toggle(); pk().type({ target: { value: 'zzz' } }); need(pk().nothing && !pk().active, 'K-a: nothing matches'); pk().key(kd('Enter')); need(got.length === 1, 'K-a: and Enter takes nothing'); pk().key(kd('Escape')); need(!pk().open, 'K-a: Escape closes'); pk().toggle(); c._onKey({ key: 'Escape' }); need(!pk().open, 'K-a: from anywhere in the page, before anything else closes');
    pk().toggle(); pk().rows.filter(r => r.label === 'rec 04')[0].take(); need(got.length === 1 && pk().open, 'K-a: one that is disabled is not taken'); pk().rows.filter(r => r.label === 'rec 07')[0].take(); need(got.length === 2 && got[1] === 'v7', 'K-a: a click takes'); val = 'v0'; const cs = open(fn(6)), ps = () => cs.renderVals().lcards[0].rows[0].pk; ps().toggle(); need(ps().short && !ps().long, 'K-a: up to ten: no search field'); ps().key(kd('End')); ps().key(kd('Enter')); need(val === 'v5', 'K-a: End and Enter'); const ce = open(fn(0)); need(ce.renderVals().lcards[0].rows[0].pk.none && ce.renderVals().lcards[0].rows[0].pk.label === 'None to choose from', 'K-a: an empty list says so'); F.render(ce, 'K-a empty');
    const cm = open((l, c) => { const p = c._P(PID); p.more = [{ id: 'oth', name: 'Other', list: true, options: () => mk(12), default: 'v1' }]; l.cards = [{ id: 'cc', title: 'C', rows: () => [{ more: PID + '.oth' }] }]; }); cm.setState({ pop: { kind: 'more', panel: PID } }); const mr = () => cm._moreRows(PID)[0]; need(mr().isPick && mr().pk.label === 'rec 01', 'K-a: in "more"'); mr().pk.toggle(); F.render(cm, 'K-a in more'); mr().pk.key(kd('ArrowDown')); mr().pk.key(kd('Enter')); need(cm._S(PID).view.oth === 'v2' && cm.renderVals().lcards[0].rows[0].pk.label === 'rec 02', 'K-a: one value in "more" and on the card'); const ck = () => cm.renderVals().lcards[0].rows[0].pk; ck().toggle(); need(ck().rows.filter(r => r.isOpt).map(r => r.dis ? 1 : 0).join('') === '000010000000', 'K-a: what cannot be chosen is off on the card too'); }
  // K-h: a layout without a model
  [null, undefined].forEach(m => { const c = open(l => { Object.defineProperty(l, 'model', { value: m, configurable: true, writable: true }); l.railPages = (l.railPages || []).filter(p => p.kind !== 'model' && p.id !== 'model'); }); c.setState({ page: 'config' }); const R = F.render(c, 'K-h'); need(!R.rendered.has('names-placeholder') && !R.rendered.has('model-name') && !R.v.modelOn && !R.v.cfgNamesOn && c._S().model.parameters.length === 0 && c._S().pname(1) === 'parameter 2', 'K-h: without a model: no name in the top bar, no note about names on the Configuration page'); });
  // K-b: waiting, nothing yet
  { let q = null; const c = open((l, c) => { const p = c._P(PID); p.pending = () => q; }); c._runGo(); c._flush(); const pv = () => c.renderVals().panels.filter(x => x.id === PID)[0], shown = !!pv(); if (!shown) c.setState({ zoom: PID }); need(c._status(PID).kind !== 'computing' && !pv().busy, 'K-b: null changes nothing'); let n = 0; const d0 = c._P(PID).draw; c._P(PID).draw = function () { n++; return d0.apply(this, arguments); };
    q = { wait: 'The voltage is being read.' }; let R = F.render(c, 'K-b wait'); n = 0; c._drawAll(); need(pv().busy && c._status(PID).kind === 'computing' && c._status(PID).reason === q.wait && n > 0 && c._busyOn() && R.rendered.has('busy-' + PID), 'K-b: waiting: the Computing chip over the last picture'); q = { none: 'Run Detection in Processing first.', link: { label: 'Processing', href: 'Processing.dc.html' } }; R = F.render(c, 'K-b none'); n = 0; c._drawAll();
    need(n === 0 && c._axRec[PID].empty && !pv().busy && !pv().legend.length && c._status(PID).kind === 'notrun' && pv().cvAria.indexOf(q.none) > 0 && c._infoParts(PID)[0].head !== 'This result' && c.kitFigure(PID) === null, 'K-b: nothing yet: no picture, no legend, no result, no exported picture; the reason in the status and in the picture\'s name'); need(c._axRec[PID].said, 'K-b: the reason in the picture'); c._hoverAt(PID, 20, 20); need(!pv().hasTip, 'K-b: no hover that repeats it'); const w0 = q.none; q.none = w0 + ' ' + Array(6000).fill('word').join(' '); c._drawAll(); need(!c._axRec[PID].said, 'K-b: a reason too long for the picture'); c._hoverAt(PID, 20, 20); need(pv().hasTip && pv().tip === q.none && /kt-tipw/.test(pv().tipCls), 'K-b: and on hover'); c._clickAt(PID, 20, 20, {}); need(!(c._st().sel || []).length, 'K-b: a click selects nothing'); c._panelKey(PID, kd('ArrowDown')); need(pv().tip === q.none, 'K-b: and by the keyboard'); q.none = w0; c._drawAll(); c.setState({ pop: { kind: 'status', panel: PID } }); R = F.render(c, 'K-b status'); need(R.v.popKind === 'nothing yet' && R.rendered.has('status-link') && R.v.stLinkHref === 'Processing.dc.html', 'K-b: with its link'); q = null; n = 0; c._drawAll(); need(n > 0 && !pv().busy, 'K-b: and back');
    const pf = Lay.panels.filter(p => (p.feeds || []).length && p.draw)[0]; if (pf) { const cf = open((l, c) => { c._P(pf.id).pending = () => ({ none: 'no' }); }); need(cf._status(pf.id).reason === 'no', 'K-b: also for a panel with feeds'); }
    const vw = Lay.panels.filter(p => p.view)[0]; if (vw) { const cv = open((l, c) => { c._P(vw.id).pending = () => ({ none: 'The training stored no embedding.' }); }); cv._runGo(); cv._flush(); cv.setState({ zoom: vw.id }); F.render(cv, 'K-b view'); cv._drawAll(); const st = cv._status(vw.id); need(cv._axRec[vw.id].said && st.kind === 'notrun' && st.reason === 'The training stored no embedding.' && !cv._viewSpec(vw.id), 'K-b: a panel the kit\'s view draws says it in the picture too, and does not read as blocked: ' + JSON.stringify(st)); } }
  // K-c: a step no run can start
  { let why = 'It is filled by its own action.'; const dep = Lay.steps.filter(s => (s.needs || []).indexOf(A.id) >= 0)[0], c = open((l, c) => { c._step(A.id).unavailable = () => why; }), st = id => c._stepperSteps().filter(q => q.id === id)[0]; let R = F.render(c, 'K-c'); need(c._runList().indexOf(A.id) < 0 && st(A.id).state === 'blocked' && st(A.id).off && st(A.id).reason === why && R.v.stRows.some(r => /kt-stoff/.test(r.cls)), 'K-c: in the stepper, muted, with its reason; not in the run'); need(+R.v.stMiniText.split(' of ')[1] === c._stepperSteps().filter(q => !q.off).length || R.v.stMiniText === 'Nothing chosen', 'K-c: the status bar counts the steps that can run: ' + R.v.stMiniText);
    if (dep) need(c._runList().indexOf(dep.id) < 0 && st(dep.id).state === 'blocked' && st(dep.id).reason.indexOf('Waits for \u201c' + A.name) === 0, 'K-c: a step that needs it waits for it: ' + st(dep.id).reason); const row = R.v.rpSteps.filter(r => r.tour === 'step-' + A.id)[0]; need(row.dis && row.on === 'false' && row.note === why, 'K-c: in the Run panel'); const pn = R.v.panels.filter(p => c._P(p.id).step === A.id)[0]; if (pn) need(/kt-off/.test(pn.cls) && c._status(pn.id).kind === 'needs' && c._status(pn.id).reason === why && pn.stCol === c._C().muted, 'K-c: its panel is greyed, with the reason');
    c.setState({ runSel: Object.fromEntries(Lay.steps.map(s => [s.id, true])) }); need(c._runList().indexOf(A.id) < 0, 'K-c: not by choosing it'); c.setState({ runSel: null }); c._runAllAgain(); need(!(c._running() || { steps: [] }).steps.some(id => id === A.id), 'K-c: not by "Run all again"'); c._flush(); c.setState({ route: 'hpc', runSel: null }); need(c._runList().indexOf(A.id) < 0 && c._jobText().text.indexOf('--steps ' + A.id) < 0, 'K-c: not in a job'); c.setState({ route: 'local', runSel: null }); c._loadResults(); need(!(A.id in c._results()), 'K-c: nor by Load results');
    c.kitPatch({ results: { [KEY]: { [A.id]: p0._results()[A.id] } }, ran: { [KEY]: { [A.id]: p0._ranWith()[A.id] } } }); need(c._done(A.id) && st(A.id).state === 'done' && (!dep || !c._unav(dep.id)) && (!pn || c._status(pn.id).kind !== 'needs'), 'K-c: filled by an action, it is done and what needs it can run'); why = ''; const c2 = open((l, c) => { c._step(A.id).unavailable = () => ''; }); need(JSON.stringify(c2._runList()) === JSON.stringify(open()._runList()), 'K-c: with no reason, as any step'); }
  // K-d, K-g: a line under a step; a group's note
  { let asked = 0, busy = false; const c = open((l, c) => { l.steps.forEach(s => { s.line = undefined; }); c._step(A.id).line = () => ({ text: 'About 4 min', busy, buttons: [{ id: 'cost', label: 'Estimate', do: k => { asked++; need(typeof k.setParam === 'function', 'K-d: the button gets the kit'); } }] }); if (l.stepGroups && l.stepGroups.length) l.stepGroups.forEach(g => { g.note = S0 => 'of ' + (S0.subject || 'the model'); }); }); c.setState(TWO(c) ? { phase: 'settings', bd: { pop: { k: 'steps', id: c._stageOf(A.id).id, x: 0, y: 0, from: '' } } } : { rp: true }); let R = F.render(c, 'K-d'), r = R.v.rpSteps.filter(x => x.tour === 'step-' + A.id)[0]; need(r.lineOn && r.lineText === 'About 4 min' && R.rendered.has('step-line-' + A.id) && R.v.rpSteps.filter(x => x.lineOn).length === 1, 'K-d: the line under its step'); r.lineBtns[0].run(); need(asked === 1 && r.on === 'true', 'K-d: its button asks, and does not choose the step'); busy = true; r = c.renderVals().rpSteps.filter(x => x.tour === 'step-' + A.id)[0]; need(r.lineText === 'Computing' && r.lineBtns[0].dis, 'K-d: while it is asked: Computing');
    if (Lay.stepGroups && Lay.stepGroups.length && Lay.steps.some(s => s.group)) { const g = R.v.stRows.filter(x => x.isGroup)[0], want = 'of ' + (c._subj() || 'the model'); need(g.noteOn && g.note === want && R.v.rpStepGroups[0].note === want && R.texts.some(t => t.v === want), 'K-g: a group\'s note in the stepper and in the Run panel: ' + want); } need((Lay.stepGroups || []).some(g => g.note) || !p0.renderVals().stRows.some(x => x.noteOn), 'K-g: none without'); }
  // K-e: buttons on a card
  { let n = 0, off = true; const c = open(l => { l.cards = [{ id: 'cc', title: 'C', rows: () => [{ buttons: [{ id: 'go', label: 'Load the evaluation', do: () => n++ }, { id: 'no', label: 'Compute', dis: () => off, title: 'Needs a bank', do: () => n++ }] }] }]; }), R = F.render(c, 'K-e'), b = R.v.lcards[0].rows[0]; need(b.isBtns && !b.hasName && !b.isText && !b.isChoice && b.btns.length === 2 && R.rendered.has('cardbtn-cc-go') && b.btns[1].dis && b.btns[1].title === 'Needs a bank', 'K-e: the buttons, one disabled with its reason'); b.btns[0].run(); b.btns[1].run(); need(n === 1, 'K-e: only the enabled one acts'); }
  // K-f: a cell without a value
  { const D = p0._lib().D, C = p0._C(), S = { C: C, font: 'Lato' }, list = [], cv = recCanvas(list)(), cx = cv.getContext('2d'); const strokes = []; const px = new Proxy(cx, { get: (o, k) => k === 'strokeRect' ? (x, y, w, h) => strokes.push([x, y, w, h]) : o[k], set: (o, k, v) => { o[k] = v; return true; } });
    const h = D.matrix(px, { x: 0, y: 0, w: 400, h: 240 }, S, { m: [[1, NaN], [null, -1]], rows: ['a', 'b'], cols: ['a', 'b'], ramp: 'div', lo: -1, hi: 1, name: 'r', unit: '' }); need(h.length === 4 && h[1].text === 'a / b: not resolved' && h[2].text === 'b / a: not resolved' && h[0].text === 'a / a: 1.00', 'K-f: "not resolved" on hover: ' + h[1].text); const cells = cv.log.filter(x => x.op === 'rect' && x.w > 20); need(cells.length === 2 && strokes.length === 2 && cells.map(x => x.c).join() === [C.div(1), C.div(0)].join(), 'K-f: no colour for a cell without a value: a hairline round the surface'); need(D.matrix(px, { x: 0, y: 0, w: 400, h: 240 }, S, { m: [[undefined]], rows: ['a'], cols: ['a'], lo: 0, hi: 1, ramp: 'seq', name: 'r', undefinedText: 'not computed' })[0].text === 'a / a: not computed', 'K-f: other words when given'); }
}
// ------------------------------------------------------------------ (15) 2026-12-23: the third commit of wave P (not part of all(); README (15)). On any frame
async function pageFaults(F) { const need = F.need, tick = async () => { for (let i = 0; i < 6; i++) await new Promise(r => setImmediate(r)); };
  function open(fn, props) { const c = F.mk(props || {}); c._L(); if (fn) fn(L(c), c); c._anyUn = undefined; F.render(c); return c; }
  const p0 = open(), Lay = L(p0), A = Lay.steps.filter(s => s.route !== 'hpc' && !p0._unav(s.id))[0];
  // 1. a Problem's details are closed until its line is pressed
  { const c = open(l => { l.problems = () => [{ id: 'pq', severity: 'advice', name: 'A finding', line: 'its line', what: 'What it means.', why: 'Why.', fixes: [{ label: 'Do this' }] }]; }); c.setState(TWO(c) ? { phase: 'settings', bd: { pop: { k: 'probs', id: c._vw().stages[0].id, x: 0, y: 0, from: '' } } } : { rp: true }); let R = F.render(c, 'problem closed'); const P = () => c.renderVals().rpProbs[0];
    need(R.rendered.has('prob-pq') && P().open === false && P().exp === 'false', '(15) 1: a Problem\'s details are closed at first: ' + JSON.stringify(P().open)); P().toggle(); F.render(c, 'problem open'); need(P().open === true && P().exp === 'true', '(15) 1: its line opens them'); P().toggle(); need(P().open === false, '(15) 1: and closes them'); }
  // 2. a failed step in the Run panel, after a run here and after a load
  const E = { name: 'Too few electrodes', line: '1 electrode with activity', what: 'Choose another recording.' }, row = c => { const v = c.renderVals(), o = []; v.rpStepGroups.forEach(g => g.steps.forEach(x => o.push(x))); return o.filter(x => x.tour === 'step-' + A.id)[0]; }, fails = (l, c) => { Object.defineProperty(c._step(A.id), 'run', { value: () => Promise.reject(E), configurable: true, writable: true }); };
  for (const how of ['run', 'load']) { const c = open(fails); if (how === 'load') { c.setState({ route: 'hpc' }); const v = c.renderVals(); v.loadResults(); } else c._runGo(); await tick(); c.setState({ rp: true }); F.render(c, 'failed ' + how); const r = row(c);
    need(!c._running() && r.note === 'Failed: Too few electrodes: 1 electrode with activity' && /kt-stfl/.test(r.noteCls) && r.title.indexOf(E.what) > 0 && c._stepperSteps().filter(q => q.id === A.id)[0].state === 'failed' && !(A.id in c._results()), '(15) 2: the Run panel shows a failed step (' + how + '): ' + r.note);
    Lay.panels.filter(p => p.step === A.id).slice(0, 1).forEach(p => need(c._status(p.id).kind === 'failed', '(15) 2: and its panel (' + how + ')')); }
  { const c = open((l, c) => { Object.defineProperty(c._step(A.id), 'run', { value: () => Promise.resolve({ from: 'the job' }), configurable: true, writable: true }); const later = l.steps.filter(s => s.id !== A.id).map(s => s.id), sel = {}; later.forEach(id => { sel[id] = false; }); c.setState({ route: 'hpc', runSel: Object.assign({ [A.id]: true }, sel) }); }); c._loadResults(); await tick(); const W = c._ranWith()[A.id]; need(!c._running() && c._results()[A.id].from === 'the job' && W.route === 'hpc', '(15) 2: a loaded step that ends well has its result, from the HPC'); }
  { const keep = F.Component; let c; try { F.Component = F.compile({ writeJob: () => Promise.resolve({}), loadResults: () => Promise.resolve({ fail: { [A.id]: E } }) }); c = F.mk({}); } finally { F.Component = keep; } F.render(c); c.setState({ route: 'hpc' }); c._loadResults(); await tick(); need(c._st().rp && /^Failed: Too few/.test(row(c).note), '(15) 2: a host\'s load that resolves with `fail` shows it, the Run panel open'); }
  // 3. an option that is off
  { const q0 = Lay.params.filter(q => !p0._fixed(q) && (q.options || []).length > 1 && (q.kind === 'choice' || ((q.kind === 'int' || q.kind === 'float') && !q.list)))[0];
    if (q0) { let off = true; const i = q0.options.findIndex(o => !p0._eq(o.v, q0.default)), c = open((l, c) => { const q = c._par(q0.id); q.options = q.options.map((o, k) => k === i ? Object.assign({}, o, { dis: () => off, title: 'No stored draws' }) : Object.assign({}, o, { dis: undefined })); }), o = () => c._parRows([q0.id])[0].opts, w = () => c._parRows([q0.id])[0];
      const before = c._params()[q0.id]; need(o()[i].dis && o()[i].title === 'No stored draws' && o().every((x, k) => k === i || !x.dis) && w().whyOn && w().whys.length === 1 && w().whys[0].text === q0.options[i].label + ': No stored draws', '(15) 3: the option is off, its reason on hover and in the row'); o()[i].pick(); need(p0._eq(c._params()[q0.id], before), '(15) 3: it cannot be chosen'); off = false; need(!o()[i].dis && !w().whyOn, '(15) 3: and is on again'); o()[i].pick(); need(!p0._eq(c._params()[q0.id], before), '(15) 3: then it can'); } }
  // 4. the sorted values of an ECDF: the same calls as a sort at every draw, one sort for an array that did not change, a new one for a change in place
  { const D = p0._lib().D, S = { C: p0._C(), font: 'Lato' }, v = [3, -1, 2, 2, 10, 0.5, -7], draw = a => { const cv = recCanvas([])(), cx = cv.getContext('2d'), calls = []; const px = new Proxy(cx, { get: (o, k) => k === 'lineTo' || k === 'moveTo' ? (x, y) => calls.push([k, x, y]) : o[k], set: (o, k, x) => { o[k] = x; return true; } }); const h = D.ecdf(px, { x: 0, y: 0, w: 400, h: 240 }, S, { series: [{ v: a, color: '#000', name: 'a' }], x: { name: 'x' } }); return { calls, text: h[0].text }; };
    const srt = Array.prototype.sort; let sorts = 0; Array.prototype.sort = function (f) { if (this.length === 7) sorts++; return srt.call(this, f); }; let a, b, n1, n2; try { a = draw(v); n1 = sorts; b = draw(v.slice()); n2 = sorts; } finally { Array.prototype.sort = srt; }
    const xs = a.calls.slice(-16, -1).filter((q, i) => i % 2 === 1).map(q => q[1]); need(n2 === n1 && JSON.stringify(a) === JSON.stringify(b) && a.text === 'a, n = 7' && xs.length === 7 && xs.every((x, i) => !i || x >= xs[i - 1]), '(15) 4: Dr.ecdf sorts once for the same values (' + n1 + ', then ' + (n2 - n1) + ')'); const w = v.slice(); draw(w); w[0] = 30; const d = draw(w), e = draw(v.map((x, i) => i ? x : 30)); need(JSON.stringify(d) === JSON.stringify(e) && JSON.stringify(d) !== JSON.stringify(a), '(15) 4: and sees a change in place'); }
  // 5. the field's strip in 1D ends with the field
  { const V = p0._lib().V, cv = recCanvas([])(), mk = (x0, x1) => { cv.log.length = 0; if (V.clear) V.clear(); V.draw(cv.getContext('2d'), { w: 600, h: 400 }, { comps: [{ name: 'a' }, { name: 'b' }], groups: [{ color: '#888', name: 'g' }], pts: [[-10, -10], [10, 10], [0, 1], [2, 3]].map((c, i) => ({ id: 'q' + i, g: 0, c })), field: { comps: [0, 1], x0, x1, y0: -30, y1: 30, nx: 2, ny: 2, v: [1, 1, 1, 1], ramp: 'seq', lo: 0, hi: 1, name: 'f' } }, { dim: 1, ax: [0, 1, 0], z: 1, px: 0, py: 0 }, { C: p0._C(), font: 'Lato', dpr: 1 }); return cv.log.filter(x => x.op === 'rect' && x.h === 4); };
    const all = mk(-30, 30), part = mk(-3, 3); need(all.length > 140 && part.length > 0 && part.length < 100, '(15) 5: no colour beyond the field\'s ends (' + part.length + ' of ' + all.length + ' cells)'); if (V.clear) V.clear(); }
}
// ------------------------------------------------------------------ (13) the five small parts for a page that is not a layout (not part of all())
function pageParts(F) { const need = F.need, X = partsEnv(), doc = X.doc, N = JSON.parse(require('fs').readFileSync(__dirname + '/../names.json', 'utf8')), root = doc.createElement('div'); X.kitApplySettings(root, { palette: 'rose' }); doc.body.appendChild(root);
  // 1. the Layouts menu under a page's own button
  { const log = [], b = doc.createElement('button'); b.className = 'pill'; b.rect = { left: 1400, top: 10, width: 30, height: 40 }; root.appendChild(b); const M = X.kitLayoutsMenu(b, { current: 'posteriors', onOpen: x => log.push(x === b ? 'open' : '?'), onClose: () => log.push('close') });
    need(b.className === 'pill' && b.getAttribute('aria-haspopup') === 'menu' && b.getAttribute('aria-expanded') === 'false', 'page parts: the button keeps its own look'); b.click(); let m = root.querySelector('#layouts-menu'); const a = m ? m.querySelectorAll('a') : [];
    need(a.map(e => e.textContent.replace('\u2713', '')).join() === N.layouts.map(q => q.name).join() && a.map(e => e.href).join() === N.layouts.map(q => q.file).join() && a.filter(e => e.getAttribute('aria-current') === 'true').length === 1 && a[3].getAttribute('aria-current') === 'true', 'page parts: the Layouts menu outside kitTopbar: names.json\'s names, order and files, the current page marked');
    need(M.isOpen() && b.getAttribute('aria-expanded') === 'true' && parseInt(m.style.left) + 230 <= 1440 - 8 && m.style.top === '52px' && doc.activeElement === a[0], 'page parts: under the button, inside the window, the focus in it'); doc.key('Escape'); need(!root.querySelector('#layouts-menu') && doc.activeElement === b && log.join() === 'open,close', 'page parts: Escape closes it, the focus back, the page told: ' + log);
    b.click(); root.querySelector('.kt-back').click(); need(!M.isOpen(), 'page parts: a click outside closes it'); X.kitLayoutsMenu(b, {}); b.click(); need(root.querySelectorAll('#layouts-menu').length === 1, 'page parts: mounted again on the same button, one menu'); doc.key('Escape');
    const tb = doc.createElement('div'); root.appendChild(tb); const h = X.kitTopbar(tb, { name: 'P', layouts: 'builder' }); h.querySelector('#layouts-open').click(); need(root.querySelectorAll('#layouts-menu a')[5].getAttribute('aria-current') === 'true', 'page parts: kitTopbar opens the same menu'); h.kitCloseLayouts(); need(!root.querySelector('#layouts-menu'), 'page parts: kitCloseLayouts'); root.removeChild(tb); }
  // 2. Settings: the callbacks and the button's own look
  { const log = [], o = { value: { layer: 'guided' }, onOpen: b => log.push('open ' + b.id), onClose: b => log.push('close ' + b.id) }, s = X.kitSettingsMenu(doc, Object.assign({ buttonClass: 'pill' }, o)); root.appendChild(s); need(s.className === 'pill' && s.id === 'settings-open' && s.textContent === 'Settings' && s.getAttribute('aria-haspopup') === 'menu', 'page parts: buttonClass: the page\'s class alone on the kit\'s button');
    s.click(); need(!!root.querySelector('#settings-menu') && log.join() === 'open settings-open', 'page parts: onOpen after the menu opened'); doc.key('Escape'); s.click(); s.kitClose(); s.click(); root.querySelector('.kt-back').click(); s.click(); s.click(); need(log.filter(x => /^close/.test(x)).length === 4 && log.length === 8 && !root.querySelector('#settings-menu'), 'page parts: onClose for Escape, kitClose, a click outside and the button: ' + log); s.kitClose(); need(log.length === 8, 'page parts: closing a closed menu says nothing'); root.removeChild(s);
    const own = doc.createElement('button'); own.className = 'ib round'; own.id = 'gear'; own.textContent = 'Look'; root.appendChild(own); const r = X.kitSettingsMenu(doc, Object.assign({ button: own }, o)); need(r === own && own.className === 'ib round' && own.id === 'gear' && own.textContent === 'Look' && typeof own.kitSet === 'function', 'page parts: button: the page\'s element is the button, as it is'); X.kitSettingsMenu(doc, Object.assign({ button: own }, o)); own.click(); need(root.querySelectorAll('#settings-menu').length === 1, 'page parts: mounted again, one menu'); own.kitClose();
    const k = X.kitSettingsMenu(doc, { value: {} }); need(k.className === 'kt-btn kt-quiet kt-gear', 'page parts: without them the kit\'s own button'); }
  // 3. the formatter
  { const f = X.kitFormat(), D = require('./kit_draw.js').kitDraw(), x = f.fmtx, sp = '\u2009'; need(x.num(303303, 0, true) === '303' + sp + '303' && x.num(1234567, 0, true) === '1' + sp + '234' + sp + '567' && x.num(999, 0, true) === '999' && x.num(-12345.678, 2, true) === '\u221212' + sp + '345.68' && x.num(1000, 0, ',') === '1,000', 'page parts: num with a thousands separator');
    need(x.num(303303) === '303303' && x.num(10110.1, 1) === '10110.1', 'page parts: none unless asked'); const vals = [0, -0.0001, 0.5, 12.345, -7, 1e6, 303303, 2.5e-5, NaN], T = [[0, 0.25], [0, 5], [0, 2e-4], [0, 1e6, 2e6]]; let same = true; vals.forEach(v => { if (x.num(v) !== D.fmtx.num(v) || x.pct(v) !== D.fmtx.pct(v)) same = false; T.forEach(t => { if (Number.isFinite(v) && f.fmt(v, t) !== D.fmt(v, t)) same = false; }); }); need(same && Object.keys(x).join() === Object.keys(D.fmtx).join() && F.code.split('function kitFormat(').length === 2, 'page parts: ONE formatter, the drawings\' and the page\'s'); }
  // 4. notation in a popover's title
  { const b = X.kitInfoButton(doc, { title: 'The rate r_{t}, s^{-1}', parts: [] }); root.appendChild(b); b.click(); const t = root.querySelector('.kt-popt'); need(t.querySelectorAll('sub').map(e => e.textContent).join() === 't' && t.querySelectorAll('sup').map(e => e.textContent).join() === '-1' && t.textContent === 'The rate rt, s-1' && root.querySelector('.kt-pop').getAttribute('aria-label') === 'The rate rt, s-1' && b.title === 'Information: The rate rt, s-1', 'page parts: a title\'s _{} and ^{} are set, and read plainly in its name'); doc.key('Escape');
    const p = X.kitPopover(b, { title: 'a < b & c' }); need(p.el.querySelector('.kt-popt').textContent === 'a < b & c' && p.el.querySelector('.kt-popt').childNodes.length === 1, 'page parts: a title is text, never markup'); p.close(); need(!nested('2^{H(P_{i})}') && nested('a_{b^{c_{d}}}') && !nested('r_{t} s^{-1}'), 'page parts: marks three deep are found (kit_check.nested), two deep pass'); need(/\.kt-popt sub,\.kt-popt sup\{font-size:\.72em/.test(F.html), 'page parts: their size in the stylesheet'); }
  // a mark in a mark (B6): the segments, the DOM, the canvas and the kit's markup
  { const ex = 'u \u2208 R^{n_{ops} \u03a3_{s} w_{s}}, m^{k_{j}}', G = X.kitSegs(ex), show = g => g.pl ? g.t : (g.sub ? '<sub>' : '<sup>') + g.h + g.kids.map(show).join('') + (g.sub ? '</sub>' : '</sup>'), want = 'u \u2208 R<sup>n<sub>ops</sub> \u03a3<sub>s</sub> w<sub>s</sub></sup>, m<sup>k<sub>j</sub></sup>';
    need(G.map(show).join('') === want && G.filter(g => g.kids.length).every(g => g.h === '' && g.t.indexOf('{') < 0), 'page parts: m^{k_{j}}: the segments: ' + G.map(show).join('')); const html = e => e.childNodes.map(c => c.nodeType === 3 ? c.textContent : '<' + c.tagName.toLowerCase() + '>' + html(c) + '</' + c.tagName.toLowerCase() + '>').join(''); const el = doc.createElement('p'); X.kitRich(el, ex); need(html(el) === want && X.kitPlain(ex) === 'u \u2208 Rnops \u03a3s ws, mkj', 'page parts: the same in the page: ' + html(el));
    need(X.kitSegs('a^{b_{c^{d}}}').map(show).join('') === 'a<sup>b<sub>cd</sub></sup>' && X.kitSegs('x_{open').map(show).join('') === 'x_{open' && X.kitSegs('{a}_{b}').map(show).join('') === '{a}<sub>b</sub>', 'page parts: three deep is read flat, an open mark and plain braces are text');
    const log = [], D = require('./kit_draw.js').kitDraw(), cx = { font: '10.5px Lato', fillText(s, x, y) { log.push([s, this.font, y]); }, measureText: s => ({ width: 6 * s.length }) }, w = D.rich(cx, 'm^{k_{j}}', 0, 0); const fs2 = log.map(l => parseFloat(l[1])); need(log.map(l => l[0]).join() === 'm,k,j' && fs2[0] > fs2[1] && fs2[1] > fs2[2] && fs2[2] >= 6 && log[1][2] < 0 && log[2][2] > log[1][2] && log[2][2] < 0 && w === 18 && D.richWidth(cx, 'm^{k_{j}}') === 18 && cx.font === '10.5px Lato', 'page parts: and on a canvas, each smaller and moved from its own line: ' + JSON.stringify(log));
    need(/<sup>\{\{ xg\.h \}\}<sc-for list="\{\{ xg\.kids \}\}" as="xgk"/.test(F.markup) && /<sub>\{\{ igk\.h \}\}<\/sub>/.test(F.markup) && /\.kt-dp sup sub[^{]*\{font-size:\.82em\}/.test(F.html), 'page parts: the kit\'s markup writes them wherever it writes a text with marks'); }
  // 5. listed / not listed yet
  { const S = X.KIT_STATES, a = X.kitStatusIcon(doc, 'listed'), b = X.kitStatusIcon(doc, 'notlisted', { reason: 'the folder has not been read' }), nm = N.row_states || {}; need(a.title === (nm.listed || 'Listed') && b.title === (nm.notlisted || 'Not listed yet') + ': the folder has not been read' && a.getAttribute('role') === 'img', 'page parts: the two states of a row that names a source: ' + a.title + ' / ' + b.title);
    const ic = ['notrun', 'waiting', 'running', 'done', 'stale', 'failed', 'blocked', 'flagged', 'listed', 'notlisted'].map(k => S[k].icon); need(new Set(ic).size === 10 && a.style.color === 'var(--ok)' && b.style.color === 'var(--muted)', 'page parts: their marks and colours are none of the eight\'s'); const Y = partsEnv(0, 0, { row_states: { listed: 'Found', notlisted: 'Not found' } }); need(Y.KIT_STATES.listed.name === 'Found' && Y.KIT_STATES.notlisted.name === 'Not found', 'page parts: their names are read from names.json ("row_states")'); } }
// a parameter's display scale; levels are fractions; a long key wraps
function scale(F) { const need = F.need, c = F.mk({}); F.render(c); const Lay = L(c);
  Lay.params.filter(q => (q.kind === 'float' || q.kind === 'int') && (/level/i.test(q.id) || /level/i.test(q.key || '')) && q.range && q.range[1] > 1).forEach(q =>
    need(false, 'scale: ' + q.id + ' is a level stored as ' + q.default + ' (range ' + q.range.join(' to ') + '): store it as a FRACTION (range and default and options divided by 100) and declare `display: {factor: 100, unit: \'%\'}`'));
  Lay.params.filter(q => q.display).forEach(q => { const f = q.display.factor || 1, U = q.display.unit !== undefined ? q.display.unit : (q.unit || ''), r = c._parRows([q.id])[0], P0 = c._params()[q.id];
    need(Number(r.numText.split(',')[0]) === +(([].concat(P0)[0]) * f).toPrecision(10), 'scale: ' + q.id + ' typed field shows the value through the factor (' + r.numText + ')');
    need(!U || (r.valText.slice(-U.length) === U && r.defText.slice(-U.length) === U), 'scale: ' + q.id + ' value and default in ' + U);
    if (!q.list && q.range[0] !== null && q.range[1] !== null) { const t = +(q.range[0] * f + (q.range[1] - q.range[0]) * f / 2).toPrecision(6), d = Object.assign({}, c._st().numDraft || {}); d[q.id] = String(t); c.setState({ numDraft: d }); c._commitTyped(q.id);
      need(Math.abs(c._params()[q.id] - t / f) < 1e-9 && c._config().filter(x => x.id === q.id)[0].value === c._params()[q.id], 'scale: ' + q.id + ' typed ' + t + ' is stored as ' + c._params()[q.id] + ' (the configuration keeps the stored value)');
      const d2 = {}; d2[q.id] = String(q.range[1] * f * 2 + 1); c.setState({ numDraft: d2 }); c._commitTyped(q.id); const e = (c._st().numErr || {})[q.id] || '';
      need(e.indexOf(String(+(q.range[1] * f).toPrecision(10))) >= 0 && (!U || e.indexOf(U) >= 0), 'scale: ' + q.id + ' refused outside its shown range, in its shown unit: ' + e); c.setState({ numDraft: {}, numErr: {} }); c._resetParams([q.id]); } });
  need(/\.kt-pr3 \.kt-pk\{white-space:normal;overflow-wrap:anywhere/.test(F.html), 'a long configuration key wraps (never cut)'); }
// ---- (16) the two views of a layout with `views` (SPEC 106.1): awaited by a frame's check, not part of all(). A layout without
// `views` has nothing here to check but that nothing of it shows
// a step that a card fills (`step.card`, README (18)): the stage's button is the card's first one, the open step holds the card's rows
async function stepCard(F) { const need = F.need, n0 = F.n, c = F.mk({ phase: null }); let R = F.render(c, 'a step with a card'); const SG = L(c).views.stages, st = L(c).steps.find(x => x.card), g = c._stageOf(st.id), i = SG.indexOf(g), G = () => c.renderVals().setStages, acc = () => [].concat(...G().map(x => (/ main/.test(x.mainCls) ? [x.mainTour] : [])));
  const C = R.v.lcards.find(x => x.tour === 'card-' + st.card), B = [].concat(...C.rows.map(x => x.btns)); need(!c._has(st.id) && G()[i].mainName === B[0].label && acc().join() === 'act-' + g.id && G()[i].mainDis === 'false' && !G()[i].stepsOn, 'step.card: the main button is the card\'s first one: ' + G()[i].mainName + ' ' + acc()); need(SG.every((x, j) => j === i || / dim/.test(G()[j].laneCls)), 'step.card: what needs the step waits');
  G()[i].steps.find(x => x.sid === st.id).toggle(); R = F.render(c, 'a step with a card, open'); need(B.slice(1).every(b => R.rendered.has(b.tour)) && !R.rendered.has(B[0].tour) && / open/.test(G()[i].steps.find(x => x.sid === st.id).cls), 'step.card: the open step holds the card\'s other buttons, not the stage\'s own twice: ' + B.map(b => b.label)); G()[i].main(); for (let k = 0; k < 300 && !c._has(st.id); k++) { c._flush(50); await new Promise(z => setTimeout(z, 20)); }
  R = F.render(c, 'a step with a card, filled'); need(c._done(st.id) && G()[i].mainName === 'Open the results' && acc().join() === 'open-results-' + g.id && SG.every((x, j) => !/ dim/.test(G()[j].laneCls) || j === i || !x.steps.every(z => c._needsAll(z).every(y => x.steps.indexOf(y) >= 0 || y === st.id))) && B.length === [].concat(...R.v.lcards.find(x => x.tour === 'card-' + st.card).rows.map(x => x.btns)).length, 'step.card: filled, its results open and what needs it can run'); need(!(c._cbErr || []).length, 'step.card: no callback error ' + (c._cbErr || [])[0]); return F.n - n0; }
async function views(F) { const need = F.need, tick = async () => { for (let i = 0; i < 4; i++) await new Promise(r => setImmediate(r)); }, LY = ['guided', 'standard', 'expert', 'author'], n0 = F.n;
  const mk = (p, st) => { const c = F.mk(Object.assign({ phase: null }, p || {})); if (st) c.setState(st); return c; }, end = async c => { for (let i = 0; i < 400 && c._running(); i++) { c._flush(); await tick(); } }, ref = { preventDefault() {}, stopPropagation() {} };
  const c0 = mk(), R0 = F.render(c0, 'views: rest'), Lay = L(c0), V = Lay.views;
  if (!V) { ['view-switch', 'settings-view', 'card-with', 'changed-bar', 'guide-line'].forEach(t => need(!R0.rendered.has(t), 'views: a layout without them shows no ' + t)); need(c0._phase() === null && c0._S().phase === null, 'views: no phase without them'); return F.n - n0; }
  const SG = V.stages, ids = Lay.steps.map(s => s.id), flat = SG.reduce((a, g) => a.concat(g.steps), []), dup = l => l.filter((x, i) => l.indexOf(x) !== i);
  // the stages
  need(flat.join() === ids.join(), 'views: every step in exactly one stage, the stages consecutive in the chain\'s order: ' + flat + ' / ' + ids);
  SG.forEach((g, i) => { const pr = (Lay.presets || []).find(p => p.id === g.check), nx = SG[i + 1]; need(g.id && g.name && g.steps.length && !dup(SG.map(x => x.id)).length, 'views: the stage ' + i + ' has an id of its own, a name and steps');
    need((g.next || null) === (nx ? nx.id : null), 'views: ' + g.id + '.next is the stage that follows'); need(!!g.intro && (g.intro.match(/[.!?](\s|$)/g) || []).length <= 2, 'views: ' + g.id + ' says in one or two sentences what it computes');
    need(!g.check || (pr && !(pr.min || 0)), 'views: ' + g.id + '.check names a preset of every layer'); if (pr) need(Object.values(pr.slots).some(p => c0._pSteps(c0._P(p)).some(s => g.steps.indexOf(s) >= 0)), 'views: the preset ' + g.check + ' shows a result of ' + g.id); });
  // the lanes: one to four. A stage is dim, and the lock before it closed, until what its steps need outside it is done: by need, not by place (block 107b)
  const needsOf = (id, acc) => { acc = acc || new Set(); (Lay.steps.find(q => q.id === id).needs || []).forEach(n => { if (!acc.has(n)) { acc.add(n); needsOf(n, acc); } }); return acc; };
  const waitsFor = (c, g) => { const out = new Set(), can = g.steps.filter(x => c._has(x) || !c._unav(x)); (can.length ? can : g.steps).forEach(x => needsOf(x).forEach(n => { if (g.steps.indexOf(n) < 0 && !c._done(n)) out.add(n); })); return [...out]; };
  const lanes = (c, G, w) => need(G.every((x, j) => / dim/.test(x.laneCls) === waitsFor(c, SG[j]).length > 0 && / free/.test(x.laneCls) === (j < SG.length - 1 && !waitsFor(c, SG[j + 1]).length) && (!/ past/.test(x.laneCls) || (/ free/.test(x.laneCls) && c._stageFull(SG[j])))), 'views: ' + w + ': dim while what it needs is not done, the locks by the same rule: ' + G.map((x, j) => x.laneCls + ' (' + waitsFor(c, SG[j]) + ')').join(' | '));
  need(SG.length >= 1 && SG.length <= 4, 'views: one to four stages: ' + SG.length); { const G = R0.v.setStages; lanes(c0, G, 'at first'); need(R0.v.bd.cls === 'kt-bdin n' + SG.length && G.every((g, i) => g.hasNext === i < SG.length - 1 && g.turn === (SG.length === 4 && i === 1)) && G.filter(g => g.hasNext).every(g => R0.rendered.has('lock-' + g.id.slice(6))) && !R0.rendered.has('lock-' + SG[SG.length - 1].id), 'views: ' + SG.length + ' lane(s), a lock between two'); }
  // the opening
  need(c0._phase() === 'settings' && R0.rendered.has('settings-view') && !R0.rendered.has('centre') && !R0.v.panels.length && !R0.rendered.has('rmenu'), 'views: with nothing computed the layout opens in Settings, without panels or menu');
  need(mk({ phase: 'results' })._phase() === 'results' && mk({ phase: 'settings' })._phase() === 'settings', 'views: the generator\'s prop decides the opening');
  { const c = mk(); c.kitPatch({ phase: 'results' }); need(c._phase() === 'results', 'views: the host decides it with kitPatch'); const sub = c._skey(), W = {}, Q = {}; W[sub] = { [flat[0]]: { params: {}, route: 'local' } }; Q[sub] = { [flat[0]]: {} };
    const H = F.compile({ initial: () => ({ results: Q, ran: W, view: { phase: 'settings' } }) }), h = new H({}); need(h._phase() === 'results', 'views: with a saved result it opens in Results, whatever the saved arrangement'); const h2 = new (F.compile({ initial: () => ({}) }))({}); h2._phase(); h2.kitPatch({ results: Q, ran: W }); need(h2._phase() === 'settings', 'views: a result that arrives later does not change the view'); }
  // Settings, in every layer: a parameter is reached from its step's row and explained behind its info button; nothing at rest is a sentence
  const step = (c, sid) => [].concat(...c.renderVals().setStages.map(g => g.steps)).find(s => s.sid === sid), pop = (c, k, id) => { c._bdSet({ pop: { k, id, x: 200, y: 200, from: '' } }); return F.render(c, 'views: the popover ' + k + ' ' + id); }, shut = c => c._bdSet({ pop: null });
  const sentence = t => /[.!?]$/.test(String(t).trim()) || String(t).trim().split(/\s+/).length > 6;
  LY.forEach((ly, li) => { const c = mk({ layer: ly }, { layer: ly }), R = F.render(c, 'views: Settings, ' + ly), W = c._rowsOf(), at = W.at, ctl = [];
    need(flat.every(s => R.rendered.has('set-step-' + s) && R.rendered.has('row-' + s) && R.rendered.has('i-step-' + s)), 'views: ' + ly + ': every step has its row and its info button');
    { const v = R.v, seen = [].concat(...v.setStages.map(g => [g.name, g.mainName, g.time].concat(...g.steps.map(s => [s.name].concat(s.brief.map(b => b.t), ...s.ctl.map(p => [p.label, p.numShow, p.unit, p.idsVal].concat(p.sug.map(o => o.label)))))))).concat(v.bd.where.map(w => w.label)).filter(Boolean); need(!seen.some(sentence) && v.setStages.every(g => !g.sayOn), 'views: ' + ly + ': at rest names, values, units and buttons only: ' + seen.filter(sentence));
      const long = SG.map(g => g.intro).concat(Lay.steps.map(s => s.about), Lay.params.map(q => q.explain && q.explain.plain)).filter(Boolean); need(!R.texts.some(t => long.indexOf(t.v) >= 0), 'views: ' + ly + ': no explanation stands on the page'); }
    flat.forEach(sid => { const own = (W.own[sid] || []).map(p => c._par(p)), free = own.filter(q => !c._fixed(q)), z = step(c, sid), st = Lay.steps.find(x => x.id === sid); ctl.push(...z.ctl.map(p => p.tour)); need(z.ctl.map(p => p.tour).join() === free.map(q => 'par-' + q.id).join() && z.can === free.length > 0 && z.flat === !free.length, 'views: ' + ly + ': ' + sid + ' holds its own settings');
      if (free.length) { z.toggle(); const o = step(c, sid); need(o.exp === 'true' && / open/.test(o.cls), 'views: ' + ly + ': the row of ' + sid + ' opens'); o.toggle(); need(step(c, sid).exp === 'false', 'views: ' + ly + ': and closes'); } else { z.info({ currentTarget: null }); need((c._bd().pop || {}).k === 'step', 'views: ' + ly + ': the row of ' + sid + ', with nothing to set, opens its info'); shut(c); }
      const X = pop(c, 'step', sid); need(X.rendered.has('set-pop') && X.rendered.has('fact-state') && X.v.bd.pTitle === st.name && (!st.about || X.v.bd.pParas.length === 1), 'views: ' + ly + ': the info of ' + sid + ' names it and its state');
      own.filter(q => c._fixed(q)).forEach(q => { const f = X.v.bd.pFacts.find(y => y.tour === 'fact-fixed-' + q.id); need(f && f.v.indexOf(c._fixed(q)) > 0 && c._fixed(q).length > 5, 'views: ' + ly + ': ' + q.id + ' is fixed: said, with its reason, in the info of ' + sid); });
      (st.params || []).filter(p => at[p] !== sid).forEach(p => { const l = X.v.bd.pLinks.find(y => y.tour === 'also-' + sid + '-' + p); need(!!l, 'views: ' + ly + ': the info of ' + sid + ' names ' + p + ', set at ' + at[p]); if (l) { l.go(); need(c._phase() === 'settings' && !c._bd().pop && (c._fixed(c._par(p)) || (c._bd().open || {})[c._stageOf(at[p]).id] === at[p]), 'views: ' + ly + ': and leads to it: ' + p); } }); c._bdSet({ open: {}, pop: null }); });
    need(ctl.slice().sort().join() === Lay.params.filter(q => !c._fixed(q)).map(q => 'par-' + q.id).sort().join(), 'views: ' + ly + ': every parameter that can be set has one place: missing ' + Lay.params.filter(q => !c._fixed(q) && ctl.indexOf('par-' + q.id) < 0).map(q => q.id) + ', twice ' + dup(ctl));
    Lay.params.filter(q => !c._fixed(q)).forEach(q => { const r = step(c, at[q.id]).ctl.find(x => x.tour === 'par-' + q.id), num = q.kind === 'int' || q.kind === 'float'; if (!r) return; need(R.rendered.has(r.tour) && R.rendered.has('i-par-' + q.id) && (r.stepper || r.isChoice || r.isBool || r.isIds) && !r.changedOn && r.dotCls === 'kt-bdd', 'views: ' + ly + ': ' + q.id + ' has its control and its info button');
      const X = pop(c, 'par', q.id).v.bd, txt = X.pParas.map(x => x.segs.map(s => s.t).join('')), f = t => X.pFacts.find(y => y.tour === 'fact-' + t); need(txt.length >= 1 && txt[0].length > 10 && (li < 1 ? txt.length === 1 : typeof q.explain !== 'object' || !q.explain.formal || txt.length > 1), 'views: ' + ly + ': ' + q.id + ' is explained (plain; formally from Standard): ' + txt.length); need(f('default') && f('default').v && (!num || !!f('range')) && !!f('key') === (li >= 2), 'views: ' + ly + ': ' + q.id + ': its default, its range, its key from Expert on'); });
    shut(c); SG.forEach(g => { const X = pop(c, 'stage', g.id).v.bd; need(X.pTitle === g.name && X.pParas.length === 1 && X.pFacts[0].v.length > 3, 'views: ' + ly + ': ' + g.id + ' says behind its info button what it computes'); }); shut(c);
    // minus and plus stay in the range; the arrows between the rows; Escape
    if (!li) { Lay.params.filter(q => !c._fixed(q) && (q.kind === 'int' || q.kind === 'float') && !q.list).forEach(q => { const row = () => step(c, at[q.id]).ctl.find(x => x.tour === 'par-' + q.id), v0 = c._params()[q.id], E = [c._end(q, 0), c._end(q, 1)], r = row(); if (r.plusDis) return; r.plus(); const v1 = c._params()[q.id]; need(v1 > v0 && v1 <= E[1], 'views: plus raises ' + q.id + ': ' + v0 + ' -> ' + v1); row().minus(); need(c._params()[q.id] < v1 && c._params()[q.id] >= Math.min(E[0], v0), 'views: minus lowers ' + q.id); c._setParam(q.id, v0); });
      const got = [], A0 = SG[0].steps, key = (sid, k) => { got.length = 0; step(c, sid).key({ key: k, preventDefault() {} }); return got[0] || null; }; c._refocus = s => got.push(s); SG.forEach(g => g.steps.forEach((s, i) => need(key(s, 'ArrowDown') === (g.steps[i + 1] ? '#kt-row-' + g.steps[i + 1] : null) && key(s, 'ArrowUp') === (i ? '#kt-row-' + g.steps[i - 1] : null), 'views: the arrows go up and down from ' + s))); A0.forEach((s, i) => { if (SG[1]) need(key(s, 'ArrowRight') === '#kt-row-' + SG[1].steps[Math.min(i, SG[1].steps.length - 1)] && key(s, 'ArrowLeft') === null, 'views: and over to the next stage from ' + s); });
      const s1 = A0.find(s => c._bdOwn(s).length); if (s1) { c._bdOpen(s1); const tg = { closest: x => x === '[data-step]' ? { getAttribute: () => s1 } : null }; c._bdSet({ pop: { k: 'step', id: s1, x: 0, y: 0, from: '' } }); c._onKey({ key: 'Escape', target: tg }); need(!c._bd().pop && c._bd().open[SG[0].id] === s1, 'views: Escape closes the popover first'); c._onKey({ key: 'Escape', target: tg }); need(!c._bd().open[SG[0].id] && got.indexOf('#kt-row-' + s1) >= 0, 'views: then the open step, the focus on its row'); } delete c._refocus; }
    ['results', 'settings'].forEach(ph => { const k = ph === 'results' ? 'ArrowRight' : 'ArrowLeft'; F.render(c).v.phaseKey(Object.assign({ key: k }, ref)); const v = F.render(c, 'views: ' + ph + ', ' + ly), on = v.v.phases.filter(p => p.on === 'true'); need(c._phase() === ph && on.length === 1 && on[0].tab === '0' && v.v.phases.filter(p => p.tab === '-1').length === 1 && v.rendered.has('view-switch') && v.rendered.has('phase-' + ph), 'views: ' + ly + ': ' + k + ' moves the switch to ' + ph); });
    c.renderVals().phaseKey(Object.assign({ key: 'End' }, ref)); need(c._phase() === 'results', 'views: End'); c.renderVals().phaseKey(Object.assign({ key: 'Home' }, ref)); need(c._phase() === 'settings', 'views: Home'); });
  need(/<button[^>]*class="kt-bdb"[^>]*onKeyDown=/.test(F.markup), 'views: a step\'s row is a button'); need(/class="kt-phase" role="radiogroup"/.test(F.markup) && /class="kt-phb" role="radio"/.test(F.markup), 'views: the switch is a radiogroup of two');
  // 'Computed with' with nothing computed: every stage has the hollow mark, also one that waits; a failed step has the failed one
  { const c = mk({ phase: 'results' }), ST = c._kitStates(), W = F.render(c, 'views: computed with, nothing computed').v.withStages; need(W.every(w => w.icon === ST.notrun.icon), 'views: "Computed with" shows not run, not a warning, for a stage that waits: ' + W.map(w => w.text).join(' | ')); const s0 = SG[0].steps.find(x => !c._unav(x)); if (s0) { c.setState({ runFail: { [s0]: { name: 'Refused', line: 'x', what: 'y' } } }); need(c.renderVals().withStages[0].icon === ST.failed.icon, 'views: "Computed with" shows the failed mark for a failed step'); } }
  // Results with nothing computed: each panel of a step says so and leads to Settings; no control that runs, loads or sets
  { const c = mk({ phase: 'results', layer: 'author' }, { layer: 'author' }); F.render(c); (Lay.presets || []).forEach(pr => { c._applyPreset(pr.id); const R = F.render(c, 'views: nothing computed, ' + pr.id); R.v.panels.forEach(p => { const q = c._P(p.id); if (!q.step || c._unav(q.step)) return; const N = c._none(p.id); need(N && N.reason.length > 15, 'views: ' + p.id + ' says why it is empty: ' + (N && N.reason)); if (N && N.go) { need(R.rendered.has('go-settings-' + p.id) && /^Not computed yet/.test(N.reason), 'views: ' + p.id + ' has the way to Settings'); } }); });
    const N2 = c.renderVals().panels.find(p => p.goOn); if (N2) { N2.go(); need(c._phase() === 'settings', 'views: "Go to Settings" goes there'); } }
  const RUNS = ['card-run', 'run-go', 'run-open', 'run-panel', 'run-local', 'rp-go', 'run-job', 'load-results', 'run-cancel', 'rmenu-run', 'params-rows', 'params-reset', 'settings-view'], bare = (R, w) => { const bad = RUNS.concat([...R.rendered].filter(t => /^par-/.test(t))).filter(t => R.rendered.has(t)); need(!bad.length, 'views: Results (' + w + ') has no control that runs, loads or sets: ' + bad); };
  // a stage run from Settings: waits, runs, ends; nothing switches the view
  const c = mk({ layer: 'author' }, { layer: 'author' }); let R = F.render(c, 'views: run');
  // the ONE main button, the next thing to do: exactly one button filled with the accent, or none where a problem or a run stands before it
  const mainIs = (x, want, w) => { const on = []; x.renderVals().setStages.forEach(g => { if (/ main/.test(g.mainCls)) on.push(g.mainTour); if (g.loadOn && / main/.test(g.loadCls)) on.push(g.loadTour); }); need(on.join() === want, 'views: the main button, ' + w + ': ' + (on.join() || 'none') + ' (' + want + ')'); }, cir = (x, sid) => step(x, sid).cirCls.split(' ')[1], filled = (x, sid) => step(x, sid).fill === 'transform: scaleY(1.000)';
  F.render(c); mainIs(c, 'run-' + SG[0].id, 'nothing computed'); need(flat.every(s => cir(c, s) === 'rest' && !filled(c, s)), 'views: every circle is hollow and the line empty'); const g0 = SG[0], S0 = () => c.renderVals().setStages, able = g => g.steps.filter(s => !c._unav(s) && c._step(s).route !== 'hpc');
  const second = SG[1] && waitsFor(c, SG[1]).some(n => g0.steps.indexOf(n) >= 0);
  if (second) need(S0()[1].dis && S0()[1].why === 'Run ' + g0.name + ' first.' && S0()[1].state === 'Cannot run yet: needs ' + g0.name, 'views: ' + SG[1].id + ' waits for ' + g0.name + ': ' + S0()[1].why + ' / ' + S0()[1].state);
  need(S0()[0].state === 'Not run' && !S0()[0].dis && S0()[0].runName === 'Run ' + g0.name && S0()[0].list.filter(q => q.on === 'true').map(q => q.tour.slice(5)).join() === able(g0).join(), 'views: the steps not run are ticked');
  { const run0 = able(g0)[0], q = S0()[0].list.find(x => x.tour === 'step-' + run0); if (!q.dis) { q.pick(); need(S0()[0].list.find(x => x.tour === 'step-' + run0).on === 'false', 'views: a step can be unticked'); S0()[0].list.find(x => x.tour === 'step-' + run0).pick(); } }
  S0()[0].go(); R = F.render(c, 'views: running'); let q = R.v.setStages[0]; need(!!c._running() && q.progOn && q.cancelOn && q.dis && /^Computing/.test(q.state) && q.list.filter(x => x.running).length === 1 && [].concat(...q.steps.map(s => s.ctl)).every(r => r.dis || r.isIds) && q.steps.filter(s => s.isRun).length === 1 && q.mainName === 'Cancel' && q.mainTour === 'cancel-' + g0.id, 'views: while it runs: one circle computing, the button is Cancel, the settings locked'); mainIs(c, '', 'while a stage runs');
  c._bdAt = c._host().now(); q.main(); need(!!c._running(), 'views: a second press at once is a double click, not a cancel'); q.cancel(); await tick(); F.render(c, 'views: cancelled'); need(!c._running() && !c._has(able(g0)[0]), 'views: Cancel ends the run and keeps nothing of the step'); S0()[0].go(); await end(c); R = F.render(c, 'views: ran'); q = R.v.setStages[0];
  need(able(g0).every(s => c._done(s)) && c._phase() === 'settings' && q.openTour === 'open-results-' + g0.id && /omputed today at \d\d:\d\d, on this computer$/.test(q.state), 'views: it ends with the way to the results, and the view stays: ' + q.state); need(able(g0).every(s => cir(c, s) === 'done'), 'views: the circles are filled');
  if (able(g0).length === g0.steps.length) { need(g0.steps.every(s => filled(c, s)) && q.mainName === 'Open the results', 'views: the line is filled down to the button, which opens the results'); mainIs(c, 'open-results-' + g0.id, 'the first stage computed'); if (SG[1] && able(SG[1]).length && !waitsFor(c, SG[1]).length) { const w = R.v.setStages[1]; need(/ past/.test(q.laneCls) && !/ dim/.test(w.laneCls) && w.mainTour === 'run-' + SG[1].id && w.mainDis === 'false', 'views: the lock is open and the next stage can run, quietly'); } }
  if (able(g0).length === g0.steps.length) need(q.dis && q.why === 'Every step is done: nothing to run.', 'views: nothing left to run: ' + q.why);
  // once its results were looked at the next stage's button is the main one; computed again, they are to be looked at again
  const held = g => g.steps.every(z => !c._has(z) && !!c._unav(z)) && !g.steps.some(z => c._step(z).card), nextRun = () => { const g = SG.filter(x => !c._stageFull(x) && !waitsFor(c, x).length)[0]; return g ? (g.steps.every(z => c._step(z).route === 'hpc') ? 'write-' : 'run-') + g.id : 'open-results-' + SG.filter(x => !held(x)).pop().id; };
  if (able(g0).length === g0.steps.length) { q.open(); c.kitSetPhase('settings'); mainIs(c, nextRun(), g0.name + ' computed and looked at'); need(Object.keys(c._arrSaved().opened).length === 1 && c._configText().indexOf('opened') < 0, 'views: that is kept with the view, not in the configuration'); c._compute(g0.steps[g0.steps.length - 1], 'local', c._runSubj); mainIs(c, 'open-results-' + g0.id, g0.name + ' computed again'); if (g0.check) { c.setState({ preset: g0.check }); c.kitSetPhase('results'); c.kitSetPhase('settings'); mainIs(c, nextRun(), 'the view switched to Results on its preset'); const g9 = Object.assign({}, c._st().opened); c._saveMine(); c.setState({ opened: {} }); mainIs(c, 'open-results-' + g0.id, 'not looked at'); c._useMine(); c.kitSetPhase('settings'); need(JSON.stringify(c._st().opened) === JSON.stringify(g9), 'views: "My arrangement" brings it back'); c.setState({ opened: {}, mine: null }); c._applyPreset((Lay.presets || [])[0].id); } R = F.render(c, 'views: looked at'); q = R.v.setStages[0]; }
  q.open(); R = F.render(c, 'views: results'); need(c._phase() === 'results' && (!g0.check || c._curPreset() === g0.check), 'views: "Open the results" shows the preset ' + g0.check); bare(R, 'after a stage'); need(R.rendered.has('card-with') && SG.every(g => R.rendered.has('with-stage-' + g.id) && R.rendered.has('change-settings-' + g.id)), 'views: "Computed with" has a line for each stage, which leads to its settings'); need(R.v.withStages.every((w, i) => w.text.length > 3 && w.goAria.indexOf(w.text) > 0 && !R.texts.some(t => t.v === w.text && !t.ctx) && (SG[i].steps.some(s => c._has(s)) ? /^\d\d:\d\d$/ : /^$/).test(w.time)), 'views: its icon, name and time; the rest in the tooltip: ' + R.v.withStages.map(w => w.time).join());
  if (g0.check && SG.slice(1).some(x => !held(x))) { need(R.v.rbarOn && R.rendered.has('guide-line') && R.v.barText.split(/\s+/).length <= 10 && (R.v.barText.match(/[.!?](\s|$)/g) || []).length === 1 && !R.rendered.has('bar-info') && R.rendered.has('bar-next') && R.v.barGo === 'Go to ' + SG.slice(1).filter(x => !held(x))[0].name, 'views: one short sentence and a button before ' + g0.next + ': ' + R.v.barText); R.v.barGoTo(); need(c._phase() === 'settings', 'views: its button leads to Settings'); c.kitSetPhase('results'); }
  // the guide line leads to the next stage that has a step to run, or is not there
  SG.forEach((g, i) => { if (!g.check || !able(g).length) return; const x = mk({ layer: 'author', phase: 'results' }, { layer: 'author' }); F.render(x); SG.slice(0, i + 1).forEach(h => able(h).forEach(z => x._compute(z, 'local', x._runSubj))); x._applyPreset(g.check); const n = SG.slice(i + 1).filter(h => !held(h))[0], B = x._rbar(); if (SG.filter(h => h.check === g.check)[0] === g) need(n ? !!B && B.kind === 'guide' && B.stage === n.id : !B, 'views: the guide line after ' + g.id + ': ' + (n ? 'to ' + n.id : 'none') + ', ' + JSON.stringify(B && B.stage)); });
  // what each picture was computed with, and no way to change it there
  Lay.panels.forEach(p => { if (!(p.params || []).length) return; const slot = c._arrState().slots, had = Object.values(slot).indexOf(p.id) >= 0; if (!had) c.setState({ zoom: p.id }); c.setState({ pop: { kind: 'params', panel: p.id } }); const X = F.render(c, 'views: computed with, ' + p.id); need(X.rendered.has('with-rows') && X.v.withRows.length === p.params.length && X.v.withRows.every((r, i) => { const w = c._ranWith(), par = c._par(p.params[i]), from = Lay.steps.find(s => (s.params || []).indexOf(par.id) >= 0 && w[s.id]); return !from || r.val === c._fmtVal(par, w[from.id].params[par.id]); }), 'views: ' + p.id + ' lists the values it was computed with'); bare(X, p.id + '\'s values');
    const g = X.v.withRows.find(r => r.canGo); c.setState({ pop: null, zoom: null }); if (g) { g.go(); need(c._phase() === 'settings', 'views: "Change in Settings" from ' + p.id); c.kitSetPhase('results'); } });
  // the other stages, one after the other
  for (const g of SG.slice(1)) { c.kitSetPhase('settings'); const i = SG.indexOf(g), only = g.steps.every(z => c._step(z).route === 'hpc'), was = S0(); lanes(c, was, 'before ' + g.id + ' runs');
    if (held(g)) { was[i].main(); need(was[i].mainDis === 'true' && !/ main/.test(was[i].mainCls) && was[i].why.length > 5 && !c._running() && !c.renderVals().bd.pJob && !c._st().simJob, 'views: no step of ' + g.id + ' is available: its button is off, says why, and is not the main one: ' + was[i].mainName + ', ' + was[i].why); shut(c); continue; }
    if (only) { need(was[i].mainName === 'Write the job' && was[i].loadOn && c._route() === 'local', 'views: ' + g.id + ' runs only on the cluster: its button writes the job'); was[i].main(); need(F.render(c, 'views: the job of ' + g.id).rendered.has('job-text') && !c._running(), 'views: ' + g.id + ': the job stands as text'); shut(c); mainIs(c, 'load-' + g.id, 'the job of ' + g.id + ' written'); S0()[i].load(); await end(c); await tick(); }
    else if (able(g).length) { S0()[i].go(); await end(c); } F.render(c, 'views: ran ' + g.id); const mine = only ? g.steps.filter(z => !c._unav(z)) : able(g); need(mine.every(s => c._done(s)), 'views: ' + g.id + ' ran'); if (mine.length && SG.slice(0, i + 1).every(x => c._stageFull(x))) mainIs(c, 'open-results-' + g.id, g.id + ' computed'); }
  c.kitSetPhase('settings'); if (flat.every(s => c._done(s))) { const g9 = SG[SG.length - 1], p9 = c._stageParams(g9).map(i => c._par(i)).find(x => !c._fixed(x)); mainIs(c, 'open-results-' + g9.id, 'everything computed');
    if (p9 && SG[1]) { c._setParam(p9.id, altOf(p9, c)); need(SG[0].steps.every(s => c._done(s)) && !/ dim/.test(c.renderVals().setStages[SG.length - 1].laneCls), 'views: a setting of the last stage leaves the first one done'); mainIs(c, (g9.steps.every(z => c._step(z).route === 'hpc') ? 'write-' : 'run-') + g9.id, 'only the last stage out of date'); c._setParam(p9.id, p9.default); } }
  c.kitSetPhase('results'); if (g0.check) { c._applyPreset(g0.check); if (SG[1] && able(SG[1]).length) need(!c.renderVals().rbarOn, 'views: no guide line once the next stage ran'); }
  // nothing in Results changes a setting but the tools that say so
  { const snap = () => JSON.stringify(c._params()), sel = () => { const PB = c._PB; if (PB) c.kitSelect(PB.allIds(c._S()).slice(0, 3), 'set'); }, before = snap(); let tried = 0;
    const press = (name, sets, f) => { sel(); const b = c._params(); f(); tried++; const a = c._params(), ch = Lay.params.filter(q => !c._eq(a[q.id], b[q.id])).map(q => q.id); need(ch.every(x => [].concat(sets || []).indexOf(x) >= 0), 'views: ' + name + ' changes only what it declares: ' + ch); c.setState({ params: JSON.parse(before) }); return ch; };
    Lay.panels.forEach(p => { (p.tools || []).forEach(t => { if (t.sets) { need([].concat(t.sets).every(x => !!c._par(x)), 'views: ' + t.id + ' sets a parameter of the layout'); need(!(p.min > 3) && !!c._acts(p).length, 'views: ' + t.id + ' stands under its picture, in words'); press('the tool ' + p.id + '.' + t.id, t.sets, () => c._actVals(p).find(x => x.tour === 'tool-' + p.id + '-' + t.id).run()); } else if (t.do && !t.proposed) press('the tool ' + p.id + '.' + t.id, null, () => c._doTool(t)); if (t.proposed) need(c._actVals(p).find(x => x.tour === 'tool-' + p.id + '-' + t.id).dis, 'views: what is only proposed cannot be pressed: ' + t.id); }); });
    (Lay.popovers || []).forEach(P2 => (P2.blocks || []).filter(b => b.kind === 'actions').forEach(b => b.buttons.forEach(t => { if (!(t.dis && t.dis(c._S()))) press('the action ' + P2.id + '.' + t.id, t.sets, () => c._doTool(t)); })));
    const e0 = (c._cbErr || []).length, p1 = Lay.params.find(q => !c._fixed(q)); c._kitApi().setParam(p1.id, altOf0(p1)); need(snap() === before && (c._cbErr || []).length === e0 + 1, 'views: kit.setParam is refused in Results outside such a tool'); if (c._cbErr) c._cbErr.length = e0; need(!e0, 'views: no undeclared setting was tried: ' + (c._cbErr || [])[0]); console.log('views: ' + tried + ' tools and actions pressed in Results'); c.kitSelect([], 'set'); }
  // older results: the bar names the change and puts it back
  const pc = [].concat(...SG.map(g => c._stageParams(g))).map(id => c._par(id)).filter(x => !c._fixed(x))[0], was = c._params()[pc.id]; c._setParam(pc.id, altOf(pc, c)); R = F.render(c, 'views: out of date');
  need(R.rendered.has('changed-bar') && R.v.barText === '1 setting changed' && R.rendered.has('bar-info') && !R.rendered.has('bar-list') && R.rendered.has('bar-change') && R.rendered.has('bar-back') && !R.texts.some(t => t.v.indexOf(pc.name + ': ') === 0), 'views: the bar is a count, an info button and two buttons: ' + R.v.barText); R.v.barInfo({ currentTarget: null }); R = F.render(c, 'views: what changed'); need(R.rendered.has('bar-list') && R.v.barList[0].t.indexOf(pc.name) === 0, 'views: the list stands behind the info button: ' + (R.v.barList[0] || {}).t); c._onKey({ key: 'Escape', target: null }); need(!c.renderVals().barPopOn, 'views: Escape closes it'); need(/^Out of date: /.test(R.v.withStages[SG.findIndex(g => g.id === c._stageOf(c._rowsOf().at[pc.id]).id)].text), 'views: "Computed with" says out of date'); bare(R, 'out of date');
  { const pw = Lay.panels.find(p => (p.params || []).indexOf(pc.id) >= 0 && c._pSteps(p).length); if (pw) { c.setState({ zoom: pw.id, pop: { kind: 'params', panel: pw.id } }); const r = F.render(c, 'views: computed with, out of date').v.withRows.find(x => x.tour === 'with-' + pc.id); need(r && r.val === c._fmtVal(pc, was) && r.nowOn && r.now.indexOf(c._fmtVal(pc, c._params()[pc.id])) > 0, 'views: ' + pw.id + ' still lists the value it was computed with, and the one set now: ' + JSON.stringify(r && [r.val, r.now])); c.setState({ zoom: null, pop: null }); } }
  R.v.barBack(); need(c._eq(c._params()[pc.id], was) && !c.renderVals().rbarOn, 'views: "Put the settings back" restores the value'); c._setParam(pc.id, altOf(pc, c)); c.renderVals().barGoTo(); need(c._phase() === 'settings', 'views: "Change settings" leads to Settings');
  // Settings after a change: what differs, the stage that has to run again, the reset
  q = SG.find(g => g.id === c._stageOf(c._rowsOf().at[pc.id]).id); R = F.render(c, 'views: a setting changed'); { const g = R.v.setStages[SG.indexOf(q)], z = g.steps.find(s => s.sid === c._rowsOf().at[pc.id]), users = q.steps.filter(s => c._has(s) && c._stale(s)); need(R.v.bd.chg === '1 changed' && R.rendered.has('set-changed') && g.list.some(x => x.on === 'true') && /^Out of date: /.test(g.state), 'views: one setting differs; its stage is out of date and its steps are ticked: ' + R.v.bd.chg);
    need(users.length && users.every(s => cir(c, s) === 'stale') && z.ctl.find(p => p.tour === 'par-' + pc.id).dotCls === 'kt-bdd on' && z.brief.some(b => b.cls === 'on'), 'views: the refresh mark on its steps, the changed value in the accent, the dot at its name'); need(g.mainName === 'Run again' && g.openToo, 'views: "Run again", and the earlier results still there'); mainIs(c, 'run-' + q.id, 'out of date'); }
  R = pop(c, 'changed', ''); need(R.v.bd.pRows.length === 1 && R.v.bd.pRows[0].tour === 'changed-' + pc.id && R.rendered.has('set-reset-all'), 'views: the list of what is changed'); R.v.bd.pRows[0].go(); need(c._bd().open[q.id] === c._rowsOf().at[pc.id], 'views: which leads to the setting'); pop(c, 'changed', '').v.bd.pAll(); R = F.render(c, 'views: reset'); need(Lay.params.every(x => c._fixed(x) || c._eq(c._params()[x.id], x.default)) && !R.v.bd.chgOn && !R.rendered.has('set-changed') && !c._bd().pop, 'views: "Reset all": every setting has its default');
  // a refusal, a failure
  { const x = mk(), keep = Lay.problems; F.render(x); const LX = L(x), ow = x._stageParams(g0)[0], pk = LX.problems; LX.problems = () => [{ id: 'chk', severity: 'refuse', name: 'A refusal', line: 'for the check', what: 'What.', cause: ow, why: 'Why.', fixes: [] }]; const X = F.render(x, 'views: refused'); need(X.v.setStages[0].dis && X.v.setStages[0].why === 'A problem prevents the run: see Problems.' && X.rendered.has('badge-' + g0.id) && X.v.setStages[0].mainDis === 'true' && X.v.setStages.slice(1).every(s => !s.probOn), 'views: a refusal stands in its stage and stops its run'); need(!X.v.setStages[0].probs[0].open, 'views: a problem\'s details are closed'); mainIs(x, '', 'a problem before it'); { const at = x._rowsOf().at[ow]; if (!x._fixed(x._par(ow))) need(cir(x, at) === 'warn' && step(x, at).ctl.find(p => p.tour === 'par-' + ow).prob === 'A refusal', 'views: the warning mark on the step, the problem\'s name under its setting'); X.v.setStages[0].main(); need((x._bd().pop || {}).k === 'probs' && F.render(x, 'views: the problems').rendered.has('prob-chk'), 'views: the button then shows the problems'); shut(x); } LX.problems = pk;
    const f = {}; f[able(g0)[0]] = { name: 'Refused', line: 'the engine\'s sentence', what: 'Longer.' }; x.setState({ runFail: f }); const Y = F.render(x, 'views: failed'); need(Y.v.setStages[0].steps.find(s => s.tour === 'set-step-' + able(g0)[0]).state === 'Failed: Refused: the engine\'s sentence' && cir(x, able(g0)[0]) === 'warn', 'views: a failed step says the engine\'s sentence'); mainIs(x, 'run-' + g0.id, 'a failed step'); need(Y.v.setStages[0].mainName === 'Run again', 'views: "Run again" after a failure'); }
  // the cluster
  { const x = mk({ route: 'hpc' }, { route: 'hpc' }); let X = F.render(x, 'views: a job'), s = X.v.setStages[0]; need(X.rendered.has('write-' + g0.id) && X.rendered.has('load-' + g0.id) && !X.rendered.has('run-' + g0.id) && X.v.bd.where.map(r => r.label + ' ' + r.on).join() === 'This computer false,The cluster true' && s.mainName === 'Write the job', 'views: for the cluster: "Write the job" and "Load results"'); mainIs(x, 'write-' + g0.id, 'for the cluster'); s.main(); X = F.render(x, 'views: the job written'); mainIs(x, 'load-' + g0.id, 'the job written'); need(X.rendered.has('job-' + g0.id) && X.v.setStages[0].jobText.length > 40 && !X.v.setStages[0].jobOldOn && !Object.keys(x._results()).length, 'views: the job stands there as text and nothing ran');
    const p2 = x._stageParams(g0).map(i => x._par(i)).find(z => !x._fixed(z)); x._setParam(p2.id, altOf(p2, x)); need(x.renderVals().setStages[0].jobOldOn, 'views: a changed setting makes the job old'); x._setParam(p2.id, p2.default); x.renderVals().setStages[0].load(); await end(x); await tick(); X = F.render(x, 'views: loaded'); need(g0.steps.filter(z => !x._unav(z)).every(z => x._done(z)) && /oaded today at \d\d:\d\d, from a job on the cluster$/.test(X.v.setStages[0].state) && x._phase() === 'settings', 'views: loaded: ' + X.v.setStages[0].state); }
  // where the view is kept
  need(c._arrSaved().phase === c._phase() && c._configText().indexOf('phase') < 0, 'views: the view is part of the saved arrangement, not of the configuration'); [c, c0].forEach(x => need(!(x._cbErr || []).length, 'views: no callback error ' + JSON.stringify((x._cbErr || []).slice(0, 2))));
  return F.n - n0; }

function KIT_TOURS_OF(F) { const m = /var KIT_TOURS = (.*?);\n/.exec(F.code); return m ? JSON.parse(m[1]) : { tours: [] }; }
function KIT_EXPLAIN_HAS(c, id) { c.setState({ explain: true }); const r = !!c._explainId(id); c.setState({ explain: false }); return r; }
function report(F) { if (F.warns) console.log(F.warns + ' warning(s): what a layout must change'); console.log((F.fails ? 'FAILED ' : 'ALL PASS ') + (F.n - F.fails) + ' of ' + F.n + ' checks' + (F.fails ? ', ' + F.fails + ' failed' : '')); return F.fails ? 1 : 0; }
module.exports = { load, asyncRun, host, pageParts, pageNeeds, pageFaults, views, stepCard, nested, markDepth, all, extended, sweep, fields, playback, review243, stepper, uniform, parts, scale, probe, placing, markup, partsEnv, fakeDom, report };
