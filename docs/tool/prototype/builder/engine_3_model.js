// ===== engine, part 3: the model (items, morphing), focus, components, the forward pass =====
var root = new T.Group(); scene.add(root);
var LAYERS = { main: new T.Group(), ghost: new T.Group(), range: new T.Group(), loss: new T.Group(), label: new T.Group(),
               comp: new T.Group(), run: new T.Group() };
for (var lk in LAYERS) root.add(LAYERS[lk]);
var reg = {}, cur = { A: null, P: null }, view = { loss: false, range: false, ghosts: true, labels: true, scene: 'model' };
// view.scene (D-232 V4): 'range' shows the range layer alone (the model beneath it is hidden); 'model' shows the model, never the range
var focusPath = 'model', selComp = -1, comps = [], play = null, hoverKey = null;
function f3(v) { return (Math.round(v * 1000) / 1000).toString(); }

// ---------- what is drawn, as keyed items ----------
function items(A, P) {
  var out = [], tz = pal.dark ? hdr(col(pal.accent), 1.0) : col(pal.muted);
  function obj(key, sig, layer, zone, path, pos, make, extra) {
    out.push(Object.assign({ key: key, sig: sig + '|' + palName, layer: layer, kind: 'obj', zone: zone, path: path,
                             pos: pos, make: make }, extra || {}));
  }
  function ten(b) {
    out.push({ key: b.key, sig: 't', layer: 'main', kind: 'tensor', zone: b.zone, path: b.path,
               stage: b.stage, pos: new T.Vector3(b.x, YC, b.z || 0), d: b.d, seed: b.seed,
               make: function () { return makeTensor(b); } });
  }
  function lab(key, text, pos, opts, zone, path, extra) {
    obj('lab:' + key, 'L' + text + JSON.stringify(opts || {}), (extra && extra.layer) || 'label', zone, path, pos,
        function () { var g = new T.Group(); g.add(label(text, opts)); return g; }, extra);
  }
  obj('win', 'win' + A.W, 'main', 'win', 'win', new T.Vector3(0, 0, 0), function () { return makeWindow(A, P); });
  obj('trunk', 'trunk' + f3(P.encEnd), 'main', 'enc', null, new T.Vector3(),
      function () { return makeTrunk(P.win.x1 + 0.3, P.encEnd + 0.9); });
  P.bricks.forEach(ten);
  P.blocks.forEach(function (b) {
    var x0 = b.x - b.d.sx / 2 - GAPB * 0.45, x1 = b.x + b.d.sx / 2 + GAPB * 0.45, top = YC + b.d.sy / 2;
    obj('arc' + b.gi, [x0, x1, top].map(f3).join() + b.blk.proj, 'main', 'enc', b.path, new T.Vector3(),
        function () { return makeArc(x0, x1, top, b.blk.proj); }, { stage: b.stage });
  });
  P.groups.forEach(function (g) {
    var st = P.stages[g.s], src = new T.Vector3(st.x1 + 0.05, YC, 0), dst = new T.Vector3(P.poolX - 0.3, YC, g.z);
    obj('beam' + g.s, [src.x, dst.x, dst.z].map(f3).join(), 'main', 'head', 'head', new T.Vector3(),
        function () { return makeBeam(src, dst, tz, pal.dark ? 0.55 : 0.6, 0.015); });
    var mx = (A.head.fus ? P.lnX : P.poolX + (A.head.nops - 1) * 0.44) + 0.3;
    var src2 = new T.Vector3(mx, YC, g.z), dst2 = new T.Vector3(P.cat.x - P.cat.d.sx / 2 - 0.05, YC, 0);
    obj('merge' + g.s, [src2.x, src2.z, dst2.x].map(f3).join(), 'main', 'head', 'head', new T.Vector3(),
        function () { return makeBeam(src2, dst2, tz, pal.dark ? 0.45 : 0.5, 0.012); });
    if (A.head.fus) obj('ln' + g.s, 'ln' + f3(g.d.sy) + f3(g.d.sz), 'main', 'head', 'head', new T.Vector3(P.lnX, YC, g.z),
        function () { var w = new T.Group();
          w.add(makeRing(Math.max(g.d.sy, g.d.sz) * 0.6 + 0.12, pal.dark ? hdr(col(pal.accent), 1.4) : col(pal.ink), 0.85));
          var pb = pickBox(0.3, g.d.sy + 0.3, g.d.sz + 0.3, 'head'); w.add(pb); return w; });
  });
  obj('fan', 'fan' + f3(P.cat.x) + A.head.E + f3(P.cat.d.sy), 'main', 'head', 'head', new T.Vector3(),
      function () { return makeFan(P, A); });
  obj('l2', 'l2' + f3(P.emb.x) + f3(P.sph.x), 'main', 'emb', 'emb', new T.Vector3(), function () {
    return makeBeam(new T.Vector3(P.emb.x + 0.1, YC, 0), new T.Vector3(P.sph.x - P.sph.R, YC, 0), tz, 0.6, 0.012); });
  obj('sph', 'sph', 'main', 'emb', 'emb', new T.Vector3(P.sph.x, YC, 0), function () { return makeSphere(P); });
  obj('base', 'base', 'main', 'flow', 'base', new T.Vector3(P.base.x, YC, 0), function () { return makeFrame('base', 0, A.flow.K); });
  P.tr.forEach(function (f) {
    obj('fr' + f.k, 'fr' + f.k + '/' + A.flow.K, 'main', 'flow', 'tr:' + f.k, new T.Vector3(f.x, YC, 0),
        function () { return makeFrame('tr', f.k, A.flow.K); });
    obj('cond' + f.k, ['cond', f.k, A.flow.hlEff, A.flow.hf, A.flow.E].join('/'), 'main', 'flow', 'tr:' + f.k,
        new T.Vector3(f.x, 0, 0), function () { return makeCond(f.k, A); });
    obj('spl' + f.k, 'spl' + f.k + '/' + A.flow.bins, 'main', 'flow', 'tr:' + f.k, new T.Vector3(f.x, 0, 0),
        function () { return makeSpline(f.k, A.flow.bins); });
    var p0 = new T.Vector3(P.sph.x, YC + P.sph.R * 0.62, P.sph.R * 0.64 * 0.5);
    var p1 = new T.Vector3(f.x, YC + FS / 2 + 1.85, -1.25);
    obj('cb' + f.k, [p0.x, p1.x].map(f3).join(), 'main', 'flow', 'tr:' + f.k, new T.Vector3(), function () {
      return makeBeam(p0, p1, pal.dark ? hdr(col(pal.flag), 0.9) : col(pal.flag), pal.dark ? 0.35 : 0.4, 0.01); });
  });
  obj('box', 'box' + A.flow.K, 'main', 'flow', 'box', new T.Vector3(P.box.x, YC, 0), function () { return makeFrame('box', 0, A.flow.K); });
  obj('traj', 'traj' + A.flow.K + f3(P.base.x), 'main', 'flow', 'flow', new T.Vector3(), function () { return makeTraj(A, P); });
  obj('cube', 'cube' + A.M, 'main', 'post', 'post', new T.Vector3(P.cube.x, YC, 0), function () { return makeCube(A); });
  // labels
  var lb = { size: 0.4 }, ls = { size: 0.33, color: 'muted' };
  lab('win', 'window x · ' + A.W + ' bins', new T.Vector3(P.win.x1 / 2, YC + 1.85, 0), lb, 'win', 'win');
  lab('stem', 'stem · ' + A.stem.cout + ' ch × ' + A.stem.Lout, new T.Vector3(P.stem.x, YC + P.stem.d.sy / 2 + 0.55, 0), ls, 'enc', 'stem');
  P.stages.forEach(function (st) {
    lab('st' + st.s, 'stage ' + (st.s + 1) + ' · ' + st.st.width + ' ch × ' + st.st.Lout,
        new T.Vector3((st.x0 + st.x1) / 2, st.top + 1.0 + 0.1 * Math.min(4, st.x1 - st.x0), 0), ls, 'enc', 'stage:' + st.s,
        { stage: st.s });
  });
  lab('head', 'head', new T.Vector3((P.headX0 + P.cat.x) / 2, YC + Math.max(P.cat.d.sy / 2, 1.2) + 0.7, 0), ls, 'head', 'head');
  lab('emb', 'z = h_{ψ}(x), ‖z‖ = 1', new T.Vector3(P.sph.x, YC + P.sph.R + 0.65, 0), lb, 'emb', 'emb');
  lab('base', 'noise u ~ N(0, I)', new T.Vector3(P.base.x, YC + FS / 2 + 0.5, 0), ls, 'flow', 'base');
  P.tr.forEach(function (f) { lab('tr' + f.k, '' + f.k, new T.Vector3(f.x, YC - FS / 2 - 0.25, FS / 2 + 0.15),
                                  { size: 0.3, color: 'muted', mono: true }, 'flow', 'tr:' + f.k); });
  lab('box', 'θ = σ(y) in the box', new T.Vector3(P.box.x, YC + FS / 2 + 0.5, 0), ls, 'flow', 'box');
  lab('post', 'q_{ω}(θ | h_{ψ}(x)) · ' + A.M + ' member' + (A.M > 1 ? 's' : ''),
      new T.Vector3(P.cube.x, YC + CS / 2 + 1.2, 0), lb, 'post', 'post');
  lab('enc', 'encoder h_{ψ}', new T.Vector3((P.stem.x + P.encEnd) / 2, YC + 5.6, 0),
      { size: 0.62, caps: true, weight: 700, color: 'muted' }, 'enc', 'enc');
  lab('flowT', 'flow q_{ω}', new T.Vector3((P.flowX0 + P.flowX1) / 2, YC + 5.6, 0),
      { size: 0.62, caps: true, weight: 700, color: 'muted' }, 'flow', 'flow');
  // the other members of the ensemble
  for (var m = 1; m < A.M; m++) (function (m) {
    obj('gh' + m, 'gh' + m + '/' + A.M + '/' + [A.hp.d, A.hp.wm, A.hp.fam, A.hp.fus, A.hp.pool, A.hp.E, A.flow.K].join(),
        'ghost', 'ghost', null, new T.Vector3(0, 0, -6.5 * m), function () { return makeGhost(P, m, A.M); });
  })(m);
  // the search's range: the smallest and largest encoders of the configured box, as outlines in front
  var rbLo = rangeBox.lo, rbHi = rangeBox.hi, sigLo = JSON.stringify(rbLo), sigHi = JSON.stringify(rbHi);
  var Plo = rangePlan(rbLo), Phi = rangePlan(rbHi), zHi = 6.2 + Math.max(4.5, rangeDepth(Plo) / 2 + rangeDepth(Phi) / 2 + 1.2);
  obj('rgmin', 'rgmin' + sigLo, 'range', 'range', null, new T.Vector3(0, 0, 6.2), function () {
    return makeRange(Plo, 'min', pal.dark ? col(pal.muted) : col(pal.muted)); });
  obj('rgmax', 'rgmax' + sigHi + f3(zHi), 'range', 'range', null, new T.Vector3(0, 0, zHi), function () {
    return makeRange(Phi, 'max', pal.dark ? col(pal.flag) : col(pal.flag)); });
  lab('rgmin', rangeBox.loText, new T.Vector3(P.stem.x - 1, YC + rangeHeight(Plo) / 2 + 0.7, 6.2),
      { size: 0.36, color: 'muted', align: 'left' }, 'range', null, { layer: 'range' });
  lab('rgmax', rangeBox.hiText, new T.Vector3(P.stem.x - 1, YC + rangeHeight(Phi) / 2 + 0.7, zHi),
      { size: 0.36, color: 'flag', align: 'left' }, 'range', null, { layer: 'range' });
  // the flow of each end (D-235), on its end's row, where that end's own flow sits along the line: the same outlines' means
  var Alo = rangeArch(rbLo), Ahi = rangeArch(rbHi);
  obj('rgfmin', 'rgfmin' + sigLo, 'range', 'range', null, new T.Vector3(0, 0, 6.2), function () {
    return makeRangeFlow(Plo, Alo, pal.dark ? col(pal.muted) : col(pal.muted)); });
  obj('rgfmax', 'rgfmax' + sigHi + f3(zHi), 'range', 'range', null, new T.Vector3(0, 0, zHi), function () {
    return makeRangeFlow(Phi, Ahi, pal.dark ? col(pal.flag) : col(pal.flag)); });
  if (rangeBox.loFlowText) lab('rgfmin', rangeBox.loFlowText, new T.Vector3(Plo.base.x - FS / 2, YC + FS / 2 + 2.7, 6.2),
      { size: 0.36, color: 'muted', align: 'left' }, 'range', null, { layer: 'range' });
  if (rangeBox.hiFlowText) lab('rgfmax', rangeBox.hiFlowText, new T.Vector3(Phi.base.x - FS / 2, YC + FS / 2 + 2.7, zHi),
      { size: 0.36, color: 'flag', align: 'left' }, 'range', null, { layer: 'range' });
  // the training objective: where each of its three terms attaches (a term switched off is not drawn)
  var hp = A.hp, dsnOn = hp.dsnOn !== 0, repOn = hp.repOn !== 0;
  function fmtw(v) { return Number(Math.pow(10, v).toPrecision(2)).toString(); }
  if (dsnOn) obj('ldsn', 'ldsn', 'loss', 'loss', 'loss:dsn', new T.Vector3(P.sph.x, YC, 0), function () { return makeTriplet(P); });
  obj('lnpe', 'lnpe', 'loss', 'loss', 'loss:npe', new T.Vector3(P.cube.x, YC, 0), function () { return makeNpeMark(P); });
  if (repOn) obj('lrep', 'lrep', 'loss', 'loss', 'loss:rep', new T.Vector3(P.cube.x, YC, 0), function () { return makeRepMark(P); });
  if (repOn) obj('lsg', 'lsg' + f3(P.flowX0) + f3(P.flowX1), 'loss', 'loss', 'loss:rep', new T.Vector3(), function () {
    var g = new T.Group(), w = P.flowX1 - P.flowX0 + 0.6;
    var pane = new T.Mesh(GEO.plane, basic(pal.dark ? col(pal.flag) : col(pal.flag), 0.07, { side: T.DoubleSide, depthWrite: false }));
    pane.material.userData.noDepth = true; pane.scale.set(w, FS + 4.6, 1);
    pane.position.set((P.flowX0 + P.flowX1) / 2, YC + 0.7, FS / 2 + 0.6); g.add(pane);
    var arc = makeBeam(new T.Vector3(P.cube.x - CS / 2, YC + CS / 2, 0), new T.Vector3(P.sph.x + 0.3, YC + P.sph.R, 0),
                       pal.dark ? hdr(col(pal.flag), 1.4) : col(pal.flag), 0.9, 0.025);
    g.add(arc); g.userData.arc = arc; return g; });
  lab('lnpe', '−log q_{ω}(θ | h_{ψ}(x))', new T.Vector3(P.cube.x, YC - CS / 2 - 0.7, CS / 2), { size: 0.4, color: 'flag' },
      'loss', 'loss:npe', { layer: 'loss' });
  if (dsnOn) lab('ldsn', 'λ_{dsn} = ' + fmtw(hp.lamDsn == null ? -1 : hp.lamDsn) + ' · ℓ_{DSN}: triplet, cosine', new T.Vector3(P.sph.x, YC - P.sph.R - 0.6, 0),
      { size: 0.36, color: 'flag' }, 'loss', 'loss:dsn', { layer: 'loss' });
  if (repOn) lab('lrep', 'λ_{rep} = ' + fmtw(hp.lamRep == null ? -1 : hp.lamRep) + ' · L_{rep}: replicates agree · stop-gradient on ω',
      new T.Vector3((P.flowX0 + P.flowX1) / 2, YC + FS / 2 + 3.3, FS / 2 + 0.6), { size: 0.36, color: 'flag' }, 'loss', 'loss:rep',
      { layer: 'loss' });
  return out;
}
var rangeCache = {};
var rangeBox = { lo: { d: 3, wm: 1.5 }, hi: { d: 6, wm: 3.0 },
  loText: 'search’s smallest · depth 3, ×1.5', hiText: 'search’s largest · depth 6, ×3' };
