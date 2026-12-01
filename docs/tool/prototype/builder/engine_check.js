// node engine_check.js : the model builder's engine with three.js and a stub renderer (logic only, nothing is drawn).
global.window = global;
require(process.env.THREE_BUNDLE || '/home/claude/work/builder/bundle/three-bundle.js');   // not in the repository (README)
const THREE = window.THREE, fs = require('fs'), builderArch = require('./arch.js');
const body = ['engine_1_core.js', 'engine_2_parts.js', 'engine_3_model.js', 'engine_4_loop.js']
  .map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('\n');
const make = new Function('THREE', 'canvas', 'host', body);
function stubCanvas() {
  const ctx = { font: '', fillStyle: '', textBaseline: '', measureText: t => ({ width: 30 * String(t).length }),
    fillText() {}, fillRect() {}, createRadialGradient: () => ({ addColorStop() {} }) };
  return { width: 64, height: 64, getContext: () => ctx, style: {}, addEventListener() {}, removeEventListener() {},
           getBoundingClientRect: () => ({ left: 0, top: 0, width: 1200, height: 750 }) };
}
const deq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
let fails = 0, n = 0, log = [];
function need(c, m) { n++; if (!c) { fails++; if (fails < 25) console.log('FAIL', m); } }
const events = [];
const host = { renderer: { setPixelRatio() {}, setSize() {}, render() {}, dispose() {}, shadowMap: {} },
  noPost: true, noEnv: true, noControls: true, noLoop: true, makeCanvas: stubCanvas, arch: builderArch,
  palette: 'rose', onFocus: (p, info) => events.push(['focus', p, info.comps.length]), onHover() {}, onPlay: v => events.push(['play', v]) };
const canvas = stubCanvas();
const E = make(THREE, canvas, host);
E.resize(1200, 750);
function settle(sec) { for (let i = 0; i < Math.round(sec / 0.05); i++) E._t.tick(0.05); }
function finite(v) { return isFinite(v.x) && isFinite(v.y) && isFinite(v.z); }
function checkScene(tag) {
  let bad = 0, objs = 0;
  E._t.scene.traverse(o => { objs++; if (!finite(o.position) || !finite(o.scale)) bad++;
    if (o.geometry && o.geometry.attributes && o.geometry.attributes.position) {
      const a = o.geometry.attributes.position.array; for (let i = 0; i < a.length; i += 97) if (!isFinite(a[i])) { bad++; break; } } });
  need(bad === 0, tag + ': ' + bad + ' objects with non-finite positions');
  need(finite(E._t.camera.position), tag + ': camera position finite');
  return objs;
}
const base = { d: 4, wm: 2.0, fam: 0, E: 16, fus: 0, pool: 1, drop: 0.1, K: 6, hf: 128, hl: 2, bins: 10, M: 5 };
const corners = [];
for (const d of [3, 6]) for (const wm of [1.5, 3.0]) for (const fam of [0, 1]) for (const fus of [0, 1])
  corners.push(Object.assign({}, base, { d, wm, fam, fus, pool: (d + fam) % 2, K: d === 3 ? 4 : 12, hl: fam ? 0 : 3, M: fus ? 10 : 1, E: fus ? 8 : 16 }));
