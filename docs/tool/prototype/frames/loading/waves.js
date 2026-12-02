// waves.js -- the loading screen's background (contract V17, D-242): sheets of small round dots on a parametric
// surface, displaced by a few long travelling waves, seen in perspective, coloured by a gradient through the
// palette's three ramps in OKLCH.  Pure functions on a Canvas 2-D context; gen_loading.py inlines this file
// at /*WAVES*/ and the node check (loading_check.js) requires it.
//
// The picture at time t is a function of t alone (the same seed, the same phases): the three versions A, B, C
// call the same wavesState() and differ only in the colour table (B) and in a CSS blur of the canvas (C).
//
// Geometry (normalised units; the screen's half-diagonal is SCALE of them):
//   the sheet: X = (u - 1/2) LX, Z0 = (v - 1/2) LZ on an NU x NV grid (u, v in [0, 1]);
//   the ribbon's bend: Z = Z0 + B sin(kb X + 2 pi nb t / TW + pb);
//   the height: Y = sum_k A_k (1 + e_k sin(2 pi m_k t / TW + q_k)) sin(kx_k X + kz_k Z - 2 pi n_k t / TW + p_k);
//   the camera, elevation E: up = Y cos E + Z sin E, depth = Z cos E - Y sin E, perspective f = F / (F + depth);
//   the picture is then rolled by ROLL and swayed by a few px (SWAY), centred on the screen.
// Every time dependence has an integer number of cycles in TW, so the motion repeats exactly after TW s and the
// wrap of the clock at TW is continuous.
var WAVES = {
  // THE THREE VERSIONS (V17.1): A the reference's brightness, sharp; B paler (chroma times B_CHROMA, OKLab lightness
  // plus B_LIGHT), sharp; C the colours of A under a blur of C_BLUR css px at a 900 px short side (scaled with it)
  V: { B_CHROMA: 0.72, B_LIGHT: 0.05, C_BLUR: 1.3,
       L_DARK: 0.72, L_LIGHT: 0.50,       // the gradient's lightness on the dark and on the light ground (the ramp steps nearest)
       GROUND_L: 0.13, GROUND_C: 0.02,    // the dark ground of a light palette (screenColours)
       LOGO_ACC_DARK: 0.80, LOGO_ACC_LIGHT: 0.50 },
  TW: 2520,                  // the animation's period [s] (42 min): every motion below repeats exactly after it
  NU: 170, NV: 36,           // the sheet's grid: 6120 dots, about 10 px apart on a 1440 x 900 screen
  LX: 2.1, LZ: 1.0,          // the sheet's extent [normalised units]
  SEED: 20261202,            // the dots' keys (thinning in the quiet centre) and nothing else
  E: 0.45,                   // camera elevation [rad]: low, so that the large waves fold the sheet over itself
  F: 4.0,                    // focal distance [normalised units]
  ROLL: 0.50,                // roll of the picture [rad]: the ribbon runs from upper left to lower right
  SCALE: 1.0,                // normalised unit -> fraction of the screen's half-diagonal
  BEND: { B: 0.12, kb: 2.2, nb: 8, pb: 0.7 },           // the ribbon's slow S-bend; period 2520 / 8 = 315 s
  // the waves: kx, kz [rad / unit], A [unit], n cycles per TW (period TW / n s), phase p; breathing: depth e, m cycles
  // per TW, phase q.  Two large slow waves make the folds (periods 420 s and 280 s: their slopes exceed tan E, so the
  // sheet turns edge-on and over), three small ones ripple it (30 s, 40 s, 24 s).
  K: [
    { kx: 1.6, kz: 5.0, A: 0.120, n: 6, p: 0.0, e: 0.15, m: 4, q: 0.0 },        // 420 s, breathes over 630 s
    { kx: -2.4, kz: 3.0, A: 0.060, n: 9, p: 2.1, e: 0.20, m: 5, q: 1.3 },       // 280 s, 504 s
    { kx: 4.0, kz: -2.0, A: 0.018, n: 84, p: 4.0, e: 0.25, m: 45, q: 2.6 },     // 30 s, 56 s
    { kx: 1.2, kz: 7.0, A: 0.012, n: 63, p: 1.0, e: 0.25, m: 40, q: 4.1 },      // 40 s, 63 s
    { kx: -5.0, kz: 1.5, A: 0.012, n: 105, p: 3.0, e: 0.25, m: 35, q: 0.4 }     // 24 s, 72 s
  ],
  SWAY: { ax: 6, ay: 4, n: 28 },                         // the whole picture's sway [css px at 900 px], 90 s
  R0: 1.35,                  // a dot's radius at depth 0 [css px at a 900 px short side]
  A0: 1.00,                  // a dot's opacity at depth 0, before the fades
  DEPTH_DIM: 0.15,           // the farthest dots keep 1 - DEPTH_DIM of their opacity
  EDGE: 0.12,                 // the soft border of the sheet (fraction of u and v over which dots fade in)
  // the quiet centre, around the logo: radii in units of the logo's side S; inside RIN dim to DIM and thinned
  // to KEEP of the dots, outside ROUT untouched, a smooth step between
  QUIET: { RIN: 0.38, ROUT: 0.72, DIM: 0.22, KEEP: 0.25, SOFT: 0.12 },
  S_IN: 0.12,                // the gradient spans the sheet's diagonal inside this margin (the border fades anyway)
  NB: 40,                    // colour steps of the gradient (a dot's colour is fixed: its step along the sheet)
  NA: 16,                    // opacity levels in the batched drawing
  T_STILL: 1234.0,           // the still frame (Motion off, prefers-reduced-motion) [s]
  FPS: 30                    // at most this many redraws per second
};

