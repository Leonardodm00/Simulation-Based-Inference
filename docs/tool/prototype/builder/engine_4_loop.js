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
var userMoved = false, lastAspect = 0;   // the user turned the camera: a new range no longer re-frames the view until the scene changes
if (controls) controls.addEventListener('start', function () { userMoved = true; if (play) play.follow = false; if (flight) { flight.dead = true; flight = null; } });

function resize(w, h) {
  size.w = Math.max(50, Math.round(w)); size.h = Math.max(50, Math.round(h));
  if (renderer.setSize) renderer.setSize(size.w, size.h, false);
  if (composer) composer.setSize(size.w, size.h);
  camera.aspect = size.w / size.h; applyInsets();
}
function paletteBasics() {
  scene.background = col(pal.ground); scene.fog.color = col(pal.ground); FOG_U.uFogColor.value = col(pal.ground);
  var bare = view.scene === 'range';   // the range is drawn on an empty ground: no grid, no shadows
  floor.material.opacity = pal.dark || bare ? 0 : 0.1; grid.visible = pal.dark && !bare;
  floor.visible = !bare;   // the shadow floor writes depth: in the range scene it would hide what lies below y = 0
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
  if (motion) { motionT = now; for (var i = 0; i < tensorMats.length; i++) tensorMats[i].uniforms.uTime.value = motionT; }
  if (controls) controls.update();
  if (composer) composer.render(); else if (renderer.render) renderer.render(scene, camera);
}
paletteBasics();
var api = {
  setArch: setArch, setPalette: setPalette,
  setView: function (v) {
    var was = view.scene; Object.assign(view, v);
    if (view.scene !== was) { userMoved = false; if (play) stopPlay(); if (view.scene === 'range' && focusPath !== 'model') { focusPath = 'model'; LAYERS.comp.children.slice().forEach(disposeObj); comps = []; }
      paletteBasics(); if (cur.A && view.scene === 'range') { lastAspect = rangeAspect(); apply(false); }
      refreshAlphas(0.5); if (cur.A) flyTo(overview(), 0.9); }
    else refreshAlphas(0.5); },
  setMotion: function (on) {           // D-232 V1 "Motion": off = no animation at all (tweens jump to their end, no shimmer, no forward pass)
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
    var asp = rangeAspect(); if (cur.A && view.scene === 'range' && Math.abs(asp - lastAspect) > 0.02) { lastAspect = asp; apply(false); ch = true; }
    if (ch && cur.A && focusPath === 'model' && !play) flyTo(overview(), 0.6); },
  redrawLabels: redrawLabels,
  setRangeBox: function (box) {        // the search's configured box: { lo: hp patch, hi: hp patch, loText, hiText }
    var nb = Object.assign({}, rangeBox, box || {});
    if (JSON.stringify(nb) === JSON.stringify(rangeBox)) return;
    rangeBox = nb; rangeCache = {}; if (cur.A) { apply(false); if (view.scene === 'range' && !userMoved) flyTo(overview(), 0.6); } },
  dispose: function () {
    alive = false; if (raf && typeof cancelAnimationFrame !== 'undefined') cancelAnimationFrame(raf);
    listeners.forEach(function (l) { l[0].removeEventListener(l[1], l[2]); });
    if (controls) controls.dispose();
    disposeObj(root);
    if (composer && composer.dispose) composer.dispose();
    if (renderer.dispose) renderer.dispose();
  },
  _t: { reg: reg, items: items, plan: plan, compsOf: compsOf, cur: cur, scene: scene, tick: tick, view: view,
        camera: camera, tweens: function () { return tweens.length; }, focusPath: function () { return focusPath; },
        comps: function () { return comps; }, playing: function () { return !!play; }, pickAt: pickAt, overview: overview }
};
if (!host.noLoop) frame();
return api;
