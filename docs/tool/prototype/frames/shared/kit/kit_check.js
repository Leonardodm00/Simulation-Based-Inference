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
  F.Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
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
    return { width: 0, height: 0, getContext: () => ctx, ctx, getBoundingClientRect: () => ({ left: 0, top: 0, width: w || 600, height: h || 300 }), parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: w || 600, height: h || 300 }) }, addEventListener() {}, removeEventListener() {} }; };
  F.mk = function (props) { const q = [], frames = []; let id = 0, now = 0;
    const c = new F.Component(Object.assign({}, props || {}));
    c._hostExtra = { timer: { set(f, ms) { q.push({ id: ++id, f, at: now + (ms || 0) }); return id; }, clear(i) { const k = q.findIndex(x => x.id === i); if (k >= 0) q.splice(k, 1); } }, raf: f => { frames.push(f); return frames.length; }, caf: () => {} };
    c._flush = function (limit) { let k = 0; while (q.length && k++ < (limit || 20000)) { q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); } return k; };
    c._ckStep = function () { if (!q.length) return false; q.sort((a, b) => a.at - b.at); const it = q.shift(); now = it.at; it.f(); return true; };
    c._frames = frames; return c; };
  // render: the values, the markup resolved, every panel's and navigator's canvas attached (its ref called)
  F.render = function (c, tag) { const v = c.renderVals(); const R = F.resolve(v, tag); (v.panels || []).forEach(p => { if (!c._cv || !c._cv[p.id]) p.setCanvas(F.canvas(Math.max(10, p.w - 8), Math.max(10, p.h - 80))); if (p.hasNav && (!c._nv || !c._nv[p.id])) p.nav.setCanvas(F.canvas(Math.max(10, p.w - 160), 34)); });
    c._drawAll(); return Object.assign({ v }, R); };
  return F;
}
// ------------------------------------------------------------------ the assertions
function L(c) { return c._L(); }
function all(F) {
  const need = F.need, c0 = F.mk({}), R0 = F.render(c0, 'rest'), v0 = R0.v, Lay = L(c0);
  // GD1 the shell
  ['topbar', 'layout-name', 'link-viewer', 'settings-open', 'layer-name', 'rail', 'rail-arrange', 'rail-config', 'rail-tours', 'centre', 'rmenu', 'card-run', 'card-view', 'statusbar', 'status-subject', 'status-route', 'status-run'].forEach(t => need(R0.rendered.has(t), 'GD1: ' + t + ' present'));
  need(F.markup.indexOf('href="Main.dc.html"') >= 0, 'GD1: Viewer links to Main.dc.html');
  need(v0.railItems.slice(0, 3).map(r => r.tour).join() === 'rail-arrange,rail-config,rail-tours', 'GD1: the rail is Arrangement, Configuration, Tutorials, then the layout\'s pages');
  const iRun = F.markup.indexOf('data-tour="card-run"'), iView = F.markup.indexOf('data-tour="card-view"'), iL = F.markup.indexOf('{{ lc.tour }}');
  need(iRun > 0 && iRun < iL && iL < iView, 'GD1: Run is the first card and View the last');
  const sbOrder = v0.sbFields.map(f => f.tour); need(sbOrder[0] === 'status-subject' && sbOrder.indexOf('status-route') < sbOrder.indexOf('status-run'), 'GD1: the status bar\'s fields in their order: ' + sbOrder);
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
  const allowed = ['p.title', 'p.count', 'dm.label', 'p.tip', 'lg.name', 'p.nav.unit', 'p.nav.msg'];
  need(textHoles.every(h => allowed.indexOf(h) >= 0), 'GD2: no text in a panel but the title, the count, the dimension control, the hover text, the legend and the navigator\'s unit and limit: ' + textHoles.filter(h => allowed.indexOf(h) < 0));
  need(!/<p[ >]/.test(sec.replace(/<p class="kt-/g, 'X')) && sec.indexOf('<p ') < 0, 'GD2: no paragraph inside a panel');
  // run everything once, for the later checks
  const c2 = F.mk({}); F.render(c2); const panels = Lay.panels;
  panels.forEach(p => { const st = c2._status(p.id); if (p.step) need(st && (st.kind === 'notrun' || st.kind === 'needs'), 'GD5: ' + p.id + ' is "not run" (or needs something) before a run: ' + (st && st.kind)); });
  // GD3 information before a run: no "This result"
  panels.forEach(p => { const parts = c2._infoParts(p.id).map(q => q.head); if (p.step) need(parts[0] !== 'This result', 'GD3: ' + p.id + ' has no "This result" before a run');
    need(parts.slice(-3).join('|') === 'What it is|How to read it|Sources', 'GD3: ' + p.id + ' parts in order, Sources last: ' + parts); });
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
    need(heads.length >= 3 && heads[heads.length - 1] === 'Sources', 'GD3: ' + ly + ' ' + p.id + ' information in its parts');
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
    const q = c2._par(ids[0]), before = c2._results(), alt = q.kind === 'bool' ? !q.default : q.kind === 'choice' ? q.options.filter(o => o.v !== q.default)[0].v : (q.default === q.range[1] ? q.range[0] : q.range[1]);
    c2._setParam(q.id, alt); need(c2._parRows([q.id])[0].markVis === 'visible', 'GD4: a row that differs from its default is marked (' + q.id + ')');
    need(c2._results() === before, 'GD4: a change does not recompute');
    if (p.step && p.step in c2._results()) need(c2._status(p.id).kind === 'stale', 'GD4: ' + p.id + ' stale after ' + q.id + ' changed');
    const cfg = c2._config().filter(r => r.id === q.id)[0]; need(cfg && cfg.value === alt && cfg.differs, 'GD7: the configuration follows ' + q.id);
    c2._resetParams(ids); need(c2._parRows([q.id])[0].markVis === 'hidden', 'GD4: Reset to defaults');
    if (p.step && p.step in c2._results()) need(c2._status(p.id).kind !== 'stale', 'GD4: back to the run\'s values, no longer stale (' + p.id + ')'); });
  // GD6 the checklist: needs forced, a needed step locked, done steps skippable, HPC-only steps
  const steps = L(c2).steps || [];
  steps.forEach(s => { (s.needs || []).forEach(n => { const c3 = F.mk({}); F.render(c3); const sel = {}; steps.forEach(x => sel[x.id] = false); sel[s.id] = true; c3.setState({ runSel: sel });
    const RS = c3._runSel(); need(RS.chosen[n] && RS.forced[n] === s.id, 'GD6: checking ' + s.id + ' checks ' + n + ' and says so');
    const row = c3.renderVals().rpSteps.filter(r => r.tour === 'step-' + n)[0]; need(row.dis && /Needed by/.test(row.note), 'GD6: ' + n + ' cannot be unchecked while ' + s.id + ' needs it'); }); });
  const c4 = F.mk({}); F.render(c4); c4._runGo(); c4._flush(); c4.setState({ runSel: null });
  need(c4._runList().length === 0 && c4.renderVals().runDis, 'GD6: after a run every step is done: nothing is checked, Run says so');
  steps.forEach(s => need(/Done and up to date/.test(c4.renderVals().rpSteps.filter(r => r.tour === 'step-' + s.id)[0].note), 'GD6: ' + s.id + ' marked done'));
  steps.filter(s => s.route === 'hpc').forEach(s => { const c5 = F.mk({}); F.render(c5); const row = c5.renderVals().rpSteps.filter(r => r.tour === 'step-' + s.id)[0]; need(row.dis && row.on === 'false' && /HPC only/.test(row.note), 'GD6: ' + s.id + ' is HPC only on this computer'); });
  const c6 = F.mk({ route: 'hpc' }); c6.setState({ route: 'hpc', rp: true }); const R6 = F.render(c6, 'run panel, HPC'); need(R6.rendered.has('job-text') && R6.rendered.has('load-results') && R6.rendered.has('job-copy') && /python3 -m sbitool|#PBS|#SBATCH/.test(R6.v.jobText), 'GD6/V8.2: the job as text, Copy, Load results');
  R6.v.loadResults(); need(steps.filter(s => s.id in c6._results()).length > 0 && Object.values(c6._ranWith()).every(w => w.route === 'hpc'), 'GD6/V8.2: Load results fills the panels from the cluster\'s results');
  panels.forEach(p => { if (p.step && p.step in c6._results()) need(/Loaded from the cluster/.test(c6._status(p.id).avail), 'GD5: availability "loaded from the cluster\'s results" in ' + p.id + '\'s popover'); });
  const c7 = F.mk({}); c7.setState({ rp: true }); const R7 = F.render(c7, 'run panel, local'); need(R7.rendered.has('run-steps') && R7.rendered.has('run-local'), 'GD6: the checklist and Run');
  need(R7.v.rpGroups.every(g => g.rows.length) && R7.v.rpGroups.length === c7._runList().filter(id => c7._stepParams(id).length).length, 'GD6: the parameters of the checked steps, grouped by step');
  // GD5 problems: the builder's form
  const probs = c7._problems(); probs.forEach(q => need(q.id && (q.severity === 'refuse' || q.severity === 'advice') && q.name && q.line !== undefined, 'GD5/V7.4: problem ' + q.id + ' has a severity, a name, a line'));
  // GD7 the configuration page
  const c8 = F.mk({ page: 'config' }); const R8 = F.render(c8, 'configuration'); need(R8.rendered.has('page-config') && R8.rendered.has('config-copy') && R8.rendered.has('config-path'), 'GD7: the Configuration page with its path and Copy');
  need(R8.v.cfgRows.length === L(c8).params.length && R8.v.cfgRows.every((r, i) => r.key === L(c8).params[i].key), 'GD7: one row per parameter, its key');
  need(L(c8).params.every(q => q.key.split('.')[0] === L(c8).section), 'GD7: every key in the layout\'s section "' + L(c8).section + '"');
  const keys = L(c8).params.map(q => q.key); need(new Set(keys).size === keys.length, 'GD7: no key twice');
  // GD11 names: from the model object, the note once on the Configuration page
  const M = L(c8).model; need(M && Array.isArray(M.parameters), 'GD11: the layout passes a model object with its parameters');
  const nNotes = (R8.rendered.has('names-placeholder') ? 1 : 0); need(nNotes === (M && (M.placeholder || !M.parameters.length) ? 1 : 0), 'GD11: the names\' note once, on the Configuration page');
  if (M && M.parameters.length) need(c8._pname(0) === M.parameters[0].name, 'GD11: names read from the model');
  need(F.markup.split('placeholder').length <= 2 + (F.markup.match(/hint-placeholder/g) || []).length, 'GD11: "placeholder" nowhere else in the markup');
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
  R10.v.panels.forEach(p => p.legend.forEach(g => need(/^kt-lgi( kt-lgl| kt-lgb)?$/.test(g.cls) && typeof g.color === 'string', 'GD9: legend of ' + p.id + ' by colour only')));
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
  if (Lay.time) { const c12 = F.mk({}); F.render(c12); const T = Lay.time.T; c12.kitSetTime(10, 10, 'b'); const w = c12._time(); need(Math.abs(w.b - w.a - (Lay.time.minLen || T / 1000)) < 1e-9 && /shortest/.test(c12._st().navMsg), 'V5.4: the shortest window, stated');
    c12.kitSetTime(-5, 3, 'a'); need(c12._time().a === 0 && /starts at 0/.test(c12._st().navMsg), 'V5.4: the start, stated'); c12.kitSetTime(T - 1, T + 4, 'b'); need(c12._time().b === T, 'V5.4: the end');
    const nid = Object.keys(c12._NE || {})[0]; if (nid) { const ev = c12._navEv(nid); c12.kitSetTime(10, 20, 'move'); ev.key({ key: 'ArrowRight', preventDefault() {} }); need(c12._time().a > 10, 'V5.4: arrows move the window'); ev.key({ key: 'ArrowRight', shiftKey: true, preventDefault() {} }); need(c12._time().b - c12._time().a > 10, 'V5.4: Shift+arrows resize'); ev.key({ key: 'Home', preventDefault() {} }); need(c12._time().a === 0, 'V5.4: Home'); ev.dbl(); need(c12._time().a === 0 && c12._time().b === T, 'V5.4: double-click fits the span'); }
    const mk = Lay.time.marks ? Lay.time.marks(c12._S()) : []; if (mk.length) { c12.kitSelect([mk[0].id], 'set'); need(c12._S().sel[mk[0].id], 'V5.4/GD10: a mark selected by the navigator is the kit\'s selection, which the view reads'); } }
  // every hole in a spread of states
  const states = [{}, { page: 'arrange' }, { page: 'tours' }, { layer: 'author', page: 'arrange' }, { route: 'hpc' }];
  states.forEach(s => { const c = F.mk(s); c.setState(Object.assign({}, s)); F.render(c, 'state ' + JSON.stringify(s)); c.setState({ rp: true }); F.render(c, 'run panel in ' + JSON.stringify(s)); });
  (Lay.railPages || []).forEach(p => { const c = F.mk({}); c.setState({ page: p.id }); const R = F.render(c, 'page ' + p.id); need(R.rendered.has('page-' + p.id), 'GD1: the layout\'s page ' + p.id); });
  // the colour sets (GD9)
  const KC = c0._C(); for (let n = 2; n <= 12; n++) need(KC.cat(n).length === n && new Set(KC.cat(n)).size === n, 'GD9: ' + n + ' distinct colours');
  need(/^#/.test(KC.seq(0.5)) && /^#/.test(KC.div(0.5)), 'GD9: the ramps');
}
function report(F) { console.log((F.fails ? 'FAILED ' : 'ALL PASS ') + (F.n - F.fails) + ' of ' + F.n + ' checks' + (F.fails ? ', ' + F.fails + ' failed' : '')); return F.fails ? 1 : 0; }
module.exports = { load, all, report };