corners.unshift(base);
let t0 = Date.now();
corners.forEach((hp, ci) => {
  const A = builderArch(hp);
  E.setArch(A); settle(2.0);
  const tag = 'config ' + ci + ' ' + JSON.stringify({ d: hp.d, wm: hp.wm, fam: hp.fam, fus: hp.fus, K: hp.K, M: hp.M });
  const objs = checkScene(tag);
  need(E._t.tweens() === 0, tag + ': tweens finished (' + E._t.tweens() + ' left)');
  const reg = E._t.reg, keys = Object.keys(reg);
  const tensors = keys.filter(k => reg[k].it.kind === 'tensor');
  need(tensors.length === 1 + A.nb + A.head.fw.length * A.head.nops + 2, tag + ': tensor count ' + tensors.length);
  tensors.forEach(k => { const o = reg[k].obj, it = reg[k].it, s = o.userData.mesh.scale;
    need(Math.abs(s.x - it.d.sx) < 1e-6 && Math.abs(s.y - it.d.sy) < 1e-6 && Math.abs(s.z - it.d.sz) < 1e-6, tag + ' ' + k + ' size');
    const u = o.userData.mat.uniforms.uDims.value;
    need(Math.abs(u.x - Math.max(1, it.d.L)) < 1e-6 && Math.abs(u.y - it.d.rows) < 1e-6 && Math.abs(u.z - it.d.cols) < 1e-6, tag + ' ' + k + ' dims');
    need(Math.abs((o.userData.alpha == null ? 1 : o.userData.alpha) - 1) < 1e-6, tag + ' ' + k + ' alpha ' + o.userData.alpha); });
  need(keys.filter(k => k.indexOf('fr') === 0).length === A.flow.K, tag + ': ' + A.flow.K + ' transform frames');
  need(keys.filter(k => k.indexOf('gh') === 0).length === A.M - 1, tag + ': ' + (A.M - 1) + ' ghosts');
  // retired objects are gone from the scene after the fade
  let retired = 0; E._t.scene.traverse(o => { if (o.userData.retired) retired++; });
  need(retired === 0, tag + ': ' + retired + ' retired objects still in the scene');
  log.push(tag + ': ' + keys.length + ' items, ' + objs + ' scene objects, encoder ' + (A.enc / 1e6).toFixed(2) + ' M');
});
console.log('architectures: ' + corners.length + ' set in ' + (Date.now() - t0) + ' ms');
// focus every kind of element, its operations, and back up
E.setArch(builderArch(base)); settle(2.0);
const A0 = builderArch(base);
const paths = ['enc', 'stage:0', 'stage:4', 'stem', 'block:0', 'block:1', 'block:7', 'block:15', 'head', 'emb', 'win', 'flow',
               'base', 'tr:1', 'tr:2', 'tr:6', 'box', 'post', 'model'];
paths.forEach(p => {
  events.length = 0; E.focus(p); settle(1.6);
  need(E._t.focusPath() === p, 'focus ' + p);
  checkScene('focus ' + p);
  const nc = E._t.compsOf(p).length, shown = E._t.comps().length;
  need(nc === shown, 'focus ' + p + ': ' + nc + ' operations listed, ' + shown + ' drawn');
  if (nc) {
    for (let i = 0; i < nc; i++) { E.focus(p + '/c' + i); settle(1.2); checkScene(p + '/c' + i); need(E._t.focusPath() === p + '/c' + i, 'op ' + i); }
    E.back(); settle(1.0); need(E._t.focusPath() === p, 'back from an operation to ' + p + ' (got ' + E._t.focusPath() + ')');
  }
});
// operations of each block kind
const resnext = Object.assign({}, base, { fam: 1, drop: 0 });
E.setArch(builderArch(resnext)); settle(2);
['block:0', 'block:3'].forEach(p => { E.focus(p); settle(1.5);
  const ops = E._t.comps().map(q => q.op).join(',');
  need(ops.indexOf('gconv') >= 0 && ops.indexOf('conv1') >= 0, 'ResNeXt ops ' + ops); log.push(p + ' ResNeXt: ' + ops); });
E.setArch(builderArch(base)); settle(2.5);
E.focus('block:2'); settle(1.5); log.push('block:2 ResNet: ' + E._t.comps().map(q => q.op).join(','));
// changing the architecture while an element is open
E.focus('block:15'); settle(1.5);
E.setArch(builderArch(Object.assign({}, base, { d: 3 }))); settle(3);
need(E._t.focusPath() === 'enc', 'block 15 vanished with depth 3: focus moved to the encoder (got ' + E._t.focusPath() + ')');
E.setArch(builderArch(base)); settle(2.5); E.focus('tr:3'); settle(1.5);
E.setArch(builderArch(Object.assign({}, base, { K: 4 }))); settle(3);
need(E._t.focusPath() === 'tr:3', 'transform 3 still exists with K = 4');
need(E._t.comps().length === E._t.compsOf('tr:3').length, 'its operations rebuilt');
// palettes, views
['forest', 'teal', 'olive', 'rose'].forEach(p => { E.setPalette(p); settle(1.8); checkScene('palette ' + p);
  need(E._t.tweens() === 0, 'palette ' + p + ' settled'); });