function rangeArch(patch) {          // the architecture of one end: the drawn model's settings, patched by the end's
  var k = 'A' + JSON.stringify(patch);
  if (!rangeCache[k]) rangeCache[k] = host.arch(Object.assign({}, cur.A.hp, patch));
  return rangeCache[k];
}
function rangePlan(patch) {           // the layout of the encoder at the drawn model's settings, patched
  var k = JSON.stringify(patch);
  if (!rangeCache[k]) rangeCache[k] = plan(host.arch(Object.assign({}, cur.A.hp, patch)));
  return rangeCache[k];
}
function rangeDepth(Pr) { var m = 0; Pr.bricks.forEach(function (b) { if (b.zone === 'enc') m = Math.max(m, b.d.sz); }); return m; }
function rangeHeight(Pr) { var m = 0; Pr.bricks.forEach(function (b) { if (b.zone === 'enc') m = Math.max(m, b.d.sy); }); return m; }
function makeTraj(A, P) {            // a few particles' paths through the frames: the flow's transport
  var g = new T.Group(), xs = [P.base.x].concat(P.tr.map(function (f) { return f.x; })).concat([P.box.x]);
  var sc = FS / 2 / 3.3, b = FS * 0.78, c = pal.dark ? col(pal.accent) : col(pal.muted);
  for (var i = 0; i < 26; i++) {
    var u = BASE[i * 13 % NP], pts = [];
    xs.forEach(function (x, s) {
      var st = s === xs.length - 1 ? A.flow.K + 1 : s, y = stageXY(st, A.flow.K, u);
      pts.push(s === xs.length - 1 ? new T.Vector3(x, YC + (y[1] - 0.5) * b, (y[0] - 0.5) * b)
                                   : new T.Vector3(x, YC + y[1] * sc, y[0] * sc));
    });
    var cu = new T.CatmullRomCurve3(pts, false, 'centripetal');
    g.add(new T.Line(new T.BufferGeometry().setFromPoints(cu.getPoints(xs.length * 10)), lineMat(c, pal.dark ? 0.16 : 0.2)));
  }
  return g;
}

