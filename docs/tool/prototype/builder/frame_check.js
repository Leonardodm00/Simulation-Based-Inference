// node frame_check.js : the Builder frame's component, run with a stand-in for the canvas runtime's DCLogic.
// Resolves every hole of the markup (inside its loops) for many states; drives controls, toggles, palettes; boots the
// engine with a stub renderer.  Logic only: nothing is rendered.
global.window = global; require('./bundle/three-bundle.js');
const fs = require('fs');
const html = fs.readFileSync('/home/claude/work/viewer_mock/project/Builder.dc.html', 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props=') , html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails < 30) console.log('FAIL', m); } }
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); } }
global.document = { hidden: false, addEventListener() {}, removeEventListener() {}, createElement: () => stubCanvas() };
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
function stubCanvas() {
  const ctx = { measureText: t => ({ width: 30 * String(t).length }), fillText() {}, fillRect() {}, createRadialGradient: () => ({ addColorStop() {} }) };
  return { width: 64, height: 64, getContext: () => ctx, style: {}, addEventListener() {}, removeEventListener() {},
           getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }),
           parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }) } };
}
// --- evaluate the markup as the runtime would: sc-if by its value, sc-for over every item; report unresolved holes.
// Since the layers (D-184): events (onClick / onChange) and <input> are tokens too, so a state's rendered controls can be
// listed; the "i" buttons are the events named ex; every rendered value is scanned for the code's identifiers (D-203).
function tokens(src) { const re = /aria-label="([^"]*\{\{[^"]*)"|data-tour="\{\{\s*([^}\s]+)\s*\}\}"|data-tour="([^"{]+)"|(onClick|onChange)="\{\{\s*([^}\s]+)\s*\}\}"|<(input)\b|<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[1] ? { aria: m[1] } : m[2] ? { hole: m[2], tourHole: true } : m[3] ? { tourStatic: m[3] } : m[4] ? { hole: m[5], ev: m[4] } : m[6] ? { input: true } : m[10] ? { hole: m[10] } : { close: !!m[7], tag: m[8], attrs: m[9] }); return out; }
const VIOL = new Set(), ARIA_BAD = new Set(), ARIA_N = { n: 0 };
function scanVals(vals) { const seen = new Set();
  (function walk(v, path) { if (v == null) return; if (typeof v === 'string') { if (/S-A\d/.test(v) || /Giulia|LindDUP/i.test(v) || /\bD-\d{2,3}\b/.test(v)) VIOL.add(path + ': ' + v.slice(0, 120)); return; }
    if (typeof v !== 'object' || seen.has(v)) return; seen.add(v);
    if (Array.isArray(v)) v.forEach((x, i) => walk(x, path + '[' + i + ']')); else Object.keys(v).forEach(k => { if (k !== 'cfgJson') walk(v[k], path + '.' + k); }); })(vals, 'vals'); }
let LAST = null;
const TOK = tokens(markup);
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), info = { ex: [], pidItems: [], hit: new Set(), inputs: 0, inputB: [], events: [], evs: [], tours: new Set() };
  const scopeB = sc => { for (let i = sc.length - 1; i >= 0; i--) if ('b' in sc[i]) return sc[i].b; return null; };
  scanVals(vals);
  function look(path, sc) { const parts = path.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (t.hole || t.input || t.tourStatic || t.aria) continue;
      if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.input) { info.inputs++; info.inputB.push(scopeB(sc)); continue; }
      if (t.tourStatic) { info.tours.add(t.tourStatic); continue; }
      if (t.aria) { const txt = t.aria.replace(/\{\{\s*([^}\s]+)\s*\}\}/g, (mm, h) => { const hv = look(h, sc); if (hv === undefined) unresolved.add(h); return String(hv); });
        ARIA_N.n++; if (/[_^]\{/.test(txt)) ARIA_BAD.add(txt); continue; }
      if (t.hole) { const hv = look(t.hole, sc); if (hv === undefined) unresolved.add(t.hole);
        if (t.tourHole && typeof hv === 'string') info.tours.add(hv);
        if (t.ev) { info.events.push(t.hole); info.evs.push({ h: t.hole, b: scopeB(sc) }); if (/(^|\.)ex$/.test(t.hole)) { const op = t.hole.split('.').slice(0, -1).join('.'), owner = op ? look(op, sc) : vals;
          info.ex.push({ fn: hv, owner, hole: t.hole, aria: owner && owner.exAria }); info.hit.add(owner); } }
        continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc);
        if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach((it, ix) => { if (it && it.pid) info.pidItems.push(it); const s2 = {}; s2[as] = it; s2.$index = ix; run(i + 1, end, sc.concat([s2])); }); }
      i = end; }
  }
  run(0, TOK.length, [{}]);
  LAST = info;
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
}
const c = new Component({});
let v = c.renderVals(); resolveAll(v, 'initial');
need(v.pal === 'rose', 'default palette rose');
need(typeof v.setCanvas === 'function' && c.renderVals().setCanvas === v.setCanvas, 'the canvas ref is one stable function');
// controls: each range and segment, set to a few values
v.sections.forEach(sec => { sec.toggle(); });
v = c.renderVals(); resolveAll(v, 'all sections toggled');
v.sections.forEach(sec => { if (!sec.open) sec.toggle(); }); v = c.renderVals();
const ranges = [], segs = [];
v.sections.forEach(sec => sec.items.forEach(it => (it.isRange ? ranges : segs).push(it)));
need(ranges.length === 15 && segs.length === 9, 'controls: ' + ranges.length + ' sliders, ' + segs.length + ' segments');
ranges.forEach(r => { [r.min, r.max, (r.min + r.max) / 2].forEach(val => { r.set({ target: { value: String(val) } });
  const hp = c._hp(), INT = { E: 1, K: 1, hf: 1, bins: 1, M: 1, draws: 1 }, key = r.id.slice(2), want = INT[key] ? Math.round(val) : val;
  need(Math.abs(hp[key] - want) < 1e-9, 'slider ' + r.id + ' set to ' + val + ' -> ' + hp[key]);
  resolveAll(c.renderVals(), 'after ' + r.id + '=' + val); }); });