E.focus('model'); settle(1.6);
[{ loss: true }, { ghosts: false }, { labels: false }, { loss: false, range: false, ghosts: true, labels: true }].forEach(v => {
  E.setView(v); settle(0.8);
  const reg = E._t.reg; let on = 0;
  Object.keys(reg).forEach(k => { const it = reg[k].it; if (it.layer === 'loss' && reg[k].obj.visible) on++; });
  log.push('view ' + JSON.stringify(v) + ': loss items visible ' + on);
  need(v.loss === true ? on > 0 : (E._t.view.loss ? true : on === 0), 'view ' + JSON.stringify(v));
});
// the forward pass
E.setArch(builderArch(base)); settle(2.5); events.length = 0;
E.play(); need(E._t.playing(), 'playing');
let seenRunner = false;
for (let i = 0; i < 260; i++) { E._t.tick(0.05); const r = E._t.scene.getObjectByProperty('isPoints', true); if (E._t.playing()) {
  E._t.scene.traverse(o => { if (o.isPoints && o.parent && o.parent.parent === undefined) {} }); } }
need(!E._t.playing(), 'the forward pass ends by itself');
need(events.some(e => e[0] === 'play' && e[1] === true) && events.some(e => e[0] === 'play' && e[1] === false), 'play events sent');
checkScene('after the forward pass');
// the search's ranges (D-232 V4.3): the range scene draws ONLY the two ends; the model scene never draws them
const visibleOf = layer => { const reg = E._t.reg; let on = 0; Object.keys(reg).forEach(k => { const r = reg[k]; if (r.it.layer === layer && r.obj.visible && (r.obj.userData.alpha == null || r.obj.userData.alpha > 0.01)) on++; }); return on; };
E.setView({ scene: 'range' }); settle(1.5);
E.setRangeBox({ lo: { d: 3, wm: 1.5, fam: 1, E: 8, fus: 0, pool: 0, K: 4, hf: 64 }, hi: { d: 5, wm: 2.5, fam: 0, E: 16, fus: 1, pool: 1, K: 12, hf: 256 }, loText: 'smallest', hiText: 'largest', loFlowText: 'smallest flow', hiFlowText: 'largest flow' }); settle(2);
const rr = E._t.reg; need(rr.rgmin && rr.rgmax && rr['lab:rgmin'] && rr['lab:rgmin'].it.sig.indexOf('smallest') >= 0 && rr['lab:rgmax'].it.sig.indexOf('largest') >= 0, 'range box applied, both ends labelled');
const Ahi = builderArch(Object.assign({}, base, { d: 5, wm: 2.5, fam: 0, E: 16, fus: 1, pool: 1, K: 12, hf: 256 }));
const nmax = rr.rgmax.obj.children.length, wantMax = 1 + Ahi.nb;   // the previous drawing: the encoder's stem and blocks as outlines
need(nmax === wantMax, 'largest outline: the stem and the 32 blocks (' + nmax + ' vs ' + wantMax + ')');
need(rr.rgmax.obj.position.z > rr.rgmin.obj.position.z + 1 && rr.rgmin.obj.position.z === 6.2, 'the two outlines where the previous drawing put them: in front of the model, the largest further forward');
// the flow of each end (D-235): frames of the noise, the K transforms and the box, each transform's conditioner and spline,
// built from the end's own transforms; on the end's row (same z as its encoder), after its own embedding
const fmin = rr.rgfmin, fmax = rr.rgfmax;
need(fmin && fmax && fmin.obj.children.length === (4 + 2) + 2 * 4 && fmax.obj.children.length === (12 + 2) + 2 * 12, 'flow outlines of both ends: 4 and 12 transforms (' + (fmin && fmin.obj.children.length) + ', ' + (fmax && fmax.obj.children.length) + ')');
need(fmin.obj.position.z === rr.rgmin.obj.position.z && fmax.obj.position.z === rr.rgmax.obj.position.z, 'each end\'s flow on its end\'s row');
{ const xs = o => { const b = new THREE.Box3().expandByObject(o); return [b.min.x, b.max.x]; };
  need(xs(fmin.obj)[0] > xs(rr.rgmin.obj)[1] && xs(fmax.obj)[0] > xs(rr.rgmax.obj)[1], 'each end reads encoder then flow, left to right'); }
need(rr['lab:rgfmin'] && rr['lab:rgfmax'] && rr['lab:rgfmax'].it.sig.indexOf('largest flow') >= 0, 'the flows labelled');
{ const lines = o => { let n2 = 0; o.traverse(q => { if (q.isLineSegments && q.geometry.attributes.position) n2 += q.geometry.attributes.position.count; }); return n2; };
  need(lines(fmax.obj) / 12 > lines(fmin.obj) / 4, 'the larger hidden features draw more conditioner connections per transform'); }
