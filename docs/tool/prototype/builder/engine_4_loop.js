// ===== engine, part 4: the loop, the pointer, palettes, the interface to the frame =====
var raycaster = new T.Raycaster(), ndc = new T.Vector2(), down = null, lastMove = 0;
var alive = true, visible = true, raf = 0, lastHoverSent = 0, listeners = [];
function applyInsets() {     // keep the model centred in the space the panels leave free
  var dx = (insets.l - insets.r) / 2, dy = (insets.t - insets.b) / 2;
  if (dx || dy) camera.setViewOffset(size.w, size.h, -dx, -dy, size.w, size.h); else camera.clearViewOffset();
  camera.updateProjectionMatrix();
}
function on(el, ev, fn) { if (el && el.addEventListener) { el.addEventListener(ev, fn); listeners.push([el, ev, fn]); } }
function rectOf() { return canvas && canvas.getBoundingClientRect ? canvas.getBoundingClientRect() : { left: 0, top: 0, width: size.w, height: size.h }; }
function pickAt(cx, cy) {
  var rc = rectOf();
  ndc.set(((cx - rc.left) / rc.width) * 2 - 1, -((cy - rc.top) / rc.height) * 2 + 1);
  raycaster.setFromCamera(ndc, camera);
  var list = []; root.traverseVisible(function (o) { if (o.userData.pick) list.push(o); });
  var hits = raycaster.intersectObjects(list, false);
  var best = null;
  for (var i = 0; i < hits.length; i++) {
    var p = hits[i].object.userData.path; if (!p) continue;
    if (p.indexOf('/c') > 0) return p;            // an operation of the opened element wins
    if (!best) best = p;
  }
  return best;
}
function setHover(path, v) {
  if (!path) return;
  for (var k in reg) { var r = reg[k]; if (r.it.path === path && r.obj.userData.mat) r.obj.userData.mat.uniforms.uHover.value = v; }
  var base = focusPath.split('/')[0];
  comps.forEach(function (q, i) { if (q.obj && base + '/c' + i === path && i !== selComp) q.obj.userData.mat.uniforms.uHover.value = v; });
}
function onMove(e) {
  if (down || view.scene === 'range') return;
  var t = performance.now(); if (t - lastMove < 35) return; lastMove = t;
  var p = pickAt(e.clientX, e.clientY), rc = rectOf();
  if (p !== hoverKey) {
    setHover(hoverKey, 0); hoverKey = p; setHover(p, 1);
    if (canvas && canvas.style) canvas.style.cursor = p ? 'pointer' : 'grab';
    lastHoverSent = t; if (host.onHover) host.onHover(p, e.clientX - rc.left, e.clientY - rc.top);
  } else if (p && t - lastHoverSent > 90) { lastHoverSent = t; if (host.onHover) host.onHover(p, e.clientX - rc.left, e.clientY - rc.top); }
}
on(canvas, 'pointerdown', function (e) { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
on(canvas, 'pointerup', function (e) {
  if (!down) return;
  var dx = e.clientX - down.x, dy = e.clientY - down.y, quick = performance.now() - down.t < 500; down = null;
  if (dx * dx + dy * dy > 30 || !quick || view.scene === 'range') return;
  var p = pickAt(e.clientX, e.clientY);
  if (p) { if (p !== focusPath) focus(p); }
  else if (focusPath !== 'model') focus(parentOf(focusPath));
});
on(canvas, 'pointermove', onMove);
on(canvas, 'pointerleave', function () { setHover(hoverKey, 0); hoverKey = null; if (host.onHover) host.onHover(null, 0, 0); });
if (controls) controls.addEventListener('start', function () { if (play) play.follow = false; if (flight) { flight.dead = true; flight = null; } });

function resize(w, h) {
  var ch = Math.max(50, Math.round(w)) !== size.w || Math.max(50, Math.round(h)) !== size.h;
  size.w = Math.max(50, Math.round(w)); size.h = Math.max(50, Math.round(h));
  if (renderer.setSize) renderer.setSize(size.w, size.h, false);
  if (composer) composer.setSize(size.w, size.h);
  camera.aspect = size.w / size.h; applyInsets();
  if (ch && view.scene === 'range') frameRange(0.6);
}
function leaveRange() {      // back to the Model view: its camera and orbit limits where the previous engine would have left them
  if (controls) controls.maxDistance = 220;
  setDepthScale(1);
  var m = modelCam; modelCam = null; if (!m) return;
  flyTo({ pos: m.pos, target: m.target || overview().target }, 0.9);
}
function paletteBasics() {
  scene.background = col(pal.ground); scene.fog.color = col(pal.ground); FOG_U.uFogColor.value = col(pal.ground);
  floor.material.opacity = pal.dark ? 0 : 0.1; grid.visible = pal.dark;
  gridMat.uniforms.uColor.value = pal.dark ? mixc(pal.ground, pal.ink, 0.22) : col(pal.line);
  hemi.intensity = pal.dark ? 0.45 : 0.8; sun.intensity = pal.dark ? 0.9 : 1.6;
  scene.environmentIntensity = pal.dark ? 0.35 : 0.85;
  if (bloom) bloom.enabled = pal.dark;
}
function setPalette(name) {
  if (!PALS[name] || name === palName) return;
  palName = name; pal = PALS[name];
  paletteBasics(); retintTensors();
  for (var k in reg) { var r = reg[k]; if (r.it.kind === 'tensor') {
    r.obj.userData.edges.material.color = pal.dark ? hdr(col(pal.accent), 0.6) : col(pal.muted);
    r.obj.userData.edges.material.userData.baseOpacity = pal.dark ? 0.5 : 0.45; } }
  if (runner) { disposeObj(runner); runner = null; }
  if (cur.A) { apply(false); var base = focusPath.split('/')[0]; if (isExploded(base)) { LAYERS.comp.children.slice().forEach(disposeObj); focus(focusPath); } }
}
function setArch(A) {
  var first = !cur.A;
  cur.A = A; cur.P = plan(A); rangeCache = {};
  apply(first);
  if (first) {
    var v = overview();
    if (v) { camera.position.copy(v.pos); if (controls) { controls.target.copy(v.target); controls.update(); } else camera.lookAt(v.target); }
    return;
  }
  if (view.scene === 'range') frameRange(0.9);
  var base = focusPath.split('/')[0], exists = base === 'model' || base === 'enc' || base === 'flow' || base === 'win' ||
    base === 'emb' || base === 'post' || base === 'head' || base === 'stem' || base === 'base' || base === 'box' ||
    base.indexOf('loss:') === 0 || (base.indexOf('block:') === 0 && +base.slice(6) < A.nb) ||
    (base.indexOf('stage:') === 0 && +base.slice(6) < A.stages.length) || (base.indexOf('tr:') === 0 && +base.slice(3) <= A.flow.K);
  if (!exists) { focusPath = 'model'; focus('enc'); return; }
  if (isExploded(base)) { LAYERS.comp.children.slice().forEach(disposeObj); comps = []; setTimeoutish(function () { focus(focusPath); }, 0.5); }
  else refreshAlphas();
}
function setTimeoutish(fn, s) { tween(s, function () {}, fn); }
function frame() {
  if (!alive) return;
  raf = (host.raf || requestAnimationFrame)(frame);
  if (!visible) return;
  tick();
}
function tick(dtOverride) {
  now = dtOverride == null ? clock() : now + dtOverride;
  stepTweens(); stepPlay(); if (motion) stepComps();
  if (motion) for (var i = 0; i < tensorMats.length; i++) tensorMats[i].uniforms.uTime.value = now;
  if (controls) controls.update();
  if (composer) composer.render(); else if (renderer.render) renderer.render(scene, camera);
}
paletteBasics();
var api = {
  setArch: setArch, setPalette: setPalette,
  setView: function (v) {
    var was = view.scene; Object.assign(view, v);
    if (view.scene !== was && view.scene === 'range')   // the Model view's camera, kept to be given back
      modelCam = { pos: (flight && flight.end ? flight.end.pos : camera.position).clone(), target: flight && flight.end ? flight.end.target.clone() : (controls ? controls.target.clone() : null) };
    if (view.scene !== was) { if (play) stopPlay();
      if (was === 'range') leaveRange();
      if (focusPath !== 'model') { focusPath = 'model'; LAYERS.comp.children.slice().forEach(disposeObj); comps = []; refreshAlphas(0.5); if (view.scene === 'range') { var ov0 = overview(); if (ov0) modelCam = { pos: ov0.pos, target: ov0.target }; frameRange(0.9); } else flyTo(overview(), 0.9); return; } }
    refreshAlphas(0.5); if (view.scene !== was && view.scene === 'range') frameRange(0.9); },
  setMotion: function (on) {           // D-232 V1 "Motion": off = no animation (tweens end at once, no shimmer, no forward pass)
    motion = !!on; if (!motion && play) stopPlay(); },
  motion: function () { return motion; },
  scene: function () { return view.scene; },
  focus: function (p) { focus(p); }, back: function () { focus(parentOf(focusPath)); }, parentOf: parentOf,
  path: function () { return focusPath; },
  play: function () { if (!motion || view.scene === 'range') return; if (focusPath !== 'model') { focusPath = 'model'; LAYERS.comp.children.slice().forEach(disposeObj); comps = []; refreshAlphas(0.4); } startPlay(); },
  stop: function () { stopPlay(); flyTo(overview(), 1.2); },
  resize: resize, setVisible: function (v) { visible = !!v; },
  setInsets: function (l, r, t, b) { var ch = l !== insets.l || r !== insets.r || t !== insets.t || b !== insets.b;
    insets = { l: l, r: r, t: t, b: b }; applyInsets();
    if (view.scene === 'range') {      // the Model view's camera follows as the previous engine moved it (to the overview), unseen
      if (ch && cur.A && focusPath === 'model' && !play && modelCam) { var ov = overview(); if (ov) modelCam = { pos: ov.pos, target: ov.target }; }
      if (ch) frameRange(0.6); return; }
    if (ch && cur.A && focusPath === 'model' && !play) flyTo(overview(), 0.6); },
  setRangeFree: function (f) {         // the free view of Search ranges, in canvas pixels from each edge (the panels, the bar)
    var nf = f ? { l: f.l, r: f.r, t: f.t, b: f.b } : null; if (JSON.stringify(nf) === JSON.stringify(rangeFree)) return;
    rangeFree = nf; frameRange(0.6); },
  redrawLabels: redrawLabels,
  setRangeBox: function (box) {        // the search's configured box: { lo: hp patch, hi: hp patch, loText, hiText }
    var nb = Object.assign({}, rangeBox, box || {});
    if (JSON.stringify(nb) === JSON.stringify(rangeBox)) return;
    rangeBox = nb; rangeCache = {}; if (cur.A) { apply(false); frameRange(0.9); } },
  dispose: function () {
    alive = false; if (raf && typeof cancelAnimationFrame !== 'undefined') cancelAnimationFrame(raf);
    listeners.forEach(function (l) { l[0].removeEventListener(l[1], l[2]); });
    if (controls) controls.dispose();
    disposeObj(root);
    if (composer && composer.dispose) composer.dispose();
    if (renderer.dispose) renderer.dispose();
  },
  _t: { reg: reg, items: items, plan: plan, compsOf: compsOf, cur: cur, scene: scene, tick: tick, view: view,
        camera: camera, tweens: function () { return tweens.length; }, rangeView: rangeView, freeRect: freeRect, modelCam: function () { return modelCam; },
        rangeScreenBox: function () { camera.updateMatrixWorld(true); return projBox(camera, rangePoints(camera)); },
        controls: function () { return controls; }, focusPath: function () { return focusPath; },
        comps: function () { return comps; }, playing: function () { return !!play; }, pickAt: pickAt, overview: overview }
};
if (!host.noLoop) frame();
return api;