// ---------- applying a new architecture: morph what persists, fade the rest ----------
function inFocus(it) {
  var F = focusPath;
  if (F === 'model') return true;
  if (it.layer === 'ghost' || it.layer === 'range') return false;
  var base = F.split('/')[0];
  if (base === 'enc') return it.zone === 'enc' || it.zone === 'head' || it.zone === 'emb';
  if (base === 'flow') return it.zone === 'flow';
  if (base.indexOf('stage:') === 0) return it.stage === +base.slice(6);
  if (base.indexOf('loss:') === 0) return it.path === base || it.zone === 'loss';
  return it.path === base;
}
function alphaOf(it) {
  if (it.layer === 'label' && !view.labels) return 0;
  if (focusPath !== 'model' && isExploded(focusPath.split('/')[0]) && it.path === focusPath.split('/')[0]) return 0.14;
  return inFocus(it) ? 1 : (it.layer === 'label' ? 0.12 : 0.16);
}
function layerOn(name) {
  if (name === 'range') return view.scene === 'range';
  if (view.scene === 'range') return false;
  if (name === 'ghost') return view.ghosts && cur.A && cur.A.M > 1;
  if (name === 'loss') return view.loss;
  return true;
}
function syncDims(o) {
  var s = o.userData.mesh.scale;
  o.userData.mat.uniforms.uDims.value.set(Math.max(1, s.x / TSTEP), Math.max(1, s.y / CELL), Math.max(1, s.z / CELL));
}
function retire(r) {
  var o = r.obj; o.userData.retired = true;
  fade(o, o.userData.alpha == null ? 1 : o.userData.alpha, 0, 0.35, function () { disposeObj(o); });
}
function apply(first) {
  var A = cur.A, P = cur.P, its = items(A, P), seen = {}, dur = first ? 0.01 : 0.95;
  its.forEach(function (it, idx) {
    seen[it.key] = true;
    var r = reg[it.key], target = layerOn(it.layer) ? alphaOf(it) : 0;
    if (r && r.it.kind === it.kind && r.it.sig === it.sig) {
      var o = r.obj, p0 = o.position.clone(), p1 = it.pos.clone();
      if (it.kind === 'tensor') {
        var s0 = o.userData.mesh.scale.clone(), s1 = new T.Vector3(it.d.sx, it.d.sy, it.d.sz);
        if (p0.distanceTo(p1) > 1e-6 || s0.distanceTo(s1) > 1e-6) tween(dur, function (u) { var e = ease(u); o.position.lerpVectors(p0, p1, e);
          o.userData.mesh.scale.lerpVectors(s0, s1, e); o.userData.edges.scale.copy(o.userData.mesh.scale); syncDims(o); },
          null, first ? 0 : Math.min(0.3, idx * 0.004));
      } else if (p0.distanceTo(p1) > 1e-6) tween(dur, function (u) { o.position.lerpVectors(p0, p1, ease(u)); });
      r.it = it; o.userData.it = it;
      if (Math.abs(alphaGoal(o) - target) > 0.01) fade(o, o.userData.alpha == null ? 1 : o.userData.alpha, target, 0.5);
    } else {
      if (r) retire(r);
      var o2 = it.make(); o2.position.copy(it.pos); o2.userData.it = it; o2.userData.key = it.key;
      LAYERS[it.layer].add(o2); reg[it.key] = { obj: o2, it: it };
      if (it.kind === 'tensor') {
        var m = o2.userData.mesh, full = m.scale.clone();
        if (!first) {
          m.scale.y = 0.001; o2.userData.edges.scale.copy(m.scale);
          tween(0.8, function (u) { m.scale.y = 0.001 + (full.y - 0.001) * easeOut(u); o2.userData.edges.scale.copy(m.scale); syncDims(o2); },
                null, 0.35 + Math.min(0.3, idx * 0.004));
        }
      }
      fade(o2, 0, target, first ? 0.01 : 0.6, null, first ? 0 : 0.4);
    }
  });
  for (var k in reg) if (!seen[k]) { retire(reg[k]); delete reg[k]; }
  gridMat.uniforms.uCenter.value.set(P.end / 2, 0, 0); gridMat.uniforms.uRadius.value = P.end * 0.75 + 20;
  sun.position.set(P.end / 2 - 30, 50, 34); sun.target.position.set(P.end / 2, 0, 0);
  var sc = sun.shadow.camera; sc.left = -P.end * 0.65 - 10; sc.right = P.end * 0.65 + 10; sc.updateProjectionMatrix();
}
function refreshAlphas(dur) {
  for (var k in reg) {
    var r = reg[k], target = layerOn(r.it.layer) ? alphaOf(r.it) : 0, a = r.obj.userData.alpha == null ? 1 : r.obj.userData.alpha;
    if (Math.abs(alphaGoal(r.obj) - target) > 0.01) fade(r.obj, a, target, dur == null ? 0.45 : dur);
  }
}

