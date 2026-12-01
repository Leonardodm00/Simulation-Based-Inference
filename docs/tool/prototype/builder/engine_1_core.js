// ===== engine, part 1: core (renderer, palettes, shaders, labels, tweens) =====
// Body of Component._engine(THREE, canvas, host).  host: callbacks and, in tests, stubs
// (renderer, noPost, noEnv, noControls, makeCanvas, now).  Nothing here is computed from data: the drawing shows the
// architecture; cell values, the trace and the particles are illustrative.
var T = THREE;
host = host || {};
var PALS = {
  forest: { ground: '#F5EFEA', surface: '#FBF8F5', line: '#DCCFC5', ink: '#0F4454', muted: '#47656E',
            accent: '#0F4454', flag: '#A6461C', dark: false },
  teal:   { ground: '#F5EFEA', surface: '#FBF8F5', line: '#DCCFC5', ink: '#3F3838', muted: '#5F5A57',
            accent: '#1A6B67', flag: '#AE3F2C', dark: false },
  rose:   { ground: '#000000', surface: '#121212', line: '#2C2C2C', ink: '#F4ECEC', muted: '#BBAAC0',
            accent: '#E9BCB9', flag: '#ED9E59', dark: true },
  olive:  { ground: '#000000', surface: '#121212', line: '#2C2C2C', ink: '#ECE9E2', muted: '#BDB7AB',
            accent: '#8A9A5B', flag: '#E27D60', dark: true }
};
var palName = PALS[host.palette] ? host.palette : 'rose', pal = PALS[palName];
var CELL = 0.14, TSTEP = 0.14, YC = 3.4, BAR = 0.05, FS = 2.8, FGAP = 2.1;
var t0 = (host.now ? host.now() : performance.now()) / 1000, now = 0;
var insets = { l: 0, r: 0, t: 0, b: 0 }, size = { w: 800, h: 500 };
function clock() { return (host.now ? host.now() : performance.now()) / 1000 - t0; }
function clamp(x, a, b) { return x < a ? a : (x > b ? b : x); }
function ease(t) { t = clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
function easeOut(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
function col(hex) { return new T.Color(hex); }
function mixc(a, b, t) { return col(a).lerp(col(b), t); }
function hdr(c, k) { return new T.Color(c.r * k, c.g * k, c.b * k); }
function mulberry(a) {
  return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
function gauss(r) { var u = 1 - r(), v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

// ---------- renderer, scene, camera, controls, post-processing ----------
var renderer = host.renderer || new T.WebGLRenderer({ canvas: canvas, antialias: true, alpha: false,
  preserveDrawingBuffer: true, powerPreference: 'high-performance' });
var DPR = Math.min(host.dpr || (typeof window !== 'undefined' && window.devicePixelRatio) || 1, 2);
if (renderer.setPixelRatio) renderer.setPixelRatio(DPR);
renderer.toneMapping = T.NoToneMapping;            // palette colours as authored
if (renderer.shadowMap) { renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap; }
var scene = new T.Scene();
var camera = new T.PerspectiveCamera(34, 1.6, 0.1, 700);
camera.position.set(-20, 26, 60);
var controls = null;
if (!host.noControls) {
  controls = new T.OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = 0.08; controls.minDistance = 2.5;
  controls.maxDistance = 700; controls.maxPolarAngle = Math.PI * 0.495; controls.screenSpacePanning = true;   // 700: the largest end of a range is framed from about 350
  controls.zoomSpeed = 0.9; controls.rotateSpeed = 0.65;
}
var composer = null, bloom = null;
if (!host.noPost) {
  composer = new T.EffectComposer(renderer);
  composer.addPass(new T.RenderPass(scene, camera));
  bloom = new T.UnrealBloomPass(new T.Vector2(512, 512), 0.85, 0.5, 0.92);
  composer.addPass(bloom);
  composer.addPass(new T.OutputPass());
}
if (!host.noEnv) {
  var pm = new T.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new T.RoomEnvironment(), 0.04).texture;
  pm.dispose();
}
var hemi = new T.HemisphereLight(0xffffff, 0x404040, 0.7);
scene.add(hemi);
var sun = new T.DirectionalLight(0xffffff, 1.5);
sun.position.set(-30, 50, 34); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
(function () { var c = sun.shadow.camera; c.left = -90; c.right = 90; c.top = 50; c.bottom = -50; c.near = 1; c.far = 190; })();
sun.shadow.bias = -0.0005; sun.shadow.radius = 5;
scene.add(sun); scene.add(sun.target);
scene.fog = new T.Fog(col(pal.ground), 90, 260);

// ---------- shared shader pieces ----------
var FOG_U = { uFogColor: { value: col(pal.ground) }, uFogNear: { value: 90 }, uFogFar: { value: 260 } };
var VERT = [
  'varying vec3 vP; varying vec3 vN; varying vec3 vW; varying float vDepth;',
  'void main() {',
  '  vP = position; vN = normalize(mat3(modelMatrix) * normal);',
  '  vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;',
  '  vec4 mv = viewMatrix * w; vDepth = -mv.z; gl_Position = projectionMatrix * mv;',
  '}'].join('\n');
// A tensor drawn as cells on the faces of its box: time along x, channels on a rows x cols grid in y-z.
var TENSOR_FRAG = [
  'uniform vec3 uDims; uniform vec3 uLow; uniform vec3 uHigh; uniform vec3 uEdge; uniform vec3 uGlowC;',
  'uniform float uTime; uniform float uPulse; uniform float uPulseW; uniform float uPulseOn; uniform float uSeed;',
  'uniform float uOpacity; uniform float uHover; uniform float uGlow; uniform float uFlat;',
  'uniform vec3 uFogColor; uniform float uFogNear; uniform float uFogFar;',
  'uniform float uBand; uniform float uClip; uniform float uDrop;',
  'varying vec3 vP; varying vec3 vN; varying vec3 vW; varying float vDepth;',
  'float hash(vec3 p) { p = fract(p * 0.3183099 + vec3(0.11, 0.23, 0.37)); p *= 17.0;',
  '  return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }',
  'void main() {',
  '  vec3 p = vP + 0.5; vec3 n = abs(vN); vec2 uv; vec2 dims; float face;',
  '  if (n.x > 0.5) { uv = p.zy; dims = uDims.zy; face = 1.0; }',
  '  else if (n.y > 0.5) { uv = p.xz; dims = uDims.xz; face = 2.0; }',
  '  else { uv = p.xy; dims = uDims.xy; face = 3.0; }',
  '  vec2 c = uv * max(dims, vec2(1.0)); vec2 f = fract(c); vec2 id = floor(c);',
  '  float e = 0.13; vec2 inn = step(vec2(e), f) * step(f, vec2(1.0 - e)); float inside = inn.x * inn.y;',
  '  float a = hash(vec3(id, uSeed + face * 3.1));',
  '  float b = 0.5 + 0.5 * sin(id.x * 0.55 + hash(vec3(id.y, uSeed, face)) * 6.283);',
  '  float act = mix(a, b, 0.55) * (0.82 + 0.18 * sin(uTime * 0.9 + a * 11.0));',
  '  vec3 cc = mix(uLow, uHigh, act);',
  '  if (uBand > 0.5) { float bnd = mod(floor(id.y / max(1.0, dims.y / uBand)), 2.0); cc = mix(cc, cc * 0.62 + uGlowC * 0.08, bnd); }',
  '  if (uClip > 0.0) { float ng = step(hash(vec3(id, uSeed + 9.0)), 0.45); cc = mix(cc, uEdge, ng * uClip); }',
  '  if (uDrop > 0.0) { float dr = step(hash(vec3(id, floor(uTime * 1.7) + uSeed)), uDrop); cc = mix(cc, uEdge, dr); }',
  '  float lit = 0.58 + 0.42 * max(dot(normalize(vN), normalize(vec3(-0.35, 0.85, 0.45))), 0.0);',
  '  cc *= mix(lit, 1.0, uFlat);',
  '  vec3 colr = mix(uEdge, cc, inside);',
  '  float dp = (vW.x - uPulse) / uPulseW; float pulse = uPulseOn * exp(-dp * dp);',
  '  colr += uGlowC * (pulse * (0.6 + 1.6 * act) + uHover * 0.35 * act) * inside * uGlow;',
  '  float fogF = smoothstep(uFogNear, uFogFar, vDepth);',
  '  gl_FragColor = vec4(mix(colr, uFogColor, fogF), uOpacity);',
  '  #include <colorspace_fragment>',
  '}'].join('\n');
var GRID_FRAG = [
  'uniform vec3 uColor; uniform float uOpacity; uniform vec3 uCenter; uniform float uRadius;',
  'varying vec3 vP; varying vec3 vN; varying vec3 vW; varying float vDepth;',
  'void main() {',
  '  vec2 c = vW.xz; vec2 g = abs(fract(c - 0.5) - 0.5) / fwidth(c); float l1 = 1.0 - min(min(g.x, g.y), 1.0);',
  '  vec2 c5 = c / 5.0; vec2 g5 = abs(fract(c5 - 0.5) - 0.5) / fwidth(c5); float l5 = 1.0 - min(min(g5.x, g5.y), 1.0);',
  '  vec2 d = (c - uCenter.xz) / vec2(uRadius, uRadius * 0.55);',
  '  float fade = 1.0 - smoothstep(0.35, 1.0, length(d));',
  '  gl_FragColor = vec4(uColor, (l1 * 0.25 + l5 * 0.6) * fade * uOpacity);',
  '  #include <colorspace_fragment>',
  '}'].join('\n');

function tensorColors() {
  if (pal.dark) return { low: mixc(pal.ground, pal.accent, 0.10), high: hdr(col(pal.accent), 1.08),
                         edge: mixc(pal.ground, pal.line, 0.5), glow: hdr(col(pal.accent), 1.9), glowK: 1.0 };
  return { low: mixc(pal.surface, pal.line, 0.35), high: mixc(pal.accent, pal.surface, 0.12),
           edge: col(pal.surface), glow: mixc(pal.accent, pal.flag, 0.25), glowK: 0.45 };
}
var tensorMats = [];
function tensorMaterial(seed) {
  var tc = tensorColors();
  var m = new T.ShaderMaterial({
    vertexShader: VERT, fragmentShader: TENSOR_FRAG, transparent: true,
    uniforms: Object.assign({
      uDims: { value: new T.Vector3(1, 1, 1) }, uLow: { value: tc.low }, uHigh: { value: tc.high },
      uEdge: { value: tc.edge }, uGlowC: { value: tc.glow }, uTime: { value: 0 }, uPulse: { value: -999 },
      uPulseW: { value: 1.2 }, uPulseOn: { value: 0 }, uSeed: { value: seed || 0 }, uOpacity: { value: 1 },
      uHover: { value: 0 }, uGlow: { value: tc.glowK }, uFlat: { value: 0 }, uBand: { value: 0 }, uClip: { value: 0 },
      uDrop: { value: 0 }
    }, FOG_U)
  });
  tensorMats.push(m);
  return m;
}
function retintTensors() {
  var tc = tensorColors();
  tensorMats.forEach(function (m) { var u = m.uniforms; u.uLow.value = tc.low; u.uHigh.value = tc.high;
    u.uEdge.value = tc.edge; u.uGlowC.value = tc.glow; u.uGlow.value = tc.glowK; });
}

// ---------- floor: soft shadows on sand, a fading grid on black ----------
var floor = new T.Mesh(new T.PlaneGeometry(900, 900), new T.ShadowMaterial({ opacity: 0.1 }));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
var gridMat = new T.ShaderMaterial({ vertexShader: VERT, fragmentShader: GRID_FRAG, transparent: true, depthWrite: false,
  uniforms: { uColor: { value: col(pal.line) }, uOpacity: { value: 0.9 }, uCenter: { value: new T.Vector3() },
              uRadius: { value: 80 } } });
var grid = new T.Mesh(new T.PlaneGeometry(900, 900), gridMat);
grid.rotation.x = -Math.PI / 2; grid.position.y = 0.002; grid.renderOrder = -1; scene.add(grid);

// ---------- labels: text drawn on a canvas, shown as sprites ----------
var labels = [];
function newCanvas() { return host.makeCanvas ? host.makeCanvas() : document.createElement('canvas'); }
function segs(text) {                // "h_{psi}(x)" -> [{t: "h"}, {t: "psi", sub: true}, {t: "(x)"}]
  var out = [], re = /_\{([^}]*)\}/g, last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push({ t: text.slice(last, m.index) });
    out.push({ t: m[1], sub: true }); last = re.lastIndex;
  }
  if (last < text.length) out.push({ t: text.slice(last) });
  return out;
}
function drawLabel(sp) {
  var L = sp.userData.label, o = L.opts, cv = sp.userData.cv, ctx = cv.getContext('2d');
  var px = 64, fam = o.mono ? "'JetBrains Mono', ui-monospace, monospace" : "Lato, system-ui, sans-serif";
  var text = o.caps ? L.text.toUpperCase() : L.text, sg = segs(text), spacing = o.caps ? 0.16 * px : 0;
  function font(sub) { return (o.weight || 400) + ' ' + Math.round(sub ? px * 0.68 : px) + 'px ' + fam; }
  var w = 28;
  sg.forEach(function (g) { ctx.font = font(g.sub); g.w = ctx.measureText(g.t).width + spacing * g.t.length; w += g.w; });
  w = Math.ceil(w); var h = 104;
  cv.width = w; cv.height = h;
  ctx.textBaseline = 'middle';
  ctx.fillStyle = o.color ? (pal[o.color] || o.color) : pal.ink;
  var x = 14;
  sg.forEach(function (g) {
    ctx.font = font(g.sub);
    var y = g.sub ? h / 2 + px * 0.26 : h / 2;
    if (spacing) { for (var i = 0; i < g.t.length; i++) { ctx.fillText(g.t[i], x, y); x += ctx.measureText(g.t[i]).width + spacing; } }
    else { ctx.fillText(g.t, x, y); x += g.w; }
  });
  var s = (o.size || 0.42) / px;
  sp.scale.set(w * s, h * s, 1);
  if (sp.material.map) sp.material.map.needsUpdate = true;
}
function label(text, opts) {
  opts = opts || {};
  var cv = newCanvas();
  var tex = new T.CanvasTexture(cv); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4;
  tex.minFilter = T.LinearMipmapLinearFilter;
  var mat = new T.SpriteMaterial({ map: tex, transparent: true, depthTest: !!opts.depthTest, depthWrite: false,
                                   fog: false, opacity: opts.opacity == null ? 1 : opts.opacity });
  var sp = new T.Sprite(mat);
  sp.center.set(opts.align === 'left' ? 0 : (opts.align === 'right' ? 1 : 0.5), 0.5);
  sp.renderOrder = 20;
  sp.userData.label = { text: text, opts: opts }; sp.userData.cv = cv; sp.userData.baseOpacity = mat.opacity;
  drawLabel(sp);
  labels.push(sp);
  return sp;
}
function redrawLabels() { labels.forEach(function (sp) { if (sp.parent) drawLabel(sp); }); }

// ---------- tweens ----------
var tweens = [], motion = host.motion !== false, motionT = 0;   // motion off (D-232 V1): every tween ends at once
function tween(dur, fn, done, delay) {
  var tw = { t0: now + (motion ? (delay || 0) : 0), dur: motion ? Math.max(1e-3, dur) : 1e-3, fn: fn, done: done, dead: false };
  tweens.push(tw); return tw;
}
function stepTweens() {
  for (var i = 0; i < tweens.length; i++) {
    var tw = tweens[i]; if (tw.dead || now < tw.t0) continue;
    var u = clamp((now - tw.t0) / tw.dur, 0, 1);
    tw.fn(u);
    if (u >= 1) { tw.dead = true; if (tw.done) tw.done(); }
  }
  tweens = tweens.filter(function (x) { return !x.dead; });
}

// ---------- disposal ----------
function disposeObj(o) {
  o.traverse(function (c) {
    if (c.geometry && !c.geometry.userData.shared) c.geometry.dispose();
    var ms = Array.isArray(c.material) ? c.material : (c.material ? [c.material] : []);
    ms.forEach(function (m) {
      if (m.map && !m.map.userData.shared) m.map.dispose();
      var k = tensorMats.indexOf(m); if (k >= 0) tensorMats.splice(k, 1);
      if (!m.userData.shared) m.dispose();
    });
    if (c.isSprite) { var j = labels.indexOf(c); if (j >= 0) labels.splice(j, 1); }
  });
  if (o.parent) o.parent.remove(o);
}
function setOpacity(o, a) {          // multiplies every material's base opacity
  o.traverse(function (c) {
    var ms = Array.isArray(c.material) ? c.material : (c.material ? [c.material] : []);
    ms.forEach(function (m) {
      if (m.userData.baseOpacity == null) m.userData.baseOpacity = (m.uniforms && m.uniforms.uOpacity) ?
        m.uniforms.uOpacity.value : (m.opacity == null ? 1 : m.opacity);
      var v = m.userData.baseOpacity * a;
      if (m.uniforms && m.uniforms.uOpacity) m.uniforms.uOpacity.value = v; else m.opacity = v;
      m.transparent = true; m.depthWrite = v > 0.97 && !m.userData.noDepth;
    });
    if (c.isSprite) c.material.opacity = (c.userData.baseOpacity == null ? 1 : c.userData.baseOpacity) * a;
  });
  o.userData.alpha = a;
}
function fade(o, from, to, dur, done, delay) {   // a new fade of an object replaces the one still running (a scene switch
  // right after a change of the model must not be undone by the change's own, delayed, fade)
  if (o.userData.fadeTw && !o.userData.fadeTw.keep) o.userData.fadeTw.dead = true;
  setOpacity(o, from); o.visible = true;
  var tw = tween(dur, function (u) { setOpacity(o, from + (to - from) * ease(u)); },
    function () { if (to <= 0.001) o.visible = false; if (done) done(); }, delay);
  if (done) tw.keep = true;          // a retirement's fade ends in the disposal: never cancelled
  o.userData.fadeTw = tw; o.userData.fadeTo = to; return tw;
}
function alphaGoal(o) {              // where an object's opacity is going: the running fade's end, else where it is
  var f = o.userData.fadeTw; if (f && !f.dead) return o.userData.fadeTo;
  return o.userData.alpha == null ? 1 : o.userData.alpha;
}

// shared geometries
var GEO = { box: new T.BoxGeometry(1, 1, 1), cube: new T.BoxGeometry(1, 1, 1), sph: new T.SphereGeometry(1, 24, 16),
            plane: new T.PlaneGeometry(1, 1) };
GEO.edges = new T.EdgesGeometry(GEO.box);
for (var gk in GEO) GEO[gk].userData.shared = true;
function basic(color, opacity, extra) {
  return new T.MeshBasicMaterial(Object.assign({ color: color, transparent: true,
    opacity: opacity == null ? 1 : opacity, fog: true }, extra || {}));
}
function lineMat(color, opacity) {
  return new T.LineBasicMaterial({ color: color, transparent: true, opacity: opacity == null ? 1 : opacity, fog: true });
}
function pickBox(sx, sy, sz, path) {     // an invisible box that catches the pointer
  var m = new T.Mesh(GEO.box, new T.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false,
    colorWrite: false }));
  m.scale.set(sx, sy, sz); m.userData.path = path; m.userData.pick = true; m.userData.noFade = true;
  m.material.userData.noDepth = true; m.material.userData.baseOpacity = 0;
  return m;
}
var discTex = (function () {
  var cv = newCanvas(); cv.width = cv.height = 64; var c = cv.getContext('2d');
  var g = c.createRadialGradient ? c.createRadialGradient(32, 32, 0, 32, 32, 32) : null;
  if (g) { g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.45, 'rgba(255,255,255,0.85)');
           g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); }
  var t = new T.CanvasTexture(cv); t.colorSpace = T.SRGBColorSpace; t.userData.shared = true; return t;
})();
function pointsMat(size, color, opacity) {
  var m = new T.PointsMaterial({ size: size, sizeAttenuation: true, map: discTex, transparent: true, depthWrite: false,
    vertexColors: true, color: color || 0xffffff, opacity: opacity == null ? 1 : opacity, fog: true });
  m.userData.noDepth = true; return m;
}
