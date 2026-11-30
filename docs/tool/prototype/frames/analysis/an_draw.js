// The data-analysis layout's drawings on Canvas 2-D (Analysis.dc.html, D-221): the probe, the map, the whole well,
// the box plots, the spike train, the raster and the raw traces, the pooled trace, the ISI view, the waiting mark. Pure functions of (ctx, w, h, pal, M);
// each returns what it drew where, so that the component can answer the pointer and the check can verify the
// geometry. pal: the palette's tokens (shared/palettes.json) as colours. No "{{" and no closing script tag (inlined).
function analysisDraw(logoSpinner) {
  var TL = 46, TR = 12, TT = 20, TB = 20, FONT = 'Lato, system-ui, sans-serif';
  function setFont(f) { FONT = f + ', system-ui, sans-serif'; }
  // the part of a canvas an open popover covers: no word is drawn there (it would lie under the popover's text)
  var VEIL = null; function setVeil(v) { VEIL = v; }
  function hex(c) { c = String(c).replace('#', ''); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; }
  // a value on one sequential ramp of seven steps (step 1 the least): linear between neighbouring steps in sRGB
  function ramp(steps, u) { if (u === null || u === undefined || !isFinite(u)) return null; u = Math.max(0, Math.min(1, u));
    var x = u * (steps.length - 1), i = Math.min(steps.length - 2, Math.floor(x)), f = x - i, A = hex(steps[i]), B = hex(steps[i + 1]);
    return 'rgb(' + Math.round(A[0] + (B[0] - A[0]) * f) + ',' + Math.round(A[1] + (B[1] - A[1]) * f) + ',' + Math.round(A[2] + (B[2] - A[2]) * f) + ')'; }
  function clear(ctx, w, h, pal) { ctx.clearRect(0, 0, w, h); ctx.fillStyle = pal.surface; ctx.fillRect(0, 0, w, h); }
  function text(ctx, s, x, y, col, size, align) { if (VEIL) { var tw = String(s).length * (size || 11) * 0.62, tx0 = align === 'right' ? x - tw : align === 'center' ? x - tw / 2 : x; if (tx0 + tw > VEIL.x0 && y + 8 > VEIL.y0 && y - 8 < VEIL.y1) return; } ctx.fillStyle = col; ctx.font = (size || 11) + 'px ' + FONT; ctx.textAlign = align || 'left'; ctx.textBaseline = 'middle'; ctx.fillText(String(s), x, y); }
  // P3: a vertical axis's quantity and unit, once, at its top end (above the plot, the muted ink)
  function yTitle(ctx, s, pal) { text(ctx, s, 4, 9, pal.muted, 10, 'left'); }
  function mono(ctx, s, x, y, col, size, align) { ctx.fillStyle = col; ctx.font = (size || 10) + "px 'JetBrains Mono', ui-monospace, monospace"; ctx.textAlign = align || 'left'; ctx.textBaseline = 'middle'; ctx.fillText(String(s), x, y); }
  function waiting(ctx, w, h, pal, W) {
    ctx.save(); ctx.globalAlpha = 0.62; ctx.fillStyle = pal.surface; ctx.fillRect(0, 0, w, h); ctx.restore();   // V7: the previous drawing stays, dimmed
    var Rr = Math.min(26, Math.max(12, Math.min(w, h) / 8));
    logoSpinner(ctx, w / 2, h / 2 - 12, Rr, W.t, pal.accent, W.calm);
    text(ctx, W.label, w / 2, h / 2 + Rr + 2, pal.ink, 12, 'center');
  }
  function mark(ctx, w, h, pal, W) { ctx.clearRect(0, 0, w, h); if (!W) return; logoSpinner(ctx, w / 2, h / 2, Math.min(w, h) / 2 - 1, W.t, pal.accent, W.calm); }
  function nice(lo, hi, mx) { var d = hi - lo, n = mx || 6; if (!(d > 0)) return [lo]; var p = Math.pow(10, Math.floor(Math.log10(d / 4))), s = [1, 2, 5, 10, 20, 50].map(function (k) { return k * p; }).filter(function (k) { return d / k <= n; })[0] || 100 * p, out = [];
    for (var t = Math.ceil(lo / s) * s; t <= hi + 1e-12; t += s) out.push(Math.round(t / s) * s); return out; }
  function tfmt(t, d) { return d < 0.1 ? t.toFixed(3) : d < 2 ? t.toFixed(2) : d < 20 ? t.toFixed(1) : t.toFixed(0); }
  function timeAxis(ctx, w, h, pal, v0, v1) { var pw = w - TL - TR, X = function (t) { return TL + (t - v0) / (v1 - v0) * pw; };
    ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL, h - TB + 0.5); ctx.lineTo(w - TR, h - TB + 0.5); ctx.stroke();
    // T4: the unit stands after the LAST tick ("30 s"); nothing before the first
    var tk = nice(v0, v1, Math.max(2, Math.min(6, Math.floor(pw / 48)))).filter(function (t) { var x = X(t); return x >= TL - 0.5 && x <= w - TR + 0.5; });
    tk.forEach(function (t, i) { var x = X(t), last = i === tk.length - 1, lab = tfmt(t, v1 - v0) + (last ? ' s' : ''); ctx.beginPath(); ctx.moveTo(x, h - TB); ctx.lineTo(x, h - TB + 4); ctx.stroke();
      var half = lab.length * 3.1; text(ctx, lab, last && x + half > w - 2 ? w - 2 : x, h - TB + 11, pal.muted, 10, last && x + half > w - 2 ? 'right' : 'center'); });
    return X; }
  // G9: the OUTLINE of an electrode says its status -- analysed --ok solid; excluded by hand --flag solid with a
  // diagonal stroke; below the rate threshold --muted dashed; above the upper threshold --accent3 dotted. The selected
  // electrodes carry a second, thicker ring in --ink.
  function outline(ctx, pal, x, y, c, st, selected) { var m = Math.max(1, c * 0.12);
    ctx.save(); ctx.lineWidth = Math.max(1, Math.min(1.6, c / 14));
    ctx.strokeStyle = st === 'hand' ? pal.flag : st === 'below' ? pal.muted : st === 'above' ? pal.accent3 : pal.ok;
    ctx.setLineDash(st === 'below' ? [3, 2] : st === 'above' ? [1, 2] : []);
    ctx.strokeRect(x + m, y + m, c - 2 * m, c - 2 * m);
    if (st === 'hand') { ctx.setLineDash([]); ctx.beginPath(); ctx.moveTo(x + m, y + c - m); ctx.lineTo(x + c - m, y + m); ctx.stroke(); }
    if (selected) { ctx.setLineDash([]); ctx.strokeStyle = pal.ink; ctx.lineWidth = Math.max(1.5, Math.min(2.5, c / 9)); ctx.strokeRect(x + 0.5, y + 0.5, c - 1, c - 1); }
    ctx.restore(); }
  // ------------------------------------------------------------------ the probe
  // M: {L, ids, cellXY(e), status {e: ok|hand|below|above}, sel {e: true}, focus, rect, showIds, pitchLabel, wait}
  function probe(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var L = M.L, c = L.cell, out = { cells: [] };
    M.ids.forEach(function (e) { var q = M.cellXY(e), st = M.status[e];
      if (M.focus === e) { ctx.fillStyle = pal.accent; ctx.fillRect(q.x + c * 0.3, q.y + c * 0.3, c * 0.4, c * 0.4); }
      outline(ctx, pal, q.x, q.y, c, st, !!M.sel[e]);
      if (M.showIds && c >= 22) text(ctx, e, q.x + c / 2, q.y + c / 2, pal.ink, Math.min(10, c / 3), 'center');
      out.cells.push({ e: e, x: q.x, y: q.y, c: c }); });
    if (M.rect) { ctx.save(); ctx.setLineDash([4, 3]); ctx.strokeStyle = pal.accent; ctx.lineWidth = 1; ctx.strokeRect(M.rect[0], M.rect[1], M.rect[2] - M.rect[0], M.rect[3] - M.rect[1]); ctx.restore(); }
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the map
  // M: {L, ids, cellXY, val {e}, removed {e}, status {e}, lo, hi, steps, mode, F (core mapField) | null, sel, focus, wait}
  // Interpolated: the colour of the filled field with the opacity of the interpolated mask, over the ground.
  function map(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var L = M.L, c = L.cell, out = { cells: [], pixels: 0, alpha: 0 }, span = M.hi - M.lo, U = function (x) { return span > 0 ? (x - M.lo) / span : 0.5; };
    var x0 = L.x0 + c / 2, yBase = L.y0 + (L.P - 1) * c + c / 2;   // the centre of the contact of row 0, column 0
    if (M.mode === 'interp' && M.F) {
      var N = M.F.N, pw = c / M.pxPerPitch; ctx.fillStyle = pal.ground; ctx.fillRect(x0, yBase - N * pw, N * pw, N * pw);
      for (var iy = 0; iy < N; iy++) for (var ix = 0; ix < N; ix++) { var a = Math.max(0, Math.min(1, M.F.op[iy][ix])); if (a <= 0) continue;
        ctx.globalAlpha = a; ctx.fillStyle = ramp(M.steps, U(M.F.col[iy][ix])); ctx.fillRect(x0 + ix * pw, yBase - (iy + 1) * pw, pw + 0.4, pw + 0.4); out.pixels++; out.alpha += a; }
      ctx.globalAlpha = 1;
    } else if (M.mode !== 'interp') {
      M.ids.forEach(function (e) { var q = M.cellXY(e); if (M.removed[e]) return; ctx.fillStyle = ramp(M.steps, U(M.val[e])); ctx.fillRect(q.x + 1, q.y + 1, c - 2, c - 2); out.pixels++; });
    }
    M.ids.forEach(function (e) { var q = M.cellXY(e); outline(ctx, pal, q.x, q.y, c, M.status[e], !!M.sel[e]);
      if (M.focus === e) { ctx.strokeStyle = pal.accent; ctx.lineWidth = 2; ctx.strokeRect(q.x - 1, q.y - 1, c + 2, c + 2); }
      out.cells.push({ e: e, x: q.x, y: q.y, c: c }); });
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the whole well
  // M: {W (core wellOf), unit, fmt, wait}. Bars of the histogram, then the quartile box and the median under them.
  function well(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var W = M.W, out = { bars: [], curve: [], axes: { x: M.qty + (M.unit ? ' [' + M.unit + ']' : ''), y: 'electrodes' } }, L0 = 14, R0 = 14, top = 22, base = h - 54, pw = w - L0 - R0;
    if (W && W.n) { var lo = W.edges[0], hi = W.edges[W.edges.length - 1], X = function (x) { return L0 + (x - lo) / (hi - lo) * pw; }, mx = Math.max.apply(null, W.counts.concat(M.curveMax || 0));
      ctx.save(); if (M.K) ctx.globalAlpha = 0.45;
      W.counts.forEach(function (k, j) { var x0 = X(W.edges[j]), x1 = X(W.edges[j + 1]), bh = mx ? k / mx * (base - top) : 0;
        ctx.fillStyle = pal.accent3; if (k) ctx.fillRect(x0 + 1, base - bh, Math.max(1, x1 - x0 - 2), bh); out.bars.push({ j: j, x0: x0, x1: x1, y0: base - bh, y1: base, k: k, a: W.edges[j], b: W.edges[j + 1] }); });
      ctx.restore();
      if (M.K) { ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.6; ctx.beginPath();
        M.K.xs.forEach(function (x, i) { var y = base - M.K.y[i] / mx * (base - top); if (i) ctx.lineTo(X(x), y); else ctx.moveTo(X(x), y); out.curve.push({ x: X(x), y: y }); }); ctx.stroke(); }
      ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L0, base + 0.5); ctx.lineTo(w - R0, base + 0.5); ctx.stroke();
      var yb = base + 11; ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.2; ctx.strokeRect(X(W.q1), yb - 4, Math.max(1, X(W.q3) - X(W.q1)), 8);
      ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(X(W.med), yb - 6); ctx.lineTo(X(W.med), yb + 6); ctx.stroke();
      out.box = { q1: X(W.q1), med: X(W.med), q3: X(W.q3), y: yb };
      text(ctx, M.fmt(W.min), L0, base + 28, pal.muted, 10, 'left'); text(ctx, M.fmt(W.max), w - R0, base + 28, pal.muted, 10, 'right');
      text(ctx, out.axes.x, w - R0, h - 9, pal.muted, 10, 'right'); yTitle(ctx, out.axes.y, pal); mono(ctx, 'n ' + W.n, L0, h - 9, pal.muted, 9.5, 'left');
    } else text(ctx, M.empty, w / 2, h / 2, pal.muted, 11, 'center');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the box plots: small multiples, each its own scale
  // M: {items: [{label, unit, B (core boxStats) | null, fmt}], wait}
  // M: {items: [{label, unit, fmt, rows: [{name, B, pts: [{e, v}]}]}], compare, empty, wait}. A7 + D-223 V6: each
  // statistic a small multiple; per recording one row: (in a comparison its name, a direct label) its electrodes as
  // dots under the box, the box (quartiles), the median line, the whiskers (1.5 IQR), n beside it in the monospace
  // face; the rows of one statistic share ONE axis covering all of them. A dot's place across its row carries no
  // meaning: a fixed offset per electrode, jit(e) = frac(e x 0.6180339887) - 0.5 times 0.7 of the row's band, so within
  // +-0.35 of it. R3: the name with its unit on its own line above, never cut.
  function jit(e) { var x = (Number(e) * 0.6180339887498949) % 1; return (x - 0.5) * 0.7; }
  // T3: the least heights, the same estimate in the logic (the scroller's height) and here (the layout): a name in
  // lines of 14 px (Lato 10.5 px at 6.2 px a character, generous), a recording's row of 24 px (a box lane of 12, a dot
  // strip of 8, 4 between rows), the axis's two ends 12 px. When the cells need more than the panel, the drawing is as
  // tall as they need and the panel scrolls; otherwise the cells share the panel's height.
  function wrapEst(t, room) { var words = String(t).split(' '), L = [], cur = ''; words.forEach(function (wd) { var nx = cur ? cur + ' ' + wd : wd; if (cur && nx.length * 6.2 > room) { L.push(cur); cur = wd; } else cur = nx; }); if (cur) L.push(cur); return L; }
  function statsGeo(w, labs, k, rnW) { var n = labs.length, cols = w >= 560 ? Math.min(n, 4) : w >= 300 ? Math.min(n, 2) : 1;
    var fitW = function (c) { var cw = w / c; return c === 1 || (cw - 20 - rnW - 44 >= 60 && labs.every(function (t) { return wrapEst(t, cw - 20).length <= 2; })); };
    while (cols > 1 && !fitW(cols)) cols--;
    var cw = w / cols, lines = labs.map(function (t) { return wrapEst(t, cw - 20); }), rowsC = Math.ceil(n / cols), cellMin = [];
    // too narrow for a recording's name beside its row: the name stands on its own line above the row (12 px more)
    var above = rnW > 0 && cw - 20 - rnW - 44 < 60, rowMin = above ? 36 : 24;
    for (var r = 0; r < rowsC; r++) { var m = 0; for (var c = 0; c < cols; c++) { var i = r * cols + c; if (i < n) m = Math.max(m, lines[i].length); } cellMin.push(4 + 14 * m + rowMin * k + 12); }
    return { cols: cols, cw: cw, lines: lines, rowsC: rowsC, cellMin: cellMin, above: above, need: cellMin.reduce(function (t, x) { return t + x; }, 0) + 2 }; }
  function statsNeed(w, labs, k, rnames) { var rnW = k > 1 ? Math.max.apply(null, rnames.map(function (t) { return t.length * 6.2; })) + 8 : 0; return statsGeo(w, labs, k, rnW).need; }
  // M: {items: [{label, unit, fmt, rows: [{name, B, pts: [{e, v}]}]}], compare, empty, wait}. A7, V6, S1, T3: each
  // statistic a small multiple: its name (with its unit in brackets) on its own lines, never cut; per recording a row
  // in two lanes -- the box (quartiles), the median line, the whiskers (1.5 IQR) above, its electrodes as dots in a
  // strip below; in a comparison the recording's name begins the row; n beside the box; the rows of one statistic on
  // ONE axis, its two ends under them. A dot's place across its strip carries no meaning: jit(e) within +-0.35.
  // T3: the drawing may be taller than the canvas (its scroller): laid out at the full height M.full, drawn at the offset
  // M.off, a text written only when it lies whole inside the canvas (the canvas is the visible part, sticky in the scroller)
  function stats(ctx, w, h0, pal, M) {
    var hv = h0, off = M.off || 0, h = Math.max(h0, M.full || h0); clear(ctx, w, hv, pal); var out = { boxes: [], axes: [], dots: 0, ns: [], texts: [] }, n = M.items.length; if (!n) { text(ctx, M.empty, w / 2, h / 2, pal.muted, 11, 'center'); return out; }
    var labs = M.items.map(function (it) { return it.label + (it.unit ? ' [' + it.unit + ']' : ''); }), k = M.items[0].rows.length;
    var rnW = M.compare ? Math.max.apply(null, M.items[0].rows.map(function (r) { return r.name.length * 6.2; })) + 8 : 0;
    var G = statsGeo(w, labs, k, rnW), above = G.above, cols = G.cols, cw = G.cw, stretch = h >= G.need ? (h - 2) / (G.need - 2) : 1, yOf = [0];
    G.cellMin.forEach(function (x, r) { yOf.push(yOf[r] + x * stretch); }); out.need = G.need; out.cols = cols;
    var T = function (t, x, y, col, size, align) { if (y - off - size * 0.6 < 0 || y - off + size * 0.6 > hv) return; text(ctx, t, x, y, col, size, align); out.texts.push({ t: String(t), x: x, y: y, size: size, align: align || 'left' }); };
    ctx.save(); ctx.translate(0, -off); out.off = off; out.full = h;
    M.items.forEach(function (it, i) { var ri0 = Math.floor(i / cols), cx = (i % cols) * cw, cy = yOf[ri0], ch = yOf[ri0 + 1] - cy, L = G.lines[i];
      L.forEach(function (ln, li) { T(ln, cx + 10, cy + 10 + li * 14, pal.ink, 10.5, 'left'); }); out.axes.push(labs[i]);
      var nl = Math.max.apply(null, G.lines.slice(ri0 * cols, ri0 * cols + cols).map(function (q) { return q.length; }));
      var x0 = cx + 10 + (above ? 0 : rnW), x1 = cx + cw - 10 - 44, top = cy + 4 + 14 * nl, bot = cy + ch - 12, rr = (bot - top) / k;
      var all = it.rows.filter(function (r) { return r.B; }), lo = Infinity, hi = -Infinity;
      all.forEach(function (r) { lo = Math.min(lo, r.B.min, r.B.whislo); hi = Math.max(hi, r.B.max, r.B.whishi); });
      var box = { label: it.label, lines: L, x0: cx, y0: cy, x1: cx + cw, y1: cy + ch, B: it.rows[0] ? it.rows[0].B : null, rows: [] };
      if (!all.length) { T(M.wait ? '' : M.empty, (x0 + x1) / 2, top + rr / 2, pal.muted, 10, 'center'); out.boxes.push(box); return; }
      var sp = hi > lo ? hi - lo : 1, X = function (x) { return x0 + (x - lo) / sp * (x1 - x0); };
      it.rows.forEach(function (r, ri) { var ry0 = top + ri * rr, ry = ry0 + (above ? 12 : 0), rr2 = rr - (above ? 12 : 0), lane = (rr2 - 4) * 0.6, strip = (rr2 - 4) * 0.4, yc = ry + lane / 2, B = r.B, bh = Math.max(6, Math.min(12, lane - 2)), sy = ry + lane, ys = sy + strip / 2;
        if (M.compare) T(r.name, cx + 10, above ? ry0 + 5 : yc, pal.ink, 10, 'left');
        if (!B) { T(M.wait ? '' : M.empty, (x0 + x1) / 2, yc, pal.muted, 10, 'center'); return; }
        var dTop = Infinity, dBot = -Infinity; ctx.save(); ctx.globalAlpha = 0.5; ctx.fillStyle = pal.muted;
        r.pts.forEach(function (q) { var dy = ys + jit(q.e) * (strip - 2.4); ctx.beginPath(); ctx.arc(X(q.v), dy, 1.2, 0, 6.283185307); ctx.fill(); out.dots++; dTop = Math.min(dTop, dy - 1.2); dBot = Math.max(dBot, dy + 1.2); }); ctx.restore();
        ctx.strokeStyle = pal.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(B.whislo), yc); ctx.lineTo(X(B.q1), yc); ctx.moveTo(X(B.q3), yc); ctx.lineTo(X(B.whishi), yc);
        ctx.moveTo(X(B.whislo), yc - bh / 3); ctx.lineTo(X(B.whislo), yc + bh / 3); ctx.moveTo(X(B.whishi), yc - bh / 3); ctx.lineTo(X(B.whishi), yc + bh / 3); ctx.stroke();
        ctx.save(); ctx.globalAlpha = 0.5; ctx.fillStyle = pal.sel; ctx.fillRect(X(B.q1), yc - bh / 2, Math.max(1, X(B.q3) - X(B.q1)), bh); ctx.restore();
        ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.2; ctx.strokeRect(X(B.q1), yc - bh / 2, Math.max(1, X(B.q3) - X(B.q1)), bh);
        ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(X(B.med), yc - bh / 2); ctx.lineTo(X(B.med), yc + bh / 2); ctx.stroke();
        if (yc - off - 6 >= 0 && yc - off + 6 <= hv) mono(ctx, 'n ' + B.n, x1 + 8, yc, pal.muted, 9.5, 'left'); out.texts.push({ t: 'n ' + B.n, x: x1 + 8, y: yc, size: 9.5, align: 'left', mono: true }); out.ns.push(B.n);
        var bx = { name: r.name, n: B.n, y: yc, boxTop: yc - bh / 2, boxBot: yc + bh / 2, dotTop: dTop, dotBot: dBot, laneTop: ry, laneBot: ry + lane, X: { q1: X(B.q1), med: X(B.med), q3: X(B.q3), whislo: X(B.whislo), whishi: X(B.whishi) }, dots: r.pts.length };
        box.rows.push(bx); if (ri === 0) box.X = bx.X; });
      T(it.fmt(lo), x0, cy + ch - 6, pal.muted, 9.5, 'left'); T(it.fmt(hi), x1, cy + ch - 6, pal.muted, 9.5, 'right');
      out.boxes.push(box); });
    ctx.restore(); if (M.wait) waiting(ctx, w, hv, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the spike train of one electrode
  // M: {v0, v1, e, spk: [{t}], bursts: [{start, end, size}], showBursts, wait}. The spikes are DOTS on the line.
  function train(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var out = { dots: [], bands: [], axes: { x: 's', y: 'electrode' } }, X = timeAxis(ctx, w, h, pal, M.v0, M.v1), ym = TT + (h - TT - TB) / 2; yTitle(ctx, 'electrode', pal);
    if (M.e === null || M.e === undefined) { text(ctx, M.empty, w / 2, ym, pal.muted, 11, 'center'); if (M.wait) waiting(ctx, w, h, pal, M.wait); return out; }
    text(ctx, M.e, TL - 8, ym, pal.muted, 10, 'right');
    if (M.showBursts) M.bursts.forEach(function (b) { var x0 = Math.max(TL, X(b.start)), x1 = Math.min(w - TR, X(b.end)); if (x1 < TL || x0 > w - TR) return;
      ctx.save(); ctx.globalAlpha = 0.32; ctx.fillStyle = pal.accent2; ctx.fillRect(x0 - 2, TT, Math.max(4, x1 - x0 + 4), h - TT - TB - 2); ctx.restore(); out.bands.push({ x0: x0 - 2, x1: Math.max(x0 + 2, x1 + 2), b: b }); });
    ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL, ym + 0.5); ctx.lineTo(w - TR, ym + 0.5); ctx.stroke();
    var lastX = -9;
    M.spk.forEach(function (s) { var x = X(s.t); if (x < TL || x > w - TR) return;
      ctx.fillStyle = pal.accent; ctx.strokeStyle = pal.surface; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(x, ym, 3.2, 0, 6.283185307); ctx.fill(); ctx.stroke();
      if (x - lastX >= 1) out.dots.push({ x: x, y: ym, t: s.t }); lastX = x; });
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the raster and the raw traces (one row per electrode, index 0 at the bottom)
  // M: {v0, v1, units: [e], spk: {e: [t]}, bursts: {e: [{start, end}]}, showBursts, view 'raster' | 'raw', cols: {e: [[min, max]]},
  //     overlay: {x, dt} | null, sel {e}, focus, wait}. Bursts are shaded stripes on the electrode's row (A3); the raw
  //     traces draw per pixel column the minimum and the maximum, with the detected spikes as dots on the trace (A2);
  //     the overlay is the pooled trace with its own scale at the right edge (A5).
  function raster(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var tr = M.overlay ? 34 : 0, out = { rows: [], n: 0, stripes: 0, dots: 0 }, n = M.units.length, rh = n ? (h - TT - TB) / n : 0;
    var X0 = timeAxis(ctx, w - tr, h, pal, M.v0, M.v1), X = X0, R1 = w - TR - tr;
    var Y = function (i) { return TT + (n - 1 - i + 0.5) * rh; }, r = Math.max(0.8, Math.min(2, rh * 0.42)); if (n) yTitle(ctx, 'electrode', pal); out.axes = { x: 's', y: 'electrode' };
    // R6b: the lines share ONE voltage scale (SpikeInterface's line mode: one spacing, 1.5 x the largest |v|): A the
    // largest |voltage| drawn, a row's pitch stands for 1.5 A uV
    var LA = 0; if (M.view === 'raw' && !M.rawMap && M.cols) M.units.forEach(function (e) { (M.cols[e] || []).forEach(function (q) { LA = Math.max(LA, Math.abs(q[0]), Math.abs(q[1])); }); });
    var ppu = LA > 0 ? rh / (1.5 * LA) : 0; if (LA > 0) out.lineScale = { A: LA, ppu: ppu, P: rh, rows: {} };
    M.units.forEach(function (e, i) { var y = Y(i); out.rows.push({ e: e, y: y, h: rh });
      if (!M.selAll && (M.sel[e] || M.focus === e)) { ctx.fillStyle = pal.sel; ctx.fillRect(TL, y - rh / 2, R1 - TL, rh); }   // every row is selected when the raster shows the selection: no highlight
      if (M.showBursts && !(M.view === 'raw' && M.rawMap)) (M.bursts[e] || []).forEach(function (b) { var x0 = Math.max(TL, X(b.start)), x1 = Math.min(R1, X(b.end)); if (x1 < TL || x0 > R1) return;
        ctx.save(); ctx.globalAlpha = 0.32; ctx.fillStyle = pal.accent2; ctx.fillRect(x0 - 1, y - rh / 2, Math.max(2, x1 - x0 + 2), rh); ctx.restore(); out.stripes++; });
      if (M.view === 'raw' && M.rawMap && M.rawMap.cells[e]) { var CL = M.rawMap.cells[e], cc = M.rawMap.c, pwm = (R1 - TL) / CL.length, cols2 = (i === 0 || i === n - 1) ? [] : null;
        for (var jm = 0; jm < CL.length; jm++) { var col2 = ramp(M.rawMap.steps, cc > 0 ? (CL[jm] + cc) / (2 * cc) : 0.5); ctx.fillStyle = col2; ctx.fillRect(TL + jm * pwm, y - rh / 2, pwm + 0.5, rh + 0.5); if (cols2) cols2.push(col2); }
        out.mapCells = (out.mapCells || 0) + CL.length; out.mapN = CL.length; out.mapC = cc; if (cols2) { out.mapColours = out.mapColours || {}; out.mapColours[e] = cols2; }
        // S3: over the map a burst is an overline -- 1 px, the ink at 0.7, along the top of its row from its first spike to its last
        if (M.showBursts) (M.bursts[e] || []).forEach(function (b) { var x0 = Math.max(TL, X(b.start)), x1 = Math.min(R1, X(b.end)); if (x1 < TL || x0 > R1) return;
          ctx.save(); ctx.globalAlpha = 0.7; ctx.strokeStyle = pal.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x0, y - rh / 2 + 0.5); ctx.lineTo(Math.max(x0 + 1, x1), y - rh / 2 + 0.5); ctx.stroke(); ctx.restore(); out.overlines = (out.overlines || 0) + 1; });
        return; }
      if (M.view === 'raw' && M.cols && M.cols[e]) { var C = M.cols[e], mn = Infinity, mx = -Infinity; C.forEach(function (q) { if (q[0] < mn) mn = q[0]; if (q[1] > mx) mx = q[1]; });
        var sc = 1, half = ppu, pw = (R1 - TL) / C.length; if (out.lineScale) out.lineScale.rows[e] = { lo: mn, hi: mx, yLo: y - mn * ppu, yHi: y - mx * ppu, y: y };
        ctx.strokeStyle = pal.ink; ctx.lineWidth = 1; ctx.beginPath();
        C.forEach(function (q, j) { var x = TL + (j + 0.5) * pw; if (j === 0) ctx.moveTo(x, y - q[1] / sc * half); else ctx.lineTo(x, y - q[1] / sc * half); ctx.lineTo(x, y - q[0] / sc * half + 0.5); }); ctx.stroke();   // one continuous line through each column's maximum and minimum
        ctx.fillStyle = pal.accent; (M.spk[e] || []).forEach(function (t) { var x = X(t); if (x < TL || x > R1) return; var j = Math.min(C.length - 1, Math.max(0, Math.floor((x - TL) / pw)));
          ctx.beginPath(); ctx.arc(x, y - C[j][0] / sc * half, Math.max(1.2, Math.min(2.6, rh * 0.2)), 0, 6.283185307); ctx.fill(); out.dots++; });
      } else { ctx.fillStyle = pal.ink; (M.spk[e] || []).forEach(function (t) { var x = X(t); if (x < TL || x > R1) return; ctx.fillRect(x - r / 2, y - r / 2, r, r); out.n++; }); } });
    var step = Math.max(1, Math.ceil(12 / Math.max(rh, 0.01)));
    M.units.forEach(function (e, i) { if (i % step === 0) text(ctx, e, TL - 6, Y(i), pal.muted, 9.5, 'right'); });
    if (out.lineScale) { var LS = out.lineScale, lim = 0.6 * LS.P / LS.ppu, p10 = Math.pow(10, Math.floor(Math.log10(lim))), bv = [5, 2, 1].map(function (m) { return m * p10; }).filter(function (v) { return v <= lim * (1 + 1e-12); })[0] || p10 / 2;
      var bl = bv * LS.ppu, bx = R1 - 3, by1 = TT + 4, by0 = by1 + bl; LS.bar = bv; LS.barLen = bl;
      ctx.save(); ctx.strokeStyle = pal.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(bx, by0); ctx.lineTo(bx, by1); ctx.stroke(); ctx.restore();
      var bt = (bv >= 1 ? String(Number(bv.toPrecision(6))) : String(Number(bv.toPrecision(3)))) + ' µV'; LS.label = bt;
      ctx.save(); ctx.fillStyle = pal.surface; ctx.globalAlpha = 0.85; ctx.fillRect(bx - 8 - bt.length * 6, by1 + bl / 2 - 7, bt.length * 6 + 4, 14); ctx.restore(); text(ctx, bt, bx - 6, by1 + bl / 2, pal.ink, 10, 'right'); }
    if (M.overlay && M.overlay.x && M.overlay.x.length) { var O = M.overlay, k0 = Math.max(0, Math.floor(M.v0 / O.dt)), k1 = Math.min(O.x.length - 1, Math.ceil(M.v1 / O.dt)), om = 0, k;
      for (k = k0; k <= k1; k++) om = Math.max(om, O.x[k]); om = om > 0 ? om * 1.08 : 1; var OY = function (v) { return h - TB - v / om * (h - TT - TB); };
      ctx.save(); ctx.beginPath(); ctx.rect(TL, TT - 1, R1 - TL, h - TT - TB + 2); ctx.clip();
      ctx.strokeStyle = pal.accent2; ctx.lineWidth = 1.6; ctx.beginPath(); for (k = k0; k <= k1; k++) { var xx = X((k + 0.5) * O.dt); if (k === k0) ctx.moveTo(xx, OY(O.x[k])); else ctx.lineTo(xx, OY(O.x[k])); } ctx.stroke(); ctx.restore();
      ctx.strokeStyle = pal.accent2; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(R1 + 4.5, TT); ctx.lineTo(R1 + 4.5, h - TB); ctx.stroke();
      text(ctx, (om / 1.08).toPrecision(2), R1 + 8, OY(om / 1.08), pal.muted, 9.5, 'left'); text(ctx, '0', R1 + 8, h - TB, pal.muted, 9.5, 'left'); text(ctx, 'spikes per bin per electrode', w - 2, 9, pal.accent2, 10, 'right'); out.overlay = { max: om / 1.08, name: 'spikes per bin per electrode' }; }   // T8: the right-hand scale named at its top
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
    var Y = function (v) { return h - TB - v / mx * (h - TT - TB); }; yTitle(ctx, M.yTitle, pal); out.axes = { x: 's', y: M.yTitle };
    ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL - 0.5, TT); ctx.lineTo(TL - 0.5, h - TB); ctx.stroke();
    text(ctx, (mx / 1.08).toPrecision(2), TL - 6, Y(mx / 1.08), pal.muted, 9.5, 'right'); text(ctx, '0', TL - 6, h - TB, pal.muted, 9.5, 'right');
    ctx.save(); ctx.beginPath(); ctx.rect(TL, TT - 1, w - TL - TR, h - TT - TB + 2); ctx.clip();   // the line kept inside the plot
    ctx.strokeStyle = pal.accent; ctx.lineWidth = 1.5; ctx.beginPath();
    for (k = k0; k <= k1; k++) { var x = X((k + 0.5) * M.dt), y = Y(M.x[k]); if (k === k0) ctx.moveTo(x, y); else ctx.lineTo(x, y); out.pts.push({ x: x, y: y, k: k, v: M.x[k] }); }
    ctx.stroke(); ctx.restore(); out.ymax = mx;
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  // ------------------------------------------------------------------ the ISI view: one axis per electrode, as the library draws it
  // M: {rows: [{e, H (core isiHist)}], window_ms, more, wait}
  // S5: each row one electrode (its id on the vertical axis, named "electrode"); a row's bars are its counts per bin
  // scaled to its largest count, and its right end says "n <intervals> . max <largest count per bin>". With one row
  // the vertical axis is a count axis: ticks at 0 and at the largest count, named "intervals per bin".
  function isi(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal); var out = { bars: [], rows: [] }, n = M.rows.length, one = n === 1, L0 = TL, R0 = TR, base = TB, rh = n ? (h - TT - base) / n : 0, pw = w - L0 - R0;
    var X = function (ms) { return L0 + ms / M.window_ms * pw; }, yName = one ? 'intervals per bin' : 'electrode'; if (n) yTitle(ctx, yName, pal); out.axes = { x: 'ms', y: yName };
    M.rows.forEach(function (row, i) { var y0 = TT + i * rh, y1 = y0 + rh - 4, H = row.H, mx = 0;
      (H.counts || []).forEach(function (k) { if (k > mx) mx = k; });
      var top = y0 + (one ? 4 : 14), sc = function (k) { return mx ? k / mx * (y1 - top) : 0; };
      if (!one) text(ctx, row.e, L0 - 6, y0 + rh / 2, pal.muted, 10, 'right');
      ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L0, y1 + 0.5); ctx.lineTo(w - R0, y1 + 0.5); ctx.stroke();
      if (!H.n) { text(ctx, M.none, L0 + 8, y0 + rh / 2, pal.muted, 10, 'left'); out.rows.push({ e: row.e, n: 0, max: 0 }); return; }
      var lab = 'n ' + H.n + ' · max ' + mx; mono(ctx, lab, w - R0, y0 + 7, pal.muted, 9.5, 'right'); out.ns = (out.ns || []).concat([H.n]); out.rows.push({ e: row.e, n: H.n, max: mx, label: lab });
      if (one) { ctx.beginPath(); ctx.moveTo(L0 - 0.5, top); ctx.lineTo(L0 - 0.5, y1); ctx.stroke(); text(ctx, String(mx), L0 - 6, top, pal.muted, 10, 'right'); text(ctx, '0', L0 - 6, y1, pal.muted, 10, 'right'); out.ticks = [0, mx]; }
      H.counts.forEach(function (k, j) { var x0 = X(H.edges[j]), x1 = X(H.edges[j + 1]), bh = sc(k);
        if (k) { ctx.fillStyle = pal.muted; ctx.fillRect(x0, y1 - bh, Math.max(0.8, x1 - x0 - (x1 - x0 > 3 ? 1 : 0)), bh); }
        out.bars.push({ e: row.e, j: j, x0: x0, x1: x1, y0: y0, y1: y1, d: H.density[j], k: k, bh: bh, a: H.edges[j], b: H.edges[j + 1] }); }); });
    ctx.fillStyle = pal.muted; [0, M.window_ms / 2, M.window_ms].forEach(function (ms, i) { var last = i === 2, lab = ms + (last ? ' ms' : ''), x = X(ms), half = String(lab).length * 3.1;
      text(ctx, lab, last && x + half > w - 2 ? w - 2 : x, h - base + 10, pal.muted, 10, last && x + half > w - 2 ? 'right' : 'center'); });   // T4: the unit after the last tick
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
    return out; }
  return { TL: TL, TR: TR, TT: TT, TB: TB, setFont: setFont, setVeil: setVeil, ramp: ramp, probe: probe, map: map, well: well, stats: stats, statsNeed: statsNeed, train: train, raster: raster, trace: trace, isi: isi, mark: mark, waiting: waiting };
}
if (typeof module !== 'undefined') module.exports = analysisDraw;