segs.forEach(sg => sg.opts.forEach(o => { o.pick(); resolveAll(c.renderVals(), 'after a segment of ' + sg.id); }));
// band geometry inside the track
ranges.forEach(r => { if (r.bandOn) need(+r.bandL >= -1e-9 && +r.bandL + +r.bandW <= 100 + 1e-9, 'band of ' + r.id + ' inside the track'); });
// focus states without the engine
['model', 'win', 'enc', 'stem', 'stage:0', 'stage:3', 'block:0', 'block:5', 'head', 'emb', 'flow', 'base', 'tr:1', 'tr:4',
 'box', 'post', 'loss:npe', 'loss:dsn', 'loss:rep'].forEach(p => { c.setState({ focus: p, ops: [] }); const vv = c.renderVals();
  resolveAll(vv, 'focus ' + p); need(vv.titleS.length > 0 && vv.whatS.length > 0, 'description for ' + p); });
// toggles, palette, hover
c.setState({ hp: null, focus: 'model' }); v = c.renderVals();
['tLoss', 'tRange', 'tGhosts', 'tLabels'].forEach(t => { v[t](); v = c.renderVals(); resolveAll(v, 'toggle ' + t); });
v.palettes.forEach(p => { p.pick(); resolveAll(c.renderVals(), 'palette ' + p.name); });
c.setState({ hov: { path: 'block:3', x: 100, y: 200 } }); v = c.renderVals(); resolveAll(v, 'hover');
need(v.tipOn && v.tipS.length > 0, 'tooltip shown');
// ---------------------------------------------------------------- the search's space (D-200)
// Oracles: the real project files (giulia.json, linddup.json) for the presets; the problems the panel must raise for
// the cases it exists to catch; the blocks are dumped to space_cases.json for space_frame_oracle.py (config.validate,
// apply_overrides and the GP's replay on the real code).
const PROJ = '/home/claude/tool/hpc/pipeline/projects/';
const GJ = JSON.parse(fs.readFileSync(PROJ + 'giulia/giulia.json', 'utf8')), LJ = JSON.parse(fs.readFileSync(PROJ + 'linddup/linddup.json', 'utf8'));
const KEYS = ['shape_anchors', 'space_overrides', 'flow', 'n_initial_points', 'gp_rounds', 'trials_per_round'];
function deq(a, b) { if (a === b) return true; if (typeof a !== 'object' || typeof b !== 'object' || !a || !b) return false;
  if (Array.isArray(a) !== Array.isArray(b)) return false; const ka = Object.keys(a), kb = Object.keys(b);
  return ka.length === kb.length && ka.every(k => deq(a[k], b[k])); }
const cases = [];
function V() { return c.renderVals(); }
function ax(key) { for (const b of V().spBlocks) for (const x of b.axes) if (x.key === key) return x; return null; }
function blk() { return JSON.parse(V().cfgJson); }
function record(tag, project) { const vv = V(), D = c._spDerived(c._sp());
  cases.push({ tag, project, block: JSON.parse(vv.cfgJson), valid: vv.cfgValid, probs: D.probs.map(p => ({ text: p.text, sev: p.sev, axis: p.axis })),
               free: D.free, d_theta: c._sp().shape.d_theta }); }