// ---------- the camera ----------
var flight = null, VIEW_DIR = new T.Vector3(-0.2, 0.42, 0.885);
function fitView(box, dir, pad) {
  var c = box.getCenter(new T.Vector3()), d = (dir || VIEW_DIR).clone().normalize();
  var right = new T.Vector3().crossVectors(new T.Vector3(0, 1, 0), d).normalize(), up = new T.Vector3().crossVectors(d, right).normalize();
  var vf = Math.tan(camera.fov * Math.PI / 360) * Math.max(0.3, 1 - (insets.t + insets.b) / size.h),
      hf = Math.tan(camera.fov * Math.PI / 360) * camera.aspect * Math.max(0.3, 1 - (insets.l + insets.r) / size.w), need = 0.1;
  [box.min.x, box.max.x].forEach(function (x) { [box.min.y, box.max.y].forEach(function (y) { [box.min.z, box.max.z].forEach(function (z) {
    var o = new T.Vector3(x, y, z).sub(c), od = o.dot(d);
    need = Math.max(need, Math.abs(o.dot(right)) / hf + od, Math.abs(o.dot(up)) / vf + od);
  }); }); });
  need *= pad || 1.08;
  return { target: c, pos: c.clone().add(d.multiplyScalar(need)) };
}
function flyTo(v, dur) {
  if (!v) return;
  var p0 = camera.position.clone(), q0 = controls ? controls.target.clone() : new T.Vector3(), p1 = v.pos.clone(), q1 = v.target.clone();
  var lift = Math.min(6, p0.distanceTo(p1) * 0.12);
  if (flight) flight.dead = true;
  flight = tween(dur || 1.35, function (u) {
    var e = ease(u); camera.position.lerpVectors(p0, p1, e); camera.position.y += Math.sin(Math.PI * e) * lift;
    if (controls) controls.target.lerpVectors(q0, q1, e); else camera.lookAt(q1);
  }, function () { flight = null; });
  flight.end = { pos: p1.clone(), target: q1.clone() };
}
function boxOf(filter) {
  var b = new T.Box3(), any = false;
  for (var k in reg) { var r = reg[k];
    if (r.it.layer === 'label' || r.it.layer === 'loss' || !filter(r.it)) continue;
    b.expandByObject(r.obj); any = true; }
  return any ? b : null;
}
function overview() { var b = boxOf(function (it) { return it.layer === 'main'; }); return b ? fitView(b, VIEW_DIR, 1.02) : null; }
// ---------- the framing of the search's range (contract, "V4 framing in Search ranges") ----------
// In Search ranges only: the view direction, elevation and style stay the drawing's (VIEW_DIR); the camera's distance and
// target are chosen so that both ends, encoder and flow with their labels, project inside the free view (the rectangle the
// frame reports, in pixels of the canvas) with a small margin. The Model view keeps overview() and its own limits.
var rangeFree = null, RANGE_MARGIN = 14;
function freeRect() {
  var f = rangeFree || { l: insets.l, r: insets.r, t: insets.t, b: insets.b };
  return { x0: f.l + RANGE_MARGIN, x1: size.w - f.r - RANGE_MARGIN, y0: f.t + RANGE_MARGIN, y1: size.h - f.b - RANGE_MARGIN };
}
function rangePoints(cam) {   // the corners of the range layer's drawings and of its labels (sprites face the camera)
  var pts = [], q = cam.quaternion, R = new T.Vector3(1, 0, 0).applyQuaternion(q), U = new T.Vector3(0, 1, 0).applyQuaternion(q);
  for (var k in reg) { var r = reg[k]; if (r.it.layer !== 'range') continue;
    var o = r.obj, shift = r.it.pos.clone().sub(o.position), bx = new T.Box3(), any = false;
    o.updateMatrixWorld(true);
    o.traverse(function (c) {
      if (c.isSprite) { var w = c.getWorldPosition(new T.Vector3()).add(shift), sx = c.scale.x, sy = c.scale.y;
        [-c.center.x * sx, (1 - c.center.x) * sx].forEach(function (a) { [-c.center.y * sy, (1 - c.center.y) * sy].forEach(function (b) {
          pts.push(w.clone().addScaledVector(R, a).addScaledVector(U, b)); }); });
        return; }
      if (c.geometry && c.geometry.attributes && c.geometry.attributes.position) {
        if (!c.geometry.boundingBox) c.geometry.computeBoundingBox();
        bx.union(c.geometry.boundingBox.clone().applyMatrix4(c.matrixWorld)); any = true; } });
    if (any) { bx.translate(shift); [bx.min.x, bx.max.x].forEach(function (x) { [bx.min.y, bx.max.y].forEach(function (y) { [bx.min.z, bx.max.z].forEach(function (z) {
      pts.push(new T.Vector3(x, y, z)); }); }); }); }
  }
  return pts;
}
function projBox(cam, pts) {
  var b = { x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity }, v = new T.Vector3();
  pts.forEach(function (p) { v.copy(p).project(cam); var x = (v.x + 1) / 2 * size.w, y = (1 - v.y) / 2 * size.h;
    b.x0 = Math.min(b.x0, x); b.x1 = Math.max(b.x1, x); b.y0 = Math.min(b.y0, y); b.y1 = Math.max(b.y1, y); });
  return b;
}
function rangeView() {
  var cam = camera.clone(), d = VIEW_DIR.clone().normalize();
  cam.updateMatrixWorld(true); var pts0 = rangePoints(cam); if (!pts0.length) return null;
  var bb = new T.Box3().setFromPoints(pts0), v0 = fitView(bb, d, 1.0), tgt = v0.target.clone(), dist = v0.pos.distanceTo(v0.target);
  var F = freeRect(), fw = Math.max(40, F.x1 - F.x0), fh = Math.max(40, F.y1 - F.y0);
  function place() { cam.position.copy(tgt).addScaledVector(d, dist); cam.lookAt(tgt); cam.updateMatrixWorld(true); cam.updateProjectionMatrix(); }
  var b = null;
  for (var i = 0; i < 24; i++) {
    place(); var pts = rangePoints(cam); b = projBox(cam, pts);
    var s = Math.max((b.x1 - b.x0) / fw, (b.y1 - b.y0) / fh), wpp = 2 * dist * Math.tan(cam.fov * Math.PI / 360) / size.h;
    var R = new T.Vector3(1, 0, 0).applyQuaternion(cam.quaternion), U = new T.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
    var dx = (b.x0 + b.x1) / 2 - (F.x0 + F.x1) / 2, dy = (b.y0 + b.y1) / 2 - (F.y0 + F.y1) / 2;
    tgt.addScaledVector(R, dx * wpp).addScaledVector(U, -dy * wpp);
    if (Math.abs(s - 1) < 0.004 && Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) break;
    dist *= Math.max(0.5, Math.min(2, s));
  }
  for (var j = 0; j < 40; j++) { place(); b = projBox(cam, rangePoints(cam));
    if (b.x0 >= F.x0 && b.x1 <= F.x1 && b.y0 >= F.y0 && b.y1 <= F.y1) break; dist *= 1.01; }
  return { target: tgt, pos: cam.position.clone(), dist: dist };
}
var modelCam = null;   // the Model view's camera when Search ranges was opened, given back when it closes
function setDepthScale(k) {  // the fog and the far plane in proportion to the camera's distance, so that a farther camera
  // sees the drawing as the Model view's camera sees the model (the same style); 1 is the Model view's own
  scene.fog.near = 90 * k; scene.fog.far = 260 * k; FOG_U.uFogNear.value = 90 * k; FOG_U.uFogFar.value = 260 * k;
  camera.far = 700 * k; camera.updateProjectionMatrix();
}
function frameRange(dur) {
  if (view.scene !== 'range' || !cur.A) return;
  var v = rangeView(); if (!v) return;
  setDepthScale(Math.max(1, v.dist / 175));   // 175: the Model view's distance to the example's model at 1440 x 900
  if (controls) controls.maxDistance = Math.max(220, v.dist * 1.25);
  flyTo(v, dur);
}

