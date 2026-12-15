// waves.js -- the dotted waves (contract V18, D-249): sheets of small round dots on a parametric surface, displaced
// by a few long travelling waves, seen in perspective, coloured by a gradient through the palette's three ramps in
// OKLCH, moving slowly.  ONE canvas behind the whole page, from the first frame of the loading screen to the front
// page in use: sharp behind the logo (stage 1), the logo's points absorbed into the wave (stage 2, `absorb`), then
// racked to a blur under the page (stage 3, `setFocus`).  A plain script that defines ONE global, `Waves`; another
// frame's generator inlines it (gen_loading.py: waves_script() returns it with the palettes attached).
//
//   var h = Waves.mount(canvas, { palette: 'forest', ground: 'page', version: 'A', motion: true,
//                                 quiet: [Waves.logoQuiet(cx, cy, side)], clock: () => seconds });
//   h.absorb(points, { start: t0 }).then(...);   // points [{x, y, r, color, alpha, vx, vy}], css px of the canvas
//   Waves.mount(canvas, { hidden: true, ... }); h.absorb(points, { start: t0, assemble: 'concealed' });   // D-281: no
//       waves before t0; EVERY dot of the wave travels from a logo point ('concealed': hidden under it, leaving it;
//       'source': emitted from it while it flies); assemble: true keeps D-280's reveal in place (ASSEMBLE)
//   h.setFocus(Waves.FOCUS_FOR(h), 1000, t1);    // or h.setFocus(blurPx, veil, ms, start)
//   h.setPalette('rose'); h.setVersion('B'); h.setMotion(false); h.resize(); h.pause(true); h.setTime(t); h.destroy();
//   Waves.behind(spec, rect, t, ink) / h.contrast(rect, t, ink) -> luminance and contrast behind a rectangle
//
// Two clocks: the SEQUENCE clock ts (opts.clock(), default the wall clock in s; setTime(t) pins it) drives the
// absorption and the rack of focus; the WAVES' time is ts itself, or T_STILL when motion is off (then the
// absorption is a cross-fade in place and the rack of focus a cross-fade of two blurs).  Every picture is a function
// of ts and of the canvas's size alone.
//
// Geometry (normalised units; the canvas's half-diagonal is SCALE of them):
//   the sheet: X = (u - 1/2) LX, Z0 = (v - 1/2) LZ on an NU x NV grid (u, v in [0, 1]); rows are lines of constant v;
//   the bend: Z = Z0 + B sin(kb X + 2 pi nb t / TW + pb);
//   the height: Y = sum_k A_k (1 + e_k sin(2 pi m_k t / TW + q_k)) sin(kx_k X + kz_k Z - 2 pi n_k t / TW + p_k);
//   the camera, elevation E: up = Y cos E + Z sin E, depth = Z cos E - Y sin E, perspective f = F / (F + depth);
//   the picture is rolled by ROLL (less on a wide, short canvas: ROLL min(1, ROLL_ASPECT h / w)) and swayed by a
//   few px (SWAY), centred on the canvas.
// Every time dependence has an integer number of cycles in TW, so the motion repeats exactly after TW s and the
// wrap of the clock at TW is continuous.
var Waves = (function () {
  'use strict';
  var WAVES = {
    // THE VERSIONS: A sharp, the palette's bright steps; B paler (chroma x B_CHROMA, OKLab lightness + B_LIGHT), sharp;
    // C (the deliverable) the colours of A under a blur of C_BLUR css px at a 1440 px wide canvas (scaled with width)
    V: { B_CHROMA: 0.72, B_LIGHT: 0.05, C_BLUR: 1.3,
         L_DARK: 0.80, L_LIGHT: 0.50, C_MAX: 0.14,   // the gradient: lightness on a dark / light ground; chroma at the
                                                    // sRGB boundary for that lightness and hue, at most C_MAX
         GROUND_L: 0.13, GROUND_C: 0.02 },          // ground 'dark' for a light palette
    TW: 2520,                  // the animation's period [s] (42 min): every motion below repeats exactly after it
    NU: 320, NV: 140,          // the sheet's grid on a screen-like canvas: 44 800 dots in rows (constant v)
    // on a wide, short canvas (w / h >= ASPECT: the band behind the flow) the sheet is framed closer (SCALE) and
    // sampled on a coarser grid of the same spacing on the screen, so that few dots are computed off the canvas
    BAND: { ASPECT: 2.5, NU: 224, NV: 100, SCALE: 0.75 },
    LX: 2.8, LZ: 2.2,          // the sheet's extent [normalised units]
    SEED: 20261202,            // the dots' keys (thinning in the quiet zones) and nothing else
    E: 0.40,                   // camera elevation [rad]: low, so that rows bunch into bands and the large waves fold the
                               // sheet over itself (their slopes exceed tan E)
    F: 3.6,                    // focal distance [normalised units]
    ROLL: 0.55, ROLL_ASPECT: 1.6,   // roll [rad] (upper left to lower right), reduced on wide canvases
    SCALE: 1.0,                // normalised unit -> fraction of the canvas's half-diagonal
    BEND: { B: 0.15, kb: 2.0, nb: 8, pb: 0.7 },           // the sheet's slow S-bend; period 2520 / 8 = 315 s
    // the waves: kx, kz [rad / unit], A [unit], n cycles per TW (period TW / n s), phase p; breathing: depth e, m
    // cycles per TW, phase q.  Two large slow waves make the folds (420 s, 280 s), one small wave ripples the sheet
    // (30 s), two short ones wiggle its rows (40 s, 24 s).
    K: [
      { kx: 1.4, kz: 5.5, A: 0.110, n: 6, p: 0.0, e: 0.15, m: 4, q: 0.0 },
      { kx: -2.2, kz: 3.2, A: 0.080, n: 9, p: 2.1, e: 0.20, m: 5, q: 1.3 },
      { kx: 4.0, kz: -2.0, A: 0.020, n: 84, p: 4.0, e: 0.25, m: 45, q: 2.6 },
      { kx: 44.0, kz: 6.0, A: 0.006, n: 63, p: 1.0, e: 0.25, m: 40, q: 4.1 },
      { kx: -34.0, kz: 10.0, A: 0.005, n: 105, p: 3.0, e: 0.25, m: 35, q: 0.4 }
    ],
    SWAY: { ax: 6, ay: 4, n: 28 },     // the whole picture's sway [css px at the reference size], 90 s
    REF_DIAG: 1697.6,          // the reference size's diagonal (1440 x 900) [css px]: dot radii and sway scale with it
    R0: 1.90,                  // a near dot's radius [css px at the reference size]
    A0: 1.00,                  // a near dot's opacity
    DEPTH_DIM: 0.45,           // the farthest dots keep 1 - DEPTH_DIM of their opacity
    DEPTH_SHRINK: 0.40,        // and 1 - DEPTH_SHRINK of their radius (on top of the perspective)
    EDGE: 0.10,                // the sheet's own soft border (fraction of u and v)
    // a quiet zone {x, y, r}: within r the dots are dimmed to DIM and thinned to KEEP, beyond r * ROUT untouched,
    // a smooth step between; a dot is thinned by fading as the kept share passes its key, never by vanishing
    QUIET: { ROUT: 1.6, DIM: 0.55, KEEP: 0.70, SOFT: 0.25 },
    // THE ABSORPTION (stage 2): QR the logo's quiet region's radius in logo sides; each point leaves at start + SPREAD
    // x (its rank from the cloud's outside in, with JIT of jitter) and flies DMIN to DMAX s (longer paths longer);
    // it takes the dot's size, colour and opacity between TAKE0 and TAKE1 of its flight; CURL: the sideways bow of a
    // path (fraction of its length, at most CURL_MAX px), its sign a smooth field of wavenumber CURL_K [rad/px];
    // POOL: holes considered per point; DEPTH_BONUS: px^2 of preference per unit of a hole's depth; the region
    // closes from CLOSE0 of the absorption to its end; FADE: the cross-fade with motion off [s]; T_ASSIGN: the
    // assignment is made on the wave at start + T_ASSIGN
    ABSORB: { QR: 0.30, SPREAD: 0.8, JIT: 0.35, DMIN: 1.3, DMAX: 2.1, TAKE0: 0.05, TAKE1: 0.65, CURL: 0.16, CURL_MAX: 36, CURL_K: 0.012,
              POOL: 1.25, DEPTH_BONUS: 2500, CLOSE0: 0.25, FADE: 1.2, T_ASSIGN: 1.6, HOLES: 1.05, T_CAL: 12.0 },
    // THE ASSEMBLY (D-280, the opening simplified): with absorb(points, {assemble: true}) on a canvas mounted with
    // {hidden: true}, nothing of the waves is drawn before the logo's points leave; the points fly onto dots spread over
    // the whole wave (POOL candidates per point, drawn at random among the visible dots, so that they follow its
    // pattern), each leaving at start + SPREAD x (its rank from the cloud's outside in, JIT of jitter) and flying DMIN to
    // DMAX s; every other dot fades in over REVEAL s from LEAD s before the nearest point lands on its dot: the pattern
    // grows around the points as they arrive, and stands whole at the end.  A point becomes its dot on landing (the dot
    // is drawn from that instant, with the point's look); with motion off the points fade out in place while the wave
    // fades in over ABSORB.FADE
    ASSEMBLE: { POOL: 1.25, SPREAD: 0.9, JIT: 0.35, DMIN: 1.5, DMAX: 2.6, LEAD: 0.35, REVEAL: 1.1 },
    // THE TWO WAYS OF D-281 (every other dot of the wave TRAVELS from a logo point; nothing is revealed in place):
    // the logo's 512 points fly to their dots as in ASSEMBLE (SPREAD, DMIN..DMAX); each other dot on or near the canvas
    // (MARGIN css px) belongs to the point whose landing dot is nearest to its own place (short, coherent paths).
    // 'concealed': the dot waits hidden UNDER its point (at the point's place) and leaves at a time drawn between the
    //   sequence's start and its point's own departure, flying C_DMIN..C_DMAX s (longer paths longer);
    // 'source': the dot is emitted FROM its point (flying, or landed as its dot) at a time drawn over the point's flight
    //   [t0 + E0 du, t0 + E1 du], flying S_DMIN..S_DMAX s to its place.
    // A travelling dot starts at its point's position, invisible, with the point's size, and takes its own opacity over
    // the first RAMP of its flight (smoothstep), its size likewise; it moves on a quintic ease.  The whole lasts about 4 s.
    // TRAVEL (D-282): with absorb(.., {travel: N}) only N dots travel (the 512 points included), an even, fixed subset
    // of the grid (R2 low-discrepancy ranks of the grid index (i, j)); every other dot comes in with the blur, its opacity
    // following the rack of focus's ramp (or, without a rack of focus, a smoothstep over REST s from the end)
    TRAVEL_DEFAULT: 8000, REST: 1.0,
    WAYS: { SPREAD: 0.7, DMIN: 1.4, DMAX: 2.3, MARGIN: 60, C_DMIN: 1.3, C_DMAX: 2.6, E0: 0.08, E1: 1.0, S_DMIN: 0.8, S_DMAX: 1.2, RAMP: 0.7 },
    // THE FRONT PAGE'S FOCUS (stage 3, V18.5): blur [css px at a 1440 px wide canvas] and veil (opacity of the page's
    // ground over the whole background) for a light and a dark ground; the same over the whole canvas, no quiet zone
    FOCUS: { light: { blur: 6.0, veil: 0.72 }, dark: { blur: 5.0, veil: 0.60 } },
    S_U: 0.55,                 // the gradient runs along the sheet's length (u) and across it (v)
    S_IN: 0.12,                // the gradient spans the sheet inside this margin (the border fades anyway)
    NB: 40,                    // colour steps of the gradient (a dot's colour is fixed: its step along the sheet)
    NA: 16,                    // opacity levels in the batched drawing
    T_STILL: 1234.0,           // the still frame (motion off, prefers-reduced-motion) [s]
    FPS: 30,                   // at most this many redraws per second
    FPS_BLURRED: 15,           // and under the front page's blur (dots move about 2 px/s under a 5 to 6 px blur)
    LORES: 0.5, LORES_BLUR: 2.5    // under a blur of at least LORES_BLUR css px, the canvas is drawn at LORES resolution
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
  var RAMP_ORDER = { forest: ['seq2', 'seq3', 'seq1'], teal: ['seq2', 'seq3', 'seq1'], rose: ['seq1', 'seq2', 'seq3'], olive: ['seq2', 'seq1', 'seq3'], jasmine: ['seq1', 'seq2', 'seq3'] };
  // the largest chroma of sRGB at OKLab lightness L and hue h (bisection)
  function maxChroma(L, h) {
    var hr = h * Math.PI / 180, lo = 0, hi = 0.4;
    for (var k = 0; k < 40; k++) { var mid = (lo + hi) / 2, c = oklabLin(L, mid * Math.cos(hr), mid * Math.sin(hr));
      if (c.every(function (v) { return v >= -1e-7 && v <= 1 + 1e-7; })) lo = mid; else hi = mid; }
    return lo;
  }
  // the three anchors of a palette's gradient: the HUES of its three sequential ramps (which are the accent's, accent2's
  // and accent3's hues), each at lightness LT and at the largest chroma sRGB allows there (at most C_MAX): the ramps'
  // own steps stop short of the gamut, the anchors keep the ramps' hue and go to its boundary.  Also returned: the ramp
  // step nearest LT (for the record).  Returns [{ramp, step, hex, L, C, h}] x 3.
  // a palette with waveAnchors ['#hex' x 3] (the films' palettes): the anchors ARE those colours, their own lightness and
  // chroma (fixed: the gradient between them interpolates L, C and h)
  function gradientAnchors(pal, LT, name) {
    if (pal.waveAnchors) return pal.waveAnchors.map(function (hx, i) { var c = hexLch(hx); return { ramp: 'anchor' + i, step: -1, hex: hx, L: c[0], C: c[1], h: c[2], fixed: true }; });
    return (RAMP_ORDER[name] || RAMP_ORDER.rose).map(function (r) {
      var best = 0, bd = 9;
      pal[r].forEach(function (hx, i) { var d = Math.abs(hexLch(hx)[0] - LT); if (d < bd - 1e-9) { bd = d; best = i; } });
      var h = hexLch(pal[r][3])[2];                                       // the ramp's hue (constant along it within 1 deg)
      return { ramp: r, step: best, hex: pal[r][best], L: LT, C: Math.min(WAVES.V.C_MAX, maxChroma(LT, h)), h: h };
    });
  }
  // the gradient at s in [0, 1]: OKLCH, L linear, the hue along the shorter arc between consecutive anchors (s = 0, 1/2,
  // 1 at the anchors), the chroma at the sRGB boundary for that L and hue (at most C_MAX); version 'B' takes the chroma
  // times B_CHROMA and the lightness plus B_LIGHT
  function gradientLch(an, s, version) {
    var V = WAVES.V;
    s = Math.min(1, Math.max(0, s));
    var j = s < 0.5 ? 0 : 1, w = s < 0.5 ? s * 2 : (s - 0.5) * 2, p = an[j], q = an[j + 1];
    var L = p.L + (q.L - p.L) * w, h = (p.h + hueArc(p.h, q.h) * w + 360) % 360, C = Math.min(V.C_MAX, maxChroma(L, h));
    if (p.fixed) {   // the films' anchors: a straight line in OKLab between them (no detour through other hues), kept in gamut
      var pr = p.h * Math.PI / 180, qr = q.h * Math.PI / 180, A = p.C * Math.cos(pr) + (q.C * Math.cos(qr) - p.C * Math.cos(pr)) * w, B = p.C * Math.sin(pr) + (q.C * Math.sin(qr) - p.C * Math.sin(pr)) * w;
      h = (Math.atan2(B, A) * 180 / Math.PI + 360) % 360; C = Math.min(maxChroma(L, h), Math.hypot(A, B)); }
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

  // ------------------------------------------------------------------ grounds
  // 'page': the palette's own ground (a light ground for forest and teal, black for rose and olive); the dots in
  // the ramps' darker steps on a light ground, the lighter on a dark one.  'dark': near black (a dark palette's own
  // black; a light palette's darkest seq1 step at L GROUND_L), the dots in the lighter steps.
  function groundOf(pal, ground) {
    if (ground !== 'dark') return { hex: pal.ground, light: !pal.dark };
    if (pal.dark) return { hex: pal.ground, light: false };
    var dk = pal.seq1.reduce(function (a, b) { return hexLch(b)[0] < hexLch(a)[0] ? b : a; }), l = hexLch(dk);
    return { hex: rgbHex(lchRgb(WAVES.V.GROUND_L, Math.min(WAVES.V.GROUND_C, l[1]), l[2])), light: false };
  }
  function tableFor(name, ground, version) {
    var pal = api.palettes && api.palettes[name]; if (!pal) throw new Error('Waves: unknown palette ' + name + ' (set Waves.palettes)');
    var g = groundOf(pal, ground);
    return { ground: g, tab: colourTable(pal, g.light ? 'light' : 'dark', version, name) };
  }

  // ------------------------------------------------------------------ the dots
  function _lcg(seed) { var s = seed >>> 0; return function () { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
  function _ss(a, b, x) { var u = Math.min(1, Math.max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u); }
  function _mj(u) { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * u * (10 - 15 * u + 6 * u * u); }    // minimum jerk
  function gridOf(w, h) { var B = WAVES.BAND; return w >= B.ASPECT * h ? { NU: B.NU, NV: B.NV, SCALE: B.SCALE, band: true } : { NU: WAVES.NU, NV: WAVES.NV, SCALE: WAVES.SCALE, band: false }; }
  // the fixed attributes of the dots: colour step, key (for the thinning), the sheet's own border; the rows' phases
  function init(grid) {
    var W = WAVES, G = grid || gridOf(16, 10), NUg = G.NU, NVg = G.NV, N = NUg * NVg, rnd = _lcg(W.SEED), K = W.K.length;
    var key = new Float64Array(N), cs = new Uint16Array(N), edge = new Float64Array(N), pvs = new Float64Array(NVg * K), pvc = new Float64Array(NVg * K);
    for (var j = 0; j < NVg; j++) {
      var vv = j / (NVg - 1), z0 = (vv - 0.5) * W.LZ;
      for (var k = 0; k < K; k++) { pvs[j * K + k] = Math.sin(W.K[k].kz * z0); pvc[j * K + k] = Math.cos(W.K[k].kz * z0); }
      for (var i = 0; i < NUg; i++) {
        var n = j * NUg + i, uu = i / (NUg - 1);
        key[n] = rnd();
        var s = Math.min(1, Math.max(0, (W.S_U * uu + (1 - W.S_U) * vv - W.S_IN) / (1 - 2 * W.S_IN))); cs[n] = Math.round(s * (W.NB - 1));
        edge[n] = _ss(0, W.EDGE, uu) * _ss(0, W.EDGE, 1 - uu) * _ss(0, W.EDGE, vv) * _ss(0, W.EDGE, 1 - vv);
      }
    }
    return { NU: NUg, NV: NVg, SCALE: G.SCALE, band: G.band, N: N, key: key, cs: cs, edge: edge, pvs: pvs, pvc: pvc };
  }
  // the quiet zones at a dot's place (sx, sy) with its key: out[0] the dimming (1: none), out[1] the thinning (1: the
  // dot is there, 0: a hole).  A zone {x, y, r, keep?}: full effect within r, none beyond r ROUT, a smooth step
  // between; keep (default QUIET.KEEP) the share of dots kept at its centre
  function quietParts(qz, sx, sy, key, out) {
    var Q = WAVES.QUIET, dim = 1, thin = 1;
    for (var z = 0; z < qz.length; z++) { var Z1 = qz[z], dx = sx - Z1.x, dy = sy - Z1.y, ro = Z1.r * Q.ROUT;
      if (dx > ro || dx < -ro || dy > ro || dy < -ro) continue;
      var d2 = dx * dx + dy * dy; if (d2 >= ro * ro) continue;
      var qu = (Math.sqrt(d2) - Z1.r) / (ro - Z1.r); qu = qu < 0 ? 0 : qu > 1 ? 1 : qu; var qq = qu * qu * (3 - 2 * qu);
      var kp = Z1.keep != null ? Z1.keep : Q.KEEP, keep = kp + (1 - kp) * qq;
      dim = Math.min(dim, Q.DIM + (1 - Q.DIM) * qq); thin = Math.min(thin, _ss(key - Q.SOFT, key, keep)); }
    out[0] = dim; out[1] = thin; return out;
  }
  function quietFactor(qz, sx, sy, key) { var o = quietParts(qz, sx, sy, key, [1, 1]); return o[0] * o[1]; }
  // the logo's zone with its keep calibrated so that its holes (the thinning) add up to about n x HOLES dots on this
  // canvas at waves' time t (the density of dots under the logo depends on the canvas's size)
  function calibrate(zone, D, t, w, h, n) {
    var st = state(D, t, w, h, null, 0, null, null), Q = WAVES.QUIET, ro = zone.r * Q.ROUT, idx = [];
    for (var k = 0; k < D.N; k++) if (st.af[k] > 0.05 && Math.abs(st.x[k] - zone.x) < ro && Math.abs(st.y[k] - zone.y) < ro) idx.push(k);
    var lo = 0, hi = 1, tgt = n * WAVES.ABSORB.HOLES, o = [1, 1];
    for (var it = 0; it < 24; it++) { var mid = (lo + hi) / 2, z = { x: zone.x, y: zone.y, r: zone.r, keep: mid }, def = 0;
      for (var j = 0; j < idx.length; j++) { var m = idx[j]; quietParts([z], st.x[m], st.y[m], D.key[m], o); def += 1 - o[1]; }
      if (def > tgt) lo = mid; else hi = mid; }
    return { x: zone.x, y: zone.y, r: zone.r, keep: (lo + hi) / 2, holes: n };
  }
  // positions, radii and opacities at waves' time t on a w x h css-px canvas.  out.af: a dot's opacity with no
  // quiet zone (what a dot of the whole wave has); out.a: what is drawn.  quiet = [{x, y, r}] or null; fade = a soft
  // margin on every side [css px]; ab = absorbAt(plan, ts) or null (the absorption's state at sequence time ts).
  // The phase of wave k at dot (i, j) is Pu_k(i) + Pv_k(j): Pu = kx X + kz bend(X) - omega t (per column), Pv = kz Z0
  // (per row, fixed); sin(Pu + Pv) = sin Pu cos Pv + cos Pu sin Pv, so a frame needs 2 K NU sines, not K N.
  function state(D, t, w, h, quiet, fade, out, ab, hid) {
    var W = WAVES, N = D.N, NU = D.NU, NV = D.NV, K = W.K.length, TAU = 2 * Math.PI, ph = TAU * (((t % W.TW) + W.TW) % W.TW) / W.TW;
    out = out || { x: new Float64Array(N), y: new Float64Array(N), r: new Float64Array(N), a: new Float64Array(N), af: new Float64Array(N), ad: new Float64Array(N), thin: new Float64Array(N), N: N };
    var amp = [], om = [];
    for (var k0 = 0; k0 < K; k0++) { var wk = W.K[k0]; amp.push(wk.A * (1 + wk.e * Math.sin(wk.m * ph + wk.q))); om.push(wk.n * ph - wk.p); }
    var bend = W.BEND, bph = bend.nb * ph + bend.pb, cE = Math.cos(W.E), sE = Math.sin(W.E);
    var roll = W.ROLL * Math.min(1, W.ROLL_ASPECT * h / Math.max(1, w)), cR = Math.cos(roll), sR = Math.sin(roll);
    var diag = Math.hypot(w, h), unit = D.SCALE * 0.5 * diag, sz = diag / W.REF_DIAG;
    var ox = w / 2 + W.SWAY.ax * sz * Math.sin(W.SWAY.n * ph), oy = h / 2 + W.SWAY.ay * sz * Math.sin(W.SWAY.n * ph + 1.9);
    var zmin = -0.5 * W.LZ * cE, zmax = 0.5 * W.LZ * cE, izr = 1 / (zmax - zmin);
    var sum = new Float64Array(NU * K), cum = new Float64Array(NU * K), bz = new Float64Array(NU), xs = new Float64Array(NU);
    for (var i1 = 0; i1 < NU; i1++) { var X1 = (i1 / (NU - 1) - 0.5) * W.LX; xs[i1] = X1; bz[i1] = bend.B * Math.sin(bend.kb * X1 + bph);
      for (var k2 = 0; k2 < K; k2++) { var P = W.K[k2].kx * X1 + W.K[k2].kz * bz[i1] - om[k2]; sum[i1 * K + k2] = amp[k2] * Math.sin(P); cum[i1 * K + k2] = amp[k2] * Math.cos(P); } }
    var R0 = W.R0 * sz, A0 = W.A0, DD = W.DEPTH_DIM, DS = W.DEPTH_SHRINK, F = W.F, pvs = D.pvs, pvc = D.pvc;
    // the quiet zones' strength: 1 in stage 1, falling to 0 during the absorption, 0 after it (the zone is closed)
    var qs = ab ? ab.s : 1, qz = quiet && quiet.length && qs > 0 ? quiet : null, fd = fade > 0 ? fade : 0;
    var asm = ab && ab.plan.assemble ? ab.plan : null, asg = ab && !asm ? ab.plan.dot2pt : null, pe = ab ? ab.e : null, calm = ab ? ab.plan.calm : false, qp = [1, 1];
    var n = 0;
    for (var jj = 0; jj < NV; jj++) {
      var Z0 = (jj / (NV - 1) - 0.5) * W.LZ, jo = jj * K;
      for (var ii = 0; ii < NU; ii++, n++) {
        var X = xs[ii], Z = Z0 + bz[ii], io = ii * K, Y = 0;
        for (var k = 0; k < K; k++) Y += sum[io + k] * pvc[jo + k] + cum[io + k] * pvs[jo + k];
        var up = Y * cE + Z * sE, dep = Z * cE - Y * sE, f = F / (F + dep);
        var px = X * f, py = -up * f;
        var sx = ox + unit * (px * cR - py * sR), sy = oy + unit * (px * sR + py * cR);
        out.x[n] = sx; out.y[n] = sy;
        var fu = (dep - zmin) * izr; fu = fu < 0 ? 0 : fu > 1 ? 1 : fu; var far = fu * fu * (3 - 2 * fu);
        out.r[n] = R0 * f * (1 - DS * far);
        var a = A0 * D.edge[n] * (1 - DD * far);
        if (fd > 0 && a > 0) {                                       // the fade to nothing at the canvas's edges
          var e = Math.min(sx, sy, w - sx, h - sy) / fd; a *= e <= 0 ? 0 : e >= 1 ? 1 : e * e * (3 - 2 * e);
        }
        out.af[n] = a; var thn = 1;
        if (qz && a > 0) {
          quietParts(qz, sx, sy, D.key[n], qp);
          a *= 1 - qs * (1 - qp[0]); out.ad[n] = a;                   // the dimming, released as the region closes
          thn = 1 - qs * (1 - qp[1]);                                 // the holes, closing
          var p = asg ? asg[n] : -1;
          if (p >= 0) {                                              // a hole assigned to a logo's point
            var ep = pe[p];
            thn = ep >= 1 ? 1 : calm ? thn + (1 - thn) * ep : thn * (1 - ep);   // flight: the point brings the dot; calm: it fades in
          }
          a *= thn;
        } else out.ad[n] = a;
        if (asm && a > 0) {                                          // the assembly: a point's dot from its landing, the others revealed around
          var pa = asm.dot2pt[n];
          if (pa >= 0) a *= calm ? pe[pa] : pe[pa] >= 1 ? 1 : 0;
          else if (asm.way) { /* D-281: set by travel() after the loop */ }
          else { var rv = (ab.ts - asm.rv0[n]) / asm.rdur; a *= rv <= 0 ? 0 : rv >= 1 ? 1 : rv * rv * (3 - 2 * rv); }
        }
        if (hid) a = 0;
        out.thin[n] = thn;
        out.a[n] = a;
      }
    }
    if (asm && asm.way) travel(asm, ab, out);
    return out;
  }
  // draws the state on ctx (css px; the caller has set the dpr transform): opacity quantised to NA levels, one path
  // per (colour, opacity) bucket, the buckets filled in a fixed order.  Returns the number of fills.
  function draw(ctx, D, st, colours, w, h, square) {
    var W = WAVES, NA = W.NA, NB = W.NB, nb = NB * NA, cnt = new Int32Array(nb + 1), idx = new Int32Array(D.N), bk = new Int32Array(D.N), m = 0, fills = 0;
    for (var n = 0; n < D.N; n++) {
      var a = st.a[n]; if (!(a > 0.5 / NA)) continue;
      var x = st.x[n], y = st.y[n], r = st.r[n]; if (x < -r || y < -r || x > w + r || y > h + r) continue;
      var lv = Math.min(NA, Math.round(a * NA)), b = D.cs[n] * NA + (lv - 1);
      bk[m] = b; idx[m++] = n; cnt[b + 1]++;
    }
    for (var b1 = 0; b1 < nb; b1++) cnt[b1 + 1] += cnt[b1];
    var ord = new Int32Array(m), pos = cnt.slice(0, nb);
    for (var q = 0; q < m; q++) ord[pos[bk[q]]++] = idx[q];
    for (var b2 = 0; b2 < nb; b2++) {
      var s0 = cnt[b2], s1 = cnt[b2 + 1]; if (s1 <= s0) continue;
      ctx.globalAlpha = ((b2 % NA) + 1) / NA; ctx.fillStyle = colours[Math.floor(b2 / NA)];
      ctx.beginPath();
      if (square) for (var i2 = s0; i2 < s1; i2++) { var k2 = ord[i2], e = st.r[k2] * 0.8862269; ctx.rect(st.x[k2] - e, st.y[k2] - e, 2 * e, 2 * e); }   // same area: under the blur a square is a disc
      else for (var i = s0; i < s1; i++) { var k = ord[i]; ctx.moveTo(st.x[k] + st.r[k], st.y[k]); ctx.arc(st.x[k], st.y[k], st.r[k], 0, 6.283185307179586); }
      ctx.fill(); fills++;
    }
    ctx.globalAlpha = 1;
    return fills;
  }
  function blurPx(version, w) { return version === 'C' ? WAVES.V.C_BLUR * w / 1440 : 0; }

  // ------------------------------------------------------------------ the logo's quiet region (stage 1)
  // the region where the logo stands: centre (cx, cy) and the logo's side S [css px]; its holes are what the logo's
  // points fill in stage 2
  // holes: the number of the logo's points (the region's holes are calibrated to about that many, ABSORB.HOLES)
  function logoQuiet(cx, cy, S, holes) { return { x: cx, y: cy, r: WAVES.ABSORB.QR * S, holes: holes || 512 }; }

  // ------------------------------------------------------------------ the absorption (stage 2)
  // optimal assignment (Hungarian method, O(n^3); e-maxx's formulation) of n rows to m >= n columns, cost c(i, j)
  function hungarian(n, m, c) {
    var INF = 1e18, u = new Float64Array(n + 1), v = new Float64Array(m + 1), p = new Int32Array(m + 1), way = new Int32Array(m + 1);
    var minv = new Float64Array(m + 1), used = new Uint8Array(m + 1);
    for (var i = 1; i <= n; i++) {
      p[0] = i; var j0 = 0; minv.fill(INF); used.fill(0);
      do {
        used[j0] = 1; var i0 = p[j0], delta = INF, j1 = 0, row = (i0 - 1) * m;
        for (var j = 1; j <= m; j++) if (!used[j]) {
          var cur = c[row + j - 1] - u[i0] - v[j];
          if (cur < minv[j]) { minv[j] = cur; way[j] = j0; }
          if (minv[j] < delta) { delta = minv[j]; j1 = j; } }
        for (var j2 = 0; j2 <= m; j2++) if (used[j2]) { u[p[j2]] += delta; v[j2] -= delta; } else minv[j2] -= delta;
        j0 = j1;
      } while (p[j0] !== 0);
      do { var jw = way[j0]; p[j0] = p[jw]; j0 = jw; } while (j0);
    }
    var ans = new Int32Array(n).fill(-1); for (var j3 = 1; j3 <= m; j3++) if (p[j3]) ans[p[j3] - 1] = j3 - 1;
    return ans;
  }
  // the plan: which dot each point becomes, when it leaves, how long it flies.  points [{x, y, r, color, alpha, vx,
  // vy}] (css px, px/s) at sequence time start; ctx = { D, w, h, quiet, fade } (the canvas's); calm: a cross-fade
  function planAbsorb(points, start, ctx, calm) {
    var A = WAVES.ABSORB, N = points.length, D = ctx.D, rnd = _lcg(WAVES.SEED + 7);
    // the holes: the dots that the quiet region takes most from, at the middle of the flights, in the canvas
    var tm = calm ? WAVES.T_STILL : start + A.T_ASSIGN, st = state(D, tm, ctx.w, ctx.h, ctx.quiet, ctx.fade, null, null), cand = [];
    var cx = 0, cy = 0; points.forEach(function (p) { cx += p.x; cy += p.y; }); cx /= Math.max(1, N); cy /= Math.max(1, N);
    for (var n = 0; n < D.N; n++) { var af = st.af[n]; if (!(af > 0.05)) continue;
      var x = st.x[n], y = st.y[n]; if (x < 0 || y < 0 || x > ctx.w || y > ctx.h) continue;
      var miss = 1 - st.thin[n]; if (miss <= 0.02) continue;
      cand.push({ n: n, miss: miss, d: Math.hypot(x - cx, y - cy) }); }
    cand.sort(function (a, b) { return b.miss - a.miss || a.d - b.d; });
    var holes = cand.length;
    // too few holes: the nearest present dots of the sheet complete the set (their own dot fades as the point comes)
    if (cand.length < N) { var have = {}, extra = []; cand.forEach(function (c) { have[c.n] = 1; });
      for (var n2 = 0; n2 < D.N; n2++) if (!have[n2] && st.af[n2] > 0.05) extra.push({ n: n2, miss: 0, d: Math.hypot(st.x[n2] - cx, st.y[n2] - cy) });
      extra.sort(function (a, b) { return a.d - b.d; }); cand = cand.concat(extra.slice(0, N - cand.length)); }
    var M = Math.min(cand.length, Math.max(N, Math.round(N * A.POOL)));   // a pool a little larger than the points, deepest holes first
    cand = cand.slice(0, M);
    var cost = new Float64Array(N * M);
    for (var i = 0; i < N; i++) for (var j = 0; j < M; j++) { var dx = st.x[cand[j].n] - points[i].x, dy = st.y[cand[j].n] - points[i].y;
      cost[i * M + j] = dx * dx + dy * dy - A.DEPTH_BONUS * cand[j].miss; }
    var as = hungarian(N, M, cost), dot = new Int32Array(N), dot2pt = new Int32Array(D.N).fill(-1);
    for (var i2 = 0; i2 < N; i2++) { dot[i2] = cand[as[i2]].n; dot2pt[dot[i2]] = i2; }
    // starts and durations: the outer points of the cloud leave first, a sweep with some jitter; longer paths fly longer
    var dist = new Float64Array(N), rad = new Float64Array(N), ord = [];
    for (var i3 = 0; i3 < N; i3++) { var q = points[i3]; dist[i3] = Math.hypot(st.x[dot[i3]] - q.x, st.y[dot[i3]] - q.y); rad[i3] = Math.hypot(q.x - cx, q.y - cy); ord.push(i3); }
    ord.sort(function (a, b) { return rad[b] - rad[a]; });
    var dref = 0; for (var i4 = 0; i4 < N; i4++) dref = Math.max(dref, dist[i4]);
    var t0 = new Float64Array(N), du = new Float64Array(N), sign = new Float64Array(N), end = start;
    ord.forEach(function (i5, rank) {
      var g = N > 1 ? rank / (N - 1) : 0;
      t0[i5] = start + A.SPREAD * ((1 - A.JIT) * g + A.JIT * rnd());
      du[i5] = calm ? A.FADE : A.DMIN + (A.DMAX - A.DMIN) * Math.sqrt(dist[i5] / Math.max(1, dref));
      end = Math.max(end, t0[i5] + du[i5]); });
    // the curl: a smooth field of sign over the cloud, so that neighbours turn the same way (carried by one flow)
    for (var i6 = 0; i6 < N; i6++) { var pp = points[i6]; sign[i6] = Math.sin(pp.x * A.CURL_K + 0.7) + Math.cos(pp.y * A.CURL_K * 0.8 + 1.9); }
    if (calm) for (var i7 = 0; i7 < N; i7++) t0[i7] = start;
    return { N: N, points: points, start: start, end: calm ? start + A.FADE : end, dot: dot, dot2pt: dot2pt, t0: t0, du: du, sign: sign,
      calm: calm, holes: holes, pool: M, w: ctx.w, h: ctx.h };
  }
  // the assembly's plan (D-280): which dot of the whole wave each point becomes, when it leaves, how long it flies, and
  // when every other dot is revealed.  Same shape as planAbsorb's plan, with assemble: true and rv0 (per dot) and rdur
  function planAssemble(points, start, ctx, calm, way, travelN) {
    if (way === 'concealed' || way === 'source') return planWay(points, start, ctx, calm, way, travelN);
    var A = WAVES.ASSEMBLE, N = points.length, D = ctx.D, rnd = _lcg(WAVES.SEED + 11);
    var tm = calm ? WAVES.T_STILL : start + WAVES.ABSORB.T_ASSIGN, st = state(D, tm, ctx.w, ctx.h, null, ctx.fade, null, null), vis = [];
    var cx = 0, cy = 0; points.forEach(function (p) { cx += p.x; cy += p.y; }); cx /= Math.max(1, N); cy /= Math.max(1, N);
    for (var n = 0; n < D.N; n++) { if (!(st.af[n] > 0.25)) continue; var x = st.x[n], y = st.y[n]; if (x < 4 || y < 4 || x > ctx.w - 4 || y > ctx.h - 4) continue; vis.push(n); }
    vis.sort(function (a, b) { return D.key[a] - D.key[b] || a - b; });            // a random draw over the visible pattern (the dots' fixed keys)
    var M = Math.min(vis.length, Math.max(N, Math.round(N * A.POOL))), cand = vis.slice(0, M), cost = new Float64Array(N * M);
    for (var i = 0; i < N; i++) for (var j = 0; j < M; j++) { var dx = st.x[cand[j]] - points[i].x, dy = st.y[cand[j]] - points[i].y; cost[i * M + j] = dx * dx + dy * dy; }
    var as = hungarian(N, M, cost), dot = new Int32Array(N), dot2pt = new Int32Array(D.N).fill(-1);
    for (var i2 = 0; i2 < N; i2++) { dot[i2] = cand[as[i2]]; dot2pt[dot[i2]] = i2; }
    var dist = new Float64Array(N), rad = new Float64Array(N), ord = [], dref = 0;
    for (var i3 = 0; i3 < N; i3++) { var q = points[i3]; dist[i3] = Math.hypot(st.x[dot[i3]] - q.x, st.y[dot[i3]] - q.y); rad[i3] = Math.hypot(q.x - cx, q.y - cy); ord.push(i3); dref = Math.max(dref, dist[i3]); }
    ord.sort(function (a, b) { return rad[b] - rad[a]; });
    var t0 = new Float64Array(N), du = new Float64Array(N), sign = new Float64Array(N), land = new Float64Array(N), end = start;
    ord.forEach(function (i5, rank) { var g = N > 1 ? rank / (N - 1) : 0;
      t0[i5] = calm ? start : start + A.SPREAD * ((1 - A.JIT) * g + A.JIT * rnd());
      du[i5] = calm ? WAVES.ABSORB.FADE : A.DMIN + (A.DMAX - A.DMIN) * Math.sqrt(dist[i5] / Math.max(1, dref)); land[i5] = t0[i5] + du[i5]; });
    var C = WAVES.ABSORB; for (var i6 = 0; i6 < N; i6++) { var pp = points[i6]; sign[i6] = Math.sin(pp.x * C.CURL_K + 0.7) + Math.cos(pp.y * C.CURL_K * 0.8 + 1.9); }
    // every other dot: revealed from LEAD s before the nearest point lands (with motion off: all at once, over FADE)
    var rv0 = new Float64Array(D.N), rdur = calm ? C.FADE : A.REVEAL, tx = new Float64Array(N), ty = new Float64Array(N);
    for (var i7 = 0; i7 < N; i7++) { tx[i7] = st.x[dot[i7]]; ty[i7] = st.y[dot[i7]]; end = Math.max(end, land[i7]); }
    for (var n2 = 0; n2 < D.N; n2++) {
      if (calm) { rv0[n2] = start; continue; }
      var bx = st.x[n2], by = st.y[n2], best = Infinity, bi = 0;
      for (var k = 0; k < N; k++) { var ex = tx[k] - bx, ey = ty[k] - by, d2 = ex * ex + ey * ey; if (d2 < best) { best = d2; bi = k; } }
      rv0[n2] = land[bi] - A.LEAD; }
    var rmax = start; for (var n3 = 0; n3 < D.N; n3++) if (st.af[n3] > 0 && rv0[n3] > rmax) rmax = rv0[n3];
    end = calm ? start + C.FADE : Math.max(end, rmax + rdur);
    return { N: N, points: points, start: start, end: end, dot: dot, dot2pt: dot2pt, t0: t0, du: du, sign: sign, calm: calm, holes: 0, pool: M, w: ctx.w, h: ctx.h,
      assemble: true, rv0: rv0, rdur: rdur, land: land };
  }
  // D-281: the two ways.  The plan of planAssemble's shape (dot, dot2pt, t0, du for the 512 points) and, per dot of the
  // wave, its point src (-1: not travelling, shown at the end), its leaving time te and its flight dur
  function planWay(points, start, ctx, calm, way, travelN) {
    var A = WAVES.WAYS, N = points.length, D = ctx.D, rnd = _lcg(WAVES.SEED + (way === 'source' ? 17 : 13)), C = WAVES.ABSORB;
    var tm = calm ? WAVES.T_STILL : start + C.T_ASSIGN, st = state(D, tm, ctx.w, ctx.h, null, ctx.fade, null, null), vis = [];
    var cx = 0, cy = 0; points.forEach(function (p) { cx += p.x; cy += p.y; }); cx /= Math.max(1, N); cy /= Math.max(1, N);
    for (var n = 0; n < D.N; n++) { if (!(st.af[n] > 0.25)) continue; var x = st.x[n], y = st.y[n]; if (x < 4 || y < 4 || x > ctx.w - 4 || y > ctx.h - 4) continue; vis.push(n); }
    vis.sort(function (a, b) { return D.key[a] - D.key[b] || a - b; });
    var M = Math.min(vis.length, Math.max(N, Math.round(N * WAVES.ASSEMBLE.POOL))), cand = vis.slice(0, M), cost = new Float64Array(N * M);
    for (var i = 0; i < N; i++) for (var j = 0; j < M; j++) { var dx = st.x[cand[j]] - points[i].x, dy = st.y[cand[j]] - points[i].y; cost[i * M + j] = dx * dx + dy * dy; }
    var as = hungarian(N, M, cost), dot = new Int32Array(N), dot2pt = new Int32Array(D.N).fill(-1);
    for (var i2 = 0; i2 < N; i2++) { dot[i2] = cand[as[i2]]; dot2pt[dot[i2]] = i2; }
    var dist = new Float64Array(N), rad = new Float64Array(N), ord = [], dref = 0;
    for (var i3 = 0; i3 < N; i3++) { var q = points[i3]; dist[i3] = Math.hypot(st.x[dot[i3]] - q.x, st.y[dot[i3]] - q.y); rad[i3] = Math.hypot(q.x - cx, q.y - cy); ord.push(i3); dref = Math.max(dref, dist[i3]); }
    ord.sort(function (a, b) { return rad[b] - rad[a]; });
    var t0 = new Float64Array(N), du = new Float64Array(N), sign = new Float64Array(N), land = new Float64Array(N), end = start;
    ord.forEach(function (i5, rank) { var g = N > 1 ? rank / (N - 1) : 0;
      t0[i5] = calm ? start : start + A.SPREAD * ((1 - WAVES.ASSEMBLE.JIT) * g + WAVES.ASSEMBLE.JIT * rnd());
      du[i5] = calm ? C.FADE : A.DMIN + (A.DMAX - A.DMIN) * Math.sqrt(dist[i5] / Math.max(1, dref)); land[i5] = t0[i5] + du[i5]; end = Math.max(end, land[i5]); });
    for (var i6 = 0; i6 < N; i6++) { var pp = points[i6]; sign[i6] = Math.sin(pp.x * C.CURL_K + 0.7) + Math.cos(pp.y * C.CURL_K * 0.8 + 1.9); }
    // every other dot on or near the canvas: its point (the nearest landing), its leaving time and flight
    var src = new Int32Array(D.N).fill(-1), te = new Float64Array(D.N), dur = new Float64Array(D.N), tx = new Float64Array(N), ty = new Float64Array(N), mg = A.MARGIN, nt = 0, cref = 1;
    for (var i7 = 0; i7 < N; i7++) { tx[i7] = st.x[dot[i7]]; ty[i7] = st.y[dot[i7]]; }
    var cdist = new Float64Array(D.N);
    // the travellers: every dot on or near the canvas, or (travelN) the first travelN - N of them by their R2 rank
    var pick = [];
    for (var n1 = 0; n1 < D.N; n1++) { if (dot2pt[n1] >= 0 || !(st.af[n1] > 0)) continue; var qx = st.x[n1], qy = st.y[n1];
      if (qx < -mg || qy < -mg || qx > ctx.w + mg || qy > ctx.h + mg) continue; pick.push(n1); }
    var limited = travelN > 0 && pick.length > travelN - N;
    if (limited) { var g1 = 0.7548776662466927, g2 = 0.5698402909980532, rk = {};   // the plastic number's R2 sequence
      pick.forEach(function (m) { var i = m % D.NU, j = Math.floor(m / D.NU), v = (0.5 + g1 * i + g2 * j) % 1; rk[m] = v; });
      pick.sort(function (a, b) { return rk[a] - rk[b] || a - b; }); pick = pick.slice(0, Math.max(0, travelN - N)); }
    for (var pq = 0; pq < pick.length; pq++) {
      var n2 = pick[pq], bx = st.x[n2], by = st.y[n2];
      var best = Infinity, bi = 0; for (var k = 0; k < N; k++) { var ex = tx[k] - bx, ey = ty[k] - by, d2 = ex * ex + ey * ey; if (d2 < best) { best = d2; bi = k; } }
      src[n2] = bi; nt++;
      var sp = points[bi]; cdist[n2] = way === 'concealed' ? Math.hypot(bx - sp.x, by - sp.y) : Math.sqrt(best); cref = Math.max(cref, cdist[n2]); }
    for (var n3 = 0; n3 < D.N; n3++) { var s = src[n3]; if (s < 0) continue; var r = rnd(), f = Math.sqrt(cdist[n3] / cref);
      if (calm) { te[n3] = start; dur[n3] = C.FADE; }
      else if (way === 'concealed') { te[n3] = start + (t0[s] - start) * r; dur[n3] = A.C_DMIN + (A.C_DMAX - A.C_DMIN) * f; }
      else { te[n3] = t0[s] + du[s] * (A.E0 + (A.E1 - A.E0) * r); dur[n3] = A.S_DMIN + (A.S_DMAX - A.S_DMIN) * f; }
      end = Math.max(end, te[n3] + dur[n3]); }
    return { N: N, points: points, start: start, end: calm ? start + C.FADE : end, dot: dot, dot2pt: dot2pt, t0: t0, du: du, sign: sign, calm: calm, holes: 0, pool: M, w: ctx.w, h: ctx.h,
      assemble: true, way: way, src: src, te: te, dur: dur, land: land, travelling: nt, limited: limited };
  }
  // a point's drawn position at time tq, its dot's place taken from st (the state now): the flight of pointsAt
  function pointPos(P, i, tq, st, out) {
    var p = P.points[i], n = P.dot[i], vx = p.vx || 0, vy = p.vy || 0, u = (tq - P.t0[i]) / P.du[i];
    var tl = Math.min(tq, P.t0[i]) - P.start, sx = p.x + vx * tl, sy = p.y + vy * tl;
    if (P.calm || u <= 0) { out[0] = P.calm ? p.x : sx; out[1] = P.calm ? p.y : sy; out[2] = p.r; return out; }
    if (u >= 1) { out[0] = st.x[n]; out[1] = st.y[n]; out[2] = st.r[n]; return out; }
    var A = WAVES.ABSORB, u3 = u * u * u, H5 = u3 * (10 - 15 * u + 6 * u * u), H1 = u - u3 * (6 - 8 * u + 3 * u * u);
    var tx = st.x[n], ty = st.y[n], dx = tx - sx, dy = ty - sy, L = Math.hypot(dx, dy) || 1, cu = Math.min(A.CURL_MAX, A.CURL * L) * Math.sin(Math.PI * H5) * P.sign[i];
    out[0] = sx * (1 - H5) + vx * P.du[i] * H1 + tx * H5 - dy / L * cu; out[1] = sy * (1 - H5) + vy * P.du[i] * H1 + ty * H5 + dx / L * cu;
    out[2] = p.r + (st.r[n] - p.r) * _ss(A.TAKE0, A.TAKE1, u); return out;
  }
  // the travelling dots at ab.ts, written over the state: before leaving, not drawn (hidden under / inside the point);
  // in flight, from the point's position at its leaving time to its own place, easing, taking its opacity and size; landed:
  // the dot itself.  A dot that does not travel is shown from the end.  With motion off: a cross-fade in place.
  function travel(P, ab, st) {
    var A = WAVES.WAYS, ts = ab.ts, o = [0, 0, 0], D_N = st.N;
    var past = ts >= P.end;
    for (var n = 0; n < D_N; n++) {
      if (P.dot2pt[n] >= 0) continue;
      var s = P.src[n];
      if (s < 0) { if (P.limited) st.a[n] *= ab.rest; else if (!past) st.a[n] = 0; continue; }
      var u = (ts - P.te[n]) / P.dur[n];
      if (u >= 1) continue;
      if (u <= 0) { st.a[n] = 0; continue; }
      if (P.calm) { st.a[n] *= u * u * (3 - 2 * u); continue; }
      pointPos(P, s, P.te[n], st, o);
      var u3 = u * u * u, H5 = u3 * (10 - 15 * u + 6 * u * u), k = _ss(0, A.RAMP, u);
      st.x[n] = o[0] + (st.x[n] - o[0]) * H5; st.y[n] = o[1] + (st.y[n] - o[1]) * H5; st.r[n] = o[2] + (st.r[n] - o[2]) * k; st.a[n] *= k;
    }
  }
  // the absorption at sequence time ts: s (the quiet region's strength), e (each point's progress: 0 before its
  // start, 1 landed)
  // rest (D-282): the share of the dots that do not travel, 0..1 (default: a smoothstep over REST s from the end)
  function absorbAt(plan, ts, rest) {
    var A = WAVES.ABSORB, e = new Float64Array(plan.N);
    for (var i = 0; i < plan.N; i++) { var u = (ts - plan.t0[i]) / plan.du[i]; e[i] = u <= 0 ? 0 : u >= 1 ? 1 : plan.calm ? _ss(0, 1, u) : u; }
    var s = ts <= plan.start ? 1 : ts >= plan.end ? 0 : 1 - _ss(plan.start + A.CLOSE0 * (plan.end - plan.start), plan.end, ts);
    var rs = rest != null ? rest : _ss(plan.end, plan.end + WAVES.REST, ts);
    return { plan: plan, s: s, e: e, ts: ts, rest: rs };
  }
  function _mix(a, b, u) { return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u]; }
  // the flying points at ts: [{i, x, y, r, rgb, alpha}] (those not landed; before their start, those still at the
  // logo's place, drifting with their own velocity).  st: the state at ts, colours: the table.
  function pointsAt(ab, st, colours) {
    var P = ab.plan, A = WAVES.ABSORB, out = [], ts = ab.ts;
    if (ts < P.start) return out;
    for (var i = 0; i < P.N; i++) {
      var u = ab.e[i]; if (u >= 1) continue;
      var p = P.points[i], n = P.dot[i], vx = p.vx || 0, vy = p.vy || 0, c0 = p.rgb || (p.rgb = hexRgb(p.color || '#888888')), c1 = hexRgb(colours[ab.D_cs[n]]);
      if (P.calm) { out.push({ i: i, x: p.x, y: p.y, r: p.r, rgb: c0, alpha: p.alpha * (1 - u) }); continue; }
      var tl = Math.min(ts, P.t0[i]) - P.start, sx = p.x + vx * tl, sy = p.y + vy * tl;     // drifting until it leaves
      var uu = u, u3 = uu * uu * uu, H5 = u3 * (10 - 15 * uu + 6 * uu * uu), H1 = uu - u3 * (6 - 8 * uu + 3 * uu * uu);
      var tx = st.x[n], ty = st.y[n], dx = tx - sx, dy = ty - sy, L = Math.hypot(dx, dy) || 1;
      var cu = Math.min(A.CURL_MAX, A.CURL * L) * Math.sin(Math.PI * H5) * P.sign[i];                 // the curl, across the path
      var x = sx * (1 - H5) + vx * P.du[i] * H1 + tx * H5 - dy / L * cu, y = sy * (1 - H5) + vy * P.du[i] * H1 + ty * H5 + dx / L * cu;
      var k = _ss(A.TAKE0, A.TAKE1, u);                                                                 // it takes the dot's look
      out.push({ i: i, x: x, y: y, r: p.r + (st.r[n] - p.r) * k, rgb: _mix(c0, c1, k), alpha: p.alpha + (st.ad[n] - p.alpha) * k });
    }
    return out;
  }
  function drawPoints(ctx, pts) {
    for (var i = 0; i < pts.length; i++) { var q = pts[i]; if (!(q.alpha > 0.004)) continue;
      ctx.globalAlpha = Math.min(1, q.alpha); ctx.fillStyle = 'rgb(' + Math.round(q.rgb[0]) + ',' + Math.round(q.rgb[1]) + ',' + Math.round(q.rgb[2]) + ')';
      ctx.beginPath(); ctx.arc(q.x, q.y, Math.max(0.3, q.r), 0, 6.283185307179586); ctx.fill(); }
    ctx.globalAlpha = 1;
  }

  // ------------------------------------------------------------------ focus (stage 3): blur and veil of the whole background
  // the focus at ts from a transition { b0, v0, b1, v1, t0, dur }: minimum-jerk between the two
  function focusAt(F, ts) { if (!F) return { blur: 0, veil: 0, u: 1 }; var u = F.dur > 0 ? _mj((ts - F.t0) / F.dur) : ts >= F.t0 ? 1 : 0;
    return { blur: F.b0 + (F.b1 - F.b0) * u, veil: F.v0 + (F.v1 - F.v0) * u, u: u }; }
  // the front page's focus for a ground (V18.5): FOCUS.light or FOCUS.dark, the blur scaled with the canvas's width
  function focusFor(light, w) { var f = light ? WAVES.FOCUS.light : WAVES.FOCUS.dark; return { blur: f.blur * (w || 1440) / 1440, veil: f.veil }; }

  // ------------------------------------------------------------------ what is behind a rectangle (for the checks)
  // the relative luminance (WCAG) of the drawn picture behind rect {x, y, w, h} (css px) at sequence time t,
  // rasterised at 1 px with each dot's disc coverage, composited over the ground in the drawing's order, blurred and
  // veiled as given (spec.blur [css px], spec.veil; default: version C's blur, no veil); text (optional '#rrggbb'):
  // the lowest contrast ratio of that colour against the pixels behind the rectangle
  function behind(spec, rect, t, text) {
    var T = tableFor(spec.palette, spec.ground || 'page', spec.version || 'A'), G = gridOf(spec.w, spec.h), D = spec.D && spec.D.NU === G.NU && spec.D.NV === G.NV ? spec.D : init(G);
    var tw = spec.motion === false ? WAVES.T_STILL : t;
    var st = state(D, tw, spec.w, spec.h, spec.quiet, spec.fade, null, null), NA = WAVES.NA, sg = spec.blur != null ? spec.blur : blurPx(spec.version || 'C', spec.w), pad = 4 + Math.ceil(3 * sg);
    var x0 = Math.floor(rect.x) - pad, y0 = Math.floor(rect.y) - pad, W = Math.ceil(rect.w) + 2 * pad, H = Math.ceil(rect.h) + 2 * pad;
    var lin = function (c) { c = c / 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    var g = hexRgb(T.ground.hex), buf = new Float64Array(W * H * 3);
    for (var p = 0; p < W * H; p++) { buf[3 * p] = g[0]; buf[3 * p + 1] = g[1]; buf[3 * p + 2] = g[2]; }
    var items = [];
    for (var n = 0; n < D.N; n++) { var a = st.a[n]; if (!(a > 0.5 / NA)) continue; var r = st.r[n];
      if (st.x[n] + r < x0 || st.x[n] - r > x0 + W || st.y[n] + r < y0 || st.y[n] - r > y0 + H) continue;
      var lv = Math.min(NA, Math.round(a * NA)); items.push([D.cs[n] * NA + lv - 1, n, lv / NA]); }
    items.sort(function (A2, B) { return A2[0] - B[0] || A2[1] - B[1]; });
    items.forEach(function (it) { var n = it[1], c = hexRgb(T.tab.colours[D.cs[n]]), r = st.r[n], cx = st.x[n] - x0, cy = st.y[n] - y0;
      for (var yy = Math.max(0, Math.floor(cy - r - 1)); yy < Math.min(H, Math.ceil(cy + r + 1)); yy++)
        for (var xx = Math.max(0, Math.floor(cx - r - 1)); xx < Math.min(W, Math.ceil(cx + r + 1)); xx++) {
          var cov = Math.min(1, Math.max(0, r + 0.5 - Math.hypot(xx + 0.5 - cx, yy + 0.5 - cy))) * it[2]; if (cov <= 0) continue;
          var o = 3 * (yy * W + xx); buf[o] += (c[0] - buf[o]) * cov; buf[o + 1] += (c[1] - buf[o + 1]) * cov; buf[o + 2] += (c[2] - buf[o + 2]) * cov; } });
    var veil = spec.veil || 0;
    if (veil > 0) for (var p2 = 0; p2 < W * H; p2++) for (var ch0 = 0; ch0 < 3; ch0++) buf[3 * p2 + ch0] += (g[ch0] - buf[3 * p2 + ch0]) * veil;
    if (sg > 0) {                                                    // separable gaussian, as the css blur (sigma = px)
      var R = Math.ceil(3 * sg), ker = [], ks = 0; for (var d = -R; d <= R; d++) { var v = Math.exp(-d * d / (2 * sg * sg)); ker.push(v); ks += v; }
      ker = ker.map(function (v) { return v / ks; });
      for (var pass = 0; pass < 2; pass++) { var tmp = new Float64Array(buf.length);
        for (var yy2 = 0; yy2 < H; yy2++) for (var xx2 = 0; xx2 < W; xx2++) for (var ch = 0; ch < 3; ch++) { var acc = 0;
          for (var d2 = -R; d2 <= R; d2++) { var X = pass ? xx2 : Math.min(W - 1, Math.max(0, xx2 + d2)), Y = pass ? Math.min(H - 1, Math.max(0, yy2 + d2)) : yy2; acc += ker[d2 + R] * buf[3 * (Y * W + X) + ch]; }
          tmp[3 * (yy2 * W + xx2) + ch] = acc; }
        buf = tmp; }
    }
    var L = function (r, g2, b) { return 0.2126 * lin(r) + 0.7152 * lin(g2) + 0.0722 * lin(b); };
    var sum = 0, mn = 1, mx = 0, cnt = 0, worst = Infinity, tl = text ? (function () { var c = hexRgb(text); return L(c[0], c[1], c[2]); })() : null;
    for (var yy3 = pad; yy3 < H - pad; yy3++) for (var xx3 = pad; xx3 < W - pad; xx3++) { var o3 = 3 * (yy3 * W + xx3), l = L(buf[o3], buf[o3 + 1], buf[o3 + 2]);
      sum += l; cnt++; if (l < mn) mn = l; if (l > mx) mx = l;
      if (tl != null) { var cr = (Math.max(l, tl) + 0.05) / (Math.min(l, tl) + 0.05); if (cr < worst) worst = cr; } }
    var gl = L(g[0], g[1], g[2]);
    return { mean: sum / cnt, min: mn, max: mx, ground: gl, worstRatio: tl != null ? worst : null,
      groundRatio: tl != null ? (Math.max(gl, tl) + 0.05) / (Math.min(gl, tl) + 0.05) : null };
  }

  // ------------------------------------------------------------------ mounting on a canvas
  // opts: palette (name in Waves.palettes), ground 'page' | 'dark', version 'A' | 'B' (colours; 'C' = A's colours with
  // version C's blur as the initial focus), quiet [{x, y, r}] (the logo's region, stage 1), motion (default true;
  // prefers-reduced-motion also stills it), fade [css px, default 0], clock (function -> the sequence's seconds;
  // default the wall clock), at (seconds: pins the sequence clock), focus {blur, veil} (initial; default sharp)
  function mount(canvas, opts) {
    opts = opts || {};
    var o = { palette: opts.palette || 'forest', ground: opts.ground || 'page', version: opts.version || 'A', quiet: opts.quiet || [],
      motion: opts.motion !== false, fade: opts.fade == null ? 0 : +opts.fade, at: typeof opts.at === 'number' ? opts.at : null,
      clock: typeof opts.clock === 'function' ? opts.clock : null, hidden: !!opts.hidden };
    var col = o.version === 'B' ? 'B' : 'A';
    var f0 = opts.focus || { blur: o.version === 'C' ? WAVES.V.C_BLUR : 0, veil: 0 };
    var F = { b0: f0.blur, v0: f0.veil || 0, b1: f0.blur, v1: f0.veil || 0, t0: -1e18, dur: 0 };
    var D = null, buf = null, T = tableFor(o.palette, o.ground, col), on = true, paused = false, raf = null, last = null, dirty = true, perf = [];
    var lores = false, plan = null, planArgs = null, resolvers = [], offc = null, lastBlur = null, lastKey = null;
    var win = typeof window !== 'undefined' ? window : null, doc = typeof document !== 'undefined' ? document : null;
    var rq = win && win.requestAnimationFrame ? win.requestAnimationFrame.bind(win) : null, cq = win && win.cancelAnimationFrame ? win.cancelAnimationFrame.bind(win) : null;
    var size = function () { return { w: canvas.clientWidth || canvas.width || 1, h: canvas.clientHeight || canvas.height || 1 }; };
    var calm = function () { return !o.motion || !!(win && win.matchMedia && win.matchMedia('(prefers-reduced-motion: reduce)').matches); };
    var seq = function () { return o.at != null ? o.at : o.clock ? o.clock() : Date.now() / 1000; };
    var grid = function (s) { var G = gridOf(s.w, s.h); if (!D || D.NU !== G.NU || D.NV !== G.NV) { D = init(G); buf = null; } return D; };
    // zones given with holes: n are calibrated for this canvas (once per size and zone)
    var zones = function (s) { var key = s.w + 'x' + s.h + JSON.stringify(o.quiet);
      if (key !== zones.key) { zones.key = key; zones.val = o.quiet.map(function (z) { return z.holes ? calibrate(z, D, WAVES.ABSORB.T_CAL, s.w, s.h, z.holes) : z; }); }
      return zones.val; };
    var replan = function () { if (!planArgs) return; var s = size(); grid(s);
      plan = (planArgs.assemble ? planAssemble : planAbsorb)(planArgs.points, planArgs.start, { D: D, w: s.w, h: s.h, quiet: zones(s), fade: o.fade }, calm(), planArgs.assemble, planArgs.travel); plan.calmKey = calm(); };
    // the picture at ts: dots (with the quiet region and the absorption), flying points, veil; returns the parts
    var scene = function (ctx, s, ts, fc) {
      if (plan && (plan.w !== s.w || plan.h !== s.h || plan.calmKey !== calm())) replan();
      var tw = calm() ? WAVES.T_STILL : ts, ab = plan ? absorbAt(plan, ts, plan.limited && F.t0 >= plan.start ? focusAt(F, ts).u : null) : null;
      if (ab) ab.D_cs = D.cs;
      buf = state(D, tw, s.w, s.h, zones(s), o.fade, buf, ab, o.hidden && !plan);
      var fills = draw(ctx, D, buf, T.tab.colours, s.w, s.h, lores);
      if (ab) drawPoints(ctx, pointsAt(ab, buf, T.tab.colours));
      if (fc.veil > 0) { ctx.globalAlpha = fc.veil; ctx.fillStyle = T.ground.hex; ctx.fillRect(0, 0, s.w, s.h); ctx.globalAlpha = 1; }
      return fills;
    };
    var frame = function () {
      var t0 = typeof performance !== 'undefined' ? performance.now() : 0, s = size(), dpr = (win && win.devicePixelRatio) || 1;
      // under a blur of LORES_BLUR css px or more the backing store is drawn at LORES of the resolution: the blur hides it
      var fc0 = focusAt(F, seq()); lores = fc0.blur * s.w / 1440 >= WAVES.LORES_BLUR; if (lores) dpr *= WAVES.LORES;
      var Wd = Math.round(s.w * dpr), Hd = Math.round(s.h * dpr);
      if (canvas.width !== Wd || canvas.height !== Hd) { canvas.width = Wd; canvas.height = Hd; }
      grid(s);
      var ctx = canvas.getContext && canvas.getContext('2d'); if (!ctx) return;
      var ts = seq(), fc = focusAt(F, ts), cross = calm() && fc.u > 0 && fc.u < 1 && F.b0 !== F.b1;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, s.w, s.h);
      if (!cross) {
        var b = fc.blur * s.w / 1440, css = b > 0.01 ? 'blur(' + b.toFixed(2) + 'px)' : 'none';
        if (css !== lastBlur && canvas.style) { canvas.style.filter = css; lastBlur = css; }
        h.fills = scene(ctx, s, ts, fc);
      } else {
        // motion off: the rack of focus as a cross-fade of the still picture under its two blurs (one canvas)
        if (canvas.style && lastBlur !== 'none') { canvas.style.filter = 'none'; lastBlur = 'none'; }
        if (!offc && doc && doc.createElement) offc = doc.createElement('canvas');
        if (offc) { offc.width = Wd; offc.height = Hd; var oc = offc.getContext('2d'); oc.setTransform(dpr, 0, 0, dpr, 0, 0); oc.clearRect(0, 0, s.w, s.h);
          h.fills = scene(oc, s, ts, { veil: 0 });
          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.filter = F.b0 > 0.01 ? 'blur(' + (F.b0 * s.w / 1440 * dpr).toFixed(2) + 'px)' : 'none'; ctx.globalAlpha = 1 - fc.u; ctx.drawImage(offc, 0, 0);
          ctx.globalCompositeOperation = 'lighter';
          ctx.filter = F.b1 > 0.01 ? 'blur(' + (F.b1 * s.w / 1440 * dpr).toFixed(2) + 'px)' : 'none'; ctx.globalAlpha = fc.u; ctx.drawImage(offc, 0, 0);
          ctx.globalCompositeOperation = 'source-over'; ctx.filter = 'none'; ctx.globalAlpha = 1; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
          if (fc.veil > 0) { ctx.globalAlpha = fc.veil; ctx.fillStyle = T.ground.hex; ctx.fillRect(0, 0, s.w, s.h); ctx.globalAlpha = 1; } }
      }
      h.t = ts; dirty = false; lastKey = key(ts);
      if (plan && ts >= plan.end && resolvers.length) { var rs = resolvers; resolvers = []; rs.forEach(function (f) { f(plan); }); }
      if (typeof performance !== 'undefined') { perf.push(performance.now() - t0); if (perf.length > 600) perf.shift(); }
    };
    // does the picture change with time now?  (still: motion off and no transition running, or a pinned clock)
    var key = function (ts) { var busy = (plan && ts >= plan.start - 0.05 && ts <= plan.end + 0.05) || (ts >= F.t0 && ts <= F.t0 + F.dur + 0.05);
      return busy ? 'busy' : 'still'; };
    var tick = function (now) {
      raf = null; if (!on) return;
      if (doc && doc.hidden) return;                                   // resumed by visibilitychange
      var ts = seq(), moving = !calm() && o.at == null, busy = o.at == null && key(ts) === 'busy';
      var fps = lores && !busy ? WAVES.FPS_BLURRED : WAVES.FPS;           // under the front page's blur the slow waves need fewer frames
      if (!paused && (dirty || ((moving || busy) && (last == null || now - last >= 1000 / fps - 2)) || (lastKey === 'busy' && key(ts) === 'still'))) { last = now; frame(); }
      else if (paused && dirty) frame();
      raf = rq(tick);
    };
    var vis = function () { if (doc && !doc.hidden && on && !raf && rq) raf = rq(tick); };
    if (doc && doc.addEventListener) doc.addEventListener('visibilitychange', vis);
    var redraw = function () { dirty = true; if (!rq) frame(); };
    var h = {
      setPalette: function (name, ground) { o.palette = name; if (ground) o.ground = ground; T = tableFor(o.palette, o.ground, col); redraw(); },
      setVersion: function (v) { o.version = v; col = v === 'B' ? 'B' : 'A'; T = tableFor(o.palette, o.ground, col); redraw(); },
      setMotion: function (m) { o.motion = !!m; redraw(); },
      setQuiet: function (q) { q = q || []; if (JSON.stringify(q) === JSON.stringify(o.quiet)) return; o.quiet = q; if (planArgs) replan(); redraw(); },
      resize: function () { if (planArgs) replan(); redraw(); },
      pause: function (p) { paused = !!p; },                                  // a window covers the waves whole: no redraws
      setTime: function (at) { o.at = typeof at === 'number' ? at : null; redraw(); },
      setClock: function (fn) { o.clock = typeof fn === 'function' ? fn : null; redraw(); },
      // the rack of focus: to blurPx (css px at a 1440 px wide canvas, scaled with the width) and veil (0..1, the
      // page's ground over the waves) over ms, from start (sequence s; default now).  setFocus(Waves.focusFor(..)) too.
      setFocus: function (blurPx, veil, ms, start) {
        if (blurPx && typeof blurPx === 'object') { start = ms; ms = veil; veil = blurPx.veil; blurPx = blurPx.blur; }
        var ts = start != null ? start : seq(), cur = focusAt(F, ts);
        F = { b0: cur.blur, v0: cur.veil, b1: +blurPx || 0, v1: +veil || 0, t0: ts, dur: (ms || 0) / 1000 }; redraw(); },
      focus: function (ts) { return focusAt(F, ts == null ? seq() : ts); },
      // the absorption: the logo's points become dots of the wave; resolves when the last has landed
      absorb: function (points, aopts) { aopts = aopts || {}; var pts = (points || []).map(function (p) { return Object.assign({}, p); }), st0 = aopts.start != null ? aopts.start : seq();
        var asm = aopts.assemble === 'concealed' || aopts.assemble === 'source' ? aopts.assemble : !!aopts.assemble, same = plan && planArgs && planArgs.start === st0 && planArgs.assemble === asm && (planArgs.travel || 0) === (aopts.travel === 0 ? 0 : asm === 'source' || asm === 'concealed' ? (aopts.travel || WAVES.TRAVEL_DEFAULT) : 0) && planArgs.points.length === pts.length && planArgs.points.every(function (q, i) { return q.x === pts[i].x && q.y === pts[i].y && q.r === pts[i].r; });
        if (same) { pts.forEach(function (q, i) { var pp = plan.points[i]; pp.color = q.color; pp.alpha = q.alpha; pp.rgb = null; }); }   // colours only: no new assignment
        else { planArgs = { points: pts, start: st0, assemble: asm, travel: aopts.travel === 0 ? 0 : asm === 'source' || asm === 'concealed' ? (aopts.travel || WAVES.TRAVEL_DEFAULT) : 0 }; replan(); }
        redraw(); var pl = plan; return new Promise(function (res) { if (seq() >= pl.end && o.at != null) res(pl); else resolvers.push(res); }); },
      plan: function () { return plan; },
      draw: frame,
      contrast: function (rect, t, text) { var s = size(), ts = t == null ? seq() : t, fc = focusAt(F, ts);
        return behind({ palette: o.palette, ground: o.ground, version: col, w: s.w, h: s.h, quiet: plan && ts >= plan.end ? [] : zones(s), fade: o.fade, D: D, blur: fc.blur * s.w / 1440, veil: fc.veil, motion: !calm() }, rect, ts, text); },
      perf: function () { var p = perf.slice().sort(function (a, b) { return a - b; }); return { n: p.length, median: p[p.length >> 1], p95: p[Math.floor(p.length * 0.95)], max: p[p.length - 1] }; },
      resetPerf: function () { perf = []; },
      options: function () { return o; },
      destroy: function () { on = false; if (raf && cq) cq(raf); raf = null; if (doc && doc.removeEventListener) doc.removeEventListener('visibilitychange', vis); }
    };
    if (rq) raf = rq(tick); else frame();
    return h;
  }

  var api = { WAVES: WAVES, palettes: null, mount: mount, behind: behind, init: init, gridOf: gridOf, state: state, draw: draw, blurPx: blurPx,
    logoQuiet: logoQuiet, calibrate: calibrate, quietParts: quietParts, planAbsorb: planAbsorb, planAssemble: planAssemble, planWay: planWay, pointPos: pointPos, travel: travel, absorbAt: absorbAt, pointsAt: pointsAt, focusAt: focusAt, focusFor: focusFor, hungarian: hungarian, quietFactor: quietFactor,
    colourTable: colourTable, groundOf: groundOf, gradientAnchors: gradientAnchors, gradientLch: gradientLch, maxChroma: maxChroma,
    RAMP_ORDER: RAMP_ORDER, hexLch: hexLch, hexRgb: hexRgb, rgbHex: rgbHex, lchRgb: lchRgb, hueArc: hueArc };
  return api;
})();
if (typeof module !== 'undefined') module.exports = Waves;
