// The Embeddings layout's drawings (contract V10): Canvas 2-D, one function per panel, each drawing the numbers the
// seeded script computed (emb_data.py) and returning the geometry the logic needs for hit testing. Pure: no state.
// Colours come from the palette (shared/palettes.json): the simulated cloud as density in ONE sequential ramp (seq1),
// signed fields on the diverging ramp (div), series told apart by the accents plus form (line style, marker), never a
// rainbow (V10.6, P5). Text never takes a ramp colour. Every axis carries its quantity (and unit, or none for a named
// dimensionless quantity), ticks with at least three labels (V8.1, P3); a time axis has its unit after its last tick (T4).
function embDraw() {
  var MONO = "'JetBrains Mono', ui-monospace, monospace";
  // C8: t = clamp((v - lo) / (hi - lo)); piecewise-linear in sRGB between the ramp's seven steps; hi = lo gives step 4
  function hex(c) { c = String(c).replace('#', ''); if (c.length === 3) c = c.replace(/(.)/g, '$1$1'); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; }
  function rampRGB(steps, v, lo, hi) {
    var t = hi === lo ? 0.5 : Math.min(1, Math.max(0, (v - lo) / (hi - lo))), x = t * (steps.length - 1), i = Math.min(steps.length - 2, Math.floor(x)), f = x - i;
    var a = hex(steps[i]), b = hex(steps[i + 1]); return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f]; }
  function rgb(c, al) { return 'rgba(' + Math.round(c[0]) + ',' + Math.round(c[1]) + ',' + Math.round(c[2]) + ',' + (al === undefined ? 1 : al) + ')'; }
  function withA(col, al) { var c = hex(col); return rgb(c, al); }
  // ticks: 1, 2 or 5 times a power of ten, at least three inside [lo, hi] when the range allows
  function ticks(lo, hi, n) { if (!(hi > lo)) return [lo]; var raw = (hi - lo) / Math.max(2, n || 4), p = Math.pow(10, Math.floor(Math.log10(raw))), st = [1, 2, 5, 10].map(function (k) { return k * p; }).filter(function (s) { return s >= raw; })[0] || 10 * p;
    var make = function (s) { var o = [], a = Math.ceil(lo / s - 1e-9); for (var k = a; k * s <= hi + s * 1e-6; k++) { var v = Number((k * s).toPrecision(12)); o.push(Math.abs(v) < s * 1e-9 ? 0 : v); } return o; };
    var out = make(st), g = 0;
    while (out.length < 3 && g++ < 6) { var e = Math.pow(10, Math.floor(Math.log10(st) + 1e-9)), m = Math.round(st / e); st = m === 1 ? e / 2 : m === 2 ? e : 2 * e; out = make(st); }   // the next nicer step down: 1, 5, 2, 1 ...
    return out; }
  function fmt(v, step) { var d = step >= 1 ? 0 : Math.min(4, Math.ceil(-Math.log10(step) - 1e-9)); var s = v.toFixed(d); return s === '-0' || /^-0\.0*$/.test(s) ? s.slice(1) : s; }
  function setFont(ctx, C, px, mono) { ctx.font = px + 'px ' + (mono ? MONO : C.sans); }
  // a text that is never drawn over another: the caller keeps a list of boxes; returns false when it would overlap
  function place(ctx, boxes, s, x, y, align, base) { var w = ctx.measureText(s).width, h = 12, x0 = align === 'right' ? x - w : align === 'center' ? x - w / 2 : x, y0 = base === 'top' ? y : base === 'middle' ? y - h / 2 : y - h + 2;
    var W = ctx._w || 1e9; if (w > W - 4) return false; if (x0 < 2) { x += 2 - x0; x0 = 2; } if (x0 + w > W - 2) { x -= x0 + w - (W - 2); x0 = W - 2 - w; }   // never past the canvas's edge
    for (var i = 0; i < boxes.length; i++) { var b = boxes[i]; if (x0 < b[0] + b[2] + 3 && b[0] < x0 + w + 3 && y0 < b[1] + b[3] && b[1] < y0 + h) return false; }
    boxes.push([x0, y0, w, h]); ctx.textAlign = align || 'left'; ctx.textBaseline = base || 'alphabetic'; ctx.fillText(s, x, y); return true; }
  function clear(ctx, w, h, C) { ctx._w = w; ctx.setTransform(ctx._dpr || 1, 0, 0, ctx._dpr || 1, 0, 0); ctx.clearRect(0, 0, w, h); ctx.fillStyle = C.surface; ctx.fillRect(0, 0, w, h); }
  // an x axis along y = Y from X0 to X1 for [lo, hi]; the unit after the last tick (T4) when unit is given; name at the right end below
  function xAxis(ctx, C, boxes, X0, X1, Y, lo, hi, unit, name, n) {
    var T = ticks(lo, hi, n || Math.max(3, Math.floor((X1 - X0) / 70))), st = T.length > 1 ? T[1] - T[0] : 1, sx = function (v) { return X0 + (v - lo) / (hi - lo) * (X1 - X0); };
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X0, Y + 0.5); ctx.lineTo(X1, Y + 0.5); ctx.stroke();
    setFont(ctx, C, 10, true); ctx.fillStyle = C.muted;
    T.forEach(function (v, i) { var x = sx(v); ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, Y); ctx.lineTo(Math.round(x) + 0.5, Y + 4); ctx.stroke();
      var s = fmt(v, st) + (unit && i === T.length - 1 ? ' ' + unit : ''); place(ctx, boxes, s, Math.min(Math.max(x, X0 + ctx.measureText(s).width / 2), X1 - ctx.measureText(s).width / 2 + (unit && i === T.length - 1 ? 0 : 0)), Y + 6, 'center', 'top'); });
    if (name) { setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; place(ctx, boxes, name, X1, Y + 20, 'right', 'top'); }
    return sx; }
  function yAxis(ctx, C, boxes, Y0, Y1, X, lo, hi, name, n, nameAt) {
    var T = ticks(lo, hi, n || Math.max(3, Math.floor((Y0 - Y1) / 40))), st = T.length > 1 ? T[1] - T[0] : 1, sy = function (v) { return Y0 - (v - lo) / (hi - lo) * (Y0 - Y1); };
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X - 0.5, Y0); ctx.lineTo(X - 0.5, Y1); ctx.stroke();
    setFont(ctx, C, 10, true); ctx.fillStyle = C.muted;
    T.forEach(function (v) { var y = sy(v); ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(X - 4, Math.round(y) + 0.5); ctx.lineTo(X, Math.round(y) + 0.5); ctx.stroke(); place(ctx, boxes, fmt(v, st), X - 6, y, 'right', 'middle'); });
    if (name) { setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; place(ctx, boxes, name, nameAt !== undefined ? nameAt : X - 2, Y1 - 8, 'left', 'alphabetic'); }
    return sy; }
  // a mark: circle, square, triangle, diamond; filled or hollow (identity never by colour alone: V10.6)
  function mark(ctx, shape, x, y, r, fill, stroke, lw) {
    ctx.beginPath();
    if (shape === 'square') ctx.rect(x - r * 0.88, y - r * 0.88, r * 1.76, r * 1.76);
    else if (shape === 'triangle') { ctx.moveTo(x, y - r * 1.1); ctx.lineTo(x + r, y + r * 0.75); ctx.lineTo(x - r, y + r * 0.75); ctx.closePath(); }
    else if (shape === 'diamond') { ctx.moveTo(x, y - r * 1.2); ctx.lineTo(x + r * 1.05, y); ctx.lineTo(x, y + r * 1.2); ctx.lineTo(x - r * 1.05, y); ctx.closePath(); }
    else if (shape === 'cross') { ctx.moveTo(x - r, y - r); ctx.lineTo(x + r, y + r); ctx.moveTo(x + r, y - r); ctx.lineTo(x - r, y + r); ctx.strokeStyle = stroke || fill; ctx.lineWidth = lw || 1.6; ctx.stroke(); return; }
    else ctx.arc(x, y, r, 0, 2 * Math.PI);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw || 1; ctx.stroke(); } }
  // marching squares on an n x n grid of cell centres (rows from the bottom), the level line(s) as segments in data units
  function contour(F, n, ext, level) {
    var segs = [], dx = (ext[1] - ext[0]) / n, dy = (ext[3] - ext[2]) / n, X = function (i) { return ext[0] + (i + 0.5) * dx; }, Y = function (j) { return ext[2] + (j + 0.5) * dy; };
    for (var j = 0; j < n - 1; j++) for (var i = 0; i < n - 1; i++) {
      var a = F[j * n + i], b = F[j * n + i + 1], c = F[(j + 1) * n + i + 1], d = F[(j + 1) * n + i];
      if ([a, b, c, d].some(function (v) { return v === null || v === undefined || !isFinite(v); })) continue;
      var pts = [], e = function (p, q, x0, y0, x1, y1) { if ((p - level) * (q - level) < 0) { var t = (level - p) / (q - p); pts.push([x0 + t * (x1 - x0), y0 + t * (y1 - y0)]); } };
      e(a, b, X(i), Y(j), X(i + 1), Y(j)); e(b, c, X(i + 1), Y(j), X(i + 1), Y(j + 1)); e(c, d, X(i + 1), Y(j + 1), X(i), Y(j + 1)); e(d, a, X(i), Y(j + 1), X(i), Y(j));
      if (pts.length === 2) segs.push(pts); else if (pts.length === 4) { segs.push([pts[0], pts[1]]); segs.push([pts[2], pts[3]]); } }
    return segs; }
  // the data rectangle of a plane drawn with EQUAL scales on both axes (a linear plane's distances are not distorted)
  function frame(w, h, ext, pad, equal) { var L = pad[0], R = w - pad[1], T = pad[2], B = h - pad[3], W = Math.max(10, R - L), H = Math.max(10, B - T), ex = ext[1] - ext[0], ey = ext[3] - ext[2];
    var sx = W / ex, sy = H / ey; if (equal) { var s = Math.min(sx, sy); sx = sy = s; }
    var pw = ex * sx, ph = ey * sy, ox = L + (W - pw) / 2, oy = T + (H - ph) / 2;
    return { x0: ox, y0: oy, w: pw, h: ph, X: function (x) { return ox + (x - ext[0]) * sx; }, Y: function (y) { return oy + ph - (y - ext[2]) * sy; }, ix: function (px) { return ext[0] + (px - ox) / sx; }, iy: function (py) { return ext[2] + (oy + ph - py) / sy; } }; }
  function field(ctx, Fr, F, n, ext, colourOf) {          // a grid of cell values as rectangles (null: not drawn)
    var cw = Fr.w / n, ch = Fr.h / n;
    for (var j = 0; j < n; j++) for (var i = 0; i < n; i++) { var v = F[j * n + i]; if (v === null || v === undefined || !isFinite(v)) continue; ctx.fillStyle = colourOf(v); ctx.fillRect(Fr.x0 + i * cw - 0.25, Fr.y0 + Fr.h - (j + 1) * ch - 0.25, cw + 0.5, ch + 0.5); } }
  // a grid drawn as an image n x n scaled to the frame with the browser's bilinear smoothing; null cells transparent
  function image(ctx, Fr, F, n, rgbaOf) {
    var rect = function () { field(ctx, Fr, F, n, null, function (v) { var c = rgbaOf(v); return c ? 'rgba(' + Math.round(c[0]) + ',' + Math.round(c[1]) + ',' + Math.round(c[2]) + ',' + c[3] + ')' : null; }); };
    if (typeof document === 'undefined' || !document.createElement) { rect(); return; }
    var cv = document.createElement('canvas'); cv.width = n; cv.height = n; var x = cv.getContext('2d'); if (!x || !x.createImageData) { rect(); return; }
    var im = x.createImageData(n, n);
    for (var j = 0; j < n; j++) for (var i = 0; i < n; i++) { var v = F[j * n + i], c = (v === null || v === undefined || !isFinite(v)) ? null : rgbaOf(v), k = ((n - 1 - j) * n + i) * 4;
      if (c) { im.data[k] = Math.round(c[0]); im.data[k + 1] = Math.round(c[1]); im.data[k + 2] = Math.round(c[2]); im.data[k + 3] = Math.round(255 * c[3]); } }
    x.putImageData(im, 0, 0); ctx.save(); ctx.imageSmoothingEnabled = true; if ('imageSmoothingQuality' in ctx) ctx.imageSmoothingQuality = 'high'; ctx.drawImage(cv, Fr.x0, Fr.y0, Fr.w, Fr.h); ctx.restore(); }
  function segsDraw(ctx, Fr, segs, col, dash, lw) { ctx.save(); ctx.strokeStyle = col; ctx.lineWidth = lw || 1.2; ctx.setLineDash(dash || []); ctx.beginPath(); segs.forEach(function (s) { ctx.moveTo(Fr.X(s[0][0]), Fr.Y(s[0][1])); ctx.lineTo(Fr.X(s[1][0]), Fr.Y(s[1][1])); }); ctx.stroke(); ctx.restore(); }

  // ---------------------------------------------------------------- the map: density of the simulated cloud, real windows as marks
  // d: { ext, dens: [n*n], dn, dHi, real: [{x, y, col, shape, hollow, sel, dim, r}], path: [[x, y]] | null, ends: [s0, s1],
  //      chosen: {x, y} | null, nbrs: [[x, y]] | null, rect: [x0, y0, x1, y1] px | null, ax: ['PCA 1', 'PCA 2'], equal, noTicks }
  function map(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], Fr = frame(w, h, d.ext, [46, 12, 18, 34], d.equal);
    // the density on one sequential ramp that starts at the panel's surface (zero density = no ink)
    var seq = [C.surface].concat(C.seq1); image(ctx, Fr, d.dens, d.dn, function (v) { var c = rampRGB(seq, v, 0, d.dHi); return [c[0], c[1], c[2], 1]; });
    ctx.strokeStyle = C.hair; ctx.strokeRect(Fr.x0 + 0.5, Fr.y0 + 0.5, Fr.w - 1, Fr.h - 1);
    if (d.noTicks) { setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; place(ctx, boxes, d.ax[0] + ' (no unit; distances not meaningful)', Fr.x0 + Fr.w, Fr.y0 + Fr.h + 8, 'right', 'top'); place(ctx, boxes, d.ax[1], Fr.x0 + 2, Fr.y0 - 4, 'left', 'alphabetic'); }
    else { xAxis(ctx, C, boxes, Fr.x0, Fr.x0 + Fr.w, Fr.y0 + Fr.h, d.ext[0], d.ext[1], '', d.ax[0], 4); yAxis(ctx, C, boxes, Fr.y0 + Fr.h, Fr.y0, Fr.x0, d.ext[2], d.ext[3], d.ax[1], 4, Fr.x0 + 4); }
    if (d.path && d.path.length > 1) { ctx.save(); ctx.strokeStyle = withA(C.ink, 0.45); ctx.lineWidth = 1; ctx.beginPath(); d.path.forEach(function (p, i) { if (i) ctx.lineTo(Fr.X(p[0]), Fr.Y(p[1])); else ctx.moveTo(Fr.X(p[0]), Fr.Y(p[1])); }); ctx.stroke(); ctx.restore(); }
    if (d.nbrs && d.chosen) { ctx.save(); ctx.strokeStyle = withA(C.accent3, 0.8); ctx.lineWidth = 1; ctx.setLineDash([3, 3]); d.nbrs.forEach(function (p) { ctx.beginPath(); ctx.moveTo(Fr.X(d.chosen.x), Fr.Y(d.chosen.y)); ctx.lineTo(Fr.X(p[0]), Fr.Y(p[1])); ctx.stroke(); }); ctx.restore();
      d.nbrs.forEach(function (p) { mark(ctx, 'diamond', Fr.X(p[0]), Fr.Y(p[1]), 4, C.surface, C.accent3, 1.5); }); }
    var R = d.real.slice().sort(function (a, b) { return (a.dim ? 0 : 1) - (b.dim ? 0 : 1); });
    R.forEach(function (m) { var x = Fr.X(m.x), y = Fr.Y(m.y), r = m.r || 3.6; ctx.globalAlpha = m.dim ? 0.3 : 1;
      mark(ctx, m.shape, x, y, r + 1.2, C.surface, null); mark(ctx, m.shape, x, y, r, m.hollow ? null : m.col, m.hollow ? m.col : null, 1.5);
      if (m.sel) { ctx.globalAlpha = 1; mark(ctx, 'circle', x, y, r + 3.2, null, C.ink, 1.2); } ctx.globalAlpha = 1; });
    if (d.path && d.path.length > 1 && d.ends) { setFont(ctx, C, 10, true); ctx.fillStyle = C.ink; var p0 = d.path[0], p1 = d.path[d.path.length - 1];
      place(ctx, boxes, d.ends[0], Fr.X(p0[0]) + 7, Fr.Y(p0[1]) - 6, 'left', 'alphabetic'); place(ctx, boxes, d.ends[1], Fr.X(p1[0]) + 7, Fr.Y(p1[1]) - 6, 'left', 'alphabetic'); }
    if (d.chosen) mark(ctx, 'circle', Fr.X(d.chosen.x), Fr.Y(d.chosen.y), 8, null, C.accent3, 1.6);
    if (d.rect) { ctx.save(); ctx.strokeStyle = C.ink; ctx.setLineDash([4, 3]); ctx.lineWidth = 1; ctx.fillStyle = withA(C.ink, 0.06); var r0 = d.rect; ctx.fillRect(Math.min(r0[0], r0[2]), Math.min(r0[1], r0[3]), Math.abs(r0[2] - r0[0]), Math.abs(r0[3] - r0[1])); ctx.strokeRect(Math.min(r0[0], r0[2]) + 0.5, Math.min(r0[1], r0[3]) + 0.5, Math.abs(r0[2] - r0[0]), Math.abs(r0[3] - r0[1])); ctx.restore(); }
    return { Fr: Fr, axes: [{ q: d.ax[0], unit: '' }, { q: d.ax[1], unit: '' }] }; }

  // ---------------------------------------------------------------- the witness, or the null-referenced map, on a linear plane
  // d: { ext, F: [n*n], n, m (symmetric colour range), levels: [{segs, dash}], real: [[x, y]], ax }
  function witness(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], Fr = frame(w, h, d.ext, [46, 12, 18, 34], true);
    image(ctx, Fr, d.F, d.n, function (v) { var c = rampRGB(C.div, v, -d.m, d.m); return [c[0], c[1], c[2], 1]; });
    ctx.strokeStyle = C.hair; ctx.strokeRect(Fr.x0 + 0.5, Fr.y0 + 0.5, Fr.w - 1, Fr.h - 1);
    d.levels.forEach(function (L) { segsDraw(ctx, Fr, L.segs, C.ink, L.dash, L.lw || 1.3); });
    d.real.forEach(function (p) { mark(ctx, 'circle', Fr.X(p[0]), Fr.Y(p[1]), 2.6, null, C.ink, 1); });
    xAxis(ctx, C, boxes, Fr.x0, Fr.x0 + Fr.w, Fr.y0 + Fr.h, d.ext[0], d.ext[1], '', d.ax[0], 4); yAxis(ctx, C, boxes, Fr.y0 + Fr.h, Fr.y0, Fr.x0, d.ext[2], d.ext[3], d.ax[1], 4, Fr.x0 + 4);
    return { Fr: Fr, axes: [{ q: d.ax[0], unit: '' }, { q: d.ax[1], unit: '' }] }; }

  // ---------------------------------------------------------------- the discrepancy against its null
  // d: { nul: [values], T, crit, rug: [{t, flag, sel}], lab: {x}, nBins }
  function test(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], all = d.nul.concat(d.rug.map(function (r) { return r.t; })).concat([d.T]), lo = Math.min.apply(null, all), hi = Math.max.apply(null, all), pad = (hi - lo) * 0.04; lo -= pad; hi += pad;
    var nb = d.nBins || 30, bw = (hi - lo) / nb, cnt = []; for (var i = 0; i < nb; i++) cnt.push(0); d.nul.forEach(function (v) { cnt[Math.min(nb - 1, Math.floor((v - lo) / bw))]++; });
    var cmax = Math.max.apply(null, cnt), X0 = 46, X1 = w - 14, Yb = h - 66, Yt = 22, rugY = Yb + 24;
    var sy = yAxis(ctx, C, boxes, Yb, Yt, X0, 0, cmax * 1.3, 'count, simulated windows', 3, X0 + 4);
    var sx = function (v) { return X0 + (v - lo) / (hi - lo) * (X1 - X0); };
    ctx.fillStyle = withA(C.muted, 0.32); ctx.strokeStyle = withA(C.muted, 0.7);
    cnt.forEach(function (c, i) { if (!c) return; var x0 = sx(lo + i * bw), x1 = sx(lo + (i + 1) * bw), y = sy(c); ctx.fillRect(x0 + 0.5, y, x1 - x0 - 1, Yb - y); });
    // the rug of the windows' statistics, under the axis: a tick each, the flagged ones longer and in the flag colour
    d.rug.forEach(function (r) { var x = Math.round(sx(r.t)) + 0.5; ctx.strokeStyle = r.flag ? C.flag : withA(C.ink, 0.75); ctx.lineWidth = r.sel ? 2 : 1; ctx.beginPath(); ctx.moveTo(x, rugY); ctx.lineTo(x, rugY + (r.flag ? 10 : 6)); ctx.stroke(); }); ctx.lineWidth = 1;
    // the 95 % quantile of the null (dashed) and the recording's statistic (solid), each named where drawn (P9)
    setFont(ctx, C, 10.5, false);
    var xc = sx(d.crit); ctx.save(); ctx.strokeStyle = C.muted; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(xc + 0.5, Yb); ctx.lineTo(xc + 0.5, Yt); ctx.stroke(); ctx.restore();
    var xt = sx(d.T); ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(xt, Yb); ctx.lineTo(xt, Yt - 4); ctx.stroke(); ctx.lineWidth = 1;
    ctx.fillStyle = C.muted; var lc = d.lab.crit, lt = d.lab.T, wc = ctx.measureText(lc).width, wt = ctx.measureText(lt).width;
    var tR = xt + 5 + wt <= X1, cR = xc + 5 + wc <= X1;
    ctx.fillStyle = C.ink; place(ctx, boxes, lt, tR ? xt + 5 : xt - 5, Yt - 2, tR ? 'left' : 'right', 'top');
    ctx.fillStyle = C.muted; if (!place(ctx, boxes, lc, cR ? xc + 5 : xc - 5, Yt - 2, cR ? 'left' : 'right', 'top')) place(ctx, boxes, lc, cR ? xc + 5 : xc - 5, Yt + 12, cR ? 'left' : 'right', 'top');
    xAxis(ctx, C, boxes, X0, X1, Yb, lo, hi, '', null, Math.max(3, Math.floor((X1 - X0) / 80)));
    ctx.strokeStyle = C.hair; ctx.beginPath(); ctx.moveTo(X0, rugY - 2.5); ctx.lineTo(X1, rugY - 2.5); ctx.stroke();
    setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; place(ctx, boxes, d.lab.x, X1, h - 15, 'right', 'top'); place(ctx, boxes, d.lab.rug, X0, h - 15, 'left', 'top');
    return { sx: sx, axes: [{ q: d.lab.x, unit: '' }, { q: 'count, simulated windows', unit: 'count' }] }; }

  // ---------------------------------------------------------------- the spectrum: cumulative explained variance, simulated against real
  // d: { sim: [ratios], real: [ratios], E, lab: {sim, real} }
  function rank(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], X0 = 46, X1 = w - 14, Yb = h - 40, Yt = 22, E = d.E;
    var sy = yAxis(ctx, C, boxes, Yb, Yt, X0, 0, 1, 'cumulative share of variance', 3, X0 + 4);
    var sx = xAxis(ctx, C, boxes, X0, X1, Yb, 1, E, '', 'number of directions', Math.max(3, Math.floor((X1 - X0) / 60)));
    ctx.save(); ctx.strokeStyle = C.hair2 || C.line; ctx.setLineDash([2, 3]); ctx.beginPath(); ctx.moveTo(sx(1), sy(1 / E)); ctx.lineTo(sx(E), sy(1)); ctx.stroke(); ctx.restore();
    function cum(a) { var s = 0; return a.map(function (v) { s += v; return s; }); }
    var cs = cum(d.sim), cr = cum(d.real);
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1.6; ctx.beginPath(); cs.forEach(function (v, i) { var x = sx(i + 1), y = sy(v); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke();
    ctx.save(); ctx.strokeStyle = C.accent2; ctx.setLineDash([5, 3]); ctx.lineWidth = 1.6; ctx.beginPath(); cr.forEach(function (v, i) { var x = sx(i + 1), y = sy(v); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke(); ctx.restore(); ctx.lineWidth = 1;
    cr.slice(0, 8).forEach(function (v, i) { mark(ctx, 'square', sx(i + 1), sy(v), 2.4, C.accent2, null); });
    // the key in the empty corner under the diagonal, each series by its own line style (no box)
    setFont(ctx, C, 10.5, false); var kx = sx(1 + (E - 1) * 0.55), ky2 = Yb - 12, ky1 = Yb - 27, ky3 = Yb - 42;
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(kx, ky1); ctx.lineTo(kx + 20, ky1); ctx.stroke();
    ctx.save(); ctx.strokeStyle = C.accent2; ctx.setLineDash([5, 3]); ctx.beginPath(); ctx.moveTo(kx, ky2); ctx.lineTo(kx + 20, ky2); ctx.stroke(); ctx.restore(); mark(ctx, 'square', kx + 10, ky2, 2.4, C.accent2, null);
    ctx.save(); ctx.strokeStyle = C.hair2 || C.line; ctx.setLineDash([2, 3]); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(kx, ky3); ctx.lineTo(kx + 20, ky3); ctx.stroke(); ctx.restore(); ctx.lineWidth = 1;
    ctx.fillStyle = C.ink; place(ctx, boxes, d.lab.sim, kx + 26, ky1, 'left', 'middle'); place(ctx, boxes, d.lab.real, kx + 26, ky2, 'left', 'middle'); ctx.fillStyle = C.muted; place(ctx, boxes, d.lab.iso, kx + 26, ky3, 'left', 'middle');
    return { axes: [{ q: 'number of directions', unit: 'count' }, { q: 'cumulative share of variance', unit: '' }] }; }

  // ---------------------------------------------------------------- the pair plots of the leading coordinates (a corner plot)
  // d: { sim: [[c1..c4]], real: [{v: [c1..c4], col, shape, hollow, dim}], names: ['PC 1 (38 %)', ...], k }
  function pairs(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], k = d.k, L = 40, B = 34, T = 10, R = 10, S = Math.max(40, Math.min((w - L - R) / k, (h - T - B) / k)), gap = 6, ox = L + (w - L - R - S * k) / 2, oy = T;
    var lo = [], hi = []; for (var c = 0; c < k; c++) { var vals = d.sim.map(function (r) { return r[c]; }).concat(d.real.map(function (r) { return r.v[c]; })); var a = Math.min.apply(null, vals), b = Math.max.apply(null, vals), p = (b - a) * 0.06; lo.push(a - p); hi.push(b + p); }
    var cell = function (i, j) { return { x: ox + j * S + gap / 2, y: oy + i * S + gap / 2, s: S - gap }; };
    for (var i = 0; i < k; i++) for (var j = 0; j <= i; j++) { var cl = cell(i, j); ctx.strokeStyle = C.hair; ctx.strokeRect(cl.x + 0.5, cl.y + 0.5, cl.s - 1, cl.s - 1);
      var X = function (v) { return cl.x + (v - lo[j]) / (hi[j] - lo[j]) * cl.s; }, Y = function (v) { return cl.y + cl.s - (v - lo[i]) / (hi[i] - lo[i]) * cl.s; };
      if (i === j) { // the diagonal: the two marginal densities (histograms normalised to their own area), simulated filled, real as a line
        var nb = 16, bw = (hi[i] - lo[i]) / nb, hs = [], hr = []; for (var q = 0; q < nb; q++) { hs.push(0); hr.push(0); }
        d.sim.forEach(function (r) { hs[Math.min(nb - 1, Math.floor((r[i] - lo[i]) / bw))]++; }); d.real.forEach(function (r) { hr[Math.min(nb - 1, Math.floor((r.v[i] - lo[i]) / bw))]++; });
        var ns = d.sim.length, nr = Math.max(1, d.real.length), mx = Math.max(Math.max.apply(null, hs) / ns, Math.max.apply(null, hr) / nr);
        ctx.fillStyle = withA(C.muted, 0.35); hs.forEach(function (c, q) { if (!c) return; var y = cl.y + cl.s - c / ns / mx * (cl.s - 4); ctx.fillRect(cl.x + q * cl.s / nb + 0.5, y, cl.s / nb - 1, cl.y + cl.s - y); });
        ctx.strokeStyle = C.accent2; ctx.lineWidth = 1.4; ctx.beginPath(); hr.forEach(function (c, q) { var y = cl.y + cl.s - c / nr / mx * (cl.s - 4); ctx.lineTo(cl.x + q * cl.s / nb, y); ctx.lineTo(cl.x + (q + 1) * cl.s / nb, y); }); ctx.stroke(); ctx.lineWidth = 1;
      } else {
        ctx.fillStyle = withA(C.muted, 0.45); d.sim.forEach(function (r) { ctx.fillRect(X(r[j]) - 0.8, Y(r[i]) - 0.8, 1.6, 1.6); });
        d.real.forEach(function (m) { ctx.globalAlpha = m.dim ? 0.3 : 1; mark(ctx, m.shape, X(m.v[j]), Y(m.v[i]), 2.6, m.hollow ? null : m.col, m.hollow ? m.col : null, 1.2); ctx.globalAlpha = 1; });
      }
      // outer axes only: ticks (three) on the bottom row and the left column, the coordinate's name once
      if (i === k - 1) { var tx = ticks(lo[j], hi[j], 3), stx = tx.length > 1 ? tx[1] - tx[0] : 1; setFont(ctx, C, 9.5, true); ctx.fillStyle = C.muted; tx.forEach(function (v) { var x = X(v); ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(x, cl.y + cl.s); ctx.lineTo(x, cl.y + cl.s + 3); ctx.stroke(); place(ctx, boxes, fmt(v, stx), x, cl.y + cl.s + 4, 'center', 'top'); });
        setFont(ctx, C, 10, false); place(ctx, boxes, d.names[j], cl.x + cl.s / 2, cl.y + cl.s + 17, 'center', 'top'); }
      if (j === 0 && i > 0) { var ty = ticks(lo[i], hi[i], 3), sty = ty.length > 1 ? ty[1] - ty[0] : 1; setFont(ctx, C, 9.5, true); ctx.fillStyle = C.muted; ty.forEach(function (v) { var y = Y(v); ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(cl.x - 3, y); ctx.lineTo(cl.x, y); ctx.stroke(); place(ctx, boxes, fmt(v, sty), cl.x - 4, y, 'right', 'middle'); }); }
      if (j === 0 && i === 0) { setFont(ctx, C, 10, false); ctx.fillStyle = C.muted; place(ctx, boxes, 'density', cl.x - 4, cl.y + 10, 'right', 'middle'); }
    }
    // the names of the rows, beside the diagonal (upper triangle is empty: a corner plot)
    setFont(ctx, C, 10, false); ctx.fillStyle = C.muted; for (var r2 = 0; r2 < k - 1; r2++) { var cd = cell(r2, r2); place(ctx, boxes, d.names[r2], cd.x + cd.s + 6, cd.y + cd.s / 2, 'left', 'middle'); }
    return { axes: d.names.map(function (n) { return { q: n, unit: '' }; }).concat([{ q: 'density', unit: '' }]) }; }

  // ---------------------------------------------------------------- the path: the window's coordinates on the plane against time
  // d: { a, b (time view, s), rows: [{name, pts: [{t, v, col, shape, hollow, sel, dim}]}], T }
  function path(ctx, w, h, C, d) {
    // two rows when each has at least 48 px, else one (the first coordinate), else none: the strip below still holds the time
    clear(ctx, w, h, C); var tight = h < 72, boxes = [], X0 = 58, X1 = w - 16, Yt = 4, Yb = h - (tight ? 18 : 30), nR = (Yb - Yt) / 2 >= 48 ? 2 : (Yb - Yt) >= 24 ? 1 : 0, rh = nR ? (Yb - Yt) / nR : 0;
    if (!nR) return { sx: function () { return 0; }, axes: [{ q: 'time', unit: 's' }] };
    d = Object.assign({}, d, { rows: d.rows.slice(0, nR) });
    var sx = function (t) { return X0 + (t - d.a) / (d.b - d.a) * (X1 - X0); };
    d.rows.forEach(function (row, ri) { var y0 = Yt + ri * rh + (nR === 1 && rh < 60 ? 4 : 14), y1 = Yt + (ri + 1) * rh - 6, vs = row.pts.map(function (p) { return p.v; }), lo = Math.min.apply(null, vs), hi = Math.max.apply(null, vs), pd = (hi - lo) * 0.1 || 0.1; lo -= pd; hi += pd;
      var sy = yAxis(ctx, C, boxes, y1, y0, X0, lo, hi, null, 2);
      setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; if (nR === 1 && rh < 60) place(ctx, boxes, row.name, X0 - 30, y0 - 2, 'right', 'top') || place(ctx, boxes, row.name, X1, y0 - 4, 'right', 'top'); else place(ctx, boxes, row.name, X0 + 6, y0 - 6, 'left', 'top');
      ctx.save(); ctx.beginPath(); ctx.rect(X0, y0 - 4, X1 - X0, y1 - y0 + 8); ctx.clip();
      ctx.strokeStyle = withA(C.ink, 0.4); ctx.lineWidth = 1; ctx.beginPath(); row.pts.forEach(function (p, i) { if (i) ctx.lineTo(sx(p.t), sy(p.v)); else ctx.moveTo(sx(p.t), sy(p.v)); }); ctx.stroke();
      row.pts.forEach(function (p) { if (p.t < d.a - 3 || p.t > d.b + 3) return; ctx.globalAlpha = p.dim ? 0.3 : 1; mark(ctx, p.shape, sx(p.t), sy(p.v), 2.8, p.hollow ? C.surface : p.col, p.hollow ? p.col : null, 1.3); if (p.sel) { ctx.globalAlpha = 1; mark(ctx, 'circle', sx(p.t), sy(p.v), 5.6, null, C.ink, 1.1); } ctx.globalAlpha = 1; });
      ctx.restore(); });
    xAxis(ctx, C, boxes, X0, X1, Yb, d.a, d.b, 's', null, Math.max(3, Math.floor((X1 - X0) / 80)));
    if (!tight) { setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; place(ctx, boxes, 'window centre', X0, Yb + 18, 'left', 'top'); }
    return { sx: sx, axes: d.rows.map(function (r) { return { q: r.name, unit: '' }; }).concat([{ q: 'time', unit: 's' }]) }; }

  // ---------------------------------------------------------------- the compact time navigator (V5.4 compact form)
  // d: { T, prof: [{a, b, v}], vmax, wins: [{a, b, flag, sel}], sel: {a, b}, focus }
  function nav(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], X0 = 58, X1 = w - 16, Yt = 2, Yb = h - 20, sx = function (t) { return X0 + t / d.T * (X1 - X0); };
    ctx.fillStyle = withA(C.ink, 0.035); ctx.fillRect(X0, Yt, X1 - X0, Yb - Yt);
    d.wins.forEach(function (q, i) { ctx.fillStyle = withA(C.accent2, i % 2 ? 0.07 : 0.14); ctx.fillRect(sx(q.a), Yt, sx(q.b) - sx(q.a), Yb - Yt); });
    // the light summary: the windows' discrepancy (the statistic of each window), as a step profile
    ctx.fillStyle = withA(C.muted, 0.45); d.prof.forEach(function (q) { var y = Yb - (Yb - Yt - 6) * Math.min(1, q.v / d.vmax); ctx.fillRect(sx(q.a) + 0.5, y, Math.max(1, sx(q.b) - sx(q.a) - 1), Yb - y); });
    d.wins.forEach(function (q) { if (q.flag) { ctx.fillStyle = C.flag; ctx.fillRect(sx(q.a) + 1, Yt, Math.max(1, sx(q.b) - sx(q.a) - 2), 3); } if (q.sel) { ctx.fillStyle = withA(C.ink, 0.22); ctx.fillRect(sx(q.a), Yt, sx(q.b) - sx(q.a), Yb - Yt); } });
    if (d.sel) { var a = sx(d.sel.a), b = sx(d.sel.b); ctx.fillStyle = withA(C.ink, 0.10); ctx.fillRect(a, Yt, b - a, Yb - Yt); ctx.strokeStyle = C.ink; ctx.lineWidth = d.focus ? 1.6 : 1; ctx.strokeRect(a + 0.5, Yt + 0.5, b - a - 1, Yb - Yt - 1);
      ctx.fillStyle = C.ink; ctx.fillRect(a - 2, (Yt + Yb) / 2 - 7, 4, 14); ctx.fillRect(b - 2, (Yt + Yb) / 2 - 7, 4, 14); ctx.lineWidth = 1; }
    xAxis(ctx, C, boxes, X0, X1, Yb, 0, d.T, 's', null, Math.max(3, Math.floor((X1 - X0) / 70)));
    return { X0: X0, X1: X1, t: function (px) { return (px - X0) / (X1 - X0) * d.T; }, sx: sx, axes: [{ q: 'time', unit: 's' }] }; }

  // ---------------------------------------------------------------- the nearest simulated neighbours of one window
  // d: { dist: [5], ref, lab: {x, ref}, params: [[5 values in 0..1] x p], names: ['1', ...] }
  function nbrs(ctx, w, h, C, d) {
    clear(ctx, w, h, C); var boxes = [], X0 = 46, X1 = w - 14, top = 6, dh = 56;
    // distances: one dot per neighbour on one axis, the reference tick (the simulations' median distance to their nearest simulation)
    var all = d.dist.concat([d.ref, 0]), hi = Math.max.apply(null, all) * 1.12, sx = function (v) { return X0 + v / hi * (X1 - X0); }, y = top + 22;
    ctx.save(); ctx.strokeStyle = C.muted; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(sx(d.ref) + 0.5, top + 6); ctx.lineTo(sx(d.ref) + 0.5, y + 10); ctx.stroke(); ctx.restore();
    d.dist.forEach(function (v) { mark(ctx, 'diamond', sx(v), y, 4, C.surface, C.accent3, 1.5); });
    setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; var lr = d.lab.ref, wr = ctx.measureText(lr).width; place(ctx, boxes, lr, sx(d.ref) + 5 + wr <= X1 ? sx(d.ref) + 5 : sx(d.ref) - 5, top + 4, sx(d.ref) + 5 + wr <= X1 ? 'left' : 'right', 'top');
    xAxis(ctx, C, boxes, X0, X1, y + 14, 0, hi, '', d.lab.x, 4);
    // parameters: one row per parameter, its prior range as the axis [0, 1], the neighbours' values as dots
    var p0 = top + dh + 46, n = d.params.length, rh = Math.max(9, Math.min(16, (h - p0 - 36) / n)), px = function (u) { return X0 + u * (X1 - X0); };
    setFont(ctx, C, 10.5, false); ctx.fillStyle = C.muted; place(ctx, boxes, d.lab.params, X0, p0 - 16, 'left', 'alphabetic');
    d.params.forEach(function (row, i) { var yy = p0 + i * rh + rh / 2; ctx.strokeStyle = C.hair; ctx.beginPath(); ctx.moveTo(X0, Math.round(yy) + 0.5); ctx.lineTo(X1, Math.round(yy) + 0.5); ctx.stroke();
      if (i % 2 === 0 || rh >= 12) { setFont(ctx, C, 9.5, true); ctx.fillStyle = C.muted; place(ctx, boxes, d.names[i], X0 - 6, yy, 'right', 'middle'); }
      row.forEach(function (u) { mark(ctx, 'diamond', px(u), yy, 2.6, withA(C.accent3, 0.85), null); }); });
    var yE = p0 + n * rh + 2; xAxis(ctx, C, boxes, X0, X1, yE, 0, 1, '', d.lab.u, 3);
    return { axes: [{ q: d.lab.x, unit: '' }, { q: d.lab.u, unit: '' }] }; }

  return { map: map, witness: witness, test: test, rank: rank, pairs: pairs, path: path, nav: nav, nbrs: nbrs, rampRGB: rampRGB, rgb: rgb, contour: contour, ticks: ticks, frame: frame };
}
if (typeof module !== 'undefined') module.exports = embDraw;