// ---------- components: an element opened into its row of operations ----------
function isExploded(p) { return p === 'stem' || p === 'head' || p.indexOf('block:') === 0 || p.indexOf('tr:') === 0; }
function padAmount(Lin, Lout, k, s) { return Math.max(0, (Lout - 1) * s + k - Lin); }
function compsOf(path) {
  var A = cur.A, c = [];
  function add(op, name, sub, C, L, extra) { c.push(Object.assign({ op: op, name: name, sub: sub, C: C, L: L, lane: 'main' }, extra || {})); }
  if (path === 'stem') {
    var st = A.stem, pd = padAmount(st.Lin, st.Lout, 5, 4);
    add('pad', 'padding', pd + ' zero' + (pd === 1 ? '' : 's') + ' at the end · ' + st.Lin + ' → ' + (st.Lin + pd), 1, st.Lin + pd);
    add('conv', 'convolution, kernel 5, stride 4', '1 → ' + st.cout + ' ch · ' + (st.Lin + pd) + ' → ' + st.Lout + ' steps', st.cout, st.Lout, { params: st.conv });
    add('gn', 'GroupNorm', st.G + ' group' + (st.G > 1 ? 's' : '') + ' of ' + (st.cout / st.G) + ' ch', st.cout, st.Lout, { params: st.gn, G: st.G });
    add('relu', 'ReLU', 'negative values to 0', st.cout, st.Lout);
    return c;
  }
  if (path.indexOf('block:') === 0) {
    var gi = +path.slice(6), b = null;
    A.stages.forEach(function (s) { s.blocks.forEach(function (x) { if (x.gi === gi) b = x; }); });
    if (!b) return c;
    var pdb = b.s > 1 ? padAmount(b.Lin, b.Lout, 3, b.s) : 0, io = b.cin + ' → ' + b.cout + ' ch';
    if (A.hp.fam === 0) {
      if (b.s > 1) add('pad', 'padding', pdb + ' zero' + (pdb === 1 ? '' : 's') + ' · ' + b.Lin + ' → ' + (b.Lin + pdb), b.cin, b.Lin + pdb);
      add('conv', 'convolution, kernel 3' + (b.s > 1 ? ', stride 2' : ''), io + ' · ' + b.Lin + ' → ' + b.Lout + ' steps', b.cout, b.Lout, { params: b.parts.conv1 });
      add('gn', 'GroupNorm', b.G + ' groups of ' + (b.cout / b.G) + ' ch', b.cout, b.Lout, { params: b.parts.gn1, G: b.G });
      add('relu', 'ReLU', 'negative values to 0', b.cout, b.Lout);
      add('conv', 'convolution, kernel 3', b.cout + ' → ' + b.cout + ' ch · same length', b.cout, b.Lout, { params: b.parts.conv2 });
      add('gn0', 'GroupNorm, scale starts at 0', b.G + ' groups', b.cout, b.Lout, { params: b.parts.gn2, G: b.G });
    } else {
      add('conv1', '1×1 convolution', io, b.cout, b.Lin, { params: b.parts.c1 });
      add('gn', 'GroupNorm', b.G + ' groups of ' + (b.cout / b.G) + ' ch', b.cout, b.Lin, { params: b.parts.gn1, G: b.G });
      add('relu', 'ReLU', 'negative values to 0', b.cout, b.Lin);
      if (b.s > 1) add('pad', 'padding', pdb + ' zero' + (pdb === 1 ? '' : 's') + ' · ' + b.Lin + ' → ' + (b.Lin + pdb), b.cout, b.Lin + pdb);
      add('gconv', 'grouped convolution, kernel 3' + (b.s > 1 ? ', stride 2' : ''), b.groups + ' group' + (b.groups > 1 ? 's' : '') + ' of ' + b.gwidth + ' ch · ' + b.Lin + ' → ' + b.Lout, b.cout, b.Lout, { params: b.parts.c2 });
      add('gn', 'GroupNorm', b.G + ' groups', b.cout, b.Lout, { params: b.parts.gn2, G: b.G });
      add('relu', 'ReLU', 'negative values to 0', b.cout, b.Lout);
      add('conv1', '1×1 convolution', b.cout + ' → ' + b.cout + ' ch', b.cout, b.Lout, { params: b.parts.c3 });
      add('gn0', 'GroupNorm, scale starts at 0', b.G + ' groups', b.cout, b.Lout, { params: b.parts.gn3, G: b.G });
    }
    if (b.proj) add('proj', 'shortcut: 1×1 convolution' + (b.s > 1 ? ', stride 2' : '') + ' + GroupNorm', io, b.cout, b.Lout,
                    { params: b.parts.proj + b.parts.projgn, lane: 'short' });
    else add('id', 'shortcut: the input itself', 'identity, no parameters', b.cin, b.Lin, { lane: 'short' });
    add('add', 'add', 'main path + shortcut', b.cout, b.Lout);
    add('relu', 'ReLU', 'after the sum', b.cout, b.Lout);
    add('drop', 'dropout', A.hp.drop > 0 ? 'p = ' + A.hp.drop.toFixed(2) + ' in training' : 'p = 0: an identity', b.cout, b.Lout);
    return c;
  }
  if (path === 'head') {
    var h = A.head, ws = h.fw;
    add('pool', 'pooling over time', h.ops.join(', ') + ' · ' + (h.fus ? 'every stage' : 'the last stage'), ws[ws.length - 1], 1,
        { params: 0, n: h.nops });
    if (h.fus) add('ln', 'LayerNorm per stage', ws.length + ' stage' + (ws.length > 1 ? 's' : ''), ws[ws.length - 1], 1, { params: h.ln });
    add('cat', 'concatenation', h.hin + ' numbers', h.hin, 1);
    add('lin', 'linear layer', h.hin + ' → ' + h.E, h.E, 1, { params: h.lin });
    add('l2', 'normalise to length 1', 'z on the unit sphere', h.E, 1);
    return c;
  }
  if (path.indexOf('tr:') === 0) {
    var k = +path.slice(3), F = A.flow;
    add('order', 'order of the parameters', k % 2 === 1 ? 'θ_{1} … θ_{' + F.D + '}' : 'reversed: θ_{' + F.D + '} … θ_{1}', F.D, 1);
    add('mlp', 'conditioner: masked MLP', (F.D + F.E) + ' in · ' + F.hlEff + ' × ' + F.hf + ' · ' + F.out + ' out', F.hf, 1,
        { params: F.per });
    add('sp', 'spline parameters', (3 * F.bins - 1) + ' per parameter × ' + F.D, F.out, 1);
    add('rqs', 'rational-quadratic spline', F.bins + ' bins on [−5, 5], monotonic', F.D, 1);
    return c;
  }
  return c;
}
function buildComps(path) {
  var g = LAYERS.comp; while (g.children.length) disposeObj(g.children[0]);
  comps = compsOf(path); selComp = -1;
  if (!comps.length) return null;
  var r = reg[path === 'head' ? 'cat' : (path === 'stem' ? 'stem' : (path.indexOf('block:') === 0 ? 'b' + path.slice(6) : 'fr' + path.slice(3)))];
  var cx = r ? r.obj.position.x : 0, main = comps.filter(function (q) { return q.lane === 'main'; }), gap = 1.75;
  var y = YC + 4.4, x0 = cx - (main.length - 1) * gap / 2, prev = null, mainIdx = 0, cs = 0.11, pts = [];
  var inner = new T.Group(); g.add(inner);
  comps.forEach(function (q, i) {
    var d = { L: Math.max(1, Math.min(q.L, 12)), rows: Math.max(1, Math.min(q.C, 9)), cols: 2 };
    d.sx = d.L * cs; d.sy = d.rows * cs; d.sz = d.cols * cs;
    var x, yy;
    if (q.lane === 'main') { x = x0 + mainIdx * gap; yy = y; mainIdx++; }
    else { var addI = main.findIndex(function (m) { return m.op === 'add'; }); x = x0 + Math.max(1, addI) * gap / 2; yy = y - 2.0; }
    var t = makeTensor({ d: d, seed: 300 + i, path: path + '/c' + i, key: 'c' + i });
    t.position.set(x, yy, 0); t.userData.mesh.userData.path = path + '/c' + i;
    t.userData.mat.uniforms.uDims.value.set(d.L, d.rows, d.cols); t.userData.mat.uniforms.uPulseW.value = 0.16;
    inner.add(t);
    var nm = label(q.name, { size: 0.26 }); nm.position.set(x, yy + d.sy / 2 + 0.42, 0); inner.add(nm);
    var sb = label(q.sub, { size: 0.2, color: 'muted', mono: true }); sb.position.set(x, yy - d.sy / 2 - 0.34, 0); inner.add(sb);
    var pb = pickBox(Math.max(1.2, d.sx + 0.5), d.sy + 1.2, 0.8, path + '/c' + i); pb.position.set(x, yy, 0); inner.add(pb);
    q.obj = t; q.x = x; q.y = yy;
    if (q.lane === 'main') { if (prev) pts.push(prev.x + 0.45, prev.y, 0, x - 0.45, yy, 0); prev = q; }
  });
  var sc = comps.find(function (q) { return q.lane === 'short'; }), ad = comps.find(function (q) { return q.op === 'add'; });
  var first = comps[0];
  if (sc && ad) pts.push(first.x - 0.6, first.y - 0.3, 0, sc.x - 0.5, sc.y, 0, sc.x + 0.5, sc.y, 0, ad.x, ad.y - 0.45, 0);
  var lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(pts, 3));
  inner.add(new T.LineSegments(lg, lineMat(pal.dark ? hdr(col(pal.accent), 1.2) : col(pal.ink), 0.8)));
  if (r) {   // a stem from the element up to its row
    var st = new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(cx, YC + 0.4, 0), new T.Vector3(cx, y - 1.0, 0)]),
                        lineMat(col(pal.muted), 0.5));
    inner.add(st);
  }
  setOpacity(inner, 0); fade(inner, 0, 1, 0.7, null, 0.25);
  inner.scale.set(0.6, 0.6, 0.6);
  tween(0.9, function (u) { var e = easeOut(u); inner.scale.setScalar(0.6 + 0.4 * e); }, null, 0.2);
  inner.position.y = 0;
  return inner;
}
function selectComp(i) {
  comps.forEach(function (q, j) {
    if (!q.obj) return; var u = q.obj.userData.mat.uniforms;
    u.uBand.value = 0; u.uClip.value = 0; u.uDrop.value = 0; u.uPulseOn.value = 0; u.uHover.value = j === i ? 1 : 0;
  });
  selComp = i;
  var q = comps[i]; if (!q || !q.obj) return;
  var u2 = q.obj.userData.mat.uniforms;
  if (q.op === 'gn' || q.op === 'gn0' || q.op === 'ln') u2.uBand.value = q.G || 4;
  if (q.op === 'relu') u2.uClip.value = 1;
  if (q.op === 'drop') u2.uDrop.value = Math.max(0.12, cur.A.hp.drop || 0);
  var b = new T.Box3().setFromObject(q.obj); b.expandByScalar(1.2);
  flyTo(fitView(b, new T.Vector3(-0.12, 0.22, 0.97), 1.6), 1.0);
}
function clearSel() {
  comps.forEach(function (q) { if (!q.obj) return; var u = q.obj.userData.mat.uniforms;
    u.uBand.value = 0; u.uClip.value = 0; u.uDrop.value = 0; u.uPulseOn.value = 0; u.uHover.value = 0;
    q.obj.userData.mesh.scale.x = q.obj.userData.edges.scale.x = Math.max(1, Math.min(q.L, 12)) * 0.11; });
  selComp = -1;
}
function stepComps() {               // the selected operation, animated
  var q = comps[selComp]; if (!q || !q.obj) return;
  var u = q.obj.userData.mat.uniforms, w = q.obj.userData.mesh.scale.x, x0 = q.obj.position.x - w / 2;
  if (q.op === 'conv' || q.op === 'gconv' || q.op === 'conv1' || q.op === 'proj' || q.op === 'mlp') {
    u.uPulseOn.value = 1; u.uPulseW.value = q.op === 'conv1' ? 0.07 : 0.17;
    var ph = (now * 0.55) % 1; u.uPulse.value = x0 + ph * w + (q.obj.parent ? q.obj.parent.parent.position.x : 0);
  }
  if (q.op === 'pool' || q.op === 'cat') { var s = 0.25 + 0.75 * (0.5 + 0.5 * Math.cos(now * 1.4)); q.obj.userData.mesh.scale.x = Math.max(0.11, s * 1.3); q.obj.userData.edges.scale.copy(q.obj.userData.mesh.scale); }
  if (q.op === 'add' || q.op === 'l2' || q.op === 'lin' || q.op === 'rqs' || q.op === 'sp' || q.op === 'order' || q.op === 'pad' || q.op === 'id') {
    u.uHover.value = 0.6 + 0.4 * Math.sin(now * 3.0);
  }
}