// ------------------------------------------------------------------ colour: OKLab / OKLCH (Ottosson 2020), as make_palettes.py
function _lin(c) { c = c / 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }
function _gam(x) { x = Math.min(1, Math.max(0, x)); return x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055; }
function hexRgb(h) { h = String(h).replace('#', ''); return [0, 2, 4].map(function (i) { return parseInt(h.slice(i, i + 2), 16); }); }
function rgbHex(c) { return '#' + c.map(function (v) { var s = Math.round(v).toString(16).toUpperCase(); return s.length < 2 ? '0' + s : s; }).join(''); }
function rgbOklab(rgb) {
  var r = _lin(rgb[0]), g = _lin(rgb[1]), b = _lin(rgb[2]);
  var l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  var m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  var s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
}
function oklabLin(L, a, b) {
  var l = Math.pow(L + 0.3963377774 * a + 0.2158037573 * b, 3), m = Math.pow(L - 0.1055613458 * a - 0.0638541728 * b, 3),
    s = Math.pow(L - 0.0894841775 * a - 1.2914855480 * b, 3);
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
}
function hexLch(h) { var o = rgbOklab(hexRgb(h)); return [o[0], Math.hypot(o[1], o[2]), ((Math.atan2(o[2], o[1]) * 180 / Math.PI) + 360) % 360]; }
// OKLCH -> sRGB [0..255]; a colour outside sRGB keeps its L and hue and has its chroma reduced to the gamut's
// boundary (bisection), as make_palettes.py clips its ramps by reducing chroma
function lchRgb(L, C, h) {
  var hr = h * Math.PI / 180, inside = function (c) { return c.every(function (v) { return v >= -1e-7 && v <= 1 + 1e-7; }); };
  var lab = function (c) { return oklabLin(L, c * Math.cos(hr), c * Math.sin(hr)); }, x = lab(C);
  if (!inside(x)) { var lo = 0, hi = C; for (var k = 0; k < 40; k++) { var mid = (lo + hi) / 2; if (inside(lab(mid))) lo = mid; else hi = mid; } x = lab(lo); }
  return x.map(function (v) { return _gam(v) * 255; });
}
function hueArc(h0, h1) { var d = ((h1 - h0) % 360 + 540) % 360 - 180; return d; }     // signed, the shorter way, in (-180, 180]

// the order of the three ramps along the gradient (s = 0 first), per palette: of the orders whose two hue arcs are the
// shortest in total (the check verifies it), the one with the warm end first and, where two tie (teal), the violet
// ramp in the middle, as in the user's picture (pink, violet, teal)
var RAMP_ORDER = { forest: ['seq2', 'seq3', 'seq1'], teal: ['seq2', 'seq3', 'seq1'], rose: ['seq1', 'seq2', 'seq3'], olive: ['seq2', 'seq1', 'seq3'] };
// the three anchors of a palette's gradient: one step of each sequential ramp (whose hues are the accent's, accent2's
// and accent3's), the step whose OKLab lightness is nearest LT.  Returns [{ramp, step, hex, L, C, h}] x 3.
function gradientAnchors(pal, LT, name) {
  return RAMP_ORDER[name].map(function (r) {
    var best = 0, bd = 9;
    pal[r].forEach(function (hx, i) { var d = Math.abs(hexLch(hx)[0] - LT); if (d < bd - 1e-9) { bd = d; best = i; } });
    var hx = pal[r][best], l = hexLch(hx);
    return { ramp: r, step: best, hex: hx, L: l[0], C: l[1], h: l[2] };
  });
}
// the gradient at s in [0, 1]: OKLCH, L and C linear and the hue along the shorter arc between consecutive anchors
// (s = 0, 1/2, 1 at the anchors); version 'B' takes the chroma times B_CHROMA and the lightness plus B_LIGHT
function gradientLch(an, s, version) {
  var V = WAVES.V;
  s = Math.min(1, Math.max(0, s));
  var j = s < 0.5 ? 0 : 1, w = s < 0.5 ? s * 2 : (s - 0.5) * 2, p = an[j], q = an[j + 1];
  var L = p.L + (q.L - p.L) * w, C = p.C + (q.C - p.C) * w, h = (p.h + hueArc(p.h, q.h) * w + 360) % 360;
  if (version === 'B') { C *= V.B_CHROMA; L += V.B_LIGHT; }
  return [L, C, h];
}
// the colour table of a palette, ground and version: NB colours '#RRGGBB' at s = j / (NB - 1)
function colourTable(pal, ground, version, name) {
  var V = WAVES.V;
  var an = gradientAnchors(pal, ground === 'light' ? V.L_LIGHT : V.L_DARK, name), out = [];
  for (var j = 0; j < WAVES.NB; j++) { var c = gradientLch(an, j / (WAVES.NB - 1), version); out.push(rgbHex(lchRgb(c[0], c[1], c[2]))); }
  return { anchors: an, colours: out };
}

