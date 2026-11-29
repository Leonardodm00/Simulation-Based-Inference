// node arms_check.js : the Arms frame's component, run with a stand-in for the canvas runtime's DCLogic (the pattern of
// builder/frame_check.js).  Resolves every hole of the markup in every state (3 arms x 4 layers x 4 palettes x every
// animation step, at its middle and its end), drives every control, advances the animation with a stubbed clock and a
// stubbed requestAnimationFrame, stops it when hidden and on unmount, paints every state to a recording canvas, checks
// the scene's gradient routes against the code, checks the code citations against the code, checks the explanations
// (found === true for every id shown) and the display-name rules (D-203).  Logic only: nothing is rendered.
const fs = require('fs'), path = require('path');
const FRAME = process.argv[2] || '/home/claude/work/viewer_mock/project/Arms.dc.html', TOOL = '/home/claude/tool/';
const html = fs.readFileSync(FRAME, 'utf8');
const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>'));
const script = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
const code = script.slice(script.indexOf('>') + 1);
const IDS = require('/home/claude/work/proto/shared/explain_ids.json');
const ALLIDS = [].concat(...Object.values(IDS.groups));
const armsStory = require('./arms_story.js');
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails < 40) console.log('FAIL', m); } }

// ---------------------------------------------------------------- stubs: clock, rAF, document, observers, media
let clock = 1000, rafQ = [], rafSeq = 0;
Object.defineProperty(globalThis, 'performance', { value: { now: () => clock }, configurable: true, writable: true });
global.requestAnimationFrame = fn => { const id = ++rafSeq; rafQ.push({ id, fn }); return id; };
global.cancelAnimationFrame = id => { rafQ = rafQ.filter(r => r.id !== id); };
function runFrames(k, dt) { for (let i = 0; i < k; i++) { clock += dt; const q = rafQ; rafQ = []; q.forEach(r => r.fn(clock)); } }
const listeners = {};
global.document = { hidden: false, addEventListener(t, f) { (listeners[t] = listeners[t] || []).push(f); },
  removeEventListener(t, f) { listeners[t] = (listeners[t] || []).filter(g => g !== f); } };
global.window = global; let reduced = false;
window.matchMedia = q => ({ matches: reduced && /reduce/.test(q) });
const observers = [];
window.ResizeObserver = class { constructor(f) { this.f = f; this.on = true; observers.push(this); } observe() {} disconnect() { this.on = false; } };
window.IntersectionObserver = class { constructor(f) { this.f = f; this.on = true; observers.push(this); } observe() {} disconnect() { this.on = false; } };
window.devicePixelRatio = 2;
let drawn = [];
function stubCanvas() {
  const ctx = new Proxy({}, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return t => ({ width: 7 * String(t).length });
    if (k === 'fillText') return t => drawn.push(String(t)); return () => {}; }, set(o, k, v) { o[k] = v; return true; } });
  return { width: 0, height: 0, getContext: () => ctx, style: {},
           parentElement: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 1000, height: 600 }) } };
}
class DCLogic { constructor(props) { this.props = props || {}; this.state = null; }
  setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); if (this.componentDidUpdate) this.componentDidUpdate(); } }
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);

// ---------------------------------------------------------------- the markup evaluator (as frame_check.js)
function tokens(src) { const re = /<(\/?)(sc-for|sc-if)([^>]*)>|\{\{\s*([^}\s]+)\s*\}\}|data-tour="([^"]+)"/g; const out = []; let m;
  while ((m = re.exec(src)) !== null) out.push(m[5] ? { tour: m[5] } : m[4] ? { hole: m[4] } : { close: !!m[1], tag: m[2], attrs: m[3] }); return out; }
const TOK = tokens(markup);
need(!/<sc-(if|for)(?![^>]*hint-placeholder)/.test(markup), 'every sc-if and sc-for carries its hint');
function resolveAll(vals, tag) {
  const unresolved = new Set(), notList = new Set(), events = new Set(), rendered = new Set();
  function look(p, sc) { const parts = p.split('.'); if (parts[0] === 'true') return true; if (parts[0] === 'false') return false;
    let v, found = false; for (let i = sc.length - 1; i >= 0; i--) if (parts[0] in sc[i]) { v = sc[i][parts[0]]; found = true; break; }
    if (!found) v = vals[parts[0]];
    for (let i = 1; i < parts.length; i++) v = v == null ? undefined : v[parts[i]]; return v; }
  function block(i) { let depth = 0; for (let k = i; k < TOK.length; k++) { const t = TOK[k]; if (t.hole || t.tour) continue;
      if (!t.close) depth++; else { depth--; if (depth === 0) return k; } } return TOK.length - 1; }
  function run(a, b, sc) {
    for (let i = a; i < b; i++) { const t = TOK[i];
      if (t.tour) { rendered.add(t.tour); continue; }
      if (t.hole) { const v = look(t.hole, sc); if (v === undefined) unresolved.add(t.hole); continue; }
      if (t.close) continue;
      const end = block(i);
      if (t.tag === 'sc-if') { const cond = /value="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], cv = look(cond, sc);
        if (cv === undefined) unresolved.add(cond); if (cv) run(i + 1, end, sc); }
      else { const list = /list="\{\{\s*([^}\s]+)\s*\}\}"/.exec(t.attrs)[1], as = /as="([^"]+)"/.exec(t.attrs)[1], arr = look(list, sc);
        if (!Array.isArray(arr)) notList.add(list); else arr.forEach((it, ix) => { const s2 = {}; s2[as] = it; s2.$index = ix; run(i + 1, end, sc.concat([s2])); }); }
      i = end; }
  }
  run(0, TOK.length, [{}]);
  need(unresolved.size === 0 && notList.size === 0, tag + ': unresolved ' + JSON.stringify([...unresolved]) + ' not lists ' + JSON.stringify([...notList]));
  return rendered;
}
// every event hole names a function in renderVals or in a list item
const EVENTS = [...markup.matchAll(/on(?:Click|Change)="\{\{\s*([^}\s]+)\s*\}\}"/g)].map(m => m[1]);
// all visible strings of a value tree (segment lists joined)
function strings(v, out) { out = out || [];
  if (typeof v === 'string') out.push(v);
  else if (Array.isArray(v)) { if (v.length && v.every(x => x && typeof x === 'object' && 't' in x)) out.push(v.map(x => x.t).join('')); else v.forEach(x => strings(x, out)); }
  else if (v && typeof v === 'object') Object.keys(v).forEach(k => { if (!/^(bg|fg|bd|ring|ground|accent|pal|id)$/.test(k)) strings(v[k], out); });
  return out; }