// ---------- focus: where the camera goes and what is shown ----------
function focus(path) {
  path = path || 'model';
  var base = path.split('/')[0], prevBase = focusPath.split('/')[0];
  focusPath = path;
  if (base !== prevBase || !LAYERS.comp.children.length) {
    var g = LAYERS.comp; while (g.children.length) disposeObj(g.children[0]); comps = []; selComp = -1;
    if (isExploded(base)) buildComps(base);
  }
  refreshAlphas();
  if (path.indexOf('/c') > 0) { selectComp(+path.split('/c')[1]); }
  else if (isExploded(base)) {
    clearSel();
    var inner = LAYERS.comp.children[0];
    if (inner) { var bb = new T.Box3(); comps.forEach(function (q) { bb.expandByObject(q.obj); });
      bb.expandByScalar(0.9); bb.max.y += 0.5; flyTo(fitView(bb, new T.Vector3(-0.1, 0.25, 0.96), 1.05), 1.4); }
  } else if (base === 'model') flyTo(overview(), 1.4);
  else {
    var box = boxOf(function (it) { return it.layer === 'main' && inFocus(it); });
    if (box) flyTo(fitView(box, base === 'post' || base === 'emb' ? new T.Vector3(-0.35, 0.38, 0.86) : VIEW_DIR, base === 'enc' || base === 'flow' ? 1.04 : 1.3), 1.35);
  }
  if (host.onFocus) host.onFocus(path, { comps: comps.map(function (q) { return { op: q.op, name: q.name, sub: q.sub, params: q.params, lane: q.lane }; }) });
}
function parentOf(path) {
  if (path.indexOf('/c') > 0) return path.split('/')[0];
  if (path.indexOf('block:') === 0) { var gi = +path.slice(6), s = 0;
    cur.A.stages.forEach(function (st, i) { st.blocks.forEach(function (b) { if (b.gi === gi) s = i; }); }); return 'stage:' + s; }
  if (path.indexOf('stage:') === 0 || path === 'stem' || path === 'head' || path === 'emb') return 'enc';
  if (path.indexOf('tr:') === 0 || path === 'base' || path === 'box') return 'flow';
  return 'model';
}