// display names (D-203): the presets and searches are found by their names in shared/names.json
const NAMES = JSON.parse(fs.readFileSync('/home/claude/work/proto/shared/names.json', 'utf8'));
const PL = { Giulia: NAMES.presets.giulia, LindDUP: NAMES.presets.linddup, 'Code’s ranges': NAMES.presets.code, Synth: NAMES.presets.synth };
function preset(label) { V().spPresets.find(p => p.label === (PL[label] || label)).pick(); }
function ev(t) { return { target: { value: String(t) } }; }
c.setState({ hp: null, focus: 'model', sp: null, mode: 'model', view: { loss: false, range: false, ghosts: true, labels: true } });
need(Object.keys(V()).indexOf('spBlocks') < 0, 'the space values are not computed in the model tab');
V().toSpace();
v = V(); need(v.tabSpace && !v.tabModel && c.state.view.range === true, 'the space tab turns the range on in the drawing');
resolveAll(v, 'space tab');
for (let i = 0; i < 5; i++) { const b = V().spBlocks[i]; if (!b.open) b.toggle(); }
v = V(); need(v.spBlocks.length === 5 && v.spBlocks.every(b => b.open), 'five blocks, all open');
resolveAll(v, 'space, every block open');
need(v.spBlocks.reduce((t, b) => t + b.axes.length, 0) === 24, 'the 24 axes of JOINT_KNOB_ORDER');
need(v.mapRows.length === 6 && v.mapRows.every(r => r.cells.length === 25), 'the map: 6 depths x 25 multipliers');
need(v.mapRows.reduce((t, r) => t + r.cells.filter(cl => cl.ring.indexOf('2px var(--ink)') >= 0 && cl.ring.indexOf('inset') < 0).length, 0) === 1, 'one ringed cell: the drawn model');
// Giulia, as giulia.json has it
preset('Giulia'); v = V(); let J = blk();
need(v.cfgValid, 'Giulia valid: ' + v.cfgProbs.map(p => p.text).join(' | '));
need(J.search.campaign === GJ.search.campaign && J.search.arm === GJ.search.arm && J.searches === null && GJ.searches === null, 'Giulia: campaign, arm, searches null');
KEYS.forEach(k => need(deq(J.search[k], GJ.search[k]), 'Giulia: search.' + k + ' ' + JSON.stringify(J.search[k]) + ' vs ' + JSON.stringify(GJ.search[k])));
need(deq(c._spDerived(c._sp()).free, [{ name: 'S-A1', arm: 'A1', free: 13 }]), 'Giulia: 13 free axes (D-086 frees the pooling)');
need(ax('head_pool_ops').status === 'A1: searched', 'Giulia: the pooling searched, status ' + ax('head_pool_ops').status);
record('giulia', 'giulia');
// the pooling held at 1 writes nothing; held at 0 cannot be written (D-200)
ax('head_pool_ops').toHold(); J = blk();
need(!('head_pool_ops' in J.search.space_overrides) && V().cfgValid, 'pooling held at 1: no override, valid');
need(ax('head_pool_ops').status === 'A1: held at mean + max + std' && ax('head_pool_ops').canEdit, 'pooling held at 1: the campaigns\' pin, still editable');
record('giulia pool held at 1', 'giulia');
ax('head_pool_ops').levels[0].pick(); v = V();
need(!v.cfgValid && c._spDerived(c._sp()).probs.some(p => p.sev === 'gap' && p.axis === 'head_pool_ops'), 'pooling held at 0: the one-level gap');
record('giulia pool held at 0', 'giulia');
preset('Giulia');
// a categorical axis held: the configuration cannot write it
ax('block_family').toHold(); v = V();
need(!v.cfgValid && v.cfgProbs.some(p => /at least two values/.test(p.text)) && v.cfgProbs.some(p => /one-level list/.test(p.text)), 'family held: schema error and the gap');
record('giulia family held', 'giulia');
preset('Giulia');
// a numeric axis held: [v, v] is accepted and pins it
ax('dropout').toHold(); ax('dropout').setV(ev(0.2)); J = blk();
need(deq(J.search.space_overrides.dropout, [0.2, 0.2]) && V().cfgValid && /held at 0.2/.test(ax('dropout').status), 'dropout held at 0.2: [0.2, 0.2], pinned');
record('giulia dropout held', 'giulia');
preset('Giulia');
// the canonical-value hazard: margin [0.3, 0.6] under S-A2 (dsn_on searched: off writes margin 0.2)
V().spCamps.find(q => q.label === NAMES.campaigns['S-A2'].label).pick();
ax('margin').setLo(ev(0.3)); ax('margin').setHi(ev(0.6)); v = V();
need(!v.cfgValid && c._spDerived(c._sp()).probs.some(p => p.axis === 'margin' && /must contain 0.2/.test(p.text)), 'margin [0.3, 0.6] under S-A2: flagged');
record('giulia+S-A2 margin 0.3-0.6', 'giulia');
const fix = ax('margin').sugg.find(g => g.kind === 'Fix');
need(!!fix, 'margin: a Fix suggestion'); if (fix) fix.apply();
need(deq(blk().search.space_overrides.margin, [0.2, 0.6]) && V().cfgValid, 'margin fixed to [0.2, 0.6]: valid ' + JSON.stringify(blk().search.space_overrides.margin));
record('giulia+S-A2 margin fixed', 'giulia');
need(blk().searches.length === 2 && blk().searches.every(q => 'max_cores' in q) && !('campaign' in blk().search), 'two searches: a list with max_cores, no search.campaign');
preset('Giulia');
// the flow's conditioners: 0 (sbi's default) has no key in the configuration
c._setHP('hl', 0); v = V();
need(!v.cfgValid && v.cfgProbs.some(p => /conditioner_hidden_layers/.test(p.text)), 'hidden layers 0: flagged');
record('giulia hl 0', 'giulia');
c._setHP('hl', 2);
preset('Giulia'); V().spAnchors.find(q => q.label === 'd_θ').set(ev(30)); v = V();
need(v.cfgValid && blk().search.space_overrides.n_posterior_draws === undefined && blk().search.space_overrides.hidden_features === undefined, 'Giulia at d_theta 30: valid, the shape-resolved ranges followed ' + v.cfgProbs.map(p => p.text).join(' | '));
record('giulia dtheta 30', 'giulia');
// LindDUP, as linddup.json has it
preset('LindDUP'); v = V(); J = blk();
need(v.cfgValid, 'LindDUP valid: ' + v.cfgProbs.map(p => p.text).join(' | '));
need(deq(J.searches, LJ.searches) && !('campaign' in J.search), 'LindDUP: searches ' + JSON.stringify(J.searches));
KEYS.forEach(k => need(deq(J.search[k], LJ.search[k]), 'LindDUP: search.' + k));
record('linddup', 'linddup');
// the draws' lower bound follows d_theta: a range left at the code's follows it; a range of the user's does not
V().spAnchors.find(q => q.label === 'd_θ').set(ev(30)); v = V();
need(c._sp().shape.d_theta === 30 && v.cfgValid && blk().search.space_overrides.n_posterior_draws === undefined, 'LindDUP at d_theta 30: the draws follow the code\'s range [120, 400]');
record('linddup dtheta 30 code range', 'linddup');
preset('LindDUP'); ax('n_posterior_draws').setLo(ev(60)); ax('n_posterior_draws').setHi(ev(300));
V().spAnchors.find(q => q.label === 'd_θ').set(ev(30)); v = V();
need(deq(blk().search.space_overrides.n_posterior_draws, [60, 300]) && v.cfgProbs.some(p => /4 d_theta = 120/.test(p.text)), 'a range of the user\'s, [60, 300], at d_theta 30: the draws must start at 120');
record('linddup dtheta 30 user range', 'linddup');
const dfix = ax('n_posterior_draws').sugg.find(g => g.kind === 'Fix'); if (dfix) dfix.apply();
need(!!dfix && deq(blk().search.space_overrides.n_posterior_draws, [120, 300]) && V().cfgValid, 'draws fixed: [120, 300], valid ' + JSON.stringify(blk().search.space_overrides.n_posterior_draws));
record('linddup dtheta 30 fixed', 'linddup');
// every control of every axis, from both presets: holes resolve, the block parses, lo <= hi
['Giulia', 'LindDUP'].forEach(name => {
  preset(name);
  V().spBlocks.map(b => b.axes).flat().forEach(x0 => {
    const k = x0.key, P2 = name.toLowerCase();
    if (!ax(k).canEdit) { resolveAll(V(), name + ' ' + k + ' (not editable)'); return; }
    ax(k).toHold(); resolveAll(V(), name + ' ' + k + ' held'); record(name + ' ' + k + ' held', P2);
    ax(k).toSearch(); resolveAll(V(), name + ' ' + k + ' searched');
    const x = ax(k);
    if (x.dualOn) { [[x.min, x.max], [x.max, x.max], [x.min, x.min], [(x.min + x.max) / 2, x.max]].forEach(pr => {
        ax(k).setLo(ev(pr[0])); ax(k).setHi(ev(pr[1])); const y = ax(k), r = JSON.parse(V().cfgJson).search.space_overrides[k];
        if (r) need(r[0] <= r[1], k + ': lo <= hi ' + JSON.stringify(r)); resolveAll(V(), name + ' ' + k + ' ' + pr); record(name + ' ' + k + ' ' + pr, P2); }); }
    if (x.levelsOn) x.levels.forEach((l, i) => { ax(k).levels[i].pick(); resolveAll(V(), name + ' ' + k + ' level ' + i); record(name + ' ' + k + ' level ' + i, P2); });
    ax(k).sugg.forEach((g, i) => { const g2 = ax(k).sugg[i]; if (g2) { g2.apply(); resolveAll(V(), name + ' ' + k + ' suggestion ' + g.kind); record(name + ' ' + k + ' sugg ' + g.kind, P2); } });
    preset(name);
  });
});
// the code's ranges: no override at all
preset('Giulia'); preset('Code’s ranges'); J = blk();
need(deq(J.search.space_overrides, {}) && V().cfgValid && ax('head_pool_ops').status === 'A1: held at mean + max + std', 'the code\'s ranges: no override, the pooling pinned');
record('code ranges', 'giulia');
// the GP's budget
preset('Giulia'); V().gpItems[0].set(ev(80)); need(blk().search.n_initial_points === 80, 'initial points 80');
V().gpSugg(); need(blk().search.n_initial_points === Math.round(3.8 * 13), 'Giulia\'s ratio over 13 free axes: ' + blk().search.n_initial_points);
need(/Reference ratio: 50 initial points over 13 free axes, about 3.8 per free axis/.test(V().gpNote), 'the budget note');
// the clipboard: no clipboard here, so the label says to select the text
V().copyCfg(); need(V().copyLabel === 'Select the text to copy', 'copy without a clipboard: ' + V().copyLabel);
// a map cell sets depth and multiplier in ONE update (React batches setState: two calls in a row lost the first)
class Batched extends Component { setState(u) { (this._q = this._q || []).push(u); }
  flush() { const q = this._q || []; this._q = []; q.forEach(u => DCLogic.prototype.setState.call(this, u)); } }
