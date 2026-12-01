/* draw.js -- the panels' drawings of the two working layouts (specs/SPEC.md, block 72).
 *
 * A classic script: it defines window.SbiDraw (no import, no export, no request to any host, no library).
 * PORT of the approved prototypes' drawing code: docs/tool/prototype/frames/analysis/an_draw.js (analysisDraw)
 * and docs/tool/prototype/frames/bench/bench_draw.js (benchDraw), with the rules of
 * docs/tool/prototype/frames/shared/CONTRACT.md (the sections of D-221, D-223 and their rounds 3, 4, 6, 7, a
 * later section overriding an earlier one) and docs/tool/prototype/PRESENTATION_RULES.md (P1-P9).
 *
 * Every drawing function is f(ctx, rect, data, opt):
 *   ctx   a 2-D canvas context, in CSS pixels (the page applies the device pixel ratio);
 *   rect  {x, y, w, h}, the part of the canvas the drawing fills (it paints the palette's surface there);
 *   data  what the server returns (blocks 67, 68 and 70) as block 51's api.js decodes it: arrays of more than
 *         64 values are typed arrays with .shape (C order), smaller ones nested lists with null for NaN;
 *         dictionaries keyed by electrode id have string keys;
 *   opt   opt.colors the palette's values (block 51's prop `colors`: palettes.json's entry), opt.view the time
 *         view [v0, v1] [s] where there is a time axis, and the options each function lists.
 * It computes nothing but geometry (a scale, a pixel position, a ramp step) and returns its hit regions:
 * an object whose at(x, y) answers what lies under a point (null when nothing).
 * Text: the palette's ink and muted ink only, the shell's faces (--font-ui, --font-mono); no title inside a
 * drawing (the panel's header holds it).
 * Rows: the probe and the map draw grid row 0 at the BOTTOM (an_draw.js _cellXY; block 46's convention, y
 * upward); a raster, the raw traces and the raw map draw the first electrode of their list at the BOTTOM
 * (an_draw.js raster, "index 0 at the bottom"; V3 names that raster as the rule); the ISI rows run top down
 * (an_draw.js isi).
 * Pure ASCII, LF only. */