// the screen's colours for a palette and a ground (V17.2): the ground and the logo's ink and accent.
// dark ground: a dark palette's own ground (black); for a light palette, the darkest step of its accent's ramp (seq1)
//   taken to near black (OKLab L = GROUND_L, chroma at most GROUND_C, its hue kept); the logo in the palette's light
//   tone (a light palette's ground, a dark palette's ink) with, as accent, a dark palette's accent or a light
//   palette's seq1 step nearest L = LOGO_ACC_DARK;
// light ground: a light palette's own ground; a dark palette has none, so its ink (its lightest tone) stands for it;
//   the logo in a light palette's ink and accent, or a dark palette's surface with its seq1 step nearest LOGO_ACC_LIGHT.
function _nearestStep(ramp, LT) { var best = ramp[0], bd = 9; ramp.forEach(function (hx) { var d = Math.abs(hexLch(hx)[0] - LT); if (d < bd - 1e-9) { bd = d; best = hx; } }); return best; }
function screenColours(pal, ground) {
  var V = WAVES.V;
  if (ground === 'light') return { ground: pal.dark ? pal.ink : pal.ground, ink: pal.dark ? pal.surface : pal.ink,
    accent: pal.dark ? _nearestStep(pal.seq1, V.LOGO_ACC_LIGHT) : pal.accent };
  var g = pal.ground;
  if (!pal.dark) { var dk = pal.seq1.reduce(function (a, b) { return hexLch(b)[0] < hexLch(a)[0] ? b : a; }), l = hexLch(dk);
    g = rgbHex(lchRgb(V.GROUND_L, Math.min(V.GROUND_C, l[1]), l[2])); }
  return { ground: g, ink: pal.dark ? pal.ink : pal.ground, accent: pal.dark ? pal.accent : _nearestStep(pal.seq1, V.LOGO_ACC_DARK) };
}