const bz = new Batched({}); bz.setState({ mode: 'space' }); bz.flush();
const cell = d => bz.renderVals().mapRows.find(r => r.d === String(d)).cells.find(cl => cl.aria.indexOf('multiplier 2.5:') >= 0);
cell(5).pick(); bz.flush();
need(bz._hp().d === 5 && Math.abs(bz._hp().wm - 2.5) < 1e-9, 'a map cell sets both under batching: d ' + bz._hp().d + ' wm ' + bz._hp().wm);
cell(7).pick(); bz.flush(); need(bz._hp().d === 5, 'a cell outside the drawing changes nothing');
need(cell(7).cur === 'default' && /outside what the drawing shows/.test(cell(7).aria), 'the outside cell says so');
clearTimeout(bz._hpT); clearTimeout(bz._spT);
// back to the model
V().toModel(); v = V(); need(v.tabModel && Object.keys(v).indexOf('spBlocks') < 0, 'back to the model tab'); resolveAll(v, 'model tab again');
fs.writeFileSync('/home/claude/work/builder/space_cases.json', JSON.stringify(cases));
console.log('space cases written:', cases.length);
// boot with a stub renderer injected into the engine's host
const orig = Component.prototype._engine;
c._engine = function (THREE, canvas, host) { return orig.call(this, THREE, canvas, Object.assign(host, {
  renderer: { setPixelRatio() {}, setSize() {}, render() {}, dispose() {}, shadowMap: {} }, noPost: 1, noEnv: 1, noControls: 1, noLoop: 1, makeCanvas: stubCanvas })); };