need(visibleOf('range') === 8 && visibleOf('main') === 0 && visibleOf('label') === 0 && visibleOf('ghost') === 0 && visibleOf('loss') === 0, 'range scene: only the two ends (encoder and flow) and their labels (' + ['range', 'main', 'label', 'ghost', 'loss'].map(visibleOf).join(', ') + ')');
E.play(); need(!E._t.playing(), 'no forward pass in the range scene');
checkScene('range box');
E.setView({ scene: 'model' }); settle(1.5);
need(visibleOf('range') === 0 && visibleOf('main') > 10, 'model scene: the model, never the range (' + visibleOf('range') + ', ' + visibleOf('main') + ')');
// motion off: tweens end at once, no forward pass, no shimmer
E.setMotion(false); E.setArch(builderArch(Object.assign({}, base, { d: 3 }))); E._t.tick(0.05); E._t.tick(0.05);
need(E._t.tweens() === 0, 'motion off: the change is applied at once (' + E._t.tweens() + ' tweens left)');
E.play(); need(!E._t.playing(), 'motion off: no forward pass');
E.setMotion(true); E.setArch(builderArch(base)); settle(2.5);
E.setArch(builderArch(Object.assign({}, base, { D: 23 }))); settle(2.5); checkScene('D = 23');
E.focus('tr:2'); settle(1.5); need(E._t.comps().length === 4, 'transform 2 opens with D = 23');
E.setArch(builderArch(base)); settle(2.5); E.focus('model'); settle(1.5);
// a pick from the overview
settle(2);
const hit = E._t.pickAt(600, 375); log.push('pick at the centre of the overview: ' + hit);
// the framing of Search ranges (contract, "V4 framing in Search ranges"): Model keeps its camera; the range is framed in the free view
{ const vec = v => [v.x, v.y, v.z].map(x => +x.toFixed(6));
  E.resize(1440, 900); E.setInsets(404, 368, 84, 104); E.setView({ scene: 'model' }); E.focus('model'); settle(2);
  const m0 = vec(E._t.camera.position);
  need(deq(m0, vec(E._t.overview().pos)), 'Model: the camera is overview(), as in the previous engine');
  E.setRangeBox({ hi: { d: 6, wm: 3.0, K: 12, hf: 256 } }); E.setRangeFree({ l: 404, r: 368, t: 152, b: 104 }); settle(2);
  need(deq(vec(E._t.camera.position), m0), 'Model: the range\'s box and free view do not move the camera');
  E.setView({ scene: 'range' }); settle(2);
  const b = E._t.rangeScreenBox(), F = E._t.freeRect();
  need(E._t.scene.fog.far >= 260 && E._t.scene.fog.far > E._t.camera.position.distanceTo(E._t.rangeView().target), 'Search ranges: the fog follows the camera\'s distance (the drawing is not fogged out)');
  need(b.x0 >= F.x0 - 0.5 && b.x1 <= F.x1 + 0.5 && b.y0 >= F.y0 - 0.5 && b.y1 <= F.y1 + 0.5, 'Search ranges: both ends inside the free view');
  E.resize(1100, 760); E.setInsets(384, 334, 84, 104); E.setRangeFree({ l: 384, r: 334, t: 172, b: 104 }); settle(2);
  const b2 = E._t.rangeScreenBox(), F2 = E._t.freeRect();
  need(b2.x0 >= F2.x0 - 0.5 && b2.x1 <= F2.x1 + 0.5 && b2.y0 >= F2.y0 - 0.5 && b2.y1 <= F2.y1 + 0.5, 'Search ranges: re-framed at 1100 x 760');
  E.resize(1440, 900); E.setInsets(404, 368, 84, 104); settle(1); E.setView({ scene: 'model' }); settle(2);
  need(deq(vec(E._t.camera.position), m0), 'Model: back from Search ranges, the camera as it was (' + vec(E._t.camera.position) + ' vs ' + m0 + ')');
  need(E._t.scene.fog.near === 90 && E._t.scene.fog.far === 260 && E._t.camera.far === 700, 'Model: the fog and the far plane are the previous ones again');
  log.push('range framing at 1440: box ' + [b.x0, b.x1, b.y0, b.y1].map(x => x.toFixed(0)) + ' in ' + [F.x0, F.x1, F.y0, F.y1].map(x => x.toFixed(0))); }
E.dispose();
console.log(log.join('\n'));
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
