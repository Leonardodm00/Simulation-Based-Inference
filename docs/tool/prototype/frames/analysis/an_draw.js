// The data-analysis layout's drawings on Canvas 2-D (Analysis.dc.html): the probe, the map, the whole well, the
// spike train, the raster, the pooled trace, the ISI view, the waiting mark. Pure functions of (ctx, w, h, pal, M);
// each returns what it drew where, so that the component can answer the pointer and the check can verify the
// geometry. pal: the palette's tokens (shared/palettes.json) as colours. No "{{" and no closing script tag (inlined).
function analysisDraw(logoSpinner) {
  var TL = 46, TR = 12, TT = 8, TB = 20;
  function hex(c) { c = String(c).replace('#', ''); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; }
  // a value on one sequential ramp of seven steps (step 1 the least): linear between neighbouring steps in sRGB
  function ramp(steps, u) { if (u === null || u === undefined || !isFinite(u)) return null; u = Math.max(0, Math.min(1, u));
    var x = u * (steps.length - 1), i = Math.min(steps.length - 2, Math.floor(x)), f = x - i, A = hex(steps[i]), B = hex(steps[i + 1]);
    return 'rgb(' + Math.round(A[0] + (B[0] - A[0]) * f) + ',' + Math.round(A[1] + (B[1] - A[1]) * f) + ',' + Math.round(A[2] + (B[2] - A[2]) * f) + ')'; }
  function clear(ctx, w, h, pal) { ctx.clearRect(0, 0, w, h); ctx.fillStyle = pal.surface; ctx.fillRect(0, 0, w, h); }
  function text(ctx, s, x, y, col, size, align) { ctx.fillStyle = col; ctx.font = (size || 11) + 'px Inter, system-ui, sans-serif'; ctx.textAlign = align || 'left'; ctx.textBaseline = 'middle'; ctx.fillText(String(s), x, y); }
  function waiting(ctx, w, h, pal, W) {
    ctx.save(); ctx.globalAlpha = 0.86; ctx.fillStyle = pal.surface; ctx.fillRect(0, 0, w, h); ctx.restore();
    var Rr = Math.min(26, Math.max(12, Math.min(w, h) / 8));
    logoSpinner(ctx, w / 2, h / 2 - 12, Rr, W.t, pal.accent, W.calm);
    text(ctx, W.label, w / 2, h / 2 + Rr + 2, pal.ink, 12, 'center');
    text(ctx, W.note, w / 2, h / 2 + Rr + 18, pal.muted, 10.5, 'center');
  }
  function mark(ctx, w, h, pal, W) { ctx.clearRect(0, 0, w, h); if (!W) return; logoSpinner(ctx, w / 2, h / 2, Math.min(w, h) / 2 - 1, W.t, pal.accent, W.calm); }
  function nice(lo, hi) { var d = hi - lo; if (!(d > 0)) return [lo]; var p = Math.pow(10, Math.floor(Math.log10(d / 4))), s = [1, 2, 5, 10].map(function (k) { return k * p; }).filter(function (k) { return d / k <= 6; })[0] || 10 * p, out = [];
    for (var t = Math.ceil(lo / s) * s; t <= hi + 1e-12; t += s) out.push(Math.round(t / s) * s); return out; }
  function tfmt(t, d) { return d < 0.1 ? t.toFixed(3) : d < 2 ? t.toFixed(2) : d < 20 ? t.toFixed(1) : t.toFixed(0); }
  function timeAxis(ctx, w, h, pal, v0, v1) { var pw = w - TL - TR, X = function (t) { return TL + (t - v0) / (v1 - v0) * pw; };
    ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL, h - TB + 0.5); ctx.lineTo(w - TR, h - TB + 0.5); ctx.stroke();
    nice(v0, v1).forEach(function (t) { var x = X(t); if (x < TL - 0.5 || x > w - TR + 0.5) return; ctx.beginPath(); ctx.moveTo(x, h - TB); ctx.lineTo(x, h - TB + 4); ctx.stroke(); text(ctx, tfmt(t, v1 - v0), x, h - TB + 11, pal.muted, 10, 'center'); });
    text(ctx, 's', w - TR, h - TB + 11, pal.muted, 10, 'right'); return X; }
  // the marks of a hole (shapes, not only colour): by hand a cross, below a dashed outline, above a triangle,
  // undefined a small ring; every hole is left unfilled (never coloured as zero)
  function holeMark(ctx, pal, x, y, c, kind) { var m = c / 2, cx = x + m, cy = y + m, r = c * 0.3;
    ctx.save(); ctx.lineWidth = 1.2;
    if (kind === 'hand') { ctx.strokeStyle = pal.flag; ctx.beginPath(); ctx.moveTo(cx - r, cy - r); ctx.lineTo(cx + r, cy + r); ctx.moveTo(cx + r, cy - r); ctx.lineTo(cx - r, cy + r); ctx.stroke(); }
    else if (kind === 'below') { ctx.strokeStyle = pal.muted; ctx.setLineDash([2, 2]); ctx.strokeRect(x + 2.5, y + 2.5, c - 5, c - 5); }
    else if (kind === 'above') { ctx.strokeStyle = pal.flag; ctx.beginPath(); ctx.moveTo(cx, cy - r); ctx.lineTo(cx + r, cy + r); ctx.lineTo(cx - r, cy + r); ctx.closePath(); ctx.stroke(); }
    else { ctx.strokeStyle = pal.muted; ctx.beginPath(); ctx.arc(cx, cy, Math.max(1.5, r * 0.5), 0, 6.283185307); ctx.stroke(); }
    ctx.restore(); }
  // ------------------------------------------------------------------ the probe
  // M: {L, ids, cellXY(e), status {e: ok|hand|below|above}, sel {e: true}, focus, rect, showIds, pitchLabel, wait}
  function probe(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var L = M.L, c = L.cell, out = { cells: [] };
    M.ids.forEach(function (e) { var q = M.cellXY(e), st = M.status[e], cx = q.x + c / 2, cy = q.y + c / 2;
      if (st === 'ok') { ctx.fillStyle = pal.line; ctx.beginPath(); ctx.arc(cx, cy, c * 0.34, 0, 6.283185307); ctx.fill(); }
      else holeMark(ctx, pal, q.x, q.y, c, st);
      if (M.sel[e]) { ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.5; ctx.strokeRect(q.x + 1, q.y + 1, c - 2, c - 2); }
      if (M.focus === e) { ctx.strokeStyle = pal.accent; ctx.lineWidth = 2; ctx.strokeRect(q.x - 1, q.y - 1, c + 2, c + 2); }
      if (M.showIds && c >= 22) text(ctx, e, cx, cy, pal.ink, Math.min(10, c / 3), 'center');
      out.cells.push({ e: e, x: q.x, y: q.y, c: c }); });
    if (M.rect) { ctx.save(); ctx.setLineDash([4, 3]); ctx.strokeStyle = pal.accent; ctx.lineWidth = 1; ctx.strokeRect(M.rect[0], M.rect[1], M.rect[2] - M.rect[0], M.rect[3] - M.rect[1]); ctx.restore(); }
    var yb = L.y0 + L.P * c + 10; ctx.strokeStyle = pal.muted; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(L.x0, yb); ctx.lineTo(L.x0 + c, yb); ctx.stroke();
    text(ctx, M.pitchLabel, L.x0 + c + 6, yb, pal.muted, 10, 'left');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the map
  // M: {L, ids, cellXY, val {e}, hole {e: kind | null}, lo, hi, steps (the ramp), mode, img (interp) | null, sel, focus, wait}
  function map(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var L = M.L, c = L.cell, out = { cells: [], pixels: 0 }, span = M.hi - M.lo, U = function (x) { return span > 0 ? (x - M.lo) / span : 0.5; };
    if (M.mode === 'interp' && M.img) {
      var N = M.img.N, pw = c / M.pxPerPitch, x0 = L.x0 + c / 2, yBase = L.y0 + (L.P - 1) * c + c / 2;   // the centre of the contact of row 0, column 0
      for (var iy = 0; iy < N; iy++) for (var ix = 0; ix < N; ix++) { var v = M.img.img[iy][ix]; if (isNaN(v)) continue;
        ctx.fillStyle = ramp(M.steps, U(v)); ctx.fillRect(x0 + ix * pw, yBase - (iy + 1) * pw, pw + 0.4, pw + 0.4); out.pixels++; }
      M.ids.forEach(function (e) { var q = M.cellXY(e); if (M.hole[e]) holeMark(ctx, pal, q.x, q.y, c, M.hole[e]); out.cells.push({ e: e, x: q.x, y: q.y, c: c }); });
    } else {
      M.ids.forEach(function (e) { var q = M.cellXY(e), x = M.val[e];
        if (M.hole[e]) holeMark(ctx, pal, q.x, q.y, c, M.hole[e]); else { ctx.fillStyle = ramp(M.steps, U(x)); ctx.fillRect(q.x + 1, q.y + 1, c - 2, c - 2); }
        out.cells.push({ e: e, x: q.x, y: q.y, c: c }); });
    }
    M.ids.forEach(function (e) { var q = M.cellXY(e);
      if (M.sel[e]) { ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.5; ctx.strokeRect(q.x + 1, q.y + 1, c - 2, c - 2); }
      if (M.focus === e) { ctx.strokeStyle = pal.accent; ctx.lineWidth = 2; ctx.strokeRect(q.x - 1, q.y - 1, c + 2, c + 2); } });
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the whole well
  // M: {W (core wellOf), unit, fmt, wait}. Bars of the histogram, then the quartile box and the median under them.
  function well(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var W = M.W, out = { bars: [] }, L0 = 14, R0 = 14, top = 10, base = h - 44, pw = w - L0 - R0;
    if (W && W.n) { var lo = W.edges[0], hi = W.edges[W.edges.length - 1], X = function (x) { return L0 + (x - lo) / (hi - lo) * pw; }, mx = Math.max.apply(null, W.counts);
      W.counts.forEach(function (k, j) { var x0 = X(W.edges[j]), x1 = X(W.edges[j + 1]), bh = mx ? k / mx * (base - top) : 0;
        ctx.fillStyle = pal.accent3; if (k) ctx.fillRect(x0 + 1, base - bh, Math.max(1, x1 - x0 - 2), bh); out.bars.push({ j: j, x0: x0, x1: x1, y0: base - bh, y1: base, k: k, a: W.edges[j], b: W.edges[j + 1] }); });
      ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L0, base + 0.5); ctx.lineTo(w - R0, base + 0.5); ctx.stroke();
      var yb = base + 12; ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.2; ctx.strokeRect(X(W.q1), yb - 5, Math.max(1, X(W.q3) - X(W.q1)), 10);
      ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(X(W.med), yb - 7); ctx.lineTo(X(W.med), yb + 7); ctx.stroke();
      out.box = { q1: X(W.q1), med: X(W.med), q3: X(W.q3), y: yb };
      text(ctx, M.fmt(W.min), L0, h - 12, pal.muted, 10, 'left'); text(ctx, M.fmt(W.max) + (M.unit ? ' ' + M.unit : ''), w - R0, h - 12, pal.muted, 10, 'right');
    } else text(ctx, M.empty, w / 2, h / 2, pal.muted, 11, 'center');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the spike train of one electrode
  // M: {v0, v1, e, spk: [{t}], bursts: [{start, end, size}], showBursts, wait}. The spikes are DOTS on the line.
  function train(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var out = { dots: [], bands: [] }, X = timeAxis(ctx, w, h, pal, M.v0, M.v1), ym = TT + (h - TT - TB) / 2;
    if (M.e === null || M.e === undefined) { text(ctx, M.empty, w / 2, ym, pal.muted, 11, 'center'); if (M.wait) waiting(ctx, w, h, pal, M.wait); return out; }
    text(ctx, M.e, TL - 8, ym, pal.muted, 10, 'right');
    if (M.showBursts) M.bursts.forEach(function (b) { var x0 = Math.max(TL, X(b.start)), x1 = Math.min(w - TR, X(b.end)); if (x1 < TL || x0 > w - TR) return;
      ctx.fillStyle = pal.sel; ctx.fillRect(x0 - 2, TT, Math.max(4, x1 - x0 + 4), h - TT - TB - 2);
      ctx.fillStyle = pal.accent2; ctx.fillRect(x0 - 2, TT, Math.max(4, x1 - x0 + 4), 3); out.bands.push({ x0: x0 - 2, x1: Math.max(x0 + 2, x1 + 2), b: b }); });
    ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL, ym + 0.5); ctx.lineTo(w - TR, ym + 0.5); ctx.stroke();
    var lastX = -9;
    M.spk.forEach(function (s) { var x = X(s.t); if (x < TL || x > w - TR) return;
      ctx.fillStyle = pal.accent; ctx.strokeStyle = pal.surface; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(x, ym, 3.2, 0, 6.283185307); ctx.fill(); ctx.stroke();
      if (x - lastX >= 1) out.dots.push({ x: x, y: ym, t: s.t }); lastX = x; });
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the raster (one row per electrode, index 0 at the bottom)
  // M: {v0, v1, units: [e], spk: {e: [t]}, bursts: {e: [{start, end}]}, showBursts, sel {e}, focus, wait}
  function raster(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var out = { rows: [], n: 0 }, X = timeAxis(ctx, w, h, pal, M.v0, M.v1), n = M.units.length, rh = n ? (h - TT - TB) / n : 0;
    var Y = function (i) { return TT + (n - 1 - i + 0.5) * rh; }, r = Math.max(0.8, Math.min(2, rh * 0.42));
    M.units.forEach(function (e, i) { var y = Y(i); out.rows.push({ e: e, y: y, h: rh });
      if (M.sel[e] || M.focus === e) { ctx.fillStyle = pal.sel; ctx.fillRect(TL, y - rh / 2, w - TL - TR, rh); }
      if (M.showBursts) (M.bursts[e] || []).forEach(function (b) { var x0 = Math.max(TL, X(b.start)), x1 = Math.min(w - TR, X(b.end)); if (x1 < TL || x0 > w - TR) return;
        ctx.fillStyle = pal.accent2; ctx.fillRect(x0 - 1, y - Math.max(1, rh * 0.45), Math.max(2, x1 - x0 + 2), Math.max(2, rh * 0.9)); });
      ctx.fillStyle = pal.ink; (M.spk[e] || []).forEach(function (t) { var x = X(t); if (x < TL || x > w - TR) return; ctx.fillRect(x - r / 2, y - r / 2, r, r); out.n++; }); });
    var step = Math.max(1, Math.ceil(12 / Math.max(rh, 0.01)));
    M.units.forEach(function (e, i) { if (i % step === 0) text(ctx, e, TL - 6, Y(i), pal.muted, 9.5, 'right'); });
    if (!n) text(ctx, M.empty, w / 2, h / 2, pal.muted, 11, 'center');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the pooled trace, on the raster's time axis
  // M: {v0, v1, x (Float32Array), dt, unit, wait}
  function trace(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var out = { pts: [] }, X = timeAxis(ctx, w, h, pal, M.v0, M.v1);
    if (!M.x || !M.x.length) { text(ctx, M.empty, w / 2, h / 2, pal.muted, 11, 'center'); if (M.wait) waiting(ctx, w, h, pal, M.wait); return out; }
    var k0 = Math.max(0, Math.floor(M.v0 / M.dt)), k1 = Math.min(M.x.length - 1, Math.ceil(M.v1 / M.dt)), mx = 0, k;
    for (k = k0; k <= k1; k++) mx = Math.max(mx, M.x[k]); mx = mx > 0 ? mx * 1.08 : 1;
    var Y = function (v) { return h - TB - v / mx * (h - TT - TB); };
    ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL - 0.5, TT); ctx.lineTo(TL - 0.5, h - TB); ctx.stroke();
    text(ctx, (mx / 1.08).toPrecision(2), TL - 6, Y(mx / 1.08), pal.muted, 9.5, 'right'); text(ctx, '0', TL - 6, h - TB, pal.muted, 9.5, 'right');
    ctx.strokeStyle = pal.accent; ctx.lineWidth = 1.5; ctx.beginPath();
    for (k = k0; k <= k1; k++) { var x = X((k + 0.5) * M.dt), y = Y(M.x[k]); if (k === k0) ctx.moveTo(x, y); else ctx.lineTo(x, y); out.pts.push({ x: x, y: y, k: k, v: M.x[k] }); }
    ctx.stroke(); out.ymax = mx;
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the ISI view: one axis per electrode, as the library draws it
  // M: {rows: [{e, H (core isiHist)}], window_ms, more, wait}
  function isi(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var out = { bars: [] }, n = M.rows.length, L0 = TL, R0 = TR, base = TB, rh = n ? (h - TT - base) / n : 0, pw = w - L0 - R0;
    var X = function (ms) { return L0 + ms / M.window_ms * pw; };
    M.rows.forEach(function (row, i) { var y0 = TT + i * rh, y1 = y0 + rh - 4, H = row.H, mx = 0;
      (H.density || []).forEach(function (d) { if (d !== null && d > mx) mx = d; });
      text(ctx, row.e, L0 - 6, y0 + rh / 2, pal.muted, 10, 'right');
      ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L0, y1 + 0.5); ctx.lineTo(w - R0, y1 + 0.5); ctx.stroke();
      if (!H.n) { text(ctx, M.none, L0 + 8, y0 + rh / 2, pal.muted, 10, 'left'); return; }
      H.density.forEach(function (d, j) { var x0 = X(H.edges[j]), x1 = X(H.edges[j + 1]), bh = mx ? d / mx * (rh - 8) : 0;
        if (d) { ctx.fillStyle = pal.muted; ctx.fillRect(x0, y1 - bh, Math.max(0.8, x1 - x0 - (x1 - x0 > 3 ? 1 : 0)), bh); }
        out.bars.push({ e: row.e, j: j, x0: x0, x1: x1, y0: y0, y1: y1, d: d, k: H.counts[j], a: H.edges[j], b: H.edges[j + 1] }); }); });
    ctx.fillStyle = pal.muted; [0, M.window_ms / 2, M.window_ms].forEach(function (ms) { text(ctx, ms, X(ms), h - base + 10, pal.muted, 10, 'center'); });
    text(ctx, 'ms', w - R0, h - base + 10, pal.muted, 10, 'right');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  return { TL: TL, TR: TR, TT: TT, TB: TB, ramp: ramp, probe: probe, map: map, well: well, train: train, raster: raster, trace: trace, isi: isi, mark: mark, waiting: waiting };
}
if (typeof module !== 'undefined') module.exports = analysisDraw;