const BANNED = [/S-A\d/, /Giulia|LindDUP/i, /\bD-\d{2,3}\b/];
function banned(list, tag) { const bad = list.filter(s => BANNED.some(re => re.test(s))); need(bad.length === 0, tag + ': banned text ' + JSON.stringify(bad.slice(0, 3))); }
const FORMULA = /[_^]\{|=|\\/;

// ---------------------------------------------------------------- 1. the code says what the frame says
const src = f => fs.readFileSync(TOOL + f, 'utf8');
const RUN = src('hpc/joint/stage3/run_joint_arms.py'), TR = src('hpc/joint/stage2/joint_train.py'),
      LS = src('hpc/joint/stage2/joint_losses.py'), MD = src('hpc/joint/stage2/joint_model.py'), BT = src('hpc/joint/stage2/joint_batches.py');
const TRUTH = [
  [RUN, 'elif arm == "A1":\n        pass', 'run_joint_arms.py:arm_config A1 adds nothing'],
  [RUN, 'base.update(dsn_domain="real", lambda_dsn=args.lambda_dsn)', 'arm_config A2: metric term on the real arm'],
  [RUN, 'base.update(lambda_rep=args.lambda_rep)', 'arm_config A5: replicate term'],
  [RUN, 'args.b_met if cfg_arm["dsn_domain"] is not None else 0', 'main: no metric batch without dsn_domain'],
  [RUN, 'args.b_rep if cfg_arm["lambda_rep"] > 0 else 0', 'main: no replicate batch without lambda_rep'],
  [RUN, 'needs_real = cfg_arm["dsn_domain"] == "real" or cfg_arm["lambda_rep"] > 0', 'main: A2 and A5 read recordings, A1 does not'],
  [TR, 'l_npe = model.npe_loss(theta, x).mean()', 'train_joint: NPE term, mean over the batch, weight 1'],
  [TR, 'l_dsn = dsn_loss_fn(model.encode(xm), cm)', 'train_joint: metric term reads z only'],
  [TR, 'total + cfg.lambda_dsn * l_dsn', 'train_joint: weight lambda_dsn'],
  [TR, 'rep_criterion.set_progress(step / float(total_steps))', 'train_joint: ramp progress = step / total'],
  [TR, 'with stop_grad_params(model.flow_parameters()):', 'train_joint: stop-gradient on omega only'],
  [TR, 'sg = model.rsample_posterior(n_posterior_draws, xg)', 'train_joint: reparameterised draws'],
  [TR, 'total + cfg.lambda_rep * l_rep', 'train_joint: weight lambda_rep'],
  [TR, 'total.backward()', 'train_joint: one backward'],
  [TR, 'torch.nn.utils.clip_grad_norm_(model.parameters(),', 'train_joint: one global clip'],
  [TR, 'trainable = [p for p in model.parameters() if p.requires_grad]', 'train_joint: AdamW over requires_grad'],
  [TR, 'opt = torch.optim.AdamW(trainable', 'train_joint: AdamW'],
  [LS, 'def replicate_statistic(m_g, m_gp, C_g, C_gp, n_draws=None, correct_mc=False,\n                        jitter=DEFAULT_JITTER, detach_metric=True):', 'replicate_statistic: C_bar detached'],
  [LS, 'T = T - float(d) / float(n_draws)', 'replicate_statistic: - d / S'],
  [LS, 'return (torch.log(Tc) - torch.log(pc)) ** 2', 'replicate_loss: (log T - log p_eff)^2'],
  [LS, 'loss = self.ramp * per_pair.mean()', 'forward: ramp times the mean over pairs'],
  [LS, 'return max(0.0, self._progress / self.warmup)', 'ramp: progress / warmup below the warm-up'],
  [LS, 'C = centred.transpose(1, 2) @ centred / (S - 1)', 'posterior_moments: ddof 1'],
  [LS, 'return float(d) - tr', 'p_eff_from_trace: d - tr'],
  [MD, 'return self.estimator.loss(theta, condition=x)', 'npe_loss'],
  [MD, 's = dists.rsample((int(n_draws),))', 'rsample_posterior'],
  [MD, 'raise RuntimeError("BatchNorm modules present', 'assert_no_batchnorm'],
  [BT, 'per = max(1, self.spec.b_met // len(classes))', 'met_batch: n_c = max(1, B_met // C)'],
  [BT, 'n = min(self.spec.b_rep, self.pairs.shape[0])', 'rep_batch: min(B_rep, N_pair) distinct pairs'],
  [BT, 'self.g_sim = torch.Generator().manual_seed(int(seed) + 1)', 'one generator per stream'],
  [RUN, 'p.add_argument("--rep-pairs", default="cross_well",', 'default pair rule cross_well'],
  [RUN, 'p.add_argument("--rep-group-key", default="donor",', 'default group key donor']
];
TRUTH.forEach(([s, frag, what]) => need(s.indexOf(frag) >= 0, 'code: ' + what));
// the defaults the frame shows are the runner's argparse defaults
const ST = armsStory();
const FLAG = { log10_lambda_dsn: 'lambda-dsn', log10_lambda_rep: 'lambda-rep', warmup_frac_rep: 'warmup-frac-rep', n_posterior_draws: 'n-posterior-draws',
  margin: 'margin', loss_type: 'loss-type', mining_strategy: 'mining-strategy', angular_alpha_deg: 'angular-alpha-deg', lambda_sep: 'lambda-sep',
  lr: 'lr', one_minus_beta1: 'one-minus-beta1', weight_decay: 'weight-decay', batch_size_npe: 'b-sim', batch_size_metric: 'b-met', batch_size_replicate: 'b-rep' };
const STEPQ = [].concat(...Object.values(ST.STEPPARAMS).map(o => [].concat(...Object.values(o))));
[].concat(ST.PARAMS.A2, ST.PARAMS.A5, ST.SHARED, STEPQ.filter(q => q.id !== 'grad_clip')).forEach(q => {
  const m = new RegExp('add_argument\\("--' + FLAG[q.id] + '"[^)]*?default=([^,)\\s]+)').exec(RUN);
  const def = m ? m[1].replace(/"/g, '') : null;
  need(def !== null && (def === q.v || Number(def) === Number(q.v)), 'runner default of --' + FLAG[q.id] + ': code ' + def + ', frame ' + q.v);
});
need(Math.abs(Math.log10(0.05) - -1.30) < 0.005, 'log10 0.05 shown as -1.30');
// the clip threshold: TrainConfig's default, which the runner does not override
const gc = /grad_clip=([\d.]+)/.exec(TR);
need(gc && STEPQ.filter(q => q.id === 'grad_clip').every(q => Number(q.v) === Number(gc[1])) && RUN.indexOf('grad_clip') < 0, 'grad_clip shown = TrainConfig default ' + (gc && gc[1]) + ', not set by the runner');
// every code citation file.py:name names a def or class in that file
const PYS = {}; (function walk(d) { fs.readdirSync(d).forEach(f => { const p = path.join(d, f); if (fs.statSync(p).isDirectory()) { if (f !== '__pycache__') walk(p); } else if (f.endsWith('.py')) PYS[f] = PYS[f] || p; }); })(TOOL + 'hpc/joint');
const cites = new Set();
['A1', 'A2', 'A5'].forEach(a => ST.PH.forEach(p => { const c = ST.phase(p.id, a).code;
  c.split(';').forEach(part => { const m = /^\s*([\w]+\.py):(.+)$/.exec(part); need(!!m, 'citation format: ' + part); if (!m) return;
    m[2].split(',').forEach(fn => cites.add(m[1] + ':' + fn.trim().replace(/\s*\(.*\)$/, ''))); }); }));
cites.forEach(ci => { const [file, fn] = ci.split(':'), p = PYS[file]; need(!!p, 'cited file exists: ' + file); if (!p) return;
  const txt = fs.readFileSync(p, 'utf8'), last = fn.split('.').pop(), cls = fn.split('.')[0];
  need(new RegExp('(def|class) ' + last + '\\b').test(txt) && (fn.indexOf('.') < 0 || new RegExp('class ' + cls + '\\b').test(txt)), 'cited function exists: ' + ci); });
console.log('code citations checked:', cites.size);

// ---------------------------------------------------------------- 2. defaults of the props
let c = new Component({});
let v = c.renderVals(); resolveAll(v, 'initial');
need(v.pal === 'rose' && c._layer() === 'guided' && c._arm() === 'A1', 'defaults: rose, guided, A1');
need(v.setCanvas === c.renderVals().setCanvas, 'the canvas ref is one stable function');
EVENTS.forEach(e => need(e.indexOf('.') > 0 || typeof v[e] === 'function', 'event ' + e + ' is a function'));
need(/href="Builder\.dc\.html"/.test(markup), 'a link back to the builder');
need(/Illustrative|illustrative/.test(markup), 'the frame says the drawing is illustrative');
const p2 = new Component({ palette: 'teal', layer: 'author', arm: 'A5' }); need(p2._pal() === 'teal' && p2._layer() === 'author' && p2._arm() === 'A5', 'props palette, layer, arm');

// ---------------------------------------------------------------- 3. every state: arms x layers x palettes x steps
const LAYERS = IDS.layers, ARMS = ['A1', 'A2', 'A5'], PALS = ['forest', 'teal', 'rose', 'olive'];
const ends = c._ends(), T = c._total(), times = [0];
ST.PH.forEach((p, k) => { const st = k ? ends[k - 1] : 0; times.push(st + p.dur / 2, ends[k]); });
const SECS = { guided: 1, standard: 4, expert: 7, author: 9 }, CAPS = { guided: 1, standard: 2, expert: 4, author: 5 };
let states = 0; const shownIds = new Set();
ARMS.forEach(arm => LAYERS.forEach(layer => PALS.forEach(pal => times.forEach(t => {
  c = new Component({}); c.setState({ arm, layer, pal, t }); c._t = t;
  const vv = c.renderVals(), tag = [arm, layer, pal, t].join(' ');
  resolveAll(vv, tag); states++;
  need(vv.caption.length === CAPS[layer], tag + ': caption sections ' + vv.caption.length);
  if (layer === 'guided') need(!FORMULA.test(vv.caption[0].textS.map(x => x.t).join('')) && vv.caption[0].textS.every(x => x.pl), tag + ': guided caption without formula');
  vv.caption.forEach(cp => need(cp.textS.map(x => x.t).join('').trim().length > 12, tag + ': caption ' + cp.label + ' empty'));
  need(vv.insSecs.length === SECS[layer], tag + ': inspector sections ' + vv.insSecs.length);
  vv.list.forEach(it => { shownIds.add(it.id); need(c._explain(it.id, layer).found === true, tag + ': explanation found for ' + it.id); });
  const all = strings(vv); banned(all, tag);
  need(!all.some(s => /@A[125]@/.test(s)), tag + ': a name token left');
  // paint to a recording canvas: no exception, text drawn, no banned text
  drawn = []; c._cv = stubCanvas(); c._cv.width = 2000; c._cv.height = 1080;
  let ok = true; try { c._paint(); } catch (e) { ok = false; console.log(e); } need(ok && drawn.length > 10, tag + ': painted (' + drawn.length + ' texts)');
  banned(drawn, tag + ' canvas');
  const S = c._lastScene;
  if (layer === 'guided') need(S.nodes.every(nd => !FORMULA.test(nd.sub) && !/[_^]\{/.test(nd.title)), tag + ': guided drawing without formula');
}))));
console.log('states resolved:', states);
ALLIDS.length && shownIds.forEach(id => need(ALLIDS.indexOf(id) >= 0, 'shown id ' + id + ' is in explain_ids.json'));
need(['arm_A1', 'arm_A2', 'arm_A5', 'term_npe', 'term_dsn', 'term_rep', 'log10_lambda_dsn', 'log10_lambda_rep', 'warmup_frac_rep', 'n_posterior_draws', 'margin', 'loss_type', 'mining_strategy'].every(id => shownIds.has(id)), 'every arm, term and arm setting is shown somewhere');

// the settings a step uses are listed, with their values, at that step only
ARMS.forEach(arm => LAYERS.forEach(layer => ST.PH.forEach((p, k) => {
  const cc = new Component({}); cc.setState({ arm, layer, t: ends[k] }); cc._t = ends[k];
  const got = cc.renderVals().list.filter(it => it.kind === 'Used in this step').map(it => it.id + '=' + it.valueS.map(x => x.t).join(''));
  const want = ((ST.STEPPARAMS[p.id] || {})[arm] || []).map(q => q.id + '=' + q.v);
  need(JSON.stringify(got) === JSON.stringify(want), arm + ' ' + layer + ' ' + p.id + ': step settings ' + got + ' (want ' + want + ')');
  const ids = cc.renderVals().list.map(it => it.id); need(new Set(ids).size === ids.length, arm + ' ' + layer + ' ' + p.id + ': no setting listed twice'); })));
need(['A2', 'A5'].every(arm => { const cc = new Component({}); cc.setState({ arm, layer: 'standard', t: ends[3] }); cc._t = ends[3];
  return cc.renderVals().list.some(it => it.id === (arm === 'A2' ? 'batch_size_metric' : 'batch_size_replicate') && it.kind === 'Setting'); }), 'the arm\u2019s batch size among its settings');
['grad_clip', 'batch_size_metric', 'batch_size_replicate'].forEach(id => need(shownIds.has(id), id + ' shown'));
// ---------------------------------------------------------------- 4. the scene against the code (gradient reach)
function sceneAt(arm, phase, frac, layer) { const k = ST.PH.findIndex(p => p.id === phase), st = k ? ends[k - 1] : 0;
  return new Component({})._scene(arm, st + ST.PH[k].dur * frac, layer || 'expert', false); }
const G = new Component({})._geom();
ARMS.forEach(arm => {
  const B = sceneAt(arm, 'back', 1), grad = B.edges.filter(e => e.kind === 'grad');
  const key = grad.map(e => e.from + '>' + e.target + (e.blocked ? '|' : '')).sort().join(' ');
  const want = { A1: 'npe>omega npe>psi', A2: 'dsn>psi npe>omega npe>psi', A5: 'npe>omega npe>psi rep>cov| rep>omega| rep>psi' }[arm];
  need(key === want, arm + ': gradient routes ' + key + ' (want ' + want + ')');
  need(B.walls.length === (arm === 'A5' ? 2 : 0), arm + ': barriers ' + B.walls.length);
  grad.forEach(e => { const end = e.pts[e.pts.length - 1], tgt = e.target === 'psi' ? G.psi : e.target === 'omega' ? G.omega : null;
    if (!e.blocked) need(tgt && end[0] === tgt[0] && end[1] === tgt[1], arm + ': ' + e.route + ' reaches ' + e.target);
    else need(Math.hypot(end[0] - G.omega[0], end[1] - G.omega[1]) > 40, arm + ': ' + e.route + ' stops short of omega'); });
  const pk = sceneAt(arm, 'back', 0.95).packets.filter(q => q.kind === 'grad');
  need(pk.filter(q => q.stopped).every(q => q.from === 'rep') && pk.filter(q => q.arrived && q.target === 'omega').every(q => q.from === 'npe'), arm + ': only the NPE term’s packets arrive at omega');
  if (arm === 'A5') need(pk.some(q => q.stopped && q.target === 'omega'), 'A5: a packet stopped at the barrier');
  const D = sceneAt(arm, 'data', 0.5);
  need(D.edges.some(e => e.route === 'real') === (arm !== 'A1'), arm + ': recordings read iff not A1');
  need(D.packets.some(q => q.route === 'real') === (arm !== 'A1'), arm + ': recorded packets move iff not A1');
  const ids = sceneAt(arm, 'terms', 1).nodes.map(nd => nd.id);
  need((ids.indexOf('dsn') >= 0) === (arm === 'A2') && (ids.indexOf('rep') >= 0) === (arm === 'A5'), arm + ': terms drawn ' + ids);
  const F = sceneAt(arm, 'flow', 1); need(F.edges.some(e => e.route === 'dsn') === (arm === 'A2'), arm + ': the metric route bypasses the flow');
  const W = sceneAt(arm, 'terms', 1).texts.filter(x => x.kind === 'weight').map(x => x.segs).sort().join(' | ');
  need(W === { A1: '× 1', A2: '× 1 | × λ_{dsn}', A5: '× 1 | × λ_{rep} r_{rep}(t)' }[arm], arm + ': weights ' + W);
  const U = sceneAt(arm, 'update', 0.5); need(U.badges.every(b => b.hit), arm + ': the update moves psi and omega');
  const C2 = sceneAt(arm, 'clip', 0.5); need(C2.rings.find(r => r.id === 'sum').clip > 0 && C2.rings.find(r => r.id === 'sum').clip < 1, arm + ': the clip shrinks the sum');
  ST.PH.forEach(p => need(new Component({})._scene(arm, 0, 'guided', false) && true, ''));
});
need(sceneAt('A1', 'data', 0).phase === 0 && sceneAt('A1', 'update', 1).phase === 7, 'phase lookup at the ends');

// ---------------------------------------------------------------- 5. controls
c = new Component({}); v = c.renderVals();
v.arms.forEach(a => { c.renderVals().arms.find(x => x.label === a.label).pick(); const vv = c.renderVals();
  need(vv.armName === a.label && c.state.t === 0 && c.state.playing === false, 'arm chip ' + a.label); resolveAll(vv, 'arm ' + a.label); });
v.layers.forEach(l => { c.renderVals().layers.find(x => x.label === l.label).pick(); need(c.renderVals().layers.find(x => x.on).label === l.label, 'layer chip ' + l.label); });
v.palettes.forEach(p => { c.renderVals().palettes.find(x => x.name === p.name).pick(); need(c.renderVals().palettes.find(x => x.on).name === p.name, 'palette ' + p.name); });
c.renderVals().speeds.forEach((s, i) => { c.renderVals().speeds[i].pick(); need(c.renderVals().speeds[i].on, 'speed ' + s.label); });
c.renderVals().phases.forEach((q, k) => { c.renderVals().phases[k].pick(); need(c._curT() === ends[k] && c.renderVals().stepNo === String(k + 1), 'step chip ' + (k + 1)); });
c.renderVals().restart(); need(c._curT() === 0, 'restart');
for (let k = 0; k < ends.length; k++) { c.renderVals().next(); need(c._curT() === ends[k], 'next to the end of step ' + (k + 1)); }
c.renderVals().next(); need(c._curT() === T, 'next at the end stays');
for (let k = ends.length - 2; k >= 0; k--) { c.renderVals().prev(); need(c._curT() === ends[k], 'prev to the end of step ' + (k + 1)); }
c.renderVals().prev(); need(c._curT() === 0, 'prev to the start');
[0, 1234, T / 2, T, T + 500, -5].forEach(x => { c.renderVals().scrub({ target: { value: String(x) } }); need(c._curT() === Math.max(0, Math.min(T, x)), 'scrub to ' + x); resolveAll(c.renderVals(), 'scrub ' + x); });
['A1', 'A2', 'A5'].forEach(arm => { c.setState({ arm, sel: null }); LAYERS.forEach(layer => { c.setState({ layer });
  c.renderVals().list.forEach((it, i) => { c.renderVals().list[i].pick(); const vv = c.renderVals();
    need(vv.list[i].on && vv.insKind === it.kind, arm + ' ' + layer + ': inspector opens ' + it.id); resolveAll(vv, 'inspector ' + it.id); }); }); });
c.setState({ arm: 'A2', sel: 'log10_lambda_dsn', layer: 'expert' }); c.renderVals().heads[2].pick();
need(c._arm() === 'A5' && c.renderVals().list[0].on, 'a column head picks its arm and resets the inspector');
// one setState per arm pick, so React's batching cannot lose a key
class Batched extends Component { setState(u) { (this._q = this._q || []).push(u); }
  flush() { const q = this._q || []; this._q = []; q.forEach(u => DCLogic.prototype.setState.call(this, u)); } }
const bz = new Batched({}); bz.setState({ t: 5000, sel: 'term_npe' }); bz.flush();
const nq = (bz.renderVals().arms[1].pick(), bz._q.length); bz.flush();
need(nq === 1 && bz._arm() === 'A2' && bz.state.t === 0 && bz.state.sel === null, 'an arm pick is one state update');

// ---------------------------------------------------------------- 6. the clock: play, speed, end, hidden, offscreen, unmount
c = new Component({}); drawn = []; const cv = stubCanvas(); rafQ = []; observers.length = 0;
c.renderVals().setCanvas(cv);
need(cv.width === 2000 && cv.height === 1080, 'the canvas sized to its box at the device pixel ratio: ' + cv.width + 'x' + cv.height);
need(drawn.length > 0, 'painted on mount'); need((listeners.visibilitychange || []).length === 1 && observers.length === 2, 'listener and observers on mount');
c.renderVals().play(); need(c.state.playing && rafQ.length === 1, 'play schedules one frame');
runFrames(1, 50); need(Math.abs(c._curT() - 50) < 1e-9, 'one frame of 50 ms at 1x: t = ' + c._curT());
runFrames(10, 100); need(Math.abs(c._curT() - 1050) < 1e-9, 'ten frames of 100 ms: t = ' + c._curT());
runFrames(1, 400); need(Math.abs(c._curT() - 1150) < 1e-9, 'a long frame is capped at 100 ms: t = ' + c._curT());
c.renderVals().speeds[2].pick(); runFrames(5, 100); need(Math.abs(c._curT() - 2150) < 1e-9, 'speed 2x: t = ' + c._curT());
need(c.renderVals().stepNo === '1', 'step 1 at 2.15 s'); runFrames(3, 100); need(c.renderVals().stepNo === '2', 'step 2 after 2.4 s: ' + c.renderVals().stepNo);
resolveAll(c.renderVals(), 'playing');
c.renderVals().play(); need(!c.state.playing && rafQ.length === 0, 'pause cancels the frame'); const tp = c._curT(); runFrames(5, 100); need(c._curT() === tp, 'paused: time stands');
c.renderVals().play(); document.hidden = true; listeners.visibilitychange.forEach(f => f());
need(rafQ.length === 0, 'hidden: the loop stops'); runFrames(3, 100); const th = c._curT(); runFrames(3, 100); need(c._curT() === th, 'hidden: time stands');
document.hidden = false; listeners.visibilitychange.forEach(f => f()); need(rafQ.length === 1, 'visible again: the loop resumes');
runFrames(1, 100); need(Math.abs(c._curT() - th - 200) < 1e-9, 'resumes without a jump: ' + (c._curT() - th));
const io = observers.find(o => o instanceof window.IntersectionObserver); io.f([{ isIntersecting: false }]); need(rafQ.length === 0, 'offscreen: the loop stops');
io.f([{ isIntersecting: true }]); need(rafQ.length === 1, 'onscreen: the loop resumes');
runFrames(400, 100); need(c._curT() === T && c.state.playing === false && rafQ.length === 0, 'the step ends, the loop stops');
need(c.renderVals().playLabel === 'Replay', 'replay label at the end'); c.renderVals().play(); need(c._curT() === 0 && c.state.playing, 'replay restarts');
c.renderVals().setCanvas(null);
need(rafQ.length === 0 && (listeners.visibilitychange || []).length === 0 && observers.every(o => !o.on), 'unmount: frame cancelled, listener removed, observers disconnected');
const tu = c._curT(); runFrames(5, 100); need(c._curT() === tu, 'after unmount nothing advances');
// a stale frame callback that fires after unmount does nothing
c = new Component({}); c.renderVals().setCanvas(stubCanvas()); c.renderVals().play(); const stale = rafQ.slice(); c.componentWillUnmount();
stale.forEach(r => r.fn(clock + 100)); need(c._curT() === 0 && rafQ.length === 0, 'a stale frame after unmount is inert');
// reduced motion: no moving packets, each step shown whole
reduced = true; c = new Component({}); c.renderVals().setCanvas(stubCanvas()); c.setState({ arm: 'A5', t: ends[5] - 1500 }); c._t = ends[5] - 1500; c._paint();
need(c._lastScene.p === 1 && !c._lastScene.packets.some(q => q.kind === 'fwd' || q.kind === 'grad'), 'reduced motion: no moving packets'); c.componentWillUnmount(); reduced = false;

// ---------------------------------------------------------------- 7. names come from names.json only (D-203)
const XN = { A1: 'Xone', A2: 'Xtwo', A5: 'Xfive' };
class Renamed extends Component { _names() { return { arms: XN, arm_summary: { A1: 's1', A2: 's2', A5: 's5' }, presets: { synth: 'Xsynth' } }; }
  _db() { const d = Component.prototype._db.call(this); return Object.assign({}, d, { names: XN }); } }
let leaked = []; const sharedLeak = new Set();
['runner', 'synth'].forEach(src => ARMS.forEach(arm => LAYERS.forEach(layer => times.forEach(t => { const r = new Renamed({}); r.setState({ arm, layer, t, src }); r._t = t;
  const vv = r.renderVals(); r.renderVals().list.forEach((it, i) => { r.renderVals().list[i].pick(); const rv = r.renderVals();
    // the frame's own strings; the shared explanation texts (insSecs) are another block's and are counted apart
    strings(Object.assign({}, rv, { insSecs: [] })).forEach(s => { if (/\bA[125]\b/.test(s)) leaked.push(s); });
    rv.insSecs.forEach(x => { const s = x.textS.map(q => q.t).join('').replace(/'A[125]'/g, ''); if (/\bA[125]\b/.test(s)) sharedLeak.add(it.id); }); });   // a quoted code literal, arm_config('A1'), is the code's identifier, not a display name
  drawn = []; r._cv = stubCanvas(); r._cv.width = 1000; r._cv.height = 540; r._paint(); drawn.forEach(s => { if (/\bA[125]\b/.test(s)) leaked.push(s); }); }))));
need(leaked.length === 0, 'no arm name outside names.json: ' + JSON.stringify(leaked.slice(0, 3)));
need(sharedLeak.size === 0, 'the shared texts take arm names from DB.names: literal names in ' + [...sharedLeak].sort().join(', '));
need(!!new Component({})._db().names, 'the inlined texts carry names');
need(!/\bA[125]\b/.test(markup.replace(/data-props='[^']*'/, '')), 'no arm name in the markup');
const NJ = require('/home/claude/work/proto/shared/names.json');
need(['A1', 'A2', 'A5'].every(a => new Component({}).renderVals().arms.some(x => x.label === NJ.arms[a] && x.summary === NJ.arm_summary[a])), 'the arm chips show names.json');
banned([markup], 'markup');

// ---------------------------------------------------------------- 8. the tutorials (wave 2, CONTRACT "Tutorials")
const TOURS = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/arms.tours.json', 'utf8'));
const TRT = require('/home/claude/work/proto/shared/tour_rt.js');
const { ascii: ASCII } = require('./tours_ascii.js');
const PAGE = fs.readFileSync('/home/claude/work/proto/tours/arms.md', 'utf8');
const MARK_T = new Set([...markup.matchAll(/data-tour="([^"]+)"/g)].map(m => m[1]));
// the panels, controls and control groups the tours must visit, all of them
const COVER = ['tutorials', 'src', 'arms', 'layers', 'back', 'palettes', 'stage', 'play', 'prev', 'next', 'restart', 'scrub', 'speed', 'steps',
               'caption', 'inspector', 'list', 'strip', 'strip-heads'];
need(COVER.every(x => MARK_T.has(x)) && [...MARK_T].every(x => COVER.indexOf(x) >= 0), 'the coverage list is exactly the markup’s data-tour targets: ' + [...MARK_T].join(','));
need(/Tutorials<\/button>/.test(markup) && /class="glass ar-coach"/.test(markup) && /class="ar-ring"/.test(markup), 'the Tutorials chip, the coach card and the ring are in the markup');
need(typeof TOURS.data === 'string' && TOURS.data.length > 20 && TOURS.frame === 'Arms', 'the tour file names its frame and its data');
const visited = new Set(); let walked = 0;
c = new Component({}); c._maps();
TOURS.tours.forEach(t => {
  need(t.id && t.title && t.about && t.minutes > 0 && t.steps.length > 1, 'tour ' + t.id + ': title, about, minutes, steps');
  t.steps.forEach((st, i) => { const tag = t.id + ' step ' + (i + 1);
    need(!!st.title && LAYERS.every(l => typeof st.text[l] === 'string' && st.text[l].trim().length > 10), tag + ': a title and four layer texts');
    need(!FORMULA.test(st.text.guided), tag + ': guided text without formula');
    need(MARK_T.has(st.target), tag + ': target ' + st.target + ' exists in the markup');
    if (st.action) need(typeof c._tourDo[st.action] === 'function', tag + ': action ' + st.action + ' exists');
    if (st.expect) need(typeof c._tourOk[st.expect] === 'function', tag + ': predicate ' + st.expect + ' exists');
    need(!st.expect || !!st.action, tag + ': a step that waits has a "Do it for me"');
    visited.add(st.target); banned(LAYERS.map(l => st.text[l]).concat([st.title]), tag + ' texts'); });
  banned([t.title, t.about], t.id);
});
need(COVER.every(x => visited.has(x)), 'the tours visit every panel and control group; missing ' + COVER.filter(x => !visited.has(x)));
banned([TOURS.data], 'tour data');
// walk every tour, in every layer, from a fresh frame: "Do it for me" passes each predicate, nothing passes before it
LAYERS.forEach(layer => TOURS.tours.forEach(t => {
  const w = new Component({}); w.setState({ layer });
  let vv = w.renderVals(); vv.tutToggle(); vv = w.renderVals(); resolveAll(vv, 'menu ' + layer);
  need(vv.tourMenuOn && vv.tourList.length === TOURS.tours.length, 'the menu lists every tour');
  vv.tourList[TOURS.tours.indexOf(t)].pick();
  t.steps.forEach((st, i) => { const tag = layer + ' ' + t.id + ' step ' + (i + 1); let v2 = w.renderVals();
    const rend = resolveAll(v2, tag);
    need(v2.coachOn && v2.coachCount === (i + 1) + ' of ' + t.steps.length && !v2.tourMenuOn, tag + ': the coach card shows the step');
    const shown = v2.coachTextS.map(x => x.t).join(''), want = w._segs(w._nm(st.text[w._layer()])).map(x => x.t).join('');   // the CURRENT layer (a tour may set it)
    need(shown === want, tag + ': the text of the current layer');
    if (st.expect) {
      need(!w._tourOkNow() && v2.coachNextOff && v2.coachWaiting && v2.coachDoOn, tag + ': not passed before its action');
      v2.coachNext(); need(w.state.tour && w.state.tour.i === i, tag + ': Next does nothing while waiting');
      v2.coachDo(); v2 = w.renderVals();
      need(w._tourOkNow() && !v2.coachNextOff && !v2.coachWaiting && !v2.coachDoOn, tag + ': passed after "Do it for me"');
      resolveAll(v2, tag + ' done');
    } else need(!v2.coachNextOff && !v2.coachDoOn, tag + ': a reading step can be passed');
    const rend2 = resolveAll(w.renderVals(), tag + ' target');
    need(rend2.has(st.target), tag + ': the target ' + st.target + ' is rendered in this state');
    banned(strings(w.renderVals()), tag); walked++;
    if (i > 0 && layer === 'guided') { w.renderVals().coachBack(); need(w.state.tour.i === i - 1, tag + ': Back'); w.setState({ tour: { id: t.id, i } });
      if (st.expect) { w._tourDo[st.action](); } }
    w.renderVals().coachNext();
  });
  need(w.state.tour === null && !w.renderVals().coachOn, layer + ' ' + t.id + ': the tour reaches its end');
  w.renderVals().tutToggle(); w.renderVals().tourList[0].pick(); w.renderVals().coachEnd(); need(!w.state.tour, 'End closes a tour');
  w.componentWillUnmount();
}));
console.log('tour steps walked:', walked);
// the names of the tours come from names.json only
{ const r = new Renamed({}); let leak = [];
  TOURS.tours.forEach(t => { r.setState({ tour: { id: t.id, i: 0 } }); t.steps.forEach((st, i) => { r.setState({ tour: { id: t.id, i } });
    const vv = r.renderVals(); [vv.coachTitle].concat(vv.coachTextS.map(x => x.t).join(''), vv.coachStepS.map(x => x.t).join(''), vv.tourList.map(q => q.title + q.about)).forEach(s2 => { if (/\bA[125]\b/.test(s2)) leak.push(s2); }); }); });
  need(leak.length === 0, 'tour texts take arm names from names.json: ' + JSON.stringify(leak.slice(0, 2))); }
// the ring: measured from the element with data-tour, scrolled into view, re-measured on resize, never under the card
{ const winL = {}; window.addEventListener = (t2, f) => { (winL[t2] = winL[t2] || []).push(f); }; window.removeEventListener = (t2, f) => { winL[t2] = (winL[t2] || []).filter(g => g !== f); };
  window.innerWidth = 1440; window.innerHeight = 900;
  let rect = { left: 100, top: 80, width: 200, height: 40 }, scrolled = 0, asked = [];
  const root = { getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 2000 }),
    querySelector: q => { asked.push(q); return { getBoundingClientRect: () => rect, scrollIntoView: () => { scrolled++; } }; } };
  const w = new Component({}); w.renderVals().setRoot(root);
  need((winL.resize || []).length === 1, 'resize listener on mount');
  w.renderVals().tutToggle(); w.renderVals().tourList[1].pick();
  let vv = w.renderVals(); need(vv.ringOn && vv.ringX === 94 && vv.ringY === 74 && vv.ringW === 212 && vv.ringH === 52, 'the ring round the target: ' + [vv.ringX, vv.ringY, vv.ringW, vv.ringH]);
  need(asked[asked.length - 1] === '[data-tour="play"]' && scrolled === 1, 'measured from data-tour="play", scrolled into view once');
  rect = { left: 1100, top: 700, width: 120, height: 40 }; winL.resize.forEach(f => f()); vv = w.renderVals();
  need(vv.ringX === 1094 && vv.ringY === 694 && scrolled === 1, 'resize re-measures without scrolling again');
  // the card goes to the corner away from the target: test the four quadrants with a 340 x 360 card
  [[100, 80], [1100, 80], [100, 700], [1100, 700], [600, 420]].forEach(([x, y]) => { rect = { left: x, top: y, width: 220, height: 60 }; winL.resize.forEach(f => f()); const v3 = w.renderVals();
    const cw = 340, ch = 360, cl = v3.coachL === '16px' ? 16 : 1440 - 16 - cw, ct = v3.coachT === '16px' ? 16 : 900 - 16 - ch;
    const over = !(cl + cw <= x || x + 220 <= cl || ct + ch <= y || y + 60 <= ct); need(!over, 'the card does not cover a target at ' + x + ',' + y); });
  w.renderVals().coachEnd(); need(!w.renderVals().ringOn, 'the ring goes with the tour');
  w.componentWillUnmount(); need((winL.resize || []).length === 0, 'resize listener removed on unmount'); }
// the synthetic tutorial data: the values the frame shows against the configuration and the code
{ const SJ = JSON.parse(fs.readFileSync(TOOL + 'hpc/pipeline/projects/synth/synth.json', 'utf8')), sy = SJ.synthetic, b = sy.builder;
  const TS = src('hpc/npe_tune_search.py'), TJ = src('hpc/joint/stage4/npe_tune_joint.py'), BL = src('hpc/joint/stage1/build_latent_bank.py'), LG = src('hpc/joint/stage1/latent_gap.py');
  const nR = b.n_classes * sy.real[0].donors_per_class * b.wells_per_donor * sy.real[0].n_windows;
  const pairs = b.n_classes * sy.real[0].donors_per_class * (b.wells_per_donor * (b.wells_per_donor - 1) / 2) * sy.real[0].n_windows * sy.real[0].n_windows;
  need(nR === 324 && sy.real.every(r => r.donors_per_class * b.n_classes * b.wells_per_donor * r.n_windows === 324), 'cohorts of 324 windows');
  need(pairs === 972 && b.n_classes * sy.real[0].donors_per_class === 27, '972 cross-well pairs, 27 donors (also run with enumerate_donor_pairs on the id layout)');
  need(sy.sim.n_theta * b.wells_per_donor * sy.sim.n_windows === 40000 && SJ.search.shape_anchors.d_theta === 10, 'a simulated bank of 40,000 windows, 10 parameters');
  need(sy.real.length === 2 && sy.real[0].pi === 0 && sy.real[1].pi === 0.3 && sy.real.every(r => r.gap_modes.join() === 'range_shift,drift,contamination'), 'two cohorts, severity 0 and 0.3, three gap modes');
  need(SJ.replicate.pairs === 'cross_well' && SJ.replicate.group_key === 'donor', 'pairs: two wells of one donor');
  need(b.n_classes === 3 && Math.max(1, Math.floor(32 / b.n_classes)) === 10, '3 conditions, 10 windows of each in a metric batch of 32');
  need(/batch_sizes: Tuple\[int, \.\.\.\] = \(256, 512, 1024\)/.test(TS) && !('batch_size_npe' in SJ.search.space_overrides), 'the NPE batch is searched over 256, 512, 1024');
  need(TJ.indexOf('--b-met') < 0 && TJ.indexOf('--b-rep') < 0 && TJ.indexOf('grad_clip') < 0, 'the trials pass no metric or replicate batch size and no clip');
  need(/Theta is drawn per DONOR, not per well/.test(BL) && /theta_withheld=\(args\.arm == "R"\)/.test(BL) && /CL\[sl\] = int\(cls_donor\[d\]\)/.test(BL), 'theta per donor, withheld on the cohorts, the label is the donor’s class');
  need(/GAP_MODES = \("range_shift", "drift", "contamination"\)/.test(LG), 'the three gap modes');
  const A1s = sy.searches.filter(q => q.campaign === 'S-A1'), terms = sy.searches.filter(q => q.campaign !== 'S-A1');
  need(A1s.length === 1 && terms.length === 4 && ['R0', 'R3'].every(r => terms.filter(q => q.real === r).length === 2), 'one search for the first arm, the term arms on each cohort');
  const F = ST.SYNFACTS.map(f => f[1]).join(' ');
  ['40,000', '20,000', '10 parameters', '324', '0.3', '972', '36 per donor'].forEach(x => need(F.indexOf(x) >= 0, 'the facts say ' + x));
  need(ST.SYNVAL.batch_size_metric.indexOf('32') === 0 && ST.SYNVAL.batch_size_replicate.indexOf('4 of') === 0 && ST.SYNVAL.grad_clip.indexOf('5.0') === 0 && /256, 512 or 1024/.test(ST.SYNVAL.batch_size_npe), 'the synthetic values');
  // the frame under the synthetic data: labelled, values from SYNVAL, others "set by the search"
  ARMS.forEach(arm => LAYERS.forEach(layer => { const w = new Component({}); w.setState({ arm, layer, src: 'synth', t: ends[0] }); w._t = ends[0];
    const vv = w.renderVals(); resolveAll(vv, 'synth ' + arm + ' ' + layer);
    need(vv.synOn && vv.synTitle === NJ.presets.synth && vv.synFacts.length === ST.SYNFACTS.length && vv.srcs[1].label === NJ.presets.synth && vv.srcs[1].on, 'synth ' + arm + ' ' + layer + ': the source is named and its facts shown');
    vv.list.filter(it => it.hasValue).forEach(it => need(it.valueS.map(x => x.t).join('') === (ST.SYNVAL[it.id] || ST.SYN_SEARCHED), 'synth ' + arm + ' ' + layer + ': value of ' + it.id));
    banned(strings(vv), 'synth ' + arm); drawn = []; w._cv = stubCanvas(); w._cv.width = 1000; w._cv.height = 540; w._paint();
    need(arm === 'A1' || drawn.some(s2 => /324/.test(s2)), 'synth ' + arm + ': the drawing names the cohort'); banned(drawn, 'synth canvas'); })); }
// the page: ASCII, no forbidden names, the tours' steps one to one
need([...PAGE].every(ch => ch.charCodeAt(0) < 127 && (ch.charCodeAt(0) >= 32 || ch === '\n')), 'the page is ASCII only');
banned([PAGE], 'page'); need(!/@A[125]@/.test(PAGE), 'the page has no name token left');
{ const heads = [...PAGE.matchAll(/^### (\d+)\. (.+)$/gm)];
  need(heads.length === TOURS.tours.length && heads.every((h, i) => h[2] === ASCII(TOURS.tours[i].title)), 'the page has one section per tour, same titles');
  const parts = PAGE.split(/^### \d+\. .+$/m).slice(1);
  TOURS.tours.forEach((t, i) => { const lines = [...(parts[i] || '').matchAll(/^(\d+)\. \*\*(.+?)\.\*\* /gm)];
    need(lines.length === t.steps.length && lines.every((l, k) => +l[1] === k + 1 && l[2] === ASCII(t.steps[k].title)), 'page section ' + (i + 1) + ': steps match the tour one to one (' + lines.length + ' vs ' + t.steps.length + ')');
    need(/\nIn more detail: /.test(parts[i] || ''), 'page section ' + (i + 1) + ': an "In more detail" paragraph'); });
  need(/## The synthetic tutorial data/.test(PAGE) && /## What this page is for/.test(PAGE), 'the page has its purpose and the synthetic data'); }

console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