// ---------- the forward pass ----------
var runner = null;
function startPlay() {
  var A = cur.A, P = cur.P;
  if (play) stopPlay(true);
  play = { t0: now, dur: 9 + 0.3 * A.flow.K, follow: true, x0: -1.5, x1: P.end + 1.5, hopped: false };
  tensorMats.forEach(function (m) { m.uniforms.uPulseOn.value = 1; m.uniforms.uPulseW.value = 1.3; });
  if (!runner) {
    var geo = new T.BufferGeometry(), pos = new Float32Array(NP * 3), cl = new Float32Array(NP * 3), c = new T.Color(), pc = pointColor();
    for (var i = 0; i < NP; i++) { pc(i, c); c.multiplyScalar(pal.dark ? 1.6 : 1); cl[3 * i] = c.r; cl[3 * i + 1] = c.g; cl[3 * i + 2] = c.b; }
    geo.setAttribute('position', new T.BufferAttribute(pos, 3)); geo.setAttribute('color', new T.BufferAttribute(cl, 3));
    runner = new T.Points(geo, pointsMat(0.1, 0xffffff, 1)); runner.frustumCulled = false; LAYERS.run.add(runner);
  }
  runner.visible = false;
  if (host.onPlay) host.onPlay(true);
}
function stopPlay(quiet) {
  play = null;
  tensorMats.forEach(function (m) { m.uniforms.uPulseOn.value = 0; });
  if (runner) runner.visible = false;
  for (var k in reg) { var bd = reg[k].obj.userData.bead; if (bd) bd.visible = false; }
  var w = reg.win; if (w) paintWindow(w.obj, -99);
  if (!quiet && host.onPlay) host.onPlay(false);
}
function paintWindow(o, px) {
  var bars = o.userData.bars; if (!bars) return;
  var c = new T.Color(), tr = o.userData.tr, mx = o.userData.mx, glow = pal.dark ? hdr(col(pal.accent), 2.4) : col(pal.flag);
  for (var i = 0; i < tr.length; i++) {
    var x = (i + 0.5) * BAR, g = Math.exp(-Math.pow((x - px) / 0.9, 2));
    c.copy(o.userData.lo).lerp(o.userData.hi, tr[i] / mx).lerp(glow, g * 0.85); bars.setColorAt(i, c);
  }
  bars.instanceColor.needsUpdate = true;
}
function stepPlay() {
  if (!play) return;
  var A = cur.A, P = cur.P, u = (now - play.t0) / play.dur;
  if (u >= 1) { stopPlay(); if (play === null) flyTo(overview(), 1.6); return; }
  var px = play.x0 + (play.x1 - play.x0) * (0.5 - 0.5 * Math.cos(Math.PI * u));
  tensorMats.forEach(function (m) { m.uniforms.uPulse.value = px; });
  if (reg.win) paintWindow(reg.win.obj, px);
  for (var k in reg) {
    var o = reg[k].obj, bd = o.userData.bead, cu = o.userData.curve;
    if (bd && cu) { var a = cu.getPoint(0).x, b = cu.getPoint(1).x, t = (px - a) / Math.max(0.2, b - a);
      bd.visible = t > 0 && t < 1; if (bd.visible) bd.position.copy(cu.getPoint(clamp(t, 0, 1))); }
  }
  var sp = reg.sph && reg.sph.obj;
  if (sp && px > P.sph.x && !play.hopped) {
    play.hopped = true;
    var d0 = sp.userData.dir.clone(), d1 = new T.Vector3(Math.random() - 0.5, Math.random() * 0.8 + 0.1, Math.random() - 0.2).normalize();
    tween(0.7, function (v) { var e = ease(v), d = d0.clone().lerp(d1, e).normalize(); sp.userData.dir.copy(d);
      sp.userData.dot.position.copy(d).multiplyScalar(sp.userData.R);
      sp.userData.rad.geometry.setFromPoints([new T.Vector3(), d.clone().multiplyScalar(sp.userData.R)]);
      sp.userData.ring.position.copy(sp.userData.dot.position); sp.userData.ring.lookAt(d.clone().multiplyScalar(3).add(sp.position));
      sp.userData.ring.scale.setScalar(1 + 2.5 * v); sp.userData.ring.material.opacity = (1 - v) * 0.9; });
  }
  var xs = [P.base.x].concat(P.tr.map(function (f) { return f.x; })).concat([P.box.x]);
  if (runner) {
    runner.visible = px > xs[0] - 0.5 && px < xs[xs.length - 1] + 0.5;
    if (runner.visible) {
      var j = 0; while (j < xs.length - 2 && px > xs[j + 1]) j++;
      var f = clamp((px - xs[j]) / (xs[j + 1] - xs[j]), 0, 1), K = A.flow.K, pos = runner.geometry.attributes.position.array;
      var sc = FS / 2 / 3.3, bb = FS * 0.78;
      for (var i = 0; i < NP; i++) {
        var sa = j, sb2 = j + 1 === xs.length - 1 ? K + 1 : j + 1;
        var ya = stageXY(sa, K, BASE[i]), yb = stageXY(sb2, K, BASE[i]);
        var pa = [ya[0] * sc, ya[1] * sc], pbv = sb2 === K + 1 ? [(yb[0] - 0.5) * bb, (yb[1] - 0.5) * bb] : [yb[0] * sc, yb[1] * sc];
        var e2 = ease(f);
        pos[3 * i] = xs[j] + (xs[j + 1] - xs[j]) * f; pos[3 * i + 1] = YC + pa[1] + (pbv[1] - pa[1]) * e2; pos[3 * i + 2] = pa[0] + (pbv[0] - pa[0]) * e2;
      }
      runner.geometry.attributes.position.needsUpdate = true;
    }
  }
  var cb = reg.cube && reg.cube.obj;
  if (cb && cb.userData.cloud) cb.userData.cloud.material.size = 0.075 * (1 + 0.9 * Math.exp(-Math.pow((px - P.cube.x) / 1.6, 2)));
  if (play.follow && controls) {
    var tgt = new T.Vector3(clamp(px, P.win.x1 * 0.3, P.end - 2), YC + 0.4, 0);
    var want = tgt.clone().add(new T.Vector3(-4.5, 6.5, 17));
    camera.position.lerp(want, 0.045); controls.target.lerp(tgt, 0.07);
  }
}