// ------------------------------------------------------------------ the dots
function _lcg(seed) { var s = seed >>> 0; return function () { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
function _ss(a, b, x) { var u = Math.min(1, Math.max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u); }
// the fixed attributes of the dots: grid coordinates, colour step, key (for the thinning)
function wavesInit() {
  var W = WAVES, N = W.NU * W.NV, rnd = _lcg(W.SEED);
  var u = new Float64Array(N), v = new Float64Array(N), key = new Float64Array(N), cs = new Uint16Array(N), edge = new Float64Array(N);
  for (var j = 0; j < W.NV; j++) for (var i = 0; i < W.NU; i++) {
    var n = j * W.NU + i, uu = i / (W.NU - 1), vv = j / (W.NV - 1);
    u[n] = uu; v[n] = vv; key[n] = rnd();
    // the colour runs along the sheet's diagonal: from the near left corner (s = 0) to the far right one (s = 1)
    var s = Math.min(1, Math.max(0, (0.62 * vv + 0.38 * uu - W.S_IN) / (1 - 2 * W.S_IN))); cs[n] = Math.round(s * (W.NB - 1));
    edge[n] = _ss(0, W.EDGE, uu) * _ss(0, W.EDGE, 1 - uu) * _ss(0, W.EDGE, vv) * _ss(0, W.EDGE, 1 - vv);
  }
  return { N: N, u: u, v: v, key: key, cs: cs, edge: edge };
}
// positions, radii and opacities at time t on a w x h css-px screen; logo = {cx, cy, S} (the quiet centre) or null.
// out (optional) is reused.  Version-independent.
function wavesState(D, t, w, h, logo, out) {
  var W = WAVES, N = D.N, TAU = 2 * Math.PI, ph = TAU * (((t % W.TW) + W.TW) % W.TW) / W.TW;
  out = out || { x: new Float64Array(N), y: new Float64Array(N), r: new Float64Array(N), a: new Float64Array(N), N: N };
  var amp = W.K.map(function (k) { return k.A * (1 + k.e * Math.sin(k.m * ph + k.q)); }), om = W.K.map(function (k) { return k.n * ph - k.p; });
  var bend = W.BEND, bph = bend.nb * ph + bend.pb, cE = Math.cos(W.E), sE = Math.sin(W.E), cR = Math.cos(W.ROLL), sR = Math.sin(W.ROLL);
  var unit = W.SCALE * 0.5 * Math.hypot(w, h), sz = Math.min(w, h) / 900;
  var ox = w / 2 + W.SWAY.ax * sz * Math.sin(W.SWAY.n * ph), oy = h / 2 + W.SWAY.ay * sz * Math.sin(W.SWAY.n * ph + 1.9);
  var zmin = -0.5 * W.LZ * cE - 0.4, zmax = 0.5 * W.LZ * cE + 0.4, Q = W.QUIET;
  for (var n = 0; n < N; n++) {
    var X = (D.u[n] - 0.5) * W.LX, Z = (D.v[n] - 0.5) * W.LZ;
    Z += bend.B * Math.sin(bend.kb * X + bph);
    var Y = 0;
    for (var k = 0; k < W.K.length; k++) Y += amp[k] * Math.sin(W.K[k].kx * X + W.K[k].kz * Z - om[k]);
    var up = Y * cE + Z * sE, dep = Z * cE - Y * sE, f = W.F / (W.F + dep);
    var px = X * f, py = -up * f;
    var sx = ox + unit * (px * cR - py * sR), sy = oy + unit * (px * sR + py * cR);
    out.x[n] = sx; out.y[n] = sy;
    out.r[n] = W.R0 * sz * f;
    var a = W.A0 * D.edge[n] * (1 - W.DEPTH_DIM * _ss(zmin, zmax, dep));
    if (logo) {
      var dx = (sx - logo.cx) / logo.S, dy = (sy - logo.cy) / logo.S, q = _ss(Q.RIN, Q.ROUT, Math.sqrt(dx * dx + dy * dy));
      var keep = Q.KEEP + (1 - Q.KEEP) * q;                               // the share of dots kept here
      a *= (Q.DIM + (1 - Q.DIM) * q) * _ss(D.key[n] - Q.SOFT, D.key[n], keep);   // a dot fades out as keep passes below its key
    }
    out.a[n] = a;
  }
  return out;
}
// draws the state on ctx (css px; the caller has set the dpr transform): opacity quantised to NA levels, one path per
// (colour, opacity) bucket; colours = the colour table.  Returns the number of fills.
function wavesDraw(ctx, D, st, colours, w, h) {
  var W = WAVES, NA = W.NA, NB = W.NB, buckets = new Array(NB * NA), fills = 0;
  for (var n = 0; n < D.N; n++) {
    var a = st.a[n]; if (!(a > 0.5 / NA)) continue;
    var x = st.x[n], y = st.y[n], r = st.r[n]; if (x < -r || y < -r || x > w + r || y > h + r) continue;
    var lv = Math.min(NA, Math.round(a * NA)), b = D.cs[n] * NA + (lv - 1);
    (buckets[b] || (buckets[b] = [])).push(n);
  }
  for (var b = 0; b < buckets.length; b++) {
    var L = buckets[b]; if (!L) continue;
    ctx.globalAlpha = ((b % NA) + 1) / NA; ctx.fillStyle = colours[Math.floor(b / NA)];
    ctx.beginPath();
    for (var i = 0; i < L.length; i++) { var m = L[i]; ctx.moveTo(st.x[m] + st.r[m], st.y[m]); ctx.arc(st.x[m], st.y[m], st.r[m], 0, 6.283185307179586); }
    ctx.fill(); fills++;
  }
  ctx.globalAlpha = 1;
  return fills;
}
if (typeof module !== 'undefined') module.exports = { RAMP_ORDER: RAMP_ORDER, WAVES: WAVES, screenColours: screenColours, wavesInit: wavesInit, wavesState: wavesState, wavesDraw: wavesDraw, colourTable: colourTable, gradientAnchors: gradientAnchors, gradientLch: gradientLch, hexLch: hexLch, lchRgb: lchRgb, rgbHex: rgbHex, hexRgb: hexRgb, hueArc: hueArc, rgbOklab: rgbOklab };
