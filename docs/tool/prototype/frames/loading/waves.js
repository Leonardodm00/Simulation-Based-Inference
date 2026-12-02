// waves.js -- the dotted waves (contract V17 amended and V16.7, D-242 and D-247): sheets of small round dots on a
// parametric surface, displaced by a few long travelling waves, seen in perspective, coloured by a gradient through
// the palette's three ramps in OKLCH, moving slowly.  A plain script that defines ONE global, `Waves`; another
// frame's generator inlines it (gen_loading.py: waves_script() returns it with the palettes attached).
//
//   var h = Waves.mount(canvas, { palette: 'forest', ground: 'page', version: 'C', motion: true, fade: 80,
//                                 quiet: [{ x: 200, y: 160, r: 60 }, ...] });     // css px of the canvas
//   h.setPalette('rose'); h.setMotion(false); h.setQuiet([...]); h.resize(); h.pause(true); h.destroy();
//   h.contrast({ x, y, w, h }, t, '#0F4454')  -> { mean, min, max, worstRatio }   (luminance behind a rectangle)
//
// The picture at time t is a function of t and of the canvas's size alone (the same seed, the same phases, the wall
// clock): quiet zones only dim and thin dots, they never move one.  Version C (the deliverable) is the colours of A
// under a blur of the canvas (its own css filter); A and B stay for comparison.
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
    QUIET: { ROUT: 1.6, DIM: 0.06, KEEP: 0.20, SOFT: 0.25 },
    S_U: 0.55,                 // the gradient runs along the sheet's length (u) and across it (v)
    S_IN: 0.12,                // the gradient spans the sheet inside this margin (the border fades anyway)
    NB: 40,                    // colour steps of the gradient (a dot's colour is fixed: its step along the sheet)
    NA: 16,                    // opacity levels in the batched drawing
    T_STILL: 1234.0,           // the still frame (motion off, prefers-reduced-motion) [s]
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
  function gradientAnchors(pal, LT, name) {
    return RAMP_ORDER[name].map(function (r) {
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
  // the fixed attributes of the dots: colour step, key (for the thinning), the sheet's own border; the rows' phases
  function gridOf(w, h) { var B = WAVES.BAND; return w >= B.ASPECT * h ? { NU: B.NU, NV: B.NV, SCALE: B.SCALE, band: true } : { NU: WAVES.NU, NV: WAVES.NV, SCALE: WAVES.SCALE, band: false }; }
  // grid: gridOf(w, h) (default: the screen-like grid)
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
  // positions, radii and opacities at time t on a w x h css-px canvas; quiet = [{x, y, r}] (css px) or null; fade =
  // the soft margin on every side [css px].  out (optional) is reused.  Version-independent.
  // The phase of wave k at dot (i, j) is Pu_k(i) + Pv_k(j): Pu = kx X + kz bend(X) - omega t (per column), Pv = kz Z0
  // (per row, fixed); sin(Pu + Pv) = sin Pu cos Pv + cos Pu sin Pv, so a frame needs 2 K NU sines, not K N.
  function state(D, t, w, h, quiet, fade, out) {
    var W = WAVES, N = D.N, NU = D.NU, NV = D.NV, K = W.K.length, TAU = 2 * Math.PI, ph = TAU * (((t % W.TW) + W.TW) % W.TW) / W.TW;
    out = out || { x: new Float64Array(N), y: new Float64Array(N), r: new Float64Array(N), a: new Float64Array(N), N: N };
    var amp = [], om = [];
    for (var k0 = 0; k0 < K; k0++) { var wk = W.K[k0]; amp.push(wk.A * (1 + wk.e * Math.sin(wk.m * ph + wk.q))); om.push(wk.n * ph - wk.p); }
    var bend = W.BEND, bph = bend.nb * ph + bend.pb, cE = Math.cos(W.E), sE = Math.sin(W.E);
    var roll = W.ROLL * Math.min(1, W.ROLL_ASPECT * h / Math.max(1, w)), cR = Math.cos(roll), sR = Math.sin(roll);
    var diag = Math.hypot(w, h), unit = D.SCALE * 0.5 * diag, sz = diag / W.REF_DIAG;
    var ox = w / 2 + W.SWAY.ax * sz * Math.sin(W.SWAY.n * ph), oy = h / 2 + W.SWAY.ay * sz * Math.sin(W.SWAY.n * ph + 1.9);
    var zmin = -0.5 * W.LZ * cE, zmax = 0.5 * W.LZ * cE, izr = 1 / (zmax - zmin), Q = W.QUIET;
    var sum = new Float64Array(NU * K), cum = new Float64Array(NU * K), bz = new Float64Array(NU), xs = new Float64Array(NU);
    for (var i1 = 0; i1 < NU; i1++) { var X1 = (i1 / (NU - 1) - 0.5) * W.LX; xs[i1] = X1; bz[i1] = bend.B * Math.sin(bend.kb * X1 + bph);
      for (var k2 = 0; k2 < K; k2++) { var P = W.K[k2].kx * X1 + W.K[k2].kz * bz[i1] - om[k2]; sum[i1 * K + k2] = amp[k2] * Math.sin(P); cum[i1 * K + k2] = amp[k2] * Math.cos(P); } }
    var R0 = W.R0 * sz, A0 = W.A0, DD = W.DEPTH_DIM, DS = W.DEPTH_SHRINK, F = W.F, pvs = D.pvs, pvc = D.pvc;
    var qz = quiet || [], nq = qz.length, fd = fade > 0 ? fade : 0;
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
        if (nq && a > 0) {
          var qmin = 1;
          for (var z = 0; z < nq; z++) { var Z1 = qz[z], dx = sx - Z1.x, dy = sy - Z1.y, ro = Z1.r * Q.ROUT;
            if (dx > ro || dx < -ro || dy > ro || dy < -ro) continue;
            var d2 = dx * dx + dy * dy; if (d2 >= ro * ro) continue;
            var qu = (Math.sqrt(d2) - Z1.r) / (ro - Z1.r); qu = qu < 0 ? 0 : qu > 1 ? 1 : qu; var qq = qu * qu * (3 - 2 * qu);
            if (qq < qmin) qmin = qq; }
          if (qmin < 1) { var keep = Q.KEEP + (1 - Q.KEEP) * qmin;
            a *= (Q.DIM + (1 - Q.DIM) * qmin) * _ss(D.key[n] - Q.SOFT, D.key[n], keep); }
        }
        out.a[n] = a;
      }
    }
    return out;
  }
  // draws the state on ctx (css px; the caller has set the dpr transform): opacity quantised to NA levels, one path
  // per (colour, opacity) bucket, the buckets filled in a fixed order.  Returns the number of fills.
  function draw(ctx, D, st, colours, w, h) {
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
      for (var i = s0; i < s1; i++) { var k = ord[i]; ctx.moveTo(st.x[k] + st.r[k], st.y[k]); ctx.arc(st.x[k], st.y[k], st.r[k], 0, 6.283185307179586); }
      ctx.fill(); fills++;
    }
    ctx.globalAlpha = 1;
    return fills;
  }
  function blurPx(version, w) { return version === 'C' ? WAVES.V.C_BLUR * w / 1440 : 0; }

  // ------------------------------------------------------------------ what is behind a rectangle (for the checks)
  // the relative luminance (WCAG) of the drawn picture behind rect {x, y, w, h} (css px) at time t, rasterised at
  // 1 px with each dot's disc coverage, composited over the ground in the drawing's order, blurred as version C is;
  // text (optional '#rrggbb'): the lowest contrast ratio of that colour against the pixels behind the rectangle
  function behind(spec, rect, t, text) {
    var T = tableFor(spec.palette, spec.ground || 'page', spec.version || 'C'), G = gridOf(spec.w, spec.h), D = spec.D && spec.D.NU === G.NU && spec.D.NV === G.NV ? spec.D : init(G);
    var st = state(D, t, spec.w, spec.h, spec.quiet, spec.fade, null), NA = WAVES.NA, pad = 4;
    var x0 = Math.floor(rect.x) - pad, y0 = Math.floor(rect.y) - pad, W = Math.ceil(rect.w) + 2 * pad, H = Math.ceil(rect.h) + 2 * pad;
    var lin = function (c) { c = c / 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    var g = hexRgb(T.ground.hex), buf = new Float64Array(W * H * 3);
    for (var p = 0; p < W * H; p++) { buf[3 * p] = g[0]; buf[3 * p + 1] = g[1]; buf[3 * p + 2] = g[2]; }
    var items = [];
    for (var n = 0; n < D.N; n++) { var a = st.a[n]; if (!(a > 0.5 / NA)) continue; var r = st.r[n];
      if (st.x[n] + r < x0 || st.x[n] - r > x0 + W || st.y[n] + r < y0 || st.y[n] - r > y0 + H) continue;
      var lv = Math.min(NA, Math.round(a * NA)); items.push([D.cs[n] * NA + lv - 1, n, lv / NA]); }
    items.sort(function (A, B) { return A[0] - B[0] || A[1] - B[1]; });
    items.forEach(function (it) { var n = it[1], c = hexRgb(T.tab.colours[D.cs[n]]), r = st.r[n], cx = st.x[n] - x0, cy = st.y[n] - y0;
      for (var yy = Math.max(0, Math.floor(cy - r - 1)); yy < Math.min(H, Math.ceil(cy + r + 1)); yy++)
        for (var xx = Math.max(0, Math.floor(cx - r - 1)); xx < Math.min(W, Math.ceil(cx + r + 1)); xx++) {
          var cov = Math.min(1, Math.max(0, r + 0.5 - Math.hypot(xx + 0.5 - cx, yy + 0.5 - cy))) * it[2]; if (cov <= 0) continue;
          var o = 3 * (yy * W + xx); buf[o] += (c[0] - buf[o]) * cov; buf[o + 1] += (c[1] - buf[o + 1]) * cov; buf[o + 2] += (c[2] - buf[o + 2]) * cov; } });
    var sg = blurPx(spec.version || 'C', spec.w);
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
  // opts: palette (name in Waves.palettes), ground 'page' | 'dark', version 'A' | 'B' | 'C' (default C), quiet
  // [{x, y, r}] in css px of the canvas, motion (default true; prefers-reduced-motion also stills it), fade [css px],
  // at (optional: seconds, freezes the clock)
  function mount(canvas, opts) {
    opts = opts || {};
    var o = { palette: opts.palette || 'forest', ground: opts.ground || 'page', version: opts.version || 'C', quiet: opts.quiet || [],
      motion: opts.motion !== false, fade: opts.fade == null ? 80 : +opts.fade, at: typeof opts.at === 'number' ? opts.at : null };
    var D = null, buf = null, T = tableFor(o.palette, o.ground, o.version), on = true, paused = false, raf = null, last = null, dirty = true, perf = [];
    var win = typeof window !== 'undefined' ? window : null, doc = typeof document !== 'undefined' ? document : null;
    var rq = win && win.requestAnimationFrame ? win.requestAnimationFrame.bind(win) : null, cq = win && win.cancelAnimationFrame ? win.cancelAnimationFrame.bind(win) : null;
    var size = function () { return { w: canvas.clientWidth || canvas.width || 1, h: canvas.clientHeight || canvas.height || 1 }; };
    var calm = function () { return !o.motion || !!(win && win.matchMedia && win.matchMedia('(prefers-reduced-motion: reduce)').matches); };
    var time = function () { return calm() ? WAVES.T_STILL : o.at != null ? o.at : (Date.now() / 1000) % WAVES.TW; };
    var styleBlur = function (w) { var b = blurPx(o.version, w); if (canvas.style) canvas.style.filter = b > 0 ? 'blur(' + b.toFixed(2) + 'px)' : 'none'; };
    var frame = function () {
      var t0 = typeof performance !== 'undefined' ? performance.now() : 0, s = size(), dpr = (win && win.devicePixelRatio) || 1;
      var Wd = Math.round(s.w * dpr), Hd = Math.round(s.h * dpr);
      if (canvas.width !== Wd || canvas.height !== Hd) { canvas.width = Wd; canvas.height = Hd; }
      styleBlur(s.w);
      var ctx = canvas.getContext && canvas.getContext('2d'); if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, s.w, s.h);
      var G = gridOf(s.w, s.h); if (!D || D.NU !== G.NU || D.NV !== G.NV) { D = init(G); buf = null; }
      buf = state(D, time(), s.w, s.h, o.quiet, o.fade, buf);
      h.fills = draw(ctx, D, buf, T.tab.colours, s.w, s.h); h.t = time(); dirty = false;
      if (typeof performance !== 'undefined') { perf.push(performance.now() - t0); if (perf.length > 300) perf.shift(); }
    };
    var tick = function (now) {
      raf = null; if (!on) return;
      if (doc && doc.hidden) return;                                   // resumed by visibilitychange
      var still = calm() || o.at != null || paused;
      if (still ? dirty && !paused : (last == null || now - last >= 1000 / WAVES.FPS - 2)) { last = now; frame(); }
      else if (paused && dirty) { frame(); }
      raf = rq(tick);
    };
    var vis = function () { if (doc && !doc.hidden && on && !raf && rq) raf = rq(tick); };
    if (doc && doc.addEventListener) doc.addEventListener('visibilitychange', vis);
    var h = {
      setPalette: function (name, ground) { o.palette = name; if (ground) o.ground = ground; T = tableFor(o.palette, o.ground, o.version); dirty = true; if (!rq) frame(); },
      setMotion: function (m) { o.motion = !!m; dirty = true; if (!rq) frame(); },
      setQuiet: function (q) { o.quiet = q || []; dirty = true; if (!rq) frame(); },
      resize: function () { dirty = true; if (!rq) frame(); },
      pause: function (p) { paused = !!p; },                                  // a window covers the waves: no redraws
      setTime: function (at) { o.at = typeof at === 'number' ? at : null; dirty = true; if (!rq) frame(); },
      draw: frame,
      contrast: function (rect, t, text) { var s = size(); return behind({ palette: o.palette, ground: o.ground, version: o.version, w: s.w, h: s.h, quiet: o.quiet, fade: o.fade, D: D }, rect, t == null ? time() : t, text); },
      perf: function () { var p = perf.slice().sort(function (a, b) { return a - b; }); return { n: p.length, median: p[p.length >> 1], p95: p[Math.floor(p.length * 0.95)], max: p[p.length - 1] }; },
      options: function () { return o; },
      destroy: function () { on = false; if (raf && cq) cq(raf); raf = null; if (doc && doc.removeEventListener) doc.removeEventListener('visibilitychange', vis); }
    };
    if (rq) raf = rq(tick); else frame();
    return h;
  }

  var api = { WAVES: WAVES, palettes: null, mount: mount, behind: behind, init: init, gridOf: gridOf, state: state, draw: draw, blurPx: blurPx,
    colourTable: colourTable, groundOf: groundOf, gradientAnchors: gradientAnchors, gradientLch: gradientLch, maxChroma: maxChroma,
    RAMP_ORDER: RAMP_ORDER, hexLch: hexLch, hexRgb: hexRgb, rgbHex: rgbHex, lchRgb: lchRgb, hueArc: hueArc };
  return api;
})();
if (typeof module !== 'undefined') module.exports = Waves;