(function (root) {
  'use strict';
  var TL = 46, TR = 12, TT = 20, TB = 20;      // an_draw.js: the time plots' margins [px]
  var OVERLAY_R = 34;                           // an_draw.js raster: the room of the overlaid trace's scale
  var TAU = 6.283185307179586;
  var MU = '\u00b5', DOT = '\u00b7', DASH = '\u2013';

  // ------------------------------------------------------------------ fonts and text
  function cssVar(name) {
    try {
      if (typeof document !== 'undefined' && typeof getComputedStyle === 'function') {
        var v = getComputedStyle(document.documentElement).getPropertyValue(name);
        if (v && v.trim()) return v.trim();
      }
    } catch (e) { /* no document */ }
    return '';
  }
  function fonts(opt) {
    return { ui: (opt && opt.fontUi) || cssVar('--font-ui') || 'Lato, system-ui, sans-serif',
             mono: (opt && opt.fontMono) || cssVar('--font-mono') || "'JetBrains Mono', ui-monospace, monospace" };
  }
  // a text, its baseline in the middle; mono: the monospace face
  function text(ctx, F, s, x, y, col, size, align, mono) {
    ctx.fillStyle = col; ctx.font = (size || 11) + 'px ' + (mono ? F.mono : F.ui);
    ctx.textAlign = align || 'left'; ctx.textBaseline = 'middle'; ctx.fillText(String(s), x, y);
  }
  function textW(ctx, F, s, size, mono) { ctx.font = (size || 11) + 'px ' + (mono ? F.mono : F.ui); return ctx.measureText(String(s)).width; }
  // P3: a vertical axis's quantity, once, at its top end, in the muted ink (an_draw.js yTitle)
  function yTitle(ctx, F, rect, s, C) { text(ctx, F, s, rect.x + 4, rect.y + 9, C.muted, 10, 'left'); }
  function clear(ctx, rect, C) { ctx.fillStyle = C.surface; ctx.fillRect(rect.x, rect.y, rect.w, rect.h); }

  // ------------------------------------------------------------------ the data as the server gives it
  function num(v) { return v === null || v === undefined ? NaN : +v; }
  function seq(a) {           // a 1-D list or typed array: {n, get(i)}
    if (!a) return { n: 0, get: function () { return NaN; } };
    return { n: a.length, get: function (i) { return num(a[i]); } };
  }
  function mat(a, cols) {     // a 2-D nested list, or a flat typed array with .shape: {R, C, get(i, j)}
    if (!a) return { R: 0, C: cols || 0, get: function () { return NaN; } };
    if (a.shape && typeof a.length === 'number' && !Array.isArray(a)) {
      var R = a.shape[0], Cc = a.shape.length > 1 ? a.shape[1] : 1;
      return { R: R, C: Cc, get: function (i, j) { return num(a[i * Cc + j]); } };
    }
    var C0 = a.length ? (a[0] ? a[0].length : 0) : (cols || 0);
    return { R: a.length, C: C0, get: function (i, j) { return a[i] ? num(a[i][j]) : NaN; } };
  }
  function byId(d, e) { if (!d) return undefined; var v = d[String(e)]; return v === undefined ? d[e] : v; }
  function idsOf(d) { return d ? Object.keys(d).map(Number).filter(function (x) { return isFinite(x); }).sort(function (a, b) { return a - b; }) : []; }
  function inList(list, e) { if (!list) return false; for (var i = 0; i < list.length; i++) if (+list[i] === +e) return true; return false; }

  // ------------------------------------------------------------------ the scales
  // linear(lo, hi, a, b): the map of [lo, hi] onto [a, b] (the middle when lo = hi); .inv the way back
  function linear(lo, hi, a, b) {
    var k = hi !== lo ? (b - a) / (hi - lo) : 0;
    var f = function (v) { return hi !== lo ? a + (v - lo) * k : (a + b) / 2; };
    f.inv = function (p) { return k ? lo + (p - a) / k : lo; };
    f.lo = lo; f.hi = hi; f.a = a; f.b = b;
    return f;
  }
  // the plot area of a drawing with a time axis (an_draw.js TL, TR, TT, TB)
  function plot(rect, right) {
    return { x0: rect.x + TL, x1: rect.x + rect.w - TR - (right || 0), y0: rect.y + TT, y1: rect.y + rect.h - TB };
  }
  // time(rect, v0, v1[, right]): seconds to pixels over the plot's width (an_draw.js timeAxis's X); .x0, .x1, .px
  function time(rect, v0, v1, right) {
    var P = plot(rect, right), f = linear(v0, v1, P.x0, P.x1);
    f.x0 = P.x0; f.x1 = P.x1; f.v0 = v0; f.v1 = v1; f.px = P.x1 - P.x0;
    return f;
  }
  // ticks(lo, hi, n): the multiples in [lo, hi] of the smallest round step (1, 2 or 5 times 10^k) that gives at most
  // n intervals over the span (an_draw.js nice)
  function ticks(lo, hi, n) {
    n = n || 6; var d = hi - lo; if (!(d > 0) || !isFinite(d)) return isFinite(lo) ? [lo] : [];
    var p = Math.pow(10, Math.floor(Math.log10(d / n))), steps = [1, 2, 5, 10, 20, 50], s = 100 * p;
    for (var i = 0; i < steps.length; i++) if (d / (steps[i] * p) <= n) { s = steps[i] * p; break; }
    var out = [];
    for (var t = Math.ceil(lo / s - 1e-9) * s; t <= hi + s * 1e-9; t += s) out.push(Number((Math.round(t / s) * s).toPrecision(12)));
    return out;
  }
  function hex(c) { c = String(c).replace('#', ''); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; }
  // ramp(colors, name, t): a colour of palettes.json's ramp `name` (seq1, seq2, seq3: seven steps, step 1 the least,
  // t in [0, 1]; div: seven steps, 1 the most negative, 4 neutral, t in [-1, 1], neutral at 0), linear in sRGB
  // between neighbouring steps (an_draw.js ramp); t clipped to its range; null for a value that is not finite
  function ramp(colors, name, t) {
    var steps = colors[name] || colors.seq1;
    if (t === null || t === undefined || !isFinite(t)) return null;
    var u = name === 'div' ? (Math.max(-1, Math.min(1, t)) + 1) / 2 : Math.max(0, Math.min(1, t));
    var x = u * (steps.length - 1), i = Math.min(steps.length - 2, Math.floor(x)), f = x - i, A = hex(steps[i]), B = hex(steps[i + 1]);
    return 'rgb(' + Math.round(A[0] + (B[0] - A[0]) * f) + ',' + Math.round(A[1] + (B[1] - A[1]) * f) + ',' + Math.round(A[2] + (B[2] - A[2]) * f) + ')';
  }
  function tfmt(t, d) { return d < 0.1 ? t.toFixed(3) : d < 2 ? t.toFixed(2) : d < 20 ? t.toFixed(1) : t.toFixed(0); }
  // a number written with at most three significant digits (the default of an axis's ends)
  function fmt3(v) { if (v === null || v === undefined || !isFinite(v)) return DASH; return String(Number(Number(v).toPrecision(3))); }

  // the time axis under a plot: a line, a tick at each round time, the unit after the LAST tick (T4); no grid (T9)
  function timeAxis(ctx, F, X, y, C) {
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X.x0, y + 0.5); ctx.lineTo(X.x1, y + 0.5); ctx.stroke();
    var tk = ticks(X.v0, X.v1, Math.max(2, Math.min(6, Math.floor(X.px / 56)))).filter(function (t) { var x = X(t); return x >= X.x0 - 0.5 && x <= X.x1 + 0.5; });
    var out = [];
    tk.forEach(function (t, i) {
      var x = X(t), last = i === tk.length - 1, lab = tfmt(t, X.v1 - X.v0) + (last ? ' s' : ''), wl = textW(ctx, F, lab, 10);
      ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 4); ctx.stroke();
      var right = X.x1 + TR - 2, align = 'center', xl = x;
      if (x + wl / 2 > right) { align = 'right'; xl = right; }
      text(ctx, F, lab, xl, y + 11, C.muted, 10, align); out.push(t);
    });
    return out;
  }
  // V4: the windows as shades across the plot's height, --accent2 at two alternating low opacities (0.22, 0.11),
  // their number i + 1 at the top edge inside the band when the band is wide enough (22 px, and the number's width);
  // the time after the last whole window is not shaded (the bands are block 70's window_bands)
  function windowShades(ctx, F, X, y0, y1, windows, C, numbers) {
    var out = []; if (!windows || !windows.bands) return out;
    var B = mat(windows.bands, 2);
    for (var i = 0; i < B.R; i++) {
      var a = B.get(i, 0), b = B.get(i, 1); if (!(b > X.v0) || !(a < X.v1)) continue;
      var x0 = Math.max(X.x0, X(a)), x1 = Math.min(X.x1, X(b)); if (x1 <= x0) continue;
      ctx.save(); ctx.fillStyle = C.accent2 || C.accent; ctx.globalAlpha = i % 2 ? 0.11 : 0.22; ctx.fillRect(x0, y0, x1 - x0, y1 - y0); ctx.restore();
      var lab = '';
      if (numbers) { var s = String(i + 1); if (x1 - x0 >= Math.max(22, textW(ctx, F, s, 10, true) + 8)) lab = s; }
      if (lab) text(ctx, F, lab, x0 + 3, y0 + 7, C.muted, 10, 'left', true);
      out.push({ i: i, x0: x0, x1: x1, t0: a, t1: b, label: lab });
    }
    return out;
  }
  // one band per burst on a row, --accent3 at 0.32 (A3, V4), from the burst's first spike to its last
  function burstBands(ctx, X, y, rh, K, C) {
    var n = 0;
    for (var k = 0; k < K.R; k++) {
      var a = K.get(k, 0), b = K.get(k, 1); if (!(b >= X.v0) || !(a < X.v1)) continue;
      var x0 = Math.max(X.x0, X(a)), x1 = Math.min(X.x1, X(b));
      ctx.save(); ctx.globalAlpha = 0.32; ctx.fillStyle = C.accent3; ctx.fillRect(x0 - 1, y - rh / 2, Math.max(2, x1 - x0 + 2), rh); ctx.restore(); n++;
    }
    return n;
  }
  function rowLabels(ctx, F, X, rows, Y, rh, C, excluded) {
    var step = Math.max(1, Math.ceil(12 / Math.max(rh, 0.01)));
    rows.forEach(function (e, i) { if (i % step === 0) text(ctx, F, e, X.x0 - 6, Y(i), C.muted, 9.5, 'right'); });
    return step;
  }
  function rowAt(rows, Y, rh) { return function (y) { for (var i = 0; i < rows.length; i++) if (Math.abs(y - Y(i)) <= rh / 2) return i; return -1; }; }

  // ------------------------------------------------------------------ the raster
  // PORT of an_draw.js raster (view 'raster') and bench_draw.js winShades. Rules: V3 (a spike is a dot, a square of
  // side clamp(0.42 row height, 0.8, 2) px, never a bar), A3 + V4 (bursts as bands on their rows, --accent3),
  // V4 (windows as numbered shades across all rows), A5 + T8 (the pooled trace laid over, its own scale at the right
  // edge, named), T4 and T9 (the time axis), P3 (axes named). Rows: one per electrode, the first at the bottom; when
  // there are more rows than pixels every row and every spike is still drawn (rows overlap) and the row labels are
  // thinned, one every ceil(12 / row height) rows (an_draw.js's rule; the oracle "one dot per spike in view").
  // data: {spikes: spike_times() {e: times [s]}, bursts: bursts() {e: (K, 2) [s]} | null,
  //        windows: window_bands() | null, trace: trace() | null}
  // opt:  {colors, view [v0, v1], rows [e] (default: spikes' ids increasing), excluded [e] (dimmed),
  //        selected [e], focus e, showBursts, showWindows, overlay (a region's index of data.trace, or null)}
  // returns {rows [{e, y, h}], dots, bands, windows [...], overlay {max} | null, at(x, y) -> {e, t} | null}
  function raster(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), v = opt.view; data = data || {}; clear(ctx, rect, C);
    var ov = opt.overlay !== null && opt.overlay !== undefined && data.trace ? opt.overlay : null;
    var X = time(rect, v[0], v[1], ov !== null ? OVERLAY_R : 0), P = plot(rect, ov !== null ? OVERLAY_R : 0);
    var rows = opt.rows || idsOf(data.spikes), n = rows.length, rh = n ? (P.y1 - P.y0) / n : 0;
    var Y = function (i) { return P.y0 + (n - 1 - i + 0.5) * rh; }, r = Math.max(0.8, Math.min(2, rh * 0.42));
    var out = { rows: [], dots: 0, bands: 0, windows: [], overlay: null, dotSide: r };
    timeAxis(ctx, F, X, P.y1, C);
    if (!n) { text(ctx, F, opt.empty || 'no electrode', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    yTitle(ctx, F, rect, 'electrode', C);
    if (opt.showWindows) out.windows = windowShades(ctx, F, X, P.y0, P.y1, data.windows, C, true);
    rows.forEach(function (e, i) {
      var y = Y(i), dim = inList(opt.excluded, e); out.rows.push({ e: e, y: y, h: rh });
      if (inList(opt.selected, e) || opt.focus === e) { ctx.fillStyle = C.sel; ctx.fillRect(X.x0, y - rh / 2, X.x1 - X.x0, rh); }
      if (opt.showBursts && data.bursts) out.bands += burstBands(ctx, X, y, rh, mat(byId(data.bursts, e), 2), C);
      var S = seq(byId(data.spikes, e)); ctx.save(); if (dim) ctx.globalAlpha = 0.35; ctx.fillStyle = C.ink;
      for (var k = 0; k < S.n; k++) { var t = S.get(k); if (!(t >= v[0] && t < v[1])) continue; ctx.fillRect(X(t) - r / 2, y - r / 2, r, r); out.dots++; }
      ctx.restore();
    });
    rowLabels(ctx, F, X, rows, Y, rh, C);
    if (ov !== null) out.overlay = overlayTrace(ctx, F, X, P, data.trace, ov, C, rect);
    var ri = rowAt(rows, Y, rh);
    out.at = function (x, y) { if (x < X.x0 || x > X.x1) return null; var i = ri(y); return i < 0 ? null : { e: rows[i], t: X.inv(x) }; };
    return out;
  }
  // A5, T8: the pooled trace over the raster, --accent2, its own scale at the right edge, the scale named at its top
  function overlayTrace(ctx, F, X, P, T, idx, C, rect) {
    var x = mat(T.x), dt = 1 / T.fs_hz, k0 = Math.max(0, Math.floor(X.v0 / dt)), k1 = Math.min(x.C - 1, Math.ceil(X.v1 / dt)), om = 0, k;
    if (idx >= x.R || k1 < k0) return null;
    for (k = k0; k <= k1; k++) { var q = x.get(idx, k); if (q > om) om = q; }
    var top = om > 0 ? om * 1.08 : 1, OY = function (u) { return P.y1 - u / top * (P.y1 - P.y0); };
    ctx.save(); ctx.beginPath(); ctx.rect(X.x0, P.y0 - 1, X.x1 - X.x0, P.y1 - P.y0 + 2); ctx.clip();
    ctx.strokeStyle = C.accent2; ctx.lineWidth = 1.6; ctx.beginPath();
    for (k = k0; k <= k1; k++) { var xx = X((k + 0.5) * dt), yy = OY(x.get(idx, k)); if (k === k0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy); }
    ctx.stroke(); ctx.restore();
    ctx.strokeStyle = C.accent2; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X.x1 + 4.5, P.y0); ctx.lineTo(X.x1 + 4.5, P.y1); ctx.stroke();
    text(ctx, F, Number(om.toPrecision(2)), X.x1 + 8, OY(om), C.muted, 9.5, 'left');
    if (om > 0) text(ctx, F, '0', X.x1 + 8, P.y1, C.muted, 9.5, 'left');
    text(ctx, F, 'spikes per bin per electrode', rect.x + rect.w - 2, rect.y + 9, C.muted, 10, 'right');
    return { max: om, region: idx };
  }

  // ------------------------------------------------------------------ the raw traces
  // rawMode(n, mode): SpikeInterface 0.106.0 widgets/traces.py mode "auto": lines when n <= 64, else a map (R6)
  function rawMode(n, mode) { return mode === 'lines' || mode === 'map' ? mode : (n <= 64 ? 'lines' : 'map'); }
  function rawGeo(rect, data) { var P = plot(rect), ne = data && data.electrodes ? data.electrodes.length : 0; return { P: P, n: ne, rh: ne ? (P.y1 - P.y0) / ne : 0 }; }
  // the scale bar's value: the largest 1, 2 or 5 times a power of ten whose length is at most 0.6 of the pitch
  // (R6b; bench_draw.js barValue)
  function barValue(ppu, pitch) {
    var lim = 0.6 * pitch / ppu, best = null;
    if (!(lim > 0) || !isFinite(lim)) return null;
    var p = Math.pow(10, Math.floor(Math.log10(lim)));
    [5, 2, 1, 0.5].some(function (m) { if (m * p <= lim * (1 + 1e-12)) { best = Number((m * p).toPrecision(6)); return true; } return false; });
    return best;
  }
  function unitText(u) { return u === 'uV' ? MU + 'V' : (u || ''); }
  // PORT of an_draw.js raster (view 'raw', lines) and bench_draw.js raw (the threshold line, the scale bar). Rules:
  // A2 (the view's minimum and maximum per pixel column, one continuous line through them; the detected spikes as
  // dots on the trace), R6b (ONE voltage scale for every row: A the largest |value| of the view, a row's pitch P
  // stands for 1.5 A; the scale bar), V2 (the detection threshold as a dashed line per row when asked), A3 + V4.
  // data: raw_view() {electrodes, min, max (n_e, n_px), unit, exact, noise_level, threshold}
  // opt:  {colors, view, spikes: spike_times() | null, bursts: bursts() | null, windows: window_bands() | null,
  //        showThreshold, showBursts, showWindows, excluded, selected}
  //        n_px should be the plot's width in pixels (SbiDraw.timePlot(rect).px); any n_px is spread over it.
  //        A spike's dot is on the column's minimum (the column's maximum when the row's threshold is positive).
  // returns {rows, scale {A, ppu, P, bar, barLen, label}, dots, thresholds, bands, windows, at(x, y) -> {e, t, v}}
  function rawLines(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), v = opt.view; clear(ctx, rect, C);
    var X = time(rect, v[0], v[1]), G = rawGeo(rect, data), P = G.P, n = G.n, rh = G.rh;
    var out = { rows: [], dots: 0, thresholds: 0, bands: 0, windows: [], scale: null };
    timeAxis(ctx, F, X, P.y1, C);
    if (!n) { text(ctx, F, opt.empty || 'no electrode', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    yTitle(ctx, F, rect, 'electrode', C);
    var mn = mat(data.min), mx = mat(data.max), npx = mn.C, A = 0, i, j;
    for (i = 0; i < n; i++) for (j = 0; j < npx; j++) { var a = Math.abs(mn.get(i, j)), b = Math.abs(mx.get(i, j)); if (a > A) A = a; if (b > A) A = b; }
    var ppu = A > 0 ? rh / (1.5 * A) : 0, pw = (X.x1 - X.x0) / Math.max(1, npx);
    var Y = function (k) { return P.y0 + (n - 1 - k + 0.5) * rh; };
    if (opt.showWindows) out.windows = windowShades(ctx, F, X, P.y0, P.y1, opt.windows, C, true);
    data.electrodes.forEach(function (e, k) {
      var y = Y(k), dim = inList(opt.excluded, e); out.rows.push({ e: e, y: y, h: rh });
      if (inList(opt.selected, e)) { ctx.fillStyle = C.sel; ctx.fillRect(X.x0, y - rh / 2, X.x1 - X.x0, rh); }
      if (opt.showBursts && opt.bursts) out.bands += burstBands(ctx, X, y, rh, mat(byId(opt.bursts, e), 2), C);
      ctx.save(); if (dim) ctx.globalAlpha = 0.35;
      ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); var started = false;
      for (j = 0; j < npx; j++) {
        var lo = mn.get(k, j), hi = mx.get(k, j); if (!isFinite(lo) || !isFinite(hi)) { started = false; continue; }
        var x = X.x0 + (j + 0.5) * pw;
        if (!started) { ctx.moveTo(x, y - hi * ppu); started = true; } else ctx.lineTo(x, y - hi * ppu);
        ctx.lineTo(x, y - lo * ppu + 0.5);
      }
      ctx.stroke();
      var thr = data.threshold ? num(byId(data.threshold, e)) : NaN;
      if (opt.showThreshold && isFinite(thr)) {
        var yt = y - thr * ppu; ctx.strokeStyle = C.flag; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(X.x0, yt); ctx.lineTo(X.x1, yt); ctx.stroke(); ctx.setLineDash([]); out.thresholds++;
      }
      if (opt.spikes && npx) {
        var S = seq(byId(opt.spikes, e)), rr = Math.max(1.2, Math.min(2.6, rh * 0.2)); ctx.fillStyle = C.accent;
        for (var q = 0; q < S.n; q++) { var t = S.get(q); if (!(t >= v[0] && t < v[1])) continue; var xs = X(t), jj = Math.min(npx - 1, Math.max(0, Math.floor((xs - X.x0) / pw)));
          var vv = thr > 0 ? mx.get(k, jj) : mn.get(k, jj); if (!isFinite(vv)) continue;
          ctx.beginPath(); ctx.arc(xs, y - vv * ppu, rr, 0, TAU); ctx.fill(); out.dots++; }
      }
      ctx.restore();
    });
    rowLabels(ctx, F, X, data.electrodes, Y, rh, C);
    if (ppu > 0) {
      var bv = barValue(ppu, rh), bl = bv * ppu, bx = X.x1 - 3, by1 = P.y0 + 4, lab = String(bv) + ' ' + unitText(data.unit);
      ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(bx, by1 + bl); ctx.lineTo(bx, by1); ctx.stroke(); ctx.restore();
      var lw = textW(ctx, F, lab, 10);
      ctx.save(); ctx.fillStyle = C.surface; ctx.globalAlpha = 0.85; ctx.fillRect(bx - 10 - lw, by1 + bl / 2 - 7, lw + 6, 14); ctx.restore();
      text(ctx, F, lab, bx - 6, by1 + bl / 2, C.ink, 10, 'right');
      out.scale = { A: A, ppu: ppu, P: rh, bar: bv, barLen: bl, label: lab };
    } else out.scale = { A: A, ppu: 0, P: rh, bar: null, barLen: 0, label: '' };
    var ri = rowAt(data.electrodes, Y, rh);
    out.at = function (x, y) {
      if (x < X.x0 || x > X.x1) return null; var k = ri(y); if (k < 0) return null; var jj = Math.min(npx - 1, Math.max(0, Math.floor((x - X.x0) / pw)));
      return { e: data.electrodes[k], t: X.inv(x), min: mn.get(k, jj), max: mx.get(k, jj) };
    };
    return out;
  }
  // PORT of an_draw.js raster (view 'raw', rawMap) and bench_draw.js stack (mode 'map'). Rules: R6 (more than 64
  // electrodes: an image, x the time, y the rows; the diverging ramp between -c and +c; no dots), R6a (a cell is the
  // MID-RANGE (min + max) / 2 of the samples it covers), S3 (a burst is an overline: 1 px, the ink at 0.7, along the
  // top of its row), V4. c: opt.c when given; else the mean |threshold| of the electrodes shown (= detect_threshold
  // x their mean noise level, block 67 voltage_scale); else, before any detection, A the largest |value| (cFrom
  // says which). Runs of equal colour on a row are drawn as one rectangle.
  // data: raw_view(); opt: {colors, view, c, bursts, windows, showBursts, showWindows}
  // returns {rows, c, cFrom, cells, overlines, windows, at(x, y) -> {e, t, u}}
  function rawMap(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), v = opt.view; clear(ctx, rect, C);
    var X = time(rect, v[0], v[1]), G = rawGeo(rect, data), P = G.P, n = G.n, rh = G.rh;
    var out = { rows: [], cells: 0, overlines: 0, windows: [], c: null, cFrom: null };
    timeAxis(ctx, F, X, P.y1, C);
    if (!n) { text(ctx, F, opt.empty || 'no electrode', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    yTitle(ctx, F, rect, 'electrode', C);
    var mn = mat(data.min), mx = mat(data.max), npx = mn.C, c = num(opt.c), from = 'opt', i, j;
    if (!(c > 0)) {
      var s = 0, m = 0; if (data.threshold) data.electrodes.forEach(function (e) { var q = Math.abs(num(byId(data.threshold, e))); if (isFinite(q)) { s += q; m++; } });
      if (m && s > 0) { c = s / m; from = 'threshold'; }
      else { c = 0; for (i = 0; i < n; i++) for (j = 0; j < npx; j++) c = Math.max(c, Math.abs(mn.get(i, j)) || 0, Math.abs(mx.get(i, j)) || 0); from = 'amplitude'; if (!(c > 0)) c = 1; }
    }
    out.c = c; out.cFrom = from;
    var pw = (X.x1 - X.x0) / Math.max(1, npx), Y = function (k) { return P.y0 + (n - 1 - k + 0.5) * rh; };
    data.electrodes.forEach(function (e, k) {
      var y = Y(k), prev = null, x0 = 0; out.rows.push({ e: e, y: y, h: rh });
      for (j = 0; j <= npx; j++) {
        var col = null;
        if (j < npx) { var u = (mn.get(k, j) + mx.get(k, j)) / 2; col = isFinite(u) ? ramp(C, 'div', u / c) : null; out.cells++; }
        if (col !== prev || j === npx) { if (prev) { ctx.fillStyle = prev; ctx.fillRect(X.x0 + x0 * pw, y - rh / 2, (j - x0) * pw + 0.5, rh + 0.5); } prev = col; x0 = j; }
      }
      if (opt.showBursts && opt.bursts) { var K = mat(byId(opt.bursts, e), 2);
        for (var q = 0; q < K.R; q++) { var a = K.get(q, 0), b = K.get(q, 1); if (!(b >= v[0]) || !(a < v[1])) continue; var xa = Math.max(X.x0, X(a)), xb = Math.min(X.x1, X(b));
          ctx.save(); ctx.globalAlpha = 0.7; ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(xa, y - rh / 2 + 0.5); ctx.lineTo(Math.max(xa + 1, xb), y - rh / 2 + 0.5); ctx.stroke(); ctx.restore(); out.overlines++; } }
    });
    if (opt.showWindows) out.windows = windowShades(ctx, F, X, P.y0, P.y1, opt.windows, C, true);
    rowLabels(ctx, F, X, data.electrodes, Y, rh, C);
    var ri = rowAt(data.electrodes, Y, rh);
    out.at = function (x, y) {
      if (x < X.x0 || x > X.x1) return null; var k = ri(y); if (k < 0) return null; var jj = Math.min(npx - 1, Math.max(0, Math.floor((x - X.x0) / pw)));
      return { e: data.electrodes[k], t: X.inv(x), u: (mn.get(k, jj) + mx.get(k, jj)) / 2 };
    };
    return out;
  }
  // raw(ctx, rect, data, opt): rawLines or rawMap by rawMode(n, opt.mode) ('auto' the default)
  function raw(ctx, rect, data, opt) {
    var m = rawMode(data && data.electrodes ? data.electrodes.length : 0, opt.mode);
    var r = m === 'lines' ? rawLines(ctx, rect, data, opt) : rawMap(ctx, rect, data, opt); r.mode = m; return r;
  }

  // ------------------------------------------------------------------ the pooled trace
  // PORT of an_draw.js trace and bench_draw.js big (several regions) and bars (the window shades). Rules: T9 (the
  // vertical axis "spikes per bin per electrode", horizontal, at its top), V4 (the window bands without numbers; the
  // marked window lines stay), T4, P3. Bin k is drawn at its centre (k + 0.5) / fs_hz [s].
  // data: trace() {fs_hz, regions, x (n_regions, K)}; opt: {colors, view, regions [index] (default all; the first
  //       drawn in --accent, the others in the ink at 0.55), labels [text per drawn region] (direct labels, shown
  //       when more than one region is drawn), windows: window_bands() | null, showWindows, marks [{t, label}]}
  // returns {series, ymax, windows, at(x, y) -> {t, k, v}}
  function trace(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), v = opt.view; clear(ctx, rect, C);
    var X = time(rect, v[0], v[1]), P = plot(rect), out = { series: [], ymax: 0, windows: [] };
    timeAxis(ctx, F, X, P.y1, C);
    var x = data ? mat(data.x) : mat(null);
    if (!x.R || !x.C) { text(ctx, F, opt.empty || 'no trace', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var dt = 1 / data.fs_hz, k0 = Math.max(0, Math.floor(v[0] / dt)), k1 = Math.min(x.C - 1, Math.ceil(v[1] / dt)), k;
    var sel = opt.regions || (function () { var a = []; for (var i = 0; i < x.R; i++) a.push(i); return a; })(), mx = 0;
    sel.forEach(function (ri) { for (k = k0; k <= k1; k++) { var q = x.get(ri, k); if (q > mx) mx = q; } });
    var top = mx > 0 ? mx * 1.08 : 1, Y = function (u) { return P.y1 - u / top * (P.y1 - P.y0); };
    yTitle(ctx, F, rect, 'spikes per bin per electrode', C);
    if (opt.showWindows) out.windows = windowShades(ctx, F, X, P.y0, P.y1, opt.windows, C, false);
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X.x0 - 0.5, P.y0); ctx.lineTo(X.x0 - 0.5, P.y1); ctx.stroke();
    text(ctx, F, Number(mx.toPrecision(2)), X.x0 - 6, Y(mx), C.muted, 9.5, 'right'); if (mx > 0) text(ctx, F, '0', X.x0 - 6, P.y1, C.muted, 9.5, 'right');
    ctx.save(); ctx.beginPath(); ctx.rect(X.x0, P.y0 - 1, X.x1 - X.x0, P.y1 - P.y0 + 2); ctx.clip();
    for (var s = sel.length - 1; s >= 0; s--) {
      var ri = sel[s]; ctx.strokeStyle = s === 0 ? C.accent : C.ink; ctx.globalAlpha = s === 0 ? 1 : 0.55; ctx.lineWidth = s === 0 ? 1.5 : 1.1; ctx.beginPath();
      for (k = k0; k <= k1; k++) { var xx = X((k + 0.5) * dt), yy = Y(x.get(ri, k)); if (k === k0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy); }
      ctx.stroke(); ctx.globalAlpha = 1; out.series.unshift({ region: ri, k0: k0, k1: k1 });
    }
    ctx.restore();
    if (sel.length > 1 && opt.labels) opt.labels.forEach(function (lb, s2) { text(ctx, F, lb, X.x0 + 6, P.y0 + 7 + 14 * s2, s2 === 0 ? C.ink : C.muted, 10, 'left'); });
    (opt.marks || []).forEach(function (m) { if (!(m.t >= v[0] && m.t <= v[1])) return; var xm = Math.round(X(m.t)) + 0.5;
      ctx.strokeStyle = C.flag; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(xm, P.y0); ctx.lineTo(xm, P.y1); ctx.stroke();
      if (m.label) text(ctx, F, m.label, xm + 4, P.y0 + 7, C.muted, 10, 'left'); });
    out.ymax = mx; out.scaleTop = top;
    out.at = function (px, py) { if (px < X.x0 || px > X.x1 || py < P.y0 || py > P.y1) return null; var t = X.inv(px), kk = Math.min(x.C - 1, Math.max(0, Math.floor(t / dt)));
      return { t: t, k: kk, v: x.get(sel[0], kk) }; };
    return out;
  }

  // ------------------------------------------------------------------ the ISI rows
  // PORT of an_draw.js isi. Rules: S5 (a row per electrode, its id on the vertical axis named "electrode"; the bars
  // the counts per bin scaled to the row's largest count; "n <intervals> . max <largest count>" at the row's right
  // end; a single row gets a count axis: ticks 0 and the largest count, named "intervals per bin"), P3, P4, T4.
  // n is block 67's n_in_window (the intervals the bars count).
  // data: isi() {e: {edges_ms, counts, density, n_intervals, n_in_window}}
  // opt:  {colors, rows [e] (default the ids increasing; drawn top down), none (the empty row's words)}
  // returns {rows [{e, n, max, y0, y1, top, label}], bars, at(x, y) -> {e, j, a, b, k}}
  function isiRows(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    var rows = opt.rows || idsOf(data), n = rows.length, one = n === 1, x0 = rect.x + TL, x1 = rect.x + rect.w - TR;
    var top0 = rect.y + TT, rh = n ? (rect.h - TT - TB) / n : 0, out = { rows: [], bars: 0 };
    var H0 = n ? byId(data, rows[0]) : null, E0 = H0 ? seq(H0.edges_ms) : seq(null), wms = E0.n ? E0.get(E0.n - 1) : 100;
    var X = linear(0, wms, x0, x1), yName = one ? 'intervals per bin' : 'electrode', step = Math.max(1, Math.ceil(13 / Math.max(rh, 0.01)));
    if (!n) { text(ctx, F, opt.empty || 'no electrode', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    yTitle(ctx, F, rect, yName, C);
    var geo = [];
    rows.forEach(function (e, i) {
      var H = byId(data, e) || {}, y0 = top0 + i * rh, y1 = y0 + rh - (one ? 0 : 2), K = seq(H.counts), Ed = seq(H.edges_ms), mx = 0, j;
      for (j = 0; j < K.n; j++) if (K.get(j) > mx) mx = K.get(j);
      var nn = H.n_in_window === undefined ? 0 : num(H.n_in_window), labelled = i % step === 0 && rh >= 13;
      var top = y0 + (one ? 4 : (labelled ? 14 : 1));
      if (!one && i % step === 0) text(ctx, F, e, x0 - 6, y0 + rh / 2, C.muted, 10, 'right');
      ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x0, y1 + 0.5); ctx.lineTo(x1, y1 + 0.5); ctx.stroke();
      var row = { e: e, n: nn, max: mx, y0: y0, y1: y1, top: top, label: '' }; out.rows.push(row);
      if (!nn) { if (rh >= 12) text(ctx, F, opt.none || 'no interval inside the window', x0 + 8, y0 + rh / 2, C.muted, 10, 'left'); return; }
      if (labelled) { row.label = 'n ' + nn + ' ' + DOT + ' max ' + mx; text(ctx, F, row.label, x1, y0 + 7, C.muted, 9.5, 'right', true); }
      if (one) { ctx.beginPath(); ctx.moveTo(x0 - 0.5, top); ctx.lineTo(x0 - 0.5, y1); ctx.stroke(); text(ctx, F, String(mx), x0 - 6, top, C.muted, 10, 'right'); text(ctx, F, '0', x0 - 6, y1, C.muted, 10, 'right'); row.ticks = [0, mx]; }
      ctx.fillStyle = C.muted;
      for (j = 0; j < K.n; j++) { var k = K.get(j), a = X(Ed.get(j)), b = X(Ed.get(j + 1)), bh = mx ? k / mx * (y1 - top) : 0;
        if (k) { ctx.fillRect(a, y1 - bh, Math.max(0.8, b - a - (b - a > 3 ? 1 : 0)), bh); out.bars++; } }
      geo.push({ e: e, y0: y0, y1: y1, H: H });
    });
    [0, wms / 2, wms].forEach(function (ms, i) { var last = i === 2, lab = Number(ms.toPrecision(6)) + (last ? ' ms' : ''), x = X(ms), wl = textW(ctx, F, lab, 10);
      var right = rect.x + rect.w - 2, al = last && x + wl / 2 > right ? 'right' : 'center'; text(ctx, F, lab, al === 'right' ? right : x, rect.y + rect.h - TB + 10, C.muted, 10, al); });
    out.at = function (x, y) { if (x < x0 || x > x1) return null; for (var i = 0; i < geo.length; i++) { var g = geo[i]; if (y >= g.y0 && y <= g.y1) { var Ed = seq(g.H.edges_ms), K = seq(g.H.counts), ms = X.inv(x);
      for (var j = 0; j < K.n; j++) if (ms >= Ed.get(j) && ms < Ed.get(j + 1)) return { e: g.e, j: j, a: Ed.get(j), b: Ed.get(j + 1), k: K.get(j) }; return { e: g.e }; } } return null; };
    return out;
  }

  // ------------------------------------------------------------------ the box plots
  // V6a: an electrode's offset across its dot strip, a fixed function of its id that carries no meaning: the
  // fractional part of e times the golden ratio, mapped to -0.35 .. +0.35 (an_draw.js jit, bench_draw.js jitter)
  function jit(e) { var x = (Number(e) * 0.6180339887498949) % 1; if (x < 0) x += 1; return (x - 0.5) * 0.7; }
  function wrapEst(t, room) { var words = String(t).split(' '), L = [], cur = ''; words.forEach(function (wd) { var nx = cur ? cur + ' ' + wd : wd; if (cur && nx.length * 6.2 > room) { L.push(cur); cur = wd; } else cur = nx; }); if (cur) L.push(cur); return L; }
  // T3: the least heights (an_draw.js statsGeo): a name's lines 14 px, a recording's row 24 px (36 with its name on
  // its own line), the axis's two ends 12 px; columns 4, 2 or 1 by the width
  function boxGeo(w, labs, k, rnW) {
    var n = labs.length, cols = w >= 560 ? Math.min(n, 4) : w >= 300 ? Math.min(n, 2) : 1;
    var fitW = function (c) { var cw = w / c; return c === 1 || (cw - 20 - rnW - 44 >= 60 && labs.every(function (t) { return wrapEst(t, cw - 20).length <= 2; })); };
    while (cols > 1 && !fitW(cols)) cols--;
    var cw = w / cols, lines = labs.map(function (t) { return wrapEst(t, cw - 20); }), rowsC = Math.ceil(n / cols), cellMin = [];
    var above = rnW > 0 && cw - 20 - rnW - 44 < 60, rowMin = above ? 36 : 24;
    for (var r = 0; r < rowsC; r++) { var m = 0; for (var c = 0; c < cols; c++) { var i = r * cols + c; if (i < n) m = Math.max(m, lines[i].length); } cellMin.push(4 + 14 * m + rowMin * k + 12); }
    return { cols: cols, cw: cw, lines: lines, rowsC: rowsC, cellMin: cellMin, above: above, need: cellMin.reduce(function (t, x) { return t + x; }, 0) + 2 };
  }
  function boxItems(data, opt) {
    var stats = opt.stats || Object.keys((data && data.stats) || {});
    return stats.filter(function (s) { return data.stats[s]; }).map(function (s) {
      var L = opt.labels && opt.labels[s], name = L ? (typeof L === 'string' ? L : L.name + (L.unit ? ' [' + L.unit + ']' : '')) : s;
      return { stat: s, label: name, S: data.stats[s] };
    });
  }
  function boxesNeed(w, data, opt) {
    var it = boxItems(data, opt); if (!it.length) return 0; var rows = it[0].S.rows, k = Math.max(1, rows.length);
    var cmp = opt.compare !== undefined ? opt.compare : rows.length > 1;
    var rnW = cmp ? Math.max.apply(null, rows.map(function (r) { return String(r.recording).length * 6.2; })) + 8 : 0;
    return boxGeo(w, it.map(function (x) { return x.label; }), k, rnW).need;
  }
  // PORT of an_draw.js stats (the analysis layout's box plots, after round 7). Rules: A7 and V6 (small multiples,
  // each statistic its own scale; the rows of one statistic on ONE axis over the recordings compared, from block
  // 70's lo and hi; the recording's name begins its row in a comparison; n beside each box in the monospace face),
  // S1 (two lanes: the box, its whiskers at 1.5 IQR and the median above; every electrode a dot of radius 1.2, the
  // muted ink at 0.5, in its own strip below at jit(e); "beyond" keeps only the values outside the whiskers),
  // R3 (the name with its unit on its own lines, never cut), T3 (least heights; when they need more than the canvas
  // the drawing is laid out at opt.full and drawn at the offset opt.off, a text written only when whole inside).
  // The caption "box: quartiles . line: median ..." (V6c) and the spans line are the panel's HTML foot, not drawn.
  // data: boxes() {spans, stats: {stat: {lo, hi, rows: [{recording, values {e: v}, box}]}}}
  // opt:  {colors, stats [order], labels {stat: "Name [unit]" | {name, unit}}, fmt(stat, v), compare, points
  //        'all' | 'beyond', full, off, empty}
  // returns {need, cols, boxes [{stat, rows [{recording, n, y, boxTop, boxBot, dotTop, dotBot, X {q1, med, q3,
  //          whislo, whishi}, dots [{e, v, x, y}]}]}], dots, ns, at(x, y) -> {stat, recording, e?, v?, box?}}
  function boxes(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), w = rect.w, hv = rect.h, off = opt.off || 0, h = Math.max(hv, opt.full || hv);
    clear(ctx, rect, C); var out = { boxes: [], dots: 0, ns: [], need: 0, cols: 0 };
    var items = data && data.stats ? boxItems(data, opt) : [];
    if (!items.length) { text(ctx, F, opt.empty || 'no statistic', rect.x + w / 2, rect.y + hv / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var fmt = opt.fmt || function (s, v) { return fmt3(v); }, labs = items.map(function (x) { return x.label; }), k = Math.max(1, items[0].S.rows.length);
    var cmp = opt.compare !== undefined ? opt.compare : items[0].S.rows.length > 1;
    var rnW = cmp ? Math.max.apply(null, items[0].S.rows.map(function (r) { return String(r.recording).length * 6.2; })) + 8 : 0;
    var G = boxGeo(w, labs, k, rnW), above = G.above, cols = G.cols, cw = G.cw, stretch = h >= G.need ? (h - 2) / (G.need - 2) : 1, yOf = [0];
    G.cellMin.forEach(function (x, r) { yOf.push(yOf[r] + x * stretch); }); out.need = G.need; out.cols = cols;
    var T = function (t, x, y, col, size, align, mono) { if (y - off - size * 0.6 < 0 || y - off + size * 0.6 > hv) return; text(ctx, F, t, rect.x + x, rect.y + y - off, col, size, align, mono); };
    var Yd = function (y) { return rect.y + y - off; }, Xd = function (x) { return rect.x + x; };
    ctx.save(); ctx.beginPath(); ctx.rect(rect.x, rect.y, rect.w, rect.h); ctx.clip();
    items.forEach(function (it, i) {
      var ri0 = Math.floor(i / cols), cx = (i % cols) * cw, cy = yOf[ri0], ch = yOf[ri0 + 1] - cy, L = G.lines[i];
      L.forEach(function (ln, li) { T(ln, cx + 10, cy + 10 + li * 14, C.ink, 10.5, 'left'); });
      var nl = Math.max.apply(null, G.lines.slice(ri0 * cols, ri0 * cols + cols).map(function (q) { return q.length; }));
      var x0 = cx + 10 + (above ? 0 : rnW), x1 = cx + cw - 10 - 44, top = cy + 4 + 14 * nl, bot = cy + ch - 12, rr = (bot - top) / k;
      var lo = num(it.S.lo), hi = num(it.S.hi), box = { stat: it.stat, label: it.label, x0: cx, y0: cy, x1: cx + cw, y1: cy + ch, rows: [] };
      if (!isFinite(lo) || !isFinite(hi)) { T(opt.empty || 'no value', (x0 + x1) / 2, top + rr / 2, C.muted, 10, 'center'); out.boxes.push(box); return; }
      var sp = hi > lo ? hi - lo : 1, X = function (x) { return x0 + (x - lo) / sp * (x1 - x0); };
      it.S.rows.forEach(function (r, q) {
        var ry0 = top + q * rr, ry = ry0 + (above ? 12 : 0), rr2 = rr - (above ? 12 : 0), lane = (rr2 - 4) * 0.6, strip = (rr2 - 4) * 0.4, yc = ry + lane / 2, B = r.box, bh = Math.max(6, Math.min(12, lane - 2)), ys = ry + lane + strip / 2;
        if (cmp) T(r.recording, cx + 10, above ? ry0 + 5 : yc, C.ink, 10, 'left');
        var rec = { recording: r.recording, n: B ? B.n : 0, y: yc, dots: [], laneTop: ry, laneBot: ry + lane, stripTop: ry + lane, stripBot: ry + lane + strip };
        if (!B) { T(opt.empty || 'no value', (x0 + x1) / 2, yc, C.muted, 10, 'center'); box.rows.push(rec); return; }
        var dTop = Infinity, dBot = -Infinity; ctx.save(); ctx.globalAlpha = 0.5; ctx.fillStyle = C.muted;
        idsOf(r.values).forEach(function (e) { var v = num(byId(r.values, e)); if (!isFinite(v)) return; if (opt.points === 'beyond' && v >= B.whislo && v <= B.whishi) return;
          var dy = ys + jit(e) * (strip - 2.4); ctx.beginPath(); ctx.arc(Xd(X(v)), Yd(dy), 1.2, 0, TAU); ctx.fill(); out.dots++; rec.dots.push({ e: e, v: v, x: Xd(X(v)), y: Yd(dy), off: jit(e) }); dTop = Math.min(dTop, dy - 1.2); dBot = Math.max(dBot, dy + 1.2); });
        ctx.restore();
        ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(Xd(X(B.whislo)), Yd(yc)); ctx.lineTo(Xd(X(B.q1)), Yd(yc)); ctx.moveTo(Xd(X(B.q3)), Yd(yc)); ctx.lineTo(Xd(X(B.whishi)), Yd(yc));
        ctx.moveTo(Xd(X(B.whislo)), Yd(yc - bh / 3)); ctx.lineTo(Xd(X(B.whislo)), Yd(yc + bh / 3)); ctx.moveTo(Xd(X(B.whishi)), Yd(yc - bh / 3)); ctx.lineTo(Xd(X(B.whishi)), Yd(yc + bh / 3)); ctx.stroke();
        ctx.save(); ctx.globalAlpha = 0.5; ctx.fillStyle = C.sel; ctx.fillRect(Xd(X(B.q1)), Yd(yc - bh / 2), Math.max(1, X(B.q3) - X(B.q1)), bh); ctx.restore();
        ctx.strokeStyle = C.ink; ctx.lineWidth = 1.2; ctx.strokeRect(Xd(X(B.q1)), Yd(yc - bh / 2), Math.max(1, X(B.q3) - X(B.q1)), bh);
        ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(Xd(X(B.med)), Yd(yc - bh / 2)); ctx.lineTo(Xd(X(B.med)), Yd(yc + bh / 2)); ctx.stroke();
        T('n ' + B.n, x1 + 8, yc, C.muted, 9.5, 'left', true); out.ns.push(B.n);
        rec.boxTop = Yd(yc - bh / 2); rec.boxBot = Yd(yc + bh / 2); rec.dotTop = Yd(dTop); rec.dotBot = Yd(dBot); rec.yc = Yd(yc);
        rec.X = { q1: Xd(X(B.q1)), med: Xd(X(B.med)), q3: Xd(X(B.q3)), whislo: Xd(X(B.whislo)), whishi: Xd(X(B.whishi)) }; rec.B = B;
        box.rows.push(rec);
      });
      T(fmt(it.stat, lo), x0, cy + ch - 6, C.muted, 9.5, 'left'); T(fmt(it.stat, hi), x1, cy + ch - 6, C.muted, 9.5, 'right');
      box.scale = { lo: lo, hi: hi, x0: Xd(x0), x1: Xd(x1) }; box.top = Yd(cy); box.bot = Yd(cy + ch);
      out.boxes.push(box);
    });
    ctx.restore(); out.off = off; out.full = h;
    out.at = function (x, y) {
      for (var i = 0; i < out.boxes.length; i++) { var b = out.boxes[i]; if (x < rect.x + b.x0 || x > rect.x + b.x1 || y < b.top || y > b.bot) continue;
        for (var q = 0; q < b.rows.length; q++) { var r = b.rows[q]; var best = null, bd = 9;
          r.dots.forEach(function (d) { var dd = Math.hypot(d.x - x, d.y - y); if (dd < bd) { bd = dd; best = d; } });
          if (best && bd <= 4) return { stat: b.stat, recording: r.recording, e: best.e, v: best.v };
          if (r.boxTop !== undefined && y >= r.boxTop - 3 && y <= r.boxBot + 3) return { stat: b.stat, recording: r.recording, box: r.B }; }
        return { stat: b.stat }; }
      return null;
    };
    return out;
  }

  // ------------------------------------------------------------------ the whole well
  // PORT of an_draw.js well (its curve, and since block 73 its histogram's bars; the quartile box is not drawn).
  // Rules: A4 (the Gaussian kernel density of block 67's kde), P1 (the data: a rug of the electrodes' values under
  // the curve), P3 (the quantity and unit at the axis's end), P4 (n).
  // Block 73: when data.histogram is given, its bars are drawn under the curve on the curve's axes as a density,
  // bar j's height counts[j] / (n x (edges[j+1] - edges[j])); the vertical scale's top is then the larger of the
  // curve's and the bars' largest density (an_draw.js well: one max over both), so both stay inside the plot.
  // Without data.histogram the drawing is as before block 73.
  // Block 74: with data.kde null and data.histogram given (the whole well with smoothing "Off", the frame's default)
  // the bars are drawn alone, on axes taken from the histogram: the horizontal one from its first to its last edge,
  // the vertical one topping at its largest density; with neither, the "no value" line as before.
  // data: {kde: kde() {xs, f, h, n} | null, statistics: statistics() {e: {stat: v}},
  //        histogram: histogram() {counts, edges, n} | null (optional)}
  // opt:  {colors, stat (the key whose values form the rug), excluded [e], label ("Firing rate [Hz]"), fmt(v)}
  // returns {curve [{x, y}], rug [{e, v, x}], bars [{j, a, b, k, d, x0, x1, y0, y1}], fmax, n,
  //          at(x, y) -> {x (the value), f (the curve's density nearest x; with the bars alone, the density of the
  //          bar holding x)}}
  function density(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    var K = data.kde, Hg = data.histogram, out = { curve: [], rug: [], bars: [], n: 0 }, fmt = opt.fmt || fmt3;
    var L0 = rect.x + 14, R0 = rect.x + rect.w - 14, top = rect.y + 22, base = rect.y + rect.h - 40;
    if (!K && !Hg) { text(ctx, F, opt.empty || 'no curve: fewer than two distinct values', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var xs = K ? seq(K.xs) : seq([]), f = K ? seq(K.f) : seq([]), fm = 0, i, lo, hi;
    if (K) { lo = xs.get(0); hi = xs.get(xs.n - 1); } else { var He0 = seq(Hg.edges); lo = He0.get(0); hi = He0.get(He0.n - 1); }
    for (i = 0; i < f.n; i++) if (f.get(i) > fm) fm = f.get(i);
    var hb = [];
    if (Hg) { var Hk = seq(Hg.counts), He = seq(Hg.edges), hn = num(Hg.n);
      for (i = 0; i < Hk.n; i++) { var ha = He.get(i), hz = He.get(i + 1), hk = Hk.get(i), hd = hn > 0 && hz > ha ? hk / (hn * (hz - ha)) : 0;
        hb.push({ j: i, a: ha, b: hz, k: hk, d: hd }); if (hd > fm) fm = hd; } }
    var X = linear(lo, hi, L0, R0), Y = function (v) { return base - (fm > 0 ? v / fm : 0) * (base - top); };
    out.fmax = fm;
    yTitle(ctx, F, rect, 'density', C);
    if (hb.length) { ctx.save(); ctx.beginPath(); ctx.rect(L0, top, R0 - L0, base - top); ctx.clip(); ctx.globalAlpha = 0.45; ctx.fillStyle = C.accent3;
      hb.forEach(function (q) { var x0 = X(q.a), x1 = X(q.b), y0 = Y(q.d); q.x0 = x0; q.x1 = x1; q.y0 = y0; q.y1 = base;
        if (q.k) ctx.fillRect(x0 + 1, y0, Math.max(1, x1 - x0 - 2), base - y0); out.bars.push(q); });
      ctx.restore(); }
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L0, base + 0.5); ctx.lineTo(R0, base + 0.5); ctx.stroke();
    if (K) { ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath();
      for (i = 0; i < xs.n; i++) { var px = X(xs.get(i)), py = Y(f.get(i)); if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py); out.curve.push({ x: px, y: py }); }
      ctx.stroke(); }
    if (data.statistics && opt.stat) { ctx.save(); ctx.strokeStyle = C.muted; ctx.globalAlpha = 0.6; ctx.lineWidth = 1; ctx.beginPath();
      idsOf(data.statistics).forEach(function (e) { if (inList(opt.excluded, e)) return; var s = byId(data.statistics, e), v = s ? num(s[opt.stat]) : NaN; if (!isFinite(v)) return;
        var x = X(v); ctx.moveTo(x, base + 3); ctx.lineTo(x, base + 9); out.rug.push({ e: e, v: v, x: x }); });
      ctx.stroke(); ctx.restore(); }
    out.n = K ? K.n : num(Hg.n);
    text(ctx, F, fmt(lo), L0, base + 18, C.muted, 10, 'left'); text(ctx, F, fmt(hi), R0, base + 18, C.muted, 10, 'right');
    text(ctx, F, 'n ' + out.n, L0, rect.y + rect.h - 9, C.muted, 9.5, 'left', true);
    if (opt.label) text(ctx, F, opt.label, R0, rect.y + rect.h - 9, C.muted, 10, 'right');
    out.at = function (x, y) { if (x < L0 || x > R0 || y < top || y > base + 10) return null; var v = X.inv(x), j = 0;
      if (!K) { for (i = 0; i < hb.length; i++) if (v >= hb[i].a && (v < hb[i].b || i === hb.length - 1)) return { x: v, f: hb[i].d }; return { x: v, f: 0 }; }
      for (i = 0; i < xs.n; i++) if (Math.abs(xs.get(i) - v) < Math.abs(xs.get(j) - v)) j = i; return { x: v, f: f.get(j) }; };
    return out;
  }

  // ------------------------------------------------------------------ the probe and the map
  // the device's place: square cells of side cs, centred in rect; grid row 0 at the bottom (an_draw.js _cellXY,
  // bench_draw.js mapGeo's cell size)
  function probeGeo(rect, grid) {
    var R = grid.rows, Cc = grid.cols, cs = Math.max(4, Math.floor(Math.min((rect.w - 4) / Cc, (rect.h - 4) / R)));
    var x0 = rect.x + Math.floor((rect.w - cs * Cc) / 2), y0 = rect.y + Math.floor((rect.h - cs * R) / 2);
    return { R: R, C: Cc, cs: cs, x0: x0, y0: y0, cell: function (r, c) { return { x: x0 + c * cs, y: y0 + (R - 1 - r) * cs }; } };
  }
  // G9: the OUTLINE of an electrode says its status -- analysed --ok solid; excluded by hand --flag solid with a
  // diagonal stroke; below the rate threshold --muted dashed; above the upper threshold --accent3 dotted; the
  // selected ones a second, thicker ring in --ink (an_draw.js outline)
  function outline(ctx, C, x, y, c, st, selected) {
    var m = Math.max(1, c * 0.12); ctx.save(); ctx.lineWidth = Math.max(1, Math.min(1.6, c / 14));
    ctx.strokeStyle = st === 'hand' ? C.flag : st === 'below' ? C.muted : st === 'above' ? C.accent3 : C.ok;
    ctx.setLineDash(st === 'below' ? [3, 2] : st === 'above' ? [1, 2] : []);
    ctx.strokeRect(x + m, y + m, c - 2 * m, c - 2 * m);
    if (st === 'hand') { ctx.setLineDash([]); ctx.beginPath(); ctx.moveTo(x + m, y + c - m); ctx.lineTo(x + c - m, y + m); ctx.stroke(); }
    if (selected) { ctx.setLineDash([]); ctx.strokeStyle = C.ink; ctx.lineWidth = Math.max(1.5, Math.min(2.5, c / 9)); ctx.strokeRect(x + 0.5, y + 0.5, c - 1, c - 1); }
    ctx.restore();
  }
  function cellHits(g, cells) { return function (x, y) { for (var i = 0; i < cells.length; i++) { var q = cells[i]; if (x >= q.x && x < q.x + g.cs && y >= q.y && y < q.y + g.cs) return q; } return null; }; }
  // PORT of an_draw.js probe and bench_draw.js pprobe. Rules: G9 (status outlines, selection ring), the focus a
  // small --accent square (an_draw.js), a region's centre a dot in the ink (bench_draw.js); ids written when the
  // cells are at least 22 px.
  // data: grid() {rows, cols, pitch_um, cell {e: [r, c]}}
  // opt:  {colors, status {e: 'ok'|'hand'|'below'|'above'}, selected [e], focus e, regions (regions() or [e]), showIds}
  // returns {geo, cells [{e, r, c, x, y}], at(x, y) -> {e, r, c, x, y} | null}
  function probe(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C);
    var g = probeGeo(rect, data), out = { geo: g, cells: [] }, st = opt.status || {}, centres = {};
    (opt.regions || []).forEach(function (q) { centres[String(typeof q === 'object' ? q.center : q)] = true; });
    idsOf(data.cell).forEach(function (e) {
      var rc = byId(data.cell, e), p = g.cell(rc[0], rc[1]), c = g.cs;
      if (opt.focus === e) { ctx.fillStyle = C.accent; ctx.fillRect(p.x + c * 0.3, p.y + c * 0.3, c * 0.4, c * 0.4); }
      outline(ctx, C, p.x, p.y, c, byId(st, e) || 'ok', inList(opt.selected, e));
      if (centres[String(e)]) { ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(p.x + c / 2, p.y + c / 2, Math.max(1.5, c * 0.12), 0, TAU); ctx.fill(); }
      if (opt.showIds && c >= 22) text(ctx, F, e, p.x + c / 2, p.y + c / 2, C.ink, Math.min(10, c / 3), 'center');
      out.cells.push({ e: e, r: rc[0], c: rc[1], x: p.x, y: p.y });
    });
    out.at = cellHits(g, out.cells);
    return out;
  }
  // PORT of an_draw.js map and bench_draw.js map. Rules: "The map across removed electrodes" with R1 (interpolated:
  // the colour field through the ramp, the opacity field as alpha over the ground, so that the ground shows at a
  // removed electrode; the opacity is never smoothed: block 67 gives it so), per-electrode mode (an analysed cell its
  // value's colour with a gap, a removed cell empty), G9 (every electrode keeps its outline: the removed ones' places
  // stay visible), C8 / P5 (a sequential ramp, never a rainbow), the scale's ends those of the values where M = 1.
  // Pixel (i, j) of the fields is centred at ((i + 0.5) ps, (j + 0.5) ps) from electrode (0, 0) (block 67
  // map_fields), i along the rows (drawn upward), j along the columns; its edges are rounded to whole pixels so that
  // neighbouring translucent pixels never overlap (the prototype's 0.4 px overlap doubled the alpha into seams).
  // data: map() {colour, opacity, filled, pixel_um, grid, V, M} | null
  // opt:  {colors, ramp ('seq1'), mode ('interp' | 'cells'), lo, hi (default: the values where M = 1), status,
  //        selected, focus, grid (grid(): needed only when data is null, to draw the outlines alone)}
  // returns {geo, lo, hi, pixels, alpha, cells, at(x, y) -> {e, r, c, v, M}}
  function map(ctx, rect, data, opt) {
    var C = opt.colors; clear(ctx, rect, C);
    var grid = data ? data.grid : opt.grid, out = { pixels: 0, alpha: 0, cells: [], lo: null, hi: null };
    if (!grid) { out.at = function () { return null; }; return out; }
    var g = probeGeo(rect, grid), cs = g.cs, rampName = opt.ramp || 'seq1', st = opt.status || {}; out.geo = g;
    var V = data ? mat(data.V) : null, M = data ? mat(data.M) : null, lo = num(opt.lo), hi = num(opt.hi), i, j;
    if (V && (!isFinite(lo) || !isFinite(hi))) { var a = Infinity, b = -Infinity;
      for (i = 0; i < V.R; i++) for (j = 0; j < V.C; j++) if (M.get(i, j) === 1) { var q = V.get(i, j); if (q < a) a = q; if (q > b) b = q; }
      if (!isFinite(lo)) lo = a; if (!isFinite(hi)) hi = b; }
    out.lo = lo; out.hi = hi;
    var U = function (x) { return hi > lo ? (x - lo) / (hi - lo) : 0.5; };
    var c00 = g.cell(0, 0), xc = c00.x + cs / 2, yc = c00.y + cs / 2;
    ctx.fillStyle = C.ground; ctx.fillRect(xc, yc - (grid.rows - 1) * cs, (grid.cols - 1) * cs, (grid.rows - 1) * cs);
    if (data && (opt.mode || 'interp') === 'interp') {
      var Cf = mat(data.colour), Of = mat(data.opacity), pw = Cf.R > 0 && grid.rows > 1 ? cs * (grid.rows - 1) / Cf.R : cs;
      for (i = 0; i < Cf.R; i++) for (j = 0; j < Cf.C; j++) {
        var al = Math.max(0, Math.min(1, Of.get(i, j))); if (!(al > 0)) continue; var col = ramp(C, rampName, U(Cf.get(i, j))); if (!col) continue;
        var ax = Math.round(xc + j * pw), bx = Math.round(xc + (j + 1) * pw), ay = Math.round(yc - (i + 1) * pw), by = Math.round(yc - i * pw);
        ctx.globalAlpha = al; ctx.fillStyle = col; ctx.fillRect(ax, ay, bx - ax, by - ay); out.pixels++; out.alpha += al;
      }
      ctx.globalAlpha = 1; out.pixelSide = pw;
    }
    idsOf(grid.cell).forEach(function (e) {
      var rc = byId(grid.cell, e), p = g.cell(rc[0], rc[1]), v = V ? V.get(rc[0], rc[1]) : NaN, m = M ? M.get(rc[0], rc[1]) : 0;
      if (data && opt.mode === 'cells' && m === 1) { ctx.fillStyle = ramp(C, rampName, U(v)); ctx.fillRect(p.x + 2, p.y + 2, cs - 4, cs - 4); }
      outline(ctx, C, p.x, p.y, cs, byId(st, e) || 'ok', inList(opt.selected, e));
      if (opt.focus === e) { ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.strokeRect(p.x - 1, p.y - 1, cs + 2, cs + 2); }
      out.cells.push({ e: e, r: rc[0], c: rc[1], x: p.x, y: p.y, v: m === 1 ? v : null, M: m });
    });
    out.at = cellHits(g, out.cells);
    return out;
  }

  // ------------------------------------------------------------------ legend pieces
  // legend.ramp: a colour scale (P3, R6, T9): the ramp as a horizontal bar in rect's upper part, its ends (or round
  // ticks) under it, the unit after the last; for 'div', lo = -c and hi = +c with 0 neutral. PORT of an_draw.js
  // ramp (the colours) and of the frames' map foot and raw-map scale (HTML there; a canvas piece here). opt: {colors, name, lo, hi, unit, ticks (bool),
  // fmt}. Returns {x0, x1, labels}.
  function legendRamp(ctx, rect, opt) {
    var C = opt.colors, F = fonts(opt), name = opt.name || 'seq1', lo = num(opt.lo), hi = num(opt.hi), fmt = opt.fmt || fmt3, unit = opt.unit ? ' ' + opt.unit : '';
    clear(ctx, rect, C);
    var bh = Math.min(10, rect.h / 2 - 2), x0 = rect.x + 4, x1 = rect.x + rect.w - 4, y0 = rect.y + 2, n = Math.max(2, Math.floor(x1 - x0)), i;
    for (i = 0; i < n; i++) { var u = i / (n - 1); ctx.fillStyle = name === 'div' ? ramp(C, 'div', 2 * u - 1) : ramp(C, name, u); ctx.fillRect(x0 + i, y0, 1.2, bh); }
    var L = linear(lo, hi, x0, x1), tk = opt.ticks && isFinite(lo) && isFinite(hi) ? ticks(lo, hi, Math.max(1, Math.floor((x1 - x0) / 60))) : [lo, hi];
    var labels = [], ty = y0 + bh + 8;
    var dv = name === 'div' && !opt.ticks;   // R6: the diverging scale's two ends "-c uV" and "+c uV"
    tk.forEach(function (t, k) { var last = k === tk.length - 1, s = dv ? (t > 0 ? '+' : '') + fmt(t) + unit : fmt(t) + (last ? unit : ''), x = L(t), wl = textW(ctx, F, s, 10, true), al = 'center';
      if (x - wl / 2 < rect.x) { al = 'left'; x = rect.x; } if (x + wl / 2 > rect.x + rect.w) { al = 'right'; x = rect.x + rect.w; }
      ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L(t), y0 + bh); ctx.lineTo(L(t), y0 + bh + 2); ctx.stroke();
      text(ctx, F, s, x, ty, C.muted, 10, al, true); labels.push(s); });
    return { x0: x0, x1: x1, labels: labels };
  }
  // legend.scaleBar (PORT of bench_draw.js scaleBar): a vertical bar of `value` (R6b) standing for value * ppu px, its bottom at y, its label at its
  // left. opt: {colors, value, ppu, unit}. Returns {len, label}.
  function legendBar(ctx, x, y, opt) {
    var C = opt.colors, F = fonts(opt), len = opt.value * opt.ppu, lab = String(opt.value) + ' ' + unitText(opt.unit);
    ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - len); ctx.stroke(); ctx.restore();
    text(ctx, F, lab, x - 6, y - len / 2, C.ink, 10, 'right'); return { len: len, label: lab };
  }

  root.SbiDraw = {
    version: 1,
    margins: { left: TL, right: TR, top: TT, bottom: TB, overlay: OVERLAY_R },
    // scales
    time: time, linear: linear, ticks: ticks, ramp: ramp, timePlot: function (rect, overlay) { var X = time(rect, 0, 1, overlay ? OVERLAY_R : 0); return { x0: X.x0, x1: X.x1, px: Math.max(1, Math.round(X.px)) }; },
    rawMode: rawMode, barValue: barValue, jit: jit, probeGeo: probeGeo, boxesNeed: boxesNeed,
    // drawings
    raster: raster, raw: raw, rawLines: rawLines, rawMap: rawMap, trace: trace, isiRows: isiRows, boxes: boxes,
    density: density, probe: probe, map: map,
    legend: { ramp: legendRamp, scaleBar: legendBar }
  };
  // ==================================================================== block 54: the session's page
  // The drawings the session's page needs and block 72 does not have (SPEC block 54). Each is a PORT of the approved
  // frames of the first canvas (docs/tool/prototype/viewer/gen2.py: device_svg, strip_svg, hist_svg, timeline_svg,
  // curves_svg, trials_svg; gen3.py: the guided screen's probe and its posterior rows) from SVG to the canvas, on the
  // data the session engine returns (blocks 49 and 76). They compute nothing but geometry, as block 72's.

  // the ends of a parameter's axis: its bounds when the bundle declares them, else the unit box [0, 1] (sec. 2.8,
  // "Display of a parameter")
  function axisOf(bounds) {
    if (bounds && bounds.length === 2 && isFinite(num(bounds[0])) && isFinite(num(bounds[1])) && num(bounds[1]) > num(bounds[0])) return [num(bounds[0]), num(bounds[1])];
    return [0, 1];
  }
  // the strip shared by `interval` and `marginal` (gen2.py strip_svg: a hairline axis, the 90 % interval as a
  // rounded bar of the accent at 0.3, the median a 2 px mark of the accent, the values as dots above it); the axis's
  // two ends under it, the unit after the last (P3)
  function strip(ctx, F, rect, C, ax, Q, vals, flags, opt) {
    var xL = rect.x + 8, xR = rect.x + rect.w - 8, X = linear(ax[0], ax[1], xL, xR), h = rect.h;
    var sTop = rect.y + 3, sBot = rect.y + Math.max(10, Math.round(h * 0.42)), yb = rect.y + Math.round(h * 0.62), labY = rect.y + h - 6;
    var out = { X: X, lo: ax[0], hi: ax[1], dots: [], bar: null };
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(xL, yb + 0.5); ctx.lineTo(xR, yb + 0.5); ctx.stroke();
    var q05 = num(Q.q05), q50 = num(Q.q50), q95 = num(Q.q95);
    if (isFinite(q05) && isFinite(q95)) {
      var a = Math.max(xL, X(q05)), b = Math.min(xR, X(q95)), bh = Math.max(4, Math.min(8, h * 0.16));
      ctx.save(); ctx.globalAlpha = 0.3; ctx.fillStyle = C.accent; ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(a, yb - bh / 2, Math.max(1, b - a), bh, bh / 2); else ctx.rect(a, yb - bh / 2, Math.max(1, b - a), bh);
      ctx.fill(); ctx.restore(); out.bar = { x05: a, x95: b };
    }
    if (isFinite(q50)) { var xm = X(q50), mh = Math.max(10, Math.min(20, h * 0.38)); ctx.fillStyle = C.accent; ctx.fillRect(xm - 1, yb - mh / 2, 2, mh); if (out.bar) out.bar.x50 = xm; }
    var S = seq(vals), mid = (sTop + sBot) / 2, half = (sBot - sTop) / 2, rr = opt.r || 1.8;
    for (var i = 0; i < S.n; i++) {
      var v = S.get(i); if (!isFinite(v)) continue;
      var x = Math.max(xL, Math.min(xR, X(v))), y = mid + jit(i + 1) / 0.35 * half * 0.9, fl = !!(flags && flags[i]);
      if (fl) {   // a flagged window: a hollow triangle in the attention colour (sec. 2.8: never by colour alone)
        ctx.strokeStyle = C.flag; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.moveTo(x, y - 3.6); ctx.lineTo(x + 3.4, y + 2.6); ctx.lineTo(x - 3.4, y + 2.6); ctx.lineTo(x, y - 3.6); ctx.stroke();
      } else { ctx.save(); ctx.globalAlpha = opt.alpha || 0.55; ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(x, y, rr, 0, TAU); ctx.fill(); ctx.restore(); }
      out.dots.push({ i: i, v: v, x: x, y: y, flag: fl });
    }
    var fmt = opt.fmt || fmt3, unit = opt.unit && opt.unit !== '1' ? ' ' + opt.unit : '';
    text(ctx, F, fmt(ax[0]), xL, labY, C.muted, 10, 'left', true);
    text(ctx, F, fmt(ax[1]) + unit, xR, labY, C.muted, 10, 'right', true);
    out.at = function (px, py) { var best = null, bd = 6; out.dots.forEach(function (d) { var dd = Math.max(Math.abs(d.x - px), Math.abs(d.y - py)); if (dd <= bd) { bd = dd; best = d; } });
      return best ? { i: best.i, v: best.v, flag: best.flag } : null; };
    return out;
  }

  // interval: the guided layer's headline of one parameter (sec. 2.8, D-184 (4); PORT of gen2.py strip_svg as the
  // guided screen of gen3.py draws it): the pooled 90 % interval as a bar and the pooled median as a mark on the
  // parameter's axis (its bounds, else [0, 1]), the windows' own medians as dots in a strip above, the windows the
  // gate flags as hollow triangles in the attention colour. The caption ("Bar: 90% interval . mark: median . dots:
  // each window's median") is the page's (P9).
  // data: one entry of infer()["parameters"] {name, unit, bounds, pooled {q05, q50, q95}, windows_q50 [n]} and,
  //       optionally, flag: infer()["gate"]["flag"] [n] (true where the window is flagged)
  // opt:  {colors, fmt (the axis's ends), r}
  // returns {X, lo, hi, bar {x05, x50, x95}, dots [{i, v, x, y, flag}], at(x, y) -> {i, v, flag} | null}
  function interval(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    return strip(ctx, F, rect, C, axisOf(data.bounds), data.pooled || {}, data.windows_q50, data.flag || null, { unit: data.unit, fmt: opt.fmt, r: opt.r });
  }

  // marginal: one window's posterior of one parameter (sec. 2.8, the standard layer's "each window's posterior";
  // PORT of gen2.py hist_svg, drawn as the draws themselves (P1: the data, not a summary of it) with the window's
  // 90 % interval and median under them, on the same axis as the headline).
  // data: {values: the window's draws of the parameter [m] (window_posterior()["draws"][:, j]), q05, q50, q95,
  //       bounds, unit}
  // opt:  {colors, fmt}
  // returns as interval's, the dots being the draws
  function marginal(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    return strip(ctx, F, rect, C, axisOf(data.bounds), data, data.values, null, { unit: data.unit, fmt: opt.fmt, r: 1.3, alpha: 0.4 });
  }

  // pairs: two parameters' draws of one window against each other (sec. 2.8, "marginals and pairs"; the frames'
  // "Pairs" button): every draw a dot; each axis the parameter's bounds (else [0, 1]) with its ends and, at its end,
  // the parameter's name and unit (P3).
  // data: {x [m], y [m], xb, yb (bounds or null), xname, yname, xunit, yunit}
  // opt:  {colors, fmt}
  // returns {n, X, Y, at(x, y) -> {k, x, y} | null}
  function pairs(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), fmt = opt.fmt || fmt3; clear(ctx, rect, C); data = data || {};
    var ax = axisOf(data.xb), ay = axisOf(data.yb), side = Math.max(20, Math.min(rect.w - 56, rect.h - 48));
    var x0 = rect.x + 44, y0 = rect.y + 14, X = linear(ax[0], ax[1], x0, x0 + side), Y = linear(ay[0], ay[1], y0 + side, y0);
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x0 - 0.5, y0); ctx.lineTo(x0 - 0.5, y0 + side + 0.5); ctx.lineTo(x0 + side, y0 + side + 0.5); ctx.stroke();
    var u = function (s) { return s && s !== '1' ? ' [' + s + ']' : ''; };
    text(ctx, F, fmt(ax[0]), x0, y0 + side + 10, C.muted, 10, 'left', true); text(ctx, F, fmt(ax[1]), x0 + side, y0 + side + 10, C.muted, 10, 'right', true);
    text(ctx, F, (data.xname || '') + u(data.xunit), x0 + side / 2, y0 + side + 24, C.muted, 10, 'center');
    text(ctx, F, fmt(ay[0]), x0 - 6, y0 + side - 4, C.muted, 10, 'right', true); text(ctx, F, fmt(ay[1]), x0 - 6, y0 + 4, C.muted, 10, 'right', true);
    text(ctx, F, (data.yname || '') + u(data.yunit), x0 + 4, rect.y + 5, C.muted, 10, 'left');
    var Sx = seq(data.x), Sy = seq(data.y), n = Math.min(Sx.n, Sy.n), pts = [];
    ctx.save(); ctx.globalAlpha = 0.45; ctx.fillStyle = C.ink;
    for (var k = 0; k < n; k++) { var a = Sx.get(k), b = Sy.get(k); if (!isFinite(a) || !isFinite(b)) continue; var px = X(a), py = Y(b); ctx.beginPath(); ctx.arc(px, py, 1.4, 0, TAU); ctx.fill(); pts.push({ k: k, x: px, y: py }); }
    ctx.restore();
    return { n: pts.length, X: X, Y: Y, at: function (px, py) { for (var i = 0; i < pts.length; i++) if (Math.abs(pts[i].x - px) <= 3 && Math.abs(pts[i].y - py) <= 3) return { k: pts[i].k, x: Sx.get(pts[i].k), y: Sy.get(pts[i].k) }; return null; } };
  }

  // windowGrid: the windows of a span, one row per subregion (PORT of gen2.py timeline_svg): a window a rounded cell
  // of the accent at 0.3 placed by its index within its subregion; a flagged window a cell of the attention colour
  // at full opacity with a triangle above it (never by colour alone); the selected window framed in the ink; each
  // row's subregion number (index + 1) at its left.
  // data: windows() {subregion [n], window_idx [n], t_start_s [n]} (or infer()["windows"]), optionally flag [n] and
  //       n_sub (the number of subregions; else the largest index + 1)
  // opt:  {colors, selected (a row of the list, or null)}
  // returns {cells [{i, sub, idx, t, x, y, w, h, flag}], rows, cols, at(x, y) -> cell | null}
  function windowGrid(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    var Su = seq(data.subregion), Wi = seq(data.window_idx), Ts = seq(data.t_start_s), n = Su.n, i, rows = num(data.n_sub), cols = 0;
    if (!isFinite(rows)) { rows = 0; for (i = 0; i < n; i++) rows = Math.max(rows, Su.get(i) + 1); }
    for (i = 0; i < n; i++) cols = Math.max(cols, Wi.get(i) + 1);
    var out = { cells: [], rows: rows, cols: cols };
    if (!n || !rows) { text(ctx, F, opt.empty || 'no window', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var left = rect.x + 24, top = rect.y + 10, rowh = Math.max(14, Math.min(30, (rect.h - 12) / rows)), ch = Math.max(6, Math.min(12, rowh - 10));
    var cw = Math.max(2, (rect.x + rect.w - 6 - left) / Math.max(1, cols)), gap = cw > 8 ? 3 : cw > 4 ? 1 : 0;
    for (var r = 0; r < rows; r++) text(ctx, F, r + 1, rect.x + 4, top + r * rowh + ch / 2, C.ink, 11, 'left');
    for (i = 0; i < n; i++) {
      var s = Su.get(i), k = Wi.get(i), x = left + k * cw, y = top + s * rowh, w = Math.max(1, cw - gap), fl = !!(data.flag && data.flag[i]);
      ctx.save(); ctx.globalAlpha = fl ? 1 : 0.3; ctx.fillStyle = fl ? C.flag : C.accent; ctx.beginPath();
      if (ctx.roundRect && w > 4) ctx.roundRect(x, y, w, ch, 2); else ctx.rect(x, y, w, ch); ctx.fill(); ctx.restore();
      if (fl) { ctx.fillStyle = C.flag; ctx.beginPath(); ctx.moveTo(x + w / 2 - 4, y - 2); ctx.lineTo(x + w / 2, y - 8); ctx.lineTo(x + w / 2 + 4, y - 2); ctx.fill(); }
      if (opt.selected === i) { ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.strokeRect(x - 2.5, y - 2.5, w + 5, ch + 5); }
      out.cells.push({ i: i, sub: s, idx: k, t: Ts.get(i), x: x, y: y, w: w, h: ch, flag: fl });
    }
    out.at = function (px, py) { for (var j = 0; j < out.cells.length; j++) { var q = out.cells[j]; if (px >= q.x - gap / 2 && px <= q.x + q.w + gap / 2 && py >= q.y - 4 && py <= q.y + q.h + 4) return q; } return null; };
    return out;
  }

  // members: the per-network values of one window (sec. 2.8's expert row "per member: the gate's values"; the
  // Expert frame's "This window, by network"): one row per network, its gate p a dot on a common axis [0, 1] (P2),
  // the gate's alpha a dashed vertical line; the network's number at the row's left; the axis's ends under it and
  // its quantity "gate p" at its end (P3). The table of the numbers is the page's.
  // data: {members: window_posterior()["members"] [{member, gate_p, ...}], alpha}
  // opt:  {colors}
  // returns {rows [{member, p, x, y}], at(x, y) -> row | null}
  function members(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    var M = data.members || [], x0 = rect.x + 58, x1 = rect.x + rect.w - 10, X = linear(0, 1, x0, x1), out = { rows: [] };
    if (!M.length) { text(ctx, F, opt.empty || 'no network', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var top = rect.y + 8, bot = rect.y + rect.h - 22, rh = (bot - top) / M.length;
    var al = num(data.alpha);
    if (isFinite(al)) { ctx.save(); ctx.strokeStyle = C.flag; ctx.setLineDash([3, 3]); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(al) + 0.5, top); ctx.lineTo(X(al) + 0.5, bot); ctx.stroke(); ctx.restore(); }
    M.forEach(function (m, k) {
      var y = top + (k + 0.5) * rh, p = num(m.gate_p);
      ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x0, y + 0.5); ctx.lineTo(x1, y + 0.5); ctx.stroke();
      text(ctx, F, 'network ' + (num(m.member) + 1), rect.x + 4, y, C.ink, 11, 'left');
      if (isFinite(p)) { ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(X(p), y, 3.2, 0, TAU); ctx.fill(); }
      out.rows.push({ member: m.member, p: p, x: isFinite(p) ? X(p) : null, y: y });
    });
    ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(x0, bot + 0.5); ctx.lineTo(x1, bot + 0.5); ctx.stroke();
    text(ctx, F, '0', x0, bot + 10, C.muted, 10, 'left', true); text(ctx, F, '1 gate p', x1, bot + 10, C.muted, 10, 'right', true);
    if (isFinite(al)) { var la = 'alpha ' + fmt3(al), wl = textW(ctx, F, la, 10, true), xa = X(al); if (xa - wl / 2 > x0 + 12 && xa + wl / 2 < x1 - 58) text(ctx, F, la, xa, bot + 10, C.muted, 10, 'center', true); }
    out.at = function (px, py) { for (var j = 0; j < out.rows.length; j++) if (Math.abs(out.rows[j].y - py) <= rh / 2) return out.rows[j]; return null; };
    return out;
  }

  // the axes of a curve plot (curves, trials): x and y ends under and beside the plot, the quantities at the ends
  function xyAxes(ctx, F, C, P, xl, xr, yl, yh, xname, yname) {
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(P.x0 - 0.5, P.y0); ctx.lineTo(P.x0 - 0.5, P.y1 + 0.5); ctx.lineTo(P.x1, P.y1 + 0.5); ctx.stroke();
    text(ctx, F, xl, P.x0, P.y1 + 10, C.muted, 10, 'left', true); text(ctx, F, xr + ' ' + xname, P.x1, P.y1 + 10, C.muted, 10, 'right', true);
    text(ctx, F, yh, P.x0 - 5, P.y0 + 4, C.muted, 10, 'right', true); text(ctx, F, yl, P.x0 - 5, P.y1 - 4, C.muted, 10, 'right', true);
    text(ctx, F, yname, P.x0 + 4, P.y0 - 8, C.muted, 10, 'left');
  }
  function rangeOf(lists) { var lo = Infinity, hi = -Infinity; lists.forEach(function (L) { var S = seq(L); for (var i = 0; i < S.n; i++) { var v = S.get(i); if (isFinite(v)) { if (v < lo) lo = v; if (v > hi) hi = v; } } }); return isFinite(lo) ? [lo, hi] : null; }

  // curves: each network's training curve (sec. 2.8's expert row "the model's training: each network's training
  // curve"; PORT of gen2.py curves_svg): one line per network against the epoch, the networks told apart by their
  // dash (never by colour alone), in the ink at 0.8; a missing value (null) breaks the line. The y axis spans the
  // values drawn.
  // data: {members: [{epoch [K], <key> [K]}] (block 48's training/member_<k>.json, as model()["training"]["members"]),
  //       key (default "val_npe"), yname}
  // opt:  {colors, fmt}
  // returns {lines [{member, points}], lo, hi, at(x, y) -> {member, epoch, v} | null}
  function curves(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), fmt = opt.fmt || fmt3; clear(ctx, rect, C); data = data || {};
    var key = data.key || 'val_npe', M = data.members || [], out = { lines: [] };
    var ys = M.map(function (m) { return m[key]; }), xs = M.map(function (m) { return m.epoch; }), ry = rangeOf(ys), rx = rangeOf(xs);
    if (!ry || !rx) { text(ctx, F, opt.empty || 'no curve', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var P = { x0: rect.x + 46, x1: rect.x + rect.w - 10, y0: rect.y + 20, y1: rect.y + rect.h - 20 };
    var X = linear(rx[0], rx[1], P.x0, P.x1), Y = linear(ry[0], ry[1], P.y1, P.y0);
    xyAxes(ctx, F, C, P, fmt(rx[0]), fmt(rx[1]), fmt(ry[0]), fmt(ry[1]), 'epoch', data.yname || 'validation loss');
    var dash = [[], [6, 3], [2, 3], [8, 3, 2, 3], [1, 4]];
    M.forEach(function (m, k) {
      var Ex = seq(m.epoch), Vy = seq(m[key]), pts = [], on = false;
      ctx.save(); ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.8; ctx.lineWidth = 1.2; ctx.setLineDash(dash[k % dash.length]); ctx.beginPath();
      for (var i = 0; i < Math.min(Ex.n, Vy.n); i++) { var e = Ex.get(i), v = Vy.get(i); if (!isFinite(e) || !isFinite(v)) { on = false; continue; }
        var px = X(e), py = Y(v); if (on) ctx.lineTo(px, py); else ctx.moveTo(px, py); on = true; pts.push({ e: e, v: v, x: px, y: py }); }
      ctx.stroke(); ctx.restore();
      if (pts.length === 1) { ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(pts[0].x, pts[0].y, 2, 0, TAU); ctx.fill(); }
      out.lines.push({ member: k, points: pts.length });
      out['_' + k] = pts;
    });
    out.lo = ry[0]; out.hi = ry[1];
    out.at = function (px, py) { var best = null, bd = 6; M.forEach(function (m, k) { (out['_' + k] || []).forEach(function (q) { var d = Math.max(Math.abs(q.x - px), Math.abs(q.y - py)); if (d <= bd) { bd = d; best = { member: k, epoch: q.e, v: q.v }; } }); }); return best; };
    return out;
  }

  // trials: the hyper-parameter search's trials (sec. 2.8's expert row "the search's trials"; PORT of gen2.py
  // trials_svg): each trial a dot at its objective in the order the search lists them; the trial the networks were
  // refitted from (search.json's "chosen", the search's own record) a diamond in the attention colour; a trial
  // without a value is not drawn (its count is the page's).
  // data: block 48's training/search.json {objective, trials [{trial_id, status, nll}], chosen}
  // opt:  {colors, fmt}
  // returns {dots, chosen {x, y} | null, at(x, y) -> {trial_id, v, status} | null}
  function trials(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt), fmt = opt.fmt || fmt3; clear(ctx, rect, C); data = data || {};
    var T = data.trials || [], key = data.objective || 'nll', out = { dots: 0, chosen: null }, pts = [];
    var vals = T.map(function (t) { return t ? num(t[key]) : NaN; }), r = rangeOf([vals]);
    if (!r) { text(ctx, F, opt.empty || 'no trial', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var P = { x0: rect.x + 46, x1: rect.x + rect.w - 10, y0: rect.y + 20, y1: rect.y + rect.h - 20 };
    var X = linear(1, Math.max(2, T.length), P.x0 + 4, P.x1 - 4), Y = linear(r[0], r[1], P.y1 - 4, P.y0 + 4);
    xyAxes(ctx, F, C, P, '1', String(T.length), fmt(r[0]), fmt(r[1]), 'trial', key === 'nll' ? 'validation loss of the trial' : key);
    T.forEach(function (t, i) {
      var v = vals[i]; if (!isFinite(v)) return; var x = X(i + 1), y = Y(v), ch = data.chosen !== undefined && data.chosen !== null && t.trial_id === data.chosen;
      if (ch) { ctx.fillStyle = C.flag; ctx.beginPath(); ctx.moveTo(x, y - 5.5); ctx.lineTo(x + 5.5, y); ctx.lineTo(x, y + 5.5); ctx.lineTo(x - 5.5, y); ctx.fill(); out.chosen = { x: x, y: y }; }
      else { ctx.save(); ctx.globalAlpha = 0.55; ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(x, y, 2.2, 0, TAU); ctx.fill(); ctx.restore(); }
      out.dots++; pts.push({ x: x, y: y, t: t, v: v });
    });
    out.at = function (px, py) { for (var i = 0; i < pts.length; i++) if (Math.abs(pts[i].x - px) <= 4 && Math.abs(pts[i].y - py) <= 4) return { trial_id: pts[i].t.trial_id, v: pts[i].v, status: pts[i].t.status }; return null; };
    return out;
  }

  // device: the electrodes at their positions (sec. 2.8, "the device with its electrodes, those used, the
  // subregions"; PORT of gen2.py device_svg and of the guided screen's probe in gen3.py): each electrode a disc whose
  // colour is a statistic's on the sequential ramp seq1 (P5; its bar is the page's legend), or, without a
  // statistic, the accent for a member of a subregion and the muted ink, smaller, for the others; each subregion's
  // members framed by a rounded rectangle numbered index + 1 (the selected one in the ink, thicker); an electrode
  // excluded by hand outlined in the attention colour with a diagonal stroke (G9); the selected electrode a ring in
  // the ink. Positions are block 46's (describe()["recording"]["electrodes"]), y upward; the drawing keeps their
  // aspect.
  // data: {electrodes [{id, x, y}], values {id: v} | null, regions: subregions() | null}
  // opt:  {colors, lo, hi (the ramp's ends; default the values' range), excluded [id], selected id, region (index
  //        framed in the ink), showIds}
  // returns {cells [{e, x, y, r}], lo, hi, at(x, y) -> {e, x, y, r} | null}
  function device(ctx, rect, data, opt) {
    var C = opt.colors, F = fonts(opt); clear(ctx, rect, C); data = data || {};
    var E = data.electrodes || [], out = { cells: [], lo: null, hi: null };
    if (!E.length) { text(ctx, F, opt.empty || 'no electrode', rect.x + rect.w / 2, rect.y + rect.h / 2, C.muted, 11, 'center'); out.at = function () { return null; }; return out; }
    var xs = E.map(function (e) { return num(e.x); }), ys = E.map(function (e) { return num(e.y); });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    // the pitch: the smallest positive distance between two electrodes' coordinates along an axis (the disc's size)
    var pitch = Infinity; [xs, ys].forEach(function (L) { var u = L.slice().sort(function (a, b) { return a - b; }); for (var i = 1; i < u.length; i++) { var d = u[i] - u[i - 1]; if (d > 1e-9 && d < pitch) pitch = d; } });
    if (!isFinite(pitch)) pitch = Math.max(x1 - x0, y1 - y0, 1);
    var spanX = x1 - x0 + pitch, spanY = y1 - y0 + pitch, k = Math.min((rect.w - 8) / spanX, (rect.h - 8) / spanY);
    var ox = rect.x + (rect.w - spanX * k) / 2 + pitch * k / 2, oy = rect.y + (rect.h - spanY * k) / 2 + pitch * k / 2;
    var PX = function (x) { return ox + (x - x0) * k; }, PY = function (y) { return oy + (y1 - y) * k; }, R = Math.max(2, pitch * k * 0.36);
    var V = data.values || null, lo = num(opt.lo), hi = num(opt.hi);
    if (V && (!isFinite(lo) || !isFinite(hi))) { var a = Infinity, b = -Infinity; E.forEach(function (e) { var v = num(byId(V, e.id)); if (isFinite(v)) { if (v < a) a = v; if (v > b) b = v; } }); if (!isFinite(lo)) lo = a; if (!isFinite(hi)) hi = b; }
    out.lo = isFinite(lo) ? lo : null; out.hi = isFinite(hi) ? hi : null;
    var member = {}; (data.regions || []).forEach(function (q) { (q.members || []).forEach(function (m) { member[String(m)] = q.index; }); });
    (data.regions || []).forEach(function (q) {
      var ms = E.filter(function (e) { return (q.members || []).some(function (m) { return +m === +e.id; }); }); if (!ms.length) return;
      var ax = Math.min.apply(null, ms.map(function (e) { return PX(num(e.x)); })) - R - 3, bx = Math.max.apply(null, ms.map(function (e) { return PX(num(e.x)); })) + R + 3;
      var ay = Math.min.apply(null, ms.map(function (e) { return PY(num(e.y)); })) - R - 3, by = Math.max.apply(null, ms.map(function (e) { return PY(num(e.y)); })) + R + 3;
      var sel = opt.region === q.index; ctx.strokeStyle = sel ? C.ink : C.hair2 || C.line; ctx.lineWidth = sel ? 1.5 : 1; ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(ax, ay, bx - ax, by - ay, 4); else ctx.rect(ax, ay, bx - ax, by - ay); ctx.stroke();
      text(ctx, F, q.index + 1, ax + 3, ay + 7, C.ink, 10, 'left');
    });
    E.forEach(function (e) {
      var x = PX(num(e.x)), y = PY(num(e.y)), id = e.id, ex = inList(opt.excluded, id), inR = member[String(id)] !== undefined, col;
      if (V) { var v = num(byId(V, id)); col = isFinite(v) ? ramp(C, 'seq1', hi > lo ? (v - lo) / (hi - lo) : 0.5) : null; }
      else col = inR ? C.accent : null;
      if (col) { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, inR || V ? R : R * 0.6, 0, TAU); ctx.fill(); }
      else { ctx.save(); ctx.globalAlpha = 0.45; ctx.fillStyle = C.muted; ctx.beginPath(); ctx.arc(x, y, R * 0.55, 0, TAU); ctx.fill(); ctx.restore(); }
      if (ex) { ctx.strokeStyle = C.flag; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.arc(x, y, R, 0, TAU); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x - R * 0.7, y + R * 0.7); ctx.lineTo(x + R * 0.7, y - R * 0.7); ctx.stroke(); }
      if (opt.selected !== undefined && opt.selected !== null && +opt.selected === +id) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, R + 2.5, 0, TAU); ctx.stroke(); }
      if (opt.showIds && R >= 9) text(ctx, F, id, x, y, C.ink, Math.min(10, R), 'center');
      out.cells.push({ e: id, x: x, y: y, r: R });
    });
    out.at = function (px, py) { for (var i = 0; i < out.cells.length; i++) { var q = out.cells[i]; if (Math.abs(q.x - px) <= q.r + 2 && Math.abs(q.y - py) <= q.r + 2) return q; } return null; };
    return out;
  }

  // block 54's functions join window.SbiDraw (the object above is block 72's and stays as it is)
  var SD54 = root.SbiDraw;
  SD54.interval = interval; SD54.marginal = marginal; SD54.pairs = pairs; SD54.windowGrid = windowGrid;
  SD54.members = members; SD54.curves = curves; SD54.trials = trials; SD54.device = device; SD54.axisOf = axisOf;
})(typeof window !== 'undefined' ? window : globalThis);