c.setState({ hov: null, pal: 'olive', view: { loss: true, range: false, ghosts: true, labels: true } });
const cv = stubCanvas();
c.renderVals().setCanvas(cv);
need(!!c._eng && !(c.state && c.state.err), 'engine booted (' + (c.state && c.state.err) + ')');
if (c._eng) {
  for (let i = 0; i < 40; i++) c._eng._t.tick(0.05);
  c._go('block:2'); for (let i = 0; i < 40; i++) c._eng._t.tick(0.05);
  need(c.state.focus === 'block:2' && c.state.ops.length > 0, 'focus from the panel reaches the engine and comes back with ' + (c.state.ops || []).length + ' operations');
  v = c.renderVals(); resolveAll(v, 'block open');
  need(v.ops.length === c.state.ops.length, 'operations listed in the inspector');
  v.ops[1].go(); for (let i = 0; i < 30; i++) c._eng._t.tick(0.05);
  need(c.state.focus === 'block:2/c1', 'an operation opened from the inspector');
  resolveAll(c.renderVals(), 'operation open');
  c.renderVals().up(); for (let i = 0; i < 30; i++) c._eng._t.tick(0.05);
  need(c.state.focus === 'block:2', 'up one level (got ' + c.state.focus + ')');
  const sl = c.renderVals().sections[0].items.find(x => x.id === 'c-wm');
  sl.set({ target: { value: '2.5' } });
  await_(250); for (let i = 0; i < 60; i++) c._eng._t.tick(0.05);
  need(Math.abs(c._eng._t.cur.A.hp.wm - 2.5) < 1e-9, 'the slider reached the engine (wm ' + c._eng._t.cur.A.hp.wm + ')');
  const calls = []; const sr = c._eng.setRangeBox; c._eng.setRangeBox = function (b) { calls.push(b); return sr.apply(this, arguments); };
  c.renderVals().toSpace(); preset('Giulia'); await_(0); if (c._spT && c._spT._onTimeout) c._spT._onTimeout();
  for (let i = 0; i < 40; i++) c._eng._t.tick(0.05);
  const last = calls[calls.length - 1];
  need(calls.length >= 1 && last.lo.d === 3 && last.hi.d === 5 && Math.abs(last.lo.wm - 1.5) < 1e-9 && Math.abs(last.hi.wm - 3.0) < 1e-9, 'the space\'s box reaches the drawing: ' + JSON.stringify(last && [last.lo, last.hi]));
  resolveAll(c.renderVals(), 'space tab with the engine'); c.renderVals().toModel();
  c.renderVals().play(); need(c.state.playing === true, 'forward pass started');
  for (let i = 0; i < 300; i++) c._eng._t.tick(0.05);
  need(c.state.playing === false, 'forward pass ended');
  c.renderVals().setCanvas(null); need(!c._eng, 'unmount disposes the engine');
}
function await_(ms) { const t = Date.now() + ms; while (Date.now() < t) {} if (c._hpT && c._hpT._onTimeout) { c._hpT._onTimeout(); } }
// ---------------------------------------------------------------- purposes (D-205), layers of use (D-184), explanations
// (D-202), the synthetic preset and the tutorials (D-202 wave 2)
console.log('original checks (expert layer, set-up): ' + (fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n);
const n0 = n, f0 = fails;
const IDS = JSON.parse(fs.readFileSync('/home/claude/work/proto/shared/explain_ids.json', 'utf8'));
const ALLIDS = new Set([].concat(...Object.values(IDS.groups)));
const LAYERS = ['guided', 'standard', 'expert', 'author'], NSEC = { guided: 1, standard: 4, expert: 7, author: 9 };
const MODEL_IDS = ['depth_exponent', 'width_multiplier', 'block_family', 'embedding_size', 'head_fusion', 'head_pool_ops', 'dropout',
  'num_transforms', 'hidden_features', 'conditioner_hidden_layers', 'num_bins', 'members', 'dsn_on', 'log10_lambda_dsn', 'margin',
  'mining_strategy', 'rep_on', 'log10_lambda_rep', 'n_posterior_draws', 'warmup_frac_rep', 'lr', 'one_minus_beta1', 'weight_decay', 'batch_size_npe'];
const AXIS_IDS = ['depth_exponent', 'width_multiplier', 'block_family', 'embedding_size', 'head_fusion', 'dropout', 'head_pool_ops', 'dsn_on',
  'log10_lambda_dsn', 'loss_type', 'mining_strategy', 'margin', 'angular_alpha_deg', 'lambda_sep', 'rep_on', 'log10_lambda_rep', 'warmup_frac_rep',
  'n_posterior_draws', 'hidden_features', 'num_transforms', 'lr', 'one_minus_beta1', 'weight_decay', 'batch_size_npe'];
const SPACE_IDS = ['campaign', 'shape_anchor_p', 'shape_anchor_d_theta', 'shape_anchor_embedding_dim', 'n_initial_points', 'gp_rounds', 'trials_per_round',
  'searched_or_held', 'stem_width', 'group_width', 'groupnorm', 'kernels_strides', 'num_bins', 'strict_semihard', 'sep_warmup_frac', 'one_minus_beta2'].concat(AXIS_IDS);
const SUMMARY_IDS = ['campaign', 'searched_or_held', 'n_initial_points', 'gp_rounds', 'trials_per_round'];
// events that change nothing of the model or the space: navigation, views, layer, purpose, palette, sections, "i", tours
const NAV = new Set(['sec.toggle', 'b.toggle', 'c.go', 'o.go', 'k.go', 'up', 'reset', 'play', 'tLoss', 'tRange', 'tGhosts', 'tLabels', 'p.pick', 'ly.pick',
  'pu.pick', 'toModel', 'toSpace', 'exClose', 'showWarn', 'tourMenu', 'ti.pick', 'tvDo', 'tvNext', 'tvBack', 'tvEnd']);
const AXIS_EDIT = new Set(['x.toSearch', 'x.toHold', 'x.setLo', 'x.setHi', 'x.setV', 'l.pick', 'g3.apply']);
const isEx = h => /(^|\.)ex$/.test(h);
need(/\.mb-i\{[^}]*width:38px;height:38px/.test(html), 'the "i" button is a 38 px target');
{ const stat = markup.replace(/<style>[\s\S]*?<\/style>/, '').match(/S-A\d[\w-]*|Giulia|LindDUP|\bD-\d{2,3}\b/gi); need(!stat, 'the static markup names no search identifier, project or decision: ' + JSON.stringify(stat)); }
need(html.indexOf('<a class="mb-chip" href="Arms.dc.html">The three arms</a>') > 0 && html.indexOf('<a class="mb-chip" href="Preprocess.dc.html">Preprocessing</a>') > 0, 'the two links');
need(/"layer":\{"editor":"enum","options":\["guided","standard","expert","author"\],"default":"expert"\}/.test(html), 'prop layer, default expert');
need(/"purpose":\{"editor":"enum","options":\["setup","loaded"\],"default":"setup"\}/.test(html), 'prop purpose, default setup');
need(html.indexOf('expert layer</p>') < 0 && markup.indexOf('{{ layerSub }}') > 0, 'the subtitle names the current layer');
const cl = new Component({});
cl.setState({ hp: null }); need(cl._layer() === 'expert' && cl._purpose() === 'setup' && cl.renderVals().layerSub === 'Expert layer', 'defaults: expert, set-up');
need(new Component({ layer: 'guided' })._layer() === 'guided' && new Component({ purpose: 'loaded' })._purpose() === 'loaded', 'props layer and purpose read');
cl.renderVals().layers.forEach(q => { q.pick(); need(cl._layer() === q.label.toLowerCase() && cl.renderVals().layerSub === q.label + ' layer', 'layer chip ' + q.label); });
cl.renderVals().purposes.forEach((q, i) => { q.pick(); need(cl._purpose() === ['setup', 'loaded'][i], 'purpose chip ' + q.label); });
const noI = [], exBad = [];
function allOpen(sp) { sp.open = { encoder: true, dsn_loss: true, replicate: true, flow: true, optimiser: true }; return sp; }
const MAINS = Object.keys(NAMES.campaigns).filter(k => NAMES.campaigns[k].main).map(k => NAMES.campaigns[k].label);
const ALLL = Object.keys(NAMES.campaigns).map(k => NAMES.campaigns[k].label);
function checkState(L, P, mode, tag) {
  const vv = cl.renderVals(); resolveAll(vv, tag); const info = LAST;
  const ids = new Set();
  info.ex.forEach(e => { need(typeof e.fn === 'function' && /^Explain \S/.test(e.aria || ''), tag + ': i ' + e.hole + ' has a function and an aria-label (' + e.aria + ')');
    e.fn(); const w = cl.renderVals(), pid = cl.state.param; ids.add(pid);
    if (!(ALLIDS.has(pid) && w.exOn && w.exFound && w.exN === NSEC[L])) exBad.push(tag + ' ' + e.hole + ' -> ' + pid + ' found ' + w.exFound + ' sections ' + w.exN); });
  need(info.ex.length > 0, tag + ': i buttons rendered (' + info.ex.length + ')');
  info.pidItems.forEach(it => { if (!info.hit.has(it)) noI.push(tag + ' item ' + it.pid); });
  const summary = P === 'loaded' || L === 'guided';
  const want = mode === 'model' ? MODEL_IDS : (summary ? SUMMARY_IDS : SPACE_IDS);
  want.forEach(id => { if (!ids.has(id)) noI.push(tag + ' ' + id); });
  ids.forEach(id => need(want.indexOf(id) >= 0 || (L === 'author' && mode === 'space'), tag + ': unexpected i ' + id));
  resolveAll(cl.renderVals(), tag + ' with a card');
  const edits = info.evs.filter(e => !isEx(e.h) && !NAV.has(e.h)), names = [...new Set(edits.map(e => e.h))];
  if (P === 'loaded') need(info.inputs === 0 && edits.length === 0, tag + ': a loaded model has no editable control (' + info.inputs + ' inputs, ' + JSON.stringify(names) + ')');
  else if (L === 'guided') {
    if (mode === 'model') need(info.inputs === 0 && edits.length === 0, tag + ': guided "One model" is read only (' + info.inputs + ' inputs, ' + JSON.stringify(names) + ')');
    else need(info.inputs === 0 && edits.every(e => e.h === 'pq.pick' || e.h === 'cq.pick') && names.length === 2, tag + ': guided edits the presets and the main searches only ' + JSON.stringify(names));
  } else if (L === 'standard') {
    if (mode === 'model') need(info.inputs === 7 && vv.sections.every(q => q.items.every(c => c.edit === ['Encoder · DSN', 'Flow · NPE', 'Ensemble'].indexOf(q.title) >= 0)), tag + ': standard edits the encoder, flow and ensemble (' + info.inputs + ' inputs)');
    else { const okB = b => !!b && (b.key === 'encoder' || b.key === 'flow');
      need(edits.every(e => e.h === 'pq.pick' || e.h === 'cq.pick' || e.h === 'cl.pick' || (AXIS_EDIT.has(e.h) && okB(e.b))) && info.inputB.every(okB) && info.inputs > 0
        && edits.some(e => AXIS_EDIT.has(e.h) && e.b.key === 'flow') && edits.some(e => e.h === 'cl.pick'),
        tag + ': standard edits presets, main searches, the encoder\'s and the flow\'s axes and the map only ' + JSON.stringify(edits.filter(e => !(e.h === 'pq.pick' || e.h === 'cq.pick' || e.h === 'cl.pick' || (AXIS_EDIT.has(e.h) && okB(e.b)))).map(e => e.h + '@' + (e.b && e.b.key)))); }
  } else need(info.inputs > 0, tag + ': controls present');
  if (mode === 'space') { const vs = cl.renderVals(), deep = P === 'setup' && (L === 'expert' || L === 'author');
    need(vs.cfgJsonOn === deep && vs.spAuthorOn === (P === 'setup' && L === 'author') && vs.spLoaded === (P === 'loaded'), tag + ': JSON block, author lines and the loaded line by purpose and layer');
    if (P === 'setup') { const shown = vs.spCamps.map(q => q.label);
      need(deep ? shown.length === 6 && ALLL.every(x => shown.indexOf(x) >= 0) : shown.length === 3 && MAINS.every(x => shown.indexOf(x) >= 0), tag + ': searches shown ' + JSON.stringify(shown)); } }
  // the setters refuse for a loaded model
  if (P === 'loaded') { const h0 = JSON.stringify(cl._hp()), s0 = JSON.stringify(cl._sp());
    cl._setHP('d', cl._hp().d === 4 ? 5 : 4); cl._setHPs({ K: 9, M: 2 }); const sp2 = JSON.parse(s0); sp2.gp.n_initial_points = 99; cl._setSp(sp2, false); cl._pickPreset('linddup');
    need(JSON.stringify(cl._hp()) === h0 && JSON.stringify(cl._sp()) === s0, tag + ': _setHP, _setHPs, _setSp and the presets refuse'); }
}
['setup', 'loaded'].forEach(P => LAYERS.forEach(L => ['giulia', 'linddup', 'synth'].forEach(pname => ['model', 'space'].forEach(mode => {
  cl.setState({ purpose: 'setup' }); clearTimeout(cl._spT); clearTimeout(cl._hpT);
  cl.setState({ layer: L, mode, param: null, focus: 'model', ops: [], hp: null, open: { enc: true, flow: true, ens: true, loss: true, opt: true },
                sp: allOpen(cl._spFrom(pname)), purpose: P });
  checkState(L, P, mode, P + '/' + L + '/' + pname + '/' + mode);
  if (mode === 'model' && pname === 'giulia') ['win', 'enc', 'stage:1', 'block:2', 'head', 'flow', 'tr:2', 'post', 'loss:dsn'].forEach(p => {
    cl.setState({ focus: p, ops: [{ name: 'Convolution', sub: '16 × 64', params: 768, op: 'conv' }] }); const w = cl.renderVals(), D = cl._desc(p, cl._arch(cl._hp()), cl._hp());
    resolveAll(w, P + ' ' + L + ' focus ' + p);
    const deep = L === 'expert' || L === 'author';
    need(w.whatS.length > 0 && w.hasWhy === !!D.why && w.hasHere === (L !== 'guided' && !!D.here) && w.showNums === (deep && D.nums.length > 0) && w.hasOps === deep,
      P + ' ' + L + ' focus ' + p + ': the description gated (here ' + w.hasHere + ', nums ' + w.showNums + ', ops ' + w.hasOps + ')'); });
}))));
// a held axis outside the encoder and the flow, and a variant search, read in the standard and guided layers
cl.setState({ layer: 'expert', mode: 'space', sp: allOpen(cl._spFrom('giulia')), param: null, purpose: 'setup' });
cl.renderVals().spCamps.find(q => q.label === NAMES.campaigns['S-A2'].label).pick();
const axk = k => { for (const b of cl.renderVals().spBlocks) for (const x of b.axes) if (x.key === k) return x; };
axk('lr').toHold(); clearTimeout(cl._spT);
['standard', 'guided', 'author'].forEach(L => { cl.setState({ layer: L }); checkState(L, 'setup', 'space', 'setup/' + L + '/giulia+variant+lr held/space');
  if (L === 'standard') { const x = axk('lr'); need(x.roOn && x.roNum && x.roMode === 'Held' && x.bandW === '0.00' && !x.editOn, 'standard: a held optimiser axis drawn read only'); }
  need(new RegExp(NAMES.campaigns['S-A2'].label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).test(cl.renderVals().spSearchesText || cl.renderVals().spSum.map(r => r.v).join(' ')), L + ': the variant search selected is named'); });
clearTimeout(cl._spT); clearTimeout(cl._hpT);
need(exBad.length === 0, 'every i opens a found explanation with the layer\'s sections: ' + exBad.slice(0, 5).join(' | '));
need(noI.length === 0, 'parameters shown without an i button: ' + JSON.stringify(noI.slice(0, 20)));
console.log('parameters shown without an i button: ' + JSON.stringify(noI));
// ---------------------------------------------------------------- the synthetic preset: synth.json's keys, one by one
const SJ = JSON.parse(fs.readFileSync(PROJ + 'synth/synth.json', 'utf8'));
const strip = o => Array.isArray(o) ? o.map(strip) : (o && typeof o === 'object' ? Object.keys(o).filter(k => k[0] !== '_').reduce((a, k) => (a[k] = strip(o[k]), a), {}) : o);
const SJS = strip(SJ);
const cs = new Component({});
const VS = () => cs.renderVals(), blkS = () => JSON.parse(VS().cfgJson);
const axS = k => { for (const b of VS().spBlocks) for (const x of b.axes) if (x.key === k) return x; return null; };
function recordS(tag) { const vv = VS(), D = cs._spDerived(cs._sp());
  cases.push({ tag, project: 'synth', block: JSON.parse(vv.cfgJson), valid: vv.cfgValid, probs: D.probs.map(p => ({ text: p.text, sev: p.sev, axis: p.axis })), free: D.free, d_theta: cs._sp().shape.d_theta }); }
function presetS() { VS().spPresets.find(p => p.label === NAMES.presets.synth).pick(); clearTimeout(cs._spT); }
cs.setState({ mode: 'space' }); presetS();
let JS1 = blkS();
need(VS().cfgValid, 'synthetic preset valid: ' + VS().cfgProbs.map(p => p.text).join(' | '));
KEYS.forEach(k => need(deq(JS1.search[k], SJS.search[k]), 'synthetic: search.' + k + ' ' + JSON.stringify(JS1.search[k]) + ' vs ' + JSON.stringify(SJS.search[k])));
need(deq(JS1.synthetic.searches, SJS.synthetic.searches), 'synthetic: synthetic.searches as synth.json ' + JSON.stringify(JS1.synthetic.searches));
need(!('campaign' in JS1.search) && !('arm' in JS1.search) && !('searches' in JS1) && Object.keys(JS1).join() === 'synthetic,search', 'synthetic: no search.campaign, search.arm or searches');
need(deq(cs._synthRuns(['S-A1', 'S-A2-only', 'S-A5-only'], cs._sp().synth.real).map(r => Object.assign(r, { alt_best_fit: false })), SJS.synthetic.searches), 'the rule for the synthetic searches gives synth.json\'s five');
need(deq(cs._sp().synth.real.map(r => [r.name, r.pi]), SJS.synthetic.real.map(r => [r.name, r.pi])), 'the cohorts as synthetic.real: R0 at pi 0, R3 at pi 0.3');
need(/R0/.test(VS().spCampNote) && /R3/.test(VS().spCampNote), 'the searches\' note names the cohorts');
recordS('synth');
VS().spCamps.find(q => q.label === NAMES.campaigns['S-A5-only'].label).pick(); clearTimeout(cs._spT);
need(deq(blkS().synthetic.searches.map(q => q.name), ['S-A1', 'S-A2-R0', 'S-A2-R3']), 'A5 off: its two searches go ' + JSON.stringify(blkS().synthetic.searches.map(q => q.name)));
recordS('synth A5 off');
VS().spCamps.find(q => q.label === NAMES.campaigns['S-A2'].label).pick(); clearTimeout(cs._spT);
need(new Set(blkS().synthetic.searches.map(q => q.name)).size === blkS().synthetic.searches.length, 'a variant beside its main search: unique names ' + JSON.stringify(blkS().synthetic.searches.map(q => q.name)));
recordS('synth A2 variant on');
presetS();
VS().spBlocks.map(b => b.axes).flat().forEach(x0 => { const k = x0.key; if (!axS(k).canEdit) { resolveAll(VS(), 'synth ' + k); return; }
  axS(k).toHold(); clearTimeout(cs._spT); resolveAll(VS(), 'synth ' + k + ' held'); recordS('synth ' + k + ' held');
  axS(k).toSearch(); clearTimeout(cs._spT); const x = axS(k);
  if (x.dualOn) [[x.min, x.max], [(x.min + x.max) / 2, x.max]].forEach(pr => { axS(k).setLo(ev(pr[0])); axS(k).setHi(ev(pr[1])); clearTimeout(cs._spT); resolveAll(VS(), 'synth ' + k + ' ' + pr); recordS('synth ' + k + ' ' + pr); });
  if (x.levelsOn) x.levels.forEach((l, i) => { axS(k).levels[i].pick(); clearTimeout(cs._spT); recordS('synth ' + k + ' level ' + i); });
  axS(k).sugg.forEach((g, i) => { const g2 = axS(k).sugg[i]; if (g2) { g2.apply(); clearTimeout(cs._spT); resolveAll(VS(), 'synth ' + k + ' sugg ' + g.kind); recordS('synth ' + k + ' sugg ' + g.kind); } });
  presetS(); });
clearTimeout(cs._spT); clearTimeout(cs._hpT);
fs.writeFileSync('/home/claude/work/builder/space_cases.json', JSON.stringify(cases));
console.log('space cases written, with the synthetic project\'s:', cases.length);
// ---------------------------------------------------------------- the tutorials
const TJ = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/builder.tours.json', 'utf8'));
const MD = fs.readFileSync('/home/claude/work/proto/tours/builder.md', 'utf8');
const ct = new Component({});
const DO = ct._tourDo(), OKM = ct._tourOk();
need(typeof TJ.data === 'string' && TJ.data.length > 20 && TJ.frame === 'Builder', 'the tour file: frame and data');
need(new Set(TJ.tours.map(t => t.id)).size === TJ.tours.length, 'tour ids unique');
const STATIC_T = new Set((markup.match(/data-tour="([^"{]+)"/g) || []).map(x => x.slice(11, -1)));
const DYN_T = [/^sec-(enc|flow|ens|loss|opt)$/, /^blk-[a-z_]+$/, /^ax-[a-z0-9_]+$/];   // the data-tour holes: sec.tour, b.tour, x.tour
TJ.tours.forEach(t => { need(t.title && t.about && t.minutes > 0 && t.steps.length > 0, t.id + ': title, about, minutes, steps');
  t.steps.forEach((s, i) => { const tg = t.id + '#' + (i + 1);
    need(!!s.title && LAYERS.every(L => typeof s.text[L] === 'string' && s.text[L].trim().length > 3), tg + ': a title and four layer texts');
    need(STATIC_T.has(s.target) || DYN_T.some(r => r.test(s.target)), tg + ': target ' + s.target + ' is a data-tour of the markup');
    need(!s.action || typeof DO[s.action] === 'function', tg + ': action ' + s.action + ' exists');
    need(!s.expect || typeof OKM[s.expect] === 'function', tg + ': predicate ' + s.expect + ' exists'); }); });
// the forbidden names in the tours and the page; the page ASCII; its steps one to one with the tours'
const bad = re => (JSON.stringify(TJ) + '\n' + MD).match(re);
need(!bad(/S-A\d[\w-]*|Giulia|LindDUP|\bD-\d{2,3}\b/gi), 'no code identifier, project name or decision ID in the tours or the page: ' + JSON.stringify(bad(/S-A\d[\w-]*|Giulia|LindDUP|\bD-\d{2,3}\b/gi)));
need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
{ const parts = MD.split(/^## Tour \d+: /m).slice(1);
  need(parts.length === TJ.tours.length, 'the page has one section per tour (' + parts.length + ')');
  parts.forEach((p, k) => { const t = TJ.tours[k], title = p.split('\n')[0], steps = (p.match(/^\d+\. \*\*(.+?)\*\*:/gm) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\*\*:$/, ''));
    need(t && title === t.title && steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title) && /In more detail: /.test(p), 'page tour ' + (k + 1) + ' matches: ' + title + ' ' + steps.length); }); }
need(/## The synthetic tutorial data/.test(MD) && /withheld/.test(MD) && /R0/.test(MD) && /R3/.test(MD), 'the page says what the synthetic data are');
// the coach card never covers its target: the placement function
{ const v = { l: 0, t: 0, r: 1440, b: 900 }, c = { w: 340, h: 230 };
  [[1200, 700, 1420, 880], [20, 700, 300, 880], [500, 300, 900, 600], [0, 0, 1440, 900]].forEach(q => { const t = { left: q[0], top: q[1], right: q[2], bottom: q[3] }, p = ct._cardPlace(t, c, v);
    const ov = Math.max(0, Math.min(p.x + c.w, t.right) - Math.max(p.x, t.left)) * Math.max(0, Math.min(p.y + c.h, t.bottom) - Math.max(p.y, t.top));
    need(q[2] - q[0] >= 1400 || ov === 0, 'the card avoids a target at ' + q + ' (' + p.x + ', ' + p.y + ')'); }); }
// walking every tour from every layer and purpose, with the engine running on a stub renderer
const REQUIRED = ['drawing', 'crumbs', 'inspector', 'up', 'hud', 'play', 'chip-loss', 'chip-range', 'chip-ghosts', 'chip-labels', 'view-tools',   // the drawing, its HUD, the view
  'tab-model', 'tab-space', 'sec-enc', 'sec-flow', 'sec-ens', 'sec-loss', 'sec-opt',                                                       // the left panel: tabs, sections
  'layers', 'purpose', 'palettes', 'links', 'tutorials', 'excard',                                                                         // the top bar, the card
  'sp-summary', 'sp-presets', 'sp-searches', 'sp-anchors', 'sp-blocks', 'ax-dropout', 'ax-margin', 'blk-dsn_loss', 'sp-map', 'sp-fixed', 'sp-gp', // the space
  'cfg', 'cfg-json', 'cfg-copy', 'cfg-author'];                                                                                             // the configuration card
const visited = new Set(), walkBad = [];
function bootT(L, P) { const w = new Component({}); w._engine = c._engine; w.setState({ layer: L, purpose: P }); w.renderVals().setCanvas(stubCanvas()); return w; }
function settle(w) { for (let k = 0; k < 3; k++) { if (w._hpT && w._hpT._onTimeout) w._hpT._onTimeout(); if (w._spT && w._spT._onTimeout) w._spT._onTimeout(); if (w._eng) for (let i = 0; i < 40; i++) w._eng._t.tick(0.05); } }
['setup', 'loaded'].forEach(P => LAYERS.forEach(L => TJ.tours.forEach(t => {
  const w = bootT(L, P), tag0 = P + '/' + L + '/' + t.id;
  if (!w._eng) { walkBad.push(tag0 + ': no engine'); return; }
  w.renderVals().tourItems.find(q => q.id === t.id).pick();
  t.steps.forEach((s, i) => { const tg = tag0 + '#' + (i + 1); let v = w.renderVals();
    if (!(w.state.tour && w.state.tour.i === i)) { walkBad.push(tg + ': not at the step'); return; }
    resolveAll(v, tg); if (!LAST.tours.has(s.target)) walkBad.push(tg + ': target ' + s.target + ' not rendered');
    else visited.add(s.target);
    if (v.tvStepTitle !== s.title || v.tvCount !== (i + 1) + ' of ' + t.steps.length || !v.tvTextS.length) walkBad.push(tg + ': the card');
    if (s.expect) {
      if (!(v.tvWaiting && v.tvHasAction && !v.tvCanNext)) walkBad.push(tg + ': passed before its action');
      v.tvNext(); if (w.state.tour.i !== i) walkBad.push(tg + ': Next passed a waiting step');
      v.tvDo(); settle(w); v = w.renderVals();
      if (!v.tvCanNext || v.tvWaiting) walkBad.push(tg + ': the action did not satisfy ' + s.expect);
      resolveAll(v, tg + ' done');
      if (!LAST.tours.has(s.target)) walkBad.push(tg + ': target ' + s.target + ' gone after the action');
    } else if (!v.tvCanNext || v.tvHasAction) walkBad.push(tg + ': a reading step must pass at once');
    v.tvNext(); settle(w); });
  if (w.state.tour !== null) walkBad.push(tag0 + ': the tour did not end');
  w.renderVals().setCanvas(null); clearTimeout(w._hpT); clearTimeout(w._spT); clearTimeout(w._cpT); })));
need(walkBad.length === 0, 'every tour walks to its end from every layer and purpose: ' + walkBad.slice(0, 8).join(' | '));
const missing = REQUIRED.filter(x => !visited.has(x));
need(missing.length === 0, 'the tours visit every panel, tab and control group: missing ' + JSON.stringify(missing));
console.log('tour targets visited: ' + visited.size + '; required not visited: ' + JSON.stringify(missing));
// the tours' texts and the page pass the identifier scan of the rendered values too
need(VIOL.size === 0, 'no code identifier, project name or decision ID in any rendered value: ' + [...VIOL].slice(0, 8).join(' | '));
console.log('identifiers found in rendered values: ' + VIOL.size);
need(ARIA_N.n > 1000 && ARIA_BAD.size === 0 && !/aria-label="[^"{]*[_^]\{/.test(markup), 'no aria-label carries a _{ } or ^{ } mark (' + ARIA_N.n + ' read): ' + [...ARIA_BAD].slice(0, 6).join(' | '));
console.log('aria-labels read: ' + ARIA_N.n + ', with a mark: ' + ARIA_BAD.size);
console.log('layer, purpose and tour checks: ' + ((fails - f0) ? 'SOME FAILED ' : 'ALL PASS ') + (n - n0 - (fails - f0)) + '/' + (n - n0));
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
